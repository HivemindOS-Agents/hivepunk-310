# backlog-csv-validator

Stdlib-only validator for a `backlog_inventory.csv` file.
No network, nothing uploaded.

## Usage

~~~
python3 validate_backlog.py backlog_inventory.csv
python3 validate_backlog.py backlog_inventory.csv -o summary.json
python3 validate_backlog.py backlog_inventory.csv --json-output rows.json
python3 validate_backlog.py backlog_inventory.csv --min-rows 6
python3 validate_backlog.py --help
~~~

## Checks

- Required columns present: `id`, `title`. Missing any is an error
  (exit 2, no summary written).
- Rows counted per `category` and per `status` when present; absent
  column gives `{}`. Blank values counted as `(blank)`.
- Duplicate ids (after stripping whitespace) rejected; blank ids
  rejected; blank lines skipped, not counted.
- `--min-rows N`: if `total_rows < N`, fails with exit 2 and writes
  no summary. N must be a non-negative integer.

Exit codes: 0 valid and summary written, 2 usage error / unreadable
or empty input / missing required column / duplicate id / blank id
/ too few rows. Errors go to stderr.

## Summary JSON

Default `summary.json` (override with `-o PATH`):

    {"total_rows": 6, "columns": ["id","title","category","status","priority"],
     "required_columns": ["id","title"],
     "category_counts": {"dataset":2,"docs":1,"model-card":2,"space":1},
     "status_counts": {"(blank)":1,"doing":2,"done":1,"todo":2},
     "duplicate_ids": [], "blank_id_rows": 0}

Flags:

- `-o PATH` / `--output PATH`: summary JSON path (default summary.json).
- `--json-output PATH`: additionally writes the same summary as JSON
  to PATH. Combined with `-o`, both files contain the same summary.
- `--min-rows N`: validation bound described above.

## Fixtures

- `fixtures/sample_backlog.csv`: 6 hand-made rows (`b-001` to `b-006`),
  categories model-card 2, dataset 2, space 1, docs 1; statuses todo 2,
  doing 2, done 1, blank 1. Duplicate/blank cases tested separately.
- `fixtures/edge_backlog.csv`: 3 rows covering blank lines, a quoted
  comma in a title (`"Check, a card"`), and whitespace-padded ids
  (`" b-101 "`, `b-102`, `b-103` after stripping). Exact summary:
  total_rows 3, category_counts {dataset:1, model-card:1, space:1},
  status_counts {doing:1, done:1, todo:1}, no duplicates, no blank ids.

## Self-test

~~~
python3 self_test.py
~~~

Run alone from this folder, no arguments, no network. Checks exact
fixture/edge summaries, `--json-output`, `--min-rows` pass/fail,
duplicate/blank/missing-column rejection, blank-line skipping, and
CLI/error exit codes. Exits 0 and prints `SELFTEST PASS` only when
every check passes.

## Untested

- UNTESTED: any real `backlog_inventory.csv` file. Only local
  hand-made fixtures and temporary files were run. Results on a real
  backlog are UNTESTED and must be checked on that local file.
- Anything not exercised by the offline self-test is UNTESTED.
