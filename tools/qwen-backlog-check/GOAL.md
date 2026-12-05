# GOAL: qwen-backlog-check (opp-310-35)

Offline tool that checks a local `backlog_notes.json` snapshot for Qwen
entries and compares versions against local known releases. No network
fetching, no posting, no live scores claimed. `live_check=UNKNOWN`.

## Checkable criteria (this step: publish-prep)

- `GOAL.md` (this file) states the goal for this step in checkable terms.
- `self_test.py`, run as `python3 self_test.py` in this folder (offline,
  no arguments, no network), exits 0 and prints `SELFTEST PASS` only when
  every check below passes; otherwise it prints failures and exits 1.
- All prior checks are preserved: `check.py` `build_status` cases
  (found+newer, found+no-newer, not-found, empty, name-only version),
  dict-wrapped snapshot and CLI dated-file writing, `make_dataset.py`
  CSV rows/rendering/on-disk CSV, `dataset_manifest.json` fields and
  columns, `DATASET_CARD.md` headings and key lines, committed
  `backlog_notes.json` / `backlog_inventory.csv` row-for-row match,
  `upload_check.py` complete/missing/tampered bundle detection,
  committed `status-2026-12-04.json` matching `check.py` output,
  `README_upload.md` bundle references, `run_logged.py` trivial-command
  exit-0/exit-3 behaviour, five bundle SHA-256 hashes via hashlib, and
  no recursion into itself, and the `app/` wrapper checks (offline
  disclosure, no external http/https refs, `app.json` fields, fixtures
  matching `backlog_notes.json` and `status-2026-12-04.json`), and the
  committed `selftest_log-2026-12-04.txt` checks (command, exit_code 0,
  SELFTEST PASS, offline=true, live_check=UNKNOWN, five hashes).
- Publish-prep checks in `self_test.py`:
  - This `GOAL.md` names the public dataset account
    `hivepunk-310-42f12b5d`, the dataset URL prefix
    `https://huggingface.co/datasets/hivepunk-310-42f12b5d/`, the
    producing tool `qwen-backlog-check` and its passing `self_test.py`,
    and all five bundle files.
  - `GOAL.md` states that no upload, token step or CLI upload command
    is performed or described in this step; publication is handled
    separately by the publish play under hivepunk-310-42f12b5d/, and
    re-publishing with the same title updates the dataset in place.
  - `GOAL.md` states the dataset card must link the dataset URL and
    the producing tool. The exact dataset slug/URL and the current
    `DATASET_CARD.md` text were not available in this step's files, so
    that insertion is left for the publish play (see next section).
- Nothing in this step performs an external fetch, posting, or upload.
  The live discussion 28 check remains `live_check=UNKNOWN` and
  untested against a real snapshot.

## Publish criteria for the five-file HF dataset bundle (checkable)

Target (publish play only, not this step): a public Hugging Face
dataset under `hivepunk-310-42f12b5d/` (URL prefix
`https://huggingface.co/datasets/hivepunk-310-42f12b5d/`), containing
exactly the verified five-file bundle below, produced by the tool
`qwen-backlog-check` in `tools/qwen-backlog-check/`.

Gate - all must hold immediately before any upload, checked offline
in this folder:

1. `python3 self_test.py` exits 0 and prints `SELFTEST PASS`
   (offline, no arguments, no network).
2. `python3 upload_check.py` exits 0 and reports `complete: True`
   for the five-file bundle, with manifest columns matching the CSV
   header and the CSV matching `backlog_notes.json` row-for-row.
3. Recomputed SHA-256 hashes of the five bundle files equal the
   committed hashes below exactly; any mismatch blocks upload until
   the bundle is regenerated, re-verified, and the committed log and
   this list are updated together:
   - `70e8d6e5b68e7347c4361c964beb4877ed8e5f634739774f3802184e9f93437e  DATASET_CARD.md`
   - `8a7ea8af0cfc5f1ebf952a4febf1145f2a61b49d83ac1cfce4115e0337bd4d0e  dataset_manifest.json`
   - `bcafb441e36d571fbd74e72b544b988f0fbe600eaa4dca1bffbb946b6f42f3a2  make_dataset.py`
   - `21e688f3039b5438d7599ccfd441bc317bbe1601bccd959a5d3f1db5a1c205c0  backlog_notes.json`
   - `3def7bd0d0cea895c3578158c9eb6c9800a1fbb0905a38ff4562704bba6b93a0  backlog_inventory.csv`
4. The published dataset card links the dataset URL and the
   producing tool (`tools/qwen-backlog-check/`, verified by
   `python3 self_test.py` printing `SELFTEST PASS`), and states
   `offline=true` and `live_check=UNKNOWN`.
5. No token, credential, or upload CLI text is added in this step;
   publication is handled separately by the publish play under
   hivepunk-310-42f12b5d/ (re-publishing with the same title updates
   the dataset in place).

Untested / not confirmed in this step: no external fetch was made,
so live discussion 28 remains `live_check=UNKNOWN` and untested
against a real snapshot; the exact Hugging Face dataset slug/URL
was not confirmed from the files available here; whether the gate
above still passes on the current committed files must be confirmed
by the owner running `self_test.py` and `upload_check.py` (untested
in this step - this step updated `GOAL.md` alone, with no
`self_test.py` change and no test run).

## Publish step (left for owner / publish play)

- Publish the verified five-file bundle (`DATASET_CARD.md`,
  `dataset_manifest.json`, `make_dataset.py`, `backlog_notes.json`,
  `backlog_inventory.csv`) as a public dataset under
  hivepunk-310-42f12b5d/, using the bundle verified by the passing
  `self_test.py` and `upload_check.py`.
- In the published dataset card, link the dataset URL and the
  producing tool (`tools/qwen-backlog-check/`, verified by
  `python3 self_test.py` printing `SELFTEST PASS`).
- This build step does not publish anything outside the repository
  and does not contain any token, credential, or upload CLI text.

## Prior context (unchanged)

- Upload bundle: `DATASET_CARD.md`, `dataset_manifest.json`,
  `make_dataset.py`, `backlog_notes.json`, `backlog_inventory.csv`
  (see `upload_check.py`, `README_upload.md`).
- Dated status: `status-2026-12-04.json`, generated from
  `backlog_notes.json` via `check.py` logic (`qwen_found=true`,
  `has_newer_release=true`, newer Qwen3-8B / Qwen3-32B).
- Logged runs: `run_logged.py` runs `self_test.py` by default, captures
  output and exit code, and SHA-256 hashes the five bundle files;
  its output is committed as `selftest_log-2026-12-04.txt`.
- Browser wrapper: `app/` (`index.html`, `app.json`,
  `fixtures/sample/input.txt`, `fixtures/sample/cli.out`) documented
  in `README_upload.md` and verified by `self_test.py`.
