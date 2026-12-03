# 安装

- [认识 Laravel](#meet-laravel)
- [创建应用](#creating-an-application)
    - [安装 Laravel CLI](#installing-the-laravel-cli)
    - [创建你的应用](#creating-your-application)
    - [数据库与迁移](#databases-and-migrations)
    - [运行应用](#running-the-application)
- [在生产环境中运行](#running-in-production)
    - [健康检查](#health-checks)
- [部署到 Laravel Cloud](#deploying-to-laravel-cloud)
- [后续步骤](#next-steps)

<a id="meet-laravel" name="meet-laravel"></a>
## 认识 Laravel

> [!WARNING]
> Laravel for Rust 目前处于 Beta 阶段。1.0 之前的版本可能会包含 API 和配置方面的破坏性变更。

Laravel for Rust 是一个全栈 Web 应用框架。它内置了每个 Web 应用都需要的路由、中间件、会话、数据库工具、队列和测试辅助工具，让你可以专注于应用本身的功能开发。

Laravel 基于 [Axum](https://docs.rs/axum) 和 [Tokio](https://tokio.rs) 构建，这为它提供了坚实且完全异步的基础：少量线程即可处理数千个并发请求，等待数据库或其他服务的请求绝不会阻塞其余请求。在此基础之上，Laravel 提供了用于构建大型应用的多项全栈功能，涵盖身份验证、数据验证、队列、邮件、通知以及事件广播等。

<a id="creating-an-application" name="creating-an-application"></a>
## 创建应用

在创建你的第一个 Laravel 应用之前，请先在你的计算机上安装 Rust、Node.js 和 Git。

Laravel 需要 Rust 1.99 或更高版本。如果你尚未安装 Rust，请使用 Rust 官方安装器 [rustup](https://rustup.rs) 进行安装：

```shell
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

在 Windows 上，请改为从 [rustup.rs](https://rustup.rs) 下载安装程序。如果你已经安装了 Rust，请运行 `rustup update` 以获取最新的稳定版本。

你的应用前端使用 Node.js 构建。请从 [Node.js 官网](https://nodejs.org/en/download) 下载 LTS 版本，该页面提供了适用于 macOS 和 Windows 的图形化安装程序。大多数计算机已经安装了 Git；如果你的计算机上没有，请从 [Git 官网](https://git-scm.com/downloads) 下载。

<a id="installing-the-laravel-cli" name="installing-the-laravel-cli"></a>
### 安装 Laravel CLI

Laravel CLI 用于创建新应用并运行应用的命令。在 macOS 和 Linux 上，使用以下命令安装它：

```shell
curl -fsSL https://laravel.com/install.sh | sh
```

在 Windows 上，请改为在 PowerShell 中运行以下命令：

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://laravel.com/install.ps1 | iex"
```

安装程序会将 `laravel` 命令放置到 `~/.laravel/bin` 并把该目录添加到你的 `PATH` 中，因此在使用之前请打开一个新的终端。当新版本的 CLI 发布时，`laravel new` 会向你提示并询问是否为你更新。

#### 解决 PATH 冲突

[Laravel Herd](https://herd.laravel.com) 以及旧版基于 Composer 的 Laravel 安装器同样提供了 `laravel` 命令。如果你安装了其中任意一个，请打开一个新终端并检查你的 Shell 最先找到的是哪个二进制文件：

```shell
laravel --version
```

输出应当以 `Laravel CLI` 开头。如果它打印了其他安装器的版本，说明在你的 `PATH` 中有另一个目录排在 `~/.laravel/bin` 之前。你可以在 macOS 和 Linux 上运行 `which -a laravel`，或在 Windows 的 PowerShell 中运行 `Get-Command laravel -All`，来查看 `PATH` 上的每一个 `laravel` 二进制文件。

要在 macOS 和 Linux 上让新的 Laravel CLI 优先被找到，请将安装程序添加到你 Shell 配置文件（例如 `~/.zshrc` 或 `~/.bashrc`）中的 `PATH` 行移动到所有 Herd 或 Composer 的 `PATH` 条目之后。如果你是通过 Composer 安装的旧版安装器且不再需要它，也可以使用 `composer global remove laravel/installer` 将其移除。在 Windows 上，请在你的用户 `Path` 环境变量中将 `%USERPROFILE%\.laravel\bin` 移动到 Herd 或 Composer 目录的上方。然后打开一个新终端并再次运行 `laravel --version` 进行确认。

<a id="creating-your-application" name="creating-your-application"></a>
### 创建你的应用

现在使用 `laravel new` 创建你的应用。当它询问你想使用哪种语言时，选择 Rust。如果你想跳过该问题（例如在脚本中），可以传入 `--rust`：

```shell
laravel new example-app
cd example-app
```

CLI 会将新应用下载到 `example-app` 目录中，创建其 `.env` 文件，安装前端依赖并完成编译，因此你的第一条命令就能立即运行。你的新应用已预先配置好了 [Inertia](/rust/docs/0.x/inertia)、React、TypeScript、Tailwind 和 [Vite Plus](https://viteplus.dev/)。

CLI 还会生成应用的加密密钥，并将其设置为 `.env` 中的 `APP_KEY`。该密钥用于加密你的 Cookie 和会话，因此请妥善保密。如果日后需要更改它，请遵循[密钥轮换指南](/rust/docs/0.x/encryption#gracefully-rotating-encryption-keys)。

你的 `.env` 文件存放了本地计算机与服务器之间会有所不同的设置，例如数据库 URL 和 API 密钥。由于它包含敏感密钥，切勿将其提交到版本控制中。[配置指南](/rust/docs/0.x/configuration)详细介绍了 `.env` 以及 `src/config/` 中的配置文件。

> [!NOTE]
> 无论你的项目叫什么名字，你的应用库名始终为 `app`，因此你的导入路径都以 `app::` 开头。要重命名项目，请修改 `Cargo.toml` 中 `[package]` 部分的 `name`。

<a id="databases-and-migrations" name="databases-and-migrations"></a>
### 数据库与迁移

你的应用会将用户、队列任务和其他数据存储在数据库中，因此在启动应用前请先配置好数据库。新应用默认使用 PostgreSQL，我们建议在开发时使用与生产环境相同的数据库，以确保你的查询、数据库迁移和测试具有一致的行为。默认情况下，你的 `.env` 文件会连接到名为 `laravel` 的本地 PostgreSQL 数据库：

```ini
DB_CONNECTION=postgres
DATABASE_URL=postgres://postgres@127.0.0.1/laravel
```

> [!NOTE]
> 如果你尚未在本地安装 PostgreSQL，可以使用 [DBngin](https://dbngin.com/)（macOS 和 Windows）或 [Postgres.app](https://postgresapp.com/)（macOS），只需点击几下即可启动本地 PostgreSQL 服务。

你可以根据自己的数据库修改这些默认设置。[数据库指南](/rust/docs/0.x/database#configuration)详细介绍了这些配置项。随后在应用目录中运行[数据库迁移](/rust/docs/0.x/migrations)，以创建 `users`、`sessions` 和队列数据表：

```shell
laravel migrate
```

如果数据库尚不存在，`migrate` 会询问是否为你创建它。

你也可以改用 SQLite 或 MySQL。在 `Cargo.toml` 中，将 `laravel-rust` 的 `database-postgres` feature 替换为 `database-sqlite` 或 `database-mysql`，然后将 `.env` 指向你的数据库：

```ini
DB_CONNECTION=sqlite
DATABASE_URL=sqlite://storage/app/database.sqlite?mode=rwc
```

`?mode=rwc` 选项会指示 SQLite 在应用首次连接时创建数据库文件。你的应用[数据库迁移](/rust/docs/0.x/migrations)适用于所有受支持的数据库。

<a id="running-the-application" name="running-the-application"></a>
### 运行应用

接下来，使用 `laravel dev` 启动你的应用，它会同时启动应用本身、一个队列工作进程以及 Vite Plus：

```shell
laravel dev
```

应用启动后，在浏览器中访问 `http://127.0.0.1:8000` 即可看到欢迎页面。当你修改 Rust 代码或 `.env` 文件时，应用会自动重新编译并重启，待服务器恢复后浏览器中的页面也会随之刷新。

在 Vite 运行期间，你对前端代码的修改会通过热重载实时呈现在浏览器中；当你编辑 `resources/views/` 中的模板时，页面也会自动刷新。

你的应用还自带控制台命令，例如用于[列出所有路由](/rust/docs/0.x/routing#listing-your-routes)的 `route:list`。你可以在应用目录或其任意子目录中通过 `laravel` 来运行这些命令。CLI 会先编译你的应用，且仅在构建失败时才显示编译器输出：

```shell
laravel route:list
```

要查看应用拥有的所有命令，请运行 `laravel list`。

要检查前端的代码格式、Lint 规则和类型，请运行 `npm run check`。要自动应用可修复的问题，请运行 `npm run check:fix`。

<a id="running-in-production" name="running-in-production"></a>
## 在生产环境中运行

当你准备好查看应用在生产环境中的运行效果时，请停止 Vite，构建前端资源，并以发布（release）模式运行应用：

```shell
npm run build
cargo run --release
```

如果你使用 Inertia 的[服务端渲染](https://inertiajs.com/docs/v3/advanced/server-side-rendering)，请设置 `INERTIA_SSR=true` 并改用 `npm run build:ssr` 进行构建，然后随你的应用一起运行 `node bootstrap/ssr/app.js`。

当你准备好将应用部署到服务器时，[部署指南](/rust/docs/0.x/deployment)会带你了解如何在生产环境中构建、配置和运行应用。

> [!WARNING]
> 在部署之前，请检查 `APP_ENV` 是否为 `production` 且 `APP_DEBUG` 是否为 `false`。在开启调试模式的情况下，服务器错误会渲染一个包含错误信息、原因、路由和请求详情的页面，任何人都能够看到。

<a id="health-checks" name="health-checks"></a>
### 健康检查

负载均衡器和在线状态监控工具通常需要一种方式来判断你的应用是否正在运行。你的应用会在 `/up` 路径响应这些健康检查，一旦应用启动完成，该路径就会返回 `200` 状态码。该路由注册在 `src/app.rs` 中，你可以在那里修改其路径：

```rust
.with_routing(|routing, _| {
    routing
        .web(routes::web::routes)
        .api(routes::api::routes)
        .health("/up");
})
```

将你的负载均衡器或监控服务指向此 URL。[路由指南](/rust/docs/0.x/routing#the-health-route)介绍了健康检查路由会检查哪些内容。

<a id="deploying-to-laravel-cloud" name="deploying-to-laravel-cloud"></a>
## 部署到 Laravel Cloud

当你准备好让真实用户访问你的 Laravel Rust 应用时，[Laravel Cloud](https://laravel.com/cloud) 是最佳的运行平台。Laravel Cloud 是由 Laravel 背后团队打造的完全托管式部署平台。它会在你每次推送到 Git 时自动部署你的应用，并包含以下特性：

- 随流量变化而调整的[自动扩缩容](https://laravel.com/cloud/docs/compute#autoscaling)，以及在应用空闲时[缩容至零](https://laravel.com/cloud/docs/compute#scale-to-zero)，让你只需按实际使用量付费
- 为每个 Pull Request 提供[预览环境](https://laravel.com/cloud/docs/preview-environments)
- 托管的 [MySQL](https://laravel.com/cloud/docs/resources/databases/laravel-mysql) 和 [Postgres](https://laravel.com/cloud/docs/resources/databases/postgres) 数据库，以及 [Valkey](https://laravel.com/cloud/docs/resources/caches/valkey) 缓存
- [托管队列](https://laravel.com/cloud/docs/queues)，其工作进程会根据待处理任务数量自动扩缩
- 用于存储应用文件的[对象存储](https://laravel.com/cloud/docs/resources/object-storage)
- 托管的 [WebSocket 服务器](https://laravel.com/cloud/docs/resources/websockets)

要部署你的应用，请[开始使用 Laravel Cloud](https://laravel.com/cloud)。
<a id="next-steps" name="next-steps"></a>
## 后续步骤

现在你的应用已经运行起来了，你可能想知道接下来该学习什么。可以从以下指南开始，了解 Laravel 应用各部分是如何协同工作的：

- [开发](/rust/docs/0.x/development)
- [配置](/rust/docs/0.x/configuration)
- [目录结构](/rust/docs/0.x/structure)
- [请求生命周期](/rust/docs/0.x/lifecycle)

一旦你熟悉了基础知识，就可以开始动手构建了。以下指南将带你了解大多数应用最先用到的核心部分，涵盖从定义路由、验证输入到存储数据以及测试工作的全过程：

- [路由](/rust/docs/0.x/routing)
- [验证](/rust/docs/0.x/validation)
- [数据库](/rust/docs/0.x/database)
- [模型](/rust/docs/0.x/models)
- [Inertia](/rust/docs/0.x/inertia)
- [测试](/rust/docs/0.x/testing)
