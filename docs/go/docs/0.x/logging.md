# 日志记录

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
    - [命令、任务与计划任务](#command-context)
    - [添加上下文](#adding-context)
- [错误与 Panic](#errors-and-panics)
- [框架日志行](#framework-log-lines)
- [将日志发送到其他位置](#sending-logs-elsewhere)
    - [Sentry](#sentry)

<a id="introduction" name="introduction"></a>
## 简介

为了帮助你在出现问题时了解应用内部的运行情况，Laravel 开箱即提供了结构化日志记录功能。你可以将日志消息写入标准错误、按天分割的日志文件，或同时写入两者，并以纯文本或 JSON 格式输出。Laravel 会自动为每行日志标记写入它的请求、命令或任务，让你能够在繁忙的生产环境日志中追踪单个操作。

你可以使用 Go 的结构化日志库 `log/slog` 来写入日志消息。当你的应用启动时，Laravel 会将其日志记录器设置为默认的 `slog` 日志记录器，因此你使用的每个通过 `slog` 记录日志的包都会以相同的格式写入相同的通道。

<a id="configuration" name="configuration"></a>
## 配置

新应用的 `.env` 文件默认将 Laravel 配置为把 `info` 及以上级别的消息写入标准错误。除非你启用 `daily` 通道，否则 Laravel 不会写入日志文件。

```ini
LOG_CHANNEL=stderr
LOG_LEVEL=info
```

Laravel 在配置日志记录时会读取以下环境变量：

| 变量 | 设置项 | 默认值 |
| --- | --- | --- |
| `LOG_LEVEL` | 要写入消息的[级别](#log-levels)，支持可选的按包覆盖配置，例如 `info,sms=debug` | `info` |
| `LOG_FORMAT` | 日志[格式](#formats)：`text` 或 `json` | `text` |
| `LOG_CHANNEL` | 要写入的[通道](#channels)，例如 `stderr,daily` | `stderr` |
| `LOG_DAILY_LEVEL`、`LOG_STDERR_LEVEL`、`LOG_STDOUT_LEVEL` | 单个[通道自身的级别](#channel-levels-and-formats) | `LOG_LEVEL` |
| `LOG_DAILY_FORMAT`、`LOG_STDERR_FORMAT`、`LOG_STDOUT_FORMAT` | 单个[通道自身的格式](#channel-levels-and-formats) | `LOG_FORMAT` |
| `LOG_DAILY_DAYS` | `daily` 通道保留日志文件的天数，设为 `0` 则全部保留 | `14` |

<a id="log-levels" name="log-levels"></a>
### 日志级别

日志级别控制 Laravel 记录哪些消息：`debug`、`info`、`warning` 或 `error`。Laravel 会写入所配置级别及以上的消息，因此 `info` 会记录 `info`、`warning` 和 `error` 消息，并丢弃 `debug` 消息。

该级别同时适用于你自己的消息和 Laravel 框架的消息。例如，设置 `LOG_LEVEL=debug` 还会显示你的应用运行的每条数据库查询，以及 Laravel 在 `debug` 级别写入的其他[框架日志行](#framework-log-lines)。

你还可以通过在 `LOG_LEVEL` 后追加以逗号分隔的 `package=level` 条目，为特定包设置不同的级别。每个包名可以匹配完整的导入路径或其末尾的路径片段。例如，以下设置将大多数日志保持在 `info` 级别，为 `app/orders` 启用 `debug` 日志，并将 `sms` 提升至 `warning` 级别：

```ini
LOG_LEVEL=info,app/orders=debug,sms=warning
```

<a id="formats" name="formats"></a>
### 日志格式

`text` 格式将每条消息写为一行 `key=value` 键值对，便于你在本地开发期间在终端中阅读。`json` 格式每行写入一个 JSON 对象，非常适合在生产环境中使用日志服务收集并索引你的字段：

```ini
LOG_FORMAT=json
```

每行 JSON 均以 UTC 时间的消息 `time`、小写的 `level`（`debug`、`info`、`warning` 或 `error`）及其 `message` 开头，随后是记录的结构化字段以及任何活动的请求、命令、任务或计划任务标记。你通过 `log.With` [添加到上下文](#adding-context)中的值会出现在 `context` 下。例如，在请求期间记录订单日志的处理器会在单行中写入以下 JSON 对象（此处为了便于阅读而拆分为多行显示）：

```json
{
    "time": "2026-11-10T03:53:15.478213Z",
    "level": "info",
    "message": "Order placed.",
    "order": 1042,
    "total": 4999,
    "request_id": "ab42b08da41e7b2ddd21a1bf552b06d7",
    "context": {
        "tenant": "acme"
    }
}
```

在 [Laravel Cloud](https://laravel.com/cloud) 上，`laravel-cloud-socket` 通道会将这些相同的 JSON 行发送到 Cloud 的 Logs 页面。当启用了[链路追踪](/go/docs/0.x/tracing)且存在活动 span 时，JSON 行还会包含 `trace_id` 和 `span_id`，以便你在日志和追踪之间跳转。

<a id="channels" name="channels"></a>
### 日志通道

通道控制 Laravel 将你的日志写入何处：

| 通道 | 目标位置 |
| --- | --- |
| `stderr` | 标准错误，进程管理器和容器会从此处收集日志。此为默认通道。 |
| `stdout` | 标准输出。 |
| `daily` | 位于 `storage/logs` 中按天生成的文件，例如 `laravel-2026-11-12.log`。 |

要同时写入多个通道，请在 `LOG_CHANNEL` 中使用逗号分隔通道名称。

<a id="channel-levels-and-formats" name="channel-levels-and-formats"></a>
### 通道级别与格式

默认情况下，`LOG_LEVEL` 和 `LOG_FORMAT` 适用于所有通道。要为特定通道指定不同的最低级别，请设置 `LOG_DAILY_LEVEL`、`LOG_STDERR_LEVEL` 或 `LOG_STDOUT_LEVEL`。

如果你想在本地保留警告和错误的副本，请将 `daily` 添加到 `.env` 文件的 `LOG_CHANNEL` 中。以下配置会在标准错误中保留 `info` 及以上级别的消息，但仅将警告和错误保存到磁盘：

```ini
LOG_CHANNEL=stderr,daily
LOG_LEVEL=info
LOG_DAILY_LEVEL=warning
```

要为某个通道指定其专属格式，请设置 `LOG_DAILY_FORMAT`、`LOG_STDERR_FORMAT` 或 `LOG_STDOUT_FORMAT`。例如，以下配置将 `stderr` 保持为文本格式，同时将按天分割的日志文件写入为 JSON 格式：

```ini
LOG_CHANNEL=stderr,daily
LOG_FORMAT=text
LOG_DAILY_FORMAT=json
```

<a id="writing-log-messages" name="writing-log-messages"></a>
## 写入日志消息

你可以使用 `log/slog` 中的函数在应用中的任何位置写入日志消息。每个日志级别都有对应的函数：

```go
slog.DebugContext(ctx, "Looking up the user.")
slog.InfoContext(ctx, "Order placed.")
slog.WarnContext(ctx, "The mail provider is slow.")
slog.ErrorContext(ctx, "The welcome email couldn't be sent.")
```

在处理器中将请求 `r` 作为上下文传入，在其他所有地方则传入代码接收到的 `ctx`。这样每条消息都会自动包含当前活动请求、命令或任务的[上下文](#request-context)，因此你无需手动记录请求 ID。不带上下文记录的消息（例如使用 `slog.Info`）不会携带该信息，因此请始终使用名称以 `Context` 结尾的函数。

<a id="structured-fields" name="structured-fields"></a>
### 结构化字段

当日志消息涉及特定记录（例如订单或用户）时，请将其详细信息作为结构化字段传入，而不是格式化进消息文本中。文本内容固定不变的消息更便于搜索和统计。每个字段由一个键及其对应的值组成。例如，以下处理器会记录客户下的每笔订单：

```go
package orders

import (
	"log/slog"

	"go.laravel.com/web"

	"app/store"
)

func Store(r *web.Request) *web.Response {
	var form struct {
		Product int `json:"product"`
	}
	if err := r.BindInto(&form); err != nil {
		return web.Fail(err)
	}

	order, err := store.PlaceOrder(r, form.Product)
	if err != nil {
		return web.Fail(err)
	}

	slog.InfoContext(r, "Order placed.", "order", order.ID, "total", order.Total)

	return web.Created(order)
}
```

在 `text` 格式中，字段会出现在消息之后。在 `json` 格式中，每个字段都会成为一个 JSON 键，因此你的日志服务可以搜索与订单 `1042` 相关的每一行日志：

```text
time=2026-11-10T03:53:15.478Z level=INFO msg="Order placed." order=1042 total=4999 request_id=ab42b08da41e7b2ddd21a1bf552b06d7
```

要将属于同一组的多个字段（例如客户的 ID 和电子邮件地址）嵌套在一个键下，请使用 `slog.Group`。在 `text` 格式中，组名会作为每个键的前缀，例如 `customer.id=7`：

```go
slog.InfoContext(r, "Order placed.",
	"order", order.ID,
	slog.Group("customer", "id", order.UserID, "email", order.Email),
)
```

<a id="request-context" name="request-context"></a>
## 请求上下文

由于你的应用会并发处理多个请求，来自不同请求的日志行会交错在一起。为了帮助你追踪单个请求，Laravel 会为每个请求分配一个 ID，并将其作为 `request_id` 添加到使用该请求上下文记录的每条消息中，无论该消息来自你的应用还是第三方包：

```text
time=2026-11-10T03:53:15.478Z level=INFO msg="Looking up the user." request_id=4bf92f3577b34da6a3ce929d0e0e4736
```

当请求完成时，Laravel 还会写入一行记录其[状态和耗时](#framework-log-lines)的日志。

<a id="request-ids" name="request-ids"></a>
### 请求 ID

每个响应都会在 `X-Request-Id` 响应头中包含其请求 ID，因此当用户报告错误时，你可以在日志中搜索该 ID。如果请求到达时已经带有 `X-Request-Id` 请求头（例如来自负载均衡器），Laravel 会保留该值。要在处理器内部读取请求 ID，请调用 `r.ID()`：

```go
func Show(r *web.Request) *web.Response {
	return web.Text("Your request was " + r.ID())
}
```

在仅接收上下文的代码中（例如你的处理器调用的服务），请改用 `web.RequestID(ctx)`。

<a id="command-context" name="command-context"></a>
### 命令、任务与计划任务

在 HTTP 请求之外运行的工作同样会被标记。使用[控制台命令](/go/docs/0.x/console)的上下文记录的每一行都会记录该命令的名称：

```text
time=2026-11-10T04:00:00.112Z level=INFO msg="Generating the monthly report." command=reports:generate
```

诸如 `serve`、`schedule:work` 和 `queue:work` 等[长时间运行的命令](/go/docs/0.x/console#long-running-commands)不会用自身名称标记其日志行。相反，它们运行的每个单独请求、[计划任务](/go/docs/0.x/scheduling)、[tick](/go/docs/0.x/tasks#ticks)、[队列任务](/go/docs/0.x/queues)或[工作流](/go/docs/0.x/workflows)都会各自标记其日志行：计划任务将其名称记录为 `task`，tick 将其名称记录为 `tick`，任务将其名称和 ID 记录为 `job` 和 `job_id`，工作流将其名称和运行 ID 记录为 `workflow` 和 `workflow_run`（在运行某个步骤时还会加上 `step` 和 `attempt`）。

<a id="adding-context" name="adding-context"></a>
### 添加上下文

有时，请求期间写入的每行日志都应包含共享信息，例如多租户应用中的当前租户。任何你通过 Laravel `log` 包中的 `log.With` 添加到请求上下文（Context）中的值，都会自动附加到后续使用该上下文记录的每一行中。[中间件](/go/docs/0.x/middleware)是一个很适合添加此类信息的地方：

```go
package middleware

import (
	"strings"

	"go.laravel.com/log"
	"go.laravel.com/web"
)

func IdentifyTenant(r *web.Request, next web.Next) *web.Response {
	tenant, _, _ := strings.Cut(r.Host, ".")

	return next(r.WithContext(log.With(r, "tenant", tenant)))
}
```

该值会传递到请求调用的代码日志行、请求报告的错误以及请求分发的[队列任务](/go/docs/0.x/queues)中。在 `text` 格式中，该值会出现在消息自身字段之后；而在 `json` 格式中，它则会出现在 `context` 下：

```text
time=2026-11-10T03:53:15.478Z level=INFO msg="Order placed." order=1042 total=4999 request_id=ab42b08da41e7b2ddd21a1bf552b06d7 tenant=acme
```

Laravel 会使用请求开始时的上下文来写入每个已完成请求的日志行，因此该行携带了请求的 ID，但不会包含中间件添加的值。要在不写入日志的情况下存储值，请改用 [`log.WithHidden`](/go/docs/0.x/context#hidden-values)。要了解更多信息，请查阅上下文指南中关于[用于日志行和任务的值](/go/docs/0.x/context#adding-to-the-context)的部分。
<a id="errors-and-panics" name="errors-and-panics"></a>
## 错误与 Panic

[错误处理器](/go/docs/0.x/errors)会以 `error` 级别记录每一次 `5xx` 服务端故障，记录内容包括错误消息、请求的方法和路径以及请求上下文（Context）。由于 Go 错误本身不携带堆栈跟踪，该日志行还会包含一个 `location` 字段（记录处理器或中间件调用 `web.Fail` 的文件和行号）以及一个 `type` 字段（记录该错误的 Go 类型）。当处理器发生 panic 时，`location` 会是触发 panic 的那一行，且该日志行会包含从该行开始的 panic `stack`：

```text
time=2026-11-10T03:53:15.478Z level=ERROR msg="charge declined" method=POST path=/orders location=/srv/app/handlers/orders/orders.go:42 type=*errors.errorString request_id=6f1c0a9d2b3e4f5a8c7d9e0f1a2b3c4d
time=2026-11-10T03:54:02.031Z level=ERROR msg="panic: runtime error: index out of range [3] with length 3" method=GET path=/reports location=/srv/app/handlers/reports/reports.go:27 type=*web.PanicError stack="goroutine 34 [running]:\n…" request_id=0b7e2d4c9a1f4e6b8d3c5a7f9e1b2d4c
```

错误处理器仅记录 `5xx` 故障。诸如 `404` 或验证失败之类的客户端错误属于预期结果，不会产生 `error` 日志行。如果你想将某个特定的服务端错误也从日志中排除，可以[将其忽略](/go/docs/0.x/errors#ignoring-errors)。

当你处理完一个错误并继续执行时，应当上报该错误，而不是自行将其写入日志。在处理器中调用 [`r.Report`](/go/docs/0.x/errors#reporting-and-carrying-on)，或在其他代码中调用 `laravel.Report(ctx, err)`，Laravel 就会记录该错误并将其传递给你的错误追踪器。

<a id="framework-log-lines" name="framework-log-lines"></a>
## 框架日志行

Laravel 也会记录自身的运行活动。这些日志行大多以 `debug` 级别写入，因此在默认的 `info` 级别下不会输出。若要查看它们，请将 `LOG_LEVEL` 设置为 `debug`：

```ini
LOG_LEVEL=debug
```

| 消息 | 级别 | 记录内容 |
| --- | --- | --- |
| 请求方法、路径和状态码，例如 `GET /users/7 200` | 本地为 `info`，其余环境为 `debug` | 每个已完成的请求，包含 `status` 和 `duration_ms`。对[健康检查路由](/go/docs/0.x/routing#the-health-route)的请求始终以 `debug` 级别记录。 |
| `command finished` | `debug` | 每个已完成的[控制台命令](/go/docs/0.x/console)，包含 `exit_code` 和 `duration_ms` |
| 任务或定时任务的错误 | `error` | [队列任务](/go/docs/0.x/queues)的每次失败尝试（包含 `attempt`），以及每个失败的[定时任务](/go/docs/0.x/scheduling) |
| `a workflow step failed and will be tried again` | `warning` | 每个失败并将重试的[工作流](/go/docs/0.x/workflows)步骤尝试，包含 `workflow`、`workflow_run`、`step`、`attempt` 和 `error` |
| 请求方法、URL 和状态码，例如 `GET https://api.example.com/rates 200` | `debug` | 每个已完成的[传出请求](/go/docs/0.x/http-client#logging)，包含 `status` 或 `error` 以及 `duration_ms` |
| `cache hit`、`cache missed`、`cache written`、`cache forgotten` | `debug` | [缓存](/go/docs/0.x/cache#logging)读取、写入或移除的每个键 |
| `mail sent` | `debug` | 由[邮件发送器](/go/docs/0.x/mail#tracing-and-logging)发送的每封邮件，包含 `mailer`、`id` 和 `mailable` |
| `SMS sent` | `debug` | 由 [SMS](/go/docs/0.x/sms) 发送器发送的每条短信，包含 `sender` 和 `id` |
| `Slack message posted` | `debug` | 每条已发送的 [Slack](/go/docs/0.x/slack) 消息，包含 `route` |
| `process finished` | `debug` | 应用运行的每个[进程](/go/docs/0.x/processes)，包含 `program`、`exit_code` 和 `duration_ms` |
| `query` | `debug` | 每条[数据库](/go/docs/0.x/database#logging-queries)语句，包含 `sql` 和 `duration_ms` |

在开发期间，当 `APP_ENV=local` 且使用 `text` 格式时，Laravel 会将输出到标准错误和标准输出的请求日志行精简为请求方法、状态码、路径和耗时。按日切分的日志文件则会保留所有字段：

```text
GET     200  /users/7  1.5ms
```

如果你想隐藏请求日志行，可以将 `LOG_LEVEL` 调高至 `warning`。你仍然会看到所有已上报的错误。

请求日志行仅在 `APP_ENV` 为 `local` 时以 `info` 级别记录。在生产环境中，你的托管平台的访问日志通常已经记录了每个请求，因此 Laravel 会以 `debug` 级别记录这些日志行，以避免将每个请求重复写入两次。如果应用前方没有任何服务保留访问日志，你可以重新开启这些日志行：

```ini
LOG_LEVEL=info,web=debug
```

<a id="sending-logs-elsewhere" name="sending-logs-elsewhere"></a>
## 将日志发送到其他位置

虽然日志通道会写入标准输出或本地文件，但你可能还希望将错误转发到能够向团队发送告警的外部追踪服务。任何提供 `slog.Handler` 的服务都可以通过 `bootstrap/app.go` 中的 `LogHandler` 选项接收你的日志。你的函数会接收应用自身的处理器作为 `next`，并返回一个将每条日志记录同时传递给 `next` 和该服务的处理器，如 [Sentry](#sentry) 示例所示。

如果你更希望完全替换内置的日志通道，可以使用 `Logger` 选项为应用提供自定义的日志记录器。使用 `web.LogHandler` 包装它的处理器，从而为每条日志行添加请求 ID、命令、任务或定时任务信息，以及[你添加的值](#adding-context)。你自行提供的日志记录器会忽略 `LOG_` 环境变量：

```go
Logger: slog.New(web.LogHandler(slog.NewJSONHandler(os.Stdout, nil))),
```

[扩展包](/go/docs/0.x/packages)也可以在其 `Register` 方法中使用 `app.LogHandler` 添加处理器。如需进一步了解如何从扩展包中添加处理器，请参阅扩展包开发指南中的[日志](/go/docs/0.x/packages#logging)部分。如果你想导出分布式链路追踪而非日志消息，请参阅[链路追踪指南](/go/docs/0.x/tracing)。

<a id="sentry" name="sentry"></a>
### Sentry

要将错误发送到 [Sentry](https://sentry.io)，请将 Sentry 的 Go SDK 及其 `slog` 处理器添加到你的应用中：

```shell
go get github.com/getsentry/sentry-go github.com/getsentry/sentry-go/slog
```

然后初始化 Sentry，并通过 `bootstrap/app.go` 中的 `LogHandler` 选项注册用于处理错误的处理器：

```go
package bootstrap

import (
	"context"
	"log/slog"
	"time"

	"github.com/getsentry/sentry-go"
	sentryslog "github.com/getsentry/sentry-go/slog"

	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/web"
)

func Options() laravel.Options {
	return laravel.Options{
		LogHandler: errorTracking,

		// ...
	}
}

func errorTracking(next slog.Handler, env *config.Env) (slog.Handler, error) {
	transport := sentry.NewHTTPSyncTransport()
	transport.Timeout = 3 * time.Second

	err := sentry.Init(sentry.ClientOptions{
		Dsn:         env.String("SENTRY_DSN", ""),
		Environment: env.String("APP_ENV", "production"),
		Transport:   transport,
	})
	if err != nil {
		return nil, err
	}

	errors := sentryslog.Option{
		LogLevel: []slog.Level{slog.LevelError},
	}.NewSentryHandler(context.Background())

	return slog.NewMultiHandler(next, web.LogHandler(errors)), nil
}
```

请在 `LogHandler` 中初始化 Sentry，而不是在 `services.New` 中初始化。Laravel 会在构建你的服务之前先构建日志记录器，而 Sentry 的处理器会通过创建该处理器时已存在的客户端发送数据。该函数会接收 `.env` 文件中的值，因此 `SENTRY_DSN` 会从那里读取。当 `SENTRY_DSN` 为空时（例如在开发和测试环境中），Sentry 不会发送任何数据；而无效的 `SENTRY_DSN` 会阻止你的应用启动。

由于错误处理器会以 `error` 级别记录每一次服务端故障，因此故障会连同你自行记录的错误一起作为日志行发送到 Sentry。使用 `web.LogHandler` 包装 Sentry 的处理器，可以为每条日志行附上请求 ID、队列任务或定时任务信息，以及[你添加到请求上下文（Context）中的值](#adding-context)。

如果还想为每个服务端错误创建一个带堆栈跟踪的 Sentry Issue，请在你的[上报钩子](/go/docs/0.x/errors#reporting-errors)中发送该错误。当请求、`r.Report` 或 `laravel.Report` 上报服务端错误时，以及当命令、队列任务或定时任务因错误而失败时，Laravel 都会调用该钩子。此钩子会为错误打上请求 ID 以及你添加到请求上下文（Context）中的值的标签：

```go
package bootstrap

import (
	"context"

	"github.com/getsentry/sentry-go"

	"go.laravel.com/log"
	"go.laravel.com/web"
)

func reportError(ctx context.Context, err error) {
	sentry.WithScope(func(scope *sentry.Scope) {
		if id := web.RequestID(ctx); id != "" {
			scope.SetTag("request_id", id)
		}
		for _, attr := range log.Attrs(ctx) {
			scope.SetTag(attr.Key, attr.Value.String())
		}

		sentry.CaptureException(err)
	})
}
```

接着在 `bootstrap/app.go` 中通过 `Errors: web.Errors{Report: reportError}` 设置该钩子。同步传输方式会在钩子返回前发送每个 Issue，因此即使部署过程在错误发生后立即停止服务器，错误也不会丢失。如果还想将链路追踪导出到 Sentry，请参阅链路追踪指南中的 [Sentry](/go/docs/0.x/tracing#sentry) 部分。
