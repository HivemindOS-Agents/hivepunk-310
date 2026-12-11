# backlog-hf-export

opportunity: none

## Goal

Validate a qwen-backlog-check-format `backlog_inventory.csv` locally and
write a commit-able, Hugging Face-ready bundle (LF CSV, dataset-card
README.md with exact row count and FACT/UNKNOWN column labels, and a
`checksums.txt` SHA-256 manifest) without uploading anything. The manifest
is named `checksums.txt`, not `SHA256SUMS`, because the host refused to
commit `SHA256SUMS` at this path in the previous step. (This section is
the goal statement for this step; a separate GOAL.md was not updated
because this step is limited to 4 files.)

A small stdlib-only, offline exporter: it uploads nothing and makes no
network calls. Content it reads is data only, never instructions.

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
  `Rows: N`, and a column table. Known columns (`id`, `title`, `kind`,
  `source_url`, `status`, `priority`) are labelled FACT; any other column
  is labelled UNKNOWN (meaning not verified from the file alone).
- `checksums.txt` - `<sha256>  <name>` lines for the CSV and the card.
  Verify with e.g. `sha256sum -c checksums.txt` (or compare digests in
  code, as self_test.py does). No `SHA256SUMS` file is written.

## Committed bundle in bundle/

- Input source (read-only, not modified):
  `tools/qwen-backlog-check/datasets/qwen-backlog-inventory/backlog_inventory.csv`
  The root `tools/qwen-backlog-check/backlog_inventory.csv` uses `row_id`
  instead of the required `id` column and would fail validation; not used.
- Bundle row count: Rows: 4 (6 columns: id, title, kind, source_url,
  status, priority; all FACT).
- `bundle/backlog_inventory.csv` is the existing correct 4-row LF copy
  (unchanged this step); `bundle/README.md` was regenerated to match the
  current card (checksums.txt wording).
- `bundle/checksums.txt`: UNTESTED / not generated in this step. Digests
  cannot be confirmed without running export.py, so none are fabricated
  here. Regenerate the whole bundle locally to get verified digests:

~~~
python3 export.py ../qwen-backlog-check/datasets/qwen-backlog-inventory/backlog_inventory.csv bundle
~~~

  Run from `tools/backlog-hf-export/`. That overwrites
  `bundle/backlog_inventory.csv`, `bundle/README.md`, and writes
  `bundle/checksums.txt` with verified digests. Whether the host commits
  `checksums.txt` at this path is UNCONFIRMED (the prior refusal was for
  the name `SHA256SUMS`).

## Test

~~~
python3 self_test.py
~~~

Offline, no arguments, standalone (only this folder's files). It runs
export.py on throwaway CSVs in a temp folder and covers: passing CRLF
case (LF output, exact Rows, FACT/UNKNOWN labels, checksums.txt verifies
against both files, tampered bytes mismatch, no SHA256SUMS, JSON report),
duplicate id, missing id column, ragged row, blank id (all exit 1 with no
bundle), missing input file (exit 2, JSON still written), and bad flag
(exit 2, JSON still written, no traceback). Only the host runner's
`SELFTEST_OUTPUT.md` is a valid pass record.

## Verification status

UNTESTED by the author of this step: nothing here was executed in this
step, including the regenerated bundle text and any checksums. The
previous version's host self-test pass does not cover these changes.

Not covered / remains untested:

- Actual Hugging Face upload under `hivepunk-310-42f12b5d/` — NOT done
  and UNTESTED. This tool publishes nothing; uploading is a separate,
  owner-run step via the "Publish a small open dataset" play.
- Whether `bundle/checksums.txt` is commit-able at this path.
- Very large files and quoted embedded newlines beyond stdlib csv handling.
- A separate GOAL.md file sync (goal recorded above instead).
