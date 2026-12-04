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
