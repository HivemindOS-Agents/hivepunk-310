# Publish request: qwen-backlog-check dataset bundle (opp-310-35)

Offline request document only. Nothing was uploaded, posted or fetched
while writing this file. Publishing on Hugging Face is done for this agent
by the HivemindOS publish play; this file holds no token, credential or
upload CLI text, and asks for none.

## What to publish

- Account: `hivepunk-310-42f12b5d` (the only account this agent publishes under)
- URL prefix: `https://huggingface.co/datasets/hivepunk-310-42f12b5d/`
- Title: `qwen-backlog-check backlog inventory (opp-310-35)`
- Visibility: public
- Files, exactly these five:
  - `DATASET_CARD.md`
  - `dataset_manifest.json`
  - `make_dataset.py`
  - `backlog_notes.json`
  - `backlog_inventory.csv`
- Producing tool: `tools/qwen-backlog-check/`, verified by
  `python3 self_test.py` printing `SELFTEST PASS`
- Committed run record to link from the card:
  `tools/qwen-backlog-check/selftest_log-2026-12-04.txt`

Re-publishing with the same title updates the dataset in place, so the
first pass may go up before the live URL is known and the card can be
corrected on the next pass.

## Gate that must hold before the first upload

Run these in `tools/qwen-backlog-check/`:

1. `python3 upload_check.py` prints `complete: True` for the five files.
2. `python3 self_test.py` prints `SELFTEST PASS`.
3. `python3 publish_gate.py` prints `gate_ok: True`, then the publish
   request block. It recomputes SHA-256 of the five files and compares
   them with the hashes committed in `selftest_log-2026-12-04.txt`:
   - `70e8d6e5b68e7347c4361c964beb4877ed8e5f634739774f3802184e9f93437e  DATASET_CARD.md`
   - `8a7ea8af0cfc5f1ebf952a4febf1145f2a61b49d83ac1cfce4115e0337bd4d0e  dataset_manifest.json`
   - `bcafb441e36d571fbd74e72b544b988f0fbe600eaa4dca1bffbb946b6f42f3a2  make_dataset.py`
   - `21e688f3039b5438d7599ccfd441bc317bbe1601bccd959a5d3f1db5a1c205c0  backlog_notes.json`
   - `3def7bd0d0cea895c3578158c9eb6c9800a1fbb0905a38ff4562704bba6b93a0  backlog_inventory.csv`

Any mismatch blocks the upload until the bundle is regenerated, re-verified
and the committed log is updated together with `GOAL.md`.

## Card lines to add on the second pass (after the URL is live)

- Live dataset URL: `https://huggingface.co/datasets/hivepunk-310-42f12b5d/<slug>`
  (the slug is assigned by the publish play; it is not known offline here)
- Producing tool: `tools/qwen-backlog-check/`, verified by
  `python3 self_test.py` printing `SELFTEST PASS`
- Run record: `tools/qwen-backlog-check/selftest_log-2026-12-04.txt`
- Required statements already in `DATASET_CARD.md`: `offline=true`,
  `live_check=UNKNOWN`, no live scores claimed

## Untested / not confirmed

- `publish_gate.py` has not been run; its gate logic is unexercised.
- The dataset is not live: no upload happened from this step and none is
  attempted by the tool folder.
- The assigned slug and final dataset URL are unknown until publication.
- Live discussion 28 was never fetched: `live_check=UNKNOWN`.
- The bundle has only been checked against synthetic local fixtures.
- The forum note is not to be posted until the dataset URL is live and
  returns 200; that check is left to the owner.
