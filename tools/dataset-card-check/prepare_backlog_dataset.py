"""prepare_backlog_dataset.py - backlog CSV -> publish-ready dataset package.

Usage:
    python3 prepare_backlog_dataset.py backlog_inventory.csv -o OUTDIR
    python3 prepare_backlog_dataset.py --verify OUTDIR
    python3 prepare_backlog_dataset.py --help

Offline, stdlib only. Writes deterministically (no timestamp):
backlog_inventory.csv (verbatim copy), summary.json (counts computed
from the CSV), README.md (dataset card, no invented license/
language/scores), manifest.json (named files + intended repo id).
It uploads nothing and contains no Hugging Face upload step; the
live public URL is UNTESTED until the owner's publish step runs.

Exit codes: 0 ok, 2 usage error / invalid CSV / verify failures.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

DEFAULT_REPO = "hivepunk-310-42f12b5d/qwen-backlog-check"
NAMED_FILES = ["README.md", "backlog_inventory.csv", "summary.json", "manifest.json"]
REQUIRED = ["id", "title"]


def analyze(csv_path):
    with open(csv_path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
        columns = list(rows[0].keys()) if rows else []
        # DictReader fieldnames are on first read; re-read header safely:
    with open(csv_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        columns = list(reader.fieldnames or [])
        rows = [r for r in reader if any((v or "").strip() for v in r.values() if v is not None)]
    if not rows:
        raise ValueError("no data rows")
    missing = [c for c in REQUIRED if c not in columns]
    if missing:
        raise ValueError("missing required columns: %s" % ",".join(missing))
    ids = [(r.get("id") or "").strip() for r in rows]
    dup = sorted(i for i, n in Counter(ids).items() if n > 1 and i)
    blank = sum(1 for i in ids if not i)
    if dup:
        raise ValueError("duplicate ids: %s" % ",".join(dup))
    if blank:
        raise ValueError("blank id rows: %d" % blank)
    def counts(col):
        if col not in columns:
            return {}
        c = Counter((r.get(col) or "").strip() or "(blank)" for r in rows)
        return {k: c[k] for k in sorted(c)}
    return {
        "total_rows": len(rows),
        "columns": columns,
        "required_columns": REQUIRED,
        "category_counts": counts("category"),
        "status_counts": counts("status"),
        "duplicate_ids": dup,
        "blank_id_rows": blank,
    }


def generate_card(summary, repo_id):
    lines = ["---", "tags: [backlog, qwen-backlog-check]", "---", "",
             "# qwen-backlog-check backlog_inventory", "",
             "Small open dataset package prepared deterministically from a local",
             "backlog_inventory.csv. Every number below is computed from that CSV;",
             "no licence, language or score has been invented.", "",
             "## Contents", "",
             "- backlog_inventory.csv: the CSV rows, copied verbatim.",
             "- summary.json: computed counts (see below).",
             "- manifest.json: named files and intended dataset repository.", "",
             "## Computed summary", "",
             "- total_rows: %d" % summary["total_rows"],
             "- columns: %s" % ",".join(summary["columns"]), "",
             "Category counts:", ""]
    for k, v in summary["category_counts"].items():
        lines.append("- %s: %d" % (k, v))
    if not summary["category_counts"]:
        lines.append("- not provided in input")
    lines += ["", "Status counts:", ""]
    for k, v in summary["status_counts"].items():
        lines.append("- %s: %d" % (k, v))
    if not summary["status_counts"]:
        lines.append("- not provided in input")
    lines += ["", "## Provenance", "",
              "- input_file: backlog_inventory.csv",
              "- intended_dataset: %s" % repo_id,
              "- live_fetch: UNTESTED - not verified in this step; verify the",
              "  public dataset URL and every named file after publishing.", ""]
    return "\n".join(lines)


def prepare(csv_path, outdir, repo_id=DEFAULT_REPO):
    summary = analyze(csv_path)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "backlog_inventory.csv").write_bytes(Path(csv_path).read_bytes())
    (out / "summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (out / "README.md").write_text(generate_card(summary, repo_id), encoding="utf-8")
    manifest = {
        "repo_id": repo_id,
        "intended_url": "https://huggingface.co/datasets/" + repo_id,
        "files": NAMED_FILES,
        "total_rows": summary["total_rows"],
        "live_fetch": "UNTESTED - not verified in this step",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return summary, manifest


def verify_package(folder):
    folder = Path(folder)
    problems = []
    for name in NAMED_FILES:
        p = folder / name
        if not p.is_file():
            problems.append("missing %s" % name)
        elif p.stat().st_size == 0:
            problems.append("empty %s" % name)
    if problems:
        return problems
    try:
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        fresh = analyze(folder / "backlog_inventory.csv")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return ["cannot recompute summary: %s" % exc]
    if summary != fresh:
        problems.append("summary.json does not match recomputed CSV summary")
    card = (folder / "README.md").read_text(encoding="utf-8")
    if "- total_rows: %d" % fresh["total_rows"] not in card:
        problems.append("README.md missing computed total_rows")
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        problems.append("bad manifest.json: %s" % exc)
        return problems
    if manifest.get("files") != NAMED_FILES:
        problems.append("manifest files list mismatch")
    return problems


def main(argv):
    if argv in (["--help"], ["-h"]):
        print(__doc__.strip()); return 0
    if argv[:1] == ["--verify"]:
        if len(argv) != 2:
            print("usage: --verify OUTDIR", file=sys.stderr); return 2
        problems = verify_package(argv[1])
        for p in problems:
            print("FAIL %s" % p)
        if problems:
            return 2
        print("verify ok: %s" % ",".join(NAMED_FILES)); return 0
    out = "dataset"; repo = DEFAULT_REPO; rest = []; i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--output", "--repo-id"):
            if i + 1 >= len(argv):
                print("error: %s needs a value" % a, file=sys.stderr); return 2
            if a == "--repo-id": repo = argv[i + 1]
            else: out = argv[i + 1]
            i += 2; continue
        if a.startswith("-") and len(a) > 1:
            print("error: unknown option %s" % a, file=sys.stderr); return 2
        rest.append(a); i += 1
    if len(rest) != 1:
        print("usage: prepare_backlog_dataset.py backlog_inventory.csv [-o OUTDIR] [--repo-id ID]", file=sys.stderr); return 2
    try:
        summary, manifest = prepare(rest[0], out, repo)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr); return 2
    print("prepared %s from %s: %d rows" % (out, Path(rest[0]).name, summary["total_rows"]))
    print("intended_url: %s (UNTESTED live fetch)" % manifest["intended_url"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
