# 工作流

- [简介](#introduction)
    - [运行如何推进](#how-a-run-advances)
- [安装与配置](#setup)
    - [工作流数据表](#the-workflow-tables)
    - [选择存储](#choosing-a-store)
- [定义工作流](#defining-workflows)
- [启动运行](#starting-runs)
    - [仅启动一次运行](#starting-a-run-once)
    - [属性](#attributes)
    - [删除运行数据](#deleting-a-runs-data)
- [步骤](#steps)
    - [重试与超时](#retries-and-timeouts)
    - [步骤永久失败](#permanent-step-failures)
    - [并行步骤](#parallel-steps)
- [`handle` 的规则](#rules-for-handle)
    - [修改存在运行中实例的工作流](#changing-a-workflow-with-runs-in-flight)
- [休眠](#sleeping)
- [等待与恢复](#waiting-and-resuming)
    - [提前恢复](#early-resumes)
    - [类型化令牌](#typed-tokens)
    - [恢复 URL](#resume-urls)
    - [收件箱](#inboxes)
- [查看与取消运行](#inspecting-and-cancelling-runs)
    - [命令](#commands)
- [事件](#events)
- [编写存储](#writing-a-store)
- [测试](#testing)
    - [模拟启动](#faking-starts)
    - [在测试中运行工作流](#running-a-workflow-in-a-test)
    - [测试等待与恢复](#testing-waits-and-resumes)

<a id="introduction" name="introduction"></a>
## 简介

应用程序中的某些流程可能会跨越数天，而非几秒钟。引导新用户入驻可能需要发送欢迎邮件、等待三天，并在用户尚未创建项目时发送入门提示。如果仅使用[队列](/rust/docs/0.x/queues)来实现这一流程，就需要串联延迟任务、通过状态列跟踪进度，并调度命令来巡检停滞的用户。

工作流允许你将整个流程表达为单个异步函数。Laravel 会对每个步骤执行一次并持久化其结果，在休眠、外部 Webhook 回调、应用部署以及工作进程重启之后继续恢复执行：

```rust
// src/workflows/onboard_user.rs
use laravel::queue::Queueable;
use laravel::time::ToSpan;
use laravel::workflow::{Run, workflow};

#[derive(Queueable)]
pub struct OnboardUser {
    pub user_id: i64,
}

#[workflow]
impl OnboardUser {
    async fn handle(self, run: &Run) -> laravel::Result<()> {
        run.step("send welcome email", self.send_welcome_email()).await?;

        run.sleep(3.days()).await?;

        if run.step("count projects", self.count_projects()).await? == 0 {
            run.step("send tips", self.send_tips()).await?;
        }

        Ok(())
    }
}
```

<a id="how-a-run-advances" name="how-a-run-advances"></a>
### 运行如何推进

工作流运行在你现有的队列工作进程和连接之上，因此无需部署额外的基础设施。每次推进都会作为一个队列任务来执行：工作进程从头调用 `handle`，立即重放所有结果已存储的步骤，并运行下一个尚未记录的步骤。

当执行遇到休眠、等待或步骤重试退避时，运行会暂停。工作进程会完成当前任务，并按相应的延迟时间调度下一次推进。工作流休眠期间不会占用任何空闲工作进程，因此一个等待两周的运行在此期间不会消耗任何资源。

<a id="setup" name="setup"></a>
## 安装与配置

工作流需要一个[队列工作进程](/rust/docs/0.x/queues#running-the-worker)，且其底层连接需支持延迟任务，例如 `database`、`redis` 或 `sqs`。

<a id="the-workflow-tables" name="the-workflow-tables"></a>
### 工作流数据表

`database` 工作流存储会在你的默认数据库连接上跨五张表持久化运行状态。由于新建应用程序默认不包含这些表，请在启动工作流之前添加一个仅包含 `workflow::tables!` 宏的[数据库迁移](/rust/docs/0.x/migrations)。该宏会创建全部五张表：

```rust
// database/migrations/2026_01_01_000000_create_workflow_tables.rs
laravel::workflow::tables!();
```

如果你想修改这些数据表（例如添加索引），可以将该宏替换为它所对应的数据库迁移代码并进行编辑：

```rust
// database/migrations/2026_01_01_000000_create_workflow_tables.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("workflow_runs", |table| {
            table.string("id").length(36).primary();
            table.string("workflow");
            table.long_text("input");
            table.long_text("context");
            table.string("connection");
            table.string("queue");
            table.string("status").length(16);
            table.long_text("output").nullable();
            table.text("error").nullable();
            table.timestamp("wake_at").nullable();
            table.timestamp("leased_until").nullable();
            table.string("lease_token").length(36).nullable();
            table.timestamp("created_at");
            table.timestamp("finished_at").nullable();
            table.string("unique_key").nullable().unique();
            table.boolean("purge_data").default(false);

            table.index(["workflow", "id"]);
            table.index(["status", "wake_at"]);
            table.index("finished_at");
        })
        .await?;

    tx.schema()
        .create("workflow_steps", |table| {
            table.id();
            table.string("run_id").length(36);
            table.string("kind").length(8);
            table.string("name");
            table.string("status").length(16);
            table.integer("tries");
            table.long_text("output").nullable();
            table.text("error").nullable();
            table.timestamp("wake_at").nullable();
            table.timestamp("started_at");
            table.timestamp("finished_at").nullable();

            table.unique(["run_id", "kind", "name"]);
        })
        .await?;

    tx.schema()
        .create("workflow_waits", |table| {
            table.string("token").primary();
            table.string("run_id").length(36);
            table.integer("number").nullable();
            table.timestamp("resumed_at").nullable();

            table.index("run_id");
        })
        .await?;

    tx.schema()
        .create("workflow_resumes", |table| {
            table.string("run_id").length(36);
            table.string("token");
            table.big_integer("number");
            table.long_text("value");
            table.timestamp("created_at");

            table.primary(["run_id", "token", "number"]);
        })
        .await?;

    tx.schema()
        .create("workflow_attributes", |table| {
            table.string("run_id").length(36);
            table.string("name");
            table.string("value");

            table.primary(["run_id", "name"]);
            table.index(["name", "value"]);
        })
        .await
}
```

要将这些数据表存储在独立的数据库连接上，请设置 `DB_WORKFLOW_CONNECTION`。

<a id="choosing-a-store" name="choosing-a-store"></a>
### 选择存储

默认情况下，Laravel 会将工作流运行存储在 `database` 存储中，并在测试环境中切换为 `memory` 存储，从而使工作流测试无需依赖数据库表。设置 `WORKFLOW_STORE` 可选择其他存储。由于 `memory` 存储会在进程退出时丢失所有状态，切勿在生产环境中使用它。

你可以在 `src/config/workflow.rs` 中定义额外的存储，例如指向另一个连接的数据库存储，或由扩展包提供的自定义存储：

```rust
// src/config/workflow.rs
use laravel::config::workflow::{DatabaseStore, Workflow};
use laravel::config::{self, Env};

#[config::section]
fn workflow(env: &Env) -> Workflow {
    let mut workflow = Workflow::from_env(env);

    workflow.add_store("database", DatabaseStore::new().connection("workflows"));

    workflow
}
```

<a id="defining-workflows" name="defining-workflows"></a>
## 定义工作流

与[任务](/rust/docs/0.x/queues#creating-jobs)类似，工作流是一个派生了 `Queueable` 的结构体，并配有一个带有 `#[workflow]` 标注的 `impl` 块。请将每个工作流放在 `src/workflows/` 目录下的独立文件中。

结构体的字段构成了工作流的输入。Laravel 会在运行启动时持久化这些字段，并在每次推进时向 `handle` 提供一份全新反序列化的副本。模型字段仅序列化其主键并在每次推进时重新加载，因此它们始终反映最新的数据库状态，而非运行开始时的状态。请仅在已记录的步骤内部对可变的模型列进行条件分支判断；当数据行可能在运行休眠期间发生变化时，建议优先存储 ID 而非模型。

`handle` 接收 `self` 和 `&Run`，以及任意顺序的 `Inject<T>` 服务或 `Section<T>` 配置节。它返回 `laravel::Result<T>`，其中 `T` 可以是 `()` 或任何可序列化的输出类型。

`#[workflow]` 接受两个选项：

| 选项 | 描述 |
| --- | --- |
| `name = "users.onboard"` | 为运行持久化的稳定标识符。默认使用该类型的模块路径 |
| `queue = "workflows"` | 当启动时未设置 `on_queue` 时，运行任务所使用的默认队列 |

运行中的实例会通过名称解析其对应的工作流实现，因此如果未显式指定 `name`，重命名或移动结构体会导致活跃的运行成为孤立实例。在将工作流部署到生产环境之前，请务必为其分配一个稳定的 `name`。

工作流还可以定义一个 `failed` 方法，该方法会在运行永久失败时执行一次。它接收 `&laravel::Error` 以及任意 `Inject<T>` 服务或 `Section<T>` 配置节，返回 `()` 或 `laravel::Result<()>`，并且 Laravel 会报告其返回的任何错误。由于 `failed` 会根据已存储的输入恢复工作流，因此如果模型字段对应的数据库行已被删除，该方法将不会执行。若要监听每一次失败，请监听 [`RunFailed`](#events) 事件：

```rust
use laravel::container::Inject;
use laravel::workflow::{Run, workflow};

#[workflow(name = "orders.checkout")]
impl Checkout {
    async fn handle(self, run: &Run, payments: Inject<Payments>) -> laravel::Result<()> {
        run.step("charge card", payments.charge(self.order_id)).await?;

        Ok(())
    }

    async fn failed(self, error: &laravel::Error, slack: Inject<Slack>) {
        slack.alert(format!("checkout {} failed: {error}", self.order_id)).await;
    }
}
```

<a id="starting-runs" name="starting-runs"></a>
## 启动运行

`#[workflow]` 会生成一个类似于任务 `dispatch` 的 `start` 方法。`await` 该方法会持久化此次运行、将其首次推进推入队列，并返回 `RunId`：

```rust
use laravel::prelude::*;

use crate::workflows::OnboardUser;

pub async fn store(user: User) -> laravel::Result<Redirect> {
    OnboardUser { user_id: user.id }.start().await?;

    Ok(Redirect::to("/dashboard"))
}
```

你可以将运行的任务路由到指定的队列连接或队列，也可以延迟其启动时间。在启动时选择的连接和队列将适用于该运行的整个生命周期：

```rust
use laravel::time::ToSpan;

let run_id = OnboardUser { user_id: user.id }
    .start()
    .on_connection("redis")
    .on_queue("workflows")
    .delay(1.hours())
    .await?;
```

与[分发任务](/rust/docs/0.x/queues#database-transactions)一样，在 `db::transaction` 内部启动工作流会等待事务提交后才生效，并在事务回滚时被丢弃。Laravel 会捕获当前的[上下文（Context）值](/rust/docs/0.x/context)（例如当前活跃租户），并在每次推进时恢复它们。

<a id="starting-a-run-once" name="starting-a-run-once"></a>
### 仅启动一次运行

重复的表单提交或重复的 Webhook 可能会两次触发同一个工作流。为防止重复运行，可以向 `unique` 传入一个唯一键。如果已有活跃运行持有该键，`start` 将返回现有的运行，而不会创建新的运行：

```rust
use laravel::prelude::*;
use laravel::workflow::Started;

pub async fn submit(Params(expense_id): Params<i64>) -> laravel::Result<Redirect> {
    let started = ApproveExpense { expense_id }
        .start()
        .unique(format!("expenses.{expense_id}"))
        .await?;

    if let Started::Existing(run_id) = started {
        tracing::info!(%run_id, "the expense is already waiting for approval");
    }

    Ok(Redirect::to("/expenses"))
}
```

唯一性启动会返回 `Started::New(run_id)` 或 `Started::Existing(run_id)`。如果你只想获取 `RunId` 而不想对枚举变体进行模式匹配，可以调用 `started.id()`。一旦运行完成、失败或被取消，它就会释放其持有的键，因此在报销被拒绝后重新提交将会启动一个新的运行。在 `db::transaction` 内部，`start` 会返回 `Started::Pending`，并在事务提交时检查唯一性。

<a id="attributes" name="attributes"></a>
### 属性

属性可以为运行附加可搜索的元数据，例如所属租户或当前阶段。你可以使用 `workflow:list --attribute` 按属性进行过滤，并通过 `workflow:show` 或 `RunInfo::attributes()` 查看它们。启动运行时可以设置初始属性：

```rust
let run_id = OnboardUser { user_id: user.id }
    .start()
    .attribute("tenant", "acme")
    .attribute("plan", "pro")
    .await?;
```

你也可以随着工作流的推进更新属性，这样运维人员无需查看各个具体步骤即可了解运行的当前阶段。对于同一名称，后续的赋值会覆盖先前的值：

```rust
run.step("charge card", self.charge_card()).await?;
run.set_attribute("phase", "shipping");
```

每当一次推进因休眠、等待、完成或失败而结束时，属性都会被持久化。重放时会按相同顺序重新应用这些属性，而不会产生额外的写入操作。

请保持属性值简短且不包含敏感信息，因为它们会在整个运行生命周期内持续存储。

<a id="deleting-a-runs-data" name="deleting-a-runs-data"></a>
### 删除运行数据

工作流运行会保留其输入、步骤输出以及最终输出，直到通过 `workflow:prune` 将其清除。对于处理敏感数据（例如银行账户详情）的工作流，可以链式调用 `purge_when_finished`，以便在运行完成、失败或被取消后立即擦除这些负载数据：

```rust
let run_id = VerifyBankAccount { account_id }
    .start()
    .purge_when_finished()
    .await?;
```

该运行仍会保留其 ID、状态、属性以及步骤名称和时间戳，因此 `workflow:list` 和 `workflow:show` 仍会显示它，并在输入位置展示 `<data deleted>`。此时 `RunInfo::purged()` 会返回 `true`，`output()` 会返回 `None`，因此请务必在步骤内部持久化任何需要保留的工作流输出。已擦除数据的失败运行无法重试。

<a id="steps" name="steps"></a>
## 步骤

`run.step(name, work)` 会执行一次 `work`，并将结果持久化在 `name` 下。该工作可以是任何返回 `laravel::Result<T>`（其中 `T` 可序列化）的 Future，例如工作流结构体上的异步方法或内联异步块：

```rust
let receipt = run.step("charge card", self.charge_card()).await?;

let total = run
    .step("total the order", async {
        let order = Order::find_or_fail(self.order_id).await?;

        order.total().await
    })
    .await?;
```

传入该 Future 时不要对其进行 await。仅当该步骤尚未被记录时，Laravel 才会 await `work`；在后续推进中，它会立即返回已存储的结果。

步骤名称用于在重放过程中标识已记录的结果，也会显示在 `workflow:show` 中，并允许测试对单个步骤进行打桩（stub）。每次运行中的每个步骤名称都必须唯一，因此在循环中调用步骤时请包含用于区分的索引或键：

```rust
for day in [1, 3, 7] {
    run.sleep(day.days()).await?;
    run.step(format!("send reminder {day}"), self.send_reminder(day)).await?;
}
```

<a id="retries-and-timeouts" name="retries-and-timeouts"></a>
### 重试与超时

默认情况下，失败的步骤最多会重试三次，退避时间分别为 10 秒和 1 分钟。Panic 也会计为失败尝试。你可以自定义步骤的重试次数、退避策略和超时时间：

```rust
let receipt = run
    .step("charge card", self.charge_card())
    .tries(5)
    .backoff([10.seconds(), 1.minutes(), 10.minutes()])
    .timeout(30.seconds())
    .await?;
```

在每次退避延迟期间，运行都会暂停，因此不会占用工作进程等待。当 `backoff` 为列表时，剩余的重试次数将重复使用列表中的最后一个时长。

某些外部失败会告知你何时重试，例如 API 返回 `Retry-After` 响应头。返回 `workflow::retry_after(when, error)` 即可使用指定的时间跨度或时间戳覆盖该步骤的退避时间。该重试仍会计入步骤的 `tries` 次数中：

```rust
use laravel::http::client;
use laravel::prelude::*;
use laravel::workflow;

#[derive(Debug, thiserror::Error)]
#[error("the CRM is busy")]
struct CrmBusy;

async fn sync_contacts(&self) -> laravel::Result<()> {
    let response = client::post("https://crm.example.com/contacts/sync").await?;

    if response.status() == StatusCode::TOO_MANY_REQUESTS {
        let seconds: i64 = response
            .header("retry-after")
            .and_then(|seconds| seconds.parse().ok())
            .unwrap_or(60);

        return Err(workflow::retry_after(seconds.seconds(), CrmBusy));
    }

    Ok(())
}
```

如果工作进程在步骤完成外部操作之后、Laravel 记录其结果之前崩溃，该步骤将会再次运行，因此请将步骤设计为幂等的。在步骤内部，`workflow::current_step()` 会返回当前活跃的步骤句柄，其 `key()` 在多次重试之间会以确定性方式组合运行 ID 与步骤名称。将 `step.key()` 作为幂等键传递给支付网关或外部 API，可以防止产生重复的副作用：

```rust
use serde_json::json;

async fn charge_card(&self) -> laravel::Result<()> {
    let step = workflow::current_step();

    client::post("https://payments.example.com/charges")
        .header("Idempotency-Key", step.key())
        .json(json!({ "order_id": self.order_id }))
        .await?;

    Ok(())
}
```

你还可以检查 `step.attempt()` 来获取从 1 开始计数的尝试次数，例如在最后一次重试时调整行为。
<a id="permanent-step-failures" name="permanent-step-failures"></a>
### 永久性步骤失败

若要让某个步骤立即失败而不再重试（例如银行拒绝了银行卡扣款），可使用 `workflow::fatal` 包装该错误：

```rust
use laravel::workflow;

async fn charge_card(&self) -> laravel::Result<Receipt> {
    self.gateway.charge(self.order_id).await.map_err(workflow::fatal)
}
```

当步骤耗尽重试次数或返回 `fatal` 时，`run.step(..).await` 会解析为包含步骤名称和最终错误的 `workflow::StepFailed` 错误。使用 `?` 将其向上传播即可使该运行失败。在后续的每一次重放中，该步骤都会返回这一已记录的错误，从而确保错误处理和分支逻辑在各次重放中保持一致。

你可以直接用纯 Rust 代码表达补偿事务。例如，旅行预订工作流可以在酒店预订失败时取消航班：

```rust
let flight = run.step("book flight", self.book_flight()).await?;

if let Err(error) = run.step("book hotel", self.book_hotel()).await {
    run.step("cancel flight", self.cancel_flight(&flight)).await?;

    return Err(error);
}
```

`"cancel flight"` 是一个普通的工作流步骤，因此 Laravel 会像处理 `"book flight"` 和 `"book hotel"` 一样对其进行重试并记录结果。

<a id="parallel-steps" name="parallel-steps"></a>
### 并行步骤

使用 `task::try_join!` 可以在当前工作进程上并发执行多个步骤。如果其中某个步骤永久失败，`task::try_join!` 会取消其余步骤并返回该错误：

```rust
use laravel::task;

let (projects, teammates) = task::try_join!(
    run.step("count projects", self.count_projects()),
    run.step("count teammates", self.count_teammates()),
)?;
```

若要将工作扇出分发给多个队列工作进程并等待所有任务完成，请在启动工作流时先[认领](#early-resumes)完成令牌，以防止执行过快的批处理在 `wait_for` 运行前就已完成；随后派发一个[任务批处理](/rust/docs/0.x/queues#job-batches)，在其 `finally` 回调中携带批处理是否成功的结果调用 [`workflow::resume`](#waiting-and-resuming)，并通过 `run.wait_for` 暂停工作流：

```rust
use laravel::queue::{self, Batch, callback};
use laravel::workflow::{self, Run};

#[callback]
async fn batch_finished(token: String, batch: &Batch) -> laravel::Result<()> {
    workflow::resume(token, batch.failed_jobs() == 0).await?;

    Ok(())
}

// Claim the token before starting so early completions are buffered:
// ImportContacts { import_id, chunks }
//     .start()
//     .claim(format!("imports.{import_id}.done"))
//     .await?;

async fn handle(self, run: &Run) -> laravel::Result<()> {
    let token = format!("imports.{}.done", self.import_id);

    run.step("dispatch batch", async {
        let jobs = self.chunks.iter().cloned().map(|rows| ImportCsv { rows });

        queue::batch(jobs).finally(batch_finished(token.clone())).await?;

        Ok(())
    })
    .await?;

    let succeeded = run.wait_for::<bool>(&token).await?;

    if !succeeded {
        return Err(laravel::Error::msg("one or more import jobs failed"));
    }

    run.step("mark import complete", self.mark_complete()).await?;

    Ok(())
}
```

<a id="rules-for-handle" name="rules-for-handle"></a>
## `handle` 的编写规则

由于 `handle` 在每次推进时都会从头重放，因此必须遵循确定性的控制流。Laravel 会在力所能及的范围内强制执行这些规则，一旦违规便会以描述性错误信息使该运行失败：

- **所有 I/O 操作必须在步骤内执行。** 在步骤之外执行数据库查询或 HTTP 调用可能会在重放时返回不同的结果。如果 `handle` 等待了除 `&Run` 上的操作以外的任何异步操作，运行就会失败并报告它最后通过的步骤。
- **仅依据工作流输入以及已记录的步骤、休眠或等待结果进行分支判断。** 请在步骤内部读取当前时间和随机值。`run.id()` 和 `run.started_at()` 在重放过程中具有确定性，可在任意位置安全调用。
- **确保同一次运行内的步骤名称和等待令牌保持唯一。** 重复使用步骤名称或等待令牌会导致运行失败，通过两个独立的 `Inbox` 句柄读取同一个收件箱令牌也是如此。
- **避免在步骤周围使用 `task::select!` 或派生任务。** 被取消的分支会在步骤中途停止，并在下一次推进时重新启动。若要在一段时间后使等待超时，请在 `wait_for` 上链式调用 `.timeout(..)`，而不要将其与 `run.sleep` 组合放进 `task::select!` 中。

<a id="changing-a-workflow-with-runs-in-flight" name="changing-a-workflow-with-runs-in-flight"></a>
### 在有运行进行时修改工作流

由于工作流可能会休眠或等待数天之久，你经常需要在现有运行仍在进行时部署工作流变更。当休眠中的运行唤醒时，Laravel 会执行你新部署的 `handle` 方法，并将每一次 `run.step` 调用与该运行已记录的步骤名称进行匹配。这使得在大多数情况下增删步骤都是安全的，但重命名步骤或更改已存储的返回类型则需要格外小心：

| 变更 | 对进行中运行的影响 |
| --- | --- |
| 添加步骤 | 执行到该位置时运行新步骤 |
| 移除步骤 | 忽略此前已记录的结果 |
| 重命名步骤 | 以新名称再次执行该步骤，因此应避免重命名带有副作用的步骤 |
| 更改步骤的输出类型 | 除非已存储的 JSON 仍能反序列化，否则将报错并指出该步骤名称；请使用 `#[serde(default)]` 和 `#[serde(alias)]` |
| 重写流程 | 引入一个新的工作流结构体，并保留旧结构体直至现有运行全部结束 |

<a id="sleeping" name="sleeping"></a>
## 休眠

调用 `run.sleep` 可将运行挂起一段时间，或调用 `run.sleep_until` 等待至指定的 `Timestamp` 或 `ZonedDateTime`。连续的休眠会自动编号，在 `workflow:show` 中显示为 `sleep 1`、`sleep 2` 等，不过你也可以使用 `named` 为任意休眠指定名称：

```rust
use laravel::time::ToSpan;

run.sleep(3.days()).await?;

run.sleep(1.hours()).named("trial grace period").await?;

run.sleep_until(self.trial_ends_at).await?;
```

由于休眠是通过延迟队列任务实现的，因此需要支持延迟的队列连接。SQS FIFO 队列不支持延迟，而 `sync` 连接会立即执行任务，并在第一次休眠处暂停，直到测试或 `workflow:recover` 推进该运行。

<a id="waiting-and-resuming" name="waiting-and-resuming"></a>
## 等待与恢复

`run.wait_for::<T>(token)` 会挂起当前运行，直到应用程序的其他部分通过 `workflow::resume(token, value)` 传递一个值。例如，下面这个工作流会暂停运行，直到经理批准或拒绝一笔报销：

```rust
use laravel::workflow::{Run, workflow};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
pub enum Decision {
    Approved,
    Rejected { reason: String },
}

#[workflow]
impl ApproveExpense {
    async fn handle(self, run: &Run) -> laravel::Result<()> {
        run.step("ask the manager", self.ask_manager()).await?;

        let decision = run
            .wait_for::<Decision>(format!("expenses.{}.decision", self.expense_id))
            .await?;

        match decision {
            Decision::Approved => run.step("pay out", self.pay_out()).await,
            Decision::Rejected { reason } => {
                run.step("notify the employee", self.reject(&reason)).await
            }
        }
    }
}
```

当运行到达 `wait_for` 时，它会认领 `expenses.42.decision` 的所有权，直至该运行完成、失败或被取消。在此示例中，审批邮件链接到一个路由，其处理器会恢复处于等待状态的运行：

```rust
use laravel::prelude::*;
use laravel::workflow::{self, Resumed};

pub async fn approve(Params(expense_id): Params<i64>) -> laravel::Result<Redirect> {
    let resumed =
        workflow::resume(format!("expenses.{expense_id}.decision"), Decision::Approved).await?;

    if resumed == Resumed::NotFound {
        return Ok(
            Redirect::to("/expenses")
                .with("status", "This expense was already decided."),
        );
    }

    Ok(Redirect::to("/expenses"))
}
```

当某个活跃运行拥有该令牌并收到值时，`workflow::resume` 会返回 `Resumed::Delivered`；当没有活跃运行拥有该令牌时，则会返回 `Resumed::NotFound`（不会存储任何内容，因此对已审批报销的重复点击不会意外恢复未来的运行）。在 `db::transaction` 内部，`workflow::resume` 会将投递推迟到事务提交时执行，并返回 `Resumed::Pending`。

等待令牌只是一个标识符，而非密钥。任何能够访问该路由的人都可以恢复该运行，因此请使用授权[策略](/rust/docs/0.x/authorization)（例如检查已登录用户是否负责管理该笔报销）或[签名 URL](/rust/docs/0.x/urls#signed-urls) 对其加以保护。

由于像 `expenses.42.decision` 这样按记录划分的令牌始终路由到该报销当前活跃的运行，因此在旧标签页中一直打开未关的审批页面仍可能对较新的运行做出裁决。如果某个页面应当只恢复渲染它的那一次特定运行，请在令牌中包含 `run.id()`，并在表单或链接中传递该令牌（或使用[恢复 URL](#resume-urls)，它会自动为你嵌入该令牌）：

```rust
let token = format!("expenses.{}.decision.{}", self.expense_id, run.id());

let decision = run.wait_for::<Decision>(token).await?;
```

同一时间只能有一个活跃运行拥有指定令牌；如果第二个运行对已被另一个活跃运行占有的令牌调用 `wait_for`，则第二个运行会失败并报错指出当前持有者。请在令牌中包含记录的 ID，并且当某条记录同一时间只应有一个活跃运行时，使用[唯一启动](#starting-a-run-once)。

链式调用 `.timeout(span)` 会将等待的返回类型更改为 `Option<T>`，如果在收到恢复值之前超时时间已过，则返回 `None`：

```rust
let decision = run
    .wait_for::<Decision>(format!("expenses.{}.decision", self.expense_id))
    .timeout(3.days())
    .await?;
```

若要在恢复前检查等待中的运行（例如检查其属性），请调用 `workflow::waiting_for(token)`。它会为当前在该令牌上挂起的运行返回 `Some(RunInfo)`，若无运行处于等待状态则返回 `None`（包括已经[认领](#early-resumes)该令牌但尚未到达 `wait_for` 的运行）：

```rust
let waiting = workflow::waiting_for(format!("expenses.{expense_id}.decision")).await?;

if let Some(run) = waiting {
    // Check run.attributes() before resuming...
}
```

<a id="early-resumes" name="early-resumes"></a>
### 提前恢复

有时恢复请求会在工作流到达 `wait_for` 之前到达。例如，某个步骤可能请求支付网关对银行卡扣款，而支付网关的 Webhook 可能会在该步骤完成且工作流推进到 `run.wait_for` 之前就请求到了你的应用程序。由于此时尚无运行拥有该令牌，`workflow::resume` 会返回 `Resumed::NotFound`。

若要为某次运行缓冲提前到达的恢复请求，请在启动该运行时认领令牌。该运行会立即拥有该令牌，在其到达 `wait_for` 之前发送的任何值都会进入队列并按顺序投递：

```rust
let run_id = ChargeOrder { order_id }
    .start()
    .claim(format!("orders.{order_id}.charged"))
    .await?;
```

如果另一个活跃运行已经拥有该令牌，则启动运行将会失败。你可以为运行将要等待的每个令牌链式调用 `claim`。

如果你在启动时并不知道令牌，请在 `workflow::resume` 返回 `Resumed::NotFound` 时让 Webhook 处理器返回非 2xx 状态码，以便服务提供方在运行进入等待状态后重试。[Webhook URL](#webhook-urls) 会自动通过响应 `404 Not Found` 来实现这一点。在自定义路由处理器中，请对结果进行模式匹配：

```rust
use laravel::prelude::*;
use laravel::workflow::{self, Resumed};

pub async fn charged(
    Params(order_id): Params<i64>,
    Json(charge): Json<Charge>,
) -> StatusCode {
    match workflow::resume(format!("orders.{order_id}.charged"), charge).await {
        Ok(Resumed::NotFound) => StatusCode::NOT_FOUND,
        Ok(_) => StatusCode::ACCEPTED,
        Err(_) => StatusCode::INTERNAL_SERVER_ERROR,
    }
}
```

<a id="typed-tokens" name="typed-tokens"></a>
### 类型化令牌

使用字符串令牌时，工作流与恢复它的处理器之间是解耦的，因此无法阻止处理器发送错误的类型并导致运行时的反序列化失败。你可以定义一个返回 `workflow::Token<T>` 的辅助函数，使双方在编译期共享相同的令牌字符串和负载类型：

```rust
use laravel::workflow::Token;

pub fn decision(expense_id: i64) -> Token<Decision> {
    Token::new(format!("expenses.{expense_id}.decision"))
}
```

随后工作流无需指定 turbofish 即可等待，且处理器会针对 `Decision` 进行类型检查：

```rust
// In the workflow...
let decided = run.wait_for(decision(self.expense_id)).await?;

// In the route's handler...
workflow::resume(decision(expense_id), Decision::Approved).await?;
```

任何接受令牌的地方仍然支持普通字符串。`Token<T>` 会序列化为其底层的字符串，因此你可以将其存储在模型或工作流结构体上。

<a id="resume-urls" name="resume-urls"></a>
### 恢复 URL

当某个路由仅用于恢复工作流时（例如上面的 `approve` 处理器），Laravel 可以通过两种风格为你生成签名 URL。

`workflow::resume_url(token, value)` 返回一个 `ResumeUrl`，表示嵌入了固定负载的签名链接，例如邮件中的“批准”按钮。`ResumeUrl` 实现了 `Display` 和 `Serialize`，因此你可以调用 `.to_string()`，或直接将其传入 Mailable 类、模板或 JSON 负载中：

```rust
use laravel::mail;
use laravel::time::ToSpan;
use laravel::workflow;

let token = format!("expenses.{}.decision", self.expense_id);

run.step("email the manager", async {
    let approval_url = workflow::resume_url(&token, Decision::Approved)?
        .expires(3.days())
        .to_string();

    mail::to(&self.manager_email)
        .send(ApproveExpenseMail { approval_url })
        .await
})
.await?;

let decision = run.wait_for::<Decision>(&token).await?;
```

<a id="webhook-urls" name="webhook-urls"></a>
#### Webhook URL

`workflow::webhook_url(token)` 会生成一个签名回调 URL，外部服务可以向该 URL POST JSON 数据以恢复你的工作流。例如，在下面的步骤中，我们将已上传收据的 URL 连同一个签名回调 URL 发送给外部收据扫描服务，然后暂停工作流，直到扫描器通过 POST 回传以美分为单位的扫描总额：

```rust
use laravel::http::client;
use serde::Deserialize;
use serde_json::json;

#[derive(Deserialize)]
pub struct Scan {
    pub total_cents: i64,
}

let token = format!("expenses.{}.scan", self.expense_id);

run.step("request receipt scan", async {
    let callback_url = workflow::webhook_url(&token)?.to_string();

    client::post("https://scanner.example.com/scans")
        .json(json!({ "receipt_url": self.receipt_url, "callback_url": callback_url }))
        .ensure_successful()
        .await?;

    Ok(())
})
.await?;

let scan = run.wait_for::<Scan>(&token).await?;
```

请求体不是有效 JSON 的 Webhook 请求会收到 `400` 响应，同时运行继续保持等待。默认情况下，工作流会在下一次推进时将请求体解码为 `T`，如果模式不匹配则会使该运行失败。
<a id="customizing-the-resume-response" name="customizing-the-resume-response"></a>
#### 自定义响应

默认情况下，Laravel 会自动处理这些 URL 的请求，并响应 `202 Accepted`（当没有活跃的运行实例拥有该令牌时，则返回 `404 Not Found`）。如果你想改为返回自定义视图、JSON 载荷或重定向，可以在其后链式调用 `respond`，传入你的路由处理器之一及其参数，并将 `workflow::Resume<T>` 作为该处理器的最后一个参数接收：

```rust
use laravel::prelude::*;
use laravel::view::View;
use laravel::workflow::{self, Resume, Resumed};

pub async fn decided(
    Params(expense_id): Params<i64>,
    resume: Resume<Decision>,
) -> View {
    let approved = matches!(resume.value, Decision::Approved);
    let already_decided = resume.outcome == Resumed::NotFound;

    view(
        "expenses.decided",
        data! {
            expense_id => expense_id,
            approved => approved,
            already_decided => already_decided,
        },
    )
}
```

```rust
let approval_url = workflow::resume_url("expenses.42.decision", Decision::Approved)?
    .expires(3.days())
    .respond(expenses::decided, 42)?;
```

提取 `Resume<T>` 会在你的处理器运行之前验证签名、恢复工作流，并提供解码后的载荷。无效或过期的签名会直接返回 `403`，而不会调用处理器。如果没有未完成的运行实例拥有该令牌（例如用户在运行结束后再次点击该链接），`resume.outcome` 的值将为 `Resumed::NotFound`。未提取 `Resume<T>` 的路由在使用 `respond` 时将无法通过编译。路由中间件会在此之前运行，因此附加 `Authenticate` 可确保只有已登录的用户才能恢复该运行实例。

由于签名只能证明该 URL 是由 Laravel 生成的，而不能证明打开它的人的身份，因此任何拥有该链接的人（包括自动化的邮件链接扫描器）都可以触发它。对于敏感的审批操作，请使用 `Authenticate` 保护该路由，或者链接到一个在提交表单时再调用 `workflow::resume` 的确认页面。

<a id="inboxes" name="inboxes"></a>
### 收件箱

`run.wait_for` 只等待单个值，而 `run.inbox_for::<T>(token)` 则允许工作流在一段时间内接收多条消息。每次调用 `next()` 都会挂起当前运行，直到该令牌上收到下一条消息，并按消息到达的顺序进行投递。

例如，假设一笔大额费用需要两位不同经理的签字批准。下面的工作流会通知审批人，并循环处理传入的 `Vote` 消息：只要有任何人投反对票就立即拒绝该费用；一旦有两位不同的经理投赞成票就批准；如果两次投票之间相隔超过五天则过期：

```rust
use std::collections::HashSet;

use laravel::queue::Queueable;
use laravel::time::ToSpan;
use laravel::workflow::{Run, workflow};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
pub struct Vote {
    pub approver_id: i64,
    pub approve: bool,
}

#[derive(Serialize, Deserialize)]
pub enum Outcome {
    Approved,
    Rejected,
    Expired,
}

#[derive(Queueable)]
pub struct ApproveLargeExpense {
    pub expense_id: i64,
}

#[workflow]
impl ApproveLargeExpense {
    async fn handle(self, run: &Run) -> laravel::Result<Outcome> {
        let mut votes = run.inbox_for::<Vote>(format!("expenses.{}.votes", self.expense_id));

        run.step("ask the approvers", self.ask_approvers()).await?;

        let mut approvers = HashSet::new();

        while let Some(vote) = votes.next().timeout(5.days()).await? {
            if !vote.approve {
                return Ok(Outcome::Rejected);
            }

            approvers.insert(vote.approver_id);

            if approvers.len() == 2 {
                return Ok(Outcome::Approved);
            }
        }

        Ok(Outcome::Expired)
    }
}
```

每位审批人的投票都在路由处理器中通过 `workflow::resume(format!("expenses.{expense_id}.votes"), vote)` 投递。当你的代码返回或使用 `break` 跳出时，或者当 `.timeout(span)` 超时且 `next()` 返回 `None` 时，循环就会退出。

一旦某次读取超时，Laravel 会记录该超时状态，从而让执行能够正常继续运行循环之后的任何步骤；即使之后有延迟消息到达，重放也会在同一点退出循环。由于超时是针对每次读取生效的，因此在超时后再次调用 `next()` 会继续监听，并接收随后到达的任何消息，而不会跳过它们。

你还可以为收件箱令牌构建[恢复和 Webhook URL](#resume-urls)。由于每次请求都会追加一条新消息，点击链接两次会发送两张选票，因此请像上面代码中的 `HashSet` 那样按审批人 ID 去重，而不要直接统计原始消息数量。

与 `wait_for` 一样，首次调用 `next()` 会为当前运行认领该令牌，之后收件箱会投递发送到该令牌的每条消息，包括运行正忙于执行某个步骤期间到达的消息。若要保留在首次读取之前发送的消息，请[在开始时认领令牌](#early-resumes)。由于每次推进时都会重放消息，单个运行实例从同一个收件箱中最多只能读取 1,000 次，超过该次数将会失败。

<a id="inspecting-and-cancelling-runs" name="inspecting-and-cancelling-runs"></a>
## 检查与取消运行

`workflow::find` 根据 ID 加载一个运行实例，返回其状态、步骤以及输出或错误。`RunInfo` 实现了 `Serialize`，因此处理器可以直接将其作为 JSON 返回，用于构建进度页面：

```rust
use laravel::prelude::*;
use laravel::workflow::{self, RunId, RunInfo};

pub async fn show(Params(run_id): Params<RunId>) -> laravel::Result<Json<RunInfo>> {
    let run = workflow::find(run_id).await?.or_abort(404)?;

    Ok(Json(run))
}
```

`RunInfo` 提供了 `status()`、包含尝试次数和耗时信息的 `steps()`、`output::<T>()`、`error()`、`attributes()` 以及 `waiting_for()`。在等待记录上，`timed_out()` 用于区分已超时的等待和已恢复的等待。

调用 `workflow::cancel(run_id)` 可以停止活跃的运行并派发 `RunCancelled` 事件，其行为与 `workflow:cancel` 命令一致。当前正在执行的任何步骤都会完成，之后不会再启动新的步骤。你还可以选择附带一个原因，该原因会显示在 `workflow:show`、`RunInfo::error()` 以及 `RunCancelled` 事件中：

```rust
workflow::cancel(run_id).reason("the customer closed their account").await?;
```

`RunId` 是一个 UUID，可直接作为 `uuid` 数据库列进行绑定和解码，因此你可以将它存储在模型上，以便日后跟踪或检查运行实例。在你的数据库迁移中添加一个 `table.uuid("onboarding_run_id").nullable()` 列，然后在模型中添加一个 `RunId` 字段：

```rust
use laravel::model::{model, update};
use laravel::workflow::{self, RunId};

#[model]
pub struct User {
    pub id: i64,
    pub onboarding_run_id: Option<RunId>,
}

// When starting the workflow...
let run_id = OnboardUser { user_id: user.id }.start().await?;

update!(user { onboarding_run_id: Some(run_id) }).await?;

// Later, when inspecting or cancelling the run...
if let Some(run_id) = user.onboarding_run_id {
    let run = workflow::find(run_id).await?;
}
```

<a id="commands" name="commands"></a>
### 命令

| 命令 | 说明 |
| --- | --- |
| `workflow:list` | 按最新优先的顺序列出运行实例。可使用 `--status=failed`、`--name=users.onboard` 和 `--attribute tenant=acme` 进行过滤 |
| `workflow:show {id}` | 显示运行实例的输入、状态、属性、输出或错误，以及每个步骤的尝试次数、耗时和错误信息 |
| `workflow:retry {id}` | 从失败的步骤恢复失败的运行实例，同时保留之前已记录的步骤并重置该步骤的重试次数 |
| `workflow:cancel {id}` | 取消活跃的运行实例。可传入 `--reason="..."` 记录取消原因 |
| `workflow:recover` | 将睡眠、超时、重试或恢复时间已到但缺少待处理唤醒任务的运行实例重新入队 |
| `workflow:prune` | 移除结束时间超过 24 小时的运行实例及其步骤和恢复值。可使用 `--hours=72` 自定义保留时长 |

向 `workflow:list` 或 `workflow:show {id}` 传入 `--json` 可输出单行 JSON，适用于脚本和监控面板。

当不传入 ID 调用时，`workflow:cancel` 会匹配符合 `--status`、`--name` 和 `--attribute` 条件的未完成运行实例，上限由 `--limit` 控制（默认为 50）。除非传入 `--force`，否则它会提示确认：

```shell
laravel workflow:cancel --attribute tenant=acme --reason="the tenant closed their account"
```

由于唤醒操作是作为延迟队列任务调度的，如果在持久化运行实例和将唤醒任务入队之间工作进程发生崩溃，或者队列被清空，都可能导致运行实例滞留。请在 `src/console/mod.rs` 中[调度](/rust/docs/0.x/scheduling) `workflow:recover` 和 `workflow:prune`，以恢复滞留的运行实例并保持工作流数据表整洁：

```rust
use laravel::schedule::{self, Schedule};

#[schedule::tasks]
fn schedule(schedule: &mut Schedule) {
    schedule.command("workflow:recover").every_five_minutes();
    schedule.command("workflow:prune").daily();
}
```

<a id="events" name="events"></a>
## 事件

Laravel 会从 `laravel::workflow::events` 派发[事件](/rust/docs/0.x/events)：当工作流完成时派发 `RunCompleted`，在永久失败及其 `failed` 钩子执行后派发 `RunFailed`，在运行被取消时派发携带 `reason` 的 `RunCancelled`。失败的运行实例也会报告给你的错误处理器。运行启动时捕获的任何[上下文（Context）值](/rust/docs/0.x/context)（例如当前活跃租户），都会在你的[监听器](/rust/docs/0.x/events#defining-listeners)执行前恢复，以便日志条目自动包含这些值：

```rust
use laravel::event::{Event, listener};
use laravel::workflow::events::RunFailed;

#[listener]
pub async fn log_failed_workflow(event: Event<RunFailed>) {
    tracing::error!(run = %event.run_id, error = %event.error, "A workflow run failed");
}
```

每次推进运行实例时，Laravel 都会创建一个以工作流命名的[链路追踪（tracing）](/rust/docs/0.x/tracing) span，例如 `workflow users.onboard`。每次步骤尝试都会创建一个子 span，例如 `step charge card`，用于记录运行 ID、步骤名称和尝试次数。发生错误时，这两个 span 都会被标记为失败；启动或恢复运行实例会延续调用方的链路追踪，从而使触发该工作流的 HTTP 请求与工作流的执行出现在同一条链路中。

<a id="writing-a-store" name="writing-a-store"></a>
## 编写存储驱动

要在其他后端（例如 DynamoDB）中持久化工作流运行实例，请实现 `laravel::workflow::store::Store`。Laravel 会处理重放编排、步骤重试、序列化以及任务派发，因此自定义存储只需要处理持久化与原子性协调即可。其中有四项操作必须是原子的：使用新的 `Lease` 令牌认领运行租约、将令牌所有权分配给单个活跃运行实例、对追加到令牌所有者队列中的值进行编号，以及将等待与待处理的恢复请求进行匹配。每次推进期间的写操作（`record`、`wait`、`stop_waiting`、`set_attributes`、`renew` 和 `release`）都会接收该 `Lease`，且当该租约不再活跃时，必须在不修改状态的情况下拒绝写入。当没有活跃的运行实例拥有某个令牌时，`resume` 必须丢弃该值而不是将其存储：

```rust
use std::collections::BTreeMap;
use std::time::Duration;

use laravel::time::Timestamp;
use laravel::workflow::RunId;
use laravel::workflow::store::{
    Claim, Created, Delivery, Entry, Filter, Lease, NewRun, Outcome, RunRecord, Store, Waited,
};

#[derive(Debug)]
pub struct DynamoSettings {
    pub table: String,
}

pub struct DynamoStore {
    table: String,
    // DynamoDB client...
}

impl DynamoStore {
    pub async fn connect(table: &str) -> laravel::Result<Self> {
        Ok(Self { table: table.to_owned() })
    }
}

impl Store for DynamoStore {
    async fn create(&self, run: NewRun) -> laravel::Result<Created> {
        // Save the run and claim `run.tokens` unless unique or token conflicts...
        Ok(Created::Saved)
    }

    async fn claim(&self, id: RunId, lease: Duration) -> laravel::Result<Claim> {
        // Acquire the lease with a fresh `Lease` token and return the run...
        Ok(Claim::Ended)
    }

    async fn record(
        &self,
        id: RunId,
        lease: &Lease,
        entry: Entry,
    ) -> laravel::Result<bool> {
        // Upsert the step, sleep, or wait entry while `lease` is active...
        Ok(true)
    }

    async fn wait(
        &self,
        id: RunId,
        lease: &Lease,
        token: &str,
        number: u32,
    ) -> laravel::Result<Waited> {
        // Claim `token`, register the wait, or return a value while `lease` is active...
        Ok(Waited::Waiting)
    }

    async fn stop_waiting(
        &self,
        id: RunId,
        lease: &Lease,
        token: &str,
    ) -> laravel::Result<bool> {
        // Clear the run's wait on `token` after a timeout while `lease` is active...
        Ok(true)
    }

    async fn resume(&self, token: &str, value: String) -> laravel::Result<Delivery> {
        // Append `value` to the token owner's queue, or discard if unowned...
        Ok(Delivery::NotFound)
    }

    async fn waiting(&self, token: &str) -> laravel::Result<Option<RunId>> {
        // Return the ID of the run currently waiting on `token`...
        Ok(None)
    }

    async fn set_attributes(
        &self,
        id: RunId,
        lease: &Lease,
        attributes: BTreeMap<String, String>,
    ) -> laravel::Result<bool> {
        // Replace the run's stored attributes while `lease` is active...
        Ok(true)
    }

    async fn renew(
        &self,
        id: RunId,
        lease: &Lease,
        duration: Duration,
    ) -> laravel::Result<bool> {
        // Extend the run's lease while `lease` is active...
        Ok(true)
    }

    async fn release(
        &self,
        id: RunId,
        lease: &Lease,
        outcome: Outcome,
        now: Timestamp,
    ) -> laravel::Result<bool> {
        // Apply `outcome`, clear the lease, and free tokens while `lease` is active...
        Ok(true)
    }

    async fn find(&self, id: RunId) -> laravel::Result<Option<RunRecord>> {
        // Load a run record by ID...
        Ok(None)
    }

    async fn entries(&self, id: RunId) -> laravel::Result<Vec<Entry>> {
        // Load all recorded entries for the run in order...
        Ok(Vec::new())
    }

    async fn list(&self, filter: Filter) -> laravel::Result<Vec<RunRecord>> {
        // Query runs matching `filter`, newest first...
        Ok(Vec::new())
    }

    async fn cancel(
        &self,
        id: RunId,
        reason: Option<String>,
        now: Timestamp,
    ) -> laravel::Result<bool> {
        // Cancel the run via `RunRecord::cancel` and release its keys...
        Ok(false)
    }

    async fn retry(&self, id: RunId, now: Timestamp) -> laravel::Result<bool> {
        // Reset a failed run to pending at `now` and clear failed entries...
        Ok(false)
    }

    async fn overdue(&self, now: Timestamp) -> laravel::Result<Vec<RunRecord>> {
        // Return runs with an expired `wake_at`, lease, or ready wait...
        Ok(Vec::new())
    }

    async fn prune(&self, before: Timestamp) -> laravel::Result<u64> {
        // Delete runs finished before `before` with their entries and values...
        Ok(0)
    }
}
```

在 `src/app.rs` 或扩展包的服务提供者中按名称注册该存储驱动：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;

impl ServiceProvider for DynamoWorkflowServiceProvider {
    fn register(&self, app: &mut Registrar) {
        app.workflow().extend("dynamodb", async |_app, definition| {
            let settings = definition.settings::<DynamoSettings>()?;

            DynamoStore::connect(&settings.table).await
        });
    }
}
```

然后配置使用该驱动的存储，并通过 `WORKFLOW_STORE=dynamodb` 选中它：

```rust
// src/config/workflow.rs
use laravel::config::workflow::{StoreConfig, Workflow};
use laravel::config::{self, Env};

#[config::section]
fn workflow(env: &Env) -> Workflow {
    let mut workflow = Workflow::from_env(env);

    workflow.add_store(
        "dynamodb",
        StoreConfig::custom("dynamodb").settings(DynamoSettings { table: "workflows".into() }),
    );

    workflow
}
```

<a id="testing" name="testing"></a>
## 测试

在测试中，Laravel 默认使用 `memory` 工作流存储和 `sync` 队列连接，因此工作流测试既不需要数据库表，也不需要运行中的工作进程。

<a id="faking-starts" name="faking-starts"></a>
### 模拟启动

当测试某个只需验证工作流已启动的路由处理器时，可以调用 `workflow::fake()` 来记录启动行为，而无需实际保存或执行它们：

```rust
use laravel::testing::prelude::*;
use laravel::workflow;

#[laravel::test]
async fn registering_starts_onboarding(app: Application) {
    let workflows = workflow::fake();

    app.post("/register")
        .json(json!({ "email": "taylor@laravel.com" }))
        .await
        .assert_redirect();

    workflows.assert_started::<OnboardUser>();
    workflows.assert_started_where::<OnboardUser>(|run| run.user_id == 1);
}
```

该模拟对象还提供了 `assert_started_times::<T>(count)` 和 `assert_nothing_started()`，并在其句柄被丢弃（drop）之前一直保持有效。

<a id="running-a-workflow-in-a-test" name="running-a-workflow-in-a-test"></a>
### 在测试中运行工作流

`app.workflow(..)` 会启动一个运行实例并推进其执行，直到完成或挂起。随后你可以使用 `app.travel` 推进时钟，并调用 `run.advance()` 来模拟工作进程唤醒该运行实例：

```rust
use laravel::mail;
use laravel::testing::prelude::*;

#[laravel::test]
async fn onboarding_sends_tips_when_user_has_no_projects(
    app: Application,
) -> laravel::Result<()> {
    let mail = mail::fake();
    let user = User::factory().create().await?;

    let run = app.workflow(OnboardUser { user_id: user.id }).await;

    mail.assert_sent::<Welcome>();
    run.assert_sleeping();

    app.travel(3.days());
    run.advance().await;

    mail.assert_sent::<GettingStartedTips>();
    run.assert_completed();

    Ok(())
}
```

返回的运行实例上还提供了更多断言方法，包括 `assert_completed`、`assert_completed_with`、`assert_failed`、`assert_failed_with(message)`、`assert_retrying(name)`、`assert_step_ran(name)`、`assert_step_not_ran(name)` 和 `assert_step_tries(name, count)`。

由于步骤具有名称，你可以在测试中直接桩模拟（stub）某个步骤的输出，而无需模拟其底层的服务：

```rust
let run = app
    .workflow(Checkout { order_id: 1 })
    .with_step("charge card", Receipt { id: "re_1".into() })
    .await;
```

被桩模拟的步骤会以零次尝试记录为已完成，因此 `run.assert_step_tries("charge card", 0)` 可以验证该桩已被使用。

<a id="testing-waits-and-resumes" name="testing-waits-and-resumes"></a>
### 测试等待与恢复

当工作流暂停在 `run.wait_for` 或 `run.inbox_for` 时，可以使用 `run.assert_waiting_for(token)` 断言等待令牌，然后调用 `run.resume(token, value)` 投递载荷并立即推进运行。这两个方法都支持普通字符串或[带类型的 `Token<T>`](#typed-tokens)：

```rust
use laravel::testing::prelude::*;

use crate::workflows::approve_expense::{ApproveExpense, Decision, decision};

#[laravel::test]
async fn approved_expenses_are_paid_out(app: Application) -> laravel::Result<()> {
    let token = decision(42);

    let run = app.workflow(ApproveExpense { expense_id: 42 }).await;

    run.assert_waiting_for(&token);

    run.resume(token, Decision::Approved)
        .await
        .assert_step_ran("pay out")
        .assert_completed();

    Ok(())
}
```

对于[收件箱](#inboxes)，请按消息到达的顺序为每条传入消息分别调用一次 `run.resume`：

```rust
use crate::workflows::approve_large_expense::{ApproveLargeExpense, Outcome, Vote};

let token = "expenses.42.votes";
let run = app.workflow(ApproveLargeExpense { expense_id: 42 }).await;

run.assert_waiting_for(token);

run.resume(token, Vote { approver_id: 1, approve: true })
    .await
    .assert_waiting_for(token);

run.resume(token, Vote { approver_id: 2, approve: true })
    .await
    .assert_completed_with(Outcome::Approved);
```

要测试在运行到达 `wait_for` 之前就已到达的[提前恢复](#early-resumes)，请在启动测试运行实例时认领该令牌：

```rust
let run = app
    .workflow(ChargeOrder { order_id: 42 })
    .claim("orders.42.charged")
    .await;
```

要测试等待的 `.timeout(..)` 分支，请将时间推进到超过超时时间，然后直接调用 `run.advance()` 而不进行恢复：

```rust
let run = app.workflow(ApproveExpense { expense_id: 42 }).await;

app.travel(4.days());
run.advance().await.assert_completed();
```
