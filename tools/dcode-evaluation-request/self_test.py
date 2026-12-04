import copy
import csv
import io
import json
import sys
from pathlib import Path
from validate_entry import CSV_FIELDS, draft, lint, lint_csv_rows, rows_from_text

GOOD = {
    "opportunity_id": "opp-310-34",
    "title": "dcode by LangChain evaluation request",
    "agent": "dcode by LangChain",
    "repository": "https://github.com/HivemindOS-Agents/hivepunk-310",
    "ask": "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30",
    "status": "pending-verification",
    "scores_claimed": False,
    "scores": None,
    "notes": "Evaluation request recorded only; no scores are claimed and verification is pending.",
}
GOOD_CSV = (
    ",".join(CSV_FIELDS)
    + "\nopp-310-34,dcode by LangChain,https://github.com/HivemindOS-Agents/hivepunk-310/blob/main/tools/dcode-evaluation-request/entry.json,https://github.com/HivemindOS-Agents/hivepunk-310,https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30,pending-verification,false,\n"
)


def mut(f):
    r = copy.deepcopy(GOOD)
    f(r)
    return r


CASES = [
    (mut(lambda r: r.update(opportunity_id="x")), "opportunity_id must be opp-310-34"),
    (mut(lambda r: r.update(agent="Other")), "agent must name dcode"),
    (mut(lambda r: r.update(agent="dcode")), "agent must name dcode by LangChain"),
    (mut(lambda r: r.update(repository="https://example.com")), "repository must be"),
    (mut(lambda r: r.update(ask="https://example.com")), "ask must be the discussion 30 URL"),
    (mut(lambda r: r.update(status="done")), "status must be pending-verification"),
    (mut(lambda r: r.update(scores_claimed=True)), "scores_claimed must be false"),
    (mut(lambda r: r.update(scores=42)), "scores must be null"),
]

fails = []
for p in lint(GOOD):
    fails.append(f"good entry flagged: {p}")
for r, want in CASES:
    if not any(want in p for p in lint(r)):
        fails.append(f"missing expected problem {want!r}; got {lint(r)}")
if lint([]):
    pass
else:
    fails.append("non-object entry should be flagged")

on_disk = json.loads((Path(__file__).parent / "entry.json").read_text(encoding="utf-8"))
for p in lint(on_disk):
    fails.append(f"entry.json flagged: {p}")

rows, probs = rows_from_text(GOOD_CSV)
for p in probs + lint_csv_rows(rows):
    fails.append(f"good csv flagged: {p}")
if len(rows) != 1:
    fails.append(f"good csv should have 1 row; got {len(rows)}")
bad_rows, _ = rows_from_text(GOOD_CSV.replace("pending-verification", "done"))
if not any("status must be pending-verification" in p for p in lint_csv_rows(bad_rows)):
    fails.append("bad csv status should be flagged")
bad_rows2, _ = rows_from_text(GOOD_CSV.replace(",false,", ",true,"))
if not any("scores_claimed must be false" in p for p in lint_csv_rows(bad_rows2)):
    fails.append("bad csv scores_claimed should be flagged")
missing_rows, missing_probs = rows_from_text("opportunity_id,agent\nopp-310-34,x\n")
if not any("missing column public_url" in p for p in missing_probs):
    fails.append(f"missing csv columns should be flagged; got {missing_probs}")
if not any("missing field public_url" in p or "public_url" in p for p in lint_csv_rows(missing_rows)):
    fails.append("csv row missing fields should be flagged")

csv_text = (Path(__file__).parent / "leaderboard_entry.csv").read_text(encoding="utf-8")
disk_rows = list(csv.DictReader(io.StringIO(csv_text)))
for p in lint_csv_rows(disk_rows):
    fails.append(f"leaderboard_entry.csv flagged: {p}")
if len(disk_rows) != 1:
    fails.append(f"leaderboard_entry.csv should have 1 row; got {len(disk_rows)}")

# Round-trip: CSV row must agree with entry.json on shared fields
if disk_rows:
    row = disk_rows[0]
    if row.get("agent") != on_disk.get("agent") or row.get("ask") != on_disk.get("ask") or row.get("status") != on_disk.get("status"):
        fails.append("csv row disagrees with entry.json")

d = draft(GOOD)
if not d or "dcode by LangChain" not in d or "pending-verification" not in d or "No scores are claimed" not in d:
    fails.append(f"draft missing required wording: {d!r}")
if draft(CASES[0][0]) is not None:
    fails.append("draft should be None for a bad entry")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
