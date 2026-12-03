# 目录结构

- [简介](#introduction)
- [根目录](#the-root-directory)
    - [`resources` 目录](#the-resources-directory)
    - [`storage` 目录](#the-storage-directory)
    - [`tests` 目录](#the-tests-directory)
- [`src` 目录](#the-src-directory)
    - [配置应用](#configuring-your-application)
    - [路由、处理器与中间件](#routes-handlers-and-middleware)
    - [模型](#models)
    - [配置文件](#config-files)
    - [控制台命令与任务调度](#console-commands-and-the-schedule)
    - [事件与监听器](#events-and-listeners)
    - [添加自定义模块](#adding-your-own-modules)

<a id="introduction" name="introduction"></a>
## 简介

新建的 Laravel 应用已经为你的路由、处理器、模型和页面组件预设了位置，这样你、你的团队成员以及与你协作编写代码的智能体都能清楚地知道去哪里找到各个部分。

在开发过程中，会出现一些被 Git 忽略的路径：位于 `target/` 的 Cargo 构建输出、`node_modules/`、Vite 构建到 `public/build/` 的静态资源、位于 `bootstrap/ssr/` 的 SSR 构建产物，以及你的 `.env` 文件。

<a id="the-root-directory" name="the-root-directory"></a>
## 根目录

| 路径 | 存放内容 |
| --- | --- |
| `Cargo.toml` | 项目的名称、依赖项以及框架的 [Cargo 特性](/rust/docs/0.x/database#drivers)（例如数据库驱动）。 |
| `build.rs` | 当你添加数据库迁移时重新构建应用，因为你的数据库迁移会被编译进二进制文件中。 |
| `.env` | 你的[环境配置](/rust/docs/0.x/configuration#environment-configuration)，例如数据库 URL 和加密密钥。 |
| `package.json` | 你的前端依赖项和 npm 脚本，例如 `npm run dev`。 |
| `vite.config.ts` | Vite 的配置：包括其插件、前端入口文件，以及 `npm run check` 所应用的格式化和代码检查（lint）规则。 |
| `database/migrations/` | 你的[数据库迁移](/rust/docs/0.x/migrations)，每次变更对应一个 Rust 文件。 |
| `database/seeders/` | 你的[数据填充器](/rust/docs/0.x/seeding)，用于向数据库中填充数据行。 |
| `src/` | 应用的 [Rust 代码](#the-src-directory)。 |
| `resources/` | 你的[前端源码](#the-resources-directory)，例如页面组件和样式文件。 |
| `public/` | 应用按原样提供访问的文件，例如 `favicon.ico` 和 `public/build/` 中的静态资源。 |
| `storage/` | 应用在运行时[写入的文件](#the-storage-directory)，例如上传文件和日志。 |
| `bootstrap/ssr/` | 由 `npm run build:ssr` 构建的[服务端渲染](/rust/docs/0.x/inertia#server-side-rendering)产物包。 |
| `tests/` | 你的[测试](#the-tests-directory)。 |

你可以在 `Cargo.toml` 的 `[package]` 部分重命名你的项目。不过请保持 `[lib]` 的名称为 `app`，因为 Laravel 和你的测试会通过这个名称来查找你的代码，例如 `use app::models::User`。

<a id="the-resources-directory" name="the-resources-directory"></a>
### `resources` 目录

`resources` 目录存放前端源码，Vite 会将其构建到 `public/build/` 中：

| 路径 | 存放内容 |
| --- | --- |
| `resources/js/app.tsx` | 你的前端入口文件，用于启动 Inertia。 |
| `resources/js/pages/` | 你的 [Inertia](/rust/docs/0.x/inertia) 页面组件。处理器会按名称渲染它们，因此 `inertia::render("Welcome", ...)` 会渲染 `Welcome.tsx`。`Error.tsx` 用于渲染应用的[错误页面](/rust/docs/0.x/inertia#error-pages)。 |
| `resources/views/app.html` | [根视图](/rust/docs/0.x/inertia#the-root-view)，即所有页面在其中渲染的 HTML 文档。你的其他[视图](/rust/docs/0.x/views)也存放在 `resources/views` 中。 |
| `resources/css/app.css` | 你的样式文件，其中导入了 Tailwind。 |
| `resources/images/` | 你的页面导入的图片资源。Vite 会将它们与其他静态资源一起打包。 |

<a id="the-storage-directory" name="the-storage-directory"></a>
### `storage` 目录

`storage` 目录存放应用写入的文件，Git 会忽略其中的内容。`storage/app/` 用于存放应用需要保留的文件，例如上传文件或 SQLite 数据库。`public` [磁盘](/rust/docs/0.x/filesystem)将其文件存储在 `storage/app/public` 中，Laravel 会在 `/storage` 路径下[提供这些文件的访问](/rust/docs/0.x/filesystem#the-public-disk)，因此用户可以从 `/storage/avatars/1.png` 下载存储在 `avatars/1.png` 的头像。`local` 磁盘则将私有文件保存在 `storage/app/private` 中。

在生产环境中，你通常会将上传文件改存到对象存储中，这样每台服务器都能访问到相同的文件，且文件在重新部署后依然保留。[Laravel Cloud 对象存储](/rust/docs/0.x/filesystem#laravel-cloud-object-storage)无需额外启用 Cargo 特性即可开箱即用；你也可以通过启用 Laravel 的 `s3` 特性来使用任何 [S3 兼容磁盘](/rust/docs/0.x/filesystem#s3-compatible-disks)。

当你使用 `daily` [日志通道](/rust/docs/0.x/logging#channels)时，`storage/logs/` 用于存放日志文件。默认情况下，日志会输出到标准错误（stderr），因此除非你更改该设置，否则该目录将保持为空。

<a id="the-tests-directory" name="the-tests-directory"></a>
### `tests` 目录

`tests` 目录存放你的[测试](/rust/docs/0.x/testing)。Cargo 会将其中的每个文件编译为一个依赖你应用的独立 crate，因此测试只能看到 `src/lib.rs` 中声明为 `pub` 的模块。新建的应用初始包含两个测试文件：`welcome.rs` 用于测试欢迎页面，`api.rs` 用于测试 `/api/version` 路由。你可以使用 `cargo test` 运行它们。这些测试需要 PostgreSQL 数据库支持，正如[刷新数据库](/rust/docs/0.x/testing#refreshing-the-database)中所说明的那样。

<a id="the-src-directory" name="the-src-directory"></a>
## `src` 目录

你的大部分代码都位于 `src` 中，每种类型的代码都有对应的模块，例如 `routes` 存放路由文件，`models` 存放模型。

<a id="configuring-your-application" name="configuring-your-application"></a>
### 配置应用

`src/app.rs` 用于配置你的应用。其中的 `configure` 函数会注册你的数据库迁移、扩展包的[服务提供者](/rust/docs/0.x/packages#service-providers)、[身份认证](/rust/docs/0.x/authentication)看守器（guard）、路由文件以及[中间件](/rust/docs/0.x/middleware)。每当你需要注册新内容时，都会回到这里进行配置。

`src/main.rs` 会运行该配置。不带参数时，它会启动你的应用服务；当传入命令名称（例如 `laravel migrate`）时，它会运行对应的[控制台命令](/rust/docs/0.x/console)。

`src/testing.rs` 同样从这个 `configure` 函数启动，从而确保你的测试运行的是你实际发布的应用。它会调用 `for_testing` 来读取 `.env.testing` 或 `.env`，应用你的测试环境覆盖配置，并启用 `refresh_database` 为每个测试提供独立的数据库。`#[laravel::test]` 会调用其中的 `create` 函数，因此你可以按照[配置测试](/rust/docs/0.x/testing#configuring-your-tests)中的说明在那里添加仅用于测试的覆盖配置。

`src/lib.rs` 用于声明应用的模块，具体说明参见[添加自定义模块](#adding-your-own-modules)。

<a id="routes-handlers-and-middleware" name="routes-handlers-and-middleware"></a>
### 路由、处理器与中间件

`src/routes` 目录存放你的路由文件。大多数路由都放在 `web.rs` 中，其中的路由会启用会话（session）、加密 Cookie、[CSRF 保护](/rust/docs/0.x/csrf)和 Inertia。`api.rs` 中的路由是无状态的，且 Laravel 会自动为其 URI 加上 `/api` 前缀，因此 `api.rs` 中的 `/version` 路由会响应 `/api/version`。`channels.rs` 用于决定谁可以订阅你的私有和存在（presence）[广播频道](/rust/docs/0.x/broadcasting)。有关路由文件的详细说明，请参阅[路由](/rust/docs/0.x/routing#the-default-route-files)。

路由会指向[处理器](/rust/docs/0.x/handlers)，它们是 `src/http/handlers` 中将请求转换为响应的异步函数。你可以为每个资源创建独立的模块，例如用 `handlers::posts` 存放用于列出、展示和存储文章的路由处理器。`src/http/middleware` 目录存放你的[中间件](/rust/docs/0.x/middleware)，其中包括用于向每个页面[共享数据](/rust/docs/0.x/inertia#shared-data)的 `HandleInertiaRequests`，以及一个可供替换的示例 `#[middleware]` 函数。

<a id="models" name="models"></a>
### 模型

`src/models` 目录存放你的[模型](/rust/docs/0.x/models)。模型是一个结构体，用于读写对应的数据库表。新建的应用初始包含一个对应 `users` 表的 `User` 模型，[身份认证](/rust/docs/0.x/authentication)会使用该模型来登录用户。

<a id="config-files" name="config-files"></a>
### 配置文件

`src/config` 目录存放你的[配置文件](/rust/docs/0.x/configuration#config-files)。大多数设置都来自 `.env` 文件，因此新建的应用只有三个配置文件：用于配置数据库连接的 `database.rs`、用于配置[跨域请求](/rust/docs/0.x/routing#cors)的 `cors.rs`，以及用于存放[自定义配置段](/rust/docs/0.x/configuration#your-own-config-sections)（如 Sentry DSN）的 `services.rs`。当你需要修改环境变量无法表达的配置（例如添加缓存存储）时，可以在此目录中添加文件。

<a id="console-commands-and-the-schedule" name="console-commands-and-the-schedule"></a>
### 控制台命令与任务调度

`src/console` 目录存放你的[控制台命令](/rust/docs/0.x/console#writing-commands)。`src/console/mod.rs` 用于声明每个命令的文件并保存你的[任务调度](/rust/docs/0.x/scheduling)配置。

新建的应用在 `inspire.rs` 中自带了一个示例 `inspire` 命令（运行 `laravel inspire` 时会打印一句励志名言），以及一个每小时运行一次该命令的调度任务。它仅用于展示命令的结构，因此在编写自己的命令后你可以将其删除。同时记得一并从 `src/console/mod.rs` 中移除对应的 `mod` 声明行和调度条目。

<a id="events-and-listeners" name="events-and-listeners"></a>
### 事件与监听器

`src/events` 目录存放你的[事件](/rust/docs/0.x/events)，它们是描述应用中已发生操作的结构体，例如 `UserRegistered`。`src/listeners` 目录存放响应这些事件的 `#[listener]` 函数。例如，`send_welcome_email` 监听器可以向每位新用户发送邮件。新建的应用初始各包含一个示例（`ExampleEvent` 和 `handle_example`），用于展示它们的基本结构。
<a id="adding-your-own-modules" name="adding-your-own-modules"></a>
### 添加你自己的模块

随着应用的不断壮大，你会编写应用目前尚未划分模块的各类代码。请为每种类型的代码创建独立的模块。常见的模块如下：

| 模块 | 存放内容 |
| --- | --- |
| `src/jobs/` | 你的[队列任务](/rust/docs/0.x/queues#creating-jobs)。 |
| `src/mail/` | 你的[可邮寄类](/rust/docs/0.x/mail#writing-mailables)。 |
| `src/notifications.rs` | 你的[通知](/rust/docs/0.x/notifications#writing-notifications)。 |
| `src/policies/` | 你的[授权策略](/rust/docs/0.x/authorization#writing-policies)。 |
| `src/services/` | 你的[服务](/rust/docs/0.x/container)，通过 [`#[singleton]` 或 `#[bind]`](/rust/docs/0.x/container#service-functions) 注册。 |
| `src/features.rs` | 你的[功能开关](/rust/docs/0.x/feature-flags#defining-features)。 |

在 `src/lib.rs` 中声明每个新模块，并在该模块的 `mod.rs` 中声明其文件。以下 `jobs` 模块在 `src/jobs/send_welcome_email.rs` 中包含一个 `SendWelcomeEmail` 任务：

```rust
// src/lib.rs
pub mod jobs;
```

```rust
// src/jobs/mod.rs
mod send_welcome_email;

pub use send_welcome_email::SendWelcomeEmail;
```

当测试需要访问模块中的项（例如测试需要检查某个任务是否已分发）时，请将模块声明为 `pub`。你的应用会将 `console` 保持为私有，因为测试是通过名称来运行命令的。

你也可以将较大的功能归入一个独立的模块中，而不是按代码类型拆分到不同目录。例如，`src/services/` 很适合存放独立的 API 客户端，而 `src/billing/` 模块则可以把支付客户端、配置节、中间件和队列任务统一存放在一起。

Laravel 会根据任意已声明模块上的属性自动发现你的命令、任务调度、监听器、任务、服务、功能开关和配置节，因此你无需在 `src/app.rs` 中注册它们。不过，Rust 只会编译你声明的模块。如果你漏写了某行 `mod` 声明，Rust 会直接跳过该文件而不发出任何警告，其中的代码也不会运行。
