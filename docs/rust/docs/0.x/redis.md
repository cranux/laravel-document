# Redis

- [简介](#introduction)
- [配置](#configuration)
    - [集群](#clusters)
- [执行命令](#running-commands)
    - [选择连接](#choosing-a-connection)
    - [其他命令与返回类型](#other-commands-and-return-types)
- [管道与事务](#pipelines-and-transactions)
    - [Lua 脚本](#lua-scripts)
- [发布 / 订阅](#pubsub)
- [阻塞命令](#blocking-commands)
- [连接丢失](#lost-connections)
- [在运行时添加连接](#adding-connections-at-runtime)

<a id="introduction" name="introduction"></a>
## 简介

[Redis](https://redis.io) 是一种开源的内存键值存储，支持字符串、哈希、列表、集合和有序集合，非常适合在多个应用服务器之间实现共享计数器、排行榜和分布式锁。Laravel 在 [`redis`](https://docs.rs/redis) crate 的基础上提供了具名 Redis 连接，其配置方式与[数据库连接](/rust/docs/0.x/database)类似。

Redis 支持通过 `redis` Cargo 特性启用，该特性默认关闭。请在 `Cargo.toml` 中启用它：

```toml
[dependencies]
laravel-rust = { version = "0.1", features = ["redis"] }
```

如果未启用该特性，则不会编译 `laravel::redis` 模块。启用后，还可以让[缓存](/rust/docs/0.x/cache#the-redis-store)、[会话](/rust/docs/0.x/session#redis-sessions)和[队列](/rust/docs/0.x/queues#redis)将其数据存储在 Redis 中。

<a id="configuration" name="configuration"></a>
## 配置

你的应用程序的 Redis 设置位于 `config.redis` 中，它也完全兼容 Valkey，包括 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Laravel Valkey。它定义了两个连接：大多数代码使用的 `default`，以及缓存存储使用的 `cache`。两者读取相同的环境变量，并已为本地 Redis 服务器预先配置了默认值：

| 连接 | URL | 默认数据库 |
| --- | --- | --- |
| `default` | `REDIS_URL`，或 `redis://127.0.0.1:6379` | `REDIS_DB`，或 0 |
| `cache` | `REDIS_URL`，或 `redis://127.0.0.1:6379` | `REDIS_CACHE_DB`，或 1 |

缓存使用独立的数据库，因此清空缓存不会抹掉应用程序的数据。相反，如果在 URL 中指定了数据库（例如 `redis://redis.internal:6379/2` 中的 `2`），它将同时应用于两个连接，因此除非你希望它们共享同一个数据库，否则请省略该部分。

URL 中还包含协议方案、主机和任何凭据。`redis://` 通过 TCP 连接，`rediss://` 通过 TLS 连接，而 `redis+unix:///run/redis.sock` 通过 Unix 套接字连接：

```ini
REDIS_URL=rediss://app:secret@redis.internal:6380
```

对于在 URL 中具有特殊含义的字符（例如 `@`、`:`、`/` 和 `#`），请进行百分号编码，因此密码 `p@ss` 会变为 `p%40ss`。

当你在 `default` 和 `cache` 之外还需要额外的 Redis 连接时，请创建一个 `src/config/redis.rs` [配置文件](/rust/docs/0.x/configuration#config-files)。从已经包含这两个连接的 `Redis::from_env` 开始，然后添加你的连接。下面这个示例在数据库 2 上添加了一个 `reports` 连接：

```rust
// src/config/redis.rs
use laravel::config::redis::{ConnectionConfig, Redis};
use laravel::config::{self, Env};

#[config::section]
fn redis(env: &Env) -> Redis {
    let mut redis = Redis::from_env(env);

    redis.add_connection(
        "reports",
        ConnectionConfig::new("redis://reports.internal:6379").database(2),
    );

    redis
}
```

然后将该文件添加到 `src/config/mod.rs`：

```rust
mod redis;
```

默认情况下，连接使用 1 秒的连接超时时间和 5 秒的响应超时时间。你可以在 `ConnectionConfig` 上覆盖其中任意一项，例如 `.response_timeout(10.seconds())`。

> [!WARNING]
> 队列键（例如 `queues:{default}`）以及你自己存储的键都没有应用程序前缀。如果你的生产环境和预发布环境共享同一个 Redis 服务器，请使用 `REDIS_DB` 和 `REDIS_CACHE_DB` 为它们各自指定独立的数据库。否则，一个环境的队列工作进程将会执行另一个环境的任务。

<a id="clusters" name="clusters"></a>
### 集群

如果你的应用程序使用 [Redis Cluster](https://redis.io/docs/latest/operate/oss_and_stack/management/scaling/)，请在 `src/config/redis.rs` 中列出一个或多个种子节点，客户端将自动发现其余拓扑结构：

```rust
redis.add_connection("sessions", ConnectionConfig::cluster([
    "redis://10.0.0.1:6379",
    "redis://10.0.0.2:6379",
]));
```

Redis Cluster 仅支持数据库 `0`。多键命令和事务要求所有涉及的键都位于同一个哈希槽中，因此请使用诸如 `{user:42}:name` 和 `{user:42}:email` 的哈希标签将相关键分组。集群连接不支持[发布 / 订阅](#pubsub)或[阻塞命令](#blocking-commands)。

<a id="running-commands" name="running-commands"></a>
## 执行命令

直接在 `laravel::redis` 上调用常用的 Redis 命令，即可针对默认连接执行它们。例如，下面这个处理器会递增文章的浏览量计数器并返回更新后的计数：

```rust
use laravel::prelude::*;
use laravel::redis;

pub async fn view(Params(id): Params<i64>) -> laravel::Result<Json<isize>> {
    let views = redis::incr(format!("post:{id}:views"), 1).await?;

    Ok(Json(views))
}
```

每个辅助函数都会返回一个具体的 Rust 类型，例如 `get` 返回 `Option<String>`，`lrange` 返回 `Vec<String>`，`incr` 返回 `isize`，`exists` 返回 `bool`，`hgetall` 返回 `HashMap<String, String>`。查找不存在的键会返回 `None` 或空集合，而不会返回错误：

```rust
redis::set("name", "Taylor").await?;

let name = redis::get("name").await?;
let names = redis::lrange("names", 5, 10).await?;
```

顶层辅助函数涵盖字符串和键（`get`、`set`、`set_ex`、`set_nx`、`del`、`exists`、`expire`、`ttl`、`incr`、`decr`）、哈希（`hget`、`hset`、`hdel`、`hgetall`）、列表（`lpush`、`rpush`、`lpop`、`rpop`、`lrange`、`llen`）、集合（`sadd`、`srem`、`smembers`、`sismember`）以及有序集合（`zadd`、`zrem`、`zrange`、`zscore`）。要在默认连接上执行任何其他 Redis 命令，请导入 `Commands` 并在 `redis::default_connection()?` 上调用它：

```rust
use laravel::redis::{self, Commands};

let mut redis = redis::default_connection()?;

let names = redis.mget(&["user:1:name", "user:2:name"]).await?;
let token = redis.get_del("invite:42").await?;
```

要让键自动过期，请向 `set_ex` 或 `expire` 传入一个时长，例如 `5.minutes()`：

```rust
redis::expire("name", 5.minutes()).await?;
```

由于 Redis 的值是以字符串形式存储的，因此在存储结构化的 Rust 类型时需要自行进行序列化。例如，下面这些处理器将用户的偏好设置作为 JSON 进行存储和读取：

```rust
use laravel::prelude::*;
use laravel::redis;
use serde::Serialize;

#[laravel::input]
#[derive(Serialize)]
pub struct Preferences {
    pub theme: String,
}

pub async fn update(
    Params(id): Params<i64>,
    Json(preferences): Json<Preferences>,
) -> laravel::Result<()> {
    let json = serde_json::to_string(&preferences)?;

    redis::set(format!("user:{id}:preferences"), json).await?;

    Ok(())
}

pub async fn show(Params(id): Params<i64>) -> laravel::Result<Json<Option<Preferences>>> {
    let json = redis::get(format!("user:{id}:preferences")).await?;

    Ok(Json(json.map(|json| serde_json::from_str(&json)).transpose()?))
}
```

<a id="choosing-a-connection" name="choosing-a-connection"></a>
### 选择连接

调用 `redis::default_connection()` 可访问默认连接，调用 `redis::connection(name)` 可访问另一个已配置的连接：

```rust
use laravel::redis::{self, Commands};

let mut reports = redis::connection("reports")?;

reports.hset("report:42", "status", "done").await?;
reports.expire("report:42", 3600).await?;
```

查找连接的开销很低，并且会返回一个指向共享连接的轻量级句柄，因此请在需要的地方随时查找连接，而不要将其存储在结构体上。Laravel 会等到执行第一条命令时才连接 Redis，因此在命令实际运行之前不会看到连接错误。

<a id="other-commands-and-return-types" name="other-commands-and-return-types"></a>
### 其他命令与返回类型

要将响应解码为其他类型（例如原始字节），请通过 `client::AsyncCommands` 调用命令：

```rust
use laravel::redis::{self, client::AsyncCommands};

let mut redis = redis::default_connection()?;

let avatar: Option<Vec<u8>> = AsyncCommands::get(&mut redis, "avatar:42").await?;
```

对于没有带类型辅助方法的命令，请使用 `command` 构造命令，使用 `arg` 附加参数，然后等待其完成。请显式标注预期的返回类型，或使用 `let () =` 绑定响应以将其忽略：

```rust
let info: String = redis.command("CLIENT").arg("INFO").await?;
```

<a id="pipelines-and-transactions" name="pipelines-and-transactions"></a>
## 管道与事务

当你需要一次性向 Redis 发送大量命令时，请使用 `pipeline` 将它们批量合并到单次网络往返中，而不是逐个 await 每条命令。Redis 会按顺序执行管道中的命令，不过其他客户端的命令可能会穿插在它们之间。例如，下面这个管道会重置一千篇文章的浏览量计数器（对每条命令调用 `ignore` 以丢弃其响应）：

```rust
use laravel::redis;

let () = redis::default_connection()?
    .pipeline(|pipe| {
        for id in 1..=1000 {
            pipe.set(format!("post:{id}:views"), 0).ignore();
        }
    })
    .await?;
```

当你的命令必须以原子方式执行、且不允许其他客户端的命令穿插其中时，请改用 `transaction`。它会在单个 `MULTI` / `EXEC` 块中发送所有命令，并将它们的结果作为元组返回：

```rust
let (user_visits, total_visits): (i64, i64) = redis::default_connection()?
    .transaction(|tx| {
        tx.incr("user_visits", 1).incr("total_visits", 1);
    })
    .await?;
```

由于 Redis 是在接收到整个事务块之后才一并执行其中的每条命令，因此同一事务中的后续命令无法检查前面命令的结果。当你需要基于中间值进行条件逻辑判断时，请使用 Lua 脚本。

<a id="lua-scripts" name="lua-scripts"></a>
### Lua 脚本

Lua 脚本在 Redis 服务器上以原子方式执行，同时允许你读取值并根据结果进行分支处理。将脚本传给 `eval`，使用 `key` 附加键名（在 Lua 中暴露为 `KEYS`），并使用 `arg` 附加额外参数（在 Lua 中暴露为 `ARGV`）。例如，下面这个脚本会递增一个计数器，并在第一个计数器超过五时同时递增第二个计数器：

```rust
use laravel::redis;

let counter: i64 = redis::default_connection()?
    .eval(r#"
        local counter = redis.call("incr", KEYS[1])

        if counter > 5 then
            redis.call("incr", KEYS[2])
        end

        return counter
    "#)
    .key("first-counter")
    .key("second-counter")
    .await?;
```

要了解更多关于编写 Redis 脚本的内容，请参阅 [Redis Lua 脚本编写文档](https://redis.io/docs/latest/develop/programmability/eval-intro/)。

<a id="pubsub" name="pubsub"></a>
## 发布 / 订阅

Redis 发布 / 订阅（Pub / Sub）允许一个进程向任意数量的监听进程广播消息。例如，处理器可以在订单发货时发布一个事件，使每个订阅了 `orders` 频道的进程都能收到它。可以使用任意实现了 `Serialize` 的值调用 `publish`；字符串和数字会以纯文本形式发送，而结构体则会序列化为 JSON：

```rust
use laravel::redis;
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
pub struct OrderShipped {
    pub id: i64,
}

redis::default_connection()?.publish("orders", OrderShipped { id: 42 }).await?;
redis::default_connection()?.publish("news", "We're open").await?;
```

调用 `subscribe` 会打开一个专用连接，并返回一个包含传入消息的异步流。由于订阅者会一直监听直到被停止，请将其运行在[控制台命令](/rust/docs/0.x/console)中：

```rust
use laravel::redis;
use laravel::stream::StreamExt;

let mut messages = redis::default_connection()?.subscribe("orders").await?;

while let Some(message) = messages.next().await {
    let order: OrderShipped = message.json()?;

    // Handle the shipped order...
}
```

每个 `Message` 都提供以下方法：

| 方法 | 返回值 |
| --- | --- |
| `channel()` | 发布该消息的频道 |
| `pattern()` | 对于模式订阅，返回其匹配的模式；否则返回 `None` |
| `body()` | 发布时的原始消息字节 |
| `text()` | 作为 UTF-8 文本的消息负载 |
| `json::<T>()` | 从 JSON 反序列化后的消息负载 |

你可以传入诸如 `&["orders", "refunds"]` 的切片来同时订阅多个频道，或者调用 `psubscribe("users.*")` 来订阅匹配 glob 模式的所有频道。丢弃该流时会自动取消订阅。

如果订阅丢失了连接，它会尝试重连最多 30 秒，然后结束该流并退出你的 `while let` 循环。由于订阅者断开连接期间 Redis 不会缓冲消息，重连期间发布的消息将会丢失。如需确保消息送达，请改用[队列](/rust/docs/0.x/queues)。

<a id="blocking-commands" name="blocking-commands"></a>
## 阻塞命令

默认情况下，每个请求会为每个具名 Redis 连接共享同一个多路复用连接。在该共享连接上执行诸如 `BLPOP` 之类的阻塞命令会阻塞等待该连接的其他请求，而 `WATCH` 则会干扰其他请求的事务。因此，请在专用连接上运行阻塞命令。

例如，下面这个工作进程会在 `uploads` 列表上最多等待 5 秒以获取一个条目，返回列表名称和条目，或者在超时时返回 `None`：

```rust
use laravel::redis::{self, Commands};

let mut worker = redis::default_connection()?.dedicated().await?;

let upload: Option<[String; 2]> = worker.blpop("uploads", 5.0).await?;
```

`dedicated` 会打开一个连接到同一服务器和数据库的独立连接，不设置响应超时时间，并在被丢弃时关闭。专用连接不会自动重连，因此如果发生错误，请打开一个新的专用连接。

<a id="lost-connections" name="lost-connections"></a>
## 连接丢失

当 Redis 重启或发生故障转移时，Laravel 会在执行下一条命令时自动打开一个新连接。如果在连接断开时有正在传输中的读命令（例如 `GET`），则会重试一次；而写命令则会返回错误，因为服务器可能已经执行了该命令。

某些 Redis 服务器和代理会关闭空闲连接。如果服务器超过五秒没有响应，Laravel 会在发送下一条命令之前先发送一个 `PING`。如果连接已丢失，Laravel 会在发送命令之前先打开一个新连接。
<a id="adding-connections-at-runtime" name="adding-connections-at-runtime"></a>
## 在运行时添加连接

如果 Redis 连接的 URL 直到启动时才可知（例如从你的数据库中加载的连接），你可以在 `src/app.rs` 的 `booted` 钩子中添加或替换连接：

```rust
use laravel::config::redis::ConnectionConfig;
use laravel::redis::RedisManager;

Application::configure().booted(async |app| {
    app.resolve::<RedisManager>().await?.add_connection(
        "reports",
        ConnectionConfig::new("redis://reports.internal:6379"),
    );

    Ok(())
});
```

你也可以直接在处理器或控制台命令中调用 `redis::manager().add_connection(..)` 和 `redis::manager().remove_connection(..)`。所有已经在使用被替换或被移除连接的请求都会正常完成，一旦它们处理完毕，旧连接就会关闭。由于已注册的连接在移除前会一直驻留在内存中，因此在停用动态连接（例如每个租户的服务器）时，请务必调用 `remove_connection`。
