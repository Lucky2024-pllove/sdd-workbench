# 业务逻辑契约

复杂业务逻辑必须同时给出人可读说明和可校验结构。按实际复杂度选择适用部分。

## 决策表

```markdown
| Rule ID | Conditions | Actor | Current state | Action | Result | Invalid handling |
|---|---|---|---|---|---|---|
| BR-001 | ... | ... | ... | ... | ... | ... |
```

条件、动作和结果必须可观察。不要使用“适当处理”“视情况而定”作为最终规则。

## 状态迁移表

```markdown
| Transition ID | From | Trigger | Actor | Guard | To | Side effects | Rejection |
|---|---|---|---|---|---|---|---|
| ST-001 | ... | ... | ... | ... | ... | ... | ... |
```

## 不变量与异常

记录跨接口、重试、并发和部分失败仍必须成立的不变量，以及异常、补偿、重试上限和人工接管条件。

```markdown
| Invariant ID | Must always hold | Checked at | Evidence |
|---|---|---|---|
| INV-001 | ... | ... | AC-001 / TC-001 |
```

```markdown
| Exception ID | Trigger | User-visible result | System action | Retry/compensation | Escalation |
|---|---|---|---|---|---|
| EX-001 | ... | ... | ... | ... | ... |
```

## 正反例

至少为每个高风险规则保留一个通过样例和一个拒绝/失败样例，使用脱敏数据并关联 `BR`、`AC` 或 `TC`。
