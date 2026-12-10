<script setup lang="ts">
import { computed } from 'vue'
import MarkdownIt from 'markdown-it'

const props = defineProps<{ content: string }>()
const renderer = new MarkdownIt({ html: false, linkify: false }).disable(['image', 'link', 'autolink'])
const html = computed(() => renderer.render(props.content))
</script>

<template><article class="document" v-html="html" /></template>

<style scoped>
.document {margin-block: 1rem; line-height: 1.7}
.document :deep(h1), .document :deep(h2), .document :deep(h3) {font-size: var(--font-section); margin: 1.1rem 0 .4rem; display: block}
.document :deep(p) {margin: .5rem 0; color: var(--text)}
.document :deep(ul) {list-style: disc; padding-left: 1.4rem}
.document :deep(table) {display: block; overflow: auto; border-collapse: collapse; font-size: var(--font-note)}
.document :deep(th), .document :deep(td) {border: 1px solid var(--line); padding: .4rem .55rem; text-align: left; vertical-align: top}
.document :deep(th) {background: var(--subtle)}
.document :deep(pre) {overflow-x: auto}
</style>
