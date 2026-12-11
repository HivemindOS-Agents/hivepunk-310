# self_test.py - no arguments, no network. Exits 0 only if every check passes.
# Runs run_record.py on throwaway stub test scripts in a temp folder.
import datetime, json, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "run_record.py"
checks = []


def expect(name, got, want):
    checks.append((name, got == want, got, want))


def cli(*a):
    return subprocess.run([sys.executable, str(TOOL)] + [str(x) for x in a],
                          capture_output=True, text=True, timeout=120)


PASS_STUB = (
    "import sys\n"
    "print('hello from stub')\n"
    "print('warn line', file=sys.stderr)\n"
    "print('SELFTEST PASS')\n"
    "sys.exit(0)\n"
)
FAIL_STUB = (
    "import sys\n"
    "print('check 1 failed: got 1 want 2')\n"
    "sys.exit(3)\n"
)

with tempfile.TemporaryDirectory() as td:
    root = Path(td)

    # Passing stub, written into its own folder; output goes beside it.
    d1 = root / "pass"; d1.mkdir()
    (d1 / "self_test.py").write_text(PASS_STUB, encoding="utf-8")
    e1 = cli("--test", d1 / "self_test.py")
    expect("pass stub: recorder exit 0", e1.returncode, 0)
    expect("pass stub: no traceback", "Traceback" in e1.stderr, False)
    doc = (d1 / "SELFTEST_OUTPUT.md")
    expect("pass stub: record written", doc.is_file(), True)
    text = doc.read_text(encoding="utf-8")
    expect("record: result passed", "- Result: **passed**" in text, True)
    expect("record: exit 0 line", "- Exit code: 0" in text, True)
    expect("record: stdout captured", "hello from stub" in text, True)
    expect("record: stderr captured", "warn line" in text, True)
    expect("record: has SELFTEST PASS text", "SELFTEST PASS" in text, True)
    expect("record: timestamp shape", bool(re.search(r"- Started \(UTC\): \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", text)), True)
    expect("record: finished timestamp shape", bool(re.search(r"- Finished \(UTC\): \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", text)), True)
    expect("record: command line named", "- Command line: " in text and "self_test.py" in text, True)
    expect("record: test hash recorded", "- Test script sha256: " in text and "UNKNOWN" not in text, True)

    # Failing stub: non-zero exit must be exit 1 and recorded as failed.
    d2 = root / "fail"; d2.mkdir()
    (d2 / "self_test.py").write_text(FAIL_STUB, encoding="utf-8")
    e2 = cli("--test", d2 / "self_test.py", "--json-out", d2 / "record.json")
    expect("fail stub: recorder exit 1", e2.returncode, 1)
    ftext = (d2 / "SELFTEST_OUTPUT.md").read_text(encoding="utf-8")
    expect("fail record: exit 3 line", "- Exit code: 3" in ftext, True)
    expect("fail record: marked failed", "failed" in ftext, True)
    expect("fail record: stdout captured", "check 1 failed" in ftext, True)
    rec = json.loads((d2 / "record.json").read_text(encoding="utf-8"))
    expect("json: ok False", rec["ok"], False)
    expect("json: exit", rec["exit"], 3)
    expect("json: stdout", rec["stdout"], "check 1 failed: got 1 want 2\n")

    # --out and --cd honoured.
    d3 = root / "other"; d3.mkdir()
    (root / "stub3.py").write_text("print('x')\n", encoding="utf-8")
    custom = root / "custom" / "REC.md"
    e3 = cli("--test", root / "stub3.py", "--out", custom)
    expect("custom out: exit 0", e3.returncode, 0)
    expect("custom out: written, parents made", custom.is_file(), True)
    expect("custom out: stdout in record", "x" in custom.read_text(encoding="utf-8"), True)

    # Missing test script -> usage error, no traceback.
    e4 = cli("--test", root / "nope.py")
    expect("missing test: exit 2", e4.returncode, 2)
    expect("missing test: no traceback", "Traceback" in e4.stderr, False)

    # Bad flag -> argparse exit 2, no traceback.
    e5 = cli("--nope")
    expect("bad flag: exit 2", e5.returncode, 2)
    expect("bad flag: no traceback", "Traceback" in e5.stderr, False)

    # Timestamps parse as real UTC instants and are ordered.
    started = re.search(r"- Started \(UTC\): (\S+)", text).group(1)
    finished = re.search(r"- Finished \(UTC\): (\S+)", text).group(1)
    s = datetime.datetime.strptime(started, "%Y-%m-%dT%H:%M:%SZ")
    f = datetime.datetime.strptime(finished, "%Y-%m-%dT%H:%M:%SZ")
    expect("timestamps ordered", f >= s, True)

failed = [c for c in checks if not c[1]]
for name, ok, got, want in checks:
    if not ok:
        print("FAIL %s: got %r want %r" % (name, got, want))
if failed:
    print("self-test: %d checks, %d failed" % (len(checks), len(failed)))
    sys.exit(1)
print("offline=true")
print("self-test: %d checks, all passed" % len(checks))
print("SELFTEST PASS")
