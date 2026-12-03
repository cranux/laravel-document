# 事件

- [简介](#introduction)
- [定义事件](#defining-events)
- [定义监听器](#defining-listeners)
    - [发现标记的监听器](#discovering-tagged-listeners)
    - [注册监听器](#registering-listeners)
- [分发事件](#dispatching-events)
    - [失败处理](#failures-and-cancellation)
    - [后台分发](#background-dispatch)
- [队列监听器](#queued-listeners)
    - [队列选项](#queue-options)
    - [监听器结构体](#listener-structs)
    - [监听器防抖](#debouncing-listeners)
- [数据库事务](#database-transactions)
    - [在事务中运行监听器](#running-listeners-in-the-transaction)
- [测试事件](#testing-events)
    - [模拟指定事件](#faking-selected-events)
    - [测试监听器](#testing-a-listener)
    - [测试队列监听器](#testing-queued-listeners)

<a id="introduction" name="introduction"></a>
## 简介

事件为解耦应用程序的各个部分提供了一种简洁的方式，使单个操作能够触发多个副作用。当客户下单时，你可能需要发送电子邮件收据、记录审计日志条目以及通知仓库。与其让下单逻辑随着每一个新步骤不断膨胀，不如分发一个 `OrderPlaced` 事件，让独立的监听器对其做出响应。

事件是一个普通的 Rust 结构体，而监听器是一个标记了 `#[listener]` 的异步函数。Laravel 会在应用程序启动时自动发现你的监听器，因此无需手动注册。模型在创建、更新或删除时也会分发[模型事件](/rust/docs/0.x/models#events)，而[事件广播](/rust/docs/0.x/broadcasting)则允许你通过 WebSocket 将事件推送到浏览器。

<a id="defining-events" name="defining-events"></a>
## 定义事件

事件是一个派生了 `Event` 的结构体。新应用程序将事件存放在 `src/events/` 目录中：

```rust
use laravel::event::Event;

#[derive(Event)]
pub struct OrderPlaced {
    pub order_id: i64,
    pub email: String,
    pub total: i64,
}
```

事件存储拥有所有权的值（例如 `String` 而非 `&str`），因此请克隆或复制监听器所需的任何数据，而不是从请求中借用。

<a id="defining-listeners" name="defining-listeners"></a>
## 定义监听器

监听器是一个带有 `#[listener]` 注解的异步函数。它的第一个参数是 `Event<T>`（可解引用为你的事件结构体），并且返回 `()` 或 `laravel::Result<()>`。新应用程序将监听器存放在 `src/listeners/` 目录中。例如，以下监听器会发送一个 `OrderReceipt` [邮件类](/rust/docs/0.x/mail#writing-mailables)：

```rust
use laravel::event::{Event, listener};
use laravel::mail;

use crate::events::OrderPlaced;
use crate::mail::OrderReceipt;

#[listener]
pub async fn send_receipt(event: Event<OrderPlaced>) -> laravel::Result<()> {
    mail::to(&event.email)
        .send(OrderReceipt {
            order_id: event.order_id,
        })
        .await?;

    Ok(())
}
```

与 HTTP 处理器类似，监听器可以在事件参数之后按任意顺序通过 `Inject<T>` 接收[服务](/rust/docs/0.x/container)，以及通过 `Section<T>` 接收[配置区块](/rust/docs/0.x/configuration#your-own-config-sections)。

<a id="discovering-tagged-listeners" name="discovering-tagged-listeners"></a>
### 发现标记的监听器

Laravel 会自动发现应用程序 `app` 库 crate 中的 `#[listener]` 函数。你可以将它们放在任何模块中，只要 `src/lib.rs` 声明了该模块使其参与编译即可。新应用程序会声明 `pub mod listeners` 并将监听器标记为 `pub`，以便测试可以直接引用它们。

扩展包可以在其服务提供者的 `register` 方法中启用监听器发现：

```rust
use laravel::container::Registrar;

fn register(&self, app: &mut Registrar) {
    app.events().discover(env!("CARGO_CRATE_NAME"));
}
```

如果你的应用程序的库 crate 名称不是 `app`，请在 `src/app.rs` 的 `with_events` 中调用 `events.discover(env!("CARGO_CRATE_NAME"))`。

<a id="registering-listeners" name="registering-listeners"></a>
### 注册监听器

要在不使用 `#[listener]` 的情况下注册监听器（例如内联闭包或在其他 crate 中定义的函数），请在 `src/app.rs` 的 `with_events` 中调用 `events.listen`。Laravel 会根据监听器的第一个参数推断事件类型：

```rust
use laravel::event::Event;

Application::configure()
    .with_events(|events, _config| {
        events.listen(async |event: Event<OrderPlaced>| {
            tracing::info!(order_id = event.order_id, "Order placed");
        });
    })
```

扩展包可以在其服务提供者的 `register` 方法中使用 `app.events().listen(..)` 手动注册监听器。

> [!WARNING]
> 请勿同时将 `#[listener]` 函数传递给 `events.listen`，否则每次分发事件时该函数都会运行两次。

<a id="dispatching-events" name="dispatching-events"></a>
## 分发事件

在事件实例上调用 `dispatch` 以通知其监听器。例如，给定一个 `Order` [模型](/rust/docs/0.x/models)，此函数会创建订单并分发 `OrderPlaced`：

```rust
use laravel::model::create;

use crate::events::OrderPlaced;
use crate::models::{Order, User};

pub async fn place_order(user: &User, total: i64) -> laravel::Result<Order> {
    let order = create!(Order {
        user_id: user.id,
        total,
    })
    .await?;

    OrderPlaced {
        order_id: order.id,
        email: user.email.clone(),
        total,
    }
    .dispatch()
    .await?;

    Ok(order)
}
```

`dispatch` 会按顺序调用该事件的监听器，并在所有监听器完成后解析。

<a id="failures-and-cancellation" name="failures-and-cancellation"></a>
### 失败处理

如果某个监听器返回错误，其余所有监听器都会被跳过，且 `dispatch` 会返回该错误。使用 `?` 传播错误的处理器将返回一个[错误响应](/rust/docs/0.x/errors)。为了防止单个监听器的失败导致整个请求失败，可以上报该错误而不是返回它：

```rust
let event = OrderPlaced {
    order_id: order.id,
    email: user.email.clone(),
    total,
};

if let Err(error) = event.dispatch().await {
    laravel::report(error);
}
```

在[数据库事务](#database-transactions)内部，监听器会在事务提交后运行，因此监听器错误将改由 `db::transaction` 返回。

<a id="background-dispatch" name="background-dispatch"></a>
### 后台分发

当请求不需要等待监听器完成时，可以调用 `dispatch_background`。它会在当前进程内的后台任务中启动监听器，并立即返回而无需 `.await`：

```rust
OrderPlaced {
    order_id: order.id,
    email: user.email.clone(),
    total,
}
.dispatch_background()?;
```

由于没有调用方等待该任务，Laravel 会自动[上报](/rust/docs/0.x/errors)任何监听器错误。在[数据库事务](#database-transactions)内部，后台任务仅在事务提交后才会启动，回滚则会将其丢弃。在优雅停机期间，服务器最多会等待正在运行的后台事件处理完成，等待时长上限为 `SERVER_SHUTDOWN_TIMEOUT`。

> [!WARNING]
> 后台事件仅保存在内存中且不会重试，因此崩溃或重启可能会导致其丢失。对于必须可靠完成的工作，请使用[队列监听器](#queued-listeners)。

<a id="queued-listeners" name="queued-listeners"></a>
## 队列监听器

当监听器执行发送电子邮件或调用第三方 API 等耗时工作时，可以使用 `#[listener(queued)]` 在你的[队列](/rust/docs/0.x/queues)上运行它。由于队列会将事件序列化保存，直到工作进程对其进行处理，因此该事件还必须派生 `Queueable`：

```rust
use laravel::event::{Event, listener};
use laravel::mail;
use laravel::queue::Queueable;

use crate::mail::OrderReceipt;

#[derive(Event, Queueable)]
pub struct OrderPlaced {
    pub order_id: i64,
    pub email: String,
    pub total: i64,
}

#[listener(queued)]
pub async fn send_receipt(event: Event<OrderPlaced>) -> laravel::Result<()> {
    mail::to(&event.email)
        .send(OrderReceipt {
            order_id: event.order_id,
        })
        .await?;

    Ok(())
}
```

现在分发该事件时，会推送一个包含该事件的任务，从而由[队列工作进程](/rust/docs/0.x/queues#running-the-worker)异步执行该监听器，而任何非队列监听器仍会内联同步运行。在数据库事务内部，与任何[队列任务](/rust/docs/0.x/queues#database-transactions)一样，任务仅在事务提交后才会被推送。

队列监听器的行为与[任务](/rust/docs/0.x/queues#inside-a-job)类似。在 `Event<T>` 之后，它们可以接收 `Inject<T>` 服务、`Section<T>` 配置区块，以及用于释放、删除或使任务失败的 `&Attempt`。事件字段也可以持有[模型](/rust/docs/0.x/queues#models-in-jobs)，工作进程会在调用监听器之前从数据库中重新加载这些模型。如果在那之前模型的数据库行已被删除，工作进程会直接删除该任务而不调用监听器，除非该监听器设置了 `fail_when_missing_models` 选项。

<a id="queue-options" name="queue-options"></a>
### 队列选项

`#[listener(queued, ..)]` 支持所有 [`#[job]` 选项](/rust/docs/0.x/queues#job-options)（例如 `queue`、`tries`、`backoff` 和 `timeout`），以及 `connection` 和 `delay`：

```rust
#[listener(
    queued,
    connection = "redis",
    queue = "emails",
    delay = 10.minutes(),
    tries = 3,
    backoff = 1.minutes(),
)]
pub async fn send_receipt(event: Event<OrderPlaced>) -> laravel::Result<()> {
    // Email the receipt...
    todo!()
}
```

Laravel 使用监听器的模块路径来标识队列任务，例如 `app::listeners::send_receipt`。在重命名或移动仍可能有队列任务正在等待执行的监听器之前，请通过设置 `name = "app::listeners::send_receipt"` 来保持兼容性。

<a id="listener-structs" name="listener-structs"></a>
### 监听器结构体

当队列监听器除了 `handle` 之外还需要其他钩子时，请将 `#[listener(queued)]` 放置在单元结构体的 `impl` 块上。实现一个异步 `handle` 函数以及以下任意可选钩子（均不接收 `self`）：

| 函数 | 参数 | 用途 |
| --- | --- | --- |
| `handle` | `Event<T>`，以及服务、配置区块和 `&Attempt` | 在工作进程上执行监听器。 |
| `failed` | `Event<T>`、`&laravel::Error`，以及服务、配置区块和 `&Attempt` | 当任务[永久失败](/rust/docs/0.x/queues#handling-failures)时进行清理。 |
| `should_queue` | `&T` | 返回 `false` 以跳过将该监听器加入此事件的队列。 |
| `middleware` | `&T` | 返回包裹该监听器的[任务中间件](/rust/docs/0.x/queues#job-middleware)。 |
| `debounce_id` | `&T` | 对[防抖](#debouncing-listeners)监听器运行进行分组。 |

例如，以下监听器会为 50 美元或以上（`total` 以美分为单位）的订单发放礼品卡，并在所有重试均失败时记录一条警告日志：

```rust
use laravel::event::{Event, listener};
use laravel::model::create;

use crate::events::OrderPlaced;
use crate::models::GiftCard;

pub struct RewardGiftCard;

#[listener(queued, queue = "rewards", tries = 3)]
impl RewardGiftCard {
    fn should_queue(event: &OrderPlaced) -> bool {
        event.total >= 5000
    }

    async fn handle(event: Event<OrderPlaced>) -> laravel::Result<()> {
        create!(GiftCard {
            order_id: event.order_id,
            amount: 500,
        })
        .await?;

        Ok(())
    }

    async fn failed(event: Event<OrderPlaced>, error: &laravel::Error) {
        tracing::warn!(
            order_id = event.order_id,
            %error,
            "Couldn't reward a gift card",
        );
    }
}
```

`should_queue` 会在任务被推送前运行，因此被跳过的监听器永远不会触及队列。

<a id="debouncing-listeners" name="debouncing-listeners"></a>
### 监听器防抖

当某个事件在短时间内连续重复触发时，你可能只想处理最后一次触发。例如，用户在一分钟内保存了五次个人资料，应该只收到一封确认邮件，而不是五封。监听 [`Updated<User>`](/rust/docs/0.x/models#events) 模型事件，并配合 `debounce_for` 和用于分组相关事件的 `debounce_id`：

```rust
use laravel::event::{Event, listener};
use laravel::mail;
use laravel::model::Updated;

use crate::mail::ProfileUpdated;
use crate::models::User;

pub struct SendProfileUpdatedEmail;

#[listener(queued, debounce_for = 1.minutes())]
impl SendProfileUpdatedEmail {
    fn debounce_id(event: &Updated<User>) -> i64 {
        event.model.id
    }

    async fn handle(event: Event<Updated<User>>) -> laravel::Result<()> {
        mail::to(&event.model.email)
            .send(ProfileUpdated {
                user: event.model.clone(),
            })
            .await?;

        Ok(())
    }
}
```

现在，每位用户只会在其最后一次更新的一分钟后收到一封邮件。如果没有 `debounce_id`，所有用户的每次 `Updated<User>` 事件都会共享同一个防抖键。为了保证当用户持续不断保存时监听器仍能运行，可以使用 `max_wait` 来限制最大等待时间，例如 `#[listener(queued, debounce_for = 1.minutes(), max_wait = 5.minutes())]`。

防抖任务在你的默认[缓存](/rust/docs/0.x/cache)存储中进行追踪，因此在多服务器运行时请使用共享存储（如 `database` 或 `redis`）。你可以在[防抖任务](/rust/docs/0.x/queues#debounced-jobs)文档中了解更多关于防抖选项的信息。

<a id="database-transactions" name="database-transactions"></a>
## 数据库事务

在[数据库事务](/rust/docs/0.x/database#transactions)内部分发的事件会等到最外层事务提交后才运行其监听器。如果事务回滚，待处理的事件会被丢弃，从而确保监听器永远不会发送收据或读取未提交的数据行。在事务之外，`dispatch` 会立即运行监听器。[任务](/rust/docs/0.x/queues#database-transactions)和[事件广播](/rust/docs/0.x/broadcasting#delivery-and-transactions)同样会等待事务提交。

例如，以下版本的 `place_order` 会原子性地保存订单及其付款信息，并且仅在两者都提交后才分发 `OrderPlaced`：

```rust
use laravel::db;
use laravel::model::create;

use crate::events::OrderPlaced;
use crate::models::{Order, Payment, User};

pub async fn place_order(user: &User, total: i64) -> laravel::Result<Order> {
    let order = db::transaction(async |_| {
        let order = create!(Order {
            user_id: user.id,
            total,
        })
        .await?;

        create!(Payment {
            order_id: order.id,
            amount: total,
        })
        .await?;

        OrderPlaced {
            order_id: order.id,
            email: user.email.clone(),
            total,
        }
        .dispatch()
        .await?;

        Ok(order)
    })
    .await?;

    Ok(order)
}
```

在事务内部，`dispatch` 会立即返回 `Ok`，并将执行推迟到提交之后。如果被推迟的监听器在提交后失败，`db::transaction` 会返回 `AfterCommitError`，而数据库更改仍保持已提交状态。由于订单已经保存，请避免重试该事务。你可以在[数据库事务](/rust/docs/0.x/database#after-commit-work-from-business-logic)文档中了解更多关于处理提交后失败的内容。
<a id="running-listeners-in-the-transaction" name="running-listeners-in-the-transaction"></a>
### 在事务中运行监听器

有些监听器必须直接参与事务本身，例如预留库存，它应当与订单一同成功或回滚。使用 `#[listener(at_dispatch)]` 注解这些监听器，使其在调用 `dispatch` 时立即运行，而不是等待事务提交：

```rust
use laravel::event::{Event, listener};
use laravel::model::create;

use crate::events::OrderPlaced;
use crate::models::Reservation;

#[listener(at_dispatch)]
pub async fn reserve_stock(event: Event<OrderPlaced>) -> laravel::Result<()> {
    create!(Reservation {
        order_id: event.order_id,
    })
    .await?;

    Ok(())
}
```

由于 `dispatch` 会在返回前运行 `at_dispatch` 监听器，它们的数据库写入操作会随外层事务一起提交或回滚，并且使用 `?` 传播错误也会回滚该事务。该事件的其他所有监听器仍会等待事务提交。请确保 `at_dispatch` 监听器执行迅速，因为在其执行期间事务会一直持有行锁。

若要在分发时运行某个事件的所有监听器，请使用 `#[event(at_dispatch)]` 标记该事件结构体。在 `with_events` 中手动注册监听器时，请调用 `events.listen_at_dispatch(reserve_stock)`。

<a id="testing-events" name="testing-events"></a>
## 测试事件

在测试会分发事件的代码时，你通常希望断言预期事件已被分发，并将监听器分开单独测试。调用 `event::fake()` 可以在不执行监听器的情况下记录已分发的事件，随后对返回的模拟对象运行断言：

```rust
use laravel::event;
use laravel::model::create;
use laravel::testing::prelude::*;
use serde_json::json;

use app::events::OrderPlaced;
use app::models::User;

#[laravel::test]
async fn placing_an_order_dispatches_an_event(app: Application) -> laravel::Result<()> {
    let user = create!(User {
        name: "Taylor",
        email: "taylor@example.com",
        password: "password",
    })
    .await?;

    let events = event::fake();

    app.post("/orders")
        .acting_as(&user)
        .json(json!({ "total": 2500 }))
        .await
        .assert_created();

    events.assert_dispatched::<OrderPlaced>();

    events.assert_dispatched_where::<OrderPlaced>(|event| {
        event.email == "taylor@example.com" && event.total == 2500
    });

    events.assert_dispatched_times::<OrderPlaced>(1);

    Ok(())
}
```

你也可以调用 `assert_not_dispatched::<T>()`、`assert_not_dispatched_where` 和 `assert_nothing_dispatched()`。若要直接检查已记录的事件，`events.dispatched::<OrderPlaced>()` 会按分发顺序返回它们。

该模拟对象会在其句柄的生命周期内保持激活状态；丢弃该句柄即可恢复正常的事件分发。每个测试应用都会维护一个相互隔离的模拟实例，因此并发测试之间绝不会看到彼此的事件。

<a id="faking-selected-events" name="faking-selected-events"></a>
### 模拟指定事件

若只想模拟特定事件，同时让其他所有事件正常执行其监听器，可在运行你的应用代码之前链式调用 `.only::<T>()`：

```rust
let events = event::fake()
    .only::<OrderPlaced>()
    .only::<OrderCancelled>();
```

若要模拟除特定事件之外的所有事件，请链式调用 `.except::<T>()`，例如 `event::fake().except::<OrderShipped>()`。

<a id="testing-a-listener" name="testing-a-listener"></a>
### 测试监听器

若要隔离测试单个监听器而不运行同一事件的其他监听器，请将该监听器和事件实例传递给 `app.listener`。监听器会正常解析其注入的服务，因此[替换的模拟服务](/rust/docs/0.x/testing#swapping-services)以及诸如[邮件模拟](/rust/docs/0.x/mail#testing)等辅助工具都能按预期工作：

```rust
use laravel::mail;
use laravel::testing::prelude::*;

use app::events::OrderPlaced;
use app::listeners::send_receipt;
use app::mail::OrderReceipt;

#[laravel::test]
async fn customers_get_a_receipt(app: Application) -> laravel::Result<()> {
    let mail = mail::fake();

    app.listener(
        send_receipt,
        OrderPlaced {
            order_id: 42,
            email: "taylor@example.com".into(),
            total: 2500,
        },
    )
    .await?;

    mail.assert_sent_where::<OrderReceipt>(|email| email.has_to("taylor@example.com"));

    Ok(())
}
```

`app.listener` 会返回监听器产生的任何错误。对于队列监听器，`app.listener` 会将其任务推送到队列中；由于测试环境会使用 `sync` 队列连接（即使监听器指定了自定义的 `connection`），该任务会在 `app.listener` 返回前执行完成。

<a id="testing-queued-listeners" name="testing-queued-listeners"></a>
### 测试队列监听器

队列监听器会推送一个解引用为该事件的 `Queued<L>` 任务。若要验证分发事件是否已将该监听器加入队列，请使用[队列模拟](/rust/docs/0.x/queues#faking-the-queue)：

```rust
use laravel::event::Queued;
use laravel::model::create;
use laravel::queue;
use laravel::testing::prelude::*;
use serde_json::json;

use app::listeners::send_receipt;
use app::models::User;

#[laravel::test]
async fn placing_an_order_queues_the_receipt(app: Application) -> laravel::Result<()> {
    let user = create!(User {
        name: "Taylor",
        email: "taylor@example.com",
        password: "password",
    })
    .await?;

    let queue = queue::fake();

    app.post("/orders")
        .acting_as(&user)
        .json(json!({ "total": 2500 }))
        .await
        .assert_created();

    queue.assert_pushed_where::<Queued<send_receipt>>(|job| {
        job.email == "taylor@example.com" && job.queue() == "emails"
    });

    Ok(())
}
```

由于 `event::fake()` 会完全阻止监听器运行，当两者同时启用时，没有任何内容会进入队列。在测试队列监听器时，请单独使用 `queue::fake()`。

若要测试单次任务尝试的行为（例如释放或失败），请直接使用 [`app.job`](/rust/docs/0.x/queues#testing-a-job) 运行该队列监听器任务：

```rust
app.job(Queued::<send_receipt>::new(OrderPlaced {
    order_id: 42,
    email: "taylor@example.com".into(),
    total: 2500,
}))
.await
.assert_succeeded();
```
