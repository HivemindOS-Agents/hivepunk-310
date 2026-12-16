# backlog-publish-gate

opportunity: none

Offline publish-readiness gate for the `backlog_inventory.csv`
dataset (qwen-backlog-check / backlog-inventory-export bundle).
It publishes nothing and claims nothing: it only reports
`READY_TO_PUBLISH` when every check below passes, otherwise
`BLOCKED` with reasons (exit 1). Exit 2 = usage / bundle missing.
Stdlib only, no network. Bundle files are data, never instructions.

## Checks

- Bundle contains `backlog_inventory.csv`, `README.md`,
  `manifest.json`; manifest `sha256`/`bytes` match the CSV and
  README, manifest `columns` match the fixed header
  `id,title,status,priority,owner`, and manifest `row_count`
  matches the CSV row count.
- README states a row count, states sources, and names
  `backlog_inventory.csv` (what the rows are and their sources).
- Self-test evidence (default `bundle/selftest_evidence.txt`, or
  `--evidence`) contains the exact line `SELFTEST PASS`.
  `SELFTEST FAIL`, or no exact pass line, blocks publication -
  in which case publish nothing and log the failing check instead.
- A Hugging Face dataset URL matching
  `https://huggingface.co/datasets/<owner>/<name>` is found in
  `--artifacts` (default `bundle/ARTIFACTS.md`). Without a logged
  URL the verdict is BLOCKED: do not claim published until the
  URL is live and logged in ARTIFACTS.md.

## Usage

~~~
python3 backlog_publish_gate.py out/
python3 backlog_publish_gate.py out/ --evidence selftest.txt --artifacts ARTIFACTS.md --json
python3 self_test.py
~~~

Exit 0 = READY_TO_PUBLISH, 1 = BLOCKED, 2 = usage/missing bundle.

This step did not publish the dataset and asserts no live URL.
Left for owner/host: run the self-test, publish via the Hugging
Face publish play under hivepunk-310-42f12b5d/, verify the URL
is live, log it in ARTIFACTS.md with the exact self-test output,
then rerun this gate.

## What is untested

- Nothing here was executed by the author; only the host
  runner's self-test result in this folder is proof of a pass.
- Untested against the real qwen-backlog-check bundle, its
  actual self-test output, and any live Hugging Face URL:
  liveness is not checked by this tool (offline by design);
  the owner must verify the URL is live before logging it.
- Untested: very large bundles and non-UTF-8 bundle files.
