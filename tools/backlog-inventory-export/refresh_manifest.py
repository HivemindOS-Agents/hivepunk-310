#!/usr/bin/env python3
"""Refresh out/manifest.json by recomputing SHA-256/byte sizes from committed bundle files.
Reads only out/backlog_inventory.csv and out/README.md as data; rewrites manifest.json
in the deterministic format of export_hf.py (sorted keys, indent 2, LF, no timestamps).
Does not regenerate the CSV or card. Missing bundle file exits 2 and writes nothing.
Offline, stdlib only.
"""
import argparse, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_hf as x

BUNDLE_FILES = ["backlog_inventory.csv", "README.md"]

def recompute(out_dir):
    out = Path(out_dir)
    for name in BUNDLE_FILES:
        if not (out / name).is_file():
            return 2, "error: bundle file missing: %s" % (out / name), None
    row_count = x.count_written_rows(out / "backlog_inventory.csv")
    manifest = {
        "columns": list(x.COLUMNS),
        "files": {name: x.file_entry(out / name) for name in BUNDLE_FILES},
        "row_count": row_count,
    }
    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    (out / "manifest.json").write_text(text, encoding="utf-8", newline="\n")
    return 0, "refreshed %s (%d row(s))" % (out / "manifest.json", row_count), manifest

def main(argv=None):
    ap = argparse.ArgumentParser(description="Recompute SHA-256/byte sizes in out/manifest.json from committed CSV/card.")
    ap.add_argument("--out-dir", default=None, help="bundle dir (default: out/ beside this script)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    out_dir = Path(args.out_dir) if args.out_dir else Path(__file__).resolve().parent / "out"
    code, msg, _m = recompute(out_dir)
    print(msg)
    return code

if __name__ == "__main__":
    sys.exit(main())
