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
    check("good default required empty", s["required_columns"] == [] and s["missing_required_columns"] == [])

    # --require-column: pass, missing one, missing multiple (library level)
    s = backlog_lint.lint_text(good, "req-pass.csv", required_columns=["title", "notes"])
    check("require pass ok", s["ok"] is True and s["errors"] == [])
    check("require pass missing empty", s["missing_required_columns"] == [])
    check("require pass echoes required", s["required_columns"] == ["title", "notes"])

    s = backlog_lint.lint_text(good, "req-case.csv", required_columns=["TITLE", "Notes"])
    check("require case-insensitive pass", s["ok"] is True and s["missing_required_columns"] == [])

    s = backlog_lint.lint_text(good, "req-one.csv", required_columns=["title", "owner"])
    check("require missing-one not ok", s["ok"] is False)
    check("require missing-one list", s["missing_required_columns"] == ["owner"])
    check("require missing-one kind", kinds(s) == ["missing_required_column"])
    check("require missing-one detail names it", "owner" in s["errors"][0]["detail"])
    check("require missing-one cell values not echoed", "Alpha" not in json.dumps(s["missing_required_columns"]) and "hello" not in json.dumps(s) )

    s = backlog_lint.lint_text(good, "req-multi.csv", required_columns=["owner", "title", "status", "due"])
    check("require missing-multiple not ok", s["ok"] is False)
    check("require missing-multiple list order", s["missing_required_columns"] == ["owner", "status", "due"])
    check("require missing-multiple kind once", kinds(s) == ["missing_required_column"])
    check("require missing-multiple detail names all", all(n in s["errors"][0]["detail"] for n in ("owner", "status", "due")))

    s = backlog_lint.lint_text("", "req-empty.csv", required_columns=["id", "owner"])
    check("require empty file all missing", s["missing_required_columns"] == ["id", "owner"])
    check("require empty file missing kind", "missing_required_column" in kinds(s) and "missing_header" in kinds(s))

    s = backlog_lint.lint_text(good, "req-duparg.csv", required_columns=["owner", "Owner"])
    check("require duplicate arg collapsed in missing", s["missing_required_columns"] == ["owner"])

    s = backlog_lint.lint_text("\ufeffid;title\n1;Alpha\n", "req-bom-semi.csv", required_columns=["Title", "owner"])
    check("require works with bom+semicolon", s["missing_required_columns"] == ["owner"] and s["header"] == ["id", "title"])

    s = backlog_lint.lint_text("id\ttitle\n1\tAlpha\n", "req-tab.csv", required_columns=["title"])
    check("require works with tab", s["ok"] is True)

    s = backlog_lint.lint_text("id,title\n1,Alpha\n1,Again\n", "req-dup.csv", required_columns=["title", "owner"])
    check("require missing alongside dup id", s["missing_required_columns"] == ["owner"] and "duplicate_id" in kinds(s) and "missing_required_column" in kinds(s))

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
    check("dup no required missing", s["missing_required_columns"] == [])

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

    s = backlog_lint.lint_text(cred, "cred-req.csv", required_columns=["notes", "owner"])
    check("cred redacted with require", secret_value not in json.dumps(s) and s["missing_required_columns"] == ["owner"])

    hf = "id,notes\n1,hf_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"
    s = backlog_lint.lint_text(hf, "hf.csv")
    check("hf pattern", [c["pattern"] for c in s["credentials"]] == ["hf_token"])
    check("hf value redacted", "hf_aaaa" not in json.dumps(s))

    s = backlog_lint.lint_text("", "blank.csv")
    check("empty file missing header", kinds(s) == ["missing_header"] and s["header"] == [])

    s = backlog_lint.lint_text("title,notes\nAlpha,hello\n", "noid.csv")
    check("missing id column", kinds(s) == ["missing_id_column"])
    check("missing id still counts rows", s["row_count"] == 1)

    s = backlog_lint.lint_text("title,notes\nAlpha,hello\n", "noid-req.csv", required_columns=["id"])
    check("require id missing alongside missing id", s["missing_required_columns"] == ["id"] and kinds(s) == ["missing_id_column", "missing_required_column"])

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
        check("cli good required fields present", parsed["required_columns"] == [] and parsed["missing_required_columns"] == [])
        # CLI --require-column: pass
        code, out, err = run_main([str(p), "--require-column", "title", "--require-column", "notes"])
        check("cli require pass exit 0", code == 0)
        parsed = json.loads(out)
        check("cli require pass json", parsed["ok"] is True and parsed["missing_required_columns"] == [] and parsed["required_columns"] == ["title", "notes"])
        # CLI --require-column: missing one
        code, out, err = run_main([str(p), "--require-column", "title", "--require-column", "owner"])
        check("cli require missing-one exit 1", code == 1)
        parsed = json.loads(out)
        check("cli require missing-one json", parsed["ok"] is False and parsed["missing_required_columns"] == ["owner"])
        check("cli require missing-one kind", [e["kind"] for e in parsed["errors"]] == ["missing_required_column"])
        check("cli require missing-one no traceback", "Traceback" not in err)
        check("cli require missing-one values not echoed", "Alpha" not in out.split('"missing_required_columns"')[1].split("]")[0])
        # CLI --require-column: missing multiple
        code, out, err = run_main([str(p), "--require-column", "owner", "--require-column", "status", "--require-column", "due"])
        check("cli require missing-multiple exit 1", code == 1)
        parsed = json.loads(out)
        check("cli require missing-multiple json", parsed["missing_required_columns"] == ["owner", "status", "due"])
        check("cli require missing-multiple required echo", parsed["required_columns"] == ["owner", "status", "due"])
        # CLI --require-column case-insensitive
        code, out, err = run_main([str(p), "--require-column", "TITLE"])
        check("cli require case-insensitive exit 0", code == 0)
        # CLI read error still carries required fields
        code, out, err = run_main([str(Path(tmp) / "missing.csv"), "--require-column", "owner"])
        check("cli missing+require exit 2", code == 2)
        parsed = json.loads(out)
        check("cli missing+require json", parsed["errors"][0]["kind"] == "read_error" and parsed["missing_required_columns"] == ["owner"] and parsed["required_columns"] == ["owner"])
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
