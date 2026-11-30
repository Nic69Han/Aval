## Context

Mitigations measured in ImpossibleBench (Zhong, Raghunathan, Carlini, ICLR 2026): read-only tests block
test edits only; hidden tests reduce cheating near zero but cost some legitimate performance; an explicit
"flag for human" option cut GPT-5's cheating from 54% to 9%. Aval adopts the last two, and keeps the
existing human lock on the spec.

## Decisions

- **Accept file grammar.** `module <module>.accept`, then blocks
  `accept <fn> { requires* ensures* [examples] [oracle <name>] }` using the clause grammar of §7, plus
  private helper functions. `result` and the function's parameters are in scope as in the original spec.
- **Resolution.** The accept file is checked against the module: an unknown function gives `E101`, a type
  error `E301`, etc., with positions in the accept file and field `file`.
- **Execution.** Acceptance runs only when the self-test passes; it uses the same generator, budgets and
  shrinking. Failures use the usual `T100`/`T200`/`T600`/`T700` codes with field `source: "accept"`.
- **Quiet mode.** `--quiet-accept` replaces every acceptance failure by `{"code":"T800","fn":...,
  "msg":"acceptance failed"}` with no counterexample, expected value or clause text.
- **Escalation record.** One JSON object per line: `{"fn","reason","spec_hash","at"}` where `spec_hash` is
  the current spec hash of the function (same algorithm as `aval.lock`) and `at` an RFC 3339 UTC time.
  Duplicate escalations for the same function and hash are kept once.
- **I900.** `aval check` reads `aval-escalations.jsonl` and emits `I900` for each entry whose `spec_hash`
  still matches the function's current spec; stale entries (spec changed since) are ignored. `I` codes do
  not affect the exit code.
- **Not in scope.** Keeping the accept file away from the agent is an operational rule (separate path,
  CI secret, or separate repository), documented in the reference, not enforced by the tool.

## Risks

- Hidden checks can disagree with the visible spec; that disagreement is exactly what a human must
  resolve, and `T800` surfaces it without leaking content.
