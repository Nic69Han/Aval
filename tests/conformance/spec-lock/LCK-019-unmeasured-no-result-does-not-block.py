#!/usr/bin/env python3
# scenario: LCK-019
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

# `x + 1` overflows at i64::MAX, so the body fails its self-test (W102).
src = """module t
pub fn a(x: Int) -> Int
  ensures x >= 0 or x < 0
  ensures result > x
  cost O(1)
{
  return x + 1
}
"""
for extra in ([], ["--allow-weak"]):
    code, codes, text = lock(src, *extra)
    check(codes == [("a", "W101"), ("a", "W102")], "diagnostics %r with %r" % (codes, extra))
    check(code == 0, "exit %d with %r" % (code, extra))
    check(text is not None and "main.aval:t.a sha256:" in text, "lock not written with %r" % extra)
    check("weak" not in text, "unmeasured line marked weak: %r" % text)
print("ok")
