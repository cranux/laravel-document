# 扩展包开发

- [简介](#introduction)
- [创建扩展包](#creating-a-package)
- [服务提供者](#service-providers)
    - [提供者可以添加的内容](#what-a-provider-can-add)
- [安装扩展包](#installing-a-package)
    - [添加 crate](#adding-the-crate)
    - [启用扩展包特性](#enabling-package-features)
    - [注册服务提供者](#registering-the-provider)
- [配置](#configuration)
- [服务](#services)
- [路由](#routes)
- [中间件](#middleware)
- [视图](#views)
- [静态资源](#assets)
    - [使用 Vite 构建静态资源](#building-assets-with-vite)
- [数据库迁移](#migrations)
- [命令与定时任务](#commands)
- [错误处理](#errors)
- [日志](#logging)
- [启动检查](#checks-at-boot)
- [测试扩展包](#testing-packages)

<a id="introduction" name="introduction"></a>
## 简介

扩展包是为 Laravel 扩展可复用功能的主要方式，小到支付服务商客户端，大到拥有独立路由、视图和数据库表的完整管理后台。

像 `reqwest` 和 `chrono` 这样的通用 Rust crate，只需将它们添加到 `Cargo.toml` 中即可在任何应用中使用。Laravel 扩展包则更进一步：它们是依赖于 `laravel-rust` 的标准 Rust 库 crate，通过[服务提供者](#service-providers)与应用程序集成，从而添加配置、服务、路由、视图、静态资源和数据库迁移。

为了演示各个部分，我们将构建 `example-package`，这是一个用于提供励志名言的扩展包，包含其自身的配置、服务、路由、中间件、视图和样式表。

<a id="creating-a-package" name="creating-a-package"></a>
## 创建扩展包

使用 `cargo new --lib` 创建一个库 crate，然后添加禁用默认特性的 `laravel-rust`：

```shell
cargo add laravel-rust --no-default-features
```

由于 Cargo 会在整个依赖图中统一合并已启用的特性，如果在扩展包中保留默认特性，就会强迫每个安装它的应用都引入 Inertia 和 MiniJinja。因此，仅在扩展包使用了 `laravel::inertia` 时才启用 `inertia`，仅在直接调用 MiniJinja 引擎时才启用 `minijinja`，而当扩展包附带[数据库迁移](#migrations)时再启用 `database`：

```toml
# Cargo.toml
[dependencies]
laravel-rust = { version = "0.1", default-features = false, features = ["database"] }
```

<a id="service-providers" name="service-providers"></a>
## 服务提供者

服务提供者是一个实现了 `ServiceProvider` 的结构体，作为你扩展包所注册一切内容的入口点：

```rust
use laravel::config::{Config, Env};
use laravel::container::{Container, Registrar};
use laravel::foundation::ServiceProvider;

pub struct InspireServiceProvider;

impl ServiceProvider for InspireServiceProvider {
    fn config(&self, config: &mut Config, env: &Env) {
        // Register your package's default configuration...
    }

    fn register(&self, app: &mut Registrar) {
        // Register services, routes, views, commands, and more...
    }

    async fn boot(&self, app: &Container) -> laravel::Result<()> {
        // Validate configuration or run startup checks...

        Ok(())
    }
}
```

这三个方法都是可选的。Laravel 会按顺序调用它们：

1. **`config`** 会在每个提供者上运行，以注册默认[配置](#configuration)。应用程序配置随后运行，因此应用设置会覆盖扩展包默认值。
2. **`register`** 会在每个提供者上运行，用于绑定服务、路由、视图、命令和其他钩子。在此阶段配置已最终确定，因此你可以检查 `app.config()` 来决定要注册的内容。
3. **`boot`** 在应用程序启动期间、开始处理请求或运行命令之前运行一次。可使用它来解析服务并执行[启动检查](#checks-at-boot)。

`register` 无法直接解析服务，因为服务是在首次使用时延迟构造的。当一个服务依赖于另一个服务时，请在该服务的工厂函数中解析该依赖。

<a id="what-a-provider-can-add" name="what-a-provider-can-add"></a>
### 提供者可以添加的内容

在 `register` 内部，`Registrar` 暴露了与应用程序 `src/app.rs` 中各回调相对应的构建器：

| 构建器 | 注册内容 | `src/app.rs` 中的对应方法 |
| --- | --- | --- |
| `routing()` | [路由](#routes)与内嵌[静态资源](#assets) | `with_routing` |
| `middleware()` | 全局、`web` 与 `api` [中间件](#middleware) | `with_middleware` |
| `views()` | [视图](#views)命名空间、引擎与共享数据 | `with_views` |
| `events()` | [事件监听器](/rust/docs/0.x/events) | `with_events` |
| `commands()` | [控制台命令](#commands) | `with_commands` |
| `schedule()` | [定时任务](#commands) | `with_schedule` |
| `ticks()` | 在服务器与队列工作进程中重复执行的 [Tick](/rust/docs/0.x/tasks#ticks) | `with_ticks` |
| `errors()` | 自定义[错误](#errors)状态码与渲染器 | `with_errors` |
| `logging()` | 自定义 [`tracing` 层](#logging) | `with_logging` |
| `head()` | 默认 [`<head>` 标签](/rust/docs/0.x/head) | `with_head` |
| `migrations()` | 扩展包[数据库迁移](#migrations) | `with_migrations` |
| `sessions()`、`cache()`、`mail()`、`queue()`、`features()` | 自定义驱动，例如[会话存储](/rust/docs/0.x/session#session-stores-of-your-own)或[缓存存储](/rust/docs/0.x/cache#custom-drivers) | `with_services` |

扩展包不能注册[认证守卫](/rust/docs/0.x/authentication#registering-a-guard)；只有应用程序才能通过 `with_auth` 注册守卫。

<a id="installing-a-package" name="installing-a-package"></a>
## 安装扩展包

将 Laravel 扩展包安装到应用程序中需要两个显式步骤：将该 crate 添加到 `Cargo.toml`，以及在 `src/app.rs` 中注册其服务提供者。显式注册提供者能够让应用程序的启动流程保持透明，并使你可以集中一处查看应用程序加载的每一个扩展包。

<a id="adding-the-crate" name="adding-the-crate"></a>
### 添加 crate

在应用程序的根目录中，使用 `cargo add` 添加扩展包：

```shell
cargo add example-package
```

Cargo 会解析最新的兼容版本，并将该 crate 添加到 `Cargo.toml` 的 `[dependencies]` 下：

```toml
[dependencies]
example-package = "0.1.0"
```

在本地与应用程序一起开发扩展包时，你可以改用 `cargo add --path ../example-package` 让 Cargo 直接指向本地检出目录。

<a id="enabling-package-features" name="enabling-package-features"></a>
### 启用扩展包特性

为了保持较快的编译速度与较小的二进制文件体积，扩展包通常会将可选能力（例如用于将名言导出为 PDF 的 `pdf` 特性）放在 Cargo features 后面，这样应用程序就只编译它们实际使用的部分。你可以在添加扩展包时启用可选特性：

```shell
cargo add example-package --features pdf
```

或者直接在 `Cargo.toml` 中启用它们：

```toml
[dependencies]
example-package = { version = "0.1.0", features = ["pdf"] }
```

你无需手动启用扩展包所依赖的任何 `laravel-rust` 特性；Cargo 会在编译期间自动将扩展包所需的特性与你的应用程序特性合并。

<a id="registering-the-provider" name="registering-the-provider"></a>
### 注册服务提供者

将 crate 添加到 `Cargo.toml` 会使其类型可供导入，但尚未将任何内容接入到你的应用程序中。要激活扩展包的默认配置、服务、路由、视图、中间件和数据库迁移，请在 `src/app.rs` 中使用 `with_providers` 注册其服务提供者：

```rust
use laravel::Application;

Application::configure()
    .with_providers(|providers| {
        providers.add(example_package::InspireServiceProvider);
    })
```

提供者会按添加顺序依次执行，因此如果两个提供者绑定了相同的服务或设置，后添加的提供者会覆盖先添加的提供者。无论 `with_providers` 出现在 `Application::configure()` 链式调用的哪个位置，应用程序自身的回调（`with_config`、`with_services`、`with_routing`、`with_middleware` 等）始终会在所有提供者之后运行，从而确保你的应用程序始终可以自定义或替换任何扩展包的默认行为。

<a id="configuration" name="configuration"></a>
## 配置

大多数扩展包都需要暴露可配置的设置，例如 API 密钥、功能开关或默认行为。在扩展包内部，通过派生 `Section` 来定义一个公共的[配置节](/rust/docs/0.x/configuration#your-own-config-sections)结构体，并使用 `#[env(..)]` 属性标注其字段，以便应用程序可以通过环境变量配置它们：

```rust
use laravel::config::Section;

#[derive(Debug, Clone, Section)]
pub struct InspireConfig {
    #[env("INSPIRE_HEADER", default = true)]
    pub header: bool,
    #[env("INSPIRE_QUOTES", separator = "|")]
    pub quotes: Vec<String>,
}
```

虽然 Laravel 会自动发现应用程序自身 `app` crate 中带有 `#[derive(Section)]` 的结构体，但扩展包需要在其服务提供者的 `config` 方法中显式启用发现。在扩展包的 `ServiceProvider::config` 方法中调用 `config.discover(env!("CARGO_CRATE_NAME"), env)`，即可从环境变量加载扩展包 crate 中所有派生了 `Section` 的配置节：

```rust
use laravel::config::{Config, Env};
use laravel::foundation::ServiceProvider;

impl ServiceProvider for InspireServiceProvider {
    fn config(&self, config: &mut Config, env: &Env) {
        config.discover(env!("CARGO_CRATE_NAME"), env);
    }
}
```

如果你需要在 Rust 中构造配置节而不是派生 `Section`，也可以改为在扩展包提供者的 `config` 方法内直接使用 `config.set(..)` 注册它。

由于每个扩展包提供者的 `config` 方法都会在应用程序自身的 `with_config` 回调之前运行，安装你扩展包的应用程序可以在 `src/app.rs` 中覆盖单个字段，同时保留扩展包的其余默认配置。请在你的配置节结构体上派生 `Clone`，以便使用该扩展包的应用程序可以通过 `section_mut` 对其进行修改：

```rust
// src/app.rs (in the consuming application)
use example_package::InspireConfig;
use laravel::Application;

Application::configure()
    .with_config(|config, _| {
        config.section_mut::<InspireConfig>().header = false;
    })
```

<a id="services" name="services"></a>
## 服务

在 `register` 中注册扩展包的[服务](/rust/docs/0.x/container)。例如，下面的代码注册了一个根据 `InspireConfig` 初始化的 `Quotes` 单例：

```rust
use laravel::container::Registrar;

#[derive(Clone)]
pub struct Quotes {
    quotes: Vec<String>,
}

impl Quotes {
    pub fn new(quotes: Vec<String>) -> Self {
        Self { quotes }
    }

    pub fn all(&self) -> &[String] {
        &self.quotes
    }
}

fn register(&self, app: &mut Registrar) {
    app.singleton(async |app| {
        let config = app.config().section::<InspireConfig>();

        Ok(Quotes::new(config.quotes.clone()))
    });
}
```

由于单例工厂在首次解析时才会延迟运行，因此它们始终能够读取到应用程序的最终配置。

你也可以使用 [`#[singleton]` 或 `#[bind]`](/rust/docs/0.x/container#service-functions) 来定义服务，并调用 `app.discover` 一次性注册 crate 中所有基于属性的服务、命令函数、监听器和定时任务：

```rust
use laravel::config::Section;
use laravel::container::singleton;

#[singleton]
async fn quotes(config: Section<InspireConfig>) -> laravel::Result<Quotes> {
    Ok(Quotes::new(config.quotes.clone()))
}

fn register(&self, app: &mut Registrar) {
    app.discover(env!("CARGO_CRATE_NAME"));
}
```

应用程序可以通过 `Inject<Quotes>` 注入你的服务，或在 `with_services` 中替换它。

<a id="routes" name="routes"></a>
## 路由

通过 `app.routing()` 在 `web` 或 `api` 路由组中注册路由：

```rust
use laravel::container::{Inject, Registrar};

fn register(&self, app: &mut Registrar) {
    app.routing().web(|route| {
        route.get("/inspire", inspire);
    });
}

/// `GET /inspire`: every quote, one per line.
pub async fn inspire(quotes: Inject<Quotes>) -> String {
    quotes.all().join("\n")
}
```

请将你的路由处理器设为 `pub`。由于[路由通过其处理器来标识](/rust/docs/0.x/routing#routes-are-identified-by-their-handlers)，应用程序可以通过处理器路径来链接到扩展包路由，例如 `route!(example_package::inspire)?`。

<a id="middleware" name="middleware"></a>
## 中间件

你的扩展包可以在其服务提供者的 `register` 方法中，通过 `app.middleware()` 添加全局、`web` 或 `api` [中间件](/rust/docs/0.x/middleware)。由于在 `register` 执行时，每个提供者的 `config` 方法以及应用程序的 `with_config` 回调都已经运行完毕，你可以检查最终的 `InspireConfig`，并仅在启用 `header` 时挂载 `AddInspiration`：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;

impl ServiceProvider for InspireServiceProvider {
    fn register(&self, app: &mut Registrar) {
        if app.config().section::<InspireConfig>().header {
            app.middleware().web(|web| {
                web.append(AddInspiration);
            });
        }
    }
}
```

使用该扩展包的应用程序会在所有提供者之后运行其自身的 `with_middleware` 回调，因此应用程序也可以在 `src/app.rs` 中使用 `web.remove::<AddInspiration>()` 移除扩展包的中间件。

<a id="views" name="views"></a>
## 视图

由于部署后的 Laravel 应用程序是一个不包含扩展包源码目录树的单一二进制文件，请使用 `laravel::embed!` 嵌入扩展包模板（相对于扩展包的 `Cargo.toml` 解析路径），并将其注册到某个命名空间下：

```rust
use laravel::container::Registrar;

fn register(&self, app: &mut Registrar) {
    app.views().namespace("inspire", laravel::embed!("resources/views"));
}
```

使用 `view("inspire::quote", data! { quote })` 渲染带命名空间的视图。应用程序可以通过在 `resources/views/vendor/inspire/quote.html` 放置文件来覆盖任何扩展包视图。

你的扩展包在生产环境中无需为 `.html` 视图启用 `minijinja` 特性，因为引擎由应用程序提供。请在 `dev-dependencies` 中启用它，以用于扩展包自身的测试：

```shell
cargo add --dev laravel-rust --no-default-features --features minijinja
```

在调试构建（debug build）中，Laravel 会直接从你的扩展包目录读取嵌入的文件，因此修改模板后无需重新编译即可生效（但添加新文件仍需要重新构建）。
<a id="assets" name="assets"></a>
## 静态资源

使用 `laravel::embed!` 嵌入样式表、脚本和图片，并通过 `app.routing().assets(..)` 注册它们。Laravel 会在 `/vendor/<namespace>/<path>` 路径下提供这些资源：

```rust
use laravel::container::Registrar;

fn register(&self, app: &mut Registrar) {
    app.routing().assets("inspire", laravel::embed!("public"));
}
```

在 Rust 代码或模板中使用 [`vendor_asset`](/rust/docs/0.x/urls#package-assets) 引用扩展包资源：

```html
<link rel="stylesheet" href="{{ vendor_asset("inspire", "inspire.css") }}">
```

Laravel 会附加一个内容哈希查询字符串（`/vendor/inspire/inspire.css?id=34b6aba9…`）用于清除缓存。应用程序可以通过将替换文件放置在 `public/vendor/inspire/` 目录中来覆盖任何资源。

<a id="building-assets-with-vite" name="building-assets-with-vite"></a>
### 使用 Vite 构建资源

如果你的扩展包使用 Vite 编译 JavaScript 或 CSS，请在发布前构建资源，将构建输出目录包含在发布的 crate 中，并使用 `laravel::embed!` 将其嵌入，这样使用该扩展包的应用程序就无需安装 Node 或 Vite。

对于单个入口文件，下面这个 Vite 8 配置会输出确定性的文件名（`dist/app.js` 和 `dist/style.css`）：

```js
import { defineConfig } from 'vite';

export default defineConfig({
    base: '/vendor/dashboard/',
    publicDir: false,
    build: {
        outDir: 'dist',
        cssCodeSplit: false,
        rolldownOptions: {
            input: 'resources/js/app.js',
            output: {
                entryFileNames: 'app.js',
                assetFileNames: '[name][extname]',
                codeSplitting: false,
            },
        },
    },
});
```

在 JavaScript 入口文件中导入你的 CSS（`import '../css/app.css'`），并将 `base` 设置为 `/vendor/<namespace>/`，以便字体和图片的相对 URL 能够正确解析。注册构建目录并在视图中引入这些资源：

```rust
fn register(&self, app: &mut Registrar) {
    app.routing().assets("dashboard", laravel::embed!("dist"));
}
```

```html
<link rel="stylesheet" href="{{ vendor_asset("dashboard", "style.css") }}">
<script type="module" src="{{ vendor_asset("dashboard", "app.js") }}"></script>
```

<a id="including-the-build-in-the-published-crate" name="including-the-build-in-the-published-crate"></a>
#### 将构建产物包含在发布的 crate 中

由于应用程序在编译你的扩展包时，`embed!` 会读取已构建的文件，因此即使 `.gitignore` 忽略了该目录，也必须在 `Cargo.toml` 中显式包含 `dist/**`：

```toml
[package]
include = ["src/**", "resources/views/**", "dist/**", "Cargo.toml", "README.md", "LICENSE"]
```

在运行 `cargo publish` 之前，请先使用 `npx vite build` 构建前端资源包，并运行 `cargo package --list` 打印 Cargo 将包含在已发布 `.crate` 归档中的所有文件。确认输出中包含 `dist/app.js`、`dist/style.css` 和你的视图文件（且不包含 `node_modules/`）：

```shell
npx vite build
cargo package --list
```

<a id="migrations" name="migrations"></a>
## 数据库迁移

需要创建数据表的扩展包可以附带[数据库迁移](/rust/docs/0.x/migrations)，并通过 `app.migrations()` 进行注册。在应用程序中运行 `migrate` 时，扩展包与应用程序的数据库迁移会按文件名顺序一并执行：

```rust
use laravel::container::Registrar;

fn register(&self, app: &mut Registrar) {
    app.migrations().add(laravel::db::migrations!("database/migrations"));
}
```

由于 `laravel::db::migrations!` 会在编译期扫描你的 `database/migrations` 目录，除非你指示 Cargo 监听该目录，否则 Cargo 不会自动检测到新添加的迁移文件。请在扩展包 crate 的根目录下添加一个 `build.rs` 文件，使 Cargo 在新增、编辑或重命名迁移文件时重新编译：

```rust
// build.rs
fn main() {
    println!("cargo::rerun-if-changed=database/migrations");
}
```

<a id="commands" name="commands"></a>
## 命令与调度任务

扩展包可以注册自己的[控制台命令](/rust/docs/0.x/console#writing-commands)，使应用程序在安装该扩展包的服务提供者后即可获得新的 CLI 命令。在扩展包中使用 `#[command]` 定义命令函数，并通过 `Inject<T>` 注入其所需的任何服务：

```rust
use laravel::console::{Console, command};
use laravel::container::Inject;

/// List every inspiring quote.
#[command("inspire:list")]
pub async fn list_quotes(console: &mut Console, quotes: Inject<Quotes>) {
    for quote in quotes.all() {
        console.line(quote);
    }
}
```

要注册扩展包的 `#[command]` 函数，请在服务提供者的 `register` 方法中调用 `app.discover(env!("CARGO_CRATE_NAME"))`（或者使用 `app.commands().add::<ListQuotes>()` 显式注册[命令结构体](/rust/docs/0.x/console#command-structs)）。如果使用该扩展包的应用程序定义了同名命令，则应用程序的命令会覆盖扩展包的命令。

如果你的扩展包需要运行定期的后台工作，还可以通过 `app.schedule()` 在服务提供者的 `register` 方法中注册[调度任务](/rust/docs/0.x/scheduling)：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;

impl ServiceProvider for BillingServiceProvider {
    fn register(&self, app: &mut Registrar) {
        app.schedule()
            .command("billing:sync-invoices")
            .daily_at("08:00");
    }
}
```

只要使用该扩展包的应用程序运行其调度器，扩展包的调度任务就会自动执行。

<a id="errors" name="errors"></a>
## 错误处理

使用 [`#[derive(Status)]`](/rust/docs/0.x/errors#errors-with-their-own-status) 为扩展包的领域错误附加 HTTP 状态码，这样使用该扩展包的应用程序就无需手动映射每个错误：

```rust
use laravel::errors::Status;

#[derive(Debug, thiserror::Error, Status)]
#[error("The card was declined.")]
#[status(402)]
pub struct CardDeclined;
```

如需进行额外的错误处理，请在服务提供者的 `register` 方法中使用 `app.errors()`（它公开了与应用程序 `with_errors` 相同的 `Errors` 构建器）。例如，一个计费扩展包可能会抑制预期拒付的日志记录，将敏感的支付字段排除在闪存的旧输入之外，并为 API 请求渲染结构化的 JSON 响应：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;
use laravel::prelude::*;
use serde_json::json;

impl ServiceProvider for BillingServiceProvider {
    fn register(&self, app: &mut Registrar) {
        let errors = app.errors();

        errors.dont_report::<CardDeclined>();
        errors.dont_flash(["card.number", "card.cvc"]);

        errors.render(|error: &CardDeclined, request, status| {
            if !request.wants_json() {
                return None;
            }

            let body = json!({
                "error": "card_declined",
                "message": error.to_string(),
            });

            Some((status, Json(body)).into_response())
        });
    }
}
```

使用该扩展包的应用程序会在所有服务提供者之后运行其自身的 `with_errors` 回调，因此对于同一错误类型，应用程序的状态映射和渲染器始终优先于扩展包的默认设置。

<a id="logging" name="logging"></a>
## 日志

扩展包可以通过 `app.logging()` 附加自定义的 `tracing` 层（例如错误追踪器或遥测导出器）：

```rust
use laravel::container::Registrar;

fn register(&self, app: &mut Registrar) {
    if app.config().section::<TelemetryConfig>().enabled {
        app.logging().layer(telemetry_layer());
    }
}
```

要了解如何构建和过滤自定义的 `tracing` 层，请参阅日志指南中的[将日志发送到其他位置](/rust/docs/0.x/logging#sending-logs-elsewhere)。

<a id="checks-at-boot" name="checks-at-boot"></a>
## 启动时检查

从 `boot` 返回错误会阻止应用程序启动，从而在部署时而不是在首个请求到达时捕获错误配置：

```rust
use laravel::container::Container;
use laravel::http::HeaderValue;

async fn boot(&self, app: &Container) -> laravel::Result<()> {
    if !app.config().section::<InspireConfig>().header {
        return Ok(());
    }

    let quotes = app.resolve::<Quotes>().await?;

    if let Some(quote) = quotes
        .all()
        .iter()
        .find(|quote| HeaderValue::from_str(quote).is_err())
    {
        return Err(laravel::abort_with(
            500,
            format!("The quote `{quote}` can't be sent in a header."),
        ));
    }

    Ok(())
}
```

启动错误会标明你的服务提供者名称，使开发者能够立即识别出出错的扩展包。请将 `boot` 保留用于此类启动检查；将注册逻辑放在 `register` 中，并将服务初始化放在服务工厂中。

<a id="testing-packages" name="testing-packages"></a>
## 测试扩展包

请将扩展包的集成测试放在扩展包 crate 根目录下的 `tests/` 目录中（例如 `tests/package.rs`）。由于 Cargo 会将 `tests/` 中的文件编译为独立的 crate，你的测试将像使用该扩展包的应用程序一样，通过公共 API 来验证扩展包的功能。

如果你的测试需要某个扩展包未在 `[dependencies]` 中启用的 Laravel 特性（例如用于渲染 `.html` 视图的 `minijinja`），请将其添加到 `Cargo.toml` 的 `[dev-dependencies]` 下，这样安装你扩展包的应用程序就不会引入该依赖：

```toml
# Cargo.toml
[dev-dependencies]
laravel-rust = { version = "0.1", default-features = false, features = ["minijinja"] }
```

与应用程序不同，扩展包没有 `src/app.rs` 或 `src/testing.rs`。相反，请在 `tests/package.rs` 中定义 `configure` 和 `create` 辅助函数，使用 `for_testing(env!("CARGO_MANIFEST_DIR"))` 构建一个最小化的测试应用程序并注册你的服务提供者，然后将 `create` 传递给 `#[laravel::test(app = create)]`：

```rust
// tests/package.rs
use example_package::{InspireConfig, InspireServiceProvider};
use laravel::foundation::ApplicationBuilder;
use laravel::testing::prelude::*;

fn configure() -> ApplicationBuilder {
    Application::configure()
        .for_testing(env!("CARGO_MANIFEST_DIR"))
        .with_providers(|providers| {
            providers.add(InspireServiceProvider);
        })
}

fn create() -> Application {
    configure().create()
}

#[laravel::test(app = create)]
async fn the_package_route_and_assets_work(app: Application) {
    let response = app.get("/inspire").await;

    response.assert_ok();
    assert!(response.header("x-inspiration").is_some());

    app.get("/vendor/inspire/inspire.css")
        .await
        .assert_ok()
        .assert_header("content-type", "text/css");
}
```

`#[laravel::test(app = create)]` 会为每个测试调用 `create()`，因此每个测试都会在 `testing` 环境中启动一个隔离的应用程序，该应用程序拥有全新的加密密钥以及针对未配置项的内存回退方案。请提取该辅助函数，而不是在测试之间共享单个已启动的 `Application`：为每个测试提供独立的应用程序可以隔离会话、缓存、时钟、模拟对象（fake）和配置覆盖，从而确保测试能够安全地并行运行。

从 `configure()` 返回 `ApplicationBuilder` 可以为你提供一个集中设置共享测试默认值的地方，例如使用 `.with_envs(..)` 设置测试环境变量、为附带[数据库迁移](#migrations)的扩展包调用 `.refresh_database()`，或通过 `.with_routing(..)` 定义宿主应用程序路由以验证扩展包中间件和注入的服务：

```rust
use example_package::{InspireServiceProvider, Quotes};
use laravel::container::Inject;
use laravel::foundation::ApplicationBuilder;
use laravel::testing::prelude::*;

fn configure() -> ApplicationBuilder {
    Application::configure()
        .for_testing(env!("CARGO_MANIFEST_DIR"))
        .with_providers(|providers| {
            providers.add(InspireServiceProvider);
        })
        .with_routing(|routing, _| {
            routing.web(|route| {
                route.get("/host", async |quotes: Inject<Quotes>| {
                    quotes.all().join("\n")
                });
            });
        })
}
```

当你的测试套件扩展到 `tests/` 下的多个文件时，Cargo 会将每个文件编译为独立的 crate。请将 `configure()` 和 `create()` 作为 `pub` 函数移动到 `tests/common/mod.rs` 中，在每个测试文件中声明 `mod common;`，并将 `common::create` 传递给 `#[laravel::test]`：

```rust
// tests/middleware.rs
mod common;

use laravel::testing::prelude::*;

#[laravel::test(app = common::create)]
async fn web_responses_include_the_inspiration_header(app: Application) {
    let response = app.get("/host").await;

    response.assert_ok();
    assert!(response.header("x-inspiration").is_some());
}
```

当单个测试需要自定义环境变量或配置覆盖时，可以省略 `#[laravel::test]` 上的 `Application` 参数，并在测试内部通过 `configure()` 构建自定义应用程序：

```rust
#[laravel::test]
async fn disabling_the_header_skips_the_middleware() {
    let response = configure()
        .with_envs([("INSPIRE_HEADER", "false")])
        .create()
        .get("/inspire")
        .await;

    response.assert_ok();
    assert_eq!(response.header("x-inspiration"), None);
}
```

同样，要测试应当拒绝无效配置的[启动时检查](#checks-at-boot)，可以直接调用 `.create().boot().await` 并断言启动失败：

```rust
#[laravel::test]
async fn invalid_quotes_stop_the_application_from_booting() {
    let error = configure()
        .with_config(|config, _| {
            config.set(InspireConfig {
                header: true,
                quotes: vec!["Line one\nLine two".to_owned()],
            });
        })
        .create()
        .boot()
        .await
        .expect_err("booting should fail")
        .to_string();

    assert!(error.contains("can't be sent in a header"));
}
```

使用 `cargo test` 运行扩展包的测试套件。要探索更多 HTTP 断言、身份验证辅助函数和子系统模拟（fake）功能，请参阅[测试指南](/rust/docs/0.x/testing)。
