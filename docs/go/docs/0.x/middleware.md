# 中间件

- [简介](#introduction)
- [定义中间件](#defining-middleware)
    - [中间件与响应](#middleware-and-responses)
- [注册中间件](#registering-middleware)
    - [全局中间件](#global-middleware)
    - [为路由分配中间件](#assigning-middleware-to-routes)
    - [中间件组](#middleware-groups)
    - [排除中间件](#excluding-middleware)
    - [执行顺序](#ordering)
- [带设置的中间件](#middleware-with-settings)
- [Laravel 的默认中间件](#laravels-default-middleware)
    - [自定义默认中间件](#customizing-the-defaults)
    - [信任代理](#trusting-proxies)
    - [信任主机](#trusting-hosts)
    - [安全响应头](#security-headers)
- [限流](#rate-limiting)
- [缓存响应头](#cache-headers)
- [标准中间件](#standard-middleware)

<a id="introduction" name="introduction"></a>
## 简介

中间件允许你检查并过滤进入应用程序的 HTTP 请求。例如，Laravel 内置了一个检查用户是否已登录的中间件。如果用户未登录，该中间件会将其重定向到应用程序的登录页面；如果用户已登录，该中间件则会放行请求，让其继续传递到你的处理器。

除了身份验证之外，你还可以编写自己的中间件来处理各种任务。例如，一个中间件可以检查用户是否拥有付费订阅，另一个中间件可以为每个响应添加响应头。Laravel 本身内置了多个中间件，例如启动会话以及保护表单免受跨站请求伪造（CSRF）攻击的中间件。你自己的中间件通常放在其所属功能的包中，例如用于检查订阅状态的中间件可以放在 `billing` 包中。

Laravel 还会限制每个请求体的最大大小以及每个请求的最长处理时间。这些限制是在路由上设置的，而不是通过中间件来设置。要了解更多信息，请查阅路由指南中关于[请求限制](/go/docs/0.x/routing#request-limits)和[超时](/go/docs/0.x/routing#timeouts)的章节。

<a id="defining-middleware" name="defining-middleware"></a>
## 定义中间件

中间件是一个带有 `Handle` 方法的类型。`Handle` 接收请求和 `next`（一个将请求传递给应用程序其余部分的函数），并返回响应。由于每个中间件都位于其所属功能的包中，因此使用它的路由读起来非常直观，例如 `billing.Subscribed{}`。例如，下面这个中间件会将没有订阅的用户发送到定价页面：

```go
package billing

import (
	"go.laravel.com/web"

	"app/models"
	"app/store"
)

// Subscribed sends users without an active subscription to the pricing page.
type Subscribed struct{}

func (Subscribed) Handle(r *web.Request, next web.Next) *web.Response {
	user := r.User[models.User]()

	subscribed, err := store.HasSubscription(r, user.ID)
	if err != nil {
		return web.Fail(err)
	}
	if !subscribed {
		return web.Redirect("/pricing")
	}

	return next(r)
}
```

如果用户没有订阅，中间件会返回重定向响应且绝不调用 `next`，因此处理器不会运行。如果查询失败，`web.Fail(err)` 会像在处理器中一样将错误转换为[错误响应](/go/docs/0.x/errors)。否则，`next(r)` 会将请求继续向下传递到应用程序中，而中间件会返回所得到的响应。

中间件与处理器一样，从 `r` 中读取所需的数据：请求头和输入数据、通过 `r.PathValue` 读取路由参数、通过 `r.User` 读取已登录用户，以及通过 `services.From(r)` 获取应用程序的[服务](/go/docs/0.x/services)。请记住，`Subscribed` 会读取已登录用户，因此它必须运行在经过 `auth.Authenticate` 之后的路由上。要将值传递给处理器（例如子域名所指定的账户），请将该值放入请求的上下文（Context）中。要了解具体做法，请查阅上下文指南中关于[添加自定义值](/go/docs/0.x/context#adding-values-of-your-own)的章节。

> [!NOTE]
> 此示例仅读取了用户信息。读取请求体输入（例如使用 `r.Bind`）会读取请求体，而全局中间件会在 Laravel 读取路由的请求限制之前运行。要了解如何安全地读取和转换输入，请查阅请求指南中关于[中间件中的输入](/go/docs/0.x/requests#input-in-middleware)的章节。

有些中间件非常简短，专门为其定义一个类型反而显得冗杂。你可以将这类中间件编写为函数，并使用 `web.MiddlewareFunc` 进行转换。例如，下面这个中间件会要求搜索引擎不要索引预览页面：

```go
func noIndex(r *web.Request, next web.Next) *web.Response {
	return next(r).WithHeader("X-Robots-Tag", "noindex")
}

route.Get("/preview", preview.Show).Middleware(web.MiddlewareFunc(noIndex))
```

<a id="middleware-and-responses" name="middleware-and-responses"></a>
### 中间件与响应

有些中间件会在处理器之后执行工作，例如为每个响应添加响应头。`next` 之前的代码会在处理器之前运行，而 `next` 之后的代码会在响应就绪后运行。例如，下面这个中间件会测量请求耗时，并向响应添加 `Server-Timing` 响应头：

```go
package metrics

import (
	"fmt"
	"time"

	"go.laravel.com/web"
)

// Timing reports how long the application took in the Server-Timing header.
type Timing struct{}

func (Timing) Handle(r *web.Request, next web.Next) *web.Response {
	start := time.Now()

	res := next(r)
	res.Header.Set("Server-Timing", fmt.Sprintf("app;dur=%d", time.Since(start).Milliseconds()))

	return res
}
```

即使处理器执行失败，`next` 也始终会返回一个响应。此时 Laravel 已经将处理器的错误转换成了错误页面，因此你的中间件会在 `res.Status` 中看到诸如 `404` 或 `500` 的状态码，而且它添加的响应头也会作用于错误页面。

要在响应发送后执行某些操作（例如删除临时文件），可以使用 `r.OnFinish` 注册一个函数。要了解更多信息，请查阅上下文指南中关于[在响应后运行任务](/go/docs/0.x/context#running-work-after-the-response)的章节。

<a id="registering-middleware" name="registering-middleware"></a>
## 注册中间件

<a id="global-middleware" name="global-middleware"></a>
### 全局中间件

要让某个中间件在应用程序的每个 HTTP 请求上运行（例如上面的 `metrics.Timing` 中间件），请将其追加到全局中间件中。使用 `bootstrap/app.go` 中的 `Middleware` 选项，其函数会接收 Laravel 的默认中间件：

```go
package bootstrap

import (
	laravel "go.laravel.com"
	"go.laravel.com/config"

	"app/metrics"
)

func Options() laravel.Options {
	return laravel.Options{
		// ...

		Middleware: func(m *laravel.Middleware, cfg *config.Config) {
			m.Global.Append(metrics.Timing{})
		},
	}
}
```

`Append` 会将中间件添加到全局中间件的末尾（最靠近处理器），而 `Prepend` 会将其添加到开头。该函数的第二个参数是应用程序的[配置](/go/docs/0.x/configuration)，因此你可以仅在特定环境中添加中间件。例如，下面这段代码仅在开启调试模式时添加耗时响应头：

```go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	if cfg.App.Debug {
		m.Global.Append(metrics.Timing{})
	}
},
```

<a id="assigning-middleware-to-routes" name="assigning-middleware-to-routes"></a>
### 为路由分配中间件

大多数中间件只适用于部分路由，而不是全部路由。要为单个路由分配中间件，可以在路由文件中的路由定义上链式调用 `Middleware`：

```go
import (
	"go.laravel.com/auth"
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/profile"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/profile", profile.Show).Middleware(auth.Authenticate{})
}
```

要为多个路由分配中间件，可以在路由器上调用 `Middleware`。它会返回一个[路由组](/go/docs/0.x/routing#route-groups)，其中的所有路由都会运行该中间件：

```go
account := route.Middleware(auth.Authenticate{})

account.Get("/profile", profile.Show)
account.Get("/invoices", invoices.Index)
```

要一次分配多个中间件，请将它们全部传递给 `Middleware`。Laravel 会按你列出的顺序运行它们，因此在此示例中，`auth.Authenticate` 会先确保用户已登录，然后再由 `auth.RequireVerifiedEmail` 检查其电子邮箱地址：

```go
route.Get("/billing", subscriptions.Edit).Middleware(auth.Authenticate{}, auth.RequireVerifiedEmail{})
```

<a id="middleware-groups" name="middleware-groups"></a>
### 中间件组

当多个路由共享同一组中间件时（例如需要已登录且已验证邮箱的订阅用户才能访问的报表），你可以将这些中间件打包到自己的函数中。这样的分组无需注册，只需从函数中返回中间件列表，并将其传递给 `Middleware` 即可：

```go
func subscribers() []web.Middleware {
	return []web.Middleware{auth.Authenticate{}, auth.RequireVerifiedEmail{}, billing.Subscribed{}}
}

route.Prefix("/reports").Middleware(subscribers()...).Group(func(route *routing.Router) {
	// ...
})
```

Laravel 本身也内置了两个中间件组，分别对应各自的[路由文件](/go/docs/0.x/routing#the-default-route-files)。`routes/web.go` 中的路由在 `web` 组内运行，而 `routes/api.go` 中的路由在 `api` 组内运行。要向任一组添加中间件，请在 `bootstrap/app.go` 的 `Middleware` 选项中将其追加进去。在这里，每个 Web 页面都会获得耗时响应头，而每个 API 请求都必须携带一个 API 密钥，并由你自己编写的 `apikeys.Required` 中间件进行检查：

```go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Web.Append(metrics.Timing{})
	m.API.Append(apikeys.Required{})
},
```

<a id="excluding-middleware" name="excluding-middleware"></a>
### 排除中间件

有时，某个路由不应运行其所属组中的某个中间件。例如，订阅已过期的用户仍然需要访问账单页面进行续订。此时可以在该路由上链式调用 `Without`：

```go
account := route.Middleware(auth.Authenticate{}, billing.Subscribed{})

account.Get("/invoices", invoices.Index)
account.Get("/billing", subscriptions.Edit).Without(billing.Subscribed{})
```

`Without` 也可以从 `web` 和 `api` 组中移除中间件。例如，Stripe 无法在 Webhook 请求中发送 CSRF 令牌，因此你的 Webhook 路由需要跳过 `web` 组的 [CSRF 保护](/go/docs/0.x/csrf#excluding-uris-from-protection)。如果多个路由需要相同的例外处理（例如所有的 Webhook 路由），可以改为在路由器上调用 `Without`。你在它返回的路由器上注册的每个路由都会跳过该中间件：

```go
import "go.laravel.com/middleware"

hooks := route.Prefix("/webhooks").Without(middleware.ValidateCSRFToken{})

hooks.Post("/stripe", webhooks.Stripe)
hooks.Post("/github", webhooks.GitHub)
```

`Without` 按类型匹配中间件，因此无论 `Name` 是什么，`Without(billing.Plan{})` 都会排除 [`billing.Plan`](#middleware-with-settings)。要排除以函数形式编写的中间件，请再次转换同一函数，例如 `Without(web.MiddlewareFunc(noIndex))`。

`Without` 无法排除全局中间件，因为全局中间件在 Laravel 匹配路由之前就已运行。要更改全局中间件，请将其[替换或移除](#customizing-the-defaults)。

<a id="ordering" name="ordering"></a>
### 执行顺序

当请求到达路由时，其中间件按以下顺序运行：

1. 全局中间件，会在每个请求上运行。
2. `web` 或 `api` 中间件组，具体取决于路由定义在 `routes/web.go` 还是 `routes/api.go` 中。[裸路由](/go/docs/0.x/routing#the-default-route-files)会跳过此步骤。
3. 分配给包含该路由的[路由组](/go/docs/0.x/routing#route-groups)的所有中间件。当路由组嵌套时，外层组的中间件会在内层组的中间件之前运行。
4. 直接附加到路由定义上的所有中间件，例如 `route.Get(...).Middleware(auth.Authenticate{})`。

在每个步骤内部，中间件按你添加的顺序依次运行。在返回途中，它们会按相反的顺序处理响应。

全局中间件在 Laravel 匹配路由之前运行，因此对于未匹配到任何路由的请求它们也会运行。它们还在 `web` 组启动会话之前运行，因此无法读取[当前路由](/go/docs/0.x/routing#accessing-the-current-route)、会话或已登录用户。需要访问这些信息的中间件应当放在你的路由上，或者放在 `web` 组中。路由上的中间件始终在 `StartSession` 和 `auth.Session` 之后运行。如果你向 `web` 组追加中间件，请将其追加在 `bootstrap/app.go` 中添加 `auth.Session` 的那一行之后。

要查看路由上的中间件执行顺序，可以将路由连同其中间件一并列出。每个路由的中间件都会按运行顺序显示在其处理器下方（不含全局中间件）：

```shell
laravel route:list --middleware
```

<a id="middleware-with-settings" name="middleware-with-settings"></a>
## 带设置的中间件

有些中间件需要来自使用它的路由的值，例如用户查看某页面必须拥有的订阅方案。你可以将这些设置保存在中间件的字段中。例如，除非已登录用户的订阅方案与其 `Name` 字段一致，否则下面这个中间件会返回 `403` 响应：

```go
package billing

import (
	"net/http"

	"go.laravel.com/web"

	"app/models"
	"app/store"
)

// Plan forbids users whose plan isn't Name.
type Plan struct {
	Name string
}

func (m Plan) Handle(r *web.Request, next web.Next) *web.Response {
	user := r.User[models.User]()

	plan, err := store.PlanOf(r, user.ID)
	if err != nil {
		return web.Fail(err)
	}
	if plan != m.Name {
		return web.Abort(http.StatusForbidden)
	}

	return next(r)
}
```

要在路由上使用 `Plan`，请将其 `Name` 设置为该路由所需的订阅方案，例如 `billing.Plan{Name: "team"}`。由于 `Plan` 会读取已登录用户，因此请将它列在 `auth.Authenticate` 之后。在此示例中，团队版方案的用户可以查看团队成员，但只有企业版方案的用户才能查看审计日志：

```go
import "go.laravel.com/auth"

team := route.Middleware(auth.Authenticate{})

team.Get("/team/members", members.Index).Middleware(billing.Plan{Name: "team"})
team.Get("/team/audit-log", auditlog.Index).Middleware(billing.Plan{Name: "enterprise"})
```
<a id="laravels-default-middleware" name="laravels-default-middleware"></a>
## Laravel 的默认中间件

新建的 Laravel 应用已经预先注册了多个中间件。其中一些会在每个请求上运行，例如去除表单输入空白字符以及响应 API 跨域请求的中间件。另一些则仅对 `web` 路由组中的路由运行，用于启动会话、加密 Cookie 并保护表单免受跨站请求伪造攻击。你无需自行配置它们，但了解每个中间件的作用会很有帮助。它们按所列顺序依次运行，且每个都是 `middleware` 包中的一个类型：

| 中间件 | 作用范围 | 作用 |
| --- | --- | --- |
| 可信代理 | 所有其他中间件之前 | 移除 `X-Forwarded-*` 请求头，除非请求来自[可信代理](#trusting-proxies)。 |
| `SecurityHeaders` | 全局 | 为每个响应添加[安全响应头](#security-headers)。 |
| `TrustHosts` | 全局 | 拒绝发往[应用不提供服务的主机](#trusting-hosts)的请求。 |
| `HandleCORS` | 全局 | 响应发往 API 的[跨域请求](/go/docs/0.x/routing#cors)。 |
| `SpoofMethods` | 全局 | 允许 [HTML 表单](/go/docs/0.x/routing#form-method-spoofing)发送 `PUT`、`PATCH` 和 `DELETE` 请求。 |
| `TrimStrings` | 全局 | 去除字符串输入两端的空白字符（密码除外）。 |
| `ConvertEmptyStrings` | 全局 | 将空字符串输入转换为 `nil`，使空白字段被读取为缺失。 |
| `EncryptCookies` | `web` | 加密你设置的 [Cookie](/go/docs/0.x/cookies)，并在其返回时进行解密。 |
| `StartSession` | `web` | 在请求前加载[会话](/go/docs/0.x/session)，并在请求后保存。 |
| `ValidateCSRFToken` | `web` | 拒绝会修改状态的跨站请求，详见 [CSRF 防护](/go/docs/0.x/csrf)说明。 |

`api` 组为空。新应用还会在 `bootstrap/app.go` 中向 `web` 组追加两个中间件：[`auth.Session`](/go/docs/0.x/authentication#the-session-middleware) 用于查找已登录用户，[`inertia.Middleware`](/go/docs/0.x/inertia#the-inertia-middleware) 用于渲染 Inertia 页面。

<a id="customizing-the-defaults" name="customizing-the-defaults"></a>
### 自定义默认中间件

有时默认中间件需要不同的配置，或者根本不需要启用。例如，你可能希望除 Webhook 之外的所有路由都启用 CSRF 防护、防止用户的个人简介被去除空白字符，或保留空字符串而不做转换。`m.Replace` 会在原中间件的位置替换为带有其他配置的中间件，而 `m.Remove` 则会移除指定中间件。两者都会在全局中间件以及 `web` 和 `api` 组中查找，因此你无需指定组名。如果该中间件出现在其中多个位置，则每一处都会被替换或移除：

```go
import (
	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/middleware"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Replace(middleware.ValidateCSRFToken{Except: []string{"webhooks/*"}})
	m.Replace(middleware.TrimStrings{Except: []string{"profile.bio"}})

	m.Remove(middleware.ConvertEmptyStrings{})
},
```

`TrimStrings` 和 `ConvertEmptyStrings` 通过 `Except` 接收需要保留原样的字段。嵌套字段使用点号命名，例如 `profile.bio` 表示 `profile` 内的 `bio` 字段。

你的 `Middleware` 函数会在所有[扩展包](/go/docs/0.x/packages#middleware)添加完各自中间件之后运行，因此你也可以对扩展包的中间件使用 `m.Replace` 和 `m.Remove`。

<a id="trusting-proxies" name="trusting-proxies"></a>
### 信任代理

当应用运行在终止 TLS 的负载均衡器后面时，负载均衡器会通过 `X-Forwarded-*` 请求头描述原始请求信息，包括访客的 IP 地址以及是否使用了 HTTPS。任何客户端都可以发送这些请求头，因此除非请求经过你信任的代理，否则 Laravel 会忽略它们。若未配置可信代理，`r.IP()` 将返回负载均衡器的地址，且应用生成的 URL 将以 `http://` 开头。

在 `bootstrap/app.go` 的 `Middleware` 选项中列出负载均衡器的 IP 地址或网段：

```go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Proxies = []string{"10.0.0.0/8"}
},
```

如果你不知道负载均衡器的地址（例如位于地址会动态变化的云负载均衡器之后），可以使用 `"*"` 信任所有代理。此时访客的 IP 地址将是 `X-Forwarded-For` 中的第一个地址。

在 [Laravel Cloud](https://laravel.com/cloud) 上，你无需进行任何配置。除非你自己列出了代理，否则 Laravel 在该环境下默认信任所有代理。

> [!WARNING]
> 仅当负载均衡器会替换访客发送的任何 `X-Forwarded-For` 请求头时，才应信任 `"*"`。否则，第一个地址将完全取决于访客的声称内容，访客便可以自行选择用于[限流](/go/docs/0.x/rate-limiting)计数的地址。

<a id="trusting-hosts" name="trusting-hosts"></a>
### 信任主机

Laravel 会根据请求的主机名构建绝对 URL（例如密码重置链接），因此伪造的 `Host` 请求头可能会将这些链接指向其他站点。在生产环境中，Laravel 仅响应 `APP_URL` 中的主机及其子域名的请求，其他主机将收到 `400 Bad Request`。在 `local` 和 `testing` 环境中，Laravel 不会检查主机，因此你可以在任意地址上进行开发。

如果你的应用还服务于其他主机，请替换 `TrustHosts` 并列出这些主机。该列表会覆盖默认配置，因此请务必将 `APP_URL` 的主机也包含在内。`*.example.com` 表示 `example.com` 的所有子域名，但不包含 `example.com` 本身：

```go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Replace(middleware.TrustHosts{
		Hosts: []string{"example.com", "*.example.com", "example.org"},
	})
},
```

<a id="security-headers" name="security-headers"></a>
### 安全响应头

Laravel 会向每个响应（包括错误页面以及 `public` 目录中的文件）添加两个安全响应头，以保护访客免受点击劫持和内容嗅探攻击：

| 响应头 | 作用 |
| --- | --- |
| `X-Frame-Options: SAMEORIGIN` | 阻止其他站点在 `<iframe>` 中显示你的页面，同时允许你自己的页面嵌入。 |
| `X-Content-Type-Options: nosniff` | 告知浏览器使用你发送的 `Content-Type`，而不是根据响应内容猜测其类型。 |

如果响应已经设置了其中任一响应头，Laravel 会保留你的设置值。如果负载均衡器或 CDN 已经添加了这些响应头，你可以通过 `m.Remove(middleware.SecurityHeaders{})` 移除该中间件。

有时某个页面需要出现在其他站点中，例如供客户嵌入的小组件。由于 `SecurityHeaders` 是全局中间件，路由无法通过 `Without` 跳过它。相反，你可以在 `bootstrap/app.go` 中将 `SecurityHeaders` 移入 `web` 组；如果希望 API 响应也保留这些响应头，则可同时移入 `api` 组：

```go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Remove(middleware.SecurityHeaders{})

	m.Web.Prepend(middleware.SecurityHeaders{})
	m.API.Prepend(middleware.SecurityHeaders{})
},
```

然后在 `routes/web.go` 中从该小组件的路由排除 `SecurityHeaders`：

```go
route.Get("/widget", widget.Show).Without(middleware.SecurityHeaders{})
```

请注意，一旦将 `SecurityHeaders` 移至 `web` 和 `api` 组中运行，`public` 目录下的文件以及未匹配任何路由的 `404` 页面将不再带有这些响应头。

<a id="rate-limiting" name="rate-limiting"></a>
## 限流

有些路由很容易被滥用，例如会向你发送邮件的联系表单，或执行高开销工作的 API 端点。为保护这些路由，你可以为路由添加 `Throttle` 中间件来限制每个客户端可发起的请求次数。一旦客户端超出限制，Laravel 会返回 `429 Too Many Requests`，直到经过足够的时间。例如，此路由允许每个客户端每分钟最多发送 60 条消息：

```go
import "go.laravel.com/middleware"

route.Post("/messages", messages.Store).Middleware(middleware.ThrottlePerMinute(60))
```

要了解更多内容，包括如何按用户单独限流以及如何为单个路由设置多个限制，请查阅[限流文档](/go/docs/0.x/rate-limiting)。

<a id="cache-headers" name="cache-headers"></a>
## 缓存响应头

有些响应对每位访客来说都是相同的，例如定价页面展示的套餐列表。为了让浏览器和 CDN 能够缓存某个路由的响应，可以将 `CacheHeaders` 添加到该路由或路由组中。`CacheHeaders` 会在 `GET` 和 `HEAD` 请求的成功响应上设置 `Cache-Control` 响应头，因此错误页面永远不会被缓存。例如，`routes/api.go` 中的这个路由允许任何缓存将套餐列表保留一小时：

```go
import (
	"time"

	"go.laravel.com/middleware"
)

route.Get("/plans", plans.Index).Middleware(middleware.CacheHeaders{
	Public: true,
	MaxAge: time.Hour,
	ETag:   true,
})
```

`Public` 允许 CDN 等共享缓存存储该响应，而 `Private` 仅允许访客的浏览器存储它。`MaxAge` 指定响应保持新鲜的时长。其他字段（如 `NoStore` 和 `SharedMaxAge`）用于设置其余 `Cache-Control` 指令。

启用 `ETag` 后，已经拥有当前版本响应的浏览器会收到空的 `304 Not Modified`，而非完整响应体。你的处理器仍会运行，因此 ETag 可以节省带宽，但不会省去构建响应的工作。

> [!WARNING]
> `web` 组会在响应中设置 Cookie（例如会话 Cookie），而共享缓存不应保存设置了 Cookie 的响应。仅应在 `web` 组之外的路由（如 API 路由）上使用 `Public`，且切勿在展示任何已登录用户相关信息的响应上使用它。

<a id="standard-middleware" name="standard-middleware"></a>
## 标准中间件

Go 的许多中间件都是为 `net/http` 编写的，表现为接收一个 `http.Handler` 并返回另一个 `http.Handler` 的函数。要将这类函数用作 Laravel 中间件，请使用 `web.WrapMiddleware` 进行包装。之后你就可以在本页使用中间件的任何地方使用该包装后的中间件。例如，下面的示例使用 `unrolled/secure` 包为每个响应添加 `Referrer-Policy` 和 `Permissions-Policy` 响应头：

```go
import (
	"github.com/unrolled/secure"

	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/web"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	headers := secure.New(secure.Options{
		ReferrerPolicy:    "strict-origin-when-cross-origin",
		PermissionsPolicy: "camera=(), microphone=(), geolocation=()",
	})

	m.Global.Append(web.WrapMiddleware(headers.Handler))
},
```

Laravel 通过你包装的函数来区分不同的包装中间件。要[排除](#excluding-middleware)或[移除](#customizing-the-defaults)包装后的中间件，只需再次包装同一个函数即可，例如 `Without(web.WrapMiddleware(headers.Handler))`。

> [!NOTE]
> 包装后的中间件可以修改处理器在内存中构建的响应体，也可以修改文件或流式响应的响应头。

如果你想直接从路由提供标准的 `http.Handler` 服务，请查阅处理器指南中的[标准处理器](/go/docs/0.x/handlers#standard-handlers)一节。
