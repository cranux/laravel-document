# 限流

- [简介](#introduction)
    - [缓存配置](#cache-configuration)
- [基本用法](#basic-usage)
    - [手动递增尝试次数](#manually-incrementing-attempts)
    - [清除尝试次数](#clearing-attempts)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了一个简单易用的限流抽象层，可与应用的[缓存](cache)配合使用，提供一种在指定时间窗口内限制任意操作的简便方法。

> [!NOTE]
> 如果你希望对传入的 HTTP 请求进行限流，请参阅[限流器中间件文档](/php/docs/13.x/routing#rate-limiting)。

<a id="cache-configuration" name="cache-configuration"></a>
### 缓存配置

通常情况下，限流器会使用应用 `cache` 配置文件中 `default` 键所定义的默认应用缓存。不过，你也可以在应用的 `cache` 配置文件中定义 `limiter` 键，以指定限流器应使用的缓存驱动：

```php
'default' => env('CACHE_STORE', 'database'),

'limiter' => 'redis', // [tl! add]
```

<a id="basic-usage" name="basic-usage"></a>
## 基本用法

可以使用 `Illuminate\Support\Facades\RateLimiter` 门面与限流器进行交互。限流器提供的最简单方法是 `attempt` 方法，它会在指定的秒数内对给定的回调进行限流。

当回调没有剩余可用尝试次数时，`attempt` 方法将返回 `false`；否则，`attempt` 方法将返回回调的执行结果或 `true`。`attempt` 方法接受的第一个参数是限流器「键」（key），它可以是你选择的任意字符串，用于表示被限流的操作：

```php
use Illuminate\Support\Facades\RateLimiter;

$executed = RateLimiter::attempt(
    'send-message:'.$user->id,
    $perMinute = 5,
    function() {
        // Send message...
    }
);

if (! $executed) {
    return 'Too many messages sent!';
}
```

如有需要，你还可以向 `attempt` 方法提供第四个参数，即「衰减速率」（decay rate），也就是可用尝试次数重置前的秒数。例如，我们可以修改上面的示例，使其每两分钟允许五次尝试：

```php
$executed = RateLimiter::attempt(
    'send-message:'.$user->id,
    $perTwoMinutes = 5,
    function() {
        // Send message...
    },
    $decayRate = 120,
);
```

<a id="manually-incrementing-attempts" name="manually-incrementing-attempts"></a>
### 手动递增尝试次数

如果你想手动与限流器交互，还可以使用其他多种方法。例如，你可以调用 `tooManyAttempts` 方法来判断给定的限流器键是否已超过每分钟允许的最大尝试次数：

```php
use Illuminate\Support\Facades\RateLimiter;

if (RateLimiter::tooManyAttempts('send-message:'.$user->id, $perMinute = 5)) {
    return 'Too many attempts!';
}

RateLimiter::increment('send-message:'.$user->id);

// Send message...
```

在对可能接收大量并发请求的端点进行限流时，你可能希望直接检查 `increment` 方法的返回值，而不是将 `tooManyAttempts` 和 `increment` 作为两个独立操作来使用。在使用 `redis`、`memcached` 或 `database` 缓存存储时，该值会以原子方式递增，从而确保每个并发请求都能获得唯一的计数：

```php
use Illuminate\Support\Facades\RateLimiter;

$perMinute = 5;

if (RateLimiter::increment('send-message:'.$user->id) > $perMinute) {
    return 'Too many attempts!';
}

// Send message...
```

或者，你可以使用 `remaining` 方法获取给定键的剩余尝试次数。如果给定键还有剩余重试次数，可以调用 `increment` 方法来递增总尝试次数：

```php
use Illuminate\Support\Facades\RateLimiter;

if (RateLimiter::remaining('send-message:'.$user->id, $perMinute = 5)) {
    RateLimiter::increment('send-message:'.$user->id);

    // Send message...
}
```

如果你想将给定限流器键的值一次递增超过 1，可以向 `increment` 方法传入所需的增量值：

```php
RateLimiter::increment('send-message:'.$user->id, amount: 5);
```

<a id="determining-limiter-availability" name="determining-limiter-availability"></a>
#### 判断限流器何时可用

当某个键没有剩余尝试次数时，`availableIn` 方法会返回距离下次可再次尝试还需等待的秒数：

```php
use Illuminate\Support\Facades\RateLimiter;

if (RateLimiter::tooManyAttempts('send-message:'.$user->id, $perMinute = 5)) {
    $seconds = RateLimiter::availableIn('send-message:'.$user->id);

    return 'You may try again in '.$seconds.' seconds.';
}

RateLimiter::increment('send-message:'.$user->id);

// Send message...
```

<a id="clearing-attempts" name="clearing-attempts"></a>
### 清除尝试次数

你可以使用 `clear` 方法重置给定限流器键的尝试次数。例如，可以在接收者阅读某条消息时重置尝试次数：

```php
use App\Models\Message;
use Illuminate\Support\Facades\RateLimiter;

/**
 * Mark the message as read.
 */
public function read(Message $message): Message
{
    $message->markAsRead();

    RateLimiter::clear('send-message:'.$message->user_id);

    return $message;
}
```
