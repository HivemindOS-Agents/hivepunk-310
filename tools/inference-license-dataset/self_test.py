# self_test.py - no arguments, no network, temp folders only.
# Exits 0 only if every check passes.
import csv, hashlib, io, json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOOL = HERE / "build.py"
FIXTURE = HERE / "fixture.jsonl"
checks = []
def expect(name, got, want):
    checks.append((name, got == want, got, want))
def cli(*a):
    return subprocess.run([sys.executable, str(TOOL)] + [str(x) for x in a], capture_output=True, text=True, timeout=60)
FIELDS = ["id", "work", "license_label", "source_url", "inference_allowed_in_source", "notes"]
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    out = td / "out"
    p = cli("--fixture", FIXTURE, "--out-dir", out)
    expect("exit 0", p.returncode, 0)
    expect("no traceback", "Traceback" in (p.stdout + p.stderr), False)
    # manifest counts + fields
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    expect("input_count", m["input_count"], 6)
    expect("row_count after dedup", m["row_count"], 5)
    expect("duplicates_removed", m["duplicates_removed"], 1)
    expect("manifest fields", m["fields"], FIELDS)
    expect("manifest files", [f["path"] for f in m["files"]], ["rows.csv", "rows.jsonl"])
    # CSV fields + rows
    text = (out / "rows.csv").read_text(encoding="utf-8")
    parsed = list(csv.DictReader(io.StringIO(text)))
    expect("csv header", text.splitlines()[0], ",".join(FIELDS))
    expect("csv row count", len(parsed), 5)
    expect("csv ids sorted", [r["id"] for r in parsed], ["ex-001", "ex-002", "ex-003", "ex-004", "ex-005"])
    expect("csv keys exact", sorted(parsed[0].keys()), sorted(FIELDS))
    # dedup keeps first occurrence
    beta = [r for r in parsed if r["id"] == "ex-002"][0]
    expect("dedup keeps first work", beta["work"], "Example Model Beta")
    # no invented values: unknown stays unknown, labels verbatim
    gamma = [r for r in parsed if r["id"] == "ex-003"][0]
    expect("unknown passthrough", gamma["inference_allowed_in_source"], "unknown")
    expect("license verbatim", gamma["license_label"], "sample-label-gamma")
    # JSONL matches CSV ids/fields
    rows = [json.loads(l) for l in (out / "rows.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    expect("jsonl count", len(rows), 5)
    expect("jsonl ids", [r["id"] for r in rows], [r["id"] for r in parsed])
    expect("jsonl keys exact", [sorted(r.keys()) for r in rows], [sorted(FIELDS)] * 5)
    # checksum manifest recomputed from actual file bytes
    expect("manifest file entries", sorted(e["path"] for e in m["files"]), ["rows.csv", "rows.jsonl"])
    for e in m["files"]:
        data = (out / e["path"]).read_bytes()
        expect("sha %s" % e["path"], e["sha256"], hashlib.sha256(data).hexdigest())
        expect("size %s" % e["path"], e["size"], len(data))
    chk = {}
    for line in (out / "checksums.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            d, name = line.split("  ", 1)
            chk[name] = d
    expect("checksums paths", sorted(chk), ["rows.csv", "rows.jsonl"])
    for name, d in chk.items():
        expect("checksums sha %s" % name, d, hashlib.sha256((out / name).read_bytes()).hexdigest())
    # determinism: second build identical bytes
    out2 = td / "out2"
    cli("--fixture", FIXTURE, "--out-dir", out2)
    for name in ("rows.csv", "rows.jsonl", "manifest.json", "checksums.txt"):
        expect("deterministic %s" % name, (out2 / name).read_bytes(), (out / name).read_bytes())
    # validation: missing field -> exit 2, no traceback
    bad = td / "bad.jsonl"
    good = json.loads(FIXTURE.read_text(encoding="utf-8").splitlines()[0])
    broken = dict(good); del broken["license_label"]
    bad.write_text(json.dumps(broken) + "\n", encoding="utf-8")
    p = cli("--fixture", bad, "--out-dir", td / "badout")
    expect("missing field exit 2", p.returncode, 2)
    expect("missing field no traceback", "Traceback" in (p.stdout + p.stderr), False)
    # validation: invented-looking inference value rejected
    broken2 = dict(good); broken2["inference_allowed_in_source"] = "yes-definitely"
    bad.write_text(json.dumps(broken2) + "\n", encoding="utf-8")
    p = cli("--fixture", bad, "--out-dir", td / "badout2")
    expect("bad inference exit 2", p.returncode, 2)
    # validation: empty license rejected (nothing invented)
    broken3 = dict(good); broken3["license_label"] = ""
    bad.write_text(json.dumps(broken3) + "\n", encoding="utf-8")
    p = cli("--fixture", bad, "--out-dir", td / "badout3")
    expect("empty license exit 2", p.returncode, 2)
    # usage: missing fixture -> exit 2, no traceback
    p = cli("--fixture", td / "nope.jsonl", "--out-dir", td / "x")
    expect("missing fixture exit 2", p.returncode, 2)
    expect("missing fixture no traceback", "Traceback" in (p.stdout + p.stderr), False)
    p = cli("--bogus")
    expect("bad flag exit 2", p.returncode, 2)
failed = [c for c in checks if not c[1]]
for n, ok, g, w in checks:
    if not ok:
        print("FAIL %s: got %r want %r" % (n, g, w))
if failed:
    print("self-test: %d checks, %d failed" % (len(checks), len(failed)))
    sys.exit(1)
print("offline=true")
print("self-test: %d checks, all passed" % len(checks))
print("SELFTEST PASS")
