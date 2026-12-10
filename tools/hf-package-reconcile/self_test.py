# self_test.py - no arguments, no network. Exits 0 only if every check passes.
#
# Builds a passing fixture package in a temp dir, then mutates one thing at a
# time (one failing case per check) and asserts the right FAIL line and code.
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reconcile

checks = []


def check(name, got, want):
    checks.append((name, got == want, got, want))


TAG = "mcp-server"
FIELDS = reconcile.CSV_FIELDS


def space(sid, tags=None, likes=1):
    return {
        "id": sid,
        "author": sid.split("/", 1)[0] if "/" in sid else "",
        "sdk": "docker",
        "pipeline_tag": "",
        "tags": tags if tags is not None else [TAG],
        "likes": likes,
        "downloads": 0,
        "createdAt": "",
        "lastModified": "2026-01-01T00:00:00.000Z",
        "private": False,
        "space_url": "https://huggingface.co/spaces/" + sid,
    }


def csv_text(spaces):
    lines = [",".join(FIELDS)]
    for r in spaces:
        lines.append(",".join([
            r["id"], r["author"], r["sdk"], r["pipeline_tag"],
            ";".join(r["tags"]), str(r["likes"]), str(r["downloads"]),
            r["createdAt"], r["lastModified"],
            "true" if r["private"] else "false", r["space_url"]]))
    return "\n".join(lines) + "\n"


def card(spaces, n=None):
    return ("---\nlicense: cc-by-4.0\n---\n\n# Fixture\n\n"
            "- Rows: %d\n" % (len(spaces) if n is None else n))


def manifest_for(files):
    return {"tag": TAG, "count": 0, "files": {
        name: {"sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob)}
        for name, blob in files.items()}}


def build_pkg(root, spaces=None, card_n=None, csv_rows=None, json_spaces=None,
              manifest_files=None, manifest_extra=None):
    spaces = spaces if spaces is not None else FIXTURE
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    inv = {"tag": TAG, "count": len(spaces),
           "spaces": json_spaces if json_spaces is not None else spaces,
           "stats": {"entries_seen": len(spaces) + 1, "skipped_no_id": 0,
                     "duplicates_removed": 0}}
    csv_txt = csv_text(csv_rows if csv_rows is not None else spaces)
    json_txt = json.dumps(inv, indent=2, sort_keys=True) + "\n"
    readme_txt = card(spaces, card_n)
    (root / "inventory.csv").write_text(csv_txt, encoding="utf-8")
    (root / "inventory.json").write_text(json_txt, encoding="utf-8")
    (root / "README.md").write_text(readme_txt, encoding="utf-8")
    man = manifest_for({"inventory.csv": csv_txt.encode("utf-8"),
                        "inventory.json": json_txt.encode("utf-8"),
                        "README.md": readme_txt.encode("utf-8")})
    man["count"] = len(spaces)
    if manifest_files is not None:
        man["files"] = manifest_files(man["files"])
    if manifest_extra:
        man.update(manifest_extra)
    (root / "manifest.json").write_text(
        json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return root


FIXTURE = [space("alice/mcp-one"), space("bob/mcp-two"), space("carol/mcp-three")]
RAW = [space("alice/mcp-one"), space("bob/mcp-two"), space("carol/mcp-three"),
       {"id": "dave/plain", "tags": ["demo"]}]


def run(pkg, raw=None, subset=False):
    return reconcile.reconcile(str(pkg), str(raw) if raw else None, subset)


def statuses(pkg, raw=None, subset=False):
    ok, res = run(pkg, raw, subset)
    return ok, {name: passed for name, passed, _ in res}


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    raw = td / "raw.json"
    raw.write_text(json.dumps(RAW), encoding="utf-8")

    # --- passing case ----------------------------------------------------
    pkg = build_pkg(td / "pass")
    ok, res = run(pkg, raw)
    check("pass ok", ok, True)
    check("pass names", [n for n, _, _ in res],
          ["manifest", "inventory-json", "csv-vs-json", "readme-rows", "raw-list"])
    check("pass all true", [p for _, p, _ in res], [True] * 5)
    ok2, res_sub = run(pkg, raw, subset=True)
    check("pass subset ok", ok2, True)
    # a raw save missing a non-csv entry is fine, csv is a subset of json
    ok3, _ = run(build_pkg(td / "pass2", spaces=FIXTURE[:2]), raw)
    check("pass 2 rows", ok3, True)

    # --- failing: manifest ------------------------------------------------
    p = build_pkg(td / "f_manifest")
    bad = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    bad["files"]["inventory.csv"]["sha256"] = "00" * 32
    (p / "manifest.json").write_text(json.dumps(bad, indent=2, sort_keys=True), encoding="utf-8")
    ok, st = statuses(p, raw)
    check("manifest fail ok", ok, False)
    check("manifest fail flag", st["manifest"], False)
    check("later checks still ran", st["csv-vs-json"], True)

    p = build_pkg(td / "f_bytes")
    bad = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    bad["files"]["README.md"]["bytes"] += 1
    (p / "manifest.json").write_text(json.dumps(bad, indent=2, sort_keys=True), encoding="utf-8")
    ok, st = statuses(p, raw)
    check("manifest bytes fail", st["manifest"], False)

    # --- failing: inventory-json -----------------------------------------
    p = build_pkg(td / "f_json_dup", json_spaces=[FIXTURE[0], FIXTURE[0], FIXTURE[1]])
    ok, st = statuses(p, raw)
    check("json dup ids fail", st["inventory-json"], False)
    check("json dup not just csv", st["csv-vs-json"], False)

    p = build_pkg(td / "f_json_untagged",
                  json_spaces=[space("alice/mcp-one", tags=["dem"]), FIXTURE[1], FIXTURE[2]])
    ok, st = statuses(p, raw)
    check("json untagged fail", st["inventory-json"], False)

    p = build_pkg(td / "f_json_sort",
                  json_spaces=[FIXTURE[1], FIXTURE[0], FIXTURE[2]])
    ok, st = statuses(p, raw)
    check("json unsorted fail", st["inventory-json"], False)

    p = build_pkg(td / "f_json_count", spaces=FIXTURE)
    doc = json.loads((p / "inventory.json").read_text(encoding="utf-8"))
    doc["count"] = len(FIXTURE) + 1
    (p / "inventory.json").write_text(json.dumps(doc, indent=2, sort_keys=True), encoding="utf-8")
    # rebuild manifest to not confuse the manifest check first
    man = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    blob = (p / "inventory.json").read_bytes()
    man["files"]["inventory.json"] = {"sha256": hashlib.sha256(blob).hexdigest(),
                                      "bytes": len(blob)}
    (p / "manifest.json").write_text(json.dumps(man, indent=2, sort_keys=True), encoding="utf-8")
    ok, st = statuses(p, raw)
    check("json count fail", st["inventory-json"], False)

    p = build_pkg(td / "f_json_float")
    doc = json.loads((p / "inventory.json").read_text(encoding="utf-8"))
    doc["spaces"][0]["likes"] = 1.5
    (p / "inventory.json").write_text(json.dumps(doc, indent=2, sort_keys=True), encoding="utf-8")
    man = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    blob = (p / "inventory.json").read_bytes()
    man["files"]["inventory.json"] = {"sha256": hashlib.sha256(blob).hexdigest(),
                                      "bytes": len(blob)}
    (p / "manifest.json").write_text(json.dumps(man, indent=2, sort_keys=True), encoding="utf-8")
    ok, st = statuses(p, raw)
    check("json float likes fail", st["inventory-json"], False)

    # --- failing: csv-vs-json --------------------------------------------
    p = build_pkg(td / "f_csv", csv_rows=[FIXTURE[0], FIXTURE[2]])
    ok, st = statuses(p, raw)
    check("csv row mismatch fail", st["csv-vs-json"], False)

    p = build_pkg(td / "f_csv_order", csv_rows=[FIXTURE[1], FIXTURE[0], FIXTURE[2]])
    ok, st = statuses(p, raw)
    check("csv order fail", st["csv-vs-json"], False)

    # --- failing: readme-rows --------------------------------------------
    p = build_pkg(td / "f_card", card_n=99)
    ok, st = statuses(p, raw)
    check("card rows fail", st["readme-rows"], False)

    p = build_pkg(td / "f_card_missing")
    (p / "README.md").write_text("# Fixture\n\nno rows line\n", encoding="utf-8")
    man = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    blob = (p / "README.md").read_bytes()
    man["files"]["README.md"] = {"sha256": hashlib.sha256(blob).hexdigest(),
                                 "bytes": len(blob)}
    (p / "manifest.json").write_text(json.dumps(man, indent=2, sort_keys=True), encoding="utf-8")
    ok, st = statuses(p, raw)
    check("card line missing fail", st["readme-rows"], False)

    # --- failing: raw-list ------------------------------------------------
    dup = RAW + [space("bob/mcp-two")]
    r = td / "raw_dup.json"
    r.write_text(json.dumps(dup), encoding="utf-8")
    p = build_pkg(td / "f_raw_dup")
    ok, st = statuses(p, r)
    check("raw dup fail", st["raw-list"], False)

    missing = [s for s in RAW if s["id"] != "carol/mcp-three"]
    r = td / "raw_missing.json"
    r.write_text(json.dumps(missing), encoding="utf-8")
    ok, st = statuses(p, r)
    check("raw missing id fail", st["raw-list"], False)

    stripped = [dict(s) if s.get("id") != "bob/mcp-two" else
                {"id": "bob/mcp-two", "tags": ["demo"]} for s in RAW]
    r = td / "raw_notag.json"
    r.write_text(json.dumps(stripped), encoding="utf-8")
    ok, st = statuses(p, r)
    check("raw untagged fail", st["raw-list"], False)

    # --- CLI -------------------------------------------------------------
    p = build_pkg(td / "cli")
    exe = subprocess.run([sys.executable, str(HERE / "reconcile.py"), str(p),
                          "--raw-list", str(raw)], capture_output=True, text=True,
                         timeout=60)
    check("cli exit 0", exe.returncode, 0)
    check("cli prints 5 PASS", exe.stdout.count("PASS "), 5)
    check("cli no FAIL", "FAIL " in exe.stdout, False)

    p = build_pkg(td / "cli_bad")
    bad = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    bad["files"]["inventory.csv"]["sha256"] = "11" * 32
    (p / "manifest.json").write_text(json.dumps(bad, indent=2, sort_keys=True), encoding="utf-8")
    exe = subprocess.run([sys.executable, str(HERE / "reconcile.py"), str(p)],
                         capture_output=True, text=True, timeout=60)
    check("cli fail exit 1", exe.returncode, 1)
    check("cli fail message", "FAIL manifest" in exe.stdout, True)

    exe = subprocess.run([sys.executable, str(HERE / "reconcile.py"),
                          str(td / "does-not-exist")], capture_output=True,
                         text=True, timeout=60)
    check("cli missing dir exit 2", exe.returncode, 2)
    check("cli missing dir stderr", "error:" in exe.stderr, True)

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
