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
  step budget counts as killed (it differs observably). Equivalent mutants cannot be detected; the score
  is reported raw, and the threshold accounts for them.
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
- Equivalent mutants lower scores of strong specs; the threshold (0.8) and the survivor list let a human
  judge. The threshold will be revisited with data from the E2 protocol.
