# Laravel Boost

- [简介](#introduction)
- [安装](#installation)
    - [配置你的 Agent](#set-up-your-agents)
    - [保持 Boost 资源更新](#keeping-boost-resources-updated)
- [MCP 服务器](#mcp-server)
    - [可用的 MCP 工具](#available-mcp-tools)
    - [手动注册 MCP 服务器](#manually-registering-the-mcp-server)
- [AI 指南](#ai-guidelines)
    - [可用的 AI 指南](#available-ai-guidelines)
    - [添加自定义 AI 指南](#adding-custom-ai-guidelines)
    - [覆盖 Boost AI 指南](#overriding-boost-ai-guidelines)
    - [第三方扩展包 AI 指南](#third-party-package-ai-guidelines)
- [Agent 技能](#agent-skills)
    - [可用技能](#available-skills)
    - [自定义技能](#custom-skills)
    - [覆盖技能](#overriding-skills)
    - [第三方扩展包技能](#third-party-package-skills)
- [指南与技能对比](#guidelines-vs-skills)
- [项目规则](#project-rules)
    - [记录规则](#recording-rules)
    - [推断应用的约定](#inferring-your-applications-conventions)
    - [禁用项目规则](#disabling-project-rules)
- [文档 API](#documentation-api)
- [扩展 Boost](#extending-boost)
    - [为其他 IDE / AI Agent 添加支持](#adding-support-for-other-ides-ai-agents)

<a id="introduction" name="introduction"></a>
## 简介

Laravel Boost 通过提供核心指南和 Agent 技能来加速 AI 辅助开发，帮助 AI Agent 编写符合 Laravel 最佳实践的高质量 Laravel 应用。

Boost 还提供了强大的 Laravel 生态文档 API，它将内置的 MCP 工具与包含超过 17,000 条 Laravel 专属信息的庞大知识库相结合，并利用基于向量嵌入（embeddings）的语义搜索能力加以增强，从而提供精准且具备上下文感知的结果。Boost 会引导 Claude Code 和 Cursor 等 AI Agent 使用该 API 来了解最新的 Laravel 特性与最佳实践。

<a id="installation" name="installation"></a>
## 安装

可以通过 Composer 安装 Laravel Boost：

```shell
composer require laravel/boost --dev
```

接下来，安装 MCP 服务器和编码指南：

```shell
php artisan boost:install
```

`boost:install` 命令会为你在安装过程中选择的编程 Agent 生成相应的 Agent 指南和技能文件。如果 `CLAUDE.md` 或 `AGENTS.md` 等指南文件已经存在，Boost 只会替换其 `<laravel-boost-guidelines>` 块内的内容，因此你在该块之外编写的任何内容都会被保留。

安装好 Laravel Boost 后，你就可以开始使用 Cursor、Claude Code 或你喜欢的 AI Agent 进行编程了。

> [!NOTE]
> 你可以放心地将生成的 MCP 配置文件（`.mcp.json`）、指南文件（`CLAUDE.md`、`AGENTS.md`、`junie/` 等）以及 `boost.json` 配置文件添加到应用的 `.gitignore` 中，因为这些文件会在运行 `boost:install` 和 `boost:update` 时自动重新生成。

<a id="set-up-your-agents" name="set-up-your-agents"></a>
### 配置你的 Agent

```text tab=Cursor
1. Open the command palette (`Cmd+Shift+P` or `Ctrl+Shift+P`)
2. Press `enter` on "/open MCP Settings"
3. Turn the toggle on for `laravel-boost`
```

```text tab=Claude Code
Claude Code support is typically enabled automatically. If you find it isn't, open a shell in the project's directory and run the following command:

claude mcp add -s local -t stdio laravel-boost php artisan boost:mcp
```

```text tab=Codex
Codex support is typically enabled automatically. If you find it isn't, open a shell in the project's directory and run the following command:

codex mcp add laravel-boost -- php "artisan" "boost:mcp"
```

```text tab=GitHub Copilot (VS Code)
1. Open the command palette (`Cmd+Shift+P` or `Ctrl+Shift+P`)
2. Press `enter` on "MCP: List Servers"
3. Arrow to `laravel-boost` and press `enter`
4. Choose "Start server"
```

```text tab=Junie
1. Press `shift` twice to open the command palette
2. Search "MCP Settings" and press `enter`
3. Check the box next to `laravel-boost`
4. Click "Apply" at the bottom right
```

<a id="keeping-boost-resources-updated" name="keeping-boost-resources-updated"></a>
### 保持 Boost 资源更新

你可能需要定期更新本地的 Boost 资源（AI 指南和技能），以确保它们反映你已安装的 Laravel 生态扩展包的最新版本。为此，你可以使用 `boost:update` Artisan 命令。

```shell
php artisan boost:update
```

你还可以将其添加到 Composer 的 "post-update-cmd" 脚本中来自动执行此过程：

```json
{
  "scripts": {
    "post-update-cmd": [
      "@php artisan boost:update --ansi"
    ]
  }
}
```

默认情况下，`boost:update` 命令还会扫描你的应用以查找新安装的扩展包，并提示发布对应的指南和技能。当命令以非交互方式运行时（例如通过 Composer 脚本运行），此提示会被跳过。如果你希望 Boost 仅更新应用中已发布的现有 Boost 资源，可以使用 `--no-discover` 选项：

```shell
php artisan boost:update --no-discover
```

<a id="mcp-server" name="mcp-server"></a>
## MCP 服务器

Laravel Boost 提供了一个 MCP（Model Context Protocol，模型上下文协议）服务器，用于暴露供 AI Agent 与你的 Laravel 应用交互的工具。这些工具使 Agent 能够检查应用结构、查询数据库、执行代码等。

<a id="available-mcp-tools" name="available-mcp-tools"></a>
### 可用的 MCP 工具

<div class="overflow-auto">

| 名称 | 说明 |
| ---- | ---- |
| Application Info（应用信息） | 读取 PHP 与 Laravel 版本、数据库引擎、带版本号的生态扩展包列表以及 Eloquent 模型 |
| Browser Logs（浏览器日志） | 从浏览器读取日志和错误 |
| Database Connections（数据库连接） | 检查可用的数据库连接，包括默认连接 |
| Database Query（数据库查询） | 对数据库执行查询 |
| Database Schema（数据库结构） | 读取数据库结构（Schema） |
| Get Absolute URL（获取绝对 URL） | 将相对路径 URI 转换为绝对路径，以便 Agent 生成有效的 URL |
| Last Error（最近错误） | 从应用的日志文件中读取最后一条错误 |
| Read Log Entries（读取日志条目） | 读取最近 N 条日志记录 |
| Record Rule（记录规则） | 将持久的[项目规则](#project-rules)记录到 `.ai/rules` 中，以便后续的 Agent 继承 |
| Search Docs（搜索文档） | 查询 Laravel 托管的文档 API 服务，根据已安装的扩展包检索文档 |

</div>

<a id="manually-registering-the-mcp-server" name="manually-registering-the-mcp-server"></a>
### 手动注册 MCP 服务器

有时你可能需要手动将 Laravel Boost MCP 服务器注册到你使用的编辑器中。你应使用以下信息来注册 MCP 服务器：

<table>
<tr><td><strong>命令</strong></td><td><code>php</code></td></tr>
<tr><td><strong>参数</strong></td><td><code>artisan boost:mcp</code></td></tr>
</table>

JSON 示例：

```json
{
    "mcpServers": {
        "laravel-boost": {
            "command": "php",
            "args": ["artisan", "boost:mcp"]
        }
    }
}
```

<a id="ai-guidelines" name="ai-guidelines"></a>
## AI 指南

AI 指南是可组合的指令文件，会在启动时预先加载，用于为 AI Agent 提供关于 Laravel 生态扩展包的核心上下文。这些指南包含核心约定、最佳实践以及特定于框架的模式，有助于 Agent 生成一致且高质量的代码。

<a id="available-ai-guidelines" name="available-ai-guidelines"></a>
### 可用的 AI 指南

Laravel Boost 为以下扩展包和框架内置了 AI 指南。`core` 指南为指定扩展包提供适用于所有版本的通用性建议。

<div class="overflow-auto">

| 扩展包 | 支持的版本 |
| ------ | ---------- |
| Core & Boost | core |
| Laravel Framework | core, 10.x, 11.x, 12.x, 13.x |
| Livewire | core, 2.x, 3.x, 4.x |
| Flux UI | core, free, pro |
| Folio | core |
| Herd | core |
| Inertia Laravel | core, 1.x, 2.x, 3.x |
| Inertia React | core, 1.x, 2.x, 3.x |
| Inertia Vue | core, 1.x, 2.x, 3.x |
| Inertia Svelte | core, 1.x, 2.x, 3.x |
| MCP | core |
| Pennant | core |
| Pest | core, 3.x, 4.x |
| PHPUnit | core |
| Pint | core |
| Sail | core |
| Tailwind CSS | core, 3.x, 4.x |
| Livewire Volt | core |
| Wayfinder | core |
| Enforce Tests（强制测试） | conditional（按条件） |

</div>

> **注意：** 要保持你的 AI 指南为最新状态，请参阅[保持 Boost 资源更新](#keeping-boost-resources-updated)部分。

<a id="adding-custom-ai-guidelines" name="adding-custom-ai-guidelines"></a>
### 添加自定义 AI 指南

要使用你自己的自定义 AI 指南来扩展 Laravel Boost，请将 `.blade.php` 或 `.md` 文件添加到应用的 `.ai/guidelines/*` 目录中。当你运行 `boost:install` 时，这些文件会自动与 Laravel Boost 的指南一起被包含进来。

<a id="overriding-boost-ai-guidelines" name="overriding-boost-ai-guidelines"></a>
### 覆盖 Boost AI 指南

你可以通过创建文件路径匹配的自定义指南来覆盖 Boost 的内置 AI 指南。当你创建的自定义指南路径与现有的 Boost 指南路径匹配时，Boost 将使用你的自定义版本，而不是内置版本。

例如，要覆盖 Boost 的“Inertia React v2 表单指南（Inertia React v2 Form Guidance）”，请在 `.ai/guidelines/inertia-react/2/forms.blade.php` 创建一个文件。当你运行 `boost:install` 时，Boost 将包含你的自定义指南，而不是默认指南。

<a id="third-party-package-ai-guidelines" name="third-party-package-ai-guidelines"></a>
### 第三方扩展包 AI 指南

如果你维护了一个第三方扩展包，并希望 Boost 为其包含 AI 指南，可以通过在扩展包中添加 `resources/boost/guidelines/core.blade.php` 文件来实现。当你扩展包的用户运行 `php artisan boost:install` 时，Boost 会自动加载你的指南。

AI 指南应当简要概述你的扩展包的功能，说明所需的文件结构或约定，并解释如何创建或使用其主要特性（附带示例命令或代码片段）。请保持内容简洁、可执行且聚焦于最佳实践，以便 AI 能为你的用户生成正确的代码。以下是一个示例：

```markdown
## Package Name

This package provides [brief description of functionality].

### Features

- Feature 1: [clear & short description].
- Feature 2: [clear & short description]. Example usage:

@verbatim
<code-snippet name="How to use Feature 2" lang="php">
$result = PackageName::featureTwo($param1, $param2);
</code-snippet>
@endverbatim
```

<a id="agent-skills" name="agent-skills"></a>
## Agent 技能

[Agent 技能](https://agentskills.io/home)是轻量级、有针对性的知识模块，Agent 可以在处理特定领域的工作时按需激活它们。与预先加载的指南不同，技能允许仅在相关时才加载详细的模式和最佳实践，从而减少上下文膨胀并提高 AI 生成代码的相关性。

当你运行 `boost:install` 并选择启用技能功能时，系统会根据 `composer.json` 中检测到的扩展包自动安装技能。例如，如果你的项目包含 `livewire/livewire`，则会自动安装 `livewire-development` 技能。Boost 自带的技能（例如 `infer-conventions`）无论你安装了哪些扩展包都会被安装。

<a id="available-skills" name="available-skills"></a>
### 可用技能

<div class="overflow-auto">

| 技能 | 扩展包 |
| ---- | ------ |
| fluxui-development | Flux UI |
| folio-routing | Folio |
| infer-conventions | Boost |
| inertia-react-development | Inertia React |
| inertia-svelte-development | Inertia Svelte |
| inertia-vue-development | Inertia Vue |
| livewire-development | Livewire |
| mcp-development | MCP |
| pennant-development | Pennant |
| pest-testing | Pest |
| tailwindcss-development | Tailwind CSS |
| volt-development | Volt |
| wayfinder-development | Wayfinder |

</div>

> **注意：** 要保持你的技能为最新状态，请参阅[保持 Boost 资源更新](#keeping-boost-resources-updated)部分。

<a id="custom-skills" name="custom-skills"></a>
### 自定义技能

要创建你自己的自定义技能，请将 `SKILL.md` 文件添加到应用的 `.ai/skills/{skill-name}/` 目录中。当你运行 `boost:update` 时，你的自定义技能会与 Boost 的内置技能一起被安装。

例如，为应用的业务逻辑创建一个自定义技能：

```
.ai/skills/creating-invoices/SKILL.md
```

<a id="overriding-skills" name="overriding-skills"></a>
### 覆盖技能

你可以通过创建名称匹配的自定义技能来覆盖 Boost 的内置技能。当你创建的自定义技能名称与现有的 Boost 技能名称匹配时，Boost 将使用你的自定义版本，而不是内置版本。

例如，要覆盖 Boost 的 `livewire-development` 技能，请在 `.ai/skills/livewire-development/SKILL.md` 创建一个文件。当你运行 `boost:update` 时，Boost 将包含你的自定义技能，而不是默认技能。

<a id="third-party-package-skills" name="third-party-package-skills"></a>
### 第三方扩展包技能

如果你维护了一个第三方扩展包，并希望 Boost 为其包含技能，可以通过在扩展包中添加 `resources/boost/skills/{skill-name}/SKILL.md` 文件来实现。当你扩展包的用户运行 `php artisan boost:install` 时，Boost 会根据用户偏好自动安装你的技能。

Boost 技能支持 [Agent Skills 格式](https://agentskills.io/what-are-skills)，其目录结构应为一个包含 `SKILL.md` 文件的文件夹，其中包含 YAML frontmatter 和 Markdown 指令。`SKILL.md` 文件必须包含必需的 frontmatter（`name` 和 `description`），并可选择性地包含脚本、模板和参考资料。

技能应当说明任何必需的文件结构或约定，并解释如何创建或使用其主要特性（附带示例命令或代码片段）。请保持内容简洁、可执行且聚焦于最佳实践，以便 AI 能为你的用户生成正确的代码：

```markdown
---
name: package-name-development
description: Build and work with PackageName features, including components and workflows.
---

# Package Name Development

## When to use this skill
Use this skill when working with PackageName features...

## Features

- Feature 1: [clear & short description].
- Feature 2: [clear & short description]. Example usage:

$result = PackageName::featureTwo($param1, $param2);
```

<a id="guidelines-vs-skills" name="guidelines-vs-skills"></a>
## 指南与技能对比

Laravel Boost 提供了两种不同的方式来为 AI Agent 提供关于你应用的上下文：**指南（guidelines）**和**技能（skills）**。

**指南**会在 AI Agent 启动时预先加载，提供广泛适用于整个代码库的 Laravel 约定与最佳实践的核心上下文。

**技能**会在处理特定任务时按需激活，包含针对特定领域（如 Livewire 组件或 Pest 测试）的详细模式。仅在相关时才加载技能可以减少上下文膨胀并提升代码质量。

<div class="overflow-auto">

| 维度 | 指南 | 技能 |
| ---- | ---- | ---- |
| **加载方式** | 预先加载，始终存在 | 按需加载，仅在相关时激活 |
| **适用范围** | 广泛、基础性 | 聚焦、面向特定任务 |
| **用途** | 核心约定与最佳实践 | 详细实现模式 |

</div>

指南和技能都用于描述 Laravel 生态系统。要记录你自己应用的约定，你应该使用[项目规则](#project-rules)。
<a id="project-rules" name="project-rules"></a>
## 项目规则

指南和技能教导智能体如何编写 Laravel 代码，而项目规则则教导它们如何编写你的应用程序。规则是指那些你在每个新会话中原本都需要重复解释的内容：

<div class="content-list" markdown="1">

- 你、你的智能体或你的队友在开发过程中做出的决策。
- 难以让智能体遵循的代码风格指南与偏好。
- 无法从周围代码中推断出的陷阱和约束。

</div>

规则以 Markdown 文件的形式存储在应用程序的 `.ai/rules` 目录中，并应提交到版本控制中。与智能体自身的记忆（仅限个人且作用于单个会话）不同，你的规则会与你的团队以及每一个参与开发你应用程序的智能体共享。

每个规则文件都会在其 frontmatter 中声明它所适用的文件 glob 模式：

```markdown
---
paths:
  - app/Http/Controllers/**
---

# Http Controllers

## Extend BaseController for tenant scoping

All controllers must extend `App\Http\Controllers\BaseController`, which applies the
current tenant's query scope. Extending Laravel's base controller directly will leak
data across tenants.
```

此外，Boost 还维护了一个 `.ai/rules/index.md` 文件，用于将 glob 模式映射到对应的规则文件。智能体被指示在规划或编辑任何文件之前先查阅此索引，因此只有当规则与当前任务相关时才会被加载：

```markdown
# Project Rules Index

Before planning or editing, find the row whose globs match the file's path and read that rule file.

| Applies to | Rule file |
| --- | --- |
| app/Http/Controllers/** | .ai/rules/controllers.md |
| app/Models/** | .ai/rules/models.md |
```

> [!NOTE]
> 与 `.mcp.json` 和生成的指南文件不同，`.ai/rules` 目录应当提交到版本控制中，以便与你的团队共享这些规则。

<a id="recording-rules" name="recording-rules"></a>
### 记录规则

要记录一条规则，你只需让你的智能体记住它即可：

```text
Remember that all money values are stored as integer cents, never as floats.
```

智能体将调用 Boost 的 `record-rule` MCP 工具，并传入 `glob`、简短的 `title` 和 `note`。随后，Boost 会将该规则归档到匹配的区域下（如有需要会创建相应的规则文件），并更新索引。

你应当始终使用 `record-rule` 工具来记录规则，而不是手动创建规则文件。Boost 在记录规则的过程中会重新生成 `.ai/rules/index.md`，而智能体正是依赖该索引来发现哪些规则适用于它们正在处理的文件。手动添加的规则文件在下次索引重新生成之前将不会被发现。

<a id="inferring-your-applications-conventions" name="inferring-your-applications-conventions"></a>
### 推断应用程序的约定

在后续开发中逐条记录规则效果很好；然而，现有的应用程序往往已经积累了多年的约定。`infer-conventions` 技能可以根据你已经编写的代码自动生成初始规则。要开始使用，只需让你的智能体调用该技能：

```text
Use the infer-conventions skill
```

该技能会对照一份包含多个 Laravel 约定维度的清单扫描你的应用程序，涵盖验证、控制器、授权、模型、架构、测试、前端、数据库和控制台，随后还会进行一轮开放式扫描，以识别基类、共享 Trait 和模块布局等模式。

该技能记录的是你代码中实际采用的做法，而非它“应该”如何去做。它仅记录有充分依据且非默认的约定，跳过框架默认行为以及 Pint 或 Rector 已经强制执行的规范，并对确实存在混用的模式进行报告而非直接记录。在写入任何规则之前，该技能会将发现的每项约定及其支撑依据呈现给你审批。如果你希望该技能无需确认直接记录所有发现的约定，可以对它说“yolo”。

<a id="disabling-project-rules" name="disabling-project-rules"></a>
### 禁用项目规则

项目规则默认处于启用状态。要完全禁用它们，请定义以下环境变量。这将移除 `record-rule` MCP 工具，并停止 Boost 对 `.ai/rules` 目录的管理：

```ini
BOOST_RULES_ENABLED=false
```

<a id="documentation-api" name="documentation-api"></a>
## 文档 API

Laravel Boost 包含一个文档 API，为 AI 智能体提供访问涵盖超过 17,000 条 Laravel 专属信息的庞大知识库的能力。该 API 使用基于向量的语义搜索来提供精准且具有上下文感知的结果。

`Search Docs` MCP 工具允许智能体查询 Laravel 托管的文档 API 服务，根据你已安装的扩展包检索文档。Boost 的 AI 指南和技能会自动指示你的编程智能体使用此 API。

<div class="overflow-auto">

| 扩展包            | 支持的版本             |
| ----------------- | ---------------------- |
| Laravel Framework | 10.x, 11.x, 12.x, 13.x |
| Filament          | 2.x, 3.x, 4.x, 5.x     |
| Flux UI           | 2.x 免费版, 2.x 专业版 |
| Inertia           | 1.x, 2.x               |
| Livewire          | 1.x, 2.x, 3.x, 4.x     |
| Nova              | 4.x, 5.x               |
| Pest              | 3.x, 4.x               |
| Tailwind CSS      | 3.x, 4.x               |

</div>

<a id="extending-boost" name="extending-boost"></a>
## 扩展 Boost

Boost 开箱即支持许多流行的 IDE 和 AI 智能体。如果你的编程工具尚未受支持，你可以创建自己的智能体并将其集成到 Boost 中。

<a id="adding-support-for-other-ides-ai-agents" name="adding-support-for-other-ides-ai-agents"></a>
### 为其他 IDE / AI 智能体添加支持

要为新的 IDE 或 AI 智能体添加支持，请创建一个继承自 `Laravel\Boost\Install\Agents\Agent` 的类，并根据你的需要实现以下一个或多个契约（Contract）：

- `Laravel\Boost\Contracts\SupportsGuidelines` - 添加对 AI 指南的支持。
- `Laravel\Boost\Contracts\SupportsMcp` - 添加对 MCP 的支持。
- `Laravel\Boost\Contracts\SupportsSkills` - 添加对智能体技能的支持。

<a id="writing-the-agent" name="writing-the-agent"></a>
#### 编写智能体

```php
<?php

declare(strict_types=1);

namespace App;

use Laravel\Boost\Contracts\SupportsGuidelines;
use Laravel\Boost\Contracts\SupportsMcp;
use Laravel\Boost\Contracts\SupportsSkills;
use Laravel\Boost\Install\Agents\Agent;

class CustomAgent extends Agent implements SupportsGuidelines, SupportsMcp, SupportsSkills
{
    // Your implementation...
}
```

有关示例实现，请参阅 [ClaudeCode.php](https://github.com/laravel/boost/blob/main/src/Install/Agents/ClaudeCode.php)。

<a id="registering-the-agent" name="registering-the-agent"></a>
#### 注册智能体

在应用程序的 `App\Providers\AppServiceProvider` 的 `boot` 方法中注册你的自定义智能体：

```php
use Laravel\Boost\Boost;

public function boot(): void
{
    Boost::registerAgent('customagent', CustomAgent::class);
}
```

注册完成后，运行 `php artisan boost:install` 时即可选择你的智能体。
