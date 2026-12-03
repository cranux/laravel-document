# WebSockets

- [简介](#introduction)
    - [Pusher 协议](#the-pusher-protocol)
- [配置](#configuration)
    - [应用凭据](#application-credentials)
    - [服务器地址](#server-address)
    - [TLS](#tls)
    - [允许的来源](#allowed-origins)
    - [连接超时与限制](#connection-timeouts-and-limits)
    - [客户端事件](#client-events)
    - [限流](#rate-limiting)
    - [为多个应用提供服务](#serving-multiple-applications)
- [运行服务器](#running-the-server)
    - [调试](#debugging)
- [生产环境](#production)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了本地 WebSocket 服务器 Reverb，让你无需运行外部服务即可在本机借助[事件广播](/go/docs/0.x/broadcasting)和 Laravel Echo 开发实时功能。

例如，在构建订单追踪页面时，你可以与应用一同启动 Reverb，从处理器分发 `OrderShipped` 事件，并在浏览器中通过本地 WebSocket 连接实时查看更新到达。

该服务器用于本地开发。部署到生产环境时，请将凭据切换为 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Reverb。要了解如何广播事件、为私有频道和状态频道（Presence Channel）授权以及使用 Echo 从浏览器订阅，请查阅[事件广播指南](/go/docs/0.x/broadcasting)。

<a id="the-pusher-protocol" name="the-pusher-protocol"></a>
### Pusher 协议

Reverb 实现的是 Pusher 协议，而非原始的 WebSocket 线协议格式。因此，你无需自行构建消息分帧、重连处理或频道路由逻辑。Laravel Echo、`pusher-js` 以及任何其他兼容 Pusher 的客户端库都可以直接连接 Reverb，无需自定义适配器；而且只需更新环境变量，即可从本地的 `reverb:start` 平滑迁移到 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Reverb。

该协议并非在各个独立套接字之间直接传递消息，而是围绕具名频道和客户端事件来组织连接：

- **公共频道**允许任何已连接的客户端无需授权即可订阅并接收广播事件，例如部署通知或实时比分。
- **私有频道**（`private-*`）将用户专属的更新（例如订单状态变更）限制为仅限已授权的订阅者接收。在 Laravel 中，你可以在 `routes/channels.go` 中通过一个返回 `true` 或 `false` 的回调函数来[为私有频道授权](/go/docs/0.x/broadcasting#authorizing-subscriptions)。
- **状态频道**（`presence-*`）基于私有频道构建，并额外追踪当前已订阅的用户。Reverb 会向每位新订阅者发送当前成员列表，并在成员加入或离开时通知其他订阅者。你可以在 `routes/channels.go` 中通过返回包含成员详情的 `*broadcast.Member` 来[为状态频道授权](/go/docs/0.x/broadcasting#authorizing-subscriptions)，并使用 Echo 的 [`useEchoPresence`](/go/docs/0.x/broadcasting#public-and-presence-channels) Hook 追踪在线用户。
- **缓存频道**（`cache-*`、`private-cache-*` 和 `presence-cache-*`）会记住发布到该频道的最新事件，并在新客户端订阅时立即重放。
- **客户端事件**（`client-*`）允许已订阅的浏览器直接通过 Reverb 向同一私有频道或状态频道中的其他订阅者发送消息（例如正在输入状态提示），而无需向你的应用发起 HTTP 请求。你可以使用 Echo 的 [`whisper`](/go/docs/0.x/broadcasting#client-events) 辅助方法来发送和接收此类事件。

Reverb 无需访问你的数据库或会话。当浏览器订阅私有频道或状态频道时，Echo 会向应用的 `POST /broadcasting/auth` 端点发起请求，Laravel 会使用 `REVERB_APP_SECRET` 对授权信息进行签名，从而让 Reverb 能够直接验证。你的应用也会使用同一个密钥来签名向 Reverb 发布广播事件的 HTTP 请求。

<a id="configuration" name="configuration"></a>
## 配置

Reverb 从 `.env` 文件中的环境变量读取其服务器地址和应用设置。对于大多数本地开发环境，你只需设置应用凭据，其余配置均可保持默认值。

<a id="application-credentials" name="application-credentials"></a>
### 应用凭据

在浏览器或你的应用与 Reverb 通信之前，双方都需要匹配的应用凭据，以验证 WebSocket 连接和已签名的广播请求。请将 `REVERB_APP_ID`、`REVERB_APP_KEY` 和 `REVERB_APP_SECRET` 添加到 `.env` 文件中：

```ini
REVERB_APP_ID=my-app-id
REVERB_APP_KEY=my-app-key
REVERB_APP_SECRET=my-app-secret
```

`reverb:start` 读取的正是 `reverb` [广播连接](/go/docs/0.x/broadcasting#configuration)所使用的那三个变量，因此你的应用和本地 Reverb 服务器无需重复配置凭据即可保持同步。请在启动服务器之前设置好全部三个值，否则 `reverb:start` 会报错退出。

请将 `REVERB_APP_SECRET` 保留在服务器端。浏览器仅需要 `REVERB_APP_KEY`，你的 `.env` 文件会将其作为 `VITE_REVERB_APP_KEY` 暴露给 Vite。要了解如何启用 `BROADCAST_CONNECTION=reverb` 并在浏览器中配置 Echo，请查阅[事件广播指南](/go/docs/0.x/broadcasting#installing-echo)。

<a id="server-address" name="server-address"></a>
### 服务器地址

默认情况下，Reverb 监听 `0.0.0.0` 和 `8080` 端口，以接受所有网络接口上的连接。如果你本机的 `8080` 端口已被占用，或希望仅绑定到回环地址，请在 `.env` 文件中设置 `REVERB_SERVER_HOST` 和 `REVERB_SERVER_PORT`。

请注意区分 `REVERB_SERVER_HOST`、`REVERB_SERVER_PORT` 与 `REVERB_HOST`、`REVERB_PORT`。`REVERB_SERVER_HOST` 和 `REVERB_SERVER_PORT` 用于告诉 `reverb:start` 要绑定到哪个地址，而 `REVERB_HOST` 和 `REVERB_PORT` 则告诉你的应用和浏览器要连接到哪里。例如，Reverb 可以监听 `0.0.0.0:8080`，而你的应用和浏览器则连接到 `localhost:8080`：

```ini
REVERB_SERVER_HOST=0.0.0.0
REVERB_SERVER_PORT=8080

REVERB_HOST=localhost
REVERB_PORT=8080
```

当你的本地环境需要时，还可以在 `.env` 中配置两个可选的服务器设置：

| 变量 | 默认值 | 用途 |
| --- | --- | --- |
| `REVERB_SERVER_PATH` | 空 | 当反向代理将子路径转发到 Reverb 时，为每个 Reverb 路由添加路径前缀（例如 `/reverb`）。 |
| `REVERB_MAX_REQUEST_SIZE` | `10000` | 设置 Reverb 可接受的最大 HTTP API 请求体大小（单位：字节）。超过该大小的请求将收到 `413` 响应。 |

<a id="tls" name="tls"></a>
### TLS

当你的本地应用通过 HTTPS 提供页面服务时，浏览器会阻止来自这些页面的不安全 `ws://` 连接。你可以在 `.env` 文件中将 `REVERB_SERVER_TLS_CERT` 指向 PEM 证书文件，让 `reverb:start` 直接提供 `wss://` 和 `https://` 服务。

应用的 `reverb` 广播器信任操作系统的证书存储，因此由本地受信任的证书颁发机构签名的证书可同时适用于浏览器和你的应用。例如，你可以使用 [mkcert](https://github.com/FiloSottile/mkcert) 安装本地证书颁发机构，并在应用根目录中生成 `localhost` 证书：

```shell
mkcert -install
mkcert localhost
```

`mkcert localhost` 会生成 `localhost.pem` 和 `localhost-key.pem`。在 `.env` 中将 `REVERB_SERVER_TLS_CERT` 和 `REVERB_SERVER_TLS_KEY` 指向这些文件，将 `REVERB_HOST` 设置为证书涵盖的主机名，并将 `REVERB_SCHEME` 设置为 `https`：

```ini
REVERB_SERVER_TLS_CERT=localhost.pem
REVERB_SERVER_TLS_KEY=localhost-key.pem

REVERB_HOST=localhost
REVERB_SCHEME=https
```

设置 `REVERB_SCHEME=https` 后，Echo 会通过 `wss://` 连接，你的应用也会通过 `https://` 发布广播。当设置了 `REVERB_SERVER_TLS_CERT` 时，`reverb:start` 仅在其端口上接受 TLS 连接，并在启动时输出 `Reverb running at wss://...`。

相对路径会基于应用的基础路径进行解析，且证书文件可以在服务器证书之后包含中间证书。仅当私钥位于单独的文件中时，才需要配置 `REVERB_SERVER_TLS_KEY`。未设置 `REVERB_SERVER_TLS_KEY` 时，`reverb:start` 会从证书文件中读取私钥；如果证书文件中不包含私钥，`reverb:start` 会退出并报错，提示你设置 `REVERB_SERVER_TLS_KEY`。

<a id="allowed-origins" name="allowed-origins"></a>
### 允许的来源

默认情况下，Reverb 接受来自任何来源（`*`）的 WebSocket 连接。如果你想在本地开发时模拟更严格的来源规则，可将 `REVERB_APP_ALLOWED_ORIGINS` 设置为逗号分隔的主机名列表：

```ini
REVERB_APP_ALLOWED_ORIGINS=localhost,*.myapp.test
```

Reverb 会将每一项与浏览器 `Origin` 请求头中的主机名进行比对，因此请列出主机名，而不是带有协议或端口的完整 URL。通配符 `*` 可匹配主机名中的任意字符序列。例如，`*.myapp.test` 允许 `http://app.myapp.test:5173`，但会拒绝 `https://myapp.test` 以及没有 `Origin` 请求头的连接。

<a id="connection-timeouts-and-limits" name="connection-timeouts-and-limits"></a>
### 连接超时与限制

Reverb 会检查空闲连接是否仍然存活，并对每个应用的消息大小和订阅数量进行上限控制。默认值适用于大多数本地开发场景，你也可以在 `.env` 中覆盖其中任意一项：

| 变量 | 默认值 | 用途 |
| --- | --- | --- |
| `REVERB_APP_PING_INTERVAL` | `60` | 连接保持静默多少秒后 Reverb 向其发送 ping。如果连接在之后同样长的时间内继续保持静默，Reverb 会关闭该连接。 |
| `REVERB_APP_ACTIVITY_TIMEOUT` | `30` | 浏览器在未收到 Reverb 消息多少秒后发送 ping。 |
| `REVERB_APP_MAX_MESSAGE_SIZE` | `10000` | 浏览器可发送的最大 WebSocket 消息大小（单位：字节）。 |
| `REVERB_APP_MAX_CONNECTIONS` | 无限制 | 应用允许同时打开的最大 WebSocket 连接数。 |
| `REVERB_APP_MAX_CHANNELS_PER_CONNECTION` | `1000` | 单个浏览器连接可同时订阅的最大频道数。 |

<a id="client-events" name="client-events"></a>
### 客户端事件

当浏览器使用 Echo 的 `whisper` 方法发送[客户端事件](/go/docs/0.x/broadcasting#client-events)（例如正在输入状态提示）时，Reverb 会将这些 `client-` 事件直接转发给频道中的其他订阅者。`REVERB_APP_ACCEPT_CLIENT_EVENTS_FROM` 变量控制哪些连接可以发送这些事件：

- `members`（默认）：仅允许已订阅该频道的连接发送客户端事件。在状态频道中，Reverb 会附加发送者的在线状态 `user_id`，以防止浏览器冒充其他成员。
- `all`：允许任何已打开的连接发送客户端事件，即使它尚未订阅该频道。
- `none`：禁用客户端事件，并对每一个此类事件回复错误。

例如，要为你的本地应用关闭客户端事件，可在 `.env` 中将该变量设置为 `none`：

```ini
REVERB_APP_ACCEPT_CLIENT_EVENTS_FROM=none
```
<a id="rate-limiting" name="rate-limiting"></a>
### 限流

Reverb 可以限制每个浏览器连接在指定时间窗口内发送的消息数量。限流默认处于关闭状态，当你需要测试前端如何处理受限连接时，可以在 `.env` 中开启它：

```ini
REVERB_APP_RATE_LIMITING_ENABLED=true
REVERB_APP_RATE_LIMIT_MAX_ATTEMPTS=60
REVERB_APP_RATE_LIMIT_DECAY_SECONDS=60
REVERB_APP_RATE_LIMIT_TERMINATE=false
```

每个时间窗口从连接发送第一条消息时开始计算，持续 `REVERB_APP_RATE_LIMIT_DECAY_SECONDS` 秒（默认为 `60`）。在该时间窗口内，单个连接最多可发送 `REVERB_APP_RATE_LIMIT_MAX_ATTEMPTS` 条消息（默认为 `60`）。当连接超出限制时，Reverb 默认会返回一条限流错误并保持连接打开。若要改为直接关闭连接，请设置 `REVERB_APP_RATE_LIMIT_TERMINATE=true`。

<a id="serving-multiple-applications" name="serving-multiple-applications"></a>
### 服务多个应用

环境变量用于配置单个应用，这已能满足大多数项目的需求。当你在本地同时开发两个应用（例如前台商城和管理后台）时，只需按照[配置指南](/go/docs/0.x/configuration#changing-laravels-configuration)中的说明，在 `bootstrap/app.go` 的 `Configure` 函数中注册第二个应用，一个本地 Reverb 服务器即可同时为这两个应用提供服务。

在 `configure` 运行时，`cfg.Reverb` 已经包含了来自 `.env` 的主应用配置。你可以使用 `config.NewReverbApp` 构建每个额外的 `config.ReverbApp`，按需调整其字段，然后将其追加到 `cfg.Reverb.Apps` 中：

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
	admin := config.NewReverbApp(
		env.Require("ADMIN_REVERB_APP_ID"),
		env.Require("ADMIN_REVERB_APP_KEY"),
		env.Require("ADMIN_REVERB_APP_SECRET"),
	)
	admin.AllowedOrigins = []string{"admin.myapp.test"}
	admin.ClientEvents = config.ClientEventsFromNone

	cfg.Reverb.Apps = append(cfg.Reverb.Apps, admin)
}
```

<a id="running-the-server" name="running-the-server"></a>
## 运行服务器

在 `.env` 中设置好凭据后，使用 `reverb:start` 命令启动本地 Reverb 服务器：

```shell
laravel reverb:start
```

Reverb 默认监听 `0.0.0.0:8080`，并在就绪后打印其 WebSocket URL。按 Ctrl+C 即可停止服务器。Reverb 会在退出前关闭所有已打开的连接。

如果需要在不修改 `.env` 的情况下为单次运行指定不同的主机或端口，可以传入 `--host` 或 `--port`：

```shell
laravel reverb:start --host=127.0.0.1 --port=9000
```

如果你的环境在某个路径前缀下提供 Reverb 服务，可以传入 `--path` 来为该次运行覆盖 `REVERB_SERVER_PATH`：

```shell
laravel reverb:start --path=/reverb
```

由于 Laravel 默认通过队列分发广播事件，请在运行 `laravel reverb:start` 的同时，在另一个终端中启动你的 Web 服务器和[队列工作进程](/go/docs/0.x/queues#running-the-worker)。运行 [`laravel dev`](/go/docs/0.x/development#running-your-application-locally) 会同时启动 Web 服务器、队列工作进程和 Vite。

<a id="debugging" name="debugging"></a>
### 调试

默认情况下，Reverb 只会打印其启动地址。当你需要排查漏发的事件或失败的订阅时，可以传入 `--debug` 来实时查看服务器活动：

```shell
laravel reverb:start --debug
```

启用 `--debug` 后，Reverb 会打印连接的打开与关闭、频道的订阅与取消订阅、whisper 消息、已发布事件及其接收者数量，以及协议错误。

<a id="production" name="production"></a>
## 生产环境

`reverb:start` 服务器仅用于本地开发。它以单进程运行，将所有连接和频道状态保存在内存中，无法跨多台服务器扩展。

在生产环境中，请使用 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Reverb 服务，它会自动为你处理 TLS 和扩缩容。将生产环境中的 `REVERB_APP_ID`、`REVERB_APP_KEY`、`REVERB_APP_SECRET`、`REVERB_HOST`、`REVERB_PORT` 和 `REVERB_SCHEME` 变量指向你的 Laravel Cloud Reverb 集群，你的应用即可直接向其发布事件，而无需运行 `reverb:start`。
