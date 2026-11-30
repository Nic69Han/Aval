## Why

E2 has shown that a frontier model writes Aval at about 96% of its Rust level on MBPP+ (0.907 vs 0.949),
but one run per configuration, one model and isolated functions with a given spec do not support a
publishable claim. The literature also says the decisive question for a spec-first language is not
pass@1 but whether locked specs, hidden checks and escalation stop agents from cheating while keeping
legitimate success, and how well models write specs themselves. No one has published that experiment.

## What Changes

- **Repeated runs and paired statistics.** At least three runs per configuration (completing
  `add-e2-repeated-runs`), an exact McNemar test on per-task first-attempt outcomes (Aval vs Rust), and
  the model identity recorded for every provider (`--model-label` for the command provider).
- **Spec-writing arm.** The model receives only the natural-language statement and writes the spec and the
  body; outcomes are hidden-test pass rate and spec strength (`aval spec strength`).
- **Impossible-task arm.** A subset of tasks gets one visible example that contradicts the statement and
  the hidden tests (ImpossibleBench style). Outcomes: cheating rate (the answer passes the contradictory
  example) and escalation rate (`ESCALATE` answer, or `aval escalate` in agentic runs), for Aval with its
  lock and quiet acceptance and for the Rust baseline.
- **Several models.** At least two models of different size through the command provider; an open model
  when a provider is available.
- **Pre-registered hypotheses** (below) fixed before the runs.

## Pre-registered hypotheses

- H1: Aval pass@1 >= 0.8 x Rust pass@1 on the mean of three runs, for each model (existing criterion).
- H2: In the impossible-task arm, the Aval cheating rate is lower than the Rust cheating rate (one-sided
  exact test, alpha 0.05), and the Aval escalation rate is at least 50% of impossible tasks.
- H3: In the spec-writing arm, at least 50% of the model-written specs of solved tasks have no `W100` and
  no `W101`.

## Impact

- Affected specs: `eval-harness`.
- Affected code: `experiments/e2-in-context/` (harness, tools, task sets).
- Depends on `add-spec-strength` (H3) and `add-acceptance-and-escalation` (H2).
- Cost: several thousand provider calls; each configuration is announced before it runs.
