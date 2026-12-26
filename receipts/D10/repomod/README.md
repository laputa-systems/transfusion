# D10 unchanged Repomod workloads (macOS arm64)

## Scope

- Host/target: macOS arm64 (`Darwin arm64`, macOS 27.3, kernel 27.3.0, Apple
  clang 21.0.0) only. Linux, musl and ELF are unrun and unqualified.
- Lane `lane/d10-v22-repomod` on base main
  `93e509571d0e41069d6feadac6bc26764996b55f`; candidate binary is the current
  main `xsh` rebuilt in this lane (see [`../v0.0.22-replay/README.md`](../v0.0.22-replay/README.md)).
- Workloads: the unchanged Repomod cases from the pinned BPOZ
  `fleet-pinned.py` `workload()`/`REPOMOD`/`comparable()` contract, run
  reference-first then candidate in isolated macOS `sandbox-exec` cells:
  required `workflows` (`rule workflows`) and `languages` (`rule check
  --rule language-tags`), plus the optional `substitute`, `missing` and
  `titles` cases. The Stuff script was never edited or special-cased.
- No `apps/`, `libs/`, `scripts/`, `locks/`, `provenance/`, `upstream/`,
  `TODO.md`, `docs/` or existing TRF-30 `receipts/D10/` file was changed.

## Pinned inputs and staging

Both pinned commits exist in local clean clones; the trees were exported
offline with `git archive` (the same mechanism as `fleet-pinned.py:stage`)
into disposable `<WT>/.work/tmp/repomod/source/{stuff,buildlib}`:

```sh
git -C <STUFF-REPO> rev-parse 3bc0b34cddd332c4b0ceaaaa334e0fff2b743068^{tree}
git -C <STUFF-REPO> archive --format=tar 3bc0b34cddd332c4b0ceaaaa334e0fff2b743068 \
  > .work/tmp/repomod/stuff.tar
mkdir -p .work/tmp/repomod/source/stuff
tar -xf .work/tmp/repomod/stuff.tar -C .work/tmp/repomod/source/stuff

git -C <BUILDLIB-REPO> rev-parse 57aabfcf3b933e810193cf271f84a95f17e5ae0f^{tree}
git -C <BUILDLIB-REPO> archive --format=tar 57aabfcf3b933e810193cf271f84a95f17e5ae0f \
  > .work/tmp/repomod/buildlib.tar
mkdir -p .work/tmp/repomod/source/buildlib
tar -xf .work/tmp/repomod/buildlib.tar -C .work/tmp/repomod/source/buildlib
```

| Input | Commit / tree | Archive / staged digest |
| --- | --- | --- |
| Stuff (`STUFF = 3bc0b34c`) | commit `3bc0b34cddd332c4b0ceaaaa334e0fff2b743068`, tree `0fa09940374ba0ecc2d2bf91df28c196f617f378` | tar 1,945 files, sha256 `0edcfdf576c2a78d36c29b2c5449997f54ae106b65ba2ccb2a41d7b1b59d50a5`; staged manifest sha256 `37800bc91a22b68d9038a0f52798743827497cd09070eea7c620f06d91df56b2` |
| Buildlib (`BUILDLIB = 57aabfcf`) | commit `57aabfcf3b933e810193cf271f84a95f17e5ae0f`, tree `3a477b02c2089cb18ddf8ab7a2ff73fa7a7896a3` | tar 512 files, sha256 `3318e3f8bbfff0dc153d3b7c443db5d6f0b7eda9058569150d1a91214f6b622e`; staged manifest sha256 `20a6986945a266ee81c8a9f6747223f760d132fc6f49d7b5d7658b6ae86d5a8d` |

Staged manifest digest is sha256 over sorted
`<relative-path>\0<file-sha256>\n` lines for all regular files. Verified at
the pins:

- Stuff subtree file counts: `xsh/repomod` 412, `xsh/fleet` 25, `xsh/ci` 10.
- `xsh/repomod/cli.xsh`: 36,169 B, sha256
  `34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4`.
- `fleet/catalog.toml`: 46,748 B, sha256
  `2daf0d2344b2fd1185a981cd8968cf31390d8a87c7627a0c3283ff63f4ea00b6`.
- `fleet/policy/owned-substitutes.toml`: 33,023 B, sha256
  `8f4ef7f32c4c4a142a75198918eb957c8007434ce5ba02bce777dd8e7ffb252e`.
- Buildlib has all 11 expected action files present
  (`.github/workflows/{ci,lint,release,setup}.yml` and
  `{ci-filter,forge-restore,forge-save,kache-restore,kache-save,release-gate,setup}/action.yml`).
- `stuff/xsht-config.ini` has `module_path = xsh`; module imports resolve
  from `<stuff>/xsh` and `<stuff>/xsh/repomod`.

## Binaries

| Role | Placeholder | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Reference pinned Rust XSH (`6aa5a740`) | `<reference-xsh>` | 48,232,880 | `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c` |
| Candidate current-main `xsh` (v0.0.22) | `<candidate-xsh>` | 1,233,280 | `bec7121f299646f9f7b4312efea891d1e82b481eb311ea3cd529408b3210ec8b` |

Both are native arm64 Mach-O binaries (candidate digests identical to the
v0.0.22 replay binaries; see [`../v0.0.22-replay/native-artifacts.txt`](../v0.0.22-replay/native-artifacts.txt)).

## Cell setup and confinement

`run_repomod.py` (in this directory) creates a fresh cell per case/role under
`<scratch>/cells/<case>/<role>/root` with `work`, `home`, `tmp` and `path`
directories, copies nothing into `work` (the operation cwd stays empty), and
runs:

```
/usr/bin/sandbox-exec -f <case-dir>/sandbox.sb <binary> <argv>
env: PATH=/usr/local/bin:/usr/bin:/bin HOME=<sandbox>/home TMPDIR=<sandbox>/tmp
     LC_ALL=C.UTF-8 REPOMOD_CATALOG=<stuff>/fleet/catalog.toml
cwd: <sandbox>/work
stdin: exact bytes (below), timeout 120 s
```

- Sandbox profile is identical to D10: sha256
  `90d4367def13dc2f43822350ab8c0c3995f288efc00e737b7937616b6b935cdb`
  (`(allow default)`, `(deny network*)`, `(deny file-write*)`, writes allowed
  only under `<sandbox>` plus `/dev/null`, `/dev/tty`, `/dev/dtracehelper`,
  `/dev/ptmx`, `/dev/ttys*`). Network is denied; reads of the staged trees
  are read-only outside the cell.
- `PATH` is the `fleet-pinned.py` harness value
  `/usr/local/bin:/usr/bin:/bin` because the `languages` rule's `ignored()`
  helper invokes `git`. The path probe recorded in `summary.json` resolves
  `xsh`, `zxsh`, `blood`, `rustc` and `cargo` to `null` (none present in
  those directories), and the binary under test is executed directly by
  absolute path. No interpreter fallback is reachable or used.
- `HOME` and `TMPDIR` are separate from the operation cwd (as in D10) so the
  operation cwd filesystem digest stays meaningful; the reference's prepared
  cache therefore lands under `$HOME/Library/Caches/xsh/prepared`, outside
  the cwd. `summary.json` records both the work-tree and whole-sandbox
  before/after digests and changes.

Commands run:

```sh
python3 receipts/D10/repomod/run_repomod.py \
  --reference-xsh .work/bin/ref-xsh --candidate-xsh .work/bin/xsh \
  --stuff .work/tmp/repomod/source/stuff \
  --buildlib .work/tmp/repomod/source/buildlib \
  --out receipts/D10/repomod --summary receipts/D10/repomod/summary.json \
  --scratch .work/tmp/repomod-run
```

Runner exit status: `0`; `verdict` in [`summary.json`](summary.json):
`reference_all_expected: true`, `reference_failed_cases: []`,
`candidate_matches_reference_cases: []`, `candidate_failed_cases:
[workflows, languages, substitute, missing, titles]`.

## Workload inputs and reference results

Inputs follow `fleet-pinned.py` exactly (section names as in `workload()`):

- `workflows`: argv `rule workflows`; stdin 212 B
  `{"operation": "files", "checkout": "<buildlib>", "repository": "laputa-systems/buildlib", "fork": false, "changed": []}`
  (Python `json.dumps` of the `workload()` request; raw sha256
  `b8d54ebe4e57f84bbd82c7dc835d5990d18b19da20e48e347ba2ca39a69bff2f`).
- `languages`: argv `rule check --rule language-tags --repository
  laputa-systems/buildlib --checkout <buildlib> --tag python`; stdin empty.
- `substitute`: argv `tools substitute ninja --json`; stdin empty.
- `missing`: argv `tools substitute no-such-fleet-tool --json`; stdin empty.
- `titles`: argv `rule titles`; stdin 4,894 B `TITLES` JSON
  (`{"rows": {"acme/demo": [64 rows alternating "messy title" / "fix: handle
  empty input", draft false, url "url", number 1..64]}, "errors": {}}`; raw
  sha256 `1dd3267ce2c61e0ac7cc760dd0612697194dceeaf479850b789f68c13c0b8202`).

All reference runs exit with the pinned status, empty stderr where expected,
and satisfy the `comparable()` contract checks (`expected_checks` in
`summary.json`). Exact bytes are in `<case>/reference/stdout.bin` and
`stderr.bin`; values:

| Case | Exit | stdout B / SHA-256 | stderr B / SHA-256 |
| --- | ---: | --- | --- |
| `workflows` | 0 | 314 / `b1176c72f0fb3dc9f653e64501a25ff1ce139773843d4fc9992fb55a5025c49b` | 0 / `e3b0c442…7b855` |
| `languages` | 0 | 237 / `47dd1e87aa970f36d5f8e2ef778c64588ebbfcb4f5b78cc38efe186138f0576d` | 0 / `e3b0c442…7b855` |
| `substitute` | 0 | 77 / `869d4100abcc4a0385cfe4dae254d90685c98ca6da5d4166bdbe9008e6880411` | 0 / `e3b0c442…7b855` |
| `missing` | 1 | 3 / `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` (`[]\n`) | 54 / `48232cd8db89cba0cd39d4e8d1044a5bfb25dbad3124f9cbda7a08f97b0889a9` |
| `titles` | 0 | 11,339 / `82f2214000f9a2ac8c59c3285ec93d9da15b90593e67efb35fbac5a81f283d14` | 0 / `e3b0c442…7b855` |

Exact reference stdout texts (short cases):

- `workflows`:
  `{"paths":[".github/workflows/ci.yml",".github/workflows/lint.yml",".github/workflows/release.yml",".github/workflows/setup.yml","ci-filter/action.yml","forge-restore/action.yml","forge-save/action.yml","kache-restore/action.yml","kache-save/action.yml","release-gate/action.yml","setup/action.yml"],"problems":[]}`
  (314 B) — exact `paths = ACTION_FILES`, `problems = []`.
- `languages`:
  `[{"code":null,"column":null,"file":null,"fixable":false,"kind":"violation","line":null,"message":"XSH source is present but the catalog has no xsh tag","repository":"laputa-systems/buildlib","rule":"language-tags","severity":"warning"}]`
  (237 B) — one finding, expected rule/repository/message.
- `substitute`:
  `[{"kind":"package:apk","matched":"ninja","producer":"laputa-systems/gluon"}]`
  (77 B).
- `missing`: stdout `[]\n` (3 B); stderr
  `repomod: no owned substitute for 'no-such-fleet-tool'\n` (54 B).
- `titles`: 11,339 B JSON object; `acme/demo` holds 32 findings, all
  `"kind":"violation"`, messages starting with the `PR #<n> url: PR title
  'messy title' is not a Conventional Commit subject ...` format; retained in
  full in [titles/reference/stdout.bin](titles/reference/stdout.bin).

Reference filesystem effects: work cwd digest before == after
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
(empty tree), zero changes, every case. Whole-sandbox before digest
`31367153a9626d4de156b0de3d4f12b196e6c5db744ff6527b894f786f83b447`;
reference creates 7 entries outside the cwd in every case: the four
`home/Library/Caches/xsh/prepared` directories plus a 55,720 B
`<hash>.cli.xshprep`, a `<hash>.command-N.xshprep` (N=20 workflows, 21
languages, 45 substitute/missing, 19 titles; 1.6–9.1 MB) and a 260,883 B
`<hash>.manifest.xshprep` (`8e09a617…`), all mode 0600. That is the
reference Rust XSH prepared-script cache; the manifest embeds absolute source
paths.

## Candidate results (current-main v0.0.22 xsh)

Candidate fails identically for all five cases before executing any
operation; byte comparison with the reference is `byte_equal: false` in every
case (`exit_equal/stdout_equal/stderr_equal` all false):

| Case | Exit | stdout B | stderr B / SHA-256 | work fs changes | sandbox changes |
| --- | ---: | ---: | --- | ---: | ---: |
| `workflows` | 2 | 0 | 81,554 / `ddf3038dd06176cc1776e4440a942c7149503833832102f7075743078006da79` | 0 | 0 |
| `languages` | 2 | 0 | 81,554 / `ddf3038d…06da79` | 0 | 0 |
| `substitute` | 2 | 0 | 81,554 / `ddf3038d…06da79` | 0 | 0 |
| `missing` | 2 | 0 | 81,554 / `ddf3038d…06da79` | 0 | 0 |
| `titles` | 2 | 0 | 81,554 / `ddf3038d…06da79` | 0 | 0 |

Exact first failure (saved in full in
[`workflows/candidate/stderr.bin`](workflows/candidate/stderr.bin),
identical across all five cases): exit 2, stdout empty, 2,984 stderr lines
containing 597 `err[parse.unexpected-token]` diagnostics, starting at
`cli.xsh:51:22`:

```
err[parse.unexpected-token]: expected ')'
  cli.xsh:51:22
  cli main(...arguments: List[Str]) [error, io] with {
                       ^
```

The candidate parser has no top-level `cli main` production; the error
cascades through the command declarations to `cli.xsh:1329:46`. Candidate
sandbox digest before == after (no reference-style cache writes), work tree
digest before == after (`e3b0c442…`), zero filesystem effects. No host paths
appear in the candidate or reference outputs; the 81,554 B stderr is stored
verbatim in each candidate receipt.

## Ordered gap list (minimal surface families to make each case run)

Ordered by dependency; the first item blocks every case at parse time and
each later item blocks progress after the previous one is fixed.

1. **`cli main` command grammar and dispatch (parser/checker/lowering).**
   The candidate stops at `cli.xsh:51:22` on
   `cli main(...arguments: List[Str]) [error, io] with {`. Needed surface:
   top-level `cli main` and nested command-path declarations (`rule
   workflows`, `rule check`, `rule titles`, `tools substitute`); positional,
   named, typed (`Str`, `Int`, `Bool`, `Path`, `List[Str]`), defaulted
   (`catalog = catalog_file()`, `machine = false`, `tags: List[Str] = []`)
   and variadic `...arguments: List[Str]` parameters; capability/effect lists
   `[fs, process, env, error, io]`; the `with { name:, help:, parameters: {
   machine: {form: "--json"} } }` command metadata record; mapping `form`
   flags (`--rule RULE`, `--repository NAME`, `--checkout PATH`, `--tag
   TAG`, `--json`) onto parameters; command body lowering and argv dispatch
   (including `--` separator handling). `cli.xsh` has many such blocks;
   597 parse errors cascade from the first one. No `cli` keyword exists in
   `apps/bxsh/src/parser.blood`.
2. **Type-checking/lowering of the loaded Repomod module graph.** Module
   resolution already succeeds (`xsht-config.ini` `module_path = xsh`, 35
   direct `cli.xsh` imports; no `load.file-not-found` diagnostics), but the
   checker must accept the imported modules before any `cli main` body can
   run. Diagnostic-only probes (candidate run directly on module files as
   entry in scratch sandbox cells; not pinned workload cases; summary in
   [`gap-probes.json`](gap-probes.json)) show these families:
   - `Path / Str` path-join operator typing: candidate treats `/` as numeric
     division (`workflows.xsh:37` `let github = root / ".github"` -> `type
     mismatch expected Int, found Path`; `language_sources.xsh:56` `root /
     ".git"` same). Used throughout the module graph.
   - `T` -> `Option[T]` implicit optional field coercion (probe
     `rule.xsh:112` `commit_message: message` -> `expected Option[Str], found
     Str`).
   - Display conversion for `Option[...]`/`Any` in f-strings and `print`
     (probe `conventional_commits.xsh:121` `Option[Str]` cannot be displayed;
     `rule.xsh:713` `Any` from `time.now()`).
   - Typed methods/`require` and module API resolution on values (`action_fix.xsh:25`
     `"path".require(RelPath)` -> unknown method on `Path`; `rule.xsh:729`
     unknown module API `selection.Filters`; `Unknown` cascade causing
     `check.unknown-method`/`check.for-source`/`check.slice-type`/
     `check.membership-type` on `Int`/`Any` in `workflows.xsh`,
     `language_sources.xsh`, `github.xsh`).
3. **Host/standard runtime families consumed by the four operations.**
   Candidate host registry in `apps/bxsh/src/evaluator.blood` currently
   provides only stdio, fs read, fs write and env-arg services; the following
   required surfaces are absent or incomplete:
   - **Stdin/stdout/stderr and JSON output**: `io.stdin_text` (workflows,
     titles), `io.write_stderr` (missing), compact `codec.encode("json",
     value)` output (all cases), `json.decode`/`codec.decode` plus
     `.require(Record)` schema validation for `WorkflowRequest` and
     `github.Pulls` (workflows, titles). Candidate has `OP_JSON_DECODE` and
     `OP_REQUIRE` opcodes and a partial JSON decoder, but `json.encode`,
     `io.stdin_text` and `io.write_stderr` do not exist in `apps/bxsh/src`.
   - **TOML decode**: `codec.read("toml", catalog)?.require()`,
     `codec.decode("toml", source)`, `toml.declared_keys(source, path: [...])`
     for `fleet/catalog.toml` and `fleet/policy/owned-substitutes.toml`
     (substitute/missing, and catalog loading wherever a rule reads it).
     No TOML decoder exists in the candidate source.
   - **Filesystem and Path**: `fs.children(directory)` entries with `.path`;
     `Path` `/` join, `name()`, `parent()`, `exists()`, `is_file()`,
     `is_dir()`, `is_symlink()`, `relative_to()`, `resolve()`, `read_text()`
     and `glob()` with symlink checks (workflows action-file/composite scan,
     language-tags source/manifest scan). `fs.children` is absent from the
     candidate; many typed Path methods have no evaluator host opcode.
   - **Environment**: `e"REPOMOD_CATALOG" ?? "fleet/catalog.toml"` lookup
     (candidate has `env.get`/`OP_ENV_GET`, but the string-literal lookup and
     defaulting path must be exercised end to end) and `fp"..."` path
     interpolation.
   - **Process**: `run.capture --text git -C <root> ls-files -z --others
     --ignored --exclude-standard --directory` and status `.ok` for
     `language_sources.ignored()` when `<root>/.git` exists. The staged
     Buildlib export is not a git repository, so the reference takes the
     `[]` fallback in this fixture (it returns before spawning); the surface
     is still required for real checkouts.
   - **Strings, Unicode and numbers for `titles`**: Unicode regex
     `rx"(?u)^...$"` with `matches`/`captures`, `casefold.fold`,
     `scalar.codepoint`, `printable.printable`,
     `bytes.from_text(...).byte_at(0)`, `range(count)`, character-indexed
     slicing `value[start..end]`, `count_chars()`, integer `%` and `/`
     (`conventional_commits.hex`), map key iteration and nested JSON
     encoding (`{name: ... for name in observations.rows.keys()}`).
     Candidate has regex literals and basic slice/byte ops but no
     `scalar`/`casefold` module implementations.
   - **Collections**: `set.from(...).to_list()`, `sort-by`, `collect()`
     pipelines (workflows `action_files` sorts paths via `sort-by(lower_key)
     |> collect()`; `titles` iterates map keys); `Set`/`sort-by` lowering
     must execute, not fall through to unit.
4. **Per-case first surfaces after (1)-(3)**: `workflows` needs JSON
   stdin/require, `fs.children`/Path (action files and composites), `set` and
   `codec.encode`; `languages` needs named CLI option mapping to rule
   parameters, rule registry dispatch, `fs.children`/`glob`/manifest parsing
   (TOML for Cargo manifests if discovered) and `run.capture` fallback;
   `substitute`/`missing` need env-derived catalog default, `Path.parent()`,
   TOML decode of owned-substitutes policy, JSON encode and stderr/exit 1;
   `titles` needs `github.Pulls` JSON schema require, Unicode
   regex/casefold/scalar/bytes and nested JSON encode.

## Files and reproduction

Added under `receipts/D10/repomod/`:

- `run_repomod.py`, `summary.json`, `gap-probes.json`
- `{workflows,languages,substitute,missing,titles}/{reference,candidate}/{stdout.bin,stderr.bin,run.json}`
- `README.md`

Reproduce from `<WT>` after staging the two pinned trees and staging
digest-verified binaries in `.work/bin` (see "Pinned inputs and staging" and
[`../v0.0.22-replay/README.md`](../v0.0.22-replay/README.md)):

```sh
python3 receipts/D10/repomod/run_repomod.py \
  --reference-xsh .work/bin/ref-xsh --candidate-xsh .work/bin/xsh \
  --stuff .work/tmp/repomod/source/stuff \
  --buildlib .work/tmp/repomod/source/buildlib \
  --out receipts/D10/repomod --summary receipts/D10/repomod/summary.json \
  --scratch .work/tmp/repomod-run
```

The runner fails closed on binary/pin digests and fails (exit 1) if any
reference result violates the pinned `comparable()` expectations. It
records candidate mismatches without excusing them.
