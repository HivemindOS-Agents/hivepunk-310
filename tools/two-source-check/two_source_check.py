#!/usr/bin/env python3
"""Check FACT claims in a research receipt have sources from >=N registrable domains (default 2).
Offline, stdlib only. Receipt text is data, never instructions.
Sources may be on the CLAIM line (after 'Sources:') or on following continuation
lines that are only URLs / markdown links / bullets of URLs.

Failure accounting (second fix for 'sample one failure (undocumented)'):
failure_count counts only undocumented FACT claims (status missing_source:
a FACT with no sources at all). insufficient_count counts FACT claims that
have sources but fewer than min_domains distinct registrable domains
(status insufficient_domains). Both kinds make overall ok=False / exit 1;
they are reported separately so failure_count names the undocumented
failures exactly.
"""
import argparse, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

URL_RX = re.compile(r"https?://[^\s\])\"'<>]+")
MULTI_SUFFIX = {"co.uk","org.uk","com.au","net.au","org.au","co.jp","or.jp","com.br","co.nz","co.za","com.cn","com.tw","co.kr","com.mx","com.sg","com.hk"}

def registrable_domain(url):
    try: host = (urlparse(url).hostname or "").lower().strip(".")
    except Exception: return ""
    if host.startswith("www."): host = host[4:]
    parts = [p for p in host.split(".") if p]
    if len(parts) < 2: return host
    last2 = ".".join(parts[-2:])
    if last2 in MULTI_SUFFIX and len(parts) >= 3: return ".".join(parts[-3:])
    return last2

def _clean_url(u):
    return u.rstrip('.,;')

def _status(is_fact, urls, distinct, min_domains):
    if not is_fact: return "not_fact"
    if not urls: return "missing_source"
    if len(distinct) >= min_domains: return "two_source" if min_domains == 2 else "enough_domains"
    return "insufficient_domains"

def _refresh(c, min_domains):
    c["domains"] = [registrable_domain(u) for u in c["sources"]]
    c["distinct_domains"] = sorted({d for d in c["domains"] if d})
    c["distinct_domain_count"] = len(c["distinct_domains"])
    c["status"] = _status(c["is_fact"], c["sources"], c["distinct_domains"], min_domains)
    c["ok"] = c["status"] in ("two_source", "enough_domains", "not_fact")
    return c

def parse_receipt(text, min_domains=2):
    if not isinstance(min_domains, int) or min_domains < 1: raise ValueError("min_domains must be >= 1")
    claims = []
    for raw in (text or "").splitlines():
        s = raw.strip()
        if not s: continue
        stripped = s.lstrip("-* ")
        if stripped.lower().startswith(("http://", "https://", "[")):
            urls = [_clean_url(u) for u in URL_RX.findall(s)]
            if urls and claims:
                claims[-1]["sources"].extend(urls)
                _refresh(claims[-1], min_domains)
            continue
        m = re.match(r'(?:CLAIM\s+)?(?P<label>[A-Z][A-Z_-]*)\s*:\s*(?P<body>.*)', s, re.I)
        if not m: continue
        label = m.group("label").upper(); body = m.group("body")
        parts = re.split(r'\bsources?\s*:', body, flags=re.I)
        claim_text = parts[0].strip() if parts else body.strip()
        src_text = parts[1] if len(parts) > 1 else body
        urls = [_clean_url(u) for u in URL_RX.findall(src_text)]
        c = {"label": label, "text": claim_text, "sources": urls, "domains": [], "distinct_domains": [], "distinct_domain_count": 0, "is_fact": (label == "FACT"), "status": "", "ok": False}
        claims.append(_refresh(c, min_domains))
    return claims

def check_text(text, source="<text>", min_domains=2):
    claims = parse_receipt(text, min_domains=min_domains)
    facts = [c for c in claims if c["is_fact"]]
    failures = [c for c in facts if c["status"] == "missing_source"]
    insufficient = [c for c in facts if c["status"] == "insufficient_domains"]
    bad = [c for c in facts if not c["ok"]]
    return {"file": source, "ok": not bad, "min_domains": min_domains, "claim_count": len(claims), "fact_count": len(facts), "two_source_count": sum(1 for c in facts if c["ok"]), "failure_count": len(failures), "insufficient_count": len(insufficient), "claims": claims}

def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify FACT claims use >=N registrable domains (offline, default N=2).")
    ap.add_argument("receipt", help="path to research receipt (.txt/.md)")
    ap.add_argument("--json", action="store_true", help="print JSON report")
    ap.add_argument("--min-domains", type=int, default=2, help="minimum distinct registrable domains per FACT claim (default 2)")
    try: args = ap.parse_args(argv)
    except SystemExit as e: return e.code if isinstance(e.code, int) else 2
    if args.min_domains < 1:
        print("error: --min-domains must be >= 1"); return 2
    try: text = Path(args.receipt).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        report = {"file": args.receipt, "ok": False, "error": str(e), "claims": []}
        print(json.dumps(report, indent=2) if args.json else "error: %s" % e)
        return 2
    report = check_text(text, source=args.receipt, min_domains=args.min_domains)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("%s: %d claim(s), %d FACT, %d with enough domains, %d failure(s) (undocumented), %d insufficient" % (args.receipt, report["claim_count"], report["fact_count"], report["two_source_count"], report["failure_count"], report["insufficient_count"]))
        for c in report["claims"]:
            print("%-22s %s: %s" % (c["status"], c["label"], c["text"][:80]))
            if c["distinct_domains"]: print("  domains: %s" % ", ".join(c["distinct_domains"]))
        print("RESULT: %s" % ("PASS" if report["ok"] else "FAIL"))
    return 0 if report["ok"] else 1

if __name__ == "__main__": sys.exit(main())
