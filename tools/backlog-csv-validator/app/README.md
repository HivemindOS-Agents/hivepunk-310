# app/ - local backlog CSV page

A single local web page for pasting backlog CSV text and seeing the
row, category and status counts plus any errors. Stdlib only, binds to
127.0.0.1, uploads nothing, calls nothing, runs no Hugging Face code.

## Usage

~~~
python3 app/server.py
python3 app/server.py --port 9000
python3 app/server.py --help
~~~

Open http://127.0.0.1:8000/ (or the chosen port) in a browser on this
machine, paste CSV covering the header
`id,title,category,status,priority`, and submit. `--port N` changes
the port; `--help` prints usage; an unknown argument or a non-numeric
port exits 2.

## Routes

All routes are served by `handle(method, path, body, content_type)`,
which the self-test calls in-process (no sockets).

- `GET /` - the paste form. Any other method on `/` is 405.
- `POST /check` - HTML result. The body may be a form field `csv`
  (`application/x-www-form-urlencoded`), JSON `{"csv": "..."}`
  (`application/json`), or raw text.
- `POST /api/check` - the same result as JSON.

The JSON result is:

~~~
{"ok": bool, "total_rows": int, "columns": [...],
 "category_counts": {...}, "status_counts": {...}, "errors": [...]}
~~~

A blank category or status counts as `(blank)`. Blank lines are skipped
and ids are trimmed; a leading BOM is stripped. Errors reported
(`ok` false):

- malformed CSV quoting (strict parsing, e.g. an unterminated quote):
  `cannot parse CSV: ...`
- empty input (including whitespace/BOM-only): `empty input: no header row`
- blank header field: `blank column name at position N`
- repeated header name: `duplicate column: NAME` (reported once)
- missing `id` or `title` column
- short/long row, blank id, duplicate id, blank title

Header errors return before row-level counting (counts stay `{}`;
`total_rows` still counts the data rows present). Status codes:
bodies over 1 MB (`MAX_BYTES = 1_000_000`, checked before parsing,
after the method check) get 413; unknown paths 404; wrong methods
405; unreadable bodies 400. Query strings are ignored when routing
(`/api/check?x=1` works, `/nope?x=1` is 404). All pasted text is
HTML-escaped before it is put back on the page.

## Self-test

~~~
python3 app/self_test.py
~~~

Runs with no arguments and no network. It calls `handle()` in-process
(no sockets) and checks: the good CSV counts, a bad CSV's exact
errors, empty-input variants, blank lines/padded ids, HTML escaping,
malformed quoting (unterminated quote in a row/header/API vs. a valid
quoted newline), duplicate and blank headers (including combined
blank+duplicate+missing), the oversize boundary (exactly `MAX_BYTES`
accepted, `MAX_BYTES + 1` rejected on both POST routes, 413 beating
bad JSON but losing to 405/404), and a wrong-method/unknown-route
matrix (POST/PUT/DELETE/PATCH/HEAD on `/`, GET/other on the check
routes, unknown paths, query strings). Exit 0 with `SELFTEST PASS`
only if every check passes.

## Untested

- UNTESTED: the live `serve()` HTTP socket path. The self-test
  exercises `handle()` only, with no sockets; serving, real HTTP
  clients/browsers, and `Content-Length` handling over a socket were
  not run here. Run `python3 app/server.py` locally to confirm.
- UNTESTED until logged: these files have not been run in the step
  that wrote them; they are UNTESTED until HivemindOS logs the
  standalone app self-test output in SELFTEST_OUTPUT.md.
- UNTESTED: the validator's own source was not visible when this was
  written, so `analyze_text()` re-implements the counts from observed
  behaviour and adds strict-quoting/header checks. It has not been
  compared against the validator's output; a reviewer should compare
  the two (the validator may not reject duplicate/blank headers).
- UNTESTED: request/response edge cases beyond the cases above
  (e.g. other HTTP methods in `serve()`, concurrent requests,
  non-UTF-8 bodies over a live socket).
