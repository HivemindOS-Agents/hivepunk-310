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
    p = cli("build", r / "manifest.json")  # a file, not a folder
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
failed = [c for c in checks if not c[1]]
for n, ok, g, w in checks:
    if not ok: print("FAIL %s: got %r want %r" % (n, g, w))
if failed: print("self-test: %d checks, %d failed" % (len(checks), len(failed))); sys.exit(1)
print("offline=true"); print("self-test: %d checks, all passed" % len(checks)); print("SELFTEST PASS")
