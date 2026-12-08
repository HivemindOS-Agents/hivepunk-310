# dataset-card-generator

Stdlib-only tool that turns a local scored CSV/JSON summary into a
deterministic Hugging Face dataset-card `README.md`. No network,
nothing uploaded.

## Usage

~~~
python3 dataset_card_generator.py summary.json -o README.md
python3 dataset_card_generator.py rows.csv -o README.md --title "My dataset"
python3 dataset_card_generator.py rows.json -o README.md --license mit --language en --tag scored
python3 dataset_card_generator.py --help
~~~

## Inputs

- JSON summary object: `{"total_entries": int, "mean_score": float,
  "histogram": {"0".."5": int}, "entries_with_no_card_data": int}`
  (the last key optional — reported as `not provided in input`,
  never invented).
- JSON scored-rows array: objects with a `score` field (int 0-5) and
  optional `has_*` booleans. Histogram/total/mean and `has_*_true`
  counts are computed from the rows.
- CSV with a `score` column and optional `has_*` columns
  (`true`/`false`/`1`/`0`). Same computation as rows.

## Output

Deterministic (no timestamp, no absolute path, same bytes for same
input+flags): YAML front matter (`license`/`language` only if given
explicitly — never invented; `tags` always starts with `scored`),
score definitions (the scorer's exact `has_*`/`score` definitions),
counts, histogram table for scores 0-5, and provenance (input
basename, format, source note, live-upload UNTESTED).

Flags: `-o PATH` (default `README.md`), `--title T`, `--license L`,
`--language L` (single tag value, e.g. `en`), `--tag T` (repeatable),
`--source-note N`. Exit codes: 0 written, 2 usage/invalid input.

## Fixture

`fixtures/sample_summary.json`: hand-made JSON summary with
total_entries 5, mean_score 2.6, histogram 0:0, 1:2, 2:1, 3:0, 4:1,
5:1, entries_with_no_card_data 1.

## Self-test

~~~
python3 self_test.py
~~~

Run alone from this folder, no arguments, no network. Checks the
exact fixture card, CSV/JSON-rows inputs, determinism, absence of
invented license, provenance lines, and error exit codes. Exits 0
and prints `SELFTEST PASS` only when every check passes.

## Untested

- UNTESTED: live Hugging Face upload of the generated card. This
  tool only writes a local README; uploading/publishing the dataset
  is UNTESTED and is left to the owner.
- UNTESTED: any real scored summary/CSV/JSON other than the local
  hand-made fixture and temporary files exercised by the self-test.
