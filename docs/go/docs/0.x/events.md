# 事件

- [简介](#introduction)
- [定义事件](#defining-events)
- [定义监听器](#defining-listeners)
    - [注册监听器](#registering-listeners)
    - [监听多个事件](#listening-for-several-events)
    - [来自扩展包的监听器](#listeners-from-packages)
- [分发事件](#dispatching-events)
    - [失败处理](#failures)
    - [在后台分发](#dispatching-in-the-background)
- [队列监听器](#queued-listeners)
    - [队列选项](#queue-options)
    - [任务方法](#job-methods)
    - [监听器防抖](#debouncing-listeners)
- [数据库事务](#database-transactions)
    - [在事务中运行监听器](#running-listeners-in-the-transaction)
- [测试事件](#testing-events)
    - [模拟选定事件](#faking-selected-events)
    - [测试监听器](#testing-a-listener)
    - [测试队列监听器](#testing-queued-listeners)

<a id="introduction" name="introduction"></a>
## 简介

事件可以解耦应用程序的各个部分，使单个操作能够触发多个副作用。当客户下订单时，你可能希望发送电子收据邮件、记录审计日志条目，并通知仓库。与其随着每新增一个步骤而不断膨胀订单代码，不如分发一个 `OrderPlaced` 事件，让独立的监听器对其做出响应。

事件是一个普通的 Go 结构体，而监听器是一个接收上下文（Context）和事件的函数。你在 `listeners.All` 中列出你的监听器，并在代码中通过 `event.Dispatch` 分发事件。当创建、更新或删除模型时，模型也会分发 [模型事件](/go/docs/0.x/models#events)，而 [事件广播](/go/docs/0.x/broadcasting) 则允许你通过 WebSocket 将事件推送到浏览器。

<a id="defining-events" name="defining-events"></a>
## 定义事件

事件是一个用于保存其监听器所需数据的结构体。你可以将事件保存在 `events` 包中：

```go
// events/order_placed.go
package events

type OrderPlaced struct {
	OrderID int64
	Email   string
	Total   int64
}
```

事件不需要任何方法或标签。请将监听器所需的 ID 和值复制到事件中，而不是直接传递 `*web.Request`，这样当命令或测试分发该事件时，监听器也能正常工作。

<a id="defining-listeners" name="defining-listeners"></a>
## 定义监听器

监听器是一个接收 `context.Context` 和事件并返回 `error` 的函数。新建的应用程序会将监听器保存在 `listeners` 包中。例如，下面这个监听器会向客户发送一封 `OrderReceipt` [邮件类](/go/docs/0.x/mail#writing-mailables) 邮件：

```go
// listeners/send_receipt.go
package listeners

import (
	"context"

	"go.laravel.com/mail"

	"app/events"
	"app/mails"
)

func SendReceipt(ctx context.Context, e events.OrderPlaced) error {
	receipt := mails.OrderReceipt{OrderID: e.OrderID}

	return mail.To(mail.Addr(e.Email)).Send(ctx, receipt)
}
```

监听器通过其 `ctx` 访问应用程序的其余部分，就像处理器通过 `r` 一样。使用 `ctx` 执行的查询和模型写入会在你的数据库上运行，`config.From(ctx)` 会返回你的配置，而 [`services.From(ctx)`](/go/docs/0.x/services) 则会返回你自己的服务，例如支付提供商的客户端。监听器会收到分发事件时所使用的上下文，因此在请求期间，[`auth.User`](/go/docs/0.x/authentication#retrieving-the-logged-in-user) 会返回当前已登录的用户。

<a id="registering-listeners" name="registering-listeners"></a>
### 注册监听器

监听器只有在注册后才会运行。新建的应用程序会在 `listeners.All` 中列出其监听器，`bootstrap.Options` 会将其传递给应用程序。使用 `laravel.Listen` 包装每个函数，它会从函数的第二个参数中获取事件类型：

```go
// listeners/listeners.go
package listeners

import laravel "go.laravel.com"

var All = []laravel.Listener{
	laravel.Listen(SendReceipt),
	laravel.Listen(RecordAuditEntry),
}
```

一个事件可以拥有任意数量的监听器。它们会按照你列出的顺序依次运行。

<a id="listening-for-several-events" name="listening-for-several-events"></a>
### 监听多个事件

有时一个监听器需要响应多种类型的事件，例如为用户所做的每项更改记录一条审计条目。当监听器的事件类型是一个接口时，该监听器会接收所有实现了该接口的事件。例如，如果你的每个可审计事件都有一个 `AuditEntry` 方法，那么一个监听器就可以记录所有这些事件：

```go
// listeners/record_audit_entry.go
package listeners

import (
	"context"

	"go.laravel.com/db"
)

type Auditable interface {
	AuditEntry() string
}

func RecordAuditEntry(ctx context.Context, e Auditable) error {
	return db.Table("audit_entries").Insert(ctx, db.Values{"entry": e.AuditEntry()})
}
```

类型为 `any` 的监听器会接收应用程序分发的每一个事件。

<a id="listeners-from-packages" name="listeners-from-packages"></a>
### 来自扩展包的监听器

[扩展包](/go/docs/0.x/packages) 也可以响应你应用程序的事件，例如向每位新用户发送一句名言。扩展包在其 `Register` 方法中使用 `app.Listeners` 注册它的监听器：

```go
func (q *Quotes) Register(app *laravel.Registrar) error {
	app.Listeners(laravel.Listen(q.QuoteOnSignUp))

	return nil
}
```

扩展包的监听器会在应用程序自身监听同一事件的监听器之前运行。

<a id="dispatching-events" name="dispatching-events"></a>
## 分发事件

要通知事件的监听器，请将事件连同上下文一起传递给 `event.Dispatch`。例如，给定一个 `Order` [模型](/go/docs/0.x/models)，下面这个函数会创建一个订单并分发 `OrderPlaced`：

```go
// store/orders.go
package store

import (
	"context"

	"go.laravel.com/event"
	"go.laravel.com/model"

	"app/events"
	"app/models"
)

func PlaceOrder(ctx context.Context, customer models.User, total int64) (models.Order, error) {
	order := models.Order{UserID: customer.ID, Total: total}
	if err := model.Create(ctx, &order); err != nil {
		return models.Order{}, err
	}

	err := event.Dispatch(ctx, events.OrderPlaced{
		OrderID: order.ID,
		Email:   customer.Email,
		Total:   total,
	})

	return order, err
}
```

`Dispatch` 会依次运行该事件的监听器，并在它们全部完成后返回。处理器使用 `r`（它是一个 `context.Context`）调用 `PlaceOrder`，而 [命令](/go/docs/0.x/console) 或任务则传递它接收到的 `ctx`。

<a id="failures" name="failures"></a>
### 失败处理

如果某个监听器返回了错误，该事件其余的监听器将不会运行，并且 `Dispatch` 会返回该错误。将此错误传递给 `web.Fail` 的处理器会返回一个 [错误响应](/go/docs/0.x/errors)。此时订单已经保存，因此为了防止失败的监听器导致整个请求失败，请使用 `laravel.Report` 上报该错误，而不是将其返回：

```go
err := event.Dispatch(ctx, events.OrderPlaced{
	OrderID: order.ID,
	Email:   customer.Email,
	Total:   total,
})
if err != nil {
	laravel.Report(ctx, err)
}

return order, nil
```

在 [数据库事务](#database-transactions) 内部，监听器会在事务提交后运行，因此由 `db.Transaction` 负责上报它们的错误。

<a id="dispatching-in-the-background" name="dispatching-in-the-background"></a>
### 在后台分发

当调用方不需要等待监听器完成时（例如用于通知分析服务的监听器），可以将事件作为 [后台任务](/go/docs/0.x/context#background-work) 分发。`laravel.Background` 会在独立的 goroutine 中运行该分发并立即返回：

```go
placed := events.OrderPlaced{OrderID: order.ID, Email: customer.Email, Total: total}

laravel.Background(ctx, func(ctx context.Context) error {
	return event.Dispatch(ctx, placed)
})
```

在处理器中，使用相同的函数调用 `r.Background`。由于没有人等待监听器完成，Laravel 会 [上报](/go/docs/0.x/errors#reporting-errors) 它们的错误。在 [数据库事务](#database-transactions) 内部，后台任务仅在事务提交后才会启动，而回滚则会将其丢弃。当服务器 [关闭](/go/docs/0.x/lifecycle#shutting-down) 时，它会等待后台任务，最长等待时间为 `SERVER_SHUTDOWN_TIMEOUT`。

> [!WARNING]
> 后台任务仅保存在内存中，且不会被重试，因此程序崩溃或重启可能会导致其丢失。对于必须可靠完成的任务，请使用 [队列监听器](#queued-listeners)。

<a id="queued-listeners" name="queued-listeners"></a>
## 队列监听器

当监听器执行耗时操作时（例如发送电子邮件或调用其他服务），请改为在 [队列](/go/docs/0.x/queues) 上运行它。队列会暂存该工作直到工作进程执行它，因此一个队列监听器由两部分组成：一个 [任务](/go/docs/0.x/queues#creating-jobs)（其字段保存工作所需的数据，其 `Handle` 方法负责执行工作），以及一个根据事件构建该任务的函数。例如，下面这个队列监听器取代了 [定义监听器](#defining-listeners) 中的 `SendReceipt` 函数：

```go
// listeners/send_receipt.go
package listeners

import (
	"context"

	"go.laravel.com/mail"

	"app/events"
	"app/mails"
)

type SendReceipt struct {
	OrderID int64
	Email   string
}

func QueueReceipt(e events.OrderPlaced) SendReceipt {
	return SendReceipt{OrderID: e.OrderID, Email: e.Email}
}

func (j SendReceipt) Handle(ctx context.Context) error {
	receipt := mails.OrderReceipt{OrderID: j.OrderID}

	return mail.To(mail.Addr(j.Email)).Send(ctx, receipt)
}
```

使用 `laravel.ListenQueued` 注册该监听器，它会从函数的参数中获取事件类型：

```go
var All = []laravel.Listener{
	laravel.ListenQueued(QueueReceipt),
}
```

现在分发 `OrderPlaced` 会推送一个 `SendReceipt` 任务，从而由 [队列工作进程](/go/docs/0.x/queues#running-the-worker) 执行监听器的工作，而该事件的其他监听器仍会在分发时同步运行。Laravel 会自动将每个队列监听器的任务类型添加到队列的任务列表中，因此你无需在 `jobs.All` 中列出它。在数据库事务内部，该任务只会在事务提交后才被推送，就像任何 [队列任务](/go/docs/0.x/queues#jobs-and-database-transactions) 一样。

该任务是一个普通任务，因此它的 `Handle` 方法可以 [释放、删除或使本次运行失败](/go/docs/0.x/queues#releasing-deleting-and-failing)。队列会将任务的字段存储为 JSON，因此请像 `QueueReceipt` 那样，从事件中复制工作所需的 ID 和值。任务字段也可以持有 [模型](/go/docs/0.x/queues#models-in-jobs)，工作进程会在运行 `Handle` 之前重新从数据库中读取该模型。如果届时该模型的记录已被删除，工作进程会直接删除该任务而不运行它，除非任务的选项设置了 `FailWhenMissingModels`。

<a id="queue-options" name="queue-options"></a>
### 队列选项

收据邮件可能适合放在 `emails` 队列中，并在邮件服务商出现故障时获得几次重试机会。为任务添加 `JobOptions` 方法，即可像对 [任何任务](/go/docs/0.x/queues#job-options) 一样选择其队列、尝试次数、退避策略和超时时间：

```go
func (SendReceipt) JobOptions() queue.Options {
	return queue.Options{
		Queue:   "emails",
		Tries:   3,
		Backoff: []time.Duration{time.Minute},
	}
}
```

要将任务推送到另一个连接，或者延迟执行它，请在 `listeners.All` 中注册该监听器时对其调用 `Connection` 和 `Delay`：

```go
laravel.ListenQueued(QueueReceipt).Connection("redis").Delay(10 * time.Minute)
```

队列会以其类型的名称（例如 `app/listeners.SendReceipt`）存储任务。在重命名或移动仍有任务等待执行的队列监听器之前，请为该任务提供一个返回旧名称的 [`JobName`](/go/docs/0.x/queues#job-names) 方法。

<a id="job-methods" name="job-methods"></a>
### 任务方法

当队列监听器需要除了 `Handle` 之外的更多能力时，可以为它的任务提供下表中 `Handle` 之下的任意可选方法：

| 方法 | 用途 |
| --- | --- |
| `Handle(ctx) error` | 在工作进程上运行监听器的工作。 |
| `Failed(ctx, err) error` | 当任务 [彻底失败](/go/docs/0.x/queues#handling-failures) 时进行清理。 |
| `ShouldQueue() bool` | 返回 `false` 以跳过为此事件推送任务。 |
| `JobOptions() queue.Options` | 选择任务的队列、尝试次数、退避策略、超时时间以及 [防抖](#debouncing-listeners)。 |
| `Middleware() []queue.Middleware` | 返回包裹 `Handle` 的 [任务中间件](/go/docs/0.x/queues#job-middleware)。 |
| `DebounceID() string` | 对 [防抖](#debouncing-listeners) 运行进行分组。 |

例如，下面这个监听器会为金额达到或超过 $50 的订单发放礼品卡（`Total` 的单位为美分），并在所有尝试均失败时记录一条警告日志：

```go
// listeners/reward_gift_card.go
package listeners

import (
	"context"
	"log/slog"

	"go.laravel.com/model"
	"go.laravel.com/queue"

	"app/events"
	"app/models"
)

type RewardGiftCard struct {
	OrderID int64
	Total   int64
}

func QueueGiftCard(e events.OrderPlaced) RewardGiftCard {
	return RewardGiftCard{OrderID: e.OrderID, Total: e.Total}
}

func (j RewardGiftCard) ShouldQueue() bool {
	return j.Total >= 5000
}

func (RewardGiftCard) JobOptions() queue.Options {
	return queue.Options{Queue: "rewards", Tries: 3}
}

func (j RewardGiftCard) Handle(ctx context.Context) error {
	return model.Create(ctx, &models.GiftCard{OrderID: j.OrderID, Amount: 500})
}

func (j RewardGiftCard) Failed(ctx context.Context, err error) error {
	slog.WarnContext(ctx, "Couldn't reward a gift card.", "order", j.OrderID, "error", err)

	return nil
}
```

`ShouldQueue` 会在任务推送之前运行，因此被跳过的事件永远不会进入队列。

<a id="debouncing-listeners" name="debouncing-listeners"></a>
### 监听器防抖

当某个事件在短时间内连续重复触发时，你可能只想处理最后一次。例如，在一分钟内保存了五次个人资料的用户应该只收到一封确认邮件，而不是五封。监听 [`model.Updated[models.User]`](/go/docs/0.x/models#events) 事件，并为任务提供 `DebounceFor` 选项以及用于对相关事件分组的 `DebounceID` 方法：

```go
// listeners/send_profile_updated_email.go
package listeners

import (
	"context"
	"strconv"
	"time"

	"go.laravel.com/mail"
	"go.laravel.com/model"
	"go.laravel.com/queue"

	"app/mails"
	"app/models"
)

type SendProfileUpdatedEmail struct {
	User models.User `queue:"model"`
}

func QueueProfileUpdatedEmail(e model.Updated[models.User]) SendProfileUpdatedEmail {
	return SendProfileUpdatedEmail{User: e.Model}
}

func (SendProfileUpdatedEmail) JobOptions() queue.Options {
	return queue.Options{DebounceFor: time.Minute}
}

func (j SendProfileUpdatedEmail) DebounceID() string {
	return strconv.FormatInt(j.User.ID, 10)
}

func (j SendProfileUpdatedEmail) Handle(ctx context.Context) error {
	return mail.To(j.User).Send(ctx, mails.ProfileUpdated{User: j.User})
}
```

现在每位用户会在最后一次更新的一分钟后收到一封邮件。如果没有 `DebounceID`，每次新的 `SendProfileUpdatedEmail` 任务都会替换掉之前的所有任务（跨越所有用户）。为确保在用户持续不断保存时邮件依然能够发出，可以使用 `MaxWait` 限制最长等待时间，例如 `queue.Options{DebounceFor: time.Minute, MaxWait: 5 * time.Minute}`。

队列会在你默认的 [缓存](/go/docs/0.x/cache) 存储中追踪防抖任务，因此请使用所有服务器共享的存储，例如 `database` 或 `redis`。要了解更多关于防抖选项的信息，请查阅队列指南中关于 [防抖任务](/go/docs/0.x/queues#debounced-jobs) 的章节。
<a id="database-transactions" name="database-transactions"></a>
## 数据库事务

在[数据库事务](/go/docs/0.x/database#transactions)内分发的事件，会等到最外层事务提交后才运行其监听器。如果事务回滚，Laravel 会丢弃待处理的事件，因此监听器绝不会发送回执或读取从未保存的数据行。在事务之外，`Dispatch` 会立即运行监听器。[任务](/go/docs/0.x/queues#jobs-and-database-transactions)和[事件广播](/go/docs/0.x/broadcasting#delivery-and-transactions)也会等待事务提交。

例如，这个版本的 `PlaceOrder` 会一起保存订单及其支付记录，并且只在两者都提交后才分发 `OrderPlaced`：

```go
// store/orders.go
package store

import (
	"context"

	"go.laravel.com/db"
	"go.laravel.com/event"
	"go.laravel.com/model"

	"app/events"
	"app/models"
)

func PlaceOrder(ctx context.Context, customer models.User, total int64) (models.Order, error) {
	order := models.Order{UserID: customer.ID, Total: total}
	err := db.Transaction(ctx, func(ctx context.Context) error {
		if err := model.Create(ctx, &order); err != nil {
			return err
		}

		payment := models.Payment{OrderID: order.ID, Amount: total}
		if err := model.Create(ctx, &payment); err != nil {
			return err
		}

		return event.Dispatch(ctx, events.OrderPlaced{
			OrderID: order.ID,
			Email:   customer.Email,
			Total:   total,
		})
	})

	return order, err
}
```

在事务内部，`Dispatch` 会立即返回 `nil` 并暂存该事件，直到事务提交。如果某个暂存的监听器在提交后失败，由于订单已经保存，`db.Transaction` 会[上报](/go/docs/0.x/errors#reporting-and-carrying-on)监听器的错误并返回 `nil`。要了解更多关于等待提交后执行的工作，请参阅数据库指南中关于[提交后工作](/go/docs/0.x/database#after-commit-work)的章节。

请使用 `db.Transaction` 传递给其函数的 `ctx` 来分发事件。来自该函数外部的上下文（例如处理器中的 `r`）并不在事务中，因此使用它进行分发会立即在提交前运行监听器。

<a id="running-listeners-in-the-transaction" name="running-listeners-in-the-transaction"></a>
### 在事务中运行监听器

有些监听器必须参与事务本身，例如用于预留库存的监听器，它应当与订单一起成功或回滚。使用 `laravel.ListenAtDispatch` 注册这类监听器，这样它们就会在你分发事件时立即运行，而不是等待事务提交：

```go
// listeners/reserve_stock.go
package listeners

import (
	"context"

	"go.laravel.com/model"

	"app/events"
	"app/models"
)

func ReserveStock(ctx context.Context, e events.OrderPlaced) error {
	return model.Create(ctx, &models.Reservation{OrderID: e.OrderID})
}
```

```go
var All = []laravel.Listener{
	laravel.ListenAtDispatch(ReserveStock),
	laravel.ListenQueued(QueueReceipt),
}
```

监听器会收到处于事务中的分发 `ctx`，因此它的写入操作会随订单一起提交或回滚。它返回的错误会导致 `Dispatch` 失败，而从事务函数中返回该错误则会使事务回滚。该事件的其他监听器仍会等待事务提交。请保持这些监听器足够快速，因为在它们运行期间事务会一直持有行锁。

有些事件整体上就属于事务内部，例如 `StockReserved` 事件，它的每个监听器都会写入必须随订单一起回滚的数据行。要让某个事件的所有监听器（包括使用 `laravel.Listen` 注册的监听器）都在分发时运行，请为该事件提供一个返回 `true` 的 `AtDispatch` 方法：

```go
type StockReserved struct {
	OrderID int64
}

func (StockReserved) AtDispatch() bool {
	return true
}
```

<a id="testing-events" name="testing-events"></a>
## 测试事件

在测试分发事件的代码时，你通常希望检查它是否分发了正确的事件，并单独测试各个监听器。`eventtest.New` 会在你的测试应用中安装一个替身（fake），用于记录已分发的事件而不是运行它们的监听器。将测试客户端传递给它，然后对它返回的替身进行断言：

```go
// tests/feature/orders_test.go
package feature_test

import (
	"testing"

	"go.laravel.com/eventtest"

	"app/database/factories"
	"app/events"
	"app/tests"
)

func TestPlacingAnOrderDispatchesAnEvent(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)
	dispatched := eventtest.New(client)

	client.ActingAs(&user).
		PostJSON("/api/orders", map[string]any{"total": 2500}).
		AssertCreated()

	dispatched.AssertDispatched[events.OrderPlaced]()

	dispatched.AssertDispatched(func(e events.OrderPlaced) bool {
		return e.Email == user.Email && e.Total == 2500
	})

	dispatched.AssertDispatchedTimes[events.OrderPlaced](1)
}
```

你也可以调用 `AssertNotDispatched`（接受一个类型或匹配函数）以及 `AssertNothingDispatched()`。要直接检查已记录的事件，`dispatched.Dispatched[events.OrderPlaced]()` 会按事件分发的顺序返回它们。

该替身也会记录模型事件，例如工厂创建用户时触发的 `model.Created[models.User]` 事件。请像上面的测试那样，在安装替身之前先创建测试所需的数据行，这样替身就只会记录请求期间分发的事件。每个测试都会通过 `tests.New` 构建自己的应用实例，因此并行运行的测试永远不会看到彼此的事件。

<a id="faking-selected-events" name="faking-selected-events"></a>
### 仅模拟选定的事件

如果只想模拟特定事件，同时让所有其他事件照常运行其监听器，请使用 `eventtest.Only` 指定它们：

```go
dispatched := eventtest.New(client,
	eventtest.Only(events.OrderPlaced{}, events.OrderCancelled{}),
)
```

要模拟除特定事件之外的所有事件，请使用 `eventtest.Except`，例如 `eventtest.New(client, eventtest.Except(events.OrderShipped{}))`。

<a id="testing-a-listener" name="testing-a-listener"></a>
### 测试监听器

要测试单个监听器而不运行同一事件的其他监听器，请使用 `client.Context()` 和一个事件来调用该监听器。该上下文（Context）携带着被测应用，因此监听器的查询会在测试数据库上运行，而且你在客户端上安装的替身（例如[邮件替身](/go/docs/0.x/mail#testing)）同样适用于该监听器：

```go
func TestReservingStock(t *testing.T) {
	client := tests.New(t)

	if err := listeners.ReserveStock(client.Context(), events.OrderPlaced{OrderID: 42}); err != nil {
		t.Fatal(err)
	}

	client.AssertDatabaseHas("reservations", db.Values{"order_id": 42})
}
```

使用 [`RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database) 时，即使测试随后会回滚所有更改，等待提交的监听器仍会在你应用自身的事务提交后运行。

<a id="testing-queued-listeners" name="testing-queued-listeners"></a>
### 测试队列监听器

队列监听器会推送一个任务。要验证分发事件是否已将监听器的任务加入队列，请使用[队列替身](/go/docs/0.x/queues#faking-the-queue)：

```go
func TestPlacingAnOrderQueuesTheReceipt(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)
	queued := queuetest.New(client)

	client.ActingAs(&user).
		PostJSON("/api/orders", map[string]any{"total": 2500}).
		AssertCreated()

	queued.AssertPushed(func(job queuetest.Job[listeners.SendReceipt]) bool {
		return job.Job.Email == user.Email && job.Queue == "emails"
	})
}
```

由于事件替身会完全阻止监听器运行，因此当同时安装这两个替身时，没有任何任务会进入队列。在测试队列监听器时，请单独使用队列替身。

要测试任务本身的执行逻辑（例如释放重新入队或失败处理），请用你的函数构建该任务，并使用 [`client.Attempt`](/go/docs/0.x/queues#testing-a-job) 运行一次尝试：

```go
job := listeners.QueueReceipt(events.OrderPlaced{
	OrderID: 42,
	Email:   "taylor@example.com",
	Total:   2500,
})

client.Attempt(job).AssertSucceeded()
```
