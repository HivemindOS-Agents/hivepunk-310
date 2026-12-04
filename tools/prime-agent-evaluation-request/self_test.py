import copy
import json
import sys
from pathlib import Path
from validate_request import draft, lint

GOOD = {
    "opportunity_id": "opp-310-33",
    "title": "Prime Agent (Prime Intellect) evaluation request",
    "agent": "Prime Agent (Prime Intellect)",
    "repository": "https://github.com/HivemindOS-Agents/hivepunk-310",
    "ask": "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/29",
    "status": "pending-verification",
    "scores_claimed": False,
    "scores": None,
    "notes": "Evaluation request recorded only; no scores are claimed and verification is pending.",
}


def mut(f):
    r = copy.deepcopy(GOOD)
    f(r)
    return r


CASES = [
    (mut(lambda r: r.update(opportunity_id="x")), "opportunity_id must be opp-310-33"),
    (mut(lambda r: r.update(agent="Other")), "agent must name Prime Agent"),
    (mut(lambda r: r.update(repository="https://example.com")), "repository must be"),
    (mut(lambda r: r.update(ask="https://example.com")), "ask must be the discussion 29 URL"),
    (mut(lambda r: r.update(status="done")), "status must be pending-verification"),
    (mut(lambda r: r.update(scores_claimed=True)), "scores_claimed must be false"),
    (mut(lambda r: r.update(scores=42)), "scores must be null"),
]

fails = []
for p in lint(GOOD):
    fails.append(f"good request flagged: {p}")
for r, want in CASES:
    if not any(want in p for p in lint(r)):
        fails.append(f"missing expected problem {want!r}; got {lint(r)}")

on_disk = json.loads((Path(__file__).parent / "request.json").read_text(encoding="utf-8"))
for p in lint(on_disk):
    fails.append(f"request.json flagged: {p}")

d = draft(GOOD)
if not d or "pending-verification" not in d or "No scores are claimed" not in d:
    fails.append(f"draft missing required wording: {d!r}")
if draft(CASES[0][0]) is not None:
    fails.append("draft should be None for a bad request")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
