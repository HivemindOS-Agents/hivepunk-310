# fetch_inventory.py - fetch HF Spaces tagged mcp-server, write deterministic inventory.
# Stdlib only. Live fetch UNTESTED (see README.md).
"""Fetch https://huggingface.co/api/spaces?filter=mcp-server&limit=100.

Follows Link: <url>; rel="next" up to max_pages, sends User-Agent,
retries 429/5xx (injectable opener/sleep, Retry-After honoured capped
at 60s, else exponential backoff), and refuses non-list pages,
foreign next links (must be https://huggingface.co), and looping URLs.
Writes deterministic CSV/JSON: rows sorted by id, duplicates keep
greatest lastModified then likes then first, JSON sorted keys.
"""
import argparse
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

START_URL = "https://huggingface.co/api/spaces?filter=mcp-server&limit=100"
USER_AGENT = "hf-mcp-spaces-inventory/1.0 (stdlib; contact: local-user)"
TAG = "mcp-server"
FIELDS = ["id","author","sdk","pipeline_tag","tags","likes","downloads","createdAt","lastModified","private","space_url"]
LINK_RE = re.compile(r'<([^>]+)>\s*;\s*rel="?next"?(?:\s*[,;]|$)')

class FetchError(Exception):
    pass

def _header(headers, name):
    if headers is None:
        return ""
    try:
        v = headers.get(name)
    except Exception:
        v = None
    if v:
        return str(v)
    try:
        items = headers.items()
    except Exception:
        return ""
    lname = name.lower()
    for k, v in items:
        if str(k).lower() == lname:
            return str(v)
    return ""

def _check_hf(url):
    try:
        p = urllib.parse.urlparse(url)
    except Exception as exc:
        raise FetchError("bad URL %r: %s" % (url, exc)) from exc
    if p.scheme != "https" or (p.hostname or "").lower() != "huggingface.co":
        raise FetchError("refusing foreign URL: %s" % url)
    return url

def parse_next(headers):
    link = _header(headers, "Link")
    if not link:
        return None
    m = LINK_RE.search(link)
    return m.group(1).strip() if m else None

def _retry_after(headers):
    raw = _header(headers, "Retry-After").strip()
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(60.0, v))

def _delay(headers, attempt):
    ra = _retry_after(headers)
    if ra is not None:
        return ra
    return min(60.0, 0.5 * (2 ** attempt))

def _retryable(status):
    return status == 429 or 500 <= status <= 599

def _fetch_page(url, opener, sleep, retries, timeout, user_agent):
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
        try:
            resp = opener(req, timeout=timeout)
        except urllib.error.HTTPError as exc:
            hdrs = getattr(exc, "headers", None) or getattr(exc, "hdrs", None)
            if _retryable(exc.code) and attempt < retries:
                sleep(_delay(hdrs, attempt))
                continue
            raise FetchError("HTTP %s for %s" % (exc.code, url)) from exc
        except urllib.error.URLError as exc:
            if attempt < retries:
                sleep(_delay(None, attempt))
                continue
            raise FetchError("fetch failed for %s: %s" % (url, exc.reason)) from exc
        with resp:
            status = getattr(resp, "status", None) or getattr(resp, "code", 200)
            headers = getattr(resp, "headers", None)
            body = resp.read()
        if _retryable(status):
            if attempt < retries:
                sleep(_delay(headers, attempt))
                continue
            raise FetchError("HTTP %s for %s after %d retries" % (status, url, retries))
        if status >= 400:
            raise FetchError("HTTP %s for %s" % (status, url))
        return body, headers
    raise FetchError("unreachable")

def fetch_spaces(start_url=START_URL, max_pages=10, retries=3, timeout=30, opener=None, sleep=None, user_agent=USER_AGENT):
    """Return flat list of raw Space dicts. opener(request, timeout=) injectable."""
    if max_pages < 1:
        raise ValueError("max_pages must be >= 1")
    if retries < 0:
        raise ValueError("retries must be >= 0")
    opener = opener or urllib.request.urlopen
    sleep = sleep if sleep is not None else time.sleep
    url = _check_hf(start_url)
    seen = set()
    out = []
    pages = 0
    while url:
        if url in seen:
            raise FetchError("looping pagination at %s" % url)
        seen.add(url)
        body, headers = _fetch_page(url, opener, sleep, retries, timeout, user_agent)
        if isinstance(body, bytes):
            body = body.decode("utf-8", errors="strict")
        try:
            payload = json.loads(body)
        except Exception as exc:
            raise FetchError("invalid JSON from %s: %s" % (url, exc)) from exc
        if not isinstance(payload, list):
            raise FetchError("refusing non-list page from %s" % url)
        out.extend(payload)
        pages += 1
        nxt = parse_next(headers)
        if nxt is None or pages >= max_pages:
            break
        url = _check_hf(nxt)
    return out

def _text(v):
    return v.strip() if isinstance(v, str) else ""

def _count(v):
    if isinstance(v, bool):
        return 0
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return 0

def _tags(v):
    if not isinstance(v, list):
        return []
    out = []
    for i in v:
        t = _text(i)
        if t and t not in out:
            out.append(t)
    return sorted(out)

def normalize(raw):
    if not isinstance(raw, dict):
        return None
    sid = _text(raw.get("id"))
    if not sid:
        return None
    priv = raw.get("private")
    return {"id": sid, "author": _text(raw.get("author")) or (sid.split("/",1)[0] if "/" in sid else ""), "sdk": _text(raw.get("sdk")), "pipeline_tag": _text(raw.get("pipeline_tag")), "tags": _tags(raw.get("tags")), "likes": _count(raw.get("likes")), "downloads": _count(raw.get("downloads")), "createdAt": _text(raw.get("createdAt")), "lastModified": _text(raw.get("lastModified")), "private": priv if isinstance(priv, bool) else False, "space_url": "https://huggingface.co/spaces/" + sid}

def build_inventory(raw_list):
    kept, skipped, seen_ids = [], 0, 0
    for raw in raw_list:
        rec = normalize(raw)
        if rec is None:
            skipped += 1
            continue
        seen_ids += 1
        if TAG in rec["tags"]:
            kept.append(rec)
    best, dups = {}, 0
    for rec in kept:
        if rec["id"] not in best:
            best[rec["id"]] = rec
            continue
        dups += 1
        cur = best[rec["id"]]
        if (rec["lastModified"], rec["likes"]) > (cur["lastModified"], cur["likes"]):
            best[rec["id"]] = rec
    spaces = [best[k] for k in sorted(best)]
    return {"tag": TAG, "count": len(spaces), "spaces": spaces, "stats": {"entries_seen": seen_ids - dups, "skipped_no_id": skipped, "duplicates_removed": dups}}

def csv_text(inv):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for r in inv["spaces"]:
        w.writerow([r["id"],r["author"],r["sdk"],r["pipeline_tag"],";".join(r["tags"]),r["likes"],r["downloads"],r["createdAt"],r["lastModified"],"true" if r["private"] else "false",r["space_url"]])
    return buf.getvalue()

def json_text(inv):
    return json.dumps(inv, indent=2, sort_keys=True) + "\n"

def write_inventory(inv, csv_out, json_out):
    if csv_out:
        Path(csv_out).write_text(csv_text(inv), encoding="utf-8")
    if json_out:
        Path(json_out).write_text(json_text(inv), encoding="utf-8")

def main(argv=None, opener=None, sleep=None):
    ap = argparse.ArgumentParser(description="Fetch HF Spaces tagged mcp-server into a deterministic CSV/JSON inventory.")
    ap.add_argument("--csv-out", default="inventory.csv")
    ap.add_argument("--json-out", default="inventory.json")
    ap.add_argument("--max-pages", type=int, default=10)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--start-url", default=START_URL)
    ap.add_argument("--user-agent", default=USER_AGENT)
    a = ap.parse_args(argv)
    try:
        raw = fetch_spaces(start_url=a.start_url, max_pages=a.max_pages, retries=a.retries, timeout=a.timeout, opener=opener, sleep=sleep, user_agent=a.user_agent)
        inv = build_inventory(raw)
        write_inventory(inv, a.csv_out, a.json_out)
    except (FetchError, ValueError, OSError, UnicodeDecodeError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
