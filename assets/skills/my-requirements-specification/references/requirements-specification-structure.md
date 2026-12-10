# Requirements Specification Structure

Use this structure for `01-requirements-specification.md`. Omit a section only when it is demonstrably irrelevant; never fill it with invented facts.

1. Document metadata: source, version, owner, status, change history.
2. Background, problem, goals, success measures.
3. Users, roles, scenarios, permissions.
4. Included scope, excluded scope, MVP and priority.
5. Functional requirements (`FR`) linked to needs (`NEED`).
6. Business rules (`BR`) and non-functional requirements (`NFR`).
7. Product flows (`PFLOW`), states, exceptions, boundaries.
8. Data semantics required to understand product behavior.
9. Acceptance criteria (`AC`) using observable EARS or Given-When-Then expressions.
10. Dependencies, constraints, risks, assumptions and open questions (`OQ`).
11. Traceability matrix and confirmation record.

## Ownership boundary

- Requirements specification owns business intent, scope, rules, NFRs, and acceptance intent.
- Prototype owns interface structure and interaction behavior.
- PRD owns the consolidated release scope after interaction validation.
- Development specification owns technical contracts.

If prototype work reveals a requirement change, create a change record and revise the requirements specification before baselining the PRD.
