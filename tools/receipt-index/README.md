# receipt-index

opportunity: none

Stdlib-only indexer for a folder of research receipt JSON files. It reads
the files, writes one CSV, and does nothing else: no network, no uploads,
no changes to the receipts. It is a sibling of `receipt-lint`; the receipt
checks are copied into `receipt_index.py` so the folder stands alone.

## Status: everything here is UNTESTED

Everything in this folder is UNTESTED until the runner's self-test passes
for this commit. The result will appear in `SELFTEST_OUTPUT.md`, written by
HivemindOS. Do not read this README as a test record.

## What it does

~~~sh
python3 receipt_index.py some-folder/
python3 receipt_index.py some-folder/ -o my_index.csv
python3 self_test.py
~~~

It takes every `*.json` directly inside the folder (sorted by name, not
recursive; other files, subfolders and folders named `*.json` are ignored)
and writes `receipts_index.csv` in the current directory (or the `-o` path).

Columns, one row per file:

| column | meaning |
| --- | --- |
| filename | file name |
| sha256 | SHA-256 hex of the raw bytes (empty if unreadable) |
| claims | number of entries in `claims` (0 if absent) |
| fact, derived, unknown | claim objects with that exact label |
| decided_by | `decidedBy` (or `decided_by`); empty if absent |
| valid | `yes` or `no` |
| first_problem | first problem found; empty when valid |

Invalid JSON gets a row too (hash kept, valid `no`, problem starts
`invalid JSON`). Claims with a label outside FACT/DERIVED/UNKNOWN are
counted in `claims` but in none of the three label columns.

## Exit codes

- `0` CSV written (even if some receipts are invalid; read the `valid` column)
- `2` usage error, missing folder, or no `*.json` files (no CSV written)

## Checks used for `valid`

Copied from receipt-lint: non-empty `thesis`; non-empty `claims` where each
claim has text and a label of FACT/DERIVED/UNKNOWN, and FACT has a source;
non-empty `risks`, `unknowns` and what-would-change-my-mind; `decidedBy`
exactly `agent`. It does not judge whether content is true.

## Self-test

`python3 self_test.py` run alone in this folder, no arguments, no network.
It writes only temp files, builds good, bad, invalid-JSON and non-object
receipts, runs the tool, and compares the CSV with expected values and
independently computed hashes. It prints `SELFTEST PASS` and exits 0 only
if every check passes.

## Not confirmed

- Any behaviour, until the runner's self-test passes.
- Large folders, odd encodings (a UTF-8 BOM counts as invalid JSON) and
  spreadsheet handling of cells starting with `=` (no escaping is done).
- The copied checks may drift from receipt-lint if that tool changes later.

## Files

- `receipt_index.py` - the tool
- `self_test.py` - offline self-test
- `README.md` - this file
