import copy
import csv
import hashlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from draft_discussion30 import AGENT, ASK, CSV_URL, ENTRY_URL, REPO, build_draft, check_entry, check_rows, proposal_text
from make_dataset import CSV_FIELDS, GENERATED_FILES, build_card, build_csv, check_entry as ds_check_entry, check_rows as ds_check_rows, generate
from publish_dataset import REPO_ID_PLACEHOLDER, TOKEN_ENV, build_manifest, dry_run_plan, main as publish_main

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

# --- publish_dataset dry-run checks (new) ---
manifest = None
try:
    manifest = build_manifest(dataset_dir)
except ValueError as exc:
    fails.append(f"build_manifest raised on committed dataset/: {exc}")
if manifest is not None:
    expect(manifest["repo_id_placeholder"] == REPO_ID_PLACEHOLDER, "manifest repo_id_placeholder wrong")
    expect(REPO_ID_PLACEHOLDER.startswith("hivepunk-310-42f12b5d/"), "repo_id_placeholder must be under the owner's account")
    expect(manifest["token_env"] == TOKEN_ENV == "HF_TOKEN", "manifest token_env must be HF_TOKEN")
    expect(manifest["status"] == "pending-verification", "manifest status wrong")
    expect(manifest["scores_claimed"] is False, "manifest scores_claimed must be false")
    expect(manifest["row_count"] == 1, f"manifest row_count wrong: {manifest['row_count']}")
    expect([f["path"] for f in manifest["files"]] == ["dataset/README.md", "dataset/leaderboard_entry.csv"], f"manifest file list wrong: {manifest['files']}")
    for entry in manifest["files"]:
        rel = entry["path"].split("/", 1)[1]
        data = (dataset_dir / rel).read_bytes()
        expect(entry["size_bytes"] == len(data), f"manifest size wrong for {rel}")
        expect(entry["sha256"] == hashlib.sha256(data).hexdigest(), f"manifest sha256 wrong for {rel}")
    plan = dry_run_plan(manifest)
    expect("DRY-RUN PLAN" in plan, "dry-run plan missing header")
    expect(REPO_ID_PLACEHOLDER in plan, "dry-run plan missing repo id placeholder")
    expect("dataset/README.md" in plan and "dataset/leaderboard_entry.csv" in plan, "dry-run plan missing file list")
    expect("HF_TOKEN" in plan, "dry-run plan missing required HF_TOKEN env name")
    expect("no upload performed" in plan.lower(), "dry-run plan must state no upload performed")
    # Dummy token in env must never appear in plan output
    os.environ["HF_TOKEN"] = "dummy-throwaway-token-for-selftest-only"
    try:
        plan2 = dry_run_plan(build_manifest(dataset_dir))
        expect("dummy-throwaway-token-for-selftest-only" not in plan2, "dry-run plan leaked token value")
    finally:
        del os.environ["HF_TOKEN"]
    expect(publish_main(["publish_dataset.py", "--upload"]) == 1, "--upload must be refused")
    expect(publish_main(["publish_dataset.py", "--dry-run", str(dataset_dir)]) == 0, "publish_main dry-run must return 0")
# refusal cases
try:
    build_manifest(Path(tempfile.gettempdir()) / "definitely-missing-dataset-dir-opp31034")
    fails.append("build_manifest accepted a missing dataset directory")
except ValueError:
    pass
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "README.md").write_text(card, encoding="utf-8")
    try:
        build_manifest(tmp)
        fails.append("build_manifest accepted a dataset missing leaderboard_entry.csv")
    except ValueError:
        pass
    (Path(tmp) / "leaderboard_entry.csv").write_text(build_csv([mut_row(scores_claimed="true")]), encoding="utf-8")
    try:
        build_manifest(tmp)
        fails.append("build_manifest accepted scores_claimed=true")
    except ValueError:
        pass
    (Path(tmp) / "leaderboard_entry.csv").write_text(build_csv([mut_row(scores="99")]), encoding="utf-8")
    try:
        build_manifest(tmp)
        fails.append("build_manifest accepted a non-empty scores value")
    except ValueError:
        pass

# --- saved dry-run manifest artifact + draft announcement (new) ---
manifest_path = Path(__file__).parent / "publish_manifest.json"
expect(manifest_path.is_file(), "publish_manifest.json missing on disk")
if manifest_path.is_file():
    raw_manifest = manifest_path.read_text(encoding="utf-8")
    expect("dummy" not in raw_manifest.lower(), "publish_manifest.json must not contain a token value")
    try:
        saved = json.loads(raw_manifest)
    except ValueError as exc:
        saved = None
        fails.append(f"publish_manifest.json is not valid JSON: {exc}")
    if saved is not None and manifest is not None:
        expect(saved.get("repo_id_placeholder") == manifest["repo_id_placeholder"], "saved manifest repo_id_placeholder differs from dry-run")
        expect(saved.get("dataset_url_placeholder") == "https://huggingface.co/datasets/" + REPO_ID_PLACEHOLDER, "saved manifest dataset_url_placeholder wrong")
        expect(saved.get("token_env") == "HF_TOKEN", "saved manifest token_env wrong")
        expect(saved.get("status") == "pending-verification", "saved manifest status wrong")
        expect(saved.get("scores_claimed") is False, "saved manifest scores_claimed must be false")
        expect(saved.get("row_count") == 1, "saved manifest row_count wrong")
        expect(saved.get("files") == manifest["files"], "saved manifest files differ from dry-run manifest")
        expect(saved.get("upload_performed") is False, "saved manifest upload_performed must be false")
ann_path = Path(__file__).parent / "announcement.md"
expect(ann_path.is_file(), "announcement.md missing on disk")
if ann_path.is_file():
    ann = ann_path.read_text(encoding="utf-8")
    for needle in (
        "https://huggingface.co/datasets/" + REPO_ID_PLACEHOLDER,
        "https://github.com/HivemindOS-Agents/hivepunk-310/tree/main/tools/dcode-evaluation-request",
        ENTRY_URL, CSV_URL, ASK, "pending-verification", "No scores are claimed",
        "dcode by LangChain", "opp-310-34", "DRAFT ONLY", "not posted", "placeholder",
    ):
        expect(needle in ann, f"announcement.md missing {needle!r}")
    expect("draft_note.md" in ann, "announcement.md should link draft_note.md")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
