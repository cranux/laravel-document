# Laravel Horizon

- [简介](#introduction)
- [安装](#installation)
    - [配置](#configuration)
    - [仪表盘授权](#dashboard-authorization)
    - [最大任务尝试次数](#max-job-attempts)
    - [任务超时](#job-timeout)
    - [任务退避](#job-backoff)
    - [其他工作进程选项](#other-worker-options)
    - [静默任务](#silenced-jobs)
- [均衡策略](#balancing-strategies)
    - [自动均衡](#auto-balancing)
    - [简单均衡](#simple-balancing)
    - [不均衡](#no-balancing)
- [升级 Horizon](#upgrading-horizon)
- [运行 Horizon](#running-horizon)
    - [部署 Horizon](#deploying-horizon)
- [标签](#tags)
- [通知](#notifications)
- [指标](#metrics)
- [删除失败任务](#deleting-failed-jobs)
- [清空队列任务](#clearing-jobs-from-queues)

<a id="introduction" name="introduction"></a>
## 简介

> [!NOTE]
> 在深入学习 Laravel Horizon 之前，你应该先熟悉 Laravel 的基础[队列服务](/php/docs/13.x/queues)。Horizon 为 Laravel 队列增强了额外的功能；如果你还不熟悉 Laravel 提供的基础队列特性，这些功能可能会让你感到困惑。

[Laravel Horizon](https://github.com/laravel/horizon) 为由 Laravel 驱动的 [Redis 队列](/php/docs/13.x/queues)提供了美观的仪表盘和代码驱动的配置。Horizon 让你可以轻松监控队列系统的关键指标，例如任务吞吐量、运行时间和任务失败情况。

使用 Horizon 时，你所有的队列工作进程配置都存储在一个简洁的配置文件中。通过在受版本控制的文件中定义应用的工作进程配置，你可以在部署应用时轻松地扩缩或修改应用的队列工作进程。

<img src="https://laravel.com/img/docs/horizon-example.png">

<a id="installation" name="installation"></a>
## 安装

> [!WARNING]
> Laravel Horizon 要求你使用 [Redis](https://redis.io) 来驱动队列。因此，你应确保在应用的 `config/queue.php` 配置文件中将队列连接设置为 `redis`。Horizon 目前不兼容 Redis Cluster。

你可以使用 Composer 包管理器将 Horizon 安装到项目中：

```shell
composer require laravel/horizon
```

安装 Horizon 后，使用 `horizon:install` Artisan 命令发布其资源文件：

```shell
php artisan horizon:install
```

<a id="configuration" name="configuration"></a>
### 配置

发布 Horizon 的资源文件后，其主配置文件将位于 `config/horizon.php`。该配置文件允许你为应用配置队列工作进程选项。每个配置选项都包含其用途说明，因此请务必仔细浏览此文件。

> [!WARNING]
> Horizon 在内部使用名为 `horizon` 的 Redis 连接。该 Redis 连接名称是保留的，不应分配给 `database.php` 配置文件中的其他 Redis 连接，也不应作为 `horizon.php` 配置文件中 `use` 选项的值。

<a id="content-security-policy-csp-nonce" name="content-security-policy-csp-nonce"></a>
#### 内容安全策略（CSP）Nonce

如果你想在 Horizon 视图使用的 script 和 style 标签上添加 [nonce 属性](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/nonce)，作为[内容安全策略](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP)的一部分，你可以使用 `Horizon::cspNonce` 方法来指定要使用的 nonce。该方法通常应在中间件中调用，以便为每个请求分配一个新的 nonce：

```php
use Closure;
use Illuminate\Http\Request;
use Laravel\Horizon\Horizon;
use Symfony\Component\HttpFoundation\Response;

public function handle(Request $request, Closure $next): Response
{
    Horizon::cspNonce('csp-nonce');

    return $next($request);
}
```

你可以将此中间件添加到应用的 `config/horizon.php` 配置文件中的 `middleware` 选项：

```php
'middleware' => [
    'web',
    App\Http\Middleware\AddHorizonCspNonce::class,
],
```

<a id="environments" name="environments"></a>
#### 环境配置

安装完成后，你首先应当熟悉的 Horizon 核心配置项是 `environments` 配置项。该配置项是一个包含应用运行环境的数组，并为每个环境定义了工作进程选项。默认情况下，该条目包含 `production` 和 `local` 环境。不过，你可以根据需要自由添加更多环境：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            'maxProcesses' => 10,
            'balanceMaxShift' => 1,
            'balanceCooldown' => 3,
        ],
    ],

    'local' => [
        'supervisor-1' => [
            'maxProcesses' => 3,
        ],
    ],
],
```

你还可以定义一个通配符环境（`*`），当找不到其他匹配的环境时将使用该配置：

```php
'environments' => [
    // ...

    '*' => [
        'supervisor-1' => [
            'maxProcesses' => 3,
        ],
    ],
],
```

当你启动 Horizon 时，它将使用应用当前运行环境对应的工作进程配置选项。通常，环境由 `APP_ENV` [环境变量](/php/docs/13.x/configuration#determining-the-current-environment)的值决定。例如，默认的 `local` Horizon 环境配置为启动 3 个工作进程，并自动均衡分配给每个队列的工作进程数量。默认的 `production` 环境配置为最多启动 10 个工作进程，并自动均衡分配给每个队列的工作进程数量。

> [!WARNING]
> 你应确保 `horizon` 配置文件中的 `environments` 部分包含你计划运行 Horizon 的每一个[环境](/php/docs/13.x/configuration#environment-configuration)条目。

<a id="supervisors" name="supervisors"></a>
#### 监控器（Supervisors）

正如你在 Horizon 默认配置文件中所看到的，每个环境可以包含一个或多个“监控器（supervisor）”。默认情况下，配置文件将该监控器命名为 `supervisor-1`；不过，你可以自由地为监控器命名。每个监控器本质上负责“监控”一组工作进程，并负责在队列之间均衡分配工作进程。

如果你想定义一组在特定环境中运行的新工作进程，可以向该环境添加额外的监控器。当你希望为应用使用的某个特定队列定义不同的均衡策略或工作进程数量时，可以选择这样做。

<a id="maintenance-mode" name="maintenance-mode"></a>
#### 维护模式

当你的应用处于[维护模式](/php/docs/13.x/configuration#maintenance-mode)时，Horizon 不会处理队列任务，除非在 Horizon 配置文件中将监控器的 `force` 选项定义为 `true`：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'force' => true,
        ],
    ],
],
```

<a id="default-values" name="default-values"></a>
#### 默认值

在 Horizon 的默认配置文件中，你会注意到一个 `defaults` 配置项。该配置项为应用的[监控器](#supervisors)指定默认值。监控器的默认配置值将合并到每个环境的监控器配置中，从而让你在定义监控器时避免不必要的重复。

<a id="dashboard-authorization" name="dashboard-authorization"></a>
### 仪表盘授权

可以通过 `/horizon` 路由访问 Horizon 仪表盘。默认情况下，你只能在 `local` 环境中访问此仪表盘。不过，在 `app/Providers/HorizonServiceProvider.php` 文件中有一个[授权 Gate](/php/docs/13.x/authorization#gates) 定义。该授权 Gate 控制着在**非本地**环境中对 Horizon 的访问。你可以根据需要自由修改此 Gate，以限制对 Horizon 的访问：

```php
/**
 * Register the Horizon gate.
 *
 * This gate determines who can access Horizon in non-local environments.
 */
protected function gate(): void
{
    Gate::define('viewHorizon', function (User $user) {
        return in_array($user->email, [
            'taylor@laravel.com',
        ]);
    });
}
```

<a id="alternative-authentication-strategies" name="alternative-authentication-strategies"></a>
#### 替代认证策略

请记住，Laravel 会自动将已认证的用户注入到 Gate 闭包中。如果你的应用通过其他方式（例如 IP 限制）提供 Horizon 安全保护，那么你的 Horizon 用户可能不需要“登录”。因此，你需要将上面代码中的 `function (User $user)` 闭包签名更改为 `function (User $user = null)`，以强制 Laravel 不要求进行身份认证。

<a id="max-job-attempts" name="max-job-attempts"></a>
### 最大任务尝试次数

> [!NOTE]
> 在调整这些选项之前，请确保你熟悉 Laravel 默认的[队列服务](/php/docs/13.x/queues#max-job-attempts-and-timeout)以及“attempts（尝试次数）”的概念。

你可以在监控器配置中定义任务可以消耗的最大尝试次数：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'tries' => 10,
        ],
    ],
],
```

> [!NOTE]
> 该选项类似于使用 Artisan 命令处理队列时的 `--tries` 选项。

在使用 `WithoutOverlapping` 或 `RateLimited` 等中间件时，调整 `tries` 选项至关重要，因为它们会消耗尝试次数。为此，请在监控器级别调整 `tries` 配置值，或者在任务类上定义 `$tries` 属性。

如果你没有设置 `tries` 选项，Horizon 默认只允许尝试 1 次，除非任务类定义了 `$tries`（其优先级高于 Horizon 配置）。

将 `tries` 或 `$tries` 设置为 0 将允许无限次尝试，这在尝试次数不确定时非常理想。为了防止无限失败，你可以通过在任务类上设置 `$maxExceptions` 属性来限制允许的异常次数。

<a id="job-timeout" name="job-timeout"></a>
### 任务超时

同样地，你可以在监控器级别设置 `timeout` 值，用于指定工作进程在被强制终止之前可以运行单个任务的秒数。一旦被终止，任务将根据你的队列配置进行重试或标记为失败：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'timeout' => 60,
        ],
    ],
],
```

> [!WARNING]
> 使用 `auto` 均衡策略时，在缩容期间，Horizon 会将正在执行中的工作进程视为“挂起”，并在超过 Horizon 超时时间后强制终止它们。请始终确保 Horizon 的超时时间大于任何任务级别的超时时间，否则任务可能会在执行中途被终止。此外，`timeout` 值应始终至少比 `config/queue.php` 配置文件中定义的 `retry_after` 值短几秒。否则，你的任务可能会被处理两次。

<a id="job-backoff" name="job-backoff"></a>
### 任务退避

你可以在监控器级别定义 `backoff` 值，以指定 Horizon 在重试遇到未处理异常的任务之前应等待多长时间：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'backoff' => 10,
        ],
    ],
],
```

你也可以通过为 `backoff` 值传入一个数组来配置“指数”退避。在这个例子中，第一次重试的延迟为 1 秒，第二次重试为 5 秒，第三次重试为 10 秒，如果还有剩余的尝试次数，之后每次重试的延迟均为 10 秒：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'backoff' => [1, 5, 10],
        ],
    ],
],
```

<a id="other-worker-options" name="other-worker-options"></a>
### 其他工作进程选项

除了 `tries`、`timeout` 和 `backoff` 之外，每个监控器还接受其他几个选项，用于控制其工作进程的行为以及何时自动重启。对于长时间运行的进程，定期重启工作进程是一个良好的实践，因为这有助于防止内存泄漏：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'memory' => 128,
            'maxJobs' => 1000,
            'maxTime' => 3600,
            'sleep' => 3,
            'rest' => 0,
            'nice' => 0,
        ],
    ],
],
```

<div class="content-list" markdown="1">

- `memory` 定义单个工作进程在重启前最多可消耗的内存量（以 MB 为单位）。默认值为 `128`。
- `maxJobs` 定义工作进程在重启前应处理的任务数量。值为 `0` 表示不应根据已处理的任务数量来重启工作进程。默认值为 `0`。
- `maxTime` 定义工作进程在重启前应运行的秒数。值为 `0` 表示不应根据运行时间来重启工作进程。默认值为 `0`。
- `sleep` 定义在没有可用任务时，工作进程在再次轮询队列获取新任务之前应等待的秒数。默认值为 `3`。
- `rest` 定义处理每个任务之间暂停的秒数。默认值为 `0`。
- `nice` 定义工作进程的“niceness”（调度优先级）。较高的值会赋予进程较低的优先级。默认值为 `0`。

</div>

<a id="silenced-jobs" name="silenced-jobs"></a>
### 静默任务

有时，你可能不想查看应用或第三方扩展包派发的某些任务。你可以将它们设为静默，而无需让这些任务占用“已完成任务（Completed Jobs）”列表中的空间。首先，将任务类名添加到应用的 `horizon` 配置文件中的 `silenced` 配置选项中：

```php
'silenced' => [
    App\Jobs\ProcessPodcast::class,
],
```

除了静默单个任务类之外，Horizon 还支持根据[标签](#tags)来静默任务。如果你想隐藏共享同一标签的多个任务，这会非常有用：

```php
'silenced_tags' => [
    'notifications'
],
```

或者，你希望静默的任务也可以实现 `Laravel\Horizon\Contracts\Silenced` 接口。如果任务实现了该接口，即使它未出现在 `silenced` 配置数组中，也会自动被静默：

```php
use Laravel\Horizon\Contracts\Silenced;

class ProcessPodcast implements ShouldQueue, Silenced
{
    use Queueable;

    // ...
}
```

<a id="balancing-strategies" name="balancing-strategies"></a>
## 均衡策略

每个监控器可以处理一个或多个队列，但与 Laravel 默认的队列系统不同，Horizon 允许你从三种工作进程均衡策略中进行选择：`auto`、`simple` 和 `false`。
<a id="auto-balancing" name="auto-balancing"></a>
### 自动负载均衡

`auto` 策略是默认策略，它会根据队列当前的工作负载来调整每个队列的工作进程数量。例如，如果您的 `notifications` 队列有 1,000 个待处理任务，而 `default` 队列为空，Horizon 将会为 `notifications` 队列分配更多的工作进程，直到该队列处理完毕。

在使用 `auto` 策略时，您还可以配置 `minProcesses` 和 `maxProcesses` 配置项：

<div class="content-list" markdown="1">

- `minProcesses` 定义每个队列的最小工作进程数量。此值必须大于或等于 1。
- `maxProcesses` 定义 Horizon 在所有队列中可扩容到的最大工作进程总数。此值通常应大于队列数量乘以 `minProcesses` 的值。为防止监管器派生任何进程，您可以将此值设置为 0。

</div>

例如，您可以配置 Horizon 为每个队列至少维持一个进程，并最多扩容至总共 10 个工作进程：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            'connection' => 'redis',
            'queue' => ['default', 'notifications'],
            'balance' => 'auto',
            'autoScalingStrategy' => 'time',
            'minProcesses' => 1,
            'maxProcesses' => 10,
            'balanceMaxShift' => 1,
            'balanceCooldown' => 3,
        ],
    ],
],
```

`autoScalingStrategy` 配置项决定了 Horizon 如何向队列分配更多工作进程。您可以在三种策略中进行选择：

<div class="content-list" markdown="1">

- `time` 策略将根据清空队列所需的预计总时间来分配工作进程。
- `size` 策略将根据队列中的任务总数来分配工作进程。
- `log` 策略将根据队列中任务数量的对数值来分配工作进程。这可以防止任务数量显著庞大的队列获得不成比例的过多工作进程。

</div>

`balanceMaxShift` 和 `balanceCooldown` 配置值决定了 Horizon 扩容以满足工作进程需求的速度。在上面的示例中，每三秒钟最多创建或销毁一个新进程。您可以根据应用程序的需求自由调整这些值。

<a id="auto-queue-priorities" name="auto-queue-priorities"></a>
#### 队列优先级与自动负载均衡

使用 `auto` 负载均衡策略时，Horizon 不会在队列之间强制执行严格的优先级。监管器配置中的队列顺序不会影响工作进程的分配方式。相反，Horizon 会依赖所选的 `autoScalingStrategy`，根据队列负载动态分配工作进程。

例如，在以下配置中，尽管 `high` 队列位于列表首位，但它并不比 `default` 队列具有更高的优先级：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'queue' => ['high', 'default'],
            'minProcesses' => 1,
            'maxProcesses' => 10,
        ],
    ],
],
```

如果您需要在队列之间强制设定相对优先级，可以定义多个监管器并显式分配处理资源：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'queue' => ['default'],
            'minProcesses' => 1,
            'maxProcesses' => 10,
        ],
        'supervisor-2' => [
            // ...
            'queue' => ['images'],
            'minProcesses' => 1,
            'maxProcesses' => 1,
        ],
    ],
],
```

在此示例中，`default` `queue` 最多可扩展到 10 个进程，而 `images` 队列则限制为 1 个进程。这种配置可确保您的队列能够独立进行扩缩容。

> [!NOTE]
> 在分发资源密集型任务时，有时最好将其分配到一个具有受限 `maxProcesses` 值的专用队列中。否则，这些任务可能会消耗过多的 CPU 资源并导致系统过载。

<a id="simple-balancing" name="simple-balancing"></a>
### 简单负载均衡

`simple` 策略将工作进程均匀分配到指定的队列中。使用此策略时，Horizon 不会自动扩展工作进程的数量，而是使用固定数量的进程：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'queue' => ['default', 'notifications'],
            'balance' => 'simple',
            'processes' => 10,
        ],
    ],
],
```

在上面的示例中，Horizon 将为每个队列分配 5 个进程，将总共 10 个进程平均分配。

如果您希望单独控制分配给每个队列的工作进程数量，可以定义多个监管器：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'queue' => ['default'],
            'balance' => 'simple',
            'processes' => 10,
        ],
        'supervisor-notifications' => [
            // ...
            'queue' => ['notifications'],
            'balance' => 'simple',
            'processes' => 2,
        ],
    ],
],
```

使用此配置，Horizon 将为 `default` 队列分配 10 个进程，为 `notifications` 队列分配 2 个进程。

<a id="no-balancing" name="no-balancing"></a>
### 无负载均衡

当 `balance` 选项设置为 `false` 时，Horizon 会严格按照队列在列表中排列的顺序处理队列，这与 Laravel 默认的队列系统类似。但是，如果任务开始积压，它仍然会扩展工作进程的数量：

```php
'environments' => [
    'production' => [
        'supervisor-1' => [
            // ...
            'queue' => ['default', 'notifications'],
            'balance' => false,
            'minProcesses' => 1,
            'maxProcesses' => 10,
        ],
    ],
],
```

在上面的示例中，`default` 队列中的任务始终优先于 `notifications` 队列中的任务。例如，如果 `default` 中有 1,000 个任务，而 `notifications` 中只有 10 个任务，Horizon 将完全处理完所有 `default` 任务后，才会处理 `notifications` 中的任何任务。

您可以使用 `minProcesses` 和 `maxProcesses` 选项来控制 Horizon 扩展工作进程的能力：

<div class="content-list" markdown="1">

- `minProcesses` 定义最小工作进程总数。此值必须大于或等于 1。
- `maxProcesses` 定义 Horizon 可扩容到的最大工作进程总数。

</div>

<a id="upgrading-horizon" name="upgrading-horizon"></a>
## 升级 Horizon

升级到新的 Horizon 主版本时，务必仔细查阅[升级指南](https://github.com/laravel/horizon/blob/master/UPGRADE.md)。

<a id="running-horizon" name="running-horizon"></a>
## 运行 Horizon

在应用程序的 `config/horizon.php` 配置文件中配置好监管器和工作进程后，您可以使用 `horizon` Artisan 命令启动 Horizon。这一条命令将启动当前环境中所有已配置的工作进程：

```shell
php artisan horizon
```

您可以使用 `horizon:pause` 和 `horizon:continue` Artisan 命令暂停 Horizon 进程并指示其继续处理任务：

```shell
php artisan horizon:pause

php artisan horizon:continue
```

您还可以使用 `horizon:pause-supervisor` 和 `horizon:continue-supervisor` Artisan 命令暂停和继续特定的 Horizon [监管器](#supervisors)：

```shell
php artisan horizon:pause-supervisor supervisor-1

php artisan horizon:continue-supervisor supervisor-1
```

您可以使用 `horizon:status` Artisan 命令检查 Horizon 进程的当前状态：

```shell
php artisan horizon:status
```

您可以使用 `horizon:supervisor-status` Artisan 命令检查特定 Horizon [监管器](#supervisors)的当前状态：

```shell
php artisan horizon:supervisor-status supervisor-1
```

您可以使用 `horizon:terminate` Artisan 命令优雅地终止 Horizon 进程。当前正在处理的任何任务都会执行完成，然后 Horizon 才会停止运行：

```shell
php artisan horizon:terminate
```

<a id="automatically-restarting-horizon" name="automatically-restarting-horizon"></a>
#### 自动重启 Horizon

在本地开发期间，您可以运行 `horizon:listen` 命令。使用 `horizon:listen` 命令时，当您希望重新加载更新后的代码时，无需手动重启 Horizon。在使用此功能之前，应确保本地开发环境中已安装 [Node](https://nodejs.org)。此外，还应在项目中安装 [Chokidar](https://github.com/paulmillr/chokidar) 文件监听库：

```shell
npm install --save-dev chokidar
```

安装 Chokidar 后，您可以使用 `horizon:listen` 命令启动 Horizon：

```shell
php artisan horizon:listen
```

在 Docker 或 Vagrant 中运行时，应使用 `--poll` 选项：

```shell
php artisan horizon:listen --poll
```

您可以使用应用程序 `config/horizon.php` 配置文件中的 `watch` 配置项来配置应该监听的目录和文件：

```php
'watch' => [
    'app',
    'bootstrap',
    'config',
    'database',
    'public/**/*.php',
    'resources/**/*.php',
    'routes',
    'composer.lock',
    '.env',
],
```

<a id="deploying-horizon" name="deploying-horizon"></a>
### 部署 Horizon

当您准备将 Horizon 部署到应用程序的实际服务器时，应配置一个进程监控器来监控 `php artisan horizon` 命令，并在其意外退出时重新启动它。别担心，我们将在下面讨论如何安装进程监控器。

在应用程序的部署过程中，您应指示 Horizon 进程终止，以便进程监控器将其重启并加载您的代码更改：

```shell
php artisan horizon:terminate
```

<a id="installing-supervisor" name="installing-supervisor"></a>
#### 安装 Supervisor

Supervisor 是 Linux 操作系统的进程监控器，如果您的 `horizon` 进程停止运行，它会自动重新启动该进程。要在 Ubuntu 上安装 Supervisor，可以使用以下命令。如果您使用的不是 Ubuntu，通常可以使用操作系统的包管理器来安装 Supervisor：

```shell
sudo apt-get install supervisor
```

> [!NOTE]
> 如果觉得自行配置 Supervisor 过于繁琐，可以考虑使用 [Laravel Cloud](https://cloud.laravel.com)，它可以管理您的 Laravel 应用程序的后台进程。

<a id="supervisor-configuration" name="supervisor-configuration"></a>
#### Supervisor 配置

Supervisor 配置文件通常存储在服务器的 `/etc/supervisor/conf.d` 目录中。在该目录中，您可以创建任意数量的配置文件，以指示 Supervisor 如何监控您的进程。例如，让我们创建一个用于启动并监控 `horizon` 进程的 `horizon.conf` 文件：

```ini
[program:horizon]
process_name=%(program_name)s
command=php /home/forge/example.com/artisan horizon
autostart=true
autorestart=true
user=forge
redirect_stderr=true
stdout_logfile=/home/forge/example.com/horizon.log
stopwaitsecs=3600
```

在定义 Supervisor 配置时，应确保 `stopwaitsecs` 的值大于运行时间最长的任务所消耗的秒数。否则，Supervisor 可能会在任务处理完成之前将其强行终止。

> [!NOTE]
> 虽然上述示例适用于基于 Ubuntu 的服务器，但其他服务器操作系统所要求的 Supervisor 配置文件位置和文件扩展名可能会有所不同。请查阅您的服务器文档以获取更多信息。

<a id="starting-supervisor" name="starting-supervisor"></a>
#### 启动 Supervisor

创建配置文件后，您可以使用以下命令更新 Supervisor 配置并启动受监控的进程：

```shell
sudo supervisorctl reread

sudo supervisorctl update

sudo supervisorctl start horizon
```

> [!NOTE]
> 有关运行 Supervisor 的更多信息，请参阅 [Supervisor 文档](http://supervisord.org/index.html)。

<a id="tags" name="tags"></a>
## 标签

Horizon 允许您为任务分配“标签”，包括邮件类（Mailables）、广播事件、通知以及队列事件监听器。事实上，Horizon 会根据任务所关联的 Eloquent 模型，智能且自动地为大多数任务添加标签。例如，请看下面的任务：

```php
<?php

namespace App\Jobs;

use App\Models\Video;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class RenderVideo implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new job instance.
     */
    public function __construct(
        public Video $video,
    ) {}

    /**
     * Execute the job.
     */
    public function handle(): void
    {
        // ...
    }
}
```

如果此任务在入队时携带了一个 `id` 属性为 `1` 的 `App\Models\Video` 实例，它将自动获得标签 `App\Models\Video:1`。这是因为 Horizon 会搜索任务的属性以查找任何 Eloquent 模型。如果找到 Eloquent 模型，Horizon 将使用模型的类名和主键智能地为任务打上标签：

```php
use App\Jobs\RenderVideo;
use App\Models\Video;

$video = Video::find(1);

RenderVideo::dispatch($video);
```

<a id="manually-tagging-jobs" name="manually-tagging-jobs"></a>
#### 手动为任务添加标签

如果您希望为某个可入队对象手动定义标签，可以在该类中定义一个 `tags` 方法：

```php
class RenderVideo implements ShouldQueue
{
    /**
     * Get the tags that should be assigned to the job.
     *
     * @return array<int, string>
     */
    public function tags(): array
    {
        return ['render', 'video:'.$this->video->id];
    }
}
```

<a id="manually-tagging-event-listeners" name="manually-tagging-event-listeners"></a>
#### 手动为事件监听器添加标签

在获取队列事件监听器的标签时，Horizon 会自动将事件实例传递给 `tags` 方法，从而允许您将事件数据添加到标签中：

```php
class SendRenderNotifications implements ShouldQueue
{
    /**
     * Get the tags that should be assigned to the listener.
     *
     * @return array<int, string>
     */
    public function tags(VideoRendered $event): array
    {
        return ['video:'.$event->video->id];
    }
}
```

<a id="notifications" name="notifications"></a>
## 通知

> [!NOTE]
> 在配置 Horizon 发送 Slack 或 SMS 通知时，您应查阅[相关通知频道的前置条件](/php/docs/13.x/notifications)。

如果您希望在某个队列的等待时间过长时收到通知，可以使用 `Horizon::routeMailNotificationsTo`、`Horizon::routeSlackNotificationsTo` 和 `Horizon::routeSmsNotificationsTo` 方法。您可以在应用程序 `App\Providers\HorizonServiceProvider` 的 `boot` 方法中调用这些方法：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    parent::boot();

    Horizon::routeSmsNotificationsTo('15556667777');
    Horizon::routeMailNotificationsTo('example@example.com');
    Horizon::routeSlackNotificationsTo('slack-webhook-url', '#channel');
}
```

<a id="configuring-notification-wait-time-thresholds" name="configuring-notification-wait-time-thresholds"></a>
#### 配置通知等待时间阈值

您可以在应用程序的 `config/horizon.php` 配置文件中配置多少秒被视为“长时间等待”。该文件中的 `waits` 配置项允许您控制每个连接 / 队列组合的长时间等待阈值。任何未定义的连接 / 队列组合都将默认采用 60 秒的长时间等待阈值：

```php
'waits' => [
    'redis:critical' => 30,
    'redis:default' => 60,
    'redis:batch' => 120,
],
```

将队列的阈值设置为 `0` 将禁用该队列的长时间等待通知。

<a id="metrics" name="metrics"></a>
## 指标

Horizon 包含一个指标仪表盘，提供有关任务和队列等待时间以及吞吐量的信息。为了填充此仪表盘的数据，您应在应用程序的 `routes/console.php` 文件中配置每五分钟运行一次 Horizon 的 `snapshot` Artisan 命令：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('horizon:snapshot')->everyFiveMinutes();
```

您可以使用应用程序 `config/horizon.php` 配置文件中的 `metrics.trim_snapshots` 选项，配置 Horizon 为其指标图表保留多少个快照。由于此选项限制的是快照数量而非保存时长，因此保留周期取决于 `horizon:snapshot` 命令的运行频率：

```php
'metrics' => [
    'trim_snapshots' => [
        'job' => 24,
        'queue' => 24,
    ],
],
```

如果您想删除所有指标数据，可以调用 `horizon:clear-metrics` Artisan 命令：

```shell
php artisan horizon:clear-metrics
```

<a id="deleting-failed-jobs" name="deleting-failed-jobs"></a>
## 删除失败的任务

如果您想删除某个失败的任务，可以使用 `horizon:forget` 命令。`horizon:forget` 命令接受失败任务的 ID 或 UUID 作为唯一参数：

```shell
php artisan horizon:forget 5
```

如果您想删除所有失败的任务，可以为 `horizon:forget` 命令提供 `--all` 选项：

```shell
php artisan horizon:forget --all
```

<a id="clearing-jobs-from-queues" name="clearing-jobs-from-queues"></a>
## 清空队列中的任务

如果您想从应用程序的默认队列中删除所有任务，可以使用 `horizon:clear` Artisan 命令：

```shell
php artisan horizon:clear
```

您可以提供 `queue` 选项来删除特定队列中的任务：

```shell
php artisan horizon:clear --queue=emails
```
