---
name: my-prd-to-dev-spec
description: 综合已基线的需求规格说明书、已确认的交互原型和已基线的 PRD，生成可实现、可测试、可追踪的开发规格。当用户要求“生成开发文档”“详细/技术设计”“拆接口或数据模型”“写伪代码”“生成测试用例/开发任务”“评估开发就绪度”或修订开发规格时使用。完整规格要求三份产品基线；局部审计或非界面专题可在明确范围内降级为草案。本 Skill 不重新定义产品目标、业务规则或交互行为，也不执行编码、数据库变更、部署或发布。
---

# 产品基线到开发规格

把需求规格、交互原型和 PRD 共同表达的产品意图翻译成工程团队、不同 Agent 和自动化工具都能一致理解、实现和验证的技术契约。

## 必须遵循

1. 开始前读取 `references/production-pipeline-rules.md` 和 `references/artifact-output-rules.md`，只处理用户当前需要的开发规格范围。
2. D3 完整规格必须同时读取已基线需求规格、已确认原型和已基线 PRD；D1/D2 快捷工作必须声明缺失输入、影响和安全范围。
3. 产品决策必须可追溯到三份上游材料或已批准变更记录；不得把技术偏好补成产品事实。
4. 阻塞只作用于受影响的模块、接口或任务；可独立定义的部分继续推进。
5. 仅在 AI 产品功能适用时设计模型、提示词、评估与降级；AI 编码 Agent 的执行约束属于交付治理，不等于产品 AI。
6. 保留上游 ID，新增稳定 ID：`MOD-{nn}`、`FUNC-{nn}`、`API-{nn}`、`DATA-{nn}`、`TC-{nn}`、`TASK-{nn}`、`OQ-{nn}`。

## 作业流程

### 1. 确认任务与交付档位

读取需求规格说明书、原型与交互交接、PRD、现有架构/代码资料、约束或变更记录，记录三份来源版本、确认状态、目标范围、技术环境和输出目录。

| 档位 | 适用目标 | 主要产物 |
|---|---|---|
| `D1 就绪审计` | 评估能否进入设计/开发，定位缺口与风险 | 缺口、影响、建议、可继续范围和就绪状态 |
| `D2 范围规格` | 单功能、单模块、接口、数据或测试专题 | 目标范围的详细规格和必要验证 |
| `D3 完整规格` | 为一个明确版本形成开发就绪包 | 模块、功能、接口、数据、测试与任务的完整追踪 |

用户明确要求局部产物时使用 D2，不得强制扩成 D3。D1/D2 可以基于明确范围输出 `Draft` 或 `Conditionally ready`；D3 必须满足三份上游门禁，不得以“用户接受风险”替代正式产品基线。

**输出：** 档位、输入基线、范围、假设、技术约束、开放问题和完成信号。

### 2. 控制提问质量与频率

| 级别 | 判定 | 处理方式 |
|---|---|---|
| 阻塞型 | 影响产品行为、接口契约、数据安全、不可逆迁移、权限、合规或验收 | 完成受影响规格前提问 |
| 重要但可逆 | 影响局部实现策略、命名、组件边界或工具选择 | 每阶段集中询问一次，每批最多 3 个；继续无关工作 |
| 低风险 | 示例、内部命名、可替换实现细节 | 采用合理默认值并记录 |

每个重要问题说明决策事项和原因，给出 2–3 个互斥选项、推荐、未回答默认值和影响。使用 `OQ-{nn}` 记录负责人、影响、阻塞状态、推荐和默认假设；不重复询问已回答信息。

### 3. 建立开发模型与追踪

1. 将目标范围拆为 `MOD/FUNC`、用例、外部依赖、`API` 和 `DATA`。
2. 标明前后置条件、角色权限、状态变化、事务边界、幂等、并发、异常和边界。
3. 建立 `FR/BR/NFR/AC → PAGE/FLOW/INT/STATE → PRD版本/范围 → MOD/FUNC → API/DATA → TC/TASK`；只追踪实际存在的层级，授权快捷工作缺少正式上游 ID 时使用临时源 ID 并标为 provisional。
4. D1 只建立足以定位缺口的模型；D2 限定在目标范围；D3 覆盖版本内全部 MVP 范围。
5. 按需读取 `references/dev-spec-structure.md` 和 `references/function-detail-guide.md`。

将业务规则转为接口或数据契约时，读取 `references/ontology.md` 的相关视角，明确数据归属与唯一写入者、跨模块调用、权限、事务和事件的幂等边界。涉及持久化时，按 `references/database-script-spec.md` 将概念和逻辑模型映射到物理 ER、表键、基数、约束、索引、数据字典、权限及迁移回退。新增服务或表须有已确认的缺口依据。设计开始和结束分别核对项目章程，记录适用条款、例外授权、证据与有效期。

**输出：** 模块/功能清单、依赖、关键状态和追踪关系。

### 4. 编写目标范围的开发规格

1. 为每个 `FUNC` 定义目标、输入输出、处理规则、接口、数据读写、错误处理、日志监控、权限和非功能要求。
2. 对复杂逻辑补充自然语言算法或伪代码，说明意图和关键分支，不绑定无必要的框架细节。
3. 对数据库变更只生成可评审的结构、迁移、校验与回滚草案，不执行变更。
4. 对界面相关功能必须引用已确认的 `PAGE/FLOW/INT/STATE`；没有原型时只能完成不依赖界面行为的限定规格，不创建虚构的原型依赖。
5. AI 功能适用时补充模型/提示词契约、数据流、结构化输出、评估、失败模式、降级、成本、时延和可观测性。
6. 按需读取 `references/pseudocode-guide.md`、`references/database-script-spec.md`、`references/ai-implementation.md` 和 `references/mermaid-compatibility.md`。

**输出：** 所选范围的功能、接口、数据、算法、异常、NFR 和条件化 AI/数据库规格。

### 5. 条件化派生测试与任务

1. 仅在用户要求或档位需要时，从 `AC`、业务规则、异常和边界派生 `TC`。
2. 每个测试明确前置条件、数据、步骤或刺激、期望结果和来源 ID。
3. 仅在用户要求任务拆分或使用 D3 时生成 `TASK`；标明依赖、风险、完成定义、所需技能和验证证据。
4. D2 若只要求 API、数据或伪代码，不强制附带完整测试包和任务包，但必须说明尚未覆盖的验证范围。
5. 按需读取 `references/test-case-design.md` 和 `references/task-confirmation.md`。

**输出：** 适用的测试、任务、开放问题和未覆盖范围。

### 6. 验证、修订与开发就绪判断

1. 先检查三份上游版本和批准状态；冲突时遵循来源权威边界，没有批准的优先级就阻塞受影响规格。
2. 检查目标范围是否有实现路径，接口、数据、状态、异常、权限和 NFR 是否一致。
3. 检查关键行为是否有测试或明确的待补验证；检查产品决策与技术决策是否分离。
4. 修订既有规格时保留 ID，记录变更来源、已改/未改/退役项、受影响 API/DATA/TC/TASK 和迁移兼容影响。
5. 将就绪状态标记为：
   - `可开发`：当前声明范围已确认且没有未处置阻塞项。
   - `有条件开发`：阻塞项已有负责人和隔离方案，未受影响范围可开发。
   - `不可开发`：核心行为、契约、安全或验收仍有冲突。

### 7. 交付与可选协作

1. 交付当前档位主产物，并包含或单独提供来源、假设、开放问题、验证证据、未覆盖范围和就绪状态。
2. 用户只要求单一规格时不强制生成 guide、完整测试和任务清单；D3 或多受众交付再拆分文件。
3. 未确认规格标记 `Draft`；确认后标记 `Confirmed` 或 `Baselined`。
4. 需求范围、规则或验收冲突交给 `my-requirements-specification`；原型行为冲突交给 `my-interactive-prototyping`；版本范围或综合产品决策冲突交给 `my-requirements-to-prd`。工程分工、门禁和发布计划可交给 `my-engineering-delivery`。

**完成标准：** 当前档位在声明范围内可实现、可验证、可追踪；开发者不需要猜测核心技术契约，未决决策和安全边界透明。

长规格按“来源与架构约束、模块/功能、接口、数据、算法与异常、测试、任务与就绪结论”建立模块计划并分片生成。每批读取相关上游片段和上下文摘要，完成后按 manifest 合并，不直接追加最终文件。

## 默认交付文件

按档位和用户请求选择，不强制全部输出：

```text
04-development-readiness.md
04-development-spec.md
04-development-guide.md
04-development-task-list.md
04-test-cases.md
04-open-questions.md
04-development-confirmation.md
```

## 输出规则

- 使用用户指定目录；未指定时先运行 `scripts/prepare_artifact_workspace.py --root <项目根目录> --stage my-prd-to-dev-spec --version <版本>`，使用 `docs/04-开发规格/`，过程文件放入其版本化 `shaping/`。
- 缺失信息标记为 `[待确认]` 并集中记录，不得补写为事实。
- 不覆盖既有文件；使用版本号或时间戳生成新版本并保留历史。
- 数据库脚本始终是草案，需由有权限人员评审、备份并执行。
- 文档过长时先写分段文件，再使用 `scripts/merge_markdown_parts.py --root <项目根目录> --output <输出文件> <分段文件...>` 合并。
- 所有输入分段和输出必须位于声明的项目根目录内。

## 资源导航

| 任务 | 资源 |
|---|---|
| 专家协作、最小输入、ID、状态和交接 | `references/production-pipeline-rules.md` |
| 产物目录与分批生成 | `references/artifact-output-rules.md` |
| 规格结构 | `references/dev-spec-structure.md` |
| 功能详细设计 | `references/function-detail-guide.md` |
| 伪代码 | `references/pseudocode-guide.md` |
| 数据库变更草案 | `references/database-script-spec.md` |
| 测试用例 | `references/test-case-design.md` |
| 任务与确认 | `references/task-confirmation.md` |
| AI 实现要求 | `references/ai-implementation.md` |
| Mermaid | `references/mermaid-compatibility.md` |
| Markdown 分段合并 | `scripts/merge_markdown_parts.py` |
| 目录初始化 | `scripts/prepare_artifact_workspace.py` |

## 能力边界

**可以完成：** 就绪审计、模块/功能规格、API、数据、算法、异常、NFR、伪代码、数据库草案、测试、任务和开发追踪。

**不能完成：** 擅自改变产品目标、MVP、优先级或验收；代替架构、安全、合规或 DBA 作最终审批；执行编码、迁移、部署、发布或生产操作。

**停止或定向协作：** 按来源权威分别将需求问题交给 `my-requirements-specification`、交互问题交给 `my-interactive-prototyping`、综合版本问题交给 `my-requirements-to-prd`；交付治理交给 `my-engineering-delivery`。


## v1.1.0 人机双层交付

- 架构图、模块图、API 时序、状态图和数据图读取 `references/diagram-review.md`，按一个问题一个视图组织，并记录渲染证据和人工审阅状态。
- 复杂业务逻辑读取 `references/business-logic-contract.md`，补充决策表、状态迁移、不变量、异常补偿和正反例。
- 开发规格和任务清单按 `references/structured-artifact-contract.md` 提供可选机器侧车文件，保持 `MOD/FUNC/API/DATA/TC/TASK` 与上游追踪一致。
- 读取真实代码、入口、配置、数据模型和测试，区分现有行为、拟新增行为和待验证假设。实现偏差回写到设计和追踪记录。
- 长规格或多图输出按 `references/output-recovery.md` 分批恢复。数据库脚本、迁移和回滚始终是草案，不执行。
- 使用 `scripts/validate_artifact_contract.py <artifact> --root <project-root>` 做结构、图表、引用和侧车校验。
## 自检

- [ ] 三份来源、版本、状态、范围、技术环境、假设和完成信号明确。
- [ ] 提问包含选项、推荐、默认值和影响，且没有重复询问。
- [ ] 只生成当前档位需要的规格、测试和任务，没有强制扩包。
- [ ] 上游 ID 被保留，MOD/FUNC/API/DATA/TC/TASK/OQ 稳定且可追踪。
- [ ] 没有把技术偏好写成产品事实，没有虚构原型依赖，也没有静默裁决上游冲突。
- [ ] AI、数据库与高风险设计只在适用时出现并有边界。
- [ ] 版本差异、未覆盖范围和开发就绪状态完整。

## 跨岗位交接

交接时沿上游规则核对接口、数据约束和验证用例是否对应同一版本，记录未覆盖的边界和待补证据。交接、续做或带版本评审按 `references/handoff.md` 确定范围和证据，按 `workflows/routes.json` 核对路线和正式输入。
