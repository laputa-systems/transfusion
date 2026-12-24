#!/usr/bin/env python3
"""Re-run the non-passing pinned reference native outcomes in an improved environment.

The frozen T03b receipts under apps/bxsh/compat/reference/ stay untouched: this
tool only reads them. It selects the native test bodies whose recorded
reference disposition is not a pass or a skip (failed, host-blocked,
timed-out) and re-runs exactly those test IDs against the pinned Rust
reference binaries in an improved qualification environment:

  unconfined  the reference environment with macOS sandbox-exec removed, so
              process listing, setuid/setgid mode bits, toolchain caches and
              non-UTF-8 file names behave as on a normal developer account.
              HOME, TMPDIR and the disposable project copy still live inside
              the ignored per-worktree .work/ scratch, and the pinned
              reference binaries still resolve xsh/xsht only as siblings.
  git         same as unconfined, but the disposable copy of the pinned target
              tree is initialised as a git checkout with one commit so tests
              that inspect a repository (git cat-file, HEAD, tracked files)
              see the checkout the project actually expects.
  qualified   unconfined plus the git checkout, run from a short scratch path
              (HOME, TMPDIR and the disposable work tree under it). Reference
              bodies that walk toward / or resolve deep relative paths expect
              a checkout path of ordinary depth; the deep per-worktree .work
              path pushes some five-second timeout budgets over the edge.

`report` classifies every frozen non-passing outcome against the re-runs:
`environment-resolved` when a re-run passes, `host-blocked` when the improved
environment still cannot run or satisfy the fixture (skipped for non-UTF-8
names or PID namespace, cancelled, a residual process-list/toolchain denial, or
a fixture that depends on host filesystem atime-on-read semantics) and
`genuine-failure` when the improved environment fails for a reason that is not a
host limit. A skip is never treated as a pass and a host limit is never
classified as a language contract.

A `failed` rerun is never classified host-blocked from free text alone: only a
test ID explicitly listed in FAILED_RERUN_HOST_LIMIT_ALLOWLIST (currently empty;
each entry needs a probe receipt and review decision) with a residual
process-list or toolchain/xcrun reason is a host limit. `operation not permitted`
in a failed rerun stays a genuine failure.

Usage:
  python3 scripts/reference-recheck.py select --reference-native DIR --out FILE
  python3 scripts/reference-recheck.py run --variant V --root ROOT --ids FILE \
      --source .work/xsh-ref --reference-dir .work/ref --scratch .work/recheck \
      --out FILE
  python3 scripts/reference-recheck.py report --reference-native DIR \
      --reruns DIR --out TSV --summary JSON
  python3 scripts/reference-recheck.py self-test --out FILE

`run` defaults to `--per-test-timeout 120`; the frozen T03b baseline used 60 s
(see receipts/T06/README.md). `self-test` runs the classifier's positive and
negative controls, including the failed-rerun allow-list rule.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import target_native as tn  # noqa: E402
import target_runner as tr  # noqa: E402

SCHEMA_REF = "transfusion.compat.native-file-receipt/v1"
SCHEMA_RERUN = "transfusion.t06.reference-recheck/v1"
SCHEMA_DISPOSITION = "transfusion.t06.reference-disposition/v1"

# Native bodies whose frozen failure is a host path-depth artifact. Why each
# is listed: the scene walks a fixed number of `..` components, so a deep
# per-worktree checkout path resolves an ancestor inside the tree instead of
# `/` and the recursive chgrp walk exceeds the 5 s fixture timeout. Probe
# receipt: receipts/T06/classification/probes/chgrp-short-probe.json (the
# `qualified` short-scratch rerun passes both test IDs in 0.7 s with all three
# pinned reference binaries matching their pins, 2/2 passed). There is no
# language contract at issue.
PATH_DEPTH_FIXTURES = frozenset({
    "core/tests/test-uu-chgrp.xsh::test_uu_chgrp_preserve_root",
    "core/tests/test-uu-chgrp.xsh::test_uu_chgrp_preserve_root_symlink",
})

# Native bodies whose failure is a host filesystem property. Why each is
# listed: both fixtures set a source atime (1400000000123456789 ns) and then
# assert a copy preserves it, but this host filesystem updates atime when the
# source is read: the probe receipt
# receipts/T06-review/evidence/atime-cp-probe.txt shows `before_read`
# 1400000000123456789 vs `after_read` 1798085615084011454 (measured with
# stat/fs.stat/fs.read_text). The recorded improved-variant reruns alternate
# run to run: `unconfined` passed
# test_cp_preserves_timestamps_captured_before_source_reads while `qualified`
# passed test_cp_preserve_mode_and_nanosecond_times, and `git` failed both;
# the probe reruns also alternate ok/FAILED for the first fixture on the same
# host. Neither fixture passes consistently across variants, so they record
# host atime-on-read nondeterminism, not a language contract; independent
# disposition review decides what happens next.
HOST_FILESYSTEM_FIXTURES = frozenset({
    "core/tests/test-cp.xsh::test_cp_preserve_mode_and_nanosecond_times",
    "core/tests/test-cp.xsh::test_cp_preserves_timestamps_captured_before_source_reads",
})

# A failed re-run is never inferred to be a host limit from free text alone:
# only the test IDs explicitly listed here (each with a recorded probe receipt
# and an independent disposition review) may be classified `host-blocked` from
# a failed outcome, and only for the residual denial classes named in
# `is_host_limit`. The list is intentionally empty today: the two
# `host-blocked|failed` rows in the T06 disposition are the atime cp fixtures,
# which are classified by HOST_FILESYSTEM_FIXTURES instead. Add a test ID here
# only with its probe receipt and review decision.
FAILED_RERUN_HOST_LIMIT_ALLOWLIST = frozenset()
FAILED_RERUN_HOST_LIMIT_CLASSES = frozenset({"process-list-denied", "toolchain-xcrun-cache-denied"})

# Pinned reference binaries from apps/bxsh/compat/reference/receipts.json.
PINNED_REFERENCE = {
    "xsh": {"sha256": "8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c", "size": 48232880},
    "xsht": {"sha256": "8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7", "size": 57352688},
    "xsh-test-helper": {"sha256": "cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722", "size": 517872},
}

BLOCKED_REASONS = (
    "sandbox-denied",
    "process-list-denied",
    "setid-mode-stripped",
    "toolchain-xcrun-cache-denied",
    "non-utf8-filename-denied",
)


def fail(message):
    sys.stderr.write("reference-recheck: %s\n" % message)
    raise SystemExit(2)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def reference_records(native_dir):
    """Yield (path, record) for every frozen native file receipt."""
    for path in sorted(Path(native_dir).glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                yield path.name, json.loads(line)


def nonpassing_outcomes(native_dir):
    """Every non-passing, non-skip native outcome in the frozen reference."""
    rows = []
    for name, record in reference_records(native_dir):
        for item in record["outcomes"]:
            outcome = item["outcome"]
            blocked = item.get("blocked_reason")
            if outcome in ("passed", "skipped") and not blocked:
                continue
            rows.append({
                "test_id": item["test_id"],
                "root": record["root"],
                "file": record["path"],
                "reference_outcome": outcome,
                "reference_blocked_reason": blocked or "",
                "reference_reason": item.get("reason", ""),
                "reference_receipt": name,
            })
    rows.sort(key=lambda row: row["test_id"])
    return rows


def verify_pinned(reference_dir):
    """Verify the reference binaries against the T03b pins.

    Every binary must match its pinned T03b digest and size byte for byte; a
    mismatch is refused, never hidden. The helper rebuild is path-sensitive
    (the cargo target directory is embedded), so it is rebuilt in the same
    relative target directory as T03b (see receipts/T06/README.md).
    """
    reference_dir = Path(reference_dir)
    tools = {}
    for name, pin in sorted(PINNED_REFERENCE.items()):
        path = reference_dir / name
        if not path.is_file():
            fail("pinned reference binary missing: %s" % path)
        digest = sha256_file(path)
        size = path.stat().st_size
        if digest != pin["sha256"] or size != pin["size"]:
            fail("reference %s digest/size differs from the pinned build: %s %s" % (name, digest[:16], size))
        tools[name] = {"sha256": digest, "size": size, "pinned_sha256": pin["sha256"], "matches_pin": True}
    return tools


def init_git_checkout(work, env):
    """Initialise the disposable tree copy as a git checkout with one commit."""
    git_env = dict(env)
    git_env["GIT_CONFIG_GLOBAL"] = os.devnull
    git_env["GIT_CONFIG_NOSYSTEM"] = "1"
    git_env["GIT_AUTHOR_NAME"] = "Transfusion T06"
    git_env["GIT_AUTHOR_EMAIL"] = "t06@transfusion.invalid"
    git_env["GIT_COMMITTER_NAME"] = "Transfusion T06"
    git_env["GIT_COMMITTER_EMAIL"] = "t06@transfusion.invalid"
    for argv in (
        ["git", "init", "-q", "--initial-branch=main"],
        ["git", "add", "-A", "-f"],
        ["git", "commit", "-q", "--allow-empty", "-m", "pinned reference target tree"],
    ):
        result = subprocess.run(argv, cwd=str(work), env=git_env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode != 0:
            fail("git checkout preparation failed: %s: %s" % (argv, result.stderr.decode("utf-8", "replace")[:400]))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(work), env=git_env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode().strip()
    count = subprocess.run(["git", "ls-files"], cwd=str(work), env=git_env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode().count("\n")
    return {"head": head, "tracked_files": count}


def cmd_select(args):
    rows = nonpassing_outcomes(args.reference_native)
    by_root = {}
    for row in rows:
        by_root.setdefault(row["root"], []).append(row["test_id"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "schema": "transfusion.t06.reference-selection/v1",
        "reference_native": str(args.reference_native),
        "outcomes": rows,
        "by_root": {root: sorted(ids) for root, ids in sorted(by_root.items())},
        "counts_by_disposition": {
            "failed": sum(1 for r in rows if r["reference_outcome"] == "failed" and not r["reference_blocked_reason"]),
            "host-blocked": sum(1 for r in rows if r["reference_blocked_reason"]),
            "timed_out": sum(1 for r in rows if r["reference_outcome"] == "timed_out"),
            "total": len(rows),
        },
    }, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("selected %d non-passing outcomes across %d roots" % (len(rows), len(by_root)))


def reason_substitutions(base, work, xsht, xsh, helper, source):
    pairs = [
        (str(xsht), "<tool>"), (str(xsht.resolve()), "<tool>"),
        (str(xsh), "<xsh>"), (str(xsh.resolve()), "<xsh>"),
        (str(helper), "<helper>"), (str(helper.resolve()), "<helper>"),
        (str(work), "<work>"), (str(work.resolve()), "<work>"),
        (str(base), "<run>"), (str(base.resolve()), "<run>"),
    ]
    for name, path in sorted(tr.FIXTURE_TOOLS.items()):
        pairs.append((str(Path(path).resolve()), "<%s>" % name))
        pairs.append((str(path), "<%s>" % name))
    pairs += tn.host_path_substitutions(source)
    return sorted(set(pairs), key=lambda pair: -len(pair[0]))


def cmd_run(args):
    reference_dir = Path(args.reference_dir).resolve()
    source = Path(args.source).resolve()
    scratch = Path(args.scratch).resolve()
    ids = json.loads(Path(args.ids).read_text(encoding="utf-8"))
    if not ids:
        fail("no ids selected")
    tools = verify_pinned(reference_dir)
    xsht = reference_dir / "xsht"
    xsh = reference_dir / "xsh"
    helper = reference_dir / "xsh-test-helper"

    slug = tn.root_slug(args.root)
    base = scratch / args.variant / slug
    if base.exists():
        shutil.rmtree(base)
    (base / "tmp").mkdir(parents=True)
    (base / "home").mkdir()
    wires = base / "wires"
    tr.tripwires(wires, base / "tripwire.log")
    tr.fixture_wires(wires, tr.FIXTURE_TOOLS)
    work = base / "work"
    shutil.copytree(source, work, symlinks=True)

    env = tr.base_env(work, wires)
    env["HOME"] = str(base / "home")
    env["TMPDIR"] = str(base / "tmp")
    git_state = None
    if args.variant in ("git", "qualified"):
        git_state = init_git_checkout(work, env)

    ids_file = base / "ids.json"
    ids_file.write_text(json.dumps(list(ids), ensure_ascii=False) + "\n", encoding="utf-8")
    events = base / "events.jsonl"
    command = [
        str(xsht), "test", "--events-jsonl", str(events), "--exact-ids-file", str(ids_file),
        "--timeout", "%gs" % args.per_test_timeout, "-j", str(args.jobs),
    ]
    problems = []
    started = time.monotonic()
    child = subprocess.Popen(command, cwd=str(work), env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             start_new_session=True, restore_signals=True)
    captured = tr.collect(child, args.watchdog, problems)
    elapsed = time.monotonic() - started
    termination = tr.termination_of(captured)
    substitutions = reason_substitutions(base, work, xsht, xsh, helper, source)
    summary, event_problems = tn.parse_events(events, ids)
    outcomes = {}
    if summary:
        for test_id, entry in sorted(summary["outcomes"].items()):
            reason = entry.get("reason")
            item = {"outcome": entry["outcome"], "reason_kind": entry.get("reason_kind")}
            if reason is not None:
                item["reason"] = tn.normalize_reason(reason, substitutions)[:600]
            outcomes[test_id] = item
    stdout_text = captured.stdout.decode("utf-8", "backslashreplace")
    stderr_text = captured.stderr.decode("utf-8", "backslashreplace")
    normalized_out = tr.normalize_host_paths_text(
        tn.normalize_output(stdout_text, substitutions))
    normalized_err = tr.normalize_host_paths_text(stderr_text)
    record = {
        "schema": SCHEMA_RERUN,
        "variant": args.variant,
        "root": args.root,
        "confinement": "none (improved environment: sandbox-exec removed)",
        "isolation": {
            "work": "<work>", "home": "<run>/home", "tmpdir": "<run>/tmp",
            "disposable_copy_of": "<source>",
            "git_checkout": git_state,
            "wires": "<wires>:tripwires+fixture-tools",
            "network": "not confined in improved environment",
            "note": ("short qualified scratch; HOME/TMPDIR/work live under it"
                     if args.variant == "qualified"
                     else "HOME/TMPDIR/work stay inside the ignored per-worktree .work/ scratch"),
        },
        "tools": tools,
        "argv": ["xsht", "test", "--events-jsonl", "<events>", "--exact-ids-file", "<ids>",
                 "--timeout", "%gs" % args.per_test_timeout, "-j", str(args.jobs)],
        "selected": len(ids),
        "termination": termination,
        "exit": captured.status if termination["kind"] == "exit" else None,
        "elapsed_seconds": round(elapsed, 1),
        "problems": problems,
        "event_problems": event_problems,
        "counts": summary["counts"] if summary else None,
        "outcomes": outcomes,
        "stdout": {
            "bytes": len(captured.stdout),
            "sha256": hashlib.sha256(captured.stdout).hexdigest(),
            "normalized_head": normalized_out[:4000],
        },
        "stderr": {
            "bytes": len(captured.stderr),
            "sha256": hashlib.sha256(captured.stderr).hexdigest(),
            "normalized_head": normalized_err[:4000],
        },
        "events_sha256": sha256_file(events) if events.exists() else None,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    counts = record["counts"] or {}
    print("%s %s: exit=%s elapsed=%.1fs %s" % (
        args.variant, args.root, record["exit"], elapsed,
        " ".join("%s=%d" % (k, counts.get(k, 0)) for k in tn.OUTCOMES)))


# --------------------------------------------------------------------------
# Report: classify the frozen reference dispositions using the re-run evidence.


def classify_environment(text):
    """Return a subcategory for text that shows a confinement artifact, else None."""
    lowered = (text or "").lower()
    if "xcrun_db" in lowered or "couldn't create cache file" in lowered:
        return "toolchain-xcrun-cache-denied"
    if "process-list" in lowered:
        return "process-list-denied"
    if "operation not permitted" in lowered:
        return "sandbox-denied"
    if "in [84, 92]" in lowered:
        return "non-utf8-filename-denied"
    if "left: 493" in lowered and tn.SETID_MODE.search(text or ""):
        return "setid-mode-stripped"
    if "git cat-file wrote diagnostics" in lowered:
        return "git-environment"
    if "the checkout has no head commit" in lowered:
        return "git-checkout-missing"
    if "ls-files" in lowered and "exited with status 128" in lowered:
        return "git-checkout-missing"
    if "/docs/spec.md" in lowered and "exists" in lowered:
        return "git-checkout-missing"
    if "process-missing" in lowered and "process-list" in lowered:
        return "process-list-denied"
    if "canceled: process work was canceled by signal 15" in lowered:
        return "timeout-budget"
    return None


def classify_mode_failure(text):
    """A test failure whose assertion shows a setuid/setgid mode bit went missing."""
    lowered = (text or "").lower()
    if "setuid" in lowered or "setgid" in lowered or "0o4000" in lowered or "0o2000" in lowered:
        return "setid-mode-stripped"
    if "0o7777" in lowered or "4751" in lowered or "0o7777" in lowered:
        return "setid-mode-stripped"
    return None


def is_host_limit(outcome, reason, test_id=None, allowlist=None):
    """True when a re-run outcome is a host limitation rather than a result.

    A `failed` outcome is host-blocked only when its test ID is explicitly in
    FAILED_RERUN_HOST_LIMIT_ALLOWLIST (or the passed `allowlist`) *and* the
    reason classifies as a residual process-list or toolchain/xcrun denial.
    Free text alone -- for example `operation not permitted`, which classifies
    as sandbox-denied -- can never turn a failed rerun into a host limit; it
    stays a genuine failure."""
    lowered = (reason or "").lower()
    allowed = FAILED_RERUN_HOST_LIMIT_ALLOWLIST if allowlist is None else allowlist
    if outcome == "cancelled":
        return True
    if outcome == "skipped":
        if "utf-8" in lowered or "eilseq" in lowered:
            return True
        if "pid namespace" in lowered:
            return True
        return False
    if outcome == "failed":
        if test_id is None or test_id not in allowed:
            return False
        return classify_environment(reason) in FAILED_RERUN_HOST_LIMIT_CLASSES
    return False


def cmd_report(args):
    rows = nonpassing_outcomes(args.reference_native)
    reruns = {}
    for path in sorted(Path(args.reruns).glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("schema") != SCHEMA_RERUN:
            continue
        for test_id, item in record["outcomes"].items():
            reruns.setdefault(test_id, {})[record["variant"]] = dict(
                item, variant=record["variant"], root=record["root"], receipt=path.name)
    table = []
    for row in rows:
        candidates = reruns.get(row["test_id"], {})
        original_env = row["reference_blocked_reason"] or classify_environment(row["reference_reason"]) or ""
        if not original_env and row["reference_reason"]:
            original_env = classify_mode_failure(row["reference_reason"]) or ""
        if row["reference_outcome"] == "timed_out" and not original_env:
            original_env = "timeout-budget"
        # The `git` variant is the primary improved environment: it removes the
        # sandbox confinement and gives the disposable target tree the git
        # checkout its dev/formal tests expect, with HOME/TMPDIR/work under the
        # ignored per-worktree .work/ scratch. `qualified` (short /tmp scratch)
        # additionally changes the scratch volume group to `wheel`, which strips
        # setgid bits and makes unrelated setgid cases fail, so it is never
        # treated as a superset; it only corroborates passes that the deep
        # scratch path obstructs (the chgrp path-depth fixtures below).
        primary = candidates.get("git")
        if primary is None:
            primary = candidates.get("unconfined") or candidates.get("qualified")
        rerun = primary
        rerun_outcome = rerun["outcome"] if rerun else ""
        rerun_reason = (rerun or {}).get("reason", "")
        rerun_variant = rerun["variant"] if rerun else ""
        variant_outcomes = {
            name: candidates[name]["outcome"]
            for name in ("unconfined", "git", "qualified") if name in candidates
        }
        notes = ""
        if rerun is None:
            proposed = "host-blocked" if original_env else "required-parity"
        elif rerun_outcome == "passed":
            proposed = "environment-resolved"
        elif rerun_outcome == "skipped" or is_host_limit(rerun_outcome, rerun_reason, row["test_id"]):
            # A skipped body is not a pass: the improved environment lifted the
            # sandbox denial but the host still cannot represent the fixture.
            proposed = "host-blocked"
        elif row["test_id"] in PATH_DEPTH_FIXTURES:
            # The fixture walks a fixed number of `..` past the scene cwd; a
            # deep per-worktree scratch resolves that to a real ancestor and
            # the chgrp traversal exceeds the 5s budget, while a short scratch
            # reaches `/` and the preserve-root refusal passes.
            passed_elsewhere = [name for name in ("qualified", "unconfined", "git")
                                if candidates.get(name, {}).get("outcome") == "passed"]
            if passed_elsewhere:
                rerun = candidates[passed_elsewhere[0]]
                rerun_variant = rerun["variant"]
                rerun_outcome = rerun["outcome"]
                rerun_reason = rerun.get("reason", "")
                proposed = "environment-resolved"
                notes = "host-path-depth: timed out under the deep scratch path, passed under short scratch (%s)" % rerun_variant
            else:
                proposed = "genuine-failure"
        elif row["test_id"] in HOST_FILESYSTEM_FIXTURES:
            proposed = "host-blocked"
            notes = ("host-filesystem-sensitive: host filesystem updates atime on read; "
                     "improved-variant reruns alternate (unconfined passed "
                     "test_cp_preserves_timestamps_captured_before_source_reads, qualified "
                     "passed test_cp_preserve_mode_and_nanosecond_times, git failed both), "
                     "so it is not a BXSH contract")
        else:
            # Still failing under the improved environment with no known host
            # limit: a genuine reference failure.
            proposed = "genuine-failure"
        if proposed == "host-blocked" and rerun_outcome == "skipped":
            detail = (rerun_reason or "").strip()
            notes = "host limit: the improved environment lifts the confinement but the fixture is skipped: %s" % detail[:160]
        category = "genuine-reference-behavior" if proposed == "genuine-failure" else "environment-induced"
        environment_class = original_env
        if not environment_class:
            if proposed == "environment-resolved":
                # The frozen T03b run failed without a recognised confinement
                # marker; the improved environment resolved it.
                environment_class = ("host-path-depth" if row["test_id"] in PATH_DEPTH_FIXTURES
                                     else "confined-environment-divergence")
            elif proposed == "host-blocked":
                environment_class = ("host-filesystem-sensitive"
                                     if row["test_id"] in HOST_FILESYSTEM_FIXTURES else "host-limit")
            elif proposed == "genuine-failure":
                environment_class = "host-filesystem-sensitive"
        evidence = (row["reference_reason"] or "")[:240].replace("\n", " ")
        rerun_evidence = (rerun_reason or "")[:240].replace("\n", " ")
        table.append({
            "test_id": row["test_id"],
            "root": row["root"],
            "reference_outcome": row["reference_outcome"],
            "reference_blocked_reason": row["reference_blocked_reason"] or "",
            "category": category,
            "environment_class": environment_class or "",
            "proposed_status": proposed,
            "rerun_variant": rerun_variant,
            "rerun_outcome": rerun_outcome,
            "rerun_unconfined": variant_outcomes.get("unconfined", ""),
            "rerun_git": variant_outcomes.get("git", ""),
            "rerun_qualified": variant_outcomes.get("qualified", ""),
            "reference_evidence": evidence,
            "rerun_evidence": rerun_evidence,
            "notes": notes,
        })
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    header = ["test_id", "root", "reference_outcome", "reference_blocked_reason", "category",
              "environment_class", "proposed_status", "rerun_variant", "rerun_outcome",
              "rerun_unconfined", "rerun_git", "rerun_qualified", "reference_evidence",
              "rerun_evidence", "notes"]
    with out.open("w", encoding="utf-8") as handle:
        handle.write("\t".join(header) + "\n")
        for item in table:
            handle.write("\t".join(str(item[column]).replace("\t", " ") for column in header) + "\n")

    def tally(field):
        counts = {}
        for item in table:
            value = item[field] or "-"
            counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    summary = {
        "schema": SCHEMA_DISPOSITION,
        "rows": len(table),
        "by_reference_disposition": {
            "failed": sum(1 for r in rows if r["reference_outcome"] == "failed" and not r["reference_blocked_reason"]),
            "host-blocked": sum(1 for r in rows if r["reference_blocked_reason"]),
            "timed_out": sum(1 for r in rows if r["reference_outcome"] == "timed_out"),
        },
        "by_category": tally("category"),
        "by_environment_class": tally("environment_class"),
        "by_proposed_status": tally("proposed_status"),
        "by_rerun_outcome": tally("rerun_outcome"),
        "by_proposed_status_and_rerun_outcome": {
            key: sum(1 for item in table
                     if "%s|%s" % (item["proposed_status"], item["rerun_outcome"] or "-") == key)
            for key in sorted({ "%s|%s" % (item["proposed_status"], item["rerun_outcome"] or "-") for item in table })
        },
        "by_rerun_variant_outcome": {"unconfined": {}, "git": {}, "qualified": {}},
        "rerun_covered": sum(1 for item in table if item["rerun_variant"]),
    }
    for variant in ("unconfined", "git", "qualified"):
        counts = {}
        for path in sorted(Path(args.reruns).glob("*.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            if record.get("schema") != SCHEMA_RERUN or record["variant"] != variant:
                continue
            for item in record["outcomes"].values():
                counts[item["outcome"]] = counts.get(item["outcome"], 0) + 1
        summary["by_rerun_variant_outcome"][variant] = dict(sorted(counts.items()))
    Path(args.summary).write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1, sort_keys=True))


def cmd_self_test(args):
    """Negative and positive controls for the disposition classifier.

    Proves that a failed re-run is never turned into host-blocked by free text
    alone: a failed rerun whose output contains `operation not permitted`, or
    `process-list`, stays a genuine failure unless its test ID is explicitly
    allow-listed. Exercises the allow-list escape hatch with a synthetic ID so
    the branch is tested without authorising any real test ID.
    """
    controls = []

    def check(name, condition, detail):
        controls.append({"control": name, "ok": bool(condition), "detail": detail})

    synthetic_id = "synth/tests/test-a.xsh::failed_process_list_allowlisted"
    allowlist = frozenset({synthetic_id})
    operation_text = '{"detail": "open failed: operation not permitted", "kind": "test_failure"}'
    process_text = '{"detail": "process-list denied by sandbox", "kind": "test_failure"}'
    xcrun_text = '{"detail": "xcrun_db cache file could not be created", "kind": "test_failure"}'

    # 1. Direct controls on is_host_limit with the committed empty allow-list.
    check("failed-operation-not-permitted-not-host-limit",
          not is_host_limit("failed", operation_text, "core/tests/test-x.sh::t"),
          "failed rerun containing 'operation not permitted' is not a host limit")
    check("failed-process-list-not-allowlisted-not-host-limit",
          not is_host_limit("failed", process_text, "core/tests/test-x.sh::t"),
          "failed rerun containing 'process-list' without an allow-list entry is not a host limit")
    check("failed-xcrun-not-allowlisted-not-host-limit",
          not is_host_limit("failed", xcrun_text, "core/tests/test-x.sh::t"),
          "failed rerun containing xcrun cache text without an allow-list entry is not a host limit")
    check("failed-process-list-allowlisted-is-host-limit",
          is_host_limit("failed", process_text, synthetic_id, allowlist=allowlist),
          "explicit allow-list entry plus process-list denial is a host limit")
    check("failed-xcrun-allowlisted-is-host-limit",
          is_host_limit("failed", xcrun_text, synthetic_id, allowlist=allowlist),
          "explicit allow-list entry plus xcrun denial is a host limit")
    check("failed-operation-not-permitted-allowlisted-still-not-host-limit",
          not is_host_limit("failed", operation_text, synthetic_id, allowlist=allowlist),
          "sandbox-denied text is never a host-limit class, even when allow-listed")
    check("skipped-utf8-is-host-limit",
          is_host_limit("skipped", '{"detail": "the filesystem refuses file names that are not valid UTF-8"}', "core/tests/test-x.sh::t"),
          "non-UTF-8 skip remains host-blocked")
    check("skipped-pid-namespace-is-host-limit",
          is_host_limit("skipped", '{"detail": "process group is outside the PID namespace"}', "core/tests/test-x.sh::t"),
          "PID namespace skip remains host-blocked")
    check("skipped-other-is-not-host-limit",
          not is_host_limit("skipped", '{"detail": "unrelated fixture skip"}', "core/tests/test-x.sh::t"),
          "other skips are not inferred to be host limits")
    check("cancelled-is-host-limit",
          is_host_limit("cancelled", '{"detail": "cancelled: process work was canceled by signal 15"}', "core/tests/test-x.sh::t"),
          "cancelled rerun remains host-blocked")
    check("passed-is-not-host-limit",
          not is_host_limit("passed", "", "core/tests/test-x.sh::t"),
          "passed rerun is not a host limit")

    # 2. End-to-end controls through cmd_report over synthetic receipts.
    frozen = {
        "synth/tests/test-a.xsh::failed_operation_not_permitted": {
            "outcome": "failed", "reason": operation_text, "blocked_reason": "", "rerun": ("failed", operation_text),
        },
        "synth/tests/test-a.xsh::failed_process_list_not_allowlisted": {
            "outcome": "failed", "reason": process_text, "blocked_reason": "", "rerun": ("failed", process_text),
        },
        synthetic_id: {
            "outcome": "failed", "reason": process_text, "blocked_reason": "process-list-denied", "rerun": ("failed", process_text),
        },
        "synth/tests/test-a.xsh::skipped_utf8": {
            "outcome": "failed", "reason": "sandbox denied", "blocked_reason": "sandbox-denied",
            "rerun": ("skipped", '{"detail": "the filesystem refuses file names that are not valid UTF-8"}'),
        },
        "synth/tests/test-a.xsh::passed_after_improved": {
            "outcome": "failed", "reason": "sandbox denied", "blocked_reason": "sandbox-denied",
            "rerun": ("passed", ""),
        },
        "synth/tests/test-a.xsh::failed_timeout": {
            "outcome": "timed_out", "reason": "timeout", "blocked_reason": "",
            "rerun": ("failed", '{"detail": "timeout: process timed out", "kind": "test_failure"}'),
        },
    }
    expected = {
        "synth/tests/test-a.xsh::failed_operation_not_permitted": "genuine-failure",
        "synth/tests/test-a.xsh::failed_process_list_not_allowlisted": "genuine-failure",
        synthetic_id: "genuine-failure",
        "synth/tests/test-a.xsh::skipped_utf8": "host-blocked",
        "synth/tests/test-a.xsh::passed_after_improved": "environment-resolved",
        "synth/tests/test-a.xsh::failed_timeout": "genuine-failure",
    }

    def run_report(work):
        out = work / "disposition.tsv"
        summary = work / "summary.json"
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_report(argparse.Namespace(
                reference_native=str(work / "native"), reruns=str(work / "reruns"),
                out=str(out), summary=str(summary)))
        lines = out.read_text(encoding="utf-8").splitlines()
        header = lines[0].split("\t")
        rows = {}
        for line in lines[1:]:
            values = line.split("\t")
            row = dict(zip(header, values))
            rows[row["test_id"]] = row
        return rows, json.loads(summary.read_text(encoding="utf-8"))

    global FAILED_RERUN_HOST_LIMIT_ALLOWLIST
    saved_allowlist = FAILED_RERUN_HOST_LIMIT_ALLOWLIST
    try:
        with tempfile.TemporaryDirectory(prefix="reference-recheck-selftest-") as tmp:
            work = Path(tmp)
            (work / "native").mkdir()
            (work / "reruns").mkdir()
            origins = [{"outcome": item["outcome"], "test_id": test_id,
                        **(({"reason": item["reason"]} if item["reason"] else {})),
                        **(({"blocked_reason": item["blocked_reason"]} if item["blocked_reason"] else {}))}
                       for test_id, item in sorted(frozen.items())]
            (work / "native" / "synth__tests.jsonl").write_text(
                json.dumps({"root": "synth/tests", "path": "synth/tests/test-a.xsh", "outcomes": origins}) + "\n",
                encoding="utf-8")
            rerun_outcomes = {test_id: {"outcome": item["rerun"][0],
                                       **(({"reason": item["rerun"][1]}) if item["rerun"][1] else {})}
                              for test_id, item in sorted(frozen.items())}
            (work / "reruns" / "git-synth.json").write_text(
                json.dumps({"schema": SCHEMA_RERUN, "variant": "git", "root": "synth/tests", "outcomes": rerun_outcomes}) + "\n",
                encoding="utf-8")
            rows, summary = run_report(work)
            for test_id, want in expected.items():
                got = rows[test_id]["proposed_status"]
                check("report:%s" % test_id.split("::")[-1], got == want,
                      "proposed_status=%s expected=%s" % (got, want))
            check("report:operation-not-permitted-category",
                  rows["synth/tests/test-a.xsh::failed_operation_not_permitted"]["category"] == "genuine-reference-behavior",
                  "category=%s" % rows["synth/tests/test-a.xsh::failed_operation_not_permitted"]["category"])
            check("report:process-list-not-allowlisted-category",
                  rows["synth/tests/test-a.xsh::failed_process_list_not_allowlisted"]["category"] == "genuine-reference-behavior",
                  "category=%s" % rows["synth/tests/test-a.xsh::failed_process_list_not_allowlisted"]["category"])
            check("report:genuine-failure-count",
                  summary["by_proposed_status"].get("genuine-failure") == 4,
                  "by_proposed_status=%s" % json.dumps(summary["by_proposed_status"], sort_keys=True))
            # With an explicit allow-list entry the same process-list failure is
            # classified host-blocked; operation not permitted stays genuine.
            FAILED_RERUN_HOST_LIMIT_ALLOWLIST = allowlist
            rows_allowed, summary_allowed = run_report(work)
            check("report:allowlisted-process-list-failed-becomes-host-blocked",
                  rows_allowed[synthetic_id]["proposed_status"] == "host-blocked",
                  "proposed_status=%s" % rows_allowed[synthetic_id]["proposed_status"])
            check("report:allowlisted-operation-not-permitted-stays-genuine-failure",
                  rows_allowed["synth/tests/test-a.xsh::failed_operation_not_permitted"]["proposed_status"] == "genuine-failure",
                  "proposed_status=%s" % rows_allowed["synth/tests/test-a.xsh::failed_operation_not_permitted"]["proposed_status"])
            check("report:allowlisted-genuine-failure-count",
                  summary_allowed["by_proposed_status"].get("genuine-failure") == 3,
                  "by_proposed_status=%s" % json.dumps(summary_allowed["by_proposed_status"], sort_keys=True))
    finally:
        FAILED_RERUN_HOST_LIMIT_ALLOWLIST = saved_allowlist

    record = {
        "schema": "transfusion.t06.reference-recheck-selftest/v1",
        "allowlist_committed": sorted(saved_allowlist),
        "allowlist_synthetic": sorted(allowlist),
        "controls": controls,
        "controls_count": len(controls),
        "failed_controls": [item["control"] for item in controls if not item["ok"]],
        "all_ok": all(item["ok"] for item in controls),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "controls": len(controls), "all_ok": record["all_ok"]}, sort_keys=True))
    return 0 if record["all_ok"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    select = sub.add_parser("select")
    select.add_argument("--reference-native", required=True)
    select.add_argument("--out", required=True)
    select.set_defaults(func=cmd_select)

    run = sub.add_parser("run")
    run.add_argument("--variant", required=True, choices=("unconfined", "git", "qualified"))
    run.add_argument("--root", required=True)
    run.add_argument("--ids", required=True)
    run.add_argument("--source", required=True)
    run.add_argument("--reference-dir", required=True)
    run.add_argument("--scratch", required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--jobs", type=int, default=8)
    run.add_argument("--per-test-timeout", type=float, default=120)
    run.add_argument("--watchdog", type=float, default=1800)
    run.set_defaults(func=cmd_run)

    report = sub.add_parser("report")
    report.add_argument("--reference-native", required=True)
    report.add_argument("--reruns", required=True)
    report.add_argument("--out", required=True)
    report.add_argument("--summary", required=True)
    report.set_defaults(func=cmd_report)

    selftest = sub.add_parser("self-test", help="negative and positive controls for the disposition classifier")
    selftest.add_argument("--out", required=True)
    selftest.set_defaults(func=cmd_self_test)

    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
