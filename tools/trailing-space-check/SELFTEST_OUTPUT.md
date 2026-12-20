# Self-test of trailing-space-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-20T04:12:04Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50579455617
- Tested commit: 8d894ae82c8995e4dcaf2b4be04cc335d408581a
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
PASS trailing: exit=0 {'ok': False, 'trailing_lines': 2}
PASS none: exit=0 {'ok': True, 'trailing_lines': 0}
PASS empty: exit=0 {'ok': True, 'trailing_lines': 0}
PASS partial: exit=0 {'ok': False, 'trailing_lines': 1}
PASS missing: exit=2 {'ok': False, 'trailing_lines': 0}
All self-test checks passed.
~~~
