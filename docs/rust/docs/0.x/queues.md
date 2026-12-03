# 队列

- [简介](#introduction)
    - [连接与队列](#connections-and-queues)
- [配置](#configuration)
    - [驱动](#drivers)
    - [jobs 数据表](#the-jobs-table)
    - [Redis](#redis)
    - [Amazon SQS](#amazon-sqs)
    - [Laravel Cloud](#laravel-cloud)
    - [自定义连接](#defining-your-own-connections)
- [创建任务](#creating-jobs)
    - [任务中的模型](#models-in-jobs)
    - [任务名称](#job-names)
- [分发任务](#dispatching-jobs)
    - [连接、队列与延迟](#connections-queues-and-delays)
    - [数据库事务](#database-transactions)
    - [同步分发](#synchronous-dispatching)
    - [批量分发任务](#dispatching-jobs-in-bulk)
    - [防抖任务](#debounced-jobs)
- [重试与超时](#job-options)
    - [限制错误次数](#limiting-errors)
- [任务内部操作](#inside-a-job)
    - [释放、删除与标记失败](#releasing-deleting-and-failing)
    - [处理失败](#handling-failures)
- [任务中间件](#job-middleware)
    - [定义中间件](#defining-middleware)
    - [为任务分配中间件](#assigning-middleware-to-jobs)
- [任务链](#job-chains)
    - [向任务链添加任务](#adding-jobs-to-the-chain)
    - [任务链失败处理](#chain-failures)
- [任务批处理](#job-batches)
    - [批处理数据表](#the-batches-tables)
    - [批处理回调](#batch-callbacks)
    - [任务链与批处理](#chains-and-batches)
    - [添加任务与取消批处理](#adding-jobs-and-cancelling-batches)
    - [检查批处理状态](#inspecting-batches)
    - [批处理失败处理](#batch-failures)
    - [清理批处理记录](#pruning-batches)
- [运行工作进程](#running-the-worker)
    - [工作进程选项](#worker-options)
    - [工作进程并发](#worker-concurrency)
    - [在生产环境中运行工作进程](#running-workers-in-production)
    - [在 Laravel Cloud 上运行工作进程](#laravel-cloud-workers)
    - [重启工作进程](#restarting-workers)
    - [暂停队列](#pausing-queues)
    - [统计任务数量](#counting-jobs)
- [失败的任务](#failed-jobs)
- [事件](#events)
- [编写驱动](#writing-a-driver)
- [测试](#testing)
    - [模拟队列](#faking-the-queue)
    - [测试任务](#testing-a-job)
    - [测试任务链](#testing-chains)
    - [测试批处理](#testing-batches)

<a id="introduction" name="introduction"></a>
## 简介

在构建 Web 应用时，某些任务可能需要花费较长时间，不适合让用户一直等待，例如对上传的播客进行转码或批量发送电子邮件。队列允许你将这类工作作为任务延迟执行，使应用能够立即做出响应，同时由独立的队列工作进程在后台进行处理。

Laravel 为数据库、Redis、Amazon SQS 以及 Laravel Cloud 托管队列提供了统一的队列 API。每个任务都是一个带有异步 `handle` 方法的结构体，当工作进程通过 `laravel queue:work` 取出该任务时，该方法便会执行。

对于不需要在重启后保留的轻量级工作，可以使用 [`task::background`](/rust/docs/0.x/tasks#managed-background-work) 在当前进程中运行，而无需使用队列。如需将事件监听器放入队列，请使用[队列监听器](/rust/docs/0.x/events#queued-listeners)。

<a id="connections-and-queues" name="connections-and-queues"></a>
### 连接与队列

在分发任务之前，了解“连接”与“队列”之间的区别非常重要。连接是用于保存任务的后端服务，例如数据库或 Redis 服务器。队列是连接上带有名称的任务列表，一个连接可以包含任意数量的队列。

分发任务时若未指定队列，任务将被推送到该连接的 `default` 队列中。使用不同的队列可以让你为任务设置优先级。例如，你可以将紧急任务推送到 `high` 队列，并指示工作进程优先处理它们：

```shell
laravel queue:work --queue=high,default
```

<a id="configuration" name="configuration"></a>
## 配置

默认情况下，Laravel 使用 `database` 队列连接，并将队列中的任务存储在默认数据库连接下的 `jobs` 表中。你可以通过环境变量选择其他连接或自定义默认配置：

| 环境变量 | 设置项 | 默认值 |
| --- | --- | --- |
| `QUEUE_CONNECTION` | 默认连接 | `database` |
| `DB_QUEUE_CONNECTION`, `DB_QUEUE_TABLE`, `DB_QUEUE` | `database` 连接所使用的数据库连接、数据表和默认队列 | 默认数据库连接、`jobs` 和 `default` |
| `REDIS_QUEUE_CONNECTION`, `REDIS_QUEUE` | `redis` 连接所使用的 Redis 连接和默认队列 | `default` 和 `default` |
| `DB_QUEUE_FAILED_CONNECTION`, `DB_QUEUE_FAILED_TABLE` | [失败的任务](#failed-jobs)的存储位置 | 默认数据库连接和 `failed_jobs` |

[Amazon SQS](#amazon-sqs) 和 [Laravel Cloud](#laravel-cloud) 连接拥有各自独立的环境变量。

<a id="drivers" name="drivers"></a>
### 驱动

Laravel 内置了多种队列驱动：

| 驱动 | 行为 |
| --- | --- |
| `database` | 将任务存储在你某个[数据库连接](/rust/docs/0.x/database)的[数据表](#the-jobs-table)中 |
| `redis` | 将任务存储在 [Redis](#redis) 中。需要启用 `redis` feature |
| `sqs` | 将任务推送到 [Amazon SQS](#amazon-sqs) 队列中。需要启用 `sqs` feature |
| `cloud` | 将任务推送到 [Laravel Cloud 托管队列](#laravel-cloud)中。需要启用 `sqs` feature |
| `sync` | 在当前进程中立即执行每个任务，并在分发时返回任何错误 |
| `discard` | 直接丢弃已分发的任务而不执行 |

在本地开发期间，如果你不想单独运行工作进程，`sync` 驱动会非常有用；Laravel 在测试中也默认使用该驱动。如需完全禁用队列任务处理，请设置 `QUEUE_CONNECTION=discard`。

<a id="the-jobs-table" name="the-jobs-table"></a>
### jobs 数据表

`database` 驱动将队列中的任务存储在 `jobs` 表中，并将永久[失败的任务](#failed-jobs)移至 `failed_jobs` 表，以便你日后检查和重试。新建的应用会在 `create_jobs_table` 数据库迁移中创建这两张表以及[任务批处理](#job-batches)相关的数据表，该迁移文件中仅包含 `queue::tables!` 宏：

```rust
// database/migrations/0001_01_01_000002_create_jobs_table.rs
laravel::queue::tables!();
```

在分发任务之前，请先运行数据库迁移：

```shell
laravel migrate
```

如果你自定义了 `DB_QUEUE_TABLE` 或 `DB_QUEUE_FAILED_TABLE`，请将该宏替换为它所对应的实际迁移代码，并相应修改数据表名称：

```rust
// database/migrations/0001_01_01_000002_create_jobs_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("jobs", |table| {
            table.id();
            table.string("queue").index();
            table.long_text("payload");
            table.integer("attempts").default(0);
            table.timestamp("reserved_at").nullable();
            table.timestamp("available_at");
            table.timestamp("created_at");
        })
        .await?;

    tx.schema()
        .create("failed_jobs", |table| {
            table.id();
            table.string("job_id").length(36).unique();
            table.string("connection");
            table.string("queue");
            table.long_text("payload");
            table.long_text("error");
            table.timestamp("failed_at");

            table.index(["connection", "queue", "failed_at"]);
        })
        .await?;

    tx.schema()
        .create("job_batches", |table| {
            table.string("id").length(36).primary();
            table.string("name").nullable();
            table.integer("total_jobs");
            table.integer("pending_jobs");
            table.integer("failed_jobs");
            table.long_text("options");
            table.timestamp("created_at");
            table.timestamp("cancelled_at").nullable();
            table.timestamp("finished_at").nullable();
        })
        .await?;

    tx.schema()
        .create("job_batch_jobs", |table| {
            table.string("batch_id").length(36);
            table.string("job_id").length(36);
            table.string("status").length(16);

            table.primary(["batch_id", "job_id"]);
        })
        .await
}
```

无论你使用哪种队列驱动，永久失败的任务都会被写入 `failed_jobs` 表；但在 [Laravel Cloud](#laravel-cloud) 上除外，其托管队列会将失败的任务存储在 Laravel Cloud 仪表板中，以便你在那里检查、重试或删除它们。如果你更希望直接丢弃失败的任务而不是保存它们，可以在[队列配置](#defining-your-own-connections)中将 `queue.failed` 设置为 `FailedJobs::Discard`：

```rust
use laravel::config::queue::FailedJobs;

queue.failed = FailedJobs::Discard;
```

<a id="redis" name="redis"></a>
### Redis

要将队列任务存储在 Redis 中，请在 `Cargo.toml` 中启用 Laravel 的 `redis` feature，配置好 [Redis 连接](/rust/docs/0.x/redis)，并设置 `QUEUE_CONNECTION=redis`：

```toml
laravel-rust = { version = "0.1", features = ["database-postgres", "redis"] }
```

请将队列任务存储在与[缓存](/rust/docs/0.x/cache)不同的 Redis 数据库中，因为清空缓存会清除该数据库中的所有键。默认情况下，`default` Redis 连接使用数据库 0，而 `cache` 连接使用数据库 1。如果你的 `REDIS_URL` 指定了数据库编号，两个连接就会共用该数据库，因此你应当为队列配置一个专用的 Redis 连接。由于 Laravel 不会为队列键添加前缀，不同的应用应当各自使用独立的 Redis 服务器。

<a id="blocking" name="blocking"></a>
#### 阻塞等待

默认情况下，空闲的工作进程在轮询新任务前会休眠 `--sleep` 秒。配置 `block_for` 后，工作进程会在 Redis 上阻塞等待最多该时长，并在有任务被推入的瞬间立即认领处理。请在[队列配置](#defining-your-own-connections)中配置 `block_for`：

```rust
use laravel::config::queue::RedisQueue;

queue.add_connection("redis", RedisQueue::from_env(env).block_for(5.seconds()));
```

Redis Cluster 不支持 `block_for`。

<a id="amazon-sqs" name="amazon-sqs"></a>
### Amazon SQS

要使用 [Amazon SQS](https://aws.amazon.com/sqs/) 作为队列，请在 `Cargo.toml` 中启用 Laravel 的 `sqs` feature，并设置 `QUEUE_CONNECTION=sqs`：

```toml
laravel-rust = { version = "0.1", features = ["database-postgres", "sqs"] }
```

你可以使用以下环境变量配置 `sqs` 连接：

| 环境变量 | 描述 | 默认值 |
| --- | --- | --- |
| `AWS_DEFAULT_REGION` | AWS 区域 | 由 AWS SDK 解析的区域，例如 `AWS_REGION` |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` | AWS 凭证 | 由 AWS SDK 解析的凭证，例如容器的 IAM 角色 |
| `SQS_PREFIX` | 队列的基础 URL，例如 `https://sqs.us-east-1.amazonaws.com/123456789012` | 按名称查找每个队列的 URL |
| `SQS_SUFFIX` | 追加到每个队列名称后的后缀，例如 `-production` | 无 |
| `SQS_QUEUE` | 该连接的默认队列 | `default` |
| `AWS_ENDPOINT_URL_SQS` | 自定义 SQS 端点，例如本地模拟器 | 该区域对应的 AWS 端点 |
| `SQS_OVERFLOW_ENABLED`, `SQS_OVERFLOW_STORE` | 将超出 SQS 大小限制的载荷存储到缓存存储中 | 关闭，使用默认缓存存储 |

每个队列名称都直接映射到一个 SQS 队列。按照上述前缀和后缀配置，`emails` 队列将被解析为 `https://sqs.us-east-1.amazonaws.com/123456789012/emails-production`。由于 Laravel 不会自动创建 SQS 队列，请先在 AWS 中创建好这些队列。为了启用长轮询、使空闲的工作进程能够高效地等待新任务，请在 AWS 中将每个队列的接收消息等待时间（receive message wait time）配置为最长 20 秒。

你可以分发延迟时间超过 SQS 15 分钟限制的任务；Laravel 会暂存这些任务直到它们到期。由于来自 SQS 的失败任务会写入 [`failed_jobs` 表](#the-jobs-table)，因此除非你选择丢弃失败任务，否则 `sqs` 驱动需要启用数据库 feature。

<a id="fifo-queues" name="fifo-queues"></a>
#### FIFO 队列

任何以 `.fifo` 结尾的队列名称都会被视为 SQS FIFO 队列，并按分发顺序逐一处理每个消息组中的任务。如果设置了 `SQS_SUFFIX`，Laravel 会将其插入到 `.fifo` 之前，因此 `orders.fifo` 会变为 `orders-production.fifo`。使用 `on_group` 指定消息组；未指定消息组而分发的任务将共用同一个组：

```rust
use laravel::prelude::*;

pub async fn ship(Params(order_id): Params<i64>) -> laravel::Result<Redirect> {
    let order = Order::find_or_fail(order_id).await?;

    ShipOrder { order_id }
        .dispatch()
        .on_queue("orders.fifo")
        .on_group(format!("customer-{}", order.customer_id))
        .await?;

    Ok(Redirect::back())
}
```

如果某个任务的去重 ID 与过去五分钟内分发的另一任务的去重 ID 相同，SQS FIFO 队列会将其丢弃。默认情况下，Laravel 会为每次分发生成一个唯一 ID，因此重复分发的任务会各自独立执行。如果你希望对任务进行去重，请传入自定义的 `deduplication_id`：

```rust
ShipOrder { order_id }
    .dispatch()
    .on_queue("orders.fifo")
    .deduplication_id(format!("ship-order-{order_id}"))
    .await?;
```

SQS FIFO 队列不支持单条消息级别的延迟，因此请将延迟任务分发到标准队列中。
<a id="large-payloads" name="large-payloads"></a>
#### 大型负载

SQS 消息大小限制为 1 MiB，派发更大的任务会返回错误。要支持更大的负载，请设置 `SQS_OVERFLOW_ENABLED=true`。启用后，超大负载将存储在你的[缓存](/rust/docs/0.x/cache)存储中，而 SQS 消息仅携带缓存键。设置 `SQS_OVERFLOW_STORE` 可指定特定的存储，省略该配置则使用默认存储。请确保使用诸如 `database` 或 `redis` 等共享缓存存储，以便所有工作进程都能读取该负载。

<a id="laravel-cloud" name="laravel-cloud"></a>
### Laravel Cloud

在 [Laravel Cloud](https://cloud.laravel.com) 上，托管队列提供全托管、自动扩缩容的队列基础设施，无需任何 AWS 配置。由于托管队列会自动扩缩容以吸收突发的任务洪峰，你无需自行配置 SQS 队列、管理 IAM 凭证或规划队列服务器规格。启用托管队列的应用会自动获得一个预配置的 `cloud` 连接；开启 `sqs` 特性并设置 `QUEUE_CONNECTION=cloud` 即可将其用作默认连接。

托管队列底层基于 SQS，因此支持 [`sqs` 驱动](#amazon-sqs)的所有特性，包括 [FIFO 队列](#fifo-queues)和[大型负载](#large-payloads)。你可以在 Laravel Cloud 的队列设置中开启负载溢出，或通过 `CLOUD_QUEUE_OVERFLOW_ENABLED` 和 `CLOUD_QUEUE_OVERFLOW_STORE` 进行配置。Laravel Cloud 仪表盘会跟踪每个任务的执行进度，并将永久失败的任务直接保存在平台中，而不是写入你的 `failed_jobs` 表，从而让你可以直接在仪表盘中查看、重试或删除失败的任务。

<a id="defining-your-own-connections" name="defining-your-own-connections"></a>
### 定义自定义连接

当你需要额外的连接时（例如，一个将任务存储在 `reporting` 数据库连接的 `report_jobs` 表中的 `reports` 连接），可以创建 `src/config/queue.rs` [配置文件](/rust/docs/0.x/configuration#config-files)。从 `Queue::from_env` 开始以继承默认连接，并添加你自己的连接。多个连接可以使用不同配置共享同一个驱动：

```rust
// src/config/queue.rs
use laravel::config::queue::{DatabaseQueue, Queue};
use laravel::config::{self, Env};

#[config::section]
fn queue(env: &Env) -> Queue {
    let mut queue = Queue::from_env(env);

    queue.add_connection(
        "reports",
        DatabaseQueue::new()
            .connection("reporting")
            .table("report_jobs")
            .queue("reports"),
    );

    queue
}
```

然后将该文件添加到 `src/config/mod.rs`：

```rust
mod queue;
```

随后，你就可以按名称向该连接派发任务，正如[连接、队列与延迟](#connections-queues-and-delays)中所示。

<a id="creating-jobs" name="creating-jobs"></a>
## 创建任务

任务是一个派生了 `Queueable` 的结构体，并配有一个包含其 `handle` 方法的 `#[job]` impl。你可以将任务放在任意模块中，例如 `src/jobs/`；Laravel 会自动发现它们，因此无需手动注册。

例如，假设有一个播客发布应用，它会在发布前处理每一集上传的节目。下面这个任务接收播客的 ID，并在运行时加载 `Podcast` 模型：

```rust
// src/jobs/process_podcast.rs
use laravel::queue::{Queueable, job};

use crate::models::Podcast;

#[derive(Queueable)]
pub struct ProcessPodcast {
    pub podcast_id: i64,
}

#[job]
impl ProcessPodcast {
    async fn handle(self) -> laravel::Result<()> {
        let podcast = Podcast::find_or_fail(self.podcast_id).await?;

        // Process the uploaded podcast...

        Ok(())
    }
}
```

由于队列任务在工作进程执行之前都会保持序列化状态，因此任务中应当只携带普通数据或[模型](#models-in-jobs)，而不应包含数据库连接或打开的文件句柄。

`handle` 会消费 `self` 并返回 `()` 或 `laravel::Result<()>`。除了 `self` 之外，它还可以按任意顺序通过 `Inject<T>` 接收[服务](/rust/docs/0.x/container)、通过 `Section<T>` 接收[配置区块](/rust/docs/0.x/configuration#your-own-config-sections)，以及接收当前的 [`&Attempt`](#inside-a-job)：

```rust
use laravel::container::Inject;
use laravel::queue::job;

use crate::models::Podcast;
use crate::services::AudioProcessor;

#[job]
impl ProcessPodcast {
    async fn handle(self, processor: Inject<AudioProcessor>) -> laravel::Result<()> {
        let podcast = Podcast::find_or_fail(self.podcast_id).await?;

        processor.process(&podcast).await?;

        Ok(())
    }
}
```

每个任务都在全新的[应用上下文（Context）](/rust/docs/0.x/context)中执行，因此诸如 `config`、`resolve`、URL 生成以及 `once` 等辅助函数都可以正常工作，不过此时没有 HTTP 请求或会话。Laravel 会将派发时存在的任何[上下文值](/rust/docs/0.x/context#adding-to-the-context)（例如当前活跃的租户）传播到任务的执行上下文中。

<a id="models-in-jobs" name="models-in-jobs"></a>
### 任务中的模型

任务无需存储 ID 并由你自己加载记录，而是可以直接将模型作为字段存储。派发时，Laravel 只会序列化每个模型的主键。在 `handle` 运行之前，工作进程会从数据库中重新加载该模型，从而确保你的任务始终使用最新的数据：

```rust
// src/jobs/process_podcast.rs
use laravel::queue::{Queueable, job};

use crate::models::Podcast;

#[derive(Queueable)]
pub struct ProcessPodcast {
    pub podcast: Podcast,
}

#[job]
impl ProcessPodcast {
    async fn handle(self) -> laravel::Result<()> {
        // Process self.podcast...

        Ok(())
    }
}
```

派发时直接传入模型即可，例如 `ProcessPodcast { podcast }.dispatch().await?`。`Option<Podcast>` 和 `Vec<Podcast>` 字段同样只存储主键，并在任务运行时重新加载模型。关联关系不会被序列化，因此请在 `handle` 中加载所需的关联关系，例如 `self.podcast.load(Podcast::episodes).await?`。

如果在任务运行时模型对应的数据库行已不存在，工作进程会直接删除该任务而不执行它。例如，作者已经删除了某个播客，就没有必要再去处理它，而且重试任务也不可能让记录恢复。工作进程会以 `info` 级别记录每一个以此方式删除的任务，指明缺失的模型及其键值，同时该任务的 [`JobProcessed`](#events) 事件会报告 `MissingModels` 结果。对于 `Vec<Podcast>` 字段，工作进程会剔除已删除的记录，并使用剩余的模型运行任务。

当被删除的任务属于某个[任务链](#job-chains)时，链中剩余的任务不会运行，由于没有任何任务失败，[任务链的 `catch` 回调](#chain-failures)也不会被调用。在[任务批处理](#job-batches)中，该任务及其所属任务链的剩余部分会被计为已跳过，因此批处理仍然可以完成并运行其 `then` 回调。

如果记录被删除意味着出现了异常（例如发票绝不应消失的支付任务，或者必须在 `catch` 中撤销先前步骤的任务链），请添加 `fail_when_missing_models`，使任务改以 `MissingModels` 错误永久失败：

```rust
#[job(fail_when_missing_models)]
impl ChargeInvoice {
    // ...
}
```

即使使用了 `fail_when_missing_models`，失败任务的 `failed` 钩子也不会运行，因为工作进程无法加载任务的模型以传递给它。

<a id="job-names" name="job-names"></a>
### 任务名称

Laravel 会在队列负载中记录每个任务的名称，并在工作进程执行时通过该名称解析任务类型。默认情况下，该名称是类型的模块路径，例如 `app::jobs::ProcessPodcast`。如果你重命名或移动了该结构体，已经在队列中等待的任务将无法解析。为了在重构期间保持任务标识符的稳定性，请为其指定一个显式名称：

```rust
#[job(name = "podcasts.process")]
impl ProcessPodcast {
    // ...
}
```

已经在队列中的任务会保留其序列化时的字段。添加新字段时，请使用 `#[serde(default)]` 进行标注，以确保之前入队的任务仍能反序列化。重命名字段时，请使用 `#[serde(alias = "...")]` 保留旧名称：

```rust
#[derive(Queueable)]
pub struct TranscribeEpisode {
    #[serde(alias = "podcast_id")]
    pub episode_id: i64,
    #[serde(default)]
    pub include_timestamps: bool,
}
```

如果你向任务结构体中添加新的模型字段，在使用 `#[serde(default)]` 时请将其包装在 `Option` 或 `Vec` 中，因为模型本身没有默认值。

<a id="dispatching-jobs" name="dispatching-jobs"></a>
## 派发任务

定义好任务后，通过调用由 `#[job]` 生成的 `dispatch` 方法并对其 `await` 即可派发任务。默认情况下，`await` 会将任务推送到你的默认队列连接。下面这个处理器会创建一个播客并将其加入队列进行后台处理：

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::jobs::ProcessPodcast;

#[laravel::input]
#[validate(anyone)]
pub struct NewPodcast {
    #[validate(required, max_length(255))]
    title: String,
}

pub async fn store(Valid(form): Valid<NewPodcast>) -> laravel::Result<Redirect> {
    let podcast = create!(Podcast { title: &form.title }).await?;

    ProcessPodcast { podcast }.dispatch().await?;

    Ok(Redirect::to("/podcasts"))
}
```

对 `dispatch` 执行 `await` 会返回该任务的 `JobId`，它与 `attempt.id()` 及[失败任务](#failed-jobs)命令公开的 ID 一致。你可以从路由处理器、控制台命令、计划任务、事件监听器或其他任务中派发任务。

<a id="connections-queues-and-delays" name="connections-queues-and-delays"></a>
### 连接、队列与延迟

在对派发操作执行 `await` 之前，你可以指定连接、选择队列，或延迟任务的可用时间：

```rust
ProcessPodcast { podcast }
    .dispatch()
    .on_connection("redis")
    .on_queue("podcasts")
    .delay(10.minutes())
    .await?;
```

`delay` 接受时间跨度（duration span）、`Timestamp` 或 `ZonedDateTime`。`sync` 连接会忽略延迟并立即运行任务。

要默认将某任务的所有派发都路由到特定队列，可以在任务本身设置 [`queue` 选项](#job-options)，例如 `#[job(queue = "podcasts")]`。在派发时调用 `on_queue` 会覆盖该默认设置。

<a id="database-transactions" name="database-transactions"></a>
### 数据库事务

当你在[数据库事务](/rust/docs/0.x/database#transactions)中派发任务时，Laravel 会等到事务提交后再将任务推送到队列；如果事务回滚，则会丢弃该任务。这确保了工作进程永远不会在数据库记录可见之前尝试处理任务：

```rust
use laravel::db;
use laravel::model::create;

db::transaction(async |_tx| {
    let podcast = create!(Podcast { title: &form.title }).await?;

    ProcessPodcast { podcast }.dispatch().await?;

    Ok(())
})
.await?;
```

在事务内部，`dispatch` 会立即返回 `JobId`，并在事务提交后推送任务。如果提交后推送到队列失败，`db::transaction` 会返回该错误，而数据库更改仍保持已提交状态，正如[业务逻辑中的提交后工作](/rust/docs/0.x/database#after-commit-work-from-business-logic)所述。在这种情况下，应当重试派发任务，而不是重新运行整个事务。

在事务内派发的[事件](/rust/docs/0.x/events#database-transactions)同样会等到事务提交后才运行。

<a id="synchronous-dispatching" name="synchronous-dispatching"></a>
### 同步派发

如果你想在当前进程中立即执行任务，而不是将其推送到队列，请调用 `dispatch_sync`：

```rust
ProcessPodcast { podcast }.dispatch_sync().await?;
```

任务会走完其正常的生命周期，且 `dispatch_sync` 会返回 `handle` 产生的任何错误。与 `dispatch` 不同的是，即使在尚未提交的数据库事务内部，它也会立即执行，因此该任务可以看到该事务中尚未提交的写入。

<a id="dispatching-jobs-in-bulk" name="dispatching-jobs-in-bulk"></a>
### 批量派发任务

要一次性将多个任务入队，请将它们传给 `queue::bulk`。Laravel 会用尽可能少的后端请求将它们发送出去，而不是逐个推送每个任务：

```rust
use laravel::queue;

let subscriber_ids = Subscriber::query()
    .filter(Subscriber::podcast_id.eq(podcast.id))
    .pluck(Subscriber::id)
    .await?;

let jobs = subscriber_ids.into_iter().map(|subscriber_id| NotifySubscriber {
    podcast_id: podcast.id,
    subscriber_id,
});

queue::bulk(jobs).on_queue("notifications").await?;
```

`queue::bulk` 接受单个任务、同类型任务的迭代器或不同类型任务的元组，并按顺序返回它们的 `JobId`。如果推送过程中途失败，这批任务中较早的任务可能已经入队。当你需要一起追踪一组任务或在它们完成后运行回调时，请改用[任务批处理](#job-batches)。

<a id="debounced-jobs" name="debounced-jobs"></a>
### 防抖任务

当某个任务可能在短时间内被连续重复派发时，你可能只希望执行最后一次派发。例如，如果一篇文章在几秒内被编辑了三次，它的搜索索引只需要更新一次。你可以在 `#[job]` 上配置 `debounce_for`，并实现 `debounce_id` 来对应该相互取代的派发进行分组：

```rust
use laravel::prelude::*;
use laravel::queue::{Queueable, job};

#[derive(Queueable)]
pub struct UpdateSearchIndex {
    pub post_id: i64,
}

#[job(debounce_for = 30.seconds())]
impl UpdateSearchIndex {
    fn debounce_id(&self) -> i64 {
        self.post_id
    }

    async fn handle(self) -> laravel::Result<()> {
        // Update the post's search index...

        Ok(())
    }
}
```

每次派发都会先等待 30 秒，然后才具备运行资格。轮到它执行时，如果同一篇文章仍有更新的派发在等待中，工作进程就会将其丢弃。`debounce_id` 可以返回任何实现了 `Display` 的类型；如果省略该方法，则该任务类型的每一次派发都会取代之前的派发。

如果编辑持续不断到来，每次派发都会无限期地重置时间窗口。要限制总延迟上限，请设置 `max_wait`。一旦最早的待处理派发达到该时长，下一次派发就会立即运行：

```rust
#[job(debounce_for = 30.seconds(), max_wait = 2.minutes())]
```

Laravel 会在你的默认[缓存](/rust/docs/0.x/cache)存储中跟踪防抖状态，因此请确保使用诸如 `database` 或 `redis` 等共享存储。由于 `sync` 连接会立即执行任务，因此它不会对派发进行防抖处理。
<a id="job-options" name="job-options"></a>
## 重试与超时

默认情况下，返回错误或发生 panic 的任务只会尝试执行一次，不会重试。你可以在 `#[job]` 上配置重试次数、退避延迟和执行超时时间：

```rust
use laravel::prelude::*;
use laravel::queue::job;

#[job(
    queue = "podcasts",
    tries = 3,
    backoff = [10.seconds(), 1.minutes()],
    timeout = 2.minutes(),
)]
impl ProcessPodcast {
    // ...
}
```

使用这些选项后，失败的任务会在第二次尝试前等待 10 秒，在第三次尝试前等待 1 分钟，然后再永久失败。当 `backoff` 是一个列表时，每一项会设置对应重试前的等待时间，而最后一项的时长会重复用于后续的所有重试。

| 选项 | 描述 | 默认值 |
| --- | --- | --- |
| `queue = "podcasts"` | 派发时未指定 `on_queue` 时的默认队列 | 连接的默认队列 |
| `tries = 3` | 最大尝试次数，包含重新放回队列（release）的次数 | `1` |
| `backoff = 30.seconds()` | 重试前的等待时间，或类似 `[10.seconds(), 1.minutes()]` 的列表 | 无延迟 |
| `timeout = 2.minutes()` | 单次尝试的最大持续时间 | 60 秒 |
| `retry_for = 1.hours()` | 派发后允许任务重试的时间窗口，用于替代 `tries` | 无限制 |
| `max_errors = 3` | 在[停止重试](#limiting-errors)前的最大失败尝试次数 | 由 `tries` 控制 |
| `debounce_for`, `max_wait` | [防抖任务](#debounced-jobs)的去重时间窗口 | 不防抖 |
| `name = "podcasts.process"` | 存储在队列载荷中的稳定[任务名称](#job-names) | 类型的路径 |
| `fail_when_missing_models` | 当[缺少模型记录](#models-in-jobs)时使任务失败 | 删除任务 |

任务选项附加在任务类型上，因此一旦部署了新代码，对选项的更新也会应用于已经位于队列中的任务。

当任务超过其 `timeout` 时，工作进程会在其下一个 `.await` 点将其取消，并以 `JobTimedOut` 错误使该次尝试失败。由于 Rust 的 future 只能在 `.await` 点被取消，请将 CPU 密集型或阻塞工作移至 [`task::spawn_blocking`](/rust/docs/0.x/tasks#blocking-work) 中执行。

当某次尝试失败且任务将会重试时，工作进程会以警告级别记录该错误。一旦任务永久失败，工作进程会将其记录在[失败任务表](#failed-jobs)中，调用其 [`failed` 钩子](#handling-failures)，并通过你的[错误处理器](/rust/docs/0.x/errors#reporting-errors)报告该错误。如果设置了 `retry_for` 的任务在下次尝试之前其时间窗口就已结束，它将立即永久失败，并且该失败任务会保留那次尝试的错误。

<a id="limiting-errors" name="limiting-errors"></a>
### 限制错误次数

会反复[将自身重新放回队列](#releasing-deleting-and-failing)的任务（例如正在等待外部限流的任务）可能需要很多次尝试，但在发生意外错误时仍需要快速失败。将 `retry_for` 与 `max_errors` 搭配使用，这样任务就可以在时间窗口内不断重新放回队列，同时在达到指定错误次数后永久失败：

```rust
#[job(retry_for = 1.hours(), max_errors = 3)]
impl SyncContacts {
    // ...
}
```

工作进程会在你的默认[缓存](/rust/docs/0.x/cache)存储中跟踪错误计数，因此请使用诸如 `database` 或 `redis` 之类的共享存储。

<a id="inside-a-job" name="inside-a-job"></a>
## 任务内部

任务的 `handle` 方法可以接收一个 `&Attempt` 来检查当前执行情况。`number()` 返回从 1 开始的尝试次数，而 `id()` 返回任务的 `JobId`：

```rust
use laravel::queue::{Attempt, job};

#[job(tries = 3)]
impl ProcessPodcast {
    async fn handle(self, attempt: &Attempt) -> laravel::Result<()> {
        tracing::info!(id = %attempt.id(), run = attempt.number(), "processing podcast");

        // ...

        Ok(())
    }
}
```

你还可以使用 `name()`、`connection()` 和 `queue()` 来检查当前任务的元数据。

<a id="releasing-deleting-and-failing" name="releasing-deleting-and-failing"></a>
### 重新放回队列、删除和标记失败

`Attempt` 还允许任务控制自身的生命周期。例如，如果其播客已被归档，此任务会删除自身；如果音频上传仍在进行中，则会将其自身重新放回队列：

```rust
use laravel::prelude::*;
use laravel::queue::{Attempt, job};

#[job(retry_for = 1.hours())]
impl ProcessPodcast {
    async fn handle(self, attempt: &Attempt) -> laravel::Result<()> {
        if self.podcast.archived {
            attempt.delete();
            return Ok(());
        }

        if !self.podcast.uploaded {
            attempt.release(30.seconds());
            return Ok(());
        }

        // Process the uploaded podcast...

        Ok(())
    }
}
```

- `release(delay)` 会将任务推回其队列，并在给定的延迟后再次运行。重新放回队列的次数会计入 `tries`，因此频繁重新放回队列的任务应改用 `retry_for`，如[限制错误次数](#limiting-errors)所示。
- `delete()` 会将任务从队列中移除，而不再重试。
- `fail(error)` 会使任务永久失败，不再进行后续重试。

这些指令在 `handle` 返回 `Ok(())` 时生效。如果 `handle` 返回错误，即使你调用了 `release`，该次尝试仍会失败。唯一的例外是[限流](/rust/docs/0.x/rate-limiting#outside-a-request)错误：返回 `TooManyAttempts` 会自动将任务重新放回队列，直到限流允许其运行为止。

<a id="handling-failures" name="handling-failures"></a>
### 处理失败

当任务永久失败时，你可能希望通知用户或清理部分已完成的工作。在 `handle` 旁边添加一个异步的 `failed` 方法，该方法接收 `&laravel::Error` 以及 `handle` 所接收的任何相同注入参数：

```rust
use laravel::model::update;
use laravel::queue::job;

#[job(tries = 3)]
impl ProcessPodcast {
    async fn handle(self) -> laravel::Result<()> {
        // Process the uploaded podcast...

        Ok(())
    }

    async fn failed(self, error: &laravel::Error) -> laravel::Result<()> {
        let mut podcast = self.podcast;

        update!(podcast { failure: Some(error.to_string()) }).await?;

        Ok(())
    }
}
```

`failed` 会接收一个从已存储载荷反序列化而来的全新实例，其中的所有模型字段都会被重新加载，因此在 `handle` 期间在内存中进行的变更不会被带入。

<a id="job-middleware" name="job-middleware"></a>
## 任务中间件

当多个任务共享相同的守卫或限流逻辑时（例如遵守邮件服务商的发送限制或跳过未验证的用户），可以将其提取到任务中间件中，而不必在每个 `handle` 方法中重复编写。要防止任务与自身重叠执行，请围绕[缓存锁](/rust/docs/0.x/cache#atomic-locks)构建中间件。

<a id="defining-middleware" name="defining-middleware"></a>
### 定义中间件

任务中间件是使用来自 `laravel::queue` 的 `#[middleware]` 注解标记的异步函数。它接收代表管道其余部分的 `next`，并返回 `laravel::Result<()>`。例如，以下中间件会在所有工作进程之间将邮件任务[限流](/rust/docs/0.x/rate-limiting#outside-a-request)为每秒 14 次，并将超出限制的任务重新放回队列，直到有可用容量为止：

```rust
use laravel::queue::{Next, middleware};
use laravel::rate_limit::{self, Limit};

#[middleware]
pub async fn mail_rate_limit(next: Next) -> laravel::Result<()> {
    rate_limit::attempt("mail", Limit::per_second(14)).await??;

    next.run().await
}
```

`next.run()` 会执行管道的其余部分并返回其结果，从而允许你的任务中间件在 `handle` 之前和之后运行代码，或者完全跳过它。在 `next` 之前，中间件函数可以接收 `handle` 所接收的任何注入参数，包括用于将任务重新放回队列、删除任务或使任务失败的 `&Attempt`。

要将数据（例如用户 ID）从任务传递到中间件函数中，请在 `next` 之后声明这些参数。`next` 之前的参数由 Laravel 注入，而 `next` 之后的参数则成为你在[将中间件分配给任务](#assigning-middleware-to-jobs)时传递的实参，例如 `skip_unverified_users(self.user_id)`。例如，当用户尚未验证其电子邮箱地址时，此中间件会删除该任务：

```rust
use laravel::queue::{Attempt, Next, middleware};

use crate::models::User;

#[middleware]
pub async fn skip_unverified_users(
    attempt: &Attempt,
    next: Next,
    user_id: i64,
) -> laravel::Result<()> {
    let verified = User::find(user_id)
        .await?
        .is_some_and(|user| user.email_verified_at.is_some());

    if !verified {
        attempt.delete();
        return Ok(());
    }

    next.run().await
}
```

中间件还可以拦截任务返回的错误。例如，当 `handle` 失败时，此中间件会将任务重新放回队列，而不是让该次尝试失败：

```rust
#[middleware]
pub async fn release_on_error(attempt: &Attempt, next: Next) -> laravel::Result<()> {
    if let Err(error) = next.run().await {
        tracing::warn!(%error, "releasing the job after an error");
        attempt.release(1.minutes());
    }

    Ok(())
}
```

<a id="assigning-middleware-to-jobs" name="assigning-middleware-to-jobs"></a>
### 将中间件分配给任务

要将中间件附加到任务，请在其 `#[job]` 的 impl 中添加一个 `middleware` 方法，该方法接收 `&self` 并返回单个中间件或由中间件组成的元组。按顺序传入任何特定于任务的参数：

```rust
use laravel::queue::{IntoMiddleware, job};

#[job(retry_for = 1.hours())]
impl SendNewsletter {
    fn middleware(&self) -> impl IntoMiddleware {
        (skip_unverified_users(self.user_id), mail_rate_limit)
    }

    async fn handle(self) -> laravel::Result<()> {
        // Send the newsletter...

        Ok(())
    }
}
```

任务中间件会按列出的顺序执行，因此此处 `skip_unverified_users` 会最先运行，包裹着 `mail_rate_limit`，而后者又包裹着 `handle`。

要仅在满足特定条件时应用中间件，请将其包装在 `Option` 中；Laravel 会跳过所有 `None` 项：

```rust
fn middleware(&self) -> impl IntoMiddleware {
    (
        skip_unverified_users(self.user_id),
        self.retry_errors.then_some(release_on_error),
    )
}
```

要在多个任务之间共享一组中间件，可以从辅助函数返回一个 `MiddlewareGroup`，并在每个任务的 `middleware` 方法中返回它：

```rust
use laravel::queue::{IntoMiddleware, MiddlewareGroup, job};

pub fn mail() -> MiddlewareGroup {
    MiddlewareGroup::new().with(mail_rate_limit).with(release_on_error)
}

#[job]
impl SendNewsletter {
    fn middleware(&self) -> impl IntoMiddleware {
        mail()
    }

    async fn handle(self) -> laravel::Result<()> {
        // Send the newsletter...

        Ok(())
    }
}
```

任务的 [`timeout`](#job-options) 会同时作用于其中间件和 `handle` 方法。中间件会在任务执行的任何位置运行，包括在 `sync` 连接上以及在[测试尝试](#testing-a-job)中。

<a id="job-chains" name="job-chains"></a>
## 任务链

任务链允许你指定一系列按顺序依次运行的任务。每个任务仅在前一个任务成功后才会被派发；如果其中任何任务失败，链中剩余的任务将不会运行。将任务作为元组传递给 `queue::chain` 并对其执行 await：

```rust
use laravel::prelude::*;
use laravel::queue;

use crate::models::Podcast;

pub async fn publish(podcast: Podcast) -> laravel::Result<Redirect> {
    queue::chain((
        ProcessPodcast { podcast: podcast.clone() },
        OptimizePodcast { podcast_id: podcast.id },
        ReleasePodcast { podcast_id: podcast.id },
    ))
    .await?;

    Ok(Redirect::back())
}
```

`queue::chain` 也接受单个任务或相同类型任务的迭代器；在动态构建任务链时，你还可以使用 `then` 追加更多任务：

```rust
let mut chain = queue::chain(ProcessPodcast { podcast: podcast.clone() });

if !podcast.transcribed {
    chain = chain.then(TranscribePodcast { podcast_id: podcast.id });
}

chain.then(ReleasePodcast { podcast_id: podcast.id }).await?;
```

每个任务都会保留其配置的[选项](#job-options)，因此它会在任务链继续之前按自身配置进行重试。将[自身重新放回队列](#releasing-deleting-and-failing)的任务会暂停任务链直到它成功为止，而删除自身的任务则会让任务链继续执行。因[模型记录已不存在](#models-in-jobs)而被删除的任务会直接结束任务链，不再运行后续任务。

默认情况下，链中的每个任务都会使用各自所属的连接和队列。要将链中的所有任务都发送到同一个连接或队列，请调用 `on_connection` 和 `on_queue`。调用 `delay` 会延迟链中的第一个任务：

```rust
queue::chain((
    ProcessPodcast { podcast: podcast.clone() },
    OptimizePodcast { podcast_id: podcast.id },
))
.on_connection("redis")
.on_queue("podcasts")
.await?;
```

> [!NOTE]
> 请将任务链中的每个任务都设计为幂等的。如果某个任务执行成功，但工作进程未能将链中的下一个任务入队，工作进程将会重试这个已完成的任务。

<a id="adding-jobs-to-the-chain" name="adding-jobs-to-the-chain"></a>
### 向任务链添加任务

正在运行的任务可以通过 [`&Attempt`](#inside-a-job) 向其当前的活动任务链添加更多任务。`prepend_to_chain` 会插入一个或多个紧接着立即运行的任务，而 `append_to_chain` 则会将它们添加到任务链的末尾：

```rust
use laravel::queue::{Attempt, job};

#[job]
impl ProcessPodcast {
    async fn handle(self, attempt: &Attempt) -> laravel::Result<()> {
        // ...

        // Run next...
        attempt.prepend_to_chain(TranscribePodcast { podcast_id: self.podcast.id });

        // Run at the end of the chain...
        attempt.append_to_chain((
            NotifyHosts { podcast_id: self.podcast.id },
            UpdatePodcastFeed { podcast_id: self.podcast.id },
        ));

        Ok(())
    }
}
```

这两个方法都接受单个任务、不同类型任务组成的元组，或相同类型任务的迭代器。当你向 `prepend_to_chain` 传入多个任务时，它们会按列出的顺序在链中剩余任务之前运行。只有当当前任务执行成功或删除自身时，添加的任务才会被入队。如果当前任务原本不属于任何任务链，添加任务将会启动一条新的任务链。

<a id="chain-failures" name="chain-failures"></a>
### 任务链失败

当任务链中的某个任务永久失败时，剩余的任务将不会运行。要对任务链失败做出响应，请使用 `catch` 注册一个回调：

```rust
queue::chain((
    ProcessPodcast { podcast: podcast.clone() },
    OptimizePodcast { podcast_id: podcast.id },
))
.catch(PodcastFailed { podcast_id: podcast.id })
.await?;
```

与任务类似，回调也是一个派生了 `Queueable` 的结构体，以便 Laravel 将其与任务链一起存储。使用 `#[callback]` 注解标记其 `impl`，并实现一个接收失败错误的异步 `catch` 方法：

```rust
use laravel::model::update;
use laravel::queue::{Queueable, callback};

use crate::models::Podcast;

#[derive(Queueable)]
pub struct PodcastFailed {
    pub podcast_id: i64,
}

#[callback]
impl PodcastFailed {
    async fn catch(self, error: &laravel::Error) -> laravel::Result<()> {
        let mut podcast = Podcast::find_or_fail(self.podcast_id).await?;

        update!(podcast { failure: Some(error.to_string()) }).await?;

        Ok(())
    }
}
```

工作进程会在运行失败任务的 [`failed` 钩子](#handling-failures)之前立即调用 `catch`。由于回调是内联运行的，而不是作为队列任务运行，因此它们不会被重试；它们返回的任何错误都会报告给你的错误处理器。如果回调的某条模型记录已被删除，工作进程会跳过该回调，除非你在其 `#[callback]` 属性中添加 `fail_when_missing_models` 以改报 `MissingModels` 错误。对于耗时较长或可重试的清理操作，请改为从回调中派发一个任务。

如果你之后[重试失败的任务](#failed-jobs)并且执行成功，任务链将会继续执行剩余的任务。
<a id="job-batches" name="job-batches"></a>
## 任务批处理

Laravel 的任务批处理功能允许你并行执行一组任务，并在整个批次完成后运行回调。例如，如果用户上传了一个包含 300 位联系人的 CSV 文件，你可以将导入任务拆分为三个各处理 100 行数据的任务，在工作进程中并发处理它们，并在这三个任务全部完成后将导入标记为完成。

将任务传递给 `queue::batch` 并对其进行 await。在这里，`ImportCsv` 是一个用于导入数据行切片的任务：

```rust
use laravel::prelude::*;
use laravel::queue;

pub async fn start(Params(import_id): Params<i64>) -> laravel::Result<Redirect> {
    let batch_id = queue::batch([
        ImportCsv { import_id, rows: 1..=100 },
        ImportCsv { import_id, rows: 101..=200 },
        ImportCsv { import_id, rows: 201..=300 },
    ])
    .name("Import CSV")
    .then(ImportFinished { import_id })
    .catch(ImportFinished { import_id })
    .await?;

    Ok(Redirect::to(format!("/imports/{import_id}/batches/{batch_id}")))
}
```

`queue::batch` 接收同一类型任务的迭代器，或不同类型任务的元组。对其进行 await 会分发所有任务并返回该批次的 `BatchId`，你可以使用它来[查看其进度](#inspecting-batches)。批次中的任务可能会以任意顺序完成。调用 `on_connection` 和 `on_queue` 可将批次中的每个任务路由到指定的连接和队列。

<a id="the-batches-tables" name="the-batches-tables"></a>
### 批处理数据表

Laravel 使用 `job_batches` 和 `job_batch_jobs` 这两张数据库表来跟踪批处理进度。应用的 `create_jobs_table` 数据库迁移会在创建 [jobs 表](#the-jobs-table)的同时创建这两张表，因此在分发第一个批次之前请先运行数据库迁移。

无论由哪个队列驱动来运行任务，批处理记录都会存储在你的默认数据库连接中。

<a id="batch-callbacks" name="batch-callbacks"></a>
### 批处理回调

你可以为批次生命周期中的三个节点注册[回调](#chain-failures)。工作进程会在你的回调上调用相应的方法：

| 方法 | 调用时机 | 可选参数 |
| --- | --- | --- |
| `then` | 批次中的所有任务均执行成功 | `&Batch` |
| `catch` | 批次中的第一个任务永久失败 | `&Batch` 和 `&laravel::Error` |
| `finally` | 所有任务均已结束，无论成功、失败还是被跳过 | `&Batch` |

例如，下面这个回调会将 `Import` 模型标记为已完成或记录失败原因：

```rust
use laravel::model::update;
use laravel::queue::{Queueable, callback};

use crate::models::Import;

#[derive(Queueable)]
pub struct ImportFinished {
    pub import_id: i64,
}

#[callback]
impl ImportFinished {
    async fn then(self) -> laravel::Result<()> {
        let mut import = Import::find_or_fail(self.import_id).await?;

        update!(import { completed: true }).await?;

        Ok(())
    }

    async fn catch(self, error: &laravel::Error) -> laravel::Result<()> {
        let mut import = Import::find_or_fail(self.import_id).await?;

        update!(import { failure: Some(error.to_string()) }).await?;

        Ok(())
    }
}
```

`&Batch` 参数反映了回调运行那一刻的批次状态。你可以多次调用 `then`、`catch` 和 `finally` 来注册更多回调。

对于单一用途的回调，你可以改用 `#[callback]` 注解一个异步函数。诸如 `import_id` 这样的所有权参数会随批次一起存储，而诸如 `&Batch` 这样的框架参数则会在运行时注入：

```rust
use laravel::queue::Batch;

#[callback]
async fn log_import(import_id: i64, batch: &Batch) {
    tracing::info!(
        import_id,
        jobs = batch.total_jobs(),
        failed = batch.failed_jobs(),
        "import finished",
    );
}

queue::batch(jobs).finally(log_import(import_id)).await?;
```

<a id="chains-and-batches" name="chains-and-batches"></a>
### 任务链与批处理

一个批次中可以包含[任务链](#job-chains)。每条任务链会按顺序执行其任务，同时与批次中的其他项并行运行：

```rust
queue::batch((
    queue::chain(ReleasePodcast { podcast_id: 1 })
        .then(SendReleaseNotification { podcast_id: 1 }),
    queue::chain(ReleasePodcast { podcast_id: 2 })
        .then(SendReleaseNotification { podcast_id: 2 }),
))
.then(ReleaseFinished)
.await?;
```

批次也可以作为任务链中的一个步骤。当批次中的所有任务都完成后，任务链才会继续向下推进：

```rust
queue::chain(FlushPodcastCache)
    .then(queue::batch([ReleasePodcast { podcast_id: 1 }, ReleasePodcast { podcast_id: 2 }]))
    .then(queue::batch([
        SendReleaseNotification { podcast_id: 1 },
        SendReleaseNotification { podcast_id: 2 },
    ]))
    .await?;
```

如果该批次被取消（例如其中某个任务失败），外部任务链也会随之停止。

<a id="adding-jobs-and-cancelling-batches" name="adding-jobs-and-cancelling-batches"></a>
### 添加任务与取消批次

批次内的任务可以通过 [`&Attempt`](#inside-a-job) 动态向其所属批次添加更多任务。对于大型导入操作，你的处理器只需分发一个启动任务在后台拆分文件，而不必在 HTTP 请求期间构建成千上万个任务：

```rust
use laravel::queue::{Attempt, Queueable, job};

#[derive(Queueable)]
pub struct SplitImport {
    pub import_id: i64,
}

#[job]
impl SplitImport {
    async fn handle(self, attempt: &Attempt) -> laravel::Result<()> {
        let import = Import::find_or_fail(self.import_id).await?;

        let jobs = (0..import.total_rows)
            .step_by(100)
            .map(|start| ImportCsv { import_id: import.id, rows: start + 1..=start + 100 });

        attempt.add_to_batch(jobs);

        Ok(())
    }
}
```

在所有新增任务也完成之前，批次将保持打开状态。要在任务内部取消批次，请调用 `attempt.cancel_batch()`；工作进程会跳过所有剩余的待处理任务，且该批次的 `then` 回调将不会运行。在任务外部，可使用 `queue::cancel_batch(batch_id).await?` 取消批次。

<a id="inspecting-batches" name="inspecting-batches"></a>
### 查看批次

使用 `queue::find_batch` 按 ID 查找批次并报告其进度。如果不存在匹配的批次，它将返回 `None`：

```rust
use laravel::prelude::*;
use laravel::queue::{self, Batch, BatchId};

pub async fn show(Params(batch_id): Params<BatchId>) -> laravel::Result<Json<Batch>> {
    let batch = queue::find_batch(batch_id).await?.or_abort(404)?;

    Ok(Json(batch))
}
```

`Batch` 实现了 `Serialize`，因此你可以直接将其作为 JSON 返回。它提供了表示 0 到 100 百分比的 `progress`，以及 `total_jobs`、`pending_jobs`、`failed_jobs`、`is_finished` 和 `is_cancelled`。

<a id="batch-failures" name="batch-failures"></a>
### 批处理失败

默认情况下，当批次中的任意任务永久失败时，Laravel 会取消该批次、调用其 `catch` 回调并跳过剩余任务。如果希望在部分任务失败的情况下仍继续处理其余任务，请调用 `allow_failures`：

```rust
queue::batch(jobs).allow_failures().catch(ImportFinished { import_id }).await?;
```

启用 `allow_failures` 后，`catch` 回调会在首次发生失败时运行，而 `then` 回调只会在所有失败任务都已重试并成功之后才会运行。你可以使用 `queue:retry-batch` 重试批次中所有失败的任务。未调用 `allow_failures` 的批次会在首次失败时即被取消，无法通过这种方式重试：

```shell
laravel queue:retry-batch 0199f3c2-5b8d-7f3e-9a16-2d4b8e0c7f53
```

重试的任务可能会向已结束的批次添加新任务，或恢复其任务链。在这种情况下，批次会保持打开状态直到这些任务完成，然后再次运行其 `finally` 回调，因此请确保 `finally` 回调是幂等的。

<a id="pruning-batches" name="pruning-batches"></a>
### 清理批处理记录

已完成的批次记录会一直保留在数据库中，直到你进行清理。`queue:prune-batches` 会删除 24 小时前结束的批次。传入 `--hours` 可将保留时间延长，并在 `src/console/mod.rs` 中将该命令[调度](/rust/docs/0.x/scheduling)为每日运行：

```rust
use laravel::schedule::{self, Schedule};

#[schedule::tasks]
fn schedule(schedule: &mut Schedule) {
    schedule.command("queue:prune-batches --hours=48").daily();
}
```

传入 `--unfinished=N` 可同时清理超过 `N` 小时的未完成批次，或传入 `--cancelled=N` 清理已取消的批次。请仅清理你不再打算重试的未完成批次，因为一旦删除，它们的回调将永远不会运行。

<a id="running-the-worker" name="running-the-worker"></a>
## 运行工作进程

使用 `queue:work` 命令启动队列工作进程，以开始处理队列中的任务：

```shell
laravel queue:work
```

工作进程会持续运行直到你手动停止它，期间会输出每个任务去掉前导 `app::` 后的名称、执行结果和耗时：

```text
◆ jobs::ProcessPodcast  412.4ms
▲ jobs::SendInvoice retrying  18.2ms
  the payment service timed out
```

由于工作进程是常驻进程，它们会一直运行启动时的已编译二进制文件，直到重新启动为止。在本地开发期间，你可以使用 `npm run dev`，而无需单独管理一个工作进程终端。它会同时启动 Web 服务器、队列工作进程和 Vite 开发服务器，并在 Rust 代码或 `.env` 文件发生变化时自动重新构建并重启服务器和工作进程：

```shell
npm run dev
```

<a id="worker-options" name="worker-options"></a>
### 工作进程选项

默认情况下，工作进程会处理默认连接上的默认队列。你可以传入特定的连接名称，或按优先级顺序列出多个队列。列出多个队列时，工作进程会先清空高优先级队列，然后再从低优先级队列中拉取任务：

```shell
laravel queue:work redis
laravel queue:work --queue=high,default
```

| 选项 | 说明 | 默认值 |
| --- | --- | --- |
| `[connection]` | 要处理的队列连接 | 默认连接 |
| `--queue=high,default` | 按优先级顺序要处理的队列 | 该连接的默认队列 |
| `--concurrency=4` | 并发处理的任务数量 | `1` |
| `--sleep=3` | 当没有可用任务时，再次轮询前的等待秒数 | `3` |
| `--max-jobs=1000` | 处理完指定数量的任务后退出 | 无限制 |
| `--max-time=3600` | 运行指定秒数后退出 | 无限制 |
| `--stop-when-empty` | 当所有受监控的队列都为空时退出 | 关闭 |

在退出之前，工作进程会先完成当前正在执行的所有任务。

队列工作进程还会与 HTTP 服务器一起运行应用的 [tick 任务](/rust/docs/0.x/tasks#ticks)。如果某个 tick 仅适用于 Web 请求（例如刷新由 HTTP 处理器缓冲的计数器），请使用 `.when(|host| host.is_server())` 对其进行限制。

<a id="worker-concurrency" name="worker-concurrency"></a>
### 工作进程并发

要在单个工作进程内并发处理多个任务，请传入 `--concurrency`：

```shell
laravel queue:work --concurrency=8
```

由于并发任务共享同一个工作进程，并发最适合等待网络或数据库的 I/O 密集型任务。对于图像处理等 CPU 密集型或阻塞型工作，请将其交给 [`task::spawn_blocking`](/rust/docs/0.x/tasks#blocking-work) 处理，以免阻塞其他任务。你也可以在一台或多台服务器上运行多个工作进程；每个任务只会被一个工作进程认领。

<a id="running-workers-in-production" name="running-workers-in-production"></a>
### 在生产环境中运行工作进程

在生产环境中，请在 systemd 或 Supervisor 等进程守护工具下运行队列工作进程，以便它们在退出时能够自动重启：

```ini
# /etc/systemd/system/app-worker.service
[Unit]
Description=Queue worker
After=network.target

[Service]
WorkingDirectory=/srv/app
ExecStart=/srv/app/app queue:work --concurrency=4
Restart=always
KillSignal=SIGTERM
TimeoutStopSec=150

[Install]
WantedBy=multi-user.target
```

当工作进程收到 `SIGTERM` 信号时，它会停止认领新任务并等待正在执行的任务完成。请将进程守护工具的停止超时时间设置为你最长任务 `timeout` 的两倍以上，以确保任务在最后一次尝试超时时仍有时间运行其 `failed` 钩子。

如果工作进程被强行终止或其所在服务器崩溃，另一个工作进程大约会在一分钟后重新认领其正在执行的任务。被中断的这次运行会计为一次尝试。

<a id="laravel-cloud-workers" name="laravel-cloud-workers"></a>
### 在 Laravel Cloud 上运行工作进程

当你使用[托管队列](#laravel-cloud)部署到 [Laravel Cloud](https://cloud.laravel.com) 时，无需配置 systemd、Supervisor 或手动调整工作进程集群规模。Laravel Cloud 会持续监控你的队列，并根据队列深度、任务延迟和吞吐量自动扩缩容工作进程并发度。

在流量高峰期间，Cloud 会启动更多工作进程，在等待时间堆积之前消化积压任务。当队列空闲时，工作进程可以缩容至零，这样你就不必为波峰之间的闲置算力付费。每次部署时工作进程也会自动滚动更新，并且 Laravel Cloud 控制面板可提供队列深度、吞吐量和失败任务的实时可视化监控。

<a id="restarting-workers" name="restarting-workers"></a>
### 重启工作进程

由于工作进程会一直运行启动时的二进制文件，因此在每次部署时都需要重启它们。运行 `queue:restart` 会通知所有正在运行的工作进程完成当前任务并优雅退出，从而让进程守护工具使用新版本将其重新拉起：

```shell
laravel queue:restart
```

重启信号通过你的默认[缓存](/rust/docs/0.x/cache)存储进行协调，因此请使用 `database` 或 `redis` 等共享存储。

<a id="pausing-queues" name="pausing-queues"></a>
### 暂停队列

若要在不关闭工作进程的情况下阻止其从特定队列认领任务（例如在维护期间），可以暂停该队列。指定 `connection:queue`，或仅传入队列名称以指定默认连接：

```shell
laravel queue:pause database:emails
laravel queue:pause emails
```

工作进程会完成已经在运行的任务，并在你使用 `queue:continue` 恢复之前对已暂停队列上的新任务保持不动：

```shell
laravel queue:continue database:emails
```

向 `queue:pause` 或 `queue:continue` 传入 `--all` 可暂停或恢复所有连接上的每个队列。与 `queue:restart` 一样，暂停状态通过你的默认缓存存储进行共享。

<a id="counting-jobs" name="counting-jobs"></a>
### 统计任务数量

要监控队列深度，可在队列管理器上调用 `sizes`，例如在队列发生积压时向你发送告警的定时健康检查中使用：

```rust
use laravel::queue;

if let Some(sizes) = queue::manager().sizes("database", "emails").await? {
    tracing::info!(
        pending = sizes.pending,
        running = sizes.reserved,
        total = sizes.total(),
        "emails",
    );
}
```

`pending` 报告准备就绪待运行的任务数，`delayed` 报告正在等待延迟结束的任务数，`reserved` 报告当前正在处理中的任务数。对于不支持队列深度查询的驱动，`sizes` 会返回 `None`，且 SQS 的计数为近似值。
<a id="failed-jobs" name="failed-jobs"></a>
## 失败任务

事情并非总能按计划顺利进行。当任务永久失败时，Laravel 会将其记录在 `failed_jobs` 数据表中。运行 `queue:failed` 即可查看失败的任务，结果按最近失败的时间倒序排列：

```shell
laravel queue:failed
```

要重试某个失败任务，请将其 ID 传入 `queue:retry`，或者传入 `all` 以重试所有失败任务。被重试的任务会以全新的尝试次数重新推回其原有的连接和队列中：

```shell
laravel queue:retry 0199f3c2-5b8d-7f3e-9a16-2d4b8e0c7f53
laravel queue:retry all
```

要删除单个失败任务，请将其 ID 传入 `queue:forget`。要清空整张表，请运行 `queue:flush`，或传入 `--hours=48` 以仅删除在 48 小时前失败的任务。你可以定时调度 `queue:flush`，让该表的数据量保持在可控范围内：

```shell
laravel queue:forget 0199f3c2-5b8d-7f3e-9a16-2d4b8e0c7f53
laravel queue:flush --hours=48
```

要删除队列中所有待处理的任务，请运行 `queue:clear`：

```shell
laravel queue:clear redis --queue=emails
```

> [!NOTE]
> 使用 [Laravel Cloud 托管队列](#laravel-cloud)时，永久失败的任务会追踪记录在 Laravel Cloud 仪表板中，而不是你数据库的 `failed_jobs` 表里。你可以直接在仪表板中查看错误详情与载荷、单个或批量重试失败任务，以及删除失败记录，无需在服务器上运行 CLI 命令。

<a id="events" name="events"></a>
## 事件

工作进程在处理任务时会派发 `laravel::queue::events` 中的[事件](/rust/docs/0.x/events)。监听器会在任务的上下文（Context）中运行，继承任务在派发时携带或在执行期间添加的所有[上下文（Context）值](/rust/docs/0.x/context)。

`JobProcessed` 和 `JobFailed` 都包含一个类型为 `JobInfo` 的 `event.job` 字段，用于描述该任务：`id`、`name`、`connection`、`queue` 以及从 1 开始计数的 `attempt` 尝试次数。

`JobProcessed` 会在每次尝试结束后触发，并附带 `event.duration` 和 `event.outcome`，其中 `event.outcome` 为 `Succeeded`、`Released`、`Deleted`、`Debounced`、`MissingModels`、`Retrying` 或 `Failed` 之一。工作进程因[模型所在行已被删除](#models-in-jobs)而删除的任务会报告 `MissingModels`，因此你可以对这类任务进行计数或告警，而无需将其标记为失败。例如，每当任务耗时超过 30 秒时，以下监听器就会记录一条警告日志：

```rust
use laravel::event::{Event, listener};
use laravel::prelude::*;
use laravel::queue::events::JobProcessed;

#[listener]
pub async fn warn_about_slow_jobs(event: Event<JobProcessed>) -> laravel::Result<()> {
    if event.duration > 30.seconds() {
        tracing::warn!(
            job = %event.job.name,
            queue = %event.job.queue,
            duration = %event.duration,
            "slow job",
        );
    }

    Ok(())
}
```

`JobFailed` 会在任务永久失败且其 `failed` 钩子运行之后触发一次。由于失败任务已经会上报至你的[错误处理器](/rust/docs/0.x/errors#reporting-errors)，当你需要自定义告警或监控指标时，可以监听 `JobFailed`。除了 `event.job` 之外，它还提供 `event.error`，你可以使用 `is::<E>()` 或 `downcast_ref::<E>()` 对其进行检查：

```rust
use laravel::event::{Event, listener};
use laravel::queue::events::JobFailed;
use laravel::queue::{JobTimedOut, MissingModels};

#[listener]
pub async fn notify_on_job_failure(event: Event<JobFailed>) -> laravel::Result<()> {
    let reason = if event.error.is::<JobTimedOut>() {
        "timed out"
    } else if event.error.is::<MissingModels>() {
        "lost its models"
    } else {
        "failed"
    };

    tracing::error!(
        id = %event.job.id,
        job = %event.job.name,
        queue = %event.job.queue,
        attempt = event.job.attempt,
        error = %event.error,
        "job {reason}",
    );

    Ok(())
}
```

你可以在 `event.error` 上匹配的常见错误类型包括：

| 错误类型 | 原因 |
| --- | --- |
| `laravel::queue::JobTimedOut` | 本次尝试超出了任务配置的 `timeout` 时长 |
| `laravel::queue::MissingModels` | 启用了 `fail_when_missing_models` 的任务在运行前，某个模型字段对应的数据库记录已被删除 |
| `laravel::rate_limit::TooManyAttempts` | 受限流的任务在 `retry_for` 时间窗口过期前未能运行 |
| 应用错误 | 从 `handle` 返回或传给 `attempt.fail(error)` 的任意错误类型 |

`sync` 连接和 `dispatch_sync` 不会派发这些事件。

<a id="writing-a-driver" name="writing-a-driver"></a>
## 编写驱动

扩展包可以通过注册自定义驱动来支持额外的队列后端，例如 Cloudflare Queues。实现 `Driver` 以推送、预留和清空任务，并实现 `ReservedJob` 来管理每个已预留任务的租约与完成状态。Laravel 的工作进程会自动处理重试、超时和失败任务记录，并在 `LEASE` 租期范围内每隔 `HEARTBEAT` 续期一次活跃的预留，因此驱动只需管理任务的存储和预留即可。

下面是一个使用 Laravel [HTTP 客户端](/rust/docs/0.x/http-client)对接 Cloudflare Queues HTTP pull API 的驱动示例：

```rust
use std::time::Duration;

use laravel::http::client::{self, PendingRequest};
use laravel::queue::{Driver, LEASE, Reservation, ReservedJob};
use serde::Deserialize;
use serde_json::json;

#[derive(Debug, Clone)]
pub struct CloudflareSettings {
    pub account_id: String,
    pub token: String,
}

#[derive(Clone)]
pub struct CloudflareDriver {
    settings: CloudflareSettings,
}

impl CloudflareDriver {
    fn queue_api(&self, queue: &str) -> PendingRequest {
        client::base_url(format!(
            "https://api.cloudflare.com/client/v4/accounts/{}/queues/{queue}",
            self.settings.account_id
        ))
        .token(&self.settings.token)
        .accept_json()
        .ensure_successful()
    }
}

pub struct CloudflareJob {
    driver: CloudflareDriver,
    queue: String,
    payload: String,
    attempts: u32,
    lease_id: String,
}

#[derive(Deserialize)]
struct Envelope<T> {
    result: T,
}

#[derive(Deserialize)]
struct PullResult {
    messages: Vec<PulledMessage>,
}

#[derive(Deserialize)]
struct PulledMessage {
    body: String,
    attempts: u32,
    lease_id: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct AckResult {
    #[serde(default)]
    ack_count: u64,
    #[serde(default)]
    retry_count: u64,
}

impl Driver for CloudflareDriver {
    type Job = CloudflareJob;

    async fn push(
        &self,
        queue: &str,
        payload: String,
        delay: Duration,
    ) -> laravel::Result<()> {
        self.queue_api(queue)
            .post("/messages")
            .json(json!({
                "body": payload,
                "content_type": "text",
                "delay_seconds": delay.as_secs(),
            }))
            .await?;

        Ok(())
    }

    async fn reserve(&self, queues: &[String]) -> laravel::Result<Option<CloudflareJob>> {
        for queue in queues {
            let response: Envelope<PullResult> = self
                .queue_api(queue)
                .post("/messages/pull")
                .json(json!({
                    "batch_size": 1,
                    "visibility_timeout_ms": LEASE.as_millis(),
                }))
                .await?
                .json()?;

            if let Some(message) = response.result.messages.into_iter().next() {
                return Ok(Some(CloudflareJob {
                    driver: self.clone(),
                    queue: queue.clone(),
                    payload: message.body,
                    attempts: message.attempts,
                    lease_id: message.lease_id,
                }));
            }
        }

        Ok(None)
    }

    async fn clear(&self, queue: &str) -> laravel::Result<u64> {
        self.queue_api(queue)
            .post("/purge")
            .json(json!({ "delete_messages_permanently": true }))
            .await?;

        Ok(0)
    }
}

impl ReservedJob for CloudflareJob {
    fn queue(&self) -> &str {
        &self.queue
    }

    fn payload(&self) -> &str {
        &self.payload
    }

    fn attempts(&self) -> u32 {
        self.attempts
    }

    async fn renew(&self) -> laravel::Result<Reservation> {
        // Cloudflare Queues sets the visibility window on pull rather than renewing per lease...
        Ok(Reservation::Held)
    }

    async fn delete(&self) -> laravel::Result<Reservation> {
        let response: Envelope<AckResult> = self
            .driver
            .queue_api(&self.queue)
            .post("/messages/ack")
            .json(json!({ "acks": [{ "lease_id": self.lease_id }] }))
            .await?
            .json()?;

        if response.result.ack_count > 0 {
            Ok(Reservation::Held)
        } else {
            Ok(Reservation::Lost)
        }
    }

    async fn release(&self, delay: Duration) -> laravel::Result<Reservation> {
        let response: Envelope<AckResult> = self
            .driver
            .queue_api(&self.queue)
            .post("/messages/ack")
            .json(json!({
                "retries": [{
                    "lease_id": self.lease_id,
                    "delay_seconds": delay.as_secs(),
                }],
            }))
            .await?
            .json()?;

        if response.result.retry_count > 0 {
            Ok(Reservation::Held)
        } else {
            Ok(Reservation::Lost)
        }
    }
}
```

如果预留已失效且另一个工作进程认领了该任务，请在 `renew`、`delete` 或 `release` 中返回 `Reservation::Lost`，以通知当前工作进程停止操作该任务。你还可以重写 `Driver::bulk` 以支持批量推送、重写 `Driver::sizes` 以报告 `QueueSizes`，以及在后端自行记录失败任务时重写 `ReservedJob::fail`。

在服务提供者的 `register` 方法中按名称注册你的驱动：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;

impl ServiceProvider for CloudflareQueueServiceProvider {
    fn register(&self, app: &mut Registrar) {
        app.queue().extend("cloudflare", async |_app, definition| {
            let settings = definition.settings::<CloudflareSettings>()?.clone();

            Ok(CloudflareDriver { settings })
        });
    }
}
```

接着配置一个引用该驱动的[自定义连接](#defining-your-own-connections)，并传入你的驱动所需的任何自定义设置：

```rust
use laravel::config::queue::ConnectionConfig;

queue.add_connection(
    "cloudflare",
    ConnectionConfig::custom("cloudflare")
        .queue("emails-queue-id")
        .settings(CloudflareSettings {
            account_id: env.get("CLOUDFLARE_ACCOUNT_ID").unwrap_or_default(),
            token: env.get("CLOUDFLARE_API_TOKEN").unwrap_or_default(),
        }),
);
```

> [!NOTE]
> Laravel 会在首次使用时为每个已配置的连接调用一次你的驱动工厂，并在应用的整个生命周期内缓存该实例，在并发请求和工作进程之间共享。基于 TCP 协议构建的驱动应在内部维护连接池或可重连的客户端，而基于 `laravel::http::client` 构建的驱动会自动共享 Laravel 的池化 HTTP 客户端。

<a id="testing" name="testing"></a>
## 测试

在测试派发任务的代码时，你通常希望在不实际执行任务的情况下验证正确的任务已被放入队列，然后再单独测试任务本身的逻辑。

在测试中，即使任务、任务链、任务批处理或队列通知指定了其他连接，Laravel 默认也会将所有任务路由到 `sync` 连接。除非你对队列进行了伪造（fake），否则派发的任务会立即执行。要针对真实的队列后端进行测试，请在测试配置中覆盖 `QUEUE_CONNECTION`。

<a id="faking-the-queue" name="faking-the-queue"></a>
### 伪造队列

调用 `queue::fake()` 可以拦截已派发的任务而不将其推送或执行，随后即可对返回的伪造对象进行断言：

```rust
use laravel::queue;
use laravel::testing::prelude::*;

#[laravel::test]
async fn uploading_a_podcast_queues_it_for_processing(app: Application) {
    let queue = queue::fake();

    app.post("/podcasts").json(json!({ "title": "Episode 1" })).await.assert_redirect();

    queue.assert_pushed::<ProcessPodcast>();
    queue.assert_pushed_times::<ProcessPodcast>(1);

    queue.assert_pushed_where::<ProcessPodcast>(|job| {
        job.podcast.title == "Episode 1" && job.queue() == "default"
    });
}
```

断言谓词会接收反序列化后的任务以及 `id()`、`connection()`、`queue()` 和 `delay()`。`connection()` 反映派发时请求的连接，而 `delay()` 可以直接与时间跨度进行比较，例如 `job.delay() == 10.minutes()`。你也可以使用 `assert_not_pushed::<T>()`、`assert_not_pushed_where` 和 `assert_nothing_pushed()` 进行断言。

伪造队列会遵循数据库事务，仅在事务提交后才记录任务。它还会对每个任务执行一次完整的序列化与反序列化往返，从而让序列化相关的 bug 在测试中立即暴露并失败。像 `job.user` 这样的模型字段会保留（不包含关联关系），并且在谓词内部不需要访问数据库。

要仅伪造特定类型的任务，或伪造除某些任务之外的所有任务，可以链式调用 `only` 或 `except`。未被伪造的任务会正常派发：

```rust
let queue = queue::fake().only::<ProcessPodcast>();
let queue = queue::fake().except::<SendInvoice>();
```

伪造队列会一直保持生效，直到其句柄被销毁（dropped）。

<a id="testing-a-job" name="testing-a-job"></a>
### 测试任务

要直接测试任务的 `handle` 方法，请使用 `app.job(..)` 执行单次尝试并对结果进行断言。例如，以下测试验证当上传尚未完成时，`ProcessPodcast` 会将自身重新放回队列：

```rust
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn uploading_podcasts_are_released(app: Application) -> laravel::Result<()> {
    let podcast = create!(Podcast { title: "Episode 1", uploaded: false }).await?;

    app.job(ProcessPodcast { podcast })
        .await
        .assert_released_after(30.seconds());

    Ok(())
}
```

任务会像在工作进程中一样经过其[中间件](#job-middleware)运行。调用 `attempt(n)` 可以为 `attempt.number()` 模拟特定的重试次数。可用的结果断言包括 `assert_succeeded`、`assert_released`、`assert_released_after`、`assert_deleted`、`assert_failed` 和 `assert_failed_with::<E>()`。测试中的尝试只会运行一次，不会重试或调用 `failed`。

<a id="testing-chains" name="testing-chains"></a>
### 测试任务链

[伪造队列](#faking-the-queue)会将每条任务链与其首个任务一同记录下来。使用 `assert_chained` 并传入任务类型的元组，即可验证任务链的顺序：

```rust
let queue = queue::fake();

app.post("/orders/42/ship").await.assert_redirect();

queue.assert_chained::<(ShipOrder, RecordShipment, UpdateInventory)>();
```

要检查任务链中后续任务的载荷，可以在 `assert_pushed_where` 内部调用 `chain().get::<T>(index)`：

```rust
queue.assert_pushed_where::<ShipOrder>(|job| {
    job.chain().get::<RecordShipment>(0).is_some_and(|next| next.order_id == 42)
});
```

要测试[动态修改其任务链](#adding-jobs-to-the-chain)的任务，请使用 [`app.job(..)`](#testing-a-job) 运行它，并传入单个任务类型或任务类型元组来调用 `assert_chained`：

```rust
app.job(ProcessPodcast { podcast })
    .await
    .assert_succeeded()
    .assert_chained::<TranscribePodcast>();
```

<a id="testing-batches" name="testing-batches"></a>
### 测试批处理

[伪造队列](#faking-the-queue)会拦截已派发的批处理，既不写入批处理数据表，也不执行其中的任务。你可以使用 `assert_batched` 对已派发的批处理进行断言：

```rust
let queue = queue::fake();

app.post("/imports").json(json!({ "file": "contacts.csv" })).await.assert_redirect();

queue.assert_batched(|batch| {
    batch.name() == Some("Import CSV")
        && batch.jobs().len() == 3
        && batch.jobs().get::<ImportCsv>(0).is_some_and(|job| job.rows == (1..=100))
});
```

在谓词内部，你还可以检查 `then()`、`catch()`、`finally()` 和 `allows_failures()`。调用 `queue.assert_nothing_batched()` 可以验证没有任何批处理被派发。

由于伪造队列不会执行批处理回调，你可以使用 `app.callback` 直接测试回调。默认情况下，回调会收到一个包含单个任务的合成批处理，你可以通过 `total_jobs`、`failed_jobs` 及相关构建器对其进行自定义：

```rust
app.callback(ImportFinished { import_id: 7 }).total_jobs(3).then().await?;
```

要测试向其所属批处理添加任务或取消批处理的任务，请使用 `app.job(..).in_batch()` 执行该任务，并通过 `added_to_batch()` 或 `assert_batch_cancelled()` 进行断言：

```rust
let result = app.job(ImportCsv { rows: 1..=100 }).in_batch().await;

result.assert_succeeded();

assert_eq!(result.added_to_batch().len(), 1);
assert!(
    result
        .added_to_batch()
        .get::<ImportCsv>(0)
        .is_some_and(|job| job.rows == (101..=200))
);

app.job(ImportCsv { rows: 1..=0 })
    .in_batch()
    .await
    .assert_batch_cancelled();
```
