# 缓存

- [简介](#introduction)
- [配置](#configuration)
    - [驱动前置条件](#driver-prerequisites)
- [缓存使用](#cache-usage)
    - [获取缓存实例](#obtaining-a-cache-instance)
    - [从缓存中获取数据](#retrieving-items-from-the-cache)
    - [向缓存中存储数据](#storing-items-in-the-cache)
    - [延长缓存项有效期](#extending-item-lifetime)
    - [从缓存中移除数据](#removing-items-from-the-cache)
    - [缓存记忆化](#cache-memoization)
    - [Cache 辅助函数](#the-cache-helper)
- [缓存标签](#cache-tags)
    - [存储带标签的缓存项](#storing-tagged-cache-items)
    - [访问带标签的缓存项](#accessing-tagged-cache-items)
    - [移除带标签的缓存项](#removing-tagged-cache-items)
- [原子锁](#atomic-locks)
    - [管理锁](#managing-locks)
    - [跨进程管理锁](#managing-locks-across-processes)
    - [刷新锁](#refreshing-locks)
    - [并发限制](#concurrency-limiting)
- [缓存故障转移](#cache-failover)
- [添加自定义缓存驱动](#adding-custom-cache-drivers)
    - [编写驱动](#writing-the-driver)
    - [注册驱动](#registering-the-driver)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

应用程序执行的某些数据检索或处理任务可能会占用大量 CPU 资源，或者需要几秒钟才能完成。在这种情况下，通常会将检索到的数据缓存一段时间，以便在后续请求相同数据时能够快速获取。缓存的数据通常存储在非常快速的数据存储中，例如 [Memcached](https://memcached.org) 或 [Redis](https://redis.io)。

值得庆幸的是，Laravel 为各种缓存后端提供了富有表现力的统一 API，使你能够利用它们极快的数据检索速度来加速你的 Web 应用程序。

<a id="configuration" name="configuration"></a>
## 配置

应用程序的缓存配置文件位于 `config/cache.php`。在此文件中，你可以指定整个应用程序默认使用的缓存存储。Laravel 开箱即用地支持流行的缓存后端，如 [Memcached](https://memcached.org)、[Redis](https://redis.io)、[DynamoDB](https://aws.amazon.com/dynamodb)、关系型数据库以及文件系统磁盘。此外，还提供了基于文件的缓存驱动，而 `array` 和 `null` 缓存驱动则为你的自动化测试提供了便捷的缓存后端。

缓存配置文件中还包含各种其他可供你查看的选项。默认情况下，Laravel 配置为使用 `database` 缓存驱动，它会将序列化后的缓存对象存储在应用程序的数据库中。

<a id="driver-prerequisites" name="driver-prerequisites"></a>
### 驱动前置条件

<a id="prerequisites-database" name="prerequisites-database"></a>
#### 数据库

使用 `database` 缓存驱动时，你需要一张数据库表来存放缓存数据。通常，这已经包含在 Laravel 默认的 `0001_01_01_000001_create_cache_table.php` [数据库迁移](/php/docs/13.x/migrations)中；不过，如果你的应用程序不包含此迁移文件，你可以使用 `make:cache-table` Artisan 命令来创建它：

```shell
php artisan make:cache-table

php artisan migrate
```

<a id="memcached" name="memcached"></a>
#### Memcached

使用 Memcached 驱动需要安装 [Memcached PECL 扩展包](https://pecl.php.net/package/memcached)。你可以在 `config/cache.php` 配置文件中列出所有的 Memcached 服务器。该文件中已经包含了一个 `memcached.servers` 配置项供你起步：

```php
'memcached' => [
    // ...

    'servers' => [
        [
            'host' => env('MEMCACHED_HOST', '127.0.0.1'),
            'port' => env('MEMCACHED_PORT', 11211),
            'weight' => 100,
        ],
    ],
],
```

如果需要，你可以将 `host` 选项设置为 UNIX socket 路径。如果你这样做，则应将 `port` 选项设置为 `0`：

```php
'memcached' => [
    // ...

    'servers' => [
        [
            'host' => '/var/run/memcached/memcached.sock',
            'port' => 0,
            'weight' => 100
        ],
    ],
],
```

<a id="redis" name="redis"></a>
#### Redis

在 Laravel 中使用 Redis 缓存之前，你需要通过 PECL 安装 PhpRedis PHP 扩展，或者通过 Composer 安装 `predis/predis` 扩展包。[Laravel Sail](/php/docs/13.x/sail) 已经包含了此扩展。此外，诸如 [Laravel Cloud](https://cloud.laravel.com) 和 [Laravel Forge](https://forge.laravel.com) 等官方 Laravel 应用平台也默认安装了 PhpRedis 扩展。

有关配置 Redis 的更多信息，请参阅其 [Laravel 文档页面](/php/docs/13.x/redis#configuration)。

<a id="storage" name="storage"></a>
#### 存储

`storage` 缓存驱动允许你将缓存值存储在应用程序已配置的任何[文件系统磁盘](/php/docs/13.x/filesystem)上。当你希望将现有磁盘（例如 S3 磁盘）用作键值缓存存储时，这会非常有用：

```php
'storage' => [
    'driver' => 'storage',
    'disk' => env('CACHE_STORAGE_DISK'),
    'path' => env('CACHE_STORAGE_PATH', 'framework/cache/data'),
],
```

<a id="dynamodb" name="dynamodb"></a>
#### DynamoDB

在使用 [DynamoDB](https://aws.amazon.com/dynamodb) 缓存驱动之前，你必须创建一个 DynamoDB 表来存储所有缓存数据。通常，该表应命名为 `cache`。不过，你应该根据 `cache` 配置文件中 `stores.dynamodb.table` 的配置值来命名该表。也可以通过 `DYNAMODB_CACHE_TABLE` 环境变量来设置表名。

该表还应该有一个字符串类型的分区键，其名称对应于应用程序 `cache` 配置文件中 `stores.dynamodb.attributes.key` 配置项的值。默认情况下，分区键应命名为 `key`。

通常，DynamoDB 不会主动从表中删除过期项。因此，你应该在该表上[启用生存时间（TTL）](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)。在配置表的 TTL 设置时，应将 TTL 属性名称设置为 `expires_at`。

接下来，安装 AWS SDK，以便你的 Laravel 应用程序能够与 DynamoDB 进行通信：

```shell
composer require aws/aws-sdk-php
```

此外，你应确保为 DynamoDB 缓存存储配置选项提供值。通常，这些选项（例如 `AWS_ACCESS_KEY_ID` 和 `AWS_SECRET_ACCESS_KEY`）应在应用程序的 `.env` 配置文件中定义：

```php
'dynamodb' => [
    'driver' => 'dynamodb',
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    'table' => env('DYNAMODB_CACHE_TABLE', 'cache'),
    'endpoint' => env('DYNAMODB_ENDPOINT'),
],
```

<a id="mongodb" name="mongodb"></a>
#### MongoDB

如果你使用的是 MongoDB，官方的 `mongodb/laravel-mongodb` 扩展包提供了 `mongodb` 缓存驱动，并且可以使用 `mongodb` 数据库连接进行配置。MongoDB 支持 TTL 索引，可用于自动清除过期的缓存项。

有关配置 MongoDB 的更多信息，请参阅 MongoDB 的[缓存与锁文档](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/cache/)。

<a id="cache-usage" name="cache-usage"></a>
## 缓存使用

<a id="obtaining-a-cache-instance" name="obtaining-a-cache-instance"></a>
### 获取缓存实例

要获取缓存存储实例，你可以使用 `Cache` 门面，本文档通篇都将使用它。`Cache` 门面提供了对 Laravel 缓存契约底层实现的便捷、简洁的访问：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Support\Facades\Cache;

class UserController extends Controller
{
    /**
     * Show a list of all users of the application.
     */
    public function index(): array
    {
        $value = Cache::get('key');

        return [
            // ...
        ];
    }
}
```

<a id="accessing-multiple-cache-stores" name="accessing-multiple-cache-stores"></a>
#### 访问多个缓存存储

使用 `Cache` 门面，你可以通过 `store` 方法访问各种缓存存储。传递给 `store` 方法的键应与 `cache` 配置文件中 `stores` 配置数组里列出的某个存储相对应：

```php
$value = Cache::store('file')->get('foo');

Cache::store('redis')->put('bar', 'baz', 600); // 10 Minutes
```

<a id="retrieving-items-from-the-cache" name="retrieving-items-from-the-cache"></a>
### 从缓存中获取数据

`Cache` 门面的 `get` 方法用于从缓存中获取数据项。如果该数据项在缓存中不存在，将返回 `null`。如果需要，你可以向 `get` 方法传递第二个参数，指定在数据项不存在时希望返回的默认值：

```php
$value = Cache::get('key');

$value = Cache::get('key', 'default');
```

你甚至可以传递一个闭包作为默认值。如果指定的数据项在缓存中不存在，将返回该闭包的执行结果。传递闭包可以让你延迟从数据库或其他外部服务获取默认值的操作：

```php
$value = Cache::get('key', function () {
    return DB::table(/* ... */)->get();
});
```

<a id="determining-item-existence" name="determining-item-existence"></a>
#### 判断数据项是否存在

`has` 方法可用于判断某个数据项是否存在于缓存中。如果该数据项存在但其值为 `null`，此方法也会返回 `false`：

```php
if (Cache::has('key')) {
    // ...
}
```

<a id="incrementing-decrementing-values" name="incrementing-decrementing-values"></a>
#### 递增 / 递减值

`increment` 和 `decrement` 方法可用于调整缓存中整数类型数据项的值。这两个方法都接受一个可选的第二个参数，用于指定该数据项的值要递增或递减的数量：

```php
// Initialize the value if it does not exist...
Cache::add('key', 0, now()->plus(hours: 4));

// Increment or decrement the value...
Cache::increment('key');
Cache::increment('key', $amount);
Cache::decrement('key');
Cache::decrement('key', $amount);
```

<a id="retrieve-store" name="retrieve-store"></a>
#### 获取并存储

有时你可能希望从缓存中获取某个数据项，并在请求的数据项不存在时同时存储一个默认值。例如，你可能希望从缓存中获取所有用户，或者在缓存中不存在时从数据库查询并将它们添加到缓存中。你可以使用 `Cache::remember` 方法来实现这一点：

```php
$value = Cache::remember('users', $seconds, function () {
    return DB::table('users')->get();
});
```

如果该数据项在缓存中不存在，传递给 `remember` 方法的闭包将被执行，其结果会被放入缓存中。

如果你需要知道该数据项是从缓存中获取的，还是通过执行给定的闭包得到的，可以使用 `rememberWithWarmth` 方法。该方法返回一个数组，其中包含缓存的值以及一个布尔值，用于指示该数据项是否为「warm」（即从缓存中获取，而不是通过闭包解析得到的）：

```php
[$value, $warm] = Cache::rememberWithWarmth('users', $seconds, function () {
    return DB::table('users')->get();
});
```

你可以使用 `rememberForever` 方法从缓存中获取数据项，或者在其不存在时将其永久存储：

```php
$value = Cache::rememberForever('users', function () {
    return DB::table('users')->get();
});
```
<a id="swr" name="swr"></a>
#### 过期时重新验证

使用 `Cache::remember` 方法时，如果缓存值已过期，部分用户可能会遇到响应时间变慢的情况。对于某些类型的数据，在后台重新计算缓存值的同时允许提供部分过期的数据会非常有用，这样可以避免部分用户在计算缓存值时遭遇缓慢的响应。这通常被称为“过期时重新验证（stale-while-revalidate）”模式，而 `Cache::flexible` 方法正是该模式的实现。

flexible 方法接受一个数组，用于指定缓存值在多长时间内被视为“新鲜（fresh）”，以及何时变为“过期（stale）”。数组中的第一个值表示缓存被视为新鲜的秒数，而第二个值则定义了在必须重新计算之前，该缓存可以作为过期数据提供的最长时间。

如果在新鲜期内（第一个值之前）发起请求，则会立即返回缓存而无需重新计算。如果在过期期内（两个值之间）发起请求，则会将过期值返回给用户，并注册一个[延迟函数](/php/docs/13.x/helpers#deferred-functions)，以便在将响应发送给用户后刷新缓存值。如果在第二个值之后发起请求，则认为缓存已完全过期，系统会立即重新计算该值，这可能会导致用户获得较慢的响应：

```php
$value = Cache::flexible('users', [5, 10], function () {
    return DB::table('users')->get();
});
```

<a id="retrieve-delete" name="retrieve-delete"></a>
#### 检索并删除

如果你需要从缓存中检索一项数据然后将其删除，可以使用 `pull` 方法。与 `get` 方法一样，如果缓存中不存在该项数据，将返回 `null`：

```php
$value = Cache::pull('key');

$value = Cache::pull('key', 'default');
```

<a id="storing-items-in-the-cache" name="storing-items-in-the-cache"></a>
### 在缓存中存储数据

你可以使用 `Cache` 门面上的 `put` 方法将数据存储到缓存中：

```php
Cache::put('key', 'value', $seconds = 10);
```

如果未向 `put` 方法传递存储时间，该数据将被无限期存储：

```php
Cache::put('key', 'value');
```

除了以整数形式传递秒数外，你还可以传递一个 `DateTime` 实例来表示缓存项所需的过期时间：

```php
Cache::put('key', 'value', now()->plus(minutes: 10));
```

<a id="store-if-not-present" name="store-if-not-present"></a>
#### 仅在不存在时存储

`add` 方法仅在缓存存储中尚不存在该数据时，才会将其添加到缓存中。如果数据确实被添加到缓存中，该方法将返回 `true`；否则返回 `false`。`add` 方法是一个原子操作：

```php
Cache::add('key', 'value', $seconds);
```

<a id="extending-item-lifetime" name="extending-item-lifetime"></a>
### 延长缓存项生命周期

`touch` 方法允许你延长现有缓存项的生命周期（TTL）。如果缓存项存在且其过期时间已成功延长，`touch` 方法将返回 `true`；如果缓存中不存在该项，该方法将返回 `false`：

```php
Cache::touch('key', 3600);
```

你可以提供一个 `DateTimeInterface`、`DateInterval` 或 `Carbon` 实例来指定确切的过期时间：

```php
Cache::touch('key', now()->addHours(2));
```

<a id="storing-items-forever" name="storing-items-forever"></a>
#### 永久存储数据

`forever` 方法可用于将数据永久存储在缓存中。由于这些数据不会过期，因此必须使用 `forget` 方法手动将它们从缓存中移除：

```php
Cache::forever('key', 'value');
```

> [!NOTE]
> 如果你使用的是 Memcached 驱动，当缓存达到其大小上限时，“永久”存储的数据仍可能会被移除。

<a id="removing-items-from-the-cache" name="removing-items-from-the-cache"></a>
### 从缓存中移除数据

你可以使用 `forget` 方法从缓存中移除数据：

```php
Cache::forget('key');
```

你也可以通过提供零或负数的过期秒数来移除数据：

```php
Cache::put('key', 'value', 0);

Cache::put('key', 'value', -5);
```

你可以使用 `flush` 方法清空整个缓存：

```php
Cache::flush();
```

你可以使用 `flushLocks` 方法清除缓存中的所有原子锁：

```php
Cache::flushLocks();
```

> [!WARNING]
> 清空缓存不会遵循你配置的缓存“前缀”，并将从缓存中移除所有条目。在清理与其他应用共享的缓存时，请务必谨慎考虑这一点。

<a id="cache-memoization" name="cache-memoization"></a>
### 缓存记忆化

Laravel 的 `memo` 缓存驱动允许你在单次请求或任务执行期间，将已解析的缓存值临时存储在内存中。这可以防止在同一次执行过程中重复访问缓存，从而显著提升性能。

要使用记忆化缓存，请调用 `memo` 方法：

```php
use Illuminate\Support\Facades\Cache;

$value = Cache::memo()->get('key');
```

`memo` 方法还可选地接受一个缓存存储名称，用于指定记忆化驱动所要装饰的底层缓存存储：

```php
// Using the default cache store...
$value = Cache::memo()->get('key');

// Using the Redis cache store...
$value = Cache::memo('redis')->get('key');
```

针对给定键的首次 `get` 调用会从缓存存储中检索值，而在同一次请求或任务中的后续调用则会直接从内存中检索该值：

```php
// Hits the cache...
$value = Cache::memo()->get('key');

// Does not hit the cache, returns memoized value...
$value = Cache::memo()->get('key');
```

当调用修改缓存值的方法（如 `put`、`increment`、`remember` 等）时，记忆化缓存会自动清除已记忆的值，并将该变更方法调用委托给底层缓存存储：

```php
Cache::memo()->put('name', 'Taylor'); // Writes to underlying cache...
Cache::memo()->get('name');           // Hits underlying cache...
Cache::memo()->get('name');           // Memoized, does not hit cache...

Cache::memo()->put('name', 'Tim');    // Forgets memoized value, writes new value...
Cache::memo()->get('name');           // Hits underlying cache again...
```

<a id="the-cache-helper" name="the-cache-helper"></a>
### Cache 辅助函数

除了使用 `Cache` 门面外，你还可以使用全局 `cache` 函数通过缓存检索和存储数据。当仅传入单个字符串参数调用 `cache` 函数时，它将返回给定键对应的值：

```php
$value = cache('key');
```

如果你向该函数提供键值对数组和过期时间，它将在指定的持续时间内将这些值存储在缓存中：

```php
cache(['key' => 'value'], $seconds);

cache(['key' => 'value'], now()->plus(minutes: 10));
```

当不带任何参数调用 `cache` 函数时，它将返回 `Illuminate\Contracts\Cache\Factory` 实现的实例，使你可以调用其他缓存方法：

```php
cache()->remember('users', $seconds, function () {
    return DB::table('users')->get();
});
```

> [!NOTE]
> 在测试对全局 `cache` 函数的调用时，你可以像[测试门面](/php/docs/13.x/mocking#mocking-facades)一样使用 `Cache::shouldReceive` 方法。

<a id="cache-tags" name="cache-tags"></a>
## 缓存标签

> [!WARNING]
> 使用 `file`、`dynamodb`、`database` 或 `storage` 缓存驱动时，不支持缓存标签。

<a id="storing-tagged-cache-items" name="storing-tagged-cache-items"></a>
### 存储带标签的缓存项

缓存标签允许你为缓存中的相关数据打上标签，然后一次性清除已分配给特定标签的所有缓存值。你可以通过传入一个有序的标签名称数组来访问带标签的缓存。例如，让我们访问一个带标签的缓存并将值 `put` 到缓存中：

```php
use Illuminate\Support\Facades\Cache;

Cache::tags(['people', 'artists'])->put('John', $john, $seconds);
Cache::tags(['people', 'authors'])->put('Anne', $anne, $seconds);
```

<a id="accessing-tagged-cache-items" name="accessing-tagged-cache-items"></a>
### 访问带标签的缓存项

如果不提供当初用于存储该值的标签，就无法访问通过标签存储的数据项。要检索带标签的缓存项，请将相同的有序标签列表传递给 `tags` 方法，然后使用要检索的键调用 `get` 方法：

```php
$john = Cache::tags(['people', 'artists'])->get('John');

$anne = Cache::tags(['people', 'authors'])->get('Anne');
```

<a id="removing-tagged-cache-items" name="removing-tagged-cache-items"></a>
### 移除带标签的缓存项

你可以清除分配了单个标签或一组标签的所有数据项。例如，以下代码将移除所有带有 `people`、`authors` 或同时带有这两个标签的缓存。因此，`Anne` 和 `John` 都会从缓存中移除：

```php
Cache::tags(['people', 'authors'])->flush();
```

相比之下，下面的代码只会移除带有 `authors` 标签的缓存值，因此 `Anne` 会被移除，而 `John` 不会被移除：

```php
Cache::tags('authors')->flush();
```

<a id="atomic-locks" name="atomic-locks"></a>
## 原子锁

> [!WARNING]
> 要使用此功能，你的应用必须将 `memcached`、`redis`、`dynamodb`、`database`、`file` 或 `array` 缓存驱动作为应用的默认缓存驱动。此外，所有服务器都必须与同一个中心缓存服务器通信。

<a id="managing-locks" name="managing-locks"></a>
### 管理锁

原子锁允许你在无需担心竞态条件的情况下操作分布式锁。例如，[Laravel Cloud](https://cloud.laravel.com) 使用原子锁来确保同一时间服务器上仅执行一个远程任务。你可以使用 `Cache::lock` 方法创建和管理锁：

```php
use Illuminate\Support\Facades\Cache;

$lock = Cache::lock('foo', 10);

if ($lock->get()) {
    // Lock acquired for 10 seconds...

    $lock->release();
}
```

`get` 方法也接受一个闭包。闭包执行完毕后，Laravel 会自动释放该锁：

```php
Cache::lock('foo', 10)->get(function () {
    // Lock acquired for 10 seconds and automatically released...
});
```

如果在请求锁时该锁不可用，你可以指示 Laravel 等待指定的秒数。如果在指定的时间限制内无法获取锁，则会抛出 `Illuminate\Contracts\Cache\LockTimeoutException` 异常：

```php
use Illuminate\Contracts\Cache\LockTimeoutException;

$lock = Cache::lock('foo', 10);

try {
    $lock->block(5);

    // Lock acquired after waiting a maximum of 5 seconds...
} catch (LockTimeoutException $e) {
    // Unable to acquire lock...
} finally {
    $lock->release();
}
```

可以通过向 `block` 方法传递一个闭包来简化上述示例。当向此方法传递闭包时，Laravel 会尝试在指定秒数内获取锁，并在闭包执行完成后自动释放锁：

```php
Cache::lock('foo', 10)->block(5, function () {
    // Lock acquired for 10 seconds after waiting a maximum of 5 seconds...
});
```

<a id="managing-locks-across-processes" name="managing-locks-across-processes"></a>
### 跨进程管理锁

有时，你可能希望在一个进程中获取锁，并在另一个进程中释放它。例如，你可能在 Web 请求期间获取一个锁，并希望在该请求触发的队列任务结束时释放该锁。在这种场景下，你应该将锁的作用域“所有者令牌”传递给队列任务，以便该任务可以使用给定令牌重新实例化该锁。

在下面的示例中，如果成功获取锁，我们将分发一个队列任务。此外，我们还会通过锁的 `owner` 方法将锁的所有者令牌传递给该队列任务：

```php
$podcast = Podcast::find($id);

$lock = Cache::lock('processing', 120);

if ($lock->get()) {
    ProcessPodcast::dispatch($podcast, $lock->owner());
}
```

在应用的 `ProcessPodcast` 任务中，我们可以使用所有者令牌恢复并释放该锁：

```php
Cache::restoreLock('processing', $this->owner)->release();
```

如果你想无视锁的当前所有者而强制释放它，可以使用 `forceRelease` 方法：

```php
Cache::lock('processing')->forceRelease();
```

<a id="refreshing-locks" name="refreshing-locks"></a>
### 刷新锁

如果你需要延长当前所持有锁的过期时间，可以使用 `refresh` 方法。如果未提供秒数，将使用锁的原始持续时间。这对于耗时较长的操作非常有用——在这些场景下，你更倾向于先获取一个较短时间的锁并定期延长它，而不是一开始就获取一个过期时间非常长的锁：

```php
$lock = Cache::lock('generate-reports', 60);

if ($lock->get()) {
    foreach ($reports as $report) {
        $report->generate();

        // Extend the lock for another 60 seconds...
        $lock->refresh();
    }

    $lock->release();
}
```
<a id="concurrency-limiting" name="concurrency-limiting"></a>
### 并发限制

Laravel 的原子锁功能还提供了几种限制闭包并发执行的方法。当你希望在整个基础设施中只允许一个运行实例时，可以使用 `withoutOverlapping`：

```php
Cache::withoutOverlapping('foo', function () {
    // Lock acquired after waiting a maximum of 10 seconds...
});
```

默认情况下，锁会一直持有直到闭包执行完成，并且该方法最多等待 10 秒来获取锁。你可以使用额外的参数来自定义这些值：

```php
Cache::withoutOverlapping('foo', function () {
    // Lock acquired for 120 seconds after waiting a maximum of 5 seconds...
}, lockFor: 120, waitFor: 5);
```

如果在指定的等待时间内无法获取锁，将会抛出 `Illuminate\Contracts\Cache\LockTimeoutException` 异常。

如果你希望实现受控的并行执行，可以使用 `funnel` 方法来设置最大并发执行数。`funnel` 方法适用于任何支持锁的缓存驱动：

```php
Cache::funnel('foo')
    ->limit(3)
    ->releaseAfter(60)
    ->block(10)
    ->then(function () {
        // Concurrency lock acquired...
    }, function () {
        // Could not acquire concurrency lock...
    });
```

传入 `funnel` 的键用于标识被限制的资源。`limit` 方法定义了最大并发执行数。`releaseAfter` 方法设置了在已获取的槽位自动释放前的安全超时时间（秒）。`block` 方法设置了等待可用槽位的秒数。

如果你更倾向于通过异常来处理超时，而不是提供失败回调闭包，可以省略第二个闭包。如果在指定的等待时间内无法获取锁，将会抛出 `Illuminate\Cache\Limiters\LimiterTimeoutException` 异常：

```php
use Illuminate\Cache\Limiters\LimiterTimeoutException;

try {
    Cache::funnel('foo')
        ->limit(3)
        ->releaseAfter(60)
        ->block(10)
        ->then(function () {
            // Concurrency lock acquired...
        });
} catch (LimiterTimeoutException $e) {
    // Unable to acquire concurrency lock...
}
```

如果你想为并发限制器使用特定的缓存存储，可以在目标存储上调用 `funnel` 方法：

```php
Cache::store('redis')->funnel('foo')
    ->limit(3)
    ->block(10)
    ->then(function () {
        // Concurrency lock acquired using the "redis" store...
    });
```

> [!NOTE]
> `funnel` 方法要求缓存存储实现 `Illuminate\Contracts\Cache\LockProvider` 接口。如果你尝试在不支持锁的缓存存储上使用 `funnel`，将会抛出 `BadMethodCallException` 异常。

<a id="cache-failover" name="cache-failover"></a>
## 缓存故障转移

`failover` 缓存驱动在与缓存交互时提供自动故障转移功能。如果 `failover` 存储的主缓存存储因任何原因发生故障，Laravel 会自动尝试使用列表中配置的下一个存储。这对于在缓存可靠性至关重要的生产环境中确保高可用性特别有用。

要配置故障转移缓存存储，请指定 `failover` 驱动并提供一个按顺序尝试的存储名称数组。默认情况下，Laravel 在应用的 `config/cache.php` 配置文件中包含了一个故障转移配置示例：

```php
'failover' => [
    'driver' => 'failover',
    'stores' => [
        'database',
        'array',
    ],
],
```

一旦配置了使用 `failover` 驱动的存储，你需要在应用的 `.env` 文件中将该故障转移存储设置为默认缓存存储，以启用故障转移功能：

```ini
CACHE_STORE=failover
```

当缓存存储操作失败并触发故障转移时，Laravel 会分发 `Illuminate\Cache\Events\CacheFailedOver` 事件，使你能够上报或记录缓存存储已发生故障。

<a id="adding-custom-cache-drivers" name="adding-custom-cache-drivers"></a>
## 添加自定义缓存驱动

<a id="writing-the-driver" name="writing-the-driver"></a>
### 编写驱动

要创建自定义缓存驱动，首先需要实现 `Illuminate\Contracts\Cache\Store` [契约](/php/docs/13.x/contracts)。因此，一个 MongoDB 缓存实现可能如下所示：

```php
<?php

namespace App\Extensions;

use Illuminate\Contracts\Cache\Store;

class MongoStore implements Store
{
    public function get($key) {}
    public function many(array $keys) {}
    public function put($key, $value, $seconds) {}
    public function putMany(array $values, $seconds) {}
    public function increment($key, $value = 1) {}
    public function decrement($key, $value = 1) {}
    public function forever($key, $value) {}
    public function touch($key, $seconds) {}
    public function forget($key) {}
    public function flush() {}
    public function getPrefix() {}
}
```

我们只需要使用 MongoDB 连接来实现其中的每个方法即可。关于如何实现这些方法的示例，可以参考 [Laravel 框架源代码](https://github.com/laravel/framework) 中的 `Illuminate\Cache\MemcachedStore`。完成实现后，我们可以通过调用 `Cache` 门面的 `extend` 方法来完成自定义驱动的注册：

```php
Cache::extend('mongo', function (Application $app) {
    return Cache::repository(new MongoStore);
});
```

> [!NOTE]
> 如果你不确定将自定义缓存驱动代码放在哪里，可以在 `app` 目录下创建一个 `Extensions` 命名空间。不过请记住，Laravel 并没有死板的应用目录结构，你可以根据自己的喜好自由组织应用代码。

<a id="registering-the-driver" name="registering-the-driver"></a>
### 注册驱动

要向 Laravel 注册自定义缓存驱动，我们将使用 `Cache` 门面上的 `extend` 方法。由于其他服务提供者可能会在它们的 `boot` 方法中尝试读取缓存值，我们将在 `booting` 回调中注册自定义驱动。通过使用 `booting` 回调，可以确保自定义驱动在所有服务提供者的 `register` 方法执行之后、但在应用服务提供者的 `boot` 方法被调用之前完成注册。我们将在应用的 `App\Providers\AppServiceProvider` 类的 `register` 方法中注册该 `booting` 回调：

```php
<?php

namespace App\Providers;

use App\Extensions\MongoStore;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        $this->app->booting(function () {
             Cache::extend('mongo', function (Application $app) {
                 return Cache::repository(new MongoStore);
             });
         });
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        // ...
    }
}
```

传递给 `extend` 方法的第一个参数是驱动的名称，它将对应你在 `config/cache.php` 配置文件中的 `driver` 选项。第二个参数是一个闭包，该闭包应返回一个 `Illuminate\Cache\Repository` 实例。该闭包会接收一个 `$app` 实例，即[服务容器](/php/docs/13.x/container)的实例。

注册扩展后，将 `CACHE_STORE` 环境变量或应用 `config/cache.php` 配置文件中的 `default` 选项更新为你的扩展名称。

<a id="events" name="events"></a>
## 事件

要在每次缓存操作时执行代码，你可以监听缓存分发的各种[事件](/php/docs/13.x/events)：

<div class="overflow-auto">

| 事件名称                                            |
|-------------------------------------------------|
| `Illuminate\Cache\Events\CacheFlushed`          |
| `Illuminate\Cache\Events\CacheFlushing`         |
| `Illuminate\Cache\Events\CacheFlushFailed`      |
| `Illuminate\Cache\Events\CacheLocksFlushed`     |
| `Illuminate\Cache\Events\CacheLocksFlushing`    |
| `Illuminate\Cache\Events\CacheLocksFlushFailed` |
| `Illuminate\Cache\Events\CacheHit`              |
| `Illuminate\Cache\Events\CacheMissed`           |
| `Illuminate\Cache\Events\ForgettingKey`         |
| `Illuminate\Cache\Events\KeyForgetFailed`       |
| `Illuminate\Cache\Events\KeyForgotten`          |
| `Illuminate\Cache\Events\KeyWriteFailed`        |
| `Illuminate\Cache\Events\KeyWritten`            |
| `Illuminate\Cache\Events\RetrievingKey`         |
| `Illuminate\Cache\Events\RetrievingManyKeys`    |
| `Illuminate\Cache\Events\WritingKey`            |
| `Illuminate\Cache\Events\WritingManyKeys`       |

</div>

为了提升性能，你可以在应用的 `config/cache.php` 配置文件中，将指定缓存存储的 `events` 配置选项设置为 `false` 来禁用缓存事件：

```php
'database' => [
    'driver' => 'database',
    // ...
    'events' => false,
],
```
