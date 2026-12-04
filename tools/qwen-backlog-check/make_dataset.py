"""Offline backlog inventory CSV generator (opp-310-35).

Reads the same local backlog_notes.json snapshot as check.py,
and writes backlog_inventory.csv with one row per entry.

Usage: python3 make_dataset.py [backlog_notes.json [backlog_inventory.csv]]
No network access is performed; offline=true, live_check=UNKNOWN.
"""
import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import _versions_in, entry_version, is_qwen, load_backlog

FIELDS = ["row_id", "entry_text", "qwen_found", "versions_found"]
DEFAULT_OUT = "backlog_inventory.csv"


def entry_text(entry):
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        for key in ("name", "model", "title", "agent", "entry", "text", "note"):
            if entry.get(key):
                return str(entry[key])
        return json.dumps(entry, sort_keys=True)
    return str(entry)


def versions_found(entry):
    found = []
    if isinstance(entry, dict):
        v = entry_version(entry)
        if v is not None:
            found.append(tuple(v))
    for v in _versions_in(entry_text(entry)):
        if v not in found:
            found.append(v)
    return [".".join(str(x) for x in v) for v in found
    ]


def build_rows(entries):
    rows = []
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        rows.append({
            "row_id": i,
            "entry_text": entry_text(entry),
            "qwen_found": "true" if is_qwen(entry) else "false",
            "versions_found": ";".join(versions_found(entry)),
        })
    return rows


def render_csv(entries):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(build_rows(entries))
    return buf.getvalue()


def write_csv(backlog_path, out_path=None):
    p = Path(backlog_path)
    entries = load_backlog(p) if p.exists() else []
    text = render_csv(entries)
    out = Path(out_path) if out_path else Path(DEFAULT_OUT)
    out.write_text(text, encoding="utf-8")
    return build_rows(entries), out


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    args = argv[1:]
    if len(args) > 2:
        print("usage: python3 make_dataset.py [backlog_notes.json [backlog_inventory.csv]]")
        return 2
    backlog = args[0] if args else "backlog_notes.json"
    out = args[1] if len(args) == 2 else None
    try:
        rows, out_path = write_csv(backlog, out)
    except (OSError, ValueError) as exc:
        print(f"problem: cannot read {backlog}: {exc}")
        return 1
    print(f"rows: {len(rows)}")
    print(f"qwen_found_rows: {sum(1 for r in rows if r['qwen_found'] == 'true')}")
    print(f"wrote: {out_path}")
    print("offline: true")
    print("live_check: UNKNOWN (offline; no live check performed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
