#!/usr/bin/env python3
"""Self-test for line_count_check.py. Run alone: python3 self_test.py"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

import line_count_check

HERE = Path(__file__).resolve().parent


def run_tool(input_path: Path, out_path: Path):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        code = line_count_check.main(["--input", str(input_path), "--out", str(out_path)])
    data = None
    if out_path.exists():
        data = json.loads(out_path.read_text(encoding="utf-8"))
    return code, data, err.getvalue()


def check(name, got, want):
    if got != want:
        print(f"FAIL {name}: got {got!r}, want {want!r}")
        return False
    print(f"PASS {name}: {got!r}")
    return True


def main() -> int:
    ok = True
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        # Multi-line, newline-terminated
        p = td / "multi.txt"
        p.write_bytes(b"one\ntwo\nthree\n")
        code, data, err = run_tool(p, td / "out1.json")
        ok &= check("multi-line exit", code, 0)
        ok &= check("multi-line result", data, {"ok": True, "lines": 3})

        # Final partial line (no trailing newline)
        p2 = td / "partial.txt"
        p2.write_bytes(b"one\ntwo\nthree")
        code, data, err = run_tool(p2, td / "out2.json")
        ok &= check("partial exit", code, 0)
        ok &= check("partial result", data, {"ok": True, "lines": 3})

        # Single partial line
        p3 = td / "single.txt"
        p3.write_bytes(b"only")
        code, data, err = run_tool(p3, td / "out3.json")
        ok &= check("single-partial exit", code, 0)
        ok &= check("single-partial result", data, {"ok": True, "lines": 1})

        # Empty file
        p4 = td / "empty.txt"
        p4.write_bytes(b"")
        code, data, err = run_tool(p4, td / "out4.json")
        ok &= check("empty exit", code, 0)
        ok &= check("empty result", data, {"ok": True, "lines": 0})

        # Missing file
        code, data, err = run_tool(td / "nope.txt", td / "out5.json")
        ok &= check("missing exit", code, 2)
        ok &= check("missing result", data, {"ok": False, "lines": 0})

    print("ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
