# Laravel Telescope

- [简介](#introduction)
- [安装](#installation)
    - [仅本地安装](#local-only-installation)
    - [配置](#configuration)
    - [数据清理](#data-pruning)
    - [仪表盘授权](#dashboard-authorization)
- [升级 Telescope](#upgrading-telescope)
- [过滤](#filtering)
    - [条目](#filtering-entries)
    - [批次](#filtering-batches)
- [标签](#tagging)
- [可用的监听器](#available-watchers)
    - [批处理监听器](#batch-watcher)
    - [缓存监听器](#cache-watcher)
    - [命令监听器](#command-watcher)
    - [Dump 监听器](#dump-watcher)
    - [事件监听器](#event-watcher)
    - [异常监听器](#exception-watcher)
    - [Gate 监听器](#gate-watcher)
    - [HTTP 客户端监听器](#http-client-watcher)
    - [任务监听器](#job-watcher)
    - [日志监听器](#log-watcher)
    - [邮件监听器](#mail-watcher)
    - [模型监听器](#model-watcher)
    - [通知监听器](#notification-watcher)
    - [查询监听器](#query-watcher)
    - [Redis 监听器](#redis-watcher)
    - [请求监听器](#request-watcher)
    - [调度监听器](#schedule-watcher)
    - [视图监听器](#view-watcher)
- [显示用户头像](#displaying-user-avatars)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Telescope](https://github.com/laravel/telescope) 是你本地 Laravel 开发环境的绝佳伴侣。Telescope 可以让你深入了解进入应用的请求、异常、日志条目、数据库查询、队列任务、邮件、通知、缓存操作、定时任务、变量输出（dump）等信息。

<img src="https://laravel.com/img/docs/telescope-example.png">

<a id="installation" name="installation"></a>
## 安装

你可以使用 Composer 包管理器将 Telescope 安装到你的 Laravel 项目中：

```shell
composer require laravel/telescope
```

安装 Telescope 后，请使用 `telescope:install` Artisan 命令发布其前端资源和数据库迁移。安装 Telescope 后，你还应该运行 `migrate` 命令，以创建用于存储 Telescope 数据的数据表：

```shell
php artisan telescope:install

php artisan migrate
```

最后，你可以通过 `/telescope` 路由访问 Telescope 仪表盘。

<a id="local-only-installation" name="local-only-installation"></a>
### 仅本地安装

如果你计划仅在本地开发环境中使用 Telescope 辅助开发，可以使用 `--dev` 标志安装 Telescope：

```shell
composer require laravel/telescope --dev

php artisan telescope:install

php artisan migrate
```

运行 `telescope:install` 后，你应该从应用的 `bootstrap/providers.php` 配置文件中移除 `TelescopeServiceProvider` 服务提供者的注册。取而代之的是，在 `App\Providers\AppServiceProvider` 类的 `register` 方法中手动注册 Telescope 的服务提供者。我们在注册服务提供者之前会先确保当前环境为 `local`：

```php
/**
 * Register any application services.
 */
public function register(): void
{
    if ($this->app->environment('local') && class_exists(\Laravel\Telescope\TelescopeServiceProvider::class)) {
        $this->app->register(\Laravel\Telescope\TelescopeServiceProvider::class);
        $this->app->register(TelescopeServiceProvider::class);
    }
}
```

最后，你还应该通过在 `composer.json` 文件中添加以下内容，防止 Telescope 扩展包被[自动发现](/php/docs/13.x/packages#package-discovery)：

```json
"extra": {
    "laravel": {
        "dont-discover": [
            "laravel/telescope"
        ]
    }
},
```

<a id="configuration" name="configuration"></a>
### 配置

发布 Telescope 的资源后，其主配置文件将位于 `config/telescope.php`。该配置文件允许你配置[监听器选项](#available-watchers)。每个配置选项都包含其用途说明，因此请务必仔细浏览此文件。

如果需要，你可以使用 `enabled` 配置选项完全禁用 Telescope 的数据收集功能：

```php
'enabled' => env('TELESCOPE_ENABLED', true),
```

<a id="content-security-policy-csp-nonce" name="content-security-policy-csp-nonce"></a>
#### 内容安全策略（CSP）Nonce

如果你想在 Telescope 视图所使用的 script 和 style 标签上使用 [nonce 属性](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/nonce)作为你的[内容安全策略](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP)的一部分，可以使用 `Telescope::cspNonce` 方法来指定要使用的 nonce。该方法通常应在中间件中调用，以便为每个请求分配一个新的 nonce：

```php
use Closure;
use Illuminate\Http\Request;
use Laravel\Telescope\Telescope;
use Symfony\Component\HttpFoundation\Response;

public function handle(Request $request, Closure $next): Response
{
    Telescope::cspNonce('csp-nonce');

    return $next($request);
}
```

你可以将此中间件添加到应用 `config/telescope.php` 配置文件中的 `middleware` 选项里：

```php
'middleware' => [
    'web',
    App\Http\Middleware\AddTelescopeCspNonce::class,
    Authorize::class,
],
```

<a id="data-pruning" name="data-pruning"></a>
### 数据清理

如果不进行清理，`telescope_entries` 数据表会很快累积大量记录。为了缓解这一问题，你应该[调度](/php/docs/13.x/scheduling) `telescope:prune` Artisan 命令，使其每天运行一次：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('telescope:prune')->daily();
```

默认情况下，所有超过 24 小时的条目都将被清理。调用该命令时，你可以使用 `hours` 选项来决定保留 Telescope 数据的时长。例如，以下命令将删除所有创建于 48 小时之前的记录：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('telescope:prune --hours=48')->daily();
```

<a id="dashboard-authorization" name="dashboard-authorization"></a>
### 仪表盘授权

Telescope 仪表盘可通过 `/telescope` 路由访问。默认情况下，你只能在 `local` 环境中访问该仪表盘。在 `app/Providers/TelescopeServiceProvider.php` 文件中，有一个[授权 Gate](/php/docs/13.x/authorization#gates) 定义。此授权 Gate 控制在**非本地**环境中对 Telescope 的访问。你可以根据需要自由修改此 Gate，以限制对 Telescope 的访问：

```php
use App\Models\User;

/**
 * Register the Telescope gate.
 *
 * This gate determines who can access Telescope in non-local environments.
 */
protected function gate(): void
{
    Gate::define('viewTelescope', function (User $user) {
        return in_array($user->email, [
            'taylor@laravel.com',
        ]);
    });
}
```

> [!WARNING]
> 你应确保在生产环境中将 `APP_ENV` 环境变量更改为 `production`。否则，你的 Telescope 页面将会被公开访问。

<a id="upgrading-telescope" name="upgrading-telescope"></a>
## 升级 Telescope

升级到新的 Telescope 主版本时，务必仔细阅读[升级指南](https://github.com/laravel/telescope/blob/master/UPGRADE.md)。

此外，升级到任何新的 Telescope 版本时，都应重新发布 Telescope 的前端资源：

```shell
php artisan telescope:publish
```

为了保持资源处于最新状态并避免未来更新时出现问题，你可以将 `vendor:publish --tag=laravel-assets` 命令添加到应用 `composer.json` 文件的 `post-update-cmd` 脚本中：

```json
{
    "scripts": {
        "post-update-cmd": [
            "@php artisan vendor:publish --tag=laravel-assets --ansi --force"
        ]
    }
}
```

<a id="filtering" name="filtering"></a>
## 过滤

<a id="filtering-entries" name="filtering-entries"></a>
### 条目

你可以通过 `App\Providers\TelescopeServiceProvider` 类中定义的 `filter` 闭包来过滤 Telescope 记录的数据。默认情况下，该闭包在 `local` 环境中记录所有数据，而在所有其他环境中仅记录异常、失败的任务、定时任务以及带有受监控标签的数据：

```php
use Laravel\Telescope\IncomingEntry;
use Laravel\Telescope\Telescope;

/**
 * Register any application services.
 */
public function register(): void
{
    $this->hideSensitiveRequestDetails();

    Telescope::filter(function (IncomingEntry $entry) {
        if ($this->app->environment('local')) {
            return true;
        }

        return $entry->isReportableException() ||
            $entry->isFailedJob() ||
            $entry->isScheduledTask() ||
            $entry->isSlowQuery() ||
            $entry->hasMonitoredTag();
    });
}
```

<a id="filtering-batches" name="filtering-batches"></a>
### 批次

`filter` 闭包用于过滤单个条目的数据，而你可以使用 `filterBatch` 方法注册一个闭包，用于过滤给定请求或控制台命令的所有数据。如果该闭包返回 `true`，则所有条目都会被 Telescope 记录：

```php
use Illuminate\Support\Collection;
use Laravel\Telescope\IncomingEntry;
use Laravel\Telescope\Telescope;

/**
 * Register any application services.
 */
public function register(): void
{
    $this->hideSensitiveRequestDetails();

    Telescope::filterBatch(function (Collection $entries) {
        if ($this->app->environment('local')) {
            return true;
        }

        return $entries->contains(function (IncomingEntry $entry) {
            return $entry->isReportableException() ||
                $entry->isFailedJob() ||
                $entry->isScheduledTask() ||
                $entry->isSlowQuery() ||
                $entry->hasMonitoredTag();
            });
    });
}
```

<a id="tagging" name="tagging"></a>
## 标签

Telescope 允许你按“标签（tag）”搜索条目。通常，标签是 Telescope 自动添加到条目中的 Eloquent 模型类名或已认证用户的 ID。有时，你可能希望为条目附加自定义的标签。为此，你可以使用 `Telescope::tag` 方法。`tag` 方法接受一个闭包，该闭包应返回一个标签数组。闭包返回的标签将与 Telescope 自动附加到条目的任何标签合并。通常，你应该在 `App\Providers\TelescopeServiceProvider` 类的 `register` 方法中调用 `tag` 方法：

```php
use Laravel\Telescope\EntryType;
use Laravel\Telescope\IncomingEntry;
use Laravel\Telescope\Telescope;

/**
 * Register any application services.
 */
public function register(): void
{
    $this->hideSensitiveRequestDetails();

    Telescope::tag(function (IncomingEntry $entry) {
        return $entry->type === EntryType::REQUEST
            ? ['status:'.$entry->content['response_status']]
            : [];
    });
}
```

<a id="available-watchers" name="available-watchers"></a>
## 可用的监听器

Telescope 的“监听器（watcher）”会在执行请求或控制台命令时收集应用数据。你可以在 `config/telescope.php` 配置文件中自定义要启用的监听器列表：

```php
'watchers' => [
    Watchers\CacheWatcher::class => true,
    Watchers\CommandWatcher::class => true,
    // ...
],
```

部分监听器还允许你提供额外的自定义选项：

```php
'watchers' => [
    Watchers\QueryWatcher::class => [
        'enabled' => env('TELESCOPE_QUERY_WATCHER', true),
        'slow' => 100,
    ],
    // ...
],
```

<a id="batch-watcher" name="batch-watcher"></a>
### 批处理监听器

批处理监听器记录有关队列[批处理](/php/docs/13.x/queues#job-batching)的信息，包括任务和连接信息。

<a id="cache-watcher" name="cache-watcher"></a>
### 缓存监听器

缓存监听器在缓存键命中、未命中、更新和移除时记录数据。

<a id="command-watcher" name="command-watcher"></a>
### 命令监听器

命令监听器在执行 Artisan 命令时记录参数、选项、退出码和输出内容。如果你希望将某些命令排除在监听器的记录之外，可以在 `config/telescope.php` 文件的 `ignore` 选项中指定这些命令：

```php
'watchers' => [
    Watchers\CommandWatcher::class => [
        'enabled' => env('TELESCOPE_COMMAND_WATCHER', true),
        'ignore' => ['key:generate'],
    ],
    // ...
],
```

<a id="dump-watcher" name="dump-watcher"></a>
### Dump 监听器

Dump 监听器在 Telescope 中记录并显示你的变量输出（dump）。在使用 Laravel 时，可以使用全局 `dump` 函数来输出变量。必须在浏览器中打开 Dump 监听器标签页才能记录输出，否则这些输出将被监听器忽略。

<a id="event-watcher" name="event-watcher"></a>
### 事件监听器

事件监听器记录由你的应用分发的任何[事件](/php/docs/13.x/events)的载荷、监听器和事件广播数据。Laravel 框架内部事件会被事件监听器忽略。

<a id="exception-watcher" name="exception-watcher"></a>
### 异常监听器

异常监听器记录由你的应用抛出的任何可报告异常的数据和堆栈跟踪信息。

<a id="gate-watcher" name="gate-watcher"></a>
### Gate 监听器

Gate 监听器记录应用执行的 [Gate 和策略（Policy）](/php/docs/13.x/authorization)检查的数据和结果。如果你希望将某些权限（abilities）排除在监听器的记录之外，可以在 `config/telescope.php` 文件的 `ignore_abilities` 选项中指定它们：

```php
'watchers' => [
    Watchers\GateWatcher::class => [
        'enabled' => env('TELESCOPE_GATE_WATCHER', true),
        'ignore_abilities' => ['viewNova'],
    ],
    // ...
],
```

<a id="http-client-watcher" name="http-client-watcher"></a>
### HTTP 客户端监听器

HTTP 客户端监听器记录你的应用发出的[HTTP 客户端请求](/php/docs/13.x/http-client)。

<a id="job-watcher" name="job-watcher"></a>
### 任务监听器

任务监听器记录由你的应用分发的任何[任务](/php/docs/13.x/queues)的数据和状态。

<a id="log-watcher" name="log-watcher"></a>
### 日志监听器

日志监听器记录由你的应用写入的任何[日志数据](/php/docs/13.x/logging)。

默认情况下，Telescope 仅记录 `error` 及以上级别的日志。不过，你可以修改应用 `config/telescope.php` 配置文件中的 `level` 选项来改变这一行为：

```php
'watchers' => [
    Watchers\LogWatcher::class => [
        'enabled' => env('TELESCOPE_LOG_WATCHER', true),
        'level' => 'debug',
    ],

    // ...
],
```

<a id="mail-watcher" name="mail-watcher"></a>
### 邮件监听器

邮件监听器允许你在浏览器中预览由你的应用发送的[邮件](/php/docs/13.x/mail)及其相关数据。你还可以将邮件下载为 `.eml` 文件。

<a id="model-watcher" name="model-watcher"></a>
### 模型监听器

每当分发 Eloquent [模型事件](/php/docs/13.x/eloquent#events)时，模型监听器都会记录模型的变更。你可以通过监听器的 `events` 选项指定应记录哪些模型事件：

```php
'watchers' => [
    Watchers\ModelWatcher::class => [
        'enabled' => env('TELESCOPE_MODEL_WATCHER', true),
        'events' => ['eloquent.created*', 'eloquent.updated*'],
    ],
    // ...
],
```

如果你希望记录在给定请求期间水合（hydrated）的模型数量，请启用 `hydrations` 选项：

```php
'watchers' => [
    Watchers\ModelWatcher::class => [
        'enabled' => env('TELESCOPE_MODEL_WATCHER', true),
        'events' => ['eloquent.created*', 'eloquent.updated*'],
        'hydrations' => true,
    ],
    // ...
],
```

<a id="notification-watcher" name="notification-watcher"></a>
### 通知监听器

通知监听器记录由你的应用发送的所有[通知](/php/docs/13.x/notifications)。如果通知触发了电子邮件并且你启用了邮件监听器，则该邮件也可以在邮件监听器界面中进行预览。

<a id="query-watcher" name="query-watcher"></a>
### 查询监听器

查询监听器记录应用执行的所有查询的原始 SQL、绑定参数和执行时间。该监听器还会将执行时间超过 100 毫秒的查询标记为 `slow`。你可以使用监听器的 `slow` 选项自定义慢查询阈值：

```php
'watchers' => [
    Watchers\QueryWatcher::class => [
        'enabled' => env('TELESCOPE_QUERY_WATCHER', true),
        'slow' => 50,
    ],
    // ...
],
```

<a id="redis-watcher" name="redis-watcher"></a>
### Redis 监听器

Redis 监听器记录你的应用执行的所有 [Redis](/php/docs/13.x/redis) 命令。如果你使用 Redis 进行缓存，缓存命令也会被 Redis 监听器记录。

<a id="request-watcher" name="request-watcher"></a>
### 请求监听器

请求监听器记录与应用处理的任何请求相关联的请求、请求头、Session 和响应数据。你可以通过 `size_limit`（单位为千字节）选项限制所记录的响应数据大小：

```php
'watchers' => [
    Watchers\RequestWatcher::class => [
        'enabled' => env('TELESCOPE_REQUEST_WATCHER', true),
        'size_limit' => env('TELESCOPE_RESPONSE_SIZE_LIMIT', 64),
    ],
    // ...
],
```

<a id="schedule-watcher" name="schedule-watcher"></a>
### 调度监听器

调度监听器记录由你的应用运行的任何[定时任务](/php/docs/13.x/scheduling)的命令和输出。

<a id="view-watcher" name="view-watcher"></a>
### 视图监听器

视图监听器记录渲染视图时所使用的[视图](/php/docs/13.x/views)名称、路径、数据和“合成器（composers）”。

<a id="displaying-user-avatars" name="displaying-user-avatars"></a>
## 显示用户头像

Telescope 仪表盘会显示保存给定条目时已认证用户的头像。默认情况下，Telescope 会使用 Gravatar 网络服务获取头像。不过，你可以通过在 `App\Providers\TelescopeServiceProvider` 类中注册一个回调来自定义头像 URL。该回调将接收用户的 ID 和电子邮箱地址，并应返回用户的头像图片 URL：

```php
use App\Models\User;
use Laravel\Telescope\Telescope;

/**
 * Register any application services.
 */
public function register(): void
{
    // ...

    Telescope::avatar(function (?string $id, ?string $email) {
        return ! is_null($id)
            ? '/avatars/'.User::find($id)->avatar_path
            : '/generic-avatar.jpg';
    });
}
```
