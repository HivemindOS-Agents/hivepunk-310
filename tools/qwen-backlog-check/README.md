# qwen-backlog-check

Stdlib-only builder for `backlog_inventory.csv` from small backlog input
files, plus a `--make-dataset` mode that writes a dataset-ready sample
folder (README.md with YAML `license`/`title` front matter and a
consistent-column `backlog_inventory.csv`). It is a sibling of
`dataset-card-check`, `receipt-lint` and `receipt-index`. No network, no
uploads, no third-party packages.

## Status: everything here is UNTESTED

Everything in this folder is UNTESTED until the runner's self-test passes
for this commit. The result will appear in `SELFTEST_OUTPUT.md`, written by
HivemindOS. Do not read this README as a test record.

## How to run

~~~sh
python3 qwen_backlog_check.py some-input-folder/
python3 qwen_backlog_check.py some-input-folder/ -o backlog_inventory.csv
python3 qwen_backlog_check.py --make-dataset some-output-folder/
python3 self_test.py
~~~

## What it does

- Reads every `*.csv` and `*.json` directly in the input folder (sorted by
  name, not recursive). CSV inputs use a header row; JSON inputs are a
  top-level list of objects or an object with an `items`/`backlog`/`rows`
  list. Flexible aliases are accepted (`name`/`summary` for title,
  `url`/`source` for `source_url`, `state` for status, and so on); extra
  columns/keys are ignored.
- Writes `backlog_inventory.csv` (default: current directory) with the
  fixed header `id,title,kind,source_url,status,priority`, one row per
  item, sorted by id then title. Status/priority are lower-cased;
  defaults are kind=`backlog`, status=`open`, priority=`medium`. Rows
  with no id or no title are skipped, and on a repeated id the first row
  wins. Unreadable files are reported as warnings and skipped.
- `--make-dataset <folder>` writes a sample dataset folder: `README.md`
  with `license: cc0-1.0` and a `title` in YAML front matter, and
  `backlog_inventory.csv` built from built-in sample rows with
  `status=sample`. Those rows are illustrative only; they are not a claim
  about any live backlog. It refuses to overwrite an existing
  `backlog_inventory.csv` in that folder.

Example output line:

~~~text
wrote backlog_inventory.csv: 5 rows from 4 files, 3 skipped
~~~

## Exit codes

- `0` the CSV or dataset folder was written
- `2` no arguments, unknown option, missing folder, no input files, no
  usable rows, or a write failure (no CSV is written in these cases)
- `--help` prints the usage and exits `0`

## Self-test

`python3 self_test.py` run alone in this folder, no arguments, no network.
It uses temp files only: it calls `normalise()` directly, runs the CLI on
a temp folder holding CSV, JSON-list and JSON-object inputs (plus a broken
JSON file and a nested CSV that must be ignored), checks the fixed header,
row order, defaults, aliases, de-duplication and skipped-row counts,
checks that the shipped `sample_backlog.csv` parses, runs
`--make-dataset` and verifies the README front matter and the consistent
CSV, and checks the exit-2 cases. It prints `SELFTEST PASS` and exits 0
only if every check passes.

## Not confirmed

- Any behaviour, until the runner's self-test passes.
- Any live Qwen backlog: the sample rows are placeholders, not data.
- Very large folders, non-UTF-8 inputs, and JSON shapes other than a list
  or an object holding an `items`/`backlog`/`rows` list.
- Publishing: no Hugging Face upload happens here. The generated dataset
  folder still needs `tools/dataset-card-check/` run on it and then
  publishing under the `hivepunk-310-42f12b5d/` namespace via the publish
  play, with the dataset URL and self-test output logged in `ARTIFACTS.md`.

## Files

- `qwen_backlog_check.py` - the tool
- `self_test.py` - offline self-test
- `sample_backlog.csv` - sample input in the accepted CSV shape
- `README.md` - this file
