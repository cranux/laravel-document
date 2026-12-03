# 缓存

- [简介](#introduction)
- [配置](#configuration)
    - [数据库存储](#the-database-store)
    - [Redis 存储](#the-redis-store)
    - [故障转移](#failing-over)
    - [自定义存储](#defining-your-own-stores)
- [使用缓存](#using-the-cache)
    - [获取缓存项](#retrieving-items)
    - [获取并存储](#retrieve-and-store)
    - [先返回旧值并后台刷新](#stale-while-revalidate)
    - [存储缓存项](#storing-items)
    - [计数器](#counters)
    - [移除缓存项](#removing-items)
    - [记忆化读取](#memoizing-reads)
- [原子锁](#atomic-locks)
    - [管理锁](#managing-locks)
    - [跨进程管理锁](#managing-locks-across-processes)
    - [刷新锁](#refreshing-locks)
- [日志记录](#logging)
- [自定义驱动](#custom-drivers)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

你的应用执行的某些任务可能会比较耗时或昂贵，例如生成耗时数秒的报表或调用受限流的外部 API。当这些数据不会在每次请求时都发生变化时，你可以将其缓存一段时间，这样后续请求就能直接读取已存储的值，而无需重复执行工作。

Laravel 为所有缓存后端提供了单一、统一的 API，使你可以先从内存存储起步，之后无需更改应用代码即可迁移到数据库或 Redis。例如，下面的仪表盘处理器每 10 分钟最多统计一次用户数量：

```rust
use laravel::cache;
use laravel::prelude::*;

use crate::models::User;

pub async fn show() -> laravel::Result<String> {
    let users: u64 = cache::remember("users:count", 10.minutes(), async || {
        User::query().count().await
    })
    .await?;

    Ok(format!("{users} users"))
}
```

<a id="configuration" name="configuration"></a>
## 配置

`CACHE_STORE` 环境变量用于选择 `laravel::cache` 中的函数所使用的默认存储。Laravel 内置了多种存储：

| 存储 | 存储方式 |
| --- | --- |
| `memory` | 存储在每个进程的内存中，生命周期与该进程一致。未设置 `CACHE_STORE` 时，Laravel 默认使用此存储。 |
| `database` | 存储在为[数据库存储](#the-database-store)配置的共享[数据库](/rust/docs/0.x/database)表中。 |
| `redis` | 存储在为 [Redis 存储](#the-redis-store)配置的共享 [Redis](/rust/docs/0.x/redis) 服务器中。 |
| `failover` | 存储在 `database` 存储中，并在[故障转移](#failing-over)时回退到 `memory`。 |
| `discard` | 不存储任何内容。每次读取都会未命中，相当于禁用缓存。 |

新建应用默认使用 `database` 存储，因此每个进程和服务器都会共享缓存数据：

```ini
CACHE_STORE=database
```

当你的应用运行在单台服务器上，且不需要在重启后保留缓存时，`memory` 存储非常适用。

`CACHE_PREFIX` 会被添加到每个缓存键的前面，以避免共享同一存储的多个应用之间发生键冲突。它默认使用根据应用名称派生的前缀，例如 `my_app_cache_`。

<a id="the-database-store" name="the-database-store"></a>
### 数据库存储

`database` 存储将缓存值保存在 `cache` 表中，并将[原子锁](#atomic-locks)保存在 `cache_locks` 表中。新建应用会在其 `create_cache_table` 数据库迁移中创建这两张表，该迁移文件仅包含 `cache::tables!` 宏：

```rust
// database/migrations/0001_01_01_000001_create_cache_table.rs
laravel::cache::tables!();
```

在使用 `database` 存储之前，请先运行数据库迁移：

```shell
laravel migrate
```

默认情况下，`database` 存储使用你的默认数据库连接。你可以使用 `DB_CACHE_CONNECTION` 和 `DB_CACHE_TABLE` 将其指向其他连接或表，并通过 `DB_CACHE_LOCK_CONNECTION` 和 `DB_CACHE_LOCK_TABLE` 独立自定义锁的存储位置。如果你重命名了表，请将该宏替换为它所对应的数据库迁移代码，并修改表名以保持一致：

```rust
// database/migrations/0001_01_01_000001_create_cache_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("cache", |table| {
            table.string("key").primary();
            table.medium_text("value");
            table.timestamp("expiration").index();
        })
        .await?;

    tx.schema()
        .create("cache_locks", |table| {
            table.string("key").primary();
            table.string("owner");
            table.timestamp("expiration").index();
        })
        .await
}
```

Laravel 大约每小时会自动清理一次过期行，因此无需配置定时任务。如需立即清理过期条目，请运行 `cache:prune`（可传入可选的存储名称以指定特定存储）：

```shell
laravel cache:prune
laravel cache:prune reports
```

> [!NOTE]
> 在该存储所用连接的[数据库事务](/rust/docs/0.x/database#transactions)内部，缓存写入会参与该事务，并在事务失败时一并回滚。若要使缓存写入独立于你的事务，请通过 `DB_CACHE_CONNECTION` 为缓存存储分配一个单独的连接。

<a id="the-redis-store" name="the-redis-store"></a>
### Redis 存储

`redis` 存储将缓存值保存在 `cache` [Redis 连接](/rust/docs/0.x/redis#configuration)上，并将锁保存在 `default` 连接上。它也完全兼容 Valkey，包括 [Laravel Cloud](https://laravel.com/cloud) 上托管的 Laravel Valkey。启用 Laravel 的 `redis` Cargo feature（详见 [Redis 指南](/rust/docs/0.x/redis)）后，请在 `.env` 文件中选择 `redis` 存储：

```ini
CACHE_STORE=redis
```

如果你想将缓存值或锁路由到不同的 Redis 连接，可以使用 `REDIS_CACHE_CONNECTION` 和 `REDIS_CACHE_LOCK_CONNECTION`。Redis 会自动使键过期，因此无需手动清理。

> [!WARNING]
> 清空 `redis` 存储会删除该连接所在 Redis 数据库中的所有键，无论其前缀是什么。请像默认配置那样，将 `cache` 连接保持在独立的 Redis 数据库中。当缓存值和锁共享同一个数据库时（例如在[集群](/rust/docs/0.x/redis#clusters)上），同名的缓存值和锁会共用同一个 Redis 键，因此请为它们指定不同的名称。

<a id="failing-over" name="failing-over"></a>
### 故障转移

如果你的主缓存存储变得不可用，除非配置了故障转移，否则读写缓存的请求将会失败。`failover` 存储会按顺序尝试一组存储列表，每当操作失败时便回退到下一个存储。内置的 `failover` 存储会先尝试 `database`，然后是 `memory`：

```ini
CACHE_STORE=failover
```

要在其他存储之间进行故障转移，请[自定义一个 `failover` 存储](#defining-your-own-stores)：

```rust
cache.add_store("failover", StoreConfig::failover(["redis", "database"]));
```

每当某个存储开始出现故障时，Laravel 都会记录一条警告日志。故障转移期间不会在存储之间复制数据，并且[原子锁](#atomic-locks)永远不会进行故障转移：锁始终以列表中的第一个存储为目标，以便在该存储宕机时能够明确地加锁失败。

<a id="defining-your-own-stores" name="defining-your-own-stores"></a>
### 自定义存储

大多数应用只需要内置存储即可。当你需要额外的存储（例如用于缓存报表的专用表）时，请从 `Cache::from_env` 开始创建一个 `src/config/cache.rs` [配置文件](/rust/docs/0.x/configuration#config-files)并添加你的存储：

```rust
// src/config/cache.rs
use laravel::config::cache::{Cache, DatabaseStore};
use laravel::config::{self, Env};

#[config::section]
fn cache(env: &Env) -> Cache {
    let mut cache = Cache::from_env(env);

    cache.add_store(
        "reports",
        DatabaseStore::new()
            .connection("reporting")
            .table("report_cache"),
    );

    cache
}
```

在 `src/config/mod.rs` 中注册该模块：

```rust
mod cache;
```

之后，你就可以使用 `cache::store("reports")` 按名称访问该存储。

<a id="using-the-cache" name="using-the-cache"></a>
## 使用缓存

`laravel::cache` 中的顶层函数作用于你的默认缓存存储。如需与另一个存储交互，请使用存储名称调用 `cache::store`；它会返回一个具有相同方法的仓库实例：

```rust
use laravel::cache;

let report: Option<String> = cache::store("reports")?.get("monthly").await?;
```

你可以在处理器、中间件、控制台命令、队列任务以及应用运行的任何其他位置使用缓存。如果你派生了自己的异步任务并希望在其中访问缓存，请使用 [`laravel::task::spawn`](/rust/docs/0.x/tasks#spawned-tasks) 而不是 `tokio::spawn`。

<a id="retrieving-items" name="retrieving-items"></a>
### 获取缓存项

使用 `cache::get` 以指定类型获取缓存值。如果键不存在或已过期，`get` 会返回 `None`。你可以使用 `cache::has` 检查某个键是否存在：

```rust
use laravel::cache;

let name: Option<String> = cache::get("user:42:name").await?;

if cache::has("user:42:name").await? {
    // ...
}
```

如需获取缓存值并立即将其从缓存中移除，请使用 `cache::pull`：

```rust
let token: Option<String> = cache::pull("invite:42").await?;
```

如需在单次调用中获取多个键，请使用 `cache::many`，它会按照请求键的顺序返回对应的值：

```rust
let names: Vec<Option<String>> = cache::many(["user:1:name", "user:2:name"]).await?;
```

<a id="retrieve-and-store" name="retrieve-and-store"></a>
### 获取并存储

通常，你会希望从缓存中读取某一项，并在缓存未命中时进行计算。`cache::remember` 在一次调用中同时处理这两种情况：如果存在缓存值则直接返回，否则运行你的闭包并将返回值按指定时长存储。例如，以下代码会将已发布文章的标题缓存一小时：

```rust
use laravel::cache;
use laravel::prelude::*;

use crate::models::Post;

let titles: Vec<String> = cache::remember("posts:titles", 1.hour(), async || {
    Post::query()
        .filter(!Post::published_at.is_null())
        .pluck(Post::title)
        .await
})
.await?;
```

由于该闭包返回 `laravel::Result`，你可以在其中使用 `?`。如果闭包返回错误，`remember` 会传播该错误而不会缓存任何内容。

如果多个并发请求同时未命中缓存，每个请求都会运行该闭包。当某项工作同一时间只应执行一次时，请使用[原子锁](#atomic-locks)进行协调。

<a id="stale-while-revalidate" name="stale-while-revalidate"></a>
### 先返回旧值并后台刷新

使用 `remember` 时，第一个遇到过期条目的请求必须等待闭包重新计算完成。对于慢查询或 API 调用，`cache::flexible` 会立即返回旧值同时在后台刷新，从而避免出现延迟峰值。你需要同时传入新鲜期时长和总宽限期时长：

```rust
use laravel::cache;
use laravel::prelude::*;

use crate::models::Post;

let posts: u64 = cache::flexible("posts:count", 5.minutes(), 10.minutes(), async || {
    Post::query().count().await
})
.await?;
```

在前 5 分钟内，`flexible` 会直接返回缓存值。在第 5 到第 10 分钟之间，它会立即返回旧值，同时由[托管后台任务](/rust/docs/0.x/tasks#managed-background-work)重新计算新值，使请求不会阻塞。10 分钟之后，该条目完全过期，下一个请求会像 `remember` 一样内联重新计算。

由于该闭包可能会在 HTTP 响应发送之后才执行，请将所有捕获的数据移动或克隆到闭包中。

<a id="storing-items" name="storing-items"></a>
### 存储缓存项

使用 `cache::put` 在指定生命周期内存储一个值。每个缓存项都需要设置过期时长，因此对于很少变化的数据可以给予较长的生命周期：

```rust
use laravel::cache;
use laravel::prelude::*;
use serde_json::json;

cache::put("user:42:name", "Taylor", 10.minutes()).await?;

cache::put("settings", json!({ "theme": "dark" }), 1.day()).await?;
```

值会以 JSON 格式序列化，因此你可以存储任何实现了 `Serialize` 的类型，并以任何实现了 `Deserialize` 的类型读回。如果 `get` 发现已存储的值无法反序列化为请求的类型，它会返回错误而不是 `None`。相比之下，`remember` 和 `flexible` 会将不兼容的缓存值视为未命中并重新计算，从而使改变结构体结构的部署能够平滑恢复。

使用 `cache::add` 仅在键尚不存在时才存储值。检查与写入是原子执行的，如果值成功存入则返回 `true`，如果另一个请求抢先写入则返回 `false`：

```rust
if cache::add("report:monthly:started", true, 10.minutes()).await? {
    // This request generates the report...
}
```

使用 `cache::put_many` 以共享的生命周期存储多个键值对，使用 `cache::touch` 在不重写值的情况下延长现有键的生命周期：

```rust
cache::put_many([("user:1:name", "Taylor"), ("user:2:name", "Abigail")], 10.minutes()).await?;

cache::touch("report:monthly", 30.minutes()).await?;
```

<a id="counters" name="counters"></a>
### 计数器

使用 `cache::increment_or_add` 来递增一个整数计数器：如果该计数器尚不存在，则以给定的初始值和生命周期创建它，并返回新值。例如，以下代码统计客户端在 1 分钟窗口内的请求次数：

```rust
use laravel::cache;
use laravel::prelude::*;

let hits = cache::increment_or_add("hits:203.0.113.7", 1, 1.minute()).await?;
```

`cache::increment` 和 `cache::decrement` 在不改变过期时间的前提下调整现有计数器，如果键不存在则返回 `None`：

```rust
let visits: Option<i64> = cache::increment("visits", 1).await?;
let remaining: Option<i64> = cache::decrement("credits", 1).await?;
```
<a id="removing-items" name="removing-items"></a>
### 移除缓存项

使用 `cache::forget` 移除单个键，或使用 `cache::flush` 清空存储中的所有条目：

```rust
use laravel::cache;

cache::forget("user:42:name").await?;

cache::flush().await?;
```

你也可以使用 `cache:clear` 命令清空默认存储，或按名称清空指定存储：

```shell
laravel cache:clear
laravel cache:clear reports
```

每个运行中的进程都维护着各自独立的 `memory` 存储，因此 `cache:clear` 无法清空正在运行的 Web 服务器的内存缓存。要清空 `memory` 存储，请改为重启服务器。

> [!WARNING]
> 清空操作会忽略 `CACHE_PREFIX`。清空 `database` 存储会清空整张缓存表，包括共享该表的其他应用所写入的条目。

<a id="memoizing-reads" name="memoizing-reads"></a>
### 记忆化读取

当单个请求多次读取同一个缓存键时（例如多个组件都需要用到的某个配置值），`cache::memo()` 可以避免对存储进行冗余的往返读取。它会包装默认存储，并在当前请求的剩余生命周期内将读取结果保留在内存中：

```rust
use laravel::cache;

let cache = cache::memo()?;

let theme: Option<String> = cache.get("settings:theme").await?; // Reads the store...
let theme: Option<String> = cache.get("settings:theme").await?; // Served from memory...
```

要对其他存储启用记忆化，可在其上调用 `.memo()`，例如 `cache::store("reports")?.memo()`。写入或移除某个键会清除其对应的记忆化条目，从而确保当前请求始终能看到自己写入的最新值。

<a id="atomic-locks" name="atomic-locks"></a>
## 原子锁

原子锁允许你协调分布式工作，使同一时间只有一个进程执行临界区代码，例如生成多个用户同时请求的昂贵报表。`database` 和 `redis` 存储上的锁会在所有进程和服务器之间共享。`memory` 存储上的锁仅在单个进程内进行协调，而 `discard` 存储不会强制执行锁。

<a id="managing-locks" name="managing-locks"></a>
### 管理锁

调用 `cache::lock` 并传入锁名称以及持有锁的最长持续时间。调用 `acquire` 会尝试立即获取该锁，如果成功则返回 `true`：

```rust
use laravel::cache;
use laravel::prelude::*;

let lock = cache::lock("reports", 10.seconds())?;

if lock.acquire().await? {
    // Lock acquired for 10 seconds...

    lock.release().await?;
}
```

或者，也可以向 `get` 传入一个闭包。Laravel 会获取锁、执行你的闭包，并在之后自动释放锁，即使闭包返回错误也是如此。如果另一个进程已经持有该锁，`get` 会返回 `None` 而不会执行闭包：

```rust
let sent: Option<()> = cache::lock("invoices", 2.minutes())?
    .get(async || {
        // Send the invoices...

        Ok(())
    })
    .await?;
```

如果锁不可用，你可以使用 `block` 指示 Laravel 等待指定的秒数。如果在超时前未能获取到锁，`block` 会以 `LockTimeout` 错误失败；如果从处理器返回该错误，Laravel 会将其渲染为 `423 Locked` 响应：

```rust
let report: String = cache::lock("reports", 10.seconds())?
    .block(5.seconds())
    .get(async || {
        // Generate the report...

        Ok(String::from("..."))
    })
    .await?;
```

要自行处理超时，可以直接 await `block` 并使用 `is::<LockTimeout>()` 检查错误：

```rust
use laravel::cache::{self, LockTimeout};
use laravel::prelude::*;

let lock = cache::lock("reports", 10.seconds())?;

match lock.block(5.seconds()).await {
    Ok(()) => {
        // Lock acquired after waiting up to 5 seconds...

        lock.release().await?;
    }
    Err(error) if error.is::<LockTimeout>() => {
        // Unable to acquire the lock...
    }
    Err(error) => return Err(error),
}
```

当使用锁来保护[数据库事务](/rust/docs/0.x/database#transactions)时，请在开启事务之前获取锁，以确保锁仅在事务提交之后才被释放。

> [!WARNING]
> 通过 `acquire` 或 await `block` 获取的锁必须使用 `release` 显式释放。丢弃（drop）锁或发生 panic 并不会释放它，因此锁会一直保持持有状态直到其持续时间过期。请选择比受保护工作耗时更长的持续时间，或者在工作推进过程中[刷新](#refreshing-locks)锁。使用 `get` 会在之后自动释放锁，即使请求被取消也是如此。

<a id="managing-locks-across-processes" name="managing-locks-across-processes"></a>
### 跨进程管理锁

有时你需要在一个进程中获取锁，并在另一个进程中释放它，例如在 HTTP 处理器中获取锁，并在[队列任务](/rust/docs/0.x/queues)完成时释放它。此时可以将锁的 `owner` 令牌传递给该任务：

```rust
use laravel::cache;
use laravel::prelude::*;

use crate::jobs::ProcessPodcast;

pub async fn process(Params(podcast_id): Params<i64>) -> laravel::Result<Redirect> {
    let lock = cache::lock("processing", 2.minutes())?;

    if lock.acquire().await? {
        let owner = lock.owner().to_owned();

        ProcessPodcast { podcast_id, owner }.dispatch().await?;
    }

    Ok(Redirect::back())
}
```

在任务内部，使用该 owner 令牌恢复锁并将其释放：

```rust
// src/jobs/process_podcast.rs
use laravel::cache;
use laravel::queue::{Queueable, job};

#[derive(Queueable)]
pub struct ProcessPodcast {
    pub podcast_id: i64,
    pub owner: String,
}

#[job]
impl ProcessPodcast {
    async fn handle(self) -> laravel::Result<()> {
        // Process the podcast...

        cache::restore_lock("processing", &self.owner)?.release().await?;

        Ok(())
    }
}
```

要无视当前持有者强制释放锁，请调用 `force_release`。

<a id="refreshing-locks" name="refreshing-locks"></a>
### 刷新锁

对于耗时较长的任务，应获取一个短生命周期的锁并在工作推进时延长其时间，而不是预先猜测一个过长的持续时间。`refresh` 会从当前时间起将锁的过期时间重置为其原始持续时间，如果锁已过期或已被其他持有者占有，则返回 `false`：

```rust
use laravel::cache;
use laravel::prelude::*;

let lock = cache::lock("yearly-reports", 1.minute())?;

if lock.acquire().await? {
    for month in 1..=12 {
        // Generate the month's report...

        lock.refresh().await?;
    }

    lock.release().await?;
}
```

由于恢复的锁并不知道其原始持续时间，因此请改用 `refresh_for(1.minute())` 来延长其时间。

<a id="logging" name="logging"></a>
## 日志

缓存会针对每次读取、写入或移除键的操作，在 `laravel::cache` 目标下写入一条 `debug` 级别的[日志行](/rust/docs/0.x/logging#framework-log-lines)。每条记录都包含存储名称和未加前缀的键，而不会记录缓存的值。你可以通过提高 `laravel::cache` 的日志级别来启用这些日志：

```ini
LOG_LEVEL=info,laravel::cache=debug
```

| 消息 | 写入时机 |
| --- | --- |
| `Cache hit` | 读取命中并找到值时。 |
| `Cache missed` | 读取未找到值时。 |
| `Cache key written` | 存储值时。 |
| `Cache key forgotten` | 移除键时。 |
| `Cache flushed` | 清空存储时。 |

<a id="custom-drivers" name="custom-drivers"></a>
## 自定义驱动

要在没有内置驱动的后端（例如 Memcached）中存储缓存值，请实现 `laravel::cache::Store` Trait。你的驱动只需按键存储和检索编码后的字符串；Laravel 会为你处理 JSON 序列化、键前缀、持续时间以及日志记录：

```rust
use std::time::Duration;

use laravel::cache::Store;

pub struct MemcachedStore {
    pub server: String,
}

impl Store for MemcachedStore {
    async fn get(&self, key: &str) -> laravel::Result<Option<String>> {
        // Return the value stored under the key...
        todo!()
    }

    async fn put(&self, key: &str, value: String, ttl: Duration) -> laravel::Result<()> {
        // Store the value under the key, and expire it after the TTL...
        todo!()
    }

    async fn add(&self, key: &str, value: String, ttl: Duration) -> laravel::Result<bool> {
        // Store the value only if the key is missing, and return whether you stored it...
        todo!()
    }

    async fn increment(&self, key: &str, by: i64) -> laravel::Result<Option<i64>> {
        // Add to an existing counter and return its new value, or `None` when the key is missing...
        todo!()
    }

    async fn forget(&self, key: &str) -> laravel::Result<bool> {
        // Delete the key, and return whether it existed...
        todo!()
    }

    async fn flush(&self) -> laravel::Result<()> {
        // Delete every key...
        todo!()
    }
}
```

对原子锁和[限流](/rust/docs/0.x/rate-limiting)的支持是可选的。要在自定义存储上支持锁，还需在 `Store` 上实现 `acquire_lock`、`release_lock`、`force_release_lock`、`refresh_lock` 和 `lock_owner`。要支持限流，请实现 `compare_and_swap`：

```rust
async fn acquire_lock(&self, name: &str, owner: &str, ttl: Duration) -> laravel::Result<bool> {
    // Acquire the lock for `owner` until `ttl` elapses if it is currently free...
    todo!()
}

async fn release_lock(&self, name: &str, owner: &str) -> laravel::Result<bool> {
    // Release the lock only if `owner` holds it...
    todo!()
}

async fn force_release_lock(&self, name: &str) -> laravel::Result<()> {
    // Release the lock regardless of owner...
    todo!()
}

async fn refresh_lock(&self, name: &str, owner: &str, ttl: Duration) -> laravel::Result<bool> {
    // Extend an unexpired lock held by `owner` to `ttl` from now...
    todo!()
}

async fn lock_owner(&self, name: &str) -> laravel::Result<Option<String>> {
    // Return the current owner if the lock is held and unexpired...
    todo!()
}

async fn compare_and_swap(
    &self,
    key: &str,
    current: Option<&str>,
    new: String,
    ttl: Duration,
) -> laravel::Result<bool> {
    // Atomically store `new` for `ttl` only if the current value matches `current`...
    todo!()
}
```

在 `src/app.rs` 中按名称注册你的驱动。当应用首次访问使用该驱动的存储时，Laravel 会延迟调用工厂函数：

```rust
Application::configure()
    .with_services(|app| {
        app.cache().extend("memcached", async |_app, _definition| {
            Ok(MemcachedStore {
                server: "127.0.0.1:11211".into(),
            })
        });
    })
```

扩展包可以在其[服务提供者](/rust/docs/0.x/packages#service-providers)的 `register` 方法中注册驱动。接下来，[定义一个存储](#defining-your-own-stores)来引用你的驱动名称，并在 `.env` 中选择它：

```rust
cache.add_store("memcached", StoreConfig::custom("memcached"));
```

```ini
CACHE_STORE=memcached
```

如果多个存储共享同一个驱动但配置不同（例如两台 Memcached 服务器），可以使用 `StoreConfig::custom("memcached").settings(..)` 为每个存储附加配置，并在你的工厂函数中通过 `definition.settings::<T>()` 读取这些配置。

<a id="testing" name="testing"></a>
## 测试

如[配置测试](/rust/docs/0.x/testing#configuring-your-tests)中所述，测试默认使用 `memory` 存储。每个测试都在隔离的应用实例中运行，并以空缓存开始，因此你可以直接在测试中与缓存交互：

```rust
use laravel::cache;
use laravel::testing::prelude::*;

#[laravel::test]
async fn reports_are_cached(app: Application) -> laravel::Result<()> {
    app.get("/reports/monthly").await.assert_ok();

    assert!(cache::has("report:monthly").await?);

    Ok(())
}
```

缓存过期遵循应用的时钟，因此你可以使用[时间旅行](/rust/docs/0.x/testing#time-travel)来测试过期行为，而无需休眠等待。
