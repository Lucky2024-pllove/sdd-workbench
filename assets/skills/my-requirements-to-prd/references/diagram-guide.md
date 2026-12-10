# PRD Diagram Rules

The PRD primarily references authoritative requirements and prototype diagrams. Add a new diagram only
when the consolidated release scope cannot be reviewed clearly through existing sources and mappings.

## Appropriate PRD views

| Need | View | Boundary |
|---|---|---|
| Show included and deferred scope | Release-scope map | Reference source IDs; do not redefine requirements |
| Connect requirements to interaction | Coverage flow or trace map | Use `FR/AC/PAGE/FLOW/INT/STATE` |
| Explain a cross-role release journey | Consolidated product flow | Preserve `PFLOW` and prototype evidence |
| Summarize business-visible states | Release state view | Do not introduce technical state machines |
| Explain external product dependencies | Product context diagram | Show responsibility boundaries, not deployment topology |

System architecture, API sequence, database ER, physical data flow, class diagrams, and deployment
topology belong to `my-prd-to-dev-spec`. Page maps and detailed interaction wiring remain owned by the
confirmed prototype.

## Rules

1. Prefer references to upstream diagrams over copied versions.
2. Every new node must trace to an existing source or approved change record.
3. Mark missing decisions with `OQ`; do not resolve conflicts inside the diagram.
4. Use one diagram for one review question and state excluded scope.
5. Follow `references/mermaid-compatibility.md` and keep terminology consistent with all three artifacts.
