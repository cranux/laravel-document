# Laravel 官方文档中文站（PHP · Rust · Go 多版本）

基于 VitePress（Vue 3）构建的 Laravel 三语言官方文档中文站，支持 **多语言生态切换 + 多版本切换**，完整收录并翻译自官方开源文档仓库：

| 语言生态 | 已收录版本 | 收录篇数 | 官方来源 |
| :--- | :--- | :---: | :--- |
| **Laravel PHP** | `13.x`（最新） | 105 篇 | `laravel/docs` (`13.x`) |
| **Laravel Rust** | `0.x`（最新） | 67 篇 | `laravel/rust-framework` (`0.x/docs`) |
| **Laravel Go** | `0.x`（最新） | 67 篇 | `laravel/go-framework` (`0.x/docs`) |
| **合计** | — | **239 篇** | 共计 10,058 个完整保留的代码块 |

## 核心特性

- **多版本架构与切换器**：路由规范与官方一致（`/{lang}/docs/{version}/{slug}`）。侧边栏顶部内置语言切换（PHP / Rust / Go）与版本下拉选择器，切换版本时自动保持当前阅读页面；访问旧版本或开发版本时顶部自动展示版本提示横幅；访问不带版本号的短链接（如 `/php/docs/routing`）会自动重定向至默认最新版本。
- **同主题跨语言一键切换**：阅读路由、中间件、队列等页面时，一键切换至另一语言的同一主题（自动映射 `controllers` ↔ `handlers`、`eloquent` ↔ `models`、`blade` ↔ `templates` 等跨语言对应页面）。
- **本地全文搜索**：内置中文友好的本地全文搜索（`⌘K` / `Ctrl+K`）。
- **原汁原味的代码与锚点**：全部 10,058 个官方代码块原样保留，版本内链接自动锁定当前版本，每页均提供对应版本的 `laravel.com` 英文原文直达链接。

## 快速运行

```bash
# 安装依赖
pnpm install

# 启动本地开发预览服务器（热更新）
pnpm docs:dev

# 构建纯静态 HTML 站点（产物输出至 docs/.vitepress/dist）
pnpm docs:build

# 本地预览生产构建产物
pnpm docs:preview
```

## 未来扩展新版本指南

如需新增历史版本或未来新版本（例如 PHP `12.x` / `14.x`，或 Rust / Go `1.x`）：

1. 在 `data/versions.json` 对应语言的 `versions` 数组中新增一条版本配置（`status` 可选 `"latest"` / `"archive"` / `"dev"`，若升为默认版本则同步更新 `defaultVersion`）：

```json
{
  "id": "12.x",
  "label": "12.x",
  "repo": "laravel/docs",
  "branch": "12.x",
  "docsPrefix": "",
  "status": "archive"
}
```

2. 拉取新版本官方英文原文及目录索引（自动解析官方 `documentation.md` 生成 `data/indexes/{lang}-{version}.json`）：

```bash
python3 scripts/fetch-docs.py --lang php --ver 12.x
```

3. 运行翻译工作流 `scripts/translate_workflow.py`（传入 `lang: "php", version: "12.x"`）完成中文翻译后，重新生成侧边栏、清洗链接并构建：

```bash
pnpm generate-sidebar
pnpm prepare-docs
pnpm docs:build
```

## 目录结构

```text
├── data/
│   ├── versions.json                    # 多语言多版本注册中心
│   └── indexes/{lang}-{version}.json    # 各版本独立目录结构
├── source-en/{lang}/{version}/          # 官方英文 Markdown 原文备份
├── docs/
│   ├── index.md                         # 中文站首页
│   ├── php/docs/13.x/*.md               # PHP 13.x 中文文档（105 篇）
│   ├── rust/docs/0.x/*.md               # Rust 0.x 中文文档（67 篇）
│   ├── go/docs/0.x/*.md                 # Go 0.x 中文文档（67 篇）
│   └── .vitepress/                      # VitePress 配置、侧边栏、版本映射与自定义主题
└── scripts/
    ├── fetch-docs.py                    # 按版本拉取官方 GitHub 英文文档与配图
    ├── generate-sidebar.py              # 生成多版本中文侧边栏与版本映射
    ├── translate_workflow.py            # 按版本分块并发翻译与校验工作流
    └── prepare-vitepress.py             # VitePress 语法清洗与版本内链接锁定
```
