"""Offline self-test for dataset-card-generator + backlog publish package.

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
PREP = HERE / "prepare_backlog_dataset.py"
BACKLOG = HERE / "backlog_inventory.csv"
FIXTURE = HERE / "fixtures" / "sample_summary.json"
FAILURES = []


def check(cond, label):
    if not cond:
        FAILURES.append(label)


def run(tool, args):
    return subprocess.run([sys.executable, str(tool)] + [str(a) for a in args],
                          capture_output=True, text=True)


def main():
    sys.path.insert(0, str(HERE))
    import dataset_card_generator as g
    import prepare_backlog_dataset as p
    check(TOOL.is_file() and PREP.is_file() and BACKLOG.is_file(), "tools/backlog present")
    readme = HERE / "README.md"
    check(readme.is_file(), "README present")
    if readme.is_file():
        r = readme.read_text(encoding="utf-8")
        check("UNTESTED" in r and "upload" in r.lower(), "README marks live upload UNTESTED")
        check("sample_summary.json" in r, "README documents fixture")
        check("qwen-backlog-check" in r and "prepare_backlog_dataset.py" in r, "README documents backlog package")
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
    check(card == g.generate_card(stats, FIXTURE.name, fmt), "deterministic generate")
    # Backlog package: exact known 6-row fixture.
    s = p.analyze(BACKLOG)
    check(s["total_rows"] == 6, "backlog total_rows 6")
    check(s["columns"] == ["id", "title", "category", "status", "priority"], "backlog columns exact")
    check(s["category_counts"] == {"dataset": 2, "docs": 1, "model-card": 2, "space": 1}, "backlog category counts exact")
    check(s["status_counts"] == {"(blank)": 1, "doing": 2, "done": 1, "todo": 2}, "backlog status counts exact")
    check(s["duplicate_ids"] == [] and s["blank_id_rows"] == 0, "backlog no dup/blank")
    bcard = p.generate_card(s, p.DEFAULT_REPO)
    check("license:" not in bcard.split("---")[1], "backlog card no invented license")
    check("- total_rows: 6" in bcard and "- model-card: 2" in bcard and "UNTESTED" in bcard, "backlog card counts/UNTESTED")
    check(bcard == p.generate_card(s, p.DEFAULT_REPO), "backlog card deterministic")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        out1, out2 = td / "a.md", td / "b.md"
        rc1 = run(TOOL, [FIXTURE, "-o", out1]); rc2 = run(TOOL, [FIXTURE, "-o", out2])
        check(rc1.returncode == 0 and rc2.returncode == 0, "CLI fixture exit 0")
        check(out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8") == card, "CLI deterministic exact")
        csvp = td / "rows.csv"
        csvp.write_text("id,score,has_license,has_language\na,5,true,true\nb,0,false,false\nc,2,true,false\n", encoding="utf-8")
        s2, f2 = g.load_input(csvp)
        check(f2 == "csv" and s2["total_entries"] == 3 and s2["mean_score"] == 2.3333, "csv total/mean exact")
        check(s2["has_counts"]["has_license"] == 2 and s2["has_counts"]["has_language"] == 1, "csv has_* counts")
        jp = td / "rows.json"
        jp.write_text(json.dumps([{"score": 4, "has_license": True}, {"score": 1}]), encoding="utf-8")
        s3, f3 = g.load_input(jp)
        check(f3 == "json-rows" and s3["total_entries"] == 2 and s3["mean_score"] == 2.5, "json-rows total/mean")
        bad = td / "bad.json"; bad.write_text('{"total_entries": 1}', encoding="utf-8")
        check(run(TOOL, [bad]).returncode == 2, "summary missing histogram exits 2")
        bad2 = td / "bad2.json"; bad2.write_text('[{"score": 9}]', encoding="utf-8")
        check(run(TOOL, [bad2]).returncode == 2, "score out of range exits 2")
        check(run(TOOL, [td / "missing.json"]).returncode == 2, "missing input exits 2")
        check(run(TOOL, []).returncode == 2, "no args exits 2")
        # Publish package end-to-end, determinism, verification.
        pkg1, pkg2 = td / "pkg1", td / "pkg2"
        r1 = run(PREP, [BACKLOG, "-o", pkg1]); r2 = run(PREP, [BACKLOG, "-o", pkg2])
        check(r1.returncode == 0 and r2.returncode == 0, "prepare exit 0")
        for name in p.NAMED_FILES:
            check((pkg1 / name).is_file() and (pkg1 / name).stat().st_size > 0, "pkg has " + name)
            check((pkg1 / name).read_bytes() == (pkg2 / name).read_bytes(), "pkg deterministic " + name)
        check((pkg1 / "backlog_inventory.csv").read_bytes() == BACKLOG.read_bytes(), "pkg csv verbatim")
        summ = json.loads((pkg1 / "summary.json").read_text(encoding="utf-8"))
        check(summ == s, "pkg summary.json exact")
        man = json.loads((pkg1 / "manifest.json").read_text(encoding="utf-8"))
        check(man["files"] == p.NAMED_FILES and man["total_rows"] == 6, "manifest files/total")
        check(man["repo_id"] == "hivepunk-310-42f12b5d/qwen-backlog-check", "manifest repo_id")
        check(man["intended_url"] == "https://huggingface.co/datasets/hivepunk-310-42f12b5d/qwen-backlog-check", "manifest intended_url")
        check("license:" not in (pkg1 / "README.md").read_text(encoding="utf-8").split("---")[1], "pkg card no invented license")
        check(p.verify_package(pkg1) == [], "verify_package ok")
        check(run(PREP, ["--verify", pkg1]).returncode == 0, "--verify exit 0")
        (pkg1 / "summary.json").unlink()
        check(p.verify_package(pkg1) != [], "verify detects missing summary")
        check(run(PREP, ["--verify", pkg1]).returncode == 2, "--verify missing exits 2")
        dupcsv = td / "dup.csv"
        dupcsv.write_text("id,title,category,status\nx,A,c,todo\nx,B,c,done\n", encoding="utf-8")
        check(run(PREP, [dupcsv, "-o", td / "pkgdup"]).returncode == 2, "duplicate id exits 2")
        check(run(PREP, [BACKLOG, "--bogus"]).returncode == 2, "prepare unknown option exits 2")
        rh = run(PREP, ["--help"])
        check(rh.returncode == 0 and "--verify" in rh.stdout, "prepare --help documents verify")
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
