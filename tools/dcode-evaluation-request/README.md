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
- `make_dataset.py` - stdlib-only generator that turns the validated entry.json + leaderboard_entry.csv into a local Hugging Face dataset bundle: `dataset/README.md` (dataset card stating how rows were made, the source files, pending-verification, and that no scores are claimed) and `dataset/leaderboard_entry.csv` (the validated row, same header). Refuses sources that do not match the recorded request. Posts nowhere.
- `dataset/README.md` and `dataset/leaderboard_entry.csv` - the committed generated bundle, produced by running `python3 make_dataset.py`. Regenerate with that command; do not hand-edit without regenerating.
- `GOAL.md` - goal note for this tool and this step.
- `self_test.py` - offline self-test: draft generator and saved draft note (prior checks, kept), the dataset bundle in a temp directory (card fields, CSV header/values, exact generated file list, refusal of bad fixtures), and the committed on-disk `dataset/` files standalone (existence, exact file list, equality with regenerated card/CSV, header/row values, equality with source CSV). Prints SELFTEST PASS and exits 0 on success, failures and exits 1 otherwise.

## Use

~~~sh
python3 validate_entry.py entry.json leaderboard_entry.csv
python3 draft_discussion30.py entry.json leaderboard_entry.csv draft_note.md
python3 make_dataset.py
python3 make_dataset.py entry.json leaderboard_entry.csv dataset
python3 self_test.py
~~~

`validate_entry.py` prints one line per problem and exits 1 on any problem, 0 when well-formed. `draft_discussion30.py` writes the draft note to the output path, or prints the problem and exits 1. `make_dataset.py` with no arguments reads entry.json and leaderboard_entry.csv beside itself and writes dataset/README.md plus dataset/leaderboard_entry.csv, listing the generated file names; with arguments it takes entry path, CSV path, and output directory. `self_test.py` prints SELFTEST PASS and exits 0 when all embedded fixtures, the on-disk draft, and the committed `dataset/` bundle behave as expected, or prints failures and exits 1.

## Checks

- `opportunity_id` is `opp-310-34`.
- `agent` names dcode by LangChain.
- `repository` is https://github.com/HivemindOS-Agents/hivepunk-310
- `ask` is the discussion 30 URL above.
- `status` is `pending-verification`.
- `scores_claimed` is false and `scores` is null/empty.
- The draft note contains the target, what was found, the exact proposal text linking both entry.json and leaderboard_entry.csv, and the why; it states pending-verification and claims no scores.
- The generated dataset card states how rows were made, names its source files (entry.json, leaderboard_entry.csv, make_dataset.py), states pending-verification, and claims no scores.
- The generated dataset contains exactly README.md and leaderboard_entry.csv, and its CSV header is opportunity_id, agent, public_url, repository, ask, status, scores_claimed, scores with the validated row copied verbatim.
- The committed `dataset/README.md` and `dataset/leaderboard_entry.csv` on disk match the regenerated output exactly, and the committed CSV matches the source `leaderboard_entry.csv`.

## Untested

- The self-test output is not yet logged in this repo; HivemindOS writes run results.
- Discussion 30 has not been checked live from here; verification is pending.
- Whether the CSV column set or dataset card format matches any Hugging Face leaderboard intake format could not be confirmed from here; both are local drafts only.
- Regeneration is byte-identical only as long as make_dataset.py, entry.json, and leaderboard_entry.csv are unchanged; any change there requires re-running make_dataset.py and letting self_test.py re-verify.
- Nothing here posts to Hugging Face or anywhere else.
