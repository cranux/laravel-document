# 链路追踪

- [简介](#introduction)
- [导出追踪数据](#exporting-traces)
    - [Sentry](#sentry)
    - [采样](#sampling)
- [追踪内容](#whats-traced)
- [自定义 Span](#your-own-spans)
- [跨服务追踪](#traces-across-services)
- [其他导出方式](#exporting-another-way)

<a id="introduction" name="introduction"></a>
## 简介

当某个页面或 API 端点变慢时，一次追踪（trace）能准确告诉你时间都花在了哪里。每次请求都会生成一条时间线，其中包含每一次数据库查询、缓存查找以及对外 HTTP 请求的计时 Span，让你能够轻松定位性能瓶颈。Laravel 使用 [OpenTelemetry](https://opentelemetry.io) 将追踪数据导出到任何支持 OTLP 的工具，例如 Sentry 或 Grafana。

无需手动为应用插桩即可开始使用。请求、控制台命令、队列任务、数据库查询以及[追踪内容](#whats-traced)中列出的所有其他操作都会自动生成 Span，因此只要启用导出器，追踪数据就会立即开始上报。

<a id="exporting-traces" name="exporting-traces"></a>
## 导出追踪数据

要导出追踪数据，请在 `Cargo.toml` 中为 `laravel-rust` 添加 Laravel 的 `opentelemetry` 特性：

```toml
[dependencies]
laravel-rust = { version = "0.1", features = ["database-postgres", "opentelemetry"] }
```

然后在 `.env` 文件中配置 OpenTelemetry 的标准环境变量。只要配置了端点，Laravel 就会立即开始导出追踪数据：

```ini
OTEL_SERVICE_NAME=storefront
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
```

要在本地试用链路追踪，你可以使用 Docker 运行 [Jaeger](https://www.jaegertracing.io)。它会在上述端点接收追踪数据，并在 `http://localhost:16686` 提供 UI 界面：

```shell
docker run --rm -p 4318:4318 -p 16686:16686 jaegertracing/jaeger
```

以下是大多数应用都会配置的环境变量：

| 变量 | 说明 |
| --- | --- |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | 发送追踪数据的基础 URL。Laravel 会自动追加 `/v1/traces`。 |
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | 发送追踪数据的完整 URL，配置后将不会向基础 URL 追加 `/v1/traces`。 |
| `OTEL_EXPORTER_OTLP_HEADERS`, `OTEL_EXPORTER_OTLP_TRACES_HEADERS` | 要包含的请求头，例如 API 密钥：`x-api-key=secret`。 |
| `OTEL_SERVICE_NAME` | 你的追踪工具用于对追踪数据进行分组的服务名称。默认值为 `APP_NAME`。 |
| `OTEL_RESOURCE_ATTRIBUTES` | 额外的服务属性，例如 `deployment.environment.name=production`。 |
| `OTEL_SDK_DISABLED` | 设为 `true` 可在不删除端点配置的情况下禁用导出。 |

Laravel 会在后台批量处理并导出 Span，因此传入请求绝不会等待追踪工具响应。如果收集器不可达，你的应用会继续正常运行并记录错误日志。在控制台命令退出或服务器关闭之前，Laravel 会刷新所有缓冲中的 Span。

<a id="sentry" name="sentry"></a>
### Sentry

[Sentry](https://sentry.io) 支持通过 OTLP 接收追踪数据。在项目设置的 **Client Keys (DSN)** 下找到项目的 OTLP traces 端点和公钥，然后将其添加到 `.env` 中：

```ini
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://o123456.ingest.us.sentry.io/api/7891011/integration/otlp/v1/traces
OTEL_EXPORTER_OTLP_TRACES_HEADERS="x-sentry-auth=sentry sentry_key=your-public-key"
```

如需同时将错误转发到 Sentry，请参阅日志指南中的 [Sentry](/rust/docs/0.x/logging#sentry) 部分。

<a id="sampling" name="sampling"></a>
### 采样

默认情况下，Laravel 会导出每一条追踪记录。在繁忙的生产环境中，导出 100% 的追踪数据成本可能较高，因此你可以配置采样器以按比例保留：

```ini
OTEL_TRACES_SAMPLER=parentbased_traceidratio
OTEL_TRACES_SAMPLER_ARG=0.1
```

通过这些设置，Laravel 会保留由你的服务发起的 10% 的追踪数据。当请求延续来自其他服务的现有追踪时，Laravel 会遵循上游的采样决策，从而确保追踪链路不会被截断成两半。

`OTEL_TRACES_SAMPLER` 支持 `always_on`、`always_off`、`traceidratio`、`parentbased_always_on`（默认值）、`parentbased_always_off` 和 `parentbased_traceidratio`。

<a id="whats-traced" name="whats-traced"></a>
## 追踪内容

Laravel 遵循 OpenTelemetry 的语义约定为每个 Span 命名并附加属性：

| Span | 名称 |
| --- | --- |
| 每个 HTTP 请求（[健康检查路由](/rust/docs/0.x/routing#the-health-route)除外） | 请求方法与路由，例如 `GET /users/{user}`；对于非标准方法（如 `PURGE`），会使用 `HTTP` 代替 |
| 每个[控制台命令](/rust/docs/0.x/console)（[长时运行命令](/rust/docs/0.x/console#long-running-commands)除外） | 命令名称，例如 `reports:generate` |
| [队列任务](/rust/docs/0.x/queues)的每次执行尝试 | 任务名称 |
| 每个[定时任务](/rust/docs/0.x/scheduling) | 任务描述 |
| 每个 [tick](/rust/docs/0.x/tasks#ticks) | tick 名称 |
| 每个通过 `task::background` 启动的[后台任务](/rust/docs/0.x/tasks#managed-background-work) | `background` |
| [工作流运行](/rust/docs/0.x/workflows#events)的每次推进 | `workflow` 加上工作流名称，例如 `workflow users.onboard` |
| [工作流步骤](/rust/docs/0.x/workflows#steps)的每次执行尝试 | `step` 加上步骤名称，例如 `step charge card` |
| [对外 HTTP 请求](/rust/docs/0.x/http-client)的每次尝试 | HTTP 方法，例如 `GET`；对于非标准方法则为 `HTTP` |
| 每次[数据库](/rust/docs/0.x/database)查询 | SQL 操作与表名，例如 `SELECT orders`；若不涉及具体表，则仅显示操作名称 |
| 每次[数据库事务](/rust/docs/0.x/database#transactions)的开启、提交或回滚 | `BEGIN`、`COMMIT` 或 `ROLLBACK`，嵌套事务则对应 `SAVEPOINT` 或 `RELEASE` |
| 每次[缓存](/rust/docs/0.x/cache)操作 | 操作名称，例如 `cache.get` |
| 每条 [Redis](/rust/docs/0.x/redis) 命令或管道（pipeline） | 命令名称，例如 `GET` 或 `PIPELINE` |
| 每封[邮件](/rust/docs/0.x/mail#tracing-and-logging)的渲染与发送 | `mail.render` 或 `mail.send` |
| 每条[短信](/rust/docs/0.x/sms)的发送 | `sms.send` |

当请求返回 `5xx` 状态码，命令以错误退出，任务执行尝试、定时任务、tick、后台任务、工作流运行或工作流步骤失败，或者数据库查询、缓存操作、Redis 命令、对外请求、邮件发送或短信发送失败时，Laravel 会将该 Span 标记为失败。

当你自己的代码导致 Span 失败时（例如处理器返回 `laravel::Error::msg("the payment gateway timed out")`），Span 会显示你的错误信息，以便追踪工具告诉你失败原因。当错误来自 Laravel 本身时，Span 只会显示简短的摘要，因为错误信息中可能会引用你的用户数据。例如，引用了无法进行类型转换的值的 PostgreSQL 错误会显示 `database error 22P02`；被拒绝的对外请求会显示 `HTTP 404` 而不包含响应体；Resend 拒信会显示 `Resend rejected the email with HTTP 422` 而不包含 Resend 的错误消息；而 Laravel 无法解码或编码为 JSON 的值会显示 `JSON error` 而不会引用该值。即使你的代码为 Laravel 的错误添加了上下文，最终仍以该摘要为准。每个失败的 Span 还会记录 `error.type`（例如 `22P02`、`404` 或 `timeout`），以便你在追踪工具中对失败进行分组。你的日志和错误报告仍会收到完整的错误信息。

Span 绝不会包含绑定的查询参数、Redis 命令参数、电话号码，或电子邮件的地址、主题与正文。Laravel 会将查询 SQL 中的每个字面量替换为 `?`，因此 `where email = 'taylor@laravel.com'` 会被导出为 `where email = ?`。对外请求的 URL 会保留查询字符串的参数名，但会将其值替换为 `REDACTED`。

当 HTTP 客户端重试请求时，每次尝试都会各自对应一个 Span，且每次重试都会记录 `http.request.resend_count`。一个先返回 `503` 随后成功的请求，在追踪中会显示为一个失败的 Span 后跟一个成功的 Span。

> [!WARNING]
> Laravel 会原样导出请求路径（例如 `/reset-password/8f2c...`）以及写入的每个缓存键，也会原样导出你在 Span 内部记录的日志消息。请勿在路径、缓存键或你自己的日志消息中放入敏感信息。

启用 OpenTelemetry 追踪后，JSON 格式的日志行还会包含当前活跃 Span 的 `trace_id` 和 `span_id`，以便日志工具直接跳转到对应的追踪记录。

<a id="your-own-spans" name="your-own-spans"></a>
## 自定义 Span

Laravel 的内置 Span 能告诉你哪条查询变慢了，但无法指出是你自己的哪部分代码触发了它。要在追踪中看到你自己的函数，可以使用你的应用已经依赖的 [`tracing`](https://docs.rs/tracing) crate 将它们包裹在自定义 Span 中。你的 Span 会成为当前请求或命令 Span 的子节点，而其中执行的任何查询或对外请求都会成为你这个 Span 的子节点。

`#[tracing::instrument]` 属性会将整个函数包裹在以其命名的 Span 中。例如，下面这个函数用于查找用户最受欢迎的文章以生成每周精选邮件：

```rust
use laravel::prelude::*;

use crate::models::{Post, User};

#[tracing::instrument(skip_all, fields(user.id = user.id))]
pub async fn popular_posts(user: &User) -> laravel::Result<Vec<Post>> {
    let posts = Post::query()
        .filter(Post::user_id.eq(user.id) & Post::votes.gt(100))
        .order_by(Post::votes.desc())
        .limit(5)
        .get()
        .await?;

    Ok(posts)
}
```

默认情况下，`#[tracing::instrument]` 会将每个函数参数都记录为 Span 属性。传入 `skip_all` 可以将用户的邮箱地址等敏感字段排除在追踪之外，而 `fields(user.id = user.id)` 则仅记录用户的 ID。

如果只想将单个 future 而非整个函数包裹在 Span 中，可以导入 `tracing::Instrument` 并调用 `.instrument(...)`：

```rust
use tracing::Instrument;

let posts = load_posts(&user)
    .instrument(tracing::info_span!("popular_posts", user.id = user.id))
    .await?;
```

Laravel 会导出 `debug` 及以上级别的 Span，因此 `trace_span!` 不会出现在导出的追踪数据中。你在 Span 内部记录的任何达到或高于所配置日志级别的[日志](/rust/docs/0.x/logging)消息，都会作为事件附加到该 Span 上。Laravel 自身的日志行在附加时仅保留其 ID、计数、耗时和名称，而与错误相关的日志行会像失败的 Span 一样只显示错误摘要。`log` 邮件发送器和短信发送器生成的消息预览仅保留在本地日志中，其他库记录的日志行（例如会附带参数值的 SQLx 语句日志行）也是如此。

通过 [`task::spawn`](/rust/docs/0.x/tasks#spawned-tasks) 派生的后台任务会自动继承当前活跃的 Span。而通过 `tokio::spawn` 派生的任务则不会继承，因此其中的查询会出现在独立的追踪记录中。

<a id="traces-across-services" name="traces-across-services"></a>
## 跨服务追踪

当一个服务调用另一个服务时，Laravel 会自动使用 W3C Trace Context 请求头传播追踪上下文。带有 `traceparent` 请求头的传入请求会延续该上游追踪，同时每个[对外 HTTP 请求](/rust/docs/0.x/http-client)都会发送 `traceparent` 请求头，使下游服务能够接入你的追踪链路。

[队列任务](/rust/docs/0.x/queues)也会延续分发它的请求或命令的追踪链路，即使该任务是由另一台服务器上的工作进程处理的也不例外。同样，当[任务调度器](/rust/docs/0.x/scheduling)运行定时控制台命令时，Laravel 会将该命令的 Span 链接到定时任务之下，从而使整个 `schedule:run` 出现在同一条追踪记录中。由于 Laravel 会通过 `TRACEPARENT` 和 `TRACESTATE` 环境变量传递追踪上下文，因此通过 `exec` 或 `shell` 运行并读取这些变量的外部程序也会自动加入同一条追踪链路。
<a id="exporting-another-way" name="exporting-another-way"></a>
## 其他导出方式

`OTEL_*` 环境变量用于配置基于 HTTP 的 OTLP 导出器。如果你需要其他导出器（例如来自厂商 crate 的导出器，或用于本地调试的标准输出导出器），可以自行构建 OpenTelemetry 追踪提供器（tracer provider）。首先，在 `Cargo.toml` 中添加与 Laravel 所用版本相同的 OpenTelemetry crate，使你的提供器类型与 `tracer_provider` 的预期类型相匹配：

```toml
opentelemetry_sdk = "0.33"
opentelemetry-stdout = "0.33"
```

然后，在 `src/app.rs` 的 `with_logging` 中通过 `tracer_provider` 注册该提供器。例如，在本地检查 span 属性时，以下提供器会将每个 span 打印到终端：

```rust
use laravel::prelude::*;
use opentelemetry_sdk::trace::SdkTracerProvider;

Application::configure()
    .with_logging(|logging, _| {
        let provider = SdkTracerProvider::builder()
            .with_batch_exporter(opentelemetry_stdout::SpanExporter::default())
            .build();

        logging.tracer_provider(provider);
    })
```

注册自定义提供器后，Laravel 将使用它替代 `OTEL_*` 导出器，并在应用程序退出时妥善关闭它。由于 Laravel 会在 Tokio 运行时启动之前安装该提供器，因此在初始化期间需要活跃 Tokio 运行时的导出器（例如基于 gRPC 的 OTLP）将会触发 panic。
