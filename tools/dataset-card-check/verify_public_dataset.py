"""verify_public_dataset.py - check the qwen-backlog-check publish package
against what the public dataset page and its named files should be.

Usage:
    python3 verify_public_dataset.py PACKAGE_DIR
    python3 verify_public_dataset.py PACKAGE_DIR --public-page PAGE_HTML --published DIR
    python3 verify_public_dataset.py --help

Offline and stdlib only. Uploads nothing and makes no network request:
the public page must already be saved to a file and the published files
already fetched into DIR for the optional fetch-verification part.

Checks (exit 0 only if all pass, else 2 with 'FAIL ...' lines):
  1. README.md / manifest.json name repo hivepunk-310-42f12b5d/qwen-backlog-check
     and its public URL; required file list is exactly the four named files.
  2. Every named file exists in PACKAGE_DIR and is non-empty, and any
     sha256 entries in manifest.json match the actual file bytes.
  3. backlog_inventory.csv has exactly 6 data rows with columns
     id,title,category,status,priority and exact category counts
     {model-card:2, dataset:2, space:1, docs:1} and status counts
     {todo:2, doing:2, done:1, (blank):1}.
  4. No invented license/language in README front matter, manifest.json
     or summary.json.
  5. With --public-page/--published: each named file present in DIR has
     the same sha256 as the package file, every named file name appears
     in the saved page HTML, and PAGE_HTML does not contain '404'.

Nothing here sets an HTTP status: any status/200 line in public_check.json
is filled in by the owner's publish step. Live Hugging Face upload and
fetch are UNTESTED by this tool.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_backlog_dataset as prep

REPO_ID = "hivepunk-310-42f12b5d/qwen-backlog-check"
PUBLIC_URL = "https://huggingface.co/datasets/hivepunk-310-42f12b5d/qwen-backlog-check"
NAMED_FILES = ["backlog_inventory.csv", "summary.json", "README.md", "manifest.json"]
EXPECTED_TOTAL = 6
EXPECTED_COLUMNS = ["id", "title", "category", "status", "priority"]
EXPECTED_CATEGORY = {"dataset": 2, "docs": 1, "model-card": 2, "space": 1}
EXPECTED_STATUS = {"(blank)": 1, "doing": 2, "done": 1, "todo": 2}


def sha256_file(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()


def front_matter(text):
    if not text.startswith("---"):
        return ""
    parts = text.split("---", 2)
    return parts[1] if len(parts) >= 3 else ""


def verify(package_dir, public_page=None, published=None):
    problems = []
    folder = Path(package_dir)
    if not folder.is_dir():
        return ["not a folder: %s" % package_dir]
    readme_path = folder / "README.md"
    manifest_path = folder / "manifest.json"
    manifest = None
    if not manifest_path.is_file():
        problems.append("missing manifest.json")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append("bad manifest.json: %s" % exc)
            manifest = None
    if manifest is not None:
        if not isinstance(manifest, dict):
            problems.append("manifest.json is not an object")
            manifest = None
    if manifest is not None:
        if manifest.get("repo_id") != REPO_ID:
            problems.append("manifest repo_id %r != %s" % (manifest.get("repo_id"), REPO_ID))
        if manifest.get("intended_url") != PUBLIC_URL:
            problems.append("manifest intended_url %r != %s" % (manifest.get("intended_url"), PUBLIC_URL))
        listed = manifest.get("files")
        if sorted(listed or []) != sorted(NAMED_FILES):
            problems.append("manifest files %r != the four named files" % (listed,))
    if not readme_path.is_file():
        problems.append("missing README.md")
    else:
        text = readme_path.read_text(encoding="utf-8")
        if REPO_ID not in text:
            problems.append("README does not name repo %s" % REPO_ID)
        if PUBLIC_URL not in text:
            problems.append("README does not give public URL %s" % PUBLIC_URL)
        fm = front_matter(text)
        for field in ("license:", "language:"):
            if any(line.strip().startswith(field) for line in fm.splitlines()):
                problems.append("README front matter has invented %s" % field.rstrip(":"))
    for name in NAMED_FILES:
        p = folder / name
        if not p.is_file():
            problems.append("missing named file: %s" % name)
        elif p.stat().st_size == 0:
            problems.append("empty named file: %s" % name)
    if manifest is not None:
        for field in ("license", "language"):
            if field in manifest:
                problems.append("manifest has invented %s" % field)
        hashes = {}
        for key in ("sha256", "files_sha256"):
            if isinstance(manifest.get(key), dict):
                hashes.update(manifest[key])
        for name, want in hashes.items():
            p = folder / name
            if not p.is_file():
                problems.append("hash-listed file missing: %s" % name)
            elif sha256_file(p) != want:
                problems.append("sha256 mismatch for %s" % name)
    csv_path = folder / "backlog_inventory.csv"
    if csv_path.is_file():
        try:
            stats = prep.analyze(csv_path)
        except (OSError, ValueError) as exc:
            stats = None
            problems.append("cannot analyze backlog_inventory.csv: %s" % exc)
        if stats is not None:
            if stats["total_rows"] != EXPECTED_TOTAL:
                problems.append("backlog total_rows %d != %d" % (stats["total_rows"], EXPECTED_TOTAL))
            if stats["columns"] != EXPECTED_COLUMNS:
                problems.append("backlog columns mismatch: %s" % ",".join(stats["columns"]))
            if stats["category_counts"] != EXPECTED_CATEGORY:
                problems.append("backlog category_counts mismatch: %r" % stats["category_counts"])
            if stats["status_counts"] != EXPECTED_STATUS:
                problems.append("backlog status_counts mismatch: %r" % stats["status_counts"])
    summ_path = folder / "summary.json"
    if summ_path.is_file():
        try:
            summary = json.loads(summ_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            summary = None
            problems.append("bad summary.json: %s" % exc)
        if isinstance(summary, dict):
            for field in ("license", "language"):
                if field in summary:
                    problems.append("summary has invented %s" % field)
            if summary.get("total_rows") != EXPECTED_TOTAL:
                problems.append("summary total_rows %r != %d" % (summary.get("total_rows"), EXPECTED_TOTAL))
    if public_page is not None or published is not None:
        if public_page is None or published is None:
            problems.append("--public-page and --published must be given together")
        else:
            page = Path(public_page)
            pub = Path(published)
            if not page.is_file():
                problems.append("public page file missing: %s" % page)
            else:
                html = page.read_text(encoding="utf-8", errors="replace")
                if "404" in html:
                    problems.append("public page HTML looks like a 404")
                for name in NAMED_FILES:
                    if name not in html:
                        problems.append("public page does not mention %s" % name)
            if not pub.is_dir():
                problems.append("published dir missing: %s" % pub)
            else:
                for name in NAMED_FILES:
                    got = pub / name
                    want = folder / name
                    if not got.is_file():
                        problems.append("published file missing: %s" % name)
                    elif want.is_file() and sha256_file(got) != sha256_file(want):
                        problems.append("published file differs from package: %s" % name)
    return problems


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    if not argv or argv[0].startswith("-"):
        print("usage: verify_public_dataset.py PACKAGE_DIR "
              "[--public-page PAGE_HTML --published DIR]", file=sys.stderr)
        return 2
    package_dir = argv[0]
    public_page = published = None
    rest = argv[1:]
    i = 0
    while i < len(rest):
        if rest[i] == "--public-page" and i + 1 < len(rest):
            public_page = rest[i + 1]; i += 2
        elif rest[i] == "--published" and i + 1 < len(rest):
            published = rest[i + 1]; i += 2
        else:
            print("unknown argument: %s" % rest[i], file=sys.stderr)
            return 2
    problems = verify(package_dir, public_page, published)
    for p in problems:
        print("FAIL %s" % p)
    if problems:
        return 2
    print("verify ok: %d named files present, 6-row backlog counts exact, "
          "no invented license/language" % len(NAMED_FILES))
    print("intended public URL: %s" % PUBLIC_URL)
    print("live_upload: UNTESTED - not performed here (no upload script/CLI)")
    if public_page is None:
        print("public_fetch: UNTESTED - no saved page/published files given")
    else:
        print("public_fetch: checked against saved page + fetched files (status filled by owner)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
