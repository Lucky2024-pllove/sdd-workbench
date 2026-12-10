---
name: my-interactive-prototyping
description: Generate clickable, reviewable, verifiable prototypes and interaction specifications from a confirmed requirements specification, then produce a confirmed handoff for PRD synthesis. Use for page flows, wireframes, clickable demos, high-fidelity prototypes, interaction validation, or prototype revisions. Raw requirements may only produce an explicitly exploratory Draft. This skill owns information architecture and interface behavior; it does not change business requirements, write PRDs, implement production code, design backend or database contracts, create formal tests, deploy, or release.
---

# Interactive Prototyping

Convert a confirmed requirements specification into operable, reviewable, traceable interface and workflow evidence for PRD synthesis. The output is neither a static mock nor a production implementation; executable HTML is only a prototype medium.

## Mandatory rules

1. Before starting, read `references/production-pipeline-rules.md` and `references/artifact-output-rules.md`, then confirm the my-requirements-specification version, prototype goal, profile, and handoff gate.
2. For HTML, read `references/prototype-build-rules.md`. For L3, read `references/high-fidelity-quality-gate.md`. Before producing an interaction handoff, read `references/interaction-handoff-template.md`.
3. Use a confirmed requirements specification for a standard prototype baseline. Unconfirmed input may only produce a `Draft` and cannot be marked ready for PRD synthesis.
4. Define pages, flows, states, permissions, field semantics, and interaction feedback only to the level developers need. Do not design production code, backend APIs, databases, formal test cases, or deployment plans.
5. Do not add AI interfaces or AI-specific flows until AI/Agent scope is confirmed.
6. Label fidelity as `L1 Wireframe`, `L2 Interactive`, or `L3 High fidelity`. Never label an artifact high fidelity unless it passes the L3 gate.

## Workflow

### 1. Confirm the task and delivery profile

1. Read the confirmed requirements specification, product flows, role permissions, meeting decisions, existing prototypes, or feedback.
2. Record source and confirmation status, target users, core tasks, completion signals, page scope, target devices, and output folder.
3. Identify evidence of stage dependencies, cross-role handoffs, review or publication gates, state gates, artifact transfer, or an explicit end-to-end goal. Use an operational chain only when the evidence supports it; never force one merely because a prototype was requested.
4. Cover only desktop, tablet, or mobile devices that are actually in product scope; L3 must not expand device scope automatically.
5. Select fidelity and prototype format together:

| Profile | Goal | Common formats |
|---|---|---|
| `L1 Wireframe` | Validate information architecture and page scope | Markdown/Mermaid, low-fidelity Figma, or Figma-ready specification |
| `L2 Interactive` | Validate flows, states, and feedback | Self-contained HTML or Figma |
| `L3 High fidelity` | Validate the target experience and guide interaction implementation kickoff | High-fidelity HTML or Figma |

Profiles and formats are not rigidly coupled. Follow the user's explicit choice.

**Output:** Prototype scope, source status, target devices, delivery profile, operational-chain applicability, assumptions, and open questions.

### 2. Control question quality and frequency

| Level | Definition | Action |
|---|---|---|
| Blocking | Affects scope, the core flow, role permissions, key fields, risky operations, or interaction structure | Ask before producing the affected area |
| Important but reversible | Affects a local page, format, or fidelity but remains adjustable after using a default | Ask once per stage in a batch of no more than 3; continue unaffected work |
| Low risk | Copy, non-critical layout, sample data, or another safely assumable detail | Use a reasonable default and record the assumption |

For each important question, state the decision, reason, two or three mutually exclusive options, recommendation, unanswered default, and impact. Do not repeat answered questions. Record `OQ-{nn}` with owner, impact, blocker status, recommendation, and default assumption.

When fidelity or format is unspecified and affects delivery, use these defaults:

1. Recommend L3 for a confirmed specification plus an explicit high-fidelity or complete-experience validation goal.
2. Recommend L2 for a confirmed specification when validating flows and states.
3. Use only exploratory L1/L2 Drafts for raw, unconfirmed requirements.
4. Recommend L1 for information-architecture-only validation or rapid discussion.
5. If the user does not answer, use the recommendation and record it as an assumption.

### 3. Design a traceable interaction model

1. Build the page inventory, navigation relationships, core tasks, and necessary branches.
2. Define entry, actions, feedback, exit, permissions, and task-relevant interface states for key pages.
3. Use stable IDs for key objects in proportion to complexity: `PAGE-{nn}`, `FLOW-{nn}`, `CMP-{nn}`, `INT-{nn}`, `STATE-{nn}`, and `OQ-{nn}`. A simple L1 does not require an ID for every component.
4. Cover relevant normal, loading, empty, submitting, success, error, permission-denied, boundary, and risky-operation confirmation states. Do not create placeholder pages for irrelevant states.
5. Define component behavior, field visibility, input validation, defaults, error copy, and state transitions. Describe only interface-required data semantics.
6. When upstream identifiers exist, trace `requirement/acceptance criterion → PAGE → FLOW/INT → STATE`. Otherwise trace to quoted source text or a local source ID.

When designing interactions that change business state, restrict access, or require recovery, read the relevant parts of `references/ontology.md`. For high-risk visible actions, specify the prior state, actor, guard, action, resulting state, failure feedback, and recovery path. Check that interface states reflect business states and cover rejection and permission changes.

#### Decide operational-chain applicability from the input

When the input establishes real dependencies, translate the business process into an operational prototype chain. Consider stage order, role handoffs, state gates, review or publication, artifact transfer, and end-to-end completion goals; do not use a fixed number of stages as the sole criterion.

When applicable, define for every key stage:

- entry and current role;
- prerequisites and operational permissions;
- primary action and submission feedback;
- stage output, state change, and context inheritance;
- next-stage or next-role handoff;
- exceptions, returns, retries, and completion signal.

Do not force independent queries, configuration maintenance, parallel workbenches, or functions without real dependencies into a linear wizard. Let new users follow a continuous main path while preserving authorized direct entry through tasks, search, or shortcuts for experienced users. If roles, gates, or states are unsupported by the input, record `OQ-{nn}` instead of inventing business facts.

**Output:** Page map, key flows, component/state matrix, operational-chain applicability, and traceability relationships.

### 4. Produce the prototype

1. Use the confirmed profile and format. When a clickable prototype is needed and no format is specified, use self-contained HTML as the primary artifact.
2. Make key buttons, navigation, forms, dialogs, and state changes operable. Do not disguise inert controls as interactions.
3. Use realistic, non-sensitive sample content and never imply that a real backend has been implemented.
4. Keep page hierarchy, component states, feedback copy, and behavior consistent, and follow the Frontend Style Rules.
5. When an operational chain applies, make the preceding action actually advance prototype state and unlock the next step. Inherit existing project, material, permission, and version context; make the current task, blocking reason, and completion signal explicit so the main path does not depend on separate training material.
6. For L3, use `references/high-fidelity-quality-gate.md` to complete visual, content, interaction, state, target-device, and consistency design.
7. For batched HTML, create a blueprint and manifest, build related page/state fragments, and assemble one self-contained file with `scripts/assemble_html_prototype.py`. Never merge HTML with the Markdown merger.
8. Treat HTML only as a prototype medium. Do not promise production-grade security, performance, compatibility, architecture, or direct production readiness.

### 5. Validate the prototype

1. Walk through core tasks and important exception branches, checking entry, return, submit, cancel, validation, permissions, and success/error feedback.
2. When an operational chain applies, continue from business entry to completion signal and check for broken transitions, dead ends, lost context, gate bypasses, or steps users must guess. When it does not apply, validate representative tasks without forcing an end-to-end stepper.
3. Check consistency with the upstream requirements specification, acceptance criteria, and declared fidelity.
4. Validate only devices in target scope. Do not force a mobile variant for a desktop-only product merely because it is L3.
5. Run `scripts/validate_prototype.py` for HTML prototypes. Use `--strict` for L3 and pass the actual target devices. Perform equivalent manual checks for non-HTML prototypes.
6. When runnable, start the prototype and use browser automation for representative flows, console/resource errors, text fit, overlap, focus, and target-device screenshots. Otherwise, state the limitation.
7. Compare the handoff trace with identifiable `PAGE/FLOW/INT/STATE` nodes in the HTML.
7. Produce only a prototype validation record, not formal test cases or a complete test plan.

### 6. Deliver, record version differences, and assess PRD readiness

1. Follow `references/interaction-handoff-template.md` to deliver the prototype and explanation needed for the selected profile. Embed or split open questions, confirmation items, and handoff notes according to complexity; do not force a fixed document bundle.
2. When revising an existing prototype, record the change source, changed and unchanged items, affected IDs, PRD-readiness impact, and whether the requirements specification needs revision.
3. Mark PRD handoff status as:
   - `Ready for PRD`: The requirements specification and prototype are confirmed and the interaction layer has no unresolved blockers.
   - `Conditionally ready for PRD`: Blockers have owners and isolation plans, so unaffected scope can be synthesized.
   - `Not ready for PRD`: The source, core flow, permissions, or key fields still contain unresolved conflicts.
4. Ask the user to confirm scope, core tasks, key states, field validation, permissions, target devices, copy, and interaction behavior.
5. Route product-definition changes to `my-requirements-specification` for reconfirmation. The standard next step is `my-requirements-to-prd`; hand off requirement-to-interaction mappings, prototype version, open questions, and confirmation status.

**Completion standard:** The artifact reaches its declared fidelity, key tasks are operable, and primary interactions are not inert. Applicable operational chains complete continuously without losing context. Rules and changes are traceable, and limitations and unresolved items are transparent.

## Frontend style rules

1. Do not use blue, purple, or adjacent hues as the dominant palette, large background, primary card fill, or main navigation color.
2. A small amount of low-saturation blue may be used for focus, links, status, or local emphasis.
3. Do not use large gradient backgrounds.
4. Do not use `border-left` as a layout or emphasis style.
5. Use whitespace to preserve clear hierarchy and avoid overcrowded information or decoration.
6. HTML prototypes and design specifications must support light/dark theme switching.
7. Use `3px` border radius for all standard rounded UI surfaces.
8. Prefer restrained neutral palettes with readable contrast; avoid blue-purple gradients and visually dominant decoration.

When a user request conflicts with these rules, explain the conflict and request confirmation before applying it.

## Default deliverables

Select according to the profile and user outcome; do not force every file:

```text
02-interactive-prototype-v<version>.html
02-prototype-guide-v<version>.md
02-interaction-handoff-v<version>.md
02-prototype-validation-v<version>.md
02-prototype-open-questions-v<version>.md
02-prototype-confirmation-v<version>.md
```

Adjust extensions for the selected format. The main artifact must retain enough source, assumptions, open questions, validation, and confirmation information; split files only when content or audience benefits.

## Output rules

- Use the user-specified folder; otherwise prepare and use `docs/02-交互原型/`, with fragments and manifests under versioned `shaping/`.
- Mark missing information as `[Pending confirmation]` and collect it centrally; do not invent it as fact.
- By default, preserve existing files with a version suffix or timestamp. When the user explicitly requests overwriting a named version, resolve the exact target first and overwrite only that scope.
- Mark unconfirmed prototypes and documents as `Draft`.
- For long documents, write section files first, then merge them with `scripts/merge_markdown_parts.py --root <project-root> --output <output-file> <part-files...>`.

## Resource navigation

| Task | Resource |
|---|---|
| Stage gates, AI classification, and handoff | `references/production-pipeline-rules.md` |
| Artifact folders and batching | `references/artifact-output-rules.md` |
| HTML blueprint, assembly, and validation | `references/prototype-build-rules.md` |
| L1/L2/L3 and high-fidelity quality gate | `references/high-fidelity-quality-gate.md` |
| IDs, interaction handoff, and version-difference template | `references/interaction-handoff-template.md` |
| HTML prototype rule validation | `scripts/validate_prototype.py` |
| HTML prototype assembly | `scripts/assemble_html_prototype.py` |
| Workspace initialization | `scripts/prepare_artifact_workspace.py` |
| Markdown section merging | `scripts/merge_markdown_parts.py` |

## Capability boundaries

**Can do:** Page structure, task flows, component behavior, permissions, field validation, UI states, wireframes, clickable demos, high-fidelity validation prototypes, Figma-ready specifications, and interaction handoff notes.

**Cannot do:** Replace product-owner scope or business-rule decisions; treat an unconfirmed prototype as a formal baseline; write production application code; or design and implement backend work, databases, formal test cases, deployment, or release.

**Stop or route:** Stop affected work when core tasks, permissions, the main flow, or key fields conflict. Route business scope, rules, or acceptance changes to `my-requirements-specification`; route a confirmed prototype to `my-requirements-to-prd`.

## Self-check

- [ ] Source, confirmation status, target devices, profile, format, assumptions, and risks are explicit.
- [ ] Operational-chain applicability was assessed from the input, with the applicable or non-applicable rationale recorded.
- [ ] When applicable, key stages define entry, role, prerequisites, primary action, output, handoff, exception, and completion signal; otherwise, the design was not forcibly linearized.
- [ ] Questions include options, recommendation, default, and impact without repetition.
- [ ] Only artifacts needed for the selected profile and user outcome were produced; no other skill was forced.
- [ ] Key PAGE/FLOW/CMP/INT/STATE/OQ IDs and traceability are proportionate to current complexity.
- [ ] Core tasks and important exceptions are operable or fully represented, with no inert primary actions.
- [ ] Applicable operational chains were walked from entry to completion without broken transitions, gate bypasses, or context loss.
- [ ] L3 passed the high-fidelity gate for target devices without expanding device scope.
- [ ] HTML received automated validation; non-HTML received equivalent manual checks.
- [ ] Frontend styling, AI scope, capability boundaries, deliverables, and overwrite rules do not conflict.
- [ ] Interaction handoff, open questions, confirmation items, version differences, and PRD readiness are embedded or split according to complexity.

## Versioned handoff

At handoff, verify that key interactions, states, and rejections match the cited requirements and prototype versions. Use `references/handoff.md` for scope, authority, and evidence and `workflows/routes.json` to check the route and formal inputs.
