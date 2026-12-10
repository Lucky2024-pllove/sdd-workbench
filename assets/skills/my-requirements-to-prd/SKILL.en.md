---
name: my-requirements-to-prd
description: Synthesize a confirmed requirements specification and confirmed interactive prototype into a reviewable, traceable, testable PRD. Use when asked to write or revise a PRD from requirements plus prototype evidence, consolidate product and interaction decisions, establish a product baseline, build traceability, or assess product-change impact. A complete PRD requires both upstream artifacts; scoped work may be clearly downgraded to Draft. This skill does not perform raw requirement analysis, create prototypes, write development specifications, implement code, or manage releases.
---

# Requirements and Prototype to PRD

Consolidate confirmed business requirements and validated interaction evidence into the product baseline for a release.

## Required rules

1. Read `references/production-pipeline-rules.md` and `references/artifact-output-rules.md` first.
2. A complete PRD requires a confirmed or baselined requirements specification and a confirmed prototype with interaction handoff.
3. Preserve upstream product and interaction IDs; never renumber them.
4. A prototype cannot override scope, business rules, or NFRs. A PRD cannot silently rewrite either source.
5. Resolve conflicts through versions and approved change records; otherwise block affected scope and route it to the owning artifact.

## Profiles

- `P1 PRD readiness audit`: identify missing inputs, conflicts, and safe scope.
- `P2 Scoped PRD`: cover a confirmed feature, module, or change.
- `P3 Complete PRD`: consolidate the baselined requirements specification and confirmed prototype for a release.

P1/P2 may produce a bounded `Draft`; P3 cannot be `Baselined` without both gates.

## Workflow

1. Record both source artifacts, versions, statuses, owners, scope, open questions, and destination.
2. Map `FR/AC → PAGE/FLOW/INT/STATE`. When aligning business rules, read the relevant parts of `references/ontology.md` and compare objects, actions, states, and rejections across both sources. Identify uncovered requirements, unsupported interface behavior, rule conflicts, and state or acceptance gaps.
3. Route business-definition changes to `my-requirements-specification` for reconfirmation; keep interface details owned by the prototype.
4. Write release goals, users, scope, priority, referenced rules/NFRs/flows, referenced interface behavior, exceptions, data semantics, metrics, constraints, acceptance, traceability, and approved differences.
5. Validate scope closure, source-version consistency, permissions, states, Must coverage, source provenance, acceptance testability, and stable IDs.
6. Mark `Ready to baseline`, `Conditionally ready`, or `Not ready`. Freeze referenced upstream versions when the PRD becomes `Baselined`.
7. Hand all three source versions and relevant IDs to `my-prd-to-dev-spec`.

## Default artifacts

```text
03-prd.md
03-traceability-matrix.md
03-prd-open-questions.md
03-prd-confirmation.md
```

Use `docs/03-产品PRD/` by default. Prepare it with `scripts/prepare_artifact_workspace.py`; generate long PRDs as manifest-backed modules under versioned `shaping/`, then merge them with `scripts/merge_markdown_parts.py`. Never overwrite existing files.

## Checklist

- [ ] Both source versions, statuses, scope, and owners are explicit.
- [ ] Product-to-interaction mapping is complete.
- [ ] No upstream decision was silently overridden.
- [ ] P3 baselining gates are enforced.
- [ ] The development-spec handoff is explicit.

## Versioned handoff

At handoff, verify that the PRD's rules, interactions, and acceptance criteria cite confirmed source versions. Record version or authority conflicts. Use `references/handoff.md` for scope, authority, and evidence and `workflows/routes.json` to check the route and formal inputs.
