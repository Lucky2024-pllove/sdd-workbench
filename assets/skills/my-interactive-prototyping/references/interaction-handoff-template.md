# 交互交接模板 / Interaction Handoff Template

制作 `02-interaction-handoff.md` 时读取。根据用户语言输出单一语言版本，不要把本文件的双语提示原样复制到交付物。

Read this file when producing `02-interaction-handoff.md`. Output in the user's language; do not copy the bilingual guidance verbatim.

## 1. 标识体系 / ID system

| 类型 / Type | 格式 / Format | 用途 / Purpose |
|---|---|---|
| 页面 / Page | `PAGE-{nn}` | 页面、视图或主要工作区 / Page, view, or primary workspace |
| 流程 / Flow | `FLOW-{nn}` | 用户任务及关键分支 / User task and key branches |
| 组件 / Component | `CMP-{nn}` | 可复用组件及变体 / Reusable component and variants |
| 交互 / Interaction | `INT-{nn}` | 操作、触发、反馈和转换 / Action, trigger, feedback, and transition |
| 状态 / State | `STATE-{nn}` | 页面、组件或业务可见状态 / Visible page, component, or business state |
| 开放问题 / Open question | `OQ-{nn}` | 未确认决策及影响 / Unconfirmed decision and impact |

编号在同一原型版本内保持稳定。修订时保留未删除对象的 ID；删除对象时标记为 `Retired`，不要复用其编号。

Keep IDs stable within a prototype lineage. Preserve IDs for unchanged objects during revisions; mark removed objects `Retired` and never reuse their numbers.

## 2. 交接结构 / Handoff structure

1. **文档状态 / Document status**：版本、Draft/In Review/Confirmed/Baselined、日期和负责人。
2. **来源与范围 / Source and scope**：输入基线、确认状态、目标用户、目标终端、包含和排除范围。
3. **交付档位 / Delivery profile**：L1/L2/L3、格式、选择理由、用户确认状态和质量门槛结果。
4. **页面与导航 / Pages and navigation**：PAGE、入口、退出、导航关系和角色可见性。
5. **流程与交互 / Flows and interactions**：FLOW、INT、前置条件、操作、反馈、异常和完成信号。
6. **组件与状态 / Components and states**：CMP、变体、STATE、权限、加载、空、成功、失败和边界状态。
7. **字段与校验 / Fields and validation**：界面字段含义、显示规则、默认值、校验和错误文案；不设计 API 或数据库。
8. **视觉与终端 / Visual and devices**：样式规则、主题行为、目标终端响应方式和 L3 检查结果。
9. **追踪矩阵 / Traceability**：`FR/AC → PAGE → FLOW/INT → STATE`。
10. **开放问题 / Open questions**：OQ、负责人、影响、阻塞状态、推荐方案和默认假设。
11. **PRD 交接结论 / PRD handoff decision**：Ready for PRD、Conditionally ready for PRD 或 Not ready for PRD，以及理由和允许综合的范围。

## 3. 版本差异 / Version differences

修订既有原型时，在交接说明中加入：

When revising an existing prototype, add:

| 字段 / Field | 内容 / Content |
|---|---|
| 变更来源 / Change source | 用户反馈、评审结论、PRD 变更或缺陷记录 / User feedback, review decision, PRD change, or defect |
| 已修改 / Changed | ID、旧行为、新行为和理由 / ID, old behavior, new behavior, and rationale |
| 未修改 / Unchanged | 明确保持不变的关键范围 / Important scope intentionally unchanged |
| 退役 / Retired | 删除的 ID 和替代关系 / Removed IDs and replacements |
| 影响 / Impact | 页面、流程、权限、字段、终端和 PRD 就绪状态 / Pages, flows, permissions, fields, devices, and PRD readiness |
| 上游回写 / Upstream update | 是否需要修订并重新确认需求规格说明书 / Whether the requirements specification needs revision and reconfirmation |
| 下游输入 / Downstream input | 需求规格版本、原型版本、FR/AC 到 PAGE/FLOW/INT/STATE 映射、开放问题 |

## 4. 能力边界声明 / Boundary statement

交接说明只定义 PRD 综合所需的交互证据，不包含生产代码、后端接口设计、数据库设计、正式测试用例或部署方案。确认后转交 `my-requirements-to-prd`。

The handoff defines interaction evidence required for PRD synthesis. It excludes production code, backend API design, database design, formal test cases, and deployment plans; send the confirmed handoff to `my-requirements-to-prd`.
