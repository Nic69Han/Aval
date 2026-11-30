## 1. Mutation engine
- [ ] 1.1 Mutation operators on the body AST with source positions and deterministic order
- [ ] 1.2 Discard mutants rejected by the checker; sample at most 50 per function by seed
- [ ] 1.3 Run the self-test per mutant with the configured budgets; compute the score

## 2. Result probe
- [ ] 2.1 Static `no_result` detection
- [ ] 2.2 Perturbations per return type and the `accepts_any` verdict

## 3. CLI and lock
- [ ] 3.1 `aval spec strength <file> [--cases N] [--seed S]` emitting `W100` and `W101`
- [ ] 3.2 `aval spec lock` gate and `--allow-weak` with the `weak` token
- [ ] 3.3 Add `W100`/`W101` and the commands to `aval skill print`, within the token budget

## 4. Tests and docs
- [ ] 4.1 Conformance tests for STR-001 to STR-012 and LCK-015 to LCK-018, CLI-008
- [ ] 4.2 Update the language reference (§7, §11, §13)
