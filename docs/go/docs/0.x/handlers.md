# 处理器

- [简介](#introduction)
- [编写处理器](#writing-handlers)
    - [基础处理器](#basic-handlers)
    - [处理器与路由](#handlers-and-routes)
- [读取请求](#reading-the-request)
- [带依赖的处理器](#handlers-with-dependencies)
- [标准处理器](#standard-handlers)

<a id="introduction" name="introduction"></a>
## 简介

与其将所有请求处理逻辑都以函数字面量的形式写在路由文件中，不如将它们组织到处理器中。处理器是一个接收请求并返回响应的函数，相关的处理器会一起存放在同一个包（package）中。例如，`posts` 包可以存放用于列出、显示和创建博客文章的处理器。你的应用会将这些包存放在 `handlers` 目录中。

<a id="writing-handlers" name="writing-handlers"></a>
## 编写处理器

<a id="basic-handlers" name="basic-handlers"></a>
### 基础处理器

处理器会从[请求](/go/docs/0.x/requests)中读取所需的数据，并返回一个[响应](/go/docs/0.x/responses)。例如，下面是一个位于 `handlers/posts/posts.go` 的 `posts` 包。其中的 `Index` 处理器列出所有文章，`Show` 显示单篇文章，而 `Store` 则根据提交的表单创建一篇文章：

```go
package posts

import (
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type NewPost struct {
	Title string `json:"title"`
	Body  string `json:"body"`
}

func (f *NewPost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(255)),
		rule.Field(&f.Body, rule.Required),
	)
}

func Index(r *web.Request) *web.Response {
	posts, err := model.Query[models.Post]().Latest("created_at").Get(r)
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Index", inertia.Props{"posts": posts})
}

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Show", inertia.Props{"post": post})
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[NewPost]()
	if err != nil {
		return web.Fail(err)
	}

	post := models.Post{Title: form.Title, Body: form.Body}
	if err := model.Create(r, &post); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("posts.show", "post", &post)
}
```

每个处理器只从请求中读取它所需的内容：

- `Show` 会查找[路由路径所指定的文章](/go/docs/0.x/models#finding-a-model-from-a-route)，例如 `/posts/42` 对应 ID 为 42 的文章。如果没有文章具有该 ID，`model.FromRoute` 会返回一个错误，而 `web.Fail` 会响应一个 `404` 页面。
- `Store` 会将表单输入[验证](/go/docs/0.x/validation)并解析为 `NewPost`。如果输入无效，`web.Fail` 会带着错误信息将用户返回到表单页面。否则，`Store` 会创建该文章并重定向到新文章的页面。

当处理器收到错误（例如数据库查询失败）时，它会返回 `web.Fail(err)`。Laravel 会将该错误[渲染](/go/docs/0.x/errors)为响应（例如错误页面），并在其为服务端错误时进行报告。如果处理器需要以特定的状态码作出响应（例如对无权查看某篇文章的用户返回 `403`），可以返回 `web.Abort(http.StatusForbidden)`。要了解更多信息，请查阅错误处理指南中的 [HTTP 错误](/go/docs/0.x/errors#http-errors)一节。

<a id="handlers-and-routes" name="handlers-and-routes"></a>
### 处理器与路由

编写好处理器后，在路由文件（如 `routes/web.go`）中将路由指向它。当请求匹配该路由路径时，Laravel 会读取请求体并调用该处理器：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/posts"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/posts", posts.Index).Name("posts.index")
	route.Get("/posts/{post}", posts.Show).Name("posts.show")
	route.Post("/posts", posts.Store).Name("posts.store")
}
```

路由名称可以让应用的其他部分在不重复编写路径的情况下链接到该路由。例如，`urls.Route(r, "posts.show", "post", &post)` 会返回该文章的 URL，如 `http://example.com/posts/42`。要了解更多信息，请查阅路由指南中的[命名路由](/go/docs/0.x/routing#named-routes)一节。

有些处理器只应针对特定用户运行，例如创建文章的处理器只应允许已登录用户访问。要在处理器运行之前检查请求，可以为该处理器的路由附加一个[中间件](/go/docs/0.x/middleware#assigning-middleware-to-routes)。例如，`auth.Authenticate` 会将访客重定向到你的登录页面：

```go
import "go.laravel.com/auth"

route.Post("/posts", posts.Store).Name("posts.store").Middleware(auth.Authenticate{})
```

许多包都包含同一组处理器：`Index`、`Create`、`Store`、`Show`、`Edit`、`Update` 和 `Destroy`，分别用于列出、创建、显示、修改和删除模型。与其为它们逐个注册路由，不如使用 `route.Resource` 一次性注册全部路由。要了解更多信息，请查阅路由指南中的[资源路由](/go/docs/0.x/routing#resource-routes)一节。

<a id="reading-the-request" name="reading-the-request"></a>
## 读取请求

每个处理器都具有相同的签名 `func(r *web.Request) *web.Response`，并从 `r` 中读取所需内容。该请求内嵌了 Go 的 `*http.Request`，因此 `r.Header`、`r.URL` 和 `r.PathValue` 都是你已经熟悉的标准属性与方法。请求本身也是一个[上下文（Context）](/go/docs/0.x/context)，因此请将 `r` 传递给任何需要等待的操作（例如数据库查询）。这样，[当请求结束时](/go/docs/0.x/context#when-a-request-ends)（例如访客关闭页面），查询也会随之停止。

以下是处理器最常进行的调用：

| 调用 | 返回内容 |
| --- | --- |
| `model.FromRoute[models.Post](r, "post")` | 由[路由参数](/go/docs/0.x/models#finding-a-model-from-a-route)指定的模型，或响应 `404` 的错误。 |
| `r.User[models.User]()` | [已登录的用户](/go/docs/0.x/authentication#retrieving-the-logged-in-user)，访客则返回 nil。 |
| `r.Validate[NewPost]()` | 经过[验证](/go/docs/0.x/validation)并解析到结构体中的请求体输入。 |
| `r.Query[PostFilters]()` | 解析到结构体中的请求[查询字符串](/go/docs/0.x/requests#query-string-input)。 |
| `r.PathValue("post")` | 字符串形式的[路由参数](/go/docs/0.x/routing#route-parameters)。 |
| `r.Session()` | 位于 `web` 路由组中的请求[会话](/go/docs/0.x/session)。 |
| `services.From(r)` | 你的应用[服务](#handlers-with-dependencies)。 |

Laravel 会在处理器运行之前读取请求体，因此格式错误或过大的请求体在进入你的代码之前就会失败。之后，处理器可以按任意顺序、任意次数读取用户、路由模型以及输入数据。例如，下面这个位于 `auth.Authenticate` 中间件之后路由上的处理器，会使用经过验证的表单数据更新已登录用户的个人资料，然后将其送回原来的页面：

```go
package profile

import (
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type EditProfile struct {
	Name string `json:"name"`
}

func (f *EditProfile) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
	)
}

func Update(r *web.Request) *web.Response {
	user := r.User[models.User]()

	form, err := r.Validate[EditProfile]()
	if err != nil {
		return web.Fail(err)
	}

	if err := model.Update(r, user, db.Values{"name": form.Name}); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

由于请求内嵌了 `*http.Request`，你也可以调用它的标准方法，例如 `r.FormValue`。不过，建议优先使用 `r.Validate` 及上述输入方法，而不是 `r.FormValue` 或自行解码 `r.Body`。标准方法会返回空值或必须由处理器自行转换为响应的错误，这会导致输入无效的用户无法看到具体出错原因。而使用 `r.Validate` 时，表单在重定向后会收到错误信息，JSON 客户端则会以 JSON 格式收到这些错误信息。

<a id="handlers-with-dependencies" name="handlers-with-dependencies"></a>
## 带依赖的处理器

许多处理器需要生命周期长于单次请求的组件，例如支付服务商的客户端或搜索索引。这些就是你应用的[服务](/go/docs/0.x/services)。Laravel 会在应用启动时根据[你的配置](/go/docs/0.x/configuration#your-own-settings)构建它们，处理器可以通过 `services.From(r)` 获取这些服务。例如，下面这个处理器会从计费服务中列出用户的账单：

```go
package invoices

import (
	"go.laravel.com/web"

	"app/services"
)

func Index(r *web.Request) *web.Response {
	invoices, err := services.From(r).Billing.Invoices(r)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(invoices)
}
```

中间件同样可以在其接收的请求上调用 `services.From(r)`。处理器下层的函数则接收 `ctx context.Context` 并调用 `services.From(ctx)`，因此它们也可以在任务或命令中正常工作。某个包自身的服务则从该包中获取，例如 `inspire.From(r)`。要了解更多信息，请查阅扩展包指南中的[服务](/go/docs/0.x/packages#services)一节。

在测试中，你可以将某个服务替换为模拟实现（fake），例如一个从不扣款的计费客户端。测试构建的每个应用实例都拥有各自独立的服务，因此测试结束后你无需手动还原。要了解具体做法，请查阅测试指南中的[替换依赖](/go/docs/0.x/testing#replacing-dependencies)一节。

属于单次请求的值（例如已登录用户）不属于服务，而是由请求的上下文（Context）携带。如果你想让中间件添加自定义的值（例如子域名所指代的团队），请查阅上下文指南中的[添加自定义值](/go/docs/0.x/context#adding-values-of-your-own)一节。

<a id="standard-handlers" name="standard-handlers"></a>
## 标准处理器

Go 生态系统的很大一部分都是围绕 `net/http` 编写的，许多库都会为你提供 `http.Handler`，例如 Prometheus 指标端点或反向代理。要在你的应用中提供这类处理器，可以使用 `route.Handle` 将其挂载。该处理器随后会响应该路径上的所有请求方法：

```go
import (
	"github.com/prometheus/client_golang/prometheus/promhttp"

	"go.laravel.com/config"
	"go.laravel.com/routing"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Handle("/metrics", promhttp.Handler())
}
```

该路由仍然会运行其上的中间件，因此你可以将标准处理器放在 `auth.Authenticate` 之后。Laravel 不会预先读取请求体，因此标准处理器可以自行读取请求体。

若要仅针对单个请求方法挂载标准处理器，可以像使用 `http.ServeMux` 一样在模式（pattern）开头加上请求方法。例如，某个支付服务商的库可能会为其 `POST` 请求提供一个 `webhook` 处理器：

```go
route.Handle("POST /webhooks/stripe", webhook)
```

对于标准处理器，请使用 `route.Handle` 而不是 `route.Post`，因为 `route.Post` 路由会在处理器运行前读取表单请求体。如果你想同时使用标准中间件，请查阅中间件指南中的[标准中间件](/go/docs/0.x/middleware#standard-middleware)一节。

你的应用本身也是一个 `http.Handler`。因此，你可以用自己的 `http.Server` 来托管 `laravel.New` 返回的值，或者将你的应用挂载到一个更大的程序中。
