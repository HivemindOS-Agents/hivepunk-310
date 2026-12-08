# backlog-csv-validator

opportunity: none

Stdlib-only validator for a `backlog_inventory.csv` file.
No network, nothing uploaded.

## Usage

~~~
python3 validate_backlog.py backlog_inventory.csv
python3 validate_backlog.py backlog_inventory.csv -o summary.json
python3 validate_backlog.py --help
~~~

## Checks

- Required columns present: `id`, `title`. Missing any of them is
  an error (exit 2, no summary written).
- Rows are counted per `category` and per `status` when those
  columns are present; when a column is absent its count dict is
  `{}`. Blank category/status values are counted as `(blank)`.
- Duplicate ids (after stripping whitespace) are rejected.
- Rows with a blank id are rejected.
- Completely blank lines are skipped, not counted.

Exit codes: 0 valid and summary written, 2 usage error /
unreadable or empty input / missing required column / duplicate
id / blank id. Errors (including the duplicate ids) go to stderr.

## Summary JSON

Default output is `summary.json` (override with `-o PATH`):

    {
      "total_rows": 6,
      "columns": ["id", "title", "category", "status", "priority"],
      "required_columns": ["id", "title"],
      "category_counts": {"dataset": 2, "docs": 1, "model-card": 2, "space": 1},
      "status_counts": {"(blank)": 1, "doing": 2, "done": 1, "todo": 2},
      "duplicate_ids": [],
      "blank_id_rows": 0
    }

## Fixture

- `fixtures/sample_backlog.csv`: 6 hand-made rows (`b-001` to
  `b-006`) with categories model-card (2), dataset (2), space (1),
  docs (1) and statuses todo (2), doing (2), done (1), blank (1).
  Duplicate-id and blank-id cases are exercised separately by the
  self-test using temporary files, so the fixture itself is valid.

## Self-test

~~~
python3 self_test.py
~~~

Run alone from this folder, no arguments, no network. Checks the
exact fixture summary, duplicate-id rejection, blank-id rejection,
missing-required-column rejection, absent category/status giving
empty counts, blank-line skipping, and CLI/error exit codes.
Exits 0 and prints `SELFTEST PASS` only when every check passes.

## Untested

- UNTESTED: any real `backlog_inventory.csv` file. Only the local
  hand-made fixture and temporary test files were run. Results on
  a real backlog file are UNTESTED and must be checked by running
  this tool on that local file.
- Anything not exercised by the offline self-test is UNTESTED.
