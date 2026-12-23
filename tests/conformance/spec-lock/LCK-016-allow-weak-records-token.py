#!/usr/bin/env python3
# scenario: LCK-016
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

# `add` is the weak function of LCK-015; `ident` has a strong spec (negative twin: its line has no
# `weak` token).
src = """module t
pub fn add(a: Int, b: Int) -> Int
  requires a >= 0 and a < 1000 and b >= 0 and b < 1000
  ensures result == result
  cost O(1)
{
  return a + b
}
pub fn ident(x: Int) -> Int
  ensures result == x
  cost O(1)
{
  return x
}
"""
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "main.aval")
    open(p, "w").write(src)
    r = run(["spec", "lock", p, "--allow-weak"])
    lp = os.path.join(d, "aval.lock")
    if not os.path.exists(lp):
        fail("aval.lock not written (exit %d): %s" % (r.returncode, r.stdout + r.stderr))
    lines = [l for l in open(lp).read().splitlines() if l.strip()]
    add = [l for l in lines if l.startswith("main.aval:t.add ")]
    ident = [l for l in lines if l.startswith("main.aval:t.ident ")]
    if len(add) != 1 or not re.match(r"^main\.aval:t\.add sha256:[0-9a-f]{64} weak$", add[0]):
        fail("line of add does not end with ' weak': %r" % lines)
    if len(ident) != 1 or not re.match(r"^main\.aval:t\.ident sha256:[0-9a-f]{64}$", ident[0]):
        fail("line of ident is not a plain lock line: %r" % lines)
    # Design decision: with --allow-weak, W100/W101 are still printed and the exit code is 0.
    if r.returncode != 0:
        fail("expected exit 0 when the lock is written, got %d: %s" % (r.returncode, r.stdout + r.stderr))
    ds = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
    if not [o for o in ds if o.get("code") == "W100" and o.get("fn") == "add"]:
        fail("W100 for add not printed with --allow-weak: %r" % r.stdout)
    if [o for o in ds if o.get("fn") == "ident" and o.get("code") in ("W100", "W101")]:
        fail("weak-spec warning printed for the strong ident: %r" % r.stdout)
print("ok")
