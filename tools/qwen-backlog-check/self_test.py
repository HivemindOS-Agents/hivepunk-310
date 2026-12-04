"""Self-test for qwen-backlog-check. Run: python3 self_test.py (offline)."""
import csv
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import build_status, write_status, main, load_backlog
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
    {"name": "Qwen2.5-7B-Instruct", "version": "2.5"},
    {"name": "OtherModel-1B", "version": "1.0"},
    {"name": "Qwen model (version unspecified)"},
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

text = render_csv(entries)
parsed = list(csv.DictReader(io.StringIO(text)))
expect(list(csv.DictReader(io.StringIO(text)).fieldnames) == FIELDS, "CSV header must be FIELDS")
expect(len(parsed) == 3, f"rendered CSV should have 3 rows, got {len(parsed)}")
expect(parsed[0]["qwen_found"] == "true" and parsed[1]["qwen_found"] == "false", "rendered CSV qwen_found wrong")
expect(parsed[2]["qwen_found"] == "true" and parsed[2]["versions_found"] == "", "rendered CSV no-version row wrong")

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

line_count = len(render_csv([]).strip().splitlines())
expect(line_count == 1, f"empty snapshot CSV should be header-only, got {line_count} lines")

# --- dataset_manifest.json: fields ---
here = Path(__file__).parent
manifest_path = here / "dataset_manifest.json"
expect(manifest_path.exists(), "dataset_manifest.json missing")
manifest = {}
if manifest_path.exists():
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        fails.append(f"dataset_manifest.json is not valid JSON: {exc}")
expect(manifest.get("dataset_name") == "backlog_inventory.csv", "manifest dataset_name wrong")
expect(manifest.get("opportunity_id") == "opp-310-35", "manifest opportunity_id must be opp-310-35")
expect(manifest.get("ask") == "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28", "manifest ask wrong")
expect(manifest.get("dataset_file") == "backlog_inventory.csv", "manifest dataset_file wrong")
expect(manifest.get("generator") == "make_dataset.py", "manifest generator wrong")
expect(manifest.get("offline") is True, "manifest offline must be true")
expect(manifest.get("live_check") == "UNKNOWN", "manifest live_check must be UNKNOWN")
expect(manifest.get("external_posting") is False, "manifest external_posting must be false")
cols = manifest.get("columns")
expect(isinstance(cols, list) and [c.get("name") for c in cols if isinstance(c, dict)] == FIELDS, f"manifest columns must match CSV FIELDS {FIELDS}: {cols}")
expect(all(isinstance(c, dict) and c.get("description") for c in cols or []), "each manifest column needs a description")
snap = manifest.get("source_snapshot") or {}
expect(isinstance(snap, dict) and bool(snap.get("description")) and "backlog_notes.json" in str(snap), f"manifest source_snapshot must describe local backlog_notes.json: {snap}")
limits = manifest.get("untested_limits")
expect(isinstance(limits, list) and len(limits) >= 2 and all(isinstance(x, str) and x.strip() for x in limits), f"manifest untested_limits must be a non-empty list: {limits}")

# --- DATASET_CARD.md: headings and key lines ---
card_path = here / "DATASET_CARD.md"
expect(card_path.exists(), "DATASET_CARD.md missing")
card = card_path.read_text(encoding="utf-8") if card_path.exists() else ""
for heading in ["# Dataset Card: backlog_inventory.csv", "## Source snapshot", "## Columns", "## Offline and live check", "## Untested limits", "## Regeneration"]:
    expect(heading in card, f"DATASET_CARD.md missing heading: {heading}")
for needle in ["opp-310-35", "backlog_notes.json", "backlog_inventory.csv", "make_dataset.py", "row_id", "entry_text", "qwen_found", "versions_found", "offline=true", "live_check=UNKNOWN", "discussion 28"]:
    expect(needle in card, f"DATASET_CARD.md missing required text: {needle}")
for col in FIELDS:
    expect(col in card, f"DATASET_CARD.md Columns section missing column: {col}")

# --- committed fixture + generated CSV: row-for-row match ---
fixture_path = here / "backlog_notes.json"
committed_csv_path = here / "backlog_inventory.csv"
expect(fixture_path.exists(), "committed backlog_notes.json fixture missing")
expect(committed_csv_path.exists(), "committed backlog_inventory.csv missing")
if fixture_path.exists() and committed_csv_path.exists():
    try:
        fixture_entries = load_backlog(str(fixture_path))
    except (OSError, ValueError) as exc:
        fixture_entries = None
        fails.append(f"committed backlog_notes.json cannot be loaded: {exc}")
    if fixture_entries is not None:
        expect(len(fixture_entries) == 3, f"fixture should have 3 entries, got {len(fixture_entries)}")
        generated_text = render_csv(fixture_entries)
        committed_text = committed_csv_path.read_text(encoding="utf-8")
        expect(committed_text == generated_text, "committed backlog_inventory.csv must match generator output exactly (generated via make_dataset.py from committed backlog_notes.json)")
        committed_rows = list(csv.DictReader(io.StringIO(committed_text)))
        generated_rows = build_rows(fixture_entries)
        expect(len(committed_rows) == len(generated_rows), f"committed CSV row count {len(committed_rows)} != generated {len(generated_rows)}")
        for idx, (c_row, g_row) in enumerate(zip(committed_rows, generated_rows)):
            for field in FIELDS:
                expect(c_row.get(field) == str(g_row[field]), f"row {idx} field {field}: committed {c_row.get(field)!r} != generated {str(g_row[field])!r}")
        expect([r["qwen_found"] for r in committed_rows] == ["true", "false", "true"], "committed CSV qwen_found sequence wrong")
        expect(committed_rows and committed_rows[2]["versions_found"] == "", "committed CSV no-version row must have empty versions_found")
        expect(committed_rows and "2.5" in committed_rows[0]["versions_found"], "committed CSV row 0 must contain version 2.5")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
