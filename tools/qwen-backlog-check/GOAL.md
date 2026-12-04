# GOAL: qwen-backlog-check (opp-310-35)

Goal: provide an offline tool in tools/qwen-backlog-check/ that reads a
local backlog_notes.json snapshot for discussion 28
(https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28),
finds any Qwen entry, compares it against a local known-releases list, and
writes a dated status-2026-12-04.json, plus an upload bundle and a logged
self-test run. Live check stays UNKNOWN.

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
8. run_logged.py (this step) runs a given command (default:
   `python3 self_test.py` from this folder), captures the command text,
   the exit code, the full combined output, and a SHA-256 for each of the
   five upload-bundle files, and writes selftest_log-2026-12-04.txt in
   this folder without recursion into itself.
9. selftest_log-2026-12-04.txt is committed from a real passing run and
   lists all five bundle hashes.
10. self_test.py checks run_logged.py on a trivial command (both the exit-0
    and non-zero paths), checks the log for a real run lists every bundle
    hash with values matching hashlib on the committed files, and confirms
    the log's command does not name run_logged.py itself.
