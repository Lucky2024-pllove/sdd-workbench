<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { ArrowUpRight, Download, Search } from 'lucide-vue-next'
import { api, busy, download, error, run, type Skill } from './api'
import { clients } from './clients'
import Modal from './Modal.vue'
import SkillDetails from './SkillDetails.vue'
import { stagesForSkill } from './workflows'
import guide from '../../src/my_ai_project_spec/guide.json'

const entries = ref<Skill[]>([])
const term = ref('')
const client = ref('workbuddy')
const selected = computed(() => clients.find(item => item.id === client.value)!)
const titles = new Map(guide.catalog.map(item => [item.name, item.title]))
const uses = new Map(guide.catalog.map(item => [item.name, stagesForSkill(item.name)]))
const filtered = computed(() => entries.value.filter(item =>
  [item.name, item.description, titles.get(item.name), ...(uses.get(item.name) ?? [])]
    .join(' ').toLowerCase().includes(term.value.trim().toLowerCase())))
const detailName = ref('')
const detail = computed(() => entries.value.find(item => item.name === detailName.value))
const last = ref('')
const loading = ref(false)
const receipt = ref<HTMLElement>()
const example = computed(() => last.value || filtered.value[0]?.name || 'my-project-init')
async function load() {
  loading.value = true
  error.value = ''
  try { entries.value = await api<Skill[]>('skills') }
  catch (reason) { error.value = reason instanceof Error ? reason.message : '目录加载失败' }
  finally { loading.value = false }
}
function save(name: string) {
  run(async () => {
    last.value = ''
    await download('skills/' + encodeURIComponent(name) + '/download', name + '.zip')
    last.value = name
    detailName.value = ''
    await nextTick()
    receipt.value?.focus({ preventScroll: true })
    receipt.value?.scrollIntoView({ block: 'center' })
  })
}
function locate(name: string) { term.value = name; last.value = '' }
defineExpose({ locate })
onMounted(load)
</script>

<template>
  <section class="panel instructions">
    <div class="row"><h2>安装与验证</h2><label class="inline">目标客户端
      <select v-model="client"><option v-for="item in clients" :key="item.id" :value="item.id">{{ item.name }}</option></select>
    </label></div>
    <ol>
      <li>从下方目录下载所需的 ZIP 到自己的开发电脑。</li>
      <li v-if="client === 'workbuddy'">打开 WorkBuddy「技能 → 添加技能 → 上传技能」，选择 <code>{{ example }}.zip</code>。如需项目级安装，也可将包内的同名目录解压到项目根的 <code>.workbuddy/skills/</code>。</li>
      <li v-else>将 ZIP 内的整个 <code>{{ example }}/</code> 目录放入目标项目的 <code>{{ selected.folder }}/</code>。检查文件位于 <code>{{ selected.folder }}/{{ example }}/SKILL.md</code>，并保留同级资源。</li>
      <li>从目标项目打开新会话。{{ selected.invoke }} 输入任务材料、范围和期望产物。</li>
      <li>将结果登记到「产物版本」，复制版本证据到「工作项」并提交评审。其他成员刷新后即可查看状态及获授权的内容。</li>
    </ol>
  </section>
  <section class="panel stack">
    <div class="row"><h2>可下载的 Skill <span class="badge">{{ entries.length }}</span></h2>
      <label class="search"><Search /><input v-model="term" type="search" aria-label="筛选可下载的 Skill" placeholder="搜索名称、用途或流程阶段"></label>
    </div>
    <div ref="receipt" role="status" tabindex="-1"><p v-if="last" class="receipt">已发起下载 <code>{{ last }}.zip</code>，可在浏览器下载记录中查看。按上方说明安装后，在客户端搜索 <code>{{ last }}</code>。</p></div>
    <ul class="downloads">
      <li v-for="item in filtered" :key="item.name">
        <div><strong>{{ titles.get(item.name) || item.name }}</strong><small>{{ item.name }} · {{ item.version }}</small></div>
        <div class="actions">
          <button class="link" :disabled="busy" :aria-label="'查看 ' + item.name + ' 的详情'" @click="detailName = item.name">查看详情<ArrowUpRight /></button>
          <button class="secondary" :disabled="busy" :aria-label="'下载 ' + item.name" @click="save(item.name)"><Download />下载 ZIP</button>
        </div>
      </li>
    </ul>
    <p v-if="!filtered.length">{{ loading ? '正在读取 Skill 目录' : entries.length ? '没有匹配的 Skill' : '暂无可下载的 Skill' }} <button v-if="!entries.length && error" class="link" @click="load">重试</button></p>
  </section>
  <Modal v-if="detail" title="Skill 详情" @close="detailName = ''">
    <SkillDetails :name="detail.name" :entry="detail" @download="save" />
  </Modal>
</template>

<style scoped>
.instructions ol {padding-left: 1.4rem; margin-top: 1rem; line-height: 1.8}
.instructions li + li {margin-top: .3rem}
.downloads li {display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .8rem 0; border-top: 1px solid var(--line)}
.downloads button {flex-shrink: 0}
.receipt {color: var(--accent-hover)}
@media (max-width: 600px) {
  .downloads li {align-items: flex-start; flex-direction: column; gap: .3rem}
  .downloads .actions {justify-content: flex-start}
}
</style>
