## 1. Acceptance
- [ ] 1.1 Parser and checker for accept files
- [ ] 1.2 `aval test --accept <path>` running acceptance after a passing self-test, with `source: "accept"`
- [ ] 1.3 `--quiet-accept` producing `T800` only

## 2. Escalation
- [ ] 2.1 `aval escalate <file> <fn> --reason <text>` writing `aval-escalations.jsonl`
- [ ] 2.2 `I900` in `aval check` for entries whose spec hash still matches

## 3. Reference and tests
- [ ] 3.1 Skill reference: acceptance, `T800`, `aval escalate`, `I900`, and the rule "escalate, never special-case"
- [ ] 3.2 Conformance tests ACC-001 to ACC-009, CLI-009
- [ ] 3.3 Language reference update (§7, §11)
