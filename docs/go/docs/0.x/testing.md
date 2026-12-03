# 测试

- [介绍](#introduction)
- [编写测试](#writing-tests)
    - [运行测试](#running-tests)
- [配置测试](#configuring-your-tests)
- [发起请求](#making-requests)
    - [命名路由](#named-routes)
    - [自定义请求头](#customizing-request-headers)
    - [发送输入数据](#sending-input)
    - [上传文件](#uploading-files)
    - [Cookie 与 Session](#cookies-and-sessions)
    - [模拟用户身份](#acting-as-a-user)
    - [跟随重定向](#following-redirects)
    - [重定向回上一页](#redirecting-back)
- [可用断言](#available-assertions)
    - [状态码断言](#status-assertions)
    - [重定向断言](#redirect-assertions)
    - [响应头与下载断言](#header-and-download-assertions)
    - [内容断言](#content-assertions)
    - [验证断言](#validation-assertions)
    - [直接检查响应](#inspecting-responses-directly)
- [测试 JSON API](#testing-json-apis)
    - [流畅 JSON 断言](#fluent-json-assertions)
- [测试 Inertia 页面](#testing-inertia-pages)
- [测试视图](#testing-views)
- [测试 Head 元数据](#testing-head-metadata)
- [测试错误](#testing-errors)
- [测试数据库](#testing-the-database)
    - [刷新数据库](#refreshing-the-database)
    - [填充数据库](#seeding-the-database)
    - [数据库断言](#database-assertions)
- [Fake 模拟](#fakes)
- [替换依赖](#replacing-dependencies)
- [时间旅行](#time-travel)
- [直接调用代码](#calling-your-code-directly)
- [测试控制台命令](#testing-console-commands)

<a id="introduction" name="introduction"></a>
## 介绍

Laravel 在设计之初就充分考虑了测试需求。无需启动服务器，你就可以让 HTTP 请求依次经过应用的中间件、路由和处理器，然后只需几行代码就能检查响应结果：

```go
package feature_test

import (
	"testing"

	"app/tests"
)

func TestTheWelcomePageRenders(t *testing.T) {
	client := tests.New(t)

	client.Get("/").AssertOK()
}
```

在这个测试中，`tests.New` 会构建你的应用并返回一个对应的客户端。`Get` 会像浏览器发起请求一样，将 `GET` 请求依次经过应用的中间件、路由和错误处理流程，而 `AssertOK` 则用于检查状态码是否为 `200`。你的大多数测试都应该像这样编写，因为发送请求的测试可以同时验证你的路由、中间件和处理器。

当处理器启动[后台任务](/go/docs/0.x/context#background-work)时，请求会等到该任务完成后才返回，因此测试可以直接检查该任务的执行结果。

<a id="writing-tests" name="writing-tests"></a>
## 编写测试

Laravel 测试本质上是普通的 Go 测试，因此你可以使用熟悉的工具来运行它们。测试就是一个名称以 `Test` 开头的函数，位于名称以 `_test.go` 结尾的文件中。

应用的测试位于 `tests/feature` 目录下的 `feature_test` 包中。新建的应用默认包含用于检查欢迎页面的 `tests/feature/welcome_test.go`。你可以为应用的每个部分在同级目录下添加对应的测试文件，例如为文章模块添加 `posts_test.go`。每个测试都会使用 `tests/tests.go` 中定义的 `tests.New` 来构建应用：

```go
package tests

import (
	"testing"

	"go.laravel.com/laraveltest"

	"app/bootstrap"
)

func New(t testing.TB, with ...laraveltest.Option) *laraveltest.Client {
	with = append([]laraveltest.Option{
		laraveltest.Env(map[string]string{
			"APP_ENV":              "testing",
			"APP_DEBUG":            "true",
			"BCRYPT_ROUNDS":        "4",
			"BROADCAST_CONNECTION": "discard",
			"CACHE_STORE":          "memory",
			"FEATURE_STORE":        "memory",
			"INERTIA_SSR":          "false",
			"MAIL_MAILER":          "log",
			"OTEL_SDK_DISABLED":    "true",
			"QUEUE_CONNECTION":     "sync",
			"SESSION_DRIVER":       "memory",
			"SMS_SENDER":           "log",
			"WORKFLOW_STORE":       "memory",
		}),
		laraveltest.RefreshDatabase,
	}, with...)

	return laraveltest.New(t, bootstrap.Options(), with...)
}
```

`laraveltest.New` 会像 `main.go` 一样，根据 [`bootstrap.Options`](/go/docs/0.x/structure#configuring-your-application) 构建应用，其中也包括你的[服务](/go/docs/0.x/services)。`with` 中的每个选项都会针对单个测试修改应用配置，例如 [`laraveltest.FakeDisk("public")`](/go/docs/0.x/filesystem#testing)。应用中的 `tests.New` 默认添加了 [`RefreshDatabase`](#refreshing-the-database)，因此每个测试都会拥有独立的数据库。请将所有测试都需要的通用配置放在 `tests.New` 中，这样每个测试只需指定自己要更改的部分。任务、监听器和命令的测试同样会使用 `tests.New`，因此它们也应该放在 `tests/feature` 目录中。

仅用于计算值的代码（例如计算订单价格的函数）并不需要启动整个应用。你可以直接在源码同级的同一包中，用普通的 Go 测试来测试它：

```go
package orders

import "testing"

func TestShippingIsFreeOverFiftyDollars(t *testing.T) {
	if got := Shipping(Order{Subtotal: 6000}); got != 0 {
		t.Errorf("shipping was %d, want 0", got)
	}
}
```

当断言失败时，它会在测试中报告失败原因（包含预期结果和实际收到的响应），然后测试会继续执行。每个断言都会返回响应对象，因此你可以进行链式调用：

```go
client.Get("/").AssertOK().AssertSee("Laravel").AssertHeader("Content-Type", "text/html; charset=utf-8")
```

每次调用 `tests.New` 都会构建一个全新的应用实例，它拥有各自独立的服务、时钟、Session 和配置，因此一个测试不会影响另一个测试的状态，各个测试也可以通过 `t.Parallel()` 并行运行。

<a id="running-tests" name="running-tests"></a>
### 运行测试

使用 Go 的测试运行器来运行测试。如果只想运行部分测试，可以指定包名并传入一个匹配部分测试名称的模式：

```shell
go test ./...

go test ./tests/feature -run Invitations
```

被测应用会将日志输出到测试中，因此失败的测试会显示它发送的每个请求以及应用报告的每个错误。传入 `-v` 参数也可以查看通过测试的日志。在 CI 服务器上，可以添加 `-race` 参数以启用 Go 的竞态检测器来运行测试，这有助于发现未使用锁而共享数据的处理器。

<a id="configuring-your-tests" name="configuring-your-tests"></a>
## 配置测试

`laraveltest.New` 会读取你的 `.env` 文件（Shell 中设置的环境变量优先级更高），将 `APP_ENV` 设置为 `testing`，并应用 `tests/tests.go` 中通过 `laraveltest.Env` 传入的覆盖配置。`.env` 中未被 `tests/tests.go` 覆盖的任何变量（如 `DATABASE_URL` 或应用自身的 API 密钥）仍会照常生效。

如果 `.env` 中的某个变量缺失或为空（例如在没有 `.env` 文件的 CI 环境中缺少 `APP_KEY`），`laraveltest.New` 会自动生成一个全新的 `APP_KEY`，并填入与 `tests/tests.go` 中相同的快速内存回退配置，以确保测试依然能够正常运行。

如果要为所有测试更改某个环境变量，可以在 `tests/tests.go` 中的 `laraveltest.Env` 里添加或编辑对应条目。如果想让 `.env` 中的值生效，而不是使用 `tests/tests.go` 中的覆盖值（例如针对 `.env` 中配置的 Redis 缓存进行测试），请从 `tests/tests.go` 中移除该条目。

你也可以在项目根目录中创建 `.env.testing` 文件。当 `.env.testing` 存在时，`laraveltest.New` 会读取它而不是 `.env`，并且 `tests/tests.go` 中的覆盖配置仍会在此基础上生效。

如果要为单个测试覆盖某个变量，可以将 `laraveltest.Env` 传给 `tests.New`。后传入的 `laraveltest.Env` 选项会覆盖先前的选项，并且它们会同时配置 Laravel 自身的设置以及你的[服务](/go/docs/0.x/services)和[扩展包](/go/docs/0.x/packages#testing-packages)读取的设置。例如，下面的测试会在关闭调试模式（模拟生产环境运行方式）的情况下检查页面：

```go
func TestErrorsHideTheirDetailsInProduction(t *testing.T) {
	client := tests.New(t, laraveltest.Env(map[string]string{
		"APP_DEBUG": "false",
	}))

	client.Get("/reports/broken").AssertStatus(500).AssertDontSee("connection refused")
}
```

同样的选项也可以设置你自己的服务在 `services.New` 中从 `env` 读取的变量：

```go
func TestPricesAreShownInEuros(t *testing.T) {
	client := tests.New(t, laraveltest.Env(map[string]string{
		"BILLING_CURRENCY": "eur",
	}))

	client.Get("/pricing").AssertSee("€")
}
```

传入空字符串（例如 `"STRIPE_KEY": ""`），可以为单个测试清除从 `.env` 继承的变量。

<a id="making-requests" name="making-requests"></a>
## 发起请求

客户端为每种 HTTP 方法都提供了对应的方法。每个方法都接收一个路径（可以包含查询字符串），并返回一个 `*webtest.Response` 用于链式调用[断言](#available-assertions)：

```go
func TestPostsAreListed(t *testing.T) {
	client := tests.New(t)

	client.Get("/posts?page=2").AssertOK().AssertSee("Posts")
}
```

`Post`、`Put` 和 `Patch` 接收要发送的表单数据，而 `Delete` 和 `Head` 只接收路径。客户端会在每次请求中发送 `Sec-Fetch-Site: same-origin`，就像浏览器访问你自己的页面一样，因此它的请求无需令牌即可通过 [CSRF 保护](/go/docs/0.x/csrf)。

<a id="named-routes" name="named-routes"></a>
### 命名路由

为了避免硬编码路由器已经命名的路径，你可以使用 `client.Route`、`client.SignedRoute` 和 `client.TemporarySignedRoute` 来构建 URL。如果路由名称或参数无效，这些方法都会直接判定测试失败：

```go
post := client.Create(factories.Post)

client.Get(client.Route("posts.show", "post", &post)).AssertOK()

link := client.TemporarySignedRoute("invitations.accept", time.Hour, "invitation", invitation.ID)
client.Get(link).AssertOK()
```

<a id="customizing-request-headers" name="customizing-request-headers"></a>
### 自定义请求头

`WithHeader` 会返回一个在每次请求中都携带指定请求头的客户端：

```go
client.WithHeader("Accept-Language", "fr").Get("/").AssertSee("Bienvenue")
```

要使用 Bearer 令牌对 API 请求进行身份验证，请调用 `WithToken`，它会自动设置 `Authorization` 请求头：

```go
client.WithToken("test-token").GetJSON("/api/user").AssertOK()
```

`WithHeader` 或 `WithToken` 返回的客户端会与原客户端共享 Cookie，因此你可以为单个请求添加请求头而不会丢失 Session。

请求的默认来源 IP 地址为 `192.0.2.1`。如果要从其他 IP 地址发送请求（例如测试[受信任的代理](/go/docs/0.x/middleware#trusting-proxies)或[限流](/go/docs/0.x/rate-limiting#testing)时），请使用 `WithIP`：

```go
client.WithIP("203.0.113.7").Post("/login", nil).AssertRedirect("/login")
```

<a id="sending-input" name="sending-input"></a>
### 发送输入数据

`Post`、`Put` 和 `Patch` 会像浏览器提交表单一样发送表单数据，因此验证失败的表单会带着错误信息重定向回上一页。表单使用标准库中表示表单字段的 `url.Values` 类型，传入 `nil` 表示不发送任何输入。如果改为向 API 发送 JSON 数据，请使用 `PostJSON`、`PutJSON` 或 `PatchJSON`，详见[测试 JSON API](#testing-json-apis)：

```go
func TestUsersCanSignUp(t *testing.T) {
	client := tests.New(t)

	client.Post("/sign-up", url.Values{
		"name":                  {"Taylor"},
		"email":                 {"taylor@laravel.com"},
		"password":              {"secret123"},
		"password_confirmation": {"secret123"},
	}).AssertRedirect("/dashboard")

	client.PostJSON("/api/users", map[string]any{"name": "Abigail", "email": "abigail@laravel.com"}).
		AssertCreated()
}
```

如果要原封不动地发送原始请求体（例如带有签名的 Webhook 载荷），请使用 `PostBody`、`PutBody` 或 `PatchBody` 并传入 Content-Type 和字节切片：

```go
client.WithHeader("Stripe-Signature", signature).
	PostBody("/webhooks/stripe", "application/json", []byte(`{"type": "invoice.paid"}`)).
	AssertOK()
```

对于其他任何 HTTP 方法或自定义请求设置，可以使用 `httptest.NewRequest` 构建一个 `*http.Request`，并通过 `Do` 方法发送：

```go
request := httptest.NewRequest("POST", "/webhooks/stripe", strings.NewReader(`{"type": "invoice.paid"}`))
request.Header.Set("Content-Type", "application/json")

client.Do(request).AssertOK()
```

<a id="uploading-files" name="uploading-files"></a>
### 上传文件

要测试文件上传，请调用 `Upload`，它会通过 `POST` 请求发送一个包含你指定字段和文件的 multipart 表单。`webtest.File` 用于指定表单字段名、文件名和文件内容，你可以从 `testdata` 目录中的测试夹具文件读取内容：

```go
png, err := os.ReadFile("testdata/avatar.png")
if err != nil {
	t.Fatal(err)
}

client.Upload("/profile/avatar", url.Values{"caption": {"Me"}}, webtest.File{
	Field:   "avatar",
	Name:    "avatar.png",
	Content: png,
}).AssertRedirect("/profile")
```

如果不想在代码仓库中保留测试夹具文件，而又想测试文件大小限制或图片上传，可以使用 `webtest.FakeFile(field, name, kilobytes)` 生成指定大小的文件，或者使用 `webtest.FakeImage(field, name, width, height)` 生成指定尺寸的有效 PNG 图片：

```go
client.Upload("/profile/avatar", nil, webtest.FakeImage("avatar", "avatar.png", 640, 480)).
	AssertRedirect("/profile")

client.Upload("/documents", nil, webtest.FakeFile("document", "report.pdf", 6000)).
	AssertInvalid("document")
```

由于 `FakeFile` 会用零字节填充文件，因此检查文件实际内容的验证规则（如 `rule.Image` 和 `rule.Mimes`）会拒绝该文件。

<a id="cookies-and-sessions" name="cookies-and-sessions"></a>
### Cookie 与 Session

客户端会像浏览器一样保存收到的 Cookie，并在后续请求中自动发送它们。因此，单个测试可以追踪访客跨越多个请求的操作，Session 也会在各次请求之间自动保持：

```go
func TestTheCartRemembersItsItems(t *testing.T) {
	client := tests.New(t)

	client.Post("/cart", url.Values{"product": {"42"}}).AssertRedirect("/cart")

	client.Get("/cart").AssertOK().AssertSee("1 item")
}
```

每个测试在开始时默认没有 Session。如果希望测试开始时 Session 中已经包含某些数据（例如之前页面保存的优惠券），可以调用 `WithSession`。随后可以使用 `AssertSessionHas` 和 `AssertSessionMissing` 来检查处理器存储或[闪存](/go/docs/0.x/session#flash-data)的数据：

```go
client.WithSession(map[string]any{"coupon": "WELCOME10"}).
	Post("/checkout", nil).
	AssertRedirect("/orders").
	AssertSessionHas("status", "Order placed!").
	AssertSessionMissing("coupon")
```

Session 键名支持点号表示法，例如 `settings.theme`。你可以使用 `AssertSessionPresent` 仅检查某个键是否有值，或者使用 `AssertSessionWhere` 通过自定义函数来检查值，该函数的参数类型即为读取该值时使用的类型：

```go
client.Post("/cart", url.Values{"product": {"7"}}).
	AssertSessionPresent("cart").
	AssertSessionWhere("cart", func(cart []int) bool { return slices.Contains(cart, 7) })
```

Session 断言仅对运行了 Session 中间件的路由有效，例如 `routes/web.go` 中的路由。

要发送自定义 Cookie，请使用其明文值调用 `WithCookie`，即使该路由会[对其 Cookie 进行加密](/go/docs/0.x/cookies#cookies-and-encryption)也是如此。在响应方面，`AssertCookie` 会检查应用设置该 Cookie 时的值（加密前），`AssertCookieExpired` 会检查响应是否移除了某个 Cookie，`AssertCookiePresent` 和 `AssertCookieMissing` 则用于检查响应是否设置了某个 Cookie：

```go
client.WithCookie("theme", "dark").Get("/").AssertSee("dark")

client.Post("/theme", url.Values{"theme": {"dark"}}).AssertCookie("theme", "dark")

client.Post("/tour/dismiss", nil).AssertCookieExpired("tour")
```

一个客户端相当于一个浏览器。通过 `WithHeader`、`WithCookie`、`From` 或 `ActingAs` 从该客户端派生出的每个客户端都会共享其 Cookie，从而共享同一个 Session。如果要模拟第二个访客，或者同一个用户在第二台设备上的操作，请调用 `NewBrowser`。它会返回一个指向同一应用的客户端，共享相同的数据库、时钟和 Fake 模拟实例，但拥有独立的 Cookie 容器。例如，下面的测试验证更改密码会使用户在其他设备上退出登录：

```go
func TestChangingThePasswordLogsOutOtherDevices(t *testing.T) {
	client := tests.New(t)
	client.Create(factories.User, func(u *models.User) { u.Email = "taylor@laravel.com" })
	login := url.Values{"email": {"taylor@laravel.com"}, "password": {"password"}}

	laptop := client
	laptop.Post("/login", login).AssertAuthenticated()
	phone := client.NewBrowser()
	phone.Post("/login", login).AssertAuthenticated()

	laptop.Put("/settings/password", url.Values{
		"current_password":      {"password"},
		"password":              {"new-password"},
		"password_confirmation": {"new-password"},
	}).AssertValid()

	laptop.Get("/dashboard").AssertOK()
	phone.Get("/dashboard").AssertRedirect("/login")
}
```

再次调用 `tests.New` 并不会为你提供第二个浏览器，而是会构建一个拥有独立加密密钥、数据库事务和时钟的全新应用实例。

<a id="acting-as-a-user" name="acting-as-a-user"></a>
### 模拟用户身份

应用中的大多数页面（例如仪表盘）都是面向已登录用户的。要以某个用户的身份发送请求，可以使用[模型工厂](/go/docs/0.x/factories)创建一个用户并将其传给 `ActingAs`，该方法会返回一个以该用户身份发送请求的客户端：

```go
package feature_test

import (
	"testing"

	"app/database/factories"
	"app/tests"
)

func TestUsersSeeTheirDashboard(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)

	client.ActingAs(&user).Get("/dashboard").AssertOK()
}
```

要在登录、注册或退出登录请求后检查当前登录的用户，请使用 `AssertAuthenticated`、`AssertAuthenticatedAs(&user)` 或 `AssertGuest`。它们会读取请求结束后留下的 Session，因此除非你的处理器执行了登录操作，否则通过 `ActingAs` 发送的请求在它们看来仍属于访客。通过模型工厂创建的用户的默认密码为 `password`：

```go
client.Post("/login", url.Values{"email": {user.Email}, "password": {"password"}}).
	AssertRedirect("/dashboard").
	AssertAuthenticatedAs(&user)

client.NewBrowser().Post("/login", url.Values{"email": {user.Email}, "password": {"wrong"}}).
	AssertGuest()
```

要了解更多信息，请参阅身份验证指南中的[测试](/go/docs/0.x/authentication#testing)章节。

<a id="following-redirects" name="following-redirects"></a>
### 跟随重定向

表单提交后通常会返回重定向响应，访客最终看到的是重定向目标页面。测试客户端会像浏览器一样自动跟随每次重定向：它会携带收到的 Cookie 发送一个 `GET` 请求，因此一次请求就能检查这两个步骤。`AssertRedirect` 用于检查你发送的请求重定向到了哪里，而它之后的断言则用于检查访客最终到达的页面，包括其中的[闪存消息](/go/docs/0.x/session#flash-data)：

```go
client.Post("/posts", url.Values{"title": {"Hello"}}).
	AssertRedirect("/posts").
	AssertOK().
	AssertSee("Post created!")
```

验证断言和 Session 断言会读取你所发送的请求在客户端跟随重定向之前留下的 Session 状态，因此它们仍然能够看到该请求闪存的错误和数据。

当遇到跳转到其他站点（例如支付服务商的结账页面）的重定向时，客户端会停止跟随，并将该重定向响应直接返回，供你使用 `AssertRedirect` 进行检查。如果要检查重定向响应本身的状态码或响应头，请使用 `WithoutRedirects` 发送请求：

```go
client.WithoutRedirects().Post("/posts", url.Values{"title": {"Hello"}}).
	AssertFound().
	AssertHeader("Location", "/posts")
```

<a id="redirecting-back" name="redirecting-back"></a>
### 重定向回上一页

验证失败的表单会将浏览器重定向回来源页面，并闪存错误信息和提交的输入数据。可以使用 `From` 告诉测试客户端该请求来自哪个页面，然后使用 `AssertRedirectBackWithErrors` 检查重定向：

```go
func TestSignUpsNeedAValidEmail(t *testing.T) {
	client := tests.New(t)

	form := url.Values{"name": {"Taylor"}, "email": {"taylor"}, "password": {"secret123"}}

	client.From("/sign-up").Post("/sign-up", form).
		AssertRedirectBackWithErrors("email").
		AssertSessionHasInput("email", "taylor").
		AssertSessionMissingInput("password")
}
```

`From` 会设置请求的 `Referer` 请求头。`AssertRedirectBack` 仅检查重定向目标，而 `AssertRedirectBackWithoutErrors` 还会同时检查验证是否通过。`AssertSessionHasInput` 用于检查下一页表单中显示的[旧输入数据](/go/docs/0.x/validation#errors-and-old-input)，并且密码字段永远不会被闪存。

<a id="available-assertions" name="available-assertions"></a>
## 可用断言

响应上的每个断言都会返回响应本身，因此你可以将多个检查链式组合在一起。除了下面列出的断言外，还有专门的章节分别介绍 [Cookie 与 Session](#cookies-and-sessions)、[身份验证](#acting-as-a-user)、[JSON](#testing-json-apis)、[Inertia](#testing-inertia-pages)、[视图](#testing-views)、[Head 元数据](#testing-head-metadata) 以及[错误](#testing-errors)。
<a id="status-assertions" name="status-assertions"></a>
### 状态码断言

使用 `AssertStatus` 并传入状态码，或针对常见 HTTP 状态码调用对应的具名断言：

```go
client.Get("/posts").AssertOK()
client.PostJSON("/api/posts", map[string]any{"title": "Hello"}).AssertCreated()
client.Delete("/api/posts/1").AssertNoContent()
client.Get("/missing").AssertNotFound()
client.Get("/custom").AssertStatus(http.StatusTeapot)
```

| 断言 | 断言内容 |
| --- | --- |
| `AssertStatus(status)` | 精确的状态码 |
| `AssertOK()`, `AssertCreated()`, `AssertAccepted()`, `AssertNoContent()` | `200`、`201`、`202`，或带有空响应体的 `204` 状态码 |
| `AssertSuccessful()`, `AssertClientError()`, `AssertServerError()` | 任意 `2xx`、`4xx` 或 `5xx` 状态码 |
| `AssertBadRequest()`, `AssertUnauthorized()`, `AssertPaymentRequired()`, `AssertForbidden()`, `AssertNotFound()` | `400`、`401`、`402`、`403` 或 `404` 状态码 |
| `AssertMethodNotAllowed()`, `AssertNotAcceptable()`, `AssertRequestTimeout()`, `AssertConflict()`, `AssertGone()` | `405`、`406`、`408`、`409` 或 `410` 状态码 |
| `AssertUnsupportedMediaType()`, `AssertUnprocessable()`, `AssertFailedDependency()`, `AssertTooManyRequests()` | `415`、`422`、`424` 或 `429` 状态码 |
| `AssertInternalServerError()`, `AssertServiceUnavailable()` | `500` 或 `503` 状态码 |

<a id="redirect-assertions" name="redirect-assertions"></a>
### 重定向断言

要检查请求重定向到了何处，可将路径或 URL 传入 `AssertRedirect`。要检查它是否重定向到了命名路由，请使用 `AssertRedirectToRoute` 并传入路由名称和参数，参数格式与 [`urls.Route`](/go/docs/0.x/urls) 相同。`AssertRedirectToSignedRoute` 还会检查该 URL 是否具有尚未过期的有效[签名](/go/docs/0.x/urls#signed-urls)：

```go
client.Post("/posts", url.Values{"title": {"Hello"}}).AssertRedirect("/posts")

client.Post("/orders", url.Values{"plan": {"pro"}}).AssertRedirectToRoute("orders.show", "order", 1)

client.Post("/invitations", url.Values{"email": {"abigail@laravel.com"}}).
	AssertRedirectToSignedRoute("invitations.accept", "invitation", 7)
```

| 断言 | 断言内容 |
| --- | --- |
| `AssertRedirect(location)`, `AssertRedirectContains(text)` | 所发送的请求重定向到了该路径或 URL，或重定向目标位置包含该文本 |
| `AssertRedirectToRoute(name, params...)` | 重定向到指定命名路由 |
| `AssertRedirectToSignedRoute(name, params...)` | 重定向到指定命名路由的有效[签名 URL](/go/docs/0.x/urls#signed-urls) |
| `AssertRedirectBack()`, `AssertRedirectBackWithErrors(fields...)`, `AssertRedirectBackWithoutErrors()` | 重定向回请求[来源页面](#redirecting-back) |
| `AssertMovedPermanently()`, `AssertFound()`, `AssertNotModified()`, `AssertTemporaryRedirect()`, `AssertPermanentRedirect()` | `301`、`302`、`304`、`307` 或 `308` 状态码，仅在[不跟随重定向](#following-redirects)时可见 |

<a id="header-and-download-assertions" name="header-and-download-assertions"></a>
### 响应头与下载断言

要检查响应头，或检查响应是否下载了文件，请使用响应头与下载断言：

```go
client.Get("/api/posts").
	AssertHeader("X-Request-Id", "req_123").
	AssertHeaderContains("Cache-Control", "no-store").
	AssertHeaderPresent("ETag").
	AssertHeaderMissing("X-Powered-By")

client.Get("/invoices/1/download").AssertOK().AssertDownload("invoice-1.pdf")
```

| 断言 | 断言内容 |
| --- | --- |
| `AssertHeader(key, value)`, `AssertHeaderContains(key, text)` | 响应头的精确值，或其包含的文本内容 |
| `AssertHeaderPresent(key)`, `AssertHeaderMissing(key)` | 响应中包含该响应头，或不包含该响应头 |
| `AssertDownload(name)` | 响应下载了具有该名称的文件 |

<a id="content-assertions" name="content-assertions"></a>
### 内容断言

要检查响应体中的文本或 HTML，请使用内容断言：

```go
client.Get("/posts").
	AssertOK().
	AssertSee("Taylor's Post").
	AssertDontSee("Draft Post").
	AssertSeeInOrder("First Post", "Second Post").
	AssertSeeHTML("<h1>Posts</h1>")
```

| 断言 | 断言内容 |
| --- | --- |
| `AssertSee(text)`, `AssertDontSee(text)` | 响应体包含或不包含指定文本（按原样匹配或按模板转义后的形式匹配） |
| `AssertSeeInOrder(texts...)` | 响应体按顺序包含这些文本 |
| `AssertSeeHTML(markup)`, `AssertDontSeeHTML(markup)` | 响应体按原样包含或不包含指定的 HTML 标记 |

<a id="validation-assertions" name="validation-assertions"></a>
### 验证断言

要检查哪些字段验证失败或通过，请使用验证断言。它们会从 `422` JSON 响应中读取错误，或在表单重定向返回时从会话中读取错误：

```go
client.Post("/sign-up", url.Values{"name": {"Taylor"}, "email": {"not-an-email"}}).
	AssertInvalid("email", "password").
	AssertValid("name").
	AssertInvalidMessage("email", "valid email")

client.Post("/settings/password", url.Values{"password": {"short"}}).
	AssertInvalidIn("password", "password")
```

| 断言 | 断言内容 |
| --- | --- |
| `AssertInvalid(fields...)` | 验证失败且每个指定字段均有错误 |
| `AssertValid(fields...)` | 指定字段均无错误；若未传入字段，则表示验证通过 |
| `AssertInvalidMessage(field, text)` | 指定字段的某条错误消息包含该文本 |
| `AssertInvalidIn(bag, fields...)`, `AssertInvalidMessageIn(bag, field, text)`, `AssertValidIn(bag, fields...)` | 与上述检查相同，适用于将错误存放在[命名错误包](/go/docs/0.x/validation#pages-with-several-forms)中的表单 |

<a id="inspecting-responses-directly" name="inspecting-responses-directly"></a>
### 直接检查响应

对于断言方法未覆盖的检查，可以读取响应的 `Status`、`Header` 和 `Body` 字段，并像在任何 Go 测试中一样使用 `t.Errorf` 报告错误。`Cookie(name)` 返回响应设置的 Cookie，其中保存着已解密的值；`JSON[T]()` 将响应体解码为类型 `T` 的值。`Request` 字段保存了应用程序收到的请求信息，例如是由哪个路由处理的：

```go
res := client.Get("/users/7").AssertOK()

if name := res.Request.Route().Name; name != "users.show" {
	t.Errorf("the route was %q", name)
}

t.Log(res.Body)
```

Go 仅在测试失败时，或在向 `go test` 传入 `-v` 参数时，才会显示测试记录的日志。

<a id="testing-json-apis" name="testing-json-apis"></a>
## 测试 JSON API

`GetJSON` 发送一个请求返回 JSON 的 `GET` 请求。`PostJSON`、`PutJSON` 和 `PatchJSON` 同样如此，并将你传入的值（例如结构体或 map）作为 JSON 请求体发送。`DeleteJSON` 发送一个请求返回 JSON 的 `DELETE` 请求，可附带可选的 JSON 请求体。

`AssertJSON` 用于检查响应体是否包含指定的值。只需按结构写出你关心的字段，Laravel 会忽略对象中你未提及的键（例如 `id`、`email` 或 `meta`），以及列表中你给出的元素之后的其余元素。列表元素会从第一个开始按顺序进行比较。例如，如果 `/api/users` 返回：

```json
{
	"data": [
		{ "id": 1, "name": "Taylor", "email": "taylor@laravel.com" },
		{ "id": 2, "name": "Abigail", "email": "abigail@laravel.com" }
	],
	"meta": { "total": 2 }
}
```

你只需要给出想要检查的键：

```go
func TestUsersAreListed(t *testing.T) {
	client := tests.New(t)

	client.GetJSON("/api/users").AssertOK().AssertJSON(map[string]any{
		"data": []any{
			map[string]any{"name": "Taylor"},
			map[string]any{"name": "Abigail"},
		},
	})
}
```

当断言失败时，失败信息会指出 JSON 首次出现差异的位置，例如 `data.1.name`。

要按点号路径检查单个值，请调用 `AssertJSONPath`。路径的各段由对象键和列表索引组成，因此 `data.0.name` 读取第一个用户的名称。要统计列表或对象的元素数量，请使用 `AssertJSONCount`，其中路径 `""` 表示统计响应体本身：

```go
client.GetJSON("/api/users").
	AssertJSONPath("data.0.name", "Taylor").
	AssertJSONCount("data", 2)
```

要用你自己的代码检查某个值，可以向 `AssertJSONPathWhere` 传入一个函数，该函数的参数类型即为读取该值时所用的类型。要检查某个路径不存在值，请使用 `AssertJSONMissingPath`：

```go
client.GetJSON("/api/users").
	AssertJSONPathWhere("meta.total", func(total int) bool { return total >= 2 }).
	AssertJSONMissingPath("data.0.password")
```

要精确匹配整个响应体（不允许存在其他键或元素），请使用 `AssertExactJSON`；或者使用 `AssertSimilarJSON` 以允许列表按任意顺序匹配。

与 `AssertJSON` 从响应体顶层开始匹配不同，`AssertJSONFragment` 检查某个对象是否出现在响应体的任意位置（例如列表中的某个用户），而 `AssertJSONMissing` 则检查它未出现在任何位置：

```go
client.GetJSON("/api/users").
	AssertJSONFragment(map[string]any{"name": "Taylor", "role": "admin"}).
	AssertJSONMissing(map[string]any{"name": "Jess"})
```

要在不固定具体值的情况下检查响应体的键和嵌套结构，请使用 `AssertJSONStructure`。列表用于指定必需的键，map 用于指定每个键对应值的结构，而键 `*` 则用于指定列表中每个元素的结构：

```go
client.GetJSON("/api/users").AssertJSONStructure(map[string]any{
	"data": map[string]any{"*": []any{"id", "name", map[string]any{"team": []any{"id", "name"}}}},
	"meta": []any{"total"},
})
```

如果希望结构中未列出的键也导致测试失败，请使用 `AssertExactJSONStructure`。

要将响应体作为自定义类型来处理，请使用 `JSON[T]()` 对其进行解码；如果响应体不是该类型的有效 JSON，测试就会失败。字段仅匹配与自身名称完全一致的键，因此请为每个字段添加 `json` 标签：

```go
type usersResponse struct {
	Data []struct {
		Name string `json:"name"`
	} `json:"data"`
}

body := client.GetJSON("/api/users").AssertOK().JSON[usersResponse]()
```

<a id="fluent-json-assertions" name="fluent-json-assertions"></a>
### 流式 JSON 断言

API 响应有时会意外返回本不应发送的字段，例如模型中新增的敏感列。`AssertJSONMatches` 会将响应体作为 `*webtest.JSON` 传给你提供的函数，如果响应体中有任何键未被检查，断言就会失败，除非你使用 `Etc` 允许其余键存在：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/webtest"

	"app/tests"
)

func TestUsersAreShownWithoutTheirPassword(t *testing.T) {
	client := tests.New(t)

	client.GetJSON("/api/users/1").AssertJSONMatches(func(j *webtest.JSON) {
		j.Equals("id", 1).
			Equals("name", "Taylor").
			Missing("password").
			Scope("team", func(team *webtest.JSON) { team.Has("id").Etc() })
	})
}
```

使用 `Scope` 检查指定路径处的对象或列表（函数内部的相对路径将从该处开始），使用 `First` 检查列表的第一个元素，使用 `Each` 检查每个元素，并使用 `Etc` 允许你不检查的键：

```go
client.GetJSON("/api/users").AssertJSONMatches(func(j *webtest.JSON) {
	j.Count("data", 2).
		First("data", func(user *webtest.JSON) { user.Equals("name", "Taylor").Etc() }).
		Each("data", func(user *webtest.JSON) {
			user.Where("id", func(id int) bool { return id > 0 }).Missing("password").Etc()
		}).
		Etc()
})
```

| 方法 | 断言内容 |
| --- | --- |
| `Has(path)`, `HasAny(paths...)`, `Missing(path)` | 某个路径存在值、多个路径中至少有一个存在值，或该路径不存在值 |
| `Equals(path, want)` | 指定路径上的值 |
| `Where(path, check)` | 指定路径上的值（按函数参数类型读取）通过你的检查函数 |
| `Contains(path, item)` | 列表或对象中包含指定元素 |
| `Count(path, n)`, `CountBetween(path, least, most)` | 列表或对象包含的元素数量 |
| `Scope(path, check)`, `First(path, check)`, `Each(path, check)` | 使用独立函数检查指定路径的值、列表的第一个元素或每个元素 |
| `Etc()` | 不做任何断言：允许函数中未检查的键存在 |

<a id="testing-inertia-pages" name="testing-inertia-pages"></a>
## 测试 Inertia 页面

要测试 [Inertia](/go/docs/0.x/inertia) 页面，请传入页面组件名调用 `AssertInertia`，然后使用 `AssertProp` 和 `AssertPropMissing` 按点号路径检查其 props：

```go
client.Get("/users/1").
	AssertOK().
	AssertInertia("Users/Show").
	AssertProp("user.name", "Taylor").
	AssertPropMissing("user.password")
```

有关延迟 props、闪存数据、局部重载以及使用 `AssertInertiaMatches` 检查所有 props 的内容，请参阅 Inertia 指南中的[测试页面](/go/docs/0.x/inertia#testing-pages)一节。

<a id="testing-views" name="testing-views"></a>
## 测试视图

渲染了[视图](/go/docs/0.x/views)的响应会保留视图名称以及处理器传入的数据，因此你无需匹配 HTML 即可检查它们。`AssertViewIs` 用于检查视图名称，而 `AssertViewHas` 则通过点号路径检查值，路径可跨越 map 键、导出的结构体字段、无参数导出方法（例如分页器的 `Items`）以及切片索引，例如 `Users.0.Name` 或 `Posts.Items.0.Title`：

```go
func TestTheUserListShowsEachUser(t *testing.T) {
	client := tests.New(t)
	client.Create(factories.User, func(u *models.User) { u.Name = "Taylor" })

	client.Get("/users").
		AssertOK().
		AssertViewIs("users.index").
		AssertViewHas("Users.0.Name", "Taylor")
}
```

要将整个页面与基于预期数据渲染出的视图进行比较，请使用 `AssertRenders`，详见视图指南中的[测试视图](/go/docs/0.x/views#testing-views)一节。

<a id="testing-head-metadata" name="testing-head-metadata"></a>
## 测试 Head 元数据

要检查页面的 [Head 元数据](/go/docs/0.x/head)（例如标题和社交标签），请使用 `AssertTitle`、`AssertMeta` 和 `AssertMetaMissing`。它们会读取 HTML 页面的 `<head>` 或 Inertia 页面的 `head` prop，因此同一套测试对两者均适用：

```go
client.Get("/posts/1").
	AssertOK().
	AssertTitle("Hello World · Laravel").
	AssertMeta("og:title", "Hello World · Laravel").
	AssertMetaMissing("robots")
```

有关结构化数据、规范 URL 等链接以及其余 Head 断言的内容，请参阅 Head 指南中的[测试 Head](/go/docs/0.x/head#testing-the-head) 一节。

<a id="testing-errors" name="testing-errors"></a>
## 测试错误

因[错误](/go/docs/0.x/errors)而渲染的响应会保留其来源错误，因此你可以直接检查该错误本身，而不必匹配页面文本。例如，假设当银行卡被拒时，你的结账处理器会返回 `store.ErrCardDeclined` 错误。`AssertError` 像 `errors.Is` 一样检查响应中的错误，而 `AssertErrorWhere` 则像 `errors.As` 一样查找特定类型的错误并检查其字段：

```go
client.Post("/checkout", nil).AssertPaymentRequired().AssertError(store.ErrCardDeclined)

client.Post("/checkout", nil).AssertErrorWhere(func(err *store.DeclinedError) bool {
	return err.Reason == "insufficient funds"
})
```

`AssertReported` 检查请求是否[报告](/go/docs/0.x/errors)了匹配的错误（无论是因请求以该错误失败，还是因为你的代码将其传给了 `r.Report`）。`AssertNotReported` 检查请求是否未报告匹配的错误，`AssertNothingReported` 则检查请求是否完全没有报告任何错误。

当 `laravel.Report` 在请求之外（例如在任务中）报告错误时，没有任何响应会持有该错误。此时请在客户端上调用 `AssertReported`，它会检查应用程序在测试期间报告的所有错误。要了解更多信息，请参阅错误处理指南中的[测试错误](/go/docs/0.x/errors#testing-errors)一节。

<a id="testing-the-database" name="testing-the-database"></a>
## 测试数据库

注册用户或下单的测试需要一个包含你的数据表、且没有先前测试遗留数据行的数据库。Laravel 会为每个测试提供一个由你的数据库迁移构建出来的数据库，并在测试结束时回滚该测试写入的数据。

<a id="refreshing-the-database" name="refreshing-the-database"></a>
### 刷新数据库

你的应用程序的 `tests.New` 会将 `laraveltest.RefreshDatabase` 传给 `laraveltest.New`，因此它构建的每个测试都会拥有一个数据库：

```go
package feature_test

import (
	"net/url"
	"testing"

	"go.laravel.com/db"

	"app/tests"
)

func TestPublishingAPostSavesIt(t *testing.T) {
	client := tests.New(t)

	client.Post("/posts", url.Values{"title": {"Hello"}}).AssertRedirect("/posts")

	client.AssertDatabaseHas("posts", db.Values{"title": "Hello"})
}
```

测试不会直接在 `DATABASE_URL` 指定的数据库上运行，因为那样会修改你的开发数据。相反，每个测试包都会借用旁边一个带编号的测试数据库副本，且该副本不会被其他正在运行的包使用，从而使 `go test ./...` 能够同时运行你的各个包。例如，当 `DATABASE_URL` 为 `postgres://postgres@127.0.0.1/laravel` 时，测试会使用 `laravel_test_1`、`laravel_test_2` 等数据库。`RefreshDatabase` 会从 `.env` 或 `.env.testing` 文件、Shell 环境变量或 `laraveltest.Env` 中读取 `DATABASE_URL`。它会在 PostgreSQL 和 MySQL 上创建这些副本，因此数据库用户需要具备创建数据库的权限。而在 SQLite 上，每个客户端都会改用内存中的新数据库。

这些副本会在多次测试运行之间保留，因此测试无需每次都等待执行数据库迁移。当你的应用程序代码或该包的测试发生更改（包括数据库迁移的变更）时，Laravel 会根据你所有的[数据库迁移](/go/docs/0.x/migrations)重新构建该包的副本。如果你已[将数据库迁移压缩](/go/docs/0.x/migrations#squashing-migrations)到架构文件中，Laravel 会先加载该文件，然后仅运行此后新增的迁移；当你有数百个迁移时，这能大幅加快测试数据库的构建速度。修改架构文件也会触发副本重建。

如果你的应用程序没有数据库，请从 `tests/tests.go` 中移除 `laraveltest.RefreshDatabase`，这样你的测试就不再需要数据库服务器。

每个客户端都在一个永不提交的事务中运行，因此其更改会在测试结束时消失。客户端的请求、模型工厂以及你通过 [`client.Context()`](#calling-your-code-directly) 调用的代码都使用该事务，而你的应用程序自身的事务则会作为保存点（savepoint）在其中运行。请注意以下差异：

- 自增 ID 会在测试之间持续递增，因为回滚不会重置它们。请断言应用程序返回的 ID，而不要硬编码诸如 `1` 这样的固定值。
- 请在数据库迁移中创建表，而不是在测试中创建。在 MySQL 上，诸如 `CREATE TABLE` 之类的语句会提交事务。
- 测试写入的数据行对其他连接（例如你自己启动的队列工作进程）是不可见的。

要为测试准备所需的数据行，请使用客户端的 `Create` 方法和[模型工厂](/go/docs/0.x/factories)来创建它们，就像[模拟用户身份](#acting-as-a-user)中那样。`Create` 会通过客户端的事务插入模型，并在插入失败时使测试失败。
<a id="seeding-the-database" name="seeding-the-database"></a>
### 数据填充

如果测试只需要一两条记录，优先使用[模型工厂](/go/docs/0.x/factories)而不是数据填充器，这样每个测试都能明确展示它所依赖的数据：

```go
user := client.Create(factories.User)

posts := client.CreateMany(3, factories.Post.For("user", user))
```

当测试需要较大规模的数据行时，使用你的某个[数据填充器](/go/docs/0.x/seeding)的名称调用客户端的 `Seed`。它会在客户端的事务中运行，因此测试结束时其插入的数据行会消失。如果不传入任何名称，它会像 `db:seed` 一样运行所有数据填充器：

```go
func TestTheArchiveListsEveryPost(t *testing.T) {
	client := tests.New(t)

	client.Seed("posts").Get("/archive").AssertOK().AssertSee("Archive")
}
```

当你的大多数测试都需要相同的行（例如角色数据）时，可以改为对测试数据库的每个副本只填充一次。在 `tests/tests.go` 中将 `laraveltest.SeedOnce` 添加到 `RefreshDatabase` 旁边：

```go
func New(t testing.TB, with ...laraveltest.Option) *laraveltest.Client {
	with = append([]laraveltest.Option{
		laraveltest.RefreshDatabase,
		laraveltest.SeedOnce("roles"),
	}, with...)

	return laraveltest.New(t, bootstrap.Options(), with...)
}
```

数据填充器会在数据库迁移重建副本后立即运行，并且其数据行会被提交。每个测试只回滚它自己的更改，因此每个测试在开始时都包含这些已填充的行，包括统计行数的测试或列出行的测试。与数据库迁移一样，当你的代码或测试发生变化时，数据填充器会再次运行，并且它们在运行时不带有测试的模拟对象。

一个包中的测试共享同一个副本，因此包中的每个测试都需要相同的 `SeedOnce`，这就是为什么应该把它放在 `tests.New` 中。传入其他数据填充器的测试会失败，并说明该副本实际包含哪些数据填充器。

`Seed` 和 `SeedOnce` 都需要 `RefreshDatabase`，这样测试就不会将填充数据写入你的开发数据库。

<a id="database-assertions" name="database-assertions"></a>
### 数据库断言

要检查你的应用写入了什么数据，请使用客户端上的 `AssertDatabaseHas` 以及其他数据库断言。每个断言都会通过客户端的事务读取数据表：

```go
func TestCancellingAnImportFailsIt(t *testing.T) {
	client := tests.New(t)

	client.Post("/imports/7/cancel", nil).AssertRedirect("/imports")

	client.AssertDatabaseHas("imports", db.Values{"id": 7, "status": "failed"})
	client.AssertDatabaseMissing("imports", db.Values{"id": 7, "failed_at": nil})
	client.AssertDatabaseEmpty("import_chunks")
}
```

| 断言 | 断言内容 |
| --- | --- |
| `AssertDatabaseHas(table, values)` | 存在包含所有给定列值的行 |
| `AssertDatabaseMissing(table, values)` | 不存在包含所有给定列值的行 |
| `AssertDatabaseCount(table, count)` | 表中恰好有 `count` 行 |
| `AssertDatabaseEmpty(table)` | 表中没有行 |
| `AssertModelExists(&model)` | 该模型对应的行存在（按其 ID 查找） |
| `AssertModelMissing(&model)` | 该模型对应的行不存在 |

`nil` 值匹配 NULL。当 `AssertDatabaseHas` 失败时，它会显示表中的前几行，以便你查看应用实际写入了什么内容。

这些断言默认读取你的默认数据库。如果你的应用写入了一个[命名连接](/go/docs/0.x/database#using-more-than-one-database)（例如写入 `reporting` 数据库中的审计行），请先使用该连接名称调用 `OnConnection`：

```go
client.OnConnection("reporting").AssertDatabaseCount("audits", 1)
```

你也可以通过 `client.Context()` 加载模型并自行检查其字段，这对于日期和计算值来说通常更清晰：

```go
imported, err := model.Find[models.Import](client.Context(), importID)
if err != nil {
	t.Fatal(err)
}

if imported.FailedAt == nil {
	t.Error("the import has no failed_at time")
}
```

<a id="fakes" name="fakes"></a>
## 模拟（Fakes）

与其在测试中调用外部 API、发送真实邮件或运行外部进程，Laravel 提供了模拟对象（Fake）来记录你的应用发送了什么内容，以便你进行检查。先构建客户端，然后将其传给每个模拟对象的 `New`，这会将该模拟对象安装到该客户端的应用中并返回它。请求运行完成后，使用模拟对象自带的断言来检查它发送的内容：

```go
func TestPlacingAnOrder(t *testing.T) {
	client := tests.New(t)
	dispatched := eventtest.New(client)
	emails := mailtest.New(client)

	client.Post("/orders", url.Values{"total": {"2500"}}).AssertRedirect("/orders")

	emails.AssertSent[mails.OrderConfirmed]()
	dispatched.AssertDispatched[events.OrderPlaced]()
}
```

各个子系统的指南分别介绍了它们对应的模拟对象和断言：

- [事件广播](/go/docs/0.x/broadcasting#testing) (`broadcasttest.New`)
- [事件](/go/docs/0.x/events#testing-events) (`eventtest.New`)
- [HTTP 客户端](/go/docs/0.x/http-client#testing) (`httpclienttest.New`)
- [邮件](/go/docs/0.x/mail#testing) (`mailtest.New`)
- [通知](/go/docs/0.x/notifications#testing) (`notificationtest.New`)
- [进程](/go/docs/0.x/processes#testing) (`processtest.New`)
- [队列](/go/docs/0.x/queues#faking-the-queue) (`queuetest.New`)
- [Slack](/go/docs/0.x/slack#testing) (`slacktest.New`)
- [短信](/go/docs/0.x/sms#testing) (`smstest.New`)

少数模拟功能改变的是请求读取的内容，而不是它发送的内容。`laraveltest.FakeDisk("public")` 选项会用临时目录替换[存储磁盘](/go/docs/0.x/filesystem#testing)，而 `feature.Fake(client.Context(), features.NewAPI, true)` 会将一个[功能开关](/go/docs/0.x/feature-flags#testing)固定为某个值。

> [!NOTE]
> 每个应用只能持有一份每种类型的模拟对象，因此对同一个客户端第二次调用同一个包的 `New` 会导致测试失败。请保留第一次调用返回的模拟对象。

<a id="replacing-dependencies" name="replacing-dependencies"></a>
## 替换依赖

要测试与外部系统（例如支付提供商）通信的代码，请将应用使用的服务替换为不会离开当前进程的服务。你的处理器和任务通过 `services.From(ctx)` 获取其服务，该方法返回 `services.New` 为应用构建的服务。每个测试都会构建自己的应用，因此测试可以直接替换某个服务，事后也无需再换回。

如果该服务使用 Laravel 的 [HTTP 客户端](/go/docs/0.x/http-client#base-urls-and-reusable-clients)发送请求，请使用 `httpclienttest` 对其进行模拟，如[模拟（Fakes）](#fakes)所示。对于自行发起请求的客户端（例如服务商的 SDK），可以将其指向由测试启动的服务器。例如，假设你的 `billing.Client` 会向其 `BaseURL` 字段中的地址调用服务商。下面的测试使用标准库的 `httptest` 包启动了一个模拟服务商，并设置了 `services.From(client.Context())` 返回的服务的 `Billing` 字段：

```go
package feature_test

import (
	"io"
	"net/http"
	"net/http/httptest"
	"testing"

	"app/billing"
	"app/services"
	"app/tests"
)

func TestInvoicesAreListed(t *testing.T) {
	provider := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		io.WriteString(w, `[{"id": 1, "total": 4200}]`)
	}))
	t.Cleanup(provider.Close)

	billingClient := billing.NewClient("sk_test_key", "usd")
	billingClient.BaseURL = provider.URL

	client := tests.New(t)
	services.From(client.Context()).Billing = billingClient

	client.Get("/invoices").AssertOK().AssertSee("4200")
}
```

应用会在每次请求时读取其服务，因此下一次请求就会使用替换后的服务，而其他服务仍保持 `services.New` 构建时的原样。

当服务是一个接口时（例如用于查找地址坐标的 `Geocoder`），你的模拟实现可以是你自己定义的一个实现了该接口的小型类型。下面的模拟实现会返回固定坐标并记录每次查询的地址，从而使测试永远不会调用真实的地理编码服务：

```go
package feature_test

import (
	"context"
	"slices"
	"testing"

	"app/geo"
	"app/services"
	"app/tests"
)

type fakeGeocoder struct {
	addresses []string
}

func (g *fakeGeocoder) Locate(ctx context.Context, address string) (geo.Coordinates, error) {
	g.addresses = append(g.addresses, address)

	return geo.Coordinates{Latitude: 41.8781, Longitude: -87.6298}, nil
}

func TestStoresAreFoundNearTheAddress(t *testing.T) {
	client := tests.New(t)
	geocoder := &fakeGeocoder{}
	services.From(client.Context()).Geocoder = geocoder

	client.Get("/stores?address=Chicago").AssertOK()

	if !slices.Equal(geocoder.addresses, []string{"Chicago"}) {
		t.Errorf("geocoded %v, want [Chicago]", geocoder.addresses)
	}
}
```

> [!WARNING]
> 请在使用该服务的第一次请求之前替换它，并且不要在请求正在运行时修改它。

<a id="time-travel" name="time-travel"></a>
## 时间旅行

要测试稍后才会发生的情况（例如邀请过期），请向前推进应用的时间，而不是实际等待。例如，假设你的邀请链接有效期为一天：

```go
package feature_test

import (
	"testing"
	"time"

	"app/tests"
)

func TestInvitationsExpireAfterADay(t *testing.T) {
	client := tests.New(t)

	type invitationResponse struct {
		Link string `json:"link"`
	}
	invitation := client.PostJSON("/invitations", nil).AssertCreated().JSON[invitationResponse]()

	client.Travel(25 * time.Hour)

	client.Get(invitation.Link).AssertForbidden()
}
```

`Travel` 会将时间向前推进一个 `time.Duration`。推进之后，应用的时间会保持静止，直到你调用 `TravelBack`。每个方法都会返回客户端，因此你可以在其后链式调用请求。你还可以调用以下方法：

- `TravelTo(t)` 跳转到指定的 `time.Time`。如果需要推进一个月或一年，请将其加到当前时间上，例如 `client.TravelTo(client.Now().AddDate(0, 1, 0))`。
- `Now()` 返回应用的当前时间，用于构建应用会与自身时间进行比较的时间，例如计划在两小时后发布的文章：`client.Now().Add(2 * time.Hour)`。
- `Freeze()` 将时间冻结在当前时刻。
- `FreezeSecond()` 将时间冻结在当前秒的起始时刻，使测试中比较的时间与数据库按秒存储的时间精确匹配。
- `TravelBack()` 返回到当前真实时间。

Laravel 会在所有检查时间的地方读取被移动后的时间，例如会话、缓存值、[签名 URL](/go/docs/0.x/urls#signed-urls)、[限流](/go/docs/0.x/rate-limiting)、延迟任务以及模型时间戳。每个测试的应用都有自己独立的时钟，因此并行运行的测试不会互相改变时间。在你自己的代码中，请使用 [`date.Now(ctx)`](/go/docs/0.x/time#the-current-time) 而不是 `time.Now()` 来读取时间，这样测试才能移动它。

<a id="calling-your-code-directly" name="calling-your-code-directly"></a>
## 直接调用你的代码

有些代码直接调用比通过请求来测试更容易，例如监听器、模型钩子或对文章进行排序的函数。像调用任何 Go 函数一样调用它即可，在需要传入上下文（Context）的地方传入 `client.Context()`。该上下文携带了客户端的应用，因此你的代码会访问与客户端请求相同的配置、服务和模拟对象，并且其查询会在客户端的事务中运行。

例如，假设你的应用有一个 `digest` 包，其中包含一个返回用户获赞最多文章的函数：

```go
package digest

import (
	"context"

	"go.laravel.com/model"

	"app/models"
)

func PopularPosts(ctx context.Context, user models.User) ([]models.Post, error) {
	return model.Query[models.Post]().WhereEq("user_id", user.ID).OrderByDesc("votes").Limit(5).Get(ctx)
}
```

下面的测试创建了两篇文章，然后使用客户端的上下文调用该函数：

```go
package feature_test

import (
	"testing"

	"app/database/factories"
	"app/digest"
	"app/models"
	"app/tests"
)

func TestPopularPostsStartWithTheMostVoted(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)
	client.Create(factories.Post.For("user", user), func(p *models.Post) { p.Votes = 10 })
	popular := client.Create(factories.Post.For("user", user), func(p *models.Post) { p.Votes = 150 })

	posts, err := digest.PopularPosts(client.Context(), user)
	if err != nil {
		t.Fatal(err)
	}

	if len(posts) != 2 || posts[0].ID != popular.ID {
		t.Errorf("got %v, want the post with 150 votes first", posts)
	}
}
```

对于使用 `auth.User` 读取已登录用户的代码，请从模拟该用户身份的客户端中获取上下文：`client.ActingAs(&user).Context()`。要像工作进程那样通过中间件运行一次队列任务的尝试，请使用 `client.Attempt`，队列指南中关于[测试任务](/go/docs/0.x/queues#testing-a-job)的章节对此进行了介绍。

> [!NOTE]
> 请传入 `client.Context()`，而不是 `t.Context()` 或 `context.Background()`。后两者不携带应用实例，因此 Laravel 的函数会触发 panic 并提示你应当传入哪个上下文。

<a id="testing-console-commands" name="testing-console-commands"></a>
## 测试控制台命令

要在测试中运行[控制台命令](/go/docs/0.x/console)，请调用客户端的 `Command`，并传入你在 `laravel` 之后输入的命令行参数。该命令会在客户端的应用和事务中运行，Laravel 会捕获其输出和退出状态供你检查：

```go
func TestStaleDraftsArePruned(t *testing.T) {
	client := tests.New(t)

	client.Command("posts:prune --days=30").
		AssertSuccessful().
		AssertErrorOutputContains("Deleted 2 drafts.")
}
```

`Line` 和 `Table` 的结果会输出到标准输出，因此请使用 `AssertOutputContains` 检查它们。`Info`、`Success`、`Warn` 和 `Error` 的消息以及 `Run` 返回的错误会输出到标准错误，因此请使用 `AssertErrorOutputContains` 检查它们。你还可以使用 `AssertOutputMissing`、`AssertErrorOutputMissing` 和 `AssertNoOutput` 检查输出是否不存在。

要回答命令的提示，请按命令提问的顺序为每个提示传入一个 `laraveltest.Answer`：

```go
client.Command("user:create",
	laraveltest.Answer("What is the user's name?", "Taylor"),
	laraveltest.Answer("Create the user?", "yes"),
).AssertSuccessful()
```

要了解更多信息，请参阅控制台指南中关于[测试命令](/go/docs/0.x/console#testing-commands)的章节。
