# Self-test of mcp-two-source-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-19T02:17:41Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50430196071
- Tested commit: 2c8b4a7fda03be26c88e9b37242334a6f15ef080
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
Traceback (most recent call last):
rk/bee-self-test/bee-self-test/work/tools/mcp-two-source-check/self_test.py", line 48, in main
    check("| owner_beta | likes | 5 | 7 |" in md, "md mismatch row: %r" % md)
    ~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "[redacted]", line 17, in check
    raise AssertionError(msg)
AssertionError: md mismatch row: '# Two-source check report\n\n| metric | count |\n|---|---|\n| primary | 3 |\n| secondary | 3 |\n| matched | 2 |\n| matched_clean | 1 |\n| matched_with_mismatches | 1 
~~~
