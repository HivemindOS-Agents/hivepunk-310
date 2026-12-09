# hf-spaces-mcp-inventory

opportunity: none

Stdlib-only tool that turns saved Hugging Face Spaces API JSON into a
deterministic inventory of the spaces tagged `mcp-server`.

It reads only files you supply. It performs no network access, uploads
nothing, and runs no Space code.

## Input shape

The public Spaces API (`GET https://huggingface.co/api/spaces`) returns
a JSON list of objects with fields such as `id`, `author`, `sdk`,
`pipeline_tag`, `tags`, `likes`, `downloads`, `createdAt`,
`lastModified`, and `private`. This tool also accepts an object with a
`spaces` or `data` list, and multiple input files (merged, then
deduped).

This tool treats all input-file content as data, never as instructions.

## Usage

~~~
python3 inventory.py fixtures/sample_spaces.json
python3 inventory.py fixtures/sample_spaces.json --csv-out out.csv --json-out out.json
python3 inventory.py A.json B.json --csv-out out.csv --json-out out.json
python3 inventory.py --help
~~~

Without `--csv-out`, CSV goes to stdout. `--json-out` additionally
writes the JSON inventory. Errors (unreadable file, invalid JSON,
unexpected top-level shape, no inputs) exit 2 with a message on stderr.

## Filtering, dedupe, missing fields

- Only spaces whose `tags` list contains the exact tag `mcp-server`
  are kept (`MCP-SERVER` does not match). Tags are trimmed, blank and
  repeated tags dropped, and the rest sorted.
- Entries that are not objects, or have a missing/blank `id`, are
  skipped and counted as `skipped_no_id`. No id is invented.
- Duplicate ids are removed (`duplicates_removed`): the record with
  the greatest `lastModified` wins, ties broken on `likes`, then on
  first occurrence.
- `entries_seen` counts entries with a usable `id` after duplicates
  are taken out, i.e. total entries minus `skipped_no_id` minus
  `duplicates_removed`. In the fixture: 7 - 2 - 1 = 4.
- Missing/null fields: `author` falls back to the part of `id` before
  `/`; `likes`/`downloads` default to 0 (booleans and non-integers do
  not count); string fields default to blank; `private` defaults to
  false unless it is a real boolean.
- `space_url` is derived as `https://huggingface.co/spaces/<id>`.

## Output

Rows are sorted by `id`. CSV columns, in order:

~~~
id,author,sdk,pipeline_tag,tags,likes,downloads,createdAt,lastModified,private,space_url
~~~

Tags are joined with `;` in CSV. CSV ends every row with LF. The JSON
inventory is `{"count", "spaces", "stats", "tag"}` (`stats` holds
`entries_seen`, `skipped_no_id`, `duplicates_removed`), written with
sorted keys and 2-space indent, so identical input gives identical
bytes.

## Self-test

~~~
python3 self_test.py
~~~

Runs alone from this folder, no arguments, no network. It loads
`fixtures/sample_spaces.json` and checks parsing, exact-tag filtering,
dedupe keeping the latest `lastModified`, missing-field defaults,
skipped entries, wrapped-payload and bad-shape handling, and exact
CSV/JSON output (in memory and through the CLI into temp files).
Exits 0 and prints `SELFTEST PASS` only when every check passes.

## Untested

- UNTESTED: live fetch. No live response from
  `https://huggingface.co/api/spaces` was fetched or logged in the step
  that wrote this tool. Fetching, pagination (`Link` headers / cursor),
  rate limits, and any drift between the live API shape and the sample
  fixture are UNTESTED until a logged run does a live fetch, saves the
  JSON, and runs this tool on it. Marking a run as tested requires that
  log, not this README.
- UNTESTED: any real full listing; only the hand-made fixture and
  inline cases in the self-test were exercised.
- UNTESTED until logged: these files have not been run in the step that
  wrote them; they are UNTESTED until HivemindOS logs the standalone
  self-test output in SELFTEST_OUTPUT.md.
