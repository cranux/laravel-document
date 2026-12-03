# Laravel Pulse

- [简介](#introduction)
- [安装](#installation)
    - [配置](#configuration)
- [仪表盘](#dashboard)
    - [授权](#dashboard-authorization)
    - [自定义](#dashboard-customization)
    - [解析用户](#dashboard-resolving-users)
    - [卡片](#dashboard-cards)
- [捕获条目](#capturing-entries)
    - [记录器](#recorders)
    - [过滤](#filtering)
- [性能](#performance)
    - [使用不同的数据库](#using-a-different-database)
    - [Redis 采集](#ingest)
    - [采样](#sampling)
    - [修剪](#trimming)
    - [处理 Pulse 异常](#pulse-exceptions)
- [自定义卡片](#custom-cards)
    - [卡片组件](#custom-card-components)
    - [样式](#custom-card-styling)
    - [数据捕获与聚合](#custom-card-data)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Pulse](https://github.com/laravel/pulse) 能够让你一目了然地洞察应用的性能与使用情况。借助 Pulse，你可以追踪慢任务、慢接口等性能瓶颈，找出最活跃的用户等。

如需对单个事件进行深度调试，请查看 [Laravel Telescope](/php/docs/13.x/telescope)。

<a id="installation" name="installation"></a>
## 安装

> [!WARNING]
> Pulse 的官方存储实现目前需要 MySQL、MariaDB 或 PostgreSQL 数据库。如果你正在使用其他数据库引擎，则需要为 Pulse 数据单独准备一个 MySQL、MariaDB 或 PostgreSQL 数据库。

你可以使用 Composer 包管理器来安装 Pulse：

```shell
composer require laravel/pulse
```

接下来，你应该使用 `vendor:publish` Artisan 命令发布 Pulse 的配置文件和数据库迁移文件：

```shell
php artisan vendor:publish --provider="Laravel\Pulse\PulseServiceProvider"
```

最后，你应该运行 `migrate` 命令以创建用于存储 Pulse 数据的数据表：

```shell
php artisan migrate
```

运行完 Pulse 的数据库迁移后，你就可以通过 `/pulse` 路由访问 Pulse 仪表盘。

> [!NOTE]
> 如果你不想将 Pulse 数据存储在应用的主数据库中，可以[指定一个专用的数据库连接](#using-a-different-database)。

<a id="configuration" name="configuration"></a>
### 配置

Pulse 的许多配置选项都可以通过环境变量进行控制。要查看可用选项、注册新的记录器或配置高级选项，你可以发布 `config/pulse.php` 配置文件：

```shell
php artisan vendor:publish --tag=pulse-config
```

如果你的缓存配置中定义了 `serializable_classes` 数组，则需要将该数组中添加以下类以支持默认的 Pulse 卡片：

```php
'serializable_classes' => [
    // ...
    Carbon\CarbonImmutable::class,
    Illuminate\Support\Collection::class,
    stdClass::class,
],
```

<a id="dashboard" name="dashboard"></a>
## 仪表盘

<a id="dashboard-authorization" name="dashboard-authorization"></a>
### 授权

Pulse 仪表盘可以通过 `/pulse` 路由访问。默认情况下，你只能在 `local` 环境中访问该仪表盘，因此你需要通过自定义 `'viewPulse'` 授权 Gate 来为生产环境配置访问权限。你可以在应用的 `app/Providers/AppServiceProvider.php` 文件中完成此操作：

```php
use App\Models\User;
use Illuminate\Support\Facades\Gate;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Gate::define('viewPulse', function (User $user) {
        return $user->isAdmin();
    });

    // ...
}
```

<a id="dashboard-customization" name="dashboard-customization"></a>
### 自定义

你可以通过发布仪表盘视图来配置 Pulse 仪表盘的卡片和布局。仪表盘视图将被发布到 `resources/views/vendor/pulse/dashboard.blade.php`：

```shell
php artisan vendor:publish --tag=pulse-dashboard
```

该仪表盘由 [Livewire](https://livewire.laravel.com/) 驱动，无需重新构建任何 JavaScript 资源即可自定义卡片和布局。

在该文件中，`<x-pulse>` 组件负责渲染仪表盘，并为卡片提供网格布局。如果你希望仪表盘占满整个屏幕宽度，可以为该组件提供 `full-width` 属性：

```blade
<x-pulse full-width>
    ...
</x-pulse>
```

默认情况下，`<x-pulse>` 组件会创建一个 12 列的网格，但你可以使用 `cols` 属性来自定义列数：

```blade
<x-pulse cols="16">
    ...
</x-pulse>
```

每张卡片都接受 `cols` 和 `rows` 属性来控制其所占空间与位置：

```blade
<livewire:pulse.usage cols="4" rows="2" />
```

大多数卡片还接受 `expand` 属性，用于显示完整卡片内容而不是滚动查看：

```blade
<livewire:pulse.slow-queries expand />
```

<a id="dashboard-resolving-users" name="dashboard-resolving-users"></a>
### 解析用户

对于显示用户信息的卡片（例如 Application Usage 卡片），Pulse 只会记录用户的 ID。在渲染仪表盘时，Pulse 会从你默认的 `Authenticatable` 模型中解析 `name` 和 `email` 字段，并使用 Gravatar 网络服务显示头像。

你可以在应用的 `App\Providers\AppServiceProvider` 类中调用 `Pulse::user` 方法来自定义这些字段和头像。

`user` 方法接受一个闭包，该闭包将接收要显示的 `Authenticatable` 模型，并应返回一个包含该用户的 `name`、`extra` 和 `avatar` 信息的数组：

```php
use Laravel\Pulse\Facades\Pulse;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Pulse::user(fn ($user) => [
        'name' => $user->name,
        'extra' => $user->email,
        'avatar' => $user->avatar_url,
    ]);

    // ...
}
```

> [!NOTE]
> 你可以通过实现 `Laravel\Pulse\Contracts\ResolvesUsers` 契约并在 Laravel 的[服务容器](/php/docs/13.x/container#binding-a-singleton)中绑定它，来完全自定义如何捕获和获取已认证用户。

<a id="dashboard-cards" name="dashboard-cards"></a>
### 卡片

<a id="servers-card" name="servers-card"></a>
#### Servers

`<livewire:pulse.servers />` 卡片显示所有正在运行 `pulse:check` 命令的服务器的系统资源使用情况。有关系统资源报告的更多信息，请参阅[服务器记录器](#servers-recorder)文档。

如果你更换了基础设施中的某台服务器，可能希望在经过一定时间后不再于 Pulse 仪表盘中显示该非活动服务器。你可以使用 `ignore-after` 属性来实现这一点，该属性接受一个秒数，表示非活动服务器在多少秒后应从 Pulse 仪表盘中移除。或者，你也可以提供一个相对时间格式的字符串，例如 `1 hour` 或 `3 days and 1 hour`：

```blade
<livewire:pulse.servers ignore-after="3 hours" />
```

<a id="application-usage-card" name="application-usage-card"></a>
#### Application Usage

`<livewire:pulse.usage />` 卡片显示向你的应用发起请求、分发任务以及遇到慢请求的前 10 位用户。

如果你想同时在屏幕上查看所有使用指标，可以多次引入该卡片并指定 `type` 属性：

```blade
<livewire:pulse.usage type="requests" />
<livewire:pulse.usage type="slow_requests" />
<livewire:pulse.usage type="jobs" />
```

要了解如何自定义 Pulse 获取和显示用户信息的方式，请查阅我们关于[解析用户](#dashboard-resolving-users)的文档。

> [!NOTE]
> 如果你的应用接收大量请求或分发大量任务，你可能需要启用[采样](#sampling)。有关更多信息，请参阅[用户请求记录器](#user-requests-recorder)、[用户任务记录器](#user-jobs-recorder)和[慢任务记录器](#slow-jobs-recorder)文档。

<a id="exceptions-card" name="exceptions-card"></a>
#### Exceptions

`<livewire:pulse.exceptions />` 卡片显示应用中发生异常的频率与最近发生时间。默认情况下，异常会根据异常类及其发生位置进行分组。有关更多信息，请参阅[异常记录器](#exceptions-recorder)文档。

<a id="queues-card" name="queues-card"></a>
#### Queues

`<livewire:pulse.queues />` 卡片显示应用中队列的吞吐量，包括已入队、正在处理、已处理、已释放和已失败的任务数量。有关更多信息，请参阅[队列记录器](#queues-recorder)文档。

<a id="slow-requests-card" name="slow-requests-card"></a>
#### Slow Requests

`<livewire:pulse.slow-requests />` 卡片显示应用中超过配置阈值（默认为 1,000ms）的传入请求。有关更多信息，请参阅[慢请求记录器](#slow-requests-recorder)文档。

<a id="slow-jobs-card" name="slow-jobs-card"></a>
#### Slow Jobs

`<livewire:pulse.slow-jobs />` 卡片显示应用中超过配置阈值（默认为 1,000ms）的队列任务。有关更多信息，请参阅[慢任务记录器](#slow-jobs-recorder)文档。

<a id="slow-queries-card" name="slow-queries-card"></a>
#### Slow Queries

`<livewire:pulse.slow-queries />` 卡片显示应用中超过配置阈值（默认为 1,000ms）的数据库查询。

默认情况下，慢查询会根据 SQL 查询（不含绑定参数）及其发生位置进行分组，但如果你希望仅按 SQL 查询分组，也可以选择不捕获位置信息。

如果你因超大型 SQL 查询启用语法高亮而遇到渲染性能问题，可以通过添加 `without-highlighting` 属性来禁用高亮显示：

```blade
<livewire:pulse.slow-queries without-highlighting />
```

有关更多信息，请参阅[慢查询记录器](#slow-queries-recorder)文档。

<a id="slow-outgoing-requests-card" name="slow-outgoing-requests-card"></a>
#### Slow Outgoing Requests

`<livewire:pulse.slow-outgoing-requests />` 卡片显示使用 Laravel 的 [HTTP 客户端](/php/docs/13.x/http-client)发起的、超过配置阈值（默认为 1,000ms）的传出请求。

默认情况下，条目将按完整 URL 分组。不过，你可能希望使用正则表达式对相似的传出请求进行规范化或分组。有关更多信息，请参阅[慢传出请求记录器](#slow-outgoing-requests-recorder)文档。

<a id="cache-card" name="cache-card"></a>
#### Cache

`<livewire:pulse.cache />` 卡片显示应用的缓存命中与未命中统计信息，包括全局统计以及单个键的统计。

默认情况下，条目将按键进行分组。不过，你可能希望使用正则表达式对相似的键进行规范化或分组。有关更多信息，请参阅[缓存交互记录器](#cache-interactions-recorder)文档。

<a id="capturing-entries" name="capturing-entries"></a>
## 捕获条目

大多数 Pulse 记录器会根据 Laravel 分发的框架事件自动捕获条目。然而，[服务器记录器](#servers-recorder)和一些第三方卡片必须定期轮询信息。要使用这些卡片，你必须在所有单独的应用服务器上运行 `pulse:check` 守护进程：

```shell
php artisan pulse:check
```

> [!NOTE]
> 为了让 `pulse:check` 进程在后台持久运行，你应该使用 Supervisor 等进程监控工具来确保该命令不会停止运行。

由于 `pulse:check` 命令是一个常驻进程，如果不重启它，它就无法感知到代码库的变更。你应该在应用的部署过程中通过调用 `pulse:restart` 命令来优雅地重启该命令：

```shell
php artisan pulse:restart
```

> [!NOTE]
> Pulse 使用[缓存](/php/docs/13.x/cache)来存储重启信号，因此在使用此功能之前，你应确保已为应用正确配置了缓存驱动。

<a id="recorders" name="recorders"></a>
### 记录器

记录器负责从你的应用中捕获条目，以便记录到 Pulse 数据库中。记录器在 [Pulse 配置文件](#configuration)的 `recorders` 部分进行注册和配置。

<a id="cache-interactions-recorder" name="cache-interactions-recorder"></a>
#### Cache Interactions

`CacheInteractions` 记录器捕获应用中发生的[缓存](/php/docs/13.x/cache)命中与未命中信息，以显示在 [Cache](#cache-card) 卡片上。

你可以选择调整[采样率](#sampling)和要忽略的键模式。

你还可以配置键分组，以便将相似的键归为单个条目。例如，你可能希望从缓存相同类型信息的键中移除唯一 ID。分组是使用正则表达式对键的局部进行“查找和替换”来配置的。配置文件中包含了一个示例：

```php
Recorders\CacheInteractions::class => [
    // ...
    'groups' => [
        // '/:\d+/' => ':*',
    ],
],
```

将使用第一个匹配的模式。如果没有任何模式匹配，则该键将按原样捕获。

<a id="exceptions-recorder" name="exceptions-recorder"></a>
#### Exceptions

`Exceptions` 记录器捕获应用中发生的可报告异常信息，以显示在 [Exceptions](#exceptions-card) 卡片上。

你可以选择调整[采样率](#sampling)和要忽略的异常模式。你还可以配置是否捕获异常的来源位置。捕获到的位置将显示在 Pulse 仪表盘上，有助于追踪异常源头；不过，如果同一异常在多个位置发生，则每个唯一位置都会单独出现一次。

<a id="queues-recorder" name="queues-recorder"></a>
#### Queues

`Queues` 记录器捕获应用的队列信息，以显示在 [Queues](#queues-card) 卡片上。

你可以选择调整[采样率](#sampling)和要忽略的任务模式。

<a id="slow-jobs-recorder" name="slow-jobs-recorder"></a>
#### Slow Jobs

`SlowJobs` 记录器捕获应用中发生的慢任务信息，以显示在 [Slow Jobs](#slow-jobs-recorder) 卡片上。

你可以选择调整慢任务阈值、[采样率](#sampling)和要忽略的任务模式。

你可能有一些预期比其他任务耗时更长的任务。在这些情况下，你可以按任务配置不同的阈值：

```php
Recorders\SlowJobs::class => [
    // ...
    'threshold' => [
        '#^App\\Jobs\\GenerateYearlyReports$#' => 5000,
        'default' => env('PULSE_SLOW_JOBS_THRESHOLD', 1000),
    ],
],
```

如果没有任何正则表达式模式匹配该任务的类名，则会使用 `'default'` 值。

<a id="slow-outgoing-requests-recorder" name="slow-outgoing-requests-recorder"></a>
#### Slow Outgoing Requests

`SlowOutgoingRequests` 记录器捕获使用 Laravel 的 [HTTP 客户端](/php/docs/13.x/http-client)发起的、超过配置阈值的传出 HTTP 请求信息，以显示在 [Slow Outgoing Requests](#slow-outgoing-requests-card) 卡片上。

你可以选择调整慢传出请求阈值、[采样率](#sampling)和要忽略的 URL 模式。

你可能有一些预期比其他请求耗时更长的传出请求。在这些情况下，你可以按请求配置不同的阈值：

```php
Recorders\SlowOutgoingRequests::class => [
    // ...
    'threshold' => [
        '#backup.zip$#' => 5000,
        'default' => env('PULSE_SLOW_OUTGOING_REQUESTS_THRESHOLD', 1000),
    ],
],
```

如果没有任何正则表达式模式匹配请求的 URL，则会使用 `'default'` 值。

你还可以配置 URL 分组，以便将相似的 URL 归为单个条目。例如，你可能希望从 URL 路径中移除唯一 ID，或仅按域名分组。分组是使用正则表达式对 URL 的局部进行“查找和替换”来配置的。配置文件中包含了一些示例：

```php
Recorders\SlowOutgoingRequests::class => [
    // ...
    'groups' => [
        // '#^https://api\.github\.com/repos/.*$#' => 'api.github.com/repos/*',
        // '#^https?://([^/]*).*$#' => '\1',
        // '#/\d+#' => '/*',
    ],
],
```

将使用第一个匹配的模式。如果没有任何模式匹配，则该 URL 将按原样捕获。
<a id="slow-queries-recorder" name="slow-queries-recorder"></a>
#### 慢查询

`SlowQueries` 记录器会捕获应用中超过配置阈值的任何数据库查询，以便在 [慢查询](#slow-queries-card) 卡片中显示。

你可以按需调整慢查询阈值、[采样率](#sampling) 以及忽略的查询模式。还可以配置是否捕获查询位置。捕获的位置信息将显示在 Pulse 仪表盘上，有助于追踪查询的来源；不过，如果同一条查询在多个位置执行，那么每个不同的位置都会分别显示一次。

你可能有一些预期耗时比其他查询更长的查询。在这种情况下，你可以按查询配置阈值：

```php
Recorders\SlowQueries::class => [
    // ...
    'threshold' => [
        '#^insert into `yearly_reports`#' => 5000,
        'default' => env('PULSE_SLOW_QUERIES_THRESHOLD', 1000),
    ],
],
```

如果没有正则表达式模式匹配该查询的 SQL，则会使用 `'default'` 值。

<a id="slow-requests-recorder" name="slow-requests-recorder"></a>
#### 慢请求

`Requests` 记录器会捕获发送至应用的请求信息，以便在 [慢请求](#slow-requests-card) 和 [应用使用情况](#application-usage-card) 卡片中显示。

你可以按需调整慢路由阈值、[采样率](#sampling) 以及忽略的路径。

你可能有一些预期耗时比其他请求更长的请求。在这种情况下，你可以按请求配置阈值：

```php
Recorders\SlowRequests::class => [
    // ...
    'threshold' => [
        '#^/admin/#' => 5000,
        'default' => env('PULSE_SLOW_REQUESTS_THRESHOLD', 1000),
    ],
],
```

如果没有正则表达式模式匹配该请求的 URL，则会使用 `'default'` 值。

<a id="servers-recorder" name="servers-recorder"></a>
#### 服务器

`Servers` 记录器会捕获运行你应用的服务器的 CPU、内存和存储使用情况，以便在 [服务器](#servers-card) 卡片中显示。此记录器要求在每台你希望监控的服务器上运行 [pulse:check 命令](#capturing-entries)。

每台上报数据的服务器都必须拥有唯一的名称。默认情况下，Pulse 将使用 PHP 的 `gethostname` 函数返回的值。如果你希望自定义此名称，可以设置 `PULSE_SERVER_NAME` 环境变量：

```env
PULSE_SERVER_NAME=load-balancer
```

Pulse 配置文件还允许你自定义要监控的目录。

<a id="user-jobs-recorder" name="user-jobs-recorder"></a>
#### 用户任务

`UserJobs` 记录器会捕获在应用中分发任务的用户信息，以便在 [应用使用情况](#application-usage-card) 卡片中显示。

你可以按需调整 [采样率](#sampling) 以及忽略的任务模式。

<a id="user-requests-recorder" name="user-requests-recorder"></a>
#### 用户请求

`UserRequests` 记录器会捕获向应用发起请求的用户信息，以便在 [应用使用情况](#application-usage-card) 卡片中显示。

你可以按需调整 [采样率](#sampling) 以及忽略的 URL 模式。

<a id="filtering" name="filtering"></a>
### 过滤

如前所述，许多 [记录器](#recorders) 都支持通过配置根据传入条目的值（例如请求的 URL）来“忽略”条目。但有时根据其他因素（例如当前已认证的用户）来过滤记录也很有用。要过滤这些记录，你可以向 Pulse 的 `filter` 方法传入一个闭包。通常，`filter` 方法应在应用的 `AppServiceProvider` 的 `boot` 方法中调用：

```php
use Illuminate\Support\Facades\Auth;
use Laravel\Pulse\Entry;
use Laravel\Pulse\Facades\Pulse;
use Laravel\Pulse\Value;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Pulse::filter(function (Entry|Value $entry) {
        return Auth::user()->isNotAdmin();
    });

    // ...
}
```

<a id="performance" name="performance"></a>
## 性能

Pulse 的设计初衷是无需任何额外基础设施即可直接集成到现有应用中。不过，对于高流量应用，有几种方法可以消除 Pulse 对应用性能可能产生的任何影响。

<a id="using-a-different-database" name="using-a-different-database"></a>
### 使用不同的数据库

对于高流量应用，你可能更希望为 Pulse 使用专用的数据库连接，以避免影响应用主数据库。

你可以通过设置 `PULSE_DB_CONNECTION` 环境变量来自定义 Pulse 使用的 [数据库连接](/php/docs/13.x/database#configuration)。

```env
PULSE_DB_CONNECTION=pulse
```

<a id="ingest" name="ingest"></a>
### Redis 摄取

> [!WARNING]
> Redis 摄取需要 Redis 6.2 及以上版本，并将 `phpredis` 或 `predis` 配置为应用的 Redis 客户端驱动。

默认情况下，Pulse 会在将 HTTP 响应发送给客户端或处理完任务后，直接将条目存储到 [已配置的数据库连接](#using-a-different-database)；不过，你也可以改用 Pulse 的 Redis 摄取驱动将条目发送到 Redis 流中。这可以通过配置 `PULSE_INGEST_DRIVER` 环境变量来启用：

```ini
PULSE_INGEST_DRIVER=redis
```

Pulse 默认会使用你的默认 [Redis 连接](/php/docs/13.x/redis#configuration)，但你可以通过 `PULSE_REDIS_CONNECTION` 环境变量进行自定义：

```ini
PULSE_REDIS_CONNECTION=pulse
```

> [!WARNING]
> 使用 Redis 摄取驱动时，如果同时使用基于 Redis 的队列，你的 Pulse 实例应始终使用与 Redis 队列不同的 Redis 连接。

使用 Redis 摄取时，你需要运行 `pulse:work` 命令来监控数据流，并将条目从 Redis 迁移到 Pulse 的数据库表中。

```shell
php artisan pulse:work
```

> [!NOTE]
> 为了让 `pulse:work` 进程在后台永久运行，你应该使用 Supervisor 等进程监控工具来确保 Pulse 工作进程不会停止运行。

由于 `pulse:work` 命令是一个常驻进程，若不重启它就无法感知代码库的变更。你应在应用的部署流程中调用 `pulse:restart` 命令来优雅地重启该命令：

```shell
php artisan pulse:restart
```

> [!NOTE]
> Pulse 使用 [缓存](/php/docs/13.x/cache) 来存储重启信号，因此在使用此功能之前，你应确认应用已正确配置了缓存驱动。

<a id="sampling" name="sampling"></a>
### 采样

默认情况下，Pulse 会捕获应用中发生的每一个相关事件。对于高流量应用而言，这可能导致需要在仪表盘中聚合数百万行数据库记录，尤其是在较长的时间跨度下。

你可以选择对某些 Pulse 数据记录器启用“采样”。例如，将 [用户请求](#user-requests-recorder) 记录器的采样率设置为 `0.1`，意味着你仅记录发送到应用的约 10% 的请求。在仪表盘中，这些数值会被按比例放大，并加上 `~` 前缀以表示它们是近似值。

通常情况下，特定指标的条目越多，你就可以在不损失过多准确性的前提下安全地将采样率设置得越低。

<a id="trimming" name="trimming"></a>
### 数据修剪

当存储的条目超出仪表盘的时间窗口时，Pulse 会自动对其进行修剪。修剪操作会在摄取数据时通过概率抽奖机制触发，你可以在 Pulse 的 [配置文件](#configuration) 中对此进行自定义。

<a id="pulse-exceptions" name="pulse-exceptions"></a>
### 处理 Pulse 异常

如果在捕获 Pulse 数据时发生异常（例如无法连接到存储数据库），Pulse 会静默失败，以避免影响你的应用。

如果你希望自定义这些异常的处理方式，可以向 `handleExceptionsUsing` 方法传入一个闭包：

```php
use Laravel\Pulse\Facades\Pulse;
use Illuminate\Support\Facades\Log;

Pulse::handleExceptionsUsing(function ($e) {
    Log::debug('An exception happened in Pulse', [
        'message' => $e->getMessage(),
        'stack' => $e->getTraceAsString(),
    ]);
});
```

<a id="custom-cards" name="custom-cards"></a>
## 自定义卡片

Pulse 允许你构建自定义卡片，以展示与你应用特定需求相关的数据。Pulse 使用了 [Livewire](https://livewire.laravel.com)，因此在构建你的第一个自定义卡片之前，你可能希望先 [查阅其文档](https://livewire.laravel.com/docs)。

<a id="custom-card-components" name="custom-card-components"></a>
### 卡片组件

在 Laravel Pulse 中创建自定义卡片，首先要继承基础的 `Card` Livewire 组件并定义对应的视图：

```php
namespace App\Livewire\Pulse;

use Laravel\Pulse\Livewire\Card;
use Livewire\Attributes\Lazy;

#[Lazy]
class TopSellers extends Card
{
    public function render()
    {
        return view('livewire.pulse.top-sellers');
    }
}
```

当使用 Livewire 的 [延迟加载](https://livewire.laravel.com/docs/lazy) 功能时，`Card` 组件会自动提供一个占位符，该占位符会遵循传递给组件的 `cols` 和 `rows` 属性。

在编写 Pulse 卡片对应的视图时，你可以利用 Pulse 的 Blade 组件来保持一致的外观和交互体验：

```blade
<x-pulse::card :cols="$cols" :rows="$rows" :class="$class" wire:poll.5s="">
    <x-pulse::card-header name="Top Sellers">
        <x-slot:icon>
            ...
        </x-slot:icon>
    </x-pulse::card-header>

    <x-pulse::scroll :expand="$expand">
        ...
    </x-pulse::scroll>
</x-pulse::card>
```

`$cols`、`$rows`、`$class` 和 `$expand` 变量应传递给各自的 Blade 组件，以便在仪表盘视图中自定义卡片布局。你可能还希望在视图中添加 `wire:poll.5s=""` 属性，使卡片能够自动更新。

定义好 Livewire 组件和模板后，就可以将该卡片包含到你的 [仪表盘视图](#dashboard-customization) 中：

```blade
<x-pulse>
    ...

    <livewire:pulse.top-sellers cols="4" />
</x-pulse>
```

> [!NOTE]
> 如果你的卡片包含在扩展包中，则需要使用 `Livewire::component` 方法向 Livewire 注册该组件。

<a id="custom-card-styling" name="custom-card-styling"></a>
### 样式

如果你的卡片除了 Pulse 自带的样式类和组件之外还需要额外样式，有几种方式可以为卡片引入自定义 CSS。

<a id="custom-card-styling-vite" name="custom-card-styling-vite"></a>
#### Laravel Vite 集成

如果你的自定义卡片位于应用代码库中，并且你正在使用 Laravel 的 [Vite 集成](/php/docs/13.x/vite)，则可以更新 `vite.config.js` 文件，为你的卡片添加一个专用的 CSS 入口文件：

```js
laravel({
    input: [
        'resources/css/pulse/top-sellers.css',
        // ...
    ],
}),
```

然后，你可以在 [仪表盘视图](#dashboard-customization) 中使用 `@vite` Blade 指令，为你的卡片指定 CSS 入口文件：

```blade
<x-pulse>
    @vite('resources/css/pulse/top-sellers.css')

    ...
</x-pulse>
```

<a id="custom-card-styling-css" name="custom-card-styling-css"></a>
#### CSS 文件

对于其他使用场景（包括包含在扩展包中的 Pulse 卡片），你可以在 Livewire 组件上定义一个 `css` 方法并返回 CSS 文件的路径，从而指示 Pulse 加载额外的样式表：

```php
class TopSellers extends Card
{
    // ...

    protected function css()
    {
        return __DIR__.'/../../dist/top-sellers.css';
    }
}
```

当此卡片被包含在仪表盘中时，Pulse 会自动将该文件的内容放入 `<style>` 标签中，因此无需将其发布到 `public` 目录。

<a id="custom-card-styling-tailwind" name="custom-card-styling-tailwind"></a>
#### Tailwind CSS

使用 Tailwind CSS 时，你应该创建一个专用的 CSS 入口文件。下面的示例排除了 Pulse 已包含的 Tailwind [Preflight](https://tailwindcss.com/docs/preflight) 基础样式，并使用 CSS 选择器限定 Tailwind 的作用域，以避免与 Pulse 的 Tailwind 类名发生冲突：

```css
@import "tailwindcss/theme.css";

@custom-variant dark (&:where(.dark, .dark *));
@source "./../../views/livewire/pulse/top-sellers.blade.php";

@theme {
  /* ... */
}

#top-sellers {
  @import "tailwindcss/utilities.css" source(none);
}
```

你还需要在卡片的视图中添加一个与入口文件中 CSS 选择器相匹配的 `id` 或 `class` 属性：

```blade
<x-pulse::card id="top-sellers" :cols="$cols" :rows="$rows" class="$class">
    ...
</x-pulse::card>
```

<a id="custom-card-data" name="custom-card-data"></a>
### 数据捕获与聚合

自定义卡片可以从任何地方获取并展示数据；不过，你可能希望利用 Pulse 强大而高效的数据记录与聚合系统。

<a id="custom-card-data-capture" name="custom-card-data-capture"></a>
#### 捕获条目

Pulse 允许你使用 `Pulse::record` 方法记录“条目”：

```php
use Laravel\Pulse\Facades\Pulse;

Pulse::record('user_sale', $user->id, $sale->amount)
    ->sum()
    ->count();
```

传给 `record` 方法的第一个参数是要记录的条目的 `type`，第二个参数是决定聚合数据如何分组的 `key`。对于大多数聚合方法，你还需要指定要聚合的 `value`。在上面的示例中，被聚合的值是 `$sale->amount`。随后你可以调用一个或多个聚合方法（例如 `sum`），以便 Pulse 将预聚合的值捕获到“桶”中，从而在之后高效地检索。

可用的聚合方法包括：

* `avg`
* `count`
* `max`
* `min`
* `sum`

> [!NOTE]
> 构建捕获当前已认证用户 ID 的卡片扩展包时，你应该使用 `Pulse::resolveAuthenticatedUserId()` 方法，该方法会遵循应用对 [用户解析器](#dashboard-resolving-users) 所做的任何自定义配置。

<a id="custom-card-data-retrieval" name="custom-card-data-retrieval"></a>
#### 检索聚合数据

继承 Pulse 的 `Card` Livewire 组件时，你可以使用 `aggregate` 方法来检索仪表盘当前所查看时间段内的聚合数据：

```php
class TopSellers extends Card
{
    public function render()
    {
        return view('livewire.pulse.top-sellers', [
            'topSellers' => $this->aggregate('user_sale', ['sum', 'count'])
        ]);
    }
}
```

`aggregate` 方法返回一个由 PHP `stdClass` 对象组成的集合。每个对象都包含之前捕获的 `key` 属性，以及对应每个所请求聚合指标的键：

```blade
@foreach ($topSellers as $seller)
    {{ $seller->key }}
    {{ $seller->sum }}
    {{ $seller->count }}
@endforeach
```

Pulse 主要会从预聚合的桶中检索数据；因此，指定的聚合指标必须预先通过 `Pulse::record` 方法进行捕获。最旧的桶通常会有一部分落在该时间段之外，因此 Pulse 会聚合最旧的条目来填补这一缺口，从而给出整个时间段的精确值，而无需在每次轮询请求时对整个时间段重新进行聚合。

你还可以使用 `aggregateTotal` 方法来检索指定类型的总计值。例如，下面的方法将检索所有用户销售额的总和，而不是按用户分组。

```php
$total = $this->aggregateTotal('user_sale', 'sum');
```

<a id="custom-card-displaying-users" name="custom-card-displaying-users"></a>
#### 显示用户

当处理将用户 ID 记录为键的聚合数据时，你可以使用 `Pulse::resolveUsers` 方法将这些键解析为用户记录：

```php
$aggregates = $this->aggregate('user_sale', ['sum', 'count']);

$users = Pulse::resolveUsers($aggregates->pluck('key'));

return view('livewire.pulse.top-sellers', [
    'sellers' => $aggregates->map(fn ($aggregate) => (object) [
        'user' => $users->find($aggregate->key),
        'sum' => $aggregate->sum,
        'count' => $aggregate->count,
    ])
]);
```

`find` 方法返回一个包含 `name`、`extra` 和 `avatar` 键的对象，你可以按需直接将其传递给 `<x-pulse::user-card>` Blade 组件：

```blade
<x-pulse::user-card :user="{{ $seller->user }}" :stats="{{ $seller->sum }}" />
```

<a id="custom-recorders" name="custom-recorders"></a>
#### 自定义记录器

扩展包作者可能希望提供记录器类，以允许用户配置数据的捕获方式。

记录器在应用 `config/pulse.php` 配置文件的 `recorders` 部分进行注册：

```php
[
    // ...
    'recorders' => [
        Acme\Recorders\Deployments::class => [
            // ...
        ],

        // ...
    ],
]
```

记录器可以通过指定 `$listen` 属性来监听事件。Pulse 会自动注册这些监听器，并调用记录器的 `record` 方法：

```php
<?php

namespace Acme\Recorders;

use Acme\Events\Deployment;
use Illuminate\Support\Facades\Config;
use Laravel\Pulse\Facades\Pulse;

class Deployments
{
    /**
     * The events to listen for.
     *
     * @var array<int, class-string>
     */
    public array $listen = [
        Deployment::class,
    ];

    /**
     * Record the deployment.
     */
    public function record(Deployment $event): void
    {
        $config = Config::get('pulse.recorders.'.static::class);

        Pulse::record(
            // ...
        );
    }
}
```
