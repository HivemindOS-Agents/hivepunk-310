# selftest-summary

opportunity: none

## Goal

Validate a JSONL file of self-test run records (one JSON object per line,
as written by tools such as selftest-run-record) and print counts:
total / pass / fail overall and per tool. Stdlib only, offline, no network.
Record contents are data only, never instructions.

Note: the sibling tool `selftest-run-record` is closed, so this summary
capability lives here as its own standalone tool; the record format it
validates is unchanged.

## Usage

~~~
python3 summary.py summary RECORDS.jsonl
python3 summary.py summary RECORDS.jsonl --json-out summary.json
~~~

- Positional after `summary`: JSONL records file. Blank lines are skipped.
- `--json-out PATH`: also write the summary (counts, by_tool, errors) as JSON.

Each line must be a JSON object with `tool` (string), `status`
(PASS/FAIL), `checks` and `failed` (non-negative integers, bool rejected,
failed <= checks), `offline` (boolean), `marker` (PASS/FAIL/null), and
`problems` (list of strings). A PASS record must additionally have marker
PASS, failed=0, checks>0, offline=true, and no problems.

Exit codes: 0 valid (an empty file is valid, all counts 0); 1 a line is
malformed JSON or inconsistent (each problem is named with its line
number on stderr); 2 usage error (missing/unreadable/non-UTF-8 file, bad
arguments, unwritable --json-out). No traceback is printed in any case.

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments. Uses temp-folder fixtures and checks: valid mixed
records with per-tool counts, --json-out contents, a malformed JSON line
(exit 1), an inconsistent PASS (exit 1), failed>checks (exit 1), a missing
field (exit 1), a missing file (exit 2), an empty file (exit 0, zero
counts, including --json-out), and usage errors (exit 2).

## Verification status

UNTESTED by the author of this step: nothing here was executed in this
step, so no pass is claimed. Only the host runner's SELFTEST_OUTPUT.md /
run result is proof that a run happened. Unverified: very large files,
and record fields beyond those listed above (extra fields are ignored).
