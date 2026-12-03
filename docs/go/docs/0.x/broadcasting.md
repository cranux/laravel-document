# 事件广播

- [简介](#introduction)
- [配置](#configuration)
- [广播事件](#broadcasting-events)
    - [频道](#channels)
    - [负载数据](#the-payload)
    - [自定义广播](#custom-broadcasts)
- [授权订阅](#authorizing-subscriptions)
- [接收广播](#receiving-broadcasts)
    - [安装 Echo](#installing-echo)
    - [监听事件](#listening-for-events)
    - [公共频道与存在频道](#public-and-presence-channels)
    - [客户端事件](#client-events)
    - [连接状态](#connection-status)
- [分发选项](#dispatch-options)
- [一次性广播](#one-off-broadcasts)
- [队列与事务](#delivery-and-transactions)
- [测试](#testing)


<a id="introduction" name="introduction"></a>
## 简介

在许多现代 Web 应用中，WebSocket 为实时、动态更新的用户界面提供了支持。当订单发货、部署完成或团队成员加入房间时，你的应用可以通过 WebSocket 连接将其[事件](/go/docs/0.x/events)广播到浏览器，而无需让页面轮询服务器来检查变更。

试想一下，当仓库正在打包货物时，客户一直打开着订单页面。当订单发货时，你的应用会分发一个 `OrderShipped` 事件，其监听器会通过电子邮件发送物流单号。借助事件广播，同一个事件也会到达客户的浏览器，从而使页面无需刷新即可显示物流单号。

Laravel 会将广播事件发布到 [Reverb](https://reverb.laravel.com) 服务器，由该服务器维护用户的 WebSocket 连接。每个事件都会发布到一个或多个命名频道，而每个页面则使用 Laravel Echo 或 Inertia 的[实时属性（live props）](/go/docs/0.x/inertia#live-props)来订阅它所需的频道。任何人都可以订阅公共频道。你的应用负责对私有频道和存在频道的订阅进行授权，其中存在频道还会告知订阅者当前还有哪些其他用户正在订阅。

<a id="configuration" name="configuration"></a>
## 配置

`BROADCAST_CONNECTION` 环境变量用于控制 Laravel 如何发布广播：

| 连接 | 行为 |
| --- | --- |
| `reverb` | 将事件发布到 Reverb 服务器。 |
| `log` | 将每次广播的事件名称、频道和负载数据写入日志，而不实际发布。新应用在本地开发中默认使用此项。 |
| `discard` | 丢弃所有广播且不记录日志。当未设置 `BROADCAST_CONNECTION` 时默认选用此项。 |

只有 Reverb 服务器才能为订阅签名，因此在使用 `log` 或 `discard` 时，即使你的回调允许订阅，Laravel 也会以 `403` 状态码拒绝所有对私有频道或存在频道的订阅请求。要在浏览器中测试私有频道，请在本地运行 Reverb 并切换到 `reverb` 连接。

要将事件广播到本机上的浏览器，你需要一个正在运行的 Reverb 服务器。Laravel 通过 `reverb:start` 命令内置了一个本地 Reverb 服务器。首先，在 `.env` 文件中将 `BROADCAST_CONNECTION` 切换为 `reverb` 并设置凭据。本地 Reverb 服务器与 `reverb` 广播连接读取相同的 `REVERB_APP_ID`、`REVERB_APP_KEY` 和 `REVERB_APP_SECRET` 变量，因此下面这样的值无需额外配置即可用于本地开发：

```ini
BROADCAST_CONNECTION=reverb
REVERB_APP_ID=my-app
REVERB_APP_KEY=my-key
REVERB_APP_SECRET=my-secret
REVERB_HOST=localhost
REVERB_PORT=8080
REVERB_SCHEME=http
```

请将 `REVERB_APP_SECRET` 保存在服务端。浏览器端只需要应用密钥（App Key）。

使用 `reverb:start` 命令启动本地 Reverb 服务器：

```shell
laravel reverb:start
```

要了解有关配置和运行本地服务器的更多信息，请查阅 [WebSockets 指南](/go/docs/0.x/websockets)。在生产环境中，请使用 Laravel Cloud 托管的 [Reverb 服务器](https://laravel.com/cloud/docs/resources/websockets)，而不要运行 `reverb:start`。

Laravel 通过你的[队列](/go/docs/0.x/queues)投递广播。要在本地让事件到达浏览器，你的应用、[队列工作进程](/go/docs/0.x/queues#running-the-worker)以及 `laravel reverb:start` 都需要处于运行状态。由于 `laravel dev` 会启动你的应用、队列工作进程和 Vite，请在另一个终端中与 `laravel dev` 并行运行 `laravel reverb:start`。你可以使用 `BROADCAST_QUEUE_CONNECTION` 和 `BROADCAST_QUEUE` 指定专用的队列连接或队列名称，它们默认使用应用的默认队列连接和默认队列。如果某次广播需要不等待工作进程直接到达浏览器，你可以[立即发布它](#delivery-and-transactions)。

<a id="broadcasting-events" name="broadcasting-events"></a>
## 广播事件

只要为任何[事件](/go/docs/0.x/events#defining-events)添加一个返回频道列表的 `BroadcastOn` 方法，即可将其广播出去。例如，应用 `events` 包中的这个 `OrderShipped` 事件会在其对应订单的私有频道上进行广播：

```go
package events

import (
	"fmt"

	"go.laravel.com/broadcast"
)

type OrderShipped struct {
	OrderID        int64  `json:"order_id"`
	TrackingNumber string `json:"tracking_number"`
	InternalNote   string `json:"-"`
}

func (e OrderShipped) BroadcastOn() []broadcast.Channel {
	return []broadcast.Channel{broadcast.Private(fmt.Sprintf("orders.%d", e.OrderID))}
}
```

像往常一样分发该事件即可，例如在将订单标记为已发货的处理器中分发：

```go
package orders

import (
	"go.laravel.com/event"
	"go.laravel.com/web"

	"app/events"
)

func Ship(r *web.Request) *web.Response {
	// Ship the order...

	err := event.Dispatch(r, events.OrderShipped{
		OrderID:        42,
		TrackingNumber: "TRACK-123",
		InternalNote:   "Packed by warehouse B",
	})
	if err != nil {
		return web.Fail(err)
	}

	return web.NoContent()
}
```

这会将一个负载数据中包含 `order_id` 和 `tracking_number` 的 `OrderShipped` 事件发布到 `private-orders.42` 频道。为该事件注册的任何[监听器](/go/docs/0.x/events#defining-listeners)仍会照常运行。Laravel 会在运行监听器之前先广播该事件，并且广播失败不会阻止监听器的执行，因此即使 Reverb 发生故障，也不会导致客户收不到物流单号邮件。`event.Dispatch` 仍会返回广播产生的错误，并与任何监听器的错误合并在一起。

<a id="channels" name="channels"></a>
### 频道

使用 `broadcast.Public`、`broadcast.Private` 或 `broadcast.Presence` 来选择每个频道的可见性。每个函数都接收不带 `private-` 或 `presence-` 前缀的频道名称。要在多个频道上广播（例如订单自身的频道、所属客户的频道以及一个公共发货看板），请将它们逐一返回：

```go
type OrderShipped struct {
	OrderID int64 `json:"order_id"`
	UserID  int64 `json:"user_id"`
}

func (e OrderShipped) BroadcastOn() []broadcast.Channel {
	return []broadcast.Channel{
		broadcast.Private(fmt.Sprintf("orders.%d", e.OrderID)),
		broadcast.Private(fmt.Sprintf("users.%d", e.UserID)),
		broadcast.Public("shipping"),
	}
}
```

对于特定于用户或订单的更新，请使用私有频道，因为任何人都可以订阅公共频道。频道名称的各个部分应使用点号分隔，例如 `orders.42`，因为频道名称只能包含字母、数字以及 `_ - = @ , . ;`。

<a id="the-payload" name="the-payload"></a>
### 负载数据

Laravel 会根据事件的 JSON 编码结果构建广播负载数据，因此事件的 `json` 标签决定了浏览器接收到的内容。标签可以重命名字段，`json:"-"` 会忽略该字段，而未导出的字段则永远不会被发送：

```go
type OrderShipped struct {
	OrderID        int64  `json:"order_id"`
	TrackingNumber string `json:"trackingNumber"`
	Warehouse      string `json:"-"`
	internalNote   string
}
```

在此示例中，`order_id` 和 `trackingNumber` 会发送到浏览器，而 `Warehouse` 和 `internalNote` 会被忽略。

频道上的每位订阅者都会收到相同的负载数据，因此请只包含每位已授权订阅者都有权查看的数据。

<a id="custom-broadcasts" name="custom-broadcasts"></a>
### 自定义广播

有时事件本身的字段并不适合直接作为负载数据，例如当你需要自定义负载结构，或只希望在特定条件下进行广播时。Laravel 会在事件上查找几个可选方法：`BroadcastWith` 用于返回负载数据，`BroadcastAs` 用于返回事件名称，而 `BroadcastWhen` 返回 `false` 时则会跳过广播：

```go
package events

import (
	"fmt"

	"go.laravel.com/broadcast"
)

type OrderUpdated struct {
	OrderID int64
	Status  string
	Notify  bool
}

func (e OrderUpdated) BroadcastOn() []broadcast.Channel {
	return []broadcast.Channel{broadcast.Private(fmt.Sprintf("orders.%d", e.OrderID))}
}

func (e OrderUpdated) BroadcastWith() any {
	return map[string]any{"id": e.OrderID, "status": e.Status}
}

func (e OrderUpdated) BroadcastAs() string {
	return "order.updated"
}

func (e OrderUpdated) BroadcastWhen() bool {
	return e.Notify
}
```

`BroadcastWith` 必须返回一个能够编码为 JSON 对象的值。当 `BroadcastWhen` 返回 `false` 或 `BroadcastOn` 没有返回任何频道时，Laravel 会跳过广播，但仍会运行该事件的监听器。默认情况下，事件会以其类型名称进行广播，例如 `OrderUpdated`。在 Echo 中[监听事件](#listening-for-events)时，对于任何包含点号的自定义事件名称，都需要在前面加上前导点号，例如 `'.order.updated'`。

要将更新后的值推送到 Inertia 的实时属性（live props），请为事件添加一个 `BroadcastProps` 方法，详见 [Inertia 指南](/go/docs/0.x/inertia#broadcast-new-values)。这些属性会随负载数据一同传输，因此每位订阅者也都会收到它们。

<a id="authorizing-subscriptions" name="authorizing-subscriptions"></a>
## 授权订阅

在浏览器订阅私有频道或存在频道之前，Echo 会向你的应用发送一个授权请求，以验证当前用户是否有权监听。新应用会在 `routes/channels.go` 中注册其频道，而 `bootstrap/app.go` 会将其作为 `Routes.Channels` 传入，从而在 `POST /broadcasting/auth` 处处理 Echo 的请求。每个频道都将一个模式与一个接收请求的授权回调配对，因此该回调可以像[处理器](/go/docs/0.x/handlers)一样读取已登录用户和频道参数。

例如，假设你的应用有一个 `Order` [模型](/go/docs/0.x/models)，并且每个用户都有一个 `TeamID` 字段。以下频道定义允许用户订阅自己的订单以及其所在团队的存在频道：

```go
package routes

import (
	"strconv"

	"go.laravel.com/broadcast"
	"go.laravel.com/model"
	"go.laravel.com/routing"
	"go.laravel.com/web"

	"app/models"
)

func Channels(channel *routing.Channels) {
	channel.Private("orders.{order}", order)
	channel.Presence("teams.{team}", team)
}

func order(r *web.Request) (bool, error) {
	user := r.User[models.User]()
	if user == nil {
		return false, nil
	}

	order, err := model.FromRoute[models.Order](r, "order")
	if err != nil {
		return false, err
	}

	return order.UserID == user.ID, nil
}

func team(r *web.Request) (*broadcast.Member, error) {
	user := r.User[models.User]()
	if user == nil || strconv.FormatInt(user.TeamID, 10) != r.PathValue("team") {
		return nil, nil
	}

	return &broadcast.Member{
		ID:   strconv.FormatInt(user.ID, 10),
		Info: map[string]any{"id": user.ID, "name": user.Name},
	}, nil
}
```

私有频道的回调返回 `true` 表示授权订阅，返回 `false` 表示拒绝订阅。存在频道的回调返回一个包含对频道内其他订阅者可见成员数据的 `*broadcast.Member`，或返回 `nil` 表示拒绝订阅。请仅包含频道上每位订阅者都可以查看的成员字段，并且务必从已登录用户中读取这些字段，切勿从请求输入中获取。

频道模式会省略 `private-` 或 `presence-` 前缀，且每个 `{parameter}` 匹配单个以点号分隔的片段，回调可以通过 `r.PathValue` 读取该片段，或通过 `model.FromRoute` 将其绑定到模型。浏览器无法订阅任何尚未注册的私有频道或存在频道。

如果回调返回将会以 `401`、`403` 或 `404` 响应的错误（例如来自 `auth.Authenticated(r)`、`auth.Authorize` 或缺失模型的错误），Laravel 会以 `403` 拒绝该订阅，而不是重定向到登录页面。任何其他错误都会像处理器失败一样使请求失败。浏览器只会得知订阅被拒绝，因此 Laravel 会将该原因连同频道名称一起记录到日志中。

新应用的 `routes/channels.go` 中包含一个返回 `true` 的示例 `example-channel`；请将其替换为你自己的频道。

> [!WARNING]
> 仅注册频道本身并不会强制要求身份验证。如果回调在未检查用户的情况下直接返回 `true`，访客同样可以订阅该频道。

<a id="receiving-broadcasts" name="receiving-broadcasts"></a>
## 接收广播

在浏览器中，[Laravel Echo](https://github.com/laravel/echo) 负责订阅频道并监听事件。Echo 提供了能够与 Laravel 的 React 前端无缝集成的 React hooks。

如果某个页面只需要在事件到达时重新加载或更新其 Inertia 属性，请使用[实时属性（live props）](/go/docs/0.x/inertia#live-props)，而无需手动编写 Echo 监听器。
<a id="installing-echo" name="installing-echo"></a>
### 安装 Echo

Reverb 使用 Pusher 协议通信，因此请将 Echo 的 React 包与 `laravel-echo` 和 `pusher-js` 一同安装：

```shell
npm install @laravel/echo-react laravel-echo pusher-js
```

Echo 会从 Vite 的环境变量中读取 Reverb 服务器的地址。你的应用的 `.env` 文件会将这些值暴露给 Vite，以便浏览器建立连接（仅共享应用 Key，绝不共享 Secret）：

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

默认情况下，Echo 会为事件名称添加 `App.Events` 前缀，而 Laravel 的事件并不使用该前缀。设置 `namespace: false` 可以禁用此前缀，从而按广播时的精确事件名称（例如 `'OrderShipped'`）来监听事件。

最后，使用 `npm run build` 重新构建前端资源，或在本地开发期间运行 `laravel dev`。

<a id="listening-for-events" name="listening-for-events"></a>
### 监听事件

在组件中调用 `useEcho`，传入频道名称、事件名称以及回调函数。Echo 会自动授权私有频道订阅，并在组件卸载时离开该频道：

```js
import { useEcho } from '@laravel/echo-react';

export function OrderStatus({ order }) {
    useEcho(`orders.${order.id}`, 'OrderShipped', (event) => {
        console.log(event.tracking_number);
    });

    // ...
}
```

回调函数会接收事件的载荷（payload）。要在同一频道上监听多个事件，请传入事件名称数组：

```js
useEcho(`orders.${order.id}`, ['OrderShipped', 'OrderCancelled'], (event) => {
    console.log(event.order_id);
});
```

在 TypeScript 中，可以传入类型参数来为事件载荷指定类型：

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
> 即使设置了 `namespace: false`，Echo 仍会将事件名称中的点号转换为反斜杠。对于任何包含点号的事件名称（如 `'.order.updated'` 或 `'.export.progress'`），请在开头加上前导点号，以便 Echo 按原样使用该名称。

<a id="public-and-presence-channels" name="public-and-presence-channels"></a>
### 公共频道与存在频道

`useEcho` 默认订阅私有频道。若要订阅公共频道，请使用 `useEchoPublic`：

```js
import { useEchoPublic } from '@laravel/echo-react';

useEchoPublic('deploys', 'DeployFinished', (event) => {
    console.log(event.environment);
});
```

存在频道（Presence 频道）还会追踪当前正在订阅的成员。使用 `useEchoPresence` 进行订阅，然后为该频道附加 `here`、`joining` 和 `leaving` 回调。`here` 会接收已在频道内的成员列表，而 `joining` 和 `leaving` 会在用户进入或离开时接收单个成员。每个成员对象都是你的频道授权回调所返回的 `Info`：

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

有时浏览器需要不经过应用服务器而直接通知其他浏览器，例如显示“正在输入”指示器。可以使用 `whisper` 通过 Reverb 发送客户端事件，并使用 `listenForWhisper` 接收它们。客户端事件适用于私有频道和存在频道：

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

要显示浏览器是否已连接到 Reverb，请调用 `useConnectionStatus`。它会返回 `connected`、`connecting`、`reconnecting`、`disconnected` 或 `failed`：

```js
import { useConnectionStatus } from '@laravel/echo-react';

export function ConnectionIndicator() {
    const status = useConnectionStatus();

    return <div>Connection: {status}</div>;
}
```

<a id="dispatch-options" name="dispatch-options"></a>
## 分发选项

通常情况下，触发操作的浏览器标签页已经反映了状态变更，无需再接收广播。要排除当前用户的浏览器标签页，请使用 `broadcast.ToOthers` 返回的上下文（Context）来分发事件：

```go
import (
	"go.laravel.com/broadcast"
	"go.laravel.com/event"
)

err := event.Dispatch(broadcast.ToOthers(r), events.OrderShipped{
	OrderID:        42,
	TrackingNumber: "TRACK-123",
	InternalNote:   "Packed by warehouse B",
})
```

`ToOthers` 会从请求的 `X-Socket-ID` 请求头中读取 Socket ID，并仅排除该浏览器标签页，用户的其他已打开标签页仍保持订阅状态。如果请求未携带 Socket ID，`ToOthers` 不会排除任何连接。

要在每次 Inertia 请求中自动发送 Socket ID，请在 `resources/js/app.tsx` 中配置 Inertia 从 Echo 读取它：

```js
import { socketId } from '@inertiajs/react';
import { configureEcho, echo } from '@laravel/echo-react';

configureEcho({
    broadcaster: 'reverb',
    namespace: false,
});

socketId.resolveUsing(() => echo().socketId());
```

当使用 `fetch` 发起请求时，请从 Echo 的 `useSocketId` Hook 中读取 Socket ID，并通过 `X-Socket-ID` 请求头传递。在请求上下文之外（例如在队列任务中），你可以使用 `broadcast.ExceptSocket(ctx, "123.456")` 直接排除指定的 Socket。

事件还可以通过定义以下可选方法来指定其广播的传输方式：

| 方法 | 效果 |
| --- | --- |
| `BroadcastVia() string` | 通过 `cfg.Broadcasting.Connections` 中指定名称的连接进行发布。 |
| `BroadcastQueue() (connection, queue string)` | 通过指定的队列连接或队列投递广播。空字符串表示沿用默认配置。 |

例如，下面的事件将其广播放在专用队列中，从而避免繁忙的消息流阻塞应用中的其他任务：

```go
func (OrderShipped) BroadcastQueue() (connection, queue string) {
	return "", "broadcasts"
}
```

<a id="one-off-broadcasts" name="one-off-broadcasts"></a>
## 一次性广播

有些消息不需要专门定义一个事件类型，例如耗时导出任务的进度更新。你可以将频道、事件名称和载荷传给 `broadcast.Send`，直接向频道发布消息。例如，一个导出报表的[任务](/go/docs/0.x/queues)可以使用其 `ExportID` 来广播进度：

```go
package jobs

import (
	"context"
	"fmt"

	"go.laravel.com/broadcast"
)

type ExportReport struct {
	ExportID int64
}

func (j ExportReport) Handle(ctx context.Context) error {
	// Export the first rows...

	return broadcast.Send(
		ctx,
		broadcast.Private(fmt.Sprintf("exports.%d", j.ExportID)),
		"export.progress",
		map[string]any{"percent": 75},
	)
}
```

载荷必须能编码为 JSON 对象。`Send` 与广播事件一样通过队列投递，而 `SendNow` 则会立即发布。当你将 `ToOthers` 或 `ExceptSocket` 返回的上下文（Context）传给它们时，两者都会排除对应的浏览器。要选择连接或队列，可以使用 `broadcast.Via`、`broadcast.OnConnection` 或 `broadcast.OnQueue` 作为链式调用的起点，例如 `broadcast.OnQueue("exports").Send(...)`。由于上述事件名称中包含点号，因此在 Echo 中监听时需加上前导点号：`'.export.progress'`。

一次性广播不会分发应用事件，因此不会触发任何监听器。

<a id="delivery-and-transactions" name="delivery-and-transactions"></a>
## 队列与事务

分发广播事件时，系统会先准备好其频道和载荷，然后将一个任务推送到队列中去执行发布。如果 Reverb 暂时不可达，该任务会自动重试。如果 Reverb 拒绝了该广播（例如因为 `REVERB_APP_SECRET` 无效），任务会立即失败并附带 Reverb 的错误信息。在[数据库事务](/go/docs/0.x/database#transactions)中，广播会等待最外层事务提交后才发送；如果发生回滚，广播将被丢弃，从而确保浏览器绝不会收到已回滚数据的更新：

```go
err := db.Transaction(r, func(ctx context.Context) error {
	_, err := db.Table("orders").
		Where("id", "=", 42).
		Update(ctx, db.Values{"status": "shipped"})
	if err != nil {
		return err
	}

	return event.Dispatch(ctx, events.OrderShipped{OrderID: 42})
})
```

若要跳过队列直接发布，请为事件添加一个返回 `true` 的 `BroadcastNow` 方法。此时分发事件会立即发布，并直接返回 Reverb 产生的任何错误。在事务中，广播仍会等待事务提交；如果提交后的发布失败，数据依然保持已提交状态，并且 `db.Transaction` 会将该错误作为 `*db.AfterCommitError` 报告，而不是直接将其作为返回值返回：

```go
func (OrderShipped) BroadcastNow() bool {
	return true
}
```

大多数应用都应将事件广播保留在队列中执行，这样当 Reverb 发生故障时不会导致传入请求失败。仅当某项更新必须不经队列工作进程等待而直接送达浏览器时，才应使用 `BroadcastNow`。

<a id="testing" name="testing"></a>
## 测试

将测试客户端传给 `broadcasttest.New`，即可在内存中记录广播，而不会将其推入队列或实际发布。事件的监听器仍会照常运行：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/broadcast"
	"go.laravel.com/broadcasttest"

	"app/events"
	"app/tests"
)

func TestShippingAnOrderBroadcastsIt(t *testing.T) {
	client := tests.New(t)
	broadcasts := broadcasttest.New(client)

	client.Post("/orders/42/ship", nil).AssertNoContent()

	broadcasts.AssertBroadcasted(func(_ events.OrderShipped, b broadcasttest.Broadcast) bool {
		return b.Channels[0] == broadcast.Private("orders.42") &&
			b.Payload()["tracking_number"] == "TRACK-123" &&
			b.Payload()["InternalNote"] == nil
	})
}
```

该回调函数会接收事件及其 `Broadcast`，其中包含了订阅者本应接收的频道和载荷。`Payload` 会将载荷解码为 `map[string]any`（其中 JSON 数字会解码为 `float64`），或者你也可以调用 `b.JSON[T]()` 将其解码为指定类型的结构体。广播模拟（Fake）还提供了 `AssertBroadcastedTimes`、`AssertNotBroadcasted` 和 `AssertNothingBroadcasted`，并且 `AssertBroadcasted` 也可以仅通过事件类型来调用，例如 `broadcasts.AssertBroadcasted[events.OrderShipped]()`。要检查一次性广播，请按事件名称进行查找：

```go
progress := broadcasts.Named("export.progress")
if len(progress) != 1 || progress[0].Payload()["percent"] != 75.0 {
	t.Errorf("the export's progress was broadcast as %v", progress)
}
```

[事件模拟](/go/docs/0.x/events#testing-events)只会记录事件而不会对其进行广播，因此测试广播时请单独使用 `broadcasttest.New`。如果测试同时也模拟了[队列](/go/docs/0.x/queues#testing)，也请一并安装广播模拟，否则队列模拟会暂存每个广播的任务而不去执行它。
