<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { ArrowLeft, ArrowRight, Check, ChevronRight, ClipboardCheck, FileCheck2, ListChecks, Plus, Search, UserRound } from 'lucide-vue-next'
import { api, busy, config, download, error, refresh, run, stages, state, type Item } from './api'
import Modal from './Modal.vue'
import SkillDetails from './SkillDetails.vue'
import WorkflowStage from './WorkflowStage.vue'
import { versionRefs, type VersionRef } from './versionRefs'
import { recommendStage, riskTriggers, startingPoints, workflowModes } from './workflows'
import guide from '../../src/my_ai_project_spec/guide.json'

defineEmits<{ readVersion: [target: VersionRef] }>()

const active = ref<'all' | Item['status']>('all')
const search = ref('')
const mine = ref(false)
const newItem = ref(false)
const title = ref('')
const description = ref('')
const skill = ref('')
const assignee = ref('')
const start = ref<keyof typeof startingPoints | ''>('')
const highRisk = ref(false)
const newPending = ref('')
const pendingDraft = ref('')
const detailSkill = ref<{ name: string; stage: string }>()
const backButton = ref<HTMLButtonElement>()
const downloaded = ref('')
let skillTrigger: HTMLElement | undefined
const recommendation = computed(() => start.value ? recommendStage(start.value, highRisk.value) : undefined)
const selectedId = ref('')
const note = ref('')
const assigned = ref('')
const current = computed(() => state.value?.items.find(item => item.id === selectedId.value))
const me = computed(() => state.value!.me)
const owners = computed(() => state.value!.members.filter(m => ['owner', 'developer'].includes(m.role)))
const canCreate = computed(() => ['owner', 'developer'].includes(me.value.role))
const canWork = computed(() => (!current.value?.assignee || current.value.assignee === me.value.name) && canCreate.value)
const canUpdateInputs = computed(() => Boolean(current.value?.workflow &&
  ['todo', 'doing'].includes(current.value.status) &&
  (me.value.role === 'owner' || (canWork.value && current.value.assignee === me.value.name))))
const canReview = computed(() => {
  if (!current.value || current.value.status !== 'review' || !['reviewer', 'owner'].includes(me.value.role)) return false
  const submitter = [...current.value.history].reverse().find(e => e.action === 'submit')?.actor || current.value.assignee
  return config.value?.mode === 'local' || submitter !== me.value.name
})
const nextAction = computed(() => {
  const item = current.value
  if (!item) return ''
  if (item.status === 'done') return '此工作项已完成，可查看交接证据和评审记录。'
  if (item.status === 'review') return canReview.value ? '核对提交证据和对应版本，再通过评审或退回修订。' : '等待有权限的评审人核对提交证据。'
  if (!canWork.value) return item.assignee ? `等待 ${item.assignee} 处理此工作项。` : '等待有执行权限的成员领取。'
  if (item.status === 'todo') return '核对输入材料，领取并开始处理。'
  return [...item.history].reverse().find(entry => entry.action !== 'update_inputs')?.action === 'return'
    ? '按流转记录中的退回意见修订，补充复验结果后重新提交。'
    : '完成交付后，填写产物版本和验证结果，再提交评审。'
})
const visible = computed(() => state.value!.items.filter(item =>
  (active.value === 'all' || item.status === active.value)
  && (!mine.value || item.assignee === me.value.name)
  && (item.title + ' ' + item.id + ' ' + item.assignee).toLowerCase().includes(search.value.toLowerCase().trim())))
const labels: Record<string,string> = { create: '创建工作项', start: '开始处理', submit: '提交评审', return: '退回修订', approve: '评审通过', assign: '变更指派', update_inputs: '记录待补输入' }
function openNew() {
  title.value = ''; description.value = ''; skill.value = ''; assignee.value = me.value.name; newItem.value = true
  start.value = ''; highRisk.value = false; newPending.value = ''
}
function create() {
  run(async () => {
    const details = [skill.value && '对应 Skill · ' + skill.value, description.value.trim()].filter(Boolean).join('\n')
    await api('items', {
      title: title.value.trim(), description: details, assignee: assignee.value,
      ...(recommendation.value ? { workflow: { ...recommendation.value, pending_inputs: newPending.value.trim() } } : {}),
    })
    newItem.value = false
    active.value = 'all'; mine.value = false; search.value = ''
    await refresh()
  })
}
function openItem(item: Item) {
  selectedId.value = item.id; assigned.value = item.assignee; note.value = ''
  pendingDraft.value = item.workflow?.pending_inputs ?? ''
  detailSkill.value = undefined
}
async function openSkill(name: string, stage: string) {
  skillTrigger = document.activeElement instanceof HTMLElement ? document.activeElement : undefined
  downloaded.value = ''
  detailSkill.value = { name, stage }
  await nextTick()
  backButton.value?.focus()
}
async function closeDetail() {
  if (!detailSkill.value) {
    selectedId.value = ''
    return
  }
  detailSkill.value = undefined
  error.value = ''
  await nextTick()
  skillTrigger?.focus()
  skillTrigger = undefined
}
function downloadDetails(name: string) {
  run(async () => {
    downloaded.value = ''
    await download('skills/' + encodeURIComponent(name) + '/download', name + '.zip')
    downloaded.value = name + '.zip'
  })
}
function change(action: string) {
  if (!current.value) return
  const item = current.value
  run(async () => {
    try {
      await api('items/' + encodeURIComponent(item.id), {
        action, revision: item.revision, note: (action === 'update_inputs' ? pendingDraft.value : note.value).trim(),
        ...(action === 'assign' ? { assignee: assigned.value } : {}),
      })
      if (action !== 'update_inputs') note.value = ''
    } finally {
      await refresh()
      if (current.value && (action !== 'update_inputs' || assigned.value === item.assignee)) {
        assigned.value = current.value.assignee
      }
    }
  })
}
</script>
<template>
  <div class="toolbar">
    <p>跟进任务进展，核对交接证据与评审记录。</p>
    <button v-if="canCreate" class="primary" :disabled="busy" @click="openNew"><Plus />新建工作项</button>
  </div>
  <div class="metrics">
    <button v-for="(label, key) in stages" :key="key" :class="{ on: active === key }" @click="active = active === key ? 'all' : key">
      <span><i class="dot" :class="key"></i>{{ label }}</span><b>{{ state!.items.filter(i => i.status === key).length }}</b>
    </button>
  </div>
  <section class="panel stack">
    <div class="row"><h2><ListChecks />{{ active === 'all' ? '全部工作项' : stages[active] }} <span class="badge">{{ visible.length }}</span></h2>
      <button v-if="active !== 'all'" class="link" @click="active = 'all'">查看全部</button>
    </div>
    <div class="toolbar"><label class="search"><Search /><input v-model="search" placeholder="搜索标题、编号或负责人" aria-label="搜索工作项"></label>
      <label class="check"><input v-model="mine" type="checkbox">分配给我</label>
    </div>
    <ul v-if="visible.length" class="item-list">
      <li v-for="item in visible" :key="item.id">
        <button @click="openItem(item)">
          <div class="item-main"><strong>{{ item.title }}</strong><small>{{ item.workflow ? workflowModes[item.workflow.mode].label + '流程 · ' + item.workflow.stage : item.description.split('\n')[0] || item.id }}</small></div>
          <span class="member-chip"><UserRound />{{ item.assignee || '未指派' }}</span>
          <span class="badge"><i class="dot" :class="item.status"></i>{{ stages[item.status] }}</span><ChevronRight />
        </button>
      </li>
    </ul>
    <div v-else class="empty"><ListChecks /><strong>{{ state!.items.length ? '没有匹配的工作项' : '暂无工作项' }}</strong>
      <small v-if="state!.items.length">调整筛选条件查看其他工作项。</small>
      <small v-else-if="canCreate">点击「新建工作项」填写标题和负责人。创建后可在这里看到任务，并跟踪处理、提交和评审记录。</small>
      <small v-else>负责人创建并指派任务后，点击顶部刷新即可查看。</small></div>
  </section>
  <Modal v-if="newItem" title="新建工作项" @close="newItem = false">
    <form class="stack" @submit.prevent="create">
      <label>标题<input v-model="title" required maxlength="200" autofocus></label>
      <label>已有材料<select v-model="start">
        <option value="">按需选择，用于推荐起始阶段</option>
        <option v-for="(point, key) in startingPoints" :key="key" :value="key">{{ point.label }}</option>
      </select></label>
      <template v-if="recommendation">
        <label class="check risk-check"><input v-model="highRisk" type="checkbox"><span>此任务涉及高风险变更</span></label>
        <small class="risk-note">{{ riskTriggers.join('、') }}适用完整流程。</small>
        <WorkflowStage :workflow="recommendation" />
        <label>待补输入（选填）<textarea v-model="newPending" rows="2" maxlength="2000" placeholder="例如待确认的原型版本或测试数据" /></label>
      </template>
      <label>任务说明<textarea v-model="description" rows="3" placeholder="填写输入材料、应交付的文档和评审核对项"></textarea></label>
      <label>对应 Skill<select v-model="skill"><option value="">按需选择</option>
        <option v-for="s in guide.catalog" :key="s.name" :value="s.name">{{ s.title }} · {{ s.name }}</option>
      </select></label>
      <label>负责人<select v-model="assignee" :disabled="me.role !== 'owner'">
        <option value="">待领取</option>
        <option v-for="m in owners" :key="m.name" :value="m.name">{{ m.name }}</option>
      </select></label>
      <button class="primary self-end" :disabled="busy || !title.trim()"><Plus />创建工作项</button>
    </form>
  </Modal>
  <Modal v-if="current" :title="detailSkill ? 'Skill 详情' : '工作项详情'" @close="closeDetail">
    <div v-if="detailSkill" class="stack">
      <button ref="backButton" class="link skill-back" :disabled="busy" @click="closeDetail"><ArrowLeft />返回工作项</button>
      <SkillDetails :name="detailSkill.name" :initial-stage="detailSkill.stage" @download="downloadDetails" />
      <p v-if="downloaded" role="status">已发起下载 <code>{{ downloaded }}</code>。安装方式见「Skill 下载」。</p>
    </div>
    <div v-show="!detailSkill" class="stack detail">
      <div><div class="eyeline"><code>{{ current.id }} · r{{ current.revision }}</code><span class="badge"><i class="dot" :class="current.status"></i>{{ stages[current.status] }}</span></div>
        <h3>{{ current.title }}</h3><p class="multiline">{{ current.description }}</p></div>
      <section class="evidence"><h4><ArrowRight />下一步</h4><p>{{ nextAction }}</p></section>
      <WorkflowStage v-if="current.workflow" :workflow="current.workflow" link-skills @view-skill="openSkill" />
      <section v-if="canUpdateInputs || current.workflow?.pending_inputs" class="evidence">
        <template v-if="canUpdateInputs">
          <label>待补输入<textarea v-model="pendingDraft" rows="2" maxlength="2000" :disabled="busy" /></label>
          <button class="link" :disabled="busy || pendingDraft.trim() === (current.workflow?.pending_inputs ?? '')"
            @click="change('update_inputs')">保存待补输入</button>
        </template>
        <template v-else><h4>待补输入</h4><p class="multiline">{{ current.workflow?.pending_inputs }}</p></template>
      </section>
      <div class="assign"><label>负责人<select v-if="me.role === 'owner' && current.status !== 'done'" v-model="assigned">
        <option value="">待领取</option>
        <option v-for="m in owners" :key="m.name" :value="m.name">{{ m.name }}</option>
      </select><strong v-else>{{ current.assignee || '待领取' }}</strong></label>
        <button v-if="me.role === 'owner' && current.status !== 'done'" class="secondary" :disabled="busy || current.assignee === assigned" @click="change('assign')">更新指派</button>
      </div>
      <small v-if="me.role === 'owner' && assigned !== current.assignee">重新指派将工作项退回待处理，原提交证据可在流转记录查看。</small>
      <section v-if="current.evidence" class="evidence"><h4><FileCheck2 />提交证据</h4><p class="multiline">{{ current.evidence }}</p>
        <button v-for="ref in versionRefs(current.evidence)" :key="ref.key + '@' + ref.version + ref.digest" class="link"
          @click="$emit('readVersion', ref)">查看交付文档 · {{ ref.key }} v{{ ref.version }}</button>
      </section>
      <button v-if="current.status === 'todo' && canWork" class="primary self-end" :disabled="busy" @click="change('start')">开始处理<ArrowRight /></button>
      <template v-if="current.status === 'doing' && canWork">
        <label>交接证据<textarea v-model="note" rows="3" placeholder="记录产物版本、验证结果及接手人需要核对的内容"></textarea></label>
        <small>用于产物归档时，从「产物版本」复制证据引用并单独粘贴一行。</small>
        <button class="primary self-end" :disabled="busy || !note.trim()" @click="change('submit')"><ClipboardCheck />提交评审</button>
      </template>
      <template v-if="canReview">
        <label>评审意见<textarea v-model="note" rows="2" placeholder="退回时请说明原因与复验条件"></textarea></label>
        <div class="actions"><button class="secondary" :disabled="busy || !note.trim()" @click="change('return')">退回修订</button>
          <button class="primary" :disabled="busy" @click="change('approve')"><Check />评审通过</button></div>
      </template>
      <section><h4>流转记录</h4>
        <ol class="history"><li v-for="(entry, index) in current.history" :key="index">
          <strong>{{ labels[entry.action] || entry.action }}</strong><small>{{ entry.actor }} · {{ entry.at }}</small>
          <p v-if="entry.note" class="multiline">{{ entry.note }}</p></li></ol>
      </section>
    </div>
  </Modal>
</template>

<style scoped>
.risk-check {align-self: flex-start; white-space: normal}
.risk-note {margin-top: -.75rem}
.skill-back {align-self: flex-start}
</style>
