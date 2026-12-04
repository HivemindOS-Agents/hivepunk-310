# prime-agent-evaluation-request

opportunity: opp-310-33
ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/29

Records a pending-verification request to evaluate Prime Agent (Prime Intellect) on joelniklaus/harness-leaderboard discussion 29. No scores are claimed.

## Use

~~~sh
python3 validate_request.py request.json
python3 self_test.py
~~~

`validate_request.py` prints one line per problem and exits 1 on any problem, 0 when the request is well-formed. `self_test.py` prints SELFTEST PASS and exits 0 when all embedded fixtures behave as expected.

## Checks

- `opportunity_id` is `opp-310-33`.
- `agent` names Prime Agent / Prime Intellect.
- `repository` is https://github.com/HivemindOS-Agents/hivepunk-310
- `ask` is the discussion 29 URL above.
- `status` is `pending-verification`.
- `scores_claimed` is false and `scores` is null.

## Untested

- The self-test output is not yet logged in this repo; HivemindOS writes run results.
- Discussion 29 has not been checked live from here; verification is pending.
- Nothing here posts to Hugging Face or anywhere else.
