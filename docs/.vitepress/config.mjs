import { defineConfig } from 'vitepress'

// An image alone in its paragraph becomes a figure; its alt text is the caption.
function figures(md) {
  md.core.ruler.push('figures', (state) => {
    const t = state.tokens
    for (let i = 1; i < t.length - 1; i++) {
      const inl = t[i]
      if (t[i - 1].type !== 'paragraph_open' || inl.type !== 'inline' || t[i + 1].type !== 'paragraph_close') continue
      if (inl.children.length !== 1 || inl.children[0].type !== 'image') continue
      const img = inl.children[0]
      const cap = md.utils.escapeHtml(img.children.map((c) => (c.type === 'softbreak' ? ' ' : c.content)).join(''))
      t[i - 1].tag = 'figure'
      t[i + 1].tag = 'figure'
      inl.children.push(Object.assign(new state.Token('html_inline', '', 0), { content: `<figcaption>${cap}</figcaption>` }))
    }
  })
}

const chapters = [
  ['01-overview', '1 Overview'], ['02-conventions', '2 Terms and conventions'],
  ['03-measurement', '3 The measurement file'], ['04-sensors', '4 Sensors'], ['05-coils', '5 Coil systems'],
  ['06-processings', '6 Processings'], ['07-versions', '7 Versions and compatibility'],
]
const schemas = ['mmr-measurement-0.3', 'mmr-processing-0.3', 'mmr-coils-0.1', 'mmr-profile-mmr-0.1',
  'mmr-profile-lc-0.1', 'mmr-profile-magnetoelastic-0.1']
const base = '/MMRDataFormat/'

export default defineConfig({
  title: 'MMR Data Format',
  description: 'An open file format for measurements with wireless magnetic resonant sensors',
  base,
  head: [['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}logo.svg` }]],
  rewrites: { 'spec/README.md': 'spec/index.md', 'schema/README.md': 'schema/index.md' },
  srcExclude: ['README.md', 'node_modules/**'],
  appearance: false,
  lastUpdated: true,
  markdown: { math: true, config: (md) => md.use(figures) },
  themeConfig: {
    logo: '/logo.svg',
    nav: [
      { text: 'Specification', link: '/spec/01-overview' },
      { text: 'Schemas', link: '/schema/' },
      { text: 'PDF', link: `${base}mmr-data-format-spec.pdf`, target: '_blank' },
      { text: 'Data', link: 'https://openmmr.github.io/MMRData/' },
    ],
    sidebar: [
      { text: 'Specification · 0.3 draft', items: chapters.map(([f, t]) => ({ text: t, link: `/spec/${f}` })) },
      {
        text: 'Reference',
        items: [{ text: 'A Schema language', link: '/schema/' },
          ...schemas.map((s) => ({ text: s, link: `/schema/${s}` }))],
      },
    ],
    outline: { level: [2, 3], label: 'On this page' },
    search: { provider: 'local' },
    socialLinks: [{ icon: 'github', link: 'https://github.com/OpenMMR/MMRDataFormat' }],
    editLink: {
      pattern: ({ filePath }) => `https://github.com/OpenMMR/MMRDataFormat/edit/main/${filePath}`,
      text: 'Edit on GitHub',
    },
    footer: { message: 'Specification, schemas and examples CC BY 4.0 · code MIT' },
  },
})
