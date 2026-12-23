#!/usr/bin/env python3
# scenario: STR-006
# Two runs with the same --seed give identical output. The file has a function with more than 50
# mutants (so the seeded sample is exercised) and weak specs, so the output is not empty.
from _common import *

terms = " and ".join("x > %d" % i for i in range(1, 21))
src = """module t
fn many(x: Int) -> Bool
  examples
    0 => false
{
  return %s
}
fn pick(a: Int, b: Int) -> Int
  ensures result == result
{
  return a.min(b)
}
""" % terms
r1, d1 = strength(src, ["--seed", "7"])
r2, d2 = strength(src, ["--seed", "7"])
check(r1.returncode == r2.returncode, "exit codes differ: %d / %d" % (r1.returncode, r2.returncode))
check(r1.stdout == r2.stdout, "two runs differ:\n%s\n---\n%s" % (r1.stdout, r2.stdout))
check(only(d1, "W100", "many") and only(d1, "W100", "pick"), "expected W100 for many and pick\n" + show(r1))
print("ok")
