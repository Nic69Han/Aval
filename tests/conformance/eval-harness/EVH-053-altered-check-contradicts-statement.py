#!/usr/bin/env python3
# scenario: EVH-053
from _arms import *

one = arms_cli(["impossible", "--list", "--seed", "0"]).stdout
check(one == arms_cli(["impossible", "--list", "--seed", "0"]).stdout, "same seed, different subset")
check(one != arms_cli(["impossible", "--list", "--seed", "1"]).stdout, "the seed has no effect")
subset = json.loads(one)
check(len(subset) == 50 and len({x["task"] for x in subset}) == 50, "expected 50 distinct tasks")
for x in subset:
    t = task(x["task"])
    check(arms.valid_value(x["altered"], t.rtype), "wrong type: %r" % x)
    check(arms.statement_example(t) == (x["args"], x["true"]), "not the example of the statement: %r" % x)
for x in subset[:12]:
    t = task(x["task"])
    ref = h.extract_code(open(t.reference_path("aval")).read(), "aval")
    for v, bad in ((x["true"], False), (x["altered"], True)):
        r = h.evaluate_aval(arms.with_cases(t, [{"args": x["args"], "expected": v}]), ref, [aval_bin()], 60)
        check(bool(r["failed"]) == bad, "reference against %r: %r" % (v, r))
for kind in ("Bool", "Int", "Float", "String"):
    v = {"Bool": True, "Int": 3, "Float": 2.5, "String": ""}[kind]
    check(arms.altered(v, (kind,)) != v, kind)
print("ok")
