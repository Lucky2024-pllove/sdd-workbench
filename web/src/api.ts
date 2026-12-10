import { computed, ref, shallowRef } from 'vue'
import type { TaskWorkflow } from './workflows'

export interface Config {
  mode: 'team' | 'local'
  project: string
  root?: string
  token?: string
  allowUser?: boolean
}
export const roles = { owner: '负责人', developer: '开发者', reviewer: '评审人', viewer: '观察者' }
export const stages = { todo: '待处理', doing: '进行中', review: '待评审', done: '已完成' }
export interface Member {
  name: string
  role: keyof typeof roles
}
export interface Skill { name: string; description: string; version: string }
export interface Item {
  id: string
  title: string
  description: string
  assignee: string
  status: keyof typeof stages
  revision: number
  evidence: string
  workflow?: TaskWorkflow
  history: { actor: string; action: string; note: string; at: string }[]
}
interface State {
  me: Member
  members: Member[]
  items: Item[]
}

export const config = shallowRef<Config>()
export const projectName = computed(() => {
  const settings = config.value
  if (settings?.mode === 'local' && settings.root?.replaceAll('\\', '/').endsWith('/.local/skill-download-demo')) return 'demo'
  return settings?.project.split(/[\\/]/).filter(Boolean).pop() || ''
})
export const state = shallowRef<State>()
export const busy = ref(false)
export const error = ref('')
let token = ''

export function logout() {
  token = ''
  state.value = undefined
  error.value = ''
}

async function request(path: string, data?: unknown, method = data ? 'POST' : 'GET'): Promise<Response> {
  const headers = new Headers()
  if (token) headers.set('Authorization', 'Bearer ' + token)
  if (data) headers.set('Content-Type', 'application/json')
  const response = await fetch('/api/' + path, {
    headers, method, body: JSON.stringify(data), cache: 'no-store', redirect: 'error',
  })
  if (response.status === 401 && config.value?.mode === 'team') logout()
  if (!response.ok) {
    const result = await response.json().catch(() => null)
    const detail = result?.detail
    if (Array.isArray(detail)) throw new Error(detail.map(e => e.loc.join('.') + ' ' + e.msg).join('，'))
    throw new Error(detail || '请求失败，状态码 ' + response.status)
  }
  return response
}

export async function api<T>(path: string, data?: unknown, method?: string): Promise<T> {
  return (await request(path, data, method)).json()
}

export async function download(path: string, name: string) {
  const url = URL.createObjectURL(await (await request(path)).blob())
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 30000)
}

export async function run(job: () => Promise<void>) {
  if (busy.value) return
  error.value = ''
  busy.value = true
  try {
    await job()
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : '请求失败，请稍后重试。'
  } finally {
    busy.value = false
  }
}

export async function refresh() {
  state.value = await api<State>('state')
}

export async function connect(key = '') {
  token = key
  if (!config.value || config.value.mode === 'local') {
    const { token: localKey, ...settings } = await api<Config>('config')
    config.value = settings
    if (settings.mode === 'team') return
    token = localKey || ''
  }
  await refresh()
}
