"""receipt_lint.py - validate a research receipt JSON (stdlib only).

Usage:
    python3 receipt_lint.py <receipt.json>
    python3 receipt_lint.py --help

Exit codes:
    0  receipt is valid
    1  receipt is valid JSON but fails checks (problems listed)
    2  usage error, unreadable file, or invalid JSON

Checks (all required):
    thesis                       non-empty string (top-level 'thesis')
    claims                       non-empty list; each claim must have a
                                 non-empty text/claim/statement, a 'label'
                                 of FACT, DERIVED or UNKNOWN, and for FACT
                                 a non-empty 'source' (or 'url'/'source_url')
    risks                        non-empty list of non-empty strings/objects
    unknowns                     non-empty list of non-empty strings/objects
    what would change my mind    non-empty string/list under one of:
                                 what_would_change_my_mind,
                                 whatWouldChangeMyMind, would_change_my_mind
    decidedBy                    exactly 'agent' (or 'decided_by')

No network, no third-party packages. Reads only the file given.
"""
import json
import sys
from pathlib import Path

LABELS = ("FACT", "DERIVED", "UNKNOWN")
TEXT_KEYS = ("text", "claim", "statement")
SOURCE_KEYS = ("source", "url", "source_url")
MIND_KEYS = ("what_would_change_my_mind", "whatWouldChangeMyMind", "would_change_my_mind")


def _non_empty_str(v):
    return isinstance(v, str) and bool(v.strip())


def _non_empty_list_of_items(v):
    if not isinstance(v, list) or not v:
        return False
    for item in v:
        if _non_empty_str(item):
            continue
        if isinstance(item, dict) and any(_non_empty_str(item.get(k)) for k in TEXT_KEYS + ("risk", "unknown", "name")):
            continue
        return False
    return True


def validate(data):
    """Return a list of problem strings; empty means valid."""
    problems = []
    if not isinstance(data, dict):
        return ["receipt: top level must be a JSON object"]
    if not _non_empty_str(data.get("thesis")):
        problems.append("thesis: missing or empty (need a non-empty string)")
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        problems.append("claims: missing or empty (need a non-empty list)")
    else:
        for i, claim in enumerate(claims):
            where = "claims[%d]" % i
            if not isinstance(claim, dict):
                problems.append(where + ": each claim must be an object")
                continue
            if not any(_non_empty_str(claim.get(k)) for k in TEXT_KEYS):
                problems.append(where + ": missing text/claim/statement")
            label = claim.get("label")
            if label not in LABELS:
                problems.append(where + ": label must be one of FACT, DERIVED, UNKNOWN (got %r)" % (label,))
            elif label == "FACT":
                if not any(_non_empty_str(claim.get(k)) for k in SOURCE_KEYS):
                    problems.append(where + ": FACT claim is missing its source")
    if not _non_empty_list_of_items(data.get("risks")):
        problems.append("risks: missing or empty (need a non-empty list of non-empty strings)")
    if not _non_empty_list_of_items(data.get("unknowns")):
        problems.append("unknowns: missing or empty (need a non-empty list of non-empty strings)")
    mind = None
    for key in MIND_KEYS:
        if key in data:
            mind = data[key]
            break
    if not (_non_empty_str(mind) or _non_empty_list_of_items(mind)):
        problems.append("what_would_change_my_mind: missing or empty (need a non-empty string or list)")
    decided = data.get("decidedBy", data.get("decided_by"))
    if decided != "agent":
        problems.append('decidedBy: must be "agent" (got %r)' % (decided,))
    return problems


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    if len(argv) != 1:
        print("usage: python3 receipt_lint.py <receipt.json>", file=sys.stderr)
        return 2
    path = Path(argv[0])
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print("error: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return 2
    try:
        data = json.loads(text)
    except ValueError as exc:
        print("error: invalid JSON in %s: %s" % (path, exc), file=sys.stderr)
        return 2
    problems = validate(data)
    n_claims = len(data.get("claims", [])) if isinstance(data, dict) and isinstance(data.get("claims"), list) else 0
    print("file: %s" % path)
    print("claims: %d" % n_claims)
    if not problems:
        print("valid: yes")
        return 0
    print("valid: no")
    for p in problems:
        print("problem: " + p)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
