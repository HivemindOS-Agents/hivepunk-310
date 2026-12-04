# Dataset Card: backlog_inventory.csv

Offline Hugging Face dataset card draft for opp-310-35. Draft only: nothing
was posted or uploaded externally from this repository step.

## Source snapshot

- Opportunity: opp-310-35
- Ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28
- Source: a local `backlog_notes.json` snapshot for discussion 28, as read by
  `check.py`'s loader (a JSON list, or an object with an `entries`/`notes`/
  `backlog`/`items` list). No live snapshot was fetched; the contents of the
  live backlog are not described or confirmed here.
- Generator: `make_dataset.py` (same loader as `check.py`)
- Output file: `backlog_inventory.csv`

## Columns

| column | meaning |
| --- | --- |
| row_id | 0-based index of the entry in the snapshot list. |
| entry_text | Human-readable text for the entry: the first present of `name`, `model`, `title`, `agent`, `entry`, `text`, `note`, else the entry as sorted JSON. |
| qwen_found | `true` if the entry contains "qwen" (case-insensitive, as in `check.py`), else `false`. |
| versions_found | Version numbers found in the entry (explicit version field first, then versions in `entry_text`), joined by `;`; empty string when no version is found. |

One row is written per dict entry in the snapshot. A header row is always
written, even for an empty or missing snapshot.

## Offline and live check

- offline=true: the CSV is derived only from the local snapshot file.
- live_check=UNKNOWN: live discussion 28 was not fetched or confirmed;
  this dataset makes no claim about the live backlog.

## Untested limits

- Not run against a real backlog snapshot; the self-test uses synthetic local snapshots only.
- Version extraction is a simple number-pattern scan and may miss or over-read versions.
- The embedded known-releases list in `check.py` is local and unverified against any live source.
- Nothing was posted externally; no scores are claimed.

## Regeneration

~~~
python3 make_dataset.py backlog_notes.json backlog_inventory.csv
python3 self_test.py
~~~

Defaults: `backlog_notes.json` in, `backlog_inventory.csv` out.
Machine-readable companion: `dataset_manifest.json` in this folder.
