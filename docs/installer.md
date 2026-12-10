# 本机安装、升级与恢复

安装操作在持有目标目录的电脑执行。可在本机工作台的项目配置中先预览，再应用。终端用户通过 `sdd --help` 查看入口，参数细节见各子命令帮助。两种入口共享同一套预览摘要、文件锁与恢复记录。

已有相同版本号的本地候选时，在依赖已齐备的环境中用 `python -m pip install --force-reinstall --no-deps <wheel路径>` 安装新构建，再重启工作台。可用发行目录的 `checksums.json` 核对文件摘要。

以下命令从目标项目根运行。把示例中的 REV 替换为本次预览输出的 revision，把 TX 替换为应用时返回的 transactionId。每次写入都要使用对应操作的预览摘要。

```text
sdd list --json
sdd install --client codex --client copilot --skill my-project-init --dry-run --json
sdd install --client codex --client copilot --skill my-project-init --apply --revision REV
sdd doctor --json
sdd restore --transaction TX --dry-run --json
```

安装全部随包技能可用 `--all`。选择用户级时在预览、应用、诊断及恢复命令中均加 `--scope user`。

## 选择要写入的内容

| 操作 | 作用 |
|---|---|
| `init` | 仅用于项目。minimal 写入 `.sdd/project.json` 草稿，detected 还按文件名识别技术栈、锁文件和 CI，并把三份工程规范放到 `.sdd/candidates/`。结合现有规范、真实构建命令和变更权限手工裁剪合并。索引或候选已有不同内容时先处理差异。 |
| `install` | 选择客户端与 Skill。可按名称逐项添加，也可全选。安装包中的 provenance.json 记录版本和必需文件摘要。每个 Skill 的资源都放进自身目录。 |
| `sync` | 核对已选安装与当前发行包。已安装版本或资源集合变化时改用 update。现场文件缺失或已编辑时先保留本地内容，检查冲突。 |
| `update` | 先用 Python 包管理器安装目标版本，再对目标根执行预览。升级以当前 CLI 随包资源为目标。若多个客户端共享一份安装，升级时一并选中。 |
| `uninstall` | 按选择撤销消费者。最后一个消费者移除时删除仍符合登记摘要的文件，自改文件留在原地并解除托管。新增文件和空目录可留存。 |
| `restore` | 以 transactionId 选择一次变更。预览核对原备份、当前文件与登记状态。应用恢复也生成可追踪的事务。 |
| `doctor` | 查看已登记版本、位置、消费者、缺件、漂移、未完成事务和可能的同名入口。在对应客户端继续验证发现、调用、配套资源读取、实际执行和产物质量。 |

## 目录与可见范围

团队成员用个人令牌登录站点，打开「Skill 下载」，选择客户端并下载相应 ZIP。WorkBuddy 上传 ZIP；其余客户端把包内整个 `my-…/` 文件夹放到下表的项目技能根目录。例如采用 Codex 时，从项目根应能打开 `.agents/skills/my-project-init/SKILL.md`。解压后从该项目新开 Agent 会话并选择技能。网站显示下载反馈，安装结果在成员电脑核对。用 CLI 托管的安装可用 `sdd doctor` 核对资源。

| 客户端 | 项目首选路径 | 用户首选路径 |
|---|---|---|
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Cursor | `.cursor/skills/` | `~/.cursor/skills/` |
| GitHub Copilot CLI | `.github/skills/` | `~/.copilot/skills/` |
| 腾讯 WorkBuddy | `.workbuddy/skills/` | `~/.workbuddy/skills/` |
| 阿里 Qoder（IDE / CLI） | `.qoder/skills/` | `~/.qoder/skills/` |

WorkBuddy 使用默认目录时，可在工作台勾选「腾讯 WorkBuddy」，或执行 `sdd install --client workbuddy --skill my-project-init --dry-run`，核对路径后以相同参数和 `--apply --revision REV` 应用。用户级安装在两条命令都指定 `--scope user`。从目标项目打开 WorkBuddy，确认技能已启用。使用自定义客户端配置目录时可通过客户端的「技能 → 添加技能 → 上传技能」导入独立 ZIP；客户端手动上传的副本由 WorkBuddy 管理。[官方技能说明](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)

显式用户作用域使用运行账户的主目录。共同安装 Codex 和 Copilot 时通常共享 `.agents/skills/`，项目内同时选择 Claude 和 Copilot 时也可共享 `.claude/skills/`。已安装的 Copilot 保留原路径。Cursor 采用独立入口。宿主可能扫描其他兼容目录，遇到同名项请核对实际加载路径。某个客户端的卸载只撤销其安装登记，其他客户端仍需要的共享内容可能继续对它可见。

### Qoder

在「项目配置」勾选「阿里 Qoder」后预览并应用，或在 CLI 预览和应用命令中指定 `--client qoder`。从目标项目打开 Qoder IDE 的 Agent 对话或 Qoder CLI，输入 `/my-project-init` 等已安装的 Skill 名称。CLI 已打开时可用 `/skills reload` 刷新。官方文档对同名 Skill 的优先级分别说明为 IDE 项目级优先、CLI 用户级优先，两处都有副本时请核对加载来源。[Qoder IDE Skills](https://docs.qoder.com/extensions/skills) · [Qoder CLI Skills](https://docs.qoder.com/cli/Skills)

## 操作与故障处理

1. 从准备接入的项目根选择安装范围，预览操作列表、冲突和共享消费者。现场、包内容或有效选项变化后重新预览。
2. 已有同名非托管文件即使内容相同也须手工处理。已修改的受管文件遇到冲突时先保存自定义副本，按需要还原原版再升级，或卸载、迁移保留内容后重装。未知新增文件始终由用户维护。
3. 应用成功后保存 transactionId。纯重复安装可返回空编号。项目本机状态在 `.sdd/local/`，用户状态在 `~/.config/my-ai-project-spec/local/`。将本机目录排除出版本控制和业务交付包。
4. `transactions/<编号>.json` 保存原始文件内容、权限、写后快照及恢复所需清单，编号为记录的 SHA-256。`.done` 标记已提交、已自动回滚或已处理的中断。保管好本机备份，其中可能包含项目私有内容。卸载 Python 包前先处理需要撤销的安装。
5. 进程中断后用 doctor 查看待恢复编号，按编号预览恢复。若有多次嵌套中断，先处理最近一次。备份损坏、用户后续修改或安装清单已改变时保留现场，核对备份与当前差异后再处理。自动回滚只撤销能匹配写后内容的变更。

适用环境为可信的本机工作区，文件系统需支持进程锁和同目录原子替换。安装器拒绝受管路径中的目录联接与符号链接，逐项复核后写入。外部编辑器不共用锁，安装期间请避免并行编辑同一目标。恢复保存普通文件字节与平台支持的权限位，目录、ACL、时间戳和外部同步系统的历史由项目自身管理。
