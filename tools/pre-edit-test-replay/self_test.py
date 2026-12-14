#!/usr/bin/env python3
"""self_test.py - offline self-test for replay.py. Run alone in this folder."""
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay  # noqa: E402
checks = 0; failures = []
def check(name, cond):
    global checks; checks += 1
    if not cond:
        failures.append(name); print("FAIL: %s" % name)
def git(repo, *a):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stderr)
    return r
def write(path, text): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text, encoding="utf-8")
def main():
    check("redact secret", "hf_" not in replay.redact("token hf_aaaaaaaaaaaaaaaaaaaa end"))
    check("redact assigned", "hunter2" not in replay.redact("password=hunter2"))
    check("extract failure picks FAIL", replay.extract_failure("ok\nFAIL: old check\n") == ["FAIL: old check"])
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "repo"; tool = repo / "tools" / "demo"; tool.mkdir(parents=True)
        git(repo.parent, "init", "-q", "repo") if False else None
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        git(repo, "config", "user.email", "t@example.org"); git(repo, "config", "user.name", "T")
        write(tool / "impl.py", "def value():\n    return 'old'\n")
        write(tool / "self_test.py", "import impl, sys\nassert impl.value() == 'old', 'FAIL: expected old'\nprint('SELFTEST PASS')\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "v1")
        write(tool / "impl.py", "def value():\n    return 'new'\n")
        write(tool / "self_test.py", "import impl\nassert impl.value() == 'new'\nprint('SELFTEST PASS')\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "v2 fix with test edit")
        cand = replay.find_candidate(repo, "tools/demo")
        check("candidate found", cand is not None and cand[2] == "tools/demo/impl.py")
        result, code = replay.replay(repo, "tools/demo")
        check("replay exit 1 on old failure", code == 1)
        check("replay old_test_passes False", result["old_test_passes"] is False)
        check("replay failing assertion recorded", any("old" in l for l in result["failing_assertion"]))
        check("repo test untouched", "new" in (tool / "self_test.py").read_text())
        # after fixing impl back, replay passes
        write(tool / "impl.py", "def value():\n    return 'old'\n")
        result2, code2 = replay.replay(repo, "tools/demo")
        check("replay passes after impl-only fix", code2 == 0 and result2["old_test_passes"] is True)
        # CLI json + exit code
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("replay.py")), "--repo", str(repo), "--tool-dir", "tools/demo", "--json"], capture_output=True, text=True)
        check("cli exit 0 after fix", r.returncode == 0)
        try: parsed = json.loads(r.stdout)
        except Exception: parsed = {}
        check("cli json replayed", parsed.get("replayed") is True)
        # no candidate folder
        res3, code3 = replay.replay(repo, "tools/missing")
        check("missing folder exit 2", code3 == 2 and res3["error"])
        # not a repo
        res4, code4 = replay.replay(Path(td), "tools/demo")
        check("not a repo exit 2", code4 == 2)
    print("offline=true")
    if failures:
        print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures))); print("SELFTEST FAIL"); return 1
    print("self-test: %d checks, all passed" % checks); print("SELFTEST PASS"); return 0
if __name__ == "__main__":
    sys.exit(main())
