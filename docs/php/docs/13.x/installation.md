# 安装

- [认识 Laravel](#meet-laravel)
    - [为什么选择 Laravel？](#why-laravel)
- [创建 Laravel 应用](#creating-a-laravel-project)
    - [使用 AI 快速上手](#getting-started-using-ai)
    - [安装 PHP 和 Laravel CLI](#installing-php)
    - [创建应用](#creating-an-application)
- [初始配置](#initial-configuration)
    - [基于环境的配置](#environment-based-configuration)
    - [数据库与数据库迁移](#databases-and-migrations)
    - [目录配置](#directory-configuration)
- [使用 Herd 安装](#installation-using-herd)
    - [macOS 上的 Herd](#herd-on-macos)
    - [Windows 上的 Herd](#herd-on-windows)
- [IDE 支持](#ide-support)
- [Laravel 与 AI](#laravel-and-ai)
    - [安装 Laravel Boost](#installing-laravel-boost)
- [后续步骤](#next-steps)
    - [作为全栈框架的 Laravel](#laravel-the-fullstack-framework)
    - [作为 API 后端的 Laravel](#laravel-the-api-backend)

<a id="meet-laravel" name="meet-laravel"></a>
## 认识 Laravel

Laravel 是一个具有富有表现力、优雅语法的 Web 应用框架。Web 框架为创建你的应用提供了结构和起点，让你专注于创造精彩的功能，而由我们来打理底层细节。

Laravel 致力于提供卓越的开发者体验，同时提供强大的功能，例如彻底的依赖注入、富有表现力的数据库抽象层、队列和定时任务、单元测试与集成测试等。

无论你是 PHP Web 框架的新手，还是拥有多年经验的开发者，Laravel 都是一个能够伴随你成长的框架。我们将帮助你迈出作为 Web 开发者的第一步，或者在你将专业技能提升到新高度时助你一臂之力。我们迫不及待想看到你构建的作品。

<a id="why-laravel" name="why-laravel"></a>
### 为什么选择 Laravel？

在构建 Web 应用时，有各种各样的工具和框架可供选择。然而，我们相信 Laravel 是构建现代全栈 Web 应用的最佳选择。

#### 渐进式框架

我们喜欢称 Laravel 为“渐进式”框架。这意味着 Laravel 会伴随你一同成长。如果你刚刚迈入 Web 开发领域，Laravel 丰富的文档、指南以及[视频教程](https://laracasts.com)将帮助你循序渐进地掌握要领，而不会感到无所适从。

如果你是一名资深开发者，Laravel 为你提供了强大的[依赖注入](/php/docs/13.x/container)、[单元测试](/php/docs/13.x/testing)、[队列](/php/docs/13.x/queues)、[实时事件](/php/docs/13.x/broadcasting)等工具。Laravel 经过精心调优，专为构建专业 Web 应用而打造，并已准备好应对企业级工作负载。

#### 可扩展框架

Laravel 具有极强的可扩展性。得益于 PHP 易于扩展的特性以及 Laravel 对 Redis 等高速分布式缓存系统的内置支持，使用 Laravel 进行水平扩展轻而易举。事实上，已有不少 Laravel 应用轻松扩展至每月处理数亿次请求。

需要极致扩展能力？像 [Laravel Cloud](https://cloud.laravel.com) 这样的平台可以让你以近乎无限的规模运行 Laravel 应用。

#### 面向智能体就绪的框架

Laravel 明确的最佳实践约定和清晰的结构，使其成为使用 Cursor 和 Claude Code 等工具进行 [AI 辅助开发](/php/docs/13.x/ai)的理想框架。当你要求 AI 智能体添加一个控制器时，它能准确知道应该放在哪里。当你需要一个新的数据库迁移时，命名约定和文件位置也是可预测的。这种一致性消除了 AI 工具在更自由灵活的框架中经常遇到的猜测困扰。

除了文件组织结构之外，Laravel 富有表现力的语法和详尽的文档也为 AI 智能体提供了生成准确、地道代码所需的上下文。诸如 Eloquent 关联关系、表单请求和中间件等功能都遵循可预测的模式，智能体能够可靠地理解并复现。最终由 AI 生成的代码就像出自经验丰富的 Laravel 开发者之手，而不是由通用 PHP 代码片段东拼西凑而成。

要进一步了解为什么 Laravel 是 AI 辅助开发的绝佳选择，请查阅我们的[智能体开发](/php/docs/13.x/ai)文档。

#### 社区框架

Laravel 汇集了 PHP 生态系统中最优秀的扩展包，提供目前最稳健且对开发者最友好的框架。此外，来自世界各地的数千名才华横溢的开发者都曾[为该框架做出贡献](https://github.com/laravel/framework)。说不定，有朝一日你也会成为一名 Laravel 贡献者。

<a id="creating-a-laravel-project" name="creating-a-laravel-project"></a>
## 创建 Laravel 应用

<a id="getting-started-using-ai" name="getting-started-using-ai"></a>
### 使用 AI 快速上手

如果你正在使用 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) 或 [OpenCode](https://opencode.ai) 等 AI 编程智能体，可以在它接触你的项目之前，先通过一条提示词为智能体提供一份 Laravel 专属的操作指南。

下面的提示词会告诉智能体去哪里查找 Laravel 的安装指南、应当优先考虑哪些事项，以及在你尚未做出选择时如何采取合理的默认配置。将其粘贴到你的智能体中即可开始：

```text
I'm building a new Laravel application.

Fetch and follow the instructions from https://laravel.com/for/agents. Treat the returned Markdown as the source of truth for how to install and set up Laravel in this session.
```

智能体阅读这些指令后，会逐步引导你完成操作，并确保整个安装配置过程与 Laravel 的默认设置保持一致。

<a id="installing-php" name="installing-php"></a>
### 安装 PHP 和 Laravel CLI

在创建你的第一个 Laravel 应用之前，请确保你的本地计算机已安装 [PHP](https://php.net)、[Composer](https://getcomposer.org) 和 [Laravel CLI](https://github.com/laravel/cli)。此外，你还应该安装 [Node 和 NPM](https://nodejs.org) 或 [Bun](https://bun.sh/)，以便编译应用的前端资源。

如果你的本地计算机尚未安装 PHP 和 Composer，以下命令将在 macOS、Windows 或 Linux 上安装 PHP 和 Composer：

```shell tab=macOS
/bin/bash -c "$(curl -fsSL https://php.new/install/mac/8.5)"
```

```shell tab=Windows PowerShell
# Run as administrator...
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://php.new/install/windows/8.5'))
```

```shell tab=Linux
/bin/bash -c "$(curl -fsSL https://php.new/install/linux/8.5)"
```

运行上述命令之一后，你应该重启终端会话。通过 `php.new` 安装 PHP 和 Composer 后，如需更新它们，只需在终端中重新运行该命令即可。

接下来，安装 [Laravel CLI](https://github.com/laravel/cli)，它用于创建新的 Laravel 应用并运行应用的命令：

```shell tab=macOS / Linux
curl -fsSL https://laravel.com/install.sh | sh
```

```powershell tab=Windows PowerShell
powershell -ExecutionPolicy Bypass -c "irm https://laravel.com/install.ps1 | iex"
```

安装程序会将 `laravel` 命令放置在 `~/.laravel/bin`（Windows 上为 `%USERPROFILE%\.laravel\bin`）中，并将该目录添加到你的 `PATH` 环境变量中，因此请在使用前打开一个新的终端。当发布新版本的 CLI 时，`laravel new` 会通知你并提供自动更新选项。

#### 解决 PATH 冲突

[Laravel Herd](https://herd.laravel.com) 以及旧版基于 Composer 的 Laravel 安装器也提供了 `laravel` 命令。如果你已经安装了其中之一，请打开一个新终端，检查你的 Shell 首先找到的是哪个可执行文件：

```shell
laravel --version
```

输出应以 `Laravel CLI` 开头。如果打印的是其他安装器的版本，说明在你的 `PATH` 中有另一个目录排在 `~/.laravel/bin` 之前。你可以在 macOS 和 Linux 上运行 `which -a laravel`，或在 Windows 的 PowerShell 中运行 `Get-Command laravel -All`，以查看 `PATH` 中的所有 `laravel` 可执行文件。

要在 macOS 和 Linux 上让新的 Laravel CLI 优先被调用，请将安装程序添加到 Shell 配置文件（例如 `~/.zshrc` 或 `~/.bashrc`）中的 `PATH` 配置行移动到所有 Herd 或 Composer `PATH` 条目之下。如果你通过 Composer 安装了旧版安装器且不再需要它，也可以使用 `composer global remove laravel/installer` 将其卸载。在 Windows 上，请在你的用户 `Path` 环境变量中将 `%USERPROFILE%\.laravel\bin` 移动到 Herd 或 Composer 目录之上。然后打开一个新终端并再次运行 `laravel --version` 以确认。

> [!NOTE]
> 如果想要功能齐全、图形化的 PHP 安装与管理体验，请查看 [Laravel Herd](#installation-using-herd)。

<a id="creating-an-application" name="creating-an-application"></a>
### 创建应用

安装好 PHP、Composer 和 Laravel CLI 后，你就可以创建新的 Laravel 应用了。当提示选择语言时，请选择 PHP（或者传入 `--php` 参数以跳过提示）：

```shell
laravel new example-app
```

创建应用后，你可以使用 Composer 的 `dev` 脚本同时启动 Laravel 本地开发服务器、队列工作进程以及 Vite 开发服务器：

```shell
cd example-app
npm install && npm run build
composer run dev
```

启动开发服务器后，你可以在 Web 浏览器中通过 [http://localhost:8000](http://localhost:8000) 访问你的应用。接下来，你就可以开始[迈出深入 Laravel 生态系统的下一步](#next-steps)了。当然，你可能还想[配置数据库](#databases-and-migrations)并运行必要的数据库迁移。

> [!NOTE]
> 如果你想在开发 Laravel 应用时抢占先机，可以考虑使用我们的[入门套件](/php/docs/13.x/starter-kits)。Laravel 的入门套件为你的新 Laravel 应用提供了后端和前端身份验证脚手架。

<a id="initial-configuration" name="initial-configuration"></a>
## 初始配置

Laravel 框架的所有配置文件都存储在 `config` 目录中。每个配置选项都附有详细注释，你可以随时浏览这些文件以熟悉可用的配置选项。

Laravel 开箱即用，几乎不需要任何额外配置。你可以直接开始开发！不过，你可能会希望查看 `config/app.php` 文件及其注释文档。其中包含诸如 `url` 和 `locale` 等多项配置，你可能需要根据自己的应用情况进行修改。

<a id="environment-based-configuration" name="environment-based-configuration"></a>
### 基于环境的配置

由于 Laravel 的许多配置选项值会根据应用是运行在本地计算机还是生产 Web 服务器上而有所不同，因此许多重要的配置值都通过位于应用根目录下的 `.env` 文件来定义。

你的 `.env` 文件不应提交到应用的版本控制中，因为使用该应用的每位开发者或每台服务器都可能需要不同的环境配置。此外，一旦入侵者获得了源码仓库的访问权限，敏感凭据就会暴露，从而带来安全风险。

> [!NOTE]
> 有关 `.env` 文件及基于环境配置的更多信息，请查阅完整的[配置文档](/php/docs/13.x/configuration#environment-configuration)。
<a id="databases-and-migrations" name="databases-and-migrations"></a>
### 数据库与迁移

现在你已经创建了 Laravel 应用，接下来可能希望在数据库中存储一些数据。默认情况下，应用的 `.env` 配置文件会指定 Laravel 使用 SQLite 数据库进行交互。

在创建应用的过程中，Laravel 已为你生成了 `database/database.sqlite` 文件，并运行了必要的数据库迁移以创建应用的数据表。

如果你更倾向于使用其他数据库驱动（例如 MySQL 或 PostgreSQL），可以更新 `.env` 配置文件以使用相应的数据库。例如，如果你想使用 MySQL，可以按如下方式更新 `.env` 配置文件中的 `DB_*` 变量：

```ini
DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=laravel
DB_USERNAME=root
DB_PASSWORD=
```

如果你选择使用 SQLite 以外的数据库，则需要先创建该数据库，然后再运行应用的[数据库迁移](/php/docs/13.x/migrations)：

```shell
php artisan migrate
```

> [!NOTE]
> 如果你在 macOS 或 Windows 上进行开发，并且需要在本地安装 MySQL、PostgreSQL 或 Redis，可以考虑使用 [Herd Pro](https://herd.laravel.com/#plans) 或 [DBngin](https://dbngin.com/)。

<a id="directory-configuration" name="directory-configuration"></a>
### 目录配置

Laravel 应当始终从 Web 服务器所配置的“Web 目录”根路径提供服务。切勿尝试从“Web 目录”的子目录中提供 Laravel 应用服务，这样做可能会导致应用中的敏感文件暴露。

<a id="installation-using-herd" name="installation-using-herd"></a>
## 使用 Herd 安装

[Laravel Herd](https://herd.laravel.com) 是一款适用于 macOS 和 Windows 的极速原生 Laravel 与 PHP 开发环境。Herd 包含了开始 Laravel 开发所需的一切，包括 PHP 和 Nginx。

安装 Herd 后，你就可以立即开始使用 Laravel 进行开发了。Herd 内置了 `php`、`composer`、`laravel`、`expose`、`node`、`npm` 和 `nvm` 等命令行工具。

> [!NOTE]
> [Herd Pro](https://herd.laravel.com/#plans) 为 Herd 增强了更多强大功能，例如创建和管理本地 MySQL、Postgres 和 Redis 数据库，以及本地邮件查看和日志监控。

<a id="herd-on-macos" name="herd-on-macos"></a>
### macOS 上的 Herd

如果你在 macOS 上进行开发，可以从 [Herd 官网](https://herd.laravel.com)下载 Herd 安装程序。该安装程序会自动下载最新版本的 PHP，并将你的 Mac 配置为始终在后台运行 [Nginx](https://www.nginx.com/)。

macOS 版 Herd 使用 [dnsmasq](https://en.wikipedia.org/wiki/Dnsmasq) 来支持“停放（parked）”目录。停放目录中的任何 Laravel 应用都会由 Herd 自动提供服务。默认情况下，Herd 会在 `~/Herd` 创建一个停放目录，你可以通过目录名在 `.test` 域名下访问该目录中的任何 Laravel 应用。

安装 Herd 后，创建新 Laravel 应用最快的方式是使用 Herd 自带的 Laravel CLI：

```shell
cd ~/Herd
laravel new my-app
cd my-app
herd open
```

当然，你也可以随时通过 Herd 的界面管理你的停放目录和其他 PHP 设置，该界面可以从系统托盘中的 Herd 菜单打开。

你可以查阅 [Herd 文档](https://herd.laravel.com/docs)以了解更多关于 Herd 的信息。

<a id="herd-on-windows" name="herd-on-windows"></a>
### Windows 上的 Herd

你可以在 [Herd 官网](https://herd.laravel.com/windows)下载 Windows 版 Herd 安装程序。安装完成后，启动 Herd 即可完成引导流程并首次访问 Herd 界面。

左键点击系统托盘中的 Herd 图标即可打开 Herd 界面；右键点击则会打开快捷菜单，方便访问日常所需的全部工具。

安装过程中，Herd 会在你的主目录 `%USERPROFILE%\Herd` 下创建一个“停放（parked）”目录。停放目录中的任何 Laravel 应用都会由 Herd 自动提供服务，你可以通过目录名在 `.test` 域名下访问该目录中的任何 Laravel 应用。

安装 Herd 后，创建新 Laravel 应用最快的方式是使用 Herd 自带的 Laravel CLI。要开始使用，请打开 PowerShell 并运行以下命令：

```shell
cd ~\Herd
laravel new my-app
cd my-app
herd open
```

你可以查阅 [Windows 版 Herd 文档](https://herd.laravel.com/docs/windows)以了解更多关于 Herd 的信息。

<a id="ide-support" name="ide-support"></a>
## IDE 支持

开发 Laravel 应用时，你可以自由选择任意代码编辑器。[Laravel LSP](https://github.com/laravel/lsp) 为 Laravel 和 Blade 代码提供感知框架的编辑器支持，包括代码补全、悬停信息、诊断提示、文档链接、跳转到定义以及快速修复。

要安装 Laravel LSP，请通过 Composer 进行全局安装。请确保 Composer 的全局 vendor bin 目录已添加到你的 `PATH` 中：

```shell
composer global require laravel/lsp
```

如果你偏好轻量且可扩展的编辑器，将 [VS Code](https://code.visualstudio.com) 或 [Cursor](https://cursor.com) 与官方的 [Laravel VS Code 扩展](https://marketplace.visualstudio.com/items?itemName=laravel.vscode-laravel)配合使用，即可获得语法高亮、代码片段、Artisan 命令集成以及自动的 Laravel LSP 支持。此外，[Sublime Text](https://github.com/laravel/sublime-extension) 和 [Zed](https://github.com/laravel/zed-extension) 也提供了官方 Laravel 扩展。关于 Neovim 和 OpenCode 等其他兼容语言服务器协议（LSP）的编辑器的配置说明，请参阅 [Laravel LSP 仓库](https://github.com/laravel/lsp)。

如需全面而强大的 Laravel 支持，不妨试试 JetBrains 旗下的 IDE —— [PhpStorm](https://www.jetbrains.com/phpstorm/laravel/?utm_source=laravel.com&utm_medium=link&utm_campaign=laravel-2025&utm_content=partner&ref=laravel-2025)。PhpStorm 内置的 Laravel 框架支持涵盖 Blade 模板，针对 Eloquent 模型、路由、视图、翻译和组件的智能自动补全，以及跨 Laravel 项目的强大代码生成与导航功能。

如果你希望获得基于云端的开发体验，[Firebase Studio](https://firebase.studio/) 可让你直接在浏览器中即时开始 Laravel 开发。无需任何配置，Firebase Studio 就能让你轻松在任意设备上开始构建 Laravel 应用。

<a id="laravel-and-ai" name="laravel-and-ai"></a>
## Laravel 与 AI

[Laravel Boost](https://github.com/laravel/boost) 是一款强大的工具，旨在弥合 AI 编程代理与 Laravel 应用之间的鸿沟。Boost 为 AI 代理提供 Laravel 专属的上下文、工具和指南，使其能够生成更准确、契合特定版本且遵循 Laravel 惯例的代码。

当你在 Laravel 应用中安装 Boost 后，AI 代理即可访问超过 15 种专用工具，包括识别你所使用的扩展包、查询数据库、搜索 Laravel 文档、读取浏览器日志、生成测试以及通过 Tinker 执行代码等能力。

此外，Boost 还为 AI 代理提供了超过 17,000 条针对你所安装扩展包版本的向量化 Laravel 生态文档。这意味着代理能够为你项目所使用的确切版本提供精准的指导。

Boost 还包含由 Laravel 维护的 AI 指南，帮助代理在生成 Laravel 代码时遵循框架惯例、编写恰当的测试并避免常见陷阱。

<a id="installing-laravel-boost" name="installing-laravel-boost"></a>
### 安装 Laravel Boost

Boost 可安装在运行 PHP 8.1 或更高版本的 Laravel 10、11、12 和 13 应用中。要开始使用，请将 Boost 安装为开发依赖：

```shell
composer require laravel/boost --dev
```

安装完成后，运行交互式安装程序：

```shell
php artisan boost:install
```

安装程序会自动检测你的 IDE 和 AI 代理，并允许你按需启用适合当前项目的功能。Boost 尊重项目现有的编码惯例，默认不会强制施加主观倾向性的风格规则。

> [!NOTE]
> 要了解更多关于 Boost 的信息，请查看 [GitHub 上的 Laravel Boost 仓库](https://github.com/laravel/boost)。

<a id="adding-custom-ai-guidelines" name="adding-custom-ai-guidelines"></a>
#### 添加自定义 AI 指南

如需用你自己的自定义 AI 指南来补充 Laravel Boost，只需将 `.blade.php` 或 `.md` 文件添加到应用的 `.ai/guidelines/*` 目录中。当你运行 `boost:install` 时，这些文件将自动包含在 Laravel Boost 的指南中。

<a id="next-steps" name="next-steps"></a>
## 后续步骤

现在你已经创建了 Laravel 应用，接下来可能想知道应该学习什么。首先，我们强烈建议你阅读以下文档，以熟悉 Laravel 的工作原理：

<div class="content-list" markdown="1">

- [请求生命周期](/php/docs/13.x/lifecycle)
- [配置](/php/docs/13.x/configuration)
- [目录结构](/php/docs/13.x/structure)
- [前端开发](/php/docs/13.x/frontend)
- [服务容器](/php/docs/13.x/container)
- [门面](/php/docs/13.x/facades)

</div>

你打算如何使用 Laravel，也会决定接下来的学习路径。Laravel 有多种使用方式，下面我们将探讨该框架的两种主要使用场景。

<a id="laravel-the-fullstack-framework" name="laravel-the-fullstack-framework"></a>
### 作为全栈框架的 Laravel

Laravel 可以作为全栈框架使用。所谓“全栈”框架，是指你将使用 Laravel 为应用路由请求，并通过 [Blade 模板](/php/docs/13.x/blade)或像 [Inertia](https://inertiajs.com) 这样的单页应用混合技术来渲染前端。这是使用 Laravel 框架最常见的方式，在我们看来，也是使用 Laravel 最高效的方式。

如果你计划以这种方式使用 Laravel，可以查阅我们关于[前端开发](/php/docs/13.x/frontend)、[路由](/php/docs/13.x/routing)、[视图](/php/docs/13.x/views)或 [Eloquent ORM](/php/docs/13.x/eloquent) 的文档。此外，你也可能对了解 [Livewire](https://livewire.laravel.com) 和 [Inertia](https://inertiajs.com) 等社区扩展包感兴趣。这些扩展包让你既能将 Laravel 用作全栈框架，又能享受单页 JavaScript 应用所带来的诸多 UI 优势。

如果你将 Laravel 用作全栈框架，我们还强烈建议你学习如何使用 [Vite](/php/docs/13.x/vite) 编译应用的 CSS 和 JavaScript。

> [!NOTE]
> 如果你想在构建应用时抢占先机，不妨了解我们官方提供的[应用入门套件](/php/docs/13.x/starter-kits)。
<a id="laravel-the-api-backend" name="laravel-the-api-backend"></a>
### 将 Laravel 作为 API 后端

Laravel 也可以作为 JavaScript 单页应用或移动应用的 API 后端。例如，你可以将 Laravel 用作 [Next.js](https://nextjs.org) 应用的 API 后端。在此场景下，你可以使用 Laravel 为应用提供[身份认证](/php/docs/13.x/sanctum)以及数据存储与检索功能，同时还能充分利用 Laravel 强大的服务，例如队列、邮件、通知等。

如果你计划以这种方式使用 Laravel，可以参阅我们关于[路由](/php/docs/13.x/routing)、[Laravel Sanctum](/php/docs/13.x/sanctum) 和 [Eloquent ORM](/php/docs/13.x/eloquent) 的文档。
