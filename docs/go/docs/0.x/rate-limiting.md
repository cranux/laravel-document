# 限流

- [简介](#introduction)
    - [缓存配置](#cache-configuration)
- [路由限流](#throttling-routes)
    - [请求计数方式](#how-requests-are-counted)
    - [多重限制](#several-limits)
    - [所有客户端共享同一限制](#one-limit-for-every-client)
    - [为每个请求选择限制](#choosing-a-limit-for-each-request)
    - [响应](#responses)
- [限制自定义代码](#limiting-your-own-code)
    - [仅计算部分尝试](#counting-only-some-attempts)
    - [在请求之外使用](#outside-a-request)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

限流（Rate Limiting）允许你限制某个操作在给定时间窗口内发生的频率。例如，你可以允许每个用户每分钟发送 60 条消息。一旦用户超过该限制，Laravel 就会以 `429 Too Many Requests` 响应拒绝其后续请求。

限流还有助于保护应用免受暴力登录尝试的攻击，防止高并发 API 客户端拖慢其他用户的访问速度，并使后台任务保持在所调用第三方 API 的配额范围内。

<a id="cache-configuration" name="cache-configuration"></a>
### 缓存配置

Laravel 在应用的默认[缓存存储](/go/docs/0.x/cache)中跟踪限流尝试次数。`memory`、`database` 和 `redis` 存储均支持限流。由于 `memory` 存储仅限于单个进程本地使用，并在进程重启时重置，因此请仅将其用于本地开发和测试。在生产环境中，请使用 `database` 或 `redis` 存储，以确保限流计数在部署后依然保留，并且所有应用服务器都能共享这些计数。`discard` 存储不会保留任何计数，因此在使用 `discard` 存储时，Laravel 不会进行任何限流。

<a id="throttling-routes" name="throttling-routes"></a>
## 路由限流

要限制客户端调用路由的频率，请在路由文件中附加来自 `middleware` 包的限流中间件。例如，下面的路由允许每个客户端每分钟最多发送 60 条消息：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/middleware"
	"go.laravel.com/routing"

	"app/handlers/messages"
)

func API(route *routing.Router, cfg *config.Config) {
	route.Post("/messages", messages.Store).
		Middleware(middleware.ThrottlePerMinute(60))
}
```

除了 `middleware.ThrottlePerMinute`，你还可以使用 `middleware.ThrottlePerSecond`、`middleware.ThrottlePerHour`、`middleware.ThrottlePerDay`，或者使用带自定义时间跨度的 `middleware.ThrottlePer`，例如 `middleware.ThrottlePer(100, 5*time.Minute)`。它们都会返回一个 `middleware.Throttle` 值，你可以通过链式方法进一步配置它。

限制并不会在时间窗口结束时一次性全部重置。相反，Laravel 使用[令牌桶](https://en.wikipedia.org/wiki/Token_bucket)算法：客户端可以在短时间内突发耗尽全部配额，随后随时间推移稳定恢复可用的尝试次数。在每分钟 60 次请求的限制下，若客户端在几秒钟内连续发送了 60 次请求，大约 1 秒后即可发送下一次请求，之后每秒恢复 1 次请求。

由于 `Throttle` 是普通的[中间件](/go/docs/0.x/middleware)，你也可以将其附加到路由组和中间件组。要对 API 中的所有路由进行限流，可在 `bootstrap/app.go` 中向 `api` 中间件组追加一个限流中间件：

```go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.API.Append(middleware.ThrottlePerMinute(60))
},
```

具有相同限制的路由会共享每个客户端的计数。例如，客户端向上面的 `/messages` 发送 60 次请求后，也会用完所有其他同样限制为每分钟 60 次的路由的请求配额。要为某个路由提供独立计数，请链式调用 `WithBucket` 并传入一个桶（bucket）名称：

```go
route.Post("/uploads", uploads.Store).
	Middleware(middleware.ThrottlePerMinute(60).WithBucket("uploads"))
```

如果某个路由位于多个各自配有限流中间件的路由组内，每个限流中间件都会对该请求进行计数。要将某个组的限流从特定路由上排除（例如监控服务轮询的健康检查路由），请在该路由上调用 [`Without`](/go/docs/0.x/middleware#excluding-middleware)：

```go
route.Get("/status", status.Show).Without(middleware.Throttle{})
```

<a id="how-requests-are-counted" name="how-requests-are-counted"></a>
### 请求计数方式

限流中间件会为每个客户端分别维护计数。对于已登录用户，Laravel 会按用户 ID 计数，因此该用户在所有设备和 IP 地址上的请求都会共享同一个限制。对于访客，Laravel 会按你的[可信代理](/go/docs/0.x/middleware#trusting-proxies)所报告的 IP 地址进行计数。

Laravel 会从会话（session）或[请求守卫](/go/docs/0.x/authentication#stateless-authentication)（例如读取 API 令牌的 `apitokens.User` 守卫）中查找已登录用户。由于请求守卫会在 `auth.Via` 中完成用户登录，请将限流中间件放在 `auth.Via` 之后，以便限流中间件能够识别用户，而不是回退到按其 IP 地址计数：

```go
import "go.laravel.com/auth"

route.Middleware(auth.Via(apitokens.User), middleware.ThrottlePerMinute(60)).
	Get("/me", users.Me)
```

<a id="several-limits" name="several-limits"></a>
### 多重限制

有时单一的时间窗口并不足够。例如，某个导出路由可能允许每分钟突发 10 次导出，同时将每日总使用量限制为 100 次。可以通过链式调用 `WithLimits` 传入额外的 `rate.Limit` 值。只有当请求满足每一项限制时，才会到达处理器：

```go
route.Prefix("/exports").
	Middleware(middleware.ThrottlePerMinute(10).WithLimits(rate.PerDay(100))).
	Group(func(route *routing.Router) {
		// ...
	})
```

<a id="one-limit-for-every-client" name="one-limit-for-every-client"></a>
### 所有客户端共享同一限制

有些限制用于保护整个应用而非单个用户，例如对所有流量中每分钟的总注册量设定上限。链式调用 `Globally` 可让所有客户端共享同一计数，并通过 `WithBucket` 为该限流中间件指定一个桶名称，使其计数不会与其他全局限流发生冲突：

```go
route.Post("/signups", signups.Store).
	Middleware(middleware.ThrottlePerMinute(1000).WithBucket("signups").Globally())
```

<a id="choosing-a-limit-for-each-request" name="choosing-a-limit-for-each-request"></a>
### 为每个请求选择限制

当合适的限制取决于调用方时（例如付费套餐享有更高的 API 配额），可以编写一个[中间件](/go/docs/0.x/middleware#defining-middleware)，为每个请求构建一个 `Throttle` 并调用其 `Handle` 方法。

例如，假设每个 `models.User` 都属于一个 `models.Team`，且该团队的套餐设置了 `APIRequestsPerMinute`。下面的中间件通过链式调用 `WithKey`，让已登录用户所在团队的所有成员共享同一计数，同时为访客设置按 IP 地址计数的较低限制：

```go
package teams

import (
	"fmt"

	"go.laravel.com/auth"
	"go.laravel.com/middleware"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

// ThrottleAPI limits each team's API requests to its plan's limit.
type ThrottleAPI struct{}

func (ThrottleAPI) Handle(r *web.Request, next web.Next) *web.Response {
	if !auth.Check(r) {
		return middleware.ThrottlePerMinute(10).Handle(r, next)
	}

	user := r.User[models.User]()

	team, err := model.Find[models.Team](r, user.TeamID)
	if err != nil {
		return web.Fail(err)
	}

	return middleware.ThrottlePerMinute(team.APIRequestsPerMinute).
		WithKey(fmt.Sprintf("team:%d", team.ID)).
		Handle(r, next)
}
```

`WithBucket` 用于命名正在计数的功能或路由组，而 `WithKey` 则用于指定计数所跟踪的主体（代替已登录用户或 IP 地址），`Globally` 则是让所有客户端共享同一计数。你可以将 `WithBucket` 和 `WithKey` 组合使用，从而在使用相同键（key）的情况下为每个功能保留独立的计数。此外，当团队套餐的限制发生变化时，桶还能延续该团队之前的使用量，因为带桶名称的限流中间件仅以桶名称标识其计数，而不包含具体的限制值。

然后在 `routes/web.go` 中将 `teams.ThrottleAPI` 附加到你的路由或路由组上：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/projects"
	"app/teams"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Prefix("/api").
		Middleware(teams.ThrottleAPI{}).
		Group(func(route *routing.Router) {
			route.Get("/projects", projects.Index)
			route.Post("/projects", projects.Store)
		})
}
```

<a id="responses" name="responses"></a>
### 响应

Laravel 会为限流路由的每个响应添加两个响应头，分别标明该路由的限制和客户端剩余的尝试次数：

```text
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 42
```

超过限制的请求永远不会到达你的处理器。相反，Laravel 会返回 `429 Too Many Requests` 响应以及一个 `Retry-After` 响应头，告知客户端在重试前应等待的秒数。

由于 `429` 响应源自 `*rate.TooManyAttemptsError` [错误](/go/docs/0.x/errors)，对于期望 JSON 的请求，Laravel 会渲染 JSON；否则会渲染错误页面。如果要渲染自定义响应（例如显示剩余等待时间的 Inertia 页面），请在 `bootstrap/app.go` 中 `Errors` 选项的 `Render` 函数里检查该错误。Laravel 仍会自动向你的响应中添加限流响应头：

```go
import (
	"errors"
	"math"

	"go.laravel.com/inertia"
	"go.laravel.com/rate"
	"go.laravel.com/web"
)

Errors: web.Errors{
	Render: func(r *web.Request, err error) *web.Response {
		tooMany, ok := errors.AsType[*rate.TooManyAttemptsError](err)
		if !ok || r.ExpectsJSON() {
			return nil
		}

		seconds := max(int(math.Ceil(tooMany.RetryAfter.Seconds())), 1)

		return inertia.Render("Errors/TooManyAttempts", inertia.Props{"seconds": seconds}).
			WithStatus(429)
	},
},
```

<a id="limiting-your-own-code" name="limiting-your-own-code"></a>
## 限制自定义代码

并非所有限流都适合应用于整个路由。你可能希望在更宽泛的处理器内部限制用户每分钟最多发送 5 条消息，或者限制后台任务对第三方 API 的调用频率。在这些场景下，可以直接调用 `rate` 包中的函数。每个函数的第一个参数都是上下文（Context），在处理器中即为请求本身；第二个参数是用于标识被限制对象的键字符串，例如 `messages:` 后跟用户 ID。

`rate.Attempt` 会记录一次尝试并检查其是否在限制范围内。如果允许该次尝试，它会返回剩余的 `rate.Quota`；如果触发限流，则会返回 `*rate.TooManyAttemptsError`。在处理器中，将该错误传递给 `web.Fail`，触发限流的调用就会获得与 `Throttle` 相同的 `429` 响应。下面这个位于需要已登录用户路由上的处理器，允许每位用户每分钟发送 5 条消息：

```go
package messages

import (
	"fmt"

	"go.laravel.com/rate"
	"go.laravel.com/web"

	"app/models"
)

func Store(r *web.Request) *web.Response {
	user := r.User[models.User]()

	if _, err := rate.Attempt(r, fmt.Sprintf("messages:%d", user.ID), rate.PerMinute(5)); err != nil {
		return web.Fail(err)
	}

	// Send the message...

	return web.Back()
}
```

要对同一操作强制执行多个时间窗口的限制（类似于路由中间件上的 `WithLimits`），只需在第一个限制之后传入额外的限制即可。只有当该次尝试满足每一项限制时才会被允许。请为每个限制指定不同的时间跨度，因为一个键（key）会为每个时间跨度分别维护一个计数：

```go
_, err := rate.Attempt(r, fmt.Sprintf("messages:%d", user.ID), rate.PerMinute(5), rate.PerDay(100))
```

<a id="counting-only-some-attempts" name="counting-only-some-attempts"></a>
### 仅计算部分尝试

有时只有失败的尝试才应该计入限制。例如，在登录表单上，你可能希望限制重复输入错误密码的行为，而不计算成功登录的次数。此时可以调用 `rate.Check` 在不计入尝试次数的情况下检查剩余配额，仅在尝试失败时调用 `rate.Hit`，并在成功时调用 `rate.Clear` 重置计数。

下面的登录处理器允许每个邮箱地址和 IP 地址每分钟有 5 次失败尝试，并在用户成功登录后清除计数：

```go
package sessions

import (
	"errors"
	"strings"

	"go.laravel.com/auth"
	"go.laravel.com/rate"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type Login struct {
	Email    string `json:"email"`
	Password string `json:"password"`
}

func (f *Login) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Email, rule.Required, rule.Email),
		rule.Field(&f.Password, rule.Required),
	)
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[Login]()
	if err != nil {
		return web.Fail(err)
	}

	limit := rate.PerMinute(5)

	key := "login:" + strings.ToLower(form.Email) + "|" + r.IP()

	if _, err := rate.Check(r, key, limit); err != nil {
		if tooMany, ok := errors.AsType[*rate.TooManyAttemptsError](err); ok {
			return web.Fail(tooMany.On(
				"email",
				"Too many login attempts. Please try again in :seconds seconds.",
			))
		}

		return web.Fail(err)
	}

	if err := auth.Attempt(r, form.Email, form.Password, false); err != nil {
		if _, failed := errors.AsType[*web.InputError](err); failed {
			if hitErr := rate.Hit(r, key, limit); hitErr != nil {
				return web.Fail(hitErr)
			}
		}

		return web.Fail(err)
	}

	if err := rate.Clear(r, key); err != nil {
		return web.Fail(err)
	}

	return auth.RedirectIntended("/dashboard")
}
```

在表单页面中，如果直接返回 `429` 页面，就会替换掉登录页并导致用户丢失已输入的内容。因此，该处理器调用了错误的 `On` 方法，将其转换为 `email` 字段上的验证错误。Laravel 会将用户重定向回表单并保留其输入，同时显示该错误消息，其中的 `:seconds` 会被替换为向上取整到整数秒的等待时间。

<a id="outside-a-request" name="outside-a-request"></a>
### 在请求之外使用

在[队列任务](/go/docs/0.x/queues)中，从 `Handle` 返回 `*rate.TooManyAttemptsError` 会将任务放回队列，直到限流允许其运行时再执行，而不是直接让任务失败。例如，无论有多少个工作进程在运行，下面这个任务都会始终遵守邮件服务商每秒 14 封的发送限制：

```go
package jobs

import (
	"context"
	"time"

	"go.laravel.com/queue"
	"go.laravel.com/rate"
)

type SendNewsletter struct {
	UserID int64
}

func (SendNewsletter) JobOptions() queue.Options {
	return queue.Options{RetryFor: time.Hour}
}

func (j SendNewsletter) Handle(ctx context.Context) error {
	if _, err := rate.Attempt(ctx, "newsletter", rate.PerSecond(14)); err != nil {
		return err
	}

	// Send the newsletter...

	return nil
}
```

由于被限流的任务在真正执行前可能会被释放回队列多次，请为任务设置 `RetryFor`，而不是固定的重试次数。如果下一次可用的尝试时间超过了任务的 `RetryFor` 时限，工作进程会立即以 `*rate.TooManyAttemptsError` 令任务失败，而不会继续等待。如果希望在允许释放回队列的同时限制真正的错误次数，请按照[限制错误次数](/go/docs/0.x/queues#limiting-errors)中的说明设置 `MaxErrors`。

如果你希望在任务触发限流时执行自定义行为（例如直接丢弃该封订阅邮件），请使用 `errors.AsType` 检查该错误，而不是直接返回它。返回 `nil` 即可在不发送任何内容的情况下结束该任务：

```go
_, err := rate.Attempt(ctx, "newsletter", rate.PerSecond(14))
if _, ok := errors.AsType[*rate.TooManyAttemptsError](err); ok {
	return nil
}
if err != nil {
	return err
}

// Send the newsletter...
```

<a id="testing" name="testing"></a>
## 测试

每个测试都会使用一个空的 `memory` 缓存来构建各自的应用实例，因此限流计数绝不会在测试之间泄漏。要验证限制是否会随时间推移而恢复，请使用[时间旅行](/go/docs/0.x/testing#time-travel)推进时间，而不是调用睡眠等待：

```go
package feature_test

import (
	"testing"
	"time"

	"app/tests"
)

func TestMessagesAreThrottled(t *testing.T) {
	client := tests.New(t)

	for range 60 {
		client.PostJSON("/api/messages", map[string]any{"body": "Hello"}).AssertOK()
	}

	client.PostJSON("/api/messages", map[string]any{"body": "Hello"}).
		AssertTooManyRequests().
		AssertHeader("X-RateLimit-Remaining", "0")

	client.Travel(2 * time.Minute)

	client.PostJSON("/api/messages", map[string]any{"body": "Hello"}).AssertOK()
}
```

测试请求默认来自 `192.0.2.1`。可以使用 `WithIP` 模拟多个访客客户端，或使用 `ActingAs` 测试按用户划分的限制：

```go
client.WithIP("203.0.113.7").PostJSON("/api/messages", map[string]any{"body": "Hello"}).AssertOK()

client.ActingAs(&user).PostJSON("/api/messages", map[string]any{"body": "Hello"}).AssertOK()
```
