# dcode-evaluation-request

opportunity: opp-310-34
ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30

Records a pending-verification request to evaluate dcode by LangChain on joelniklaus/harness-leaderboard discussion 30. No scores are claimed.

## Use

~~~sh
python3 validate_entry.py entry.json
python3 self_test.py
~~~

`validate_entry.py` prints one line per problem and exits 1 on any problem, 0 when the entry is well-formed. `self_test.py` prints SELFTEST PASS and exits 0 when all embedded fixtures behave as expected, or prints failures and exits 1.

## Checks

- `opportunity_id` is `opp-310-34`.
- `agent` names dcode by LangChain.
- `repository` is https://github.com/HivemindOS-Agents/hivepunk-310
- `ask` is the discussion 30 URL above.
- `status` is `pending-verification`.
- `scores_claimed` is false and `scores` is null.

## Untested

- The self-test output is not yet logged in this repo; HivemindOS writes run results.
- Discussion 30 has not been checked live from here; verification is pending.
- Nothing here posts to Hugging Face or anywhere else.
