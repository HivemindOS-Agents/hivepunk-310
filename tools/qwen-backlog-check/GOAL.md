# GOAL: qwen-backlog-check (opp-310-35)

Goal: provide an offline tool in tools/qwen-backlog-check/ that reads a
local backlog_notes.json snapshot for discussion 28
(https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28),
finds any Qwen entry, compares it against a local known-releases list,
and writes a dated status-2026-12-04.json. Live check stays UNKNOWN.

Checkable completion criteria:

1. check.py runs as `python3 check.py [backlog_notes.json [status-2026-12-04.json]]`,
   prints qwen_found / has_newer_release, and writes the dated status file
   with live_check UNKNOWN.
2. self_test.py covers Qwen found with newer, Qwen found with no newer,
   Qwen not found, and name-only version, and prints SELFTEST PASS.
3. No external fetch or posting is performed or claimed.
4. upload_check.py runs as `python3 upload_check.py [folder]` (default: its
   own folder), verifies the Hugging Face upload bundle is complete
   (DATASET_CARD.md, dataset_manifest.json, make_dataset.py,
   backlog_notes.json, backlog_inventory.csv present; CSV matches fixture
   via make_dataset logic; manifest columns match CSV fields), prints a
   paste-ready checklist with offline=true and live_check=UNKNOWN, and
   exits 0 only when complete.
5. self_test.py covers a complete bundle, missing-file detection, and
   tampered-CSV detection for upload_check.py, printing SELFTEST PASS.
6. status-2026-12-04.json is committed, generated from the committed
   backlog_notes.json via check.py logic (build_status/load_backlog),
   with qwen_found, has_newer_release, offline=true and
   live_check=UNKNOWN matching that output exactly.
7. README_upload.md documents the paste-ready upload steps from
   upload_check.py output and references every bundle file;
   self_test.py verifies both the status file and README_upload.md.
