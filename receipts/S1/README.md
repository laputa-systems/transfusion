# S1 — T04 shared value/host/IR contract and T05 real end-to-end slice (TRF-7, TRF-8)

Scope: **macOS arm64 only** (`aarch64-apple-darwin`, Darwin 27.3.0). Linux,
musl and ELF are unrun and unqualified. Production XSH is unchanged: the only
reference binaries executed are the pinned native Rust XSH/xsht builds at
`laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`. No BPOZ source
or harness file was copied. No case falls back to another interpreter.

## Inputs

| Input | Value |
| --- | --- |
| Reference `xsh` | 48,232,880 bytes, SHA-256 `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Reference `xsht` | 57,352,688 bytes, SHA-256 `8e283d2be24ab41e2c4bc2ed97039bfe984a869a0e83be0e69e8179a3eaecce7` |
| Reference directory | `.work/oracle/reference/src/target/aarch64-apple-darwin/verification` |
| Reference build receipt | `receipts/oracle/build/reference-build.json` SHA-256 `c359af5a1b74401121dfb24447846c2f87b1f6c5ecf431bdb7c13a318cbcab39` |
| Reference record | `apps/bxsh/compat/reference/reference-set.json` SHA-256 `fbc1c24e19f0301a1f32eb55a02e326ce74085b3f1b8c54832d69dc2d6f683e2` |
| Seed compiler | Blood `0.0.19 (#54f5e63e)` at `.work/seed-root/blood`, isolated store `.work/bxsh/store` |

Reference rebuild note: the pinned reference binaries were rebuilt from
`laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` with
`RUSTC_WRAPPER=""` on this host; the ambient Cargo `rustc-wrapper = kache`
produces a non-pinned `xsh-test-helper` digest (`165b2ac3…` instead of
`cfac5478…`). Commands, expected digests and the preflight warning are documented
in [`receipts/oracle/build/README.md`](../oracle/build/README.md).

## Build

The app build is not yet a Buildlib task; wiring it into `build.xsh` belongs
to T06. This pass synced `apps/bxsh` and `apps/bxsht` into the ignored lane
workspace `.work/bxsh/ws` and built with the locked seed compiler, offline and
against the isolated store:

```
.work/ck.sh
.work/bxsh/build.sh bxsh.main xsh
.work/bxsh/build.sh bxsht.main xsht
```

Both builds exited 0 (`ok: built bxsh.main`, `ok: built bxsht.main`). Recorded
in [`binary-digests.log`](binary-digests.log):

| Binary | Bytes | SHA-256 | Format |
| --- | ---: | --- | --- |
| `.work/bxsh/out/xsh` | 400,752 | `3932ff2bdd71a647b68e171638e9e736fbf6fdb0894c391352d05e58dbcdafc9` | Mach-O 64-bit arm64 |
| `.work/bxsh/out/xsht` | 467,073 | `af81d0cdf9018a3eca86eba702fa276d9c9f51633d9b427dfe5bc8245bff2e3c` | Mach-O 64-bit arm64 |

The candidate verification receipts record these exact digests.

## T04 contract and isolated ownership probes (TRF-7)

The shared contract is described in [`docs/architecture.md`](../../docs/architecture.md):
one `Program` arena of dense `u32` IDs for source, tokens, spans, AST, modules,
types, error families, functions, IR instructions and IR operands; an indexed
typed IR with an independent `verify_program` that runs before any evaluation;
one evaluator-owned refcounted `Store` with explicit `alias` and `destroy`;
and a `HostRegistry` registering Stdio, Fs read, Fs write and Env args.

Isolated probes live in `apps/bxsh/tests/ownership_tests.blood` and run through
the seed compiler's test gate. [`test-gate.log`](test-gate.log) records
`test bxsh --list` (11 named tests) and a fresh uncached run:

```
$ cd .work/bxsh/ws
$ BLOOD_COLOR=never BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$PWD/../tmp" \
    ../../seed-root/blood --db "$PWD/../store" test bxsh
ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0
rc=0
```

| Probe | Invariant demonstrated |
| --- | --- |
| `ownership_store_aliases_share_cell_identity_and_release_explicitly` | Aliased cell handles observe the same mutation; destroying one alias keeps the cell readable until the last release; `created == destroyed`, `live_count == 0`, zero double frees |
| `ownership_nested_results_options_keep_payloads_and_release_recursively` | Nested `Result`, `Option`, variant fields and error family identity survive partial release and release the full chain on destruction |
| `ownership_closures_retain_captured_environment_until_last_destroy` | A closure keeps aliases of its captures alive after outer handles are released, and releases them on its last destroy |
| `ownership_cycles_are_rejected_and_references_stay_acyclic` | `cell_set` rejects self and indirect cycles, counts rejections, and leaves existing payloads unchanged |
| `ownership_bounded_arena_growth_reuses_slots_and_child_regions` | 2,500 allocate/destroy cycles reuse slots and child regions; `arena_len <= 8`, `elem_capacity <= 4`, `max_live <= 8` |
| `ownership_destroy_reports_double_free_without_corrupting_store` | Double and out-of-range destroys return false and increment `double_frees`; unit destroy is a no-op |
| `ownership_host_registry_tracks_registered_services_and_env_args` | Four registered host services with per-service call accounting; `host_env_args` reads the substituted Env |
| `ownership_nested_host_calls_are_clean_and_observe_memory_fs` | Nested procedures calling each other and the Fs service through `MemFs` and `Stdio.Capture` finish clean with `host_calls == 3` |
| `ownership_error_unwind_and_trap_reclaim_store_cleanly` | `?` on a returned `Err` and a failed file read trap with exit 3, exact message, empty stdout and a clean store |
| `ownership_cancellation_and_resource_budgets_reclaim_and_bound` | Step budget, call depth and live-value budget cancel or trap with exit 3 and reclaim every value |
| `ownership_ir_is_verified_before_execution` | Mutated IR (`ir_op[0] = 250`) is rejected with `EVAL_INVALID_IR`, exit 4, zero steps and no output |

## T05 S1 witnesses (TRF-8)

Command, run from the worktree root:

```
python3 scripts/oracle.py verify \
  --reference-dir .work/oracle/reference/src/target/aarch64-apple-darwin/verification \
  --candidate-dir .work/bxsh/out \
  --reference-record apps/bxsh/compat/reference/reference-set.json \
  --build-record receipts/oracle/build/reference-build.json \
  --receipt-dir receipts/oracle/verify \
  --path-receipts-dir receipts/oracle/verify/path \
  --out receipts/oracle/verify.json
```

Result ([`oracle-verify.log`](oracle-verify.log)):

```
{"out": "receipts/oracle/verify.json", "pass": true, "problems": [], "verdicts": {"match": 7}}
```

`receipts/oracle/verify.json` records `scope: macos-arm64`, `pins.target:
6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`, `verdict_counts: {"match": 7}` and
`recorded_utc: 2026-12-23T21:30:24Z`. Every candidate receipt
(`receipts/oracle/verify/cases/candidate/<id>.json`) shows
`termination`, `stdout`, `stderr`, `fs`, `effects` and `sentinel` comparison
all true, empty sentinel invocations and `cleanup_ok: true`.

| Witness ID | Kind | Exit | Candidate stdout (bytes, SHA-256 prefix) | Candidate stderr | Fs SHA-256 prefix | Effects | Verdict |
| --- | --- | ---: | --- | --- | --- | ---: | --- |
| `s1-arithmetic` | xsh-file | 0 | 6, `fcf25fa4b97c954a` | empty | `71b3b5e0f845119b` | 0 | match |
| `s1-typed-function` | xsh-file | 0 | 12, `1a83c28ded74891b` | empty | `66c18f35eec60698` | 0 | match |
| `s1-module-import` | xsh-file | 0 | 3, `084c799cd551dd1d` | empty | `b65345d5a7dbcbf9` | 0 | match |
| `s1-result-error` | xsh-file | 0 | 22, `8b9d98f09f7d942a` | empty | `f8d258ac99ef14cd` | 0 | match |
| `s1-diagnostic-reject` | xsh-file | 2 | 0, empty | 136 bytes, `8185757d798337ed` | `03c27a4a4cb28968` | 0 | match |
| `s1-test-declaration` | xsht-test | 0 | 97, `db2e40663d362b42` | empty | `596a03266ca63efb` | 0 | match |
| `s1-host-service` | xsh-file | 0 | 30, `4f1b82f89bc415e3` | empty | `91b00b744f060974` | 2 | match |

`s1-host-service` created `input.txt` (mode `0644`, 8 bytes, SHA-256
`d4e4877bac978b7952f0d544fc52ebff5411d351d129f1f056fa43f11da9af2b`) and
`output.txt` (mode `0600`, 18 bytes, SHA-256
`f1d0aa3501ffe3758940762a8eb9f8fcbd555f085ee9078bddf12d02b17ad641`), byte
identical to the recorded reference.

Both binaries were produced by the BXSH source and pipeline (`load -> check ->
lower -> verify_program -> eval_program`). Candidate path-selection receipts
(`receipts/oracle/verify/path/path-selection-candidate.json`) record the
sentinel-first PATH layout with these exact binary digests.

The same `verify` invocation reran the reference binaries into
`receipts/oracle/verify/cases/reference/` to produce the paired comparison.
Six of the seven reference observations are byte-identical to the committed
`HEAD` receipts. `s1-test-declaration` raw stdout includes a per-run elapsed
token: observed `3ms` in the committed
`receipts/oracle/cases/reference/s1-test-declaration.json` (117 bytes, stdout
SHA-256 `9eebbf7f53b8755e01c0270664e1a7e0dc70f2f8784144ed762c2d5283726213`) and
`1ms` in the fresh stage4 replay (117 bytes, SHA-256
`cb9c5fba77f8ba01a19dfccb010ccf699905aa75e3d6b96c6f183b4530947a1a`). The
documented `xsht-test` report normalization drops that token; normalized stdout
SHA-256 `db2e40663d362b426320637f618bce5cffd86477792333f33c23034d010d9bf8` is
the comparison key, and drift is gated on `stable_sha256`
`499632c393333d2456380c482361d0c111402287507f70a93331fb9d98262251`, which is
equal in both. `raw_sha256` in `apps/bxsh/compat/reference/reference-set.json`
is informational for `xsht-test` cases. The normalized comparison is a match
and stable reference outcome hashes are unchanged.

Canonical stage4 replay (T06 review follow-up F2): the canonical `apps/build`
stage4 binaries (`xsh` 384,192 B
`9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de`; `xsht`
450,577 B `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1`)
were replayed through `oracle.py verify` and matched 7/7 (`pass: true`). The
sanitized summary, paired reference/candidate case receipts, path-selection
receipts, case table, log and review-vs-staged digest check are staged in
[`receipts/T06/oracle-verify-stage4/`](../T06/oracle-verify-stage4/) and
referenced from [`receipts/T06/README.md`](../T06/README.md).

## Gaps and limits

- This is the S1 slice only. Constructs outside the slice (floats, closures
  from parsed source, mutable containers from source, process/network
  services, the wider standard library) are not implemented. Checker-level
  rejection is not parity.
- Evaluator-level unsupported operations return `EVAL_UNSUPPORTED`, exit 4
  and a message prefixed `bxsh.unsupported`; none of the seven S1 witnesses
  trigger that path.
- `xsht` supports `--exact-id` selection and `tests/` discovery and prints the
  normalized report lines without a `running N tests` header or timings. Only
  the documented `xsht-test` normalization is applied; raw bytes stay in each
  receipt.
- The full T03b inventory (sweep, check-only, native test bodies) was not run
  against BXSH; this receipt claims the seven S1 witnesses only, on macOS
  arm64.
- `build.xsh` does not expose an app build task yet; the isolated build used
  the locked seed compiler directly. Reproducible Buildlib wiring and the
  independent T06 review remain open.
