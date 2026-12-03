# 缓存

- [简介](#introduction)
- [配置](#configuration)
    - [数据库存储](#the-database-store)
    - [Redis 存储](#the-redis-store)
    - [故障转移存储](#the-failover-store)
    - [使用多个存储](#using-several-stores)
- [使用缓存](#using-the-cache)
    - [获取缓存项](#retrieving-items)
    - [获取并存储](#retrieve-and-store)
    - [过期仍可用并后台刷新](#stale-while-revalidate)
    - [存储缓存项](#storing-items)
    - [计数器](#counters)
    - [移除缓存项](#removing-items)
    - [记忆化读取](#memoizing-reads)
- [原子锁](#atomic-locks)
    - [管理锁](#managing-locks)
    - [跨进程管理锁](#managing-locks-across-processes)
    - [刷新锁](#refreshing-locks)
- [日志记录](#logging)
- [自定义缓存存储](#cache-stores-of-your-own)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

应用程序执行的某些工作可能较慢或开销较大，例如生成需要耗时数秒的报表，或者调用有请求频率限制的外部 API。当这些数据并非在每次请求时都会发生变化时，你可以将其缓存一段时间，这样后续请求就可以直接读取已存储的值，而无需重复执行该工作。

Laravel 为所有缓存存储提供了统一的 API，因此你可以先从内存存储开始，之后无需更改应用程序代码即可迁移到数据库或 Redis。例如，下面的仪表盘处理器每 10 分钟最多统计一次用户数量：

```go
package dashboard

import (
	"context"
	"fmt"
	"time"

	"go.laravel.com/cache"
	"go.laravel.com/db"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	users, err := cache.Remember(
		r,
		"users:count",
		10*time.Minute,
		func(ctx context.Context) (int, error) {
			return db.Table("users").Count(ctx)
		},
	)
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(fmt.Sprintf("%d users", users))
}
```

<a id="configuration" name="configuration"></a>
## 配置

`CACHE_STORE` 环境变量用于选择 `cache` 包中的函数所使用的默认存储。Laravel 内置了多种存储：

| 存储 | 保存位置 |
| --- | --- |
| `memory` | 保存在每个进程的内存中，进程运行期间一直有效。未设置 `CACHE_STORE` 时，Laravel 会使用此存储。 |
| `database` | 保存在共享的[数据库](/go/docs/0.x/database)表中，详见[数据库存储](#the-database-store)。 |
| `redis` | 保存在共享的 [Redis](/go/docs/0.x/redis) 服务器上，详见 [Redis 存储](#the-redis-store)。 |
| `failover` | 保存在多个存储中第一个可用的存储里，详见[故障转移存储](#the-failover-store)。 |
| `discard` | 不保存任何内容。每次读取都会未命中，相当于关闭缓存。 |

新建应用程序默认使用 `database` 存储，以便每个进程和服务器共享缓存值、[锁](#atomic-locks)和[限流](/go/docs/0.x/rate-limiting)数据：

```ini
CACHE_STORE=database
```

当应用程序运行在单台服务器上，且不需要缓存数据在重启后依然保留时，`memory` 存储就能很好地满足需求。

Laravel 会在每个缓存键前加上 `CACHE_PREFIX`，使共享同一个存储的多个应用程序不会互相读取对方的值。该前缀默认根据你的应用程序名称生成，例如 `laravel_cache_`。

<a id="the-database-store" name="the-database-store"></a>
### 数据库存储

`database` 存储将缓存值保存在 `cache` 表中，将[原子锁](#atomic-locks)保存在 `cache_locks` 表中。你应用程序的 `create_cache_table` 数据库迁移会通过 `cache.CreateTables(ctx)` 创建这两张表，因此在使用 `database` 存储之前请先运行数据库迁移：

```shell
laravel migrate
```

如果你需要向现有应用程序添加缓存表，可以在[数据库迁移](/go/docs/0.x/migrations)中调用 `cache.CreateTables(ctx)`。它会使用你配置的表名（`DB_CACHE_TABLE` 和 `DB_CACHE_LOCK_TABLE`）来创建这两张表。

默认情况下，`database` 存储使用 `DATABASE_URL` 所指定的数据库。你可以通过 `DB_CACHE_TABLE` 和 `DB_CACHE_LOCK_TABLE` 为这些表指定其他名称。若要将缓存保存在另一个数据库中，请将该数据库添加到 [`cfg.Database.Connections`](/go/docs/0.x/database#defining-more-connections)，并在 `DB_CACHE_CONNECTION` 中指定其名称。

锁与缓存值位于同一个数据库中。如果你希望将锁保存在另一个数据库中，也请将该数据库添加到 `cfg.Database.Connections`，并在 `DB_CACHE_LOCK_CONNECTION` 中指定其名称：

```ini
DB_CACHE_LOCK_CONNECTION=locks
```

Laravel 大约每小时会自动删除一次已过期的行，因此无需配置定时任务。若要立即删除已过期的行，可以运行 `cache:prune`，并可选择传入一个存储名称以清理该存储而非默认存储：

```shell
laravel cache:prune
laravel cache:prune database
```

> [!NOTE]
> 在存储所在数据库的[数据库事务](/go/docs/0.x/database#transactions)内部，缓存写入操作会加入该事务，并在事务失败时回滚。若要让缓存写入独立于你的事务，请使用 `DB_CACHE_CONNECTION` 将缓存保存在另一个数据库中。[锁](#atomic-locks)不会加入你的事务，因此只要你获取了锁，其他请求就会立即看到该锁，且事务回滚不会释放它。在每次只允许一个写入操作的 SQLite 上，锁则会加入事务，因为在事务外部获取的锁会等待事务结束。

<a id="the-redis-store" name="the-redis-store"></a>
### Redis 存储

`redis` 存储将缓存值保存在 `cache` [Redis 连接](/go/docs/0.x/redis#configuration)上（除非你设置了 `REDIS_CACHE_DB`，否则默认使用数据库 1），并将锁保存在 `default` 连接上。它同样支持 Valkey，包括 [Laravel Cloud](https://laravel.com/cloud) 上的托管 Valkey。配置好 Redis 连接后，在你的 `.env` 文件中选择 `redis` 存储：

```ini
CACHE_STORE=redis
```

如果你想将缓存值或锁发送到其他 Redis 连接，请在 `REDIS_CACHE_CONNECTION` 和 `REDIS_CACHE_LOCK_CONNECTION` 中指定它们的名称。Redis 会自行过期键，因此无需手动清理。

> [!WARNING]
> 清空 `redis` 存储会删除 `cache` 连接所在 Redis 数据库中的所有键，无论其前缀是什么。请像默认配置那样将 `cache` 连接保留在单独的 Redis 数据库中，并将你自己的 Redis 键保存在另一个数据库中。

<a id="the-failover-store" name="the-failover-store"></a>
### 故障转移存储

如果你的主缓存存储变得不可用，每次读取或写入缓存的请求都会随之失败。`failover` 存储会按顺序尝试一组存储，并在某个操作失败时自动切换到下一个存储。`CACHE_FAILOVER_STORES` 列出了这些存储，默认值为 `database,memory`：

```ini
CACHE_STORE=failover
CACHE_FAILOVER_STORES=redis,database
```

当某个存储开始失败时，Laravel 会记录一条警告日志。在故障转移期间，缓存值不会在存储之间复制，且[原子锁](#atomic-locks)永远不会进行故障转移：锁始终使用列表中的第一个存储，因此当该存储宕机时，获取锁会直接失败。

<a id="using-several-stores" name="using-several-stores"></a>
### 使用多个存储

大多数应用程序只需要 `CACHE_STORE` 所选择的这一个存储。有时你也会需要第二个存储，例如将报表保存在数据库中，而其余数据都保存在 Redis 里。将存储名称传入 `cache.Named`，它会返回一个 `*cache.Cache`，其中包含本页中每个函数对应的方法：

```go
reports := cache.Named(r, "database")

total, err := reports.Remember[int](
	r,
	"reports:total",
	time.Hour,
	func(ctx context.Context) (int, error) {
		return db.Table("orders").Count(ctx)
	},
)
```

`cache.Named` 接收[存储列表](#configuration)中的任意存储名称、[你自己的自定义存储](#cache-stores-of-your-own)，或由[扩展包](/go/docs/0.x/packages)添加的存储。如果指定一个不存在的存储，或在没有数据库的应用程序中指定 `database` 存储，程序将会 panic 并给出提示说明需要修复的问题。

<a id="using-the-cache" name="using-the-cache"></a>
## 使用缓存

`cache` 包中的函数（如 `Get` 和 `Remember`）的第一个参数都是 `context.Context`，并使用该上下文（Context）所携带的应用程序的缓存。在处理器中，传入请求对象 `r` 即可。[队列任务](/go/docs/0.x/queues)、[事件监听器](/go/docs/0.x/events)或[控制台命令](/go/docs/0.x/console)则会传入它们接收到的 `ctx`，因此相同的缓存代码在它们之中都能正常工作。

如果你希望在生命周期超出当前请求的 goroutine 中使用缓存，请使用 [`r.Background`](/go/docs/0.x/context#background-work) 启动 goroutine 并使用它传给你函数的上下文（Context），而不是自行使用 `go` 启动 goroutine。

<a id="retrieving-items" name="retrieving-items"></a>
### 获取缓存项

使用 `cache.Get` 并通过方括号指定类型来获取缓存值。Go 无法从键推断出类型，因此方括号是必需的。当键不存在或已过期时，`Get` 会返回 `false`。你可以使用 `cache.Has` 检查某个键是否有值：

```go
name, ok, err := cache.Get[string](r, "user:42:name")

cached, err := cache.Has(r, "user:42:name")
```

若要在一次调用中获取一个值并将其从缓存中移除，请使用 `cache.Pull`。例如，邀请码应该只能使用一次：

```go
code, ok, err := cache.Pull[string](r, "invitation:42:code")
```

若要在单次调用中获取多个键，请使用 `cache.Many`。它会返回一个从每个有值的键映射到对应值的 map，因此缺失的键不会出现在该 map 中：

```go
names, err := cache.Many[string](r, "user:1:name", "user:2:name")
```

<a id="retrieve-and-store" name="retrieve-and-store"></a>
### 获取并存储

通常，你会希望从缓存中读取一个值，并在其缺失时进行计算。`cache.Remember` 在一次调用中就能完成这两件事：如果存在缓存值则直接返回，否则调用你的函数并将函数返回的值按指定的持续时间存入缓存。例如，以下代码将已发布文章的标题缓存一小时：

```go
titles, err := cache.Remember(r, "posts:titles", time.Hour, func(ctx context.Context) ([]string, error) {
	return db.Table("posts").WhereNotNull("published_at").Pluck[string](ctx, "title")
})
```

如果你的函数返回错误，`Remember` 会直接返回该错误而不会缓存任何内容。

如果多个请求同时未命中缓存，它们各自都会调用该函数。当该工作同一时间只能运行一次时，请使用[原子锁](#atomic-locks)进行协调。

<a id="stale-while-revalidate" name="stale-while-revalidate"></a>
### 过期仍可用并后台刷新

使用 `Remember` 时，第一个发现值已过期的请求必须等待你的函数重新计算该值。对于较慢的查询或 API 调用，`cache.Flexible` 可以避免这种等待：它会立即返回旧值，同时在后台刷新该值。依次传入该值保持新鲜的时长，以及 Laravel 总共可以提供该值的最长时长：

```go
posts, err := cache.Flexible(
	r,
	"posts:count",
	5*time.Minute,
	10*time.Minute,
	func(ctx context.Context) (int, error) {
		return db.Table("posts").Count(ctx)
	},
)
```

在前 5 分钟内，`Flexible` 会直接返回缓存值。在第 5 到第 10 分钟之间，它会立即返回旧值，并在一个新的 goroutine 中调用你的函数来替换该值，因此请求无需等待。10 分钟后，该值彻底过期，下一个请求会在 `Flexible` 返回之前先调用该函数，行为与 `Remember` 相同。

由于后台调用可能在响应发送之后才完成，它会接收一个不会因请求结束而取消的上下文（Context）。请在你函数内部的工作中使用这个 `ctx`，而不是使用请求对象。如果后台调用失败，Laravel 会记录该错误并继续提供旧值。
<a id="storing-items" name="storing-items"></a>
### 存储缓存项

使用 `cache.Put` 在指定的生命周期内存储一个值。每个缓存值都需要设置生命周期，因此对于极少变化的值，可以设置较长的生命周期：

```go
err := cache.Put(r, "user:42:name", "Taylor", 10*time.Minute)

err = cache.Put(r, "settings", map[string]string{"theme": "dark"}, 24*time.Hour)
```

缓存值以 JSON 格式存储，因此你可以存储任何可由 `encoding/json` 编码的数据，并以任意可解码的目标类型将其读回。如果 `Get` 找到的值无法解码为你请求的类型，它会返回错误，而不是返回 `false`。相比之下，`Remember` 和 `Flexible` 会将此类值视为缺失并重新计算，因此修改了结构体字段的部署依然能够正常工作。

使用 `cache.Add` 仅在键尚未有值时才存储该值。Laravel 会在同一步骤中完成检查与写入，如果成功存储了该值，`Add` 返回 `true`；如果另一个请求抢先写入了值，则返回 `false`：

```go
started, err := cache.Add(r, "report:monthly:started", true, 10*time.Minute)
if err != nil {
	return web.Fail(err)
}
if started {
	// This request generates the report...
}
```

使用 `cache.PutMany` 为多个键和值设置相同的生命周期并进行存储；使用 `cache.Touch` 为已存在的键设置新的生命周期，而无需重写其值。`Touch` 会返回该键原本是否存在可供更新生命周期的值：

```go
err := cache.PutMany(r, map[string]any{
	"user:1:name": "Taylor",
	"user:2:name": "Abigail",
}, 10*time.Minute)

touched, err := cache.Touch(r, "report:monthly", 30*time.Minute)
```

<a id="counters" name="counters"></a>
### 计数器

使用 `cache.IncrementOrAdd` 递增一个整数计数器并返回其新值。如果计数器尚不存在，`IncrementOrAdd` 会使用给定的增量和生命周期创建该计数器。例如，下面的代码统计客户端在一分钟时间窗口内的请求数：

```go
hits, err := cache.IncrementOrAdd(r, "hits:"+r.IP(), 1, time.Minute)
```

`cache.Increment` 会在不改变现有计数器生命周期的情况下调整其值，如果该键不存在则返回 `false`。要递减计数器，请传入一个负数：

```go
visits, ok, err := cache.Increment(r, "visits", 1)

remaining, ok, err := cache.Increment(r, "credits", -1)
```

<a id="removing-items" name="removing-items"></a>
### 删除缓存项

使用 `cache.Forget` 删除单个键，或使用 `cache.Flush` 清空存储中的所有值：

```go
err := cache.Forget(r, "user:42:name")

err = cache.Flush(r)
```

你也可以使用 `cache:clear` 命令清空默认存储，或按名称清空指定的存储：

```shell
laravel cache:clear
laravel cache:clear database
```

每个运行中的进程都维护着各自独立的 `memory` 存储，因此 `cache:clear` 无法清空正在运行的 Web 服务器的 `memory` 存储。如需清空 `memory` 存储，请重启服务器。

> [!WARNING]
> 清空操作会忽略 `CACHE_PREFIX`。清空 `database` 存储会清空整张缓存表，包括共享该表的其他应用所写入的值。

<a id="memoizing-reads" name="memoizing-reads"></a>
### 读取记忆化

当单个请求多次读取同一个缓存键时（例如中间件、布局和处理器各自都需要读取的设置值），`cache.Memo` 可以避免对缓存存储的额外往返请求。它会返回一个带有记忆化缓存（memo）的默认存储，在当前请求的剩余生命周期内将每次读取的值保留在内存中：

```go
settings := cache.Memo(r)

theme, ok, err := settings.Get[string](r, "settings:theme") // Reads the store...
theme, ok, err = settings.Get[string](r, "settings:theme")  // Served from memory...
```

同一请求中的每次 `cache.Memo(r)` 调用都共享同一份记忆化缓存，因此中间件和处理器合计只会读取一次缓存存储。要对其他存储启用记忆化，请在其上调用 `Memo`，例如 `cache.Named(r, "database").Memo()`。写入或删除某个键会清除其记忆化值，从而确保请求始终能看到自己写入的最新内容。

<a id="atomic-locks" name="atomic-locks"></a>
## 原子锁

原子锁可以协调任务执行，使同一时间只有一个进程能够运行关键代码段，例如在多个用户同时请求时生成一份开销高昂的报表。`database` 和 `redis` 存储上的锁会在所有进程与服务器之间共享。`memory` 存储上的锁仅在单个进程内进行协调，而 `discard` 存储则不强制执行锁。

<a id="managing-locks" name="managing-locks"></a>
### 管理锁

调用 `cache.Lock`，传入锁名称以及持有锁的最长时间。`Run` 会尝试获取锁，获取成功后执行你的函数，并在函数返回或发生 panic 时自动释放锁。在此示例中，当报表正在生成时到达的请求会收到一条提示消息，而不会再次生成报表：

```go
package reports

import (
	"context"
	"time"

	"go.laravel.com/cache"
	"go.laravel.com/web"
)

func Generate(r *web.Request) *web.Response {
	lock := cache.Lock(r, "reports", 10*time.Second)

	acquired, err := lock.Run(r, func(ctx context.Context) error {
		// Generate the report...
		return nil
	})
	if err != nil {
		return web.Fail(err)
	}
	if !acquired {
		return web.Text("The report is already being generated.")
	}

	return web.Text("Report generated.")
}
```

如果锁不可用，你可以使用 `BlockRun` 等待获取锁，并传入最长等待时间及要运行的函数。如果在超时前无法获取锁，`BlockRun` 会返回 `*cache.LockTimeoutError`，当你将其传递给 `web.Fail` 时，Laravel 会将其渲染为 `423 Locked` 响应：

```go
lock := cache.Lock(r, "reports", 10*time.Second)
err := lock.BlockRun(r, 5*time.Second, func(ctx context.Context) error {
	// Lock acquired after waiting up to 5 seconds...
	return nil
})
if err != nil {
	return web.Fail(err)
}
```

如果你需要自行管理锁的获取与释放（例如在[刷新锁](#refreshing-locks)或在另一个进程中释放锁时），可以调用 `Acquire` 或 `Block`，并配合 `defer lock.Release(r)` 使用。

如果你希望自行处理超时（例如提示用户稍后重试），可以使用 `errors.AsType` 检查该错误：

```go
if _, ok := errors.AsType[*cache.LockTimeoutError](err); ok {
	// Unable to acquire the lock...
}
```

使用锁保护[数据库事务](/go/docs/0.x/database#transactions)时，请在开启事务之前获取锁，以确保锁仅在事务提交之后才被释放。

> [!WARNING]
> 使用 `Acquire` 或 `Block` 手动获取锁时，请务必使用 `Release` 释放你获取的每一个锁（或者优先使用会自动释放锁的 `Run` 和 `BlockRun`）。未释放的锁会一直保持持有状态直至超时，因此请设置比受保护任务耗时更长的持有时间，或者在任务推进过程中[刷新](#refreshing-locks)锁。

<a id="managing-locks-across-processes" name="managing-locks-across-processes"></a>
### 跨进程管理锁

有时你需要在某个进程中获取锁，并在另一个进程中释放它，例如在处理器中获取锁，并在[队列任务](/go/docs/0.x/queues)完成时释放。`Owner` 会返回用于标识锁持有者的令牌，将该令牌传递给任务即可：

```go
package podcasts

import (
	"time"

	"go.laravel.com/cache"
	"go.laravel.com/queue"
	"go.laravel.com/web"

	"app/jobs"
)

func Process(r *web.Request) *web.Response {
	podcastID, err := r.PathInt("podcast")
	if err != nil {
		return web.Fail(err)
	}

	lock := cache.Lock(r, "processing", 2*time.Minute)

	acquired, err := lock.Acquire(r)
	if err != nil {
		return web.Fail(err)
	}
	if acquired {
		job := jobs.ProcessPodcast{PodcastID: podcastID, Owner: lock.Owner()}

		if _, err := queue.Dispatch(r, job); err != nil {
			return web.Fail(err)
		}
	}

	return web.Back()
}
```

在任务内部，使用 `cache.RestoreLock` 和持有者令牌恢复该锁，然后将其释放：

```go
// jobs/process_podcast.go
package jobs

import (
	"context"

	"go.laravel.com/cache"
)

type ProcessPodcast struct {
	PodcastID int64
	Owner     string
}

func (j ProcessPodcast) Handle(ctx context.Context) error {
	// Process the podcast...

	_, err := cache.RestoreLock(ctx, "processing", j.Owner).Release(ctx)

	return err
}
```

若要无视当前持有者强制释放锁，请调用 `ForceRelease`：

```go
err := cache.RestoreLock(r, "processing", "").ForceRelease(r)
```

<a id="refreshing-locks" name="refreshing-locks"></a>
### 刷新锁

对于耗时较长的任务，与其一开始就猜测一个很长的锁时间，不如先获取一个较短的锁，并在任务推进过程中不断延长它。`Refresh` 会从当前时刻起将锁延长其原始生命周期，如果锁已被其他持有者占有，则返回 `false`：

```go
lock := cache.Lock(r, "yearly-reports", time.Minute)

acquired, err := lock.Acquire(r)
if err != nil {
	return web.Fail(err)
}
if !acquired {
	return web.Text("The reports are already being generated.")
}
defer lock.Release(r)

for month := 1; month <= 12; month++ {
	refreshed, err := lock.Refresh(r)
	if err != nil {
		return web.Fail(err)
	}
	if !refreshed {
		return web.Text("Another process took over the reports.")
	}

	// Generate the month's report...
}
```

如果锁已过期且在此期间没有其他进程获取它，`Refresh` 会重新获取该锁并返回 `true`。由于在锁空闲期间可能已有其他进程执行了部分工作，因此请在每个步骤开始前刷新锁，而不是在步骤结束后刷新。

由于恢复的锁并不知道其原始生命周期，请改用 `RefreshFor` 来延长锁时间，例如 `RefreshFor(ctx, 2*time.Minute)`。

<a id="logging" name="logging"></a>
## 日志

缓存在每次读取、写入或删除键时都会写入一条 `debug` 级别的[日志](/go/docs/0.x/logging)。每条日志都包含存储名称以及去除 `CACHE_PREFIX` 后的键名，但不会输出缓存值。请求期间写入的日志会携带该请求的 ID，因此你可以找出某个请求读取的所有键。将日志级别设置为 `debug` 即可显示这些日志：

```ini
LOG_LEVEL=debug
```

| 消息 | 写入时机 |
| --- | --- |
| `cache hit` | 读取时命中了缓存值。 |
| `cache missed` | 读取时未找到缓存值。 |
| `cache written` | 存储了值，或计数器发生变化。 |
| `cache forgotten` | 移除了一个键。 |
| `cache flushed` | 清空了整个存储。 |

<a id="cache-stores-of-your-own" name="cache-stores-of-your-own"></a>
## 自定义缓存存储

若要将缓存值存储在没有内置存储驱动的后端（例如 Memcached）中，可以实现 `cache.Store` 接口。你的存储只需按键存储字节数据即可；Laravel 会为你处理 JSON 编码、键前缀、生命周期以及日志记录：

```go
type Store interface {
	Get(ctx context.Context, key string) ([]byte, error)
	Put(ctx context.Context, key string, value []byte, ttl time.Duration) error
	CompareAndSwap(ctx context.Context, key string, old, value []byte, ttl time.Duration) (bool, error)
	Increment(ctx context.Context, key string, by int64) (int64, bool, error)
	Forget(ctx context.Context, key string) error
	Flush(ctx context.Context) error
	AcquireLock(ctx context.Context, name, owner string, ttl time.Duration) (bool, error)
	ReleaseLock(ctx context.Context, name, owner string) (bool, error)
	LockOwner(ctx context.Context, name string) (string, error)
}
```

每个方法的文档注释都说明了该方法必须完成的行为。`CompareAndSwap` 必须在同一步骤中完成检查与写入，因为 `Add` 和[限流](/go/docs/0.x/rate-limiting)都依赖于它。如果你的后端支持在一次往返中读写多个键，还可以实现 `cache.ManyStore` 的 `GetMany` 和 `PutMany` 方法，`cache.Many` 和 `cache.PutMany` 将会使用它们。如果你的后端会一直保留过期值直到主动删除，请实现 `cache.PruningStore` 的 `Prune` 方法，`cache:prune` 将会调用它。

在 `bootstrap/app.go` 的 `Register` 选项中按名称注册你的存储。在此示例中，`stores` 是你自己的包，用于存放 Memcached 存储：

```go
return laravel.Options{
	// ...

	Register: func(app *laravel.Registrar) error {
		app.CacheStore("memcached", stores.NewMemcachedStore(
			app.Env().String("MEMCACHED_ADDR", "127.0.0.1:11211"),
		))

		return nil
	},
}
```

[扩展包](/go/docs/0.x/packages#what-a-package-can-add)也可以在它的 `Register` 方法中使用 `app.CacheStore` 以相同的方式注册存储。接下来，在 `.env` 文件中选择该存储：

```ini
CACHE_STORE=memcached
```

该名称适用于所有需要指定存储名称的地方，例如 `cache.Named(r, "memcached")` 或 `CACHE_FAILOVER_STORES=memcached,memory`。如果使用的名称与内置存储（例如 `redis`）相同，则会替换该内置存储。

<a id="testing" name="testing"></a>
## 测试

如[配置测试](/go/docs/0.x/testing#configuring-your-tests)中所述，测试默认使用 `memory` 存储。每个测试都在其各自的应用实例中运行，并以空缓存开始。`client.Context()` 携带了该测试的应用实例，因此你可以在测试中将其传递给 `cache` 包里的任何函数：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/cache"

	"app/tests"
)

func TestReportsAreCached(t *testing.T) {
	client := tests.New(t)

	client.Get("/reports/monthly").AssertOK()

	cached, err := cache.Has(client.Context(), "report:monthly")
	if err != nil || !cached {
		t.Errorf("the monthly report isn't cached (%v)", err)
	}
}
```

缓存值依据应用时钟过期，因此你可以使用[时间旅行](/go/docs/0.x/testing#time-travel)（例如 `client.Travel(2 * time.Hour)`）来测试值过期后的行为，而无需实际等待。
