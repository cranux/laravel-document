# 上下文（Context）

- [简介](#introduction)
    - [上下文的来源](#where-each-context-comes-from)
- [向上下文添加内容](#adding-to-the-context)
    - [隐藏值](#hidden-values)
    - [添加自定义值](#adding-values-of-your-own)
- [使用 Once 进行记忆化](#memoizing-with-once)
    - [带键的值](#keyed-values)
- [当请求结束时](#when-a-request-ends)
- [在响应后执行任务](#running-work-after-the-response)
- [后台任务](#background-work)

<a id="introduction" name="introduction"></a>
## 简介

应用处理的每个请求和控制台命令都在各自的上下文（Context）中运行，这是一个标准的 Go `context.Context`，其中保存了你的应用以及属于该请求或命令的值。在处理器中，请求 `r` 就是该上下文。

在应用的深层逻辑中，函数经常需要获取配置值、路由 URL 或服务。与其将应用实例一层层传递给每个可能需要它的函数，不如将 `ctx context.Context` 作为函数的第一个参数。Laravel 的函数（例如 `config.From`、`urls.Route` 和 `services.From`）会从该上下文中读取所需内容。

例如，`models/user.go` 中 `User` 模型上的方法无需将应用作为参数，即可构建用户的个人资料 URL：

```go
package models

import (
	"context"

	"go.laravel.com/urls"
)

func (u *User) ProfileURL(ctx context.Context) (string, error) {
	return urls.Route(ctx, "users.show", "user", u.ID)
}
```

处理器会调用 `user.ProfileURL(r)`，而在请求之外运行的代码则会传入它接收到的 `ctx`。由于 `r` 与 `r.Context()` 返回的是同一个上下文，你也可以将 `r` 传递给任何其他接收上下文的 Go 库，例如 HTTP 客户端。

<a id="where-each-context-comes-from" name="where-each-context-comes-from"></a>
### 上下文的来源

无论在何处运行你的代码，Laravel 都会向代码传递一个携带应用的上下文。处理器和[中间件](/go/docs/0.x/middleware)会接收请求 `r`。每个[队列任务](/go/docs/0.x/queues)、[监听器](/go/docs/0.x/events)、[命令](/go/docs/0.x/console)以及[计划任务](/go/docs/0.x/scheduling)也各自接收一个 `ctx`，你的[测试](/go/docs/0.x/testing#calling-your-code-directly)同样如此，通过 `client.Context()` 获取。任务、命令或计划任务没有已登录的用户，因此请通过[模型字段](/go/docs/0.x/queues#models-in-jobs)将任务所代表的用户传递给任务。

请将你自己的函数参数声明为 `context.Context`，而不是 `*web.Request`。接收 `*web.Request` 的函数只能在请求期间运行，而接收上下文的函数还可以从任务、命令或测试中运行。与请求相关的其他所有信息（例如输入、会话和路由）都保留在请求本身上，因此请在处理器中读取所需的值，再将它们作为参数传递下去。

如果你传入了一个未携带应用的上下文（例如 `context.Background()` 或 `t.Context()`），Laravel 的函数会触发 panic，并在消息中指明该函数名称以及应改传哪个上下文：

```text
urls.Route needs the application's context, but ctx doesn't carry it: pass the request, the ctx that your job, listener, or command received, or client.Context() in a test, not context.Background() or t.Context()
```

在持有应用实例但运行于上述所有场景之外的代码中（例如你自己的 `main` 函数），`app.Context(ctx)` 会返回一个携带该应用的上下文。

<a id="adding-to-the-context" name="adding-to-the-context"></a>
## 向上下文添加内容

在查看日志时，你通常希望知道某一行日志来自哪个租户或用户。`log` 包会将这类值添加到上下文中，你使用该上下文记录的每一行日志都会携带这些值，从而让你能够找到某个租户的请求所记录的所有日志。[中间件](/go/docs/0.x/middleware)非常适合用来添加这些值：

```go
package tenants

import (
	"strings"

	"go.laravel.com/log"
	"go.laravel.com/web"
)

func Identify(r *web.Request, next web.Next) *web.Response {
	// acme.example.com is the acme tenant...
	tenant, _, _ := strings.Cut(r.Host, ".")

	return next(r.WithContext(log.With(r, "tenant", tenant)))
}
```

与 `context.WithValue` 一样，`log.With` 会返回一个新的上下文，而不是修改你传入的上下文，因此 `Identify` 中间件通过 `r.WithContext` 将请求继续传递下去。再次添加相同的键会替换其值。请使用 `slog` 的上下文函数之一（例如 `slog.InfoContext`）来记录日志，这样该行日志就会携带这些日志值，以及 Laravel 为你添加的[请求 ID](/go/docs/0.x/logging#request-ids)：

```go
slog.InfoContext(ctx, "Order placed.", "order", order.ID)
```

在请求后续阶段运行的任何代码都可以使用 `log.Value` 读回该值，它还会报告上下文是否携带该键。你也可以使用 `log.Without` 移除某个键，它同样会返回一个新的上下文：

```go
if tenant, ok := log.Value(ctx, "tenant"); ok {
	slog.InfoContext(ctx, "Tenant found.", "slug", tenant.String())
}
```

[队列任务](/go/docs/0.x/queues)在启动时会带有分发它的上下文中的日志值，因此任务的日志行也会携带与请求相同的租户信息。当请求报告服务器错误时，该报告同样会携带这些日志值，你的[报告钩子](/go/docs/0.x/errors#reporting-errors)可以通过 `log.Attrs(r)` 读取它们，例如用于在错误追踪系统中为错误打上标签。若想了解日志值在日志文件中的呈现形式，请参阅日志指南中关于[添加上下文](/go/docs/0.x/logging#adding-context)的章节。

<a id="hidden-values" name="hidden-values"></a>
### 隐藏值

有时，队列任务需要一个不应出现在日志中的值，例如正在模拟其他用户操作的管理员 ID。你可以使用 `log.WithHidden` 添加该值，该上下文分发的任务会携带它，但日志行中不会显示它。使用 `log.Hidden` 读回该值（它会按你指定的类型返回），并使用 `log.WithoutHidden` 将其移除：

```go
ctx = log.WithHidden(ctx, "impersonator", admin.ID)

impersonator, ok := log.Hidden[int64](ctx, "impersonator")
```

任务会以 JSON 形式接收隐藏值，因此请指定一个可由该值的 JSON 解码得到的类型，例如用 `int64` 表示 ID。

<a id="adding-values-of-your-own" name="adding-values-of-your-own"></a>
### 添加自定义值

对于只有同一请求中的代码才需要的值（例如子域名所指代的团队），请改用 `context.WithValue` 将其添加到上下文中。将上下文键设为单个包私有，并在该包中提供一个读取该值的函数，这样其他包就无法覆盖该值或以错误的类型读取它。例如，下面这个 `teams` 包在其 `Resolve` 中间件中加载团队信息，并通过 `FromContext` 返回它：

```go
package teams

import (
	"context"

	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

type contextKey struct{}

func Resolve(r *web.Request, next web.Next) *web.Response {
	team, err := model.Query[models.Team]().
		WhereEq("slug", r.PathValue("team")).
		First(r)
	if err != nil {
		return web.Fail(err)
	}

	ctx := context.WithValue(r.Context(), contextKey{}, team)

	return next(r.WithContext(ctx))
}

func FromContext(ctx context.Context) (models.Team, bool) {
	team, ok := ctx.Value(contextKey{}).(models.Team)

	return team, ok
}
```

位于 `Resolve` 中间件之后的处理器会调用 `teams.FromContext(r)`，处理器将上下文传递到的任何函数也可以这样调用。请仅将上下文用于描述整个请求的值，例如团队信息。当只有一个函数需要某个值时，请将该值作为参数传递，因为函数签名无法体现函数从上下文中读取了什么。

<a id="memoizing-with-once" name="memoizing-with-once"></a>
## 使用 Once 进行记忆化

有时，一个请求中的多个部分需要同一个值，例如处理器和共享的 Inertia 属性都要显示的用户总数。与其查询两次，不如使用 `laravel.Once` 包装加载该值的函数。该函数在每个请求中只会运行一次，同一请求中的后续调用都会直接获取第一次调用的结果。请将包装后的函数声明为包级变量，例如放在 `models/user.go` 中你的 `User` 模型旁边：

```go
package models

import (
	"context"

	laravel "go.laravel.com"
	"go.laravel.com/model"
)

var UserCount = laravel.Once(func(ctx context.Context) (int, error) {
	return model.Query[User]().Count(ctx)
})
```

处理器会调用 `models.UserCount(r)`。即使多个 goroutine 同时请求，该函数也只会运行一次。结果仅针对当前请求记忆，因此下一个请求会重新运行该函数；每次任务重试、每条命令以及计划任务的每次运行都会各自记忆自己的结果。`Once` 会像记住其他结果一样记住错误，因此失败的查询直到下一次请求才会重新运行。发生 panic 或因上下文结束而失败的调用不会被记住。

每个调用方得到的都是同一个结果，因此当函数返回指针、切片或 map 时，所有调用方会共享它所指向的内容。不要在某个调用方中直接修改该值，或者在修改前先对其进行复制。

<a id="keyed-values" name="keyed-values"></a>
### 带键的值

当函数接收参数（例如用户 ID）时，请使用 `laravel.OnceFor`，它会为每个参数分别记住各自的结果。在一次请求中调用两次 `models.FindUser(r, 1)` 只会查询一次数据库，而 `models.FindUser(r, 2)` 则会执行自己的查询并记住自己的结果：

```go
var FindUser = laravel.OnceFor(func(ctx context.Context, id int64) (User, error) {
	return model.Find[User](ctx, id)
})
```

该参数必须是 Go 可以使用 `==` 进行比较的值，例如 `int64` 类型的 ID 或 `string`。例如，应传入 `user.ID`，而不是整个 `User`。

<a id="when-a-request-ends" name="when-a-request-ends"></a>
## 当请求结束时

请求的上下文还携带了另一项信息：是否仍有人需要该请求的处理工作。当访客离开（例如关闭页面）、路由的[超时时间](/go/docs/0.x/routing#timeouts)已到、服务器正在[关闭](/go/docs/0.x/lifecycle#shutting-down)且请求在截止时间时仍在运行，以及在 Laravel 发送完响应之后，Laravel 都会取消该上下文。对于超时或关闭的情况，Laravel 会向访客返回 `503` 响应。

Go 无法从外部中止正在运行的函数，因此取消上下文并不会直接结束你的处理器，而是会终止那些监听该上下文的工作。接收了 `r` 的查询会在片刻之内返回错误，你的处理器随后因该错误而失败，而 Laravel 在响应时不会上报该错误，因为处理器本身并没有出错。因此，只要处理器将 `r` 传递给每一个查询和 HTTP 调用，就无需编写其他代码来处理超时和关闭。

只进行计算而无需等待查询或调用的循环，永远不会感知到上下文的取消。如果该循环运行时间较长，请在每次迭代时自行检查上下文：

```go
for _, row := range rows {
	if err := r.Err(); err != nil {
		return web.Fail(err)
	}

	total += score(row)
}
```

<a id="running-work-after-the-response" name="running-work-after-the-response"></a>
## 在响应后执行任务

有些清理工作不应该让访客等待，例如删除下载响应所发送的临时文件。使用 `r.OnFinish` 注册此类清理工作，无论请求成功还是失败，Laravel 都会在响应发送完成后运行它：

```go
package reports

import (
	"os"

	"go.laravel.com/web"
)

func Download(r *web.Request) *web.Response {
	path, err := build(r, r.PathValue("report"))
	if err != nil {
		return web.Fail(err)
	}

	r.OnFinish(func() { os.Remove(path) })

	return web.Download(path, "report.pdf")
}
```

这里的 `build` 代表你自己编写的用于生成报告并返回其路径的函数。当你的 `OnFinish` 函数运行时，请求的上下文已经结束，且在它们返回之前连接会一直处于占用状态，因此请仅在 `OnFinish` 中执行像这样的快速清理操作，并将任何较慢的操作作为[后台任务](#background-work)运行。
<a id="background-work" name="background-work"></a>
## 后台工作

你用 `go` 启动的 goroutine 只会获得你传递给它的上下文。如果你传入 `r`，一旦响应发送出去，该 goroutine 中的查询就会失败，因为此时请求的上下文已经结束，而且 goroutine 中的 panic 会导致整个应用程序终止。要执行不需要阻塞响应的工作（例如向 webhook 通知订单已发货），请改用 `r.Background` 来启动它，这样处理器无需等待它完成即可返回：

```go
package orders

import (
	"context"

	"go.laravel.com/web"

	"app/store"
	"app/webhooks"
)

func Ship(r *web.Request) *web.Response {
	order, err := store.ShipOrder(r, r.PathValue("order"))
	if err != nil {
		return web.Fail(err)
	}

	r.Background(func(ctx context.Context) error {
		return webhooks.OrderShipped(ctx, order.ID)
	})

	return web.Back()
}
```

这里的 `app/store` 和 `app/webhooks` 代表你自己的代码。该工作的 `ctx` 携带应用实例以及你[添加](#adding-to-the-context)的值，并共享请求的 `Once` 结果，但它不会在响应发送时结束，因此请将该 `ctx` 传递给工作逻辑，而不是 `r`。如果你在[事务](/go/docs/0.x/database#transactions)内启动该工作，它会在事务提交后开始执行，而回滚则会将其丢弃。请在启动工作之前先从请求中读取它需要的数据（就像这里的处理器先加载 `order` 一样），因为一旦处理器返回，Laravel 就会关闭请求体并移除上传的文件。

当该工作返回错误或发生 panic 时，Laravel 会像报告处理器错误那样[报告](/go/docs/0.x/errors#reporting-errors)它。当服务器[关闭](/go/docs/0.x/lifecycle#shutting-down)时，它会等待后台工作完成，最长等待 `SERVER_SHUTDOWN_TIMEOUT`。在测试中，请求只有在其启动的后台工作完成后才会返回，这样你的断言就能看到该工作所产生的结果。

拥有 `ctx` 而非请求对象的代码——例如[命令](/go/docs/0.x/console#background-work)、任务或计划任务——可以使用 `laravel.Background` 启动后台工作。命令在进程退出前会等待其启动的后台工作完成：

```go
laravel.Background(ctx, func(ctx context.Context) error {
	return webhooks.PostPublished(ctx, post.ID)
})
```

如果你需要在同一个处理器中稍后使用该工作的结果，或想同时运行多个操作，请参阅[并发与任务指南](/go/docs/0.x/tasks)。

> [!WARNING]
> 后台工作并非[队列](/go/docs/0.x/queues)。没有任何机制会重试它，而且发生崩溃或部署耗时长于关闭超时时间时都会丢失它。对于必须执行的工作（例如银行卡扣款或发送收据），请改为派发队列任务。
