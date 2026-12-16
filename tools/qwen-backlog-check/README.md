# qwen-backlog-package

opportunity: opp-310-35

Stdlib-only, offline tool that turns an existing `backlog_inventory.csv`
(produced by `tools/qwen-backlog-check`) into a validated Hugging Face
dataset package. It publishes nothing.

## Build a package

~~~
python3 package.py build backlog_inventory.csv out/ --json-out report.json
~~~

Writes into `out/`:

- a deterministic CSV copy (UTF-8, LF line endings, minimal quoting,
  original filename and row order preserved);
- `README.md` - a dataset card containing the exact line `Rows: N`;
- `manifest.json` - `{"count": N, "files": {name: {"sha256": ..., "bytes": ...}}}`
  for the CSV and the README (sorted keys).

Validation during build: header has no duplicates/blank names and contains
`id`; every row has the header width (strict CSV parsing); `id` values are
non-blank and unique. Printed `PASS`/`FAIL <name>: <reason>` lines are
mirrored to `--json-out` as
`{ok, mode, source, package_dir, rows, counts:{checks,passed,failed}, checks:[{name,status,passed,reason}]}`.
Checks: `columns`, `rows`, `csv-copy`, `readme-rows`, `manifest`.

## Verify a package

~~~
python3 package.py verify out/ --json-out report.json
~~~

Re-reads the package and checks: `load` (manifest lists exactly one CSV +
README, and every listed name is a plain file name inside the package
folder), `columns`, `rows`, `manifest-hashes` (recomputed SHA-256 and byte
size per file), `readme-rows` (card `Rows: N` == CSV data rows == manifest
`count`).

Exit codes (both modes): `0` = all checks pass, `1` = a validation check
failed (row-count mismatch, duplicate/missing columns, hash mismatch,
malformed/ragged CSV, duplicate ids, unsafe manifest name), `2` = usage
error (missing/unreadable input or manifest, bad arguments, unwritable
`--json-out`). `--json-out` is written on every path that requested it:
validation failures (exit 1), usage errors and argparse errors (exit 2). On
a build validation failure the report is still written; files from later
stages may be absent.

## Test

~~~
python3 self_test.py   # no arguments, no network
~~~

Offline: builds a passing fixture (asserts deterministic bytes, exact
`Rows: 2` line, manifest hashes recomputed independently, `--json-out`
schema), then mutates copies for row-count mismatch, duplicate columns,
missing `id` column, SHA-256 mismatch, malformed (unclosed quote) and
ragged CSV, asserting exit 1 with the expected reason, plus exit 2 for a
missing source/package, no subcommand and a bad flag.

Verification status: the run record for this folder is SELFTEST_OUTPUT.md,
written by the HivemindOS runner. This README makes no pass claim of its own;
nothing here was executed by the author of these files.

## Repair trace (2026-12-11)

Every CLI case in `self_test.py` was traced line by line against
`package.py`. Two defects were fixed in `package.py` only (`self_test.py`
and its fixtures are unchanged):

1. In the argparse-error path (`no subcommand`, `bad flag`), the failed
   report filled both `source` and `package_dir` from the first positional
   argument; `package_dir` now takes the second positional when present.
2. `verify` trusted manifest keys as file names; a manifest listing `../x`
   or a name containing a separator could make the tool read outside the
   package folder. `load` now rejects such names as a clean check failure
   (exit 1).

## UNTESTED

- Live Hugging Face upload is **UNTESTED**: this tool only builds and
  verifies a local folder; nothing is published, and no upload was tried.
- Untested against a real `qwen-backlog-check` output file: the required
  column is `id` only, so other columns are carried through unchecked.
  If that inventory uses a different key column, update `REQUIRED` in
  `package.py` deliberately (and the fixtures).
- Large files, unusual encodings beyond UTF-8, and quoting styles beyond
  what Python's `csv` module with `strict=True` accepts are untested.
- Symlinked package files and manifests with duplicate JSON keys are
  untested; the unsafe-name guard covers `..` and separators only.
