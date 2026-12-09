"""Offline self-test for dataset-card-generator + backlog publish package.

Run with no arguments and no network from this folder:
    python3 self_test.py
Exits 0 and prints SELFTEST PASS only when every check passes.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "dataset_card_generator.py"
PREP = HERE / "prepare_backlog_dataset.py"
VERIFIER = HERE / "verify_publish_package.py"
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
    import verify_publish_package as v
    check(TOOL.is_file() and PREP.is_file() and VERIFIER.is_file() and BACKLOG.is_file(), "tools/backlog present")
    readme = HERE / "README.md"
    check(readme.is_file(), "README present")
    if readme.is_file():
        r = readme.read_text(encoding="utf-8")
        check("UNTESTED" in r and "upload" in r.lower(), "README marks live upload UNTESTED")
        check("sample_summary.json" in r, "README documents fixture")
        check("qwen-backlog-check" in r and "prepare_backlog_dataset.py" in r, "README documents backlog package")
        check("verify_publish_package.py" in r and "SHA-256" in r, "README documents verifier")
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
    check(v.EXPECTED_TOTAL == 6 and v.EXPECTED_CATEGORY == s["category_counts"] and v.EXPECTED_STATUS == s["status_counts"], "verifier expected counts exact")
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
        # --- verify_publish_package.py exact pass/fail checks ---
        pkg = td / "vpkg"
        check(run(PREP, [BACKLOG, "-o", pkg]).returncode == 0, "vprepare exit 0")
        check(v.verify_package(pkg) == [], "verifier passes good package exactly")
        rv = run(VERIFIER, [pkg])
        check(rv.returncode == 0 and "verify ok" in rv.stdout and "UNTESTED" in rv.stdout, "verifier CLI pass exit 0")
        check(run(VERIFIER, []).returncode == 2, "verifier no args exits 2")
        check(run(VERIFIER, [td / "nope"]).returncode == 2, "verifier missing dir exits 2")
        vh = run(VERIFIER, ["--help"])
        check(vh.returncode == 0 and "SHA-256" in vh.stdout, "verifier --help documents checks")
        # Correct injected sha256 entries still pass.
        pkg_h = td / "vpkg_h"; shutil.copytree(pkg, pkg_h)
        mh = json.loads((pkg_h / "manifest.json").read_text(encoding="utf-8"))
        mh["sha256"] = {n: hashlib.sha256((pkg_h / n).read_bytes()).hexdigest() for n in p.NAMED_FILES if n != "manifest.json"}
        (pkg_h / "manifest.json").write_text(json.dumps(mh, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        check(v.verify_package(pkg_h) == [], "verifier passes correct manifest sha256")
        mh["sha256"]["summary.json"] = "0" * 64
        (pkg_h / "manifest.json").write_text(json.dumps(mh, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        check(any("sha256 mismatch" in x for x in v.verify_package(pkg_h)), "verifier fails wrong manifest sha256")
        check(run(VERIFIER, [pkg_h]).returncode == 2, "verifier wrong sha256 CLI exits 2")
        # Tampered content file fails regenerated-hash comparison.
        pkg_t = td / "vpkg_t"; shutil.copytree(pkg, pkg_t)
        (pkg_t / "README.md").write_text((pkg_t / "README.md").read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
        check(any("sha256 mismatch vs regenerated" in x for x in v.verify_package(pkg_t)), "verifier fails tampered README")
        # Missing listed file fails.
        pkg_m = td / "vpkg_m"; shutil.copytree(pkg, pkg_m); (pkg_m / "summary.json").unlink()
        check(any("missing listed file: summary.json" in x for x in v.verify_package(pkg_m)), "verifier fails missing listed file")
        # Manifest listing a nonexistent file fails.
        pkg_b = td / "vpkg_b"; shutil.copytree(pkg, pkg_b)
        mb = json.loads((pkg_b / "manifest.json").read_text(encoding="utf-8")); mb["files"] = list(mb["files"]) + ["ghost.txt"]
        (pkg_b / "manifest.json").write_text(json.dumps(mb, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        check(any("missing listed file: ghost.txt" in x for x in v.verify_package(pkg_b)), "verifier fails manifest ghost file")
        # Invented license/language in front matter fails.
        pkg_l = td / "vpkg_l"; shutil.copytree(pkg, pkg_l)
        txt = (pkg_l / "README.md").read_text(encoding="utf-8")
        (pkg_l / "README.md").write_text(txt.replace("tags:", "license: mit\nlanguage: [en]\ntags:", 1), encoding="utf-8")
        probs_l = v.verify_package(pkg_l)
        check(any("invented license" in x for x in probs_l) and any("invented language" in x for x in probs_l), "verifier fails invented license/language")
        # Wrong row count (5-row package) fails expected-count checks.
        five = td / "five.csv"
        rows = BACKLOG.read_text(encoding="utf-8").strip().splitlines()
        five.write_text("\n".join(rows[:6]) + "\n", encoding="utf-8")
        pkg5 = td / "vpkg5"
        check(run(PREP, [five, "-o", pkg5]).returncode == 0, "prepare 5-row exit 0")
        probs5 = v.verify_package(pkg5)
        check(any("total_rows 5 != 6" in x for x in probs5), "verifier fails 5-row total")
        check(run(VERIFIER, [pkg5]).returncode == 2, "verifier 5-row CLI exits 2")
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
