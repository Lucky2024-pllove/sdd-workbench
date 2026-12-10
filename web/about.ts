import { readFileSync } from 'node:fs'
import { basename, dirname, posix, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import MarkdownIt from 'markdown-it'
import type { Plugin } from 'vite'

const root = fileURLToPath(new URL('../', import.meta.url))
// Only explicitly selected project documentation goes into the workbench.
const sources = [
  'docs/workbench-guide.md', 'docs/workbench-guide.en.md', 'assets/shared/references/ontology.md', 'docs/skills.md',
  'docs/installer.md', 'docs/deployment.md', 'docs/host-validation.md', 'docs/blobs.md', 'examples/README.md',
  'docs/verification.md', 'docs/migration.md', 'CHANGELOG.md', 'LICENSE',
]
const routes = new Map(sources.map(source => [source, source === 'docs/workbench-guide.md' ? 'index.html'
  : source === 'docs/workbench-guide.en.md' ? 'README.en.html'
  : source === 'examples/README.md' ? 'examples.html' : basename(source, '.md') + '.html']))
const md = new MarkdownIt({ html: false }).enable('table')
const escape = md.utils.escapeHtml

const example = 'examples.html#在工作台查看验证码登录的-skill-产物'

function introduction() {
  return `<section class="intro" aria-labelledby="intro-title">
    <div class="intro-wrap">
      <div class="intro-copy">
        <h1 id="intro-title">让 AI 按规格交付，<br>让评审有据可查</h1>
        <p>用 10 个可独立安装的 Skill，把需求、设计、代码和验收证据串起来。个人可以在本地使用，团队可以在线交接和评审。</p>
        <div class="intro-actions">
          <a class="intro-primary" href="${example}">查看交付示例 <span aria-hidden="true">→</span></a>
          <a class="intro-secondary" href="#windows-快速开始">本地快速开始</a>
        </div>
        <div class="intro-command"><code>sdd web --root "项目目录"</code><span>安装后打开本地工作台</span></div>
      </div>
      <div class="case-preview" aria-label="验证码登录示例的交付记录">
        <div class="case-header"><strong>验证码登录</strong><span>交付示例</span></div>
        <ol class="case-steps">
          <li><span class="case-code">AC-01</span><div><strong>需求</strong><small>并发提交同一有效码，只有一个请求成功</small></div></li>
          <li><span class="case-code">设计</span><div><strong>开发规格</strong><small>用条件更新和唯一约束保证单次授权</small></div></li>
          <li><span class="case-code">TC-01</span><div><strong>验收</strong><small>核对一次消费和一条授权记录</small></div></li>
          <li><span class="case-code">REV-01</span><div><strong>评审</strong><small>追到验收证据，记录目标数据库的待复验项</small></div></li>
        </ol>
      </div>
    </div>
  </section>`
}

function render(source: string) {
  const landing = source === 'docs/workbench-guide.md'
  const env = {}
  const text = readFileSync(resolve(root, source), 'utf8')
  const tokens = md.parse(source === 'LICENSE' ? '# MIT License\n\n' + text : text, env)
  const toc: string[] = []
  let title = source
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index]
    if (token.type === 'heading_open') {
      const label = tokens[index + 1].content
      if (token.tag === 'h1') {
        title = label
        if (landing) {
          token.hidden = tokens[index + 2].hidden = true
          tokens[index + 1].content = ''
          tokens[index + 1].children = []
        }
      }
      const id = label.trim().toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s+/g, '-')
      token.attrSet('id', id)
      if (token.tag === 'h2') toc.push(`<a href="#${escape(id)}">${escape(label)}</a>`)
    }
    const image = token.children?.[0]
    if (token.type === 'inline' && token.children?.length === 1 && image?.type === 'image') {
      const path = posix.join(posix.dirname(source), image.attrGet('src') ?? '')
      if (!/^docs\/diagrams\/[a-z-]+\.svg$/.test(path)) continue
      const bytes = readFileSync(resolve(root, path)).toString('base64')
      const diagram = readFileSync(resolve(root, path.replace(/\.svg$/, '.mmd')), 'utf8')
      tokens[index - 1].hidden = tokens[index + 1].hidden = true
      token.type = 'html_block'
      token.content = `<figure class="diagram"><div tabindex="0" role="region" aria-label="${escape(image.content)}">
        <img alt="${escape(image.content)}" src="data:image/svg+xml;base64,${bytes}"></div>
        <details><summary>查看 Mermaid 图源</summary><pre>${escape(diagram)}</pre></details></figure>`
      continue
    }
    const children = token.children ?? []
    for (let i = 0; i < children.length; i++) {
      const link = children[i]
      if (link.type !== 'link_open') continue
      const href = link.attrGet('href') ?? ''
      if (/^(?:https?:\/\/|#|mailto:)/i.test(href)) continue
      const [path, anchor] = href.split('#')
      const target = posix.normalize(posix.join(dirname(source).replaceAll('\\', '/'), decodeURIComponent(path)))
      const route = target === 'README.md' ? 'index.html' : routes.get(target)
      if (route) link.attrSet('href', route + (anchor ? '#' + anchor : ''))
      else {
        // Repository-only references remain identifiable in an offline distribution.
        link.type = 'text'
        link.content = ''
        const close = children.slice(i + 1).find(child => child.type === 'link_close')
        if (close) { close.type = 'text'; close.content = `（仓库文件 ${target}）` }
      }
    }
  }
  const en = source === 'docs/workbench-guide.en.md'
  return `<!doctype html>
<html lang="${en ? 'en' : 'zh-CN'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title === 'SDD Workbench' ? 'SDD Workbench' : escape(title) + ' · SDD Workbench'}</title><link rel="stylesheet" href="about.css"></head>
<body><a class="skip-link" href="#main">跳到主要内容</a>
<header class="site-header"><div class="site-wrap">
  <a class="site-brand" href="index.html"><span class="brand-mark" aria-hidden="true">SDD</span>SDD Workbench</a>
  <nav class="site-nav" aria-label="主导航">
    <a class="site-deploy" href="deployment.html">部署指南</a>
    <a class="workbench-link" href="installer.html">安装指南</a>
  </nav>
</div></header>
<main id="main" tabindex="-1">${landing ? introduction() : ''}
<div class="doc-layout"><nav class="doc-nav" aria-label="章节目录"><strong>${en ? 'Contents' : '本页目录'}</strong>${toc.join('')}</nav>
<article${landing ? ' id="sdd-workbench"' : ''}>${md.renderer.render(tokens, md.options, env)}</article></div></main></body></html>`
}

export function aboutPages(): Plugin {
  const stylesheet = fileURLToPath(new URL('./about.css', import.meta.url))
  function content(name: string) {
    if (name === 'about.css') return readFileSync(stylesheet, 'utf8')
    for (const [source, route] of routes) if (route === name) return render(source)
  }
  return {
    name: 'project-readme',
    configureServer(server) {
      server.middlewares.use('/about', (req, res, next) => {
        const path = req.url?.split('?')[0]
        const name = path === '/' ? 'index.html' : path?.slice(1)
        const body = name && content(name)
        if (!body) return next()
        res.setHeader('Content-Type', name.endsWith('.css') ? 'text/css; charset=utf-8' : 'text/html; charset=utf-8')
        res.end(body)
      })
    },
    generateBundle() {
      for (const source of sources) this.addWatchFile(resolve(root, source))
      this.addWatchFile(resolve(root, 'docs/diagrams'))
      this.addWatchFile(stylesheet)
      for (const name of [...routes.values(), 'about.css']) {
        this.emitFile({ type: 'asset', fileName: 'about/' + name, source: content(name)! })
      }
    },
  }
}
