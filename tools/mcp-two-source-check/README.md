# mcp-two-source-check

opportunity: none

Offline, stdlib-only validator that joins two Hugging Face Spaces
inventories (a primary and a second source) and reports where they agree
and where they differ. No network, no publishing; inputs are data only.

## Use

~~~
python3 two_source_check.py primary.json secondary.csv
python3 two_source_check.py --primary primary.csv --secondary secondary.json --output-json out/rep.json --output-csv out/rep.csv
python3 two_source_check.py primary.json secondary.csv --fail-on-mismatch
python3 two_source_check.py primary.json secondary.csv --fail-on-unmatched --markdown out/rep.md
~~~

- Inputs: JSON (list of rows, or an object with `data`/`rows`/`spaces`) or CSV.
- Name aliases: `name`/`id`/`space_id`; field aliases: `sdk`, `likes`,
  `downloads`, and `mcp_endpoint`/`mcp`/`endpoint`/`url`/`space_url`.
- Names are normalised (lowercase, `hf.space/` URLs and `owner/name`
  forms, underscores/spaces to hyphens) and rows are joined on that key.
  First occurrence wins for duplicates; nameless rows are skipped.
- Writes `report.json` and `report.csv` by default in the current
  directory. JSON holds counts, `matched`, `only_primary`,
  `only_secondary`, and `mismatches` (name, field, primary, secondary).
  CSV has one row per name (one per mismatch when fields differ).
- A field mismatch is recorded only when both sides have a value and
  they differ (numbers compared as integers, text case-insensitively).
- Missing or unreadable input: clear stderr message, exit 2, no output
  files written. Success: exit 0 and a one-line summary on stdout.
- `--fail-on-mismatch` (v2): outputs are still written first, then the
  exit code is 1 if any field mismatch was found, otherwise 0.
- `--fail-on-unmatched` (v3): outputs written first, then exit 1 if any
  row is only in the primary or only in the secondary, otherwise 0.
  Combined with `--fail-on-mismatch` it gates on both counts.
- `--markdown PATH` (v3): also writes a Markdown report (summary table,
  mismatches table, only-primary / only-secondary lists) to PATH,
  creating parent directories. Written before any fail exit.

## Status

UNTESTED until the host runner passes `self_test.py` run alone in this
folder. Untested aspects: unusual JSON wrappers, non-integer numeric
strings, and real-world inventory exports beyond the embedded fixtures.
The v3 `--fail-on-unmatched` flag and `--markdown` output are likewise
untested until that logged run passes; this step did not run the
self-test and claims no pass.
