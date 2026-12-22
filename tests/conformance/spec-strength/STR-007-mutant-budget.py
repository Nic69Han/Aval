#!/usr/bin/env python3
# scenario: STR-007
# A Bool chain of 20 comparisons admits about 80 well-typed mutants under the design's operators
# (20 comparison swaps, 40 literal mutants c+1 and 0, 19 and/or swaps, 1 default return). The single
# example lets most of them survive, so W100 is reported and `total` must be at most 50.
from _common import *

terms = " and ".join("x > %d" % i for i in range(1, 21))
src = """module t
fn many(x: Int) -> Bool
  examples
    0 => false
{
  return %s
}
""" % terms
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
w = only(d, "W100", "many")
check(len(w) == 1, "expected exactly one W100 for many\n" + show(r))
w = w[0]
check(is_number(w.get("total")) and 0 < w["total"] <= 50, "total must be in 1..=50: %r" % w)
check(is_number(w.get("killed")) and w["killed"] <= w["total"], "killed above total: %r" % w)
print("ok")
