# 事件

- [简介](#introduction)
- [生成事件和监听器](#generating-events-and-listeners)
- [注册事件和监听器](#registering-events-and-listeners)
    - [事件发现](#event-discovery)
    - [手动注册事件](#manually-registering-events)
    - [闭包监听器](#closure-listeners)
- [定义事件](#defining-events)
- [定义监听器](#defining-listeners)
- [队列事件监听器](#queued-event-listeners)
    - [手动与队列交互](#manually-interacting-with-the-queue)
    - [队列事件监听器与数据库事务](#queued-event-listeners-and-database-transactions)
    - [队列监听器中间件](#queued-listener-middleware)
    - [加密的队列监听器](#encrypted-queued-listeners)
    - [唯一事件监听器](#unique-event-listeners)
        - [在处理开始前保持监听器唯一](#keeping-listeners-unique-until-processing-begins)
        - [唯一监听器锁](#unique-listener-locks)
    - [防抖事件监听器](#debounced-event-listeners)
    - [处理失败的任务](#handling-failed-jobs)
- [分发事件](#dispatching-events)
    - [在数据库事务之后分发事件](#dispatching-events-after-database-transactions)
    - [延迟事件](#deferring-events)
- [事件订阅者](#event-subscribers)
    - [编写事件订阅者](#writing-event-subscribers)
    - [注册事件订阅者](#registering-event-subscribers)
- [测试](#testing)
    - [模拟部分事件](#faking-a-subset-of-events)
    - [作用域事件模拟](#scoped-event-fakes)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的事件提供了一个简单的观察者模式实现，允许你订阅和监听应用内发生的各种事件。事件类通常存放在 `app/Events` 目录中，而其监听器则存放在 `app/Listeners` 目录中。如果在你的应用中没有看到这些目录也不必担心，因为当你使用 Artisan 控制台命令生成事件和监听器时，它们会自动为你创建。

事件是解耦应用各个部分的绝佳方式，因为单个事件可以拥有多个互不依赖的监听器。例如，你可能希望每次订单发货时向用户发送一条 Slack 通知。与其将订单处理代码与 Slack 通知代码耦合在一起，不如触发一个 `App\Events\OrderShipped` 事件，由监听器接收该事件并用于发送 Slack 通知。

<a id="generating-events-and-listeners" name="generating-events-and-listeners"></a>
## 生成事件和监听器

要快速生成事件和监听器，你可以使用 `make:event` 和 `make:listener` Artisan 命令：

```shell
php artisan make:event PodcastProcessed

php artisan make:listener SendPodcastNotification --event=PodcastProcessed
```

为了方便起见，你也可以不带任何额外参数调用 `make:event` 和 `make:listener` Artisan 命令。这样做时，Laravel 会自动提示你输入类名，并在创建监听器时提示你输入它应该监听的事件：

```shell
php artisan make:event

php artisan make:listener
```

<a id="registering-events-and-listeners" name="registering-events-and-listeners"></a>
## 注册事件和监听器

<a id="event-discovery" name="event-discovery"></a>
### 事件发现

默认情况下，Laravel 会通过扫描应用的 `Listeners` 目录自动查找并注册你的事件监听器。当 Laravel 找到任何以 `handle` 或 `__invoke` 开头的监听器类方法时，Laravel 会将这些方法注册为方法签名中类型提示的事件的监听器：

```php
use App\Events\PodcastProcessed;

class SendPodcastNotification
{
    /**
     * Handle the event.
     */
    public function handle(PodcastProcessed $event): void
    {
        // ...
    }
}
```

你可以使用 PHP 的联合类型来监听多个事件：

```php
/**
 * Handle the event.
 */
public function handle(PodcastProcessed|PodcastPublished $event): void
{
    // ...
}
```

如果你打算将监听器存放在不同的目录或多个目录中，可以在应用的 `bootstrap/app.php` 文件中使用 `withEvents` 方法指示 Laravel 扫描这些目录：

```php
->withEvents(discover: [
    __DIR__.'/../app/Domain/Orders/Listeners',
])
```

你可以使用 `*` 字符作为通配符，在多个类似的目录中扫描监听器：

```php
->withEvents(discover: [
    __DIR__.'/../app/Domain/*/Listeners',
])
```

可以使用 `event:list` 命令列出应用中已注册的所有监听器：

```shell
php artisan event:list
```

<a id="event-discovery-in-production" name="event-discovery-in-production"></a>
#### 生产环境中的事件发现

为了提升应用的运行速度，你应该使用 `optimize` 或 `event:cache` Artisan 命令缓存应用中所有监听器的清单。通常，该命令应作为应用[部署流程](/php/docs/13.x/deployment#optimization)的一部分来运行。框架将使用此清单来加快事件注册过程。可以使用 `event:clear` 命令清除事件缓存。

<a id="dynamic-event-discovery" name="dynamic-event-discovery"></a>
#### 动态事件发现

要动态控制给定监听器是否被发现，你可以在监听器类上实现 `ShouldBeDiscovered` 接口，并定义一个返回布尔值的 `shouldBeDiscovered` 方法。如果该方法返回 `false`，则在事件发现期间不会注册该监听器：

```php
use Illuminate\Contracts\Events\ShouldBeDiscovered;

class SendPodcastNotification implements ShouldBeDiscovered
{
    /**
     * Handle the event.
     */
    public function handle(PodcastProcessed $event): void
    {
        // ...
    }

    /**
     * Determine if the listener should be discovered.
     */
    public static function shouldBeDiscovered(): bool
    {
        return app()->environment('production');
    }
}
```

<a id="manually-registering-events" name="manually-registering-events"></a>
### 手动注册事件

使用 `Event` 门面，你可以在应用 `AppServiceProvider` 的 `boot` 方法中手动注册事件及其对应的监听器：

```php
use App\Domain\Orders\Events\PodcastProcessed;
use App\Domain\Orders\Listeners\SendPodcastNotification;
use Illuminate\Support\Facades\Event;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(
        PodcastProcessed::class,
        SendPodcastNotification::class,
    );
}
```

可以使用 `event:list` 命令列出应用中已注册的所有监听器：

```shell
php artisan event:list
```

<a id="closure-listeners" name="closure-listeners"></a>
### 闭包监听器

通常，监听器被定义为类；不过，你也可以在应用 `AppServiceProvider` 的 `boot` 方法中手动注册基于闭包的事件监听器：

```php
use App\Events\PodcastProcessed;
use Illuminate\Support\Facades\Event;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(function (PodcastProcessed $event) {
        // ...
    });
}
```

<a id="queueable-anonymous-event-listeners" name="queueable-anonymous-event-listeners"></a>
#### 可队列化的匿名事件监听器

在注册基于闭包的事件监听器时，你可以将监听器闭包包装在 `Illuminate\Events\queueable` 函数中，以指示 Laravel 使用[队列](/php/docs/13.x/queues)执行该监听器：

```php
use App\Events\PodcastProcessed;
use function Illuminate\Events\queueable;
use Illuminate\Support\Facades\Event;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(queueable(function (PodcastProcessed $event) {
        // ...
    }));
}
```

与队列任务一样，你可以使用 `onConnection`、`onQueue` 和 `delay` 方法来自定义队列监听器的执行：

```php
Event::listen(queueable(function (PodcastProcessed $event) {
    // ...
})->onConnection('redis')->onQueue('podcasts')->delay(now()->plus(seconds: 10)));
```

如果你希望处理匿名队列监听器的失败情况，可以在定义 `queueable` 监听器时向 `catch` 方法提供一个闭包。该闭包将接收事件实例以及导致监听器失败的 `Throwable` 实例：

```php
use App\Events\PodcastProcessed;
use function Illuminate\Events\queueable;
use Illuminate\Support\Facades\Event;
use Throwable;

Event::listen(queueable(function (PodcastProcessed $event) {
    // ...
})->catch(function (PodcastProcessed $event, Throwable $e) {
    // The queued listener failed...
}));
```

<a id="wildcard-event-listeners" name="wildcard-event-listeners"></a>
#### 通配符事件监听器

你还可以使用 `*` 字符作为通配符参数来注册监听器，从而在同一个监听器中捕获多个事件。通配符监听器接收事件名称作为其第一个参数，整个事件数据数组作为其第二个参数：

```php
Event::listen('event.*', function (string $eventName, array $data) {
    // ...
});
```

<a id="defining-events" name="defining-events"></a>
## 定义事件

事件类本质上是一个数据容器，用于保存与该事件相关的信息。例如，假设一个 `App\Events\OrderShipped` 事件接收一个 [Eloquent ORM](/php/docs/13.x/eloquent) 对象：

```php
<?php

namespace App\Events;

use App\Models\Order;
use Illuminate\Broadcasting\InteractsWithSockets;
use Illuminate\Foundation\Events\Dispatchable;
use Illuminate\Queue\SerializesModels;

class OrderShipped
{
    use Dispatchable, InteractsWithSockets, SerializesModels;

    /**
     * Create a new event instance.
     */
    public function __construct(
        public Order $order,
    ) {}
}
```

如你所见，这个事件类不包含任何逻辑。它只是已购买的 `App\Models\Order` 实例的容器。当使用 PHP 的 `serialize` 函数序列化事件对象时（例如在使用[队列监听器](#queued-event-listeners)时），事件使用的 `SerializesModels` Trait 将优雅地序列化任何 Eloquent 模型。

<a id="defining-listeners" name="defining-listeners"></a>
## 定义监听器

接下来，让我们看一下示例事件的监听器。事件监听器在其 `handle` 方法中接收事件实例。当带有 `--event` 选项调用 `make:listener` Artisan 命令时，它会自动导入相应的事件类，并在 `handle` 方法中对该事件进行类型提示。在 `handle` 方法中，你可以执行响应事件所需的任何操作：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;

class SendShipmentNotification
{
    /**
     * Create the event listener.
     */
    public function __construct() {}

    /**
     * Handle the event.
     */
    public function handle(OrderShipped $event): void
    {
        // Access the order using $event->order...
    }
}
```

> [!NOTE]
> 你还可以在事件监听器的构造函数中对其所需的任何依赖进行类型提示。所有事件监听器都通过 Laravel [服务容器](/php/docs/13.x/container)解析，因此依赖将自动注入。

<a id="stopping-the-propagation-of-an-event" name="stopping-the-propagation-of-an-event"></a>
#### 阻止事件传播

有时，你可能希望阻止事件向其他监听器传播。你可以通过从监听器的 `handle` 方法中返回 `false` 来实现这一点。

<a id="queued-event-listeners" name="queued-event-listeners"></a>
## 队列事件监听器

如果你的监听器将执行耗时较长的任务（例如发送电子邮件或发起 HTTP 请求），将监听器加入队列会非常有益。在使用队列监听器之前，请务必[配置你的队列](/php/docs/13.x/queues)，并在服务器或本地开发环境中启动一个队列工作进程。

要指定监听器应加入队列，请将 `ShouldQueue` 接口添加到监听器类中。由 `make:listener` Artisan 命令生成的监听器已经将该接口导入到当前命名空间中，因此你可以直接使用它：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;

class SendShipmentNotification implements ShouldQueue
{
    // ...
}
```

就是这么简单！现在，当由该监听器处理的事件被分发时，事件分发器将自动使用 Laravel 的[队列系统](/php/docs/13.x/queues)将该监听器加入队列。如果队列执行监听器时没有抛出异常，队列任务将在处理完成后自动删除。

<a id="customizing-the-queue-connection-queue-name" name="customizing-the-queue-connection-queue-name"></a>
#### 自定义队列连接、队列名称和延迟时间

如果你想自定义事件监听器的队列连接、队列名称或队列延迟时间，可以在监听器类上使用 `Connection`、`Queue` 和 `Delay` 特性（Attribute）：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\Attributes\Connection;
use Illuminate\Queue\Attributes\Delay;
use Illuminate\Queue\Attributes\Queue;

#[Connection('sqs')]
#[Queue('listeners')]
#[Delay(60)]
class SendShipmentNotification implements ShouldQueue
{
    // ...
}
```
如果你想在运行时定义监听器的队列连接、队列名称或延迟时间，可以在监听器上定义 `viaConnection`、`viaQueue` 或 `withDelay` 方法：

```php
/**
 * Get the name of the listener's queue connection.
 */
public function viaConnection(): string
{
    return 'sqs';
}

/**
 * Get the name of the listener's queue.
 */
public function viaQueue(): string
{
    return 'listeners';
}

/**
 * Get the number of seconds before the job should be processed.
 */
public function withDelay(OrderShipped $event): int
{
    return $event->highPriority ? 0 : 60;
}
```

如果你希望所有队列监听器都使用同一个队列，而无需自定义每个监听器类，可以改为[将 `ShouldQueue` 契约路由到指定队列](/php/docs/13.x/queues#queue-routing)。

<a id="conditionally-queueing-listeners" name="conditionally-queueing-listeners"></a>
#### 有条件地将监听器加入队列

有时，你可能需要根据仅在运行时才可用的某些数据来确定是否应将监听器加入队列。为此，可以在监听器中添加一个 `shouldQueue` 方法来决定该监听器是否应加入队列。如果 `shouldQueue` 方法返回 `false`，则该监听器不会被加入队列：

```php
<?php

namespace App\Listeners;

use App\Events\OrderCreated;
use Illuminate\Contracts\Queue\ShouldQueue;

class RewardGiftCard implements ShouldQueue
{
    /**
     * Reward a gift card to the customer.
     */
    public function handle(OrderCreated $event): void
    {
        // ...
    }

    /**
     * Determine whether the listener should be queued.
     */
    public function shouldQueue(OrderCreated $event): bool
    {
        return $event->order->subtotal >= 5000;
    }
}
```

<a id="manually-interacting-with-the-queue" name="manually-interacting-with-the-queue"></a>
### 手动与队列交互

如果你需要手动访问监听器底层队列任务的 `delete` 和 `release` 方法，可以使用 `Illuminate\Queue\InteractsWithQueue` Trait 来实现。该 Trait 默认已导入到生成的监听器中，并提供对这些方法的访问：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\InteractsWithQueue;

class SendShipmentNotification implements ShouldQueue
{
    use InteractsWithQueue;

    /**
     * Handle the event.
     */
    public function handle(OrderShipped $event): void
    {
        if ($condition) {
            $this->release(30);
        }
    }
}
```
<a id="queued-event-listeners-and-database-transactions" name="queued-event-listeners-and-database-transactions"></a>
### 队列事件监听器与数据库事务

当在数据库事务中分发队列监听器时，它们可能会在数据库事务提交之前被队列处理。发生这种情况时，你在数据库事务期间对模型或数据库记录所做的任何更新可能尚未反映在数据库中。此外，在事务中创建的任何模型或数据库记录可能还不存在于数据库中。如果你的监听器依赖这些模型，在处理分发该队列监听器的任务时就可能会出现意外错误。

如果你队列连接的 `after_commit` 配置项设为 `false`，你仍可以通过在监听器类上实现 `ShouldQueueAfterCommit` 接口，来指定特定的队列监听器应在所有打开的数据库事务提交后再进行分发：

```php
<?php

namespace App\Listeners;

use Illuminate\Contracts\Queue\ShouldQueueAfterCommit;
use Illuminate\Queue\InteractsWithQueue;

class SendShipmentNotification implements ShouldQueueAfterCommit
{
    use InteractsWithQueue;
}
```

> [!NOTE]
> 要了解更多关于如何解决这些问题的信息，请参阅有关[队列任务与数据库事务](/php/docs/13.x/queues#jobs-and-database-transactions)的文档。

<a id="queued-listener-middleware" name="queued-listener-middleware"></a>
### 队列监听器中间件

队列监听器也可以使用[任务中间件](/php/docs/13.x/queues#job-middleware)。任务中间件允许你在队列监听器的执行周围包裹自定义逻辑，从而减少监听器本身的样板代码。创建任务中间件后，可以通过监听器的 `middleware` 方法将其返回，从而附加到监听器上：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use App\Jobs\Middleware\RateLimited;
use Illuminate\Contracts\Queue\ShouldQueue;

class SendShipmentNotification implements ShouldQueue
{
    /**
     * Handle the event.
     */
    public function handle(OrderShipped $event): void
    {
        // Process the event...
    }

    /**
     * Get the middleware the listener should pass through.
     *
     * @return array<int, object>
     */
    public function middleware(OrderShipped $event): array
    {
        return [new RateLimited];
    }
}
```

<a id="encrypted-queued-listeners" name="encrypted-queued-listeners"></a>
#### 加密队列监听器

Laravel 允许你通过[加密](/php/docs/13.x/encryption)来确保队列监听器数据的隐私性和完整性。要开始使用，只需将 `ShouldBeEncrypted` 接口添加到监听器类中。一旦将该接口添加到类中，Laravel 就会在将监听器推入队列之前自动对其进行加密：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldBeEncrypted;
use Illuminate\Contracts\Queue\ShouldQueue;

class SendShipmentNotification implements ShouldQueue, ShouldBeEncrypted
{
    // ...
}
```

<a id="unique-event-listeners" name="unique-event-listeners"></a>
### 唯一事件监听器

> [!WARNING]
> 唯一监听器需要支持[锁](/php/docs/13.x/cache#atomic-locks)的缓存驱动。目前，`memcached`、`redis`、`dynamodb`、`database`、`file` 和 `array` 缓存驱动支持原子锁。

有时，你可能希望确保在任何时间点队列中只有一个特定监听器的实例。你可以通过在监听器类上实现 `ShouldBeUnique` 接口来实现这一点：

```php
<?php

namespace App\Listeners;

use App\Events\LicenseSaved;
use Illuminate\Contracts\Queue\ShouldBeUnique;
use Illuminate\Contracts\Queue\ShouldQueue;

class AcquireProductKey implements ShouldQueue, ShouldBeUnique
{
    public function __invoke(LicenseSaved $event): void
    {
        // ...
    }
}
```

在上面的示例中，`AcquireProductKey` 监听器是唯一的。因此，如果队列中已经存在该监听器的另一个实例且尚未完成处理，则不会再次将该监听器入队。这确保了即使在短时间内连续多次保存许可证，每个许可证也只会获取一个产品密钥。

在某些情况下，你可能希望定义一个使监听器唯一的特定“键”（key），或者希望指定一个超时时间，超过该时间后监听器不再保持唯一性。为此，你可以在监听器类上定义 `uniqueId` 和 `uniqueFor` 属性或方法。这些方法会接收事件实例，从而允许你使用事件数据来构造返回值：

```php
<?php

namespace App\Listeners;

use App\Events\LicenseSaved;
use Illuminate\Contracts\Queue\ShouldBeUnique;
use Illuminate\Contracts\Queue\ShouldQueue;

class AcquireProductKey implements ShouldQueue, ShouldBeUnique
{
    /**
     * The number of seconds after which the listener's unique lock will be released.
     *
     * @var int
     */
    public $uniqueFor = 3600;

    public function __invoke(LicenseSaved $event): void
    {
        // ...
    }

    /**
     * Get the unique ID for the listener.
     */
    public function uniqueId(LicenseSaved $event): string
    {
        return 'listener:'.$event->license->id;
    }
}
```

在上面的示例中，`AcquireProductKey` 监听器按许可证 ID 保持唯一。因此，在现有监听器完成处理之前，针对同一许可证的任何新监听器分发都将被忽略。这可以防止为同一许可证重复获取产品密钥。此外，如果现有监听器在一小时内未被处理，唯一锁将被释放，具有相同唯一键的另一个监听器便可以入队。

> [!WARNING]
> 如果你的应用从多个 Web 服务器或容器分发事件，你应该确保所有服务器都与同一个中央缓存服务器通信，以便 Laravel 能够准确判断监听器是否唯一。

<a id="keeping-listeners-unique-until-processing-begins" name="keeping-listeners-unique-until-processing-begins"></a>
#### 保持监听器唯一直到开始处理

默认情况下，唯一监听器会在监听器完成处理或耗尽所有重试次数失败后“解锁”。然而，在某些情况下，你可能希望监听器在开始处理之前立即解锁。为此，你的监听器应实现 `ShouldBeUniqueUntilProcessing` 契约，而不是 `ShouldBeUnique` 契约：

```php
<?php

namespace App\Listeners;

use App\Events\LicenseSaved;
use Illuminate\Contracts\Queue\ShouldBeUniqueUntilProcessing;
use Illuminate\Contracts\Queue\ShouldQueue;

class AcquireProductKey implements ShouldQueue, ShouldBeUniqueUntilProcessing
{
    // ...
}
```

<a id="unique-listener-locks" name="unique-listener-locks"></a>
#### 唯一监听器锁

在底层实现中，当分发 `ShouldBeUnique` 监听器时，Laravel 会尝试使用 `uniqueId` 键获取一个[锁](/php/docs/13.x/cache#atomic-locks)。如果该锁已被持有，则不会分发该监听器。当监听器完成处理或耗尽所有重试次数失败时，该锁会被释放。默认情况下，Laravel 将使用默认的缓存驱动来获取此锁。不过，如果你希望使用其他驱动来获取锁，可以定义一个 `uniqueVia` 方法并返回应使用的缓存驱动：

```php
<?php

namespace App\Listeners;

use App\Events\LicenseSaved;
use Illuminate\Contracts\Cache\Repository;
use Illuminate\Support\Facades\Cache;

class AcquireProductKey implements ShouldQueue, ShouldBeUnique
{
    // ...

    /**
     * Get the cache driver for the unique listener lock.
     */
    public function uniqueVia(LicenseSaved $event): Repository
    {
        return Cache::driver('redis');
    }
}
```

> [!NOTE]
> 如果你只需要限制监听器的并发处理，请改用 [WithoutOverlapping](/php/docs/13.x/queues#preventing-job-overlaps) 任务中间件。

<a id="debounced-event-listeners" name="debounced-event-listeners"></a>
### 防抖事件监听器

有时，你可能希望仅处理短时间内重复分发的事件的最新实例。你可以通过向队列监听器添加 `DebounceFor` 属性（Attribute）来实现这一点：

```php
<?php

namespace App\Listeners;

use App\Events\ProductUpdated;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\Attributes\DebounceFor;

#[DebounceFor(30)]
class UpdateProductSearchIndex implements ShouldQueue
{
    /**
     * Handle the event.
     */
    public function handle(ProductUpdated $event): void
    {
        // Update the product's search index...
    }

    /**
     * Get the debounce ID for the listener.
     */
    public function debounceId(ProductUpdated $event): string
    {
        return (string) $event->product->getKey();
    }
}
```

在上面的示例中，在 `30` 秒内针对同一产品重复分发 `ProductUpdated` 事件将会对该监听器进行防抖处理，从而仅处理最新的事件。不同的防抖 ID 会独立处理。

如果你想限制频繁分发的事件最多能将监听器推迟多久，可以向 `DebounceFor` 属性提供 `maxWait` 参数：

```php
#[DebounceFor(30, maxWait: 120)]
class UpdateProductSearchIndex implements ShouldQueue
{
    // ...
}
```

你可以通过在监听器上定义 `debounceVia` 方法来自定义用于防抖追踪的缓存存储。该方法接收事件实例，并应返回一个缓存仓库（cache repository）：

```php
use Illuminate\Contracts\Cache\Repository;
use Illuminate\Support\Facades\Cache;

public function debounceVia(ProductUpdated $event): Repository
{
    return Cache::driver('redis');
}
```

防抖监听器和唯一监听器是互斥的。使用 `DebounceFor` 属性的监听器不应实现 `ShouldBeUnique`。

> [!WARNING]
> 如果你的应用从多个 Web 服务器或容器分发事件，你应该确保所有服务器都与同一个中央缓存服务器通信。

<a id="handling-failed-jobs" name="handling-failed-jobs"></a>
### 处理失败的任务

有时你的队列事件监听器可能会失败。如果队列监听器超过了队列工作进程定义的最大尝试次数，监听器上的 `failed` 方法将被调用。`failed` 方法接收事件实例以及导致失败的 `Throwable`：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\InteractsWithQueue;
use Throwable;

class SendShipmentNotification implements ShouldQueue
{
    use InteractsWithQueue;

    /**
     * Handle the event.
     */
    public function handle(OrderShipped $event): void
    {
        // ...
    }

    /**
     * Handle a job failure.
     */
    public function failed(OrderShipped $event, Throwable $exception): void
    {
        // ...
    }
}
```

<a id="specifying-queued-listener-maximum-attempts" name="specifying-queued-listener-maximum-attempts"></a>
#### 指定队列监听器的最大尝试次数

如果你的某个队列监听器遇到错误，你通常不希望它无限期地重试下去。因此，Laravel 提供了多种方式来指定监听器可以尝试的次数或时长。

你可以在监听器类上使用 `Tries` 属性来指定监听器在被判定为失败之前可以尝试的次数：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\Attributes\Tries;
use Illuminate\Queue\InteractsWithQueue;

#[Tries(5)]
class SendShipmentNotification implements ShouldQueue
{
    use InteractsWithQueue;

    // ...
}
```

作为定义监听器在失败前可尝试次数的替代方案，你也可以定义一个时间点，在该时间点之后不再尝试执行该监听器。这允许监听器在给定的时间范围内进行任意次数的尝试。要定义不再尝试监听器的时间点，请在监听器类中添加一个 `retryUntil` 方法。该方法应返回一个 `DateTimeInterface` 实例：

```php
use DateTimeInterface;

/**
 * Determine the time at which the listener should timeout.
 */
public function retryUntil(): DateTimeInterface
{
    return now()->plus(minutes: 5);
}
```

如果同时定义了 `retryUntil` 和 `tries`，Laravel 会优先使用 `retryUntil` 方法。

或者，你也可以在监听器类上使用 `RetryFor` 属性来定义一个相对的重试时间窗口：

```php
use Illuminate\Queue\Attributes\RetryFor;

#[RetryFor(minutes: 5)]
class SendShipmentNotification implements ShouldQueue
{
    // ...
}
```

<a id="specifying-queued-listener-backoff" name="specifying-queued-listener-backoff"></a>
#### 指定队列监听器的退避时间

如果你想配置 Laravel 在重试遇到异常的监听器之前应等待多少秒，可以在监听器类上使用 `Backoff` 属性：

```php
<?php

namespace App\Listeners;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\Attributes\Backoff;

#[Backoff(3)]
class SendShipmentNotification implements ShouldQueue
{
    // ...
}
```

如果你需要更复杂的逻辑来确定监听器的退避时间，可以在监听器类上定义一个 `backoff` 方法：

```php
/**
 * Calculate the number of seconds to wait before retrying the queued listener.
 */
public function backoff(OrderShipped $event): int
{
    return 3;
}
```

你可以通过从 `backoff` 方法返回一个退避时间数组，轻松地配置“指数级”退避。在此示例中，第一次重试的延迟为 1 秒，第二次重试为 5 秒，第三次重试为 10 秒，如果还有剩余尝试次数，随后的每次重试延迟均为 10 秒：

```php
/**
 * Calculate the number of seconds to wait before retrying the queued listener.
 *
 * @return list<int>
 */
public function backoff(OrderShipped $event): array
{
    return [1, 5, 10];
}
```

<a id="specifying-queued-listener-max-exceptions" name="specifying-queued-listener-max-exceptions"></a>
#### 指定队列监听器的最大异常数

有时你可能希望指定一个队列监听器可以尝试多次，但如果重试是由给定数量的未处理异常触发的（而不是由 `release` 方法直接释放回队列），则应直接失败。为此，你可以在监听器类上使用 `Tries` 和 `MaxExceptions` 属性：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\Attributes\MaxExceptions;
use Illuminate\Queue\Attributes\Tries;
use Illuminate\Queue\InteractsWithQueue;

#[Tries(25)]
#[MaxExceptions(3)]
class SendShipmentNotification implements ShouldQueue
{
    use InteractsWithQueue;

    /**
     * Handle the event.
     */
    public function handle(OrderShipped $event): void
    {
        // Process the event...
    }
}
```

在此示例中，该监听器最多会重试 25 次。但是，如果监听器抛出三次未处理的异常，它就会失败。

<a id="specifying-queued-listener-timeout" name="specifying-queued-listener-timeout"></a>
#### 指定队列监听器的超时时间

通常，你大致知道队列监听器预计会执行多长时间。因此，Laravel 允许你指定一个“超时”值。如果监听器的处理时间超过了超时值指定的秒数，处理该监听器的工作进程将会报错退出。你可以通过在监听器类上使用 `Timeout` 属性来定义监听器允许运行的最大秒数：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\Attributes\Timeout;

#[Timeout(120)]
class SendShipmentNotification implements ShouldQueue
{
    // ...
}
```

如果你想指定监听器在超时时应被标记为失败，可以在监听器类上使用 `FailOnTimeout` 属性：

```php
<?php

namespace App\Listeners;

use App\Events\OrderShipped;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\Attributes\FailOnTimeout;

#[FailOnTimeout]
class SendShipmentNotification implements ShouldQueue
{
    // ...
}
```

<a id="dispatching-events" name="dispatching-events"></a>
## 分发事件

要分发一个事件，你可以在该事件上调用静态 `dispatch` 方法。该方法由 `Illuminate\Foundation\Events\Dispatchable` Trait 提供给事件。传递给 `dispatch` 方法的任何参数都将被传递给该事件的构造函数：

```php
<?php

namespace App\Http\Controllers;

use App\Events\OrderShipped;
use App\Models\Order;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class OrderShipmentController extends Controller
{
    /**
     * Ship the given order.
     */
    public function store(Request $request): RedirectResponse
    {
        $order = Order::findOrFail($request->order_id);

        // Order shipment logic...

        OrderShipped::dispatch($order);

        return redirect('/orders');
    }
}
````

如果你想有条件地分发事件，可以使用 `dispatchIf` 和 `dispatchUnless` 方法：

```php
OrderShipped::dispatchIf($condition, $order);

OrderShipped::dispatchUnless($condition, $order);
```

> [!NOTE]
> 在测试时，断言某些事件已被分发而不实际触发其监听器可能会很有帮助。Laravel 的[内置测试辅助方法](#testing)让这一切变得轻而易举。
<a id="dispatching-events-after-database-transactions" name="dispatching-events-after-database-transactions"></a>
### 在数据库事务提交后分发事件

有时，你可能希望指示 Laravel 仅在当前活跃的数据库事务提交后才分发事件。为此，你可以在事件类上实现 `ShouldDispatchAfterCommit` 接口。

该接口会指示 Laravel 在当前数据库事务提交之前不要分发事件。如果事务失败，事件将被丢弃。如果在分发事件时没有正在进行的数据库事务，则会立即分发该事件：

```php
<?php

namespace App\Events;

use App\Models\Order;
use Illuminate\Broadcasting\InteractsWithSockets;
use Illuminate\Contracts\Events\ShouldDispatchAfterCommit;
use Illuminate\Foundation\Events\Dispatchable;
use Illuminate\Queue\SerializesModels;

class OrderShipped implements ShouldDispatchAfterCommit
{
    use Dispatchable, InteractsWithSockets, SerializesModels;

    /**
     * Create a new event instance.
     */
    public function __construct(
        public Order $order,
    ) {}
}
```

<a id="deferring-events" name="deferring-events"></a>
### 延迟事件

延迟事件允许你将模型事件的分发以及事件监听器的执行推迟到特定代码块完成之后。当你需要确保在触发事件监听器之前已创建所有相关记录时，这会非常有用。

要延迟事件，请向 `Event::defer()` 方法传入一个闭包：

```php
use App\Models\User;
use Illuminate\Support\Facades\Event;

Event::defer(function () {
    $user = User::create(['name' => 'Victoria Otwell']);

    $user->posts()->create(['title' => 'My first post!']);
});
```

闭包内触发的所有事件都会在闭包执行完成后再分发。这能确保事件监听器可以访问到延迟执行期间创建的所有相关记录。如果闭包内发生异常，这些被延迟的事件将不会被分发。

如果只想延迟特定的事件，可以将事件数组作为第二个参数传递给 `defer` 方法：

```php
use App\Models\User;
use Illuminate\Support\Facades\Event;

Event::defer(function () {
    $user = User::create(['name' => 'Victoria Otwell']);

    $user->posts()->create(['title' => 'My first post!']);
}, ['eloquent.created: '.User::class]);
```

<a id="event-subscribers" name="event-subscribers"></a>
## 事件订阅者

<a id="writing-event-subscribers" name="writing-event-subscribers"></a>
### 编写事件订阅者

事件订阅者是可以在订阅者类自身内部订阅多个事件的类，这使你能够在单个类中定义多个事件处理器。订阅者应定义一个 `subscribe` 方法，该方法接收一个事件分发器实例。你可以调用传入的分发器上的 `listen` 方法来注册事件监听器：

```php
<?php

namespace App\Listeners;

use Illuminate\Auth\Events\Login;
use Illuminate\Auth\Events\Logout;
use Illuminate\Events\Dispatcher;

class UserEventSubscriber
{
    /**
     * Handle user login events.
     */
    public function handleUserLogin(Login $event): void {}

    /**
     * Handle user logout events.
     */
    public function handleUserLogout(Logout $event): void {}

    /**
     * Register the listeners for the subscriber.
     */
    public function subscribe(Dispatcher $events): void
    {
        $events->listen(
            Login::class,
            [UserEventSubscriber::class, 'handleUserLogin']
        );

        $events->listen(
            Logout::class,
            [UserEventSubscriber::class, 'handleUserLogout']
        );
    }
}
```

如果你的事件监听器方法就定义在订阅者自身内部，从订阅者的 `subscribe` 方法返回一个包含事件和方法名的数组可能会更加方便。Laravel 在注册事件监听器时会自动推断订阅者的类名：

```php
<?php

namespace App\Listeners;

use Illuminate\Auth\Events\Login;
use Illuminate\Auth\Events\Logout;
use Illuminate\Events\Dispatcher;

class UserEventSubscriber
{
    /**
     * Handle user login events.
     */
    public function handleUserLogin(Login $event): void {}

    /**
     * Handle user logout events.
     */
    public function handleUserLogout(Logout $event): void {}

    /**
     * Register the listeners for the subscriber.
     *
     * @return array<string, string>
     */
    public function subscribe(Dispatcher $events): array
    {
        return [
            Login::class => 'handleUserLogin',
            Logout::class => 'handleUserLogout',
        ];
    }
}
```

<a id="registering-event-subscribers" name="registering-event-subscribers"></a>
### 注册事件订阅者

编写好订阅者后，如果订阅者中的处理器方法遵循 Laravel 的 [事件发现约定](#event-discovery)，Laravel 会自动注册它们。否则，你可以使用 `Event` 门面的 `subscribe` 方法手动注册你的订阅者。通常，这应该在应用的 `AppServiceProvider` 的 `boot` 方法中完成：

```php
<?php

namespace App\Providers;

use App\Listeners\UserEventSubscriber;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Event::subscribe(UserEventSubscriber::class);
    }
}
```

<a id="testing" name="testing"></a>
## 测试

在测试分发事件的代码时，你可能希望指示 Laravel 不要真正执行事件的监听器，因为监听器的代码可以与分发相应事件的代码分开并直接进行测试。当然，要测试监听器本身，你可以在测试中实例化一个监听器实例并直接调用其 `handle` 方法。

使用 `Event` 门面的 `fake` 方法，你可以阻止监听器执行、运行被测代码，然后使用 `assertDispatched`、`assertNotDispatched` 和 `assertNothingDispatched` 方法来断言应用分发了哪些事件：

```php tab=Pest
<?php

use App\Events\OrderFailedToShip;
use App\Events\OrderShipped;
use Illuminate\Support\Facades\Event;

test('orders can be shipped', function () {
    Event::fake();

    // Perform order shipping...

    // Assert that an event was dispatched...
    Event::assertDispatched(OrderShipped::class);

    // Assert an event was dispatched twice...
    Event::assertDispatched(OrderShipped::class, 2);

    // Assert an event was dispatched once...
    Event::assertDispatchedOnce(OrderShipped::class);

    // Assert an event was not dispatched...
    Event::assertNotDispatched(OrderFailedToShip::class);

    // Assert that no events were dispatched...
    Event::assertNothingDispatched();
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Events\OrderFailedToShip;
use App\Events\OrderShipped;
use Illuminate\Support\Facades\Event;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * Test order shipping.
     */
    public function test_orders_can_be_shipped(): void
    {
        Event::fake();

        // Perform order shipping...

        // Assert that an event was dispatched...
        Event::assertDispatched(OrderShipped::class);

        // Assert an event was dispatched twice...
        Event::assertDispatched(OrderShipped::class, 2);

        // Assert an event was dispatched once...
        Event::assertDispatchedOnce(OrderShipped::class);

        // Assert an event was not dispatched...
        Event::assertNotDispatched(OrderFailedToShip::class);

        // Assert that no events were dispatched...
        Event::assertNothingDispatched();
    }
}
```

你可以向 `assertDispatched` 或 `assertNotDispatched` 方法传入一个闭包，以断言分发了通过给定“真值测试”的事件。如果至少有一个分发的事件通过了给定的真值测试，则断言成功：

```php
Event::assertDispatched(function (OrderShipped $event) use ($order) {
    return $event->order->id === $order->id;
});
```

或者，你也可以将预期属性值的数组作为第二个参数传递给 `assertDispatched` 或 `assertNotDispatched`：

```php
Event::assertDispatched(OrderShipped::class, ['order' => $order]);
```

所有指定的属性都必须匹配。普通值使用严格相等进行比较，而 Eloquent 模型则使用其 `is` 方法进行比较。

如果你只想断言某个事件监听器正在监听给定事件，可以使用 `assertListening` 方法：

```php
Event::assertListening(
    OrderShipped::class,
    SendShipmentNotification::class
);
```

> [!WARNING]
> 调用 `Event::fake()` 后，所有事件监听器都将不会执行。因此，如果你的测试使用了依赖事件的模型工厂（例如在模型的 `creating` 事件期间创建 UUID），你应该在使用模型工厂**之后**再调用 `Event::fake()`。

<a id="faking-a-subset-of-events" name="faking-a-subset-of-events"></a>
### 模拟部分事件

如果你只想为特定的一组事件模拟事件监听器，可以将它们传递给 `fake` 或 `fakeFor` 方法：

```php tab=Pest
test('orders can be processed', function () {
    Event::fake([
        OrderCreated::class,
    ]);

    $order = Order::factory()->create();

    Event::assertDispatched(OrderCreated::class);

    // Other events are dispatched as normal...
    $order->update([
        // ...
    ]);
});
```

```php tab=PHPUnit
/**
 * Test order process.
 */
public function test_orders_can_be_processed(): void
{
    Event::fake([
        OrderCreated::class,
    ]);

    $order = Order::factory()->create();

    Event::assertDispatched(OrderCreated::class);

    // Other events are dispatched as normal...
    $order->update([
        // ...
    ]);
}
```

你可以使用 `except` 方法来模拟除指定事件集合之外的所有事件：

```php
Event::fake()->except([
    OrderCreated::class,
]);
```

<a id="scoped-event-fakes" name="scoped-event-fakes"></a>
### 限定作用域的事件模拟

如果你只想在测试的某一部分中模拟事件监听器，可以使用 `fakeFor` 方法：

```php tab=Pest
<?php

use App\Events\OrderCreated;
use App\Models\Order;
use Illuminate\Support\Facades\Event;

test('orders can be processed', function () {
    $order = Event::fakeFor(function () {
        $order = Order::factory()->create();

        Event::assertDispatched(OrderCreated::class);

        return $order;
    });

    // Events are dispatched as normal and observers will run...
    $order->update([
        // ...
    ]);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Events\OrderCreated;
use App\Models\Order;
use Illuminate\Support\Facades\Event;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * Test order process.
     */
    public function test_orders_can_be_processed(): void
    {
        $order = Event::fakeFor(function () {
            $order = Order::factory()->create();

            Event::assertDispatched(OrderCreated::class);

            return $order;
        });

        // Events are dispatched as normal and observers will run...
        $order->update([
            // ...
        ]);
    }
}
```
