# fetch_inventory.py - fetch HF Spaces tagged mcp-server; build inventory; package a dataset.
# Stdlib only. Live fetch UNTESTED (see README.md).
import argparse
import csv
import hashlib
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
USER_AGENT = "hf-mcp-spaces-inventory/1.1 (stdlib)"
TAG = "mcp-server"
DEFAULT_LICENSE = "cc-by-4.0"
DEFAULT_TITLE = "Hugging Face Spaces tagged mcp-server - inventory"
FIELDS = ["id", "author", "sdk", "pipeline_tag", "tags", "likes", "downloads",
          "createdAt", "lastModified", "private", "space_url"]
LINK_RE = re.compile(r'<([^>]+)>\s*;\s*rel="?next"?(?:\s*[,;]|$)')


class FetchError(Exception):
    pass


def _header(headers, name):
    if headers is None:
        return ""
    get = getattr(headers, "get", None)
    if get is not None:
        v = get(name)
        if v:
            return str(v)
    try:
        items = headers.items()
    except Exception:
        return ""
    low = name.lower()
    for k, v in items:
        if str(k).lower() == low:
            return str(v)
    return ""


def _check_hf(url):
    p = urllib.parse.urlparse(url)
    if p.scheme != "https" or (p.hostname or "").lower() != "huggingface.co":
        raise FetchError("refusing foreign URL: %s" % url)
    return url


def parse_next(headers):
    link = _header(headers, "Link")
    m = LINK_RE.search(link) if link else None
    return m.group(1).strip() if m else None


def _retryable(status):
    return status == 429 or 500 <= status <= 599


def _delay(headers, attempt):
    raw = _header(headers, "Retry-After").strip()
    try:
        return max(0.0, min(60.0, float(raw)))
    except (TypeError, ValueError):
        return min(60.0, 0.5 * (2 ** attempt))


def _fetch_page(url, opener, sleep, retries, timeout, user_agent):
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent,
                                                   "Accept": "application/json"})
        try:
            resp = opener(req, timeout=timeout)
        except urllib.error.HTTPError as exc:
            hdrs = getattr(exc, "headers", None)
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
            status = getattr(resp, "status", 200) or 200
            hdrs = getattr(resp, "headers", None)
            body = resp.read()
        if _retryable(status) and attempt < retries:
            sleep(_delay(hdrs, attempt))
            continue
        if status >= 400:
            raise FetchError("HTTP %s for %s" % (status, url))
        return body, hdrs
    raise FetchError("unreachable")


def fetch_spaces(start_url=START_URL, max_pages=10, retries=3, timeout=30,
                 opener=None, sleep=None, user_agent=USER_AGENT):
    """Return a flat list of raw Space dicts. opener(request, timeout=) injectable."""
    if max_pages < 1:
        raise ValueError("max_pages must be >= 1")
    if retries < 0:
        raise ValueError("retries must be >= 0")
    opener = opener or urllib.request.urlopen
    sleep = sleep if sleep is not None else time.sleep
    url = _check_hf(start_url)
    seen, out, pages = set(), [], 0
    while url:
        if url in seen:
            raise FetchError("looping pagination at %s" % url)
        seen.add(url)
        body, hdrs = _fetch_page(url, opener, sleep, retries, timeout, user_agent)
        if isinstance(body, bytes):
            body = body.decode("utf-8")
        try:
            payload = json.loads(body)
        except Exception as exc:
            raise FetchError("invalid JSON from %s: %s" % (url, exc)) from exc
        if not isinstance(payload, list):
            raise FetchError("refusing non-list page from %s" % url)
        out.extend(payload)
        pages += 1
        nxt = parse_next(hdrs)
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
    out = []
    for t in (v if isinstance(v, list) else []):
        t = _text(t)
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
    return {
        "id": sid,
        "author": _text(raw.get("author")) or (sid.split("/", 1)[0] if "/" in sid else ""),
        "sdk": _text(raw.get("sdk")),
        "pipeline_tag": _text(raw.get("pipeline_tag")),
        "tags": _tags(raw.get("tags")),
        "likes": _count(raw.get("likes")),
        "downloads": _count(raw.get("downloads")),
        "createdAt": _text(raw.get("createdAt")),
        "lastModified": _text(raw.get("lastModified")),
        "private": priv if isinstance(priv, bool) else False,
        "space_url": "https://huggingface.co/spaces/" + sid,
    }


def build_inventory(raw_list):
    kept, skipped, seen = [], 0, 0
    for raw in raw_list:
        rec = normalize(raw)
        if rec is None:
            skipped += 1
            continue
        seen += 1
        if TAG in rec["tags"]:
            kept.append(rec)
    best, dups = {}, 0
    for rec in kept:
        cur = best.get(rec["id"])
        if cur is None:
            best[rec["id"]] = rec
            continue
        dups += 1
        if (rec["lastModified"], rec["likes"]) > (cur["lastModified"], cur["likes"]):
            best[rec["id"]] = rec
    spaces = [best[k] for k in sorted(best)]
    return {"tag": TAG, "count": len(spaces), "spaces": spaces,
            "stats": {"entries_seen": seen, "skipped_no_id": skipped,
                      "duplicates_removed": dups}}


def csv_text(inv):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for r in inv["spaces"]:
        w.writerow([r["id"], r["author"], r["sdk"], r["pipeline_tag"],
                    ";".join(r["tags"]), r["likes"], r["downloads"],
                    r["createdAt"], r["lastModified"],
                    "true" if r["private"] else "false", r["space_url"]])
    return buf.getvalue()


def json_text(inv):
    return json.dumps(inv, indent=2, sort_keys=True) + "\n"


def write_inventory(inv, csv_out, json_out):
    if csv_out:
        Path(csv_out).write_text(csv_text(inv), encoding="utf-8")
    if json_out:
        Path(json_out).write_text(json_text(inv), encoding="utf-8")


def _one_line(s, fallback):
    t = " ".join(str(s or "").split())
    return t or fallback


CARD_TEMPLATE = (
    "---\n"
    "license: {license}\n"
    "tags:\n"
    "- mcp-server\n"
    "- huggingface-spaces\n"
    "configs:\n"
    "- config_name: default\n"
    "  data_files:\n"
    "  - split: train\n"
    "    path: inventory.csv\n"
    "---\n\n"
    "# {title}\n\n"
    "- Source: {source_url}\n"
    "- Fetch date: {fetch_date}\n"
    "- License: {license}\n"
    "- Filter: exact tag mcp-server on public Spaces\n"
    "- Rows: {count}\n\n"
    "## Schema\n\n"
    "inventory.csv columns: {columns}\n\n"
    "Tags are joined with a semicolon. space_url is https://huggingface.co/spaces/<id>.\n"
    "inventory.json holds tag, count, spaces and stats. manifest.json holds the\n"
    "SHA-256 and byte size of each of the other three files.\n\n"
    "## Stats\n\n"
    "entries_seen={entries_seen}, skipped_no_id={skipped_no_id}, "
    "duplicates_removed={duplicates_removed}\n\n"
    "## Reproduce\n\n"
    "python3 fetch_inventory.py --package-out pkg/ --fetch-date YYYY-MM-DD\n\n"
    "## Limits\n\n"
    "Live fetch is UNTESTED unless a logged run records one. Only public Spaces\n"
    "returned by the API are included; private or deleted Spaces may be missing and\n"
    "fields may drift between fetches. The fetch date above is the value given at\n"
    "build time, not a clock reading.\n"
)


def build_dataset_card(inv, source_url=START_URL, fetch_date="UNTESTED",
                       license=DEFAULT_LICENSE, title=DEFAULT_TITLE):
    st = inv["stats"]
    return CARD_TEMPLATE.format(
        license=_one_line(license, DEFAULT_LICENSE),
        title=_one_line(title, DEFAULT_TITLE),
        source_url=_one_line(source_url, START_URL),
        fetch_date=_one_line(fetch_date, "UNTESTED"),
        count=inv["count"],
        columns=", ".join(FIELDS),
        entries_seen=st["entries_seen"],
        skipped_no_id=st["skipped_no_id"],
        duplicates_removed=st["duplicates_removed"],
    )


def post_text(inv, dataset_url="(dataset URL not set)", fetch_date="UNTESTED"):
    """Draft announcement text only; this function posts nothing."""
    return (
        "Dataset: public Hugging Face Spaces tagged mcp-server ({count} rows)\n"
        "\n"
        "A small inventory of public Spaces carrying the exact tag mcp-server,\n"
        "built from the public Spaces API (fetch date {date}).\n"
        "\n"
        "- {url}\n"
        "- Columns: {cols}\n"
        "- License: CC-BY-4.0. Complaints, missing Spaces and corrections welcome.\n"
        "- The fetch is UNTESTED against a logged live run, so treat stale ids as\n"
        "  expected and re-derive before relying on a row.\n"
    ).format(count=inv["count"], date=_one_line(fetch_date, "UNTESTED"),
             url=_one_line(dataset_url, "(dataset URL not set)"),
             cols=", ".join(FIELDS))


def package_texts(inv, source_url=START_URL, fetch_date="UNTESTED",
                  license=DEFAULT_LICENSE, title=DEFAULT_TITLE):
    files = {
        "inventory.csv": csv_text(inv),
        "inventory.json": json_text(inv),
        "README.md": build_dataset_card(inv, source_url, fetch_date, license, title),
    }
    manifest = {"tag": inv["tag"], "count": inv["count"], "stats": inv["stats"],
                "files": {}}
    for name, text in files.items():
        blob = text.encode("utf-8")
        manifest["files"][name] = {"sha256": hashlib.sha256(blob).hexdigest(),
                                   "bytes": len(blob)}
    out = dict(files)
    out["manifest.json"] = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    return out


def write_package(inv, out_dir, source_url=START_URL, fetch_date="UNTESTED",
                  license=DEFAULT_LICENSE, title=DEFAULT_TITLE):
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    files = package_texts(inv, source_url, fetch_date, license, title)
    for name, text in sorted(files.items()):
        (d / name).write_text(text, encoding="utf-8")
    return files


def main(argv=None, opener=None, sleep=None):
    ap = argparse.ArgumentParser(
        description="Fetch HF Spaces tagged mcp-server, then write a CSV/JSON "
                    "inventory and optionally a local dataset folder.")
    ap.add_argument("--csv-out", default="inventory.csv")
    ap.add_argument("--json-out", default="inventory.json")
    ap.add_argument("--package-out", default=None)
    ap.add_argument("--fetch-date", default=None)
    ap.add_argument("--license", default=DEFAULT_LICENSE)
    ap.add_argument("--title", default=DEFAULT_TITLE)
    ap.add_argument("--source-url", default=START_URL)
    ap.add_argument("--dataset-url", default="(dataset URL not set)")
    ap.add_argument("--post-out", default=None)
    ap.add_argument("--max-pages", type=int, default=10)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--start-url", default=START_URL)
    ap.add_argument("--user-agent", default=USER_AGENT)
    a = ap.parse_args(argv)
    try:
        if a.package_out and not (a.fetch_date or "").strip():
            raise ValueError("--package-out needs --fetch-date YYYY-MM-DD")
        raw = fetch_spaces(start_url=a.start_url, max_pages=a.max_pages,
                           retries=a.retries, timeout=a.timeout,
                           opener=opener, sleep=sleep, user_agent=a.user_agent)
        inv = build_inventory(raw)
        if a.package_out:
            write_package(inv, a.package_out, a.source_url, a.fetch_date,
                          a.license, a.title)
        else:
            write_inventory(inv, a.csv_out, a.json_out)
        if a.post_out:
            Path(a.post_out).write_text(
                post_text(inv, a.dataset_url, a.fetch_date or "UNTESTED"),
                encoding="utf-8")
    except (FetchError, ValueError, OSError, UnicodeDecodeError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
