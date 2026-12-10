<script setup lang="ts">
import { ref } from 'vue'
import { KeyRound, Plus, Users, UserMinus } from 'lucide-vue-next'
import { api, busy, refresh, roles, run, state, type Member } from './api'
import Modal from './Modal.vue'
const inviting = ref(false)
const name = ref('')
const role = ref<Member['role']>('developer')
const key = ref('')
const revoking = ref('')
function invite() {
  run(async () => {
    const created = await api<{token: string}>('members', { name: name.value.trim(), role: role.value })
    key.value = created.token
    inviting.value = false
    await refresh()
  })
}
function revoke() {
  run(async () => {
    await api('members/' + encodeURIComponent(revoking.value), undefined, 'DELETE')
    revoking.value = ''
    await refresh()
  })
}
</script>
<template>
  <div class="toolbar">
    <p>查看项目角色与访问权限。</p>
    <button v-if="state!.me.role === 'owner'" class="primary" @click="inviting = true; name = ''; role = 'developer'"><Plus />添加成员</button>
  </div>
  <section class="panel stack"><h2><Users />成员列表 <span class="badge">{{ state!.members.length }}</span></h2>
    <ul class="members"><li v-for="member in state!.members" :key="member.name">
      <span class="avatar">{{ member.name[0].toUpperCase() }}</span><strong>{{ member.name }}</strong><span class="badge">{{ roles[member.role] }}</span>
      <button v-if="state!.me.role === 'owner' && member.role !== 'owner'" class="link" @click="revoking = member.name"><UserMinus />撤销访问</button>
    </li></ul>
  </section>
  <Modal v-if="inviting" title="添加项目成员" @close="inviting = false"><form class="stack" @submit.prevent="invite">
    <label>成员名称<input v-model.trim="name" required autofocus></label>
    <label>项目角色<select v-model="role"><option value="developer">开发者</option><option value="reviewer">评审人</option><option value="viewer">观察者</option></select></label>
    <button class="primary self-end" :disabled="busy || !name"><KeyRound />创建访问令牌</button>
  </form></Modal>
  <Modal v-if="key" title="成员访问令牌" @close="key = ''"><div class="stack">
    <p>请将此令牌私下交给 {{ name }}。关闭后无法再次查看。</p><textarea readonly :value="key" aria-label="新成员访问令牌" rows="3"></textarea>
    <button class="primary self-end" @click="key = ''">完成交接</button>
  </div></Modal>
  <Modal v-if="revoking" title="撤销成员访问" @close="revoking = ''"><p>撤销 {{ revoking }} 的令牌后，该成员将无法继续访问当前项目。</p>
    <button class="danger" :disabled="busy" @click="revoke">确认撤销</button>
  </Modal>
</template>
