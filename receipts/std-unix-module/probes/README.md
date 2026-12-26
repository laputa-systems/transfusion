# Reference probes — unix.* and path.*

Scope: macOS arm64 only (Darwin 27.3.0 arm64). Reference binary:
`<MAIN>/.work/ref/xsh`, SHA-256
`8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`.
Candidate binary: `<WT>/.work/chain/out/xsh`, SHA-256
`10046f9804d42d6a2dc9503de4be25eabb0777f9e6855e58e79fef9bb5cc8447`.

Each probe writes only under `<cwd>/.probe-unix-path`; remove that directory
between runs. Both binaries produced byte-identical stdout/stderr (empty
stderr, exit 0) for both probes.

- `module_probe.xsh`: `unix.id()` identity/group fields, `unix.cpu_features()`,
  and `path.absolute` relative/absolute/root/double-slash/empty inputs.
- `fd_pty_probe.xsh`: `open_fd`, `read_fd`, `duplicate_fd`, `close_fd`,
  `seek_fd`, `poll_fd`, `redirect_fd` (append and `exact_create_mode`),
  `write_fd`, `set_fd_flags`, `notify_ready`, `notify_close`, `open_pty`,
  `set_window_size`, `window_size`, `isatty`, plus 22 negative-control error
  kinds via `test.error_kind` (printed `neg-ok` only when every error kind
  matched).

Commands:

```sh
rm -rf .probe-unix-path
<MAIN>/.work/ref/xsh <WT>/receipts/std-unix-module/probes/module_probe.xsh
<WT>/.work/chain/out/xsh <WT>/receipts/std-unix-module/probes/module_probe.xsh
rm -rf .probe-unix-path
<MAIN>/.work/ref/xsh <WT>/receipts/std-unix-module/probes/fd_pty_probe.xsh
<WT>/.work/chain/out/xsh <WT>/receipts/std-unix-module/probes/fd_pty_probe.xsh
```

Observed reference identity values on the probe host (also matched by the
candidate in an earlier verbose probe): `uid=502 euid=502 gid=20 egid=20`;
16 `supplementary` gids in kernel order `20,12,61,79,80,81,33,98,100,204,250,395,398,400,701,702`;
16 sorted `groups` records `12:everyone … 702:com.apple.sharepoint.group.2`;
`cpu_features` = `asimd,vmull`. `redirect_fd` with `exact_create_mode` on an
existing `0640` file appended without changing its `0640` mode (reference
`metadata().mode % 512 == 416`; candidate's pre-existing `Path.metadata()` lacks
`mode`, so mode preservation is reference-verified here and not asserted in
the Blood test).
