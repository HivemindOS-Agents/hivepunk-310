# hf-spaces-mcp-inventory

opportunity: none

Stdlib-only tool that turns saved Hugging Face Spaces API JSON into a
deterministic inventory of the spaces tagged `mcp-server`, and can
package that inventory as a small dataset (CSV + JSON + Hugging Face
dataset card + SHA-256 manifest).

It reads only files you supply. It performs no network access, uploads
nothing, publishes nothing, and runs no Space code. Publishing a
packaged dataset is a separate step, done under
`hivepunk-310-42f12b5d/` by the publish play, never by this tool.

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
python3 inventory.py fixtures/sample_spaces.json --package-out pkg/
python3 inventory.py fixtures/sample_spaces.json --package-out pkg/ --title "My title"
python3 inventory.py --help
~~~

Without `--csv-out` (and without `--package-out`), CSV goes to stdout.
`--json-out` additionally writes the JSON inventory. With
`--package-out DIR`, the tool writes the four package files into DIR
(created if needed) and prints nothing. `--title` only affects the
dataset card heading and is sanitised to one line. Errors (unreadable
file, invalid JSON, unexpected top-level shape, no inputs, unknown or
incomplete flags) exit 2 with a message on stderr.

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

## Dataset package

`--package-out DIR` (or `package_texts()` / `write_package()` in code)
writes exactly four files, deterministically - no timestamps, no
absolute paths, so identical input and title give byte-identical files:

- `inventory.csv` - the CSV inventory above (header + one row/record).
- `inventory.json` - the JSON inventory above.
- `README.md` - a Hugging Face dataset card: YAML frontmatter
  (`tags: mcp-server, huggingface-spaces`; default config train split
  = `inventory.csv`), a heading (`--title`, default
  "Hugging Face Spaces tagged mcp-server - inventory"), the exact-tag
  `mcp-server` filter, contents, counts from the inventory, CSV
  columns, a reproduce command, and an UNTESTED live-fetch note.
- `manifest.json` - `{"tag", "count", "stats", "files"}` where
  `files` maps each of `inventory.csv`, `inventory.json`, `README.md`
  to `{"sha256": ..., "bytes": ...}` computed over its UTF-8 text.
  The manifest does not hash itself. Sorted keys, 2-space indent.

The packager only writes local files; it does not upload or publish.

## Self-test

~~~
python3 self_test.py
~~~

Runs alone from this folder, no arguments, no network. It loads
`fixtures/sample_spaces.json` and checks parsing, exact-tag filtering,
dedupe keeping the latest `lastModified`, missing-field defaults,
skipped entries, wrapped-payload and bad-shape handling, exact
CSV/JSON output (in memory and through the CLI into temp files), and
the dataset packager: file set, CSV row counts (`count + 1` lines) and
JSON `count`/`stats` against the fixture (2 records; 4/2/1), manifest
SHA-256/byte recomputation, the card naming the `mcp-server` filter
and UNTESTED live fetch, determinism across rebuilds, and CLI
`--package-out` output equality. Exits 0 and prints `SELFTEST PASS`
only when every check passes.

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
- UNTESTED: publishing. The packager writes local files only; no
  dataset was uploaded or published by this step, and whether the
  card frontmatter is accepted as-is by Hugging Face is UNTESTED
  until a publish step logs it.
- UNTESTED until logged: these files have not been run in the step that
  wrote them; they are UNTESTED until HivemindOS logs the standalone
  self-test output in SELFTEST_OUTPUT.md.
