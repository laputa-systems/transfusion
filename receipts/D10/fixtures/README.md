# D10 fixture copy (unchanged Buildlib ci_filter assets)

These files are unmodified Buildlib sources, committed so the qualification in
[`../README.md`](../README.md) is reproducible from this repository alone.

| File | Bytes | Lines | SHA-256 | Buildlib path (commit `d144c814190ae21bed6c5e24176218b451284cbd`) |
| --- | ---: | ---: | --- | --- |
| `ci_filter.xsh` | 23,184 | 587 | `c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038` | `src/buildlib/xsh/ci_filter.xsh` |
| `example-table.txt` | 1,128 | 21 | `121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e` | `ci-filter/example-table.txt` |
| `TODO.md` | 7,956 | 81 | `09d386ee113de5cc71145e603f40d36abc54e851a1670efd3686d198983e726c` | `TODO.md` |

## Origins and pins

- Repository: `laputa-systems/buildlib`, Apache License 2.0 (the repository
  `LICENSE` at the same commit is the Apache License 2.0; the files are copied
  unmodified with this provenance note).
- The three files match `d144c814190ae21bed6c5e24176218b451284cbd` byte for byte
  (`git show d144c814:<path>` digests above). They were staged by the captain in
  the main checkout's disposable `.work/d10/` tree and copied here unchanged.
- BPOZ `zxsh-fleet.py` pins, recorded for traceability:
  `STUFF = 3bc0b34cddd332c4b0ceaaaa334e0fff2b743068`,
  `BUILDLIB = 57aabfcf3b933e810193cf271f84a95f17e5ae0f`,
  `RUST = 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8`.
- `ci_filter.xsh` and `example-table.txt` are byte-identical at `BUILDLIB`
  `57aabfcf` and at `d144c814` (and at later commits), so the fixture is valid
  for either Buildlib checkout.
- `TODO.md` at `BUILDLIB` `57aabfcf` is a different file
  (`7319a2c8563b04cb21daef36bc5f69d0c946b9c93e9adb368f128d9bc440bbdb`, 7,284 B)
  than the copied `d144c814`/`da12074e` bytes. The `paths` and `aggregate`
  modes are unaffected: `paths` never opens `TODO.md`, it only matches the
  changed-path string `TODO.md` against the table rules (the rule
  `TODO.md -` gives `NoGroup`, so `code=false`).

## Paths-mode argument resolution

The pinned contract (`fleet-pinned.py` `workload('paths')`) runs, with the
repository checkout as cwd:

```
xsh <buildlib>/src/buildlib/xsh/ci_filter.xsh -- paths <buildlib>/ci-filter/example-table.txt TODO.md
```

The table argument is an absolute path into the staged Buildlib tree; the
changed path is the repository-relative string `TODO.md`, which is matched
against the table's globs and is not read from disk. In the isolated sandbox
the three files sit in the sandbox cwd, so:

- the required run passes the table relative to cwd:
  `xsh ci_filter.xsh -- paths example-table.txt TODO.md`;
- the supplementary `paths-absolute-table` run passes the sandbox-absolute
  table path and `TODO.md`, mirroring the fleet shape.

Both runs produce identical bytes (see `../summary.json`).
