#!/usr/bin/env python3
# scenario: LCK-018
import json, os, re, shlex, subprocess, sys, tempfile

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

# A pub fn without oracle whose body fails its self-test: `x + 1` overflows (T700) at i64::MAX. This is
# the shape of the existing spec-lock fixtures. The line is written without the `weak` token: the
# function has W102, not W100/W101.
src = """module t
pub fn a(x: Int) -> Int
  ensures result > x
  cost O(1)
{
  return x + 1
}
"""
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "main.aval")
    open(p, "w").write(src)
    t = run(["test", p])
    if t.returncode != 1:
        fail("precondition: the body should fail its self-test, aval test exited %d" % t.returncode)
    r = run(["spec", "lock", p])
    if r.returncode != 0:
        fail("expected exit 0, got %d: %s" % (r.returncode, r.stdout + r.stderr))
    ds = []
    for l in r.stdout.splitlines():
        if not l.strip():
            continue
        try:
            ds.append(json.loads(l))
        except ValueError:
            fail("stdout line is not a JSON diagnostic: %r" % l)
    if not [o for o in ds if o.get("code") == "W102" and o.get("fn") == "a"]:
        fail("W102 for a not printed: %r" % r.stdout)
    lp = os.path.join(d, "aval.lock")
    if not os.path.exists(lp):
        fail("aval.lock not written")
    lines = [l for l in open(lp).read().splitlines() if l.strip()]
    if len(lines) != 1 or not re.match(r"^main\.aval:t\.a sha256:[0-9a-f]{64}$", lines[0]):
        fail("expected one plain lock line for t.a: %r" % lines)
print("ok")
