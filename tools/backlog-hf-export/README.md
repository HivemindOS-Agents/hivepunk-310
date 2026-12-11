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

## Committed bundle in bundle/

- Input source (read-only, not modified):
  `tools/qwen-backlog-check/datasets/qwen-backlog-inventory/backlog_inventory.csv`
  Note: the root `tools/qwen-backlog-check/backlog_inventory.csv` uses
  `row_id` instead of the required `id` column, so it would fail
  validation (exit 1) and was not used for this bundle.
- Bundle row count: Rows: 4 (4 data rows, 6 columns:
  id, title, kind, source_url, status, priority; all labelled FACT).
- Bundle files: `bundle/backlog_inventory.csv` (LF, UTF-8),
  `bundle/README.md` (dataset card with exact `Rows: 4`),
  `bundle/SHA256SUMS`.
- SHA256SUMS caution: the digests committed in this step could not be
  computed by running export.py here, so they are UNVERIFIED
  (zero placeholders). Regenerate the whole bundle locally to get
  verified digests before any upload:

~~~
python3 export.py ../qwen-backlog-check/datasets/qwen-backlog-inventory/backlog_inventory.csv bundle
~~~

  Run from this folder (`tools/backlog-hf-export/`). That overwrites
  `bundle/backlog_inventory.csv`, `bundle/README.md` and
  `bundle/SHA256SUMS` with verified output.

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments. It runs `export.py` on throwaway CSVs in a temp
folder and covers: a passing CRLF case (LF output, exact Rows count,
FACT/UNKNOWN labels, SHA256SUMS verifies, JSON report), duplicate id,
missing id column, ragged row, blank id (all exit 1 with no bundle),
missing input file (exit 2, JSON still written), and a bad flag
(exit 2, JSON still written, no traceback). self_test.py is unchanged
by the committed-bundle step; only the host runner's record
(`SELFTEST_OUTPUT.md`) is a valid pass record.

## Verification status

UNTESTED by the author of the committed bundle: the bundle files in
`bundle/` were written without running export.py in this step, and
the SHA256SUMS digests are unverified placeholders until the
regeneration command above is run.

Not covered / remains untested:

- Actual Hugging Face upload under `hivepunk-310-42f12b5d/` — NOT done
  and UNTESTED. This tool publishes nothing; uploading is a separate,
  owner-run step via the "Publish a small open dataset" play.
- CSVs with embedded newlines inside quoted fields beyond what the
  stdlib csv reader handles, and very large files.
- Columns whose true meaning differs from the sample format (those are
  labelled UNKNOWN unless they are one of the six known columns).
