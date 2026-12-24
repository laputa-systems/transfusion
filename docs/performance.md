# Performance baseline (P10, macOS arm64)

Bounded benchmark baseline comparing the Blood-native `bxsh` binaries
(`out/xsh`, `out/xsht`) against the pinned Rust XSH reference at
`laputa-systems/xsh@6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`.
This is a baseline and attribution report, not an optimization or release claim.
Scope is macOS arm64 (`aarch64-apple-darwin`) only; no Linux, musl or ELF
qualification is claimed.

## How to rerun

From the worktree root (build the candidate through the shared verified dev store,
and have the digest-verified reference `xsh`/`xsht` in `.work/ref`; binaries are
never committed):

```sh
export XDG_CACHE_HOME=<MAIN>/.work/cache
export HOME="$PWD/.work/home" TMPDIR="$PWD/.work/tmp" BLOOD_COLOR=never
mkdir -p .work/home .work/tmp
sh bootstrap/buildlib-tasks build.xsh run apps/build
python3 benchmarks/run.py run --pairs 9 --timeout 30
python3 benchmarks/run.py verify --summary receipts/P10/summary.json --check-binaries
python3 benchmarks/selfcheck.py
```

`benchmarks/run.py` is deterministic Python 3 stdlib (no third-party packages).
It runs 9 alternating A/B pairs per cell and mode (18 samples, candidate/reference
order alternates), in isolated scratch directories under `.work/p10-bench/<run-id>/`.
Each sample gets its own child process with a bounded timeout, a minimal
environment (`PATH`, `LANG=C`, `LC_ALL=C`, `TZ=UTC`, `BLOOD_COLOR=never`), and a
fresh or warmed `HOME`/`TMPDIR` depending on mode. `warm` primes the reference
prepared cache and reuses the same work path and `HOME`; `cold` uses a fresh
`HOME`/`TMPDIR` per sample. No OS page-cache drop or CPU pinning is performed.

Measured per sample: monotonic wall time (ns), child user+sys CPU time and peak
RSS from `wait4` `rusage`, exit code/timeout, stdout/stderr bytes and SHA-256,
artifact bytes/SHA-256, and isolated home cache file count. p50/p95 use
nearest-rank (`ceil(p/100*n)-1`) over the sorted samples. Raw rows, per-role
distributions, binary and workload digests are in `receipts/P10/summary.json`
and `receipts/P10/raw/*.jsonl`.

## Recorded host and caveat

- Host: macOS 27.3 (build 26C62), Darwin 27.3.0, arm64, Apple M5 Max, 18 logical
  CPUs, 51,539,607,552 bytes RAM, Python 3.9.6.
- Load average during the recorded run: start `12.96/17.38/22.93`, end
  `12.17/16.99/22.69` (1/5/15-minute). No pinning and no page-cache purge.
- These numbers are conditional on that shared, loaded host. Prefer the CPU and
  RSS ratios; wall time is noisy under background load and must not be read as a
  stable performance claim or compared across hosts/runs.
- Candidate binaries: `xsh` 384,192 bytes `9eac94fb…31de`, `xsht` 450,577 bytes
  `8fbf4a75…f96e1` (match the T06 canonical digests). Reference binaries:
  `xsh` 48,232,880 bytes `8e73634a…352c`, `xsht` 57,352,688 bytes
  `8e283d2b…cce7`. Shared dev-store entry
  `<MAIN>/.work/cache/devbuild/entries/bc3c0269…1c7` was a `HIT`
  (`stage4` SHA-256 `fc7812ca…5435`).

## Current baseline (9 pairs per cell/mode; p50 values)

| cell | mode | candidate wall | candidate CPU | candidate RSS | reference wall | reference CPU | reference RSS | CPU ratio | RSS ratio |
|---|---|---|---|---|---|---|---|---|---|
| xsh-trivial (1-line pure) | cold | 17.90 ms | 1.94 ms | 1.94 MiB | 26.66 ms | 8.85 ms | 17.98 MiB | 0.219 | 0.108 |
| xsh-trivial | warm | 16.06 ms | 1.99 ms | 1.94 MiB | 25.04 ms | 6.11 ms | 9.73 MiB | 0.327 | 0.199 |
| xsh-small (arithmetic/functions) | cold | 16.44 ms | 2.00 ms | 1.98 MiB | 25.26 ms | 8.78 ms | 19.89 MiB | 0.228 | 0.100 |
| xsh-small | warm | 21.55 ms | 1.99 ms | 1.97 MiB | 22.45 ms | 6.37 ms | 11.20 MiB | 0.313 | 0.176 |
| xsh-medium (modules/Result/error) | cold | 17.97 ms | 2.26 ms | 2.08 MiB | 26.76 ms | 10.57 ms | 23.25 MiB | 0.214 | 0.089 |
| xsh-medium | warm | 17.53 ms | 2.21 ms | 2.08 MiB | 22.63 ms | 6.98 ms | 14.27 MiB | 0.317 | 0.146 |
| xsh-fs-tree (fs read/write) | cold | 15.70 ms | 2.37 ms | 2.02 MiB | 27.15 ms | 9.87 ms | 22.22 MiB | 0.240 | 0.091 |
| xsh-fs-tree | warm | 16.70 ms | 2.41 ms | 2.00 MiB | 24.81 ms | 7.70 ms | 16.81 MiB | 0.313 | 0.119 |
| xsht-test (one test) | cold | 19.32 ms | 2.50 ms | 2.05 MiB | 33.28 ms | 11.57 ms | 21.80 MiB | 0.216 | 0.094 |
| xsht-test | warm | 20.60 ms | 2.21 ms | 2.06 MiB | 36.54 ms | 11.57 ms | 21.78 MiB | 0.191 | 0.095 |

Excluded from speed ratios: `xsh-help` (candidate refuses `--help` with exit 2
and `err[load.file-not-found]`; reference prints help) and
`xsht-test-list-json` (candidate ignores `--list-json` and prints test output;
reference emits a JSON array). `xsht-test` is included, but note stdout differs
(reference adds a running header/per-test timing). Full p50/p95 tables,
including excluded cells, are in `receipts/P10/README.md`.

## Stage attribution and known gaps

`bxsh` has no stage-timing hook, so no true per-stage split is claimed. The
harness estimates startup vs script-size cost by running deterministic warm
scripts with 0, 8, 32, 128 and 512 pure function definitions and fitting a
least-squares line (`ns = intercept + slope * defs`) over p50s. On the candidate
CPU fit the intercept is 2.009 ms and slope 1,593 ns/def (R² 0.968); the
reference CPU fit is 6.261 ms and 4,425 ns/def (R² 0.961). This conflates lex,
parse, check, lower, verify and registration; it is labeled an estimate, not a
stage breakdown. Wall fits are noisy (candidate R² 0.426). Adding a lane-local
`p10` stage-timing hook in bxsh is a recommendation for X10.

Other gaps: allocation counts are not measured (no portable stdlib allocator
counter; peak RSS is recorded instead); build/check timing, large import graphs,
process pipelines, codecs, and unchanged Buildlib/Repomod operations are not in
this bounded slice; ZXSH at the roadmap pin
`joshuarli/big-pile-of-zig@3e795e6a627c17e33281a61492c70d92f6bedb00` was not
available offline and is recorded as unavailable, not claimed. See
`receipts/P10/README.md` for full evidence, cache-disabled comparison and
verifier negative-control output.
