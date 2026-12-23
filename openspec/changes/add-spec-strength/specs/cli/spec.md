## ADDED Requirements

### Requirement: Spec strength command
The `aval` binary SHALL provide `spec strength <file> [--cases N] [--seed S]`, exiting with code 0 when only warnings are reported and 1 when the file does not pass `aval check`.

#### Scenario: CLI-008 Strength on an ill-typed file
- **WHEN** `aval spec strength` runs on a file with a type error
- **THEN** the type error is reported, no mutant is evaluated and the exit code is 1
