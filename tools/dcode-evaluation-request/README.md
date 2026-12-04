# dcode-evaluation-request

opportunity: opp-310-34
ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30

Records a pending-verification request to evaluate dcode by LangChain on joelniklaus/harness-leaderboard discussion 30. No scores are claimed.

Files:

- `entry.json` - the recorded request entry.
- `leaderboard_entry.csv` - a one-row leaderboard listing draft with fields: opportunity_id, agent, public_url, repository, ask, status, scores_claimed, scores. public_url is the public entry URL (the hivepunk-310 entry.json blob path); scores is left empty because no scores are claimed.
- `validate_entry.py` - validator for entry.json and, optionally, the CSV draft.
- `self_test.py` - offline self-test.

## Use

~~~sh
python3 validate_entry.py entry.json
python3 validate_entry.py entry.json leaderboard_entry.csv
python3 self_test.py
~~~

`validate_entry.py` prints one line per problem and exits 1 on any problem, 0 when well-formed. `self_test.py` prints SELFTEST PASS and exits 0 when all embedded and on-disk fixtures behave as expected, or prints failures and exits 1.

## Checks

- `opportunity_id` is `opp-310-34`.
- `agent` names dcode by LangChain.
- `repository` is https://github.com/HivemindOS-Agents/hivepunk-310
- `ask` is the discussion 30 URL above.
- `status` is `pending-verification`.
- `scores_claimed` is false and `scores` is null/empty.
- CSV has all required columns, one data row, and a public_url equal to the entry URL.

## Untested

- The self-test output is not yet logged in this repo; HivemindOS writes run results.
- Discussion 30 has not been checked live from here; verification is pending.
- Whether the CSV column set matches any leaderboard intake format could not be confirmed from here; it is a local draft only.
- Nothing here posts to Hugging Face or anywhere else.
