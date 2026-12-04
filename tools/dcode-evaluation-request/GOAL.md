# GOAL - dcode-evaluation-request (opp-310-34)

Opportunity: opp-310-34 - request evaluation of dcode by LangChain.
Ask: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30
Repository: https://github.com/HivemindOS-Agents/hivepunk-310
Status: pending-verification. No scores are claimed (scores_claimed false, scores null/empty).

## This step

Turn the validated output into a Hugging Face dataset bundle locally, without posting anywhere:

- make_dataset.py (stdlib only) generates dataset/README.md, a dataset card stating how rows were made, the source files, pending-verification status, and that no scores are claimed, plus dataset/leaderboard_entry.csv.
- self_test.py verifies offline the card fields, CSV fields, and the exact generated file list.
- README.md documents usage and untested items.

## Source files

- entry.json - validated request entry.
- leaderboard_entry.csv - one-row leaderboard listing draft (source for the generated CSV row).
- validate_entry.py and draft_discussion30.py - prior validation/draft tools, unchanged this step.

## Untested / unconfirmed

- Discussion 30 has not been checked live from here; verification is pending.
- Whether this dataset bundle matches any Hugging Face leaderboard intake format could not be confirmed; it is a local bundle only.
- Nothing is posted to Hugging Face or elsewhere; any publishing is left for the owner.
