#!/usr/bin/env python3
# scenario: STR-004
# Part A (no oracle, so the body is the reference). The `ensures` clauses accept any result but are full
# of operators the mutation operators target, as is the helper `same`; the helper `one` is reachable from
# the spec AND called by the body (design: such a helper is never mutated, even if the body calls it).
# The body `x.max(5) + one(x)` has exactly five mutants, all observable and all accepted: `x.min(5)`,
# `6`, `0` (literal), `x.max(5) - one(x)` and the default return `0`.
# Mutating a spec clause, `same` or `one` would change `total` or add survivors outside the body.
#
# Part A also covers "the oracle is mutated only when it is the reference": there is no oracle.
#
# Part B (with an oracle, which is then the reference). The oracle `g` is mutated and compared with the
# spec clauses only; the spec accepts any result, so its mutants survive. Every survivor must lie in the
# oracle's body: none in a spec clause, in the spec-reachable helper `same`, or in f's own body (the body
# is not the reference when an oracle exists).
from _common import *

src_a = """module t
fn f(x: Int) -> Int
  requires x > -1000 and x < 1000
  ensures same(result, result)
  ensures not (result != result) or x / 2 > x / 2
{
  return x.max(5) + one(x)
}
fn same(a: Int, b: Int) -> Bool
{
  return a <= b and a >= b and a % 3 == b % 3 and one(1) == 1
}
fn one(x: Int) -> Int
{
  return x - x + 1
}
"""
line, col = line_of(src_a, "x.max(5) + one(x)")
r, d = strength(src_a)
check(r.returncode == 0, "A: expected exit 0\n" + show(r))
w = only(d, "W100", "f")
check(len(w) == 1, "A: expected exactly one W100 for f\n" + show(r))
w = w[0]
check_survivor_shape(w)
check((w.get("total"), w.get("killed"), w.get("equivalent")) == (5, 0, 0),
      "A: expected total 5, killed 0, equivalent 0 (only body mutants, helpers untouched): %r" % w)
check(all(s["at"][0] == line for s in w["survivors"]), "A: survivor outside the body: %r" % w)
check(survivor_at(w, line, col + 2, "x.min(5)"), "A: no survivor `x.min(5)` at the `max` token: %r" % w)
check(survivor_at(w, line, col + 9, "x.max(5) - one(x)"), "A: no survivor for `+` to `-`: %r" % w)
check(not [x for x in d if x.get("fn") in ("same", "one")], "A: diagnostic for a helper\n" + show(r))

src_b = """module t
fn f(x: Int) -> Int
  ensures same(result, result)
  ensures result == result or x / 2 > x % 3
  oracle g
{
  return x.max(x)
}
fn g(x: Int) -> Int
{
  return if x <= 0 { x / 1 } else { x.min(x) }
}
fn same(a: Int, b: Int) -> Bool
{
  return a <= b and a >= b and a % 3 == b % 3
}
"""
lines = src_b.splitlines()
spec_lines = {i for i, l in enumerate(lines, 1) if l.strip().startswith("ensures")}
helper_lines = set(range(line_of(src_b, "fn same")[0], len(lines) + 1))
r, d = strength(src_b)
check(r.returncode == 0, "B: expected exit 0\n" + show(r))
w = only(d, "W100", "f")
check(len(w) == 1, "B: expected one W100 for f (the spec accepts anything)\n" + show(r))
check_survivor_shape(w[0])
check(w[0]["survivors"], "B: no survivors: %r" % w[0])
oracle_line, _ = line_of(src_b, "return if x <= 0")
for s in w[0]["survivors"]:
    check(s["at"][0] not in spec_lines | helper_lines, "B: survivor in a spec clause or helper: %r" % s)
    check(s["at"][0] == oracle_line, "B: survivor outside the oracle body (line %d): %r" % (oracle_line, s))
check(not [x for x in d if x.get("fn") == "same"], "B: diagnostic for the helper\n" + show(r))
print("ok")
