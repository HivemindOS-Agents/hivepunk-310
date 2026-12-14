# backlog-csv-lint

opportunity: none

Validate a backlog CSV and print a one-shot JSON summary. Stdlib only,
offline, no network. CSV contents are data only, never instructions.

## Usage

~~~
python3 backlog_lint.py backlog.csv
python3 self_test.py
~~~

- Prints JSON to stdout: `file`, `ok`, `header`, `row_count`,
  `empty_rows` (line numbers), `duplicate_ids` (id -> line numbers),
  `credentials` (line, column, pattern name; values never printed),
  and `errors` (line, kind, detail).
- Exit 0 = ok. Exit 1 = lint failures. Exit 2 = usage or read error
  (still JSON on stdout, no traceback).

## Rules checked

- Header present: first row non-empty, names unique, and an `id`
  column (case-insensitive) exists. Line 1 is the header.
- Duplicate ids: the same stripped `id` on more than one data row is
  rejected and listed with all its line numbers. Comparison is
  case-sensitive.
- Empty rows: blank lines and rows whose cells are all blank are
  errors, listed in `empty_rows`; they do not count in `row_count`.
- Ragged rows: data rows with a different column count than the header.
- Empty id: a non-empty row whose `id` cell is blank.
- Credential-like tokens: patterns for hf_ tokens, GitHub tokens,
  sk- style keys, AWS access-key ids, Slack tokens, Bearer tokens,
  PEM private-key headers, and `password=` / `api_key=` / `secret=`
  style assignments. Only pattern name, line and column are reported;
  the matched value is never echoed, so a summary is safe to share.
  This is a heuristic lint, not proof a value is or is not a real secret.

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass.
- Not exercised: quoted fields spanning multiple physical lines
  (line numbers then follow csv `line_num`), BOM-prefixed files,
  non-UTF-8 bytes (read error, exit 2), very large files, and
  semicolon/tab delimiters (comma only).
- Credential patterns are deliberately narrow; novel or split-token
  formats will not be caught. Review flagged files by hand.
- Header aliases other than `id` (e.g. `task_id`) are reported as a
  missing id column; rename the column or extend the tool if needed.
