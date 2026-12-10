# Requirements Acceptance Criteria

Use this reference to define authoritative acceptance intent in the requirements specification.

## Ownership

| Artifact | Responsibility |
|---|---|
| Requirements specification | Own stable `AC` items linked to `FR/BR/NFR` |
| Prototype | Provide interaction evidence for relevant `AC` items |
| PRD | Select and freeze in-scope `AC` coverage; do not silently rewrite it |
| Development specification | Derive executable `TC` items and verification evidence |

If prototype or PRD work discovers that an `AC` item is wrong or incomplete, revise the requirements
specification, preserve IDs where meaning remains stable, record impact, and reconfirm the affected scope.

## AC quality rules

Each `AC` must be observable, linked to a source requirement, independent of implementation detail, and
precise enough to derive tests later. Cover the main success path plus material permission, validation,
failure, boundary, and fallback behavior.

Use EARS or Given-When-Then:

```text
AC-01: Given <precondition>, When <action or event>, Then <observable product result>.
```

Avoid vague terms such as fast, intuitive, secure, accurate, or smart unless an `NFR` or metric provides
a measurable threshold.

## Boundary between AC and TC

`AC` defines the product outcome. `TC` adds environment, concrete data, executable steps, expected
results, evidence, and regression coverage. Do not generate a full test-case document in this stage.

```text
FR/BR/NFR -> AC -> prototype evidence -> PRD scope -> TC
```

## Checklist

- [ ] Every Must `FR` has one or more relevant `AC` items.
- [ ] Rules, permissions, failures, boundaries, and applicable AI fallbacks are observable.
- [ ] AC wording contains no API, database, framework, or deployment decision.
- [ ] IDs are stable and changes record downstream impact and reconfirmation needs.
