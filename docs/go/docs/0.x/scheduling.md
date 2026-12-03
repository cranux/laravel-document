# 任务调度

- [简介](#introduction)
- [定义调度](#defining-schedules)
    - [调度命令与程序](#scheduling-commands-and-programs)
    - [调度队列任务](#scheduling-queued-jobs)
- [运行调度器](#running-the-scheduler)
    - [在本地运行调度器](#running-the-scheduler-locally)
    - [列出任务](#listing-tasks)
- [调度频率与约束条件](#frequencies-and-constraints)
    - [额外约束条件](#additional-constraints)
    - [时区](#timezones)
- [防止任务重叠](#preventing-overlap)
- [在单个运行器上运行](#running-on-one-runner)
    - [命名任务](#naming-tasks)
- [按顺序运行任务](#running-tasks-in-order)
- [亚分钟级任务](#sub-minute-tasks)
    - [中断亚分钟级任务](#interrupting-sub-minute-tasks)
- [任务输出](#task-output)
- [任务钩子](#task-hooks)
- [事件](#events)
- [从扩展包中调度任务](#scheduling-from-packages)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

应用中的有些工作是按计划定时执行的，而不是为了响应请求，例如每周发送摘要或每晚删除过期记录。过去，你可能需要为每个任务在服务器上编写一条 cron 条目。这种方式将调度配置保留在服务器上而非版本控制中，每当你想查看或修改调度时，都必须登录服务器。

Laravel 的调度器允许你在应用代码中直接定义调度，与它所运行的命令放在一起。调度配置可以随着应用的其余部分一起经过代码审查并完成部署，而你的服务器只需配置一条 cron 条目，用于每分钟运行一次调度器。

<a id="defining-schedules" name="defining-schedules"></a>
## 定义调度

新建的应用会在 `commands/schedule.go` 的 `Schedule` 函数中定义调度，而 `bootstrap/app.go` 会将其作为 `Options.Schedule` 传递给应用。例如，下面的调度会在每天午夜调用一个函数来清空数据表：

```go
package commands

import (
	"context"

	"go.laravel.com/db"
	"go.laravel.com/schedule"
)

func Schedule(ctx context.Context, s *schedule.Schedule) {
	s.Call("prune-recent-users", func(ctx context.Context) error {
		_, err := db.Table("recent_users").Delete(ctx)

		return err
	}).Daily()
}
```

`Call` 接收一个任务名称和要运行的函数。该名称用于在 `schedule:list`、日志以及调度器的锁中标识该任务。如果该函数返回错误或发生 panic，任务就会失败。

每次任务运行时，其函数都会接收一个属于自己的 `ctx`，其中承载着你的应用。将该 `ctx` 传递给数据库、队列以及通过 `services.From(ctx)` 访问应用的[服务](/go/docs/0.x/services)。例如，下面这个任务会每小时将到期发票与账单服务商同步：

```go
func Schedule(ctx context.Context, s *schedule.Schedule) {
	s.Call("sync-invoices", func(ctx context.Context) error {
		return services.From(ctx).Billing.SyncDueInvoices(ctx)
	}).Hourly()
}
```

在这里，`Billing` 代表你自己的账单客户端，它由 `services/services.go` 中的 `services.New` 构建。

`Schedule` 函数同样会接收一个上下文（Context），因此调度本身也可以依赖于你的配置。例如，你可以仅在账单功能开启时，按照账单设置中指定的时间同步发票：

```go
func Schedule(ctx context.Context, s *schedule.Schedule) {
	billing := services.From(ctx).Billing

	if billing.SyncEnabled {
		s.Call("sync-invoices", billing.SyncDueInvoices).DailyAt(billing.SyncAt)
	}
}
```

Laravel 自身的配置也可以在其中通过 `config.From(ctx)` 获取。

<a id="scheduling-commands-and-programs" name="scheduling-commands-and-programs"></a>
### 调度命令与程序

除了函数之外，你还可以调度自己的[控制台命令](/go/docs/0.x/console#writing-commands)和其他程序。`Command` 会在应用的新进程中运行你的某条命令。编写命令行的方式与你在 `laravel` 之后输入时完全一致。调度器会像 shell 一样将命令行拆分为多个词，但不会启动 shell，因此 `$HOME` 和 `*` 会按原样传递给命令：

```go
s.Command("emails:send Taylor --force").DailyAt("08:00")
```

当你的代码需要动态计算参数（例如来自配置的值）时，请将该值放在命令行之后传递。调度器会按原样追加每个参数，因此空格、引号和 `$` 都无需转义。要运行其他程序，请使用 `Exec`，它接收程序名称及其后续参数：

```go
s.Command("backup:run --disk", config.From(ctx).Filesystems.Default).Daily()
s.Exec("node", "scripts/report.js").Hourly()
```

如果命令行需要使用 shell 的管道或重定向，请使用 `Shell`：

```go
s.Shell("node scripts/report.js | gzip > storage/report.gz").Daily()
```

只向 `Shell` 传递你自己编写的命令行，切勿传入用户输入。每个进程都在应用的根目录中运行，因此相对路径都从该目录开始。

<a id="scheduling-queued-jobs" name="scheduling-queued-jobs"></a>
### 调度队列任务

定时调度的函数会在 `schedule:run` 进程内部运行，因此部署或崩溃可能会导致函数运行到一半被中断。对于耗时超过几秒钟的工作，请使用 `Job` 调度一个[队列任务](/go/docs/0.x/queues)。当任务到期时，调度器会将任务推送到队列中，并由工作进程来执行：

```go
s.Job(jobs.SendWeeklyDigest{}).WeeklyOn(time.Monday, "08:00")
```

使用 `OnQueue` 和 `OnConnection` 可以覆盖任务的默认队列或队列连接：

```go
s.Job(jobs.SendWeeklyDigest{}).
	OnConnection("redis").
	OnQueue("emails").
	WeeklyOn(time.Monday, "08:00")
```

像派发其他任何任务一样，将该任务的类型列在 `jobs.All` 中。

<a id="running-the-scheduler" name="running-the-scheduler"></a>
## 运行调度器

`schedule:run` 命令会启动当前分钟内所有到期的任务。在你的服务器上，只需添加一条 cron 条目，使用构建好的二进制文件每分钟运行一次该命令：

```cron
* * * * * cd /path/to/your-app && ./app schedule:run >> /dev/null 2>&1
```

到期的任务会同时运行，且 `schedule:run` 会等待所有任务完成后再退出。如果某个任务失败，调度器会记录该错误，但仍会运行其他任务，然后以状态码 1 退出。调度器不会补跑错过的分钟（例如服务器宕机期间错过的任务）。

> [!NOTE]
> 在 [Laravel Cloud](https://laravel.com/cloud) 上，Cloud 会为你的应用运行调度器，因此你无需配置 cron 条目。

<a id="running-the-scheduler-locally" name="running-the-scheduler-locally"></a>
### 在本地运行调度器

你通常不会在本地机器上添加 cron 条目。相反，可以运行 `schedule:work`，它会在每分钟开始时运行到期的任务并显示其输出，直到你手动停止它：

```shell
laravel schedule:work
```

<a id="listing-tasks" name="listing-tasks"></a>
### 列出任务

要查看每个任务及其调度计划和下一次运行时间（UTC），请运行 `schedule:list`。添加 `-v` 可以包含每个任务的完整命令行，或者使用 `--json` 输出供其他工具读取的格式：

```shell
laravel schedule:list
```

<a id="frequencies-and-constraints" name="frequencies-and-constraints"></a>
## 调度频率与约束条件

调度器会基于 UTC 来计算 cron 表达式、星期几以及时间窗口。除非你为任务指定其他频率，否则任务默认每分钟运行一次。你可以选择以下任意频率方法：

| 方法 | 调度计划 |
| --- | --- |
| `Cron("*/5 8-17 * * MON-FRI")` | 自定义的五字段 cron 表达式 |
| `EverySecond()`、`EveryFiveSeconds()`、`EveryThirtySeconds()` 等 | 在每分钟内运行多次，如[亚分钟级任务](#sub-minute-tasks)所述 |
| `EveryMinute()` | 每分钟运行一次 |
| `EveryTwoMinutes()`、`EveryFiveMinutes()`、`EveryFifteenMinutes()` 等 | 每隔几分钟运行一次 |
| `Hourly()`、`HourlyAt(17)` | 每小时的整点或指定分钟运行 |
| `EveryTwoHours()`、`EverySixHours()` 等 | 从午夜开始算起，每隔几小时运行一次 |
| `Daily()`、`DailyAt("13:00")` | 每天午夜或指定时间运行 |
| `TwiceDaily(1, 13)`、`TwiceDailyAt(1, 13, 15)` | 每天在指定的两个小时的整点或指定分钟运行 |
| `Weekly()`、`WeeklyOn(time.Monday, "08:00")` | 每周日午夜，或在指定的星期几与时间运行 |
| `Monthly()`、`MonthlyOn(4, "15:00")` | 每月第一天午夜，或在指定的日期与时间运行 |
| `DaysOfMonth(1, 10, 20)` | 每月指定的几个日期的午夜运行 |
| `TwiceMonthly(1, 16, "13:00")` | 每月两天在指定时间运行 |
| `LastDayOfMonth("15:00")` | 每月最后一天在指定时间运行 |
| `Quarterly()`、`QuarterlyOn(4, "14:00")` | 每年 1 月、4 月、7 月和 10 月的第一天午夜，或在那些月份的指定日期与时间运行 |
| `Yearly()`、`YearlyOn(time.June, 1, "17:00")` | 每年 1 月 1 日午夜，或在指定的月份、日期与时间运行 |

你可以使用 `Weekdays`、`Weekends`，或者 `Mondays` 到 `Sundays` 将频率限定在每周的特定几天。`Days(time.Sunday, time.Wednesday)` 可以选择你指定的日期，而 `At("13:00")` 用于设置一天中的具体时间。下面这个任务会在每周一 13:00 运行：

```go
s.Command("reports:generate").Weekly().Mondays().At("13:00")
```

<a id="additional-constraints" name="additional-constraints"></a>
### 额外约束条件

有时任务只应在特定时间段内运行，例如仅在工作时间内发送邮件。`Between` 仅在指定时间窗口内运行任务，而 `UnlessBetween` 则会在指定时间窗口内跳过任务。这两个方法均包含起止边界时间，且时间窗口可以跨午夜，例如 `23:00` 到 `04:00`：

```go
s.Command("emails:send").Hourly().Between("08:00", "17:00")
```

`Environments` 仅在由 `APP_ENV` 指定的特定[环境](/go/docs/0.x/configuration#determining-the-current-environment)中运行任务：

```go
s.Command("emails:send").Daily().Environments("staging", "production")
```

`When` 仅在你的函数返回 `true` 时运行任务，而 `Skip` 会在其函数返回 `true` 时跳过任务。如果你添加了多个 `When` 函数，则只有当所有函数都返回 `true` 时任务才会运行。返回错误的函数会导致任务失败。例如，下面这个任务会跳过圣诞节：

```go
s.Command("emails:send").Daily().Skip(func(ctx context.Context) (bool, error) {
	_, month, day := date.Now(ctx).UTC().Date()

	return month == time.December && day == 25, nil
})
```

<a id="timezones" name="timezones"></a>
### 时区

调度器以 UTC 计算所有时间。如果某个任务必须跨越夏令时切换并遵循本地时区（例如全年都在芝加哥时间上午 8:00 发送报告），请同时调度两个候选的 UTC 小时，并在 `When` 断言中检查本地小时：

```go
chicago, _ := time.LoadLocation("America/Chicago")

s.Command("reports:send").TwiceDaily(13, 14).When(func(ctx context.Context) (bool, error) {
	return date.Now(ctx).In(chicago).Hour() == 8, nil
})
```

<a id="preventing-overlap" name="preventing-overlap"></a>
## 防止任务重叠

默认情况下，即使任务的上一次运行仍在进行中，新的调度依然会启动。如果要在前一次运行尚未结束时跳过本次执行，请使用 `WithoutOverlapping`：

```go
s.Command("emails:send").EveryMinute().WithoutOverlapping()
```

`WithoutOverlapping` 会在任务运行期间在你的[缓存](/go/docs/0.x/cache)中持有锁。由于每次 `schedule:run` 都是独立进程，因此该锁需要所有进程共享的存储，例如带有锁表的 [`database` 存储](/go/docs/0.x/cache#the-database-store)。`memory` 存储只会将锁保留在单个进程内，下一分钟的 `schedule:run` 无法看到它。如果你在使用 `memory` 存储时启用了锁，`schedule:list` 会向你发出警告。

如果你的默认缓存存储无法被所有进程共享，可以使用 `UseCache` 将调度器的锁保存在另一个存储中。向其传入一个来自 [`cache.Named`](/go/docs/0.x/cache#using-several-stores) 的存储，所有任务的锁都会存放在那里：

```go
func Schedule(ctx context.Context, s *schedule.Schedule) {
	s.UseCache(cache.Named(ctx, "database"))

	s.Command("emails:send").EveryMinute().WithoutOverlapping()
}
```

为防止进程崩溃导致锁残留，锁会在 24 小时后过期。若要指定更短的过期时间，请使用 `WithoutOverlappingFor`，并设置一个大于该任务最长运行时间的时长：

```go
s.Call("prune-recent-users", pruneRecentUsers).EveryMinute().WithoutOverlappingFor(10 * time.Minute)
```

如果崩溃留下了任务的锁，`schedule:clear-cache` 命令可以释放所有任务的重叠锁。请仅在从崩溃中恢复时运行它，因为它也会释放仍在运行的任务的锁：

```shell
laravel schedule:clear-cache
```
<a id="running-on-one-runner" name="running-on-one-runner"></a>
## 在单个运行器上运行

当 `schedule:run` 在多台服务器上运行时，每台服务器都会执行每一个任务。例如，如果有三台服务器在运行调度器，你的周五晚间报表就会被生成三次。`OnOneRunner` 可以让每分钟只有一台服务器运行该任务：

```go
s.Command("reports:generate").Fridays().At("17:00").OnOneRunner()
```

最先到达该任务的服务器会在你的缓存中获取该分钟的锁，其他服务器则会跳过该任务。每台服务器都必须共享同一个缓存存储，因此请按照[防止任务重叠](#preventing-overlap)中的说明来配置缓存存储。

`OnOneRunner` 不会阻止耗时较长的任务与下一分钟的运行重叠，因此当单次运行可能超过一分钟时，请将其与 `WithoutOverlapping` 结合使用。

<a id="naming-tasks" name="naming-tasks"></a>
### 任务命名

服务器通过任务的名称、调度周期以及它所运行的命令来识别任务。队列任务（Job）对应的调度任务以其 Job 类型命名，因此如果你使用不同的参数值多次调度同一个 Job 类型，请使用 `Name` 为每个任务指定各自的名称。否则，服务器将无法区分这些任务，最终只会运行其中之一：

```go
s.Job(jobs.SendDigest{Plan: "pro"}).Name("pro-digest").Daily().OnOneRunner()
s.Job(jobs.SendDigest{Plan: "free"}).Name("free-digest").Daily().OnOneRunner()
```

<a id="running-tasks-in-order" name="running-tasks-in-order"></a>
## 按顺序运行任务

到期的任务会按照你定义的顺序启动，但它们是同时运行的，因此可能会以任意顺序结束。有时后面的任务需要前面任务的结果，例如只有在对账完成后才能发送对账单。将前面的任务标记为 `Blocking`，定义在它之后的任务就会等待它完成：

```go
s.Command("reports:generate").Hourly()
s.Command("accounts:reconcile").Hourly().Blocking()
s.Command("statements:send").Hourly()
```

在这里，`statements:send` 会等待 `accounts:reconcile` 完成，但 `accounts:reconcile` 不会等待在它之前启动的 `reports:generate`。如果多个步骤必须始终一起按顺序运行，请将它们放在同一个函数或命令中。

<a id="sub-minute-tasks" name="sub-minute-tasks"></a>
## 亚分钟级任务

Cron 最多每分钟启动一次 `schedule:run`，但调度任务最高可以每秒运行一次：

```go
s.Command("orders:sync").EveryTenSeconds()
```

当一个亚分钟级任务到期时，`schedule:run` 会在该分钟的剩余时间内持续运行，并在这一分钟内重复执行该任务。其他频率方法仍然用于筛选满足条件的分钟，因此 `EveryTenSeconds().Weekdays()` 只会在工作日重复执行。如果在上一次运行仍在进行时下一次重复已经到期，调度器会跳过该次重复。对于耗时较长的工作，请通过[调度队列任务](#scheduling-queued-jobs)来保持亚分钟级任务简短；当多台服务器运行调度器时，请使用 [`OnOneRunner`](#running-on-one-runner)。

对于需要在每个服务器进程内部重复执行的工作（例如刷新缓存在内存中的计数），请改用 [tick](/go/docs/0.x/tasks#ticks)。Tick 在 `serve` 内部运行，不需要任何 cron 条目。

<a id="interrupting-sub-minute-tasks" name="interrupting-sub-minute-tasks"></a>
### 中断亚分钟级任务

由于存在到期的亚分钟级任务时 `schedule:run` 会在该分钟的剩余时间内持续运行，因此在你部署之前启动的那次运行会一直使用旧的构建版本重复执行任务，直到这一分钟结束。要更早地停止它，可以在新二进制文件部署就位后，将 `schedule:interrupt` 命令添加到你的部署脚本中：

```shell
./app schedule:interrupt
```

每台服务器上正在进行的每个 `schedule:run` 都会在一秒内察觉到该信号。它将不再启动新的重复执行，等待已在运行的任务完成后退出。下一分钟的 `schedule:run` 便会使用你的新二进制文件。该信号通过与调度器的[防重叠锁](#preventing-overlap)相同的缓存存储进行传递，因此该存储必须是所有进程共享的（例如 `database` 或 `redis`），而不能是 `memory`。

<a id="task-output" name="task-output"></a>
## 任务输出

调度器默认会丢弃命令、程序或 shell 命令打印的内容。要保留输出，可以使用 `SendOutputTo` 将文件内容替换为该输出，或使用 `AppendOutputTo` 将输出追加到文件末尾。相对路径以应用程序的根目录为起点，且文件所在的目录必须已经存在：

```go
s.Command("emails:send").Daily().SendOutputTo("storage/logs/emails.log")

s.Command("emails:send").Daily().AppendOutputTo("storage/logs/emails.log")
```

函数或队列任务（Job）没有可捕获的输出，因此请改为在其中写入[日志](/go/docs/0.x/logging)条目。

<a id="task-hooks" name="task-hooks"></a>
## 任务钩子

有时你需要了解任务的执行情况，例如在每晚的导入任务失败时向相关人员发出告警。你可以使用 `Before` 在任务执行前运行代码，并使用 `After`、`OnSuccess` 和 `OnFailure` 在任务执行后运行代码。当任务返回错误、发生 panic 或以非 0 状态码退出时，即视为任务失败。如果 `Before` 钩子失败，任务将不会运行。其他钩子会接收一个 `schedule.Result`，其中包含任务的 `Err`、`ExitCode`、`Duration` 以及其 `Output` 文件的路径：

```go
s.Command("emails:send").Daily().
	Before(func(ctx context.Context) error {
		slog.InfoContext(ctx, "Sending the emails.")

		return nil
	}).
	OnSuccess(func(ctx context.Context, result schedule.Result) error {
		slog.InfoContext(ctx, "Sent the emails.", "duration", result.Duration)

		return nil
	}).
	OnFailure(func(ctx context.Context, result schedule.Result) error {
		slog.ErrorContext(ctx, "Couldn't send the emails.", "error", result.Err)

		return nil
	})
```

当任务通过 `SendOutputTo` 或 `AppendOutputTo` 将输出发送到文件时，`result.Output` 会保存与应用程序根目录拼接后的文件路径，因此钩子可以读取该文件。例如，下面的钩子会将报表的输出复制到[文件存储](/go/docs/0.x/filesystem)，通过流式传输而非将整个文件读入内存：

```go
s.Command("reports:generate").Daily().
	SendOutputTo("storage/logs/report.log").
	OnSuccess(func(ctx context.Context, result schedule.Result) error {
		output, err := os.Open(result.Output)
		if err != nil {
			return err
		}
		defer output.Close()

		return storage.Use("s3").WriteStream(ctx, "logs/report.log", output)
	})
```

如果要改为将输出作为邮件附件发送，请将该路径传递给 [`mail.AttachFile`](/go/docs/0.x/mail#attachments)。

无论任务是否成功，`After` 钩子都会运行，在其中可以调用 `result.Succeeded()` 来检查任务是否顺利完成。与调度函数一样，每个钩子都会接收一个携带应用程序信息的 `ctx`，因此它可以通过 `services.From(ctx)` 获取你的服务。

<a id="events" name="events"></a>
## 事件

钩子一次只处理一个任务。如果希望在一个地方统一处理所有任务的失败情况（例如将所有失败都报告到团队群聊中），可以监听调度器在任务运行期间从 `schedule` 包派发的[事件](/go/docs/0.x/events)：

| 事件 | 派发时机 |
| --- | --- |
| `TaskStarting` | 任务开始时。 |
| `TaskFinished` | 任务及其钩子完成时，无论任务是否成功。 |
| `TaskSkipped` | 到期任务因 `When` 或 `Skip` 函数、其他运行器或防重叠锁而未运行时。 |
| `TaskFailed` | 任务、检查条件、锁或钩子失败时。 |

在你的 `listeners` 包中定义一个[监听器](/go/docs/0.x/events#defining-listeners)，以便在任意任务失败时向你发出告警：

```go
func ReportFailedTask(ctx context.Context, e schedule.TaskFailed) error {
	slog.ErrorContext(ctx, "A scheduled task failed.", "task", e.Result.Task.Name, "error", e.Result.Err)

	return nil
}
```

要注册该监听器，请将 `laravel.Listen(ReportFailedTask)` 添加到 `listeners.All` 中。想了解更多关于监听器的信息，请参阅[事件指南](/go/docs/0.x/events#registering-listeners)。

在任务运行期间，Laravel 会将任务名称作为 `task` 字段添加到你通过该任务的 `ctx` 记录的每一行日志中，因此你无需手动记录任务名称，就能在日志中找到该任务的记录：

```text
level=INFO msg="Sent the emails." duration=1.204s task=emails:send
```

要了解更多关于 Laravel 添加到日志行中的字段，请参阅日志指南中关于[命令、任务与调度任务](/go/docs/0.x/logging#command-context)的章节。

<a id="scheduling-from-packages" name="scheduling-from-packages"></a>
## 从扩展包中调度任务

扩展包也可以自带任务，例如每天早晨生成一份报表。扩展包可以在其 `Register` 方法中使用 `app.Schedule` 来调度这些任务，Laravel 会在应用程序自身的调度计划之前定义它们：

```go
func (Package) Register(app *laravel.Registrar) error {
	app.Commands(&GenerateReport{})
	app.Schedule(func(ctx context.Context, s *schedule.Schedule) {
		s.Command("reports:generate").DailyAt("06:00")
	})

	return nil
}
```

在这里，`GenerateReport` 是该扩展包的命令。要了解更多关于编写扩展包的信息，请参阅[扩展包指南](/go/docs/0.x/packages)。

<a id="testing" name="testing"></a>
## 测试

调度器只负责决定任务何时运行，因此你的测试不需要运行调度器。每个任务本质上都是一个命令、一个队列任务（Job）或一个函数，你可以直接使用测试客户端对它们分别进行测试。对于每一个任务，按照未将其加入调度时的常规方式编写测试即可。

内联写在 `Schedule` 中的函数无法在测试中被直接调用，因此请为你传递给 `Call` 的函数赋予独立的函数名，并通过该名称来调度它。例如，[定义调度计划](#defining-schedules)中的每晚清理逻辑可以提取到 `commands/schedule.go` 中的 `PruneRecentUsers` 函数中：

```go
package commands

import (
	"context"

	"go.laravel.com/db"
	"go.laravel.com/schedule"
)

func Schedule(ctx context.Context, s *schedule.Schedule) {
	s.Call("prune-recent-users", PruneRecentUsers).Daily()
}

func PruneRecentUsers(ctx context.Context) error {
	_, err := db.Table("recent_users").Delete(ctx)

	return err
}
```

然后，你的测试就可以使用测试客户端的上下文（Context）来调用该函数，该上下文中携带了测试所需的应用程序和数据库：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/db"

	"app/commands"
	"app/tests"
)

func TestPruningRecentUsersEmptiesTheTable(t *testing.T) {
	client := tests.New(t)

	err := db.Table("recent_users").Insert(client.Context(), db.Values{"name": "Taylor"})
	if err != nil {
		t.Fatal(err)
	}

	if err := commands.PruneRecentUsers(client.Context()); err != nil {
		t.Fatal(err)
	}

	client.AssertDatabaseCount("recent_users", 0)
}
```

要测试已调度的命令，可以使用 `client.Command` 运行其命令行，如控制台指南中关于[测试命令](/go/docs/0.x/console#testing-commands)一节所示。要测试已调度的队列任务（Job），可以使用 `client.Attempt` 运行一次尝试，如队列指南中关于[测试任务](/go/docs/0.x/queues#testing-a-job)一节所示：

```go
client.Command("emails:send Taylor --force").AssertSuccessful()
client.Attempt(jobs.SendWeeklyDigest{}).AssertSucceeded()
```

如果任务的工作依赖于日期（例如统计上个月数据的报表），请在调用该函数、命令或队列任务（Job）之前，先[时间旅行](/go/docs/0.x/testing#time-travel)到对应的日期。要检查每个任务的运行时间，可以运行 [`schedule:list`](#listing-tasks)，它会显示每个任务的下一次运行时间。
