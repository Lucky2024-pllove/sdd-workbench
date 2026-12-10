<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Activity, CircleCheck, CircleAlert, RefreshCw } from 'lucide-vue-next'
import { api, busy, config, run } from './api'
const props = defineProps<{ initialScope: 'project' | 'user' }>()
interface Report {
  healthy: boolean
  issues: {code: string; path: string; reason: string}[]
  diagnostics: {code: string; path: string; reason: string}[]
  installed: {name: string; version: string; clients: string[]; path: string}[]
}
const report = ref<Report>()
const scope = ref(config.value?.allowUser ? props.initialScope : 'project')
function inspect() {
  run(async () => {
    report.value = undefined
    report.value = await api<Report>('doctor?scope=' + scope.value)
  })
}
onMounted(inspect)
</script>
<template>
  <div class="toolbar">
    <p>检查托管文件、安装路径和客户端归属。</p>
    <button class="secondary" :disabled="busy" @click="inspect"><RefreshCw />重新检查</button>
  </div>
  <label v-if="config?.allowUser">检查范围<select v-model="scope" :disabled="busy" @change="inspect">
    <option value="project">当前项目</option><option value="user">当前用户</option>
  </select></label>
  <template v-if="report">
    <section class="project-strip"><span class="strip-icon"><component :is="report.healthy ? CircleCheck : CircleAlert" /></span>
      <div><small>文件完整性</small><strong>{{ report.healthy ? '安装记录正常' : '发现安装问题' }}</strong></div>
    </section>
    <section v-if="report.issues.length || report.diagnostics.length" class="panel stack">
      <h2>异常与待核对项</h2>
      <ul class="file-list"><li v-for="issue in [...report.issues, ...report.diagnostics]" :key="issue.code + issue.path">
        <span class="badge warn">{{ issue.code }}</span><div><code>{{ issue.path }}</code><small>{{ issue.reason }}</small></div>
      </li></ul>
    </section>
    <section class="panel stack"><h2><Activity />已安装的 Skill <span class="badge">{{ report.installed.length }}</span></h2>
      <ul class="file-list"><li v-for="skill in report.installed" :key="skill.path"><div><strong>{{ skill.name }}</strong> <code>{{ skill.version }}</code>
        <small>{{ skill.path }}</small><small>{{ skill.clients.join(' · ') }}</small></div></li></ul>
      <p v-if="!report.installed.length" class="empty">尚未安装托管 Skill。</p>
      <small>客户端发现、调用和实际产出需在对应宿主中验证。</small>
    </section>
  </template>
</template>
