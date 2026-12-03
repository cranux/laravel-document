# Redis

- [简介](#introduction)
- [配置](#configuration)
    - [集群](#clusters)
    - [Predis](#predis)
    - [PhpRedis](#phpredis)
- [与 Redis 交互](#interacting-with-redis)
    - [事务](#transactions)
    - [管道命令](#pipelining-commands)
- [发布 / 订阅](#pubsub)

<a id="introduction" name="introduction"></a>
## 简介

[Redis](https://redis.io) 是一个开源的高级键值存储系统。由于它的键可以包含[字符串（string）](https://redis.io/docs/latest/develop/data-types/strings/)、[哈希（hash）](https://redis.io/docs/latest/develop/data-types/hashes/)、[列表（list）](https://redis.io/docs/latest/develop/data-types/lists/)、[集合（set）](https://redis.io/docs/latest/develop/data-types/sets/)和[有序集合（sorted set）](https://redis.io/docs/latest/develop/data-types/sorted-sets/)，因此它常被称为数据结构服务器。

在 Laravel 中使用 Redis 之前，我们建议你通过 PECL 安装并使用 [PhpRedis](https://github.com/phpredis/phpredis) PHP 扩展。与「用户态（user-land）」PHP 扩展包相比，该扩展的安装过程更为复杂，但对于大量使用 Redis 的应用而言，它可能会带来更好的性能。如果你正在使用 [Laravel Sail](/php/docs/13.x/sail)，应用的 Docker 容器中已经预装了该扩展。

如果你无法安装 PhpRedis 扩展，可以通过 Composer 安装 `predis/predis` 扩展包。Predis 是一个完全用 PHP 编写的 Redis 客户端，不需要任何额外的扩展：

```shell
composer require predis/predis
```

<a id="configuration" name="configuration"></a>
## 配置

你可以通过 `config/database.php` 配置文件来配置应用的 Redis 设置。在该文件中，你会看到一个 `redis` 数组，其中包含了应用所使用的 Redis 服务器配置：

```php
'redis' => [

    'client' => env('REDIS_CLIENT', 'phpredis'),

    'options' => [
        'cluster' => env('REDIS_CLUSTER', 'redis'),
        'prefix' => env('REDIS_PREFIX', Str::slug((string) env('APP_NAME', 'laravel')).'-database-'),
    ],

    'default' => [
        'url' => env('REDIS_URL'),
        'host' => env('REDIS_HOST', '127.0.0.1'),
        'username' => env('REDIS_USERNAME'),
        'password' => env('REDIS_PASSWORD'),
        'port' => env('REDIS_PORT', '6379'),
        'database' => env('REDIS_DB', '0'),
    ],

    'cache' => [
        'url' => env('REDIS_URL'),
        'host' => env('REDIS_HOST', '127.0.0.1'),
        'username' => env('REDIS_USERNAME'),
        'password' => env('REDIS_PASSWORD'),
        'port' => env('REDIS_PORT', '6379'),
        'database' => env('REDIS_CACHE_DB', '1'),
    ],

],
```

配置文件中定义的每个 Redis 服务器都必须指定名称、主机和端口，除非你使用单个 URL 来表示该 Redis 连接：

```php
'redis' => [

    'client' => env('REDIS_CLIENT', 'phpredis'),

    'options' => [
        'cluster' => env('REDIS_CLUSTER', 'redis'),
        'prefix' => env('REDIS_PREFIX', Str::slug((string) env('APP_NAME', 'laravel')).'-database-'),
    ],

    'default' => [
        'url' => 'tcp://127.0.0.1:6379?database=0',
    ],

    'cache' => [
        'url' => 'tls://user:password@127.0.0.1:6380?database=1',
    ],

],
```

<a id="key-prefixes" name="key-prefixes"></a>
#### 键前缀

Laravel 会使用 Redis 配置中的 `prefix` 选项，为存储在 Redis 中的每个键添加前缀。默认情况下，该前缀派生自你的应用名称。如果同一应用的多个实例共享同一个 Redis 服务器（例如部署在同一台机器上的生产环境和预发布环境），它们将会使用相同的前缀并读取彼此的数据。例如，一个实例的队列工作进程可能会处理另一个实例分发的任务。

为避免这种情况，请使用 `REDIS_PREFIX` 环境变量为每个实例指定唯一的前缀，或者使用 `REDIS_DB` 和 `REDIS_CACHE_DB` 环境变量将每个实例指向各自的 Redis 数据库：

```ini
REDIS_PREFIX=laravel-staging-database-
```

如果你的应用使用了 [Horizon](/php/docs/13.x/horizon)，Horizon 会将其自身的数据存储在单独的前缀下，你可以通过 `HORIZON_PREFIX` 环境变量进行配置。

> [!WARNING]
> 更改现有应用的前缀会导致所有以旧前缀存储的队列任务和缓存值被忽略。

<a id="configuring-the-connection-scheme" name="configuring-the-connection-scheme"></a>
#### 配置连接协议

默认情况下，Redis 客户端在连接到你的 Redis 服务器时会使用 `tcp` 协议；不过，你也可以通过在 Redis 服务器配置数组中指定 `scheme` 配置选项来启用 TLS / SSL 加密：

```php
'default' => [
    'scheme' => 'tls',
    'url' => env('REDIS_URL'),
    'host' => env('REDIS_HOST', '127.0.0.1'),
    'username' => env('REDIS_USERNAME'),
    'password' => env('REDIS_PASSWORD'),
    'port' => env('REDIS_PORT', '6379'),
    'database' => env('REDIS_DB', '0'),
],
```

<a id="clusters" name="clusters"></a>
### 集群

如果你的应用使用了 Redis 服务器集群，应当在 Redis 配置的 `clusters` 键中定义这些集群。默认情况下该配置键并不存在，因此你需要在应用的 `config/database.php` 配置文件中自行创建：

```php
'redis' => [

    'client' => env('REDIS_CLIENT', 'phpredis'),

    'options' => [
        'cluster' => env('REDIS_CLUSTER', 'redis'),
        'prefix' => env('REDIS_PREFIX', Str::slug((string) env('APP_NAME', 'laravel')).'-database-'),
    ],

    'clusters' => [
        'default' => [
            [
                'url' => env('REDIS_URL'),
                'host' => env('REDIS_HOST', '127.0.0.1'),
                'username' => env('REDIS_USERNAME'),
                'password' => env('REDIS_PASSWORD'),
                'port' => env('REDIS_PORT', '6379'),
                'database' => env('REDIS_DB', '0'),
            ],
        ],
    ],

    // ...
],
```

默认情况下，由于 `options.cluster` 配置值被设为 `redis`，Laravel 会使用原生的 Redis 集群。Redis 集群是一个很好的默认选项，因为它能够优雅地处理故障转移（failover）。

在使用 Predis 时，Laravel 也支持客户端分片（client-side sharding）。不过，客户端分片无法处理故障转移；因此，它主要适用于可以从其他主数据存储重新获取的临时缓存数据。

如果你想使用客户端分片而非原生 Redis 集群，可以在应用的 `config/database.php` 配置文件中移除 `options.cluster` 配置值：

```php
'redis' => [

    'client' => env('REDIS_CLIENT', 'phpredis'),

    'clusters' => [
        // ...
    ],

    // ...
],
```

<a id="predis" name="predis"></a>
### Predis

如果你希望应用通过 Predis 扩展包与 Redis 交互，应确保将 `REDIS_CLIENT` 环境变量的值设置为 `predis`：

```php
'redis' => [

    'client' => env('REDIS_CLIENT', 'predis'),

    // ...
],
```

除了默认配置选项外，Predis 还支持为每个 Redis 服务器定义额外的[连接参数](https://github.com/nrk/predis/wiki/Connection-Parameters)。要使用这些额外配置选项，只需将它们添加到应用 `config/database.php` 配置文件中对应的 Redis 服务器配置中即可：

```php
'default' => [
    'url' => env('REDIS_URL'),
    'host' => env('REDIS_HOST', '127.0.0.1'),
    'username' => env('REDIS_USERNAME'),
    'password' => env('REDIS_PASSWORD'),
    'port' => env('REDIS_PORT', '6379'),
    'database' => env('REDIS_DB', '0'),
    'read_write_timeout' => 60,
],
```

<a id="phpredis" name="phpredis"></a>
### PhpRedis

默认情况下，Laravel 会使用 PhpRedis 扩展与 Redis 通信。Laravel 用于与 Redis 通信的客户端由 `redis.client` 配置选项的值决定，该选项通常会反映 `REDIS_CLIENT` 环境变量的值：

```php
'redis' => [

    'client' => env('REDIS_CLIENT', 'phpredis'),

    // ...
],
```

除了默认配置选项外，PhpRedis 还支持以下额外连接参数：`name`、`persistent`、`persistent_id`、`prefix`、`read_timeout`、`retry_interval`、`max_retries`、`backoff_algorithm`、`backoff_base`、`backoff_cap`、`timeout` 和 `context`。你可以将这些选项添加到 `config/database.php` 配置文件中的 Redis 服务器配置中：

```php
'default' => [
    'url' => env('REDIS_URL'),
    'host' => env('REDIS_HOST', '127.0.0.1'),
    'username' => env('REDIS_USERNAME'),
    'password' => env('REDIS_PASSWORD'),
    'port' => env('REDIS_PORT', '6379'),
    'database' => env('REDIS_DB', '0'),
    'read_timeout' => 60,
    'context' => [
        // 'auth' => ['username', 'secret'],
        // 'stream' => ['verify_peer' => false],
    ],
],
```

<a id="retry-and-backoff-configuration" name="retry-and-backoff-configuration"></a>
#### 重试与退避配置

`retry_interval`、`max_retries`、`backoff_algorithm`、`backoff_base` 和 `backoff_cap` 选项可用于配置 PhpRedis 客户端应如何尝试重新连接到 Redis 服务器。支持以下退避算法：`default`、`decorrelated_jitter`、`equal_jitter`、`exponential`、`uniform` 和 `constant`：

```php
'default' => [
    'url' => env('REDIS_URL'),
    'host' => env('REDIS_HOST', '127.0.0.1'),
    'username' => env('REDIS_USERNAME'),
    'password' => env('REDIS_PASSWORD'),
    'port' => env('REDIS_PORT', '6379'),
    'database' => env('REDIS_DB', '0'),
    'max_retries' => env('REDIS_MAX_RETRIES', 3),
    'backoff_algorithm' => env('REDIS_BACKOFF_ALGORITHM', 'decorrelated_jitter'),
    'backoff_base' => env('REDIS_BACKOFF_BASE', 100),
    'backoff_cap' => env('REDIS_BACKOFF_CAP', 1000),
],
```

在发生瞬时连接故障后，Laravel 会自动将安全的读命令重试一次。你可以使用 `command_retries` 选项为所有 Redis 命令配置重试次数：

```php
'default' => [
    // ...
    'command_retries' => env('REDIS_COMMAND_RETRIES', 0),
],
```

Predis 3.4.0 及更高版本通过 `Retry` 类支持内置的重试和退避配置。你可以使用 `max_retries` 选项配置重试次数，并使用 `retry` 选项配置退避策略。`retry` 选项应为一个以以下策略类之一为键的数组：`NoBackoff`、`EqualBackoff` 或 `ExponentialBackoff`：

```php
use Predis\Retry\Strategy\ExponentialBackoff;

'default' => [
    'url' => env('REDIS_URL'),
    // ...
    'retry' => [
        ExponentialBackoff::class => [
            env('REDIS_BACKOFF_BASE', 100),
            env('REDIS_BACKOFF_CAP', 1000),
            true, // Enable jitter...
        ],
    ],
    'max_retries' => env('REDIS_MAX_RETRIES', 3),
],
```

在 Redis 集群中使用 Predis 时，你可以在集群配置的 `parameters` 选项中定义重试配置：

```php
use Predis\Retry\Strategy\NoBackoff;

'clusters' => [
    'default' => [
        // ...
    ],
],

'options' => [
    'cluster' => env('REDIS_CLUSTER', 'redis'),
    'parameters' => [
        'retry' => [
            NoBackoff::class => [],
        ],
        'max_retries' => env('REDIS_MAX_RETRIES', 3),
    ],
],
```

<a id="unix-socket-connections" name="unix-socket-connections"></a>
#### Unix 套接字连接

Redis 连接还可以配置为使用 Unix 套接字而非 TCP。对于连接到与应用位于同一服务器上的 Redis 实例，这可以消除 TCP 开销，从而提升性能。要配置 Redis 使用 Unix 套接字，请将 `REDIS_HOST` 环境变量设置为 Redis 套接字的路径，并将 `REDIS_PORT` 环境变量设置为 `0`：

```env
REDIS_HOST=/run/redis/redis.sock
REDIS_PORT=0
```

<a id="phpredis-serialization" name="phpredis-serialization"></a>
#### PhpRedis 序列化与压缩

PhpRedis 扩展还可以配置为使用多种序列化器和压缩算法。这些算法可以通过 Redis 配置中的 `options` 数组进行配置：

```php
'redis' => [

    'client' => env('REDIS_CLIENT', 'phpredis'),

    'options' => [
        'cluster' => env('REDIS_CLUSTER', 'redis'),
        'prefix' => env('REDIS_PREFIX', Str::slug((string) env('APP_NAME', 'laravel')).'-database-'),
        'serializer' => Redis::SERIALIZER_MSGPACK,
        'compression' => Redis::COMPRESSION_LZ4,
    ],

    // ...
],
```

当前支持的序列化器包括：`Redis::SERIALIZER_NONE`（默认）、`Redis::SERIALIZER_PHP`、`Redis::SERIALIZER_JSON`、`Redis::SERIALIZER_IGBINARY` 和 `Redis::SERIALIZER_MSGPACK`。

支持的压缩算法包括：`Redis::COMPRESSION_NONE`（默认）、`Redis::COMPRESSION_LZF`、`Redis::COMPRESSION_ZSTD` 和 `Redis::COMPRESSION_LZ4`。

<a id="interacting-with-redis" name="interacting-with-redis"></a>
## 与 Redis 交互

你可以通过调用 `Redis` [门面](/php/docs/13.x/facades)上的各种方法来与 Redis 交互。`Redis` 门面支持动态方法，这意味着你可以在该门面上调用任意 [Redis 命令](https://redis.io/commands)，该命令将被直接传递给 Redis。在此示例中，我们将通过调用 `Redis` 门面上的 `get` 方法来调用 Redis `GET` 命令：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Support\Facades\Redis;
use Illuminate\View\View;

class UserController extends Controller
{
    /**
     * Show the profile for the given user.
     */
    public function show(string $id): View
    {
        return view('user.profile', [
            'user' => Redis::get('user:profile:'.$id)
        ]);
    }
}
```

如前所述，你可以在 `Redis` 门面上调用任何 Redis 命令。Laravel 使用魔术方法将命令传递给 Redis 服务器。如果某个 Redis 命令需要参数，你只需将这些参数传递给门面上对应的方法即可：

```php
use Illuminate\Support\Facades\Redis;

Redis::set('name', 'Taylor');

$values = Redis::lrange('names', 5, 10);
```

或者，你也可以使用 `Redis` 门面的 `command` 方法将命令传递给服务器，该方法接收命令名称作为第一个参数，值数组作为第二个参数：

```php
$values = Redis::command('lrange', ['name', 5, 10]);
```

<a id="using-multiple-redis-connections" name="using-multiple-redis-connections"></a>
#### 使用多个 Redis 连接

应用的 `config/database.php` 配置文件允许你定义多个 Redis 连接或服务器。你可以使用 `Redis` 门面的 `connection` 方法获取特定 Redis 连接的实例：

```php
$redis = Redis::connection('connection-name');
```

要获取默认 Redis 连接的实例，可以不带任何额外参数调用 `connection` 方法：

```php
$redis = Redis::connection();
```

<a id="transactions" name="transactions"></a>
### 事务

`Redis` 门面的 `transaction` 方法为 Redis 原生的 `MULTI` 和 `EXEC` 命令提供了便捷的封装。`transaction` 方法接收一个闭包作为唯一参数。该闭包会接收一个 Redis 连接实例，并可以向该实例发送任何想要执行的命令。闭包内发送的所有 Redis 命令都将作为一个原子事务一次性执行：

```php
use Redis;
use Illuminate\Support\Facades;

Facades\Redis::transaction(function (Redis $redis) {
    $redis->incr('user_visits', 1);
    $redis->incr('total_visits', 1);
});
```

> [!WARNING]
> 在定义 Redis 事务时，你不能从 Redis 连接中获取任何值。请记住，你的事务是作为单个原子操作执行的，只有当整个闭包中的所有命令都执行完毕后，该操作才会真正执行。

#### Lua 脚本

`eval` 方法提供了另一种在单个原子操作中执行多个 Redis 命令的方式。不过，`eval` 方法的优势在于可以在该操作期间与 Redis 键值进行交互并检查其值。Redis 脚本使用 [Lua 编程语言](https://www.lua.org)编写。

起初 `eval` 方法可能让人有些望而生畏，我们先来看一个基础示例以快速上手。`eval` 方法需要传入多个参数。首先，你应将 Lua 脚本（作为字符串）传给该方法；其次，应传入脚本所交互的键的数量（作为整数）；第三，应传入这些键的名称；最后，还可以传入脚本中需要访问的任何其他额外参数。

在这个示例中，我们将递增一个计数器，检查它的新值，并在第一个计数器的值大于五时递增第二个计数器。最后，我们将返回第一个计数器的值：

```php
$value = Redis::eval(<<<'LUA'
    local counter = redis.call("incr", KEYS[1])

    if counter > 5 then
        redis.call("incr", KEYS[2])
    end

    return counter
LUA, 2, 'first-counter', 'second-counter');
```

> [!NOTE]
> 有关 Redis 脚本的更多信息，请参阅 [Redis 文档](https://redis.io/commands/eval)。

<a id="pipelining-commands" name="pipelining-commands"></a>
### 管道命令

有时你可能需要执行数十条 Redis 命令。无需为每条命令都向 Redis 服务器发起一次网络往返，你可以使用 `pipeline` 方法。`pipeline` 方法接收一个参数：一个接收 Redis 实例的闭包。你可以向该 Redis 实例发送所有命令，它们将被一次性发送至 Redis 服务器，以减少与服务器之间的网络往返次数。这些命令仍将按照发出的顺序依次执行：

```php
use Redis;
use Illuminate\Support\Facades;

Facades\Redis::pipeline(function (Redis $pipe) {
    for ($i = 0; $i < 1000; $i++) {
        $pipe->set("key:$i", $i);
    }
});
```

<a id="pubsub" name="pubsub"></a>
## 发布 / 订阅

Laravel 为 Redis 的 `publish` 和 `subscribe` 命令提供了便捷的接口。这些 Redis 命令允许你在给定的「频道（channel）」上监听消息。你可以从另一个应用甚至使用另一种编程语言向该频道发布消息，从而实现应用与进程之间的轻松通信。

首先，让我们使用 `subscribe` 方法设置一个频道监听器。由于调用 `subscribe` 方法会启动一个长时间运行的进程，我们会将该方法调用放在一个 [Artisan 命令](/php/docs/13.x/artisan)中：

```php
<?php

namespace App\Console\Commands;

use Illuminate\Console\Command;
use Illuminate\Support\Facades\Redis;

class RedisSubscribe extends Command
{
    /**
     * The name and signature of the console command.
     *
     * @var string
     */
    protected $signature = 'redis:subscribe';

    /**
     * The console command description.
     *
     * @var string
     */
    protected $description = 'Subscribe to a Redis channel';

    /**
     * Execute the console command.
     */
    public function handle(): void
    {
        Redis::subscribe(['test-channel'], function (string $message) {
            echo $message;
        });
    }
}
```

现在我们可以使用 `publish` 方法向该频道发布消息：

```php
use Illuminate\Support\Facades\Redis;

Route::get('/publish', function () {
    // ...

    Redis::publish('test-channel', json_encode([
        'name' => 'Adam Wathan'
    ]));
});
```

<a id="wildcard-subscriptions" name="wildcard-subscriptions"></a>
#### 通配符订阅

使用 `psubscribe` 方法，你可以订阅通配符频道，这在捕获所有频道上的全部消息时非常有用。频道名称将作为第二个参数传递给所提供的闭包：

```php
Redis::psubscribe(['*'], function (string $message, string $channel) {
    echo $message;
});

Redis::psubscribe(['users.*'], function (string $message, string $channel) {
    echo $message;
});
```
