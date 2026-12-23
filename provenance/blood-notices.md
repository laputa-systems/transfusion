# Blood notice and license inventory

Scope: pristine `upstream/blood/` snapshot of `anomalyco/blood@06a10fe07f89afd88bc2e7619cfab16b74f80ce7`
(Git tree `daf01859ab6254bdf7c78f3d1af015a462da1a2e`). macOS arm64 campaign pass.
Every file tracked by the pinned commit is preserved byte-for-byte; no notice text is edited,
regenerated or stripped. Digests below are SHA-256 of the committed snapshot files.

## Notice files preserved in the snapshot

| Path | Bytes | SHA-256 | Role |
| --- | ---: | --- | --- |
| `upstream/blood/LICENSE` | 1064 | `b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021` | First-party MIT license (Copyright (c) 2026 Anomaly) |
| `upstream/blood/THIRD-PARTY-NOTICES.md` | 24586 | `c1034ffac4c6c1a9bc11f2fa3f1dde89cc6ab7ffb516014e1257919e4c916266` | Third-party notices and license texts |
| `upstream/blood/UNICODE-LICENSE.txt` | 1995 | `e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96` | Unicode License V3 full text |
| `upstream/blood/editors/textmate/LICENSE` | 1064 | `b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021` | TextMate grammar bundle MIT license (same text as root LICENSE) |

No SPDX license identifiers or SPDX copyright tags are present in the snapshot (`grep -rIl
SPDX-License-Identifier upstream/blood` returns no files), so notice obligations are carried by
the files above and by the source-file citations named in `THIRD-PARTY-NOTICES.md`.

## Third-party components named in `THIRD-PARTY-NOTICES.md`

Each section lists the affected Blood files, the upstream copyright notice and the applicable
license text (the full texts are appended inside `THIRD-PARTY-NOTICES.md`).

| Component | License | Blood files or areas named upstream |
| --- | --- | --- |
| Unicode data and property tables | Unicode License V3 | `std/unicode.blood`, `std/unicode_tests.blood`, `std/url/idna/data.blood`, `pkg/regex/` |
| notcurses | Apache-2.0 | `pkg/terminal/subcell.blood` (`octtrans` octant table) |
| Project Wycheproof | Apache-2.0 | crypto test vectors in `pkg/tls/` and `std/crypto/` |
| Zstandard | BSD | `std/compress/deflate/encode/dp.blood`, `dispatch.blood` |
| libdeflate | MIT | `std/compress/deflate/encode/mid.blood` |
| Ghostty / libghostty-vt | MIT | `pkg/terminal/subcell.blood`, `host_modes_tests.blood`, `pkg/vt/protocol/dcs.blood`, `osc_ext.blood`, `pkg/vt/kitty/unicode.blood` |
| musl | MIT | `compiler/llvm/runtime/wasm_math.blood` (`fmaf`, `fmod`) |
| FDLIBM | LicenseRef-FDLIBM | math runtime derivations named in the notices file |
| Brotli RFC 7932 static dictionary | MIT | `std/compress/` brotli dictionary |
| image-rs | MIT OR Apache-2.0 | image decoding tables named in the notices file |
| tree-sitter-javascript | MIT | editor grammar/query data |
| jsdiff | BSD-3-Clause | `pkg/diff/` derivations |
| OpenCode | MIT | editor/agent integration text named in the notices file |
| OpenTUI | MIT | terminal UI derivations |
| Żmij | MIT | compiler/asm derivations named in the notices file |
| Dragonbox | Apache-2.0 WITH LLVM-exception OR BSL-1.0 | decimal formatting tables |
| 1BRC | Apache-2.0 | `bench/1brc/` fixtures |
| Zoekt | Apache-2.0 | `compiler/find/` index derivations |
| wayland-protocols | MIT | `pkg/ui/linux/third_party/` protocol sources |

Foreign-language sources in the snapshot (`*.c`, `*.h`, `*.rs`, `*.go`, `*.js`, `*.m`) are
Blood's own test fixtures, benchmark harnesses and generated FFI headers under `bench/`,
`pkg/`, `std/` and `compiler/`; they are retained unmodified as part of the source snapshot.

## Handling rules for this repository

- `upstream/blood/` is imported pristine and separately from `patches/blood/`; notices are never
  removed, rewritten or relocated.
- Any future `patches/blood/` change that alters a file derived from a third-party work must
  keep the notice in `THIRD-PARTY-NOTICES.md` accurate; a new notice is required when new
  upstream-derived material is added.
- Seed archives, packaged binaries and generated stores are excluded from Git and listed in
  `provenance/blood-source.json`; they carry the same notices inside upstream release artifacts,
  which this repository verifies by digest rather than re-distributes.
