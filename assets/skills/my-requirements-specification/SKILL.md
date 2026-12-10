---
name: my-requirements-specification
description: 将原始想法、业务诉求、会议材料、研究、现有需求或变更请求，分析并拆解为可评审、可确认、可追踪、可验收的需求规格说明书。用户要求“需求分析”“需求澄清/拆解”“定义 MVP”“整理业务规则/非功能要求/验收标准”“输出需求规格说明书”或在制作原型前建立需求基线时使用。本 Skill 只负责需求规格，不制作原型、不编写 PRD 或开发规格，也不执行工程交付。
---

# 需求规格说明书

把不完整的需求输入收敛为原型设计可以依赖的产品需求基线。需求规格说明书负责定义“为什么做、为谁做、做什么、遵守什么规则以及如何判断满足”，不定义页面布局、交互方案或技术实现。

## 必须遵循

1. 开始前读取 `references/production-pipeline-rules.md`、`references/artifact-output-rules.md` 和 `references/requirements-specification-structure.md`。
2. 区分事实、用户决策、推断、假设和开放问题；未经确认的信息不得写成基线。
3. 使用并保留稳定 ID：`GOAL-{nn}`、`NEED-{nn}`、`FR-{nn}`、`BR-{nn}`、`NFR-{nn}`、`PFLOW-{nn}`、`AC-{nn}`、`OQ-{nn}`。
4. 产品级流程使用 `PFLOW`；`FLOW` 保留给交互原型。
5. 只阻塞受歧义影响的范围；不相关部分可以带假设继续。
6. 仅在 AI 影响产品范围时使用 `Traditional`、`AI-enhanced`、`AI-core` 分类。
7. 不在需求规格中设计页面、API、数据库、算法、代码、部署或发布方案。

## 作业流程

### 1. 建立输入与范围

读取原始需求、业务资料、研究、会议纪要、现有产品材料和变更记录，记录来源、版本、确认状态、目标用户、业务问题、目标范围、排除范围和输出目录。

缺少目标用户、核心问题、MVP 边界、关键规则、权限、合规或验收口径时，在完成受影响章节前提问。重要但可逆的问题每批最多三个；低风险细节采用合理默认值并记录。

### 2. 分析并拆解需求

1. 定义问题、目标用户、场景、痛点、期望进展和成功指标。
2. 按需使用 JTBD、功能原子化、候选方案比较和 MVP 取舍，不机械套用模板。这里只记录业务价值优先级和候选 MVP 边界；最终版本范围与发布优先级由 PRD 综合阶段拥有。
3. 将需求拆为 `NEED/FR/BR/NFR`，标明优先级、依赖、异常、边界和暂不纳入项。
4. 定义产品级 `PFLOW`、角色权限、关键状态和必要数据语义。梳理核心业务对象或规则时，读取 `references/ontology.md` 的相关视角，明确对象身份、关系基数、生命周期、操作主体和动作。简单改动只检查受影响的条款及其反例。
5. 根据适用的状态迁移、权限、事件和补偿，使用 EARS 或 Given-When-Then 编写可观察、可判定的 `AC`。
6. 建立 `GOAL → NEED/FR → PFLOW/BR/NFR → AC` 追踪。

按需读取 `references/requirement-decomposition.md`、`references/solution-feasibility.md`、`references/methodology.md`、`references/ai-requirements-patterns.md`、`references/acceptance-testing.md` 和图表规则。

### 3. 形成需求规格说明书

主文档必须包含：来源与状态、背景与目标、用户与场景、范围、功能需求、业务规则、非功能要求、产品流程、权限与状态、异常与边界、数据语义、验收标准、依赖与风险、开放问题和追踪关系。

技术可行性不明确时标记为假设或评审事项，不把技术偏好写成产品事实。候选方案分析可以作为决策证据，但不得代替最终需求定义。

### 4. 评审与确认

检查范围闭合、术语一致、ID 唯一、规则无冲突、流程和异常完整、NFR 可判断、验收可测试。标记：

- `可确认`：当前范围完整，没有未处置阻塞项。
- `有条件确认`：阻塞项已有 Owner 和隔离范围，其他部分可确认。
- `不可确认`：目标、范围、关键规则或核心验收仍有冲突。

用户确认后将状态设为 `Confirmed`；作为下游正式输入时设为 `Baselined`。未确认内容保持 `Draft` 或 `In Review`。

### 5. 交付与交接

交付需求规格说明书及必要的开放问题、确认记录和追踪矩阵。标准下一步是 `my-interactive-prototyping`。交接只传来源版本、适用 ID、假设、开放问题、就绪状态和明确的原型目标。

原型验证发现产品定义问题时，修订本规格并重新确认；原型不得静默覆盖需求基线。

长规格先在版本化 `shaping/` 目录建立模块计划和上下文摘要，再按“元数据与目标、用户与范围、需求与规则、流程与状态、验收与追踪”分片生成，最后使用 manifest 校验并合并。不要直接追加最终文件。

## 默认交付文件

```text
01-requirements-specification.md
01-requirements-open-questions.md
01-requirements-confirmation.md
01-requirements-traceability.md
```

按复杂度选择文件，不强制全部生成。未指定目录时先运行 `scripts/prepare_artifact_workspace.py --root <项目根目录> --stage my-requirements-specification --version <版本>`，使用 `docs/01-需求规格说明书/`，过程文件放入其版本化 `shaping/`。不覆盖已有文件，使用版本号或时间戳保留历史。

## 能力边界

**可以完成：** 需求发现、JTBD、MVP、需求拆解、业务规则、NFR、产品流程、验收、风险、变更影响和需求追踪。

**不能完成：** 代替业务负责人批准目标或范围；制作原型；编写 PRD、开发详细设计或生产代码；执行数据库、部署或发布操作。

## 资源导航

| 任务 | 资源 |
|---|---|
| 规格结构 | `references/requirements-specification-structure.md` |
| 需求拆解 | `references/requirement-decomposition.md` |
| 方案与可行性 | `references/solution-feasibility.md` |
| 方法论 | `references/methodology.md` |
| AI 产品需求 | `references/ai-requirements-patterns.md` |
| 验收 | `references/acceptance-testing.md` |
| 图表 | `references/diagram-guide.md`、`references/mermaid-compatibility.md` |
| 产物目录与分批生成 | `references/artifact-output-rules.md` |
| 目录初始化 | `scripts/prepare_artifact_workspace.py` |
| Markdown 分片合并 | `scripts/merge_markdown_parts.py` |


## v1.1.0 人机双层交付

- 复杂流程、状态、角色交接或业务逻辑读取 `references/diagram-review.md` 和 `references/business-logic-contract.md`。
- 交付图表时同时记录 Mermaid 源码、`DIAGRAM-{nn}`、来源 ID、渲染证据、机器校验和人工审阅状态。
- 复杂或跨阶段产物按 `references/structured-artifact-contract.md` 提供 `.meta.yaml` 或 `.manifest.json` 侧车文件。
- 长输出按 `references/output-recovery.md` 先摘要后分片，工具不可用时记录降级路径。
- 开始前核对项目真实资料、已有规则、入口和可复用能力。需求事实、用户决策、推断和假设分开记录。
- 使用 `scripts/validate_artifact_contract.py <artifact> --root <project-root>` 做可重复校验，并报告未执行或不可用的检查。
## 自检

- [ ] 来源、版本、范围、状态、假设和完成信号明确。
- [ ] GOAL/NEED/FR/BR/NFR/PFLOW/AC/OQ 稳定、唯一且可追踪。
- [ ] 需求规格没有混入页面设计或技术实现。
- [ ] 事实、决策、推断、假设和开放问题已区分。
- [ ] 确认状态和可安全交给原型的范围清楚。

## 跨岗位交接

交接时核对受影响业务规则、验收条件和反例的引用是否对应当前需求版本，记录待确认项。交接、续做或带版本评审按 `references/handoff.md` 确定范围和证据，按 `workflows/routes.json` 核对路线和正式输入。
