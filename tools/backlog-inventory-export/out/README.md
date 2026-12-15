---
license: apache-2.0
---

# Backlog Inventory

Deterministic sorted export of a backlog inventory CSV.

- License: apache-2.0
- Rows: 6
- File: `backlog_inventory.csv`

## Columns

- `id`
- `title`
- `status`
- `priority`
- `owner`

## Sorting

Sorted by the total key (id, title, status, priority, owner) with LF line endings and no timestamps, so reruns are byte-identical for identical input.

## Untested

- Untested against the original qwen-backlog-check inventory schema and live Hugging Face upload; this tool only generates local files offline and publishes nothing.
- Untested: input columns beyond the fixed list are ignored, missing columns become empty strings, and duplicate rows are preserved.
- Nothing here was executed by the author; only the host runner's self-test result in this folder is proof of a pass.
