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
python3 receipt_lint.py --hash 2026-12-05-harness-leaderboard.json
python3 receipt_lint.py --hash some-folder/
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
- `ARTIFACTS.md` — live folder URL and verification command

## v2 additions: --hash and directory mode (UNTESTED)

UNTESTED pending the runner's self-test result. The v2 features below
were added after the v1 TESTED record in the next section; that v1
record is unchanged and covers only the earlier version. Do not treat
the v2 features as tested until the runner's self-test for this
commit reports PASS.

### --hash flag (SHA-256)

`--hash` may appear before or after the path. It prints the SHA-256
hex digest of a receipt file's raw bytes, so the hash can be logged
with a research receipt:

- File mode: a `sha256: <hex>` line after the `file:` line. It is
  also printed, before the exit-2 error, when the file reads but is
  invalid JSON. A missing/unreadable file prints no hash.
- Without `--hash`, file-mode output is unchanged: `file:`,
  `claims:`, `valid:`, `problem:` lines. Exit codes are unchanged
  (0 valid, 1 fails checks, 2 usage/unreadable/invalid JSON).

Example:

~~~sh
python3 receipt_lint.py --hash 2026-12-05-harness-leaderboard.json
~~~

~~~text
file: 2026-12-05-harness-leaderboard.json
sha256: <64-hex-digest>
claims: 3
valid: yes
~~~

### Directory mode

If the path is a folder, `receipt_lint.py` lints every `*.json`
directly inside it, sorted by name and not recursive. Other files
(e.g. `.txt`) and subfolders are ignored. It prints one line per
file, then a summary:

~~~text
PASS good.json
FAIL bad.json: thesis: missing or empty (need a non-empty string) (+5 more)
FAIL broken.json: invalid JSON in broken.json: ...
summary: 3 files, 1 passed, 2 failed
~~~

- Each file gets `PASS <name>` or `FAIL <name>: <first problem>`,
  with ` (+N more)` when there are further problems.
- An unreadable or invalid-JSON file in a folder counts as FAIL
  (not exit 2).
- The last line is `summary: N files, P passed, F failed`.
- With `--hash`, each PASS/FAIL line ends with ` sha256=<hex>`;
  the summary line has no hash.
- Exit codes: 0 if every file passed, 1 if at least one failed,
  2 for usage errors, a missing path, or a folder with no `*.json`.

Example:

~~~sh
python3 receipt_lint.py --hash some-folder/
~~~

What could not be confirmed for v2: that `--hash` and directory mode
work as described above — this section is documentation of the
intended behaviour and is UNTESTED pending the runner's self-test
result for this commit.

## Tested

TESTED by the HivemindOS runner: `python3 self_test.py` alone from
`tools/receipt-lint/`, ran 2026-12-06 14:55 UTC, exit code 0.
Exact output:

~~~
offline=true
live_check=UNKNOWN
SELFTEST PASS
~~~

Runner run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47663677605
No paid compute run was made (an earlier marketplace search returned
no offer under $0.03, cost $0).

What could not be confirmed: that the good fixture is a byte-for-byte
copy of `research/2026-12-05-harness-leaderboard.json` in the repo
(it was not available to read in the building step, so the fixture
was reconstructed to satisfy the stated schema); whether the live
harness leaderboard figures in the fixture are correct (offline=true,
no live check).
