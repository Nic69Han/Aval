"""Shared helpers for the spec-strength conformance tests (no scenario header: not a test)."""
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


def check(cond, msg):
    if not cond:
        fail(msg)


def diagnostics(stdout):
    """JSON diagnostic objects printed on stdout (one per line). `spec strength` prints diagnostics
    only (design, "Decisions after the test author's questions"), so any other non-empty line fails."""
    out = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            fail("stdout line is not a JSON diagnostic: %r\nstdout:\n%s" % (line, stdout))
        if not (isinstance(obj, dict) and isinstance(obj.get("code"), str)):
            fail("stdout line is not a diagnostic object: %r" % line)
        out.append(obj)
    return out


def strength(src, extra=()):
    """Write `src` as main.aval in a fresh directory and run `aval spec strength` on it.
    Returns (completed process, list of diagnostics). Fails on usage errors (exit 2)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "main.aval")
        with open(p, "w") as f:
            f.write(src)
        r = run(["spec", "strength", p] + list(extra))
    if r.returncode == 2:
        fail("usage or internal error\n" + show(r))
    return r, diagnostics(r.stdout)


def survivor_at(w, line, col, mutant):
    """True when W100 `w` lists a survivor at [line, col] with that mutant text."""
    return any(s.get("at") == [line, col] and s.get("mutant") == mutant for s in w.get("survivors", []))


def check_survivor_shape(w):
    s = w.get("survivors")
    check(isinstance(s, list) and len(s) <= 5, "survivors must be a list of at most 5: %r" % w)
    for m in s:
        check(isinstance(m, dict), "survivor is not an object: %r" % m)
        check(isinstance(m.get("op"), str) and m["op"], "survivor without op: %r" % m)
        at = m.get("at")
        check(isinstance(at, list) and len(at) == 2 and all(isinstance(v, int) for v in at),
              "survivor at is not [line, column]: %r" % m)
        check(isinstance(m.get("mutant"), str) and m["mutant"], "survivor without mutant text: %r" % m)


def only(diags, code, fn=None):
    return [x for x in diags if x.get("code") == code and (fn is None or x.get("fn") == fn)]


def show(r):
    return "exit %d\nstdout:\n%s\nstderr:\n%s" % (r.returncode, r.stdout, r.stderr)


def line_of(src, needle):
    """1-based line number of the first line of `src` containing `needle`, and the 1-based column."""
    for i, l in enumerate(src.splitlines(), 1):
        c = l.find(needle)
        if c >= 0:
            return i, c + 1
    raise AssertionError("needle not found: " + needle)


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)
