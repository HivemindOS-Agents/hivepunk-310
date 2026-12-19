#!/usr/bin/env python3
"""Self-test for json_key_check.py. Run alone: python3 self_test.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL = Path(__file__).resolve().parent / "json_key_check.py"


def run_tool(input_path, out_path, keys):
    return subprocess.run(
        [sys.executable, str(TOOL), "--input", str(input_path),
         "--out", str(out_path), "--keys", keys],
        capture_output=True, text=True,
    )


def check(label, proc, out_path, expected_exit, expected):
    assert proc.returncode == expected_exit, (
        f"{label}: exit {proc.returncode} != {expected_exit}: {proc.stderr}")
    result = json.loads(Path(out_path).read_text(encoding="utf-8"))
    assert result == expected, f"{label}: {result} != {expected}"
    print(f"ok: {label}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # All keys present -> exit 0.
        present = tmp / "present.json"
        present.write_text(json.dumps({"name": "x", "version": 1}), encoding="utf-8")
        out = tmp / "out1.json"
        check("present", run_tool(present, out, "name,version"), out, 0,
              {"ok": True, "missing": []})
        # Some keys missing -> exit 1, missing in requested order.
        missing_in = tmp / "missing.json"
        missing_in.write_text(json.dumps({"name": "x"}), encoding="utf-8")
        out2 = tmp / "out2.json"
        check("missing", run_tool(missing_in, out2, "name,version,license"), out2, 1,
              {"ok": False, "missing": ["version", "license"]})
        # Missing file -> exit 2, all required keys reported missing.
        out3 = tmp / "out3.json"
        check("missing-file", run_tool(tmp / "nope.json", out3, "name,version"), out3, 2,
              {"ok": False, "missing": ["name", "version"]})
    print("all self-test checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
