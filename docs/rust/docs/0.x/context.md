# 上下文（Context）

- [简介](#introduction)
- [添加到上下文](#adding-to-the-context)
    - [隐藏值](#hidden-values)
- [使用 once 进行记忆化](#memoizing-with-once)
    - [带键的值](#keyed-values)
    - [Once 闭包](#once-closures)
- [派生任务](#spawned-tasks)

<a id="introduction" name="introduction"></a>
## 简介

你的应用程序处理的每个请求和控制台命令都在其自身的上下文中运行，这是一个 [Tokio task-local](https://docs.rs/tokio/latest/tokio/macro.task_local.html) 值，用于保存你的应用程序以及属于该请求或命令的值。

在应用程序的深层逻辑中，函数经常需要获取配置值、路由 URL 或某个服务。你无需将应用程序实例一路向下传递给每个可能需要它的函数，而是可以在任何函数中调用 `laravel::config`、`laravel::url::route` 和 `laravel::resolve` 等辅助函数，它们会直接从上下文中读取所需内容。

例如，应用程序中的任何函数都可以在不接收应用程序作为参数的情况下构建用户个人资料的 URL：

```rust
use crate::http::handlers::users;
use crate::models::User;

pub fn profile_url(user: &User) -> laravel::Result<String> {
    laravel::url::route(users::show, user.id)
}
```

队列任务、[队列监听器](/rust/docs/0.x/events#queued-listeners) 和计划任务也各自在独立的上下文中运行；当你的[测试](/rust/docs/0.x/testing#unit-and-application-tests)接收 `Application` 参数时，同样如此。

<a id="adding-to-the-context" name="adding-to-the-context"></a>
## 添加到上下文

在阅读日志时，你通常希望知道某一行日志来自哪个租户或用户。上下文可以为你保存这类信息。在该上下文中写入的每一行日志都会携带这些值，因此你可以轻松找到某个租户请求记录的所有日志。[中间件](/rust/docs/0.x/middleware)是添加这些值的理想位置：

```rust
use laravel::http::{Next, middleware};
use laravel::prelude::*;

#[middleware]
pub async fn identify_tenant(request: Request, next: Next) -> Response {
    // `acme.example.com` is the `acme` tenant...
    let tenant = request.host().split('.').next().unwrap_or_default().to_owned();

    laravel::context::add("tenant", tenant);

    next.run(request).await
}
```

再次添加相同的键会替换其原有的值。在请求后续阶段运行的任何代码都可以使用 `get` 读回该值；当键没有对应的值时，它会返回 `None`：

```rust
use laravel::context;

let tenant: Option<String> = context::get("tenant");
```

你也可以使用 `context::has("tenant")` 检查某个键是否存在，并使用 `context::forget("tenant")` 将其移除。

当请求结束时，Laravel 会移除你添加到其上下文中的值。[队列任务](/rust/docs/0.x/queues)在启动时会继承分发它的代码所拥有的上下文值，因此它的日志行会携带与该请求相同的租户信息。当任务失败时，上报的错误信息会包含这些值以及任务本身新添加的值。要查看这些值在纯文本或 JSON 格式日志文件中的呈现效果，请参阅日志指南中关于[添加上下文](/rust/docs/0.x/logging#adding-context)的章节。

<a id="hidden-values" name="hidden-values"></a>
### 隐藏值

对于只有你自己的代码才需要的值，可以使用 `add_hidden`，它不会将该值输出到日志中。你可以使用 `get_hidden` 读回该值，并使用 `forget_hidden` 将其移除：

```rust
use laravel::context;

context::add_hidden("plan", "pro");

let plan: Option<String> = context::get_hidden("plan");
```

<a id="memoizing-with-once" name="memoizing-with-once"></a>
## 使用 once 进行记忆化

有时，一个请求中的多个部分需要同一个值，例如处理器和共享的 Inertia 属性都要显示同一个计数值。与其查询两次，不如使用 `#[laravel::once]` 标记一个异步函数。该函数体在每个请求中只会执行一次，后续调用会直接获得首次结果的克隆。你可以将这些函数放在任意模块中，例如紧挨着模型的 `src/models/mod.rs`：

```rust
use crate::models::User;

#[laravel::once]
pub async fn user_count() -> laravel::Result<u64> {
    User::query().count().await
}
```

即使多个调用方同时请求，该函数体也只会执行一次。结果仅在当前请求期间被记忆，因此下一个请求到来时会重新执行该函数体。`once` 会像记忆其他结果一样记住错误，因此失败的查询在下一个请求之前不会重试。

每个调用方都会得到结果的克隆，因此该值必须实现 `Clone`。如果它未实现 `Clone`，或者体积较大（例如由数千行数据构建的报表），可以将其包裹在 `Arc` 中返回。这样所有调用方就会共享同一个值，而克隆 `Arc` 仅仅只是复制一个指针：

```rust
use std::sync::Arc;

use crate::reports::SalesReport;

#[laravel::once]
pub async fn sales_report() -> laravel::Result<Arc<SalesReport>> {
    Ok(Arc::new(SalesReport::build().await?))
}
```

<a id="keyed-values" name="keyed-values"></a>
### 带键的值

当函数接收参数时，`once` 会为每组参数分别记忆各自的结果。在同一次请求中调用两次 `find_user(1)` 只会查询一次数据库，而 `find_user(2)` 则会执行自己的查询并记忆其对应的结果：

```rust
use crate::models::User;

#[laravel::once]
pub async fn find_user(id: i64) -> laravel::Result<Option<User>> {
    User::find(id).await
}
```

参数必须是实现了 `Hash` 的拥有所有权的值，例如 `i64` 类型的 ID 或 `String`。例如，传递 `user.id` 而不是整个 `User`，传递 `slug.to_owned()` 而不是 `&str`。

<a id="once-closures" name="once-closures"></a>
### Once 闭包

若要在函数执行过程中记忆化某个值，可以传入一个闭包来调用 `laravel::once`，或者传入一个键和接收该键的闭包来调用 `laravel::once_for`：

```rust
use crate::models::User;

pub async fn find_user(id: i64) -> laravel::Result<Option<User>> {
    laravel::once_for(id, async |id| User::find(id).await).await
}
```

该闭包无法捕获外部变量，因此请将值所依赖的数据作为键传入。

<a id="spawned-tasks" name="spawned-tasks"></a>
## 派生任务

使用 `tokio::spawn` 派生的任务在启动时不会包含上下文，因为 task-local 值不会自动传递到新任务中。在其中调用辅助函数会发生 panic，并在错误消息中指出该辅助函数的名称：

```text
`laravel::url::to()` can only be used inside the application: while it handles a request or runs a command, in `Application::scope`, or in a task spawned with `laravel::task::spawn`
```

请改用 [`laravel::task::spawn`](/rust/docs/0.x/tasks#spawned-tasks)。它会将当前的上下文和 tracing span 一并传递到新任务中：

```rust
use laravel::task;

let handle = task::spawn(async { laravel::url::to("/users") });

let url = handle.await?;
```

该任务会共享同一个上下文，因此 `once` 依然只会计算每个值一次，并且该任务的日志行也会携带你[添加](#adding-to-the-context)的值。当你准备好同时运行更多任务时，[并发与任务指南](/rust/docs/0.x/tasks)将介绍如何同时执行多个操作，以及如何在后台运行任务而不让用户等待。
