## Context

Prior art: mutation testing (PIT, mutmut, cargo-mutants) and spec-completeness metrics based on killed
mutants (Lahiri et al., nl2postcond; FormalBench). Vacuity probes come from the verified-code literature
("Verified but Vacuous", 2026). Aval reuses the self-test engine: a mutant is killed when the self-test
of the mutated function fails.

## Decisions

- **Mutated program, fixed spec.** Only the body (and private helpers it calls) is mutated; spec clauses,
  the oracle and helpers reachable from the spec are never mutated.
- **Operators (deterministic order).** Arithmetic swap (`+`/`-`, `*`/`/`, `%`/`*`); comparison swap
  (`<`/`<=`, `>`/`>=`, `==`/`!=`); boolean swap (`and`/`or`) and removal of `not`; integer literal
  `c` to `c+1` and to `0`; range `a..b`/`a..=b`; `if` branch swap; method swap `min`/`max`,
  `take`/`skip`, `starts_with`/`ends_with`; replacement of the returned expression by the default value
  of the return type (`0`, `0.0`, `false`, `""`, `[]`; skipped for other types). Mutants that fail
  `aval check` are discarded and not counted.
- **Budget.** At most 50 mutants per function (deterministic sample by seed when more exist), 200 cases
  per mutant by default (`--cases`), the same step and memory budgets as `aval test`.
- **Killed.** A mutant is killed when its self-test reports any `T` diagnostic. A mutant that exceeds the
  step budget counts as killed (it differs observably). Mutants with no observable difference are left
  out of the score (see "Decisions after review").
- **Score and threshold.** `score = killed / total`; `W100` when `score < 0.8`; a function with no
  evaluable mutant gets no warning. Fields: `score`, `killed`, `total`, `survivors` (up to 5: `op`, `at`, `mutant`
  as source text).
- **Result probe (`W101`).** Static part: an `ensures` without `result` (after inlining nothing) gets
  `W101` with `reason: "no_result"`. Dynamic part: for up to 100 valid inputs, the real result is replaced
  by up to 8 perturbations (a generated value of the return type; for numbers `r+1`, `r-1`, `0`; for lists
  `[]`, reversed, first element dropped; for `Bool` its negation; for `String` `""` and `r + "x"`). If the
  clause holds for every perturbation of every input, `W101` with `reason: "accepts_any"`.
- **Lock gate.** `aval spec lock` computes `W100`/`W101` for `pub` functions; if any, it writes nothing,
  prints the diagnostics and exits 1, unless `--allow-weak`, in which case the affected lines end with
  ` weak`. `aval check` treats `weak` entries like others for `E900`.
- **Determinism.** Same file and seed give the same mutants, sample and verdicts.

## Risks

- Run time grows with mutants x cases; the budget caps it and `--cases` lowers it.
- Leaving out mutants that agree with the reference on every tested input hides differences that the
  generator never reaches; `equivalent` reports how many were left out. The threshold will be revisited with data from the E2 protocol.

## Decisions after the test author's questions

- **Reference implementation.** A spec is usually locked before the body exists, so mutation needs a
  reference: the `oracle` when there is one, otherwise the body if its self-test passes. When neither is
  available (no oracle and the body fails its self-test or is missing), strength is not measured and
  `W102 strength not measured` is reported with `reason` (`no_oracle_and_failing_body`). The lock gate
  applies only to measured functions, so a stub body never blocks locking. The `no_result` part of `W101`
  is static and always runs; the `accepts_any` probe uses the same reference as the mutation score.
- **Mutating the oracle.** When the reference is the oracle, the oracle's body is mutated and compared
  against the spec clauses only (not against itself).
- **Output.** `aval spec strength` prints diagnostics only (no score lines for functions without
  warnings). Exit code 0 when only `W` codes are printed.
- **Survivor fields.** `at` is the position of the mutated token (operator, literal, method name, `if`
  keyword, or the start of the returned expression for the default-value operator); `mutant` is the source
  text of the smallest enclosing mutated expression.
- **No-op mutants are never generated**: `c` to `0` is skipped when `c` is `0`, and the default-value
  operator is skipped when the returned expression is already that literal.
- **Shared helpers.** A private helper reachable from the spec is never mutated, even if the body also
  calls it.
- **`W101` fields.** `clause` is the normalised source text of the clause (as `violated` in `T200`) and is
  present for both reasons.
- **`--allow-weak`.** `W100`/`W101` are still printed; the exit code is 0 when the lock is written.
- **Duplicates.** Mutants are deduplicated by the source text of the mutated function; a duplicate is
  generated once and counted once.
- **Naming.** `W100`/`W101`/`W102` name the function whose spec is measured (`fn`), also when the oracle
  is the reference.
- **Failing self-test.** Any `T` diagnostic (including `T210`) means the body fails its self-test.
- **Unmeasured lock lines** carry no `weak` token.
- **Eligible reference.** A reference must itself pass the check it is measured with: the oracle must
  satisfy the spec clauses on the generated inputs without any `T` diagnostic (faults included), and the
  body must pass its self-test. An oracle that faults or violates the spec is skipped and the body is
  tried; if neither is eligible, `W102`. This removes a fault of the reference from the kill count.

## Decisions after review

- **The spec runs on the original program.** Only the call to the reference runs in the mutated program;
  `requires`, `ensures`, example values and the oracle comparison are evaluated in the unmutated one. A
  spec that calls its own reference (`ensures result == g(x)` with `oracle g`, or a recursive `ensures`)
  is therefore measured correctly: `g` is mutated because it is the reference, and the spec still uses
  the original `g`. Other helpers reachable from the spec are still never mutated.
- **Equivalent on the tested inputs.** A mutant that returns the reference's result on every example and
  every generated input says nothing about the spec. It is counted in `equivalent`, not in `total`, and is
  never a survivor. `total = killed + survivors`; the 50-mutant budget applies before this step. When
  `total` is 0 there is no `W100`. This replaces "the score is reported raw".
- **Comparison is by returned value.** Mutants that change only effects are equivalent.
- **Unmeasured functions never block the lock**, even when they also have a static `W101 no_result`: the
  warning is printed, the line carries no `weak` token.
- **Lazy checking.** Candidates are type-checked in a seeded order until 50 are kept, so a large function
  does not pay for mutants that are never evaluated.
- **Oracle as reference.** Mutants of the oracle are judged by `ensures` and `examples` alone, so a spec
  that relies only on its oracle is reported weak. This is intended: an oracle that nothing else
  constrains is itself unchecked.
- **Known limits.** A mutant that exhausts the 60M-step total budget before any difference is seen counts
  as equivalent. A function that is slow on large inputs can take minutes to measure (12 mutants of a
  fold over 2 million elements: 34 s), and `aval spec lock` pays this per `pub` function.
