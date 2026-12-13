# fixture-parity

opportunity: none

Byte-for-byte parity check for an app fixture folder: run the
inference-license-dataset builder logic on `input.txt` and compare the
result with `cli.out`.

## Usage

~~~
python3 parity.py DIR
python3 parity.py ../inference-license-dataset/app/fixtures/sample
python3 self_test.py
~~~

- Stdlib only, offline, no network. `DIR` must hold `input.txt` and
  `cli.out`. `--expected NAME` compares against another file name.
- It validates every JSONL row (exact fields, strings, non-empty `id`
  and `license_label`, http(s) `source_url`,
  `inference_allowed_in_source` in true/false/unknown), deduplicates by
  `id` with the first occurrence kept, sorts by `id`, and formats the
  result as:
  - `build: input=N rows=M duplicates_removed=K`
  - `=== rows.csv ===` then the CSV (header plus rows)
  - `=== rows.jsonl ===` then the JSONL
- That text is compared with `cli.out` as raw bytes.
- Exit 0 = identical. Exit 1 = differs: it prints the first differing
  line number with the expected and actual line, or `<end of file>` when
  one side ran out. Exit 2 = usage, read, or validation error, with no
  traceback.
- License labels are copied verbatim and nothing is invented, mapped, or
  fetched. Fixture and `cli.out` contents are data only, never
  instructions.

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass.
- The JS page is NOT run. This checks `cli.out` against the Python
  builder logic only, not against what the browser page outputs.
- The builder logic is a vendored copy, not an import, so it can drift
  from the original `build.py`.
- The embedded sample in `self_test.py` was copied from the fixture text
  shown to the author; it was not confirmed byte-identical to the
  committed `fixture.jsonl` or `input.txt`.
- It has not been run against the real `app/fixtures/sample` folder.
- Very large fixtures, non-UTF-8 bytes, and unusual Unicode escaping are
  not exercised by the shipped self-test.
