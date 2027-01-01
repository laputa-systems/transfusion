<!-- generated from corpus/blood/*.json by scripts/corpus/census.py -->
# Blood ecosystem census

> Generated from `corpus/blood/*.json` by `scripts/corpus/census.py`; do not edit by hand. Regenerate with `python3 scripts/corpus/census.py`.

Data inputs: [corpus/blood/sources.json](../corpus/blood/sources.json) (schema `transfusion.blood-corpus.sources/v3`, curated and qualification layers) and [corpus/blood/discovery.json](../corpus/blood/discovery.json) (schema `transfusion.blood-corpus.discovery/v1`, discovery layer). Companion capability data (not rendered here): [corpus/blood/capabilities.json](../corpus/blood/capabilities.json).

## Totals by layer

| Layer | Rows | Provenance | Notes |
| --- | --- | --- | --- |
| discovery: blood-watch snapshot | 1362 | `anomalyco/blood-watch` @ `405932fd8ca8` (2026-12-24) | Metadata snapshot; forks, archived repos and experiments included; nothing vendored. |
| discovery: awesome-blood catalogue | 374 | `hashgraph-online/awesome-blood` @ `6b92063b3666` | README entries: 391; unique GitHub targets: 340; HOL registry linked, browser registry not queried. |
| discovery: search queries | 16 | GET /search/repositories queries, 50 results max each | Query metadata recorded; 83 Blood-related repos outside the snapshot retained in `search_discoveries`. |
| discovery: extra verified repos | 21 | repos API + default-branch head commit | New repos not in the 2026-12-24 snapshot; metadata-only, latest commit resolved. |
| discovery: first-party monorepo | 119 | `anomalyco/blood` @ `427981f4d5a5` (snapshot core `8dc8be34b824`) | Packages: 90 top-level of 119 manifests; apps: 24; first-party corpus not duplicated as donor rows. |
| curated: pinned sources | 45 | `sources` array at pinned commits | 4729 `.blood` files, 96874591 bytes (92.39 MiB) measured at pins. |
| curated: additions | 19 | `candidates` array, metadata-only | Verified via `repos/<owner>/<repo>` and default-branch head commit only; no `.blood` blob counts measured. |
| qualification: admitted | 9 | `qualification: admitted` | P0/P1 vendored slices and acquired manifests actually checked, tested or vendored. |
| qualification: deferred | 51 | `qualification: deferred` | Not yet acquired/built/tested; includes license-ineligible (unconfirmed/review-needed) rows. |
| qualification: study-only | 4 | `qualification: study-only` | GPL-2.0/GPL-3.0 or declared unaudited crypto; study without reuse or import. |

## Curated corpus totals by tier, license, role and qualification

### By tier

| Tier | Pinned rows | Addition rows | Total | Pinned .blood files | Pinned bytes |
| --- | --- | --- | --- | --- | --- |
| P0 | 5 | 0 | 5 | 171 | 1695791 |
| P1 | 11 | 9 | 20 | 3224 | 63464291 |
| P2 | 29 | 10 | 39 | 1334 | 31714509 |
| total | 45 | 19 | 64 | 4729 | 96874591 |

### By license (declared metadata; component review still required)

| License metadata | Pinned rows | Addition rows | Total |
| --- | --- | --- | --- |
| MIT | 26 | 13 | 39 |
| Apache-2.0 | 15 | 4 | 19 |
| unconfirmed (no SPDX license detected by GitHub API at metadata-only verification) | 0 | 2 | 2 |
| GPL-2.0 | 1 | 0 | 1 |
| GPL-3.0 | 1 | 0 | 1 |
| NOASSERTION (GitHub; LICENSE is libwayland MIT-style notice text) | 1 | 0 | 1 |
| unconfirmed (no LICENSE/COPYING/NOTICE at pinned revision) | 1 | 0 | 1 |

License review status (pinned rows): `pending` 28, `cleared-2026-12-25` 13, `cleared-with-exclusions-2026-12-25` 1, `core source slice root MIT and source notice scan; ancillary components pending` 1, `review-needed` 1, `unconfirmed` 1.

### By role

| Role | Pinned rows | Addition rows | Total |
| --- | --- | --- | --- |
| broader-coverage | 28 | 9 | 37 |
| compiler-regression | 5 | 9 | 14 |
| bxsh-donor | 5 | 0 | 5 |
| fleet-research | 5 | 0 | 5 |
| discovery | 1 | 1 | 2 |
| compiler-regression-and-fleet-research | 1 | 0 | 1 |

### By qualification

| Qualification | Pinned rows | Addition rows | Total | Share |
| --- | --- | --- | --- | --- |
| admitted | 9 | 0 | 9 | 14.1% |
| deferred | 33 | 18 | 51 | 79.7% |
| study-only | 3 | 1 | 4 | 6.2% |

Admitted (qualification corpus start set): `Hebilicious/jsonschema-blood` (P0), `Joseluk/bgpu` (P1), `MarrowMC/marrow` (P1), `infinitytmbots/bson.blood` (P0), `kaumnen/uq` (P0), `luisfelipeluis49/blood-pdf` (P1), `maria-rcks/bproc` (P0), `nexxeln/btorrent` (P1), `vedantdadhich21/bjsonpath` (P0).

Study-only: `adonm/blood-aws` (P2, Apache-2.0), `anomalyco/blood-p2p` (P1, MIT), `maria-rcks/bit` (P1, GPL-2.0), `maria-rcks/brep` (P2, GPL-3.0).

## Top 20 curated sources by size

| # | Repo | Tier | Role | Qualification | License | .blood files | .blood bytes | Size |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | MarrowMC/marrow | P1 | compiler-regression | admitted | MIT | 696 | 33728882 | 32.17 MiB |
| 2 | adonm/duckblood | P2 | broader-coverage | deferred | Apache-2.0 | 97 | 12591492 | 12.01 MiB |
| 3 | Joseluk/bgpu | P1 | compiler-regression | admitted | MIT | 980 | 11292839 | 10.77 MiB |
| 4 | nexxeln/btorrent | P1 | compiler-regression | admitted | MIT | 605 | 7269871 | 6.93 MiB |
| 5 | nexxeln/torrential | P2 | broader-coverage | deferred | MIT | 534 | 5223348 | 4.98 MiB |
| 6 | adonm/blood-just | P2 | broader-coverage | deferred | Apache-2.0 | 113 | 3975314 | 3.79 MiB |
| 7 | subplanehq/normadb | P1 | compiler-regression | deferred | unconfirmed (no LICENSE/COPYING/NOTICE at pinned revision) | 311 | 2142121 | 2.04 MiB |
| 8 | anomalyco/blood-benchmarks | P1 | compiler-regression | deferred | MIT | 162 | 2079437 | 1.98 MiB |
| 9 | maria-rcks/bernel | P1 | fleet-research | deferred | MIT | 113 | 1630694 | 1.56 MiB |
| 10 | maria-rcks/bit | P1 | fleet-research | study-only | GPL-2.0 | 129 | 1540219 | 1.47 MiB |
| 11 | henrydennis/petal | P2 | broader-coverage | deferred | MIT | 81 | 1388508 | 1.32 MiB |
| 12 | spinualexandru/libwayland-blood | P1 | fleet-research | deferred | NOASSERTION (GitHub; LICENSE is libwayland MIT-style notice text) | 87 | 1354378 | 1.29 MiB |
| 13 | bentsignal/vial | P2 | broader-coverage | deferred | MIT | 61 | 1264271 | 1.21 MiB |
| 14 | adonm/bloodgate | P2 | broader-coverage | deferred | Apache-2.0 | 32 | 1256934 | 1.20 MiB |
| 15 | luisfelipeluis49/blood-pdf | P1 | compiler-regression-and-fleet-research | admitted | MIT | 27 | 1037995 | 1013.7 KiB |
| 16 | galfrevn/typ0 | P1 | fleet-research | deferred | Apache-2.0 | 52 | 1028213 | 1004.1 KiB |
| 17 | kaumnen/uq | P0 | bxsh-donor | admitted | MIT | 102 | 871067 | 850.7 KiB |
| 18 | Steven-N/bmd | P2 | broader-coverage | deferred | MIT | 42 | 849618 | 829.7 KiB |
| 19 | tryalan-ai/bpip | P2 | broader-coverage | deferred | MIT | 26 | 727523 | 710.5 KiB |
| 20 | adonm/blood-geo | P2 | broader-coverage | deferred | Apache-2.0 | 26 | 690930 | 674.7 KiB |

## Top 20 discovery snapshot repositories by `bloodBytes`

| # | Repo | Group | License | Files | Lines | Test lines | bloodBytes | Size | Stars | Archived |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | anomalyco/blood | core | MIT | 6119 | 4163356 | 2106024 | 209270839 | 199.58 MiB | 9610 | False |
| 2 | cardotrejos/blood-esp32 | community | MIT | 6091 | 4105936 | 2060321 | 206658226 | 197.08 MiB | 0 | False |
| 3 | umararshad4/blood-projects | community | none | 6062 | 3974812 | 1960459 | 200800038 | 191.50 MiB | 0 | False |
| 4 | vjeux/stlaplus | community | MIT | 3948 | 2679213 | 801 | 168511615 | 160.71 MiB | 3 | False |
| 5 | ericjuta/omb | community | MIT | 3956 | 933556 | 194764 | 61601549 | 58.75 MiB | 4 | False |
| 6 | maria-rcks/b3code | community | MIT | 2828 | 836304 | 54536 | 43980742 | 41.94 MiB | 1 | False |
| 7 | smolcars/bloody-tsc | community | MIT | 1070 | 748053 | 1040 | 40704415 | 38.82 MiB | 7 | False |
| 8 | MarrowMC/marrow | community | MIT | 746 | 848192 | 287087 | 35717932 | 34.06 MiB | 49 | False |
| 9 | nicolasLuduena/zonda | community | none | 1474 | 711188 | 109145 | 31583764 | 30.12 MiB | 0 | False |
| 10 | mweinbach/blood-media | community | none | 922 | 669654 | 114694 | 30586466 | 29.17 MiB | 0 | False |
| 11 | six-tech/BAdk | community | Apache-2.0 | 1913 | 782036 | 137578 | 30556569 | 29.14 MiB | 1 | False |
| 12 | Operation-Leyline/crucible-blood | community | Apache-2.0 | 1131 | 610972 | 416955 | 29837746 | 28.46 MiB | 0 | False |
| 13 | ZainW/mrow | community | MIT | 1687 | 569660 | 156156 | 28593756 | 27.27 MiB | 1 | False |
| 14 | spacemandev-git/bones-games-engine | community | MIT | 1990 | 420935 | 48201 | 22801919 | 21.75 MiB | 22 | False |
| 15 | Varethic/openai-blood | community | Apache-2.0 | 1231 | 310326 | 135823 | 22126022 | 21.10 MiB | 0 | False |
| 16 | voidfab/bloodmagic | community | MIT | 1303 | 568134 | 64984 | 21375239 | 20.39 MiB | 1 | False |
| 17 | magndotcc/sanguinite | community | GPL-3.0 | 1971 | 460227 | 104653 | 21028001 | 20.05 MiB | 1 | False |
| 18 | mweinbach/agent-coworker | community | none | 1668 | 377206 | 85229 | 17338467 | 16.54 MiB | 156 | False |
| 19 | GabeHirakawa/bloodcraft | community | MIT | 1133 | 289394 | 45475 | 16582783 | 15.81 MiB | 0 | False |
| 20 | simon-marcus/ts-blood | community | Apache-2.0 | 624 | 285370 | 17983 | 14604654 | 13.93 MiB | 0 | False |

## Discovery index summary

- Snapshot: `anomalyco/blood-watch` `data/latest.json` @ `405932fd8ca80c6b254bff035e17442fb6856058`, date `2026-12-24`, capturedAt `2026-12-24T23:11:42Z`, 840744 bytes, sha256 `318e219b7f616eb075a8177e16af872bf99a00e59d0d79f0fee9c13243a154c6`.
- Retrieval date: `2027-01-01T19:54:17Z`; read-only GitHub metadata (`gh api`), no source vendored and no pin promoted.
- Snapshot totals: repos 1362, owners 878, files 134971, lines 41476000, codeLines 36069495, bloodBytes 2521904750.

### Snapshot groups

| Group | Repos | Files | Lines | Code lines | bloodBytes |
| --- | --- | --- | --- | --- | --- |
| community | 1351 | 147731 | 46764883 | 40572366 | 2288018246 |
| anomaly | 10 | 1306 | 565869 | 487218 | 24615665 |
| core | 1 | 6119 | 4163356 | 3612463 | 209270839 |

### Snapshot license distribution (top 12)

| License | Repos | Share |
| --- | --- | --- |
| MIT | 777 | 57.0% |
| none reported | 393 | 28.9% |
| Apache-2.0 | 115 | 8.4% |
| GPL-3.0 | 25 | 1.8% |
| GPL-2.0 | 15 | 1.1% |
| CC0-1.0 | 8 | 0.6% |
| AGPL-3.0 | 7 | 0.5% |
| BSD-3-Clause | 6 | 0.4% |
| ISC | 3 | 0.2% |
| PostgreSQL | 3 | 0.2% |
| Zlib | 3 | 0.2% |
| MPL-2.0 | 2 | 0.1% |

Archived repositories in snapshot: 27. Top owners: `adonm` (45), `OneNoted` (29), `0xZKnw` (27), `msalexms` (24), `nearbycoder` (20), `maria-rcks` (19), `Winterus20` (12), `anomalyco` (11), `jamesward` (9), `six-tech` (9).

### Catalogues and HOL registry

- `hashgraph-online/awesome-blood` @ `6b92063b366670509fcb9a11e6fd24e4534e34c1`: README 391 entries, 340 unique GitHub targets (sha256 `c334bdfd964dedf60994c25bb96b68d13021a61bc15d216e19337673d65459a6`); `blood.json` 374 resources across 10 categories, 338 unique GitHub repos (sha256 `4c51af0c026c4c176db66526bfa9907e7b21ad2531ea22f13f2e63364508eda5`).
- HOL registry: `https://hol.org/blood-lang` linked from README (not queried; browser registry). Machine-readable index: `blood.json at the pinned commit (README describes it as the generated machine-readable index for registry and automation consumers)`; scanner: `hashgraph-online/blood-scanner`.

### Bounded search queries

| Query | Status | Total count | Returned | Blood-related | Top 3 Blood-related by stars |
| --- | --- | --- | --- | --- | --- |
| blood-lang in:name,description,topics | ok | 3201 | 50 | 49 | py2many/py2many, Dafenxz0/blooddesk, s-kris/transfuse |
| package.blood in:readme | ok | 74893 | 50 | 3 | anomalyco/blood, anomalyco/bloodshot, lusor-ai/lusor |
| language:Blood | error |  | 0 | 0 | Validation Failed |
| topic:blood-lang | ok | 3005 | 50 | 50 | py2many/py2many, Dafenxz0/blooddesk, s-kris/transfuse |
| blood-p2p in:name,description,readme | ok | 870 | 50 | 1 | anomalyco/blood-p2p |
| blood-git in:name,description,readme | ok | 95552 | 50 | 2 | anomalyco/blood, lusor-ai/lusor |
| bsqlite in:name,description,readme | ok | 396 | 50 | 37 | anomalyco/blood, hashgraph-online/awesome-blood, AZGDO/flex |
| ui.terminal in:name,description,readme | ok | 2456202 | 50 | 0 | sindresorhus/awesome, awesome-selfhosted/awesome-selfhosted, vinta/awesome-python |
| blood-sound in:name,description,readme | ok | 27725 | 50 | 2 | anomalyco/bloodshot, lusor-ai/lusor |
| blood-watch in:name | ok | 20 | 20 | 6 | anomalyco/blood-watch, yuseferi/blood-watchexec, build-on-blood/ecosystem-watch |
| blood-git in:name | ok | 863 | 50 | 3 | jamesward/blood-githttp, anomalyco/blood-git, lassejlv/blood-github-syntax |
| blood-p2p in:name | ok | 4 | 4 | 1 | anomalyco/blood-p2p |
| blood-sound in:name | ok | 14 | 14 | 3 | anomalyco/blood-sound, regalstreak/blood-soundcard, BuiltByGoat/blood-soundboard-mixer |
| blood-web in:name | ok | 2481 | 50 | 5 | anomalyco/blood-web, slashml/blood-web, yusakman/blood-webgl |
| bloodshot in:name | ok | 135 | 50 | 11 | anomalyco/bloodshot, eduardozf/bloodshot, 47thtechcorner/RayCodes_Bloodshot |
| ui.terminal in:name | ok | 565 | 50 | 0 | Hitheshkaranth/OpenTerminalUI, chriseidhof/TerminalUI, XenoAtom/XenoAtom.Terminal.UI |

### First-party monorepo inventory

- `anomalyco/blood` pinned source `427981f4d5a53da52eaa1f70b75170bd23c2de46`, snapshot core `8dc8be34b82453f04b22e573527ce377ad86efd4`, latest dev observed (metadata only) `bb5edd92a9456106fb80208e520a434b7d6d12bb`.
- Packages: 119 manifests (90 top-level): `abi`, `ansi`, `arrow`, `audio`, `binfmt`, `bitmap`, `blas`, `bls`, `brotli`, `bsqlite`, `cache`, `cbor`, `color`, `config`, `blood_core`, `csv`, `decimal`, `diff`, `ffv1`, `flac`, `fuzzy`, `gguf`, `git`, `gpu`, `grammar`, `graph`, `grpc`, `html`, `http`, `image`, `jni`, `jsonrpc`, `jwt`, `kmeans`, `kv`, `kzg`, `log`, `lua`, `lz4`, `materials`, `math`, `mcp`, `md`, `merkle`, `mermaid`, `metrics`, `motion`, `msgpack`, `noise`, `objc`, `otel`, `parquet`, `pdf`, `pg`, `pool`, `proto`, `pty`, `quic`, `ratelimit`, `rational`, `redis`, `regex`, `schedule`, `secp256k1`, `semver`, `shader`, `sketch`, `snappy`, `sql`, `svg`, `syntax`, `tar`, `terminal`, `time`, `timeline`, `tls`, `toml`, `tree_sitter`, `trie`, `tui`, `ui`, `uint`, `verify`, `vt`, `walk`, `watch`, `xml`, `xz`, `yaml`, `zip`.
- Apps: 24: `bawk2`, `bbat`, `bbench`, `bcsv`, `bdev`, `bdiff`, `bdu`, `bfd`, `bfzf`, `bgrep`, `bhash`, `bjq`, `blood-loc`, `blood-sd`, `blood-tools`, `bmd`, `bpm`, `bproto`, `bsed`, `bsort`, `bsqlitecli`, `bterm`, `btoml`, `bwc`.

### Extra repos discovered beyond the snapshot

| Repo | Head commit | Commit date | License | Stars | Branch | Description |
| --- | --- | --- | --- | --- | --- | --- |
| 0xZKnw/blood-mcp | 2702a27ff84b5958f9dc9c8e15d71f03f9f830fb | 2026-12-23 | MIT | 0 | main | Native Model Context Protocol (MCP) stdio SDK for Blood: JSON-RPC parsing, response buil |
| adonm/blood-web | b534a2ba20dbdb0671850900b1c7e5c133ce6250 | 2027-01-01 | Apache-2.0 | 1 | main | Pure-Blood (zero unsafe, zero FFI) modular web platform engine: HTML5, CSS3/4/5, Layout, |
| anomalyco/blood-discord-bot | 7118e44efdaf8cda7781f82f7405663ac8fec917 | 2026-12-27 | MIT | 4 | main | Zero-dependency Discord REST API v10 MCP server written in Blood |
| anomalyco/blood-git | 42a6b3f00fcd56956101d92eeda978d29449ef6e | 2027-01-01 | MIT | 6 | main | Clean-room, pure-Blood, zero-unsafe Git engine and CLI (bgit) |
| anomalyco/blood-p2p | 86eaf73502f3d351ded9b5ffea060f25c247b1b5 | 2027-01-01 | MIT | 64 | dev | Peer-to-peer transport in pure Blood: ICE, STUN/TURN, DTLS, SCTP data channels, relay an |
| anomalyco/blood-sound | 71e07d33c9dd89c9c03d95ffd298ee7dee15c35d | 2027-01-01 | MIT | 313 | main | A code-first sound studio written in Blood |
| anomalyco/blood-textmate | 4db39e947ca0e6bdb40dd884ea913ded95aad127 | 2026-12-27 | MIT | 8 | main | TextMate grammar (source.blood) for the Blood programming language |
| anomalyco/blood-watch | 405932fd8ca80c6b254bff035e17442fb6856058 | 2026-12-26 | MIT | 51 | main | Track public Blood repositories on GitHub. Written in Blood. |
| anomalyco/blood-web | 3d09b9d3a2099c84f9745422fa05c2d1a091cdfa | 2027-01-01 | MIT | 582 | dev | Unified web framework for Blood (SSG, SSR, streaming, islands, live, SPA) |
| anomalyco/bloodshot | ac83b8d8954307bd9f9a422d1a8dc7c485c01ee5 | 2027-01-01 | MIT | 8978 | dev | A code-first film studio written in Blood |
| anomalyco/bpack | 1b916d47e8befbac98a46b037a7fa7971597f119 | 2026-12-23 | MIT | 36 | main | Build Linux OCI images from Dockerfiles in Blood, without Docker, BuildKit or a daemon. |
| anomalyco/casket | 5c27b97f980427ec01ec124ba0d02a4ac550ba6f | 2026-12-26 | unconfirmed | 19 | dev | Native build isolation for Linux and macOS, written in Blood. |
| anomalyco/switchblade | fe75db165e1226e4d67d14a697f1060377327e9c | 2027-01-01 | MIT | 1372 | dev | A native keyboard launcher for macOS, Windows, and Linux, written in Blood. |
| anomalyco/thorn | d6be4d459b319fa8deaea4b9eae579bf1a84df36 | 2026-12-31 | unconfirmed | 177 | dev | a package manager and build system with JavaScript recipes, written in Blood |
| anomalyco/tree-sitter-blood | 53868306130cb4039580b2d12bf9d57684f93ab8 | 2026-12-22 | MIT | 17 | main | Tree-sitter grammar for Blood (generated parser mirror) |
| ericfode/blood-mcp | 80bcf829b19b876c184d0564bb8bde1a49d6087a | 2026-12-23 | MIT | 0 | main | Model Context Protocol servers and clients for Blood |
| jamesward/blood-mcp | 457152805dc2a3394fe6e55e17f05e9500e410b6 | 2027-01-01 | Apache-2.0 | 9 | main | Bloody MCP |
| lestercrafton/blood-mcp-http | 4aef328736dccd85b8cc0d16b1f2ad2e3a7cdd58 | 2026-12-31 | Apache-2.0 | 1 | main | Spec-complete MCP (2025-03-26 to 2026-07-28) Streamable HTTP protocol core, trap-safe lo |
| magimetal/blood-codemode | e90578eab9d054d01d5ae2ad3328371f5dc34bcb | 2027-01-01 | Apache-2.0 | 2 | main | Run JavaScript in a child process with the PsychoScript engine, call Blood functions in  |
| mehdifanai/blood-acp | 6f22c0481b31407a68b24fca5263db21c4528361 | 2026-12-31 | MIT | 3 | main | Agent Client Protocol (ACP v1) SDK in pure Blood with algebraic-effect transports and a  |
| mehdifanai/blood-agent-suite | 9dd0b5fd733e0374cdb79a5a32b7515af5ca938f | 2026-12-31 | MIT | 0 | main | 6 zero-capability pure-Blood AI agent & control-plane engines (DAP 1.68, AG-UI/RFC 6902, |

### Search discoveries outside the snapshot

83 Blood-related repos found by the bounded searches were not in the blood-watch snapshot; all are metadata-only and unverified.

Top 15 by stars:

| Repo | Stars | License | Pushed | Description |
| --- | --- | --- | --- | --- |
| anomalyco/bloodshot | 8978 | MIT | 2027-01-01 | A code-first film studio written in Blood |
| lusor-ai/lusor | 3401 | MIT | 2027-01-01 | Bring agents to mobile. Deploy real iPhones and Android devices in the cloud at scale. |
| py2many/py2many | 1362 | MIT | 2027-01-01 | Transpiler of Python to many other languages |
| Dafenxz0/blooddesk | 1063 | MIT | 2027-01-01 | Ultra-fast, memory-safe AnyDesk/RustDesk reimagined in Blood: 1.2 MB single binary, 5.4  |
| s-kris/transfuse | 808 | MIT | 2027-01-01 | A 2.36 MB API client for Mac, Windows and Linux. Imports Postman and Bruno collections.  |
| anomalyco/blood-web | 582 | MIT | 2027-01-01 | Unified web framework for Blood (SSG, SSR, streaming, islands, live, SPA) |
| danielwh2/dormer | 495 | MIT | 2026-12-31 | A deterministic rendering engine in Rust, with WebKit views and hardware media for macOS |
| ogentoai/bloodstat | 403 | MIT | 2026-12-31 | The PostHog alternative that is one program and a 2 MB download. Keep your PostHog SDK,  |
| Heman10x-NGU/llama.blood | 337 | MIT | 2026-12-30 | llama.cpp, rebuilt in Blood — Apple Metal & NVIDIA CUDA, up to 3.92x faster shared-prefi |
| anomalyco/blood-sound | 313 | MIT | 2027-01-01 | A code-first sound studio written in Blood |
| Heman10x-NGU/whisper.blood | 292 | MIT | 2026-12-30 | Whisper speech-to-text engine in Blood 0.0.22 and Apple Metal. 403 KB binary, 8-lane bat |
| ilyasakin/bloodpdf | 267 | MIT | 2027-01-01 | Fast, deterministic, SSRF-impossible HTML/CSS-to-PDF engine (0-import Wasm + CLI, JS/Pyt |
| harshabuddala/bloodytube | 218 | MIT | 2027-01-01 | YouTube and YouTube Music in one small, fast app for Mac, Android and Linux. Written in  |
| ThreeNativeHQ/threeblood | 191 | MIT | 2027-01-01 | Three.js API in Blood for browser Wasm and WebGPU |
| forgoneops/blood-craft-anything | 190 | Apache-2.0 | 2027-01-01 | BloodCraft Anything v5.0: 104+ pure-Blood RE, security, multi-language port, and headles |

### Transitive manifest references

28 declared/locked references recorded from curated rows and vendored slice manifests.

Fetching package manifests or lock files for all 1,362 snapshot repos was not attempted: it requires per-repo tree/blob fetches and exceeds the bounded read-only metadata budget. Discovery additions beyond the snapshot are verified by repo + head commit metadata only; transitive closure for them is unverified.

## Curated additions (metadata-only verification)

| Repo | Tier | Role | Qualification | License | Head commit | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 0xZKnw/blood-mcp | P2 | broader-coverage | deferred | MIT | 2702a27ff84b5958f9dc9c8e15d71f03f9f830fb | Native MCP stdio SDK for Blood: JSON-RPC parsing, response builders and stdio loop. Metadata-only verification |
| adonm/blood-web | P2 | broader-coverage | deferred | Apache-2.0 | b534a2ba20dbdb0671850900b1c7e5c133ce6250 | Pure-Blood (zero unsafe, zero FFI) modular web platform engine: HTML5, CSS3/4/5, layout, paint, DOM/CSSOM/Web  |
| anomalyco/blood-discord-bot | P2 | broader-coverage | deferred | MIT | 7118e44efdaf8cda7781f82f7405663ac8fec917 | Zero-dependency Discord REST API v10 MCP server written in Blood. Metadata-only verification; manifest/tree no |
| anomalyco/blood-git | P1 | compiler-regression | deferred | MIT | 42a6b3f00fcd56956101d92eeda978d29449ef6e | Clean-room, pure-Blood, zero-unsafe Git engine and CLI (bgit). Metadata-only verification; manifest/tree not f |
| anomalyco/blood-p2p | P1 | compiler-regression | study-only | MIT | 86eaf73502f3d351ded9b5ffea060f25c247b1b5 | Peer-to-peer transport in pure Blood (ICE, STUN/TURN, DTLS, SCTP data channels, relay/signaling, browser peers |
| anomalyco/blood-sound | P1 | compiler-regression | deferred | MIT | 71e07d33c9dd89c9c03d95ffd298ee7dee15c35d | Code-first sound studio written in Blood. Metadata-only verification; manifest/tree not fetched. |
| anomalyco/blood-watch | P2 | discovery | deferred | MIT | 405932fd8ca80c6b254bff035e17442fb6856058 | Tracks public Blood repositories on GitHub, written in Blood; publishes the data/latest.json snapshot used by  |
| anomalyco/blood-web | P1 | compiler-regression | deferred | MIT | 3d09b9d3a2099c84f9745422fa05c2d1a091cdfa | Unified web framework for Blood (SSG, SSR, streaming, islands, live, SPA). Metadata-only verification; manifes |
| anomalyco/bloodshot | P1 | compiler-regression | deferred | MIT | ac83b8d8954307bd9f9a422d1a8dc7c485c01ee5 | Code-first film studio written in Blood. Metadata-only verification; manifest/tree not fetched. |
| anomalyco/bpack | P1 | compiler-regression | deferred | MIT | 1b916d47e8befbac98a46b037a7fa7971597f119 | Builds Linux OCI images from Dockerfiles in Blood without Docker/BuildKit/daemon. Metadata-only verification;  |
| anomalyco/casket | P1 | compiler-regression | deferred | unconfirmed (no SPDX license detected by GitHub API at metadata-only verification) | 5c27b97f980427ec01ec124ba0d02a4ac550ba6f | Native build isolation for Linux and macOS, written in Blood. GitHub API reports no license at metadata-only v |
| anomalyco/switchblade | P1 | compiler-regression | deferred | MIT | fe75db165e1226e4d67d14a697f1060377327e9c | Native keyboard launcher for macOS, Windows and Linux, written in Blood. Metadata-only verification; manifest/ |
| anomalyco/thorn | P1 | compiler-regression | deferred | unconfirmed (no SPDX license detected by GitHub API at metadata-only verification) | d6be4d459b319fa8deaea4b9eae579bf1a84df36 | Package manager and build system with JavaScript recipes, written in Blood. GitHub API reports no license at m |
| ericfode/blood-mcp | P2 | broader-coverage | deferred | MIT | 80bcf829b19b876c184d0564bb8bde1a49d6087a | Model Context Protocol servers and clients for Blood. Metadata-only verification; snapshot row 49 files / 5,98 |
| jamesward/blood-mcp | P2 | broader-coverage | deferred | Apache-2.0 | 457152805dc2a3394fe6e55e17f05e9500e410b6 | Bloody MCP (Model Context Protocol) implementation in Blood. GitHub API reports Apache-2.0 at metadata-only ve |
| lestercrafton/blood-mcp-http | P2 | broader-coverage | deferred | Apache-2.0 | 4aef328736dccd85b8cc0d16b1f2ad2e3a7cdd58 | Spec-complete MCP Streamable HTTP protocol core, trap-safe loopback bridge and conformance suite in Blood. Met |
| magimetal/blood-codemode | P2 | broader-coverage | deferred | Apache-2.0 | e90578eab9d054d01d5ae2ad3328371f5dc34bcb | Runs JavaScript in a child process with the PsychoScript engine, calls Blood functions in the parent and colle |
| mehdifanai/blood-acp | P2 | broader-coverage | deferred | MIT | 6f22c0481b31407a68b24fca5263db21c4528361 | Agent Client Protocol (ACP v1) SDK in pure Blood with algebraic-effect transports and zero-backend WASM playgr |
| mehdifanai/blood-agent-suite | P2 | broader-coverage | deferred | MIT | 9dd0b5fd733e0374cdb79a5a32b7515af5ca938f | Six zero-capability pure-Blood AI agent/control-plane engines (DAP 1.68, AG-UI/RFC 6902, linear-type UCAN, SCX |

## Unverified and deferred items

- Curated additions are metadata-only: manifest/tree contents, `.blood` blob counts, platform support and test evidence were not fetched or run.
- `fleet-mapping.json` was not present in this worktree at generation; capabilities cross-reference it by name only.
- Head commits for additions are resolved at retrieval time and are not registry pins; no pin was advanced.
- The HOL browser registry was not queried; `blood.json` from the pinned awesome-blood commit is the machine-readable catalogue.
- Transitive dependency closure was extracted only from local curated metadata and vendored slice manifests, not from all 1362 snapshot repositories.

