# self_test.py - no arguments, no network. Exits 0 only if all checks pass.
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inventory

checks = []


def check(name, got, want):
    checks.append((name, got == want, got, want))


def load_fixture(name="sample_spaces.json"):
    return json.loads((HERE / "fixtures" / name).read_text(encoding="utf-8"))


# 1. Fixture: filter, dedupe (latest lastModified wins), skips, case-sensitivity.
# entries_seen = total(7) - skipped_no_id(2) - duplicates_removed(1) = 4.
payload = load_fixture()
inv = inventory.build_inventory([payload])
check("fixture tag", inv["tag"], "mcp-server")
check("fixture count", inv["count"], 2)
check("fixture ids sorted", [s["id"] for s in inv["spaces"]],
      ["alice/mcp-bookmark-server", "carol/mcp-notes"])
check("fixture stats", inv["stats"],
      {"entries_seen": 4, "skipped_no_id": 2, "duplicates_removed": 1})
alice = inv["spaces"][0]
check("dedupe kept latest likes", alice["likes"], 12)
check("dedupe kept latest downloads", alice["downloads"], 340)
check("dedupe kept sdk", alice["sdk"], "docker")
check("tags sorted", alice["tags"], ["docker", "mcp-server"])
check("space_url", alice["space_url"],
      "https://huggingface.co/spaces/alice/mcp-bookmark-server")
check("private false", alice["private"], False)

# 2. Missing fields on carol/mcp-notes.
carol = inv["spaces"][1]
check("author derived from id", carol["author"], "carol")
check("missing sdk blank", carol["sdk"], "")
check("missing pipeline_tag blank", carol["pipeline_tag"], "")
check("null likes -> 0", carol["likes"], 0)
check("missing downloads -> 0", carol["downloads"], 0)
check("missing createdAt blank", carol["createdAt"], "")
check("tags trimmed/deduped/sorted", carol["tags"], ["mcp-server", "notes"])

# 3. Exact CSV output for the fixture.
expected_csv = (
    "id,author,sdk,pipeline_tag,tags,likes,downloads,createdAt,lastModified,private,space_url\n"
    "alice/mcp-bookmark-server,alice,docker,,docker;mcp-server,12,340,2025-01-02T03:04:05.000Z,2025-06-01T00:00:00.000Z,false,https://huggingface.co/spaces/alice/mcp-bookmark-server\n"
    "carol/mcp-notes,carol,,,mcp-server;notes,0,0,,,false,https://huggingface.co/spaces/carol/mcp-notes\n"
)
check("fixture CSV exact", inventory.csv_text(inv), expected_csv)

# 4. JSON output round-trips and is deterministic.
jt = inventory.json_text(inv)
check("json round-trip", json.loads(jt), inv)
check("json deterministic", inventory.json_text(inventory.build_inventory([payload])), jt)
check("json ends newline", jt.endswith("}\n"), True)

# 5. Wrapped payloads: {spaces: [...]}, {data: [...]}, merging two files.
wrapped = inventory.build_inventory([{"spaces": payload}])
check("wrapped spaces count", wrapped["count"], 2)
wrapped2 = inventory.build_inventory([{"data": []}])
check("wrapped data empty", wrapped2["count"], 0)
merged = inventory.build_inventory([payload, [{"id": "alice/mcp-bookmark-server", "tags": ["mcp-server"], "lastModified": "2026-01-01T00:00:00.000Z", "likes": 99}]])
check("merged dedupe count", merged["count"], 2)
check("merged dedupe kept 2026", merged["spaces"][0]["likes"], 99)
check("merged dups", merged["stats"]["duplicates_removed"], 2)

# 6. Dedupe tie-breaks: same lastModified -> higher likes; then first wins.
tie = inventory.build_inventory([[
    {"id": "x/one", "tags": ["mcp-server"], "lastModified": "2025-01-01T00:00:00.000Z", "likes": 1, "sdk": "gradio"},
    {"id": "x/one", "tags": ["mcp-server"], "lastModified": "2025-01-01T00:00:00.000Z", "likes": 5, "sdk": "docker"},
    {"id": "x/one", "tags": ["mcp-server"], "lastModified": "2025-01-01T00:00:00.000Z", "likes": 5, "sdk": "streamlit"},
]])
check("tie kept higher likes first", tie["spaces"][0]["sdk"], "docker")
check("tie dups", tie["stats"]["duplicates_removed"], 2)
check("tie entries_seen = 3 valid - 2 dups", tie["stats"]["entries_seen"], 1)

# 7. Missing-field edge cases via normalize_space directly.
check("null entry skipped", inventory.normalize_space(None), None)
check("list entry skipped", inventory.normalize_space([1]), None)
check("blank id skipped", inventory.normalize_space({"id": "  ", "tags": ["mcp-server"]}), None)
check("missing id skipped", inventory.normalize_space({"tags": ["mcp-server"]}), None)
rec = inventory.normalize_space({"id": "solo", "tags": "mcp-server", "likes": True, "downloads": 7.5, "private": "yes"})
check("no-slash id author blank", rec["author"], "")
check("non-list tags -> []", rec["tags"], [])
check("bool likes -> 0", rec["likes"], 0)
check("non-integer downloads -> 0", rec["downloads"], 0)
check("non-bool private -> False", rec["private"], False)
rec2 = inventory.normalize_space({"id": " a/b ", "tags": ["mcp-server"], "likes": 3.0, "downloads": 4, "private": True, "author": "  "})
check("id trimmed", rec2["id"], "a/b")
check("blank author derived", rec2["author"], "a")
check("float-integral likes", rec2["likes"], 3)
check("bool private kept", rec2["private"], True)
check("csv private true", ",true," in inventory.csv_text({"spaces": [rec2]}), True)

# 8. Filtering: exact tag only, empty/missing tags.
none_inv = inventory.build_inventory([[
    {"id": "a/1", "tags": ["MCP-SERVER"]},
    {"id": "a/2"},
    {"id": "a/3", "tags": []},
    {"id": "a/4", "tags": ["mcp-server-x"]},
]])
check("no exact-tag matches", none_inv["count"], 0)
check("no-match seen", none_inv["stats"]["entries_seen"], 4)
check("empty CSV is header only", inventory.csv_text(none_inv),
      "id,author,sdk,pipeline_tag,tags,likes,downloads,createdAt,lastModified,private,space_url\n")

# 9. Bad top-level shapes raise ValueError.
for bad in (42, "text", {"error": "nope"}, {"spaces": {"a": 1}}, None):
    try:
        inventory.build_inventory([bad])
        check("bad shape %r raises" % (bad,), "no raise", "ValueError")
    except ValueError:
        check("bad shape %r raises" % (bad,), "ValueError", "ValueError")

# 10. CLI end-to-end into temp files, and error exit codes.
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "in.json"
    src.write_text(json.dumps(payload), encoding="utf-8")
    out_csv = td / "out.csv"
    out_json = td / "out.json"
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src),
                        "--csv-out", str(out_csv), "--json-out", str(out_json)],
                       capture_output=True, text=True)
    check("cli exit 0", r.returncode, 0)
    check("cli csv exact", out_csv.read_text(encoding="utf-8"), expected_csv)
    check("cli json count", json.loads(out_json.read_text(encoding="utf-8"))["count"], 2)
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src)],
                       capture_output=True, text=True)
    check("cli stdout csv", r.stdout, expected_csv)
    r = subprocess.run([sys.executable, str(HERE / "inventory.py")],
                       capture_output=True, text=True)
    check("cli no-input exit 2", r.returncode, 2)
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(td / "missing.json")],
                       capture_output=True, text=True)
    check("cli missing-file exit 2", r.returncode, 2)
    bad = td / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(bad)],
                       capture_output=True, text=True)
    check("cli bad-json exit 2", r.returncode, 2)
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src), "--nope"],
                       capture_output=True, text=True)
    check("cli unknown-flag exit 2", r.returncode, 2)

failed = [c for c in checks if not c[1]]
for name, ok, got, want in checks:
    if not ok:
        print("FAIL %s: got %r want %r" % (name, got, want))
if failed:
    print("self-test: %d checks, %d failed" % (len(checks), len(failed)))
    sys.exit(1)
print("offline=true")
print("self-test: %d checks, all passed" % len(checks))
print("SELFTEST PASS")
