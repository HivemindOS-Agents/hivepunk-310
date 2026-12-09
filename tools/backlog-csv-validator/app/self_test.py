"""app/self_test.py - runs with no arguments, no network, no sockets.

Imports the page handler and checks the good/bad/empty CSV results,
malformed quoting, duplicate/blank headers, oversize rejection, and
wrong-method/unknown-route errors via in-process handle() calls.
Exits 0 and prints SELFTEST PASS only when every check passes.
The live serve() socket path is UNTESTED here.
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


def api_of(text):
    out = body_status("POST", "/api/check", text.encode("utf-8"))
    return json.loads(out.decode("utf-8"))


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

# 11. routes (basic).
body_status("GET", "/")
out = body_status("GET", "/")
check("index has form", b"<form" in out, True)
body_status("GET", "/nope", want_status=404)
body_status("POST", "/", want_status=405)
body_status("GET", "/check", want_status=405)
body_status("POST", "/api/check", b"x" * (server.MAX_BYTES + 1),
            "text/plain", want_status=413)

# 12. malformed CSV quoting: unterminated quote, via analyze and API.
r = server.analyze_text('id,title,category,status\nb-401,"unterminated,title,todo\n')
check("unterm-quote ok", r["ok"], False)
check("unterm-quote rows", r["total_rows"], 0)
check("unterm-quote columns", r["columns"], [])
check("unterm-quote error prefix",
      bool(r["errors"]) and r["errors"][0].startswith("cannot parse CSV:"), True)
check("unterm-quote counts", (r["category_counts"], r["status_counts"]), ({}, {}))
r = server.analyze_text('"id,title\nb-402,Plain\n')
check("unterm-header ok", r["ok"], False)
check("unterm-header error prefix",
      bool(r["errors"]) and r["errors"][0].startswith("cannot parse CSV:"), True)
api = api_of('id,title\nb-403,"bad\n')
check("unterm api ok", api["ok"], False)
check("unterm api error prefix", api["errors"][0].startswith("cannot parse CSV:"), True)
# A correctly quoted embedded quote/newline still parses.
r = server.analyze_text('id,title\nb-404,"say ""hi""\nspanning lines"\n')
check("quoted-newline ok", r["ok"], True)
check("quoted-newline rows", r["total_rows"], 1)

# 13. duplicate headers.
r = server.analyze_text("id,title,category,id\nb-501,T,model-card,b-501\n")
check("dup-header ok", r["ok"], False)
check("dup-header errors", r["errors"], ["duplicate column: id"])
check("dup-header rows", r["total_rows"], 1)
check("dup-header counts", (r["category_counts"], r["status_counts"]), ({}, {}))
r = server.analyze_text(" id ,title, id ,title\nb-502,T,x,y\n")
check("dup-header padded errors", r["errors"],
      ["duplicate column: id", "duplicate column: title"])
r = server.analyze_text("id,title,id,id\nb-503,T,x,y\n")
check("dup-header reported once", r["errors"], ["duplicate column: id"])

# 14. blank headers (incl. whitespace-only), combined with dup/missing.
r = server.analyze_text("id,,category\nb-601,T,model-card\n")
check("blank-header ok", r["ok"], False)
check("blank-header errors", r["errors"],
      ["blank column name at position 2", "missing required column: title"])
r = server.analyze_text("id, ,title\nb-602,T,X\n")
check("ws-header errors", r["errors"], ["blank column name at position 2"])
r = server.analyze_text(",,title,title\nb-603,T,X,Y\n")
check("blank+dup+missing errors", r["errors"], [
    "blank column name at position 1",
    "blank column name at position 2",
    "duplicate column: title",
    "missing required column: id",
])
check("blank+dup columns", r["columns"], ["", "", "title", "title"])
api = api_of("id,,title\nb-604,T,X\n")
check("blank-header api ok", api["ok"], False)
check("blank-header api errors", api["errors"], ["blank column name at position 2"])

# 15. empty-input variants, direct and via handlers.
for label, txt in [("empty-str", ""), ("empty-newlines", "\n\n"),
                   ("empty-ws", "   \n  \n"), ("empty-bom", "\ufeff"),
                   ("empty-bom-nl", "\ufeff\n")]:
    r = server.analyze_text(txt)
    check(label + " ok", r["ok"], False)
    check(label + " errors", r["errors"], ["empty input: no header row"])
    check(label + " rows", r["total_rows"], 0)
api = api_of("")
check("empty api ok", api["ok"], False)
check("empty api errors", api["errors"], ["empty input: no header row"])
out = body_status("POST", "/api/check", b"", "application/x-www-form-urlencoded")
check("empty form body 400", out.decode("utf-8").startswith("bad request:"), True)
out = body_status("POST", "/check", b"csv=",
                  "application/x-www-form-urlencoded")
check("empty form field shows error",
      b"empty input: no header row" in out, True)

# 16. oversize: boundary accepted, +1 rejected, precedence.
prefix, suffix = "id,title\nb-900,", "\n"
pad = server.MAX_BYTES - len(prefix) - len(suffix)
exact = (prefix + "x" * pad + suffix).encode("utf-8")
check("exact-size len", len(exact), server.MAX_BYTES)
out = body_status("POST", "/api/check", exact)
check("exact-size ok", json.loads(out.decode("utf-8"))["ok"], True)
out = body_status("POST", "/api/check", exact + b"x", want_status=413)
check("oversize text", out.decode("utf-8"), "input too large")
body_status("POST", "/check", b"x" * (server.MAX_BYTES + 1), want_status=413)
# Oversize beats bad-JSON parsing.
body_status("POST", "/api/check", b"{bad" + b"x" * server.MAX_BYTES,
            "application/json", want_status=413)
# Wrong method beats oversize; unknown route beats oversize.
body_status("GET", "/check", b"x" * (server.MAX_BYTES + 1), want_status=405)
body_status("POST", "/nope", b"x" * (server.MAX_BYTES + 1), want_status=404)
body_status("GET", "/", b"x" * (server.MAX_BYTES + 1))

# 17. wrong-method / unknown-route matrix via handle().
for m in ("POST", "PUT", "DELETE", "PATCH", "HEAD"):
    out = body_status(m, "/", want_status=405)
for m in ("GET", "PUT", "DELETE", "PATCH", "HEAD"):
    body_status(m, "/check", want_status=405)
    body_status(m, "/api/check", want_status=405)
for m in ("GET", "POST", "PUT", "DELETE"):
    out = body_status(m, "/nope", want_status=404)
check("404 text", out.decode("utf-8"), "not found")
body_status("GET", "/check/extra", want_status=404)
body_status("POST", "/api", want_status=404)
body_status("GET", "?x=1".replace("?x=1", "/?x=1"))
body_status("GET", "/nope?x=1", want_status=404)
api = json.loads(body_status(
    "POST", "/api/check?x=1", GOOD.encode("utf-8")).decode("utf-8"))
check("query-string api rows", api["total_rows"], 6)
out = body_status("PUT", "/check", want_status=405)
check("405 text", out.decode("utf-8"), "method not allowed")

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
