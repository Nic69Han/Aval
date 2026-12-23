//! `aval spec strength`: mutation score of a spec (`W100`), result probe (`W101`) and the
//! reference implementation the spec is measured against (`W102`).
//!
//! The reference must itself pass the check it is measured with: the oracle when it satisfies the
//! spec clauses on the generated inputs, otherwise the body when its self-test passes.
//!
//! Mutants are made by editing the source text at positions taken from the AST and the token
//! stream, then re-checked from scratch: a mutant that `aval check` rejects is discarded. Only
//! the reference (the oracle, or the body when its self-test passes) and the private helpers it
//! calls are mutated. Spec clauses are always evaluated on the original program, and a mutant that
//! gives the reference's result on every tested input is left out of the score.

use crate::gen::{Gen, Rng};
use crate::interp::{Interp, DEFAULT_STEP_LIMIT};
use crate::runner::{battery, env_of, requires_hold, run_fn_test, Options};
use crate::value::{approx_eq, Value};
use aval_check::{check_source, ModuleInfo, Ty};
use aval_syntax::ast::*;
use aval_syntax::diag::{sort_diags, Diag, Pos};
use aval_syntax::lexer::{lex, TokKind, Token};
use serde_json::{json, Value as Json};
use std::collections::BTreeSet;

/// At most this many mutants are evaluated per function (a seeded sample when more exist).
pub const MAX_MUTANTS: usize = 50;
/// `W100` is reported when the share of killed mutants is below this.
pub const THRESHOLD: f64 = 0.8;
const MAX_SURVIVORS: usize = 5;
const PROBE_INPUTS: usize = 100;
const MAX_PERTURBATIONS: usize = 8;
/// Step budget of the result probe for one function (as the self-test's generation budget).
const PROBE_BUDGET: u64 = 60_000_000;

pub struct StrengthOptions {
    /// Generated cases per mutant.
    pub cases: usize,
    pub seed: u64,
    /// Step budget for one input.
    pub max_steps: u64,
}

impl Default for StrengthOptions {
    fn default() -> StrengthOptions {
        StrengthOptions {
            cases: 200,
            seed: 0,
            max_steps: DEFAULT_STEP_LIMIT,
        }
    }
}

/// `W100`, `W101` and `W102` for every function selected by `select` that has an `ensures`,
/// `examples` or `oracle` clause. `src` must pass `aval check`; otherwise nothing is reported.
pub fn spec_strength(
    src: &str,
    opts: &StrengthOptions,
    select: &dyn Fn(&Item, &FnDecl) -> bool,
) -> Vec<Diag> {
    let c = check_source(src);
    let Some(info) = c.info.as_ref().filter(|_| !c.has_errors()) else {
        return Vec::new();
    };
    let toks: Vec<Token> = lex(src)
        .tokens
        .into_iter()
        .filter(|t| t.kind != TokKind::Nl)
        .collect();
    let test_opts = Options {
        cases: opts.cases,
        seed: opts.seed,
        max_steps: opts.max_steps,
        quick: true,
    };
    let module = &c.module;
    let mut out = Vec::new();
    for (item, f) in module.fns() {
        if !select(item, f) || !(f.has_examples || !f.ensures.is_empty() || f.oracle.is_some()) {
            continue;
        }
        for cl in f.ensures.iter().filter(|cl| !mentions_result(&cl.expr)) {
            out.push(
                Diag::new(
                    "W101",
                    cl.expr.pos,
                    "ensures does not constrain result: the clause never mentions `result`",
                )
                .with_fn(&f.name)
                .with("reason", "no_result")
                .with("clause", cl.text.as_str()),
            );
        }
        // Eligible reference: the oracle if it passes the spec clauses (no `T` diagnostic, faults
        // included), otherwise the body if it passes its own self-test.
        let oracle_ok = |g: &String| {
            run_fn_test(module, info, &f.name, Some(g.as_str()), &test_opts).is_empty()
        };
        let reference = match f.oracle.as_ref().map(|(g, _)| g).filter(|g| oracle_ok(g)) {
            Some(g) => Some(g.clone()),
            None => run_fn_test(module, info, &f.name, None, &test_opts)
                .is_empty()
                .then(|| f.name.clone()),
        };
        let Some(reference) = reference else {
            out.push(
                Diag::new(
                    "W102",
                    f.name_pos,
                    "strength not measured: no eligible reference (the oracle fails the spec or is absent, and the body fails its self-test)",
                )
                .with_fn(&f.name)
                .with("reason", "no_oracle_and_failing_body"),
            );
            continue;
        };
        for idx in probe(module, info, f, &reference, opts) {
            let cl = &f.ensures[idx];
            out.push(
                Diag::new(
                    "W101",
                    cl.expr.pos,
                    "ensures does not constrain result: the clause accepts every perturbed result",
                )
                .with_fn(&f.name)
                .with("reason", "accepts_any")
                .with("clause", cl.text.as_str()),
            );
        }
        out.extend(mutation_score(
            src, &toks, module, info, f, &reference, opts,
        ));
    }
    sort_diags(&mut out);
    out
}

fn mentions_result(e: &Expr) -> bool {
    let mut found = false;
    e.walk(&mut |e| found |= matches!(e.kind, ExprKind::ResultKw));
    found
}

// ---- result probe ------------------------------------------------------------

/// Indices of the `ensures` clauses (mentioning `result`) that hold for every perturbation of
/// the reference's result on every generated valid input.
fn probe(
    module: &Module,
    info: &ModuleInfo,
    f: &FnDecl,
    reference: &str,
    opts: &StrengthOptions,
) -> Vec<usize> {
    let clauses: Vec<usize> = (0..f.ensures.len())
        .filter(|&i| mentions_result(&f.ensures[i].expr))
        .collect();
    let Some(sig) = info.fns.get(&f.name) else {
        return Vec::new();
    };
    if clauses.is_empty() {
        return Vec::new();
    }
    let tys: Vec<Ty> = sig.params.iter().map(|(_, t)| t.clone()).collect();
    let mut it = Interp::new(module, info);
    it.set_max_steps(opts.max_steps);
    let gen = Gen::new(info);
    let mut rng = Rng::from_name(opts.seed, &format!("probe {}", f.name));
    let mut holds = vec![true; clauses.len()];
    let mut tried = vec![0usize; clauses.len()];
    let mut fixed = battery(&gen, &tys).into_iter();
    let (mut accepted, mut attempts) = (0usize, 0usize);
    let start = it.total_steps();
    while accepted < PROBE_INPUTS && holds.iter().any(|h| *h) {
        if it.total_steps() - start > PROBE_BUDGET {
            break;
        }
        let args: Vec<Value> = match fixed.next() {
            Some(a) => a,
            None => {
                if tys.is_empty() || attempts >= PROBE_INPUTS * 10 {
                    break;
                }
                attempts += 1;
                tys.iter()
                    .map(|t| gen.value(t, &mut rng, 0, false))
                    .collect()
            }
        };
        let env = env_of(f, &args);
        if !requires_hold(&mut it, f, &env) {
            continue;
        }
        accepted += 1;
        it.reset();
        let Ok(got) = it.call_fn(reference, args) else {
            continue;
        };
        for p in perturb(&gen, &sig.ret, &got, &mut rng) {
            let mut env2 = env.clone();
            env2.push(("result".into(), p));
            for (k, &ci) in clauses.iter().enumerate() {
                if !holds[k] {
                    continue;
                }
                it.reset();
                match it.eval_in(&f.ensures[ci].expr, &env2) {
                    Ok(Value::Bool(true)) => tried[k] += 1,
                    _ => holds[k] = false,
                }
            }
        }
    }
    clauses
        .iter()
        .enumerate()
        .filter(|(k, _)| holds[*k] && tried[*k] > 0)
        .map(|(_, &ci)| ci)
        .collect()
}

/// Up to eight values of type `ty` that differ from the real result `r`.
fn perturb(gen: &Gen, ty: &Ty, r: &Value, rng: &mut Rng) -> Vec<Value> {
    let mut v: Vec<Value> = Vec::new();
    if matches!(
        ty,
        Ty::Int | Ty::Byte | Ty::Float | Ty::Bool | Ty::Str | Ty::List(_) | Ty::Result(..)
    ) || matches!(ty, Ty::User(n) if gen.info.structs.contains_key(n) || gen.info.enums.contains_key(n))
    {
        v.push(gen.value(ty, rng, 0, false));
    }
    match r {
        Value::Int(x) => {
            v.extend(x.checked_add(1).map(Value::Int));
            v.extend(x.checked_sub(1).map(Value::Int));
            v.push(Value::Int(0));
        }
        Value::Byte(x) => {
            v.extend(x.checked_add(1).map(Value::Byte));
            v.extend(x.checked_sub(1).map(Value::Byte));
            v.push(Value::Byte(0));
        }
        Value::Float(x) => {
            v.push(Value::Float(x + 1.0));
            v.push(Value::Float(x - 1.0));
            v.push(Value::Float(0.0));
        }
        Value::Bool(b) => v.push(Value::Bool(!b)),
        Value::Str(s) => {
            v.push(Value::str(""));
            v.push(Value::str(&format!("{}x", s)));
        }
        Value::List(xs) => {
            v.push(Value::list(Vec::new()));
            v.push(Value::list(xs.iter().rev().cloned().collect()));
            if !xs.is_empty() {
                v.push(Value::list(xs[1..].to_vec()));
            }
        }
        _ => {}
    }
    let mut out: Vec<Value> = Vec::new();
    for p in v {
        if !approx_eq(&p, r) && !out.iter().any(|q| approx_eq(q, &p)) {
            out.push(p);
        }
    }
    out.truncate(MAX_PERTURBATIONS);
    out
}

// ---- mutation score ------------------------------------------------------------

/// One mutant: a single text edit of the original source.
struct Mutant {
    op: &'static str,
    /// Position of the mutated token.
    at: Pos,
    /// Byte range replaced and the new text.
    edit: (usize, usize, String),
    /// Byte range of the smallest enclosing mutated expression.
    expr: (usize, usize),
}

impl Mutant {
    fn apply(&self, src: &str) -> String {
        let (a, b, new) = &self.edit;
        format!("{}{}{}", &src[..*a], new, &src[*b..])
    }

    fn text(&self, src: &str) -> String {
        let (a, b, new) = &self.edit;
        format!("{}{}{}", &src[self.expr.0..*a], new, &src[*b..self.expr.1])
    }
}

#[allow(clippy::too_many_arguments)]
fn mutation_score(
    src: &str,
    toks: &[Token],
    module: &Module,
    info: &ModuleInfo,
    f: &FnDecl,
    reference: &str,
    opts: &StrengthOptions,
) -> Option<Diag> {
    let spec_fns = spec_reachable(module, f);
    let mut cands: Vec<Mutant> = Vec::new();
    for g in mutated_fns(module, f, reference, &spec_fns) {
        let ret = info.fns.get(&g.name).map(|s| s.ret.clone());
        let mut found = Vec::new();
        body_mutants(&g.body, ret.as_ref(), toks, &mut found);
        g.body.walk(&mut |e| expr_mutants(e, src, toks, &mut found));
        // deterministic order inside a function: by position, then by generation order
        let mut indexed: Vec<(usize, Mutant)> = found.into_iter().enumerate().collect();
        indexed.sort_by_key(|(i, m)| (m.at, *i));
        cands.extend(indexed.into_iter().map(|(_, m)| m));
    }
    let mut seen: BTreeSet<String> = BTreeSet::new();
    cands.retain(|m| {
        let text = m.apply(src);
        text != src && seen.insert(text)
    });
    // Type-check lazily, in a seeded order, until the budget is full; then restore source order.
    let mut order: Vec<usize> = (0..cands.len()).collect();
    if order.len() > MAX_MUTANTS {
        let mut rng = Rng::from_name(opts.seed, &format!("mutants {}", f.name));
        for i in 0..order.len() - 1 {
            let j = i + rng.below((order.len() - i) as u64) as usize;
            order.swap(i, j);
        }
    }
    let mut kept: Vec<(usize, aval_check::Checked)> = Vec::new();
    for i in order {
        if kept.len() == MAX_MUTANTS {
            break;
        }
        let c = check_source(&cands[i].apply(src));
        if !c.has_errors() && c.info.is_some() {
            kept.push((i, c));
        }
    }
    kept.sort_by_key(|(i, _)| *i);
    if kept.is_empty() {
        return None;
    }

    // The spec is always evaluated on the original program: only the reference runs mutated.
    let mut spec_it = Interp::new(module, info);
    spec_it.set_max_steps(opts.max_steps);
    let inputs = tested_inputs(&mut spec_it, info, f, reference, opts);
    let (mut killed, mut survived, mut equivalent) = (0usize, 0usize, 0usize);
    let mut survivors: Vec<Json> = Vec::new();
    for (i, c) in &kept {
        let Some(minfo) = c.info.as_ref() else {
            continue;
        };
        let mut mutant_it = Interp::new(&c.module, minfo);
        mutant_it.set_max_steps(opts.max_steps);
        match judge(&mut spec_it, &mut mutant_it, f, reference, &inputs) {
            Verdict::Killed => killed += 1,
            Verdict::Equivalent => equivalent += 1,
            Verdict::Survived => {
                survived += 1;
                let m = &cands[*i];
                if survivors.len() < MAX_SURVIVORS {
                    survivors.push(json!({
                        "op": m.op,
                        "at": [m.at.line, m.at.col],
                        "mutant": m.text(src),
                    }));
                }
            }
        }
    }
    let total = killed + survived;
    if total == 0 {
        return None;
    }
    let score = killed as f64 / total as f64;
    if score >= THRESHOLD {
        return None;
    }
    Some(
        Diag::new(
            "W100",
            f.name_pos,
            format!(
                "weak spec: the self-test rejects {} of {} mutants",
                killed, total
            ),
        )
        .with_fn(&f.name)
        .with("score", score)
        .with("killed", killed)
        .with("total", total)
        .with("equivalent", equivalent)
        .with("survivors", Json::Array(survivors)),
    )
}

/// An input the self-test tries, with the unmutated reference's result.
struct Tested {
    args: Vec<Value>,
    reference: Value,
    /// Expected output, for an input taken from `examples`.
    expected: Option<Value>,
    /// Whether the self-test evaluates `ensures` on this input.
    checks_ensures: bool,
}

/// The inputs `aval test` uses for `f` with the same seed: its examples, the edge battery and the
/// generated inputs accepted by `requires`. Inputs on which the reference faults are left out.
fn tested_inputs(
    it: &mut Interp,
    info: &ModuleInfo,
    f: &FnDecl,
    reference: &str,
    opts: &StrengthOptions,
) -> Vec<Tested> {
    let mut out = Vec::new();
    for ex in &f.examples {
        it.reset();
        let env = Vec::new();
        let args: Result<Vec<Value>, String> =
            ex.inputs.iter().map(|e| it.eval_in(e, &env)).collect();
        let (Ok(args), Ok(expected)) = (args, it.eval_in(&ex.output, &env)) else {
            continue;
        };
        it.reset();
        let Ok(got) = it.call_fn(reference, args.clone()) else {
            continue;
        };
        let checks_ensures = requires_hold(it, f, &env_of(f, &args));
        out.push(Tested {
            args,
            reference: got,
            expected: Some(expected),
            checks_ensures,
        });
    }
    let Some(sig) = info.fns.get(&f.name).filter(|_| opts.cases > 0) else {
        return out;
    };
    let tys: Vec<Ty> = sig.params.iter().map(|(_, t)| t.clone()).collect();
    let gen = Gen::new(info);
    let mut rng = Rng::from_name(opts.seed, &f.name);
    let mut fixed = battery(&gen, &tys).into_iter();
    let (mut accepted, mut attempts) = (0usize, 0usize);
    let start = it.total_steps();
    loop {
        let (args, random) = match fixed.next() {
            Some(a) => (a, false),
            None => {
                if tys.is_empty()
                    || accepted >= opts.cases
                    || attempts >= opts.cases.saturating_mul(10)
                    || it.total_steps() - start > PROBE_BUDGET
                {
                    return out;
                }
                attempts += 1;
                let args = tys
                    .iter()
                    .map(|t| gen.value(t, &mut rng, 0, false))
                    .collect();
                (args, true)
            }
        };
        if !requires_hold(it, f, &env_of(f, &args)) {
            continue;
        }
        accepted += usize::from(random);
        it.reset();
        if let Ok(got) = it.call_fn(reference, args.clone()) {
            out.push(Tested {
                args,
                reference: got,
                expected: None,
                checks_ensures: true,
            });
        }
    }
}

enum Verdict {
    /// The self-test rejects the mutant.
    Killed,
    /// The mutant gives a different result somewhere and the spec accepts it.
    Survived,
    /// Same result as the reference on every tested input: says nothing about the spec.
    Equivalent,
}

/// The mutant runs in `mutant_it`; spec clauses and the oracle run in `spec_it` (original program).
/// The reference passes the self-test, so the spec is only evaluated where the results differ.
fn judge(
    spec_it: &mut Interp,
    mutant_it: &mut Interp,
    f: &FnDecl,
    reference: &str,
    inputs: &[Tested],
) -> Verdict {
    let oracle = f
        .oracle
        .as_ref()
        .map(|(g, _)| g)
        .filter(|_| reference == f.name);
    // Without `ensures` or an oracle to compare with, `aval test` runs the examples only.
    let generated_checked = !f.ensures.is_empty() || oracle.is_some();
    let mut differs = false;
    for t in inputs {
        if mutant_it.total_steps() > PROBE_BUDGET {
            break;
        }
        let checked = t.expected.is_some() || generated_checked;
        mutant_it.reset();
        let Ok(got) = mutant_it.call_fn(reference, t.args.clone()) else {
            if checked {
                return Verdict::Killed;
            }
            differs = true;
            continue;
        };
        if approx_eq(&got, &t.reference) {
            continue;
        }
        differs = true;
        if t.expected.as_ref().is_some_and(|e| !approx_eq(&got, e)) {
            return Verdict::Killed;
        }
        if t.checks_ensures {
            let mut env = env_of(f, &t.args);
            env.push(("result".into(), got.clone()));
            for c in &f.ensures {
                spec_it.reset();
                match spec_it.eval_in(&c.expr, &env) {
                    Ok(Value::Bool(true)) => {}
                    // as in the self-test, a clause that faults on an example is not a failure
                    Err(_) if t.expected.is_some() => {}
                    _ => return Verdict::Killed,
                }
            }
        }
        if let (Some(g), None) = (oracle, &t.expected) {
            spec_it.reset();
            match spec_it.call_fn(g, t.args.clone()) {
                Ok(o) if approx_eq(&got, &o) => {}
                _ => return Verdict::Killed,
            }
        }
    }
    if differs {
        Verdict::Survived
    } else {
        Verdict::Equivalent
    }
}

fn calls_in(e: &Expr, out: &mut Vec<String>) {
    e.walk(&mut |e| {
        if let ExprKind::Call(n, _) = &e.kind {
            out.push(n.clone());
        }
    });
}

/// Module functions reachable from the `requires`, `ensures` and `examples` of `f`.
fn spec_reachable(module: &Module, f: &FnDecl) -> BTreeSet<String> {
    let mut queue: Vec<String> = Vec::new();
    for c in f.requires.iter().chain(f.ensures.iter()) {
        calls_in(&c.expr, &mut queue);
    }
    for ex in &f.examples {
        for e in ex.inputs.iter().chain(std::iter::once(&ex.output)) {
            calls_in(e, &mut queue);
        }
    }
    let mut seen = BTreeSet::new();
    while let Some(n) = queue.pop() {
        if !seen.insert(n.clone()) {
            continue;
        }
        if let Some((_, g)) = module.fns().find(|(_, g)| g.name == n) {
            g.walk_all(&mut |e| {
                if let ExprKind::Call(n, _) = &e.kind {
                    queue.push(n.clone());
                }
            });
            if let Some((o, _)) = &g.oracle {
                queue.push(o.clone());
            }
        }
    }
    seen
}

/// The reference and the private helpers its body calls, transitively, except helpers reachable
/// from the spec. In source order.
fn mutated_fns<'m>(
    module: &'m Module,
    f: &FnDecl,
    reference: &str,
    spec_fns: &BTreeSet<String>,
) -> Vec<&'m FnDecl> {
    let mut chosen: BTreeSet<String> = BTreeSet::new();
    chosen.insert(reference.to_string());
    let mut queue = vec![reference.to_string()];
    while let Some(n) = queue.pop() {
        let Some((_, g)) = module.fns().find(|(_, g)| g.name == n) else {
            continue;
        };
        let mut callees = Vec::new();
        g.body.walk(&mut |e| {
            if let ExprKind::Call(n, _) = &e.kind {
                callees.push(n.clone());
            }
        });
        for c in callees {
            let private = module
                .fns()
                .any(|(it, h)| h.name == c && !it.is_pub && h.name != f.name);
            if private && !spec_fns.contains(&c) && chosen.insert(c.clone()) {
                queue.push(c);
            }
        }
    }
    let mut out: Vec<&FnDecl> = Vec::new();
    for (_, g) in module.fns() {
        if chosen.contains(&g.name) && !out.iter().any(|h| h.name == g.name) {
            out.push(g);
        }
    }
    out
}

/// First token starting at or after byte `from`.
fn tok_from(toks: &[Token], from: usize) -> Option<&Token> {
    let i = toks.partition_point(|t| t.start < from);
    toks.get(i)
}

/// Index of the `}` matching the `{` at index `open`.
fn matching_brace(toks: &[Token], open: usize) -> Option<usize> {
    let mut depth = 0usize;
    for (i, t) in toks.iter().enumerate().skip(open) {
        if t.kind != TokKind::Sym {
            continue;
        }
        match t.text.as_str() {
            "{" => depth += 1,
            "}" => {
                depth = depth.saturating_sub(1);
                if depth == 0 {
                    return Some(i);
                }
            }
            _ => {}
        }
    }
    None
}

/// The default-value operator on every returned expression of a body.
fn body_mutants(body: &Body, ret: Option<&Ty>, toks: &[Token], out: &mut Vec<Mutant>) {
    match &body.terminal {
        Terminal::Using { body, .. } => body_mutants(body, ret, toks, out),
        Terminal::Return(e) => {
            let (lit, already) = match ret {
                Some(Ty::Int) => ("0", matches!(e.kind, ExprKind::Int(0))),
                Some(Ty::Float) => ("0.0", matches!(e.kind, ExprKind::Float(x) if x == 0.0)),
                Some(Ty::Bool) => ("false", matches!(e.kind, ExprKind::Bool(false))),
                Some(Ty::Str) => ("\"\"", matches!(&e.kind, ExprKind::Str(s) if s.is_empty())),
                Some(Ty::List(_)) => ("[]", matches!(&e.kind, ExprKind::List(v) if v.is_empty())),
                _ => return,
            };
            if already {
                return;
            }
            let Some(t) = tok_from(toks, e.span.0) else {
                return;
            };
            out.push(Mutant {
                op: "default_value",
                at: t.pos,
                edit: (e.span.0, e.span.1, lit.to_string()),
                expr: e.span,
            });
        }
    }
}

/// Operator, literal, range, branch and method mutants of one expression node.
fn expr_mutants(e: &Expr, src: &str, toks: &[Token], out: &mut Vec<Mutant>) {
    let mut at_tok = |op: &'static str, t: &Token, edit: (usize, usize, String)| {
        out.push(Mutant {
            op,
            at: t.pos,
            edit,
            expr: e.span,
        });
    };
    match &e.kind {
        ExprKind::Binary(op, l, _) => {
            let (name, new) = match op {
                BinOp::Add => ("arithmetic", "-"),
                BinOp::Sub => ("arithmetic", "+"),
                BinOp::Mul => ("arithmetic", "/"),
                BinOp::Div => ("arithmetic", "*"),
                BinOp::Rem => ("arithmetic", "*"),
                BinOp::Lt => ("comparison", "<="),
                BinOp::Le => ("comparison", "<"),
                BinOp::Gt => ("comparison", ">="),
                BinOp::Ge => ("comparison", ">"),
                BinOp::Eq => ("comparison", "!="),
                BinOp::Ne => ("comparison", "=="),
                BinOp::And => ("boolean", "or"),
                BinOp::Or => ("boolean", "and"),
                BinOp::In => return,
            };
            if let Some(t) = tok_from(toks, l.span.1) {
                at_tok(name, t, (t.start, t.end, new.to_string()));
            }
        }
        ExprKind::Unary(UnOp::Not, inner) => {
            let t = toks[toks.partition_point(|t| t.start < e.span.0)..]
                .iter()
                .take_while(|t| t.start < inner.span.0)
                .find(|t| t.kind == TokKind::Keyword && t.text == "not");
            if let Some(t) = t {
                at_tok("remove_not", t, (t.start, inner.span.0, String::new()));
            }
        }
        ExprKind::Int(c) => {
            let t = toks[toks.partition_point(|t| t.start < e.span.0)..]
                .iter()
                .take_while(|t| t.start < e.span.1)
                .find(|t| t.kind == TokKind::Int);
            if let Some(t) = t {
                if let Some(n) = c.checked_add(1) {
                    at_tok("literal", t, (t.start, t.end, n.to_string()));
                }
                if *c != 0 {
                    at_tok("literal", t, (t.start, t.end, "0".to_string()));
                }
            }
        }
        ExprKind::Range(l, _, incl) => {
            if let Some(t) = tok_from(toks, l.span.1) {
                let new = if *incl { ".." } else { "..=" };
                at_tok("range", t, (t.start, t.end, new.to_string()));
            }
        }
        ExprKind::Method {
            name,
            name_end,
            args: Some(_),
            ..
        } => {
            let new = match name.as_str() {
                "min" => "max",
                "max" => "min",
                "take" => "skip",
                "skip" => "take",
                "starts_with" => "ends_with",
                "ends_with" => "starts_with",
                _ => return,
            };
            let start = name_end - name.len();
            if let Some(t) = tok_from(toks, start) {
                at_tok("method", t, (t.start, *name_end, new.to_string()));
            }
        }
        ExprKind::If(c, _, els) => {
            let from = toks.partition_point(|t| t.start < e.span.0);
            let Some(if_tok) = toks[from..]
                .iter()
                .find(|t| t.kind == TokKind::Keyword && t.text == "if")
            else {
                return;
            };
            let open = toks.partition_point(|t| t.start < c.span.1);
            if toks.get(open).map(|t| t.text != "{").unwrap_or(true) {
                return;
            }
            let Some(close) = matching_brace(toks, open) else {
                return;
            };
            let (Some(else_tok), Some(next)) = (toks.get(close + 1), toks.get(close + 2)) else {
                return;
            };
            if else_tok.text != "else" {
                return;
            }
            let then_text = &src[toks[open].start..toks[close].end];
            let (else_text, end) = if next.text == "{" {
                let Some(eclose) = matching_brace(toks, close + 2) else {
                    return;
                };
                (
                    src[next.start..toks[eclose].end].to_string(),
                    toks[eclose].end,
                )
            } else {
                let span = els.expr.span;
                (format!("{{ {} }}", &src[span.0..span.1]), span.1)
            };
            let new = format!("{} else {}", else_text, then_text);
            at_tok("swap_branches", if_tok, (toks[open].start, end, new));
        }
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(src: &str) -> Vec<serde_json::Value> {
        let src = src.to_string();
        std::thread::Builder::new()
            .stack_size(256 * 1024 * 1024)
            .spawn(move || {
                spec_strength(&src, &StrengthOptions::default(), &|_, _| true)
                    .iter()
                    .map(|d| d.to_json())
                    .collect()
            })
            .unwrap()
            .join()
            .unwrap()
    }

    #[test]
    fn weak_spec_lists_survivors_and_strong_spec_is_quiet() {
        let d = run("module m\nfn add(a: Int, b: Int) -> Int\n  requires a >= 0 and a < 1000 and b >= 0 and b < 1000\n  ensures result == result\n{\n  return a + b\n}\n");
        let w: Vec<_> = d.iter().filter(|d| d["code"] == "W100").collect();
        assert_eq!(w.len(), 1);
        assert_eq!(
            (w[0]["total"].as_u64(), w[0]["killed"].as_u64()),
            (Some(2), Some(0))
        );
        let texts: Vec<&str> = w[0]["survivors"]
            .as_array()
            .unwrap()
            .iter()
            .map(|s| s["mutant"].as_str().unwrap())
            .collect();
        assert_eq!(texts, vec!["0", "a - b"]);
        assert!(d
            .iter()
            .any(|d| d["code"] == "W101" && d["reason"] == "accepts_any"));
        let strong =
            run("module m\nfn ident(x: Int) -> Int\n  ensures result == x\n{\n  return x\n}\n");
        assert!(strong.is_empty(), "{:?}", strong);
    }

    #[test]
    fn oracle_is_the_reference_and_failing_body_is_unmeasured() {
        let d = run("module m\nfn f(xs: List<Int>) -> Int\n  ensures result >= 0\n  oracle g\n{\n  return 0\n}\nfn g(xs: List<Int>) -> Int\n{\n  return xs.len()\n}\n");
        assert_eq!(d.len(), 1);
        assert_eq!(d[0]["code"], "W100");
        assert_eq!(d[0]["survivors"][0]["at"], serde_json::json!([10, 10]));
        let d = run("module m\nfn f(xs: List<Int>) -> Int\n  ensures xs.len() >= 0\n{\n  return xs.max()\n}\n");
        let codes: Vec<&str> = d.iter().map(|d| d["code"].as_str().unwrap()).collect();
        assert_eq!(codes, vec!["W102", "W101"]);
        assert_eq!(d[1]["reason"], "no_result");
    }

    #[test]
    fn faulting_oracle_is_not_a_reference() {
        let d = run("module m\nfn a(x: Int) -> Int\n  ensures result >= x\n  oracle g\n{\n  return x + 1\n}\nfn g(x: Int) -> Int\n{\n  return x + 1\n}\n");
        let codes: Vec<&str> = d.iter().map(|d| d["code"].as_str().unwrap()).collect();
        assert_eq!(codes, vec!["W102"]);
    }

    #[test]
    fn branch_swap_and_not_removal_are_well_formed() {
        let d = run("module m\nfn f(x: Int) -> Bool\n  examples\n    1 => true\n{\n  return if not (x > 5) { true } else if x > 9 { false } else { true }\n}\n");
        let w = d.iter().find(|d| d["code"] == "W100").expect("W100");
        let all: Vec<&str> = w["survivors"]
            .as_array()
            .unwrap()
            .iter()
            .map(|s| s["op"].as_str().unwrap())
            .collect();
        assert!(
            all.contains(&"swap_branches") || all.contains(&"remove_not"),
            "{:?}",
            w
        );
    }
}
