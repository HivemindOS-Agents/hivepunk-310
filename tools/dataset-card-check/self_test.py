"""Offline self-test for dataset-card-generator.

Run with no arguments and no network from this folder:
    python3 self_test.py
Exits 0 and prints SELFTEST PASS only when every check passes.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "dataset_card_generator.py"
FIXTURE = HERE / "fixtures" / "sample_summary.json"
FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(args):
    return subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                          capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import dataset_card_generator as g
    check(TOOL.is_file(), "tool present")
    readme = HERE / "README.md"
    check(readme.is_file(), "README present")
    if readme.is_file():
        r = readme.read_text(encoding="utf-8")
        check("UNTESTED" in r and "upload" in r.lower(), "README marks live upload UNTESTED")
        check("sample_summary.json" in r, "README documents fixture")
    check(FIXTURE.is_file(), "fixture present")
    stats, fmt = g.load_input(FIXTURE)
    check(fmt == "json-summary", "fixture fmt json-summary")
    check(stats["total_entries"] == 5 and stats["mean_score"] == 2.6, "fixture total/mean")
    check(stats["histogram"] == {"0": 0, "1": 2, "2": 1, "3": 0, "4": 1, "5": 1}, "fixture histogram exact")
    check(stats["entries_with_no_card_data"] == 1, "fixture no-cardData count")
    card = g.generate_card(stats, FIXTURE.name, fmt)
    check("license:" not in card.split("---")[1], "no invented license in front matter")
    check("| 5 | 1 |" in card and "| 0 | 0 |" in card, "histogram rows in card")
    check("- total_entries: 5" in card and "- mean_score: 2.6" in card, "counts in card")
    check("- entries_with_no_card_data: 1" in card, "no-cardData in card")
    check("- input_file: sample_summary.json" in card, "provenance basename")
    check("- input_format: json-summary" in card, "provenance format")
    check("UNTESTED" in card and "nothing was uploaded" in card, "provenance UNTESTED")
    check("has_license" in card and "downloads > 0" in card, "score definitions present")
    check("/" not in card.split("input_file:")[1].splitlines()[0], "no absolute path in provenance")
    # Determinism: same call twice -> identical bytes.
    check(card == g.generate_card(stats, FIXTURE.name, fmt), "deterministic generate")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        out1, out2 = td / "a.md", td / "b.md"
        rc1 = run([FIXTURE, "-o", out1])
        rc2 = run([FIXTURE, "-o", out2])
        check(rc1.returncode == 0 and rc2.returncode == 0, "CLI fixture exit 0")
        check(out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8") == card, "CLI deterministic exact")
        # Explicit flags appear; nothing else invented.
        out3 = td / "c.md"
        rc = run([FIXTURE, "-o", out3, "--title", "T", "--license", "mit", "--language", "en", "--tag", "x"])
        t3 = out3.read_text(encoding="utf-8") if rc.returncode == 0 else ""
        check(rc.returncode == 0 and "license: mit" in t3 and "language: [en]" in t3, "explicit license/language in card")
        check("tags: [scored, x]" in t3 and "# T" in t3, "explicit tags/title in card")
        # CSV rows input (hand-made temp file).
        csvp = td / "rows.csv"
        csvp.write_text("id,score,has_license,has_language\n"
                        "a,5,true,true\nb,0,false,false\nc,2,true,false\n", encoding="utf-8")
        s2, f2 = g.load_input(csvp)
        check(f2 == "csv" and s2["total_entries"] == 3 and s2["mean_score"] == 2.3333, "csv total/mean exact")
        check(s2["histogram"] == {"0": 1, "1": 0, "2": 1, "3": 0, "4": 0, "5": 1}, "csv histogram exact")
        check(s2["has_counts"]["has_license"] == 2 and s2["has_counts"]["has_language"] == 1, "csv has_* counts")
        check(s2["has_counts"]["has_description"] is None, "csv missing has_* is None")
        card2 = g.generate_card(s2, csvp.name, f2)
        check("- has_description_true: not provided in input" in card2, "csv missing has_* reported not invented")
        check("- entries_with_no_card_data: not provided in input" in card2, "csv no-cardData not invented")
        # JSON-rows input.
        jp = td / "rows.json"
        jp.write_text(json.dumps([{"score": 4, "has_license": True}, {"score": 1}]), encoding="utf-8")
        s3, f3 = g.load_input(jp)
        check(f3 == "json-rows" and s3["total_entries"] == 2 and s3["mean_score"] == 2.5, "json-rows total/mean")
        check(s3["has_counts"]["has_license"] == 1 and s3["has_counts"]["has_language"] is None, "json-rows has_* counts")
        # Errors.
        bad = td / "bad.json"; bad.write_text('{"total_entries": 1}', encoding="utf-8")
        check(run([bad]).returncode == 2, "summary missing histogram exits 2")
        bad2 = td / "bad2.json"; bad2.write_text('[{"score": 9}]', encoding="utf-8")
        check(run([bad2]).returncode == 2, "score out of range exits 2")
        bad3 = td / "bad3.csv"; bad3.write_text("id,has_license\na,true\n", encoding="utf-8")
        check(run([bad3]).returncode == 2, "CSV without score exits 2")
        check(run([td / "missing.json"]).returncode == 2, "missing input exits 2")
        check(run([]).returncode == 2, "no args exits 2")
        check(run([FIXTURE, "--bogus"]).returncode == 2, "unknown option exits 2")
        check(run([FIXTURE, "--title"]).returncode == 2, "--title without value exits 2")
        rh = run(["--help"])
        check(rh.returncode == 0 and "--license" in rh.stdout, "--help documents flags")
    if FAILURES:
        print("selftest failures (%d):" % len(FAILURES))
        for f in FAILURES:
            print(" - " + f)
        return 1
    print("offline=true")
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
