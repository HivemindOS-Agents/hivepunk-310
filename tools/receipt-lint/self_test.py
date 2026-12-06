"""Offline self-test for receipt-lint.

Run with no arguments and no network from this folder:
    python3 self_test.py

Exits 0 and prints SELFTEST PASS only when every check passes.
Reads the good fixture in this folder; writes only to a temp dir.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOOD = HERE / "2026-12-05-harness-leaderboard.json"

BAD_FIXTURE = {
    "thesis": "",
    "claims": [
        {"text": "A FACT with no source", "label": "FACT"},
        {"text": "A claim with a bad label", "label": "MAYBE"},
    ],
    "risks": [],
    "unknowns": [],
    "decidedBy": "human",
}

FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run_lint(*args):
    return subprocess.run([sys.executable, str(HERE / "receipt_lint.py")] + [str(a) for a in args],
                          cwd=str(HERE), capture_output=True, text=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def report_and_exit_failures():
    print("selftest failures (%d):" % len(FAILURES))
    for f in FAILURES:
        print(" - " + f)
    print("offline=true")
    return 1


def main():
    sys.path.insert(0, str(HERE))
    import receipt_lint

    check(HERE.joinpath("receipt_lint.py").is_file(), "receipt_lint.py present")
    check(HERE.joinpath("README.md").is_file(), "README.md present")
    check(GOOD.is_file(), "good fixture present: 2026-12-05-harness-leaderboard.json")
    if not GOOD.is_file():
        return report_and_exit_failures()
    try:
        good = json.loads(GOOD.read_text(encoding="utf-8"))
    except ValueError as exc:
        print("selftest failures (1):")
        print(" - good fixture is not valid JSON: %s" % exc)
        return 1
    check(receipt_lint.validate(good) == [], "validate() accepts the good fixture")
    check(good.get("decidedBy") == "agent", "good fixture decidedBy is agent")
    check(any(c.get("label") == "FACT" and c.get("source") for c in good.get("claims", [])),
          "good fixture has a FACT claim with a source")
    check({c.get("label") for c in good.get("claims", [])} >= {"FACT", "DERIVED", "UNKNOWN"},
          "good fixture covers FACT, DERIVED and UNKNOWN")

    bad_problems = receipt_lint.validate(BAD_FIXTURE)
    check(len(bad_problems) >= 5, "validate() flags at least 5 problems in the bad fixture (got %d)" % len(bad_problems))
    check(any("FACT claim is missing its source" in p for p in bad_problems),
          "bad fixture flagged for FACT without source")
    check(any('decidedBy' in p for p in bad_problems), "bad fixture flagged for decidedBy")
    check(any("thesis" in p for p in bad_problems), "bad fixture flagged for thesis")

    r = run_lint(GOOD)
    check(r.returncode == 0, "receipt_lint.py exit 0 on good fixture (got %d)" % r.returncode)
    check("valid: yes" in r.stdout, "receipt_lint.py prints valid: yes on good fixture")
    check("sha256" not in r.stdout, "no sha256 line without --hash")

    good_digest = sha(GOOD)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        bad = td / "bad.json"
        bad.write_text(json.dumps(BAD_FIXTURE), encoding="utf-8")
        r2 = run_lint(bad)
        check(r2.returncode == 1, "receipt_lint.py exit 1 on bad fixture (got %d)" % r2.returncode)
        check("valid: no" in r2.stdout, "receipt_lint.py prints valid: no on bad fixture")
        check("FACT claim is missing its source" in r2.stdout, "bad output names the missing source")

        broken = td / "broken.json"
        broken.write_text("{ not json", encoding="utf-8")
        r3 = run_lint(broken)
        check(r3.returncode == 2, "receipt_lint.py exit 2 on invalid JSON (got %d)" % r3.returncode)

        r4 = run_lint(td / "missing.json")
        check(r4.returncode == 2, "receipt_lint.py exit 2 on missing file (got %d)" % r4.returncode)

        mutated = dict(good)
        mutated["claims"] = [dict(c) for c in good["claims"]]
        mutated["claims"][0] = {k: v for k, v in mutated["claims"][0].items() if k != "source"}
        check(any("missing its source" in p for p in receipt_lint.validate(mutated)),
              "validate() catches a good fixture with the FACT source removed")

        # ---- --hash flag (file mode) ----
        h1 = run_lint("--hash", GOOD)
        check(h1.returncode == 0, "--hash keeps exit 0 on good fixture (got %d)" % h1.returncode)
        check(("sha256: " + good_digest) in h1.stdout, "--hash prints the SHA-256 of the good fixture")
        check("valid: yes" in h1.stdout, "--hash still prints valid: yes")
        h1b = run_lint(GOOD, "--hash")
        check(("sha256: " + good_digest) in h1b.stdout, "--hash works after the path too")

        h2 = run_lint("--hash", bad)
        check(h2.returncode == 1, "--hash keeps exit 1 on bad fixture (got %d)" % h2.returncode)
        check(("sha256: " + sha(bad)) in h2.stdout, "--hash prints the SHA-256 of the bad fixture")
        check(sha(bad) != good_digest, "good and bad fixtures hash differently")

        h3 = run_lint("--hash", broken)
        check(h3.returncode == 2, "--hash keeps exit 2 on invalid JSON (got %d)" % h3.returncode)
        check(("sha256: " + sha(broken)) in h3.stdout, "--hash prints the SHA-256 of an invalid-JSON file")

        h4 = run_lint("--hash", td / "missing.json")
        check(h4.returncode == 2 and "sha256" not in h4.stdout, "--hash on a missing file: exit 2, no hash")

        # a one-byte change must change the hash
        tweaked = td / "tweaked.json"
        tweaked.write_bytes(GOOD.read_bytes() + b" ")
        h5 = run_lint("--hash", tweaked)
        check(("sha256: " + sha(tweaked)) in h5.stdout and sha(tweaked) != good_digest,
              "--hash changes when the file bytes change")
        check(receipt_lint.sha256_file(GOOD) == good_digest, "sha256_file() matches hashlib")

        # ---- usage errors ----
        u1 = run_lint("--bogus", GOOD)
        check(u1.returncode == 2, "unknown option exits 2 (got %d)" % u1.returncode)
        u2 = run_lint(GOOD, bad)
        check(u2.returncode == 2, "two paths exit 2 (got %d)" % u2.returncode)
        u3 = run_lint()
        check(u3.returncode == 2, "no arguments exit 2 (got %d)" % u3.returncode)
        u4 = run_lint("--hash")
        check(u4.returncode == 2, "--hash alone exits 2 (got %d)" % u4.returncode)

        # ---- directory mode ----
        mixed = td / "mixed"
        mixed.mkdir()
        (mixed / "good.json").write_bytes(GOOD.read_bytes())
        (mixed / "bad.json").write_text(json.dumps(BAD_FIXTURE), encoding="utf-8")
        (mixed / "broken.json").write_text("{ not json", encoding="utf-8")
        (mixed / "notes.txt").write_text("ignore me", encoding="utf-8")
        nested = mixed / "sub"
        nested.mkdir()
        (nested / "nested.json").write_bytes(GOOD.read_bytes())

        d1 = run_lint(mixed)
        out_lines = d1.stdout.splitlines()
        check(d1.returncode == 1, "directory with failures exits 1 (got %d)" % d1.returncode)
        check("PASS good.json" in out_lines, "directory mode prints PASS good.json")
        check(any(l.startswith("FAIL bad.json") for l in out_lines), "directory mode prints FAIL bad.json")
        check(any(l.startswith("FAIL broken.json") and "invalid JSON" in l for l in out_lines),
              "directory mode prints FAIL broken.json with reason")
        check("summary: 3 files, 1 passed, 2 failed" in out_lines, "directory summary counts are right")
        check("notes.txt" not in d1.stdout, "directory mode ignores non-.json files")
        check("nested.json" not in d1.stdout, "directory mode does not recurse")
        check(any(l.startswith("FAIL bad.json") and "more)" in l for l in out_lines),
              "bad-file line shows the count of further problems")
        check(out_lines[:3] == sorted(out_lines[:3], key=lambda l: l.split()[1].rstrip(":")),
              "directory lines are sorted by file name")
        check(len(out_lines) == 4, "one line per file plus a summary (got %d lines)" % len(out_lines))

        d2 = run_lint("--hash", mixed)
        h_lines = d2.stdout.splitlines()
        check(d2.returncode == 1, "--hash in directory mode keeps exit 1 (got %d)" % d2.returncode)
        check(any(l.startswith("PASS good.json") and l.endswith("sha256=" + good_digest) for l in h_lines),
              "directory --hash puts the right SHA-256 on the PASS line")
        check(any(l.startswith("FAIL bad.json") and l.endswith("sha256=" + sha(mixed / "bad.json")) for l in h_lines),
              "directory --hash puts the right SHA-256 on the FAIL line")
        check(any(l.startswith("FAIL broken.json") and l.endswith("sha256=" + sha(mixed / "broken.json")) for l in h_lines),
              "directory --hash hashes an invalid-JSON file")
        check(h_lines[-1] == "summary: 3 files, 1 passed, 2 failed", "summary line has no hash")

        allgood = td / "allgood"
        allgood.mkdir()
        (allgood / "a.json").write_bytes(GOOD.read_bytes())
        (allgood / "b.json").write_bytes(GOOD.read_bytes())
        d3 = run_lint(allgood)
        check(d3.returncode == 0, "directory with all passing exits 0 (got %d)" % d3.returncode)
        check("summary: 2 files, 2 passed, 0 failed" in d3.stdout, "all-pass summary is right")
        check("FAIL" not in d3.stdout, "all-pass directory has no FAIL line")

        empty = td / "empty"
        empty.mkdir()
        (empty / "readme.txt").write_text("no json here", encoding="utf-8")
        d4 = run_lint(empty)
        check(d4.returncode == 2, "directory with no *.json exits 2 (got %d)" % d4.returncode)

        d5 = run_lint(td / "no_such_folder")
        check(d5.returncode == 2, "missing folder exits 2 (got %d)" % d5.returncode)

        code, lines = receipt_lint.lint_directory(mixed, with_hash=False)
        check(code == 1 and lines[-1] == "summary: 3 files, 1 passed, 2 failed",
              "lint_directory() returns code 1 and the summary")
        code2, lines2 = receipt_lint.lint_directory(allgood, with_hash=True)
        check(code2 == 0 and all(("sha256=" + good_digest) in l for l in lines2[:2]),
              "lint_directory(with_hash=True) hashes each file")
        res = receipt_lint.lint_path(mixed / "good.json")
        check(res["code"] == 0 and res["digest"] == good_digest, "lint_path() returns code 0 and the digest")

    if FAILURES:
        return report_and_exit_failures()
    print("offline=true")
    print("live_check=UNKNOWN")
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
