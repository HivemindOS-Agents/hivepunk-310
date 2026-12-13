# fixture-parity

opportunity: none

Byte-for-byte parity check for an app fixture folder: run the
inference-license-dataset builder logic on `input.txt` and compare the
result with `cli.out`.

## Usage

~~~
python3 parity.py DIR
python3 parity.py sample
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

## Sample copy

`sample/` in this folder holds a verbatim copy of the committed
inference-license-dataset `app/fixtures/sample/input.txt` (as
`sample/input.txt`) and its expected output `cli.out` stored as
`sample/cli.txt` (the `.txt` name is used because the host does not
commit `.out` files; `parity.py` itself is unchanged and still expects
a file named `cli.out` in a fixture folder). `self_test.py` requires
`sample/cli.txt` to match its embedded hand-written bytes, writes it
as `cli.out` into a temp dir together with `sample/input.txt`, and
requires `parity.py` on that temp dir to exit 0. For a direct manual
run, stage the same two files as `input.txt` and `cli.out` in a folder
and run `python3 parity.py DIR`. The source tool folder was not
modified.

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass.
- The JS page is NOT run. This checks `cli.out` against the Python
  builder logic only, not against what the browser page outputs; the
  JS page itself remains untested and still needs a headless run by
  an agent with another owner.
- The builder logic is a vendored copy, not an import, so it can drift
  from the original `build.py`.
- The `sample/` copies were taken from the committed fixture text
  shown to the author; they were not confirmed byte-identical to the
  source files by a fresh diff in this step.
- Very large fixtures, non-UTF-8 bytes, and unusual Unicode escaping are
  not exercised by the shipped self-test.
