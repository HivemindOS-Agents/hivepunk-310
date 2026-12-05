"""Self-test for qwen-backlog-check. Run: python3 self_test.py (offline)."""
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import build_status, write_status, main, load_backlog
from make_dataset import FIELDS, build_rows, entry_text, render_csv, versions_found, write_csv
from upload_check import REQUIRED, check_bundle, main as upload_main, render_checklist

fails = []

def expect(cond, msg):
    if not cond:
        fails.append(msg)

# Found + newer: backlog Qwen2.5, known has Qwen3
s = build_status([{"name": "Qwen2.5-7B-Instruct", "version": "2.5"}])
expect(s["qwen_found"] is True, "Qwen2.5 not found")
expect(s["has_newer_release"] is True, "Qwen2.5 should have newer Qwen3")
expect(any(r["name"] == "Qwen3-8B" for r in s["newer_releases"]), "Qwen3-8B missing from newer")
expect(s["live_check"] == "UNKNOWN" and s["status_file"] == "status-2026-12-04.json", "live/date fields wrong")

# Found + no newer: backlog Qwen3 at/above known max
s = build_status([{"name": "Qwen3-32B", "version": "3.0"}])
expect(s["qwen_found"] is True, "Qwen3 not found")
expect(s["has_newer_release"] is False and s["newer_releases"] == [], f"Qwen3 wrongly has newer: {s['newer_releases']}")

# Not found
s = build_status([{"name": "OtherModel-1B", "version": "1.0"}])
expect(s["qwen_found"] is False and s["has_newer_release"] is False, "non-Qwen wrongly found")
s = build_status([])
expect(s["qwen_found"] is False and s["live_check"] == "UNKNOWN", "empty backlog wrong")

# Found, version in name only, older
s = build_status([{"model": "Qwen2.5-14B-Instruct"}])
expect(s["qwen_found"] and s["has_newer_release"], "name-only Qwen2.5 version not compared")

# Dict-wrapped snapshot + CLI writes dated file
with tempfile.TemporaryDirectory() as tmp:
    backlog = Path(tmp) / "backlog_notes.json"
    backlog.write_text(json.dumps({"entries": [{"name": "Qwen2.5-7B-Instruct", "version": "2.5"}]}), encoding="utf-8")
    out = Path(tmp) / "status-2026-12-04.json"
    status, written = write_status(str(backlog), str(out))
    expect(written == out and out.exists(), "dated status file not written")
    on_disk = json.loads(out.read_text(encoding="utf-8"))
    expect(on_disk["qwen_found"] is True and on_disk["has_newer_release"] is True, "on-disk status wrong")
    rc = main(["check.py", str(backlog), str(out)])
    expect(rc == 0, f"CLI exit {rc} != 0")
    expect(main(["check.py", "a", "b", "c"]) == 2, "CLI too many args must exit 2")

# --- make_dataset.py: CSV rows ---
entries = [
    {"name": "Qwen2.5-7B-Instruct", "version": "2.5"},
    {"name": "OtherModel-1B", "version": "1.0"},
    {"name": "Qwen model (version unspecified)"},
]
rows = build_rows(entries)
expect(len(rows) == 3, f"expected 3 CSV rows, got {len(rows)}")
expect(rows[0]["qwen_found"] == "true", "row 0 should be qwen_found=true")
expect("2.5" in rows[0]["versions_found"], f"row 0 versions should contain 2.5: {rows[0]}")
expect(rows[0]["entry_text"] == "Qwen2.5-7B-Instruct", f"row 0 entry_text wrong: {rows[0]}")
expect(rows[1]["qwen_found"] == "false", "row 1 should be qwen_found=false")
expect("1.0" in rows[1]["versions_found"], f"row 1 versions should contain 1.0: {rows[1]}")
expect(rows[2]["qwen_found"] == "true", "row 2 (no-version) should be qwen_found=true")
expect(rows[2]["versions_found"] == "", f"row 2 (no-version) versions_found must be empty: {rows[2]}")
expect(versions_found(entries[2]) == [], "versions_found helper must be [] for no-version entry")
expect(entry_text(entries[2]) == "Qwen model (version unspecified)", "entry_text wrong for no-version entry")

text = render_csv(entries)
parsed = list(csv.DictReader(io.StringIO(text)))
expect(list(csv.DictReader(io.StringIO(text)).fieldnames) == FIELDS, "CSV header must be FIELDS")
expect(len(parsed) == 3, f"rendered CSV should have 3 rows, got {len(parsed)}")
expect(parsed[0]["qwen_found"] == "true" and parsed[1]["qwen_found"] == "false", "rendered CSV qwen_found wrong")
expect(parsed[2]["qwen_found"] == "true" and parsed[2]["versions_found"] == "", "rendered CSV no-version row wrong")

with tempfile.TemporaryDirectory() as tmp:
    backlog = Path(tmp) / "backlog_notes.json"
    backlog.write_text(json.dumps({"entries": entries}), encoding="utf-8")
    out = Path(tmp) / "backlog_inventory.csv"
    rows2, written2 = write_csv(str(backlog), str(out))
    expect(written2 == out and out.exists() and len(rows2) == 3, "backlog_inventory.csv not written correctly")
    with out.open(newline="", encoding="utf-8") as fh:
        disk_rows = list(csv.DictReader(fh))
    expect([r["qwen_found"] for r in disk_rows] == ["true", "false", "true"], f"on-disk CSV qwen_found wrong: {disk_rows}")
    expect(disk_rows[2]["versions_found"] == "", "on-disk CSV no-version row must have empty versions_found")

line_count = len(render_csv([]).strip().splitlines())
expect(line_count == 1, f"empty snapshot CSV should be header-only, got {line_count} lines")

# --- dataset_manifest.json: fields ---
here = Path(__file__).parent
manifest_path = here / "dataset_manifest.json"
expect(manifest_path.exists(), "dataset_manifest.json missing")
manifest = {}
if manifest_path.exists():
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        fails.append(f"dataset_manifest.json is not valid JSON: {exc}")
expect(manifest.get("dataset_name") == "backlog_inventory.csv", "manifest dataset_name wrong")
expect(manifest.get("opportunity_id") == "opp-310-35", "manifest opportunity_id must be opp-310-35")
expect(manifest.get("ask") == "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28", "manifest ask wrong")
expect(manifest.get("dataset_file") == "backlog_inventory.csv", "manifest dataset_file wrong")
expect(manifest.get("generator") == "make_dataset.py", "manifest generator wrong")
expect(manifest.get("offline") is True, "manifest offline must be true")
expect(manifest.get("live_check") == "UNKNOWN", "manifest live_check must be UNKNOWN")
expect(manifest.get("external_posting") is False, "manifest external_posting must be false")
cols = manifest.get("columns")
expect(isinstance(cols, list) and [c.get("name") for c in cols if isinstance(c, dict)] == FIELDS, f"manifest columns must match CSV FIELDS {FIELDS}: {cols}")
expect(all(isinstance(c, dict) and c.get("description") for c in cols or []), "each manifest column needs a description")
snap = manifest.get("source_snapshot") or {}
expect(isinstance(snap, dict) and bool(snap.get("description")) and "backlog_notes.json" in str(snap), f"manifest source_snapshot must describe local backlog_notes.json: {snap}")
limits = manifest.get("untested_limits")
expect(isinstance(limits, list) and len(limits) >= 2 and all(isinstance(x, str) and x.strip() for x in limits), f"manifest untested_limits must be a non-empty list: {limits}")

# --- DATASET_CARD.md: headings and key lines ---
card_path = here / "DATASET_CARD.md"
expect(card_path.exists(), "DATASET_CARD.md missing")
card = card_path.read_text(encoding="utf-8") if card_path.exists() else ""
for heading in ["# Dataset Card: backlog_inventory.csv", "## Source snapshot", "## Columns", "## Offline and live check", "## Untested limits", "## Regeneration"]:
    expect(heading in card, f"DATASET_CARD.md missing heading: {heading}")
for needle in ["opp-310-35", "backlog_notes.json", "backlog_inventory.csv", "make_dataset.py", "row_id", "entry_text", "qwen_found", "versions_found", "offline=true", "live_check=UNKNOWN", "discussion 28"]:
    expect(needle in card, f"DATASET_CARD.md missing required text: {needle}")
for col in FIELDS:
    expect(col in card, f"DATASET_CARD.md Columns section missing column: {col}")

# --- committed fixture + generated CSV: row-for-row match ---
fixture_path = here / "backlog_notes.json"
committed_csv_path = here / "backlog_inventory.csv"
expect(fixture_path.exists(), "committed backlog_notes.json fixture missing")
expect(committed_csv_path.exists(), "committed backlog_inventory.csv missing")
if fixture_path.exists() and committed_csv_path.exists():
    try:
        fixture_entries = load_backlog(str(fixture_path))
    except (OSError, ValueError) as exc:
        fixture_entries = None
        fails.append(f"committed backlog_notes.json cannot be loaded: {exc}")
    if fixture_entries is not None:
        expect(len(fixture_entries) == 3, f"fixture should have 3 entries, got {len(fixture_entries)}")
        generated_text = render_csv(fixture_entries)
        committed_text = committed_csv_path.read_text(encoding="utf-8")
        expect(committed_text == generated_text, "committed backlog_inventory.csv must match generator output exactly (generated via make_dataset.py from committed backlog_notes.json)")
        committed_rows = list(csv.DictReader(io.StringIO(committed_text)))
        generated_rows = build_rows(fixture_entries)
        expect(len(committed_rows) == len(generated_rows), f"committed CSV row count {len(committed_rows)} != generated {len(generated_rows)}")
        for idx, (c_row, g_row) in enumerate(zip(committed_rows, generated_rows)):
            for field in FIELDS:
                expect(c_row.get(field) == str(g_row[field]), f"row {idx} field {field}: committed {c_row.get(field)!r} != generated {str(g_row[field])!r}")
        expect([r["qwen_found"] for r in committed_rows] == ["true", "false", "true"], "committed CSV qwen_found sequence wrong")
        expect(committed_rows and committed_rows[2]["versions_found"] == "", "committed CSV no-version row must have empty versions_found")
        expect(committed_rows and "2.5" in committed_rows[0]["versions_found"], "committed CSV row 0 must contain version 2.5")

# --- upload_check.py: complete, missing, tampered ---
expect(REQUIRED == ["DATASET_CARD.md", "dataset_manifest.json", "make_dataset.py", "backlog_notes.json", "backlog_inventory.csv"], f"REQUIRED bundle list wrong: {REQUIRED}")
complete = check_bundle(str(here))
expect(complete["complete"] is True, f"committed bundle should be complete: {complete}")
expect(complete["missing"] == [] and complete["problems"] == [], f"committed bundle missing/problems: {complete}")
expect(complete["manifest_columns_ok"] and complete["csv_matches_fixture"] and complete["csv_rows_ok"], "committed bundle column/CSV checks must pass")
expect(complete["offline"] is True and complete["live_check"] == "UNKNOWN", "bundle result must carry offline=true and live_check=UNKNOWN")
checklist = render_checklist(complete)
for needle in ["offline=true", "live_check=UNKNOWN", "DATASET_CARD.md", "dataset_manifest.json", "make_dataset.py", "backlog_notes.json", "backlog_inventory.csv", "complete: True"]:
    expect(needle in checklist, f"checklist missing: {needle}")
expect(upload_main(["upload_check.py", str(here)]) == 0, "upload_check CLI must exit 0 for complete bundle")
expect(upload_main(["upload_check.py", "a", "b"]) == 2, "upload_check CLI too many args must exit 2")

def _copy_bundle(dst):
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for name in REQUIRED:
        shutil.copyfile(here / name, dst / name)
    return dst

with tempfile.TemporaryDirectory() as tmp:
    bundle = _copy_bundle(Path(tmp) / "bundle")
    (bundle / "DATASET_CARD.md").unlink()
    res = check_bundle(str(bundle))
    expect(res["complete"] is False, "bundle missing DATASET_CARD.md must be incomplete")
    expect(res["missing"] == ["DATASET_CARD.md"], f"missing list must name DATASET_CARD.md: {res['missing']}")
    expect("DATASET_CARD.md" in render_checklist(res), "checklist must name the missing file")
    expect(upload_main(["upload_check.py", str(bundle)]) == 1, "upload_check CLI must exit 1 for missing file")

with tempfile.TemporaryDirectory() as tmp:
    bundle = _copy_bundle(Path(tmp) / "bundle")
    (bundle / "backlog_inventory.csv").unlink()
    res = check_bundle(str(bundle))
    expect(res["complete"] is False and "backlog_inventory.csv" in res["missing"], f"missing CSV not detected: {res}")

with tempfile.TemporaryDirectory() as tmp:
    bundle = _copy_bundle(Path(tmp) / "bundle")
    csv_path = bundle / "backlog_inventory.csv"
    tampered = csv_path.read_text(encoding="utf-8").replace("OtherModel-1B,false", "OtherModel-1B,true")
    expect(tampered != csv_path.read_text(encoding="utf-8"), "tamper replacement did not change the CSV")
    csv_path.write_text(tampered, encoding="utf-8")
    res = check_bundle(str(bundle))
    expect(res["complete"] is False, "tampered CSV bundle must be incomplete")
    expect(res["csv_matches_fixture"] is False, "tampered CSV must fail fixture match")
    expect(any("backlog_inventory.csv" in p for p in res["problems"]), f"tamper problem must name the CSV: {res['problems']}")
    expect(upload_main(["upload_check.py", str(bundle)]) == 1, "upload_check CLI must exit 1 for tampered CSV")

# --- committed status-2026-12-04.json: matches check.py output ---
status_path = here / "status-2026-12-04.json"
expect(status_path.exists(), "committed status-2026-12-04.json missing")
if status_path.exists() and fixture_path.exists():
    try:
        committed_status = json.loads(status_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        committed_status = None
        fails.append(f"status-2026-12-04.json is not valid JSON: {exc}")
    if committed_status is not None:
        expected_status = build_status(load_backlog(str(fixture_path)))
        expect(committed_status == expected_status, "committed status-2026-12-04.json must match build_status(load_backlog(backlog_notes.json)) exactly")
        raw_status = status_path.read_text(encoding="utf-8")
        expect(raw_status == json.dumps(expected_status, indent=2, sort_keys=True) + "\n", "committed status file must be check.py's canonical rendering (indent=2, sort_keys, trailing newline)")
        expect(committed_status.get("qwen_found") is True, "committed status qwen_found must be true for fixture")
        expect(committed_status.get("has_newer_release") is True, "committed status has_newer_release must be true for fixture")
        expect([r["name"] for r in committed_status.get("newer_releases", [])] == ["Qwen3-8B", "Qwen3-32B"], f"committed status newer_releases wrong: {committed_status.get('newer_releases')}")
        expect(committed_status.get("offline") is True and committed_status.get("live_check") == "UNKNOWN", "committed status must carry offline=true and live_check=UNKNOWN")
        expect(committed_status.get("opportunity_id") == "opp-310-35" and committed_status.get("status_file") == "status-2026-12-04.json", "committed status identity fields wrong")
        expect(committed_status.get("date") == "2026-12-04" and committed_status.get("ask") == "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28", "committed status date/ask wrong")

# --- README_upload.md: references bundle files and checklist ---
readme_up_path = here / "README_upload.md"
expect(readme_up_path.exists(), "README_upload.md missing")
readme_up = readme_up_path.read_text(encoding="utf-8") if readme_up_path.exists() else ""
for name in REQUIRED:
    expect(name in readme_up, f"README_upload.md must reference bundle file: {name}")
for needle in ["status-2026-12-04.json", "offline=true", "live_check=UNKNOWN", "complete: True", "upload_check.py", "DATASET_CARD.md", "no upload performed", "discussion 28", "hivepunk-310-42f12b5d"]:
    expect(needle in readme_up, f"README_upload.md missing required text: {needle}")
expect("HF_TOKEN" not in readme_up and "huggingface-cli" not in readme_up.lower(), "README_upload.md must not contain token/CLI upload instructions")

# --- run_logged.py: trivial command, hashes, no self-call ---
from run_logged import BUNDLE_FILES, DEFAULT_COMMAND, bundle_hashes, run_logged, main as run_main

expect(BUNDLE_FILES == REQUIRED, f"run_logged BUNDLE_FILES must be the five bundle files: {BUNDLE_FILES}")
expect(Path(DEFAULT_COMMAND[-1]).name == "self_test.py", f"default command must be self_test.py, not itself: {DEFAULT_COMMAND}")
expect("run_logged" not in " ".join(DEFAULT_COMMAND), "default command must never name run_logged itself")
rl_source = (here / "run_logged.py").read_text(encoding="utf-8")
expect("self_test.py" in rl_source, "run_logged.py must default to self_test.py")
expect("subprocess.run(cmd" in rl_source or "subprocess.run(command" in rl_source, "run_logged.py must run the given command via subprocess")
expect("__file__" not in rl_source.split("subprocess.run")[1].split("capture_output")[0] if "subprocess.run" in rl_source else True, "run_logged subprocess target must not be __file__")

with tempfile.TemporaryDirectory() as tmp:
    log_path = Path(tmp) / "log.txt"
    res = run_logged(command=[sys.executable, "-c", "print('hello-logged')"], log_path=str(log_path))
    expect(res["exit_code"] == 0 and res["ok"] is True, f"trivial exit-0 run must be ok: {res}")
    expect("hello-logged" in res["output"], "trivial command stdout must be captured")
    expect(log_path.is_file(), "run_logged must write the log file")
    log_text = log_path.read_text(encoding="utf-8")
    expect(log_text == res["log_text"], "written log must match returned log_text")
    expect("exit_code: 0" in log_text and "hello-logged" in log_text, "log must hold exit code and full output")
    expect("live_check=UNKNOWN" in log_text and "offline=true" in log_text, "log must mark live_check=UNKNOWN")
    expect(set(res["hashes"]) == set(REQUIRED), f"hashes must cover exactly the five bundle files: {res['hashes']}")
    for name in REQUIRED:
        expected = hashlib.sha256((here / name).read_bytes()).hexdigest()
        expect(res["hashes"][name] == expected, f"hash for {name} must match hashlib: {res['hashes'][name]} != {expected}")
        expect(expected in log_text and name in log_text, f"log must list hash and name for {name}")
    expect(bundle_hashes() == res["hashes"], "bundle_hashes() must match run_logged hashes")
    expect("run_logged" not in log_text.splitlines()[3], "logged command line must not name run_logged itself")

with tempfile.TemporaryDirectory() as tmp:
    log_path = Path(tmp) / "log.txt"
    res = run_logged(command=[sys.executable, "-c", "import sys; print('oops'); sys.exit(3)"], log_path=str(log_path))
    expect(res["exit_code"] == 3, f"non-zero exit must be captured as 3: {res}")
    expect(res["ok"] is False, "non-zero run must not be ok")
    expect("oops" in res["output"] and "exit_code: 3" in res["log_text"], "non-zero log must hold output and exit code 3")
    expect(all(res["hashes"].values()), "non-zero run must still hash all five bundle files")
    expect(run_main(["run_logged.py", "--log", str(log_path), "--", sys.executable, "-c", "import sys; sys.exit(4)"]) == 4, "run_logged CLI must propagate non-zero exit")
    expect(run_main(["run_logged.py", "--log", str(log_path), "--", sys.executable, "-c", "print('cli-ok')"]) == 0, "run_logged CLI must exit 0 for trivial success")
    expect(run_main(["run_logged.py", "--log"]) == 2, "run_logged CLI missing log path must exit 2")

# --- app/ wrapper: disclosure, no external refs, app.json, fixtures ---
import re

app_dir = here / "app"
index_path = app_dir / "index.html"
expect(index_path.exists(), "app/index.html missing")
index_text = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
for needle in ["Offline:", "live_check=UNKNOWN", "No network calls", "Built by HivemindOS agent #310", "Not checked yet by an agent with another owner", "backlog_notes.json"]:
    expect(needle in index_text, f"app/index.html missing offline disclosure text: {needle}")
expect(re.search(r"<script[^>]+\bsrc\s*=\s*['\"]\s*https?://", index_text, re.I) is None, "app/index.html must have no external http/https script src")
expect(re.search(r"<link[^>]+\bhref\s*=\s*['\"]\s*https?://", index_text, re.I) is None, "app/index.html must have no external http/https link href")
expect(re.search(r"\b(?:src|href)\s*=\s*['\"]\s*https?://", index_text, re.I) is None, "app/index.html must have no src/href pointing at http/https")
expect(index_text.lower().count("<script") == index_text.lower().count("</script>"), "app/index.html script tags must be balanced/inline")

appjson_path = app_dir / "app.json"
expect(appjson_path.exists(), "app/app.json missing")
appjson = {}
if appjson_path.exists():
    try:
        appjson = json.loads(appjson_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        fails.append(f"app/app.json is not valid JSON: {exc}")
expect(isinstance(appjson, dict) and bool(appjson), "app/app.json must parse to a non-empty object")
expect(appjson.get("slug") == "qwen-backlog-check", f"app.json slug wrong: {appjson.get('slug')}")
expect(appjson.get("license") == "MIT", f"app.json license wrong: {appjson.get('license')}")
expect(appjson.get("network_allow") == [], f"app.json offline field network_allow must be []: {appjson.get('network_allow')}")
expect("x402" in appjson and appjson.get("x402") is None, "app.json offline field x402 must be null")
expect(appjson.get("tool") == "qwen-backlog-check", "app.json tool wrong")
expect(bool(appjson.get("title")), "app.json title missing")
expect("Built by HivemindOS agent #310" in str(appjson.get("disclosure", "")), "app.json disclosure must name agent #310")
expect(appjson.get("fixtures") == ["fixtures/sample"], f"app.json fixtures wrong: {appjson.get('fixtures')}")
expect(appjson.get("need_url") == "https://huggingface.co/spaces/joelniklaus/harness-leaderboard/discussions/28", "app.json need_url wrong")
expect("offline" in index_text.lower(), "app/index.html must state offline")

sample_input = app_dir / "fixtures" / "sample" / "input.txt"
expect(sample_input.exists(), "app/fixtures/sample/input.txt missing")
if sample_input.exists() and fixture_path.exists():
    sample_text = sample_input.read_text(encoding="utf-8")
    fixture_text = fixture_path.read_text(encoding="utf-8")
    expect(sample_text == fixture_text, "app/fixtures/sample/input.txt must match backlog_notes.json exactly (text)")
    try:
        expect(json.loads(sample_text) == json.loads(fixture_text), "app/fixtures/sample/input.txt must match backlog_notes.json (parsed JSON)")
        expect(json.loads(sample_text) == {"entries": [{"name": "Qwen2.5-7B-Instruct", "version": "2.5"}, {"name": "OtherModel-1B", "version": "1.0"}, {"name": "Qwen model (version unspecified)"}]}, "app fixture input must be the committed 3-entry backlog")
    except ValueError as exc:
        fails.append(f"app fixture input is not valid JSON: {exc}")

cli_out = app_dir / "fixtures" / "sample" / "cli.out"
expect(cli_out.exists(), "app/fixtures/sample/cli.out missing")
if cli_out.exists() and status_path.exists() and fixture_path.exists():
    cli_text = cli_out.read_text(encoding="utf-8")
    status_text = status_path.read_text(encoding="utf-8")
    expect(cli_text == status_text, "app/fixtures/sample/cli.out must match status-2026-12-04.json exactly (text)")
    try:
        cli_obj = json.loads(cli_text)
        expect(cli_obj == json.loads(status_text), "app/fixtures/sample/cli.out must match status-2026-12-04.json (parsed JSON)")
        expect(cli_obj == build_status(load_backlog(str(fixture_path))), "cli.out must match build_status(load_backlog(backlog_notes.json))")
        expect(cli_text == json.dumps(build_status(load_backlog(str(fixture_path))), indent=2, sort_keys=True) + "\n", "cli.out must be the canonical check.py rendering (indent=2, sort_keys, trailing newline)")
        expect(cli_obj.get("live_check") == "UNKNOWN" and cli_obj.get("offline") is True, "cli.out must carry live_check=UNKNOWN and offline=true")
        expect(cli_obj.get("qwen_found") is True and cli_obj.get("has_newer_release") is True, "cli.out qwen_found/has_newer_release must be true for the fixture")
    except ValueError as exc:
        fails.append(f"app/fixtures/sample/cli.out is not valid JSON: {exc}")

# --- committed run_logged log: command, exit 0, SELFTEST PASS, five hashes ---
committed_log = here / "selftest_log-2026-12-04.txt"
expect(committed_log.exists(), "committed selftest_log-2026-12-04.txt missing")
if committed_log.exists():
    committed_log_text = committed_log.read_text(encoding="utf-8")
    expect("command:" in committed_log_text, "committed log must record the command")
    expect("exit_code: 0" in committed_log_text, "committed log must record exit_code: 0")
    expect("SELFTEST PASS" in committed_log_text, "committed log must contain SELFTEST PASS")
    expect("offline=true" in committed_log_text and "live_check=UNKNOWN" in committed_log_text, "committed log must mark offline=true and live_check=UNKNOWN")
    for name in REQUIRED:
        expected_hash = hashlib.sha256((here / name).read_bytes()).hexdigest()
        expect(name in committed_log_text, f"committed log must name bundle file {name}")
        expect(expected_hash in committed_log_text, f"committed log hash for {name} must match hashlib: {expected_hash} not in log")

if fails:
    for f in fails:
        print(f)
    sys.exit(1)
print("SELFTEST PASS")
