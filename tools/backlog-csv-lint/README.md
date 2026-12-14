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
- A UTF-8 BOM is stripped. The delimiter (comma, semicolon, or tab)
  is auto-detected from which of those characters occurs most often
  in the first non-empty (header) line; comma is the fallback.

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
- Not exercised: quoted fields spanning multiple physical lines
  (line numbers then follow csv `line_num`), non-UTF-8 bytes (read
  error, exit 2), very large files, delimiters other than comma,
  semicolon and tab, and headers where a quoted comma/semicolon/tab
  would skew delimiter detection (detection counts the raw header line).
- Credential patterns are deliberately narrow; novel or split-token
  formats will not be caught. Review flagged files by hand.
- Header aliases other than `id` (e.g. `task_id`) are reported as a
  missing id column; rename the column or extend the tool if needed.
