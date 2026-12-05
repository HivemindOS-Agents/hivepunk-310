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
