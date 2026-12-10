# Artifact Output And Batching Rules

Apply these rules to every stage artifact.

## Fixed stage folders

| Skill | Default folder |
|---|---|
| `my-requirements-specification` | `docs/01-需求规格说明书/` |
| `my-interactive-prototyping` | `docs/02-交互原型/` |
| `my-requirements-to-prd` | `docs/03-产品PRD/` |
| `my-prd-to-dev-spec` | `docs/04-开发规格/` |
| `my-engineering-delivery` | `docs/05-工程交付/` |

Use the user-selected project root. Otherwise use the current explicit project root. Do not discover a
workspace by scanning unrelated parent or sibling directories. Before writing, create the stage folder
with `scripts/prepare_artifact_workspace.py`. Reuse existing folders and never overwrite an existing
final artifact.

## Long-artifact workspace

For a long artifact, create `shaping/<artifact-version>/` below the stage folder and maintain:

```text
_module-plan.md
_context-summary.md
_artifact-manifest.json
part-001-<module>.md
part-002-<module>.md
...
```

- `_module-plan.md` records module order, purpose, source, output file, status, and review requirement.
- `_context-summary.md` keeps only cross-module constraints, terminology, decisions, stable IDs, source
  versions, and open questions needed by later modules.
- `_artifact-manifest.json` records artifact type, version, ordered parts, source baselines, and expected
  final output.
- Generate one logical module at a time. Load only relevant source sections plus the context summary.
- Pause only for a blocking decision or when the user requests review-gated batching. Otherwise continue
  automatically through the module plan.
- Do not append directly to the final artifact.

Merge Markdown with `scripts/merge_markdown_parts.py`. The merge must reject missing, duplicate, empty,
non-contiguous, or unplanned parts; require numbering from `001`; validate Markdown fences and one
document-level H1; and atomically create a new final file.

## Prototype exception

The prototype primary artifact is a self-contained interactive HTML file. Build it from a manifest,
HTML fragments, CSS, and JavaScript using the HTML assembler supplied by the my-interactive-prototyping package; do not concatenate HTML
with the Markdown merger. Keep prototype guide, handoff, validation, and confirmation records in
Markdown and batch them with the normal Markdown rules when needed.

## Version and safety

- Prefer stable ASCII final filenames with a version suffix inside the fixed Chinese stage folder.
- Keep all inputs, parts, temporary files, and outputs under the declared project root.
- Mark missing facts `[待确认]`; never invent source status or passed evidence.
- Preserve parts and manifests after assembly for audit, recovery, and scoped revision.

## Human and machine views

At the first on-disk delivery for human review, create `开始评审.html` in the chosen delivery root. At each subsequent handoff refresh that same entry with the current stage, artifact version/status, decisions awaiting review, available diagrams and prototype, and links to earlier delivered stages. Keep authored summaries and review comments. Scope this to the current project/version. Honor a request for a single format or a machine-only handoff.

First check the recipient’s authorized items and download scope. Mixed-permission sources require a reliably separated excerpt or refusal. Include only authorized titles, paths, attachments, evidence and navigation. Render the complete authorized Markdown for each human-facing document to a static HTML reading view. Link document titles to these views, link between views, and expose a separate, clearly labeled Markdown source link. Preserve headings, lists, tables, code, diagram previews, images, and section anchors using project-relative paths. Link from each view back to the entry. Use a local Markdown renderer or generate equivalent static HTML with the host's available tools. Bundle any required assets for offline opening. Refresh the derived views from the current sources before handoff. When a source changes, keep its approval status visible. Generating a view never advances an approval gate.

Unless the user specifies a theme, style the review entry and reading views as a formal document on screen and in print. Use a white page (#fff), black text (#000), underlined black links, visible keyboard focus, and thin neutral dividers. Use heading weight and spacing for hierarchy. Keep the light palette under dark-mode preferences and honor the reader's forced-color settings.

Draw review flowcharts, architecture diagrams and sequence diagrams on white with black labels and neutral lines. Distinguish decisions, states and exceptions with text, shapes or line patterns. Preserve the product styling of prototypes and source screenshots. Before handoff, check that headings, tables and diagram labels remain legible in the browser and print layout.

Open the entry locally, follow a document link and its return link, and check the rendered table, diagram and prototype where present. Record actual checks or the outstanding manual check. Keep intermediate shaping material outside the review navigation.

For artifacts containing diagrams, business logic, or cross-stage mappings, keep the Markdown document as the human review source and add a same-basename `.meta.yaml` or `.manifest.json` sidecar when machine checks or downstream handoff depend on the structure. The sidecar records source versions, stable IDs, diagrams, validation status, human review status, open questions, and handoff readiness. Do not duplicate the full prose in the sidecar.

## Review evidence

A diagram is not complete until its source, rendered evidence, machine validation, and human review state are recorded. If rendering is unavailable, record `renderStatus: unavailable` and the manual review needed. A successful Markdown merge or Mermaid syntax check does not imply that the rendered artifact is readable or semantically correct.

## Recovery

Generate in the order summary -> structure -> detailed modules -> validation -> handoff. When output is interrupted, continue from the next manifest part and preserve completed parts. Use `Complete`, `Partial`, `Blocked`, or `Needs review` in the manifest. Tool or dependency failures must have a bounded manual fallback and must not be promoted to a complete baseline.


