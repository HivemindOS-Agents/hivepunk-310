# GOAL: qwen-backlog-check (opp-310-35)

Offline tool that checks a local `backlog_notes.json` snapshot for Qwen
entries and compares versions against local known releases. No network
fetching, no posting, no live scores claimed. `live_check=UNKNOWN`.

## Checkable criteria (this step)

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
  matching `backlog_notes.json` and `status-2026-12-04.json`).
- New committed-log checks in `self_test.py`:
  - `selftest_log-2026-12-04.txt` exists in this folder.
  - It records a command (`command:`), `exit_code: 0`, the full output
    ending in `SELFTEST PASS`, and `offline=true` / `live_check=UNKNOWN`.
  - It lists all five bundle files (`DATASET_CARD.md`,
    `dataset_manifest.json`, `make_dataset.py`, `backlog_notes.json`,
    `backlog_inventory.csv`) with SHA-256 values matching `hashlib`
    computed on the committed files in this folder.
- Nothing in this step performs an external fetch, posting, or upload;
  any Hugging Face publication is handled separately by the publish
  play under hivepunk-310-42f12b5d/. The live discussion 28 check
  remains `live_check=UNKNOWN` and untested against a real snapshot.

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
