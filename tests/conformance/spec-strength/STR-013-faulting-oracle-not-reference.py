#!/usr/bin/env python3
# scenario: STR-013
# `f`: the oracle `g` (`x * x`) overflows on generated inputs, so it is not an eligible reference
# (design, "Eligible reference"); the stub body `return 0` fails its self-test (it differs from the
# oracle), so the body is not eligible either: W102 for f, and no mutant evaluated. With the weak spec
# `ensures result == result`, any evaluation would show up: mutants of either `g` or the body survive
# (W100), and the result probe would report W101 `accepts_any`; neither may appear for f.
# The W102 `reason` is not asserted: the spec only names `no_oracle_and_failing_body`, and this
# function has an oracle.
# Twin `f2`: same weak spec and stub body, but its oracle `g2` (`x.min(x)`) never faults, so it is the
# reference: no W102, and W100 for f2 whose survivors all lie in g2's body.
from _common import *

src = """module t
fn f(x: Int) -> Int
  ensures result == result
  oracle g
{
  return 0
}
fn g(x: Int) -> Int
{
  return x * x
}
fn f2(x: Int) -> Int
  ensures result == result
  oracle g2
{
  return 0
}
fn g2(x: Int) -> Int
{
  return x.min(x)
}
"""
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
check(len(only(d, "W102", "f")) == 1, "expected one W102 for f\n" + show(r))
check(not only(d, "W100", "f"), "W100 for f: mutants were evaluated\n" + show(r))
check(not [x for x in only(d, "W101", "f") if x.get("reason") == "accepts_any"],
      "W101 accepts_any for f: the faulting oracle was used as reference\n" + show(r))
check(not [x for x in d if x.get("fn") in ("g", "g2")], "diagnostic for an oracle\n" + show(r))

check(not only(d, "W102", "f2"), "twin: W102 for f2 although its oracle is eligible\n" + show(r))
w = only(d, "W100", "f2")
check(len(w) == 1, "twin: expected one W100 for f2 (measured on g2)\n" + show(r))
check_survivor_shape(w[0])
g2_line, _ = line_of(src, "return x.min(x)")
check(w[0]["survivors"] and all(s["at"][0] == g2_line for s in w[0]["survivors"]),
      "twin: survivors must lie in g2's body (line %d): %r" % (g2_line, w[0]))
print("ok")
