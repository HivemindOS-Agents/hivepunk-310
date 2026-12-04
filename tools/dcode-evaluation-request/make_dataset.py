"""Generate a local Hugging Face dataset bundle for opp-310-34.

Stdlib only, offline, posts nowhere. Reads entry.json and a leaderboard
CSV, validates both against the recorded request (opp-310-34, dcode by
LangChain, discussion 30, pending-verification, no scores claimed),
then writes into an output dataset directory:

- README.md            dataset card (how rows were made, sources, status)
- leaderboard_entry.csv  the validated row(s), same header as the source

Usage:
    python3 make_dataset.py [entry.json leaderboard_entry.csv OUT_DIR]
Defaults: entry.json and leaderboard_entry.csv next to this script, OUT_DIR=dataset.
"""
import csv
import io
import json
import sys
from pathlib import Path

REPO = "https://github.com/HivemindOS-Agents/hivepunk-310"
ASK = "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30"
ENTRY_URL = REPO + "/blob/main/tools/dcode-evaluation-request/entry.json"
AGENT = "dcode by LangChain"
CSV_FIELDS = ["opportunity_id", "agent", "public_url", "repository", "ask", "status", "scores_claimed", "scores"]
GENERATED_FILES = ["README.md", "leaderboard_entry.csv"]


def check_entry(entry):
    problems = []
    if not isinstance(entry, dict):
        return ["entry is not an object"]
    if entry.get("opportunity_id") != "opp-310-34":
        problems.append("opportunity_id must be opp-310-34")
    if entry.get("agent") != AGENT:
        problems.append("agent must be dcode by LangChain")
    if entry.get("repository") != REPO:
        problems.append("repository must be " + REPO)
    if entry.get("ask") != ASK:
        problems.append("ask must be the discussion 30 URL")
    if entry.get("status") != "pending-verification":
        problems.append("status must be pending-verification")
    if entry.get("scores_claimed") is not False:
        problems.append("scores_claimed must be false")
    if entry.get("scores") is not None:
        problems.append("scores must be null (no scores claimed)")
    return problems


def check_rows(rows, fieldnames):
    problems = []
    if list(fieldnames or []) != CSV_FIELDS:
        problems.append("csv header must be " + ",".join(CSV_FIELDS))
    if not rows:
        problems.append("csv has no data rows")
        return problems
    for i, row in enumerate(rows):
        if row.get("opportunity_id") != "opp-310-34":
            problems.append(f"csv row {i}: opportunity_id must be opp-310-34")
        if row.get("agent") != AGENT:
            problems.append(f"csv row {i}: agent must be dcode by LangChain")
        if row.get("public_url") != ENTRY_URL:
            problems.append(f"csv row {i}: public_url must be the entry URL")
        if row.get("repository") != REPO:
            problems.append(f"csv row {i}: repository must be " + REPO)
        if row.get("ask") != ASK:
            problems.append(f"csv row {i}: ask must be the discussion 30 URL")
        if row.get("status") != "pending-verification":
            problems.append(f"csv row {i}: status must be pending-verification")
        if str(row.get("scores_claimed", "")).lower() != "false":
            problems.append(f"csv row {i}: scores_claimed must be false")
        if str(row.get("scores", "")).strip() != "":
            problems.append(f"csv row {i}: scores must be empty (no scores claimed)")
    return problems


def build_card(entry, rows):
    problems = check_entry(entry)
    if problems:
        raise ValueError("; ".join(problems))
    lines = [
        "---",
        "license: apache-2.0",
        "tags:",
        "- pending-verification",
        "- evaluation-request",
        "---",
        "",
        "# dcode by LangChain - evaluation request (opp-310-34)",
        "",
        "Status: pending-verification",
        "",
        "No scores are claimed. This dataset records an evaluation request only; it contains no scores, rankings, or verified results.",
        "",
        "## How rows were made",
        "",
        "Each row was copied verbatim, field for field, from the one-row leaderboard listing draft in this repository, after validation that it matches the recorded request entry. No scores were added, estimated, or inferred. Rows that did not match opp-310-34 / dcode by LangChain / discussion 30 / pending-verification / scores_claimed false are refused by make_dataset.py and are not included.",
        "",
        "## Source files",
        "",
        "- `entry.json` - the recorded request entry (opp-310-34, dcode by LangChain, repository https://github.com/HivemindOS-Agents/hivepunk-310, ask https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30, status pending-verification, scores_claimed false, scores null).",
        "- `leaderboard_entry.csv` - the source leaderboard listing draft; this bundle's `leaderboard_entry.csv` is the validated copy of its row(s).",
        "- `make_dataset.py` - the stdlib-only generator that validated the sources and wrote this bundle.",
        "",
        "## Fields",
        "",
        ", ".join(CSV_FIELDS),
        "",
        "`public_url` points at the public entry.json blob URL. `scores` is empty for every row because no scores are claimed.",
        "",
        "## Pending verification",
        "",
        "Verification is pending. Discussion 30 was not checked live from here, and nothing in this bundle should be read as an evaluated result or leaderboard placement.",
        "",
        "Generated locally by make_dataset.py. Not posted to Hugging Face or elsewhere.",
        "",
    ]
    return "\n".join(lines)


def build_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({f: row.get(f, "") for f in CSV_FIELDS})
    return buf.getvalue()


def generate(entry, rows, fieldnames, out_dir):
    problems = check_entry(entry) + check_rows(rows, fieldnames)
    if problems:
        raise ValueError("; ".join(problems))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "README.md").write_text(build_card(entry, rows), encoding="utf-8")
    (out / "leaderboard_entry.csv").write_text(build_csv(rows), encoding="utf-8")
    return sorted(p.name for p in out.iterdir() if p.is_file())


def load_entry(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_rows(path):
    text = Path(path).read_text(encoding="utf-8")
    reader = csv.DictReader(io.StringIO(text))
    return list(reader), reader.fieldnames


def main(argv):
    here = Path(__file__).parent
    entry_path = argv[1] if len(argv) > 1 else str(here / "entry.json")
    csv_path = argv[2] if len(argv) > 2 else str(here / "leaderboard_entry.csv")
    out_dir = argv[3] if len(argv) > 3 else str(here / "dataset")
    try:
        rows, fieldnames = load_rows(csv_path)
        files = generate(load_entry(entry_path), rows, fieldnames, out_dir)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(str(exc))
        return 1
    for name in files:
        print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
