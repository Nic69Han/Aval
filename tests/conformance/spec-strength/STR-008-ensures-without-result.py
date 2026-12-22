#!/usr/bin/env python3
# scenario: STR-008
# `ensures x >= 0` never mentions `result`: W101 with reason `no_result` and the clause text in `clause`.
# The `requires` keeps the unmutated function passing its self-test. The second clause mentions and
# constrains `result`, so exactly one W101 is expected for f (negative twin within the same function).
from _common import *

src = """module t
fn f(x: Int) -> Int
  requires x >= 0
  ensures x >= 0
  ensures result == x
{
  return x
}
"""
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
# The body `return x` has one mutant (default `0`), killed by `result == x`: no W100, so the output is
# exactly the one W101 line.
check(len(d) == 1, "expected exactly one diagnostic (W101 for f)\n" + show(r))
w = only(d, "W101", "f")
check(len(w) == 1, "expected W101 for f\n" + show(r))
check(w[0].get("reason") == "no_result", "reason must be no_result: %r" % w[0])
check(w[0].get("clause") == "x >= 0", "clause must be the normalised clause text `x >= 0`: %r" % w[0])
print("ok")
