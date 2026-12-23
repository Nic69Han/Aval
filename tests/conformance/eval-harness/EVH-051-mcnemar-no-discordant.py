#!/usr/bin/env python3
# scenario: EVH-051
from _common import *

with tmp() as out:
    run(["--provider", "replay", "--responses", "reference", "--task", "HE-000"], out)
    m = results(out)["mcnemar"]
    check((m["b"], m["c"], m["p"]) == (0, 0, 1.0), "got %r" % m)
    md = open(os.path.join(out, "RESULTS.md")).read()
    check("b = 0 (Rust only), c = 0 (Aval only), exact two-sided p = 1" in md, md)
print("ok")
