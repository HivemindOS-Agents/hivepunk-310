#!/usr/bin/env python3
"""Offline self-test for two_source_check.py v2. Run alone in this folder."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import two_source_check as t
checks = 0; failures = []
def check(name, cond):
    global checks; checks += 1
    if not cond: failures.append(name); print("FAIL: %s" % name)
here = Path(__file__).resolve().parent
# registrable domains
check("co.uk registrable", t.registrable_domain("https://www.news.example.co.uk/a") == "example.co.uk")
check("www stripped", t.registrable_domain("https://www.example.com/a") == "example.com")
check("subdomain collapsed", t.registrable_domain("https://docs.example.com/a") == "example.com")
# committed sample (original behaviour preserved)
sample = (here / "sample_receipt.txt").read_text(encoding="utf-8")
rep = t.check_text(sample)
check("sample claim count", rep["claim_count"] == 4)
check("sample fact count", rep["fact_count"] == 3)
check("sample two-source count", rep["two_source_count"] == 1)
check("sample one failure (undocumented)", rep["failure_count"] == 1 and not rep["ok"])
check("sample note not_fact", [c for c in rep["claims"] if c["label"] == "NOTE"][0]["status"] == "not_fact")
# continuation-line sources (new in v2)
cont = "FACT: Cont thing verified | Sources: https://example.com/a\n- https://other.org/b\n"
r = t.check_text(cont)
check("continuation adds domain", r["claims"][0]["distinct_domain_count"] == 2 and r["ok"])
cont2 = "FACT: Bare continuation\nhttps://example.com/a\n[report](https://other.net/b)\n"
r2 = t.check_text(cont2)
check("bare+markdown continuation", r2["claim_count"] == 1 and r2["claims"][0]["distinct_domain_count"] == 2 and r2["ok"])
check("url line not a claim", all(c["label"] == "FACT" for c in r2["claims"]))
# single domain still fails by default
single = t.check_text("FACT: Only one | Sources: https://example.com/a https://docs.example.com/b")
check("single registrable fails", not single["ok"] and single["claims"][0]["status"] == "insufficient_domains")
# --min-domains threshold
three = "FACT: Three sources | Sources: https://a.com/1 https://b.org/2 https://c.net/3"
check("min2 passes three", t.check_text(three)["ok"])
check("min3 passes three", t.check_text(three, min_domains=3)["ok"])
check("min3 fails two", not t.check_text("FACT: Two | Sources: https://a.com/1 https://b.org/2", min_domains=3)["ok"])
check("min1 passes one", t.check_text("FACT: One | Sources: https://a.com/1", min_domains=1)["ok"])
try:
    t.parse_receipt(three, min_domains=0); check("min0 rejected", False)
except ValueError:
    check("min0 rejected", True)
# CLI: sample fails (undocumented FACT), a clean receipt passes, bad flag exits 2, missing file exits 2
rcli = subprocess.run([sys.executable, str(here / "two_source_check.py"), str(here / "sample_receipt.txt")], capture_output=True, text=True)
check("cli sample exit 1", rcli.returncode == 1 and "FAIL" in rcli.stdout)
rj = subprocess.run([sys.executable, str(here / "two_source_check.py"), "--json", "--min-domains", "3", str(here / "sample_receipt.txt")], capture_output=True, text=True)
try: parsed = json.loads(rj.stdout); j_ok = parsed.get("min_domains") == 3 and rj.returncode == 1
except Exception: j_ok = False
check("cli json min-domains", j_ok)
rb = subprocess.run([sys.executable, str(here / "two_source_check.py"), "--min-domains", "0", str(here / "sample_receipt.txt")], capture_output=True, text=True)
check("cli min0 exit 2", rb.returncode == 2)
rm = subprocess.run([sys.executable, str(here / "two_source_check.py"), str(here / "nope.txt")], capture_output=True, text=True)
check("cli missing exit 2", rm.returncode == 2)
print("offline=true")
if failures:
    print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures))); print("SELFTEST FAIL"); sys.exit(1)
print("self-test: %d checks, all passed" % checks); print("SELFTEST PASS")
