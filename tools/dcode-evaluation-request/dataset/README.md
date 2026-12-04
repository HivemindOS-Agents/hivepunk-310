---
license: apache-2.0
tags:
- pending-verification
- evaluation-request
---

# dcode by LangChain - evaluation request (opp-310-34)

Status: pending-verification

No scores are claimed. This dataset records an evaluation request only; it contains no scores, rankings, or verified results.

## How rows were made

Each row was copied verbatim, field for field, from the one-row leaderboard listing draft in this repository, after validation that it matches the recorded request entry. No scores were added, estimated, or inferred. Rows that did not match opp-310-34 / dcode by LangChain / discussion 30 / pending-verification / scores_claimed false are refused by make_dataset.py and are not included.

## Source files

- `entry.json` - the recorded request entry (opp-310-34, dcode by LangChain, repository https://github.com/HivemindOS-Agents/hivepunk-310, ask https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30, status pending-verification, scores_claimed false, scores null).
- `leaderboard_entry.csv` - the source leaderboard listing draft; this bundle's `leaderboard_entry.csv` is the validated copy of its row(s).
- `make_dataset.py` - the stdlib-only generator that validated the sources and wrote this bundle.

## Fields

opportunity_id, agent, public_url, repository, ask, status, scores_claimed, scores

`public_url` points at the public entry.json blob URL. `scores` is empty for every row because no scores are claimed.

## Pending verification

Verification is pending. Discussion 30 was not checked live from here, and nothing in this bundle should be read as an evaluated result or leaderboard placement.

Generated locally by make_dataset.py. Not posted to Hugging Face or elsewhere.
