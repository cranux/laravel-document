# Laravel Reverb

- [简介](#introduction)
- [安装](#installation)
- [配置](#configuration)
    - [应用凭证](#application-credentials)
    - [允许的来源](#allowed-origins)
    - [更多应用](#additional-applications)
    - [SSL](#ssl)
- [运行服务器](#running-server)
    - [调试](#debugging)
    - [重启](#restarting)
- [监控](#monitoring)
- [在生产环境中运行 Reverb](#production)
    - [打开文件数](#open-files)
    - [事件循环](#event-loop)
    - [Web 服务器](#web-server)
    - [端口](#ports)
    - [进程管理](#process-management)
    - [扩展](#scaling)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Reverb](https://github.com/laravel/reverb) 为你的 Laravel 应用直接带来了极速且可扩展的实时 WebSocket 通信能力，并与 Laravel 现有的[事件广播工具](/php/docs/13.x/broadcasting)套件无缝集成。

<a id="installation" name="installation"></a>
## 安装

你可以使用 `install:broadcasting` Artisan 命令安装 Reverb：

```shell
php artisan install:broadcasting
```

<a id="configuration" name="configuration"></a>
## 配置

在底层，`install:broadcasting` Artisan 命令会运行 `reverb:install` 命令，使用一组合理的默认配置选项来安装 Reverb。如果你想修改任何配置，可以通过更新 Reverb 的环境变量或修改 `config/reverb.php` 配置文件来实现。

<a id="application-credentials" name="application-credentials"></a>
### 应用凭证

为了建立与 Reverb 的连接，客户端和服务器之间必须交换一组 Reverb “应用”凭证。这些凭证在服务器端配置，用于验证来自客户端的请求。你可以使用以下环境变量定义这些凭证：

```ini
REVERB_APP_ID=my-app-id
REVERB_APP_KEY=my-app-key
REVERB_APP_SECRET=my-app-secret
```

<a id="allowed-origins" name="allowed-origins"></a>
### 允许的来源

你还可以通过更新 `config/reverb.php` 配置文件中 `apps` 部分内的 `allowed_origins` 配置值，来定义允许发起客户端请求的来源。来自未在允许来源列表中列出的来源的任何请求都将被拒绝。你可以使用 `*` 来允许所有来源：

```php
'apps' => [
    [
        'app_id' => 'my-app-id',
        'allowed_origins' => ['laravel.com'],
        // ...
    ]
]
```

<a id="additional-applications" name="additional-applications"></a>
### 更多应用

通常情况下，Reverb 为其所安装的应用提供 WebSocket 服务器。不过，也可以使用单个 Reverb 安装来为多个应用提供服务。

例如，你可能希望维护一个单一的 Laravel 应用，并通过 Reverb 为多个应用提供 WebSocket 连接服务。这可以通过在应用的 `config/reverb.php` 配置文件中定义多个 `apps` 来实现：

```php
'apps' => [
    [
        'app_id' => 'my-app-one',
        // ...
    ],
    [
        'app_id' => 'my-app-two',
        // ...
    ],
],
```

<a id="ssl" name="ssl"></a>
### SSL

在大多数情况下，安全的 WebSocket 连接会先由上游 Web 服务器（如 Nginx 等）处理，然后再将请求代理到你的 Reverb 服务器。

不过，有时让 Reverb 服务器直接处理安全连接也会很有用（例如在本地开发期间）。如果你正在使用 [Laravel Herd](https://herd.laravel.com) 的安全站点功能，或者正在使用 [Laravel Valet](/php/docs/13.x/valet) 并已对应用运行过 [secure 命令](/php/docs/13.x/valet#securing-sites)，你可以使用为你的站点生成的 Herd / Valet 证书来加密你的 Reverb 连接。为此，请将 `REVERB_HOST` 环境变量设置为你站点的主机名，或在启动 Reverb 服务器时显式传入主机名选项：

```shell
php artisan reverb:start --host="0.0.0.0" --port=8080 --hostname="laravel.test"
```

由于 Herd 和 Valet 域名会解析到 `localhost`，运行上述命令后，你的 Reverb 服务器将可通过安全 WebSocket 协议（`wss`）在 `wss://laravel.test:8080` 访问。

你也可以在应用的 `config/reverb.php` 配置文件中定义 `tls` 选项，从而手动选择证书。在 `tls` 选项数组中，你可以提供 [PHP 的 SSL 上下文（Context）选项](https://www.php.net/manual/en/context.ssl.php)支持的任意选项：

```php
'options' => [
    'tls' => [
        'local_cert' => '/path/to/cert.pem'
    ],
],
```

<a id="running-server" name="running-server"></a>
## 运行服务器

可以使用 `reverb:start` Artisan 命令启动 Reverb 服务器：

```shell
php artisan reverb:start
```

默认情况下，Reverb 服务器将在 `0.0.0.0:8080` 上启动，使其可从所有网络接口访问。

如果你需要指定自定义主机或端口，可以在启动服务器时通过 `--host` 和 `--port` 选项进行设置：

```shell
php artisan reverb:start --host=127.0.0.1 --port=9000
```

或者，你也可以在应用的 `.env` 配置文件中定义 `REVERB_SERVER_HOST` 和 `REVERB_SERVER_PORT` 环境变量。

不应将 `REVERB_SERVER_HOST` 和 `REVERB_SERVER_PORT` 环境变量与 `REVERB_HOST` 和 `REVERB_PORT` 混淆。前者指定运行 Reverb 服务器本身的主机和端口，而后者用于指示 Laravel 将广播消息发送到何处。例如，在生产环境中，你可能会将来自公共 Reverb 主机名 `443` 端口的请求路由到运行在 `0.0.0.0:8080` 上的 Reverb 服务器。在这种场景下，你的环境变量应定义如下：

```ini
REVERB_SERVER_HOST=0.0.0.0
REVERB_SERVER_PORT=8080

REVERB_HOST=ws.laravel.com
REVERB_PORT=443
```

<a id="debugging" name="debugging"></a>
### 调试

为了提高性能，Reverb 默认不会输出任何调试信息。如果你想查看流经 Reverb 服务器的数据流，可以在执行 `reverb:start` 命令时提供 `--debug` 选项：

```shell
php artisan reverb:start --debug
```

<a id="restarting" name="restarting"></a>
### 重启

由于 Reverb 是一个长期运行的进程，如果不通过 `reverb:restart` Artisan 命令重启服务器，你的代码更改将不会生效。

`reverb:restart` 命令会确保在停止服务器之前优雅地终止所有连接。如果你使用 Supervisor 等进程管理器运行 Reverb，在所有连接终止后，进程管理器会自动重启服务器：

```shell
php artisan reverb:restart
```

<a id="monitoring" name="monitoring"></a>
## 监控

Reverb 可以通过与 [Laravel Pulse](/php/docs/13.x/pulse) 集成来进行监控。启用 Reverb 的 Pulse 集成后，你可以追踪服务器处理的连接数和消息数。

要启用该集成，首先应确保你已[安装 Pulse](/php/docs/13.x/pulse#installation)。然后，将任意 Reverb 的 recorder 添加到应用的 `config/pulse.php` 配置文件中：

```php
use Laravel\Reverb\Pulse\Recorders\ReverbConnections;
use Laravel\Reverb\Pulse\Recorders\ReverbMessages;

'recorders' => [
    ReverbConnections::class => [
        'sample_rate' => 1,
    ],

    ReverbMessages::class => [
        'sample_rate' => 1,
    ],

    // ...
],
```

接着，将每个 recorder 对应的 Pulse 卡片添加到你的 [Pulse 仪表盘](/php/docs/13.x/pulse#dashboard-customization)中：

```blade
<x-pulse>
    <livewire:reverb.connections cols="full" />
    <livewire:reverb.messages cols="full" />
    ...
</x-pulse>
```

连接活动是通过定期轮询新的更新来记录的。为了确保这些信息能正确渲染到 Pulse 仪表盘上，你必须在 Reverb 服务器上运行 `pulse:check` 守护进程。如果你在[水平扩展](#scaling)配置下运行 Reverb，则只应在其中一台服务器上运行该守护进程。

<a id="production" name="production"></a>
## 在生产环境中运行 Reverb

由于 WebSocket 服务器具有长期运行的特性，你可能需要对服务器和托管环境进行一些优化，以确保你的 Reverb 服务器能够利用服务器上可用的资源有效处理最佳数量的连接。

> [!NOTE]
> [Laravel Cloud](https://cloud.laravel.com) 提供由 Laravel Reverb 集群驱动的全托管 WebSocket 基础设施，让你无需管理基础设施即可扩展和发布启用了 Reverb 的应用。

<a id="open-files" name="open-files"></a>
### 打开文件数

每个 WebSocket 连接都会保存在内存中，直到客户端或服务器断开连接。在 Unix 和类 Unix 环境中，每个连接都由一个文件表示。然而，操作系统和应用级别通常都会对允许打开的文件数量有所限制。

<a id="operating-system" name="operating-system"></a>
#### 操作系统

在基于 Unix 的操作系统上，你可以使用 `ulimit` 命令确定允许打开的文件数量：

```shell
ulimit -n
```

此命令将显示允许不同用户打开的文件数量限制。你可以通过编辑 `/etc/security/limits.conf` 文件来更新这些值。例如，将 `forge` 用户的最大打开文件数更新为 10,000 如下所示：

```ini
# /etc/security/limits.conf
forge        soft  nofile  10000
forge        hard  nofile  10000
```

<a id="event-loop" name="event-loop"></a>
### 事件循环

在底层，Reverb 使用 ReactPHP 事件循环来管理服务器上的 WebSocket 连接。默认情况下，该事件循环由 `stream_select` 驱动，不需要任何额外扩展。不过，`stream_select` 通常限制为最多 1,024 个打开的文件。因此，如果你计划处理超过 1,000 个并发连接，则需要使用不受同样限制的替代事件循环。

当 `ext-uv` 可用时，Reverb 会自动切换到由 `ext-uv` 驱动的事件循环。这个 PHP 扩展可通过 PECL 安装：

```shell
pecl install uv
```

<a id="web-server" name="web-server"></a>
### Web 服务器

在大多数情况下，Reverb 运行在服务器上不直接面向 Web 的端口上。因此，为了将流量路由到 Reverb，你应该配置反向代理。假设 Reverb 运行在主机 `0.0.0.0` 和端口 `8080` 上，并且你的服务器使用 Nginx Web 服务器，可以使用以下 Nginx 站点配置为你的 Reverb 服务器定义反向代理：

```nginx
server {
    ...

    location / {
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header Scheme $scheme;
        proxy_set_header SERVER_PORT $server_port;
        proxy_set_header REMOTE_ADDR $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";

        proxy_pass http://0.0.0.0:8080;
    }

    ...
}
```

> [!WARNING]
> Reverb 在 `/app` 上监听 WebSocket 连接，并在 `/apps` 上处理 API 请求。你应确保处理 Reverb 请求的 Web 服务器能够为这两个 URI 提供服务。如果你使用 [Laravel Forge](https://forge.laravel.com) 来管理服务器，你的 Reverb 服务器默认就已经正确配置好了。

通常，Web 服务器会配置为限制允许的连接数，以防止服务器过载。要将 Nginx Web 服务器上允许的连接数增加到 10,000，应更新 `nginx.conf` 文件中的 `worker_rlimit_nofile` 和 `worker_connections` 值：

```nginx
user forge;
worker_processes auto;
pid /run/nginx.pid;
include /etc/nginx/modules-enabled/*.conf;
worker_rlimit_nofile 10000;

events {
  worker_connections 10000;
  multi_accept on;
}
```

上述配置将允许每个进程最多生成 10,000 个 Nginx 工作进程。此外，该配置还将 Nginx 的打开文件限制设置为 10,000。

<a id="ports" name="ports"></a>
### 端口

基于 Unix 的操作系统通常会限制服务器上可以打开的端口数量。你可以通过以下命令查看当前允许的范围：

```shell
cat /proc/sys/net/ipv4/ip_local_port_range
# 32768	60999
```

上述输出显示服务器最多可以处理 28,231（60,999 - 32,768）个连接，因为每个连接都需要一个空闲端口。尽管我们建议使用[水平扩展](#scaling)来增加允许的连接数，但你也可以通过更新服务器 `/etc/sysctl.conf` 配置文件中允许的端口范围来增加可用的打开端口数量。

<a id="process-management" name="process-management"></a>
### 进程管理

在大多数情况下，你应该使用 Supervisor 等进程管理器来确保 Reverb 服务器持续运行。如果你使用 Supervisor 来运行 Reverb，你应该更新服务器 `supervisor.conf` 文件中的 `minfds` 设置，以确保 Supervisor 能够打开处理 Reverb 服务器连接所需的文件：

```ini
[supervisord]
...
minfds=10000
```

<a id="scaling" name="scaling"></a>
### 扩展

如果你需要处理比单台服务器所允许的更多的连接，可以对 Reverb 服务器进行水平扩展。利用 Redis 的发布 / 订阅功能，Reverb 能够在多台服务器之间管理连接。当应用中的某台 Reverb 服务器收到消息时，该服务器将使用 Redis 将传入的消息发布到所有其他服务器。

要启用水平扩展，你应该在应用的 `.env` 配置文件中将 `REVERB_SCALING_ENABLED` 环境变量设置为 `true`：

```env
REVERB_SCALING_ENABLED=true
```

接下来，你应该准备一个专用的中心 Redis 服务器，供所有 Reverb 服务器与之通信。Reverb 将使用[为你的应用配置的默认 Redis 连接](/php/docs/13.x/redis#configuration)向所有 Reverb 服务器发布消息。

启用 Reverb 的扩展选项并配置好 Redis 服务器后，只需在能够与你的 Redis 服务器通信的多台服务器上调用 `reverb:start` 命令即可。这些 Reverb 服务器应放在负载均衡器后面，由负载均衡器将传入请求均匀地分发到各个服务器。

<a id="events" name="events"></a>
## 事件

Reverb 在连接和消息处理的生命周期内会分发内部事件。你可以[监听这些事件](/php/docs/13.x/events)，以便在管理连接或交换消息时执行操作。

Reverb 会分发以下事件：

#### `Laravel\Reverb\Events\ChannelCreated`

当创建频道时分发。这通常发生在第一个连接订阅某个特定频道时。该事件接收 `Laravel\Reverb\Protocols\Pusher\Channel` 实例。

#### `Laravel\Reverb\Events\ChannelRemoved`

当移除频道时分发。这通常发生在最后一个连接取消订阅某个频道时。该事件接收 `Laravel\Reverb\Protocols\Pusher\Channel` 实例。

#### `Laravel\Reverb\Events\ConnectionPruned`

当服务器清理过期连接时分发。该事件接收 `Laravel\Reverb\Contracts\Connection` 实例。

#### `Laravel\Reverb\Events\MessageReceived`

当从客户端连接收到消息时分发。该事件接收 `Laravel\Reverb\Contracts\Connection` 实例和原始字符串 `$message`。

#### `Laravel\Reverb\Events\MessageSent`

当向客户端连接发送消息时分发。该事件接收 `Laravel\Reverb\Contracts\Connection` 实例和原始字符串 `$message`。
