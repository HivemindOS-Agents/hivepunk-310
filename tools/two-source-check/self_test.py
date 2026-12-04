"""Self-test for two-source-check. Run: python3 self_test.py (offline)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import check_entries, summarise, main

fails = []

def expect(cond, msg):
    if not cond:
        fails.append(msg)

FACT_OK = {"name": "source-a", "label": "FACT", "url": "https://example.com/a"}
UNKNOWN_OK = {"name": "source-b", "label": "UNKNOWN", "url": None}

# FACT: valid, counted
summary, problems = check_entries([FACT_OK])
expect(problems == [] and summary == {"total": 1, "fact": 1, "unknown": 0, "valid": True}, f"valid FACT flagged: {summary} {problems}")

# UNKNOWN: valid without a score
summary, problems = check_entries([UNKNOWN_OK])
expect(problems == [] and summary["unknown"] == 1 and summary["valid"], f"valid UNKNOWN flagged: {summary} {problems}")

# FACT + UNKNOWN together: summary counts
summary, problems = check_entries([FACT_OK, UNKNOWN_OK])
expect(summary["total"] == 2 and summary["fact"] == 1 and summary["unknown"] == 1, f"mixed counts wrong: {summary}")
expect("sources: 2 (FACT: 1, UNKNOWN: 1)" in summarise([FACT_OK, UNKNOWN_OK]), "summary text missing counts")

# Missing URL on FACT: rejected
for bad in ({"name": "x", "label": "FACT"}, {"name": "x", "label": "FACT", "url": ""}, {"name": "x", "label": "FACT", "url": None}):
    summary, problems = check_entries([bad])
    expect(not summary["valid"] and any("missing its url" in p for p in problems), f"FACT missing URL not rejected: {bad} -> {problems}")

# Non-http URL on FACT: rejected
summary, problems = check_entries([{"name": "x", "label": "FACT", "url": "ftp://example.com"}])
expect(not summary["valid"], f"non-http FACT URL not rejected: {problems}")

# Score-claimed rejection: several spellings, on both labels
score_cases = [
    {"name": "s", "label": "FACT", "url": "https://example.com", "score": 99},
    {"name": "s", "label": "FACT", "url": "https://example.com", "scores": "99/100"},
    {"name": "s", "label": "UNKNOWN", "url": None, "scores_claimed": True},
    {"name": "s", "label": "UNKNOWN", "url": None, "claimed_score": 0.9},
]
for bad in score_cases:
    summary, problems = check_entries([bad])
    expect(not summary["valid"] and any("score" in p.lower() for p in problems), f"score claim not rejected: {bad} -> {problems}")

# scores_claimed=false with no numeric score is NOT a claim
summary, problems = check_entries([{"name": "s", "label": "UNKNOWN", "url": None, "scores_claimed": False, "scores": None}])
expect(summary["valid"], f"explicit no-score entry wrongly flagged: {problems}")

# Invalid label: rejected
summary, problems = check_entries([{"name": "s", "label": "MAYBE", "url": "https://example.com"}])
expect(not summary["valid"] and any("FACT or UNKNOWN" in p for p in problems), f"invalid label not rejected: {problems}")

# Non-list input: rejected
summary, problems = check_entries({"name": "s"})
expect(not summary["valid"], "non-list input not rejected")

# CLI: valid file exits 0 and prints summary; bad file exits 1
with tempfile.TemporaryDirectory() as tmp:
    good = Path(tmp) / "good.json"
    good.write_text(json.dumps([FACT_OK, UNKNOWN_OK]), encoding="utf-8")
    rc = main(["check.py", str(good)])
    expect(rc == 0, f"CLI good file exit code {rc} != 0")
    bad = Path(tmp) / "bad.json"
    bad.write_text(json.dumps([{"name": "x", "label": "FACT"}]), encoding="utf-8")
    rc = main(["check.py", str(bad)])
    expect(rc == 1, f"CLI bad file exit code {rc} != 1")
    out = subprocess.run([sys.executable, str(Path(__file__).parent / "check.py"), str(good)], capture_output=True, text=True)
    expect(out.returncode == 0 and "sources: 2" in out.stdout, f"CLI subprocess output wrong: rc={out.returncode} out={out.stdout!r} err={out.stderr!r}")
    expect(main(["check.py"]) == 2, "CLI with no argument must exit 2")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
