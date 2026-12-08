# hf-card-completeness

opportunity: opp-310-47

Scores Hugging Face dataset cards for completeness, offline, using
only the Python standard library.

## Usage

~~~
python3 hf_card_completeness.py <datasets.json>
python3 hf_card_completeness.py <datasets.json> -o card_completeness.csv
python3 hf_card_completeness.py <datasets.json> --summary
python3 hf_card_completeness.py <datasets.json> --min-score 3
python3 hf_card_completeness.py <datasets.json> --json-output rows.json
python3 hf_card_completeness.py <datasets.jsonl> --json-output rows.json
python3 hf_card_completeness.py --help
~~~

Input is a local JSON list in the shape returned by
`huggingface.co/api/datasets`, where each entry may have `id`,
`downloads`, `description`, and a `cardData` object. A file whose name
ends in `.jsonl` is read as JSON Lines: one JSON object per non-blank
line. This tool does NOT fetch anything.

UNTESTED: the live fetch — obtaining the dataset-list JSON from the
Hugging Face API — is UNTESTED. Supply that JSON as a local file; no
network call is made by this tool and no live result is claimed.

## Output and score

The CSV output (default `card_completeness.csv`) has columns:

    id, downloads, has_license, has_task_categories, has_language,
    has_description, score

Booleans are written as `true`/`false`. Rows keep input order.
Entries that are not objects, or have no non-empty string `id`, are
skipped. Missing/non-integer `downloads` counts as 0.

Definitions (all based on `cardData` unless noted):

- `has_license`: `cardData.license` is a non-empty string or a
  non-empty list containing a non-empty string.
- `has_task_categories`: `cardData.task_categories` is a non-empty
  string or a non-empty list containing a non-empty string.
- `has_language`: `cardData.language` is a non-empty string or a
  non-empty list containing a non-empty string.
- `has_description`: the top-level `description`, or
  `cardData.description` if present, is a non-empty string after
  stripping whitespace.
- `score`: 0-5, the sum of the four `has_*` flags plus 1 when
  `downloads > 0`.

## Flags

- `--summary`: print a JSON summary to stdout and only the JSON
  (the `wrote ...` line is suppressed). Computed over ALL usable
  entries, before `--min-score` filtering. Shape:
  `{"total_entries": int, "mean_score": float, "histogram":
  {"0".."5": int}, "entries_with_no_card_data": int}`.
  `mean_score` is `round(mean, 4)`.
- `--min-score N`: only write rows with score >= N, where N is an
  integer 0-5. If no row qualifies, the CSV still contains the
  header line only and the exit code is 0.
- `--json-output PATH`: also write the same filtered scored rows
  as a JSON array to PATH, with the same fields in the same order
  as the CSV columns. Values keep native JSON types: `id` is a
  string, `downloads` and `score` are integers, and the `has_*`
  flags are true/false. The CSV is still written as usual.

Exit codes: 0 written, 2 usage error / unreadable input / invalid
JSON / invalid JSONL line / not a list / no usable entries / bad
`--min-score` / bad `--json-output`. Nothing is uploaded.

## Fixtures

- `fixtures/sample_datasets.json`: 5 hand-made JSON entries
  scoring 5, 4, 1, 1, 2.
- `fixtures/edge_datasets.json`: 4 JSON entries covering missing
  `cardData`, null `cardData`, null fields, and empty strings,
  scoring 2, 0, 0, 1.
- `fixtures/jsonl_input.jsonl`: 3 JSONL entries (one JSON object
  per line) with ids `jsonl/full`, `jsonl/empty`, `jsonl/partial`,
  scoring 5, 0, 2. Read it by passing the `.jsonl` file as the
  input path, e.g.
  `python3 hf_card_completeness.py fixtures/jsonl_input.jsonl --json-output rows.json`.

## Self-test

~~~
python3 self_test.py
~~~

Run alone from this folder, with no arguments and no network. It
exits 0 and prints `SELFTEST PASS` only when every check passes,
including exact CSV rows, exact `--json-output` JSON rows, exact
`--summary` JSON, `--min-score` filtering, and the JSONL fixture.

## Untested

- Live fetch of the Hugging Face datasets API: UNTESTED (see above).
- Anything not exercised by the offline self-test on the local
  fixtures is UNTESTED.
