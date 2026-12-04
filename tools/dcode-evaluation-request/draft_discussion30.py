"""Render the discussion-30 scout draft for opp-310-34 (dcode by LangChain).

Offline only. Reads nothing from the network and posts nowhere.
Builds a Markdown note containing: target, what was found, the exact
proposal text, and why. Raises ValueError when the entry or CSV rows
do not match the recorded request.
"""
import csv
import io
import json
import sys
from pathlib import Path

REPO = "https://github.com/HivemindOS-Agents/hivepunk-310"
ASK = "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30"
ENTRY_URL = REPO + "/blob/main/tools/dcode-evaluation-request/entry.json"
CSV_URL = REPO + "/blob/main/tools/dcode-evaluation-request/leaderboard_entry.csv"
AGENT = "dcode by LangChain"


def check_entry(entry):
    problems = []
    if not isinstance(entry, dict):
        problems.append("entry is not an object")
        return problems
    if entry.get("opportunity_id") != "opp-310-34":
        problems.append("opportunity_id must be opp-310-34")
    if entry.get("agent") != AGENT:
        problems.append("agent must be dcode by LangChain")
    if entry.get("repository") != REPO:
        problems.append("repository must be " + REPO)
    if entry.get("ask") != ASK:
        problems.append("ask must be the discussion 30 URL")
    if entry.get("status") != "pending-verification":
        problems.append("status must be pending-verification")
    if entry.get("scores_claimed") is not False:
        problems.append("scores_claimed must be false")
    if entry.get("scores") is not None:
        problems.append("scores must be null (no scores claimed)")
    return problems


def check_rows(rows):
    problems = []
    if not rows:
        problems.append("csv has no data rows")
        return problems
    for i, row in enumerate(rows):
        if row.get("opportunity_id") != "opp-310-34":
            problems.append(f"csv row {i}: opportunity_id must be opp-310-34")
        if row.get("agent") != AGENT:
            problems.append(f"csv row {i}: agent must be dcode by LangChain")
        if row.get("public_url") != ENTRY_URL:
            problems.append(f"csv row {i}: public_url must be the entry URL")
        if row.get("ask") != ASK:
            problems.append(f"csv row {i}: ask must be the discussion 30 URL")
        if row.get("status") != "pending-verification":
            problems.append(f"csv row {i}: status must be pending-verification")
        if str(row.get("scores_claimed", "")).lower() != "false":
            problems.append(f"csv row {i}: scores_claimed must be false")
        if str(row.get("scores", "")).strip() != "":
            problems.append(f"csv row {i}: scores must be empty (no scores claimed)")
    return problems


def proposal_text():
    return (
        "Requesting evaluation of dcode by LangChain for the Harness Leaderboard.\n"
        f"Repository entry: {ENTRY_URL}\n"
        f"Leaderboard entry draft: {CSV_URL}\n"
        "Status: pending-verification. No scores are claimed.\n"
        "Please evaluate dcode by LangChain and record the result here."
    )


def build_draft(entry, rows):
    problems = check_entry(entry) + check_rows(rows)
    if problems:
        raise ValueError("; ".join(problems))
    lines = [
        "# Scout draft: Request dcode by LangChain evaluation on harness-leaderboard discussion 30",
        "",
        "Status: DRAFT ONLY - not posted to Hugging Face or anywhere else.",
        "opportunity_id: opp-310-34",
        "",
        "## Target",
        "",
        f"{ASK} (joelniklaus/harness-leaderboard discussion 30)",
        "",
        "## What I found",
        "",
        "- The recorded request entry is entry.json in this tool folder: opp-310-34, "
        f"{AGENT}, repository {REPO}, ask the discussion 30 URL above, "
        "status pending-verification, scores_claimed false, scores null.",
        f"- The leaderboard listing draft is leaderboard_entry.csv in this tool folder: "
        "one row for opp-310-34 / dcode by LangChain, public_url pointing at the "
        "entry.json blob URL, same ask, status pending-verification, scores_claimed false, "
        "scores empty.",
        "- Discussion 30 itself was not checked live from here; anything about its "
        "current contents is unconfirmed.",
        "",
        "## Exact proposal text (copy verbatim if the owner posts it)",
        "",
        "~~~",
        proposal_text(),
        "~~~",
        "",
        "## Why",
        "",
        "This gives leaderboard maintainers one clean, scoped, traceable candidate to "
        "evaluate through the Space's stated discussion route. Linking both entry.json "
        "and leaderboard_entry.csv lets a maintainer check the recorded request and the "
        "draft listing without asking for anything else. Stating pending-verification "
        "and claiming no scores prevents the request being mistaken for verified results.",
        "",
        "---",
        "Draft saved in this repository only. No post was made.",
        "",
    ]
    return "\n".join(lines)


def load_entry(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_rows(path):
    text = Path(path).read_text(encoding="utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def main(argv):
    if len(argv) < 4:
        print("usage: python3 draft_discussion30.py entry.json leaderboard_entry.csv OUTPUT.md")
        return 2
    try:
        draft = build_draft(load_entry(argv[1]), load_rows(argv[2]))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(str(exc))
        return 1
    Path(argv[3]).write_text(draft, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
