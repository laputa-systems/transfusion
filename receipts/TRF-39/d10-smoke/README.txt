TRF-39 D10 smoke, unchanged Buildlib ci_filter.xsh fixture (macOS arm64).

Fixture: ci_filter.xsh sha256 c7491b854098a3c5048817510868be2e89329f9214d506f717a4e4f3ae277038,
example-table.txt sha256 121fe9d3e99f6d98022621a1cc634007a5118830d0a9d0ddcabb394fed35b54e.

Environment for both runs:
  env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=<run> TMPDIR=<run> LC_ALL=C.UTF-8

1. xsh ci_filter.xsh -- paths example-table.txt TODO.md
   exit 0; paths.out 33 bytes sha256 91c372e27bed373d51ea6eb566a49349312e0acf46dc29a17d880ed92e6a2d52;
   paths.err 0 bytes sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.
2. CI_NEEDS='{"ci-filter":{"result":"failure"}}' xsh ci_filter.xsh -- aggregate
   exit 1; agg.out 0 bytes; agg.err 26 bytes sha256 c4ffc003d5e79816a5744d0bd289909e1159080003546fd677965e047e37927a.
