<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Archive, ChevronRight, Copy, Download, Files, Plus, RefreshCw } from 'lucide-vue-next'
import { api, busy, config, download, error, refresh, run, state } from './api'
import Modal from './Modal.vue'
import Grants from './Grants.vue'
import type { Grant } from './grants'
import ArtifactDocument from './ArtifactDocument.vue'
import guide from '../../src/my_ai_project_spec/guide.json'
import { versionRefs, type VersionRef } from './versionRefs'

const props = defineProps<{ requested?: VersionRef }>()

interface Head { key: string; current: number; latest: number; title?: string }
interface Version {
  partial?: boolean
  restricted?: boolean
  sections?: Record<string, string>
  key: string
  version: number
  title: string
  author: string
  at: string
  digest: string
  content: string
  scope: string[]
  sources: string[]
  status: string
  reviews: {actor: string; at: string; kind: string; selfReview: boolean; note: string; task?: string}[]
}
interface Impact { artifact: string; staleSources: string[] }
const statuses: Record<string, string> = { draft: '草稿', confirmed: '已确认', returned: '已退回', baselined: '已归档' }
const decisions: Record<string, string> = { confirm: '确认', return: '退回', archive: '归档' }
const heads = ref<Head[]>([])
const entry = ref<Version>()
const impact = ref<Impact[]>([])
const copied = ref(false)
const grants = ref<Grant[]>([])
const reviewScope = ref<string[]>([])
const receipt = ref('')
const task = ref('')
const skill = ref('')
const note = ref('')
const draft = ref<{key:string; title:string; content:string; sources:string; scope:string; revision:number; restricted:boolean; sections:Record<string,string>}>()
const head = computed(() => heads.value.find(h => h.key === entry.value?.key))
const me = computed(() => state.value!.me)
const linkedTasks = computed(() => {
  const byVersion = new Map<string, string>()
  for (const item of state.value!.items) {
    for (const ref of versionRefs(item.evidence)) byVersion.set(ref.key + '@' + ref.version, item.title)
  }
  return byVersion
})
const canWrite = computed(() => ['owner','developer'].includes(me.value.role))
const latest = computed(() => entry.value?.version === head.value?.latest)
const guarded = computed(() => !!(entry.value?.partial || entry.value?.restricted))
const allowedScope = computed(() => {
  if (!entry.value) return []
  if (!guarded.value || me.value.role === 'owner') return entry.value.scope
  const allowed = new Set(grants.value.filter(g =>
    !g.revoked && g.subject === me.value.name && g.action === 'review' &&
    g.digest === entry.value!.digest && Date.parse(g.expires) > Date.now()).flatMap(g => g.scope))
  return entry.value.scope.filter(id => allowed.has(id))
})
const canExport = computed(() => {
  if (!entry.value || entry.value.partial) return false
  if (!entry.value.restricted || me.value.role === 'owner' || me.value.name === entry.value.author) return true
  return grants.value.some(g => !g.revoked && g.subject === me.value.name && g.action === 'export' &&
    g.digest === entry.value!.digest && Date.parse(g.expires) > Date.now() && g.scope.includes('*'))
})
const canReview = computed(() => latest.value && entry.value?.status === 'draft' &&
  (!guarded.value || allowedScope.value.length > 0) &&
  ['owner','reviewer'].includes(me.value.role) && (config.value?.mode === 'local' || me.value.name !== entry.value.author))
const canArchive = computed(() => latest.value && !entry.value?.partial && entry.value?.status === 'confirmed' && me.value.role === 'owner')
const reference = computed(() => entry.value ? entry.value.key + '@' + entry.value.version + '#' + entry.value.digest : '')
const eligible = computed(() => state.value!.items.filter(item => item.status === 'done' &&
  item.evidence.split(/\r?\n/).some(line => line.trim() === reference.value)))

async function load() {
  heads.value = await api<Head[]>('artifacts?titles=true')
  await refresh()
}
onMounted(() => run(async () => {
  await load()
  if (props.requested) await openVersion(props.requested.key, props.requested.version, props.requested.digest)
}))
async function openVersion(key: string, version: number, digest?: string) {
  const record = await api<Version>('artifacts/' + key + '/' + version)
  if (digest && record.digest !== digest) throw new Error('该版本摘要与提交证据不一致，请核对原始引用。')
  grants.value = []
  if (config.value?.mode === 'team' && (record.partial || record.restricted)) {
    grants.value = await api<Grant[]>('artifacts/' + key + '/' + version + '/grants')
  }
  impact.value = record.partial ? [] : await api<Impact[]>('artifacts/' + key + '/impact')
  copied.value = false
  task.value = ''
  note.value = ''
  reviewScope.value = []
  receipt.value = ''
  entry.value = record
}
function edit(base?: Version) {
  skill.value = ''
  draft.value = {
    key: base?.key || '', title: base?.title || '', content: base?.content || '',
    sources: base?.sources.join('\n') || '', scope: base?.scope.join('\n') || '',
    revision: base ? head.value!.latest : 0,
    restricted: !!base?.restricted, sections: { ...base?.sections },
  }
  entry.value = undefined
}
function lines(value: string) {
  return value.split(/\r?\n/).map(line => line.trim()).filter(Boolean)
}
function save() {
  run(async () => {
    const input = draft.value!
    const scope = lines(input.scope)
    if (scope.includes('*')) throw new Error('请使用具体条款 ID，星号是整份文档授权的保留标记。')
    const sections = input.restricted ? Object.fromEntries(scope.map(id => [id, input.sections[id]])) : {}
    const content = skill.value ? '**对应 Skill**　`' + skill.value + '`\n\n' + input.content : input.content
    const created = await api<Version>('artifacts', { ...input, content, sources: lines(input.sources), scope, sections })
    draft.value = undefined
    await load()
    await openVersion(created.key, created.version)
  })
}
function decide(action: 'confirm' | 'return' | 'archive') {
  run(async () => {
    const { key, version, digest } = entry.value!
    const scope = action !== 'archive' && guarded.value ? [...reviewScope.value] : undefined
    await api('artifacts/' + key + '/' + version, {
      action, digest, note: note.value.trim(), task: action === 'archive' ? task.value : null,
      ...(scope ? { scope } : {}),
    })
    await load()
    await openVersion(key, version)
    receipt.value = '已记录' + decisions[action] + (scope ? ' · ' + scope.join('、') : '')
  })
}
async function copy() {
  try {
    await navigator.clipboard.writeText(reference.value)
    copied.value = true
  } catch {
    error.value = '浏览器未允许复制，请手动复制上方完整引用。'
  }
}
function exportBundle() {
  const { key, version } = entry.value!
  run(() => download('artifacts/' + key + '/' + version + '/export', key + '@' + version + '.zip'))
}
</script>

<template>
  <div class="toolbar">
    <p>登记规格、检查上游影响，按版本评审和归档。</p>
    <button v-if="canWrite" class="primary" :disabled="busy" @click="edit()"><Plus />登记产物</button>
  </div>
  <section class="panel stack">
    <div class="row"><h2><Files />项目产物 <span class="badge">{{ heads.length }}</span></h2>
      <button class="link" :disabled="busy" @click="run(load)"><RefreshCw />刷新列表</button>
    </div>
    <ul class="item-list"><li v-for="h in heads" :key="h.key">
      <button :disabled="busy" @click="run(() => openVersion(h.key, h.latest))">
        <div class="item-main"><strong>{{ h.title || linkedTasks.get(h.key + '@' + h.latest) || h.key }}</strong>
          <small v-if="h.title || linkedTasks.has(h.key + '@' + h.latest)">{{ h.key }}</small>
          <small v-if="h.title && linkedTasks.has(h.key + '@' + h.latest)">工作项 · {{ linkedTasks.get(h.key + '@' + h.latest) }}</small>
          <small>{{ h.current ? '当前有效版本 v' + h.current : '待建立基线' }}</small></div>
        <span class="badge">最新 v{{ h.latest }}</span><ChevronRight />
      </button>
    </li></ul>
    <p v-if="!heads.length" class="empty">暂无登记产物。</p>
  </section>
  <Modal v-if="draft" :title="draft.revision ? '登记新版本' : '登记产物'" @close="draft = undefined">
    <form class="stack" @submit.prevent="save">
      <label>稳定 ID<input v-model.trim="draft.key" :readonly="draft.revision > 0" required maxlength="80" placeholder="例如 RS-login"></label>
      <label>标题<input v-model.trim="draft.title" required maxlength="200"></label>
      <label v-if="!draft.revision">对应 Skill<select v-model="skill"><option value="">按需选择</option>
        <option v-for="s in guide.catalog" :key="s.name" :value="s.name">{{ s.title }} · {{ s.name }}</option>
      </select><small>所选 Skill 将写入此版正文，随交付包导出。</small></label>
      <label>正文（Markdown）<textarea v-model="draft.content" rows="6" required maxlength="1000000"></textarea></label>
      <label>适用范围（每行一项）<textarea v-model="draft.scope" rows="2" placeholder="例如 BR-01"></textarea></label>
      <p v-if="draft.revision" class="muted">访问范围 · {{ draft.restricted ? '按条款授权' : '项目成员共享' }}</p>
      <label v-else class="check"><input v-model="draft.restricted" type="checkbox">限制访问，按条款授权</label>
      <template v-if="draft.restricted">
        <small>为每个范围 ID 填写可单独分享的摘录。完整正文与摘录一起保存。</small>
        <label v-for="id in [...new Set(lines(draft.scope))]" :key="id">{{ id }} 授权摘录<textarea v-model="draft.sections[id]" rows="2" required></textarea></label>
      </template>
      <label>来源版本（每行一个 ID@版本号）<textarea v-model="draft.sources" rows="2" placeholder="例如 PRD-login@1"></textarea></label>
      <button class="primary self-end" :disabled="busy || !draft.content.trim() || (draft.restricted && !lines(draft.scope).length)">保存 v{{ draft.revision + 1 }} 草稿</button>
    </form>
  </Modal>
  <Modal v-if="entry && head" class="artifact-reader" title="产物详情" @close="entry = undefined">
    <div class="stack">
      <div class="row">
        <label class="inline">{{ entry.key }}<select :value="entry.version" :disabled="busy"
          @change="run(() => openVersion(entry!.key, Number(($event.target as HTMLSelectElement).value)))">
          <option v-for="n in head.latest" :key="n" :value="n">v{{ n }}{{ n === head.current ? ' · 当前有效' : '' }}</option>
        </select></label>
        <span class="badge">{{ entry.partial ? '授权摘录' : statuses[entry.status] || entry.status }}</span>
      </div>
      <button v-if="!latest" class="link" :disabled="busy" @click="run(() => openVersion(entry!.key, head!.latest))">查看最新可读版本 v{{ head.latest }}</button>
      <section><h3>{{ entry.title }}</h3><small v-if="!entry.partial">{{ entry.author }} · {{ entry.at }}</small><ArtifactDocument :content="entry.content" />
        <small v-if="entry.scope?.length">范围　{{ entry.scope.join('、') }}</small>
        <div v-if="!entry.partial && entry.sources.length" class="actions"><small>上游版本</small>
          <button v-for="source in entry.sources" :key="source" class="link" :disabled="busy" @click="run(() => openVersion(source.split('@')[0], Number(source.split('@')[1])))">{{ source }}</button>
        </div>
      </section>
      <div v-if="!entry.partial" class="actions"><button v-if="canWrite && latest && (!entry.restricted || me.role === 'owner' || me.name === entry.author)" class="secondary" :disabled="busy" @click="edit(entry)">以此版本修订</button>
        <button v-if="canExport" class="secondary" :disabled="busy" @click="exportBundle"><Download />下载交付包</button>
      </div>
      <section v-if="!entry.partial" class="evidence"><h4>工作项证据引用</h4><code class="reference">{{ reference }}</code>
        <button class="link" @click="copy"><Copy />{{ copied ? '已复制' : '复制引用' }}</button>
        <small v-for="item in state!.items.filter(item => versionRefs(item.evidence).some(v => v.key === entry!.key && v.version === entry!.version && v.digest === entry!.digest))" :key="item.id">关联工作项 · {{ item.title }}</small>
      </section>
      <section v-if="!entry.partial"><h4>下游影响</h4><small v-if="!impact.length">未查到依赖此产物的版本。</small>
        <p v-for="row in impact" :key="row.artifact">{{ row.artifact }} · {{ row.staleSources.length ? '待复核来源 ' + row.staleSources.join('、') : '来源当前有效' }}</p>
      </section>
      <section v-if="!entry.partial && entry.reviews?.length"><h4>决定记录</h4><ol class="history">
        <li v-for="r in entry.reviews" :key="r.at"><strong>{{ decisions[r.kind] }}{{ r.selfReview ? '（本人）' : '' }}</strong>
          <small>{{ r.actor }} · {{ r.at }}</small><p class="multiline">{{ r.note }}</p><small v-if="r.task">工作项 {{ r.task }}</small>
        </li>
      </ol></section>
      <Grants v-if="guarded && config?.mode === 'team'" :key="entry.key + '@' + entry.version"
        :endpoint="'artifacts/' + entry.key + '/' + entry.version + '/grants'" :scope="entry.scope"
        :grants="grants" @changed="grants = $event; reviewScope = []" />
      <fieldset v-if="canReview && guarded"><legend>本次评审条款</legend>
        <div class="choices"><label v-for="id in allowedScope" :key="id" class="choice"><input v-model="reviewScope" type="checkbox" :value="id">{{ id }}</label></div>
      </fieldset>
      <p v-if="receipt" class="evidence" role="status">{{ receipt }}</p>
      <label v-if="canArchive">验收工作项<select v-model="task"><option value="">请选择已完成的工作项</option>
        <option v-for="item in eligible" :key="item.id" :value="item.id">{{ item.title }} · {{ item.id }}</option>
      </select><small v-if="!eligible.length">尚无符合条件的工作项。请在交接证据中单独粘贴一行完整引用，完成评审后刷新产物列表。</small></label>
      <label v-if="canReview || canArchive">{{ canReview ? '评审依据或退回原因' : '业务接收依据' }}<textarea v-model="note" rows="3" maxlength="30000"></textarea></label>
      <div v-if="canReview" class="actions">
        <button class="secondary" :disabled="busy || !note.trim() || (guarded && !reviewScope.length)" @click="decide('return')">退回修订</button>
        <button class="primary" :disabled="busy || !note.trim() || (guarded && !reviewScope.length)" @click="decide('confirm')">{{ guarded ? '确认所选条款' : '确认此版本' }}</button>
      </div>
      <button v-if="canArchive" class="primary" :disabled="busy || !note.trim() || !task" @click="decide('archive')"><Archive />归档并设为有效版本</button>
    </div>
  </Modal>
</template>

<style scoped>
.artifact-reader {width: min(calc(100% - 28px), 780px)}
</style>
