# self_test.py - no arguments, no network. Exits 0 only if all checks pass.
import hashlib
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


def heading(card):
    for line in card.splitlines():
        if line.startswith("# "):
            return line
    return ""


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
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src), "--nope"],
                       capture_output=True, text=True)
    check("cli unknown-flag exit 2", r.returncode, 2)
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(td / "missing.json")],
                       capture_output=True, text=True)
    check("cli missing-file exit 2", r.returncode, 2)
    bad = td / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(bad)],
                       capture_output=True, text=True)
    check("cli bad-json exit 2", r.returncode, 2)
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src), "--package-out"],
                       capture_output=True, text=True)
    check("cli incomplete --package-out exit 2", r.returncode, 2)

# 11. Dataset packager: files, hashes, row counts, card, determinism.
pkg = inventory.package_texts(inv)
check("package file set", sorted(pkg),
      ["README.md", "inventory.csv", "inventory.json", "manifest.json"])
check("package csv exact", pkg["inventory.csv"], expected_csv)
check("package csv rows = count+1", pkg["inventory.csv"].count("\n"), inv["count"] + 1)
pkg_json = json.loads(pkg["inventory.json"])
check("package json count vs fixture", pkg_json["count"], 2)
check("package json stats vs fixture", pkg_json["stats"],
      {"entries_seen": 4, "skipped_no_id": 2, "duplicates_removed": 1})
check("package json equals inventory", pkg_json, inv)
manifest = json.loads(pkg["manifest.json"])
check("manifest tag/count/stats", (manifest["tag"], manifest["count"], manifest["stats"]),
      ("mcp-server", 2, inv["stats"]))
check("manifest file set (excludes itself)", sorted(manifest["files"]),
      ["README.md", "inventory.csv", "inventory.json"])
for name in sorted(manifest["files"]):
    text = pkg[name]
    check("manifest sha256 %s" % name, manifest["files"][name]["sha256"],
          hashlib.sha256(text.encode("utf-8")).hexdigest())
    check("manifest bytes %s" % name, manifest["files"][name]["bytes"],
          len(text.encode("utf-8")))
card = pkg["README.md"]
check("card names mcp-server filter", "exact tag `mcp-server`" in card, True)
check("card names UNTESTED live fetch", "UNTESTED live fetch" in card, True)
check("card has dataset-card frontmatter", card.startswith("---\n"), True)
check("card points at inventory.csv", "path: inventory.csv" in card, True)
check("card counts match fixture", "- records: 2" in card and "- entries_seen: 4" in card, True)
check("package deterministic", inventory.package_texts(inventory.build_inventory([payload])), pkg)
check("package custom title", inventory.package_texts(inv, "My\n Title   X")["README.md"].splitlines()[10], "# My Title X")
empty_pkg = inventory.package_texts(none_inv)
check("empty package csv rows", empty_pkg["inventory.csv"].count("\n"), 1)
check("empty package json count", json.loads(empty_pkg["inventory.json"])["count"], 0)
check("empty manifest hashes ok",
      json.loads(empty_pkg["manifest.json"])["files"]["inventory.csv"]["sha256"],
      hashlib.sha256(empty_pkg["inventory.csv"].encode("utf-8")).hexdigest())

# 11b. Custom/default/blank titles: verbatim heading, default only when blank/None.
default_heading = "# " + inventory.DEFAULT_TITLE
check("title default constant", inventory.DEFAULT_TITLE,
      "Hugging Face Spaces tagged mcp-server - inventory")
# custom via package_texts: exact title, heading is first line after frontmatter
custom_card = inventory.package_texts(inv, "My Title X")["README.md"]
check("custom title heading verbatim", heading(custom_card), "# My Title X")
check("custom title at splitlines[10]", custom_card.splitlines()[10], "# My Title X")
check("custom title line 9 frontmatter close", custom_card.splitlines()[9], "---")
check("custom title padded trimmed", heading(inventory.package_texts(inv, "  My Title X  ")["README.md"]), "# My Title X")
check("custom title via dataset_card_text", heading(inventory.dataset_card_text(inv, "My Title X")), "# My Title X")
# default: omitted and explicit None
check("default title omitted heading", heading(card), default_heading)
check("default title None heading", heading(inventory.package_texts(inv, None)["README.md"]), default_heading)
check("default title None at splitlines[10]", inventory.package_texts(inv, None)["README.md"].splitlines()[10], default_heading)
# blank: empty, spaces, newlines/tabs only -> default
for blank in ("", "   ", "\n  \t\n"):
    check("blank title %r -> default" % blank,
          heading(inventory.package_texts(inv, blank)["README.md"]), default_heading)
# write_package honours custom, default and blank titles on disk
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    d1 = td / "custom"; inventory.write_package(inv, d1, "My Title X")
    check("write_package custom heading", heading((d1 / "README.md").read_text(encoding="utf-8")), "# My Title X")
    check("write_package custom at [10]", (d1 / "README.md").read_text(encoding="utf-8").splitlines()[10], "# My Title X")
    d2 = td / "default"; inventory.write_package(inv, d2)
    check("write_package default heading", heading((d2 / "README.md").read_text(encoding="utf-8")), default_heading)
    d3 = td / "blank"; inventory.write_package(inv, d3, "   ")
    check("write_package blank -> default", heading((d3 / "README.md").read_text(encoding="utf-8")), default_heading)
    wm = json.loads((d1 / "manifest.json").read_text(encoding="utf-8"))
    check("write_package custom manifest sha", wm["files"]["README.md"]["sha256"],
          hashlib.sha256((d1 / "README.md").read_bytes()).hexdigest())

# 12. CLI --package-out writes the same four files to a temp dir.
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "in.json"
    src.write_text(json.dumps(payload), encoding="utf-8")
    outdir = td / "pkg" / "nested"
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src),
                        "--package-out", str(outdir)],
                       capture_output=True, text=True)
    check("cli package exit 0", r.returncode, 0)
    check("cli package stdout empty", r.stdout, "")
    written = {p.name: p.read_text(encoding="utf-8") for p in sorted(outdir.iterdir())}
    check("cli package files match package_texts", written, pkg)
    wm = json.loads(written["manifest.json"])
    check("cli package manifest sha csv", wm["files"]["inventory.csv"]["sha256"],
          hashlib.sha256(written["inventory.csv"].encode("utf-8")).hexdigest())
    # CLI --title custom and blank
    out2 = td / "titled"
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src),
                        "--package-out", str(out2), "--title", "My Title X"],
                       capture_output=True, text=True)
    check("cli --title custom exit 0", r.returncode, 0)
    check("cli --title custom heading", heading((out2 / "README.md").read_text(encoding="utf-8")), "# My Title X")
    check("cli --title custom at [10]", (out2 / "README.md").read_text(encoding="utf-8").splitlines()[10], "# My Title X")
    out3 = td / "blanktitle"
    r = subprocess.run([sys.executable, str(HERE / "inventory.py"), str(src),
                        "--package-out", str(out3), "--title", "   "],
                       capture_output=True, text=True)
    check("cli --title blank exit 0", r.returncode, 0)
    check("cli --title blank -> default", heading((out3 / "README.md").read_text(encoding="utf-8")), default_heading)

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
