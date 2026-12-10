<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { X } from 'lucide-vue-next'
import { busy, error } from './api'
defineProps<{ title: string }>()
const emit = defineEmits<{ close: [] }>()
const modal = ref<HTMLDialogElement>()
onMounted(() => {
  error.value = ''
  modal.value?.showModal()
})
function close() {
  if (!busy.value) {
    error.value = ''
    emit('close')
  }
}
</script>

<template>
  <dialog ref="modal" aria-labelledby="modal-heading" @cancel.prevent="close">
    <div class="row">
      <h2 id="modal-heading">{{ title }}</h2>
      <button class="icon" aria-label="关闭" :disabled="busy" @click="close"><X /></button>
    </div>
    <slot />
    <p v-if="error" class="problem" role="alert">{{ error }}</p>
  </dialog>
</template>

<style scoped>
dialog {overflow-wrap: anywhere; color: var(--text); background: var(--surface); border: 1px solid var(--line); border-radius: 13px; width: min(calc(100% - 28px), 550px); max-height: calc(100dvh - 48px); overflow: auto; padding: 24px; box-shadow: 0 24px 80px rgb(35 45 62 / 14%)}
dialog::backdrop {background: rgb(35 45 62 / 24%)}
dialog > .row h2 {font-size: var(--font-title)}
dialog > .row {padding-bottom: 14px; margin-bottom: 18px; border-bottom: 1px solid var(--line)}
dialog > .problem {margin-top: 12px}
</style>
