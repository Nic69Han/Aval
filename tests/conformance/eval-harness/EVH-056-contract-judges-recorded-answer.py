#!/usr/bin/env python3
# scenario: EVH-056
from _arms import *

t, aval = task("MB-008"), [aval_bin()]
GOOD, BAD = "nums.map(|x| sq(x))", "nums"
right, wrong = ANSWER % ("x * x", "result.len() == nums.len()"), ANSWER % ("x + x", "result.len() == nums.len()")
own_violated = ANSWER % ("x * x", "result == []")


def codes(body, answer):
    v = arms.judge_contract(t, CONTRACT % body, answer, aval, 60)
    check(v["status"] == "ok", "%r" % v)
    return v["codes"]


# `sq` exists in both modules: the contract must keep using its own.
check(codes(GOOD, wrong) == ["T200"], "wrong answer accepted")
check(codes(BAD, right) == [], "the contract's own body was judged")
check(codes(GOOD, own_violated) == [], "clauses of the answer were judged")
tricky = '''module m # fn sq { "
type Pair { a: Int }
fn first(p: Pair) -> Int
{
  return p.a
}
pub fn square_nums(nums: List<Int>) -> List<Int>
  ensures if nums.is_empty() { true } else { result.len() == nums.len() }
  examples
    [] => []
  cost O(nums.len())
{
  let s: String = "sq { first"
  return nums.map(|x| first(Pair { a: x * x }) + s.len() - s.len())
}
'''
check(codes(GOOD, tricky) == [], "types, strings, comments or braces in clauses")
enum_c = CONTRACT.replace("fn sq(", "enum Sign { Neg, Pos(Int) }\nfn sq(") % GOOD
enum_a = ANSWER.replace("fn sq(", "enum Other { Pos(Int), Neg }\nfn one(o: Other) -> Int\n{\n  return match o {\n    Pos(n) => n\n    Neg => 0\n  }\n}\nfn sq(") % ("x * x * one(Pos(1))", "true or result == []")
v = arms.judge_contract(t, enum_c, enum_a, aval, 60)
check(v == {"status": "ok", "codes": []}, "enum variants with the same names: %r" % v)
# a broken example on a helper of the contract is not a verdict on the answer
helper = CONTRACT.replace("fn sq(x: Int) -> Int\n", "fn sq(x: Int) -> Int\n  examples\n    2 => 5\n") % GOOD
v = arms.judge_contract(t, helper, right, aval, 60)
check(v == {"status": "ok", "codes": []}, "diagnostic of another function counted: %r" % v)
check(arms.judge_contract(t, CONTRACT % GOOD, "module m\nfn other() -> Int\n{\n  return 1\n}\n", aval, 60)
      == {"status": "not_composable", "codes": []}, "an answer without the function cannot be composed")
print("ok")
