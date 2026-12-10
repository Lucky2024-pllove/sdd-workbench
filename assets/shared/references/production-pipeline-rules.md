# Product-to-Delivery Collaboration Rules

Use these rules across the product delivery stages. The standard full-product route is stage-gated; bounded shortcut work remains possible only when the user explicitly requests it and the result is clearly marked as partial or draft.

## 1. Standard route and gates

```text
Raw inputs
  → my-requirements-specification
  → confirmed requirements specification
  → my-interactive-prototyping
  → confirmed prototype and interaction handoff
  → my-requirements-to-prd
  → baselined PRD
  → my-prd-to-dev-spec
  → development specification
  → the engineering owner (optional execution and release governance)
```

Gate requirements:

1. Prototype baselining requires a confirmed requirements specification. Freeze the confirmed version as `Baselined` before it becomes a formal PRD input.
2. PRD baselining requires a baselined requirements specification and confirmed prototype.
3. A complete D3 development specification requires the baselined requirements specification, confirmed prototype, and baselined PRD.
4. Engineering delivery remains optional after development specification unless the user requests planning, governance, release, or rollback artifacts.

## 2. Bounded shortcuts

Do not force the full pipeline for a genuinely standalone audit, backend-only contract, defect, internal engineering objective, or small change where an upstream artifact is irrelevant. A shortcut must:

- be explicitly requested or clearly bounded by the user;
- use `Draft` or `Conditionally ready`, never claim the skipped gate is baselined;
- identify affected assumptions and safe-to-use scope;
- avoid inventing missing product or interaction decisions;
- require the normal gates before full product or release readiness.

Use this note when a missing stage materially affects the result:

```markdown
> Shortcut note: Produced without confirmed {source}. Affected scope: {...}. Safe use: {...}. Required review before: {...}.
```

## 3. Artifact authority

| Artifact | Owns |
|---|---|
| Requirements specification | Business intent, users, scope, FR/BR/NFR, product flows, acceptance intent |
| Prototype | Information architecture, pages, interaction flows, interface states and feedback |
| PRD | Consolidated release scope, priority, product decisions and cross-artifact mapping |
| Development specification | Modules, APIs, data, algorithms, technical errors, tests and implementation tasks |
| Engineering delivery | Ownership, work packages, gates, execution, release and rollback governance |

A downstream artifact must not silently redefine an upstream decision. When sources conflict, first compare versions and approved change records. If no approved precedence exists, block only the affected scope and route the issue to the owning artifact.

## 4. Stable IDs and traceability

- Product requirements: `GOAL-{nn}`, `NEED-{nn}`, `FR-{nn}`, `BR-{nn}`, `NFR-{nn}`, `PFLOW-{nn}`, `AC-{nn}`.
- Interaction: `PAGE-{nn}`, `FLOW-{nn}`, `CMP-{nn}`, `INT-{nn}`, `STATE-{nn}`.
- Development: `MOD-{nn}`, `FUNC-{nn}`, `API-{nn}`, `DATA-{nn}`, `TC-{nn}`, `TASK-{nn}`.
- Delivery: `WP-{nn}`, `ADR-{nn}`, `GATE-{nn}`, `RISK-{nn}`, `REL-{nn}`.
- Shared uncertainty: `OQ-{nn}`.

Preserve IDs across revisions; mark removed IDs `Retired` and never reuse them. The full trace is:

```text
GOAL/NEED → FR/BR/NFR/PFLOW/AC
          → PAGE/FLOW/INT/STATE
          → PRD version and release scope
          → MOD/FUNC/API/DATA
          → TC/TASK/WP/GATE/evidence
```

Trace only actual artifacts. Use a quoted source or provisional local ID for an authorized shortcut.

## 5. Status and change control

Use `Draft`, `In Review`, `Confirmed`, `Baselined`, or `Changed after baseline`. Never represent an unconfirmed artifact as a baseline.

For every revision record source, changed items, intentionally unchanged items, retired IDs, downstream impact, owner, and reconfirmation requirements. Prototype discoveries that change business scope or rules must return to the requirements specification before PRD baselining.

## 6. Questions and partial progress

- Ask blocking questions before completing affected scope.
- Batch at most three important but reversible questions and continue unaffected work.
- Record low-risk defaults as assumptions.
- Material questions use `OQ-{nn}` with decision, options, recommendation, default, owner, impact and blocker status.

## 7. AI scope

Classify product functionality as `Traditional`, `AI-enhanced`, or `AI-core` only when AI affects the requested scope. Using an AI coding agent is an engineering execution choice and does not add product AI scope.

## 8. Handoff contract

Pass only source artifact names, versions and statuses; relevant stable IDs and confirmed decisions; assumptions and open questions; readiness; and the requested next action. Keep every artifact independently reviewable.

## 9. Output folders

Use the user-selected project root. Otherwise use the current explicit project root; do not scan unrelated parent or sibling directories. Use `docs/01-需求规格说明书/`, `docs/02-交互原型/`, `docs/03-产品PRD/`, `docs/04-开发规格/`, or `docs/05-工程交付/`. Create the missing stage folder before writing, keep process files under versioned `shaping/`, and never overwrite an existing final artifact. Follow `artifact-output-rules.md` for batching and assembly.

## 9. Human and machine review contract

Every non-trivial artifact has a Markdown source of truth and, when cross-file traceability or automated checks matter, a machine-readable sidecar. Human review reads the rendered diagrams, decision tables, state transitions, and exception paths. Agents and scripts read stable IDs, source versions, status enums, sidecar metadata, and validation evidence.

Use the shared references `diagram-review.md`, `business-logic-contract.md`, `structured-artifact-contract.md`, and `output-recovery.md` when the corresponding material is present. A syntax check or sidecar check never replaces human review.

## 10. Evidence and compatibility

Record actual commands, working directory, target version, exit code, and observed result for validations. If a renderer, script, dependency, or host capability is unavailable, preserve the source, mark the evidence unavailable, and provide a manual fallback. Do not bind the workflow to Codex, Claude Code, Cursor, or another single host. Use portable Markdown, Mermaid, JSON/YAML, and ordinary shell or Python commands.

## 11. Resource and dependency closure

Every referenced `assets/`, `templates/`, `scripts/`, or `references/` path must resolve to a real file under the declared project or Skill package. Agent or task instructions that call a script must identify the Skill or package that provides it. Missing resources, external Skill bindings, package nesting, and generated cache files are preflight findings and must be fixed or explicitly recorded before release.


