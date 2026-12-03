# URL 生成

- [简介](#introduction)
- [配置](#configuration)
- [路由 URL](#urls-for-routes)
    - [路由参数](#route-parameters)
    - [域名参数](#domain-parameters)
    - [模型与自定义类型](#models-and-your-own-types)
- [路径 URL](#urls-for-paths)
    - [扩展包资源](#package-assets)
- [当前 URL](#the-current-url)
- [签名 URL](#signed-urls)
    - [验证签名路由请求](#validating-signed-route-requests)
    - [响应无效的签名路由](#responding-to-invalid-signed-routes)

<a id="introduction" name="introduction"></a>
## 简介

`urls` 包提供用于生成指向应用路由和路径的绝对 URL 的函数。例如，当你在构建包含文章评论链接的 API 响应，或向客户发送带有退订链接的电子邮件时，`urls` 会使用正确的协议和主机名构建完整的 URL。

你还可以生成签名 URL，以防止路由参数和查询参数被篡改，或使其在一段时间后自动过期。

<a id="configuration" name="configuration"></a>
## 配置

`urls` 包中的每个函数都接受一个 `context.Context` 作为第一个参数，用于告诉 Laravel 当前是在何处构建 URL。在 HTTP 请求期间，传入 `r`，生成的 URL 会使用该请求到达时的协议和主机名。在请求之外的场景（例如在[队列任务](/go/docs/0.x/queues)或[控制台命令](/go/docs/0.x/console)中），请传入 Laravel 提供给该任务或命令的 `ctx`，此时 Laravel 会改用 `APP_URL` 环境变量。请务必在生产环境中将 `APP_URL` 设置为应用的公开 URL，以免后台任务发送的链接指向 `http://localhost`：

```ini
APP_URL=https://example.com
```

<a id="urls-for-routes" name="urls-for-routes"></a>
## 路由 URL

你可以通过将路由名称传入 `urls.Route`，为应用中的任意[命名路由](/go/docs/0.x/routing#named-routes)生成 URL。由于链接引用的是路由名称而非重复其路径，如果你之后更改了路由路径，所有生成的 URL 都会自动更新。

例如，假设注册了一条路由 `route.Get("/users/{user}", users.Show).Name("users.show")`，处理器可以像这样为用户 `1` 生成 URL：

```go
package users

import (
	"go.laravel.com/urls"
	"go.laravel.com/web"
)

func Store(r *web.Request) *web.Response {
	link, err := urls.Route(r, "users.show", "user", 1) // "http://example.com/users/1"
	if err != nil {
		return web.Fail(err)
	}

	return web.Created(map[string]string{"url": link})
}
```

当不存在对应名称的路由或缺少必填参数时，`urls.Route` 会返回一个错误。将该错误传给 `web.Fail`，Laravel 就会响应 `500` 状态码并[报告该错误](/go/docs/0.x/errors)。

在模板中，请改为将路由名称和参数传给 `route`，例如 `{{route "users.show" "user" .ID}}`。要了解如何在视图中生成链接，请参阅模板指南中的 [URL](/go/docs/0.x/templates#urls) 一节。如果你想在处理器中将用户重定向到某个路由，可以返回 [`web.RedirectRoute`](/go/docs/0.x/responses#redirecting-to-routes)，它接受相同的参数。

<a id="route-parameters" name="route-parameters"></a>
### 路由参数

在路由名称之后，以名称和值成对的形式传入路由参数。没有参数的路由只需传入路由名称。任何名称与路由中的 `{placeholders}` 不匹配的参数，都会被追加到 URL 的查询字符串中：

```go
urls.Route(r, "home")                                   // "http://example.com"
urls.Route(r, "users.show", "user", 1)                  // "http://example.com/users/1"
urls.Route(r, "comments.show", "post", 1, "comment", 2) // "http://example.com/posts/1/comments/2"

// "http://example.com/users?page=2"
urls.Route(r, "users.index", "page", 2)

// "http://example.com/users/1?tab=posts"
urls.Route(r, "users.show", "user", 1, "tab", "posts")
```

有时你的代码需要在运行时动态决定要传入哪些参数，例如仅在用户输入了搜索条件时才保留该搜索筛选条件的链接。在这种情况下，可以构建一个将每个参数名称映射到其值的 `urls.Params` 映射（map），并用该映射代替成对的参数传入：

```go
params := urls.Params{"page": 2}
if filters.Search != "" {
	params["search"] = filters.Search
}

link, err := urls.Route(r, "users.index", params)
```

要省略末尾的[可选参数](/go/docs/0.x/routing#optional-parameters)，可以不传它们或传入空字符串。由于对于请求未提供的参数，`r.PathValue` 会返回 `""`，因此你可以直接将处理器收到的值转发给 `urls.Route`。以路由 `/archive/{year?}/{month?}` 为例：

```go
urls.Route(r, "archive")                            // "http://example.com/archive"
urls.Route(r, "archive", "year", 2026, "month", 10) // "http://example.com/archive/2026/10"

// For a request to /archive/2026: "http://example.com/archive/2026"
urls.Route(r, "archive", "year", r.PathValue("year"), "month", r.PathValue("month"))
```

<a id="domain-parameters" name="domain-parameters"></a>
### 域名参数

当路由定义在[域名分组](/go/docs/0.x/routing#domain-routing)内部时，`urls.Route` 会根据该域名构建 URL 的主机名。你必须始终显式传入域名参数，因为 Laravel 永远不会从当前请求中获取这些参数。域名参数与路径参数一样，以成对的形式传入。

例如，假设在 `{account}.example.com` 分组中有一条路径为 `/users/{user}`、名为 `users.show` 的路由：

```go
// "http://acme.example.com/users/42"
urls.Route(r, "users.show", "account", "acme", "user", 42)
```

<a id="models-and-your-own-types" name="models-and-your-own-types"></a>
### 模型与自定义类型

由于你经常需要为[模型](/go/docs/0.x/models)生成链接，你可以直接将模型本身或其指针作为路由参数传入。Laravel 会使用模型的 ID、其 [`RouteKeyName` 方法](/go/docs/0.x/models#finding-a-model-from-a-route)返回的列，或者路由占位符中指定的特定列（例如 `{post:slug}` 中的 `slug`）来填充该参数。

例如，下面这个 API 处理器会返回一篇文章及其评论列表的 URL：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/urls"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	// "http://example.com/posts/42/comments"
	comments, err := urls.Route(r, "posts.comments.index", "post", &post)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(map[string]any{
		"title":        post.Title,
		"comments_url": comments,
	})
}
```

字符串、整数和 UUID 均可开箱即用地作为路由参数，因为 Laravel 会像 `fmt.Sprint` 那样格式化每个值。如果你想传入自定义类型（例如分类枚举），只需为该类型定义一个返回 URL 所需文本的 `String` 方法即可：

```go
type Category int

const (
	Engineering Category = iota
	Design
	Product
)

func (c Category) String() string {
	return [...]string{"engineering", "design", "product"}[c]
}

// "http://example.com/articles/engineering"
link, err := urls.Route(r, "articles.category", "category", Engineering)
```

<a id="urls-for-paths" name="urls-for-paths"></a>
## 路径 URL

有时你需要为没有命名路由的路径生成绝对 URL，例如 `public` 目录中的静态文件。只需将该路径传入 `urls.To`，Laravel 就会在前面加上应用的协议和主机名。如果你传入一个完整的 URL（如 `https://laravel.com`），`urls.To` 会原样返回：

```go
import "go.laravel.com/urls"

link := urls.To(r, "/about") // "http://example.com/about"
```

<a id="package-assets" name="package-assets"></a>
### 扩展包资源

[扩展包](/go/docs/0.x/packages#assets)可能会提供自己的 CSS、JavaScript 和图片资源。要为其中某个文件生成 URL，请使用该扩展包的资源命名空间和文件路径调用 `view.VendorAsset`。Laravel 会在查询字符串中追加该文件的哈希值，以便文件发生变化时浏览器能够自动获取最新版本：

```go
// "http://example.com/vendor/inspire/inspire.css?id=34b6aba934cd2bfe"
link := view.VendorAsset(r, "inspire", "inspire.css")
```

<a id="the-current-url" name="the-current-url"></a>
## 当前 URL

要在处理器中读取传入请求的 URL，请调用 `r.FullURL`，或从 `r.URL.Path` 中读取路径。要读取用户上次访问的页面，请在 [Session](/go/docs/0.x/session) 上调用 `PreviousURL`；如果用户此前尚未访问过其他页面，该方法会返回 `""`：

```go
func Show(r *web.Request) *web.Response {
	current := r.FullURL()                // "http://example.com/users?page=2"
	path := r.URL.Path                    // "/users"
	previous := r.Session().PreviousURL() // "http://example.com/dashboard"

	// ...
}
```

要了解更多关于在当前页面链接中添加或移除查询参数的内容，请参阅请求指南中的[请求路径、主机名与方法](/go/docs/0.x/requests#request-path-host-and-method)一节。

<a id="signed-urls" name="signed-urls"></a>
## 签名 URL

某些链接会在不要求用户登录的情况下代表用户执行操作，例如简报邮件中的退订链接。由于该路由可以公开访问，你需要验证没有任何人篡改过 URL 中的用户 ID 或其他参数。签名 URL 会在查询字符串中追加一个加密的 `signature` 哈希值，从而让 Laravel 能够检测 URL 的任何部分是否被修改过。

要为路由创建签名 URL，请调用 `urls.SignedRoute`，它接受与 `urls.Route` 相同的参数：

```go
import "go.laravel.com/urls"

// "http://example.com/unsubscribe/1?signature=…"
link, err := urls.SignedRoute(r, "unsubscribe", "user", 1)
```

如果链接需要在一段时间后过期（例如临时发票下载），请使用 `urls.TemporarySignedRoute` 并传入链接的有效时长。如果链接需要在特定时间点失效（例如在发票到期时失效的支付链接），请使用 `urls.TemporarySignedRouteUntil` 并传入该时间点：

```go
import "time"

download, err := urls.TemporarySignedRoute(r, "invoices.download", 30*time.Minute, "invoice", 42)

payment, err := urls.TemporarySignedRouteUntil(r, "invoices.pay", invoice.DueAt, "invoice", invoice.ID)
```

Laravel 使用应用的 `APP_KEY` 对 URL 进行签名，因此如果未设置 `APP_KEY`，签名将会失败。此外，签名 URL 会保留 `signature` 和 `expires` 查询参数，请避免在你自己的路由或查询参数中使用这两个名称。

<a id="validating-signed-route-requests" name="validating-signed-route-requests"></a>
### 验证签名路由请求

要拒绝没有有效签名的请求，请在 `routes/web.go` 中为路由分配 `ValidateSignature` [中间件](/go/docs/0.x/middleware#assigning-middleware-to-routes)。当签名缺失、无效或已过期时，它会响应 `403` 状态码：

```go
import "go.laravel.com/middleware"

route.Get("/unsubscribe/{user}", newsletter.Unsubscribe).
	Name("unsubscribe").
	Middleware(middleware.ValidateSignature{})
```

如果你更希望在处理器内部手动验证签名，请调用 `r.HasValidSignature`：

```go
func Unsubscribe(r *web.Request) *web.Response {
	if !r.HasValidSignature() {
		return web.Abort(http.StatusForbidden)
	}

	// Unsubscribe the user...

	return web.Redirect("/")
}
```

> [!WARNING]
> 签名仅覆盖 URL，而不覆盖请求体。请始终使用 `r.PathValue` 从路由参数中读取已签名的值，或使用 `r.Query` 从查询字符串中读取，切勿从 `r.Validate` 或 `r.Bind` 中读取。

某些邮件服务商会自动向发出的邮件链接中追加追踪参数（例如 `utm_source`），这会导致签名失效。要在单个路由上允许特定的查询参数，请将它们列在 `ValidateSignature` 的 `Ignore` 字段中：

```go
route.Get("/unsubscribe/{user}", newsletter.Unsubscribe).
	Name("unsubscribe").
	Middleware(middleware.ValidateSignature{Ignore: []string{"utm_source", "utm_campaign"}})
```

要在整个应用的所有签名 URL 上忽略追踪参数，请改为将它们列在 `APP_SIGNED_URL_IGNORE` 环境变量中。`r.HasValidSignature` 同样会忽略这些参数：

```ini
APP_SIGNED_URL_IGNORE=utm_source,utm_campaign,fbclid
```

由于被忽略的参数不受签名保护，任何人都可以修改它们，因此切勿信任这些参数的值。

如果你的应用运行在终止 TLS 的负载均衡器之后，请[信任该负载均衡器](/go/docs/0.x/middleware#trusting-proxies)。否则所有请求都会被视为通过 `http` 到达，从而导致为 `https` 签名的 URL 无法通过签名校验。

<a id="responding-to-invalid-signed-routes" name="responding-to-invalid-signed-routes"></a>
### 响应无效的签名路由

当有人打开已过期或被修改的签名链接时，Laravel 会响应一个 `403` 错误页面，显示“This link has expired”或“Invalid signature”。`ValidateSignature` 中间件在校验失败时返回的错误会包装 `urls.ErrExpired`（当临时链接已过期时）或 `urls.ErrInvalidSignature`（当签名缺失或无效时），因此可以使用 `errors.Is` 来区分这两种情况。

要渲染自定义响应（例如在链接过期时提供重新发送新链接的选项），请在 `bootstrap` 包中编写一个 [`Render` 函数](/go/docs/0.x/errors#rendering-errors)，并在 `bootstrap/app.go` 的 `Errors` 选项中将其设为 `Render`：

```go
package bootstrap

import (
	"errors"
	"net/http"

	"go.laravel.com/urls"
	"go.laravel.com/web"
)

func renderError(r *web.Request, err error) *web.Response {
	if errors.Is(err, urls.ErrExpired) {
		return web.Text("This link has expired. Please request a new one.").
			WithStatus(http.StatusForbidden)
	}

	return nil
}
```

返回 `nil` 会将所有其他错误交由 Laravel 处理。
