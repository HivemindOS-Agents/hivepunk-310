"""Offline Hugging Face upload-bundle verifier (opp-310-35).

Checks the local bundle in this folder is complete:
  dataset card, manifest, generator, fixture and committed CSV present;
  CSV matches the fixture via make_dataset logic; manifest columns match.
Prints a paste-ready checklist with offline=true and live_check=UNKNOWN.
No network access is performed and nothing is posted or uploaded.

Usage: python3 upload_check.py [folder]
Exit 0 when the bundle is complete, 1 otherwise.
"""
import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import load_backlog
from make_dataset import FIELDS, render_csv

REQUIRED = [
    "DATASET_CARD.md",
    "dataset_manifest.json",
    "make_dataset.py",
    "backlog_notes.json",
    "backlog_inventory.csv",
]


def check_bundle(base_dir):
    base = Path(base_dir)
    present = {}
    missing = []
    problems = []
    for name in REQUIRED:
        ok = (base / name).is_file() and (base / name).stat().st_size > 0 if (base / name).exists() else False
        present[name] = ok
        if not ok:
            missing.append(name)
    # Manifest columns match CSV fields
    manifest_ok = False
    manifest_cols = []
    if present.get("dataset_manifest.json"):
        try:
            manifest = json.loads((base / "dataset_manifest.json").read_text(encoding="utf-8"))
            manifest_cols = [c.get("name") for c in manifest.get("columns", []) if isinstance(c, dict)]
            manifest_ok = manifest_cols == list(FIELDS)
            if not manifest_ok:
                problems.append("manifest columns %s do not match CSV fields %s" % (manifest_cols, list(FIELDS)))
            if manifest.get("dataset_file") != "backlog_inventory.csv":
                problems.append("manifest dataset_file must be backlog_inventory.csv")
                manifest_ok = False
            if manifest.get("generator") != "make_dataset.py":
                problems.append("manifest generator must be make_dataset.py")
                manifest_ok = False
            if manifest.get("offline") is not True or manifest.get("live_check") != "UNKNOWN":
                problems.append("manifest must state offline=true and live_check=UNKNOWN")
                manifest_ok = False
        except (OSError, ValueError) as exc:
            problems.append("dataset_manifest.json unreadable: %s" % exc)
    # CSV matches fixture via make_dataset logic
    csv_ok = False
    rows_ok = False
    if present.get("backlog_notes.json") and present.get("backlog_inventory.csv"):
        try:
            entries = load_backlog(str(base / "backlog_notes.json"))
            generated = render_csv(entries)
            committed = (base / "backlog_inventory.csv").read_text(encoding="utf-8")
            csv_ok = committed == generated
            if not csv_ok:
                problems.append("backlog_inventory.csv does not match generator output for backlog_notes.json (tampered or stale)")
            else:
                rows = list(csv.DictReader(io.StringIO(committed)))
                rows_ok = list(csv.DictReader(io.StringIO(committed)).fieldnames or []) == list(FIELDS) and len(rows) == len(entries)
                if not rows_ok:
                    problems.append("committed CSV header/row count does not match fixture")
        except (OSError, ValueError) as exc:
            problems.append("CSV/fixture comparison failed: %s" % exc)
    complete = not missing and not problems and manifest_ok and csv_ok and rows_ok
    return {
        "base_dir": str(base),
        "present": present,
        "missing": missing,
        "problems": problems,
        "manifest_columns_ok": manifest_ok,
        "manifest_columns": manifest_cols,
        "csv_matches_fixture": csv_ok,
        "csv_rows_ok": rows_ok,
        "offline": True,
        "live_check": "UNKNOWN",
        "complete": complete,
    }


def render_checklist(result):
    tick = lambda ok: "[x]" if ok else "[ ]"
    lines = ["Upload bundle checklist (offline, paste-ready)", "offline=true", "live_check=UNKNOWN"]
    for name in REQUIRED:
        lines.append("%s %s" % (tick(result["present"].get(name, False)), name))
    lines.append("%s manifest columns match CSV fields %s" % (tick(result["manifest_columns_ok"]), ",".join(FIELDS)))
    lines.append("%s backlog_inventory.csv matches backlog_notes.json via make_dataset.py" % tick(result["csv_matches_fixture"]))
    lines.append("%s committed CSV header and row count match fixture" % tick(result["csv_rows_ok"]))
    lines.append("complete: %s" % result["complete"])
    for p in result["problems"]:
        lines.append("problem: %s" % p)
    for m in result["missing"]:
        lines.append("missing: %s" % m)
    lines.append("note: offline only; no upload performed, live discussion 28 not checked")
    return "\n".join(lines) + "\n"


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    args = argv[1:]
    if len(args) > 1:
        print("usage: python3 upload_check.py [folder]")
        return 2
    base = args[0] if args else str(Path(__file__).parent)
    try:
        result = check_bundle(base)
    except (OSError, ValueError) as exc:
        print("problem: cannot check bundle in %s: %s" % (base, exc))
        return 1
    print(render_checklist(result), end="")
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
