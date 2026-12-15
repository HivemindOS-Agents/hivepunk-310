#!/usr/bin/env python3
"""Offline self-test for two_source_check.py. Run alone in this folder."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import two_source_check as t
checks=0; failures=[]
def check(name, cond):
    global checks; checks+=1
    if not cond: failures.append(name); print("FAIL: %s" % name)
def main():
    check("registrable strips www/sub", t.registrable_domain("https://www.sub.example.com/a")=="example.com")
    check("registrable co.uk", t.registrable_domain("https://news.example.co.uk/x")=="example.co.uk")
    check("registrable distinct tld", t.registrable_domain("https://example.org/x")!="example.com")
    # same-domain duplicates: two URLs, one registrable domain -> insufficient
    r=t.check_text("CLAIM FACT: A | Sources: https://example.com/a https://docs.example.com/b\n")
    check("same-domain count 1", r["claims"][0]["distinct_domain_count"]==1)
    check("same-domain not two_source", r["claims"][0]["status"]=="insufficient_domains" and not r["ok"])
    r2=t.check_text("CLAIM FACT: A | Sources: https://example.com/a https://other.org/b\n")
    check("two domains pass", r2["ok"] and r2["claims"][0]["status"]=="two_source")
    # missing source
    r3=t.check_text("CLAIM FACT: No citations here\n")
    check("missing source status", r3["claims"][0]["status"]=="missing_source" and not r3["ok"])
    # not labelled FACT
    r4=t.check_text("CLAIM NOTE: Opinion only\nCLAIM OPINION: One source https://example.com/x\n")
    check("non-FACT not counted", r4["fact_count"]==0 and r4["ok"] and all(c["status"]=="not_fact" for c in r4["claims"]))
    # bare label without CLAIM prefix
    r5=t.check_text("FACT: Bare claim | Sources: https://a.example.com/1 https://b.example.net/2\n")
    check("bare FACT parsed", r5["fact_count"]==1 and r5["ok"])
    # sample file: 2 failures (same-domain first, missing last), NOTE ignored
    here=Path(__file__).resolve().parent
    sample=t.check_text((here/"sample_receipt.txt").read_text(), source="sample_receipt.txt")
    check("sample fact count 3", sample["fact_count"]==3)
    check("sample failures 2", sample["failure_count"]==2 and not sample["ok"])
    # CLI --json on a passing temp receipt written via sample logic: use inline file in cwd? Use tempfile
    import tempfile, os
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"r.txt"; p.write_text("CLAIM FACT: Ok | Sources: https://example.com/a https://other.org/b\n", encoding="utf-8")
        out=subprocess.run([sys.executable, str(here/"two_source_check.py"), str(p), "--json"], capture_output=True, text=True)
        check("cli --json exit 0", out.returncode==0)
        try: parsed=json.loads(out.stdout)
        except Exception: parsed={}
        check("cli --json ok true", parsed.get("ok") is True and parsed.get("two_source_count")==1)
        out2=subprocess.run([sys.executable, str(here/"two_source_check.py"), str(p)], capture_output=True, text=True)
        check("cli human exit 0", out2.returncode==0 and "PASS" in out2.stdout)
        p.write_text("CLAIM FACT: Bad | Sources: https://example.com/a https://example.com/b\n", encoding="utf-8")
        out3=subprocess.run([sys.executable, str(here/"two_source_check.py"), str(p), "--json"], capture_output=True, text=True)
        check("cli same-domain exit 1", out3.returncode==1 and json.loads(out3.stdout).get("ok") is False)
        out4=subprocess.run([sys.executable, str(here/"two_source_check.py"), str(Path(td)/"nope.txt"), "--json"], capture_output=True, text=True)
        check("cli missing file exit 2", out4.returncode==2)
    print("offline=true")
    if failures: print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures))); print("SELFTEST FAIL"); return 1
    print("self-test: %d checks, all passed" % checks); print("SELFTEST PASS"); return 0
if __name__=="__main__": sys.exit(main())
