# 配置

- [简介](#introduction)
- [环境配置](#environment-configuration)
    - [确定当前环境](#determining-the-current-environment)
    - [内置设置](#the-built-in-settings)
- [更改 Laravel 的配置](#changing-laravels-configuration)
    - [读取环境变量](#reading-environment-variables)
    - [访问配置值](#accessing-configuration-values)
- [自定义设置](#your-own-settings)
- [调试模式](#debug-mode)
- [基础路径](#the-base-path)
- [测试中的配置](#configuration-in-tests)

<a id="introduction" name="introduction"></a>
## 简介

你的应用程序需要一些在本地机器与服务器之间有所不同的设置，例如数据库凭据、邮件服务器以及所调用服务的密钥。Laravel 会从环境变量中读取大多数这类设置，因此你很少需要编写配置代码。

当某项设置无法仅靠一个变量完成时（例如第二个数据库连接），你可以在自己的 `Configure` 函数中修改它。Laravel 会将设置以强类型的 `config.Config` 结构体的形式提供给你的代码，因此拼写错误的设置会在编译时失败，而不会静默地读取到一个空值。

<a id="environment-configuration" name="environment-configuration"></a>
## 环境配置

根据应用程序运行位置的不同使用不同的设置通常会很有帮助。例如，你可能在本地机器上使用内存缓存，而在生产环境中使用 Redis。

Laravel 会从应用程序根目录下的 `.env` 文件读取环境变量。新建的应用程序包含一个带有最常用变量的 `.env.example` 文件，安装器会为你将其复制为 `.env`。如果你在团队中协作，请使用占位值保持 `.env.example` 为最新状态，以便每个人都能清楚应用程序需要哪些变量。

由服务器或进程管理器设置的变量优先级高于 `.env`，因此在生产环境中你可以改在那里设置它们。当应用程序启动时，Laravel 还会将 `.env` 文件中的变量复制到进程环境中，这样调用 `os.Getenv` 的库（例如支付服务商的 SDK）也能读取到这些变量。

> [!WARNING]
> 你的 `.env` 文件包含加密密钥和数据库密码等敏感信息，请勿将其提交到版本控制系统中。

如果值包含空格，请用双引号将其括起来。值可以通过 `${NAME}` 引用另一个变量。如果值中包含 `$`（例如密码），请将其放在单引号中以保留原始写法：

```ini
APP_NAME="My Application"
MAIL_FROM_NAME="${APP_NAME} Support"
DATABASE_URL='postgres://app:s3cr$t@127.0.0.1/app'
```

<a id="determining-the-current-environment" name="determining-the-current-environment"></a>
### 确定当前环境

`APP_ENV` 变量用于指定应用程序所运行的环境名称。在本地机器上将其设为 `local`，在服务器上将其设为 `production`。当未设置 `APP_ENV` 时，应用程序将以 `production` 环境运行。

Laravel 在生产环境中会更加谨慎。例如：

- 可能破坏数据的命令（例如 [`migrate`](/go/docs/0.x/migrations#running-migrations-in-production)）会在运行前要求你确认。
- Laravel [仅响应](/go/docs/0.x/middleware#trusting-hosts)与你 `APP_URL` 中的主机及其子域名相匹配的请求。

你也可以仅在特定环境中[运行调度任务](/go/docs/0.x/scheduling#additional-constraints)。你的测试始终在 `testing` 环境中运行。

你可以在代码中任何拥有上下文（Context）的地方（例如在处理器中）检查当前环境。`config` 包提供了 `local`、`testing`、`staging` 和 `production` 常量：

```go
env := config.From(r).App.Env

if env == config.Local {
	// The environment is local...
}

if env == config.Local || env == config.Staging {
	// The environment is either local or staging...
}
```

<a id="the-built-in-settings" name="the-built-in-settings"></a>
### 内置设置

框架的每个部分在 `config.Config` 中都有各自对应的配置段，其每个字段都会读取一个环境变量。以下是大多数应用程序会更改的设置：

| 字段 | 变量 | 默认值 | 作用 |
| --- | --- | --- | --- |
| `App.Name` | `APP_NAME` | `Laravel` | 你的应用程序名称。 |
| `App.Env` | `APP_ENV` | `production` | 应用程序所运行的[环境](#determining-the-current-environment)。 |
| `App.Debug` | `APP_DEBUG` | `false` | 错误页面是否显示[详细信息](#debug-mode)。 |
| `App.URL` | `APP_URL` | `http://localhost` | 应用程序提供服务的 URL。 |
| `App.Key` | `APP_KEY` | 无 | [加密密钥](/go/docs/0.x/encryption#configuration)。 |
| `Server.Host` | `SERVER_HOST` | `127.0.0.1` | 服务器监听的地址。 |
| `Server.Port` | `SERVER_PORT` | `8000` | 服务器监听的端口。 |
| `Database.URL` | `DATABASE_URL` | 无 | 要连接的[数据库](/go/docs/0.x/database#configuration)。 |
| `Database.WriteURL` | `DB_WRITE_URL` | `DATABASE_URL` | 当连接配置了[只读副本](/go/docs/0.x/database#read-and-write-connections)时，写操作和事务使用的数据库。 |
| `Database.ReadHosts` | `DB_READ_HOSTS` | 无 | [只读副本](/go/docs/0.x/database#read-and-write-connections)，以逗号分隔的主机名或完整 URL。 |
| `Database.Sticky` | `DB_STICKY` | `false` | 写操作之后的读操作是否[在本次请求的剩余时间内](/go/docs/0.x/database#read-and-write-connections)使用主库。 |
| `Session.Driver` | `SESSION_DRIVER` | `cookie` | [Session](/go/docs/0.x/session#configuration) 数据的存储位置。 |
| `Session.Lifetime` | `SESSION_LIFETIME` | `120` 分钟 | 空闲 Session 的持续时间。 |
| `Cache.Store` | `CACHE_STORE` | `memory` | [缓存](/go/docs/0.x/cache#configuration)存放其值的位置。 |
| `Cache.Connection` | `DB_CACHE_CONNECTION` | 默认数据库 | [`database` 缓存存储](/go/docs/0.x/cache#the-database-store)使用的连接，为 [`cfg.Database.Connections`](/go/docs/0.x/database#using-more-than-one-database) 之一。 |
| `Cache.LockConnection` | `DB_CACHE_LOCK_CONNECTION` | `Cache.Connection` | `database` 缓存存储的[锁](/go/docs/0.x/cache#atomic-locks)所使用的连接。 |
| `Filesystems.Default` | `FILESYSTEM_DISK` | `local` | 默认的[存储磁盘](/go/docs/0.x/filesystem#configuration)。 |
| `Log.Level` | `LOG_LEVEL` | `info` | Laravel 记录的最低[日志级别](/go/docs/0.x/logging#log-levels)。 |
| `Log.Channels` | `LOG_CHANNEL` | `stderr` | Laravel 写入[日志行](/go/docs/0.x/logging#channels)的位置：`stderr`、`stdout`、`daily`，或以逗号分隔的列表。 |
| `Mail.Mailer` | `MAIL_MAILER` | `log` | 用于发送电子邮件的[邮件发送器](/go/docs/0.x/mail#mailers)。 |
| `Queue.Default` | `QUEUE_CONNECTION` | 设置了 `DATABASE_URL` 时为 `database`，否则为 `sync` | Laravel 将[任务](/go/docs/0.x/queues#connections-and-queues)推送到的队列连接。 |
| `Redis.Connections["default"]` | `REDIS_URL` | `redis://127.0.0.1:6379` | 你的代码、Session 和队列使用的 [Redis 连接](/go/docs/0.x/redis#configuration)。 |
| `Inertia.SSR` | `INERTIA_SSR` | `false` | Inertia 页面是否先[在服务端渲染](/go/docs/0.x/inertia#server-side-rendering)。 |

`config` 包的文档列出了每个字段及其读取的环境变量，而各项功能的指南则涵盖了各自专属的设置。

<a id="changing-laravels-configuration" name="changing-laravels-configuration"></a>
## 更改 Laravel 的配置

环境变量涵盖了大多数设置，但有些设置需要通过代码配置，例如第二个数据库连接或自定义的存储磁盘。对于这类情况，可以在 `bootstrap/app.go` 中为你的选项提供一个 `Configure` 函数。Laravel 会传入根据你的环境构建好的配置来调用该函数，而函数只需修改它需要的字段即可。

例如，要为报表数据库添加第二个数据库连接，可以将该连接添加到 `cfg.Database.Connections` 中：

```go
// bootstrap/app.go
package bootstrap

import (
	laravel "go.laravel.com"
	"go.laravel.com/config"
)

func Options() laravel.Options {
	return laravel.Options{
		Configure: configure,
		// ...
	}
}

func configure(cfg *config.Config, env *config.Env) {
	cfg.Database.Connections = map[string]config.Connection{
		"reporting": {URL: env.String("REPORTING_DATABASE_URL", "")},
	}
}
```

当 `configure` 运行时，`cfg` 中已经包含了来自 `DATABASE_URL` 的默认连接，以及你的环境所设置的所有其他配置。[数据库指南](/go/docs/0.x/database#using-more-than-one-database)详细介绍了数据库连接的相关内容。

Laravel 在你的测试中也会基于[测试配置](#configuration-in-tests)运行 `configure`，从而使你的测试拥有与应用程序相同的数据库连接和存储磁盘。

<a id="reading-environment-variables" name="reading-environment-variables"></a>
### 读取环境变量

`configure` 函数通过其 `env` 参数读取变量。当变量未设置或为空（例如 `REPORTING_DATABASE_URL=`）时，`String`、`Int` 和 `Bool` 方法会返回你提供的默认值。`List` 则会将以逗号分隔的值拆分为字符串切片：

```go
lifetime := env.Int("SESSION_LIFETIME", 120)
domain := env.String("SESSION_DOMAIN", "")
key := env.Require("STRIPE_KEY")
roles := env.List("ADMIN_ROLES") // ADMIN_ROLES=admin,editor gives ["admin", "editor"]
```

对于应用程序启动时不可或缺的变量，请使用 `Require`；如果未设置该变量，Laravel 会在启动时将其与其他所有无效变量一并报告。

对于具有自定义类型的设置（例如时间长度），`env.Value` 接受一个用于解析变量文本的函数：

```go
timeout := env.Value("REPORTING_TIMEOUT", 10*time.Second, time.ParseDuration)
```

当某个变量的值无效时（例如 `APP_DEBUG=maybe`），应用程序将拒绝启动，并列出所有问题，包括你自己的代码所读取的变量中存在的问题：

```text
config: APP_DEBUG is set to "maybe", which isn't true or false
config: SERVER_PORT is set to "http", which isn't a port from 1 to 65535
```

<a id="accessing-configuration-values" name="accessing-configuration-values"></a>
### 访问配置值

你可以在应用程序的任何位置（例如在处理器、中间件、任务或命令中），通过将代码接收到的[上下文（Context）](/go/docs/0.x/context)传给 `config.From` 来读取配置。框架的每个部分都有各自的配置段，例如 `App`、`Session` 或 `Mail`，而每个设置都是其中的一个字段。在处理器中，直接传入请求即可：

```go
package welcome

import (
	"go.laravel.com/config"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	return web.Text("Welcome to " + config.From(r).App.Name)
}
```

你为应用程序自身添加的设置（例如 Stripe 密钥）则保存在应用的服务中，如[自定义设置](#your-own-settings)所述。

用于注册[路由](/go/docs/0.x/routing)和[自定义中间件](/go/docs/0.x/middleware#customizing-the-defaults)的函数是个例外。它们在 Laravel 构建应用程序期间、任何请求到达之前运行，因此没有可传递给 `config.From` 的上下文（Context）。相反，它们会接收配置作为第二个参数。此时配置已经构建完成，因此路由函数可以利用它来决定要注册哪些路由，例如仅希望在本地机器上启用的路由：

```go
// routes/web.go
func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/", welcome.Show)

	if cfg.App.Env == config.Local {
		route.Get("/mail-preview", mailpreview.Show)
	}
}
```

所有请求共享同一个 `config.Config`，因此在应用程序构建完成后请将其视为只读。如果某个处理器修改了其中的字段，也会同时改变所有其他请求的设置。
<a id="your-own-settings" name="your-own-settings"></a>
## 自定义设置

当你的应用调用 Stripe 等第三方服务时，需要提供该服务的密钥，可能还需要该服务自身的一些配置，例如等待响应的超时时间。请从 Laravel 读取的同一环境中读取这些设置，这样它们在本地机器上会来自 `.env`，在服务器上则会来自进程的环境变量。

Laravel 会将该环境传递给 `services.New`，即 `services/services.go` 中用于构建应用[服务](/go/docs/0.x/services)的函数。请在构建使用某项设置的服务时读取该设置。对于少数没有专用客户端的设置，你可以直接在 `services/services.go` 中定义一个小型结构体，向 `Services` 添加一个字段，并从环境中为其赋值：

```go
// services/services.go
package services

import (
	"context"
	"time"

	laravel "go.laravel.com"
	"go.laravel.com/config"
)

type Services struct {
	Stripe Stripe
}

type Stripe struct {
	// Key is Stripe's secret key.
	Key string
	// Timeout is how long to wait for Stripe before giving up.
	Timeout time.Duration
}

func New(env *config.Env, app *laravel.App) Services {
	return Services{
		Stripe: Stripe{
			Key:     env.String("STRIPE_KEY", ""),
			Timeout: time.Duration(env.Int("STRIPE_TIMEOUT", 10)) * time.Second,
		},
	}
}

func From(ctx context.Context) *Services {
	return laravel.ServicesOf[*Services](ctx)
}
```

新建的应用中已经包含了 `From` 函数，用于从上下文（Context）中返回你的服务。`env` 参数拥有与 `configure` 相同的[方法](#reading-environment-variables)。如果某个变量包含它们无法读取的值（例如 `STRIPE_TIMEOUT=soon`），你的应用将拒绝启动并列出具体问题。一旦某个集成发展成拥有独立完整客户端的服务，请将其移至单独的包中，并在 `services.New` 中进行装配，具体做法请参考服务指南中关于[随着应用增长组织服务](/go/docs/0.x/services#organizing-services-as-your-application-grows)一节。

`Timeout` 字段展示了如何读取时间长度。环境变量保存的是纯文本，因此 `time.Second` 表示 `STRIPE_TIMEOUT=30` 代表 30 秒。如果未设置该变量，超时时间则为 10 秒。该字段始终保存一个 `time.Duration` 值，你可以像下面的处理器那样，直接将其传递给 [HTTP 客户端](/go/docs/0.x/http-client)。

要在处理器中使用你的设置，请将请求传递给 `services.From`：

```go
package payments

import (
	"net/url"

	"go.laravel.com/httpclient"
	"go.laravel.com/web"

	"app/services"
)

func Store(r *web.Request) *web.Response {
	stripe := services.From(r).Stripe

	_, err := httpclient.Token(stripe.Key).
		Timeout(stripe.Timeout).
		Form(url.Values{"amount": {"2000"}, "currency": {"usd"}}).
		Post(r, "https://api.stripe.com/v1/payment_intents")
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

在其他位置（例如[任务](/go/docs/0.x/queues#services-in-jobs)或命令中），请传递代码接收到的 `ctx`：

```go
key := services.From(ctx).Stripe.Key
```

> [!NOTE]
> 请为 `STRIPE_KEY` 等密钥设置空字符串作为默认值，并让使用它的代码在值为空时返回一个包含该变量名的错误。不要在缺少密钥时让 `services.New` 失败：Laravel 会为每个命令构建你的服务，因此在新克隆的仓库尚未创建 `.env` 文件时，`key:generate` 会在创建文件之前就运行失败。

<a id="debug-mode" name="debug-mode"></a>
## 调试模式

`APP_DEBUG` 控制发生错误时向用户展示多少信息。开启调试模式后，服务器错误的[错误页面](/go/docs/0.x/errors#debug-mode)会显示错误消息、错误类型以及 panic 的堆栈信息；关闭调试模式后，页面只会显示 "Server Error"。调试模式还支持在不重启的情况下感知视图的更改。你应用中的 `.env.example` 为本地开发默认开启了调试模式。

> [!WARNING]
> 在生产环境中请务必将 `APP_DEBUG` 设置为 `false`。调试页面可能会向用户暴露有关你应用的敏感信息。

<a id="the-base-path" name="the-base-path"></a>
## 基础路径

你的应用将文件保存在 `public` 和 `storage` 目录中。要构建指向这两个目录中某个文件的路径，请使用 `App` 配置节的 `StoragePath` 和 `PublicPath` 方法，它们会将传入的参数拼接到对应目录之后：

```go
app := config.From(ctx).App

invoice := app.StoragePath("app", "invoices", "1234.pdf")
logo := app.PublicPath("images", "logo.svg")
```

Laravel 会在应用的基础路径中查找这些目录，并基于该路径解析你传递给 [`web.File` 和 `web.Download`](/go/docs/0.x/responses#files) 的相对路径。在开发阶段，无论你从哪个目录运行 `laravel` 或 `go test`，基础路径都是包含 `go.mod` 文件的目录。部署后的二进制文件旁没有 `go.mod` 文件，因此其基础路径是你启动该二进制文件时所在的目录。

如果进程管理器从其他位置启动你的二进制文件，请将 `APP_BASE_PATH` 设置为包含 `public` 和 `storage` 目录的路径：

```ini
APP_BASE_PATH=/var/www/app
```

你可以在服务器环境变量或 `.env` 文件中设置 `APP_BASE_PATH`。Laravel 仍然会从包含 `go.mod` 的目录（或启动已部署二进制文件时所在的目录）读取 `.env`，而不是从基础路径读取。

<a id="configuration-in-tests" name="configuration-in-tests"></a>
## 测试中的配置

每个测试都会获得一份独立的配置，因此在某个测试中修改设置绝不会影响其他测试。测试会读取你的 `.env` 文件（如果存在 `.env.testing` 则读取它），并应用 `tests/tests.go` 中的覆盖设置。[测试指南](/go/docs/0.x/testing#configuring-your-tests)列出了新建应用默认启用的覆盖设置。

要为单个测试修改变量，请将 `laraveltest.Env` 传递给 `tests.New`。它同时适用于 Laravel 的设置以及你的[自定义设置](#your-own-settings)。例如，下面的测试会检查欢迎页面是否显示了应用名称：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/laraveltest"

	"app/tests"
)

func TestTheWelcomePageShowsTheApplicationName(t *testing.T) {
	client := tests.New(t, laraveltest.Env(map[string]string{
		"APP_NAME": "Bookings",
	}))

	client.Get("/").AssertOK().AssertProp("name", "Bookings")
}
```

`laraveltest.Env` 只会修改你指定的变量，其余所有设置都会保留 `.env` 和 `tests/tests.go` 中的值。
