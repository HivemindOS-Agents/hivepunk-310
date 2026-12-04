"""Self-test for qwen-backlog-check. Run: python3 self_test.py (offline)."""
import csv
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import build_status, write_status, main
from make_dataset import FIELDS, build_rows, entry_text, render_csv, versions_found, write_csv

fails = []

def expect(cond, msg):
    if not cond:
        fails.append(msg)

# Found + newer: backlog Qwen2.5, known has Qwen3
s = build_status([{"name": "Qwen2.5-7B-Instruct", "version": "2.5"}])
expect(s["qwen_found"] is True, "Qwen2.5 not found")
expect(s["has_newer_release"] is True, "Qwen2.5 should have newer Qwen3")
expect(any(r["name"] == "Qwen3-8B" for r in s["newer_releases"]), "Qwen3-8B missing from newer")
expect(s["live_check"] == "UNKNOWN" and s["status_file"] == "status-2026-12-04.json", "live/date fields wrong")

# Found + no newer: backlog Qwen3 at/above known max
s = build_status([{"name": "Qwen3-32B", "version": "3.0"}])
expect(s["qwen_found"] is True, "Qwen3 not found")
expect(s["has_newer_release"] is False and s["newer_releases"] == [], f"Qwen3 wrongly has newer: {s['newer_releases']}")

# Not found
s = build_status([{"name": "OtherModel-1B", "version": "1.0"}])
expect(s["qwen_found"] is False and s["has_newer_release"] is False, "non-Qwen wrongly found")
s = build_status([])
expect(s["qwen_found"] is False and s["live_check"] == "UNKNOWN", "empty backlog wrong")

# Found, version in name only, older
s = build_status([{"model": "Qwen2.5-14B-Instruct"}])
expect(s["qwen_found"] and s["has_newer_release"], "name-only Qwen2.5 version not compared")

# Dict-wrapped snapshot + CLI writes dated file
with tempfile.TemporaryDirectory() as tmp:
    backlog = Path(tmp) / "backlog_notes.json"
    backlog.write_text(json.dumps({"entries": [{"name": "Qwen2.5-7B-Instruct", "version": "2.5"}]}), encoding="utf-8")
    out = Path(tmp) / "status-2026-12-04.json"
    status, written = write_status(str(backlog), str(out))
    expect(written == out and out.exists(), "dated status file not written")
    on_disk = json.loads(out.read_text(encoding="utf-8"))
    expect(on_disk["qwen_found"] is True and on_disk["has_newer_release"] is True, "on-disk status wrong")
    rc = main(["check.py", str(backlog), str(out)])
    expect(rc == 0, f"CLI exit {rc} != 0")
    expect(main(["check.py", "a", "b", "c"]) == 2, "CLI too many args must exit 2")

# --- make_dataset.py: CSV rows ---
entries = [
    {"name": "Qwen2.5-7B-Instruct", "version": "2.5"},  # Qwen found, version present
    {"name": "OtherModel-1B", "version": "1.0"},  # Qwen not found
    {"name": "Qwen model (version unspecified)"},  # Qwen found, no version
]
rows = build_rows(entries)
expect(len(rows) == 3, f"expected 3 CSV rows, got {len(rows)}")
expect(rows[0]["qwen_found"] == "true", "row 0 should be qwen_found=true")
expect("2.5" in rows[0]["versions_found"], f"row 0 versions should contain 2.5: {rows[0]}")
expect(rows[0]["entry_text"] == "Qwen2.5-7B-Instruct", f"row 0 entry_text wrong: {rows[0]}")
expect(rows[1]["qwen_found"] == "false", "row 1 should be qwen_found=false")
expect("1.0" in rows[1]["versions_found"], f"row 1 versions should contain 1.0: {rows[1]}")
expect(rows[2]["qwen_found"] == "true", "row 2 (no-version) should be qwen_found=true")
expect(rows[2]["versions_found"] == "", f"row 2 (no-version) versions_found must be empty: {rows[2]}")
expect(versions_found(entries[2]) == [], "versions_found helper must be [] for no-version entry")
expect(entry_text(entries[2]) == "Qwen model (version unspecified)", "entry_text wrong for no-version entry")

# render_csv: header + round-trip through csv reader
text = render_csv(entries)
parsed = list(csv.DictReader(io.StringIO(text)))
expect(list(csv.DictReader(io.StringIO(text)).fieldnames) == FIELDS, "CSV header must be FIELDS")
expect(len(parsed) == 3, f"rendered CSV should have 3 rows, got {len(parsed)}")
expect(parsed[0]["qwen_found"] == "true" and parsed[1]["qwen_found"] == "false", "rendered CSV qwen_found wrong")
expect(parsed[2]["qwen_found"] == "true" and parsed[2]["versions_found"] == "", "rendered CSV no-version row wrong")

# write_csv to disk from a local snapshot, then re-read the CSV
with tempfile.TemporaryDirectory() as tmp:
    backlog = Path(tmp) / "backlog_notes.json"
    backlog.write_text(json.dumps({"entries": entries}), encoding="utf-8")
    out = Path(tmp) / "backlog_inventory.csv"
    rows2, written2 = write_csv(str(backlog), str(out))
    expect(written2 == out and out.exists() and len(rows2) == 3, "backlog_inventory.csv not written correctly")
    with out.open(newline="", encoding="utf-8") as fh:
        disk_rows = list(csv.DictReader(fh))
    expect([r["qwen_found"] for r in disk_rows] == ["true", "false", "true"], f"on-disk CSV qwen_found wrong: {disk_rows}")
    expect(disk_rows[2]["versions_found"] == "", "on-disk CSV no-version row must have empty versions_found")

# Empty snapshot still writes a header-only CSV
line_count = len(render_csv([]).strip().splitlines())
expect(line_count == 1, f"empty snapshot CSV should be header-only, got {line_count} lines")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
