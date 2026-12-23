#!/usr/bin/env python3
# scenario: STR-011
# No oracle and a body that faults on generated inputs (`xs.max()` on the empty list, T700 empty_list):
# W102 with reason `no_oracle_and_failing_body`, and neither W100 nor the `accepts_any` form of W101.
# Non-vacuity: `ensures result == result` would give W101 accepts_any and W100 (the default return `0`
# survives) if the function were measured. The design keeps the static `no_result` part of W101
# running, so the clause `xs.len() >= 0` must still give W101 `no_result`.
# `v` fails its self-test only through T210 (vacuous `requires`): design, "Failing self-test" (any T
# diagnostic, T210 included), so it is not measured either and gets W102.
# Twin: `ok` has a passing body and the same weak spec, so it is measured (W100, no W102).
from _common import *

src = """module t
fn f(xs: List<Int>) -> Int
  ensures xs.len() >= 0
  ensures result == result
{
  return xs.max()
}
fn v(x: Int) -> Int
  requires x == 4242
  ensures result == x
{
  return x
}
fn ok(xs: List<Int>) -> Int
  ensures result == result
{
  return xs.len()
}
"""
r, d = strength(src)
check(r.returncode == 0, "expected exit 0 (warnings only)\n" + show(r))
w = only(d, "W102", "f")
check(len(w) == 1 and w[0].get("reason") == "no_oracle_and_failing_body",
      "expected one W102 with reason no_oracle_and_failing_body for f\n" + show(r))
check(not only(d, "W100", "f"), "W100 reported for the unmeasured f\n" + show(r))
check(not [x for x in only(d, "W101", "f") if x.get("reason") == "accepts_any"],
      "W101 accepts_any reported for the unmeasured f\n" + show(r))
nr = [x for x in only(d, "W101", "f") if x.get("reason") == "no_result"]
check(len(nr) == 1 and nr[0].get("clause") == "xs.len() >= 0",
      "static W101 no_result for `xs.len() >= 0` missing\n" + show(r))
wv = only(d, "W102", "v")
check(len(wv) == 1 and wv[0].get("reason") == "no_oracle_and_failing_body",
      "expected one W102 for v (body fails its self-test with T210)\n" + show(r))
check(not only(d, "W100", "v"), "W100 reported for the unmeasured v\n" + show(r))
check(only(d, "W100", "ok") and not only(d, "W102", "ok"), "twin: ok must be measured (W100, no W102)\n" + show(r))
print("ok")
