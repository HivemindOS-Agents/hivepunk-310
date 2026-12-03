#!/usr/bin/env python3
"""Self-test for hf_unanswered_discussions. No network. Exit 0 only if all pass."""
import contextlib
import csv
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hf_unanswered_discussions as H  # noqa: E402

LIST_PAYLOAD = [
    {"num": 1, "title": "How to use the demo?", "status": "open",
     "author": {"user": "alice"}, "createdAt": "2024-01-01T00:00:00Z"},
    {"num": 2, "title": "Add a new model", "status": "open",
     "author": {"user": "bob"}, "numComments": 3},
    {"num": 3, "title": "Old question", "status": "closed",
     "author": {"user": "carol"}, "numComments": 0},
    {"num": 4, "title": "No comment data", "status": "open",
     "author": "dave"},
]
DETAIL_1 = {"num": 1, "title": "How to use the demo?, please", "status": "open",
            "author": {"user": "alice"}, "comments": []}
DETAIL_2 = {"num": 2, "title": "Add a new model", "status": "open",
            "author": {"user": "bob"},
            "comments": [{"author": {"user": "bob"}, "content": "bump"},
                         {"author": {"user": "maintainer"}, "content": "thanks"}]}

fails = []


def check(name, cond):
    if not cond:
        fails.append(name)
    print(("ok   " if cond else "FAIL ") + name)


def main():
    check("repo parse", H.parse_repo("huggingface/moe-blogpost") == ("huggingface", "moe-blogpost"))
    for bad in ("no-slash", "a/b/c", "/x", "a/", ""):
        try:
            H.parse_repo(bad)
            check("repo rejects %r" % bad, False)
        except ValueError:
            check("repo rejects %r" % bad, True)
    url = H.discussions_url("huggingface/moe-blogpost", "spaces")
    check("list url for demo repo", url == "https://huggingface.co/api/spaces/huggingface/moe-blogpost/discussions")
    check("single url discussions/1", H.discussions_url("huggingface/moe-blogpost", "spaces", num=1).endswith("/discussions/1"))
    check("model url", "/api/models/" in H.discussions_url("o/n", "model"))
    check("dataset url", "/api/datasets/" in H.discussions_url("o/n", "dataset"))
    try:
        H.discussions_url("o/n", "bogus")
        check("bad repo-type rejected", False)
    except ValueError:
        check("bad repo-type rejected", True)
    check("extract list", H.extract_list(LIST_PAYLOAD) == LIST_PAYLOAD)
    check("extract wrapped list", H.extract_list({"discussions": LIST_PAYLOAD}) == LIST_PAYLOAD)
    check("extract detail wrapped", H.extract_detail({"discussion": DETAIL_1}) == DETAIL_1)
    try:
        H.extract_list({"nope": 1})
        check("bad list payload rejected", False)
    except ValueError:
        check("bad list payload rejected", True)
    records = [H.normalize(t) for t in LIST_PAYLOAD]
    rec1 = H.normalize(LIST_PAYLOAD[0], DETAIL_1)
    rec2 = H.normalize(LIST_PAYLOAD[1], DETAIL_2)
    by_num = {r["num"]: r for r in records}
    check("closed excluded", not H.is_open(by_num[3]))
    check("list-only #1 unknown", H.answered_state(by_num[1]) is None)
    check("list-only #2 answered by count", H.answered_state(by_num[2]) is True)
    check("detail #1 unanswered", H.answered_state(rec1) is False)
    check("detail #2 answered (other author)", H.answered_state(rec2) is True)
    only_op = H.normalize({"num": 9, "status": "open", "author": "eve",
                           "comments": [{"author": "eve", "content": "edit"}]})
    check("only-OP comments = unanswered", H.answered_state(only_op) is False)
    enriched = [rec1, rec2, by_num[3], by_num[4]]
    got = [r["num"] for r in H.unanswered(enriched)]
    check("unanswered = [#1] only", got == [1])
    got_u = [r["num"] for r in H.unanswered(enriched, include_unknown=True)]
    check("include_unknown adds #4", got_u == [1, 4])
    def fake_opener(u):
        if u.endswith("/discussions/1"):
            return DETAIL_1, None
        return LIST_PAYLOAD, None
    payload, nxt = H.fetch_json("http://x/discussions/1", opener=fake_opener)
    check("injected opener detail", payload == DETAIL_1 and nxt is None)
    check("fetch_all via opener", len(H.fetch_all("http://x/discussions", opener=fake_opener)) == 4)
    check("next link parse", H._next_link('<http://x?p=2>; rel="next"') == "http://x?p=2")
    txt = H.format_text([rec1], "huggingface/moe-blogpost", "spaces")
    check("text output mentions #1", "#1" in txt and "How to use the demo?" in txt)

    # --- machine-readable export: summary, JSON, CSV, render dispatch ---
    summary = H.build_summary(enriched)
    check("summary counts", summary == {"total": 4, "open": 3, "answered": 1, "unanswered": 1, "unknown": 1, "closed": 1})
    check("summary empty", H.build_summary([]) == {"total": 0, "open": 0, "answered": 0, "unanswered": 0, "unknown": 0, "closed": 0})
    txt_s = H.format_text([rec1], "r", "spaces", summary)
    check("text summary line", "Summary:" in txt_s and "unanswered=1" in txt_s and "unknown=1" in txt_s)
    check("text no summary by default", "Summary:" not in txt)

    j = H.format_json([rec1], "huggingface/moe-blogpost", "spaces", summary)
    parsed = json.loads(j)  # must be valid JSON
    check("json parses", parsed["count"] == 1 and parsed["discussions"][0]["num"] == 1)
    check("json summary", parsed["summary"]["unanswered"] == 1 and parsed["summary"]["answered"] == 1)
    check("json repo fields", parsed["repo"] == "huggingface/moe-blogpost" and parsed["repo_type"] == "spaces")
    j_no = json.loads(H.format_json([rec1], "r", "spaces"))
    check("json omits summary by default", "summary" not in j_no)

    c = H.format_csv([rec1, by_num[4]], summary)
    rows = list(csv.reader(io.StringIO(c)))
    header_idx = next(i for i, r in enumerate(rows) if r and r[0] == "num")
    check("csv header", rows[header_idx] == H.CSV_FIELDS)
    check("csv summary comment", c.startswith("# Summary:") and "total=4" in c.splitlines()[0])
    data_rows = [r for r in rows[header_idx + 1:] if r]
    check("csv row count", len(data_rows) == 2)
    check("csv comma title quoted", any("How to use the demo?, please" in str(r) for r in data_rows))
    check("csv answered_state", data_rows[0][-1] == "unanswered" and data_rows[1][-1] == "unknown")
    check("csv no summary by default", not H.format_csv([rec1]).startswith("#"))
    check("render dispatch json", json.loads(H.render_output([rec1], "r", "spaces", "json"))["count"] == 1)
    check("render dispatch csv", H.render_output([rec1], "r", "spaces", "csv").startswith("num,"))
    check("render dispatch text", "Repo: r" in H.render_output([rec1], "r", "spaces", "text"))
    check("answered_label", H.answered_label(rec1) == "unanswered" and H.answered_label(rec2) == "answered" and H.answered_label(by_num[4]) == "unknown")

    # --- main() end-to-end offline via injected fetchers ---
    orig_all, orig_json = H.fetch_all, H.fetch_json
    try:
        H.fetch_all = lambda url, timeout=20: LIST_PAYLOAD
        H.fetch_json = lambda url, timeout=20: (DETAIL_1 if url.endswith("/1") else DETAIL_2, None)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = H.main(["--repo", "huggingface/moe-blogpost", "--format", "json", "--summary"])
        out = json.loads(buf.getvalue())
        check("main json+summary rc", rc == 0)
        check("main json output", out["count"] == 1 and out["discussions"][0]["num"] == 1)
        check("main json summary", out["summary"]["open"] == 3 and out["summary"]["closed"] == 0)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = H.main(["--repo", "huggingface/moe-blogpost", "--format", "csv", "--summary"])
        check("main csv output", buf.getvalue().startswith("# Summary:") and "num,title" in buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = H.main(["--repo", "huggingface/moe-blogpost", "--json"])
        check("main --json alias", json.loads(buf.getvalue())["count"] == 1)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = H.main(["--repo", "huggingface/moe-blogpost"])
        check("main text default", "#1" in buf.getvalue() and "Summary:" not in buf.getvalue())
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                H.main(["--repo", "huggingface/moe-blogpost", "--format", "yaml"])
            check("main rejects bad --format", False)
        except SystemExit as e:
            check("main rejects bad --format", e.code == 2)
    finally:
        H.fetch_all, H.fetch_json = orig_all, orig_json

    if fails:
        print("%d check(s) failed" % len(fails))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
