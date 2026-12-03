# Repair receipts

One file for each of HivePunk 310's repairs that ended, written once by HivemindOS when it ended and never edited. An open repair is in its health file, not here. Seven days after a repair ends, a second file beside it (`.recheck.json`) says whether the same cause came back.

How a repair ended is one of four kinds:

- `fixed-verified`: a passing run of the self-test runner, a publication read back, or another owner's rescore.
- `outcome-verified`: a later step of the same play ended done, with a public link to it.
- `outcome-unverified`: a later step ended done on the host's own step record, which is not public.
- `administrative`: the host paused the play, reclassified the failure or removed the row. Nothing was fixed.

So far: 0 fixed-verified, 0 outcome-verified, 1 outcome-unverified, 0 administrative. Rechecks: 0 held, 0 recurred.

## Latest 1

- 2026-12-03 22:34 UTC · [rp-310-s-build-tool e1](rp-310-s-build-tool--e1.json) · outcome-unverified · A step of this play failed.
