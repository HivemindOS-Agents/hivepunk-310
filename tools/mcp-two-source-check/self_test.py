#!/usr/bin/env python3
"""Self-test: embedded fixtures, runs alone in this folder, no network."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import two_source_check as tsc


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def main():
    check(tsc.normalise_name("Owner/My_Space") == "owner-my-space", "norm slash")
    check(tsc.normalise_name("https://hf.space/Owner/My Space") == "owner-my-space", "norm url")
    check(tsc.normalise_name(" owner--space ") == "owner-space", "norm dash")
    check(tsc.normalise_name("") == "", "norm empty")

    primary = [
        {"name": "Owner/Alpha", "sdk": "gradio", "likes": 10, "downloads": 100, "mcp_endpoint": "https://owner-alpha.hf.space/mcp"},
        {"name": "owner-beta", "sdk": "docker", "likes": 5, "downloads": 50, "mcp_endpoint": "https://owner-beta.hf.space/mcp"},
        {"name": "owner-only", "sdk": "streamlit", "likes": 1, "downloads": 2, "mcp_endpoint": ""},
    ]
    secondary = [
        {"id": "owner/alpha", "sdk": "Gradio", "likes": "10", "downloads": 100, "mcp": "https://owner-alpha.hf.space/mcp/"},
        {"name": "owner_beta", "sdk": "gradio", "likes": 7, "downloads": 50, "mcp_endpoint": "https://other.hf.space/mcp"},
        {"name": "owner-extra", "sdk": "docker", "likes": 0, "downloads": 0, "url": "https://owner-extra.hf.space/mcp"},
    ]
    report = tsc.compare(primary, secondary)
    check(report["summary"]["matched"] == 2, "matched count")
    check(report["only_primary"] == ["owner-only"], "only primary")
    check(report["only_secondary"] == ["owner-extra"], "only secondary")
    fields = sorted(m["field"] for m in report["mismatches"])
    check(fields == ["likes", "mcp_endpoint", "sdk"], "mismatch fields: %r" % fields)
    check(report["summary"]["matched_clean"] == 1, "clean matched")
    check(len(tsc.csv_rows(report)) == 6, "csv rows")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        p_json = td / "primary.json"
        s_csv = td / "secondary.csv"
        p_json.write_text(json.dumps(primary), encoding="utf-8")
        with s_csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["id", "sdk", "likes", "downloads", "mcp"])
            w.writeheader()
            for r in secondary:
                w.writerow({"id": r["id"] if "id" in r else r["name"], "sdk": r["sdk"],
                            "likes": r["likes"], "downloads": r["downloads"], "mcp": r.get("mcp") or r.get("mcp_endpoint") or r.get("url", "")})
        out_json, out_csv = td / "rep.json", td / "rep.csv"
        proc = subprocess.run([sys.executable, str(HERE / "two_source_check.py"), str(p_json), str(s_csv),
                               "--output-json", str(out_json), "--output-csv", str(out_csv)],
                              capture_output=True, text=True, cwd=str(HERE))
        check(proc.returncode == 0, "cli rc: %s %s" % (proc.returncode, proc.stderr))
        data = json.loads(out_json.read_text(encoding="utf-8"))
        check(data["summary"]["matched"] == 2 and data["summary"]["mismatches"] == 3, "cli json")
        rows = list(csv.DictReader(out_csv.open(encoding="utf-8")))
        check(len(rows) == 6, "cli csv rows")
        check({r["status"] for r in rows} == {"matched", "only_primary", "only_secondary"}, "cli csv status")

        miss_json, miss_csv = td / "no.json", td / "no.csv"
        proc = subprocess.run([sys.executable, str(HERE / "two_source_check.py"), str(td / "missing.json"), str(s_csv),
                               "--output-json", str(miss_json), "--output-csv", str(miss_csv)],
                              capture_output=True, text=True, cwd=str(HERE))
        check(proc.returncode == 2, "missing rc")
        check(proc.stderr.strip() != "", "missing stderr")
        check(not miss_json.exists() and not miss_csv.exists(), "missing wrote output")

        # v2: --fail-on-mismatch exits 1 after writing outputs when mismatches exist
        gate_json, gate_csv = td / "gate.json", td / "gate.csv"
        proc = subprocess.run([sys.executable, str(HERE / "two_source_check.py"), str(p_json), str(s_csv),
                               "--output-json", str(gate_json), "--output-csv", str(gate_csv),
                               "--fail-on-mismatch"],
                              capture_output=True, text=True, cwd=str(HERE))
        check(proc.returncode == 1, "gate mismatch rc: %s" % proc.returncode)
        check(gate_json.is_file() and gate_csv.is_file(), "gate wrote outputs")
        check(json.loads(gate_json.read_text(encoding="utf-8"))["summary"]["mismatches"] == 3, "gate json mismatches")

        # v2: --fail-on-mismatch exits 0 when clean (identical single row both sides)
        clean = [{"name": "owner-alpha", "sdk": "gradio", "likes": 3, "downloads": 9, "mcp_endpoint": "https://x.hf.space/mcp"}]
        c1, c2 = td / "c1.json", td / "c2.json"
        c1.write_text(json.dumps(clean), encoding="utf-8")
        c2.write_text(json.dumps(clean), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(HERE / "two_source_check.py"), str(c1), str(c2),
                               "--output-json", str(td / "clean.json"), "--output-csv", str(td / "clean.csv"),
                               "--fail-on-mismatch"],
                              capture_output=True, text=True, cwd=str(HERE))
        check(proc.returncode == 0, "gate clean rc: %s %s" % (proc.returncode, proc.stderr))
        check(json.loads((td / "clean.json").read_text(encoding="utf-8"))["summary"]["mismatches"] == 0, "gate clean mismatches")
    print("self_test: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
