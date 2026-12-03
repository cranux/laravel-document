# 响应

- [简介](#introduction)
- [创建响应](#creating-responses)
    - [文本与 JSON](#text-and-json)
    - [HTML](#html)
    - [Inertia](#inertia)
    - [已创建与无内容](#created-and-no-content)
    - [状态码与响应头](#status-codes-and-headers)
    - [Cookie](#cookies)
- [重定向](#redirects)
    - [重定向到路由](#redirecting-to-routes)
    - [携带闪存 Session 数据重定向](#redirecting-with-flashed-session-data)
    - [重定向到原定页面](#redirecting-to-the-intended-page)
    - [重定向状态码](#redirect-status-codes)
- [文件](#files)
    - [文件下载](#file-downloads)
    - [文件响应](#file-responses)
    - [下载动态生成的内容](#downloads-of-generated-content)
- [流式响应](#streamed-responses)
    - [流式 JSON 响应](#streamed-json-responses)
    - [事件流](#event-streams)
- [自定义响应](#responses-of-your-own)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

应用程序中的每个路由和处理器都会返回一个 HTTP 响应，以发送回用户的浏览器或 API 客户端。在 Laravel 中，每个[处理器](/go/docs/0.x/handlers)都会返回一个 `*web.Response`，而 `web` 包针对每种响应类型都提供了相应的函数，例如 `web.JSON`、`web.View` 和 `web.Redirect`。

无论处理器返回纯文本、JSON、渲染后的视图、重定向、文件下载还是实时数据流，Laravel 都会为你处理状态码、响应头和响应体。每个函数都会返回一个响应对象，你可以在将其返回之前继续对其进行修改，例如设置状态码或附加响应头。

<a id="creating-responses" name="creating-responses"></a>
## 创建响应

<a id="text-and-json" name="text-and-json"></a>
### 文本与 JSON

最基础的响应是纯文本，你可以使用 `web.Text` 返回：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/routing"
	"go.laravel.com/web"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/", func(r *web.Request) *web.Response {
		return web.Text("Hello World")
	})
}
```

在构建 API 或返回结构化数据时，可以将任意值传给 `web.JSON`。Laravel 会将该值编码为 JSON，并将 `Content-Type` 响应头设置为 `application/json`。结构体将根据其 `json` 标签进行编码：

```go
package health

import "go.laravel.com/web"

type Health struct {
	Status  string `json:"status"`
	Version string `json:"version"`
}

func Show(r *web.Request) *web.Response {
	return web.JSON(Health{Status: "ok", Version: "1.0.0"})
}
```

对于不需要专门定义结构体的小型负载，你可以直接传入一个 map：

```go
return web.JSON(map[string]any{"status": "ok", "version": "1.0.0"})
```

由于[模型](/go/docs/0.x/models)本身就是带有 `json` 标签的结构体，你也可以直接返回单个模型或模型切片：

```go
package users

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Index(r *web.Request) *web.Response {
	users, err := model.Query[models.User]().Get(r)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(users)
}
```

任何带有 `json:"-"` 标签的字段都会从 JSON 中省略。应用程序中的 `User` 模型就以这种方式标记了 `Password` 和 `RememberToken` 字段，因此它们不会暴露在 JSON 响应中。

<a id="html" name="html"></a>
### HTML

当你需要在服务端渲染 HTML 页面时，可以使用 `web.View` 返回一个[视图](/go/docs/0.x/views)。传入视图名称和用于渲染的数据：

```go
package pages

import "go.laravel.com/web"

func About(r *web.Request) *web.Response {
	return web.View("about", map[string]any{"Company": "Laravel"})
}
```

有时你已经拥有受信任的现成 HTML 内容，例如构建步骤从 Markdown 生成的服务条款页面。可以将其传给 `web.HTML` 以 HTML 页面的形式发送。`web.HTML` 会按原样发送你传入的字符串，不会进行转义，因此切勿在其中放入来自用户的数据。在这个示例中，生成的 `terms.html` 位于处理器文件旁边，并通过 `//go:embed` 编译进应用程序中：

```go
package legal

import (
	_ "embed"

	"go.laravel.com/web"
)

//go:embed terms.html
var terms string

func Terms(r *web.Request) *web.Response {
	return web.HTML(terms)
}
```

<a id="inertia" name="inertia"></a>
### Inertia

如果你想使用 React、Vue 或 Svelte 构建前端，而无需构建和维护单独的 API，可以返回一个 [Inertia](/go/docs/0.x/inertia) 响应，而不是服务端渲染的视图。将前端页面组件的名称及其 props 传给 `inertia.Render`：

```go
package posts

import (
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Show", inertia.Props{"post": post})
}
```

要了解更多关于渲染 Inertia 页面、共享数据以及在前端处理表单的内容，请参阅 [Inertia 指南](/go/docs/0.x/inertia)。

<a id="created-and-no-content" name="created-and-no-content"></a>
### 已创建与无内容

在构建 JSON API 时，通常会在创建资源后返回 `201 Created`，在删除资源后返回 `204 No Content`。Laravel 提供了 `web.Created` 来将值编码为 JSON 并附带 `201` 状态码，以及 `web.NoContent` 来发送空的 `204` 响应。

在这个 `posts` 处理器包中，`StorePost` 是文章的[已验证输入](/go/docs/0.x/validation#defining-the-input)，`Store` 为已登录用户创建文章，`Destroy` 则删除路由指定的文章：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type StorePost struct {
	Title string `json:"title"`
	Body  string `json:"body"`
}

func (f *StorePost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(255)),
		rule.Field(&f.Body, rule.Required),
	)
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StorePost]()
	if err != nil {
		return web.Fail(err)
	}

	post := models.Post{UserID: models.CurrentUser(r).ID, Title: form.Title, Body: &form.Body}
	if err := model.Create(r, &post); err != nil {
		return web.Fail(err)
	}

	return web.Created(post)
}

func Destroy(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	if err := model.Delete(r, &post); err != nil {
		return web.Fail(err)
	}

	return web.NoContent()
}
```

如果你还想告知客户端新文章的所在位置，可以附加一个包含该文章 URL 的 `Location` 响应头。[`urls.Route`](/go/docs/0.x/urls#models-and-your-own-types) 会根据路由名称和文章对象生成 URL：

```go
link, err := urls.Route(r, "posts.show", "post", &post)
if err != nil {
	return web.Fail(err)
}

return web.Created(post).WithHeader("Location", link)
```

<a id="status-codes-and-headers" name="status-codes-and-headers"></a>
### 状态码与响应头

有时处理器需要返回 `200 OK` 以外的状态码，例如在将后台导出任务加入队列后返回 `202 Accepted`。要设置状态码，可以在任意响应上链式调用 `WithStatus`：

```go
package exports

import (
	"net/http"

	"go.laravel.com/web"
)

func Store(r *web.Request) *web.Response {
	// Queue the export...

	return web.Text("Your export is being prepared.").WithStatus(http.StatusAccepted)
}
```

要向任意响应附加响应头，可以链式调用 `WithHeader`，每个响应头调用一次。你附加的响应头会替换任何同名的已有响应头，包括视图默认的 `Content-Type` 等响应头：

```go
func Feed(r *web.Request) *web.Response {
	return web.View("feed", nil).WithHeader("Content-Type", "application/rss+xml")
}

func Report(r *web.Request) *web.Response {
	return web.View("reports.show", nil).
		WithHeader("Cache-Control", "no-store").
		WithHeader("X-Frame-Options", "DENY")
}
```

如果你想为响应头添加第二个值而不是替换它，可以使用响应的 `Header` 字段（它是一个标准的 `http.Header`），例如 `res.Header.Add("Link", next)`。要为整个路由设置缓存响应头，请使用 [`CacheHeaders` 中间件](/go/docs/0.x/middleware#cache-headers)。

由于每种响应都是 `*web.Response`，处理器的不同分支可以返回不同类型的响应。例如，以下处理器会向 API 客户端返回 JSON，而向浏览器返回视图：

```go
func Show(r *web.Request) *web.Response {
	report := map[string]any{"title": "Q3 Sales", "total": 1200}

	if r.ExpectsJSON() {
		return web.JSON(report)
	}

	return web.View("reports.show", report)
}
```

要返回错误状态，可以传入状态码调用 `web.Abort`，或传入错误对象调用 `web.Fail`。Laravel 会为浏览器将[错误](/go/docs/0.x/errors)渲染为页面，为 API 客户端渲染为 JSON，并将你链式附加到错误响应上的任何响应头和 Cookie 一并发送：

```go
return web.Abort(http.StatusServiceUnavailable).WithHeader("Retry-After", "60")
```

<a id="cookies" name="cookies"></a>
### Cookie

有时处理器需要在用户的浏览器中存储一个小型值，例如用户偏好的配色主题。你可以使用 `WithCookie` 将 Cookie 附加到任何传出响应上，并使用 `WithoutCookie` 从浏览器中移除 Cookie。`cookie` 包用于构建 Cookie，而 `cookie.Forever` 会创建一个在浏览器允许的最长时间内保持有效的 Cookie：

```go
package settings

import (
	"go.laravel.com/cookie"
	"go.laravel.com/web"
)

func UpdateTheme(r *web.Request) *web.Response {
	return web.Back().WithCookie(cookie.Forever("theme", "dark"))
}

func ForgetTheme(r *web.Request) *web.Response {
	return web.Back().WithoutCookie("theme")
}
```

要了解更多关于 Cookie 生命周期、属性以及 Laravel 如何加密 Cookie 的信息，请参阅 [Cookie 指南](/go/docs/0.x/cookies)。

<a id="redirects" name="redirects"></a>
## 重定向

在保存表单或完成某项操作后，通常需要将用户跳转到另一个页面，而不是直接渲染页面。要重定向到某个路径或完整 URL（例如支付服务商的结账页面），可以返回 `web.Redirect`。要将用户送回他们来源的页面，可以返回 `web.Back`：

```go
func Dashboard(r *web.Request) *web.Response {
	return web.Redirect("/home/dashboard")
}

func Update(r *web.Request) *web.Response {
	// Save the user's settings...

	return web.Back()
}
```

当提交的表单无效时，你无需手动重定向回去。当你将验证错误传给 `web.Fail` 时，Laravel 会带着错误信息和用户的输入自动将用户重定向回表单页面。要了解更多信息，请参阅验证指南中关于[验证响应](/go/docs/0.x/validation#validation-responses)的章节。

<a id="redirecting-to-routes" name="redirecting-to-routes"></a>
### 重定向到路由

要重定向到应用程序中的某个[命名路由](/go/docs/0.x/routing#named-routes)，可以使用路由名称调用 `web.RedirectRoute`。如果以后更改了该路由的路径，重定向也会随之更新。在路由名称之后，以键值对的形式成对传入路由参数。例如，创建文章的处理器可以重定向到新文章的页面：

```go
return web.RedirectRoute("posts.show", "post", &post)
```

Laravel 会使用文章的 ID 填充 `post` 参数；当路由指定了 slug 字段（例如 `/posts/{post:slug}`）时，则会使用其 slug 填充。要了解更多信息，请参阅 URL 生成指南中关于[模型与自定义类型](/go/docs/0.x/urls#models-and-your-own-types)的章节。

要向重定向附加查询参数（例如当前激活的选项卡或筛选条件），可以链式调用 `WithQuery` 并传入 `url.Values`。要让用户滚动到目标页面的特定区域（例如文章的评论区），可以链式调用 `WithFragment`。例如，下面的代码会重定向到 `/posts/42?tab=comments#reply`：

```go
return web.RedirectRoute("posts.show", "post", &post).
	WithQuery(url.Values{"tab": {"comments"}}).
	WithFragment("reply")
```

<a id="redirecting-with-flashed-session-data" name="redirecting-with-flashed-session-data"></a>
### 携带闪存 Session 数据重定向

重定向到新页面与[将数据闪存到 Session](/go/docs/0.x/session#flash-data) 常常搭配使用，例如显示一个确认表单已保存的横幅提示。要为下一次请求闪存一个值，可以在重定向上链式调用 `With`：

```go
func Update(r *web.Request) *web.Response {
	// Update the user's profile...

	return web.Back().With("status", "Profile saved.")
}
```

闪存的值仅在下一次请求中可用。视图可以通过 [`session "status"`](/go/docs/0.x/templates#session-data) 读取它。如果你的应用程序使用 Inertia，请改用 [`inertia.Flash`](/go/docs/0.x/inertia#flash-data) 来闪存该值，这样下一个页面就能在其闪存数据中接收到它。

如果处理器中的某项检查失败（例如优惠券已过期），你可以将用户重定向回去，并在对应字段旁显示错误。在重定向上链式调用 `WithError` 并传入字段名和错误消息，同时链式调用 `WithInput`，以便表单可以[回填之前的输入](/go/docs/0.x/requests#old-input)：

```go
return web.Back().WithError("coupon", "That coupon has expired.").WithInput()
```

可以继续链式调用 `WithError` 为更多字段附加错误，或在[表单验证](/go/docs/0.x/validation)失败后重定向时向 `WithErrors` 传入 `*web.InputError`。由于闪存数据存储在 Session 中，重定向上的 `With`、`WithInput`、`WithError` 和 `WithErrors` 仅适用于 `web` 中间件组中的路由。

<a id="redirecting-to-the-intended-page" name="redirecting-to-the-intended-page"></a>
### 重定向到原定页面

当访客访问需要身份验证的页面时，[`Authenticate`](/go/docs/0.x/authentication#redirecting-guests) 中间件会将该页面的 URL 存储到 Session 中，并将访客重定向到登录页面。在他们登录后，`auth.RedirectIntended` 会将其重定向到他们最初请求的页面。如果 Session 中没有记录此类页面，则会重定向到你传入的路径（也可以使用 `auth.RedirectIntendedRoute` 回退到指定的命名路由）：

```go
package login

import (
	"go.laravel.com/auth"
	"go.laravel.com/web"
)

func Store(r *web.Request) *web.Response {
	// Log the user in...

	return auth.RedirectIntendedRoute("dashboard")
}
```

<a id="redirect-status-codes" name="redirect-status-codes"></a>
### 重定向状态码

默认情况下，重定向会返回 `302 Found` 状态码。如果你需要其他状态码，可以在重定向上链式调用 `WithStatus`，例如用 `http.StatusSeeOther` 返回 `303`，或者用 `http.StatusMovedPermanently` 表示页面已永久迁移：

```go
return web.Redirect("/login").WithStatus(http.StatusSeeOther)

return web.Redirect("/pricing").WithStatus(http.StatusMovedPermanently)
```

如果旧地址不需要单独的处理器，你可以改为注册一个[重定向路由](/go/docs/0.x/routing#redirect-routes)。

如果你的应用程序使用 Inertia，Laravel 会在 `PUT`、`PATCH` 和 `DELETE` 请求之后[自动将 `302` 重定向转换为 `303`](/go/docs/0.x/inertia#redirects)，因此你无需手动设置状态码。

<a id="files" name="files"></a>
## 文件

某些文件不应公开访问，例如只有文件所有者才能查看的发票和报告。在检查用户具备访问权限后，你可以从处理器返回磁盘上的文件。

<a id="file-downloads" name="file-downloads"></a>
### 文件下载

要提示用户的浏览器下载文件，可以返回 `web.Download`，并传入文件路径以及浏览器保存该文件时应使用的名称。将名称传为 `""` 可保留文件原本的名称：

```go
func Report(r *web.Request) *web.Response {
	return web.Download("storage/reports/q3.pdf", "Q3 Report.pdf")
}
```
<a id="file-responses" name="file-responses"></a>
### 文件响应

如果希望在浏览器中直接显示文件（例如图片或 PDF）而不是触发下载，可以返回 `web.File`。例如，下面这个处理器会显示路由中指定 ID 的发票（如 `/invoices/{invoice}`）：

```go
package invoices

import (
	"fmt"

	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	id, err := r.PathInt("invoice")
	if err != nil {
		return web.Fail(err)
	}

	return web.File(fmt.Sprintf("storage/invoices/%d.pdf", id))
}
```

对于 `web.Download` 和 `web.File`，Laravel 都会根据文件扩展名设置 `Content-Type` 响应头，并响应条件请求和范围请求，以便浏览器缓存文件或实现断点续传。如果文件不存在，Laravel 会返回 `404` 响应。相对路径将基于应用程序的[基础路径](/go/docs/0.x/configuration#the-base-path)解析，而非进程的工作目录。

> [!WARNING]
> 切勿直接根据不可信的用户输入（例如从 `r.PathValue` 获取的原始文件名）来拼接文件路径。包含 `..` 或以 `/` 开头的路径可能会让用户读取到应用程序有权限访问的任意文件。请改用整数 ID（如 `r.PathInt` 返回的值）、从数据库中查询路径，或直接通过[存储磁盘](/go/docs/0.x/filesystem)提供文件。

如果存储的文件没有扩展名，可以使用 `WithHeader` 手动设置其内容类型：

```go
return web.File(fmt.Sprintf("storage/avatars/%d", id)).WithHeader("Content-Type", "image/png")
```

如果你仅为了本次响应而在磁盘上生成了一个临时文件（例如一次性导出），可以通过 `r.OnFinish` 注册一个用于删除该文件的函数。Laravel 会在响应发送完成后调用该函数：

```go
path := "storage/exports/tmp-users.csv"

// Write the export...

r.OnFinish(func() { os.Remove(path) })

return web.Download(path, "users.csv")
```

对于位于你配置的[存储磁盘](/go/docs/0.x/filesystem)（例如 S3 存储桶）上的文件，可以使用 `web.DiskFile` 和 `web.DiskDownload`。这两个函数都接收磁盘实例以及文件在该磁盘上的路径，而 `storage.From` 会返回应用程序的默认磁盘：

```go
return web.DiskDownload(storage.From(r), "invoices/2026-11.pdf", "invoice.pdf")
```

> [!NOTE]
> Laravel 无需定义路由即可直接提供 `public` 目录中的文件。`web.File` 和 `web.Download` 适用于由处理器决定是否允许访问的私有文件。

<a id="downloads-of-generated-content" name="downloads-of-generated-content"></a>
### 生成内容的下载

有时你可能希望直接将动态生成的内容作为下载提供（例如 CSV 导出），而无需先在磁盘上写入临时文件。只需传入文件名和任意 `io.Reader` 并返回 `web.Attachment`，Laravel 就会根据文件名设置内容类型：

```go
package users

import (
	"encoding/csv"
	"strings"

	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Export(r *web.Request) *web.Response {
	users, err := model.Query[models.User]().Get(r)
	if err != nil {
		return web.Fail(err)
	}

	var export strings.Builder

	rows := csv.NewWriter(&export)
	rows.Write([]string{"name", "email"})
	for _, user := range users {
		rows.Write([]string{user.Name, user.Email})
	}
	rows.Flush()

	return web.Attachment("users.csv", strings.NewReader(export.String()))
}
```

`web.Attachment` 会边读取边发送内容，因此你也可以直接转发来自其他服务的下载流，而无需将其全部缓存在内存中。例如，下面这个处理器会发送计费服务返回的发票 PDF。下载发送完成后，Laravel 会关闭计费服务的响应体：

```go
package invoices

import (
	"net/http"

	"go.laravel.com/httpclient"
	"go.laravel.com/web"
)

func Download(r *web.Request) *web.Response {
	invoice, err := httpclient.EnsureSuccessful().
		Stream(r, http.MethodGet, "https://billing.example.com/invoices/7.pdf")
	if err != nil {
		return web.Fail(err)
	}

	return web.Attachment("invoice.pdf", invoice.Body)
}
```

对于大型导出任务，将整个文件保存在内存中并不现实。此时请改用 [`web.StreamDownload`](#streamed-responses)，它会在你的代码写入每一行数据时立即发送。

<a id="streamed-responses" name="streamed-responses"></a>
## 流式响应

有些响应需要较长时间才能生成完毕，例如逐个 Token 返回的 AI 模型回复，或部署任务的实时输出。流式响应无需等到整个响应全部准备就绪，只要你的代码写入一部分内容，就会立即将其发送给客户端。

要返回流式响应，请传入一个用于写入响应体的函数并返回 `web.Stream`。Laravel 会在处理器返回后调用该函数，并将每次写入的内容立即发送给客户端：

```go
package deploys

import (
	"fmt"
	"io"

	"go.laravel.com/web"
)

func Deploy(r *web.Request) *web.Response {
	return web.Stream(func(w io.Writer) error {
		for _, step := range []string{"Building", "Migrating", "Done"} {
			// Run the step...

			if _, err := fmt.Fprintln(w, step); err != nil {
				return err
			}
		}

		return nil
	})
}
```

一旦客户端断开连接，写入操作就会失败，因此返回写入错误即可停止你的函数执行。如果你的函数返回了其他任何错误，Laravel 会[报告](/go/docs/0.x/errors#reporting-errors)该错误并直接中断响应，从而让客户端能够感知到流被意外截断。当你的函数开始运行时，Laravel 已经发送了状态码和响应头，因此无法再将错误渲染为错误页面。请在返回流之前，先在处理器中完成所有可以提前检查的事项（例如用户是否有权查看该部署）。

流式响应默认使用 `text/plain`。如需发送其他内容类型，可以在响应上链式调用 `WithHeader`：

```go
func Answer(r *web.Request) *web.Response {
	return web.Stream(func(w io.Writer) error {
		_, err := io.WriteString(w, "# Summary\n\nHere is the streamed Markdown reply.")

		return err
	}).WithHeader("Content-Type", "text/markdown")
}
```

如果你希望浏览器将流保存为文件，请改为返回 `web.StreamDownload`。它接收文件名以及同类型的写入函数，并根据文件名设置内容类型。例如，下面这个处理器使用 [`LazyByID`](/go/docs/0.x/models#chunking-and-streaming) 从数据库中每次读取 1,000 篇文章，并将每篇文章作为一行 CSV 流式输出：

```go
package posts

import (
	"encoding/csv"
	"io"
	"strconv"

	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Export(r *web.Request) *web.Response {
	posts := model.Query[models.Post]().LazyByID(r, 1000)

	return web.StreamDownload("posts.csv", func(w io.Writer) error {
		rows := csv.NewWriter(w)
		for post, err := range posts {
			if err != nil {
				return err
			}
			if err := rows.Write([]string{strconv.FormatInt(post.ID, 10), post.Title}); err != nil {
				return err
			}
		}

		rows.Flush()

		return rows.Error()
	})
}
```

路由的[超时](/go/docs/0.x/routing#timeouts)限制仅作用于处理器本身，而不包含流式传输过程，因此只要仍有数据需要发送，流就可以一直持续运行。

> [!NOTE]
> Laravel 会在处理器返回之后、发送响应体之前保存会话。请在返回流之前的处理器代码中完成所有[会话](/go/docs/0.x/session)更改，而不要在写入流的函数内部修改。

在前端，你可以使用 `@laravel/stream-react` 或 `@laravel/stream-vue` 中的 `useStream` Hook 来消费流式响应。请为你的前端框架安装对应的包：

```shell
npm install @laravel/stream-react
```

`useStream` 会发送 `POST` 请求，因此请在 `routes/web.go` 中使用 `route.Post` 注册路由，例如 `route.Post("/deploy", deploys.Deploy)`。该 Hook 会从 `web` 路由组设置的 `XSRF-TOKEN` Cookie 中读取 CSRF Token。一旦你调用 `send`，Hook 就会自动将每个传入的数据块追加到 `data` 中：

```tsx
import { useStream } from "@laravel/stream-react";

export default function Deploy() {
    const { data, isFetching, isStreaming, send } = useStream("/deploy");

    return (
        <div>
            <pre>{data}</pre>
            {isFetching && <p>Connecting...</p>}
            <button onClick={() => send({})} disabled={isStreaming}>
                Deploy
            </button>
        </div>
    );
}
```

<a id="streamed-json-responses" name="streamed-json-responses"></a>
### 流式 JSON 响应

当需要以 JSON 格式返回庞大的列表（例如数据库中的所有用户）时，一次性将整个列表加载到内存中既慢又耗费资源。此时可以改用 `web.StreamJSON`，它会在每个元素到达时立即进行编码并发送。

向 `web.StreamJSON` 传入一个迭代器，例如模型查询的 [`LazyByID`](/go/docs/0.x/models#chunking-and-streaming)，它会分批从数据库中读取行。Laravel 会将这些元素作为一个 JSON 数组发送：

```go
package users

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Index(r *web.Request) *web.Response {
	return web.StreamJSON(model.Query[models.User]().LazyByID(r, 500)) // [{"id":1,...},...]
}
```

如果你更希望将该数组包装在 JSON 对象的某个顶层键下，可以构造一个带有 `Key` 的 `web.JSONStream` 并调用其 `Response` 方法：

```go
return web.JSONStream[models.User]{
	Items: model.Query[models.User]().LazyByID(r, 500),
	Key:   "users",
}.Response() // {"users":[{"id":1,...},...]}
```

如果查询在中途失败，Laravel 会[报告](/go/docs/0.x/errors#reporting-errors)该错误并直接中断响应，这样客户端看到的就是不完整的 JSON，而不会误以为列表已经完整返回。

在前端，`@laravel/stream-react` 或 `@laravel/stream-vue` 中的 `useJsonStream` Hook 会读取流式响应，并在流结束时解析 JSON：

```tsx
import { useJsonStream } from "@laravel/stream-react";

type User = {
    id: number;
    name: string;
    email: string;
};

export default function Users() {
    const { data, send } = useJsonStream<{ users: User[] }>("/users");

    return (
        <div>
            <ul>
                {data?.users.map((user) => (
                    <li key={user.id}>{user.name}</li>
                ))}
            </ul>
            <button onClick={() => send({})}>Load Users</button>
        </div>
    );
}
```

<a id="event-streams" name="event-streams"></a>
### 事件流

当你想在服务端发生变化时实时向页面推送更新（例如在作者发布文章时实时显示文章数量的仪表盘），可以通过一条长连接发送服务器发送事件（`text/event-stream`）。只需传入一个为每个 `web.Event` 调用 `send` 并返回错误的函数，即可返回 `web.StreamEvents`。未设置 `Name` 的事件会作为 `update` 事件发送。例如，下面这个处理器每五秒发送一次文章数量：

```go
package posts

import (
	"time"

	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Count(r *web.Request) *web.Response {
	return web.StreamEvents(func(send func(web.Event) error) error {
		ticker := time.NewTicker(5 * time.Second)
		defer ticker.Stop()

		for {
			count, err := model.Query[models.Post]().Count(r)
			if err != nil {
				return err
			}
			if err := send(web.Event{Data: count}); err != nil {
				return err
			}

			select {
			case <-r.Done():
				return nil
			case <-ticker.C:
			}
		}
	})
}
```

一旦客户端断开连接，`send` 就会失败，因此返回其错误即可干净地终止函数。如果你的函数返回了其他任何错误，Laravel 会[报告](/go/docs/0.x/errors#reporting-errors)该错误并结束事件流，而不会发送最终的 `</stream>` 事件。请确保函数在请求结束时停止运行（如示例中通过 `r.Done()` 所做的那样），否则即使用户离开了页面，它仍会继续运行。如果你已经有一个不会出错的 `iter.Seq[web.Event]`，可以直接将其传给 `web.Events`。

当事件的 `Data` 为字符串或 `[]byte` 时，Laravel 会原样发送该数据；否则会将其编码为 JSON 发送。如果你想为事件指定一个自定义名称以便浏览器单独监听，可以设置它的 `Name`。如需发送 HTML（例如每当有新文章发布时推送一行表格 HTML），可以传入包含视图名称和数据的 `web.Partial`，Laravel 会为该事件渲染对应视图：

```go
if err := send(web.Event{
	Name: "post-published",
	Data: web.Partial{View: "posts.row", Data: post},
}); err != nil {
	return err
}
```

在前端，`@laravel/stream-react` 或 `@laravel/stream-vue` 中的 `useEventStream` Hook 会监听 `update` 事件，并在每个事件到达时更新 `message`：

```tsx
import { useEventStream } from "@laravel/stream-react";

export default function PostCount() {
    const { message } = useEventStream("/posts/count");

    return <div>{message}</div>;
}
```

当迭代器中的所有事件都发送完毕后，Laravel 会发送一个包含 `</stream>` 的最终 `update` 事件，以便 `@laravel/stream` Hook 知道事件流已经结束。如果你使用浏览器的 `EventSource` API 手动消费事件流，请在收到 `</stream>` 时关闭连接，以免浏览器自动重连：

```js
const source = new EventSource("/posts/count");

source.addEventListener("update", (event) => {
    if (event.data === "</stream>") {
        source.close();

        return;
    }

    console.log(event.data);
});
```

如果你想发送不同的结束事件，或者完全省略结束事件，可以构造一个 `web.EventStream` 并调用其 `Response` 方法：

```go
return web.EventStream{
	Events: events,
	End:    &web.Event{Name: "done", Data: "complete"},
}.Response()

return web.EventStream{
	Events:          events,
	WithoutEndEvent: true,
}.Response()
```

在没有事件到达期间，Laravel 每 15 秒会发送一条注释，以防止代理服务器关闭连接。

<a id="responses-of-your-own" name="responses-of-your-own"></a>
## 自定义响应

如果应用程序中有多个处理器返回同一种响应，你可以为它定义一个返回 `*web.Response` 的专属函数。例如，一个将后台任务加入队列的 API 可以定义一个 `Accepted` 函数，将载荷编码为 JSON 并返回 `202 Accepted` 状态码：

```go
package responses

import (
	"net/http"

	"go.laravel.com/web"
)

// Accepted answers a request whose work was queued.
func Accepted(value any) *web.Response {
	return web.JSON(value).WithStatus(http.StatusAccepted)
}
```

现在处理器就可以返回 `responses.Accepted(job)` 了；而且由于它返回的是 `*web.Response`，处理器还可以像操作其他任何响应一样，在其上链式调用 `WithHeader`、`WithCookie` 和 `WithoutCookie`。

<a id="testing" name="testing"></a>
## 测试

要测试路由返回的响应，可以使用[测试客户端](/go/docs/0.x/testing)发送请求，并在每个响应上链式调用断言。例如，下面这些测试会检查 `/feed` 是否返回 RSS 内容类型，以及保存个人资料后是否会附带状态消息重定向回原页面。`From` 用于设置请求的来源页面，而 `AssertRedirectBack` 则用于检查响应是否重定向回了该页面：

```go
package feature_test

import (
	"net/url"
	"testing"

	"app/tests"
)

func TestTheFeedIsRSS(t *testing.T) {
	tests.New(t).Get("/feed").
		AssertOK().
		AssertHeader("Content-Type", "application/rss+xml")
}

func TestSavingTheProfileRedirectsBack(t *testing.T) {
	tests.New(t).From("/profile").Post("/profile", url.Values{"name": {"Taylor"}}).
		AssertRedirectBack().
		AssertSessionHas("status", "Profile saved.")
}
```

测试客户端在返回前会将流式响应读取到末尾，因此 `AssertSee` 会检查整个流的响应体内容。如需了解更多关于断言状态码、响应头、Cookie、重定向和 JSON 响应的内容，请参阅测试指南中的[可用断言](/go/docs/0.x/testing#available-assertions)章节。如果你想检查重定向目标页面的内容，请参阅[跟随重定向](/go/docs/0.x/testing#following-redirects)。
