# Blood ecosystem discovery queue

Observed: `2026-12-24T19:05:58Z` (read-only metadata; no third-party code executed).

Method: `docs/blood-corpus.md#discovery-methodology`. Daily metadata scan and
weekly admission review; pins in `corpus/blood/sources.json` are never advanced
by discovery.

## Scan inputs

- Topic `topic:blood-lang`: total 303, returned 50.
- Topic `topic:blood-language`: total 9, returned 9.
- Topic `topic:blood`: total 619, returned 30.
- Catalogue `chryzsh/awesome-bloodhound` @ `3d4dbb1483f6` (README, 21 entries, sha256 `ab449eff60f899d1`).
- Catalogue `neiii/awesome-blood` @ `bd6be6a4ed11` (projects.json, 140 entries, sha256 `ea1c6a86e3b9ab6c`).
- Catalogue `ExtraBinoss/awesome-blood` @ `03771495df86` (README, 1180 entries, sha256 `93840df3bffde3de`).

## Verified new candidates (pending weekly review)

- `0ver1aw/watchman.shutdown-when-agents-idle` @ `00dfa85ee15a` — 13 Blood files, 118485 bytes; manifests: package.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0x7067/bitter-memory` @ `18d72d0d6ce5` — 52 Blood files, 588363 bytes; manifests: package.blood, tests/contract/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xCydral/blood-anything` @ `1d273e1a86c9` — 51 Blood files, 81835 bytes; manifests: examples/all_types/port/package.blood, examples/basket/port/package.blood, examples/closest/package.blood, examples/csv_sum/package.blood, examples/csvstat/package.blood, examples/embed/package.blood, examples/isqrt/port/package.blood, examples/linkcheck/package.blood, examples/split_bill/package.blood, examples/trap_probe/package.blood, examples/weighted_mean/port/package.blood, luajit/race/package.blood, luajit/stat_total/port/package.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `0xHayd3n/threert` @ `18c12905ea5e` — 26 Blood files, 524035 bytes; manifests: tools/blood-wasm-poc/package.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xkernveil/BloodDB` @ `df9cc4b3b1ac` — 46 Blood files, 221380 bytes; manifests: package.blood, research/probes/package.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `0xkernveil/BloodLog` @ `383d6a800e4b` — 53 Blood files, 268934 bytes; manifests: examples/embed/package.blood, package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `0xZKnw/blood-attention` @ `459ef1c89b52` — 4 Blood files, 225352 bytes; manifests: attention/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-canvas` @ `30da85e07af3` — 4 Blood files, 46381 bytes; manifests: canvas/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-compute-graph` @ `c48792973d59` — 4 Blood files, 51597 bytes; manifests: compute_graph/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-editor` @ `9840129e8030` — 4 Blood files, 48399 bytes; manifests: editor/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-exl3` @ `9c3396108b61` — 8 Blood files, 176026 bytes; manifests: bench/package.blood, exl3/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-generation` @ `d72dbfd00027` — 4 Blood files, 18866 bytes; manifests: generation/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-hub` @ `26bf18d82eba` — 9 Blood files, 72270 bytes; manifests: hub/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-jinja` @ `363d8412850f` — 6 Blood files, 74943 bytes; manifests: jinja/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `0xZKnw/blood-kv-cache` @ `7504c43fb556` — 4 Blood files, 126906 bytes; manifests: kv_cache/package.blood, workspace.blood; sources: awesome:ExtraBinoss/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references

## Excluded verified candidates

- `0xhenrique/blood-mode`: no .blood blobs in pinned Git tree (unrelated project named Blood or non-Blood source)

## Pending tree verification (bounded queue)

- `0xZKnw/blood-llm-api` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-markdown` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-mcp` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-metal` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `0xZKnw/blood-moe` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-nn` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-nn-metal` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-quant` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-safetensors` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-sampling` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-sampling-metal` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-search` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-speculative` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-tensor` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-tensor-metal` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-tokenizers` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/blood-wasm` (sources: awesome:ExtraBinoss/awesome-blood)
- `0xZKnw/bloodc` (sources: awesome:neiii/awesome-blood)
- `2na3k/blud` (sources: awesome:ExtraBinoss/awesome-blood)
- `2na3k/cthun` (sources: awesome:ExtraBinoss/awesome-blood)
- `39sho/blood-book` (sources: awesome:ExtraBinoss/awesome-blood)
- `404khai/ichor` (sources: awesome:ExtraBinoss/awesome-blood)
- `404khai/keel` (sources: awesome:ExtraBinoss/awesome-blood)
- `5calvinw/liquid-text-blood` (sources: awesome:ExtraBinoss/awesome-blood)
- `7331/byte-7331` (sources: awesome:ExtraBinoss/awesome-blood)
- `8bury/remux.blood` (sources: awesome:ExtraBinoss/awesome-blood)
- `8bury/sync2gether` (sources: awesome:ExtraBinoss/awesome-blood)
- `aa3025/blood-solar-sim` (sources: awesome:ExtraBinoss/awesome-blood)
- `abdelkareemkobo/omarchy-freebuds` (sources: awesome:ExtraBinoss/awesome-blood)
- `abradburne/rain` (sources: awesome:ExtraBinoss/awesome-blood)
- `acephos/wall` (sources: awesome:ExtraBinoss/awesome-blood)
- `adelmonte/bloodcryptfs` (sources: awesome:ExtraBinoss/awesome-blood)
- `Aditeya/bloody-hopalong` (sources: awesome:ExtraBinoss/awesome-blood)
- `adokce/cartan` (sources: awesome:ExtraBinoss/awesome-blood)
- `Adolanium/the-last-elevator` (sources: awesome:ExtraBinoss/awesome-blood)
- `adonm/blood-aws` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-bm25` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-chargewire` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-css` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-data` (sources: awesome:ExtraBinoss/awesome-blood)
- `adonm/blood-font-raster` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-geo` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-geoio` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-hnsw` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-html` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-inet` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-js` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-layout` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-mail` (sources: awesome:ExtraBinoss/awesome-blood)
- `adonm/blood-pmtiles` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-qr` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-quack-wire` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-s3fifo` (sources: awesome:neiii/awesome-blood)
- `adonm/blood-sql` (sources: awesome:ExtraBinoss/awesome-blood)
- `adonm/blood-wayland-shm` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-web` (sources: awesome:ExtraBinoss/awesome-blood)
- `adonm/blood-woff` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/blood-xlsx` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/bloodgate` (sources: awesome:ExtraBinoss/awesome-blood)
- `adonm/duckblood` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adonm/lark` (sources: awesome:ExtraBinoss/awesome-blood)
- `adonm/vixen` (sources: awesome:ExtraBinoss/awesome-blood, awesome:neiii/awesome-blood)
- `adri-cry/bleed` (sources: topic:blood-lang)
- `aewing/blood-runes` (sources: awesome:ExtraBinoss/awesome-blood)
- `aewing/bloodletter` (sources: awesome:ExtraBinoss/awesome-blood)
- `AfkaraLP/transfusion` (sources: awesome:neiii/awesome-blood)
- `agluszak/bloodelf` (sources: awesome:ExtraBinoss/awesome-blood)
- `agluszak/rules_blood` (sources: awesome:ExtraBinoss/awesome-blood, topic:blood-lang, topic:blood-language)
- `agnogad/bloodcraft` (sources: awesome:ExtraBinoss/awesome-blood)
- `agnogad/bloodeman` (sources: awesome:ExtraBinoss/awesome-blood)
- `agnogad/myblood` (sources: awesome:ExtraBinoss/awesome-blood)
- `AhmetSIRIM/red-cart-android` (sources: awesome:ExtraBinoss/awesome-blood, topic:blood-lang)
- `aintoniodev/teseo-blood` (sources: awesome:ExtraBinoss/awesome-blood)
- `AksharP5/cinema` (sources: awesome:ExtraBinoss/awesome-blood)
- `AksharP5/continuum` (sources: awesome:ExtraBinoss/awesome-blood)
- `AksharP5/lens` (sources: awesome:ExtraBinoss/awesome-blood)
- `AksharP5/reelterm` (sources: awesome:ExtraBinoss/awesome-blood)
- `akshat-OwO/bloodbath` (sources: awesome:ExtraBinoss/awesome-blood)
- `akshat-OwO/bloodstream` (sources: awesome:ExtraBinoss/awesome-blood)
- `Alanbk101/tanda-blood` (sources: awesome:ExtraBinoss/awesome-blood)
- ... and 1126 more in scan JSON

## Registry metadata drift (metadata only; pins unchanged)

- `maria-rcks/bernel`: pinned `e194b528d025` != default-branch `ae6489408440`.
- `MarrowMC/marrow`: pinned `a4a04fddf156` != default-branch `62e3db8ff073`.
