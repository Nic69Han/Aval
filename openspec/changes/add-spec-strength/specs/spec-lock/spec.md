## ADDED Requirements

### Requirement: Strength gate on lock
`aval spec lock` SHALL refuse to write `aval.lock` when a measured `pub` function (one without `W102`) has `W100` or `W101`, printing those diagnostics and exiting with code 1, unless `--allow-weak` is given, in which case the lines of those functions end with the token `weak`.

#### Scenario: LCK-015 Weak spec blocks locking
- **WHEN** `aval spec lock` runs on a module whose `pub fn add` has bounded `requires`, `ensures result == result` only and body `a + b`
- **THEN** the exit code is 1, `W100` is printed and `aval.lock` is not written

#### Scenario: LCK-016 Allow weak records the token
- **WHEN** the same command runs with `--allow-weak`
- **THEN** `aval.lock` is written and that function's line ends with ` weak`

#### Scenario: LCK-017 Weak entries are still locked
- **WHEN** the spec of a function locked as `weak` is changed
- **THEN** `aval check` reports `E900`

#### Scenario: LCK-018 Unmeasured spec does not block locking
- **WHEN** `aval spec lock` runs on a `pub fn` without oracle whose body fails its self-test
- **THEN** `W102` is printed, `aval.lock` is written and the exit code is 0

#### Scenario: LCK-019 Unmeasured function with an unconstrained clause
- **WHEN** `aval spec lock` runs on a `pub fn` that has both `W102` and `W101` with `reason` `no_result`, with or without `--allow-weak`
- **THEN** both diagnostics are printed, `aval.lock` is written without the `weak` token and the exit code is 0

#### Scenario: LCK-020 W101 alone blocks locking
- **WHEN** `aval spec lock` runs on a `pub fn` whose only diagnostic is `W101`
- **THEN** the exit code is 1 and `aval.lock` is not written

#### Scenario: LCK-021 Private functions do not block locking
- **WHEN** a module has a strong `pub fn` and a private function with a weak spec
- **THEN** `aval spec lock` writes `aval.lock` and the exit code is 0
