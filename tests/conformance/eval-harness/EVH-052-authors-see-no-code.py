#!/usr/bin/env python3
# scenario: EVH-052
# Every prompt sent by `collect` is recorded; the authors answer with marked text, invalid at first so
# that the repair prompts are covered too.
from _arms import *

ids = ["MB-008", "MB-014"]
with tmp() as d:
    good = {}
    for i in ids:
        ref = open(task(i).reference_path("aval")).read()
        good[i] = {"contract": ["CONTRACT_MARK", ref],
                   "tests": ["TESTS_MARK", fence("json", json.dumps(task(i).hidden[:2]))]}
    arms_cli(["collect", "--only", ",".join(ids), "--provider", "replay", "--max-calls", "20", "--out", d,
              "--responses", dump(os.path.join(d, "r.json"), good)])
    got = json.load(open(os.path.join(d, "authors.json")))["items"]
    check(sorted(got) == sorted("%s/%s" % (i, r) for i in ids for r in ("contract", "tests")), sorted(got))
    for key, rec in got.items():
        tid, role = key.split("/")
        t = task(tid)
        check(rec["usable"] and len(rec["attempts"]) == 2, "%s: %r" % (key, rec))
        prompts_ = "\n".join(a["prompt"] for a in rec["attempts"])
        check(t.statement.strip() in prompts_ and t.aval_signature() in prompts_, key + ": statement or signature missing")
        check(("TESTS_MARK" if role == "contract" else "CONTRACT_MARK") not in prompts_, key + ": sees the other author")
        for lang in h.LANGS:
            body = h.extract_code(open(t.reference_path(lang)).read(), lang)
            for line in body.splitlines():
                if line.strip().startswith(("return", "let ")):
                    check(line.strip() not in prompts_, "%s: reference line shown: %s" % (key, line))
        shown = arms.statement_example(t)[0]
        for c in t.hidden:
            text = ", ".join(h.aval_literal(v, y) for v, y in zip(c["args"], t.ptypes))
            check(c["args"] == shown or len(text) < 8 or text not in prompts_, "%s: hidden case shown: %s" % (key, text))
print("ok")
