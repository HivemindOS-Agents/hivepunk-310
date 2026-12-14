#!/usr/bin/env python3
"""self_test.py - offline self-test for backlog_lint. Run alone in this folder."""
import contextlib, io, json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backlog_lint  # noqa: E402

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
        code = backlog_lint.main(argv)
    return code, out.getvalue(), err.getvalue()


def kinds(summary):
    return sorted(e["kind"] for e in summary["errors"])


def main():
    good = "id,title,notes\n1,Alpha,hello\n2,Beta,world\n"
    s = backlog_lint.lint_text(good, "good.csv")
    check("good ok", s["ok"] is True)
    check("good header", s["header"] == ["id", "title", "notes"])
    check("good row_count 2", s["row_count"] == 2)
    check("good no errors", s["errors"] == [])
    check("good no credentials", s["credentials"] == [])

    s = backlog_lint.lint_text("\ufeffid,title\n1,Alpha\n", "bom.csv")
    check("bom header stripped", s["header"] == ["id", "title"] and s["ok"] is True)

    s = backlog_lint.lint_text("id;title\n1;Alpha\n2;Beta\n", "semi.csv")
    check("semicolon delimiter", s["ok"] is True and s["header"] == ["id", "title"] and s["row_count"] == 2)

    s = backlog_lint.lint_text("id\ttitle\n1\tAlpha\n", "tab.csv")
    check("tab delimiter", s["ok"] is True and s["header"] == ["id", "title"] and s["row_count"] == 1)

    check("detect comma fallback", backlog_lint.detect_delimiter("id,title\n") == ",")
    check("detect semicolon", backlog_lint.detect_delimiter("id;title;notes\n") == ";")

    dup = "id,title\n1,Alpha\n2,Beta\n1,Again\n"
    s = backlog_lint.lint_text(dup, "dup.csv")
    check("dup not ok", s["ok"] is False)
    check("dup ids map", s["duplicate_ids"] == {"1": [2, 4]})
    check("dup kind", kinds(s) == ["duplicate_id"])

    empty = "id,title\n1,Alpha\n\n,  \n2,Beta\n"
    s = backlog_lint.lint_text(empty, "empty.csv")
    check("empty rows listed", s["empty_rows"] == [3, 4])
    check("empty rows not counted", s["row_count"] == 2)
    check("empty rows are errors", kinds(s) == ["empty_row", "empty_row"])

    secret_value = "hunter2-do-not-print"
    cred = "id,title,notes\n1,Alpha,password=%s\n" % secret_value
    s = backlog_lint.lint_text(cred, "cred.csv")
    check("cred not ok", s["ok"] is False)
    check("cred pattern", s["credentials"] == [{"line": 2, "column": "notes", "pattern": "assigned_secret"}])
    check("cred kind", "credential_like_token" in kinds(s))
    check("cred value redacted", secret_value not in json.dumps(s))

    hf = "id,notes\n1,hf_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"
    s = backlog_lint.lint_text(hf, "hf.csv")
    check("hf pattern", [c["pattern"] for c in s["credentials"]] == ["hf_token"])
    check("hf value redacted", "hf_aaaa" not in json.dumps(s))

    s = backlog_lint.lint_text("", "blank.csv")
    check("empty file missing header", kinds(s) == ["missing_header"] and s["header"] == [])

    s = backlog_lint.lint_text("title,notes\nAlpha,hello\n", "noid.csv")
    check("missing id column", kinds(s) == ["missing_id_column"])
    check("missing id still counts rows", s["row_count"] == 1)

    s = backlog_lint.lint_text("id,id\n1,2\n", "duph.csv")
    check("duplicate header", "duplicate_header" in kinds(s))

    ragged = "id,title,notes\n1,Alpha\n,Beta,extra,cells\n"
    s = backlog_lint.lint_text(ragged, "ragged.csv")
    check("ragged rows", kinds(s) == ["empty_id", "ragged_row", "ragged_row"])

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "backlog.csv"
        p.write_bytes(b"\xef\xbb\xbf" + b"id;title\n1;Alpha\n")
        code, out, err = run_main([str(p)])
        check("cli bom+semicolon exit 0", code == 0)
        check("cli bom+semicolon json", json.loads(out)["header"] == ["id", "title"])
        p.write_text(good, encoding="utf-8")
        code, out, err = run_main([str(p)])
        check("cli good exit 0", code == 0)
        parsed = json.loads(out)
        check("cli good json ok", parsed["ok"] is True and parsed["row_count"] == 2)
        check("cli good no traceback", "Traceback" not in err)
        p.write_text(dup, encoding="utf-8")
        code, out, err = run_main([str(p)])
        check("cli dup exit 1", code == 1)
        check("cli dup json", json.loads(out)["duplicate_ids"] == {"1": [2, 4]})
        p.write_text(cred, encoding="utf-8")
        code, out, err = run_main([str(p)])
        check("cli cred exit 1", code == 1)
        check("cli cred value redacted", secret_value not in out and secret_value not in err)
        code, out, err = run_main([str(Path(tmp) / "missing.csv")])
        check("cli missing exit 2", code == 2)
        check("cli missing json read_error", json.loads(out)["errors"][0]["kind"] == "read_error")
        check("cli missing no traceback", "Traceback" not in err)

    code, out, err = run_main([])
    check("cli no args exit 2", code == 2)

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
