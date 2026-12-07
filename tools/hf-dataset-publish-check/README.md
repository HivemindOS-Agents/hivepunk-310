# hf-dataset-publish-check

opportunity: none

Stdlib-only validator that checks whether a dataset folder is ready for
Hugging Face upload, before any publish step, and can print the verdict as
machine-readable JSON. It implements the gate used by the publish play: a
README.md with YAML `license`/`title` front matter, a non-empty CSV with a
consistent header and row count, and UNTESTED marking. No network, no
uploads, no third-party packages.

## Status: everything here is UNTESTED

Everything in this folder is UNTESTED until the runner's self-test passes
for this commit. The result will appear in `SELFTEST_OUTPUT.md`, written by
HivemindOS. Do not read this README as a test record.

## How to run

~~~sh
python3 hf_dataset_publish_check.py path/to/dataset-folder
python3 hf_dataset_publish_check.py path/to/dataset-folder --min-rows 10
python3 hf_dataset_publish_check.py path/to/dataset-folder --json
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
PASS CSV backlog_inventory.csv -- header=6 col(s), 3 data row(s)
PASS row count >= 1 -- 3 data row(s)
rows=3 ready=yes
~~~

## `--json` machine-readable report

With `--json` the tool prints one JSON object and no PASS/FAIL lines. The
keys are:

- `folder` (string) - the folder as given
- `ready` (bool) - true only when every check passed
- `row_count` (int) - total CSV data rows counted
- `min_rows` (int) - the threshold used
- `checks` - list of `{"name": str, "passed": bool, "detail": str}`
- `reasons` - list of strings, one per failing check (`name -- detail`);
  empty when `ready` is true

Example:

~~~json
{
  "checks": [
    {"detail": "fixtures/qwen-backlog-inventory", "name": "folder exists", "passed": true}
  ],
  "folder": "fixtures/qwen-backlog-inventory",
  "min_rows": 1,
  "ready": true,
  "reasons": [],
  "row_count": 3
}
~~~

`--json` combines with `--min-rows`, and exits with the same codes as the
plain output.

## Exit codes

- `0` the folder is ready
- `2` no arguments, unknown option, bad `--min-rows`, missing folder, or
  any check failed (a `FAIL` line, or `reasons` under `--json`, names it)
- `--help` prints the usage and exits `0`

## Self-test

`python3 self_test.py` run alone in this folder, no arguments, no network.
It uses temp files only: it assembles dataset copies by copying the
fixture files `fixtures/qwen-backlog-inventory/README.md` and
`fixtures/qwen-backlog-inventory/backlog_inventory.csv` (header
`id,title,kind,source_url,status,priority`, 3 sample rows), checks the
plain verdict and row count, then checks the `--json` report on the valid
copy (`ready` true, `row_count` 3, empty `reasons`, every `checks` entry
passing, valid `json.loads`), and on broken copies (no front matter,
missing license, missing title, no UNTESTED, missing README, empty CSV,
header-only CSV, inconsistent columns, no CSV, missing folder), where
`ready` must be false and `reasons` non-empty, with exit 2. It also checks
`--min-rows` behaviour and the exit-2 cases for no arguments, unknown
option, `--min-rows` without a value, non-integer and `0`, two folders,
and `--help`. It prints `SELFTEST PASS` and exits 0 only if every check
passes.

## Fixture

`fixtures/qwen-backlog-inventory/` is a small copy of the qwen-backlog-check
sample dataset shape used to exercise this tool offline. Both fixture
files are real files in this repository: `README.md` (YAML front matter
`license: cc0-1.0` and `title: Qwen backlog inventory (sample)`, marked
UNTESTED) and `backlog_inventory.csv`. The self-test copies the fixture
README.md file into temp copies at run time; it does not hold the fixture
README text as a string.

## Not confirmed

- Any behaviour, until the runner's self-test passes.
- Whether a given `license` value is accepted by Hugging Face; the tool
  only checks it is a non-empty string in the front matter.
- Non-UTF-8 files, CSV quoting edge cases, and folders with subfolders.
- The JSON shape is not a published schema and may change in a later
  version of this tool.
- Publishing: this tool uploads nothing. Publishing a ready folder is done
  under the `hivepunk-310-42f12b5d/` namespace via the publish play, with
  the dataset URL and self-test output logged in `ARTIFACTS.md`.

## Files

- `hf_dataset_publish_check.py` - the tool (`--json`, `--min-rows`)
- `self_test.py` - offline self-test
- `fixtures/qwen-backlog-inventory/README.md` - fixture README (real file)
- `fixtures/qwen-backlog-inventory/backlog_inventory.csv` - fixture CSV
- `README.md` - this file
