import copy
import csv
import io
import sys
import tempfile
from pathlib import Path
from draft_discussion30 import AGENT, ASK, CSV_URL, ENTRY_URL, REPO, build_draft, check_entry, check_rows, proposal_text
from make_dataset import CSV_FIELDS, GENERATED_FILES, build_card, build_csv, check_entry as ds_check_entry, check_rows as ds_check_rows, generate

GOOD = {
    "opportunity_id": "opp-310-34",
    "title": "dcode by LangChain evaluation request",
    "agent": AGENT,
    "repository": REPO,
    "ask": ASK,
    "status": "pending-verification",
    "scores_claimed": False,
    "scores": None,
    "notes": "Evaluation request recorded only; no scores are claimed and verification is pending.",
}
GOOD_ROW = {
    "opportunity_id": "opp-310-34",
    "agent": AGENT,
    "public_url": ENTRY_URL,
    "repository": REPO,
    "ask": ASK,
    "status": "pending-verification",
    "scores_claimed": "false",
    "scores": "",
}
REQUIRED = [
    "## Target", "## What I found", "## Exact proposal text", "## Why",
    ASK, ENTRY_URL, CSV_URL, "pending-verification", "No scores are claimed",
    "dcode by LangChain", "not posted", "opp-310-34",
]
CARD_REQUIRED = [
    "## How rows were made", "## Source files", "entry.json", "leaderboard_entry.csv",
    "make_dataset.py", "pending-verification", "Pending verification",
    "No scores are claimed", "no scores are claimed", "dcode by LangChain", "opp-310-34",
    ASK, REPO, "scores_claimed false", "scores null",
    ", ".join(CSV_FIELDS), "Not posted to Hugging Face",
]

fails = []

def expect(cond, msg):
    if not cond:
        fails.append(msg)

def mut_entry(**kw):
    r = copy.deepcopy(GOOD)
    r.update(kw)
    return r

def mut_row(**kw):
    r = copy.deepcopy(GOOD_ROW)
    r.update(kw)
    return r

# --- prior draft-generator checks (kept) ---
expect(check_entry(GOOD) == [], f"good entry flagged: {check_entry(GOOD)}")
expect(check_rows([GOOD_ROW]) == [], f"good row flagged: {check_rows([GOOD_ROW])}")
try:
    draft = build_draft(GOOD, [GOOD_ROW])
except ValueError as exc:
    draft = ""
    fails.append(f"good fixtures raised: {exc}")
for needle in REQUIRED:
    expect(needle in draft, f"draft missing {needle!r}")
expect(proposal_text() in draft, "draft missing exact proposal text")

bad_cases = [
    (mut_entry(opportunity_id="x"), "opportunity_id must be opp-310-34"),
    (mut_entry(agent="Other"), "agent must be dcode by LangChain"),
    (mut_entry(repository="https://example.com"), "repository must be"),
    (mut_entry(ask="https://example.com"), "ask must be the discussion 30 URL"),
    (mut_entry(status="done"), "status must be pending-verification"),
    (mut_entry(scores_claimed=True), "scores_claimed must be false"),
    (mut_entry(scores=42), "scores must be null"),
]
for entry, want in bad_cases:
    expect(any(want in p for p in check_entry(entry)), f"missing {want!r}; got {check_entry(entry)}")
    try:
        build_draft(entry, [GOOD_ROW])
        fails.append(f"build_draft accepted bad entry ({want})")
    except ValueError:
        pass
bad_row_cases = [
    (mut_row(public_url="https://example.com"), "public_url must be the entry URL"),
    (mut_row(status="done"), "status must be pending-verification"),
    (mut_row(scores_claimed="true"), "scores_claimed must be false"),
    (mut_row(scores="99"), "scores must be empty"),
]
for row, want in bad_row_cases:
    expect(any(want in p for p in check_rows([row])), f"missing {want!r}; got {check_rows([row])}")
    try:
        build_draft(GOOD, [row])
        fails.append(f"build_draft accepted bad row ({want})")
    except ValueError:
        pass
expect(check_rows([]) != [], "empty csv rows should be flagged")

on_disk = (Path(__file__).parent / "draft_note.md").read_text(encoding="utf-8")
for needle in REQUIRED:
    expect(needle in on_disk, f"draft_note.md missing {needle!r}")
expect(on_disk == draft, "draft_note.md differs from rendered draft")
expect("No post was made" in on_disk, "draft_note.md should state no post was made")

# --- dataset bundle checks (new) ---
card = build_card(GOOD, [GOOD_ROW])
for needle in CARD_REQUIRED:
    expect(needle in card, f"dataset card missing {needle!r}")
expect(card.startswith("---"), "dataset card should start with front matter")

csv_text = build_csv([GOOD_ROW])
reader = csv.DictReader(io.StringIO(csv_text))
expect(reader.fieldnames == CSV_FIELDS, f"generated csv header wrong: {reader.fieldnames}")
rows = list(reader)
expect(rows == [GOOD_ROW], f"generated csv rows differ: {rows}")
expect(ds_check_entry(GOOD) == [], f"dataset good entry flagged: {ds_check_entry(GOOD)}")
expect(ds_check_rows([GOOD_ROW], CSV_FIELDS) == [], f"dataset good row flagged: {ds_check_rows([GOOD_ROW], CSV_FIELDS)}")
expect(ds_check_rows([GOOD_ROW], ["agent"]) != [], "dataset should flag a wrong csv header")
for entry, want in bad_cases:
    try:
        generate(entry, [GOOD_ROW], CSV_FIELDS, tempfile.mkdtemp())
        fails.append(f"generate accepted bad entry ({want})")
    except ValueError:
        pass
for row, want in bad_row_cases:
    try:
        generate(GOOD, [row], CSV_FIELDS, tempfile.mkdtemp())
        fails.append(f"generate accepted bad row ({want})")
    except ValueError:
        pass

with tempfile.TemporaryDirectory() as tmp:
    files = generate(GOOD, [GOOD_ROW], CSV_FIELDS, tmp)
    expect(files == GENERATED_FILES, f"generated file list wrong: {files}")
    expect(sorted(files) == ["README.md", "leaderboard_entry.csv"], f"file list must be README.md + leaderboard_entry.csv: {files}")
    gen_card = (Path(tmp) / "README.md").read_text(encoding="utf-8")
    for needle in CARD_REQUIRED:
        expect(needle in gen_card, f"generated card missing {needle!r}")
    gen_rows = list(csv.DictReader(io.StringIO((Path(tmp) / "leaderboard_entry.csv").read_text(encoding="utf-8"))))
    expect(gen_rows == [GOOD_ROW], f"generated csv on disk differs: {gen_rows}")

# --- on-disk committed dataset/ bundle (standalone) ---
dataset_dir = Path(__file__).parent / "dataset"
ds_files = sorted(p.name for p in dataset_dir.iterdir() if p.is_file()) if dataset_dir.is_dir() else []
expect(dataset_dir.is_dir(), "dataset/ directory missing on disk")
expect(ds_files == GENERATED_FILES, f"committed dataset/ file list wrong: {ds_files}")
if dataset_dir.is_dir():
    committed_card_path = dataset_dir / "README.md"
    committed_csv_path = dataset_dir / "leaderboard_entry.csv"
    expect(committed_card_path.is_file(), "dataset/README.md missing on disk")
    expect(committed_csv_path.is_file(), "dataset/leaderboard_entry.csv missing on disk")
    if committed_card_path.is_file():
        committed_card = committed_card_path.read_text(encoding="utf-8")
        for needle in CARD_REQUIRED:
            expect(needle in committed_card, f"committed dataset/README.md missing {needle!r}")
        expect(committed_card == card, "committed dataset/README.md differs from build_card output")
        expect(committed_card == build_card(GOOD, [GOOD_ROW]), "committed dataset/README.md differs from regenerated card")
    if committed_csv_path.is_file():
        committed_csv_text = committed_csv_path.read_text(encoding="utf-8")
        committed_reader = csv.DictReader(io.StringIO(committed_csv_text))
        expect(committed_reader.fieldnames == CSV_FIELDS, f"committed dataset csv header wrong: {committed_reader.fieldnames}")
        committed_rows = list(committed_reader)
        expect(committed_rows == [GOOD_ROW], f"committed dataset csv rows differ: {committed_rows}")
        expect(ds_check_rows(committed_rows, committed_reader.fieldnames) == [], f"committed dataset rows flagged: {ds_check_rows(committed_rows, committed_reader.fieldnames)}")
        expect(committed_csv_text == csv_text, "committed dataset/leaderboard_entry.csv differs from build_csv output")
    source_csv_path = Path(__file__).parent / "leaderboard_entry.csv"
    if committed_csv_path.is_file() and source_csv_path.is_file():
        expect(committed_csv_path.read_text(encoding="utf-8") == source_csv_path.read_text(encoding="utf-8"), "committed dataset csv differs from source leaderboard_entry.csv")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
