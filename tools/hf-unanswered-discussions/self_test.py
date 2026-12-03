#!/usr/bin/env python3
"""Self-test for hf_unanswered_discussions. No network. Exit 0 only if all pass."""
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
DETAIL_1 = {"num": 1, "title": "How to use the demo?", "status": "open",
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

    if fails:
        print("%d check(s) failed" % len(fails))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
