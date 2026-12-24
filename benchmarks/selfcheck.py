#!/usr/bin/env python3
"""P10 verifier self-check with negative controls.

Copies receipts/P10 into an isolated scratch copy, confirms the baseline verifies,
then applies one tamper at a time and requires the verifier to reject each one.
The committed receipts are never modified.
"""

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECEIPTS = ROOT / "receipts" / "P10"
SUMMARY = RECEIPTS / "summary.json"
RAW = RECEIPTS / "raw"
RUN = ROOT / "benchmarks" / "run.py"


def fresh_copy(base):
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    shutil.copy2(SUMMARY, base / "summary.json")
    shutil.copytree(RAW, base / "raw")
    return base


def run_verify(summary_path):
    cp = subprocess.run(
        [sys.executable, str(RUN), "verify", "--summary", str(summary_path), "--check-binaries"],
        capture_output=True,
        text=True,
        check=False,
    )
    return cp.returncode, (cp.stdout + cp.stderr).strip()


def first_raw(base):
    preferred = base / "raw" / "xsh-trivial.warm.jsonl"
    if preferred.is_file():
        return preferred
    files = sorted((base / "raw").glob("*.jsonl"))
    if not files:
        raise SystemExit("no raw files in copy")
    return files[0]


def load_lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def save_lines(path, rows):
    path.write_text("".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in rows), encoding="utf-8")


def tamper_wall(base):
    p = first_raw(base)
    rows = load_lines(p)
    for r in rows:
        r["wall_ns"] += 1_000_000_000
    save_lines(p, rows)
    return "wall_ns"


def tamper_missing_field(base):
    p = first_raw(base)
    rows = load_lines(p)
    rows[0].pop("maxrss_bytes", None)
    save_lines(p, rows)
    return "maxrss_bytes"


def tamper_order(base):
    p = first_raw(base)
    rows = load_lines(p)
    rows[0]["role"] = "reference"
    save_lines(p, rows)
    return "breaks alternating order"


def tamper_count(base):
    p = first_raw(base)
    rows = load_lines(p)
    save_lines(p, rows[:-1])
    return "row count"


def tamper_summary(base):
    s = base / "summary.json"
    data = json.loads(s.read_text(encoding="utf-8"))
    cell_name = sorted(data["cells"].keys())[0]
    entry = data["cells"][cell_name]["warm"]["candidate"]["wall_ns"]
    entry["p50"] += 1
    s.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return "wall_ns mismatch"


def tamper_binary_digest(base):
    s = base / "summary.json"
    data = json.loads(s.read_text(encoding="utf-8"))
    data["binaries"]["candidate"]["xsh"]["sha256"] = "0" * 64
    s.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return "binary sha256 mismatch"


def main():
    work = ROOT / ".work" / "p10-selfcheck" / time.strftime("run-%Y%m%dT%H%M%SZ", time.gmtime())
    work.mkdir(parents=True, exist_ok=True)
    failures = []
    try:
        baseline = fresh_copy(work / "baseline")
        rc, output = run_verify(baseline / "summary.json")
        print("baseline: %s (verify rc=%d)" % ("PASS" if rc == 0 else "FAIL", rc))
        if rc != 0:
            print(output)
            failures.append("baseline rejected")
        controls = [
            ("tampered_wall_ns", tamper_wall),
            ("tampered_missing_field", tamper_missing_field),
            ("tampered_order", tamper_order),
            ("tampered_row_count", tamper_count),
            ("tampered_summary_p50", tamper_summary),
            ("tampered_binary_digest", tamper_binary_digest),
        ]
        for name, mutate in controls:
            base = fresh_copy(work / name)
            expected = mutate(base)
            rc, output = run_verify(base / "summary.json")
            ok = rc != 0 and expected in output
            first = output.splitlines()[0] if output else ""
            print("%s: %s (verify rc=%d, expected %r, got %r)" % (name, "PASS" if ok else "FAIL", rc, expected, first))
            if not ok:
                print(output)
                failures.append(name)
        shutil.rmtree(work, ignore_errors=True)
    finally:
        shutil.rmtree(work.parent, ignore_errors=True)
    if failures:
        print("selfcheck: FAILED (%s)" % ", ".join(failures))
        return 1
    print("selfcheck: OK (baseline accepted, %d tampered receipts rejected)" % len(controls))
    return 0


if __name__ == "__main__":
    sys.exit(main())
