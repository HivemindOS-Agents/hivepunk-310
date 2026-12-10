# self_test.py - no arguments, no network. Exits 0 only if every check passes.
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as chk

checks = []


def expect(name, got, want):
    checks.append((name, got == want, got, want))


def make(rows):
    text = "".join("%s %s: %s\n" % ("PASS" if p else "FAIL", n, r) for n, p, r in rows)
    passed = sum(1 for _, p, _ in rows if p)
    report = {
        "ok": all(p for _, p, _ in rows) and bool(rows),
        "package_dir": "pkg", "raw_list": "raw.json",
        "counts": {"checks": len(rows), "passed": passed, "failed": len(rows) - passed},
        "checks": [{"name": n, "status": "PASS" if p else "FAIL",
                    "passed": p, "reason": r} for n, p, r in rows],
    }
    return text, report


def cli(td, label, rows, report=None, text=None, exit_code=None, raw_json=None):
    jp = Path(td) / (label + ".json")
    tp = Path(td) / (label + ".txt")
    jp.write_text(raw_json if raw_json is not None else json.dumps(report if report is not None else make(rows)[1]), encoding="utf-8")
    tp.write_text(text if text is not None else make(rows)[0], encoding="utf-8")
    cmd = [sys.executable, str(HERE / "check.py"), str(jp), str(tp)]
    if exit_code is not None:
        cmd += ["--exit-code", str(exit_code)]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60)


PASS_ROWS = [
    ("manifest", True, "manifest OK (3 files: sha256 + bytes)"),
    ("inventory-json", True, "inventory.json OK (3 rows, sorted, unique, typed)"),
    ("csv-vs-json", True, "csv rows OK (3 rows equal inventory.json)"),
    ("readme-rows", True, "README card OK (Rows: 3 == csv rows)"),
    ("raw-list", True, "raw list OK (4 entries, raw mcp-server count 3, csv ids present+tagged)"),
]
# One mutated failure per known class: (label, failing check, reason)
FAILURES = [
    ("manifest_hash", "manifest", "manifest sha256 mismatch for inventory.csv: got 00 want 11"),
    ("manifest_bytes", "manifest", "manifest bytes mismatch for README.md: got 10 want 11"),
    ("json_dup", "inventory-json", "inventory.json duplicate ids: ['a/mcp-one']"),
    ("json_untagged", "inventory-json", "inventory.json rows missing mcp-server tag: ['a/mcp-one']"),
    ("json_unsorted", "inventory-json", "inventory.json spaces not sorted by id"),
    ("json_count", "inventory-json", "inventory.json count 4 != len(spaces) 3"),
    ("json_float", "inventory-json", "inventory.json spaces[0].likes is not an int"),
    ("csv_mismatch", "csv-vs-json", "csv/json id mismatch: only in csv ['x/y'] only in json []"),
    ("csv_order", "csv-vs-json", "csv ids are not in the same order as inventory.json"),
    ("card_count", "readme-rows", "README card Rows: 99 != csv rows 3"),
    ("card_missing", "readme-rows", "README card has no readable 'Rows: N' line"),
    ("raw_dup", "raw-list", "raw list has duplicate ids: ['b/mcp-two']"),
    ("raw_missing", "raw-list", "csv ids absent from raw list: ['carol/mcp-three']"),
    ("raw_untagged", "raw-list", "csv ids in raw list but without mcp-server tag: ['bob/mcp-two']"),
]

with tempfile.TemporaryDirectory() as td:
    # Passing fixture: in-process and via CLI, exit 0 agrees.
    text, report = make(PASS_ROWS)
    expect("pass compare clean", chk.compare(chk.parse_text(text), report, 0), [])
    exe = cli(td, "pass", PASS_ROWS, exit_code=0)
    expect("pass cli exit 0", exe.returncode, 0)
    expect("pass cli PASS line", exe.stdout.startswith("PASS json matches text (5 checks, ok=True)"), True)

    # Each mutated failure: JSON mirrors text, ok=False, implied exit 1.
    for label, name, reason in FAILURES:
        rows = [(n, p if n != name else False, r if n != name else reason) for n, p, r in PASS_ROWS]
        t, rep = make(rows)
        expect(label + " compare clean", chk.compare(chk.parse_text(t), rep, 1), [])
        expect(label + " ok flag", rep["ok"], False)
        expect(label + " counts", rep["counts"], {"checks": 5, "passed": 4, "failed": 1})
        exe = cli(td, label, rows, exit_code=1)
        expect(label + " cli exit 0", exe.returncode, 0)

    # Mismatches must be caught: reason, status, counts, ok, wrong exit.
    t, rep = make(PASS_ROWS)
    bad = json.loads(json.dumps(rep)); bad["checks"][0]["reason"] = "tampered"
    expect("reason mismatch caught", any("reason" in e for e in chk.compare(chk.parse_text(t), bad, 0)), True)
    bad = json.loads(json.dumps(rep)); bad["checks"][1]["status"] = "FAIL"; bad["checks"][1]["passed"] = False
    expect("status mismatch caught", chk.compare(chk.parse_text(t), bad, 0) != [], True)
    bad = json.loads(json.dumps(rep)); bad["counts"]["passed"] = 99
    expect("counts mismatch caught", any("counts" in e for e in chk.compare(chk.parse_text(t), bad, 0)), True)
    bad = json.loads(json.dumps(rep)); bad["ok"] = False
    expect("ok mismatch caught", any("ok:" in e for e in chk.compare(chk.parse_text(t), bad, 0)), True)
    expect("wrong exit caught", chk.compare(chk.parse_text(t), rep, 1) != [], True)
    expect("order mismatch caught", chk.compare(chk.parse_text(t), dict(rep, checks=list(reversed(rep["checks"]))), 0) != [], True)
    exe = cli(td, "tampered", PASS_ROWS, exit_code=1)
    expect("tampered cli exit 1", exe.returncode, 1)

    # Usage errors -> exit 2: bad JSON, unparseable text, missing file.
    exe = cli(td, "badjson", PASS_ROWS, raw_json="{not json")
    expect("bad json exit 2", exe.returncode, 2)
    exe = cli(td, "badtext", PASS_ROWS, text="hello\n")
    expect("bad text exit 2", exe.returncode, 2)
    exe = subprocess.run([sys.executable, str(HERE / "check.py"), str(Path(td) / "nope.json"), str(Path(td) / "pass.txt")], capture_output=True, text=True, timeout=60)
    expect("missing file exit 2", exe.returncode, 2)
    expect("empty text caught", chk.compare([], rep, 1) != [], True)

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
