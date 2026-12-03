# 日志

- [简介](#introduction)
- [配置](#configuration)
    - [日志级别](#log-levels)
    - [日志格式](#formats)
    - [日志通道](#channels)
    - [通道级别与格式](#channel-levels-and-formats)
- [写入日志消息](#writing-log-messages)
    - [结构化字段](#structured-fields)
- [请求上下文](#request-context)
    - [请求 ID](#request-ids)
    - [命令、任务与定时任务](#command-context)
    - [添加上下文](#adding-context)
- [错误与 Panic](#errors-and-panics)
- [框架日志行](#framework-log-lines)
- [将日志发送到其他地方](#sending-logs-elsewhere)
    - [Sentry](#sentry)

<a id="introduction" name="introduction"></a>
## 简介

为了帮助你在应用出现问题时了解内部发生的情况，Laravel 开箱即用地提供了结构化日志功能。你可以将日志消息写入标准错误、按天分割的日志文件，或者同时写入两者，格式可以是纯文本或 JSON。Laravel 会自动为每条日志条目打上产生它的请求、命令或任务标签，以便你在繁忙的生产环境日志中追踪单个操作。

你可以使用 [`tracing`](https://docs.rs/tracing) crate 的宏来写入日志消息。由于 Laravel 构建在 `tracing` 之上，依赖树中所有使用 `tracing` 的 crate（包括扩展包和 SQLx）都会以相同的格式写入相同的通道。

<a id="configuration" name="configuration"></a>
## 配置

新建应用的 `.env` 文件默认配置 Laravel 将 `info` 及以上级别的消息写入标准错误。除非你启用了 `daily` 通道，否则 Laravel 不会写入日志文件。

```ini
LOG_CHANNEL=stderr
LOG_LEVEL=info
```

Laravel 在配置日志时会读取以下环境变量：

| 变量 | 作用 | 默认值 |
| --- | --- | --- |
| `LOG_LEVEL` 或 `RUST_LOG` | 要写入消息的[日志级别](#log-levels) | `info` |
| `LOG_FORMAT` | [日志格式](#formats)：`text` 或 `json` | `text` |
| `LOG_CHANNEL` | 要写入的[日志通道](#channels)，例如 `stderr,daily` | `stderr` |
| `LOG_DAILY_LEVEL`, `LOG_STDERR_LEVEL`, `LOG_STDOUT_LEVEL` | [通道自身的日志级别](#channel-levels-and-formats) | `LOG_LEVEL` |
| `LOG_DAILY_DAYS` | `daily` 通道保留文件的天数，设为 `0` 则保留全部 | `14` |

<a id="log-levels" name="log-levels"></a>
### 日志级别

日志级别控制 Laravel 记录哪些消息：`trace`、`debug`、`info`、`warn` 或 `error`。Laravel 会写入处于所配置级别及以上的消息，因此 `info` 会记录 `info`、`warn` 和 `error` 消息。要完全禁用日志记录，请将级别设为 `off`。

你还可以使用 `tracing` 的过滤语法为每个模块设置不同的级别。例如，以下过滤器会为你的应用启用 `debug` 日志，同时将 SQLx 保持在 `warn` 级别：

```ini
LOG_LEVEL=info,app=debug,sqlx=warn
```

`RUST_LOG` 接受相同的过滤语法。如果同时设置了这两个变量，`RUST_LOG` 优先，因此在 shell 中导出的 `RUST_LOG` 会覆盖 `.env` 中的 `LOG_LEVEL`。

<a id="formats" name="formats"></a>
### 日志格式

`text` 格式为每条消息写入一行人类可读的文本，方便在本地开发期间于终端中阅读。`json` 格式每行写入一个 JSON 对象，非常适合在生产环境中使用日志聚合器收集和索引字段：

```ini
LOG_FORMAT=json
```

每条 JSON 日志条目都写在一行中。它以条目的 UTC `time`、级别 `level`（`trace`、`debug`、`info`、`warning` 或 `error`）、消息 `message` 以及记录该日志的模块 `target` 开头。写入该条目的请求、命令、定时任务、tick、任务或工作流随后作为独立的对象出现（例如 `request` 或 `job`），这样日志聚合器就可以查询诸如 `request.path`、`job.queue` 或 `workflow.step` 之类的路径。条目自身的字段位于 `fields` 下，而你添加的[上下文值](#adding-context)位于 `context` 下。为了便于阅读，下面的示例格式化为了多行：

```json
{
    "time": "2026-11-25T15:02:58.476885Z",
    "level": "info",
    "message": "Order shipped",
    "target": "app::orders",
    "request": {
        "id": "4bf92f…",
        "method": "POST",
        "path": "/orders/42/ship",
        "route": "/orders/{order}/ship"
    },
    "fields": {
        "order.id": 42
    }
}
```

命令、定时任务、tick、任务或工作流会使用 `name` 来标识自身，例如 `"job": {"name": "podcasts.process", "queue": "podcasts", …}` 或 `"workflow": {"name": "orders.fulfil", "run": "…", "step": "charge", "attempt": 1}`。在 [Laravel Cloud](https://laravel.com/cloud) 上，`laravel-cloud-socket` 通道会将这些相同的日志行发送到 Cloud 的 Logs 页面，并且请求对象还会以 `cloud_request_id` 携带 Cloud 的请求 ID。启用 [OpenTelemetry 链路追踪](/rust/docs/0.x/tracing)后，JSON 日志行还会包含 `trace_id` 和 `span_id`。

<a id="channels" name="channels"></a>
### 日志通道

通道控制 Laravel 将日志写入何处：

| 通道 | 目标位置 |
| --- | --- |
| `stderr` | 标准错误，进程管理器和容器会在此收集日志。这是默认通道。 |
| `stdout` | 标准输出。 |
| `daily` | 位于 `storage/logs` 中按天轮转的文件，例如 `laravel.2026-10-04.log`。 |

要同时写入多个通道，请在 `LOG_CHANNEL` 中使用逗号分隔通道名称。

<a id="channel-levels-and-formats" name="channel-levels-and-formats"></a>
### 通道级别与格式

默认情况下，`LOG_LEVEL` 和 `LOG_FORMAT` 适用于所有通道。要为特定通道指定不同的最低日志级别，请设置 `LOG_DAILY_LEVEL`、`LOG_STDERR_LEVEL` 或 `LOG_STDOUT_LEVEL`。

如果你想保留一份警告和错误的本地副本，请在 `.env` 文件中将 `daily` 添加到 `LOG_CHANNEL`。以下配置会在标准错误中保留 `info` 及以上级别的消息，但仅将警告和错误保存到磁盘：

```ini
LOG_CHANNEL=stderr,daily
LOG_LEVEL=info
LOG_DAILY_LEVEL=warn
```

要为通道指定专属的日志格式，请在 `src/config/logging.rs` [配置文件](/rust/docs/0.x/configuration#config-files)中配置通道。例如，以下配置会将 `stderr` 保持为文本格式，同时将每日日志文件写入为 JSON 格式：

```rust
// src/config/logging.rs
use laravel::config::logging::{LogChannel, LogFormat, Logging};
use laravel::config::{self, Env};

#[config::section]
fn logging(env: &Env) -> Logging {
    Logging {
        channels: vec![
            LogChannel::stderr(),
            LogChannel::daily().level("warn").format(LogFormat::Json),
        ],
        ..Logging::from_env(env)
    }
}
```

在 `src/config/mod.rs` 中使用 `mod logging;` 声明该模块。在代码中配置的通道会替代 `LOG_CHANNEL` 并忽略 `LOG_<CHANNEL>_LEVEL` 变量，因此请如上所示使用 `.level(...)` 为每个通道指定日志级别。

<a id="writing-log-messages" name="writing-log-messages"></a>
## 写入日志消息

你可以使用 `tracing` 的宏在应用中的任何位置写入日志消息。每个日志级别都有对应的宏：

```rust
tracing::trace!("Checking the post's tags");
tracing::debug!("Looking up the user");
tracing::info!("Post published");
tracing::warn!("The mail provider is slow");
tracing::error!("The welcome email couldn't be sent");
```

每条消息都会自动包含当前活动请求、命令或任务的[上下文](#request-context)，因此你无需手动记录请求 ID 或路径。

<a id="structured-fields" name="structured-fields"></a>
### 结构化字段

当日志消息涉及特定记录（如文章或用户）时，请将其 ID 作为结构化字段传递，而不是插值拼接到消息字符串中。例如，以下处理器会记录用户发布的每篇文章：

```rust
use laravel::model::update;
use laravel::prelude::*;

use crate::models::{Post, User};

pub async fn publish(
    Authenticated(user): Authenticated<User>,
    mut post: Post,
) -> laravel::Result<Redirect> {
    update!(post { published_at: laravel::now() }).await?;

    tracing::info!(post.id = post.id, user.id = user.id, "Post published");

    Ok(Redirect::back())
}
```

在 `text` 格式下，这些字段会出现在消息之后。在 `json` 格式下，每个字段都会成为条目 `fields` 对象中的一个键，这样你的日志聚合器就可以搜索与文章 `42` 相关的所有事件：

```text
INFO request{id=4bf92f… method=POST path=/posts/42/publish route=/posts/{post}/publish}: app::http::handlers::posts: Post published post.id=42 user.id=7
```

结构化字段直接接受数字、字符串和布尔值。要使用其他类型的 `Display` 或 `Debug` 实现来记录日志，请在字段前加上 `%`（用于 `Display`）或 `?`（用于 `Debug`）前缀。如果不加前缀，像 `Timestamp` 这样的类型将无法编译：

```rust
tracing::warn!(%user.email, ?user.email_verified_at, "The welcome email bounced");
```

<a id="request-context" name="request-context"></a>
## 请求上下文

由于你的应用会并发处理许多请求，来自不同请求的日志行会交织在一起。为了帮助你追踪单个请求，Laravel 会在一个 `request` span 内运行每个请求，该 span 包含请求的 `id`、`method`、`path` 和 `route`。在该请求期间写入的每一行日志都会继承这些字段，无论它来自你的应用还是扩展包：

```text
INFO request{id=4bf92f3577b34da6a3ce929d0e0e4736 method=GET path=/users/1 route=/users/{user}}: app::users: Looking up the user
```

请求完成后，Laravel 还会写入一行摘要，记录其[状态码和耗时](#framework-log-lines)。对于[流式响应](/rust/docs/0.x/responses#streamed-responses)、文件下载或[事件流](/rust/docs/0.x/responses#event-streams)，Laravel 会在最后一个数据块发送完毕后才写入该行日志，从而使耗时覆盖整个响应过程。如果客户端在响应完成前断开连接，Laravel 会将状态码记录为 `499`。

<a id="request-ids" name="request-ids"></a>
### 请求 ID

每个响应都会在 `X-Request-Id` 响应头中包含其请求 ID，因此当用户报告错误时，你可以在日志中搜索该 ID。如果请求到达时已经带有 `X-Request-Id` 请求头（例如来自负载均衡器），Laravel 会保留该值。要在处理器内部读取请求 ID，请接收一个 `RequestId` 参数：

```rust
use laravel::http::RequestId;

pub async fn show(id: RequestId) -> String {
    format!("Your request was {id}")
}
```

<a id="command-context" name="command-context"></a>
### 命令、任务与定时任务

在 HTTP 请求之外运行的工作也会获得一个 span。每个控制台命令都在一个记录命令名称的 `command` span 内运行：

```text
INFO command{command=reports:generate}: app::reports: Generating the monthly report
```

诸如 `serve`、`schedule:work` 和 `queue:work` 之类的[长时运行命令](/rust/docs/0.x/console#long-running-commands)不会将整个生命周期包裹在单个 `command` span 中。相反，它们执行的每个独立请求、[定时任务](/rust/docs/0.x/scheduling)或[队列任务](/rust/docs/0.x/queues)都会在各自的 span 中运行：`scheduled_task` span 会记录任务的描述信息，而 `job` span 会记录任务的 ID、名称、连接、队列以及尝试次数。

<a id="adding-context" name="adding-context"></a>
### 添加上下文

有时，请求期间写入的每条日志条目都需要包含共享信息，例如多租户应用中的当前租户。你通过 [`laravel::context::add`](/rust/docs/0.x/context#adding-to-the-context) 添加的任何上下文（Context）值都会自动附加到该请求后续的每一条日志条目中，包括报告的错误。在 `text` 格式下，上下文字段会出现在消息字段之后；在 `json` 格式下，它们会出现在条目的 `context` 对象下：

```text
INFO request{id=4bf92f… method=POST path=/posts/42/publish route=/posts/{post}/publish}: app::http::handlers::posts: Post published post.id=42 user.id=7 tenant="acme"
```

要存储上下文值而不将其写入日志，请改用 [`add_hidden`](/rust/docs/0.x/context#hidden-values)。

<a id="errors-and-panics" name="errors-and-panics"></a>
## 错误与 Panic

[错误处理器](/rust/docs/0.x/errors)会以 `error` 级别记录每一次 `5xx` 服务端故障。条目的消息为错误自身的消息，其字段记录了错误类型、源码位置和请求上下文，以及在存在因果链时的原因链。当处理器发生 panic 时，日志条目还会包含发生 panic 的文件和行号：

```text
ERROR request{id=… method=GET path=/reports}: laravel::errors: No such file or directory (os error 2) type="core::io::error::Error" location=src/http/handlers/reports.rs:42:31
ERROR request{id=… method=GET path=/reports}: laravel::errors: panic at src/http/handlers/reports.rs:42:9: the disk is full type="laravel::errors::panic::Panic" location=src/http/handlers/reports.rs:42:9
```

在 `json` 格式下，错误的类型、位置和原因位于条目的 `error` 对象下，而不是 `fields` 下：

```json
{"time": "2026-11-25T15:02:58.476885Z", "level": "error", "message": "the report couldn't be read", "target": "laravel::errors", "error": {"type": "core::io::error::Error", "location": "src/http/handlers/reports.rs:42:31", "causes": ["No such file or directory (os error 2)"]}, "request": {"id": "4bf92f…", "method": "GET", "path": "/reports", "route": "/reports"}}
```

错误处理器仅记录 `5xx` 故障。诸如 `404` 或验证失败之类的客户端错误属于预期结果，不会生成 `error` 日志条目。如果你也想将某个特定的服务端错误从日志中排除，可以[忽略其类型](/rust/docs/0.x/errors#ignoring-errors-by-type)。
<a id="framework-log-lines" name="framework-log-lines"></a>
## 框架日志行

Laravel 会将内部活动记录在 `laravel::` 目标（target）下。这些日志条目大多以 `debug` 级别输出，因此在默认的 `info` 级别下不会显示。如需查看它们，请在 `LOG_LEVEL` 中提高对应目标的日志级别。例如，以下过滤器会记录每一次数据库查询和缓存操作：

```ini
LOG_LEVEL=info,laravel::cache=debug,sqlx::query=debug
```

| 目标 | 级别 | 记录内容 |
| --- | --- | --- |
| `laravel::request` | 本地为 `info`，其余环境为 `debug` | 每个已完成的请求，包含 `status` 和 `duration_ms` |
| `laravel::console` | `debug` | 每个已完成的[控制台命令](/rust/docs/0.x/console)，包含 `exit_code` 和 `duration_ms` |
| `laravel::queue` | `debug` | 每个已处理的[任务](/rust/docs/0.x/queues)，包含 `outcome` 和 `duration_ms` |
| `laravel::workflow` | `warn` | 每个失败后将要重试的[工作流](/rust/docs/0.x/workflows)步骤尝试，包含 `run`、`step` 和 `error` |
| `laravel::http::client` | `debug` | 每个已完成的[传出请求](/rust/docs/0.x/http-client)，包含 `status` 或 `error` 以及 `duration_ms` |
| `laravel::cache` | `debug` | [缓存](/rust/docs/0.x/cache#logging)读取、写入或移除的每个键 |
| `laravel::redis` | `debug` | 每条 [Redis](/rust/docs/0.x/redis) 命令（不包含其参数） |
| `laravel::mail` | `debug` | 由[邮件发送器](/rust/docs/0.x/mail#tracing-and-logging)发送的每封邮件 |
| `laravel::view` | `debug` | 每个已渲染的[视图](/rust/docs/0.x/views)，包含 `duration_ms` |
| `sqlx::query` | `debug` | 每条[数据库](/rust/docs/0.x/database)语句（耗时超过一秒的语句会以 `warn` 级别记录） |

请求日志行仅在 `APP_ENV` 为 `local` 时以 `info` 级别输出，方便你在开发期间在终端中实时观察请求。在生产环境中，你的托管平台访问日志通常已经记录了每个请求，因此 Laravel 会将这些日志行设为 `debug` 级别，以避免重复记录同一请求。如果你的应用前端没有任何组件保存访问日志，你可以重新开启这些日志行：

```ini
LOG_LEVEL=info,laravel::request=debug
```

<a id="sending-logs-elsewhere" name="sending-logs-elsewhere"></a>
## 将日志发送到其他位置

虽然日志通道会将日志写入标准输出或本地文件，但你可能还希望将错误转发到能够向团队发送告警的外部追踪系统。任何与 `tracing` 集成的服务都可以通过在 `src/app.rs` 中使用 `with_logging` 注册的 `tracing` 层（layer）来接收你的日志。自定义层默认会接收所有级别的事件，因此请使用 `tracing_subscriber` 提供的 `with_filter` 附加过滤器。

[服务提供者](/rust/docs/0.x/packages#service-providers)也可以在其 `register` 方法中通过 `app.logging()` 注册层。要了解如何在扩展包中注册层，请查阅扩展包开发指南中的[日志记录](/rust/docs/0.x/packages#logging)部分。如果你希望导出分布式追踪（distributed traces）而非日志消息，请查阅[链路追踪指南](/rust/docs/0.x/tracing)。

<a id="sentry" name="sentry"></a>
### Sentry

要将错误发送到 [Sentry](https://sentry.io)，请在你的 `Cargo.toml` 中添加 `sentry` crate（启用其 `tracing` 特性）以及 `tracing-subscriber`。然后在 `src/app.rs` 中注册用于捕获错误的 Sentry `tracing` 层，并在启动钩子（boot hook）中初始化 Sentry：

```rust
// src/app.rs
use laravel::prelude::*;
use tracing_subscriber::Layer;
use tracing_subscriber::filter::LevelFilter;

Application::configure()
    .with_logging(|logging, _| {
        logging.layer(
            sentry::integrations::tracing::layer().with_filter(LevelFilter::ERROR),
        );
    })
    .with_services(|app| {
        app.singleton(|_| async { Ok(sentry::init(sentry::ClientOptions::new())) });
    })
    .booted(|app| async move { app.resolve::<sentry::ClientInitGuard>().await.map(drop) })
```

请在启动钩子中而不是 `main` 中初始化 Sentry。Laravel 会在启动前将 `.env` 加载到进程环境变量中，这样 `sentry::init` 就能读取其中定义的 `SENTRY_DSN`。将 `ClientInitGuard` 存入服务容器可确保应用退出时 Sentry 会刷新所有待发送的事件，从而避免短生命周期的控制台命令中的错误被丢弃。

由于错误处理器会以 `error` 级别记录每一次服务器故障，这些故障会与你手动记录的错误一起发送至 Sentry。请注意，Sentry 的 tracing 层不会自动包含你[添加到请求上下文中的值](#adding-context)。如需包含这些上下文（Context）值（或将故障转发到没有 tracing 层的服务），请注册一个错误[报告器](/rust/docs/0.x/errors#reporting-errors)，并通过 `context::all()` 读取它们。
