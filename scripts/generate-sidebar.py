#!/usr/bin/env python3
"""
Generate docs/.vitepress/sidebar.ts and docs/.vitepress/versions.ts
from data/versions.json and data/indexes/{lang}-{version}.json.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSIONS_PATH = ROOT / "data" / "versions.json"
INDEXES_DIR = ROOT / "data" / "indexes"
OUT_SIDEBAR = ROOT / "docs" / ".vitepress" / "sidebar.ts"
OUT_VERSIONS = ROOT / "docs" / ".vitepress" / "versions.ts"

SECTION_ZH = {
    "Prologue": "序言",
    "Getting Started": "快速入门",
    "Architecture Concepts": "架构概念",
    "The Basics": "基础功能",
    "Frontend": "前端开发",
    "Digging Deeper": "深入进阶",
    "Security": "安全",
    "Database": "数据库",
    "Eloquent ORM": "Eloquent ORM",
    "Models": "模型（Models）",
    "AI": "AI 开发",
    "Communication": "通信通知",
    "Utilities": "实用工具",
    "Testing": "测试",
    "Packages": "官方扩展包",
}

TITLE_ZH = {
    "Release Notes": "发行说明",
    "Upgrade Guide": "升级指南",
    "Contribution Guide": "贡献指南",
    "Installation": "安装指南",
    "Development": "本地开发",
    "Configuration": "配置说明",
    "Agentic Development": "AI 智能体开发",
    "Directory Structure": "目录结构",
    "The Prelude": "Prelude 预导入",
    "Frontend": "前端开发",
    "Starter Kits": "启动套件",
    "Deployment": "项目部署",
    "Request Lifecycle": "请求生命周期",
    "Service Container": "服务容器",
    "Services": "服务容器与依赖",
    "Service Providers": "服务提供者",
    "Facades": "门面（Facades）",
    "The Context": "上下文（Context）",
    "Routing": "路由（Routing）",
    "Handlers": "处理器（Handlers）",
    "Middleware": "中间件",
    "CSRF Protection": "CSRF 保护",
    "Controllers": "控制器",
    "Requests": "HTTP 请求",
    "Responses": "HTTP 响应",
    "Views": "视图",
    "Blade Templates": "Blade 模板",
    "Templates": "模板引擎",
    "Asset Bundling": "资源打包（Vite）",
    "Asset Bundling (Vite)": "资源打包（Vite）",
    "URL Generation": "URL 生成",
    "Session": "Session 会话",
    "Cookies": "Cookies",
    "Validation": "表单验证",
    "Error Handling": "错误处理",
    "Logging": "日志记录",
    "Tracing": "链路追踪（Tracing）",
    "Inertia (React / Vue / Svelte)": "Inertia（React / Vue / Svelte）",
    "Head Metadata": "Head 元数据",
    "Artisan Console": "Artisan 命令行",
    "Console": "命令行（Console）",
    "Broadcasting": "事件广播",
    "Cache": "缓存系统",
    "Collections": "集合（Collections）",
    "Concurrency": "并发任务",
    "Concurrency and Tasks": "并发与后台任务",
    "Context": "上下文（Context）",
    "Contracts": "契约（Contracts）",
    "Events": "事件系统",
    "Feature Flags": "功能开关（Feature Flags）",
    "File Storage": "文件存储",
    "Helpers": "辅助函数",
    "HTTP Client": "HTTP 客户端",
    "Images": "图像处理",
    "Localization": "本地化与多语言",
    "Mail": "邮件发送",
    "Notifications": "消息通知",
    "Package Development": "扩展包开发",
    "Processes": "进程管理",
    "Queues": "任务队列",
    "Rate Limiting": "限流（Rate Limiting）",
    "Search": "全文搜索",
    "Strings": "字符串处理",
    "Strings and Numbers": "字符串与数字",
    "Task Scheduling": "任务调度",
    "WebSockets": "WebSockets",
    "Workflows": "工作流（Workflows）",
    "Authentication": "用户认证",
    "Authorization": "用户授权",
    "Email Verification": "邮箱验证",
    "Encryption": "数据加密",
    "Hashing": "哈希加密",
    "Password Reset": "密码重置",
    "Resetting Passwords": "密码重置",
    "Social Login": "社交登录",
    "Getting Started": "快速开始",
    "Query Builder": "查询构造器",
    "Pagination": "分页",
    "Schema Builder": "结构生成器（Schema）",
    "Migrations": "数据库迁移",
    "Seeding": "数据填充",
    "Redis": "Redis",
    "MongoDB": "MongoDB",
    "Relationships": "模型关联",
    "Mutators / Casts": "修改器与类型转换",
    "API Resources": "API 资源",
    "Serialization": "序列化",
    "Factories": "模型工厂",
    "AI SDK": "AI SDK",
    "Converse": "Converse",
    "MCP": "MCP",
    "Boost": "Boost",
    "Agent Kit": "Agent Kit",
    "Slack": "Slack 通知",
    "SMS": "短信通知（SMS）",
    "Dates and Time": "日期与时间",
    "Lottery": "抽奖与采样（Lottery）",
    "Testing": "测试指南",
    "HTTP Tests": "HTTP 测试",
    "Console Tests": "命令行测试",
    "Browser Tests": "浏览器测试（Dusk）",
    "Database": "数据库测试",
    "Mocking": "模拟测试（Mocking）",
    "Cashier (Stripe)": "Cashier (Stripe)",
    "Cashier (Paddle)": "Cashier (Paddle)",
    "Dusk": "Dusk",
    "Envoy": "Envoy",
    "Fortify": "Fortify",
    "Folio": "Folio",
    "Head": "Head",
    "Homestead": "Homestead",
    "Horizon": "Horizon",
    "Mix": "Mix",
    "Octane": "Octane",
    "Passport": "Passport",
    "Pennant": "Pennant",
    "Pint": "Pint",
    "Precognition": "Precognition",
    "Prompts": "Prompts",
    "Pulse": "Pulse",
    "Reverb": "Reverb",
    "Sail": "Sail",
    "Sanctum": "Sanctum",
    "Scout": "Scout",
    "Socialite": "Socialite",
    "Telescope": "Telescope",
    "Valet": "Valet",
}

SECTION_ITEM_OVERRIDE = {
    ("Database", "database"): "数据库入门",
    ("Eloquent ORM", "eloquent"): "Eloquent 入门",
    ("Eloquent ORM", "eloquent-collections"): "Eloquent 集合",
    ("Models", "models"): "模型入门",
    ("AI", "ai-getting-started"): "AI 开发入门",
    ("Testing", "testing"): "测试入门",
    ("Testing", "database-testing"): "数据库测试",
}


def zh_title(sec_title: str, item_title: str, slug: str) -> str:
    if (sec_title, slug) in SECTION_ITEM_OVERRIDE:
        return SECTION_ITEM_OVERRIDE[(sec_title, slug)]
    return TITLE_ZH.get(item_title, item_title)


def main():
    versions_data = json.loads(VERSIONS_PATH.read_text(encoding="utf-8"))
    sidebar = {}
    version_slug_map = {}
    client_versions = {}

    for lang in ["php", "rust", "go"]:
        cfg = versions_data[lang]
        version_slug_map[lang] = {}
        client_versions[lang] = {
            "id": lang,
            "label": cfg["label"],
            "badge": cfg["badge"],
            "defaultVersion": cfg["defaultVersion"],
            "versions": [
                {
                    "id": v["id"],
                    "label": v["label"],
                    "status": v.get("status", "latest"),
                }
                for v in cfg["versions"]
            ],
        }

        for v in cfg["versions"]:
            ver_id = v["id"]
            idx_path = INDEXES_DIR / f"{lang}-{ver_id}.json"
            if not idx_path.exists():
                raise FileNotFoundError(f"Missing index file: {idx_path}")
            meta = json.loads(idx_path.read_text(encoding="utf-8"))

            groups = []
            slugs = []
            for idx, sec in enumerate(meta["sections"]):
                sec_zh = SECTION_ZH.get(sec["title"], sec["title"])
                items = []
                for item in sec["items"]:
                    slug = item["slug"]
                    if slug not in slugs:
                        slugs.append(slug)
                    items.append({
                        "text": zh_title(sec["title"], item["title"], slug),
                        "link": f"/{lang}/docs/{ver_id}/{slug}",
                    })
                groups.append({
                    "text": sec_zh,
                    "collapsed": idx > 3,
                    "items": items,
                })

            sidebar[f"/{lang}/docs/{ver_id}/"] = groups
            version_slug_map[lang][ver_id] = slugs

    OUT_SIDEBAR.parent.mkdir(parents=True, exist_ok=True)
    OUT_SIDEBAR.write_text(
        "import type { DefaultTheme } from 'vitepress'\n\n"
        f"export const sidebar: DefaultTheme.Sidebar = {json.dumps(sidebar, ensure_ascii=False, indent=2)}\n",
        encoding="utf-8",
    )

    OUT_VERSIONS.write_text(
        "export type LangKey = 'php' | 'rust' | 'go'\n\n"
        "export interface VersionEntry {\n"
        "  id: string\n"
        "  label: string\n"
        "  status: 'latest' | 'archive' | 'dev'\n"
        "}\n\n"
        "export interface LangVersionConfig {\n"
        "  id: LangKey\n"
        "  label: string\n"
        "  badge: string\n"
        "  defaultVersion: string\n"
        "  versions: VersionEntry[]\n"
        "}\n\n"
        f"export const versionsConfig: Record<LangKey, LangVersionConfig> = {json.dumps(client_versions, ensure_ascii=False, indent=2)}\n\n"
        f"export const versionSlugMap: Record<LangKey, Record<string, string[]>> = {json.dumps(version_slug_map, ensure_ascii=False, indent=2)}\n\n"
        "export const crossLangAlias: Record<string, Partial<Record<LangKey, string>>> = {\n"
        "  controllers: { rust: 'handlers', go: 'handlers' },\n"
        "  handlers: { php: 'controllers' },\n"
        "  blade: { rust: 'templates', go: 'templates' },\n"
        "  templates: { php: 'blade' },\n"
        "  artisan: { rust: 'console', go: 'console' },\n"
        "  console: { php: 'artisan' },\n"
        "  concurrency: { rust: 'tasks', go: 'tasks' },\n"
        "  tasks: { php: 'concurrency' },\n"
        "  eloquent: { rust: 'models', go: 'models' },\n"
        "  models: { php: 'eloquent' },\n"
        "  'eloquent-relationships': { rust: 'model-relationships', go: 'model-relationships' },\n"
        "  'model-relationships': { php: 'eloquent-relationships' },\n"
        "  'eloquent-factories': { rust: 'factories', go: 'factories' },\n"
        "  factories: { php: 'eloquent-factories' },\n"
        "  container: { go: 'services' },\n"
        "  services: { php: 'container', rust: 'container' },\n"
        "  pennant: { rust: 'feature-flags', go: 'feature-flags' },\n"
        "  'feature-flags': { php: 'pennant' },\n"
        "  socialite: { rust: 'social-login', go: 'social-login' },\n"
        "  'social-login': { php: 'socialite' },\n"
        "}\n",
        encoding="utf-8",
    )

    old_slugmap = ROOT / "docs" / ".vitepress" / "slugMap.ts"
    if old_slugmap.exists():
        old_slugmap.unlink()

    print(f"Generated {OUT_SIDEBAR} and {OUT_VERSIONS}")


if __name__ == "__main__":
    main()
