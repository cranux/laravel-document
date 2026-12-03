# AI 辅助开发

 - [简介](#introduction)
     - [为什么选择 Laravel 进行 AI 开发？](#why-laravel-for-ai-development)
 - [Laravel Boost](#laravel-boost)
     - [安装](#installation)
     - [可用工具](#available-tools)
     - [AI 指南](#ai-guidelines)
     - [Agent 技能](#agent-skills)
     - [文档搜索](#documentation-search)
     - [Agent 集成](#agents-integration)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 具备得天独厚的优势，是进行 AI 辅助与 Agentic 开发的最佳框架。[Claude Code](https://docs.anthropic.com/en/docs/claude-code)、[OpenCode](https://opencode.ai)、[Cursor](https://cursor.com) 和 [GitHub Copilot](https://github.com/features/copilot) 等 AI 编程 Agent 的兴起彻底改变了开发者编写代码的方式。这些工具能够以前所未有的速度生成完整功能、调试复杂问题以及重构代码——但它们的效果很大程度上取决于它们对你代码库的理解程度。

<a id="why-laravel-for-ai-development" name="why-laravel-for-ai-development"></a>
### 为什么选择 Laravel 进行 AI 开发？

Laravel 明确的设计约定和清晰的项目结构，使其成为 AI 辅助开发的理想框架。当你让 AI Agent 添加一个控制器时，它能准确知道应该放在哪里；当你需要新的数据库迁移时，其命名规范和文件位置也是可预测的。这种一致性消除了在更灵活的框架中经常让 AI 工具陷入困惑的猜测过程。

除了文件组织方式之外，Laravel 富有表现力的语法和全面的文档也为 AI Agent 提供了生成准确且地道代码所需的上下文。Eloquent 关联、表单请求和中间件等特性都遵循着 Agent 能够可靠理解并复用的模式。最终由 AI 生成的代码看起来就像是由经验丰富的 Laravel 开发者编写的，而不是用通用 PHP 片段拼凑出来的。

<a id="laravel-boost" name="laravel-boost"></a>
## Laravel Boost

[Laravel Boost](https://github.com/laravel/boost) 弥合了 AI 编程 Agent 与你的 Laravel 应用之间的鸿沟。Boost 是一个配备了超过 15 个专用工具的 MCP（模型上下文协议，Model Context Protocol）服务器，能够让 AI Agent 深入了解你的应用结构、数据库、路由等信息。安装 Boost 后，你的 AI Agent 将从通用的代码助手蜕变为理解你具体应用的 Laravel 专家。

Boost 提供三大核心能力：一套用于检查和交互应用的 MCP 工具、专为 Laravel 生态打造的可组合 AI 指南，以及一个包含超过 17,000 条 Laravel 专属知识的强大文档 API。

<a id="installation" name="installation"></a>
### 安装

Boost 可安装在运行 PHP 8.1 或更高版本的 Laravel 10、11、12 和 13 应用中。首先，将 Boost 作为开发依赖进行安装：

```shell
composer require laravel/boost --dev
```

安装完成后，运行交互式安装程序：

```shell
php artisan boost:install
```

安装程序会自动检测你的 IDE 和 AI Agent，以便你选择适合项目的集成选项。Boost 将生成必要的配置文件，例如适用于兼容 MCP 编辑器的 `.mcp.json`，以及用于提供 AI 上下文的指南文件。

> [!NOTE]
> 如果你希望每位开发者自行配置各自的环境，可以安全地将生成的配置文件（如 `.mcp.json`、`CLAUDE.md` 和 `boost.json`）添加到 `.gitignore` 中。

<a id="available-tools" name="available-tools"></a>
### 可用工具

Boost 通过模型上下文协议向 AI Agent 公开了一套全面的工具。这些工具使 Agent 能够深入理解你的 Laravel 应用并与之交互：

<div class="content-list" markdown="1">

- **应用内省** - 查询 PHP 和 Laravel 版本、列出已安装的扩展包，并检查应用的配置和环境变量。
- **数据库工具** - 无需离开对话即可检查数据库结构、执行只读查询并了解数据结构。
- **路由检查** - 列出所有已注册的路由及其对应的中间件、控制器和参数。
- **Artisan 命令** - 发现可用的 Artisan 命令及其参数，使 Agent 能够针对你的任务建议并执行正确的命令。
- **日志分析** - 读取并分析应用的日志文件以协助调试问题。
- **浏览器日志** - 在使用 Laravel 前端工具进行开发时，访问浏览器控制台日志和错误信息。
- **Tinker 集成** - 通过 Laravel Tinker 在你的应用上下文中执行 PHP 代码，使 Agent 能够验证假设和行为。
- **文档搜索** - 搜索 Laravel 生态系统文档，获取与你当前安装的扩展包版本相匹配的结果。

</div>

<a id="ai-guidelines" name="ai-guidelines"></a>
### AI 指南

Boost 包含一套专为 Laravel 生态打造的全面 AI 指南。这些指南会教导 AI Agent 如何编写地道的 Laravel 代码、遵循框架规范并避免常见陷阱。指南是可组合且能感知版本的，这意味着 Agent 会接收到与你确切扩展包版本相对应的指令。

这些指南涵盖 Laravel 本身以及 Laravel 生态中超过 16 个扩展包，包括：

<div class="content-list" markdown="1">

- Livewire（2.x、3.x 和 4.x）
- Inertia.js（React、Svelte 和 Vue 版本）
- Tailwind CSS（3.x 和 4.x）
- Filament（3.x 和 4.x）
- PHPUnit
- Pest PHP
- Laravel Pint
- 以及更多

</div>

当你运行 `boost:install` 时，Boost 会自动检测你的应用所使用的扩展包，并将相关指南汇编到项目的 AI 上下文文件中。

<a id="agent-skills" name="agent-skills"></a>
### Agent 技能

[Agent 技能](https://agentskills.io/home)是一种轻量级、有针对性的知识模块，Agent 可以在处理特定领域任务时按需激活它们。与预先加载的指南不同，技能允许仅在相关时才加载详细的设计模式和最佳实践，从而减少上下文膨胀并提升 AI 生成代码的相关性。

目前已有适用于 Livewire、Inertia、Tailwind CSS、Pest 等热门 Laravel 扩展包的技能。当你运行 `boost:install` 并选择安装技能特性时，系统会根据在 `composer.json` 中检测到的扩展包自动安装相应技能。

<a id="documentation-search" name="documentation-search"></a>
### 文档搜索

Boost 内置了一个强大的文档 API，使 AI Agent 能够访问超过 17,000 条 Laravel 生态系统文档。与通用的网页搜索不同，这些文档经过了索引、向量化和过滤处理，可精准匹配你的扩展包版本。

当 Agent 需要了解某项功能的工作原理时，它可以搜索 Boost 的文档 API 并获取准确且针对特定版本的信息。这解决了 AI Agent 经常建议旧版本框架中已弃用方法或语法的常见问题。

<a id="agents-integration" name="agents-integration"></a>
### Agent 集成

Boost 可与支持模型上下文协议的主流 IDE 及 AI 工具集成。有关 Cursor、Claude Code、Codex、Gemini CLI、GitHub Copilot 和 Junie 的详细配置说明，请参阅 Boost 文档的 [配置你的 Agent](/php/docs/13.x/boost#set-up-your-agents) 部分。
