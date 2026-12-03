<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vitepress'
import { versionsConfig, versionSlugMap, type LangKey } from '../versions'

const route = useRoute()

const bannerInfo = computed(() => {
  const m = route.path.match(/^\/(php|rust|go)\/docs\/([^/?#]+)\/([^/?#]+)/)
  if (!m) return null
  const lang = m[1] as LangKey
  const ver = decodeURIComponent(m[2])
  const slug = m[3].replace(/\.html$/, '')
  const cfg = versionsConfig[lang]
  const entry = cfg.versions.find((v) => v.id === ver)
  if (!entry || entry.status === 'latest') return null

  const latestVer = cfg.defaultVersion
  const latestSlugs = versionSlugMap[lang]?.[latestVer] ?? []
  const targetSlug = latestSlugs.includes(slug) ? slug : 'installation'

  return {
    langLabel: `Laravel ${cfg.label}`,
    version: ver,
    status: entry.status,
    latestVer,
    latestHref: `/${lang}/docs/${latestVer}/${targetSlug}`,
  }
})
</script>

<template>
  <div v-if="bannerInfo" :class="['lv-ver-banner', bannerInfo.status]" role="status">
    <p class="lv-ver-text">
      <span v-if="bannerInfo.status === 'dev'">
        当前浏览的是 <strong>{{ bannerInfo.langLabel }} {{ bannerInfo.version }}</strong> 开发版文档。
      </span>
      <span v-else>
        当前浏览的是 <strong>{{ bannerInfo.langLabel }} {{ bannerInfo.version }}</strong> 历史版本文档。
      </span>
    </p>
    <a class="lv-ver-link" :href="bannerInfo.latestHref">
      切换至最新 {{ bannerInfo.latestVer }} →
    </a>
  </div>
</template>

<style scoped>
.lv-ver-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
  padding: 12px 16px;
  margin-bottom: 24px;
  border-radius: 8px;
  border: 1px solid var(--lv-warn-border);
  background-color: var(--lv-warn-bg);
  font-size: 13.5px;
  line-height: 1.5;
  color: var(--lv-warn-text);
}

.lv-ver-banner.dev {
  border-color: var(--lv-note-border);
  background-color: var(--lv-note-bg);
  color: var(--lv-note-text);
}

.lv-ver-text {
  margin: 0;
}

.lv-ver-link {
  font-size: 13px;
  font-weight: 600;
  color: var(--lv-red);
  text-decoration: none;
  white-space: nowrap;
}

.lv-ver-link:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}
</style>
