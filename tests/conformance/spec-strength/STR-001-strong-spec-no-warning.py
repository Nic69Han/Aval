#!/usr/bin/env python3
# scenario: STR-001
# A strong spec for abs gets no W100 and the exit code is 0. Non-vacuity twin in the same file: a
# function with a weak spec does get W100 (so the command really evaluates mutants), and warnings alone
# still give exit 0.
# The `requires` only excludes i64::MIN, whose negation overflows (T700) in the unmutated body.
from _common import *

src = """module t
fn abs(x: Int) -> Int
  requires x > -9223372036854775807
  ensures result >= 0
  ensures result == x or result == -x
{
  return if x < 0 { -x } else { x }
}
fn weak(x: Int) -> Int
  ensures result == result
{
  return x
}
"""
r, d = strength(src)
check(r.returncode == 0, "expected exit 0\n" + show(r))
check(not only(d, "W100", "abs"), "W100 reported for abs\n" + show(r))
check(only(d, "W100", "weak"), "twin: W100 not reported for weak (spec `ensures result == result`)\n" + show(r))
print("ok")
