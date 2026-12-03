# WebSockets

- [简介](#introduction)
    - [Pusher 协议](#the-pusher-protocol)
- [安装](#installation)
- [配置](#configuration)
    - [应用凭据](#application-credentials)
    - [服务器地址](#server-address)
    - [TLS](#tls)
    - [允许的源](#allowed-origins)
    - [连接超时与限制](#connection-timeouts-and-limits)
    - [客户端事件](#client-events)
    - [限流](#rate-limiting)
    - [为多个应用提供服务](#serving-multiple-applications)
- [运行服务器](#running-the-server)
    - [调试](#debugging)
- [生产环境](#production)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了本地 WebSocket 服务器 Reverb，使你无需运行外部服务，即可在本地机器上通过[事件广播](/rust/docs/0.x/broadcasting)和 Laravel Echo 开发实时功能。

例如，在构建订单追踪页面时，你可以随应用一起启动 Reverb，从处理器分发一个 `OrderShipped` 事件，并在浏览器中观察更新通过本地 WebSocket 连接实时送达。

该服务器仅用于本地开发。部署到生产环境时，请将凭据切换为 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Reverb。要了解如何广播事件、为私有频道和存在频道授权以及在浏览器中使用 Echo 订阅，请参阅[事件广播指南](/rust/docs/0.x/broadcasting)。

<a id="the-pusher-protocol" name="the-pusher-protocol"></a>
### Pusher 协议

Reverb 实现的是 Pusher 协议，而非原始的 WebSocket 传输格式。因此，你无需自行构建消息分帧、重连处理或频道路由逻辑。Laravel Echo、`pusher-js` 以及任何其他兼容 Pusher 的客户端库都无需自定义适配器即可连接到 Reverb，而且你只需更新环境变量，就能从本地的 `reverb:start` 迁移至 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Reverb。

该协议并非在各个套接字之间直接传递消息，而是围绕命名频道和客户端事件来组织连接：

- **公共频道（Public channels）**允许任何已连接的客户端无需授权即可订阅并接收广播事件，例如部署通知或实时比分。
- **私有频道（Private channels）**（`private-*`）将特定用户的更新（例如订单状态变更）限制为仅限已授权的订阅者接收。在 Laravel 中，你只需在 `src/routes/channels.rs` 中通过一个返回 `true` 或 `false` 的回调函数即可[为私有频道授权](/rust/docs/0.x/broadcasting#authorizing-subscriptions)。
- **存在频道（Presence channels）**（`presence-*`）建立在私有频道之上，能够追踪当前已订阅的用户。Reverb 会向每位新订阅者发送当前成员列表，并在成员加入或离开时通知其他订阅者。你可以在 `src/routes/channels.rs` 中通过返回成员详细信息来[为存在频道授权](/rust/docs/0.x/broadcasting#authorizing-subscriptions)，并使用 Echo 的 [`useEchoPresence`](/rust/docs/0.x/broadcasting#public-and-presence-channels) Hook 追踪在线用户。
- **缓存频道（Cache channels）**（`cache-*`、`private-cache-*` 和 `presence-cache-*`）会记住发布到该频道的最新事件，并在新客户端订阅时立即重放该事件。
- **客户端事件（Client events）**（`client-*`）允许已订阅的浏览器直接通过 Reverb 向私有频道或存在频道上的其他订阅者发送消息（例如“正在输入”状态提示），而无需向你的应用发起 HTTP 请求。你可以使用 Echo 的 [`whisper`](/rust/docs/0.x/broadcasting#client-events) 辅助方法发送和接收此类事件。

Reverb 无需访问你的数据库或会话。当浏览器订阅私有频道或存在频道时，Echo 会向你的应用发起 `POST /broadcasting/auth` 请求，Laravel 会使用 `REVERB_APP_SECRET` 对该授权进行签名，以便 Reverb 直接进行验证。你的应用也会使用同一个密钥，对向 Reverb 发布广播事件的 HTTP 请求进行签名。

<a id="installation" name="installation"></a>
## 安装

本地 Reverb 服务器通过可选的 `reverb` Cargo feature 启用；该特性默认关闭，因此不运行 Reverb 的应用不会编译其依赖项。请在 `Cargo.toml` 中将 `reverb` 添加到应用已为 `laravel-rust` 启用的 features 列表中：

```toml
[dependencies]
laravel-rust = { version = "0.1", features = ["database-postgres", "redis", "sqs", "reverb"] }
```

启用 `reverb` feature 会在你的应用中注册 `reverb:start` 控制台命令。只有当你需要本地运行 `reverb:start` 时才需要启用此 feature。向 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Reverb 发布广播无需启用该特性。

<a id="configuration" name="configuration"></a>
## 配置

Reverb 会从 `.env` 文件中的环境变量读取其服务器地址和应用设置。对于大多数本地配置，你只需设置应用凭据，其余配置保持默认值即可。

<a id="application-credentials" name="application-credentials"></a>
### 应用凭据

在浏览器或你的应用与 Reverb 通信之前，双方都需要匹配的应用凭据，以验证 WebSocket 连接和已签名的广播请求。请将 `REVERB_APP_ID`、`REVERB_APP_KEY` 和 `REVERB_APP_SECRET` 添加到你的 `.env` 文件中：

```ini
REVERB_APP_ID=my-app-id
REVERB_APP_KEY=my-app-key
REVERB_APP_SECRET=my-app-secret
```

`reverb:start` 读取的正是 `reverb` [广播连接](/rust/docs/0.x/broadcasting#configuration)所使用的那三个变量，因此你的应用和本地 Reverb 服务器能够保持同步，无需重复配置凭据。在启动服务器前请务必设置好这三个值，否则 `reverb:start` 将报错退出。

请将 `REVERB_APP_SECRET` 妥善保存在服务器端。浏览器只需要 `REVERB_APP_KEY`，你的 `.env` 文件会将其作为 `VITE_REVERB_APP_KEY` 暴露给 Vite。要了解如何启用 `BROADCAST_CONNECTION=reverb` 并在浏览器中配置 Echo，请参阅[事件广播指南](/rust/docs/0.x/broadcasting#installing-echo)。

<a id="server-address" name="server-address"></a>
### 服务器地址

默认情况下，Reverb 监听 `0.0.0.0` 的 `8080` 端口，从而接受来自所有网络接口的连接。如果你的机器上 `8080` 端口已被占用，或者你只想绑定到回环地址，请在 `.env` 文件中设置 `REVERB_SERVER_HOST` 和 `REVERB_SERVER_PORT`。

请注意区分 `REVERB_SERVER_HOST` / `REVERB_SERVER_PORT` 与 `REVERB_HOST` / `REVERB_PORT`。`REVERB_SERVER_HOST` 和 `REVERB_SERVER_PORT` 用于告诉 `reverb:start` 要绑定到哪个地址，而 `REVERB_HOST` 和 `REVERB_PORT` 则用于告诉你的应用和浏览器要连接到哪里。例如，Reverb 可以监听 `0.0.0.0:8080`，而你的应用和浏览器则连接到 `localhost:8080`：

```ini
REVERB_SERVER_HOST=0.0.0.0
REVERB_SERVER_PORT=8080

REVERB_HOST=localhost
REVERB_PORT=8080
```

如果本地环境有需要，你还可以在 `.env` 中配置另外两项可选的服务器设置：

| 变量 | 默认值 | 用途 |
| --- | --- | --- |
| `REVERB_SERVER_PATH` | 空 | 当反向代理将子路径转发到 Reverb 时，为每条 Reverb 路由添加路径前缀（例如 `/reverb`）。 |
| `REVERB_MAX_REQUEST_SIZE` | `10000` | 设置 Reverb 接受的最大 HTTP API 请求体大小（单位为字节）。超过此大小的请求将收到 `413` 响应。 |

<a id="tls" name="tls"></a>
### TLS

当你的本地应用通过 HTTPS 提供页面服务时，浏览器会阻止来自这些页面的不安全 `ws://` 连接。你可以在 `.env` 文件中将 `REVERB_SERVER_TLS_CERT` 指向一个 PEM 证书文件，让 `reverb:start` 直接提供 `wss://` 和 `https://` 服务。

你的应用的 `reverb` 广播器会信任操作系统的证书存储，因此由本地受信任的证书颁发机构签名的证书对浏览器和你的应用均适用。例如，你可以使用 [mkcert](https://github.com/FiloSottile/mkcert) 安装本地证书颁发机构，并在应用根目录下生成 `localhost` 证书：

```shell
mkcert -install
mkcert localhost
```

`mkcert localhost` 会创建 `localhost.pem` 和 `localhost-key.pem`。在 `.env` 中将 `REVERB_SERVER_TLS_CERT` 和 `REVERB_SERVER_TLS_KEY` 指向这些文件，将 `REVERB_HOST` 设置为该证书所覆盖的主机名，并将 `REVERB_SCHEME` 设置为 `https`：

```ini
REVERB_SERVER_TLS_CERT=localhost.pem
REVERB_SERVER_TLS_KEY=localhost-key.pem

REVERB_HOST=localhost
REVERB_SCHEME=https
```

设置 `REVERB_SCHEME=https` 后，Echo 将通过 `wss://` 连接，而你的应用将通过 `https://` 发布广播。一旦设置了 `REVERB_SERVER_TLS_CERT`，`reverb:start` 在其端口上将仅接受 TLS 连接，并在启动时输出 `Reverb running at wss://…`。

相对路径会基于应用的基础路径进行解析，并且证书文件中可以在服务器证书之后包含中间证书。仅当私钥位于单独的文件中时，才需要设置 `REVERB_SERVER_TLS_KEY`。未设置 `REVERB_SERVER_TLS_KEY` 时，`reverb:start` 会从证书文件中读取私钥。如果证书文件中不包含私钥，`reverb:start` 将报错退出，并提示你设置 `REVERB_SERVER_TLS_KEY`。

<a id="allowed-origins" name="allowed-origins"></a>
### 允许的源

默认情况下，Reverb 接受来自任何源（`*`）的 WebSocket 连接。如果你想在本地开发时模拟更严格的源规则，请将 `REVERB_APP_ALLOWED_ORIGINS` 设置为逗号分隔的主机名列表：

```ini
REVERB_APP_ALLOWED_ORIGINS=localhost,*.myapp.test
```

Reverb 会将每一项与浏览器 `Origin` 请求头中的主机名进行比较，因此请列出主机名，而不是包含协议方案或端口的完整 URL。`*` 通配符可匹配主机名中的任意字符序列。例如，`*.myapp.test` 允许 `http://app.myapp.test:5173`，同时会拒绝 `https://myapp.test` 以及不包含 `Origin` 请求头的连接。

<a id="connection-timeouts-and-limits" name="connection-timeouts-and-limits"></a>
### 连接超时与限制

Reverb 会检查空闲连接是否仍然存活，并为每个应用限制消息大小和订阅数量。默认值适用于大多数本地开发场景，你也可以在 `.env` 中覆盖其中任意一项：

| 变量 | 默认值 | 用途 |
| --- | --- | --- |
| `REVERB_APP_PING_INTERVAL` | `60` | 连接在保持静默多少秒后由 Reverb 发送 ping 探测。如果该连接随后再次保持静默同样长的秒数，Reverb 将关闭它。 |
| `REVERB_APP_ACTIVITY_TIMEOUT` | `30` | 浏览器在未收到 Reverb 任何消息的情况下等待多少秒后发送 ping。 |
| `REVERB_APP_MAX_MESSAGE_SIZE` | `10000` | 浏览器可发送的最大 WebSocket 消息大小（单位为字节）。 |
| `REVERB_APP_MAX_CONNECTIONS` | 无限制 | 应用允许同时打开的最大 WebSocket 连接数。 |
| `REVERB_APP_MAX_CHANNELS_PER_CONNECTION` | `1000` | 单个浏览器连接可同时订阅的最大频道数。 |
<a id="client-events" name="client-events"></a>
### 客户端事件

当浏览器使用 Echo 的 `whisper` 方法发送诸如正在输入指示器之类的[客户端事件](/rust/docs/0.x/broadcasting#client-events)时，Reverb 会将这些 `client-` 事件直接中继到频道上的其他订阅者。`REVERB_APP_ACCEPT_CLIENT_EVENTS_FROM` 变量控制哪些连接可以发送这些事件：

- `members`（默认）：仅允许已订阅该频道的连接发送客户端事件。在存在频道（presence channel）上，Reverb 会附加发送者的 presence `user_id`，这样浏览器就无法冒充其他成员。
- `all`：允许任何已建立的连接发送客户端事件，即使该连接尚未订阅该频道。
- `none`：禁用客户端事件，并对每个客户端事件回复错误响应。

例如，要为本地应用关闭客户端事件，可在 `.env` 中将该变量设置为 `none`：

```ini
REVERB_APP_ACCEPT_CLIENT_EVENTS_FROM=none
```

<a id="rate-limiting" name="rate-limiting"></a>
### 限流

Reverb 可以限制每个浏览器连接在指定时间窗口内可发送的消息数量。限流默认处于关闭状态，你可以在测试前端如何处理受限连接时于 `.env` 中开启它：

```ini
REVERB_APP_RATE_LIMITING_ENABLED=true
REVERB_APP_RATE_LIMIT_MAX_ATTEMPTS=60
REVERB_APP_RATE_LIMIT_DECAY_SECONDS=60
REVERB_APP_RATE_LIMIT_TERMINATE=false
```

每个时间窗口从连接发送第一条消息时开始计算，并持续 `REVERB_APP_RATE_LIMIT_DECAY_SECONDS` 秒（默认 `60`）。在该时间窗口内，连接最多可发送 `REVERB_APP_RATE_LIMIT_MAX_ATTEMPTS` 条消息（默认 `60`）。当连接超出限制时，Reverb 默认会返回限流错误并保持连接打开。若要改为直接关闭连接，可设置 `REVERB_APP_RATE_LIMIT_TERMINATE=true`。

<a id="serving-multiple-applications" name="serving-multiple-applications"></a>
### 服务多个应用

环境变量用于配置单个应用，这已能满足大多数项目的需求。当你在本地机器上同时开发两个应用（例如前台商店和管理后台）时，只需在 `src/config/reverb.rs` [配置文件](/rust/docs/0.x/configuration#config-files)中注册第二个应用，一个本地 Reverb 服务器即可同时为它们提供服务。

从 `Reverb::from_env(env)` 开始以保留主应用的环境配置，使用 `App::new` 构建每个额外的应用，按需调整字段，然后将其添加到 `reverb.apps` 中：

```rust
// src/config/reverb.rs
use laravel::config::reverb::{App, ClientEvents, Reverb};
use laravel::config::{self, Env};

#[config::section]
fn reverb(env: &Env) -> Reverb {
    let mut reverb = Reverb::from_env(env);

    let mut admin = App::new(
        env.require::<String>("ADMIN_REVERB_APP_ID"),
        env.require::<String>("ADMIN_REVERB_APP_KEY"),
        env.require::<String>("ADMIN_REVERB_APP_SECRET"),
    );

    admin.allowed_origins = vec!["admin.myapp.test".into()];
    admin.client_events = ClientEvents::None;

    reverb.apps.push(admin);

    reverb
}
```

在 `src/config/mod.rs` 中声明 `mod reverb;`，以便应用加载该文件。

<a id="running-the-server" name="running-the-server"></a>
## 运行服务器

启用 `reverb` 特性并在 `.env` 中设置凭据后，即可使用 `reverb:start` 命令启动本地 Reverb 服务器：

```shell
laravel reverb:start
```

Reverb 默认监听 `0.0.0.0:8080`，并在就绪后输出其 WebSocket URL。按 `Ctrl+C` 可停止服务器，Reverb 会在退出前关闭所有已打开的连接。

如果需要在不修改 `.env` 的情况下为单次运行指定不同的主机或端口，请传入 `--host` 或 `--port`：

```shell
laravel reverb:start --host=127.0.0.1 --port=9000
```

如果你的部署在某个路径前缀下提供 Reverb 服务，可传入 `--path` 在本次运行中覆盖 `REVERB_SERVER_PATH`：

```shell
laravel reverb:start --path=/reverb
```

由于 Laravel 默认通过队列分发广播事件，因此需要在另一个终端中与 `laravel reverb:start` 一同运行 Web 服务器和[队列工作进程](/rust/docs/0.x/queues#running-the-worker)。运行 [`laravel dev`](/rust/docs/0.x/development#running-your-application-locally) 则会同时启动 Web 服务器、队列工作进程和 Vite。

<a id="debugging" name="debugging"></a>
### 调试

默认情况下，Reverb 仅输出其启动地址。当你需要排查漏发的事件或失败的订阅时，可以传入 `--debug` 以实时查看服务器活动：

```shell
laravel reverb:start --debug
```

启用 `--debug` 后，Reverb 会输出连接的建立与关闭、频道的订阅与取消订阅、whisper 消息、已发布事件及其接收者数量，以及协议错误。

<a id="production" name="production"></a>
## 生产环境

`reverb:start` 服务器仅用于本地开发。它以单进程运行，将所有连接和频道状态保存在内存中，且无法跨多台服务器扩展。

在生产环境中，请使用 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Reverb 服务，它会自动为你处理 TLS 和扩缩容。只需将生产环境的 `REVERB_APP_ID`、`REVERB_APP_KEY`、`REVERB_APP_SECRET`、`REVERB_HOST`、`REVERB_PORT` 和 `REVERB_SCHEME` 变量指向你的 Laravel Cloud Reverb 集群，你的应用即可向其发布事件，而无需运行 `reverb:start`。
