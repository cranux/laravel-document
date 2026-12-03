import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import Layout from './Layout.vue'
import HomePage from './HomePage.vue'
import { versionsConfig, type LangKey } from '../versions'
import './custom.css'

function resolveUnversionedRedirect(path: string): string | null {
  const m = path.match(/^\/(php|rust|go)\/docs\/?([^/?#]*)(\/?)(.*)$/)
  if (!m) return null
  const lang = m[1] as LangKey
  const seg = decodeURIComponent(m[2] || '')
  const rest = m[4] || ''
  const cfg = versionsConfig[lang]
  if (!cfg) return null

  const knownVersions = new Set(cfg.versions.map((v) => v.id))
  if (!seg) {
    return `/${lang}/docs/${cfg.defaultVersion}/installation`
  }
  if (knownVersions.has(seg)) {
    if (!rest) {
      return `/${lang}/docs/${seg}/installation`
    }
    return null
  }
  const cleanSlug = seg.replace(/\.html$/, '')
  return `/${lang}/docs/${cfg.defaultVersion}/${cleanSlug}${rest ? '/' + rest : ''}`
}

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app, router }) {
    app.component('HomePage', HomePage)

    if (typeof window === 'undefined') return
    const checkAndRedirect = (to: string) => {
      try {
        const url = new URL(to, window.location.origin)
        const target = resolveUnversionedRedirect(url.pathname)
        if (target) {
          router.go(target + url.search + url.hash)
          return false
        }
      } catch {
        // ignore malformed URLs
      }
      return true
    }

    router.onBeforeRouteChange = (to) => checkAndRedirect(to)
    checkAndRedirect(window.location.href)
  },
} satisfies Theme
