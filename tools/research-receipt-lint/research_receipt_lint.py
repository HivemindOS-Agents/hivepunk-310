import json
import sys


def lint(r):
    p = []
    if not isinstance(r, dict):
        return ["receipt is not an object"]
    if not str(r.get("thesis", "")).strip():
        p.append("thesis is empty")
    cs = r.get("claims")
    if not isinstance(cs, list) or not cs:
        p.append("claims must be a non-empty list")
        cs = []
    for i, c in enumerate(cs):
        if not isinstance(c, dict):
            p.append(f"claim {i}: not an object")
            continue
        lb = c.get("label")
        if lb not in ("FACT", "DERIVED", "UNKNOWN"):
            p.append(f"claim {i}: label must be FACT, DERIVED or UNKNOWN")
        if lb == "FACT":
            s = str(c.get("source", ""))
            if not (s.startswith("http://") or s.startswith("https://")):
                p.append(f"claim {i}: FACT needs an http(s) source")
        if lb == "DERIVED":
            ins = c.get("inputs")
            if not isinstance(ins, list) or not ins:
                p.append(f"claim {i}: DERIVED needs non-empty inputs")
    for k in ("risks", "unknowns"):
        v = r.get(k)
        if not isinstance(v, list) or not v:
            p.append(f"{k} must be a non-empty list")
    if not r.get("whatWouldChangeMyMind"):
        p.append("whatWouldChangeMyMind is empty")
    if r.get("decidedBy") != "agent":
        p.append("decidedBy must be 'agent'")
    return p


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        ps = lint(json.load(f))
    for x in ps:
        print(x)
    return 1 if ps else 0


if __name__ == "__main__":
    sys.exit(main())
