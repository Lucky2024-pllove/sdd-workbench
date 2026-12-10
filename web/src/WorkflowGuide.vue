<script setup lang="ts">
import { computed, ref } from 'vue'
import { ArrowDown, ArrowUpRight, BookOpen, ChevronDown, Workflow } from 'lucide-vue-next'
import { config } from './api'
import Modal from './Modal.vue'
import { riskTriggers, stageGuide, workflowModes as modes, workflowRoutes } from './workflows'

defineEmits<{ close: []; locate: [name: string] }>()
const mode = ref<keyof typeof modes>('full')
const instructions = ref(false)
const expanded = ref(0)
const local = computed(() => config.value?.mode === 'local')
const steps = computed(() => workflowRoutes[mode.value].map(name => ({ name, ...stageGuide(name)! })))
</script>

<template>
  <Modal class="guide" title="流程指南" @close="$emit('close')">
    <div class="guide-tabs" role="group" aria-label="指南内容">
      <button :aria-pressed="!instructions" @click="instructions = false"><Workflow />项目流程图</button>
      <button :aria-pressed="instructions" @click="instructions = true"><BookOpen />使用说明</button>
    </div>
    <section v-if="!instructions" class="route">
      <div class="modes" role="group" aria-label="流程模式">
        <button v-for="(option, key) in modes" :key="key" :aria-pressed="mode === key"
          @click="mode = key; expanded = 0">{{ option.label }}</button>
      </div>
      <p>{{ modes[mode].description }}</p>
      <ol class="flow" aria-label="研发流程">
        <li v-for="(step, index) in steps" :key="step.name">
          <ArrowDown v-if="index" class="arrow" aria-hidden="true" />
          <div class="node">
            <button class="step" :aria-expanded="expanded === index" @click="expanded = expanded === index ? -1 : index">
              <span>{{ step.name }}</span><ChevronDown aria-hidden="true" />
            </button>
            <div v-if="expanded === index" class="details">
              <dl>
                <dt>输入</dt><dd>{{ step.input }}</dd>
                <dt>交付</dt><dd>{{ step.output }}</dd>
              </dl>
              <div v-if="step.skills.length" class="skills">
                <template v-for="name in step.skills" :key="name">
                  <button class="skill-link" :aria-label="(local ? '在安装目录查看 ' : '在下载目录查看 ') + name"
                    @click="$emit('locate', name)">{{ name }}<ArrowUpRight /></button>
                </template>
              </div>
            </div>
          </div>
        </li>
      </ol>
      <p v-if="mode !== 'full'" class="risk">涉及{{ riskTriggers.join('、') }}时，请切换到完整流程。</p>
    </section>
    <section v-else class="instructions">
      <template v-if="local">
        <h3>接入本地项目</h3>
        <p>本地安装直接写入「项目配置」显示的项目目录。若目标项目在另一台电脑，可在「Skill 下载」取包，按该页的客户端路径安装。</p>
        <ol>
          <li>在「项目配置」选择「初始化项目」，预览并应用。对照现有约定审阅 <code>.sdd/candidates/</code> 下的三份规范候选。</li>
          <li>选择「安装 Skill」，勾选客户端和需要的 Skill。也可以在流程图展开某个阶段，点击 Skill 名称在目录中定位。</li>
          <li>预览文件路径，处理冲突后应用方案。保存备份事务编号，在「安装诊断」检查已安装的版本与路径。</li>
        </ol>
      </template>
      <template v-else>
        <h3>接入团队项目</h3>
        <h3>管理员部署</h3>
        <p>在服务器部署一个团队实例，配置项目名、数据库、负责人令牌和 HTTPS 访问地址。负责人登录后创建成员、分配任务，分别交付网址和个人令牌。<a href="/about/deployment.html" target="_blank" rel="noopener">查看部署指南</a></p>
        <h3>成员安装与交接</h3>
        <ol>
          <li>使用自己的令牌登录，打开「工作项」选择任务，点击「开始处理」。只使用独立 Skill 时，开发电脑上准备好对应 Agent 客户端即可。</li>
          <li>在网站「Skill 下载」选择目标客户端，点击对应岗位的「下载 ZIP」。WorkBuddy 用「技能 → 添加技能 → 上传技能」导入，其他客户端按该页显示的项目目录解压。</li>
          <li>在成员电脑从目标项目打开新会话，按名称选择 Skill，提供任务材料。把输出登记到「产物版本」，在「工作项」粘贴版本证据并提交。评审人刷新后可查看待评审项和相应版本。</li>
          <li>在「工作项」检查负责人和最新状态。遇到版本冲突时刷新并核对已有提交，再继续操作。</li>
        </ol>
      </template>
      <h3>在客户端调用 Skill</h3>
      <p><a href="/about/skills.html#项目工作流程图" target="_blank" rel="noopener">查看完整研发流程图</a> · <a href="/about/skills.html#团队交接与评审" target="_blank" rel="noopener">查看团队交接时序</a></p>
      <p>从目标项目打开新会话。在 Codex 输入 <code>$</code> 选择 Skill，在 Claude Code、Cursor 或 Copilot 的斜杠菜单中查找对应名称。检查实际加载路径后，提供材料、范围和期望交付物。</p>
      <blockquote>例如，选择 <code>my-requirements-specification</code>，输入「请把登录验证码只能成功使用一次整理成需求草案，写出并发提交和重复请求的验收条件，标出待确认项。」</blockquote>
      <p>WorkBuddy 用户从安装时选择的项目目录新建任务，在技能选择器中查找 <code>my-</code> 名称。使用独立 ZIP 时，打开「技能 → 添加技能 → 上传技能」，选择目标包并确认已启用。</p>
      <h3>评审与归档</h3>
      <ol>
        <li>在「产物版本」登记正文和上游引用，复制该版本的证据引用。受限内容需按版本和条款授权。</li>
        <li>将 <code>产物ID@版本#完整摘要</code> 单独写入工作项的交接证据，提交实际测试结果。{{ local ? '个人自审需注明执行人。' : '由其他获授权成员独立评审产物和工作项。' }}</li>
        <li>评审退回时修订并复测。通过后，负责人选择已完成的验收工作项，填写接收依据，归档有效版本并下载交付包。</li>
      </ol>
    </section>
  </Modal>
</template>

<style scoped>
.guide {width: min(680px, calc(100% - 24px)); max-height: min(88dvh, 880px); padding: clamp(16px, 3vw, 28px)}
.guide[open] {display: flex; flex-direction: column}
.route, .instructions {overflow-y: auto; overscroll-behavior: contain; scrollbar-width: thin; padding: 6px 10px 6px 4px}
.instructions h3:first-child {margin-top: 0}
.guide-tabs, .guide :deep(.row) {flex-shrink: 0}
@media (max-height: 420px) {
  .guide[open] {display: block}
  .route, .instructions {overflow: visible}
}
.guide-tabs, .modes, .skills {display: flex; gap: 6px; flex-wrap: wrap}
.guide-tabs {border-bottom: 1px solid var(--line); margin-bottom: 20px; gap: 20px}
.guide-tabs button {font-size: var(--font-body); padding: 4px 0 12px; color: var(--muted); border-radius: 0}
.guide-tabs [aria-pressed=true] {color: var(--accent-hover); box-shadow: inset 0 -2px var(--accent)}
.modes {display: inline-flex; border-radius: 8px; padding: 4px; background: var(--subtle); margin-bottom: 10px}
.modes button {font-size: var(--font-note); padding: 7px 20px; font-weight: 500}
.modes [aria-pressed=true] {color: var(--accent-hover); background: var(--surface); box-shadow: 0 1px 3px #26364f24}
.route p, .instructions, .details {font-size: var(--font-body); line-height: 1.75}
.flow {list-style: none; padding: 0; margin: 18px 0 0}
.arrow {display: block; height: 21px; width: 16px; margin: 1px auto; color: var(--muted)}
.node {border: 1px solid var(--line); border-radius: 9px}
.node:has([aria-expanded=true]) {border-color: var(--accent-border)}
.step {width: 100%; justify-content: space-between; text-align: left; padding: 12px 16px; font-size: var(--font-body); color: var(--ink)}
.step:hover {background: var(--canvas)}
.step[aria-expanded=true] {color: var(--accent-hover)}
.step[aria-expanded=true] svg {transform: rotate(180deg)}
.details {padding: 0 16px 15px; font-size: var(--font-note)}
.details dl {display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 5px 14px}
.details dd {font-weight: 400}
.skills {margin-top: 12px}
.skills code, .skill-link {padding: 5px 8px; max-width: 100%; font-size: var(--font-note); border-radius: 5px; background: var(--subtle)}
.skill-link {background: var(--accent-soft); color: var(--accent-hover); gap: 3px; text-align: left}
.skill-link svg {width: 14px; height: 14px}
.skill-link:hover {text-decoration: underline}
.risk {margin-top: 16px}
.instructions h3 {font-size: var(--font-section); margin: 20px 0 8px}
.instructions ol {padding-left: 1.5em}
.instructions li + li {margin-top: 8px}
.instructions blockquote {background: var(--canvas); margin: 12px 0; padding: 12px 16px; border-left: 2px solid var(--accent-border)}
@media (max-width: 400px) {
  .guide-tabs {gap: 12px}
  .guide-tabs button {gap: 4px}
  .modes button {padding-inline: 15px}
  .details {padding-inline: 10px}
}
</style>
