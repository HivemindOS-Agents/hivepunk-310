# Self-test of hf-mcp-spaces-inventory

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-10T04:47:18Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48474557082
- Tested commit: 3c1fe7a90f0f4bb0e7c95b04a6780623729f465e
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
error: refusing non-list page from https://huggingface.co/api/spaces?filter=mcp-server&limit=100
FAIL inv stats: got {'entries_seen': 4, 'skipped_no_id': 1, 'duplicates_removed': 1} want {'entries_seen': 5, 'skipped_no_id': 1, 'duplicates_removed': 1}
self-test: 35 checks, 1 failed
~~~
