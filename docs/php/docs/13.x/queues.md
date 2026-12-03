# 队列

- [简介](#introduction)
    - [连接与队列的区别](#connections-vs-queues)
    - [驱动说明与前置条件](#driver-prerequisites)
- [创建任务](#creating-jobs)
    - [生成任务类](#generating-job-classes)
    - [类结构](#class-structure)
    - [唯一任务](#unique-jobs)
    - [防抖任务](#debounced-jobs)
    - [加密任务](#encrypted-jobs)
- [任务中间件](#job-middleware)
    - [限流](#rate-limiting)
    - [防止任务重叠](#preventing-job-overlaps)
    - [异常节流](#throttling-exceptions)
    - [释放任务](#releasing-jobs)
    - [跳过任务](#skipping-jobs)
- [分发任务](#dispatching-jobs)
    - [延迟分发](#delayed-dispatching)
    - [同步分发](#synchronous-dispatching)
    - [批量分发](#bulk-dispatching)
    - [分发前准备任务](#preparing-jobs-before-dispatch)
    - [任务与数据库事务](#jobs-and-database-transactions)
    - [任务链](#job-chaining)
    - [自定义队列和连接](#customizing-the-queue-and-connection)
    - [指定最大尝试次数 / 超时时间](#max-job-attempts-and-timeout)
    - [SQS FIFO 与公平队列](#sqs-fifo-and-fair-queues)
    - [队列故障转移](#queue-failover)
    - [错误处理](#error-handling)
- [任务批处理](#job-batching)
    - [定义可批处理任务](#defining-batchable-jobs)
    - [分发批处理](#dispatching-batches)
    - [任务链与批处理](#chains-and-batches)
    - [向批处理中添加任务](#adding-jobs-to-batches)
    - [检查批处理状态](#inspecting-batches)
    - [取消批处理](#cancelling-batches)
    - [批处理失败](#batch-failures)
    - [清理批处理](#pruning-batches)
    - [在 DynamoDB 中存储批处理](#storing-batches-in-dynamodb)
- [队列化闭包](#queueing-closures)
- [运行队列工作进程](#running-the-queue-worker)
    - [`queue:work` 命令](#the-queue-work-command)
    - [队列优先级](#queue-priorities)
    - [队列工作进程与部署](#queue-workers-and-deployment)
    - [响应工作进程信号](#reacting-to-worker-signals)
    - [任务过期与超时](#job-expirations-and-timeouts)
    - [暂停和恢复队列工作进程](#pausing-and-resuming-queue-workers)
- [Supervisor 配置](#supervisor-configuration)
- [处理失败的任务](#dealing-with-failed-jobs)
    - [失败任务后的清理工作](#cleaning-up-after-failed-jobs)
    - [重试失败的任务](#retrying-failed-jobs)
    - [忽略缺失的模型](#ignoring-missing-models)
    - [清理失败的任务](#pruning-failed-jobs)
    - [在 DynamoDB 中存储失败的任务](#storing-failed-jobs-in-dynamodb)
    - [禁用失败任务存储](#disabling-failed-job-storage)
    - [失败任务事件](#failed-job-events)
- [从队列中清除任务](#clearing-jobs-from-queues)
- [监控队列](#monitoring-your-queues)
- [测试](#testing)
    - [模拟部分任务](#faking-a-subset-of-jobs)
    - [测试任务链](#testing-job-chains)
    - [测试任务批处理](#testing-job-batches)
    - [测试任务与队列交互](#testing-job-queue-interactions)
- [任务事件](#job-events)

<a id="introduction" name="introduction"></a>
## 简介

在构建 Web 应用程序时，你可能会遇到一些在常规 Web 请求中执行耗时过长的任务，例如解析并存储上传的 CSV 文件。值得庆幸的是，Laravel 可以让你轻松创建在后台处理的队列任务。通过将耗时任务转移到队列中，你的应用程序能够以极快的速度响应 Web 请求，从而为用户提供更流畅的体验。

Laravel 队列为多种不同的队列后端提供了统一的队列 API，例如 [Amazon SQS](https://aws.amazon.com/sqs/)、[Redis](https://redis.io)，甚至是关系型数据库。

Laravel 的队列配置选项存储在应用程序的 `config/queue.php` 配置文件中。在该文件中，你可以找到框架内置的每种队列驱动的连接配置，包括数据库、[Amazon SQS](https://aws.amazon.com/sqs/)、[Redis](https://redis.io) 和 [Beanstalkd](https://beanstalkd.github.io/) 驱动，以及一个会立即执行任务的同步驱动（用于开发或测试期间）。此外还包含一个 `null` 队列驱动，用于直接丢弃已入队的任务。

> [!NOTE]
> Laravel Horizon 是专为基于 Redis 的队列打造的美观仪表盘和配置系统。查看完整的 [Horizon 文档](/php/docs/13.x/horizon)了解更多信息。

<a id="connections-vs-queues" name="connections-vs-queues"></a>
### 连接与队列的区别

在开始使用 Laravel 队列之前，理解“连接（connections）”和“队列（queues）”之间的区别非常重要。在 `config/queue.php` 配置文件中有一个 `connections` 配置数组。该选项定义了与后端队列服务（如 Amazon SQS、Beanstalk 或 Redis）的连接。然而，任何一个队列连接都可以拥有多个“队列”，你可以将其理解为不同的待处理任务栈或任务堆。

请注意，`queue` 配置文件中的每个连接配置示例都包含一个 `queue` 属性。这是任务发送到指定连接时默认被分发到的队列。换句话说，如果你在分发任务时没有显式指定要分发到哪个队列，该任务就会被放入连接配置的 `queue` 属性所定义的队列中：

```php
use App\Jobs\ProcessPodcast;

// This job is sent to the default connection's default queue...
ProcessPodcast::dispatch();

// This job is sent to the default connection's "emails" queue...
ProcessPodcast::dispatch()->onQueue('emails');
```

某些应用程序可能永远不需要将任务推送到多个队列，而是倾向于只使用一个简单队列。不过，对于希望按优先级划分或分段处理任务的应用程序来说，将任务推送到多个队列会非常有用，因为 Laravel 队列工作进程允许你按优先级指定要处理的队列。例如，如果你将任务推送到 `high` 队列，你可以运行一个赋予它们更高处理优先级的工作进程：

```shell
php artisan queue:work --queue=high,default
```

<a id="driver-prerequisites" name="driver-prerequisites"></a>
### 驱动说明与前置条件

<a id="database" name="database"></a>
#### 数据库

为了使用 `database` 队列驱动，你需要一张用于保存任务的数据库表。通常情况下，Laravel 默认的 `0001_01_01_000002_create_jobs_table.php` [数据库迁移](/php/docs/13.x/migrations)已包含该表；不过，如果你的应用程序没有包含此迁移，可以使用 `make:queue-table` Artisan 命令来创建它：

```shell
php artisan make:queue-table

php artisan migrate
```

<a id="redis" name="redis"></a>
#### Redis

为了使用 `redis` 队列驱动，你需要在 `config/database.php` 配置文件中配置一个 Redis 数据库连接。

如果你的应用程序的多个实例共享同一个 Redis 服务器，每个实例都应使用各自独立的[键前缀（key prefix）](/php/docs/13.x/redis#key-prefixes)或 Redis 数据库。否则，某个实例的队列工作进程可能会处理由另一个实例分发的任务。

> [!WARNING]
> `redis` 队列驱动不支持 `serializer` 和 `compression` Redis 选项。

<a id="redis-cluster" name="redis-cluster"></a>
##### Redis 集群

如果你的 Redis 队列连接使用了 [Redis 集群](https://redis.io/docs/latest/operate/rs/databases/durability-ha/clustering)，那么你的队列名称必须包含 [键哈希标签（key hash tag）](https://redis.io/docs/latest/develop/using-commands/keyspace/#hashtags)。这是为了确保给定队列的所有 Redis 键都被放入同一个哈希槽中：

```php
'redis' => [
    'driver' => 'redis',
    'connection' => env('REDIS_QUEUE_CONNECTION', 'default'),
    'queue' => env('REDIS_QUEUE', '{default}'),
    'retry_after' => env('REDIS_QUEUE_RETRY_AFTER', 90),
    'block_for' => null,
    'after_commit' => false,
],
```

<a id="blocking" name="blocking"></a>
##### 阻塞

使用 Redis 队列时，你可以通过 `block_for` 配置选项来指定驱动在进入下一次工作进程循环并重新轮询 Redis 数据库之前，应等待多长时间以获取可用任务。

根据你的队列负载调整此值，会比持续轮询 Redis 数据库以检查新任务更加高效。例如，你可以将该值设置为 `5`，表示驱动在等待可用任务时应阻塞 5 秒：

```php
'redis' => [
    'driver' => 'redis',
    'connection' => env('REDIS_QUEUE_CONNECTION', 'default'),
    'queue' => env('REDIS_QUEUE', 'default'),
    'retry_after' => env('REDIS_QUEUE_RETRY_AFTER', 90),
    'block_for' => 5,
    'after_commit' => false,
],
```

> [!WARNING]
> 将 `block_for` 设置为 `0` 会导致队列工作进程无限期阻塞，直到有任务可用为止。这还会导致在处理完下一个任务之前，无法处理诸如 `SIGTERM` 之类的信号。

<a id="sqs-overflow-storage" name="sqs-overflow-storage"></a>
#### SQS 溢出存储

Amazon SQS 限制了队列消息负载的最大大小。如果你需要分发负载可能超出此限制的任务，可以配置 Laravel 将超大的 SQS 负载存储在缓存存储中，并改为通过 SQS 发送一个指针。要启用此功能，请在你的 SQS 队列连接配置中添加一个 `overflow` 数组：

```php
'sqs' => [
    'driver' => 'sqs',
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'prefix' => env('SQS_PREFIX', 'https://sqs.us-east-1.amazonaws.com/your-account-id'),
    'queue' => env('SQS_QUEUE', 'default'),
    'suffix' => env('SQS_SUFFIX'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    'after_commit' => false,
    'overflow' => [
        'enabled' => env('SQS_OVERFLOW_ENABLED', false),
        'store' => env('SQS_OVERFLOW_STORE'),
        'always' => false,
        'delete_after_processing' => true,
        'flush_on_clear' => env('SQS_OVERFLOW_FLUSH_ON_CLEAR', false),
    ],
],
```

启用溢出存储后，Laravel 会将至少 1 MB 的负载存储在所配置的缓存存储中。如果 `always` 选项为 `true`，则无论大小如何，每个 SQS 负载都会被存储在缓存存储中。由于队列任务在处理时需要从缓存存储中检索其负载，因此你应选择一个能够在工作进程处理完任务之前一直保留负载的存储。默认情况下，在任务被成功处理并从 SQS 中删除后，已存储的负载也会随之删除。

如果 `flush_on_clear` 选项为 `true`，当 `queue:clear` 命令清空 SQS 队列时，所配置的溢出缓存存储也会被清空。由于清空缓存存储可能会移除该存储中的所有条目，因此在启用此选项时，你应为 SQS 溢出存储配置一个专用的缓存存储。

<a id="other-driver-prerequisites" name="other-driver-prerequisites"></a>
#### 其他驱动前置条件

列出的队列驱动需要以下依赖项。这些依赖项可以通过 Composer 包管理器进行安装：

<div class="content-list" markdown="1">

- Amazon SQS：`aws/aws-sdk-php ~3.0`
- Beanstalkd：`pda/pheanstalk ^7.0|^8.0`
- Redis：`predis/predis ~3.0` 或 phpredis PHP 扩展
- [MongoDB](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/queues/)：`mongodb/laravel-mongodb`

</div>

<a id="creating-jobs" name="creating-jobs"></a>
## 创建任务

<a id="generating-job-classes" name="generating-job-classes"></a>
### 生成任务类

默认情况下，应用程序的所有可队列化任务都存储在 `app/Jobs` 目录中。如果 `app/Jobs` 目录不存在，在你运行 `make:job` Artisan 命令时将会自动创建该目录：

```shell
php artisan make:job ProcessPodcast
```

生成的类将实现 `Illuminate\Contracts\Queue\ShouldQueue` 接口，向 Laravel 表明该任务应被推送到队列中异步运行。

> [!NOTE]
> 你可以使用[存根发布（stub publishing）](/php/docs/13.x/artisan#stub-customization)来自定义任务存根。

<a id="class-structure" name="class-structure"></a>
### 类结构

任务类非常简单，通常只包含一个在队列处理该任务时被调用的 `handle` 方法。首先，让我们来看一个示例任务类。在这个示例中，我们假设自己管理着一个播客发布服务，需要在播客发布前处理上传的播客文件：

```php
<?php

namespace App\Jobs;

use App\Models\Podcast;
use App\Services\AudioProcessor;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ProcessPodcast implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct(
        public Podcast $podcast,
    ) {}

    /**
     * Execute the job.
     */
    public function handle(AudioProcessor $processor): void
    {
        // Process uploaded podcast...
    }
}
```

在这个例子中，请注意我们能够将一个 [Eloquent 模型](/php/docs/13.x/eloquent)直接传入队列任务的构造函数中。由于该任务使用了 `Queueable` Trait，Eloquent 模型及其已加载的关联关系将在任务处理时被优雅地序列化和反序列化。

如果你的队列任务在构造函数中接收了一个 Eloquent 模型，那么只有该模型的标识符会被序列化到队列中。当任务被实际处理时，队列系统会自动从数据库中重新检索完整的模型实例及其已加载的关联关系。这种模型序列化方式可以大幅减小发送到队列驱动的任务负载大小。

<a id="handle-method-dependency-injection" name="handle-method-dependency-injection"></a>
#### `handle` 方法依赖注入

`handle` 方法会在队列处理任务时被调用。请注意，我们可以在任务的 `handle` 方法上使用类型提示声明依赖。Laravel [服务容器](/php/docs/13.x/container)会自动注入这些依赖。

如果你想完全控制容器如何向 `handle` 方法注入依赖，可以使用容器的 `bindMethod` 方法。`bindMethod` 方法接收一个回调，该回调会接收任务实例和容器实例。在回调中，你可以自由地按自己的方式调用 `handle` 方法。通常，你应在 `App\Providers\AppServiceProvider` [服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用此方法：

```php
use App\Jobs\ProcessPodcast;
use App\Services\AudioProcessor;
use Illuminate\Contracts\Foundation\Application;

$this->app->bindMethod([ProcessPodcast::class, 'handle'], function (ProcessPodcast $job, Application $app) {
    return $job->handle($app->make(AudioProcessor::class));
});
```

> [!WARNING]
> 二进制数据（例如原始图像内容）在传递给队列任务之前，应先通过 `base64_encode` 函数进行编码。否则，任务在放入队列时可能无法正确序列化为 JSON。

<a id="handling-relationships" name="handling-relationships"></a>
#### 队列中的关联关系

由于所有已加载的 Eloquent 模型关联关系在任务入队时也会被一并序列化，序列化后的任务字符串有时可能会变得相当庞大。此外，当任务被反序列化并从数据库重新检索模型关联关系时，关联关系将被完整地重新获取。在任务入队序列化之前对关联关系施加的任何约束条件，在任务反序列化时都不会生效。因此，如果你希望只处理某个关联关系的子集，应在队列任务内部重新对该关联关系施加约束。

或者，为了防止关联关系被序列化，你可以在设置属性值时对模型调用 `withoutRelations` 方法。该方法将返回一个不包含已加载关联关系的模型实例：

```php
/**
 * Create a new job instance.
 */
public function __construct(
    Podcast $podcast,
) {
    $this->podcast = $podcast->withoutRelations();
}
```

如果你只需要移除特定的关联关系而保留其余关联关系，可以使用 `withoutRelation` 方法：

```php
$this->podcast = $podcast->withoutRelation('comments');
```

如果你正在使用 [PHP 构造器属性提升](https://www.php.net/manual/en/language.oop5.decon.php#language.oop5.decon.constructor.promotion)，并希望指明某个 Eloquent 模型不应序列化其关联关系，可以使用 `WithoutRelations` 特性（Attribute）：

```php
use Illuminate\Queue\Attributes\WithoutRelations;

/**
 * Create a new job instance.
 */
public function __construct(
    #[WithoutRelations]
    public Podcast $podcast,
) {}
```

为了方便起见，如果你希望所有模型在序列化时都不包含关联关系，可以将 `WithoutRelations` 特性应用到整个类上，而不必逐个应用到每个模型：

```php
<?php

namespace App\Jobs;

use App\Models\DistributionPlatform;
use App\Models\Podcast;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Queue\Attributes\WithoutRelations;

#[WithoutRelations]
class ProcessPodcast implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct(
        public Podcast $podcast,
        public DistributionPlatform $platform,
    ) {}
}
```

如果任务接收的是一个 Eloquent 模型的集合或数组，而不是单个模型，那么当任务反序列化并执行时，该集合中的模型将不会恢复其关联关系。这是为了防止在处理大量模型的任务中造成过度的资源消耗。
<a id="unique-jobs" name="unique-jobs"></a>
### 唯一任务

> [!WARNING]
> 唯一任务需要支持[锁](/php/docs/13.x/cache#atomic-locks)的缓存驱动。目前，`memcached`、`redis`、`dynamodb`、`database`、`file` 和 `array` 缓存驱动均支持原子锁。

> [!WARNING]
> 唯一任务约束不适用于批处理中的任务。

有时，你可能希望确保在任意时刻队列中只存在某个特定任务的一个实例。你可以通过在任务类中实现 `ShouldBeUnique` 接口来做到这一点。该接口不需要你在类中定义任何额外的方法：

```php
<?php

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Contracts\Queue\ShouldBeUnique;

class UpdateSearchIndex implements ShouldQueue, ShouldBeUnique
{
    // ...
}
```

在上面的示例中，`UpdateSearchIndex` 任务是唯一的。因此，如果队列中已经存在该任务的另一个实例且尚未处理完成，则不会分发该任务。

在某些情况下，你可能希望定义一个特定的“键”来标识任务的唯一性，或者指定一个超时时间，超过该时间后任务将不再保持唯一性。为此，你可以使用 `UniqueFor` 属性并在任务类中定义 `uniqueId` 方法：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Contracts\Queue\ShouldBeUnique;
use Illuminate\Queue\Attributes\UniqueFor;

#[UniqueFor(3600)]
class UpdateSearchIndex implements ShouldQueue, ShouldBeUnique
{
    /**
     * The product instance.
     *
     * @var \App\Models\Product
     */
    public $product;

    /**
     * Get the unique ID for the job.
     */
    public function uniqueId(): string
    {
        return $this->product->id;
    }
}
```
在上面的示例中，`UpdateSearchIndex` 任务根据商品 ID 保持唯一。因此，在现有任务处理完成之前，任何具有相同商品 ID 的新任务分发都将被忽略。此外，如果现有任务在一小时内未被处理，唯一锁将被释放，具有相同唯一键的另一个任务可以被分发到队列中。

> [!WARNING]
> 如果你的应用从多个 Web 服务器或容器分发任务，应确保所有服务器都与同一个中心缓存服务器通信，以便 Laravel 能够准确判断任务是否唯一。

<a id="keeping-jobs-unique-until-processing-begins" name="keeping-jobs-unique-until-processing-begins"></a>
#### 在开始处理前保持任务唯一

默认情况下，唯一任务会在任务处理完成或所有重试尝试均失败后“解锁”。但在某些情况下，你可能希望任务在开始处理之前就立即解锁。为此，你的任务应该实现 `ShouldBeUniqueUntilProcessing` 契约，而不是 `ShouldBeUnique` 契约：

```php
<?php

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Contracts\Queue\ShouldBeUniqueUntilProcessing;

class UpdateSearchIndex implements ShouldQueue, ShouldBeUniqueUntilProcessing
{
    // ...
}
```

<a id="unique-job-locks" name="unique-job-locks"></a>
#### 唯一任务锁

在底层实现中，当分发一个 `ShouldBeUnique` 任务时，Laravel 会尝试使用 `uniqueId` 键获取一个[锁](/php/docs/13.x/cache#atomic-locks)。如果该锁已被持有，则不会分发该任务。当任务处理完成或所有重试尝试均失败时，该锁会被释放。默认情况下，Laravel 会使用默认的缓存驱动来获取此锁。不过，如果你希望使用其他驱动来获取锁，可以定义一个 `uniqueVia` 方法并返回应使用的缓存驱动：

```php
use Illuminate\Contracts\Cache\Repository;
use Illuminate\Support\Facades\Cache;

class UpdateSearchIndex implements ShouldQueue, ShouldBeUnique
{
    // ...

    /**
     * Get the cache driver for the unique job lock.
     */
    public function uniqueVia(): Repository
    {
        return Cache::driver('redis');
    }
}
```

> [!NOTE]
> 如果你只需要限制任务的并发处理，请改用 [WithoutOverlapping](/php/docs/13.x/queues#preventing-job-overlaps) 任务中间件。

<a id="debounced-jobs" name="debounced-jobs"></a>
### 防抖任务

有时，你可能希望确保在短时间内多次分发同一个任务时，只有最后一次分发真正执行。你可以通过在任务上添加 `DebounceFor` 属性来实现这一点：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Queue\Attributes\DebounceFor;

#[DebounceFor(30)]
class UpdateSearchIndex implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct(public int $productId)
    {
    }

    /**
     * Get the debounce ID for the job.
     */
    public function debounceId(): string
    {
        return (string) $this->productId;
    }
}
```

在上面的示例中，在 `30` 秒内针对同一商品重复分发 `UpdateSearchIndex` 会对该任务进行防抖处理，从而只运行最后一次分发。

如果你想限制频繁重新分发的任务最长可被推迟的时间，可以向 `DebounceFor` 属性提供 `maxWait` 参数：

```php
#[DebounceFor(30, maxWait: 120)]
class UpdateSearchIndex implements ShouldQueue
{
    use Queueable;

    // ...
}
```

你可以通过在任务上定义 `debounceVia` 方法来自定义用于防抖追踪的缓存存储：

```php
use Illuminate\Contracts\Cache\Repository;
use Illuminate\Support\Facades\Cache;

public function debounceVia(): Repository
{
    return Cache::driver('redis');
}
```

如果一个防抖任务被更新的分发取代，Laravel 将触发 `Illuminate\Queue\Events\JobDebounced` 事件，并将被取代的任务从队列中移除。

> [!WARNING]
> 防抖任务与唯一任务是互斥的。使用 `DebounceFor` 属性的任务不应实现 `ShouldBeUnique`。

> [!WARNING]
> 如果你的应用从多个 Web 服务器或容器分发防抖任务，应确保所有服务器都与同一个中心缓存服务器通信。

<a id="encrypted-jobs" name="encrypted-jobs"></a>
### 加密任务

Laravel 允许你通过[加密](/php/docs/13.x/encryption)来确保任务数据的隐私性和完整性。要开始使用，只需将 `ShouldBeEncrypted` 接口添加到任务类中即可。一旦将该接口添加到类中，Laravel 就会在将任务推送到队列之前自动对其加密：

```php
<?php

use Illuminate\Contracts\Queue\ShouldBeEncrypted;
use Illuminate\Contracts\Queue\ShouldQueue;

class UpdateSearchIndex implements ShouldQueue, ShouldBeEncrypted
{
    // ...
}
```

<a id="job-middleware" name="job-middleware"></a>
## 任务中间件

任务中间件允许你在队列任务执行前后包装自定义逻辑，从而减少任务类本身的样板代码。例如，考虑下面这个利用 Laravel 的 Redis 限流特性、每五秒仅允许处理一个任务的 `handle` 方法：

```php
use Illuminate\Support\Facades\Redis;

/**
 * Execute the job.
 */
public function handle(): void
{
    Redis::throttle('key')->block(0)->allow(1)->every(5)->then(function () {
        info('Lock obtained...');

        // Handle job...
    }, function () {
        // Could not obtain lock...

        return $this->release(5);
    });
}
```

虽然这段代码是有效的，但 `handle` 方法的实现会因为充斥着 Redis 限流逻辑而显得杂乱。此外，对于任何其他需要限流的任务，这段限流逻辑都必须重复编写。与其在 handle 方法中进行限流，我们可以定义一个处理限流的任务中间件：

```php
<?php

namespace App\Jobs\Middleware;

use Closure;
use Illuminate\Support\Facades\Redis;

class RateLimited
{
    /**
     * Process the queued job.
     *
     * @param  \Closure(object): void  $next
     */
    public function handle(object $job, Closure $next): void
    {
        Redis::throttle('key')
            ->block(0)->allow(1)->every(5)
            ->then(function () use ($job, $next) {
                // Lock obtained...

                $next($job);
            }, function () use ($job) {
                // Could not obtain lock...

                $job->release(5);
            });
    }
}
```

正如你所看到的，与[路由中间件](/php/docs/13.x/middleware)类似，任务中间件接收正在处理的任务以及一个用于继续处理该任务的回调。

你可以使用 `make:job-middleware` Artisan 命令生成新的任务中间件类。创建任务中间件后，可以通过在任务的 `middleware` 方法中返回它们来将其附加到任务上。通过 `make:job` Artisan 命令生成的任务脚手架默认不包含该方法，因此你需要手动将其添加到任务类中：

```php
use App\Jobs\Middleware\RateLimited;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [new RateLimited];
}
```

> [!NOTE]
> 任务中间件也可以分配给[可队列化事件监听器](/php/docs/13.x/events#queued-event-listeners)、[可邮寄类](/php/docs/13.x/mail#queueing-mail)和[通知](/php/docs/13.x/notifications#queueing-notifications)。

<a id="rate-limiting" name="rate-limiting"></a>
### 限流

虽然我们刚刚演示了如何编写自己的限流任务中间件，但 Laravel 实际上内置了一个限流中间件，你可以直接用它来对任务进行限流。与[路由限流器](/php/docs/13.x/routing#defining-rate-limiters)一样，任务限流器使用 `RateLimiter` 门面的 `for` 方法来定义。

例如，你可能希望允许用户每小时备份一次数据，而对高级客户不作此限制。为此，你可以在 `AppServiceProvider` 的 `boot` 方法中定义一个 `RateLimiter`：

```php
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Support\Facades\RateLimiter;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    RateLimiter::for('backups', function (object $job) {
        return $job->user->vipCustomer()
            ? Limit::none()
            : Limit::perHour(1)->by($job->user->id);
    });
}
```

在上面的示例中，我们定义了一个按小时的限流；不过，你也可以使用 `perMinute` 方法轻松定义按分钟的限流。此外，你可以向限流的 `by` 方法传递任意值；不过，该值最常用于按客户划分限流：

```php
return Limit::perMinute(50)->by($job->user->id);
```

定义好限流后，你可以使用 `Illuminate\Queue\Middleware\RateLimited` 中间件将限流器附加到你的任务上。每次任务超出限流时，该中间件都会根据限流持续时间以适当的延迟将任务释放回队列：

```php
use Illuminate\Queue\Middleware\RateLimited;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [new RateLimited('backups')];
}
```

将受限流的任务释放回队列仍会增加任务的总尝试次数（`attempts`）。你可能需要相应地调整任务类上的 `Tries` 和 `MaxExceptions` 属性。或者，你可以使用 [retryUntil 方法](#time-based-attempts)来定义任务不再被尝试之前的持续时间。

使用 `releaseAfter` 方法，你还可以指定被释放的任务在再次尝试之前必须等待的秒数：

```php
/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new RateLimited('backups'))->releaseAfter(60)];
}
```

如果你不希望任务在受限流时被重试，可以使用 `dontRelease` 方法：

```php
/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new RateLimited('backups'))->dontRelease()];
}
```

<a id="rate-limiting-with-redis" name="rate-limiting-with-redis"></a>
#### 使用 Redis 进行限流

如果你正在使用 Redis，可以使用 `Illuminate\Queue\Middleware\RateLimitedWithRedis` 中间件，该中间件针对 Redis 进行了精细调优，比基础限流中间件更高效：

```php
use Illuminate\Queue\Middleware\RateLimitedWithRedis;

public function middleware(): array
{
    return [new RateLimitedWithRedis('backups')];
}
```

可以使用 `connection` 方法指定该中间件应使用的 Redis 连接：

```php
return [(new RateLimitedWithRedis('backups'))->connection('limiter')];
```

<a id="preventing-job-overlaps" name="preventing-job-overlaps"></a>
### 防止任务重叠

Laravel 内置了 `Illuminate\Queue\Middleware\WithoutOverlapping` 中间件，允许你根据任意键来防止任务重叠。当队列任务正在修改一个每次只能由一个任务修改的资源时，这会非常有用。

例如，假设你有一个更新用户信用评分的队列任务，并且希望防止同一用户 ID 的信用评分更新任务发生重叠。为此，你可以在任务的 `middleware` 方法中返回 `WithoutOverlapping` 中间件：

```php
use Illuminate\Queue\Middleware\WithoutOverlapping;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [new WithoutOverlapping($this->user->id)];
}
```

将重叠的任务释放回队列仍会增加任务的总尝试次数。你可能需要相应地调整任务类上的 `Tries` 和 `MaxExceptions` 属性。例如，如果将 `Tries` 保持为默认值 1，将会阻止任何重叠的任务在之后被重试。

任何同类型的重叠任务都会被释放回队列。你还可以指定被释放的任务在再次尝试之前必须等待的秒数：

```php
/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new WithoutOverlapping($this->order->id))->releaseAfter(60)];
}
```

如果你希望立即删除任何重叠的任务，使其不再被重试，可以使用 `dontRelease` 方法：

```php
/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new WithoutOverlapping($this->order->id))->dontRelease()];
}
```

`WithoutOverlapping` 中间件由 Laravel 的原子锁特性提供支持。有时，你的任务可能会意外失败或超时，导致锁未被释放。因此，你可以使用 `expireAfter` 方法显式定义锁的过期时间。例如，下面的示例将指示 Laravel 在任务开始处理三分钟后释放 `WithoutOverlapping` 锁：

```php
/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new WithoutOverlapping($this->order->id))->expireAfter(180)];
}
```

> [!WARNING]
> `WithoutOverlapping` 中间件需要支持[锁](/php/docs/13.x/cache#atomic-locks)的缓存驱动。目前，`memcached`、`redis`、`dynamodb`、`database`、`file` 和 `array` 缓存驱动均支持原子锁。

<a id="sharing-lock-keys" name="sharing-lock-keys"></a>
#### 跨任务类共享锁键

默认情况下，`WithoutOverlapping` 中间件只会防止同一个类的任务重叠。因此，尽管两个不同的任务类可能使用相同的锁键，但它们之间并不会被阻止重叠。不过，你可以使用 `shared` 方法指示 Laravel 跨任务类应用该键：

```php
use Illuminate\Queue\Middleware\WithoutOverlapping;

class ProviderIsDown
{
    // ...

    public function middleware(): array
    {
        return [
            (new WithoutOverlapping("status:{$this->provider}"))->shared(),
        ];
    }
}

class ProviderIsUp
{
    // ...

    public function middleware(): array
    {
        return [
            (new WithoutOverlapping("status:{$this->provider}"))->shared(),
        ];
    }
}
```

<a id="throttling-exceptions" name="throttling-exceptions"></a>
### 异常节流

Laravel 内置了 `Illuminate\Queue\Middleware\ThrottlesExceptions` 中间件，允许你对异常进行节流。一旦任务抛出给定数量的异常，所有后续执行该任务的尝试都会被延迟，直到经过指定的时间间隔。该中间件对于与不稳定的第三方服务交互的任务特别有用。

例如，假设一个与第三方 API 交互的队列任务开始抛出异常。为了对异常进行节流，你可以从任务的 `middleware` 方法中返回 `ThrottlesExceptions` 中间件。通常，该中间件应与实现了[基于时间的尝试](#time-based-attempts)的任务配合使用：

```php
use DateTime;
use Illuminate\Queue\Middleware\ThrottlesExceptions;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [new ThrottlesExceptions(10, 5 * 60)];
}

/**
 * Determine the time at which the job should timeout.
 */
public function retryUntil(): DateTime
{
    return now()->plus(minutes: 30);
}
```

该中间件接受的第一个构造函数参数是任务在被节流之前可以抛出的异常次数，而第二个构造函数参数是一旦任务被节流后，在再次尝试该任务之前应等待的秒数。在上面的代码示例中，如果任务连续抛出 10 次异常，我们将等待 5 分钟后再尝试该任务，同时受 30 分钟时间上限的限制。

当任务抛出异常但尚未达到异常阈值时，任务通常会立即重试。不过，你可以在将中间件附加到任务时调用 `backoff` 方法，指定此类任务应延迟的分钟数：

```php
use Illuminate\Queue\Middleware\ThrottlesExceptions;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new ThrottlesExceptions(10, 5 * 60))->backoff(5)];
}
```

`backoff` 方法还接受一个接收所抛出异常的闭包，从而允许动态确定延迟时间：

```php
use App\Exceptions\RateLimitedException;
use Illuminate\Queue\Middleware\ThrottlesExceptions;
use Throwable;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new ThrottlesExceptions(10, 5 * 60))->backoff(
        fn (Throwable $throwable) => $throwable instanceof RateLimitedException
            ? $throwable->retryAfterMinutes()
            : 5
    )];
}
```

在内部，该中间件使用 Laravel 的缓存系统来实现限流，并使用任务类名作为缓存“键”。你可以在将中间件附加到任务时调用 `by` 方法来覆盖此键。如果你有多个任务与同一个第三方服务交互，并且希望它们共享一个通用的节流“桶”以确保遵循同一个共享限制，这会非常有用：

```php
use Illuminate\Queue\Middleware\ThrottlesExceptions;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new ThrottlesExceptions(10, 10 * 60))->by('key')];
}
```

默认情况下，该中间件会对每个异常都进行节流。你可以通过在将中间件附加到任务时调用 `when` 方法来修改此行为。这样只有当提供给 `when` 方法的闭包返回 `true` 时，异常才会被节流：

```php
use Illuminate\Http\Client\HttpClientException;
use Illuminate\Queue\Middleware\ThrottlesExceptions;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new ThrottlesExceptions(10, 10 * 60))->when(
        fn (Throwable $throwable) => $throwable instanceof HttpClientException
    )];
}
```

与将任务释放回队列或抛出异常的 `when` 方法不同，`deleteWhen` 方法允许你在发生给定异常时直接删除该任务：

```php
use App\Exceptions\CustomerDeletedException;
use Illuminate\Queue\Middleware\ThrottlesExceptions;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new ThrottlesExceptions(2, 10 * 60))->deleteWhen(CustomerDeletedException::class)];
}
```

如果你希望将被节流的异常报告给应用的异常处理器，可以在将中间件附加到任务时调用 `report` 方法。你还可以选择向 `report` 方法提供一个闭包，这样只有当给定闭包返回 `true` 时才会报告该异常：

```php
use Illuminate\Http\Client\HttpClientException;
use Illuminate\Queue\Middleware\ThrottlesExceptions;

/**
 * Get the middleware the job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(): array
{
    return [(new ThrottlesExceptions(10, 10 * 60))->report(
        fn (Throwable $throwable) => $throwable instanceof HttpClientException
    )];
}
```

<a id="throttling-exceptions-with-redis" name="throttling-exceptions-with-redis"></a>
#### 使用 Redis 进行异常节流

如果你正在使用 Redis，可以使用 `Illuminate\Queue\Middleware\ThrottlesExceptionsWithRedis` 中间件，该中间件针对 Redis 进行了精细调优，比基础异常节流中间件更高效：

```php
use Illuminate\Queue\Middleware\ThrottlesExceptionsWithRedis;

public function middleware(): array
{
    return [new ThrottlesExceptionsWithRedis(10, 10 * 60)];
}
```

可以使用 `connection` 方法指定该中间件应使用的 Redis 连接：

```php
return [(new ThrottlesExceptionsWithRedis(10, 10 * 60))->connection('limiter')];
```

<a id="releasing-jobs" name="releasing-jobs"></a>
### 释放任务

`Release` 中间件允许你在不执行任务的情况下将其释放回队列。如果给定条件求值为 `true`，`Release::when` 方法将释放该任务；如果条件求值为 `false`，`Release::unless` 方法将释放该任务：

```php
use Illuminate\Queue\Middleware\Release;

/**
 * Get the middleware the job should pass through.
 */
public function middleware(): array
{
    return [
        Release::when($condition, releaseAfter: 60),
    ];
}
```

将任务释放回队列仍会增加任务的总尝试次数。你可能需要相应地调整任务类上的 `Tries` 和 `MaxExceptions` 属性。

你还可以向 `when` 和 `unless` 方法传递一个 `Closure`（闭包），以实现更复杂的条件求值：

```php
use Illuminate\Queue\Middleware\Release;

/**
 * Get the middleware the job should pass through.
 */
public function middleware(): array
{
    return [
        Release::when(function (): bool {
            return ! $this->order->isPaid();
        }, releaseAfter: 60),
    ];
}
```
<a id="skipping-jobs" name="skipping-jobs"></a>
### 跳过任务

`Skip` 中间件允许你指定跳过/删除某个任务，而无需修改任务的逻辑。如果给定条件的求值结果为 `true`，`Skip::when` 方法将删除该任务；而如果条件的求值结果为 `false`，`Skip::unless` 方法将删除该任务：

```php
use Illuminate\Queue\Middleware\Skip;

/**
 * Get the middleware the job should pass through.
 */
public function middleware(): array
{
    return [
        Skip::when($condition),
    ];
}
```

你也可以向 `when` 和 `unless` 方法传入一个 `Closure`（闭包），以进行更复杂的条件判断：

```php
use Illuminate\Queue\Middleware\Skip;

/**
 * Get the middleware the job should pass through.
 */
public function middleware(): array
{
    return [
        Skip::when(function (): bool {
            return $this->shouldSkip();
        }),
    ];
}
```

<a id="dispatching-jobs" name="dispatching-jobs"></a>
## 分发任务

编写好任务类后，你可以使用任务自身的 `dispatch` 方法来分发它。传递给 `dispatch` 方法的参数将传给任务的构造函数：

```php
<?php

namespace App\Http\Controllers;

use App\Jobs\ProcessPodcast;
use App\Models\Podcast;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class PodcastController extends Controller
{
    /**
     * Store a new podcast.
     */
    public function store(Request $request): RedirectResponse
    {
        $podcast = Podcast::create(/* ... */);

        // ...

        ProcessPodcast::dispatch($podcast);

        return redirect('/podcasts');
    }
}
```

如果你想有条件地分发任务，可以使用 `dispatchIf` 和 `dispatchUnless` 方法：

```php
ProcessPodcast::dispatchIf($accountActive, $podcast);

ProcessPodcast::dispatchUnless($accountSuspended, $podcast);
```

在新建的 Laravel 应用中，`database` 连接被定义为默认队列。你可以通过修改应用 `.env` 文件中的 `QUEUE_CONNECTION` 环境变量来指定不同的默认队列连接。

<a id="delayed-dispatching" name="delayed-dispatching"></a>
### 延迟分发

如果你想指定任务不被队列工作进程立即处理，可以在分发任务时使用 `delay` 方法。例如，让我们指定一个任务在分发后 10 分钟内不可被处理：

```php
<?php

namespace App\Http\Controllers;

use App\Jobs\ProcessPodcast;
use App\Models\Podcast;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class PodcastController extends Controller
{
    /**
     * Store a new podcast.
     */
    public function store(Request $request): RedirectResponse
    {
        $podcast = Podcast::create(/* ... */);

        // ...

        ProcessPodcast::dispatch($podcast)
            ->delay(now()->plus(minutes: 10));

        return redirect('/podcasts');
    }
}
```

在某些情况下，任务可能配置了默认延迟。如果你需要绕过此延迟并分发任务以立即处理，可以使用 `withoutDelay` 方法：

```php
ProcessPodcast::dispatch($podcast)->withoutDelay();
```

> [!WARNING]
> Amazon SQS 队列服务的最长延迟时间为 15 分钟。

<a id="synchronous-dispatching" name="synchronous-dispatching"></a>
### 同步分发

如果你想立即（同步）分发任务，可以使用 `dispatchSync` 方法。使用此方法时，任务不会被推入队列，而是在当前进程中立即执行：

```php
<?php

namespace App\Http\Controllers;

use App\Jobs\ProcessPodcast;
use App\Models\Podcast;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class PodcastController extends Controller
{
    /**
     * Store a new podcast.
     */
    public function store(Request $request): RedirectResponse
    {
        $podcast = Podcast::create(/* ... */);

        // Create podcast...

        ProcessPodcast::dispatchSync($podcast);

        return redirect('/podcasts');
    }
}
```

<a id="deferred-dispatching" name="deferred-dispatching"></a>
#### 延后分发

使用延后同步分发，你可以分发一个任务，使其在当前进程中处理，但在 HTTP 响应发送给用户之后执行。这使你能够同步处理“队列”任务，而不会拖慢用户的应用体验。要延后执行同步任务，请将任务分发到 `deferred` 连接：

```php
RecordDelivery::dispatch($order)->onConnection('deferred');
```

`deferred` 连接同时还用作默认的[故障转移队列](#queue-failover)。

同样，`background` 连接也会在 HTTP 响应发送给用户之后处理任务；不过，该任务是在单独派生的 PHP 进程中处理的，从而使 PHP-FPM / 应用工作进程能够腾出来处理其他传入的 HTTP 请求：

```php
RecordDelivery::dispatch($order)->onConnection('background');
```

<a id="bulk-dispatching" name="bulk-dispatching"></a>
### 批量分发

如果你需要一次性分发许多相互独立的任务，并且不需要[批处理](#job-batching)跟踪或回调，可以使用 `Bus` 门面的 `bulk` 方法。Laravel 将按任务配置的队列连接和队列名称对任务进行分组，并将每组任务批量推送到相应的队列中：

```php
use App\Jobs\ProcessUser;
use Illuminate\Support\Facades\Bus;

Bus::bulk(
    $users->map(fn ($user) => new ProcessUser($user))
);
```

<a id="preparing-jobs-before-dispatch" name="preparing-jobs-before-dispatch"></a>
### 分发前准备任务

如果任务在推入队列之前需要准备或检查其状态，该任务可以实现 `Illuminate\Contracts\Queue\PreparesForDispatch` 接口。Laravel 会在分发任务之前调用任务的 `prepareForDispatch` 方法。如果该方法返回 `false`，则不会分发该任务：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\PreparesForDispatch;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Cache;

class SyncPodcasts implements PreparesForDispatch, ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct(
        public array $podcastIds,
    ) {}

    /**
     * Prepare the job before dispatching.
     */
    public function prepareForDispatch(): bool
    {
        return collect($this->podcastIds)
            ->reject(fn (int $id) => Cache::has("podcast-syncing:{$id}"))
            ->isNotEmpty();
    }
}
```

<a id="jobs-and-database-transactions" name="jobs-and-database-transactions"></a>
### 任务与数据库事务

虽然在数据库事务中分发任务完全没问题，但你应当格外注意，确保你的任务实际上能够成功执行。在事务中分发任务时，工作进程有可能在父级事务提交之前就开始处理该任务。当这种情况发生时，你在数据库事务期间对模型或数据库记录所做的任何更新可能尚未反映到数据库中。此外，在事务期间创建的任何模型或数据库记录在数据库中可能还不存在。

值得庆幸的是，Laravel 提供了几种解决此问题的方法。首先，你可以在队列连接的配置数组中设置 `after_commit` 连接选项：

```php
'redis' => [
    'driver' => 'redis',
    // ...
    'after_commit' => true,
],
```

当 `after_commit` 选项为 `true` 时，你可以在数据库事务中分发任务；但 Laravel 会等到打开的父级数据库事务提交之后，才真正分发该任务。当然，如果当前没有打开的数据库事务，任务将会立即分发。

如果事务因其中发生异常而回滚，那么在该事务期间分发的任务将被丢弃。

> [!NOTE]
> 将 `after_commit` 配置选项设置为 `true` 还会导致任何队列事件监听器、可邮寄对象、通知和广播事件在所有打开的数据库事务提交之后再分发。

<a id="specifying-commit-dispatch-behavior-inline" name="specifying-commit-dispatch-behavior-inline"></a>
#### 内联指定提交分发行为

如果你没有将队列连接的 `after_commit` 配置选项设置为 `true`，你仍然可以指定某个特定任务应在所有打开的数据库事务提交后再分发。为此，你可以在分发操作后链式调用 `afterCommit` 方法：

```php
use App\Jobs\ProcessPodcast;

ProcessPodcast::dispatch($podcast)->afterCommit();
```

同样，如果 `after_commit` 配置选项设置为 `true`，你也可以指定某个特定任务应立即分发，而无需等待任何打开的数据库事务提交：

```php
ProcessPodcast::dispatch($podcast)->beforeCommit();
```

<a id="job-chaining" name="job-chaining"></a>
### 任务链

任务链允许你指定一组队列任务，使其在主任务成功执行后按顺序运行。如果序列中的一个任务失败，其余任务将不会运行。要执行队列任务链，你可以使用 `Bus` 门面提供的 `chain` 方法。Laravel 的命令总线是构建队列任务分发的底层组件：

```php
use App\Jobs\OptimizePodcast;
use App\Jobs\ProcessPodcast;
use App\Jobs\ReleasePodcast;
use Illuminate\Support\Facades\Bus;

Bus::chain([
    new ProcessPodcast,
    new OptimizePodcast,
    new ReleasePodcast,
])->dispatch();
```

除了串联任务类实例之外，你还可以串联闭包：

```php
Bus::chain([
    new ProcessPodcast,
    new OptimizePodcast,
    function () {
        Podcast::update(/* ... */);
    },
])->dispatch();
```

> [!WARNING]
> 在任务内部使用 `$this->delete()` 方法删除任务不会阻止链式任务继续处理。只有当任务链中的某个任务失败时，任务链才会停止执行。

<a id="chain-connection-queue" name="chain-connection-queue"></a>
#### 任务链的连接与队列

如果你想为链式任务指定应使用的连接和队列，可以使用 `onConnection` 和 `onQueue` 方法。除非队列任务被显式分配了不同的连接或队列，否则这些方法将指定要使用的队列连接和队列名称：

```php
Bus::chain([
    new ProcessPodcast,
    new OptimizePodcast,
    new ReleasePodcast,
])->onConnection('redis')->onQueue('podcasts')->dispatch();
```

<a id="adding-jobs-to-the-chain" name="adding-jobs-to-the-chain"></a>
#### 向任务链中添加任务

有时，你可能需要从任务链中的另一个任务内部，向现有任务链的开头或末尾添加任务。你可以使用 `prependToChain` 和 `appendToChain` 方法来实现这一点：

```php
/**
 * Execute the job.
 */
public function handle(): void
{
    // ...

    // Prepend to the current chain, run job immediately after current job...
    $this->prependToChain(new TranscribePodcast);

    // Append to the current chain, run job at end of chain...
    $this->appendToChain(new TranscribePodcast);
}
```

<a id="chain-failures" name="chain-failures"></a>
#### 任务链失败处理

在串联任务时，你可以使用 `catch` 方法指定一个闭包，当任务链中的某个任务失败时将调用该闭包。给定的回调将接收导致任务失败的 `Throwable` 实例：

```php
use Illuminate\Support\Facades\Bus;
use Throwable;

Bus::chain([
    new ProcessPodcast,
    new OptimizePodcast,
    new ReleasePodcast,
])->catch(function (Throwable $e) {
    // A job within the chain has failed...
})->dispatch();
```

> [!WARNING]
> 由于任务链回调会被序列化并在稍后由 Laravel 队列执行，因此不应在任务链回调中使用 `$this` 变量。

<a id="customizing-the-queue-and-connection" name="customizing-the-queue-and-connection"></a>
### 自定义队列与连接

<a id="dispatching-to-a-particular-queue" name="dispatching-to-a-particular-queue"></a>
#### 分发到指定队列

通过将任务推送到不同的队列，你可以对队列任务进行“分类”，甚至可以按优先级为各个队列分配不同数量的工作进程。请记住，这并不会将任务推送到队列配置文件中所定义的不同队列“连接”，而只是推送到单个连接内的特定队列中。要指定队列，请在分发任务时使用 `onQueue` 方法：

```php
<?php

namespace App\Http\Controllers;

use App\Jobs\ProcessPodcast;
use App\Models\Podcast;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class PodcastController extends Controller
{
    /**
     * Store a new podcast.
     */
    public function store(Request $request): RedirectResponse
    {
        $podcast = Podcast::create(/* ... */);

        // Create podcast...

        ProcessPodcast::dispatch($podcast)->onQueue('processing');

        return redirect('/podcasts');
    }
}
```

或者，你也可以通过在任务的构造函数中调用 `onQueue` 方法来指定任务的队列：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ProcessPodcast implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct()
    {
        $this->onQueue('processing');
    }
}
```

<a id="dispatching-to-a-particular-connection" name="dispatching-to-a-particular-connection"></a>
#### 分发到指定连接

如果你的应用与多个队列连接交互，可以使用 `onConnection` 方法指定将任务推送到哪个连接：

```php
<?php

namespace App\Http\Controllers;

use App\Jobs\ProcessPodcast;
use App\Models\Podcast;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class PodcastController extends Controller
{
    /**
     * Store a new podcast.
     */
    public function store(Request $request): RedirectResponse
    {
        $podcast = Podcast::create(/* ... */);

        // Create podcast...

        ProcessPodcast::dispatch($podcast)->onConnection('sqs');

        return redirect('/podcasts');
    }
}
```

你可以将 `onConnection` 和 `onQueue` 方法链式调用在一起，为任务指定连接和队列：

```php
ProcessPodcast::dispatch($podcast)
    ->onConnection('sqs')
    ->onQueue('processing');
```

或者，你也可以通过在任务的构造函数中调用 `onConnection` 方法来指定任务的连接：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ProcessPodcast implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct()
    {
        $this->onConnection('sqs');
    }
}
```

<a id="queue-routing" name="queue-routing"></a>
#### 队列路由

你可以使用 `Queue` 门面的 `route` 方法为特定的任务类定义默认连接和队列。当你希望确保某些任务始终使用特定队列，而无需在任务上手动指定连接或队列时，这非常有用。

除了为特定任务类配置路由外，你还可以向 `route` 方法传递接口、Trait 或父类。当你这样做时，任何实现该接口、使用该 Trait 或继承该父类的任务都会自动使用所配置的连接和队列。

通常，你应该在服务提供者的 `boot` 方法中调用 `route` 方法：

```php
use App\Concerns\RequiresVideo;
use App\Jobs\ProcessPodcast;
use App\Jobs\ProcessVideo;
use Illuminate\Contracts\Broadcasting\ShouldBroadcast;
use Illuminate\Support\Facades\Queue;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Queue::route(ProcessPodcast::class, connection: 'redis', queue: 'podcasts');
    Queue::route(RequiresVideo::class, queue: 'video');
    Queue::route(ShouldBroadcast::class, queue: 'events');
}
```

当只指定了连接而未指定队列时，任务将被发送到默认队列：

```php
Queue::route(ProcessPodcast::class, connection: 'redis');
```

你还可以通过向 `route` 方法传递数组来一次为多个任务类配置路由：

```php
Queue::route([
    ProcessPodcast::class => ['redis', 'podcasts'], // Connection and queue
    ProcessVideo::class => 'videos', // Queue only (uses default connection)
]);
```

> [!NOTE]
> 任务仍然可以针对单个任务覆盖队列路由配置。

你可以使用 `forward` 方法将任务从一个队列转发到另一个队列和/或连接。当你需要更改队列基础设施而不想修改单个任务或分发位置时，这非常有用：

```php
Queue::forward('reports', 'reports.fifo', 'sqs');
Queue::forward('payments', connection: 'sqs');
Queue::forward('updates', 'notifications');
```

你还可以通过传递数组来一次转发多个队列：

```php
Queue::forward([
    'reports' => 'reports.fifo',
    'emails' => 'emails.fifo',
], connection: 'sqs');
```

在任务上显式配置的连接优先于转发的连接。

<a id="max-job-attempts-and-timeout" name="max-job-attempts-and-timeout"></a>
### 指定最大任务尝试次数 / 超时时间

<a id="max-attempts" name="max-attempts"></a>
#### 最大尝试次数

任务尝试次数是 Laravel 队列系统的核心概念，也是许多高级功能的基础。虽然起初可能令人困惑，但在修改默认配置之前，了解它们的工作原理非常重要。

当任务被分发时，它会被推送到队列中。随后工作进程会拾取该任务并尝试执行它。这就是一次任务尝试。

不过，一次尝试并不一定意味着任务的 `handle` 方法已被执行。尝试次数还可能通过以下几种方式被“消耗”：

<div class="content-list" markdown="1">

- 任务在执行过程中遇到未处理的异常。
- 使用 `$this->release()` 手动将任务释放回队列。
- `WithoutOverlapping` 或 `RateLimited` 等中间件获取锁失败并释放任务。
- 任务超时。
- 任务的 `handle` 方法运行并完成，且未抛出异常。

</div>

你很可能不希望无限期地一直尝试执行某个任务。因此，Laravel 提供了多种方法来指定任务可以尝试的次数或持续时长。

> [!NOTE]
> 默认情况下，Laravel 只会尝试执行任务一次。如果你的任务使用了 `WithoutOverlapping` 或 `RateLimited` 等中间件，或者你正在手动释放任务，你很可能需要通过 `tries` 选项来增加允许的尝试次数。

指定任务最大尝试次数的一种方法是通过 Artisan 命令行上的 `--tries` 开关。除非正在处理的任务自身指定了可尝试次数，否则该设置将应用于工作进程处理的所有任务：

```shell
php artisan queue:work --tries=3
```

如果任务超过了其最大尝试次数，它将被视为“失败”任务。有关处理失败任务的更多信息，请参阅[失败任务文档](#dealing-with-failed-jobs)。如果向 `queue:work` 命令提供了 `--tries=0`，任务将会被无限期重试。

你可以采用更细粒度的方法，使用 `Tries` 注解（Attribute）直接在任务类本身上定义任务的最大尝试次数。如果在任务上指定了最大尝试次数，它将优先于命令行上提供的 `--tries` 值：

```php
<?php

namespace App\Jobs;

use Illuminate\Queue\Attributes\Tries;

#[Tries(5)]
class ProcessPodcast implements ShouldQueue
{
    // ...
}
```

如果你需要对特定任务的最大尝试次数进行动态控制，可以在任务上定义一个 `tries` 方法：

```php
/**
 * Determine number of times the job may be attempted.
 */
public function tries(): int
{
    return 5;
}
```

<a id="time-based-attempts" name="time-based-attempts"></a>
#### 基于时间的尝试

除了定义任务在失败前可以尝试的次数之外，你还可以定义不再尝试执行该任务的时间点。这允许任务在给定的时间范围内尝试任意次数。要定义不再尝试执行任务的时间点，请在任务类中添加一个 `retryUntil` 方法。该方法应返回一个 `DateTime` 实例：

```php
use DateTime;

/**
 * Determine the time at which the job should timeout.
 */
public function retryUntil(): DateTime
{
    return now()->plus(minutes: 10);
}
```

如果同时定义了 `retryUntil` 和 `tries`，Laravel 会优先采用 `retryUntil` 方法。

或者，你也可以使用任务类上的 `RetryFor` 注解（Attribute）来定义一个相对重试时间窗口：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Queue\Attributes\RetryFor;

#[RetryFor(hours: 1)]
class ProcessPodcast implements ShouldQueue
{
    use Queueable;
}
```

第一个参数以秒为单位指定持续时间，或者你也可以传入具名参数 `minutes` 和 `hours`：

```php
#[RetryFor(90)]
#[RetryFor(minutes: 10)]
#[RetryFor(hours: 4)]
#[RetryFor(hours: 1, minutes: 30)]
```

如果任务类上定义了 `retryUntil` 方法或属性，它将优先于 `RetryFor` 注解。

> [!NOTE]
> 你也可以在[队列事件监听器](/php/docs/13.x/events#queued-event-listeners)和[队列通知](/php/docs/13.x/notifications#queueing-notifications)上定义 `Tries` 或 `RetryFor` 注解，或者 `retryUntil` 方法。
<a id="max-exceptions" name="max-exceptions"></a>
#### 最大异常次数

有时你可能希望指定一个任务可以尝试执行多次，但如果重试是由指定数量的未捕获异常触发的（而非直接通过 `release` 方法释放回队列），则应判定该任务失败。为此，你可以在任务类上使用 `Tries` 和 `MaxExceptions` 属性：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Queue\Attributes\MaxExceptions;
use Illuminate\Queue\Attributes\Tries;
use Illuminate\Support\Facades\Redis;

#[Tries(25)]
#[MaxExceptions(3)]
class ProcessPodcast implements ShouldQueue
{
    use Queueable;

    /**
     * Execute the job.
     */
    public function handle(): void
    {
        Redis::throttle('key')->allow(10)->every(60)->then(function () {
            // Lock obtained, process the podcast...
        }, function () {
            // Unable to obtain lock...
            return $this->release(10);
        });
    }
}
```

在这个例子中，如果应用程序无法获取 Redis 锁，任务将被释放并延迟 10 秒后重试，且最多可继续重试 25 次。但是，如果该任务抛出了 3 次未捕获异常，任务就会失败。

默认情况下，因工作进程崩溃或被终止（例如内存耗尽）而结束的尝试，不会计入任务的最大异常次数。如果你希望将这些尝试计为一次异常，可以在任务类上添加 `CountCrashesAsExceptions` 属性：

```php
use Illuminate\Queue\Attributes\CountCrashesAsExceptions;
use Illuminate\Queue\Attributes\MaxExceptions;
use Illuminate\Queue\Attributes\Tries;

#[Tries(25)]
#[MaxExceptions(3)]
#[CountCrashesAsExceptions]
class ProcessPodcast implements ShouldQueue
{
    // ...
}
```

当存在此属性时，工作进程会在处理任务期间在应用程序的缓存中存储一个标记。如果在下次尝试执行该任务时该标记仍然存在，则前一次尝试会被计为一次异常。

<a id="stopping-retries-by-exception" name="stopping-retries-by-exception"></a>
#### 根据异常停止重试

有时，某个异常表明队列任务应当立即失败，而不是被释放回队列等待下一次尝试。你可以在应用程序的 `bootstrap/app.php` 文件中使用 `dontRetry` 异常方法，配置应当停止任务重试的异常类型：

```php
use App\Exceptions\InvalidPodcastSourceException;
use Illuminate\Foundation\Configuration\Exceptions;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->dontRetry([
        InvalidPodcastSourceException::class,
    ]);
})
```

如果你需要更精细地控制何时停止重试，可以向 `dontRetryWhen` 方法提供一个闭包。当闭包返回 `true` 时，任务将被标记为失败且不再重试：

```php
use App\Exceptions\PodcastProcessingException;
use Illuminate\Foundation\Configuration\Exceptions;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->dontRetryWhen(function (PodcastProcessingException $e) {
        return $e->reason() === 'Subscription expired';
    });
})
```

<a id="timeout" name="timeout"></a>
#### 超时

通常，你大致知道队列任务预计需要运行多长时间。因此，Laravel 允许你指定一个“超时（timeout）”值。默认情况下，超时时间为 60 秒。如果一个任务的处理时间超过了指定的超时秒数，处理该任务的工作进程将会报错退出。通常情况下，工作进程会由[服务器上配置的进程管理器](#supervisor-configuration)自动重启。

可以通过在 Artisan 命令行中使用 `--timeout` 选项来指定任务允许运行的最大秒数：

```shell
php artisan queue:work --timeout=30
```

如果任务因持续超时而超出最大尝试次数，它将被标记为失败。

你也可以使用任务类上的 `Timeout` 属性来定义任务允许运行的最大秒数。如果在任务上指定了超时时间，它将优先于命令行上指定的任何超时时间：

```php
<?php

namespace App\Jobs;

use Illuminate\Queue\Attributes\Timeout;

#[Timeout(120)]
class ProcessPodcast implements ShouldQueue
{
    // ...
}
```

有时，诸如套接字（socket）或出站 HTTP 连接之类的 I/O 阻塞进程可能不会遵循你指定的超时时间。因此，在使用这些功能时，你也应始终尝试通过它们自身的 API 来指定超时时间。例如，在使用 [Guzzle](https://docs.guzzlephp.org) 时，你应该始终指定连接超时时间和请求超时时间。

> [!WARNING]
> 必须安装 [PCNTL](https://www.php.net/manual/en/book.pcntl.php) PHP 扩展才能指定任务超时时间。此外，任务的“超时（timeout）”值应始终小于其[“重试间隔（retry after）”](#job-expiration)值。否则，任务可能会在实际执行完成或超时之前就被重新尝试执行。当使用 `--once` 选项调用 `queue:work` 命令时，`--timeout` 选项不会生效。

<a id="failing-on-timeout" name="failing-on-timeout"></a>
#### 超时时标记为失败

如果你希望指定任务在超时时被标记为[失败](#dealing-with-failed-jobs)，可以在任务类上使用 `FailOnTimeout` 属性：

```php
<?php

namespace App\Jobs;

use Illuminate\Queue\Attributes\FailOnTimeout;

#[FailOnTimeout]
class ProcessPodcast implements ShouldQueue
{
    // ...
}
```

> [!NOTE]
> 默认情况下，当任务超时时，它会消耗一次尝试次数并被释放回队列（如果允许重试）。但是，如果你将任务配置为在超时时失败，则无论尝试次数设置为多少，该任务都不会再被重试。

<a id="sqs-fifo-and-fair-queues" name="sqs-fifo-and-fair-queues"></a>
### SQS FIFO 队列与公平队列

Laravel 支持 [Amazon SQS FIFO（先进先出）](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-fifo-queues.html)队列和[公平](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-fair-queues.html)队列。FIFO 队列允许你严格按照任务发送的顺序处理任务，同时通过消息去重确保精确一次（exactly-once）处理。

FIFO 队列需要一个消息组 ID 来确定哪些任务可以并行处理。具有相同组 ID 的任务会按顺序处理，而具有不同组 ID 的消息可以并发处理。

Laravel 提供了流式的 `onGroup` 方法，用于在分发任务时指定消息组 ID：

```php
ProcessOrder::dispatch($order)
    ->onGroup("customer-{$order->customer_id}");
```

如果你在将任务分发到 SQS FIFO 队列时未指定消息组，Laravel 将使用队列名称作为消息组 ID。

SQS FIFO 队列支持消息去重，以确保精确一次处理。在任务类中实现 `deduplicationId` 方法即可提供自定义的去重 ID：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ProcessSubscriptionRenewal implements ShouldQueue
{
    use Queueable;

    // ...

    /**
     * Get the job's deduplication ID.
     */
    public function deduplicationId(): string
    {
        return "renewal-{$this->subscription->id}";
    }
}
```

<a id="fair-queues" name="fair-queues"></a>
#### 公平队列

如果你使用的是 SQS 标准队列，设置消息组即可启用公平队列。换句话说，一旦你分配了消息组，SQS 就会利用它们在多个租户或工作负载之间维持公平的投递。无需额外的 Laravel 配置。

除了在分发任务时调用 `onGroup` 外，你也可以直接在任务类中定义一个 `messageGroup` 方法：

```php
<?php

namespace App\Jobs;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ProcessOrder implements ShouldQueue
{
    use Queueable;

    // ...

    /**
     * Get the job's message group.
     */
    public function messageGroup(): string
    {
        return "customer-{$this->order->customer_id}";
    }
}
```

<a id="fifo-listeners-mail-and-notifications" name="fifo-listeners-mail-and-notifications"></a>
#### FIFO 监听器、邮件与通知

在使用 FIFO 队列时，你还需要为监听器、邮件和通知定义消息组。或者，你也可以将这些对象的队列实例分发到非 FIFO 队列中。

要为[队列事件监听器](/php/docs/13.x/events#queued-event-listeners)定义消息组，请在监听器上定义一个 `messageGroup` 方法。你还可以选择性地定义一个 `deduplicator` 方法，该方法接收事件对象，并应返回一个用于生成去重 ID 的闭包：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Closure;

class SendShipmentNotification
{
    // ...

    /**
     * Get the job's message group.
     */
    public function messageGroup(): string
    {
        return 'shipments';
    }

    /**
     * Get the job's deduplicator.
     */
    public function deduplicator(OrderShipped $event): Closure
    {
        return fn () => "shipment-notification-{$event->order->id}";
    }
}
```

当发送将被排入 FIFO 队列的[邮件消息](/php/docs/13.x/mail)时，你应在发送时调用 `onGroup` 方法，并可选地调用 `withDeduplicator` 方法：

```php
use App\Mail\InvoicePaid;
use Illuminate\Support\Facades\Mail;

$invoicePaid = (new InvoicePaid($invoice))
    ->onGroup('invoices')
    ->withDeduplicator(fn () => 'invoices-'.$invoice->id);

Mail::to($request->user())->send($invoicePaid);
```

当发送将被排入 FIFO 队列的[通知](/php/docs/13.x/notifications)时，你应该在发送通知时调用 `onGroup` 方法，并可选地调用 `withDeduplicator` 方法：

```php
use App\Notifications\InvoicePaid;

$invoicePaid = (new InvoicePaid($invoice))
    ->onGroup('invoices')
    ->withDeduplicator(fn () => 'invoices-'.$invoice->id);

$user->notify($invoicePaid);
```

<a id="queue-failover" name="queue-failover"></a>
### 队列故障转移

`failover` 队列驱动在将任务推送到队列时提供自动故障转移功能。如果 `failover` 配置中的主队列连接因任何原因失败，Laravel 将自动尝试将任务推送到列表中配置的下一个连接。这对于在队列可靠性至关重要的生产环境中确保高可用性尤其有用。

要配置故障转移队列连接，请指定 `failover` 驱动并提供一个按顺序尝试的连接名称数组。默认情况下，Laravel 在应用程序的 `config/queue.php` 配置文件中包含了一个故障转移配置示例：

```php
'failover' => [
    'driver' => 'failover',
    'connections' => [
        'redis',
        'database',
        'sync',
    ],
],
```

配置好使用 `failover` 驱动的连接后，你需要在应用程序的 `.env` 文件中将该故障转移连接设置为默认队列连接，以启用故障转移功能：

```ini
QUEUE_CONNECTION=failover
```

接下来，为故障转移连接列表中的每个连接启动至少一个工作进程：

```shell
php artisan queue:work redis
php artisan queue:work database
```

> [!NOTE]
> 你不需要为使用 `sync`、`background` 或 `deferred` 队列驱动的连接运行工作进程，因为这些驱动会在当前 PHP 进程内处理任务。

当队列连接操作失败并触发故障转移时，Laravel 将分发 `Illuminate\Queue\Events\QueueFailedOver` 事件，使你可以上报或记录队列连接失败的情况。

> [!NOTE]
> 如果你使用 Laravel Horizon，请记住 Horizon 仅管理 Redis 队列。如果你的故障转移列表中包含 `database`，你应该在运行 Horizon 的同时额外运行一个常规的 `php artisan queue:work database` 进程。

<a id="error-handling" name="error-handling"></a>
### 错误处理

如果在处理任务期间抛出异常，该任务将自动被释放回队列，以便再次尝试执行。任务会不断被释放回队列，直到达到应用程序允许的最大尝试次数。最大尝试次数由 `queue:work` Artisan 命令上的 `--tries` 选项定义。或者，也可以在任务类自身上定义最大尝试次数。关于运行队列工作进程的更多信息，[可以在下方找到](#running-the-queue-worker)。

<a id="manually-releasing-a-job" name="manually-releasing-a-job"></a>
#### 手动释放任务

有时你可能希望手动将任务释放回队列，以便稍后再次尝试执行。你可以通过调用 `release` 方法来实现：

```php
/**
 * Execute the job.
 */
public function handle(): void
{
    // ...

    $this->release();
}
```

默认情况下，`release` 方法会将任务释放回队列以便立即处理。不过，你也可以通过向 `release` 方法传入一个整数或日期实例，指示队列在经过指定秒数后才使该任务可被处理：

```php
$this->release(10);

$this->release(now()->plus(seconds: 10));
```

如果你的任务定义了[退避策略（backoff）](#dealing-with-failed-jobs)，你可以使用 `releaseUsingBackoff` 方法，按照退避策略为当前尝试次数指定的延迟时间来释放任务。当退避策略是一个数组且任务的尝试次数超过了数组中的值的数量时，将使用数组中的最后一个值。如果任务未定义退避策略，则会立即释放以供处理：

```php
use Illuminate\Queue\Attributes\Backoff;

#[Backoff([10, 30, 60])]
class CheckPaymentStatus implements ShouldQueue
{
    /**
     * Execute the job.
     */
    public function handle(): void
    {
        if ($this->payment->isPending()) {
            $this->releaseUsingBackoff();

            return;
        }

        // ...
    }
}
```

<a id="manually-failing-a-job" name="manually-failing-a-job"></a>
#### 手动将任务标记为失败

有时你可能需要手动将任务标记为“失败（failed）”。为此，你可以调用 `fail` 方法：

```php
/**
 * Execute the job.
 */
public function handle(): void
{
    // ...

    $this->fail();
}
```

如果你想因为捕获到的异常而将任务标记为失败，可以将该异常传递给 `fail` 方法。或者，为了方便起见，你也可以传递一个字符串错误消息，Laravel 会为你将其转换为异常：

```php
$this->fail($exception);

$this->fail('Something went wrong.');
```

> [!NOTE]
> 有关失败任务的更多信息，请参阅[处理失败任务的相关文档](#dealing-with-failed-jobs)。

<a id="fail-jobs-on-exceptions" name="fail-jobs-on-exceptions"></a>
#### 在特定异常发生时使任务失败

`FailOnException` [任务中间件](#job-middleware)允许你在抛出特定异常时直接短路重试。这使得系统可以在遇到外部 API 错误等瞬态异常时进行重试，而在遇到用户权限被撤销等持久性异常时使任务永久失败：

```php
<?php

namespace App\Jobs;

use App\Models\User;
use Illuminate\Auth\Access\AuthorizationException;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Queue\Attributes\Tries;
use Illuminate\Queue\Middleware\FailOnException;
use Illuminate\Support\Facades\Http;

#[Tries(3)]
class SyncChatHistory implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct(
        public User $user,
    ) {}

    /**
     * Execute the job.
     */
    public function handle(): void
    {
        $this->user->authorize('sync-chat-history');

        $response = Http::throw()->get(
            "https://chat.laravel.test/?user={$this->user->uuid}"
        );

        // ...
    }

    /**
     * Get the middleware the job should pass through.
     */
    public function middleware(): array
    {
        return [
            new FailOnException([AuthorizationException::class])
        ];
    }
}
```

<a id="job-batching" name="job-batching"></a>
## 任务批处理

Laravel 的任务批处理功能允许你轻松地并行执行一组任务，并在该批次任务全部执行完成后执行某些操作。

在开始之前，你应该创建一个数据库迁移来构建一张数据表，用于存储任务批次的元信息（例如完成百分比）。可以使用 `make:queue-batches-table` Artisan 命令生成该迁移：

```shell
php artisan make:queue-batches-table

php artisan migrate
```

<a id="defining-batchable-jobs" name="defining-batchable-jobs"></a>
### 定义可批处理任务

要定义一个可批处理的任务，你可以像往常一样[创建一个可队列化的任务](#creating-jobs)；不过，你需要在任务类中添加 `Illuminate\Bus\Batchable` Trait。该 Trait 提供了一个 `batch` 方法，可用于获取任务当前所在的批次：

```php
<?php

namespace App\Jobs;

use Illuminate\Bus\Batchable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ImportCsv implements ShouldQueue
{
    use Batchable, Queueable;

    /**
     * Execute the job.
     */
    public function handle(): void
    {
        if ($this->batch()->cancelled()) {
            // Determine if the batch has been cancelled...

            return;
        }

        // Import a portion of the CSV file...
    }
}
```

<a id="dispatching-batches" name="dispatching-batches"></a>
### 分发任务批次

要分发一批任务，应使用 `Bus` 门面的 `batch` 方法。当然，批处理在结合完成回调使用时才最有用。因此，你可以使用 `then`、`catch` 和 `finally` 方法为批次定义完成回调。这些回调在被调用时都会接收一个 `Illuminate\Bus\Batch` 实例。

当运行多个队列工作进程时，批次中的任务将被并行处理。因此，任务完成的顺序可能与它们被添加到批次中的顺序不同。有关如何按顺序运行一系列任务的信息，请参阅关于[任务链与任务批次](#chains-and-batches)的文档。

在这个例子中，假设我们要将一批任务加入队列，每个任务处理来自 CSV 文件中指定数量的行：

```php
use App\Jobs\ImportCsv;
use Illuminate\Bus\Batch;
use Illuminate\Support\Facades\Bus;
use Throwable;

$batch = Bus::batch([
    new ImportCsv(1, 100),
    new ImportCsv(101, 200),
    new ImportCsv(201, 300),
    new ImportCsv(301, 400),
    new ImportCsv(401, 500),
])->before(function (Batch $batch) {
    // The batch has been created but no jobs have been added...
})->progress(function (Batch $batch) {
    // A single job has completed successfully...
})->then(function (Batch $batch) {
    // All jobs completed successfully...
})->catch(function (Batch $batch, Throwable $e) {
    // Batch job failure detected...
})->finally(function (Batch $batch) {
    // The batch has finished executing...
})->dispatch();

return $batch->id;
```

可通过 `$batch->id` 属性访问批次的 ID，在分发批次后，你可以使用该 ID 来[查询 Laravel 命令总线](#inspecting-batches)以获取有关该批次的信息。

> [!WARNING]
> 由于批次回调会被序列化并在稍后由 Laravel 队列执行，因此不应在回调中使用 `$this` 变量。此外，由于批处理任务被包装在数据库事务中，因此不应在任务内部执行会触发隐式提交的数据库语句。

<a id="naming-batches" name="naming-batches"></a>
#### 为批次命名

如果为批次命名，诸如 [Laravel Horizon](/php/docs/13.x/horizon) 和 [Laravel Telescope](/php/docs/13.x/telescope) 等工具可以为批次提供更友好的调试信息。要为批次分配任意名称，可以在定义批次时调用 `name` 方法：

```php
$batch = Bus::batch([
    // ...
])->then(function (Batch $batch) {
    // All jobs completed successfully...
})->name('Import CSV')->dispatch();
```

<a id="batch-connection-queue" name="batch-connection-queue"></a>
#### 批次的连接与队列

如果你想指定批处理任务应使用的连接和队列，可以使用 `onConnection` 和 `onQueue` 方法。同一批次中的所有任务都必须在相同的连接和队列中执行：

```php
$batch = Bus::batch([
    // ...
])->then(function (Batch $batch) {
    // All jobs completed successfully...
})->onConnection('redis')->onQueue('imports')->dispatch();
```

<a id="chains-and-batches" name="chains-and-batches"></a>
### 任务链与任务批次

你可以通过将[链式任务](#job-chaining)放入数组中，在批次内定义一组任务链。例如，我们可以并行执行两条任务链，并在两条任务链都处理完成后执行一个回调：

```php
use App\Jobs\ReleasePodcast;
use App\Jobs\SendPodcastReleaseNotification;
use Illuminate\Bus\Batch;
use Illuminate\Support\Facades\Bus;

Bus::batch([
    [
        new ReleasePodcast(1),
        new SendPodcastReleaseNotification(1),
    ],
    [
        new ReleasePodcast(2),
        new SendPodcastReleaseNotification(2),
    ],
])->then(function (Batch $batch) {
    // All jobs completed successfully...
})->dispatch();
```

反之，你也可以通过在[任务链](#job-chaining)中定义批次来在任务链中运行多批任务。例如，你可以先运行一批任务来发布多个播客，然后再运行一批任务来发送发布通知：

```php
use App\Jobs\FlushPodcastCache;
use App\Jobs\ReleasePodcast;
use App\Jobs\SendPodcastReleaseNotification;
use Illuminate\Support\Facades\Bus;

Bus::chain([
    new FlushPodcastCache,
    Bus::batch([
        new ReleasePodcast(1),
        new ReleasePodcast(2),
    ]),
    Bus::batch([
        new SendPodcastReleaseNotification(1),
        new SendPodcastReleaseNotification(2),
    ]),
])->dispatch();
```
<a id="adding-jobs-to-batches" name="adding-jobs-to-batches"></a>
### 向批处理中添加任务

有时，你可能会需要在批处理任务内部向该批处理添加额外的任务。当你需要批量处理数千个任务，而在 Web 请求期间分发这些任务耗时过长时，这种模式会非常有用。因此，你可以先分发一批初始的“加载器”任务，由它们向批处理中填充更多任务：

```php
$batch = Bus::batch([
    new LoadImportBatch,
    new LoadImportBatch,
    new LoadImportBatch,
])->then(function (Batch $batch) {
    // All jobs completed successfully...
})->name('Import Contacts')->dispatch();
```

在这个示例中，我们将使用 `LoadImportBatch` 任务向批处理中填充额外的任务。为此，我们可以调用通过任务的 `batch` 方法获取到的批处理实例上的 `add` 方法：

```php
use App\Jobs\ImportContacts;
use Illuminate\Support\Collection;

/**
 * Execute the job.
 */
public function handle(): void
{
    if ($this->batch()->cancelled()) {
        return;
    }

    $this->batch()->add(Collection::times(1000, function () {
        return new ImportContacts;
    }));
}
```

> [!WARNING]
> 你只能从属于同一个批处理的任务内部向该批处理添加任务。

<a id="inspecting-batches" name="inspecting-batches"></a>
### 检查批处理

传递给批处理完成回调的 `Illuminate\Bus\Batch` 实例提供了多种属性和方法，帮助你与指定的任务批处理进行交互并检查其状态：

```php
// The UUID of the batch...
$batch->id;

// The name of the batch (if applicable)...
$batch->name;

// The number of jobs assigned to the batch...
$batch->totalJobs;

// The number of jobs that have not been processed by the queue...
$batch->pendingJobs;

// The number of jobs that have failed...
$batch->failedJobs;

// The number of jobs that have been processed thus far...
$batch->processedJobs();

// The completion percentage of the batch (0-100)...
$batch->progress();

// Indicates if the batch has finished executing...
$batch->finished();

// Cancel the execution of the batch...
$batch->cancel();

// Indicates if the batch has been cancelled...
$batch->cancelled();
```

<a id="returning-batches-from-routes" name="returning-batches-from-routes"></a>
#### 从路由返回批处理

所有 `Illuminate\Bus\Batch` 实例都可以被序列化为 JSON，这意味着你可以直接从应用的路由中返回它们，从而获取包含批处理信息（包括其完成进度）的 JSON 载荷。这使得在应用界面中展示批处理的完成进度变得非常方便。

要根据 ID 检索批处理，可以使用 `Bus` 门面的 `findBatch` 方法：

```php
use Illuminate\Support\Facades\Bus;
use Illuminate\Support\Facades\Route;

Route::get('/batch/{batchId}', function (string $batchId) {
    return Bus::findBatch($batchId);
});
```

<a id="cancelling-batches" name="cancelling-batches"></a>
### 取消批处理

有时你可能需要取消某个批处理的执行。这可以通过调用 `Illuminate\Bus\Batch` 实例上的 `cancel` 方法来实现：

```php
/**
 * Execute the job.
 */
public function handle(): void
{
    if ($this->user->exceedsImportLimit()) {
        $this->batch()->cancel();

        return;
    }

    if ($this->batch()->cancelled()) {
        return;
    }
}
```

正如你在前面的示例中所注意到的，批处理中的任务通常应在继续执行前判断其对应的批处理是否已被取消。不过，为了方便起见，你也可以为任务分配 `SkipIfBatchCancelled` [中间件](#job-middleware)。顾名思义，如果任务对应的批处理已被取消，该中间件会指示 Laravel 不再处理该任务：

```php
use Illuminate\Queue\Middleware\SkipIfBatchCancelled;

/**
 * Get the middleware the job should pass through.
 */
public function middleware(): array
{
    return [new SkipIfBatchCancelled];
}
```

<a id="batch-failures" name="batch-failures"></a>
### 批处理失败

当批处理中的某个任务失败时，如果指定了 `catch` 回调，则会调用该回调。此回调仅在批处理中第一个任务失败时被调用。

<a id="allowing-failures" name="allowing-failures"></a>
#### 允许失败

当批处理中的某个任务失败时，Laravel 会自动将该批处理标记为“已取消”。如有需要，你可以禁用此行为，使单个任务失败时不会自动将批处理标记为已取消。这可以在分发批处理时调用 `allowFailures` 方法来实现：

```php
$batch = Bus::batch([
    // ...
])->then(function (Batch $batch) {
    // All jobs completed successfully...
})->allowFailures()->dispatch();
```

你还可以选择向 `allowFailures` 方法传入一个闭包，该闭包会在每次任务失败时执行：

```php
$batch = Bus::batch([
    // ...
])->allowFailures(function (Batch $batch, $exception) {
    // Handle individual job failures...
})->dispatch();
```

<a id="retrying-failed-batch-jobs" name="retrying-failed-batch-jobs"></a>
#### 重试失败的批处理任务

为了方便起见，Laravel 提供了 `queue:retry-batch` Artisan 命令，让你能够轻松重试指定批处理中所有失败的任务。该命令接收需要重试失败任务的批处理 UUID：

```shell
php artisan queue:retry-batch 32dbc76c-4f82-4749-b610-a639fe0099b5
```

<a id="pruning-batches" name="pruning-batches"></a>
### 清理批处理

如果不进行清理，`job_batches` 数据表中的记录会迅速累积。为了缓解这一问题，你应该[调度](/php/docs/13.x/scheduling) `queue:prune-batches` Artisan 命令每天运行一次：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('queue:prune-batches')->daily();
```

默认情况下，所有已完成且超过 24 小时的批处理都将被清理。你可以在调用该命令时使用 `hours` 选项来决定批处理数据的保留时长。例如，以下命令将删除所有完成时间超过 48 小时的批处理：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('queue:prune-batches --hours=48')->daily();
```

有时，你的 `job_batches` 表中可能会累积一些从未成功完成的批处理记录，例如某个任务失败且从未重试成功的批处理。你可以使用 `unfinished` 选项来指示 `queue:prune-batches` 命令清理这些未完成的批处理记录：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('queue:prune-batches --hours=48 --unfinished=72')->daily();
```

同样地，你的 `job_batches` 表中也可能会累积已取消的批处理记录。你可以使用 `cancelled` 选项来指示 `queue:prune-batches` 命令清理这些已取消的批处理记录：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('queue:prune-batches --hours=48 --cancelled=72')->daily();
```

<a id="storing-batches-in-dynamodb" name="storing-batches-in-dynamodb"></a>
### 在 DynamoDB 中存储批处理

Laravel 还支持将批处理元信息存储在 [DynamoDB](https://aws.amazon.com/dynamodb) 中，而不是关系型数据库中。不过，你需要手动创建一个 DynamoDB 表来存储所有批处理记录。

通常情况下，该表应命名为 `job_batches`，但你应根据应用 `queue` 配置文件中 `queue.batching.table` 配置项的值来命名该表。

<a id="dynamodb-batch-table-configuration" name="dynamodb-batch-table-configuration"></a>
#### DynamoDB 批处理表配置

`job_batches` 表应包含一个名为 `application` 的字符串类型主分区键以及一个名为 `id` 的字符串类型主排序键。键中的 `application` 部分将包含应用在 `app` 配置文件的 `name` 配置项中定义的应用名称。由于应用名称是 DynamoDB 表键的一部分，你可以使用同一张表为多个 Laravel 应用存储任务批处理。

此外，如果你想利用[自动批处理清理](#pruning-batches-in-dynamodb)功能，还可以为该表定义 `ttl` 属性。

<a id="dynamodb-configuration" name="dynamodb-configuration"></a>
#### DynamoDB 配置

接下来，安装 AWS SDK，以便你的 Laravel 应用能够与 Amazon DynamoDB 通信：

```shell
composer require aws/aws-sdk-php
```

然后，将 `queue.batching.driver` 配置项的值设为 `dynamodb`。此外，你还应在 `batching` 配置数组中定义 `key`、`secret` 和 `region` 配置项。这些配置项将用于向 AWS 进行身份验证。使用 `dynamodb` 驱动时，不再需要 `queue.batching.database` 配置项：

```php
'batching' => [
    'driver' => env('QUEUE_BATCHING_DRIVER', 'dynamodb'),
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    'table' => 'job_batches',
],
```

<a id="pruning-batches-in-dynamodb" name="pruning-batches-in-dynamodb"></a>
#### 在 DynamoDB 中清理批处理

当使用 [DynamoDB](https://aws.amazon.com/dynamodb) 存储任务批处理信息时，通常用于清理关系型数据库中批处理的命令将无法使用。相反，你可以利用 [DynamoDB 的原生 TTL 功能](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)来自动移除旧的批处理记录。

如果你为 DynamoDB 表定义了 `ttl` 属性，则可以定义配置参数来指示 Laravel 如何清理批处理记录。`queue.batching.ttl_attribute` 配置项定义了保存 TTL 的属性名称，而 `queue.batching.ttl` 配置项定义了自记录上次更新起经过多少秒后可以从 DynamoDB 表中移除该批处理记录：

```php
'batching' => [
    'driver' => env('QUEUE_BATCHING_DRIVER', 'dynamodb'),
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    'table' => 'job_batches',
    'ttl_attribute' => 'ttl',
    'ttl' => 60 * 60 * 24 * 7, // 7 days...
],
```

<a id="queueing-closures" name="queueing-closures"></a>
## 将闭包加入队列

除了将任务类分发到队列外，你也可以分发闭包。这对于需要在当前请求周期之外执行的快速、简单的任务非常合适。将闭包分发到队列时，闭包的代码内容会经过加密签名，从而防止其在传输过程中被篡改：

```php
use App\Models\Podcast;

$podcast = Podcast::find(1);

dispatch(function () use ($podcast) {
    $podcast->publish();
});
```

你可以使用 `name` 方法为队列中的闭包指定一个名称，该名称可用于队列报告仪表板，也会由 `queue:work` 命令显示：

```php
dispatch(function () {
    // ...
})->name('Publish Podcast');
```

使用 `catch` 方法，你可以提供一个闭包，如果入队的闭包在耗尽所有队列[配置的重试次数](#max-job-attempts-and-timeout)后仍未能成功完成，则会执行该闭包：

```php
use Throwable;

dispatch(function () use ($podcast) {
    $podcast->publish();
})->catch(function (Throwable $e) {
    // This job has failed...
});
```

> [!WARNING]
> 由于 `catch` 回调会被序列化并在稍后由 Laravel 队列执行，因此你不应在 `catch` 回调中使用 `$this` 变量。

<a id="running-the-queue-worker" name="running-the-queue-worker"></a>
## 运行队列工作进程

<a id="the-queue-work-command" name="the-queue-work-command"></a>
### `queue:work` 命令

Laravel 提供了一个 Artisan 命令，用于启动队列工作进程并在新任务被推送到队列时对其进行处理。你可以使用 `queue:work` Artisan 命令来运行工作进程。请注意，一旦 `queue:work` 命令启动，它将持续运行，直到你手动停止它或关闭终端：

```shell
php artisan queue:work
```

> [!NOTE]
> 为了让 `queue:work` 进程在后台持久运行，你应该使用诸如 [Supervisor](#supervisor-configuration) 之类的进程监控工具，以确保队列工作进程不会停止运行。

如果你希望在命令输出中包含已处理的任务 ID、连接名称和队列名称，可以在调用 `queue:work` 命令时加上 `-v` 标志：

```shell
php artisan queue:work -v
```

请记住，队列工作进程是长生命周期的进程，并将启动后的应用状态保存在内存中。因此，在它们启动后，不会察觉到代码库中的变更。所以，在部署过程中，请务必[重启队列工作进程](#queue-workers-and-deployment)。此外，请记住应用创建或修改的任何静态状态都不会在任务之间自动重置。

或者，你也可以运行 `queue:listen` 命令。使用 `queue:listen` 命令时，当你想重新加载更新后的代码或重置应用状态时无需手动重启工作进程；不过，该命令的效率明显低于 `queue:work` 命令：

```shell
php artisan queue:listen
```

<a id="running-multiple-queue-workers" name="running-multiple-queue-workers"></a>
#### 运行多个队列工作进程

要为队列分配多个工作进程以并发处理任务，只需启动多个 `queue:work` 进程即可。在本地可以通过终端的多个标签页来实现，在生产环境中则可以通过进程管理器的配置项来实现。[使用 Supervisor 时](#supervisor-configuration)，可以使用 `numprocs` 配置项。

<a id="specifying-the-connection-queue" name="specifying-the-connection-queue"></a>
#### 指定连接和队列

你还可以指定工作进程应使用的队列连接。传递给 `work` 命令的连接名称应与 `config/queue.php` 配置文件中定义的某个连接相对应：

```shell
php artisan queue:work redis
```

默认情况下，`queue:work` 命令仅处理给定连接上默认队列的任务。不过，你可以通过只处理给定连接上的特定队列来进一步自定义队列工作进程。例如，如果你的所有邮件都在 `redis` 队列连接的 `emails` 队列中处理，可以执行以下命令来启动一个只处理该队列的工作进程：

```shell
php artisan queue:work redis --queue=emails
```

<a id="processing-a-specified-number-of-jobs" name="processing-a-specified-number-of-jobs"></a>
#### 处理指定数量的任务

可以使用 `--once` 选项来指示工作进程仅处理队列中的单个任务：

```shell
php artisan queue:work --once
```

可以使用 `--max-jobs` 选项来指示工作进程在处理给定数量的任务后退出。将此选项与 [Supervisor](#supervisor-configuration) 结合使用时非常有用，这样工作进程在处理完一定数量的任务后会自动重启，从而释放可能累积的内存：

```shell
php artisan queue:work --max-jobs=1000
```

<a id="processing-all-queued-jobs-then-exiting" name="processing-all-queued-jobs-then-exiting"></a>
#### 处理所有队列任务后退出

可以使用 `--stop-when-empty` 选项来指示工作进程在处理完所有任务后优雅退出。当你在 Docker 容器中处理 Laravel 队列，并希望在队列为空后关闭容器时，此选项非常有用：

```shell
php artisan queue:work --stop-when-empty
```

<a id="processing-jobs-for-a-given-number-of-seconds" name="processing-jobs-for-a-given-number-of-seconds"></a>
#### 在指定秒数内处理任务

可以使用 `--max-time` 选项来指示工作进程在处理任务达到指定秒数后退出。将此选项与 [Supervisor](#supervisor-configuration) 结合使用时非常有用，这样工作进程在运行指定时长后会自动重启，从而释放可能累积的内存：

```shell
# Process jobs for one hour and then exit...
php artisan queue:work --max-time=3600
```

<a id="worker-sleep-duration" name="worker-sleep-duration"></a>
#### 工作进程休眠时间

当队列中有可用任务时，工作进程会连续处理任务，任务之间没有任何延迟。不过，`sleep` 选项决定了在没有可用任务时工作进程将“休眠”多少秒。当然，在休眠期间，工作进程不会处理任何新任务：

```shell
php artisan queue:work --sleep=3
```

<a id="maintenance-mode-queues" name="maintenance-mode-queues"></a>
#### 维护模式与队列

当应用处于[维护模式](/php/docs/13.x/configuration#maintenance-mode)时，队列中的任务将不会被处理。一旦应用退出维护模式，任务将继续像往常一样被处理。

如果希望即使在启用了维护模式的情况下也强制队列工作进程处理任务，可以使用 `--force` 选项：

```shell
php artisan queue:work --force
```

<a id="resource-considerations" name="resource-considerations"></a>
#### 资源注意事项

`--memory` 选项指定了工作进程应退出的内存上限（单位为 MB）。默认情况下，此上限为 128 MB。你也可以指定 PHP 所配置的 `memory_limit` 的百分比：

```shell
php artisan queue:work --memory=60%
```

基于百分比的限制要求 PHP 的 `memory_limit` 为有限值。如果 PHP 的内存限制为无限制（`-1`），请改用以 MB 为单位的限制。像 [Supervisor](#supervisor-configuration) 这样的进程监控工具可以在工作进程退出后自动将其重启。

守护进程模式的队列工作进程不会在处理每个任务之前“重启”框架。因此，你应在每个任务完成后释放所有占用较多资源的句柄或对象。例如，如果你正在使用 [GD 库](https://www.php.net/manual/en/book.image.php)进行[图像处理](/php/docs/13.x/images)，应在处理完图像后使用 `imagedestroy` 释放内存。

<a id="queue-priorities" name="queue-priorities"></a>
### 队列优先级

有时你可能希望为队列的处理设置优先级。例如，在 `config/queue.php` 配置文件中，你可能将 `redis` 连接的默认 `queue` 设置为 `low`。但偶尔你可能希望像这样将任务推送到 `high` 优先级队列：

```php
dispatch((new Job)->onQueue('high'));
```

要启动一个确保在处理 `low` 队列上的任何任务之前先处理完 `high` 队列中所有任务的工作进程，请向 `work` 命令传递一个以逗号分隔的队列名称列表：

```shell
php artisan queue:work --queue=high,low
```
<a id="queue-workers-and-deployment" name="queue-workers-and-deployment"></a>
### 队列工作进程与部署

由于队列工作进程是常驻进程，若不重启，它们将无法感知代码的更改。因此，部署使用队列工作进程的应用时，最简单的方法就是在部署过程中重启工作进程。你可以通过执行 `queue:restart` 命令来优雅地重启所有工作进程：

```shell
php artisan queue:restart
```

该命令会指示所有队列工作进程在处理完当前任务后优雅退出，从而确保不会丢失任何现有任务。由于执行 `queue:restart` 命令后队列工作进程会退出，因此你应当运行诸如 [Supervisor](#supervisor-configuration) 之类的进程管理器来自动重启队列工作进程。

> [!NOTE]
> 队列使用[缓存](/php/docs/13.x/cache)来存储重启信号，因此在使用此功能之前，你应确认应用已正确配置缓存驱动。

<a id="reacting-to-worker-signals" name="reacting-to-worker-signals"></a>
### 响应工作进程信号

当队列工作进程在处理任务期间收到诸如 `SIGQUIT`、`SIGTERM` 或 `SIGINT` 等终止信号时，工作进程会在退出前完成当前任务。不过，你的任务可能需要在服务器或容器编排器停止进程之前对该信号作出响应。例如，一个长时间运行的导入任务可能需要停止拉取新记录并保存当前的进度。

要在任务内部响应工作进程信号，请实现 `Illuminate\Contracts\Queue\Interruptible` 接口，并在任务上定义一个 `interrupted` 方法。工作进程收到的信号编号将传递给 `interrupted` 方法：

```php
<?php

namespace App\Jobs;

use App\Models\Import;
use Illuminate\Contracts\Queue\Interruptible;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ImportProducts implements ShouldQueue, Interruptible
{
    use Queueable;

    protected bool $shouldStop = false;

    /**
     * Create a new job instance.
     */
    public function __construct(
        public Import $import,
    ) {}

    /**
     * Execute the job.
     */
    public function handle(): void
    {
        foreach ($this->import->pendingRows() as $row) {
            if ($this->shouldStop) {
                break;
            }

            // Import the product row...
        }

        $this->import->saveProgress();
    }

    /**
     * Handle a signal received by the queue worker.
     */
    public function interrupted(int $signal): void
    {
        $this->shouldStop = true;
    }
}
```

只有在任务当前正在运行时工作进程收到进程信号，才会调用 `interrupted` 方法。它不能替代[超时设置](#worker-timeouts)或任务的 [`failed` 方法](#cleaning-up-after-failed-jobs)。

<a id="job-expirations-and-timeouts" name="job-expirations-and-timeouts"></a>
### 任务过期与超时

<a id="job-expiration" name="job-expiration"></a>
#### 任务过期

在 `config/queue.php` 配置文件中，每个队列连接都定义了一个 `retry_after` 选项。该选项指定队列连接在重试正在处理的任务之前应等待多少秒。例如，如果将 `retry_after` 的值设为 `90`，那么当任务已处理 90 秒而既未被释放也未被删除时，该任务将被释放回队列。通常情况下，你应将 `retry_after` 的值设置为任务在合理情况下完成处理所需的最大秒数。

> [!WARNING]
> 唯一不包含 `retry_after` 值的队列连接是 Amazon SQS。SQS 将根据在 AWS 控制台中管理的[默认可见性超时（Default Visibility Timeout）](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/AboutVT.html)来重试任务。

<a id="worker-timeouts" name="worker-timeouts"></a>
#### 工作进程超时

`queue:work` Artisan 命令提供了一个 `--timeout` 选项。默认情况下，`--timeout` 的值为 60 秒。如果某个任务的处理时间超过了超时值所指定的秒数，正在处理该任务的工作进程将报错退出。通常，工作进程会由[服务器上配置的进程管理器](#supervisor-configuration)自动重启：

```shell
php artisan queue:work --timeout=60
```

`retry_after` 配置选项和 `--timeout` 命令行选项有所不同，但它们协同工作，以确保任务不会丢失，并且任务仅被成功处理一次。

> [!WARNING]
> `--timeout` 的值始终应比 `retry_after` 配置值至少短几秒。这可以确保正在处理卡死任务的工作进程总是在任务被重试之前被终止。如果你的 `--timeout` 选项长于 `retry_after` 配置值，任务可能会被处理两次。

<a id="pausing-and-resuming-queue-workers" name="pausing-and-resuming-queue-workers"></a>
### 暂停和恢复队列工作进程

有时，你可能需要临时阻止队列工作进程处理新任务，而无需完全停止工作进程。例如，你可能希望在系统维护期间暂停任务处理。Laravel 提供了 `queue:pause` 和 `queue:continue` Artisan 命令来暂停和恢复队列工作进程。

要暂停特定队列，请提供队列连接名称和队列名称：

```shell
php artisan queue:pause database:default
```

在此示例中，`database` 是队列连接名称，`default` 是队列名称。一旦队列被暂停，任何正在处理该队列任务的工作进程将继续完成其当前任务，但在队列恢复之前不会拾取任何新任务。

要暂停所有连接上所有队列的任务处理，请使用 `--all` 选项：

```shell
php artisan queue:pause --all
```

要恢复已暂停队列上的任务处理，请使用 `queue:continue` 命令：

```shell
php artisan queue:continue database:default
```

要恢复所有连接上所有队列的任务处理，请在 `queue:resume` 命令中使用 `--all` 选项：

```shell
php artisan queue:resume --all
```

恢复队列后，工作进程将立即开始处理该队列中的新任务。恢复所有队列不会恢复被单独暂停的队列。请注意，暂停队列并不会停止工作进程本身——它只会阻止工作进程从指定队列处理新任务。

<a id="worker-restart-and-pause-signals" name="worker-restart-and-pause-signals"></a>
#### 工作进程重启与暂停信号

默认情况下，队列工作进程会在每次任务迭代时轮询缓存驱动以检查重启和暂停信号。虽然这种轮询对于响应 `queue:restart` 和 `queue:pause` 命令至关重要，但它确实会带来少量的性能开销。

如果你需要优化性能且不需要这些中断功能，可以通过在 `Queue` 门面上调用 `withoutInterruptionPolling` 方法来全局禁用此轮询。这通常应在 `AppServiceProvider` 的 `boot` 方法中完成：

```php
use Illuminate\Support\Facades\Queue;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Queue::withoutInterruptionPolling();
}
```

或者，你也可以通过设置 `Illuminate\Queue\Worker` 类上的静态 `$restartable` 或 `$pausable` 属性，分别禁用重启或暂停轮询：

```php
use Illuminate\Queue\Worker;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Worker::$restartable = false;
    Worker::$pausable = false;
}
```

> [!WARNING]
> 禁用中断轮询后，工作进程将不再响应 `queue:restart` 或 `queue:pause` 命令（取决于禁用了哪些功能）。

<a id="supervisor-configuration" name="supervisor-configuration"></a>
## Supervisor 配置

在生产环境中，你需要一种方法来保持 `queue:work` 进程持续运行。`queue:work` 进程可能会因多种原因而停止运行，例如超出工作进程超时时间或执行了 `queue:restart` 命令。

因此，你需要配置一个进程监控器，在 `queue:work` 进程退出时检测到它并自动重启。此外，进程监控器还允许你指定希望并发运行的 `queue:work` 进程数量。Supervisor 是 Linux 环境中常用的进程监控器，我们将在下文讨论如何配置它。

<a id="installing-supervisor" name="installing-supervisor"></a>
#### 安装 Supervisor

Supervisor 是适用于 Linux 操作系统的进程监控器，如果 `queue:work` 进程失败，它会自动重启它们。要在 Ubuntu 上安装 Supervisor，可以使用以下命令：

```shell
sudo apt-get install supervisor
```

> [!NOTE]
> 如果自行配置和管理 Supervisor 让你感到繁琐，可以考虑使用 [Laravel Cloud](https://cloud.laravel.com)，它为运行 Laravel 队列工作进程提供了完全托管的平台。

<a id="configuring-supervisor" name="configuring-supervisor"></a>
#### 配置 Supervisor

Supervisor 配置文件通常存储在 `/etc/supervisor/conf.d` 目录中。在此目录内，你可以创建任意数量的配置文件，用于指示 Supervisor 应如何监控你的进程。例如，让我们创建一个用于启动和监控 `queue:work` 进程的 `laravel-worker.conf` 文件：

```ini
[program:laravel-worker]
process_name=%(program_name)s_%(process_num)02d
command=php /home/forge/app.com/artisan queue:work --sleep=3 --tries=3 --max-time=3600
autostart=true
autorestart=true
stopasgroup=true
killasgroup=true
user=forge
numprocs=8
redirect_stderr=true
stdout_logfile=/home/forge/app.com/worker.log
stopwaitsecs=3600
```

在此示例中，`numprocs` 指令会指示 Supervisor 运行 8 个 `queue:work` 进程并监控所有这些进程，如果它们失败则自动重启。你应修改配置中的 `command` 指令，以反映你所需的队列连接和工作进程选项。

> [!WARNING]
> 你应确保 `stopwaitsecs` 的值大于运行时间最长的任务所消耗的秒数。否则，Supervisor 可能会在任务完成处理之前将其强行终止。

<a id="starting-supervisor" name="starting-supervisor"></a>
#### 启动 Supervisor

创建配置文件后，你可以使用以下命令更新 Supervisor 配置并启动进程：

```shell
sudo supervisorctl reread

sudo supervisorctl update

sudo supervisorctl start "laravel-worker:*"
```

有关 Supervisor 的更多信息，请参阅 [Supervisor 文档](http://supervisord.org/index.html)。

<a id="dealing-with-failed-jobs" name="dealing-with-failed-jobs"></a>
## 处理失败的任务

有时，你放入队列的任务会执行失败。别担心，事情并不总是按计划进行！Laravel 提供了一种便捷的方法来[指定任务应尝试的最大次数](#max-job-attempts-and-timeout)。当异步任务超过此尝试次数后，它将被插入到 `failed_jobs` 数据库表中。失败的[同步分发的任务](/php/docs/13.x/queues#synchronous-dispatching)不会存储在此表中，其异常会由应用立即处理。

新建的 Laravel 应用通常已经包含用于创建 `failed_jobs` 表的数据库迁移。但是，如果你的应用中不包含此表的迁移，你可以使用 `make:queue-failed-table` 命令来创建该迁移：

```shell
php artisan make:queue-failed-table

php artisan migrate
```

运行[队列工作进程](#running-the-queue-worker)时，你可以使用 `queue:work` 命令上的 `--tries` 开关来指定任务应尝试的最大次数。如果你未为 `--tries` 选项指定值，任务将仅尝试一次，或按照任务类的 `Tries` 特性所指定的次数进行尝试：

```shell
php artisan queue:work redis --tries=3
```

使用 `--backoff` 选项，你可以指定在重试遇到异常的任务之前 Laravel 应等待多少秒。默认情况下，任务会立即被释放回队列，以便再次尝试：

```shell
php artisan queue:work redis --tries=3 --backoff=3
```

如果你希望按单个任务配置 Laravel 在重试遇到异常的任务前应等待的秒数，可以在任务类上使用 `Backoff` 特性：

```php
<?php

namespace App\Jobs;

use Illuminate\Queue\Attributes\Backoff;

#[Backoff(3)]
class ProcessPodcast implements ShouldQueue
{
    // ...
}
```

如果你需要更复杂的逻辑来确定任务的退避时间，可以在任务类上定义一个 `backoff` 方法：

```php
/**
 * Calculate the number of seconds to wait before retrying the job.
 */
public function backoff(): int
{
    return 3;
}
```

你可以通过定义退避值数组来轻松配置“指数”退避。在此示例中，第一次重试的延迟将为 1 秒，第二次重试为 5 秒，第三次重试为 10 秒，如果还有剩余尝试次数，后续每次重试都将延迟 10 秒：

```php
<?php

namespace App\Jobs;

use Illuminate\Queue\Attributes\Backoff;

#[Backoff([1, 5, 10])]
class ProcessPodcast implements ShouldQueue
{
    // ...
}
```

<a id="cleaning-up-after-failed-jobs" name="cleaning-up-after-failed-jobs"></a>
### 失败任务后的清理

当某个任务失败时，你可能希望向用户发送警报，或回滚该任务已部分完成的操作。为此，你可以在任务类上定义一个 `failed` 方法。导致任务失败的 `Throwable` 实例将被传递给 `failed` 方法：

```php
<?php

namespace App\Jobs;

use App\Models\Podcast;
use App\Services\AudioProcessor;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Throwable;

class ProcessPodcast implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct(
        public Podcast $podcast,
    ) {}

    /**
     * Execute the job.
     */
    public function handle(AudioProcessor $processor): void
    {
        // Process uploaded podcast...
    }

    /**
     * Handle a job failure.
     */
    public function failed(?Throwable $exception): void
    {
        // Send user notification of failure, etc...
    }
}
```

> [!WARNING]
> 在调用 `failed` 方法之前会实例化一个新的任务实例；因此，在 `handle` 方法中对类属性所做的任何修改都将丢失。

失败的任务不一定是指遇到了未捕获异常的任务。当任务耗尽了所有允许的尝试次数时，也可能被视为失败。这些尝试次数可能通过以下几种方式消耗：

<div class="content-list" markdown="1">

- 任务超时。
- 任务在执行期间遇到未捕获的异常。
- 任务被手动或由中间件释放回队列。

</div>

如果最后一次尝试因任务执行期间抛出的异常而失败，该异常将被传递给任务的 `failed` 方法。但是，如果任务因达到允许的最大尝试次数而失败，则 `$exception` 将是 `Illuminate\Queue\MaxAttemptsExceededException` 的实例。同样，如果任务因超出配置的超时时间而失败，则 `$exception` 将是 `Illuminate\Queue\TimeoutExceededException` 的实例。

<a id="retrying-failed-jobs" name="retrying-failed-jobs"></a>
### 重试失败的任务

要查看已插入到 `failed_jobs` 数据库表中的所有失败任务，可以使用 `queue:failed` Artisan 命令：

```shell
php artisan queue:failed
```

`queue:failed` 命令将列出任务 ID、连接、队列、失败时间以及其他有关该任务的信息。任务 ID 可用于重试失败的任务。例如，要重试 ID 为 `ce7bb17c-cdd8-41f0-a8ec-7b4fef4e5ece` 的失败任务，请执行以下命令：

```shell
php artisan queue:retry ce7bb17c-cdd8-41f0-a8ec-7b4fef4e5ece
```

如有需要，你可以向该命令传递多个 ID：

```shell
php artisan queue:retry ce7bb17c-cdd8-41f0-a8ec-7b4fef4e5ece 91401d2c-0784-4f43-824c-34f94a33c24d
```

你也可以重试特定队列中所有失败的任务：

```shell
php artisan queue:retry --queue=name
```

要重试所有失败的任务，请执行 `queue:retry` 命令并传入 `all` 作为 ID：

```shell
php artisan queue:retry all
```

如果你想删除一个失败的任务，可以使用 `queue:forget` 命令：

```shell
php artisan queue:forget 91401d2c-0784-4f43-824c-34f94a33c24d
```

> [!NOTE]
> 使用 [Horizon](/php/docs/13.x/horizon) 时，你应使用 `horizon:forget` 命令来删除失败的任务，而不是 `queue:forget` 命令。

要从 `failed_jobs` 表中删除所有失败的任务，可以使用 `queue:flush` 命令：

```shell
php artisan queue:flush
```

`queue:flush` 命令会从队列中删除所有失败的任务记录，无论该任务是何时失败的。你可以使用 `--hours` 选项，仅删除指定小时数之前或更早失败的任务：

```shell
php artisan queue:flush --hours=48
```

<a id="ignoring-missing-models" name="ignoring-missing-models"></a>
### 忽略缺失的模型

将 Eloquent 模型注入任务时，该模型会在放入队列之前自动序列化，并在处理任务时从数据库中重新检索。但是，如果在任务等待工作进程处理期间该模型已被删除，你的任务可能会因 `ModelNotFoundException` 而失败。

为了方便起见，你可以在任务类上使用 `DeleteWhenMissingModels` 特性，选择自动删除包含缺失模型的任务。当存在此特性时，Laravel 将静默丢弃该任务而不会引发异常：

```php
<?php

namespace App\Jobs;

use Illuminate\Queue\Attributes\DeleteWhenMissingModels;

#[DeleteWhenMissingModels]
class ProcessPodcast implements ShouldQueue
{
    // ...
}
```
<a id="pruning-failed-jobs" name="pruning-failed-jobs"></a>
### 清理失败的任务

你可以通过调用 `queue:prune-failed` Artisan 命令来清理应用 `failed_jobs` 表中的记录：

```shell
php artisan queue:prune-failed
```

默认情况下，所有超过 24 小时的失败任务记录都将被清理。如果你向该命令提供 `--hours` 选项，则仅保留最近 N 小时内插入的失败任务记录。例如，以下命令将删除 48 小时之前插入的所有失败任务记录：

```shell
php artisan queue:prune-failed --hours=48
```

<a id="storing-failed-jobs-in-dynamodb" name="storing-failed-jobs-in-dynamodb"></a>
### 在 DynamoDB 中存储失败的任务

Laravel 还支持将失败任务记录存储在 [DynamoDB](https://aws.amazon.com/dynamodb) 中，而不是关系型数据库表中。不过，你必须手动创建一个 DynamoDB 表来存储所有失败的任务记录。通常，该表应命名为 `failed_jobs`，但你应该根据应用 `queue` 配置文件中 `queue.failed.table` 配置项的值来命名该表。

`failed_jobs` 表应具有一个名为 `application` 的字符串主分区键和一个名为 `uuid` 的字符串主排序键。键的 `application` 部分将包含应用 `app` 配置文件中 `name` 配置项定义的应用名称。由于应用名称是 DynamoDB 表键的一部分，你可以使用同一个表来存储多个 Laravel 应用的失败任务。

此外，请确保安装 AWS SDK，以便你的 Laravel 应用能够与 Amazon DynamoDB 通信：

```shell
composer require aws/aws-sdk-php
```

接下来，将 `queue.failed.driver` 配置选项的值设置为 `dynamodb`。此外，你还应在失败任务配置数组中定义 `key`、`secret` 和 `region` 配置选项。这些选项将用于向 AWS 进行身份验证。使用 `dynamodb` 驱动时，不需要 `queue.failed.database` 配置选项：

```php
'failed' => [
    'driver' => env('QUEUE_FAILED_DRIVER', 'dynamodb'),
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    'table' => 'failed_jobs',
],
```

<a id="disabling-failed-job-storage" name="disabling-failed-job-storage"></a>
### 禁用失败任务存储

你可以通过将 `queue.failed.driver` 配置选项的值设置为 `null`，指示 Laravel 丢弃失败的任务而不进行存储。通常，这可以通过 `QUEUE_FAILED_DRIVER` 环境变量来完成：

```ini
QUEUE_FAILED_DRIVER=null
```

<a id="failed-job-events" name="failed-job-events"></a>
### 失败任务事件

如果你想注册一个在任务失败时调用的事件监听器，可以使用 `Queue` 门面的 `failing` 方法。例如，我们可以在 Laravel 自带的 `AppServiceProvider` 的 `boot` 方法中为该事件附加一个闭包：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Queue;
use Illuminate\Support\ServiceProvider;
use Illuminate\Queue\Events\JobFailed;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        // ...
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Queue::failing(function (JobFailed $event) {
            // $event->connectionName
            // $event->job
            // $event->exception
        });
    }
}
```

<a id="clearing-jobs-from-queues" name="clearing-jobs-from-queues"></a>
## 从队列中清除任务

> [!NOTE]
> 使用 [Horizon](/php/docs/13.x/horizon) 时，你应该使用 `horizon:clear` 命令来清除队列中的任务，而不是 `queue:clear` 命令。

如果你想从默认连接的默认队列中删除所有任务，可以使用 `queue:clear` Artisan 命令：

```shell
php artisan queue:clear
```

你还可以提供 `connection` 参数和 `queue` 选项，以从指定连接和队列中删除任务：

```shell
php artisan queue:clear redis --queue=emails
```

> [!WARNING]
> 从队列中清除任务仅适用于 SQS、Redis 和数据库队列驱动。此外，SQS 消息删除过程最多需要 60 秒，因此在你清除队列后的最多 60 秒内发送到 SQS 队列的任务也可能会被删除。

<a id="monitoring-your-queues" name="monitoring-your-queues"></a>
## 监控队列

如果你的队列突然涌入大量任务，可能会变得不堪重负，导致任务完成的等待时间过长。如果需要，Laravel 可以在队列任务数量超过指定阈值时向你发出警报。

首先，你应该调度 `queue:monitor` 命令[每分钟运行一次](/php/docs/13.x/scheduling)。该命令接受你希望监控的队列名称以及期望的任务数量阈值：

```shell
php artisan queue:monitor redis:default,redis:deployments --max=100
```

仅调度此命令并不足以触发通知来提醒你队列处于过载状态。当该命令检测到队列中的任务数量超过阈值时，将派发 `Illuminate\Queue\Events\QueueBusy` 事件。你可以在应用的 `AppServiceProvider` 中监听此事件，以便向你或你的开发团队发送通知：

```php
use App\Notifications\QueueHasLongWaitTime;
use Illuminate\Queue\Events\QueueBusy;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\Notification;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(function (QueueBusy $event) {
        Notification::route('mail', 'dev@example.com')
            ->notify(new QueueHasLongWaitTime(
                $event->connectionName,
                $event->queue,
                $event->size
            ));
    });
}
```

<a id="testing" name="testing"></a>
## 测试

在测试派发任务的代码时，你可能希望指示 Laravel 不要真正执行任务本身，因为任务的代码可以独立于派发它的代码进行直接测试。当然，要测试任务本身，你可以在测试中实例化一个任务实例并直接调用 `handle` 方法。

你可以使用 `Queue` 门面的 `fake` 方法来阻止队列任务真正被推送到队列中。调用 `Queue` 门面的 `fake` 方法后，你就可以断言应用是否尝试将任务推送到队列：

```php tab=Pest
<?php

use App\Jobs\AnotherJob;
use App\Jobs\ShipOrder;
use Illuminate\Support\Facades\Queue;

test('orders can be shipped', function () {
    Queue::fake();

    // Perform order shipping...

    // Assert that no jobs were pushed...
    Queue::assertNothingPushed();

    // Assert a job was pushed to a given queue...
    Queue::assertPushedOn('queue-name', ShipOrder::class);

    // Assert a job was pushed
    Queue::assertPushed(ShipOrder::class);

    // Assert a job was pushed exactly once...
    Queue::assertPushedOnce(ShipOrder::class);

    // Assert a job was pushed twice...
    Queue::assertPushedTimes(ShipOrder::class, 2);

    // Assert a job was not pushed...
    Queue::assertNotPushed(AnotherJob::class);

    // Assert that a closure was pushed to the queue...
    Queue::assertClosurePushed();

    // Assert that a closure was not pushed...
    Queue::assertClosureNotPushed();

    // Assert the total number of jobs that were pushed...
    Queue::assertCount(3);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Jobs\AnotherJob;
use App\Jobs\ShipOrder;
use Illuminate\Support\Facades\Queue;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_orders_can_be_shipped(): void
    {
        Queue::fake();

        // Perform order shipping...

        // Assert that no jobs were pushed...
        Queue::assertNothingPushed();

        // Assert a job was pushed to a given queue...
        Queue::assertPushedOn('queue-name', ShipOrder::class);

        // Assert a job was pushed
        Queue::assertPushed(ShipOrder::class);

        // Assert a job was pushed exactly once...
        Queue::assertPushedOnce(ShipOrder::class);

        // Assert a job was pushed twice...
        Queue::assertPushedTimes(ShipOrder::class, 2);

        // Assert a job was not pushed...
        Queue::assertNotPushed(AnotherJob::class);

        // Assert that a closure was pushed to the queue...
        Queue::assertClosurePushed();

        // Assert that a closure was not pushed...
        Queue::assertClosureNotPushed();

        // Assert the total number of jobs that were pushed...
        Queue::assertCount(3);
    }
}
```

你可以向 `assertPushed`、`assertNotPushed`、`assertClosurePushed` 或 `assertClosureNotPushed` 方法传递一个闭包，以断言推送的任务是否通过给定的“真值测试”。如果至少有一个推送的任务通过了给定的真值测试，则断言成功：

```php
use Illuminate\Queue\CallQueuedClosure;

Queue::assertPushed(function (ShipOrder $job) use ($order) {
    return $job->order->id === $order->id;
});

Queue::assertClosurePushed(function (CallQueuedClosure $job) {
    return $job->name === 'validate-order';
});
```

或者，你也可以将一个包含预期属性值的数组作为第二个参数传递给 `assertPushed` 或 `assertNotPushed`，或者作为第三个参数传递给 `assertPushedOn`：

```php
Queue::assertPushed(ShipOrder::class, ['order' => $order]);

Queue::assertPushedOn('shipping', ShipOrder::class, ['order' => $order]);
```

所有指定的属性都必须匹配。值使用严格相等进行比较，而 Eloquent 模型则使用其 `is` 方法进行比较。`Bus` 门面的 `assertDispatched`、`assertNotDispatched`、`assertDispatchedSync` 和 `assertDispatchedAfterResponse` 方法也接受一个包含预期属性值的数组作为第二个参数。

<a id="faking-a-subset-of-jobs" name="faking-a-subset-of-jobs"></a>
### 模拟部分任务

如果你只需要模拟特定的任务，同时允许其他任务正常执行，可以将需要模拟的任务类名传递给 `fake` 方法：

```php tab=Pest
test('orders can be shipped', function () {
    Queue::fake([
        ShipOrder::class,
    ]);

    // Perform order shipping...

    // Assert a job was pushed twice...
    Queue::assertPushedTimes(ShipOrder::class, 2);
});
```

```php tab=PHPUnit
public function test_orders_can_be_shipped(): void
{
    Queue::fake([
        ShipOrder::class,
    ]);

    // Perform order shipping...

    // Assert a job was pushed twice...
    Queue::assertPushedTimes(ShipOrder::class, 2);
}
```

你可以使用 `except` 方法模拟除指定一组任务之外的所有任务：

```php
Queue::fake()->except([
    ShipOrder::class,
]);
```

<a id="testing-job-chains" name="testing-job-chains"></a>
### 测试任务链

要测试任务链，你需要使用 `Bus` 门面的模拟功能。`Bus` 门面的 `assertChained` 方法可用于断言是否派发了[任务链](/php/docs/13.x/queues#job-chaining)。`assertChained` 方法接受一个链式任务数组作为其第一个参数：

```php
use App\Jobs\RecordShipment;
use App\Jobs\ShipOrder;
use App\Jobs\UpdateInventory;
use Illuminate\Support\Facades\Bus;

Bus::fake();

// ...

Bus::assertChained([
    ShipOrder::class,
    RecordShipment::class,
    UpdateInventory::class
]);
```

如上例所示，链式任务数组可以是由任务类名组成的数组。不过，你也可以提供由实际任务实例组成的数组。这样做时，Laravel 将确保这些任务实例与你的应用派发的链式任务属于相同的类并具有相同的属性值：

```php
Bus::assertChained([
    new ShipOrder,
    new RecordShipment,
    new UpdateInventory,
]);
```

你可以使用 `assertDispatchedWithoutChain` 方法来断言某个任务在推送时没有附带任务链：

```php
Bus::assertDispatchedWithoutChain(ShipOrder::class);
```

<a id="testing-chain-modifications" name="testing-chain-modifications"></a>
#### 测试任务链修改

如果链式任务[向现有任务链前插或追加了任务](#adding-jobs-to-the-chain)，你可以使用该任务的 `assertHasChain` 方法来断言该任务具有预期的剩余任务链：

```php
$job = new ProcessPodcast;

$job->handle();

$job->assertHasChain([
    new TranscribePodcast,
    new OptimizePodcast,
    new ReleasePodcast,
]);
```

`assertDoesntHaveChain` 方法可用于断言该任务的剩余任务链为空：

```php
$job->assertDoesntHaveChain();
```

<a id="testing-chained-batches" name="testing-chained-batches"></a>
#### 测试链式批处理

如果你的任务链[包含任务批处理](#chains-and-batches)，你可以通过在链断言中插入 `Bus::chainedBatch` 定义，来断言链式批处理符合你的预期：

```php
use App\Jobs\ShipOrder;
use App\Jobs\UpdateInventory;
use Illuminate\Bus\PendingBatch;
use Illuminate\Support\Facades\Bus;

Bus::assertChained([
    new ShipOrder,
    Bus::chainedBatch(function (PendingBatch $batch) {
        return $batch->jobs->count() === 3;
    }),
    new UpdateInventory,
]);
```

<a id="testing-job-batches" name="testing-job-batches"></a>
### 测试任务批处理

`Bus` 门面的 `assertBatched` 方法可用于断言是否派发了[任务批处理](/php/docs/13.x/queues#job-batching)。传递给 `assertBatched` 方法的闭包会接收一个 `Illuminate\Bus\PendingBatch` 实例，可用于检查批处理中的任务：

```php
use Illuminate\Bus\PendingBatch;
use Illuminate\Support\Facades\Bus;

Bus::fake();

// ...

Bus::assertBatched(function (PendingBatch $batch) {
    return $batch->name == 'Import CSV' &&
           $batch->jobs->count() === 10;
});
```

可以在待处理的批处理对象上使用 `hasJobs` 方法，以验证该批处理是否包含预期的任务。该方法接受由任务实例、类名或闭包组成的数组：

```php
Bus::assertBatched(function (PendingBatch $batch) {
    return $batch->hasJobs([
        new ProcessCsvRow(row: 1),
        new ProcessCsvRow(row: 2),
        new ProcessCsvRow(row: 3),
    ]);
});
```

使用闭包时，闭包将接收任务实例。预期的任务类型将从闭包的类型提示中推断出来：

```php
Bus::assertBatched(function (PendingBatch $batch) {
    return $batch->hasJobs([
        fn (ProcessCsvRow $job) => $job->row === 1,
        fn (ProcessCsvRow $job) => $job->row === 2,
        fn (ProcessCsvRow $job) => $job->row === 3,
    ]);
});
```

你可以使用 `assertBatchCount` 方法来断言已派发了指定数量的批处理：

```php
Bus::assertBatchCount(3);
```

你可以使用 `assertNothingBatched` 来断言没有派发任何批处理：

```php
Bus::assertNothingBatched();
```

<a id="testing-job-batch-interaction" name="testing-job-batch-interaction"></a>
#### 测试任务与批处理的交互

此外，有时你可能需要测试单个任务与其底层批处理之间的交互。例如，你可能需要测试任务是否取消了其批处理的后续处理。为此，你需要通过 `withFakeBatch` 方法为任务分配一个模拟批处理。`withFakeBatch` 方法返回一个包含任务实例和模拟批处理的元组：

```php
[$job, $batch] = (new ShipOrder)->withFakeBatch();

$job->handle();

$this->assertTrue($batch->cancelled());
$this->assertEmpty($batch->added);
```

<a id="testing-job-queue-interactions" name="testing-job-queue-interactions"></a>
### 测试任务与队列的交互

有时，你可能需要测试队列任务是否[将自身释放回队列](#manually-releasing-a-job)。或者，你可能需要测试任务是否删除了自身。你可以通过实例化任务并调用 `withFakeQueueInteractions` 方法来测试这些队列交互。

模拟任务的队列交互后，你可以调用任务的 `handle` 方法。调用任务后，可以使用各种断言方法来验证任务的队列交互：

```php
use App\Exceptions\CorruptedAudioException;
use App\Jobs\ProcessPodcast;

$job = (new ProcessPodcast)->withFakeQueueInteractions();

$job->handle();

$job->assertReleased(delay: 30);
$job->assertDeleted();
$job->assertNotDeleted();
$job->assertFailed();
$job->assertFailedWith(CorruptedAudioException::class);
$job->assertNotFailed();
```

<a id="job-events" name="job-events"></a>
## 任务事件

使用 `Queue` [门面](/php/docs/13.x/facades) 上的 `before` 和 `after` 方法，你可以指定在队列任务处理之前或之后执行的回调。这些回调非常适合用于执行额外的日志记录或增加仪表盘的统计数据。通常，你应该在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用这些方法。例如，我们可以使用 Laravel 自带的 `AppServiceProvider`：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Queue;
use Illuminate\Support\ServiceProvider;
use Illuminate\Queue\Events\JobProcessed;
use Illuminate\Queue\Events\JobProcessing;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        // ...
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Queue::before(function (JobProcessing $event) {
            // $event->connectionName
            // $event->job
            // $event->job->payload()
        });

        Queue::after(function (JobProcessed $event) {
            // $event->connectionName
            // $event->job
            // $event->job->payload()
        });
    }
}
```

使用 `Queue` [门面](/php/docs/13.x/facades) 上的 `looping` 方法，你可以指定在工作进程尝试从队列中获取任务之前执行的回调。例如，你可以注册一个闭包，以回滚之前失败的任务留下的任何未关闭事务：

```php
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Queue;

Queue::looping(function () {
    while (DB::transactionLevel() > 0) {
        DB::rollBack();
    }
});
```

当队列工作进程无法从队列中检索到任务时，Laravel 还会派发 `Illuminate\Queue\Events\WorkerIdle` 事件：

```php
use Illuminate\Queue\Events\WorkerIdle;
use Illuminate\Support\Facades\Event;

Event::listen(function (WorkerIdle $event) {
    // $event->connectionName
    // $event->queue
    // $event->workerOptions
});
```
