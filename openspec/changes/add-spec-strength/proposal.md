## Why

A locked spec protects against an agent weakening the spec, but not against a spec that was weak from the
start: a vacuous `ensures` is locked as easily as a good one. Research on LLM-written contracts finds
that only 13-30% are complete, and verified-code pipelines report near-perfect acceptance while very few
outputs are tied to a meaningful spec. Aval needs to measure the strength of a spec before a human locks it.

## What Changes

- New command `aval spec strength <file>`: mutates the body of every function that has a spec, runs the
  self-test against each mutant, and reports the share of mutants the spec rejects.
- New warning `W100 weak spec` when the score is below 0.8, listing up to five surviving mutants.
- New warning `W101 ensures does not constrain result`: an `ensures` clause that never mentions `result`,
  or that accepts every perturbed result on every generated input.
- `aval spec lock` runs the strength check and refuses to lock a function with `W100` or `W101` unless the
  human passes `--allow-weak`, which records the entry as `weak` in `aval.lock`.

## Impact

- Affected specs: new capability `spec-strength`; `spec-lock`; `cli`.
- Affected code: `aval-eval` (mutation engine, probe), `aval-check` (lock format), `aval-cli`.
- `aval.lock` gains an optional trailing `weak` token; existing lock files stay valid.
- Existing workflows that lock a weak spec must now strengthen it or pass `--allow-weak`. The LCK-013
  fixture was strengthened for this reason.
