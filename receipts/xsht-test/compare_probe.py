import json
import os
import pathlib
import shutil
import subprocess
import sys

REF = str(pathlib.Path(sys.argv[1]).resolve()) if len(sys.argv) == 3 else ""
CAND = str(pathlib.Path(sys.argv[2]).resolve()) if len(sys.argv) == 3 else ""
ROOT = pathlib.Path(".work/tmp/xsht-receipt-probe").resolve()
ENV: dict[str, str] = dict(os.environ)

VALID = "test gamma {\n  assert true\n}\n"
BROKEN = "let broken: Int = \"x\"\ntest gamma {\n  assert true\n}\n"
ALPHA = "test alpha {\n  assert true\n}\n"
BETA = "test beta {\n  assert true\n}\n"

CASES: dict[str, tuple[dict[str, str], list[str]]] = {
    "exact_outside_valid": (
        {"core/tests/valid.xsh": VALID, "xsht-config.ini": "test_roots = core/tests\n"},
        ["--exact-id", "core/tests/valid.xsh::gamma"],
    ),
    "exact_outside_no_config": (
        {"core/tests/valid.xsh": VALID},
        ["--exact-id", "core/tests/valid.xsh::gamma"],
    ),
    "exact_invalid_selected": (
        {"core/tests/bad.xsh": BROKEN, "xsht-config.ini": "test_roots = core/tests\n"},
        ["--exact-id", "core/tests/bad.xsh::gamma"],
    ),
    "exact_unknown_name": (
        {"core/tests/valid.xsh": VALID, "xsht-config.ini": "test_roots = core/tests\n"},
        ["--exact-id", "core/tests/valid.xsh::missing"],
    ),
    "exact_unselected_invalid": (
        {"tests/good.xsh": VALID, "tests/bad.xsh": BROKEN},
        ["--exact-id", "tests/good.xsh::gamma"],
    ),
    "exact_invalid_outside_roots": (
        {"core/tests/bad.xsh": BROKEN, "xsht-config.ini": "test_roots = other\n"},
        ["--exact-id", "core/tests/bad.xsh::gamma"],
    ),
    "config_test_roots": (
        {
            "custom/a.xsh": ALPHA,
            "tests2/b.xsh": BETA,
            "tests/c.xsh": VALID,
            "xsht-config.ini": "test_roots = custom\n  # comment\n  tests2\n",
        },
        ["--list"],
    ),
    "config_absent_include": (
        {"tests/c.xsh": VALID, "extra/a.xsh": ALPHA, "xsht-config.ini": "include = extra\n"},
        ["--list"],
    ),
    "config_negative_malformed": (
        {"tests/c.xsh": VALID, "xsht-config.ini": "[lint]\nbad line\n"},
        ["--list"],
    ),
    "config_negative_duplicate": (
        {"tests/c.xsh": VALID, "xsht-config.ini": "test_roots = tests\ntest_roots = tests\n"},
        ["--list"],
    ),
}


def sanitize(text: str) -> str:
    text = text.replace(str(pathlib.Path.cwd()), "<WT>")
    text = text.replace(str(ROOT), "<PROBE>")
    text = text.replace(str(pathlib.Path.home()), "<HOME>")
    return text


def run(binary: str, case_dir: pathlib.Path, args: list[str]) -> tuple[int, str, str]:
    result = subprocess.run(
        [binary, "test", *args],
        cwd=str(case_dir),
        capture_output=True,
        timeout=15,
        env=ENV,
    )
    return (
        result.returncode,
        sanitize(result.stdout.decode(errors="backslashreplace")),
        sanitize(result.stderr.decode(errors="backslashreplace")),
    )


def prepare() -> None:
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    (ROOT / "home").mkdir()
    (ROOT / "tmp").mkdir()
    ENV["HOME"] = str(ROOT / "home")
    ENV["TMPDIR"] = str(ROOT / "tmp")


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: compare_probe.py REF_XSHT CAND_XSHT", file=sys.stderr)
        return 2
    prepare()
    ok = True
    for name in sorted(CASES):
        files, args = CASES[name]
        case_dir = ROOT / name
        for file_path, content in files.items():
            full = case_dir / file_path
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text(content)
        ref = run(REF, case_dir, args)
        cand = run(CAND, case_dir, args)
        print("===", name, "args=", args)
        print("REF ", json.dumps(ref))
        print("CAND", json.dumps(cand))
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
        if args == ["--list"] and ref[1] != cand[1]:
            print("DIFF list stdout")
            ok = False
    print("RESULT", "all-compared-ok" if ok else "differences")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
