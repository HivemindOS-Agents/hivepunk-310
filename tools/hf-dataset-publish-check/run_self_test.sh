#!/bin/sh
# run_self_test.sh - run this tool's offline self-test and record its exact output.
# The host runner sets SELFTEST_OUTPUT.md itself; this helper is for a local/owner run.
# Run from the tool folder:  sh run_self_test.sh
set -u
cd "$(dirname "$0")" || exit 2
python3 self_test.py > SELFTEST_OUTPUT.md 2>&1
code=$?
echo "exit=$code" >> SELFTEST_OUTPUT.md
echo "python3 self_test.py exit=$code"
exit "$code"
