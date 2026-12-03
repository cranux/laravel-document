# 扩展包开发

- [简介](#introduction)
- [创建扩展包](#creating-a-package)
- [Register 方法](#the-register-method)
    - [扩展包可以添加的内容](#what-a-package-can-add)
- [安装扩展包](#installing-a-package)
    - [添加模块](#adding-the-module)
    - [列出扩展包](#listing-the-package)
- [配置](#configuration)
- [服务](#services)
- [路由](#routes)
- [中间件](#middleware)
- [视图](#views)
- [静态资源](#assets)
    - [使用 Vite 构建静态资源](#building-assets-with-vite)
- [数据库迁移](#migrations)
    - [数据填充](#seeders)
- [命令与定时任务](#commands)
- [功能开关](#feature-flags)
- [错误处理](#errors)
- [日志记录](#logging)
- [启动检查](#checks-at-startup)
- [测试扩展包](#testing-packages)

<a id="introduction" name="introduction"></a>
## 简介

扩展包（Package）是为 Laravel 添加可复用功能的主要方式，小到支付服务商的客户端，大到拥有独立路由、视图和数据表的完整管理后台。

通用 Go 模块（例如支付服务商的 SDK）可以在任何 Go 程序中使用，你只需像往常一样通过 `go get` 添加即可。Laravel 扩展包则更进一步。Laravel 扩展包是一个普通的 Go 模块，其中包含一个实现了 `laravel.Package` 的类型，并通过该类型的 [`Register` 方法](#the-register-method) 为每一个安装它的应用添加配置项、服务、路由、视图、静态资源和数据库迁移。

为了演示各个部分，我们将构建 `github.com/example/inspire`，这是一个提供励志名言的扩展包，拥有自己的配置项、服务、路由、中间件、视图和样式表。

<a id="creating-a-package" name="creating-a-package"></a>
## 创建扩展包

为你的扩展包创建一个模块，然后将 Laravel 添加进去：

```shell
go mod init github.com/example/inspire
go get go.laravel.com
```

<a id="the-register-method" name="the-register-method"></a>
## Register 方法

扩展包可以是任何拥有接收 `*laravel.Registrar` 的 `Register` 方法的类型。该方法是你的扩展包向应用添加所有内容的入口点。我们的名言扩展包将名言保存在 `Quotes` 类型中，其 `New` 函数会返回供应用安装的值：

```go
// Package inspire serves inspiring quotes in a Laravel application.
package inspire

import (
	"math/rand/v2"

	laravel "go.laravel.com"
)

// Quotes are inspiring quotes. Install them with laravel.Options.Packages.
type Quotes struct {
	all []string
}

// New returns the package.
func New() *Quotes {
	return &Quotes{}
}

// Register installs the package in an application.
func (q *Quotes) Register(app *laravel.Registrar) error {
	// Read settings, then add routes, middleware, views, commands, and more...

	return nil
}

// Random returns one of the quotes.
func (q *Quotes) Random() string {
	return q.all[rand.IntN(len(q.all))]
}
```

Laravel 会在应用启动期间、处理请求或运行命令之前，调用每个已安装扩展包的 `Register` 方法。你的扩展包可以在 `Register` 开头读取其[配置](#configuration)，从而根据这些配置决定要添加哪些内容。如果返回错误，应用将停止启动，这让你的扩展包能够在部署时[捕获错误的配置](#checks-at-startup)。

<a id="what-a-package-can-add" name="what-a-package-can-add"></a>
### 扩展包可以添加的内容

在 `Register` 内部，`*laravel.Registrar` 为应用在 `bootstrap/app.go` 中设置的每个选项都提供了对应的方法：

| 方法 | 添加内容 | `laravel.Options` 中的对应项 |
| --- | --- | --- |
| `Env()`, `Config()` | 无。它们返回用于读取[扩展包配置](#configuration)的环境变量，以及应用的最终配置。 | `Env`, `Config` |
| `Services` | 扩展包的[服务](#services)，扩展包的任务与应用的处理器可通过上下文（Context）获取这些服务 | `Services` |
| `Web`, `API`, `Bare` | Web 或 API 路由组中的[路由](#routes)，或不带前缀及路由组中间件的裸路由 | `Routes.Web`, `Routes.API`, `Routes.Bare` |
| `Channels` | 允许谁订阅扩展包的[事件广播频道](#routes) | `Routes.Channels` |
| `Middleware` | 全局、Web 和 API [中间件](#middleware) | `Middleware` |
| `Views`, `ViewFuncs` | [视图](#views)命名空间，以及所有视图都可以调用的[自定义函数](/go/docs/0.x/templates#functions-of-your-own) | `Views`, `ViewFuncs` |
| `Assets` | 通过 `/vendor/<namespace>/` 提供访问的嵌入式[静态资源](#assets) | 无 |
| `Migrations`, `Seeders` | 由 `migrate` 运行的[数据库迁移](#migrations)，以及由 `db:seed` 运行的[数据填充器](#seeders) | `Migrations`, `Seeders` |
| `Commands` | [控制台命令](#commands) | `Commands` |
| `Jobs`, `Workflows`, `Schedule` | [队列任务与定时任务](#commands)，以及持久化[工作流](/go/docs/0.x/workflows) | `Jobs`, `Workflows`, `Schedule` |
| `Listeners` | [事件监听器](/go/docs/0.x/events#listeners-from-packages) | `Listeners` |
| `Ticks` | 在每个服务器进程内重复执行的 [Tick](/go/docs/0.x/tasks#ticks) | `Ticks` |
| `Features` | [功能开关](#feature-flags) | `Features` |
| `Errors` | 自定义[错误](#errors)报告与渲染 | `Errors` |
| `LogHandler` | 可接收每条日志记录的[日志处理器](#logging) | `LogHandler` |
| `CacheStore`, `SessionStore`, `FeatureStore`, `WorkflowStore` | 自定义存储（例如[缓存存储](/go/docs/0.x/cache#cache-stores-of-your-own)或[会话存储](/go/docs/0.x/session#session-stores-of-your-own)），供应用按名称选用 | `CacheStores`, `SessionStores`, `FeatureStore`, `WorkflowStore` |
| `Mailer`, `QueueConnection`, `NotificationChannels`, `SlackActions` | [邮件发送器](/go/docs/0.x/mail#writing-a-transport)、[队列连接](/go/docs/0.x/queues#writing-a-driver)、[通知渠道](/go/docs/0.x/notifications#package-channels)或 [Slack 操作](/go/docs/0.x/slack#writing-actions) | `Mailers`, `QueueConnections`, `NotificationChannels`, `SlackActions` |
| `SearchEngine` | 由 `SEARCH_ENGINE` 选用的[搜索引擎](/go/docs/0.x/search#custom-engines) | `SearchEngines` |

当你的扩展包添加存储时，请为其指定一个自定义名称，例如 `vault`。之后，应用就可以使用与选择 Laravel 内置存储相同的配置项来选择它，例如 `CACHE_STORE=vault`。

<a id="installing-a-package" name="installing-a-package"></a>
## 安装扩展包

将 Laravel 扩展包安装到应用中需要两个明确的步骤：将模块添加到你的应用中，以及在 `bootstrap/app.go` 中列出该扩展包。显式列出扩展包可以让应用的启动过程保持透明，并让你在一处就能看到应用加载的所有扩展包。

<a id="adding-the-module" name="adding-the-module"></a>
### 添加模块

在应用的根目录中，使用 `go get` 添加该扩展包：

```shell
go get github.com/example/inspire
```

Go 会解析最新版本，并将该模块添加到 `go.mod` 的 `require` 块中：

```text
require github.com/example/inspire v0.1.0
```

当你在应用旁同步开发扩展包时，可以在应用目录中使用 `go work init . ../inspire` 创建一个工作区，从而让 Go 直接指向你的本地代码目录。

<a id="listing-the-package" name="listing-the-package"></a>
### 列出扩展包

添加模块后即可导入其类型，但此时还不会向应用中添加任何内容。要启用扩展包的配置项、服务、路由、视图、中间件和数据库迁移，请将该扩展包添加到 `bootstrap/app.go` 的 `Packages` 中：

```go
package bootstrap

import (
	"github.com/example/inspire"
	laravel "go.laravel.com"
)

func Options() laravel.Options {
	return laravel.Options{
		Packages: []laravel.Package{inspire.New()},
		// ...
	}
}
```

Laravel 会按照你列出的顺序注册扩展包，因此靠后列出的扩展包会将其中间件追加在靠前扩展包的中间件之后。应用自身的选项（例如 `Middleware`、`Commands` 和 `Errors`）总是在所有扩展包之后应用，因此你的应用可以修改或移除扩展包添加的任何内容。你的测试同样基于相同的 `bootstrap.Options` 构建应用，因此也会自动安装该扩展包。

<a id="configuration" name="configuration"></a>
## 配置

大多数扩展包都会公开供各个应用自行选择的配置项，例如 API 密钥或是否开启某个功能。请为你的扩展包定义一个 `Config` 类型，并在 `Register` 开头通过 `app.Env()` 填充它。这正是 Laravel 读取自身配置所用的环境，因此你的扩展包配置在开发机上会来自 `.env`，而在服务器上则会来自进程环境变量：

```go
// Config is the package's settings.
type Config struct {
	// Header adds an X-Inspiration header to every web response.
	// INSPIRE_HEADER sets it, and it is on unless set.
	Header bool
	// Quotes are added to the built-in ones. INSPIRE_QUOTES sets them,
	// separated by |.
	Quotes []string
}

func (q *Quotes) Register(app *laravel.Registrar) error {
	env := app.Env()
	cfg := Config{
		Header: env.Bool("INSPIRE_HEADER", true),
		Quotes: strings.FieldsFunc(env.String("INSPIRE_QUOTES", ""), func(c rune) bool {
			return c == '|'
		}),
	}
	q.all = slices.Concat(builtIn, cfg.Quotes)

	// ...

	return nil
}
```

这里，`builtIn` 是扩展包内置的名言列表。如果某个变量的值无法解析（例如 `INSPIRE_HEADER=maybe`），应用将拒绝启动，且报错信息会把你的扩展包配置项与 Laravel 自身无效的配置项一并列出。

有时，应用需要在代码中（而不是环境变量中）设置某个值，例如添加一条自己的名言。为了支持这一点，可以让 `New` 接收用于在扩展包从环境变量读取配置之后修改这些配置的函数：

```go
// Quotes are inspiring quotes. Install them with laravel.Options.Packages.
type Quotes struct {
	configure []func(cfg *Config)
	all       []string
}

// New returns the package. Each configure function changes the settings
// that the package read from the environment.
func New(configure ...func(cfg *Config)) *Quotes {
	return &Quotes{configure: configure}
}
```

在 `Register` 中，读取环境变量之后、使用配置之前，依次调用这些函数：

```go
for _, change := range q.configure {
	change(&cfg)
}
q.all = slices.Concat(builtIn, cfg.Quotes)
```

随后，安装该扩展包的应用就可以在 `bootstrap/app.go` 中将修改函数传给 `inspire.New`，而其他所有配置项仍会保留扩展包从环境变量中读取的值：

```go
Packages: []laravel.Package{
	inspire.New(func(cfg *inspire.Config) {
		cfg.Quotes = append(cfg.Quotes, "Ship it. - Taylor")
	}),
},
```

<a id="services" name="services"></a>
## 服务

`New` 返回的 `*Quotes` 值同时也是扩展包的服务，因为它保存着名言数据。扩展包的路由可以在 `Register` 中直接使用该值，但它的[任务](#commands)不能这样做，因为工作进程是根据已入队的数据来构建每个任务的。请通过 `app.Services` 注册该值，并为你的扩展包提供一个 `From` 函数，使其能从上下文（Context）中返回该值：

```go
func (q *Quotes) Register(app *laravel.Registrar) error {
	app.Services(q)

	// ...

	return nil
}

// From returns the Quotes that ctx's application installed.
func From(ctx context.Context) *Quotes {
	return laravel.ServicesOf[*Quotes](ctx)
}
```

`laravel.ServicesOf` 会在上下文（Context）所携带的应用中按类型查找服务，因此请注册属于你扩展包的类型。如果两个扩展包注册了相同类型的服务，应用将拒绝启动。这样一来，你的任务就可以从收到的 `ctx` 中获取名言，应用的处理器也可以从请求中获取它们：

```go
quote := inspire.From(r).Random()
```

如果应用未在 `bootstrap.Options` 中列出你的扩展包，`From` 会触发 panic，因为这属于应用配置错误，而非某一次请求的问题。

<a id="routes" name="routes"></a>
## 路由

使用 `app.Web` 将路由添加到 Web 路由组，或使用 `app.API` 将路由添加到 `/api` 下的 API 路由组。对于不应带有 `/api` 前缀也不应运行 Web 路由组会话和 CSRF 中间件的端点（例如支付服务商的 Webhook），请使用 `app.Bare`。每个方法都接收一个与应用中路由文件格式相同的函数，该函数接收路由器和应用配置，且这些路由会运行其所属路由组的中间件：

```go
func (q *Quotes) Register(app *laravel.Registrar) error {
	app.Web(func(route *routing.Router, cfg *config.Config) {
		route.Get("/inspire", q.Show).Name("inspire")
		route.Get("/inspire/page", q.Page).Name("inspire.page")
	})

	return nil
}

// Show answers GET /inspire with a random quote.
func (q *Quotes) Show(r *web.Request) *web.Response {
	return web.Text(q.Random())
}
```

请以扩展包名称作为路由名称的前缀（例如 `inspire.page`），以免与应用自身的路由发生冲突。应用会按名称链接到扩展包路由，例如 `urls.Route(r, "inspire.page")`。

如果你的扩展包在私有频道或存在频道上进行[事件广播](/go/docs/0.x/broadcasting)（例如计费扩展包将每张账单的状态推送给其所有者），请使用 `app.Channels` 对这些频道进行授权。它接收与应用的 `Routes.Channels` 相同类型的函数。Laravel 会先于应用的模式匹配你的模式，因此请以扩展包名称作为每个模式的开头：

```go
app.Channels(func(channel *routing.Channels) {
	channel.Private("billing.invoices.{invoice}", b.AuthorizeInvoice)
})
```
<a id="middleware" name="middleware"></a>
## 中间件

你的扩展包可以通过 `app.Middleware` 添加全局、Web 或 API [中间件](/go/docs/0.x/middleware)，它接收与应用程序的 `Middleware` 选项相同的 `*laravel.Middleware`。由于你的扩展包在 `Register` 的开头读取其设置，因此你可以仅在 `Header` 开启时附加 `AddInspiration`，而无需在每个请求上都检查该设置：

```go
if cfg.Header {
	app.Middleware(func(m *laravel.Middleware) {
		m.Web.Append(AddInspiration{Quotes: q})
	})
}
```

在此示例中，`AddInspiration` 是扩展包的中间件，用于向每个响应的响应头中添加一条名言。应用程序会在所有扩展包之后运行自己的 `Middleware` 选项，因此应用程序也可以在 `bootstrap/app.go` 中使用 `m.Remove(inspire.AddInspiration{})` 来移除扩展包的中间件。

<a id="views" name="views"></a>
## 视图

由于部署后的 Laravel 应用程序通常是一个独立的二进制文件，旁边并没有你的扩展包源文件，因此请使用 `//go:embed` 嵌入扩展包的[视图](/go/docs/0.x/views)，并通过 `app.Views` 将它们注册到一个命名空间下：

```go
//go:embed views
var views embed.FS

func (q *Quotes) Register(app *laravel.Registrar) error {
	files, err := fs.Sub(views, "views")
	if err != nil {
		return err
	}
	app.Views("inspire", files)

	return nil
}
```

扩展包视图是 `html/template` 文件，它们可以调用 [Laravel 的所有辅助函数](/go/docs/0.x/templates#laravels-helpers)，例如 `csrfField`、`route` 和 `vendorAsset`：

```html
<!-- views/quote.html -->

<link rel="stylesheet" href="{{vendorAsset "inspire" "inspire.css"}}">
<blockquote>{{.}}</blockquote>
<a href="{{route "inspire.page"}}">Another</a>
```

通过命名空间和名称（例如 `inspire::quote`）来渲染带命名空间的视图：

```go
// Page answers GET /inspire/page with a quote on a page.
func (q *Quotes) Page(r *web.Request) *web.Response {
	return web.View("inspire::quote", q.Random())
}
```

应用程序可以通过在 `resources/views/vendor/inspire/quote.html` 放置文件来覆盖任意扩展包视图。若要从你的视图副本开始修改，开发者可以运行 `laravel vendor:publish inspire quote`。请记录每个视图所接收的数据，以便应用程序的副本能够继续正常工作。

<a id="assets" name="assets"></a>
## 静态资源

使用 `//go:embed` 嵌入样式表、脚本和图片，并通过 `app.Assets` 注册它们。Laravel 会在 `/vendor/<namespace>/<path>` 提供这些资源：

```go
//go:embed public
var public embed.FS

func (q *Quotes) Register(app *laravel.Registrar) error {
	files, err := fs.Sub(public, "public")
	if err != nil {
		return err
	}
	app.Assets("inspire", files)

	return nil
}
```

在视图中使用 [`vendorAsset`](/go/docs/0.x/urls#package-assets) 函数引用扩展包资源：

```html
<link rel="stylesheet" href="{{vendorAsset "inspire" "inspire.css"}}">
```

在 Go 代码中（例如在处理器里），则改为调用 `view.VendorAsset(r, "inspire", "inspire.css")`。Laravel 会在 URL 后附加文件内容的哈希值（`/vendor/inspire/inspire.css?id=34b6aba934cd2bfe`）以实现缓存破坏。应用程序可以通过在 `public/vendor/inspire/` 中放置替换文件来覆盖任意静态资源。

<a id="building-assets-with-vite" name="building-assets-with-vite"></a>
### 使用 Vite 构建资源

如果你的扩展包使用 Vite 编译 JavaScript 或 CSS（例如管理后台的脚本），请在发布前先构建资源，将构建目录提交到版本库，并使用 `//go:embed` 嵌入它，这样安装你扩展包的应用程序就无需安装 Node 或 Vite。

对于单个入口点，以下 Vite 8 配置会输出在每次构建之间保持不变的文件名（`dist/app.js` 和 `dist/style.css`）：

```js
import { defineConfig } from 'vite';

export default defineConfig({
	base: '/vendor/dashboard/',
	publicDir: false,
	build: {
		outDir: 'dist',
		cssCodeSplit: false,
		rolldownOptions: {
			input: 'resources/js/app.js',
			output: {
				entryFileNames: 'app.js',
				assetFileNames: '[name][extname]',
				codeSplitting: false,
			},
		},
	},
});
```

从 JavaScript 入口点导入 CSS（`import '../css/app.css'`），并将 `base` 设置为 `/vendor/<namespace>/`，以便正确解析相对字体和图片 URL。注册构建目录并在视图中链接这些资源：

```go
//go:embed dist
var dist embed.FS

func (d *Dashboard) Register(app *laravel.Registrar) error {
	files, err := fs.Sub(dist, "dist")
	if err != nil {
		return err
	}
	app.Assets("dashboard", files)

	return nil
}
```

```html
<link rel="stylesheet" href="{{vendorAsset "dashboard" "style.css"}}">
<script type="module" src="{{vendorAsset "dashboard" "app.js"}}"></script>
```

应用程序会从仓库下载你的模块，因此它只会收到你提交的文件。尽管构建产物通常应放在 `.gitignore` 中，但请务必提交 `dist` 目录，并在每次打发布标签前重新构建它：

```shell
npx vite build
git add dist
git commit -m "Build assets"
git tag v0.2.0
```

<a id="migrations" name="migrations"></a>
## 数据库迁移

需要存储数据库表的扩展包（例如计费扩展包的账单表）可以附带[数据库迁移](/go/docs/0.x/migrations)。将它们放在模块内的 `migrations` 包中。像应用程序的 `database/migrations` 包一样，在 `All` 变量中列出它们，并使用 `app.Migrations` 进行注册：

```go
app.Migrations(migrations.All...)
```

在应用程序中运行 `migrate` 会按名称顺序一起执行扩展包和应用程序的数据库迁移，`laraveltest.RefreshDatabase` 也会将它们构建到测试数据库中。请像 `make:migration` 那样以创建时间作为每个迁移名称的开头，例如 `2026_11_11_090000_create_invoices_table`，使其在所依赖的表之后运行。

<a id="seeders" name="seeders"></a>
### 数据填充器

如果你的表在应用程序正常运行前需要预置数据行（例如计费扩展包提供的订阅方案），请附带一个用于写入这些数据的[数据填充器](/go/docs/0.x/seeding)，并使用 `app.Seeders` 注册它：

```go
app.Seeders(laravel.Seeder{Name: "billing:plans", Run: seedPlans})
```

`db:seed` 会在应用程序自身的填充器之前运行你的填充器，因此应用程序的填充器可以使用你写入的数据行。请像 `billing:plans` 那样以扩展包名称作为每个填充器名称的开头。应用程序可以通过添加一个同名的填充器来替换你的某个填充器。

<a id="commands" name="commands"></a>
## 命令与调度任务

扩展包可以注册自己的[控制台命令](/go/docs/0.x/console#writing-commands)，使应用程序在安装扩展包后立即获得新命令。命令的 `Run` 方法接收一个携带应用程序实例的 `ctx`，因此命令读取的配置和数据库与路由中的一致。对于命令需要从扩展包获取的其他内容（例如名言列表），请为命令添加一个字段：

```go
// ListQuotes lists every inspiring quote.
type ListQuotes struct {
	quotes *Quotes
}

func (*ListQuotes) Name() string        { return "inspire:list" }
func (*ListQuotes) Description() string { return "List every inspiring quote" }

func (l *ListQuotes) Run(ctx context.Context, c *console.Console) error {
	for _, quote := range l.quotes.all {
		c.Line(quote)
	}

	return nil
}
```

要注册该命令，请在 `Register` 中调用 `app.Commands`，并在该字段中传入扩展包自身的值：

```go
app.Commands(&ListQuotes{quotes: q})
```

请像 `inspire:list` 那样以扩展包名称作为命令名称的开头，以便 `laravel list` 将它们集中显示在一起。如果应用程序定义了同名命令，应用程序的命令将替换扩展包的命令。

如果你的扩展包需要运行定时任务（例如每天早上向订阅者发送每日名言邮件），请将该任务编写为[队列任务](/go/docs/0.x/queues#creating-jobs)，并使用 `app.Schedule` 进行调度，它接收与应用程序[任务调度](/go/docs/0.x/scheduling#scheduling-from-packages)相同类型的函数。同时使用 `app.Jobs` 注册该任务类型的一个值，以便应用程序的工作进程知道如何运行它。如果遗漏了该类型，分发任务时将会返回错误：

```go
// SendDailyQuote emails the quote of the day to subscribers.
type SendDailyQuote struct{}

func (SendDailyQuote) Handle(ctx context.Context) error {
	quote := From(ctx).Random()

	// Email the quote...
	_ = quote

	return nil
}

func (q *Quotes) Register(app *laravel.Registrar) error {
	app.Services(q)
	app.Jobs(SendDailyQuote{})
	app.Schedule(func(ctx context.Context, s *schedule.Schedule) {
		s.Job(SendDailyQuote{}).DailyAt("08:00")
	})

	return nil
}
```

每当应用程序运行其调度器时，已调度的扩展包任务都会自动运行，且 Laravel 会在应用程序自身任务之前定义它们。

<a id="feature-flags" name="feature-flags"></a>
## 功能开关

若要逐步推出扩展包的变更（例如新的名言选择器），请为其定义一个[功能开关](/go/docs/0.x/feature-flags)，并使用 `app.Features` 进行注册：

```go
var NewPicker = feature.Define(
	"inspire.new_picker",
	func(ctx context.Context, _ feature.Global) (bool, error) {
		return false, nil
	},
)

func (q *Quotes) Register(app *laravel.Registrar) error {
	app.Features(NewPicker)

	return nil
}
```

你的处理器可以像应用程序的处理器一样，使用 `feature.Active(r, NewPicker)` 来检查该开关。请以扩展包名称作为每个开关名称的开头，因为两个同名的功能开关会导致应用程序无法启动。

<a id="errors" name="errors"></a>
## 错误处理

扩展包中的某些错误是用户侧的问题而非程序缺陷，例如被客户银行拒绝的银行卡，这类错误应当作为 `402` 而非 `500` 返回给浏览器。请为错误类型提供 `StatusCode` 方法，这样应用程序就无需自行映射每一个错误：

```go
// CardDeclined is a payment the customer's bank refused.
type CardDeclined struct{}

func (CardDeclined) Error() string { return "The card was declined." }

func (CardDeclined) StatusCode() int { return http.StatusPaymentRequired }
```

如需额外的错误处理，可在 `Register` 中将 `web.Errors` 传递给 `app.Errors`。它接收与应用程序的 [`Errors` 选项](/go/docs/0.x/errors#customizing-the-error-handler)相同的字段。例如，计费扩展包可以停止上报预期内的拒付错误、将银行卡号排除在[旧输入数据](/go/docs/0.x/validation#errors-and-old-input)之外，并向银行卡被拒绝的 API 客户端返回说明原因的 JSON 响应：

```go
func (b *Billing) Register(app *laravel.Registrar) error {
	app.Errors(web.Errors{
		Ignore:    func(err error) bool { return errors.Is(err, CardDeclined{}) },
		DontFlash: []string{"card.number", "card.cvc"},
		Render: func(r *web.Request, err error) *web.Response {
			if !errors.Is(err, CardDeclined{}) || !r.ExpectsJSON() {
				return nil
			}

			body := map[string]string{
				"error":   "card_declined",
				"message": err.Error(),
			}

			return web.JSON(body).WithStatus(http.StatusPaymentRequired)
		},
	})

	return nil
}
```

应用程序会在所有扩展包之后应用自己的 `Errors` 选项，因此对于同一个错误，应用程序的 `Render` 会最先运行并优先于扩展包的 `Render`。当应用程序的 `Render` 返回 `nil` 时，Laravel 会依次尝试每个扩展包的 `Render`。

<a id="logging" name="logging"></a>
## 日志

扩展包可以通过 `app.LogHandler` 将应用程序的日志发送到自有目标（例如错误追踪服务）。它接收一个函数，该函数接收应用程序的 `slog` 处理器，并返回一个最先看到每条日志记录的处理器。请同时将每条记录继续传递给应用程序的处理器，以确保应用程序的日志通道仍能收到它。`slog.NewMultiHandler` 可以将每条记录同时发送给两者：

```go
func (t *Tracker) Register(app *laravel.Registrar) error {
	if t.key == "" {
		return nil
	}

	app.LogHandler(func(next slog.Handler) slog.Handler {
		return slog.NewMultiHandler(next, t.Handler(slog.LevelError))
	})

	return nil
}
```

在这里，`t.Handler` 代表扩展包自身的 `slog.Handler`，它会将达到或高于指定级别的记录发送到追踪服务。你的处理器会连同记录日志时的上下文（Context）一起收到每条记录，因此 `web.RequestID(ctx)` 会返回记录该日志的请求 ID。要了解 Laravel 会记录哪些日志（例如为每个请求记录一行），请参阅[日志指南](/go/docs/0.x/logging)。

<a id="checks-at-startup" name="checks-at-startup"></a>
## 启动检查

从 `Register` 返回错误会阻止应用程序启动，从而在部署时而非首次请求时就能捕获配置错误。例如，包含换行符的名言无法通过响应头发送，因此当开启响应头选项时，quotes 扩展包会在 `Register` 末尾检查每条名言：

```go
if !cfg.Header {
	return nil
}

i := slices.IndexFunc(q.all, func(quote string) bool {
	return strings.ContainsFunc(quote, unicode.IsControl)
})
if i >= 0 {
	return fmt.Errorf(
		"the quote %q can't be sent in a header: turn off INSPIRE_HEADER, or remove the quote",
		q.all[i],
	)
}

return nil
```

启动错误会指明你的扩展包类型名称，以便开发者能够立即定位出错的扩展包。

Laravel 可能会在同一个值上多次调用 `Register`，例如测试在构建应用程序之前先查找应用程序的数据库迁移时。请通过在 `Register` 中直接为设置和列表赋值（如 `q.all = slices.Concat(...)` 的做法），使每次调用都以完全相同的方式初始化扩展包，而不是在上一次调用遗留的数据后追加内容。
<a id="testing-packages" name="testing-packages"></a>
## 测试扩展包

将扩展包的测试放在代码旁边的 `_test.go` 文件中（例如 `inspire_test.go`），并使用 `inspire_test` 包名。由于 Go 会单独编译 `_test` 包，因此你的测试会像实际应用一样，通过扩展包导出的 API 来对其进行测试。

与应用不同，扩展包没有 `bootstrap/app.go` 或 `tests/tests.go`。可以提取一个辅助函数（例如 `newApp`），将已安装你扩展包的 `laravel.Options` 传递给 `laraveltest.New`，并接受可变数量的 `laraveltest.Option` 参数，以便单个测试能够覆盖设置：

```go
package inspire_test

import (
	"testing"

	laravel "go.laravel.com"
	"go.laravel.com/laraveltest"

	"github.com/example/inspire"
)

func newApp(t testing.TB, with ...laraveltest.Option) *laraveltest.Client {
	t.Helper()

	return laraveltest.New(t, laravel.Options{
		Packages: []laravel.Package{inspire.New()},
	}, with...)
}

func TestTheRouteAnswersWithAQuote(t *testing.T) {
	client := newApp(t)

	client.Get("/inspire").AssertOK().AssertHeaderPresent("X-Inspiration")
	client.Get("/vendor/inspire/inspire.css").AssertOK()
}
```

提取的是辅助函数，而不是共享的应用实例。每次调用 `newApp` 都会构建一个全新的应用实例，拥有独立的会话、缓存、模拟替身（fakes）、时钟和配置，因此测试之间不会相互影响，并且可以使用 `t.Parallel()` 并行运行。调用 `t.Helper()` 会让 Go 将初始化失败报告在调用测试的代码行上，而不是 `newApp` 内部。

随着测试套件扩展到多个文件，可以将 `newApp` 移到 `package inspire_test` 中的 `helpers_test.go` 等文件里，这样包内的每个 `*_test.go` 文件都能调用它。如果你的模块包含多个都需要相同测试应用的 Go 包，则可以将该辅助函数放在 `internal/testapp` 包中。

当扩展包中的每个测试都需要共享初始化配置时——例如用于扩展包数据库迁移的数据库驱动和 [`laraveltest.RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database)、默认环境变量，或用于验证扩展包中间件的宿主路由——请将这些设置添加到 `newApp` 内部。将共享的 `laraveltest.Option` 值放在 `with...` 之前，这样单个测试传入的选项就能覆盖默认值：

```go
// helpers_test.go
package inspire_test

import (
	"testing"

	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/db"
	"go.laravel.com/db/sqlite"
	"go.laravel.com/laraveltest"
	"go.laravel.com/routing"
	"go.laravel.com/web"

	"github.com/example/inspire"
)

func newApp(t testing.TB, with ...laraveltest.Option) *laraveltest.Client {
	t.Helper()

	with = append([]laraveltest.Option{
		laraveltest.Env(map[string]string{"DATABASE_URL": "sqlite::memory:"}),
		laraveltest.RefreshDatabase,
	}, with...)

	return laraveltest.New(t, laravel.Options{
		Drivers:  []db.Driver{sqlite.Driver},
		Packages: []laravel.Package{inspire.New()},
		Routes: laravel.Routes{
			Web: func(route *routing.Router, _ *config.Config) {
				route.Get("/host", func(r *web.Request) *web.Response {
					return web.Text("ok")
				})
			},
		},
	}, with...)
}
```

当扩展包仓库没有 `.env` 文件时，扩展包的设置会保留其回退默认值。当单个测试需要更改某个设置时，可以向 `newApp` 传入 `laraveltest.Env`：

```go
func TestTurningOffTheHeaderSkipsTheMiddleware(t *testing.T) {
	client := newApp(t, laraveltest.Env(map[string]string{"INSPIRE_HEADER": "off"}))

	client.Get("/inspire").AssertOK().AssertHeaderMissing("X-Inspiration")
}
```

如果单个测试需要直接调整 `laravel.Options`（例如检查使用该扩展包的应用是否可以移除扩展包的中间件），可以向 `newApp` 传入一个 `laraveltest.OptionFunc`：

```go
func TestAnApplicationCanRemoveTheMiddleware(t *testing.T) {
	client := newApp(t, laraveltest.OptionFunc(func(_ testing.TB, options *laravel.Options) {
		options.Middleware = func(m *laravel.Middleware, _ *config.Config) {
			m.Remove(inspire.AddInspiration{})
		}
	}))

	client.Get("/inspire").AssertOK().AssertHeaderMissing("X-Inspiration")
}
```

由于应用无法启动时 `laraveltest.New` 会直接使测试失败，因此要测试[启动检查](#checks-at-startup)，需要由你自己调用 `laravel.New` 并断言它返回了错误：

```go
func TestAQuoteWithALineBreakStopsTheApplication(t *testing.T) {
	_, err := laravel.New(laravel.Options{
		Config: laraveltest.Config(),
		Env:    config.NewEnv(nil),
		Packages: []laravel.Package{
			inspire.New(func(cfg *inspire.Config) {
				cfg.Quotes = append(cfg.Quotes, "Line one\nLine two")
			}),
		},
	})

	if err == nil || !strings.Contains(err.Error(), "can't be sent in a header") {
		t.Fatalf("got %v, want an error about the header", err)
	}
}
```

使用 `go test ./...` 运行扩展包的测试。要探索测试客户端提供的更多请求、断言和模拟替身功能，请参阅[测试指南](/go/docs/0.x/testing)。
