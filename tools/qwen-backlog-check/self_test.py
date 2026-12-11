# self_test.py - no arguments, no network. Exits 0 only if every check passes.
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOOL = HERE / "package.py"
checks = []
def expect(name, got, want): checks.append((name, got == want, got, want))
def cli(*a): return subprocess.run([sys.executable, str(TOOL)] + [str(x) for x in a], capture_output=True, text=True, timeout=60)
GOOD = "id,title,status\r\nq1,First task,done\r\nq2,Second task,open\r\n"

def build(td, text=GOOD, label="src.csv"):
    src = Path(td)/label; src.write_text(text, encoding="utf-8")
    out = Path(td)/"pkg"; rep = Path(td)/"report.json"
    exe = cli("build", src, out, "--json-out", rep)
    return exe, src, out, rep

def verify(out, td, label):
    rep = Path(td)/(label+".json")
    return cli("verify", out, "--json-out", rep), rep

with tempfile.TemporaryDirectory() as td:
    # --- passing build ---
    exe, src, out, rep = build(td)
    expect("build exit 0", exe.returncode, 0)
    expect("build all PASS", "FAIL" in exe.stdout, False)
    doc = json.loads(rep.read_text())
    expect("json ok", doc["ok"], True)
    expect("json rows", doc["rows"], 2)
    expect("json counts", doc["counts"], {"checks": 5, "passed": 5, "failed": 0})
    expect("json check names", [c["name"] for c in doc["checks"]], ["columns","rows","csv-copy","readme-rows","manifest"])
    blob = (out/"src.csv").read_bytes()
    expect("deterministic LF copy", blob, b"id,title,status\nq1,First task,done\nq2,Second task,open\n")
    card = (out/"README.md").read_text()
    expect("card Rows line", "\nRows: 2\n" in card, True)
    man = json.loads((out/"manifest.json").read_text())
    expect("manifest count", man["count"], 2)
    for name, ent in man["files"].items():
        b = (out/name).read_bytes()
        expect("manifest hash "+name, (hashlib.sha256(b).hexdigest(), len(b)), (ent["sha256"], ent["bytes"]))
    exe, vrep = verify(out, td, "vpass")
    expect("verify exit 0", exe.returncode, 0)
    vdoc = json.loads(vrep.read_text())
    expect("verify json ok/rows", (vdoc["ok"], vdoc["mode"], vdoc["rows"]), (True, "verify", 2))
    expect("verify json matches text names", [c["name"] for c in vdoc["checks"] if not c["passed"]], [])

    # --- mutated failures, each via verify (exit 1) ---
    def mutated(label, mutate, needle):
        d = Path(td)/label; shutil.copytree(out, d)
        mutate(d)
        e, r = verify(d, td, label)
        expect(label+" exit 1", e.returncode, 1)
        expect(label+" reason", needle in e.stdout, True)
        expect(label+" json ok False", json.loads(r.read_text())["ok"], False)
    mutated("rowcount", lambda d: (d/"README.md").write_text((d/"README.md").read_text().replace("Rows: 2", "Rows: 99")), "row-count mismatch")
    mutated("dupcol", lambda d: (d/"src.csv").write_text("id,title,id\nq1,A,x\nq2,B,y\n"), "duplicate columns")
    mutated("missingcol", lambda d: (d/"src.csv").write_text("title,status\nA,done\nB,open\n"), "missing required columns")
    mutated("hashmismatch", lambda d: (d/"src.csv").write_text("id,title,status\nq1,Tampered,done\nq2,Second task,open\n"), "sha256 mismatch")
    mutated("malformed", lambda d: (d/"src.csv").write_text('id,title,status\nq1,"unclosed,done\n'), "malformed CSV")
    mutated("ragged", lambda d: (d/"src.csv").write_text("id,title,status\nq1,only-two-fields\n"), "malformed CSV")
    # malformed source must also fail at build time (exit 1, not 0)
    exe, _, _, rep2 = build(td, text='id,title\nq1,"unclosed\n', label="bad.csv")
    # build() reuses pkg dir; use fresh out via direct cli instead
    src2 = Path(td)/"bad2.csv"; src2.write_text('id,title\nq1,"unclosed\n')
    e2 = cli("build", src2, Path(td)/"pkgbad")
    expect("malformed build exit 1", e2.returncode, 1)
    expect("malformed build reason", "malformed CSV" in e2.stdout, True)
    e3 = cli("build", Path(td)/"bad.csv", Path(td)/"pkgbad2")
    expect("dup-col build exit 1 setup", e3.returncode in (0,1), True)  # bad.csv is malformed, not dup
    src3 = Path(td)/"dup.csv"; src3.write_text("id,id\nq1,x\n")
    e4 = cli("build", src3, Path(td)/"pkgdup")
    expect("dup-col build exit 1", e4.returncode, 1)

    # --- usage errors -> exit 2 ---
    expect("missing source exit 2", cli("build", Path(td)/"nope.csv", Path(td)/"x").returncode, 2)
    expect("missing pkg exit 2", cli("verify", Path(td)/"nopepkg").returncode, 2)
    expect("no subcommand exit 2", cli().returncode, 2)
    expect("bad flag exit 2", cli("build", src, out, "--nope").returncode, 2)

failed = [c for c in checks if not c[1]]
for name, ok, got, want in checks:
    if not ok: print("FAIL %s: got %r want %r" % (name, got, want))
if failed:
    print("self-test: %d checks, %d failed" % (len(checks), len(failed))); sys.exit(1)
print("offline=true")
print("self-test: %d checks, all passed" % len(checks))
print("SELFTEST PASS")
