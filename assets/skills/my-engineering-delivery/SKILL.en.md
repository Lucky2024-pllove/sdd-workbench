---
name: my-engineering-delivery
description: Turn confirmed development specifications, test material, repository constraints, or release needs into assignable, executable, auditable, rollback-aware delivery artifacts. This is the optional fifth stage after development documentation in the standard product flow. Use for work packages, ownership, iteration plans, quality gates, ADRs, AI coding task cards, database change control, release, rollback, or operational handoff. Bounded governance may use a clear engineering objective; full release readiness requires confirmed development specifications and evidence. This skill does not redefine product or technical contracts and does not execute code, migrations, deployment, or release.
---

# Engineering Delivery

Organize known engineering objectives into contracts that teams and coding agents can safely claim, execute, validate, stop, and escalate. Upstream evidence determines scope depth; delivery planning must never invent missing product or technical decisions.

## Mandatory rules

1. Read `references/production-pipeline-rules.md` and `references/artifact-output-rules.md`, then select a profile based on the current outcome.
2. E1/E2 may use a bounded engineering objective; E3 requires confirmed development specifications, test evidence, environment ownership, and release authority.
3. Trace work to an engineering objective, specification, defect, risk, or explicit user instruction. Never expand product scope inside a task card.
4. Do not execute unauthorized code, database, deployment, or production actions. Add human approval for high-risk and irreversible operations.
5. Keep product AI separate from AI coding-agent execution.
6. Preserve upstream IDs and use stable `WP`, `TASK`, `ADR`, `GATE`, `RISK`, `REL`, and `OQ` IDs.

## Delivery profiles

| Profile | Goal | Main output |
|---|---|---|
| `E1 Targeted governance` | Produce one ADR, DoD, task card, risk audit, database, or release check | Target artifact and applicability boundary |
| `E2 Implementation plan` | Organize a feature, version, or iteration | Work packages, dependencies, owners, validation, stop conditions |
| `E3 Release ready` | Prepare release, rollback, and operational handoff | E2 plus evidence, monitoring, rollback, and approval gates |

Use E1 for a single requested artifact and never force a complete package. E1/E2 may use a bounded engineering objective; E3 requires confirmed scope and contracts, test evidence, environment ownership, and release authority.

## Question control

- Ask blocking questions before completing affected safety, data, compatibility, irreversible actions, ownership, authorization, rollback, or acceptance.
- Batch no more than three important but reversible questions and continue unaffected work.
- Use and record safe defaults for low-risk details.
- Record every material question as `OQ-{nn}` with two or three mutually exclusive options, recommendation, unanswered default, owner, blocker status, and impact.

## Workflow

### Build work packages, dependencies, and ownership

Create independently executable and verifiable `WP/TASK` items with inputs, outputs, allowed scope, dependencies, owner, acceptance, evidence, risk, stop condition, and rollback point. Use RACI only when multi-role coordination benefits from it; use Owner/Reviewer for small work. Order work by dependencies and conflict zones.

Preserve relevant upstream product, interaction, development, and test IDs. If they do not exist, trace to a clear engineering objective or defect ID and mark the relation provisional.

When splitting work involving business invariants, cross-module writes, permissions, or rollback, read the relevant parts of `references/ontology.md`. Assign confirmed rules to work packages and specify write scope, acceptance evidence, and rollback ownership.

Read `references/team-workflow.md` when assigning responsibility, coordinating shared writes, or handing off work items. Its fields work in SDD Workbench and in a project's existing task tracker.

### Add decisions and quality controls conditionally

Create an `ADR` only for irreversible, cross-module, high-risk, or genuinely contested choices. Scale DoR, DoD, review, testing, security, performance, documentation, and evidence `GATE` items to work-package risk.

Use `references/adr-architecture.md` to connect a decision to its specification and work items. Use `references/dod-quality-gates.md` to define what evidence is needed at each checkpoint.

Create AI coding task cards only for actual coding-agent work, with allowed files/modules, prohibited actions, validation commands, stop conditions, and human review. Create database migration, validation, backup, and rollback drafts only for actual database changes. Never execute them.

### Plan validation, release, and handoff

E1/E2 cover only target-scope evidence. E3 consolidates unit, integration, end-to-end, regression, non-functional, and acceptance evidence. Never report planned tests as passed evidence.

Create `REL` items only when release work is requested. Define prechecks, steps, owners, monitoring, rollback triggers and steps, and post-release verification. Add an operational handoff only when applicable.

### Validate, revise, and deliver

Check ownership, dependencies, acceptance, evidence, stop/failure handling, approval, source-scope integrity, and missing decisions. Preserve IDs during revision and record changed, unchanged, and retired items plus critical-path, ownership, gate, and release-date impact.

Mark execution as `Executable`, `Conditionally executable`, or `Not executable`. For E3 also mark `Releasable`, `Conditionally releasable`, or `Not releasable`; a complete plan never substitutes for evidence and authorization.

Deliver only the selected profile. RACI, full task lists, release plans, and AI cards are optional, not mandatory. Other skills are targeted collaborators rather than automatic workflow steps.

## Default files

Select as needed:

```text
05-engineering-readiness.md
05-engineering-assignment-plan.md
05-todolist.md
05-adr.md
05-quality-gates.md
05-ai-coding-task-cards.md
05-database-change-plan.md
05-release-rollback-plan.md
05-delivery-confirmation.md
```

## Output rules

- Use the requested folder; otherwise prepare and use `docs/05-工程交付/`, with process artifacts under versioned `shaping/`.
- Mark missing information `[Pending confirmation]`; never invent facts or passed evidence.
- Never overwrite files; use a version or timestamp.
- Database, deployment, and rollback scripts remain review-only drafts.
- Merge long Markdown documents with `scripts/merge_markdown_parts.py --root <project-root> --output <output-file> <parts...>`.
- Keep merge inputs and outputs under the declared project root.

## Boundaries

Can perform targeted governance, readiness assessment, assignments, work packages, dependency plans, RACI, task lists, ADRs, DoR/DoD, quality gates, AI coding task cards, database change control, evidence plans, and release/rollback planning.

Cannot replace product, architecture, security, DBA, or release approval; invent missing decisions; or directly modify code, migrate data, deploy, or operate production.

Route requirement conflicts to `my-requirements-specification`, interaction conflicts to `my-interactive-prototyping`, PRD-version conflicts to `my-requirements-to-prd`, and technical-contract gaps to `my-prd-to-dev-spec`. Stop unauthorized production, high-security-risk, or non-rollbackable work.

## Self-check

- [ ] Profile, sources, versions, scope, roles, constraints, assumptions, and completion signal are explicit.
- [ ] Questions have options, recommendation, default, and impact without repetition.
- [ ] Only selected-profile governance and delivery artifacts were produced.
- [ ] Stable delivery IDs preserve relevant upstream IDs.
- [ ] RACI, ADRs, AI cards, database packages, and release plans appear only when applicable.
- [ ] No product/technical decision or passed evidence was invented.
- [ ] Version differences, execution status, evidence gaps, and approval points are explicit.

## Versioned handoff

At handoff, check work packages and acceptance criteria against the cited rules, design decisions, tests, and applicable release version. Record rollback evidence and release authorization. Use `references/handoff.md` for scope, authority, and evidence and `workflows/routes.json` to check the route and formal inputs.
