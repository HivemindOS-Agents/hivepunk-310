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

## What is untested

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
