#!/usr/bin/env python3
# scenario: LCK-017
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

def diags(stdout):
    out = []
    for l in stdout.splitlines():
        try:
            o = json.loads(l)
        except ValueError:
            continue
        if isinstance(o, dict):
            out.append(o)
    return out

before = """module t
pub fn add(a: Int, b: Int) -> Int
  requires a >= 0 and a < 1000 and b >= 0 and b < 1000
  ensures result == result
  cost O(1)
{
  return a + b
}
"""
after = before.replace("ensures result == result", "ensures result == a + b")
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "main.aval")
    open(p, "w").write(before)
    r = run(["spec", "lock", p, "--allow-weak"])
    if not os.path.exists(os.path.join(d, "aval.lock")):
        fail("aval.lock not written by --allow-weak (exit %d): %s" % (r.returncode, r.stdout + r.stderr))
    # Twin: the unchanged weak entry is accepted as locked (no E900, no W901).
    c = run(["check", p])
    if c.returncode != 0 or [o for o in diags(c.stdout) if o.get("code") in ("E900", "W901")]:
        fail("check right after locking is not clean: exit %d %r" % (c.returncode, c.stdout))
    open(p, "w").write(after)
    c = run(["check", p])
    if c.returncode != 1:
        fail("expected exit 1 after changing the spec, got %d: %r" % (c.returncode, c.stdout))
    if not [o for o in diags(c.stdout) if o.get("code") == "E900" and o.get("fn") == "add"]:
        fail("E900 for add not reported: %r" % c.stdout)
print("ok")
