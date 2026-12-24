# C10: blood-pdf source intake

- Upstream: https://github.com/luisfelipeluis49/blood-pdf/tree/de60e540c5f4eba36c5a8ddc2b0648b5c2b000ff
- Upstream tree: `a46c3f53d465757f0a22bbf655d3933dbe230c85`
- Tier: P1; fleet research and compiler regression candidate, separate from BXSH semantic corpus.
- Imported 32 original files; 22 Blood blobs (976134 bytes), covering the complete core package. Every imported Git blob SHA was checked against the pinned upstream tree.
- License: root MIT notice preserved; scanned core source headers and source lines for third-party license/attribution declarations. Committed lookup tables and their generator inputs retained; no claim of exhaustive independent legal review. Optional WebP implementation references RFC-derived tables/code and is held for separate component review; bundled fonts and unrelated assets omitted.
- Retained four small HTML layout fixtures (not an independently executable test suite). Excluded JS wrapper, WASM binaries, full test harness, external dependencies, other fixtures and assets. The source slice is not a self-contained upstream build distribution.
- Upstream documents Blood 0.0.22 and emsdk 4.0.10; no toolchain pin changed. No code executed, no native or wasm build, test, performance or parity claims. Next step: isolated R10 candidate compiler check and offline minimal wasm build/fixture qualification once dependencies are pinned; keep target status separate from native macOS qualification.
