# 并发与任务

- [简介](#introduction)
- [并发执行操作](#concurrent-operations)
    - [限制并发数](#limiting-concurrency)
- [时间限制与暂停](#time-limits-and-pauses)
- [后台工作](#managed-background-work)
- [派生任务](#spawned-tasks)
- [阻塞工作](#blocking-work)
- [周期任务（Ticks）](#ticks)
    - [选择 Tick 的运行位置](#choosing-where-ticks-run)
    - [测试 Tick](#testing-ticks)

<a id="introduction" name="introduction"></a>
## 简介

请求通常需要执行多个独立的操作，例如为仪表盘同时统计用户数量和订单数量。并发执行这些操作可以让响应耗时仅取决于最慢的那个查询，而不是所有查询耗时的总和。而另一些工作，例如在订单发货后通知 Webhook，则完全不需要延迟 HTTP 响应。

`laravel::task` 模块提供了用于并发执行以及在后台运行工作的辅助函数。建议优先使用这些辅助函数，而不是直接使用 `tokio::spawn`：它们会将应用的上下文（Context）和追踪 Span 传播到派生出的任务中，从而确保 `resolve`、`config`、HTTP 客户端以及日志记录能够继续按预期工作。

<a id="concurrent-operations" name="concurrent-operations"></a>
## 并发执行操作

要并发执行多个操作并等待它们全部完成，可以使用 `task::try_join!`。它会按照传入操作的顺序返回各个输出，或在遇到第一个错误时立即短路返回。例如，下面这个仪表盘处理器会并行统计用户和订单数量：

```rust
use laravel::db;
use laravel::prelude::*;
use laravel::task;
use serde_json::json;

pub async fn show() -> laravel::Result<Json<serde_json::Value>> {
    let (users, orders) = task::try_join!(
        db::table("users").count(),
        db::table("orders").count(),
    )?;

    Ok(Json(json!({ "users": users, "orders": orders })))
}
```

传入 Future 时不要附加 `.await`，因为宏会自动为你执行等待。当操作不返回 `Result` 时，请改用 `task::join!`。

要让多个操作竞速执行，并在第一个操作完成后立即继续执行，可以使用 `task::select!`。它会执行最先完成（胜出）的分支，并丢弃其余的 Future 以将其取消。例如，下面这个处理器会同时查询两个汇率提供商，并返回最先响应的结果：

```rust
use laravel::http::client;
use laravel::task;

pub async fn rates() -> laravel::Result<String> {
    let response = task::select! {
        response = client::get("https://rates.example.com/latest") => response?,
        response = client::get("https://backup-rates.example.com/latest") => response?,
    };

    Ok(response.text().into_owned())
}
```

这些宏都是从 Tokio 重新导出的。由于它们在当前任务中运行，因此这些操作可以借用处理器中的局部变量。它们共享同一个线程，并在等待 I/O 时交替执行，这非常适合数据库查询和 HTTP 请求。阻塞线程的代码也会使其他操作停滞，因此请将阻塞工作移至 [`spawn_blocking`](#blocking-work)。

<a id="limiting-concurrency" name="limiting-concurrency"></a>
### 限制并发数

有时你需要处理一组数据，例如获取用户账号下每个组织的 GitHub 资料，而上游 API 会限制你同时发送的请求数量。此时可以将集合、允许同时运行的最大操作数以及一个异步闭包传给 `task::map`：

```rust
use laravel::http::client;
use laravel::prelude::*;
use laravel::task;
use serde_json::Value;

pub async fn index() -> laravel::Result<Json<Vec<Value>>> {
    let orgs = ["laravel", "rust-lang", "tokio-rs"];

    let profiles = task::map(orgs, 5, async |org| {
        client::get("https://api.github.com/orgs/{org}")
            .url_parameters([("org", org)])
            .await?
            .json::<Value>()
    })
    .await?;

    Ok(Json(profiles))
}
```

`task::map` 会按照输入项的顺序返回结果，因此无论哪个请求先完成，`profiles[0]` 始终是 `laravel` 的资料。如果其中任何一次调用返回错误，`task::map` 会停止启动剩余的任务项，丢弃其他正在执行中的 Future 以将其取消，并返回该错误。

<a id="time-limits-and-pauses" name="time-limits-and-pauses"></a>
## 时间限制与暂停

对外发起的请求会一直等待远程服务响应，如果上游服务挂起，可能会拖住你的处理器。为了强制设置截止时间，可以将一个时长和一个 Future 传给 `task::timeout`。由于操作自身的 `Result` 嵌套在超时的 `Result` 内部，可以使用 `??` 对两层结果进行解包：

```rust
use laravel::http::client;
use laravel::prelude::*;
use laravel::task;

pub async fn rates() -> laravel::Result<String> {
    let response = task::timeout(
        3.seconds(),
        client::get("https://rates.example.com/latest"),
    )
    .await??;

    Ok(response.text().into_owned())
}
```

如果操作未能在规定时间内完成，`timeout` 会将其取消并返回一个 `task::TimedOut` 错误，Laravel 会将其渲染为 `504 Gateway Timeout` 响应。由于外层 `Result` 只会在超时时失败，因此你可以对其进行模式匹配，以便优雅地执行降级逻辑，例如返回缓存的汇率：

```rust
use laravel::cache;
use laravel::http::client;
use laravel::prelude::*;
use laravel::task;

pub async fn rates() -> laravel::Result<String> {
    let request = client::get("https://rates.example.com/latest");

    match task::timeout(3.seconds(), request).await {
        Ok(response) => Ok(response?.text().into_owned()),
        Err(_) => Ok(cache::get::<String>("rates").await?.unwrap_or_default()),
    }
}
```

要在不阻塞线程的情况下暂停执行（例如在受限流的 API 调用之间），可以 await `task::sleep`。在任务休眠期间，其他请求仍会继续运行：

```rust
use laravel::prelude::*;
use laravel::task;

task::sleep(500.milliseconds()).await;
```

<a id="managed-background-work" name="managed-background-work"></a>
## 后台工作

当用户不需要等待某个操作完成时，可以使用 `task::background` 来运行它。任务会立即开始执行，同时你的处理器返回响应。例如，下面这个处理器会在后台将订单标记为已发货并通知 Webhook：

```rust
use laravel::http::client;
use laravel::prelude::*;
use laravel::task;
use serde_json::json;

pub async fn ship(Params(id): Params<u64>) -> laravel::Result<Redirect> {
    // Mark the order as shipped...

    task::background(async move {
        client::post("https://example.com/webhooks/shipped")
            .json(json!({ "order_id": id }))
            .ensure_successful()
            .await?;

        Ok(())
    })?;

    Ok(Redirect::back())
}
```

该 Future 返回 `laravel::Result<()>`，Laravel 会像处理普通处理器一样[报告](/rust/docs/0.x/errors#reporting-errors)其中的任何错误或 panic。请使用 `async move` 捕获拥有所有权的值（例如 ID），并避免在任务内部读取请求或会话，因为该任务的生命周期可能会长于 HTTP 响应。`background` 本身仅在应用已经开始关闭时才会返回错误，因此可以使用 `?` 将其向上传播。

在优雅停机期间，服务器会等待正在进行的后台工作完成，最长等待时间为 `SERVER_SHUTDOWN_TIMEOUT`。控制台命令在退出前同样会等待后台工作完成，因此你也可以在[命令](/rust/docs/0.x/console#background-work)和[定时任务](/rust/docs/0.x/scheduling)回调中使用 `task::background`。

> [!WARNING]
> 后台工作不能替代[队列](/rust/docs/0.x/queues)。任务在失败时不会重试，并且如果进程意外退出，所有未完成的工作都会丢失。对于必须可靠成功的工作（例如银行卡扣款或发送收据），请改为分发队列任务。

<a id="spawned-tasks" name="spawned-tasks"></a>
## 派生任务

有时你可能希望先启动一个操作，在此期间执行其他工作，然后在同一个处理器中稍后收集它的输出。`task::spawn` 会将该 Future 作为一个独立任务启动（它可能会在另一个工作线程上运行），并返回一个可供你 await 的句柄。与 `laravel::task` 中的其他辅助函数一样，它会将当前应用的上下文（Context）和追踪 Span 传递到新任务中：

```rust
use laravel::db;
use laravel::prelude::*;
use laravel::task;
use serde_json::json;

pub async fn show() -> laravel::Result<Json<serde_json::Value>> {
    let orders = task::spawn(async { db::table("orders").count().await });

    let users = db::table("users").count().await?;
    let orders = orders.await??;

    Ok(Json(json!({ "users": users, "orders": orders })))
}
```

派生任务必须拥有其使用的所有数据，因此请使用 `async move` 捕获值。如果任务发生 panic，await 该句柄将会失败；否则它会返回任务的输出。当该输出本身也是一个 `Result` 时，可以使用 `??` 解包两层。派生任务的错误不会自动报告，因此请在处理器中将其返回，或者直接[报告](/rust/docs/0.x/errors#reporting-errors)它们。

丢弃句柄不会取消任务；它将继续在后台运行，但服务器关闭时不会等待它完成。对于需要优雅停机等待的工作，请使用 [`task::background`](#managed-background-work)。

<a id="blocking-work" name="blocking-work"></a>
## 阻塞工作

CPU 密集型任务或同步库（例如调整图片大小或生成大型导出文件）在完成之前会一直阻塞其所在的操作系统线程，从而延迟共享该线程的其他请求。可以使用 `task::spawn_blocking` 来卸载阻塞代码，它会在专用的阻塞线程池上运行该闭包，同时保留你的应用上下文（Context）和追踪 Span：

```rust
use laravel::task;

pub async fn export() -> laravel::Result<String> {
    let csv = task::spawn_blocking(move || {
        // Build a large CSV report with a synchronous library...
        String::from("id,total\n1,100\n")
    })
    .await?;

    Ok(csv)
}
```

数据库查询和 HTTP 客户端请求本身已经是异步的，不需要使用 `spawn_blocking`。一旦阻塞闭包开始运行，就无法在中途取消；将其句柄包裹在 `task::timeout` 中可以停止等待输出，但闭包本身仍会继续运行直至结束。

<a id="ticks" name="ticks"></a>
## 周期任务（Ticks）

有时，应用的每个进程都会维护一些内存中的状态，例如缓存的浏览次数，你希望定期将其刷新到数据库，而不是在每次请求时都写入。Tick 会在每个服务器进程和每个队列工作进程内部按固定时间间隔重复运行一个异步回调。你可以在 `src/app.rs` 中通过 `with_ticks` 注册 Tick：

```rust
use laravel::prelude::*;

use crate::services::ViewCounts;

async fn flush_view_counts(counts: Inject<ViewCounts>) -> laravel::Result<()> {
    counts.flush().await
}

Application::configure()
    .with_ticks(|ticks, _| {
        ticks
            .every(10.seconds(), flush_view_counts)
            .name("flush-view-counts")
            .when(|host| host.is_server())
            .run_on_shutdown();
    })
```

Tick 回调是一个返回 `()` 或 `laravel::Result<()>` 的异步函数或闭包，并且可以注入 `Inject<T>` [服务](/rust/docs/0.x/container)和 `Section<T>` [配置节](/rust/docs/0.x/configuration#your-own-config-sections)。每次 Tick 都会在各自的应用上下文（Context）中运行，其中的 `resolve`、`config` 和 `once` 的工作方式与在请求中相同。Laravel 会报告 Tick 中的任何错误或 panic，并继续调度后续的 Tick。[服务提供者](/rust/docs/0.x/packages#service-providers)可以在 `register` 中通过 `app.ticks()` 注册 Tick。

每次间隔都在上一次 Tick 完成后开始计时，因此 Tick 永远不会重叠。你可以使用以下方法配置 Tick：

| 方法 | 作用 |
| --- | --- |
| `name("flush-view-counts")` | 为 Tick 命名，用于日志输出和[测试](#testing-ticks)。 |
| `immediately()` | 进程启动后立即运行第一次 Tick，而不是等待一个间隔后再运行。 |
| `jitter(2.seconds())` | 在给定时间范围内随机化每次等待时长，使同时启动的进程不会步调一致地触发 Tick。 |
| `run_on_shutdown()` | 在停机期间、正在处理的请求或任务完成后最后运行一次 Tick，以刷新所有剩余的缓冲状态。 |
| `when(\|host\| host.is_server())` | 仅在闭包允许的进程中运行该 Tick。 |

Tick 会在 HTTP 服务器（`serve`）和每个[队列工作进程](/rust/docs/0.x/queues#running-the-worker)（`queue:work`）中运行。其他控制台命令、任务调度器以及测试不会自动运行它们。

<a id="choosing-where-ticks-run" name="choosing-where-ticks-run"></a>
### 选择 Tick 的运行位置

有些 Tick 仅适用于特定类型的进程。例如，如果只有 HTTP 请求会增加缓冲中的浏览次数，那么队列工作进程就没有需要刷新的内容。此时可以向 `when` 传入一个闭包，用于检查当前的 `Host` 并在需要运行该 Tick 时返回 `true`（Laravel 会在每次 Tick 前评估该闭包，因此你也可以在其中检查配置值）：

```rust
use laravel::foundation::Host;
use laravel::prelude::*;

Application::configure()
    .with_ticks(|ticks, _| {
        ticks
            .every(10.seconds(), flush_view_counts)
            .when(|host| host.is_server());

        ticks
            .every(10.seconds(), flush_job_metrics)
            .when(|host| host.is_worker());

        ticks
            .every(10.seconds(), flush_priority_metrics)
            .when(|host| match host {
                Host::Worker { queues, .. } => queues.iter().any(|queue| queue == "high"),
                _ => false,
            });
    })
```

`Host::Server` 表示 HTTP 服务器，而 `Host::Worker` 表示队列工作进程，并携带其处理的连接和队列名称。要在你自己的[长时运行控制台命令](/rust/docs/0.x/console#long-running-commands)中运行 Tick，可以在 `#[command]` 中添加 `with_ticks`（例如 `#[command("feeds:watch", long_running, with_ticks)]`），这会将宿主设置为包含该命令名称的 `Host::Command`。

你也可以在应用中的任何位置（例如在任务或服务内部）通过调用 `foundation::host()` 来检查当前进程的宿主。在一次性控制台命令和测试中，它会返回 `None`：

```rust
use laravel::foundation;

if foundation::host().is_some_and(|host| host.is_worker()) {
    // Running in a queue worker...
}
```

> [!NOTE]
> 每个服务器进程和队列工作进程都会独立运行与其匹配的 Tick。对于需要在整个集群中只运行一次或在每天特定时间执行的工作，请改用[任务调度器](/rust/docs/0.x/scheduling)。

<a id="testing-ticks" name="testing-ticks"></a>
### 测试 Tick

测试不会按定时器运行 Tick。要在测试中执行已命名的 Tick，请调用 `app.tick`（它会直接调用该 Tick，而不会评估其 `when` 闭包）并对其效果进行断言：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn flushing_saves_view_counts(app: Application) -> laravel::Result<()> {
    app.tick("flush-view-counts").await?;

    // Assert on what the tick saved...

    Ok(())
}
```
