# TRF-41 — repeated-build reconfirmation of the dev-store isolation fix

Ticket: TRF-41 (P1). Fix landed in `c349798` ("copy sealed std-store before dev
builds"). This receipt revalidates that fix with repeated warm builds on macOS
arm64 and closes the ticket.

## What was reconfirmed

Chief of Staff asked for the 15-second warm-build result to be reconfirmed with
repeated builds before TRF-41 is closed. All runs below use the committed fix on
main and the single sealed shared dev-store entry:

    identity c580e06dc39b6550c04071477f3f0db493c24fd50b55a7bf7194e15fa868c770

Environment for every run:

    XDG_CACHE_HOME=<WT>/.work/cache HOME=<WT>/.work/home TMPDIR=<WT>/.work/tmp BLOOD_COLOR=never

## Repeated warm builds

Five consecutive `sh scripts/bootstrap-chain.sh dev-apps-build` invocations, each
followed by `sh scripts/bootstrap-chain.sh dev-store-check` and a writability scan
of the sealed entry and of the per-worktree std-store pack copies. Raw logs are in
[`runs/`](runs/); the table is [`runs/summary.tsv`](runs/summary.tsv).

| run | rc | elapsed s | xsh sha256 | xsht sha256 | entry verify | writable sealed files | writable std-copy packs | HIT | std-copy | post-build-verify |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 27 | 9eac94fb…31de | 8fbf4a75…f96e | OK | 0 | 0 | yes | yes | yes |
| 2 | 0 | 23 | 9eac94fb…31de | 8fbf4a75…f96e | OK | 0 | 0 | yes | yes | yes |
| 3 | 0 | 17 | 9eac94fb…31de | 8fbf4a75…f96e | OK | 0 | 0 | yes | yes | yes |
| 4 | 0 | 17 | 9eac94fb…31de | 8fbf4a75…f96e | OK | 0 | 0 | yes | yes | yes |
| 5 | 0 | 20 | 9eac94fb…31de | 8fbf4a75…f96e | OK | 0 | 0 | yes | yes | yes |

- Full digests are in `runs/summary.tsv`: `xsh` is
  `9eac94fbcdc142d810e1fa30167bacb184410570d85be2e22a1453992bfe31de` and `xsht` is
  `8fbf4a7560568bb7d3101de6af82ba07d2d143b9c44425eb87c6070a7f5f96e1`, byte-identical to
  the canonical T06 chain output on every run.
- Every run took the verified store HIT, copied the sealed std-store into the
  per-worktree `dev-std-store` before building, and re-verified the sealed shared
  store after the build (`post-build-verify OK`). The sealed entry stayed
  read-only and unmodified (0 writable files), and Blood's compiler cache did not
  modify the per-worktree copies either (0 writable `.pack` files).
- Timings are wall clock of `dev-apps-build` (integer seconds) including both app
  builds, with campaign lanes active on the shared host. Versus the recorded
  965 s cold chain they are 36–57× faster, and the previously reported 15 s warm
  build is consistent.

## Tamper and negative controls

Seven controls on a disposable copy of the sealed entry
([`controls.log`](controls.log), script
[`trf41-controls.sh`](trf41-controls.sh)), each run through
`dev-store-check` with `TRANSFUSION_DEV_STORE` pointing at the copy:

| control | expected | observed |
|---|---|---|
| 1 pristine copy | accept | rc=0 OK |
| 2 `chmod u+w` on `intern.pack` | reject (store entry is writable) | rc=1 REJECT |
| 3 read-only mode restored | accept | rc=0 OK |
| 4 content tamper (append one byte) | reject (std-store manifest sha256 mismatch) | rc=1 REJECT |
| 5 content restored | accept | rc=0 OK |
| 6 symlinked entry directory | reject (entry directory is missing or a symlink) | rc=1 REJECT |
| 7 restored entry | accept | rc=0 OK |

The real shared entry and the per-worktree `dev-std-store` were never modified by
the controls.

## Reproduce

```sh
sh receipts/TRF-41/trf41-repeated-warm-builds.sh   # 5 warm builds + dev-store-check
sh receipts/TRF-41/trf41-controls.sh               # 7 tamper controls
```

Both scripts rewrite `runs/summary.tsv` / `controls.log` in place; paths in
logged output are sanitized to `<WT>` and `<HOME>`.

## Outcome

The shared-store isolation fix holds across repeated builds: warm build HIT with
identical output digests, no write into the sealed shared store, and every tamper
control rejected. TRF-41 is closed.
