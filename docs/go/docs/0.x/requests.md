# 请求

- [简介](#introduction)
- [访问请求](#accessing-the-request)
- [请求路径、主机与方法](#request-path-host-and-method)
- [请求头](#request-headers)
- [内容协商](#content-negotiation)
- [Cookie](#cookies)
- [输入](#input)
    - [获取输入](#retrieving-input)
    - [查询字符串输入](#query-string-input)
    - [原始请求体与 JSON](#the-raw-body-and-json)
    - [旧输入](#old-input)
- [文件](#files)
    - [获取上传的文件](#retrieving-uploaded-files)
    - [文件名、类型与扩展名](#file-names-types-and-extensions)
    - [保存上传的文件](#keeping-uploaded-files)
- [带类型与验证的输入](#typed-validated-input)
- [中间件中的输入](#input-in-middleware)
    - [转换输入](#transforming-input)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的 `web.Request` 让你能够处理应用当前正在响应的 HTTP 请求。通过它，你可以读取请求的 URL、请求头、Cookie，以及客户端提交的输入数据和文件。例如，注册表单的处理器可以读取用户输入的姓名和电子邮箱地址，而 API 端点可以读取客户端发送的 JSON 数据。

对于大多数表单和 API 端点，你无需逐个读取字段。相反，你可以将预期的输入描述为一个结构体，Laravel 会为你填充该结构体并验证输入数据。

<a id="accessing-the-request" name="accessing-the-request"></a>
## 访问请求

每个[处理器](/go/docs/0.x/handlers)和[中间件](/go/docs/0.x/middleware)都会将当前请求作为其第一个参数接收，因此你可以从 `r` 中读取请求头、Cookie、路由参数以及输入：

```go
package users

import (
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	id := r.PathValue("user")
	agent := r.Header.Get("User-Agent")

	// ...
	return web.Text(id + " (" + agent + ")")
}
```

Laravel 会在你的处理器运行之前读取请求体，因此 JSON 和表单输入都可以直接使用。`web.Request` 嵌入了 Go 的 `*http.Request`，所以你熟悉的来自 `net/http` 的字段和方法都保留了原有名称，例如 `r.Method`、`r.URL`、`r.Header` 和 `r.PathValue`。如果某个库接收标准请求对象，你可以向其传入 `r.Request`。

请求本身也是一个 `context.Context`。当你执行查询、调用缓存，或调用你自己编写的接收 `ctx` 参数的函数时，直接传入 `r` 本身即可。

<a id="request-path-host-and-method" name="request-path-host-and-method"></a>
## 请求路径、主机与方法

你的处理器通常需要知道请求发送到了哪里。例如，你可能需要根据请求路径在导航栏中高亮显示当前页面，或者根据完整 URL 构建链接。路径和方法是标准请求上的字段，同时请求还提供了多个用于读取其 URL 和主机的方法：

```go
import "net/http"

r.URL.Path     // "/users/1"
r.FullURL()    // "https://example.com/users/1?tab=posts"
r.Root()       // "https://example.com"
r.Host         // "example.com", with the port when the URL has one
r.Hostname()   // "example.com", without the port
r.IsSecure()   // Whether it was made over HTTPS
r.IP()         // The client's IP address, such as "203.0.113.5"

if r.Method == http.MethodPost {
	// ...
}
```

要检查路径是否匹配某个模式，请使用 `r.Is`。`*` 可以匹配路径中的任意部分，因此 `admin/*` 能够匹配 `/admin/users` 和 `/admin/users/1`。如果你传入多个模式，只要路径匹配其中任意一个，`r.Is` 就会返回 `true`：

```go
if r.Is("admin/*") {
	// ...
}
```

如果你的应用运行在负载均衡器之后，`r.IP`、`r.Host` 和 `r.IsSecure` 描述的是负载均衡器向你应用发起的请求，而不是客户端的原始请求。一旦你[将负载均衡器配置为受信任的代理](/go/docs/0.x/middleware#trusting-proxies)，它们就会改为描述客户端的请求。

有时你可能需要生成一个指向当前页面但带有不同查询字符串的链接，例如用于对列表排序或分页切换。使用 `r.FullURLWithQuery` 可以添加或替换查询参数，使用 `r.FullURLWithoutQuery` 可以移除它们。例如，在 `https://example.com/users?page=2` 页面上：

```go
import "net/url"

r.FullURLWithQuery(url.Values{"sort": {"name"}}) // "https://example.com/users?page=2&sort=name"
r.FullURLWithoutQuery("page")                    // "https://example.com/users"
```

要读取路由参数（例如 `/users/{user}` 中的 `{user}`），请使用 `r.PathValue` 或 `r.PathInt`。要了解更多关于路由参数的信息，或了解如何使用 `r.RouteIs` 检查哪个路由匹配了当前请求，请查阅路由指南中的[路由参数](/go/docs/0.x/routing#route-parameters)和[访问当前路由](/go/docs/0.x/routing#accessing-the-current-route)章节。

<a id="request-headers" name="request-headers"></a>
## 请求头

要读取客户端发送的请求头（例如发起请求的浏览器的 `User-Agent`），请使用标准的 `r.Header.Get`。当客户端未发送该请求头时，它会返回 `""`。如果你的 API 使用令牌验证客户端身份，`r.BearerToken` 会从 `Authorization: Bearer` 请求头中读取令牌，并在不存在时同样返回 `""`：

```go
agent := r.Header.Get("User-Agent")

token := r.BearerToken()
```

有时你需要获取客户端发送的所有请求头，例如在集成 Webhook 服务商时记录其发送的内容。`r.Header` 是一个标准的 `http.Header`，即从每个请求头名称到其值的映射，因此你可以直接遍历它：

```go
import "log/slog"

for name, values := range r.Header {
	slog.InfoContext(r, "Webhook header.", "header", name, "values", values)
}
```

客户端可能会为同一个请求头名称发送多个值，例如多次发送 `Accept` 请求头。`r.Header.Get` 仅返回第一个值。要读取全部值，请使用 `r.Header.Values`：

```go
for _, value := range r.Header.Values("Accept") {
	// ...
}
```

<a id="content-negotiation" name="content-negotiation"></a>
## 内容协商

有时一个 URL 需要服务多种类型的客户端，例如需要 HTML 页面的浏览器和需要 JSON 数据的脚本。每个客户端都会在自己的 `Accept` 请求头中列出它能够处理的响应类型，而请求对象提供了一些方法来读取该列表。

要检查客户端是否能接受某种类型，请使用 `r.Accepts`。例如，在提供报表的 CSV 导出之前，你可以先检查客户端是否能够接收 CSV：

```go
if r.Accepts("text/csv") {
	// Offer the CSV export...
}
```

要以客户端偏好的格式进行响应，请将你提供的类型传给 `r.Prefers`。它会遵循客户端 `Accept` 请求头中的顺序和质量值，并在客户端不接受你提供的任何类型时返回 `""`。没有 `Accept` 请求头的请求会优先选择你列出的第一个类型。例如，下面这个处理器会向请求 Markdown 的 AI 智能体提供 Markdown 格式的文档页面，而向浏览器提供 HTML 页面：

```go
package docs

import "go.laravel.com/web"

func Show(r *web.Request) *web.Response {
	markdown := "# Installation\n\nRun `laravel new example-app`."

	if r.Prefers("text/html", "text/markdown") == "text/markdown" {
		return web.Text(markdown).WithHeader("Content-Type", "text/markdown")
	}

	return web.View("docs.page", map[string]any{"markdown": markdown})
}
```

如果你只需要知道是否应该用 JSON 响应，请使用 `r.ExpectsJSON`。对于指向 `routes/api.go` 中路由的所有请求（即使像 `curl` 这样的 API 客户端没有发送 `Accept` 请求头），以及任何 `Accept` 请求头偏好 JSON 的请求，它都会返回 `true`。Laravel 在决定是否将错误渲染为 JSON 时也会执行相同的检查，因此当你将同一个处理器同时注册在 `routes/web.go` 和 `routes/api.go` 中时，请使用 `ExpectsJSON`。例如，下面这个处理器会向 API 客户端以 JSON 格式返回文章列表，而向其他所有客户端返回页面：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Index(r *web.Request) *web.Response {
	posts, err := model.Query[models.Post]().Get(r)
	if err != nil {
		return web.Fail(err)
	}

	if r.ExpectsJSON() {
		return web.JSON(posts)
	}

	return web.View("posts.index", posts)
}
```

浏览器和部分前端库（包括 Inertia）可以在用户点击链接之前预加载页面，从而在用户点击时立即显示页面。这类请求会携带 `Sec-Purpose: prefetch` 或 `Purpose: prefetch` 请求头，`r.IsPrefetch` 对此类请求会返回 `true`。用户可能永远不会查看被预取的页面，因此请跳过诸如统计页面浏览量之类的副作用操作：

```go
if !r.IsPrefetch() {
	// Count the page view...
}
```

<a id="cookies" name="cookies"></a>
## Cookie

要读取某个 Cookie 的值（例如用户选择的颜色主题），请使用 `r.CookieValue`。当浏览器未发送该 Cookie 时，它会返回 `""`，因此你可以将其与 `cmp.Or` 搭配使用以提供默认值：

```go
theme := cmp.Or(r.CookieValue("theme"), "light")
```

要查看 `*http.Cookie` 本身，或者区分空值的 Cookie 与缺失的 Cookie，请使用 `r.Cookie`，当浏览器未发送该 Cookie 时，它会返回 `http.ErrNoCookie`：

```go
if c, err := r.Cookie("theme"); err == nil {
	// ...
}
```

在 `web` 中间件组中的路由上，Laravel 会对你的 Cookie 进行加密，因此 `r.CookieValue` 和 `c.Value` 保存的是解密后的值。如果浏览器篡改了 Cookie 的值，`r.CookieValue` 会返回 `""`，而 `r.Cookie` 会返回 `http.ErrNoCookie`，就像浏览器从未发送过该 Cookie 一样。要了解更多关于设置和删除 Cookie 的信息，请查阅 Cookie 指南中的[发送 Cookie](/go/docs/0.x/cookies#sending-cookies)章节。

<a id="input" name="input"></a>
## 输入

<a id="retrieving-input" name="retrieving-input"></a>
### 获取输入

请求体输入来自 JSON 对象、URL 编码表单或 `multipart/form-data` 请求体。你可以通过定义一个带有 `json` 标签的结构体来声明预期字段，从而读取请求体输入；这样你的处理器只会看到它所请求的字段，查询字符串参数也不会混入表单或 JSON 请求体中。当这些字段需要最大长度等验证规则时，请使用 [`r.Validate`](#typed-validated-input)。当你不需要验证规则时，可直接使用 `r.Bind` 解码请求体：

```go
package users

import "go.laravel.com/web"

type newUser struct {
	Name      string   `json:"name"`
	Email     string   `json:"email"`
	Roles     []string `json:"roles"`
	Subscribe bool     `json:"subscribe"`
}

func Store(r *web.Request) *web.Response {
	input, err := r.Bind[newUser]()
	if err != nil {
		return web.Fail(err)
	}

	// Store the user...

	return web.RedirectRoute("users.index")
}
```

`r.Bind` 会按字段所需的类型来读取表单文本。例如，`age=42` 会填充一个 `int` 字段，而勾选复选框提交的 `on` 会将 `bool` 字段填充为 `true`。嵌套的表单字段会填充嵌套的结构体和切片，因此 `address[city]` 会填充 `Address` 结构体中的 `City` 字段，`items[0][sku]` 会填充 `Items` 切片中第一项的 `SKU` 字段。如果请求未发送某个字段，结构体中的该字段将保持其零值。如果你需要绑定到一个已有数据的结构体中，请调用 `r.BindInto(&input)`。

如果某个值不符合字段类型（例如 `age=abc`），`r.Bind` 会返回一个[无效输入](/go/docs/0.x/errors#invalid-input)错误，其中列出每个出错字段并附带诸如“The age field must be an integer.”的提示消息。将该错误原样传给 `web.Fail`，Laravel 就会像处理验证失败一样做出响应：将浏览器重定向回表单页面，并向其他客户端返回 `422` 响应。若要自定义错误消息或为字段提供更友好的名称，请改用 [`r.Validate`](#typed-validated-input)。

Laravel 的默认中间件会去除除密码外所有输入字符串的首尾空白字符，并将空字符串转换为 `nil`，因此用户留空的字段会被视为缺失。这些中间件对查询字符串和请求体一视同仁。要了解更多关于关闭其中任一行为或豁免特定字段的信息，请查阅中间件指南中的[自定义默认中间件](/go/docs/0.x/middleware#customizing-the-defaults)章节。

<a id="query-string-input" name="query-string-input"></a>
### 查询字符串输入

搜索或列表页面通常从查询字符串中读取过滤条件，例如 `/products?status=archived&max_price=50`。将参数描述为带有 `json` 标签的结构体，然后调用 `r.Query` 或 `r.QueryInto`。它们只读取查询字符串，忽略请求携带的任何请求体，并将文本解析为日期、数字、切片以及其他类型的字段：

```go
package products

import (
	"fmt"

	"go.laravel.com/date"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type ProductFilters struct {
	Q        string     `json:"q"`
	Page     int        `json:"page"`
	Status   string     `json:"status"`
	MaxPrice *float64   `json:"max_price"`
	Since    *date.Date `json:"since"`
}

func (f *ProductFilters) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Page, rule.Min(1)),
		rule.Field(&f.Status, rule.In("active", "archived")),
	)
}

func Index(r *web.Request) *web.Response {
	filters := ProductFilters{Page: 1}
	if err := r.QueryInto(&filters); err != nil {
		return web.Fail(err)
	}

	// List the products...

	return web.Text(fmt.Sprintf("Page %d for %q", filters.Page, filters.Q))
}
```

`r.Query` 和 `r.QueryInto` 对可选字段采用宽松处理。当访客提交空白搜索表单（`?q=&page=`）或打开失效的书签链接（`?status=deleted&page=abc&page=0`）时，Laravel 会丢弃无效参数并保留字段的零值（或在 `r.QueryInto` 中保留其初始值，例如上面示例中的 `Page: 1`），而不是让整个页面报错失败。

当某个查询参数为必填项时（例如 OAuth 回调中的 `code` 和 `state`），请在 `Rules()` 中添加 `rule.Required`。如果必填参数缺失、为空或无效，`r.Query` 会返回一个包装了 `*web.InputError` 的 `400 Bad Request` 错误：API 客户端会收到列出每个字段错误的 `400` JSON 响应，而浏览器则会收到 `400` 错误页面而不是重定向：

```go
type OAuthCallback struct {
	Code  string `json:"code"`
	State string `json:"state"`
}

func (f *OAuthCallback) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Code, rule.Required),
		rule.Field(&f.State, rule.Required),
	)
}

func Callback(r *web.Request) *web.Response {
	params, err := r.Query[OAuthCallback]()
	if err != nil {
		return web.Fail(err)
	}

	// Exchange params.Code and verify params.State...
	return web.Redirect("/")
}
```
<a id="the-raw-body-and-json" name="the-raw-body-and-json"></a>
### 原始请求体与 JSON

`r.Validate` 和 `r.Bind` 仅读取具名字段，因此无法读取顶层为数组或单个值的 JSON 请求体，例如 `[{"sku": "A-1", "quantity": 2}]`。要将 JSON 请求体直接解码为任意类型，可调用 `r.JSON[T]()`；对于空 JSON 或格式错误的 JSON，该方法会返回 `400` 错误，同时保持 `r.Body` 可再次读取（若要解码到已有值中，请使用 `r.JSONInto(&dst)`）：

```go
package orders

import (
	"fmt"

	"go.laravel.com/web"
)

type item struct {
	SKU      string `json:"sku"`
	Quantity int    `json:"quantity"`
}

func Import(r *web.Request) *web.Response {
	items, err := r.JSON[[]item]()
	if err != nil {
		return web.Fail(err)
	}

	// Import the items...

	return web.Text(fmt.Sprintf("Imported %d items", len(items)))
}
```

有时你需要获取客户端发送的精确字节，例如用于验证来自 Stripe 的 Webhook 签名。Laravel 会在处理器运行之前读取表单或 JSON 请求体，但会将请求体字节保留在原处，因此你可以像在任何 Go 程序中一样读取 `r.Body`。它保存的是客户端发送的原始请求体，未经 Laravel 裁剪任何空白字符。对于 JSON 请求体，它是 JSON 文本，例如 `{"name":"  Taylor  "}`；对于 URL 编码表单，它是编码后的文本，例如 `name=++Taylor++`；对于 `multipart/form-data` 请求体，`r.Body` 为空，因为 Laravel 在读取请求体时会将上传的文件保存到磁盘，而不是将请求体保留在内存中：

```go
import "io"

payload, err := io.ReadAll(r.Body)
if err != nil {
	return web.Fail(err)
}

signature := r.Header.Get("Stripe-Signature")

// Verify the signature against the payload...
```

<a id="old-input" name="old-input"></a>
### 旧输入

当表单验证失败时，Laravel 会将表单输入闪存到 [session](/go/docs/0.x/session#flash-data) 中，以便你用用户输入的内容重新填充表单。你的视图通常会使用 `old` 来读取这些旧输入。要了解更多信息，请参阅模板指南中的[验证错误与旧输入](/go/docs/0.x/templates#validation-errors-and-old-input)章节。

如果你希望在处理器中读取旧输入，可以使用 session 的 `OldInput` 方法。它会返回该字段的值以及旧输入中是否包含该字段：

```go
email, ok := r.Session().OldInput("email")
```

如果你想自行闪存输入（例如在你自定义的检查失败后），可以携带请求输入重定向回上一页。Laravel 绝不会在旧输入中保留 `password`、`password_confirmation` 和 `current_password` 字段：

```go
return web.Back().WithInput()
```

> [!NOTE]
> 如果你的应用使用了 [Inertia](/go/docs/0.x/inertia)，则无需使用旧输入。Inertia 表单会将用户的输入保留在浏览器中。

<a id="files" name="files"></a>
## 文件

<a id="retrieving-uploaded-files" name="retrieving-uploaded-files"></a>
### 获取上传的文件

当用户上传头像或为帖子附加照片时，文件会通过 `multipart/form-data` 请求体传入，因此表单需要设置 `enctype="multipart/form-data"`。在输入结构体中将每个上传项声明为 `*web.Upload` 字段（对于多文件输入，例如 `<input type="file" name="photos[]" multiple>`，则声明为 `[]*web.Upload`），然后使用 `r.Validate` 或 `r.Bind` 读取它。当用户未选择文件时，`*web.Upload` 字段为 `nil`：

```go
package avatars

import "go.laravel.com/web"

type UpdateAvatar struct {
	Avatar *web.Upload   `json:"avatar"`
	Photos []*web.Upload `json:"photos"`
}

func Update(r *web.Request) *web.Response {
	form, err := r.Bind[UpdateAvatar]()
	if err != nil {
		return web.Fail(err)
	}

	if form.Avatar != nil {
		// ...
	}

	for _, photo := range form.Photos {
		// ...
	}

	return web.Back()
}
```

要在使用文件前检查其类型和大小，请在 `Rules()` 中添加文件规则并调用 `r.Validate`。要了解更多信息，请参阅验证指南中的[验证文件](/go/docs/0.x/validation#files)章节。

默认情况下，包含文件上传的表单最大为 16 MiB，最多可上传 20 个文件。如果某个路由需要接收更大的文件，可以使用 `Limits` 提高限制，例如使用 `.Limits(web.Limits{Uploads: 100 << 20})` 将其设为 100 MiB。要允许上传更多文件，请设置 `SERVER_MAX_FILE_UPLOADS` 环境变量。超出任一限制的表单将在处理器运行前收到 `413` 响应。要了解更多信息，请参阅路由指南中的[请求限制](/go/docs/0.x/routing#request-limits)章节。

<a id="file-names-types-and-extensions" name="file-names-types-and-extensions"></a>
### 文件名、类型与扩展名

`*web.Upload` 可以为你提供用户上传文件的相关信息，例如文件大小和类型：

```go
avatar.Name          // "Taylor's photo.PNG"
avatar.Size          // In bytes
avatar.ContentType() // "image/png"
avatar.Extension()   // "png"
```

Laravel 通过读取文件自身的字节来确定 `ContentType` 和 `Extension`，而不是轻信用户提供给它的文件名。因此，请根据 `ContentType` 来决定是否接受该文件。当 Laravel 无法识别文件类型时，`ContentType` 返回 `application/octet-stream`，`Extension` 返回 `""`。

> [!WARNING]
> `Name` 是用户浏览器发送的名称（已移除其中的目录部分）。切勿依赖它来判断文件类型，也切勿将其用作路径。

有时你会希望自己读取上传文件的内容，例如导入 CSV 文件中的联系人。Laravel 会将每次上传保存到一个临时文件中，而 `Open` 可以打开该文件进行读取。例如，下面这个处理器每次读取上传的 CSV 文件中的一行（因此即使是大文件也不会一次性全部驻留在内存中），并将每一行添加到 `contacts` 表中：

```go
package contacts

import (
	"encoding/csv"
	"errors"
	"io"
	"net/http"

	"go.laravel.com/db"
	"go.laravel.com/web"
)

func Import(r *web.Request) *web.Response {
	var form struct {
		Contacts *web.Upload `json:"contacts"`
	}
	if err := r.BindInto(&form); err != nil {
		return web.Fail(err)
	}
	if form.Contacts == nil {
		return web.Abortf(http.StatusUnprocessableEntity, "Choose a CSV file to import.")
	}

	file, err := form.Contacts.Open()
	if err != nil {
		return web.Fail(err)
	}
	defer file.Close()

	rows := csv.NewReader(file)
	rows.FieldsPerRecord = 2

	for {
		row, err := rows.Read()
		if errors.Is(err, io.EOF) {
			break
		}
		if err != nil {
			return web.Abortf(
				http.StatusUnprocessableEntity,
				"Each row needs a name and an email address.",
			)
		}

		contact := db.Values{"name": row[0], "email": row[1]}
		if err := db.Table("contacts").Insert(r, contact); err != nil {
			return web.Fail(err)
		}
	}

	return web.Back()
}
```

如果某个库需要自行读取文件（例如接收文件名的图像处理器），请向其传递 `Path`，它会返回临时文件的所在位置：

```go
path := upload.Path()
```

<a id="keeping-uploaded-files" name="keeping-uploaded-files"></a>
### 保存上传的文件

Laravel 会将每次上传保存在临时文件中，并在响应发送后将其删除。要保留上传的文件，请在处理器返回前使用 `Store` 将其存储到你的某个[存储磁盘](/go/docs/0.x/filesystem)上。传入请求对象、磁盘名称以及要存储文件的目录，Laravel 会为该文件生成一个带有正确扩展名的唯一随机名称：

```go
import "go.laravel.com/storage"

path, err := avatar.Store(r, storage.Use("public"), "avatars")
```

`Store` 会返回文件在磁盘上的路径，你可以将其保存到数据库中以便日后再次查找该文件。

如果你想自行指定文件名，请使用 `StoreAs` 并在目录之后传入文件名：

```go
path, err := avatar.StoreAs(r, storage.Use("public"), "avatars", "profile.png")
```

要了解更多关于存储上传文件的信息（例如先验证上传文件），请参阅文件存储指南中的[文件上传](/go/docs/0.x/filesystem#file-uploads)章节。

<a id="typed-validated-input" name="typed-validated-input"></a>
## 带类型且经过验证的输入

要以自定义类型接收表单输入，请在结构体中使用 `json` 标签描述各个字段，为该结构体定义 `Rules` 方法，并在处理器中调用 `r.Validate`。例如，下面这个处理器用于接收新用户的姓名和电子邮箱地址：

```go
package users

import (
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type NewUser struct {
	Name  string `json:"name"`
	Email string `json:"email"`
}

func (f *NewUser) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(100)),
		rule.Field(&f.Email, rule.Required, rule.Email),
	)
}

func Store(r *web.Request) *web.Response {
	user, err := r.Validate[NewUser]()
	if err != nil {
		return web.Fail(err)
	}

	// Store the user...

	return web.RedirectRoute("users.index")
}
```

当输入通过所有规则验证时，`Validate` 会填充该结构体并让处理器继续执行；否则，请直接将错误原样传递给 `web.Fail`。Laravel 会将浏览器重定向回原表单并附带错误信息与用户输入的内容，而向 API 客户端返回包含错误列表的 `422` JSON 响应。要了解更多可用的验证规则，请参阅[验证指南](/go/docs/0.x/validation)。

<a id="input-in-middleware" name="input-in-middleware"></a>
## 中间件中的输入

[中间件](/go/docs/0.x/middleware)同样会接收请求对象，并使用与处理器相同的方法读取输入。首次调用 `r.Bind` 或 `r.Validate` 时会读取请求体，因此路由中间件可以像处理器一样读取表单或 JSON 请求体的字段。例如，下面这个中间件会记录每次登录尝试的电子邮箱地址：

```go
package auth

import (
	"log/slog"

	"go.laravel.com/web"
)

type LogLoginAttempts struct{}

func (LogLoginAttempts) Handle(r *web.Request, next web.Next) *web.Response {
	var form struct {
		Email string `json:"email"`
	}
	if err := r.BindInto(&form); err == nil && form.Email != "" {
		slog.InfoContext(r, "Login attempt.", "email", form.Email)
	}

	return next(r)
}
```

请仅在附加到路由或路由组的中间件中读取请求体输入。[全局中间件](/go/docs/0.x/middleware#global-middleware)会在 Laravel 应用路由的[请求限制](/go/docs/0.x/routing#request-limits)之前运行，因此如果在其中读取请求体输入，会导致所有路由都受限于默认限制。要在全局中间件中规范化输入而不强制加载请求体，请使用 [`r.Transform`](#transforming-input)。

<a id="transforming-input" name="transforming-input"></a>
### 转换输入

有时中间件需要在所有路由每次读取某字段时对其进行修改，但又不想强制加载请求体。为此，可以使用 `r.Transform`。Laravel 会使用每个值的「点」表示法键名和对应的值来调用你的函数，并采用你函数返回的值。它会先对请求当前已有的输入运行你的函数，一旦请求读取了请求体字段，还会再次对请求体中的字段运行该函数。Laravel 自带的 `TrimStrings` 和 `ConvertEmptyStrings` 中间件正是以这种方式工作的。例如，下面这个中间件会将 `email` 字段转为小写：

```go
package input

import (
	"strings"

	"go.laravel.com/web"
)

type LowercaseEmails struct{}

func (LowercaseEmails) Handle(r *web.Request, next web.Next) *web.Response {
	r.Transform(func(key string, value any) any {
		if email, ok := value.(string); ok && key == "email" {
			return strings.ToLower(email)
		}

		return value
	})

	return next(r)
}
```

如果你只需要将输入结构体上的特定字段转为小写或大写，可以直接为这些字段添加 `transform:"lowercase"` 或 `transform:"uppercase"` 标签，而无需编写中间件。要了解更多信息，请参阅验证指南中的[转换输入字段](/go/docs/0.x/validation#transforming-input-fields)章节。
