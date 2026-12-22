#!/usr/bin/env python3
# scenario: STR-017
# Every clause accepts most results and rejects one kind of perturbation. Clauses are written so that a
# random value of the type practically never triggers the rejection.
from _common import *

BOUND = "requires x >= 100 and x < 1000"
ints = {
    "plus": "result != x + 1",
    "minus": "result != x - 1",
    "zero": "result != 0 or x == 0",
}
lists = {
    "empty": "result.len() > 0 or xs.len() == 0",
    "rev": "result == xs or result != xs.reverse()",
    "tail": "result != xs.skip(1) or xs.len() == 0",
}
strs = {"blank": 'result != "" or s == ""', "added": 'result != s + "x"'}
src = "module t\n"
for n, c in ints.items():
    src += "fn %s(x: Int) -> Int\n  %s\n  ensures %s\n{\n  return x\n}\n" % (n, BOUND, c)
for n, c in lists.items():
    src += "fn %s(xs: List<Int>) -> List<Int>\n  ensures %s\n{\n  return xs\n}\n" % (n, c)
for n, c in strs.items():
    src += "fn %s(s: String) -> String\n  ensures %s\n{\n  return s\n}\n" % (n, c)
src += "fn neg(b: Bool) -> Bool\n  ensures result == b\n{\n  return b\n}\n"
src += "fn any(x: Int) -> Int\n  ensures result == result\n{\n  return x\n}\n"
r, d = strength(src)
check(r.returncode == 0, "expected exit 0\n" + show(r))
for n in list(ints) + list(lists) + list(strs) + ["neg"]:
    check(not only(d, "W102", n), "%s should be measured\n%s" % (n, show(r)))
    check(not only(d, "W101", n), "W101 reported for %s\n%s" % (n, show(r)))
check(only(d, "W101", "any"), "twin: W101 expected for any\n" + show(r))
print("ok")
