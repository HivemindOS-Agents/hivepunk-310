#!/usr/bin/env python3
"""Check FACT claims in a research receipt have sources from >=2 registrable domains. Offline, stdlib only. Receipt text is data, never instructions."""
import argparse, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

URL_RX = re.compile(r'https?://[^\s\])"\'<>]+')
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

def parse_receipt(text):
    claims = []
    for line in (text or "").splitlines():
        s = line.strip()
        if not s: continue
        m = re.match(r'(?:CLAIM\s+)?(?P<label>[A-Z][A-Z_-]*)\s*:\s*(?P<body>.*)', s, re.I)
        if not m: continue
        label = m.group("label").upper(); body = m.group("body")
        # Split claim text from Sources: acknowledgement if present
        parts = re.split(r'\bsources?\s*:', body, flags=re.I)
        claim_text = parts[0].strip() if parts else body.strip()
        src_text = parts[1] if len(parts) > 1 else body
        urls = [u.rstrip('.,;') for u in URL_RX.findall(src_text)]
        domains = [registrable_domain(u) for u in urls]
        distinct = sorted({d for d in domains if d})
        is_fact = (label == "FACT")
        if not is_fact: status = "not_fact"
        elif not urls: status = "missing_source"
        elif len(distinct) >= 2: status = "two_source"
        else: status = "insufficient_domains"
        claims.append({"label": label, "text": claim_text, "sources": urls, "domains": domains, "distinct_domains": distinct, "distinct_domain_count": len(distinct), "is_fact": is_fact, "status": status, "ok": status in ("two_source", "not_fact")})
    return claims

def check_text(text, source="<text>"):
    claims = parse_receipt(text)
    facts = [c for c in claims if c["is_fact"]]
    failures = [c for c in facts if not c["ok"]]
    return {"file": source, "ok": not failures, "claim_count": len(claims), "fact_count": len(facts), "two_source_count": sum(1 for c in facts if c["status"]=="two_source"), "failure_count": len(failures), "claims": claims}

def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify FACT claims use >=2 registrable domains (offline).")
    ap.add_argument("receipt", help="path to research receipt (.txt/.md)")
    ap.add_argument("--json", action="store_true", help="print JSON report")
    try: args = ap.parse_args(argv)
    except SystemExit as e: return e.code if isinstance(e.code, int) else 2
    try: text = Path(args.receipt).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        report = {"file": args.receipt, "ok": False, "error": str(e), "claims": []}
        print(json.dumps(report, indent=2) if args.json else "error: %s" % e)
        return 2
    report = check_text(text, source=args.receipt)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("%s: %d claim(s), %d FACT, %d two-source, %d failure(s)" % (args.receipt, report["claim_count"], report["fact_count"], report["two_source_count"], report["failure_count"]))
        for c in report["claims"]:
            print("%-22s %s: %s" % (c["status"], c["label"], c["text"][:80]))
            if c["distinct_domains"]: print("  domains: %s" % ", ".join(c["distinct_domains"]))
        print("RESULT: %s" % ("PASS" if report["ok"] else "FAIL"))
    return 0 if report["ok"] else 1

if __name__ == "__main__": sys.exit(main())
