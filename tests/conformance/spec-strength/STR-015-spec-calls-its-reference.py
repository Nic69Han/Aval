#!/usr/bin/env python3
# scenario: STR-015
from _common import *

src = """module t
fn f(x: Int) -> Int
  requires x >= 0 and x < 1000
  ensures result == g(x)
  oracle g
{
  return 0
}
fn g(x: Int) -> Int
{
  return x * 2 + 1
}
fn weak(x: Int) -> Int
  requires x >= 0 and x < 1000
  ensures result == g(x) or result >= 0
  oracle g
{
  return 0
}
"""
r, d = strength(src)
check(r.returncode == 0, "expected exit 0\n" + show(r))
check(not only(d, "W102"), "g is an eligible reference\n" + show(r))
check(not only(d, "W100", "f"), "W100 reported for f\n" + show(r))
check(only(d, "W100", "weak"), "twin: W100 expected for weak\n" + show(r))
print("ok")
