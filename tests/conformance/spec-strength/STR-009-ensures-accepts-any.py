#!/usr/bin/env python3
# scenario: STR-009
# `ensures result.len() >= 0` on a List<Int> result holds for every perturbed result: W101 with reason
# `accepts_any`. Twin: `ensures result.len() == xs.len()` rejects the `[]` and "first element dropped"
# perturbations, so no W101 for g.
from _common import *

src = """module t
fn f(xs: List<Int>) -> List<Int>
  ensures result.len() >= 0
{
  return xs.reverse()
}
fn g(xs: List<Int>) -> List<Int>
  ensures result.len() == xs.len()
{
  return xs.reverse()
}
"""
r, d = strength(src)
w = only(d, "W101", "f")
check(len(w) == 1, "expected exactly one W101 for f\n" + show(r))
check(w[0].get("reason") == "accepts_any", "reason must be accepts_any: %r" % w[0])
check(w[0].get("clause") == "result.len() >= 0", "clause must be the normalised clause text: %r" % w[0])
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
check(not only(d, "W101", "g"), "twin: W101 reported for g\n" + show(r))
print("ok")
