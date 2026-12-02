#!/usr/bin/env python3
"""Self-test: runs the linter on embedded fixtures. No network. Exit 0 only if all pass."""
import copy
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research_receipt_lint as L  # noqa: E402

TX = "0x" + "ab" * 32
GOOD = {
    "thesis": "Option A is cheaper than option B for small volumes.",
    "claims": [
        {"id": "c1", "text": "A costs 2 per unit.", "label": "FACT",
         "source": "https://example.com/pricing"},
        {"id": "c2", "text": "Payment settled.", "label": "FACT", "source": TX},
        {"id": "c3", "text": "Fix landed.", "label": "FACT", "source": "commit:abc1234"},
        {"id": "c4", "text": "A is cheaper at 10 units.", "label": "DERIVED",
         "inputs": ["c1", "https://example.com/b"]},
        {"id": "c5", "text": "Large-volume price is not public.", "label": "UNKNOWN"},
    ],
    "risks": ["Prices may change."],
    "unknowns": ["Large-volume pricing."],
    "changeMind": ["A published volume discount for B."],
    "decidedBy": "agent",
}


def mut(fn):
    d = copy.deepcopy(GOOD)
    fn(d)
    return d


def drop(k):
    return lambda d: d.pop(k)


BAD = [  # (name, receipt, expected error code)
    ("no thesis", mut(drop("thesis")), "E_THESIS"),
    ("blank thesis", mut(lambda d: d.update(thesis="  ")), "E_THESIS"),
    ("no risks", mut(drop("risks")), "E_MISSING"),
    ("empty unknowns", mut(lambda d: d.update(unknowns=[])), "E_LIST"),
    ("no changeMind", mut(drop("changeMind")), "E_MISSING"),
    ("decidedBy human", mut(lambda d: d.update(decidedBy="human")), "E_DECIDEDBY"),
    ("no decidedBy", mut(drop("decidedBy")), "E_DECIDEDBY"),
    ("no claims", mut(lambda d: d.update(claims=[])), "E_CLAIMS"),
    ("bad label", mut(lambda d: d["claims"][0].update(label="fact")), "E_LABEL"),
    ("fact no source", mut(lambda d: d["claims"][0].pop("source")), "E_FACT_SOURCE"),
    ("fact bad source", mut(lambda d: d["claims"][0].update(source="trust me")), "E_FACT_SOURCE"),
    ("short tx", mut(lambda d: d["claims"][1].update(source="0x1234")), "E_FACT_SOURCE"),
    ("bare short hex", mut(lambda d: d["claims"][2].update(source="abc1234")), "E_FACT_SOURCE"),
    ("derived no inputs", mut(lambda d: d["claims"][3].pop("inputs")), "E_DERIVED_INPUTS"),
    ("derived bad input", mut(lambda d: d["claims"][3].update(inputs=["nope"])), "E_DERIVED_INPUTS"),
    ("derived self", mut(lambda d: d["claims"][3].update(inputs=["c4"])), "E_DERIVED_SELF"),
    ("dup id", mut(lambda d: d["claims"][1].update(id="c1")), "E_DUPID"),
    ("no text", mut(lambda d: d["claims"][4].update(text="")), "E_TEXT"),
    ("claim not object", mut(lambda d: d["claims"].append("x")), "E_CLAIM"),
]

fails = []


def check(name, cond):
    if not cond:
        fails.append(name)
    print(("ok   " if cond else "FAIL ") + name)


def main():
    e, w = L.lint(GOOD)
    check("good fixture has no errors", e == [])
    check("good fixture has no warnings", w == [])
    check("changeMind may be a string",
          L.lint(mut(lambda d: d.update(changeMind="new data")))[0] == [])
    check("non-object receipt rejected", any("E_TYPE" in x for x in L.lint([1])[0]))
    for name, rec, code in BAD:
        errs, _ = L.lint(rec)
        check("bad: %s -> %s" % (name, code), any(x.startswith(code) for x in errs))
    _, w = L.lint(mut(lambda d: d["claims"][4].update(source="https://example.com/x")))
    check("warn: UNKNOWN with source", any(x.startswith("W_UNKNOWN_SOURCE") for x in w))
    fwd = mut(lambda d: d["claims"][0].update(label="DERIVED", inputs=["c4"]))
    check("warn: forward reference", any(x.startswith("W_ORDER") for x in L.lint(fwd)[1]))
    check("40-hex commit ok", L.valid_source("a" * 40))

    with tempfile.TemporaryDirectory() as td:
        good_p = os.path.join(td, "2025-01-02-pricing.json")
        bad_p = os.path.join(td, "badname.json")
        junk_p = os.path.join(td, "2025-01-02-junk.json")
        with open(good_p, "w") as f:
            json.dump(GOOD, f)
        with open(bad_p, "w") as f:
            json.dump(mut(drop("thesis")), f)
        with open(junk_p, "w") as f:
            f.write("{not json")
        e, w = L.lint_file(good_p)
        check("file: good path clean", e == [] and w == [])
        e, w = L.lint_file(bad_p)
        check("file: bad name warns", any(x.startswith("W_FILENAME") for x in w))
        check("main: good file exit 0", L.main([good_p]) == 0)
        check("main: bad file exit 1", L.main([bad_p]) == 1)
        check("main: junk json exit 2", L.main([junk_p]) == 2)
        check("main: missing file exit 2", L.main([os.path.join(td, "none.json")]) == 2)
        check("main: no args exit 2", L.main([]) == 2)

    if fails:
        print("%d check(s) failed" % len(fails))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
