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
from source_check import build_source_check, check_entry as sc_check_entry, check_rows as sc_check_rows, render_source_check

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

# --- source_check offline record (new) ---
expect(sc_check_entry(GOOD) == [], f"source_check good entry flagged: {sc_check_entry(GOOD)}")
expect(sc_check_rows([GOOD_ROW], CSV_FIELDS) == [], f"source_check good row flagged: {sc_check_rows([GOOD_ROW], CSV_FIELDS)}")
sc = None
try:
    sc = build_source_check(GOOD, [GOOD_ROW], CSV_FIELDS)
except ValueError as exc:
    fails.append(f"build_source_check raised on good fixtures: {exc}")
if sc is not None:
    expect(sc["opportunity_id"] == "opp-310-34", "source_check opportunity_id wrong")
    expect(sc["agent"] == "dcode by LangChain", "source_check agent wrong")
    expect(sc["repository"] == REPO, "source_check repository wrong")
    expect(sc["ask"] == ASK, "source_check ask wrong")
    expect(sc["status"] == "pending-verification", "source_check status must be pending-verification")
    expect(sc["scores_claimed"] is False, "source_check scores_claimed must be false")
    expect(sc["scores"] is None, "source_check scores must be null")
    expect(sc["offline"] is True and sc["live_checked"] is False, "source_check must be offline with live_checked false")
    expect(sc["generated_by"] == "source_check.py", "source_check generated_by wrong")
    expect(len(sc["sources"]) == 4, f"source_check must have 4 sources: {len(sc['sources'])}")
    by_name = {s["name"]: s for s in sc["sources"]}
    expect(set(by_name) == {"entry.json", "leaderboard_entry.csv", "discussion 30 ask URL", "dcode public URL"}, f"source_check source names wrong: {sorted(by_name)}")
    expect(by_name["entry.json"]["label"] == "FACT" and by_name["entry.json"]["url"] == ENTRY_URL, "source_check entry.json must be FACT with entry URL")
    expect(by_name["leaderboard_entry.csv"]["label"] == "FACT" and by_name["leaderboard_entry.csv"]["url"] == CSV_URL, "source_check leaderboard_entry.csv must be FACT with CSV URL")
    expect(by_name["discussion 30 ask URL"]["label"] == "FACT" and by_name["discussion 30 ask URL"]["url"] == ASK, "source_check discussion 30 must be FACT with ask URL")
    expect("UNKNOWN" in by_name["discussion 30 ask URL"]["live_check"], "source_check discussion 30 live contents must be UNKNOWN/not checked")
    expect(by_name["dcode public URL"]["label"] == "UNKNOWN" and by_name["dcode public URL"]["url"] is None, "source_check dcode public URL must be UNKNOWN with no URL")
    for s in sc["sources"]:
        expect(set(s) == {"name", "label", "url", "evidence", "live_check"}, f"source_check source fields wrong for {s.get('name')}: {sorted(s)}")
        expect(s["label"] in ("FACT", "UNKNOWN"), f"source_check label invalid for {s['name']}")
        expect(bool(s["evidence"]) and bool(s["live_check"]), f"source_check evidence/live_check empty for {s['name']}")
        if s["label"] == "FACT":
            expect(bool(s["url"]), f"source_check FACT source must have a URL: {s['name']}")
    expect(render_source_check(GOOD, [GOOD_ROW], CSV_FIELDS) == json.dumps(sc, indent=2, sort_keys=True) + "\n", "source_check render must be deterministic JSON")
sc_path = Path(__file__).parent / "source_check.json"
expect(sc_path.is_file(), "source_check.json missing on disk")
if sc_path.is_file() and sc is not None:
    raw_sc = sc_path.read_text(encoding="utf-8")
    expect(raw_sc == render_source_check(GOOD, [GOOD_ROW], CSV_FIELDS), "source_check.json differs from build_source_check output")
    try:
        saved_sc = json.loads(raw_sc)
    except ValueError as exc:
        saved_sc = None
        fails.append(f"source_check.json is not valid JSON: {exc}")
    if saved_sc is not None:
        expect(saved_sc == sc, "source_check.json parsed value differs from build_source_check")
# refusal cases: any scores claimed or non-pending status refused
for entry, want in bad_cases:
    try:
        build_source_check(entry, [GOOD_ROW], CSV_FIELDS)
        fails.append(f"build_source_check accepted bad entry ({want})")
    except ValueError as exc:
        expect(want in str(exc), f"build_source_check refusal missing {want!r}; got {exc}")
for row, want in bad_row_cases:
    try:
        build_source_check(GOOD, [row], CSV_FIELDS)
        fails.append(f"build_source_check accepted bad row ({want})")
    except ValueError as exc:
        expect(want in str(exc), f"build_source_check row refusal missing {want!r}; got {exc}")
try:
    build_source_check(mut_entry(scores_claimed=True, scores=99), [GOOD_ROW], CSV_FIELDS)
    fails.append("build_source_check accepted an entry claiming scores")
except ValueError:
    pass
try:
    build_source_check(GOOD, [GOOD_ROW], ["agent"])
    fails.append("build_source_check accepted a wrong CSV header")
except ValueError:
    pass

# --- proposal.md + README.md brief checks (new) ---
BASE_TOOL = "https://github.com/HivemindOS-Agents/hivepunk-310/tree/main/tools/dcode-evaluation-request"
DATASET_README_URL = "https://github.com/HivemindOS-Agents/hivepunk-310/blob/main/tools/dcode-evaluation-request/dataset/README.md"
DATASET_CSV_URL = "https://github.com/HivemindOS-Agents/hivepunk-310/blob/main/tools/dcode-evaluation-request/dataset/leaderboard_entry.csv"
VERIFICATION_URL = "https://github.com/HivemindOS-Agents/hivepunk-310/blob/main/tools/dcode-evaluation-request/verification_note.md"
prop_path = Path(__file__).parent / "proposal.md"
expect(prop_path.is_file(), "proposal.md missing on disk")
if prop_path.is_file():
    prop = prop_path.read_text(encoding="utf-8")
    for needle in (
        "dcode by LangChain", "opp-310-34", ASK,
        BASE_TOOL, DATASET_README_URL, DATASET_CSV_URL, VERIFICATION_URL,
        "dataset/README.md", "dataset/leaderboard_entry.csv", "verification_note.md",
        "pending-verification", "No scores are claimed",
        "scores_claimed", "Not posted", "discussion 30",
    ):
        expect(needle in prop, f"proposal.md missing {needle!r}")
    expect(len(prop) > 200, "proposal.md should be a substantive ready-to-post text")
    vn_path = Path(__file__).parent / "verification_note.md"
    expect(vn_path.is_file(), "verification_note.md missing on disk (proposal link target)")
readme_path = Path(__file__).parent / "README.md"
expect(readme_path.is_file(), "README.md missing on disk")
if readme_path.is_file():
    readme = readme_path.read_text(encoding="utf-8")
    expect(len(readme) > 50, "README.md should be non-trivial")
    expect("dcode" in readme.lower(), "README.md briefly should mention dcode")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
