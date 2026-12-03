# 日志

- [简介](#introduction)
- [配置](#configuration)
    - [可用的通道驱动](#available-channel-drivers)
    - [通道前置条件](#channel-prerequisites)
    - [记录弃用警告](#logging-deprecation-warnings)
- [构建日志堆栈](#building-log-stacks)
- [编写日志消息](#writing-log-messages)
    - [上下文信息](#contextual-information)
    - [写入指定通道](#writing-to-specific-channels)
- [自定义 Monolog 通道](#monolog-channel-customization)
    - [为通道自定义 Monolog](#customizing-monolog-for-channels)
    - [创建 Monolog 处理器通道](#creating-monolog-handler-channels)
    - [通过工厂创建自定义通道](#creating-custom-channels-via-factories)
- [使用 Pail 实时追踪日志消息](#tailing-log-messages-using-pail)
    - [安装](#pail-installation)
    - [使用](#pail-usage)
    - [过滤日志](#pail-filtering-logs)

<a id="introduction" name="introduction"></a>
## 简介

为了帮助你更好地了解应用程序内部正在发生的情况，Laravel 提供了强大的日志服务，使你能够将消息记录到文件、系统错误日志中，甚至发送到 Slack 以通知整个团队。

Laravel 日志基于“通道”（channel）。每个通道代表一种特定的日志信息写入方式。例如，`single` 通道将日志文件写入单个日志文件中，而 `slack` 通道则将日志消息发送到 Slack。根据消息的严重程度，日志消息可以被写入多个通道。

在底层，Laravel 使用了 [Monolog](https://github.com/Seldaek/monolog) 库，它为多种强大的日志处理器提供了支持。Laravel 让配置这些处理器变得轻而易举，使你可以自由组合它们来定制应用程序的日志处理方式。

<a id="configuration" name="configuration"></a>
## 配置

控制应用程序日志行为的所有配置选项都存放在 `config/logging.php` 配置文件中。该文件允许你配置应用程序的日志通道，因此请务必查看每个可用通道及其选项。下面我们将介绍几个常用选项。

默认情况下，Laravel 在记录消息时会使用 `stack` 通道。`stack` 通道用于将多个日志通道聚合成一个单独的通道。有关构建堆栈的更多信息，请查看[下方文档](#building-log-stacks)。

<a id="available-channel-drivers" name="available-channel-drivers"></a>
### 可用的通道驱动

每个日志通道都由一个“驱动”（driver）提供支持。驱动决定了日志消息实际如何记录以及记录到何处。以下日志通道驱动在每个 Laravel 应用程序中均可用。你的应用程序 `config/logging.php` 配置文件中已经包含了其中大多数驱动的条目，因此请务必查看该文件以熟悉其内容：

<div class="overflow-auto">

| 名称 | 描述 |
| --- | --- |
| `custom` | 调用指定工厂来创建通道的驱动。 |
| `daily` | 基于 `RotatingFileHandler` 的 Monolog 驱动，按天轮转日志文件。 |
| `monthly` | 基于 `RotatingFileHandler` 的 Monolog 驱动，按月轮转日志文件。 |
| `errorlog` | 基于 `ErrorLogHandler` 的 Monolog 驱动。 |
| `monolog` | 可使用任何受支持 Monolog 处理器的 Monolog 工厂驱动。 |
| `single` | 基于单个文件或路径的日志通道（`StreamHandler`）。 |
| `slack` | 基于 `SlackWebhookHandler` 的 Monolog 驱动。 |
| `stack` | 用于方便创建“多通道”组合通道的包装器。 |
| `syslog` | 基于 `SyslogHandler` 的 Monolog 驱动。 |

</div>

> [!NOTE]
> 请查看关于[高级通道自定义](#monolog-channel-customization)的文档，以了解有关 `monolog` 和 `custom` 驱动的更多信息。

<a id="configuring-the-channel-name" name="configuring-the-channel-name"></a>
#### 配置通道名称

默认情况下，Monolog 在实例化时会使用与当前环境匹配的“通道名称”，例如 `production` 或 `local`。要更改此值，可以在通道配置中添加 `name` 选项：

```php
'stack' => [
    'driver' => 'stack',
    'name' => 'channel-name',
    'channels' => ['single', 'slack'],
],
```

<a id="channel-prerequisites" name="channel-prerequisites"></a>
### 通道前置条件

<a id="configuring-the-single-daily-and-monthly-channels" name="configuring-the-single-daily-and-monthly-channels"></a>
#### 配置 Single、Daily 和 Monthly 通道

`single`、`daily` 和 `monthly` 通道有三个可选配置项：`bubble`、`permission` 和 `locking`。

<div class="overflow-auto">

| 名称 | 描述 | 默认值 |
| --- | --- | --- |
| `bubble` | 指示消息在处理后是否应冒泡传递到其他通道。 | `true` |
| `locking` | 在写入日志文件之前尝试锁定该文件。 | `false` |
| `permission` | 日志文件的权限。 | `0644` |

</div>

此外，`daily` 和 `monthly` 通道的保留策略可以通过 `max_files` 配置选项进行设置。也可以使用 `LOG_DAILY_DAYS` 环境变量来配置 `daily` 通道的保留天数。

<a id="configuring-the-papertrail-channel" name="configuring-the-papertrail-channel"></a>
#### 配置 Papertrail 通道

`papertrail` 通道需要 `host` 和 `port` 配置选项。这些值可以通过 `PAPERTRAIL_URL` 和 `PAPERTRAIL_PORT` 环境变量来定义。你可以从 [Papertrail](https://help.papertrailapp.com/kb/configuration/configuring-centralized-logging-from-php-apps/#send-events-from-php-app) 获取这些值。

<a id="configuring-the-slack-channel" name="configuring-the-slack-channel"></a>
#### 配置 Slack 通道

`slack` 通道需要一个 `url` 配置选项。该值可以通过 `LOG_SLACK_WEBHOOK_URL` 环境变量来定义。此 URL 应与你为 Slack 团队配置的 [incoming webhook](https://slack.com/apps/A0F7XDUAZ-incoming-webhooks) 的 URL 相匹配。

默认情况下，Slack 只会接收 `critical` 及以上级别的日志；不过，你可以使用 `LOG_LEVEL` 环境变量，或者通过修改 Slack 日志通道配置数组中的 `level` 配置选项来调整此行为。

<a id="logging-deprecation-warnings" name="logging-deprecation-warnings"></a>
### 记录弃用警告

PHP、Laravel 以及其他库经常会通知用户某些功能已被弃用，并将在未来版本中移除。如果你想记录这些弃用警告，可以使用 `LOG_DEPRECATIONS_CHANNEL` 环境变量或在应用程序的 `config/logging.php` 配置文件中指定你偏好的 `deprecations` 日志通道：

```php
'deprecations' => [
    'channel' => env('LOG_DEPRECATIONS_CHANNEL', 'null'),
    'trace' => env('LOG_DEPRECATIONS_TRACE', false),
],

'channels' => [
    // ...
]
```

或者，你也可以定义一个名为 `deprecations` 的日志通道。如果存在此名称的日志通道，它将始终用于记录弃用警告：

```php
'channels' => [
    'deprecations' => [
        'driver' => 'single',
        'path' => storage_path('logs/php-deprecation-warnings.log'),
    ],
],
```

<a id="building-log-stacks" name="building-log-stacks"></a>
## 构建日志堆栈

如前所述，为方便起见，`stack` 驱动允许你将多个通道组合成单个日志通道。为了说明如何使用日志堆栈，我们来看一个在生产环境中可能会用到的配置示例：

```php
'channels' => [
    'stack' => [
        'driver' => 'stack',
        'channels' => ['syslog', 'slack'], // [tl! add]
        'ignore_exceptions' => false,
    ],

    'syslog' => [
        'driver' => 'syslog',
        'level' => env('LOG_LEVEL', 'debug'),
        'facility' => env('LOG_SYSLOG_FACILITY', LOG_USER),
        'replace_placeholders' => true,
    ],

    'slack' => [
        'driver' => 'slack',
        'url' => env('LOG_SLACK_WEBHOOK_URL'),
        'username' => env('LOG_SLACK_USERNAME', 'Laravel Log'),
        'emoji' => env('LOG_SLACK_EMOJI', ':boom:'),
        'level' => env('LOG_LEVEL', 'critical'),
        'replace_placeholders' => true,
    ],
],
```

让我们剖析一下这个配置。首先，注意我们的 `stack` 通道通过其 `channels` 选项聚合了另外两个通道：`syslog` 和 `slack`。因此，在记录消息时，这两个通道都有机会记录该消息。不过，正如我们在下面将看到的，这些通道是否真正记录该消息取决于消息的严重程度 / “级别”。

<a id="log-levels" name="log-levels"></a>
#### 日志级别

请注意上面示例中 `syslog` 和 `slack` 通道配置里存在的 `level` 配置选项。该选项决定了消息被该通道记录所需达到的最低“级别”。为 Laravel 日志服务提供底层支持的 Monolog 提供了 [RFC 5424 规范](https://tools.ietf.org/html/rfc5424) 中定义的所有日志级别。按严重程度从高到低依次为：**emergency**、**alert**、**critical**、**error**、**warning**、**notice**、**info** 和 **debug**。

因此，假设我们使用 `debug` 方法记录一条消息：

```php
Log::debug('An informational message.');
```

根据我们的配置，`syslog` 通道会将该消息写入系统日志；然而，由于该消息的级别不是 `critical` 或以上，它不会被发送到 Slack。但是，如果我们记录一条 `emergency` 消息，它将被同时发送到系统日志和 Slack，因为 `emergency` 级别高于这两个通道的最低级别阈值：

```php
Log::emergency('The system is down!');
```

<a id="writing-log-messages" name="writing-log-messages"></a>
## 编写日志消息

你可以使用 `Log` [门面](/php/docs/13.x/facades)向日志中写入信息。如前所述，日志记录器提供了 [RFC 5424 规范](https://tools.ietf.org/html/rfc5424) 中定义的八个日志级别：**emergency**、**alert**、**critical**、**error**、**warning**、**notice**、**info** 和 **debug**：

```php
use Illuminate\Support\Facades\Log;

Log::emergency($message);
Log::alert($message);
Log::critical($message);
Log::error($message);
Log::warning($message);
Log::notice($message);
Log::info($message);
Log::debug($message);
```

你可以调用这些方法中的任意一个来记录对应级别的消息。默认情况下，消息将被写入你在 `logging` 配置文件中设置的默认日志通道：

```php
<?php

namespace App\Http\Controllers;

use App\Models\User;
use Illuminate\Support\Facades\Log;
use Illuminate\View\View;

class UserController extends Controller
{
    /**
     * Show the profile for the given user.
     */
    public function show(string $id): View
    {
        Log::info('Showing the user profile for user: {id}', ['id' => $id]);

        return view('user.profile', [
            'user' => User::findOrFail($id)
        ]);
    }
}
```

<a id="contextual-information" name="contextual-information"></a>
### 上下文信息

可以向日志方法传递一个上下文数据数组。这些上下文数据将被格式化并与日志消息一同显示：

```php
use Illuminate\Support\Facades\Log;

Log::info('User {id} failed to login.', ['id' => $user->id]);
```

有时，你可能希望指定一些上下文信息，使其包含在特定通道中所有后续的日志条目中。例如，你可能希望记录与进入应用程序的每个请求相关联的请求 ID。为此，你可以调用 `Log` 门面的 `withContext` 方法：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Str;
use Symfony\Component\HttpFoundation\Response;

class AssignRequestId
{
    /**
     * Handle an incoming request.
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        $requestId = (string) Str::uuid();

        Log::withContext([
            'request-id' => $requestId
        ]);

        $response = $next($request);

        $response->headers->set('Request-Id', $requestId);

        return $response;
    }
}
```

如果你希望在_所有_日志通道之间共享上下文信息，可以调用 `Log::shareContext()` 方法。该方法会将上下文信息提供给所有已创建的通道以及随后创建的任何通道：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Str;
use Symfony\Component\HttpFoundation\Response;

class AssignRequestId
{
    /**
     * Handle an incoming request.
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        $requestId = (string) Str::uuid();

        Log::shareContext([
            'request-id' => $requestId
        ]);

        // ...
    }
}
```

> [!NOTE]
> 如果你需要在处理队列任务时共享日志上下文，可以使用[任务中间件](/php/docs/13.x/queues#job-middleware)。
<a id="writing-to-specific-channels" name="writing-to-specific-channels"></a>
### 写入指定通道

有时你可能希望将消息记录到应用程序默认通道之外的其他通道。你可以使用 `Log` 门面上的 `channel` 方法来获取配置文件中定义的任意通道并向其写入日志：

```php
use Illuminate\Support\Facades\Log;

Log::channel('slack')->info('Something happened!');
```

如果你想创建一个由多个通道组成的按需日志栈，可以使用 `stack` 方法：

```php
Log::stack(['single', 'slack'])->info('Something happened!');
```

<a id="on-demand-channels" name="on-demand-channels"></a>
#### 按需通道

你也可以在运行时提供配置来创建一个按需通道，而无需将该配置预先写入应用程序的 `logging` 配置文件中。为此，你可以向 `Log` 门面的 `build` 方法传入一个配置数组：

```php
use Illuminate\Support\Facades\Log;

Log::build([
  'driver' => 'single',
  'path' => storage_path('logs/custom.log'),
])->info('Something happened!');
```

你还可以将按需通道包含在按需日志栈中。只需将你的按需通道实例放入传递给 `stack` 方法的数组中即可实现：

```php
use Illuminate\Support\Facades\Log;

$channel = Log::build([
  'driver' => 'single',
  'path' => storage_path('logs/custom.log'),
]);

Log::stack(['slack', $channel])->info('Something happened!');
```

<a id="monolog-channel-customization" name="monolog-channel-customization"></a>
## Monolog 通道自定义

<a id="customizing-monolog-for-channels" name="customizing-monolog-for-channels"></a>
### 为通道自定义 Monolog

有时你可能需要完全控制现有通道的 Monolog 配置方式。例如，你可能希望为 Laravel 内置的 `single` 通道配置一个自定义的 Monolog `FormatterInterface` 实现。

首先，在通道的配置中定义一个 `tap` 数组。该 `tap` 数组应包含一组类，这些类会在 Monolog 实例创建后有机会对其进行自定义（或 "tap" 切入）。这些类没有固定的存放位置要求，因此你可以在应用程序中自由创建一个目录来存放它们：

```php
'single' => [
    'driver' => 'single',
    'tap' => [App\Logging\CustomizeFormatter::class],
    'path' => storage_path('logs/laravel.log'),
    'level' => env('LOG_LEVEL', 'debug'),
    'replace_placeholders' => true,
],
```

在通道上配置好 `tap` 选项后，就可以定义用于自定义 Monolog 实例的类了。这个类只需要一个方法：`__invoke`，它接收一个 `Illuminate\Log\Logger` 实例。`Illuminate\Log\Logger` 实例会将所有方法调用代理到底层的 Monolog 实例：

```php
<?php

namespace App\Logging;

use Illuminate\Log\Logger;
use Monolog\Formatter\LineFormatter;

class CustomizeFormatter
{
    /**
     * Customize the given logger instance.
     */
    public function __invoke(Logger $logger): void
    {
        foreach ($logger->getHandlers() as $handler) {
            $handler->setFormatter(new LineFormatter(
                '[%datetime%] %channel%.%level_name%: %message% %context% %extra%'
            ));
        }
    }
}
```

> [!NOTE]
> 所有的 "tap" 类都会通过[服务容器](/php/docs/13.x/container)进行解析，因此它们所需的任何构造函数依赖都会被自动注入。

<a id="creating-monolog-handler-channels" name="creating-monolog-handler-channels"></a>
### 创建 Monolog 处理器通道

Monolog 提供了多种[可用的处理器](https://github.com/Seldaek/monolog/tree/main/src/Monolog/Handler)，而 Laravel 并没有为每一种都内置对应的通道。在某些情况下，你可能希望创建一个自定义通道，它仅仅是一个没有对应 Laravel 日志驱动的特定 Monolog 处理器实例。使用 `monolog` 驱动可以轻松创建这类通道。

使用 `monolog` 驱动时，`handler` 配置选项用于指定要实例化的处理器。此外，还可以通过 `handler_with` 配置选项指定该处理器所需的任何构造函数参数：

```php
'logentries' => [
    'driver'  => 'monolog',
    'handler' => Monolog\Handler\SyslogUdpHandler::class,
    'handler_with' => [
        'host' => 'my.logentries.internal.datahubhost.company.com',
        'port' => '10000',
    ],
],
```

<a id="monolog-formatters" name="monolog-formatters"></a>
#### Monolog 格式化器

使用 `monolog` 驱动时，默认会使用 Monolog 的 `LineFormatter` 作为格式化器。不过，你可以使用 `formatter` 和 `formatter_with` 配置选项来自定义传递给处理器的格式化器类型：

```php
'browser' => [
    'driver' => 'monolog',
    'handler' => Monolog\Handler\BrowserConsoleHandler::class,
    'formatter' => Monolog\Formatter\HtmlFormatter::class,
    'formatter_with' => [
        'dateFormat' => 'Y-m-d',
    ],
],
```

如果你使用的 Monolog 处理器本身能够提供自己的格式化器，可以将 `formatter` 配置选项的值设置为 `default`：

```php
'newrelic' => [
    'driver' => 'monolog',
    'handler' => Monolog\Handler\NewRelicHandler::class,
    'formatter' => 'default',
],
```

<a id="monolog-processors" name="monolog-processors"></a>
#### Monolog 预处理器

Monolog 还可以在记录日志消息之前对其进行处理。你可以创建自己的预处理器，或者使用 [Monolog 提供的现有预处理器](https://github.com/Seldaek/monolog/tree/main/src/Monolog/Processor)。

如果你想为 `monolog` 驱动自定义预处理器，可以在通道配置中添加 `processors` 配置项：

```php
'memory' => [
    'driver' => 'monolog',
    'handler' => Monolog\Handler\StreamHandler::class,
    'handler_with' => [
        'stream' => 'php://stderr',
    ],
    'processors' => [
        // Simple syntax...
        Monolog\Processor\MemoryUsageProcessor::class,

        // With options...
        [
            'processor' => Monolog\Processor\PsrLogMessageProcessor::class,
            'with' => ['removeUsedContextFields' => true],
        ],
    ],
],
```

<a id="creating-custom-channels-via-factories" name="creating-custom-channels-via-factories"></a>
### 通过工厂创建自定义通道

如果你想定义一个完全自定义的通道，从而对 Monolog 的实例化和配置拥有完全控制权，可以在 `config/logging.php` 配置文件中指定 `custom` 驱动类型。你的配置应包含一个 `via` 选项，其中指定用于创建 Monolog 实例的工厂类名：

```php
'channels' => [
    'example-custom-channel' => [
        'driver' => 'custom',
        'via' => App\Logging\CreateCustomLogger::class,
    ],
],
```

配置好 `custom` 驱动通道后，就可以定义用于创建 Monolog 实例的类了。这个类只需要一个 `__invoke` 方法，该方法应返回 Monolog logger 实例。此方法将接收通道配置数组作为其唯一参数：

```php
<?php

namespace App\Logging;

use Monolog\Logger;

class CreateCustomLogger
{
    /**
     * Create a custom Monolog instance.
     */
    public function __invoke(array $config): Logger
    {
        return new Logger(/* ... */);
    }
}
```

<a id="tailing-log-messages-using-pail" name="tailing-log-messages-using-pail"></a>
## 使用 Pail 实时追踪日志消息

通常你可能需要实时追踪应用程序的日志。例如，在调试问题或监控应用程序日志中的特定类型错误时。

Laravel Pail 是一个扩展包，可让你直接通过命令行轻松查看 Laravel 应用程序的日志文件。与标准的 `tail` 命令不同，Pail 旨在兼容任何日志驱动，包括 [Laravel Nightwatch](https://nightwatch.laravel.com)、Sentry 或 Flare。此外，Pail 还提供了一组实用的过滤器，帮助你快速找到所需内容。

<img src="https://laravel.com/img/docs/pail-example.png">

<a id="pail-installation" name="pail-installation"></a>
### 安装

> [!WARNING]
> Laravel Pail 需要 [PCNTL](https://www.php.net/manual/en/book.pcntl.php) PHP 扩展。

首先，使用 Composer 包管理器将 Pail 安装到你的项目中：

```shell
composer require --dev laravel/pail
```

<a id="pail-usage" name="pail-usage"></a>
### 使用方法

要开始追踪日志，请运行 `pail` 命令：

```shell
php artisan pail
```

要提高输出的详细程度并避免截断（…），请使用 `-v` 选项：

```shell
php artisan pail -v
```

要获得最高详细程度并显示异常堆栈跟踪，请使用 `-vv` 选项：

```shell
php artisan pail -vv
```

要停止追踪日志，请随时按 `Ctrl+C`。

<a id="pail-filtering-logs" name="pail-filtering-logs"></a>
### 过滤日志

<a id="pail-filtering-logs-filter-option" name="pail-filtering-logs-filter-option"></a>
#### `--filter`

你可以使用 `--filter` 选项按日志的类型、文件、消息以及堆栈跟踪内容进行过滤：

```shell
php artisan pail --filter="QueryException"
```

<a id="pail-filtering-logs-message-option" name="pail-filtering-logs-message-option"></a>
#### `--message`

若要仅按日志消息进行过滤，可以使用 `--message` 选项：

```shell
php artisan pail --message="User created"
```

<a id="pail-filtering-logs-level-option" name="pail-filtering-logs-level-option"></a>
#### `--level`

`--level` 选项可用于按[日志级别](#log-levels)过滤日志：

```shell
php artisan pail --level=error
```

<a id="pail-filtering-logs-user-option" name="pail-filtering-logs-user-option"></a>
#### `--user`

若要仅显示特定用户处于已认证状态时写入的日志，可以向 `--user` 选项提供该用户的 ID：

```shell
php artisan pail --user=1
```
