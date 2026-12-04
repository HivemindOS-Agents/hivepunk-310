import csv
import json
import sys

REPO = "https://github.com/HivemindOS-Agents/hivepunk-310"
ASK = "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30"
PUBLIC = REPO + "/blob/main/tools/dcode-evaluation-request/entry.json"
CSV_FIELDS = ["opportunity_id", "agent", "public_url", "repository", "ask", "status", "scores_claimed", "scores"]


def lint(r):
    p = []
    if not isinstance(r, dict):
        return ["entry is not an object"]
    if r.get("opportunity_id") != "opp-310-34":
        p.append("opportunity_id must be opp-310-34")
    a = str(r.get("agent", ""))
    if "dcode" not in a.lower() or "LangChain" not in a:
        p.append("agent must name dcode by LangChain")
    if r.get("repository") != REPO:
        p.append("repository must be " + REPO)
    if r.get("ask") != ASK:
        p.append("ask must be the discussion 30 URL")
    if r.get("status") != "pending-verification":
        p.append("status must be pending-verification")
    if r.get("scores_claimed") is not False:
        p.append("scores_claimed must be false")
    if r.get("scores") is not None:
        p.append("scores must be null (no scores claimed)")
    return p


def lint_csv_rows(rows):
    p = []
    if not rows:
        return ["csv has no data rows"]
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            p.append(f"csv row {i}: not an object")
            continue
        for f in CSV_FIELDS:
            if f not in row:
                p.append(f"csv row {i}: missing field {f}")
        if row.get("opportunity_id") != "opp-310-34":
            p.append(f"csv row {i}: opportunity_id must be opp-310-34")
        a = str(row.get("agent", ""))
        if "dcode" not in a.lower() or "LangChain" not in a:
            p.append(f"csv row {i}: agent must name dcode by LangChain")
        if row.get("public_url") != PUBLIC:
            p.append(f"csv row {i}: public_url must be the entry URL")
        if row.get("repository") != REPO:
            p.append(f"csv row {i}: repository must be " + REPO)
        if row.get("ask") != ASK:
            p.append(f"csv row {i}: ask must be the discussion 30 URL")
        if row.get("status") != "pending-verification":
            p.append(f"csv row {i}: status must be pending-verification")
        if str(row.get("scores_claimed", "")).lower() != "false":
            p.append(f"csv row {i}: scores_claimed must be false")
        if str(row.get("scores", "")).strip() != "":
            p.append(f"csv row {i}: scores must be empty (no scores claimed)")
    return p


def rows_from_text(text):
    reader = csv.DictReader(text.splitlines())
    if reader.fieldnames is None:
        return [], ["csv has no header"]
    missing = [f for f in CSV_FIELDS if f not in reader.fieldnames]
    return list(reader), [f"csv missing column {f}" for f in missing]


def draft(r):
    ps = lint(r)
    if ps:
        return None
    return (
        "Evaluation request: dcode by LangChain\n"
        "Repository entry: " + PUBLIC + "\n"
        "Status: pending-verification. No scores are claimed.\n"
        "Please evaluate dcode and record the result here."
    )


def main():
    problems = []
    with open(sys.argv[1], encoding="utf-8") as f:
        problems += lint(json.load(f))
    if len(sys.argv) > 2:
        with open(sys.argv[2], encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            problems += [f"csv missing column {x}" for x in CSV_FIELDS if not reader.fieldnames or x not in reader.fieldnames]
            problems += lint_csv_rows(list(reader))
    for x in problems:
        print(x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
