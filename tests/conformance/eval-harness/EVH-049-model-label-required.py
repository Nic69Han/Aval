#!/usr/bin/env python3
# scenario: EVH-049
from _common import *

with tmp() as d:
    mark = os.path.join(d, "called")
    base = ["run", "--task", "HE-000", "--provider", "command", "--repairs", "0", "--aval-bin", aval_bin(),
            "--command", "touch %s; echo none" % shlex.quote(mark), "--out", os.path.join(d, "out")]
    r = harness(base)
    check(r.returncode == 2 and "--model-label" in r.stderr, "exit %d: %s" % (r.returncode, r.stderr))
    check(not os.path.exists(mark), "the provider was called")
    r = harness(base + ["--model-label", "some-model"])
    check(r.returncode == 0, r.stderr)
    check(os.path.exists(mark), "twin: the provider should be called with a label")
    check(results(os.path.join(d, "out"))["model"] == "some-model", "label not recorded")
print("ok")
