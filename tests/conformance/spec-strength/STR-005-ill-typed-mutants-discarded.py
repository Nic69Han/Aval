#!/usr/bin/env python3
# scenario: STR-005
# Body `a + b` on String: the arithmetic swap gives `a - b`, which `aval check` rejects (no `-` on
# String), so it must not be counted. The only other mutant under the design's operators is the
# default-value return `""`, which survives the single example. Expected: W100 with total 1, killed 0.
# Twin: the same shape on Int (`a.min(b)`, both mutants well-typed) counts 2, showing that `total` does
# count every well-typed mutant.
from _common import *

src = """module t
fn cat(a: String, b: String) -> String
  examples
    "", "" => ""
{
  return a + b
}
"""
line, col = line_of(src, "a + b")
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
check(len(d) == 1, "expected exactly one diagnostic (W100 for cat)\n" + show(r))
w = only(d, "W100", "cat")
check(len(w) == 1, "expected W100 for cat\n" + show(r))
w = w[0]
check(w.get("total") == 1, "total must be 1 (ill-typed `a - b` discarded): %r" % w)
check(w.get("killed") == 0, "killed must be 0: %r" % w)
check_survivor_shape(w)
check(len(w["survivors"]) == 1 and survivor_at(w, line, col, '""'),
      "the only survivor must be the default return `\"\"` at the start of `a + b`: %r" % w)

twin = """module t
fn pick(a: Int, b: Int) -> Int
  examples
    0, 0 => 0
{
  return a.min(b)
}
"""
r, d = strength(twin)
w = only(d, "W100", "pick")
check(len(w) == 1, "twin: expected exactly one W100 for pick\n" + show(r))
check(w[0].get("total") == 2, "twin: total must be 2 (min/max swap and default return): %r" % w[0])
print("ok")
