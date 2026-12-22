#!/usr/bin/env python3
# scenario: STR-012
# A correct oracle `g` and a stub body `return 0` that fails its self-test (T600 against the oracle on
# non-empty lists). Strength is measured on the oracle: no W102. The oracle body `xs.len()` has exactly
# one mutant, the default return `0`, which the spec `ensures result >= 0` accepts (mutants of the oracle
# are compared against the spec clauses only), so W100 is reported for f with total 1 and that survivor
# at the start of the oracle's returned expression. This shows the oracle, not the stub, was mutated
# (the stub `return 0` admits no mutant at all: its default return would be a no-op).
from _common import *

src = """module t
fn f(xs: List<Int>) -> Int
  ensures result >= 0
  oracle g
{
  return 0
}
fn g(xs: List<Int>) -> Int
{
  return xs.len()
}
"""
line, col = line_of(src, "return xs.len()")
col += len("return ")
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
check(not only(d, "W102"), "W102 reported although the oracle is a reference\n" + show(r))
w = only(d, "W100", "f")
check(len(w) == 1, "expected one W100 for f (measured on the oracle)\n" + show(r))
w = w[0]
check_survivor_shape(w)
check(w.get("total") == 1 and w.get("killed") == 0, "expected total 1, killed 0: %r" % w)
check(survivor_at(w, line, col, "0"), "no survivor `0` at the oracle's returned expression: %r" % w)
print("ok")
