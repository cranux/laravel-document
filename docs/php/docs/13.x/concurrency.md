# 并发

- [简介](#introduction)
- [运行并发任务](#running-concurrent-tasks)
    - [命名结果](#named-results)
    - [任务超时](#task-timeouts)
- [延迟并发任务](#deferring-concurrent-tasks)

<a id="introduction" name="introduction"></a>
## 简介

有时你可能需要执行多个互不依赖的耗时任务。在许多情况下，通过并发执行这些任务可以实现显著的性能提升。Laravel 的 `Concurrency` 门面提供了一个简单、便捷的 API 来并发执行闭包。

<a id="how-it-works" name="how-it-works"></a>
#### 工作原理

Laravel 通过将给定的闭包序列化并分发到一个隐藏的 Artisan CLI 命令来实现并发，该命令会反序列化每个闭包并在各自的 PHP 进程中调用它。闭包调用完成后，返回的结果值会被序列化传回父进程。

`Concurrency` 门面支持三种驱动：`process`（默认）、`fork` 和 `sync`。

与默认的 `process` 驱动相比，`fork` 驱动提供了更高的性能，但它只能在 PHP 的 CLI 上下文中使用，因为 PHP 不支持在 Web 请求期间创建分支进程（fork）。在使用 `fork` 驱动之前，你需要安装 `spatie/fork` 扩展包：

```shell
composer require spatie/fork
```

`sync` 驱动主要用于测试期间，当你希望禁用所有并发并仅在父进程中按顺序执行给定的闭包时非常有用。

<a id="running-concurrent-tasks" name="running-concurrent-tasks"></a>
## 运行并发任务

要运行并发任务，你可以调用 `Concurrency` 门面的 `run` 方法。`run` 方法接受一个闭包数组，这些闭包将在子 PHP 进程中同时执行：

```php
use Illuminate\Support\Facades\Concurrency;
use Illuminate\Support\Facades\DB;

[$userCount, $orderCount] = Concurrency::run([
    fn () => DB::table('users')->count(),
    fn () => DB::table('orders')->count(),
]);
```

要使用特定的驱动，可以使用 `driver` 方法：

```php
$results = Concurrency::driver('fork')->run(...);
```

或者，要更改默认的并发驱动，你可以通过 `config:publish` Artisan 命令发布 `concurrency` 配置文件，并更新文件中的 `default` 选项：

```shell
php artisan config:publish concurrency
```

<a id="named-results" name="named-results"></a>
### 命名结果

如果你希望按名称而不是按位置访问并发任务的结果，可以提供一个闭包的关联数组。每个结果都将使用与其对应闭包相同的键返回：

```php
use Illuminate\Support\Facades\Concurrency;
use Illuminate\Support\Facades\DB;

$results = Concurrency::run([
    'users' => fn () => DB::table('users')->count(),
    'orders' => fn () => DB::table('orders')->count(),
]);

$userCount = $results['users'];
$orderCount = $results['orders'];
```

<a id="task-timeouts" name="task-timeouts"></a>
### 任务超时

使用 `process` 驱动（默认）时，你可以通过向 `run` 方法提供超时时间来指定并发任务在被终止前允许运行的最大秒数：

```php
use Illuminate\Support\Facades\Concurrency;
use Illuminate\Support\Facades\DB;

[$userCount, $orderCount] = Concurrency::run([
    fn () => DB::table('users')->count(),
    fn () => DB::table('orders')->count(),
], timeout: 30);
```

如果你更倾向于更具表达力的超时定义方式，也可以提供一个 `CarbonInterval` 实例：

```php
use Illuminate\Support\Facades\Concurrency;

use function Illuminate\Support\seconds;

Concurrency::run([...], timeout: seconds(30));
```

<a id="deferring-concurrent-tasks" name="deferring-concurrent-tasks"></a>
## 延迟并发任务

如果你想并发执行一组闭包，但对这些闭包返回的结果不感兴趣，可以考虑使用 `defer` 方法。当调用 `defer` 方法时，给定的闭包不会立即执行。相反，Laravel 会在向用户发送 HTTP 响应后并发执行这些闭包：

```php
use App\Services\Metrics;
use Illuminate\Support\Facades\Concurrency;

Concurrency::defer([
    fn () => Metrics::report('users'),
    fn () => Metrics::report('orders'),
]);
```
