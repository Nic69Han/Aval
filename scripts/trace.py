#!/usr/bin/env python3
"""Traceability check: every scenario has a conformance test, every test names a known scenario.

Scenario IDs come from `#### Scenario: <ID> ...` lines in openspec/specs/**/spec.md and
openspec/changes/*/specs/**/spec.md (openspec/changes/archive is excluded). A change whose tasks.md
has no checked task (`- [x]`) is a proposal not yet started: its scenarios are listed as pending and do
not need tests yet. Test IDs come from
`# scenario:` headers of the files under tests/conformance (including before.aval/after.aval of
directory tests). Exit code 1 on any mismatch.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENARIO_RE = re.compile(r"^####\s+Scenario:\s*([A-Z]+-\d+)\b")
HEADER_RE = re.compile(r"^#\s*scenario:\s*(.*)$")
ID_RE = re.compile(r"^[A-Z]+-\d+$")


def started(change):
    tasks = change / "tasks.md"
    return tasks.is_file() and re.search(r"^\s*- \[x\]", tasks.read_text(encoding="utf-8"), re.M | re.I) is not None


def spec_files():
    """Return (active, pending) spec files; pending files belong to changes not yet started."""
    active = list((ROOT / "openspec" / "specs").glob("**/spec.md"))
    pending = []
    changes = ROOT / "openspec" / "changes"
    if changes.is_dir():
        for change in sorted(changes.iterdir()):
            if change.name == "archive" or not change.is_dir():
                continue
            files = list((change / "specs").glob("**/spec.md"))
            (active if started(change) else pending).extend(files)
    return sorted(active), sorted(pending)


def collect(files):
    found = {}
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            m = SCENARIO_RE.match(line)
            if m:
                found.setdefault(m.group(1), str(f.relative_to(ROOT)))
    return found


def scenarios():
    active, pending = spec_files()
    return collect(active), collect(pending)


def test_ids():
    found = {}
    base = ROOT / "tests" / "conformance"
    for f in sorted(base.rglob("*")):
        if not f.is_file() or f.suffix not in (".aval", ".py"):
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            m = HEADER_RE.match(line)
            if m:
                for tid in m.group(1).split():
                    found.setdefault(tid, []).append(str(f.relative_to(ROOT)))
                break
    return found


def main():
    spec, pending = scenarios()
    tests = test_ids()
    missing = sorted(set(spec) - set(tests))
    unknown = sorted(set(tests) - set(spec) - set(pending))
    malformed = sorted(t for t in tests if not ID_RE.match(t))
    for sid in missing:
        print(f"missing test for scenario {sid} ({spec[sid]})")
    for tid in unknown:
        print(f"unknown scenario {tid} named in {', '.join(tests[tid])}")
    for tid in malformed:
        print(f"malformed scenario id {tid}")
    print(f"{len(spec)} scenarios, {len(tests)} tested ids, {len(missing)} missing, {len(unknown)} unknown, "
          f"{len(pending)} pending in proposals not yet started")
    return 1 if (missing or unknown or malformed) else 0


if __name__ == "__main__":
    sys.exit(main())
