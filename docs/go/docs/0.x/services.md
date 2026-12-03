# 服务

- [简介](#introduction)
- [构建服务](#building-your-services)
    - [依赖其他服务](#depending-on-other-services)
    - [接口与具体类型](#interfaces-and-concrete-types)
    - [可复用的 HTTP 客户端](#reusable-http-clients)
- [使用服务](#using-services)
    - [在处理器和中间件中使用](#in-handlers-and-middleware)
    - [在任务、命令和领域包中使用](#in-jobs-commands-and-domain-packages)
- [随着应用增长组织服务](#organizing-services-as-your-application-grows)
    - [哪些内容适合放在 `Services` 中](#what-belongs-on-services)
    - [避免循环导入](#avoiding-import-cycles)
- [共享状态与并发](#shared-state-and-concurrency)
- [使用服务进行测试](#testing-with-services)

<a id="introduction" name="introduction"></a>
## 简介

大多数应用都会依赖一些在启动时构建一次、并在众多处理器和任务之间共享的依赖项，例如支付提供商的客户端、搜索客户端或地理编码器。在每次请求时都重新构建客户端不仅会浪费连接，还会重复读取环境变量；而如果把每个依赖一路透传到路由文件、任务结构体和辅助函数中，则会让每个函数签名变得臃肿杂乱。

应用可以通过 `services/services.go` 中的 `services` 包来解决这个问题。它定义了一个用于保存应用共享依赖的 `Services` 结构体、一个在启动时从环境配置中构建这些依赖的 `New` 函数，以及一个从任意请求或[上下文（Context）](/go/docs/0.x/context)中读取这些依赖的 `From` 函数：

```go
// services/services.go
package services

import (
	"context"

	laravel "go.laravel.com"
	"go.laravel.com/config"
)

type Services struct{}

func New(env *config.Env, app *laravel.App) Services {
	return Services{}
}

func From(ctx context.Context) *Services {
	return laravel.ServicesOf[*Services](ctx)
}
```

在 `bootstrap/app.go` 中，`Services: laravel.BuildServices(services.New)` 会将你的构造函数注册到应用中。Laravel 会在构建完自身子系统（如数据库、缓存、队列和链路追踪）后调用一次 `services.New`，并将生成的 `*Services` 附加到应用实例上。由于你的服务实例挂载在应用上而非包级全局变量中，每个测试都会构建各自隔离的 `Services`，并且可以替换其中的字段，而不会影响并行运行的其他测试。

Laravel 的内置子系统（数据库、缓存、邮件发送器、存储磁盘和队列）已经通过各自的包（例如 `db.Table` 和 `mail.To`）附加到了上下文（Context）中。你只需将应用自己的客户端、SDK 和自定义设置添加到 `services.Services` 即可。

<a id="building-your-services" name="building-your-services"></a>
## 构建服务

当你的应用需要与 Stripe 等外部服务通信时，可以在一个独立的包（例如 `billing`）中编写客户端，并在 `services/services.go` 中装配它的实例。例如，下面这个 `billing` 包将你的支付提供商封装在一个 `Client` 类型之后：

```go
// billing/client.go
package billing

import (
	"context"
	"errors"
	"net/url"
	"strconv"

	"go.laravel.com/httpclient"
)

type Client struct {
	key      string
	currency string
}

func NewClient(key, currency string) *Client {
	return &Client{key: key, currency: currency}
}

func (c *Client) Charge(ctx context.Context, cents int64) error {
	if c.key == "" {
		return errors.New("billing: STRIPE_KEY is not set")
	}

	_, err := httpclient.Token(c.key).
		Form(url.Values{
			"amount":   {strconv.FormatInt(cents, 10)},
			"currency": {c.currency},
		}).
		EnsureSuccessful().
		Post(ctx, "https://api.stripe.com/v1/payment_intents")

	return err
}
```

接着，向 `Services` 添加一个 `Billing` 字段，并在 `services.New` 中构建该客户端。Laravel 会传入它自己用来读取配置的同一个 `*config.Env`，因此你的环境变量在本地会从 `.env` 读取，而在生产环境中则从进程环境变量读取：

```go
// services/services.go
package services

import (
	"context"

	laravel "go.laravel.com"
	"go.laravel.com/config"

	"app/billing"
)

type Services struct {
	Billing *billing.Client
}

func New(env *config.Env, app *laravel.App) Services {
	return Services{
		Billing: billing.NewClient(
			env.String("STRIPE_KEY", ""),
			env.String("BILLING_CURRENCY", "usd"),
		),
	}
}

func From(ctx context.Context) *Services {
	return laravel.ServicesOf[*Services](ctx)
}
```

如果某个环境变量包含无效的值（例如在 `env.Int` 期望数字的地方传入了文本），Laravel 会在启动时停止并列出问题。想了解更多关于从 `env` 读取带类型变量的内容，请参阅配置指南中的[自定义配置](/go/docs/0.x/configuration#your-own-settings)一节。

> [!NOTE]
> 在 `services.New` 中为 `STRIPE_KEY` 等密钥设置空字符串作为默认值，并在实际调用客户端但缺少密钥时返回错误。Laravel 会为每个控制台命令构建服务，因此如果在 `services.New` 阶段直接失败，会导致诸如 `laravel key:generate` 这类命令无法在尚未创建 `.env` 文件的新克隆仓库中运行。

<a id="depending-on-other-services" name="depending-on-other-services"></a>
### 依赖其他服务

当一个服务需要另一个服务时，请在 `services.New` 中先构建第一个依赖，再将其传入第二个服务的构造函数中。例如，如果你的 `billing.Client` 需要使用 `tax.Calculator` 在扣款前计算销售税，可以先构建 `taxCalculator`，然后将其传给 `billing.NewClient`：

```go
// services/services.go
func New(env *config.Env, app *laravel.App) Services {
	taxCalculator := tax.NewCalculator(env.String("TAX_API_KEY", ""))

	billingClient := billing.NewClient(
		env.String("STRIPE_KEY", ""),
		env.String("BILLING_CURRENCY", "usd"),
		taxCalculator,
	)

	return Services{
		Tax:     taxCalculator,
		Billing: billingClient,
	}
}
```

显式传递依赖可以让依赖关系图集中在一处、清晰可见，并让 Go 编译器在应用运行之前就捕获缺少参数的错误。

<a id="interfaces-and-concrete-types" name="interfaces-and-concrete-types"></a>
### 接口与具体类型

在 `Services` 上最初可以先使用具体指针类型，例如 `*billing.Client`。当你拥有多种实现，或者希望在测试中直接替换为一个轻量级的内存伪实现（Fake）而无需启动 HTTP 测试服务器时，再改用接口字段。

例如，`geo` 包可以同时定义一个精简的 `Geocoder` 接口和一个 Mapbox 实现：

```go
// geo/geocoder.go
package geo

import "context"

type Coordinates struct {
	Latitude  float64
	Longitude float64
}

type Geocoder interface {
	Locate(ctx context.Context, address string) (Coordinates, error)
}
```

在 `services/services.go` 中，将字段类型设为 `geo.Geocoder` 接口，并在 `New` 中装配生产环境实现：

```go
// services/services.go
type Services struct {
	Billing  *billing.Client
	Geocoder geo.Geocoder
}

func New(env *config.Env, app *laravel.App) Services {
	return Services{
		Billing: billing.NewClient(
			env.String("STRIPE_KEY", ""),
			env.String("BILLING_CURRENCY", "usd"),
		),
		Geocoder: geo.NewMapbox(env.String("MAPBOX_TOKEN", "")),
	}
}
```

<a id="reusable-http-clients" name="reusable-http-clients"></a>
### 可复用的 HTTP 客户端

当某项集成只需要配置基础 URL、Bearer 令牌和超时时间时，你无需专门编写自己的包装包。直接在 `Services` 上保存一个可复用的 `*httpclient.Client` 模板即可：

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

以 `httpclient.BaseURL` 作为模板起点时，请求会通过你传给 `Get` 或 `Post` 的上下文（Context）中的应⽤实例来路由，因此 `httpclienttest` 在测试中依然能够拦截这些请求。想了解更多，请参阅 HTTP 客户端指南中的[基础 URL 与可复用客户端](/go/docs/0.x/http-client#base-urls-and-reusable-clients)一节。

<a id="using-services" name="using-services"></a>
## 使用服务

<a id="in-handlers-and-middleware" name="in-handlers-and-middleware"></a>
### 在处理器和中间件中使用

在任意处理器或[中间件](/go/docs/0.x/middleware)中，将请求 `r` 传入 `services.From` 即可读取你的应用服务：

```go
// handlers/invoices/invoices.go
package invoices

import (
	"go.laravel.com/web"

	"app/services"
)

func Store(r *web.Request) *web.Response {
	if err := services.From(r).Billing.Charge(r, 2000); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

<a id="in-jobs-commands-and-domain-packages" name="in-jobs-commands-and-domain-packages"></a>
### 在任务、命令和领域包中使用

在处理器之外，函数接收的是 `ctx context.Context`，而不是 `*web.Request`。将该 `ctx` 传入 `services.From(ctx)`，代码便可在队列任务、事件监听器、控制台命令、定时任务或处理器中通用。例如，下面这个队列任务使用同一个 `Billing` 客户端对账单进行扣款：

```go
// jobs/charge_invoice.go
package jobs

import (
	"context"

	"app/services"
)

type ChargeInvoice struct {
	AmountCents int64
}

func (j ChargeInvoice) Handle(ctx context.Context) error {
	return services.From(ctx).Billing.Charge(ctx, j.AmountCents)
}
```

已安装的 Laravel 扩展包会单独注册它们自己的服务，并对外暴露各自的 `From` 辅助函数，例如 `inspire.From(r)`。想了解更多关于编写自带服务的扩展包的内容，请参阅扩展包开发指南中的[服务](/go/docs/0.x/packages#services)一节。

<a id="organizing-services-as-your-application-grows" name="organizing-services-as-your-application-grows"></a>
## 随着应用增长组织服务

在小型应用中，把一个小巧的配置结构体或简短的辅助函数文件放在 `services` 目录里完全没问题。随着应用不断增长，应当保持 `services` 包足够精简，让 `services/services.go` 专注于 `Services` 结构体、`New` 和 `From`，并将每个实际的集成或领域模块放进各自顶层包目录中：

```text
bootstrap/
    app.go              # Registers Services: laravel.BuildServices(services.New)
services/
    services.go         # Holds Services, New, and From
billing/
    client.go           # Stripe client and types
    middleware.go       # billing.Subscribed middleware
search/
    client.go           # Search index client
geo/
    geocoder.go         # Geocoder interface
    mapbox.go           # Mapbox implementation
orders/
    place.go            # Domain functions such as orders.Place(ctx, ...)
handlers/
    orders/             # HTTP handlers calling orders.Place(r, ...)
jobs/
    charge_invoice.go   # Queued jobs calling services.From(ctx) or orders
```

`services/` 目录下的所有文件都属于同一个 Go 包（`package services`）。如果把十个集成全放在同一个目录中，你会被迫给每个类型和辅助函数加上前缀（`StripeClient`、`StripeError`、`SearchClient`、`SearchError`），以避免命名冲突。把每个集成放入各自的包中能让名称保持简洁（`billing.Client`、`search.Client`、`geo.Geocoder`），并让每个包能够将相关代码放在一起，例如将 `billing.Subscribed` 中间件直接放在 `billing.Client` 旁边。

<a id="what-belongs-on-services" name="what-belongs-on-services"></a>
### 哪些内容适合放在 `Services` 中

当某个值需要启动时配置、外部 SDK 或连接池、可复用的 `httpclient.Client`，或者诸如带缓冲的指标写入器这类进程内共享状态时，适合为其向 `services.Services` 添加一个字段。

无状态的领域逻辑不需要结构体，也不需要放在 `Services` 的字段上。与其创建一个零字段的 `OrderService` 结构体并在 `services.New` 中注册，不如直接在 `orders` 等领域包中编写普通函数，并将 `ctx context.Context` 作为第一个参数。这些函数可以直接查询数据库、分发事件并调用 `services.From(ctx)`：

```go
// orders/place.go
package orders

import (
	"context"

	"go.laravel.com/model"

	"app/models"
	"app/services"
)

func Place(ctx context.Context, userID int64, totalCents int64) (models.Order, error) {
	if err := services.From(ctx).Billing.Charge(ctx, totalCents); err != nil {
		return models.Order{}, err
	}

	order := models.Order{
		UserID:     userID,
		TotalCents: totalCents,
	}
	if err := model.Create(ctx, &order); err != nil {
		return models.Order{}, err
	}

	return order, nil
}
```

作用域仅限于单次请求的值（例如当前登录用户或当前租户）也不应该放在 `Services` 上。请通过 `r.User`（或从 `ctx` 中通过 `auth.User`）读取用户，或者如[添加自定义值](/go/docs/0.x/context#adding-values-of-your-own)所述，将请求级的值附加到请求的上下文（Context）中。

<a id="avoiding-import-cycles" name="avoiding-import-cycles"></a>
### 避免循环导入

Go 禁止包之间的循环导入，因此应用的各个包应当遵循单向依赖流向：

```text
bootstrap -> handlers, jobs, commands -> orders -> services -> billing, search, geo
```

- `bootstrap` 导入你的路由、处理器、任务、命令以及 `services`。
- `handlers`、`jobs`、`commands`、`listeners` 以及诸如 `orders` 的领域包导入 `services`，以便调用 `services.From(ctx)`。
- `services` 导入 `billing`、`search` 和 `geo` 等集成包，以便 `services.New` 构建它们。

因为 `services` 导入了 `billing`，所以 `billing` 包绝对不能反向导入 `services`。如果 `billing` 需要另一个服务，请在 `billing.NewClient` 中将其作为参数接收，并像[依赖其他服务](#depending-on-other-services)中演示的那样从 `services.New` 传入。让集成包独立于 `services` 也有助于直接在单元测试中对它们进行测试。

<a id="shared-state-and-concurrency" name="shared-state-and-concurrency"></a>
## 共享状态与并发

每一个 HTTP 请求、队列任务、监听器和控制台命令都会共享 `services.New` 所构建的同一个 `*services.Services` 实例。因此，你存放在 `Services` 上的每个服务都必须能够安全地被多个 goroutine 同时并发调用。

切勿将单次请求的值（例如已登录用户或请求的区域设置）存储在服务结构体的字段中。相反，应当将特定于请求的值作为方法参数传入，或从 `ctx` 参数中读取。如果某个服务持有可变的内存状态（例如缓存 Map 或指标缓冲区），请使用 `sync.Mutex` 或原子值来保护该状态，并使用 `go test -race ./...` 运行测试套件，以便尽早发现数据竞争。
<a id="testing-with-services" name="testing-with-services"></a>
## 使用服务进行测试

每个调用 `tests.New(t)` 的测试都会构建自己的应用程序，并附带一个根据测试环境（`.env.testing` 或 `.env`，加上 `tests/tests.go` 中的覆盖配置以及单个测试的 `laraveltest.Env`）创建的全新 `*services.Services` 实例。由于测试之间不会共享服务，你可以通过三种简洁的方式在功能测试中控制外部依赖：

1. **提供测试环境变量。** 当测试需要 `services.New` 读取特定配置时，将 `laraveltest.Env` 传递给 `tests.New`，例如 `laraveltest.Env(map[string]string{"BILLING_CURRENCY": "eur"})`。
2. **替换 `services.From(client.Context())` 上的字段。** 在发送请求之前，直接将模拟实现或指向 `httptest.Server` 的客户端赋值给测试应用程序的 `Services` 结构体，例如 `services.From(client.Context()).Geocoder = &fakeGeocoder{}`。测试结束时无需恢复任何状态。
3. **使用 `httpclienttest` 模拟 HTTP 请求。** 如果某个服务通过 Laravel 的 `httpclient` 包发送请求，可以使用 `httpclienttest.New(t, client)` 模拟发出的 HTTP 调用，而完全无需替换该服务。

要查看在测试中替换服务和模拟 HTTP 响应的完整示例，请参阅测试指南中关于[替换依赖](/go/docs/0.x/testing#replacing-dependencies)的章节以及 HTTP 客户端指南中关于[测试](/go/docs/0.x/http-client#testing)的章节。
