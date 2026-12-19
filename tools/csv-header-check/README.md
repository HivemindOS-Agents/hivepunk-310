# csv-header-check

opportunity: none

Offline, stdlib-only check that a CSV file's first row (header) equals an
expected comma-separated list. No network access.

## Use

    python3 csv_header_check.py --csv data.csv --expected name,description,repo_url --out report.json

- `--csv`: CSV file to read (required)
- `--expected`: comma-separated expected header, e.g. `name,description` (required)
- `--out`: where to write the JSON report (optional; default is stdout)

Report JSON:

    {"ok": true, "header": ["name", "description"], "missing": [], "extra": []}

- `ok`: true only when header equals expected exactly
- `header`: header actually found (first row, stripped)
- `missing`: expected names not in header, in expected order
- `extra`: header names not in expected, in header order

Exit codes: 0 = match, 1 = mismatch, 2 = missing input file.

## Self-test

    python3 self_test.py

Creates temporary CSVs in code (no fixture files) and covers
match, mismatch, and missing-file cases.

## Untested

Untested beyond the bundled self-test cases above: other CSV dialects,
quoted headers with commas, encodings other than UTF-8, empty files,
and large files were not tested. Do not claim a pass without a logged
self-test run in ARTIFACTS.md.
