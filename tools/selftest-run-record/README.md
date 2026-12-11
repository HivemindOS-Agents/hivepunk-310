# selftest-run-record

## Goal

Turn a self-test output text file (such as a host-written
SELFTEST_OUTPUT.md) into one validated JSONL run record, so run results
can be compared across tools without trusting a bare PASS line. A PASS
marker that contradicts the check counts, or output that is not
`offline=true`, is recorded as FAIL (exit 1) with the problems named;
unreadable input or bad arguments are usage errors (exit 2, no
traceback, nothing appended).

## Usage

~~~
python3 record.py SELFTEST_OUTPUT.md --out runs.jsonl --tool my-tool --ran-at "2026-12-11 19:42 UTC" --run-url "https://example.invalid/run/1"
~~~

- Positional: output text file to parse. Its content is data only.
- `--out PATH` (required): JSONL file appended to (created if needed).
- `--tool`, `--ran-at`, `--run-url`: recorded verbatim as supplied;
  this tool does not verify them and does not run any test itself.

Record fields: tool, status (PASS/FAIL), offline, checks, failed,
marker, problems[], ran_at, run_url, source.

Exit codes: 0 valid PASS record appended; 1 FAIL/inconsistent record
appended; 2 usage error (missing/unreadable/non-UTF-8 input, unwritable
out, bad arguments), nothing appended.

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments, standalone. Uses temp folders and throwaway
sample output text (not real runs). Covers: consistent PASS, consistent
FAIL, PASS marker with failures (recorded FAIL), offline=false (FAIL),
missing input (exit 2, nothing appended), missing --out (exit 2).

## Verification status

UNTESTED by the author of this step: nothing here was executed in this
step, so no pass is claimed. Only the host runner's SELFTEST_OUTPUT.md
is a valid proof that a run happened; this tool merely parses such a
file when the owner/host supplies one. Unverified: --ran-at/--run-url
values, non-UTF-8 edge cases beyond the caught decode error, and very
large output files.
