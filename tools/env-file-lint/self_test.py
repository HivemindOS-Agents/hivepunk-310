#!/usr/bin/env python3
"""Self-test for env_file_lint.py. Run alone: python3 self_test.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "env_file_lint.py"


def run(inp, out):
    return subprocess.run(
        [sys.executable, str(TOOL), "--input", str(inp), "--out", str(out)],
        capture_output=True, text=True)


def main():
    failures = []
    def check(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            failures.append(name)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # clean
        src = td / "clean.env"; src.write_text("# comment\n\nFOO=1\nBAR=two\nexport BAZ=3\n")
        out = td / "clean.json"; r = run(src, out)
        rep = json.loads(out.read_text())
        check("clean exit 0", r.returncode == 0)
        check("clean report", rep == {"ok": True, "total": 3, "issues": []})
        # duplicate
        src = td / "dup.env"; src.write_text("A=1\nB=2\nA=3\n")
        out = td / "dup.json"; r = run(src, out)
        rep = json.loads(out.read_text())
        check("duplicate exit 1", r.returncode == 1)
        check("duplicate report", rep["ok"] is False and rep["total"] == 3
              and len(rep["issues"]) == 1
              and rep["issues"][0]["type"] == "duplicate_key"
              and rep["issues"][0]["line"] == 3)
        # missing '='
        src = td / "noeq.env"; src.write_text("GOOD=1\nBADLINE\n")
        out = td / "noeq.json"; r = run(src, out)
        rep = json.loads(out.read_text())
        check("missing-equals exit 1", r.returncode == 1)
        check("missing-equals report", rep["ok"] is False and rep["total"] == 2
              and len(rep["issues"]) == 1
              and rep["issues"][0]["type"] == "missing_equals"
              and rep["issues"][0]["line"] == 2)
        # missing file
        out = td / "missing.json"; r = run(td / "nope.env", out)
        rep = json.loads(out.read_text())
        check("missing-file exit 2", r.returncode == 2)
        check("missing-file report", rep["ok"] is False and rep["total"] == 0
              and rep["issues"][0]["type"] == "missing_file")
    if failures:
        print("%d check(s) failed" % len(failures))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
