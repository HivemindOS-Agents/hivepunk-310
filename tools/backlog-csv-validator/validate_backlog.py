"""validate_backlog.py - validate a backlog_inventory.csv, stdlib only.

Usage:
    python3 validate_backlog.py backlog_inventory.csv
    python3 validate_backlog.py backlog_inventory.csv -o summary.json
    python3 validate_backlog.py backlog_inventory.csv --json-output rows.json
    python3 validate_backlog.py backlog_inventory.csv --min-rows 6
    python3 validate_backlog.py --help

Checks:
  - Required columns are present: id, title.
  - Rows are counted per category and per status, but only when the
    `category` / `status` column is present; if absent that count
    dict is empty {}. A blank category/status value is counted
    under the key "(blank)".
  - Duplicate ids (exact match after stripping whitespace, blank
    ids excluded) are rejected.
  - Rows with a blank id are rejected.
  - Completely blank lines in the CSV are skipped, not counted.
  - --min-rows N: if total_rows < N, validation fails.

On success a summary JSON is written (default summary.json, or -o
PATH). --json-output PATH additionally writes the same summary
JSON to PATH. Summary:
  {"total_rows": int, "columns": [str], "required_columns": [str],
   "category_counts": {str: int}, "status_counts": {str: int},
   "duplicate_ids": [str], "blank_id_rows": int}
Counts are sorted by key. On failure (missing required column,
duplicate id, blank id, too few rows, unreadable/empty file) exit
2 and no summary file is written. No network, no third-party
packages, nothing uploaded. The real backlog file is UNTESTED.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

REQUIRED_COLUMNS = ["id", "title"]
BLANK_KEY = "(blank)"


def _clean(value):
    return value.strip() if isinstance(value, str) else ""


def summarize(fieldnames, rows):
    """Return (summary, errors) for already-parsed rows."""
    columns = list(fieldnames or [])
    errors = []
    missing = [c for c in REQUIRED_COLUMNS if c not in columns]
    if missing:
        errors.append("missing required columns: " + ", ".join(missing))
    ids = []
    blank_id_rows = 0
    for row in rows:
        rid = _clean(row.get("id", "")) if "id" in columns else ""
        if not rid:
            blank_id_rows += 1
        else:
            ids.append(rid)
    dup = sorted(rid for rid, n in Counter(ids).items() if n > 1)
    if dup:
        errors.append("duplicate ids: " + ", ".join(dup))
    if blank_id_rows and not missing:
        errors.append("blank id in %d row(s)" % blank_id_rows)
    category_counts = {}
    status_counts = {}
    if "category" in columns:
        category_counts = dict(sorted(Counter(
            _clean(r.get("category", "")) or BLANK_KEY for r in rows).items()))
    if "status" in columns:
        status_counts = dict(sorted(Counter(
            _clean(r.get("status", "")) or BLANK_KEY for r in rows).items()))
    summary = {
        "total_rows": len(rows),
        "columns": columns,
        "required_columns": list(REQUIRED_COLUMNS),
        "category_counts": category_counts,
        "status_counts": status_counts,
        "duplicate_ids": dup,
        "blank_id_rows": blank_id_rows,
    }
    return summary, errors


def load_csv(path):
    """Return (fieldnames, rows); raise ValueError/OSError on bad input."""
    text = Path(path).read_text(encoding="utf-8")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("empty file: no header row")
    reader = csv.DictReader(lines)
    if not reader.fieldnames:
        raise ValueError("empty file: no header row")
    fieldnames = [_clean(h) for h in reader.fieldnames if h is not None]
    rows = []
    for raw in reader:
        row = {_clean(k): (v if v is not None else "") for k, v in raw.items() if k is not None}
        if all(not _clean(v) for v in row.values()):
            continue
        rows.append(row)
    return fieldnames, rows


def validate_file(path):
    """Return (summary, errors) for the CSV at path."""
    fieldnames, rows = load_csv(path)
    return summarize(fieldnames, rows)


def _write_json(summary, out):
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    out = "summary.json"
    json_out = None
    min_rows = 0
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--output"):
            if i + 1 >= len(argv):
                print("error: -o needs a path", file=sys.stderr)
                return 2
            out = argv[i + 1]
            i += 2
            continue
        if a == "--json-output":
            if i + 1 >= len(argv):
                print("error: --json-output needs a path", file=sys.stderr)
                return 2
            json_out = argv[i + 1]
            i += 2
            continue
        if a == "--min-rows":
            if i + 1 >= len(argv):
                print("error: --min-rows needs a non-negative integer", file=sys.stderr)
                return 2
            try:
                min_rows = int(argv[i + 1])
            except ValueError:
                print("error: --min-rows must be a non-negative integer", file=sys.stderr)
                return 2
            if min_rows < 0:
                print("error: --min-rows must be a non-negative integer", file=sys.stderr)
                return 2
            i += 2
            continue
        if a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr)
            return 2
        rest.append(a)
        i += 1
    if len(rest) != 1:
        print("usage: python3 validate_backlog.py <backlog_inventory.csv> "
              "[-o summary.json] [--json-output rows.json] [--min-rows N]", file=sys.stderr)
        return 2
    try:
        summary, errors = validate_file(rest[0])
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if errors:
        for e in errors:
            print("error: %s" % e, file=sys.stderr)
        return 2
    if summary["total_rows"] < min_rows:
        print("error: too few rows: got %d, need at least %d" % (summary["total_rows"], min_rows), file=sys.stderr)
        return 2
    try:
        _write_json(summary, out)
        if json_out is not None:
            _write_json(summary, json_out)
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print("wrote %s: %d rows" % (out, summary["total_rows"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
