# 队列

- [简介](#introduction)
    - [连接与队列](#connections-and-queues)
- [配置](#configuration)
    - [驱动](#drivers)
    - [jobs 表](#the-jobs-table)
    - [Redis](#redis)
    - [Amazon SQS](#amazon-sqs)
    - [Laravel Cloud](#laravel-cloud)
    - [定义自定义连接](#defining-your-own-connections)
- [创建任务](#creating-jobs)
    - [任务中的模型](#models-in-jobs)
    - [任务中的服务](#services-in-jobs)
    - [任务名称](#job-names)
- [分发任务](#dispatching-jobs)
    - [连接、队列和延迟](#connections-queues-and-delays)
    - [数据库事务](#jobs-and-database-transactions)
    - [同步分发](#synchronous-dispatching)
    - [批量分发任务](#dispatching-jobs-in-bulk)
    - [防抖任务](#debounced-jobs)
- [重试与超时](#job-options)
    - [限制错误次数](#limiting-errors)
- [任务内部](#inside-a-job)
    - [释放、删除和标记失败](#releasing-deleting-and-failing)
    - [处理失败](#handling-failures)
- [任务中间件](#job-middleware)
    - [定义中间件](#defining-middleware)
    - [为任务分配中间件](#assigning-middleware-to-jobs)
- [任务链](#job-chains)
    - [向任务链添加任务](#adding-jobs-to-the-chain)
    - [任务链失败](#chain-failures)
- [任务批处理](#job-batches)
    - [批处理表](#the-batches-tables)
    - [批处理回调](#batch-callbacks)
    - [任务链与批处理](#chains-and-batches)
    - [添加任务与取消批处理](#adding-jobs-and-cancelling-batches)
    - [检查批处理](#inspecting-batches)
    - [批处理失败](#batch-failures)
    - [清理批处理](#pruning-batches)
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
- [编写自定义驱动](#writing-a-driver)
- [测试](#testing)
    - [模拟队列](#faking-the-queue)
    - [测试任务](#testing-a-job)
    - [测试任务链](#testing-chains)
    - [测试批处理](#testing-batches)
    - [测试工作进程](#testing-the-worker)

<a id="introduction" name="introduction"></a>
## 简介

在构建 Web 应用时，你可能会遇到一些耗时过长、不适合让用户等待的工作，例如对上传的播客进行转码或批量发送电子邮件。队列允许你将这些工作作为任务延后执行，从而让应用程序立即响应，同时由单独的队列工作进程在后台处理它们。

Laravel 为数据库、Redis、Amazon SQS 以及 Laravel Cloud 的托管队列提供了统一的队列 API，因此当你在它们之间切换时，任务代码无需任何修改。每个任务都是一个带有 `Handle` 方法的结构体，当使用 `laravel queue:work` 启动的工作进程获取到该任务时，便会执行该方法。

对于即使在崩溃时丢失也无妨的轻量级工作，[`r.Background`](/go/docs/0.x/context#background-work) 会在当前进程中直接运行而不经过队列。某些功能也会自动为你将工作加入队列：当你调用 `Queue` 代替 `Send` 时，[邮件](/go/docs/0.x/mail#queueing-mail) 和 [通知](/go/docs/0.x/notifications#queueing-notifications) 会由工作进程发送；而 [队列监听器](/go/docs/0.x/events#queued-listeners) 则会在队列上运行事件监听器。

<a id="connections-and-queues" name="connections-and-queues"></a>
### 连接与队列

在分发任务之前，了解连接与队列之间的区别非常重要。连接是用于保存任务的后端服务，例如数据库或 Redis 服务器。队列则是连接上的一个具名任务列表，一个连接可以拥有任意数量的队列。

如果在分发任务时未指定队列，任务将被推送到连接的 `default` 队列中。使用独立的队列可以让你对工作进行优先级排序。例如，你可以将紧急任务推送到 `high` 队列，并指示工作进程优先处理它们：

```shell
laravel queue:work --queue=high,default
```

<a id="configuration" name="configuration"></a>
## 配置

默认情况下，Laravel 使用 `database` 队列连接，并将排队任务存储在默认数据库连接中的 `jobs` 表中。未配置 `DATABASE_URL` 的应用则会改用 `sync` 连接，在任务分发时立即运行。你可以通过环境变量选择不同的连接或自定义默认配置：

| 变量 | 设置项 | 默认值 |
| --- | --- | --- |
| `QUEUE_CONNECTION` | 默认连接 | `database`，若无数据库则为 `sync` |
| `DB_QUEUE_CONNECTION`, `DB_QUEUE_TABLE`, `DB_QUEUE` | `database` 连接的 [数据库连接](/go/docs/0.x/database#using-more-than-one-database)、数据表和默认队列 | 默认数据库、`jobs` 和 `default` |
| `REDIS_QUEUE_CONNECTION`, `REDIS_QUEUE` | `redis` 连接的 Redis 连接和默认队列 | `default` 和 `default` |
| `DB_QUEUE_FAILED_CONNECTION`, `DB_QUEUE_FAILED_TABLE` | [失败的任务](#failed-jobs) 的存储位置 | 默认数据库和 `failed_jobs` |

[Amazon SQS](#amazon-sqs) 和 [Laravel Cloud](#laravel-cloud) 连接各自拥有独立的环境变量。

<a id="drivers" name="drivers"></a>
### 驱动

Laravel 内置了多种队列驱动：

| 驱动 | 行为 |
| --- | --- |
| `database` | 将任务存储在某个 [数据库连接](/go/docs/0.x/database) 的 [数据表](#the-jobs-table) 中 |
| `redis` | 将任务存储在 [Redis](#redis) 中 |
| `sqs` | 将任务推送到 [Amazon SQS](#amazon-sqs) 队列 |
| `cloud` | 将任务推送到 [Laravel Cloud 托管队列](#laravel-cloud) |
| `sync` | 在分发时立即在当前进程中运行每个任务，并在分发调用中返回其错误 |
| `discard` | 丢弃已分发的任务而不运行它们 |

在本地开发期间，如果你不想单独运行工作进程，`sync` 驱动非常实用，Laravel 在测试中也默认使用该驱动。要完全关闭队列任务执行，请设置 `QUEUE_CONNECTION=discard`。

<a id="the-jobs-table" name="the-jobs-table"></a>
### jobs 表

`database` 驱动将排队的任务存储在 `jobs` 表中，并将永久 [失败的任务](#failed-jobs) 移至 `failed_jobs` 表，以便你日后检查和重试。应用中的 `create_jobs_table` 数据库迁移会使用 `queue.CreateTables(ctx)` 创建这些表以及 [批处理表](#the-batches-tables)，因此在分发任务前请先运行数据库迁移：

```shell
laravel migrate
```

如果你需要向现有应用中添加队列表，可以在 [数据库迁移](/go/docs/0.x/migrations) 中调用 `queue.CreateTables(ctx)`。它会根据你配置的表名（`DB_QUEUE_TABLE` 和 `DB_QUEUE_FAILED_TABLE`）创建 `jobs`、`failed_jobs`、`job_batches` 和 `job_batch_jobs`。无论你使用哪种队列驱动，永久失败的任务都会被写入 `failed_jobs` 表——但在 [Laravel Cloud](#laravel-cloud) 上除外，托管队列会将失败的任务保留在 Laravel Cloud 控制面板中，以便你在那里进行检查、重试或删除。如果你希望直接丢弃失败的任务而不是存储它们，请在选项的 [`configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration) 中设置 `cfg.Queue.Failed.Discard`：

```go
// bootstrap/app.go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Queue.Failed.Discard = true
}
```

<a id="redis" name="redis"></a>
### Redis

要将排队任务存储在 Redis 中，请配置一个 [Redis 连接](/go/docs/0.x/redis#configuration) 并设置 `QUEUE_CONNECTION=redis`。`redis` 队列连接使用 `default` Redis 连接（由 `REDIS_URL` 和 `REDIS_DB` 设置，默认为 `redis://127.0.0.1:6379` 的 0 号数据库）。

请将排队任务存储在与 [缓存](/go/docs/0.x/cache) 不同的 Redis 数据库中，因为清空缓存会清除该数据库中的所有键。默认情况下，`default` Redis 连接使用 0 号数据库，`cache` 连接使用 1 号数据库。如果你的 `REDIS_URL` 指定了数据库编号，则两个连接会共享同一个数据库，因此你应该为队列添加一个专用的 Redis 连接，并将 `REDIS_QUEUE_CONNECTION` 设置为该连接的名称：

```go
// bootstrap/app.go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Redis.Connections["queues"] = config.RedisConnection{
		URL: env.String("REDIS_QUEUES_URL", "redis://queues.internal:6379"),
	}
}
```

由于 Laravel 不会为队列键添加前缀，不同的应用应当使用各自独立的 Redis 服务器或数据库。失败的任务和 [批处理](#job-batches) 仍然会写入你的数据库，因此如果你使用了它们，请保留 [jobs 表迁移](#the-jobs-table)。

<a id="blocking" name="blocking"></a>
#### 阻塞等待

默认情况下，空闲的工作进程在轮询新任务之前会休眠 `--sleep` 秒。配置 `BlockFor` 后，工作进程会改为在 Redis 上等待最多指定时长，并在任务被推送的瞬间立即认领该任务。在 `configure` 函数中为 `redis` 连接设置 `BlockFor`：

```go
redisQueue := cfg.Queue.Connections["redis"]
redisQueue.BlockFor = 5 * time.Second
cfg.Queue.Connections["redis"] = redisQueue
```

<a id="amazon-sqs" name="amazon-sqs"></a>
### Amazon SQS

要使用 [Amazon SQS](https://aws.amazon.com/sqs/) 作为队列，请设置 `QUEUE_CONNECTION=sqs`。你可以使用以下环境变量配置 `sqs` 连接：

| 变量 | 描述 | 默认值 |
| --- | --- | --- |
| `AWS_DEFAULT_REGION` | AWS 区域 | [AWS 查找到的区域](/go/docs/0.x/filesystem#aws-credentials)，例如 `AWS_REGION` |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` | AWS 凭证 | [默认凭证链](/go/docs/0.x/filesystem#aws-credentials)，例如容器的 IAM 角色 |
| `SQS_PREFIX` | 队列的基础 URL，例如 `https://sqs.us-east-1.amazonaws.com/123456789012` | 按名称查找每个队列的 URL |
| `SQS_SUFFIX` | 追加到每个队列名称后面的后缀，例如 `-production` | 无 |
| `SQS_QUEUE` | 连接的默认队列 | `default` |
| `AWS_ENDPOINT_URL_SQS` | 自定义 SQS 端点，例如本地模拟器 | 该区域的 AWS 默认端点 |
| `SQS_OVERFLOW_ENABLED`, `SQS_OVERFLOW_STORE` | 将超出 SQS 限制的载荷存储到缓存存储中 | 关闭，使用默认缓存存储 |

每个队列名称都直接映射到一个 SQS 队列。结合上述前缀和后缀，`emails` 队列会解析为 `https://sqs.us-east-1.amazonaws.com/123456789012/emails-production`。由于 Laravel 不会自动创建 SQS 队列，请先在 AWS 中创建好队列。若要启用长轮询以使空闲的工作进程能够高效地等待新任务，请在 AWS 中为每个队列设置接收消息等待时间（最长 20 秒）。

你可以分发延迟时间超过 SQS 15 分钟上限的任务，Laravel 会暂存这些任务直到它们到期。由于来自 SQS 的失败任务会写入 [`failed_jobs` 表](#the-jobs-table)，除非你选择丢弃失败任务，否则请保留该数据库迁移。
<a id="fifo-queues" name="fifo-queues"></a>
#### FIFO 队列

任何以 `.fifo` 结尾的队列名称都会被视为 SQS FIFO 队列，它会按分发顺序一次处理每个消息组中的一个任务。当设置了 `SQS_SUFFIX` 时，Laravel 会将其插入到 `.fifo` 之前，因此 `orders.fifo` 会变为 `orders-production.fifo`。使用 `OnGroup` 来指定消息组；未指定消息组而分发的任务会共享同一个消息组。例如，这个处理器为每位客户分配各自的消息组，从而使同一位客户的订单按其下单顺序发货，同时其他客户的订单可以并行发货：

```go
func Ship(r *web.Request) *web.Response {
	order, err := model.FromRoute[models.Order](r, "order")
	if err != nil {
		return web.Fail(err)
	}

	_, err = queue.OnQueue("orders.fifo").
		OnGroup(fmt.Sprintf("customer-%d", order.CustomerID)).
		Dispatch(r, jobs.ShipOrder{OrderID: order.ID})
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

使用 `OnGroup` 分发的[任务链](#job-chains)或[批处理](#job-batches)会将其中的每一个任务都放入该消息组中。

如果某个任务的去重 ID 与过去五分钟内分发的另一个任务相匹配，SQS FIFO 队列就会丢弃该任务。默认情况下，Laravel 会为每次分发生成一个唯一 ID，因此重复分发会各自运行。如果你希望对任务进行去重（例如客户连续点击两次发货按钮），请传入你自己的 `DeduplicationID`：

```go
_, err := queue.OnQueue("orders.fifo").
	DeduplicationID(fmt.Sprintf("ship-order-%d", order.ID)).
	Dispatch(r, jobs.ShipOrder{OrderID: order.ID})
```

一个去重 ID 对应一个任务。使用 `DeduplicationID` 分发的任务链会将其赋给第一个任务，而 `Bulk` 或包含多个任务的批处理在分发时会失败，因为队列只会保留其中的第一个任务。

SQS FIFO 队列不支持按消息设置延迟，因此请将延迟任务分发到标准队列中。其他驱动会忽略 `OnGroup` 和 `DeduplicationID`。

<a id="large-payloads" name="large-payloads"></a>
#### 大型载荷

SQS 消息限制为 1 MiB，分发更大的任务会返回错误。要支持更大的载荷，请设置 `SQS_OVERFLOW_ENABLED=true`。超限的载荷随后会存储在你的[缓存](/go/docs/0.x/cache)中，而 SQS 消息仅携带缓存键。设置 `SQS_OVERFLOW_STORE` 可选择特定的存储，省略则会使用你的默认存储。请确保使用每个进程都能共享的缓存存储，例如 `database` 或 `redis`，以便所有工作进程都能读取该载荷。

<a id="laravel-cloud" name="laravel-cloud"></a>
### Laravel Cloud

在 [Laravel Cloud](https://laravel.com/cloud) 上，托管队列提供完全托管、自动扩缩容的队列基础设施，无需配置 AWS。由于托管队列会自动扩缩容以吸收突发的任务高峰，你无需自行创建 SQS 队列、管理 IAM 凭证或规划队列服务器规格。启用了托管队列的应用会自动获得一个预配置的 `cloud` 连接；设置 `QUEUE_CONNECTION=cloud` 即可将其作为默认连接。

托管队列基于 SQS 构建，因此支持 [`sqs` 驱动](#amazon-sqs)的所有功能，包括 [FIFO 队列](#fifo-queues)和[大型载荷](#large-payloads)。你可以在 Laravel Cloud 的队列设置中开启载荷溢出，或者通过 `CLOUD_QUEUE_OVERFLOW_ENABLED` 和 `CLOUD_QUEUE_OVERFLOW_STORE` 进行配置。Laravel Cloud 控制台会跟踪每个任务的进度，并存储永久失败的任务，而不是将其写入你的 `failed_jobs` 表，这样你就可以直接在控制台中查看、重试或删除失败的任务。

<a id="defining-your-own-connections" name="defining-your-own-connections"></a>
### 定义你自己的连接

当你需要额外的连接时，例如一个将任务存储在 `reporting` [数据库连接](/go/docs/0.x/database#using-more-than-one-database)的 `report_jobs` 表中的 `reports` 连接，请在选项的 [`configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)中将其添加到 `cfg.Queue.Connections`。Laravel 在为你的应用及其测试调用 `configure` 时，默认连接已经就位，并且多个连接可以共享同一个驱动而采用不同的配置：

```go
// bootstrap/app.go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Queue.Connections["reports"] = config.QueueConnection{
		Driver:     "database",
		Connection: "reporting",
		Table:      "report_jobs",
		Queue:      "reports",
	}
}
```

之后你就可以按名称将任务分发到该连接，如[连接、队列和延迟](#connections-queues-and-delays)所示。

<a id="creating-jobs" name="creating-jobs"></a>
## 创建任务

任务是一个带有 `Handle(ctx context.Context) error` 方法的结构体。新建的应用会将任务存放在 `jobs` 包中，并在 `jobs.All` 中列出每种任务类型的值，以便工作进程在运行时能找到该任务的类型。`make:job` 命令会创建一个新任务并将其添加到该列表中：

```shell
laravel make:job ProcessPodcast
```

例如，假设有一个播客发布应用，在发布前需要处理每期上传的节目。下面这个任务接收一个播客的 ID，并在运行时读取 `models.Podcast`：

```go
// jobs/process_podcast.go
package jobs

import (
	"context"

	"go.laravel.com/model"

	"app/models"
	"app/store"
)

type ProcessPodcast struct {
	PodcastID int64
}

func (j ProcessPodcast) Handle(ctx context.Context) error {
	podcast, err := model.Find[models.Podcast](ctx, j.PodcastID)
	if err != nil {
		return err
	}

	return store.ProcessPodcast(ctx, podcast)
}
```

当你手动编写任务时，请自行将其添加到 `jobs.All` 中：

```go
// jobs/jobs.go
package jobs

var All = []any{
	ProcessPodcast{},
}
```

任务也可以放在你自己的包中，紧邻分发它的代码。例如，`FulfillOrder` 任务可以放在 `store` 包中，位于将其推入队列的 `store.PlaceOrder` 函数旁边。如果 `FulfillOrder` 放在 `jobs` 包中，它就需要导入 `store` 来执行任务，而 `store` 又需要导入 `jobs` 来分发任务，Go 不允许这种循环导入。要生成这样的任务，请在类型名称前指定其包名：

```shell
laravel make:job store.FulfillOrder
```

该命令会生成 `store/fulfill_order.go` 并将 `store.FulfillOrder{}` 列入 `jobs.All`。想了解更多关于如何组织应用包的信息，请参阅项目结构指南中关于[添加你自己的包](/go/docs/0.x/structure#adding-your-own-packages)的部分。

由于队列会将任务的导出字段以 JSON 形式存储，直到工作进程运行它，因此任务应当携带普通数据或[模型](#models-in-jobs)，而不是数据库连接或已打开的文件。`json` 标签可以重命名字段，而 `json:"-"` 则会忽略该字段。

当任务成功时，`Handle` 返回 `nil`；若任务失败，则返回一个 error。它的 `ctx` 携带着你的应用实例，因此任务可以像命令一样通过 `ctx` 访问数据库、缓存、队列和配置，不过其中不包含 HTTP 请求、Session 或已登录用户。Laravel 会将分发该任务时的上下文（Context）中的[日志值](/go/docs/0.x/context#adding-to-the-context)（例如当前活跃租户）传递到任务的 `ctx` 中。

<a id="models-in-jobs" name="models-in-jobs"></a>
### 任务中的模型

与其存储一个 ID 并自行读取记录，不如直接在任务中将[模型](/go/docs/0.x/models)作为字段存储。为模型字段添加 `queue:"model"` 标签，队列就只会存储该模型的 ID。在 `Handle` 运行之前，工作进程会重新读取该行数据，从而确保你的任务始终使用最新数据：

```go
// jobs/send_welcome_email.go
package jobs

import (
	"context"

	"app/models"
)

type SendWelcomeEmail struct {
	User models.User `queue:"model"`
}

func (j SendWelcomeEmail) Handle(ctx context.Context) error {
	// Send the welcome email to j.User.Email...

	return nil
}
```

分发任务时请传入已保存的模型，例如 `jobs.SendWelcomeEmail{User: user}`，因为没有 ID 的模型会导致分发失败。`*models.User` 字段同样只存储用户的 ID 且可以为 nil，`[]models.User` 字段则会存储每个用户的 ID。模型关联不会被存储，因此请在 `Handle` 中加载所需的关联，例如 `model.Load(ctx, &j.User, "posts")`。

如果模型位于[另一个数据库](/go/docs/0.x/database#using-more-than-one-database)中（例如报表数据库），请在标签中指定其连接名称：

```go
type SummarizeRegion struct {
	Region models.Region `queue:"model,connection=reporting"`
}
```

如果任务运行时该模型对应的数据库行已不存在，工作进程会直接删除该任务而不运行它。例如，没有理由向已经注销账户的用户发送欢迎邮件，而且重试任务也无法让该行数据恢复。工作进程会以 `INFO` 级别记录以此方式删除的每个任务，指明缺失的模型及其 ID，且该任务的 [`JobProcessed`](#events) 事件会报告 `queue.MissingModels` 结果。对于切片字段，工作进程会剔除数据行已不存在的模型，任务则使用其余模型继续运行。

当被删除的任务属于某个[任务链](#job-chains)时，任务链的其余部分不会运行，且[任务链的 `Catch` 回调](#chain-failures)也不会被调用，因为并没有任务失败。在[批处理](#job-batches)中，该任务及其所在任务链的其余部分会计为已跳过，因此批处理仍然可以完成并运行其 `Then` 回调。

如果数据行被删除意味着出现了异常（例如发票绝不应消失的支付任务，或必须在 `Catch` 中撤销此前步骤的任务链），请设置 `FailWhenMissingModels` 选项，改为让任务因 `*queue.MissingModelsError` 永久失败：

```go
func (ChargeInvoice) JobOptions() queue.Options {
	return queue.Options{FailWhenMissingModels: true}
}
```

即使使用了 `FailWhenMissingModels`，失败任务的 `Failed` 方法也不会运行，因为工作进程无法读取任务的模型以传递给它。

[队列监听器](/go/docs/0.x/events#queued-listeners)的任务也可以在 `queue:"model"` 字段中保存模型。例如，`model.Created[models.User]` 的队列监听器可以将其 `e.Model` 放入任务的一个 `queue:"model"` 字段中。

<a id="services-in-jobs" name="services-in-jobs"></a>
### 任务中的服务

任务的字段用于保存数据和模型，因此需要你自己的服务（例如支付服务商的客户端）的任务无法直接携带它。相反，它可以通过 `services.From` 从其 `ctx` 中获取你的应用[服务](/go/docs/0.x/services)：

```go
// jobs/charge_invoice.go
package jobs

import (
	"context"

	"app/services"
)

type ChargeInvoice struct {
	InvoiceID int64
}

func (j ChargeInvoice) Handle(ctx context.Context) error {
	return services.From(ctx).Billing.Charge(ctx, j.InvoiceID)
}
```

任务的 `Failed` 方法、其中间件以及批处理的回调也同样从各自的 `ctx` 中获取服务。在测试中，任务会随测试应用一起运行，因此[替换服务](#testing-a-job)的测试会为其中的任务提供替换后的服务。

任务在运行时不包含分发它的用户，因此当任务需要该用户时，请通过模型字段将其传递给任务。若要运行读取已登录用户或检查权限的代码，请使用 [`auth.WithUser`](/go/docs/0.x/authentication#retrieving-the-logged-in-user) 登录该用户。

<a id="job-names" name="job-names"></a>
### 任务名称

Laravel 会在队列载荷中记录每个任务的名称，并在工作进程运行任务时通过该名称查找任务类型。默认情况下，任务名称是该类型的包路径和名称，例如 `app/jobs.ProcessPodcast`。如果你重命名或移动了该类型，已经在队列中等待的任务就会因找不到对应类型而无法运行。为了在重构过程中保持任务名称稳定，请为其添加 `JobName` 方法：

```go
func (ProcessPodcast) JobName() string { return "podcasts.process" }
```

已经在队列中的任务会保留它们存储时的字段。你新增的字段从这些任务中读取时为其零值，因此请选择一个符合旧任务语义的零值。重命名字段时，请在 `json` 标签中保留其旧名称，以便之前入队的任务仍然能够正确解码。例如，下面这个任务将 `PodcastID` 重命名为 `EpisodeID`，并新增了 `IncludeTimestamps`，该字段对于此前入队的任务为 false：

```go
type TranscribeEpisode struct {
	EpisodeID         int64 `json:"PodcastID"`
	IncludeTimestamps bool
}
```

如果你为任务新增一个模型字段，请将其设为指针或切片类型，这样从已经在队列中的任务读取时，它的值会是 nil 或空切片。

<a id="dispatching-jobs" name="dispatching-jobs"></a>
## 分发任务

编写好任务后，将其传给 `queue.Dispatch` 即可进行分发，这会将任务推送到你的默认队列连接上。下面这个处理器会创建一个播客，并将其推入队列进行后台处理：

```go
package podcasts

import (
	"go.laravel.com/model"
	"go.laravel.com/queue"
	"go.laravel.com/web"

	"app/jobs"
	"app/models"
)

func Store(r *web.Request) *web.Response {
	var form struct {
		Title string `json:"title"`
	}
	if err := r.BindInto(&form); err != nil {
		return web.Fail(err)
	}

	podcast := models.Podcast{Title: form.Title}
	if err := model.Create(r, &podcast); err != nil {
		return web.Fail(err)
	}

	if _, err := queue.Dispatch(r, jobs.ProcessPodcast{PodcastID: podcast.ID}); err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/podcasts")
}
```

`Dispatch` 会返回该任务的 `queue.JobID`，这与 `queue.AttemptOf(ctx).ID()` 返回的 ID 以及[失败任务](#failed-jobs)命令显示的 ID 一致。你可以从处理器、命令、定时任务、监听器或其他任务中分发任务。处理器传入 `r`，其他位置则传入它们收到的 `ctx`。
<a id="connections-queues-and-delays" name="connections-queues-and-delays"></a>
### 连接、队列与延迟

有时，任务需要发送到其他连接或队列，或者不应立即执行而需延迟运行。在分发时以 `queue.OnConnection`、`queue.OnQueue` 或 `queue.Delay` 开头，并在调用 `Dispatch` 之前链式调用其余方法：

```go
_, err := queue.OnConnection("reports").
	OnQueue("podcasts").
	Delay(10*time.Minute).
	Dispatch(r, jobs.ProcessPodcast{PodcastID: podcast.ID})
```

当任务需要在某个特定时间点运行（例如在活动开始前一小时发送提醒）时，请使用 `queue.DelayUntil`，而无需自行计算延迟时长。延迟倒计时基于应用程序的时钟，因此[时间穿梭](/go/docs/0.x/testing#time-travel)测试能够准确感知预期的延迟：

```go
_, err := queue.DelayUntil(event.StartsAt.Add(-time.Hour)).
	Dispatch(r, jobs.SendReminder{EventID: event.ID})
```

如果指定的时间已经过去，任务将无需等待直接运行。`sync` 连接会忽略延迟并立即运行任务。

若要默认将某个任务的每次分发都路由到特定队列，可以在任务自身上设置 [`Queue` 选项](#job-options)，例如 `queue.Options{Queue: "podcasts"}`。在分发时调用 `OnQueue` 会覆盖该默认设置。

<a id="jobs-and-database-transactions" name="jobs-and-database-transactions"></a>
### 数据库事务

当你在[数据库事务](/go/docs/0.x/database#transactions)中使用该事务的 `ctx` 分发任务时，Laravel 会等到最外层事务提交后再将任务推送到队列；如果事务回滚，则会丢弃该任务。这能确保工作进程永远不会在数据库记录可见之前就尝试处理任务：

```go
err := db.Transaction(r, func(ctx context.Context) error {
	podcast := models.Podcast{Title: form.Title}
	if err := model.Create(ctx, &podcast); err != nil {
		return err
	}

	_, err := queue.Dispatch(ctx, jobs.ProcessPodcast{PodcastID: podcast.ID})

	return err
})
```

在事务内部，`Dispatch` 会立即返回 `JobID`，并在事务提交后推送任务。`Bulk`、[任务链](#job-chains)和[任务批处理](#job-batches)同样会等待事务提交。如果在提交后推送到队列失败，你的数据仍会保持已提交状态，且 `db.Transaction` 会报告该错误而非将其返回，具体行为参见[事务提交后的操作](/go/docs/0.x/database#after-commit-work)。

在事务内分发的[事件](/go/docs/0.x/events#database-transactions)同样会等到事务提交后再运行。

<a id="synchronous-dispatching" name="synchronous-dispatching"></a>
### 同步分发

如果你想在当前进程中立即执行任务而不将其推送到队列（例如在你手动运行并希望实时看到执行完成状态的命令中），请调用 `queue.DispatchSync`：

```go
err := queue.DispatchSync(r, jobs.ProcessPodcast{PodcastID: podcast.ID})
```

该任务会经历其正常的生命周期（包括其[中间件](#job-middleware)），并且 `DispatchSync` 会返回 `Handle` 产生的任何错误。与 `Dispatch` 不同，即使在尚未提交的数据库事务内部调用，`DispatchSync` 也会立即运行，因此任务能够看到该事务中尚未提交的写入操作。

<a id="dispatching-jobs-in-bulk" name="dispatching-jobs-in-bulk"></a>
### 批量分发任务

若要一次将多个任务入队（例如为播客的每一位订阅者分别入队一个任务），请将这些任务或包含它们的类型化切片传递给 `queue.Bulk`。Laravel 会以尽可能少的后端请求批量发送它们，而不是逐个推送每个任务：

```go
subscriberIDs, err := db.Table("subscribers").
	WhereEq("podcast_id", podcast.ID).
	Pluck[int64](r, "id")
if err != nil {
	return web.Fail(err)
}

notify := make([]jobs.NotifySubscriber, len(subscriberIDs))
for i, id := range subscriberIDs {
	notify[i] = jobs.NotifySubscriber{PodcastID: podcast.ID, SubscriberID: id}
}

if _, err := queue.OnQueue("notifications").Bulk(r, notify); err != nil {
	return web.Fail(err)
}
```

`Bulk` 会按顺序返回各任务的 ID。如果推送过程中途失败，先前的任务可能已经入队。当你需要统一跟踪一组任务或在它们全部完成后执行回调时，请改用[任务批处理](#job-batches)。

<a id="debounced-jobs" name="debounced-jobs"></a>
### 防抖任务

当某个任务可能在短时间内被连续重复分发时，你可能只希望执行最后一次分发。例如，如果一篇文章在几秒钟内被编辑了三次，其搜索索引只需更新一次即可。此时可以设置 `DebounceFor` 选项并添加 `DebounceID` 方法，将应当彼此覆盖的分发归为同一组：

```go
type UpdateSearchIndex struct {
	PostID int64
}

func (UpdateSearchIndex) JobOptions() queue.Options {
	return queue.Options{DebounceFor: 30 * time.Second}
}

func (j UpdateSearchIndex) DebounceID() string {
	return strconv.FormatInt(j.PostID, 10)
}

func (j UpdateSearchIndex) Handle(ctx context.Context) error {
	// Update the post's search index...

	return nil
}
```

每次分发都会先等待 30 秒才具备运行资格。当轮到它执行时，如果同一篇文章仍有更新的分发处于待处理状态，工作进程就会将其丢弃。如果没有定义 `DebounceID` 方法，该任务类型的每一次分发都会覆盖之前的分发。

如果编辑操作持续不断到达，每次分发都会无限期地重置时间窗口。为了限制总延迟上限，请设置 `MaxWait`。一旦最早的待处理分发达到该时长，下一次分发就会立即运行：

```go
return queue.Options{DebounceFor: 30 * time.Second, MaxWait: 2 * time.Minute}
```

Laravel 会在你的默认[缓存](/go/docs/0.x/cache)存储中跟踪防抖状态，因此请确保使用 `database` 或 `redis` 等共享存储。由于 `sync` 连接会立即执行任务，它不会对分发进行防抖处理。

<a id="job-options" name="job-options"></a>
## 重试与超时

默认情况下，返回错误或发生 panic 的任务只会尝试执行一次，不会重试。调用其他服务的任务可能在第二次尝试时成功，因此你可以在 `JobOptions` 方法中配置重试次数、退避延迟和执行超时时间：

```go
func (ProcessPodcast) JobOptions() queue.Options {
	return queue.Options{
		Queue:   "podcasts",
		Tries:   3,
		Backoff: []time.Duration{10 * time.Second, time.Minute},
		Timeout: 2 * time.Minute,
	}
}
```

使用这些选项时，失败的任务会在第二次尝试前等待 10 秒，在第三次尝试前等待 1 分钟，若仍然失败则永久失败。`Backoff` 中的每一项分别设置对应重试前的等待时间，而最后一项时长会重复应用于后续的所有重试。

| 选项 | 说明 | 默认值 |
| --- | --- | --- |
| `Queue` | 分发时未调用 `OnQueue` 时的默认队列 | 连接的默认队列 |
| `Tries` | 最大尝试次数（包含释放后重新入队） | `1` |
| `Backoff` | 每次重试前的等待时间 | 无延迟 |
| `Timeout` | 单次尝试的最大持续时间 | 60 秒 |
| `RetryFor` | 分发后允许重试任务的时间窗口（替代 `Tries`） | 无限制 |
| `MaxErrors` | [停止重试](#limiting-errors)前的最大失败尝试次数 | 受 `Tries` 控制 |
| `DebounceFor`, `MaxWait` | [防抖任务](#debounced-jobs)的去重时间窗口 | 不防抖 |
| `FailWhenMissingModels` | 当[模型记录缺失](#models-in-jobs)时使任务失败 | 删除该任务 |

工作进程会在从队列读取到的任务上调用 `JobOptions`，因此一旦你部署了新代码，对该方法的更新同样适用于已经位于队列中的任务。由于该方法接收任务实例本身，它也可以根据任务的字段返回选项，例如由分发代码指定的 `Tries`。

当任务超过其 `Timeout` 时，工作进程会结束本次尝试的 `ctx`，并以 `*queue.TimeoutError` 使该次尝试失败。Go 无法从外部强行中止 goroutine，因此请将 `ctx` 传递给任务发起的查询和请求，这样它们就会在上下文（Context）结束时停止执行。

当某次尝试失败且任务将会重试时，工作进程会将该错误记录为警告日志。一旦任务永久失败，工作进程会将其记录到[失败任务表](#failed-jobs)中，调用其 [`Failed` 方法](#handling-failures)，并报告该错误（即记录错误日志并将其传递给你的[错误报告](/go/docs/0.x/errors#reporting-errors)）。设置了 `RetryFor` 的任务只要其时间窗口将在下一次尝试之前结束，就会立即永久失败，且失败记录中会保留该次尝试的错误。

<a id="limiting-errors" name="limiting-errors"></a>
### 限制错误次数

一个反复[释放自身](#releasing-deleting-and-failing)的任务（例如等待外部限流恢复的任务）可能需要多次尝试，但同时仍需在发生意外错误时快速失败。将 `RetryFor` 与 `MaxErrors` 搭配使用，即可让任务在时间窗口内持续释放重试，同时在达到设定的错误次数后永久失败：

```go
func (SyncContacts) JobOptions() queue.Options {
	return queue.Options{RetryFor: time.Hour, MaxErrors: 3}
}
```

工作进程会在你的默认[缓存](/go/docs/0.x/cache)存储中跟踪错误计数，因此请使用 `database` 或 `redis` 等共享存储。

<a id="inside-a-job" name="inside-a-job"></a>
## 在任务内部

任务可以调用 `queue.AttemptOf(ctx)` 来检查当前的执行信息。`Number()` 返回从 1 开始的尝试次数，`ID()` 返回任务的 `JobID`：

```go
func (j ProcessPodcast) Handle(ctx context.Context) error {
	attempt := queue.AttemptOf(ctx)
	slog.InfoContext(ctx, "processing podcast", "id", attempt.ID(), "run", attempt.Number())

	// ...

	return nil
}
```

你还可以通过 `Name()`、`Connection()` 和 `Queue()` 查看当前任务的名称、连接和队列。

<a id="releasing-deleting-and-failing" name="releasing-deleting-and-failing"></a>
### 释放、删除与标记失败

任务还可以通过在 `Handle` 中返回队列预定义的错误来控制自身的生命周期。例如，下面这个任务会在所属播客已被删除时将自身删除，并在音频上传仍在进行中时将自身释放回队列：

```go
func (ProcessPodcast) JobOptions() queue.Options {
	return queue.Options{RetryFor: time.Hour}
}

func (j ProcessPodcast) Handle(ctx context.Context) error {
	podcast, err := model.Find[models.Podcast](ctx, j.PodcastID)
	switch {
	case errors.Is(err, sql.ErrNoRows):
		return queue.Delete()
	case err != nil:
		return err
	case !podcast.Uploaded:
		return queue.Release(30 * time.Second)
	}

	// Process the uploaded podcast...

	return nil
}
```

- `queue.Release(delay)` 会将任务放回其所在队列，使其在指定的延迟后再次运行。释放操作会计入 `Tries` 次数，因此频繁释放的任务应改用 `RetryFor`，如[限制错误次数](#limiting-errors)所示。
- `queue.Delete()` 会将任务从队列中移除，不再重试。
- `queue.Fail(err)` 会以 `err` 使任务永久失败，不再进行后续重试。

任何其他错误都会使本次尝试失败，且若任务选项允许，工作进程会重试该任务。唯一的例外是[限流](/go/docs/0.x/rate-limiting#outside-a-request)的 `*rate.TooManyAttemptsError`：返回该错误会将任务释放回队列，直到限流允许其运行；如果该等待时间会超出其 `RetryFor` 窗口，则会使任务永久失败。

<a id="handling-failures" name="handling-failures"></a>
### 处理失败

当任务永久失败时，你可能需要通知用户或清理已完成的部分工作。在 `Handle` 之外添加一个 `Failed` 方法，工作进程便会在任务失败时携带导致失败的错误调用它。例如，该方法将错误记录到播客上，以便应用程序向播客所有者展示出错原因：

```go
func (j ProcessPodcast) Failed(ctx context.Context, err error) error {
	_, updateErr := db.Table("podcasts").
		WhereEq("id", j.PodcastID).
		Update(ctx, db.Values{"failure": err.Error()})

	return updateErr
}
```

`Failed` 接收的是从已存储的负载中重新解码得到的全新任务副本，且所有模型字段都会重新读取，因此 `Handle` 对自身副本所做的修改不会传递过来。工作进程会记录 `Failed` 返回的任何错误。

<a id="job-middleware" name="job-middleware"></a>
## 任务中间件

当多个任务共享相同的守卫条件或限流逻辑时（例如遵守邮件服务商的发送速率限制或跳过未验证的用户），请将其提取到任务中间件中，而不是在每个 `Handle` 方法里重复编写。若要防止同一个任务自身并发重叠执行，可以围绕[缓存锁](/go/docs/0.x/cache#atomic-locks)构建一个中间件。
<a id="defining-middleware" name="defining-middleware"></a>
### 定义中间件

任务中间件是一个 `queue.Middleware`：一个接收当前执行尝试（attempt）的 `ctx` 以及代表任务其余部分的 `next` 函数的函数。例如，以下中间件在所有工作进程中将邮件任务的速率[限制](/go/docs/0.x/rate-limiting#outside-a-request)为每秒 14 个。当任务超出限制时，`rate.Attempt` 会返回一个 `*rate.TooManyAttemptsError`，工作进程会将该任务重新释放回队列，直到有可用配额为止：

```go
// jobs/middleware.go
package jobs

import (
	"context"

	"go.laravel.com/rate"
)

func MailRateLimit(ctx context.Context, next func(ctx context.Context) error) error {
	if _, err := rate.Attempt(ctx, "mail", rate.PerSecond(14)); err != nil {
		return err
	}

	return next(ctx)
}
```

`next(ctx)` 会运行任务的其余部分并返回其错误，从而允许中间件在 `Handle` 执行前后运行代码，或完全跳过它。中间件的 `ctx` 就是任务的上下文，因此它可以像 `Handle` 一样调用 `queue.AttemptOf(ctx)` 并返回 `queue.Release`、`queue.Delete` 或 `queue.Fail`。

要将任务中的数据（例如用户 ID）传入中间件，可以编写一个接收该数据并返回 `queue.Middleware` 的函数。然后，在[为任务分配中间件](#assigning-middleware-to-jobs)时传入任务字段来调用它，例如 `SkipUnverifiedUsers(j.UserID)`。例如，以下中间件会在用户尚未验证邮箱地址时删除该任务：

```go
func SkipUnverifiedUsers(userID int64) queue.Middleware {
	return func(ctx context.Context, next func(ctx context.Context) error) error {
		user, err := model.Find[models.User](ctx, userID)
		switch {
		case errors.Is(err, sql.ErrNoRows):
			return queue.Delete()
		case err != nil:
			return err
		case user.EmailVerifiedAt == nil:
			return queue.Delete()
		}

		return next(ctx)
	}
}
```

中间件还可以拦截任务返回的错误。例如，以下中间件会在 `Handle` 失败时将任务重新释放回队列，而不是直接判定此次执行尝试失败：

```go
func ReleaseOnError(ctx context.Context, next func(ctx context.Context) error) error {
	if err := next(ctx); err != nil {
		slog.WarnContext(ctx, "releasing the job after an error", "error", err)

		return queue.Release(time.Minute)
	}

	return nil
}
```

<a id="assigning-middleware-to-jobs" name="assigning-middleware-to-jobs"></a>
### 为任务分配中间件

要将中间件附加到任务上，请添加一个返回中间件切片的 `Middleware` 方法。工作进程会在从队列读取到的任务上调用该方法，因此该方法可以将任务的字段传递给中间件：

```go
type SendNewsletter struct {
	UserID      int64
	RetryErrors bool
}

func (j SendNewsletter) JobOptions() queue.Options {
	return queue.Options{RetryFor: time.Hour}
}

func (j SendNewsletter) Middleware() []queue.Middleware {
	return []queue.Middleware{SkipUnverifiedUsers(j.UserID), MailRateLimit}
}

func (j SendNewsletter) Handle(ctx context.Context) error {
	// Send the newsletter...

	return nil
}
```

任务中间件按列出的顺序执行，因此在这里 `SkipUnverifiedUsers` 会最先运行，它包裹着 `MailRateLimit`，而 `MailRateLimit` 又包裹着 `Handle`。

由于 `Middleware` 返回一个切片，你可以像构建其他切片一样构建该列表。如果只想在满足特定条件时应用某个中间件，可以在 `if` 语句中将其追加进去：

```go
func (j SendNewsletter) Middleware() []queue.Middleware {
	middleware := []queue.Middleware{SkipUnverifiedUsers(j.UserID)}
	if j.RetryErrors {
		middleware = append(middleware, ReleaseOnError)
	}

	return middleware
}
```

要在多个任务之间共享一组中间件，可以自行编写一个函数来返回这组中间件，并在每个任务的 `Middleware` 方法中调用该函数：

```go
func Mail() []queue.Middleware {
	return []queue.Middleware{MailRateLimit, ReleaseOnError}
}

func (j SendNewsletter) Middleware() []queue.Middleware {
	return Mail()
}
```

任务的 [`Timeout`](#job-options) 会同时应用于其中间件和 `Handle`。只要任务执行，中间件就会运行，包括在 `sync` 连接上、使用 `DispatchSync` 时以及在[测试尝试](#testing-a-job)中。

<a id="job-chains" name="job-chains"></a>
## 任务链

任务链允许你指定一系列按顺序依次运行的任务。例如，在播客上线前，应用先处理音频，然后优化音频，最后发布播客。只有在前一个任务成功后，才会分发下一个任务；如果其中任意一个任务失败，链中其余的任务将不会运行。按顺序将任务传给 `queue.NewChain` 并分发该任务链：

```go
func Publish(r *web.Request) *web.Response {
	podcast, err := model.FromRoute[models.Podcast](r, "podcast")
	if err != nil {
		return web.Fail(err)
	}

	_, err = queue.NewChain(
		jobs.ProcessPodcast{PodcastID: podcast.ID},
		jobs.OptimizePodcast{PodcastID: podcast.ID},
		jobs.ReleasePodcast{PodcastID: podcast.ID},
	).Dispatch(r)
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

如果你只能在运行时确定任务链中的任务，可以使用任务链的 `Then` 方法追加更多任务，该方法会返回一个在末尾添加了新任务的任务链副本。例如，以下处理器仅在播客尚未转录时才添加一个转录步骤：

```go
chain := queue.NewChain(jobs.ProcessPodcast{PodcastID: podcast.ID})
if !podcast.Transcribed {
	chain = chain.Then(jobs.TranscribePodcast{PodcastID: podcast.ID})
}

_, err := chain.Then(jobs.ReleasePodcast{PodcastID: podcast.ID}).Dispatch(r)
```

每个任务都会保留各自配置的[选项](#job-options)，因此在任务链继续之前，它会先按自身规则进行重试。[自我释放](#releasing-deleting-and-failing)的任务会暂停任务链直到其成功，而自我删除的任务则会让任务链继续执行。由于[模型对应的数据行不存在](#models-in-jobs)而被删除的任务会直接终止任务链，不再运行后续任务。

默认情况下，任务链中的每个任务都会使用各自的连接和队列。要将任务链中的所有任务发送到同一连接或队列，可以在 `Dispatch` 之前链式调用 `OnConnection`、`OnQueue`、`Delay` 或 `DelayUntil`。`Delay` 会延迟任务链中的第一个任务：

```go
_, err := queue.NewChain(
	jobs.ProcessPodcast{PodcastID: podcast.ID},
	jobs.OptimizePodcast{PodcastID: podcast.ID},
).
	OnConnection("redis").
	OnQueue("podcasts").
	Dispatch(r)
```

> [!NOTE]
> 请将任务链中的每个任务都设计为幂等的。如果某个任务执行成功，但工作进程未能将任务链中的下一个任务入队，工作进程将会重试该已完成的任务。

<a id="adding-jobs-to-the-chain" name="adding-jobs-to-the-chain"></a>
### 向任务链中添加任务

正在运行的任务可以通过其[执行尝试（attempt）](#inside-a-job)向当前活跃的任务链中添加更多任务。`PrependToChain` 会插入一个或多个任务使其紧接着立即运行，而 `AppendToChain` 则将它们添加到任务链末尾：

```go
func (j ProcessPodcast) Handle(ctx context.Context) error {
	// ...

	attempt := queue.AttemptOf(ctx)

	// Run next...
	attempt.PrependToChain(TranscribePodcast{PodcastID: j.PodcastID})

	// Run at the end of the chain...
	attempt.AppendToChain(
		NotifyHosts{PodcastID: j.PodcastID},
		UpdatePodcastFeed{PodcastID: j.PodcastID},
	)

	return nil
}
```

当你向 `PrependToChain` 传入多个任务时，它们会按列出的顺序在任务链中其余任务之前运行。只有在当前任务成功或自我删除时，添加的任务才会被入队。如果当前任务原本不属于任何任务链，添加任务将会开启一条新的任务链。

<a id="chain-failures" name="chain-failures"></a>
### 任务链失败处理

当任务链中的某个任务永久失败时，其余任务将不会运行。要响应任务链失败，可以将一个回调传给任务链的 `Catch`：

```go
_, err := queue.NewChain(
	jobs.ProcessPodcast{PodcastID: podcast.ID},
	jobs.OptimizePodcast{PodcastID: podcast.ID},
).
	Catch(jobs.PodcastFailed{PodcastID: podcast.ID}).
	Dispatch(r)
```

与任务一样，回调也是一个结构体，Laravel 会将其与任务链一起存储，直到工作进程需要使用它，因此请将每个回调与任务一同列在 `jobs.All` 中。为其定义一个接收失败错误的 `Catch` 方法：

```go
// jobs/podcast_failed.go
package jobs

import (
	"context"

	"go.laravel.com/db"
)

type PodcastFailed struct {
	PodcastID int64
}

func (c PodcastFailed) Catch(ctx context.Context, err error) error {
	_, updateErr := db.Table("podcasts").
		WhereEq("id", c.PodcastID).
		Update(ctx, db.Values{"failure": err.Error()})

	return updateErr
}
```

工作进程会在运行失败任务的 [`Failed` 方法](#handling-failures)之前立即调用 `Catch`。由于回调是内联运行的，而不是作为队列任务运行，因此它们不会被重试，工作进程会记录回调返回的任何错误。如果回调引用的某个模型数据行已被删除，工作进程会跳过该回调，除非其 `JobOptions` 方法设置了 `FailWhenMissingModels`，此时工作进程会改为记录一条 `*queue.MissingModelsError`。对于耗时较长或需要可重试的清理操作，请改为在回调中分发一个任务。

如果你之后[重试了该失败任务](#failed-jobs)且任务成功，任务链会从剩余任务处继续执行。

<a id="job-batches" name="job-batches"></a>
## 任务批处理

Laravel 的任务批处理功能允许你并行执行一组任务，并在整个批次全部完成后运行回调。例如，如果用户上传了一个包含 300 个联系人的 CSV 文件，你可以将导入拆分为三个各处理 100 行的任务，通过多个工作进程并发处理它们，并在三个任务全部完成后将导入标记为已完成。

将任务传给 `queue.NewBatch` 并分发该批次。这里，`ImportCsv` 是一个用于导入指定行范围的任务：

```go
func Start(r *web.Request) *web.Response {
	importID, err := r.PathInt("import")
	if err != nil {
		return web.Fail(err)
	}

	batchID, err := queue.NewBatch(
		jobs.ImportCsv{ImportID: importID, From: 1, To: 100},
		jobs.ImportCsv{ImportID: importID, From: 101, To: 200},
		jobs.ImportCsv{ImportID: importID, From: 201, To: 300},
	).
		Name("Import CSV").
		Then(jobs.ImportFinished{ImportID: importID}).
		Catch(jobs.ImportFinished{ImportID: importID}).
		Dispatch(r)
	if err != nil {
		return web.Fail(err)
	}

	return web.Redirect(fmt.Sprintf("/imports/%d/batches/%s", importID, batchID))
}
```

`Dispatch` 会存储该批次、分发其中的每个任务，并返回该批次的 `queue.BatchID`，你可以使用它来[检查批次进度](#inspecting-batches)。批次中的任务可以按任意顺序完成。要为批次中的每个任务指定队列路由或延迟，可以在 `Dispatch` 之前链式调用 `OnConnection`、`OnQueue`、`Delay` 或 `DelayUntil`，例如 `queue.NewBatch(...).OnQueue("imports").Dispatch(r)`。

<a id="the-batches-tables" name="the-batches-tables"></a>
### 批处理数据表

Laravel 通过两张数据库表 `job_batches` 和 `job_batch_jobs` 来追踪批次进度。应用的 `create_jobs_table` 数据库迁移会使用 `queue.CreateTables(ctx)` 将它们与[任务表](#the-jobs-table)一同创建，因此在分发第一个批次之前，请先运行数据库迁移。

无论任务由哪种队列驱动运行，批次记录都会存储在你的默认数据库连接中。

<a id="batch-callbacks" name="batch-callbacks"></a>
### 批处理回调

你可以为批次生命周期中的三个阶段注册[回调](#chain-failures)。与任务链的回调一样，它们也是列在 `jobs.All` 中的结构体，工作进程会调用与对应阶段同名的方法：

| 方法 | 调用时机 |
| --- | --- |
| `Then(ctx context.Context) error` | 批次中的所有任务均成功时 |
| `Catch(ctx context.Context, err error) error` | 批次中首个任务永久失败时 |
| `Finally(ctx context.Context) error` | 所有任务均已结束时（无论成功、失败还是被跳过） |

例如，以下回调会将导入标记为已完成或记录失败原因：

```go
// jobs/import_finished.go
package jobs

import (
	"context"

	"go.laravel.com/db"
)

type ImportFinished struct {
	ImportID int64
}

func (c ImportFinished) Then(ctx context.Context) error {
	_, err := db.Table("imports").
		WhereEq("id", c.ImportID).
		Update(ctx, db.Values{"completed": true})

	return err
}

func (c ImportFinished) Catch(ctx context.Context, err error) error {
	_, updateErr := db.Table("imports").
		WhereEq("id", c.ImportID).
		Update(ctx, db.Values{"failure": err.Error()})

	return updateErr
}
```

当回调需要获取批次的任务计数（例如记录有多少个任务失败）时，其方法还可以在 `ctx` 之后接收一个 `*queue.Batch` 参数。该批次对象反映了回调运行那一刻的状态：

```go
func (c ImportFinished) Finally(ctx context.Context, batch *queue.Batch) error {
	slog.InfoContext(ctx, "import finished",
		"import", c.ImportID,
		"jobs", batch.TotalJobs,
		"failed", batch.FailedJobs,
	)

	return nil
}
```

任务链的回调没有所属批次，因此接收 `*queue.Batch` 参数的 `Catch` 方法在任务链中会收到 nil。你可以多次调用 `Then`、`Catch` 和 `Finally` 来注册更多回调。

<a id="chains-and-batches" name="chains-and-batches"></a>
### 任务链与批处理结合

一个批次中可以包含[任务链](#job-chains)。每条任务链中的任务会依次执行，同时与批次中的其他任务项并行运行：

```go
_, err := queue.NewBatch(
	queue.NewChain(jobs.ReleasePodcast{PodcastID: 1}, jobs.SendReleaseNotification{PodcastID: 1}),
	queue.NewChain(jobs.ReleasePodcast{PodcastID: 2}, jobs.SendReleaseNotification{PodcastID: 2}),
).Then(jobs.ReleaseFinished{}).Dispatch(r)
```

批次也可以作为任务链中的一个步骤。当批次中的所有任务都完成后，任务链才会继续向下推进：

```go
_, err := queue.NewChain(
	jobs.FlushPodcastCache{},
	queue.NewBatch(jobs.ReleasePodcast{PodcastID: 1}, jobs.ReleasePodcast{PodcastID: 2}),
	queue.NewBatch(
		jobs.SendReleaseNotification{PodcastID: 1},
		jobs.SendReleaseNotification{PodcastID: 2},
	),
).Dispatch(r)
```

如果该批次被取消（例如其中某个任务失败），外层的任务链也会随之停止。

<a id="adding-jobs-and-cancelling-batches" name="adding-jobs-and-cancelling-batches"></a>
### 向批次添加任务与取消批次

批次中的任务可以通过其[执行尝试（attempt）](#inside-a-job)向所属批次添加更多任务。对于大型导入任务，你的处理器可以先分发一个仅包含单个启动任务的批次，让它在后台拆分文件，而不必在 HTTP 请求期间构建成千上万个任务：

```go
// jobs/split_import.go
package jobs

import (
	"context"

	"go.laravel.com/db"
	"go.laravel.com/queue"
)

type SplitImport struct {
	ImportID int64
}

func (j SplitImport) Handle(ctx context.Context) error {
	total, err := db.Table("imports").WhereEq("id", j.ImportID).Value[int64](ctx, "total_rows")
	if err != nil {
		return err
	}

	attempt := queue.AttemptOf(ctx)
	for from := int64(1); from <= total; from += 100 {
		attempt.AddToBatch(ImportCsv{ImportID: j.ImportID, From: from, To: from + 99})
	}

	return nil
}
```

在所有新添加的任务也都完成之前，批次会保持开启状态。要在任务内部取消批次，请调用 `attempt.CancelBatch()`；工作进程会跳过所有剩余的待处理任务，且批次的 `Then` 回调不会运行。在任务外部，可以使用 `queue.CancelBatch(ctx, batchID)` 来取消批次。

<a id="inspecting-batches" name="inspecting-batches"></a>
### 检查批次状态

使用 `queue.FindBatch` 可以根据 ID 查找批次并报告其进度（例如展示在导入页面上）。如果不存在匹配的批次，它会返回 false：

```go
func Show(r *web.Request) *web.Response {
	batch, ok, err := queue.FindBatch(r, queue.BatchID(r.PathValue("batch")))
	switch {
	case err != nil:
		return web.Fail(err)
	case !ok:
		return web.Abort(http.StatusNotFound)
	}

	return web.JSON(batch)
}
```

`*queue.Batch` 在编码为 JSON 时会连同其字段一起输出 `processed_jobs` 和 `progress`，因此你可以直接将它返回给轮询进度条的页面。它包含 `TotalJobs`、`PendingJobs` 和 `FailedJobs` 字段，并提供返回 0 到 100 百分比的 `Progress()` 方法，以及 `Finished()` 和 `Cancelled()` 方法。

<a id="batch-failures" name="batch-failures"></a>
### 批处理失败处理

默认情况下，当批次中的任意任务永久失败时，Laravel 会取消该批次、调用其 `Catch` 回调并跳过其余任务。如果希望在部分任务失败时仍继续处理剩余任务（例如在导入时保留所有成功导入的数据行），请调用 `AllowFailures`：

```go
_, err := queue.NewBatch(importJobs).
	AllowFailures().
	Catch(jobs.ImportFinished{ImportID: importID}).
	Dispatch(r)
```

启用 `AllowFailures` 后，`Catch` 回调会在首次发生失败时运行，而 `Then` 回调仅在所有失败任务均被重试并成功后才会运行。你可以使用 `queue:retry-batch` 重试批次中的所有失败任务。未启用 `AllowFailures` 的批次会在首次失败时被取消，无法通过这种方式重试：

```shell
laravel queue:retry-batch 01a1cd68-56b9-78a0-97cb-35ffb6a41b05
```

被重试的任务可能会向已完成的批次添加新任务，或者恢复其任务链。在这种情况下，批次会保持开启状态直到这些任务完成，然后再次运行其 `Finally` 回调，因此请务必将 `Finally` 回调编写为幂等的。
<a id="pruning-batches" name="pruning-batches"></a>
### 清理批处理

已完成的批处理记录会保留在数据库中，直到你将其清理。`queue:prune-batches` 会移除已完成超过 24 小时的批处理。传入 `--hours` 可将其保留更长时间，并在 `commands/schedule.go` 中每日[调度](/go/docs/0.x/scheduling)执行该命令：

```go
func Schedule(ctx context.Context, s *schedule.Schedule) {
	s.Command("queue:prune-batches --hours=48").Daily()
}
```

传入 `--unfinished=N` 可同时清理超过 `N` 小时未完成的批处理，传入 `--cancelled=N` 则用于清理已取消的批处理。请仅清理你不再计划重试的未完成批处理，因为一旦删除，其回调将永远不会运行。

<a id="running-the-worker" name="running-the-worker"></a>
## 运行工作进程

使用 `queue:work` 命令启动队列工作进程，即可开始处理队列中的任务：

```shell
laravel queue:work
```

工作进程会持续运行直到你手动停止，期间会输出每个任务的名称（不含前导 `app/`）、执行结果和耗时：

```text
◆ jobs.ProcessPodcast  412.4ms
▲ jobs.SendInvoice retrying  18.2ms
  the payment service timed out
```

由于工作进程是长期运行的进程，在重启之前，它们会一直运行启动时加载的代码。在本地开发期间，你可以使用 `npm run dev` 来替代单独管理一个工作进程终端。它会同时启动 Web 服务器、队列工作进程、调度器和 Vite 开发服务器，并在你的 Go 代码或 `.env` 文件发生变更时自动重启服务器和工作进程：

```shell
npm run dev
```

<a id="worker-options" name="worker-options"></a>
### 工作进程选项

默认情况下，工作进程会处理默认连接上的默认队列。你可以传入特定的连接名称，或按优先级顺序列出多个队列。列出多个队列时，工作进程会先清空高优先级队列中的任务，再从低优先级队列中拉取任务：

```shell
laravel queue:work redis
laravel queue:work --queue=high,default
```

| 选项 | 说明 | 默认值 |
| --- | --- | --- |
| `CONNECTION` | 要处理的队列连接 | 默认连接 |
| `--queue=high,default` | 按优先级顺序处理的队列 | 该连接的默认队列 |
| `--concurrency=4` | 并发处理的任务数量 | `1` |
| `--sleep=3` | 没有可用任务时再次轮询前的等待秒数 | `3` |
| `--max-jobs=1000` | 处理完指定数量的任务后退出 | 无限制 |
| `--max-time=3600` | 运行指定秒数后退出 | 无限制 |
| `--stop-when-empty` | 当所有受监控的队列为空时退出 | 关闭 |

在退出之前，工作进程会先完成所有正在执行中的任务。

<a id="worker-concurrency" name="worker-concurrency"></a>
### 工作进程并发

要在单个工作进程内并发处理多个任务，请传入 `--concurrency`：

```shell
laravel queue:work --concurrency=8
```

每个任务都会在独立的 goroutine 中运行，因此并发模式最适合耗时主要用于等待网络或数据库响应的任务。你也可以在一台或多台服务器上运行多个工作进程；每个任务只会被一个工作进程领取。

<a id="running-workers-in-production" name="running-workers-in-production"></a>
### 在生产环境中运行工作进程

在生产环境中，请使用进程管理器（如 systemd 或 Supervisor）来运行队列工作进程，以便它们在退出时能够自动重启：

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

当工作进程收到 `SIGTERM` 信号时，它会停止领取新任务，并等待正在执行中的任务完成。请将进程管理器的停止超时时间设置为最长任务 `Timeout` 的两倍以上，这样在最后一次尝试中超时的任务仍有时间执行其 `Failed` 方法。

如果工作进程被强行终止或其所在服务器崩溃，另一个工作进程大约会在一分钟后重新领取其正在执行中的任务。被中断的那次运行计为一次尝试。

<a id="laravel-cloud-workers" name="laravel-cloud-workers"></a>
### 在 Laravel Cloud 上运行工作进程

使用[托管队列](#laravel-cloud)部署到 [Laravel Cloud](https://laravel.com/cloud) 时，你无需配置 systemd 或 Supervisor，也无需手动调整工作进程集群的规模。Laravel Cloud 会持续监控你的队列，并根据队列深度、任务延迟和吞吐量自动扩缩工作进程并发数。

在流量高峰期间，Laravel Cloud 会启动额外的工作进程，在等待时间积压之前消化任务堆积。当队列空闲时，工作进程可缩容至零，因此你无需在流量波峰之间为空闲计算资源付费。每次部署时工作进程也会自动滚动更新，同时 Laravel Cloud 控制台会实时显示队列深度、吞吐量和失败的任务。

<a id="restarting-workers" name="restarting-workers"></a>
### 重启工作进程

由于工作进程会持续运行启动时加载的代码，因此每次部署时都应重启它们。运行 `queue:restart` 会向所有正在运行的工作进程发送信号，通知它们完成当前任务后优雅退出，从而让进程管理器使用新版本重新启动它们：

```shell
laravel queue:restart
```

重启信号通过默认的[缓存](/go/docs/0.x/cache)存储进行协调，因此请使用 `database` 或 `redis` 等共享存储。

<a id="pausing-queues" name="pausing-queues"></a>
### 暂停队列

若要在不关闭工作进程的情况下阻止其从特定队列领取任务（例如在维护期间），可以暂停该队列。通过 `connection:queue` 指定目标，或仅传入队列名称以指向默认连接：

```shell
laravel queue:pause database:emails
laravel queue:pause emails
```

工作进程会完成所有已在运行的任务，并将已暂停队列上的新任务保留不动，直到你使用 `queue:continue` 恢复该队列：

```shell
laravel queue:continue database:emails
```

向 `queue:pause` 或 `queue:continue` 传入 `--all` 可暂停或恢复所有连接上的全部队列。与 `queue:restart` 一样，暂停状态通过默认缓存存储进行共享。

<a id="counting-jobs" name="counting-jobs"></a>
### 统计任务数量

要监控队列深度，可在应用的队列上调用 `Sizes`，例如在定时健康检查中调用它，以便在队列发生积压时向你发出告警：

```go
sizes, ok, err := queue.From(ctx).Sizes(ctx, "database", "emails")
if err != nil {
	return err
}

if ok {
	slog.InfoContext(ctx, "emails",
		"pending", sizes.Pending,
		"running", sizes.Reserved,
		"total", sizes.Total(),
	)
}
```

`Pending` 表示已准备好运行的任务数，`Delayed` 表示正在等待延迟结束的任务数，`Reserved` 表示当前正在处理的任务数。对于无法统计任务数量的驱动，`ok` 为 false。

<a id="failed-jobs" name="failed-jobs"></a>
## 失败的任务

事情并不总是按计划进行。当任务永久失败时，Laravel 会将其记录在 `failed_jobs` 表中。运行 `queue:failed` 可查看失败的任务，结果按最近失败的优先排序：

```shell
laravel queue:failed
```

要重试失败的任务，请将其 ID 传入 `queue:retry`，或传入 `all` 以重试所有失败的任务。重试的任务会被重新推送回其原始连接和队列，并重置尝试次数：

```shell
laravel queue:retry 01a1cd68-56b9-7d71-b378-e1ee2d238aa1
laravel queue:retry all
```

要删除单个失败的任务，请将其 ID 传入 `queue:forget`。要清空整张表，请运行 `queue:flush`，或传入 `--hours=48` 仅删除 48 小时前失败的任务。你可以[调度](/go/docs/0.x/scheduling) `queue:flush` 以使该表保持在可控大小：

```shell
laravel queue:forget 01a1cd68-56b9-7d71-b378-e1ee2d238aa1
laravel queue:flush --hours=48
```

要删除队列中所有待处理的任务（例如误入队列的邮件），请运行 `queue:clear`：

```shell
laravel queue:clear database --queue=emails
```

> [!NOTE]
> 使用 [Laravel Cloud 托管队列](#laravel-cloud)时，永久失败的任务会追踪记录在 Laravel Cloud 控制台中，而不是数据库的 `failed_jobs` 表里。你可以直接从控制台查看错误详情和载荷、重试单个或批量失败的任务以及删除失败记录，无需在服务器上执行命令。

<a id="events" name="events"></a>
## 事件

工作进程在处理任务时会分发[事件](/go/docs/0.x/events)，以便你记录任务耗时或将失败的任务上报到自己的服务中。`queue.JobProcessed` 和 `queue.JobFailed` 都包含一个类型为 `queue.JobInfo` 的 `Job` 字段，用于描述任务信息：包括 `ID`、`Name`、`Connection`、`Queue` 以及从 1 开始计数的 `Attempt` 尝试次数。

每次尝试结束后都会触发 `JobProcessed`，并附带 `Duration` 和 `Outcome`，其中 `Outcome` 的取值为 `queue.Succeeded`、`queue.Released`、`queue.Deleted`、`queue.Debounced`、`queue.MissingModels`、`queue.Retrying` 或 `queue.Failed` 之一。如果工作进程因为[模型的数据库行已被删除](#models-in-jobs)而删除了某个任务，它会报告 `queue.MissingModels`，因此你可以统计这些任务或为其触发告警，而无需将其标记为失败。例如，下面这个监听器会在任务耗时超过 30 秒时记录一条警告日志：

```go
// listeners/warn_about_slow_jobs.go
package listeners

import (
	"context"
	"log/slog"
	"time"

	"go.laravel.com/queue"
)

func WarnAboutSlowJobs(ctx context.Context, e queue.JobProcessed) error {
	if e.Duration > 30*time.Second {
		slog.WarnContext(ctx, "slow job",
			"job", e.Job.Name,
			"queue", e.Job.Queue,
			"duration", e.Duration,
		)
	}

	return nil
}
```

在 `listeners.All` 中通过 `laravel.Listen(WarnAboutSlowJobs)` 注册该监听器。工作进程不会等待这些监听器执行完成，因此会直接将它们返回的任何错误写入日志。

当任务永久失败时，在其 `Failed` 方法运行之后会触发 `JobFailed`。由于工作进程已经会记录失败的任务，因此当你需要自定义告警或指标统计时，可以监听 `JobFailed`。除 `Job` 之外，它还提供了 `Err`，你可以使用 `errors.AsType` 或 `errors.Is` 对其进行检查：

```go
func NotifyOnJobFailure(ctx context.Context, e queue.JobFailed) error {
	reason := "failed"
	if _, ok := errors.AsType[*queue.TimeoutError](e.Err); ok {
		reason = "timed out"
	} else if _, ok := errors.AsType[*queue.MissingModelsError](e.Err); ok {
		reason = "lost its models"
	}

	slog.ErrorContext(ctx, "job "+reason,
		"id", e.Job.ID,
		"job", e.Job.Name,
		"queue", e.Job.Queue,
		"attempt", e.Job.Attempt,
		"error", e.Err,
	)

	return nil
}
```

可以在 `Err` 上匹配的常见错误类型包括：

| 错误类型 | 原因 |
| --- | --- |
| `*queue.TimeoutError` | 该次尝试超出了任务配置的 `Timeout` |
| `*queue.MissingModelsError` | 在带有 `FailWhenMissingModels` 的任务运行之前，某个[模型字段](#models-in-jobs)对应的数据库行已被删除 |
| `*queue.PanicError` | 任务发生了 panic |
| `*rate.TooManyAttemptsError` | 被限流的任务在其 `RetryFor` 时间窗口到期前未能运行 |
| 应用错误 | 从 `Handle` 返回或传入 `queue.Fail(err)` 的任何错误 |

`sync` 连接和 `DispatchSync` 不会分发这些事件。

<a id="writing-a-driver" name="writing-a-driver"></a>
## 编写驱动

扩展包可以通过添加自定义驱动来支持更多队列后端，例如 Cloudflare Queues。实现 `queue.Driver` 以推送、预留（reserve）和清空任务，并实现 `queue.Reserved` 来管理每个已预留任务的租约与完成状态。Laravel 的工作进程会负责处理重试、超时和失败任务记录，并按照 `queue.Lease` 时长每隔 `queue.Heartbeat` 续期一次活跃的预留，因此驱动只需管理任务的存储与预留即可。

下面是一个针对 Cloudflare Queues HTTP 拉取 API 的示例驱动，它使用了 Laravel 的 [HTTP 客户端](/go/docs/0.x/http-client)：

```go
// cloudflare/driver.go
package cloudflare

import (
	"context"
	"fmt"
	"time"

	"go.laravel.com/httpclient"
	"go.laravel.com/queue"
)

type Driver struct {
	accountID string
	token     string
	http      *httpclient.Client
}

func New(accountID, token string) *Driver {
	return &Driver{accountID: accountID, token: token, http: httpclient.New(httpclient.Options{})}
}

func (d *Driver) queueAPI(queue string) *httpclient.Client {
	endpoint := fmt.Sprintf(
		"https://api.cloudflare.com/client/v4/accounts/%s/queues/%s",
		d.accountID,
		queue,
	)

	return d.http.
		BaseURL(endpoint).
		Token(d.token).
		AcceptJSON().
		EnsureSuccessful()
}

type pullResult struct {
	Result struct {
		Messages []struct {
			Body     string `json:"body"`
			Attempts int    `json:"attempts"`
			LeaseID  string `json:"lease_id"`
		} `json:"messages"`
	} `json:"result"`
}

type ackResult struct {
	Result struct {
		AckCount   int `json:"ackCount"`
		RetryCount int `json:"retryCount"`
	} `json:"result"`
}

func (d *Driver) Push(ctx context.Context, queue string, payload []byte, delay time.Duration) error {
	_, err := d.queueAPI(queue).
		JSON(map[string]any{
			"body":          string(payload),
			"content_type":  "text",
			"delay_seconds": int(delay.Seconds()),
		}).
		Post(ctx, "/messages")

	return err
}

func (d *Driver) Reserve(ctx context.Context, queues []string) (queue.Reserved, error) {
	for _, name := range queues {
		res, err := d.queueAPI(name).
			JSON(map[string]any{
				"batch_size":            1,
				"visibility_timeout_ms": queue.Lease.Milliseconds(),
			}).
			Post(ctx, "/messages/pull")
		if err != nil {
			return nil, err
		}

		pulled, err := res.JSON[pullResult]()
		if err != nil {
			return nil, err
		}

		if len(pulled.Result.Messages) > 0 {
			message := pulled.Result.Messages[0]

			return &Job{
				driver:   d,
				queue:    name,
				payload:  []byte(message.Body),
				attempts: message.Attempts,
				leaseID:  message.LeaseID,
			}, nil
		}
	}

	return nil, nil
}

func (d *Driver) Clear(ctx context.Context, queue string) (int64, error) {
	_, err := d.queueAPI(queue).
		JSON(map[string]any{"delete_messages_permanently": true}).
		Post(ctx, "/purge")

	return 0, err
}

type Job struct {
	driver   *Driver
	queue    string
	payload  []byte
	attempts int
	leaseID  string
}

func (j *Job) Queue() string   { return j.queue }
func (j *Job) Payload() []byte { return j.payload }
func (j *Job) Attempts() int   { return j.attempts }

func (j *Job) Renew(ctx context.Context) (bool, error) {
	// Cloudflare Queues sets the visibility window on pull rather than renewing per lease...
	return true, nil
}

func (j *Job) Delete(ctx context.Context) (bool, error) {
	acked, err := j.ack(ctx, map[string]any{
		"acks": []map[string]any{{"lease_id": j.leaseID}},
	})

	return acked.Result.AckCount > 0, err
}

func (j *Job) Release(ctx context.Context, delay time.Duration) (bool, error) {
	acked, err := j.ack(ctx, map[string]any{
		"retries": []map[string]any{{
			"lease_id":      j.leaseID,
			"delay_seconds": int(delay.Seconds()),
		}},
	})

	return acked.Result.RetryCount > 0, err
}

func (j *Job) ack(ctx context.Context, body map[string]any) (ackResult, error) {
	res, err := j.driver.queueAPI(j.queue).JSON(body).Post(ctx, "/messages/ack")
	if err != nil {
		return ackResult{}, err
	}

	return res.JSON[ackResult]()
}
```

如果预留已过期且另一个工作进程领取了该任务，请从 `Renew`、`Delete` 或 `Release` 返回 false，以告知当前工作进程停止操作该任务。你还可以实现 `queue.BulkPusher` 以支持批量推送、实现 `queue.Sizer` 以报告 `queue.Sizes`，如果你的后端本身会记录失败的任务，还可以在已预留任务上实现 `queue.Failer`。

在 `bootstrap/app.go` 中选项的 `Register` 函数里（或扩展包的 `Register` 方法中）添加一个使用你自定义驱动的连接，并从 `app.Env()` 读取驱动所需的任何配置：

```go
// bootstrap/app.go
Register: func(app *laravel.Registrar) error {
	app.QueueConnection("cloudflare", queue.Connection{
		Driver: cloudflare.New(
			app.Env().String("CLOUDFLARE_ACCOUNT_ID", ""),
			app.Env().String("CLOUDFLARE_API_TOKEN", ""),
		),
		Queue: "emails-queue-id",
	})

	return nil
},
```

设置 `QUEUE_CONNECTION=cloudflare` 即可将其设为默认连接。扩展包可通过 `Registrar.Jobs` 列出其自身的任务类型，与应用的 `Options.Jobs` 并列注册。

为确保你的驱动遵守工作进程所依赖的契约，请在驱动测试中针对真实后端运行 `queuetest.TestDriver`：

```go
func TestTheDriverKeepsTheContract(t *testing.T) {
	driver := cloudflare.New(
		os.Getenv("CLOUDFLARE_ACCOUNT_ID"),
		os.Getenv("CLOUDFLARE_API_TOKEN"),
	)

	queuetest.TestDriver(t, driver)
}
```

> [!NOTE]
> 在应用的整个生命周期内，Laravel 会在每一次分发和每一个工作进程 goroutine 之间共享各连接的驱动值，因此其方法必须是并发安全的。基于 TCP 协议构建的驱动应持有一个连接池或支持重连的客户端，而基于 HTTP 客户端构建的驱动应像示例那样持有一个由 `httpclient.New` 创建的客户端，从而在请求之间复用连接。
<a id="testing" name="testing"></a>
## 测试

测试派发任务的代码时，你通常希望在不实际执行任务的情况下验证正确的任务已被推入队列，然后再单独测试任务的逻辑。

在测试中，Laravel 默认会将所有任务路由到 `sync` 连接，即使任务、任务链、批处理或队列通知指定了其他连接也是如此。除非你模拟（fake）队列，否则派发的任务会立即执行。要[针对真实队列进行测试](#testing-the-worker)，请使用 `laraveltest.Queue` 为测试指定一个队列连接。

<a id="faking-the-queue" name="faking-the-queue"></a>
### 模拟队列

使用测试客户端调用 `queuetest.New`，即可在不推送也不执行任务的情况下拦截派发的任务，随后针对返回的模拟对象进行断言：

```go
package feature_test

import (
	"net/url"
	"testing"

	"go.laravel.com/model"
	"go.laravel.com/queuetest"

	"app/jobs"
	"app/models"
	"app/tests"
)

func TestUploadingAPodcastQueuesItForProcessing(t *testing.T) {
	client := tests.New(t)
	queued := queuetest.New(client)

	client.Post("/podcasts", url.Values{"title": {"Episode 1"}}).AssertRedirect("/podcasts")

	podcast, err := model.Query[models.Podcast]().WhereEq("title", "Episode 1").First(client.Context())
	if err != nil {
		t.Fatal(err)
	}

	queued.AssertPushed[jobs.ProcessPodcast]()
	queued.AssertPushedTimes[jobs.ProcessPodcast](1)

	queued.AssertPushed(func(job queuetest.Job[jobs.ProcessPodcast]) bool {
		return job.Job.PodcastID == podcast.ID && job.Delay == 0
	})
}
```

匹配函数会接收一个 `queuetest.Job`，其中 `Job` 字段保存着任务本身，同时还包含 `ID`、`Connection`、`Queue` 和 `Delay`。`Connection` 反映的是派发时请求的连接，而 `Delay` 的类型为 `time.Duration`，因此你可以直接进行比较，例如 `job.Delay == 10*time.Minute`。你还可以使用 `AssertNotPushed[T]()`（它接收相同的可选匹配函数）和 `AssertNothingPushed()` 进行断言，而 `Pushed[T]()` 会返回指定类型的已记录任务。

队列模拟器会遵循数据库事务，仅在事务提交后记录任务。它还会像真实队列一样对每个任务进行存储和回读，因此无法被队列存储的任务会立即导致你的测试失败。

若只想模拟特定任务类型，或模拟除特定任务外的所有任务，请传入 `queuetest.Only` 或 `queuetest.Except` 并提供每种类型的值。未被模拟的任务会正常派发：

```go
queued := queuetest.New(client, queuetest.Only(jobs.ProcessPodcast{}))
queued := queuetest.New(client, queuetest.Except(jobs.SendInvoice{}))
```

<a id="testing-a-job" name="testing-a-job"></a>
### 测试任务

要直接测试任务的 `Handle` 方法，可以使用 `client.Attempt` 执行单次尝试并对结果进行断言。例如，以下测试验证了当上传尚未完成时，[`ProcessPodcast` 任务](#releasing-deleting-and-failing)会释放自身：

```go
func TestUploadingPodcastsAreReleased(t *testing.T) {
	client := tests.New(t)

	podcast := models.Podcast{Title: "Episode 1"}
	if err := model.Create(client.Context(), &podcast); err != nil {
		t.Fatal(err)
	}

	client.Attempt(jobs.ProcessPodcast{PodcastID: podcast.ID}).
		AssertReleasedAfter(30 * time.Second)
}
```

该任务会像在工作进程上一样依次经过其[中间件](#job-middleware)，并访问测试应用中的[服务](#services-in-jobs)。若要在不向任何人实际扣款的情况下测试用于发票扣款的任务，请如[替换依赖](/go/docs/0.x/testing#replacing-dependencies)所示，将计费客户端替换为与模拟服务提供商交互的客户端：

```go
client := tests.New(t)
services.From(client.Context()).Billing = fakeBilling

client.Attempt(jobs.ChargeInvoice{InvoiceID: 42}).AssertSucceeded()
```

传入 `queuetest.Number(3)` 可以为 `Number()` 模拟特定的重试次数。可用的结果断言包括 `AssertSucceeded`、`AssertReleased`、`AssertReleasedAfter`、`AssertDeleted`、`AssertFailed` 以及 `AssertFailedWith(target)`（使用 `errors.Is` 检查错误）。测试中的尝试只会运行一次，不会重试，也不会调用 `Failed`。

<a id="testing-chains" name="testing-chains"></a>
### 测试任务链

[队列模拟器](#faking-the-queue)会将每条任务链与其第一个任务一起记录。使用 `AssertChained`，并传入第一个任务的类型以及链中每个后续任务类型的值，即可验证任务链的顺序：

```go
queued := queuetest.New(client)

client.Post("/orders/42/ship", nil).AssertRedirect("/orders/42")

queued.AssertChained[jobs.ShipOrder](jobs.RecordShipment{}, jobs.UpdateInventory{})
```

要检查任务链中后续任务的载荷，可以在 `AssertPushed` 内部读取已记录任务的 `Chain` 字段：

```go
queued.AssertPushed(func(job queuetest.Job[jobs.ShipOrder]) bool {
	if len(job.Chain) == 0 {
		return false
	}

	next, ok := job.Chain[0].(jobs.RecordShipment)

	return ok && next.OrderID == 42
})
```

`AssertPushedWithoutChain[T]()` 用于检查某个任务是否是独立派发的，后面没有跟随任务链。

要测试[动态修改其任务链](#adding-jobs-to-the-chain)的任务，请使用 [`client.Attempt`](#testing-a-job) 运行该任务，并按执行顺序传入每个已添加任务类型的值来调用 `AssertChained`。结果的 `Chained` 字段保存了这些已添加任务本身，因此你可以检查它们的字段：

```go
client.Attempt(jobs.ProcessPodcast{PodcastID: podcast.ID}).
	AssertSucceeded().
	AssertChained(jobs.TranscribePodcast{}, jobs.NotifyHosts{}, jobs.UpdatePodcastFeed{})
```

<a id="testing-batches" name="testing-batches"></a>
### 测试批处理

[队列模拟器](#faking-the-queue)会拦截已派发的批处理，而不会写入批处理数据表或执行其中的任务。可以使用 `AssertBatched` 对已派发的批处理进行断言：

```go
queued := queuetest.New(client)

client.Post("/imports/7/start", nil)

queued.AssertBatched(func(batch queue.Batched) bool {
	if batch.Name != "Import CSV" || len(batch.Jobs) != 3 {
		return false
	}

	first, ok := batch.Jobs[0].(jobs.ImportCsv)

	return ok && first.From == 1 && first.To == 100
})
```

在匹配函数内部，你还可以检查批处理的 `Then`、`Catch` 和 `Finally` 回调以及 `AllowFailures`。调用 `queued.AssertBatchCount(n)` 可检查共派发了多少个批处理，或调用 `queued.AssertNothingBatched()` 来验证没有派发任何批处理。

由于模拟器不会运行批处理回调，你可以通过传入 `client.Context()` 直接调用回调方法来测试它；如果该方法需要接收一个 `*queue.Batch`，可以自行构建一个：

```go
batch := &queue.Batch{TotalJobs: 3}

if err := (jobs.ImportFinished{ImportID: 7}).Finally(client.Context(), batch); err != nil {
	t.Fatal(err)
}
```

要测试向所属批处理添加任务或取消批处理的任务，请向 `client.Attempt` 传入 `queuetest.InBatch()`，然后读取结果的 `AddedToBatch` 字段或调用 `AssertBatchCancelled()`。例如，以下测试检查了 [`SplitImport`](#adding-jobs-and-cancelling-batches) 会为包含 300 行的导入添加三个任务，以及当导入已被删除时 `ImportCsv` 会取消其批处理：

```go
// Import 7 has 300 rows...

result := client.Attempt(jobs.SplitImport{ImportID: 7}, queuetest.InBatch()).AssertSucceeded()

if len(result.AddedToBatch) != 3 {
	t.Fatalf("SplitImport added %d jobs, want 3", len(result.AddedToBatch))
}

client.Attempt(jobs.ImportCsv{ImportID: 404, From: 1, To: 100}, queuetest.InBatch()).
	AssertBatchCancelled()
```

<a id="testing-the-worker" name="testing-the-worker"></a>
### 测试工作进程

要对任务进行端到端测试，请在测试数据库中运行数据库迁移，并使用 `laraveltest.Queue` 将任务发送到 `database` 连接。这样任务在派发时不会立即运行，而是在 `jobs` 表中等待，直到测试运行工作进程为止：

```go
func TestQueuedPodcastsAreProcessed(t *testing.T) {
	client := tests.New(t, laraveltest.Queue("database"))

	if _, err := queue.Dispatch(client.Context(), jobs.ProcessPodcast{PodcastID: 42}); err != nil {
		t.Fatal(err)
	}

	client.Command("queue:work --stop-when-empty").AssertSuccessful()
	client.AssertDatabaseCount("jobs", 0)
}
```
