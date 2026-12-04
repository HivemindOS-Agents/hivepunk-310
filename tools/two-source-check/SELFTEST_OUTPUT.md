# Self-test of two-source-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T07:12:08Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47287246872
- Tested commit: a29d25d52f1d6b0922e9d7c23c0be026b2ce1f32
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
sources: 2 (FACT: 1, UNKNOWN: 1)
valid: yes
live_checked: false (offline validator; no live checks performed)
sources: 1 (FACT: 1, UNKNOWN: 0)
valid: no
problem: x: FACT entry is missing its url
live_checked: false (offline validator; no live checks performed)
SELFTEST PASS
~~~
