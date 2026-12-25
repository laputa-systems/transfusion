<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bproc" height="56">
</picture>

`ps`, `ss`, `lsof`, `free`, `kill`, `pgrep`, `pkill`, `uptime`, `top`, `mount` and `umount` for Linux, written in [Blood](https://blood-lang.org) as one small program. The same output as Debian 13's own; forms it doesn't know go to them.

## How much faster

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" alt="List 10,000 processes: bproc 37 ms, busybox 121 ms, toybox 250 ms, ps 252 ms, procs 788 ms. Who listens on port 3000?: bproc 2.1 ms, fuser 5.7 ms, lsof 14 ms, ss 14 ms, lsfd 16 ms. Search 10,000 command lines: bproc 23 ms, toybox 154 ms, pgrep 267 ms, uutils 429 ms. Look up one of 10,000 processes: bproc 0.6 ms, toybox 100 ms, ps 221 ms, uutils 353 ms. List 200 connections: toybox 2.1 ms, busybox 2.3 ms, bproc 6.7 ms, ss 15 ms. List 10,000 on one core: busybox 120 ms, bproc 161 ms, ps 252 ms, toybox 253 ms, procs 804 ms." width="760">
</picture>

Fastest in 27 of 34 tests, tied in 5, behind in 2. In both the rival shows less: BusyBox's `ps aux` on one core has fewer columns, and toybox's list of connections leaves out sockets that are only bound. [All numbers](docs/numbers.md)

## Build

```sh
./build.sh                        # needs Blood 0.0.22, clang 16 or newer, lld and musl-tools
ln -s "$PWD/bproc" ~/bin/ps       # start it through a link with the tool's name
```

Leave the originals installed.

[In detail](docs/guide.md)

## License

[MIT](LICENSE). It was written from the manuals and by watching the originals run, see [ORIGINS.md](ORIGINS.md). The binary also contains Blood's runtime and musl, see [THIRD-PARTY.md](THIRD-PARTY.md).
