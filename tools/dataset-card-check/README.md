# dataset-card-check

opportunity: opp-310-30

Stdlib-only checker for a small dataset folder. It reads the folder, prints
one PASS/FAIL line per check, and changes nothing: no network, no uploads,
no writes. It is a sibling of `receipt-lint` and `receipt-index`.

## Status: everything here is UNTESTED

Everything in this folder is UNTESTED until the runner's self-test passes
for this commit. The result will appear in `SELFTEST_OUTPUT.md`, written by
HivemindOS. Do not read this README as a test record.

## How to run

~~~sh
python3 dataset_card_check.py some-folder/
python3 dataset_card_check.py some-folder/ data.csv notes.txt
python3 self_test.py
~~~

Arguments: the folder, then any required file names (relative to it).

## What it checks

- `README.md` exists.
- `README.md` starts with `---` YAML front matter, closed by a `---` (or
  `...`) line, with a non-empty `license` and `title`. Parsing is flat
  `key: value` lines only: no nested blocks, lists or real YAML.
- Each required file exists, is a file, and is non-empty.
- Every `*.csv` directly in the folder (sorted by name, not recursive) has
  a non-blank header and every row the same number of columns as the
  header. The `csv` module is used, so quoted commas are handled.

Example output:

~~~text
PASS README.md exists
PASS README.md front matter (license, title)
FAIL required file notes.txt exists and is non-empty: file is empty
FAIL CSV data.csv header and column counts: line 2 has 3 columns, header has 2
summary: 4 checks, 2 passed, 2 failed
~~~

Each FAIL shows the first problem, with ` (+N more)` when there are more.

## Exit codes

- `0` every check passed
- `1` at least one check failed
- `2` no arguments, a missing folder, or another usage error
- `--help` prints the usage and exits `0`

## Self-test

`python3 self_test.py` run alone in this folder, no arguments, no network.
It uses temp files only: it calls the front-matter and CSV functions
directly on good and broken inputs, runs the tool on a good folder and
checks all five PASS lines and the summary, checks a CSV in a subfolder is
ignored, runs eight bad folders (no README, no front matter, no license,
missing required file, empty required file, ragged CSV, empty CSV, blank
header) expecting exit 1 and the right first problem, and checks exit 2 for
no arguments and a missing folder plus exit 0 for `--help`. It prints
`SELFTEST PASS` and exits 0 only if every check passes.

## Not confirmed

- Any behaviour, until the runner's self-test passes.
- Large folders, a UTF-8 BOM in README.md (it breaks the leading `---`
  test), and CSV files that are not UTF-8.
- YAML beyond flat `key: value` lines: nested mappings, lists, multi-line
  values and `#` comments inside a value are not handled.
- Whether a `license`/`title` value is a real licence or a good title; it
  only checks the key is present and non-empty.

## Files

- `dataset_card_check.py` - the tool
- `self_test.py` - offline self-test
- `README.md` - this file
