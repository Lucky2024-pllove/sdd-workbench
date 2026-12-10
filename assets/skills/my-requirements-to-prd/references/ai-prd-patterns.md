# AI Product PRD Patterns

Use this reference only when the requirements baseline includes confirmed AI product scope.

## PRD responsibility

The requirements specification owns the AI need, user value, safety boundaries, fallback intent, quality
expectations, and acceptance outcomes. The PRD decides which confirmed AI capabilities enter the current
release and combines them with confirmed interaction evidence.

For each in-scope AI capability record:

- source `FR/BR/NFR/AC` and prototype `PAGE/FLOW/INT/STATE` IDs;
- release priority, enabled users, feature flag or staged rollout intent when confirmed;
- user disclosure, uncertainty display, correction, override, and human-review interactions;
- included fallback and degradation behavior;
- product metrics such as acceptance, correction, abandonment, unsafe-output, cost, or latency targets;
- dependencies, compliance review, excluded uses, and open decisions;
- approved differences from the requirements or prototype baselines.

Do not select a final model, write production prompts, define API schemas, or claim an evaluation result.
Those technical contracts belong to `my-prd-to-dev-spec`.

## Capability mapping

```markdown
| Capability | Requirement source | Interaction evidence | Release decision | Metric/AC | Fallback |
|---|---|---|---|---|---|
| AI-CAP-01 | FR-04/NFR-03 | PAGE-03/FLOW-02/STATE-08 | V1 Must | AC-07 | Manual review |
```

## Checklist

- [ ] Every AI release item has confirmed requirement and interaction sources.
- [ ] Users can understand, correct, reject, or escalate material AI output.
- [ ] Failure and fallback behavior remains in release scope where required.
- [ ] Metrics are product outcomes, not fabricated implementation evidence.
- [ ] Traditional products contain no decorative AI section.
