# 任务调度

- [简介](#introduction)
- [定义调度](#defining-schedules)
    - [调度命令与程序](#scheduling-commands-and-programs)
    - [调度队列任务](#scheduling-queued-jobs)
- [运行调度器](#running-the-scheduler)
    - [在本地运行调度器](#running-the-scheduler-locally)
    - [列出任务](#listing-tasks)
- [调度频率与约束](#frequencies-and-constraints)
    - [附加约束](#additional-constraints)
    - [时区](#timezones)
- [防止任务重叠](#preventing-overlap)
- [在单个运行器上执行](#running-on-one-runner)
    - [命名任务](#naming-tasks)
- [按顺序运行任务](#concurrent-tasks)
- [亚分钟级任务](#sub-minute-tasks)
    - [中断亚分钟级任务](#interrupting-sub-minute-tasks)
- [任务输出](#output-and-hooks)
- [任务钩子](#task-hooks)
- [事件](#lifecycle-events)
- [从扩展包中进行调度](#scheduling-from-packages)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

许多应用都有按计划定期执行的任务，而不是响应 HTTP 请求来运行，例如发送每周摘要或每天晚上清理过期记录。在过去，你可能需要为服务器上的每项任务单独维护一条 cron 条目，这使得调度配置脱离了源码控制，并且每次变更时都必须通过 SSH 登录到服务器进行修改。

Laravel 的调度器让你可以在应用代码中，与其所运行的命令一起流畅地定义完整的任务调度。你的调度逻辑保存在源码控制中并随应用一同部署，而你的服务器只需要一条每分钟运行一次 `schedule:run` 的 cron 条目即可。

<a id="defining-schedules" name="defining-schedules"></a>
## 定义调度

新应用会在 `src/console/mod.rs` 中使用 `#[schedule::tasks]` 属性定义调度，Laravel 会自动发现它。例如，以下调度会在每天午夜调用一个异步函数来清理数据表：

```rust
use laravel::db;
use laravel::schedule::{self, Schedule};

#[schedule::tasks]
fn schedule(schedule: &mut Schedule) {
    schedule.call(prune_recent_users).daily();
}

async fn prune_recent_users() -> laravel::Result<()> {
    db::table("recent_users").delete().await?;

    Ok(())
}
```

被调度的回调可以是返回 `()` 或 `laravel::Result<()>` 的异步函数或闭包。它们还可以通过 `Inject<T>` 接收注入的服务，以及通过 `Section<T>` 接收[配置节](/rust/docs/0.x/configuration#your-own-config-sections)，每次运行时都会在全新的[应用上下文（Context）](/rust/docs/0.x/context)中重新解析：

```rust
use laravel::config::Section;
use laravel::container::Inject;
use laravel::schedule::{self, Schedule};

use crate::config::billing::Billing;
use crate::services::BillingService;

#[schedule::tasks]
fn schedule(schedule: &mut Schedule) {
    schedule.call(sync_invoices).hourly();
}

async fn sync_invoices(
    billing: Inject<BillingService>,
    config: Section<Billing>,
) -> laravel::Result<()> {
    billing.sync_due_invoices(&config.account_id).await?;

    Ok(())
}
```

当你的调度定义本身依赖于配置时，`schedule` 函数还可以接收 `&Config` 作为第二个参数：

```rust
use laravel::config::Config;
use laravel::schedule::{self, Schedule};

use crate::config::billing::Billing;

#[schedule::tasks]
fn schedule(schedule: &mut Schedule, config: &Config) {
    let billing = config.section::<Billing>();

    if billing.sync_enabled {
        schedule.call(sync_invoices).daily_at(&billing.sync_at);
    }
}
```

<a id="scheduling-commands-and-programs" name="scheduling-commands-and-programs"></a>
### 调度命令与程序

除了回调之外，你还可以调度[控制台命令](/rust/docs/0.x/console#writing-commands)和外部程序。`command` 会在一个全新进程中运行应用中的某个命令。请像在终端中那样编写命令行；调度器会使用 Shell 风格的引号规则拆分参数而不会调用 Shell，因此诸如 `$HOME` 之类的变量和诸如 `*` 之类的通配符都会按字面量传递：

```rust
schedule.command("emails:send Taylor --force").daily_at("08:00");
```

当某个参数是在运行时计算出来的（例如来自配置的值）时，可以使用 `args` 追加它，这样空格、引号和 `$` 都不需要转义。你同样可以使用 `exec` 配合 `args` 来调度外部可执行文件：

```rust
use laravel::config::Config;
use laravel::schedule::{self, Schedule};

#[schedule::tasks]
fn schedule(schedule: &mut Schedule, config: &Config) {
    schedule.command("backup:run --disk").args([&config.filesystems.default]).daily();

    schedule.exec("node").args(["scripts/report.js"]).hourly();
}
```

若要通过包含管道或重定向的 Shell 来运行命令，请使用 `shell`：

```rust
schedule.shell("node scripts/report.js | gzip > storage/report.gz").daily();
```

请仅向 `shell` 传递受信任的命令字符串，切勿传入用户输入。所有被调度的进程都将以你应用的根目录作为其工作目录来执行。

<a id="scheduling-queued-jobs" name="scheduling-queued-jobs"></a>
### 调度队列任务

由于回调是在 `schedule:run` 进程内部运行的，部署或崩溃可能会中断耗时较长的工作。对于执行时间超过几秒的任务，请使用 `job` 调度一个[队列任务](/rust/docs/0.x/queues)，以便由队列工作进程在后台处理：

```rust
use laravel::schedule::{self, Schedule, Weekday};

use crate::jobs::SendWeeklyDigest;

#[schedule::tasks]
fn schedule(schedule: &mut Schedule) {
    schedule
        .job(SendWeeklyDigest)
        .weekly_on(Weekday::Monday, "08:00");
}
```

使用 `on_queue` 和 `on_connection` 可以覆盖该任务的默认队列或队列连接：

```rust
schedule
    .job(SendWeeklyDigest)
    .on_connection("redis")
    .on_queue("emails")
    .weekly_on(Weekday::Monday, "08:00");
```

<a id="running-the-scheduler" name="running-the-scheduler"></a>
## 运行调度器

`schedule:run` 命令会评估你的调度配置，并运行当前分钟内所有到期的任务。在你的服务器上，只需添加一条每分钟调用已编译二进制文件的 cron 条目即可：

```cron
* * * * * cd /path/to/your-app && ./your-app schedule:run >> /dev/null 2>&1
```

到期的任务会并发运行，`schedule:run` 会等待所有任务完成后再退出。如果某个任务失败，Laravel 会将错误报告给你的[错误处理器](/rust/docs/0.x/errors#reporting-errors)，并继续运行其余任务。调度器不会在停机之后补跑错过的分钟。

> [!NOTE]
> 部署到 [Laravel Cloud](https://laravel.com/cloud) 时，Cloud 可以自动管理并运行你应用的调度器，无需手动配置 cron 条目。

<a id="running-the-scheduler-locally" name="running-the-scheduler-locally"></a>
### 在本地运行调度器

在本地开发期间，你不需要配置 cron。只需运行 `schedule:work`，它会在每分钟开始时调用 `schedule:run`，直到你手动停止它为止：

```shell
laravel schedule:work
```

<a id="listing-tasks" name="listing-tasks"></a>
### 列出任务

运行 `schedule:list` 可以查看所有已调度的任务及其 cron 表达式和下一次运行时间（UTC）。传入 `-v` 可包含完整的命令行，传入 `--json` 则可输出机器可读的格式：

```shell
laravel schedule:list
```

<a id="frequencies-and-constraints" name="frequencies-and-constraints"></a>
## 调度频率与约束

默认情况下，调度任务每分钟运行一次，且所有调度频率均按 UTC 计算。你可以使用以下任意频率方法来自定义调度：

| 方法 | 调度计划 |
| --- | --- |
| `cron("*/5 8-17 * * MON-FRI")` | 自定义五字段 cron 表达式 |
| `every_second()`、`every_five_seconds()`、`every_thirty_seconds()` 等 | 每分钟内运行多次，如[亚分钟级任务](#sub-minute-tasks)所述 |
| `every_minute()` | 每分钟 |
| `every_two_minutes()`、`every_five_minutes()`、`every_fifteen_minutes()` 等 | 每隔几分钟 |
| `hourly()`、`hourly_at(17)` | 每小时的整点或指定分钟 |
| `every_two_hours()`、`every_six_hours()` 等 | 从午夜开始每隔几小时 |
| `daily()`、`daily_at("13:00")` | 每天午夜或指定时间 |
| `twice_daily(1, 13)`、`twice_daily_at(1, 13, 15)` | 每天在给定的两个小时的整点或指定分钟 |
| `weekly()`、`weekly_on(Weekday::Monday, "08:00")` | 每周日午夜，或指定的星期几与时间 |
| `monthly()`、`monthly_on(4, "15:00")` | 每月第一天午夜，或指定的日期与时间 |
| `days_of_month([1, 10, 20])` | 每月指定几天的午夜 |
| `twice_monthly(1, 16, "13:00")` | 每月两天在指定时间 |
| `last_day_of_month("15:00")` | 每月最后一天在指定时间 |
| `quarterly()`、`quarterly_on(4, "14:00")` | 一月、四月、七月和十月第一天午夜，或这些月份的指定日期与时间 |
| `yearly()`、`yearly_on(6, 1, "17:00")` | 每年 1 月 1 日午夜，或指定的月份、日期与时间 |

你可以使用 `weekdays`、`weekends` 或 `mondays` 到 `sundays` 将频率限定到一周中的特定几天。`days([Weekday::Sunday, Weekday::Wednesday])` 用于选择具体的星期几，而 `at("13:00")` 用于设置一天中的具体时间。以下任务会在每周一的 13:00 运行：

```rust
schedule.command("reports:generate").weekly().mondays().at("13:00");
```

<a id="additional-constraints" name="additional-constraints"></a>
### 附加约束

使用 `between` 可以让任务仅在特定时间窗口内运行，或者使用 `unless_between` 在该时间窗口内跳过任务。两个边界端点都是包含在内的，且时间窗口可以跨越午夜，例如 `23:00` 到 `04:00`：

```rust
schedule.command("emails:send").hourly().between("08:00", "17:00");
```

使用 `environments` 可以将任务限制为仅在匹配 `APP_ENV` 的特定[运行环境](/rust/docs/0.x/configuration#determining-the-current-environment)中执行：

```rust
schedule.command("emails:send")
    .daily()
    .environments(["staging", "production"]);
```

使用 `when` 可以仅在异步谓词返回 `true` 时运行任务，或者使用 `skip` 在谓词返回 `true` 时抑制任务执行。谓词返回 `bool` 或 `laravel::Result<bool>`，并且可以接收 `Inject<T>` 服务和 `Section<T>` 配置节。当附加了多个 `when` 谓词时，所有谓词都必须返回 `true`：

```rust
schedule
    .command("emails:send")
    .daily()
    .skip(async || {
        let today = laravel::now();

        today.month() == 12 && today.day() == 25
    });
```

<a id="timezones" name="timezones"></a>
### 时区

调度器以 UTC 评估所有时间。如果某项任务必须在夏令时切换期间始终遵循本地时区（例如全年都在芝加哥时间上午 8:00 发送报告），请同时调度两个候选的 UTC 小时，并在 `when` 谓词中检查本地小时：

```rust
schedule
    .command("reports:send")
    .twice_daily(13, 14)
    .when(async || -> laravel::Result<bool> {
        Ok(laravel::now().in_tz("America/Chicago")?.hour() == 8)
    });
```

<a id="preventing-overlap" name="preventing-overlap"></a>
## 防止任务重叠

默认情况下，即使前一个任务实例仍在执行，调度任务也会继续运行。若要在较早的实例仍在进行中时跳过本次运行，请链式调用 `without_overlapping`：

```rust
schedule.command("emails:send").every_minute().without_overlapping();
```

`without_overlapping` 对于持续时间不可预测的任务尤为有用。它会在任务运行期间在你的[缓存](/rust/docs/0.x/cache)存储中获取一个锁。由于每次调用 `schedule:run` 都在独立进程中运行，请配置一个共享缓存存储（如 `database` 或 `redis`）；默认的 `memory` 存储仅限于单个进程内部，无法跨调用进行协调。

如果你的默认缓存存储不是共享的，请调用 `use_cache` 为所有调度任务选择一个共享存储。`database` 存储需要配置其[锁表](/rust/docs/0.x/cache#the-database-store)：

```rust
#[schedule::tasks]
fn schedule(schedule: &mut Schedule) {
    schedule.use_cache("database");

    schedule.command("emails:send").every_minute().without_overlapping();
}
```

重叠锁会在 24 小时后自动过期，从而避免崩溃的进程无限期阻塞任务。若要设置更短的过期时间，请调用 `without_overlapping_for` 并传入一个长于任务预期最长运行时间的持续时间：

```rust
use laravel::time::ToSpan;

schedule
    .call(prune_recent_users)
    .name("prune-recent-users")
    .every_minute()
    .without_overlapping_for(10.minutes());
```

使用 `without_overlapping` 的回调必须指定一个 `name`，以便调度器能够派生出稳定的锁键名。

如果进程崩溃留下了遗留的重叠锁，可以运行 `schedule:clear-cache` 来清除所有重叠锁。请仅在崩溃恢复时使用它，因为它也会释放仍在运行中的任务所持有的锁：

```shell
laravel schedule:clear-cache
```

<a id="running-on-one-runner" name="running-on-one-runner"></a>
## 在单个运行器上执行

如果你的应用在多台服务器上运行 `schedule:run`，除非进行协调，否则每台服务器都会执行每个到期任务。例如，三台运行调度器的服务器会各自生成一份周五晚间报告。链式调用 `on_one_runner`，即可确保在给定的这一分钟内只有一台服务器执行该任务：

```rust
schedule.command("reports:generate")
    .fridays()
    .at("17:00")
    .on_one_runner();
```

最先到达该任务的服务器会获取该分钟的缓存锁，从而使所有其他服务器跳过该任务。所有服务器必须共享[防止任务重叠](#preventing-overlap)中所述的同一个缓存存储。

由于 `on_one_runner` 仅在单分钟内去重，对于运行时间可能超过一分钟的任务，请将其与 `without_overlapping` 结合使用。

<a id="naming-tasks" name="naming-tasks"></a>
### 命名任务

服务器通过任务的名称、调度规则和命令来识别任务。使用 `on_one_runner` 的回调需要显式指定 `name`，因为 Rust 函数类型名称在不同构建之间可能会发生变化。当使用不同参数多次调度同一个回调时，请为每次注册分配一个唯一的名称：

```rust
for account in [42, 84] {
    schedule
        .call(move || async move { tracing::info!(account, "Checking account") })
        .name(format!("check-account-{account}"))
        .hourly()
        .on_one_runner();
}
```
<a id="concurrent-tasks" name="concurrent-tasks"></a>
## 按顺序运行任务

到期的任务会按照定义的顺序启动并并发执行，因此它们可能以任意顺序完成。当后续任务必须等待前面的某个任务完成后才能启动时，请将该任务标记为 `blocking`：

```rust
schedule.command("reports:generate").hourly();
schedule.command("accounts:reconcile").hourly().blocking();
schedule.command("statements:send").hourly();
```

在此示例中，`statements:send` 会等待 `accounts:reconcile` 完成，而 `accounts:reconcile` 则与 `reports:generate` 并发运行。如果多个步骤必须始终严格按顺序执行，请将它们合并到单个回调或命令中。

<a id="sub-minute-tasks" name="sub-minute-tasks"></a>
## 亚分钟级任务

尽管 cron 每分钟仅触发一次 `schedule:run`，但你可以将任务调度为最高每秒运行一次：

```rust
schedule.command("orders:sync").every_second();
```

当亚分钟级任务到期时，`schedule:run` 会在该分钟的剩余时间内保持活跃状态，并按计划重复执行该任务。附加的约束条件仍然在分钟级别生效，因此 `every_ten_seconds().weekdays()` 只会在工作日运行。如果下一个时间间隔到达时上一次迭代仍在运行，调度器将跳过该次执行。对于繁重的工作，请通过[分发队列任务](#scheduling-queued-jobs)来保持亚分钟级任务轻量，并在多台服务器上将其与 [`on_one_runner`](#running-on-one-runner) 结合使用。

对于作用域限定在每个服务器进程或队列工作进程内的重复性工作（例如刷新内存缓冲区），请改用 [Tick](/rust/docs/0.x/tasks#ticks)。Tick 在 `serve` 和 `queue:work` 内部运行，不需要使用 cron。

<a id="interrupting-sub-minute-tasks" name="interrupting-sub-minute-tasks"></a>
### 中断亚分钟级任务

由于亚分钟级任务到期时 `schedule:run` 会在该分钟的剩余时间内持续运行，因此在你部署之前启动的那次运行会继续使用旧版本的构建重复执行任务，直到该分钟结束。要更早地停止它，请在新版本构建就绪后，将 `schedule:interrupt` 命令添加到部署脚本中：

```shell
./your-app schedule:interrupt
```

每台服务器上正在进行的每个 `schedule:run` 都会在一秒内收到该信号。它将不再启动新的重复执行，等待已在运行的任务完成后退出。下一分钟的 `schedule:run` 将使用你的新构建。该信号通过与调度器[防重叠锁](#preventing-overlap)相同的缓存存储进行传递，因此该存储必须是所有进程共享的存储（例如 `database` 或 `redis`），而不能是 `memory`。

<a id="output-and-hooks" name="output-and-hooks"></a>
## 任务输出

默认情况下，调度器会丢弃调度命令和外部进程的控制台输出。要将该输出捕获到文件中，请使用 `send_output_to` 覆盖文件，或使用 `append_output_to` 追加到文件末尾（请先确保目标目录存在）：

```rust
schedule
    .command("emails:send")
    .daily()
    .send_output_to("storage/logs/emails.log");

schedule
    .command("emails:send")
    .daily()
    .append_output_to("storage/logs/emails.log");
```

即使没有使用 `send_output_to`，应用程序调度命令中的日志消息和报告的错误仍会自动发送到你配置的[日志通道](/rust/docs/0.x/logging#channels)。调度闭包没有可供捕获的进程输出，因此也请在闭包内部使用[日志记录](/rust/docs/0.x/logging)。

<a id="task-hooks" name="task-hooks"></a>
## 任务钩子

使用 `before`、`after`、`on_success` 和 `on_failure` 在调度任务运行前或运行后执行代码。如果任务返回错误、发生 panic 或以非零状态码退出，则视为失败。如果 `before` 钩子失败，任务本身将不会运行。运行后钩子会接收到一个 `Event<TaskResult>`，其中包含任务的 `error`、`exit_code`、`duration` 和 `output`：

```rust
use laravel::event::Event;
use laravel::schedule::TaskResult;

schedule
    .command("emails:send")
    .daily()
    .before(async || tracing::info!("Sending emails"))
    .on_success(async |result: Event<TaskResult>| {
        tracing::info!(duration = %result.duration, "Sent emails");
    })
    .on_failure(async |result: Event<TaskResult>| {
        tracing::error!(error = ?result.error, "Couldn't send emails");
    });
```

当任务使用 `send_output_to` 或 `append_output_to` 捕获输出时，`result.output` 会包含一个 `TaskOutput`，提供 `text()` 和 `bytes()` 方法将文件读入内存、提供 `stream()` 方法将分块流式传输到[文件存储](/rust/docs/0.x/filesystem)而无需缓冲整个文件，以及提供 `path()` 方法将文件路径直接传递给[邮件附件](/rust/docs/0.x/mail#attachments)：

```rust
use laravel::event::Event;
use laravel::schedule::TaskResult;
use laravel::storage;

schedule
    .command("reports:generate")
    .daily()
    .send_output_to("storage/logs/report.log")
    .on_success(async |result: Event<TaskResult>| -> laravel::Result<()> {
        if let Some(output) = &result.output {
            let stream = output.stream().await?;

            storage::disk("s3")?.write_stream("logs/report.log", stream).await?;
        }

        Ok(())
    });
```

在 `after` 钩子内部，调用 `result.succeeded()` 来检查任务是否正常完成。与调度回调一样，钩子也可以接收 `Inject<T>` 服务和 `Section<T>` 配置节。

<a id="lifecycle-events" name="lifecycle-events"></a>
## 事件

调度器会在每个任务的整个生命周期中分发 `laravel::schedule::events` 中的[事件](/rust/docs/0.x/events)。通过监听 `ScheduledTaskFailed`，你可以集中处理所有调度任务失败的告警：

| 事件 | 分发时机 |
| --- | --- |
| `ScheduledTaskStarting` | 任务启动时。 |
| `ScheduledTaskFinished` | 任务及其钩子完成时，无论结果如何。 |
| `ScheduledTaskSkipped` | 到期任务因 `when` 或 `skip` 谓词、其他运行器或防重叠锁而被跳过时。 |
| `ScheduledTaskFailed` | 任务、谓词、锁或钩子失败时。 |

在 `src/listeners/` 中定义一个[监听器](/rust/docs/0.x/events#defining-listeners)，以监控任务执行情况或在失败时发送告警：

```rust
use laravel::event::{Event, listener};
use laravel::schedule::events::ScheduledTaskFailed;

#[listener]
pub async fn log_failed_task(event: Event<ScheduledTaskFailed>) {
    tracing::error!(
        task = %event.result.task.name,
        error = ?event.result.error,
        "Scheduled task failed",
    );
}
```

<a id="scheduling-from-packages" name="scheduling-from-packages"></a>
## 从扩展包中调度任务

扩展包可以在其[服务提供者](/rust/docs/0.x/packages#service-providers)的 `register` 方法中注册自己的调度任务，例如夜间清理或早间报告：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;

impl ServiceProvider for ReportsProvider {
    fn register(&self, app: &mut Registrar) {
        app.commands().add::<GenerateReport>();

        app.schedule().command("reports:generate").daily_at("06:00");
    }
}
```

在此示例中，`ReportsProvider` 是该扩展包的服务提供者，`GenerateReport` 是其[命令结构体](/rust/docs/0.x/console#command-structs)。

<a id="testing" name="testing"></a>
## 测试

调度器只决定任务何时运行，因此你的测试无需运行调度器。每个任务都是一个命令、一个队列任务或一个异步函数，你可以直接对它们逐一进行测试。针对每一项任务，只需像它未被调度时那样编写测试即可。

由于无法从测试中调用 `schedule` 中的内联闭包，请将传递给 `call` 的逻辑提取到一个具名的 `pub async fn` 中，并按名称对其进行调度。例如，将[定义调度](#defining-schedules)中的 `prune_recent_users` 在 `src/console/mod.rs` 中设为 `pub`，并在 `src/lib.rs` 中声明 `pub mod console;`，以便集成测试可以导入它：

```rust
// src/console/mod.rs
use laravel::db;
use laravel::schedule::{self, Schedule};

#[schedule::tasks]
fn schedule(schedule: &mut Schedule) {
    schedule.call(prune_recent_users).daily();
}

pub async fn prune_recent_users() -> laravel::Result<()> {
    db::table("recent_users").delete().await?;

    Ok(())
}
```

然后，你的测试会在 `#[laravel::test]` 内部直接调用该函数，该函数将在测试的应用实例和数据库中运行：

```rust
// tests/scheduling.rs
use laravel::db;
use laravel::testing::prelude::*;

#[laravel::test]
async fn pruning_recent_users_empties_the_table(app: Application) -> laravel::Result<()> {
    db::table("recent_users")
        .insert(db::values! { name: "Taylor" })
        .await?;

    app::console::prune_recent_users().await?;

    app.assert_database_count("recent_users", 0).await;

    Ok(())
}
```

要测试调度命令，请像控制台指南中[测试命令](/rust/docs/0.x/console#testing-commands)一节所示，使用 `app.command` 运行其命令行。要测试调度任务，请像队列指南中[测试任务](/rust/docs/0.x/queues#testing-a-job)一节所示，使用 `app.job` 运行一次任务尝试：

```rust
app.command("emails:send Taylor --force").await.assert_successful();

app.job(SendWeeklyDigest).await.assert_succeeded();
```

如果任务的工作依赖于日期（例如生成上个月的报告），请在调用函数、命令或任务之前，先[时间穿梭](/rust/docs/0.x/testing#time-travel)至该日期。要查看每个任务的运行时间，请运行 [`schedule:list`](#listing-tasks)，它将显示每个任务的下次运行时间。
