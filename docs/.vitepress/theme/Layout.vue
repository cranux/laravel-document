<script setup lang="ts">
import DefaultTheme from 'vitepress/theme'
import LanguageSwitcher from './LanguageSwitcher.vue'
import VersionBanner from './VersionBanner.vue'

const { Layout } = DefaultTheme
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
