# self_test.py - no arguments, no network. Exits 0 only if every check passes.
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOOL = HERE / "manifest.py"
checks = []
def expect(name, got, want): checks.append((name, got == want, got, want))
def cli(*a):
    return subprocess.run([sys.executable, str(TOOL)] + [str(x) for x in a], capture_output=True, text=True, timeout=60)
def sha(b): return hashlib.sha256(b).hexdigest()
def make_bundle(root, with_checksums=True, tamper=False, extra_missing=False):
    b = Path(root); (b / "sub").mkdir(parents=True, exist_ok=True)
    (b / "a.txt").write_bytes(b"alpha\n")
    (b / "sub" / "b.csv").write_text("id,x\n1,2\n", encoding="utf-8")
    if with_checksums:
        rows = []
        for rel in ("a.txt", "sub/b.csv"):
            rows.append("%s  %s" % (sha((b / rel).read_bytes()), rel))
        if extra_missing:
            rows.append("%s  ghost.txt" % sha(b"ghost"))
        (b / "checksums.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    if tamper:
        (b / "a.txt").write_bytes(b"alpha tampered\n")
    return b
with tempfile.TemporaryDirectory() as td:
    r = Path(td)
    # Valid bundle with checksums, --out outside bundle
    b = make_bundle(r / "bundle")
    out = r / "manifest.json"
    p = cli("build", b, "--out", out)
    expect("ok: exit 0", p.returncode, 0)
    expect("ok: no traceback", "Traceback" in p.stderr, False)
    data = json.loads(out.read_text(encoding="utf-8"))
    names = [f["path"] for f in data["files"]]
    expect("ok: sorted paths", names, ["a.txt", "checksums.txt", "sub/b.csv"])
    expect("ok: file_count", data["file_count"], 3)
    a = data["files"][0]
    expect("ok: a size", a["size"], 6)
    expect("ok: a sha256", a["sha256"], sha(b"alpha\n"))
    expect("ok: total_bytes", data["total_bytes"], sum(f["size"] for f in data["files"]))
    expect("ok: checksums status", data["checksums"]["status"], "present")
    expect("ok: checksums listed", data["checksums"]["listed"], 2)
    expect("ok: checksums problems", data["checksums"]["problems"], [])
    # Stdout mode (no --out)
    p = cli("build", b)
    expect("stdout: exit 0", p.returncode, 0)
    expect("stdout: parses", json.loads(p.stdout)["file_count"], 3)
    expect("stdout: no traceback", "Traceback" in p.stderr, False)
    # No checksums.txt -> still ok, status absent
    b2 = make_bundle(r / "nocheck", with_checksums=False)
    o2 = r / "m2.json"
    p = cli("build", b2, "--out", o2)
    expect("absent: exit 0", p.returncode, 0)
    d2 = json.loads(o2.read_text(encoding="utf-8"))
    expect("absent: status", d2["checksums"]["status"], "absent")
    expect("absent: paths", [f["path"] for f in d2["files"]], ["a.txt", "sub/b.csv"])
    # Tampered file -> exit 1, manifest still written, mismatch named
    b3 = make_bundle(r / "tamp", tamper=True)
    o3 = r / "m3.json"
    p = cli("build", b3, "--out", o3)
    expect("tamper: exit 1", p.returncode, 1)
    expect("tamper: no traceback", "Traceback" in (p.stderr + p.stdout), False)
    expect("tamper: named", "digest mismatch: a.txt" in p.stderr, True)
    d3 = json.loads(o3.read_text(encoding="utf-8"))
    expect("tamper: status", d3["checksums"]["status"], "mismatch")
    # Checksummed file listed but missing -> exit 1
    b4 = make_bundle(r / "ghost", extra_missing=True)
    p = cli("build", b4, "--out", r / "m4.json")
    expect("ghost: exit 1", p.returncode, 1)
    expect("ghost: named", "ghost.txt" in p.stderr, True)
    # Malformed checksums line -> exit 1
    b5 = make_bundle(r / "badsum")
    (b5 / "checksums.txt").write_text("not a checksum line\n", encoding="utf-8")
    p = cli("build", b5, "--out", r / "m5.json")
    expect("malformed: exit 1", p.returncode, 1)
    expect("malformed: named", "malformed" in p.stderr, True)
    expect("malformed: no traceback", "Traceback" in p.stderr, False)
    # --out inside bundle is excluded from the walk
    b6 = make_bundle(r / "inside", with_checksums=False)
    inside_out = b6 / "MANIFEST.json"
    p = cli("build", b6, "--out", inside_out)
    expect("inside-out: exit 0", p.returncode, 0)
    d6 = json.loads(inside_out.read_text(encoding="utf-8"))
    expect("inside-out: excluded", "MANIFEST.json" in [f["path"] for f in d6["files"]], False)
    # Empty folder -> valid, zero files
    empty = r / "empty"; empty.mkdir()
    oe = r / "me.json"
    p = cli("build", empty, "--out", oe)
    expect("empty: exit 0", p.returncode, 0)
    de = json.loads(oe.read_text(encoding="utf-8"))
    expect("empty: count", de["file_count"], 0)
    expect("empty: bytes", de["total_bytes"], 0)
    # Usage errors -> exit 2, no traceback
    p = cli("build", r / "no-such-folder")
    expect("missing dir: exit 2", p.returncode, 2)
    expect("missing dir: no traceback", "Traceback" in p.stderr, False)
    p = cli("build", r / "manifest.json")
    expect("file not dir: exit 2", p.returncode, 2)
    p = cli("build")
    expect("no arg: exit 2", p.returncode, 2)
    p = cli()
    expect("no subcommand: exit 2", p.returncode, 2)
    p = cli("build", b, "--bogus-flag")
    expect("bad flag: exit 2", p.returncode, 2)
    expect("bad flag: no traceback", "Traceback" in p.stderr, False)
    p = cli("build", b, "--out", r / "no-such-dir" / "m.json")
    expect("unwritable out: exit 2", p.returncode, 2)
    expect("unwritable out: no traceback", "Traceback" in p.stderr, False)
    # --- card mode ---
    bcard = make_bundle(r / "cardbundle")
    card_out = r / "README-card.md"
    p = cli("card", bcard, "--out", card_out)
    expect("card: exit 0", p.returncode, 0)
    expect("card: no traceback", "Traceback" in (p.stderr + p.stdout), False)
    expect("card: file exists", card_out.is_file(), True)
    card = card_out.read_text(encoding="utf-8")
    expect("card: name heading", "# cardbundle" in card, True)
    expect("card: file count", "File count: 3" in card, True)
    expect("card: checksums present", "Checksums: present (2 listed)" in card, True)
    expect("card: front matter", card.startswith("---\nlicense: cc0-1.0\n---"), True)
    expect("card: table header", "| path | size | sha256 |" in card, True)
    expect("card: a row", "| a.txt | 6 | %s |" % sha(b"alpha\n") in card, True)
    expect("card: b row", "| sub/b.csv |" in card, True)
    expect("card: checksums row", "| checksums.txt |" in card, True)
    # Sorted order in table: a.txt before checksums.txt before sub/b.csv
    expect("card: sorted order", card.index("a.txt") < card.index("checksums.txt") < card.index("sub/b.csv"), True)
    expect("card: UNTESTED note", "UNTESTED live upload" in card, True)
    expect("card: owner account", "hivepunk-310-42f12b5d" in card, True)
    # Stdout card (no --out)
    p = cli("card", bcard)
    expect("card stdout: exit 0", p.returncode, 0)
    expect("card stdout: heading", "# cardbundle" in p.stdout, True)
    expect("card stdout: no traceback", "Traceback" in p.stderr, False)
    # Card for bundle without checksums.txt -> exit 0, status absent
    bcard2 = make_bundle(r / "cardnocheck", with_checksums=False)
    co2 = r / "README-card2.md"
    p = cli("card", bcard2, "--out", co2)
    expect("card absent: exit 0", p.returncode, 0)
    expect("card absent: status", "Checksums: absent (0 listed)" in co2.read_text(encoding="utf-8"), True)
    # Card --out inside bundle is excluded from its own table
    bcard3 = make_bundle(r / "cardinside", with_checksums=False)
    co3 = bcard3 / "README.md"
    p = cli("card", bcard3, "--out", co3)
    expect("card inside-out: exit 0", p.returncode, 0)
    expect("card inside-out: excluded", "| README.md |" in co3.read_text(encoding="utf-8"), False)
    expect("card inside-out: still has a.txt", "| a.txt |" in co3.read_text(encoding="utf-8"), True)
    # Tampered bundle -> card mode refuses, writes nothing, exit 1
    btamper = make_bundle(r / "cardtamp", tamper=True)
    ct = r / "README-tamp.md"
    p = cli("card", btamper, "--out", ct)
    expect("card tamper: exit 1", p.returncode, 1)
    expect("card tamper: no file written", ct.exists(), False)
    expect("card tamper: named", "digest mismatch: a.txt" in p.stderr, True)
    expect("card tamper: refusal named", "refusing to write" in p.stderr, True)
    expect("card tamper: no traceback", "Traceback" in (p.stderr + p.stdout), False)
    # Pre-existing out file is left untouched on mismatch refusal
    ct.write_text("sentinel\n", encoding="utf-8")
    p = cli("card", btamper, "--out", ct)
    expect("card tamper2: exit 1", p.returncode, 1)
    expect("card tamper2: file untouched", ct.read_text(encoding="utf-8"), "sentinel\n")
    # Malformed checksums -> card refusal too
    bbad = make_bundle(r / "cardbad")
    (bbad / "checksums.txt").write_text("junk\n", encoding="utf-8")
    cb = r / "README-bad.md"
    p = cli("card", bbad, "--out", cb)
    expect("card malformed: exit 1", p.returncode, 1)
    expect("card malformed: no file", cb.exists(), False)
    # Card usage errors -> exit 2, no traceback
    p = cli("card", r / "no-such-folder", "--out", r / "x.md")
    expect("card missing dir: exit 2", p.returncode, 2)
    expect("card missing dir: no traceback", "Traceback" in p.stderr, False)
    expect("card missing dir: no file", (r / "x.md").exists(), False)
    p = cli("card")
    expect("card no arg: exit 2", p.returncode, 2)
    p = cli("card", bcard, "--bogus-flag")
    expect("card bad flag: exit 2", p.returncode, 2)
    expect("card bad flag: no traceback", "Traceback" in p.stderr, False)
    p = cli("card", bcard, "--out", r / "no-such-dir" / "README.md")
    expect("card unwritable out: exit 2", p.returncode, 2)
    expect("card unwritable out: no traceback", "Traceback" in p.stderr, False)
failed = [c for c in checks if not c[1]]
for n, ok, g, w in checks:
    if not ok: print("FAIL %s: got %r want %r" % (n, g, w))
if failed: print("self-test: %d checks, %d failed" % (len(checks), len(failed))); sys.exit(1)
print("offline=true"); print("self-test: %d checks, all passed" % len(checks)); print("SELFTEST PASS")
