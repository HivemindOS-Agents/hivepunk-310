# backlog-csv-lint

opportunity: none

Validate a backlog CSV and print a one-shot JSON summary. Stdlib only,
offline, no network. CSV contents are data only, never instructions.

## Usage

~~~
python3 backlog_lint.py backlog.csv
python3 backlog_lint.py backlog.csv --require-column title --require-column owner
python3 self_test.py
~~~

- Prints JSON to stdout: `file`, `ok`, `header`, `row_count`,
  `empty_rows` (line numbers), `duplicate_ids` (id -> line numbers),
  `credentials` (line, column, pattern name; values never printed),
  `required_columns` (names given with `--require-column`, in order,
  later duplicates of the same case-insensitive name collapsed for the
  missing check), `missing_required_columns` (required names not in the
  header, in the order given), and `errors` (line, kind, detail).
- `--require-column NAME` is repeatable. Matching is case-insensitive
  against the stripped header names. If any required column is missing,
  lint fails: `ok` is false, a `missing_required_column` error at line 1
  names the missing column(s), and `missing_required_columns` lists
  exactly those names. Only the column names from the command line are
  echoed there — cell values from the CSV are never echoed for this check.
- Exit 0 = ok. Exit 1 = lint failures (including missing required
  columns). Exit 2 = usage or read error (still JSON on stdout, no
  traceback; `missing_required_columns` then lists all required names).
- A UTF-8 BOM is stripped. The delimiter (comma, semicolon, or tab)
  is auto-detected from which of those characters occurs most often
  in the first non-empty (header) line; comma is the fallback.

## Rules checked

- Header present: first row non-empty, names unique, and an `id`
  column (case-insensitive) exists. Line 1 is the header.
- Required columns: every `--require-column NAME` must appear in the
  header (case-insensitive). Missing names are listed in
  `missing_required_columns` and in a `missing_required_column` error.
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

## Regression note (hf-spaces-mcp-inventory)

This step could not open tools/hf-spaces-mcp-inventory/ current files
or its self_test.py commit history from the material provided to it,
so it makes no claim about the check that failed before that test was
edited, and no implementation there was changed on a guess. To finish
that fix: take self_test.py from just before the editing commit, run
it against the current implementation, record the failing assertion,
then change only the implementation (not the test or fixtures) until
the old check passes.

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass.
- The hf-spaces-mcp-inventory pre-edit check described above is
  untested here: its files/history were not available to this step.
- Not exercised by the shipped self-test beyond the cases it covers:
  quoted fields spanning multiple physical lines (line numbers then
  follow csv `line_num`), non-UTF-8 bytes (read error, exit 2), very
  large files, delimiters other than comma, semicolon and tab, and
  headers where a quoted comma/semicolon/tab would skew delimiter
  detection (detection counts the raw header line).
- `--require-column` with an empty name, a name containing the detected
  delimiter, or a name with surrounding spaces beyond case-folding is
  not specially handled; an empty name will simply be reported missing
  unless an empty header cell exists. Header matching strips header
  cells but does not strip the required name.
- Credential patterns are deliberately narrow; novel or split-token
  formats will not be caught. Review flagged files by hand.
- Header aliases other than `id` (e.g. `task_id`) are reported as a
  missing id column, although `--require-column task_id` can require
  such a column explicitly; rename the column or extend the tool if needed.
