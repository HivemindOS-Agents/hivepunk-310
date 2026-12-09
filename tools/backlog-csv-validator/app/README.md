# app/ - local backlog CSV page

A single local web page for pasting backlog CSV text and seeing the
row, category and status counts plus any errors. Stdlib only, binds to
127.0.0.1, uploads nothing, calls nothing, runs no Hugging Face code.

## Run

~~~
python3 app/server.py
~~~

Open http://127.0.0.1:8000/ on this machine. `--port N` changes the
port; `--help` prints usage.

## Routes

- `GET /` - the paste form.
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
and ids are trimmed. Errors reported: empty input, a missing `id` or
`title` column, a short/long row, a blank id, a duplicate id, a blank
title. Bodies over 1 MB get 413; unknown paths 404; wrong methods 405;
unreadable bodies 400. All pasted text is HTML-escaped before it is
put back on the page.

## Self-test

~~~
python3 app/self_test.py
~~~

Runs with no arguments and no network. It calls `handle()` in-process
(subject to no system under test, no sockets) and checks the good CSV
counts, a bad CSV's exact errors, the empty-input error, padded ids and
blank lines, HTML escaping, and the 404/405/400/413 routes. Exit 0
with `SELFTEST PASS` only if every check passes.

## Untested

- UNTESTED: none of these files has been run yet. They are UNTESTED
  until HivemindOS logs the self-test output in SELFTEST_OUTPUT.md.
- UNTESTED: the live `serve()` HTTP path - the self-test exercises
  `handle()` only, with no sockets.
- UNTESTED: the validator's own source was not visible when this was
  written, so `analyze_text()` re-implements the counts from observed
  behaviour. It has not been compared against the validator's output;
  a reviewer should compare the two.
- UNTESTED: request and response edge cases beyond the cases above.
