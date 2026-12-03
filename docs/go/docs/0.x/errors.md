# 错误处理

- [简介](#introduction)
- [调试模式](#debug-mode)
- [返回错误](#returning-errors)
    - [定义自定义错误](#defining-your-own-errors)
    - [带有状态码的错误](#errors-with-their-own-status)
    - [自行构建响应的错误](#errors-that-build-their-own-response)
    - [添加上下文](#adding-context)
- [HTTP 错误](#http-errors)
    - [响应头](#headers)
- [无效输入](#invalid-input)
- [故障与预期结果](#failures-and-expected-outcomes)
    - [报告并继续执行](#reporting-and-carrying-on)
    - [Panic](#panics)
- [错误页面](#error-pages)
- [自定义错误处理器](#customizing-the-error-handler)
    - [报告错误](#reporting-errors)
    - [忽略错误](#ignoring-errors)
    - [渲染错误](#rendering-errors)
    - [调整所有错误响应](#adjusting-every-error-response)
    - [将输入排除在旧输入之外](#keeping-input-out-of-old-input)
    - [来自包的错误](#errors-from-packages)
    - [检查错误](#inspecting-errors)
- [测试错误](#testing-errors)

<a id="introduction" name="introduction"></a>
## 简介

当你创建一个新的 Laravel 项目时，错误处理就已经为你配置好了。每当处理器因错误而失败时（例如请求的帖子不存在或数据库查询失败），Laravel 都会将该错误转换为 HTTP 响应：为 API 客户端返回 JSON，为浏览器返回错误页面。当错误属于服务端[故障](#failures-and-expected-outcomes)时，Laravel 还会将其记录到日志中，以便你排查问题所在。

每当你需要自定义应用程序报告或渲染错误的方式时，请在 `bootstrap/app.go` 中设置 `Errors` 选项。

<a id="debug-mode" name="debug-mode"></a>
## 调试模式

`APP_DEBUG` 环境变量控制着当服务端故障发生时，Laravel 对外暴露的详细程度。当 `APP_DEBUG=true` 时，故障的错误页面会显示错误消息及其 Go 类型、失败或发生 panic 的代码行附近的源码、它所包装的错误、请求的请求头与路由，以及 panic 的堆栈信息。JSON 响应会在 `error` 键中包含错误类型，并在 `trace` 键中包含 panic 的堆栈信息。这里显示的类型是你使用 `fmt.Errorf` 添加的任何上下文之下的底层类型，因此被包装为 `loading post 7: %w` 的 `*db.QueryError` 仍会显示为 `*db.QueryError`。

当 `APP_DEBUG=false` 时，Laravel 会将故障消息替换为 "Server Error"，从而确保为日志编写的内部消息绝不会泄露给用户。唯一的例外是你通过 `web.Abort` 或 `web.Abortf` 有意面向客户端抛出的故障，例如 `web.Abortf(http.StatusServiceUnavailable, "We're upgrading. Back in a minute.")`，JSON 响应会包含这类故障的消息。无论如何设置，Laravel 都会[记录](/go/docs/0.x/logging)完整的错误。除非你主动开启，否则调试模式处于关闭状态，而新建的应用程序会在 `.env` 中为本地开发启用它：

```ini
APP_DEBUG=true
```

> [!WARNING]
> 在生产环境中请务必将 `APP_DEBUG` 设置为 `false`。调试页面会向用户暴露堆栈跟踪以及查询语句或文件路径等内部错误消息。

<a id="returning-errors" name="returning-errors"></a>
## 返回错误

处理器和中间件会返回一个 `*web.Response`。当处理器从其调用的代码中收到一个错误时，它通过返回 `web.Fail(err)` 以该错误失败。除非错误本身指定了状态码，否则 Laravel 会以 `500 Internal Server Error` 响应：

```go
package users

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(user)
}
```

如果数据库查询失败，`model.FromRoute` 返回的错误会以 `500` 响应。如果没有用户匹配路由中的 ID，它会返回一个 `*db.NotFoundError`，该错误由于具有[自身的状态码](#errors-with-their-own-status)而以 `404` 响应。

只有处理器才会将错误转换为响应。处理器所调用的代码（例如某个也会被任务调用的[你自己的包](/go/docs/0.x/structure#adding-your-own-packages)中的函数）返回的是普通的 `error`。当你想返回一个一次性的错误时，可以使用 `errors.New` 或 `fmt.Errorf` 来创建：

```go
func headerRow(contents string) (string, error) {
	header, _, _ := strings.Cut(contents, "\n")
	if header == "" {
		return "", errors.New("the import file has no header row")
	}

	return header, nil
}
```

当处理器因该错误而失败时，Laravel 会将其视为 `500` 故障，在记录该消息的同时，在非调试模式下向用户显示 "Server Error"。

<a id="defining-your-own-errors" name="defining-your-own-errors"></a>
### 定义自定义错误

当调用你代码的一方需要区分不同的故障时（例如区分银行卡被拒与数据库中断），请为该故障定义一个专属的错误。对于不需要额外细节的故障，使用 `errors.New` 声明一个哨兵错误。对于携带细节的故障（例如银行卡被拒的原因），定义一个带有 `Error` 方法的类型：

```go
package billing

import "errors"

// ErrBelowMinimum means the amount is too small to charge.
var ErrBelowMinimum = errors.New("The amount is below the minimum.")

// A DeclinedError means the card issuer declined the charge.
type DeclinedError struct {
	Reason string
}

func (e *DeclinedError) Error() string {
	return "The card was declined: " + e.Reason
}
```

调用方可以使用 `errors.Is` 检查哨兵错误，使用 `errors.As` 或 `errors.AsType` 检查错误类型。这两者都会穿透层层[包装](#adding-context)在目标错误外层的每一个错误进行查找：

```go
if declined, ok := errors.AsType[*billing.DeclinedError](err); ok {
	// Show declined.Reason to the customer...
}
```

<a id="errors-with-their-own-status" name="errors-with-their-own-status"></a>
### 带有状态码的错误

要将 HTTP 状态码与错误关联起来（例如为银行卡被拒关联 `402 Payment Required`），请为该错误添加一个 `StatusCode` 方法。此后，每个因该错误而失败的处理器都会直接以该状态码响应，而无需自行转换错误：

```go
func (e *DeclinedError) StatusCode() int {
	return http.StatusPaymentRequired
}
```

通过 `errors.New` 创建的哨兵错误没有自己的方法，因此需要附带状态码的哨兵错误应改用未导出类型的值：

```go
// ErrBelowMinimum means the amount is too small to charge.
var ErrBelowMinimum = belowMinimum{}

type belowMinimum struct{}

func (belowMinimum) Error() string   { return "The amount is below the minimum." }
func (belowMinimum) StatusCode() int { return http.StatusUnprocessableEntity }
```

来自第三方库的错误没有 `StatusCode` 方法，你也无法为其添加。要在返回此类错误时为其赋予状态码，请将其包装在 `web.Error` 中，并设置状态码以及将该错误作为其 `Err` 字段。例如，当搜索服务宕机时，以下处理器会以 `503` 响应：

```go
results, err := search.Posts(r, filters.Query)
if err != nil {
	return web.Fail(&web.Error{Status: http.StatusServiceUnavailable, Err: err})
}
```

<a id="errors-that-build-their-own-response" name="errors-that-build-their-own-response"></a>
### 自行构建响应的错误

有些故障总是将用户引导到相同的位置。例如，当某个功能需要订阅时，你可能会将浏览器重定向到套餐页面，同时向 API 客户端返回 `402`。错误可以通过实现 `web.Responder` 来自行构建整个响应，这样每个因该错误而失败的处理器都会发送相同的响应：

```go
package billing

import (
	"net/http"

	"go.laravel.com/web"
)

// ErrSubscriptionRequired sends the user to the plans page.
var ErrSubscriptionRequired = subscriptionRequired{}

type subscriptionRequired struct{}

func (subscriptionRequired) Error() string { return "A subscription is required." }

func (subscriptionRequired) Respond(r *web.Request) *web.Response {
	if r.ExpectsJSON() {
		return web.Abort(http.StatusPaymentRequired)
	}

	return web.RedirectRoute("billing.plans")
}
```

如果你的应用程序使用了 Inertia，`Respond` 方法也可以将错误渲染为独立页面。要了解更多信息，请查看 Inertia 指南中关于[将错误渲染为页面](/go/docs/0.x/inertia#rendering-an-error-as-a-page)的章节。

<a id="adding-context" name="adding-context"></a>
### 添加上下文

诸如 `connection refused` 之类的底层错误很少能说明错误发生时你的应用程序正在做什么。为了给日志附加上下文，请使用 `fmt.Errorf` 和 `%w` 对错误进行包装：

```go
post, err := model.FromRoute[models.Post](r, "post")
if err != nil {
	return web.Fail(fmt.Errorf("loading post %s for editing: %w", r.PathValue("post"), err))
}
```

该上下文会成为错误消息的开头，因此你的日志中会显示 `loading post 42 for editing: ...`，紧随其后的是原始错误的消息。包装后的错误会保留原始错误的状态码，因此附带上下文的 `404` 仍然是 `404`，并且 `errors.Is` 和 `errors.As` 依然能够找到原始错误。

上下文是写给开发者看的，而不是给最终用户看的。Laravel 会记录并报告完整消息，但响应中只会显示指定了状态码的那个错误的消息，因此你可以放心地在上下文中包含 ID 或租户名称。带有上下文的 `404` 仍然会响应 "Not Found"。若要自定义用户看到的页面，请自定义你的[错误页面](#error-pages)。

<a id="http-errors" name="http-errors"></a>
## HTTP 错误

有时处理器需要中断执行并直接返回 HTTP 状态码，例如 `404 Not Found` 或 `403 Forbidden`。`web.Abort` 会返回与你传入的状态码对应的错误响应。例如，以下处理器只允许帖子的作者删除该帖子：

```go
package posts

import (
	"net/http"

	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Destroy(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	if post.UserID != models.CurrentUser(r).ID {
		return web.Abort(http.StatusForbidden)
	}

	// Delete the post...

	return web.RedirectRoute("posts.index")
}
```

用户会看到该状态码的标准文本，例如 "Forbidden"。如果你想改用自定义消息，请使用 `web.Abortf`，它会像 `fmt.Errorf` 那样格式化消息：

```go
return web.Abortf(http.StatusConflict, "The name %q is taken.", user.Name)
```

`web.Abort` 和 `web.Abortf` 返回的是响应，因此只有处理器或中间件才能返回它们。处理器之下的代码则返回 `error`。例如，解决一个已经被解决的工单属于冲突。此时应返回 `web.Errorf`，它接受与 `web.Abortf` 相同的状态码和消息：

```go
func Resolve(ctx context.Context, ticket *models.Ticket) error {
	if ticket.Status == models.StatusResolved {
		return web.Errorf(http.StatusConflict, "Ticket #%d is already resolved.", ticket.ID)
	}

	// Resolve the ticket...

	return nil
}
```

处理器像处理其他错误一样将该错误传递给 `web.Fail`，用户就会收到带有该消息的 `409` 响应。而调用 `Resolve` 的任务则会得到一个普通的 `error`，其文本就是该消息。

对于需要在多个处理器之间复用的权限检查，使用[策略](/go/docs/0.x/authorization)通常比在每个处理器中重复编写条件判断更加清晰。

<a id="headers" name="headers"></a>
### 响应头

任何错误响应都可以携带响应头，例如在 `503 Service Unavailable` 响应上携带 `Retry-After`，无论错误渲染为 JSON 还是 HTML，Laravel 都会包含这些响应头。在处理器中，可以在 `web.Abort` 返回的响应上链式调用 `WithHeader`：

```go
return web.Abort(http.StatusServiceUnavailable).WithHeader("Retry-After", "60")
```

处理器之下的代码返回的是错误而非响应，因此它会将响应头设置在错误本身上。例如，导出函数可能会限制用户导出数据的频率。此时只需构建一个 `web.Error` 并设置其 `Header` 字段，处理器照常将该错误传递给 `web.Fail` 即可：

```go
return &web.Error{
	Status:  http.StatusTooManyRequests,
	Message: "You've already exported your data this minute. Try again shortly.",
	Header:  http.Header{"Retry-After": {"60"}},
}
```

<a id="invalid-input" name="invalid-input"></a>
## 无效输入

在处理器处理请求之前，验证规则会捕获大多数无效输入。当处理器发现规则无法表达的问题时（例如某个电子邮箱地址已被邀请），请返回 `web.Invalid` 并传入字段名称及其消息：

```go
return web.Invalid("email", "That email is already invited.")
```

Laravel 会将该错误视为[验证](/go/docs/0.x/validation#adding-errors-after-validation)失败。对于浏览器表单提交，Laravel 会重定向回原表单并携带错误信息与旧输入。对于 API 请求，Laravel 会响应 `422 Unprocessable Content` 以及列出每个字段错误的 JSON 载荷：

```json
{
    "message": "That email is already invited.",
    "errors": {
        "email": ["That email is already invited."]
    }
}
```

要了解关于定义验证规则和返回验证错误的更多信息，请查阅[验证指南](/go/docs/0.x/validation)。

<a id="failures-and-expected-outcomes" name="failures-and-expected-outcomes"></a>
## 故障与预期结果

Laravel 会根据 HTTP 状态码对错误进行不同处理：

- **故障（Failures）** 具有 `5xx` 服务端状态码，例如 `500` 或 `503`。Laravel 会通过记录错误并将其传递给你的[报告钩子](#reporting-errors)来报告它们，并在非调试模式下向用户隐藏错误消息。
- **预期结果（Expected outcomes）** 具有其他任何状态码，通常是 `4xx` 客户端状态码，例如 `404`、`403` 或 `422`。Laravel 不会报告它们。JSON 响应会包含错误消息，而 HTML 错误页面则会显示其状态。

你通过 `web.Abort`、`web.Abortf` 或不带 `Err` 字段的 `web.Error` 所指定的状态码并不算作故障，因此 Laravel 不会报告它，即使是 `503` 也是如此。如果状态码背后确实出了问题，请使用 `%w` 或 `Err` 字段为错误提供原因，Laravel 便会连同原因一起报告该故障。
<a id="reporting-and-carrying-on" name="reporting-and-carrying-on"></a>
### 上报错误并继续处理

有时，单个故障不应中断整个请求。例如，即使你希望获知推荐服务已宕机，商品页面在没有推荐内容的情况下依然可以正常渲染。此时可以调用 `r.Report` 来记录并上报该错误，同时让处理器继续执行。

下面的处理器使用 [HTTP 客户端](/go/docs/0.x/http-client)获取推荐内容。如果请求失败，它会上报错误并使用空列表渲染页面：

```go
package products

import (
	"fmt"

	"go.laravel.com/httpclient"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	product, err := model.FromRoute[models.Product](r, "product")
	if err != nil {
		return web.Fail(err)
	}

	var recommendations []map[string]any

	url := fmt.Sprintf("https://recommendations.example.com/products/%d", product.ID)
	res, err := httpclient.EnsureSuccessful().Get(r, url)
	if err == nil {
		recommendations, err = res.JSON[[]map[string]any]()
	}
	if err != nil {
		r.Report(err)
	}

	return web.View("products.show", map[string]any{
		"Product":         product,
		"Recommendations": recommendations,
	})
}
```

`r.Report` 会连同请求的[上下文](/go/docs/0.x/logging#adding-context)一起记录该错误，并将其传递给你的上报钩子。它会跳过预期内的结果，因此上报 `404` 不会执行任何操作。

位于处理器下层的代码（例如任务，或同时被处理器与命令调用的函数）拥有的是 `ctx` 而非请求对象。这类代码可以通过 `laravel.Report` 进行上报，它适用于请求、任务、命令、监听器以及定时任务：

```go
if err := search.Index(ctx, post); err != nil {
	laravel.Report(ctx, fmt.Errorf("indexing post %d for search: %w", post.ID, err))
}
```

<a id="panics" name="panics"></a>
### Panic

如果处理器或中间件发生 panic，Laravel 会捕获并恢复该 panic，上报一个包含 panic 值及其调用栈的 `*web.PanicError`，并渲染 `500` 响应，同时你的应用会继续为其他请求提供服务。即便如此，对于可预见的失败仍应返回错误，将 panic 留给程序 bug。

> [!WARNING]
> Laravel 不会恢复你在自行启动的 goroutine 中发生的 panic，因此该 panic 会导致整个进程终止。请使用 [`r.Background`](/go/docs/0.x/context#background-work) 来启动后台工作（它会自动恢复并上报 panic），或者在 goroutine 内部自行进行 recover。

<a id="error-pages" name="error-pages"></a>
## 错误页面

[期望接收 JSON](/go/docs/0.x/requests#content-negotiation) 的请求，以及对 `routes/api.go` 中任意路由发起的所有请求，都会收到 JSON 格式的错误响应，例如 `{"message": "Not Found"}`。所有其他请求则会收到 HTML 错误页面。

在 JSON 响应中，错误消息来自设置该状态码的错误——无论是传给 `web.Abortf` 或 `web.Errorf` 的错误，还是由实现了 [`StatusCode` 方法](#errors-with-their-own-status)的错误的 `Error` 方法返回的消息：

```go
return web.Abortf(http.StatusNotFound, "That post doesn't exist.")
```

例如，以 `*billing.DeclinedError`（`402`）失败时，即使你在外层包装了额外上下文，生成的消息也是 "The card was declined: insufficient funds"。`web.Abort` 会生成状态码对应的原因短语，例如 "Not Found" 或 "Page Expired"；在非调试模式下，数据库行缺失会生成 "Not Found"。除非开启了调试模式，或者使用了 `web.Abort` 或 `web.Abortf`，否则服务端故障会生成 "Server Error"。

无论调试模式是否开启，HTML 错误页面都会显示状态码和原因短语，例如 "404 Not Found" 或 "419 Page Expired"。而 `403` 页面则会显示错误消息本身，以便[策略的拒绝响应](/go/docs/0.x/authorization#denying-with-a-message)能够向用户说明访问被拒绝的原因。开启调试模式时，服务端故障会改而渲染调试页面。

若要自定义错误页面，可以创建一个以状态码命名的[视图](/go/docs/0.x/views)，例如 `resources/views/errors/404.html`。你还可以创建 `errors/4xx.html` 和 `errors/5xx.html` 作为回退视图，用于处理没有专属视图的任何状态码。每个视图都会收到一个 `web.ErrorPage`，其中包含状态码 `Status`、标题 `Title`（如 "Not Found"）以及页面显示的 `Message`：

```html
{{template "layout" .}}

{{define "content"}}
	<h1>{{.Status}}</h1>
	<p>{{.Message}}</p>
{{end}}
```

如果你的应用使用了 [Inertia](/go/docs/0.x/inertia)，也可以改用前端页面组件来渲染错误。只需在 `bootstrap/app.go` 的 `inertia.Middleware` 的 `ErrorPage` 字段中指定组件名称即可，正如新建应用中默认配置的 `ErrorPage: "Error"`。欲了解更多信息，请参阅 Inertia 指南中的[错误页面](/go/docs/0.x/inertia#error-pages)章节。

欲了解更多关于设置错误页面标题及其他元数据的信息，请参阅头部元数据指南中的[错误页面](/go/docs/0.x/head#error-pages)章节。

<a id="customizing-the-error-handler" name="customizing-the-error-handler"></a>
## 自定义错误处理器

若要自定义应用上报和渲染错误的方式，请在 `bootstrap/app.go` 中配置 `Errors` 选项。`web.Errors` 的每个字段都是可选的，因此你只需设置需要用到的字段：

```go
package bootstrap

import (
	laravel "go.laravel.com"
	"go.laravel.com/web"
)

func Options() laravel.Options {
	return laravel.Options{
		Errors: web.Errors{
			Ignore:  ignoreError,
			Report:  reportError,
			Render:  renderError,
			Respond: finishError,
		},

		// ...
	}
}
```

下文各节将在 `bootstrap` 包中分别定义这些函数。

<a id="reporting-errors" name="reporting-errors"></a>
### 上报错误

Laravel 会自动以 `error` 级别记录所有服务端故障。若还需将故障发送到外部服务，可以设置 `Report` 函数。每次上报错误时，Laravel 都会传入该错误以及上报时所处的上下文来调用它。在请求期间，上下文就是 `*web.Request` 本身，因此你可以读取该请求的路由。通过 `laravel.Report` 从任务或命令中上报的错误没有关联请求；同样，[命令](/go/docs/0.x/console#exit-status)、[队列任务](/go/docs/0.x/queues)或[定时任务](/go/docs/0.x/scheduling)执行失败时产生的错误（Laravel 也会一并上报）也没有关联请求：

```go
func reportError(ctx context.Context, err error) {
	if r, ok := ctx.(*web.Request); ok {
		// Tag the error with r.Route().Name...
	}

	// Send the error to your error tracker...
}
```

如果你的错误追踪工具（如 Sentry）已与 `slog` 集成，则无需设置 `Report` 函数。Laravel 会以 `error` 级别记录每次故障，因此[添加该追踪工具的 `slog` 处理器](/go/docs/0.x/logging#sentry)即可自动捕获它们。

Go 的错误自身不携带堆栈追踪信息。为了帮助你定位故障发生的位置，Laravel 会在日志行中添加一个 `location` 字段，记录处理器或中间件调用 `web.Fail`、`web.Abort` 或 `web.Abortf` 时的文件与行号。每个被上报的错误还会记录其 Go 类型 `type`：

```text
level=ERROR msg="charge failed: connection refused" method=POST path=/orders location=/srv/app/handlers/orders/orders.go:42 type=*net.OpError request_id=6f1c0a9d2b3e4f5a8c7d9e0f1a2b3c4d
```

<a id="ignoring-errors" name="ignoring-errors"></a>
### 忽略错误

若要将预期内的失败排除在日志和错误追踪器之外，只需在 `Ignore` 中对不应由 Laravel 上报的错误返回 `true`。例如，某个应用如果已经在别处监控了搜索服务，就可以忽略该服务的错误：

```go
func ignoreError(err error) bool {
	return errors.Is(err, search.ErrUnavailable)
}
```

被忽略的错误仍会照常渲染响应。

<a id="rendering-errors" name="rendering-errors"></a>
### 渲染错误

若要以自定义方式渲染特定错误，可以设置 `Render` 函数。它接收请求和错误，返回要发送的响应；若返回 `nil`，则回退到 Laravel 的默认渲染逻辑。Laravel 会对所有错误调用 `Render`（包括没有任何路由匹配路径时的 `404`），且调用时机早于错误自身的 [`Respond` 方法](#errors-that-build-their-own-response)。

例如，如果你的博客迁移到了独立域名，下面的函数会将旧的 `/blog/` 地址重定向到新域名，而将其他所有错误交由 Laravel 处理：

```go
func renderError(r *web.Request, err error) *web.Response {
	if web.StatusOf(err) == http.StatusNotFound && strings.HasPrefix(r.URL.Path, "/blog/") {
		return web.Redirect("https://blog.example.com" + strings.TrimPrefix(r.URL.Path, "/blog"))
	}

	return nil
}
```

Laravel 会原样发送 `Render` 返回的响应，因此在显示错误时请务必通过 `WithStatus` 设置状态码，否则响应状态码将是 `200 OK`。当 `Render` 自行构建页面时，请使用 `web.PublicMessage(r, err)` 而非 `err.Error()` 来展示错误信息，这样页面就不会暴露你的内部上下文，并在非调试模式下对故障统一显示 "Server Error"。

<a id="adjusting-every-error-response" name="adjusting-every-error-response"></a>
### 调整所有错误响应

若要修改所有已渲染的错误响应，可以设置 `Respond` 函数。它接收请求、已渲染的响应以及错误，并返回最终要发送的响应——无论该响应是由 `Render` 构建还是由 Laravel 默认构建。例如，下面的函数可以防止浏览器和代理服务器缓存错误页面：

```go
func finishError(r *web.Request, res *web.Response, err error) *web.Response {
	return res.WithHeader("Cache-Control", "no-store")
}
```

如果你的应用使用了 Inertia，还可以使用 `Respond` 在发生 `419` 页面过期错误时将用户重定向回表单并附带提示消息。欲了解更多信息，请参阅 Inertia 指南中的[过期页面](/go/docs/0.x/inertia#expired-pages)章节。

<a id="keeping-input-out-of-old-input" name="keeping-input-out-of-old-input"></a>
### 从旧输入中排除敏感字段

当表单验证失败并重定向回上一页时，Laravel 会将提交的字段作为[旧输入](/go/docs/0.x/validation#errors-and-old-input)闪存到会话中。Laravel 永远不会闪存 `password`、`password_confirmation` 或 `current_password`。若要排除其他敏感字段，请在 `DontFlash` 字段中列出它们，嵌套字段可以使用点号（"dot"）表示法：

```go
Errors: web.Errors{
	DontFlash: []string{"ssn", "card.number", "card.cvc"},
},
```

当你在[重定向](/go/docs/0.x/responses#redirecting-with-flashed-session-data)中通过 `WithInput` 手动闪存输入数据时，Laravel 同样会忽略这些字段。

<a id="errors-from-packages" name="errors-from-packages"></a>
### 来自扩展包的错误

扩展包通过在自身的 `Register` 方法中向 `app.Errors` 传入一个 `web.Errors` 来配置自己的错误处理。你应用的 `Errors` 选项会在所有扩展包之后应用，因此你的 `Render` 会先于扩展包的 `Render` 执行，而你的 `Respond` 则会最后收到响应。欲了解更多关于在扩展包中注册错误处理的信息，请参阅扩展包开发指南中的[错误](/go/docs/0.x/packages#errors)章节。

<a id="inspecting-errors" name="inspecting-errors"></a>
### 检查错误

在你的错误处理器函数以及测试中，你可以使用以下函数来检查错误：

| 函数 | 返回值 |
| --- | --- |
| `web.StatusOf(err)` | 错误对应的响应状态码（例如 `402`），若错误未指定状态码则返回 `500`。 |
| `web.PublicMessage(r, err)` | 错误响应向用户展示的消息。 |
| `errors.Is(err, billing.ErrBelowMinimum)` | 该错误是否为 `billing.ErrBelowMinimum` 或包装了该错误。 |
| `errors.AsType[*billing.DeclinedError](err)` | 底层的 `*billing.DeclinedError`（如果存在）。 |
| `err.Error()` | 完整的错误消息，包含你在其外层包装的所有上下文。 |

<a id="testing-errors" name="testing-errors"></a>
## 测试错误

在 [HTTP 测试](/go/docs/0.x/testing)中，每个响应都会保留生成它的原始错误，因此你可以直接对错误进行断言，而无需匹配 HTML 文本。使用 `AssertError` 可以通过 `errors.Is` 检查渲染的错误，使用 `AssertReportedWhere` 可以检查请求是否上报了指定类型的错误（包括传给 `r.Report` 的错误），使用 `AssertNothingReported` 则可以验证完全没有上报任何故障：

```go
package feature_test

import (
	"fmt"
	"net/http"
	"net/url"
	"strings"
	"testing"

	"go.laravel.com/httpclient"
	"go.laravel.com/httpclienttest"
	"go.laravel.com/model"

	"app/billing"
	"app/models"
	"app/tests"
)

func TestASmallChargeIsRejected(t *testing.T) {
	client := tests.New(t)

	client.Post("/checkout", url.Values{"amount": {"10"}}).
		AssertStatus(http.StatusUnprocessableEntity).
		AssertError(billing.ErrBelowMinimum).
		AssertNothingReported()
}

func TestProductsShowWithoutRecommendations(t *testing.T) {
	client := tests.New(t)
	httpclienttest.New(client).
		Respond("recommendations.example.com/*", httpclienttest.FailedConnection())

	product := models.Product{Name: "Desk lamp"}
	if err := model.Create(client.Context(), &product); err != nil {
		t.Fatal(err)
	}

	client.Get(fmt.Sprintf("/products/%d", product.ID)).
		AssertOK().
		AssertReportedWhere(func(err *httpclient.ConnectionError) bool {
			return strings.HasPrefix(err.URL, "https://recommendations.example.com/")
		})
}
```

`AssertReportedWhere` 会像 `errors.AsType` 一样查找与其函数参数类型匹配的已上报错误，并在该函数返回 `true` 时通过断言。若要检查渲染响应所用错误的类型和字段，请使用 `AssertErrorWhere`。若要使用 `errors.Is` 检查已上报的错误，请使用 `AssertReported`；对于不应被上报的错误，则使用 `AssertNotReported`：

```go
client.Post("/checkout", url.Values{"card": {"4000000000000002"}}).
	AssertErrorWhere(func(err *billing.DeclinedError) bool {
		return err.Reason == "insufficient funds"
	}).
	AssertNotReported(billing.ErrBelowMinimum)
```

当 `laravel.Report` 在请求之外上报错误时（例如在测试中通过 `client.Attempt` 运行的任务里），没有任何响应会持有该错误。此时请改在测试客户端上调用 `AssertReported`，它会记录应用在测试期间上报的所有错误：

```go
client.Attempt(jobs.PublishPost{PostID: post.ID}).AssertSucceeded()
client.AssertReported(search.ErrUnavailable)
```

被测试的应用运行在调试模式下，并将日志输出到测试中，因此当请求因意外情况返回 `500` 失败时，测试输出会显示导致该错误的详细信息。
