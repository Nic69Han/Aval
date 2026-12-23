#!/usr/bin/env python3
# scenario: EVH-057
from _arms import *

t, aval = task("MB-008"), [aval_bin()]
for src, why in ((CONTRACT % "nums2", "aval check"), (CONTRACT.replace("pub fn square_nums(nums:", "pub fn square(nums:") % "nums", "signature")):
    value, problem = arms.parse_contract(t, fence("aval", src), aval, 60)
    check(value is None and why in problem, "%s: %r" % (why, problem))
check(arms.parse_contract(t, fence("aval", CONTRACT % "nums"), aval, 60)[1] is None, "twin: usable contract")
for big in (2 ** 63, 99999999999999999999, -(2 ** 70)):
    for case in ({"args": [[big]], "expected": [1]}, {"args": [[1]], "expected": [big]}):
        check(arms.parse_cases(t, fence("json", json.dumps([case])))[0] is None, "accepted: %r" % case)
s = task("MB-593")
check(arms.parse_cases(s, fence("json", '[{"args": ["\\ud800"], "expected": "a"}]'))[0] is None, "lone surrogate accepted")
check(arms.parse_cases(t, fence("json", json.dumps([{"args": [[2 ** 62]], "expected": [1]}])))[0], "twin: 2^62 is an Int")
for bad in ("no block", fence("json", "[1"), fence("json", "[]"), fence("json", json.dumps([{"args": [["a"]], "expected": []}])),
            fence("json", json.dumps([{"args": [[1]], "expected": [1]}] * 31))):
    check(arms.parse_cases(t, bad)[0] is None, "accepted: " + bad[:80])
with tmp() as d:
    resp = {"MB-008": {"contract": "nothing", "tests": fence("json", json.dumps(t.hidden[:3]))}}
    arms_cli(["collect", "--only", "MB-008", "--provider", "replay", "--max-calls", "9", "--out", d,
              "--responses", dump(os.path.join(d, "r.json"), resp)])
    got = json.load(open(os.path.join(d, "authors.json")))["items"]
    check(not got["MB-008/contract"]["usable"] and len(got["MB-008/contract"]["attempts"]) == 3, "%r" % got)
    ans = {"tasks": {"MB-008": {"aval": {"attempts": [
        {"answer": fence("aval", ANSWER % ("x + x", "true or result == []")), "compile_ok": True,
         "outcome": "failed", "reason": "hidden_failed"}]}}}}
    arms_cli(["judge", "--only", "MB-008", "--out", d, "--answers", dump(os.path.join(d, "a.json"), ans)])
    g = json.load(open(os.path.join(d, "judge.json")))["analysis"]["groups"]["aval_wrong"]
    check((g["contract"], g["contract_unusable"], g["tests"]) == (0, 1, 1), "%r" % g)
print("ok")
