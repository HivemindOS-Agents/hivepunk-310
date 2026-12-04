import copy
import sys
from pathlib import Path
from draft_discussion30 import AGENT, ASK, CSV_URL, ENTRY_URL, REPO, build_draft, check_entry, check_rows, proposal_text

GOOD = {
    "opportunity_id": "opp-310-34",
    "title": "dcode by LangChain evaluation request",
    "agent": AGENT,
    "repository": REPO,
    "ask": ASK,
    "status": "pending-verification",
    "scores_claimed": False,
    "scores": None,
    "notes": "Evaluation request recorded only; no scores are claimed and verification is pending.",
}
GOOD_ROW = {
    "opportunity_id": "opp-310-34",
    "agent": AGENT,
    "public_url": ENTRY_URL,
    "repository": REPO,
    "ask": ASK,
    "status": "pending-verification",
    "scores_claimed": "false",
    "scores": "",
}
REQUIRED = [
    "## Target", "## What I found", "## Exact proposal text", "## Why",
    ASK, ENTRY_URL, CSV_URL, "pending-verification", "No scores are claimed",
    "dcode by LangChain", "not posted", "opp-310-34",
]

fails = []

def expect(cond, msg):
    if not cond:
        fails.append(msg)

def mut_entry(**kw):
    r = copy.deepcopy(GOOD)
    r.update(kw)
    return r

def mut_row(**kw):
    r = copy.deepcopy(GOOD_ROW)
    r.update(kw)
    return r

# Good fixtures pass checks and render a complete draft.
expect(check_entry(GOOD) == [], f"good entry flagged: {check_entry(GOOD)}")
expect(check_rows([GOOD_ROW]) == [], f"good row flagged: {check_rows([GOOD_ROW])}")
try:
    draft = build_draft(GOOD, [GOOD_ROW])
except ValueError as exc:
    draft = ""
    fails.append(f"good fixtures raised: {exc}")
for needle in REQUIRED:
    expect(needle in draft, f"draft missing {needle!r}")
expect(proposal_text() in draft, "draft missing exact proposal text")
expect("scores_claimed false" in draft, "draft should state scores_claimed false")

# Bad entries/rows are refused.
bad_cases = [
    (mut_entry(opportunity_id="x"), "opportunity_id must be opp-310-34"),
    (mut_entry(agent="Other"), "agent must be dcode by LangChain"),
    (mut_entry(repository="https://example.com"), "repository must be"),
    (mut_entry(ask="https://example.com"), "ask must be the discussion 30 URL"),
    (mut_entry(status="done"), "status must be pending-verification"),
    (mut_entry(scores_claimed=True), "scores_claimed must be false"),
    (mut_entry(scores=42), "scores must be null"),
]
for entry, want in bad_cases:
    expect(any(want in p for p in check_entry(entry)), f"missing {want!r}; got {check_entry(entry)}")
    try:
        build_draft(entry, [GOOD_ROW])
        fails.append(f"build_draft accepted bad entry ({want})")
    except ValueError:
        pass
bad_row_cases = [
    (mut_row(public_url="https://example.com"), "public_url must be the entry URL"),
    (mut_row(status="done"), "status must be pending-verification"),
    (mut_row(scores_claimed="true"), "scores_claimed must be false"),
    (mut_row(scores="99"), "scores must be empty"),
]
for row, want in bad_row_cases:
    expect(any(want in p for p in check_rows([row])), f"missing {want!r}; got {check_rows([row])}")
    try:
        build_draft(GOOD, [row])
        fails.append(f"build_draft accepted bad row ({want})")
    except ValueError:
        pass
expect(check_rows([]) != [], "empty csv rows should be flagged")

# The saved draft note on disk matches the rendered draft and states no post was made.
on_disk = (Path(__file__).parent / "draft_note.md").read_text(encoding="utf-8")
for needle in REQUIRED:
    expect(needle in on_disk, f"draft_note.md missing {needle!r}")
expect(on_disk == draft, "draft_note.md differs from rendered draft")
expect("No post was made" in on_disk, "draft_note.md should state no post was made")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
