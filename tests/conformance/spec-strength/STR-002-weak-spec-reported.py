#!/usr/bin/env python3
# scenario: STR-002
# `add` with the bounded `requires`, only `ensures result == result` and body `a + b`: W100 for add,
# score below 0.8, at least one survivor. Under the design's operators the body has exactly two mutants,
# `a - b` (arithmetic swap, at the `+` token) and `0` (default-value return, at the start of `a + b`);
# `result == result` kills neither, so total 2, killed 0. Only W codes are printed, so the exit code is 0.
from _common import *

src = """module t
fn add(a: Int, b: Int) -> Int
  requires a >= 0 and a < 1000 and b >= 0 and b < 1000
  ensures result == result
{
  return a + b
}
"""
line, col = line_of(src, "a + b")
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
w = only(d, "W100", "add")
check(len(w) == 1, "expected exactly one W100 for add\n" + show(r))
w = w[0]
check(is_number(w.get("score")) and w["score"] < 0.8, "score missing or not below 0.8: %r" % w)
check_survivor_shape(w)
check(len(w["survivors"]) >= 1, "no survivors: %r" % w)
check(w.get("total") == 2 and w.get("killed") == 0, "expected total 2, killed 0: %r" % w)
check(survivor_at(w, line, col + 2, "a - b"), "no survivor `a - b` at the `+` token: %r" % w)
check(survivor_at(w, line, col, "0"), "no survivor `0` at the start of the returned expression: %r" % w)
print("ok")
