<script setup lang="ts">
import { ref, computed, onBeforeUnmount, nextTick } from 'vue'
import { versionsConfig, versionSlugMap, type LangKey } from '../versions'

const phpVer = versionsConfig.php.defaultVersion
const rustVer = versionsConfig.rust.defaultVersion
const goVer = versionsConfig.go.defaultVersion

const langOrder: LangKey[] = ['php', 'rust', 'go']

/* Page counts come from the generated slug map, so the copy never drifts from the build */
const pageCount = (lang: LangKey) =>
  versionSlugMap[lang]?.[versionsConfig[lang].defaultVersion]?.length ?? 0
const totalPages = langOrder.reduce((sum, lang) => sum + pageCount(lang), 0)

/* ---------------- Hero code stage ----------------
   `raw` is the single source of truth: what you see is exactly what the copy
   button yields. APIs mirror the official routing docs of each ecosystem. */
interface CodeSnippet {
  label: string
  version: string
  filePath: string
  docHref: string
  raw: string
}

const snippets: Record<LangKey, CodeSnippet> = {
  php: {
    label: 'PHP',
    version: phpVer,
    filePath: 'routes/web.php',
    docHref: `/php/docs/${phpVer}/routing`,
    raw: `use App\\Http\\Controllers\\UserController;
use App\\Models\\User;
use Illuminate\\Support\\Facades\\Route;

Route::get('/greeting', function () {
    return 'Hello World';
});

Route::middleware('auth')->prefix('users')->group(function () {
    Route::get('/', [UserController::class, 'index']);
    Route::get('/{user}', function (User $user) {
        return $user->name;
    });
});`,
  },
  rust: {
    label: 'Rust',
    version: rustVer,
    filePath: 'src/routes/web.rs',
    docHref: `/rust/docs/${rustVer}/routing`,
    raw: `use crate::http::handlers::users;
use crate::models::User;
use laravel::auth::Authenticate;
use laravel::prelude::*;

pub fn routes(route: &mut Router) {
    route.get("/greeting", async || "Hello World");

    route.prefix("/users").middleware(Authenticate).group(|route| {
        route.get("/", users::index);
        route.get("/{user}", async |user: User| user.name);
    });
}`,
  },
  go: {
    label: 'Go',
    version: goVer,
    filePath: 'routes/web.go',
    docHref: `/go/docs/${goVer}/routing`,
    raw: `import (
\t"go.laravel.com/auth"
\t"go.laravel.com/config"
\t"go.laravel.com/routing"
\t"go.laravel.com/web"
\t"app/handlers/users"
)

func Web(route *routing.Router, cfg *config.Config) {
\troute.Get("/greeting", func(r *web.Request) *web.Response {
\t\treturn web.Text("Hello World")
\t})

\tgroup := route.Prefix("/users").Middleware(auth.Authenticate{})
\tgroup.Get("/", users.Index)
\tgroup.Get("/{user}", users.Show)
}`,
  },
}

const KEYWORDS: Record<LangKey, Set<string>> = {
  php: new Set(['use', 'fn', 'function', 'return', 'class', 'new', 'static', 'public']),
  rust: new Set(['use', 'pub', 'fn', 'async', 'await', 'mut', 'let', 'move', 'impl', 'return']),
  go: new Set(['package', 'import', 'func', 'return', 'var', 'type', 'struct', 'go']),
}

const TOKEN_RE = /(\/\/.*$)|('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")|(\$[A-Za-z_]\w*)|([A-Za-z_]\w*)/g

function escapeHtml(s: string) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

function highlightLine(line: string, lang: LangKey): string {
  let out = ''
  let last = 0
  for (const m of line.matchAll(TOKEN_RE)) {
    const [tok, comment, str, variable, ident] = m
    const start = m.index ?? 0
    out += escapeHtml(line.slice(last, start))
    last = start + tok.length
    let cls = ''
    if (comment) cls = 'c-cm'
    else if (str) cls = 'c-st'
    else if (variable) cls = 'c-vr'
    else if (KEYWORDS[lang].has(ident)) cls = 'c-kw'
    else if (/^\s*\(/.test(line.slice(last))) cls = 'c-fn'
    else if (/^[A-Z]/.test(ident)) cls = 'c-ty'
    out += cls ? `<span class="${cls}">${escapeHtml(tok)}</span>` : escapeHtml(tok)
  }
  return out + escapeHtml(line.slice(last))
}

const highlighted: Record<LangKey, string[]> = Object.fromEntries(
  langOrder.map((lang) => [lang, snippets[lang].raw.split('\n').map((l) => highlightLine(l, lang))]),
) as Record<LangKey, string[]>

/* Reserve the tallest snippet's height so switching tabs never shifts the hero */
const maxLines = Math.max(...langOrder.map((lang) => highlighted[lang].length))

const activeLang = ref<LangKey>('php')
const currentSnippet = computed(() => snippets[activeLang.value])
const currentLines = computed(() => highlighted[activeLang.value])

function selectTab(lang: LangKey, focus = false) {
  activeLang.value = lang
  copied.value = false
  if (focus) {
    nextTick(() => document.getElementById(`lv-tab-${lang}`)?.focus())
  }
}

function onTabKeydown(event: KeyboardEvent) {
  const idx = langOrder.indexOf(activeLang.value)
  let next = -1
  if (event.key === 'ArrowRight') next = (idx + 1) % langOrder.length
  else if (event.key === 'ArrowLeft') next = (idx - 1 + langOrder.length) % langOrder.length
  else if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = langOrder.length - 1
  if (next < 0) return
  event.preventDefault()
  selectTab(langOrder[next], true)
}

const copied = ref(false)
let copyTimer: ReturnType<typeof setTimeout> | undefined

async function copyCode() {
  try {
    await navigator.clipboard.writeText(currentSnippet.value.raw)
    copied.value = true
    clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copied.value = false
    }, 1600)
  } catch {
    // clipboard unavailable (insecure context / denied permission)
  }
}

onBeforeUnmount(() => clearTimeout(copyTimer))

function openSearch() {
  document.querySelector<HTMLButtonElement>('.DocSearch-Button')?.click()
}

/* ---------------- Ecosystem cards ---------------- */
const ecosystems = [
  {
    id: 'php' as LangKey,
    name: 'Laravel PHP',
    version: phpVer,
    count: pageCount('php'),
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
    count: pageCount('rust'),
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
    count: pageCount('go'),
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

/* ---------------- Cross-language matrix ---------------- */
const matrixCols = [
  { key: 'php' as const, label: `Laravel PHP ${phpVer}`, short: 'PHP' },
  { key: 'rust' as const, label: `Laravel Rust ${rustVer}`, short: 'Rust' },
  { key: 'go' as const, label: `Laravel Go ${goVer}`, short: 'Go' },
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
    <!-- Hero -->
    <section class="lv-hero">
      <div class="lv-wrap lv-hero-grid">
        <div class="lv-hero-left">
          <h1 class="lv-h1">Laravel 官方文档中文站</h1>

          <p class="lv-lead">
            同步精译 Laravel PHP {{ phpVer }}、Rust {{ rustVer }} 与 Go {{ goVer }} 全部
            {{ totalPages }} 篇官方文档。<br class="lv-lead-br" />任意章节一键跨语言、跨版本对照阅读，完整保留 10,058 段原版代码。
          </p>

          <div class="lv-actions">
            <a class="lv-btn-primary" :href="`/php/docs/${phpVer}/routing`">
              <span>开始阅读 PHP {{ phpVer }}</span>
              <svg class="lv-arrow" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                <path d="M3 8h9.5M8.5 4l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </a>
            <button type="button" class="lv-btn-search" @click="openSearch">
              <svg class="lv-search-ico" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <circle cx="9" cy="9" r="5.5" stroke="currentColor" stroke-width="1.6" />
                <path d="M13.5 13.5L17 17" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
              </svg>
              <span>搜索全部文档</span>
              <kbd class="lv-kbd" aria-hidden="true"><span class="lv-kbd-mod" />K</kbd>
            </button>
          </div>

          <nav class="lv-quick-jump" aria-label="快速直达">
            <span class="lv-quick-label">快速直达</span>
            <a :href="`/php/docs/${phpVer}/installation`">PHP 安装</a>
            <a :href="`/rust/docs/${rustVer}/routing`">Rust 路由</a>
            <a :href="`/go/docs/${goVer}/routing`">Go 路由</a>
            <a :href="`/php/docs/${phpVer}/ai-sdk`">AI SDK</a>
          </nav>
        </div>

        <!-- Dark code stage: a fixed focal anchor in both light & dark modes -->
        <div class="lv-stage">
          <div class="lv-stage-top">
            <div class="lv-stage-tabs" role="tablist" aria-label="路由代码示例语言" @keydown="onTabKeydown">
              <button
                v-for="key in langOrder"
                :id="`lv-tab-${key}`"
                :key="key"
                type="button"
                role="tab"
                :aria-selected="activeLang === key"
                aria-controls="lv-stage-panel"
                :tabindex="activeLang === key ? 0 : -1"
                :class="['lv-stage-tab', { active: activeLang === key }]"
                @click="selectTab(key)"
              >
                {{ snippets[key].label }}
              </button>
            </div>
            <span class="lv-stage-path">{{ currentSnippet.filePath }}</span>
            <button
              type="button"
              :class="['lv-stage-copy', { done: copied }]"
              :aria-label="copied ? '已复制到剪贴板' : '复制代码'"
              @click="copyCode"
            >
              <svg v-if="!copied" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                <rect x="5.25" y="5.25" width="8" height="8" rx="1.75" stroke="currentColor" stroke-width="1.3" />
                <path d="M10.75 5.25V4a1.75 1.75 0 0 0-1.75-1.75H4A1.75 1.75 0 0 0 2.25 4v5c0 .97.78 1.75 1.75 1.75h1.25" stroke="currentColor" stroke-width="1.3" />
              </svg>
              <svg v-else viewBox="0 0 16 16" fill="none" aria-hidden="true">
                <path d="M3.5 8.5l3 3 6-7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
              <span aria-live="polite">{{ copied ? '已复制' : '复制' }}</span>
            </button>
          </div>

          <div
            id="lv-stage-panel"
            class="lv-stage-body"
            role="tabpanel"
            :aria-labelledby="`lv-tab-${activeLang}`"
            tabindex="0"
            :style="{ '--lv-lines': maxLines }"
          >
            <pre class="lv-stage-pre"><code><span v-for="(html, i) in currentLines" :key="`${activeLang}-${i}`" class="lv-stage-line"><span class="lv-stage-num" aria-hidden="true">{{ i + 1 }}</span><span class="lv-stage-code" v-html="html || ' '" /></span></code></pre>
          </div>

          <div class="lv-stage-foot">
            <span class="lv-stage-ver">Laravel {{ currentSnippet.label }} {{ currentSnippet.version }}</span>
            <a class="lv-stage-link" :href="currentSnippet.docHref">
              <span>阅读完整路由文档</span>
              <svg class="lv-arrow" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                <path d="M3 8h9.5M8.5 4l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </a>
          </div>
        </div>
      </div>
    </section>

    <!-- Ecosystems -->
    <section class="lv-section">
      <div class="lv-wrap">
        <div class="lv-sec-head">
          <h2 class="lv-sec-title">选择你的语言生态</h2>
          <p class="lv-sec-sub">每个生态均拥有独立目录结构与版本切换器，可按当前主题无缝互跳。</p>
        </div>

        <div class="lv-eco-grid">
          <article v-for="eco in ecosystems" :key="eco.id" class="lv-eco-card">
            <div class="lv-eco-top">
              <div class="lv-eco-heading">
                <h3 class="lv-eco-name">{{ eco.name }}</h3>
                <div class="lv-eco-meta">
                  <span class="lv-badge">v{{ eco.version }}</span>
                  <span class="lv-meta-dot" aria-hidden="true" />
                  <span class="lv-count">{{ eco.count }} 篇文档</span>
                </div>
              </div>
              <a class="lv-eco-entry" :href="eco.entryHref" :aria-label="`进入 ${eco.name} 文档`">
                <span>进入文档</span>
                <svg class="lv-arrow" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                  <path d="M3 8h9.5M8.5 4l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </a>
            </div>

            <p class="lv-eco-desc">{{ eco.desc }}</p>

            <div class="lv-eco-links">
              <a v-for="lnk in eco.links" :key="lnk.href" :href="lnk.href" class="lv-eco-link">
                <span>{{ lnk.label }}</span>
                <svg class="lv-eco-arrow" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                  <path d="M6 4l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </a>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- Cross-language matrix -->
    <section class="lv-section lv-section-last">
      <div class="lv-wrap">
        <div class="lv-sec-head">
          <h2 class="lv-sec-title">核心主题三端对照</h2>
          <p class="lv-sec-sub">快速定位 PHP、Rust 与 Go 中相同核心概念的文档入口。</p>
        </div>

        <div class="lv-matrix-box">
          <table class="lv-matrix">
            <colgroup>
              <col class="lv-col-topic" />
              <col v-for="col in matrixCols" :key="col.key" />
            </colgroup>
            <thead>
              <tr>
                <th scope="col">核心主题</th>
                <th v-for="col in matrixCols" :key="col.key" scope="col">{{ col.label }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in matrixRows" :key="row.topic">
                <th scope="row" class="lv-topic">{{ row.topic }}</th>
                <td v-for="col in matrixCols" :key="col.key" :data-label="col.short">
                  <a :href="row[col.key].href">{{ row[col.key].text }}</a>
                </td>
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
  max-width: 1240px;
  margin: 0 auto;
  padding: 0 32px;
}

@media (max-width: 640px) {
  .lv-wrap {
    padding: 0 20px;
  }
}

/* Shared arrow glyph: nudges forward on hover of its link */
.lv-arrow {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  transition: transform 180ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  a:hover > .lv-arrow {
    transform: translateX(2px);
  }
}

/* ---------------- Hero ---------------- */
.lv-hero {
  padding: 56px 0 64px;
  border-bottom: 1px solid var(--lv-border);
  background: linear-gradient(180deg, var(--lv-bg-sidebar) 0%, var(--lv-bg) 100%);
}

.lv-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.06fr);
  gap: 56px;
  align-items: center;
}

@media (max-width: 960px) {
  .lv-hero {
    padding: 44px 0 52px;
  }

  .lv-hero-grid {
    grid-template-columns: 1fr;
    gap: 36px;
  }
}

.lv-h1 {
  font-size: clamp(2rem, 3.4vw, 2.75rem);
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1.18;
  color: var(--lv-ink-1);
  margin: 0 0 18px;
  text-wrap: balance;
}

.lv-lead {
  font-size: 16px;
  line-height: 1.8;
  color: var(--lv-ink-2);
  margin: 0 0 30px;
  max-width: 34em;
  text-wrap: pretty;
}

/* Sentence break on wide layouts so CJK never splits a word like 任|意 across lines */
@media (max-width: 640px) {
  .lv-lead-br {
    display: none;
  }
}

.lv-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 26px;
}

.lv-btn-primary,
.lv-btn-search {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 42px;
  border-radius: 7px;
  font-size: 14px;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

/* Fixed brand red (not --lv-red) so white label keeps >= 5.2:1 in dark mode too */
.lv-btn-primary {
  gap: 6px;
  padding: 0 18px 0 20px;
  background-color: #c82300;
  color: #ffffff;
  font-weight: 600;
  text-decoration: none;
  box-shadow: 0 1px 2px rgba(120, 20, 0, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.12);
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
  gap: 8px;
  padding: 0 8px 0 14px;
  border: 1px solid var(--lv-border-strong);
  background-color: var(--lv-bg);
  color: var(--lv-ink-2);
  font-size: 13.5px;
  font-weight: 500;
  transition: border-color 150ms var(--lv-ease), color 150ms var(--lv-ease), transform 120ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-btn-search:hover {
    border-color: var(--lv-ink-3);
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
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 22px;
  margin-left: 10px;
  padding: 0 6px;
  border-radius: 4px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg-subtle);
  font-family: var(--vp-font-family-base);
  font-size: 11px;
  font-weight: 500;
  color: var(--lv-ink-3);
}

.lv-quick-jump {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 16px;
  font-size: 13px;
  color: var(--lv-ink-3);
}

.lv-quick-label {
  font-weight: 500;
  padding-right: 14px;
  border-right: 1px solid var(--lv-border-strong);
  line-height: 14px;
}

.lv-quick-jump a {
  color: var(--lv-ink-2);
  font-weight: 500;
  text-decoration: underline;
  text-decoration-color: transparent;
  text-underline-offset: 4px;
  transition: color 140ms var(--lv-ease), text-decoration-color 140ms var(--lv-ease);
}

.lv-quick-jump a:hover {
  color: var(--lv-red);
  text-decoration-color: currentColor;
}

@media (max-width: 520px) {
  .lv-btn-primary,
  .lv-btn-search {
    flex: 1 1 100%;
  }

  .lv-btn-search {
    justify-content: flex-start;
  }

  .lv-kbd {
    margin-left: auto;
  }
}

/* ---------------- Dark focal code stage ---------------- */
.lv-stage {
  min-width: 0;
  border-radius: 10px;
  border: 1px solid #2a2a32;
  background-color: #141418;
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.04) inset, 0 24px 48px -24px rgba(0, 0, 0, 0.35);
  overflow: hidden;
}

.lv-stage-top {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 10px 8px 8px;
  background-color: #1b1b21;
  border-bottom: 1px solid #2a2a32;
}

.lv-stage-tabs {
  display: inline-flex;
  flex-shrink: 0;
  gap: 2px;
  padding: 2px;
  border-radius: 6px;
  background-color: #111115;
  border: 1px solid #2a2a32;
}

.lv-stage-tab {
  position: relative;
  height: 26px;
  min-width: 48px;
  padding: 0 10px;
  border-radius: 4px;
  border: none;
  background: transparent;
  font-size: 12px;
  font-weight: 500;
  color: #a8a8b6;
  cursor: pointer;
  transition: background-color 140ms var(--lv-ease), color 140ms var(--lv-ease);
}

.lv-stage-tab:hover:not(.active) {
  color: #f4f4f6;
}

.lv-stage-tab.active {
  background-color: #2a2a33;
  color: #ffffff;
  font-weight: 600;
  box-shadow: inset 0 -1.5px 0 #ff5c47;
}

.lv-stage-tab:focus-visible,
.lv-stage-copy:focus-visible,
.lv-stage-body:focus-visible,
.lv-stage-link:focus-visible {
  outline: 2px solid #ff7361;
  outline-offset: 1px;
}

.lv-stage-body:focus-visible {
  outline-offset: -2px;
}

.lv-stage-path {
  min-width: 0;
  font-family: var(--vp-font-family-mono);
  font-size: 12px;
  color: #9a9aab;
  margin-right: auto;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.lv-stage-copy {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  flex-shrink: 0;
  height: 26px;
  padding: 0 9px 0 8px;
  border-radius: 5px;
  border: 1px solid #32323d;
  background-color: #23232b;
  font-size: 11.5px;
  font-weight: 500;
  color: #e4e4ec;
  cursor: pointer;
  transition: background-color 140ms var(--lv-ease), border-color 140ms var(--lv-ease), color 140ms var(--lv-ease);
}

.lv-stage-copy svg {
  width: 13px;
  height: 13px;
}

.lv-stage-copy:hover {
  background-color: #2d2d37;
  border-color: #4a4a58;
}

.lv-stage-copy.done {
  color: #6ee7a8;
  border-color: rgba(110, 231, 168, 0.35);
}

.lv-stage-body {
  min-height: calc(var(--lv-lines, 17) * 1.75em + 36px);
  padding: 18px 0;
  font-size: 12.5px;
  overflow-x: auto;
  scrollbar-width: thin;
  scrollbar-color: #3a3a46 transparent;
}

.lv-stage-pre {
  margin: 0;
  font-family: var(--vp-font-family-mono);
  font-size: inherit;
  line-height: 1.75;
  tab-size: 4;
}

.lv-stage-line {
  display: flex;
  padding-right: 20px;
}

.lv-stage-num {
  width: 40px;
  padding-right: 16px;
  text-align: right;
  color: #5c5c6e;
  user-select: none;
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}

.lv-stage-code {
  white-space: pre;
  color: #e6e6ee;
}

.lv-stage-code :deep(.c-kw) { color: #ff7b72; }
.lv-stage-code :deep(.c-ty) { color: #d2a8ff; }
.lv-stage-code :deep(.c-fn) { color: #79c0ff; }
.lv-stage-code :deep(.c-st) { color: #a5d6ff; }
.lv-stage-code :deep(.c-vr) { color: #ffa657; }
.lv-stage-code :deep(.c-cm) { color: #8b949e; font-style: italic; }

.lv-stage-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 14px;
  background-color: #1b1b21;
  border-top: 1px solid #2a2a32;
  font-size: 12px;
}

.lv-stage-ver {
  font-family: var(--vp-font-family-mono);
  color: #9a9aab;
}

.lv-stage-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border-radius: 3px;
  font-weight: 600;
  color: #ff7361;
  text-decoration: none;
  white-space: nowrap;
  transition: color 140ms var(--lv-ease);
}

.lv-stage-link .lv-arrow {
  width: 13px;
  height: 13px;
}

.lv-stage-link:hover {
  color: #ff9285;
}

@media (max-width: 640px) {
  .lv-stage-path {
    display: none;
  }

  .lv-stage-body {
    font-size: 12px;
  }

  .lv-stage-num {
    width: 34px;
    padding-right: 12px;
  }
}

/* ---------------- Sections ---------------- */
.lv-section {
  padding: 64px 0 0;
}

.lv-section-last {
  padding-bottom: 80px;
}

.lv-sec-head {
  margin-bottom: 24px;
}

.lv-sec-title {
  font-size: 1.375rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.35;
  color: var(--lv-ink-1);
  margin: 0 0 6px;
}

.lv-sec-sub {
  font-size: 14.5px;
  line-height: 1.6;
  color: var(--lv-ink-3);
  margin: 0;
}

@media (max-width: 640px) {
  .lv-section {
    padding-top: 48px;
  }

  .lv-section-last {
    padding-bottom: 56px;
  }
}

/* ---------------- Ecosystem cards ---------------- */
.lv-eco-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

@media (max-width: 960px) {
  .lv-eco-grid {
    grid-template-columns: 1fr;
    gap: 16px;
  }
}

.lv-eco-card {
  display: flex;
  flex-direction: column;
  padding: 24px;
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

@media (max-width: 640px) {
  .lv-eco-card {
    padding: 20px;
  }
}

.lv-eco-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.lv-eco-name {
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.015em;
  line-height: 1.4;
  color: var(--lv-ink-1);
  margin: 0 0 6px;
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
  line-height: 18px;
  padding: 0 6px;
  border-radius: 4px;
  color: var(--lv-red);
  background-color: var(--lv-red-soft);
}

.lv-meta-dot {
  width: 3px;
  height: 3px;
  border-radius: 999px;
  background-color: var(--lv-border-strong);
}

.lv-count {
  font-size: 12.5px;
  color: var(--lv-ink-3);
  font-variant-numeric: tabular-nums;
}

.lv-eco-entry {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-top: 2px;
  font-size: 13px;
  font-weight: 600;
  line-height: 20px;
  color: var(--lv-red);
  text-decoration: none;
  white-space: nowrap;
  transition: color 140ms var(--lv-ease);
}

.lv-eco-entry:hover {
  color: var(--lv-red-hover);
}

.lv-eco-entry .lv-arrow {
  width: 13px;
  height: 13px;
}

.lv-eco-desc {
  font-size: 14px;
  line-height: 1.75;
  color: var(--lv-ink-2);
  margin: 0 0 20px;
  flex: 1;
  text-wrap: pretty;
}

.lv-eco-links {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.lv-eco-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  height: 36px;
  padding: 0 8px 0 12px;
  border-radius: 6px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg);
  font-size: 13px;
  font-weight: 500;
  color: var(--lv-ink-1);
  text-decoration: none;
  transition: border-color 140ms var(--lv-ease), color 140ms var(--lv-ease), background-color 140ms var(--lv-ease), transform 120ms var(--lv-ease);
}

.lv-eco-link > span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (hover: hover) and (pointer: fine) {
  .lv-eco-link:hover {
    border-color: var(--lv-red-border);
    background-color: var(--lv-red-soft);
    color: var(--lv-red);
  }
}

.lv-eco-link:active {
  transform: scale(0.985);
}

.lv-eco-arrow {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  color: var(--lv-ink-3);
  transition: color 140ms var(--lv-ease), transform 180ms var(--lv-ease);
}

@media (hover: hover) and (pointer: fine) {
  .lv-eco-link:hover .lv-eco-arrow {
    color: var(--lv-red);
    transform: translateX(2px);
  }
}

/* ---------------- Reference matrix ---------------- */
.lv-matrix-box {
  border-radius: 8px;
  border: 1px solid var(--lv-border);
  background-color: var(--lv-bg);
  overflow: hidden;
}

.lv-matrix {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: 14px;
}

.lv-col-topic {
  width: 19%;
}

.lv-matrix thead th {
  text-align: left;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--lv-ink-3);
  background-color: var(--lv-bg-sidebar);
  padding: 11px 20px;
  border-bottom: 1px solid var(--lv-border);
  white-space: nowrap;
}

.lv-matrix tbody th,
.lv-matrix td {
  text-align: left;
  padding: 0 20px;
  height: 48px;
  border-bottom: 1px solid var(--lv-border);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.lv-matrix tbody tr:last-child > * {
  border-bottom: none;
}

@media (hover: hover) and (pointer: fine) {
  .lv-matrix tbody tr:hover > * {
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
  text-decoration: underline;
  text-decoration-color: transparent;
  text-underline-offset: 4px;
  transition: color 140ms var(--lv-ease), text-decoration-color 140ms var(--lv-ease);
}

.lv-matrix a:hover {
  color: var(--lv-red);
  text-decoration-color: currentColor;
}

/* Phone: a 4-column table forces sideways scrolling, so each topic becomes a
   compact card with PHP / Rust / Go rows */
@media (max-width: 640px) {
  .lv-matrix-box {
    border: none;
    border-radius: 0;
    background: transparent;
  }

  .lv-matrix,
  .lv-matrix tbody,
  .lv-matrix tr,
  .lv-matrix th,
  .lv-matrix td {
    display: block;
    width: 100%;
  }

  .lv-matrix colgroup,
  .lv-matrix thead {
    display: none;
  }

  .lv-matrix tbody {
    display: grid;
    gap: 8px;
  }

  .lv-matrix tbody tr {
    border: 1px solid var(--lv-border);
    border-radius: 8px;
    background-color: var(--lv-bg);
    overflow: hidden;
  }

  .lv-matrix tbody th {
    height: auto;
    padding: 8px 14px;
    font-size: 13px;
    background-color: var(--lv-bg-sidebar);
    border-bottom: 1px solid var(--lv-border) !important;
  }

  .lv-matrix td {
    display: flex;
    align-items: center;
    gap: 12px;
    height: 36px;
    padding: 0 14px;
    font-size: 13.5px;
  }

  .lv-matrix td::before {
    content: attr(data-label);
    flex: 0 0 34px;
    font-family: var(--vp-font-family-mono);
    font-size: 11.5px;
    font-weight: 600;
    color: var(--lv-ink-3);
  }

  .lv-matrix tbody tr > td:not(:last-child) {
    border-bottom: 1px solid var(--lv-border);
  }

  .lv-matrix tbody tr > td:last-child {
    border-bottom: none;
  }

  .lv-matrix tbody tr:hover > * {
    background-color: transparent;
  }

  .lv-matrix tbody tr:hover > th {
    background-color: var(--lv-bg-sidebar);
  }
}
</style>

<style>
/* Unscoped on purpose: Vue's scoped `:global(.x) .y` collapses to `.x` alone */

/* VitePress tags <html class="mac"> from an inline head script, so the
   shortcut label is right on first paint — no hydration flash */
.lv-home .lv-kbd-mod::after {
  content: 'Ctrl';
}

.mac .lv-home .lv-kbd-mod::after {
  content: '\2318';
}

.dark .lv-home .lv-stage {
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.04) inset, 0 24px 48px -24px rgba(0, 0, 0, 0.7);
}
</style>
