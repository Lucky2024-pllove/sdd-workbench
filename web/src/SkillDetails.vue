<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowUpRight, Download } from 'lucide-vue-next'
import { api, busy, run, type Skill } from './api'
import { stageGuide, stagesForSkill } from './workflows'
import guide from '../../src/my_ai_project_spec/guide.json'

const props = defineProps<{ name: string; entry?: Skill; initialStage?: string }>()
const emit = defineEmits<{ download: [name: string] }>()
const skill = ref(props.entry)
const stages = stagesForSkill(props.name)
const currentStage = ref(props.initialStage && stages.includes(props.initialStage) ? props.initialStage : stages[0] ?? '')
const stage = computed(() => stageGuide(currentStage.value))
const title = guide.catalog.find(item => item.name === props.name)?.title ?? props.name

function load() {
  run(async () => {
    skill.value = (await api<Skill[]>('skills')).find(item => item.name === props.name)
    if (!skill.value) throw new Error('当前发行版未提供这个 Skill。')
  })
}
onMounted(() => { if (!skill.value) load() })
</script>

<template>
  <div v-if="skill" class="stack">
    <div><h3>{{ title }}</h3><small><code>{{ skill.name }}</code> · {{ skill.version }}</small></div>
    <label v-if="stages.length">适用阶段<select v-model="currentStage">
      <option v-for="name in stages" :key="name" :value="name">{{ name }}</option>
    </select></label>
    <dl v-if="stage" class="skill-use">
      <dt>开始前核对</dt><dd>{{ stage.input }}</dd>
      <dt>阶段交付</dt><dd>{{ stage.output }}</dd>
    </dl>
    <details class="skill-description"><summary>Skill 说明</summary><p>{{ skill.description }}</p></details>
    <div class="actions">
      <a class="sample" href="/about/examples.html" target="_blank" rel="noopener">查看交付案例<ArrowUpRight /></a>
      <button class="primary" :disabled="busy" :aria-label="'下载 ' + skill.name" @click="emit('download', skill.name)"><Download />下载 ZIP</button>
    </div>
  </div>
  <p v-else-if="busy" role="status">正在读取 Skill 详情。</p>
  <button v-else class="secondary" type="button" @click="load">重新读取详情</button>
</template>

<style scoped>
.skill-use {display: grid; grid-template-columns: auto minmax(0, 1fr); gap: .5rem .85rem; padding: .8rem 1rem; border-radius: 8px; background: var(--accent-soft)}
.skill-use dd {font-weight: 400}
.skill-description p {margin-top: .55rem}
.sample {color: var(--accent-hover); display: inline-flex; gap: .35rem; align-items: center; min-height: 42px; padding-inline: .25rem; text-underline-offset: .2em}
.sample svg {width: 14px; height: 14px}
@media (max-width: 410px) {.skill-use {grid-template-columns: 1fr; gap: .2rem} .skill-use dd + dt {margin-top: .35rem}}
</style>
