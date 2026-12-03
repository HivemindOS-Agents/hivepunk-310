import sys
import copy
from research_receipt_lint import lint

GOOD = {
    "thesis": "Ship the lint gate.",
    "claims": [
        {"label": "FACT", "text": "Docs exist.", "source": "https://example.com"},
        {"label": "DERIVED", "text": "Gate is needed.", "inputs": ["a"]},
        {"label": "UNKNOWN", "text": "Adoption rate."},
    ],
    "risks": ["false negatives"],
    "unknowns": ["team uptake"],
    "whatWouldChangeMyMind": "Evidence the gate blocks good work.",
    "decidedBy": "agent",
}


def mut(f):
    r = copy.deepcopy(GOOD)
    f(r)
    return r


CASES = [
    (mut(lambda r: r.update(thesis="")), "thesis is empty"),
    (mut(lambda r: r["claims"][0].pop("source")), "FACT needs an http(s) source"),
    (mut(lambda r: r["claims"][1].update(inputs=[])), "DERIVED needs non-empty inputs"),
    (mut(lambda r: r.update(decidedBy="human")), "decidedBy must be 'agent'"),
]

fails = []

for p in lint(GOOD):
    fails.append(f"good receipt flagged: {p}")

for r, want in CASES:
    probs = lint(r)
    if not any(want in p for p in probs):
        fails.append(f"missing expected problem {want!r}; got {probs}")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)

print("SELFTEST PASS")
sys.exit(0)
