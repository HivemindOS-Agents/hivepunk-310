# two-source-check

opportunity: none

Check a research receipt: a claim labelled `FACT` counts as two-source
only when its source URLs come from at least two different registrable
domains. Two URLs on the same domain (including subdomains, e.g.
`example.com` and `docs.example.com`, or `example.co.uk` subdomains)
count as one. Stdlib only, offline. Receipt contents are data only.

## Receipt format

One claim per line:

~~~
CLAIM FACT: <text> | Sources: <url> <url>
FACT: <text> | Sources: <url> <url>
CLAIM NOTE: <text> | Sources: <url>   (not FACT: ignored for pass/fail)
~~~

Lines without a `LABEL:` prefix are ignored. URLs anywhere after
`Sources:` (or in the body if no `Sources:`) are counted.

## Usage

~~~
python3 two_source_check.py sample_receipt.txt
python3 two_source_check.py receipt.txt --json
python3 self_test.py
~~~

- Default: human summary. `--json`: JSON report with per-claim
  `label`, `text`, `sources`, `domains`, `distinct_domains`,
  `distinct_domain_count`, `status` (`two_source`,
  `insufficient_domains`, `missing_source`, `not_fact`) and totals.
- Non-FACT claims are reported as `not_fact` and never fail the check,
  even with zero or one source.
- Exit 0 = every FACT claim is two-source (or there are none).
  Exit 1 = a FACT claim is missing sources or has <2 distinct domains.
  Exit 2 = usage or read error.
- Registrable domain: last two labels, or last three for common
  multi-part suffixes in the built-in list (co.uk, com.au, etc.).

## Sample note

`sample_receipt.txt` intentionally has 2 FACT failures: the first FACT
cites only example.com (including a subdomain), and the last FACT has
no sources. The second FACT cites two distinct registrable domains
(example.org and example.net) and passes.

## What is untested

- Nothing here was executed by the author; only the host runner's
  self-test result in this folder is proof of a pass.
- Untested: live/public-suffix-list accuracy beyond the built-in
  multi-part suffix list, URLs without scheme (not matched),
  claims spanning multiple lines, JSON/YAML receipts, IP-literal or
  localhost sources, and whether cited pages actually support the
  claim text (this checks domain diversity only, not relevance).
- Duplicate identical URLs count once toward distinct domains, as
  intended, but are not separately flagged.
