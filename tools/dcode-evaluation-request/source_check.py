\"\"\"Offline source record for opp-310-34 (stdlib only).

Records each source as FACT with a URL where it is confirmed in the
local files, or UNKNOWN where unconfirmed. Refuses any entry/row that
does not require status pending-verification with no scores claimed.
Performs no network access and posts nowhere.
\"\"\"
import csv
import json
import sys
from pathlib import Path

OPPORTUNITY_ID = "opp-310-34"
AGENT = "dcode by LangChain"
REPO = "https://github.com/HivemindOS-Agents/hivepunk-310"
ASK = "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/30"
BASE_URL = REPO + "/blob/main/tools/dcode-evaluation-request"
ENTRY_URL = BASE_URL + "/entry.json"
CSV_URL = BASE_URL + "/leaderboard_entry.csv"
STATUS = "pending-verification"
CSV_FIELDS = ["opportunity_id", "agent", "public_url", "repository", "ask", "status", "scores_claimed", "scores"]


def check_entry(entry):
    problems = []
    if not isinstance(entry, dict):
        return ["entry must be a JSON object"]
    if entry.get("opportunity_id") != OPPORTUNITY_ID:
        problems.append("opportunity_id must be opp-310-34")
    if entry.get("agent") != AGENT:
        problems.append("agent must be dcode by LangChain")
    if entry.get("repository") != REPO:
        problems.append("repository must be %s" % REPO)
    if entry.get("ask") != ASK:
        problems.append("ask must be the discussion 30 URL")
    if entry.get("status") != STATUS:
        problems.append("status must be pending-verification")
    if entry.get("scores_claimed") is not False:
        problems.append("scores_claimed must be false")
    if entry.get("scores") is not None:
        problems.append("scores must be null")
    return problems


def check_rows(rows, fieldnames=None):
    problems = []
    if fieldnames is not None and list(fieldnames) != CSV_FIELDS:
        problems.append("csv header must be %s" % ",".join(CSV_FIELDS))
    if not rows:
        problems.append("csv must contain at least one row")
    for row in rows:
        if row.get("opportunity_id") != OPPORTUNITY_ID:
            problems.append("row opportunity_id must be opp-310-34")
        if row.get("agent") != AGENT:
            problems.append("row agent must be dcode by LangChain")
        if row.get("public_url") != ENTRY_URL:
            problems.append("public_url must be the entry URL")
        if row.get("repository") != REPO:
            problems.append("row repository must be %s" % REPO)
        if row.get("ask") != ASK:
            problems.append("row ask must be the discussion 30 URL")
        if row.get("status") != STATUS:
            problems.append("status must be pending-verification")
        if str(row.get("scores_claimed", "")).strip().lower() != "false":
            problems.append("scores_claimed must be false")
        if str(row.get("scores", "")).strip() != "":
            problems.append("scores must be empty")
    return problems


def build_source_check(entry, rows, fieldnames=None):
    problems = check_entry(entry) + check_rows(rows, fieldnames)
    if problems:
        raise ValueError("; ".join(problems))
    sources = [
        {
            "name": "entry.json",
            "label": "FACT",
            "url": ENTRY_URL,
            "evidence": "entry.json on disk beside source_check.py; opportunity_id=opp-310-34, agent=dcode by LangChain, status=pending-verification, scores_claimed=false, scores=null",
            "live_check": "not checked",
        },
        {
            "name": "leaderboard_entry.csv",
            "label": "FACT",
            "url": CSV_URL,
            "evidence": "leaderboard_entry.csv on disk beside source_check.py; one row for opp-310-34 with status pending-verification, scores_claimed false, scores empty",
            "live_check": "not checked",
        },
        {
            "name": "discussion 30 ask URL",
            "label": "FACT",
            "url": ASK,
            "evidence": "ask field in entry.json and in leaderboard_entry.csv equals this URL",
            "live_check": "live contents UNKNOWN - not checked offline",
        },
        {
            "name": "dcode public URL",
            "label": "UNKNOWN",
            "url": None,
            "evidence": "no dcode public URL recorded in entry.json or leaderboard_entry.csv",
            "live_check": "UNKNOWN - unconfirmed; not fetched offline",
        },
    ]
    return {
        "opportunity_id": OPPORTUNITY_ID,
        "agent": AGENT,
        "repository": REPO,
        "ask": ASK,
        "status": STATUS,
        "scores_claimed": False,
        "scores": None,
        "generated_by": "source_check.py",
        "offline": True,
        "live_checked": False,
        "note": "Offline source record only; no live check performed and no scores are claimed.",
        "sources": sources,
    }


def render_source_check(entry, rows, fieldnames=None):
    return json.dumps(build_source_check(entry, rows, fieldnames), indent=2, sort_keys=True) + "\n"


def write_source_check(entry, rows, out_path, fieldnames=None):
    text = render_source_check(entry, rows, fieldnames)
    Path(out_path).write_text(text, encoding="utf-8")
    return text


def load_sources(base):
    base = Path(base)
    entry = json.loads((base / "entry.json").read_text(encoding="utf-8"))
    with (base / "leaderboard_entry.csv").open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        fieldnames = list(reader.fieldnames or [])
    return entry, rows, fieldnames


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    here = Path(__file__).parent
    base = here
    out = here / "source_check.json"
    args = argv[1:]
    if len(args) == 1:
        base = Path(args[0])
    elif len(args) == 2:
        base = Path(args[0])
        out = Path(args[1])
    elif len(args) > 2:
        print("usage: python3 source_check.py [base_dir [out_json]]")
        return 2
    try:
        entry, rows, fieldnames = load_sources(base)
        text = write_source_check(entry, rows, out, fieldnames)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc))
        return 1
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
