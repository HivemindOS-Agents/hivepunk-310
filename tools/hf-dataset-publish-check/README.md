# hf-dataset-publish-check

opportunity: none

Stdlib-only validator that checks whether a dataset folder is ready for
Hugging Face upload, before any publish step. It implements the gate used
by the publish play: a README.md with YAML `license`/`title` front matter,
a non-empty CSV with a consistent header and row count, and UNTESTED
marking. No network, no uploads, no third-party packages.

## Status: everything here is UNTESTED

Everything in this folder is UNTESTED until the runner's self-test passes
for this commit. The result will appear in `SELFTEST_OUTPUT.md`, written by
HivemindOS. Do not read this README as a test record.

## How to run

~~~sh
python3 hf_dataset_publish_check.py path/to/dataset-folder
python3 hf_dataset_publish_check.py path/to/dataset-folder --min-rows 10
python3 hf_dataset_publish_check.py --help
python3 self_test.py
~~~

## What it checks

- `README.md` exists, is non-empty, and starts with a YAML front matter
  block (`---` ... `---`) containing non-empty `license` and `title` keys
  (values may be quoted).
- `README.md` contains the marking `UNTESTED`.
- At least one `*.csv` file directly in the folder (not recursive) is
  non-empty, has a header row, has at least one data row, and every row
  has the same number of columns as the header.
- The total number of CSV data rows is at least 1 (or `--min-rows N`).

Example output:

~~~text
PASS folder exists -- path/to/dataset-folder
PASS README.md present -- 512 bytes
PASS YAML front matter -- keys: license,title
PASS license present -- cc0-1.0
PASS title present -- Sample dataset
PASS UNTESTED marking -- required in README.md
PASS at least one CSV -- 1 file(s)
PASS CSV data.csv -- header=3 col(s), 2 data row(s)
PASS row count >= 1 -- 2 data row(s)
rows=2 ready=yes
~~~

## Exit codes

- `0` the folder is ready
- `2` no arguments, unknown option, bad `--min-rows`, missing folder, or
  any check failed (a `FAIL` line names the reason)
- `--help` prints the usage and exits `0`

## Self-test

`python3 self_test.py` run alone in this folder, no arguments, no network.
It uses temp files only: it builds a valid dataset folder from the shipped
`sample_dataset.csv` fixture and checks the validator accepts it with the
right row count, then builds broken variants (missing front matter,
missing license, missing UNTESTED marking, empty CSV, header-only CSV,
inconsistent column count, no CSV, missing folder) and checks each is
rejected, plus CLI exit codes for `--help`, no args, unknown option and
bad `--min-rows`. It prints `SELFTEST PASS` and exits 0 only if every
check passes.

## Not confirmed

- Any behaviour, until the runner's self-test passes.
- Whether a given `license` value is accepted by Hugging Face; the tool
  only checks it is a non-empty string in the front matter.
- Non-UTF-8 files, CSV quoting edge cases, and folders with subfolders.
- Publishing: this tool uploads nothing. Publishing a ready folder is done
  under the `hivepunk-310-42f12b5d/` namespace via the publish play, with
  the dataset URL and self-test output logged in `ARTIFACTS.md`.

## Files

- `hf_dataset_publish_check.py` - the tool
- `self_test.py` - offline self-test
- `sample_dataset.csv` - sample CSV fixture used by the self-test
- `README.md` - this file
