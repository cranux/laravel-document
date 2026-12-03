# 并发与任务

- [简介](#introduction)
- [并发执行工作](#running-work-concurrently)
    - [获取首个结果](#taking-the-first-result)
    - [限制同时运行的数量](#limiting-how-many-run-at-once)
- [时间限制与暂停](#time-limits-and-pauses)
- [后台工作](#background-work)
- [启动任务](#starting-a-task)
- [事务中的任务](#tasks-in-a-transaction)
- [定时滴答（Ticks）](#ticks)
    - [选择 Tick 的运行位置](#choosing-where-ticks-run)
    - [测试 Tick](#testing-ticks)

<a id="introduction" name="introduction"></a>
## 简介

请求通常需要获取多份相互独立的数据，例如仪表盘所需的用户数量和订单数量。如果你并发加载这些数据，响应耗时就只取决于最慢的那个查询，而不是所有查询耗时之和。而另一些工作，比如通知 Webhook 某笔订单已发货，则完全不需要阻塞响应。

`task` 包用于并发执行工作、为工作设置时间限制，以及在 goroutine 中启动工作并在之后收集结果。应优先使用它，而不是直接使用裸 `go` 语句。你传入的每个函数都会接收到一个上下文（Context），其中携带了调用方的应用实例、已登录用户以及链路追踪信息，因此查询、缓存、HTTP 客户端和日志在其中都能像在处理器中一样正常工作。函数内部发生的 panic 会作为错误返回给你，并响应 `500` 状态码；而你自己启动的 goroutine 中若发生 panic，则会直接导致整个进程终止。

<a id="running-work-concurrently" name="running-work-concurrently"></a>
## 并发执行工作

要同时运行多个函数并等待它们全部完成，可以将它们传给 `task.Run`。每个函数写入各自的结果，当所有函数都返回后，`Run` 才会返回，这样处理器就可以在它之后读取这些结果。例如，下面这个仪表盘处理器会并发统计用户数和订单数：

```go
package dashboard

import (
	"context"

	"go.laravel.com/db"
	"go.laravel.com/task"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	var users, orders int

	err := task.Run(r,
		func(ctx context.Context) (err error) {
			users, err = db.Table("users").Count(ctx)
			return err
		},
		func(ctx context.Context) (err error) {
			orders, err = db.Table("orders").Count(ctx)
			return err
		},
	)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(map[string]int{"users": users, "orders": orders})
}
```

请将每个函数自身的 `ctx` 传递给它所执行的工作，而不是传入 `r`。当其中一个函数失败时，`Run` 会返回该函数的错误，其他函数的上下文（Context）也会以该错误作为原因而终止，从而使仍在执行中的查询或 HTTP 请求提前停止，避免继续做无人读取的无用功。

当你有两个各自返回一个值的函数时，`task.Both` 会并发运行它们并直接返回这两个值，而无需在外部声明变量：

```go
users, orders, err := task.Both(r,
	func(ctx context.Context) (int, error) { return db.Table("users").Count(ctx) },
	func(ctx context.Context) (int, error) { return db.Table("orders").Count(ctx) },
)
```

当任务集合是动态决定的（例如在循环中或条件分支内），可以使用 `task.NewGroup` 创建一个任务组，用 `g.Go` 启动每个函数，并用 `g.Wait` 等待它们全部完成：

```go
g := task.NewGroup(r)
g.Go(func(ctx context.Context) error { return syncContacts(ctx) })
if includeBilling {
	g.Go(func(ctx context.Context) error { return syncInvoices(ctx) })
}
if err := g.Wait(); err != nil {
	return web.Fail(err)
}
```

<a id="taking-the-first-result" name="taking-the-first-result"></a>
### 获取首个结果

有时两个服务都可以回答同一个问题，而你只需要最先返回结果的那一个。要让多个函数竞速执行并在其中一个完成后立即继续，可以将它们传给 `task.First`，它会返回最先返回的那个函数的结果。例如，下面这个处理器会同时查询两个汇率服务提供商，并采用最先响应的结果进行回复：

```go
package rates

import (
	"context"

	"go.laravel.com/httpclient"
	"go.laravel.com/task"
	"go.laravel.com/web"
)

func Latest(r *web.Request) *web.Response {
	res, err := task.First(r,
		func(ctx context.Context) (*httpclient.Response, error) {
			return httpclient.Get(ctx, "https://rates.example.com/latest")
		},
		func(ctx context.Context) (*httpclient.Response, error) {
			return httpclient.Get(ctx, "https://backup-rates.example.com/latest")
		},
	)
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(res.Text())
}
```

最先返回的函数胜出，即使它返回的是一个错误。一旦某个函数胜出，`First` 就会终止其他函数的上下文（Context）并立即返回，而不会等待它们完成，因此其余请求会被取消，结果也会被丢弃。查询和 HTTP 请求会在其上下文（Context）结束时停止，但你自己编写的函数也应当检查自身的 `ctx`，以免在竞速失败后仍然继续运行。

<a id="limiting-how-many-run-at-once" name="limiting-how-many-run-at-once"></a>
### 限制同时运行的数量

有时你需要获取一组数据，例如用户所属每个组织的资料，而你调用的 API 会限制同时发送的请求数量。`task.Map` 会为列表中的每一项调用一次函数，同时运行的调用数最多不超过你指定的并发上限，并按照输入项的顺序返回结果。例如，下面这个处理器会以每次最多五个并发的限制获取每个组织的资料：

```go
package organizations

import (
	"context"

	"go.laravel.com/httpclient"
	"go.laravel.com/task"
	"go.laravel.com/web"
)

func Index(r *web.Request) *web.Response {
	orgs := []string{"laravel", "golang", "kubernetes"}

	responses, err := task.Map(
		r,
		orgs,
		5,
		func(ctx context.Context, org string) (*httpclient.Response, error) {
			return httpclient.URLParameters("org", org).Get(ctx, "https://api.github.com/orgs/{org}")
		},
	)
	if err != nil {
		return web.Fail(err)
	}

	profiles := make([]map[string]any, len(responses))
	for i, res := range responses {
		profile, err := res.JSON[map[string]any]()
		if err != nil {
			return web.Fail(err)
		}
		profiles[i] = profile
	}

	return web.JSON(profiles)
}
```

无论哪个请求最先完成，`responses[0]` 始终是 `laravel` 对应的响应。当其中一次调用失败时，`Map` 会像 `task.Run` 一样返回该次调用的错误，不再启动新的调用，并终止仍在运行中的调用的上下文（Context）。

当工作不需要生成结果切片时（例如向一组收件人发送通知），请改用 `task.Each`：

```go
err := task.Each(r, emails, 5, func(ctx context.Context, email string) error {
	return mail.Send(ctx, email, welcome)
})
```

<a id="time-limits-and-pauses" name="time-limits-and-pauses"></a>
## 时间限制与暂停

外部请求会一直等待远程服务响应，如果远程服务卡死，就会长期占用你的处理器。要强制设定截止时间，可以向 `task.Timeout` 传入一个时间限制和一个函数。该函数的上下文（Context）会在到达时限时结束，若函数在此之前完成，`Timeout` 返回函数的结果；若超时时间先到，则返回 `*task.TimeoutError`：

```go
package rates

import (
	"context"
	"time"

	"go.laravel.com/httpclient"
	"go.laravel.com/task"
	"go.laravel.com/web"
)

func Latest(r *web.Request) *web.Response {
	res, err := task.Timeout(r, 3*time.Second, func(ctx context.Context) (*httpclient.Response, error) {
		return httpclient.Get(ctx, "https://rates.example.com/latest")
	})
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(res.Text())
}
```

即使函数忽略了其上下文（Context），`Timeout` 也会在时限一到时立即返回；而以 `*task.TimeoutError` 失败的处理器会响应 `504 Gateway Timeout`。当该工作有兜底方案时，可以使用 `errors.AsType` 检查错误并改用备用数据，例如你上一次存入[缓存](/go/docs/0.x/cache)中的汇率：

```go
func Latest(r *web.Request) *web.Response {
	res, err := task.Timeout(r, 3*time.Second, func(ctx context.Context) (*httpclient.Response, error) {
		return httpclient.Get(ctx, "https://rates.example.com/latest")
	})
	if _, ok := errors.AsType[*task.TimeoutError](err); ok {
		rates, _, err := cache.Get[string](r, "rates")
		if err != nil {
			return web.Fail(err)
		}

		return web.Text(rates)
	}
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(res.Text())
}
```

需要暂停执行时（例如在调用有频率限制的 API 之间做间隔），请使用 `task.Sleep`。与 `time.Sleep` 不同，当其上下文（Context）结束时（例如访客离开或服务器关闭），它会提前返回错误，这样长时间的暂停就不会让无人再需要的工作继续挂着运行：

```go
if err := task.Sleep(ctx, 500*time.Millisecond); err != nil {
	return err
}
```

<a id="background-work" name="background-work"></a>
## 后台工作

当用户不需要等待某些工作完成时，可以使用 `r.Background` 来启动它。该工作会立即在独立的 goroutine 中启动，同时你的处理器可以继续返回响应。例如，下面这个处理器会将订单标记为已发货，并在后台通知 Webhook：

```go
package orders

import (
	"context"

	"go.laravel.com/httpclient"
	"go.laravel.com/web"
)

func Ship(r *web.Request) *web.Response {
	id, err := r.PathInt("order")
	if err != nil {
		return web.Fail(err)
	}

	// Mark the order as shipped...

	r.Background(func(ctx context.Context) error {
		_, err := httpclient.JSON(map[string]int64{"order_id": id}).
			EnsureSuccessful().
			Post(ctx, "https://example.com/webhooks/shipped")

		return err
	})

	return web.Back()
}
```

后台工作的上下文（Context）携带了应用实例，但不会继承请求的取消信号或事务，因此在响应发送后该工作仍会继续执行。请在启动后台工作之前先从请求中读取它所需的数据（例如上面的订单 ID），因为处理器一旦返回，请求体和上传的文件就会失效。Laravel 会像报告处理器异常那样[报告](/go/docs/0.x/errors#reporting-errors)后台工作的错误或 panic。如果在事务内部调用，后台工作会等到事务提交后才启动，因此 Webhook 绝不会收到已被回滚的订单通知。

在优雅停机（graceful shutdown）期间，服务器会等待正在进行的后台工作完成，最长等待 `SERVER_SHUTDOWN_TIMEOUT`。命令和任务可以通过将其 `ctx` 传给 `laravel.Background` 来启动后台工作，而命令在进程退出前会等待其后台工作完成。欲了解更多信息，请参阅控制台文档中关于[后台工作](/go/docs/0.x/console#background-work)的章节。

> [!WARNING]
> 后台工作不能替代[队列](/go/docs/0.x/queues)。当它失败时没有任何重试机制，且进程崩溃会丢失尚未完成的工作。对于必须成功执行的工作（例如银行卡扣款或发送收据），请改为派发队列任务。

<a id="starting-a-task" name="starting-a-task"></a>
## 启动任务

有时你可能想先启动一项工作，趁这段时间处理其他事情，随后在同一处理器中再收集该工作的结果。`task.Go` 会在独立的 goroutine 中启动一个函数并立即返回一个 `*task.Task`，而该任务的 `Wait` 方法会等待函数完成并返回其结果。像 `db.Table("orders").Count` 这样的方法值本身就是一个接收上下文（Context）的函数，因此你可以直接将其传入：

```go
package dashboard

import (
	"go.laravel.com/db"
	"go.laravel.com/task"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	orders := task.Go(r, db.Table("orders").Count)

	users, err := db.Table("users").Count(r)
	if err != nil {
		return web.Fail(err)
	}

	orderCount, err := orders.Wait()
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(map[string]int{"users": users, "orders": orderCount})
}
```

`Wait` 会返回该函数的错误，或者将其中的 panic 作为错误返回。Laravel 不会自动报告任务的错误，因此请从处理器中将其返回，或者自行[报告](/go/docs/0.x/errors#reporting-errors)它。

该函数的上下文（Context）会在请求结束时随之结束。如果你从未调用 `Wait`，函数依然会运行，但服务器在关闭时不会等待它。对于需要优雅停机等待的工作，请使用[后台工作](#background-work)。

<a id="tasks-in-a-transaction" name="tasks-in-a-transaction"></a>
## 事务中的任务

在事务内部（例如在 `db.Transaction` 中，或在使用 [`RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database) 的测试中），你传给 `task` 包的函数仍然会同时运行，且它们的查询也会在该事务中执行。一个事务一次只能执行一条查询，因此这些函数的查询会在同一个连接上轮流执行，而它们的其他工作（例如 HTTP 请求）则会同时运行。这意味着使用 `task.Run` 加载数据的处理器在测试环境与生产环境中的行为完全一致。若要在事务内部运行你自己的 goroutine，请参阅数据库文档中关于[事务中的并发工作](/go/docs/0.x/database#concurrent-work-in-a-transaction)的章节。

<a id="ticks" name="ticks"></a>
## 定时滴答（Ticks）

有时应用的每个进程都会在内存中保留一些状态，例如在内存中缓冲浏览量并在每隔几秒时批量写入数据库，而不是在每次请求时都直接写入。Tick 会在每个运行中的服务器进程和每个[队列工作进程](/go/docs/0.x/queues#running-the-worker)内按固定时间间隔运行一个函数。你可以在 `bootstrap/app.go` 的 `Options.Ticks` 中列出你的 Tick：

```go
func Options() laravel.Options {
	return laravel.Options{
		// ...
		Ticks: []laravel.Tick{
			{
				Name:          "flush-view-counts",
				Every:         10 * time.Second,
				When:          func(host laravel.Host) bool { return host.IsServer() },
				Run:           flushViewCounts,
				RunOnShutdown: true,
			},
		},
	}
}

func flushViewCounts(ctx context.Context) error {
	return services.From(ctx).ViewCounts.Flush(ctx)
}
```

这里的 `ViewCounts` 代表你自己编写的用于在内存中缓冲计数的服务。Tick 的 `Run` 函数会接收一个携带应用实例的上下文（Context），因此你的服务、配置、查询和日志在其中都能像在处理器中一样正常工作。Laravel 会像报告处理器那样[报告](/go/docs/0.x/errors#reporting-errors) Tick 的错误或 panic，而下一次 Tick 仍会照常运行。[扩展包](/go/docs/0.x/packages)则可以在其 `Register` 方法中使用 `app.Ticks` 添加 Tick。

时间间隔从上一次 Tick 结束时开始计算，因此各次 Tick 绝不会重叠。你可以使用以下字段配置 Tick：

| 字段 | 作用 |
| --- | --- |
| `Name` | 在日志行和[测试](#testing-ticks)中为该 Tick 命名。每个 Tick 都需要有自己独立的名称。 |
| `Immediately` | 在进程启动后立即运行第一次 Tick，而不是等待一个时间间隔后再运行。 |
| `Jitter` | 在时间间隔的基础上随机增加或减少最多该时长的等待，避免同时启动的进程步调完全一致地触发 Tick。该值必须小于 `Every`。 |
| `RunOnShutdown` | 在进程停止时，待正在进行的请求、任务和后台工作全部完成后最后运行一次该 Tick，以免它们缓冲的数据丢失。 |
| `When` | 仅在函数返回 `true` 的[主机](#choosing-where-ticks-run)中运行该 Tick。 |

Tick 会在 `serve`、每个[队列工作进程](/go/docs/0.x/queues#running-the-worker)（`queue:work`）以及实现了 `WithTicks() bool` 的[长生命周期控制台命令](/go/docs/0.x/console#long-running-commands)中运行。其他命令、调度器以及测试不会自动运行 Tick。

> [!NOTE]
> 每个匹配的进程都会独立运行每一个 Tick。对于应在所有服务器上仅运行一次、或在每天特定时间执行的工作，请改用[调度器](/go/docs/0.x/scheduling)。
<a id="choosing-where-ticks-run" name="choosing-where-ticks-run"></a>
### 选择 tick 的运行位置

有些 tick 仅适用于某一种进程。例如，如果只有 HTTP 请求会递增缓冲的浏览量计数，那么队列工作进程就没有需要刷新的内容。你可以在 tick 上设置 `When` 来检查当前的 `laravel.Host`，并在该 tick 应当运行时返回 `true`（Laravel 会在每次 tick 执行前调用 `When`，因此你也可以在其中检查配置值）：

```go
Ticks: []laravel.Tick{
	{
		Name:  "flush-view-counts",
		Every: 10 * time.Second,
		When:  func(host laravel.Host) bool { return host.IsServer() },
		Run:   flushViewCounts,
	},
	{
		Name:  "flush-job-metrics",
		Every: 10 * time.Second,
		When:  func(host laravel.Host) bool { return host.IsWorker() },
		Run:   flushJobMetrics,
	},
	{
		Name:  "flush-priority-metrics",
		Every: 10 * time.Second,
		When: func(host laravel.Host) bool {
			return host.IsWorker() && slices.Contains(host.Queues, "high")
		},
		Run: flushPriorityMetrics,
	},
}
```

`host.IsServer()` 匹配 HTTP 服务器，`host.IsWorker()` 匹配 `queue:work`（包含 `host.Connection` 和 `host.Queues`），`host.IsCommand()` 匹配启用了 tick 的[长时运行命令](/go/docs/0.x/console#long-running-commands)（包含 `host.Command`）。

你也可以在应用中的任意位置（例如在任务或服务内部）通过调用 `laravel.CurrentHost(ctx)` 来检查当前宿主进程。在一次性控制台命令和测试中，该方法会返回 `false`：

```go
if host, ok := laravel.CurrentHost(ctx); ok && host.IsWorker() {
	// Running in a queue worker...
}
```

<a id="testing-ticks" name="testing-ticks"></a>
### 测试 tick

测试不会按定时器自动运行 tick。要在测试中运行 tick，请传入该 tick 的名称来调用客户端的 `Tick` 方法，然后对其执行结果进行断言。配合 [`RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database) 使用时，该 tick 的查询会在客户端的事务中运行：

```go
func TestFlushingSavesViewCounts(t *testing.T) {
	client := tests.New(t)

	if err := client.Tick("flush-view-counts"); err != nil {
		t.Fatal(err)
	}

	// Assert on what the tick saved...
}
```
