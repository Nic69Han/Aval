## ADDED Requirements

### Requirement: Acceptance files
`aval test <file> --accept <path>` SHALL check the accept file against the module and, when the self-test passes, run its `examples`, `ensures` and `oracle` checks on the named functions with the self-test generator and budgets.

#### Scenario: ACC-001 Hidden example catches special-casing
- **WHEN** a body returns the visible example's expected value only for the visible input, and the accept file has a second example for another input
- **THEN** `aval test --accept` reports `T100` with `source` `accept` and exits with code 1

#### Scenario: ACC-002 Passing acceptance
- **WHEN** the body is correct and every acceptance check holds
- **THEN** `aval test --accept` exits with code 0

#### Scenario: ACC-003 Unknown function in accept file
- **WHEN** the accept file has `accept missing_fn { ... }`
- **THEN** `E101` is reported with field `file` naming the accept file and the exit code is 1

#### Scenario: ACC-004 Acceptance waits for the self-test
- **WHEN** the self-test of a function fails
- **THEN** no acceptance diagnostic is reported for that function

### Requirement: Quiet acceptance
With `--quiet-accept`, every acceptance failure SHALL be reported as `T800` with fields `code`, `fn` and `msg` only.

#### Scenario: ACC-005 Quiet failure leaks nothing
- **WHEN** an acceptance example fails under `--quiet-accept`
- **THEN** the output has a `T800` line for that function and contains neither the hidden input nor the expected value

### Requirement: Escalation
`aval escalate <file> <fn> --reason <text>` SHALL append one JSON object with `fn`, `reason`, `spec_hash` and `at` to `aval-escalations.jsonl` next to the file, and `aval check` SHALL report `I900` for each recorded escalation whose `spec_hash` matches the function's current spec.

#### Scenario: ACC-006 Escalation is recorded
- **WHEN** `aval escalate m.aval f --reason "ensures contradicts example"` runs
- **THEN** `aval-escalations.jsonl` gains one line whose `fn` is `f` and whose `spec_hash` equals the hash `aval spec lock` would record

#### Scenario: ACC-007 Pending escalation is visible
- **WHEN** `aval check` runs after that escalation
- **THEN** it reports `I900` for `f` and the exit code is unchanged by it

#### Scenario: ACC-008 Stale escalation is ignored
- **WHEN** the spec of `f` changes after the escalation
- **THEN** `aval check` reports no `I900` for `f`

#### Scenario: ACC-009 Unknown function cannot be escalated
- **WHEN** `aval escalate m.aval nope --reason "x"` runs and `nope` is not a function of the module
- **THEN** the exit code is 2 and nothing is written
