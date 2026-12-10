---
name: my-requirements-specification
description: Analyze raw ideas, business requests, research, meeting notes, existing requirements, or change requests into a reviewable, confirmable, traceable, and testable requirements specification. Use for requirement analysis, clarification, decomposition, MVP definition, business rules, non-functional requirements, acceptance criteria, or establishing a product-requirements baseline before prototyping. This skill does not create prototypes, PRDs, development specifications, code, or engineering delivery plans.
---

# Requirements Specification

Turn incomplete input into the product-requirements baseline used by prototype design. Define why, for whom, what, governing rules, and acceptance; exclude interface and implementation design.

## Required rules

1. Read `references/production-pipeline-rules.md`, `references/artifact-output-rules.md`, and `references/requirements-specification-structure.md` first.
2. Separate facts, user decisions, inferences, assumptions, and open questions.
3. Preserve stable `GOAL`, `NEED`, `FR`, `BR`, `NFR`, `PFLOW`, `AC`, and `OQ` IDs. Reserve `FLOW` for interaction artifacts.
4. Block only affected scope and continue safe work with explicit assumptions.
5. Classify product AI only when AI affects the requested scope.
6. Do not design screens, APIs, databases, algorithms, code, deployment, or release plans.

## Workflow

1. Record source versions, status, users, problem, scope, exclusions, and destination.
2. Analyze goals, scenarios, JTBD when useful, functional atoms, candidate approaches, candidate MVP boundaries, dependencies, and risks. Keep release scope and final release priority owned by the PRD stage.
3. Specify `NEED/FR/BR/NFR`, `PFLOW`, roles, permissions, states, data semantics, exceptions, and boundaries. When analyzing core business objects or rules, read the relevant parts of `references/ontology.md`. Establish identity, cardinality, lifecycle, actors, and actions. Use applicable state transitions, permissions, events, and compensation to derive observable `AC` items. For a small change, check the affected rules and their counterexamples.
4. Trace `GOAL → NEED/FR → PFLOW/BR/NFR → AC`.
5. Validate scope closure, terminology, ID uniqueness, rule consistency, flow coverage, NFRs, and testability.
6. Mark readiness `Ready for confirmation`, `Conditionally ready`, or `Not ready`; use `Confirmed` and then `Baselined` only after approval.
7. Hand the confirmed specification to `my-interactive-prototyping`. Route product-definition changes discovered by the prototype back here for revision and reconfirmation.

## Default artifacts

```text
01-requirements-specification.md
01-requirements-open-questions.md
01-requirements-confirmation.md
01-requirements-traceability.md
```

Use `docs/01-需求规格说明书/` by default. Prepare it with `scripts/prepare_artifact_workspace.py`; generate long specifications as manifest-backed modules under versioned `shaping/`, then merge them with `scripts/merge_markdown_parts.py`. Do not overwrite existing files.

## Boundary

This skill owns requirement discovery, decomposition, rules, NFRs, acceptance, and requirement traceability. It does not approve business decisions, create prototypes or PRDs, write detailed implementation designs, or perform engineering operations.

## Checklist

- [ ] Sources, versions, scope, status, assumptions, and completion signals are explicit.
- [ ] Stable IDs and traceability are complete.
- [ ] The specification contains no interface or implementation invention.
- [ ] Readiness and the safe prototype handoff scope are clear.

## Versioned handoff

At handoff, verify that affected rules, acceptance criteria, and counterexamples reference the current requirements version. Use `references/handoff.md` for scope, authority, and evidence and `workflows/routes.json` to check the route and formal inputs.
