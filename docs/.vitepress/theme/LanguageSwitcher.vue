<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vitepress'
import {
  versionsConfig,
  versionSlugMap,
  crossLangAlias,
  type LangKey,
} from '../versions'

const route = useRoute()
const router = useRouter()

const langList: LangKey[] = ['php', 'rust', 'go']

const parsed = computed(() => {
  const m = route.path.match(/^\/(php|rust|go)\/docs\/([^/?#]+)\/([^/?#]+)/)
  if (!m) return null
  return {
    lang: m[1] as LangKey,
    version: decodeURIComponent(m[2]),
    slug: m[3].replace(/\.html$/, ''),
  }
})

const currentLangConfig = computed(() =>
  parsed.value ? versionsConfig[parsed.value.lang] : null,
)

const officialUrl = computed(() => {
  if (!parsed.value) return 'https://laravel.com/docs'
  return `https://laravel.com/${parsed.value.lang}/docs/${parsed.value.version}/${parsed.value.slug}`
})

function resolveSlug(targetLang: LangKey, targetVer: string, curSlug: string): string {
  const slugs = versionSlugMap[targetLang]?.[targetVer] ?? []
  if (slugs.includes(curSlug)) return curSlug
  const alias = crossLangAlias[curSlug]?.[targetLang]
  if (alias && slugs.includes(alias)) return alias
  if (slugs.includes('installation')) return 'installation'
  return slugs[0] ?? 'installation'
}

function switchLang(targetLang: LangKey) {
  const targetVer = versionsConfig[targetLang].defaultVersion
  const slug = parsed.value
    ? resolveSlug(targetLang, targetVer, parsed.value.slug)
    : 'installation'
  router.go(`/${targetLang}/docs/${targetVer}/${slug}`)
}

function onVersionChange(event: Event) {
  if (!parsed.value) return
  const targetVer = (event.target as HTMLSelectElement).value
  if (targetVer === parsed.value.version) return
  const slug = resolveSlug(parsed.value.lang, targetVer, parsed.value.slug)
  router.go(`/${parsed.value.lang}/docs/${targetVer}/${slug}`)
}
</script>

<template>
  <div v-if="parsed && currentLangConfig" class="lv-dock">
    <!-- Row 1: Language Ecosystem Segmented Switcher (6px radius, WCAG AA contrast) -->
    <nav class="lv-lang-nav" aria-label="文档语言生态">
      <button
        v-for="id in langList"
        :key="id"
        type="button"
        :aria-current="parsed.lang === id ? 'page' : undefined"
        :class="['lv-lang-tab', { active: parsed.lang === id }]"
        @click="switchLang(id)"
      >
        <span v-if="parsed.lang === id" class="lv-active-dot" aria-hidden="true" />
        <span>{{ versionsConfig[id].label }}</span>
      </button>
    </nav>

    <!-- Row 2: Version Selector + Official Original Link -->
    <div class="lv-ver-row">
      <div class="lv-select-box">
        <select
          id="laravel-version-select"
          class="lv-select"
          :value="parsed.version"
          aria-label="切换文档版本"
          @change="onVersionChange"
        >
          <option
            v-for="v in currentLangConfig.versions"
            :key="v.id"
            :value="v.id"
          >
            {{ v.label }}
          </option>
        </select>
        <svg class="lv-chevron" viewBox="0 0 16 16" fill="none" aria-hidden="true">
          <path d="M4.5 6.5L8 10L11.5 6.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </div>

      <a
        class="lv-orig-link"
        :href="officialUrl"
        target="_blank"
        rel="noopener noreferrer"
        title="查看 laravel.com 英文原版文档"
      >
        <span>英文版</span>
        <svg class="lv-ext" viewBox="0 0 16 16" fill="none" aria-hidden="true">
          <path d="M5.5 10.5l5-5M6.5 5.5h4v4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </a>
    </div>
  </div>
</template>

<style scoped>
.lv-dock {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px 0 16px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--lv-border);
}

.lv-lang-nav {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 3px;
  padding: 3px;
  border-radius: 7px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg-subtle);
}

.lv-lang-tab {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  height: 30px;
  border-radius: 5px;
  border: 1px solid transparent;
  background: transparent;
  font-size: 13px;
  font-weight: 500;
  color: var(--lv-ink-2);
  cursor: pointer;
  transition: background-color 140ms var(--lv-ease), color 140ms var(--lv-ease), border-color 140ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-lang-tab:hover:not(.active) {
    color: var(--lv-ink-1);
    background-color: var(--lv-bg-hover);
  }
}

.lv-lang-tab.active {
  background-color: var(--lv-bg);
  border-color: var(--lv-border);
  color: var(--lv-ink-1);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.lv-active-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background-color: var(--lv-red);
  flex-shrink: 0;
}

.lv-ver-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.lv-select-box {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
}

.lv-select {
  width: 100%;
  height: 34px;
  appearance: none;
  -webkit-appearance: none;
  padding: 0 28px 0 10px;
  border: 1px solid var(--lv-border);
  border-radius: 6px;
  background-color: var(--lv-bg);
  font-size: 13px;
  font-weight: 500;
  color: var(--lv-ink-1);
  cursor: pointer;
  transition: border-color 140ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-select:hover {
    border-color: var(--lv-border-strong);
  }
}

.lv-chevron {
  position: absolute;
  right: 8px;
  width: 14px;
  height: 14px;
  color: var(--lv-ink-3);
  pointer-events: none;
}

.lv-orig-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  height: 34px;
  padding: 0 8px 0 10px;
  border: 1px solid var(--lv-border);
  border-radius: 6px;
  background-color: var(--lv-bg);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--lv-ink-2);
  text-decoration: none;
  white-space: nowrap;
  flex-shrink: 0;
  transition: border-color 140ms var(--lv-ease), color 140ms var(--lv-ease);
}

.lv-ext {
  width: 14px;
  height: 14px;
  color: var(--lv-ink-3);
  transition: color 140ms var(--lv-ease), transform 180ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-orig-link:hover {
    border-color: var(--lv-red-border);
    color: var(--lv-red);
  }

  .lv-orig-link:hover .lv-ext {
    color: currentColor;
    transform: translate(1px, -1px);
  }
}

@media (pointer: coarse) {
  .lv-lang-tab {
    height: 36px;
  }
  .lv-select,
  .lv-orig-link {
    height: 38px;
  }
}
</style>
