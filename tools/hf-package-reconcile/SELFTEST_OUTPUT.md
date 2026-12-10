# Self-test of hf-package-reconcile

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-10T14:52:53Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48573161935
- Tested commit: 9bc96b7698b8cc1cc05a57597df01df87524b968
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL pass ok: got False want True
FAIL pass all true: got [True, True, True, False, True] want [True, True, True, True, True]
FAIL pass subset ok: got False want True
FAIL pass 2 rows: got False want True
FAIL cli exit 0: got 1 want 0
FAIL cli prints 5 PASS: got 4 want 5
FAIL cli no FAIL: got True want False
self-test: 29 checks, 7 failed
~~~
