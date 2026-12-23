#!/usr/bin/env python3
# scenario: STR-014
from _common import *

src = """module t
fn abs(x: Int) -> Int
  requires x > -9223372036854775807
  ensures result >= 0
  ensures result == x or result == -x
{
  return if x < 0 { -x } else { x }
}
fn clamp(x: Int) -> Int
  ensures result == x.max(0).min(10)
{
  return if x < 0 { 0 } else if x > 10 { 10 } else { x }
}
fn max3(a: Int, b: Int, c: Int) -> Int
  ensures result >= a and result >= b and result >= c
  ensures result == a or result == b or result == c
{
  return if a >= b and a >= c { a } else if b >= c { b } else { c }
}
fn weak(x: Int) -> Int
  requires x > -9223372036854775807
  ensures result == result
{
  return if x < 0 { -x } else { x }
}
"""
r, d = strength(src)
check(r.returncode == 0, "expected exit 0\n" + show(r))
for fn in ("abs", "clamp", "max3"):
    check(not only(d, "W100", fn), "W100 reported for %s\n%s" % (fn, show(r)))
w = only(d, "W100", "weak")
check(len(w) == 1, "twin: W100 expected for weak\n" + show(r))
w = w[0]
# `x <= 0` and `x < 1` give the same result as `x < 0`; branch swap and default value do not.
check(w.get("equivalent") == 2, "expected equivalent 2: %r" % w)
check((w["killed"], w["total"]) == (0, 2), "expected 0 of 2: %r" % w)
check(len(w["survivors"]) == 2, "expected 2 survivors: %r" % w)
check(not [s for s in w["survivors"] if s["op"] == "comparison"], "equivalent mutant listed: %r" % w)
print("ok")
