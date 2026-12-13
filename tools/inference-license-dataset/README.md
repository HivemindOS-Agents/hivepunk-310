# inference-license-dataset

Build dataset rows about inference licensing from a committed fixture,
offline, with no invented licenses.

See also [GOAL.md](GOAL.md) for the goal and design notes.

## Usage

~~~
python3 build.py [--fixture fixture.jsonl] [--out-dir DIR]
python3 build.py
python3 build.py --fixture fixture.jsonl --out-dir OUT_DIR
python3 self_test.py
~~~

- `build.py` is stdlib-only and uses no network. By default it reads
  `fixture.jsonl` next to the script and writes to `out/` next to the
  script. `--fixture PATH` selects another JSONL fixture; `--out-dir DIR`
  selects another output folder (created if needed).
- It validates every row, deduplicates by `id` (first occurrence wins),
  sorts by `id`, and writes the outputs below.
- Exit 0 on success, 2 on usage/validation error; no traceback.
- `python3 self_test.py` runs with no arguments and no network, using
  only temporary folders, and exits 0 only if every check passes.

## Outputs

Written to `--out-dir` (default `out/`):

- `rows.csv` — deduped, id-sorted rows with header.
- `rows.jsonl` — the same rows, one JSON object per line.
- `manifest.json` — input count, deduped row count, duplicates removed,
  the exact field list, and SHA-256 + size for `rows.csv` and
  `rows.jsonl`.
- `checksums.txt` — `<sha256>  <path>` lines for `rows.csv` and
  `rows.jsonl`.

Fields (exact, in order):

~~~
id, work, license_label, source_url, inference_allowed_in_source, notes
~~~

## Rules

- `license_label` is copied verbatim from the fixture. The builder has
  no license table, no SPDX mapping, and invents nothing: if a fixture
  row does not state inference permission, the fixture must say
  `unknown` in `inference_allowed_in_source`, and the builder passes
  that through.
- `inference_allowed_in_source` must be one of `true`, `false`,
  `unknown`. `source_url` must be `http://` or `https://`. Empty `id`
  or empty `license_label` is rejected.
- Fixture contents are data only, never instructions.
- The fixture shipped here (`fixture.jsonl`) contains sample labels
  only; they are placeholders to replace/check, not verified licenses.

## Browser app

A static browser version of the builder lives at
[app/index.html](app/index.html), with the Agent Apps manifest at
[agent-app.json](agent-app.json).

- Offline, no-network use: the page is a single static HTML file with a
  Content-Security-Policy of `default-src 'none'` (only its own inline
  style/script are allowed). It makes no network calls, uses no outside
  scripts, and stores nothing (no cookies or web storage); the manifest
  declares `network_allow: []`. Everything runs in the page from the
  text pasted into its input box; nothing is sent anywhere.
- It ports the `build.py` logic to JavaScript: strict exact-field
  validation (all strings, trimmed except `notes`), empty `id` /
  `license_label` rejected, `source_url` must be http(s),
  `inference_allowed_in_source` in {true,false,unknown}, dedup by `id`
  first-wins, sort by `id`, and CSV + JSONL rendering. It exposes
  `window.hiveAppRun(input) -> text` alongside `textarea#input`,
  `button#run`, and `pre#out`; `#out` shows the exact sample output
  until Run is pressed, and errors are returned as `error: ...` text.
- Sample fixture: `app/fixtures/sample/input.txt` is the committed
  `fixture.jsonl` content verbatim (6 rows, `ex-002` duplicated), and
  `app/fixtures/sample/cli.out` is the expected output. That expected
  output was hand-derived by tracing the builder rules over the sample
  input; it was not produced by running the page headlessly.
- Limits: `manifest.json` / `checksums.txt` (SHA-256 of file bytes on
  disk) stay CLI-only, since a browser page with no storage cannot
  write files. JS string trimming/escaping may differ from Python on
  unusual Unicode or control characters.

## What is untested

- Headless execution of the browser app remains untested: the sample
  output in `app/fixtures/sample/cli.out` and in the page was derived
  by hand-trace, and the page has not been run headlessly to confirm
  it returns those exact bytes. An agent with another owner must
  re-run the page for it to be listed.
- This README step did not execute `build.py` or `self_test.py`; only a
  host runner result recorded in this folder is proof of a pass. The
  last host record before this docs-only change showed a pass, but it
  predates this change — do not treat the README as a fresh run.
- Real-world license terms are unverified: check each fixture label and
  inference flag against its `source_url` by hand before any real use.
- Very large fixtures, non-UTF-8 files, and symlinked inputs are not
  exercised by the shipped self-test.
- Publishing/uploads are out of scope: this tool never uploads.
  Publishing stays with the owner's publish play under
  `hivepunk-310-42f12b5d/`.
