"""verify_publish_package.py - verify a prepared backlog publish package.

Usage:
    python3 verify_publish_package.py PACKAGE_DIR
    python3 verify_publish_package.py --help

Offline, stdlib only, uploads nothing. Checks, in order:
  1. manifest.json exists, parses, lists files (basenames, no dupes/
     traversal), and every listed file exists and is non-empty.
  2. backlog_inventory.csv has exactly 6 data rows with expected
     columns and exact category/status counts.
  3. Regenerated deterministic package (via prepare_backlog_dataset
     into a temp dir) SHA-256-matches the package files
     README.md, backlog_inventory.csv, summary.json byte-for-byte;
     manifest.json matches semantically (ignoring optional
     sha256/files_sha256 hash entries). If the manifest carries
     sha256 entries, each must match the actual file hash.
  4. No invented license/language: README front matter must not
     contain license:/language:, and manifest/summary must not
     carry license/language keys.
Live Hugging Face upload/fetch is UNTESTED by this tool.
Exit codes: 0 all checks pass, 2 any failure or usage error.
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_backlog_dataset as prep

EXPECTED_TOTAL = 6
EXPECTED_COLUMNS = ["id", "title", "category", "status", "priority"]
EXPECTED_CATEGORY = {"dataset": 2, "docs": 1, "model-card": 2, "space": 1}
EXPECTED_STATUS = {"(blank)": 1, "doing": 2, "done": 1, "todo": 2}
CONTENT_FILES = ["README.md", "backlog_inventory.csv", "summary.json"]


def sha256_file(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()


def front_matter(text):
    if not text.startswith("---"):
        return ""
    parts = text.split("---", 2)
    return parts[1] if len(parts) >= 3 else ""


def verify_package(folder):
    problems = []
    folder = Path(folder)
    manifest_path = folder / "manifest.json"
    if not manifest_path.is_file():
        return ["missing manifest.json"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return ["bad manifest.json: %s" % exc]
    if not isinstance(manifest, dict):
        return ["manifest.json is not an object"]
    listed = manifest.get("files")
    if not isinstance(listed, list) or not listed or not all(isinstance(x, str) for x in listed):
        problems.append("manifest files list missing or invalid")
        listed = []
    if len(listed) != len(set(listed)):
        problems.append("manifest files list has duplicates")
    for name in listed:
        if Path(name).name != name or name in ("", ".", ".."):
            problems.append("manifest lists unsafe path: %s" % name)
            continue
        p = folder / name
        if not p.is_file():
            problems.append("missing listed file: %s" % name)
        elif p.stat().st_size == 0:
            problems.append("empty listed file: %s" % name)
    for name in prep.NAMED_FILES:
        if name not in listed:
            problems.append("manifest does not list required file: %s" % name)
    # No invented license/language in manifest or summary.
    for field in ("license", "language"):
        if field in manifest:
            problems.append("manifest has invented %s" % field)
    csv_path = folder / "backlog_inventory.csv"
    summary = None
    fresh = None
    if csv_path.is_file():
        try:
            fresh = prep.analyze(csv_path)
        except (OSError, ValueError) as exc:
            problems.append("cannot analyze backlog_inventory.csv: %s" % exc)
    if fresh is not None:
        if fresh["total_rows"] != EXPECTED_TOTAL:
            problems.append("backlog total_rows %d != %d" % (fresh["total_rows"], EXPECTED_TOTAL))
        if fresh["columns"] != EXPECTED_COLUMNS:
            problems.append("backlog columns mismatch: %s" % ",".join(fresh["columns"]))
        if fresh["category_counts"] != EXPECTED_CATEGORY:
            problems.append("backlog category_counts mismatch: %r" % fresh["category_counts"])
        if fresh["status_counts"] != EXPECTED_STATUS:
            problems.append("backlog status_counts mismatch: %r" % fresh["status_counts"])
        if manifest.get("total_rows") not in (None, EXPECTED_TOTAL):
            problems.append("manifest total_rows %r != %d" % (manifest.get("total_rows"), EXPECTED_TOTAL))
    summ_path = folder / "summary.json"
    if summ_path.is_file():
        try:
            summary = json.loads(summ_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append("bad summary.json: %s" % exc)
        if isinstance(summary, dict):
            for field in ("license", "language"):
                if field in summary:
                    problems.append("summary has invented %s" % field)
            if summary.get("total_rows") != EXPECTED_TOTAL:
                problems.append("summary total_rows %r != %d" % (summary.get("total_rows"), EXPECTED_TOTAL))
    readme_path = folder / "README.md"
    if readme_path.is_file():
        fm = front_matter(readme_path.read_text(encoding="utf-8"))
        for field in ("license:", "language:"):
            if any(line.strip().startswith(field) for line in fm.splitlines()):
                problems.append("README front matter has invented %s" % field.rstrip(":"))
    # Optional manifest hash entries must match actual files.
    hashes = {}
    for key in ("sha256", "files_sha256"):
        if isinstance(manifest.get(key), dict):
            hashes.update(manifest[key])
    for name, want in hashes.items():
        p = folder / name
        if not p.is_file():
            problems.append("hash listed file missing: %s" % name)
        elif sha256_file(p) != want:
            problems.append("sha256 mismatch for %s" % name)
    # Regenerate deterministic package and compare hashes/bytes.
    if fresh is not None and csv_path.is_file() and not problems:
        repo_id = manifest.get("repo_id") or prep.DEFAULT_REPO
        try:
            with tempfile.TemporaryDirectory() as td:
                prep.prepare(csv_path, td, repo_id=repo_id)
                for name in CONTENT_FILES:
                    if sha256_file(folder / name) != sha256_file(Path(td) / name):
                        problems.append("sha256 mismatch vs regenerated: %s" % name)
                regen_manifest = json.loads((Path(td) / "manifest.json").read_text(encoding="utf-8"))
                stripped = {k: v for k, v in manifest.items() if k not in ("sha256", "files_sha256")}
                if stripped != regen_manifest:
                    problems.append("manifest.json mismatch vs regenerated manifest")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            problems.append("cannot regenerate package: %s" % exc)
    return problems


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        print("usage: verify_publish_package.py PACKAGE_DIR", file=sys.stderr)
        return 2
    problems = verify_package(argv[0])
    for p in problems:
        print("FAIL %s" % p)
    if problems:
        return 2
    print("verify ok: manifest files exist, sha256 matches regenerated package, "
          "backlog 6 rows with expected counts, no invented license/language")
    print("live_fetch: UNTESTED - not verified; upload nothing here")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
