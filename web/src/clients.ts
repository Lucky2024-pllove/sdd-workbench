export const clients = [
  { id: 'codex', name: 'OpenAI Codex', folder: '.agents/skills', invoke: '在 Codex 输入 $，选择同名 Skill。' },
  { id: 'claude', name: 'Claude Code', folder: '.claude/skills', invoke: '在 Claude Code 输入 / 和 Skill 名称，选择对应项。' },
  { id: 'cursor', name: 'Cursor', folder: '.cursor/skills', invoke: '在 Cursor 的 Agent 对话中输入 /，搜索 Skill 名称。' },
  { id: 'copilot', name: 'GitHub Copilot', folder: '.github/skills', invoke: '在项目根运行 copilot skill list --json，核对名称及来源路径。' },
  { id: 'workbuddy', name: '腾讯 WorkBuddy', folder: '.workbuddy/skills', invoke: '在 WorkBuddy 的技能列表中搜索该名称，确认已启用，再从目标项目新建任务并选择它。' },
  { id: 'qoder', name: '阿里 Qoder', folder: '.qoder/skills', invoke: '在 Qoder IDE 的 Agent 对话或 Qoder CLI 中输入 / 和 Skill 名称。' },
]
