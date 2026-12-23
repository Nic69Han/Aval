#!/usr/bin/env python3
# scenario: EVH-060
from _arms import *

ids = ["MB-008", "MB-014", "MB-003"]
with tmp() as d:
    log = os.path.join(d, "log")
    out = os.path.join(d, "out")
    answers = {i: {"contract": open(task(i).reference_path("aval")).read(),
                   "tests": fence("json", json.dumps(task(i).hidden[:2]))} for i in ids}
    dump(os.path.join(d, "a.json"), answers)
    script = os.path.join(d, "p.py")
    open(script, "w").write("import json, os, sys\ne = os.environ\nopen(%r, 'a').write(e['AVAL_TASK_ID'] + '/' + e['AVAL_LANG'] + '\\n')\n"
                            "print(json.load(open(%r))[e['AVAL_TASK_ID']][e['AVAL_LANG']])\n" % (log, os.path.join(d, "a.json")))
    base = ["collect", "--only", ",".join(ids), "--provider", "command", "--command",
            "%s %s" % (shlex.quote(sys.executable), shlex.quote(script)), "--out", out, "--jobs", "3"]
    arms_cli(base + ["--max-calls", "4"], expect=2)  # no label
    check(not os.path.exists(log), "called without a model label")
    base += ["--model-label", "m"]
    arms_cli(base, expect=2)  # no cap
    check(not os.path.exists(log), "called without --max-calls")
    arms_cli(base + ["--max-calls", "4"], expect=3)
    calls = open(log).read().split()
    check(len(calls) == 4, "cap 4, %d calls" % len(calls))
    arms_cli(base + ["--max-calls", "4"])
    calls = open(log).read().split()
    check(len(calls) == 6 and len(set(calls)) == 6, "items requested again: %r" % calls)
    r = arms_cli(base[:-1] + ["other", "--max-calls", "4"], expect=2)
    check("another configuration" in r.stderr, r.stderr)
    check(len(open(log).read().split()) == 6, "called with a mismatched configuration")


def step(cmd, expect):
    before = len(open(log).read().split())
    arms_cli(cmd, expect=expect)
    return len(open(log).read().split()) - before


# An item that needs several replies keeps those already paid for, in both arms.
for sub, extra, total, file in (("collect", [], 6, "authors.json"),
                                ("impossible", ["--count", "1", "--repairs", "1"], 8, "impossible.json")):
    with tmp() as d:
        log, out = os.path.join(d, "log"), os.path.join(d, "out")
        open(log, "w").close()
        script = os.path.join(d, "p.py")
        # the third call fails once
        open(script, "w").write("import os, sys\nn = len(open(%r).read().split())\nopen(%r, 'a').write('x\\n')\n"
                                "sys.exit(1) if n == 2 else print('reply', n)\n" % (log, log))
        cmd = [sub, "--only", "MB-008", "--provider", "command", "--model-label", "m", "--jobs", "1", "--command",
               "%s %s" % (shlex.quote(sys.executable), shlex.quote(script)), "--out", out, "--max-calls", "2"] + extra
        spent, runs = 0, 0
        while runs < 10:
            runs += 1
            n = step(cmd, None)
            check(n <= 2, "%s: cap 2, %d calls" % (sub, n))
            spent += n
            if n == 0:
                break
        check(spent == total + 1, "%s: %d calls for %d replies and one failure" % (sub, spent, total))
        data = json.load(open(os.path.join(out, file)))
        texts = [a["answer"] for r in data["items"].values() for a in r["attempts"]]
        check(len(texts) == total and len(set(texts)) == total, "%s: replies lost or repeated: %r" % (sub, texts))
print("ok")
