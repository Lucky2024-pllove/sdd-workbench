import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { renderMermaidSVG } from 'beautiful-mermaid'

const directory = new URL('../docs/diagrams/', import.meta.url)
for (const file of readdirSync(directory).filter(name => name.endsWith('.mmd'))) {
  const source = readFileSync(new URL(file, directory), 'utf8').replaceAll('\r\n', '\n')
  // Keep diagrams readable at normal zoom and independent of external font services.
  const svg = renderMermaidSVG(source, {
    font: 'Inter', bg: '#ffffff', fg: '#283449', surface: '#f7faff', border: '#a9bedc',
    line: '#6783aa', accent: '#3269b8', muted: '#465873', padding: 20, layerSpacing: 34,
  }).replace(/@import\s+url\([^)]+\);/g, '')
    .replace(/^(<svg[^>]*?)width="([\d.]+)" height="([\d.]+)"/, (_, start, width, height) =>
      `${start}width="${Math.round(width * 1.18)}" height="${Math.round(height * 1.18)}"`)
  writeFileSync(new URL(file.replace(/\.mmd$/, '.svg'), directory), svg.trimEnd() + '\n')
}
