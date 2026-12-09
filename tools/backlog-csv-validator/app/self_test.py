"""app/self_test.py - runs with no arguments, no network, no sockets.

Imports the page handler and checks the good/bad/empty CSV results,
plus the 400/404/405/413 routes. Exits 0 and prints SELFTEST PASS only
when every check passes.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import server

GOOD = """id,title,category,status,priority
b-001,Check a model card link,model-card,todo,high
b-002,Check a dataset description,dataset,doing,medium
b-003,Check a demo space,space,todo,low
b-004,Translate the docs page,docs,done,medium
b-005,Verify the model license,model-card,doing,high
b-006,Backfill a missing status,dataset,,low
"""

BAD = """id,title,category,status,priority
b-101,Only four fields,model-card,todo
b-102,,dataset,doing,medium
b-103,Duplicate id here,space,done,low
b-103,Duplicate id again,docs,todo,high
"""

EDGE = """id,title,category,status,priority

" b-201 ","Check, a card",model-card,todo,high
b-202,"Another title",dataset,doing,medium

b-203,Plain title,space,done,low
"""

checks = []


def check(name, got, want):
    checks.append((name, got == want, got, want))


def body_status(method, path, body=b"", content_type="", want_status=200):
    status, ctype, out = server.handle(method, path, body, content_type)
    check("status %s %s" % (method, path), status, want_status)
    return out


# 1. good CSV: exact counts.
r = server.analyze_text(GOOD)
check("good ok", r["ok"], True)
check("good rows", r["total_rows"], 6)
check("good columns", r["columns"],
      ["id", "title", "category", "status", "priority"])
check("good category_counts", r["category_counts"],
      {"dataset": 2, "docs": 1, "model-card": 2, "space": 1})
check("good status_counts", r["status_counts"],
      {"(blank)": 1, "doing": 2, "done": 1, "todo": 2})
check("good errors", r["errors"], [])

# 2. bad CSV: exact errors.
r = server.analyze_text(BAD)
check("bad ok", r["ok"], False)
check("bad errors", r["errors"], [
    "row 1 has 4 columns, header has 5",
    "row 2 has a blank title",
    "row 4 has duplicate id b-103",
])
check("bad rows", r["total_rows"], 4)

# 3. empty CSV and a header-only CSV.
r = server.analyze_text("")
check("empty ok", r["ok"], False)
check("empty errors", r["errors"], ["empty input: no header row"])
check("empty rows", r["total_rows"], 0)
r = server.analyze_text("id,title,category,status,priority\n")
check("header-only ok", r["ok"], True)
check("header-only rows", r["total_rows"], 0)

# 4. missing required column.
r = server.analyze_text("category,status\nmodel-card,todo\n")
check("missing id+title", r["errors"],
      ["missing required column: id", "missing required column: title"])

# 5. blank lines skipped, ids trimmed, no duplicate from padding.
r = server.analyze_text(EDGE)
check("edge ok", r["ok"], True)
check("edge rows", r["total_rows"], 3)
check("edge text", r["errors"], [])

# 6. HTML escaping of pasted text.
r = server.analyze_text('id,title\nb-301,"<script>x</script>"\n')
check("escape source ok", r["ok"], True)
status, ctype, out = server.handle(
    "POST", "/check", b"csv=id,title%0Ab-301,%3Cscript%3Ex%3C%2Fscript%3E",
    "application/x-www-form-urlencoded")
text = out.decode("utf-8")
check("form status", status, 200)
check("script tag escaped", "<script>x</script>" not in text, True)
check("escaped text present", "&lt;script&gt;" in text, True)

# 7. JSON API body.
payload = json.dumps({"csv": GOOD}).encode("utf-8")
out = body_status("POST", "/api/check", payload, "application/json")
api = json.loads(out.decode("utf-8"))
check("api rows", api["total_rows"], 6)
check("api category_counts", api["category_counts"],
      {"dataset": 2, "docs": 1, "model-card": 2, "space": 1})
check("api ok", api["ok"], True)

# 8. raw body (no content type).
out = body_status("POST", "/api/check", GOOD.encode("utf-8"))
check("raw rows", json.loads(out.decode("utf-8"))["total_rows"], 6)

# 9. form body missing the csv field -> 400.
out = body_status("POST", "/api/check", b"other=1",
                  "application/x-www-form-urlencoded", want_status=400)
check("400 text", out.decode("utf-8").startswith("bad request:"), True)

# 10. bad JSON body -> 400.
out = body_status("POST", "/api/check", b"{not json",
                  "application/json", want_status=400)

# 11. routes.
body_status("GET", "/")
out = body_status("GET", "/")
check("index has form", b"<form" in out, True)
body_status("GET", "/nope", want_status=404)
body_status("POST", "/", want_status=405)
body_status("GET", "/check", want_status=405)
body_status("POST", "/api/check", b"x" * (server.MAX_BYTES + 1),
            "text/plain", want_status=413)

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
