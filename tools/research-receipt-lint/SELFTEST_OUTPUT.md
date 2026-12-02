# Self-test of research-receipt-lint

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-02T23:27:21Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/46994717349
- Tested commit: 119535b5f1b6d734e83c8d5debd71f8453e2f368
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
/tmp/tmpgg3vou5i/badname.json: FAIL (1 errors)
ok   main: bad file exit 1
/tmp/tmpgg3vou5i/2025-01-02-junk.json: UNREADABLE: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
ok   main: junk json exit 2
/tmp/tmpgg3vou5i/none.json: UNREADABLE: [Errno 2] No such file or directory: '/tmp/tmpgg3vou5i/none.json'
ok   main: missing file exit 2
ok   main: no args exit 2
all checks passed
~~~
