# D10/S2 next unchanged operation inventory (TRF-30, macOS arm64)

Inventory only: no Repomod operation and no Buildlib task-runner operation was run
in this lane. Everything below is derived from the pinned BPOZ `zxsh-fleet.py`
contract (`workload()`, `comparable()`, `REPOMOD`, `ACTION_FILES`, `TITLES`,
`CHECKS`, `WARM_CASES`) and the pinned Stuff/Buildlib trees, read with
`git ls-tree`/`git show` and never executed.

Pins:

- BPOZ `STUFF = 3bc0b34cddd332c4b0ceaaaa334e0fff2b743068`
- BPOZ `BUILDLIB = 57aabfcf3b933e810193cf271f84a95f17e5ae0f`
- BPOZ `RUST = 6aa5a740ab1fb218bad6ec161c96edbfda9d99c8` (reference binary sha256
  `8e73634a55cc904b7373f4cebe94939064c84646c6436ae6e8dfac010259352c`)

The pinned harness stages `source/stuff` and `source/buildlib` with
`git archive <pin>` and starts each operation in a fresh cwd with
`PATH=/usr/local/bin:/usr/bin:/bin`, `HOME=<cwd>`, `TMPDIR=<cwd>/tmp`,
`LC_ALL=C.UTF-8`, `REPOMOD_CATALOG=<source>/stuff/fleet/catalog.toml`, and
`CI_NEEDS='{"ci-filter":{"result":"failure"}}'` only for `aggregate`. That
staged fixture is not present under `.work/d10` in this lane; the first
operation (`paths`/`aggregate`, `ci_filter.xsh`) was qualified from the
isolated copy in [`fixtures/`](fixtures/README.md).

## Already qualified

`ci_filter.xsh` (`paths example-table.txt TODO.md` and `aggregate` with
`CI_NEEDS` failure and success; supplementary absolute-table `paths`),
byte-exact against the pinned Rust reference on macOS arm64. See
[`README.md`](README.md) and [`summary.json`](summary.json). The other
`ci_filter.xsh` modes (`changes`, `release-since`, `action`) are not in the
pinned `workload()` contract and remain unqualified.

## Next unchanged operations, in pinned harness order

### 1. `workflows` — Repomod `rule workflows` (operation `files`)

- CLI shape: `xsh <STUFF>/xsh/repomod/cli.xsh rule workflows`
- stdin: `{"operation":"files","checkout":"<BUILDLIB-tree>","repository":"laputa-systems/buildlib","fork":false,"changed":[]}`
- env: `REPOMOD_CATALOG=<STUFF>/fleet/catalog.toml` (set by the harness for every case)
- expected: exit 0, stderr empty, stdout JSON with
  `paths` = `ACTION_FILES` (11 paths: `.github/workflows/{ci,lint,release,setup}.yml`
  and `{ci-filter,forge-restore,forge-save,kache-restore,kache-save,release-gate,setup}/action.yml`)
  and `problems` = `[]` (`comparable('workflows')` validates exact dict equality).
- required inputs: the complete pinned Stuff tree (`xsh/repomod`: 412 files,
  `xsh/fleet`: 25 files, `xsh/ci`: 10 files; `cli.xsh` sha256
  `34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4`, 36,169 B,
  imports 35 modules) and the pinned Buildlib tree at `BUILDLIB` with all 11
  action files present (verified present at the pin).
- candidate surface beyond the qualified `ci_filter` slice: repository module
  loading (`use`), `cli main` subcommand entry with named/optional parameters,
  `fs.children`, `Path` join/name/`exists`/`is_file`/`is_dir`/`is_symlink`,
  `codec.encode("json", ...)`, `io.stdin_text`, `json.require(Record)`,
  pipelines (`|>`, `sort-by`, `collect()`), `unless`. The candidate host surface
  implements none of `fs.children`, `codec.*`, `io.stdin_text`, `io.write_stderr`
  or `cli main` (they appear only in the std API inventory in
  `apps/bxsh/src/api_data.blood`, not in `apps/bxsh/src` evaluator/lowering);
  they belong to the X10/X11/X12 families.
- blocker/status: blocked on those semantic families and on staging the two
  pinned trees. Both pins exist in local checkouts of `laputa-systems/stuff`
  (HEAD `00279ae642c40763c3d3a8fed9a40648554af41b`, contains `STUFF`) and
  `laputa-systems/buildlib` (HEAD `11a1d8afc3fda14d0ae3b7ab2d4ac626a5646980`,
  contains `BUILDLIB`), so the staged inputs can be produced offline with
  `git archive <pin>`. Not run, not qualified.

### 2. `languages` — Repomod `rule check --rule language-tags`

- CLI shape: `xsh <STUFF>/xsh/repomod/cli.xsh rule check --rule language-tags --repository laputa-systems/buildlib --checkout <BUILDLIB-tree> --tag python`
- stdin: empty
- expected: exit 0, stderr empty, stdout JSON array with one finding:
  `rule = "language-tags"`, `repository = "laputa-systems/buildlib"`,
  `message = "XSH source is present but the catalog has no xsh tag"`.
- required inputs: same pinned Stuff tree (rule registry, `language_sources`,
  `finding`, `casefold`) and pinned Buildlib tree.
- candidate surface: rule registry/dispatch and named `--rule/--repository/
  --checkout/--tag` CLI options; recursive `fs.children` traversal with symlink
  checks; `run.capture --text git -C <checkout> ls-files ...` (the rule's
  `ignored()` helper invokes `git`); TOML manifest reads; set/regex operations.
  The handler declares `[fs, net, process, env, time]` effects; the
  `language-tags` rule itself uses fs and the `git` process.
- blocker/status: blocked on the module/CLI/fs/codec families (above) plus a
  staged git checkout-like Buildlib tree (`ls-files` on a staged non-repo
  directory returns nothing; the harness-staged tree is a plain `git archive`
  export, so `ignored()` takes its `[]` fallback). Not run, not qualified.

### 3. `substitute` — Repomod `tools substitute ninja --json`

- CLI shape: `xsh <STUFF>/xsh/repomod/cli.xsh tools substitute ninja --json`
- stdin: empty
- expected: exit 0, stdout JSON
  `[{"kind":"package:apk","matched":"ninja","producer":"laputa-systems/gluon"}]`.
- required inputs: pinned Stuff tree and the owned-substitutes policy at
  `fleet/policy/owned-substitutes.toml` (present at the STUFF pin, sha256
  `8f4ef7f32c4c4a142a75198918eb957c8007434ce5ba02bce777dd8e7ffb252e`,
  33,023 B); `REPOMOD_CATALOG` names `fleet/catalog.toml` (sha256
  `2daf0d2344b2fd1185a981cd8968cf31390d8a87c7627a0c3283ff63f4ea00b6`,
  46,748 B) and the handler reads `<catalog parent>/policy/owned-substitutes.toml`.
- candidate surface: TOML decode (`codec.read("toml", ...)`) and JSON encode,
  CLI named parameters and `--json` flag mapping, `print`/stderr/`exit 1`.
- blocker/status: no checkout scan and no process dependency, so it is the
  narrowest remaining Repomod probe, but it still needs the module loader,
  `cli main` option handling and TOML/JSON codec surface. Not run, not qualified.

### 4. `missing` — Repomod `tools substitute no-such-fleet-tool --json`

- CLI shape: `xsh <STUFF>/xsh/repomod/cli.xsh tools substitute no-such-fleet-tool --json`
- stdin: empty
- expected: exit 1, stdout `[]`, stderr
  `repomod: no owned substitute for 'no-such-fleet-tool'\n` (the harness maps
  case `missing` to status 1 and that exact stderr).
- required inputs and candidate surface: identical to `substitute`.

### 5. `titles` — Repomod `rule titles`

- CLI shape: `xsh <STUFF>/xsh/repomod/cli.xsh rule titles`
- stdin: the harness `TITLES` JSON (`{"rows":{"acme/demo":[64 rows with
  alternating titles, draft false, url "url", number 1..64]},"errors":{}}`)
- expected: exit 0, stderr empty, stdout JSON with key `acme/demo` holding 32
  findings, each `kind = "violation"` (`comparable('titles')` checks length 32
  and every finding kind).
- required inputs: pinned Stuff tree only (`conventional_commits`, `finding`,
  `fleet.github`, `fleet.intent`, `printable`, `scalar`); no checkout.
- candidate surface: stdin JSON decode, Unicode regex (`(?u)`), `bytes.from_text`,
  `scalar.codepoint`, `range(count)`, char-indexed string slicing, integer
  `%`/`/`, map key iteration, JSON encode of nested records.
- blocker/status: blocked on the module/CLI/codec side and the remaining
  string/bytes/scalar std surface. Not run, not qualified.

### 6. Buildlib task-runner lifecycle probes (`ready`, `exit7`, `timeout`, `term`)

Not Repomod, but the remaining `fleet-pinned.py` cases after the warm cases:

- CLI shape: `xsh <BUILDLIB>/src/buildlib/xsh/buildlib.xsh -- check alternate --json`
  with a generated `buildlib.toml` in cwd and `PILOT_SELECTED = "exact bytes"`;
  `CHECKS` child commands exercise a passing check, a failing check with hidden
  output, a timeout (`timeout = 1` with a background child) and a `SIGTERM`
  (`term`) interruption that must print `buildlib: interrupted; stopping checks\n`.
- expected: JSON report with `target.cwd`, `ready`, one `results` entry named
  `child` with state `passed`/`failed`, `evidence` (`passed`, `failed`,
  `timed out`, or none for `term`), `duration_seconds` within the run wall time,
  and no leaked descendants.
- required inputs: pinned Buildlib tree (`src/buildlib/xsh/buildlib.xsh` and its
  task-runner modules), generated `buildlib.toml`.
- candidate surface: TOML config parse, process spawn/wait, signal forwarding
  and timeout/cancellation, duration measurement, JSON report encoding,
  `buildlib: interrupted; stopping checks` shutdown path.
- blocker/status: blocked on the process/spawn/wait/signal/time surfaces and the
  module/CLI/codec families. Not run, not qualified.

## External inputs needed for the next operations

| Input | Pin | Digest / identity | Present in this lane |
| --- | --- | --- | --- |
| `stuff/xsh/repomod/cli.xsh` | `STUFF` 3bc0b34c | sha256 `34a725990c23b372c76b9eb5dc49ddc87c286b169f39e254138392ddedff0bb4`, 36,169 B | no; obtainable offline with `git archive 3bc0b34c` |
| `stuff/xsh/repomod/**` | `STUFF` 3bc0b34c | 412 files | no |
| `stuff/xsh/fleet/**`, `stuff/xsh/ci/**` | `STUFF` 3bc0b34c | 25 and 10 files | no |
| `stuff/fleet/catalog.toml` | `STUFF` 3bc0b34c | sha256 `2daf0d2344b2fd1185a981cd8968cf31390d8a87c7627a0c3283ff63f4ea00b6`, 46,748 B | no |
| `stuff/fleet/policy/owned-substitutes.toml` | `STUFF` 3bc0b34c | sha256 `8f4ef7f32c4c4a142a75198918eb957c8007434ce5ba02bce777dd8e7ffb252e`, 33,023 B | no |
| `buildlib/**` (11 action files, `src/buildlib/xsh/buildlib.xsh`) | `BUILDLIB` 57aabfcf | tree pin; action files verified present at pin | no; obtainable offline with `git archive 57aabfcf` |
| `buildlib/src/buildlib/xsh/ci_filter.xsh` | `BUILDLIB` 57aabfcf and `d144c814` | sha256 `c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038` | yes, [`fixtures/ci_filter.xsh`](fixtures/ci_filter.xsh) |
| `buildlib/ci-filter/example-table.txt` | `BUILDLIB` 57aabfcf and `d144c814` | sha256 `121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e` | yes, [`fixtures/example-table.txt`](fixtures/example-table.txt) |

Current blockers for the whole set: (a) the pinned Stuff and Buildlib trees are
not staged under `.work/d10` for this lane; (b) the candidate `bxsh` surface
qualified by D10 is the `ci_filter` `paths`/`aggregate` slice, and the operations
above need the module loader, multi-command `cli main` entries, filesystem
children traversal, JSON encode / TOML decode, process spawn-lifetime and
signal/time contracts that are not implemented or not demonstrated yet. No
Repomod source was copied, edited or executed.
