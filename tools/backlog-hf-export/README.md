# backlog-hf-export

opportunity: none

A small stdlib-only, offline exporter: it reads a `backlog_inventory.csv`
in the qwen-backlog-check package format, validates it, and writes a
Hugging Face-ready bundle into a local output folder. It uploads nothing
and makes no network calls.

## Usage

~~~
python3 export.py backlog_inventory.csv OUT_DIR
python3 export.py backlog_inventory.csv OUT_DIR --title "My backlog" --json-out report.json
~~~

- Positional 1: input CSV. Its header must contain an `id` column.
- Positional 2: output folder (created if needed).
- `--title` title used in the dataset card (default `Backlog inventory`).
- `--json-out PATH` machine-readable report, written on every reachable
  path (pass, validation failure, usage error) when its own write succeeds.

## What it checks

Before writing anything, it fails (exit 1, no bundle files written) if:

- the CSV is empty, not UTF-8, contains a NUL byte, or is malformed;
- the header has a blank or duplicate column name;
- the required `id` column is missing;
- any data row is ragged (field count differs from the header);
- any `id` is blank or duplicated.

Exit codes: `0` bundle written; `1` validation failure; `2` usage error
(input missing/unreadable, unwritable output or report, bad argument),
reported without a traceback.

## Bundle written on success

- `backlog_inventory.csv` - the input re-written as UTF-8 with LF line
  endings (CRLF/CR input is normalized), round-trip checked.
- `README.md` - dataset card with license front matter, the exact line
  `Rows: N`, and a column table. Known columns from the
  qwen-backlog-check format (`id`, `title`, `kind`, `source_url`,
  `status`, `priority`) are labelled FACT with their meaning; any other
  column is labelled UNKNOWN, meaning its meaning was not verified from
  the file alone and none is claimed.
- `SHA256SUMS` - `<sha256>  <name>` lines for the CSV and the card.

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments. It runs `export.py` on throwaway CSVs in a temp
folder and covers: a passing CRLF case (LF output, exact Rows count,
FACT/UNKNOWN labels, SHA256SUMS verifies, JSON report), duplicate id,
missing id column, ragged row, blank id (all exit 1 with no bundle),
missing input file (exit 2, JSON still written), and a bad flag
(exit 2, JSON still written, no traceback).

## Verification status

UNTESTED by the author of these files: nothing here has been run yet.
Any pass line belongs only in the record the runner writes into this
folder (`SELFTEST_OUTPUT.md`); this README claims no pass of its own.

Not covered: CSVs with embedded newlines inside quoted fields beyond
what the stdlib csv reader handles, very large files, and columns whose
true meaning differs from the sample format (those are labelled UNKNOWN
unless they are one of the six known columns). The bundle is written
locally only; publishing it to Hugging Face under
`hivepunk-310-42f12b5d/` is a separate, owner-run step.
