---
name: my-requirements-to-prd
description: 综合已确认的需求规格说明书与已确认的交互原型，生成或修订可评审、可追踪、可验收的 PRD。当用户要求“根据需求规格和原型写 PRD”“整合需求与交互决策”“修订 PRD”“生成产品基线/追踪矩阵”或评估产品变更影响时使用。标准完整 PRD 必须同时读取需求规格说明书和原型；局部修订可在明确范围内降级为草案。本 Skill 不负责原始需求分析、原型制作、开发详细设计、代码或工程发布。
---

# 需求规格与原型到 PRD

把已确认的业务需求和已验证的交互方案综合成当前版本的产品实现基线。PRD 不重复发明需求或界面，而是固定版本范围、优先级、跨文档决策、验收和交接口径。

## 必须遵循

1. 开始前读取 `references/production-pipeline-rules.md` 和 `references/artifact-output-rules.md`。
2. 标准完整 PRD 必须读取 `Baselined/Confirmed` 的需求规格说明书和 `Confirmed` 的原型及交互交接。
3. 保留上游 `GOAL/NEED/FR/BR/NFR/PFLOW/AC` 与 `PAGE/FLOW/CMP/INT/STATE` ID，不重新编号。
4. 原型拥有交互证据，不得覆盖业务范围、规则或 NFR；PRD 不得静默改写任何上游基线。
5. 冲突时先比较版本和已批准变更记录；没有明确优先级时，只阻塞受影响范围并退回对应 Owner。
6. 只在 AI 影响当前产品范围时写 AI 契约、评估、降级和人工接管。

## 作业流程

### 1. 审计输入基线

记录需求规格说明书和原型的文件名、版本、状态、适用范围、确认人、开放问题和输出目录。使用以下档位：

| 档位 | 输入 | 产物 |
|---|---|---|
| `P1 PRD 就绪审计` | 任一上游材料 | 缺口、冲突、影响和可继续范围 |
| `P2 范围 PRD` | 已确认的目标需求及相关原型范围 | 单功能、单模块或变更 PRD |
| `P3 完整 PRD` | 已基线需求规格 + 已确认原型 | 当前版本完整产品基线与追踪 |

缺少任一正式输入时，P1/P2 可以输出限定范围的 `Draft`；P3 不得标记为 `Baselined`。

### 2. 对齐需求与交互

1. 建立 `FR/AC → PAGE/FLOW/INT/STATE` 映射。
2. 对齐需求和原型的业务规则时，读取 `references/ontology.md` 的相关视角，逐条比对两份材料中的对象、动作、状态和拒绝结果。查找未被原型覆盖的需求、无需求来源的原型行为、规则或权限冲突、状态缺口和不可测试验收。
3. 将纯交互细化记录为原型证据；将业务范围、规则或验收变化退回 `my-requirements-specification` 修订和重新确认。
4. 记录已批准差异、变更来源、受影响 ID 和版本关系。

### 3. 编写 PRD

PRD 至少定义：

- 文档基线、产品目标、版本和成功指标；
- 目标用户、权限和发布范围；
- 功能优先级、业务规则、NFR 与产品流程引用；
- 页面、交互流程、状态和字段行为引用；
- 异常、边界、依赖、数据语义、埋点和发布约束；
- 可观察、可判定的验收标准；
- `需求规格 → 原型 → PRD` 追踪与变更记录。

PRD 对上游内容以引用和综合为主，避免复制形成第二套相互漂移的需求或交互定义。

长 PRD 先建立模块计划和上下文摘要，再按“文档基线、版本范围、需求与交互映射、核心功能模块、数据/指标/发布约束、验收覆盖与追踪”逐批生成。每批只加载相关上游片段与共享摘要，完成后按 manifest 合并；不得直接追加最终 PRD。

按需读取 `references/acceptance-testing.md`、`references/ai-prd-patterns.md`、`references/diagram-guide.md` 和 `references/mermaid-compatibility.md`。

### 4. 验证与基线

检查范围闭合、版本一致、术语一致、权限与状态一致、所有 Must 需求有交互处置、所有原型主行为有需求来源、验收可测试、ID 唯一且无悬空引用。

标记：

- `可基线`：两个上游输入均已确认且没有未处置冲突。
- `有条件基线`：冲突已有 Owner 和隔离范围，未受影响部分可使用。
- `不可基线`：范围、规则、权限、核心流程或验收仍冲突。

用户确认后设置 `Baselined`，并冻结所引用的需求规格和原型版本。

### 5. 交付

标准下一步是 `my-prd-to-dev-spec`，交接需求规格版本、原型版本、PRD 版本、适用 ID、开放问题、就绪状态和明确的开发规格范围。

## 默认交付文件

```text
03-prd.md
03-traceability-matrix.md
03-prd-open-questions.md
03-prd-confirmation.md
```

未指定目录时先运行 `scripts/prepare_artifact_workspace.py --root <项目根目录> --stage my-requirements-to-prd --version <版本>`，使用 `docs/03-产品PRD/`，过程文件放入其版本化 `shaping/`。不覆盖已有文件。长文档使用 `scripts/merge_markdown_parts.py` 合并。

## 资源导航

| 任务 | 资源 |
|---|---|
| 阶段门禁与来源权威 | `references/production-pipeline-rules.md` |
| 产物目录与分批生成 | `references/artifact-output-rules.md` |
| 验收覆盖 | `references/acceptance-testing.md` |
| AI 产品 PRD | `references/ai-prd-patterns.md` |
| 图表 | `references/diagram-guide.md`、`references/mermaid-compatibility.md` |
| 目录初始化 | `scripts/prepare_artifact_workspace.py` |
| Markdown 分片合并 | `scripts/merge_markdown_parts.py` |

## 能力边界

**可以完成：** PRD 就绪审计、需求与原型对齐、版本范围、优先级、产品决策、验收、变更影响和产品追踪。

**不能完成：** 原始需求分析；代替 Owner 批准冲突；制作原型；编写技术契约、代码、数据库脚本、部署或发布方案。


## v1.1.0 人机双层交付

- 跨需求与原型的综合流程读取 `references/diagram-review.md`，新增图表必须记录来源 ID、覆盖/排除范围、渲染证据和人工审阅状态。
- 业务规则、状态和验收综合读取 `references/business-logic-contract.md`，不得把 PRD 文字复制成第二套漂移的规则来源。
- 按 `references/structured-artifact-contract.md` 为 PRD 和追踪矩阵提供可选机器侧车文件，保留上游版本和稳定 ID。
- 长 PRD 按 `references/output-recovery.md` 生成摘要、模块和交接，截断或部分完成不得标记为 Baseline。
- 综合前核对真实项目资料、已有产品行为和已确认上游版本。文档冲突保留来源权威，不静默裁决。
- 使用 `scripts/validate_artifact_contract.py <artifact> --root <project-root>` 校验 PRD、追踪矩阵和图表引用。
## 自检

- [ ] 两个上游来源、版本、状态、范围和确认人明确。
- [ ] FR/AC 与 PAGE/FLOW/INT/STATE 映射完整。
- [ ] 没有静默覆盖需求规格或原型决策。
- [ ] P3 只在两个输入满足门禁时标记可基线。
- [ ] PRD、开放问题、变更记录和开发交接范围清楚。

## 跨岗位交接

交接时核对 PRD 中的规则、交互和验收引用是否对应已确认的上游版本。授权缺失或来源不一致时登记冲突、负责岗位与影响，跨版本批准重新核验。交接、续做或带版本评审按 `references/handoff.md` 确定范围和证据，按 `workflows/routes.json` 核对路线和正式输入。
