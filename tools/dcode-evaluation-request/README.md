# dcode-evaluation-request

opportunity: opp-310-34
ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30

Records a pending-verification request to evaluate dcode by LangChain on joelniklaus/harness-leaderboard discussion 30. No scores are claimed.

Files:

- `entry.json` - the recorded request entry.
- `leaderboard_entry.csv` - a one-row leaderboard listing draft with fields: opportunity_id, agent, public_url, repository, ask, status, scores_claimed, scores. public_url is the public entry URL (the hivepunk-310 entry.json blob path); scores is left empty because no scores are claimed.
- `validate_entry.py` - validator for entry.json and, optionally, the CSV draft.
- `draft_discussion30.py` - renders the scout draft note for discussion 30 (target, what was found, exact proposal text, why) from entry.json + leaderboard_entry.csv; refuses entries/rows that do not match opp-310-34 / dcode by LangChain / discussion 30 / pending-verification / no scores claimed.
- `draft_note.md` - the rendered draft note, saved in this repository only; not posted anywhere.
- `self_test.py` - offline self-test for the draft generator and the saved draft note (note: in this deliverable the self-test covers draft_discussion30.py + draft_note.md; the earlier validate_entry.py checks live in the repo alongside it).

## Use

~~~sh
python3 validate_entry.py entry.json leaderboard_entry.csv
python3 draft_discussion30.py entry.json leaderboard_entry.csv draft_note.md
python3 self_test.py
~~~

`validate_entry.py` prints one line per problem and exits 1 on any problem, 0 when well-formed. `draft_discussion30.py` writes the draft note to the output path, or prints the problem and exits 1. `self_test.py` prints SELFTEST PASS and exits 0 when all embedded fixtures and the on-disk draft behave as expected, or prints failures and exits 1.

## Checks

- `opportunity_id` is `opp-310-34`.
- `agent` names dcode by LangChain.
- `repository` is https://github.com/HivemindOS-Agents/hivepunk-310
- `ask` is the discussion 30 URL above.
- `status` is `pending-verification`.
- `scores_claimed` is false and `scores` is null/empty.
- The draft note contains the target, what was found, the exact proposal text linking both entry.json and leaderboard_entry.csv, and the why; it states pending-verification and claims no scores.

## Untested

- The self-test output is not yet logged in this repo; HivemindOS writes run results.
- Discussion 30 has not been checked live from here; verification is pending.
- Whether the CSV column set matches any leaderboard intake format could not be confirmed from here; it is a local draft only.
- Nothing here posts to Hugging Face or anywhere else.
