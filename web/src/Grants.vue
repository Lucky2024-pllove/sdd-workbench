<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ShieldCheck } from 'lucide-vue-next'
import { api, busy, run, state } from './api'
import type { Grant } from './grants'
import { grantLabels } from './grants'

const props = defineProps<{ endpoint: string; scope: string[]; grants: Grant[] }>()
const emit = defineEmits<{ changed: [grants: Grant[]] }>()
const person = ref('')
const action = ref<Grant['action']>('read')
const full = ref(false)
const selected = ref<string[]>([])
const expires = ref('')
const pending = ref('')
const owner = computed(() => state.value!.me.role === 'owner')
const members = computed(() => state.value!.members.filter(m => m.role !== 'owner' && (action.value !== 'review' || m.role === 'reviewer')))
watch(action, () => { full.value = false; selected.value = []; person.value = '' })

function reload() {
  return api<Grant[]>(props.endpoint).then(records => emit('changed', records))
}
function add() {
  run(async () => {
    const until = new Date(expires.value)
    if (!Number.isFinite(until.getTime()) || until.getTime() <= Date.now()) throw new Error('请选择未来的到期时间。')
    await api(props.endpoint, {
      subject: person.value, action: action.value, expires: until.toISOString(),
      scope: full.value ? ['*'] : selected.value,
    })
    await reload()
    person.value = ''; selected.value = []; expires.value = ''; full.value = false
  })
}
function revoke(id: string) {
  run(async () => {
    await api(props.endpoint + '/' + encodeURIComponent(id), undefined, 'DELETE')
    pending.value = ''
    await reload()
  })
}
</script>
<template>
  <details class="grant-panel">
    <summary><ShieldCheck />{{ owner ? '管理版本授权' : '我的版本授权' }} <span class="badge">{{ grants.length }}</span></summary>
    <div class="stack">
      <form v-if="owner" class="stack" @submit.prevent="add">
        <label>授权操作<select v-model="action" aria-label="授权操作">
          <option v-for="(label, key) in grantLabels" :key="key" :value="key">{{ label }}</option>
        </select></label>
        <label>授予成员<select v-model="person" aria-label="授予成员" required><option disabled value="">选择成员</option>
          <option v-for="member in members" :key="member.name" :value="member.name">{{ member.name }}</option>
        </select></label>
        <label v-if="action !== 'review'" class="check"><input v-model="full" type="checkbox">整份文档（含完整正文）</label>
        <fieldset v-if="!full"><legend>授权条款</legend>
          <div class="choices"><label v-for="id in scope.filter(id => id !== '*')" :key="id" class="choice">
            <input v-model="selected" type="checkbox" :value="id">{{ id }}</label></div>
        </fieldset>
        <label>到期时间（本地时间）<input v-model="expires" type="datetime-local" required></label>
        <button class="primary self-end" :disabled="busy || !person || !expires || (!full && !selected.length)">发放授权</button>
      </form>
      <section><h4>授权记录</h4>
        <ul class="file-list"><li v-for="record in grants" :key="record.id">
          <div><strong>{{ record.subject }} · {{ grantLabels[record.action] }}</strong>
            <small>{{ record.scope.includes('*') ? '整份文档' : record.scope.join('、') }} · {{ record.revoked ? '已撤销' : Date.parse(record.expires) <= Date.now() ? '已到期' : '有效' }}</small>
            <small>到期 {{ record.expires }}</small>
            <template v-if="owner && !record.revoked">
              <button v-if="pending !== record.id" class="link" :disabled="busy" @click="pending = record.id">撤销授权</button>
              <div v-else class="actions"><button class="link" :disabled="busy" @click="pending = ''">取消</button>
                <button class="danger" :disabled="busy" @click="revoke(record.id)">确认撤销授权</button></div>
            </template>
          </div>
        </li></ul>
        <small v-if="!grants.length">没有已发放的授权。</small>
      </section>
    </div>
  </details>
</template>
