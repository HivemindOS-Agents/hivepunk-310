# self_test.py - no arguments, no network. Exits 0 only if every check passes.
import json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOOL = HERE / "summary.py"
checks = []
def expect(name, got, want): checks.append((name, got == want, got, want))
def cli(*a):
    return subprocess.run([sys.executable, str(TOOL)] + [str(x) for x in a], capture_output=True, text=True, timeout=60)
def rec(tool, status, checks_n, failed, problems=None, marker=None, offline=True):
    return {"tool": tool, "status": status, "checks": checks_n, "failed": failed,
            "offline": offline, "marker": marker if marker is not None else status,
            "problems": problems or []}
def write(path, rows):
    Path(path).write_text("".join(((r if isinstance(r, str) else json.dumps(r, sort_keys=True)) + "\n") for r in rows), encoding="utf-8")
with tempfile.TemporaryDirectory() as td:
    r = Path(td)
    # Pass: valid mixed records
    good = r / "runs.jsonl"
    write(good, [rec("demo", "PASS", 12, 0), rec("demo", "FAIL", 12, 3, ["3 failed"]), rec("other", "PASS", 5, 0)])
    p = cli("summary", good)
    expect("pass: exit 0", p.returncode, 0)
    expect("pass: no traceback", "Traceback" in p.stderr, False)
    expect("pass: total line", "total: 3" in p.stdout, True)
    expect("pass: pass line", "pass: 2" in p.stdout, True)
    expect("pass: fail line", "fail: 1" in p.stdout, True)
    expect("pass: demo by tool", "demo: total=2 pass=1 fail=1" in p.stdout, True)
    expect("pass: other by tool", "other: total=1 pass=1 fail=0" in p.stdout, True)
    # json-out on valid file
    jout = r / "summary.json"
    p = cli("summary", good, "--json-out", jout)
    expect("json-out: exit 0", p.returncode, 0)
    data = json.loads(jout.read_text(encoding="utf-8"))
    expect("json-out: total", data["total"], 3)
    expect("json-out: pass", data["pass"], 2)
    expect("json-out: fail", data["fail"], 1)
    expect("json-out: by_tool demo", data["by_tool"]["demo"], {"total": 2, "pass": 1, "fail": 1})
    expect("json-out: no errors", data["errors"], [])
    # Malformed line
    bad = r / "bad.jsonl"
    write(bad, [rec("demo", "PASS", 12, 0), "{not json"])
    p = cli("summary", bad)
    expect("malformed: exit 1", p.returncode, 1)
    expect("malformed: no traceback", "Traceback" in p.stderr, False)
    expect("malformed: line named", "line 2" in p.stderr, True)
    # Inconsistent: PASS marker with failures
    inc = r / "inc.jsonl"
    write(inc, [rec("demo", "PASS", 12, 2)])
    p = cli("summary", inc)
    expect("inconsistent: exit 1", p.returncode, 1)
    expect("inconsistent: no traceback", "Traceback" in p.stderr, False)
    expect("inconsistent: problem named", "failed=2" in p.stderr, True)
    # Inconsistent: failed > checks
    over = r / "over.jsonl"
    write(over, [rec("demo", "FAIL", 2, 5, ["x"])])
    p = cli("summary", over)
    expect("over: exit 1", p.returncode, 1)
    # Missing field
    missf = r / "missf.jsonl"
    write(missf, [{"tool": "demo", "status": "PASS"}])
    p = cli("summary", missf)
    expect("missing field: exit 1", p.returncode, 1)
    # Missing file -> exit 2
    p = cli("summary", r / "nope.jsonl")
    expect("missing file: exit 2", p.returncode, 2)
    expect("missing file: no traceback", "Traceback" in p.stderr, False)
    # Empty file -> valid, zero counts
    empty = r / "empty.jsonl"; empty.write_text("", encoding="utf-8")
    p = cli("summary", empty)
    expect("empty: exit 0", p.returncode, 0)
    expect("empty: total 0", "total: 0" in p.stdout, True)
    expect("empty: none listed", "(none)" in p.stdout, True)
    ej = r / "empty-summary.json"
    p = cli("summary", empty, "--json-out", ej)
    expect("empty json-out: exit 0", p.returncode, 0)
    expect("empty json-out: total", json.loads(ej.read_text(encoding="utf-8"))["total"], 0)
    # Usage errors -> exit 2, no traceback
    p = cli("summary")
    expect("no arg: exit 2", p.returncode, 2)
    expect("no arg: no traceback", "Traceback" in p.stderr, False)
    p = cli()
    expect("no subcommand: exit 2", p.returncode, 2)
    p = cli("summary", good, "--bogus-flag")
    expect("bad flag: exit 2", p.returncode, 2)
    expect("bad flag: no traceback", "Traceback" in p.stderr, False)
failed = [c for c in checks if not c[1]]
for n, ok, g, w in checks:
    if not ok: print("FAIL %s: got %r want %r" % (n, g, w))
if failed: print("self-test: %d checks, %d failed" % (len(checks), len(failed))); sys.exit(1)
print("offline=true"); print("self-test: %d checks, all passed" % len(checks)); print("SELFTEST PASS")
