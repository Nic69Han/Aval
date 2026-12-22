#!/usr/bin/env python3
# scenario: LCK-021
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

strong = """module t
pub fn a(x: Int) -> Int
  ensures result == x
  cost O(1)
{
  return x
}
"""
weak = """%sfn b(x: Int) -> Int
  ensures result == result
%s{
  return x
}
"""
code, codes, text = lock(strong + weak % ("", ""))
check(code == 0, "exit %d, %r" % (code, codes))
check(text is not None and "t.a sha256:" in text, "lock not written: %r" % text)
code, codes, text = lock(strong + weak % ("pub ", "  cost O(1)\n"))
check(code == 1 and text is None, "twin: a weak pub fn must block, exit %d" % code)
print("ok")
