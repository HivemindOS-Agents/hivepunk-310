#!/usr/bin/env python3
"""Self-test for trailing_space_check.py. Run: python3 self_test.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "trailing_space_check.py"


def run_case(tmp, name, content, want_exit, want_trailing, want_ok):
    tmp = Path(tmp)
    inp = tmp / (name + ".txt")
    out = tmp / (name + ".json")
    if content is not None:
        inp.write_text(content, encoding="utf-8")
    # content=None means do not create the input (missing case)
    proc = subprocess.run(
        [sys.executable, str(TOOL), "--input", str(inp), "--out", str(out)],
        capture_output=True, text=True,
    )
    assert proc.returncode == want_exit, (name, proc.returncode, proc.stderr)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload == {"ok": want_ok, "trailing_lines": want_trailing}, (name, payload)
    print(f"PASS {name}: exit={proc.returncode} {payload}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        run_case(tmp, "trailing", "clean\nbad \nworse\t\n", 0, 2, False)
        run_case(tmp, "none", "clean\nfine\n", 0, 0, True)
        run_case(tmp, "empty", "", 0, 0, True)
        run_case(tmp, "partial", "clean\nend ", 0, 1, False)
        run_case(tmp, "missing", None, 2, 0, False)
    print("All self-test checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
