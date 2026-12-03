import { defineConfig } from 'vitepress'
import { sidebar } from './sidebar'
import { versionsConfig } from './versions'

const phpVer = versionsConfig.php.defaultVersion
const rustVer = versionsConfig.rust.defaultVersion
const goVer = versionsConfig.go.defaultVersion

export default defineConfig({
  lang: 'zh-CN',
  title: 'Laravel 中文文档',
  description: `Laravel 官方文档中文站 — 完整覆盖 PHP ${phpVer}、Rust ${rustVer} 与 Go ${goVer} 三语言生态，支持多版本切换`,
  cleanUrls: true,
  ignoreDeadLinks: true,
  head: [
    ['meta', { name: 'theme-color', content: '#F53003' }],
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/laravel-logo.svg' }],
    ['link', { rel: 'preconnect', href: 'https://fonts.googleapis.com' }],
    ['link', { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' }],
    [
      'link',
      {
        rel: 'stylesheet',
        href: 'https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap',
      },
    ],
  ],
  markdown: {
    lineNumbers: false,
    theme: {
      light: 'github-light',
      dark: 'github-dark',
    },
    container: {
      noteLabel: '注意',
      tipLabel: '提示',
      warningLabel: '警告',
      importantLabel: '重要',
      cautionLabel: '谨慎',
      infoLabel: '说明',
      dangerLabel: '危险',
      detailsLabel: '详细信息',
    },
    languageAlias: {
      env: 'dotenv',
      htaccess: 'apache',
      conf: 'nginx',
      console: 'bash',
      cron: 'bash',
      blade_php: 'php',
    },
    config(md) {
      const defaultCodeInline = md.renderer.rules.code_inline!
      md.renderer.rules.code_inline = (tokens, idx, options, env, self) => {
        const rendered = defaultCodeInline(tokens, idx, options, env, self)
        if (rendered.includes('{{') || rendered.includes('}}')) {
          return rendered.replace('<code', '<code v-pre')
        }
        return rendered
      }
      const defaultCodeBlock = md.renderer.rules.code_block!
      md.renderer.rules.code_block = (tokens, idx, options, env, self) => {
        const rendered = defaultCodeBlock(tokens, idx, options, env, self)
        return rendered.replace('<pre>', '<pre v-pre>')
      }
      const alertLabels: Record<string, string> = {
        note: '注意',
        info: '说明',
        tip: '提示',
        warning: '警告',
        important: '重要',
        caution: '谨慎',
        danger: '危险',
      }
      md.renderer.rules.github_alert_open = (tokens, idx) => {
        const { title, type } = tokens[idx].meta as { title: string; type: string }
        const key = String(type || title || '').toLowerCase()
        const zhTitle = alertLabels[key] ?? title
        return `<div class="${key} custom-block github-alert"><p class="custom-block-title">${zhTitle}</p>\n`
      }
    },
  },
  themeConfig: {
    logo: '/laravel-logo.svg',
    siteTitle: 'Laravel 中文文档',
    nav: [
      { text: `PHP ${phpVer}`, link: `/php/docs/${phpVer}/installation`, activeMatch: '^/php/' },
      { text: `Rust ${rustVer}`, link: `/rust/docs/${rustVer}/installation`, activeMatch: '^/rust/' },
      { text: `Go ${goVer}`, link: `/go/docs/${goVer}/installation`, activeMatch: '^/go/' },
      {
        text: '官方原版',
        items: [
          { text: 'Laravel PHP 官方文档', link: 'https://laravel.com/php/docs/routing' },
          { text: 'Laravel Rust 官方文档', link: 'https://laravel.com/rust/docs/routing' },
          { text: 'Laravel Go 官方文档', link: 'https://laravel.com/go/docs/routing' },
        ],
      },
    ],
    sidebar,
    outline: {
      level: [2, 3],
      label: '本页目录',
    },
    docFooter: {
      prev: '上一篇',
      next: '下一篇',
    },
    darkModeSwitchLabel: '外观主题',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
    sidebarMenuLabel: '文档导航',
    returnToTopLabel: '返回顶部',
    search: {
      provider: 'local',
      options: {
        translations: {
          button: {
            buttonText: '搜索文档',
            buttonAriaLabel: '搜索文档',
          },
          modal: {
            noResultsText: '未找到相关文档',
            resetButtonTitle: '清除查询条件',
            footer: {
              selectText: '选择',
              navigateText: '切换',
              closeText: '关闭',
            },
          },
        },
      },
    },
    footer: {
      message: `基于 Laravel 官方 PHP ${phpVer} · Rust ${rustVer} · Go ${goVer} 文档翻译整理`,
      copyright: 'Laravel is a Trademark of Laravel Holdings Inc.',
    },
  },
})
