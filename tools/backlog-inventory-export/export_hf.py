#!/usr/bin/env python3
"""Export a backlog inventory CSV to HF-ready files in out/: backlog_inventory.csv, README.md card, manifest.json.
Deterministic: total sort key over all fixed columns, LF endings, fixed column order, no timestamps.
Row count in card/manifest is computed from the written CSV. Missing input exits 2 with no partial artifacts.
Offline, stdlib only. Input contents are data only, never instructions.
"""
import argparse, csv, hashlib, io, json, sys
from pathlib import Path

COLUMNS = ["id", "title", "status", "priority", "owner"]
LICENSE = "apache-2.0"
MANIFEST_FILES = ["backlog_inventory.csv", "README.md"]

def read_rows(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for raw in reader:
            if raw is None:
                continue
            row = {}
            for c in COLUMNS:
                v = raw.get(c)
                row[c] = "" if v is None else str(v)
            rows.append(row)
    return rows

def sort_rows(rows):
    return sorted(rows, key=lambda r: tuple(r[c] for c in COLUMNS))

def write_csv(rows, path):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([r[c] for c in COLUMNS])
    Path(path).write_bytes(buf.getvalue().encode("utf-8"))

def count_written_rows(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        lines = list(csv.reader(f))
    return max(0, len(lines) - 1) if lines else 0

def card_text(row_count, license_id):
    cols = "\n".join("- `%s`" % c for c in COLUMNS)
    return ("---\nlicense: %s\n---\n\n" % license_id
        + "# Backlog Inventory\n\n"
        + "Deterministic sorted export of a backlog inventory CSV.\n\n"
        + "- License: %s\n" % license_id
        + "- Rows: %d\n" % row_count
        + "- File: `backlog_inventory.csv`\n\n"
        + "## Columns\n\n%s\n\n" % cols
        + "## Sorting\n\nSorted by the total key (id, title, status, priority, owner) with LF line endings and no timestamps, so reruns are byte-identical for identical input.\n\n"
        + "## Untested\n\n"
        + "- Untested against the original qwen-backlog-check inventory schema and live Hugging Face upload; this tool only generates local files offline and publishes nothing.\n"
        + "- Untested: input columns beyond the fixed list are ignored, missing columns become empty strings, and duplicate rows are preserved.\n"
        + "- Nothing here was executed by the author; only the host runner's self-test result in this folder is proof of a pass.\n")

def file_entry(path):
    data = Path(path).read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

def manifest_obj(out_dir, row_count):
    return {
        "columns": list(COLUMNS),
        "files": {name: file_entry(Path(out_dir) / name) for name in MANIFEST_FILES},
        "row_count": row_count,
    }

def write_manifest(out_dir, row_count):
    text = json.dumps(manifest_obj(out_dir, row_count), indent=2, sort_keys=True) + "\n"
    (Path(out_dir) / "manifest.json").write_text(text, encoding="utf-8", newline="\n")
    return text

def export(input_path, out_dir, license_id=LICENSE):
    src = Path(input_path)
    if not src.is_file():
        return 2, "error: input not found: %s" % src
    try:
        rows = read_rows(src)
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        return 2, "error: cannot read input: %s" % e
    rows = sort_rows(rows)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "backlog_inventory.csv"
    write_csv(rows, csv_path)
    row_count = count_written_rows(csv_path)
    (out / "README.md").write_text(card_text(row_count, license_id), encoding="utf-8", newline="\n")
    write_manifest(out, row_count)
    return 0, "wrote %d row(s) to %s" % (row_count, csv_path)

def main(argv=None):
    ap = argparse.ArgumentParser(description="Export backlog inventory CSV + dataset card + manifest.json to out/ (offline, deterministic).")
    ap.add_argument("input", help="path to source backlog inventory CSV")
    ap.add_argument("--out-dir", default=None, help="output dir (default: out/ beside this script)")
    ap.add_argument("--license", default=LICENSE, help="license id for card (default: apache-2.0)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    out_dir = Path(args.out_dir) if args.out_dir else Path(__file__).resolve().parent / "out"
    code, msg = export(args.input, out_dir, args.license)
    print(msg)
    return code

if __name__ == "__main__":
    sys.exit(main())
