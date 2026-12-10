<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import {
  Activity, Boxes, ChevronRight, FolderGit2, Layers, ListChecks,
  LogOut, Monitor, RefreshCw, Users, X, Cloud, KeyRound, Files, BookOpen, House, Download,
} from 'lucide-vue-next'
import { busy, config, connect, error, logout, projectName as project, refresh, roles, run, state } from './api'
import type { VersionRef } from './versionRefs'
import Setup from './Setup.vue'
import Tasks from './Tasks.vue'
import Members from './Members.vue'
import Diagnostics from './Diagnostics.vue'
import Artifacts from './Artifacts.vue'
import WorkflowGuide from './WorkflowGuide.vue'
import SkillDownloads from './SkillDownloads.vue'

const key = ref('')
const local = computed(() => config.value?.mode === 'local')
const pages = computed(() => [
  ...(local.value ? [{ name: '项目配置', icon: Boxes, view: Setup }, { name: '安装诊断', icon: Activity, view: Diagnostics }] : []),
  { name: '工作项', icon: ListChecks, view: Tasks },
  { name: '产物版本', icon: Files, view: Artifacts },
  { name: 'Skill 下载', icon: Download, view: SkillDownloads },
  ...(!local.value ? [{ name: '项目成员', icon: Users, view: Members }] : []),
])
const current = ref(0)
const guideOpen = ref(false)
const setupView = ref<InstanceType<typeof Setup>>()
const downloadsView = ref<InstanceType<typeof SkillDownloads>>()
const requestedVersion = ref<VersionRef>()
const diagnosticsScope = ref<'project' | 'user'>('project')
const page = computed(() => pages.value[current.value]!)

function login() {
  const input = key.value
  key.value = ''
  run(() => connect(input))
}

function navigate(index: number) {
  requestedVersion.value = undefined
  if (index !== current.value) diagnosticsScope.value = 'project'
  error.value = ''
  current.value = index
}
async function diagnose(scope: 'project' | 'user') {
  navigate(pages.value.findIndex(entry => entry.view === Diagnostics))
  diagnosticsScope.value = scope
  await nextTick()
  heading.value?.focus()
}
const heading = ref<HTMLElement>()
function readEvidence(target: VersionRef) {
  navigate(pages.value.findIndex(entry => entry.view === Artifacts))
  requestedVersion.value = target
}
async function locateSkill(name: string) {
  guideOpen.value = false
  navigate(pages.value.findIndex(entry => entry.view === (local.value ? Setup : SkillDownloads)))
  await nextTick()
  if (local.value) await setupView.value?.locate(name)
  else downloadsView.value?.locate(name)
}
onMounted(login)
</script>

<template>
  <div v-if="!state" class="login">
    <form class="panel stack" @submit.prevent="login">
      <div class="brand"><Layers /> SDD Workbench</div>
      <h1>{{ project || '连接项目' }}</h1>
      <label v-if="config?.mode === 'team'">
        个人访问令牌
        <input v-model.trim="key" type="password" autocomplete="off" required placeholder="粘贴项目负责人提供的令牌">
      </label>
      <p v-if="error" role="alert" class="problem">{{ error }}</p>
      <button class="primary" :disabled="busy"><KeyRound />{{ busy ? '正在连接…' : config?.mode === 'team' ? '登录项目' : '重新连接' }}</button>
      <a class="about-link" href="/about/" target="_blank" rel="noopener"><House />项目首页</a>
    </form>
  </div>
  <div v-else class="shell">
    <aside>
      <div class="brand"><Layers /> SDD Workbench</div>
      <div class="context">
        <component :is="local ? Monitor : Cloud" />{{ local ? '本地工作区' : '在线协作' }}
      </div>
      <nav aria-label="工作台">
        <button v-for="(entry, index) in pages" :key="entry.name" :aria-current="index === current ? 'page' : undefined"
          :disabled="busy" @click="navigate(index)">
          <component :is="entry.icon" />{{ entry.name }}
        </button>
      </nav>
      <a class="about-link" href="/about/" target="_blank" rel="noopener"><House />项目首页</a>
      <div class="identity">
        <span class="avatar">{{ state.me.name[0].toUpperCase() }}</span>
        <div class="person">{{ state.me.name }}<small>{{ roles[state.me.role] }}</small></div>
        <button v-if="!local" class="icon" aria-label="退出登录" title="退出登录" :disabled="busy" @click="navigate(0); logout()"><LogOut /></button>
      </div>
    </aside>
    <main>
      <header>
        <FolderGit2 /><span class="project" :title="project">{{ project }}</span>
        <ChevronRight /><h1 ref="heading" tabindex="-1" aria-current="page">{{ page.name }}</h1>
        <button class="guide-link" :disabled="busy" @click="guideOpen = true"><BookOpen />流程指南</button>
        <button class="icon" aria-label="刷新工作项与成员" title="刷新工作项与成员" :disabled="busy" @click="run(refresh)">
          <RefreshCw :class="{ spin: busy }" />
        </button>
      </header>
      <section class="content">
        <div v-if="error" class="problem row" role="alert">{{ error }}<button class="icon" aria-label="关闭提示" @click="error = ''"><X /></button></div>
        <Tasks v-if="page.view === Tasks" @read-version="readEvidence" />
        <Artifacts v-else-if="page.view === Artifacts" :requested="requestedVersion" />
        <Setup v-else-if="page.view === Setup" ref="setupView" @diagnose="diagnose" />
        <Diagnostics v-else-if="page.view === Diagnostics" :initial-scope="diagnosticsScope" />
        <SkillDownloads v-else-if="page.view === SkillDownloads" ref="downloadsView" />
        <component v-else :is="page.view" :key="page.name" />
      </section>
    </main>
    <WorkflowGuide v-if="guideOpen" @close="guideOpen = false" @locate="locateSkill" />
  </div>
</template>

<style scoped>
.shell {display: grid; grid-template-columns: 216px minmax(0, 1fr); min-height: 100dvh}
aside {position: sticky; top: 0; height: 100dvh; border-right: 1px solid var(--line); background: var(--surface); color: var(--ink); display: flex; flex-direction: column; padding: 28px 18px 20px}
.brand {display: flex; align-items: center; gap: 10px; font-size: var(--font-title); font-weight: 600}
.brand svg {width: 31px; height: 31px; padding: 6px; border-radius: 7px; background: var(--accent); color: white; stroke-width: 2.3}
.context {display: flex; align-items: center; gap: 8px; padding: 24px 10px 14px; margin: 15px 0 9px; border-top: 1px solid var(--line); color: var(--muted); font-size: var(--font-note)}
.context svg {width: 15px; height: 15px}
nav {display: flex; flex-direction: column; gap: 4px}
nav button {justify-content: flex-start; padding: 12px; min-height: 42px; color: var(--text); font-size: var(--font-body); font-weight: 500}
nav button[aria-current] {background: var(--accent-soft); color: var(--accent-hover); font-weight: 600; box-shadow: inset 2px 0 var(--accent)}
nav button:not([aria-current]):hover {background: var(--subtle)}
.about-link {display: inline-flex; align-items: center; gap: 7px; align-self: flex-start; padding: 6px 8px; border-radius: 6px; color: var(--text); font-size: var(--font-body); text-decoration: none}
.about-link:hover {color: var(--accent-hover); background: var(--accent-soft)}
.about-link svg {width: 16px; height: 16px}
aside > .about-link {margin: auto 0 10px}
.identity {display: flex; align-items: center; gap: 10px; padding: 18px 0 0; border-top: 1px solid var(--line); overflow-wrap: anywhere}
.person {font-size: var(--font-note)}
main {min-width: 0}
header {display: flex; align-items: center; gap: 9px; padding: 0 clamp(20px, 4.4vw, 76px); height: 65px; background: var(--surface); border-bottom: 1px solid var(--line); color: var(--muted); font-size: var(--font-body)}
header svg {height: 15px; width: 15px}
.project {overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 54%}
.guide-link, .identity .icon {margin-left: auto}
.guide-link {white-space: nowrap; min-height: 35px; color: var(--text); font-size: var(--font-body)}
.guide-link:hover {color: var(--accent-hover); background: var(--canvas)}
header h1 {font-size: var(--font-section); white-space: nowrap}
.content {max-width: 1450px; margin: 0 auto; padding: 24px clamp(20px, 4.4vw, 76px) 56px; display: flex; flex-direction: column; gap: 22px; overflow-wrap: anywhere}
.login {min-height: 100dvh; display: grid; place-items: center; padding: 20px; background: var(--canvas)}
.login form {width: min(100%, 410px); padding: 30px}
.login .brand {font-size: var(--font-section)}
.login h1 {font-size: var(--font-display); overflow-wrap: anywhere}
@media(max-width:1050px) {
  .shell {grid-template-columns: 182px minmax(0,1fr)}
}
@media(max-width:720px) {
  .shell {display: block}
  aside {position: static; height: auto; border-right: 0; border-bottom: 1px solid var(--line); padding: 12px 15px 8px; flex-direction: row; flex-wrap: wrap; align-items: center; gap: 8px}
  .brand {font-size: var(--font-section)}
  .identity {margin: 0 0 0 auto; padding: 0; border: 0}
  aside > .about-link {margin: 0; align-self: center; font-size: var(--font-note); padding: 4px}
  .identity .avatar {display: none}
  .person {max-width: 90px}
  .context {margin: 0; border: 0; padding: 0; font-size: var(--font-meta)}
  nav {order: 3; width: 100%; flex-direction: row; flex-wrap: wrap; gap: 3px}
  nav button {font-size: var(--font-note); padding: 8px; min-height: 38px}
  nav button[aria-current] {box-shadow: inset 0 -2px var(--accent)}
  header {height: 49px}
  .content {padding: 16px 16px 40px; gap: 15px}
}
@media(max-width:480px) {
  header {gap: 5px; padding: 0 10px}
  .guide-link {gap: 4px; padding-inline: 4px}
  nav {display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr)}
  nav button {justify-content: center; padding: 8px 0; gap: 4px}
  nav button svg {width: 15px; height: 15px}
}
@media(max-width:400px) {
  .context {display: none}
  nav button svg {display: none}
}
@media(max-width:359px) {
  nav button svg, .guide-link svg {display: none}
}
</style>
