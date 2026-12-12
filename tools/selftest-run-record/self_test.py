# self_test.py - no arguments, no network. Exits 0 only if every check passes.
import hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOOL = HERE / "record.py"
PLAN = HERE / "bundle_upload_plan.py"
checks = []
def expect(name, got, want): checks.append((name, got == want, got, want))
def cli(*a, env=None):
    e = dict(os.environ); e.pop("HF_TOKEN", None)
    if env: e.update(env)
    return subprocess.run([sys.executable, str(TOOL)] + [str(x) for x in a], capture_output=True, text=True, timeout=60, env=e)
def plan_cli(*a, env=None):
    e = dict(os.environ); e.pop("HF_TOKEN", None)
    if env: e.update(env)
    return subprocess.run([sys.executable, str(PLAN)] + [str(x) for x in a], capture_output=True, text=True, timeout=60, env=e)
def lines(p): return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]
def make_bundle(root, tamper=False, with_checksums=True):
    b = Path(root); b.mkdir(parents=True, exist_ok=True)
    (b / "data.csv").write_text("id,title\n1,Example\n", encoding="utf-8")
    (b / "README.md").write_text("# Example\n\nRows: 1\n", encoding="utf-8")
    if with_checksums:
        out = []
        for name in ("README.md", "data.csv"):
            data = (b / name).read_bytes()
            if tamper and name == "data.csv": data = data + b"tampered\n"
            out.append("%s  %s" % (hashlib.sha256((b / name).read_bytes()).hexdigest(), name))
        (b / "checksums.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
        if tamper:
            (b / "data.csv").write_bytes((b / "data.csv").read_bytes() + b"tampered\n")
    return b
with tempfile.TemporaryDirectory() as td:
    r = Path(td); out = r / "runs.jsonl"
    good = r / "good.txt"; good.write_text("offline=true\nself-test: 12 checks, all passed\nSELFTEST PASS\n", encoding="utf-8")
    p = cli(good, "--out", out, "--tool", "demo", "--ran-at", "2030-01-01 00:00 UTC", "--run-url", "https://example.invalid/run/1")
    expect("pass: exit 0", p.returncode, 0); expect("pass: no traceback", "Traceback" in p.stderr, False)
    recs = lines(out); expect("pass: 1 record", len(recs), 1)
    expect("pass: status", recs[0]["status"], "PASS"); expect("pass: checks", recs[0]["checks"], 12)
    expect("pass: failed", recs[0]["failed"], 0); expect("pass: offline", recs[0]["offline"], True)
    expect("pass: problems empty", recs[0]["problems"], [])
    expect("pass: tool verbatim", recs[0]["tool"], "demo")
    bad = r / "bad.txt"; bad.write_text("offline=true\nself-test: 12 checks, 3 failed\nSELFTEST FAIL\n", encoding="utf-8")
    p = cli(bad, "--out", out, "--tool", "demo")
    expect("fail record: exit 1", p.returncode, 1); expect("fail record: no traceback", "Traceback" in p.stderr, False)
    recs = lines(out); expect("fail record: 2 records appended", len(recs), 2)
    expect("fail record: status", recs[1]["status"], "FAIL"); expect("fail record: failed", recs[1]["failed"], 3)
    lie = r / "lie.txt"; lie.write_text("offline=true\nself-test: 12 checks, 2 failed\nSELFTEST PASS\n", encoding="utf-8")
    p = cli(lie, "--out", out, "--tool", "demo")
    expect("inconsistent: exit 1", p.returncode, 1)
    recs = lines(out); expect("inconsistent: status FAIL not PASS", recs[2]["status"], "FAIL")
    expect("inconsistent: problem named", any("PASS marker but failed=2" in x for x in recs[2]["problems"]), True)
    off = r / "off.txt"; off.write_text("offline=false\nself-test: 5 checks, all passed\nSELFTEST PASS\n", encoding="utf-8")
    p = cli(off, "--out", out)
    expect("not offline: exit 1", p.returncode, 1); expect("not offline: status FAIL", lines(out)[3]["status"], "FAIL")
    before = len(lines(out))
    p = cli(r / "missing.txt", "--out", out)
    expect("missing input: exit 2", p.returncode, 2); expect("missing input: no traceback", "Traceback" in p.stderr, False)
    expect("missing input: nothing appended", len(lines(out)), before)
    p = cli(good)
    expect("missing --out: exit 2", p.returncode, 2); expect("missing --out: no traceback", "Traceback" in p.stderr, False)
    # --- bundle_upload_plan.py coverage (offline; no upload, no network) ---
    secret = "hf_throwaway_test_secret_DO_NOT_PRINT"
    bundle = make_bundle(r / "bundle")
    p = plan_cli(bundle)
    expect("plan dry-run: exit 0", p.returncode, 0); expect("plan dry-run: no traceback", "Traceback" in p.stderr, False)
    expect("plan dry-run: target repo", "hivepunk-310-42f12b5d/qwen-backlog-inventory" in p.stdout, True)
    expect("plan dry-run: lists checksums", "checksums.txt" in p.stdout, True)
    expect("plan dry-run: lists data", "data.csv" in p.stdout, True)
    expect("plan dry-run: says dry-run", "dry-run" in p.stdout, True)
    nocheck = make_bundle(r / "nocheck", with_checksums=False)
    p = plan_cli(nocheck)
    expect("plan missing checksums: exit 1", p.returncode, 1)
    expect("plan missing checksums: no traceback", "Traceback" in p.stderr, False)
    expect("plan missing checksums: refused", "refusing" in (p.stdout + p.stderr), True)
    tamp = make_bundle(r / "tamp", tamper=True)
    p = plan_cli(tamp)
    expect("plan tampered: exit 1", p.returncode, 1)
    expect("plan tampered: no traceback", "Traceback" in p.stderr, False)
    expect("plan tampered: mismatch named", "digest mismatch" in (p.stdout + p.stderr), True)
    p = plan_cli(bundle, "--execute")
    expect("plan execute no token: exit 2", p.returncode, 2)
    expect("plan execute no token: no traceback", "Traceback" in p.stderr, False)
    p = plan_cli(bundle, env={"HF_TOKEN": secret})
    expect("plan dry-run with token: exit 0", p.returncode, 0)
    expect("plan dry-run: token not in output", secret in (p.stdout + p.stderr), False)
    p = plan_cli(bundle, "--execute", env={"HF_TOKEN": secret})
    expect("plan execute with token: exit 0 (plan only)", p.returncode, 0)
    expect("plan execute: token not in output", secret in (p.stdout + p.stderr), False)
    expect("plan execute: UNTESTED live call noted", "UNTESTED" in p.stdout, True)
    p = plan_cli(r / "no-such-bundle")
    expect("plan missing bundle: exit 2", p.returncode, 2)
    expect("plan missing bundle: no traceback", "Traceback" in p.stderr, False)
    p = plan_cli(bundle, "--bogus-flag")
    expect("plan bad flag: exit 2", p.returncode, 2)
failed = [c for c in checks if not c[1]]
for n, ok, g, w in checks:
    if not ok: print("FAIL %s: got %r want %r" % (n, g, w))
if failed: print("self-test: %d checks, %d failed" % (len(checks), len(failed))); sys.exit(1)
print("offline=true"); print("self-test: %d checks, all passed" % len(checks)); print("SELFTEST PASS")
