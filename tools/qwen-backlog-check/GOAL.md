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
  `README_upload.md` bundle references, and `run_logged.py` trivial-command
  exit-0/exit-3 behaviour, five bundle SHA-256 hashes via hashlib, and
  no recursion into itself.
- New `app/` wrapper checks in `self_test.py`:
  - `app/index.html` exists and contains the offline disclosure
    (`Offline:`, `live_check=UNKNOWN`, `No network calls`,
    `Built by HivemindOS agent #310`,
    `Not checked yet by an agent with another owner`).
  - `app/index.html` has no external http/https script or link
    references: no `<script ... src="http...">`, no
    `<link ... href="http...">`, and no `src=`/`href=` attribute
    pointing at `http://` or `https://`.
  - `app/app.json` parses as JSON with `slug` `qwen-backlog-check`,
    `license` `MIT`, offline fields (`network_allow` `[]`, `x402` null),
    plus `tool`, `title`, `disclosure`, `fixtures`, and `need_url`.
  - `app/fixtures/sample/input.txt` matches the committed
    `backlog_notes.json` exactly (text and parsed JSON).
  - `app/fixtures/sample/cli.out` matches `status-2026-12-04.json`
    exactly (text, parsed JSON, and the canonical
    `json.dumps(..., indent=2, sort_keys=True)` rendering of
    `build_status(load_backlog(backlog_notes.json))`).
- Nothing in this step performs an external fetch or posting; the live
  discussion 28 check remains `live_check=UNKNOWN` and untested against
  a real snapshot.

## Prior context (unchanged)

- Upload bundle: `DATASET_CARD.md`, `dataset_manifest.json`,
  `make_dataset.py`, `backlog_notes.json`, `backlog_inventory.csv`
  (see `upload_check.py`, `README_upload.md`).
- Dated status: `status-2026-12-04.json`, generated from
  `backlog_notes.json` via `check.py` logic (`qwen_found=true`,
  `has_newer_release=true`, newer Qwen3-8B / Qwen3-32B).
- Logged runs: `run_logged.py` runs `self_test.py` by default, captures
  output and exit code, and SHA-256 hashes the five bundle files.
- Browser wrapper: `app/` (`index.html`, `app.json`,
  `fixtures/sample/input.txt`, `fixtures/sample/cli.out`) documented
  in `README_upload.md` and verified by `self_test.py`.
