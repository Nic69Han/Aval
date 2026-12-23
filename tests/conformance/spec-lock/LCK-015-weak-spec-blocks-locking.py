#!/usr/bin/env python3
# scenario: LCK-015
import json, os, shlex, subprocess, sys, tempfile

def aval_cmd():
    b = os.environ.get("AVAL_BIN")
    if b:
        return shlex.split(b)
    return ["cargo", "run", "-q", "-p", "aval-cli", "--"]

def run(args, cwd=None):
    return subprocess.run(aval_cmd() + args, capture_output=True, text=True, cwd=cwd)

def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)

def codes(stdout):
    out = []
    for l in stdout.splitlines():
        if not l.strip():
            continue
        try:
            o = json.loads(l)
        except ValueError:
            fail("stdout line is not a JSON diagnostic: %r" % l)
        out.append(o)
    return out

# The pub fn has bounded `requires` and `ensures result == result` only. W101 accepts_any is also
# printed (the clause accepts any result); only W100 is asserted, as in the scenario.
src = """module t
pub fn add(a: Int, b: Int) -> Int
  requires a >= 0 and a < 1000 and b >= 0 and b < 1000
  ensures result == result
  cost O(1)
{
  return a + b
}
"""
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "main.aval")
    open(p, "w").write(src)
    r = run(["spec", "lock", p])
    if r.returncode != 1:
        fail("expected exit 1, got %d: %s" % (r.returncode, r.stdout + r.stderr))
    if not [o for o in codes(r.stdout) if o.get("code") == "W100" and o.get("fn") == "add"]:
        fail("W100 for add not printed on stdout: %r" % r.stdout)
    if os.path.exists(os.path.join(d, "aval.lock")):
        fail("aval.lock was written")
print("ok")
