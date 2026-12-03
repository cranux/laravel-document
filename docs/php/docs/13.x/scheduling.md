# 任务调度

- [简介](#introduction)
- [定义调度](#defining-schedules)
    - [调度 Artisan 命令](#scheduling-artisan-commands)
    - [调度队列任务](#scheduling-queued-jobs)
    - [调度 Shell 命令](#scheduling-shell-commands)
    - [调度频率选项](#schedule-frequency-options)
    - [时区](#timezones)
    - [避免任务重叠](#preventing-task-overlaps)
    - [在单台服务器上运行任务](#running-tasks-on-one-server)
    - [后台任务](#background-tasks)
    - [维护模式](#maintenance-mode)
    - [暂停调度任务](#pausing-scheduled-tasks)
    - [调度分组](#schedule-groups)
- [运行调度器](#running-the-scheduler)
    - [亚分钟级调度任务](#sub-minute-scheduled-tasks)
    - [在本地运行调度器](#running-the-scheduler-locally)
- [任务输出](#task-output)
- [任务钩子](#task-hooks)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

过去，你可能需要为服务器上每一个需要调度的任务编写一条 cron 配置条目。然而，这种方式很快就会变得非常繁琐，因为你的任务调度不再受版本控制管理，而且你必须通过 SSH 登录到服务器才能查看现有的 cron 条目或添加新条目。

Laravel 的命令调度器为管理服务器上的定时任务提供了一种全新的方式。调度器允许你在 Laravel 应用内部以流畅且富有表现力的方式定义命令调度。使用调度器时，服务器上只需要配置一条 cron 条目即可。你的任务调度通常定义在应用的 `routes/console.php` 文件中。

<a id="defining-schedules" name="defining-schedules"></a>
## 定义调度

你可以在应用的 `routes/console.php` 文件中定义所有的调度任务。首先，让我们看一个示例。在这个示例中，我们将调度一个闭包，使其在每天午夜被调用。在闭包内，我们将执行一条数据库查询来清空一张数据表：

```php
<?php

use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schedule;

Schedule::call(function () {
    DB::table('recent_users')->delete();
})->daily();
```

除了使用闭包进行调度外，你还可以调度[可调用对象](https://secure.php.net/manual/en/language.oop5.magic.php#object.invoke)。可调用对象是包含 `__invoke` 方法的简单 PHP 类：

```php
Schedule::call(new DeleteRecentUsers)->daily();
```

如果你更希望将 `routes/console.php` 文件仅用于定义命令，可以在应用的 `bootstrap/app.php` 文件中使用 `withSchedule` 方法来定义调度任务。该方法接收一个闭包，该闭包会接收一个调度器实例：

```php
use Illuminate\Console\Scheduling\Schedule;

->withSchedule(function (Schedule $schedule) {
    $schedule->call(new DeleteRecentUsers)->daily();
})
```

如果你想查看所有调度任务的概览以及它们下次计划运行的时间，可以使用 `schedule:list` Artisan 命令：

```shell
php artisan schedule:list
```

<a id="scheduling-artisan-commands" name="scheduling-artisan-commands"></a>
### 调度 Artisan 命令

除了调度闭包之外，你还可以调度 [Artisan 命令](/php/docs/13.x/artisan)和系统命令。例如，你可以使用 `command` 方法，通过命令名称或类名来调度 Artisan 命令。

当使用命令的类名来调度 Artisan 命令时，你可以传入一个数组，作为调用该命令时应提供的额外命令行参数：

```php
use App\Console\Commands\SendEmailsCommand;
use Illuminate\Support\Facades\Schedule;

Schedule::command('emails:send Taylor --force')->daily();

Schedule::command(SendEmailsCommand::class, ['Taylor', '--force'])->daily();
```

<a id="scheduling-artisan-closure-commands" name="scheduling-artisan-closure-commands"></a>
#### 调度 Artisan 闭包命令

如果你想调度通过闭包定义的 Artisan 命令，可以在命令定义之后链式调用与调度相关的方法：

```php
Artisan::command('delete:recent-users', function () {
    DB::table('recent_users')->delete();
})->purpose('Delete recent users')->daily();
```

如果你需要向闭包命令传递参数，可以将它们提供给 `schedule` 方法：

```php
Artisan::command('emails:send {user} {--force}', function ($user) {
    // ...
})->purpose('Send emails to the specified user')->schedule(['Taylor', '--force'])->daily();
```

<a id="scheduling-queued-jobs" name="scheduling-queued-jobs"></a>
### 调度队列任务

`job` 方法可用于调度[队列任务](/php/docs/13.x/queues)。该方法提供了一种便捷的方式来调度队列任务，无需再使用 `call` 方法定义闭包来将任务入队：

```php
use App\Jobs\Heartbeat;
use Illuminate\Support\Facades\Schedule;

Schedule::job(new Heartbeat)->everyFiveMinutes();
```

你还可以向 `job` 方法提供可选的第二个和第三个参数，用于指定将该任务入队时应使用的队列名称和队列连接：

```php
use App\Jobs\Heartbeat;
use Illuminate\Support\Facades\Schedule;

// Dispatch the job to the "heartbeats" queue on the "sqs" connection...
Schedule::job(new Heartbeat, 'heartbeats', 'sqs')->everyFiveMinutes();
```

<a id="scheduling-shell-commands" name="scheduling-shell-commands"></a>
### 调度 Shell 命令

`exec` 方法可用于向操作系统发送命令：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::exec('node /home/forge/script.js')->daily();
```

<a id="schedule-frequency-options" name="schedule-frequency-options"></a>
### 调度频率选项

我们已经看过几个如何配置任务按指定时间间隔运行的示例。不过，还有许多其他的任务调度频率可以分配给任务：

<div class="overflow-auto">

| 方法 | 描述 |
| ---------------------------------- | -------------------------------------------------------- |
| `->cron('* * * * *');`             | 按自定义 cron 计划运行任务。 |
| `->everySecond();`                 | 每秒运行一次任务。 |
| `->everyTwoSeconds();`             | 每两秒运行一次任务。 |
| `->everyFiveSeconds();`            | 每五秒运行一次任务。 |
| `->everyTenSeconds();`             | 每十秒运行一次任务。 |
| `->everyFifteenSeconds();`         | 每十五秒运行一次任务。 |
| `->everyTwentySeconds();`          | 每二十秒运行一次任务。 |
| `->everyThirtySeconds();`          | 每三十秒运行一次任务。 |
| `->everyMinute();`                 | 每分钟运行一次任务。 |
| `->everyTwoMinutes();`             | 每两分钟运行一次任务。 |
| `->everyThreeMinutes();`           | 每三分钟运行一次任务。 |
| `->everyFourMinutes();`            | 每四分钟运行一次任务。 |
| `->everyFiveMinutes();`            | 每五分钟运行一次任务。 |
| `->everyTenMinutes();`             | 每十分钟运行一次任务。 |
| `->everyFifteenMinutes();`         | 每十五分钟运行一次任务。 |
| `->everyThirtyMinutes();`          | 每三十分钟运行一次任务。 |
| `->hourly();`                      | 每小时运行一次任务。 |
| `->hourlyAt(17);`                  | 每小时的第 17 分钟运行一次任务。 |
| `->everyOddHour($minutes = 0);`    | 每奇数小时运行一次任务。 |
| `->everyTwoHours($minutes = 0);`   | 每两小时运行一次任务。 |
| `->everyThreeHours($minutes = 0);` | 每三小时运行一次任务。 |
| `->everyFourHours($minutes = 0);`  | 每四小时运行一次任务。 |
| `->everySixHours($minutes = 0);`   | 每六小时运行一次任务。 |
| `->daily();`                       | 每天午夜运行一次任务。 |
| `->dailyAt('13:00');`              | 每天 13:00 运行一次任务。 |
| `->twiceDaily(1, 13);`             | 每天 1:00 和 13:00 各运行一次任务。 |
| `->twiceDailyAt(1, 13, 15);`       | 每天 1:15 和 13:15 各运行一次任务。 |
| `->daysOfMonth([1, 10, 20]);`      | 在每月的指定日期运行任务。 |
| `->weekly();`                      | 每周日 00:00 运行一次任务。 |
| `->weeklyOn(1, '8:00');`           | 每周一 8:00 运行一次任务。 |
| `->monthly();`                     | 每月第一天 00:00 运行一次任务。 |
| `->monthlyOn(4, '15:00');`         | 每月 4 日 15:00 运行一次任务。 |
| `->twiceMonthly(1, 16, '13:00');`  | 每月 1 日和 16 日 13:00 各运行一次任务。 |
| `->lastDayOfMonth('15:00');`       | 每月最后一天 15:00 运行一次任务。 |
| `->quarterly();`                   | 每季度第一天 00:00 运行一次任务。 |
| `->quarterlyOn(4, '14:00');`       | 每季度第 4 天 14:00 运行一次任务。 |
| `->yearly();`                      | 每年第一天 00:00 运行一次任务。 |
| `->yearlyOn(6, 1, '17:00');`       | 每年 6 月 1 日 17:00 运行一次任务。 |
| `->timezone('America/New_York');`  | 为任务设置时区。 |

</div>

这些方法还可以与额外的约束条件结合使用，以创建更精细的调度计划，使其仅在一周中的特定几天运行。例如，你可以调度一个命令每周一运行：

```php
use Illuminate\Support\Facades\Schedule;

// Run once per week on Monday at 1 PM...
Schedule::call(function () {
    // ...
})->weekly()->mondays()->at('13:00');

// Run hourly from 8 AM to 5 PM on weekdays...
Schedule::command('foo')
    ->weekdays()
    ->hourly()
    ->timezone('America/Chicago')
    ->between('8:00', '17:00');
```

以下是其他调度约束方法的列表：

<div class="overflow-auto">

| 方法 | 描述 |
| ---------------------------------------- | ------------------------------------------------------ |
| `->weekdays();`                          | 限制任务仅在工作日运行。 |
| `->weekends();`                          | 限制任务仅在周末运行。 |
| `->sundays();`                           | 限制任务仅在周日运行。 |
| `->mondays();`                           | 限制任务仅在周一运行。 |
| `->tuesdays();`                          | 限制任务仅在周二运行。 |
| `->wednesdays();`                        | 限制任务仅在周三运行。 |
| `->thursdays();`                         | 限制任务仅在周四运行。 |
| `->fridays();`                           | 限制任务仅在周五运行。 |
| `->saturdays();`                         | 限制任务仅在周六运行。 |
| `->days(array\|mixed);`                  | 限制任务仅在指定日期运行。 |
| `->between($startTime, $endTime);`       | 限制任务在开始时间和结束时间之间运行。 |
| `->unlessBetween($startTime, $endTime);` | 限制任务不在开始时间和结束时间之间运行。 |
| `->when(Closure);`                       | 基于真值测试结果限制任务运行。 |
| `->environments($env);`                  | 限制任务仅在特定环境中运行。 |

</div>

<a id="day-constraints" name="day-constraints"></a>
#### 日期约束

`days` 方法可用于将任务的执行限制在一周中的特定几天。例如，你可以调度一个命令在周日和周三每小时运行一次：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('emails:send')
    ->hourly()
    ->days([0, 3]);
```

或者，在定义任务应该运行的日期时，你也可以使用 `Illuminate\Console\Scheduling\Schedule` 类中提供的常量：

```php
use Illuminate\Support\Facades;
use Illuminate\Console\Scheduling\Schedule;

Facades\Schedule::command('emails:send')
    ->hourly()
    ->days([Schedule::SUNDAY, Schedule::WEDNESDAY]);
```

<a id="between-time-constraints" name="between-time-constraints"></a>
#### 时间段约束

`between` 方法可用于根据一天中的时间段来限制任务的执行：

```php
Schedule::command('emails:send')
    ->hourly()
    ->between('7:00', '22:00');
```

同样地，`unlessBetween` 方法可用于在某段时间内排除任务的执行：

```php
Schedule::command('emails:send')
    ->hourly()
    ->unlessBetween('23:00', '4:00');
```

<a id="truth-test-constraints" name="truth-test-constraints"></a>
#### 真值测试约束

`when` 方法可用于根据给定真值测试的结果来限制任务的执行。换句话说，如果给定的闭包返回 `true`，只要没有其他约束条件阻止该任务运行，任务就会执行：

```php
Schedule::command('emails:send')->daily()->when(function () {
    return true;
});
```

`skip` 方法可以看作是 `when` 的反向操作。如果 `skip` 方法返回 `true`，调度任务将不会执行：

```php
Schedule::command('emails:send')->daily()->skip(function () {
    return true;
});
```

当链式使用多个 `when` 方法时，只有在所有 `when` 条件都返回 `true` 的情况下，调度命令才会执行。

<a id="environment-constraints" name="environment-constraints"></a>
#### 环境约束

`environments` 方法可用于仅在指定的环境（由 `APP_ENV` [环境变量](/php/docs/13.x/configuration#environment-configuration)定义）中执行任务：

```php
Schedule::command('emails:send')
    ->daily()
    ->environments(['staging', 'production']);
```

<a id="timezones" name="timezones"></a>
### 时区

使用 `timezone` 方法，你可以指定应按哪个时区来解释调度任务的时间：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('report:generate')
    ->timezone('America/New_York')
    ->at('2:00');
```

如果你需要反复为所有调度任务分配相同的时区，可以通过在应用的 `app` 配置文件中定义 `schedule_timezone` 选项，来指定所有调度任务默认使用的时区：

```php
'timezone' => 'UTC',

'schedule_timezone' => 'America/Chicago',
```

> [!WARNING]
> 请记住，某些时区会使用夏令时。当夏令时发生切换时，你的调度任务可能会运行两次，甚至根本不运行。因此，我们建议尽可能避免使用基于时区的调度。

<a id="preventing-task-overlaps" name="preventing-task-overlaps"></a>
### 避免任务重叠

默认情况下，即使任务的上一实例仍在运行，调度任务也会继续启动运行。为了避免这种情况，你可以使用 `withoutOverlapping` 方法：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('emails:send')->withoutOverlapping();
```

在此示例中，如果 `emails:send` [Artisan 命令](/php/docs/13.x/artisan)尚未在运行，它将每分钟运行一次。当某些任务的执行时间差异极大、导致你无法准确预测特定任务会耗时多久时，`withoutOverlapping` 方法尤其有用。

如果需要，你可以指定“防重叠”锁在多少分钟后过期。默认情况下，锁会在 24 小时后过期：

```php
Schedule::command('emails:send')->withoutOverlapping(10);
```

在底层，`withoutOverlapping` 方法会利用应用的[缓存](/php/docs/13.x/cache)来获取锁。如有必要，你可以使用 `schedule:clear-cache` Artisan 命令来清除这些缓存锁。通常只有在任务因意外的服务器问题而卡住时才需要这样做。
<a id="running-tasks-on-one-server" name="running-tasks-on-one-server"></a>
### 在单台服务器上运行任务

> [!WARNING]
> 要使用此功能，你的应用必须使用 `database`、`memcached`、`dynamodb` 或 `redis` 缓存驱动作为应用的默认缓存驱动。此外，所有服务器必须连接到同一个中央缓存服务器。

如果你的应用调度器运行在多台服务器上，你可以限制某个定时任务只在单台服务器上执行。例如，假设你有一个每周五晚上生成新报告的定时任务。如果任务调度器运行在三台工作进程服务器上，该定时任务就会在所有三台服务器上运行，并生成三次报告。这可不好！

要指定任务只在单台服务器上运行，请在定义定时任务时使用 `onOneServer` 方法。第一个获取到该任务的服务器会在任务上锁定一个原子锁，以防止其他服务器同时运行同一任务：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('report:generate')
    ->fridays()
    ->at('17:00')
    ->onOneServer();
```

要将 `onOneServer` 应用于所有定时任务，你可以在应用的 `AppServiceProvider` 的 `boot` 方法中调用 `alwaysOnOneServer` 方法：

```php
use Illuminate\Support\Facades\Schedule;

public function boot(): void
{
    Schedule::alwaysOnOneServer();
}
```

没有[名称](#naming-unique-jobs)的定时闭包会被排除在外，仍将继续在每台服务器上运行。

你可以使用 `useCache` 方法自定义调度器用于获取单服务器任务所需原子锁的缓存存储：

```php
Schedule::useCache('database');
```

<a id="naming-unique-jobs" name="naming-unique-jobs"></a>
#### 命名单服务器任务

有时你可能需要调度同一个任务以不同参数分发，同时仍然指示 Laravel 在单台服务器上运行该任务的每一种参数组合。为此，你可以通过 `name` 方法为每个调度定义分配一个唯一名称：

```php
Schedule::job(new CheckUptime('https://laravel.com'))
    ->name('check_uptime:laravel.com')
    ->everyFiveMinutes()
    ->onOneServer();

Schedule::job(new CheckUptime('https://vapor.laravel.com'))
    ->name('check_uptime:vapor.laravel.com')
    ->everyFiveMinutes()
    ->onOneServer();
```

同样，如果定时闭包旨在单台服务器上运行，则必须为其分配一个名称：

```php
Schedule::call(fn () => User::resetApiRequestCount())
    ->name('reset-api-request-count')
    ->daily()
    ->onOneServer();
```

<a id="background-tasks" name="background-tasks"></a>
### 后台任务

默认情况下，同时调度的多个任务将按照它们在 `schedule` 方法中定义的顺序依次执行。如果你有耗时较长的任务，这可能会导致后续任务的启动时间比预期晚得多。如果你希望在后台运行任务以便它们可以全部同时运行，可以使用 `runInBackground` 方法：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('analytics:report')
    ->daily()
    ->runInBackground();
```

> [!WARNING]
> `runInBackground` 方法只能在通过 `command` 和 `exec` 方法调度任务时使用。

<a id="maintenance-mode" name="maintenance-mode"></a>
### 维护模式

当你的应用处于[维护模式](/php/docs/13.x/configuration#maintenance-mode)时，应用的定时任务将不会运行，因为我们不希望你的任务干扰你可能正在服务器上进行的未完成维护工作。不过，如果你希望即使在维护模式下也强制运行某个任务，可以在定义任务时调用 `evenInMaintenanceMode` 方法：

```php
Schedule::command('emails:send')->evenInMaintenanceMode();
```

<a id="pausing-scheduled-tasks" name="pausing-scheduled-tasks"></a>
### 暂停定时任务

你可以使用 `schedule:pause` Artisan 命令在不更改已部署代码的情况下临时暂停定时任务处理：

```shell
php artisan schedule:pause
```

当调度器暂停时，不会运行任何定时任务。你可以使用 `schedule:continue` 命令恢复定时任务处理：

```shell
php artisan schedule:continue
```

如果某个任务在调度器暂停时仍应运行，可以使用 `evenWhenPaused` 方法对其进行标记：

```php
Schedule::command('emails:send')->evenWhenPaused();
```

<a id="schedule-groups" name="schedule-groups"></a>
### 调度组

当定义多个具有相似配置的定时任务时，可以使用 Laravel 的任务分组功能，避免为每个任务重复相同的设置。任务分组可以简化你的代码，并确保相关任务之间的一致性。

要创建一组定时任务，先调用所需的任务配置方法，然后调用 `group` 方法。`group` 方法接受一个闭包，负责定义共享指定配置的任务：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::daily()
    ->onOneServer()
    ->timezone('America/New_York')
    ->group(function () {
        Schedule::command('emails:send --force');
        Schedule::command('emails:prune');
    });
```

<a id="running-the-scheduler" name="running-the-scheduler"></a>
## 运行调度器

现在我们已经学习了如何定义定时任务，接下来讨论如何在服务器上实际运行它们。`schedule:run` Artisan 命令会评估你所有的定时任务，并根据服务器的当前时间确定它们是否需要运行。

因此，在使用 Laravel 的调度器时，我们只需在服务器上添加一条每分钟运行一次 `schedule:run` 命令的 cron 配置条目即可。如果你不知道如何向服务器添加 cron 条目，可以考虑使用诸如 [Laravel Cloud](https://cloud.laravel.com) 这样的托管平台，它可以为你管理定时任务的执行：

```shell
* * * * * cd /path-to-your-project && php artisan schedule:run >> /dev/null 2>&1
```

<a id="sub-minute-scheduled-tasks" name="sub-minute-scheduled-tasks"></a>
### 亚分钟级定时任务

在大多数操作系统上，cron 任务最多每分钟运行一次。然而，Laravel 的调度器允许你调度以更高频率运行的任务，甚至可以频繁到每秒一次：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::call(function () {
    DB::table('recent_users')->delete();
})->everySecond();
```

当你的应用中定义了亚分钟级任务时，`schedule:run` 命令会继续运行直至当前分钟结束，而不是立即退出。这使该命令能够在这一分钟内调用所有需要的亚分钟级任务。

由于运行时间超出预期的亚分钟级任务可能会延迟后续亚分钟级任务的执行，建议所有亚分钟级任务都分发队列任务或后台命令来处理实际的任务执行：

```php
use App\Jobs\DeleteRecentUsers;

Schedule::job(new DeleteRecentUsers)->everyTenSeconds();

Schedule::command('users:delete')->everyTenSeconds()->runInBackground();
```

<a id="interrupting-sub-minute-tasks" name="interrupting-sub-minute-tasks"></a>
#### 中断亚分钟级任务

由于定义了亚分钟级任务时，`schedule:run` 命令会在调用的整整一分钟内持续运行，因此有时你需要在部署应用时中断该命令。否则，已经在运行的 `schedule:run` 命令实例将继续使用你先前部署的应用代码，直到当前分钟结束。

要中断正在进行的 `schedule:run` 调用，可以将 `schedule:interrupt` 命令添加到应用的部署脚本中。该命令应在你的应用部署完成后调用：

```shell
php artisan schedule:interrupt
```

<a id="running-the-scheduler-locally" name="running-the-scheduler-locally"></a>
### 在本地运行调度器

通常情况下，你不会在本地开发机器上添加调度器 cron 条目。相反，你可以使用 `schedule:work` Artisan 命令。该命令会在前台运行，并每分钟调用一次调度器，直到你终止该命令。当定义了亚分钟级任务时，调度器会在每分钟内持续运行以处理这些任务：

```shell
php artisan schedule:work
```

<a id="task-output" name="task-output"></a>
## 任务输出

Laravel 调度器提供了几种便捷的方法来处理定时任务生成的输出。首先，使用 `sendOutputTo` 方法，你可以将输出发送到文件以便日后检查：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('emails:send')
    ->daily()
    ->sendOutputTo($filePath);
```

如果你想将输出追加到指定文件，可以使用 `appendOutputTo` 方法：

```php
Schedule::command('emails:send')
    ->daily()
    ->appendOutputTo($filePath);
```

使用 `emailOutputTo` 方法，你可以将输出通过电子邮件发送到你指定的邮箱地址。在通过电子邮件发送任务输出之前，你应该先配置 Laravel 的[邮件服务](/php/docs/13.x/mail)：

```php
Schedule::command('report:generate')
    ->daily()
    ->sendOutputTo($filePath)
    ->emailOutputTo('taylor@example.com');
```

如果你只想在定时 Artisan 命令或系统命令以非零退出码终止时才通过电子邮件发送输出，请使用 `emailOutputOnFailure` 方法：

```php
Schedule::command('report:generate')
    ->daily()
    ->emailOutputOnFailure('taylor@example.com');
```

> [!WARNING]
> `emailOutputTo`、`emailOutputOnFailure`、`sendOutputTo` 和 `appendOutputTo` 方法仅适用于 `command` 和 `exec` 方法。

<a id="task-hooks" name="task-hooks"></a>
## 任务钩子

使用 `before` 和 `after` 方法，你可以指定在定时任务执行之前和之后执行的代码：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('emails:send')
    ->daily()
    ->before(function () {
        // The task is about to execute...
    })
    ->after(function () {
        // The task has executed...
    });
```

`onSuccess` 和 `onFailure` 方法允许你指定在定时任务成功或失败时执行的代码。失败表示定时 Artisan 命令或系统命令以非零退出码终止：

```php
Schedule::command('emails:send')
    ->daily()
    ->onSuccess(function () {
        // The task succeeded...
    })
    ->onFailure(function () {
        // The task failed...
    });
```

如果你的命令产生了输出，你可以通过在钩子闭包定义中将 `Illuminate\Support\Stringable` 实例作为 `$output` 参数的类型提示，从而在 `after`、`onSuccess` 或 `onFailure` 钩子中访问该输出：

```php
use Illuminate\Support\Stringable;

Schedule::command('emails:send')
    ->daily()
    ->onSuccess(function (Stringable $output) {
        // The task succeeded...
    })
    ->onFailure(function (Stringable $output) {
        // The task failed...
    });
```

<a id="pinging-urls" name="pinging-urls"></a>
#### Ping URL

使用 `pingBefore` 和 `thenPing` 方法，调度器可以在任务执行之前或之后自动向指定 URL 发送 ping 请求。此方法对于通知外部服务（例如 [Envoyer](https://envoyer.io)）你的定时任务即将开始或已完成执行非常有用：

```php
Schedule::command('emails:send')
    ->daily()
    ->pingBefore($url)
    ->thenPing($url);
```

`pingOnSuccess` 和 `pingOnFailure` 方法可用于仅在任务成功或失败时向指定 URL 发送 ping 请求。失败表示定时 Artisan 命令或系统命令以非零退出码终止：

```php
Schedule::command('emails:send')
    ->daily()
    ->pingOnSuccess($successUrl)
    ->pingOnFailure($failureUrl);
```

`pingBeforeIf`、`thenPingIf`、`pingOnSuccessIf` 和 `pingOnFailureIf` 方法可用于仅在给定条件为 `true` 时向指定 URL 发送 ping 请求：

```php
Schedule::command('emails:send')
    ->daily()
    ->pingBeforeIf($condition, $url)
    ->thenPingIf($condition, $url);

Schedule::command('emails:send')
    ->daily()
    ->pingOnSuccessIf($condition, $successUrl)
    ->pingOnFailureIf($condition, $failureUrl);
```

<a id="events" name="events"></a>
## 事件

Laravel 在调度过程中会分发多种[事件](/php/docs/13.x/events)。你可以为以下任意事件[定义监听器](/php/docs/13.x/events)：

<div class="overflow-auto">

| 事件名称                                                    |
| ----------------------------------------------------------- |
| `Illuminate\Console\Events\ScheduledTaskStarting`           |
| `Illuminate\Console\Events\ScheduledTaskFinished`           |
| `Illuminate\Console\Events\ScheduledBackgroundTaskFinished` |
| `Illuminate\Console\Events\ScheduledTaskSkipped`            |
| `Illuminate\Console\Events\ScheduledTaskFailed`             |

</div>
