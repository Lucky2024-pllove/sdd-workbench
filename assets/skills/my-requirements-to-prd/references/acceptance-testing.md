# PRD Acceptance Coverage

Use this reference to select and freeze acceptance coverage for the release without creating a second
requirements baseline.

## Source authority

The requirements specification owns stable `AC` wording. The confirmed prototype provides interaction
evidence. The PRD records which `AC` items are in scope, their mapped interaction evidence, approved
differences, and any release-specific review condition.

```text
FR/BR/NFR -> AC -> PAGE/FLOW/INT/STATE -> PRD release scope
```

Do not silently rewrite `AC` text in the PRD. If an acceptance outcome must change, return the affected
scope to `my-requirements-specification`, preserve IDs where meaning remains stable, and require
reconfirmation. Pure interaction evidence may be added without changing the requirement.

## Coverage table

```markdown
| AC | Source version | In release | Interaction evidence | Review condition | Difference record |
|---|---|---|---|---|---|
| AC-01 | RS-v1.0 | Yes | PAGE-01/FLOW-01/INT-01/STATE-01 | None | None |
```

Release checklists may combine several existing `AC` items for review convenience, but they do not get
new `AC` IDs and do not replace the authoritative source. Full executable `TC` items belong to
`my-prd-to-dev-spec`.

## Checklist

- [ ] Every in-scope Must requirement has authoritative AC coverage.
- [ ] Every UI-dependent AC has confirmed interaction evidence or an explicit gap.
- [ ] Deferred and out-of-scope AC items are visible.
- [ ] Approved differences cite a change record and affected versions.
- [ ] The PRD contains no invented passed-test evidence.
