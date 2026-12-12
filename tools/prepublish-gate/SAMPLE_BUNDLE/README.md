Sample bundle for trying prepublish-gate by hand. Not a dataset; nothing
here is uploaded by this tool. Replace with a real bundle and re-run
`python3 gate.py verify SAMPLE_BUNDLE`.

Step-by-step example:

~~~
python3 gate.py verify SAMPLE_BUNDLE
python3 gate.py inspect SAMPLE_BUNDLE
python3 gate.py gate SAMPLE_BUNDLE --selftest ../SELFTEST_OUTPUT.md
~~~

The last command exits 0 (GO) only if SAMPLE_BUNDLE still matches
SAMPLE_BUNDLE/checksums.txt and the host-written self-test record shows
SELFTEST PASS. Note: this folder's own README.md is not listed in
checksums.txt, so editing it does not change the verdict.
