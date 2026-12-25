import json
import os
import pathlib
import shutil
import subprocess
import sys

if len(sys.argv) != 3:
    raise SystemExit("usage: compare_probe.py REF_XSHT CAND_XSHT")
REF = str(pathlib.Path(sys.argv[1]).resolve())
CAND = str(pathlib.Path(sys.argv[2]).resolve())
ROOT = pathlib.Path(".work/tmp/xsht-receipt-probe").resolve()
if ROOT.exists():
    shutil.rmtree(ROOT)
ROOT.mkdir(parents=True)
(ROOT / "home").mkdir()
(ROOT / "tmp").mkdir()
ENV = dict(os.environ)
ENV["HOME"] = str(ROOT / "home")
ENV["TMPDIR"] = str(ROOT / "tmp")

VALID = "test gamma {\n  assert true\n}\n"
BROKEN = "let broken: Int = \"x\"\ntest gamma {\n  assert true\n}\n"
ALPHA = "test alpha {\n  assert true\n}\n"
BETA = "test beta {\n  assert true\n}\n"

CASES = {
    # exact-id outside tests, config root selects it, valid module runs
    "exact_outside_valid": (
        {"core/tests/valid.xsh": VALID, "xsht-config.ini": "test_roots = core/tests\n"},
        ["--exact-id", "core/tests/valid.xsh::gamma"],
    ),
    # exact-id outside tests without config -> missing ID (native behavior preserved)
    "exact_outside_no_config": (
        {"core/tests/valid.xsh": VALID},
        ["--exact-id", "core/tests/valid.xsh::gamma"],
    ),
    # selected invalid module -> diagnostics, not missing ID
    "exact_invalid_selected": (
        {"core/tests/bad.xsh": BROKEN, "xsht-config.ini": "test_roots = core/tests\n"},
        ["--exact-id", "core/tests/bad.xsh::gamma"],
    ),
    # valid module outside tests, unknown test name -> missing ID
    "exact_unknown_name": (
        {"core/tests/valid.xsh": VALID, "xsht-config.ini": "test_roots = core/tests\n"},
        ["--exact-id", "core/tests/valid.xsh::missing"],
    ),
    # invalid unselected module next to selected one must not block control
    "exact_unselected_invalid": (
        {"tests/good.xsh": VALID, "tests/bad.xsh": BROKEN},
        ["--exact-id", "tests/good.xsh::gamma"],
    ),
    # invalid module outside configured roots -> missing ID, matching native
    "exact_invalid_outside_roots": (
        {"core/tests/bad.xsh": BROKEN, "xsht-config.ini": "test_roots = other\n"},
        ["--exact-id", "core/tests/bad.xsh::gamma"],
    ),
    # test_roots discovery replaces tests/ default and supports continuation
    "config_test_roots": (
        {
            "custom/a.xsh": ALPHA,
            "tests2/b.xsh": BETA,
            "tests/c.xsh": VALID,
            "xsht-config.ini": "test_roots = custom\n  # comment\n  tests2\n",
        },
        ["--list"],
    ),
    # no config -> tests/ still discovered; include alone does not alter test roots
    "config_absent_include": (
        {"tests/c.xsh": VALID, "extra/a.xsh": ALPHA, "xsht-config.ini": "include = extra\n"},
        ["--list"],
    ),
    # negative control: malformed config line rejected before discovery
    "config_negative_malformed": (
        {"tests/c.xsh": VALID, "xsht-config.ini": "[lint]\nbad line\n"},
        ["--list"],
    ),
    # negative control: duplicate test_roots key rejected
    "config_negative_duplicate": (
        {"tests/c.xsh": VALID, "xsht-config.ini": "test_roots = tests\ntest_roots = tests\n"},
        ["--list"],
    ),
}


def sanitize(text):
    text = text.replace(str(pathlib.Path.cwd()), "<WT>")
    text = text.replace(str(ROOT), "<PROBE>")
    text = text.replace(str(pathlib.Path.home()), "<HOME>")
    return text


def run(binary, d, args):
    r = subprocess.run([binary, "test", *args], cwd=str(d), capture_output=True, timeout=15, env=ENV)
    return r.returncode, sanitize(r.stdout.decode(errors="backslashreplace")), sanitize(r.stderr.decode(errors="backslashreplace"))


ok = True
for name in sorted(CASES):
    files, args = CASES[name]
    d = ROOT / name
    for file_path, content in files.items():
        full = d / file_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content)
    ref = run(REF, d, args)
    cand = run(CAND, d, args)
    print("===", name, "args=", args)
    print("REF ", json.dumps(ref))
    print("CAND", json.dumps(cand))
    # Compare exit codes and normalized semantic output markers.
    if ref[0] != cand[0]:
        print("DIFF exit code")
        ok = False
    ref_err_head = ref[2].splitlines()[0] if ref[2] else ""
    cand_err_head = cand[2].splitlines()[0] if cand[2] else ""
    if ref_err_head != cand_err_head:
        print("DIFF first stderr line")
        ok = False
    ref_has_diag = "err[check.type-mismatch]" in ref[2]
    cand_has_diag = "err[check.type-mismatch]" in cand[2]
    if ref_has_diag != cand_has_diag:
        print("DIFF diagnostic presence")
        ok = False
    # Compare list outputs exactly.
    if args == ["--list"] and ref[1] != cand[1]:
        print("DIFF list stdout")
        ok = False
print("RESULT", "all-compared-ok" if ok else "differences")
sys.exit(0 if ok else 1)
