# 路由

- [基本路由](#basic-routing)
    - [默认路由文件](#the-default-route-files)
    - [可用的路由器方法](#available-router-methods)
    - [重定向路由](#redirect-routes)
    - [视图和 Inertia 路由](#view-and-inertia-routes)
    - [列出路由](#listing-your-routes)
- [路由参数](#route-parameters)
    - [可选参数](#optional-parameters)
    - [限制参数值](#restricting-parameter-values)
    - [路由参数中的模型](#models-in-route-parameters)
- [命名路由](#named-routes)
- [路由组](#route-groups)
    - [前缀](#prefixes)
    - [中间件](#middleware)
    - [路由名称前缀](#route-name-prefixes)
    - [域名路由](#domain-routing)
    - [Head 元数据](#head-metadata)
- [资源路由](#resource-routes)
    - [嵌套资源](#nested-resources)
    - [单例资源](#singleton-resources)
    - [为部分操作指定中间件](#resource-middleware)
- [回退路由](#fallback-routes)
- [表单方法伪造](#form-method-spoofing)
- [访问当前路由](#accessing-the-current-route)
- [请求限制](#request-limits)
- [超时](#timeouts)
- [CORS](#cors)
- [健康检查路由](#the-health-route)

<a id="basic-routing" name="basic-routing"></a>
## 基本路由

当有人访问你应用中的页面或提交表单时，Laravel 会查看请求的方法和路径（例如 `GET /greeting`），并找到与之匹配的路由。路由会告诉 Laravel 应该由哪个函数来响应请求。最基本的路由将一个路径与一个返回响应的函数字面量配对：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/routing"
	"go.laravel.com/web"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/greeting", func(r *web.Request) *web.Response {
		return web.Text("Hello World")
	})
}
```

对于快速搭建的页面来说，函数字面量很方便，但随着应用的增长，写满函数字面量的路由文件会变得难以阅读，因为每个页面的逻辑都堆在一个地方。因此，大多数路由会转而指向一个[处理器](/go/docs/0.x/handlers)：即位于 `handlers/` 下某个包中的命名函数。路由文件保持为一个简短的路径列表，而每个处理器保存一个页面的代码。处理器接收包含路由[参数](#route-parameters)的[请求](/go/docs/0.x/requests)，并返回一个[响应](/go/docs/0.x/responses)：

```go
import (
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/users"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/users", users.Index)
	route.Get("/users/{user}", users.Show)
	route.Post("/users", users.Store)
}
```

<a id="the-default-route-files" name="the-default-route-files"></a>
### 默认路由文件

你的路由位于 `routes` 包中的两个函数里：`Web` 和 `API`。你的应用会在 `bootstrap/app.go` 中将这两个函数传递给 Laravel：

```go
package bootstrap

import (
	laravel "go.laravel.com"

	"app/routes"
)

func Options() laravel.Options {
	return laravel.Options{
		Routes: laravel.Routes{
			Web:    routes.Web,
			API:    routes.API,
			Health: "/up",
		},
	}
}
```

对于大多数应用，你会从在 `routes/web.go` 中定义路由开始。这些是浏览器访问的页面，它们运行在 `web` [中间件组](/go/docs/0.x/middleware#middleware-groups)中，从而获得加密 Cookie、[会话](/go/docs/0.x/session)和 [CSRF 保护](/go/docs/0.x/csrf)。

如果其他应用、脚本或服务需要调用你应用的 API，请在 `routes/api.go` 中定义这些路由。这些路由是无状态的，它们运行在 `api` 中间件组中，该中间件组默认为空。Laravel 会在 `routes/api.go` 中每个路径的开头添加 `/api`，因此在该文件中定义的 `/users` 路由会在 `/api/users` 处响应。这些路由的[错误](/go/docs/0.x/errors)始终为 JSON 格式。如果你的应用没有 API，可以在选项中省略 `API`。

你可以将 API 放在另一个前缀下，例如带有版本号的前缀。在 `bootstrap/app.go` 中路由函数的旁边设置 `APIPrefix`：

```go
Routes: laravel.Routes{
	Web:       routes.Web,
	API:       routes.API,
	APIPrefix: "/api/v1",
},
```

默认情况下，[CORS](#cors) 仅允许其他源调用 `/api` 下的路径。如果你的前缀以其他路径开头（例如 `/v1`），请同时将其路径添加到 CORS 中间件的 `Paths` 中。

有时你需要一些既不属于 `web` 也不属于 `api` 文件的路由，例如支付服务提供商的 Webhook。Webhook 并非来自浏览器，因此不需要会话或 CSRF 检查，并且服务提供商期望它们位于你指定的路径上（例如 `/webhooks/stripe`），而不是在 `/api` 下。将这些路由注册在单独的函数中，并作为 `Bare` 传递给 Laravel。它的路由没有会话、没有 CSRF 检查，也没有前缀，因此你可以自行选择它们的中间件：

```go
// bootstrap/app.go
Routes: laravel.Routes{
	Web:    routes.Web,
	API:    routes.API,
	Bare:   routes.Webhooks,
	Health: "/up",
},
```

```go
// routes/webhooks.go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/webhooks"
	"app/stripe"
)

func Webhooks(route *routing.Router, cfg *config.Config) {
	route.Middleware(stripe.VerifySignature{}).Post("/webhooks/stripe", webhooks.Stripe)
}
```

每个路由函数都会接收你应用的[配置](/go/docs/0.x/configuration)，因此你可以只在特定环境中注册某些路由。例如，预览邮件的页面在开发时很有用，但它不应存在于生产环境中：

```go
// routes/web.go
func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/", welcome.Show)

	if cfg.App.Env == config.Local {
		route.Get("/previews/welcome-email", previews.WelcomeEmail)
	}
}
```

<a id="available-router-methods" name="available-router-methods"></a>
### 可用的路由器方法

路由器为每个 HTTP 方法都提供了对应的方法：

```go
route.Get(uri, handler)
route.Post(uri, handler)
route.Put(uri, handler)
route.Patch(uri, handler)
route.Delete(uri, handler)
route.Options(uri, handler)
```

`Get` 路由也会响应 `HEAD` 请求。要响应多个 HTTP 方法，请使用 `Match`。要响应所有方法，请使用 `Any`：

```go
import "net/http"

route.Match([]string{http.MethodGet, http.MethodPost}, "/search", search.Show)

route.Any("/webhooks/stripe", webhooks.Stripe)
```

有些库提供的是标准的 `http.Handler`（例如指标端点），而不是 Laravel 处理器。要了解如何使用 `route.Handle` 挂载标准处理器，请查阅处理器指南中关于[标准处理器](/go/docs/0.x/handlers#standard-handlers)的部分。

<a id="redirect-routes" name="redirect-routes"></a>
### 重定向路由

仅重定向到另一个 URI 的路由不需要处理器。使用 `Redirect` 返回 `302` 状态码，或使用 `PermanentRedirect` 返回 `301` 状态码：

```go
route.Redirect("/here", "/there")

route.PermanentRedirect("/here", "/there")
```

当你重命名网站的一部分时，重定向会非常有用。假设你的博客文章从 `/posts` 移动到了 `/articles`。访客和搜索引擎仍然保留着旧链接，因此可以将它们重定向到新链接。目标地址可以使用与旧 URI 相同的参数：

```go
route.PermanentRedirect("/posts/{post}", "/articles/{post}")

route.PermanentRedirect("/blog/{slug...}", "https://blog.example.com/{slug...}")
```

第二个重定向使用了[通配符参数](#wildcard-parameters) `{slug...}`，它会捕获路径的其余部分，包括其中的斜杠。因此，`/blog/2026/hello-world` 会重定向到 `https://blog.example.com/2026/hello-world`，这在将网站的整个版块迁移到另一个域名时非常方便。

<a id="view-and-inertia-routes" name="view-and-inertia-routes"></a>
### 视图和 Inertia 路由

有些页面背后没有任何业务逻辑，例如内容完全位于模板中的“关于”页面或“定价”页面。只负责渲染页面的处理器会是一个空无一物的函数，因此路由本身可以直接渲染[视图](/go/docs/0.x/views)或 [Inertia 页面组件](/go/docs/0.x/inertia)。使用 `View` 并传入视图名称及其数据，或使用 `Inertia` 并传入页面组件的名称：

```go
route.View("/about", "about", nil)

route.Inertia("/pricing", "Pricing")
```

视图会接收你传入的数据（此处为 `nil`），以及[与所有视图共享的数据](/go/docs/0.x/views#sharing-data-with-all-views)。页面组件仅接收你的[共享 props](/go/docs/0.x/inertia#shared-data)。当页面需要来自数据库或请求的数据时，请编写一个处理器。

<a id="listing-your-routes" name="listing-your-routes"></a>
### 列出路由

`route:list` [控制台命令](/go/docs/0.x/console)可以为你提供应用所定义的全部路由概览。它会列出每个路由的方法、URI、处理器和[名称](#named-routes)：

```shell
laravel route:list
```

你还可以为该命令添加一些选项。`--middleware`（或 `-v`）会显示每个路由的中间件，而 `--json` 会将列表打印为 JSON 格式，以便脚本和其他工具使用。如果只想查看部分路由，可以使用 `--path=admin` 按 URI 过滤、使用 `--name=users` 按名称过滤、使用 `--handler=photos` 按处理器过滤，或使用 `--method=POST` 按方法过滤。

<a id="route-parameters" name="route-parameters"></a>
## 路由参数

要捕获路径中的一个片段（例如用户的 ID），请在花括号中定义一个路由参数。每个参数占据一整个路径片段，因此 `/users/user-{id}` 不是一个有效的路径：

```go
route.Get("/users/{user}", users.Show)
route.Get("/posts/{post}/comments/{comment}", comments.Show)
```

处理器通过 `r.PathValue` 按名称读取每个参数，该方法会将路径片段作为字符串返回。当你需要将参数作为数字读取时，请改用 `r.PathInt`，它会返回一个 `int64`。如果该片段不是整数（例如 `/users/taylor`），`PathInt` 会返回一个错误，将该错误传递给 `web.Fail` 将返回 `404` 响应：

```go
package comments

import (
	"fmt"

	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	post, err := r.PathInt("post")
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(fmt.Sprintf("Comment %s on post %d", r.PathValue("comment"), post))
}
```

<a id="wildcard-parameters" name="wildcard-parameters"></a>
通配符参数通过在参数名后添加 `...` 来编写，它会捕获路径的其余部分，包括其中的斜杠。通配符必须是路径的最后一个片段。例如，对 `/files/reports/2026/summary.pdf` 的请求会匹配此路由，且 `r.PathValue("path")` 会返回 `reports/2026/summary.pdf`：

```go
route.Get("/files/{path...}", files.Show)
```

当多个路由匹配同一个路径时，Laravel 会选择最具体的路由，而不是你最先注册的那一个。固定片段（如 `create`）比参数（如 `{user}`）更具体，而参数比通配符（如 `{path...}`）更具体。因此，即使你先注册了 `/users/{user}`，对 `/users/create` 的请求仍会进入 `/users/create` 路由。如果两个路由之间无法分出谁更具体（例如 `/teams/{team}/new` 和 `/teams/all/{view}` 都匹配 `/teams/all/new`），你的应用将拒绝启动，并且 Laravel 会指出注册这两个路由的文件和行号。

> [!WARNING]
> 通配符中可能包含 `..`，从而跳出当前目录。如果你要打开由通配符指定的文件，请使用 `os.OpenInRoot` 打开它，该函数会拒绝访问根目录以外的路径。

<a id="optional-parameters" name="optional-parameters"></a>
### 可选参数

在参数名后添加 `?` 可使其对应的路径片段变为可选。可选参数必须位于路径的末尾：

```go
route.Get("/archive/{year?}/{month?}", archive.Show)
```

该路由会匹配 `/archive`、`/archive/2026` 和 `/archive/2026/10`。当请求省略某个参数时，`PathValue` 会返回 `""`，因此你的处理器可以自行决定缺失参数的含义：

```go
func Show(r *web.Request) *web.Response {
	year := r.PathValue("year")
	if year == "" {
		return web.Text("All archives")
	}

	return web.Text("Archive for " + year + ", month " + r.PathValue("month"))
}
```
<a id="restricting-parameter-values" name="restricting-parameter-values"></a>
### 限制参数值

参数会匹配其路径段中的任意文本，但许多路由仅对特定值才有意义。例如，用户的 ID 是一个数字，因此 `/users/taylor` 应当返回 `404`，而不是进入你的处理器。你可以在路由上链式调用 `Where`，并传入参数名称以及来自 `routing` 包的约束条件：

```go
import "go.laravel.com/routing"

route.Get("/users/{user}", users.Show).Where("user", routing.Number)
```

如果请求中的参数不符合约束，在路由的中间件和处理器运行之前就会直接返回 `404`。请求中省略的可选参数不会被检查。以下是 `routing` 包提供的约束条件：

| 约束条件 | 接受的值 |
| --- | --- |
| `routing.Number` | 数字，例如 `42` |
| `routing.Alpha` | 字母，例如 `taylor` |
| `routing.AlphaNumeric` | 字母和数字，例如 `abc123` |
| `routing.UUID` | UUID，例如 `9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d` |
| `routing.ULID` | ULID，例如 `01ARZ3NDEKTSV4RRFFQ69G5FAV` |
| `routing.In(values...)` | 仅限你列出的值 |
| `routing.Matches(pattern)` | 整体匹配该正则表达式的文本 |

例如，一家商店可能只售卖电影、歌曲和画作，而其文章的 slug 可能由小写字母、数字和连字符组成：

```go
route.Get("/categories/{category}", categories.Show).
	Where("category", routing.In("movies", "songs", "paintings"))

route.Get("/posts/{slug}", posts.Show).Where("slug", routing.Matches(`[a-z0-9-]+`))
```

使用这些路由时，`/categories/songs` 会进入商店的歌曲页面，而 `/categories/podcasts` 则会返回 `404`。约束条件本质上是一个 `func(string) bool`，因此你也可以传入自定义函数。

如果许多路由共享同一个参数，例如每个管理后台路由中的 `id`，你可以改为在路由器上调用 `Where`。你在它返回的路由器上注册的路由都会限制该参数，而不含该参数的路由则不受影响。对于同一参数，路由自身的 `Where` 会覆盖路由器上的设置：

```go
admin := route.Prefix("/admin").Where("id", routing.Number)

admin.Get("/users/{id}", adminusers.Show)
admin.Get("/teams/{id}", adminteams.Show)
```

`Where` 同样会限制[域名](#domain-routing)参数，例如 `{account}.example.com` 中的 `{account}`。

<a id="models-in-route-parameters" name="models-in-route-parameters"></a>
### 路由参数中的模型

当参数保存的是[模型](/go/docs/0.x/models)的 ID 时（例如 `/posts/{post}` 中的文章 ID），可以在处理器中调用 `model.FromRoute` 来查找该模型。如果没有文章具有该 ID，或者该值根本不是有效的 ID，`FromRoute` 会返回一个会响应 `404` 的错误：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(post)
}
```

若要通过其他列（例如 slug）查找文章，可在冒号后指定该列名，如 `/blog/{post:slug}`，`model.FromRoute` 就会按该列来查找文章。`FromRoute` 在[中间件](/go/docs/0.x/middleware)中同样适用，因为它只需要请求对象。在类似 `/users/{user}/posts/{post}` 的嵌套路由中，请通过其所属用户来查找文章，这样某个用户的文章就不会出现在另一个用户的 URL 下。要了解更多信息，请查阅模型指南中的[从路由查找模型](/go/docs/0.x/models#finding-a-model-from-a-route)一节。

<a id="named-routes" name="named-routes"></a>
## 命名路由

路由名称可以让应用程序的其他部分无需重复书写路径即可链接到该路由。要为路由命名，只需在其定义后链式调用 `Name`：

```go
route.Get("/users/{user}", users.Show).Name("users.show")
```

在处理器或中间件中，将路由名称和路由参数传递给 `urls.Route` 即可生成该路由的 URL，或传递给 `web.RedirectRoute` 以重定向到该路由：

```go
import (
	"go.laravel.com/urls"
	"go.laravel.com/web"
)

link, err := urls.Route(r, "users.show", "user", 7) // http://localhost/users/7

return web.RedirectRoute("users.show", "user", 7)
```

你可以传入模型来代替其 ID。Laravel 会使用模型的路由键来填充该参数——除非模型通过 [`RouteKeyName`](/go/docs/0.x/models#finding-a-model-from-a-route) 指定了其他列，否则路由键就是其 ID——或者使用路由中指定的列，例如 `/blog/{post:slug}` 中的 slug：

```go
link, err := urls.Route(r, "posts.show", "post", &post) // http://localhost/posts/42

return web.RedirectRoute("blog.show", "post", &post) // http://localhost/blog/hello-world
```

对于包含多个参数的路由，请依次传入每个参数的名称和值。这里同样支持传入模型：

```go
// http://localhost/posts/42/comments/7
link, err := urls.Route(r, "comments.show", "post", &post, "comment", &comment)
```

由于你的链接使用的是路由名称而非路径，因此日后修改路由路径时，无需改动任何链接到该路由的代码。

如果需要在[视图](/go/docs/0.x/templates#urls)中链接到路由，请向 `route` 传入路由名称，后跟成对的参数名称和值：

```html
<a href="{{route "posts.show" "post" .Post.ID}}">{{.Post.Title}}</a>
```

要了解更多关于生成 URL 的信息（包括添加查询字符串和创建签名 URL），请查阅 [URL 生成指南](/go/docs/0.x/urls)。

<a id="route-groups" name="route-groups"></a>
## 路由组

路由常常共享前缀、中间件或域名。例如，管理后台中的每条路由可能都以 `/admin` 开头，且需要用户已登录。与其在每条路由上重复这些配置，不如向路由器请求一个带有这些配置的新路由器。`Prefix`、`Name`、`Middleware` 和 `Domain` 都会返回一个将路由注册到同一应用程序的新路由器，因此你可以把一组路由保存在一个变量中。在这里，[`auth.Authenticate`](/go/docs/0.x/authentication#protecting-routes) 会将未登录的访客重定向到登录页面：

```go
import "go.laravel.com/auth"

admin := route.Prefix("/admin").Middleware(auth.Authenticate{})

admin.Get("/", dashboard.Show)
admin.Get("/users", adminusers.Index)
```

原路由器不会发生变化，因此之后你在 `route` 上注册的路由既不会带有该前缀，也不会应用该中间件。

如果你希望将路由组中的路由缩进在配置之下，可以调用 `Group` 并传入一个接收新路由器的函数。以下示例注册的路由与前一个示例完全相同：

```go
route.Prefix("/admin").Middleware(auth.Authenticate{}).Group(func(route *routing.Router) {
	route.Get("/", dashboard.Show)
	route.Get("/users", adminusers.Index)
})
```

你还可以将一个路由组嵌套在另一个路由组中。内层路由组的前缀会拼接在外层路由组前缀之后，且内层路由组中的路由会同时运行两个路由组的中间件。

<a id="prefixes" name="prefixes"></a>
### 路由前缀

`Prefix` 方法会为路由组中的每条路由添加起始路径。例如，你可能希望每条管理后台路由都以 `/admin` 开头：

```go
admin := route.Prefix("/admin")

admin.Get("/users", adminusers.Index) // Answers /admin/users.
```

<a id="middleware" name="middleware"></a>
### 中间件

要为路由组中的每条路由运行[中间件](/go/docs/0.x/middleware)，请调用 `Middleware`。你可以将其与其他设置（例如前缀）组合使用。Laravel 会按照你列出的顺序依次运行这些中间件：

```go
admin := route.Prefix("/admin").Middleware(auth.Authenticate{})

admin.Get("/", dashboard.Show)
admin.Get("/reports", reports.Index)
```

你也可以为单条路由分配中间件。在路由组内部，路由会在路由组的中间件之后运行其自身的中间件。在这里，每个管理后台页面都要求用户已登录，而账单页面还要求用户已验证邮箱地址：

```go
admin := route.Prefix("/admin").Middleware(auth.Authenticate{})

admin.Get("/", dashboard.Show)
admin.Get("/billing", billing.Show).Middleware(auth.RequireVerifiedEmail{})
```

有时，路由组中的某条路由不应运行路由组的某个中间件。此时可以在该路由上调用 `Without`。下面这个状态页面位于 `/admin` 下，但任何人都可以访问：

```go
admin := route.Prefix("/admin").Middleware(auth.Authenticate{})

admin.Get("/", dashboard.Show)
admin.Get("/status", status.Show).Without(auth.Authenticate{})
```

`Without` 同样适用于 `web` 和 `api` 路由组中的中间件（例如 CSRF 保护），并且在路由器上调用时也可作用于整个路由组，例如 `route.Without(middleware.ValidateCSRFToken{})`。要了解更多信息，请查阅中间件指南中的[排除中间件](/go/docs/0.x/middleware#excluding-middleware)一节。

<a id="route-name-prefixes" name="route-name-prefixes"></a>
### 路由名称前缀

管理后台通常会有与前台公开路由相对应的路由（例如两者都有用户列表），这会导致路由名称发生冲突。`Name` 方法会为路由组中每条路由的名称添加前缀。Laravel 会原封不动地拼接你指定的前缀，因此请在前缀末尾加上 `.`：

```go
admin := route.Prefix("/admin").Name("admin.")

admin.Get("/users", adminusers.Index).Name("users.index") // Named admin.users.index.
```

<a id="domain-routing" name="domain-routing"></a>
### 域名路由

使用 `Domain` 可将路由组限制在特定的主机名上。域名可以将主机名的一部分捕获为参数，例如多租户应用中每个客户的账号：

```go
route.Domain("admin.example.com").Group(func(route *routing.Router) {
	route.Get("/dashboard", admin.Dashboard)
})

route.Domain("{account}.example.com").Group(func(route *routing.Router) {
	route.Get("/users/{user}", users.Show)
})
```

第二个路由组会匹配 `acme.example.com/users/42`。其处理器通过 `r.PathValue` 从域名中读取账号参数，这与从路径中读取用户参数所用的方法是相同的：

```go
func Show(r *web.Request) *web.Response {
	account, user := r.PathValue("account"), r.PathValue("user")

	return web.Text("User " + user + " on the " + account + " account")
}
```

域名参数匹配主机名中的单个部分，因此 `{account}.example.com` 会匹配 `acme.example.com`，但不会匹配 `eu.acme.example.com`。带有域名的路由优先于不带域名的路由，而参数更少的域名优先于参数更多的域名，因此无论你先注册哪一个路由组，`admin.example.com` 都会匹配到它自己的路由。

> [!WARNING]
> 在生产环境中，Laravel 仅响应与 `APP_URL` 中的主机名及其子域名匹配的请求。如果某条域名路由使用了其他主机名（例如你的 `APP_URL` 是 `https://example.com`，而路由使用了 `example.org`），请将该主机名添加到你的[受信任的主机](/go/docs/0.x/middleware#trusting-hosts)中。否则，Laravel 会以 `400` 拒绝这些请求。

当你链接到这些域名上的某个路由时，请一并传入域名参数和路径参数：

```go
// http://acme.example.com/users/42
link, err := urls.Route(r, "users.show", "account", "acme", "user", 42)
```

要了解更多信息，请查阅 URL 生成指南中的[域名参数](/go/docs/0.x/urls#domain-parameters)一节。

<a id="head-metadata" name="head-metadata"></a>
### Head 元数据

`WithHead` 用于为路由或路由组设置 [head 元数据](/go/docs/0.x/head#metadata-for-routes)，例如页面标题或 robots 规则。例如，管理后台不应被搜索引擎索引，而其仪表盘需要一个标题：

```go
import "go.laravel.com/head"

admin := route.Prefix("/admin").WithHead(head.Head{Robots: "noindex, nofollow"})

admin.Get("/dashboard", dashboard.Show).WithHead(head.Head{Title: "Dashboard"})
```

当路由及其所属路由组同时设置了相同的标签（例如标题）时，Laravel 会采用路由自身的设置。处理器仍可通过调用 [`head.Merge`](/go/docs/0.x/head#metadata-for-a-page) 来修改当前页面的任意标签。

<a id="resource-routes" name="resource-routes"></a>
## 资源路由

大多数应用程序中的模型都需要同一套增删改查（CRUD）路由。例如，一个相册需要一个列出所有照片的页面、一个用于上传新照片的表单、一个展示单张照片的页面，以及用于编辑和删除照片的路由。为每个模型逐一注册这七条路由会非常繁琐，因此 Laravel 可以一次性为你全部注册。只需向 `Resource` 传入资源名称及各个动作对应的[处理器](/go/docs/0.x/handlers)即可：

```go
import (
	"go.laravel.com/routing"

	"app/handlers/photos"
)

route.Resource("photos", routing.Resource{
	Index:   photos.Index,
	Create:  photos.Create,
	Store:   photos.Store,
	Show:    photos.Show,
	Edit:    photos.Edit,
	Update:  photos.Update,
	Destroy: photos.Destroy,
})
```

你设置的每个字段都会生成对应动作的路由和名称：

| 字段 | 请求方法 | URI | 路由名称 |
| --- | --- | --- | --- |
| `Index` | `GET` | `/photos` | `photos.index` |
| `Create` | `GET` | `/photos/create` | `photos.create` |
| `Store` | `POST` | `/photos` | `photos.store` |
| `Show` | `GET` | `/photos/{photo}` | `photos.show` |
| `Edit` | `GET` | `/photos/{photo}/edit` | `photos.edit` |
| `Update` | `PUT` 或 `PATCH` | `/photos/{photo}` | `photos.update` |
| `Destroy` | `DELETE` | `/photos/{photo}` | `photos.destroy` |

未设置的字段不会生成路由。例如，仅用于列出和展示照片的 API 只需设置 `Index` 和 `Show`。

这些路由本质上是普通路由，因此它们的处理器可以按[模型](#models-in-route-parameters)的方式来查找照片。`model.FromRoute` 会根据 `{photo}` 参数查找照片，或者返回一个会响应 `404` 的错误，你也可以直接使用模型本身来生成指向该路由的链接：

```go
// handlers/photos/photos.go
func Show(r *web.Request) *web.Response {
	photo, err := model.FromRoute[models.Photo](r, "photo")
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(photo.Title)
}
```

```go
link, err := urls.Route(r, "photos.show", "photo", &photo) // http://localhost/photos/42
```

参数名默认是资源名称的单数形式，且其中的连字符会被转换为下划线。因此，`photos` 对应 `{photo}`，而 `blog-posts` 对应 `{blog_post}`，处理器可通过 `r.PathValue("blog_post")` 来读取它。如果你想使用其他名称，可以设置 `Parameter` 字段：

```go
route.Resource("categories", routing.Resource{
	Show:      categories.Show,
	Parameter: "slug",
})
```

要为资源路由添加前缀或中间件，请在[路由组](#route-groups)上注册该资源。
<a id="nested-resources" name="nested-resources"></a>
### 嵌套资源

有些资源只有在另一个资源的上下文中才有意义。例如，相册中的每条评论都是发布在某张照片下的。你可以访问 `/photos/42/comments` 来列出第 42 号照片的评论，并访问 `/photos/42/comments/7` 来查看单条评论。要像这样嵌套资源，请在以父资源路径作为前缀并带有[名称前缀](#route-name-prefixes)的路由组上注册它。随后，评论处理器会同时读取 `photo` 和 `comment` 参数：

```go
route.Prefix("/photos/{photo}").Name("photos.").Resource("comments", routing.Resource{
	Index: comments.Index, // GET /photos/{photo}/comments, named photos.comments.index.
	Store: comments.Store,
	Show:  comments.Show, // GET /photos/{photo}/comments/{comment}, named photos.comments.show.
})
```

一旦评论已存在，仅凭它自身的 ID 通常就足以定位它，而无需在前面加上照片的 ID。如果你希望在这种情况下使用更短的 URI，可以将针对单条评论的操作单独注册为一个资源。而列出和存储评论的路由仍保留在照片之下，因为它们需要知道这些评论属于哪张照片：

```go
route.Prefix("/photos/{photo}").Name("photos.").Resource("comments", routing.Resource{
	Index: comments.Index, // GET /photos/{photo}/comments
	Store: comments.Store, // POST /photos/{photo}/comments
})

route.Resource("comments", routing.Resource{
	Show:    comments.Show,    // GET /comments/{comment}
	Update:  comments.Update,  // PUT /comments/{comment}
	Destroy: comments.Destroy, // DELETE /comments/{comment}
})
```

<a id="singleton-resources" name="singleton-resources"></a>
### 单例资源

有些资源并不是一组事物的列表。每位用户都只有一个个人资料，因此其 URI 中无需包含 ID：`/profile` 显示已登录用户的个人资料，而 `/profile/edit` 显示用于修改它的表单。要注册此类资源，请调用 `Singleton`。单例资源可以拥有除 `Index` 之外的任何操作，因为它本身只有一个实例，无需列出：

```go
route.Singleton("profile", routing.Singleton{
	Show:   profile.Show,   // GET /profile, named profile.show.
	Edit:   profile.Edit,   // GET /profile/edit
	Update: profile.Update, // PUT or PATCH /profile
})
```

单例资源也可以属于另一个资源。例如，每位用户在 `/users/{user}/avatar` 处都有一个头像：

```go
route.Prefix("/users/{user}").Name("users.").Singleton("avatar", routing.Singleton{
	Show:   avatars.Show, // GET /users/{user}/avatar, named users.avatar.show.
	Update: avatars.Update,
})
```

<a id="resource-middleware" name="resource-middleware"></a>
### 为部分操作指定中间件

有时只有资源的部分操作需要中间件。每个操作都是一个普通的路由，因此你可以通过一个路由器注册部分操作，再通过另一个路由器注册其余操作。在此示例中，任何已登录用户都可以列出和查看照片，但只有已[验证电子邮箱地址](/go/docs/0.x/verification#requiring-a-verified-email)的用户才能存储、修改或删除照片：

```go
signedIn := route.Middleware(auth.Authenticate{})

signedIn.Resource("photos", routing.Resource{
	Index: photos.Index,
	Show:  photos.Show,
})

signedIn.Middleware(auth.RequireVerifiedEmail{}).Resource("photos", routing.Resource{
	Store:   photos.Store,
	Update:  photos.Update,
	Destroy: photos.Destroy,
})
```

每条路由都会保留其约定俗成的路径和名称，例如 `photos.store`。若要阻止某些操作执行路由组中的某个中间件，请在通过 `Without` 得到的路由器上注册这些操作。

<a id="fallback-routes" name="fallback-routes"></a>
## 回退路由

如果没有回退路由，未匹配到任何路由的请求将得到一个 `404` 页面。`Fallback` 方法用于定义一个处理此类请求的路由：

```go
route.Fallback(pages.NotFound)
```

新建应用程序会在 `routes/web.go` 末尾包含一个返回 `web.Abort(http.StatusNotFound)` 的回退路由。`routes/web.go` 中的回退路由会像该文件中的其他路由一样运行 `web` 中间件组，因此未知页面会渲染为你的 Inertia [错误页面](/go/docs/0.x/inertia#error-pages)。回退路由仅处理其所属路由组前缀下的路径。例如，注册在 `route.Prefix("/v2")` 上的回退路由只处理 `/v2` 下的未知路径，而 `routes/web.go` 末尾的回退路由则处理其余所有未知路径。

在请求到达你的回退路由之前，如果应用程序的 `public` 目录中存在匹配的文件，Laravel 会直接提供该文件。例如，请求 `/robots.txt` 时会返回 `public/robots.txt`。

<a id="form-method-spoofing" name="form-method-spoofing"></a>
## 表单方法伪造

HTML 表单只能发送 `GET` 和 `POST` 请求。要从表单调用 `PUT`、`PATCH` 或 `DELETE` 路由，请添加一个隐藏的 `_method` 字段。Laravel 会将该字段的值作为请求的方法。在视图中，`methodField` 会为你生成该字段：

```html
<form action="/photos/7" method="POST">
    {{methodField "DELETE"}}
    {{csrfField}}

    <button>Delete photo</button>
</form>
```

在上传文件的表单中，请将 `_method` 字段放在文件输入控件之前，因为 Laravel 只会在请求体开头查找该字段。[Inertia](/go/docs/0.x/inertia) 及其他 JavaScript 客户端会直接发送真正的 `PUT`、`PATCH` 和 `DELETE` 请求，因此它们不需要 `_method`。

<a id="accessing-the-current-route" name="accessing-the-current-route"></a>
## 访问当前路由

有时除处理器之外的代码也需要知道当前匹配了哪条路由，例如仅应用于部分页面的[中间件](/go/docs/0.x/middleware)。路由中间件可以像处理器一样使用 `r.PathValue` 读取域名或路径参数，当路由没有该参数时会返回 `""`：

```go
if account := r.PathValue("account"); account != "" {
	slog.InfoContext(r, "Serving an account page", "account", account)
}
```

`r.Route()` 返回与请求匹配的路由。其字段包含路由的名称、URI、域名、HTTP 方法以及处理器：

```go
current := r.Route()

current.Name    // "users.show"
current.URI     // "/users/{user}"
current.Handler // "app/handlers/users.Show"
```

要对照一个或多个模式检查路由名称，请调用 `r.RouteIs`。模式中的 `*` 代表任意文本：

```go
if r.RouteIs("admin.*") {
	// ...
}
```

[全局中间件](/go/docs/0.x/middleware#global-middleware)在路由匹配之前运行，因此 `r.Route()` 在其中会返回空路由。路由中间件和处理器则能看到实际匹配到的路由。

<a id="request-limits" name="request-limits"></a>
## 请求限制

允许任意大小请求体的服务器会让单个客户端占满其内存或磁盘。因此，Laravel 对每个请求体都设置了限制，当请求超出限制时返回 `413 Content Too Large`：

| 限制项 | 默认值 | 限制内容 |
| --- | --- | --- |
| `Body` | 2 MiB | JSON 或表单请求体的大小。 |
| `Uploads` | 16 MiB | multipart 请求体的大小（包含其中的文件）。 |
| `Fields` | 1000 | JSON 请求体、表单请求体或查询字符串中的字段数量。 |
| `Files` | 20 | 请求体中的文件数量。 |

默认值适用于大多数路由，但某些路由需要更大的空间，例如视频上传。在这些路由上调用 `Limits` 可以提高其限制，而应用程序中的其余部分仍保持默认值。对于自行流式读取请求体的路由，可传入 `web.NoLimit` 来移除限制：

```go
import "go.laravel.com/web"

route.Post("/videos", videos.Store).Limits(web.Limits{Uploads: 512 << 20})
route.Post("/streams", streams.Ingest).Limits(web.Limits{Body: web.NoLimit})
```

你也可以在路由器上调用 `Limits`（例如 `route.Prefix("/imports").Limits(...)`），以修改该路由组中每条路由的限制。保留为零值的字段会维持该路由原有的限制。若要为整个应用程序更改默认的字段数和文件数限制，请在 `.env` 文件中设置 `SERVER_MAX_INPUT_VARS` 和 `SERVER_MAX_FILE_UPLOADS`。

<a id="timeouts" name="timeouts"></a>
## 超时

在慢查询上无限等待的处理器会一直占用连接，一旦数量过多，其他访客便无连接可用。因此，每条路由有 30 秒的响应时间。如果路由耗时更长，访客将收到 `503 Service Unavailable`，且 Laravel 会报告一个指明该路由名称的错误。

某些路由需要更多时间，例如生成大型报表的路由。在路由或路由组上调用 `Timeout` 可以修改其超时时间。将超时时间设为零允许路由按需运行任意时长：

```go
import "time"

route.Post("/reports", reports.Store).Timeout(2 * time.Minute)

exports := route.Prefix("/exports").Timeout(5 * time.Minute)
```

超时时间涵盖路由的中间件和处理器，但不包括发送响应的过程，因此[流式响应](/go/docs/0.x/responses#streamed-responses)或大型文件下载在超时后仍可继续传输。

> [!WARNING]
> 到达截止时间时，Laravel 会向访客返回响应并取消[请求的上下文（Context）](/go/docs/0.x/context#when-a-request-ends)，但无法强制停止你的处理器。请将 `r` 传递给每一个查询和 HTTP 调用，以便它们的工作也能随之停止。

<a id="cors" name="cors"></a>
## CORS

当来自其他源的 JavaScript 调用你的应用程序时（例如 `app.example.com` 上的单页应用调用你的 API），浏览器会先询问你是否允许该请求。Laravel 的 `HandleCORS` 中间件会为你处理这些跨源资源共享（CORS）请求。默认情况下，任何源都可以调用 `/api` 下的路径，而其他路径均不允许。

要更改允许调用你应用程序的来源，请替换 `bootstrap/app.go` 中 `Middleware` 选项里的中间件。以下示例仅允许 `https://app.example.com`，允许其请求携带 Cookie，并允许浏览器将该响应缓存一小时：

```go
import (
	"time"

	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/middleware"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Replace(middleware.HandleCORS{
		Paths:            []string{"api/*"},
		AllowedOrigins:   []string{"https://app.example.com"},
		AllowCredentials: true,
		MaxAge:           time.Hour,
	})
},
```

以下是 `HandleCORS` 接受的配置项：

| 字段 | 允许的内容 | 为空时的默认值 |
| --- | --- | --- |
| `Paths` | 响应其他源的路径，其中 `*` 代表任意文本 | `api/*` |
| `AllowedOrigins` | 允许调用你应用程序的源，例如 `https://*.example.com` | 所有源（除非设置了 `AllowedOriginPatterns`） |
| `AllowedOriginPatterns` | 用于匹配允许调用你应用程序的其他源的正则表达式 | 无 |
| `AllowedMethods` | 其他源可以使用的 HTTP 方法 | 所有方法 |
| `AllowedHeaders` | 其他源可以发送的请求头 | 所有请求头 |
| `ExposedHeaders` | 其 JavaScript 可以读取的响应头 | 无 |
| `MaxAge` | 浏览器可以缓存预检请求响应的时长 | 浏览器的默认值 |
| `AllowCredentials` | 请求是否可以携带访客的 Cookie | `false` |

当你需要允许符合某种模式但 `*` 无法表达的源时（例如每个 Pull Request 在 `https://pr-42.preview.example.com` 的预览部署），请在 `AllowedOriginPatterns` 中为其列出正则表达式。只要表达式匹配源的任意部分，Laravel 就会允许该源，因此请以 `^` 开头并以 `$` 结尾来匹配完整的源：

```go
m.Replace(middleware.HandleCORS{
	AllowedOrigins: []string{"https://app.example.com"},
	AllowedOriginPatterns: []*regexp.Regexp{
		regexp.MustCompile(`^https://pr-\d+\.preview\.example\.com$`),
	},
})
```

如果你设置了 `AllowCredentials`，请务必同时在 `AllowedOrigins` 或 `AllowedOriginPatterns` 中列出你信任的源。否则，任何站点都可以以已登录访客的身份调用你的应用程序。

<a id="the-health-route" name="the-health-route"></a>
## 健康检查路由

负载均衡器、容器平台和在线状态监控器在向你的应用程序发送流量之前，会先询问它是否已就绪。新建应用程序会在 `/up` 处响应这些检查，该路径由 `bootstrap/app.go` 中的 `Health` 选项设置：

```go
Routes: laravel.Routes{
	Web:    routes.Web,
	Health: "/up",
},
```

健康检查路由会在任何中间件运行之前以 `200` 响应 `GET` 请求，因此检查无需会话且适用于任何主机。如果你不希望提供健康检查路由，请将 `Health` 留空。
