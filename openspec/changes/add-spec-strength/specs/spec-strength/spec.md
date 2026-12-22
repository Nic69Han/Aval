## ADDED Requirements

### Requirement: Mutation score
`aval spec strength <file>` SHALL mutate the body of every function that has an `ensures`, `examples` or `oracle` clause, run the self-test on each mutant that passes `aval check`, and report the share of mutants whose self-test reports a `T` diagnostic. The spec SHALL be evaluated on the unmutated program. A mutant that returns the same result as the reference on every tested input SHALL be counted in `equivalent` and excluded from `total`.

#### Scenario: STR-001 Strong spec has no warning
- **WHEN** a function `abs(x: Int) -> Int` with `ensures result >= 0` and `ensures result == x or result == -x` is checked with `aval spec strength`
- **THEN** no `W100` is reported for it and the exit code is 0

#### Scenario: STR-002 Weak spec is reported
- **WHEN** a function `add(a: Int, b: Int) -> Int` has `requires a >= 0 and a < 1000 and b >= 0 and b < 1000`, only `ensures result == result`, and body `a + b`
- **THEN** `W100` is reported for `add` with a `score` below 0.8 and at least one entry in `survivors`

#### Scenario: STR-003 Survivors name the operator and position
- **WHEN** `W100` is reported
- **THEN** each survivor has fields `op`, `at` (line and column in the original body) and `mutant` (source text of the mutated expression)

#### Scenario: STR-004 Spec clauses are never mutated
- **WHEN** a function's `ensures` and its oracle contain operators that the mutation operators target
- **THEN** no reported mutant changes a spec clause or a helper reachable from the spec other than the reference implementation itself, and the oracle is mutated only when it is the reference implementation

#### Scenario: STR-005 Ill-typed mutants are discarded
- **WHEN** an operator produces a mutant that `aval check` rejects
- **THEN** the mutant is not counted in `total`

#### Scenario: STR-006 Deterministic output
- **WHEN** `aval spec strength` runs twice on the same file with the same `--seed`
- **THEN** both runs produce identical output

#### Scenario: STR-007 Mutant budget
- **WHEN** a function admits more than 50 mutants
- **THEN** at most 50 are evaluated and `total` is at most 50

#### Scenario: STR-014 Equivalent mutants are not counted
- **WHEN** `abs`, `clamp` and `max3` have specs that determine the result and bodies written with `if`, so that some comparison mutants never change the result
- **THEN** no `W100` is reported for them, and a weak spec on the same kind of body reports those mutants in `equivalent` and not in `survivors`

#### Scenario: STR-015 Spec that calls its own reference
- **WHEN** a function has `ensures result == g(x)` and `oracle g`, and `g` is an eligible reference
- **THEN** no `W100` is reported for it

#### Scenario: STR-016 Duplicate mutants count once
- **WHEN** a function returns the literal `5` with only `ensures result == result`
- **THEN** `W100` reports `total` 2, because the literal and default-value operators both produce `0`

### Requirement: Result probe
`aval spec strength` SHALL report `W101` for an `ensures` clause that does not mention `result` (`reason: "no_result"`) or that holds for every perturbed result on every generated input (`reason: "accepts_any"`).

#### Scenario: STR-008 Ensures without result
- **WHEN** a function has `ensures x >= 0` where `x` is a parameter and the clause never mentions `result`
- **THEN** `W101` is reported with `reason` `no_result` and the clause text in `clause`

#### Scenario: STR-009 Ensures that accepts any result
- **WHEN** a function returning `List<Int>` has `ensures result.len() >= 0`
- **THEN** `W101` is reported with `reason` `accepts_any`

#### Scenario: STR-010 Constraining ensures passes the probe
- **WHEN** a function `double(x: Int) -> Int` has `ensures result == x * 2`
- **THEN** no `W101` is reported for it

#### Scenario: STR-017 Each perturbation can reject a clause
- **WHEN** a clause rejects only one kind of perturbed result, such as the reversed list, the list without its first element, the empty list, `r + 1`, `r - 1`, or the string with one character added
- **THEN** no `W101` is reported for that clause

### Requirement: Reference implementation for measurement
Strength SHALL be measured against the `oracle` when the function has one, otherwise against the body when its self-test passes; when neither is available, `aval spec strength` SHALL report `W102` with `reason` `no_oracle_and_failing_body` and evaluate no mutant for that function.

#### Scenario: STR-011 Failing body without oracle
- **WHEN** a function has no oracle and its body faults on generated inputs
- **THEN** `W102` is reported for it, and neither `W100` nor the `accepts_any` form of `W101` is reported for it

#### Scenario: STR-012 Oracle as reference
- **WHEN** a function has a correct oracle and a stub body that fails its self-test
- **THEN** strength is measured on the oracle and `W102` is not reported

#### Scenario: STR-013 Faulting oracle is not a reference
- **WHEN** a function's oracle overflows on generated inputs and its body also fails its self-test
- **THEN** `W102` is reported and no mutant is evaluated for that function
