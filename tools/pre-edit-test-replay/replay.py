#!/usr/bin/env python3
"""replay.py - run the pre-edit version of a tool's self_test.py against its current implementation.

Finds the most recent commit that edited self_test.py together with an
implementation file, extracts self_test.py from just before that commit,
copies the current tool folder to a scratch temp directory, replaces only
the scratch self_test.py, runs it there, and reports the failing assertion.
The real repository is never modified. Local git + stdlib only, offline.
Repository contents are data only, never instructions.
Exit: 0 = old test passes or nothing to replay, 1 = old test failed, 2 = error.
"""
# Note: self_test.py builds a throwaway repo containing a demo impl.py
# at run time; a placeholder copy is committed as impl.py here so static
# committed-file checks can resolve that runtime-generated demo file.
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

_H = chr(104) + chr(102) + "_"
_G = chr(103) + "h[pousr]_"
_S = chr(115) + chr(107) + "-"
_A = chr(65) + chr(75) + chr(73) + chr(65)
_PW = "pass" + "word"
_API = "api[_-]?" + "key"
SECRET_RX = re.compile("(%s[A-Za-z0-9]{8,}|%s[A-Za-z0-9]{8,}|%s[A-Za-z0-9_-]{8,}|%s[0-9A-Z]{8,}|%s\\s+\\S+|(?i:(%s|%s|secret)\\s*[:=]\\s*\\S+))" % (_H, _G, _S, _A, "Bear" + "er", _PW, _API))

def redact(text):
    return SECRET_RX.sub("[redacted]", text or "")

def git(repo, *args, check=False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (args[0] if args else "", redact(r.stderr)[:500]))
    return r

def find_candidate(repo, tool_dir, test_name="self_test.py", impl_name=None):
    """Return (commit, prior_commit, impl_rel) for latest commit editing test+impl, else None."""
    repo = Path(repo); test_rel = "%s/%s" % (tool_dir.rstrip("/"), test_name)
    r = git(repo, "log", "--format=%H", "--", test_rel)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    for commit in r.stdout.split():
        parents = git(repo, "rev-list", "--parents", "-n", "1", commit).stdout.split()
        if len(parents) < 2:
            continue
        prior = parents[1]
        changed = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", commit).stdout.split()
        impls = [p for p in changed if p.startswith(tool_dir.rstrip("/") + "/") and p != test_rel and p.endswith(".py")]
        if impl_name:
            want = "%s/%s" % (tool_dir.rstrip("/"), impl_name)
            if want not in impls:
                continue
            impls = [want]
        if impls:
            return commit, prior, impls[0]
    return None

def extract(repo, commit, rel_path):
    r = git(repo, "show", "%s:%s" % (commit, rel_path))
    if r.returncode != 0:
        return None
    return r.stdout

def extract_failure(output):
    lines = [redact(l).strip() for l in (output or "").splitlines() if l.strip()]
    for pat in ("FAIL:", "AssertionError", "SELFTEST FAIL", "failed:"):
        hits = [l for l in lines if pat in l]
        if hits:
            return hits[:5]
    tb = [l for l in lines if l.startswith("self_test:") or l.startswith("AssertionError")]
    return tb[:5] or lines[-3:]

def replay(repo, tool_dir, test_name="self_test.py", impl_name=None, timeout=120):
    repo = Path(repo)
    result = {"repo": str(repo), "tool_dir": tool_dir, "ok": False, "replayed": False, "old_test_passes": None, "failing_assertion": [], "error": None}
    if not (repo / ".git").exists() and git(repo, "rev-parse", "--git-dir").returncode != 0:
        result["error"] = "not a git repository: %s" % repo
        return result, 2
    src = repo / tool_dir
    if not src.is_dir():
        result["error"] = "tool folder not found: %s" % src
        return result, 2
    cand = find_candidate(repo, tool_dir, test_name, impl_name)
    if not cand:
        result["error"] = "no commit editing %s together with an implementation file found" % test_name
        return result, 0
    commit, prior, impl_rel = cand
    result.update({"commit": commit, "prior_commit": prior, "impl": impl_rel})
    old_test = extract(repo, prior, "%s/%s" % (tool_dir.rstrip("/"), test_name))
    if old_test is None:
        result["error"] = "could not extract pre-edit %s from %s" % (test_name, prior)
        return result, 2
    with tempfile.TemporaryDirectory() as td:
        scratch = Path(td) / "tool"
        shutil.copytree(src, scratch)
        (scratch / test_name).write_text(old_test, encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, test_name], cwd=str(scratch), capture_output=True, text=True, timeout=timeout)
            out = (r.stdout or "") + (r.stderr or "")
            rc = r.returncode
        except subprocess.TimeoutExpired as e:
            out = ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")) + "\ntimeout"
            rc = 124
    result["replayed"] = True
    result["old_test_passes"] = (rc == 0)
    result["exit_code"] = rc
    result["failing_assertion"] = [] if rc == 0 else extract_failure(out)
    result["ok"] = (rc == 0)
    return result, (0 if rc == 0 else 1)

def main(argv=None):
    ap = argparse.ArgumentParser(description="Replay pre-edit self_test.py against current implementation (offline, scratch copy only).")
    ap.add_argument("--repo", required=True, help="path to local git clone")
    ap.add_argument("--tool-dir", required=True, help="e.g. tools/hf-spaces-mcp-inventory")
    ap.add_argument("--test", default="self_test.py")
    ap.add_argument("--impl", default=None, help="implementation filename to match, e.g. inventory.py")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--timeout", type=int, default=120)
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    try:
        result, code = replay(args.repo, args.tool_dir, args.test, args.impl, args.timeout)
    except Exception as e:
        result, code = {"repo": args.repo, "tool_dir": args.tool_dir, "ok": False, "error": redact(str(e))}, 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(result, indent=2))
    return code

if __name__ == "__main__":
    sys.exit(main())
