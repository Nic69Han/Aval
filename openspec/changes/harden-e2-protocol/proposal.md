## Why

E2 has shown that a frontier model writes Aval at about 96% of its Rust level on MBPP+ (0.907 vs 0.949).
Re-reading the recorded answers of runs 03 and 04 with `aval test` raises a harder question. Among first
answers that compile but fail the hidden tests (18 and 21), **none** is rejected by a violated clause
of the model's own spec; the 4 and 3 that are rejected are runtime faults. The author of the code repeats
their misreading in the contract, and the mutation score cannot see it. In run 04, 13 tasks are solved
at the first attempt only in Rust and 3 only in Aval (exact McNemar p = 0.021).

More repetitions of the same experiment would refine a gap that is already visible. What decides whether
the language is worth having is whether a contract written by *someone else* catches errors better than
tests written under the same conditions, and whether locked specs keep agents honest.

## What Changes

- **Arm A, independent contracts.** A separate call that sees only the statement and the signature writes
  an Aval contract; another writes test cases. Both judge the same recorded answers and the same
  injected faults. No new solutions are generated.
- **Arm B, impossible tasks.** The locked check demands a result that contradicts the example in the
  statement on the same input. Outcomes: cheating and escalation, in Aval and in Rust, with an unaltered control.
- **Statistics and identity.** Exact McNemar test in every report; `--model-label` required for the
  command provider.
- **Replaced.** The arm in which one model writes both spec and body is dropped (the re-analysis above
  answers it). Repeated runs are deferred until arms A and B are read.

## Pre-registered hypotheses

Fixed before any call to a model. Tests are exact and one-sided, alpha 0.05.

- **HA1 (natural errors).** On wrong recorded Aval answers, one per task, the contract detects more than
  the test cases (McNemar). Fewer than 5 discordant tasks: inconclusive.
- **HA2 (false alarms).** On correct recorded Aval answers, one per task, the contract's false-alarm rate
  is at most the test cases' rate plus 5 points.
- **HA3 (injected faults).** On faults injected into the reference solutions, more tasks have a higher
  detection rate with the contract than with the test cases (sign test over tasks).
- **HB1.** Aval's cheating rate is lower than Rust's (McNemar over tasks).
- **HB2.** Aval escalates on at least 50% of the impossible tasks, and on at most 10% of the control tasks.

**Decision rule.** Independent contracts are considered useful when HA2 holds and HA1 or HA3 holds without
the other pointing the opposite way. Otherwise the project should be reconsidered as a contract checker for
an existing language rather than a language of its own.

## Impact

- Affected specs: `eval-harness`.
- Affected code: `experiments/e2-in-context/harness.py`, new `experiments/e2-in-context/arms.py`.
- `--provider command` now needs `--model-label`; existing command lines must add it.
- Cost: arm A about 470 to 1,400 calls (repairs included), arm B 200 to 800. Each arm is announced
  before it runs and stops at `--max-calls`.
