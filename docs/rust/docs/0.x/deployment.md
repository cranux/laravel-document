# 部署

- [简介](#introduction)
- [生产环境构建](#building-for-production)
- [服务器部署文件](#what-goes-on-the-server)
- [环境配置](#environment-configuration)
- [运行服务器](#running-the-server)
    - [优雅停机](#stopping-gracefully)
    - [置于负载均衡器之后](#behind-a-load-balancer)
    - [健康检查](#health-checks)
    - [限制连接数](#limiting-connections)
- [运行数据库迁移](#running-migrations)
- [队列工作进程与调度器](#queue-workers-and-the-scheduler)
- [部署到 Laravel Cloud](#deploying-to-laravel-cloud)

<a id="introduction" name="introduction"></a>
## 简介

当你准备好将应用面向真实用户上线时，你需要为生产环境构建应用、为其配置生产环境，并持续运行其服务器、队列工作进程和调度器。本指南将带你逐步完成这些操作。如果你完全不想管理服务器，可以直接跳到 [Laravel Cloud](#deploying-to-laravel-cloud)，这是发布和扩展 Laravel Rust 应用的最快方式。

<a id="building-for-production" name="building-for-production"></a>
## 生产环境构建

你的应用会编译为单个二进制文件，并内置你的数据库迁移。请在 release 模式下构建该文件，并同时构建前端资源：

```shell
cargo build --release
npm run build
```

Cargo 会将该二进制文件输出到 `target/release/` 目录，并以你的项目名称命名，例如 `target/release/example-app`。release 构建耗时比开发构建更长，但运行速度要快得多，因此请务必部署 release 构建。

如果你使用了 Inertia [服务端渲染](https://inertiajs.com/docs/v3/advanced/server-side-rendering)，请改用 `npm run build:ssr` 进行构建，并在生产环境中设置 `INERTIA_SSR=true`。

<a id="what-goes-on-the-server" name="what-goes-on-the-server"></a>
## 服务器部署文件

二进制文件中包含了你的 Rust 代码，但应用在运行时仍需读取几个目录。请将这些目录放置在服务器上该二进制文件的同级目录中：

- `public/`，用于存放 `npm run build` 写入到 `public/build/` 的资源
- `resources/views/`，用于存放你的[视图](/rust/docs/0.x/views)以及每个页面渲染时使用的根视图
- `storage/`，供你的应用写入文件，例如上传文件和日志文件
- `bootstrap/ssr/`，如果你使用了服务端渲染

请从你的应用目录（即包含 `public/`、`resources/` 和 `storage/` 的目录）启动该二进制文件。如果你的进程管理器从其他路径启动它，请将 [`APP_BASE_PATH`](/rust/docs/0.x/configuration#the-base-path) 设置为你的应用目录。

> [!NOTE]
> 本地的 `storage/` 目录仅属于单台服务器，且许多托管平台会在每次部署时将其清空。在生产环境中，请改将上传文件存储在 [Laravel Cloud Object Storage](/rust/docs/0.x/filesystem#laravel-cloud-object-storage) 或[兼容 S3 的磁盘](/rust/docs/0.x/filesystem#s3-compatible-disks)中。

<a id="environment-configuration" name="environment-configuration"></a>
## 环境配置

你的生产环境需要有独立的配置，可以放在服务器上的 `.env` 文件中，也可以通过托管平台的环境变量进行配置。至少应设置以下内容：

```ini
APP_ENV=production
APP_DEBUG=false
APP_KEY=base64:...
APP_URL=https://example.com
DATABASE_URL=postgres://app:secret@db.internal/example
```

请在生产环境中使用与你本地开发机不同的密钥。在 [Laravel Cloud](#deploying-to-laravel-cloud) 上，每个环境都会自动获得专属密钥。在你自己的服务器上，可以使用 `./example-app key:generate --show` 来生成密钥。随着应用的不断扩展，[配置指南](/rust/docs/0.x/configuration)会介绍如何添加自定义配置项，并在代码的任意位置读取它们。

> [!WARNING]
> 在生产环境中，请务必将 `APP_DEBUG` 设置为 `false`。开启调试模式时，服务器错误会渲染出一个页面，向所有人展示错误信息、错误原因、路由以及请求详情。

<a id="running-the-server" name="running-the-server"></a>
## 运行服务器

不带任何参数运行该二进制文件即可启动应用服务：

```shell
./example-app
```

服务器默认监听 `127.0.0.1:8000`。在容器环境中，或任何需要接受来自其他机器连接的场景下，请改为监听所有网络接口：

```ini
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

请在进程管理器（如 systemd 或你的容器平台）下运行服务器，使其随系统启动并在意外停止时自动重启。要部署新版本，只需替换二进制文件并重启进程即可。

<a id="stopping-gracefully" name="stopping-gracefully"></a>
### 优雅停机

当进程管理器使用 `SIGTERM` 停止旧的服务器进程时（或当你按下 Ctrl+C 时），Laravel 会停止接受新连接，并留出时间让正在处理的请求完成。`SERVER_SHUTDOWN_TIMEOUT` 用于控制服务器的等待时长，默认为 20 秒。超时后仍在运行的请求将收到 `503` 响应。请将该值设置得比进程管理器的强制终止宽限期更短，以便服务器在被强行终止前干净地退出。

在停机期间，[事件流](/rust/docs/0.x/responses#event-streams)会立即关闭，以便浏览器重新连接到新实例。[Tick 任务](/rust/docs/0.x/tasks#ticks)会停止调度新的执行，所有标记为 `run_on_shutdown` 的 Tick 任务会在活跃请求和[后台任务](/rust/docs/0.x/tasks#managed-background-work)完成后执行最后一次。

<a id="behind-a-load-balancer" name="behind-a-load-balancer"></a>
### 置于负载均衡器之后

大多数生产服务器都位于处理 HTTPS 的负载均衡器之后。请告知 Laravel 信任该负载均衡器，这样 `request.ip()` 才会返回客户端的真实地址，且应用生成的 URL 才会以 `https://` 开头：

```rust
// src/app.rs
.with_middleware(|middleware, _| {
    middleware.trust_proxies(["10.0.0.0/8"]);
})
```

不确定该列表中应填写什么？中间件指南中的[信任代理](/rust/docs/0.x/middleware#trusting-proxies)一节可以帮助你找到负载均衡器的地址，并说明何时可以安全地改为信任所有代理。

<a id="health-checks" name="health-checks"></a>
### 健康检查

负载均衡器和在线率监控工具通常需要一种方式来判断你的应用是否正在运行。你的应用会在 `/up` 路径作出响应，一旦应用启动完成，该路径就会返回 `200` 状态码。请将负载均衡器的健康检查指向此 URL。如果 `/up` 与你的某条路由冲突，或者负载均衡器需要其他路径，[路由指南](/rust/docs/0.x/routing#the-health-route)会介绍如何修改它。

<a id="limiting-connections" name="limiting-connections"></a>
### 限制连接数

默认情况下，Laravel 最多接受 8,192 个并发 TCP 连接（包括空闲的 keep-alive 连接和打开的[事件流](/rust/docs/0.x/responses#event-streams)），以防止突发流量高峰或大量慢速客户端耗尽服务器内存。一旦服务器达到此上限，新连接将等待，直到有已打开的连接关闭。

默认值适用于大多数应用，不过你也可以通过 `SERVER_MAX_CONNECTIONS` 环境变量进行调整：

```ini
SERVER_MAX_CONNECTIONS=2048
```

在内存受限的服务器（例如 512 MB 容器）上可降低此限制；如果应用同时保持数千个长连接处于打开状态，则可调高此限制。你也可以设置 `SERVER_MAX_CONNECTIONS=0` 来禁用该限制。

<a id="running-migrations" name="running-migrations"></a>
## 运行数据库迁移

每次部署时，在新版本开始处理请求之前，运行你的[数据库迁移](/rust/docs/0.x/migrations)。在生产环境中，`migrate` 命令在执行前会要求确认，因此在部署脚本中请传入 `--force`：

```shell
./example-app migrate --force
```

如果你部署到多台服务器，请仅在其中一台上运行 `migrate`。在 [Laravel Cloud](#deploying-to-laravel-cloud) 上，你无需自行处理这一点：只需将 `example-app migrate --force` 添加到你的部署命令中，无论你有多少个实例，Cloud 都会在每次部署时仅运行一次。

<a id="queue-workers-and-the-scheduler" name="queue-workers-and-the-scheduler"></a>
## 队列工作进程与调度器

如果你的应用分发了[队列任务](/rust/docs/0.x/queues)，请在进程管理器中与服务器并排运行至少一个队列工作进程：

```shell
./example-app queue:work
```

工作进程运行的是编译时包含的代码，因此每次部署时都应重启你的工作进程，就像重启服务器一样。

如果你的应用包含[定时任务](/rust/docs/0.x/scheduling)，请添加一条每分钟运行一次调度器的 cron 记录：

```shell
* * * * * cd /path/to/example-app && ./example-app schedule:run >> /dev/null 2>&1
```

如果你的调度计划中包含[亚分钟级任务](/rust/docs/0.x/scheduling#sub-minute-tasks)，请在新构建就绪后运行一次 `schedule:interrupt`，以便正在重复执行这些任务的 `schedule:run` 立即停止，而不会一直运行旧构建直到这一分钟结束：

```shell
./example-app schedule:interrupt
```
<a id="deploying-to-laravel-cloud" name="deploying-to-laravel-cloud"></a>
## 部署到 Laravel Cloud

[Laravel Cloud](https://laravel.com/cloud) 是由 Laravel 团队打造的全托管平台，也是发布和扩展 Laravel Rust 应用的最佳方式。只需推送到 Git，Cloud 就会构建你的应用、运行数据库迁移，并零停机部署新版本。

Cloud 会帮你处理生产环境中最难做好的部分：

- 根据流量变化的[自动扩缩容](https://laravel.com/cloud/docs/compute#autoscaling)，以及在应用空闲时[缩容至零](https://laravel.com/cloud/docs/compute#scale-to-zero)，让你只需为实际使用的资源付费
- 为每个 Pull Request 提供[预览环境](https://laravel.com/cloud/docs/preview-environments)
- 托管的 [MySQL](https://laravel.com/cloud/docs/resources/databases/laravel-mysql) 和 [Postgres](https://laravel.com/cloud/docs/resources/databases/postgres) 数据库，以及 [Valkey](https://laravel.com/cloud/docs/resources/caches/valkey) 缓存
- [托管队列](https://laravel.com/cloud/docs/queues)，其工作进程会根据等待中的任务数量自动扩缩容
- 内置的[调度器](https://laravel.com/cloud/docs/scheduled-tasks)，用于运行定时任务，即使应用已缩容至零也能按时唤醒
- 用于存储应用文件的[对象存储](https://laravel.com/cloud/docs/resources/object-storage)
- 托管的 [WebSocket 服务器](https://laravel.com/cloud/docs/resources/websockets)
- 无需任何配置即可使用的 HTTPS、全球[边缘网络](https://laravel.com/cloud/docs/network)、[日志](https://laravel.com/cloud/docs/logs)和[指标](https://laravel.com/cloud/docs/metrics/overview)

Laravel 本身就知道如何在 Cloud 上运行。当应用在 Cloud 上启动时，它会自动监听 Cloud 分配的地址和端口，无需设置 `SERVER_HOST` 或 `SERVER_PORT`，并且每个环境都会获得各自的 `APP_KEY`。创建 Cloud 环境时，请将前端构建命令添加到其构建命令中，并将数据库迁移命令添加到其部署命令中：

```shell
# Build commands
cargo build --release
npm ci && npm run build

# Deploy commands
example-app migrate --force
```

Cloud 会运行你的二进制文件来提供应用服务。对于队列任务，请启用 `sqs` 特性并设置 `QUEUE_CONNECTION=cloud`，以使用 Cloud 的[托管队列](/rust/docs/0.x/queues#laravel-cloud)。对于[事件广播](/rust/docs/0.x/broadcasting)，请使用 Cloud 托管的 Reverb，而不要在生产环境中运行本地的 [`reverb:start`](/rust/docs/0.x/websockets) 服务器。

应用日志、定时命令输出以及上报的服务器错误都会自动流式传输到 Cloud 的[日志](https://laravel.com/cloud/docs/logs)页面。

Cloud 同样会运行你的[定时任务](/rust/docs/0.x/scheduling)，无需管理任何 cron 条目。按照 Cloud 的[定时任务指南](https://laravel.com/cloud/docs/scheduled-tasks)中的说明，在环境对应的 App 集群中开启 **Scheduler** 开关后，Cloud 就会每分钟运行一次 `schedule:run`。当你的环境运行多个实例时，请使用 [`on_one_runner`](/rust/docs/0.x/scheduling#running-on-one-runner) 标记只应运行一次的任务，并将 `CACHE_STORE` 设置为所有实例共享的存储，例如 `database`。

要部署你的第一个应用，请[开始使用 Laravel Cloud](https://laravel.com/cloud)。
