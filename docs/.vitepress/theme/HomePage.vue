<script setup lang="ts">
import { ref, computed } from 'vue'
import { versionsConfig, type LangKey } from '../versions'

const phpVer = versionsConfig.php.defaultVersion
const rustVer = versionsConfig.rust.defaultVersion
const goVer = versionsConfig.go.defaultVersion

const activeLang = ref<LangKey>('php')
const copied = ref(false)

interface CodeSnippet {
  lang: LangKey
  label: string
  version: string
  filePath: string
  docHref: string
  raw: string
  lines: { num: number; html: string }[]
}

const snippets: Record<LangKey, CodeSnippet> = {
  php: {
    lang: 'php',
    label: 'PHP',
    version: phpVer,
    filePath: 'routes/web.php',
    docHref: `/php/docs/${phpVer}/routing`,
    raw: `use App\\Http\\Controllers\\UserController;
use App\\Models\\User;
use Illuminate\\Support\\Facades\\Route;

Route::get('/greeting', fn () => 'Hello World');

Route::middleware(['auth'])->prefix('users')->group(function () {
    Route::get('/', [UserController::class, 'index']);
    Route::get('/{user}', fn (User $user) => $user->name);
});`,
    lines: [
      { num: 1, html: '<span class="c-kw">use</span> App\\Http\\Controllers\\<span class="c-ty">UserController</span>;' },
      { num: 2, html: '<span class="c-kw">use</span> App\\Models\\<span class="c-ty">User</span>;' },
      { num: 3, html: '<span class="c-kw">use</span> Illuminate\\Support\\Facades\\<span class="c-ty">Route</span>;' },
      { num: 4, html: '' },
      { num: 5, html: '<span class="c-ty">Route</span>::<span class="c-fn">get</span>(<span class="c-st">\'/greeting\'</span>, <span class="c-kw">fn</span> () => <span class="c-st">\'Hello World\'</span>);' },
      { num: 6, html: '' },
      { num: 7, html: '<span class="c-ty">Route</span>::<span class="c-fn">middleware</span>([<span class="c-st">\'auth\'</span>])-><span class="c-fn">prefix</span>(<span class="c-st">\'users\'</span>)-><span class="c-fn">group</span>(<span class="c-kw">function</span> () {' },
      { num: 8, html: '    <span class="c-ty">Route</span>::<span class="c-fn">get</span>(<span class="c-st">\'/\'</span>, [<span class="c-ty">UserController</span>::<span class="c-kw">class</span>, <span class="c-st">\'index\'</span>]);' },
      { num: 9, html: '    <span class="c-ty">Route</span>::<span class="c-fn">get</span>(<span class="c-st">\'/{user}\'</span>, <span class="c-kw">fn</span> (<span class="c-ty">User</span> <span class="c-vr">$user</span>) => <span class="c-vr">$user</span>->name);' },
      { num: 10, html: '});' },
    ],
  },
  rust: {
    lang: 'rust',
    label: 'Rust',
    version: rustVer,
    filePath: 'src/routes/web.rs',
    docHref: `/rust/docs/${rustVer}/routing`,
    raw: `use crate::http::handlers::users;
use crate::models::User;
use laravel::prelude::*;

pub fn routes(route: &mut Router) {
    route.get("/greeting", async || "Hello World");

    route.prefix("/users").middleware(Auth::new()).group(|route| {
        route.get("/", users::index);
        route.get("/{user}", async |user: User| user.name);
    });
}`,
    lines: [
      { num: 1, html: '<span class="c-kw">use</span> crate::http::handlers::users;' },
      { num: 2, html: '<span class="c-kw">use</span> crate::models::<span class="c-ty">User</span>;' },
      { num: 3, html: '<span class="c-kw">use</span> laravel::prelude::*;' },
      { num: 4, html: '' },
      { num: 5, html: '<span class="c-kw">pub fn</span> <span class="c-fn">routes</span>(route: &amp;<span class="c-kw">mut</span> <span class="c-ty">Router</span>) {' },
      { num: 6, html: '    route.<span class="c-fn">get</span>(<span class="c-st">"/greeting"</span>, <span class="c-kw">async</span> || <span class="c-st">"Hello World"</span>);' },
      { num: 7, html: '' },
      { num: 8, html: '    route.<span class="c-fn">prefix</span>(<span class="c-st">"/users"</span>).<span class="c-fn">middleware</span>(<span class="c-ty">Auth</span>::<span class="c-fn">new</span>()).<span class="c-fn">group</span>(|route| {' },
      { num: 9, html: '        route.<span class="c-fn">get</span>(<span class="c-st">"/"</span>, users::index);' },
      { num: 10, html: '        route.<span class="c-fn">get</span>(<span class="c-st">"/{user}"</span>, <span class="c-kw">async</span> |user: <span class="c-ty">User</span>| user.name);' },
      { num: 11, html: '    });' },
      { num: 12, html: '}' },
    ],
  },
  go: {
    lang: 'go',
    label: 'Go',
    version: goVer,
    filePath: 'routes/web.go',
    docHref: `/go/docs/${goVer}/routing`,
    raw: `package routes

import (
    "app/handlers/users"
    "go.laravel.com/auth"
    "go.laravel.com/routing"
    "go.laravel.com/web"
)

func Web(route *routing.Router) {
    route.Get("/greeting", func(r *web.Request) *web.Response {
        return web.Text("Hello World")
    })

    route.Prefix("/users").Middleware(auth.Authenticate()).Group(func(r *routing.Router) {
        r.Get("/", users.Index)
        r.Get("/{user}", users.Show)
    })
}`,
    lines: [
      { num: 1, html: '<span class="c-kw">package</span> routes' },
      { num: 2, html: '' },
      { num: 3, html: '<span class="c-kw">import</span> (<span class="c-st">"app/handlers/users"</span>; <span class="c-st">"go.laravel.com/routing"</span>; <span class="c-st">"go.laravel.com/web"</span>)' },
      { num: 4, html: '' },
      { num: 5, html: '<span class="c-kw">func</span> <span class="c-fn">Web</span>(route *routing.<span class="c-ty">Router</span>) {' },
      { num: 6, html: '    route.<span class="c-fn">Get</span>(<span class="c-st">"/greeting"</span>, <span class="c-kw">func</span>(r *web.<span class="c-ty">Request</span>) *web.<span class="c-ty">Response</span> {' },
      { num: 7, html: '        <span class="c-kw">return</span> web.<span class="c-fn">Text</span>(<span class="c-st">"Hello World"</span>)' },
      { num: 8, html: '    })' },
      { num: 9, html: '' },
      { num: 10, html: '    route.<span class="c-fn">Prefix</span>(<span class="c-st">"/users"</span>).<span class="c-fn">Middleware</span>(auth.<span class="c-fn">Authenticate</span>()).<span class="c-fn">Group</span>(<span class="c-kw">func</span>(r *routing.<span class="c-ty">Router</span>) {' },
      { num: 11, html: '        r.<span class="c-fn">Get</span>(<span class="c-st">"/"</span>, users.Index)' },
      { num: 12, html: '        r.<span class="c-fn">Get</span>(<span class="c-st">"/{user}"</span>, users.Show)' },
      { num: 13, html: '    })' },
      { num: 14, html: '}' },
    ],
  },
}

const currentSnippet = computed(() => snippets[activeLang.value])

function openSearch() {
  const btn = document.querySelector<HTMLButtonElement>('.DocSearch-Button')
  btn?.click()
}

async function copyCode() {
  try {
    await navigator.clipboard.writeText(currentSnippet.value.raw)
    copied.value = true
    setTimeout(() => {
      copied.value = false
    }, 1500)
  } catch {
    // ignore clipboard errors
  }
}

const ecosystems = [
  {
    id: 'php' as LangKey,
    name: 'Laravel PHP',
    version: phpVer,
    count: '105 篇',
    desc: '经典成熟的全栈框架，完整覆盖 Eloquent ORM、Blade、任务队列、Artisan、AI SDK / MCP 与 24 个官方扩展包。',
    entryHref: `/php/docs/${phpVer}/installation`,
    links: [
      { label: '安装指南', href: `/php/docs/${phpVer}/installation` },
      { label: '路由系统', href: `/php/docs/${phpVer}/routing` },
      { label: 'Eloquent ORM', href: `/php/docs/${phpVer}/eloquent` },
      { label: 'AI SDK', href: `/php/docs/${phpVer}/ai-sdk` },
    ],
  },
  {
    id: 'rust' as LangKey,
    name: 'Laravel Rust',
    version: rustVer,
    count: '67 篇',
    desc: '零成本抽象与编译期安全的 Laravel：Prelude 预导入、异步处理器、强类型模型、WebSockets 与 Workflows。',
    entryHref: `/rust/docs/${rustVer}/installation`,
    links: [
      { label: '安装指南', href: `/rust/docs/${rustVer}/installation` },
      { label: '路由系统', href: `/rust/docs/${rustVer}/routing` },
      { label: '模型与关联', href: `/rust/docs/${rustVer}/models` },
      { label: 'Workflows', href: `/rust/docs/${rustVer}/workflows` },
    ],
  },
  {
    id: 'go' as LangKey,
    name: 'Laravel Go',
    version: goVer,
    count: '67 篇',
    desc: '结合 Go 原生并发与 Laravel 清晰约定：结构化 Context、Schema 迁移、队列调度、认证授权与 Inertia 全栈支持。',
    entryHref: `/go/docs/${goVer}/installation`,
    links: [
      { label: '安装指南', href: `/go/docs/${goVer}/installation` },
      { label: '路由系统', href: `/go/docs/${goVer}/routing` },
      { label: '处理器', href: `/go/docs/${goVer}/handlers` },
      { label: '并发与任务', href: `/go/docs/${goVer}/tasks` },
    ],
  },
]

const matrixRows = [
  {
    topic: '安装与入门',
    php: { text: '安装指南', href: `/php/docs/${phpVer}/installation` },
    rust: { text: '安装指南', href: `/rust/docs/${rustVer}/installation` },
    go: { text: '安装指南', href: `/go/docs/${goVer}/installation` },
  },
  {
    topic: '路由系统',
    php: { text: '路由（Routing）', href: `/php/docs/${phpVer}/routing` },
    rust: { text: '路由（Routing）', href: `/rust/docs/${rustVer}/routing` },
    go: { text: '路由（Routing）', href: `/go/docs/${goVer}/routing` },
  },
  {
    topic: '请求处理',
    php: { text: '控制器（Controllers）', href: `/php/docs/${phpVer}/controllers` },
    rust: { text: '处理器（Handlers）', href: `/rust/docs/${rustVer}/handlers` },
    go: { text: '处理器（Handlers）', href: `/go/docs/${goVer}/handlers` },
  },
  {
    topic: '中间件',
    php: { text: '中间件', href: `/php/docs/${phpVer}/middleware` },
    rust: { text: '中间件', href: `/rust/docs/${rustVer}/middleware` },
    go: { text: '中间件', href: `/go/docs/${goVer}/middleware` },
  },
  {
    topic: '表单验证',
    php: { text: '表单验证', href: `/php/docs/${phpVer}/validation` },
    rust: { text: '表单验证', href: `/rust/docs/${rustVer}/validation` },
    go: { text: '表单验证', href: `/go/docs/${goVer}/validation` },
  },
  {
    topic: '数据模型',
    php: { text: 'Eloquent ORM', href: `/php/docs/${phpVer}/eloquent` },
    rust: { text: '模型（Models）', href: `/rust/docs/${rustVer}/models` },
    go: { text: '模型（Models）', href: `/go/docs/${goVer}/models` },
  },
  {
    topic: '用户认证',
    php: { text: '身份认证', href: `/php/docs/${phpVer}/authentication` },
    rust: { text: '身份认证', href: `/rust/docs/${rustVer}/authentication` },
    go: { text: '身份认证', href: `/go/docs/${goVer}/authentication` },
  },
  {
    topic: '队列与并发',
    php: { text: '队列 / 并发', href: `/php/docs/${phpVer}/queues` },
    rust: { text: '队列 / 后台任务', href: `/rust/docs/${rustVer}/queues` },
    go: { text: '队列 / 后台任务', href: `/go/docs/${goVer}/queues` },
  },
  {
    topic: '自动化测试',
    php: { text: '测试入门', href: `/php/docs/${phpVer}/testing` },
    rust: { text: '测试指南', href: `/rust/docs/${rustVer}/testing` },
    go: { text: '测试指南', href: `/go/docs/${goVer}/testing` },
  },
]
</script>

<template>
  <div class="lv-home">
    <!-- Hero Section: Balanced Split with Dark Code Stage -->
    <section class="lv-hero">
      <div class="lv-wrap lv-hero-grid">
        <div class="lv-hero-left">
          <h1 class="lv-h1">
            Laravel 官方文档中文站
          </h1>

          <p class="lv-lead">
            同步精译 Laravel PHP {{ phpVer }}、Rust {{ rustVer }} 与 Go {{ goVer }} 全量 239 篇官方文档。支持任意章节内一键跨语言、跨版本对照阅读，完整保留 10,058 段原版代码。
          </p>

          <div class="lv-actions">
            <a class="lv-btn-primary" :href="`/php/docs/${phpVer}/routing`">
              开始阅读 PHP {{ phpVer }} →
            </a>
            <button type="button" class="lv-btn-search" @click="openSearch">
              <svg class="lv-search-ico" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <circle cx="9" cy="9" r="5.5" stroke="currentColor" stroke-width="1.6" />
                <path d="M13.5 13.5L17 17" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
              </svg>
              <span>搜索全部文档</span>
              <kbd class="lv-kbd">⌘K</kbd>
            </button>
          </div>

          <div class="lv-quick-jump">
            <span class="lv-quick-label">快速直达：</span>
            <a :href="`/php/docs/${phpVer}/installation`">PHP 安装</a>
            <span class="lv-sep">/</span>
            <a :href="`/rust/docs/${rustVer}/routing`">Rust 路由</a>
            <span class="lv-sep">/</span>
            <a :href="`/go/docs/${goVer}/routing`">Go 路由</a>
            <span class="lv-sep">/</span>
            <a :href="`/php/docs/${phpVer}/ai-sdk`">AI SDK</a>
          </div>
        </div>

        <!-- High-Contrast Dark Code Stage (creates clear focal anchor in both light & dark modes) -->
        <div class="lv-stage">
          <div class="lv-stage-top">
            <div class="lv-stage-tabs" role="tablist" aria-label="路由代码示例语言切换">
              <button
                v-for="key in (['php', 'rust', 'go'] as LangKey[])"
                :key="key"
                type="button"
                role="tab"
                :aria-selected="activeLang === key"
                :class="['lv-stage-tab', { active: activeLang === key }]"
                @click="activeLang = key"
              >
                <span v-if="activeLang === key" class="lv-tab-dot" aria-hidden="true" />
                <span>{{ snippets[key].label }}</span>
              </button>
            </div>
            <span class="lv-stage-path">{{ currentSnippet.filePath }}</span>
            <button type="button" class="lv-stage-copy" @click="copyCode">
              {{ copied ? '已复制' : '复制' }}
            </button>
          </div>

          <div class="lv-stage-body">
            <pre class="lv-stage-pre"><code><span v-for="line in currentSnippet.lines" :key="line.num" class="lv-stage-line"><span class="lv-stage-num">{{ line.num }}</span><span class="lv-stage-code" v-html="line.html || ' '" /></span></code></pre>
          </div>

          <div class="lv-stage-foot">
            <span class="lv-stage-ver">Laravel {{ currentSnippet.label }} {{ currentSnippet.version }}</span>
            <a class="lv-stage-link" :href="currentSnippet.docHref">
              阅读完整路由文档 →
            </a>
          </div>
        </div>
      </div>
    </section>

    <!-- Three Ecosystems Cards (Clean 8px surface, clear visual hierarchy) -->
    <section class="lv-section">
      <div class="lv-wrap">
        <div class="lv-sec-head">
          <h2 class="lv-sec-title">选择你的语言生态</h2>
          <p class="lv-sec-sub">每个生态均拥有独立目录结构与版本切换器，可按当前主题无缝互跳。</p>
        </div>

        <div class="lv-eco-grid">
          <article v-for="eco in ecosystems" :key="eco.id" class="lv-eco-card">
            <div class="lv-eco-top">
              <div>
                <h3 class="lv-eco-name">{{ eco.name }}</h3>
                <div class="lv-eco-meta">
                  <span class="lv-badge">v{{ eco.version }}</span>
                  <span class="lv-count">{{ eco.count }}</span>
                </div>
              </div>
              <a class="lv-eco-entry" :href="eco.entryHref">
                进入文档 →
              </a>
            </div>

            <p class="lv-eco-desc">{{ eco.desc }}</p>

            <div class="lv-eco-grid-links">
              <a v-for="lnk in eco.links" :key="lnk.href" :href="lnk.href" class="lv-eco-link">
                <span>{{ lnk.label }}</span>
                <span class="lv-eco-arrow" aria-hidden="true">→</span>
              </a>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- Cross-Language Topic Matrix -->
    <section class="lv-section lv-section-last">
      <div class="lv-wrap">
        <div class="lv-sec-head">
          <h2 class="lv-sec-title">核心主题三端对照</h2>
          <p class="lv-sec-sub">快速定位 PHP、Rust 与 Go 中相同核心概念的文档入口。</p>
        </div>

        <div class="lv-matrix-box">
          <table class="lv-matrix">
            <thead>
              <tr>
                <th>核心主题</th>
                <th>Laravel PHP {{ phpVer }}</th>
                <th>Laravel Rust {{ rustVer }}</th>
                <th>Laravel Go {{ goVer }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in matrixRows" :key="row.topic">
                <td class="lv-topic">{{ row.topic }}</td>
                <td><a :href="row.php.href">{{ row.php.text }}</a></td>
                <td><a :href="row.rust.href">{{ row.rust.text }}</a></td>
                <td><a :href="row.go.href">{{ row.go.text }}</a></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.lv-home {
  background-color: var(--lv-bg);
  color: var(--lv-ink-2);
}

.lv-wrap {
  width: 100%;
  max-width: none;
  margin: 0 auto;
  padding: 0 clamp(20px, 3vw, 48px);
}

@media (max-width: 640px) {
  .lv-wrap {
    padding: 0 18px;
  }
}

/* ---------------- Hero ---------------- */
.lv-hero {
  padding: 52px 0 56px;
  border-bottom: 1px solid var(--lv-border);
  background: linear-gradient(180deg, var(--lv-bg-sidebar) 0%, var(--lv-bg) 100%);
}

.lv-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.06fr);
  gap: 44px;
  align-items: center;
}

@media (max-width: 960px) {
  .lv-hero-grid {
    grid-template-columns: 1fr;
    gap: 32px;
  }
}

.lv-ver-strip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px;
  border-radius: 999px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--lv-ink-2);
  margin-bottom: 20px;
}

.lv-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background-color: var(--lv-red);
}

.lv-h1 {
  font-size: clamp(2rem, 3.4vw, 2.75rem);
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1.18;
  color: var(--lv-ink-1);
  margin: 0 0 16px;
}

.lv-lead {
  font-size: 16px;
  line-height: 1.75;
  color: var(--lv-ink-2);
  margin: 0 0 26px;
  max-width: 60ch;
}

.lv-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.lv-btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 42px;
  padding: 0 20px;
  border-radius: 7px;
  background-color: #c82300;
  color: #ffffff;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 150ms var(--lv-ease), transform 120ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-btn-primary:hover {
    background-color: #a91d00;
  }
}

.lv-btn-primary:active {
  transform: scale(0.98);
}

.lv-btn-search {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 42px;
  padding: 0 14px;
  border-radius: 7px;
  border: 1px solid var(--lv-border-strong);
  background-color: var(--lv-bg);
  color: var(--lv-ink-2);
  font-size: 13.5px;
  font-weight: 500;
  cursor: pointer;
  transition: border-color 150ms var(--lv-ease), color 150ms var(--lv-ease), transform 120ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-btn-search:hover {
    border-color: var(--lv-ink-1);
    color: var(--lv-ink-1);
  }
}

.lv-btn-search:active {
  transform: scale(0.98);
}

.lv-search-ico {
  width: 15px;
  height: 15px;
  color: var(--lv-ink-3);
}

.lv-kbd {
  margin-left: 6px;
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg-subtle);
  font-family: var(--vp-font-family-mono);
  font-size: 11px;
  color: var(--lv-ink-3);
}

.lv-quick-jump {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: var(--lv-ink-3);
}

.lv-quick-label {
  font-weight: 500;
}

.lv-quick-jump a {
  color: var(--lv-ink-2);
  font-weight: 500;
  text-decoration: none;
  transition: color 140ms var(--lv-ease);
}

.lv-quick-jump a:hover {
  color: var(--lv-red);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.lv-sep {
  color: var(--lv-border-strong);
}

/* ---------------- Dark Focal Code Stage ---------------- */
.lv-stage {
  border-radius: 10px;
  border: 1px solid #2a2a32;
  background-color: #141418;
  box-shadow: 0 18px 40px -18px rgba(0, 0, 0, 0.28);
  overflow: hidden;
}

.lv-stage-top {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background-color: #1b1b21;
  border-bottom: 1px solid #2a2a32;
}

.lv-stage-tabs {
  display: inline-flex;
  gap: 2px;
  padding: 2px;
  border-radius: 6px;
  background-color: #111115;
  border: 1px solid #2a2a32;
}

.lv-stage-tab {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 26px;
  padding: 0 10px;
  border-radius: 4px;
  border: none;
  background: transparent;
  font-size: 12px;
  font-weight: 500;
  color: #b4b4c0;
  cursor: pointer;
  transition: background-color 140ms var(--lv-ease), color 140ms var(--lv-ease);
}

.lv-stage-tab:hover:not(.active) {
  color: #f4f4f6;
}

.lv-stage-tab.active {
  background-color: #272730;
  color: #ffffff;
  font-weight: 600;
}

.lv-tab-dot {
  width: 5px;
  height: 5px;
  border-radius: 999px;
  background-color: #ff5c47;
}

.lv-stage-path {
  font-family: var(--vp-font-family-mono);
  font-size: 12px;
  color: #a1a1b0;
  margin-right: auto;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.lv-stage-copy {
  height: 26px;
  padding: 0 9px;
  border-radius: 5px;
  border: 1px solid #32323d;
  background-color: #23232b;
  font-size: 11.5px;
  font-weight: 500;
  color: #e4e4ec;
  cursor: pointer;
  transition: background-color 140ms var(--lv-ease), border-color 140ms var(--lv-ease);
}

.lv-stage-copy:hover {
  background-color: #2d2d37;
  border-color: #4a4a58;
}

.lv-stage-body {
  padding: 16px 0;
  overflow-x: auto;
}

.lv-stage-pre {
  margin: 0;
  font-family: var(--vp-font-family-mono);
  font-size: 12.5px;
  line-height: 1.75;
}

.lv-stage-line {
  display: flex;
  padding-right: 16px;
}

.lv-stage-num {
  width: 34px;
  padding-right: 12px;
  text-align: right;
  color: #8a8a9c;
  user-select: none;
  flex-shrink: 0;
}

.lv-stage-code {
  white-space: pre;
  color: #ececf2;
}

.lv-stage-code :deep(.c-kw) { color: #ff7b72; }
.lv-stage-code :deep(.c-ty) { color: #d2a8ff; }
.lv-stage-code :deep(.c-fn) { color: #79c0ff; }
.lv-stage-code :deep(.c-st) { color: #a5d6ff; }
.lv-stage-code :deep(.c-vr) { color: #ffa657; }

.lv-stage-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 14px;
  background-color: #1b1b21;
  border-top: 1px solid #2a2a32;
  font-size: 12px;
}

.lv-stage-ver {
  font-family: var(--vp-font-family-mono);
  color: #a1a1b0;
}

.lv-stage-link {
  font-weight: 600;
  color: #ff7361;
  text-decoration: none;
}

.lv-stage-link:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

/* ---------------- Sections ---------------- */
.lv-section {
  padding: 52px 0 0;
}

.lv-section-last {
  padding-bottom: 68px;
}

.lv-sec-head {
  margin-bottom: 24px;
}

.lv-sec-title {
  font-size: 1.375rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--lv-ink-1);
  margin: 0 0 6px;
}

.lv-sec-sub {
  font-size: 14.5px;
  color: var(--lv-ink-3);
  margin: 0;
}

/* ---------------- Three Ecosystems Cards ---------------- */
.lv-eco-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

@media (max-width: 960px) {
  .lv-eco-grid {
    grid-template-columns: 1fr;
  }
}

.lv-eco-card {
  display: flex;
  flex-direction: column;
  padding: 22px;
  border-radius: 8px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg-sidebar);
  transition: border-color 160ms var(--lv-ease), background-color 160ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-eco-card:hover {
    border-color: var(--lv-border-strong);
    background-color: var(--lv-bg);
  }
}

.lv-eco-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.lv-eco-name {
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: var(--lv-ink-1);
  margin: 0 0 5px;
}

.lv-eco-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.lv-badge {
  font-family: var(--vp-font-family-mono);
  font-size: 11.5px;
  font-weight: 600;
  padding: 1px 7px;
  border-radius: 4px;
  color: var(--lv-red);
  background-color: var(--lv-red-soft);
}

.lv-count {
  font-size: 12.5px;
  color: var(--lv-ink-3);
}

.lv-eco-entry {
  font-size: 13px;
  font-weight: 600;
  color: var(--lv-red);
  text-decoration: none;
  white-space: nowrap;
}

.lv-eco-entry:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.lv-eco-desc {
  font-size: 14px;
  line-height: 1.72;
  color: var(--lv-ink-2);
  margin: 0 0 18px;
  flex: 1;
}

.lv-eco-grid-links {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
}

.lv-eco-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 7px 10px;
  border-radius: 6px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg);
  font-size: 13px;
  font-weight: 500;
  color: var(--lv-ink-1);
  text-decoration: none;
  transition: border-color 140ms var(--lv-ease), color 140ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-eco-link:hover {
    border-color: var(--lv-red);
    color: var(--lv-red);
  }
}

.lv-eco-arrow {
  font-size: 12px;
  color: var(--lv-ink-3);
}

.lv-eco-link:hover .lv-eco-arrow {
  color: var(--lv-red);
}

/* ---------------- Reference Matrix ---------------- */
.lv-matrix-box {
  border-radius: 8px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg);
  overflow-x: auto;
}

.lv-matrix {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.lv-matrix th {
  text-align: left;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--lv-ink-1);
  background-color: var(--lv-bg-sidebar);
  padding: 12px 18px;
  border-bottom: 1px solid var(--lv-border);
  white-space: nowrap;
}

.lv-matrix td {
  padding: 12px 18px;
  border-bottom: 1px solid var(--lv-border);
  white-space: nowrap;
}

.lv-matrix tbody tr:last-child td {
  border-bottom: none;
}

@media (hover: hover) and (pointer: fine) {
  .lv-matrix tbody tr:hover td {
    background-color: var(--lv-bg-sidebar);
  }
}

.lv-topic {
  font-weight: 600;
  color: var(--lv-ink-1);
}

.lv-matrix a {
  color: var(--lv-ink-2);
  font-weight: 500;
  text-decoration: none;
  transition: color 140ms var(--lv-ease);
}

.lv-matrix a:hover {
  color: var(--lv-red);
  text-decoration: underline;
  text-underline-offset: 3px;
}
</style>
