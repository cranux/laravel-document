# Redis

- [简介](#introduction)
- [配置](#configuration)
    - [集群](#clusters)
- [执行命令](#running-commands)
    - [选择连接](#choosing-a-connection)
    - [其他命令与返回类型](#other-commands-and-return-types)
- [管道与事务](#pipelines-and-transactions)
    - [Lua 脚本](#lua-scripts)
- [发布 / 订阅（Pub / Sub）](#pubsub)
- [阻塞命令](#blocking-commands)
- [连接断开](#lost-connections)
- [在运行时添加连接](#adding-connections-at-runtime)

<a id="introduction" name="introduction"></a>
## 简介

[Redis](https://redis.io) 是一个开源的内存键值存储系统，支持字符串、哈希、列表、集合和有序集合，非常适合在多个应用服务器之间实现共享计数器、排行榜和分布式锁。Laravel 提供了具名 Redis 连接，配置方式与[数据库连接](/go/docs/0.x/database)类似，并为每个连接提供一个 [go-redis](https://redis.uptrace.dev) 客户端。

该客户端用于执行所有 Redis 命令、管道、脚本和订阅。这些相同的连接也可以让[缓存](/go/docs/0.x/cache#the-redis-store)、[会话](/go/docs/0.x/session#redis-sessions)和[队列](/go/docs/0.x/queues#redis)将各自的数据存储在 Redis 中。

<a id="configuration" name="configuration"></a>
## 配置

应用程序的 Redis 设置位于 `cfg.Redis.Connections` 中，它也同样适用于 Valkey，包括 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Laravel Valkey。新建的应用程序包含两个连接：大多数代码使用的 `default`，以及缓存存储使用的 `cache`。两者读取相同的环境变量，并预先配置了适用于本地 Redis 服务器的默认值：

| 连接 | URL | 默认数据库 |
| --- | --- | --- |
| `default` | `REDIS_URL`，或 `redis://127.0.0.1:6379` | `REDIS_DB`，或 0 |
| `cache` | `REDIS_URL`，或 `redis://127.0.0.1:6379` | `REDIS_CACHE_DB`，或 1 |

缓存使用独立的数据库，因此清空缓存不会抹除应用程序的数据。而 URL 中指定的数据库（例如 `redis://redis.internal:6379/2` 中的 `2`）会同时应用于这两个连接，因此除非你希望它们共享同一个数据库，否则请勿在 URL 中指定数据库编号。

URL 中还包含协议方案、主机名以及认证凭据。`redis://` 通过 TCP 连接，`rediss://` 通过 TLS 连接，而 `unix:///run/redis.sock` 则通过 Unix 套接字连接：

```ini
REDIS_URL=rediss://app:secret@redis.internal:6380
```

对于在 URL 中具有特殊含义的字符（例如 `@`、`:`、`/` 和 `#`），请进行百分号编码（percent-encode），例如密码 `p@ss` 应写作 `p%40ss`。

当你在 `default` 和 `cache` 之外还需要额外的 Redis 连接时，可以在 `bootstrap/app.go` 中配置选项的 [`Configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)里将其添加到 `cfg.Redis.Connections`。以下示例在数据库 2 上添加了一个名为 `reports` 的连接：

```go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Redis.Connections["reports"] = config.RedisConnection{
		URL: env.String("REDIS_REPORTS_URL", "redis://reports.internal:6379"),
		DB:  2,
	}
}
```

默认情况下，连接使用 5 秒的连接超时和 5 秒的响应超时。你可以在 URL 的查询参数中覆盖这两项设置，例如 `?read_timeout=10s`，查询参数同时还支持客户端的其他选项，例如 `pool_size=20`。

> [!WARNING]
> 队列键（例如 `queues:{default}`）以及你自己存储的键都没有应用程序前缀。如果生产环境和预发布环境共享同一个 Redis 服务器，请使用 `REDIS_DB` 和 `REDIS_CACHE_DB` 为它们分别指定不同的数据库。否则，一个环境的队列工作进程将会执行另一个环境的任务。

<a id="clusters" name="clusters"></a>
### 集群

如果你的应用程序使用 [Redis Cluster](https://redis.io/docs/latest/operate/oss_and_stack/management/scaling/)，请在连接的 `Cluster` 字段（而非 `URL` 字段）中列出一个或多个种子节点，客户端将自动发现其余拓扑结构：

```go
cfg.Redis.Connections["sessions"] = config.RedisConnection{
	Cluster: []string{"redis://10.0.0.1:6379", "redis://10.0.0.2:6379"},
}
```

第一个节点的凭据和查询参数将应用于所有节点。Redis Cluster 仅支持数据库 0，因此设置了 `DB` 的集群连接将会失败。多键命令和事务要求所有涉及的键都位于同一个哈希槽（hash slot）中，因此请使用哈希标签（hash tag）将相关的键分组，例如 `{user:42}:name` 和 `{user:42}:email`。

<a id="running-commands" name="running-commands"></a>
## 执行命令

传入上下文（Context）调用 `redis.Default` 即可获取默认连接的客户端，该客户端为每个 Redis 命令都提供了对应的方法。在处理器中，将请求作为上下文传入即可。每个命令方法同样接收该上下文，并返回一个命令对象，调用其 `Result` 方法即可等待响应结果。例如，下面这个处理器会递增一篇文章的浏览计数器，并返回更新后的计数：

```go
package posts

import (
	"fmt"

	"go.laravel.com/redis"
	"go.laravel.com/web"
)

func View(r *web.Request) *web.Response {
	id, err := r.PathInt("post")
	if err != nil {
		return web.Fail(err)
	}

	views, err := redis.Default(r).Incr(r, fmt.Sprintf("post:%d:views", id)).Result()
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(views)
}
```

在请求之外的场景中，例如在[控制台命令](/go/docs/0.x/console)或[任务](/go/docs/0.x/queues)中，请改为传入你的 `Run` 或 `Handle` 方法所接收的 `ctx`。

每条命令的返回值都有对应的 Go 类型，例如 `Get` 返回 `string`，`LRange` 返回 `[]string`，`Incr` 返回 `int64`，`HGetAll` 返回 `map[string]string`。查询不存在的列表或哈希会返回空集合，但在不存在的键上调用 `Get` 会返回 `redis.Nil` 错误，因此在预期键可能缺失时应检查该错误：

```go
name, err := redis.Default(r).Get(r, "user:42:name").Result()
if errors.Is(err, redis.Nil) {
	name = "Guest"
} else if err != nil {
	return web.Fail(err)
}
```

若要让键自动过期，可以在调用 `Set` 时传入生命周期参数，例如 `Set(r, "report:42", data, 10*time.Minute)`，或者调用 `Expire`。向 `Set` 传入 `0` 则会一直保留该键，直到你手动删除它为止。

由于 Redis 的值均以字符串形式存储，因此在存储结构化数据时需要自行进行编码。例如，以下处理器将用户的偏好设置编码为 JSON 进行存储和读取：

```go
package preferences

import (
	"encoding/json/v2"
	"errors"
	"fmt"

	"go.laravel.com/redis"
	"go.laravel.com/web"
)

type Preferences struct {
	Theme string `json:"theme"`
}

func Update(r *web.Request) *web.Response {
	id, err := r.PathInt("user")
	if err != nil {
		return web.Fail(err)
	}

	preferences, err := r.Bind[Preferences]()
	if err != nil {
		return web.Fail(err)
	}

	data, err := json.Marshal(preferences)
	if err != nil {
		return web.Fail(err)
	}

	key := fmt.Sprintf("user:%d:preferences", id)
	if err := redis.Default(r).Set(r, key, data, 0).Err(); err != nil {
		return web.Fail(err)
	}

	return web.NoContent()
}

func Show(r *web.Request) *web.Response {
	id, err := r.PathInt("user")
	if err != nil {
		return web.Fail(err)
	}

	data, err := redis.Default(r).Get(r, fmt.Sprintf("user:%d:preferences", id)).Bytes()
	if errors.Is(err, redis.Nil) {
		return web.JSON(Preferences{Theme: "light"})
	} else if err != nil {
		return web.Fail(err)
	}

	var preferences Preferences
	if err := json.Unmarshal(data, &preferences); err != nil {
		return web.Fail(err)
	}

	return web.JSON(preferences)
}
```

如果你不想自己处理值的编码，可以将其存放在[缓存](/go/docs/0.x/cache)中，缓存会自动为你完成编码。

<a id="choosing-a-connection" name="choosing-a-connection"></a>
### 选择连接

调用 `redis.Default` 可访问默认连接，或传入连接名称调用 `redis.Connection` 来访问其他已配置的连接：

```go
reports := redis.Connection(r, "reports")

if err := reports.HSet(r, "report:42", "status", "done").Err(); err != nil {
	return web.Fail(err)
}
if err := reports.Expire(r, "report:42", time.Hour).Err(); err != nil {
	return web.Fail(err)
}
```

每次使用相同名称调用都会返回同一个客户端，该客户端维护着一个供所有请求共享的连接池，因此请在需要使用的地方随时获取客户端，而不要将其保存在结构体中，也不要关闭它们。如果传入的名称在 `cfg.Redis.Connections` 中不存在，`redis.Connection` 会发生 panic。Laravel 会等到你执行第一条命令时才真正连接 Redis，因此只有在实际运行命令时才会看到连接错误。

<a id="other-commands-and-return-types" name="other-commands-and-return-types"></a>
### 其他命令与返回类型

若要将响应解码为其他类型（例如原始字节或数字），可以调用 `Bytes`、`Int` 或 `Bool` 等方法来代替 `Result`：

```go
avatar, err := redis.Default(r).Get(r, "avatar:42").Bytes()
```

对于客户端上没有提供对应方法的命令，可以将命令名称及其参数传递给 `Do`，然后使用 `Text`、`Int64`、`Slice` 或其他方法读取响应：

```go
info, err := redis.Default(r).Do(r, "CLIENT", "INFO").Text()
```

<a id="pipelines-and-transactions" name="pipelines-and-transactions"></a>
## 管道与事务

当你需要一次性向 Redis 发送大量命令时，可以使用 `Pipelined` 将它们打包成单次网络往返（round trip），而不必逐条等待每条命令的响应。Redis 会按顺序执行管道中的命令，不过在此期间来自其他客户端的命令可能会穿插其中。

管道回调函数接收一个 `redis.Pipeliner` 参数，该类型由 Laravel 的 `redis` 包重新导出，因此你无需额外引入其他包。例如，下面这个控制台命令的 `Run` 方法会重置一千篇文章的浏览计数器：

```go
func (*ResetViews) Run(ctx context.Context, c *console.Console) error {
	_, err := redis.Default(ctx).Pipelined(ctx, func(pipe redis.Pipeliner) error {
		for id := 1; id <= 1000; id++ {
			pipe.Set(ctx, fmt.Sprintf("post:%d:views", id), 0, 0)
		}

		return nil
	})

	return err
}
```

当你的命令必须以原子方式执行、且不允许其他客户端的命令穿插其中时，请改用 `TxPipelined`。它会在单个 `MULTI` / `EXEC` 块中发送所有命令，一旦 `TxPipelined` 返回，每条命令对象都会持有各自的执行结果：

```go
var userVisits, totalVisits *redis.IntCmd

_, err := redis.Default(r).TxPipelined(r, func(tx redis.Pipeliner) error {
	userVisits = tx.Incr(r, "user_visits")
	totalVisits = tx.Incr(r, "total_visits")

	return nil
})
if err != nil {
	return web.Fail(err)
}

return web.JSON(map[string]int64{"user": userVisits.Val(), "total": totalVisits.Val()})
```

由于 Redis 是在收到整个事务块之后才一并执行其中的所有命令，因此事务中的某条命令无法检查同一事务中前序命令的结果。当你需要基于中间值编写条件逻辑时，请使用 Lua 脚本。

<a id="lua-scripts" name="lua-scripts"></a>
### Lua 脚本

Lua 脚本在 Redis 服务器上以原子方式执行，同时允许你读取数据并根据结果进行条件分支。使用 `redis.NewScript` 定义一次脚本，然后传入客户端、键名列表（在 Lua 中通过 `KEYS` 访问）以及任意附加参数（在 Lua 中通过 `ARGV` 访问）来调用其 `Run` 方法。例如，下面这个脚本会递增一个计数器，并在第一个计数器超过 5 时同时递增第二个计数器：

```go
var countVisit = redis.NewScript(`
local counter = redis.call("incr", KEYS[1])

if counter > 5 then
	redis.call("incr", KEYS[2])
end

return counter
`)

counter, err := countVisit.Run(r, redis.Default(r), []string{"first-counter", "second-counter"}).Int64()
```

要了解有关编写 Redis 脚本的更多信息，请参阅 [Redis Lua 脚本编写文档](https://redis.io/docs/latest/develop/programmability/eval-intro/)。

<a id="pubsub" name="pubsub"></a>
## 发布 / 订阅（Pub / Sub）

Redis Pub / Sub 允许一个进程向任意数量的监听进程广播消息。例如，处理器可以在订单发货时发布一个事件，从而让订阅了 `orders` 频道的所有进程都能收到该消息。`Publish` 发送的是字符串或字节切片，因此请先将结构体编码为 JSON：

```go
type OrderShipped struct {
	ID int64 `json:"id"`
}

message, err := json.Marshal(OrderShipped{ID: 42})
if err != nil {
	return web.Fail(err)
}

if err := redis.Default(r).Publish(r, "orders", message).Err(); err != nil {
	return web.Fail(err)
}
```

调用 `Subscribe` 会打开一个专用连接，并通过 Go 通道（channel）传递接收到的消息。由于订阅者会一直监听直到被停止，因此应在[控制台命令](/go/docs/0.x/console)中运行它，这样当你按下 Ctrl+C 时其上下文就会终止：

```go
func (*WatchOrders) Run(ctx context.Context, c *console.Console) error {
	subscription := redis.Default(ctx).Subscribe(ctx, "orders")
	defer subscription.Close()

	messages := subscription.Channel()
	for {
		select {
		case <-ctx.Done():
			return nil
		case message := <-messages:
			var order OrderShipped
			if err := json.Unmarshal([]byte(message.Payload), &order); err != nil {
				return err
			}

			// Handle the shipped order...
		}
	}
}
```

每条消息都包含以下字段：

| 字段 | 含义 |
| --- | --- |
| `Channel` | 消息发布所在的频道 |
| `Pattern` | 在模式订阅中匹配到的模式，否则为空字符串 |
| `Payload` | 所发布的字符串形式的消息内容 |

你可以传入多个名称来同时订阅多个频道，例如 `Subscribe(ctx, "orders", "refunds")`，或者调用 `PSubscribe(ctx, "users.*")` 来订阅所有匹配 glob 模式的频道。关闭订阅会取消订阅并关闭其连接。

如果订阅连接断开，客户端会自动为你重连。由于 Redis 不会在订阅者断开连接期间缓存消息，因此在重连期间发布的消息将会丢失。如果需要确保消息投递成功，请改用[队列](/go/docs/0.x/queues)。

<a id="blocking-commands" name="blocking-commands"></a>
## 阻塞命令

诸如 `BLPOP` 之类的阻塞命令会一直等待直到有值到达。命令在等待期间会占用客户端连接池中的一个连接，因此其他请求仍可使用连接池中的其余连接继续执行各自的命令，你无需自行打开新连接。

例如，下面这个工作进程会在 `uploads` 列表上最多等待 5 秒以获取一个条目，并返回列表名称与该条目，若超时则返回 `redis.Nil`：

```go
upload, err := redis.Default(ctx).BLPop(ctx, 5*time.Second, "uploads").Result()
```

阻塞命令会按照你指定的时间一直等待，即使超过了客户端的响应超时时间也是如此，并在其上下文结束时停止等待。

<a id="lost-connections" name="lost-connections"></a>
## 连接断开

当 Redis 重启或发生故障转移时，客户端会自动为后续命令打开新的连接。因连接失败而中断的命令最多会重试三次（包括写操作），因此如果在连接断开前某次写操作已经到达 Redis，该写操作可能会被执行两次。在重复计数会造成影响的场景中，请优先使用可安全重复执行的写操作，例如用 `SET` 替代 `INCR`。
<a id="adding-connections-at-runtime" name="adding-connections-at-runtime"></a>
## 在运行时添加连接

当 Redis 连接的 URL 要等到应用运行时才能确定时（例如从数据库加载的团队自有服务器），你可以使用 `redis.From` 上的 `Add` 来添加或替换连接。你可以在处理器、控制台命令或任务中调用它：

```go
redis.From(ctx).Add("team:"+team.Slug, config.RedisConnection{URL: team.RedisURL})

keys, err := redis.Connection(ctx, "team:"+team.Slug).DBSize(ctx).Result()
```

之后对 `redis.Connection` 的调用将使用新设置。之前获取的客户端在应用关闭前会继续与旧服务器通信，缓存和会话存储也是如此。如果使用与当前相同的设置添加连接，则会保留现有的客户端，因此你可以在每次需要团队连接的请求中都执行添加操作，而无需每次都新建一个连接池。请为每台服务器分配各自的连接名称，因为对不同的服务器复用同一个名称会在每次设置变更时都新建一个连接池。

由于已添加的连接在被移除前会一直驻留在内存中，因此在停用动态连接时（例如删除某个团队之后），请务必调用 `Remove`。`Remove` 会关闭该连接的客户端，任何仍在其上运行的命令都会失败：

```go
if err := redis.From(ctx).Remove("team:" + team.Slug); err != nil {
	return err
}
```
