<script setup lang="ts">
import { onMounted, onBeforeUnmount } from 'vue'
import DefaultTheme from 'vitepress/theme'
import LanguageSwitcher from './LanguageSwitcher.vue'
import VersionBanner from './VersionBanner.vue'

const { Layout } = DefaultTheme

/* Long outlines (e.g. 路由 has 30+ entries) overflow the fixed aside, and
   VitePress never scrolls it — so the highlighted entry drifts out of view
   while reading. Keep the active link inside the aside's visible band. */
let timer: ReturnType<typeof setTimeout> | undefined

function keepActiveOutlineVisible() {
  const aside = document.querySelector<HTMLElement>('.VPDoc .aside-container')
  const active = aside?.querySelector<HTMLElement>('.outline-link.active')
  if (!aside || !active || aside.scrollHeight <= aside.clientHeight) return

  const box = aside.getBoundingClientRect()
  const link = active.getBoundingClientRect()
  const band = Math.min(120, box.height / 4)
  if (link.top >= box.top + band && link.bottom <= box.bottom - band) return

  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  aside.scrollTo({
    top: aside.scrollTop + (link.top - box.top) - box.height / 3,
    behavior: reduce ? 'auto' : 'smooth',
  })
}

function onScroll() {
  clearTimeout(timer)
  timer = setTimeout(keepActiveOutlineVisible, 160)
}

onMounted(() => window.addEventListener('scroll', onScroll, { passive: true }))
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  clearTimeout(timer)
})
</script>

<template>
  <Layout>
    <template #sidebar-nav-before>
      <LanguageSwitcher />
    </template>
    <template #doc-before>
      <VersionBanner />
    </template>
  </Layout>
</template>
