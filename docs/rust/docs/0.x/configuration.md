# 配置

- [简介](#introduction)
- [环境配置](#environment-configuration)
    - [确定当前环境](#determining-the-current-environment)
- [配置文件](#config-files)
    - [读取环境变量](#reading-environment-variables)
    - [访问配置值](#accessing-configuration-values)
- [自定义配置节](#your-own-config-sections)
- [调试模式](#debug-mode)
- [基础路径](#the-base-path)
- [测试中的配置](#configuration-in-tests)

<a id="introduction" name="introduction"></a>
## 简介

你的应用程序在本地机器和服务器之间需要不同的设置，例如数据库凭据、邮件服务器以及所调用服务的密钥。Laravel 会从环境变量中读取大部分此类设置，因此你很少需要编写配置代码。

当某项设置无法仅通过一个变量表达时（例如第二个数据库连接），你可以更新 `src/config/` 中的某个配置文件，或自行添加一个配置文件。每项设置都是一个强类型字段，因此拼写错误的设置会在编译时报错，而不会变成静默错误。

<a id="environment-configuration" name="environment-configuration"></a>
## 环境配置

根据应用程序运行的位置使用不同的设置通常很有帮助。例如，你可能会在本地机器上使用内存缓存，而在生产环境中使用 Redis。

Laravel 会从应用程序的 `.env` 文件中读取环境变量。全新创建的应用程序包含一个带有最常用变量的 `.env.example` 文件，安装程序会为你将其复制为 `.env`。如果你在团队中协作，请使用占位符值及时更新 `.env.example`，以便每个人都能清楚应用程序需要哪些变量。

服务器或进程管理器设置的变量优先级高于 `.env`，因此在生产环境中你也可以改为在那里进行设置。

> [!WARNING]
> 你的 `.env` 文件保存着诸如加密密钥和数据库密码之类的敏感信息，因此请勿将其提交到版本控制系统中。

对于包含空格的值，请使用双引号包裹。值可以通过 `${NAME}` 引用另一个变量。如果值中包含 `$`（例如密码），请将其放在单引号中以按原样保留：

```ini
APP_NAME="My Application"
MAIL_FROM_NAME="${APP_NAME} Support"
DATABASE_URL='postgres://app:s3cr$t@127.0.0.1/app'
```

<a id="determining-the-current-environment" name="determining-the-current-environment"></a>
### 确定当前环境

`APP_ENV` 变量用于指定应用程序所运行的环境名称。请在本地机器上将其设为 `local`，在服务器上设为 `production`。当未设置 `APP_ENV` 时，应用程序默认以 `production` 环境运行。

Laravel 在生产环境中会更加谨慎。例如：

- 可能会破坏数据的命令（例如 [`migrate`](/rust/docs/0.x/migrations#running-migrations-in-production)）会在运行前要求你确认。
- Laravel [仅响应](/rust/docs/0.x/middleware#trusting-hosts)来自 `APP_URL` 中配置的主机及其子域名的请求。

你也可以仅在特定环境中[运行定时任务](/rust/docs/0.x/scheduling#additional-constraints)。你的测试始终在 `testing` 环境中运行。

你可以在应用程序的任何位置检查当前环境，例如在处理器中：

```rust
use laravel::config::app::Environment;

let environment = &laravel::config().app.env;

if environment.is_local() {
    // The environment is local...
}

if matches!(environment, Environment::Local | Environment::Staging) {
    // The environment is either local or staging...
}
```

<a id="config-files" name="config-files"></a>
## 配置文件

环境变量涵盖了大多数设置，但有些配置需要通过代码完成，例如额外的缓存存储或第二个数据库连接。对于这些场景，你可以在 `src/config/` 中编写配置文件。你的应用程序已经包含了数据库和 CORS 的配置文件，因此你也可以直接编辑它们。

配置文件是一个带有 `#[config::section]` 标记的函数，它接收环境配置并返回框架的某个配置节。例如，要在 `src/config/database.rs` 中为报表数据库添加第二个数据库连接，可以从 `Database::from_env(env)` 开始并注册额外连接：

```rust
// src/config/database.rs
use laravel::config::database::{ConnectionConfig, Database};
use laravel::config::{self, Env};

#[config::section]
fn database(env: &Env) -> Database {
    let mut database = Database::from_env(env);

    database.add_connection(
        "reporting",
        ConnectionConfig::new(env.get("REPORTING_DATABASE_URL").unwrap_or_default()),
    );

    database
}
```

`Database::from_env` 会从 `DB_CONNECTION`、`DATABASE_URL` 和 `DB_MAX_CONNECTIONS` 中读取你的默认连接。有关连接的详细说明请参阅[数据库指南](/rust/docs/0.x/database#configuration)。

当你创建新的配置文件（例如 `src/config/cache.rs`）时，请在 `src/config/mod.rs` 中为其添加一行 `mod` 声明：

```rust
// src/config/mod.rs
mod cache;
```

<a id="reading-environment-variables" name="reading-environment-variables"></a>
### 读取环境变量

配置文件通过其 `Env` 参数读取变量。`get` 方法会将变量转换为你请求的类型，例如数字、`bool` 或 `Driver`。当变量未设置时它返回 `None`，因此你可以在其后指定默认值：

```rust
let lifetime: u64 = env.get("SESSION_LIFETIME").unwrap_or(120);
let domain: Option<String> = env.get("SESSION_DOMAIN");
```

<a id="required-variables" name="required-variables"></a>
对于应用程序缺少就无法运行的变量（例如 API 密钥），请改用 `require` 读取：

```rust
let stripe_key: String = env.require("STRIPE_KEY");
```

当缺少必填变量，或者变量的值不合理（例如 `APP_DEBUG=maybe`）时，应用程序会拒绝启动并列出所有问题：

```text
the environment is invalid:
  - `APP_DEBUG` is set to `maybe`, which is invalid: provided string was not `true` or `false`
  - `STRIPE_KEY` is required, but isn't set
```

<a id="accessing-configuration-values" name="accessing-configuration-values"></a>
### 访问配置值

你可以在应用程序的任何位置（例如处理器、中间件或控制台命令中）通过调用 `laravel::config()` 来读取配置。框架的每个部分都有自己的配置节，例如 `app`、`session` 或 `mail`，而每项设置都是其上的一个字段：

```rust
use laravel::prelude::*;

pub async fn show() -> String {
    let config = laravel::config();

    format!("Welcome to {}", config.app.name)
}
```

你为自己的应用程序添加的设置（例如你的 Stripe 密钥）存放在[自定义配置节](#your-own-config-sections)中。你可以通过其类型来读取它们：在处理器中使用 `Section<Stripe>`，在其他地方使用 `laravel::config().section::<Stripe>()`。框架自带的配置节也同样适用这种方式，因此 `Section<App>` 会向处理器提供 `app` 配置节。

扩展包用于接入你应用程序的[服务提供者](/rust/docs/0.x/packages#service-providers)是个例外。它们在应用程序启动过程中运行，此时 `laravel::config()` 尚不可用，因此它们改为从接收到的 `app` 参数中读取配置。此时配置已经加载完成，因此服务提供者可以使用它来决定要注册哪些内容，例如仅在本地机器上启用的路由：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;

pub struct MailPreviewServiceProvider;

impl ServiceProvider for MailPreviewServiceProvider {
    fn register(&self, app: &mut Registrar) {
        if app.config().app.env.is_local() {
            app.routing().web(|route| {
                route.get("/mail-preview", mail_preview::show);
            });
        }
    }
}
```

<a id="your-own-config-sections" name="your-own-config-sections"></a>
## 自定义配置节

当你的应用程序调用第三方服务（如 Stripe）时，需要该服务的密钥，或许还需要一些专属设置，例如等待响应的超时时间。请为这些设置提供一个自定义配置节：一个派生 `Section` 的结构体，其中每个字段指定它所读取的环境变量名称。

你的应用程序中的 `src/config/services.rs` 默认包含一个用于 Sentry 的配置节，作为如何定义配置节的示例。它是存放应用所调用服务凭据的便捷位置，但你并非必须使用它。要添加 Stripe，只需在 Sentry 旁边添加一个配置节：

```rust
// src/config/services.rs
use laravel::config::Section;
use laravel::time::ExactDuration;

#[derive(Clone, Section)]
pub struct Stripe {
    /// Stripe's secret key.
    #[env("STRIPE_KEY", required)]
    pub key: String,

    /// The account to send payouts to, if any.
    #[env("STRIPE_ACCOUNT")]
    pub account: Option<String>,

    /// How long to wait for Stripe before giving up.
    #[env("STRIPE_TIMEOUT", seconds, default = 10)]
    pub timeout: ExactDuration,
}
```

你无需注册该配置节。Laravel 会在应用程序启动时从环境中读取它；由于 `STRIPE_KEY` 是[必填项](#required-variables)，缺少它时应用程序将无法启动。

`timeout` 字段展示了配置节如何读取时间长度。环境变量保存的是纯文本，因此 `seconds` 表示 `STRIPE_TIMEOUT=30` 意味着 30 秒。如果未设置该变量，则由 `default = 10` 指定超时为 10 秒。无论哪种情况，该字段都会持有一个 [`ExactDuration`](/rust/docs/0.x/time#lengths-of-time)，你可以直接将其传递给 [HTTP 客户端](/rust/docs/0.x/http-client)，如下面的处理器所示。

每个字段上的 `#[env(..)]` 接受变量名，后跟以下任意选项：

| 选项 | 含义 | 示例 |
| --- | --- | --- |
| `required` | 缺少该变量时应用将无法启动 | `#[env("STRIPE_KEY", required)]` |
| `default = ..` | 未设置该变量时使用的默认值 | `#[env("STRIPE_REGION", default = "us")]` 返回 `"us"` |
| `seconds`, `minutes` | 该变量表示整数秒数或分钟数 | `#[env("STRIPE_TIMEOUT", seconds)]` 将 `STRIPE_TIMEOUT=30` 读取为 30 秒 |
| `separator = ","` | 该变量为列表，按分隔符拆分为 `Vec<String>` 字段 | `#[env("ADMIN_ROLES", separator = ",")]` 将 `ADMIN_ROLES=admin,editor` 读取为 `["admin", "editor"]` |

要在处理器中使用你的配置节，请将其作为 `Section` 参数接收：

```rust
use laravel::config::Section;
use laravel::http::client;
use laravel::prelude::*;

use crate::config::services::Stripe;

pub async fn store(stripe: Section<Stripe>) -> laravel::Result<Redirect> {
    client::post("https://api.stripe.com/v1/payment_intents")
        .token(&stripe.key)
        .timeout(stripe.timeout)
        .form([("amount", "2000"), ("currency", "usd")])
        .await?;

    Ok(Redirect::back())
}
```

在其他地方（例如任务或控制台命令中），使用 `section` 从配置中读取它：

```rust
let key = &laravel::config().section::<Stripe>().key;
```

<a id="debug-mode" name="debug-mode"></a>
## 调试模式

`APP_DEBUG` 控制发生错误时向用户展示多少信息。开启调试模式后，服务器错误会渲染一个包含错误信息、错误原因、路由以及请求的详细页面。调试模式还无需重启即可自动加载对视图的更改。应用程序的 `.env.example` 会为本地开发开启调试模式。

> [!WARNING]
> 在生产环境中务必将 `APP_DEBUG` 设置为 `false`。调试页面可能会向用户暴露应用程序的敏感细节。

<a id="the-base-path" name="the-base-path"></a>
## 基础路径

你的应用程序将文件存放在 `public`、`storage` 和 `resources` 目录中。要构建指向其中某个目录的路径，请使用 `app` 配置节的辅助方法：

```rust
let app = &laravel::config().app;

let invoice = app.storage_path("app/invoices/1234.pdf");
let logo = app.public_path("images/logo.svg");
```

Laravel 会在应用程序启动的目录中查找这些目录。如果进程管理器从其他位置启动你的应用程序，请在进程管理器的环境变量中设置 `APP_BASE_PATH`：

```ini
APP_BASE_PATH=/srv/my-app
```

在 `.env` 中设置 `APP_BASE_PATH` 是无效的，因为 Laravel 会从应用程序启动的目录中读取 `.env`。你也可以改为从应用程序自身的目录启动应用，例如使用 systemd 的 `WorkingDirectory=` 或容器的 `WORKDIR`。

<a id="configuration-in-tests" name="configuration-in-tests"></a>
## 测试中的配置

每个测试都会获得一份独立的配置，因此在一个测试中更改设置绝不会影响另一个测试。测试会读取你的 `.env` 文件（如果存在 `.env.testing` 则读取它），并应用 `src/testing.rs` 中的覆盖配置。[测试指南](/rust/docs/0.x/testing#configuring-your-tests)列出了新应用程序默认包含的覆盖项。

要为单个测试更改某个变量，请在测试文件中编写一个使用 `with_env` 构建应用程序的函数，然后在测试属性中指定该函数名：

```rust
use laravel::testing::prelude::*;

fn short_sessions() -> Application {
    app::testing::configure().with_env("SESSION_LIFETIME", "5").create()
}

#[laravel::test(app = short_sessions)]
async fn sessions_expire_after_five_minutes(app: Application) {
    assert_eq!(app.config().session.lifetime, 5.minutes());
}
```

`with_env` 仅会更改你指定的变量。其他所有设置都将保持 `.env` 和 `src/testing.rs` 中的值。
