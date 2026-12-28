# Confirming strict-v2 pair attempt at `--timeout 120 --memory-mb 2048` — ratchet refused on one protected row

Date: 2026-12-28 13:05–13:38Z, main `a90d4a13` binaries (`xsh fbf8590a…`, `xsht 1acc2a07…`).
Both complete full-scope runs agreed exactly: matched **10,892**, identical `matched_sha256`
`4ea43b46…` (passed 9,684 / skipped 1,195 / failed 13 / refused 243), problems `[]`.

`frontier.py ratchet` refused: `protected outcome regressions:
dev/tests/test-stdlib-port.xsh::test_the_unicode_workload_is_restored_when_its_bytes_change`.
That protected row was `error/memory-limit` in both runs at the 2048 MB cap; its measured solo
peak RSS is 3.41 GiB (3,579,330,560 B), so it cannot pass under 2048 MB. Re-run as runs 29–30
at `--timeout 120 --memory-mb 4096` (the official ratchet to 10,893, see the re-anchor section
in `receipts/frontier/README.md`).
