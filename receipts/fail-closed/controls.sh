#!/bin/sh
# Fail-closed lowering negative controls (macOS arm64).
# Usage: sh receipts/fail-closed/controls.sh
# Defaults to the worktree's staged binaries; override with XSH=/path XSHT=/path.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
XSH=${XSH:-$root/.work/chain/out/xsh}
XSHT=${XSHT:-$root/.work/chain/out/xsht}
[ -x "$XSH" ] || { printf 'controls: missing xsh at %s\n' "$XSH" >&2; exit 2; }
[ -x "$XSHT" ] || { printf 'controls: missing xsht at %s\n' "$XSHT" >&2; exit 2; }

work=$root/.work/tmp/fail-closed-controls.$$
mkdir -p -- "$work/tests" || exit 2
trap 'rm -rf -- "$work"' EXIT
trap 'rm -rf -- "$work"; exit 129' HUP
trap 'rm -rf -- "$work"; exit 130' INT
trap 'rm -rf -- "$work"; exit 143' TERM

fail=0
passed=0
failed=0

contains() {
    case "$1" in
        *"$2"*) return 0 ;;
        *) return 1 ;;
    esac
}

pass() {
    passed=$((passed + 1))
    printf 'PASS %s\n' "$1"
}

bad() {
    failed=$((failed + 1))
    fail=1
    printf 'FAIL %s: %s\n' "$1" "$2"
}

run_xsh_expect() {
    name=$1
    file=$2
    want_rc=$3
    want_err=$4
    note=$5
    rc=0
    "$XSH" "$file" >"$work/out" 2>"$work/err" || rc=$?
    out=$(cat "$work/out")
    err=$(cat "$work/err")
    if [ "$rc" != "$want_rc" ]; then
        bad "$name" "exit $rc, want $want_rc (stderr: $err)"
        return
    fi
    if [ -n "$want_err" ] && ! contains "$err" "$want_err"; then
        bad "$name" "stderr missing '$want_err' (stderr: $err)"
        return
    fi
    if [ -n "$note" ] && ! contains "$err" "$note"; then
        bad "$name" "stderr missing '$note' (stderr: $err)"
        return
    fi
    pass "$name"
}

run_xsht_expect_fail() {
    name=$1
    file=$2
    want_err=$3
    rc=0
    (cd "$work" && "$XSHT" test --exact-id "$file" >"$work/out" 2>"$work/err") || rc=$?
    out=$(cat "$work/out")
    err=$(cat "$work/err")
    if [ "$rc" != 1 ]; then
        bad "$name" "exit $rc, want 1 (stdout: $out stderr: $err)"
        return
    fi
    if ! contains "$out" "FAILED"; then
        bad "$name" "stdout missing FAILED: $out"
        return
    fi
    if contains "$out" " ... ok"; then
        bad "$name" "stdout reported a passing test: $out"
        return
    fi
    if [ -n "$want_err" ] && ! contains "$err" "$want_err"; then
        bad "$name" "stderr missing '$want_err' (stderr: $err)"
        return
    fi
    pass "$name"
}

run_xsht_expect_ok() {
    name=$1
    file=$2
    rc=0
    (cd "$work" && "$XSHT" test --exact-id "$file" >"$work/out" 2>"$work/err") || rc=$?
    out=$(cat "$work/out")
    err=$(cat "$work/err")
    if [ "$rc" != 0 ]; then
        bad "$name" "exit $rc, want 0 (stdout: $out stderr: $err)"
        return
    fi
    if ! contains "$out" " ... ok"; then
        bad "$name" "stdout missing ok: $out"
        return
    fi
    pass "$name"
}

# Unsupported constructs: xsh must exit 4 with lower.unsupported and no output.
printf '%s\n' 'proc f() { defer { print "x" } }' 'f()' > "$work/tests/unsupported_defer.xsh"
printf '%s\n' 'let x = 1.5' > "$work/tests/unsupported_float.xsh"
printf '%s\n' 'let y = [1, 2] |> collect()' > "$work/tests/unsupported_pipe.xsh"
printf '%s\n' 'let x = "1" as Int' > "$work/tests/unsupported_cast.xsh"
printf '%s\n' 'proc f() { with x = 1 { print "x" } }' 'f()' > "$work/tests/unsupported_with.xsh"
printf '%s\n' 'let x = .foo' > "$work/tests/unsupported_placeholder.xsh"
printf '%s\n' 'proc g() {}' 'proc f() { spawn g() }' 'f()' > "$work/tests/unsupported_spawn.xsh"
printf '%s\n' 'proc f() { let x = try { 1 } }' 'f()' > "$work/tests/unsupported_try.xsh"
printf '%s\n' 'proc g() -> Int { 1 }' 'proc f() { let x = wait g() }' 'f()' > "$work/tests/unsupported_wait.xsh"

for kind in defer float pipe cast with placeholder spawn try wait; do
    rc=0
    "$XSH" "$work/tests/unsupported_$kind.xsh" >"$work/out" 2>"$work/err" || rc=$?
    out=$(cat "$work/out")
    err=$(cat "$work/err")
    if [ "$rc" != 4 ]; then
        bad "unsupported-$kind" "exit $rc, want 4 (stderr: $err)"
    elif [ -n "$out" ]; then
        bad "unsupported-$kind" "stdout must be empty, got: $out"
    elif ! contains "$err" "err[lower.unsupported]: unsupported construct NK_"; then
        bad "unsupported-$kind" "missing lower.unsupported diagnostic: $err"
    else
        pass "unsupported-$kind"
    fi
done

# Top-level assertions.
printf '%s\n' 'assert false' > "$work/tests/assert_false.xsh"
printf '%s\n' 'assert true' > "$work/tests/assert_true.xsh"
run_xsh_expect top-level-assert-false "$work/tests/assert_false.xsh" 3 "assertion failed" ""
run_xsh_expect top-level-assert-true "$work/tests/assert_true.xsh" 0 "" ""

# IR-level loop, branch and match arm negative controls.
printf '%s\n' 'test loop_assert_false {' '  for x in [1, 2] { assert false }' '}' > "$work/tests/loop_assert_false.xsh"
printf '%s\n' 'test if_assert_false {' '  if true { assert false }' '}' > "$work/tests/if_assert_false.xsh"
printf '%s\n' 'test match_assert_false {' '  match 1 { 1 => { assert false }' ' else => {} }' '}' > "$work/tests/match_assert_false.xsh"
printf '%s\n' 'test plain_assert_false {' '  assert false' '}' > "$work/tests/plain_assert_false.xsh"
printf '%s\n' 'test passing_assert {' '  assert true' '}' > "$work/tests/passing_assert.xsh"
run_xsht_expect_fail loop-assert-false "tests/loop_assert_false.xsh::loop_assert_false" "assertion failed"
run_xsht_expect_fail if-assert-false "tests/if_assert_false.xsh::if_assert_false" "assertion failed"
run_xsht_expect_fail match-assert-false "tests/match_assert_false.xsh::match_assert_false" "assertion failed"
run_xsht_expect_fail test-assert-false "tests/plain_assert_false.xsh::plain_assert_false" "assertion failed"
run_xsht_expect_ok passing-assert "tests/passing_assert.xsh::passing_assert"

# test.expect mismatch controls.
printf '%s\n' 'test expect_status_mismatch { |ctx|' '  test.expect(ctx, "assert true\n", status: 1)?' '}' > "$work/tests/expect_status_mismatch.xsh"
printf '%s\n' 'test expect_stdout_mismatch { |ctx|' '  test.expect(ctx, "print \"hi\"\n", status: 0, stdout: ["missing"])?' '}' > "$work/tests/expect_stdout_mismatch.xsh"
printf '%s\n' 'test expect_match { |ctx|' '  test.expect(ctx, "print \"hi\"\n", status: 0, stdout: ["hi"])?' '}' > "$work/tests/expect_match.xsh"
printf '%s\n' 'test expect_nested_unsupported { |ctx|' '  test.expect(ctx, "let x = 1.5\n", status: 0)?' '}' > "$work/tests/expect_nested_unsupported.xsh"
run_xsht_expect_fail expect-status-mismatch "tests/expect_status_mismatch.xsh::expect_status_mismatch" "test.expect: the script did not behave as expected"
run_xsht_expect_fail expect-stdout-mismatch "tests/expect_stdout_mismatch.xsh::expect_stdout_mismatch" "stdout does not contain"
run_xsht_expect_ok expect-match "tests/expect_match.xsh::expect_match"
run_xsht_expect_fail expect-nested-unsupported "tests/expect_nested_unsupported.xsh::expect_nested_unsupported" "lower.unsupported"

# A helper proc with no explicit return type must not swallow its assertion failure.
printf '%s\n' 'proc helper(x: Int) { assert x == 1 }' 'test helper_assert_fails {' '  helper(2)' '}' > "$work/tests/helper_assert_fails.xsh"
printf '%s\n' 'proc helper(x: Int) { assert x == 1 }' 'test helper_assert_ok {' '  helper(1)' '}' > "$work/tests/helper_assert_ok.xsh"
printf '%s\n' 'test expect_bare_mismatch { |ctx|' '  test.expect(ctx, "assert true\n", status: 0)' '  test.expect(ctx, "assert true\n", status: 1)' '}' > "$work/tests/expect_bare_mismatch.xsh"
printf '%s\n' 'test run_xsh_ok { |ctx|' '  let out = test.run_xsh(ctx, "print \"hi\"\n")?' '  assert out.stdout == "hi\n"' '}' > "$work/tests/run_xsh_ok.xsh"
printf '%s\n' 'test run_xsh_optioned { |ctx|' '  let out = test.run_xsh(ctx, "print \"hi\"\n", args: [])?' '  assert out.stdout == "hi\n"' '}' > "$work/tests/run_xsh_optioned.xsh"
run_xsht_expect_fail helper-assert-fails "tests/helper_assert_fails.xsh::helper_assert_fails" "assertion failed"
run_xsht_expect_ok helper-assert-ok "tests/helper_assert_ok.xsh::helper_assert_ok"
run_xsht_expect_fail expect-bare-mismatch "tests/expect_bare_mismatch.xsh::expect_bare_mismatch" "test.expect: the script did not behave as expected"
run_xsht_expect_ok run-xsh-option-free "tests/run_xsh_ok.xsh::run_xsh_ok"

# A test module containing an unsupported construct must fail to prepare, not pass.
printf '%s\n' 'test unsupported_defer_test {' '  defer { print "x" }' '}' > "$work/tests/test_unsupported.xsh"
rc=0
(cd "$work" && "$XSHT" test --exact-id "tests/test_unsupported.xsh::unsupported_defer_test" >"$work/out" 2>"$work/err") || rc=$?
out=$(cat "$work/out")
err=$(cat "$work/err")
if [ "$rc" != 2 ]; then
    bad "xsht-unsupported-module" "exit $rc, want 2 (stdout: $out stderr: $err)"
elif ! contains "$err" "err[lower.unsupported]: unsupported construct NK_DEFER"; then
    bad "xsht-unsupported-module" "missing lower.unsupported diagnostic: $err"
elif contains "$out" " ... ok"; then
    bad "xsht-unsupported-module" "stdout reported ok: $out"
else
    pass "xsht-unsupported-module"
fi

# test.run_xsh with options must fail closed instead of dropping the options.
rc=0
(cd "$work" && "$XSHT" test --exact-id "tests/run_xsh_optioned.xsh::run_xsh_optioned" >"$work/out" 2>"$work/err") || rc=$?
out=$(cat "$work/out")
err=$(cat "$work/err")
if [ "$rc" != 2 ]; then
    bad "run-xsh-optioned" "exit $rc, want 2 (stdout: $out stderr: $err)"
elif ! contains "$err" "err[lower.unsupported]: unsupported construct NK_CALL"; then
    bad "run-xsh-optioned" "missing lower.unsupported diagnostic: $err"
elif contains "$out" " ... ok"; then
    bad "run-xsh-optioned" "stdout reported ok: $out"
else
    pass "run-xsh-optioned"
fi

printf 'fail-closed controls: %s passed, %s failed\n' "$passed" "$failed"
exit "$fail"
