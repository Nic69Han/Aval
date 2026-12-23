## ADDED Requirements

### Requirement: Acceptance and escalation commands
The `aval` binary SHALL accept `test <file> --accept <path> [--quiet-accept]` and `escalate <file> <fn> --reason <text>`.

#### Scenario: CLI-009 Missing reason
- **WHEN** `aval escalate m.aval f` runs without `--reason`
- **THEN** the exit code is 2 and a usage message is printed on stderr
