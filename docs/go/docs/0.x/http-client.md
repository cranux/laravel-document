# HTTP 客户端

- [简介](#introduction)
- [发送请求](#making-requests)
    - [响应](#responses)
    - [请求数据](#request-data)
    - [附加文件](#attaching-files)
    - [请求头](#headers)
    - [身份验证](#authentication)
    - [基础 URL 与可复用客户端](#base-urls-and-reusable-clients)
    - [URL 参数](#url-parameters)
    - [超时](#timeouts)
    - [重试](#retries)
    - [错误处理](#error-handling)
- [并发请求](#concurrent-requests)
- [流式响应](#streaming-responses)
    - [服务器发送事件](#server-sent-events)
- [配置客户端](#configuring-the-client)
    - [传输选项](#transport-options)
    - [专用客户端](#dedicated-clients)
- [日志记录](#logging)
- [测试](#testing)
    - [模拟响应](#faking-responses)
    - [响应序列](#response-sequences)
    - [模拟回调](#fake-callbacks)
    - [模拟流式响应](#faking-streamed-responses)
    - [检查请求](#inspecting-requests)
    - [未模拟请求](#stray-requests)

<a id="introduction" name="introduction"></a>
## 简介

大多数应用程序都会调用其他服务的 API。例如，你可能需要获取用户的 GitHub 个人资料、通过支付服务商扣款，或者向客户的 Webhook 发送 POST 请求。Laravel 的 HTTP 客户端会为每个请求设置超时时间、按你的要求重试请求，并将失败转化为可通过 `web.Fail` 返回的错误。在测试中，你可以模拟每一个响应，使测试套件完全无需访问网络。

该客户端位于 `httpclient` 包中，基于 `net/http` 构建。

<a id="making-requests" name="making-requests"></a>
## 发送请求

要发送请求，可以传入上下文（Context）和 URL 并调用 `Get`、`Post`、`Put`、`Patch`、`Delete` 或 `Head`。例如，以下处理器会获取一个 GitHub 个人资料：

```go
package profiles

import (
	"go.laravel.com/httpclient"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	res, err := httpclient.Get(r, "https://api.github.com/users/taylorotwell")
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(res.Text())
}
```

发送请求时会读取完整的响应体。无论响应状态码是什么，你都会收到响应，因此 `404` 或 `500` 并不算作错误。只有当请求无法发送或始终未收到响应时，返回的错误才非 nil。若要将失败的状态码视为错误，请参阅[错误处理](#error-handling)部分。对于任何其他 HTTP 方法，请使用 `Send(ctx, method, url)`。

你可以从处理器、控制台命令、队列任务和监听器中发送请求。上下文（Context）中携带了你应用程序的客户端，因此你的[配置](#configuring-the-client)以及测试中的[模拟](#testing)都会应用于每一个请求。处理器传入 `r`，而任务、监听器或命令则传入其接收到的 `ctx`。当你自己在 goroutine 中运行任务时，请使用 [`task.Run`](/go/docs/0.x/tasks#running-work-concurrently)，并使用它提供给你的 `ctx` 来发送每个请求。

<a id="responses" name="responses"></a>
### 响应

`*httpclient.Response` 将响应的 `Status`、`Header`、`Body` 和最终 `URL` 作为字段保存。它还提供了以下用于检查响应的方法：

| 方法 | 返回值 |
| --- | --- |
| `Successful()` | 状态码是否为 2xx |
| `Redirect()` | 状态码是否为 3xx |
| `Failed()` | 状态码是否为 4xx 或 5xx |
| `ClientError()`, `ServerError()` | 状态码是否为 4xx 或 5xx |
| `Text()` | 字符串形式的响应体 |
| `JSON[T]()` | 解码后的值；当响应体不是符合 `T` 的 JSON 时返回错误 |
| `EnsureSuccessful()` | 当状态码不是 2xx 时返回 `*StatusError` |

要读取 JSON 响应体，请将其解码到你自己的结构体中。请为结构体的字段添加 `json` 标签，因为 Laravel 使用 `encoding/json/v2` 解码 JSON，它会进行精确的名称匹配。当你只需要一两个字段时，也可以解码到 `map[string]any` 中：

```go
type GitHubUser struct {
	Login string `json:"login"`
	Name  string `json:"name"`
}

user, err := res.JSON[GitHubUser]()
if err != nil {
	return web.Fail(err)
}

raw, err := res.JSON[map[string]any]()
if err != nil {
	return web.Fail(err)
}

name := raw["name"]
```

当你期望收到 2xx JSON 响应且不需要自己检查响应头或状态码时，可以调用 `GetJSON`、`PostJSON`、`PutJSON`、`PatchJSON` 或 `DeleteJSON`。在非 2xx 状态码下，每个方法都会以 `*StatusError` 失败，并将响应体解码为目标类型：

```go
user, err := httpclient.Token(token).
	GetJSON[GitHubUser](r, "https://api.github.com/user")
```

<a id="request-data" name="request-data"></a>
### 请求数据

大多数 API 都接收 JSON。要发送 JSON 请求体，请使用 `JSON`，它接受任何可由 `encoding/json/v2` 编码的值：

```go
res, err := httpclient.JSON(map[string]string{"name": "Steve", "role": "Network Administrator"}).
	Post(r, "https://example.com/users")
```

要添加查询参数，可以链式调用 `QueryParam` 来添加单个参数，或者向 `Query` 传入一个 `url.Values`。每次调用都会将其参数追加到 URL 中已有参数之后：

```go
res, err := httpclient.QueryParam("name", "Taylor").
	QueryParam("page", "2").
	Get(r, "https://example.com/users")
```

要发送表单而不是 JSON，请使用 `Form`。对于任意内容类型的原始请求体，请使用 `Body`。若要从磁盘发送文件而不将整个文件读入内存，请使用 `BodyFile`，它会基于你应用程序的基础路径解析相对路径：

```go
res, err := httpclient.Form(url.Values{"name": {"Sara"}, "role": {"Privacy Consultant"}}).
	Post(r, "https://example.com/users")

res, err = httpclient.Body([]byte("Remember the milk."), "text/plain").
	Put(r, "https://example.com/notes/1")

res, err = httpclient.BodyFile("storage/app/backup.zip", "application/zip").
	Put(r, "https://example.com/backups/latest")
```

<a id="attaching-files" name="attaching-files"></a>
### 附加文件

有些 API 需要接收文件，例如要存储的报告或要处理的图片。要以 multipart 表单形式上传文件，请向 `Attach` 传入表单字段名和 `httpclient.Attachment`。客户端会将所有 `Form` 字段与文件一起发送：

```go
res, err := httpclient.Attach("report", httpclient.AttachFile("storage/app/reports/q3.pdf")).
	Form(url.Values{"quarter": {"Q3"}}).
	Post(r, "https://example.com/reports")
```

`httpclient.AttachFile` 会从磁盘流式读取文件，并基于应用程序的基础路径解析相对路径。`httpclient.AttachData(data, "avatar.png")` 则使用你指定的文件名发送内存中已有的字节数据。客户端会根据文件名推测每个文件的内容类型。若要发送不同的文件名或内容类型，请使用 `As` 和 `WithMime`：

```go
httpclient.AttachFile("storage/app/exports/1234.tmp").As("export.csv").WithMime("text/csv")
```

要转发用户上传的文件，请附加该上传对象的 `Attachment()`。该附件会保留用户提供的文件名以及文件字节所反映的内容类型。例如，以下处理器会将上传的照片转发到存储服务：

```go
type PhotoForm struct {
	Photo *web.Upload `json:"photo"`
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[PhotoForm]()
	if err != nil {
		return web.Fail(err)
	}

	_, err := httpclient.EnsureSuccessful().
		Attach("photo", form.Photo.Attachment()).
		Post(r, "https://storage.example.com/photos")
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

请在处理器内部直接转发上传的文件，而不要在队列任务或 `r.Background` 中转发，因为一旦响应发送完毕，Laravel 就会[删除上传文件](/go/docs/0.x/requests#keeping-uploaded-files)。

<a id="headers" name="headers"></a>
### 请求头

许多 API 都需要自定义的请求头，例如租户标识或幂等键。要添加单个请求头，请使用 `Header`；要一次添加多个，请使用 `Headers`。每个请求头都会替换掉此前同名的请求头：

```go
res, err := httpclient.Headers(map[string]string{"X-Tenant": "acme", "X-Locale": "en"}).
	Header("Idempotency-Key", "user-1234").
	JSON(map[string]string{"name": "Taylor"}).
	Post(r, "https://example.com/users")
```

要指定期望返回的内容类型，请使用 `Accept`，如果是 JSON 则可使用 `AcceptJSON`：

```go
res, err := httpclient.AcceptJSON().Get(r, "https://example.com/users")

res, err = httpclient.Accept("text/csv").Get(r, "https://example.com/reports/monthly")
```

<a id="authentication" name="authentication"></a>
### 身份验证

大多数 API 都要求在每次请求中附带密钥或令牌。要在 `Authorization` 请求头中发送 Bearer 令牌（`Authorization: Bearer <token>`），请使用 `Token`：

```go
res, err := httpclient.Token("your-token").Get(r, "https://api.github.com/user")
```

如果某个 API 改用 HTTP 基本认证（Basic Authentication），请将用户名和密码传给 `BasicAuth`：

```go
res, err := httpclient.BasicAuth("taylor@laravel.com", "secret").Get(r, "https://example.com/user")
```

对于期望在自定义请求头中接收密钥的 API，请使用 `Header` 发送该请求头：

```go
res, err := httpclient.Header("X-Api-Key", "your-api-key").Get(r, "https://api.example.com/events")
```

在生产应用程序中，请勿将密钥和令牌写在源代码中。应在 `services.New` 中从[你自己的配置项](/go/docs/0.x/configuration#your-own-settings)读取每一项，并将其保存在你应用程序的服务上：

```go
// services/services.go
type Services struct {
	GitHubToken string
}

func New(env *config.Env, app *laravel.App) Services {
	return Services{GitHubToken: env.String("GITHUB_TOKEN", "")}
}
```

然后，处理器可以通过 [`services.From(r)`](/go/docs/0.x/handlers#handlers-with-dependencies) 读取该令牌：

```go
package profiles

import (
	"go.laravel.com/httpclient"
	"go.laravel.com/web"

	"app/services"
)

func Show(r *web.Request) *web.Response {
	res, err := httpclient.Token(services.From(r).GitHubToken).Get(r, "https://api.github.com/user")
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(res.Text())
}
```

<a id="base-urls-and-reusable-clients" name="base-urls-and-reusable-clients"></a>
### 基础 URL 与可复用客户端

当你在多个地方调用同一个 API 时，只需配置一次客户端即可。每个选项都会返回一个新的客户端，并保持原客户端不变，因此配置好的客户端就如同一个模板，发送给该 API 的每个请求都可以此为基础。客户端可以安全地在多个 goroutine 之间共享，因此你可以在[服务](/go/docs/0.x/services)中一次性构建好它，并设置其基础 URL、令牌和错误处理：

```go
// services/services.go
type Services struct {
	GitHub *httpclient.Client
}

func New(env *config.Env, app *laravel.App) Services {
	return Services{
		GitHub: httpclient.BaseURL("https://api.github.com").
			Token(env.String("GITHUB_TOKEN", "")).
			AcceptJSON().
			EnsureSuccessful(),
	}
}
```

请从 `httpclient` 包的函数（例如此处的 `BaseURL`）开始创建模板，而不要使用 `httpclient.New`。这样模板发出的请求才会通过你发送请求时所附带上下文（Context）中的应用程序客户端，从而让你的[测试](#testing)依然能够模拟这些请求。

在处理器中，使用模板并传入相对 URL 发送请求，客户端会基于基础 URL 对其进行解析：

```go
func Dashboard(r *web.Request) *web.Response {
	github := services.From(r).GitHub

	user, err := github.Get(r, "/user")
	if err != nil {
		return web.Fail(err)
	}

	repos, err := github.Query(url.Values{"per_page": {"100"}}).Get(r, "/user/repos")
	if err != nil {
		return web.Fail(err)
	}

	// ...
}
```

<a id="url-parameters" name="url-parameters"></a>
### URL 参数

不要使用 `fmt.Sprintf` 根据用户输入拼接 URL，因为诸如 `../admin` 这样的值会改变你要请求的路径。相反，请在 URL 中编写 `{name}` 占位符，并向 `URLParameters` 依次传入每个占位符的名称及其值。客户端会将每个值编码为单个路径段：

```go
res, err := httpclient.URLParameters("owner", "laravel", "repo", "framework").
	Get(r, "https://api.github.com/repos/{owner}/{repo}")
```

若要不经编码直接插入一个值（例如完整的基础 URL），请写成 `{+name}`。例如，`{+api}/users` 配合 `"api", "https://api.example.com/v2"` 将会请求 `https://api.example.com/v2/users`。

<a id="timeouts" name="timeouts"></a>
### 超时

响应缓慢的服务不应让你的用户无休止地等待。默认情况下，一个请求最多等待 30 秒以获取完整响应，并在建立连接时最多等待 10 秒。要更改单个请求的超时限制，请使用 `Timeout`：

```go
res, err := httpclient.Timeout(3*time.Second).Get(r, "https://example.com")
```

超时的请求会返回一个 `*httpclient.ConnectionError`，其 `Timeout()` 方法会返回 `true`。要更改请求等待连接的时间，请使用 `ConnectTimeout`。当请求的上下文（Context）结束时（例如访客离开页面时），请求也会随之停止。要更改所有请求的默认设置，请参阅[配置客户端](#configuring-the-client)。

<a id="retries" name="retries"></a>
### 重试

服务有时会出现短暂故障（例如部署期间或高负载情况下），而一秒后相同的请求就会成功。要在无法连接或收到非 2xx 状态码时重试请求，请使用 `Retry`。向 `Retry` 传入尝试次数以及每次重试之间的等待时间。如果传入多个等待时间，客户端会依次使用它们，随后重复使用最后一个等待时间：

```go
res, err := httpclient.JSON(map[string]string{"event": "order.shipped"}).
	Retry(3, 100*time.Millisecond).
	Post(r, "https://example.com/webhooks")

res, err = httpclient.Retry(
	5,
	100*time.Millisecond,
	200*time.Millisecond,
	400*time.Millisecond,
	800*time.Millisecond,
).Get(r, "https://example.com")
```

当所有尝试都失败时，请求会返回最后一次尝试的错误。

被限流或过载的服务通常会告知何时可以再次请求。当 `429` 或 `503` 响应包含 `Retry-After` 响应头（以秒数或日期形式表示）时，只要该等待时间在请求的[超时时间](#timeouts)或 `TotalTimeout` 范围内，客户端就会在下次尝试前至少等待那么长时间。否则，客户端会停止重试并返回该响应的错误，以便你自行处理或稍后再试。

每次尝试都有各自独立的[超时时间](#timeouts)，因此多次重试可能会让页面等待的时间远远超出你的预期。要将多次尝试及其中间的等待时间作为一个整体加以限制，请使用 `TotalTimeout`：

```go
res, err := httpclient.Timeout(2*time.Second).
	Retry(5, 200*time.Millisecond, 400*time.Millisecond, 800*time.Millisecond).
	TotalTimeout(5*time.Second).
	Get(r, "https://api.github.com/users/taylorotwell")
```

当 `TotalTimeout` 为 5 秒时，如果还剩 3 秒，即使单次尝试最多耗时 2 秒，客户端也会遵守 3 秒的 `Retry-After`。而 24 小时的 `Retry-After` 则会立即返回错误。

若只想对部分失败进行重试，请使用 `RetryWhen`。其回调函数接收失败尝试的错误以及从 1 开始计数的尝试次数。例如，以下请求仅在无法连接时重试：

```go
res, err := httpclient.Retry(3, 100*time.Millisecond).
	RetryWhen(func(err error, attempt int) bool {
		_, unreachable := errors.AsType[*httpclient.ConnectionError](err)

		return unreachable
	}).
	Get(r, "https://example.com")
```

> [!WARNING]
> 重试会再次发送相同的请求。请仅对可安全重复执行的请求进行重试，例如读取操作或带有幂等键的支付请求。
<a id="error-handling" name="error-handling"></a>
### 错误处理

4xx 或 5xx 响应本身并不是错误。但通常情况下，没有成功的响应你的代码就无法继续执行。若要将失败的状态码视为错误，可以在客户端上调用 `EnsureSuccessful`。这样在发送请求时，任何 2xx 以外的状态码都会返回一个 `*httpclient.StatusError`：

```go
res, err := httpclient.EnsureSuccessful().Get(r, "https://api.github.com/users/taylorotwell")
```

你也可以在已经检查过的响应上调用 `res.EnsureSuccessful()`。客户端会返回以下错误：

| 错误 | 触发时机 |
| --- | --- |
| `*httpclient.ConnectionError` | 未收到响应，因为无法连接到主机、TLS 失败或请求超时 |
| `*httpclient.StatusError` | 使用了 `EnsureSuccessful` 或 `Retry` 时，状态码不在 2xx 范围内。其 `Response` 字段保存了该响应 |
| `*httpclient.DecodeError` | `JSON` 无法将响应体解码为你提供的值 |
| 任何其他错误 | 无法发送请求，例如 URL 或请求头无效 |

要处理特定的失败情况（例如超时或用户不存在），可以使用 `errors.As` 来匹配错误：

```go
res, err := httpclient.EnsureSuccessful().Get(r, "https://api.github.com/users/taylorotwell")

var failed *httpclient.ConnectionError
var status *httpclient.StatusError
switch {
case errors.As(err, &failed) && failed.Timeout():
	// ...
case errors.As(err, &status) && status.Response.Status == http.StatusNotFound:
	// ...
case err != nil:
	return web.Fail(err)
}
```

当处理器返回 `web.Fail(err)` 时，Laravel 会[报告](/go/docs/0.x/errors)该错误并响应 `500`。错误报告中会标明 URL 并显示响应体的开头部分：

```text
httpclient: the request to https://api.example.com/users returned 404 Not Found: {"message":"Not found"}
```

<a id="concurrent-requests" name="concurrent-requests"></a>
## 并发请求

有时你需要获取多个彼此不依赖的响应，例如仓库信息及其最新版本。按顺序依次发送请求会让用户逐个等待。相反，你可以为每个请求传递一个函数给 [`task.Run`](/go/docs/0.x/tasks#running-work-concurrently)，它会同时运行这些函数，并在所有函数都返回后返回。每个函数都使用它接收到的 `ctx` 来发送请求：

```go
package releases

import (
	"context"

	"go.laravel.com/httpclient"
	"go.laravel.com/task"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	var repo, release *httpclient.Response
	err := task.Run(r,
		func(ctx context.Context) (err error) {
			repo, err = httpclient.EnsureSuccessful().
				Get(ctx, "https://api.github.com/repos/laravel/framework")
			return err
		},
		func(ctx context.Context) (err error) {
			release, err = httpclient.EnsureSuccessful().
				Get(ctx, "https://api.github.com/repos/laravel/framework/releases/latest")
			return err
		},
	)
	if err != nil {
		return web.Fail(err)
	}

	// ...
}
```

当其中一个请求失败时，`task.Run` 会终止另一个函数的上下文（Context），使仍在等待的请求提前停止，然后 `task.Run` 返回失败请求的错误。

当你发送大量请求时，你可能希望限制同时运行的请求数量，以免打垮 API。[`task.Map`](/go/docs/0.x/tasks#limiting-how-many-run-at-once) 会为每个条目调用一次函数，同时运行的数目最多不超过你指定的数量，并按条目的顺序返回结果：

```go
orgs := []string{"laravel", "golang", "kubernetes"}
responses, err := task.Map(
	r,
	orgs,
	5,
	func(ctx context.Context, org string) (*httpclient.Response, error) {
		return httpclient.URLParameters("org", org).Get(ctx, "https://api.github.com/orgs/{org}")
	},
)
if err != nil {
	return web.Fail(err)
}
```

<a id="streaming-responses" name="streaming-responses"></a>
## 流式响应

发送普通请求会将整个响应体读入内存。对于大文件下载或分块返回结果的 API（例如流式输出回复的 AI 模型），请改用 `Stream`。`Stream` 接收 HTTP 方法和 URL，并在响应头到达后立即返回标准的 `*http.Response`，以便你在数据到达时逐步读取响应体。读取完成后请关闭响应体。

例如，下面这个处理器将一个大型导出文件写入你的 [`local` 磁盘](/go/docs/0.x/filesystem#streaming-large-files)，而无需将整个导出内容保存在内存中：

```go
res, err := httpclient.EnsureSuccessful().
	Stream(r, http.MethodGet, "https://example.com/exports/orders.csv")
if err != nil {
	return web.Fail(err)
}
defer res.Body.Close()

if err := storage.Use("local").WriteStream(r, "exports/orders.csv", res.Body); err != nil {
	return web.Fail(err)
}
```

当你使用流式传输时，[超时时间](#timeouts)限制的是每次等待更多响应体数据的时间，而不是整个响应体的总时间，因此持续发送数据的长流永远不会超时。如果流停止发送数据，其下一次读取将失败并返回 `*httpclient.ConnectionError`。

<a id="server-sent-events" name="server-sent-events"></a>
### 服务器发送事件

许多 AI 和实时 API 会以[服务器发送事件](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)的形式流式返回回复，从而让聊天页面可以在模型生成每个词时实时显示。`httpclient.Events` 从响应体中读取事件，并在每个事件完整到达后提供给你。每个事件都包含其 `Data`，并且其 `JSON` 方法可以对该数据进行解码。

例如，下面这个处理器向 OpenAI 请求一首俳句，并将回复的每一段作为它自己的[事件流](/go/docs/0.x/responses#event-streams)传递给浏览器。处理器在事件发送之前就已经返回，因此它传给 `web.StreamEvents` 的函数会在回复完成后关闭 OpenAI 的响应体：

```go
package chat

import (
	"net/http"

	"go.laravel.com/httpclient"
	"go.laravel.com/web"

	"app/services"
)

type completionChunk struct {
	Choices []struct {
		Delta struct {
			Content string `json:"content"`
		} `json:"delta"`
	} `json:"choices"`
}

func Show(r *web.Request) *web.Response {
	res, err := httpclient.Token(services.From(r).OpenAIKey).
		JSON(map[string]any{
			"model":    "gpt-6.2-sol",
			"stream":   true,
			"messages": []map[string]string{{"role": "user", "content": "Write a haiku about Go."}},
		}).
		EnsureSuccessful().
		Stream(r, http.MethodPost, "https://api.openai.com/v1/chat/completions")
	if err != nil {
		return web.Fail(err)
	}

	return web.StreamEvents(func(send func(web.Event) error) error {
		defer res.Body.Close()

		for event, err := range httpclient.Events(res.Body) {
			if err != nil {
				return err
			}
			if event.Data == "[DONE]" {
				return nil
			}

			chunk, err := event.JSON[completionChunk]()
			if err != nil || len(chunk.Choices) == 0 {
				continue
			}

			if err := send(web.Event{Data: chunk.Choices[0].Delta.Content}); err != nil {
				return err
			}
		}

		return nil
	})
}
```

<a id="configuring-the-client" name="configuring-the-client"></a>
## 配置客户端

你的应用发送的每一个请求，无论是从 `httpclient.Get` 发起还是从你的服务中的模板发起，都会经过你应用的客户端。共享同一个客户端可以让整个应用的请求复用连接、默认超时设置以及钩子。客户端从以下默认值开始配置，这些默认值对大多数应用来说已经足够：

| 设置 | 默认值 |
| --- | --- |
| 超时时间 | 30 秒 |
| 连接超时时间 | 10 秒 |
| 重定向 | 最多 10 次 |
| `User-Agent` | `Laravel-Go/` 加上框架版本号 |

要为所有请求更改这些设置，请在 `bootstrap/app.go` 的 `laravel.Options` 中设置 `HTTP`。你的函数会接收 Laravel 的客户端，并返回你的应用所使用的客户端：

```go
HTTP: func(client *httpclient.Client) *httpclient.Client {
	return client.
		Timeout(10 * time.Second).
		ConnectTimeout(5 * time.Second).
		UserAgent("Acme/1.0").
		BeforeSending(func(req *http.Request) error {
			req.Header.Set("X-Tenant", "acme")

			return nil
		}).
		AfterResponse(func(res *httpclient.Response) {
			slog.Debug("API response", "status", res.Status)
		})
},
```

请基于你接收到的客户端来构建返回的客户端，而不要使用 `httpclient.New`，这样你的测试才能继续伪造其请求。

钩子允许你检查或修改经过客户端的每一个请求和响应。`BeforeSending` 钩子会在每次尝试发送之前按你添加的顺序运行，如果某个钩子返回错误，请求就会失败。`AfterResponse` 钩子会看到每一个返回的响应，包括每次重试的响应以及测试中伪造的响应。如果钩子需要对请求体进行签名，请使用 `req.GetBody` 读取请求体，这样请求在发送时仍保有其请求体。

如果某个 `BeforeSending` 钩子只应应用于特定的 API（例如添加凭据的钩子），请在修改请求之前先检查请求的 URL：

```go
client.BeforeSending(func(req *http.Request) error {
	if req.URL.Host == "api.example.com" {
		req.Header.Set("Authorization", "Bearer secret")
	}

	return nil
})
```

<a id="transport-options" name="transport-options"></a>
### 传输选项

当某个 API 需要特殊的连接选项（例如代理、私有证书颁发机构或客户端证书）时，请将包含这些选项的自定义 `*http.Transport` 传给 `Transport`。`Transport` 也可以接收任何包装了另一个传输器的 `http.RoundTripper`，例如用于记录指标的传输器。要更改客户端跟随重定向的方式，请为 `CheckRedirect` 提供一个策略，其工作方式与 `http.Client` 的 `CheckRedirect` 字段相同。如果不跟随任何重定向，请返回 `http.ErrUseLastResponse`：

```go
transport := http.DefaultTransport.(*http.Transport).Clone()
transport.TLSClientConfig = &tls.Config{RootCAs: pool}

api := httpclient.Transport(transport).CheckRedirect(func(*http.Request, []*http.Request) error {
	return http.ErrUseLastResponse
})
```

拥有独立传输器的客户端会维护自己的连接池，与你应用中的其他请求相互隔离。

<a id="dedicated-clients" name="dedicated-clients"></a>
### 专用客户端

有时，单个第三方集成需要自己的 `User-Agent`、更长的超时时间、私有证书，或者你不希望应用到所有请求上的重定向策略。在这些情况下，可以通过 `httpclient` 包中的函数构建一个专用客户端，并使用它来发送该集成的请求。

由于拥有独立传输器的客户端会维护自己的连接，因此不要在每个处理器内部构建它。相反，请在你的[服务](/go/docs/0.x/services)中构建一次，并在需要的地方读取它：

```go
// services/services.go
type Services struct {
	Reports *httpclient.Client
}

func New(env *config.Env, app *laravel.App) Services {
	return Services{
		Reports: httpclient.BaseURL("https://reports.example.com").
			Timeout(60 * time.Second).
			UserAgent("Acme Reports/1.0").
			EnsureSuccessful(),
	}
}
```

```go
func Monthly(r *web.Request) *web.Response {
	res, err := services.From(r).Reports.Get(r, "/monthly")
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(res.Text())
}
```

即使请求通过专用客户端发送，你的[测试](#testing)仍然可以伪造它们。

<a id="logging" name="logging"></a>
## 日志记录

每个请求都会记录一条 `debug` 日志，显示其请求方法、URL、状态码和 `duration_ms`，或者导致失败的错误。要查看这些日志行，请设置 `LOG_LEVEL=debug`。日志和错误消息中的 URL 会省略凭据以及通常包含 API 密钥的查询字符串。

当你[导出链路追踪](/go/docs/0.x/tracing#traces-across-services)时，每个请求及其重试会共同组成一个 span。每次尝试都会发送 W3C `traceparent` 请求头，以便你调用的服务可以加入该链路追踪。

<a id="testing" name="testing"></a>
## 测试

<a id="faking-responses" name="faking-responses"></a>
### 伪造响应

你的测试不应该等待外部服务或对真实银行卡扣款。`httpclienttest.New` 会在你测试的应用中安装一个伪造器。该伪造器无需访问网络即可响应你应用的请求，并记录每个请求供你断言。默认情况下，每个请求都会收到一个空的 `200` 响应：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/httpclienttest"

	"app/tests"
)

func TestShowsAGitHubProfile(t *testing.T) {
	client := tests.New(t)
	github := httpclienttest.New(client)

	client.Get("/profile").AssertOK()

	github.AssertSentCount(1)
}
```

每个测试的应用都会获得自己的伪造器，因此并行运行的测试绝不会共享同一个伪造器。一个应用只能使用一个伪造器，对同一个测试客户端第二次调用 `httpclienttest.New` 会导致测试失败，因此请为这单个伪造器配置测试所调用的每个 API 的匹配模式。该伪造器还会响应测试本身使用 `client.Context()` 发送的请求，例如通过调用任务的 `Handle` 发起的请求。

要伪造特定的 URL，请将 URL 模式传递给 `Respond`。模式可以匹配 URL 中的任意位置，且 `*` 匹配任意字符。每个请求都会获得第一个与之匹配的模式所对应的响应。`httpclienttest.Status`、`Text` 和 `JSON` 用于构造响应，而 `WithStatus`、`WithHeader` 和 `WithBody` 用于修改响应：

```go
github := httpclienttest.New(client).
	Respond("api.github.com/users/*", httpclienttest.JSON(map[string]string{
		"login": "taylorotwell",
		"name":  "Taylor Otwell",
	})).
	Respond("api.stripe.com/*", httpclienttest.JSON(map[string]string{
		"error": "card_declined",
	}).WithStatus(402)).
	Respond("example.com/health", httpclienttest.Status(503)).
	Respond("*", httpclienttest.Text("Hello World"))
```

要测试无法连接到主机时的情况，请使用 `httpclienttest.FailedConnection()`。匹配其模式的请求会失败并返回 `*httpclient.ConnectionError`：

```go
github := httpclienttest.New(client).Respond("api.github.com/*", httpclienttest.FailedConnection())
```

伪造的请求会像真实请求一样经过客户端的钩子和重试机制，但重试之间不会等待。

> [!NOTE]
> 伪造器仅响应通过 Laravel 的 HTTP 客户端发送的请求。它不会伪造自行发起请求的库（例如自带 `http.Client` 的 SDK）。要了解如何将此类库指向测试启动的服务器，请查阅测试指南中关于[替换依赖](/go/docs/0.x/testing#replacing-dependencies)的章节。

<a id="response-sequences" name="response-sequences"></a>
### 响应序列

为了测试重试代码，你可能需要让某个 URL 先失败几次，然后再成功。`httpclienttest.NewSequence` 会按顺序为每个请求返回下一个响应：

```go
github := httpclienttest.New(client).Respond("api.github.com/*", httpclienttest.NewSequence(
	httpclienttest.FailedConnection(),
	httpclienttest.Status(503),
	httpclienttest.JSON(map[string]string{"login": "taylorotwell"}),
))
```

一旦序列耗尽，后续请求就会失败并返回 `httpclient.ErrNotFaked`。如果希望序列耗尽后仍继续响应，请通过 `WhenEmpty` 为之后的每个请求指定响应。`WhenEmpty` 接收任意响应，例如普通响应、`FailedConnection()` 或 [`AnswerFunc`](#fake-callbacks)：

```go
httpclienttest.NewSequence(httpclienttest.Text("Hello World")).
	WhenEmpty(httpclienttest.JSON(map[string]string{"error": "not_found"}).WithStatus(404))
```

<a id="fake-callbacks" name="fake-callbacks"></a>
### 伪造回调

有时响应取决于请求本身，例如状态码取决于请求发送的令牌。此时可以使用 `httpclienttest.AnswerFunc`，其函数接收请求并返回任意响应：

```go
api := httpclienttest.New(client).Respond(
	"api.example.com/*",
	httpclienttest.AnswerFunc(func(req *httpclienttest.Request) httpclienttest.Answer {
		if req.HasHeader("Authorization", "Bearer secret") {
			return httpclienttest.Status(200)
		}

		return httpclienttest.Status(401)
	}),
)
```

该函数可以使用与断言相同的 [`Request` 字段和方法](#inspecting-requests)来检查请求的任意部分。

<a id="faking-streamed-responses" name="faking-streamed-responses"></a>
### 伪造流式响应

伪造器会像响应其他请求一样响应 `Stream`。要伪造服务器发送事件流，请为响应提供事件流格式的响应体。例如，下面这个测试伪造了[聊天处理器](#server-sent-events)所请求的 OpenAI 回复。该处理器将回复的每一段作为独立事件发送给浏览器，因此测试会检查每个事件的 `data:` 行：

```go
func TestChatRepliesStream(t *testing.T) {
	client := tests.New(t)
	httpclienttest.New(client).Respond("api.openai.com/*", httpclienttest.Text(
		"data: {\"choices\":[{\"delta\":{\"content\":\"Hel\"}}]}\n\n"+
			"data: {\"choices\":[{\"delta\":{\"content\":\"lo!\"}}]}\n\n"+
			"data: [DONE]\n\n",
	).WithHeader("Content-Type", "text/event-stream"))

	client.Get("/chat").AssertOK().AssertSee("data: Hel").AssertSee("data: lo!")
}
```
<a id="inspecting-requests" name="inspecting-requests"></a>
### 检查请求

模拟对象会记录你的应用程序发送的每一个请求，包括每次重试。`AssertSent` 接收一个函数，该函数会接收每个请求，当该函数对至少一个请求返回 `true` 时，断言通过：

```go
github.AssertSent(func(req *httpclienttest.Request) bool {
	return req.Method == http.MethodPost &&
		req.URL == "https://example.com/users" &&
		req.HasHeader("X-Tenant", "acme") &&
		req.Data()["name"] == "Taylor"
})

github.AssertNotSent(func(req *httpclienttest.Request) bool {
	return strings.Contains(req.URL, "/posts")
})
github.AssertSentCount(5)
github.AssertNothingSent()
```

无论是 `AssertSent` 函数还是[模拟回调](#fake-callbacks)，其中的 `*httpclienttest.Request` 都包含完整的请求信息：

| 字段或方法 | 说明 |
| --- | --- |
| `Method` | HTTP 方法，例如 `GET` |
| `URL` | 完整 URL，包含基础 URL 和查询字符串 |
| `Header` | 所有请求头，类型为 `http.Header` |
| `HasHeader(name, value)` | 是否发送了值完全匹配的该请求头 |
| `Body` | 原始请求体，类型为 `[]byte` |
| `Data()` | JSON 对象请求体或表单字段，类型为 `map[string]any` |
| `JSON[T]()` | 将 JSON 请求体解码为你自定义的类型 |
| `Files` | 附加到 multipart 表单的文件 |
| `HasFile(field, name)` | 是否在该表单字段下附加了具有该文件名的文件 |

例如，使用 `HasFile` 检查 multipart 上传：

```go
github.AssertSent(func(req *httpclienttest.Request) bool { return req.HasFile("report", "q3.pdf") })
```

对于其他检查，`Sent()` 会返回所有请求。`Recorded()` 则将每个请求与其模拟响应配对，对于未收到响应的请求，其对应值为 nil：

```go
recorded := github.Recorded()
if recorded[0].Response.Status != 500 {
	t.Errorf("the first request got %d", recorded[0].Response.Status)
}
```

<a id="stray-requests" name="stray-requests"></a>
### 意外请求

未被任何模式匹配的请求会收到一个空的 `200` 响应。为确保测试模拟了其预期的每一个请求，请调用 `PreventStrayRequests`。此后，未被任何模式匹配的请求都会因 `httpclient.ErrNotFaked` 而失败，且错误中会指明请求的方法和 URL：

```go
github := httpclienttest.New(client).
	Respond("api.github.com/*", httpclienttest.JSON(map[string]string{"login": "taylorotwell"})).
	PreventStrayRequests()
```

若要允许部分请求实际发送到网络（例如向测试所启动的服务器发送请求），可使用 `AllowStrayRequests` 放行它们的 URL 模式。这也是测试流在中途停滞或中断的方式：

```go
server := httptest.NewServer(handler)
t.Cleanup(server.Close)

github := httpclienttest.New(client).
	Respond("api.github.com/*", httpclienttest.JSON(map[string]string{"login": "taylorotwell"})).
	AllowStrayRequests(server.URL + "/*")
```
