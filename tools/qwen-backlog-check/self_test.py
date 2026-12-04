"""Self-test for qwen-backlog-check. Run: python3 self_test.py (offline)."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import build_status, write_status, main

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

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
