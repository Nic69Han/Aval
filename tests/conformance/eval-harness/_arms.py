"""Shared helpers for the tests of arms A and B (no scenario header: not a test)."""
import json, os, subprocess, sys
from _common import *

E2 = os.path.dirname(HARNESS)
sys.path.insert(0, E2)
import arms, harness as h  # noqa: E402

TASKS = os.path.join(E2, "tasks-mbpp")


def task(tid):
    ts, errors = h.load_tasks(TASKS, [tid])
    check(not errors and len(ts) == 1, "cannot load %s: %s" % (tid, errors))
    return ts[0]


def arms_cli(args, expect=0):
    r = subprocess.run([sys.executable, os.path.join(E2, "arms.py")] + args + ["--aval-bin", aval_bin()],
                       capture_output=True, text=True, timeout=600)
    check(r.returncode in (0, 3) if expect is None else r.returncode == expect, "arms.py exited %d, expected %s\n%s\n%s" % (r.returncode, expect, r.stdout, r.stderr))
    return r


def dump(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path


def fence(lang, text):
    return "```%s\n%s\n```" % (lang, text)


# MB-008: square_nums(nums: List<Int>) -> List<Int>
CONTRACT = """module solution
fn sq(x: Int) -> Int
{
  return x * x
}
pub fn square_nums(nums: List<Int>) -> List<Int>
  requires nums.all(|x| x > -1000 and x < 1000)
  ensures result == nums.map(|x| sq(x))
  cost O(nums.len())
{
  return %s
}
"""
ANSWER = """module solution
fn sq(x: Int) -> Int
{
  return %s
}
pub fn square_nums(nums: List<Int>) -> List<Int>
  ensures %s
  cost O(nums.len())
{
  return nums.map(|x| sq(x))
}
"""
