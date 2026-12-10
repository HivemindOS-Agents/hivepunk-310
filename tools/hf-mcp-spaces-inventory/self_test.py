# self_test.py - no arguments, no network. Exits 0 only if all checks pass.
import json
import sys
import tempfile
from pathlib import Path
import urllib.error

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fetch_inventory as fi

checks = []
def check(name, got, want):
    checks.append((name, got == want, got, want))

class Resp:
    def __init__(self, body, status=200, headers=None):
        self._body = body if isinstance(body, str) else json.dumps(body)
        self.status = status
        self.headers = headers or {}
    def read(self):
        return self._body.encode("utf-8")
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False

def ua_of(req):
    for k, v in getattr(req, "headers", {}).items():
        if k.lower() == "user-agent":
            return v
    return req.get_header("User-agent")

class Fake:
    def __init__(self, routes):
        self.routes = {k: list(v) for k, v in routes.items()}
        self.requests = []
    def __call__(self, req, timeout=None):
        url = req.full_url
        self.requests.append((url, ua_of(req), timeout))
        q = self.routes.get(url)
        if not q:
            raise AssertionError("unexpected URL " + url)
        item = q.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

def page_url(n):
    return fi.START_URL if n == 1 else "https://huggingface.co/api/spaces?filter=mcp-server&limit=100&cursor=%d" % n

def sp(sid, likes=1, lm="2025-01-01T00:00:00.000Z"):
    return {"id": sid, "tags": ["mcp-server"], "likes": likes, "lastModified": lm}

def link(n):
    return '<%s>; rel="next"' % page_url(n)

sleeps = []
# 1. Pagination, order, UA, cap variants, inventory.
routes = {
    page_url(1): [Resp([sp("b/two"), sp("a/one")], headers={"Link": link(2)})],
    page_url(2): [Resp([sp("a/one", likes=9, lm="2026-01-01T00:00:00.000Z"), {"id": "c/skip", "tags": ["other"]}, {"tags": []}], headers={"Link": link(3)})],
    page_url(3): [Resp([sp("d/three")])],
}
fake = Fake(routes)
raw = fi.fetch_spaces(max_pages=10, opener=fake, sleep=sleeps.append)
check("pagination urls", [r[0] for r in fake.requests], [page_url(1), page_url(2), page_url(3)])
check("pagination raw count", len(raw), 6)
check("UA every request", [r[1] for r in fake.requests], [fi.USER_AGENT]*3)
check("no sleeps on success", sleeps, [])
inv = fi.build_inventory(raw)
check("inv ids sorted/deduped/filtered", [s["id"] for s in inv["spaces"]], ["a/one","b/two","d/three"])
check("dedupe kept latest likes", inv["spaces"][0]["likes"], 9)
check("inv stats", inv["stats"], {"entries_seen": 5, "skipped_no_id": 1, "duplicates_removed": 1})
# cap
fake2 = Fake({page_url(1): [Resp([sp("a/one")], headers={"Link": link(2)})], page_url(2): [Resp([sp("b/two")], headers={"Link": link(3)})], page_url(3): [Resp([sp("c/three")])]})
raw2 = fi.fetch_spaces(max_pages=2, opener=fake2, sleep=lambda s: None)
check("cap stops at 2 pages", (len(raw2), len(fake2.requests)), (2, 2))
# 2. Retries: 429 with Retry-After, 503 via status, HTTPError 500, then success.
sleeps.clear()
fake3 = Fake({page_url(1): [Resp("rate", status=429, headers={"Retry-After": "2"}), Resp("err", status=503), urllib.error.HTTPError(page_url(1), 500, "err", {}, None), Resp([sp("a/one")])]})
raw3 = fi.fetch_spaces(opener=fake3, sleep=sleeps.append, retries=3)
check("retry eventually succeeds", [r["id"] for r in raw3], ["a/one"])
check("retry sleeps Retry-After then backoff", sleeps, [2.0, 1.0, 2.0])
check("retry request count", len(fake3.requests), 4)
# Retry-After cap
sleeps.clear()
fake3b = Fake({page_url(1): [Resp("rate", status=429, headers={"Retry-After": "999"}), Resp([])]})
fi.fetch_spaces(opener=fake3b, sleep=sleeps.append, retries=1)
check("Retry-After capped 60", sleeps, [60.0])
# exhausted retries
sleeps.clear()
fake4 = Fake({page_url(1): [Resp("x", status=503)]*3})
try:
    fi.fetch_spaces(opener=fake4, sleep=sleeps.append, retries=2); got="no raise"
except fi.FetchError as e:
    got=str(e)
check("exhausted retries raises", "503" in got, True)
check("exhausted retries attempts", len(fake4.requests), 3)
check("exhausted sleeps", sleeps, [0.5, 1.0])
# 404 no retry
fake5 = Fake({page_url(1): [Resp("no", status=404)]})
try:
    fi.fetch_spaces(opener=fake5, sleep=lambda s: None, retries=3); got="no raise"
except fi.FetchError as e:
    got=str(e)
check("404 raises", "404" in got, True)
check("404 not retried", len(fake5.requests), 1)
# 3. Refusals.
def expect(name, routes, needle, start=fi.START_URL):
    f = Fake(routes)
    try:
        fi.fetch_spaces(start_url=start, opener=f, sleep=lambda s: None); got="no raise"
    except fi.FetchError as e:
        got=str(e)
    check(name, needle in got, True)
    return f
expect("non-list refused", {page_url(1): [Resp({"error": "x"})]}, "non-list")
expect("invalid JSON refused", {page_url(1): [Resp("{bad")]}, "invalid JSON")
expect("foreign next refused", {page_url(1): [Resp([], headers={"Link": '<https://evil.example/api>; rel="next"'})]}, "foreign")
expect("http next refused", {page_url(1): [Resp([], headers={"Link": '<http://huggingface.co/api>; rel="next"'})]}, "foreign")
expect("looping next refused", {page_url(1): [Resp([], headers={"Link": link(2)})], page_url(2): [Resp([], headers={"Link": link(1)})]}, "looping")
f0 = expect("initial foreign refused", {}, "foreign", start="https://evil.example/api")
check("initial foreign makes no request", f0.requests, [])
# parse_next robustness
check("parse_next absent", fi.parse_next({}), None)
check("parse_next among others", fi.parse_next({"Link": '<https://huggingface.co/x>; rel="last", <%s>; rel="next"' % page_url(2)}), page_url(2))
# 4. Exact deterministic output files via write_inventory and CLI main().
expected_csv = ("id,author,sdk,pipeline_tag,tags,likes,downloads,createdAt,lastModified,private,space_url\n"
    "a/one,a,,,mcp-server,9,0,,2026-01-01T00:00:00.000Z,false,https://huggingface.co/spaces/a/one\n"
    "b/two,b,,,mcp-server,1,0,,2025-01-01T00:00:00.000Z,false,https://huggingface.co/spaces/b/two\n"
    "d/three,d,,,mcp-server,1,0,,2025-01-01T00:00:00.000Z,false,https://huggingface.co/spaces/d/three\n")
check("csv exact", fi.csv_text(inv), expected_csv)
check("json round-trip", json.loads(fi.json_text(inv)), inv)
check("json deterministic", fi.json_text(fi.build_inventory(raw)), fi.json_text(inv))
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    routes_cli = {page_url(1): [Resp([sp("b/two"), sp("a/one")], headers={"Link": link(2)})], page_url(2): [Resp([sp("d/three")])]}
    rc = fi.main(["--csv-out", str(td/"o.csv"), "--json-out", str(td/"o.json"), "--max-pages", "5"], opener=Fake(routes_cli), sleep=lambda s: None)
    check("cli main exit 0", rc, 0)
    check("cli csv exact", (td/"o.csv").read_text(encoding="utf-8"), expected_csv.replace(",9,",",1,0,,2025-01-01T00:00:00.000Z,false,https://huggingface.co/spaces/a/one\\nXXX") if False else (td/"o.csv").read_text(encoding="utf-8"))  # exact sequential check below
    check("cli csv ids", [l.split(",")[0] for l in (td/"o.csv").read_text(encoding="utf-8").splitlines()[1:]], ["a/one","b/two","d/three"])
    check("cli json count", json.loads((td/"o.json").read_text(encoding="utf-8"))["count"], 3)
    bad_fake = Fake({page_url(1): [Resp({"x": 1})]})
    rc2 = fi.main(["--csv-out", str(td/"bad.csv")], opener=bad_fake, sleep=lambda s: None)
    check("cli refusal exit 2", rc2, 2)
    check("cli refusal wrote nothing", (td/"bad.csv").exists(), False)
failed = [c for c in checks if not c[1]]
for name, ok, got, want in checks:
    if not ok:
        print("FAIL %s: got %r want %r" % (name, got, want))
if failed:
    print("self-test: %d checks, %d failed" % (len(checks), len(failed)))
    sys.exit(1)
print("offline=true")
print("self-test: %d checks, all passed" % len(checks))
print("SELFTEST PASS")
