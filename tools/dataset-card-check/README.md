# dataset-card-generator

opportunity: opp-310-30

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

## qwen-backlog-check publish package

`prepare_backlog_dataset.py` (stdlib, offline, uploads nothing, no
Hugging Face upload script/CLI) prepares a small dataset package
from a local `backlog_inventory.csv`:

~~~
python3 prepare_backlog_dataset.py backlog_inventory.csv -o dataset
python3 prepare_backlog_dataset.py --verify dataset
~~~

It validates required `id`/`title` columns, rejects duplicate/blank
ids, computes category/status counts, and deterministically writes
`backlog_inventory.csv` (verbatim), `summary.json`, a dataset-card
`README.md` (no invented licence/language/scores) and
`manifest.json` naming those files and the intended dataset
`hivepunk-310-42f12b5d/qwen-backlog-check`. `--repo-id ID` overrides
the intended repo. `--verify DIR` recomputes the summary and checks
every named file is present, non-empty and consistent (exit 0/2).

The `backlog_inventory.csv` in this folder is the known 6-row
hand-made fixture from backlog-csv-validator (b-001..b-006;
category model-card 2, dataset 2, space 1, docs 1; status todo 2,
doing 2, done 1, blank 1). The original qwen-backlog-check file was
not in the available tool folders, so its rows are UNCONFIRMED.

## Verify publish package

`verify_publish_package.py` (stdlib, offline, uploads nothing)
verifies a prepared package directory before the owner's publish
step:

~~~
python3 verify_publish_package.py dataset
~~~

Checks (exit 0 only if all pass, else 2 with `FAIL ...` lines):

- `manifest.json` parses, lists files with no duplicates/unsafe
  paths, and every listed file exists and is non-empty.
- `backlog_inventory.csv` has exactly 6 data rows, columns
  `id,title,category,status,priority`, category counts
  {dataset:2, docs:1, model-card:2, space:1} and status counts
  {(blank):1, doing:2, done:1, todo:2}.
- SHA-256: the package is regenerated deterministically from the
  CSV (via `prepare_backlog_dataset.py` into a temp dir) and
  `README.md`, `backlog_inventory.csv`, `summary.json` must match
  byte-for-byte; `manifest.json` must match semantically ignoring
  optional `sha256`/`files_sha256` entries, and any such hash
  entries present must match the actual files.
- No invented license/language in README front matter,
  `manifest.json`, or `summary.json`.

## Self-test

~~~
python3 self_test.py
~~~

Run alone from this folder, no arguments, no network. Checks the
exact fixture card, CSV/JSON-rows inputs, determinism, absence of
invented license, provenance lines, error exit codes, the exact
backlog publish package (files, counts, manifest, verify,
duplicate rejection), and exact pass/fail cases for
`verify_publish_package.py` (correct-hash pass; tampered file,
missing listed file, invented license, wrong 5-row counts, and
bogus manifest entry all fail). Exits 0 and prints `SELFTEST PASS`
only when every check passes.

## Untested

- UNTESTED: live Hugging Face upload. These tools only write/verify
  local files; publishing is done by the owner's publish step, after
  which the public URL https://huggingface.co/datasets/hivepunk-310-42f12b5d/qwen-backlog-check
  must be fetched and every named file checked — UNTESTED here.
- UNTESTED: the original qwen-backlog-check backlog_inventory.csv
  and any real scored summary other than local fixtures/temp files.
