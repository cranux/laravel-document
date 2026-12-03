# 部署

- [简介](#introduction)
- [构建生产版本](#building-for-production)
- [服务器上的文件](#what-goes-on-the-server)
- [环境配置](#environment-configuration)
- [运行服务器](#running-the-server)
    - [优雅停止](#stopping-gracefully)
    - [置于负载均衡器之后](#behind-a-load-balancer)
    - [健康检查](#health-checks)
    - [限制连接数](#limiting-connections)
- [运行数据库迁移](#running-migrations)
- [队列工作进程与调度器](#queue-workers-and-the-scheduler)
- [部署到 Laravel Cloud](#deploying-to-laravel-cloud)

<a id="introduction" name="introduction"></a>
## 简介

当你准备好将应用面向真实用户发布时，需要为生产环境构建应用、为其配置生产环境，并保持服务器、队列工作进程和调度器持续运行。本指南将逐步介绍每个环节。如果你完全不想管理服务器，可以直接跳至 [Laravel Cloud](#deploying-to-laravel-cloud)——这是发布和扩展 Laravel Go 应用最快的方式。

<a id="building-for-production" name="building-for-production"></a>
## 构建生产版本

你的应用会编译为单个二进制文件，其中已内置数据库迁移、数据填充和[视图](/go/docs/0.x/views)。请先构建前端资源，再构建二进制文件：

```shell
npm run build
go build -o app .
```

`go build` 会将二进制文件写入应用目录中的 `app`。如果你的服务器运行的操作系统或处理器架构与本地开发机不同（例如你在 Mac 上开发，而服务器是 x86 架构的 Linux），请在构建时设置 `GOOS` 和 `GOARCH`：

```shell
GOOS=linux GOARCH=amd64 go build -o app .
```

如果你使用了 Inertia 的[服务端渲染](/go/docs/0.x/inertia#server-side-rendering)，请改用 `npm run build:ssr` 进行构建，并在生产环境中设置 `INERTIA_SSR=true`。

<a id="what-goes-on-the-server" name="what-goes-on-the-server"></a>
## 服务器上的文件

二进制文件中包含了你的 Go 代码和视图，但应用在运行时仍会读取几个目录。请将以下目录放在服务器上与二进制文件同级的位置：

- `public/`，存放 `npm run build` 写入 `public/build/` 的前端资源
- `storage/`，供应用写入数据，例如上传文件和日志文件
- `bootstrap/ssr/`，如果你使用了服务端渲染

请从应用目录（即包含 `public/` 和 `storage/` 的目录）启动该二进制文件。如果你的进程管理器从其他位置启动它，请将 [`APP_BASE_PATH`](/go/docs/0.x/configuration#the-base-path) 设置为你的应用目录。

> [!NOTE]
> 本地的 `storage/` 目录仅属于单台服务器，许多托管平台在每次部署时都会清空该目录。在生产环境中，请改用 [Laravel Cloud 对象存储](/go/docs/0.x/filesystem#laravel-cloud-object-storage)或[兼容 S3 的磁盘](/go/docs/0.x/filesystem#s3-compatible-disks)来保存上传文件。

<a id="environment-configuration" name="environment-configuration"></a>
## 环境配置

生产环境需要有独立的配置，可以放在应用目录中的 `.env` 文件里，也可以通过主机环境变量来设置。当两者同时设置了同一变量时，Laravel 会优先使用主机的值。至少需要设置以下几项：

```ini
APP_ENV=production
APP_DEBUG=false
APP_KEY=base64:...
APP_URL=https://example.com
DATABASE_URL=postgres://app:secret@db.internal/example
```

生产环境请使用与本地开发机不同的密钥。在 [Laravel Cloud](#deploying-to-laravel-cloud) 上，Cloud 会为每个环境生成独立的密钥。在你自己的服务器上，可以使用 `./app key:generate --show` 生成密钥。随着应用的不断扩展，你可以参考[配置指南](/go/docs/0.x/configuration)，了解如何添加自定义配置并在代码的任意位置读取它们。

> [!WARNING]
> 在生产环境中务必将 `APP_DEBUG` 设置为 `false`。如果开启了调试模式，服务器错误页面会将错误消息以及 panic 堆栈信息直接展示给所有访问者。

<a id="running-the-server" name="running-the-server"></a>
## 运行服务器

不带任何参数运行二进制文件即可启动应用服务：

```shell
./app
```

服务器默认监听 `127.0.0.1:8000`，仅本地机器可以访问。在容器中，或任何需要接受来自其他机器连接的场景下，请改为监听所有网络接口：

```ini
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

请在进程管理器（如 systemd 或容器平台）下运行服务器，使其能够随系统启动并在意外停止时自动重启。要部署新版本，只需替换二进制文件并重启进程即可。

<a id="stopping-gracefully" name="stopping-gracefully"></a>
### 优雅停止

当进程管理器发送 `SIGTERM` 停止旧服务器（或你按下 Ctrl+C）时，Laravel 会停止接受新连接，并为正在处理的请求留出完成时间。服务器最多等待 20 秒。如需修改该超时限制，可将 `SERVER_SHUTDOWN_TIMEOUT` 设置为略小于进程管理器在强制终止进程前等待的秒数，从而让服务器先自行退出：

```ini
SERVER_SHUTDOWN_TIMEOUT=30
```

如果在超时时间耗尽时仍有请求正在运行，Laravel 会取消该请求的上下文（Context）并返回 `503` 响应。

在服务器停止期间，它会立即关闭[事件流](/go/docs/0.x/responses#event-streams)，以便浏览器重新连接到新服务器。你的 [ticks](/go/docs/0.x/tasks#ticks) 会停止启动新的运行，所有标记为 `RunOnShutdown` 的 tick 会在正在进行的请求和[后台工作](/go/docs/0.x/context#background-work)完成后再执行最后一次。

<a id="behind-a-load-balancer" name="behind-a-load-balancer"></a>
### 置于负载均衡器之后

大多数生产服务器都位于处理 HTTPS 的负载均衡器之后。请在 `bootstrap/app.go` 中告知 Laravel 信任该负载均衡器，这样 `r.IP()` 就能返回访客的真实地址，且应用生成的 URL 也会以 `https://` 开头：

```go
// bootstrap/app.go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Proxies = []string{"10.0.0.0/8"}
},
```

不确定该在列表中填写什么？中间件指南中的[信任代理](/go/docs/0.x/middleware#trusting-proxies)一节说明了应该列出哪些地址，以及何时可以安全地信任所有代理。

<a id="health-checks" name="health-checks"></a>
### 健康检查

负载均衡器和在线状态监控工具通常需要一种方式来判断应用是否正在运行。你的应用会在 `/up` 路径上响应请求，在应用启动完成后返回 `200` 状态码。请将负载均衡器的健康检查指向该 URL。如果 `/up` 与你的某个路由冲突，或者负载均衡器期望使用其他路径，[路由指南](/go/docs/0.x/routing#the-health-route)介绍了如何更改它。

<a id="limiting-connections" name="limiting-connections"></a>
### 限制连接数

默认情况下，Laravel 最多接受 8,192 个并发 TCP 连接（包括空闲的 keep-alive 连接和打开的[事件流](/go/docs/0.x/responses#event-streams)），以防止突发流量高峰或大量慢速客户端耗尽服务器内存。一旦达到该上限，新连接将等待直到有已打开的连接关闭。

默认值适用于大多数应用，不过你也可以通过 `SERVER_MAX_CONNECTIONS` 环境变量进行调整：

```ini
SERVER_MAX_CONNECTIONS=2048
```

在内存受限的服务器（如 512 MB 容器）上可以调低该上限，如果应用需要同时保持数千个长连接，则可以调高该上限。你也可以设置 `SERVER_MAX_CONNECTIONS=0` 来禁用此限制。

<a id="running-migrations" name="running-migrations"></a>
## 运行数据库迁移

请将运行[数据库迁移](/go/docs/0.x/migrations)作为每次部署的一部分，并在新版本开始处理请求之前执行。在生产环境中，`migrate` 运行前会要求确认，因此请在部署脚本中传入 `--force`：

```shell
./app migrate --force
```

如果你将应用部署到多台服务器，请在其中一台服务器或单个部署步骤中运行 `migrate`。Laravel 在迁移期间会持有数据库锁，因此即使两台服务器同时运行，每条数据库迁移也只会执行一次。在 [Laravel Cloud](#deploying-to-laravel-cloud) 上，只需将 `./app migrate --force` 添加到部署命令中，无论你有多少个实例，Cloud 在每次部署时都只会执行一次。

<a id="queue-workers-and-the-scheduler" name="queue-workers-and-the-scheduler"></a>
## 队列工作进程与调度器

如果你的应用会分发[队列任务](/go/docs/0.x/queues)，请在进程管理器下运行至少一个队列工作进程，与服务器进程并行：

```shell
./app queue:work
```

工作进程运行的是构建时编译的代码，因此在每次部署时，请像重启服务器一样重启工作进程。替换二进制文件后，运行 `./app queue:restart`。每个工作进程都会在完成当前正在执行的任务后退出，随后进程管理器会使用新的二进制文件重新启动每个工作进程。想了解更多信息，请查阅队列指南中的[在生产环境中运行工作进程](/go/docs/0.x/queues#running-workers-in-production)一节。

如果你的应用包含[定时任务](/go/docs/0.x/scheduling)，请添加一条每分钟运行一次调度器的 cron 条目：

```cron
* * * * * cd /path/to/app && ./app schedule:run >> /dev/null 2>&1
```

如果你的调度中包含[亚分钟级任务](/go/docs/0.x/scheduling#sub-minute-tasks)，请在替换二进制文件后运行 `./app schedule:interrupt`，这样已经在重复执行这些任务的 `schedule:run` 就会立即停止，而不会继续运行旧构建版本直到该分钟结束。
<a id="deploying-to-laravel-cloud" name="deploying-to-laravel-cloud"></a>
## 部署到 Laravel Cloud

[Laravel Cloud](https://laravel.com/cloud) 是由 Laravel 背后团队打造的全托管平台，也是发布与扩展 Laravel Go 应用的最佳方式。只需推送到 Git，Cloud 就会自动构建你的应用、执行数据库迁移，并在无停机时间的情况下发布新版本。

Cloud 为你接管生产环境中最难妥善处理的各个部分：

- 随流量变化自动扩展的[自动扩缩容](https://laravel.com/cloud/docs/compute#autoscaling)，以及在应用空闲时[缩容至零](https://laravel.com/cloud/docs/compute#scale-to-zero)，让你只需按实际使用量付费
- 为每个 Pull Request 提供[预览环境](https://laravel.com/cloud/docs/preview-environments)
- 托管的 [MySQL](https://laravel.com/cloud/docs/resources/databases/laravel-mysql) 与 [Postgres](https://laravel.com/cloud/docs/resources/databases/postgres) 数据库，以及 [Valkey](https://laravel.com/cloud/docs/resources/caches/valkey) 缓存
- [托管队列](https://laravel.com/cloud/docs/queues)，其工作进程会根据等待处理的任务数量自动扩展
- 内置的[任务调度器](https://laravel.com/cloud/docs/scheduled-tasks)负责执行你的定时任务，即使应用已缩容至零也能按时唤醒
- 用于存放应用文件的[对象存储](https://laravel.com/cloud/docs/resources/object-storage)
- 托管的 [WebSocket 服务器](https://laravel.com/cloud/docs/resources/websockets)
- 开箱即用的 HTTPS、全球[边缘网络](https://laravel.com/cloud/docs/network)、[日志](https://laravel.com/cloud/docs/logs)与[指标监控](https://laravel.com/cloud/docs/metrics/overview)，无需任何额外配置

你无需专门为 Cloud 配置 Laravel。应用在 Cloud 上启动时，会自动监听 Cloud 分配的地址和端口，因此无需设置 `SERVER_HOST` 或 `SERVER_PORT`，并且它会自动[信任 Cloud 的代理](/go/docs/0.x/middleware#trusting-proxies)。Cloud 还会为每个环境生成独立的 `APP_KEY`。创建 Cloud 环境时，将前端构建和 Go 构建命令添加到构建命令中，并将数据库迁移命令添加到部署命令中：

```shell
# Build commands
npm ci && npm run build
go build -o app .

# Deploy commands
./app migrate --force
```

Cloud 会运行你的二进制文件来为应用提供服务。对于队列任务，请设置 `QUEUE_CONNECTION=cloud` 以使用 Cloud 的[托管队列](/go/docs/0.x/queues#laravel-cloud)。对于[事件广播](/go/docs/0.x/broadcasting)，请使用 Cloud 托管的 Reverb，而不要在生产环境中运行本地的 [`reverb:start`](/go/docs/0.x/websockets) 服务器。

应用日志、定时任务输出以及上报的服务器错误都会自动流式传输到 Cloud 的 [Logs](https://laravel.com/cloud/docs/logs) 页面。

Cloud 同样会运行你的[定时任务](/go/docs/0.x/scheduling)，无需手动管理任何 cron 条目。按照 Cloud 的[定时任务指南](https://laravel.com/cloud/docs/scheduled-tasks)说明，在环境对应的 App 集群中开启 **Scheduler** 开关，Cloud 就会每分钟执行一次 `schedule:run`。当你的环境运行多个实例时，请使用 [`OnOneRunner`](/go/docs/0.x/scheduling#running-on-one-runner) 标记只需运行一次的任务，并将 `CACHE_STORE` 设置为所有实例共享的存储，例如 `database`。

要部署你的第一个应用，请[开始使用 Laravel Cloud](https://laravel.com/cloud)。
