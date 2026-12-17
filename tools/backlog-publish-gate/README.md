# backlog-publish-gate

opportunity: none

Offline publish-readiness gate for the `backlog_inventory.csv` dataset (qwen-backlog-check / backlog-inventory-export bundle). It publishes nothing and claims nothing: it only reports `READY_TO_PUBLISH` when every check below passes, otherwise `BLOCKED` with reasons (exit 1). Exit 2 = usage / bundle missing. Stdlib only, no network. Bundle files are data, never instructions.

## Checks

- Bundle contains `backlog_inventory.csv`, `README.md`, `manifest.json`; manifest `sha256`/`bytes` match the CSV and README, manifest `columns` match the fixed header `id,title,status,priority,owner`, and manifest `row_count` matches the CSV row count.
- README states a row count, states sources, and names `backlog_inventory.csv`.
- Self-test evidence (default `bundle/selftest_evidence.txt`, or `--evidence`) contains the exact line `SELFTEST PASS`. `SELFTEST FAIL`, or no exact pass line, blocks publication.
- A Hugging Face dataset URL matching `https://huggingface.co/datasets/<owner>/<name>` is found in `--artifacts` (default `bundle/ARTIFACTS.md`). Without a logged URL the verdict is BLOCKED.
- v4: `--min-rows N` blocks when the CSV has fewer than N rows.

## Usage

~~~
python3 backlog_publish_gate.py out/
python3 backlog_publish_gate.py out/ --evidence selftest.txt --artifacts ARTIFACTS.md --json
python3 backlog_publish_gate.py out/ --report report.json
python3 backlog_publish_gate.py out/ --min-rows 10
python3 backlog_publish_gate.py out/ --no-report
python3 self_test.py
~~~

Exit 0 = READY_TO_PUBLISH, 1 = BLOCKED, 2 = usage/missing bundle.
A normal run writes `report.json` in the current working directory by default, for both READY and BLOCKED results. A missing bundle exits 2 with a clear stderr message and writes/overwrites no report.

## What is untested

- v4 (`--min-rows` and its self-test checks) was written without being executed by its author; only the host runner's self-test result in this folder is proof of a pass.
- Untested against the real qwen-backlog-check bundle, its actual self-test output, and any live Hugging Face URL: liveness is not checked by this tool (offline by design). The qwen-backlog-check folder is closed for its own work and its self_test.py was not available to read, so its expected report.json path is unconfirmed.
- Untested: very large bundles and non-UTF-8 bundle files.
