<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { Activity, ArrowRight, Boxes, Check, ClipboardList, GitPullRequest, Package, Search, Terminal, Undo2 } from 'lucide-vue-next'
import { api, busy, config, error, projectName, run } from './api'
import guide from '../../src/my_ai_project_spec/guide.json'
import { clients } from './clients'

const emit = defineEmits<{ diagnose: [scope: 'project' | 'user'] }>()
interface Skill {name: string; description: string; version: string}
interface Plan {
  revision: string
  actions: { path: string; action: string; reason: string; clients?: string[] }[]
  diagnostics?: {code:string; path:string; reason:string}[]
  conflicts: unknown[]
}
const operations = { install: '安装 Skill', init: '初始化项目', sync: '同步', update: '升级', uninstall: '卸载', restore: '恢复备份' }
const labels: Record<string, string> = { create: '新增', update: '更新', remove: '移除', keep: '保留', conflict: '冲突' }
const operation = ref<keyof typeof operations>('install')
const selected = ref(['codex'])
const skills = ref<string[]>([])
const catalog = ref<Skill[]>([])
const starterSkills = computed(() => catalog.value.filter(skill => introductorySkills.has(skill.name)))
const introductorySkills = new Set(['my-project-init', 'my-requirements-specification', 'my-review-artifact'])
const profile = ref('detected')
const scope = ref<'project' | 'user'>('project')
const resultPanel = ref<HTMLElement>()
const transaction = ref('')
const query = ref('')
const plan = ref<Plan>()
const pathQuery = ref('')
const actionFilter = ref('changed')
const applied = ref<Plan & {transactionId: string | null; rootKind: 'user' | 'project'}>()
const changed = computed(() => applied.value?.actions.filter(entry => entry.action !== 'keep') ?? [])
const actionKinds = computed(() => [...new Set(plan.value?.actions.map(entry => entry.action) ?? [])])
const visibleActions = computed(() => {
  const term = pathQuery.value.trim().toLowerCase()
  return plan.value?.actions.filter(entry => {
    const matches = actionFilter.value === 'all' || (actionFilter.value === 'changed'
      ? entry.action !== 'keep' : entry.action === actionFilter.value)
    return matches && entry.path.toLowerCase().includes(term)
  }) ?? []
})
const needsSelection = computed(() => !['init', 'restore'].includes(operation.value))
const titles = new Map(guide.catalog.map(entry => [entry.name, entry.title]))
const filtered = computed(() => {
  const term = query.value.trim().toLowerCase()
  return catalog.value.filter(s => [s.name, titles.get(s.name), s.description].join(' ').toLowerCase().includes(term))
})
const searchField = ref<HTMLInputElement>()
async function locate(name: string) {
  operation.value = 'install'
  query.value = name
  await nextTick()
  searchField.value?.focus({ preventScroll: true })
  searchField.value?.scrollIntoView({ block: 'center' })
}
defineExpose({ locate })
const body = computed(() => ({
  operation: operation.value, clients: needsSelection.value ? selected.value : [],
  skills: needsSelection.value ? skills.value : [], scope: operation.value === 'init' ? 'project' : scope.value, profile: profile.value,
  ...(operation.value === 'restore' ? { transaction: transaction.value.trim() } : {}),
}))
const ready = computed(() => (!needsSelection.value || (skills.value.length > 0 && selected.value.length > 0))
  && (operation.value !== 'restore' || transaction.value.trim().length > 0))

watch(body, () => { plan.value = undefined; applied.value = undefined; error.value = '' }, { deep: true, flush: 'sync' })
function load() {
  run(async () => {
    const entries = await api<Skill[]>('skills')
    const rank = new Map(guide.catalog.map((entry, index) => [entry.name, index]))
    catalog.value = entries.sort((a, b) => (rank.get(a.name) ?? rank.size) - (rank.get(b.name) ?? rank.size))
  })
}
onMounted(() => {
  if (busy.value) watch(busy, load, { once: true })
  else load()
})
async function showResult() {
  await nextTick()
  resultPanel.value?.scrollIntoView({ block: 'start' })
}
function preview() {
  run(async () => {
    plan.value = undefined
    applied.value = undefined
    pathQuery.value = ''
    actionFilter.value = 'changed'
    plan.value = await api<Plan>('plan', body.value)
    await showResult()
  })
}
function apply() {
  if (!plan.value || plan.value.conflicts.length) return
  const revision = plan.value.revision
  run(async () => {
    try { applied.value = await api('apply', { ...body.value, revision }) }
    finally { plan.value = undefined }
    await showResult()
  })
}
</script>
<template>
  <ol class="config-progress" aria-label="配置进度">
    <li :aria-current="!plan && !applied ? 'step' : undefined">选择配置</li>
    <li :aria-current="plan ? 'step' : undefined">核对变更</li>
    <li :aria-current="applied ? 'step' : undefined">查看结果</li>
  </ol>
  <section class="project-strip">
    <span class="strip-icon"><Terminal /></span>
    <div><small>当前项目</small><strong>{{ projectName }}</strong></div>
  </section>
  <div class="setup-grid">
    <section class="panel stack">
      <div class="row"><h2><Boxes />配置操作</h2>
        <label class="inline">操作<select v-model="operation" :disabled="busy">
          <option v-for="(label, id) in operations" :key="id" :value="id">{{ label }}</option>
        </select></label>
      </div>
      <label v-if="config?.allowUser && operation !== 'init'">安装范围<select v-model="scope" :disabled="busy">
        <option value="project">当前项目</option><option value="user">当前用户的所有项目</option>
      </select></label>
      <fieldset v-if="needsSelection" :disabled="busy">
        <legend>目标客户端</legend>
        <div class="choices">
          <label v-for="client in clients" :key="client.id" class="choice" :class="{ chosen: selected.includes(client.id) }">
            <input v-model="selected" type="checkbox" :value="client.id"><span>{{ client.name }}</span>
          </label>
        </div>
      </fieldset>
      <fieldset v-if="needsSelection" :disabled="busy" class="stack">
        <legend>Skill 目录</legend>
        <div class="toolbar"><label class="search"><Search /><input ref="searchField" v-model="query" type="search" aria-label="查找 Skill" placeholder="搜索流程阶段或 Skill"></label>
          <button v-if="operation === 'install' && starterSkills.length" class="link" type="button"
            :disabled="starterSkills.every(skill => skills.includes(skill.name))"
            @click="skills = [...new Set([...skills, ...starterSkills.map(skill => skill.name)])]">添加入门 Skill</button>
          <button class="link" type="button" @click="skills = skills.length === catalog.length ? [] : catalog.map(s => s.name)">
            {{ skills.length && skills.length === catalog.length ? '清空选择' : '全选' }}
          </button>
        </div>
        <div class="skill-list">
          <label v-for="skill in filtered" :key="skill.name" class="skill">
            <input v-model="skills" type="checkbox" :value="skill.name">
            <span><strong>{{ skill.name }}</strong><em v-if="titles.has(skill.name)">{{ titles.get(skill.name) }}</em><small>{{ skill.description }}</small></span>
            <code>{{ skill.version }}</code>
          </label>
          <p v-if="!filtered.length" class="empty">{{ query ? '没有匹配的 Skill' : '未载入 Skill 目录' }}
            <button v-if="!query" class="link" @click="load">重新加载</button>
          </p>
        </div>
      </fieldset>
      <label v-if="operation === 'init'">初始化配置<select v-model="profile" :disabled="busy">
        <option value="detected">检测技术栈并生成规范候选</option><option value="minimal">仅创建项目索引</option>
      </select></label>
      <label v-if="operation === 'restore'">备份事务编号<input v-model="transaction" :disabled="busy" placeholder="输入应用变更时记录的事务编号"></label>
    </section>
    <section class="panel stack summary">
      <h2><ClipboardList />执行摘要</h2>
      <dl><dt>操作</dt><dd>{{ operations[operation] }}</dd><dt>作用域</dt><dd>{{ body.scope === 'project' ? '当前项目' : '当前用户' }}</dd>
        <template v-if="needsSelection"><dt>客户端</dt><dd>{{ selected.length }} 个</dd><dt>已选 Skill</dt><dd>{{ skills.length }} 项</dd></template>
      </dl>
      <button class="primary" :disabled="busy || !ready" @click="preview">预览变更 <ArrowRight /></button>
      <small>预览会列出所选范围内的文件路径和冲突。确认方案后才会写入。</small>
    </section>
  </div>
  <section v-if="plan" ref="resultPanel" class="panel stack" aria-live="polite">
    <div class="row"><h2><GitPullRequest />变更预览</h2><span class="badge">{{ plan.actions.length }} 个路径</span></div>
    <p v-if="plan.conflicts.length" class="problem">发现 {{ plan.conflicts.length }} 项冲突。保留现场，处理冲突后重新预览。</p>
    <small v-for="notice in plan.diagnostics" :key="notice.code + notice.path">{{ notice.path }} · {{ notice.reason }}</small>
    <template v-if="plan.actions.length">
      <div class="toolbar">
        <label class="search"><Search /><input v-model="pathQuery" type="search" aria-label="搜索文件路径" placeholder="搜索文件路径"></label>
        <label class="inline">文件动作<select v-model="actionFilter">
          <option value="changed">仅显示变更</option><option value="all">全部路径</option>
          <option v-for="kind in actionKinds" :key="kind" :value="kind">{{ labels[kind] || kind }}</option>
        </select></label>
      </div>
      <small>显示 {{ visibleActions.length }} / {{ plan.actions.length }} 个路径。应用时使用完整方案。</small>
      <ul v-if="visibleActions.length" class="file-list">
        <li v-for="entry in visibleActions" :key="entry.path"><span class="badge" :class="{ warn: entry.action === 'conflict' }">{{ labels[entry.action] || entry.action }}</span>
          <div><code>{{ entry.path }}</code><small v-if="entry.reason || entry.clients?.length">{{ entry.reason }} {{ entry.clients?.join(' · ') }}</small></div>
        </li>
      </ul>
      <p v-else>{{ !pathQuery && actionFilter === 'changed' && actionKinds.every(kind => kind === 'keep') ? '当前配置没有文件变更。' : '没有匹配的文件路径。' }}</p>
    </template>
    <p v-else>当前配置没有文件变更。</p>
    <button class="primary self-end" :disabled="busy || !!plan.conflicts.length || (!plan.actions.length && operation !== 'restore')" @click="apply"><Check />应用方案</button>
  </section>
  <section v-if="applied" ref="resultPanel" class="panel stack" role="status">
    <h2><Package />{{ applied.transactionId ? '已应用变更' : '当前配置已是最新' }}</h2>
    <p v-if="operation === 'init'">在当前项目的 <code>.sdd/project.json</code> 查看项目索引。<template v-if="profile === 'detected'">打开 <code>.sdd/candidates/</code> 审阅三份规范候选，并将确认内容合入项目。</template></p>
    <template v-if="needsSelection && operation !== 'uninstall'">
      <p>核对安装路径和版本后，从目标项目新建 Agent 会话，调用刚安装的 Skill。</p>
      <p v-for="client in clients.filter(item => selected.includes(item.id))" :key="client.id">{{ client.name }} · {{ client.invoke }}</p>
    </template>
    <p>作用域 · {{ applied.rootKind === 'user' ? '当前用户' : projectName }}</p>
    <details v-if="changed.length"><summary>查看本次变更路径（{{ changed.length }}）</summary>
      <ul><li v-for="entry in changed" :key="entry.path">{{ labels[entry.action] }} <code>{{ entry.path }}</code></li></ul>
    </details>
    <p v-if="applied.transactionId">备份事务编号 <code>{{ applied.transactionId }}</code></p>
    <div class="actions">
      <button v-if="applied.transactionId" class="secondary" @click="transaction = applied.transactionId || ''; operation = 'restore'"><Undo2 />恢复备份</button>
      <button v-if="operation !== 'init'" class="primary" :disabled="busy" @click="emit('diagnose', applied.rootKind)"><Activity />检查本次安装</button>
    </div>
  </section>
</template>

<style scoped>
.setup-grid {display: grid; grid-template-columns: minmax(0, 2fr) minmax(216px, .82fr); align-items: start; gap: 18px}
.config-progress {display: flex; flex-wrap: wrap; align-items: center; gap: .45rem .7rem; padding: 0; list-style: none; color: var(--muted); font-size: var(--font-note)}
.config-progress li {display: inline-flex; align-items: center; gap: .7rem}
.config-progress li + li::before {content: ''; width: .9rem; border-top: 1px solid var(--control-border)}
.config-progress li[aria-current] {font-weight: 700; color: var(--accent-hover)}
.skill-list {overflow: auto; max-height: 430px; scrollbar-width: thin}
.skill {display: flex; flex-direction: row; align-items: flex-start; gap: 11px; padding: 13px 2px; cursor: pointer; border-top: 1px solid var(--line)}
.skill input {margin-top: 3px}
.skill span {flex: 1; min-width: 0}
.skill strong {font-size: var(--font-item); color: var(--ink)}
.skill em {display: inline-block; margin-left: .65em; font-weight: 500; font-size: var(--font-note); font-style: normal; color: var(--muted)}
.skill small {display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; margin-top: 3px}
.skill:focus-within small, .skill:hover small {display: block}
.skill code {font-size: var(--font-meta); white-space: nowrap; color: var(--muted)}
.summary dl {display: grid; grid-template-columns: 1fr auto; gap: 14px; font-size: var(--font-body)}
@media(max-width:1050px) {
  .setup-grid {grid-template-columns: minmax(0,1fr)}
  .summary {order: 1}
}
@media(max-width:720px) {
  .summary {gap: 15px}
  .skill-list {max-height: 320px}
  .skill {display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 4px 10px}
  .skill em {display: block; margin: 2px 0 0}
  .skill code {grid-column: 2; white-space: normal}
}
</style>
