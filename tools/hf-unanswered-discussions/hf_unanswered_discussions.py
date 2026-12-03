#!/usr/bin/env python3
"""Fetch open Hugging Face discussion threads and print unanswered ones.

Stdlib only. Read-only GET requests to the public Hugging Face API.
No writes, no posts, no votes. Optional HF_TOKEN env var (read-only token)
is sent as Authorization if set; it is never printed or logged.

Usage:
  python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost
  python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost --num 1
  python3 hf_unanswered_discussions.py --repo <owner/name> --repo-type model --json
  python3 hf_unanswered_discussions.py --repo <owner/name> --no-detail

Exit: 0 ok, 1 network/HTTP/parse error, 2 bad arguments.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "https://huggingface.co/api"
USER_AGENT = "hf-unanswered-discussions/1.0 (stdlib; read-only)"
TYPE_SEGMENTS = {
    "model": "models", "models": "models",
    "dataset": "datasets", "datasets": "datasets",
    "space": "spaces", "spaces": "spaces",
}


def parse_repo(repo):
    if not isinstance(repo, str):
        raise ValueError("repo must be a string")
    repo = repo.strip().strip("/")
    parts = repo.split("/")
    if len(parts) != 2 or not all(parts):
        raise ValueError("repo must be '<owner>/<name>', got %r" % repo)
    if any(p in (".", "..") or any(c.isspace() for c in p) for p in parts):
        raise ValueError("repo has invalid parts: %r" % repo)
    return parts[0], parts[1]


def discussions_url(repo, repo_type="spaces", base=DEFAULT_BASE, num=None):
    owner, name = parse_repo(repo)
    seg = TYPE_SEGMENTS.get(str(repo_type).lower())
    if not seg:
        raise ValueError("repo-type must be model, dataset or space (got %r)" % repo_type)
    url = "%s/%s/%s/%s/discussions" % (
        base.rstrip("/"),
        seg,
        urllib.parse.quote(owner, safe=""),
        urllib.parse.quote(name, safe=""),
    )
    if num is not None:
        if not isinstance(num, int) or num <= 0:
            raise ValueError("discussion number must be a positive int")
        url = "%s/%d" % (url, num)
    return url


def _first(d, keys):
    for k in keys:
        if isinstance(d, dict) and k in d and d[k] is not None:
            return d[k]
    return None


def author_name(a):
    if a is None:
        return "unknown"
    if isinstance(a, str):
        return a
    if isinstance(a, dict):
        for k in ("user", "username", "name", "author", "_id"):
            v = a.get(k)
            if isinstance(v, str) and v:
                return v
            if isinstance(v, dict):
                inner = author_name(v)
                if inner != "unknown":
                    return inner
    return "unknown"


def normalize(t, detail=None):
    """Normalize one raw discussion dict (detail overrides list fields)."""
    src = dict(t) if isinstance(t, dict) else {}
    if isinstance(detail, dict):
        merged = dict(src)
        merged.update(detail)
        src = merged
    status = _first(src, ("status", "state", "discussionStatus"))
    if status is None and "isOpen" in src:
        status = "open" if src.get("isOpen") else "closed"
    status = str(status).lower() if status is not None else "unknown"
    comments = _first(src, ("comments", "posts", "replies"))
    count = _first(src, ("numComments", "commentCount", "numReplies", "replyCount"))
    if count is None and isinstance(comments, list):
        count = len(comments)
    op = author_name(_first(src, ("author", "createdBy", "user")))
    return {
        "num": _first(src, ("num", "number", "id")),
        "title": str(_first(src, ("title", "name")) or "(untitled)"),
        "status": status,
        "author": op,
        "createdAt": _first(src, ("createdAt", "created_at", "updatedAt")),
        "comment_count": count,
        "comments": comments if isinstance(comments, list) else None,
        "raw_status": status,
    }


def is_open(rec):
    return rec.get("status") in ("open", "opened", "active")


def answered_state(rec):
    """True=answered, False=unanswered, None=unknown (no comment data)."""
    comments = rec.get("comments")
    if isinstance(comments, list):
        if not comments:
            return False
        others = [c for c in comments
                  if author_name(_first(c, ("author", "createdBy", "user")) if isinstance(c, dict) else None) != rec.get("author")]
        # A thread whose only comments are by the OP has no reply yet.
        return bool(others)
    count = rec.get("comment_count")
    if isinstance(count, int):
        return count > 0
    return None


def extract_list(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for k in ("discussions", "items", "data", "results"):
            if isinstance(payload.get(k), list):
                return payload[k]
    raise ValueError("discussions response is not a list (keys: %s)" % (", ".join(sorted(payload)) if isinstance(payload, dict) else type(payload).__name__))


def extract_detail(payload):
    if isinstance(payload, dict):
        for k in ("discussion", "data", "result"):
            if isinstance(payload.get(k), dict):
                return payload[k]
        return payload
    raise ValueError("discussion detail is not an object")


def unanswered(records, include_unknown=False):
    out = []
    for r in records:
        if not is_open(r):
            continue
        state = answered_state(r)
        if state is False or (include_unknown and state is None):
            out.append(r)
    def key(r):
        n = r.get("num")
        return n if isinstance(n, int) else 10 ** 18
    return sorted(out, key=key)


def format_text(records, repo, repo_type):
    lines = ["Repo: %s (%s)" % (repo, repo_type),
             "Unanswered open discussions: %d" % len(records)]
    for r in records:
        state = answered_state(r)
        tag = "unanswered" if state is False else "unknown (no comment data)"
        lines.append("#%s [%s] %s by %s" % (r.get("num"), tag, r.get("title"), r.get("author")))
        if r.get("createdAt"):
            lines.append("  created: %s" % r["createdAt"])
    return "\n".join(lines)


def _next_link(header):
    if not header:
        return None
    for part in header.split(","):
        seg = [s.strip() for s in part.split(";")]
        if len(seg) >= 2 and 'rel="next"' in seg:
            url = seg[0]
            if url.startswith("<") and url.endswith(">"):
                return url[1:-1]
    return None


def fetch_json(url, timeout=20, opener=None):
    """GET JSON. Returns (payload, next_url). opener is for tests."""
    if opener is not None:
        return opener(url)
    req = urllib.request.Request(url, headers={
        "Accept": "application/json", "User-Agent": USER_AGENT})
    token = os.environ.get("HF_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            nxt = _next_link(resp.headers.get("Link", ""))
    except urllib.error.HTTPError as e:
        raise RuntimeError("HTTP %s for %s" % (e.code, url)) from e
    except urllib.error.URLError as e:
        raise RuntimeError("network error for %s: %s" % (url, e.reason)) from e
    try:
        return json.loads(body), nxt
    except ValueError as e:
        raise RuntimeError("invalid JSON from %s: %s" % (url, e)) from e


def fetch_all(url, timeout=20, opener=None, max_pages=10):
    items, seen, nxt, pages = [], set(), url, 0
    while nxt and pages < max_pages and nxt not in seen:
        seen.add(nxt)
        payload, nxt = fetch_json(nxt, timeout, opener)
        items.extend(extract_list(payload))
        pages += 1
    return items


def main(argv=None):
    p = argparse.ArgumentParser(description="List unanswered open HF discussions.")
    p.add_argument("--repo", required=True, help="'<owner>/<name>' e.g. huggingface/moe-blogpost")
    p.add_argument("--repo-type", default="spaces", help="space (default), model, dataset")
    p.add_argument("--num", type=int, default=None, help="show only discussion number N")
    p.add_argument("--no-detail", action="store_true", help="do not fetch each thread for comment data")
    p.add_argument("--include-unknown", action="store_true", help="also list open threads with no comment data")
    p.add_argument("--json", action="store_true", help="emit JSON")
    p.add_argument("--timeout", type=int, default=20)
    args = p.parse_args(argv)
    try:
        base_url = discussions_url(args.repo, args.repo_type)
        if args.num is not None:
            payload, _ = fetch_json(discussions_url(args.repo, args.repo_type, num=args.num), args.timeout)
            detail = extract_detail(payload)
            records = [normalize(detail)]
            if not is_open(records[0]):
                print("Discussion #%s is not open (status: %s)." % (args.num, records[0]["status"]))
                return 0
            shown = records if answered_state(records[0]) is not True else []
        else:
            raw = fetch_all(base_url, args.timeout)
            records = [normalize(t) for t in raw if is_open(normalize(t))]
            if not args.no_detail:
                enriched = []
                for r in records:
                    n = r.get("num")
                    if isinstance(n, int) and n > 0:
                        try:
                            dpayload, _ = fetch_json(discussions_url(args.repo, args.repo_type, num=n), args.timeout)
                            r = normalize(r, extract_detail(dpayload))
                        except RuntimeError:
                            pass  # keep list-level data; state may be unknown
                    enriched.append(r)
                records = enriched
            shown = unanswered(records, args.include_unknown)
    except (ValueError, RuntimeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"repo": args.repo, "repo_type": args.repo_type,
                          "count": len(shown), "discussions": shown}, indent=2))
    else:
        print(format_text(shown, args.repo, args.repo_type))
    return 0


if __name__ == "__main__":
    sys.exit(main())
