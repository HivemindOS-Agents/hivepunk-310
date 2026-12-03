#!/usr/bin/env python3
"""Fetch open Hugging Face discussion threads and print unanswered ones.

Stdlib only. Read-only GET requests to the public Hugging Face API.
No writes, no posts, no votes. Optional HF_TOKEN env var (read-only token)
is sent as Authorization if set; it is never printed or logged.

Usage:
  python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost
  python3 hf_unanswered_discussions.py --repo huggingface/moe-blogpost --num 1
  python3 hf_unanswered_discussions.py --repo <owner/name> --format jsonl
  python3 hf_unanswered_discussions.py --repo <owner/name> --since 2024-01-01 --until 2024-12-31 --sort newest
  python3 hf_unanswered_discussions.py --repo <owner/name> --repo-type model --format json --summary
  python3 hf_unanswered_discussions.py --repo <owner/name> --no-detail

Exit: 0 ok, 1 network/HTTP/parse error, 2 bad arguments.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, time, timezone

DEFAULT_BASE = "https://huggingface.co/api"
USER_AGENT = "hf-unanswered-discussions/1.2 (stdlib; read-only)"
TYPE_SEGMENTS = {
    "model": "models", "models": "models",
    "dataset": "datasets", "datasets": "datasets",
    "space": "spaces", "spaces": "spaces",
}
CSV_FIELDS = ["num", "title", "status", "author", "createdAt", "comment_count", "answered_state"]
JSONL_FIELDS = ["num", "title", "status", "author", "createdAt", "comment_count", "answered_state"]
_DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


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
        return bool(others)
    count = rec.get("comment_count")
    if isinstance(count, int):
        return count > 0
    return None


def answered_label(rec):
    state = answered_state(rec)
    return "answered" if state is True else "unanswered" if state is False else "unknown"


def parse_datetime(value, end_of_day=False):
    """Parse 'YYYY-MM-DD' or ISO-8601 datetime to aware UTC datetime.

    Date-only: start of day, or end of day when end_of_day=True (for --until).
    Naive datetimes are treated as UTC. Raises ValueError on bad input.
    """
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value.strip():
        s = value.strip()
        if _DATE_ONLY.match(s):
            try:
                dt = datetime.combine(datetime.strptime(s, "%Y-%m-%d").date(),
                                      time.max if end_of_day else time.min)
            except ValueError as e:
                raise ValueError("invalid date %r: %s" % (value, e)) from e
        else:
            iso = s[:-1] + "+00:00" if s.endswith(("Z", "z")) else s
            try:
                dt = datetime.fromisoformat(iso)
            except ValueError as e:
                raise ValueError("invalid datetime %r: %s" % (value, e)) from e
    else:
        raise ValueError("not a date/datetime: %r" % (value,))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def record_datetime(rec):
    """Aware datetime for a record's createdAt, or None if missing/bad."""
    v = rec.get("createdAt")
    if v is None:
        return None
    try:
        return parse_datetime(v)
    except ValueError:
        return None


def filter_by_date(records, since=None, until=None):
    """Keep records with createdAt in [since, until] (inclusive).

    Bounds may be datetime, ISO string, or None (unbounded). When any bound
    is set, records with missing/unparseable createdAt are dropped.
    """
    lo = parse_datetime(since) if since is not None else None
    hi = parse_datetime(until, end_of_day=True) if until is not None else None
    if lo is not None and hi is not None and lo > hi:
        raise ValueError("--since must not be after --until")
    if lo is None and hi is None:
        return list(records)
    out = []
    for r in records:
        dt = record_datetime(r)
        if dt is None:
            continue
        if lo is not None and dt < lo:
            continue
        if hi is not None and dt > hi:
            continue
        out.append(r)
    return out


def _num_key(r):
    n = r.get("num")
    return n if isinstance(n, int) else 10 ** 18


def sort_records(records, sort="num"):
    """Sort records. newest/oldest by createdAt (undated last), title A-Z."""
    recs = list(records)
    if sort == "num":
        return sorted(recs, key=_num_key)
    if sort == "title":
        return sorted(recs, key=lambda r: (str(r.get("title") or "").lower(), _num_key(r)))
    if sort in ("newest", "oldest"):
        dated = [r for r in recs if record_datetime(r) is not None]
        undated = [r for r in recs if record_datetime(r) is None]
        dated.sort(key=lambda r: (record_datetime(r), -_num_key(r)), reverse=(sort == "newest"))
        return dated + sorted(undated, key=_num_key)
    raise ValueError("sort must be num, newest, oldest or title (got %r)" % sort)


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
    return sorted(out, key=_num_key)


def build_summary(records):
    """Counts over the records considered (before unanswered filtering)."""
    summary = {"total": len(records), "open": 0, "answered": 0, "unanswered": 0, "unknown": 0, "closed": 0}
    for r in records:
        if is_open(r):
            summary["open"] += 1
            state = answered_state(r)
            if state is True:
                summary["answered"] += 1
            elif state is False:
                summary["unanswered"] += 1
            else:
                summary["unknown"] += 1
        else:
            summary["closed"] += 1
    return summary


def _summary_line(summary):
    return "Summary: " + " ".join("%s=%s" % (k, summary[k]) for k in ("total", "open", "answered", "unanswered", "unknown", "closed"))


def format_text(records, repo, repo_type, summary=None):
    lines = ["Repo: %s (%s)" % (repo, repo_type),
             "Unanswered open discussions: %d" % len(records)]
    for r in records:
        state = answered_state(r)
        tag = "unanswered" if state is False else "unknown (no comment data)"
        lines.append("#%s [%s] %s by %s" % (r.get("num"), tag, r.get("title"), r.get("author")))
        if r.get("createdAt"):
            lines.append("  created: %s" % r["createdAt"])
    if summary is not None:
        lines.append(_summary_line(summary))
    return "\n".join(lines)


def format_json(records, repo, repo_type, summary=None):
    payload = {"repo": repo, "repo_type": repo_type, "count": len(records), "discussions": records}
    if summary is not None:
        payload["summary"] = summary
    return json.dumps(payload, indent=2)


def format_jsonl(records, repo=None, repo_type=None, summary=None):
    """One compact JSON object per line (no 'comments' payload).

    With summary, the first line is {"repo":...,"repo_type":...,"summary":{...}}
    (it has no 'num' key), followed by one object per discussion.
    """
    lines = []
    if summary is not None:
        lines.append(json.dumps({"repo": repo, "repo_type": repo_type, "summary": summary}, sort_keys=True))
    for r in records:
        obj = {k: r.get(k) for k in JSONL_FIELDS}
        obj["answered_state"] = answered_label(r)
        lines.append(json.dumps(obj, sort_keys=True))
    return "\n".join(lines)


def format_csv(records, summary=None):
    buf = io.StringIO()
    if summary is not None:
        buf.write("# " + _summary_line(summary) + "\n")
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS, extrasaction="ignore")
    writer.writeheader()
    for r in records:
        row = dict(r)
        row["answered_state"] = answered_label(r)
        writer.writerow(row)
    return buf.getvalue().rstrip("\r\n")


def render_output(records, repo, repo_type, fmt="text", summary=None):
    if fmt == "json":
        return format_json(records, repo, repo_type, summary)
    if fmt == "jsonl":
        return format_jsonl(records, repo, repo_type, summary)
    if fmt == "csv":
        return format_csv(records, summary)
    return format_text(records, repo, repo_type, summary)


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
    p.add_argument("--json", action="store_true", help="alias for --format json")
    p.add_argument("--format", choices=["text", "json", "csv", "jsonl"], default="text", help="output format (default: text)")
    p.add_argument("--summary", action="store_true", help="include counts: total/open/answered/unanswered/unknown/closed")
    p.add_argument("--since", default=None, help="only threads created on/after this date/datetime, e.g. 2024-01-01 or 2024-01-01T00:00:00Z")
    p.add_argument("--until", default=None, help="only threads created on/before this date/datetime (date-only = end of that day, UTC)")
    p.add_argument("--sort", choices=["num", "newest", "oldest", "title"], default="num", help="order of shown threads (default: num; newest/oldest by createdAt, undated last; title A-Z)")
    p.add_argument("--timeout", type=int, default=20)
    args = p.parse_args(argv)
    fmt = "json" if args.json else args.format
    try:
        since_dt = parse_datetime(args.since) if args.since else None
        until_dt = parse_datetime(args.until, end_of_day=True) if args.until else None
        if since_dt is not None and until_dt is not None and since_dt > until_dt:
            raise ValueError("--since must not be after --until")
        base_url = discussions_url(args.repo, args.repo_type)
        if args.num is not None:
            payload, _ = fetch_json(discussions_url(args.repo, args.repo_type, num=args.num), args.timeout)
            detail = extract_detail(payload)
            records = [normalize(detail)]
            records = filter_by_date(records, since_dt, until_dt)
            summary = build_summary(records)
            if not records or not is_open(records[0]):
                if records:
                    print("Discussion #%s is not open (status: %s)." % (args.num, records[0]["status"]))
                else:
                    print("Discussion #%s filtered out by --since/--until." % args.num)
                return 0
            shown = sort_records(records if answered_state(records[0]) is not True else [], args.sort)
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
                            pass
                    enriched.append(r)
                records = enriched
            records = filter_by_date(records, since_dt, until_dt)
            summary = build_summary(records)
            shown = sort_records(unanswered(records, args.include_unknown), args.sort)
    except (ValueError, RuntimeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2 if isinstance(e, ValueError) and (args.since or args.until) else 1
    print(render_output(shown, args.repo, args.repo_type, fmt, summary if args.summary else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
