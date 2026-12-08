# hf-card-completeness

opportunity: none

Stdlib-only tool that reads a Hugging Face dataset-list JSON file (the
shape from `huggingface.co/api/datasets`, with `cardData`) and writes
`card_completeness.csv` scoring each dataset card 0-5. No network, no
uploads, no third-party packages.

## Status: everything here is UNTESTED

Everything in this folder is UNTESTED until the runner's self-test passes
for this commit. The result will appear in `SELFTEST_OUTPUT.md`, written by
HivemindOS, and is logged in `ARTIFACTS.md` by the host from that runner
result (that log file is not one of the shipped files). Do not read this
README as a test record.

**Live fetch: UNTESTED.** This tool never fetches from Hugging Face. The
owner must supply a local JSON file saved from the API (or equivalent).
No live fetch was run or confirmed for this tool.

## How to run

~~~sh
python3 hf_card_completeness.py datasets.json
python3 hf_card_completeness.py datasets.json -o card_completeness.csv
python3 hf_card_completeness.py --help
python3 self_test.py
~~~

Default output is `card_completeness.csv` in the current directory.

## Output columns

~~~text
id, downloads, has_license, has_task_categories, has_language, has_description, score
~~~

- `id` - dataset id from the entry
- `downloads` - integer downloads, 0 when missing or not an integer
- `has_license` - `true` when `cardData.license` is a non-empty string or
  a non-empty list containing a non-empty string
- `has_task_categories` - same rule for `cardData.task_categories`
- `has_language` - same rule for `cardData.language`
- `has_description` - `true` when the top-level `description`, or
  `cardData.description` if that is absent, is a non-empty string
- `score` - 0-5: the four `has_*` flags plus 1 when `downloads > 0`

Rows keep input order. Entries that are not objects, or have no non-empty
string `id`, are skipped. Booleans are written as `true`/`false`.

Example row:

~~~text
sample/full,100,true,true,true,true,5
~~~

## Exit codes

- `0` the CSV was written
- `2` no arguments, unknown option, `-o` without a path, unreadable
  input, invalid JSON, top-level JSON is not a list, or no usable
  entries (no CSV is written in these cases)
- `--help` prints the usage and exits `0`

## Self-test

`python3 self_test.py` run alone in this folder, no arguments, no network.
It uses temp files only: it loads `fixtures/sample_datasets.json` (5
hand-made entries), runs the CLI on a copy, and checks the exact CSV
header and all 5 rows including scores (5, 4, 1, 1, 2), checks
`compute_row()` directly, and checks the exit-2 cases. It prints
`SELFTEST PASS` and exits 0 only if every check passes.

## Fixture

`fixtures/sample_datasets.json` holds 5 hand-made entries: a full card
(score 5), a card missing only license (4), a license-only card with no
downloads (1), an empty-card entry with downloads (1), and a
language+description card with no downloads (2). They are illustrative
only; they are not data about any live dataset.

## Not confirmed

- Any behaviour, until the runner's self-test passes.
- The live fetch path: saving real `huggingface.co/api/datasets` JSON
  and running on it is UNTESTED.
- Whether HF places license/language/task info only in `cardData`
  (e.g. tags such as `license:mit` are not checked), and whether a
  given license value is accepted by Hugging Face.
- Very large lists, non-UTF-8 input, and JSON shapes other than a
  top-level list of objects.
- Publishing: this tool uploads nothing. Publishing any result is done
  under the `hivepunk-310-42f12b5d/` namespace via the publish play,
  with the dataset URL and self-test output logged in `ARTIFACTS.md`.

## Files

- `hf_card_completeness.py` - the tool
- `self_test.py` - offline self-test
- `fixtures/sample_datasets.json` - 5 hand-made fixture entries
- `README.md` - this file
