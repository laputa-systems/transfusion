#!/usr/bin/env python3
"""Continuous compatibility frontier for BXSH against frozen native XSH outcomes.

The frozen inventory and reference receipts live under apps/bxsh/compat/. This
tool runs the candidate `xsht` over the frozen native test-body denominator and
reports, per test:

  * whether the candidate outcome matches the frozen reference outcome;
  * the first cause when it does not (the first refusal diagnostic code, a
    differing outcome, a timeout, or a runner error), attributed without
    hiding unsupported/refused cases.

Protected outcomes live in `apps/bxsh/compat/frontier/baseline.json` and
`passing.txt`. A baseline only grows: after two agreeing complete runs of the
exact same candidate artifacts, matched outcomes become protected; a protected
outcome that stops matching fails the ratchet. This is a compatibility
frontier measurement, not qualification.

The failure judge (strict-v2) compares independently recorded candidate data
against the frozen reference: timeouts on either side never match or protect,
the candidate's own reason category (recorded per invocation, never copied
from the reference) must agree with the reference reason, and failed outcomes
must additionally have equal normalized failure detail. Host-blocked reference
failures never match a candidate failure and are never protectable (reported
as classification-only).

Subcommands:
  run        run candidate xsht over the frozen native test receipts
  ratchet    confirm two agreeing complete runs and update the protected baseline
  verify     check baseline/passing/frontier/summary consistency and reference digests
  self-test  negative controls: regressions, disagreeing runs, tampered receipts
"""

import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import target_runner as tr  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = REPO / ".work/xsh-ref"
DEFAULT_REFERENCE = REPO / "apps/bxsh/compat/reference/native"
DEFAULT_OUT = REPO / "apps/bxsh/compat/frontier"
DEFAULT_RUNS = REPO / "receipts/frontier"
WORK = REPO / ".work/frontier"

RUN_SCHEMA = "transfusion.compat.frontier-run/v1"
BASELINE_SCHEMA = "transfusion.compat.frontier-baseline/v1"
SUMMARY_SCHEMA = "transfusion.compat.frontier-summary/v1"
SELFTEST_SCHEMA = "transfusion.compat.frontier-self-test/v1"
JUDGE_VERSION = "strict-v2"

TSV_COLUMNS = ("test_id", "root", "path", "reference_outcome", "candidate_outcome",
               "verdict", "first_cause", "detail", "candidate_reason_kind")
TSV_DIGEST_COLUMNS = 7
REFERENCE_OUTCOMES = ("passed", "failed", "skipped", "timed_out", "cancelled", "not_executed")
# Host-flake rows: non-protected rows whose classification-only label depends on a
# documented host-side nondeterminism (e.g. macOS EndpointSecurity sensors bumping
# atime). A waived row may differ ONLY between the two runs' classification-only
# lists; matched sets, protected outcomes and by_root totals still compare exactly.
HOST_FLAKES_TSV = REPO / "receipts/frontier/host-flakes.tsv"
HOST_FLAKES_COLUMNS = ("test_id", "host_cause", "receipt", "evidence", "recorded_utc")


def load_host_flakes():
    """Read the committed host-flake disposition list (empty when the file is absent)."""
    path = HOST_FLAKES_TSV
    if not path.is_file():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or tuple(lines[0].split("\t")) != HOST_FLAKES_COLUMNS:
        raise SystemExit("bad host-flakes header in %s" % path)
    entries = {}
    for line in lines[1:]:
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != len(HOST_FLAKES_COLUMNS):
            raise SystemExit("bad host-flakes row in %s: %r" % (path, line[:80]))
        entry = dict(zip(HOST_FLAKES_COLUMNS, parts))
        if entry["test_id"] in entries:
            raise SystemExit("duplicate host-flakes test id: %s" % entry["test_id"])
        entries[entry["test_id"]] = entry
    return entries
RESULT_LINE = re.compile(
    r"^(?P<id>\S.*?) \.\.\. (?P<label>ok|failed|skipped|timed out|cancelled|not executed|FAILED)"
    r"(?:: (?P<detail>.*?))?\s*$"
)
DIAG_CODE = re.compile(r"err\[([A-Za-z0-9_.-]+)\]")
SUMMARY_LINE = re.compile(r"^test result: ")
TRAP_LINE = re.compile(r"^blood trap: (?P<reason>[a-z_]+) in (?P<frame>.*?)(?: at (?P<at>\S+))?$")
# Refusals emitted before any test body runs cover the whole file.
FILE_LEVEL_REFUSAL_PREFIXES = ("parse.", "check.", "lex.", "load.", "verify.")
PATH_CHARS = r"[^\s'\"`,;:()]"
XSH_TEMP_PATH_RE = re.compile(PATH_CHARS + r"*xsh-test-\d+-\d+-\d+-" + PATH_CHARS + r"*")
PLACEHOLDER_NAMES = r"run|repo|lane-scratch|main-repo|source|work|home|host-tmp|case-root|wires"
PLACEHOLDER_PATH_RE = re.compile(r"<(?:" + PLACEHOLDER_NAMES + r")>/" + PATH_CHARS + r"*")
PLACEHOLDER_ROOT_RE = re.compile(r"<(?:" + PLACEHOLDER_NAMES + r")>")
HOST_TMP_PATH_RE = re.compile(r"/(?:private/)?tmp/" + PATH_CHARS + r"*|/(?:private/)?var/folders/" + PATH_CHARS + r"*")
PID_RE = re.compile(r"\bpid(?:[:=]\s*|\s+)\d+\b")
TIMING_RE = re.compile(r"\bin \d+(?:\.\d+)?(?:ms|µs|us|ns|s)\b")
WHITESPACE_RE = re.compile(r"\s+")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sanitize(text, limit=300):
    text = tr.normalize_host_paths_text(str(text)).replace("\t", " ").replace("\r", " ").replace("\n", " ")
    text = " ".join(text.split())
    return text[:limit]


def normalize_failure_detail(text):
    """Normalized failure detail for strict comparison.

    Collapses host/worktree/temp paths and scratch temp directory names, PIDs
    and timing suffixes to stable placeholders, collapses whitespace and
    strips; assertion lines, messages and error text are retained.
    """
    text = tr.normalize_host_paths_text(str(text))
    text = XSH_TEMP_PATH_RE.sub("<tmp>", text)
    text = PLACEHOLDER_PATH_RE.sub("<tmp>", text)
    text = PLACEHOLDER_ROOT_RE.sub("<tmp>", text)
    text = HOST_TMP_PATH_RE.sub("<tmp>", text)
    text = PID_RE.sub("pid <n>", text)
    text = TIMING_RE.sub("in <time>", text)
    return WHITESPACE_RE.sub(" ", text).strip()


def reference_failure_detail(entry):
    """Normalized detail from a failed reference outcome's `reason` JSON."""
    reason = entry.get("reason")
    if not isinstance(reason, str) or not reason:
        return ""
    try:
        parsed = json.loads(reason)
    except ValueError:
        return ""
    if not isinstance(parsed, dict):
        return ""
    detail = parsed.get("detail")
    if not isinstance(detail, str):
        return ""
    return normalize_failure_detail(detail)


def read_jsonl(path):
    records = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))
    return records


def reference_inputs(reference_dir):
    directory = Path(reference_dir)
    if not directory.is_dir():
        raise SystemExit("missing reference directory %s" % directory)
    files = sorted(p.name for p in directory.iterdir() if p.is_file() and p.suffix in (".jsonl", ".json", ".tsv"))
    inputs = {name: sha256_file(directory / name) for name in files}
    return inputs, sha256_bytes(canonical_bytes(inputs))


def load_reference(reference_dir, roots=(), files=()):
    """Read frozen native file receipts into a deterministic test map."""
    directory = Path(reference_dir)
    inputs, inputs_digest = reference_inputs(directory)
    by_id = {}
    by_file = {}
    for path in sorted(directory.glob("*.jsonl")):
        for record in read_jsonl(path):
            case_path = record.get("path")
            root = record.get("root")
            if record.get("record_kind") != "test-file" or not case_path or not root:
                raise SystemExit("unexpected reference record in %s" % path.name)
            if roots and root not in roots:
                continue
            if files and case_path not in files:
                continue
            entries = record.get("outcomes") or []
            if not entries:
                raise SystemExit("reference file receipt has no outcomes: %s" % case_path)
            for entry in entries:
                test_id = entry["test_id"]
                outcome = entry["outcome"]
                if outcome not in REFERENCE_OUTCOMES:
                    raise SystemExit("unknown reference outcome %r for %s" % (outcome, test_id))
                if test_id in by_id:
                    raise SystemExit("duplicate reference test id: %s" % test_id)
                ref = {
                    "test_id": test_id,
                    "path": case_path,
                    "root": root,
                    "outcome": outcome,
                    "reason_kind": entry.get("reason_kind"),
                    "disposition": entry.get("disposition", outcome),
                    "blocked_reason": entry.get("blocked_reason"),
                    "detail": "",
                    "host_blocked": False,
                }
                if outcome == "failed":
                    ref["detail"] = reference_failure_detail(entry)
                    ref["host_blocked"] = (bool(ref["blocked_reason"])
                                           or ref["disposition"] == "host-blocked")
                by_id[test_id] = ref
                by_file.setdefault(case_path, []).append(test_id)
    if not by_id:
        raise SystemExit("no reference tests selected")
    return {
        "inputs": inputs,
        "inputs_sha256": inputs_digest,
        "files": len(by_file),
        "tests": len(by_id),
        "by_id": by_id,
        "by_file": by_file,
    }


def candidate_record(path, role):
    path = Path(path).resolve()
    if not path.is_file():
        raise SystemExit("missing %s candidate binary %s" % (role, path))
    return {"sha256": sha256_file(path), "size": path.stat().st_size, "role": role}


def parse_candidate(test_id, captured):
    """Map one candidate invocation to an outcome, reason kind, cause and detail."""
    stdout = captured.stdout.decode("utf-8", "backslashreplace")
    stderr = captured.stderr.decode("utf-8", "backslashreplace")
    detail = ""
    if captured.memory_capped:
        return {"outcome": "error", "reason_kind": "memory-limit", "cause": "error/memory-limit", "detail": "memory cap exceeded"}
    if captured.timed_out:
        return {"outcome": "timed_out", "reason_kind": "timeout", "cause": "timeout", "detail": "watchdog expired"}
    if captured.overflow:
        return {"outcome": "error", "reason_kind": "output-overflow", "cause": "error/output-overflow", "detail": ""}
    if captured.status is None:
        return {"outcome": "error", "reason_kind": "unknown", "cause": "error/unknown", "detail": ""}
    matched_line = None
    for raw in stdout.splitlines():
        if SUMMARY_LINE.match(raw):
            continue
        line = RESULT_LINE.match(raw)
        if line and line.group("id") == test_id:
            matched_line = line
            break
    if captured.status < 0:
        return {"outcome": "signaled", "reason_kind": "signal-%d" % (-captured.status),
                "cause": "signaled/%d" % (-captured.status), "detail": sanitize(stderr[:200])}
    label = matched_line.group("label") if matched_line else None
    if label in ("ok",):
        if captured.status == 0:
            return {"outcome": "passed", "reason_kind": None, "cause": "match", "detail": ""}
        return {"outcome": "error", "reason_kind": "exit-%d" % captured.status,
                "cause": "error/exit-%d" % captured.status, "detail": sanitize(stdout[:200])}
    if label in ("skipped",):
        return {"outcome": "skipped", "reason_kind": "test_skip", "cause": "match", "detail": ""}
    if label in ("FAILED", "failed"):
        for raw in stderr.splitlines():
            if raw.strip():
                detail = raw.strip()
                break
        if not detail and matched_line and matched_line.group("detail"):
            detail = matched_line.group("detail")
        return {"outcome": "failed", "reason_kind": "test_failure", "cause": "match",
                "detail": sanitize(detail)}
    if label in ("timed out",):
        return {"outcome": "timed_out", "reason_kind": "timeout", "cause": "match", "detail": ""}
    if label in ("cancelled",):
        return {"outcome": "cancelled", "reason_kind": "cancel", "cause": "cancelled", "detail": ""}
    if label in ("not executed",):
        return {"outcome": "not_executed", "reason_kind": "not_executed", "cause": "not-executed", "detail": ""}
    for raw in stderr.splitlines():
        code = DIAG_CODE.search(raw)
        if code:
            return {"outcome": "refused", "reason_kind": code.group(1),
                    "cause": "refused/%s" % code.group(1), "detail": sanitize(raw)}
    first_err = ""
    for raw in stderr.splitlines():
        if raw.strip():
            first_err = raw.strip()
            break
    for raw in stderr.splitlines():
        trap = TRAP_LINE.match(raw.strip())
        if trap:
            reason = trap.group("reason")
            where = "%s at %s" % (trap.group("frame"), trap.group("at")) if trap.group("at") else trap.group("frame")
            return {"outcome": "error", "reason_kind": "trap-" + reason,
                    "cause": "error/trap-%s" % reason, "detail": sanitize(where)}
    if captured.status == 2 and "0 passed" in stdout and "test result:" in stdout:
        return {"outcome": "refused", "reason_kind": "no-test-selected",
                "cause": "refused/no-test-selected", "detail": "candidate recognized no test with this id"}
    if captured.status == 2:
        code = "diagnostic" if first_err else "exit-2"
        return {"outcome": "refused", "reason_kind": code, "cause": "refused/%s" % code,
                "detail": sanitize(first_err or stdout[:200])}
    if captured.status == 0:
        return {"outcome": "error", "reason_kind": "missing-result-line",
                "cause": "error/missing-result-line", "detail": sanitize(stderr or stdout[:200])}
    return {"outcome": "error", "reason_kind": "exit-%d" % captured.status,
            "cause": "error/exit-%d" % captured.status,
            "detail": sanitize(first_err or stdout[:200])}


def judge(reference, observed):
    """Compare candidate observation against a frozen reference outcome.

    Timed-out runs on either side are infrastructure events and never match or
    protect. The candidate reason category must come from the candidate's own
    recorded observation (`observed["reason_kind"]`), never from the reference.
    """
    ref_outcome = reference["outcome"]
    ref_reason = reference["reason_kind"]
    cand_outcome = observed["outcome"]
    cand_reason = observed["reason_kind"]
    if observed.get("candidate_reason_missing"):
        return "differ", "missing-candidate-reason"
    if ref_outcome == "timed_out":
        return "differ", "timeout/reference"
    if cand_outcome == "timed_out":
        return "differ", "timeout/candidate"
    if ref_outcome == "failed" and cand_outcome == "failed":
        if reference.get("host_blocked"):
            return "differ", "host-blocked/failed"
        ref_detail = reference.get("detail") or ""
        cand_detail = normalize_failure_detail(observed.get("detail") or "")
        if cand_reason != ref_reason or not ref_detail or cand_detail != ref_detail:
            return "differ", "failure-class-only"
        return "match", "match"
    if cand_outcome == ref_outcome and cand_reason == ref_reason:
        return "match", "match"
    if cand_outcome == "refused":
        return "refused", "refused/%s" % cand_reason
    if cand_outcome in ("error", "signaled", "cancelled", "not_executed"):
        return "differ", "%s/%s" % (cand_outcome, cand_reason)
    if cand_outcome == ref_outcome:
        return "differ", "reason/%s-to-%s" % (ref_reason or "none", cand_reason or "none")
    return "differ", "outcome/%s-to-%s" % (ref_outcome, cand_outcome)


def candidate_reason_from_row(row):
    """Independently recorded candidate reason category from a stored row.

    Rows written by strict-v2 carry `candidate_reason_kind`; a `passed`
    candidate observation can only be recorded with no reason (None), so an
    absent column is derivable for passed rows only. Any other absent value
    fails closed as a missing candidate reason.
    """
    if "candidate_reason_kind" in row:
        value = row["candidate_reason_kind"]
        return None if value == "" else value
    if row.get("candidate_outcome") == "passed":
        return None
    return MISSING_CANDIDATE_REASON


MISSING_CANDIDATE_REASON = object()


def judge_row(reference, row, allow_legacy_passed=False):
    """Re-judge a stored frontier.tsv row against its reference record.

    The candidate outcome and reason category are taken from the row's own
    columns; the reference reason is never substituted for candidate data.
    """
    if "candidate_reason_kind" in row:
        cand_reason = row["candidate_reason_kind"]
        cand_reason = None if cand_reason == "" else cand_reason
        missing = False
    elif allow_legacy_passed and row.get("candidate_outcome") == "passed":
        cand_reason = None
        missing = False
    else:
        cand_reason = None
        missing = True
    observed = {
        "outcome": row["candidate_outcome"],
        "reason_kind": cand_reason,
        "detail": row.get("detail", ""),
        "candidate_reason_missing": missing,
    }
    return judge(reference, observed)


def matched_entry(reference, row):
    """Protected evidence entry for a strict match: reference outcome plus the
    independently recorded candidate outcome and reason category."""
    if "candidate_reason_kind" in row:
        cand_reason = row["candidate_reason_kind"]
        cand_reason = None if cand_reason == "" else cand_reason
    elif row.get("candidate_outcome") == "passed":
        cand_reason = None
    else:
        cand_reason = None
    return {
        "outcome": reference["outcome"],
        "reason_kind": reference["reason_kind"],
        "candidate_outcome": row["candidate_outcome"],
        "candidate_reason_kind": cand_reason,
    }


def expected_entry_matches(expected, got):
    """Compare a protected baseline entry against a fresh matched entry.

    Baseline entries recorded before strict-v2 lack the candidate evidence
    fields; those are compared on the reference outcome/reason only until the
    baseline is re-anchored. Entries carrying candidate evidence require it.
    """
    if got is None:
        return False
    if got.get("outcome") != expected.get("outcome") \
            or got.get("reason_kind") != expected.get("reason_kind"):
        return False
    if "candidate_outcome" in expected or "candidate_reason_kind" in expected:
        if got.get("candidate_outcome") != expected.get("candidate_outcome") \
                or got.get("candidate_reason_kind") != expected.get("candidate_reason_kind"):
            return False
    return True


def classification_only_entries(reference, rows):
    """Failed classification-only rows (host-blocked or detail mismatch)."""
    entries = []
    for row in rows:
        if row["candidate_outcome"] != "failed":
            continue
        ref = reference["by_id"].get(row["test_id"])
        if ref is None or ref["outcome"] != "failed":
            continue
        verdict, _ = judge_row(ref, row)
        if verdict == "match":
            continue
        entries.append({
            "test_id": row["test_id"],
            "reference_outcome": ref["outcome"],
            "reference_reason_kind": ref["reason_kind"],
            "reference_blocked_reason": ref["blocked_reason"],
            "reference_detail_normalized": ref["detail"],
            "candidate_outcome": row["candidate_outcome"],
            "why": "host-blocked" if ref["host_blocked"] else "failure-class-only",
        })
    entries.sort(key=lambda item: item["test_id"])
    return entries


def row_for(reference, test_id, observed, problems):
    ref = reference["by_id"][test_id]
    verdict, cause = judge(ref, observed)
    if problems and observed["outcome"] == "passed":
        verdict, cause = "differ", "error/runner-problem"
    return {
        "test_id": test_id,
        "root": ref["root"],
        "path": ref["path"],
        "reference_outcome": ref["outcome"],
        "candidate_outcome": observed["outcome"],
        "verdict": verdict,
        "first_cause": cause,
        "detail": observed["detail"],
        "candidate_reason_kind": observed["reason_kind"] or "",
    }


def make_case_dir(work_root, source_entries, index):
    case = work_root / "cases" / ("case-%05d" % index)
    case.mkdir(parents=True)
    for name in source_entries:
        (case / name).symlink_to((Path(source_entries[name])).resolve())
    (case / ".work").mkdir(exist_ok=True)
    return case


def invoke_candidate(candidate, test_id, case, profile, env, timeout, memory_mb=None):
    command = tr.confine([str(candidate), "test", "--exact-id", test_id], profile, [profile.parent / "work"])
    problems = []
    child = subprocess.Popen(
        command, cwd=str(case), env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=True, restore_signals=True,
    )
    try:
        captured = tr.collect(child, timeout, problems, memory_limit_mb=memory_mb)
    except Exception as error:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            child.wait(timeout=5)
        except Exception:
            pass
        problems.append("runner error: %s" % error)
        captured = tr.Captured(None, b"", b"", False, False, False)
    return captured, problems


def run_detail(args):
    source = Path(args.source).resolve()
    if not source.is_dir():
        raise SystemExit("missing frozen target source %s" % source)
    reference = load_reference(args.reference_dir, roots=tuple(args.root or ()), files=tuple(args.file or ()))
    protected_baseline_path = getattr(args, "protected_baseline", None)
    if protected_baseline_path:
        protected_baseline = load_baseline(protected_baseline_path)
        wanted = set(protected_baseline["protected_map"])
        missing = sorted(wanted - set(reference["by_id"]))
        if missing:
            raise SystemExit("protected baseline ids missing from reference receipts: %s" % missing[:5])
        kept = {tid: reference["by_id"][tid] for tid in sorted(wanted)}
        kept_files = {}
        for tid in sorted(kept):
            kept_files.setdefault(kept[tid]["path"], []).append(tid)
        reference = dict(reference, by_id=kept, by_file=kept_files, files=len(kept_files), tests=len(kept))
    full_roots = sorted({r["root"] for r in reference["by_id"].values()})
    selected_ids = set(reference["by_id"])
    complete = not args.root and not args.file and not args.limit_files and not protected_baseline_path
    # A baseline may only be confirmed over every frozen native test id.
    all_ids = _all_reference_ids(args.reference_dir)
    full_scope = complete and set(reference["by_id"]) == set(all_ids)

    xsht_src = Path(args.candidate).resolve()
    if not xsht_src.is_file():
        raise SystemExit("missing candidate xsht %s" % xsht_src)
    if args.candidate_xsh:
        xsh_src = Path(args.candidate_xsh).resolve()
    else:
        sibling = xsht_src.with_name("xsh")
        xsh_src = sibling if sibling.is_file() else xsht_src
    for path in (xsht_src, xsh_src):
        if not path.is_file():
            raise SystemExit("missing candidate binary %s" % path)

    WORK.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="frontier-run-", dir=str(WORK)))
    base.chmod(0o755)
    try:
        # Snapshot the candidate pair so a concurrent rebuild of the build output
        # directory cannot change or remove the binaries mid-sweep.
        snapshot = base / "candidate"
        snapshot.mkdir()
        xsht = snapshot / "xsht"
        xsh = snapshot / "xsh"
        shutil.copy2(xsht_src, xsht)
        shutil.copy2(xsh_src, xsh)
        xsht.chmod(0o755)
        xsh.chmod(0o755)
        candidates = {"xsht": candidate_record(xsht, "xsht"), "xsh": candidate_record(xsh, "xsh")}

        work_root = base / "work"
        for sub in ("cases", "home", "tmp"):
            (work_root / sub).mkdir(parents=True)
        wires = base / "wires"
        wires.mkdir()
        (wires / "xsht").symlink_to(xsht)
        (wires / "xsh").symlink_to(xsh)
        for name, path in sorted(tr.FIXTURE_TOOLS.items()):
            link = wires / name
            if not link.exists() and not link.is_symlink():
                link.symlink_to(Path(path).resolve())
        profile = base / "sandbox.sb"
        profile.write_bytes(tr.SANDBOX_PROFILE.format(work=os.path.realpath(str(work_root))).encode("utf-8"))
        env = {
            "PATH": "%s:%s" % (wires, tr.SYSTEM_PATH),
            "HOME": str(work_root / "home"),
            "TMPDIR": str(work_root / "tmp"),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "XSH_PREPARED_CACHE": "off",
            "GIT_CEILING_DIRECTORIES": str(base),
        }
        source_entries = {}
        for entry in sorted(source.iterdir(), key=lambda p: p.name):
            if entry.name == ".work":
                continue
            source_entries[entry.name] = str(entry)

        # Group reference tests by file, preserving the reference arrival order.
        by_file = {}
        for test_id in sorted(reference["by_id"]):
            ref = reference["by_id"][test_id]
            by_file.setdefault(ref["path"], []).append(test_id)
        file_paths = sorted(by_file)
        if args.limit_files:
            file_paths = file_paths[:args.limit_files]
            selected_ids = {tid for p in file_paths for tid in by_file[p]}
        file_index = {path: i for i, path in enumerate(file_paths)}
        case_dirs = {}
        for path in file_paths:
            case_dirs[path] = make_case_dir(work_root, source_entries, file_index[path])

        tr.give(work_root)
        memory_mb = getattr(args, "memory_mb", None)

        def probe_file(path):
            test_id = by_file[path][0]
            captured, problems = invoke_candidate(xsht, test_id, case_dirs[path], profile, env, args.timeout, memory_mb)
            return path, parse_candidate(test_id, captured), problems

        # Phase 1: one invocation per file classifies load/parse/check refusals,
        # which apply to every test body in that file. Phase 2 runs the
        # remaining tests from accepted files across one pool so a large file
        # cannot serialize the whole sweep.
        started = time.monotonic()
        rows = []
        pending = []
        workers = max(1, args.jobs)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            probe_results = list(pool.map(probe_file, file_paths))
            for path, observed, problems in probe_results:
                first = by_file[path][0]
                file_level = (observed["outcome"] == "refused"
                              and observed["reason_kind"].startswith(FILE_LEVEL_REFUSAL_PREFIXES))
                results = [(first, observed, problems)]
                if file_level:
                    results.extend((test_id, observed, []) for test_id in by_file[path][1:])
                else:
                    pending.extend((path, test_id) for test_id in by_file[path][1:])
                for test_id, observed, problems in results:
                    rows.append(row_for(reference, test_id, observed, problems))

            def run_one(task):
                path, test_id = task
                captured, problems = invoke_candidate(xsht, test_id, case_dirs[path], profile, env, args.timeout, memory_mb)
                return test_id, parse_candidate(test_id, captured), problems

            for test_id, observed, problems in pool.map(run_one, pending):
                rows.append(row_for(reference, test_id, observed, problems))
        elapsed = time.monotonic() - started
        rows.sort(key=lambda row: (row["root"], row["path"], row["test_id"]))
    finally:
        if not args.keep:
            shutil.rmtree(base, ignore_errors=True)

    selected_ref = {tid: reference["by_id"][tid] for tid in selected_ids}
    counts = Counter(row["verdict"] for row in rows)
    matched_rows = [row for row in rows if row["verdict"] == "match"]
    matched_map = {row["test_id"]: matched_entry(selected_ref[row["test_id"]], row)
                   for row in matched_rows}
    matched_digest = sha256_bytes(canonical_bytes(sorted(matched_map.items())))
    by_outcome = Counter(selected_ref[row["test_id"]]["outcome"] for row in matched_rows)
    causes = Counter(row["first_cause"] for row in rows)
    by_root = {}
    for root in sorted({row["root"] for row in rows}):
        root_rows = [row for row in rows if row["root"] == root]
        by_root[root] = {
            "tests": len(root_rows),
            "matched": sum(1 for row in root_rows if row["verdict"] == "match"),
            "refused": sum(1 for row in root_rows if row["verdict"] == "refused"),
            "differ": sum(1 for row in root_rows if row["verdict"] == "differ"),
            "first_cause": dict(sorted(Counter(row["first_cause"] for row in root_rows).items())),
        }
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    tsv_path = out_dir / "frontier.tsv"
    data = "\t".join(TSV_COLUMNS) + "\n"
    for row in rows:
        data += "\t".join(str(row[column]) for column in TSV_COLUMNS) + "\n"
    tsv_path.write_text(data, encoding="utf-8")
    report = {
        "schema": RUN_SCHEMA,
        "judge": JUDGE_VERSION,
        "candidate": candidates,
        "reference": {
            "inputs": reference["inputs"],
            "inputs_sha256": reference["inputs_sha256"],
            "files": reference["files"],
            "tests": reference["tests"],
        },
        "scope": {
            "roots": list(args.root or []),
            "files_filter": list(args.file or []),
            "limit_files": args.limit_files,
            "files": len(file_paths),
            "tests": len(rows),
            "reference_tests_in_scope": len(selected_ref),
            "complete": complete,
            "full_scope": full_scope,
            "protected_baseline": protected_baseline_path or "",
        },
        "counts": {
            "reference": len(rows),
            "matched": counts.get("match", 0),
            "unmatched": len(rows) - counts.get("match", 0),
            "refused": counts.get("refused", 0),
            "differ": counts.get("differ", 0),
            "matched_by_outcome": {name: by_outcome.get(name, 0) for name in REFERENCE_OUTCOMES},
            "timeouts_excluded": sum(1 for row in rows
                                     if row["candidate_outcome"] == "timed_out"
                                     or row["reference_outcome"] == "timed_out"),
        },
        "matched_sha256": matched_digest,
        "first_cause": dict(sorted(causes.items())),
        "by_root": by_root,
        "rows": {"frontier_tsv": "frontier.tsv", "sha256": sha256_file(tsv_path),
                 "bytes": tsv_path.stat().st_size},
        "problems": [],
        "elapsed_seconds": round(elapsed, 3),
    }
    report["problems"] = [] if len(rows) == len(selected_ref) else [
        "row count %d != selected reference tests %d" % (len(rows), len(selected_ref))]
    baseline_path = args.baseline or protected_baseline_path
    if baseline_path:
        baseline = load_baseline(baseline_path)
        protected = baseline["protected_map"]
        in_scope = [test_id for test_id in protected if test_id in selected_ids]
        regressions = []
        for test_id in in_scope:
            expected = protected[test_id]
            got = matched_map.get(test_id)
            if not expected_entry_matches(expected, got):
                regressions.append(test_id)
        report["protected"] = {
            "baseline": str(baseline_path),
            "count": len(protected),
            "in_scope": len(in_scope),
            "matched": len(in_scope) - len(regressions),
            "regressed": sorted(regressions),
            "out_of_scope": len(protected) - len(in_scope),
        }
    (out_dir / "run.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": RUN_SCHEMA, "candidate": candidates, "scope": report["scope"],
        "counts": report["counts"], "first_cause": report["first_cause"],
        "protected": report.get("protected"), "problems": report["problems"],
        "out": str(out_dir / "run.json"), "elapsed_seconds": report["elapsed_seconds"],
    }, indent=2, sort_keys=True))
    return 0 if not report["problems"] and not report.get("protected", {}).get("regressed") else 1


def _all_reference_ids(reference_dir):
    ids = []
    for path in sorted(Path(reference_dir).glob("*.jsonl")):
        for record in read_jsonl(path):
            if record.get("record_kind") == "test-file":
                for entry in record.get("outcomes") or []:
                    ids.append(entry["test_id"])
    return ids


def load_baseline(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != BASELINE_SCHEMA:
        raise SystemExit("unexpected baseline schema in %s" % path)
    protected = {}
    for item in data.get("protected", []):
        test_id = item["test_id"]
        if test_id in protected:
            raise SystemExit("duplicate protected test id in %s: %s" % (path, test_id))
        entry = {"outcome": item["outcome"], "reason_kind": item.get("reason_kind")}
        if "candidate_outcome" in item or "candidate_reason_kind" in item:
            entry["candidate_outcome"] = item.get("candidate_outcome")
            entry["candidate_reason_kind"] = item.get("candidate_reason_kind")
        protected[test_id] = entry
    data["protected_map"] = protected
    return data


def read_rows(path):
    path = Path(path)
    if path.suffix == ".gz":
        text = gzip.decompress(path.read_bytes()).decode("utf-8")
    else:
        text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines:
        raise SystemExit("bad frontier.tsv header in %s" % path)
    header = tuple(lines[0].split("\t"))
    if header == TSV_COLUMNS[:TSV_DIGEST_COLUMNS + 1]:
        columns = TSV_COLUMNS[:TSV_DIGEST_COLUMNS + 1]
    elif header == TSV_COLUMNS:
        columns = TSV_COLUMNS
    else:
        raise SystemExit("bad frontier.tsv header in %s" % path)
    rows = []
    for line in lines[1:]:
        parts = line.split("\t")
        if len(parts) != len(columns):
            raise SystemExit("bad frontier.tsv row in %s: %r" % (path, line[:80]))
        row = dict(zip(columns, parts))
        rows.append(row)
    return rows


def mark_unsteady(rows_bytes, test_ids):
    """Gives the rows whose match differed between runs a verdict of their own."""
    lines = rows_bytes.decode("utf-8").splitlines(keepends=True)
    verdict = lines[0].rstrip("\n").split("\t").index("verdict")
    for at, line in enumerate(lines):
        cells = line.split("\t")
        if cells[0] in test_ids:
            cells[verdict] = "unsteady"
            lines[at] = "\t".join(cells)
    return "".join(lines).encode("utf-8")


def cmd_ratchet(args):
    run_paths = [Path(p).resolve() for p in args.run]
    every = args.in_every_run
    if len(run_paths) < 3 if every else len(run_paths) != 2:
        raise SystemExit("ratchet requires two run.json files that agree, or --in-every-run and at least three")
    runs = [json.loads(path.read_text(encoding="utf-8")) for path in run_paths]
    problems = []
    for path, run in zip(run_paths, runs):
        if run.get("schema") != RUN_SCHEMA:
            problems.append("%s: bad schema" % path.name)
        if run.get("problems"):
            problems.append("%s: run reported problems %s" % (path.name, run["problems"]))
        if not run.get("scope", {}).get("complete"):
            problems.append("%s: run is not complete (filtered or limited)" % path.name)
        if not run.get("scope", {}).get("full_scope"):
            problems.append("%s: run does not cover every frozen native test id" % path.name)
        rows_path = path.parent / run.get("rows", {}).get("frontier_tsv", "")
        if not rows_path.is_file():
            problems.append("%s: missing rows file" % path.name)
        elif sha256_file(rows_path) != run.get("rows", {}).get("sha256"):
            problems.append("%s: rows digest mismatch" % path.name)
    if any(run["candidate"] != runs[0]["candidate"] for run in runs):
        problems.append("runs used different candidate artifacts")
    if any(run["reference"]["inputs_sha256"] != runs[0]["reference"]["inputs_sha256"] for run in runs):
        problems.append("runs used different reference inputs")
    if runs[0]["reference"]["inputs_sha256"] != reference_inputs(args.reference_dir)[1]:
        problems.append("reference receipts on disk differ from recorded runs")
    if not every and runs[0]["matched_sha256"] != runs[1]["matched_sha256"]:
        problems.append("runs disagree on matched outcome set")
    if problems:
        print(json.dumps({"ratchet": "refused", "problems": problems}, indent=2, sort_keys=True))
        return 1
    # Build the matched map from the rows, checking it against the recorded digest.
    reference = load_reference(args.reference_dir)
    matched_maps = []
    rows_by_run = []
    for path, run in zip(run_paths, runs):
        rows = read_rows(path.parent / run["rows"]["frontier_tsv"])
        rows_by_run.append(rows)
        match_map = {}
        for row in rows:
            if row["verdict"] != "match":
                continue
            ref = reference["by_id"].get(row["test_id"])
            if ref is None:
                problems.append("row test id not in reference: %s" % row["test_id"])
                continue
            if row["reference_outcome"] != ref["outcome"]:
                problems.append("row reference outcome differs from reference: %s" % row["test_id"])
            if "candidate_reason_kind" not in row:
                problems.append("%s: match row lacks recorded candidate reason: %s" % (path.name, row["test_id"]))
                continue
            verdict, cause = judge_row(ref, row)
            if verdict != "match":
                problems.append("%s: non-strict match row %s (%s)" % (path.name, row["test_id"], cause))
            match_map[row["test_id"]] = matched_entry(ref, row)
        if sha256_bytes(canonical_bytes(sorted(match_map.items()))) != run["matched_sha256"]:
            problems.append("%s: matched map digest does not match rows" % path.name)
        matched_maps.append(match_map)
    unsteady = []
    for test_id in sorted(set().union(*matched_maps)):
        entries = [match_map.get(test_id) for match_map in matched_maps]
        if all(entry == entries[0] for entry in entries):
            continue
        unsteady.append({"test_id": test_id, "matched": sum(entry is not None for entry in entries), "runs": len(runs)})
    if unsteady and not every:
        problems.append("runs disagree on matched outcomes")
    for item in unsteady:
        for match_map in matched_maps:
            match_map.pop(item["test_id"], None)
    baseline_path = Path(args.out_dir) / "baseline.json"
    old_map = {}
    if baseline_path.exists():
        baseline = load_baseline(baseline_path)
        if baseline["reference"]["inputs_sha256"] != runs[0]["reference"]["inputs_sha256"]:
            problems.append("existing baseline was recorded against different reference receipts")
        old_map = baseline["protected_map"]
    classification_lists = [classification_only_entries(reference, rows) for rows in rows_by_run]
    host_flakes = load_host_flakes()
    classification_maps = [{item["test_id"]: item for item in items} for items in classification_lists]
    cl_differing = sorted(test_id for test_id in set().union(*classification_maps)
                          if any(one.get(test_id) != classification_maps[0].get(test_id) for one in classification_maps))
    if every:
        classification_lists[0] = [item for item in classification_lists[0] if item["test_id"] not in cl_differing]
        cl_differing = []
    waived = []
    unwaived = []
    for test_id in cl_differing:
        entry = host_flakes.get(test_id)
        if entry is None:
            unwaived.append(test_id)
            continue
        if test_id in old_map:
            problems.append("host-flake row is protected: %s" % test_id)
            continue
        waived.append({
            "test_id": test_id,
            "host_cause": entry["host_cause"],
            "receipt": entry["receipt"],
            "evidence": entry["evidence"],
            "recorded_utc": entry["recorded_utc"],
            "runs": {
                "run_a": classification_maps[0].get(test_id),
                "run_b": classification_maps[1].get(test_id),
            },
        })
    if unwaived:
        problems.append("runs disagree on classification-only failures: %s" % ", ".join(unwaived[:5]))
    classification_only = classification_lists[0]
    new_map = matched_maps[0]
    if old_map:
        regressed = sorted(test_id for test_id, expected in old_map.items()
                           if not expected_entry_matches(expected, new_map.get(test_id)))
        if regressed:
            problems.append("protected outcome regressions: %s" % ", ".join(regressed[:10]))
    if problems:
        print(json.dumps({"ratchet": "refused", "problems": problems}, indent=2, sort_keys=True))
        return 1
    added = sorted(set(new_map) - set(old_map))
    removed = sorted(set(old_map) - set(new_map))
    if removed:
        print(json.dumps({"ratchet": "refused", "problems": ["baseline would lose %d protected ids" % len(removed)]},
                         indent=2, sort_keys=True))
        return 1
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    protected = []
    for test_id in sorted(new_map):
        item = {"test_id": test_id, "outcome": new_map[test_id]["outcome"],
                "reason_kind": new_map[test_id]["reason_kind"],
                "candidate_outcome": new_map[test_id].get("candidate_outcome"),
                "candidate_reason_kind": new_map[test_id].get("candidate_reason_kind")}
        ref = reference["by_id"].get(test_id)
        if item["outcome"] == "failed" and ref is not None:
            item["reference_detail_normalized"] = ref["detail"]
            item["reference_blocked_reason"] = ref["blocked_reason"]
        protected.append(item)
    protection = Counter(item["outcome"] for item in protected)
    passing = "".join(item["test_id"] + "\n" for item in protected)
    (out_dir / "passing.txt").write_text(passing, encoding="utf-8")
    rows_bytes = (run_paths[0].parent / runs[0]["rows"]["frontier_tsv"]).read_bytes()
    if unsteady:
        rows_bytes = mark_unsteady(rows_bytes, {item["test_id"] for item in unsteady})
    plain_rows = out_dir / "frontier.tsv"
    if plain_rows.exists():
        plain_rows.unlink()
    gz_rows = out_dir / "frontier.tsv.gz"
    gz_rows.write_bytes(gzip.compress(rows_bytes, 9, mtime=0))
    frontier_sha = sha256_bytes(rows_bytes)
    baseline = {
        "schema": BASELINE_SCHEMA,
        "judge": JUDGE_VERSION,
        "strict": True,
        "classification_only": classification_only,
        "host_flake_waivers": waived,
        "agreement": {"runs": len(runs),
                      "identical_matched_sets": max(Counter(run["matched_sha256"] for run in runs).values()),
                      "protected": "matched in every run" if every else "matched in both runs"},
        "unsteady": unsteady,
        "scope": "native-test-body:all",
        "reference": {
            "inputs": runs[0]["reference"]["inputs"],
            "inputs_sha256": runs[0]["reference"]["inputs_sha256"],
            "files": runs[0]["reference"]["files"],
            "tests": runs[0]["reference"]["tests"],
        },
        "candidate": runs[0]["candidate"],
        "confirmed_by": [
            {"run_json_sha256": sha256_file(path),
             "matched_sha256": run["matched_sha256"],
             "rows_sha256": run["rows"]["sha256"],
             "elapsed_seconds": run.get("elapsed_seconds")}
            for path, run in zip(run_paths, runs)
        ],
        "protection": {name: protection.get(name, 0) for name in REFERENCE_OUTCOMES},
        "protected": protected,
        "added_this_confirm": added,
        "passing_txt_sha256": sha256_file(out_dir / "passing.txt"),
        "frontier_tsv_sha256": frontier_sha,
        "frontier_tsv_bytes": len(rows_bytes),
        "frontier_tsv_gz": gz_rows.name,
        "frontier_tsv_gz_sha256": sha256_file(gz_rows),
        "frontier_tsv_gz_bytes": gz_rows.stat().st_size,
    }
    (out_dir / "baseline.json").write_text(json.dumps(baseline, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = {
        "schema": SUMMARY_SCHEMA,
        "judge": JUDGE_VERSION,
        "strict": True,
        "classification_only": {
            "count": len(classification_only),
            "by_why": dict(sorted(Counter(item["why"] for item in classification_only).items())),
        },
        "host_flake_waivers": {
            "count": len(waived),
            "rows": [{"test_id": item["test_id"], "host_cause": item["host_cause"],
                      "receipt": item["receipt"]} for item in waived],
        },
        "scope": "native-test-body:all; " + tr.HOST_SCOPE + "; compatibility frontier, not qualification",
        "reference": baseline["reference"],
        "candidate": baseline["candidate"],
        "counts": {
            "reference_tests": baseline["reference"]["tests"],
            "matched": len(protected),
            "matched_by_outcome": {name: protection.get(name, 0) for name in REFERENCE_OUTCOMES},
            "unsteady": len(unsteady),
            "unmatched": baseline["reference"]["tests"] - len(protected) - len(unsteady),
            "refused": runs[0]["counts"]["refused"],
            "differ": baseline["reference"]["tests"] - len(protected) - len(unsteady) - runs[0]["counts"]["refused"],
        },
        "first_cause": runs[0]["first_cause"],
        "by_root": runs[0]["by_root"],
        "protected": {
            "count": len(protected),
            "by_outcome": {name: protection.get(name, 0) for name in REFERENCE_OUTCOMES},
            "added_this_confirm": added,
        },
        "files": {
            "baseline_sha256": sha256_file(out_dir / "baseline.json"),
            "passing_txt_sha256": baseline["passing_txt_sha256"],
            "frontier_tsv_sha256": frontier_sha,
            "frontier_tsv_bytes": baseline["frontier_tsv_bytes"],
            "frontier_tsv_gz": baseline["frontier_tsv_gz"],
            "frontier_tsv_gz_sha256": baseline["frontier_tsv_gz_sha256"],
            "frontier_tsv_gz_bytes": baseline["frontier_tsv_gz_bytes"],
        },
        "confirmed_by": baseline["confirmed_by"],
        "agreement": baseline["agreement"],
        "unsteady": unsteady,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "ratchet": "updated", "judge": JUDGE_VERSION, "protected": len(protected), "added": added,
        "classification_only": summary["classification_only"],
        "host_flake_waived": [item["test_id"] for item in waived],
        "host_flake_waived_detail": waived,
        "matched_by_outcome": summary["counts"]["matched_by_outcome"],
        "first_cause": summary["first_cause"], "out": str(out_dir),
    }, indent=2, sort_keys=True))
    return 0


def cmd_verify(args):
    out_dir = Path(args.out_dir).resolve()
    problems = []
    try:
        baseline = load_baseline(out_dir / "baseline.json")
    except SystemExit as error:
        print(json.dumps({"verify": "failed", "problems": [str(error)]}, indent=2, sort_keys=True))
        return 1
    reference = load_reference(args.reference_dir)
    if baseline["reference"]["inputs_sha256"] != reference["inputs_sha256"]:
        problems.append("baseline reference inputs digest differs from frozen receipts")
    if baseline["reference"]["inputs"] != reference["inputs"]:
        problems.append("baseline reference input file digests differ")
    if len(reference["by_id"]) != baseline["reference"]["tests"]:
        problems.append("baseline reference test count differs from frozen receipts")
    protected = baseline["protected_map"]
    for item in baseline.get("protected", []):
        test_id = item["test_id"]
        ref = reference["by_id"].get(test_id)
        if ref is None:
            problems.append("protected id not in reference: %s" % test_id)
        elif ref["outcome"] != item["outcome"] or ref["reason_kind"] != item.get("reason_kind"):
            problems.append("protected id disagrees with frozen reference: %s" % test_id)
    passing_path = out_dir / "passing.txt"
    if not passing_path.is_file():
        problems.append("missing passing.txt")
    else:
        if sha256_file(passing_path) != baseline.get("passing_txt_sha256"):
            problems.append("passing.txt digest differs from baseline")
        passing_ids = passing_path.read_text(encoding="utf-8").splitlines()
        if passing_ids != sorted(protected):
            problems.append("passing.txt ids differ from protected baseline ids")
    frontier_path = out_dir / "frontier.tsv.gz"
    if not frontier_path.is_file():
        problems.append("missing frontier.tsv.gz")
    else:
        rows_bytes = gzip.decompress(frontier_path.read_bytes())
        if sha256_file(frontier_path) != baseline.get("frontier_tsv_gz_sha256"):
            problems.append("frontier.tsv.gz digest differs from baseline")
        if sha256_bytes(rows_bytes) != baseline.get("frontier_tsv_sha256"):
            problems.append("frontier.tsv digest differs from baseline")
        if len(rows_bytes) != baseline.get("frontier_tsv_bytes"):
            problems.append("frontier.tsv size differs from baseline")
        rows = read_rows(frontier_path)
        match_map = {}
        for row in rows:
            if row["verdict"] == "match":
                ref = reference["by_id"].get(row["test_id"])
                if ref is None:
                    problems.append("frontier.tsv match id not in reference: %s" % row["test_id"])
                    continue
                if row["reference_outcome"] != ref["outcome"]:
                    problems.append("frontier.tsv reference outcome differs: %s" % row["test_id"])
                verdict, cause = judge_row(ref, row, allow_legacy_passed=True)
                if verdict != "match":
                    problems.append("frontier.tsv match row fails strict judge: %s (%s)"
                                    % (row["test_id"], cause))
                    continue
                if "candidate_reason_kind" in row:
                    match_map[row["test_id"]] = matched_entry(ref, row)
                else:
                    match_map[row["test_id"]] = {"outcome": ref["outcome"],
                                                 "reason_kind": ref["reason_kind"]}
        if match_map != protected:
            problems.append("frontier.tsv matched set differs from protected baseline")
        if len(rows) != baseline["reference"]["tests"]:
            problems.append("frontier.tsv row count differs from reference test count")
        verdict_counts = Counter(row["verdict"] for row in rows)
        unsteady = {item["test_id"] for item in baseline.get("unsteady", [])}
        if {row["test_id"] for row in rows if row["verdict"] == "unsteady"} != unsteady:
            problems.append("frontier.tsv unsteady rows differ from baseline")
        if verdict_counts["refused"] + verdict_counts["differ"] + len(unsteady) != len(rows) - len(protected):
            problems.append("frontier.tsv verdict counts inconsistent")
    summary_path = out_dir / "summary.json"
    if not summary_path.is_file():
        problems.append("missing summary.json")
    else:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        if summary.get("schema") != SUMMARY_SCHEMA:
            problems.append("bad summary schema")
        if summary.get("reference", {}).get("inputs_sha256") != reference["inputs_sha256"]:
            problems.append("summary reference digest differs")
        if summary.get("candidate") != baseline["candidate"]:
            problems.append("summary candidate differs from baseline")
        if summary.get("counts", {}).get("matched") != len(protected):
            problems.append("summary matched count differs from baseline")
        protection = Counter(item["outcome"] for item in baseline.get("protected", []))
        if summary.get("counts", {}).get("matched_by_outcome") != {
                name: protection.get(name, 0) for name in REFERENCE_OUTCOMES}:
            problems.append("summary matched_by_outcome differs")
        if summary.get("files", {}).get("baseline_sha256") != sha256_file(out_dir / "baseline.json"):
            problems.append("summary baseline digest differs")
        if summary.get("files", {}).get("frontier_tsv_sha256") != baseline.get("frontier_tsv_sha256"):
            problems.append("summary frontier digest differs")
        if summary.get("files", {}).get("frontier_tsv_gz_sha256") != baseline.get("frontier_tsv_gz_sha256"):
            problems.append("summary frontier gz digest differs")
    result = {
        "schema": "transfusion.compat.frontier-verify/v1",
        "verify": "ok" if not problems else "failed",
        "problems": problems,
        "reference_tests": len(reference["by_id"]),
        "protected": len(protected),
        "protection": baseline.get("protection", {}),
        "candidate": baseline.get("candidate"),
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not problems else 1


def _sh_quote(text):
    return "'" + str(text).replace("'", "'\\''") + "'"


def _write_wrapper(path, mapping, details=None):
    details = details or {}
    lines = [
        "#!/bin/sh",
        "tid=''",
        "prev=''",
        'for arg in "$@"; do',
        '  if [ "$prev" = "--exact-id" ]; then tid="$arg"; break; fi',
        '  prev="$arg"',
        "done",
        'case "$tid" in',
    ]
    for test_id in sorted(mapping):
        outcome = mapping[test_id]
        lines.append("  %s)" % _sh_quote(test_id))
        if outcome == "passed":
            lines.extend([
                '    printf \'%s ... ok\\n\' "$tid"',
                "    printf 'test result: ok. 1 passed; 0 failed; 0 skipped\\n'",
                "    exit 0",
            ])
        elif outcome == "failed":
            detail = details.get(test_id, "assertion failed")
            lines.extend([
                '    printf \'%s ... FAILED\\n\' "$tid"',
                "    printf 'test result: FAILED. 0 passed; 1 failed; 0 skipped\\n'",
                "    printf '  %%s\\n' %s >&2" % _sh_quote(detail),
                "    exit 1",
            ])
        elif outcome == "skipped":
            lines.extend([
                '    printf \'%s ... skipped\\n\' "$tid"',
                "    printf 'test result: ok. 0 passed; 0 failed; 1 skipped\\n'",
                "    exit 0",
            ])
        elif outcome == "timed_out":
            lines.extend([
                "    sleep 30",
                "    exit 0",
            ])
        else:
            lines.extend([
                "    printf 'err[parse.unexpected-token]: expected expression\\n  fixture:1:1\\n  ^\\n' >&2",
                "    exit 2",
            ])
        lines.append("    ;;")
    lines.extend([
        "  *)",
        "    printf 'err[parse.unexpected-token]: expected expression\\n  fixture:1:1\\n  ^\\n' >&2",
        "    exit 2",
        "    ;;",
        "esac",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.chmod(0o755)


def _self_run(source, reference_dir, candidate, out_dir, jobs=2, timeout=10.0):
    ns = argparse.Namespace(source=str(source), reference_dir=str(reference_dir), root=[], file=[],
                            limit_files=None, candidate=str(candidate), candidate_xsh=str(candidate),
                            timeout=timeout, jobs=jobs, out_dir=str(out_dir), baseline=None, keep=False,
                            protected_baseline=None)
    return run_detail(ns)


def cmd_self_test(args):
    WORK.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="frontier-selftest-", dir=str(WORK)))
    checks = []
    passed = True
    try:
        source = scratch / "source"
        (source / "tests" / "s").mkdir(parents=True)
        (source / "tests" / "s" / "a.xsh").write_text("test t_pass {}\ntest t_fail {}\ntest t_skip {}\n",
                                                       encoding="utf-8")
        (source / "tests" / "s" / "b.xsh").write_text("test t_parse {}\n", encoding="utf-8")
        reference_dir = scratch / "reference"
        reference_dir.mkdir()
        a_record = {
            "schema": "transfusion.compat.native-file-receipt/v1",
            "record_kind": "test-file", "case_id": "native/tests/s/a.xsh",
            "path": "tests/s/a.xsh", "root": "tests/s", "denominator": "native-test-body",
            "outcomes": [
                {"test_id": "tests/s/a.xsh::t_pass", "outcome": "passed"},
                {"test_id": "tests/s/a.xsh::t_fail", "outcome": "failed", "reason_kind": "test_failure",
                 "reason": json.dumps({"kind": "test_failure", "detail": "assertion failed"})},
                {"test_id": "tests/s/a.xsh::t_skip", "outcome": "skipped", "reason_kind": "test_skip"},
            ],
        }
        b_record = {
            "schema": "transfusion.compat.native-file-receipt/v1",
            "record_kind": "test-file", "case_id": "native/tests/s/b.xsh",
            "path": "tests/s/b.xsh", "root": "tests/s", "denominator": "native-test-body",
            "outcomes": [{"test_id": "tests/s/b.xsh::t_parse", "outcome": "passed"}],
        }
        (reference_dir / "tests__s.jsonl").write_text(
            json.dumps(a_record, sort_keys=True) + "\n" + json.dumps(b_record, sort_keys=True) + "\n",
            encoding="utf-8")
        mapping = {
            "tests/s/a.xsh::t_pass": "passed",
            "tests/s/a.xsh::t_fail": "failed",
            "tests/s/a.xsh::t_skip": "skipped",
            "tests/s/b.xsh::t_parse": "refused",
        }
        good = scratch / "candidate-good"
        _write_wrapper(good, mapping)
        run1 = scratch / "run1"
        run2 = scratch / "run2"
        rc1 = _self_run(source, reference_dir, good, run1)
        rc2 = _self_run(source, reference_dir, good, run2)
        r1 = json.loads((run1 / "run.json").read_text())
        r2 = json.loads((run2 / "run.json").read_text())
        checks.append({"name": "run/matches", "ok": rc1 == 0 and rc2 == 0
                       and r1["counts"]["matched"] == 3 and r1["counts"]["refused"] == 1,
                       "detail": r1["counts"]})
        ok = r1["matched_sha256"] == r2["matched_sha256"]
        checks.append({"name": "run/agreeing-deterministic", "ok": ok, "detail": r1["matched_sha256"]})
        out = scratch / "baseline"
        ratchet_ok = _ratchet(scratch, [run1 / "run.json", run2 / "run.json"], out, reference_dir) == 0
        checks.append({"name": "ratchet/confirm-two-agreeing-runs",
                       "ok": ratchet_ok and (out / "baseline.json").is_file(),
                       "detail": "protected 3"})
        verify_ok = _verify(reference_dir, out) == 0
        checks.append({"name": "verify/baseline-consistent", "ok": verify_ok, "detail": ""})
        # Mutated candidate: one protected passed test now fails.
        mutated = scratch / "candidate-mutated"
        bad_mapping = dict(mapping)
        bad_mapping["tests/s/a.xsh::t_pass"] = "failed"
        _write_wrapper(mutated, bad_mapping)
        run_bad = scratch / "run-bad"
        rc_bad = _self_run(source, reference_dir, mutated, run_bad, jobs=2)
        # Attach the existing baseline for regression reporting.
        ns = argparse.Namespace(source=str(source), reference_dir=str(reference_dir), root=[], file=[],
                                limit_files=None, candidate=str(mutated), candidate_xsh=str(mutated),
                                timeout=10.0, jobs=2, out_dir=str(run_bad), baseline=str(out / "baseline.json"),
                                keep=False)
        rc_bad = run_detail(ns)
        bad_report = json.loads((run_bad / "run.json").read_text())
        regressed = bad_report.get("protected", {}).get("regressed", [])
        checks.append({"name": "regression/reported",
                       "ok": rc_bad == 1 and regressed == ["tests/s/a.xsh::t_pass"],
                       "detail": regressed})
        # Ratchet must refuse to remove a protected outcome.
        refused = _ratchet(scratch, [run_bad / "run.json", run_bad / "run.json"], out, reference_dir)
        checks.append({"name": "ratchet/refuses-regression", "ok": refused == 1,
                       "detail": "exit %d" % refused})
        # Runs with different candidate artifacts must not confirm.
        mismatch = _ratchet(scratch, [run1 / "run.json", run_bad / "run.json"], out, reference_dir)
        checks.append({"name": "ratchet/refuses-different-artifacts", "ok": mismatch == 1,
                       "detail": "exit %d" % mismatch})
        # A new match confirmed by two runs of the same artifact grows the baseline.
        improved = scratch / "candidate-improved"
        good_mapping = dict(mapping)
        good_mapping["tests/s/b.xsh::t_parse"] = "passed"
        _write_wrapper(improved, good_mapping)
        imp1 = scratch / "imp1"
        imp2 = scratch / "imp2"
        _self_run(source, reference_dir, improved, imp1)
        _self_run(source, reference_dir, improved, imp2)
        grown = _ratchet(scratch, [imp1 / "run.json", imp2 / "run.json"], out, reference_dir)
        new_baseline = json.loads((out / "baseline.json").read_text())
        checks.append({"name": "ratchet/grows-baseline",
                       "ok": grown == 0 and len(new_baseline["protected"]) == 4
                       and new_baseline["added_this_confirm"] == ["tests/s/b.xsh::t_parse"],
                       "detail": "protected %d" % len(new_baseline["protected"])})
        checks.append({"name": "verify/grown-baseline", "ok": _verify(reference_dir, out) == 0, "detail": ""})
        # Tampered reference receipt: verify must fail on the digest.
        tamper_ref = scratch / "reference-tampered"
        shutil.copytree(reference_dir, tamper_ref)
        with open(tamper_ref / "tests__s.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"record_kind": "test-file", "path": "tests/s/c.xsh",
                                     "root": "tests/s", "outcomes": [
                                         {"test_id": "tests/s/c.xsh::t_extra", "outcome": "passed"}]}) + "\n")
        tampered_ref_ok = _verify(tamper_ref, out) == 1
        checks.append({"name": "verify/rejects-tampered-reference", "ok": tampered_ref_ok, "detail": ""})
        # Tampered passing.txt: verify must fail.
        passing = out / "passing.txt"
        original = passing.read_text(encoding="utf-8")
        passing.write_text("tests/s/b.xsh::t_parse\n", encoding="utf-8")
        tampered_passing_ok = _verify(reference_dir, out) == 1
        passing.write_text(original, encoding="utf-8")
        checks.append({"name": "verify/rejects-tampered-passing", "ok": tampered_passing_ok, "detail": ""})
        # Runner memory cap: a candidate session that exceeds the cap is killed,
        # reported as memory_capped, and leaves no live process behind.
        hog = subprocess.Popen(
            [sys.executable, "-c", "import time; x = bytearray(200 * 1024 * 1024); x[0::4096] = bytes([1]) * (len(x) // 4096); time.sleep(10)"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, restore_signals=True)
        cap_problems = []
        capped = tr.collect(hog, 10.0, cap_problems, memory_limit_mb=64)
        checks.append({"name": "runner/memory-cap-kills-session",
                       "ok": capped.memory_capped and not capped.timed_out and hog.poll() is not None
                             and not any("left processes" in p for p in cap_problems),
                       "detail": cap_problems})
        strict_source = scratch / "strict-source"
        (strict_source / "tests" / "s").mkdir(parents=True)
        (strict_source / "tests" / "s" / "c.xsh").write_text(
            "test t_gmatch {}\ntest t_gdiff {}\ntest t_hb {}\n", encoding="utf-8")
        strict_ref = scratch / "strict-reference"
        strict_ref.mkdir()
        c_record = {
            "schema": "transfusion.compat.native-file-receipt/v1",
            "record_kind": "test-file", "case_id": "native/tests/s/c.xsh",
            "path": "tests/s/c.xsh", "root": "tests/s", "denominator": "native-test-body",
            "outcomes": [
                {"test_id": "tests/s/c.xsh::t_gmatch", "outcome": "failed",
                 "reason_kind": "test_failure",
                 "reason": json.dumps({"kind": "test_failure",
                                       "detail": "AssertionError.Failed: assertion failed: x == 1\nleft: 0\nright: 1"})},
                {"test_id": "tests/s/c.xsh::t_gdiff", "outcome": "failed",
                 "reason_kind": "test_failure",
                 "reason": json.dumps({"kind": "test_failure",
                                       "detail": "AssertionError.Failed: assertion failed: expected zero"})},
                {"test_id": "tests/s/c.xsh::t_hb", "outcome": "failed",
                 "reason_kind": "test_failure", "blocked_reason": "sandbox-denied",
                 "reason": json.dumps({"kind": "test_failure",
                                       "detail": "AssertionError.Failed: assertion failed: x == 1\nleft: 0\nright: 1"})},
            ],
        }
        (strict_ref / "tests__s.jsonl").write_text(
            json.dumps(c_record, sort_keys=True) + "\n", encoding="utf-8")
        strict_rows = load_reference(strict_ref)["by_id"]
        gmatch_ref = strict_rows["tests/s/c.xsh::t_gmatch"]
        hb_ref = strict_rows["tests/s/c.xsh::t_hb"]
        same_detail = "AssertionError.Failed: assertion failed: x == 1 left: 0 right: 1"
        hb_obs = {"outcome": "failed", "reason_kind": "test_failure", "detail": same_detail}
        checks.append({
            "name": "judge/host-blocked-never-matches",
            "ok": hb_ref["host_blocked"] and hb_ref["blocked_reason"] == "sandbox-denied"
                  and judge(hb_ref, hb_obs) == ("differ", "host-blocked/failed"),
            "detail": judge(hb_ref, hb_obs),
        })
        disp_ref = scratch / "disp-reference"
        disp_ref.mkdir()
        disp_record = {
            "schema": "transfusion.compat.native-file-receipt/v1",
            "record_kind": "test-file", "case_id": "native/tests/s/d.xsh",
            "path": "tests/s/d.xsh", "root": "tests/s", "denominator": "native-test-body",
            "outcomes": [{"test_id": "tests/s/d.xsh::t_disp", "outcome": "failed",
                          "reason_kind": "test_failure", "disposition": "host-blocked",
                          "reason": json.dumps({"kind": "test_failure", "detail": "same detail"})}],
        }
        (disp_ref / "tests__s.jsonl").write_text(
            json.dumps(disp_record, sort_keys=True) + "\n", encoding="utf-8")
        disp = load_reference(disp_ref)["by_id"]["tests/s/d.xsh::t_disp"]
        disp_obs = {"outcome": "failed", "reason_kind": "test_failure", "detail": "same detail"}
        checks.append({
            "name": "judge/host-blocked-disposition-never-matches",
            "ok": disp["host_blocked"] and judge(disp, disp_obs) == ("differ", "host-blocked/failed"),
            "detail": judge(disp, disp_obs),
        })
        checks.append({
            "name": "judge/matching-normalized-detail-matches",
            "ok": gmatch_ref["detail"] == same_detail and not gmatch_ref["host_blocked"]
                  and judge(gmatch_ref, hb_obs) == ("match", "match"),
            "detail": gmatch_ref["detail"],
        })
        diff_obs = {"outcome": "failed", "reason_kind": "test_failure",
                    "detail": "AssertionError.Failed: assertion failed: unrelated lowering trap"}
        checks.append({
            "name": "judge/differing-detail-failure-class-only",
            "ok": judge(gmatch_ref, diff_obs) == ("differ", "failure-class-only"),
            "detail": judge(gmatch_ref, diff_obs),
        })
        missing_ref = scratch / "missing-reference"
        missing_ref.mkdir()
        missing_record = {
            "schema": "transfusion.compat.native-file-receipt/v1",
            "record_kind": "test-file", "case_id": "native/tests/s/m.xsh",
            "path": "tests/s/m.xsh", "root": "tests/s", "denominator": "native-test-body",
            "outcomes": [{"test_id": "tests/s/m.xsh::t_missing", "outcome": "failed",
                          "reason_kind": "test_failure"}],
        }
        (missing_ref / "tests__s.jsonl").write_text(
            json.dumps(missing_record, sort_keys=True) + "\n", encoding="utf-8")
        missing = load_reference(missing_ref)["by_id"]["tests/s/m.xsh::t_missing"]
        missing_obs = {"outcome": "failed", "reason_kind": "test_failure", "detail": ""}
        checks.append({
            "name": "judge/missing-reference-detail-fails-closed",
            "ok": missing["detail"] == "" and judge(missing, missing_obs) == ("differ", "failure-class-only"),
            "detail": judge(missing, missing_obs),
        })
        norm_ref = normalize_failure_detail(
            "AssertionError.Failed: assertion failed: open <run>/tmp/xsh-test-111-222-3337-t/probe: Operation not permitted\nleft: 1")
        norm_cand = normalize_failure_detail(
            "AssertionError.Failed: assertion failed: open <repo>/.work/frontier/frontier-run-abc/work/tmp/xsh-test-999-888-777-t/probe: Operation not permitted  left: 1")
        checks.append({
            "name": "normalize/paths-pids-whitespace",
            "ok": norm_ref == norm_cand
                  and norm_ref == "AssertionError.Failed: assertion failed: open <tmp>: Operation not permitted left: 1",
            "detail": norm_ref,
        })
        checks.append({
            "name": "normalize/retains-message-difference",
            "ok": normalize_failure_detail("assertion failed: x == 1")
                  != normalize_failure_detail("assertion failed: x == 2"),
            "detail": "",
        })
        strict_mapping = {
            "tests/s/c.xsh::t_gmatch": "failed",
            "tests/s/c.xsh::t_gdiff": "failed",
            "tests/s/c.xsh::t_hb": "failed",
        }
        strict_details = {
            "tests/s/c.xsh::t_gmatch": same_detail,
            "tests/s/c.xsh::t_gdiff": "AssertionError.Failed: assertion failed: unrelated lowering trap",
            "tests/s/c.xsh::t_hb": same_detail,
        }
        strict_candidate = scratch / "strict-candidate"
        _write_wrapper(strict_candidate, strict_mapping, strict_details)
        srun1 = scratch / "strict-run1"
        srun2 = scratch / "strict-run2"
        src1 = _self_run(strict_source, strict_ref, strict_candidate, srun1)
        src2 = _self_run(strict_source, strict_ref, strict_candidate, srun2)
        sr1 = json.loads((srun1 / "run.json").read_text())
        sr2 = json.loads((srun2 / "run.json").read_text())
        checks.append({
            "name": "run/strict-failure-judge",
            "ok": src1 == 0 and src2 == 0
                  and sr1.get("judge") == JUDGE_VERSION
                  and sr1["counts"]["matched"] == 1
                  and sr1["counts"]["differ"] == 2
                  and sr1["counts"]["matched_by_outcome"]["failed"] == 1
                  and sr1["first_cause"].get("failure-class-only") == 1
                  and sr1["first_cause"].get("host-blocked/failed") == 1
                  and sr1["matched_sha256"] == sr2["matched_sha256"],
            "detail": sr1["first_cause"],
        })
        strict_out = scratch / "strict-baseline"
        strict_ratchet_ok = _ratchet(
            scratch, [srun1 / "run.json", srun2 / "run.json"], strict_out, strict_ref) == 0
        strict_baseline = json.loads((strict_out / "baseline.json").read_text())
        classification = strict_baseline.get("classification_only", [])
        checks.append({
            "name": "ratchet/strict-protects-only-matching-detail",
            "ok": strict_ratchet_ok
                  and strict_baseline.get("judge") == JUDGE_VERSION
                  and strict_baseline.get("strict") is True
                  and [item["test_id"] for item in strict_baseline["protected"]]
                  == ["tests/s/c.xsh::t_gmatch"]
                  and sorted((item["test_id"], item["why"]) for item in classification)
                  == [("tests/s/c.xsh::t_gdiff", "failure-class-only"),
                      ("tests/s/c.xsh::t_hb", "host-blocked")],
            "detail": {"protected": len(strict_baseline["protected"]),
                       "classification_only": len(classification)},
        })
        checks.append({
            "name": "verify/strict-baseline-consistent",
            "ok": _verify(strict_ref, strict_out) == 0,
            "detail": "",
        })

        def _claim_all_matches(src_run, dst_run):
            dst_run.mkdir(parents=True)
            run_data = json.loads((src_run / "run.json").read_text())
            lines = (src_run / "frontier.tsv").read_text(encoding="utf-8").splitlines()
            columns = lines[0].split("\t")
            out_lines = [lines[0]]
            for line in lines[1:]:
                row = dict(zip(columns, line.split("\t")))
                if row["candidate_outcome"] == "failed":
                    row["verdict"] = "match"
                    row["first_cause"] = "match"
                out_lines.append("\t".join(row[column] for column in columns))
            data = ("\n".join(out_lines) + "\n").encode("utf-8")
            (dst_run / "frontier.tsv").write_bytes(data)
            run_data["rows"] = {"frontier_tsv": "frontier.tsv",
                                "sha256": sha256_bytes(data), "bytes": len(data)}
            matched = {}
            for line in out_lines[1:]:
                row = dict(zip(columns, line.split("\t")))
                if row["verdict"] == "match":
                    ref = strict_rows[row["test_id"]]
                    matched[row["test_id"]] = matched_entry(ref, row)
            run_data["matched_sha256"] = sha256_bytes(canonical_bytes(sorted(matched.items())))
            run_data["counts"] = {
                "reference": len(out_lines) - 1,
                "matched": len(matched),
                "unmatched": len(out_lines) - 1 - len(matched),
                "refused": 0,
                "differ": 0,
                "matched_by_outcome": {"cancelled": 0, "failed": len(matched),
                                       "not_executed": 0, "passed": 0,
                                       "skipped": 0, "timed_out": 0},
            }
            (dst_run / "run.json").write_text(
                json.dumps(run_data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        old1 = scratch / "old-judge-run1"
        old2 = scratch / "old-judge-run2"
        _claim_all_matches(srun1, old1)
        _claim_all_matches(srun2, old2)
        refused_out = scratch / "old-judge-baseline"
        refused_ratchet = _ratchet(scratch, [old1 / "run.json", old2 / "run.json"],
                                   refused_out, strict_ref)
        checks.append({
            "name": "ratchet/refuses-non-strict-matches",
            "ok": refused_ratchet == 1 and not (refused_out / "baseline.json").exists(),
            "detail": "exit %d" % refused_ratchet,
        })
        # strict-v2 controls: timeouts never match or protect.
        timeout_source = scratch / "timeout-source"
        (timeout_source / "tests" / "s").mkdir(parents=True)
        (timeout_source / "tests" / "s" / "t.xsh").write_text(
            "test t_pass {}\ntest t_timeout {}\n", encoding="utf-8")
        timeout_ref = scratch / "timeout-reference"
        timeout_ref.mkdir()
        t_record = {
            "schema": "transfusion.compat.native-file-receipt/v1",
            "record_kind": "test-file", "case_id": "native/tests/s/t.xsh",
            "path": "tests/s/t.xsh", "root": "tests/s", "denominator": "native-test-body",
            "outcomes": [
                {"test_id": "tests/s/t.xsh::t_pass", "outcome": "passed"},
                {"test_id": "tests/s/t.xsh::t_timeout", "outcome": "passed"},
                {"test_id": "tests/s/t.xsh::t_reftimeout", "outcome": "timed_out",
                 "reason_kind": "timeout"},
            ],
        }
        (timeout_ref / "tests__s.jsonl").write_text(
            json.dumps(t_record, sort_keys=True) + "\n", encoding="utf-8")
        trows = load_reference(timeout_ref)["by_id"]
        t_pass = trows["tests/s/t.xsh::t_pass"]
        t_ref_timeout = trows["tests/s/t.xsh::t_reftimeout"]
        checks.append({
            "name": "judge/candidate-timeout-never-matches",
            "ok": judge(t_pass, {"outcome": "timed_out", "reason_kind": "timeout", "detail": ""})
                  == ("differ", "timeout/candidate")
                  and judge(t_pass, {"outcome": "passed", "reason_kind": None, "detail": ""})
                  == ("match", "match"),
            "detail": judge(t_pass, {"outcome": "timed_out", "reason_kind": "timeout", "detail": ""}),
        })
        checks.append({
            "name": "judge/reference-timeout-never-matches",
            "ok": judge(t_ref_timeout, {"outcome": "timed_out", "reason_kind": "timeout", "detail": ""})
                  == ("differ", "timeout/reference")
                  and judge(t_ref_timeout, {"outcome": "passed", "reason_kind": None, "detail": ""})
                  == ("differ", "timeout/reference"),
            "detail": judge(t_ref_timeout, {"outcome": "passed", "reason_kind": None, "detail": ""}),
        })
        timeout_candidate = scratch / "timeout-candidate"
        timeout_mapping = {
            "tests/s/t.xsh::t_pass": "passed",
            "tests/s/t.xsh::t_timeout": "timed_out",
            "tests/s/t.xsh::t_reftimeout": "passed",
        }
        _write_wrapper(timeout_candidate, timeout_mapping)
        trun1 = scratch / "timeout-run1"
        trun2 = scratch / "timeout-run2"
        trc1 = _self_run(timeout_source, timeout_ref, timeout_candidate, trun1, jobs=2, timeout=4.0)
        trc2 = _self_run(timeout_source, timeout_ref, timeout_candidate, trun2, jobs=2, timeout=4.0)
        tr1 = json.loads((trun1 / "run.json").read_text())
        tr2 = json.loads((trun2 / "run.json").read_text())
        trows1 = read_rows(trun1 / "frontier.tsv")
        t_by_id = {row["test_id"]: row for row in trows1}
        checks.append({
            "name": "run/timeouts-never-matched",
            "ok": trc1 == 0 and trc2 == 0
                  and tr1["counts"]["matched"] == 1
                  and tr1["counts"]["matched_by_outcome"]["passed"] == 1
                  and tr1["counts"]["timeouts_excluded"] == 2
                  and t_by_id["tests/s/t.xsh::t_timeout"]["verdict"] == "differ"
                  and t_by_id["tests/s/t.xsh::t_timeout"]["first_cause"] == "timeout/candidate"
                  and t_by_id["tests/s/t.xsh::t_reftimeout"]["verdict"] == "differ"
                  and t_by_id["tests/s/t.xsh::t_reftimeout"]["first_cause"] == "timeout/reference"
                  and tr1["matched_sha256"] == tr2["matched_sha256"],
            "detail": tr1["counts"],
        })
        timeout_out = scratch / "timeout-baseline"
        timeout_ratchet = _ratchet(scratch, [trun1 / "run.json", trun2 / "run.json"],
                                   timeout_out, timeout_ref)
        timeout_baseline = json.loads((timeout_out / "baseline.json").read_text())
        checks.append({
            "name": "ratchet/timeouts-never-protected",
            "ok": timeout_ratchet == 0
                  and [item["test_id"] for item in timeout_baseline["protected"]]
                  == ["tests/s/t.xsh::t_pass"],
            "detail": [item["test_id"] for item in timeout_baseline["protected"]],
        })
        # Of three runs, one loses a match: only what matched in all of them is protected.
        odd_run = scratch / "odd-run"
        shutil.copytree(srun1, odd_run)
        odd_rows = (odd_run / "frontier.tsv").read_text(encoding="utf-8").splitlines(keepends=True)
        odd_at = next(at for at, line in enumerate(odd_rows) if "\tmatch\tmatch\t" in line)
        odd_id = odd_rows[odd_at].split("\t")[0]
        odd_rows[odd_at] = odd_rows[odd_at].replace("\tmatch\tmatch\t", "\tdiffer\tself-test\t")
        (odd_run / "frontier.tsv").write_text("".join(odd_rows), encoding="utf-8")
        odd = json.loads((odd_run / "run.json").read_text())
        odd["rows"]["sha256"] = sha256_file(odd_run / "frontier.tsv")
        odd_reference = load_reference(strict_ref)
        odd["matched_sha256"] = sha256_bytes(canonical_bytes(sorted(
            (row["test_id"], matched_entry(odd_reference["by_id"][row["test_id"]], row))
            for row in read_rows(odd_run / "frontier.tsv") if row["verdict"] == "match")))
        (odd_run / "run.json").write_text(json.dumps(odd))
        odd_runs = [srun1 / "run.json", srun2 / "run.json", odd_run / "run.json"]
        odd_out = scratch / "odd-baseline"
        refused = _ratchet(scratch, [odd_runs[0], odd_runs[2]], odd_out, strict_ref)
        kept = _ratchet(scratch, odd_runs, odd_out, strict_ref, in_every_run=True)
        odd_baseline = json.loads((odd_out / "baseline.json").read_text()) if kept == 0 else {}
        checks.append({
            "name": "ratchet/in-every-run-lists-the-rest-as-unsteady",
            "ok": refused == 1 and kept == 0
                  and odd_baseline["unsteady"] == [{"test_id": odd_id, "matched": 2, "runs": 3}]
                  and odd_id not in [item["test_id"] for item in odd_baseline["protected"]]
                  and cmd_verify(argparse.Namespace(out_dir=str(odd_out), reference_dir=str(strict_ref))) == 0,
            "detail": odd_baseline.get("unsteady"),
        })
        # A row whose candidate reason was not independently recorded (or was
        # copied from the reference) can never be judged a strict match.
        no_reason_row = {"test_id": "tests/s/c.xsh::t_gmatch", "reference_outcome": "failed",
                         "candidate_outcome": "failed", "verdict": "match",
                         "first_cause": "match", "detail": same_detail}
        checks.append({
            "name": "judge/row-missing-candidate-reason-fails-closed",
            "ok": judge_row(gmatch_ref, no_reason_row) == ("differ", "missing-candidate-reason")
                  and judge_row(gmatch_ref, no_reason_row, allow_legacy_passed=True)
                  == ("differ", "missing-candidate-reason"),
            "detail": judge_row(gmatch_ref, no_reason_row),
        })
        wrong_reason_row = dict(no_reason_row, candidate_reason_kind="trap-require_violation")
        right_reason_row = dict(no_reason_row, candidate_reason_kind="test_failure")
        checks.append({
            "name": "judge/row-uses-recorded-candidate-reason",
            "ok": judge_row(gmatch_ref, wrong_reason_row) == ("differ", "failure-class-only")
                  and judge_row(gmatch_ref, right_reason_row) == ("match", "match"),
            "detail": [judge_row(gmatch_ref, wrong_reason_row), judge_row(gmatch_ref, right_reason_row)],
        })
        no_reason_run = scratch / "no-reason-run"
        no_reason_run.mkdir(parents=True)
        nr_data = json.loads((srun1 / "run.json").read_text())
        nr_lines = (srun1 / "frontier.tsv").read_text(encoding="utf-8").splitlines()
        nr_cols = nr_lines[0].split("\t")
        nr_out = [nr_lines[0]]
        for line in nr_lines[1:]:
            row = dict(zip(nr_cols, line.split("\t")))
            row["candidate_reason_kind"] = ""
            row["verdict"] = "match"
            row["first_cause"] = "match"
            nr_out.append("\t".join(row[c] for c in nr_cols))
        nr_bytes = ("\n".join(nr_out) + "\n").encode("utf-8")
        (no_reason_run / "frontier.tsv").write_bytes(nr_bytes)
        nr_data["rows"] = {"frontier_tsv": "frontier.tsv", "sha256": sha256_bytes(nr_bytes),
                           "bytes": len(nr_bytes)}
        nr_data["matched_sha256"] = "0" * 64
        (no_reason_run / "run.json").write_text(json.dumps(nr_data, indent=2, sort_keys=True) + "\n",
                                                 encoding="utf-8")
        nr_ratchet = _ratchet(scratch, [no_reason_run / "run.json", no_reason_run / "run.json"],
                              scratch / "no-reason-baseline", strict_ref)
        checks.append({
            "name": "ratchet/refuses-reconstructed-reason-rows",
            "ok": nr_ratchet == 1 and not (scratch / "no-reason-baseline" / "baseline.json").exists(),
            "detail": "exit %d" % nr_ratchet,
        })
        passed = all(check["ok"] for check in checks)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    result = {"schema": SELFTEST_SCHEMA, "passed": passed,
              "controls": len(checks), "failed": [c["name"] for c in checks if not c["ok"]],
              "checks": checks}
    if args.out:
        out_path = Path(args.out).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if passed else 1


def _ratchet(scratch, run_paths, out_dir, reference_dir, in_every_run=False):
    ns = argparse.Namespace(run=[str(p) for p in run_paths], out_dir=str(out_dir),
                            reference_dir=str(reference_dir), in_every_run=in_every_run)
    return cmd_ratchet(ns)


def _verify(reference_dir, out_dir):
    ns = argparse.Namespace(reference_dir=str(reference_dir), out_dir=str(out_dir))
    return cmd_verify(ns)


def build_parser():
    parser = argparse.ArgumentParser(prog="frontier.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="run candidate xsht over frozen native test receipts")
    run.add_argument("--candidate", required=True, help="candidate xsht binary")
    run.add_argument("--candidate-xsh", help="candidate xsh binary wired on PATH (default: sibling xsh)")
    run.add_argument("--source", default=str(DEFAULT_SOURCE), help="frozen target source tree")
    run.add_argument("--reference-dir", default=str(DEFAULT_REFERENCE), help="frozen native reference receipts")
    run.add_argument("--root", action="append", default=[], help="limit to reference root (repeatable)")
    run.add_argument("--file", action="append", default=[], help="limit to reference file path (repeatable)")
    run.add_argument("--limit-files", type=int, help="limit deterministically to the first N files (not a baseline)")
    run.add_argument("--timeout", type=float, default=10.0, help="per-invocation watchdog seconds")
    run.add_argument("--memory-mb", type=int, help="kill a candidate invocation whose process session RSS exceeds this many MiB")
    run.add_argument("--jobs", type=int, default=8, help="parallel candidate invocations")
    run.add_argument("--out-dir", default=str(DEFAULT_RUNS / "run"), help="output directory for run.json and frontier.tsv")
    run.add_argument("--baseline", help="existing baseline.json to report protected regressions against")
    run.add_argument("--protected-baseline", help="run only the ids protected by this baseline.json (landing gate)")
    run.add_argument("--keep", action="store_true", help="keep disposable case directories")
    run.set_defaults(func=run_detail)

    ratchet = sub.add_parser("ratchet", help="confirm two agreeing complete runs and update the protected baseline")
    ratchet.add_argument("--run", action="append", required=True, help="run.json from a complete run (twice)")
    ratchet.add_argument("--in-every-run", action="store_true",
                         help="with three or more runs: protect only what matched in all of them and list the rest as unsteady")
    ratchet.add_argument("--reference-dir", default=str(DEFAULT_REFERENCE))
    ratchet.add_argument("--out-dir", default=str(DEFAULT_OUT))
    ratchet.set_defaults(func=cmd_ratchet)

    verify = sub.add_parser("verify", help="verify baseline, passing.txt, frontier.tsv and summary")
    verify.add_argument("--reference-dir", default=str(DEFAULT_REFERENCE))
    verify.add_argument("--out-dir", default=str(DEFAULT_OUT))
    verify.set_defaults(func=cmd_verify)

    selftest = sub.add_parser("self-test", help="run negative controls and write a self-test receipt")
    selftest.add_argument("--out", help="write self-test JSON here")
    selftest.set_defaults(func=cmd_self_test)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    if args.command in ("ratchet", "verify") and not hasattr(args, "out_dir"):
        args.out_dir = str(DEFAULT_OUT)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
