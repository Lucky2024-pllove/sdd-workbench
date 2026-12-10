# 单包安装、开发与行为验证

公开候选版本包含十个独立包。项目可用 CLI 选装，也可解开一个 ZIP，把里面的同名目录交给宿主的 Skill 发现机制。打开该包自己的 SKILL.md 即可按输入开始。配套资源相对这个文件解析。在线项目按授权交付当前任务材料，安装宿主文件须在客户端机器执行。

`assets/skills/<Skill 名>` 是各岗位的源文件目录。构建器按 `assets/catalog.json` 把这部分文件与 `assets/shared/` 的共用方法、脚本和工作流组装成完整包。手工接入 Codex、Cursor 等宿主时，从发行 ZIP 解压整个 Skill 目录。若副本已有 `references/`，还需核对其中是否有 `handoff.md` 和 `ontology.md`，并检查 `scripts/check_stage_inputs.py`、`workflows/routes.json` 以及 `provenance.json` 中列出的文件摘要。

工作台和 `sdd list` 按完整流程中第一次使用的先后顺序展示。每个 Skill 只列一次。产物评审会贯穿多个阶段，测试从开发前的计划开始。

## 各 Skill 如何应用领域本体

十个 Skill 的中文入口均引用[领域本体方法](../assets/shared/references/ontology.md)。每个独立 ZIP 都在 `references/ontology.md` 内提供同一份方法。按任务选用对象、行为、规则、场景与流程、主体、领域事件、异常与补偿、业务状态机、安全与权限九个视角。

在 `SKILL.md` 中搜索 `references/ontology.md` 可找到各岗位的适用条件和读取时机。需求拆解、交互建模、PRD 对齐、开发建模与测试验收都在各自的主步骤中按需使用。交接时复核规则、版本与证据是否一致。分析结果写入对应产物的规则、状态、设计约束或用例中。

| 入口 | 可独立交付 | 领域本体的用法 |
|---|---|---|
| [my-project-init](../assets/skills/my-project-init/SKILL.md) | 读取根约束、三个包内模板及参数，交付候选与差异。已有项目原文保留 | 找出核心对象的所有者，明确各模块的写入边界和依赖方向 |
| [my-requirements-specification](../assets/skills/my-requirements-specification/SKILL.md) | 从访谈、变更或外部材料确定目标、规则及 AC | 梳理对象身份、关系基数和生命周期，从权限、状态迁移、事件和补偿推导验收条件 |
| [my-review-artifact](../assets/skills/my-review-artifact/SKILL.md) | 在需求、原型、PRD、架构、数据、测试和交付阶段复核产物 | 沿交互、技术、数据和测试追踪同一条规则，用反例检查校验能否被绕过 |
| [my-interactive-prototyping](../assets/skills/my-interactive-prototyping/SKILL.md) | 原始需求做探索草案，已确认需求可做正式原型，L3 另验高保真门槛 | 将角色、操作前提和前后状态映射到页面，设计拒绝提示和恢复路径 |
| [my-requirements-to-prd](../assets/skills/my-requirements-to-prd/SKILL.md) | P1 审计、P2 限定 PRD、P3 正式产品基线 | 核对需求与原型中的对象、动作、状态和拒绝结果，记录版本或授权冲突 |
| [my-prd-to-dev-spec](../assets/skills/my-prd-to-dev-spec/SKILL.md) | D1 审计、D2 专题、D3 含三份上游门禁的完整开发规格 | 将对象关系映射到 ER 图、键和约束，明确唯一写入者、事务和事件幂等边界 |
| [my-test-acceptance](../assets/skills/my-test-acceptance/SKILL.md) | 开发前测试计划、用例、运行、缺陷、回归与验收汇总 | 从规则推导边界、越权、非法状态迁移、并发、数据一致性和补偿用例 |
| [my-engineering-delivery](../assets/skills/my-engineering-delivery/SKILL.md) | E1 定向治理、E2 实施计划、E3 有证据和授权的发布就绪判断 | 将业务不变量分配给工作包，明确各 Agent 可写范围、停止条件和回退安排 |
| [my-implement-code](../assets/skills/my-implement-code/SKILL.md) | 在允许范围从修复或需求实施、自测并交接 | 在所属模块的写入入口落实规则，验证并发与重试下的原子性和副作用次数 |
| [my-review-code](../assets/skills/my-review-code/SKILL.md) | 按真实调用路径给出可复验的代码审查结论 | 从业务规则追到实际调用链、数据归属、跨模块写入、约束与回归测试 |

## 项目工作流程图

团队成员可从工作台「Skill 下载」或流程图中展开的 Skill 名称进入下载目录。选择客户端可查看 ZIP 的导入或解压位置、验证方法和版本交接步骤。

在「Skill 下载」可按名称、用途或流程阶段搜索。点击「查看详情」并切换适用阶段，可核对该阶段的输入和预期交付，再下载同一个独立 ZIP。

在工作台顶部打开「流程指南」，选择轻量、标准或完整模式。展开阶段可以查看输入、交付要求和推荐 Skill。本地点击名称可定位到安装目录，已有勾选会保留。团队成员在各自的开发电脑上安装。切到「使用说明」可查看初始化、调用示例、提交评审和归档方法。

![从需求到归档的完整研发流程，含评审退回和缺陷修复](diagrams/workflow.svg)

已有 PRD 时，可以直接打开「技术及数据设计评审」核对输入。只有 PRD 时先做限定范围的技术草案。已有明确缺陷时可走轻量流程。涉及权限、并发不变量或跨模块写入等高风险变更时使用完整流程。

阶段名与路线顺序由 `assets/shared/workflows/routes.json` 提供，阶段说明与目录标题在 `src/my_ai_project_spec/guide.json`。调整流程时同时核对每个阶段的输入、交付要求与适用 Skill，运行 `python -m pytest tests/test_skills.py` 校验目录顺序和覆盖范围。

## 团队交接与评审

以验证码登录需求为例，负责人分配工作项，开发者用 `my-requirements-specification` 形成需求规格。每次提交都引用确切版本和内容摘要，评审人可从工作项打开同一份文档。

新建工作项时可按已有材料选择起点，例如已有 PRD 时推荐从技术设计接续。勾选高风险变更后使用完整路线。创建时保存建议路线与阶段，工作项详情可查看待核对的输入、预期交付和对应 Skill，并根据实际状态和权限提示下一步。阶段建议供接手人核对，推进流程仍以实际工作项、评审和验收证据为准。

可在创建工作项时填写「待补输入」，在待处理或进行中由负责人或受领人更新。这个字段记录团队确认的材料缺口，补齐后可清空。工作项详情内可打开对应 Skill，返回时保留本次还未提交的交接证据和评审意见。

![负责人、开发者、本机 Agent 与评审人通过工作台交接产物](diagrams/handoff.svg)

工作项通过和产物确认分别记录。归档时，负责人选择含该版本完整引用的已完成工作项，核对上游有效版本及评审权限。修订后，评审人重新核对新版本。[查看登录示例](../examples/README.md#在工作台查看验证码登录的-skill-产物)

## 独立复现

在本工程根执行下列命令。第一条从源清单生成包，第二条只比较预期文件与 ZIP 字节。Python 3.11+ 可完成构建。旧 YAML 侧车的验证额外需要 PyYAML；JSON 路径仅使用标准库。

```sh
python -B -X utf8 tools/build_skills.py
python -B -X utf8 tools/build_skills.py --check
python -B -X utf8 assets/evals/legacy_regression.py
python -m pytest tests/test_skills.py
```

例如，在同一可信工作区准备一个空 JSON 对象作为 inputs.json，从解压出的 my-prd-to-dev-spec 包运行 `python scripts/check_stage_inputs.py D3 inputs.json`。输出缺失的需求、原型、PRD 记录，返回 1。P2/P3/D3/E3 的确切状态要求见包内 workflows/routes.json。每份输入记录含 status、version、scope、source、evidence；当材料齐全时返回 0，表示可进入授权与语义核对。若只是验证码并发设计，直接选择 D2，用输入证明可判断的范围，列出缺口。

## 维护一次，按清单装配

文档图源保存在 `docs/diagrams/*.mmd`。修改后从工程根运行 `npm run diagrams --prefix web`，一起提交图源与同名 SVG。Markdown 直接引用图片，网站构建时自动更新并内嵌图片，读者可展开查看图源。

assets/catalog.json 显式列出各岗位独有文件及需要的公共组。assets/skills 下维护岗位入口和专用方法，assets/shared 下维护共用交接、本体、工作流与旧套件的公共脚本等。新增包时先提交独立输入、输出和退回例，登记 rights、origin、files、groups，文件根与 frontmatter 的 name 一致。将需本地执行的方法写入脚本，禁止导入兄弟 Skill 或要求已安装框架。阶段 gate 的输入变化同时更新受影响的评测。新增专用资源后在入口或岗位方法中指明读取时机。

例如，新增“迁移方案复核”步骤可引用 my-review-artifact，输入为已冻结方案、迁移对象及版本，输出记录为评审发现和复验条件。失败退回数据负责人修订，新版本重审，通过后交给独立测试。更新流程与能力登记时明确 scope、owner 和停止条件。可复用阶段用一个依赖图组织，轻量任务保留可跳过项及其理由。消费端可读取随包的 routes.json，在没有 CLI 时人工交接。

构建生成独立 ZIP 和供 wheel 使用的资源目录。包内 provenance.json 记录文件摘要和来源，共有资源从 assets/shared 装配。

## 行为题和证据

各 Skill 的 evals/behavior.json 列出样例任务及断言。assets/evals 保留适用于首版的历史回归用例。实测时记录实际客户端、Skill 加载路径、包摘要、输入和结果。
