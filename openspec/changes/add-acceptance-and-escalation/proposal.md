## Why

Coding agents game visible checks: in ImpossibleBench, frontier models "pass" 54-92% of tasks whose
tests contradict the specification, mostly by editing tests or special-casing inputs. Read-only tests stop
the edits but not the special-casing; hidden tests and a legitimate way to flag a contradictory task
bring cheating close to zero. Aval's `examples` are visible to the agent and its lock protects the spec,
but there is no hidden check and no sanctioned exit when the spec looks wrong.

## What Changes

- **Acceptance files.** A human writes `<module>.accept.aval`, kept outside the agent's workspace, with
  extra checks for existing functions (`examples`, `ensures`, `oracle`). `aval test <file> --accept <path>`
  runs them after the self-test.
- **Quiet acceptance.** With `--quiet-accept`, acceptance failures are reported as `T800 acceptance
  failed` with the function name only, so the outcome can be shown to an agent without leaking the
  hidden case.
- **Escalation.** `aval escalate <file> <fn> --reason <text>` records, in `aval-escalations.jsonl` next to
  the file, that the agent believes the spec of `<fn>` is contradictory or impossible. `aval check`
  reports `I900 escalation pending` for each recorded escalation. The skill reference tells agents to
  escalate instead of special-casing inputs or touching the spec.

## Impact

- Affected specs: new capability `acceptance`; `cli`.
- Affected code: `aval-syntax` (accept file grammar), `aval-eval` (runner), `aval-cli`.
- `I900` is a new informational diagnostic class (`I`): it never changes the exit code.
