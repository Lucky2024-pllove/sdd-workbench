# 结构化产物侧车契约

Markdown 是人工审阅主文档。复杂或跨阶段产物同时提供同目录侧车文件 `<artifact-basename>.meta.yaml` 或 `<artifact-basename>.manifest.json`，供 Agent、脚本和流水线读取。

## 最小字段

```yaml
artifact:
  id: RS-v1.0
  type: requirements-specification
  version: v1.0
  status: Draft
  owner: pending
sources:
  - path: input.md
    version: source-v1
    status: Confirmed
scope:
  included_ids: []
  excluded_ids: []
traceability:
  upstream_to_local: []
  local_to_downstream: []
diagrams: []
validation:
  machine_status: pending
  human_status: pending
  evidence: []
open_questions: []
handoff:
  readiness: Draft
  next_action: review
```

## 规则

- 侧车中的 ID 必须在主文档或已声明来源中存在。
- `status`、`readiness`、`human_status` 和 `machine_status` 使用固定枚举，不写自由文本替代值。
- 未知值使用 `pending` 或 `OQ-{nn}`，不得伪造已通过证据。
- 侧车缺失时，主文档必须说明 `metadataStatus: unavailable`，不能宣称机器校验完成。
- 修订保留旧 ID，删除对象标记为 `Retired`，不能复用编号。

## 推荐的机器读取顺序

1. 读取侧车元数据和版本。
2. 检查来源状态、范围和开放问题。
3. 读取主文档对应章节和图表源码。
4. 读取验证证据，再判断是否达到下游门禁。
