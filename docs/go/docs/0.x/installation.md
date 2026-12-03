# 安装

- [认识 Laravel](#meet-laravel)
- [创建应用](#creating-an-application)
    - [安装 Laravel CLI](#installing-the-laravel-cli)
    - [创建你的应用](#creating-your-application)
    - [数据库与数据库迁移](#databases-and-migrations)
    - [运行应用](#running-the-application)
- [在生产环境中运行](#running-in-production)
    - [健康检查](#health-checks)
- [部署到 Laravel Cloud](#deploying-to-laravel-cloud)
- [下一步](#next-steps)

<a id="meet-laravel" name="meet-laravel"></a>
## 认识 Laravel

> [!WARNING]
> Laravel for Go 目前处于 Beta 测试阶段。1.0 之前的版本可能会包含对 API 和配置的破坏性变更。

Laravel for Go 是一个全栈 Web 应用框架。它内置了每个 Web 应用所需的路由、中间件、会话、数据库工具、队列以及测试辅助工具，让你可以把精力集中于应用本身的业务逻辑。

Laravel 构建于 Go 标准库 `net/http` 之上，这为它奠定了坚实的基础：每个请求都在各自的 goroutine 中运行，因此等待数据库或其他服务的请求绝不会阻塞其余请求。你的应用本身就是一个 `http.Handler`，每个请求都内嵌了标准的 `*http.Request`，你还可以直接使用其他 Go 库提供的[处理器](/go/docs/0.x/handlers#standard-handlers)和[中间件](/go/docs/0.x/middleware#standard-middleware)。在此基础上，Laravel 提供了构建大型应用所需的各类全栈功能，涵盖身份认证、数据验证、队列、邮件、通知以及事件广播。

<a id="creating-an-application" name="creating-an-application"></a>
## 创建应用

在创建你的第一个 Laravel 应用之前，请先在机器上安装 Go、Node.js 和 Git。

Laravel 需要 Go 1.27 或更高版本。如果你尚未安装 Go，请从 [Go 官网](https://go.dev/dl/) 下载适用于你操作系统的安装程序。如果已经安装了 Go，请运行 `go version` 查看当前安装的版本。

应用的前端使用 Node.js 构建。请从 [Node.js 官网](https://nodejs.org/en/download) 下载 LTS 长期支持版本，该网站提供了适用于 macOS 和 Windows 的图形化安装程序。大多数机器已经预装了 Git。如果你的机器还没有安装，请从 [Git 官网](https://git-scm.com/downloads) 下载。

<a id="installing-the-laravel-cli" name="installing-the-laravel-cli"></a>
### 安装 Laravel CLI

Laravel CLI 用于创建新应用并运行应用的命令。在 macOS 和 Linux 上，可以使用以下命令进行安装：

```shell
curl -fsSL https://laravel.com/install.sh | sh
```

在 Windows 上，请在 PowerShell 中运行以下命令：

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://laravel.com/install.ps1 | iex"
```

安装程序会将 `laravel` 命令放入 `~/.laravel/bin` 并把该目录添加到你的 `PATH` 中，因此请打开一个新的终端后再使用它。当有新版本的 CLI 发布时，`laravel new` 会提醒你并询问是否为你更新。

#### 解决 PATH 冲突

[Laravel Herd](https://herd.laravel.com) 和早期基于 Composer 的 Laravel 安装器也提供了 `laravel` 命令。如果你安装了其中任何一个，请打开一个新终端并检查你的 Shell 最先找到的是哪个可执行文件：

```shell
laravel --version
```

输出结果应该以 `Laravel CLI` 开头。如果它打印的是另一个安装器的版本，说明在你的 `PATH` 中有其他目录排在 `~/.laravel/bin` 之前。在 macOS 和 Linux 上运行 `which -a laravel`，或在 Windows 的 PowerShell 中运行 `Get-Command laravel -All`，即可查看 `PATH` 中的每一个 `laravel` 可执行文件。

要在 macOS 和 Linux 上让新的 Laravel CLI 优先被找到，请将安装程序添加到 Shell 配置文件（例如 `~/.zshrc` 或 `~/.bashrc`）中的 `PATH` 行移动到所有 Herd 或 Composer `PATH` 条目的下方。如果你以前通过 Composer 安装了旧版安装器且不再需要它，也可以运行 `composer global remove laravel/installer` 将其移除。在 Windows 上，请在你的用户 `Path` 环境变量中将 `%USERPROFILE%\.laravel\bin` 移动到 Herd 或 Composer 目录的上方。然后打开一个新终端，再次运行 `laravel --version` 进行确认。

<a id="creating-your-application" name="creating-your-application"></a>
### 创建你的应用

现在使用 `laravel new` 创建你的应用。当它询问你想使用哪种语言时，选择 Go。如果你想跳过该问题（例如在脚本中使用时），可以传入 `--go` 参数：

```shell
laravel new example-app
cd example-app
```

CLI 会将新应用下载到 `example-app` 目录中，创建 `.env` 文件，安装前端依赖并完成编译，因此你的第一条命令可以立即启动运行。你的新应用已经预先配置好了 [Inertia](/go/docs/0.x/inertia)、React、TypeScript、Tailwind 和 [Vite Plus](https://viteplus.dev/)。

CLI 还会生成应用的加密密钥，并将其设为 `.env` 中的 `APP_KEY`。该密钥用于加密 Cookie 和会话，因此请妥善保密。如果日后需要更改，请遵循[密钥轮换指南](/go/docs/0.x/encryption#rotating-your-encryption-key)。

你的 `.env` 文件保存了在本地开发机与服务器之间会有所不同的设置，例如数据库 URL 和 API 密钥。由于它包含敏感信息，请不要将其提交到版本控制中。要了解有关 `.env` 以及 Laravel 从中读取的配置项的更多信息，请查阅[配置指南](/go/docs/0.x/configuration)。

> [!NOTE]
> 无论你的项目取什么名字，应用的 Go 模块名始终为 `app`，因此导入你自己的包时都以 `app/` 开头，例如 `app/models`。

<a id="databases-and-migrations" name="databases-and-migrations"></a>
### 数据库与数据库迁移

你的应用会将用户、队列任务和其他数据存储在数据库中，因此在启动应用之前请先配置好数据库。新应用默认使用 PostgreSQL，我们建议在开发时使用与生产环境计划相同的数据库，这样你的查询、数据库迁移和测试行为才能保持一致。默认情况下，你的 `.env` 文件会连接到名为 `laravel` 的本地 PostgreSQL 数据库：

```ini
DATABASE_URL=postgres://postgres@127.0.0.1/laravel
```

> [!NOTE]
> 如果你尚未在本地安装 PostgreSQL，可以使用 [DBngin](https://dbngin.com/)（macOS 和 Windows）或 [Postgres.app](https://postgresapp.com/)（macOS），只需点击几下即可启动本地 PostgreSQL 服务器。

如果你的 PostgreSQL 服务器使用了其他用户名、密码或端口，请修改此 URL 以匹配。要了解关于此设置的更多信息，请查阅数据库指南中的[配置](/go/docs/0.x/database#configuration)部分。然后，在你的应用目录中运行[数据库迁移](/go/docs/0.x/migrations)，以创建 `users`、`sessions` 和队列表：

```shell
laravel migrate
```

如果该数据库尚不存在，`migrate` 会提示是否为你创建它。

你也可以改用 SQLite、MySQL 或 MariaDB。在 `bootstrap/app.go` 中，将 `Drivers` 列表里的 `postgres.Driver` 替换为 `sqlite.Driver` 或 `mysql.Driver`，并导入对应驱动的包 `go.laravel.com/db/sqlite` 或 `go.laravel.com/db/mysql` 以替代 `db/postgres`。新应用的 `go.sum` 中只列出了 PostgreSQL 驱动的依赖项，因此需要运行 `go mod tidy` 来添加新驱动的依赖：

```shell
go mod tidy
```

然后将 `.env` 指向你的数据库：

```ini
DATABASE_URL=sqlite:storage/database.sqlite
```

应用首次连接时，Laravel 会自动创建 SQLite 文件。你应用的数据库迁移适用于所有受支持的数据库。

<a id="running-the-application" name="running-the-application"></a>
### 运行应用

接下来，使用 `laravel dev` 启动你的应用，它会同时启动你的应用、[队列工作进程](/go/docs/0.x/queues#running-the-worker)和 Vite Plus：

```shell
laravel dev
```

应用启动后，在浏览器中访问 `http://127.0.0.1:8000` 即可看到欢迎页面。当你修改 `.go` 文件或 `.env` 文件时，应用会自动重新编译并重启，服务器恢复后浏览器中的页面也会随之刷新。

Vite 运行期间，你对前端所做的修改会通过热重载即时显示在浏览器中；当你编辑 `resources/views/` 中的[视图](/go/docs/0.x/views#reloading-and-deploying-views)时，页面也会自动刷新。

你的应用还拥有自己的控制台命令，例如用于[列出路由](/go/docs/0.x/routing#listing-your-routes)的 `route:list`。你可以在应用目录或其任意子目录中通过 `laravel` 来运行这些命令。CLI 会先编译你的应用，并且仅在构建失败时才显示编译器的输出：

```shell
laravel route:list
```

要查看应用包含的所有命令，请运行 `laravel list`。

要检查前端的代码格式、Lint 规则和类型，请运行 `npm run check`。要自动应用可修复的问题，请运行 `npm run check:fix`。

<a id="running-in-production" name="running-in-production"></a>
## 在生产环境中运行

当你准备好测试应用在生产环境中的运行效果时，请停止 `laravel dev`，构建前端资源，并将应用编译为单个二进制文件，然后运行该二进制文件：

```shell
npm run build
go build -o app .
./app
```

如果你使用了 Inertia [服务端渲染](/go/docs/0.x/inertia#server-side-rendering)，请设置 `INERTIA_SSR=true` 并改用 `npm run build:ssr` 进行构建。然后与应用一起运行 `node bootstrap/ssr/app.js`。

当你准备将应用部署到服务器时，[部署指南](/go/docs/0.x/deployment)会逐步指导你完成构建、配置以及在生产环境中的运行。

> [!WARNING]
> 部署之前，请检查 `APP_ENV` 是否为 `production`，且 `APP_DEBUG` 是否为 `false`。在开启调试模式时，服务器错误页面会将错误信息以及 panic 的堆栈跟踪暴露给任何访问者。

<a id="health-checks" name="health-checks"></a>
### 健康检查

负载均衡器和在线状态监控工具通常需要一种方式来判断应用是否正在运行。你的应用会在 `/up` 路径响应这些健康检查请求，一旦应用启动完成，该路径就会返回 `200` 状态码。该路由的路径在 `bootstrap/app.go` 中设置，你可以在那里对其进行修改：

```go
Routes: laravel.Routes{
	Web:      routes.Web,
	API:      routes.API,
	Channels: routes.Channels,
	Health:   "/up",
},
```

将你的负载均衡器或监控服务指向此 URL 即可。要了解健康检查路由是如何响应的，请查阅路由指南中的[健康检查路由](/go/docs/0.x/routing#the-health-route)部分。
<a id="deploying-to-laravel-cloud" name="deploying-to-laravel-cloud"></a>
## 部署到 Laravel Cloud

当你准备好将 Laravel Go 应用面向真实用户发布时，[Laravel Cloud](https://laravel.com/cloud) 是最佳的运行平台。Laravel Cloud 是由 Laravel 官方团队打造的完全托管部署平台。它会在你每次向 Git 推送代码时自动部署应用，并提供以下特性：

- 根据流量自动调整的[自动扩缩容](https://laravel.com/cloud/docs/compute#autoscaling)，以及在应用空闲时[缩容至零](https://laravel.com/cloud/docs/compute#scale-to-zero)，让你只需为实际使用的资源付费
- 为每个 Pull Request 提供[预览环境](https://laravel.com/cloud/docs/preview-environments)
- 托管的 [MySQL](https://laravel.com/cloud/docs/resources/databases/laravel-mysql) 和 [Postgres](https://laravel.com/cloud/docs/resources/databases/postgres) 数据库，以及 [Valkey](https://laravel.com/cloud/docs/resources/caches/valkey) 缓存
- [托管队列](https://laravel.com/cloud/docs/queues)，其工作进程会根据等待处理的任务数量自动扩缩
- 用于存储应用文件的[对象存储](https://laravel.com/cloud/docs/resources/object-storage)
- 托管的 [WebSocket 服务器](https://laravel.com/cloud/docs/resources/websockets)

要部署你的应用，请[开始使用 Laravel Cloud](https://laravel.com/cloud)。

<a id="next-steps" name="next-steps"></a>
## 下一步

现在你的应用已经运行起来了，你可能会想知道接下来该学习什么。可以从以下指南开始，了解 Laravel 应用各部分是如何协同工作的：

- [开发](/go/docs/0.x/development)
- [配置](/go/docs/0.x/configuration)
- [目录结构](/go/docs/0.x/structure)
- [请求生命周期](/go/docs/0.x/lifecycle)
- [上下文（Context）](/go/docs/0.x/context)

当你熟悉了基础知识后，就可以开始正式构建应用了。以下指南将带你逐步了解大多数应用最先用到的核心功能——从定义路由、验证输入到存储数据和编写测试：

- [路由](/go/docs/0.x/routing)
- [验证](/go/docs/0.x/validation)
- [数据库](/go/docs/0.x/database)
- [模型](/go/docs/0.x/models)
- [Inertia](/go/docs/0.x/inertia)
- [测试](/go/docs/0.x/testing)
