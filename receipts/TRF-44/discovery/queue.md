# Blood ecosystem discovery queue

Observed: `2026-12-25T19:58:09Z` (read-only metadata; no third-party code executed).

Method: `docs/blood-corpus.md#discovery-methodology`. Daily metadata scan and
weekly admission review; pins in `corpus/blood/sources.json` are never advanced
by discovery.

## Scan inputs

- Topic `topic:blood-lang`: total 498, returned 50.
- Topic `topic:blood-language`: total 15, returned 15.
- Topic `topic:blood`: total 802, returned 30.
- Catalogue `chryzsh/awesome-bloodhound` @ `3d4dbb1483f6` (README, 21 entries, sha256 `ab449eff60f899d1`).
- Catalogue `hashgraph-online/awesome-blood` @ `e07bb74df371` (README, 7 entries, sha256 `91b33b7ef750253b`).
- Catalogue `neiii/awesome-blood` @ `b4171a7cf1b2` (projects.json, 161 entries, sha256 `c40d4bf881a8d562`).

## Verified new candidates (pending weekly review)

- `0xZKnw/blood-metal` @ `bea280584555` — 17 Blood files, 192101 bytes; manifests: capi/package.blood, examples/gemv/package.blood, examples/precompiled/package.blood, examples/roofline/package.blood, examples/vector_add/package.blood, metal/package.blood, workspace.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `0xZKnw/bloodc` @ `8d243a03420f` — 37 Blood files, 136363 bytes; manifests: assembly/package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references
- `adonm/blood-aws` @ `e03c024e9a36` — 6 Blood files, 112760 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-bm25` @ `7da001b27710` — 4 Blood files, 68816 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-font-raster` @ `9f78a7db8f50` — 6 Blood files, 302993 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-geo` @ `aec84b57b6df` — 26 Blood files, 690930 bytes; manifests: pkg/geo/package.blood, pkg/geoio/package.blood, pkg/pmtiles/package.blood, workspace.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-hnsw` @ `801b36e94423` — 4 Blood files, 97802 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-inet` @ `65245e506887` — 3 Blood files, 25765 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-just` @ `aa9f9d9140c2` — 113 Blood files, 3975314 bytes; manifests: package.blood, vendor/regex/package.blood, workspace.blood; sources: topic:blood, topic:blood-lang; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-qr` @ `2217c21b689f` — 3 Blood files, 23905 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-wayland-shm` @ `1468aa312c12` — 6 Blood files, 297456 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-woff` @ `a5b95cecb4bc` — 5 Blood files, 136533 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/blood-xlsx` @ `bd8933bd3c8e` — 4 Blood files, 81589 bytes; manifests: package.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/bloodgate` @ `04d9615080ce` — 32 Blood files, 1256934 bytes; manifests: package.blood; sources: topic:blood, topic:blood-lang; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic
- `adonm/duckblood` @ `9b75b310af68` — 97 Blood files, 12591492 bytes; manifests: adapters/bench/package.blood, adapters/chargewire/package.blood, adapters/quack/package.blood, adapters/slt/package.blood, adapters/sqlite_ext/package.blood, app/package.blood, bindings/capi/package.blood, engine/core/package.blood, engine/expr/package.blood, engine/sql/package.blood, workspace.blood; sources: awesome:neiii/awesome-blood; evidence: git-tree .blood blobs, package.blood/workspace.blood manifests, README Blood references, ecosystem topic

## Excluded verified candidates

- `adonm/blood-chargewire`: archived/disabled repository
- `adonm/blood-css`: archived/disabled repository
- `adonm/blood-geoio`: archived/disabled repository
- `adonm/blood-html`: archived/disabled repository
- `adonm/blood-js`: archived/disabled repository
- `adonm/blood-layout`: archived/disabled repository
- `adonm/blood-pmtiles`: archived/disabled repository
- `adonm/blood-quack-wire`: archived/disabled repository
- `adonm/blood-s3fifo`: archived/disabled repository

## Pending tree verification (bounded queue)

- `adonm/lark` (sources: topic:blood-lang)
- `adonm/vixen` (sources: awesome:neiii/awesome-blood)
- `AfkaraLP/bloodcurdling` (sources: topic:blood)
- `AfkaraLP/transfusion` (sources: awesome:neiii/awesome-blood)
- `agluszak/rules_blood` (sources: topic:blood-language)
- `anomalyco/blood` (sources: awesome:hashgraph-online/awesome-blood, awesome:neiii/awesome-blood, topic:blood)
- `anomalyco/bpack` (sources: awesome:neiii/awesome-blood)
- `anomalyco/casket` (sources: awesome:neiii/awesome-blood)
- `anomalyco/crypt` (sources: awesome:neiii/awesome-blood)
- `anomalyco/homebrew-tap` (sources: awesome:neiii/awesome-blood)
- `anomalyco/psychoscript` (sources: awesome:neiii/awesome-blood)
- `anomalyco/thermite` (sources: awesome:neiii/awesome-blood)
- `anomalyco/thorn` (sources: awesome:neiii/awesome-blood)
- `anomalyco/tree-sitter-blood` (sources: awesome:hashgraph-online/awesome-blood, awesome:neiii/awesome-blood)
- `aoprisan/dreyri` (sources: awesome:neiii/awesome-blood)
- `arch-fan/blood-brotli` (sources: awesome:neiii/awesome-blood)
- `artisan-build/php-blood` (sources: awesome:neiii/awesome-blood)
- `atbender/blood-kernels` (sources: awesome:neiii/awesome-blood)
- `atresnjo/vein` (sources: topic:blood)
- `awsmhacks/awsmBloodhoundCustomQueries` (sources: awesome:chryzsh/awesome-bloodhound)
- `baronunread/blood-oath` (sources: awesome:neiii/awesome-blood, topic:blood-lang)
- `bentonow/bento-blood` (sources: awesome:neiii/awesome-blood)
- `binoverfl0w/senn-waybar` (sources: awesome:neiii/awesome-blood)
- `binoverfl0w/sennctl` (sources: awesome:neiii/awesome-blood)
- `bipinrajbhar/bloodgql` (sources: topic:blood, topic:blood-lang)
- `blood-grimoire/bloodhook-defense` (sources: topic:blood-lang)
- `blood-grimoire/grimoire` (sources: topic:blood-lang)
- `BloodHoundAD/BloodHound` (sources: awesome:chryzsh/awesome-bloodhound)
- `BloodHoundAD/BloodHound-Tools` (sources: awesome:chryzsh/awesome-bloodhound)
- `BloodHoundAD/SharpHound` (sources: awesome:chryzsh/awesome-bloodhound)
- `BloodHoundAD/SharpHound3` (sources: awesome:chryzsh/awesome-bloodhound)
- `buarli/buarlski` (sources: topic:blood)
- `Camilo404/BloodWidget` (sources: topic:blood)
- `chrismaddalena/Fox` (sources: awesome:chryzsh/awesome-bloodhound)
- `cmdr-chara/blood-anything` (sources: awesome:neiii/awesome-blood)
- `cmdr-chara/blood-glass` (sources: awesome:neiii/awesome-blood)
- `Coalfire-Research/Vampire` (sources: awesome:chryzsh/awesome-bloodhound)
- `cortesi/blu` (sources: awesome:neiii/awesome-blood)
- `dallas-ng/bsoup` (sources: awesome:neiii/awesome-blood)
- `davidprowe/BadBlood` (sources: awesome:chryzsh/awesome-bloodhound)
- `Den1zzDev/bliggity` (sources: awesome:neiii/awesome-blood)
- `Den1zzDev/gdblood` (sources: awesome:neiii/awesome-blood)
- `Den1zzDev/qr.den1zz.dev` (sources: awesome:neiii/awesome-blood)
- `Den1zzDev/Term1zz` (sources: awesome:neiii/awesome-blood)
- `disc0nct/BloodDock` (sources: topic:blood)
- `distortriver/html-sanitizer.blood` (sources: awesome:neiii/awesome-blood)
- `distortriver/libphonenumber.blood` (sources: awesome:neiii/awesome-blood)
- `distortriver/telegram-bot.blood` (sources: awesome:neiii/awesome-blood)
- `donpimponnousacondom-afk/qooked` (sources: topic:blood-lang)
- `echohtp/blood-web3` (sources: topic:blood)
- `ejoliet/racecheck` (sources: topic:blood)
- `erkamyaman/blood-native` (sources: awesome:neiii/awesome-blood)
- `eznix86/undermind` (sources: awesome:neiii/awesome-blood)
- `fbehrens/mandelblood` (sources: awesome:neiii/awesome-blood)
- `ferdousbhai/omashop` (sources: awesome:neiii/awesome-blood)
- `fox-it/aclpwn.py` (sources: awesome:chryzsh/awesome-bloodhound)
- `fox-it/bloodhound-import` (sources: awesome:chryzsh/awesome-bloodhound)
- `fox-it/BloodHound.py` (sources: awesome:chryzsh/awesome-bloodhound)
- `G-man3207/Hemoglobin` (sources: topic:blood, topic:blood-lang, topic:blood-language)
- `GabrielCoelhoCruz/systole` (sources: awesome:neiii/awesome-blood, topic:blood-lang)
- `GoFetchAD/GoFetch` (sources: awesome:chryzsh/awesome-bloodhound)
- `haalp/paint2blood` (sources: awesome:neiii/awesome-blood, topic:blood, topic:blood-lang)
- `hashgraph-online/blood-scanner` (sources: awesome:hashgraph-online/awesome-blood, topic:blood, topic:blood-lang)
- `Hona/marrow` (sources: awesome:neiii/awesome-blood)
- `hyein-cbio/bless` (sources: awesome:neiii/awesome-blood)
- `inboxjot/inboxjot-blood` (sources: awesome:neiii/awesome-blood)
- `infinitytmbots/discord.blood` (sources: awesome:neiii/awesome-blood)
- `infinitytmbots/humanize.blood` (sources: awesome:neiii/awesome-blood)
- `infinitytmbots/mongo.blood` (sources: awesome:neiii/awesome-blood)
- `infinitytmbots/packages.blood` (sources: topic:blood-language)
- `inxilpro/napkin` (sources: awesome:neiii/awesome-blood)
- `ishaan-jindal/btree` (sources: awesome:neiii/awesome-blood)
- `itsethandev/blood-flake` (sources: awesome:neiii/awesome-blood)
- `jimnguyendev/cyclops` (sources: topic:blood-lang)
- `jmeyers35/temporal-blood` (sources: awesome:neiii/awesome-blood)
- `Joseluk/bloodfin` (sources: topic:blood, topic:blood-lang)
- `kapraran/hema` (sources: topic:blood, topic:blood-lang)
- `kkondaurov/rebound` (sources: awesome:neiii/awesome-blood)
- `knavesec/Max` (sources: awesome:chryzsh/awesome-bloodhound)
- `Kyza/blxl` (sources: topic:blood)
- ... and 133 more in scan JSON

## Registry metadata drift (metadata only; pins unchanged)

- `cyriltovena/leech`: pinned `8810f5e1a8be` != default-branch `cbc48592a3a2`.
- `galfrevn/typ0`: pinned `efbda4a16be2` != default-branch `9f8044bb7a8f`.
- `hashgraph-online/awesome-blood`: pinned `00bc39e185d6` != default-branch `e07bb74df371`.
- `Hebilicious/jsonschema-blood`: pinned `26eb463591af` != default-branch `0c2cad10b8b6`.
- `kaumnen/uq`: pinned `05da296bfd0a` != default-branch `d5e2de0f5e15`.
- `lassenordahl/bloodvh`: pinned `5d1482641516` != default-branch `c07300728227`.
- `luisfelipeluis49/blood-pdf`: pinned `de60e540c5f4` != default-branch `9013cd026444`.
- `m7b-io/snav`: pinned `2c839bec8727` != default-branch `960224de339a`.
- `maria-rcks/bernel`: pinned `e194b528d025` != default-branch `e59f4d6597c6`.
- `maria-rcks/bit`: pinned `1d3f08b6fa5c` != default-branch `a68832828329`.
- `maria-rcks/bproc`: pinned `fc973fd225f7` != default-branch `c7cdd3166d6d`.
- `maria-rcks/brep`: pinned `bf4b8b036648` != default-branch `41a988a7dba2`.
- `MarrowMC/marrow`: pinned `a4a04fddf156` != default-branch `843078ca0cf6`.
- `nexxeln/btorrent`: pinned `d442a5ce63c1` != default-branch `3549ed5dd090`.
- `nexxeln/torrential`: pinned `cbfaaac7d773` != default-branch `eb3483380f82`.
- `sauryagur/bloodtop`: pinned `ec7c617be60e` != default-branch `710392e296b2`.
- `spinualexandru/libwayland-blood`: pinned `7f6d8ed79e17` != default-branch `62082a193da2`.
- `subplanehq/normadb`: pinned `54b1e70cab08` != default-branch `a7fe2bca9e81`.
