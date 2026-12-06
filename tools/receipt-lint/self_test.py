"""Offline self-test for receipt-lint.

Run with no arguments and no network from this folder:
    python3 self_test.py

Exits 0 and prints SELFTEST PASS only when every check passes.
Reads/writes only inside this folder plus a temp dir.
"""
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


def run_lint(path):
    return subprocess.run([sys.executable, str(HERE / "receipt_lint.py"), str(path)],
                          cwd=str(HERE), capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import receipt_lint

    check(HERE.joinpath("receipt_lint.py").is_file(), "receipt_lint.py present")
    check(HERE.joinpath("README.md").is_file(), "README.md present")
    check(GOOD.is_file(), "good fixture present: 2026-12-05-harness-leaderboard.json")
    if not GOOD.is_file():
        print("selftest failures (%d):" % len(FAILURES))
        for f in FAILURES:
            print(" - " + f)
        return 1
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

    if FAILURES:
        print("selftest failures (%d):" % len(FAILURES))
        for f in FAILURES:
            print(" - " + f)
        print("offline=true")
        return 1
    print("offline=true")
    print("live_check=UNKNOWN")
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
