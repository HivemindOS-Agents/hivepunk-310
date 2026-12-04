"""Two-source live-check validator (offline).

Reads a JSON list of source entries and checks each one:
  - label must be FACT or UNKNOWN
  - FACT requires a non-empty http(s) url
  - UNKNOWN must not claim a score
  - no entry may claim a score (score, scores, claimed_score,
    score_claimed / scores_claimed / claims_score set to true,
    or a numeric score value)

Prints a summary line per run. Exit 0 when all entries are valid,
1 when any problem is found or the input cannot be read.
No network access is performed; this does not live-check anything.
"""
import json
import sys
from pathlib import Path

SCORE_KEYS = ("score", "scores", "claimed_score", "claimed_scores")
SCORE_FLAG_KEYS = ("score_claimed", "scores_claimed", "claims_score", "claims_scores")
VALID_LABELS = ("FACT", "UNKNOWN")


def _is_score_claimed(entry):
    """Return a short reason string if the entry claims a score, else None."""
    for key in SCORE_KEYS:
        if key in entry and entry[key] not in (None, "", 0, 0.0):
            return f"claims a score via {key!r}: {entry[key]!r}"
    for key in SCORE_FLAG_KEYS:
        if entry.get(key) is True:
            return f"claims a score via {key}=true"
    return None


def check_entries(entries):
    """Validate entries; return (summary_dict, problems_list)."""
    problems = []
    fact = 0
    unknown = 0
    if not isinstance(entries, list):
        return {"total": 0, "fact": 0, "unknown": 0, "valid": False}, ["input must be a JSON list of source entries"]
    for i, entry in enumerate(entries):
        where = f"entry {i}"
        if not isinstance(entry, dict):
            problems.append(f"{where}: entry must be an object")
            continue
        name = entry.get("name") or where
        label = entry.get("label")
        reason = _is_score_claimed(entry)
        if reason:
            problems.append(f"{name}: {reason}; score claims are not allowed")
        if label not in VALID_LABELS:
            problems.append(f"{name}: label must be FACT or UNKNOWN, got {label!r}")
            continue
        if label == "FACT":
            fact += 1
            url = entry.get("url")
            if not url or not str(url).strip():
                problems.append(f"{name}: FACT entry is missing its url")
            elif not str(url).startswith(("http://", "https://")):
                problems.append(f"{name}: FACT url must start with http:// or https://, got {url!r}")
        else:  # UNKNOWN
            unknown += 1
            # UNKNOWN entries must not claim a score (already checked above).
    summary = {"total": len(entries), "fact": fact, "unknown": unknown, "valid": not problems}
    return summary, problems


def summarise(entries):
    summary, problems = check_entries(entries)
    lines = [
        f"sources: {summary['total']} (FACT: {summary['fact']}, UNKNOWN: {summary['unknown']})",
        f"valid: {'yes' if summary['valid'] else 'no'}",
    ]
    for p in problems:
        lines.append(f"problem: {p}")
    lines.append("live_checked: false (offline validator; no live checks performed)")
    return "\n".join(lines) + "\n"


def load_entries(path):
    text = Path(path).read_text(encoding="utf-8")
    data = json.loads(text)
    return data


def main(argv):
    if len(argv) != 2:
        print("usage: python3 check.py <sources.json>", file=sys.stderr)
        return 2
    try:
        entries = load_entries(argv[1])
    except (OSError, ValueError) as exc:
        print(f"problem: cannot read {argv[1]}: {exc}")
        return 1
    print(summarise(entries), end="")
    _, problems = check_entries(entries)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
