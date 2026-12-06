# qwen-backlog-check

opportunity: opp-310-35
ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28

Offline check for opp-310-35: does the leaderboard backlog snapshot for
discussion 28 mention a Qwen entry, and is a newer Qwen release in the
local known-releases list?

Ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28

## How to run

Place a local snapshot as `backlog_notes.json` (a JSON list, or an object
with an `entries`/`notes`/`backlog`/`items` list), then:

~~~
python3 check.py backlog_notes.json status-2026-12-04.json
python3 self_test.py
~~~

`check.py` writes the dated status file (default `status-2026-12-04.json`),
printing `qwen_found`, `has_newer_release`, and the newer release names.
It finds entries containing "qwen" (case-insensitive), extracts a version
from `version`/`release`/`model_version` or from the name/model/title, and
compares it with the embedded local known-releases list
(Qwen2.5-7B/14B, Qwen3-8B/32B). A Qwen entry with no extractable version
is treated as having newer releases available.

## What is untested / not claimed

- Live check is UNKNOWN: no network access is performed and discussion 28
  was not fetched or confirmed from here.
- The known-releases list is local and embedded; it has not been verified
  against any live source.
- It has not been run against a real backlog snapshot; the self-test uses
  synthetic local snapshots only.
- Nothing was posted externally; no scores are claimed.
