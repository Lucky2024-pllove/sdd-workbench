# 导入旧版阶段产物

从源码工程运行 tools/migrate_sidecar.py 可将一份历史 Markdown 和侧车整理为可复核的迁移候选。工具在本地执行。读取 JSON 仅依赖 Python 标准库，读取 YAML 需要安装项目依赖中的 PyYAML。目标目录的父级应已存在。

对于名为 requirements.md 的文档，按相同目录中的 requirements.manifest.json、requirements.meta.yaml、requirements.md.meta.yaml 找来源。若同时找到多个候选，工具会列为歧义并拒绝自动选取。维护者核实来源后可以用 --sidecar 指定已存在的那一份；工具会把其他候选的原始字节一并保留。为避免歧义，重复映射键、YAML 自定义对象及未展开的别名都会报告解析错误。

```sh
python -X utf8 tools/migrate_sidecar.py old/requirements.md --output staging/rs-v1 --dry-run
python -X utf8 tools/migrate_sidecar.py old/requirements.md --output staging/rs-v1
python -X utf8 tools/migrate_sidecar.py old/requirements.md --output staging/rs-v1
```

初次执行在新目录生成以下材料。相同输入重跑时核对全部文件与 SHA-256，返回 already-verified；若目标内有自定义修改、其他文件，或留有中断的产物，工具保留现场并退出。选择新的输出目录可重新迁移。

| 文件 | 用途 |
|---|---|
| original/ | 原始 Markdown 和发现的侧车，保留换行、编码与原字节 |
| candidate.json | 包含来源身份线索、范围和上游线索的 Draft 数据，用新工具和人重新验证 |
| mapping.json | 记录选用的侧车、原状态、待映射目标及人工核验问题。原侧车未映射字段保存在 original 中 |
| migration.json | 记录文件归属及逐项摘要，最后写入。命令输出另给出该清单的摘要 |

旧侧车中的 Confirmed、Baselined 或通过记录仅作历史。请在 mapping.json 对应的审查记录中核对来源版本、摘要、条款、适用范围、主体权限和原批准证据。来源路径是线索，工具不访问或自动匹配所指向的文件。待权属明确后，可通过 sdd artifact register 使用核实的正文、目标 ID 和上游引用登记新版本。登记、确认与归档按目标项目的授权分别执行。保留迁移候选作为只读证据，实际映射和后续审查宜另存。
