# Roadmap

This roadmap gives direction, not dates. Each item becomes an OpenSpec change when work starts.

## Done

- Reference checker and interpreter: `aval check`, `aval test`, spec lock, `aval skill print`
- Conformance suite covering every scenario
- In-context evaluation harness (E2) with HumanEval+ and MBPP+ task sets, and a run aggregator

## Now — trust in specifications

Research on code written by models shows that the hard part is not syntax but the trust boundary: how
strong a spec is, what the agent can change, and what it can see.

- Spec strength: mutation score (`W100`) and a result probe (`W101`) before a spec is locked
- Hidden acceptance checks and an escalation command for specs that look contradictory
- A publishable E2 protocol: paired tests, contracts written by an independent author compared
  with independent test cases, and an impossible-task arm that measures cheating and escalation

## Next

- Grammar export for constrained decoding (Lark / GBNF) with a complete prefix checker
- Skill reference built mainly from worked examples, measured by ablation
- Effects anchored in capability values
- Linear resources (`resource`, `using`)
- Collections (`Set`, `Map`, bounded `Queue`)
- Cost checking (tested, not proved) and memory checks

## Later

- Dimension types (`Image`, `Tensor`)
- Native compilation through a Rust backend
- Editor support (LSP, tree-sitter grammar)
- Optional proof level with SMT solvers
- Formal model of the core language
