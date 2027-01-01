# Linux x86-64 readiness (TRF-45 on Linux), 2027-01-01

Host: Linux 6.18.44 x86_64 virtual machine, Ubuntu 24.04.5, 4 CPUs (Intel Xeon 2.10 GHz),
15 GB of memory plus 16 GB of swap. clang 18.1.3, GNU ld 2.42, glibc 2.39-0ubuntu8.13,
musl 1.2.4-2, util-linux 2.39.3. The kernel has no IPv6.

## Compiler chain

`sh scripts/bootstrap-chain.sh dev-apps-build` from the locked v0.0.29 seed
(`locks/blood-linux-x86_64.json`) took 4,046 s. Every step exited 0: seed-extract, closure-ws,
load, stage1-build, stage1-check, stage1-std-store, stage2-gate, stage2-check,
stage2-check-fresh, stage3-build, stage3-std-store, stage4-build, reproduce.

stage3 and stage4 are the same 49,807,280 bytes, sha256
`afb354bbb54ab27fcdd3cd7aca7dcae16f943813fdbc06d5f665fbdaefc6ecc3`. The step that seals the
development store refused, as it should: no Linux digests were recorded yet. They are now in
`scripts/bootstrap-linux.sh`, from this one run. A second full run still has to reproduce them.

## BXSH

`xsh` and `xsht` were built with that stage4 as static `x86_64-unknown-linux-musl` programs.

- Owned tests: 477 selected, all pass. The first run on Linux had 15 failures. Two causes were
  defects (a symbolic link to a program was refused as not executable, on macOS too; reads of
  macOS-only programs); the others were tests that asserted macOS signal numbers, error
  numbers or names, and now assert each host's own.
- `bxsh.runtime_methods_read_prefix_is_bounded`: passes.
- `tests/xsh/stdlib/path_read_prefix.xsh` of epoch `xsh-252324ac`: 6 of 6 match the reference.
- The sources also still compile to LLVM IR for `aarch64-apple-darwin`; nothing was run on macOS.

Known difference: `system.long_double_precision()` answers 53 because BXSH computes with a
64-bit float. The reference answers 64 on this host (x87).

## Confinement and limits

`scripts/confine-linux.sh` runs a command as uid 1000 with every mount read-only except its work
roots, a private /tmp and loopback as the only network. Checked by hand: writes to /etc, to the
repository and to the shared folder fail; the work root and loopback work; outside addresses do
not. Memory cap control: a program allocating without end was stopped at a 512 MB limit in under
a second, and a small program under the same limit finished normally.
