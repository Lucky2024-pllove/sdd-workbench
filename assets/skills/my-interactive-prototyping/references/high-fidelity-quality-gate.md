# 高保真质量门槛 / High-Fidelity Quality Gate

仅在选择 `L3 高保真 / High fidelity` 时读取。只有全部必需项通过，才可把产物标记为 L3；未通过项必须降级或记录为阻塞限制。

Read this file only for `L3 High fidelity`. Label an artifact L3 only when every required item passes; otherwise downgrade it or record the gap as a blocking limitation.

## 1. 范围 / Scope

- 只验证用户确认的目标终端。桌面专用产品不要求移动端，移动端产品也不自动增加桌面端。
- Validate only confirmed target devices. A desktop-only product does not require mobile, and a mobile product does not automatically require desktop.
- 用户未明确目标终端且终端会改变布局或流程时，将其作为一次重要但可逆问题；未回答时使用推荐终端并记录假设。
- When target devices are unspecified and would change layout or flow, ask once as an important but reversible question; otherwise use the recommendation and record the assumption.

## 2. 六维门槛 / Six-dimension gate

| 维度 / Dimension | 必须满足 / Required |
|---|---|
| 视觉 / Visual | 统一颜色、字体、字号、间距、阴影、图标、层级和 `3px` 常规圆角；遵守主 Skill 的前端样式规范。 / Use consistent colors, typography, type scale, spacing, shadows, icons, hierarchy, and `3px` standard radius; follow the main skill's frontend rules. |
| 内容 / Content | 使用贴近业务的字段、文案、状态说明和非敏感示例数据；禁止 Lorem Ipsum、TODO、XXX 等无意义占位。 / Use realistic business fields, copy, state messages, and non-sensitive sample data; reject meaningless placeholders such as Lorem Ipsum, TODO, or XXX. |
| 交互 / Interaction | 主要导航、按钮、表单、筛选、分页、弹窗、状态切换、危险操作确认和反馈可操作，或在所选工具中完整表达。 / Make primary navigation, buttons, forms, filters, pagination, dialogs, state changes, risky-operation confirmation, and feedback operable or fully represented. |
| 状态 / State | 覆盖范围内相关的正常、加载、空数据、提交中、成功、失败、无权限和边界状态。 / Cover relevant normal, loading, empty, submitting, success, failure, permission-denied, and boundary states. |
| 终端与可用性 / Device and usability | 覆盖所有目标终端，支持亮暗主题，确保可读对比度、可见键盘焦点、表单标签和错误关联。 / Cover all target devices, support light/dark themes, and provide readable contrast, visible keyboard focus, form labels, and linked errors. |
| 一致性 / Consistency | 页面、组件、文案、状态和交互规则一致；至少完整走查一条代表性核心任务。流程化操作链适用时，须从入口连续走到完成信号。 / Keep pages, components, copy, states, and interaction rules consistent, and walk through at least one representative core task. When an operational chain applies, continue from entry to completion. |

## 3. 主题行为 / Theme behavior

- 亮暗主题都使用设计令牌，不维护两套互相漂移的页面样式。
- Use design tokens for both themes instead of maintaining two drifting page styles.
- HTML 原型优先支持系统主题初始化、手动切换和本地持久化；不能实现时记录限制。
- HTML prototypes should prefer system-theme initialization, manual switching, and local persistence; record limitations when unavailable.
- 主题切换不得丢失当前页面、表单内容或业务状态。
- Theme switching must not lose the current page, form content, or business state.

## 4. 目标终端检查 / Target-device review

为每个目标终端至少检查一个代表性页面和一条关键任务。仅在目标范围包含相应终端时使用下表。

For every target device, inspect at least one representative page and one key task. Use only rows that belong to the confirmed scope.

| 检查 / Check | 桌面 / Desktop | 平板 / Tablet | 移动 / Mobile |
|---|---|---|---|
| 导航和主要操作可达 / Navigation and primary actions reachable | [ ] | [ ] | [ ] |
| 内容无关键遮挡或截断 / No critical clipping or occlusion | [ ] | [ ] | [ ] |
| 表单、弹窗和反馈可用 / Forms, dialogs, and feedback usable | [ ] | [ ] | [ ] |
| 亮暗主题一致 / Light/dark themes consistent | [ ] | [ ] | [ ] |

## 5. L3 结果记录 / L3 result record

在本次实际交付的原型导览、交互交接或验证记录中记录：目标终端、六维结果、自动或人工检查方式、未通过项、限制、负责人和最终结论 `Pass / Conditional / Fail`。不因选择 L3 强制生成固定文件组合。

Record target devices, six-dimension results, automated or manual review method, failed items, limitations, owner, and final result `Pass / Conditional / Fail` in the prototype guide, interaction handoff, or validation record actually delivered for the task. L3 does not force a fixed document bundle.
