# Recommended judge / ratchet change

No files under `apps/bxsh/compat/frontier/` or `scripts/` were modified by this
audit. This is the proposed change for the captain and the frontier-failclosed
lane.

## 1. Do not protect failure-class-only matches

`scripts/frontier.py:judge()` returns `match` when `outcome` and `reason_kind`
are equal for `failed` / `test_failure`. All 31 failed protected ids are
failure-class-only matches: the reference failure is an environment assertion
or a sandbox process-list denial, while the candidate fails on an unrelated
lowering trap (`write receiver is not a Path`, `comparison on incompatible
values`, `assert operand is not a Bool`, `field access on non-record value`).
Zero of the 31 are strict failure matches.

Recommended judge/ratchet rules for `failed`:

1. Record in the baseline, for every reference `failed` test, its normalized
   reference detail (`reason.detail`), `blocked_reason`, and disposition
   (`host-blocked` vs `failed`).
2. If the reference disposition is `host-blocked` (for example
   `blocked_reason` is `sandbox-denied` or `process-list-denied`), never let a
   candidate failure match it as a protected outcome. Classify the row as
   `host-blocked` / classification-only and do not count it in the ratchet.
   (All 29 `blocked_reason=sandbox-denied` ids and the 2 `tests/xsh/stdlib/unix.xsh`
   process-list ids fall here.)
3. For a remaining non-host-blocked reference `failed`, require normalized
   detail equality with the candidate detail to grant `match`. Normalize paths,
   temp names, PIDs, timing suffixes, and quote/whitespace noise, but retain the
   assertion line/message and error text. A mismatch is
   `differ` with first cause `failure-class-only` (or `detail/...`), never
   `match`.
4. Split the baseline storage into two explicit buckets:
   - `protected-strict` — genuine verified rung (see section 2 and 3);
   - `protected-classification-only` — failure-class-only or host-blocked rows,
     reported but not protected by the regression ratchet.

Proposed candidate shape for `apps/bxsh/compat/frontier/baseline-strict.json`:

```json
{
  "schema": "transfusion.compat.frontier-baseline-strict/v1",
  "candidate": {"xsh_sha256": "...", "xsht_sha256": "..."},
  "protected_strict": {
    "passed": [
      {"test_id": "...", "assertion_mutation": "fail-on-falsified-assertion"}
    ],
    "failed": [
      {
        "test_id": "...",
        "reference_detail_normalized": "...",
        "reference_blocked_reason": null,
        "disposition": "failed"
      }
    ]
  },
  "protected_classification_only": [
    {
      "test_id": "...",
      "reference_outcome": "failed",
      "reference_reason_kind": "test_failure",
      "reference_blocked_reason": "sandbox-denied",
      "candidate_reason_kind": "test_failure",
      "why": "failure-class-only"
    }
  ],
  "excluded_vacuous": [
    {"test_id": "...", "why": "helper-assertion-swallowed | test-api-unit | platform-guard | no-assertion"}
  ]
}
```

## 2. Fail-closed gate for passed protection

A passed row must not become `protected-strict` until its assertions are proven
to be able to fail the candidate. Add to the ratchet a per-added-id assertion
gate:

1. **Static pre-screen** (fail-closed refusal or unverified bucket):
   - no `assert` or `test.expect` in the test body;
   - direct use of a `lower.blood` fallback construct: `NK_FLOAT`,
     `NK_PLACEHOLDER`, `NK_CAST`, `NK_PIPE`, `NK_IS`, `NK_TRY`/`NK_SPAWN`/`NK_WAIT`,
     `NK_DEFER`, `NK_WHILE`/`loop`, or unknown expression/statement fallback;
   - sole assertions are `test.<api>` helpers other than `expect`/`run_script`/
     `run_xsh`/`temp_*` (currently lowered to `unit_const` through
     `CK_CALL_STD` selector 0; see `lower.blood:1230-1233` and
     `checker.blood:3311-3315`);
   - helper-delegating tests whose bare statement call discards a unit-like
     helper's `Result[Unit, Error]` assertion error (`checker.blood:4443-4445`;
     mutation witness: `assert false` inside the helper still passes for 90 of
     98 vulnerable helper ids; the 8 `lint-annotations` helpers failed the
     insertion mutation and are verified effective);
   - `test.expect` calls that rely on `stdout`/`stderr`/`args`/`env`/`stdin`
     options: lowering keeps only source and status
     (`lower.blood:1206-1228`; `evaluator.blood:1953-1982`), so those options
     are not enforced.
2. **Mutation proof**: in a disposable copy, falsify one assertion or
   expectation (for example wrap the assertion condition in `! (...)` or replace
   an expected literal/diagnostic with a clearly wrong value), run the candidate
   `xsht test --exact-id <id>`, and require FAIL. A row that still passes goes to
   `excluded_vacuous`/unverified, never to `protected-strict`.
   For `test.expect`, mutate an expected `stdout`/`stderr` value as well as
   `status`; currently mutating `stderr` still passes because the option is
   dropped.
3. **Ratchet policy**: only `protected-strict` participates in regression
   enforcement. `protected-classification-only` is a lower-trust report bucket;
   any strict candidate that regresses a strict protected id is refused by the
   ratchet.

## 3. Concrete current-set consequence

Using the counts in `audit.json`:

- `trustworthy_strict = passed - confirmed_vacuous + strict_failure_match`
  = 579 - 114 + 0 = **465**.
- `failure_class_only = 31` (M); `strict_failure_match = 0`.
- `primary_suspects = 132` (K): 114 confirmed vacuous, 8 verified-effective
  helper-assertion ids, and 10 unresolved after the scan (listed in
  `audit.json`).
- supplemental weak-assertion suspects: 131 `test.expect`-only ids with dropped
  semantic options (129 not in the primary set); 107 ids contain fallback
  constructs inside embedded script literals (informational).
- adversarial lower bound if every unresolved primary suspect and every
  `test.expect` semantic-only suspect is also excluded: **326** strict passed.

The captain can therefore reclassify the current 610 as: 465 strict-passed
candidates for `protected-strict` (before resolving the 10 primary and 131
supplemental suspects), 31 `protected-classification-only` failures, and 114
excluded vacuous passes; then run the fail-closed gate on new matches.
