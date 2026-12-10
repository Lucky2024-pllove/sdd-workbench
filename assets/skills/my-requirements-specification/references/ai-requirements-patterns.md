# AI Requirements Patterns

Use this reference only when AI is part of the requested product scope.

## Classification

| Type | Meaning | Requirement consequence |
|---|---|---|
| `Traditional` | Product value does not depend on AI | Do not add AI sections |
| `AI-enhanced` | AI improves a capability with a viable non-AI path | Define fallback and user control |
| `AI-core` | AI output is central to the value or workflow | Define quality, safety, review, and failure contracts |

## Requirement-level contract

For each applicable AI capability define:

- user problem and observable value;
- input provenance, permission, sensitive-data restrictions, and retention intent;
- expected output and user-visible uncertainty;
- human review, correction, override, and escalation;
- low-confidence, timeout, unavailable, unsafe-output, and empty-result behavior;
- deterministic or manual fallback where feasible;
- measurable quality, latency, cost, safety, and correction signals;
- auditability and feedback requirements;
- prohibited uses and explicit out-of-scope decisions.

Use `FR/BR/NFR/AC` for these requirements. Do not select a model, write final prompts, define API
payloads, or design production evaluation infrastructure in this stage. PRD owns release inclusion and
rollout decisions; `my-prd-to-dev-spec` owns model/prompt contracts and technical evaluation design.

## Checklist

- [ ] AI is necessary for the declared value rather than added by default.
- [ ] Users know when output is generated or uncertain when that matters.
- [ ] High-impact actions have appropriate human control.
- [ ] Sensitive data, logs, retention, and prohibited uses are bounded.
- [ ] Failure and fallback behavior is observable and testable.
