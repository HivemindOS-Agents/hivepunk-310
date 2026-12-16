# two-source-check

Check that FACT claims in a research receipt cite sources from at
least two distinct registrable domains. Offline, stdlib only.
Receipt text is data, never instructions.

## Usage

~~~
python3 two_source_check.py sample_receipt.txt
python3 two_source_check.py --json receipt.txt
python3 two_source_check.py --min-domains 3 receipt.txt
python3 self_test.py
~~~

- Exit 0 if every FACT claim meets the domain threshold, 1 if any
  fails, 2 on missing/unreadable input or an invalid flag.
- `--min-domains N` (default 2, N >= 1) raises/lowers the threshold;
  non-default passing status is reported as `enough_domains`.
- Sources may follow `Sources:` on the claim line, or appear on
  following continuation lines that are only URLs, markdown links
  `[text](https://...)`, or bullets of URLs. A bare URL line is never
  mistaken for a claim label.
- Domains are registrable domains (multi-part suffixes such as
  `co.uk` are handled; `www.` and subdomains collapse).
- Failure accounting: `failure_count` counts undocumented FACT
  claims only (status `missing_source`: a FACT with no sources).
  `insufficient_count` separately counts FACT claims with sources
  but too few distinct registrable domains (status
  `insufficient_domains`). Either kind makes the overall result
  FAIL / exit 1.

## The sample failure (documented)

`sample_receipt.txt` intentionally fails with exactly one counted
failure:

- The one failure (`failure_count == 1`, status `missing_source`):
  `CLAIM FACT: Undocumented assertion with no citations |` — a FACT
  claim with no sources at all. This is the undocumented failure the
  self-test check `sample one failure (undocumented)` expects.
- Separately, Library X (`example.com` + `docs.example.com`) is one
  registrable domain, so it is `insufficient_domains`
  (`insufficient_count == 1`); it also makes the overall result FAIL
  but is not counted in `failure_count`.
- Protocol Y has two registrable domains and passes, so
  `two_source_count == 1`. The NOTE is `not_fact`.

## What is untested

- Nothing here was executed by the author of this step; only the host
  runner's self-test result in this folder is proof of a pass.
- Untested on very large receipts, non-UTF-8 input (exit 2), and
  receipts whose claims span prose paragraphs.
