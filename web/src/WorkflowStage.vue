<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUpRight } from 'lucide-vue-next'
import { stageGuide, workflowModes, type TaskWorkflow } from './workflows'

const props = defineProps<{ workflow: TaskWorkflow; linkSkills?: boolean }>()
const emit = defineEmits<{ viewSkill: [name: string, stage: string] }>()
const stage = computed(() => stageGuide(props.workflow.stage))
</script>

<template>
  <section class="stage-guide">
    <h4>{{ workflowModes[workflow.mode].label }}流程 <span aria-hidden="true">›</span> {{ workflow.stage }}</h4>
    <dl v-if="stage">
      <dt>开始前核对</dt><dd>{{ stage.input }}</dd>
      <dt>预期交付</dt><dd>{{ stage.output }}</dd>
      <dt v-if="stage.skills.length">推荐 Skill</dt>
      <dd v-if="stage.skills.length" class="stage-skills">
        <template v-for="name in stage.skills" :key="name">
          <button v-if="linkSkills" class="link" type="button" :aria-label="'查看 ' + name + ' 的详情'"
            @click="emit('viewSkill', name, workflow.stage)"><code>{{ name }}</code><ArrowUpRight /></button>
          <code v-else>{{ name }}</code>
        </template>
      </dd>
    </dl>
  </section>
</template>

<style scoped>
.stage-guide {padding: .85rem 1rem; border: 1px solid var(--accent-border); border-radius: 8px; background: var(--accent-soft)}
.stage-guide h4 {display: block; color: var(--accent-hover); margin-bottom: .55rem}
dl {display: grid; grid-template-columns: auto minmax(0, 1fr); gap: .45rem .75rem; font-size: var(--font-note)}
dd {font-weight: 400; min-width: 0}
.stage-skills {display: flex; flex-wrap: wrap; gap: .2rem .75rem}
.stage-skills button {padding: .15rem 0; text-align: left; justify-content: flex-start; min-width: 0}
.stage-skills svg {width: 13px; height: 13px}
@media (max-width: 420px) {dl {grid-template-columns: minmax(0, 1fr); gap: .12rem}dd + dt {margin-top: .4rem}}
</style>
