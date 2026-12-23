#!/usr/bin/env python3
# scenario: STR-003
# Each survivor of a W100 has `op` (string), `at` ([line, column] in the original body) and `mutant`
# (source text of the mutated expression). Design decisions: `at` is the position of the mutated token
# (the method name for a method swap, the start of the returned expression for the default-value
# operator) and `mutant` is the source text of the smallest enclosing mutated expression.
# `pick` has exactly two mutants, both surviving the single example: `a.max(b)` (at the `min` token) and
# `0` (at the `a` that starts `a.min(b)`). The W100 also carries `score`, `killed` and `total`.
from _common import *

src = """module t
fn pick(a: Int, b: Int) -> Int
  examples
    0, 0 => 0
{
  return a.min(b)
}
"""
line, col = line_of(src, "a.min(b)")
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
check(len(d) == 1, "expected exactly one diagnostic (W100 for pick)\n" + show(r))
w = only(d, "W100", "pick")
check(len(w) == 1, "expected W100 for pick\n" + show(r))
w = w[0]
for k in ("score", "killed", "total"):
    check(is_number(w.get(k)), "field %s missing or not a number: %r" % (k, w))
check_survivor_shape(w)
check(w.get("total") == 2 and w.get("killed") == 0 and len(w["survivors"]) == 2,
      "expected total 2, killed 0, two survivors: %r" % w)
check(survivor_at(w, line, col + 2, "a.max(b)"), "no survivor `a.max(b)` at the `min` token: %r" % w)
check(survivor_at(w, line, col, "0"), "no survivor `0` at the start of `a.min(b)`: %r" % w)
ops = [s["op"] for s in w["survivors"]]
check(len(set(ops)) == 2, "the two survivors come from different operators but share op %r" % ops)
print("ok")
