#!/usr/bin/env python3
# scenario: LCK-020
import json, os, shlex, subprocess, sys, tempfile

def aval_cmd():
    b = os.environ.get("AVAL_BIN")
    return shlex.split(b) if b else ["cargo", "run", "-q", "-p", "aval-cli", "--"]

def check(cond, msg):
    if not cond:
        print("FAIL: " + msg)
        sys.exit(1)

def lock(src, *extra):
    """Returns (exit code, codes printed per function, text of aval.lock or None)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "main.aval")
        open(p, "w").write(src)
        r = subprocess.run(aval_cmd() + ["spec", "lock", p] + list(extra), capture_output=True, text=True)
        lp = os.path.join(d, "aval.lock")
        text = open(lp).read() if os.path.exists(lp) else None
    ds = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
    return r.returncode, sorted((o["fn"], o["code"]) for o in ds), text

src = """module t
pub fn a(x: Int) -> Int
  ensures result == x
  ensures x >= 0 or x < 0
  cost O(1)
{
  return x
}
"""
code, codes, text = lock(src)
check(codes == [("a", "W101")], "expected W101 only: %r" % codes)
check(code == 1, "exit %d" % code)
check(text is None, "aval.lock written: %r" % text)
print("ok")
