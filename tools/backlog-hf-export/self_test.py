# self_test.py - no arguments, no network. Exits 0 only if every check passes.
# Runs export.py as a subprocess on throwaway CSVs in a temp folder.
import csv, hashlib, io, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "export.py"
checks = []


def expect(name, got, want):
    checks.append((name, got == want, got, want))


def cli(*a):
    return subprocess.run([sys.executable, str(TOOL)] + [str(x) for x in a],
                          capture_output=True, text=True, timeout=120)


def run_case(root, name, text):
    src = root / (name + ".csv")
    src.write_bytes(text.encode("utf-8"))
    out = root / (name + "_out")
    rep = root / (name + ".json")
    proc = cli(src, out, "--json-out", rep)
    return proc, src, out, rep


GOOD_CRLF = ("id,title,kind,source_url,status,priority,extra_col\r\n"
             "a-1,First,model-card,https://example.invalid/a,open,low,x\r\n"
             "a-2,Second,dataset,,open,high,y\r\n")

with tempfile.TemporaryDirectory() as td:
    root = Path(td)

    # Pass case: CRLF input normalized to LF, exact Rows, FACT/UNKNOWN, sums.
    p, src, out, rep = run_case(root, "good", GOOD_CRLF)
    expect("pass: exit 0", p.returncode, 0)
    expect("pass: no traceback", "Traceback" in p.stderr, False)
    expect("pass: stdout says PASS", "PASS export" in p.stdout, True)
    blob = (out / "backlog_inventory.csv").read_bytes()
    expect("pass: LF only (no CR)", b"\r" in blob, False)
    rows = list(csv.reader(io.StringIO(blob.decode("utf-8"), newline="")))
    expect("pass: header preserved", rows[0],
           ["id", "title", "kind", "source_url", "status", "priority", "extra_col"])
    expect("pass: 2 data rows", len(rows) - 1, 2)
    card = (out / "README.md").read_text(encoding="utf-8")
    expect("pass: exact Rows line", "Rows: 2" in card.splitlines(), True)
    expect("pass: id labelled FACT", "| id | FACT |" in card, True)
    expect("pass: unknown col labelled UNKNOWN", "| extra_col | UNKNOWN |" in card, True)
    expect("pass: title labelled FACT", "| title | FACT |" in card, True)
    sums = (out / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    expect("pass: sums has 2 lines", len(sums), 2)
    for line in sums:
        digest, fname = line.split("  ", 1)
        expect("pass: sums verifies " + fname,
               hashlib.sha256((out / fname).read_bytes()).hexdigest(), digest)
    rec = json.loads(rep.read_text(encoding="utf-8"))
    expect("pass: json ok", rec["ok"], True)
    expect("pass: json rows", rec["rows"], 2)
    expect("pass: json files", rec["files"],
           ["backlog_inventory.csv", "README.md", "SHA256SUMS"])

    # Duplicate id -> exit 1, no bundle written.
    p, src, out, rep = run_case(root, "dup", "id,title\na-1,One\na-1,Two\n")
    expect("duplicate id: exit 1", p.returncode, 1)
    expect("duplicate id: stdout names it", "duplicate id" in p.stdout, True)
    expect("duplicate id: no bundle csv", (out / "backlog_inventory.csv").exists(), False)
    expect("duplicate id: json not ok", json.loads(rep.read_text()) ["ok"], False)

    # Missing id column -> exit 1, no bundle written.
    p, src, out, rep = run_case(root, "noid", "title,status\nOne,open\n")
    expect("missing id: exit 1", p.returncode, 1)
    expect("missing id: stdout names it", "missing required column 'id'" in p.stdout, True)
    expect("missing id: no bundle csv", (out / "backlog_inventory.csv").exists(), False)

    # Ragged row -> exit 1, no bundle written.
    p, src, out, rep = run_case(root, "ragged", "id,title,status\na-1,One,open\na-2,Two\n")
    expect("ragged: exit 1", p.returncode, 1)
    expect("ragged: stdout names it", "ragged" in p.stdout, True)
    expect("ragged: no bundle csv", (out / "backlog_inventory.csv").exists(), False)

    # Blank id -> exit 1.
    p, src, out, rep = run_case(root, "blank", "id,title\na-1,One\n,Two\n")
    expect("blank id: exit 1", p.returncode, 1)
    expect("blank id: no bundle csv", (out / "backlog_inventory.csv").exists(), False)

    # Missing input file -> usage exit 2, JSON still written, no traceback.
    rep2 = root / "missing.json"
    p = cli(root / "nope.csv", root / "missing_out", "--json-out", rep2)
    expect("missing input: exit 2", p.returncode, 2)
    expect("missing input: no traceback", "Traceback" in p.stderr, False)
    expect("missing input: json written", rep2.is_file(), True)
    expect("missing input: json status usage",
           json.loads(rep2.read_text())["status"], "usage")

    # Bad flag -> argparse exit 2, JSON still written, no traceback.
    rep3 = root / "badflag.json"
    p = cli(root / "good.csv", root / "badflag_out", "--nope", "--json-out", rep3)
    expect("bad flag: exit 2", p.returncode, 2)
    expect("bad flag: no traceback", "Traceback" in p.stderr, False)
    expect("bad flag: json written", rep3.is_file(), True)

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
