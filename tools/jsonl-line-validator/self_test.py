#!/usr/bin/env python3
"""Self-test for jsonl_line_validator.py.

Run alone in this folder:  python3 self_test.py
Uses only the bundled fixture and temporary files it creates itself.
Exits 0 only when every check passes.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "jsonl_line_validator.py"
FIXTURE = HERE / "fixtures" / "sample.jsonl"

failures = []


def check(name, condition, detail=""):
    if condition:
        print(f"ok: {name}")
    else:
        print(f"FAIL: {name} {detail}")
        failures.append(name)


def run_tool(args, cwd):
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        cwd=str(cwd), capture_output=True, text=True,
    )


def read_report(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    check("tool exists", TOOL.is_file())
    check("fixture exists", FIXTURE.is_file())
    if not (TOOL.is_file() and FIXTURE.is_file()):
        return 1

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        # 1. Bundled fixture: mixed valid / blank / invalid -> exit 1.
        report = tmp / "fixture_report.json"
        proc = run_tool([str(FIXTURE), "--report", str(report)], tmp)
        check("fixture exit code is 1", proc.returncode == 1, f"got {proc.returncode}: {proc.stderr}")
        data = read_report(report)
        check("fixture total", data["total"] == 3, str(data))
        check("fixture valid", data["valid"] == 2, str(data))
        check("fixture invalid", data["invalid"] == 1, str(data))
        check("fixture blank_lines", data["blank_lines"] == 1, str(data))
        check("fixture error count", len(data["errors"]) == 1, str(data))
        if data["errors"]:
            check("fixture error line", data["errors"][0]["line"] == 4, str(data["errors"]))
            check("fixture error has text", data["errors"][0]["text"] == "{not json}", str(data["errors"]))
            check("fixture error has message", bool(data["errors"][0]["error"]), str(data["errors"]))

        # 2. All-valid input -> exit 0, no errors.
        valid_file = tmp / "valid.jsonl"
        valid_file.write_text('{"a": 1}\n[1, 2, 3]\n"hello"\n42\n', encoding="utf-8")
        report = tmp / "valid_report.json"
        proc = run_tool([str(valid_file), "--report", str(report)], tmp)
        check("valid exit code is 0", proc.returncode == 0, f"got {proc.returncode}: {proc.stderr}")
        data = read_report(report)
        check("valid counts", (data["total"], data["valid"], data["invalid"]) == (4, 4, 0), str(data))
        check("valid errors empty", data["errors"] == [], str(data))

        # 3. Blank lines are skipped, not errors -> exit 0.
        blank_file = tmp / "blank.jsonl"
        blank_file.write_text('\n{"a": 1}\n   \n\t\n{"b": 2}\n\n', encoding="utf-8")
        report = tmp / "blank_report.json"
        proc = run_tool([str(blank_file), "--report", str(report)], tmp)
        check("blank exit code is 0", proc.returncode == 0, f"got {proc.returncode}: {proc.stderr}")
        data = read_report(report)
        check("blank total counts non-empty only", data["total"] == 2, str(data))
        check("blank_lines counted", data["blank_lines"] == 4, str(data))
        check("blank invalid is 0", data["invalid"] == 0, str(data))

        # 4. Only blank lines -> exit 0, total 0.
        only_blank = tmp / "only_blank.jsonl"
        only_blank.write_text('\n\n   \n', encoding="utf-8")
        report = tmp / "only_blank_report.json"
        proc = run_tool([str(only_blank), "--report", str(report)], tmp)
        check("only-blank exit code is 0", proc.returncode == 0, f"got {proc.returncode}: {proc.stderr}")
        data = read_report(report)
        check("only-blank counts", (data["total"], data["valid"], data["invalid"], data["blank_lines"]) == (0, 0, 0, 3), str(data))

        # 5. Multiple invalid lines -> exit 1, each error recorded with its line.
        bad_file = tmp / "bad.jsonl"
        bad_file.write_text('oops\n{"ok": true}\n[unclosed\n', encoding="utf-8")
        report = tmp / "bad_report.json"
        proc = run_tool([str(bad_file), "--report", str(report)], tmp)
        check("bad exit code is 1", proc.returncode == 1, f"got {proc.returncode}: {proc.stderr}")
        data = read_report(report)
        check("bad counts", (data["total"], data["valid"], data["invalid"]) == (3, 1, 2), str(data))
        check("bad error lines", [e["line"] for e in data["errors"]] == [1, 3], str(data["errors"]))

        # 6. Missing input -> exit 2, no report written.
        report = tmp / "missing_report.json"
        proc = run_tool([str(tmp / "does_not_exist.jsonl"), "--report", str(report)], tmp)
        check("missing exit code is 2", proc.returncode == 2, f"got {proc.returncode}")
        check("missing message on stderr", "not found" in proc.stderr, proc.stderr)
        check("missing writes no report", not report.exists())

    if failures:
        print(f"{len(failures)} check(s) failed")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
