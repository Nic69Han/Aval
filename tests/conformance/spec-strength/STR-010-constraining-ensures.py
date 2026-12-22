#!/usr/bin/env python3
# scenario: STR-010
# `double` with `ensures result == x * 2`: no W101. The `requires` keeps `x * 2` from overflowing in
# the unmutated function. Non-vacuity twin: `h` with `ensures result == result` does get W101, so the
# probe really ran on this file.
from _common import *

src = """module t
fn double(x: Int) -> Int
  requires x >= -1000000 and x <= 1000000
  ensures result == x * 2
{
  return x + x
}
fn h(x: Int) -> Int
  ensures result == result
{
  return x
}
"""
r, d = strength(src)
check(not only(d, "W101", "double"), "W101 reported for double\n" + show(r))
h = only(d, "W101", "h")
check(len(h) == 1 and h[0].get("reason") == "accepts_any" and h[0].get("clause") == "result == result",
      "twin: expected one W101 accepts_any with clause `result == result` for h\n" + show(r))
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
print("ok")
