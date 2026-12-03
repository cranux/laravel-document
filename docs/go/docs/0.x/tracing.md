# 链路追踪

- [简介](#introduction)
- [导出链路追踪](#exporting-traces)
    - [Sentry](#sentry)
    - [采样](#sampling)
- [追踪范围](#whats-traced)
    - [Span 导出的内容](#what-spans-export)
- [自定义 Span](#your-own-spans)
- [跨服务链路追踪](#traces-across-services)
- [其他导出方式](#exporting-another-way)

<a id="introduction" name="introduction"></a>
## 简介

当页面或 API 端点响应变慢时，链路追踪（trace）可以准确告诉你时间都花在了哪里。每个请求都会生成一条时间线，由每次数据库查询、缓存操作和出站 HTTP 请求的计时 Span 组成，让你可以清楚看到哪一步耗时最长。Laravel 使用 [OpenTelemetry](https://opentelemetry.io) 将链路追踪数据导出到任何支持 OTLP 的工具，例如 Sentry 或 Grafana。

你无需手动为应用埋点即可开始使用。请求、控制台命令、队列任务、数据库查询以及[追踪范围](#whats-traced)中列出的所有其他操作都已自动记录 Span，因此只要你设置好导出器的端点，链路追踪数据就会开始发送到你的追踪工具中。

<a id="exporting-traces" name="exporting-traces"></a>
## 导出链路追踪

要导出链路追踪数据，请在 `.env` 文件中配置 OpenTelemetry 的标准环境变量。只要配置了端点，Laravel 就会开始导出链路追踪数据：

```ini
OTEL_SERVICE_NAME=storefront
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
```

若要在本地体验链路追踪，可以在 Docker 中运行 [Jaeger](https://www.jaegertracing.io)。它会在上述端点接收追踪数据，并在 `http://localhost:16686` 提供 Web 界面：

```shell
docker run --rm -p 4318:4318 -p 16686:16686 jaegertracing/jaeger
```

以下是大多数应用会配置的环境变量：

| 变量 | 作用 |
| --- | --- |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | 发送链路追踪数据的基础 URL。Laravel 会自动追加 `/v1/traces`。 |
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | 发送链路追踪数据的完整 URL，配置后将不再向基础 URL 追加 `/v1/traces`。 |
| `OTEL_EXPORTER_OTLP_HEADERS`, `OTEL_EXPORTER_OTLP_TRACES_HEADERS` | 要包含的请求头，例如 API 密钥：`x-api-key=secret`。 |
| `OTEL_SERVICE_NAME` | 追踪工具用于对链路追踪数据分组的服务名称。默认值为 `APP_NAME`。 |
| `OTEL_RESOURCE_ATTRIBUTES` | 额外的服务属性，例如 `deployment.environment.name=production`。 |
| `OTEL_SDK_DISABLED` | 设为 `true` 可在不移除端点配置的情况下禁用导出。 |

Laravel 会在后台批量处理并导出 Span，因此入站请求永远不会因为等待追踪工具而阻塞。如果追踪工具不可达，你的应用会继续正常运行并记录一条警告日志。在控制台命令退出或服务器关闭之前，Laravel 会将仍在等待中的所有 Span 全部导出。在你配置端点之前，Laravel 根本不会记录任何 Span，因此链路追踪不会给你的应用带来任何额外开销。

<a id="sentry" name="sentry"></a>
### Sentry

[Sentry](https://sentry.io) 支持通过 OTLP 接收链路追踪数据。请在项目设置的 **Client Keys (DSN)** 下找到你项目的 OTLP 追踪端点和公钥，然后将其添加到你的 `.env` 文件中：

```ini
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://o123456.ingest.us.sentry.io/api/7891011/integration/otlp/v1/traces
OTEL_EXPORTER_OTLP_TRACES_HEADERS="x-sentry-auth=sentry sentry_key=your-public-key"
```

若还要将错误转发到 Sentry，请参阅日志指南中的 [Sentry](/go/docs/0.x/logging#sentry) 小节。

<a id="sampling" name="sampling"></a>
### 采样

默认情况下，Laravel 会导出每一条链路追踪。在繁忙的生产应用中，导出所有链路追踪的成本可能会很高，因此你可以配置采样器，按一定比例保留它们：

```ini
OTEL_TRACES_SAMPLER=parentbased_traceidratio
OTEL_TRACES_SAMPLER_ARG=0.1
```

使用上述配置后，Laravel 会保留从当前服务发起的 10% 的链路追踪。当请求延续来自其他服务的现有链路追踪时，Laravel 会沿用该服务的采样决策，从而确保链路追踪绝不会被截成两半。

<a id="whats-traced" name="whats-traced"></a>
## 追踪范围

Laravel 遵循 OpenTelemetry 的语义约定为每个 Span 命名并附加属性：

| Span | 名称 |
| --- | --- |
| 每个 HTTP 请求（[健康检查路由](/go/docs/0.x/routing#the-health-route)除外） | HTTP 方法和路由，例如 `GET /users/{user}`；对于非标准 HTTP 方法，则为 `HTTP` 加上路由 |
| 每个[控制台命令](/go/docs/0.x/console)（[长驻运行命令](/go/docs/0.x/console#long-running-commands)除外） | 命令名称，例如 `reports:generate` |
| 每次[队列任务](/go/docs/0.x/queues)的执行尝试 | 任务名称 |
| 每个[计划任务](/go/docs/0.x/scheduling) | 任务名称 |
| 每个 [tick](/go/docs/0.x/tasks#ticks) | tick 名称 |
| 每个使用 `r.Background` 或 `laravel.Background` 启动的[后台任务](/go/docs/0.x/tasks#background-work) | `background` |
| 每次[工作流运行](/go/docs/0.x/workflows#how-a-run-advances)的推进 | `workflow` 加上工作流名称，例如 `workflow orders.checkout` |
| 每次[工作流步骤](/go/docs/0.x/workflows#steps)的尝试 | `step` 加上步骤名称，例如 `step charge card` |
| 每次[出站 HTTP 请求](/go/docs/0.x/http-client)的尝试 | HTTP 方法（例如 `GET`）或 `HTTP` |
| 每次[数据库](/go/docs/0.x/database)查询 | SQL 操作和表名，例如 `SELECT orders`；当不涉及具体表时仅显示操作名 |
| 每次开始、提交或回滚的[数据库事务](/go/docs/0.x/database#transactions) | `BEGIN`、`COMMIT` 或 `ROLLBACK` |
| 每次[缓存](/go/docs/0.x/cache)操作 | 操作名称，例如 `cache.get` |
| 每条 [Redis](/go/docs/0.x/redis) 命令、管道或事务 | 命令名称（例如 `GET`），或 `PIPELINE`、`MULTI` |
| 每封渲染和发送的[电子邮件](/go/docs/0.x/mail#tracing-and-logging) | `mail.render` 或 `mail.send` |
| 每条发送的[短信](/go/docs/0.x/sms) | `sms.send` |

当请求返回 `5xx` 状态码、命令因错误退出、任务尝试、计划任务、tick、后台任务、工作流运行或工作流步骤失败、数据库查询、缓存操作、Redis 命令、邮件发送或短信发送失败，或者出站请求收到 `4xx` / `5xx` 响应或完全没有响应时，Laravel 会将对应的 Span 标记为失败。如果读取缓存时其值无法解码为你请求的类型，该操作同样会被标记为失败。

当出站请求发生重试时，每次尝试都会生成各自独立的 Span，并且每次都会发送各自的 `traceparent`。例如，某个请求先收到 `503` 并在重试后收到 `200`，在追踪中会显示为一个失败的 `GET` Span 后跟一个成功的 `GET` Span，且第二个 Span 会将 `http.request.resend_count` 记录为 `1`。

<a id="what-spans-export" name="what-spans-export"></a>
### Span 导出的内容

链路追踪数据通常会离开你的基础设施并发送至托管的第三方工具，因此 Laravel 不会在其中包含用户的敏感数据。Span 永远不会包含绑定的查询参数、Redis 命令参数、缓存值、电子邮件地址、主题和正文、短信的手机号码和内容，以及出站请求的响应正文：

- 查询的 `db.query.text` 会将 SQL 中的每个字面量替换为 `?`，因此 `where email = 'taylor@laravel.com'` 会导出为 `where email = ?`。像 `$1` 这样的占位符则会按你编写的原样保留。
- 出站请求的 `url.full` 会省略任何用户名和密码，并将查询字符串中的每个值替换为 `REDACTED`，因此 `?token=abc` 会导出为 `?token=REDACTED`。
- 当 Laravel 自身的操作失败时，Span 会将失败类型记录为 `error.type`，并记录一段不含任何敏感数据的简短描述，例如用于表示 PostgreSQL 无法进行类型转换的值的 `database error 22P02`、`redis error WRONGTYPE`、`HTTP 404`、`timeout`、`cache decode failed` 或 `Resend rejected the email with HTTP 422`。对于请求、命令或任务 Span，如果其错误包装了这些失败（例如你通过 `fmt.Errorf("charge: %w", err)` 返回的错误），同样的简短描述也会替换原错误消息。
- 可能会引用无法处理的值的 JSON 错误会被记录为 `JSON error`，并将 `error.type` 设为 `json`。这包括载荷无法再解码的队列任务、无法编码的 JSON 响应，以及你自己的代码所包装的任何 `encoding/json` 错误。
- 来自你自己代码的任何其他错误则会保留其原始消息（例如 `the payment gateway timed out`），并将 `error.type` 设为 `_OTHER`，因为这些消息是你自己编写的。

完整的错误信息仍会发送至你的日志和[错误报告](/go/docs/0.x/errors#reporting-errors)，因此你可以在那里查看具体出了什么问题。

Laravel 自身的日志行只会将 ID、计数、耗时、状态、名称以及作为简短描述的错误导出到 Span 事件中，而 log 邮件和短信传输驱动对每条消息的预览内容则仅保留在你的日志中。第三方包通过 `slog` 记录的日志行也同样只留在日志中，因为 Laravel 无法判断其中引用了什么内容。你自己记录的日志行则会按你编写的原样导出，URL 路径、路由参数和缓存键也是如此，因此请勿在其中包含敏感信息。

当查询返回结果行时（例如使用 `QueryContext`），其 Span 会一直保持开启直到结果行关闭，从而使 Span 能够涵盖读取结果行所花费的时间。Redis Span 还会记录服务器的地址、端口和数据库编号，以便你分辨是哪台服务器执行了慢命令。

启用 OpenTelemetry 链路追踪后，JSON 日志行还会包含当前活跃 Span 的 `trace_id` 和 `span_id`，以便日志工具直接关联到对应的链路追踪。

Laravel 通过你传递的 `context.Context` 来查找当前 Span，因此只有当你使用请求、命令、任务或[自定义 Span](#your-own-spans) 的上下文（Context）来调用查询、缓存操作或出站请求时，它们才会出现在链路追踪中。请将 `r` 或命令、任务接收到的 `ctx` 向下传递给实际执行工作的代码。新建的 `context.Background()` 既不携带 Span 也不携带你的应用实例，因此基于它执行的查询不会出现在任何链路追踪中。
<a id="your-own-spans" name="your-own-spans"></a>
## 自定义 Span

Laravel 内置的 span 可以向你展示哪条查询较慢，但不会显示是你自己的哪部分代码触发了它。要在链路追踪中看到你自己的函数，可以使用 `tracing.Start` 将它们包裹在自定义 span 中。你的 span 会成为当前活动请求或命令 span 的子 span，而你使用 `tracing.Start` 返回的上下文所执行的任何查询或传出请求，都会成为你的 span 的子 span。

例如，下面这个函数用于查找用户在每周摘要邮件中最受欢迎的文章：

```go
package digest

import (
	"context"

	"go.laravel.com/model"
	"go.laravel.com/tracing"

	"app/models"
)

func PopularPosts(ctx context.Context, user models.User) ([]models.Post, error) {
	ctx, span := tracing.Start(ctx, "PopularPosts", "user.id", user.ID)
	defer span.End()

	return model.Query[models.Post]().
		WhereEq("user_id", user.ID).
		WhereGt("votes", 100).
		OrderByDesc("votes").
		Limit(5).
		Get(ctx)
}
```

一个 span 仅记录你传递给 `tracing.Start` 的属性。你可以像在 `slog` 中那样传递键值对（`"user.id", user.ID`）、`slog.Attr` 值，或 OpenTelemetry 的 `attribute.KeyValue` 值。此 span 记录了用户的 ID，而像用户邮箱地址这样的敏感字段则不会进入你的链路追踪中。返回的 `tracing.Span` 是 OpenTelemetry 中 `trace.Span` 的别名，因此在操作进行过程中，你可以继续使用 `span.SetAttributes` 添加属性，或者使用 `span.SetStatus(codes.Error, err.Error())` 将该 span 标记为失败。

你使用 span 的上下文[记录](/go/docs/0.x/logging)的任何日志消息，只要级别达到或高于你配置的日志级别，都会作为事件附加到该 span 上。你通过 [`task` 包](/go/docs/0.x/tasks)运行的工作，以及通过 `r.Background` 或 `laravel.Background` 启动的[后台工作](/go/docs/0.x/context#background-work)，都会保留在启动它们的 span 内部。

[长时运行命令](/go/docs/0.x/console#long-running-commands)本身没有 span，因此 Laravel 不会追踪它的查询。在长时运行命令内部，`tracing.Start` 会开启一条新的链路追踪而不是子 span，因此你可以为每次循环执行开启一个 span。例如，如果你的 `feeds:watch` 命令每隔五分钟刷新一次订阅源，那么它每次调用的函数都可以开启一个 span，从而使每次刷新都显示为一条独立的链路追踪：

```go
func refresh(ctx context.Context) error {
	ctx, span := tracing.Start(ctx, "feeds:refresh")
	defer span.End()

	return refreshFeeds(ctx)
}
```

在这个示例中，`refreshFeeds` 代表你的应用程序中用于获取各个订阅源并存储新文章的自有代码。

<a id="traces-across-services" name="traces-across-services"></a>
## 跨服务链路追踪

当一个服务调用另一个服务时，Laravel 会使用 W3C Trace Context 请求头自动传播链路追踪。携带 `traceparent` 请求头的传入请求会延续该上游链路追踪，而每一个[传出 HTTP 请求](/go/docs/0.x/http-client)都会发送 `traceparent` 请求头，以便下游服务加入你的链路追踪。

[队列任务](/go/docs/0.x/queues)同样会延续分发它的请求或命令的链路追踪，即使由另一台服务器上的工作进程来处理该任务也是如此。[任务链](/go/docs/0.x/queues#job-chains)中的每个任务都会延续前一个任务的链路追踪。同样，当[任务调度器](/go/docs/0.x/scheduling)运行计划控制台命令时，Laravel 会将该命令的 span 关联到调度任务之下，从而使整个 `schedule:run` 显示在单条链路追踪中。由于 `schedule:work` 是一个本身没有 span 的长时运行命令，它执行的每个计划任务都会开启各自的链路追踪，并将该任务的命令关联到其下。Laravel 会通过 `TRACEPARENT` 和 `TRACESTATE` 环境变量传递链路追踪上下文，因此读取这些变量的外部程序或 shell 命令会自动加入同一条链路追踪。

<a id="exporting-another-way" name="exporting-another-way"></a>
## 使用其他方式导出

`OTEL_*` 环境变量用于配置 OTLP-over-HTTP 导出器。如果你需要其他导出器，例如来自你的链路追踪服务商的 Go 模块，或用于本地调试的标准输出（stdout）导出器，可以自行构建 OpenTelemetry tracer provider。首先，将 OpenTelemetry 的 SDK 和导出器添加到你的模块中：

```shell
go get go.opentelemetry.io/otel/sdk go.opentelemetry.io/otel/exporters/stdout/stdouttrace
```

然后，在 `main.go` 中将你的提供程序设置为 `TracerProvider` 选项。例如，当你在本地检查 span 属性时，下面这个提供程序会将每个 span 打印到你的终端：

```go
package main

import (
	"log"

	laravel "go.laravel.com"
	"go.opentelemetry.io/otel/exporters/stdout/stdouttrace"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"

	"app/bootstrap"
)

func main() {
	options := bootstrap.Options()

	exporter, err := stdouttrace.New(stdouttrace.WithPrettyPrint())
	if err != nil {
		log.Fatal(err)
	}
	options.TracerProvider = sdktrace.NewTracerProvider(sdktrace.WithBatcher(exporter))

	laravel.Run(options)
}
```

当你设置了提供程序后，Laravel 会使用它来代替 `OTEL_*` 导出器，并在应用程序退出时优雅地将其关闭。在 `main.go` 而不是 `bootstrap/app.go` 中设置提供程序，可以避免你的测试在运行时打印 span。

由于 `main` 在 Laravel 读取 `.env` 之前就已构建你的提供程序，OpenTelemetry 的 SDK 只会从进程环境变量中读取诸如 `OTEL_SERVICE_NAME` 和 `OTEL_TRACES_SAMPLER` 之类的变量，而不会从你的 `.env` 文件中读取。如果想要改为在代码中命名你的服务，可以使用 `sdktrace.WithResource` 向提供程序传入一个 resource。
