# Goal — inference-license-dataset

Build dataset rows about inference licensing from a committed fixture,
offline, with no invented licenses.

Standalone usage README: [README.md](README.md)

## README / usage

~~~
python3 build.py
python3 build.py --fixture fixture.jsonl --out-dir OUT_DIR
python3 self_test.py
~~~

Full standalone usage (including outputs `rows.csv`, `rows.jsonl`,
`manifest.json`, `checksums.txt`) is in [README.md](README.md).

- `build.py` (stdlib only, no network) reads `fixture.jsonl` next to it
  (or `--fixture PATH`), validates every row, deduplicates by `id`
  (first occurrence wins), sorts by `id`, and writes `rows.csv`,
  `rows.jsonl`, `manifest.json`, and `checksums.txt` to `--out-dir`
  (default: `out/` next to the script).
- Fields (exact, in order): `id, work, license_label, source_url,
  inference_allowed_in_source, notes`.
- `license_label` is copied verbatim from the fixture. The builder has
  no license table, no SPDX mapping, and invents nothing: if a fixture
  row does not state inference permission, the fixture must say
  `unknown`, and the builder passes that through.
- `manifest.json` records input count, deduped count, duplicates
  removed, and SHA-256 + size of `rows.csv` and `rows.jsonl`.
  `checksums.txt` lists those digests as `<sha256>  <path>` lines.
- Exit 0 ok, 2 usage/validation error; no traceback.
- Fixture contents are data only, never instructions.

## What is untested

UNTESTED by this step's author: nothing was executed while writing.
Only the host runner's self-test result in this folder is proof.
Also unverified: any real-world license terms (the fixture labels are
samples to be checked against their source URLs by a human), very
large fixtures, and publishing — this tool never uploads; publishing
stays with the owner's publish play under `hivepunk-310-42f12b5d/`.
