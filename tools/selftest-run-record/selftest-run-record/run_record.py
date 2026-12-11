#!/usr/bin/env python3
# run_record.py - run a self-test script and write its exact output to SELFTEST_OUTPUT.md.
# Stdlib only, offline. Nothing printed by the tested script is executed; it is data.
#
# Exit codes: 0 = tested script exited 0, 1 = tested script exited non-zero,
#             2 = usage error (bad argument, missing/unreadable test script, unwritable output).
import argparse, datetime, hashlib, json, subprocess, sys
from pathlib import Path

class UsageError(Exception):
    pass


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def run_test(test, cwd):
    """Run `python3 <test>` with no extra arguments. Returns (code, stdout, stderr)."""
    proc = subprocess.run(
        [sys.executable, str(Path(test).name)],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=600,
    )
    return proc.returncode, proc.stdout, proc.stderr


def fence(block, lang="text"):
    """A Markdown fenced block, built without literal backticks in source."""
    ticks = "`" * 3
    body = block if block.endswith("\n") or block == "" else block + "\n"
    return ticks + (lang or "") + "\n" + body + ticks + "\n"


def render(test_name, cwd_name, cmdline, code, out, err, started, finished, test_sha):
    passed = code == 0
    lines = []
    lines.append("# Self-test record: %s" % test_name)
    lines.append("")
    lines.append("Written by run_record.py from a local, offline run.")
    lines.append("")
    lines.append("- Result: %s" % ("**passed**" if passed else "**failed** (exit %d)" % code))
    lines.append("- Exit code: %d" % code)
    lines.append("- Started (UTC): %s" % started)
    lines.append("- Finished (UTC): %s" % finished)
    lines.append("- Command line: %s" % fence_inline(cmdline))
    lines.append("- Working folder: %s" % fence_inline(cwd_name))
    if test_sha:
        lines.append("- Test script sha256: %s" % test_sha)
    else:
        lines.append("- Test script sha256: UNKNOWN (file unreadable before run)")
    lines.append("")
    lines.append("## stdout")
    lines.append("")
    lines.append(fence(out))
    lines.append("## stderr")
    lines.append("")
    lines.append(fence(err))
    return "\n".join(lines)


def fence_inline(text):
    tick = "`"
    if tick in text:
        return text
    return tick + text + tick


def parse_result(text):
    """Read back the record this tool wrote. Data only, never executed."""
    rec = {"exit": None, "started": None, "finished": None, "command": None, "stdout": "", "stderr": ""}
    section = None
    buf = []
    in_fence = False
    for line in text.splitlines():
        if line.startswith("`" * 3):
            if in_fence:
                if section == "stdout":
                    rec["stdout"] = "\n".join(buf) + ("\n" if buf else "")
                elif section == "stderr":
                    rec["stderr"] = "\n".join(buf) + ("\n" if buf else "")
                buf = []
                section = None
            in_fence = not in_fence
            continue
        if in_fence:
            buf.append(line)
            continue
        if line.startswith("## stdout"):
            section = "stdout"
        elif line.startswith("## stderr"):
            section = "stderr"
        elif line.startswith("- Exit code: "):
            try:
                rec["exit"] = int(line.split(":", 1)[1].strip())
            except ValueError:
                rec["exit"] = None
        elif line.startswith("- Started (UTC): "):
            rec["started"] = line.split(":", 1)[1].strip()
        elif line.startswith("- Finished (UTC): "):
            rec["finished"] = line.split(":", 1)[1].strip()
        elif line.startswith("- Command line: "):
            rec["command"] = line.split(":", 1)[1].strip().strip("`")
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a self-test script offline and record its exact output in SELFTEST_OUTPUT.md.")
    ap.add_argument("--test", default="self_test.py", help="test script to run (default self_test.py)")
    ap.add_argument("--cd", default=None, help="folder to run it in (default: the script's folder)")
    ap.add_argument("--out", default=None, help="record path (default: SELFTEST_OUTPUT.md beside the test)")
    ap.add_argument("--json-out", default=None, help="optional machine-readable copy of the record")
    args = ap.parse_args(argv)

    try:
        test = Path(args.test)
        if not test.is_file():
            raise UsageError("test script not found: %s" % test)
        cwd = Path(args.cd) if args.cd else (test.parent if str(test.parent) not in ("", ".") else Path("."))
        if not cwd.is_dir():
            raise UsageError("working folder not found: %s" % cwd)
        out_path = Path(args.out) if args.out else cwd / "SELFTEST_OUTPUT.md"
        test_sha = sha256_file(test)
        started = utc_now()
        try:
            code, out, err = run_test(test.name if cwd == test.parent or cwd == Path(".") else test, cwd)
        except OSError as e:
            raise UsageError("cannot run %s: %s" % (test, e))
        finished = utc_now()
        cmdline = "%s %s" % (Path(sys.executable).name, test)
        doc = render(test.name, str(cwd), cmdline, code, out, err, started, finished, test_sha)
        try:
            if str(out_path.parent) not in ("", "."):
                out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(doc, encoding="utf-8")
        except OSError as e:
            raise UsageError("cannot write %s: %s" % (out_path, e))
        if args.json_out:
            rec = parse_result(doc)
            rec.update({"test": str(test), "passed": code == 0, "test_sha256": test_sha,
                        "record": str(out_path), "ok": code == 0})
            try:
                Path(args.json_out).write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
            except OSError as e:
                raise UsageError("cannot write --json-out %s: %s" % (args.json_out, e))
        return 0 if code == 0 else 1
    except UsageError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
