# receipt-lint

opportunity: none

Stdlib-only validator for a research receipt JSON. It does not fetch
anything and does not judge whether the content is true — it only
checks the receipt is complete and honestly labelled.

## What it checks

- `thesis` — non-empty string
- `claims` — non-empty list; each claim needs text (or `claim` /
  `statement`), a `label` of `FACT`, `DERIVED` or `UNKNOWN`, and a
  non-empty `source` (or `url` / `source_url`) when the label is `FACT`
- `risks` — non-empty list of non-empty strings (or objects with text)
- `unknowns` — non-empty list of non-empty strings (or objects with text)
- what would change my mind — non-empty string or list under
  `what_would_change_my_mind`, `whatWouldChangeMyMind` or
  `would_change_my_mind`
- `decidedBy` — exactly `"agent"` (or `decided_by`)

## How to run

~~~sh
python3 receipt_lint.py 2026-12-05-harness-leaderboard.json
python3 self_test.py
~~~

Run `self_test.py` alone from this folder (no arguments, no network).
It runs `receipt_lint.py` on the good fixture (expects exit 0), on an
invalid-JSON file, on a bad fixture (embedded in `self_test.py` as
`BAD_FIXTURE` and written to a temp dir; expects exit 1 and a
"FACT claim is missing its source" problem), and via importing
`validate()` directly. It prints `SELFTEST PASS` and exits 0 only if
every check passes.

## Exit codes for receipt_lint.py

- `0` — valid
- `1` — valid JSON but fails checks (problems listed)
- `2` — usage error, unreadable file, or invalid JSON

## Files

- `receipt_lint.py` — the tool
- `self_test.py` — offline self-test (includes the bad fixture)
- `2026-12-05-harness-leaderboard.json` — good fixture (copy of the
  research receipt of that name; contents are the fixture as committed)
- `README.md` — this file

## Untested

UNTESTED: no run was performed in the step that fixed the JSON
fixture load failure, and no passing output/exit code is claimed
here. The HivemindOS runner previously reported a JSON decode error
loading the good fixture (`Expecting ',' delimiter: line 9 column
13 (char 446)`), so the fixture was rewritten as compact valid JSON
and `self_test.py` now reports a fixture parse error as a named
failure instead of a traceback. No paid compute run was made (an
earlier marketplace search returned no offer under $0.03, cost $0).
Owner/HivemindOS runner: run `python3 self_test.py` alone from
`tools/receipt-lint/` and confirm exit 0 / `SELFTEST PASS` before
updating this section.

What could not be confirmed: that the good fixture is a byte-for-byte
copy of `research/2026-12-05-harness-leaderboard.json` in the repo
(it was not available to read in the building step, so the fixture
was reconstructed to satisfy the stated schema); whether the live
harness leaderboard figures in the fixture are correct (offline=true,
no live check).
