"""app/server.py - local web page for pasting backlog CSV text.

Usage:
    python3 app/server.py [--port 8000]
    then open http://127.0.0.1:8000/ in a browser on this machine.

Stdlib only. Binds to 127.0.0.1 only. Uploads nothing, calls nothing.

Routes (all handled by handle(), which the self-test calls in-process):
  GET  /           paste form
  POST /check      HTML result (body: form field 'csv', JSON {"csv": ...}, or raw text)
  POST /api/check  JSON result, same body forms

Result: total_rows, columns, category_counts, status_counts, errors, ok.
A blank category/status counts as '(blank)'. Blank lines are skipped and
ids are trimmed.

Header/parse errors (ok=False, checked in this order):
  - unparseable CSV (strict quoting, e.g. an unterminated quote):
    'cannot parse CSV: ...'
  - empty input (no header row, incl. whitespace/BOM only)
  - 'blank column name at position N' for each empty header field
  - 'duplicate column: NAME' for each repeated header name (once)
  - 'missing required column: id' / 'missing required column: title'
Header errors return before row counting beyond total_rows.

Status codes from handle(): 200 ok, 400 unreadable body, 404 unknown
route, 405 wrong method on a known route, 413 body over MAX_BYTES.
Oversize is checked before body parsing (and after the method check
on known routes). The header row is stripped of a leading BOM.

NOTE: analyze_text() re-implements the validator's counts from observed
behaviour (the validator source was not visible when this was written).
UNTESTED against the validator's own output. The live serve() socket
path is UNTESTED by the in-process self-test.
"""
import csv
import html
import io
import json
import sys
import urllib.parse

MAX_BYTES = 1_000_000
BLANK = "(blank)"
REQUIRED = ("id", "title")


def analyze_text(text):
    """Return a result dict for pasted CSV text."""
    errors = []
    result = {"ok": False, "total_rows": 0, "columns": [],
              "category_counts": {}, "status_counts": {}, "errors": errors}
    text = text.lstrip("\ufeff")
    try:
        rows = [r for r in csv.reader(io.StringIO(text, newline=""), strict=True)
                if any(c.strip() for c in r)]
    except csv.Error as exc:
        errors.append("cannot parse CSV: %s" % exc)
        return result
    if not rows:
        errors.append("empty input: no header row")
        return result
    header = [c.strip() for c in rows[0]]
    result["columns"] = header
    data = rows[1:]
    result["total_rows"] = len(data)
    # Blank and duplicate header names, in column order.
    seen_cols = set()
    reported_dups = set()
    for pos, name in enumerate(header, start=1):
        if not name:
            errors.append("blank column name at position %d" % pos)
        elif name in seen_cols:
            if name not in reported_dups:
                errors.append("duplicate column: %s" % name)
                reported_dups.add(name)
        else:
            seen_cols.add(name)
    for req in REQUIRED:
        if req not in header:
            errors.append("missing required column: %s" % req)
    if errors:
        return result
    idx = {name: i for i, name in enumerate(header)}
    width = len(header)
    seen = set()
    cats, stats = {}, {}
    for n, row in enumerate(data, start=1):
        if len(row) != width:
            errors.append("row %d has %d columns, header has %d" % (n, len(row), width))
            continue
        rid = row[idx["id"]].strip()
        if not rid:
            errors.append("row %d has a blank id" % n)
        elif rid in seen:
            errors.append("row %d has duplicate id %s" % (n, rid))
        else:
            seen.add(rid)
        if not row[idx["title"]].strip():
            errors.append("row %d has a blank title" % n)
        if "category" in idx:
            c = row[idx["category"]].strip() or BLANK
            cats[c] = cats.get(c, 0) + 1
        if "status" in idx:
            s = row[idx["status"]].strip() or BLANK
            stats[s] = stats.get(s, 0) + 1
    result["category_counts"] = dict(sorted(cats.items()))
    result["status_counts"] = dict(sorted(stats.items()))
    result["ok"] = not errors
    return result


def _extract_csv(body, content_type):
    """Return csv text from a request body, or raise ValueError."""
    try:
        raw = body.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("body is not valid UTF-8")
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct == "application/json":
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            raise ValueError("body is not valid JSON")
        if not isinstance(obj, dict) or not isinstance(obj.get("csv"), str):
            raise ValueError('JSON body must be {"csv": "..."}')
        return obj["csv"]
    if ct == "application/x-www-form-urlencoded":
        vals = urllib.parse.parse_qs(raw, keep_blank_values=True)
        if "csv" not in vals:
            raise ValueError("form field 'csv' missing")
        return vals["csv"][0]
    return raw


PAGE = ("<!doctype html><html><head><meta charset=\"utf-8\">"
        "<title>Backlog CSV check</title></head><body>"
        "<h1>Backlog CSV check</h1>"
        "<p>Paste backlog CSV text (header: id,title,category,status,priority).</p>"
        "<form method=\"post\" action=\"/check\">"
        "<textarea name=\"csv\" rows=\"14\" cols=\"80\">%s</textarea><br>"
        "<button type=\"submit\">Check</button></form>%s</body></html>")


def _counts_html(title, counts):
    if not counts:
        return "<h3>%s</h3><p>none</p>" % html.escape(title)
    rows = "".join("<tr><td>%s</td><td>%d</td></tr>" % (html.escape(k), v)
                   for k, v in counts.items())
    return "<h3>%s</h3><table border=\"1\">%s</table>" % (html.escape(title), rows)


def render_result(result):
    out = ["<h2>Result: %s</h2>" % ("OK" if result["ok"] else "ERRORS"),
           "<p>Rows: %d</p>" % result["total_rows"],
           "<p>Columns: %s</p>" % html.escape(", ".join(result["columns"]))]
    out.append(_counts_html("Category counts", result["category_counts"]))
    out.append(_counts_html("Status counts", result["status_counts"]))
    if result["errors"]:
        out.append("<h3>Errors</h3><ul>%s</ul>" % "".join(
            "<li>%s</li>" % html.escape(e) for e in result["errors"]))
    return "".join(out)


def handle(method, path, body=b"", content_type=""):
    """Return (status, content_type, body_bytes). No sockets involved."""
    def reply(status, ctype, text):
        return status, ctype, text.encode("utf-8")
    html_t = "text/html; charset=utf-8"
    json_t = "application/json; charset=utf-8"
    path = path.split("?", 1)[0]
    if path == "/":
        if method != "GET":
            return reply(405, "text/plain; charset=utf-8", "method not allowed")
        return reply(200, html_t, PAGE % ("", ""))
    if path in ("/check", "/api/check"):
        if method != "POST":
            return reply(405, "text/plain; charset=utf-8", "method not allowed")
        if len(body) > MAX_BYTES:
            return reply(413, "text/plain; charset=utf-8", "input too large")
        try:
            text = _extract_csv(body, content_type)
        except ValueError as exc:
            return reply(400, "text/plain; charset=utf-8", "bad request: %s" % exc)
        result = analyze_text(text)
        if path == "/api/check":
            return reply(200, json_t, json.dumps(result, sort_keys=True))
        return reply(200, html_t, PAGE % (html.escape(text), render_result(result)))
    return reply(404, "text/plain; charset=utf-8", "not found")


def serve(port=8000):
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def _go(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(length, MAX_BYTES + 1)) if length else b""
            status, ctype, out = handle(method, self.path, body,
                                        self.headers.get("Content-Type", ""))
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            if method != "HEAD":
                self.wfile.write(out)

        def do_GET(self):
            self._go("GET")

        def do_POST(self):
            self._go("POST")

        def do_PUT(self):
            self._go("PUT")

        def do_DELETE(self):
            self._go("DELETE")

        def do_PATCH(self):
            self._go("PATCH")

        def do_HEAD(self):
            self._go("HEAD")

    srv = HTTPServer(("127.0.0.1", port), Handler)
    print("serving on http://127.0.0.1:%d/ (Ctrl-C to stop)" % port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


def main(argv):
    port = 8000
    i = 0
    while i < len(argv):
        if argv[i] == "--port" and i + 1 < len(argv):
            try:
                port = int(argv[i + 1])
            except ValueError:
                print("error: --port needs a number", file=sys.stderr)
                return 2
            i += 2
        elif argv[i] in ("--help", "-h"):
            print(__doc__.strip())
            return 0
        else:
            print("error: unknown argument: %s" % argv[i], file=sys.stderr)
            return 2
    serve(port)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
