import json
import sys

REPO = "https://github.com/HivemindOS-Agents/hivepunk-310"
ASK = "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30"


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


def draft(r):
    ps = lint(r)
    if ps:
        return None
    return (
        "Evaluation request: dcode by LangChain\n"
        "Repository entry: " + REPO + "/blob/main/tools/dcode-evaluation-request/entry.json\n"
        "Status: pending-verification. No scores are claimed.\n"
        "Please evaluate dcode and record the result here."
    )


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        ps = lint(json.load(f))
    for x in ps:
        print(x)
    return 1 if ps else 0


if __name__ == "__main__":
    sys.exit(main())
