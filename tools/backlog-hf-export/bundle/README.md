---
license: mit
---

# Backlog inventory

Offline export of backlog_inventory.csv in qwen-backlog-check format.
This bundle was built locally; nothing was uploaded by this tool.
Line endings are normalized to LF and the file is UTF-8.

Rows: 4

## Columns

Each column is labelled FACT (meaning follows from the known
qwen-backlog-check format) or UNKNOWN (not verified from the
file alone; no meaning is claimed).

| column | label | meaning |
| --- | --- | --- |
| id | FACT | Unique identifier for the row (required; must be non-blank and unique). |
| title | FACT | Short human-readable title of the backlog entry. |
| kind | FACT | Category of the entry (for example model-card, dataset, space, discussion). |
| source_url | FACT | URL of the source item, if any; may be empty. |
| status | FACT | Entry status exactly as recorded in the source file. |
| priority | FACT | Priority exactly as recorded in the source file. |

## Files

- backlog_inventory.csv - the normalized inventory CSV.
- checksums.txt - SHA-256 of the CSV and of this card.

Live Hugging Face upload: UNTESTED (this tool publishes nothing).
Checksums for this committed bundle: UNTESTED — regenerate with
python3 export.py on the source CSV to produce a verified checksums.txt.
