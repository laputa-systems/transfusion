# Lane stdlib-net — net sockets and NetJob runtime

## Inputs

| Input | Value |
| --- | --- |
| Base / branch | `main` `ec368fa55da40e63081f629142002d630c5f8614` (strict-v2 baseline 13,332); branch `lane/stdlib-net` |
| Worktree | `.work/wt/stdlib-net` |
| Pinned reference source | `.work/xsh-ref` (`src/modules/net.rs`, `net_socket.rs`, `runtime/eval/net_job.rs`, `runtime/eval/lowered_run/module_net*.rs`, tests `tests/xsh/stdlib/net.xsh`, `net_sockets.xsh`) |
| Reference binaries | `.work/ref/xsh`, `.work/ref/xsht` |
| Build store | `<MAIN>/.work/cache/devbuild`, verified store HIT identity `23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0` (SDKROOT Xcode 27.2) |
| Candidate `out/xsh` | 5,309,424 B, SHA-256 `8db7d33e0c44b640f63da42fdb59b5ec16f1cb87fe0e42ef2a5ef7f689412276` |
| Candidate `out/xsht` | 6,120,177 B, SHA-256 `4545a743d43fa7cca1eb1c814b70da84a961510a3844bfc4e2b71ffa7d87c146` |

Scope: macOS arm64 only (current campaign). No pins, `locks/`, `upstream/`, `provenance/`,
`docs/roadmap.md`, `TODO.md`, `scripts/frontier.py` or `scripts/bootstrap-chain.sh` were modified.

## Result

Targeted frontier (`tests/xsh/stdlib/net_sockets.xsh` + `tests/xsh/stdlib/net.xsh`, 55 ids):
- 47 match / 8 differ, 31 passed / 16 skipped / 0 timed out, `problems: []`
- `protected.regressed: []` (protected baseline in scope 19, matched 19)

| file | before (match/differ) | after (match/differ) |
| --- | --- | --- |
| `tests/xsh/stdlib/net_sockets.xsh` | 4 / 27 | 23 / 8 |
| `tests/xsh/stdlib/net.xsh` | 15 / 9 | 24 / 0 |

All 18 non-TLS `net_sockets.xsh` differ rows and all 9 `net.xsh` differ rows flipped to match.
The remaining 8 differ rows are TLS-only (listed under Gaps).

Direct file runs with candidate `xsht`:
- `tests/xsh/stdlib/net.xsh`: 9 passed, 0 failed, 15 skipped.
- `tests/xsh/stdlib/net_sockets.xsh`: 22 passed, 8 failed, 1 skipped (the 8 failures are the TLS rows).

## Sub-cause table

| sub-cause | rows | status |
| --- | --- | --- |
| `bxsh.unsupported: unsupported module call net.listen` | 21 | fixed (listen/connect/accept + socket methods) |
| `net.udp_bind` unsupported | 6 | fixed (udp_bind/send_to/recv_from/timeout/interface) |
| TCP fixture / loopback helpers (`loopback_pair`, fragmented head, limits, within accept) | included above | passing |
| `net.request` unsupported / invalid-shape validation | 1 | fixed (request/start/download/upload/batch/pool validation + raised range-error/net-body) |
| NetJob ownership/capacity/mocks (`value store not clean`, `net-overload`, scope/loop cleanup, transfers) | 7 | fixed (job admission/reservation, cleanup, mock state release) |
| `field access on non-record value` (`test_net_module_with_mocks`) | 1 | fixed |
| `test.expect ... (check.local-inference)` (`test_net_mock_empty_headers_require_a_material_response_schema`) | 1 | fixed |
| TLS (`tls_accept` / HTTPS transport) | 8 | remaining gap |

## What changed

- `apps/bxsh/src/evaluator.blood`
  - `net.listen`, `net.connect`, `net.udp_bind` and `TcpListener`/`TcpConnection`/`UdpSocket`
    methods (`accept`, `recv`, `send`, `shutdown`, `close`, `send_to`, `recv_from`) over
    non-blocking libc sockets with poll deadlines intersected with `within` deadlines; endpoint
    records expose `host`/`port`, `local_host`/`local_port`/`peer_host`/`peer_port`, and
    `UdpDatagram {data, host, port}`.
  - NetJob ownership and capacity: 64 live job cap and 64 MiB buffered-response reservation,
    single-consumption aliases, scope/loop/return cleanup emitted as `resource.job_cleanup`,
    `net.start` mock jobs, and a minimal HTTP/1.1 loopback client driven during blocking socket
    waits so `net.start` serves `net.listen`.
  - `net.pool` returns `idle_timeout_ms` and `net-pool` validation errors; `net.request`,
    `net.start`, `net.download`, `net.download_at`, `net.upload`, `net.request_many` and
    `net.download_many` parse/validate record shapes, raising `range-error`/`net-body` for
    malformed runtime fields and returning typed `Err(kind)` for URL/method/header/body-file/source/
    concurrency/pool validation and `net-overload`/`net-job-not-live` job errors.
  - Socket kind strings map to `NetError` variants for `is Err(...)` patterns; mock tables and live
    net handles are released before native-test store cleanliness checks.
  - New `XaNetSys` extern service (`sendto`, `recvfrom`, `if_nametoindex`) added to
    `apps/bxsh/package.blood` ffi symbols and provided at the root; `needs`/`provide` lists across
    `apps/bxsh/src`, `apps/bxsh/tests` and `apps/bxsht` carry it (mechanical effect propagation).
- `apps/bxsh/src/lower.blood`: lexical job/socket scope tracking (`job_scopes`, `job_loop_marks`) and
  cleanup on block, loop break/continue, return and exit paths; cleanup keeps a returned handle alive.
- `apps/bxsh/src/checker.blood`: `TcpConnection`/`UdpSocket` fields, `NetPool.idle_timeout_ms`,
  `net.download_at`/`download_many`/`upload` result types, and `check.local-inference` for unanchored
  `Ok(<aggregate>)` arguments inside native test bodies.
- `apps/bxsh/tests/net_runtime_tests.blood`: focused unit tests for URL parsing/validation, HTTP/1.1
  response parsing (Content-Length, EOF framing, limit/truncate) and the local-inference diagnostic.

## Verification

Build (from worktree):
```sh
mkdir -p .work/home .work/tmp
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME=<MAIN>/.work/cache \
    TRANSFUSION_CACHE=<MAIN>/.work/cache TRANSFUSION_TMP="$PWD/.work/tmp" \
    TRANSFUSION_DEV_STORE=<MAIN>/.work/cache/devbuild BLOOD_COLOR=never \
    SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk \
    sh bootstrap/buildlib-tasks build.xsh run apps/build
```
Result: store HIT `23bbda29…`, `rc=0`, 0 diagnostics.

Targeted frontier (from worktree):
```sh
env HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never \
  python3 <MAIN>/scripts/frontier.py run \
    --candidate "$PWD/.work/chain/out/xsht" --candidate-xsh "$PWD/.work/chain/out/xsh" \
    --source <MAIN>/.work/xsh-ref --baseline <MAIN>/apps/bxsh/compat/frontier/baseline.json \
    --file tests/xsh/stdlib/net_sockets.xsh --file tests/xsh/stdlib/net.xsh \
    --jobs 1 --timeout 300 --memory-mb 8192 --out-dir "$PWD/.work/tmp/gate"
```
Result: 55 tests, 31 passed / 16 skipped / 0 timed out, 47 match / 8 differ, `problems: []`,
`protected.regressed: []` (19/19 in-scope protected ids matched).

Apps check and bxsh suite (from `<WT>/.work/chain/apps-ws`):
```sh
ENTRY=<MAIN>/.work/cache/devbuild/entries/23bbda29cabbb774133e1eae8dc5eb7200ef6efbce6c4a430de88f5794247ca0
env BLOOD_STD_STORE="$PWD/../dev-std-store" BLOOD_OBJ_CACHE=0 BLOOD_NO_VERDICT_CACHE=1 \
  BLOOD_COLOR=never HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp \
  "$ENTRY/stage4" --db "$PWD/../db-stdlib-net-check" --json check
env ... "$ENTRY/stage4" --db "$PWD/../db-stdlib-net-test" --json test bxsh
```
Result: `check` ok with `diagnostics: []`; `test bxsh` ok, 455 passed / 0 failed / 0 skipped.

Oracles (from `<MAIN>`, candidate dir `<WT>/.work/chain/out`):
- s1 (`apps/bxsh/parity/selection.tsv`, `apps/bxsh/compat/reference/reference-set.json`): 7/7 match, `problems: []`.
- x12a (`apps/bxsh/parity/x12a-selection.tsv`, `receipts/TRF-23/reference-set.json`): 2/2 match, `problems: []`.
- argv (`apps/bxsh/parity/x10cli-argv-selection.tsv`, `receipts/TRF-39/argv-reference-set.json`): 12/12 match, `problems: []`.

Negative controls encoded by the lane tests: `test_net_transport_rejects_invalid_shapes` covers
unauthorized/invalid request shapes (method/scheme/header/body-file/source/concurrency/pool/url),
bad durations and negative limits as raised `range-error`/`net-body`; the bxsh unit test
`net_mock_unanchored_response_requires_annotation` asserts the negative local-inference diagnostic.

## Coding standards review (self-reviewed; lane brief forbids subagents)

Selected with `standards select --base ec368fa55da40e63081f629142002d630c5f8614`:
`executable-contracts`, `os-boundaries`, `security`, `typed-values`.
- executable-contracts: new behavior is covered by `apps/bxsh/tests/net_runtime_tests.blood`, the
  targeted frontier and oracles; no prose-only rule added, no guardrail deleted.
- os-boundaries: socket/file paths stay inside the existing `std.os.Libc`/`std.sys.Fs` wrappers;
  non-blocking sockets, poll deadlines and Darwin `IP_BOUND_IF` are explicit; Linux interface binding
  is not implemented and recorded below.
- security: loopback test transport only; no untrusted input, secrets, or TLS verification bypass.
  Header values are sent on the wire as requested by the caller and not logged.
- typed-values: host error kinds remain the candidate's existing `Error` payload string contract
  (`host_result_err` / `x12a_make_err_kind`); `NetError` variant matching maps socket kinds and tests
  assert exact kinds through `test.error_kind`. Replacing the shared host-error payload with typed
  variants is outside this lane.

## Gaps

- TLS (`tls_accept` and HTTPS transport) is not implemented in the candidate. Remaining 8 frontier
  rows (`outcome/passed-to-failed`): `test_tls_accept_fails_when_the_client_does_not_speak_tls`,
  `test_tls_accept_fails_when_the_client_rejects_the_certificate`,
  `test_tls_accept_times_out_and_closes_the_connection`, `test_tls_close_ends_the_session`,
  `test_tls_moves_bodies_larger_than_the_socket_buffers`, `test_tls_rejects_unusable_credentials`,
  `test_tls_serves_an_https_request`, `test_within_ends_a_blocked_tls_accept`.
- `net.udp_bind(interface: ...)` uses Darwin `IP_BOUND_IF`; Linux `SO_BINDTODEVICE` is not
  implemented (macOS arm64 campaign only; Linux deferred).
- Real transport contract tests requiring fixture environment variables (`XSH_NET_TEST_URL`,
  `XSH_NET_TEST_TLS_URL`, etc.) remain skipped as in the reference without those fixtures. The
  minimal HTTP/1.1 loopback client serves `net.start` over `net.listen` but does not implement
  redirects, connection pooling, or HTTPS.
- `net.download_at` rooted destination validation is minimal.
