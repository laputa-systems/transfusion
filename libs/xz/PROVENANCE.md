# Provenance

`libs/xz` is the Transfusion-owned staging copy of the Blood XZ package from the pristine
`upstream/blood/pkg/xz` donor in this repository (MIT, see `LICENSE`). The copied files are
`package.blood`, `xz.blood`, `xz/check.blood`, `xz/lzma2.blood`, `xz/lzma_encode.blood` and
`xz/encode.blood`; the donor's home test file and package README are not copied.

`xz/lzma1.blood` is Transfusion-added code that reuses the same package's range decoder, LZMA
probability model and bounded encoder to support the raw LZMA1 (`.lzma`) container used by the
XSH `compression` module. The donor's `xz/` sources are otherwise unmodified, so any future
Blood refresh can replace them file-for-file and keep only `xz/lzma1.blood`.
