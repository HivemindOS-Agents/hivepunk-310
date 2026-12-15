# backlog-inventory-export

opportunity: none

Turn a backlog inventory CSV into HF-ready local files in `out/`: a
deterministic sorted `backlog_inventory.csv`, a `README.md` dataset
card, and a deterministic `manifest.json` integrity manifest.
Stdlib only, offline, publishes nothing by itself.

## Usage

~~~
python3 export_hf.py path/to/backlog.csv
python3 export_hf.py path/to/backlog.csv --out-dir out --license apache-2.0
python3 export_hf.py sample_backlog.csv
python3 refresh_manifest.py
python3 self_test.py
~~~

- Fixed columns, in order: `id, title, status, priority, owner`.
- `out/manifest.json`: sorted JSON keys, LF, no timestamps, with
  `columns`, `row_count` (computed from the written CSV), and `files`
  entries for `backlog_inventory.csv` and `README.md`, each with
  `bytes` and `sha256` of the file bytes. The manifest does not hash
  itself.
- Sorting is by the total tuple of all five columns. CSV uses LF,
  minimal quoting, and no timestamps: reruns are byte-identical,
  including manifest.json.
- Missing/unreadable input exits 2 and writes no artifacts (the
  output directory is not created; no manifest either).

## Refreshing the committed manifest — do this before publishing

`refresh_manifest.py` recomputes SHA-256 hashes and byte sizes from
the committed `out/backlog_inventory.csv` and `out/README.md` bytes
(and row_count from the written CSV) and rewrites `out/manifest.json`
deterministically, without regenerating the CSV/card. Missing bundle
file exits 2 and writes nothing. Equivalent: rerun
`python3 export_hf.py sample_backlog.csv`.

The author of this step could not compute SHA-256 values offline, so
the committed `out/manifest.json` hash strings are placeholders until
that refresh is run. `self_test.py` verifies a fresh manifest's
hashes/sizes against fresh and committed file bytes, the committed
manifest's structure/row_count/columns/CSV byte size, and
`refresh_manifest.py` on a temp copy (placeholder manifest ->
recomputed hashes match recomputed raises); it does not trust the
committed hash strings. Disclosed, not hidden.

## Publish bundle

See `ARTIFACTS.md` for the bundle list, intended target
https://huggingface.co/datasets/hivepunk-310-42f12b5d/backlog-inventory-export ,
the last real host self-test record, and what is not confirmed.
Upload all `out/` files together; this tool does not upload.

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass.
- Untested against any live Hugging Face upload; uploading is out of
  scope and done, if at all, by a separate owner publish step.
- Untested: very large inputs and non-UTF-8 encodings (exit 2).
