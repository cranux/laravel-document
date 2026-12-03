# 目录结构

- [简介](#introduction)
- [根目录](#the-root-directory)
    - [`resources` 目录](#the-resources-directory)
    - [`storage` 目录](#the-storage-directory)
    - [`tests` 目录](#the-tests-directory)
- [应用的包](#your-applications-packages)
    - [配置应用](#configuring-your-application)
    - [路由、处理器与中间件](#routes-handlers-and-middleware)
    - [模型](#models)
    - [服务与设置](#services-and-settings)
    - [控制台命令与任务调度](#console-commands-and-the-schedule)
    - [事件与监听器](#events-and-listeners)
    - [任务](#jobs)
    - [添加自己的包](#adding-your-own-packages)

<a id="introduction" name="introduction"></a>
## 简介

新建的 Laravel 应用已经为你的路由、处理器、模型和页面组件安排好了存放位置，这样你、你的队友以及与你协作编写代码的智能体都能清楚地知道每个部分该去哪里找。

在开发过程中，会出现一些被 Git 忽略的路径：`go build` 生成的 `app` 二进制文件、`node_modules/`、Vite 构建并输出到 `public/build/` 的资源文件、`bootstrap/ssr/` 中的 SSR 构建产物，以及你的 `.env` 文件。

<a id="the-root-directory" name="the-root-directory"></a>
## 根目录

| 路径 | 包含内容 |
| --- | --- |
| `go.mod`、`go.sum` | 你的模块名称及其依赖项（包括 Laravel）。 |
| `main.go` | 程序的入口文件，负责构建并运行你的应用。 |
| `.env` | 你的[环境配置](/go/docs/0.x/configuration#environment-configuration)，例如数据库 URL 和加密密钥。 |
| `package.json` | 前端依赖项以及 npm 脚本，例如 `npm run dev`。 |
| `vite.config.ts` | Vite 配置：包含插件、前端入口点，以及 `npm run check` 所应用的格式化和代码检查规则。 |
| `database/migrations/` | 你的[数据库迁移](/go/docs/0.x/migrations)，每次变更对应一个 Go 文件。 |
| `database/schema/` | 你的[架构文件](/go/docs/0.x/migrations#squashing-migrations)，在合并数据库迁移时由 `schema:dump` 写入。 |
| `database/seeders/` | 你的[数据填充器](/go/docs/0.x/seeding)，用于向数据库填充数据行。 |
| `database/factories/` | 你的[模型工厂](/go/docs/0.x/factories)，用于为测试和数据填充器生成带有模拟数据的模型。 |
| `bootstrap/`、`routes/`、`handlers/`、`models/` 等 | 你的应用的 [Go 包](#your-applications-packages)。 |
| `resources/` | 你的[前端源码](#the-resources-directory)（例如页面组件和样式）以及视图文件。 |
| `public/` | 应用直接按原样提供访问的文件，例如 `favicon.ico` 和 `public/build/` 中的资源文件。 |
| `storage/` | [应用在运行时写入的文件](#the-storage-directory)，例如上传文件和日志。 |
| `bootstrap/ssr/` | 由 `npm run build:ssr` 构建的[服务端渲染](/go/docs/0.x/inertia#server-side-rendering)产物。 |
| `tests/` | 你的[测试](#the-tests-directory)。 |

`go.mod` 将你的模块命名为 `app`，因此各包之间会通过以 `app` 开头的路径互相导入，例如 `app/models`。你新增的目录（例如 `billing`）就会成为 `app/billing` 包。

<a id="the-resources-directory" name="the-resources-directory"></a>
### `resources` 目录

`resources` 目录包含你的前端源码（由 Vite 构建到 `public/build/`）以及视图文件：

| 路径 | 包含内容 |
| --- | --- |
| `resources/js/app.tsx` | 前端入口文件，负责启动 Inertia。 |
| `resources/js/pages/` | 你的 [Inertia](/go/docs/0.x/inertia) 页面组件。处理器会按名称渲染组件，因此 `inertia.Render("Welcome", ...)` 会渲染 `Welcome.tsx`；`Error.tsx` 则用于渲染应用的[错误页面](/go/docs/0.x/inertia#error-pages)。 |
| `resources/views/app.html` | [根视图](/go/docs/0.x/inertia#the-root-view)，即所有页面在其中渲染的 HTML 文档。你的其他[视图](/go/docs/0.x/views)也存放在 `resources/views` 中。 |
| `resources/css/app.css` | 样式文件，在其中引入了 Tailwind。 |
| `resources/images/` | 页面导入的图片文件。Vite 会将它们与其他资源一起打包。 |
| `resources/resources.go` | 包含 `Views` 变量，用于将 `resources/views` 嵌入到二进制文件中，从而实现单文件部署。 |

<a id="the-storage-directory" name="the-storage-directory"></a>
### `storage` 目录

`storage` 目录存放应用写入的文件，Git 会忽略其中的内容。`storage/app/` 用于保存应用需要保留的文件，例如用户上传的文件。`public` [磁盘](/go/docs/0.x/filesystem)将文件存储在 `storage/app/public` 中，Laravel 会通过 `/storage` [对外提供访问](/go/docs/0.x/filesystem#the-public-disk)，因此用户可以通过 `/storage/avatars/1.png` 下载存储在 `avatars/1.png` 的头像。`local` 磁盘则将私有文件保存在 `storage/app/private` 中。

在生产环境中，通常建议改用对象存储来保存上传文件，这样每台服务器都能访问到相同的文件，并且在重新部署后文件也不会丢失。[Laravel Cloud Object Storage](/go/docs/0.x/filesystem#laravel-cloud-object-storage) 无需额外安装任何组件即可开箱即用；你也可以通过在 `.env` 文件中填写 `AWS_*` 变量来使用任何[兼容 S3 的磁盘](/go/docs/0.x/filesystem#s3-compatible-disks)。

`storage/logs/` 存放 `daily` [日志通道](/go/docs/0.x/logging#channels)的文件。新建的应用会将日志输出到标准错误流，同时也会在此处按天将警告和错误写入对应日期的文件。

<a id="the-tests-directory" name="the-tests-directory"></a>
### `tests` 目录

`tests` 目录存放你的[测试](/go/docs/0.x/testing)。测试位于 `tests/feature` 目录下的 `feature_test` 包中，因此它们会像其他包一样通过路径导入你的应用包，例如 `app/models` 和 `app/tests`。新应用默认包含两个测试：`welcome_test.go` 用于测试欢迎页，`api_test.go` 用于测试 `/api/version` 路由。你可以使用 `go test ./...` 来运行它们。如[刷新数据库](/go/docs/0.x/testing#refreshing-the-database)中所述，这些测试需要 PostgreSQL 数据库。

<a id="your-applications-packages" name="your-applications-packages"></a>
## 应用的包

应用中的大部分代码都存放在根目录下的各个 Go 包中。每个包负责存放一类代码，例如 `routes` 存放路由文件，`models` 存放模型。

<a id="configuring-your-application" name="configuring-your-application"></a>
### 配置应用

`bootstrap/app.go` 用于配置你的应用。其中的 `Options` 函数指定了路由文件、视图、[数据库驱动](/go/docs/0.x/database#drivers)以及各项服务，并为 Web 路由添加了[会话认证](/go/docs/0.x/authentication)和 [Inertia 中间件](/go/docs/0.x/inertia#the-inertia-middleware)。它还会收集其他包维护的列表，例如 `migrations.All` 和 `commands.All`。每当需要[修改默认中间件](/go/docs/0.x/middleware#customizing-the-defaults)或[自定义错误处理](/go/docs/0.x/errors#customizing-the-error-handler)时，你都会回到这个文件。

`main.go` 通过 `laravel.Run(bootstrap.Options())` 运行该配置。在不带参数时，它会启动你的应用服务；当传入命令名称（例如 `laravel migrate`）时，则会运行对应的[控制台命令](/go/docs/0.x/console)。

`tests/tests.go` 基于同一个 `Options` 函数启动，从而确保测试运行的就是你实际发布的应用。它的 `New` 函数通过 `laraveltest.Env` 应用测试环境的覆盖配置，并添加 `laraveltest.RefreshDatabase`，为每个测试分配独立的数据库。测试会调用 `tests.New(t)`，因此如[配置测试](/go/docs/0.x/testing#configuring-your-tests)中所述，你可以在这里添加仅用于测试的覆盖项和选项。

<a id="routes-handlers-and-middleware" name="routes-handlers-and-middleware"></a>
### 路由、处理器与中间件

`routes` 目录存放路由文件。大多数路由都应放在 `web.go` 中，这些路由会在会话、加密 Cookie、[CSRF 保护](/go/docs/0.x/csrf)和 Inertia 的支持下运行。`api.go` 中的路由是无状态的，Laravel 会为其 URI 自动加上 `/api` 前缀，因此 `api.go` 中的 `/version` 路由会响应 `/api/version` 请求。`channels.go` 用于决定谁可以订阅私有和在线状态[事件广播频道](/go/docs/0.x/broadcasting)。如需了解更多，请参阅路由指南中关于[默认路由文件](/go/docs/0.x/routing#the-default-route-files)的章节。

路由指向[处理器](/go/docs/0.x/handlers)，即 `handlers` 目录中将请求转换为响应的函数。建议为每个资源创建独立的包，例如为列表、详情和保存文章的路由创建 `handlers/posts`，这样路由文件就可以写为 `posts.Index` 和 `posts.Store`。新应用默认包含 `welcome` 包，其中的 `Show` 处理器负责渲染欢迎页。

应用中没有专门用于存放[中间件](/go/docs/0.x/middleware)的包。请将每个中间件放在它所属功能的包中，例如将 `billing.Subscribed` 放在 `app/billing` 中。如果你自己创建一个名为 `middleware` 的包，它会与 Laravel 的 `middleware` 包重名，导致同时使用两者的每个文件都需要设置导入别名。`bootstrap/app.go` 中的 `share` 函数会向每个页面[共享数据](/go/docs/0.x/inertia#shared-data)，例如应用名称和一次性闪存状态消息。

<a id="models" name="models"></a>
### 模型

`models` 目录存放你的[模型](/go/docs/0.x/models)。模型是一个用于读写特定数据库表的结构体。新应用默认在 `models/user.go` 中包含一个对应 `users` 表的 `User` 模型，[认证](/go/docs/0.x/authentication)系统会使用它来完成用户登录。
<a id="services-and-settings" name="services-and-settings"></a>
### 服务与设置

大多数设置都来自你的 `.env` 文件，因此新建的应用程序没有任何配置文件。当你需要更改环境变量无法表达的内容（例如添加存储磁盘）时，可以按照[更改 Laravel 的配置](/go/docs/0.x/configuration#changing-laravels-configuration)中的说明，在 `bootstrap/app.go` 的选项中添加一个 `Configure` 函数。

你的处理器和任务通常会共享一个基于[你自己的设置](/go/docs/0.x/configuration#your-own-settings)一次性构建的服务，例如支付服务商的客户端。`services/services.go` 负责存放这些内容：`Services` 结构体、用于构建它的 `New` 函数，以及用于从上下文（Context）中返回它的 `From` 函数。该结构体初始为空。例如，要添加一个账单客户端，只需为其添加一个字段并在 `New` 中设置该字段即可：

```go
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

这里的 `app/billing` 代表你自己的包。Laravel 会在构建应用程序时调用一次 `New`，而[处理器](/go/docs/0.x/handlers#handlers-with-dependencies)可以通过 `services.From(r).Billing` 获取该客户端。请让 `services/services.go` 专注于装配你的依赖项，并将各个集成放入各自的包中，而不是把所有实现都放在 `services/` 里。要进一步了解如何组织服务、避免循环导入，以及如何将无状态的领域逻辑保留在普通函数中，请参阅[服务指南](/go/docs/0.x/services)。

`services` 之所以是一个独立的包，是因为 `bootstrap` 会导入你的处理器和任务。如果某个任务为了获取服务而导入 `bootstrap`，Go 会因循环导入而拒绝编译。

> [!WARNING]
> 每个请求都会共享 `New` 所构建的服务，因此每个服务都必须能够在多个 goroutine 中并发安全地使用。请将每个请求独有的值（例如已登录用户）作为参数传递给服务的方法，而不是将它们保存在服务的字段中。

<a id="console-commands-and-the-schedule" name="console-commands-and-the-schedule"></a>
### 控制台命令与任务调度

`commands` 目录存放你的[控制台命令](/go/docs/0.x/console#writing-commands)。`commands.go` 会在 `All` 中列出这些命令，而 `schedule.go` 则存放你的[调度计划](/go/docs/0.x/scheduling)，其中默认包含一个每小时运行一次 `inspire` 的示例。

应用程序初始在 `inspire.go` 中附带了一个示例 `inspire` 命令，当你运行 `laravel inspire` 时，它会打印一句励志名言。它仅用于展示命令的结构形态，因此一旦你编写了自己的命令，就可以将其删除。同时，请记得从 `commands.go` 的 `All` 中移除 `&Inspire{}`，并删除 `schedule.go` 中对应的条目。

<a id="events-and-listeners" name="events-and-listeners"></a>
### 事件与监听器

`events` 目录存放你的[事件](/go/docs/0.x/events)。事件是一个用于描述应用程序所执行动作的结构体，例如 `OrderPlaced`。`listeners` 目录存放响应这些事件的函数，并在 `listeners.go` 的 `All` 中列出它们。例如，`SendOrderConfirmation` 监听器可能会向每位客户发送一封包含收据的电子邮件。你的应用程序初始在 `events/example.go` 中提供了一个 `ExampleEvent`，在 `listeners/example.go` 中提供了一个 `HandleExample` 监听器，一旦你编写了自己的事件和监听器，就可以将它们删除。

<a id="jobs" name="jobs"></a>
### 任务

`jobs` 目录存放你的[队列任务](/go/docs/0.x/queues#creating-jobs)，`jobs.go` 会在 `All` 中列出每种任务类型的一个值。该列表初始为空，每当你使用 `laravel make:job` 创建任务时，它都会将新生成的任务添加到 `jobs.All` 中。

<a id="adding-your-own-packages" name="adding-your-own-packages"></a>
### 添加你自己的包

随着应用程序的不断发展，你会编写一些应用程序尚未为其设立专属包的代码。请为每种类型的代码建立独立的包。以下是常见的包：

| 包 | 存放内容 |
| --- | --- |
| `features/` | 你的[功能开关](/go/docs/0.x/feature-flags#defining-features)。 |
| `mails/` | 你的[邮件类](/go/docs/0.x/mail#writing-mailables)。 |
| `notifications/` | 你的[通知](/go/docs/0.x/notifications#writing-notifications)。 |
| `policies/` | 你的[授权策略](/go/docs/0.x/authorization#writing-policies)。 |

请根据包所提供的功能来命名每个包（例如包含 `billing.Charge` 函数的 `billing`），而不要根据它所包含的代码类型来命名（例如 `util`）。请将这些包放在根目录而不是 `internal` 目录中，因为不会有其他模块导入你的应用程序。

Laravel 不会自动扫描你的目录，因此它只会运行 `bootstrap.Options` 中列出的代码。邮件类或授权策略无需在此列出，因为它们由你自己的代码直接调用。但任务、监听器、命令或功能开关则需要列出，即使它们位于你自己的独立包中也是如此。下面这个 `FulfillOrder` 任务位于你的 `store` 包中，因此 `jobs.All` 会从该包中将其列出：

```go
// jobs/jobs.go
package jobs

import "app/store"

var All = []any{
	store.FulfillOrder{},
}
```

> [!WARNING]
> 如果你忘记列出某个任务，在分发该任务时会返回一个错误，提示你将其添加到列表中。但如果你忘记列出某个监听器，Laravel 永远不会调用该监听器，而且也不会给出任何警告。
