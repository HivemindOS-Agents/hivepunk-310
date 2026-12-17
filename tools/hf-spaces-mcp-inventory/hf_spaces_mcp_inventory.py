#!/usr/bin/env python3
"""Offline inventory of Hugging Face Spaces and their MCP endpoints.

Reads Space records (HF-API-style JSON, simplified JSON fixtures, CSV, or
Markdown/text containing hf.space links), normalises each record, infers
MCP endpoint candidates, and classifies it as mcp_ready / mcp_candidate /
no_mcp. Stdlib only; no network is used by default. Input is data only.
UNTESTED until the host runner passes the unchanged self_test.py in this
folder alone.

v2 adds offline filtering/sorting: --status, --min-likes, --min-downloads,
--limit and --sort name|likes|downloads.
"""
import argparse, csv, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

__all__ = ["parse_spaces", "inventory_spaces", "evaluate_space", "check_space",
           "discover_mcp_endpoint", "endpoint_candidates", "summarize_inventory",
           "summarize", "write_inventory", "load_inventory", "space_name",
           "space_subdomain", "hf_space_url", "normalize_space", "parse_text",
           "parse_csv", "parse_json", "filter_inventory", "main"]

SPACE_RX = re.compile(r"https?://([A-Za-z0-9_\-]+)\.hf\.space(?:/[^\s\])\"'<>]*)?", re.I)
URL_RX = re.compile(r"https?://[^\s\])\"'<>]+")

def _clean(u):
    return (u or "").strip().rstrip(".,;)/")

def _first(d, *keys):
    for k in keys:
        if isinstance(d, dict) and d.get(k) not in (None, "", [], {}):
            return d[k]
    return None

def _as_int(v, default=0):
    try:
        return int(v)
    except Exception:
        try:
            return int(float(v))
        except Exception:
            return default

def space_name(record):
    """Return canonical owner/name (or bare name) for a record/dict/str."""
    if isinstance(record, str):
        s = record.strip()
        m = SPACE_RX.search(s)
        if m:
            sub = m.group(1)
            if "--" in sub:
                owner, name = sub.split("--", 1)
                return "%s/%s" % (owner, name)
            return sub
        p = urlparse(s if "://" in s else "https://huggingface.co/" + s)
        parts = [x for x in p.path.split("/") if x]
        if parts and parts[0] == "spaces":
            parts = parts[1:]
        if len(parts) >= 2:
            return "%s/%s" % (parts[0], parts[1])
        return parts[0] if parts else s
    if isinstance(record, dict):
        for k in ("id", "name", "space_id", "repo_id", "full_name", "title"):
            v = record.get(k)
            if v:
                s = str(v).strip()
                if "://" in s or ".hf.space" in s or s.startswith("spaces/"):
                    return space_name(s)
                return s
        for k in ("url", "space_url", "endpoint", "mcp_endpoint", "link"):
            v = record.get(k)
            if v:
                return space_name(str(v))
    return ""

def space_subdomain(record):
    name = space_name(record)
    if not name:
        return ""
    if "/" in name:
        owner, space = name.split("/", 1)
        return "%s--%s" % (owner, space)
    return name

def hf_space_url(record):
    sub = space_subdomain(record)
    return "https://%s.hf.space" % sub if sub else ""

def endpoint_candidates(record):
    base = ""
    explicit = None
    if isinstance(record, dict):
        explicit = _first(record, "mcp_endpoint", "mcp_url", "endpoint", "url", "space_url", "link")
        if explicit:
            explicit = _clean(str(explicit))
            base = explicit
    if not base:
        base = hf_space_url(record)
    if not base:
        return []
    if "/mcp" in base or "/sse" in base or "/gradio" in base:
        return [base] if base.endswith(("/mcp", "/sse", "/gradio")) else [base]
    return [base.rstrip("/") + p for p in ("/mcp", "/sse", "/gradio")]

def discover_mcp_endpoint(record):
    cands = endpoint_candidates(record)
    for c in cands:
        if "/mcp" in c:
            return c
    return cands[0] if cands else ""

def _sdk(record):
    if not isinstance(record, dict):
        return ""
    v = _first(record, "sdk", "runtime_sdk")
    if v:
        return str(v).lower()
    rt = record.get("runtime")
    if isinstance(rt, dict):
        for k in ("sdk", "name", "requested", "stage"):
            if rt.get(k):
                return str(rt[k]).lower()
    cd = record.get("cardData") or record.get("card_data") or {}
    if isinstance(cd, dict) and cd.get("sdk"):
        return str(cd["sdk"]).lower()
    return ""

def _runtime(record, key):
    if not isinstance(record, dict):
        return ""
    rt = record.get("runtime")
    if isinstance(rt, dict) and rt.get(key):
        return str(rt[key])
    return str(record.get(key) or "")

def _truthy(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "yes", "y", "mcp", "ready")
    return bool(v)

def normalize_space(record):
    if isinstance(record, str):
        record = {"name": space_name(record), "url": record if "://" in record else hf_space_url(record)}
    if not isinstance(record, dict):
        record = {"name": str(record)}
    name = space_name(record)
    sdk = _sdk(record)
    explicit = _first(record, "mcp_endpoint", "mcp_url", "endpoint", "url", "space_url", "link")
    explicit = _clean(str(explicit)) if explicit else ""
    has_mcp_field = any(k in record for k in ("mcp", "has_mcp", "mcp_ready", "mcp_endpoint", "mcp_url"))
    mcp_flag = _truthy(_first(record, "mcp", "has_mcp", "mcp_ready"))
    endpoint = discover_mcp_endpoint(record) if (explicit or name or mcp_flag) else ""
    if explicit and "/mcp" not in explicit and "/sse" not in explicit:
        endpoint = endpoint_candidates(record)[0] if endpoint_candidates(record) else explicit
    stage = _runtime(record, "stage") or str(record.get("stage") or record.get("status") or "")
    if "/mcp" in endpoint and (mcp_flag or explicit or has_mcp_field or _truthy(record.get("running")) or stage.lower() in ("running", "live", "ready", "") or sdk in ("gradio", "docker", "static", "streamlit")):
        if mcp_flag or (explicit and "/mcp" in explicit) or has_mcp_field:
            status = "mcp_ready"
        elif sdk in ("gradio", "docker", "static", "streamlit") or stage.lower() in ("running", "live", "ready"):
            status = "mcp_candidate"
        else:
            status = "mcp_candidate"
    else:
        status = "no_mcp"
    if mcp_flag and endpoint:
        status = "mcp_ready"
    url = explicit if explicit and ".hf.space" in explicit else hf_space_url(record)
    item = {
        "name": name, "id": name, "space_id": name,
        "url": url, "space_url": url, "endpoint": endpoint,
        "mcp_endpoint": endpoint, "mcp_url": endpoint,
        "mcp": status == "mcp_ready", "has_mcp": status in ("mcp_ready", "mcp_candidate"),
        "mcp_ready": status == "mcp_ready", "status": status,
        "sdk": sdk, "runtime_stage": stage, "stage": stage,
        "hardware": _runtime(record, "hardware") or str(record.get("hardware") or ""),
        "likes": _as_int(_first(record, "likes", "like_count", "likes_count")),
        "downloads": _as_int(_first(record, "downloads", "download_count")),
        "last_modified": str(_first(record, "lastModified", "last_modified", "updated_at", "updatedAt") or ""),
        "endpoint_candidates": endpoint_candidates(record),
    }
    return item

def evaluate_space(record):
    return normalize_space(record)

def check_space(record):
    return normalize_space(record)

def filter_inventory(items, status=None, min_likes=None, min_downloads=None, sort=None, limit=None):
    """v2: filter/sort/limit normalised items. Invalid sort/status is ignored by callers that validate earlier; here unknown values simply match nothing / preserve order."""
    out = list(items)
    if status:
        out = [i for i in out if i.get("status") == status]
    if min_likes is not None:
        out = [i for i in out if _as_int(i.get("likes")) >= min_likes]
    if min_downloads is not None:
        out = [i for i in out if _as_int(i.get("downloads")) >= min_downloads]
    if sort == "name":
        out.sort(key=lambda i: str(i.get("name", "")).lower())
    elif sort == "likes":
        out.sort(key=lambda i: (-_as_int(i.get("likes")), str(i.get("name", "")).lower()))
    elif sort == "downloads":
        out.sort(key=lambda i: (-_as_int(i.get("downloads")), str(i.get("name", "")).lower()))
    if limit is not None:
        out = out[:limit]
    return out

def _records_from_data(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("spaces", "items", "results", "data", "inventory"):
            if isinstance(data.get(k), list):
                return data[k]
        return [data]
    return []

def parse_json(text):
    return _records_from_data(json.loads(text))

def parse_csv(text):
    import io
    rows = list(csv.DictReader(io.StringIO(text)))
    out = []
    for r in rows:
        d = {}
        for k, v in r.items():
            if k is None:
                continue
            key = k.strip().lower().replace(" ", "_").replace("-", "_")
            val = (v or "").strip()
            if key in ("likes", "downloads", "like_count", "download_count"):
                d[key] = _as_int(val)
            elif key in ("mcp", "has_mcp", "mcp_ready"):
                d[key] = _truthy(val)
            else:
                d[key] = val
        out.append(d)
    return out

def parse_text(text):
    records = []
    for line in text.splitlines():
        for m in SPACE_RX.finditer(line):
            records.append({"url": _clean(m.group(0))})
        stripped = line.strip().lstrip("-* ")
        if stripped.lower().startswith(("http://", "https://")) and "hf.space" not in stripped:
            urls = URL_RX.findall(stripped)
            for u in urls:
                if "huggingface.co/spaces/" in u:
                    records.append({"url": _clean(u)})
    seen, out = set(), []
    for r in records:
        n = space_name(r)
        if n not in seen:
            seen.add(n); out.append(r)
    return out

def parse_spaces(data):
    """Parse str (JSON/CSV/text), bytes, list or dict into normalised items."""
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    if isinstance(data, (list, dict)):
        records = _records_from_data(data)
    elif isinstance(data, str):
        s = data.strip()
        if not s:
            records = []
        elif s[0] in "[{}":
            try:
                records = parse_json(s)
            except Exception:
                records = parse_text(s)
        elif "," in s and ("\n" in s or "name" in s.lower() or "id" in s.lower()):
            try:
                records = parse_csv(s)
            except Exception:
                records = parse_text(s)
        else:
            records = parse_text(s)
    else:
        records = [data]
    return [normalize_space(r) for r in records]

def inventory_spaces(data):
    return parse_spaces(data)

def load_inventory(path):
    p = Path(path)
    raw = p.read_bytes()
    text = raw.decode("utf-8")
    if p.suffix.lower() == ".csv":
        return [normalize_space(r) for r in parse_csv(text)]
    if p.suffix.lower() in (".json", ".jsonl"):
        if p.suffix.lower() == ".jsonl":
            recs = [json.loads(l) for l in text.splitlines() if l.strip()]
            return [normalize_space(r) for r in recs]
        return parse_spaces(text)
    return parse_spaces(text)

def summarize_inventory(items):
    items = list(items)
    return {"count": len(items), "total": len(items),
            "mcp_ready": sum(1 for i in items if i.get("status") == "mcp_ready"),
            "mcp_candidate": sum(1 for i in items if i.get("status") == "mcp_candidate"),
            "no_mcp": sum(1 for i in items if i.get("status") == "no_mcp"),
            "with_mcp": sum(1 for i in items if i.get("has_mcp")),
            "spaces": [i.get("name") for i in items]}

def summarize(items):
    return summarize_inventory(items)

def write_inventory(items, path, fmt="json"):
    p = Path(path)
    items = list(items)
    fmt = (fmt or "json").lower()
    if fmt == "json":
        p.write_text(json.dumps(items, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    elif fmt == "csv":
        fields = ["name", "url", "mcp_endpoint", "status", "sdk", "runtime_stage", "hardware", "likes", "downloads", "last_modified"]
        with p.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            for i in items:
                w.writerow({k: i.get(k, "") for k in fields})
    elif fmt in ("md", "markdown"):
        lines = ["| name | url | mcp_endpoint | status | sdk |", "|---|---|---|---|---|"]
        for i in items:
            lines.append("| %s | %s | %s | %s | %s |" % (i.get("name", ""), i.get("url", ""), i.get("mcp_endpoint", ""), i.get("status", ""), i.get("sdk", "")))
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        p.write_text("\n".join("%s %s %s" % (i.get("name", ""), i.get("status", ""), i.get("mcp_endpoint", "")) for i in items) + ("\n" if items else ""), encoding="utf-8")
    return p

def _fmt_from(args):
    if getattr(args, "json", False):
        return "json"
    return (getattr(args, "format", None) or "json").lower()

def main(argv=None):
    ap = argparse.ArgumentParser(description="Inventory HF Spaces MCP endpoints (offline, stdlib only, UNTESTED until runner passes).")
    ap.add_argument("input", nargs="?", default=None, help="input JSON/CSV/text file")
    ap.add_argument("--input", dest="input_opt", default=None)
    ap.add_argument("--output", "-o", default=None)
    ap.add_argument("--format", default=None, choices=["json", "csv", "md", "markdown", "text"])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--mcp-only", action="store_true")
    ap.add_argument("--check-mcp", action="store_true", help="classify MCP readiness offline (no network)")
    ap.add_argument("--sample", action="store_true", help="use a small built-in sample")
    ap.add_argument("--status", default=None, choices=["mcp_ready", "mcp_candidate", "no_mcp"], help="v2: keep only this status")
    ap.add_argument("--min-likes", type=int, default=None, help="v2: keep only spaces with at least N likes")
    ap.add_argument("--min-downloads", type=int, default=None, help="v2: keep only spaces with at least N downloads")
    ap.add_argument("--sort", default=None, choices=["name", "likes", "downloads"], help="v2: sort output (default: input order)")
    ap.add_argument("--limit", type=int, default=None, help="v2: keep only first N after filtering/sorting")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    for label, val in (("--min-likes", args.min_likes), ("--min-downloads", args.min_downloads), ("--limit", args.limit)):
        if val is not None and val < 0:
            print("error: %s must be >= 0" % label, file=sys.stderr); return 2
    inp = args.input_opt or args.input
    if args.sample and inp:
        print("error: give either an input path or --sample, not both", file=sys.stderr); return 2
    if args.sample:
        items = parse_spaces(json.dumps([
            {"id": "alice/demo", "sdk": "gradio", "likes": 3, "downloads": 10, "runtime": {"stage": "RUNNING", "hardware": {"current": "cpu-basic"}}},
            {"id": "bob/blog", "sdk": "static", "likes": 9, "downloads": 2},
        ]))
    elif inp:
        p = Path(inp)
        if not p.is_file():
            print("error: input not found (input missing): %s" % inp, file=sys.stderr); return 2
        try:
            items = load_inventory(p)
        except Exception as e:
            print("error: cannot read input %s: %s" % (inp, e), file=sys.stderr); return 2
    else:
        print("error: give an input path or --sample", file=sys.stderr); return 2
    if args.mcp_only:
        items = [i for i in items if i.get("has_mcp")]
    items = filter_inventory(items, status=args.status, min_likes=args.min_likes, min_downloads=args.min_downloads, sort=args.sort, limit=args.limit)
    fmt = _fmt_from(args)
    payload = summarize_inventory(items) if args.summary else items
    if args.output:
        try:
            if args.summary:
                Path(args.output).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            else:
                write_inventory(items, args.output, fmt)
        except OSError as e:
            print("error: cannot write output %s: %s" % (args.output, e), file=sys.stderr); return 2
    if args.summary or getattr(args, "json", False):
        print(json.dumps(payload, indent=2, sort_keys=True))
    elif fmt == "json":
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        for i in items:
            print("%s %s %s" % (i.get("name", ""), i.get("status", ""), i.get("mcp_endpoint", "")))
    return 0

if __name__ == "__main__":
    sys.exit(main())
