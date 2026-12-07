"""receipt_index.py - index a folder of research receipt JSON files (stdlib only).

Usage:
    python3 receipt_index.py <folder> [-o receipts_index.csv]
    python3 receipt_index.py --help

Reads every *.json directly inside <folder> (sorted by name, not recursive)
and writes a CSV with one row per file:

    filename, sha256, claims, fact, derived, unknown, decided_by, valid,
    first_problem

    sha256        SHA-256 hex of the raw file bytes (empty if unreadable)
    claims        number of entries in the 'claims' list (0 if absent)
    fact/derived/unknown
                  number of claim objects carrying that exact label
    decided_by    value of decidedBy (or decided_by); empty if absent
    valid         yes or no, using the receipt checks copied below
    first_problem first problem found; empty when valid

Default output is receipts_index.csv in the current directory (not inside the
folder). Exit codes: 0 CSV written (even if some receipts are invalid),
2 usage error, missing folder, or no *.json files (no CSV written).

No network, no third-party packages. Reads only the folder given and writes
only the output CSV.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

LABELS = ("FACT", "DERIVED", "UNKNOWN")
TEXT_KEYS = ("text", "claim", "statement")
SOURCE_KEYS = ("source", "url", "source_url")
MIND_KEYS = ("what_would_change_my_mind", "whatWouldChangeMyMind", "would_change_my_mind")
COLUMNS = ("filename", "sha256", "claims", "fact", "derived", "unknown",
           "decided_by", "valid", "first_problem")


# ---- checks copied from receipt-lint (no outside imports) ----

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


# ---- indexing ----

def index_file(path):
    """Return one row (dict keyed by COLUMNS) for a receipt file."""
    path = Path(path)
    row = {"filename": path.name, "sha256": "", "claims": 0, "fact": 0,
           "derived": 0, "unknown": 0, "decided_by": "", "valid": "no",
           "first_problem": ""}
    try:
        raw = path.read_bytes()
    except OSError as exc:
        row["first_problem"] = "cannot read file: %s" % exc
        return row
    row["sha256"] = hashlib.sha256(raw).hexdigest()
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        row["first_problem"] = "invalid JSON: %s" % exc
        return row
    if isinstance(data, dict):
        claims = data.get("claims")
        if isinstance(claims, list):
            row["claims"] = len(claims)
            for c in claims:
                if isinstance(c, dict):
                    label = c.get("label")
                    if label in LABELS:
                        row[label.lower()] += 1
        decided = data.get("decidedBy", data.get("decided_by"))
        if isinstance(decided, str):
            row["decided_by"] = decided
        elif decided is not None:
            row["decided_by"] = json.dumps(decided, sort_keys=True)
    problems = validate(data)
    if not problems:
        row["valid"] = "yes"
    else:
        row["first_problem"] = problems[0]
    return row


def index_folder(folder):
    """Rows for every *.json directly inside folder, sorted by name."""
    files = sorted(p for p in Path(folder).glob("*.json") if p.is_file())
    return [index_file(p) for p in files]


def write_csv(rows, out_path):
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    out = "receipts_index.csv"
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--output"):
            if i + 1 >= len(argv):
                print("error: %s needs a file name" % a, file=sys.stderr)
                return 2
            out = argv[i + 1]
            i += 2
            continue
        if a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr)
            return 2
        rest.append(a)
        i += 1
    if len(rest) != 1:
        print("usage: python3 receipt_index.py <folder> [-o receipts_index.csv]", file=sys.stderr)
        return 2
    folder = Path(rest[0])
    if not folder.is_dir():
        print("error: not a folder: %s" % folder, file=sys.stderr)
        return 2
    rows = index_folder(folder)
    if not rows:
        print("error: no *.json files in %s" % folder, file=sys.stderr)
        return 2
    try:
        write_csv(rows, out)
    except OSError as exc:
        print("error: cannot write %s: %s" % (out, exc), file=sys.stderr)
        return 2
    ok = sum(1 for r in rows if r["valid"] == "yes")
    print("wrote %s: %d files, %d valid, %d invalid" % (out, len(rows), ok, len(rows) - ok))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
