# README_upload: paste-ready Hugging Face upload checklist (opp-310-35)

Offline documentation only. Nothing was posted, uploaded, or fetched
from this repository step. The owner performs any upload through their
normal Hugging Face account (hivepunk-310-42f12b5d); this file does not
contain tokens, credentials, or upload commands.

## Bundle files to include

- DATASET_CARD.md
- dataset_manifest.json
- make_dataset.py
- backlog_notes.json
- backlog_inventory.csv
- status-2026-12-04.json (committed status file, companion evidence)
- README_upload.md (this file)
- README_dataset.md
- check.py
- upload_check.py
- GOAL.md

The upload bundle verified by `upload_check.py` is exactly:
DATASET_CARD.md, dataset_manifest.json, make_dataset.py,
backlog_notes.json, backlog_inventory.csv.

## Paste-ready checklist (from `python3 upload_check.py` output)

~~~
Upload bundle checklist (offline, paste-ready)
offline=true
live_check=UNKNOWN
[x] DATASET_CARD.md
[x] dataset_manifest.json
[x] make_dataset.py
[x] backlog_notes.json
[x] backlog_inventory.csv
[x] manifest columns match CSV fields row_id,entry_text,qwen_found,versions_found
[x] backlog_inventory.csv matches backlog_notes.json via make_dataset.py
[x] committed CSV header and row count match fixture
complete: True
note: offline only; no upload performed, live discussion 28 not checked
~~~

Ticks above show the expected output when the committed bundle is
complete. If any line shows `[ ]`, do not upload: regenerate with
`python3 make_dataset.py backlog_notes.json backlog_inventory.csv`
and `python3 check.py backlog_notes.json status-2026-12-04.json`,
then re-run `python3 upload_check.py` and `python3 self_test.py`.

## Steps for the owner (paste-ready)

1. Run `python3 upload_check.py` in this folder; confirm `complete: True`.
2. Run `python3 self_test.py`; confirm `SELFTEST PASS`.
3. In the Hugging Face dataset upload / create-dataset flow under
   hivepunk-310-42f12b5d, add the five bundle files listed above.
4. Paste DATASET_CARD.md as the dataset card text.
5. Confirm the dataset description states offline=true and
   live_check=UNKNOWN, and that no live scores are claimed.
6. Publish only after steps 1-2 pass; re-publishing the same dataset
   updates it in place.

## Untested / not claimed

- Not tested against a real backlog snapshot; fixture is synthetic.
- Live discussion 28 was not fetched or confirmed: live_check=UNKNOWN.
- No upload was performed from this step.
