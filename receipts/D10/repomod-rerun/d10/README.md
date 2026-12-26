# D10 ci_filter qualification rerun on main f0ff3609 (macOS arm64)

## Scope

- Host and target: macOS arm64 only. Linux, musl and ELF are unrun and
  unqualified.
- Additive rerun of the unchanged TRF-30 `ci_filter` qualification from
  [`../../run_qualification.py`](../../run_qualification.py) with current main
  binaries built on base `origin/main`
  `f0ff3609fc8b867b24331cc6cbd5ee80b9a19299` (dev-store identity
  `5e9418e7aad93f581ccfa2e62e9f1ac3c62b936e1dc39af84679fa0d7eeedb1c`,
  HIT).
- Fixtures are the unchanged [`../../fixtures/`](../../fixtures): `ci_filter.xsh`
  23,184 B `c7491b85…77038`, `example-table.txt` 1,128 B `121fe9d3…b54e`,
  `TODO.md` 7,956 B `09d386ee…726c`.

## Binaries

| Role | Bytes | SHA-256 |
| --- | ---: | --- |
| Reference `xsh` (`<reference-xsh>`) | 48,232,880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Candidate `xsh` (`<candidate-xsh>`) | 1,763,616 | `12d8193fc770f0c87ada9fc7e169cd1650494abd93f0e8955683ecc6c3a1951f` |
| Candidate `xsht` (`<candidate-xsht>`) | 2,028,449 | `ea0d30054b09306d80f33e4e34dca2d8829af6e486a05fce2b0b82f5fcf08f0d` |

`run_qualification.py` is a copy of `../../run_qualification.py`; the complete
difference is [`runner.diff`](runner.diff): the three candidate digest and size
pins, the ticket label, and the docstring first line. Fixtures, reference pin,
sandbox profile, cases, expected streams, controls and verdict logic are
unchanged. The TRF-30 runner and receipts were not edited.

## Command and result

```sh
python3 receipts/D10/repomod-rerun/d10/run_qualification.py \
  --candidate-xsh .work/bin/xsh --candidate-xsht .work/bin/xsht \
  --reference-xsh .work/bin/ref-xsh \
  --fixtures receipts/D10/fixtures \
  --out receipts/D10/repomod-rerun/d10/runs \
  --summary receipts/D10/repomod-rerun/d10/summary.json \
  --controls-out receipts/D10/repomod-rerun/d10/negative-controls.json \
  --controls-evidence receipts/D10/repomod-rerun/d10/negative-controls \
  --scratch .work/tmp/d10-repomod-rerun
```

Runner exit status `0`; verdict from [`summary.json`](summary.json):
`qualification_pass: true`, `required_cases_pass: true`,
`supplementary_cases_pass: true`, `failed_cases: []`,
`controls_red_as_required: true`.

| Case | Role | Exit | stdout B / SHA-256 | stderr B / SHA-256 | Pass |
| --- | --- | ---: | --- | --- | --- |
| `paths` | candidate | 0 | 33 / `91c372e27bed373d51ea6eb566a49349312e0acf46dc29a17d880ed92e6a2d52` | 0 / `e3b0c442…7b855` | yes |
| `paths` | reference | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | yes |
| `aggregate` (failure needs) | candidate | 1 | 0 / `e3b0c442…7b855` | 26 / `c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a` | yes |
| `aggregate` | reference | 1 | 0 / `e3b0c442…7b855` | 26 / `c4ffc003…7927a` | yes |
| `aggregate-success` | candidate | 0 | 0 / `e3b0c442…7b855` | 0 / `e3b0c442…7b855` | yes |
| `aggregate-success` | reference | 0 | 0 / `e3b0c442…7b855` | 0 / `e3b0c442…7b855` | yes |
| `paths-absolute-table` (supplementary) | candidate | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | yes |
| `paths-absolute-table` | reference | 0 | 33 / `91c372e2…a2d52` | 0 / `e3b0c442…7b855` | yes |

All negative controls remain red as required: mutated fixture byte changes
output to `code=true\ngroups={"code":true}\n` and is equal in both roles; the
five argv probes fail closed or match the compatible separator-omitted case;
sentinel PATH has all interpreter names absent and bare `xsh` exits 127;
tripwire PATH logs zero invocations while the candidate output matches
baseline; sandbox write outside the cell and outbound network connect are
denied. Full records are in [`negative-controls.json`](negative-controls.json)
and `negative-controls/`.

Deferred and unqualified: Linux, musl and ELF; Buildlib modes outside the
pinned `ci_filter` contract.
