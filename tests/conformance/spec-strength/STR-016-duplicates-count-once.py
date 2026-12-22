#!/usr/bin/env python3
# scenario: STR-016
from _common import *

src = """module t
fn f(x: Int) -> Int
  ensures result == result
{
  return 5
}
"""
r, d = strength(src)
w = only(d, "W100", "f")
check(len(w) == 1, "W100 expected\n" + show(r))
check(w[0]["total"] == 2, "expected total 2 (6 and 0): %r" % w[0])
print("ok")
