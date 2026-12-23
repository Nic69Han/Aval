#!/usr/bin/env python3
# scenario: EVH-050
from _arms import *

def row(i, a, r):
    return {"id": str(i), "aval": {"outcome": "x", "pass_at_1": a}, "rust": {"outcome": "x", "pass_at_1": r}}

rows = [row(i, False, True) for i in range(6)] + [row(6, True, False), row(7, True, True), row(8, False, False)]
m = h.mcnemar(rows, ["aval", "rust"])
check((m["b"], m["c"], m["p"]) == (6, 1, 0.125), "got %r" % m)
check(h.mcnemar(rows, ["aval"]) is None, "needs both languages")
rows[0]["aval"]["outcome"] = "provider_error"
check(h.mcnemar(rows, ["aval", "rust"])["b"] == 5, "provider errors must be left out")
check(abs(h.binomial_tail(13, 16) - 697 / 65536) < 1e-12, "one-sided tail")
print("ok")
