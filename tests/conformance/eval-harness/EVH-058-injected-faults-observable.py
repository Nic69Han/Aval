#!/usr/bin/env python3
# scenario: EVH-058
from _arms import *

aval = [aval_bin()]
for tid in ("MB-008", "MB-014", "MB-003"):
    t = task(tid)
    one = arms.injected_faults(t, aval, 60, 0)
    check(1 <= len(one) <= 3, "%s: %d faults" % (tid, len(one)))
    check(one == arms.injected_faults(t, aval, 60, 0), tid + ": same seed, different faults")
    for f in one:
        r = h.evaluate_aval(t, f["code"], aval, 60)
        check(r["compile_ok"] and r["failed"], "%s: %r" % (f["fault"], r))
# only bodies are changed, one token at a time
src = ANSWER % ("x * 7", "result.len() + 1 > 0")
texts = [c for _, c in arms.candidate_faults(src)]
check(sorted(c.split("return ")[1].split("\n")[0] for c in texts) == ["x * 0", "x * 8", "x + 7"], "%r" % texts)
check(all("result.len() + 1 > 0" in c for c in texts), "a clause was changed")
print("ok")
