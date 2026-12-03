# 工作流

- [简介](#introduction)
    - [运行如何推进](#how-a-run-advances)
- [安装配置](#setup)
    - [工作流数据表](#the-workflow-tables)
    - [选择存储](#choosing-a-store)
- [定义工作流](#defining-workflows)
- [启动运行](#starting-runs)
    - [单次启动运行](#starting-a-run-once)
    - [属性](#attributes)
    - [删除运行数据](#deleting-a-runs-data)
- [步骤](#steps)
    - [重试与超时](#retries-and-timeouts)
    - [永久性步骤失败](#permanent-step-failures)
    - [并行步骤](#parallel-steps)
- [`Handle` 的规则](#rules-for-handle)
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

应用程序中的某些流程可能需要持续数天而非几秒钟。引导新用户可能意味着发送欢迎邮件、等待三天，然后如果用户尚未创建项目，再发送入门提示。仅靠[队列任务](/go/docs/0.x/queues)来构建这样的流程，意味着需要串联延迟任务、在状态列中跟踪进度，并定期扫描在流程中停滞的用户。

工作流让你能够将整个流程编写为单个 Go 方法。Laravel 会将每个步骤执行一次、保存其返回值，并让该运行跨越休眠、Webhook、部署以及工作进程重启而持续推进：

```go
// workflows/onboard_user.go
package workflows

import (
	"context"
	"time"

	"go.laravel.com/workflow"
)

type OnboardUser struct {
	UserID int64 `json:"user_id"`
}

func (o OnboardUser) Handle(run *workflow.Run) error {
	if err := run.Do("send welcome email", o.sendWelcomeEmail); err != nil {
		return err
	}
	if err := run.Sleep(3 * 24 * time.Hour); err != nil {
		return err
	}
	projects, err := run.Step("count projects", o.countProjects)
	if err != nil || projects > 0 {
		return err
	}

	return run.Do("send tips", o.sendTips)
}

func (o OnboardUser) sendWelcomeEmail(ctx context.Context) error {
	// Send the welcome email...
	return nil
}

func (o OnboardUser) countProjects(ctx context.Context) (int, error) {
	// Count the user's projects...
	return 0, nil
}

func (o OnboardUser) sendTips(ctx context.Context) error {
	// Send the tips...
	return nil
}
```

<a id="how-a-run-advances" name="how-a-run-advances"></a>
### 运行如何推进

工作流运行在你现有的队列工作进程和连接上，因此无需部署任何新组件。运行的每次推进都是一个队列任务。工作进程会从头调用 `Handle`，对所有已经运行过的步骤直接返回其记录的结果，并执行第一个尚未运行的步骤。

当运行到达休眠、等待或某个步骤的重试退避期时，它会暂停挂起。该操作不会返回，工作进程会结束当前任务，Laravel 会在该运行有下一步待处理工作时将下一次推进排入队列。工作流休眠期间不会有任何工作进程处于空闲占用状态，因此一个等待两周的运行在此期间不会消耗任何资源。

<a id="setup" name="setup"></a>
## 安装配置

工作流需要运行在支持延迟任务的连接（例如 `database`、`redis` 或 `sqs`）上的[队列工作进程](/go/docs/0.x/queues#running-the-worker)。

当工作进程推进运行时，Laravel 会通过名称查找对应的工作流，因此请在你的应用中为每种工作流类型注册一个值。创建 `workflows/workflows.go`，并在其中列出你的工作流：

```go
// workflows/workflows.go
package workflows

var All = []any{
	OnboardUser{},
	ApproveExpense{},
}
```

然后在 `bootstrap/app.go` 中将该列表传递给你的应用：

```go
return laravel.Options{
	// ...
	Jobs:      jobs.All,
	Workflows: workflows.All,
}
```

<a id="the-workflow-tables" name="the-workflow-tables"></a>
### 工作流数据表

`database` 工作流存储会将运行保存在默认数据库连接上的五张表中。新建的应用尚未包含这些表，因此在启动工作流之前，请先在[数据库迁移](/go/docs/0.x/migrations)中使用 `workflow.CreateTables` 创建它们：

```go
// database/migrations/2026_01_01_000000_create_workflow_tables.go
package migrations

import (
	"context"

	"go.laravel.com/workflow"
)

func createWorkflowTables(ctx context.Context) error {
	return workflow.CreateTables(ctx)
}
```

`workflow.CreateTables` 会创建 `workflow_runs`、`workflow_steps`、`workflow_waits`、`workflow_resumes` 和 `workflow_attributes` 表及其索引。将该数据库迁移添加到 `migrations.All`，然后运行 `laravel migrate`。如需将这些表保存在其他数据库连接上，请将 `DB_WORKFLOW_CONNECTION` 设置为该连接的名称。

<a id="choosing-a-store" name="choosing-a-store"></a>
### 选择存储

默认情况下，Laravel 将工作流运行保存在 `database` 存储中，并在测试中切换为 `memory` 存储，因此你的工作流测试无需数据表。设置 `WORKFLOW_STORE` 可选择其他存储。`memory` 存储会在进程退出时丢失所有运行记录，因此切勿在生产环境中使用它。

在 `bootstrap/app.go` 的 `Register` 选项中按名称注册[你编写的存储](#writing-a-store)，然后通过 `WORKFLOW_STORE=dynamodb` 选中它：

```go
return laravel.Options{
	// ...
	Workflows: workflows.All,
	Register: func(app *laravel.Registrar) error {
		app.WorkflowStore("dynamodb", dynamo.NewStore(
			app.Env().String("DYNAMO_WORKFLOWS_TABLE", "workflows"),
		))

		return nil
	},
}
```

由于存储是通过 `WORKFLOW_STORE` 选择的，你的测试会继续使用系统为你选择的 `memory` 存储。[扩展包](/go/docs/0.x/packages)也可以采用同样的方式，在其 `Register` 方法内通过 `app.WorkflowStore` 注册存储。

<a id="defining-workflows" name="defining-workflows"></a>
## 定义工作流

与[任务](/go/docs/0.x/queues#creating-jobs)类似，工作流是一个结构体，其字段即为输入参数。它的 `Handle` 方法负责执行实际工作。将每个工作流单独放在 `workflows` 目录下的各自文件中，并在 `workflows.All` 中注册它的一个值。

`Handle` 会接收 `*workflow.Run`，其方法提供了工作流的持久化操作：步骤、休眠和等待。它返回一个错误，或者同时返回一个值和错误。返回的值即为该运行的输出，[`workflow.Find`](#inspecting-and-cancelling-runs) 和 `workflow:show` 会显示该输出。返回的错误会使该运行失败。

Laravel 会在运行启动时将工作流的字段编码为 JSON，并在每次推进时对其进行解码，因此请为这些字段添加 `json` 标签，并使其仅包含纯数据（例如 ID）。在步骤内部，请通过步骤的 `ctx` 读取你的服务和数据库，例如 `services.From(ctx)`。以下为一个完整的工作流文件示例，它会完成订单扣款、发送收据邮件，并将收据作为运行的输出返回：

```go
// workflows/checkout.go
package workflows

import (
	"context"

	"go.laravel.com/mail"
	"go.laravel.com/model"
	"go.laravel.com/workflow"

	"app/mails"
	"app/models"
	"app/services"
)

type Receipt struct {
	ChargeID string `json:"charge_id"`
}

type Checkout struct {
	OrderID int64 `json:"order_id"`
}

func (c Checkout) Handle(run *workflow.Run) (Receipt, error) {
	receipt, err := run.Step("charge card", c.chargeCard)
	if err != nil {
		return Receipt{}, err
	}

	if err := run.Do("send receipt", c.sendReceipt(receipt)); err != nil {
		return Receipt{}, err
	}

	return receipt, nil
}

func (c Checkout) chargeCard(ctx context.Context) (Receipt, error) {
	order, err := model.Find[models.Order](ctx, c.OrderID)
	if err != nil {
		return Receipt{}, err
	}

	chargeID, err := services.From(ctx).Billing.Charge(ctx, order)
	if err != nil {
		return Receipt{}, err
	}

	return Receipt{ChargeID: chargeID}, nil
}

func (c Checkout) sendReceipt(receipt Receipt) func(context.Context) error {
	return func(ctx context.Context) error {
		order, err := model.Find[models.Order](ctx, c.OrderID)
		if err != nil {
			return err
		}

		return mail.To(mail.Addr(order.Email)).Send(ctx, mails.OrderReceipt{
			Order:    order,
			ChargeID: receipt.ChargeID,
		})
	}
}
```

Laravel 会根据工作流的包路径和类型对其进行命名（例如 `app/workflows.Checkout`），并将该名称随每次运行一起存储。重命名或移动类型会导致已有的运行无法匹配到对应的工作流，因此对于日后可能会移动的工作流，请为其添加 `WorkflowName` 方法。若要将某个工作流的任务发送到专用队列，还可以一并添加 `WorkflowOptions` 方法：

```go
func (Checkout) WorkflowName() string {
	return "orders.checkout"
}

func (Checkout) WorkflowOptions() workflow.Options {
	return workflow.Options{Queue: "workflows"}
}
```

工作流还可以定义一个 `Failed` 方法，当运行彻底失败后 Laravel 会调用该方法一次，例如将订单标记为失败以便客服团队查看：

```go
func (c Checkout) Failed(ctx context.Context, err error) error {
	_, updateErr := db.Table("orders").
		WhereEq("id", c.OrderID).
		Update(ctx, db.Values{"status": "failed"})

	return updateErr
}
```

Laravel 会将 `Failed` 返回的错误上报给你的[错误报告](/go/docs/0.x/errors)。若要对所有失败的运行（而非单个工作流）作出响应，请监听 [`workflow.RunFailed`](#events)。

<a id="starting-runs" name="starting-runs"></a>
## 启动运行

要启动一次运行，请像分发任务一样将工作流传递给 `workflow.Start`。`Start` 会保存该运行、将首次推进排入队列，并返回运行的 ID：

```go
package registration

import (
	"go.laravel.com/web"
	"go.laravel.com/workflow"

	"app/models"
	"app/workflows"
)

func Store(r *web.Request) *web.Response {
	user := models.CurrentUser(r)
	if _, err := workflow.Start(r, workflows.OnboardUser{UserID: user.ID}); err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/dashboard")
}
```

你可以将该运行的任务发送到指定的队列连接或队列，或者延迟启动该运行。你在启动时选择的连接和队列将应用于该运行的整个生命周期：

```go
id, err := workflow.OnConnection("redis").
	OnQueue("workflows").
	Delay(time.Hour).
	Start(r, workflows.OnboardUser{UserID: user.ID})
```

若要在指定时间启动运行（例如当某个团队的试用期结束时），请使用 `DelayUntil`：

```go
id, err := workflow.DelayUntil(team.TrialEndsAt).
	Start(r, workflows.ConvertTrial{TeamID: team.ID})
```

在 `db.Transaction` 内部启动的运行会等待事务提交后才启动；如果事务回滚，则根本不会启动，这与[分发任务](/go/docs/0.x/queues#jobs-and-database-transactions)的行为一致。Laravel 还会保留请求中的[上下文（Context）值](/go/docs/0.x/context#adding-to-the-context)（例如当前租户），并在运行每次推进时恢复它们。

<a id="starting-a-run-once" name="starting-a-run-once"></a>
### 单次启动运行

表单被重复提交或 Webhook 被重复投递时，可能会导致同一个工作流启动两次。为避免再次启动运行，请使用 `workflow.StartOnce` 并传入一个键。如果已有未完成的运行持有该键，`StartOnce` 不会保存任何内容，而是直接返回该已有运行：

```go
func Submit(r *web.Request) *web.Response {
	expenseID, err := r.PathInt("expense")
	if err != nil {
		return web.Abort(http.StatusNotFound)
	}
	key := fmt.Sprintf("expenses.%d", expenseID)

	started, err := workflow.StartOnce(r, key, workflows.ApproveExpense{ExpenseID: expenseID})
	if err != nil {
		return web.Fail(err)
	}
	if started.Outcome == workflow.StartedExisting {
		slog.InfoContext(r, "The expense is already waiting for approval.", "run", started.ID)
	}

	return web.Redirect("/expenses")
}
```

`started.Outcome` 的值为 `workflow.StartedNew` 或 `workflow.StartedExisting`，`started.ID` 则为新运行的 ID 或持有该键的运行 ID。一旦运行完成、失败或被取消，它就会释放该键，因此在报销申请被拒绝后再次提交将会启动一个新的运行。在 `db.Transaction` 内部，`StartOnce` 会返回 `workflow.StartedOnCommit`，并在事务提交时检查该键。

<a id="attributes" name="attributes"></a>
### 属性

属性是附着在运行上的简短标签，例如所属租户或当前所处阶段。你可以通过 `workflow:list --attribute` 按属性筛选运行，并在 `workflow:show` 和 `RunInfo.Attributes` 中查看它们。要在启动运行时为其设置属性，请使用 `workflow.Attribute`：

```go
id, err := workflow.Attribute("tenant", "acme").
	Attribute("plan", "pro").
	Start(r, workflows.OnboardUser{UserID: user.ID})
```

你也可以在运行推进过程中修改其属性，这样运维或管理人员无需查看具体步骤即可了解运行处于哪个阶段。再次设置同一个属性会覆盖其原有值：

```go
if _, err := run.Step("charge card", c.chargeCard); err != nil {
	return err
}
run.SetAttribute("phase", "shipping")
```

每当一次推进因休眠、等待、完成或失败而结束时，Laravel 都会保存这些属性。由于属性会随运行记录一同保留，请保持属性值简短，并避免包含敏感数据。

<a id="deleting-a-runs-data" name="deleting-a-runs-data"></a>
### 删除运行数据

在 `workflow:prune` 将运行删除之前，该运行会一直保留其输入、各个步骤的输出以及自身的输出。对于处理敏感数据（例如银行详细信息）的工作流，请在启动运行时传入 `PurgeWhenFinished`，它会在运行完成、失败或被取消后立即删除这些数据：

```go
id, err := workflow.PurgeWhenFinished().
	Start(r, workflows.VerifyBankAccount{AccountID: account.ID})
```

该运行仍会保留其 ID、状态、属性以及步骤的名称和时间，因此 `workflow:list` 和 `workflow:show` 仍能显示该运行，只是在其输入位置显示 `<data deleted>`。其 `RunInfo.Purged` 为 `true` 且 `Output` 为空，因此如有需要，请在步骤内部自行保存所需的输出。已清除数据的失败运行无法重试。

<a id="steps" name="steps"></a>
## 步骤

`run.Step` 会执行一次函数，并将其返回值保存在该步骤的名称下。在后续推进中，`Step` 会直接返回已保存的值，而不会再次调用该函数。该函数会接收一个专属于它的 `ctx` 并返回一个值和错误，因此它既可以是工作流的方法，也可以是内联函数：

```go
receipt, err := run.Step("charge card", c.chargeCard)
if err != nil {
	return err
}

total, err := run.Step("total the order", func(ctx context.Context) (int64, error) {
	order, err := model.Find[models.Order](ctx, c.OrderID)
	if err != nil {
		return 0, err
	}

	return order.Total, nil
})
```

返回值在每次推进（包括首次推进）时都会经过 JSON 编解码，因此请返回能够无损往返于 JSON 编码的类型，例如带有 `json` 标签的结构体。对于只返回错误而不返回值的步骤，请使用 `run.Do`：

```go
if err := run.Do("send receipt", c.sendReceipt(receipt)); err != nil {
	return err
}
```

步骤名称用于在多次推进之间标识已保存的结果、在 `workflow:show` 中展示，并便于在测试中替换某个步骤的输出。同一次运行中的每个步骤名称都必须唯一，因此在循环中调用步骤时，请附上索引或键：

```go
for _, day := range []int{1, 3, 7} {
	if err := run.Sleep(time.Duration(day) * 24 * time.Hour); err != nil {
		return err
	}
	if err := run.Do(fmt.Sprintf("send reminder %d", day), o.sendReminder(day)); err != nil {
		return err
	}
}
```
<a id="retries-and-timeouts" name="retries-and-timeouts"></a>
### 重试与超时

默认情况下，Laravel 最多会重试失败的步骤三次。在第二次尝试前等待 10 秒，第三次尝试前等待一分钟，且 panic 也计为一次失败尝试。你可以修改步骤的重试次数、退避时间（backoff）以及单次尝试的最长运行时间：

```go
receipt, err := run.Step("charge card", c.chargeCard,
	workflow.Tries(5),
	workflow.Backoff(10*time.Second, time.Minute, 10*time.Minute),
	workflow.Timeout(30*time.Second),
)
```

在每次退避等待期间，工作流运行会挂起，因此等待时不会占用任何工作进程。当退避时间列表中的所有等待时间用尽后，会重复使用最后一个等待时间。超过超时时间的尝试会失败，其 `ctx` 也会终止。

某些服务会告知你何时再次尝试，例如返回带有 `Retry-After` 请求头的 `429` 响应的 API。若要按该时长等待以替代步骤的退避时间，可通过 `workflow.RetryAfter` 返回错误，或传入一个时间点通过 `workflow.RetryAt` 返回。该次尝试仍计入步骤的总尝试次数：

```go
func (s SyncContacts) syncContacts(ctx context.Context) error {
	res, err := httpclient.Post(ctx, "https://crm.example.com/contacts/sync")
	if err != nil {
		return err
	}
	if wait, ok := res.RetryAfter(ctx); ok {
		return workflow.RetryAfter(wait, errors.New("the CRM is busy"))
	}

	return res.EnsureSuccessful()
}
```

`res.RetryAfter` 仅在收到带有 `Retry-After` 响应头的 `429` 或 `503` 响应时报告等待时间。任何其他失败响应都会通过 `EnsureSuccessful` 使本次尝试失败，步骤将在退避时间后重试。

如果工作进程在步骤工作完成之后、Laravel 保存其结果之前崩溃，该步骤会重新运行，因此请确保你的步骤可以安全地重复执行。在步骤内部，`workflow.CurrentStep(ctx)` 会返回正在进行的尝试。它的 `Key` 结合了运行 ID 与步骤名称，并且在多次尝试之间保持不变，因此你可以将其作为幂等键传给支付服务商，以防重试时重复扣款：

```go
func (c Checkout) chargeCard(ctx context.Context) (Receipt, error) {
	res, err := httpclient.Header("Idempotency-Key", workflow.CurrentStep(ctx).Key).
		JSON(map[string]int64{"order_id": c.OrderID}).
		EnsureSuccessful().
		Post(ctx, "https://payments.example.com/charges")
	if err != nil {
		return Receipt{}, err
	}

	return res.JSON[Receipt]()
}
```

`CurrentStep(ctx).Number` 是当前尝试的序号（从 1 开始），例如可用于在最后一次尝试时改变步骤的执行行为。

<a id="permanent-step-failures" name="permanent-step-failures"></a>
### 永久性步骤失败

有些错误不会因重试而消失，例如银行拒绝了银行卡扣款。若要立即使步骤失败，请通过 `workflow.Fatal` 返回该错误：

```go
receipt, err := gateway.Charge(ctx, c.OrderID)
if errors.Is(err, gateway.ErrDeclined) {
	return Receipt{}, workflow.Fatal(err)
}
```

当步骤用尽尝试次数或返回 `Fatal` 错误时，`Step` 会返回一个 `*workflow.StepFailedError`，其中包含步骤名称及其最后一次的错误。从 `Handle` 中返回该错误会使整个工作流运行失败。在随后的每次推进中，该步骤都会返回相同的错误，因此检查该错误的代码每次都会走入相同的分支。

这让你可以用纯 Go 代码编写补偿步骤。例如，一个差旅预订工作流可以在预订酒店失败时取消航班：

```go
flight, err := run.Step("book flight", t.bookFlight)
if err != nil {
	return err
}
if _, err := run.Step("book hotel", t.bookHotel); err != nil {
	if cancelErr := run.Do("cancel flight", t.cancelFlight(flight)); cancelErr != nil {
		return cancelErr
	}

	return err
}
```

`"cancel flight"` 是一个普通步骤，因此 Laravel 会像处理 `"book flight"` 和 `"book hotel"` 一样对其进行重试并保存其结果。

<a id="parallel-steps" name="parallel-steps"></a>
### 并行步骤

`run.Go` 会在独立的 goroutine 中运行一个步骤，从而使多个步骤可以在当前工作进程上同时运行。它会返回一个 task，而 task 的 `Wait` 方法会返回该步骤的返回值：

```go
projects := run.Go("count projects", o.countProjects)
teammates := run.Go("count teammates", o.countTeammates)

p, err := projects.Wait()
if err != nil {
	return err
}
t, err := teammates.Wait()
if err != nil {
	return err
}
```

在执行下一个操作之前，请等待所有 task 完成。当某个 task 的步骤需要等待重试时，工作流运行会在其他 task 完成后挂起，并保留它们的结果供下次推进使用。

若要将工作分散到多个队列工作进程并等待所有任务完成，可以在步骤内分发一个[任务批处理](/go/docs/0.x/queues#job-batches)，并等待一个由该批处理的 `Then` 回调来[恢复](#waiting-and-resuming)的令牌（token）。Laravel 会将该回调作为队列任务运行，因此请在 `jobs.All` 中列出其类型：

```go
// jobs/import_finished.go
type ImportFinished struct {
	Token workflow.Token[bool] `json:"token"`
}

func (c ImportFinished) Then(ctx context.Context, batch *queue.Batch) error {
	_, err := workflow.Resume(ctx, c.Token, true)

	return err
}
```

```go
func (i ImportContacts) Handle(run *workflow.Run) error {
	token := workflow.Token[bool](fmt.Sprintf("imports.%d.done", i.ImportID))

	if err := run.Do("dispatch batch", func(ctx context.Context) error {
		chunks := make([]jobs.ImportCSV, len(i.Chunks))
		for n, rows := range i.Chunks {
			chunks[n] = jobs.ImportCSV{Rows: rows}
		}
		_, err := queue.NewBatch(chunks).
			Then(jobs.ImportFinished{Token: token}).
			Dispatch(ctx)

		return err
	}); err != nil {
		return err
	}
	if _, err := run.WaitFor(token); err != nil {
		return err
	}

	return run.Do("mark import complete", i.markComplete)
}
```

<a id="rules-for-handle" name="rules-for-handle"></a>
## `Handle` 的编写规则

`Handle` 在每次推进时都会从头开始执行，因此每次到达同一位置时都必须走相同的执行路径。Laravel 会尽可能进行检查，并在违反规则时以点明该规则的错误终止运行：

- **将所有 I/O 操作放在步骤内部执行。** 在步骤之外执行查询或 HTTP 调用，在下一次推进时可能会返回不同的结果。
- **仅根据工作流的字段以及步骤、休眠和等待的返回值进行条件分支。** 时间和随机值请在步骤内部读取。`run.ID()` 和 `run.StartedAt()` 在每次推进时都会返回相同的值，因此你可以在任何地方使用它们。
- **为每个步骤和休眠指定唯一名称，且每个令牌只等待一次。** 复用步骤名称或等待令牌都会导致运行失败，通过两个 inbox 读取同一个令牌的 inbox 也是如此。
- **仅通过 `run.Go` 在 goroutine 中运行步骤，并在休眠或生成令牌之前等待所有 task 完成。** 在仍有未完成 task 时调用未命名的休眠或 `run.NewToken` 会导致运行失败，因为其序号在下一次推进时可能会发生变化。

当某个操作挂起工作流运行时，它不会返回，且其后的代码在该次推进中也不会执行。但 `Handle` 中的 `defer` 函数仍会执行，因此不要将只应执行一次的操作（例如发送邮件）放在 `defer` 中。

<a id="changing-a-workflow-with-runs-in-flight" name="changing-a-workflow-with-runs-in-flight"></a>
### 修改存在运行中实例的工作流

工作流可能会休眠并等待数天，因此你经常会在某些实例仍在运行期间部署工作流变更。当处于休眠状态的运行唤醒时，工作进程会执行你新的 `Handle`，并按名称将每个步骤与该运行已保存的步骤进行匹配。添加和移除步骤是安全的，但重命名步骤或更改其返回值类型时需要格外小心：

| 变更 | 对运行中实例的影响 |
| --- | --- |
| 添加步骤 | 当运行到达该步骤时，会执行这个新步骤。 |
| 移除步骤 | 运行会忽略该步骤已保存的结果。 |
| 重命名步骤 | 运行会以新名称重新执行该步骤，因此不要重命名带有副作用的步骤。 |
| 更改步骤的返回类型 | 运行会失败并提示该步骤名称，除非已保存的 JSON 仍能解码为新类型。 |
| 重写流程 | 编写一个新的工作流类型，并保留旧类型直到其所有运行实例结束。 |

<a id="sleeping" name="sleeping"></a>
## 休眠

调用 `run.Sleep` 可将运行挂起一段时间，或调用 `run.SleepUntil` 将其挂起至指定时间。Laravel 会按运行到达休眠的顺序为其编号，因此 `workflow:show` 会将其列为 `sleep 1`、`sleep 2` 等。你也可以使用 `workflow.Named` 为休眠命名：

```go
if err := run.Sleep(3 * 24 * time.Hour); err != nil {
	return err
}
if err := run.Sleep(time.Hour, workflow.Named("trial grace period")); err != nil {
	return err
}
if err := run.SleepUntil(t.TrialEndsAt); err != nil {
	return err
}
```

休眠本质上是延迟队列任务，因此需要支持延迟任务的队列连接。SQS FIFO 队列不支持延迟任务，而 `sync` 连接会在任务分发时立即执行，因此运行在 `sync` 连接上的工作流会在第一个休眠处停止，直到由测试或 `workflow:recover` 来推进它。

<a id="waiting-and-resuming" name="waiting-and-resuming"></a>
## 等待与恢复

有些工作流需要等待人员或其他服务的响应，例如等待经理审批费用报销。`run.WaitFor` 会挂起运行，直到应用程序的其他部分通过 `workflow.Resume` 为该运行的令牌传入一个值。例如，下面这个工作流会等待经理的审批决定：

```go
// workflows/approve_expense.go
package workflows

import (
	"fmt"

	"go.laravel.com/workflow"
)

type Decision string

const (
	Approved Decision = "approved"
	Rejected Decision = "rejected"
)

type ApproveExpense struct {
	ExpenseID int64 `json:"expense_id"`
}

func (a ApproveExpense) Handle(run *workflow.Run) error {
	if err := run.Do("ask the manager", a.askManager); err != nil {
		return err
	}
	token := workflow.Token[Decision](fmt.Sprintf("expenses.%d.decision", a.ExpenseID))
	decision, err := run.WaitFor(token)
	if err != nil {
		return err
	}
	if decision == Approved {
		return run.Do("pay out", a.payOut)
	}

	return run.Do("notify the employee", a.notifyRejected)
}
```

当运行到达 `WaitFor` 时，它会认领 `expenses.42.decision` 并持有该令牌，直到运行完成、失败或被取消。在此示例中，发送给经理的邮件会链接到一个路由，该路由的处理器负责恢复运行：

```go
func Approve(r *web.Request) *web.Response {
	token := workflow.Token[workflows.Decision](
		"expenses." + r.PathValue("expense") + ".decision",
	)
	resumed, err := workflow.Resume(r, token, workflows.Approved)
	if err != nil {
		return web.Fail(err)
	}
	if resumed == workflow.ResumeNotFound {
		return web.Redirect("/expenses").With(
			"status",
			"This expense was already decided.",
		)
	}

	return web.Redirect("/expenses")
}
```

当存在未完成的运行持有该令牌并接收到值时，`workflow.Resume` 返回 `workflow.ResumeDelivered`。如果没有未完成的运行持有该令牌，Laravel 不会存储任何内容并返回 `workflow.ResumeNotFound`，因此对已审批的费用报销进行第二次点击不会影响后续的运行。在 `db.Transaction` 内部，`Resume` 会等待事务提交并返回 `workflow.ResumeOnCommit`。

令牌只是一个标识符，而不是密钥。任何能够访问该路由的人都可以恢复运行，因此请使用[策略](/go/docs/0.x/authorization)（例如检查当前登录用户是否有权审批该费用）或[签名 URL](/go/docs/0.x/urls#signed-urls) 来保护该路由。

像 `expenses.42.decision` 这样的令牌指向当前持有它的任意未完成运行，因此留在旧标签页中未关闭的审批页面仍可能对较新的运行作出决定。如果某个页面只应恢复渲染该页面的那一次运行，请将运行 ID 包含在令牌中，并在页面的表单或链接中传递该令牌（[恢复 URL](#resume-urls) 会自动携带其令牌）：

```go
token := workflow.Token[Decision](
	fmt.Sprintf("expenses.%d.decision.%s", a.ExpenseID, run.ID()),
)
decision, err := run.WaitFor(token)
```

同一时间只能有一个未完成的运行持有一个令牌。如果第二个运行等待另一个未完成运行已经持有的令牌，第二个运行将会失败，并返回一个指明当前持有者的错误。请在你的令牌中包含记录 ID，并在一条记录同一时间最多只能有一个未完成运行时使用 [`StartOnce`](#starting-a-run-once)。

若要在一段时间后停止等待，请使用带超时时间的 `run.WaitWithin`。如果在收到恢复信号前超时，它会返回 `false`：

```go
decision, decided, err := run.WaitWithin(token, 3*24*time.Hour)
if err != nil {
	return err
}
if !decided {
	return run.Do("escalate", a.escalate)
}
```

若要在恢复前检查正在等待某个令牌的运行（例如读取其属性），请调用 `workflow.WaitingFor`。当当前没有运行在等待该令牌时（包括已[认领](#early-resumes)该令牌但尚未到达等待点的运行），它会返回 `false`：

```go
run, found, err := workflow.WaitingFor(r, token)
if err != nil {
	return web.Fail(err)
}
if !found {
	return web.Abort(http.StatusNotFound)
}
// Check run.Attributes before resuming...
```

<a id="early-resumes" name="early-resumes"></a>
### 提前恢复

有时恢复信号会在运行到达等待点之前到达。例如，某个步骤请求支付服务商进行银行卡扣款，而服务商的 webhook 可能在该步骤完成、运行到达 `WaitFor` 之前就已发送到你的应用程序。由于此时还没有运行持有该令牌，`workflow.Resume` 会返回 `workflow.ResumeNotFound`。

为了捕获提前到达的恢复信号，请在启动运行时使用 `workflow.ClaimToken` 认领令牌。该运行会立即持有该令牌，在运行到达 `WaitFor` 之前发送的任何值都会按到达顺序排队：

```go
id, err := workflow.ClaimToken(workflows.ChargedFor(order.ID)).
	Start(r, workflows.ChargeOrder{OrderID: order.ID})
```

如果另一个未完成的运行已经持有了该令牌，启动运行会失败并返回 `*workflow.TokenOwnedError`。你可以为运行将要等待的每个令牌链式调用 `ClaimToken`。

如果你在启动运行时还不知道令牌，可以在 `workflow.Resume` 返回 `workflow.ResumeNotFound` 时向 webhook 返回非 `2xx` 状态码，以便服务商在运行进入等待状态后重试。[Webhook URL](#webhook-urls) 会自动返回 `404 Not Found`；在你自己的路由中，请检查返回结果：

```go
func Charged(r *web.Request) *web.Response {
	charge, err := r.JSON[workflows.Charge]()
	if err != nil {
		return web.Fail(err)
	}
	orderID, err := r.PathInt("order")
	if err != nil {
		return web.Abort(http.StatusNotFound)
	}
	resumed, err := workflow.Resume(r, workflows.ChargedFor(orderID), charge)
	if err != nil {
		return web.Fail(err)
	}
	if resumed == workflow.ResumeNotFound {
		return web.Abort(http.StatusNotFound)
	}

	return web.NoContent().WithStatus(http.StatusAccepted)
}
```

<a id="typed-tokens" name="typed-tokens"></a>
### 类型化令牌

`workflow.Token[T]` 是一个同时指定了其值类型的字符串。工作流和负责恢复它的处理器共用同一个令牌，因此编译器会检查处理器发送的是否为 `Decision`，从而确保运行在解码该值时不会出错。只需定义一个返回该令牌的函数，并在两端调用即可：

```go
func DecisionFor(expenseID int64) workflow.Token[Decision] {
	return workflow.Token[Decision](fmt.Sprintf("expenses.%d.decision", expenseID))
}
```

```go
// In the workflow...
decision, err := run.WaitFor(DecisionFor(a.ExpenseID))

// In the route's handler...
_, err := workflow.Resume(r, workflows.DecisionFor(expenseID), workflows.Approved)
```

令牌本质上是一个字符串，因此模型或工作流结构体都可以保存它。

当你的其他代码都不需要知道该令牌时（例如仅通过[恢复 URL](#resume-urls) 触发的等待），可以使用 `run.NewToken` 根据运行 ID 生成一个令牌：

```go
decision := run.NewToken[Decision]()
```

<a id="resume-urls" name="resume-urls"></a>
### 恢复 URL

当某个路由仅用于恢复工作流时（例如上面的 `Approve` 处理器），Laravel 可以为你生成用于恢复运行的签名 URL。

`workflow.ResumeURL` 会返回一个使用固定值来恢复运行的签名链接，例如邮件中的“批准”按钮。请在发送邮件的步骤内部构建该 URL：

```go
token := DecisionFor(a.ExpenseID)

if err := run.Do("email the manager", func(ctx context.Context) error {
	approve, err := workflow.ResumeURL(
		ctx,
		token,
		Approved,
		workflow.Expires(3*24*time.Hour),
	)
	if err != nil {
		return err
	}

	return mail.To(mail.Addr(a.ManagerEmail)).Send(ctx, mails.ApproveExpense{ApproveURL: approve})
}); err != nil {
	return err
}
decision, err := run.WaitFor(token)
```

该 URL 会对 `GET` 和 `POST` 请求返回 `202 Accepted`，当没有未完成的运行持有该令牌时返回 `404 Not Found`。`HEAD` 请求不会触发任何恢复操作，因此链接检查工具无法意外批准该费用报销；而携带无效或过期签名的请求则会收到 `403`。
<a id="webhook-urls" name="webhook-urls"></a>
#### Webhook URL

`workflow.WebhookURL` 返回一个签名 URL，供其他服务向其 POST JSON 数据，该运行会将请求体作为其值。例如，下面这个步骤将收据连同回调 URL 发送给扫描服务，而工作流会等待扫描服务将收据总额 POST 回来：

```go
type Scan struct {
	TotalCents int64 `json:"total_cents"`
}
```

```go
token := workflow.Token[Scan](fmt.Sprintf("expenses.%d.scan", a.ExpenseID))

if err := run.Do("request receipt scan", func(ctx context.Context) error {
	callback, err := workflow.WebhookURL(ctx, token)
	if err != nil {
		return err
	}
	_, err = httpclient.JSON(map[string]string{
		"receipt_url":  a.ReceiptURL,
		"callback_url": callback,
	}).
		EnsureSuccessful().
		Post(ctx, "https://scanner.example.com/scans")

	return err
}); err != nil {
	return err
}
scan, err := run.WaitFor(token)
```

请求体不是 JSON 的请求会收到 `400` 响应，并且运行会继续等待。该运行会在下一次推进时将请求体解码为令牌对应的类型；如果无法解码，运行就会失败。

<a id="customizing-the-resume-response" name="customizing-the-resume-response"></a>
#### 自定义响应

如果你想用自己的页面（例如“谢谢，费用已批准”视图）替代 `202 Accepted` 响应，可以使用 `workflow.Through` 将该 URL 指向你的某个路由，并以名称和值的形式传入路由参数。该路由的处理器使用 `workflow.Accept` 恢复运行，它会检查签名并返回值：

```go
approve, err := workflow.ResumeURL(ctx, token, Approved,
	workflow.Expires(3*24*time.Hour),
	workflow.Through("expenses.decided", "expense", a.ExpenseID),
)
```

```go
// routes/web.go
route.Get("/expenses/{expense}/decided", expenses.Decided).Name("expenses.decided")
```

```go
func Decided(r *web.Request) *web.Response {
	resume, err := workflow.Accept[workflows.Decision](r)
	if err != nil {
		return web.Fail(err)
	}

	return web.View("expenses.decided", map[string]any{
		"expense":        r.PathValue("expense"),
		"approved":       resume.Value == workflows.Approved,
		"alreadyDecided": resume.Outcome == workflow.ResumeNotFound,
	})
}
```

当签名无效或已过期时，`Accept` 会返回一个响应 `403` 的错误，因此 `web.Fail` 会发送正确的响应。当没有未完成的运行拥有该令牌时（例如经理在运行结束后再次点击该链接），`resume.Outcome` 为 `workflow.ResumeNotFound`。路由中间件会在处理器之前运行，因此在路由上挂载 `Authenticate` 可以确保只有已登录的用户才能恢复运行。

签名只能证明该 URL 是由你的应用生成的，而不能证明是谁打开了它，因此任何拥有该链接的人都可以恢复运行，包括邮件服务商的链接扫描器。对于敏感的审批操作，请将路由置于 `Authenticate` 之后，或者链接到一个由表单调用 `workflow.Resume` 的页面。

<a id="inboxes" name="inboxes"></a>
### 收件箱

`run.WaitFor` 用于等待单个值。若要在一段时间内接收多个值（例如投票或回复），可以使用 `run.Inbox` 为该令牌打开一个收件箱。每次调用收件箱的 `Next` 都会挂起运行，直到下一个值到达，并按值的到达顺序依次返回。

例如，一笔大额费用可能需要两位经理批准。下面的工作流先向审批人发送请求，然后读取他们的投票。只要有人投反对票，它就立即拒绝该费用；一旦有两位不同的经理投赞成票，它就批准；如果超过五天没有任何投票，它就将其标记为过期：

```go
type Vote struct {
	ApproverID int64 `json:"approver_id"`
	Approve    bool  `json:"approve"`
}

type Outcome string

type ApproveLargeExpense struct {
	ExpenseID int64 `json:"expense_id"`
}

func VotesFor(expenseID int64) workflow.Token[Vote] {
	return workflow.Token[Vote](fmt.Sprintf("expenses.%d.votes", expenseID))
}

func (a ApproveLargeExpense) Handle(run *workflow.Run) (Outcome, error) {
	if err := run.Do("ask the approvers", a.askApprovers); err != nil {
		return "", err
	}

	votes := run.Inbox(VotesFor(a.ExpenseID))
	approvers := map[int64]bool{}
	for len(approvers) < 2 {
		vote, ok, err := votes.NextWithin(5 * 24 * time.Hour)
		switch {
		case err != nil:
			return "", err
		case !ok:
			return "expired", nil
		case !vote.Approve:
			return "rejected", nil
		}
		approvers[vote.ApproverID] = true
	}

	return "approved", nil
}
```

每一次投票都通过带有收件箱令牌的 `workflow.Resume` 进入收件箱，就像单次等待的值一样。当你的代码返回，或者五天过去后 `NextWithin` 返回 `false` 时，循环结束。

Laravel 会记录已超时的读取操作，因此即便之后有投票到达，后续的每一次推进也都会在同一次读取处退出循环。迟到的投票不会丢失。超时仅作用于那次读取，因此随后在同一个收件箱上调用 `NextWithin` 会立即返回该投票。

你还可以为收件箱的令牌构建[恢复和 Webhook URL](#resume-urls)，例如在每位审批人邮件中的“批准”和“拒绝”链接：

```go
approve, err := workflow.ResumeURL(
	ctx,
	VotesFor(a.ExpenseID),
	Vote{ApproverID: approver.ID, Approve: true},
)
```

对该 URL 的每次请求都会向收件箱添加一个新的值，因此审批人如果点击两次链接就会投出两票。应当统计不同的审批人而不是值的数量，正如上面 `approvers` map 所做的那样。

与 `WaitFor` 类似，第一次调用 `Next` 或 `NextWithin` 会为当前运行认领该令牌，之后收件箱会接收发送到该令牌的所有值，包括运行正在执行某个步骤期间到达的值。若要捕获首次读取之前发送的值，请[在启动运行时认领令牌](#early-resumes)。单次运行最多可读取收件箱 1,000 次，因此更长的对话应交由新的运行处理。

<a id="inspecting-and-cancelling-runs" name="inspecting-and-cancelling-runs"></a>
## 检查与取消运行

`workflow.Find` 会返回运行的状态、步骤以及输出或错误。`workflow.RunInfo` 可编码为 JSON，因此处理器可以将其返回给进度页面：

```go
func Show(r *web.Request) *web.Response {
	run, found, err := workflow.Find(r, workflow.RunID(r.PathValue("run")))
	if err != nil {
		return web.Fail(err)
	}
	if !found {
		return web.Abort(http.StatusNotFound)
	}

	return web.JSON(run)
}
```

`RunInfo` 包含运行的 `Status`、带有重试次数和时间的 `Steps`、JSON 格式的 `Output`、`Error` 以及 `Attributes`。它的 `WaitingFor` 方法会返回该运行正在等待的令牌，而等待步骤的 `StepInfo.TimedOut` 可以区分是等待超时，还是由恢复操作作出了响应。

要停止某个运行，请调用 `workflow.Cancel`，`workflow:cancel` 命令内部也会调用它。正在执行的步骤会继续完成，之后不会再启动新的步骤。Laravel 会连同你提供的原因一起分发 `workflow.RunCancelled` 事件，该原因也会显示在 `workflow:show` 和 `RunInfo.Error` 中：

```go
cancelled, err := workflow.Cancel(ctx, id, "the customer closed their account")
```

当运行不存在或已经结束时，`Cancel` 返回 `false`。

你可以在模型上保存运行的 ID，以便日后查找或取消该运行（例如每个用户的新手引导运行）。在数据库迁移中添加一个可空的 `onboarding_run_id` 列（作为 `uuid` 列或 36 个字符的字符串），然后在模型中添加一个 `*workflow.RunID` 字段：

```go
type User struct {
	ID              int64           `db:"id"`
	OnboardingRunID *workflow.RunID `db:"onboarding_run_id"`
}
```

在启动运行时保存该 ID，并在需要该运行时将其读回：

```go
// When starting the workflow...
id, err := workflow.Start(r, workflows.OnboardUser{UserID: user.ID})
if err != nil {
	return web.Fail(err)
}
if err := model.Update(r, user, db.Values{"onboarding_run_id": id}); err != nil {
	return web.Fail(err)
}

// Later, when inspecting or cancelling the run...
if user.OnboardingRunID != nil {
	run, found, err := workflow.Find(r, *user.OnboardingRunID)
}
```

<a id="commands" name="commands"></a>
### 命令

| 命令 | 说明 |
| --- | --- |
| `workflow:list` | 按最新优先的顺序列出运行。可使用 `--status failed`、`--name orders.checkout` 和 `--attribute tenant=acme` 进行筛选。 |
| `workflow:show ID` | 显示运行的输入、状态、属性和输出或错误，以及每个步骤的重试次数、时间和错误。 |
| `workflow:retry ID` | 从失败的步骤继续执行失败的运行。之前的步骤保留其结果，失败的步骤会恢复其重试次数。 |
| `workflow:cancel ID` | 取消未完成的运行。传入 `--reason` 可说明取消原因。 |
| `workflow:recover` | 将休眠、超时、重试或恢复已到期但队列中没有唤醒任务的运行重新入队。 |
| `workflow:prune` | 删除 24 小时前完成的运行及其步骤和恢复值。可使用 `--hours 72` 更改保留时长。 |

向 `workflow:list` 或 `workflow:show` 传入 `--json` 可打印单行 JSON，方便脚本和仪表盘使用。

如果不提供 ID，`workflow:cancel` 会取消由 `--status`、`--name` 和 `--attribute` 选中的未完成运行，数量上限由 `--limit` 指定（默认为 50）。除非传入 `--force`，否则在取消前会先询问确认：

```shell
laravel workflow:cancel --attribute tenant=acme --reason "the tenant closed their account"
```

唤醒任务本质上是延迟队列任务，因此如果工作进程在保存运行与将唤醒任务入队之间崩溃，或者队列被人清空，都可能导致运行陷入停滞。请在 `commands/schedule.go` 中[调度](/go/docs/0.x/scheduling) `workflow:recover` 和 `workflow:prune`，以恢复停滞的运行并使工作流数据表保持精简：

```go
func Schedule(ctx context.Context, s *schedule.Schedule) {
	s.Command("workflow:recover").EveryFiveMinutes()
	s.Command("workflow:prune").Daily()
}
```

<a id="events" name="events"></a>
## 事件

Laravel 会在运行结束时分发[事件](/go/docs/0.x/events)：当工作流返回时分发 `workflow.RunCompleted`，当运行彻底失败且其 `Failed` 方法执行完毕后分发 `workflow.RunFailed`，以及当运行被取消时连同其 `Reason` 分发 `workflow.RunCancelled`。Laravel 还会将失败运行的错误上报给你的[错误报告](/go/docs/0.x/errors)系统。监听器会收到运行启动时携带的[上下文（Context）值](/go/docs/0.x/context#adding-to-the-context)（例如当前活跃租户），因此它们的日志条目也会包含这些信息：

```go
// listeners/log_failed_workflow.go
package listeners

import (
	"context"
	"log/slog"

	"go.laravel.com/workflow"
)

func LogFailedWorkflow(ctx context.Context, e workflow.RunFailed) error {
	slog.ErrorContext(ctx, "A workflow run failed.", "run", e.RunID, "error", e.Err)

	return nil
}
```

运行的每次推进都会创建一个以工作流命名的[链路追踪](/go/docs/0.x/tracing) span（例如 `workflow orders.checkout`），而步骤的每次尝试都会创建一个子 span（例如 `step charge card`）。这些 span 会记录运行的 ID、步骤的名称以及尝试的次数。当某次推进或尝试失败时，对应的 span 会被标记为失败。当请求启动或恢复一个运行时，它入队的推进任务会延续该请求的追踪链路，从而使请求及其触发的工作出现在同一条追踪记录中。

<a id="writing-a-store" name="writing-a-store"></a>
## 编写自定义存储

若要将运行存储在其他后端（例如 DynamoDB）中，请实现 `workflow.Store`。Laravel 会负责重放运行、重试步骤、编码值以及分发任务，因此你的存储只需持久化运行并协调四项原子操作：使用全新的 `workflow.Lease` 令牌认领运行的租约、将每个令牌分配给一个未完成的运行、为令牌拥有者保留的值编号，以及将等待与恢复进行匹配。推进过程中的每一次写入（`Record`、`Wait`、`StopWaiting`、`SetAttributes`、`Renew` 和 `Release`）都会接收该 `workflow.Lease`，且如果该租约不再有效，必须在不变更状态的情况下返回 `workflow.ErrLeaseLost`。当没有未完成的运行拥有某个令牌时，`Resume` 不存储任何内容。`workflow.Store` 文档描述了每个方法的完整契约：

```go
package dynamo

import (
	"context"
	"time"

	"go.laravel.com/workflow"
)

type Store struct {
	table string
	// DynamoDB client...
}

func NewStore(table string) *Store {
	return &Store{table: table}
}

func (s *Store) Create(
	ctx context.Context,
	run workflow.NewRun,
) (workflow.RunID, error) {
	// Save the run and claim its tokens unless unique or taken...
	return "", nil
}

func (s *Store) Claim(
	ctx context.Context,
	id workflow.RunID,
	lease time.Duration,
) (workflow.Claim, error) {
	// Acquire the lease with a fresh workflow.Lease and return the run...
	return workflow.Claim{State: workflow.Ended}, nil
}

func (s *Store) Record(
	ctx context.Context,
	id workflow.RunID,
	lease workflow.Lease,
	entry workflow.Entry,
) error {
	// Save the step, sleep, or wait entry while lease is active...
	return nil
}

func (s *Store) Wait(
	ctx context.Context,
	id workflow.RunID,
	lease workflow.Lease,
	token string,
	number int,
) (string, bool, error) {
	// Claim the token, record the wait, or return a value while lease is active...
	return "", false, nil
}

func (s *Store) StopWaiting(
	ctx context.Context,
	id workflow.RunID,
	lease workflow.Lease,
	token string,
) error {
	// Clear the run's wait for the token after a timeout while lease is active...
	return nil
}

func (s *Store) Resume(
	ctx context.Context,
	token, value string,
) (workflow.RunID, bool, error) {
	// Queue the value for the token's owner, or ignore if unowned...
	return "", false, nil
}

func (s *Store) Waiting(
	ctx context.Context,
	token string,
) (workflow.RunID, bool, error) {
	// Return the run currently waiting for the token...
	return "", false, nil
}

func (s *Store) SetAttributes(
	ctx context.Context,
	id workflow.RunID,
	lease workflow.Lease,
	attributes map[string]string,
) error {
	// Replace the run's attributes while lease is active...
	return nil
}

func (s *Store) Renew(
	ctx context.Context,
	id workflow.RunID,
	lease workflow.Lease,
	duration time.Duration,
) error {
	// Extend the run's lease while lease is active...
	return nil
}

func (s *Store) Release(
	ctx context.Context,
	id workflow.RunID,
	lease workflow.Lease,
	outcome workflow.Outcome,
	now time.Time,
) error {
	// Save the outcome, clear the lease, and free tokens while lease is active...
	return nil
}

func (s *Store) Find(
	ctx context.Context,
	id workflow.RunID,
) (workflow.RunRecord, bool, error) {
	// Load the run by ID...
	return workflow.RunRecord{}, false, nil
}

func (s *Store) Entries(
	ctx context.Context,
	id workflow.RunID,
) ([]workflow.Entry, error) {
	// Load the run's entries in order...
	return nil, nil
}

func (s *Store) List(
	ctx context.Context,
	filter workflow.Filter,
) ([]workflow.RunRecord, error) {
	// Return matching runs, newest first...
	return nil, nil
}

func (s *Store) Cancel(
	ctx context.Context,
	id workflow.RunID,
	reason string,
	now time.Time,
) (bool, error) {
	// Cancel an unfinished run and release its unique key and tokens...
	return false, nil
}

func (s *Store) Retry(
	ctx context.Context,
	id workflow.RunID,
	now time.Time,
) (bool, error) {
	// Mark a failed run pending again without its failed entries...
	return false, nil
}

func (s *Store) Overdue(
	ctx context.Context,
	now time.Time,
) ([]workflow.RunRecord, error) {
	// Return runs with an overdue wake-up, lease, or resume...
	return nil, nil
}

func (s *Store) Prune(
	ctx context.Context,
	before time.Time,
) (int64, error) {
	// Delete runs finished before the cutoff, with entries and values...
	return 0, nil
}
```

`workflowtest.StoreContract` 会对照该契约检查存储实现。请在测试中针对一个空存储运行它：

```go
func TestDynamoStore(t *testing.T) {
	workflowtest.StoreContract(t, t.Context(), dynamo.NewStore(testTable(t)))
}
```

随后即可使用该存储。在选项的 `Register` 函数（或扩展包的 `Register` 方法）中通过 `app.WorkflowStore` 按名称注册它，这样 `WORKFLOW_STORE` 就可以通过该名称来指定它，正如[选择存储](#choosing-a-store)所示。

<a id="testing" name="testing"></a>
## 测试

在测试中，Laravel 默认使用 `memory` 工作流存储和 `sync` 队列连接，因此你的工作流测试既不需要数据库表，也不需要工作进程。

<a id="faking-starts" name="faking-starts"></a>
### 模拟启动

当你在测试处理器且只需确认它启动了某个工作流时，请调用 `workflowtest.New`。该模拟（Fake）会记录应用启动的运行，而不会实际保存或执行它们：

```go
func TestRegisteringStartsOnboarding(t *testing.T) {
	client := tests.New(t)
	started := workflowtest.New(client)

	client.Post("/register", url.Values{"email": {"taylor@laravel.com"}}).
		AssertRedirect("/dashboard")

	started.AssertStarted[workflows.OnboardUser]()
	started.AssertStarted(func(w workflows.OnboardUser) bool { return w.UserID == 1 })
}
```

该模拟还提供了 `AssertStartedTimes`、`AssertNotStarted` 和 `AssertNothingStarted` 方法。若只模拟部分工作流而让其他工作流正常启动，可传入 `workflowtest.Only` 或 `workflowtest.Except`。

<a id="running-a-workflow-in-a-test" name="running-a-workflow-in-a-test"></a>
### 在测试中运行工作流

`workflowtest.Start` 会启动一个运行并将其推进，直到完成或挂起。随后你可以使用 `client.Travel` 推进时间，并像工作进程唤醒运行那样调用该运行的 `Advance`：

```go
func TestOnboardingSendsTipsWhenTheUserHasNoProjects(t *testing.T) {
	client := tests.New(t)
	sent := mailtest.New(client)
	user := client.Create(factories.User)

	run := workflowtest.Start(client, workflows.OnboardUser{UserID: user.ID})

	sent.AssertSent[mails.Welcome]()
	run.AssertSleeping()

	client.Travel(3 * 24 * time.Hour)
	run.Advance()

	sent.AssertSent[mails.GettingStartedTips]()
	run.AssertCompleted()
}
```

该运行还具有 `AssertCompletedWith`、`AssertFailed`、`AssertFailedWith`、`AssertCancelled`、`AssertRetrying`、`AssertStepRan`、`AssertStepNotRan` 和 `AssertStepTries` 方法。每个方法都会返回该运行实例，因此你可以链式调用它们。

步骤都有名称，因此测试可以使用 `workflowtest.WithStep` 替换步骤的输出，而无需模拟该步骤调用的服务：

```go
run := workflowtest.Start(client, workflows.Checkout{OrderID: 1},
	workflowtest.WithStep("charge card", workflows.Receipt{ChargeID: "ch_1"}),
)
```

被替换的步骤会记录为经过 0 次尝试后完成，因此 `run.AssertStepTries("charge card", 0)` 可以检查测试提供的输出是否已被使用。

<a id="testing-waits-and-resumes" name="testing-waits-and-resumes"></a>
### 测试等待与恢复

当工作流通过 `WaitFor` 等待或读取收件箱时，请使用 `run.AssertWaitingFor` 检查其令牌，然后带值调用 `run.Resume`。`Resume` 会将该值交给令牌并立即推进运行：

```go
func TestApprovedExpensesArePaidOut(t *testing.T) {
	client := tests.New(t)
	token := workflows.DecisionFor(42)

	run := workflowtest.Start(client, workflows.ApproveExpense{ExpenseID: 42})
	run.AssertWaitingFor(token)

	run.Resume(token, workflows.Approved).AssertStepRan("pay out").AssertCompleted()
}
```

对于[收件箱](#inboxes)，请按顺序为每个值分别调用一次 `run.Resume`：

```go
token := workflows.VotesFor(42)
run := workflowtest.Start(client, workflows.ApproveLargeExpense{ExpenseID: 42})
run.AssertWaitingFor(token)

run.Resume(token, workflows.Vote{ApproverID: 1, Approve: true}).
	AssertWaitingFor(token)
run.Resume(token, workflows.Vote{ApproverID: 2, Approve: true}).
	AssertCompletedWith(workflows.Outcome("approved"))
```

要测试在运行到达等待之前就到达的[提前恢复](#early-resumes)，请在启动测试运行时使用 `workflowtest.ClaimToken` 认领该令牌：

```go
run := workflowtest.Start(
	client,
	workflows.ChargeOrder{OrderID: 42},
	workflowtest.ClaimToken(workflows.ChargedFor(42)),
)
```

要测试 `WaitWithin` 超时时会发生什么，请将时间推进到超时之后，并在不恢复的情况下推进运行：

```go
run := workflowtest.Start(client, workflows.ApproveExpense{ExpenseID: 42})

client.Travel(4 * 24 * time.Hour)
run.Advance().AssertCompleted()
```
