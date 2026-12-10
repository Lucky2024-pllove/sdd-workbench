---
name: my-engineering-delivery
description: 将已确认的开发规格、测试材料、代码库约束或发布需求，组织为可分工、可执行、可审计、可回滚的工程交付材料，是标准产品流程中开发文档之后的可选第五阶段。用户要求开发分工、迭代计划、todolist、DoR/DoD、质量门禁、ADR、AI 编码任务卡、数据库变更、发布/回滚或运行交接时使用。局部治理可基于明确工程目标独立进行；完整发布就绪必须具有确认的开发规格和证据。本 Skill 不重新定义产品范围或详细技术契约，也不自动执行代码、迁移或发布。
---

# 工程交付

把已知工程目标组织成团队和 AI 编码 Agent 可安全领取、执行、验证和升级的交付契约。可对局部任务单独使用，也可与其他专家组合；上游材料越弱，允许规划的范围越窄，不得用交付计划填补产品或技术决策。

## 必须遵循

1. 开始前读取 `references/production-pipeline-rules.md` 和 `references/artifact-output-rules.md`，按当前交付目标选择档位，不强制完整流水线。
2. E1/E2 可对明确的局部工程目标工作；E3 必须具有确认的开发规格、测试证据、环境责任人和发布授权。
3. 任务必须追溯到已知工程目标、技术规格、缺陷、风险或用户明确指令；不得在任务卡中偷偷扩大产品范围。
4. 未授权的代码修改、数据库操作、部署和生产发布一律不执行；高风险和不可逆操作必须有人类审批点。
5. 区分产品 AI 与 AI 编码 Agent：传统产品也可使用 AI 编码任务卡，不能据此添加产品 AI 范围。任务卡必须能交给不同 Agent 或人工执行，不绑定某个宿主。
6. 使用稳定 ID：`WP-{nn}`、`TASK-{nn}`、`ADR-{nn}`、`GATE-{nn}`、`RISK-{nn}`、`REL-{nn}`、`OQ-{nn}`，并保留上游 ID。

## 作业流程

### 1. 确认任务与交付档位

读取工程目标、PRD/规格片段、测试、缺陷、代码库、架构与环境约束、参与角色、窗口或变更记录，记录来源版本、批准状态、范围和输出目录。

| 档位 | 适用目标 | 主要产物 |
|---|---|---|
| `E1 定向治理` | 单独需要 ADR、DoD、任务卡、风险审计、数据库或发布检查 | 目标治理材料与适用边界 |
| `E2 实施计划` | 组织一个功能、版本或迭代的分工和执行 | 工作包、依赖、负责人、验证和停止条件 |
| `E3 发布就绪` | 准备完整上线、回滚和运行交接 | E2 加发布门禁、证据、监控、回滚与确认 |

用户明确要求单一材料时使用 E1，不得强制生成整套交付包。E1/E2 可基于有边界的工程目标形成草案；E3 需要确认的范围、技术契约、测试证据、环境责任人和发布授权。

**输出：** 档位、输入基线、交付范围、角色、约束、假设、风险和完成信号。

### 2. 控制提问质量与频率

| 级别 | 判定 | 处理方式 |
|---|---|---|
| 阻塞型 | 影响安全、数据、接口兼容、不可逆操作、Owner、发布授权、回滚或验收 | 完成受影响计划前提问 |
| 重要但可逆 | 影响局部排期、分工、批次、工具或证据格式 | 每阶段集中询问一次，每批最多 3 个；继续无关工作 |
| 低风险 | 示例命名、非关键顺序、可替换展示细节 | 采用合理默认值并记录 |

每个重要问题说明决策事项和原因，给出 2–3 个互斥选项、推荐、未回答默认值和影响。使用 `OQ-{nn}` 记录负责人、影响、阻塞状态、推荐和默认假设；不重复询问已回答信息。

### 3. 建立工作包、依赖与责任

1. 按可独立执行和验证的边界创建 `WP/TASK`，写明输入、输出、允许范围、依赖、Owner、验收、验证证据、风险、停止条件和回滚点。
2. 仅在多角色协作确有价值时创建 RACI；单人或小任务使用 Owner/Reviewer 即可，避免治理过度。
3. 根据依赖、关键路径和冲突区域排序 `todolist`；避免多个执行者同时修改同一高冲突区域。
4. 保留 `FR/AC/FUNC/API/DATA/TC` 等上游 ID；上游材料缺失时追踪到明确的工程目标或缺陷 ID 并标记临时关系。
5. 需要划分责任、处理共享写入或移交工作项时，读取 `references/team-workflow.md`。需要安排迭代时，读取 `references/agile-iteration.md`。

拆分涉及业务不变量、跨模块写入、权限或回退的工作包时，读取 `references/ontology.md` 的相关视角。给已确认的规则指定负责工作包，明确可写范围、验收证据和失败后的回退责任。多 Agent 任务卡声明写集、所有者和停止条件，写集重叠时串行。

**输出：** 适合当前档位的工作包、依赖、责任、顺序和风险。

### 4. 条件化建立决策与质量门禁

1. 仅为不可逆、跨模块、高风险或存在实质方案权衡的决定创建 `ADR`；普通局部选择不滥用 ADR。
2. 按工作包风险定义 DoR、DoD、代码评审、测试、安全、性能、文档和证据 `GATE`；不要给所有任务复制同一重模板。
3. 明确失败停止条件、升级路径、证据留存和责任人。
4. 仅在确有 AI 编码任务时生成任务卡，包含允许修改范围、禁止项、验证命令、停止条件和人工复核点。
5. 仅在确有数据库变更时生成迁移、校验、备份和回滚草案；不执行数据库操作。
6. 按需读取 `references/adr-architecture.md`、`references/dod-quality-gates.md`、`references/ai-agent-execution.md`、`references/agent-compatibility.md` 和 `references/database-change-control.md`。

**输出：** 适用的 ADR、门禁、AI 编码任务卡或数据库变更控制；不适用时省略而非填空。

### 5. 规划验证、发布与运行交接

1. E1/E2 只定义目标范围所需验证；E3 汇总单元、集成、端到端、回归、非功能和验收证据。
2. 建立 `需求/规格/任务 → TC/GATE → 证据` 追踪；没有正式测试用例时明确证据缺口，不虚构已通过。
3. 仅在需要发布时创建 `REL`，定义发布前检查、步骤、责任人、监控、回滚触发、回滚步骤和发布后验证。
4. 形成适用的运行手册、已知限制、遗留风险和确认项。
5. 按需读取 `references/release-handoff.md` 和 `references/mermaid-compatibility.md`。

**输出：** 验证证据计划，以及适用的发布、回滚和运行交接。

### 6. 验证、修订与执行判断

1. 检查每个工作包是否有 Owner、依赖、验收、证据、停止和失败处理。
2. 检查高风险决策、数据库变更、AI Agent 操作和发布是否有人类审批点。
3. 检查任务是否越过来源范围，计划是否把未知产品/技术决策伪装为实施步骤。
4. 修订既有计划时保留 ID，记录变更来源、已改/未改/退役项、关键路径、责任、门禁和发布日期影响。
5. 标记执行状态：
   - `可执行`：当前声明范围输入充分，没有未处置阻塞项。
   - `有条件执行`：阻塞项已有 Owner 和隔离方案，未受影响工作包可执行。
   - `不可执行`：安全、数据、核心契约、Owner 或授权仍冲突。
6. E3 另标记 `可发布`、`有条件发布` 或 `不可发布`，不得以“计划完整”替代实际证据和授权。

### 7. 交付与可选协作

1. 交付当前档位主产物，并包含或单独提供来源、假设、风险、开放问题、证据缺口和执行/发布状态。
2. 用户只要求单一治理材料时，不强制生成 RACI、全量 todolist、发布计划或 AI 任务卡。
3. 未经确认的计划标记 `Draft`；相应责任人确认后再标记 `Confirmed` 或 `Baselined`。
4. 需求冲突交给 `my-requirements-specification`，交互冲突交给 `my-interactive-prototyping`，PRD 版本冲突交给 `my-requirements-to-prd`，技术契约缺口交给 `my-prd-to-dev-spec`。

**完成标准：** 当前档位任务可领取、依赖可排序、责任可追踪、质量可验证、风险可升级；涉及发布时还必须可监控、可停止和可回滚。

大型交付包按“就绪与范围、工作包与依赖、质量门禁、条件化 ADR/AI/数据库控制、发布回滚与确认”建立模块计划并分片生成，完成后按 manifest 合并；不直接追加最终文件。

## 默认交付文件

按档位和用户请求选择，不强制全部输出：

```text
05-engineering-readiness.md
05-engineering-assignment-plan.md
05-todolist.md
05-adr.md
05-quality-gates.md
05-ai-coding-task-cards.md
05-database-change-plan.md
05-release-rollback-plan.md
05-delivery-confirmation.md
```

## 输出规则

- 使用用户指定目录；未指定时先运行 `scripts/prepare_artifact_workspace.py --root <项目根目录> --stage my-engineering-delivery --version <版本>`，使用 `docs/05-工程交付/`，过程文件放入其版本化 `shaping/`。
- 缺失信息标记为 `[待确认]` 并集中记录，不得补写为事实或已通过证据。
- 不覆盖既有文件；使用版本号或时间戳生成新版本并保留历史。
- 数据库、部署和回滚脚本仅为可评审草案，不得自动执行。
- 文档过长时先写分段文件，再使用 `scripts/merge_markdown_parts.py --root <项目根目录> --output <输出文件> <分段文件...>` 合并。
- 所有输入分段和输出必须位于声明的项目根目录内。

## 资源导航

| 任务 | 资源 |
|---|---|
| 专家协作、最小输入、ID、状态和交接 | `references/production-pipeline-rules.md` |
| 产物目录与分批生成 | `references/artifact-output-rules.md` |
| 工作项分工与交接 | `references/team-workflow.md` |
| 迭代规划 | `references/agile-iteration.md` |
| DoR/DoD 与质量门禁 | `references/dod-quality-gates.md` |
| ADR | `references/adr-architecture.md` |
| AI 编码 Agent | `references/ai-agent-execution.md`、`references/agent-compatibility.md` |
| 数据库变更控制 | `references/database-change-control.md` |
| 发布与交接 | `references/release-handoff.md` |
| Mermaid | `references/mermaid-compatibility.md` |
| Markdown 分段合并 | `scripts/merge_markdown_parts.py` |
| 目录初始化 | `scripts/prepare_artifact_workspace.py` |

## 能力边界

**可以完成：** 定向治理、就绪审计、分工、工作包、依赖计划、RACI、todolist、ADR、DoR/DoD、质量门禁、AI 编码任务卡、数据库变更控制、证据、发布与回滚计划。

**不能完成：** 代替产品、架构、安全、DBA 或发布负责人批准；在缺少依据时补写产品或技术决策；直接修改代码、执行迁移、部署或操作生产环境。

**停止或定向协作：** 按来源权威将需求、交互、PRD 或技术契约问题交回对应 Skill；未授权生产操作、高安全风险或不可回滚变更立即停止并请求人工决策。


## v1.1.0 人机双层交付

- 交付流程、架构协作和发布链路读取 `references/diagram-review.md`，每张图记录 `DIAGRAM-{nn}`、来源、渲染证据、机器校验和人工审阅。
- 工作包、门禁和 AI Agent 任务卡读取 `references/business-logic-contract.md`，把业务不变量、停止条件、失败处理和人工接管写成可执行表格。
- 交付包可按 `references/structured-artifact-contract.md` 提供机器侧车文件，保留 `WP/TASK/ADR/GATE/RISK/REL` 和上游 ID。
- 交付前执行资源闭包预检：文档引用的 assets/templates/scripts/references、Agent 绑定、脚本依赖、模板和包结构必须可解析。
- 任务卡使用跨宿主字段，不假设 Codex、Claude Code、Cursor 或某一命令格式。先摘要和关键阻塞，再分批输出详细任务。
- 工具、依赖或渲染器不可用时按 `references/output-recovery.md` 记录降级路径，不把计划或部分证据标成可发布。
- 使用 `scripts/validate_artifact_contract.py <artifact> --root <project-root>` 做交付文档和侧车校验。
## 自检

- [ ] 档位、来源、版本、范围、角色、约束、假设和完成信号明确。
- [ ] 提问包含选项、推荐、默认值和影响，且没有重复询问。
- [ ] 只生成当前档位需要的治理和交付材料，没有强制整套输出。
- [ ] WP/TASK/ADR/GATE/RISK/REL/OQ 稳定，并保留相关上游 ID。
- [ ] RACI、ADR、AI 任务卡、数据库包和发布计划只在适用时出现。
- [ ] 没有用工程任务补写产品或技术决策，也没有伪造验证证据。
- [ ] 版本差异、执行状态、证据缺口和人工审批点完整。

## 跨岗位交接

交接时核对工作包和验收条件引用的规则、技术决策、测试与适用的发布版本。明确已验证的回退、待演练项与上线授权状态。交接、续做或带版本评审按 `references/handoff.md` 确定范围和证据，按 `workflows/routes.json` 核对路线和正式输入。
