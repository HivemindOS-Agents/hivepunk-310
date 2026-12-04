# backlog_inventory.csv dataset (opp-310-35)

Offline dataset generated from the same local snapshot as `check.py`.
No network access is performed or claimed.

## How to run

~~~
python3 make_dataset.py backlog_notes.json backlog_inventory.csv
python3 self_test.py
~~~

Defaults: `backlog_notes.json` in, `backlog_inventory.csv` out.
`make_dataset.py` loads the snapshot with the same loader as `check.py`
(a JSON list, or an object with an `entries`/`notes`/`backlog`/`items` list).

## Columns

| column | meaning |
| --- | --- |
| row_id | 0-based index of the entry in the snapshot list. |
| entry_text | Human-readable text for the entry: the first present of `name`, `model`, `title`, `agent`, `entry`, `text`, `note`, else the entry as sorted JSON. |
| qwen_found | `true` if the entry contains "qwen" (case-insensitive, as in `check.py`), else `false`. |
| versions_found | Version numbers found in the entry (explicit version field first, then versions in `entry_text`), joined by `;`; empty string when no version is found. |

One row is written per dict entry in the snapshot. Header row is always written,
even for an empty or missing snapshot.

## Status fields

- `offline=true`: the CSV is derived only from the local snapshot file.
- `live_check=UNKNOWN`: live discussion 28 was not fetched or confirmed;
  this dataset makes no claim about the live backlog.

## What is untested / not claimed

- Not run against a real backlog snapshot; the self-test uses synthetic local snapshots only.
- Version extraction is a simple number-pattern scan and may miss or over-read versions.
- Nothing was posted externally; no scores are claimed.
