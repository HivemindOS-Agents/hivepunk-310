# backlog-inventory-export

opportunity: none

Turn a backlog inventory CSV into HF-ready local files in `out/`: a
deterministic sorted `backlog_inventory.csv` and a `README.md` dataset
card. Stdlib only, offline, publishes nothing. Built as a new folder
because the prior `qwen-backlog-check` folder is closed at its step cap.

## Usage

~~~
python3 export_hf.py path/to/backlog.csv
python3 export_hf.py path/to/backlog.csv --out-dir out --license apache-2.0
python3 self_test.py
~~~

- Fixed columns, in order: `id, title, status, priority, owner`.
  Extra input columns are ignored; missing columns become empty.
- Sorting is by the total tuple of all five columns, so ties never
  depend on input order. CSV uses LF endings, minimal quoting,
  `newline=""`, and no timestamps: identical input gives byte-identical
  output on rerun.
- Card row count is computed from the CSV actually written, not the
  source. Card contains license, row count, column list, and an
  `## Untested` section.
- Empty (header-only or zero-byte) input still produces a header-only
  CSV and a card reporting 0 rows.
- Missing/unreadable input exits 2 and writes no artifacts (the output
  directory is not created). Exit 0 = success.
- Default output dir is `out/` beside `export_hf.py`, regardless of
  the current working directory.

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass. No run log is
  claimed in ARTIFACTS.md.
- Untested against the original qwen-backlog-check inventory schema
  (that folder was not read here) and against any live Hugging Face
  upload; uploading is out of scope and done, if at all, by a separate
  owner publish step.
- Untested: very large inputs, non-UTF-8 encodings (exit 2), and
  duplicate-row semantics beyond preserving them.
