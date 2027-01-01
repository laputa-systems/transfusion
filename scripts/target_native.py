#!/usr/bin/env python3
"""Native test-body reference outcomes for the frozen XSH target (T03b).

Runs the pinned Rust `xsht test` over the frozen target roots in a disposable
copy of the target tree, confined by a macOS sandbox profile, and freezes the
lifecycle outcome of every native test body declared under those roots.

The native test-body denominator is separate from the sweep-script and
core-check denominators: a native test body is a `test NAME { ... }`
declaration run by `xsht test`, never a script's top level.

Scope is macOS arm64 only. Nothing here claims Linux parity or inherits a
BPOZ outcome.

Commands:
    record    run the reference `xsht test` over the frozen roots and write
              receipts (resumable, incremental)
    verify    re-check the receipts on disk against the inventory
    compare   run a candidate xsht over selected files and judge its outcomes
              against the frozen receipts
    self-test negative controls: a mutated runner and tampered receipts go red
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import target_contract as tc  # noqa: E402
import target_runner as tr  # noqa: E402
import oracle  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = REPO / ".work/xsh-ref"
DEFAULT_REFERENCE_DIR = REPO / ".work/ref"
DEFAULT_INVENTORY = REPO / "apps/bxsh/compat/inventory"
DEFAULT_OUT = REPO / "apps/bxsh/compat/reference/native"
RUN_ROOT = REPO / ".work/t03b/native-run"
WORK_TREE = RUN_ROOT / "work"

ROOT_SCHEMA = "transfusion.compat.native-root-receipt/v1"
FILE_SCHEMA = "transfusion.compat.native-file-receipt/v1"
VERIFY_SCHEMA = "transfusion.compat.native-verify/v1"
COMPARE_SCHEMA = "transfusion.compat.native-compare/v1"
CONTROLS_SCHEMA = "transfusion.compat.native-negative-controls/v1"

NORMALIZATION_ID = "transfusion-native-normalize/v3"
DEFAULT_PER_TEST_TIMEOUT = 60.0
DEFAULT_WATCHDOG = 1800.0
DEFAULT_JOBS = 16

OUTCOMES = ("passed", "failed", "skipped", "timed_out", "cancelled", "not_executed")
# A host-blocked outcome is a raw `failed` whose evidence names a host or
# isolation-policy denial rather than target script semantics. It is kept
# apart from failures and never promoted to a pass.
DISPOSITIONS = OUTCOMES + ("host-blocked",)

# The frozen target roots named by the ticket. Every other root that `xsht`
# discovers at the target is recorded too and counted separately.
TARGET_ROOTS = ("tests/xsh", "core/tests")

RESULT_LINE = re.compile(
    r"^(?P<id>\S.*?) \.\.\. (?P<label>ok|failed|skipped|timed out|cancelled|not executed|FAILED)"
    r"(?:: (?P<detail>.*?))? \d+(?:\.\d+)?(?:ms|s)\s*$"
)
DETAIL_PATH = re.compile(r"/(?:[^\s:'\"]+/)*[^\s:'\"]+")


def root_slug(root):
    return root.replace("/", "__")


def read_tsv(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    columns = lines[0].split("\t")
    return [dict(zip(columns, line.split("\t"))) for line in lines[1:] if line]


def native_file(test_id):
    return test_id.split("::", 1)[0]


def load_native_inventory(inventory_dir):
    inventory = Path(inventory_dir)
    rows = read_tsv(inventory / "native-tests.tsv")
    by_root = {}
    by_file = {}
    for row in rows:
        by_root.setdefault(row["root"], []).append(row["test_id"])
        by_file.setdefault(native_file(row["test_id"]), []).append(row["test_id"])
    summary = json.loads((inventory / "summary.json").read_text(encoding="utf-8"))
    return by_root, by_file, summary


def compact_native_record(record):
    """Drop outcome fields derivable from the record itself (name from
    test_id, disposition from outcome and blocked_reason, null reason_kind) so
    the frozen JSONL receipts stay below the repository large-file guard."""
    out = dict(record)
    outcomes = []
    for entry in record.get("outcomes", []):
        item = {"test_id": entry["test_id"], "outcome": entry["outcome"]}
        if entry.get("reason_kind") is not None:
            item["reason_kind"] = entry["reason_kind"]
        for key in ("blocked_reason", "reason"):
            if key in entry:
                item[key] = entry[key]
        outcomes.append(item)
    out["outcomes"] = outcomes
    return out


def expand_native_record(record):
    out = dict(record)
    outcomes = []
    for entry in record.get("outcomes", []):
        item = dict(entry)
        test_id = item.get("test_id", "")
        if "name" not in item:
            item["name"] = test_id.split("::", 1)[1] if "::" in test_id else test_id
        if "reason_kind" not in item:
            item["reason_kind"] = None
        if "disposition" not in item:
            item["disposition"] = ("host-blocked" if item.get("outcome") == "failed"
                                   and item.get("blocked_reason") else item.get("outcome"))
        outcomes.append(item)
    out["outcomes"] = outcomes
    return out


def read_native_records(path):
    return [expand_native_record(record) for record in tr.read_records(path)]


def write_native_records(path, records):
    ordered = sorted(records, key=lambda record: record.get("case_id", ""))
    data = "".join(json.dumps(compact_native_record(record), sort_keys=True, ensure_ascii=False) + "\n"
                   for record in ordered).encode("utf-8")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(ordered), tr.sha256_bytes(data)


def host_path_substitutions(source=None):
    """Host paths that may appear in bounded evidence text, plus the source
    tree placeholder for native runs."""
    extra = []
    if source is not None:
        extra = [(str(source), "<source>"), (str(Path(source).resolve()), "<source>")]
    return tr.host_path_substitutions(extra=extra)


def normalize_text(text, substitutions):
    for needle, replacement in substitutions:
        text = text.replace(needle, replacement)
    return tr.normalize_host_paths_text(text)


def normalize_output(text, substitutions):
    """Stable view of `xsht test` stdout: per-test timing removed and lines
    sorted, because parallel workers interleave in wall-clock order."""
    lines = []
    for line in text.splitlines():
        match = RESULT_LINE.match(line)
        if match:
            label = match.group("label")
            detail = match.group("detail")
            line = "%s ... %s%s" % (match.group("id"), label, (": " + detail) if detail else "")
        line = normalize_text(line, substitutions)
        lines.append(line)
    return "\n".join(sorted(lines))


def parse_events(path, expected_ids):
    """Validate the schema-1 lifecycle stream. Returns (events_summary,
    problems). Any malformed, missing, duplicated or out-of-order record is a
    problem; a partial stream never passes."""
    problems = []
    outcomes = {}
    run_id = None
    started = False
    finished = False
    finished_record = None
    selected = None
    if not path.exists():
        return None, ["missing events file"]
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        return None, ["empty events file"]
    for index, line in enumerate(lines):
        if not line.strip():
            problems.append("blank event line %d" % (index + 1))
            continue
        try:
            event = json.loads(line)
        except ValueError as error:
            problems.append("malformed event line %d: %s" % (index + 1, error))
            continue
        if not isinstance(event, dict) or event.get("schema") != 1:
            problems.append("event line %d has unknown schema" % (index + 1))
            continue
        kind = event.get("event")
        if run_id is None:
            run_id = event.get("run_id")
        elif event.get("run_id") != run_id:
            problems.append("event line %d has a different run_id" % (index + 1))
        if finished:
            problems.append("event after run_finished at line %d" % (index + 1))
        if kind == "run_started":
            if started or index != 0:
                problems.append("run_started must be the first and only start row")
            started = True
            selected = event.get("selected")
            if not isinstance(selected, list):
                problems.append("run_started selected is not a list")
                selected = []
            if expected_ids is not None and list(selected) != list(expected_ids):
                problems.append("run_started selected ids differ from the requested set (%d vs %d)"
                                % (len(selected), len(expected_ids)))
        elif kind == "case_started":
            case_id = event.get("case_id")
            if not isinstance(case_id, str):
                problems.append("case_started without case_id at line %d" % (index + 1))
            elif selected is not None and case_id not in selected:
                problems.append("case_started for unselected id %s" % case_id)
        elif kind == "case_finished":
            case_id = event.get("case_id")
            outcome = event.get("outcome")
            if outcome not in OUTCOMES:
                problems.append("case_finished with unknown outcome %r at line %d" % (outcome, index + 1))
                continue
            if not isinstance(case_id, str):
                problems.append("case_finished without case_id at line %d" % (index + 1))
                continue
            if case_id in outcomes:
                problems.append("duplicate terminal outcome for %s" % case_id)
                continue
            reason = event.get("reason")
            reason_kind = None
            if isinstance(reason, dict):
                reason_kind = reason.get("kind")
            outcomes[case_id] = {
                "outcome": outcome,
                "reason_kind": reason_kind,
                "reason": json.dumps(reason, sort_keys=True, ensure_ascii=False) if reason else None,
            }
        elif kind == "run_finished":
            finished = True
            finished_record = event
        else:
            problems.append("unknown event kind %r at line %d" % (kind, index + 1))
    if not started:
        problems.append("no run_started row")
    if not finished:
        problems.append("no run_finished row")
    if selected is not None:
        missing = sorted(set(selected) - set(outcomes))
        extra = sorted(set(outcomes) - set(selected))
        if missing:
            problems.append("%d selected ids have no terminal outcome (first: %s)" % (len(missing), missing[0]))
        if extra:
            problems.append("%d terminal outcomes for unselected ids (first: %s)" % (len(extra), extra[0]))
    counts = Counter(entry["outcome"] for entry in outcomes.values())
    summary = {
        "run_id": run_id,
        "outcomes": outcomes,
        "counts": {name: counts.get(name, 0) for name in OUTCOMES},
        "finished": finished_record,
    }
    return summary, problems


def exact_set_skip_only(summary):
    """True when every non-passed outcome is a skip: an exact selected set with
    a skip is an incomplete scope that xsht reports with exit 2 and no reason."""
    counts = summary.get("counts", {})
    return (counts.get("skipped", 0) > 0
            and not any(counts.get(name, 0) for name in ("failed", "timed_out", "cancelled", "not_executed")))


def check_finished_agrees(summary, exit_code):
    """The runner's exit status must agree with the final lifecycle row."""
    problems = []
    final = summary.get("finished")
    if not isinstance(final, dict):
        return ["no run_finished row to compare with the exit status"]
    status = final.get("status")
    if status != exit_code:
        problems.append("run_finished status %r differs from exit %r" % (status, exit_code))
    for name in OUTCOMES:
        if final.get("counts", {}).get(name) != summary["counts"].get(name):
            problems.append("run_finished counts %s differs from the event stream" % name)
    if final.get("completed") != sum(summary["counts"].values()):
        problems.append("run_finished completed count differs from terminal outcomes")
    if final.get("reason") is not None and exit_code == 0:
        problems.append("run_finished carries a reason but the process exited 0")
    if exit_code not in (0, 1, 2):
        problems.append("unexpected xsht exit status %r" % exit_code)
    if exit_code == 2 and not any(summary["counts"][name] for name in ("failed", "timed_out", "cancelled", "not_executed")):
        # xsht exits 2 for an exact set that contains a skip: the scope is
        # incomplete and carries no reason row. That is a classified skip,
        # never a pass; any other reasonless exit 2 is a problem.
        if final.get("reason") is None and not exact_set_skip_only(summary):
            problems.append("exit 2 without a recorded reason")
    return problems


def prepare_work_tree(source):
    """A disposable copy of the frozen target used as xsht's project root."""
    if WORK_TREE.exists():
        return WORK_TREE
    WORK_TREE.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, WORK_TREE, symlinks=True)
    return WORK_TREE


def restore_work_tree(source, changes):
    """Undo recorded changes in the disposable tree so each root starts clean."""
    for change in changes:
        path = WORK_TREE / change["path"]
        original = Path(source) / change["path"]
        if change["change"] in ("created", "kind-changed"):
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
        if original.exists() and original.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, path)


def sandbox_profile(work, extra_roots):
    lines = [tr.SANDBOX_PROFILE.format(work=os.path.realpath(str(work)))]
    for root in extra_roots:
        lines.append('(allow file-write* (subpath "%s"))\n' % os.path.realpath(str(root)))
    return "".join(lines).encode("utf-8")


def is_scratch_change(path):
    return path == ".work" or path.startswith(".work/")


def run_root(root, ids, xsht, xsht_sha, source, run_base, per_test_timeout, watchdog, jobs,
             keep=False, pre_created_work=None, xsh=None):
    """Run `xsht test` over one root in its own confined workdir.

    Native tests resolve `xsh`/`xsht` through xsht's `test_binary`: the sibling
    of the running xsht binary first, then PATH. The pinned reference binaries
    live together in the reference directory, so no PATH wiring of the
    interpreter is added; that resolution is recorded in the receipt."""
    base = Path(run_base)
    if base.exists():
        shutil.rmtree(base)
    (base / "tmp").mkdir(parents=True)
    (base / "home").mkdir()
    wires = base / "wires"
    tr.tripwires(wires, base / "tripwire.log")
    tr.fixture_wires(wires, tr.FIXTURE_TOOLS)
    work = pre_created_work or (base / "work")
    # xsht needs the whole project tree as cwd. Callers share one disposable
    # copy across roots, created once per run.
    if pre_created_work is None:
        shutil.copytree(source, work, symlinks=True)
    ids_file = base / "ids.json"
    ids_file.write_text(json.dumps(list(ids), ensure_ascii=False) + "\n", encoding="utf-8")
    events = base / "events.jsonl"
    profile = sandbox_profile(work, [base])
    profile_path = base / "sandbox.sb"
    profile_path.write_bytes(profile)
    env = tr.base_env(work, wires)
    env["HOME"] = str(base / "home")
    env["TMPDIR"] = str(base / "tmp")
    tr.give(base)
    tr.give(work)
    command = tr.confine([
        str(xsht), "test", "--events-jsonl", str(events), "--exact-ids-file", str(ids_file),
        "--timeout", "%gs" % per_test_timeout, "-j", str(jobs),
    ], profile_path, [work, base])
    problems = []
    before = tr.snapshot(work, problems)
    staged_problems = list(problems)
    started = time.monotonic()
    child = subprocess.Popen(
        command, cwd=str(work), env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, restore_signals=True,
    )
    captured_problems = []
    captured = tr.collect(child, watchdog, captured_problems)
    elapsed = time.monotonic() - started
    post_problems = []
    after = tr.snapshot(work, post_problems)
    changes = tr.effect_changes(before, after)
    termination = tr.termination_of(captured)
    substitutions = [
        (str(xsht), "<tool>"), (str(Path(xsht).resolve()), "<tool>"),
        (str(work), "<work>"), (str(Path(work).resolve()), "<work>"),
        (str(base), "<run>"), (str(base.resolve()), "<run>"),
    ]
    tools = {
        "xsht": {"path": "<tool>", "sha256": xsht_sha, "size": Path(xsht).stat().st_size},
    }
    helper = Path(xsht).parent / "xsh-test-helper"
    if helper.is_file():
        substitutions.append((str(helper), "<helper>"))
        tools["xsh-test-helper"] = {
            "path": "<helper>",
            "sha256": oracle.sha256_file(helper),
            "size": helper.stat().st_size,
            "resolution": "sibling-of-xsh",
        }
    if xsh is not None and Path(xsh).is_file():
        substitutions += [(str(xsh), "<xsh>"), (str(Path(xsh).resolve()), "<xsh>")]
        tools["xsh"] = {
            "path": "<xsh>",
            "sha256": oracle.sha256_file(Path(xsh)),
            "size": Path(xsh).stat().st_size,
            "resolution": "sibling-of-xsht",
        }
    for name, path in sorted(tr.FIXTURE_TOOLS.items()):
        substitutions.append((str(Path(path).resolve()), "<%s>" % name))
        substitutions.append((str(path), "<%s>" % name))
    substitutions += host_path_substitutions(source)
    substitutions = sorted(set(substitutions), key=lambda pair: -len(pair[0]))
    stdout_text = captured.stdout.decode("utf-8", "backslashreplace")
    stderr_text = captured.stderr.decode("utf-8", "backslashreplace")
    normalized_stdout = normalize_output(stdout_text, substitutions)
    normalized_stderr = normalize_text(stderr_text, substitutions)
    record = {
        "schema": ROOT_SCHEMA,
        "record_kind": "root-run",
        "case_id": "native-root/" + root,
        "root": root,
        "denominator": "native-test-body",
        "disposition": "native-test-body",
        "runner": {"tool": "xsht", "sha256": xsht_sha, "argv": ["xsht", "test", "--events-jsonl", "<events>",
                                                               "--exact-ids-file", "<ids>", "--timeout",
                                                               "%gs" % per_test_timeout, "-j", str(jobs)]},
        "normalization": NORMALIZATION_ID,
        "tools": tools,
        "confinement": {
            "kind": tr.CONFINEMENT,
            "profile_sha256": tr.sha256_bytes(tr.profile_bytes(sandbox_profile(work, [base]))),
            "canonical_profile_sha256": tr.sha256_bytes(tr.profile_bytes(sandbox_profile("<work>", ["<run>"]))),
            "write_roots": ["work", "run"],
            "network": "denied",
            "system_path": tr.SYSTEM_PATH,
            "watchdog_seconds": watchdog,
            "per_test_timeout_seconds": per_test_timeout,
            "output_limit_bytes": tr.OUTPUT_LIMIT,
            "env_placeholders": ["<work>", "<run>", "<tool>", "<xsh>", "<helper>", "<python3>", "<openssl>"],
        },
        "selected_ids": len(ids),
        "expected_ids_sha256": tr.sha256_bytes(("".join(i + "\n" for i in sorted(ids))).encode("utf-8")),
        "termination": termination,
        "exit": captured.status if termination["kind"] == "exit" else None,
        "elapsed_seconds_bucket": round(elapsed),
        "stdout": {
            "bytes": len(captured.stdout),
            "sha256": tr.sha256_bytes(captured.stdout),
            "truncated": len(captured.stdout) > tr.OUTPUT_LIMIT,
            "normalized_sorted_sha256": tr.sha256_bytes(normalized_stdout.encode("utf-8")),
            "normalized_head": normalized_stdout[:tr.EVIDENCE_HEAD_BYTES],
        },
        "stderr": {
            "bytes": len(captured.stderr),
            "sha256": tr.sha256_bytes(captured.stderr),
            "truncated": len(captured.stderr) > tr.OUTPUT_LIMIT,
            "normalized_sha256": tr.sha256_bytes(normalized_stderr.encode("utf-8")),
            "normalized_head": normalized_stderr[:tr.EVIDENCE_HEAD_BYTES],
        },
        "effects": {
            "count": len(changes),
            "changes": changes[:tr.EFFECT_LIMIT],
            "omitted": max(0, len(changes) - tr.EFFECT_LIMIT),
            # Native test bodies create scratch under the project's ignored
            # `.work/`; those writes stay inside the disposable tree, are
            # restored after the root run, and are recorded as scratch rather
            # than as an unexpected workspace effect.
            "disposable_scratch": sorted(c["path"] for c in changes if is_scratch_change(c["path"])),
            "outside_scratch": sorted(c["path"] for c in changes if not is_scratch_change(c["path"])),
        },
        "problems": staged_problems + captured_problems + post_problems,
        "events_sha256": tr.sha256_bytes(events.read_bytes()) if events.exists() else None,
    }
    summary = None
    event_problems = []
    if events.exists():
        summary, event_problems = parse_events(events, ids)
        if summary is not None:
            record["events"] = {
                "run_id": summary["run_id"],
                "counts": summary["counts"],
                "finished": summary["finished"],
            }
            record["problems"] += event_problems
            disposition_counts = Counter()
            blocked = Counter()
            for entry in summary["outcomes"].values():
                disposition, blocked_reason = classify_outcome(entry["outcome"], entry.get("reason"))
                disposition_counts[disposition] += 1
                if blocked_reason:
                    blocked[blocked_reason] += 1
            record["dispositions"] = {name: disposition_counts.get(name, 0) for name in DISPOSITIONS}
            record["host_blocked"] = {
                "count": sum(blocked.values()),
                "by_reason": dict(sorted(blocked.items())),
            }
            if termination["kind"] == "exit":
                record["problems"] += check_finished_agrees(summary, captured.status)
            else:
                record["problems"].append("termination is %s, not an exit" % termination["kind"])
    else:
        record["problems"] += event_problems
    if record["effects"]["outside_scratch"]:
        record["problems"].append("native run changed %d file(s) outside .work/ scratch in the disposable tree: %s"
                                  % (len(record["effects"]["outside_scratch"]),
                                     record["effects"]["outside_scratch"][0]))
    wire_log = base / "tripwire.log"
    if wire_log.exists():
        invocations = wire_log.read_text(encoding="utf-8").splitlines()
        record["effects"]["wire_log"] = invocations
        record["problems"].append("invoked an interpreter through PATH: " + "; ".join(invocations))
    record["verdict"] = "recorded" if not record["problems"] else "invalid"
    if not record["problems"] and summary is not None and record["exit"] == 2 and exact_set_skip_only(summary):
        record["verdict"] = "recorded-with-skips"
        record["skip_note"] = ("exact set contains skipped test(s): xsht reports the scope incomplete with exit 2 "
                               "and no reason row; skipped outcomes are counted apart, never as passes")
    # Restore the shared disposable tree before the next root.
    if changes:
        restore_work_tree(source, changes)
    if not keep:
        # events are digested into the receipts; the run dir is disposable
        for name in ("events.jsonl", "ids.json", "sandbox.sb"):
            (base / name).unlink(missing_ok=True)
    return record, summary, base


def reason_substitutions(base, xsht, xsh=None, source=None):
    """Same path placeholders as the root receipt, for test reason text."""
    subs = [
        (str(xsht), "<tool>"), (str(Path(xsht).resolve()), "<tool>"),
        (str(WORK_TREE), "<work>"), (str(WORK_TREE.resolve()), "<work>"),
        (str(base), "<run>"), (str(Path(base).resolve()), "<run>"),
    ]
    if xsh is not None:
        subs += [(str(xsh), "<xsh>"), (str(Path(xsh).resolve()), "<xsh>")]
    helper = Path(xsht).parent / "xsh-test-helper"
    if helper.is_file():
        subs.append((str(helper), "<helper>"))
    for name, path in sorted(tr.FIXTURE_TOOLS.items()):
        subs.append((str(Path(path).resolve()), "<%s>" % name))
        subs.append((str(path), "<%s>" % name))
    subs += host_path_substitutions(source)
    return sorted(set(subs), key=lambda pair: -len(pair[0]))


def normalize_reason(text, substitutions):
    for needle, placeholder in substitutions:
        if needle:
            text = text.replace(needle, placeholder)
    return tr.normalize_host_paths_text(text)


SETID_MODE = re.compile(r"0o[246][0-7]{3}")


def classify_outcome(outcome, reason):
    """Classify one raw outcome as (disposition, blocked_reason).

    Only a raw `failed` outcome can be host-blocked; a pass, skip, timeout or
    cancellation keeps its own classification. The evidence is the recorded
    failure detail plus the confinement probes in receipts/T03b/README.md:
    the macOS sandbox denies the setuid /bin/ps, strips setuid/setgid bits on
    chmod, maps non-UTF-8 pathname errors to EPERM, and blocks toolchain caches
    outside the disposable tree. Such an outcome is recorded, never passed,
    and is never treated as a target semantics failure.
    """
    if outcome != "failed" or not reason:
        return outcome, None
    text = reason.lower()
    if "process-list" in text and "operation not permitted" in text:
        return "host-blocked", "process-list-denied"
    if "xcrun_db" in text or "couldn't create cache file" in text:
        return "host-blocked", "toolchain-xcrun-cache-denied"
    if "operation not permitted" in text:
        return "host-blocked", "sandbox-denied"
    if "in [84, 92]" in text:
        return "host-blocked", "non-utf8-filename-denied"
    if "left: 493" in text and SETID_MODE.search(text):
        return "host-blocked", "setid-mode-stripped"
    return "failed", None


def file_records_for(root, summary, tree, base, substitutions=None):
    """One receipt per native test file, grouped from the root outcome map."""
    substitutions = substitutions or []
    by_file = {}
    for case_id, entry in sorted(summary["outcomes"].items()):
        path = case_id.split("::", 1)[0]
        by_file.setdefault(path, []).append((case_id, entry))
    records = []
    for path in sorted(by_file):
        entries = by_file[path]
        data = tree.read(path)
        outcomes = []
        counts = Counter()
        dispositions = Counter()
        for case_id, entry in entries:
            reason = None
            if entry["outcome"] != "passed" and entry.get("reason"):
                reason = normalize_reason(entry["reason"], substitutions)
            disposition, blocked_reason = classify_outcome(entry["outcome"], reason)
            item = {
                "test_id": case_id,
                "name": case_id.split("::", 1)[1] if "::" in case_id else case_id,
                "outcome": entry["outcome"],
                "disposition": disposition,
                "reason_kind": entry["reason_kind"],
            }
            if blocked_reason:
                item["blocked_reason"] = blocked_reason
            if reason is not None:
                item["reason"] = reason[:300]
            outcomes.append(item)
            counts[entry["outcome"]] += 1
            dispositions[disposition] += 1
        records.append({
            "schema": FILE_SCHEMA,
            "record_kind": "test-file",
            "case_id": "native/" + path,
            "path": path,
            "root": root,
            "denominator": "native-test-body",
            "disposition": "native-test-body",
            "file_sha256": tr.sha256_bytes(data or b""),
            "selected": len(entries),
            "outcomes": outcomes,
            "by_outcome": {name: counts.get(name, 0) for name in OUTCOMES},
            "by_disposition": {name: dispositions.get(name, 0) for name in DISPOSITIONS},
            "outcomes_sha256": tr.sha256_bytes(
                ("".join("%s\t%s\t%s\t%s\n" % (o["test_id"], o["outcome"], o["disposition"],
                                                  o["reason_kind"] or "-")
                         for o in outcomes)).encode("utf-8")),
        })
    return records


def build_summary(out_dir, inventory_dir, reference_dir, roots_state, pending_files=None):
    out = Path(out_dir)
    outputs = {}
    total = Counter()
    for root, state in sorted(roots_state.items()):
        slug = root_slug(root)
        root_record = out / (slug + ".root.json")
        file_jsonl = out / (slug + ".jsonl")
        if root_record.exists():
            outputs[root_record.name] = {
                "sha256": tr.sha256_bytes(root_record.read_bytes()),
                "bytes": root_record.stat().st_size,
            }
        if file_jsonl.exists():
            records = read_native_records(file_jsonl)
            total["files_recorded"] += len(records)
            for record in records:
                for name in OUTCOMES:
                    total["tests_" + name] += record["by_outcome"][name]
                for name in DISPOSITIONS:
                    total["dispositions_" + name] += record.get("by_disposition", {}).get(name, 0)
                total["tests_total"] += record["selected"]
            outputs[file_jsonl.name] = {
                "sha256": tr.sha256_bytes(file_jsonl.read_bytes()),
                "bytes": file_jsonl.stat().st_size,
            }
    summary = {
        "schema": "transfusion.compat.native-summary/v1",
        "generated_by": "scripts/target_native.py",
        "scope": {
            "ratchet": tr.HOST_SCOPE,
            "note": "Native test-body outcomes recorded from the pinned Rust xsht on this host only; "
                    "no other host's outcomes are inherited or claimed.",
        },
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "pins": json.loads((REPO / "apps/bxsh/compat/pins.json").read_text(encoding="utf-8")),
        "inputs": {
            "inventory": {
                "dir": oracle.repo_rel(str(Path(inventory_dir).resolve())),
                "native_tests_sha256": oracle.sha256_file(Path(inventory_dir) / "native-tests.tsv"),
                "summary_sha256": oracle.sha256_file(Path(inventory_dir) / "summary.json"),
            },
            "reference": {
                "xsht": {
                    "sha256": oracle.sha256_file(Path(reference_dir) / "xsht"),
                    "size": (Path(reference_dir) / "xsht").stat().st_size,
                },
                "xsh": {
                    "sha256": oracle.sha256_file(Path(reference_dir) / "xsh"),
                    "size": (Path(reference_dir) / "xsh").stat().st_size,
                },
                **({
                    "xsh-test-helper": {
                        "sha256": oracle.sha256_file(Path(reference_dir) / "xsh-test-helper"),
                        "size": (Path(reference_dir) / "xsh-test-helper").stat().st_size,
                    },
                } if (Path(reference_dir) / "xsh-test-helper").is_file() else {}),
            },
        },
        "roots": roots_state,
        "recorded": dict(sorted(total.items())),
        "pending": pending_files if pending_files is not None else {},
        "outputs": outputs,
    }
    return summary


def cmd_record(args):
    by_root, by_file, _ = load_native_inventory(args.inventory)
    source = Path(args.source).resolve()
    tree = tc.TargetTree(source)
    xsht = Path(args.reference_dir).resolve() / "xsht"
    if not xsht.is_file():
        raise SystemExit("missing reference xsht %s" % xsht)
    xsht_sha = oracle.sha256_file(xsht)
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    work_tree = prepare_work_tree(source)
    roots = sorted(by_root) if not args.root else [r for r in sorted(by_root) if r in args.root]
    if args.root:
        missing = sorted(set(args.root) - set(by_root))
        if missing:
            raise SystemExit("unknown native root(s): %s" % missing)
    if args.file:
        wanted = set(args.file)
        unknown = sorted(wanted - set(by_file))
        if unknown:
            raise SystemExit("file(s) not in native inventory: %s" % unknown)
    states = {}
    for root in roots:
        slug = root_slug(root)
        ids = sorted(by_root[root])
        if args.file:
            ids = [i for i in ids if i.split("::", 1)[0] in set(args.file)]
            if not ids:
                continue
        root_record_path = out_dir / (slug + ".root.json")
        file_jsonl = out_dir / (slug + ".jsonl")
        if args.resume and root_record_path.exists() and not args.file:
            existing = read_native_records(file_jsonl) if file_jsonl.exists() else []
            # resume only when a prior root run was recorded cleanly
            prior = json.loads(root_record_path.read_text(encoding="utf-8"))
            if prior.get("verdict") == "recorded" and len(existing) and prior.get("selected_ids") == len(ids):
                print("resume: %s already recorded (%d tests)" % (root, len(ids)), file=sys.stderr)
                states[root] = {
                    "root": root, "recorded": True, "tests": prior["events"]["counts"],
                    "dispositions": prior.get("dispositions", {}),
                    "host_blocked": prior.get("host_blocked", {"count": 0, "by_reason": {}}),
                }
                continue
        print("running %s: %d native test bodies" % (root, len(ids)), file=sys.stderr)
        run_base = RUN_ROOT / ("run-" + slug)
        record, summary, base = run_root(
            root, ids, xsht, xsht_sha, source, run_base,
            args.per_test_timeout, args.watchdog, args.jobs, keep=args.keep,
            pre_created_work=work_tree, xsh=xsht.parent / "xsh")
        records = []
        if summary is not None:
            substitutions = reason_substitutions(base, xsht, xsht.parent / "xsh", source)
            records = file_records_for(root, summary, tree, base, substitutions)
            counts = summary["counts"]
        else:
            counts = {}
        # Merge per-file records into the root JSONL (resume-safe).
        merged = {r["case_id"]: r for r in (read_native_records(file_jsonl) if file_jsonl.exists() else [])}
        if args.file:
            # partial runs must not drop earlier file records
            pass
        for record_file in records:
            merged[record_file["case_id"]] = record_file
        if merged:
            write_native_records(file_jsonl, list(merged.values()))
        if not args.file:
            root_record_path.write_text(
                json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        states[root] = {
            "root": root,
            "target_root": root in TARGET_ROOTS,
            "tests": counts,
            "dispositions": record.get("dispositions", {}),
            "host_blocked": record.get("host_blocked", {"count": 0, "by_reason": {}}),
            "recorded": not args.file,
            "verdict": record["verdict"],
            "exit": record["exit"],
            "problems": record["problems"][:5],
        }
        print("  %s: exit=%s verdict=%s counts=%s problems=%d"
              % (root, record["exit"], record["verdict"], counts, len(record["problems"])), file=sys.stderr)
        if args.keep:
            print("  kept %s" % base, file=sys.stderr)
    # Fold prior root states back into the summary when resuming a subset.
    summary_path = out_dir / "summary.json"
    prior_roots = {}
    if summary_path.exists():
        try:
            prior_roots = json.loads(summary_path.read_text(encoding="utf-8")).get("roots", {})
        except ValueError:
            prior_roots = {}
    merged_states = dict(prior_roots)
    for root, state in states.items():
        if state.get("recorded", True) or root not in merged_states:
            merged_states[root] = state
        elif root in merged_states and state.get("recorded") is False:
            merged_states[root] = state
    all_records = {}
    for path in sorted(out_dir.glob("*.jsonl")):
        for record in read_native_records(path):
            all_records[record["case_id"]] = record
    pending_count = write_pending(out_dir, by_file, all_records)
    pending_sha = tr.sha256_bytes((out_dir / "pending.tsv").read_bytes())
    pending_files = {
        "files": pending_count,
        "tests": sum(len(ids) for path, ids in by_file.items()
                     if path not in {r["path"] for r in all_records.values()}),
        "tsv_sha256": pending_sha,
        "selection_rule": ("Roadmap closing-set rule: If no open ticket and closing set incomplete, "
                           "select file with fewest remaining gaps, ties by most case IDs then path."),
    }
    summary = build_summary(out_dir, args.inventory, args.reference_dir, merged_states, pending_files)
    summary["outputs"]["pending.tsv"] = {"sha256": pending_sha, "bytes": (out_dir / "pending.tsv").stat().st_size}
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    print(json.dumps({"roots": states, "recorded": summary["recorded"]}, indent=2, sort_keys=True))
    return 0


def load_receipts(out_dir):
    out = Path(out_dir)
    root_records = {}
    file_records = {}
    for path in sorted(out.glob("*.root.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        root_records[record["root"]] = (path.name, record)
    for path in sorted(out.glob("*.jsonl")):
        for record in read_native_records(path):
            file_records[record["case_id"]] = record
    return root_records, file_records


def cmd_verify(args):
    by_root, by_file, _ = load_native_inventory(args.inventory)
    out_dir = Path(args.out_dir).resolve()
    root_records, file_records = load_receipts(out_dir)
    needles = tr.host_leak_needles()
    problems = []
    for name, (_, record) in sorted(root_records.items()):
        problems += tr.leak_problems(name, record, needles)
    for case_id, record in sorted(file_records.items()):
        problems += tr.leak_problems(case_id, record, needles)
    summary_path = out_dir / "summary.json"
    if summary_path.exists():
        problems += tr.leak_problems("summary.json", summary_path.read_text(encoding="utf-8"), needles)
    expected_ids = {case_id for ids in by_root.values() for case_id in ids}
    recorded_ids = set()
    total_counts = Counter()
    total_dispositions = Counter()
    for root, (name, record) in sorted(root_records.items()):
        if root not in by_root:
            problems.append("%s: unknown native root" % name)
            continue
        if record.get("schema") != ROOT_SCHEMA:
            problems.append("%s: wrong schema %r" % (name, record.get("schema")))
        if record.get("verdict") not in ("recorded", "recorded-with-skips"):
            if record.get("problems"):
                problems.append("%s: root run problem: %s" % (name, record["problems"][0]))
            else:
                problems.append("%s: root run verdict %r" % (name, record.get("verdict")))
        for field in ("exit", "termination", "stdout", "stderr", "events"):
            if record.get(field) is None:
                problems.append("%s: missing %s" % (name, field))
        root_ids = by_root[root]
        if record.get("selected_ids") != len(root_ids):
            problems.append("%s: selected_ids %r differs from inventory %d"
                            % (name, record.get("selected_ids"), len(root_ids)))
        root_ids_sha = tr.sha256_bytes(("".join(i + "\n" for i in sorted(root_ids))).encode("utf-8"))
        if record.get("expected_ids_sha256") != root_ids_sha:
            problems.append("%s: expected_ids_sha256 differs from inventory" % name)
        if record.get("events", {}).get("counts"):
            expected_counts = Counter()
            expected_dispositions = Counter()
            expected_blocked = Counter()
            jsonl = out_dir / (root_slug(root) + ".jsonl")
            if not jsonl.exists():
                problems.append("%s: missing file receipts %s" % (name, jsonl.name))
            else:
                for file_record in read_native_records(jsonl):
                    if file_record["root"] != root:
                        problems.append("%s: file record root %r" % (file_record["case_id"], file_record["root"]))
                    file_counts = Counter()
                    file_dispositions = Counter()
                    if file_record.get("selected") != len(file_record["outcomes"]):
                        problems.append("%s: selected %r differs from outcome count %d"
                                        % (file_record["case_id"], file_record.get("selected"),
                                           len(file_record["outcomes"])))
                    expected_outcomes_sha = tr.sha256_bytes(
                        ("".join("%s\t%s\t%s\t%s\n" % (o["test_id"], o["outcome"],
                                                          o.get("disposition", o["outcome"]),
                                                          o["reason_kind"] or "-")
                                  for o in file_record["outcomes"])).encode("utf-8"))
                    if file_record.get("outcomes_sha256") != expected_outcomes_sha:
                        problems.append("%s: outcomes_sha256 differs from its outcomes"
                                        % file_record["case_id"])
                    for entry in file_record["outcomes"]:
                        recorded_ids.add(entry["test_id"])
                        expected_counts[entry["outcome"]] += 1
                        file_counts[entry["outcome"]] += 1
                        disposition = entry.get("disposition", entry["outcome"])
                        if disposition not in DISPOSITIONS:
                            problems.append("%s: unknown disposition %r" % (file_record["case_id"], disposition))
                        elif disposition == "host-blocked":
                            blocked = entry.get("blocked_reason")
                            if entry["outcome"] != "failed":
                                problems.append("%s: host-blocked disposition over raw outcome %r: %s"
                                                % (file_record["case_id"], entry["outcome"],
                                                   entry["test_id"]))
                            if not blocked:
                                problems.append("%s: host-blocked outcome without blocked_reason: %s"
                                                % (file_record["case_id"], entry["test_id"]))
                            expected_blocked[blocked or "?"] += 1
                        elif disposition != entry["outcome"]:
                            problems.append("%s: disposition %r differs from outcome %r"
                                            % (file_record["case_id"], disposition, entry["outcome"]))
                        expected_dispositions[disposition] += 1
                        file_dispositions[disposition] += 1
                    for outcome_name in OUTCOMES:
                        if file_record.get("by_outcome", {}).get(outcome_name, 0) != file_counts.get(outcome_name, 0):
                            problems.append("%s: by_outcome %s count differs from its outcomes"
                                            % (file_record["case_id"], outcome_name))
                    for disposition_name in DISPOSITIONS:
                        if (file_record.get("by_disposition", {}).get(disposition_name, 0)
                                != file_dispositions.get(disposition_name, 0)):
                            problems.append("%s: by_disposition %s count differs from its outcomes"
                                            % (file_record["case_id"], disposition_name))
            for outcome, count in record["events"]["counts"].items():
                if expected_counts.get(outcome, 0) != count:
                    problems.append("%s: %s count %d in root receipt differs from %d in file receipts"
                                    % (name, outcome, count, expected_counts.get(outcome, 0)))
            for disposition_name in DISPOSITIONS:
                recorded_count = record.get("dispositions", {}).get(disposition_name, 0)
                if recorded_count != expected_dispositions.get(disposition_name, 0):
                    problems.append("%s: %s disposition count %d in root receipt differs from %d in file receipts"
                                    % (name, disposition_name, recorded_count,
                                       expected_dispositions.get(disposition_name, 0)))
            if record.get("host_blocked", {}).get("count", 0) != sum(expected_blocked.values()):
                problems.append("%s: host_blocked count differs from file receipts" % name)
            if record.get("host_blocked", {}).get("by_reason", {}) != dict(sorted(expected_blocked.items())):
                problems.append("%s: host_blocked reasons differ from file receipts" % name)
            for outcome_name in OUTCOMES:
                total_counts[outcome_name] += expected_counts.get(outcome_name, 0)
            for disposition_name in DISPOSITIONS:
                total_dispositions[disposition_name] += expected_dispositions.get(disposition_name, 0)
    # Every discovered test body must be accounted for by a recorded file receipt
    # or listed in pending.tsv.
    missing_ids = sorted(expected_ids - recorded_ids)
    pending_path = out_dir / "pending.tsv"
    pending_ids = set()
    if pending_path.exists():
        pending_ids = {row["test_id"] for row in read_tsv(pending_path)}
    unaccounted = sorted(set(missing_ids) - pending_ids)
    if unaccounted:
        problems.append("%d test bodies neither recorded nor listed in pending.tsv (first: %s)"
                        % (len(unaccounted), unaccounted[0]))
    summary_path = out_dir / "summary.json"
    if not summary_path.exists():
        problems.append("missing summary.json")
    else:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        for name, info in sorted(summary.get("outputs", {}).items()):
            path = out_dir / name
            if not path.exists():
                problems.append("summary lists missing %s" % name)
            elif tr.sha256_bytes(path.read_bytes()) != info["sha256"]:
                problems.append("%s digest differs from summary" % name)
        recorded = summary.get("recorded", {})
        if recorded.get("tests_total") != len(recorded_ids):
            problems.append("summary tests_total %r differs from recorded ids %d"
                            % (recorded.get("tests_total"), len(recorded_ids)))
        for outcome_name in OUTCOMES:
            if recorded.get("tests_" + outcome_name, 0) != total_counts.get(outcome_name, 0):
                problems.append("summary tests_%s differs from file receipts" % outcome_name)
        for disposition_name in DISPOSITIONS:
            if recorded.get("dispositions_" + disposition_name, 0) != total_dispositions.get(disposition_name, 0):
                problems.append("summary dispositions_%s differs from file receipts" % disposition_name)
    result = {
        "schema": VERIFY_SCHEMA,
        "out_dir": oracle.repo_rel(str(out_dir)),
        "roots_recorded": len(root_records),
        "files_recorded": len(file_records),
        "tests_recorded": len(recorded_ids),
        "tests_expected": len(expected_ids),
        "tests_pending": len(missing_ids),
        "problems": problems,
        "pass": not problems,
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not problems else 1


def write_pending(out_dir, by_file, file_records):
    """List every native test file not yet recorded, per the closing-set rule."""
    out = Path(out_dir)
    rows = []
    missing = sorted(set(by_file) - {record["path"] for record in file_records.values()})
    for path in missing:
        ids = by_file[path]
        rows.append({
            "test_id": ids[0],
            "file": path,
            "root": tc.native_root_for(path) or path.split("/")[0],
            "tests": str(len(ids)),
            "disposition": "pending",
            "selection_rule": ("Roadmap closing-set rule: If no open ticket and closing set incomplete, "
                               "select file with fewest remaining gaps, ties by most case IDs then path."),
        })
    header = ["test_id", "file", "root", "tests", "disposition", "selection_rule"]
    text = "\t".join(header) + "\n" + "".join(
        "\t".join(row[column] for column in header) + "\n" for row in rows)
    (out / "pending.tsv").write_text(text, encoding="utf-8")
    return len(rows)


def compare_receipts(reference_files, candidate_files):
    """Judge candidate file receipts against frozen reference ones."""
    verdicts = {}
    differences = {}
    for case_id in sorted(reference_files):
        ref = reference_files[case_id]
        cand = candidate_files.get(case_id)
        if cand is None:
            verdicts[case_id] = "missing"
            differences[case_id] = ["candidate produced no file receipt"]
            continue
        reasons = []
        if ref.get("file_sha256") != cand.get("file_sha256"):
            reasons.append("file sha256 differs")
        ref_map = {o["test_id"]: (o["outcome"], o["reason_kind"], o.get("disposition", o["outcome"]))
                   for o in ref["outcomes"]}
        cand_map = {o["test_id"]: (o["outcome"], o["reason_kind"], o.get("disposition", o["outcome"]))
                    for o in cand["outcomes"]}
        if set(ref_map) != set(cand_map):
            reasons.append("test id set differs (%d reference, %d candidate)"
                           % (len(ref_map), len(cand_map)))
        for test_id in sorted(set(ref_map) & set(cand_map)):
            if ref_map[test_id] != cand_map[test_id]:
                reasons.append("%s: reference %s/%s, candidate %s/%s"
                               % (test_id, ref_map[test_id][0], ref_map[test_id][2],
                                  cand_map[test_id][0], cand_map[test_id][2]))
        if reasons:
            verdicts[case_id] = "differ"
            differences[case_id] = reasons[:20]
        else:
            verdicts[case_id] = "match"
    for case_id in sorted(set(candidate_files) - set(reference_files)):
        verdicts[case_id] = "extra"
        differences[case_id] = ["candidate receipt has no reference case"]
    return verdicts, differences


def run_candidate(candidate, source, tree, by_file, files, run_base, per_test_timeout, watchdog, jobs):
    """Run a candidate xsht over selected native test files only."""
    ids = sorted(i for path in files for i in by_file[path])
    roots = sorted({tc.native_root_for(path) or path.split("/")[0] for path in files})
    if len(roots) != 1:
        raise SystemExit("candidate runs support one root per invocation")
    # Stage only the selected test files plus the whole tree? xsht needs the
    # project root for module resolution; reuse the disposable tree copy.
    base = Path(run_base)
    if base.exists():
        shutil.rmtree(base)
    (base / "tmp").mkdir(parents=True)
    (base / "home").mkdir()
    wires = base / "wires"
    tr.tripwires(wires, base / "tripwire.log")
    tr.fixture_wires(wires, tr.FIXTURE_TOOLS)
    work_tree = prepare_work_tree(source)
    ids_file = base / "ids.json"
    ids_file.write_text(json.dumps(ids, ensure_ascii=False) + "\n", encoding="utf-8")
    events = base / "events.jsonl"
    profile = sandbox_profile(work_tree, [base])
    profile_path = base / "sandbox.sb"
    profile_path.write_bytes(profile)
    env = tr.base_env(work_tree, wires)
    env["HOME"] = str(base / "home")
    env["TMPDIR"] = str(base / "tmp")
    tr.give(base)
    tr.give(work_tree)
    command = tr.confine([
        str(candidate), "test", "--events-jsonl", str(events), "--exact-ids-file", str(ids_file),
        "--timeout", "%gs" % per_test_timeout, "-j", str(jobs),
    ], profile_path, [work_tree, base])
    problems = []
    before = tr.snapshot(work_tree, problems)
    child = subprocess.Popen(
        command, cwd=str(work_tree), env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, restore_signals=True,
    )
    captured_problems = []
    captured = tr.collect(child, watchdog, captured_problems)
    after = tr.snapshot(work_tree, problems)
    changes = tr.effect_changes(before, after)
    termination = tr.termination_of(captured)
    summary = None
    event_problems = []
    if events.exists():
        summary, event_problems = parse_events(events, ids)
        if summary is not None and termination["kind"] == "exit":
            event_problems += check_finished_agrees(summary, captured.status)
    else:
        event_problems.append("candidate wrote no events file")
    outside_scratch = [change["path"] for change in changes if not is_scratch_change(change["path"])]
    if outside_scratch:
        problems.append("candidate changed %d file(s) outside .work/ scratch: %s"
                        % (len(outside_scratch), outside_scratch[0]))
    record = {
        "termination": termination,
        "exit": captured.status if termination["kind"] == "exit" else None,
        "problems": problems + captured_problems + event_problems,
        "effects": changes[:tr.EFFECT_LIMIT],
        "candidate": {"sha256": oracle.sha256_file(candidate)},
        "files": {},
    }
    if summary is not None:
        substitutions = reason_substitutions(base, candidate, source=source)
        by_path = {}
        for case_id, entry in summary["outcomes"].items():
            by_path.setdefault(case_id.split("::", 1)[0], []).append((case_id, entry))
        for path in sorted(by_path):
            entries = by_path[path]
            outcomes = []
            counts = Counter()
            dispositions = Counter()
            for cid, e in entries:
                reason = None
                if e["outcome"] != "passed" and e.get("reason"):
                    reason = normalize_reason(e["reason"], substitutions)
                disposition, blocked_reason = classify_outcome(e["outcome"], reason)
                item = {
                    "test_id": cid,
                    "name": cid.split("::", 1)[1] if "::" in cid else cid,
                    "outcome": e["outcome"],
                    "disposition": disposition,
                    "reason_kind": e["reason_kind"],
                }
                if blocked_reason:
                    item["blocked_reason"] = blocked_reason
                if reason is not None:
                    item["reason"] = reason[:300]
                outcomes.append(item)
                counts[e["outcome"]] += 1
                dispositions[disposition] += 1
            data = tree.read(path)
            record["files"]["native/" + path] = {
                "schema": FILE_SCHEMA,
                "record_kind": "test-file",
                "case_id": "native/" + path,
                "path": path,
                "root": tc.native_root_for(path) or path.split("/")[0],
                "denominator": "native-test-body",
                "disposition": "native-test-body",
                "file_sha256": tr.sha256_bytes(data or b""),
                "selected": len(outcomes),
                "outcomes": outcomes,
                "by_outcome": {name: counts.get(name, 0) for name in OUTCOMES},
                "by_disposition": {name: dispositions.get(name, 0) for name in DISPOSITIONS},
            }
    if changes:
        restore_work_tree(source, changes)
    return record


def cmd_compare(args):
    by_root, by_file, _ = load_native_inventory(args.inventory)
    source = Path(args.source).resolve()
    tree = tc.TargetTree(source)
    candidate = Path(args.candidate).resolve()
    if not candidate.is_file():
        raise SystemExit("missing candidate %s" % candidate)
    out_dir = Path(args.out_dir).resolve()
    _, file_records = load_receipts(out_dir)
    refs = {cid: r for cid, r in file_records.items() if r["root"] == args.root}
    if args.file:
        refs = {cid: r for cid, r in refs.items() if r["path"] in set(args.file)}
    if not refs:
        raise SystemExit("no reference file receipts selected")
    if args.limit:
        refs = dict(sorted(refs.items())[:args.limit])
    files = sorted(r["path"] for r in refs.values())
    run_root = Path(tempfile.mkdtemp(prefix="compare-", dir=str(RUN_ROOT)))
    try:
        result = run_candidate(candidate, source, tree, by_file, files, run_root,
                               args.per_test_timeout, args.watchdog, args.jobs)
    finally:
        if not args.keep:
            shutil.rmtree(run_root, ignore_errors=True)
    verdicts, differences = compare_receipts(refs, result["files"])
    counts = Counter(verdicts.values())
    report = {
        "schema": COMPARE_SCHEMA,
        "candidate": {"sha256": oracle.sha256_file(candidate), "size": candidate.stat().st_size},
        "root": args.root,
        "files": len(verdicts),
        "tests": sum(r["selected"] for r in refs.values()),
        "counts": dict(sorted(counts.items())),
        "verdicts": verdicts,
        "differences": differences,
        "runner": {
            "exit": result["exit"],
            "termination": result["termination"],
            "problems": result["problems"],
            "effects": len(result["effects"]),
        },
        "pass": (counts.get("differ", 0) == 0 and counts.get("missing", 0) == 0
                 and counts.get("extra", 0) == 0 and not result["problems"]),
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("schema", "candidate", "root", "files", "tests", "counts", "pass")},
                     indent=2, sort_keys=True))
    return 0 if report["pass"] else 1


def write_wrapper(path, body):
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)
    return path


def cmd_self_test(args):
    """Negative controls: a mutated runner and tampered receipts go red."""
    by_root, by_file, _ = load_native_inventory(args.inventory)
    source = Path(args.source).resolve()
    tree = tc.TargetTree(source)
    out_dir = Path(args.out_dir).resolve()
    _, file_records = load_receipts(out_dir)
    # A small deterministic file with at least one passing and one skipped/failed
    # test keeps the controls fast and meaningful.
    candidates = [r for r in file_records.values()
                  if r["root"] == args.root and r["selected"] >= 2
                  and (r["by_outcome"]["passed"] >= 1)]
    if not candidates:
        raise SystemExit("need a recorded file with >= 2 tests in root %s" % args.root)
    candidates.sort(key=lambda r: (r["selected"], r["path"]))
    ref = candidates[0]
    refs = {ref["case_id"]: ref}
    files = [ref["path"]]
    reference_xsht = Path(args.reference_dir).resolve() / "xsht"
    if not reference_xsht.is_file():
        raise SystemExit("missing reference xsht")
    controls = []
    scratch = Path(tempfile.mkdtemp(prefix="self-test-", dir=str(RUN_ROOT)))
    try:
        def run_with(label, body, timeout=None):
            wrapper = write_wrapper(scratch / ("candidate-" + label), body)
            run_root = scratch / ("run-" + label)
            result = run_candidate(wrapper, source, tree, by_file, files, run_root,
                                   args.per_test_timeout, timeout or args.watchdog, args.jobs)
            verdicts, differences = compare_receipts(refs, result["files"])
            return result, verdicts, differences

        # Unmutated wrapper: must match.
        result, verdicts, differences = run_with(
            "exact", 'exec "%s" "$@"\n' % reference_xsht)
        controls.append({
            "control": "candidate/unmutated-reference",
            "expect": "match",
            "passed": all(v == "match" for v in verdicts.values()) and not result["problems"],
            "verdicts": verdicts,
            "problems": result["problems"][:3],
        })
        # Mutated exit status: must differ.
        result, verdicts, differences = run_with(
            "mutated-exit", '"%s" "$@"\nstatus=$?\nexit $(( (status + 1) %% 2 ))\n' % reference_xsht)
        controls.append({
            "control": "candidate/mutated-exit",
            "expect": "differ",
            "passed": any(v != "match" for v in verdicts.values()) or bool(result["problems"]),
            "verdicts": verdicts,
            "problems": result["problems"][:3],
        })
        # Mutated outcome stream: after the real runner writes events, flip one
        # outcome so the candidate reports a different result.
        result, verdicts, differences = run_with(
            "mutated-outcome",
            'EV=""\nprev=""\nfor a in "$@"; do\n'
            '  if [ "$prev" = "--events-jsonl" ]; then EV="$a"; fi\n'
            '  prev="$a"\ndone\n'
            '"%s" "$@"\nstatus=$?\n'
            'if [ -n "$EV" ] && [ -f "$EV" ]; then\n'
            '  "/usr/bin/python3" - "$EV" <<\'PY\'\n'
            'import json,sys\n'
            'path=sys.argv[1]\n'
            'rows=[json.loads(l) for l in open(path) if l.strip()]\n'
            'flipped=False\n'
            'for r in rows:\n'
            '    if r.get("event")=="case_finished" and r.get("outcome")=="passed" and not flipped:\n'
            '        r["outcome"]="failed"; r["reason"]={"kind":"assertion","detail":"mutated"}; flipped=True\n'
            'with open(path,"w") as f:\n'
            '    for r in rows: f.write(json.dumps(r,sort_keys=True)+"\\n")\n'
            'PY\n'
            'fi\n'
            'exit $status\n' % reference_xsht)
        controls.append({
            "control": "candidate/mutated-outcome",
            "expect": "differ",
            "passed": any(v != "match" for v in verdicts.values()),
            "verdicts": verdicts,
            "differences": differences,
        })
        # Truncated event stream: drop the last row; must be judged invalid.
        result, verdicts, differences = run_with(
            "truncated-events",
            'EV=""\nprev=""\nfor a in "$@"; do\n'
            '  if [ "$prev" = "--events-jsonl" ]; then EV="$a"; fi\n'
            '  prev="$a"\ndone\n'
            '"%s" "$@"\nstatus=$?\n'
            'if [ -n "$EV" ] && [ -f "$EV" ]; then\n'
            '  "/usr/bin/python3" - "$EV" <<\'PY\'\n'
            'import sys\n'
            'path=sys.argv[1]\n'
            'lines=open(path).read().splitlines()\n'
            'open(path,"w").write("\\n".join(lines[:-1])+"\\n")\n'
            'PY\n'
            'fi\n'
            'exit $status\n' % reference_xsht)
        controls.append({
            "control": "candidate/truncated-events",
            "expect": "differ",
            "passed": any(v != "match" for v in verdicts.values()) or bool(result["problems"]),
            "verdicts": verdicts,
            "problems": result["problems"][:3],
        })
        # Mutated side effect: create a file in the tree; must be flagged.
        result, verdicts, differences = run_with(
            "mutated-effect", 'touch mutated-native-effect\nexec "%s" "$@"\n' % reference_xsht)
        controls.append({
            "control": "candidate/mutated-effect",
            "expect": "differ",
            "passed": any(v != "match" for v in verdicts.values()) or bool(result["problems"]),
            "verdicts": verdicts,
            "problems": result["problems"][:3],
        })
        # Host-path normalizer: host paths must become stable placeholders.
        # Build the sample from this worktree's actual scratch root so the
        # control passes in any checkout directory name, not only `t03b`.
        lane_scratch = REPO / ".work" / REPO.name
        sample = ("home %s/work tmp /var/folders/aa/bb/T/xcrun_db-123 repo %s "
                  "truncated %s/na\u2026\n" % (Path.home(), REPO, lane_scratch))
        normalized = normalize_text(sample, [])
        controls.append({
            "control": "normalizer/host-paths-redacted",
            "expect": "redacts host paths",
            "passed": ("/Users/" not in normalized and "/var/folders" not in normalized
                       and "<home>" in normalized and "<repo>" in normalized
                       and "<host-tmp>" in normalized
                       and "<lane-scratch>/na" in normalized
                       and str(lane_scratch) not in normalized),
            "normalized": normalized.strip(),
        })
        # Host path leaking into a published receipt: verify must fail.
        copy_dir = scratch / "receipts-host-path-leak"
        shutil.copytree(out_dir, copy_dir)
        root_json = sorted(copy_dir.glob("*.root.json"))[0]
        record = json.loads(root_json.read_text(encoding="utf-8"))
        record.setdefault("stdout", {})["normalized_head"] = "/Users/leaked/host/path\n"
        root_json.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "verify",
             "--inventory", str(args.inventory), "--out-dir", str(copy_dir)],
            capture_output=True, text=True,
        )
        details = json.loads(result.stdout) if result.stdout.strip() else {"problems": [result.stderr]}
        controls.append({
            "control": "receipt/host-path-leak",
            "expect": "verify fails",
            "passed": (result.returncode != 0 and not details.get("pass", False)
                       and any("leaks host path" in p for p in details.get("problems", []))),
            "returncode": result.returncode,
            "problems": details.get("problems", [])[:3],
        })
        # Tampered receipts: verify must fail.
        for label, mutate in (
            ("tampered-file-outcome", "outcome"),
            ("tampered-root-exit", "root-exit"),
            ("dropped-file-receipt", "drop"),
        ):
            copy_dir = scratch / ("receipts-" + label)
            shutil.copytree(out_dir, copy_dir)
            jsonl = sorted(copy_dir.glob("*.jsonl"))[0]
            if mutate == "outcome":
                records = tr.read_records(jsonl)
                changed = False
                for record in records:
                    for entry in record["outcomes"]:
                        if entry["outcome"] == "passed":
                            entry["outcome"] = "failed"
                            changed = True
                            break
                    if changed:
                        break
                jsonl.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n"
                                         for r in records), encoding="utf-8")
            elif mutate == "root-exit":
                root_json = sorted(copy_dir.glob("*.root.json"))[0]
                record = json.loads(root_json.read_text(encoding="utf-8"))
                record["exit"] = 99
                root_json.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            else:
                lines = jsonl.read_text(encoding="utf-8").splitlines()
                jsonl.write_text("\n".join(lines[1:]) + "\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "verify",
                 "--inventory", str(args.inventory), "--out-dir", str(copy_dir)],
                capture_output=True, text=True,
            )
            details = json.loads(result.stdout) if result.stdout.strip() else {"problems": [result.stderr]}
            controls.append({
                "control": "receipt/" + label,
                "expect": "verify fails",
                "passed": result.returncode != 0 and not details.get("pass", False),
                "returncode": result.returncode,
                "problems": details.get("problems", [])[:3],
            })
        # Relabelling a host-blocked outcome as passed must fail verify.
        copy_dir = scratch / "receipts-promoted-host-blocked"
        shutil.copytree(out_dir, copy_dir)
        promoted = False
        for jsonl in sorted(copy_dir.glob("*.jsonl")):
            records = read_native_records(jsonl)
            for record in records:
                for entry in record["outcomes"]:
                    if entry.get("disposition") == "host-blocked":
                        entry["disposition"] = "passed"
                        promoted = True
                        break
                if promoted:
                    break
            if promoted:
                jsonl.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n"
                                         for r in records), encoding="utf-8")
                break
        if promoted:
            result = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "verify",
                 "--inventory", str(args.inventory), "--out-dir", str(copy_dir)],
                capture_output=True, text=True,
            )
            details = json.loads(result.stdout) if result.stdout.strip() else {"problems": [result.stderr]}
            controls.append({
                "control": "receipt/promoted-host-blocked",
                "expect": "verify fails",
                "passed": result.returncode != 0 and not details.get("pass", False),
                "returncode": result.returncode,
                "problems": details.get("problems", [])[:3],
            })
        else:
            controls.append({
                "control": "receipt/promoted-host-blocked",
                "expect": "verify fails",
                "passed": False,
                "problems": ["no host-blocked outcome to mutate"],
            })
        # Relabelling a timed-out outcome as passed must fail verify.
        copy_dir = scratch / "receipts-promoted-timeout"
        shutil.copytree(out_dir, copy_dir)
        promoted = False
        for jsonl in sorted(copy_dir.glob("*.jsonl")):
            records = tr.read_records(jsonl)
            for record in records:
                for entry in record["outcomes"]:
                    if entry["outcome"] == "timed_out":
                        entry["outcome"] = "passed"
                        entry["disposition"] = "passed"
                        promoted = True
                        break
                if promoted:
                    break
            if promoted:
                jsonl.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n"
                                         for r in records), encoding="utf-8")
                break
        if promoted:
            result = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "verify",
                 "--inventory", str(args.inventory), "--out-dir", str(copy_dir)],
                capture_output=True, text=True,
            )
            details = json.loads(result.stdout) if result.stdout.strip() else {"problems": [result.stderr]}
            controls.append({
                "control": "receipt/promoted-timeout",
                "expect": "verify fails",
                "passed": result.returncode != 0 and not details.get("pass", False),
                "returncode": result.returncode,
                "problems": details.get("problems", [])[:3],
            })
        else:
            controls.append({
                "control": "receipt/promoted-timeout",
                "expect": "verify fails",
                "passed": False,
                "problems": ["no timed_out outcome to mutate"],
            })
    finally:
        if not args.keep:
            shutil.rmtree(scratch, ignore_errors=True)
    report = {
        "schema": CONTROLS_SCHEMA,
        "root": args.root,
        "sample_file": ref["path"],
        "controls": controls,
        "pass": all(control["passed"] for control in controls),
    }
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    print(json.dumps({"sample_file": ref["path"],
                      "controls": [{"control": c["control"], "expect": c["expect"], "passed": c["passed"]}
                                   for c in controls],
                      "pass": report["pass"]}, indent=2))
    return 0 if report["pass"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Native test-body reference outcomes for T03b (TRF-35)")
    sub = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--source", default=str(DEFAULT_SOURCE))
    common.add_argument("--reference-dir", default=str(DEFAULT_REFERENCE_DIR))
    common.add_argument("--inventory", default=str(DEFAULT_INVENTORY))
    common.add_argument("--out-dir", default=str(DEFAULT_OUT))
    common.add_argument("--per-test-timeout", type=float, default=DEFAULT_PER_TEST_TIMEOUT)
    common.add_argument("--watchdog", type=float, default=DEFAULT_WATCHDOG)
    common.add_argument("--jobs", type=int, default=DEFAULT_JOBS)
    common.add_argument("--keep", action="store_true")

    p = sub.add_parser("record", parents=[common])
    p.add_argument("--root", action="append", default=None,
                   help="native root to record (repeatable; default every discovered root)")
    p.add_argument("--file", action="append", default=[])
    p.add_argument("--resume", action="store_true")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("verify", parents=[common])
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("compare", parents=[common])
    p.add_argument("--root", default="tests/xsh")
    p.add_argument("--file", action="append", default=[])
    p.add_argument("--candidate", required=True)
    p.add_argument("--limit", type=int)
    p.add_argument("--report")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("self-test", parents=[common])
    p.add_argument("--root", default="tests/xsh")
    p.add_argument("--report")
    p.set_defaults(func=cmd_self_test)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
