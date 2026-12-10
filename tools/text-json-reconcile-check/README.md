# text-json-reconcile-check

opportunity: none

Stdlib-only, offline, read-only verifier that a `--json-out` report matches
the PASS/FAIL text lines printed by `hf-package-reconcile/reconcile.py`
(the report schema `build_report` writes there). It is standalone: it does
not import or read that tool, because each tool folder is self-contained.

## What it checks

Given captured text output and a JSON report, it asserts agreement on:

- check names and order;
- `status` (`PASS`/`FAIL`), `passed`, and each `reason` verbatim against
  the text after `PASS <name>: ` / `FAIL <name>: `;
- `counts` (`checks`/`passed`/`failed`);
- the overall `ok` flag (true only when every line passes);
- optionally, `--exit-code`: 0 iff `ok`, otherwise 1.

## Usage

~~~
python3 reconcile.py pkg/ --raw-list raw_spaces.json --json-out out.json > out.txt
python3 check.py out.json out.txt --exit-code 0   # or 1 on a failing run
~~~

Exit codes: 0 = JSON matches text, 1 = mismatch, 2 = usage error
(missing file, invalid JSON, unparseable text line).

## Test

~~~
python3 self_test.py   # no arguments, no network
~~~

Builds a passing 5-check fixture plus one mutated-failure text/JSON pair
per known failure class (manifest hash/bytes, inventory-json
dup/untagged/unsorted/count/float, csv mismatch/order, card count/missing
line, raw dup/missing/untagged), checks in-process and via the CLI, and
asserts tampered reasons/statuses/counts/ok/exit codes are caught.

## UNTESTED

- Live use is UNTESTED: no run here used a real `reconcile.py` output file;
  fixtures mirror the committed schema in `build_report` (`ok`,
  `package_dir`, `raw_list`, `counts`, `checks[{name,status,passed,reason}]`).
- If that schema changes, this checker cannot confirm it from inside this
  folder; update the fixtures deliberately.
