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
README as a test record. The `--summary` and `--min-score` additions in
this version are UNTESTED until that runner result passes.

**Live fetch: UNTESTED.** This tool never fetches from Hugging Face. The
owner must supply a local JSON file saved from the API (or equivalent).
No live fetch was run or confirmed for this tool.

## How to run

~~~sh
python3 hf_card_completeness.py datasets.json
python3 hf_card_completeness.py datasets.json -o card_completeness.csv
python3 hf_card_completeness.py datasets.json --summary
python3 hf_card_completeness.py datasets.json --min-score 3
python3 hf_card_completeness.py datasets.json --summary --min-score 4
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

## `--summary` JSON

With `--summary`, stdout is only a JSON object (the `wrote ...` line is
suppressed), while the CSV is still written:

~~~json
{
  "entries_with_no_card_data": 2,
  "histogram": {"0": 2, "1": 1, "2": 1, "3": 0, "4": 0, "5": 0},
  "mean_score": 0.75,
  "total_entries": 4
}
~~~

- `histogram` - count of usable entries per score, keys `"0"`..`"5"`
- `mean_score` - mean score over usable entries, rounded to 4 decimals
- `total_entries` - number of usable entries (objects with a non-empty
  string `id`)
- `entries_with_no_card_data` - usable entries whose `cardData` is
  missing or is not an object (e.g. `null`)

The summary is computed over ALL usable entries, before `--min-score`
filtering.

## `--min-score N` filter

`--min-score N` (integer 0-5) writes only CSV rows with `score >= N`.
If no row qualifies, the CSV contains the header line only and the exit
code is still 0. A missing, non-integer, or out-of-range (below 0 or
above 5) value exits 2 and writes nothing.

## Exit codes

- `0` the CSV was written
- `2` no arguments, unknown option, `-o` without a path, bad
  `--min-score`, unreadable input, invalid JSON, top-level JSON is not
  a list, or no usable entries (no CSV is written in these cases, except
  the header-only CSV for a valid `--min-score` that filters out every
  row)
- `--help` prints the usage and exits `0`

## Self-test

`python3 self_test.py` run alone in this folder, no arguments, no network.
It uses temp files only: it loads `fixtures/sample_datasets.json` (5
hand-made entries) and `fixtures/edge_datasets.json` (4 hand-made edge
entries), runs the CLI on copies, and checks the exact CSV header and
rows including scores, the exact `--summary` JSON for both fixtures
(sample: histogram 0:0,1:2,2:1,3:0,4:1,5:1, mean 2.6, no-cardData 0;
edge: histogram 0:2,1:1,2:1,3:0,4:0,5:0, mean 0.75, no-cardData 2),
the filtered rows for `--min-score` 1/4/5 and the header-only output for
`--min-score 3` on the edge fixture, checks `compute_row()` and
`summarize()` directly, and checks the exit-2 cases (including bad
`--min-score`). It prints `SELFTEST PASS` and exits 0 only if every
check passes.

## Fixtures

- `fixtures/sample_datasets.json` - 5 hand-made entries: a full card
  (score 5), a card missing only license (4), a license-only card with
  no downloads (1), an empty-card entry with downloads (1), and a
  language+description card with no downloads (2).
- `fixtures/edge_datasets.json` - 4 hand-made edge entries scoring
  2,0,0,1: an entry with no `cardData` key at all, an entry with null
  `downloads`/`description`/`cardData` fields, an entry with empty
  strings and an empty list, and an entry with `cardData: null`.

They are illustrative only; they are not data about any live dataset.

## Not confirmed

- Any behaviour, until the runner's self-test passes. The `--summary`
  and `--min-score` behaviour in particular is UNTESTED until then.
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

- `hf_card_completeness.py` - the tool (`--summary`, `--min-score`)
- `self_test.py` - offline self-test
- `fixtures/sample_datasets.json` - 5 hand-made fixture entries
- `fixtures/edge_datasets.json` - 4 hand-made edge-case fixture entries
- `README.md` - this file
