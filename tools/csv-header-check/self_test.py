import json, subprocess, sys, tempfile
from pathlib import Path

TOOL = Path(__file__).resolve().parent / "csv_header_check.py"

def run(csv_path, expected, out_path):
    return subprocess.run(
        [sys.executable, str(TOOL), "--csv", str(csv_path),
         "--expected", expected, "--out", str(out_path)],
        capture_output=True, text=True)

def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        good = d / "good.csv"
        good.write_text("name,description,repo_url\nfoo,bar,http://x\n")
        out = d / "out.json"
        r = run(good, "name,description,repo_url", out)
        assert r.returncode == 0, r
        assert json.loads(out.read_text()) == {
            "ok": True, "header": ["name", "description", "repo_url"],
            "missing": [], "extra": []}
        bad = d / "bad.csv"
        bad.write_text("name,extra_col\nfoo,bar\n")
        r = run(bad, "name,description", out)
        assert r.returncode == 1, r
        rep = json.loads(out.read_text())
        assert rep["ok"] is False and rep["missing"] == ["description"]
        assert rep["extra"] == ["extra_col"], rep
        r = run(d / "nope.csv", "name", out)
        assert r.returncode == 2, r
        assert json.loads(out.read_text())["missing"] == ["name"]
    print("self_test: match, mismatch, and missing cases checked")
    return 0

if __name__ == "__main__":
    sys.exit(main())
