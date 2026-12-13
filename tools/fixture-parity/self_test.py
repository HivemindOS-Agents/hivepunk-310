#!/usr/bin/env python3
"""self_test.py - offline self-test for fixture-parity. Run alone in this folder.

The sample input and the expected output are embedded here. The expected text is
written with % formatting, not json.dumps, so it does not depend on the code
under test. The sample/ folder next to this file holds a verbatim copy of
the committed inference-license-dataset app/fixtures/sample input.txt and
its cli.out content stored as cli.txt (the host does not commit .out files);
those copies are checked here against the embedded bytes. The self-test
writes cli.txt as cli.out into a temp dir with input.txt and requires
parity exit 0 there.
"""
import contextlib, io, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parity  # noqa: E402

N1 = "Fixture sample; label copied verbatim, check source before use."
N3 = "Source does not state inference permission; builder must not infer it."
ND = "Duplicate id on purpose: builder must drop this later row."
J = '{"id": "%s", "work": "%s", "license_label": "%s", "source_url": "%s", "inference_allowed_in_source": "%s", "notes": "%s"}'

R = [
    ("ex-001", "Example Model Alpha", "sample-label-alpha", "https://example.org/models/alpha", "true", N1),
    ("ex-002", "Example Model Beta", "sample-label-beta", "https://example.org/models/beta", "false", N1),
    ("ex-003", "Example Dataset Gamma", "sample-label-gamma", "https://example.org/datasets/gamma", "unknown", N3),
    ("ex-004", "Example Tool Delta", "sample-label-delta", "https://example.org/tools/delta", "true", N1),
    ("ex-005", "Example Space Epsilon", "sample-label-epsilon", "https://example.org/spaces/epsilon", "unknown", N1),
]
DUP = ("ex-002", "Example Model Beta (duplicate fixture row)", "sample-label-beta",
       "https://example.org/models/beta", "false", ND)
INPUT = "\n".join([J % r for r in R] + [J % DUP]) + "\n"


def csv_line(r):
    notes = '"%s"' % r[5] if "," in r[5] else r[5]
    return ",".join(r[:5]) + "," + notes


EXPECTED = (
    "build: input=6 rows=5 duplicates_removed=1\n"
    "=== rows.csv ===\n"
    "id,work,license_label,source_url,inference_allowed_in_source,notes\n"
    + "".join(csv_line(r) + "\n" for r in R)
    + "=== rows.jsonl ===\n"
    + "".join((J % r) + "\n" for r in R)
).encode("utf-8")

checks = 0
failures = []


def check(name, cond):
    global checks
    checks += 1
    if not cond:
        failures.append(name)
        print("FAIL: %s" % name)


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = parity.main(argv)
    return code, out.getvalue(), err.getvalue()


def make_dir(tmp, name, input_text, expected):
    d = Path(tmp) / name
    d.mkdir()
    (d / "input.txt").write_bytes(input_text.encode("utf-8"))
    if expected is not None:
        (d / "cli.out").write_bytes(expected)
    return str(d)


def main():
    check("format_output equals hand-written expected", parity.format_output(INPUT) == EXPECTED)

    txt = EXPECTED.decode("utf-8")
    lines = txt.split("\n")
    check("build line exact", lines[0] == "build: input=6 rows=5 duplicates_removed=1")
    check("csv banner exact", lines[1] == "=== rows.csv ===")
    check("csv header exact", lines[2] == "id,work,license_label,source_url,inference_allowed_in_source,notes")
    check("csv has 5 rows", len([l for l in lines[3:8] if l]) == 5)
    check("jsonl banner exact", lines[8] == "=== rows.jsonl ===")
    jsec = txt.split("=== rows.jsonl ===\n", 1)[1]
    check("jsonl has 5 lines", len(jsec.strip("\n").split("\n")) == 5)
    check("jsonl first id ex-001", jsec.startswith('{"id": "ex-001"'))
    check("jsonl second id ex-002", jsec.split("\n")[1].startswith('{"id": "ex-002"'))
    check("duplicate row dropped", "duplicate fixture row" not in txt)
    check("ex-002 appears once", jsec.count('"id": "ex-002"') == 1)
    check("unknown passed through verbatim", '"inference_allowed_in_source": "unknown"' in jsec)
    check("comma notes quoted in csv", '"Fixture sample; label copied verbatim, check source before use."' in txt)
    check("unquoted notes kept in csv", "unknown,Source does not state inference permission; builder must not infer it." in txt)

    sample_dir = Path(__file__).resolve().parent / "sample"
    sample_input = sample_dir / "input.txt"
    sample_txt = sample_dir / "cli.txt"
    check("sample input.txt exists", sample_input.is_file())
    check("sample cli.txt exists", sample_txt.is_file())
    if sample_input.is_file():
        check("sample input.txt verbatim vs embedded", sample_input.read_bytes() == INPUT.encode("utf-8"))
    if sample_txt.is_file():
        check("sample cli.txt verbatim vs embedded", sample_txt.read_bytes() == EXPECTED)
    if sample_input.is_file() and sample_txt.is_file():
        with tempfile.TemporaryDirectory() as tmp:
            staged = Path(tmp) / "sample"
            staged.mkdir()
            shutil.copyfile(sample_input, staged / "input.txt")
            (staged / "cli.out").write_bytes(sample_txt.read_bytes())
            code, out, err = run_main([str(staged)])
            check("copied sample parity exit 0", code == 0)
            check("copied sample parity prints OK", "parity: OK" in out)
            check("copied sample parity no FAIL", "parity: FAIL" not in err)

    with tempfile.TemporaryDirectory() as tmp:
        ok = make_dir(tmp, "ok", INPUT, EXPECTED)
        code, out, err = run_main([ok])
        check("pass dir exit 0", code == 0)
        check("pass dir prints OK", "parity: OK" in out)

        code, out, err = run_main([ok, "--expected", "missing.out"])
        check("missing expected file exit 2", code == 2)

        bad = make_dir(tmp, "bad", INPUT, EXPECTED.replace(b"rows=5", b"rows=6"))
        code, out, err = run_main([bad])
        check("mismatch exit 1", code == 1)
        check("mismatch prints FAIL", "parity: FAIL" in err)
        check("mismatch names first differing line", "line 1" in err)
        check("mismatch shows expected and actual", "expected:" in err and "actual:" in err)

        trunc = make_dir(tmp, "trunc", INPUT, EXPECTED.rsplit(b"\n", 2)[0])
        code, out, err = run_main([trunc])
        check("truncated file exit 1", code == 1)
        check("truncated reports end of file", "<end of file>" in err)

        nonl = make_dir(tmp, "nonl", INPUT, EXPECTED[:-1])
        code, out, err = run_main([nonl])
        check("missing trailing newline exit 1", code == 1)
        check("missing trailing newline at line 14", "line 14" in err)

        crlf = make_dir(tmp, "crlf", INPUT.replace("\n", "\r\n"), EXPECTED)
        code, out, err = run_main([crlf])
        check("crlf input still matches", code == 0)

        badjson = make_dir(tmp, "badjson", "{not json}\n", b"x")
        code, out, err = run_main([badjson])
        check("invalid JSON exit 2", code == 2)
        check("invalid JSON no traceback", "Traceback" not in err)

        empty = make_dir(tmp, "empty", "", b"x")
        code, out, err = run_main([empty])
        check("empty input exit 2", code == 2)

        missing = make_dir(tmp, "missing", INPUT, None)
        code, out, err = run_main([missing])
        check("missing cli.out exit 2", code == 2)

    code, out, err = run_main([])
    check("no arguments exit 2", code == 2)

    print("offline=true")
    if failures:
        print("self-test: %d checks, %d failed: %s" % (checks, len(failures), ", ".join(failures)))
        print("SELFTEST FAIL")
        return 1
    print("self-test: %d checks, all passed" % checks)
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
