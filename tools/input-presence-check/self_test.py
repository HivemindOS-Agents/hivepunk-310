#!/usr/bin/env python3
"""Self-test for input_presence_check.py. Run: python3 self_test.py"""
import json
import os
import subprocess
import sys
import tempfile

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "input_presence_check.py")


def run(manifest, out):
    p = subprocess.run([sys.executable, TOOL, "--manifest", manifest, "--out", out], capture_output=True, text=True)
    with open(out, encoding="utf-8") as f:
        return p.returncode, json.load(f)


def check(name, got, want):
    assert got == want, "FAIL %s: got %r want %r" % (name, got, want)
    print("PASS %s" % name)


def main():
    with tempfile.TemporaryDirectory() as td:
        a = os.path.join(td, "a.txt")
        b = os.path.join(td, "b.txt")
        gone = os.path.join(td, "gone.txt")
        for p in (a, b):
            open(p, "w").write("x\n")
        m = os.path.join(td, "m.txt")
        out = os.path.join(td, "o.json")
        open(m, "w").write(a + "\n\n" + b + "\n")
        check("all-present", run(m, out), (0, {"ok": True, "missing": [], "present": [a, b]}))
        open(m, "w").write(a + "\n" + gone + "\n")
        check("some-missing", run(m, out), (1, {"ok": False, "missing": [gone], "present": [a]}))
        bad = {"ok": False, "missing": [], "present": []}
        check("no-manifest", run(os.path.join(td, "nope.txt"), out), (2, bad))
        check("dir-manifest", run(td, out), (2, bad))
    print("All self-test checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
