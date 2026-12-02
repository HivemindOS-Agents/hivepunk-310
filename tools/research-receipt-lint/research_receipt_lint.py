#!/usr/bin/env python3
"""Lint a research receipt JSON (research/<date>-<slug>.json). Stdlib only.

Usage: python3 research_receipt_lint.py FILE [FILE...]
Exit: 0 all clean, 1 lint errors, 2 unreadable / bad JSON / no args.
Lint reads files only. It makes no network calls and does not verify sources.
"""
import json
import os
import re
import sys

LABELS = ("FACT", "DERIVED", "UNKNOWN")
URL_RE = re.compile(r"^https?://[^\s/]+\.[^\s/]+\S*$")
TX_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
COMMIT_RE = re.compile(r"^([0-9a-f]{40}|commit:[0-9a-f]{7,40})$")
NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*\.json$")


def valid_source(s):
    return isinstance(s, str) and bool(
        URL_RE.match(s) or TX_RE.match(s) or COMMIT_RE.match(s))


def _nonempty_str(v):
    return isinstance(v, str) and v.strip() != ""


def _str_list(data, key, errors, allow_str=False):
    v = data.get(key)
    if v is None:
        errors.append("E_MISSING: '%s' is required" % key)
        return
    if allow_str and _nonempty_str(v):
        return
    if not isinstance(v, list) or not v:
        errors.append("E_LIST: '%s' must be a non-empty list of strings" % key)
        return
    for i, item in enumerate(v):
        if not _nonempty_str(item):
            errors.append("E_LIST: '%s'[%d] must be a non-empty string" % (key, i))


def _sources_of(claim):
    s = claim.get("source", claim.get("sources"))
    if s is None:
        return []
    return s if isinstance(s, list) else [s]


def lint(data):
    """Return (errors, warnings) for a parsed receipt."""
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["E_TYPE: receipt must be a JSON object"], warnings

    if not _nonempty_str(data.get("thesis")):
        errors.append("E_THESIS: 'thesis' must be a non-empty string")
    _str_list(data, "risks", errors)
    _str_list(data, "unknowns", errors)
    _str_list(data, "changeMind", errors, allow_str=True)
    if data.get("decidedBy") != "agent":
        errors.append('E_DECIDEDBY: "decidedBy" must be exactly "agent"')

    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("E_CLAIMS: 'claims' must be a non-empty list")
        return errors, warnings

    ids = set()
    for i, c in enumerate(claims):
        cid = c.get("id") if isinstance(c, dict) else None
        if _nonempty_str(cid):
            if cid in ids:
                errors.append("E_DUPID: claim id '%s' repeated" % cid)
            ids.add(cid)

    seen = set()
    for i, c in enumerate(claims):
        tag = "claims[%d]" % i
        if not isinstance(c, dict):
            errors.append("E_CLAIM: %s must be an object" % tag)
            continue
        cid = c.get("id")
        if _nonempty_str(cid):
            tag += " (%s)" % cid
        if not _nonempty_str(c.get("text")):
            errors.append("E_TEXT: %s needs non-empty 'text'" % tag)
        label = c.get("label")
        if label not in LABELS:
            errors.append("E_LABEL: %s label must be one of FACT, DERIVED, UNKNOWN (got %r)"
                          % (tag, label))
        elif label == "FACT":
            srcs = _sources_of(c)
            if not srcs:
                errors.append("E_FACT_SOURCE: %s is FACT but has no source" % tag)
            for s in srcs:
                if not valid_source(s):
                    errors.append("E_FACT_SOURCE: %s source %r is not a URL, tx hash or commit"
                                  % (tag, s))
        elif label == "DERIVED":
            inp = c.get("inputs")
            if not isinstance(inp, list) or not inp:
                errors.append("E_DERIVED_INPUTS: %s is DERIVED but has no inputs list" % tag)
            else:
                for x in inp:
                    if not _nonempty_str(x):
                        errors.append("E_DERIVED_INPUTS: %s has an empty input" % tag)
                    elif _nonempty_str(cid) and x == cid:
                        errors.append("E_DERIVED_SELF: %s lists itself as input" % tag)
                    elif x in ids:
                        if x not in seen:
                            warnings.append("W_ORDER: %s uses claim '%s' defined later" % (tag, x))
                    elif not valid_source(x):
                        errors.append("E_DERIVED_INPUTS: %s input %r is neither a claim id nor a source"
                                      % (tag, x))
        elif label == "UNKNOWN" and _sources_of(c):
            warnings.append("W_UNKNOWN_SOURCE: %s is UNKNOWN but cites a source; relabel?" % tag)
        if _nonempty_str(cid):
            seen.add(cid)
    return errors, warnings


def lint_file(path):
    """Return (errors, warnings); raises OSError/ValueError on unreadable input."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    errors, warnings = lint(data)
    if not NAME_RE.match(os.path.basename(path)):
        warnings.append("W_FILENAME: expected <YYYY-MM-DD>-<slug>.json, got %s"
                        % os.path.basename(path))
    return errors, warnings


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: research_receipt_lint.py FILE [FILE...]", file=sys.stderr)
        return 2
    rc = 0
    for p in argv:
        try:
            errors, warnings = lint_file(p)
        except (OSError, ValueError) as e:
            print("%s: UNREADABLE: %s" % (p, e))
            rc = max(rc, 2)
            continue
        for w in warnings:
            print("%s: warning: %s" % (p, w))
        for e in errors:
            print("%s: error: %s" % (p, e))
        print("%s: %s" % (p, "FAIL (%d errors)" % len(errors) if errors else "OK"))
        if errors:
            rc = max(rc, 1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
