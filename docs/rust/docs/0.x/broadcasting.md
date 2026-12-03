# 事件广播

- [简介](#introduction)
- [配置](#configuration)
- [广播事件](#broadcasting-events)
    - [频道](#channels)
    - [载荷](#the-payload)
    - [自定义广播](#custom-broadcasts)
- [授权订阅](#authorizing-subscriptions)
- [接收广播](#receiving-broadcasts)
    - [安装 Echo](#installing-echo)
    - [监听事件](#listening-for-events)
    - [公共频道与 Presence 频道](#public-and-presence-channels)
    - [客户端事件](#client-events)
    - [连接状态](#connection-status)
- [分发选项](#dispatch-options)
- [一次性广播](#one-off-broadcasts)
- [队列与事务](#delivery-and-transactions)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

在许多现代 Web 应用中，WebSocket 为实时动态更新的用户界面提供支持。当订单发货、部署完成或团队成员加入房间时，你的应用可以通过 WebSocket 连接将[事件](/rust/docs/0.x/events)广播到浏览器，而无需让页面轮询服务器以获取变更。

试想一下，当仓库正在打包货物时，客户一直打开着订单页面。当订单发货时，你的应用会分发一个 `OrderShipped` 事件，其监听器会通过电子邮件发送快递单号。借助事件广播，同一个事件也会传送到客户的浏览器，使页面无需刷新即可显示快递单号。

Laravel 会将广播事件发布到 [Reverb](https://reverb.laravel.com) 服务器，由该服务器维护用户的 WebSocket 连接。每个事件都会发布到一个或多个命名频道，每个页面则使用 Laravel Echo 或 Inertia 的[实时属性（live props）](/rust/docs/0.x/inertia#live-props)来订阅所需的频道。任何人都可以订阅公共频道。你的应用负责授权对私有频道和 Presence 频道的订阅，其中 Presence 频道还会告知订阅者当前还有哪些其他用户正在订阅。

<a id="configuration" name="configuration"></a>
## 配置

`BROADCAST_CONNECTION` 环境变量控制 Laravel 如何发布广播：

| 连接 | 行为 |
| --- | --- |
| `reverb` | 将事件发布到 Reverb 服务器。 |
| `log` | 将每次广播的事件名称、频道和载荷写入日志，而不是实际发布。新建的应用在本地开发中默认使用此方式。 |
| `discard` | 丢弃所有广播且不记录日志。当 `BROADCAST_CONNECTION` 未设置或为空时选择此项。 |

要将事件广播到本机上的浏览器，你需要一个正在运行的 Reverb 服务器。针对本地开发，Laravel 在 `reverb` feature 下内置了一个服务器。请在 `Cargo.toml` 中为应用已启用的 `laravel-rust` features 添加 `reverb`：

```toml
[dependencies]
laravel-rust = { version = "0.1", features = ["database-postgres", "redis", "sqs", "reverb"] }
```

接下来，在 `.env` 文件中将 `BROADCAST_CONNECTION` 切换为 `reverb` 并设置凭据。本地 Reverb 服务器会读取与 `reverb` 广播连接相同的 `REVERB_APP_ID`、`REVERB_APP_KEY` 和 `REVERB_APP_SECRET` 变量，因此像下面这样的配置无需额外设置即可用于本地开发：

```ini
BROADCAST_CONNECTION=reverb
REVERB_APP_ID=my-app
REVERB_APP_KEY=my-key
REVERB_APP_SECRET=my-secret
REVERB_HOST=localhost
REVERB_PORT=8080
REVERB_SCHEME=http
```

请将 `REVERB_APP_SECRET` 保存在服务器端。浏览器只需要应用密钥（application key）。

使用 `reverb:start` 命令启动本地 Reverb 服务器：

```shell
laravel reverb:start
```

要了解更多关于配置和运行本地服务器的信息，请参阅 [WebSockets 指南](/rust/docs/0.x/websockets)。在生产环境中，请使用 Laravel Cloud 托管的 [Reverb 服务器](https://laravel.com/cloud/docs/resources/websockets)，而不要运行 `reverb:start`。

Laravel 通过[队列](/rust/docs/0.x/queues)投递广播。要在本地让事件到达浏览器，你的应用、[队列工作进程](/rust/docs/0.x/queues#running-the-worker)以及 `laravel reverb:start` 都需要同时处于运行状态。由于 `laravel dev` 会启动你的应用、队列工作进程和 Vite，请在单独的终端中与 `laravel dev` 并行运行 `laravel reverb:start`。你可以使用 `BROADCAST_QUEUE_CONNECTION` 和 `BROADCAST_QUEUE` 指定专用的队列连接或队列名称，它们默认使用应用的默认队列连接和队列。如果某条广播需要立即到达浏览器而无需等待工作进程，你可以[立即发布它](#delivery-and-transactions)。

<a id="broadcasting-events" name="broadcasting-events"></a>
## 广播事件

通过在 `#[event(broadcast(..))]` 属性中列出频道，即可广播任何[事件](/rust/docs/0.x/events#defining-events)。例如，下面这个 `OrderShipped` 事件会在其对应订单的私有频道上进行广播：

```rust
use laravel::event::Event;

#[derive(Event)]
#[event(broadcast(private = "orders.{order_id}"))]
pub struct OrderShipped {
    pub order_id: i64,
    pub tracking_number: String,
    pub(crate) internal_note: String,
}
```

像往常一样分发该事件，例如在将订单标记为已发货的处理器中分发：

```rust
use crate::events::OrderShipped;

OrderShipped {
    order_id: 42,
    tracking_number: "TRACK-123".into(),
    internal_note: "Packed by warehouse B".into(),
}
.dispatch()
.await?;
```

这会向 `private-orders.42` 频道发布一个 `OrderShipped` 事件，其载荷中包含 `order_id` 和 `tracking_number`。为该事件注册的任何[监听器](/rust/docs/0.x/events#defining-listeners)仍会照常运行。

<a id="channels" name="channels"></a>
### 频道

使用 `public`、`private` 或 `presence` 来选择每个频道的可见性，并可重复使用它们以在多个频道上广播。每个 `{field}` 占位符都会被替换为事件上对应字段的值，包括私有字段。[模型](/rust/docs/0.x/models)字段会格式化为其路由键（route key），以便你的[频道授权回调](#authorizing-subscriptions)可以重新绑定该模型：

```rust
use laravel::event::Event;

use crate::models::Order;

#[derive(Event)]
#[event(broadcast(
    name = "order.shipped",
    private = "orders.{order}",
    private = "users.{user_id}",
    public = "shipping",
))]
pub struct OrderShipped {
    pub order: Order,
    pub user_id: i64,
}
```

对于特定用户或特定订单的更新，请使用私有频道，因为任何人都可以订阅公共频道。

默认情况下，事件会以其结构体名称进行广播，例如 `OrderShipped`。你可以使用 `name` 选项覆盖此名称。在 Echo 中[监听事件](#listening-for-events)时，任何包含点号的自定义名称都需要在前面加上前导点号，例如 `'.order.shipped'`。

<a id="the-payload" name="the-payload"></a>
### 载荷

Laravel 会根据事件的 `pub` 字段构建广播载荷，并忽略私有字段和 `pub(crate)` 字段。载荷中包含的每个 `pub` 字段都必须实现 `Serialize`。你还可以使用属性对单个 `pub` 字段进行重命名或排除：

```rust
use laravel::event::Event;

#[derive(Event)]
#[event(broadcast(private = "orders.{order_id}"))]
pub struct OrderShipped {
    pub order_id: i64,
    #[event(rename = "trackingNumber")]
    pub tracking_number: String,
    #[event(skip)]
    pub warehouse: String,
    pub(crate) internal_note: String,
}
```

在此示例中，`order_id` 和 `trackingNumber` 会发送到浏览器，而 `warehouse` 和 `internal_note` 则会被忽略。

频道上的每位订阅者都会收到相同的载荷，因此请只包含每位已授权订阅者都有权查看的数据。

<a id="custom-broadcasts" name="custom-broadcasts"></a>
### 自定义广播

当属性宏不够灵活时——例如当你需要自定义载荷结构，或者只想在特定条件下广播时——可以使用 `#[event(broadcast)]` 标记该事件并实现 `Broadcast` Trait。实现 `broadcast_on` 以返回频道列表，并可选择性地实现 `broadcast_with`（用于自定义载荷）、`broadcast_as`（用于自定义事件名称）以及 `broadcast_when`（用于按条件跳过广播）：

```rust
use laravel::broadcast::{Broadcast, Channel};
use laravel::event::Event;
use serde_json::{Value, json};

#[derive(Event)]
#[event(broadcast)]
pub struct OrderUpdated {
    pub order_id: i64,
    pub status: String,
    notify: bool,
}

impl Broadcast for OrderUpdated {
    fn broadcast_on(&self) -> laravel::Result<Vec<Channel>> {
        Ok(vec![Channel::private(format!("orders.{}", self.order_id))?])
    }

    fn broadcast_with(&self) -> laravel::Result<Value> {
        Ok(json!({ "id": self.order_id, "status": self.status }))
    }

    fn broadcast_when(&self) -> bool {
        self.notify
    }
}
```

`broadcast_with` 必须返回一个 JSON 对象。当 `broadcast_when` 返回 `false` 时，Laravel 会跳过本次广播，但仍会运行该事件的监听器。要向 Inertia 的实时属性推送更新后的值，请按照 [Inertia 指南](/rust/docs/0.x/inertia#broadcast-new-values)中的说明实现 `broadcast_props`。

<a id="authorizing-subscriptions" name="authorizing-subscriptions"></a>
## 授权订阅

在浏览器能够订阅私有频道或 Presence 频道之前，Echo 会向你的应用发送一个授权请求，以验证当前用户是否有权监听。新建的应用会在 `src/routes/channels.rs` 中注册频道，`src/app.rs` 会将其传递给 `routing.channels`，从而在 `POST /broadcasting/auth` 处响应 Echo 的请求。每个频道都将一个模式（pattern）与一个授权回调配对，该回调接受与[处理器](/rust/docs/0.x/handlers)相同的参数，例如 `Authenticated<User>`、`Auth<User>`、`Inject<T>`、`Params` 以及模型。

例如，假设你的应用有一个 `Order` [模型](/rust/docs/0.x/models)，并且每个用户都有一个 `team_id` 字段。以下频道定义允许已登录用户订阅自己的订单以及其所属团队的 Presence 频道：

```rust
use laravel::broadcast::{Channels, Member};
use laravel::prelude::*;
use serde_json::json;

use crate::models::{Order, User};

pub fn routes(channel: &mut Channels) {
    channel.private("orders.{order}", order);
    channel.presence("teams.{team}", team);
}

async fn order(order: Order, user: Authenticated<User>) -> bool {
    order.user_id == user.id
}

async fn team(Params(team): Params<i64>, user: Authenticated<User>) -> laravel::Result<Option<Member>> {
    if user.team_id != team {
        return Ok(None);
    }

    Ok(Some(Member::new(
        user.id.to_string(),
        json!({ "id": user.id, "name": user.name }),
    )?))
}
```

提取 `Authenticated<User>` 会自动以 `403` 响应拒绝访客，而不会调用你的回调或重定向到登录页面。如果某个频道需要改为检查可选的身份验证状态，请提取 `Auth<User>`。

私有频道回调返回 `true` 表示授权订阅，返回 `false` 表示拒绝订阅。Presence 频道回调返回 `Some(Member)`（其中包含频道上其他订阅者可见的成员数据）表示允许订阅，返回 `None` 表示拒绝订阅。请只包含频道上每位订阅者都有权查看的成员字段。

频道模式会省略 `private-` 或 `presence-` 前缀，且每个 `{parameter}` 匹配单个以点号分隔的片段。浏览器无法订阅任何尚未注册的私有频道或 Presence 频道。

回调会像处理器一样绑定模型，按名称匹配每个[路由参数](/rust/docs/0.x/models#route-model-binding)，因此 `order: Order` 会读取 `{order}`。与嵌套路由一样，`teams.{team}.orders.{order}` 会将订单的作用域限定在该团队内。如果不存在匹配的记录或参数解析失败，Laravel 会直接以 `403` 响应拒绝订阅，而不会调用你的回调：

```rust
use laravel::broadcast::Channels;
use laravel::prelude::*;

use crate::models::{Order, Team, User};

pub fn routes(channel: &mut Channels) {
    channel.private("teams.{team}.orders.{order}", team_order);
}

async fn team_order(team: Team, order: Order, user: Authenticated<User>) -> bool {
    user.team_id == team.id && order.user_id == user.id
}
```

新建的应用在 `src/routes/channels.rs` 中包含一个返回 `true` 的示例 `example-channel`；请将其替换为你自己的频道。

> [!WARNING]
> 仅仅注册频道本身并不会强制要求身份验证。如果回调未检查用户就直接返回 `true`，则访客同样可以订阅该频道。

<a id="receiving-broadcasts" name="receiving-broadcasts"></a>
## 接收广播

在浏览器中，[Laravel Echo](https://github.com/laravel/echo) 负责订阅频道并监听事件。Echo 提供了能够与 Laravel 的 React 前端无缝集成的 React Hooks。

如果某个页面只需要在事件到达时重新加载或更新其 Inertia props，请使用[实时属性（live props）](/rust/docs/0.x/inertia#live-props)，而无需手动编写 Echo 监听器。

<a id="installing-echo" name="installing-echo"></a>
### 安装 Echo

Reverb 使用 Pusher 协议，因此请将 Echo 的 React 包与 `laravel-echo` 和 `pusher-js` 一同安装：

```shell
npm install @laravel/echo-react laravel-echo pusher-js
```

Echo 会从 Vite 的环境变量中读取 Reverb 服务器的地址。你应用的 `.env` 文件会将这些值暴露给 Vite，以便浏览器能够建立连接（仅共享应用密钥，绝不共享密钥 secret）：

```ini
VITE_REVERB_APP_KEY="${REVERB_APP_KEY}"
VITE_REVERB_HOST="${REVERB_HOST}"
VITE_REVERB_PORT="${REVERB_PORT}"
VITE_REVERB_SCHEME="${REVERB_SCHEME}"
```

接下来，在 `resources/js/app.tsx` 顶部配置一次 Echo：

```js
import { configureEcho } from '@laravel/echo-react';

configureEcho({
    broadcaster: 'reverb',
    namespace: false,
});
```

默认情况下，Echo 会在事件名称前加上 `App.Events` 前缀，而 Laravel Rust 的事件并不使用该前缀。设置 `namespace: false` 可以禁用该前缀，从而使你能够直接按照事件广播时的确切名称（例如 `'OrderShipped'`）来监听事件。

最后，使用 `npm run build` 重新构建你的前端资源，或在本地开发期间运行 `laravel dev`。
<a id="listening-for-events" name="listening-for-events"></a>
### 监听事件

在组件中调用 `useEcho`，并传入频道名称、事件名称和回调函数。Echo 会自动授权私有频道订阅，并在组件卸载时离开该频道：

```js
import { useEcho } from '@laravel/echo-react';

export function OrderStatus({ order }) {
    useEcho(`orders.${order.id}`, 'OrderShipped', (event) => {
        console.log(event.tracking_number);
    });

    // ...
}
```

回调函数会接收事件的负载（payload）。要在同一频道上监听多个事件，可以传入一个事件名称数组：

```js
useEcho(`orders.${order.id}`, ['OrderShipped', 'OrderCancelled'], (event) => {
    console.log(event.order_id);
});
```

在 TypeScript 中，可以传入类型参数来为事件负载指定类型：

```ts
type OrderShippedPayload = {
    order_id: number;
    tracking_number: string;
};

useEcho<OrderShippedPayload>(`orders.${order.id}`, 'OrderShipped', (event) => {
    console.log(event.tracking_number);
});
```

`useEcho` 还会返回辅助函数，用于暂停监听、恢复监听或提前离开频道：

```js
const { stopListening, listen, leaveChannel } = useEcho(
    `orders.${order.id}`,
    'OrderShipped',
    (event) => {
        console.log(event.tracking_number);
    },
);

// Stop listening without leaving the channel...
stopListening();

// Start listening again...
listen();

// Leave the channel...
leaveChannel();
```

> [!WARNING]
> 即使设置了 `namespace: false`，Echo 也会将事件名称中的点号转换为反斜杠。对于任何包含点号的事件名称，请在前面加上前导点号（例如 `'.order.shipped'` 或 `'.export.progress'`），这样 Echo 就会按原样使用该名称。

<a id="public-and-presence-channels" name="public-and-presence-channels"></a>
### 公共频道与 Presence 频道

`useEcho` 默认订阅私有频道。要订阅公共频道，请使用 `useEchoPublic`：

```js
import { useEchoPublic } from '@laravel/echo-react';

useEchoPublic('deploys', 'DeployFinished', (event) => {
    console.log(event.environment);
});
```

Presence 频道还会追踪当前已订阅的用户。使用 `useEchoPresence` 进行订阅，然后为该频道附加 `here`、`joining` 和 `leaving` 回调。`here` 会接收当前已在线的成员列表，而当用户加入或离开时，`joining` 和 `leaving` 会接收单个成员对象。每个成员对象都与你的频道授权回调所返回的 `Member` 负载结构一致：

```js
import { useEffect, useState } from 'react';
import { useEchoPresence } from '@laravel/echo-react';

export function TeamMembers({ team }) {
    const [members, setMembers] = useState([]);
    const { channel } = useEchoPresence(`teams.${team.id}`);

    useEffect(() => {
        channel()
            ?.here((members) => setMembers(members))
            .joining((member) => setMembers((members) => [...members, member]))
            .leaving((member) =>
                setMembers((members) =>
                    members.filter((other) => other.id !== member.id),
                ),
            );
    }, [channel]);

    return members.map((member) => <span key={member.id}>{member.name}</span>);
}
```

<a id="client-events" name="client-events"></a>
### 客户端事件

有时浏览器需要直接通知其他浏览器而无需请求应用服务器，例如显示“正在输入”状态提示。可以使用 `whisper` 通过 Reverb 发送客户端事件，并使用 `listenForWhisper` 接收这些事件。客户端事件适用于私有频道和 Presence 频道：

```js
import { useEffect } from 'react';
import { useEchoPresence } from '@laravel/echo-react';

export function MessageBox({ team, user }) {
    const { channel } = useEchoPresence(`teams.${team.id}`);

    useEffect(() => {
        channel()?.listenForWhisper('typing', (event) => {
            console.log(`${event.name} is typing...`);
        });
    }, [channel]);

    const typing = () => channel()?.whisper('typing', { name: user.name });

    return <textarea onChange={typing} />;
}
```

<a id="connection-status" name="connection-status"></a>
### 连接状态

要显示浏览器是否已连接到 Reverb，可以调用 `useConnectionStatus`。它会返回 `connected`、`connecting`、`reconnecting`、`disconnected` 或 `failed`：

```js
import { useConnectionStatus } from '@laravel/echo-react';

export function ConnectionIndicator() {
    const status = useConnectionStatus();

    return <div>Connection: {status}</div>;
}
```

<a id="dispatch-options" name="dispatch-options"></a>
## 分发选项

通常，触发某项操作的浏览器已经反映了该变更，不需要再接收该广播。要排除当前用户的浏览器标签页，请使用 `broadcast::event` 分发事件并调用 `to_others`：

```rust
use laravel::broadcast;

use crate::events::OrderShipped;

broadcast::event(OrderShipped {
    order_id: 42,
    tracking_number: "TRACK-123".into(),
    internal_note: "Packed by warehouse B".into(),
})
.to_others()
.await?;
```

`to_others` 会从请求的 `X-Socket-ID` 请求头中读取 socket ID，并仅排除该浏览器标签页，从而保留该用户其他已打开标签页的订阅。如果请求中不包含 socket ID，`to_others` 会向所有客户端广播。

要在每次 Inertia 请求（包括没有[实时属性](/rust/docs/0.x/inertia#live-props)的页面）中自动发送 `X-Socket-ID` 请求头，请在 `resources/js/app.tsx` 中与 `configureEcho` 一起注册一个 socket ID 解析器：

```js
import { socketId } from '@inertiajs/react';
import { configureEcho, echo } from '@laravel/echo-react';

configureEcho({
    broadcaster: 'reverb',
    namespace: false,
});

socketId.resolveUsing(() => echo().socketId());
```

当使用 `fetch` 发起请求时，可以从 Echo 的 `useSocketId` hook 中读取 socket ID，并将其传入 `X-Socket-ID` 请求头中。在请求上下文之外（例如在队列任务内部），你可以直接使用 `except_socket("123.456")` 来排除特定的 socket。

`broadcast::event` 会像 `dispatch` 一样分发事件并运行其监听器，同时还提供以下额外选项：

| 方法 | 效果 |
| --- | --- |
| `to_others()` | 排除发送当前请求的浏览器标签页。 |
| `except_socket(id)` | 排除指定的 socket ID。 |
| `via(name)` | 通过指定名称的广播连接发布。 |
| `on_connection(name)`, `on_queue(name)` | 通过指定的队列连接或队列投递广播。 |

<a id="one-off-broadcasts" name="one-off-broadcasts"></a>
## 一次性广播

有些消息不需要专门定义一个事件结构体，例如长时间运行导出任务的进度更新。你可以通过传入事件名称和负载直接向频道发布消息。例如，一个导出报表的任务可以使用其 `export_id` 来广播进度：

```rust
use laravel::broadcast;
use serde_json::json;

broadcast::private(format!("exports.{export_id}"))
    .send("export.progress", json!({ "percent": 75 }))
    .await?;
```

`broadcast::public`、`broadcast::private` 和 `broadcast::presence` 接收不带前缀的频道名称。`send` 会像广播事件一样通过队列投递，而 `send_now` 则会立即发布。两者都支持所有的[分发选项](#dispatch-options)。由于上面的事件名称包含点号，因此在 Echo 中监听时需要加上前导点号：`'.export.progress'`。

一次性广播不会分发应用事件，因此不会运行任何监听器。

<a id="delivery-and-transactions" name="delivery-and-transactions"></a>
## 队列与事务

分发广播事件时会先准备其频道和负载，然后将一个任务推送到队列中进行发布。如果 Reverb 暂时不可达，该任务会自动重试。如果 Reverb 拒绝了该广播（例如因为 `REVERB_APP_SECRET` 无效），该任务会立即失败并附带 Reverb 的错误信息。在[数据库事务](/rust/docs/0.x/events#database-transactions)内部，广播会等待事务提交后再执行，而事务回滚会将其丢弃，从而确保浏览器永远不会收到已回滚数据的更新。

如果不想通过队列发布，可以在 `broadcast` 属性中添加 `immediately`。这样分发时会立即发布并直接返回任何 Reverb 错误。在事务内部，广播仍会等待提交完成，且 `db::transaction` 会将任何发布失败作为 `AfterCommitError` 返回：

```rust
use laravel::event::Event;

#[derive(Event)]
#[event(broadcast(public = "orders", immediately))]
pub struct OrderShipped {
    pub order_id: i64,
}
```

大多数应用应该让事件广播保持在队列中运行，这样 Reverb 服务中断时才不会导致传入请求失败。只有当更新必须在不等待队列工作进程的情况下送达浏览器时，才应使用 `immediately`。

<a id="testing" name="testing"></a>
## 测试

在测试中调用 `broadcast::fake()` 可以将广播记录在内存中，而不是实际发布它们。事件的监听器仍会照常运行：

```rust
use laravel::broadcast;
use laravel::testing::prelude::*;

use crate::events::OrderShipped;

#[laravel::test]
async fn shipping_an_order_broadcasts_it(_app: Application) -> laravel::Result<()> {
    let broadcasts = broadcast::fake();

    OrderShipped {
        order_id: 42,
        tracking_number: "TRACK-123".into(),
        internal_note: "Packed by warehouse B".into(),
    }
    .dispatch()
    .await?;

    broadcasts.assert_broadcasted_where::<OrderShipped>(|event| {
        event.channels == ["private-orders.42"]
            && event.payload["tracking_number"] == "TRACK-123"
            && event.payload.get("internal_note").is_none()
    });

    Ok(())
}
```

广播模拟（broadcast fake）还提供了 `assert_broadcasted`、`assert_broadcasted_times`、`assert_not_broadcasted` 和 `assert_nothing_broadcasted`。要检查一次性广播，可以通过事件名称进行查找：

```rust
use serde_json::json;

let records = broadcasts.broadcast_named("export.progress");

assert_eq!(records[0].channels, ["private-exports.42"]);
assert_eq!(records[0].payload, json!({ "percent": 75 }));
```

[事件模拟](/rust/docs/0.x/events#testing-events)只会记录事件而不会对其进行广播，因此在测试广播时应单独使用 `broadcast::fake()`。
