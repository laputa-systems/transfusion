#!/usr/bin/env python3
"""Transfusion oracle adapter for the macOS arm64 XSH parity lane (TRF-5 T03a).

Independently authored Transfusion adapter. It does not copy or fork the pinned
BPOZ harness (joshuarli/big-pile-of-zig@3e795e6a); it follows its contracts:
TSV selection rows, per-case staged trees, links.tsv, exact observation of
termination/stdout/stderr/fs effects, PATH tripwires for nested interpreters,
and the `xsht test` report normalization used only for test-report stdout.

Primary oracle: pinned Rust XSH built at 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8.
ZXSH is a differential comparator only and is never a majority vote.
Scope: macOS arm64 (aarch64-apple-darwin) only. Linux is unrun and unqualified.
"""

import argparse
import base64
import datetime
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parent.parent
PINS_PATH = REPO / "apps/bxsh/compat/pins.json"
SELECTION_PATH = REPO / "apps/bxsh/parity/selection.tsv"
LINKS_PATH = REPO / "apps/bxsh/parity/links.tsv"
CASES_ROOT = REPO / "apps/bxsh/parity/cases"
CONTROLS_ROOT = REPO / "apps/bxsh/parity/controls"
MUTANTS_ROOT = CONTROLS_ROOT / "mutants"
DEFAULT_SCRATCH = REPO / ".work/oracle/runs"
TOOLCHAIN_BIN = Path.home() / ".rustup/toolchains/nightly-2026-11-09-aarch64-apple-darwin/bin"
SCOPE = "macos-arm64"
# Pinned xsh-test-helper digest (receipts/oracle/build/reference-build.json,
# receipts/T03b/README.md). Built from the pinned XSH source with no rustc
# wrapper; the host's ambient Cargo rustc-wrapper (kache) changes it. Verify
# records a warning, never a failure, when the helper beside --reference-dir
# has a different digest.
PINNED_REFERENCE_HELPER_SHA256 = "cfac5478257d511edf3b2989cf3940d8f1f5bed121700acda6716e73bbd39722"
PINNED_REFERENCE_HELPER_SIZE = 517872

# BPOZ test_report normalization, used only for xsht-test stdout comparison.
TEST_HEADER = re.compile(rb"^running (\d+) tests?$")
TEST_RESULT = re.compile(
    rb"^(\S+ \.\.\. (?:ok|FAILED|TIMEOUT|skipped: .*?))(?: \d+(?:\.\d+)?(?:ns|\xc2\xb5s|us|ms|s))?$"
)


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def repo_rel(path):
    try:
        return Path(path).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def _sanitize_string(value, replacements):
    for prefix, placeholder in replacements:
        if value == prefix:
            return placeholder
        if value.startswith(prefix + os.sep):
            return placeholder + value[len(prefix):]
    return value


def _sanitize_value(value, replacements):
    if isinstance(value, dict):
        out = {key: _sanitize_value(item, replacements) for key, item in value.items()}
        runtime = out.get("runtime")
        if isinstance(runtime, dict) and isinstance(runtime.get("run_dir"), str):
            runtime["run_dir"] = "<run>"
        return out
    if isinstance(value, list):
        return [_sanitize_value(item, replacements) for item in value]
    if isinstance(value, str):
        return _sanitize_string(value, replacements)
    return value


def sanitize_receipt(obj, replacements):
    """Return a copy of `obj` with host-local absolute paths replaced by
    placeholders. A receipt's runtime.run_dir becomes exactly '<run>', the same
    placeholder observation.environment already uses for the per-case run
    directory; other staged paths use '<scratch>', the worktree '<WT>' and the
    home directory '<HOME>'. raw_sha256/stable_sha256 cover the observation (which
    already carries placeholders), so sanitization never changes digests."""
    if replacements is None:
        return obj
    return _sanitize_value(obj, replacements)


def write_receipt_json(path, obj, replacements):
    write_json(path, sanitize_receipt(obj, replacements))


def sanitize_replacements(args, scratch_root=None):
    """Placeholder replacements for --sanitize-receipts, or None when off."""
    if not getattr(args, "sanitize_receipts", False):
        return None
    replacements = [(str(REPO.resolve()), "<WT>"), (str(Path.home().resolve()), "<HOME>")]
    if scratch_root is not None:
        replacements.insert(0, (str(Path(scratch_root).resolve()), "<scratch>"))
    return replacements


def helper_digest_warning(reference_dir):
    """Non-fatal warning when the xsh-test-helper beside --reference-dir does
    not match the pinned digest (an ambient Cargo rustc-wrapper such as kache
    changes it; rebuild with RUSTC_WRAPPER='' -- see receipts/oracle/build/README.md)."""
    helper = Path(reference_dir) / "xsh-test-helper"
    if not helper.exists():
        return None
    digest = sha256_file(helper)
    if digest == PINNED_REFERENCE_HELPER_SHA256:
        return None
    return (
        "reference-helper-digest-mismatch: %s sha256=%s size=%d expected=%s size=%d; "
        "rebuild with RUSTC_WRAPPER='' on this host"
        % (repo_rel(helper), digest, helper.stat().st_size, PINNED_REFERENCE_HELPER_SHA256, PINNED_REFERENCE_HELPER_SIZE)
    )


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_pins():
    pins = load_json(PINS_PATH)
    assert pins["foundation"] == "88c37ad65c5261e6b0ca11ace62347496119a425", "foundation pin drift"
    assert pins["target"] == "6aa5a740ab1fb218bad6ec161c96edbfda9d99c8", "target pin drift"
    return pins


def load_selection(path=SELECTION_PATH):
    rows = []
    seen = set()
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.startswith("#"):
            continue
        cols = raw.split("\t")
        if len(cols) != 7:
            raise ValueError("%s:%d: expected 7 tab-separated columns" % (path, number))
        case_id, kind, entry, args_json, expected_exit, timeout_ms, witness = cols
        if case_id in seen:
            raise ValueError("%s:%d: duplicate case id %s" % (path, number, case_id))
        seen.add(case_id)
        if kind not in ("xsh-file", "xsht-test"):
            raise ValueError("%s:%d: unsupported kind %s" % (path, number, kind))
        args = json.loads(args_json)
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
            raise ValueError("%s:%d: args must be a JSON string array" % (path, number))
        rows.append(
            {
                "id": case_id,
                "kind": kind,
                "entry": entry,
                "args": args,
                "expected_exit": int(expected_exit),
                "timeout_ms": int(timeout_ms),
                "witness": witness,
            }
        )
    return rows


def load_links(path=LINKS_PATH):
    rows = []
    if not Path(path).exists():
        return rows
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.startswith("#"):
            continue
        cols = raw.split("\t")
        if len(cols) != 2:
            raise ValueError("%s:%d: expected path<TAB>target" % (path, number))
        link_path, target = cols
        if os.path.isabs(link_path) or ".." in Path(link_path).parts:
            raise ValueError("%s:%d: link path must be relative without '..'" % (path, number))
        rows.append((link_path, target))
    return rows


def bpoz_test_report(stdout):
    """Mirror of the pinned BPOZ `test_report`: drop the `running N tests`
    header and per-result wall time, and sort concurrent result lines within
    each run. A header count disagreement keeps stdout unchanged."""
    lines = stdout.split(b"\n")
    header = TEST_HEADER.match(lines[0]) if lines else None
    if header:
        lines = lines[1:]
    kept = []
    results = []
    count = 0
    for line in lines:
        m = TEST_RESULT.match(line)
        if m:
            results.append(m.group(1))
            count += 1
            continue
        kept.extend(sorted(results))
        results = []
        kept.append(line)
    kept.extend(sorted(results))
    if header and int(header.group(1)) != count:
        return stdout
    return b"\n".join(kept)


def host_attestation():
    def run(cmd):
        try:
            return subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True).strip()
        except Exception as exc:  # recorded truthfully instead of guessed
            return "unavailable: %s" % exc

    uname = os.uname()
    translated = run(["sysctl", "-n", "sysctl.proc_translated"])
    return {
        "os": "macOS",
        "product_version": run(["sw_vers", "-productVersion"]),
        "build_version": run(["sw_vers", "-buildVersion"]),
        "kernel": uname.sysname + " " + uname.release,
        "uname_all": " ".join(x for x in uname),
        "machine": uname.machine,
        "cpu": run(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "sysctl_proc_translated": translated,
        "native": (uname.machine == "arm64" and uname.sysname == "Darwin" and translated == "0"),
    }


def file_record(path):
    path = Path(path)
    st = path.lstat()
    rec = {"mode": "%04o" % stat.S_IMODE(st.st_mode), "size": st.st_size}
    if path.is_symlink():
        rec["type"] = "symlink"
        rec["target"] = os.readlink(path)
        rec.pop("size", None)
    elif path.is_dir():
        rec["type"] = "dir"
        rec.pop("size", None)
    else:
        rec["type"] = "file"
        rec["sha256"] = sha256_file(path)
    return rec


def snapshot_tree(root):
    root = Path(root)
    entries = []
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs.sort()
        files.sort()
        cur = Path(current)
        for name in dirs + files:
            path = cur / name
            rel = path.relative_to(root).as_posix()
            rec = file_record(path)
            rec["path"] = rel
            entries.append(rec)
    entries.sort(key=lambda item: item["path"])
    return {
        "entries": entries,
        "sha256": sha256_bytes(canonical_json(entries)),
    }


def diff_effects(before, after):
    def index(snap):
        return {item["path"]: item for item in snap["entries"]}

    old = index(before)
    new = index(after)
    effects = []
    for path in sorted(set(old) | set(new)):
        a = old.get(path)
        b = new.get(path)
        if a == b:
            continue
        if a is None:
            effects.append({"op": "created", "path": path, "after": b})
        elif b is None:
            effects.append({"op": "deleted", "path": path, "before": a})
        else:
            effects.append({"op": "modified", "path": path, "before": a, "after": b})
    return effects


def byte_record(data, include_data=True):
    rec = {"bytes": len(data), "sha256": sha256_bytes(data)}
    if include_data:
        rec["base64"] = base64.b64encode(data).decode("ascii")
    return rec


def process_group_alive(pgid):
    """Whether any live process remains in `pgid`. On macOS killpg(pgid, 0)
    can report EPERM for a group whose leader has already been reaped; consult
    ps in that case so cleanup verification does not crash or lie."""
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        try:
            listing = subprocess.check_output(["/bin/ps", "-A", "-o", "pid=,pgid=,stat="],
                                              text=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            return False
        for line in listing.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[1] == str(pgid) and not parts[2].startswith("Z"):
                return True
        return False
    return True


def write_sentinel(path, name):
    # The log lives next to the sentinel directory as sentinel.log; resolve it
    # with shell expansion (no external dirname: PATH holds only sentinel and
    # wires) so the sentinel text and its sha256 are fixed across runs.
    content = (
        "#!/bin/sh\n"
        'log="${0%/*}/../sentinel.log"\n'
        'printf \'%s\\n\' "' + name + ' $*" >> "$log"\n'
        "printf 'tripwire " + name + " was invoked\\n' >&2\n"
        "exit 97\n"
    )
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


def render_template(template_path, reference_path, destination):
    text = Path(template_path).read_text(encoding="utf-8")
    substituted = "@REFERENCE@" in text
    if substituted:
        quoted = str(reference_path).replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`")
        text = text.replace("@REFERENCE@", quoted)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    destination.chmod(0o755)
    return {
        "template": str(Path(template_path).relative_to(REPO)) if str(template_path).startswith(str(REPO)) else str(template_path),
        "template_sha256": sha256_file(template_path),
        "rendered_sha256": sha256_file(destination),
        "substituted": substituted,
    }


def stage_case(case, cases_root, links, program_dir):
    source = Path(cases_root) / case["entry"]
    if source.is_dir():
        shutil.copytree(source, program_dir, symlinks=True, copy_function=shutil.copy2)
    elif source.is_file():
        program_dir.mkdir(parents=True)
        shutil.copy2(source, program_dir / source.name)
    else:
        raise FileNotFoundError("case entry %s not found under %s" % (case["entry"], cases_root))
    for link_path, target in links:
        link = program_dir / link_path
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.exists() or link.is_symlink():
            link.unlink()
        os.symlink(target, link)


def observe(case, role, binary_dir, cases_root, links, scratch_root, keep=False):
    binary_dir = Path(binary_dir).resolve()
    tool = "xsht" if case["kind"] == "xsht-test" else "xsh"
    binary = binary_dir / tool
    timeout_ms = int(case["timeout_ms"])
    if not binary.exists():
        raise FileNotFoundError("tool %s missing in binary dir %s" % (tool, binary_dir))
    # Absolute at this single entry point: mkdtemp() echoes the directory it
    # was given, so a relative scratch root would produce a relative run_dir,
    # a relative TMPDIR/HOME and (because the child cwd is the staged program)
    # scratch files written inside the observed program tree.
    scratch_root = Path(scratch_root).resolve()
    scratch_root.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="%s-%s-" % (case["id"], role), dir=str(scratch_root))).resolve()
    runtime = {
        "run_dir": str(run_dir),
        "started_utc": now_utc(),
        "host": {"os": "macOS", "product_version": platform.mac_ver()[0], "machine": os.uname().machine},
    }
    try:
        program = run_dir / "program"
        stage_case(case, cases_root, links, program)
        before = snapshot_tree(program)

        sentinel_dir = run_dir / "sentinel"
        wires_dir = run_dir / "wires"
        home_dir = run_dir / "home"
        tmp_dir = run_dir / "tmp"
        for directory in (sentinel_dir, wires_dir, home_dir, tmp_dir):
            directory.mkdir(parents=True, mode=0o755)
            directory.chmod(0o755)
        sentinel_log = run_dir / "sentinel.log"
        sentinel_log.write_text("", encoding="utf-8")
        write_sentinel(sentinel_dir / "xsh", "xsh")
        write_sentinel(sentinel_dir / "xsht", "xsht")
        for name in ("xsh", "xsht"):
            wire = wires_dir / name
            if wire.exists() or wire.is_symlink():
                wire.unlink()
            os.symlink(str(binary_dir / name), wire)

        resolved = {}
        for name in ("xsh", "xsht"):
            target = binary_dir / name
            resolved[name] = {
                "wired_target": "<wires>/" + name,
                "target_sha256": sha256_file(target) if target.exists() else None,
                "target_size": target.stat().st_size if target.exists() else None,
                "first_on_path": "<sentinel>/" + name,
                "first_kind": "sentinel",
            }

        env = {
            "PATH": str(sentinel_dir) + ":" + str(wires_dir),
            "HOME": str(home_dir),
            "TMPDIR": str(tmp_dir),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "XSH_PREPARED_CACHE": "off",
        }
        argv = [str(binary)] + list(case["args"])
        child_env = dict(env)
        stdin = subprocess.DEVNULL
        start = time.monotonic()
        timed_out = False
        setup_error = None
        proc = None
        stdout = b""
        stderr = b""
        returncode = None
        try:
            proc = subprocess.Popen(
                argv,
                cwd=str(program),
                env=child_env,
                stdin=stdin,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
                restore_signals=True,
            )
            runtime["pid"] = proc.pid
            runtime["pgid"] = os.getpgid(proc.pid)
            try:
                stdout, stderr = proc.communicate(timeout=timeout_ms / 1000.0)
                returncode = proc.returncode
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                try:
                    stdout, stderr = proc.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    stdout, stderr = b"", b""
                    proc.kill()
                returncode = proc.returncode
        except OSError as exc:
            setup_error = "%s: %s" % (type(exc).__name__, exc)
        duration_ms = int((time.monotonic() - start) * 1000)

        cleanup_ok = True
        if proc is not None:
            pgid = runtime.get("pgid")
            if pgid:
                if process_group_alive(pgid):
                    cleanup_ok = False
                    try:
                        os.killpg(pgid, signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):
                        pass
                    deadline = time.monotonic() + 2.0
                    while time.monotonic() < deadline:
                        if not process_group_alive(pgid):
                            cleanup_ok = True
                            break
                        time.sleep(0.02)
        runtime["duration_ms"] = duration_ms
        runtime["cleanup_ok"] = cleanup_ok

        if timed_out:
            termination = {"kind": "timeout", "timeout_ms": timeout_ms}
        elif setup_error is not None:
            termination = {"kind": "setup-error", "detail": setup_error}
        elif returncode is not None and returncode < 0:
            signum = -returncode
            try:
                signame = signal.Signals(signum).name
            except ValueError:
                signame = "SIG%d" % signum
            termination = {"kind": "signal", "signal": signum, "name": signame}
        elif returncode is not None:
            termination = {"kind": "exit", "code": returncode}
        else:
            termination = {"kind": "setup-error", "detail": "no return status recorded"}

        sentinel_lines = [line for line in sentinel_log.read_text(encoding="utf-8").splitlines() if line]
        after = snapshot_tree(program)
        effects = diff_effects(before, after)

        observation = {
            "schema": "transfusion.oracle.observation/v1",
            "case": case["id"],
            "role": role,
            "kind": case["kind"],
            "tool": tool,
            "argv": [tool] + list(case["args"]),
            "timeout_ms": timeout_ms,
            "expected_exit": case["expected_exit"],
            "binary": {
                "tool": tool,
                "sha256": sha256_file(binary),
                "size": binary.stat().st_size,
            },
            "path_selection": {
                "PATH": "<sentinel>:<wires>",
                "entries": resolved,
                "sentinel": {
                    "xsh_sha256": sha256_file(sentinel_dir / "xsh"),
                    "xsht_sha256": sha256_file(sentinel_dir / "xsht"),
                    "behavior": "append invocation to sentinel.log, exit 97",
                },
            },
            "environment": {
                "PATH": "<sentinel>:<wires>",
                "HOME": "<run>/home",
                "TMPDIR": "<run>/tmp",
                "LANG": "C.UTF-8",
                "LC_ALL": "C.UTF-8",
                "XSH_PREPARED_CACHE": "off",
            },
            "termination": termination,
            "stdout": byte_record(stdout),
            "stderr": byte_record(stderr),
            "fs": after,
            "effects": effects,
            "sentinel": {
                "invocations": sentinel_lines,
                "sha256": sha256_bytes(("\n".join(sentinel_lines) + ("\n" if sentinel_lines else "")).encode("utf-8")),
            },
        }
        if case["kind"] == "xsht-test":
            normalized = bpoz_test_report(stdout)
            rec = byte_record(normalized)
            rec["normalizer"] = "bpoz-test-report-v1"
            observation["stdout_normalized"] = rec

        envelope = {
            "schema": "transfusion.oracle.receipt/v1",
            "case": case["id"],
            "role": role,
            "kind": case["kind"],
            "observation": observation,
            "raw_sha256": sha256_bytes(canonical_json(observation)),
            "runtime": runtime,
        }
        return envelope
    finally:
        if not keep:
            shutil.rmtree(run_dir, ignore_errors=True)


def reference_invalid_labels(observation):
    labels = []
    term = observation["termination"]
    stderr = base64.b64decode(observation["stderr"]["base64"])
    if term["kind"] == "timeout":
        labels.append("reference-timeout")
    elif term["kind"] == "signal":
        labels.append("reference-crashed")
    elif term["kind"] == "setup-error":
        labels.append("reference-setup-error")
    elif term["kind"] == "exit":
        if term["code"] == 101 and b"panicked at" in stderr:
            labels.append("reference-crashed")
        elif term["code"] != observation["expected_exit"]:
            if b"integer-overflow" in stderr or b"integer overflow" in stderr:
                labels.append("reference-overflow")
            else:
                labels.append("reference-runtime-error")
    if observation["sentinel"]["invocations"]:
        labels.append("nested-interpreter")
    return labels


def candidate_invalid_labels(observation):
    labels = []
    term = observation["termination"]
    if term["kind"] == "timeout":
        labels.append("candidate-timeout")
    elif term["kind"] == "signal":
        labels.append("candidate-crashed")
    elif term["kind"] == "setup-error":
        labels.append("candidate-setup-error")
    if observation["sentinel"]["invocations"]:
        labels.append("nested-interpreter")
    return labels


def stdout_key(observation):
    if "stdout_normalized" in observation:
        return observation["stdout_normalized"]["sha256"]
    return observation["stdout"]["sha256"]


def stderr_key(observation):
    return observation["stderr"]["sha256"]


def stable_sha256(observation):
    """Comparison key for an observation: like raw_sha256 but xsht-test stdout
    uses the time-normalized report, so reference drift is not triggered by the
    measured wall time of the test runner."""
    core = {
        "binary": observation["binary"],
        "path_selection": observation["path_selection"],
        "termination": observation["termination"],
        "stdout": stdout_key(observation),
        "stderr": stderr_key(observation),
        "fs": observation["fs"],
        "effects": observation["effects"],
        "sentinel": observation["sentinel"],
    }
    return sha256_bytes(canonical_json(core))

def judge(reference, candidate):
    case_id = reference["case"]
    ref_labels = reference_invalid_labels(reference["observation"])
    cand_labels = candidate_invalid_labels(candidate["observation"])
    mismatches = []
    if reference["observation"]["termination"] != candidate["observation"]["termination"]:
        mismatches.append("termination-mismatch")
    if stdout_key(reference["observation"]) != stdout_key(candidate["observation"]):
        mismatches.append("stdout-mismatch")
    if stderr_key(reference["observation"]) != stderr_key(candidate["observation"]):
        mismatches.append("stderr-mismatch")
    if reference["observation"]["fs"]["sha256"] != candidate["observation"]["fs"]["sha256"]:
        mismatches.append("fs-mismatch")
    if reference["observation"]["effects"] != candidate["observation"]["effects"]:
        if "fs-mismatch" not in mismatches:
            mismatches.append("fs-mismatch")
    comparison = {
        "termination": reference["observation"]["termination"] == candidate["observation"]["termination"],
        "stdout": stdout_key(reference["observation"]) == stdout_key(candidate["observation"]),
        "stderr": stderr_key(reference["observation"]) == stderr_key(candidate["observation"]),
        "fs": reference["observation"]["fs"]["sha256"] == candidate["observation"]["fs"]["sha256"],
        "effects": reference["observation"]["effects"] == candidate["observation"]["effects"],
        "sentinel": reference["observation"]["sentinel"] == candidate["observation"]["sentinel"],
    }
    labels = []
    if ref_labels:
        verdict = "invalid-reference"
        labels = ref_labels + [label for label in cand_labels if label not in ref_labels] + mismatches
    elif cand_labels or mismatches:
        verdict = "mismatch"
        labels = cand_labels + mismatches
    else:
        verdict = "match"
    passed = verdict == "match" and all(comparison.values())
    return {
        "case": case_id,
        "pass": passed,
        "verdict": verdict,
        "labels": labels,
        "comparison": comparison,
        "reference_raw_sha256": reference["raw_sha256"],
        "candidate_raw_sha256": candidate["raw_sha256"],
        "reference_valid": not ref_labels,
        "candidate_valid": not cand_labels,
    }


def path_selection_receipt(role, binary_dir):
    binary_dir = Path(binary_dir).resolve()
    entries = {}
    for name in ("xsh", "xsht"):
        target = binary_dir / name
        if target.exists():
            rec = {
                "wired_path": str(target),
                "exists": True,
                "sha256": sha256_file(target),
                "size": target.stat().st_size,
                "first_on_path": "<sentinel>/" + name,
                "first_kind": "sentinel",
            }
        else:
            rec = {"wired_path": str(target), "exists": False, "sha256": None, "size": None,
                   "first_on_path": "<sentinel>/" + name, "first_kind": "sentinel"}
        entries[name] = rec
    return {
        "schema": "transfusion.oracle.path-selection/v1",
        "role": role,
        "path_layout": ["<sentinel>", "<wires>"],
        "entries": entries,
        "sentinel": {
            "behavior": "trampoline scripts named xsh and xsht append the invocation to sentinel.log and exit 97; any invocation fails the case",
            "failure_label": "nested-interpreter",
        },
        "runtime": {"binary_dir": repo_rel(binary_dir), "recorded_utc": now_utc(), "host": host_attestation()},
    }


def cmd_pins(args):
    pins = load_pins()
    print(json.dumps({"pins": pins, "pins_sha256": sha256_file(PINS_PATH), "scope": SCOPE}, indent=2, sort_keys=True))
    return 0


def cmd_build_receipt(args):
    pins = load_pins()
    reference_root = Path(args.reference_root).resolve()
    source = reference_root / "src"
    ref_bin_dir = Path(args.reference_bin).resolve()

    commit_file = reference_root / "commit.txt"
    tree_file = reference_root / "tree.txt"
    file_count_file = reference_root / "file-count.txt"
    size_file = reference_root / "size.txt"
    lock_hash_file = reference_root / "lock-hashes.txt"

    def read_optional(path):
        return path.read_text(encoding="utf-8").strip() if path.exists() else None

    cargo_lock = source / "Cargo.lock"
    toolchain_toml = source / "rust-toolchain.toml"
    toolchain_text = toolchain_toml.read_text(encoding="utf-8")
    channel_match = re.search(r'channel\s*=\s*"([^"]+)"', toolchain_text)
    channel = channel_match.group(1) if channel_match else None

    rustc = ""
    cargo = ""
    sysroot = ""
    if TOOLCHAIN_BIN / "rustc" and (TOOLCHAIN_BIN / "rustc").exists():
        rustc = subprocess.check_output([str(TOOLCHAIN_BIN / "rustc"), "--version", "--verbose"], text=True).strip()
        cargo = subprocess.check_output([str(TOOLCHAIN_BIN / "cargo"), "--version"], text=True).strip()
        sysroot = subprocess.check_output([str(TOOLCHAIN_BIN / "rustc"), "--print", "sysroot"], text=True).strip()

    binaries = {}
    for name in ("xsh", "xsht"):
        path = ref_bin_dir / name
        header = path.read_bytes()[:32]
        magic_le = int.from_bytes(header[:4], "little")
        cputype = int.from_bytes(header[4:8], "little")
        binaries[name] = {
            "path": str(path.relative_to(REPO)) if str(path).startswith(str(REPO) + os.sep) else str(path),
            "size": path.stat().st_size,
            "sha256": sha256_file(path),
            "macho": {
                "magic_hex": "0x%08x" % magic_le,
                "is_macho_64_le": magic_le == 0xFEEDFACF,
                "cputype_hex": "0x%08x" % cputype,
                "cpu": "arm64" if cputype == 0x0100000C else "unknown",
            },
        }

    build_log_path = Path(args.build_log).resolve()
    build_log_text = build_log_path.read_text(encoding="utf-8", errors="replace")
    log_lines = build_log_text.splitlines()
    acquisition_re = re.compile(r"downloading|downloaded|updating|fetching|fetch |blocking waiting", re.IGNORECASE)
    acquisition_lines = [line for line in log_lines if acquisition_re.search(line)]
    compiling_lines = sum(1 for line in log_lines if "Compiling " in line)
    header_fields = {}
    for line in log_lines[:8]:
        if "=" in line:
            key, _, value = line.partition("=")
            if re.match(r"^[a-z_]+$", key):
                header_fields[key] = value
    if "cargo=" in header_fields.get("rustc", ""):
        rustc_value, _, cargo_value = header_fields["rustc"].partition(" cargo=")
        header_fields["rustc"] = rustc_value
        header_fields["cargo"] = cargo_value
    finished = next((line.strip() for line in log_lines if line.strip().startswith("Finished")), None)
    exit_line = next((line.strip() for line in reversed(log_lines) if line.startswith("exit=")), None)

    offline = None
    if args.offline_log:
        offline_path = Path(args.offline_log).resolve()
        offline_text = offline_path.read_text(encoding="utf-8", errors="replace")
        offline_lines = offline_text.splitlines()
        offline_header = {}
        for line in offline_lines[:8]:
            if "=" in line:
                key, _, value = line.partition("=")
                if re.match(r"^[a-z_]+$", key):
                    offline_header[key] = value
        if "cargo=" in offline_header.get("rustc", ""):
            rustc_value, _, cargo_value = offline_header["rustc"].partition(" cargo=")
            offline_header["rustc"] = rustc_value
            offline_header["cargo"] = cargo_value
        offline_finished = next((line.strip() for line in offline_lines if line.strip().startswith("Finished")), None)
        offline_exit = next((line.strip() for line in reversed(offline_lines) if line.startswith("exit=")), None)
        offline = {
            "path": repo_rel(offline_path),
            "sha256": sha256_file(offline_path),
            "command": offline_header.get("command"),
            "started": offline_header.get("started"),
            "exit": offline_exit,
            "finished": offline_finished,
            "offline_flag": "--offline" in offline_text,
            "exit_zero": offline_exit == "exit=0",
            "note": "cargo --offline up-to-date check against the existing target directory; not a clean compile",
        }

    clean_offline = None
    if args.offline_clean_log:
        clean_path = Path(args.offline_clean_log).resolve()
        clean_text = clean_path.read_text(encoding="utf-8", errors="replace")
        clean_lines = clean_text.splitlines()
        clean_header = {}
        for line in clean_lines[:10]:
            if "=" in line:
                key, _, value = line.partition("=")
                if re.match(r"^[a-z_]+$", key):
                    clean_header[key] = value
        if "cargo=" in clean_header.get("rustc", ""):
            rustc_value, _, cargo_value = clean_header["rustc"].partition(" cargo=")
            clean_header["rustc"] = rustc_value
            clean_header["cargo"] = cargo_value
        clean_finished = next((line.strip() for line in clean_lines if line.strip().startswith("Finished")), None)
        clean_exit = next((line.strip() for line in reversed(clean_lines) if line.startswith("exit=")), None)
        clean_binaries = {}
        if args.offline_clean_bin_dir:
            clean_dir = Path(args.offline_clean_bin_dir).resolve()
            for name in ("xsh", "xsht"):
                path = clean_dir / name
                if path.exists():
                    digest = sha256_file(path)
                    clean_binaries[name] = {
                        "path": repo_rel(path),
                        "size": path.stat().st_size,
                        "sha256": digest,
                        "matches_primary": digest == binaries[name]["sha256"],
                    }
                else:
                    clean_binaries[name] = {"path": repo_rel(path), "exists": False}
        clean_offline = {
            "path": repo_rel(clean_path),
            "sha256": sha256_file(clean_path),
            "command": clean_header.get("command"),
            "started": clean_header.get("started"),
            "exit": clean_exit,
            "finished": clean_finished,
            "offline_flag": "--offline" in clean_text,
            "exit_zero": clean_exit == "exit=0",
            "compiling_lines": sum(1 for line in clean_lines if "Compiling " in line),
            "acquisition_lines": sum(1 for line in clean_lines if acquisition_re.search(line)),
            "binaries": clean_binaries,
            "note": "fresh target directory built with --locked --offline; proves the pinned tree resolves and compiles with no network",
        }

    receipt = {
        "schema": "transfusion.oracle.reference-build/v1",
        "scope": SCOPE,
        "pins": pins,
        "source": {
            "commit": read_optional(commit_file) or args.source_commit,
            "tree": read_optional(tree_file),
            "extraction_provenance": "git -C <xsh> archive <target> extracted under ignored .work; commit/tree recorded",
            "cargo_lock_sha256": sha256_file(cargo_lock),
            "lock_hashes_file": lock_hash_file.read_text(encoding="utf-8").strip().splitlines() if lock_hash_file.exists() else None,
            "rust_toolchain_sha256": sha256_file(toolchain_toml),
            "rust_toolchain_toml": toolchain_text,
            "file_count_recorded": read_optional(file_count_file),
            "size_recorded": read_optional(size_file),
        },
        "toolchain": {
            "pin_file": "rust-toolchain.toml",
            "channel": channel,
            "installed_toolchain": TOOLCHAIN_BIN.parent.name,
            "rustc_version_verbose": rustc,
            "cargo_version": cargo,
            "sysroot": sysroot,
            "llvm_version": next((line.strip() for line in rustc.splitlines() if line.startswith("LLVM version")), None),
        },
        "command": header_fields.get("command") or args.command,
        "build": {
            "target": "aarch64-apple-darwin",
            "profile": "verification",
            "flags": ["--locked", "--profile", "verification", "--target", "aarch64-apple-darwin", "-p", "xsh", "-p", "xsht", "--bin", "xsh", "--bin", "xsht"],
            "invoked_rustc": header_fields.get("rustc"),
            "invoked_cargo": header_fields.get("cargo"),
            "pwd": header_fields.get("pwd"),
        },
        "binaries": binaries,
        "build_log": {
            "path": repo_rel(build_log_path),
            "sha256": sha256_file(build_log_path),
            "started": header_fields.get("started"),
            "finished": finished,
            "exit": exit_line,
            "compiling_lines": compiling_lines,
            "acquisition_lines": len(acquisition_lines),
            "acquisition_examples": acquisition_lines[:5],
        },
        "acquisition": {
            "crates_downloaded": "unknown" if acquisition_lines else 0,
            "network_used": True if acquisition_lines else False,
            "basis": "0 Downloading/Downloaded/Updating/Fetching lines in the pinned build log" if not acquisition_lines else "build log contains acquisition lines",
            "offline_rebuild": offline,
            "clean_offline_rebuild": clean_offline,
        },
        "host": host_attestation(),
        "attestation": {
            "kind": "native",
            "arch": os.uname().machine,
            "macho_cpu": {"xsh": binaries["xsh"]["macho"]["cpu"], "xsht": binaries["xsht"]["macho"]["cpu"]},
            "proc_translated": host_attestation()["sysctl_proc_translated"],
            "scope_statement": "macOS arm64 (aarch64-apple-darwin) native only; Linux targets unrun and unqualified in this pass",
        },
    }
    write_json(args.out, receipt)
    print(json.dumps({"out": str(args.out), "xsh_sha256": binaries["xsh"]["sha256"], "xsht_sha256": binaries["xsht"]["sha256"]}, sort_keys=True))
    return 0


def cmd_verify_source(args):
    pins = load_pins()
    commit = pins["target"]
    xsh_repo = Path(args.xsh_repo).resolve()
    extracted = Path(args.extracted).resolve()
    scratch = Path(args.scratch).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    archive_dir = Path(tempfile.mkdtemp(prefix="xsh-archive-", dir=str(scratch)))
    try:
        tree_hash = subprocess.check_output(["git", "-C", str(xsh_repo), "rev-parse", commit + "^{tree}"], text=True).strip()
        commit_type = subprocess.check_output(["git", "-C", str(xsh_repo), "cat-file", "-t", commit], text=True).strip()
        status = subprocess.check_output(["git", "-C", str(xsh_repo), "status", "--porcelain", "--untracked-files=no"], text=True)
        tar_path = archive_dir / "source.tar"
        with open(tar_path, "wb") as handle:
            subprocess.check_call(["git", "-C", str(xsh_repo), "archive", "--format=tar", commit], stdout=handle)
        archive_sha256 = sha256_file(tar_path)
        subprocess.check_call(["tar", "-x", "-f", str(tar_path), "-C", str(archive_dir)])
        tar_path.unlink()

        def tree_index(root):
            index = {}
            for current, dirs, files in os.walk(root, followlinks=False):
                dirs.sort()
                files.sort()
                cur = Path(current)
                # Cargo build output is created inside the extracted tree after
                # extraction; it is not part of the pinned commit.
                if cur == Path(root):
                    dirs[:] = [name for name in dirs if name != "target"]
                for name in files:
                    path = cur / name
                    if path.is_symlink():
                        index[path.relative_to(root).as_posix()] = ("symlink", os.readlink(path))
                    else:
                        rel = path.relative_to(root).as_posix()
                        index[rel] = ("file", sha256_file(path), stat.S_IMODE(path.lstat().st_mode))
            return index

        expected = tree_index(archive_dir)
        actual = tree_index(extracted)
        differences = []
        for path in sorted(set(expected) | set(actual)):
            if expected.get(path) != actual.get(path):
                differences.append({"path": path, "archive": expected.get(path), "extracted": actual.get(path)})
        record = {
            "schema": "transfusion.oracle.source-check/v1",
            "scope": SCOPE,
            "repository": str(xsh_repo),
            "commit": commit,
            "commit_type": commit_type,
            "tree": tree_hash,
            "repository_clean_tracked": len([line for line in status.splitlines() if line]) == 0,
            "repository_status_tracked": [line for line in status.splitlines() if line],
            "git_archive_tar_sha256": archive_sha256,
            "archive_file_count": len(expected),
            "extracted_file_count": len(actual),
            "excluded_from_comparison": ["target/ (cargo build output created after extraction)"],
            "matches": len(differences) == 0,
            "differences": differences[:20],
            "recorded_utc": now_utc(),
        }
        write_receipt_json(args.out, record, sanitize_replacements(args, scratch))
        print(json.dumps({"out": str(args.out), "matches": record["matches"], "files": len(actual), "archive_sha256": archive_sha256}))
        return 0 if record["matches"] else 1
    finally:
        shutil.rmtree(archive_dir, ignore_errors=True)


def cmd_donor_state(args):
    repo = Path(args.donor_repo).resolve()
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"], text=True).strip()
    status = subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all"], text=True)
    status_lines = [line for line in status.splitlines() if line]
    scripts = {}
    for rel in (
        "scripts/zxsh-parity.py",
        "scripts/zxsh-inventory.py",
        "scripts/zxsh-fleet.py",
        "scripts/zxsh_native.py",
        "apps/zxsh/compat/pins.json",
        "LICENSING.md",
    ):
        path = repo / rel
        scripts[rel] = {"exists": path.exists(), "sha256": sha256_file(path) if path.exists() else None}
    pins = load_pins()
    record = {
        "schema": "transfusion.oracle.donor-state/v1",
        "donor": pins["donor"],
        "checkout": {
            "path": str(repo),
            "head": head,
            "tree": tree,
            "clean": len(status_lines) == 0,
            "status_lines": status_lines,
            "pin_match": head == pins["donor"]["commit"] and tree == pins["donor"]["tree"],
        },
        "harness_scripts": scripts,
        "policy": "External read-only dependency; no BPOZ source or harness file is copied into Transfusion. The adapter in scripts/oracle.py is independently authored against the recorded contracts.",
        "recorded_utc": now_utc(),
    }
    write_json(args.out, record)
    print(json.dumps({"out": str(args.out), "clean": record["checkout"]["clean"], "pin_match": record["checkout"]["pin_match"]}))
    return 0


def cmd_record_reference(args):
    pins = load_pins()
    selection = load_selection(Path(args.selection))
    links = load_links(Path(args.links))
    reference_dir = Path(args.reference_dir).resolve()
    scratch = Path(args.scratch).resolve()
    replacements = sanitize_replacements(args, scratch)
    reference_cases = {}
    for case in selection:
        envelope = observe(case, "reference", reference_dir, Path(args.cases_root), links, scratch)
        out_path = Path(args.receipt_dir) / "cases" / "reference" / (case["id"] + ".json")
        write_receipt_json(out_path, envelope, replacements)
        reference_cases[case["id"]] = {
            "kind": case["kind"],
            "entry": case["entry"],
            "args": case["args"],
            "expected_exit": case["expected_exit"],
            "timeout_ms": case["timeout_ms"],
            "witness": case["witness"],
            "raw_sha256": envelope["raw_sha256"],
            "stable_sha256": stable_sha256(envelope["observation"]),
            "observation": envelope["observation"],
            "receipt_path": str(out_path.relative_to(REPO)) if str(out_path).startswith(str(REPO) + os.sep) else str(out_path),
        }
        print("reference %s raw_sha256=%s" % (case["id"], envelope["raw_sha256"]), file=sys.stderr)
    record = {
        "schema": "transfusion.oracle.reference-set/v1",
        "scope": SCOPE,
        "pins": {"foundation": pins["foundation"], "target": pins["target"]},
        "primary_oracle": "pinned Rust XSH at target 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8 (native macOS arm64)",
        "zxsh_policy": "differential comparator only; never majority vote",
        "selection": {
            "path": repo_rel(args.selection),
            "sha256": sha256_file(args.selection),
        },
        "links": {
            "path": repo_rel(args.links),
            "sha256": sha256_file(args.links),
            "entries": links,
        },
        "reference_build": {
            "path": repo_rel(args.build_record),
            "sha256": sha256_file(args.build_record),
        },
        "cases": reference_cases,
        "note": "raw_sha256 covers the canonical JSON of observation only; xsht-test stdout contains measured test wall time, so reference drift is checked against stable_sha256 (same fields with stdout normalized for xsht-test)",
    }
    write_receipt_json(args.out, record, replacements)
    print(json.dumps({"out": str(args.out), "cases": len(reference_cases)}))
    return 0


def cmd_verify(args):
    pins = load_pins()
    selection_path = Path(args.selection)
    selection = load_selection(selection_path)
    links = load_links(Path(args.links))
    reference_dir = Path(args.reference_dir).resolve()
    candidate_dir = Path(args.candidate_dir).resolve()
    scratch = Path(args.scratch).resolve()
    replacements = sanitize_replacements(args, scratch)
    record = load_json(args.reference_record)
    build = load_json(args.build_record)

    problems = []
    warnings = []
    helper_warning = helper_digest_warning(reference_dir)
    if helper_warning:
        warnings.append(helper_warning)
    if record["selection"]["sha256"] != sha256_file(selection_path):
        problems.append("selection-drift")
    if record.get("links", {}).get("sha256") != sha256_file(args.links):
        problems.append("links-drift")
    if record.get("reference_build", {}).get("sha256") != sha256_file(args.build_record):
        problems.append("reference-build-drift")
    if record["pins"]["target"] != pins["target"]:
        problems.append("pins-drift")
    for name in ("xsh", "xsht"):
        expected = build["binaries"][name]["sha256"]
        actual_path = reference_dir / name
        if not actual_path.exists():
            problems.append("reference-missing:%s" % name)
        elif sha256_file(actual_path) != expected:
            problems.append("reference-digest-mismatch:%s" % name)

    summary_cases = []
    reference_receipts = []
    candidate_receipts = []
    all_pass = not problems
    for case in selection:
        recorded = record["cases"].get(case["id"])
        if recorded is None:
            summary_cases.append({"case": case["id"], "pass": False, "verdict": "missing-reference-record", "labels": ["missing-reference-record"]})
            all_pass = False
            continue
        ref_env = observe(case, "reference", reference_dir, Path(args.cases_root), links, scratch)
        cand_env = observe(case, "candidate", candidate_dir, Path(args.cases_root), links, scratch)
        reference_receipts.append(ref_env)
        candidate_receipts.append(cand_env)
        live_stable = stable_sha256(ref_env["observation"])
        expected_stable = recorded.get("stable_sha256")
        ref_drift = (live_stable != expected_stable) if expected_stable is not None else (ref_env["raw_sha256"] != recorded["raw_sha256"])
        if ref_drift:
            verdict = {
                "case": case["id"],
                "pass": False,
                "verdict": "invalid-reference",
                "labels": ["reference-drift"] + reference_invalid_labels(ref_env["observation"]),
                "reference_raw_sha256": ref_env["raw_sha256"],
                "candidate_raw_sha256": cand_env["raw_sha256"],
                "recorded_reference_raw_sha256": recorded["raw_sha256"],
                "reference_stable_sha256": live_stable,
                "recorded_reference_stable_sha256": expected_stable,
            }
        else:
            verdict = judge(ref_env, cand_env)
        summary_cases.append(verdict)
        if not verdict["pass"]:
            all_pass = False
        for role, env in (("reference", ref_env), ("candidate", cand_env)):
            out_path = Path(args.receipt_dir) / "cases" / role / (case["id"] + ".json")
            write_receipt_json(out_path, env, replacements)

    if args.path_receipts_dir:
        path_dir = Path(args.path_receipts_dir)
        write_receipt_json(path_dir / "path-selection-candidate.json", path_selection_receipt("candidate", candidate_dir), replacements)
        write_receipt_json(path_dir / "path-selection-reference.json", path_selection_receipt("reference", reference_dir), replacements)

    summary = {
        "schema": "transfusion.oracle.verify/v1",
        "scope": SCOPE,
        "pins": {"foundation": pins["foundation"], "target": pins["target"]},
        "reference_dir": repo_rel(reference_dir),
        "candidate_dir": repo_rel(candidate_dir),
        "selection_sha256": sha256_file(selection_path),
        "reference_build_sha256": sha256_file(args.build_record),
        "reference_record_sha256": sha256_file(args.reference_record),
        "problems": problems,
        "warnings": warnings,
        "cases": summary_cases,
        "pass": all_pass and all(item.get("pass") for item in summary_cases),
        "verdict_counts": {},
        "recorded_utc": now_utc(),
    }
    counts = {}
    for item in summary_cases:
        counts[item["verdict"]] = counts.get(item["verdict"], 0) + 1
    summary["verdict_counts"] = counts
    write_receipt_json(args.out, summary, replacements)
    print(json.dumps({"out": str(args.out), "pass": summary["pass"], "verdicts": counts, "problems": problems, "warnings": warnings}, sort_keys=True))
    return 0 if summary["pass"] else 1


def make_control_bin_dir(destination, reference_dir, xsh_template, xsht_template):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    rendered = {}
    rendered["xsh"] = render_template(xsh_template, Path(reference_dir).resolve() / "xsh", destination / "xsh")
    rendered["xsht"] = render_template(xsht_template, Path(reference_dir).resolve() / "xsht", destination / "xsht")
    return rendered


def cmd_self_test(args):
    pins = load_pins()
    reference_dir = Path(args.reference_dir).resolve()
    build = load_json(args.build_record)
    record = load_json(args.reference_record)
    selection = load_selection(Path(args.selection))
    selection_by_id = {case["id"]: case for case in selection}
    links = load_links(Path(args.links))
    out_dir = Path(args.out_dir)
    scratch = Path(args.scratch).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    replacements = sanitize_replacements(args, scratch)
    out_dir.mkdir(parents=True, exist_ok=True)
    cases_root = Path(args.cases_root)
    controls_root = Path(args.controls_root)

    summary = {
        "schema": "transfusion.oracle.self-test/v1",
        "scope": SCOPE,
        "pins": {"foundation": pins["foundation"], "target": pins["target"]},
        "positive": {},
        "negative_candidates": [],
        "negative_references": [],
        "nested_sentinel": [],
        "all_expected": True,
    }

    # 1. Positive: pinned reference matches itself and the recorded reference set.
    positive_out = out_dir / "positive-self-match.json"
    pos_rc = cmd_verify(
        argparse.Namespace(
            selection=str(args.selection),
            links=str(args.links),
            cases_root=str(cases_root),
            reference_dir=str(reference_dir),
            candidate_dir=str(reference_dir),
            reference_record=str(args.reference_record),
            build_record=str(args.build_record),
            receipt_dir=str(out_dir),
            path_receipts_dir=str(out_dir),
            scratch=str(scratch / "positive"),
            out=str(positive_out),
            sanitize_receipts=getattr(args, "sanitize_receipts", False),
        )
    )
    positive_summary = load_json(positive_out)
    summary["positive"] = {
        "out": str(positive_out.relative_to(REPO)) if str(positive_out).startswith(str(REPO) + os.sep) else str(positive_out),
        "pass": positive_summary["pass"],
        "verdict_counts": positive_summary["verdict_counts"],
        "exit_code": pos_rc,
    }
    if pos_rc != 0:
        summary["all_expected"] = False

    # 2. Negative candidate controls.
    candidate_entries = []
    wrong_value_dir = None
    mutant_controls = [
        ("wrong-value", "candidate-wrong-value.sh", "s1-arithmetic", "stdout-mismatch"),
        ("wrong-exit", "candidate-wrong-exit.sh", "s1-arithmetic", "termination-mismatch"),
        ("wrong-stdout", "candidate-wrong-stdout.sh", "s1-arithmetic", "stdout-mismatch"),
        ("wrong-diagnostic", "candidate-wrong-diagnostic.sh", "s1-diagnostic-reject", "stderr-mismatch"),
        ("wrong-stderr", "candidate-wrong-stderr.sh", "s1-arithmetic", "stderr-mismatch"),
        ("wrong-fs", "candidate-wrong-fs.sh", "s1-host-service", "fs-mismatch"),
    ]
    for name, template_name, case_id, expected_label in mutant_controls:
        case = selection_by_id[case_id]
        cand_dir = scratch / "bin" / ("candidate-" + name)
        if cand_dir.exists():
            shutil.rmtree(cand_dir)
        rendered = make_control_bin_dir(cand_dir, reference_dir, MUTANTS_ROOT / template_name, MUTANTS_ROOT / "delegate.sh")
        ref_env = observe(case, "reference", reference_dir, cases_root, links, scratch / "controls")
        cand_env = observe(case, "candidate", cand_dir, cases_root, links, scratch / "controls")
        verdict = judge(ref_env, cand_env)
        ok = (not verdict["pass"]) and verdict["verdict"] == "mismatch" and expected_label in verdict["labels"]
        entry = {
            "control": name,
            "case": case_id,
            "template": "apps/bxsh/parity/controls/mutants/" + template_name,
            "template_sha256": rendered["xsh"]["template_sha256"],
            "rendered_sha256": rendered["xsh"]["rendered_sha256"],
            "expected_label": expected_label,
            "verdict": verdict,
            "reference_raw_sha256": ref_env["raw_sha256"],
            "candidate_raw_sha256": cand_env["raw_sha256"],
            "reference_observation": ref_env["observation"],
            "candidate_observation": cand_env["observation"],
            "expected_red": True,
            "ok": ok,
        }
        summary["negative_candidates"].append({k: entry[k] for k in ("control", "case", "template", "expected_label", "ok")} | {"verdict": verdict["verdict"], "labels": verdict["labels"], "candidate_dir": repo_rel(cand_dir)})
        if not ok:
            summary["all_expected"] = False
        candidate_entries.append(entry)
        if name == "wrong-value":
            wrong_value_dir = cand_dir

    write_receipt_json(out_dir / "negative-candidates.json", {
        "schema": "transfusion.oracle.negative-candidates/v1",
        "scope": SCOPE,
        "pins": {"foundation": pins["foundation"], "target": pins["target"]},
        "reference_binaries": {name: build["binaries"][name]["sha256"] for name in ("xsh", "xsht")},
        "controls": candidate_entries,
    }, replacements)

    # 3. Invalid reference controls: timeout, crash/signal, overflow.
    invalid_reference_controls = [
        ("reference-timeout", "reference-timeout.sh", "s1-arithmetic", 300, "reference-timeout"),
        ("reference-crash", "reference-crash.sh", "s1-arithmetic", 5000, "reference-crashed"),
    ]
    invalid_entries = []
    for name, template_name, case_id, timeout_override, expected_label in invalid_reference_controls:
        base_case = dict(selection_by_id[case_id])
        case = dict(base_case, id="control-" + name, timeout_ms=timeout_override)
        ref_dir = scratch / "bin" / ("reference-" + name)
        if ref_dir.exists():
            shutil.rmtree(ref_dir)
        rendered = make_control_bin_dir(ref_dir, reference_dir, MUTANTS_ROOT / template_name, MUTANTS_ROOT / "delegate.sh")
        bad_ref = observe(case, "reference", ref_dir, cases_root, links, scratch / "controls")
        sane_ref = observe(dict(base_case, id="control-" + name), "reference", reference_dir, cases_root, links, scratch / "controls")
        verdict = judge(bad_ref, sane_ref)
        ok = (not verdict["pass"]) and verdict["verdict"] == "invalid-reference" and expected_label in verdict["labels"]
        invalid_entries.append({
            "control": name,
            "case": case_id,
            "case_id_recorded": case["id"],
            "template": "apps/bxsh/parity/controls/mutants/" + template_name,
            "template_sha256": rendered["xsh"]["template_sha256"],
            "rendered_sha256": rendered["xsh"]["rendered_sha256"],
            "timeout_ms": timeout_override,
            "expected_label": expected_label,
            "verdict": verdict,
            "reference_raw_sha256": bad_ref["raw_sha256"],
            "sane_raw_sha256": sane_ref["raw_sha256"],
            "reference_observation": bad_ref["observation"],
            "sane_candidate_observation": sane_ref["observation"],
            "ok": ok,
        })
        summary["negative_references"].append({"control": name, "expected_label": expected_label, "verdict": verdict["verdict"], "labels": verdict["labels"], "ok": ok})
        if not ok:
            summary["all_expected"] = False

    # Overflow: the real pinned reference runs a control script expected to exit 0
    # and instead exits 3 with integer-overflow; the gate must classify it invalid.
    overflow_case = {
        "id": "control-reference-overflow",
        "kind": "xsh-file",
        "entry": "overflow",
        "args": ["main.xsh"],
        "expected_exit": 0,
        "timeout_ms": 10000,
        "witness": "control: integer overflow must be an invalid reference observation",
    }
    bad_overflow = observe(overflow_case, "reference", reference_dir, controls_root, [], scratch / "controls")
    sane_overflow = observe(dict(selection_by_id["s1-arithmetic"], id="control-reference-overflow-sane"), "candidate", reference_dir, cases_root, links, scratch / "controls")
    verdict = judge(bad_overflow, sane_overflow)
    ok = (not verdict["pass"]) and verdict["verdict"] == "invalid-reference" and "reference-overflow" in verdict["labels"]
    invalid_entries.append({
        "control": "reference-overflow",
        "case": "control-reference-overflow",
        "entry": "overflow",
        "expected_label": "reference-overflow",
        "verdict": verdict,
        "reference_raw_sha256": bad_overflow["raw_sha256"],
        "sane_raw_sha256": sane_overflow["raw_sha256"],
        "reference_observation": bad_overflow["observation"],
        "sane_candidate_observation": sane_overflow["observation"],
        "ok": ok,
    })
    summary["negative_references"].append({"control": "reference-overflow", "expected_label": "reference-overflow", "verdict": verdict["verdict"], "labels": verdict["labels"], "ok": ok})
    if not ok:
        summary["all_expected"] = False
    write_receipt_json(out_dir / "negative-references.json", {
        "schema": "transfusion.oracle.negative-references/v1",
        "scope": SCOPE,
        "pins": {"foundation": pins["foundation"], "target": pins["target"]},
        "controls": invalid_entries,
    }, replacements)

    # 4. Nested-interpreter sentinel: separate PATH selection receipts for
    #    candidate and reference; a nested xsh/xsht invocation through PATH fails.
    nested_case = {
        "id": "control-nested-interpreter",
        "kind": "xsh-file",
        "entry": "nested-interpreter",
        "args": ["main.xsh"],
        "expected_exit": 0,
        "timeout_ms": 10000,
        "witness": "control: nested xsh through PATH must trip the sentinel and fail",
    }
    delegate_dir = scratch / "bin" / "candidate-delegate"
    if delegate_dir.exists():
        shutil.rmtree(delegate_dir)
    make_control_bin_dir(delegate_dir, reference_dir, MUTANTS_ROOT / "delegate.sh", MUTANTS_ROOT / "delegate.sh")
    reference_nested = observe(nested_case, "reference", reference_dir, controls_root, [], scratch / "controls")
    candidate_nested = observe(nested_case, "candidate", delegate_dir, controls_root, [], scratch / "controls")
    nested_entries = []
    for role, env, sibling in (("reference", reference_nested, candidate_nested),
                               ("candidate", candidate_nested, reference_nested)):
        verdict = judge(reference_nested, candidate_nested)
        if role == "reference":
            role_labels = reference_invalid_labels(env["observation"])
        else:
            role_labels = candidate_invalid_labels(env["observation"])
        invoked = env["observation"]["sentinel"]["invocations"]
        ok = ((not verdict["pass"]) and verdict["verdict"] == "invalid-reference"
              and "nested-interpreter" in verdict["labels"]
              and "nested-interpreter" in role_labels and bool(invoked))
        nested_entries.append({
            "role": role,
            "case": nested_case["id"],
            "binary_dir": repo_rel(reference_dir if role == "reference" else delegate_dir),
            "path_selection": env["observation"]["path_selection"],
            "sentinel_invocations": invoked,
            "sentinel_sha256": env["observation"]["sentinel"]["sha256"],
            "role_labels": role_labels,
            "verdict": verdict,
            "raw_sha256": env["raw_sha256"],
            "sibling_raw_sha256": sibling["raw_sha256"],
            "observation": env["observation"],
            "ok": ok,
        })
        summary["nested_sentinel"].append({"role": role, "path_binary_dir": repo_rel(reference_dir if role == "reference" else delegate_dir),
                                            "sentinel_invocations": invoked, "role_labels": role_labels,
                                            "verdict": verdict["verdict"], "labels": verdict["labels"], "ok": ok})
        if not ok:
            summary["all_expected"] = False
    write_receipt_json(out_dir / "nested-sentinel.json", {
        "schema": "transfusion.oracle.nested-sentinel/v1",
        "scope": SCOPE,
        "pins": {"foundation": pins["foundation"], "target": pins["target"]},
        "controls": nested_entries,
    }, replacements)
    write_receipt_json(out_dir / "path-selection-reference.json", path_selection_receipt("reference", reference_dir), replacements)
    write_receipt_json(out_dir / "path-selection-candidate.json", path_selection_receipt("candidate", delegate_dir), replacements)
    if wrong_value_dir is not None:
        write_receipt_json(out_dir / "path-selection-candidate-mutant.json", path_selection_receipt("candidate", wrong_value_dir), replacements)

    summary["recorded_utc"] = now_utc()
    summary["reference_record_sha256"] = sha256_file(args.reference_record)
    summary["reference_build_sha256"] = sha256_file(args.build_record)
    warnings = []
    helper_warning = helper_digest_warning(reference_dir)
    if helper_warning:
        warnings.append(helper_warning)
    summary["warnings"] = warnings
    write_receipt_json(out_dir / "self-test-summary.json", summary, replacements)
    print(json.dumps({"out": str(out_dir / "self-test-summary.json"), "all_expected": summary["all_expected"], "warnings": warnings}, sort_keys=True))
    return 0 if summary["all_expected"] else 1


def bpoz_selection_rows(selection, cases_root):
    """Map the Transfusion selection onto the pinned BPOZ selection columns
    (id, source, args, env, mode). Local sources resolve under apps/bxsh/parity
    because the bridge points the donor harness's APP at this checkout."""
    rows = []
    for case in selection:
        if case["kind"] == "xsh-file":
            script = case["args"][0]
            if not (Path(cases_root) / case["entry"] / script).is_file():
                raise FileNotFoundError("%s: %s/%s missing" % (case["id"], case["entry"], script))
            rows.append({
                "id": case["id"],
                "source": "local:cases/%s/%s" % (case["entry"], script),
                "args": list(case["args"][1:]),
                "env": {},
                "mode": None,
            })
        elif case["kind"] == "xsht-test":
            args = list(case["args"])
            if args and args[0] == "test":
                args = args[1:]
            test_rel = None
            for index, arg in enumerate(args):
                if arg == "--exact-id" and index + 1 < len(args):
                    test_rel = args[index + 1].split("::", 1)[0]
                    break
            if test_rel is None:
                tests_dir = Path(cases_root) / case["entry"] / "tests"
                files = sorted(path.name for path in tests_dir.glob("*.xsh")) if tests_dir.is_dir() else []
                if len(files) != 1:
                    raise ValueError("%s: cannot infer test file" % case["id"])
                test_rel = "tests/" + files[0]
            if not (Path(cases_root) / case["entry"] / test_rel).is_file():
                raise FileNotFoundError("%s: %s/%s missing" % (case["id"], case["entry"], test_rel))
            rows.append({
                "id": case["id"],
                "source": "local:cases/%s/%s" % (case["entry"], test_rel),
                "args": args,
                "env": {},
                "mode": "xsht-test",
            })
        else:
            raise ValueError("unsupported kind %s" % case["kind"])
    return rows


def bpoz_selection_text(rows):
    lines = [
        "# Generated by Transfusion scripts/oracle.py donor-bridge for the",
        "# externally pinned BPOZ zxsh-parity.py. local: sources resolve under",
        "# apps/bxsh/parity (APP is pointed at this checkout by the bridge).",
    ]
    for row in rows:
        fields = [row["id"], row["source"], json.dumps(row["args"])]
        if row["mode"] is not None:
            fields.extend([json.dumps(row["env"]), row["mode"]])
        lines.append("\t".join(fields))
    return "\n".join(lines) + "\n"


def find_python_311():
    candidates = [sys.executable, "/opt/homebrew/bin/python3.14", "/opt/homebrew/bin/python3.13",
                  "/opt/homebrew/bin/python3.12", "/opt/homebrew/bin/python3.11"]
    for name in ("python3.14", "python3.13", "python3.12", "python3.11"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        if not Path(candidate).exists():
            continue
        probe = subprocess.run([candidate, "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if probe.returncode == 0:
            return candidate
    raise RuntimeError("no Python 3.11+ interpreter found for the pinned BPOZ harness")


def cmd_bpoz_run(args):
    """Internal child: execute the pinned donor zxsh-parity.py source under
    its own checkout path while redirecting scratch and APP to this checkout."""
    script = Path(args.donor_script).resolve()
    if str(script.parent) not in sys.path:
        sys.path.insert(0, str(script.parent))
    namespace = {"__name__": "transfusion_bpoz_zxsh_parity", "__file__": str(script), "__package__": None}
    exec(compile(script.read_bytes(), str(script), "exec"), namespace)
    namespace["SCRATCH"] = Path(args.scratch_root).resolve()
    namespace["APP"] = Path(args.app_dir).resolve()
    if hasattr(namespace.get("local_tree"), "cache_clear"):
        namespace["local_tree"].cache_clear()
    argv = ["zxsh-parity.py", "--selection", args.bpoz_selection, "--reference", args.reference,
            "--reference-provenance", args.reference_provenance, "--candidate", args.candidate,
            "--trace-tool", args.trace_tool, "--run-root", args.run_root, "--timeout", str(args.timeout),
            "--diagnostics", "structure"]
    old_argv = sys.argv
    sys.argv = argv
    try:
        return namespace["main"]()
    finally:
        sys.argv = old_argv


def cmd_donor_bridge(args):
    pins = load_pins()
    donor = Path(args.donor_repo).resolve()
    build = load_json(args.build_record)
    selection = load_selection(Path(args.selection))
    reference_dir = Path(args.reference_dir).resolve()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch = Path(args.scratch).resolve()
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)

    head = subprocess.check_output(["git", "-C", str(donor), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(donor), "rev-parse", "HEAD^{tree}"], text=True).strip()
    status_before = subprocess.check_output(["git", "-C", str(donor), "status", "--porcelain", "--untracked-files=all"], text=True)
    status_lines = [line for line in status_before.splitlines() if line]
    if head != pins["donor"]["commit"] or tree != pins["donor"]["tree"] or status_lines:
        raise SystemExit("donor checkout is not clean at its pinned commit: head=%s tree=%s changes=%r" % (head, tree, status_lines))
    donor_script = donor / "scripts" / "zxsh-parity.py"
    if not donor_script.is_file():
        raise SystemExit("missing donor harness script %s" % donor_script)
    if (donor / ".work").exists():
        raise SystemExit("donor checkout unexpectedly has .work; refusing to write into the donor")

    for name in ("xsh", "xsht"):
        binary = reference_dir / name
        if not binary.exists():
            raise SystemExit("reference binary missing: %s" % binary)
        expected = build["binaries"][name]["sha256"]
        if sha256_file(binary) != expected:
            raise SystemExit("reference binary digest mismatch: %s" % binary)

    rows = bpoz_selection_rows(selection, CASES_ROOT)
    bpoz_selection = out_dir / "bpoz-selection.tsv"
    bpoz_selection.write_text(bpoz_selection_text(rows), encoding="utf-8")
    provenance = out_dir / "bpoz-reference-provenance.json"
    write_json(provenance, {
        "revision": pins["target"],
        "built": "Transfusion T03a pinned native macOS arm64 verification build",
        "build_record": repo_rel(args.build_record),
        "build_record_sha256": sha256_file(args.build_record),
        "xsh_sha256": build["binaries"]["xsh"]["sha256"],
        "xsht_sha256": build["binaries"]["xsht"]["sha256"],
        "host": "macOS arm64 native",
    })

    python = find_python_311()
    version = subprocess.check_output([python, "-c", "import platform; print(platform.python_version())"], text=True).strip()
    receipt_dir = scratch / "receipts"
    run_root = scratch / "runs"
    child_args = [python, "-B", str(Path(__file__).resolve()), "_bpoz-run",
                  "--donor-script", str(donor_script), "--scratch-root", str(scratch),
                  "--app-dir", str(REPO / "apps/bxsh"), "--bpoz-selection", str(bpoz_selection.resolve()),
                  "--reference", str(reference_dir / "xsh"), "--reference-provenance", str(provenance.resolve()),
                  "--candidate", str(reference_dir / "xsh"), "--trace-tool", str(reference_dir / "xsht"),
                  "--run-root", str(run_root), "--timeout", str(args.timeout)]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    log_path = out_dir / "bpoz-parity.log"
    completed = subprocess.run(child_args, capture_output=True, text=True, env=env)
    log_path.write_text(
        "$ %s\n--- stdout ---\n%s\n--- stderr ---\n%s\n--- exit ---\n%d\n" % (
            " ".join(child_args), completed.stdout, completed.stderr, completed.returncode),
        encoding="utf-8")
    receipts = sorted(receipt_dir.glob("*.json")) if receipt_dir.is_dir() else []
    if completed.returncode != 0 or not receipts:
        print(json.dumps({"log": repo_rel(log_path), "exit_code": completed.returncode,
                          "receipts": len(receipts), "ok": False}, sort_keys=True))
        return 1
    newest = max(receipts, key=lambda path: path.stat().st_mtime)
    receipt_bytes = newest.read_bytes()
    bpoz_receipt = json.loads(receipt_bytes.decode("utf-8"))
    saved = out_dir / "bpoz-parity-receipt.json"
    saved.write_bytes(receipt_bytes)

    status_after = subprocess.check_output(["git", "-C", str(donor), "status", "--porcelain", "--untracked-files=all"], text=True)
    status_after_lines = [line for line in status_after.splitlines() if line]
    donor_work_after = (donor / ".work").exists()
    verdicts = {case["id"]: case["verdict"] for case in bpoz_receipt.get("cases", [])}
    checks = {
        "mode_selection": bpoz_receipt.get("mode") == "selection",
        "target_pin": bpoz_receipt.get("target") == pins["target"],
        "bpoz_pin": bpoz_receipt.get("bpoz", {}).get("revision") == pins["donor"]["commit"]
                     and bpoz_receipt.get("bpoz", {}).get("tree") == pins["donor"]["tree"],
        "bpoz_clean": bpoz_receipt.get("bpoz", {}).get("dirty") is False,
        "reference_xsh_sha": bpoz_receipt.get("reference", {}).get("sha256") == build["binaries"]["xsh"]["sha256"],
        "trace_tools_sha": bpoz_receipt.get("trace_tools", {}).get("reference", {}).get("sha256")
                            == build["binaries"]["xsht"]["sha256"]
                            and bpoz_receipt.get("trace_tools", {}).get("candidate", {}).get("sha256")
                            == build["binaries"]["xsht"]["sha256"],
        "counts_all_match": bpoz_receipt.get("counts", {}).get("match") == len(selection)
                             and all(bpoz_receipt.get("counts", {}).get(key, 0) == 0
                                     for key in ("differ", "invalid", "needs_environment")),
        "cases_all_match": sorted(verdicts) == sorted(case["id"] for case in selection)
                           and all(verdict == "match" for verdict in verdicts.values()),
        "donor_still_clean": not status_after_lines,
        "donor_no_work": not donor_work_after,
    }
    ok = all(checks.values())
    wrapper = {
        "schema": "transfusion.oracle.donor-bridge/v1",
        "scope": SCOPE,
        "pins": {"foundation": pins["foundation"], "target": pins["target"], "donor": pins["donor"]},
        "donor": {
            "repo": str(donor),
            "head": head,
            "tree": tree,
            "clean_before": True,
            "clean_after": not status_after_lines,
            "work_dir_created": donor_work_after,
            "harness_script": "scripts/zxsh-parity.py",
            "harness_sha256": sha256_file(donor_script),
            "mode": "executed in place from the pinned checkout, read-only; scratch/APP redirected to this checkout's .work and apps/bxsh",
        },
        "selection": {
            "transfusion": {"path": repo_rel(args.selection), "sha256": sha256_file(args.selection), "cases": len(selection)},
            "bpoz": {"path": repo_rel(bpoz_selection), "sha256": sha256_file(bpoz_selection),
                     "rows": rows},
        },
        "reference": {
            "dir": repo_rel(reference_dir),
            "xsh_sha256": build["binaries"]["xsh"]["sha256"],
            "xsht_sha256": build["binaries"]["xsht"]["sha256"],
            "provenance": load_json(provenance),
        },
        "candidate": {
            "dir": repo_rel(reference_dir),
            "role": "pinned reference binaries used as candidate for a self-match bridge run; supplied candidate, so BPOZ classifies the run exploratory",
            "xsh_sha256": build["binaries"]["xsh"]["sha256"],
            "xsht_sha256": build["binaries"]["xsht"]["sha256"],
        },
        "interpreter": {"path": python, "version": version},
        "invocation": {"bpoz_argv": child_args[3:], "bpoz_diagnostics": "structure", "timeout_s": args.timeout},
        "bpoz_receipt": {
            "path": repo_rel(saved),
            "sha256": sha256_bytes(receipt_bytes),
            "run_id": bpoz_receipt.get("run"),
            "class": bpoz_receipt.get("class"),
            "counts": bpoz_receipt.get("counts"),
            "verdicts": verdicts,
        },
        "log": {"path": repo_rel(log_path), "sha256": sha256_file(log_path), "exit_code": completed.returncode},
        "checks": checks,
        "ok": ok,
        "recorded_utc": now_utc(),
    }
    wrapper_path = out_dir / "bpoz-parity.json"
    write_json(wrapper_path, wrapper)
    print(json.dumps({"out": repo_rel(wrapper_path), "ok": ok, "cases": len(verdicts), "checks": checks}, sort_keys=True))
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Transfusion macOS arm64 oracle adapter (TRF-5 T03a)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("pins", help="print pinned inputs")
    p.set_defaults(func=cmd_pins)

    p = sub.add_parser("build-receipt", help="write the pinned reference build receipt")
    p.add_argument("--reference-root", required=True)
    p.add_argument("--reference-bin", required=True)
    p.add_argument("--build-log", required=True)
    p.add_argument("--offline-log")
    p.add_argument("--offline-clean-log")
    p.add_argument("--offline-clean-bin-dir")
    p.add_argument("--source-commit", default=None)
    p.add_argument("--command", default=None)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_build_receipt)

    p = sub.add_parser("verify-source", help="prove the extracted reference source equals git archive of the pinned commit")
    p.add_argument("--xsh-repo", default="/Users/josh/repos/laputa-systems/xsh")
    p.add_argument("--extracted", required=True)
    p.add_argument("--scratch", default=str(REPO / ".work/oracle/verify"))
    p.add_argument("--out", required=True)
    p.add_argument("--sanitize-receipts", action="store_true", help="replace host-local absolute paths with <WT>/<HOME>/<run> placeholders")
    p.set_defaults(func=cmd_verify_source)

    p = sub.add_parser("donor-state", help="record the read-only BPOZ donor checkout state")
    p.add_argument("--donor-repo", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_donor_state)

    p = sub.add_parser("record-reference", help="run pinned reference and record reference observations")
    p.add_argument("--selection", default=str(SELECTION_PATH))
    p.add_argument("--links", default=str(LINKS_PATH))
    p.add_argument("--cases-root", default=str(CASES_ROOT))
    p.add_argument("--reference-dir", required=True)
    p.add_argument("--receipt-dir", required=True)
    p.add_argument("--scratch", default=str(DEFAULT_SCRATCH))
    p.add_argument("--build-record", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--sanitize-receipts", action="store_true", help="replace host-local absolute paths with <WT>/<HOME>/<run> placeholders")
    p.set_defaults(func=cmd_record_reference)

    p = sub.add_parser("verify", help="verify a candidate against recorded pinned reference")
    p.add_argument("--selection", default=str(SELECTION_PATH))
    p.add_argument("--links", default=str(LINKS_PATH))
    p.add_argument("--cases-root", default=str(CASES_ROOT))
    p.add_argument("--reference-dir", required=True)
    p.add_argument("--candidate-dir", required=True)
    p.add_argument("--reference-record", required=True)
    p.add_argument("--build-record", required=True)
    p.add_argument("--receipt-dir", required=True)
    p.add_argument("--path-receipts-dir", default=None)
    p.add_argument("--scratch", default=str(DEFAULT_SCRATCH))
    p.add_argument("--out", required=True)
    p.add_argument("--sanitize-receipts", action="store_true", help="replace host-local absolute paths with <WT>/<HOME>/<run> placeholders")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("self-test", help="run positive and negative controls")
    p.add_argument("--selection", default=str(SELECTION_PATH))
    p.add_argument("--links", default=str(LINKS_PATH))
    p.add_argument("--cases-root", default=str(CASES_ROOT))
    p.add_argument("--controls-root", default=str(CONTROLS_ROOT))
    p.add_argument("--reference-dir", required=True)
    p.add_argument("--reference-record", required=True)
    p.add_argument("--build-record", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--scratch", default=str(REPO / ".work/oracle/selftest"))
    p.add_argument("--sanitize-receipts", action="store_true", help="replace host-local absolute paths with <WT>/<HOME>/<run> placeholders")
    p.set_defaults(func=cmd_self_test)

    p = sub.add_parser("donor-bridge", help="run the externally pinned BPOZ harness in place on the selection")
    p.add_argument("--donor-repo", default="/Users/josh/repos/big-pile-of-zig")
    p.add_argument("--selection", default=str(SELECTION_PATH))
    p.add_argument("--reference-dir", required=True)
    p.add_argument("--build-record", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--scratch", default=str(REPO / ".work/oracle/bpoz"))
    p.add_argument("--timeout", type=float, default=15.0)
    p.set_defaults(func=cmd_donor_bridge)

    p = sub.add_parser("_bpoz-run", help=argparse.SUPPRESS)
    p.add_argument("--donor-script", required=True)
    p.add_argument("--scratch-root", required=True)
    p.add_argument("--app-dir", required=True)
    p.add_argument("--bpoz-selection", required=True)
    p.add_argument("--reference", required=True)
    p.add_argument("--reference-provenance", required=True)
    p.add_argument("--candidate", required=True)
    p.add_argument("--trace-tool", required=True)
    p.add_argument("--run-root", required=True)
    p.add_argument("--timeout", type=float, default=15.0)
    p.set_defaults(func=cmd_bpoz_run)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
