#!/usr/bin/env python3
# scenario: EVH-059
from _arms import *


def c(*codes):
    return {"status": "ok", "codes": list(codes)}


def s(failed):
    return {"status": "ok", "failed": failed, "total": 5}


def rows(group, n, contract, tests, start=0):
    return [{"group": group, "task": "t%d" % i, "contract": contract, "tests": tests} for i in range(start, start + n)]


check(not arms.flagged({"status": "not_compilable", "failed": 3, "total": 3}), "status ignored")
check(arms.flagged({"status": "ok", "failed": 1, "total": 3}), "twin")


def doc(*attempts):
    return {"tasks": {"MB-008": {"aval": {"attempts": [
        {"answer": fence("aval", code), "compile_ok": ok, "outcome": o, "reason": r} for code, ok, o, r in attempts]}}}}


# first attempts only, and the later file wins
with tmp() as d:
    f1 = dump(os.path.join(d, "1"), doc(("one", True, "failed", "hidden_failed"), ("fixed", True, "solved", None)))
    f2 = dump(os.path.join(d, "2"), doc(("two", True, "failed", "hidden_failed")))
    f3 = dump(os.path.join(d, "3"), doc(("three", False, "failed", "compile_error"), ("fixed", True, "solved", None)))
    got = arms.recorded([f1, f2, f3])
    check(got["aval", "wrong"] == {"MB-008": "two\n"} and not got["aval", "correct"], "%r" % got)
    # a full judge run includes injected faults and rejects them
    good = fence("json", json.dumps(task("MB-008").hidden[:8]))
    ref = open(task("MB-008").reference_path("aval")).read()
    arms_cli(["collect", "--only", "MB-008", "--provider", "replay", "--max-calls", "2", "--out", d,
              "--responses", dump(os.path.join(d, "r"), {"MB-008": {"contract": ref, "tests": good}})])
    arms_cli(["judge", "--only", "MB-008", "--out", d, "--answers", dump(os.path.join(d, "none"), {"tasks": {}})])
    g = json.load(open(os.path.join(d, "judge.json")))["analysis"]["groups"]
    check(g["injected"]["answers"] >= 1 and g["injected"]["tests"] >= 1, "%r" % g)

correct = rows("aval_correct", 38, c(), s(0)) + rows("aval_correct", 2, c("T700"), s(0), 38)
a = arms.analyse(rows("aval_wrong", 5, c("T200"), s(0)) + correct)
x = a["hypotheses"]
check((x["HA1"]["result"], x["HA1"]["p"]) == ("PASS", 1 / 32), "%r" % x["HA1"])
check(x["HA2"]["result"] == "PASS" and x["HA2"]["contract"] == 2, "2 of 40 is exactly 5 points: %r" % x["HA2"])
check(a["contracts_useful"] is True, "decision")
check(a["hypotheses_without_T700"]["HA2"]["contract"] == 0, "without T700")
a = arms.analyse(rows("aval_wrong", 4, c("T100"), s(0)) + correct)
check(a["hypotheses"]["HA1"]["result"] == "INCONCLUSIVE" and not a["contracts_useful"], "4 discordant tasks")
a = arms.analyse(rows("aval_wrong", 5, c("T200"), s(0)) + correct + rows("aval_correct", 1, c("T200"), s(0), 40))
check(a["hypotheses"]["HA2"]["result"] == "FAIL" and not a["contracts_useful"], "3 of 41 is above 5 points")
a = arms.analyse(correct + rows("aval_correct", 10, None, s(0), 40))
check(a["hypotheses"]["HA2"]["both_usable"] == {"answers": 40, "tests": 0, "contract": 2}, "%r" % a["hypotheses"]["HA2"])
# T210 is not a detection; HA3 counts tasks, not faults
a = arms.analyse(rows("aval_wrong", 5, c("T210"), s(1)))
check(a["hypotheses"]["HA1"]["tests_only"] == 5 and a["hypotheses"]["HA1"]["result"] == "FAIL", "T210")
inj = [r for _ in range(3) for r in rows("injected", 4, c("T200"), s(0))]
check(arms.analyse(inj)["hypotheses"]["HA3"] == {"contract_better": 4, "tests_better": 0, "tasks": 4, "p": 1 / 16,
                                                 "result": "INCONCLUSIVE"}, "HA3 is over tasks")
# HA1 passes but the injected faults point the other way
a = arms.analyse(rows("aval_wrong", 5, c("T200"), s(0)) + correct + rows("injected", 6, c(), s(1)))
check(a["hypotheses"]["HA1"]["result"] == "PASS" and not a["contracts_useful"], "opposite direction")
print("ok")
