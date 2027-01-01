# Blood donor capability map (preparation 2027-01)

Generated 2027-01-01 by scripts/corpus/fleet_map.py from `corpus/blood/fleet-mapping.json` and `corpus/blood/capabilities.json`. Do not edit by hand.

Revision-bound bidirectional capability map between Blood ecosystem donor implementations and Tier 1/2 XSH consumers of the Laputa fleet. Candidate pairs are **not** drop-in claims and do not propose Blood as a production dependency of consumers; transfer is potential implementation, design or contract transfer into the XSH stack. Unaudited crypto is **study-only**; unconfirmed or GPL licenses are **study-only** unless cleared.

## Sources and revisions

- Fleet catalog: `laputa-systems/stuff/fleet/catalog.toml` at commit `806c47a641a52d3c086ab6e3023a9f4dc46ded0a` (Linux campaign host checkout git HEAD, unmodified); tiers 1, 2; 75 tier 1/2 repositories.
- Consumer revisions are local checkout `git rev-parse HEAD` values; `.xsh` counts are tracked files present on disk at that revision (`git ls-files '*.xsh'`). Language-record tags are only a `tags_note` because several tags lag actual `.xsh` presence.
- Blood pinned source: `anomalyco/blood` at `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (tree `dbecf8ad1cf27da25deb273b0ad3eba7e1e518ec`); pinned version v0.0.30.
- Blood-watch snapshot: `anomalyco/blood-watch data/latest.json`, date 2026-12-24, captured 2026-12-24T23:11:42Z, 1362 repositories / 878 owners, core commit `8dc8be34b82453f04b22e573527ce377ad86efd4`.

## Counts

| Item | Count |
| --- | ---: |
| consumers | 47 |
| consumers_with_xsh | 45 |
| consumers_in_fleet_catalog_tier_1_2 | 46 |
| donors | 49 |
| mappings | 111 |
| unresolved | 3 |

Mappings by confidence: high 8, low 38, medium 65.

Mappings by disposition: adopt-donor 22, catalog-only 11, retain-owned 1, study-only 77.

Donors by verification: found-in-snapshot 34, verified-exact-repo 14, verified-in-pinned-monorepo 1.

Capability inventory: 215 sources (mapped sources listed below).

## Per-consumer map

| Consumer | Tier | .xsh files | Candidate donors (confidence, disposition) | Confidence | Disposition |
| --- | ---: | ---: | --- | --- | --- |
| joshuarli/bctl | 1 | 2 | none assessed in this pass | — | — |
| joshuarli/crabc | 1 | 13 | none assessed in this pass | — | — |
| joshuarli/ctrs | 1 | 4 | none assessed in this pass | — | — |
| joshuarli/iac | 1 | 236 | `adonm/blood-aws` (medium, study-only)<br>`adonm/blood-inet` (medium, study-only)<br>`anomalyco/blood#pkg/http` (medium, study-only)<br>`guizmaii-opensource/blood-aws` (medium, study-only) | medium | study-only |
| joshuarli/kache | 1 | 4 | none assessed in this pass | — | — |
| joshuarli/stats | 1 | 23 | `adonm/blood-bm25` (low, study-only)<br>`maria-rcks/bproc` (medium, study-only)<br>`ngutman/diskpulse` (medium, study-only)<br>`sauryagur/bloodtop` (medium, study-only) | low, medium | study-only |
| joshuarli/usr | 1 | 660 | `danieljvdm/dracula` (low, study-only)<br>`galfrevn/typ0` (low, study-only)<br>`magimetal/blood-codemode` (medium, study-only)<br>`mehdifanai/blood-acp` (medium, study-only) | low, medium | study-only |
| laputa-systems/action-macos-27-emulated | 1 | 15 | none assessed in this pass | — | — |
| laputa-systems/buildlib | 1 | 107 | `adonm/blood-just` (medium, adopt-donor)<br>`anomalyco/blood-watch` (low, catalog-only)<br>`tryalan-ai/bpip` (medium, study-only) | medium, low | adopt-donor, catalog-only, study-only |
| laputa-systems/forge | 1 | 12 | `anomalyco/blood-benchmarks` (medium, study-only)<br>`anomalyco/blood#compiler` (medium, study-only)<br>`anomalyco/blood#compiler/query` (medium, study-only)<br>`pauldix/blood_sql` (low, catalog-only) | medium, low | study-only, catalog-only |
| laputa-systems/freight | 1 | 61 | `anomalyco/blood-benchmarks` (low, study-only)<br>`anomalyco/blood#compiler` (medium, study-only)<br>`anomalyco/blood#compiler/query` (medium, study-only) | low, medium | study-only |
| laputa-systems/gluon | 1 | 2 | none assessed in this pass | — | — |
| laputa-systems/laputa | 1 | 1134 | none assessed in this pass | — | — |
| laputa-systems/manganese | 1 | 6 | `adonm/blood-web` (medium, study-only)<br>`anomalyco/blood#pkg/grammar` (medium, study-only)<br>`anomalyco/blood#pkg/html` (medium, study-only)<br>`anomalyco/blood#pkg/ui/web` (medium, study-only) | medium | study-only |
| laputa-systems/stuff | 1 | 633 | `adonm/blood-just` (low, catalog-only)<br>`anomalyco/blood-watch` (medium, study-only)<br>`tryalan-ai/bpip` (low, study-only) | low, medium | catalog-only, study-only |
| laputa-systems/tinyland | 1 | 10 | `Joseluk/bgpu` (medium, study-only)<br>`adonm/blood-wayland-shm` (medium, study-only)<br>`spinualexandru/libwayland-blood` (medium, study-only) | medium | study-only |
| laputa-systems/xd | 1 | 39 | `danieljvdm/dracula` (medium, study-only)<br>`galfrevn/typ0` (low, catalog-only)<br>`magimetal/blood-codemode` (low, study-only)<br>`mehdifanai/blood-acp` (low, study-only) | medium, low | study-only, catalog-only |
| laputa-systems/xfx | 1 | 119 | `danieljvdm/dracula` (medium, study-only)<br>`galfrevn/typ0` (low, retain-owned)<br>`magimetal/blood-codemode` (medium, study-only)<br>`mehdifanai/blood-acp` (high, adopt-donor)<br>`phil65/acp-blood` (low, study-only) | medium, low, high | study-only, retain-owned, adopt-donor |
| laputa-systems/xsh | 1 | 4022 | `Hebilicious/jsonschema-blood` (medium, adopt-donor)<br>`NusretOzates/blood-jsonschema` (low, study-only)<br>`anomalyco/blood#pkg/regex` (medium, adopt-donor)<br>`anomalyco/blood#pkg/tar` (medium, adopt-donor)<br>`anomalyco/blood#pkg/toml` (medium, adopt-donor)<br>`anomalyco/blood#pkg/walk` (medium, adopt-donor)<br>`anomalyco/blood#pkg/yaml` (medium, adopt-donor)<br>`anomalyco/blood#pkg/zip` (low, adopt-donor)<br>`anomalyco/blood#std/bytes` (medium, adopt-donor)<br>`anomalyco/blood#std/crypto` (medium, study-only)<br>`anomalyco/blood#std/json` (medium, adopt-donor)<br>`anomalyco/blood#std/sys` (medium, adopt-donor)<br>`anomalyco/blood#std/time` (medium, adopt-donor)<br>`infinitytmbots/bson.blood` (low, catalog-only)<br>`kaumnen/uq` (medium, adopt-donor)<br>`maria-rcks/bproc` (medium, study-only)<br>`maria-rcks/brep` (low, study-only)<br>`vedantdadhich21/bjsonpath` (medium, adopt-donor) | medium, low | adopt-donor, study-only, catalog-only |
| laputa-systems/xtty | 1 | 0 | `anomalyco/blood#pkg/ui/terminal` (medium, study-only)<br>`orhun/batatui` (low, study-only) | medium, low | study-only |
| joshuarli/big-pile-of-zig | 2 | 5983 | none assessed in this pass | — | — |
| joshuarli/boss | 2 | 30 | none assessed in this pass | — | — |
| joshuarli/extensions | 2 | 323 | `adonm/blood-web` (medium, study-only)<br>`anomalyco/blood-web` (medium, study-only) | medium | study-only |
| joshuarli/img | 2 | 4 | `anomalyco/blood#pkg/image` (medium, adopt-donor)<br>`luisfelipeluis49/blood-pdf` (low, catalog-only) | medium, low | adopt-donor, catalog-only |
| joshuarli/lab | 2 | 107 | none assessed in this pass | — | — |
| joshuarli/niceforge | 2 | 61 | none assessed in this pass | — | — |
| joshuarli/pi-build | 2 | 32 | none assessed in this pass | — | — |
| joshuarli/play | 2 | 3 | `anomalyco/blood-sound` (medium, study-only)<br>`anomalyco/bloodshot` (low, study-only)<br>`bentsignal/vial` (low, study-only) | medium, low | study-only |
| joshuarli/shadowdriver | 2 | 8 | `adonm/blood-web` (medium, study-only)<br>`anomalyco/blood-web` (low, study-only)<br>`anomalyco/blood#pkg/grammar` (low, study-only)<br>`anomalyco/blood#pkg/http` (medium, study-only) | medium, low | study-only |
| joshuarli/view | 2 | 0 | `adonm/blood-font-raster` (low, study-only)<br>`anomalyco/blood#pkg/image` (medium, study-only)<br>`anomalyco/blood#pkg/pdf` (medium, study-only)<br>`ikurotime/blood-pdf` (low, study-only)<br>`prasdud/blood-pdf` (low, catalog-only) | low, medium | study-only, catalog-only |
| laputa-systems/big-pile-of-xsh | 2 | 201 | none assessed in this pass | — | — |
| laputa-systems/cmake-build | 2 | 45 | none assessed in this pass | — | — |
| laputa-systems/ffmpeg-build | 2 | 24 | none assessed in this pass | — | — |
| laputa-systems/fx | 2 | 4 | none assessed in this pass | — | — |
| laputa-systems/mac | 2 | 58 | none assessed in this pass | — | — |
| laputa-systems/node-build | 2 | 28 | none assessed in this pass | — | — |
| laputa-systems/tm | 2 | 1 | `anomalyco/blood#pkg/ui/terminal` (medium, study-only)<br>`orhun/batatui` (low, study-only) | medium, low | study-only |
| laputa-systems/xgit | 2 | 2 | `anomalyco/blood-git` (high, study-only)<br>`anomalyco/blood#pkg/git` (medium, study-only) | high, medium | study-only |
| laputa-systems/xld | 2 | 241 | `anomalyco/blood-benchmarks` (low, catalog-only)<br>`anomalyco/blood#compiler` (medium, study-only)<br>`anomalyco/blood#compiler/query` (low, catalog-only) | low, medium | catalog-only, study-only |
| laputa-systems/xmcp | 2 | 45 | `ZeroSkere/blood-mcp` (high, adopt-donor)<br>`anomalyco/blood#pkg/mcp` (high, adopt-donor)<br>`anomalyco/blood#pkg/mcp/client` (medium, adopt-donor)<br>`anomalyco/blood#pkg/mcp/http` (medium, study-only)<br>`anomalyco/blood#pkg/mcp/oauth` (medium, study-only)<br>`anomalyco/blood#pkg/mcp/stdio` (medium, adopt-donor)<br>`lestercrafton/blood-mcp-http` (high, adopt-donor)<br>`mehdifanai/blood-agent-suite` (low, study-only)<br>`msalexms/blood-mcp` (medium, study-only)<br>`pjtf93/blood-mcp-http` (low, catalog-only) | high, medium, low | adopt-donor, study-only, catalog-only |
| laputa-systems/xnet | 2 | 245 | `anomalyco/blood-p2p` (high, study-only) | high | study-only |
| laputa-systems/xsqlite | 2 | 228 | `adonm/duckblood` (medium, study-only)<br>`anomalyco/blood#pkg/bsqlite` (high, adopt-donor)<br>`grierj/blood-sqlite` (medium, study-only)<br>`pauldix/blood_sql` (low, study-only)<br>`subplanehq/normadb` (low, study-only) | medium, high, low | study-only, adopt-donor |
| laputa-systems/xts | 2 | 135 | `anomalyco/blood#compiler` (medium, study-only)<br>`anomalyco/blood#compiler/emit` (medium, study-only)<br>`anomalyco/blood#compiler/ir` (medium, study-only)<br>`anomalyco/blood#pkg/grammar` (medium, study-only) | medium | study-only |
| laputa-systems/xvmm | 2 | 152 | `MarrowMC/marrow` (low, catalog-only)<br>`maria-rcks/bernel` (low, study-only) | low | catalog-only, study-only |
| laputa-systems/xweb | 2 | 4 | `adonm/blood-web` (low, study-only)<br>`anomalyco/blood-web` (high, study-only)<br>`anomalyco/blood#pkg/html` (medium, study-only) | low, high, medium | study-only |
| laputa-systems/zig-build | 2 | 22 | none assessed in this pass | — | — |
| joshuarli/boxes | outside catalog | 32 | `adonm/blood-inet` (low, study-only)<br>`anomalyco/blood#pkg/http` (low, study-only) | low | study-only |

## Unresolved

| Id | Consumer | Candidate donor | Verification | Reason | Next step |
| --- | --- | --- | --- | --- | --- |
| refresh--consumer-revisions | 41 consumers other than joshuarli/usr, laputa-systems/big-pile-of-xsh, laputa-systems/buildlib, laputa-systems/stuff, laputa-systems/xmcp, laputa-systems/xsh | all | unresolved | Their revisions, file counts and symbols are the 2027-01-01 macOS checkout values. On this host GitHub answered: GitHub access to this repository is not enabled for this session. (HTTP 403) | Read them from a host or session that has these repositories, then compare with language_record in the data. |
| refresh--donor-revisions | all | all 48 donors except anomalyco/blood | unresolved | Donor heads, licenses and sources could not be read again. GitHub answered: GitHub access to this repository is not enabled for this session. (HTTP 403) | Refresh donor heads and re-rate the low-confidence pairs where donor source is readable. |
| refresh--hol-registry | all | hol.org/blood-lang | unresolved | The registry was not reachable: connect_rejected, HTTP 403 (this session's network settings don't allow this host). | Query it from a host that allows it. |

## Per-donor back-links

| Donor | Verification | Revision | License | Packages | Candidate consumers (confidence, disposition) |
| --- | --- | --- | --- | ---: | --- |
| adonm/blood-aws | found-in-snapshot | e03c024e9a36 | Apache-2.0 | 1 | `joshuarli/iac` (medium, study-only) |
| adonm/blood-bm25 | found-in-snapshot | 7da001b27710 | Apache-2.0 | 1 | `joshuarli/stats` (low, study-only) |
| adonm/blood-font-raster | found-in-snapshot | 9f78a7db8f50 | Apache-2.0 | 1 | `joshuarli/view` (low, study-only) |
| adonm/blood-inet | found-in-snapshot | 65245e506887 | Apache-2.0 | 1 | `joshuarli/boxes` (low, study-only)<br>`joshuarli/iac` (medium, study-only) |
| adonm/blood-just | found-in-snapshot | 32c4043744c3 | Apache-2.0 | 1 | `laputa-systems/buildlib` (medium, adopt-donor)<br>`laputa-systems/stuff` (low, catalog-only) |
| adonm/blood-wayland-shm | found-in-snapshot | 1468aa312c12 | Apache-2.0 | 1 | `laputa-systems/tinyland` (medium, study-only) |
| adonm/blood-web | found-in-snapshot | 91c393fc755b | Apache-2.0 | 10 | `joshuarli/extensions` (medium, study-only)<br>`laputa-systems/manganese` (medium, study-only)<br>`joshuarli/shadowdriver` (medium, study-only)<br>`laputa-systems/xweb` (low, study-only) |
| adonm/duckblood | found-in-snapshot | dd3deef1f9ea | Apache-2.0 | 10 | `laputa-systems/xsqlite` (medium, study-only) |
| anomalyco/blood | verified-in-pinned-monorepo | c28f09053cb2 | MIT | 207 | `joshuarli/boxes` #pkg/http (low, study-only)<br>`laputa-systems/forge` #compiler (medium, study-only)<br>`laputa-systems/forge` #compiler/query (medium, study-only)<br>`laputa-systems/freight` #compiler (medium, study-only)<br>`laputa-systems/freight` #compiler/query (medium, study-only)<br>`joshuarli/iac` #pkg/http (medium, study-only)<br>`joshuarli/img` #pkg/image (medium, adopt-donor)<br>`laputa-systems/manganese` #pkg/grammar (medium, study-only)<br>`laputa-systems/manganese` #pkg/html (medium, study-only)<br>`laputa-systems/manganese` #pkg/ui/web (medium, study-only)<br>`joshuarli/shadowdriver` #pkg/grammar (low, study-only)<br>`joshuarli/shadowdriver` #pkg/http (medium, study-only)<br>`laputa-systems/tm` #pkg/ui/terminal (medium, study-only)<br>`joshuarli/view` #pkg/image (medium, study-only)<br>`joshuarli/view` #pkg/pdf (medium, study-only)<br>`laputa-systems/xgit` #pkg/git (medium, study-only)<br>`laputa-systems/xld` #compiler (medium, study-only)<br>`laputa-systems/xld` #compiler/query (low, catalog-only)<br>`laputa-systems/xmcp` #pkg/mcp (high, adopt-donor)<br>`laputa-systems/xmcp` #pkg/mcp/client (medium, adopt-donor)<br>`laputa-systems/xmcp` #pkg/mcp/http (medium, study-only)<br>`laputa-systems/xmcp` #pkg/mcp/oauth (medium, study-only)<br>`laputa-systems/xmcp` #pkg/mcp/stdio (medium, adopt-donor)<br>`laputa-systems/xsh` #pkg/regex (medium, adopt-donor)<br>`laputa-systems/xsh` #pkg/tar (medium, adopt-donor)<br>`laputa-systems/xsh` #pkg/toml (medium, adopt-donor)<br>`laputa-systems/xsh` #pkg/walk (medium, adopt-donor)<br>`laputa-systems/xsh` #pkg/yaml (medium, adopt-donor)<br>`laputa-systems/xsh` #pkg/zip (low, adopt-donor)<br>`laputa-systems/xsh` #std/bytes (medium, adopt-donor)<br>`laputa-systems/xsh` #std/crypto (medium, study-only)<br>`laputa-systems/xsh` #std/json (medium, adopt-donor)<br>`laputa-systems/xsh` #std/sys (medium, adopt-donor)<br>`laputa-systems/xsh` #std/time (medium, adopt-donor)<br>`laputa-systems/xsqlite` #pkg/bsqlite (high, adopt-donor)<br>`laputa-systems/xts` #compiler (medium, study-only)<br>`laputa-systems/xts` #compiler/emit (medium, study-only)<br>`laputa-systems/xts` #compiler/ir (medium, study-only)<br>`laputa-systems/xts` #pkg/grammar (medium, study-only)<br>`laputa-systems/xtty` #pkg/ui/terminal (medium, study-only)<br>`laputa-systems/xweb` #pkg/html (medium, study-only) |
| anomalyco/blood-benchmarks | found-in-snapshot | 0e90979cd3e1 | MIT | 48 | `laputa-systems/forge` (medium, study-only)<br>`laputa-systems/freight` (low, study-only)<br>`laputa-systems/xld` (low, catalog-only) |
| anomalyco/blood-git | verified-exact-repo | 42a6b3f00fcd | MIT | 3 | `laputa-systems/xgit` (high, study-only) |
| anomalyco/blood-p2p | verified-exact-repo | 86eaf73502f3 | MIT | 16 | `laputa-systems/xnet` (high, study-only) |
| anomalyco/blood-sound | verified-exact-repo | 71e07d33c9dd | MIT | 11 | `joshuarli/play` (medium, study-only) |
| anomalyco/blood-watch | verified-exact-repo | 405932fd8ca8 | MIT | 4 | `laputa-systems/buildlib` (low, catalog-only)<br>`laputa-systems/stuff` (medium, study-only) |
| anomalyco/blood-web | verified-exact-repo | 3d09b9d3a209 | MIT | 59 | `joshuarli/extensions` (medium, study-only)<br>`joshuarli/shadowdriver` (low, study-only)<br>`laputa-systems/xweb` (high, study-only) |
| anomalyco/bloodshot | verified-exact-repo | ac83b8d89543 | MIT | 8 | `joshuarli/play` (low, study-only) |
| bentsignal/vial | found-in-snapshot | aba8c2efa427 | MIT | 6 | `joshuarli/play` (low, study-only) |
| danieljvdm/dracula | found-in-snapshot | 8407c638d668 | MIT | 12 | `joshuarli/usr` (low, study-only)<br>`laputa-systems/xd` (medium, study-only)<br>`laputa-systems/xfx` (medium, study-only) |
| galfrevn/typ0 | found-in-snapshot | 9f8044bb7a8f | Apache-2.0 | 1 | `joshuarli/usr` (low, study-only)<br>`laputa-systems/xd` (low, catalog-only)<br>`laputa-systems/xfx` (low, retain-owned) |
| grierj/blood-sqlite | found-in-snapshot | 5b34b4226e80 | MIT | 4 | `laputa-systems/xsqlite` (medium, study-only) |
| guizmaii-opensource/blood-aws | found-in-snapshot | f53b55b16971 | Apache-2.0 | 15 | `joshuarli/iac` (medium, study-only) |
| Hebilicious/jsonschema-blood | found-in-snapshot | 26eb463591af | MIT | 1 | `laputa-systems/xsh` (medium, adopt-donor) |
| ikurotime/blood-pdf | found-in-snapshot | 171e1365bc5a | NOASSERTION | 1 | `joshuarli/view` (low, study-only) |
| infinitytmbots/bson.blood | found-in-snapshot | 0c0683715795 | MIT | 1 | `laputa-systems/xsh` (low, catalog-only) |
| Joseluk/bgpu | found-in-snapshot | 7bcc2f3e5b12 | MIT | 23 | `laputa-systems/tinyland` (medium, study-only) |
| kaumnen/uq | found-in-snapshot | eb7ae2a31b16 | MIT | 1 | `laputa-systems/xsh` (medium, adopt-donor) |
| lestercrafton/blood-mcp-http | verified-exact-repo | 4aef328736dc | MIT OR Apache-2.0 | 2 | `laputa-systems/xmcp` (high, adopt-donor) |
| luisfelipeluis49/blood-pdf | found-in-snapshot | 9ef8df7d6a9a | MIT | 2 | `joshuarli/img` (low, catalog-only) |
| magimetal/blood-codemode | verified-exact-repo | e90578eab9d0 | Apache-2.0 | 2 | `joshuarli/usr` (medium, study-only)<br>`laputa-systems/xd` (low, study-only)<br>`laputa-systems/xfx` (medium, study-only) |
| maria-rcks/bernel | found-in-snapshot | 5b50f68b3eaf | MIT | 1 | `laputa-systems/xvmm` (low, study-only) |
| maria-rcks/bproc | found-in-snapshot | c7cdd3166d6d | MIT | 1 | `joshuarli/stats` (medium, study-only)<br>`laputa-systems/xsh` (medium, study-only) |
| maria-rcks/brep | found-in-snapshot | 41a988a7dba2 | GPL-3.0 | 3 | `laputa-systems/xsh` (low, study-only) |
| MarrowMC/marrow | found-in-snapshot | 97a65ef79842 | MIT | 67 | `laputa-systems/xvmm` (low, catalog-only) |
| mehdifanai/blood-acp | verified-exact-repo | 6f22c0481b31 | MIT | 1 | `joshuarli/usr` (medium, study-only)<br>`laputa-systems/xd` (low, study-only)<br>`laputa-systems/xfx` (high, adopt-donor) |
| mehdifanai/blood-agent-suite | verified-exact-repo | 9dd0b5fd733e | MIT | 8 | `laputa-systems/xmcp` (low, study-only) |
| msalexms/blood-mcp | found-in-snapshot | 8af4793a1f43 | MIT | 1 | `laputa-systems/xmcp` (medium, study-only) |
| ngutman/diskpulse | found-in-snapshot | 122b677365e3 | MIT | 1 | `joshuarli/stats` (medium, study-only) |
| NusretOzates/blood-jsonschema | found-in-snapshot | ad7d15feac4c | MIT | 1 | `laputa-systems/xsh` (low, study-only) |
| orhun/batatui | found-in-snapshot | 148b86ce2f21 | MIT | 1 | `laputa-systems/tm` (low, study-only)<br>`laputa-systems/xtty` (low, study-only) |
| pauldix/blood_sql | verified-exact-repo | fdb533d9c35a | Apache-2.0 | 23 | `laputa-systems/forge` (low, catalog-only)<br>`laputa-systems/xsqlite` (low, study-only) |
| phil65/acp-blood | found-in-snapshot | 086f03b2f5ef | MIT | 2 | `laputa-systems/xfx` (low, study-only) |
| pjtf93/blood-mcp-http | verified-exact-repo | cbf88fa0ccb3 | MIT | 2 | `laputa-systems/xmcp` (low, catalog-only) |
| prasdud/blood-pdf | found-in-snapshot | ab72cea947e9 | MIT | 1 | `joshuarli/view` (low, catalog-only) |
| sauryagur/bloodtop | found-in-snapshot | ec7c617be60e | MIT | 1 | `joshuarli/stats` (medium, study-only) |
| spinualexandru/libwayland-blood | found-in-snapshot | 7f6d8ed79e17 | NOASSERTION | 6 | `laputa-systems/tinyland` (medium, study-only) |
| subplanehq/normadb | verified-exact-repo | 54b1e70cab08 | NOASSERTION | 26 | `laputa-systems/xsqlite` (low, study-only) |
| tryalan-ai/bpip | found-in-snapshot | 2c30c4bdbd46 | MIT | 1 | `laputa-systems/buildlib` (medium, study-only)<br>`laputa-systems/stuff` (low, study-only) |
| vedantdadhich21/bjsonpath | found-in-snapshot | 14fac08c87dc | MIT | 1 | `laputa-systems/xsh` (medium, adopt-donor) |
| ZeroSkere/blood-mcp | verified-exact-repo | 773cbb06446d | MIT | 4 | `laputa-systems/xmcp` (high, adopt-donor) |

## Mapped capability sources

Only capability sources with at least one mapped consumer are listed; the full inventory is in `corpus/blood/capabilities.json`.

| Source | Packages | Blood version | Revision | Consumers served | Capabilities |
| --- | ---: | --- | --- | --- | --- |
| adonm/blood-aws | 1 | 0.0.22 | e03c024e9a36 | joshuarli/iac | AWS Signature Version 4 (AWS4-HMAC-SHA256) request signer; S3 ListObjectsV2/multipart XML helpers; Amazon S3 Tables ARN/control-plane/Iceberg REST catalog helpers; multi-cloud URI resolver (hf://, gs://, ...) (+1 more) |
| adonm/blood-bm25 | 1 | 0.0.22 | 7da001b27710 | joshuarli/stats | Okapi BM25 full-text search index backed by Roaring bitmap postings; positional phrase/slop matching, prefix and fuzzy queries, Zstd-compressed portable segments (+1 more) |
| adonm/blood-font-raster | 1 | 0.0.28 | 9f78a7db8f50 | joshuarli/view | TrueType/OpenType/WOFF font engine: AA Bezier glyph rasterizer, ShapedRunCache, GlyphCache, CSS FaceSet over blood-woff/fibrin; caps: [], zero FFI, zero unsafe; archived and consolidated into adonm/blood-font pkg/font_raster |
| adonm/blood-inet | 1 | 0.0.22 | 65245e506887 | joshuarli/boxes, joshuarli/iac | IPv4 and IPv6 CIDR parsing, RFC 5952 canonical formatting, containment, overlap and subnet math; caps: [], zero runtime dependencies, zero FFI |
| adonm/blood-just | 1 | 0.0.22 or later (snapshot readme) | 32c4043744c3 | laputa-systems/buildlib, laputa-systems/stuff | pure-Blood drop-in implementation of just 1.60.0: recipes, [parallel] deps/--jobs, POSIX signal supervision, [continue], expressions, modules, dotenv; formatting, JSON dumping, shell completions, man page, changelog and recipe caching (+1 more) |
| adonm/blood-wayland-shm | 1 | 0.0.30 | 1468aa312c12 | laputa-systems/tinyland | header-free dlopen C23 Wayland wl_shm + CSD ui.WindowHost/ui.engine.Backend implementation; dirty-rect SIMD BGRA8 software compositor with FrameDamageTracker and wl_surface_damage_buffer partial damage (+1 more) |
| adonm/blood-web | 10 | 0.0.30 | 91c393fc755b | joshuarli/extensions, joshuarli/shadowdriver, laputa-systems/manganese, laputa-systems/xweb | pure-Blood zero-unsafe zero-FFI browser/web platform engine workspace (12 coupled packages at HEAD, 10 package manifests at snapshot); HTML5, CSS3/4/5, layout, paint, DOM/CSSOM/Shadow DOM/Observers/Custom Elements/Web Animations/Streams/Fetch/Canvas2D/IndexedDB/Workers (+2 more) |
| adonm/duckblood | 10 | 0.0.28 | dd3deef1f9ea | laputa-systems/xsqlite | vectorized columnar SQL OLAP + geospatial engine (DataChunk, SIMD/SWAR kernels, morsel parallelism, Parquet/CSV/JSON/Arrow IPC); embedded pure-Blood extensions, GeoParquet/GPKG/geo drivers, sharded S3-FIFO object cache (+1 more) |
| anomalyco/blood | 207 | pinned v0.0.30 source c28f0905 (seed v0.0.29) | c28f09053cb2 | joshuarli/boxes, joshuarli/iac, joshuarli/img, joshuarli/shadowdriver, joshuarli/view, laputa-systems/forge, laputa-systems/freight, laputa-systems/manganese, laputa-systems/tm, laputa-systems/xgit, laputa-systems/xld, laputa-systems/xmcp, laputa-systems/xsh, laputa-systems/xsqlite, laputa-systems/xts, laputa-systems/xtty, laputa-systems/xweb | Blood compiler pipeline: syntax, ingest, resolve, check, derive, comptime, cfg, own, prove, bir/ir, codegen, emit, llvm, asm, link, store_v2, query engine, codec, drive, lint, lsp, runner; stdlib and 133 pkg packages (bsqlite, sql/sqlite/pg, git, grammar, mcp with client/http/oauth/stdio, http/h3/tls, tls, quic, grpc, pdf, image, bitmap, audio, terminal, tui, ui/terminal/web, html, syntax, verify, jsonrpc, ...) (+1 more) |
| anomalyco/blood-benchmarks | 48 | 0.0.29 | 0e90979cd3e1 | laputa-systems/forge, laputa-systems/freight, laputa-systems/xld | reproducible zero-unsafe Blood benchmarks against Rust, C, C++, Go and Zig; suites for CLBG kernels, compile-time, brotli, csv, http, image, json, parquet, pdf-toolkit, proto, regex, scheduler, toml, wasm-opt, wireguard, workflows-10k, zlib, zstd (+1 more) |
| anomalyco/blood-git | 3 | 0.0.30 | 42a6b3f00fcd | laputa-systems/xgit | clean-room pure-Blood Git engine and CLI (bgit): 117 commands (115 Git subcommands + help/version); two packages: core/ reusable zero-FFI Git library and cli/ parallel command-line frontend (plus tests/oracle) (+1 more) |
| anomalyco/blood-p2p | 16 | 0.0.28 | 86eaf73502f3 | laputa-systems/xnet | 16 packages: 8 pure sans-IO core packages (p2p_core, p2p_stun, p2p_dtls, p2p_sctp, p2p_ice, p2p_relay, p2p_conn, p2p_pair) and 8 verification/host adapters; STUN/TURN/ICE/DTLS 1.2/SCTP/DCEP/relay/pairing/connection-migration state machines and codecs; dual-stack IPv4/IPv6 + SSRF checks; Ed25519 pairing tokens (+2 more) |
| anomalyco/blood-sound | 11 | 0.0.30 | 71e07d33c9dd | joshuarli/play | code-first sound studio: physically modeled instruments, synthesis, vocal repair, effects, mastering; 130 plugins (31 instruments, 99 effects) from zero-allocation kernels targeting CLAP, VST3, AUv2, LV2 (+2 more) |
| anomalyco/blood-watch | 4 | 0.0.22 | 405932fd8ca8 | laputa-systems/buildlib, laputa-systems/stuff | tracks public Blood repositories on GitHub, deduplicating identical .blood files across repos; publishes hourly counts, daily history snapshots, charts, CSV/JSON downloads and an Open Graph PNG/TrueType card (+1 more) |
| anomalyco/blood-web | 59 | 0.0.30 | 3d09b9d3a209 | joshuarli/extensions, joshuarli/shadowdriver, laputa-systems/xweb | typed direct-to-bytes SSR (web.page_bytes/web.page, SsrSink) and web.http (gzip SSR, precompressed static, SSE, CSRF, RPC, auth); zero-import wasm32 islands (bw_call) with no wasm-bindgen, no Node, no npm, no Vite in the build (+2 more) |
| anomalyco/blood:compiler | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/forge, laputa-systems/freight, laputa-systems/xld, laputa-systems/xts | Blood compiler pipeline in Blood: syntax, ingest, resolve, check, derive, comptime, cfg, own, prove, bir/ir, codegen, emit, llvm, asm, link, store_v2, query, codec, drive, diag, lint, lsp, runner |
| anomalyco/blood:compiler/emit | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xts | Blood compiler code generation/emission/LLVM/asm/link subsystem (compiler/emit, codegen, llvm, asm, link, including wasm32 runtime modules) |
| anomalyco/blood:compiler/ir | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xts | Blood compiler IR/BIR/CFG/ownership/proof subsystem (compiler/ir, bir, cfg, own, prove) |
| anomalyco/blood:compiler/query | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/forge, laputa-systems/freight, laputa-systems/xld | Blood compiler store and query engine subsystem (compiler/query with store_v2/codec); incremental query/session/dag/scc/reach/frontier/wave modules |
| anomalyco/blood:pkg/bsqlite | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsqlite | SQLite 3 file reader, transaction engine and WAL writer; reads real DB files and uncheckpointed WAL frames; runs SQL scripts, edits B-trees page by page, publishes via rollback journals or WAL transactions (+1 more) |
| anomalyco/blood:pkg/git | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xgit | read-only local Git library in pure Blood: Oid SHA-1/SHA-256, Repo/discover/open, object store, packs, index v2-v4, refs, rev_parse, Walk, merge_base, tree/index/worktree diff, status, walk.Ignore; modules oid, repo, index, pack, object, refs, rev, diff, status (+1 more) |
| anomalyco/blood:pkg/grammar | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | joshuarli/shadowdriver, laputa-systems/manganese, laputa-systems/xts | constrained-decoding engine with C11 shared-library ABI (bg_*): JSON Schema, regular expressions, EBNF grammars, structural tags; include/blood_grammar.h, build.sh, test_capi.c |
| anomalyco/blood:pkg/html | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/manganese, laputa-systems/xweb | WHATWG HTML character reference decoding; sealed Html/Css/Js/Url types, Srcset, Css.Value, Style, Attr/Attrs; context-aware html"..." interpolators and escapers |
| anomalyco/blood:pkg/http | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | joshuarli/boxes, joshuarli/iac, joshuarli/shadowdriver | HTTP/1.1 and HTTP/2 clients and servers, HPACK, TLS 1.3 over pkg/tls, routing, forms, cookies, HTML and SSE; TLS/crypto used by pkg/http is early pre-alpha and unaudited |
| anomalyco/blood:pkg/image | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | joshuarli/img, joshuarli/view | decode returns tightly packed straight RGBA; PNG/JPEG/GIF/WebP/BMP decode and encode; thumbnails; libpng/Pillow/libjpeg-turbo parity caps; pure Blood decode/encode, caps: [] |
| anomalyco/blood:pkg/mcp | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xmcp | sans-I/O Model Context Protocol server core (namespace mcp, caps: []) layered on pkg/jsonrpc; dual-era versions 2025-06-18, 2025-11-25, 2026-07-28 (stateless modern server/discover) (+1 more) |
| anomalyco/blood:pkg/mcp/client | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xmcp | mcp.client: pure-Blood, zero-unsafe, sans-I/O dual-era Model Context Protocol (MCP) client core layered on pkg/mcp and pkg/jsonrpc (namespace mcp.client). |
| anomalyco/blood:pkg/mcp/http | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xmcp | Blood's cryptography and TLS are EARLY PRE-ALPHA and UNAUDITED. Do not use them in production. Their APIs will change.  mcp.http: pure-Blood, zero-unsafe MCP Streamable HTTP server and SSE framing core, plus a live Streamable HTTP client over caller-provided http.Client and a pkg/http server |
| anomalyco/blood:pkg/mcp/oauth | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xmcp | Blood's cryptography and TLS are EARLY PRE-ALPHA and UNAUDITED. Do not use them in production. Their APIs will change. PKCE S256 uses std.crypto.sha256 and callback state verification uses std.crypto.ct_eq.  mcp.oauth: pure-Blood, zero-unsafe, sans-I/O MCP Authorization (OAuth 2.1, 2026-07-28) |
| anomalyco/blood:pkg/mcp/stdio | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xmcp | bounded newline-delimited JSON-RPC transport for mcp.Session over std.sys.Stdio (caps: [.Stdio]) |
| anomalyco/blood:pkg/pdf | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | joshuarli/view | PDF 1.4-1.7 lexing, parsing, structural validation, bounded raw text extraction and page split/merge serialization; alpha, caps: [], zero FFI |
| anomalyco/blood:pkg/regex | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | A pure Blood regular expression engine. It needs no capabilities or FFI. A splitter is compiled once into a `Scanner` (a pattern it can't compile fails `regex.Refused`) and then |
| anomalyco/blood:pkg/tar | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | `tar.Reader` accepts arbitrary chunks of USTAR, GNU or PAX. `tar.Writer` emits those formats into a caller-owned batch. Neither needs filesystem or process access |
| anomalyco/blood:pkg/toml | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | Parse, validate, edit (comment-preserving), and format TOML 1.1 (and strict TOML 1.0 via `toml.Spec.V1_0`) in pure Blood. The package requires no capabilities or foreign libraries. It keeps table entries in document order, including when a later |
| anomalyco/blood:pkg/ui/terminal | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/tm, laputa-systems/xtty | embeddable terminal pane widget library on pkg/vt, ui, ui/tokens, color, image, pty, http; functional core session/input/links/workspaces/shell_hooks; pure render; LocalSession/WsSession transport; kitty media and OSC 133 hooks |
| anomalyco/blood:pkg/ui/web | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/manganese | browser host adapter for ui.App (namespace ui.web; caps: []): zero-import growable 12-plane frame snapshot, accessibility projection, portal placement, input/edit bridge and browser JavaScript modules |
| anomalyco/blood:pkg/walk | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | The shared directory walk behind `bgrep`, `bfd`, `bdu`, and `blood-loc`, in pure Blood. For streaming serial walks, a caller pulls one `Entry` at a time without a second walker; for parallel |
| anomalyco/blood:pkg/yaml | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | Pure-Blood, zero-`unsafe` YAML 1.2.2 parser and emitter (`namespace yaml`, no capabilities required, no FFI). |
| anomalyco/blood:pkg/zip | 1 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | Pure-Blood bounded ZIP container reader and deterministic writer (`caps: []`). It uses `std.compress.deflate` for raw DEFLATE (method 8), `std.compress.deflate.deflate` for writing, |
| anomalyco/blood:std/bytes | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | owned and shared byte buffers, integer packing, hex, byte sets and scans |
| anomalyco/blood:std/crypto | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | sha1, sha256, sha512, sha3, blake2, hmac, hkdf, pbkdf2, argon2, scrypt, aes-gcm, chacha20-poly1305, ed25519, x25519 |
| anomalyco/blood:std/json | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | strict RFC 8259: typed decode/encode, ordered dynamic Value, parse-once Doc tape, pretty writer, pointer patch, schema derivation |
| anomalyco/blood:std/sys | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | process launch, wait, batches and which; atomic files, locks, bounded reads and stat; environment maps and child overlays; signals; sockets; io_uring |
| anomalyco/blood:std/time | 0 | pinned v0.0.30 source c28f0905 | c28f09053cb2 | laputa-systems/xsh | civil dates, durations, monotonic timers, RFC 3339 parse and format, UTC offsets |
| anomalyco/bloodshot | 8 | 0.0.30 | ac83b8d89543 | joshuarli/play | code-first film studio: 3D modeling, path tracing, editing, sound mixing in one Blood codebase; each film compiles to ~5 MB native binary; deterministic offline frame rendering across machines (+2 more) |
| bentsignal/vial | 6 | unspecified | aba8c2efa427 | joshuarli/play | native Windows screen capture/clip/record app for games; small native Blood app |
| danieljvdm/dracula | 12 | unspecified (fetches Blood in make demo) | 8407c638d668 | joshuarli/usr, laputa-systems/xd, laputa-systems/xfx | resumable agent engine: agents stop, wait and resume; typed tools, approval gates, SQLite recovery; agent/ package plus lab checks/core/process/sqlite, native http/sqlite, examples (12 package manifests at snapshot) |
| galfrevn/typ0 | 1 | 0.0.20 | 9f8044bb7a8f | joshuarli/usr, laputa-systems/xd, laputa-systems/xfx | lightweight terminal coding agent: explore code, try fixes in parallel, review changes before commit; CLI agent in Blood 0.0.20 with LLVM 23 |
| grierj/blood-sqlite | 4 | 0.0.28 | 5b34b4226e80 | laputa-systems/xsqlite | standalone SQLite engine and typed SQL adapter in pure Blood: read/write SQLite files, ordered index scans, validated writes; pkg/bsqlite engine, pkg/sql/sqlite adapter, apps/bsqlite CLI (4 package manifests at snapshot) (+1 more) |
| guizmaii-opensource/blood-aws | 15 | 0.0.29 | f53b55b16971 | joshuarli/iac | unofficial AWS SDK for Blood generated from AWS Smithy models on the AWS Common Runtime (CRT); client for every AWS service; snapshot includes s3, dynamodb, ec2, iam, lambda + runtime, eventbridge, scheduler, sns, sqs, sts, bedrockruntime, xray (15 package manifests at snapshot; 47 at current HEAD) (+1 more) |
| Hebilicious/jsonschema-blood | 1 | unspecified | 26eb463591af | laputa-systems/xsh | JSON Schema Draft 2020-12 validator: schema compilation, validation, number semantics, URI resolution, format validation; 1,300/1,300 required Draft 2020-12 suite across 46 files; arbitrary-precision decimal; $dynamicRef/$vocabulary/unevaluated* (+1 more) |
| ikurotime/blood-pdf | 1 | 0.0.19 | 171e1365bc5a | joshuarli/view | PDF reader in Blood: opens file, interprets each page and draws it pixel by pixel; 2.2 MB single binary on macOS |
| infinitytmbots/bson.blood | 1 | 0.0.21 | 0c0683715795 | laputa-systems/xsh | BSON and MongoDB Extended JSON codecs: RawDocument zero-copy reads, Document builder, @derive(bson.Model) struct decoding; BSON corpus tests and generated docs; vendored slice already in corpus/blood/vendor |
| Joseluk/bgpu | 23 | 0.0.23+ | 7bcc2f3e5b12 | laputa-systems/tinyland | graphics and compute API written in Blood and ported from wgpu; one API for desktop GPUs and browser; bgpu-core/types/hal/metal/vk/d3d12/gl/window/workers-web/native, bnaga WGSL translation, examples and parity/GPU tests |
| kaumnen/uq | 1 | 0.0.21 | eb7ae2a31b16 | laputa-systems/xsh | command-line processor for YAML, JSON, XML, TOML and more that changes one line and leaves the rest alone (format-preserving edit); CLI query/edit tool |
| lestercrafton/blood-mcp-http | 2 | 0.0.25 | 4aef328736dc | laputa-systems/xmcp | zero-capability linear-typed MCP Streamable HTTP protocol engine across 2025-03-26/2025-06-18/2025-11-25/2026-07-28, stateful and stateless server/discover; bounded CLI, loopback HTTP bridge (Python companion), stdio MCP server; linear ResponsePermit/SessionLease guarantees (+2 more) |
| luisfelipeluis49/blood-pdf | 2 | 0.0.22 | 9ef8df7d6a9a | joshuarli/img | HTML + CSS to PDF without a browser; ~0.33 MB WebAssembly file plus JS glue for Cloudflare Workers, Node, Deno, Bun and browsers; npm package @pdfs/blood-pdf |
| magimetal/blood-codemode | 2 | 0.0.30 | e90578eab9d0 | joshuarli/usr, laputa-systems/xd, laputa-systems/xfx | Code Mode: run a JavaScript function body in a child process through the PsychoScript engine and call named Blood functions in the parent; returns JSON result plus console output; child crash isolation; options compute_ms, max_heap_bytes, max_message_bytes; JSON depth/safe-int coercion (+1 more) |
| maria-rcks/bernel | 1 | unspecified | 5b50f68b3eaf | laputa-systems/xvmm | kernel that runs Linux programs, written in Blood: boots in a VM, uses all processors, has ext4, terminals, users and a young network; early work: missing syscalls fail |
| maria-rcks/bproc | 1 | 0.0.22 | c7cdd3166d6d | joshuarli/stats, laputa-systems/xsh | 26 Linux process, scheduling, network and storage tools compiled into one static binary (taskset, flock, renice, setsid, ionice, fuser, findmnt, lsblk, netstat, pstree, vmstat, ...); invoked as bproc NAME or through symlink names |
| maria-rcks/brep | 3 | 0.0.22 | 41a988a7dba2 | laputa-systems/xsh | GNU grep and find for Linux rewritten in Blood, plus a native ripgrep subset on the same matching engine; documented supported options and limitations in docs/guide.md |
| MarrowMC/marrow | 67 | unspecified | 97a65ef79842 | laputa-systems/xvmm | standalone native Minecraft mod loader in Blood: native Blood execution, compact .clot modpacks, deny-by-default sandboxing; attaches directly to unmodified vanilla Minecraft with zero Forge/Fabric/NeoForge/ASM/Mixin (+1 more) |
| mehdifanai/blood-acp | 1 | 0.0.28 | 6f22c0481b31 | joshuarli/usr, laputa-systems/xd, laputa-systems/xfx | ACP v1 SDK: fused single-pass RFC 8259 NDJSON framing, envelope/initialize/newSession/prompt/loadSession codecs, u64\|str RequestId profile; PathJail workspace enforcement + algebraic-effect capability sandboxing (FsReadCap, FsWriteCap, TerminalCap, AuthCap, PermissionCap) (+2 more) |
| mehdifanai/blood-agent-suite | 8 | 0.0.28 | 9dd0b5fd733e | laputa-systems/xmcp | six caps:[] agent/control-plane engines: dap, agui, ucan (linear DelegationPermit UCAN attenuation), statechart, intoto (DSSE), agent_mesh; 0-import 6-export WebAssembly C-ABI module plus native CLI wrapper (+1 more) |
| msalexms/blood-mcp | 1 | 0.0.19 (snapshot); 0.0.26 (current HEAD) | 8af4793a1f43 | laputa-systems/xmcp | MCP server library for Blood written from the specification: tools/resources/prompts over stdio or Streamable HTTP; single package; Linux/Windows badge at current HEAD |
| ngutman/diskpulse | 1 | 0.0.19 (snapshot) | 122b677365e3 | joshuarli/stats | local-only read-only-by-default macOS storage radar and interactive APFS snapshot explorer; real-time explanation of disk growth; Swift + Blood hybrid (snapshot bloodShare ~0.10) |
| NusretOzates/blood-jsonschema | 1 | unspecified | ad7d15feac4c | laputa-systems/xsh | zero-capability JSON Schema Draft 2020-12 meta-validator and instance validator; small single-package implementation (3 snapshot files) |
| orhun/batatui | 1 | 0.0.19 | 148b86ce2f21 | laputa-systems/tm, laputa-systems/xtty | terminal UI library port of Ratatui to Blood (widgets, layout, rendering, terminal backends) |
| pauldix/blood_sql | 23 | unspecified (early, no release) | fdb533d9c35a | laputa-systems/forge, laputa-systems/xsqlite | SQL parser and vectorized query engine with Apache DataFusion semantics (error texts and EXPLAIN included); reads Parquet, Arrow IPC, CSV, NDJSON and Avro; returns Arrow record batches (+1 more) |
| phil65/acp-blood | 2 | 0.0.21 | 086f03b2f5ef | laputa-systems/xfx | ACP v1 types, codecs, agents and clients for Blood (2 package manifests at snapshot; 3 at current HEAD) |
| pjtf93/blood-mcp-http | 2 | unspecified | cbf88fa0ccb3 | laputa-systems/xmcp | MCP over HTTP for Blood servers; minimal workspace (2 package.blood manifests, 12 files) |
| prasdud/blood-pdf | 1 | 0.0.22 | ab72cea947e9 | joshuarli/view | plain-text extractor and parser for digital PDFs (PDF in, UTF-8 text out) with CLI; aims at maximum pages per second |
| sauryagur/bloodtop | 1 | 0.0.21 | ec7c617be60e | joshuarli/stats | Linux terminal system monitor: CPU, memory, disks and network traffic plus sortable process tree; process inspector for command, runtime, threads and I/O |
| spinualexandru/libwayland-blood | 6 | 0.0.19 (snapshot); 0.0.27 (current HEAD) | 7f6d8ed79e17 | laputa-systems/tinyland | Blood port of libwayland 1.26.90 for Linux: client, server, cursor, EGL libraries and wayland-scanner; C programs run on it without recompilation; shared libraries keep upstream names, symbols and struct layouts (+1 more) |
| subplanehq/normadb | 26 | unspecified | 54b1e70cab08 | laputa-systems/xsqlite | engine packages for storage, graph, vector, text, permissions, query, writer and verification; verify/ packages for commits and storage |
| tryalan-ai/bpip | 1 | unspecified | 2c30c4bdbd46 | laputa-systems/buildlib, laputa-systems/stuff | drop-in pip implementation in Blood (~2.8 MB native binary); environment inspection, dependency resolution and wheel installation targeting pip 26.x CLI/output compatibility (+1 more) |
| vedantdadhich21/bjsonpath | 1 | 0.0.20 | 14fac08c87dc | laputa-systems/xsh | RFC 9535 JSONPath implemented from scratch in Blood; 753/753 JSONPath CTS compliance; 2.75x faster than Rust serde_json_path per README |
| ZeroSkere/blood-mcp | 4 | 0.0.28 | 773cbb06446d | laputa-systems/xmcp | capability-safe MCP SDK/client/server harness layered on Blood official pkg/mcp, pkg/jsonrpc and pkg/verify; dual-era MCP 2026-07-28 + 2025-11-25 client/server; sans-I/O ClientSession and linear subprocess StdioClient (+2 more) |

## Notes

- Call every pair a **candidate donor** / potential implementation, design or contract transfer; never a drop-in replacement.
- Donor package counts count `package.blood` manifests in the cited revision tree (except `anomalyco/blood`, which records all package.blood manifests in the pinned tree). Monorepo sources are keyed `anomalyco/blood:<path>` in `corpus/blood/capabilities.json` and summarized by `anomalyco/blood`.
- Crypto-bearing donors (`anomalyco/blood-p2p`, `pkg/tls`, `pkg/http`, TLS-using packages, `blood-agent-suite`) remain study-only until independent security audit.
- `maria-rcks/brep` is GPL-3.0 and `spinualexandru/libwayland-blood` / `ikurotime/blood-pdf` have unconfirmed licenses; all three are study-only unless licensing is cleared.
- Preparation-only pass: no builds, qualification runs, frontier sweeps, pin promotion or consumer changes were performed.
