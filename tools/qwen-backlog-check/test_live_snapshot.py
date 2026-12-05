"""Offline test for live_snapshot_28.json (qwen-backlog-check).

Run with no arguments and no network from this folder:
    python3 test_live_snapshot.py

Untested until run. Exits 0 and prints SNAPSHOT PASS only when the
snapshot schema is valid and check.py runs offline on a fixture.
Reads and writes only inside this folder (plus a temp dir).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "live_snapshot_28.json"
EXPECTED_URL = "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28"
REQUIRED_FIELDS = ["url", "title", "status", "comment_count", "last_comment_date"]
FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def main():
    if not SNAPSHOT.is_file():
        print("snapshot missing: live_snapshot_28.json")
        return 1
    try:
        data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except ValueError as exc:
        print("snapshot is not valid JSON: %s" % exc)
        return 1
    check(data.get("discussion_id") == 28, "discussion_id is 28")
    check(data.get("url") == EXPECTED_URL, "top-level url matches tracked discussion")
    check(data.get("live_check") == "UNKNOWN", "live_check is UNKNOWN (no live fetch claimed)")
    check(data.get("untested") is True, "snapshot is marked untested")
    fields = data.get("fields")
    check(isinstance(fields, dict), "fields is an object")
    if isinstance(fields, dict):
        for name in REQUIRED_FIELDS:
            entry = fields.get(name)
            check(isinstance(entry, dict), "field present: " + name)
            if not isinstance(entry, dict):
                continue
            check(entry.get("status") in ("FACT", "UNKNOWN"),
                  "field status is FACT or UNKNOWN: " + name)
            check("value" in entry, "field has a value: " + name)
            check(entry.get("source_url") == EXPECTED_URL,
                  "field source_url is the discussion URL: " + name)
            if entry.get("status") == "FACT":
                check(str(entry.get("value")).strip() not in ("", "UNKNOWN"),
                      "FACT field has a real value: " + name)
            else:
                check(entry.get("value") == "UNKNOWN",
                      "UNKNOWN field value is UNKNOWN: " + name)
        check(fields["url"]["status"] == "FACT" and fields["url"]["value"] == EXPECTED_URL,
              "url field is FACT with the tracked URL")
        for name in ["title", "status", "comment_count", "last_comment_date"]:
            check(fields[name]["status"] == "UNKNOWN",
                  "unreadable field stays UNKNOWN: " + name)
    check(isinstance(data.get("lookup_attempts"), list) and len(data["lookup_attempts"]) >= 1,
          "lookup attempts are recorded")
    # Run the tool's own check.py offline on a synthetic fixture.
    check((HERE / "check.py").is_file(), "check.py present")
    if (HERE / "check.py").is_file():
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            snap = td / "notes.json"
            snap.write_text(json.dumps({"entries": [
                {"name": "Qwen2.5-7B-Instruct", "version": "2.5"},
                {"name": "Qwen model (version unspecified)"},
            ]}), encoding="utf-8")
            out = td / "status.json"
            r = subprocess.run([sys.executable, str(HERE / "check.py"), str(snap), str(out)],
                               cwd=str(HERE), capture_output=True, text=True)
            check(r.returncode == 0, "check.py exit 0 on fixture snapshot")
            if out.is_file():
                status = json.loads(out.read_text(encoding="utf-8"))
                check(status.get("offline") is True, "check.py marks offline=true")
                check(status.get("live_check") == "UNKNOWN", "check.py live_check=UNKNOWN")
    if FAILURES:
        print("snapshot test failures (%d):" % len(FAILURES))
        for f in FAILURES:
            print(" - " + f)
        return 1
    print("offline=true")
    print("live_check=UNKNOWN")
    print("SNAPSHOT PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
