# Interactive HTML Prototype Build Rules

Use these rules when the selected prototype format is HTML.

## Deliverables

The primary artifact is `02-interactive-prototype-v<version>.html`. Also produce, as applicable:

- `02-prototype-guide-v<version>.md`
- `02-interaction-handoff-v<version>.md`
- `02-prototype-validation-v<version>.md`
- `02-prototype-confirmation-v<version>.md`

The guide explains how to open the prototype, declared devices, entry points, scope, limitations, and
known issues. The handoff owns requirement-to-interaction mappings. The validation report records actual
static and browser evidence. Do not place these explanations as visible instructional text inside the UI.

## Blueprint and batching

Before implementation, create a module plan and a compact blueprint that covers:

| Area | Required content |
|---|---|
| Pages | `PAGE` ID, role, entry, exit, source `FR/AC`, target device |
| Flows | `FLOW` ID, ordered interactions, branches, completion signal |
| Components | Important `CMP` items and variants only |
| Interactions | `INT` trigger, feedback, transition, failure behavior |
| States | `STATE` default, loading, empty, success, error, permission, boundary |
| Style source | Existing design system, supplied tokens, or recorded neutral defaults |

Generate one related page group or core flow per batch. Keep fragments under the versioned shaping
workspace. Record stable IDs as `data-page-id`, `data-flow-id`, `data-int-id`, or `data-state-id` where
practical so automated checks can connect the HTML to the handoff.

## Build manifest

Create `_prototype-manifest.json` with project-root-relative paths:

```json
{
  "version": "PT-v1.0",
  "status": "Draft",
  "shell": "docs/02-交互原型/shaping/PT-v1.0/prototype-shell.html",
  "styles": [
    {"path": "docs/02-交互原型/shaping/PT-v1.0/styles/tokens.css", "status": "complete"},
    {"path": "docs/02-交互原型/shaping/PT-v1.0/styles/prototype.css", "status": "complete"}
  ],
  "fragments": [
    {"path": "docs/02-交互原型/shaping/PT-v1.0/html-fragments/page-001-home.html", "status": "complete"}
  ],
  "scripts": [
    {"path": "docs/02-交互原型/shaping/PT-v1.0/scripts/interactions.js", "status": "complete"}
  ],
  "output": "docs/02-交互原型/02-interactive-prototype-v1.0.html"
}
```

Copy `assets/prototype-shell.html` into the shaping workspace, customize its metadata if needed, then
assemble with `scripts/assemble_html_prototype.py`. The final HTML must be self-contained and may not
depend on local relative files or remote resources.

## Validation

1. Run `scripts/validate_prototype.py` using the declared fidelity and target devices.
2. Start a local static server when the browser cannot safely exercise the file directly.
3. Use an available browser automation tool to execute representative main and failure paths.
4. Check console errors, resource failures, navigation, forms, dialogs, state changes, keyboard focus,
   text fit, overlap, and blank rendering.
5. Capture evidence only for declared target devices. Do not add mobile or desktop scope automatically.
6. Record pass, conditional pass, or fail in the validation report; planned checks are not evidence.

For L3, also apply `references/high-fidelity-quality-gate.md`.
