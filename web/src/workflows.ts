import routes from '../../assets/shared/workflows/routes.json'
import guide from '../../src/my_ai_project_spec/guide.json'

export const workflowModes = {
  light: { label: '轻量', description: '局部改动或缺陷修复，先复现问题，再验证修复。' },
  standard: { label: '标准', description: '常规功能迭代，从本次需求变化开始，按影响范围补齐设计。' },
  full: { label: '完整', description: '新项目、复杂业务或高风险变更，逐阶段核对规格、评审和验收依据。' },
}
export const workflowRoutes = routes.modes
export const riskTriggers = routes.riskTriggers

type WorkflowMode = keyof typeof workflowModes
type StageName = keyof typeof guide.steps
interface StageGuide {
  input: string
  output: string
  skills: readonly string[]
}

const stages: Record<StageName, StageGuide> = guide.steps

export interface TaskWorkflow { mode: WorkflowMode; stage: string; pending_inputs?: string }

export function stageGuide(name: string) {
  return Object.hasOwn(stages, name) ? stages[name as StageName] : undefined
}

export function stagesForSkill(name: string) {
  return Object.entries(stages).filter(([, step]) => step.skills.includes(name)).map(([stage]) => stage)
}

interface StartingPoint {
  label: string
  normal: TaskWorkflow
  highRisk: StageName
}

export const startingPoints = {
  project: { label: '刚接入项目，需要建立工程规范', normal: { mode: 'full', stage: '初始化与章程' }, highRisk: '初始化与章程' },
  idea: { label: '只有目标或初步想法', normal: { mode: 'full', stage: '需求及评审' }, highRisk: '需求及评审' },
  requirements: { label: '已有确认的需求', normal: { mode: 'full', stage: '原型及评审' }, highRisk: '原型及评审' },
  prd: { label: '已有 PRD，需要技术设计', normal: { mode: 'standard', stage: '适用设计' }, highRisk: '技术及数据设计评审' },
  design: { label: '已有评审通过的技术方案', normal: { mode: 'standard', stage: '测试计划' }, highRisk: '测试计划用例及评审' },
  bug: { label: '需要修复一个明确的缺陷', normal: { mode: 'light', stage: '复现与影响' }, highRisk: '需求及评审' },
} satisfies Record<string, StartingPoint>

export function recommendStage(start: keyof typeof startingPoints, highRisk: boolean): TaskWorkflow {
  const choice = startingPoints[start]
  return highRisk ? { mode: 'full', stage: choice.highRisk } : choice.normal
}
