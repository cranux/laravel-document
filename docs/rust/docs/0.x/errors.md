# 错误处理

- [简介](#introduction)
- [调试模式](#debug-mode)
- [返回错误](#returning-errors)
    - [定义你自己的错误](#defining-your-own-errors)
    - [自带状态码的错误](#errors-with-their-own-status)
    - [添加上下文](#adding-context)
- [HTTP 错误](#http-errors)
    - [满足条件时中止](#aborting-when-a-condition-holds)
    - [响应头](#headers)
- [无效输入](#invalid-input)
- [故障与预期结果](#failures-and-expected-outcomes)
    - [报告并继续执行](#reporting-and-carrying-on)
    - [Panic](#panics)
- [错误页面](#error-pages)
- [自定义错误处理器](#customizing-the-error-handler)
    - [报告错误](#reporting-errors)
    - [按类型忽略错误](#ignoring-errors-by-type)
    - [渲染错误](#rendering-errors)
    - [调整所有错误响应](#adjusting-every-error-response)
    - [将输入排除在旧输入之外](#keeping-input-out-of-old-input)
    - [来自扩展包的错误](#errors-from-packages)
    - [检查错误](#inspecting-errors)
- [测试错误](#testing-errors)

<a id="introduction" name="introduction"></a>
## 简介

当你创建新的 Laravel 项目时，错误处理已经为你配置好了。每当处理器返回错误时（例如请求的文章不存在或数据库查询失败），Laravel 都会将其转换为 HTTP 响应：为 API 客户端返回 JSON，为浏览器返回错误页面。当错误属于服务器[故障](#failures-and-expected-outcomes)时，Laravel 还会将其记录到日志中，以便你排查问题原因。

每当你需要自定义应用报告或渲染错误的方式时，请在 `src/app.rs` 中使用 `with_errors` 配置错误处理器。

<a id="debug-mode" name="debug-mode"></a>
## 调试模式

`APP_DEBUG` 环境变量控制当发生服务器故障时 Laravel 暴露的详细信息程度。当 `APP_DEBUG=true` 时，浏览器会收到一个详细的调试页面，显示错误内容、发生位置、原因链以及传入请求；而 JSON 响应则会包含错误的类型、文件和行号。

当 `APP_DEBUG=false` 时，Laravel 会将故障消息替换为 `"Server Error"`，以确保为你编写日志的内部消息永远不会泄露给用户。唯一的例外是通过 `abort_with` 主动为客户端抛出的故障，例如 `laravel::abort_with(503, "We're upgrading. Back in a minute.")`，该消息会包含在 JSON 响应中。

新应用会在 `.env` 中启用调试模式，以便本地开发：

```ini
APP_DEBUG=true
```

> [!WARNING]
> 在生产环境中请务必将 `APP_DEBUG` 设置为 `false`。调试页面会将堆栈跟踪、请求数据和内部错误消息暴露给用户。

<a id="returning-errors" name="returning-errors"></a>
## 返回错误

可能失败的处理器和中间件返回 `laravel::Result`。使用 `?` 时，任何实现了 `std::error::Error` 的类型都会自动转换为 `laravel::Error`，来自第三方库的 `anyhow::Error` 也是如此。除非该错误指定了状态码，否则 Laravel 会响应 `500 Internal Server Error`：

```rust
use laravel::prelude::*;

use crate::models::User;

pub async fn show(Params(id): Params<i64>) -> laravel::Result<Json<User>> {
    let user = User::find_or_fail(id).await?;

    Ok(Json(user))
}
```

如果数据库查询失败，`find_or_fail` 会返回 `500` 错误。如果没有与给定 ID 匹配的用户，则会返回 `404`，因为 `ModelNotFound` 带有 [`404` 状态码](#errors-with-their-own-status)。

当你想返回一个一次性的错误而不想定义自定义错误类型时，可以使用 `laravel::Error::msg` 从消息创建一个错误：

```rust
pub fn header_row(contents: &str) -> laravel::Result<&str> {
    let Some(header) = contents.lines().next() else {
        return Err(laravel::Error::msg("the import file has no header row"));
    };

    Ok(header)
}
```

Laravel 会将该错误视为 `500` [故障](#failures-and-expected-outcomes)，记录该消息，并在非调试模式下向用户显示 `"Server Error"`。如果你希望将该消息返回给客户端，请改用 `laravel::abort_with(500, message)`。

<a id="defining-your-own-errors" name="defining-your-own-errors"></a>
### 定义你自己的错误

错误类型是任何实现了 `std::error::Error` 的结构体或枚举。新应用已包含 [thiserror](https://docs.rs/thiserror) crate，它可以为你派生该实现。`#[error("...")]` 属性用于定义错误消息，并可按名称或位置插值字段：

```rust
#[derive(Debug, thiserror::Error)]
pub enum PaymentError {
    #[error("The card was declined: {reason}")]
    Declined { reason: String },

    #[error("The amount {0} is below the minimum")]
    BelowMinimum(u64),

    #[error("The receipt couldn't be saved")]
    Receipt(#[from] std::io::Error),
}
```

添加 `#[from]` 可让 `?` 自动将内部错误转换为你的枚举变体，因此 `std::io::Error` 会变成 `PaymentError::Receipt`，并将原始 `io::Error` 保留为其原因：

```rust
pub fn save_receipt(path: &str, contents: &str) -> Result<(), PaymentError> {
    std::fs::write(path, contents)?;

    Ok(())
}
```

<a id="errors-with-their-own-status" name="errors-with-their-own-status"></a>
### 自带状态码的错误

要将 HTTP 状态码与某个错误类型关联（例如为重复预订关联 `409 Conflict`），请派生 `Status` 并添加 `#[status(..)]`。随后在处理器中使用 `?` 返回该错误时，就会以该状态码进行响应：

```rust
use laravel::errors::Status;

#[derive(Debug, thiserror::Error, Status)]
#[error("This time slot is already booked")]
#[status(409)]
pub struct BookingConflict;
```

在枚举上，你可以为每个变体指定各自的状态码。任何没有 `#[status(..)]` 属性的变体默认使用 `500`：

```rust
use laravel::errors::Status;

#[derive(Debug, thiserror::Error, Status)]
pub enum PaymentError {
    #[error("The card was declined: {reason}")]
    #[status(402)]
    Declined { reason: String },

    #[error("The amount {0} is below the minimum")]
    #[status(422)]
    BelowMinimum(u64),

    #[error("The receipt couldn't be saved")]
    Receipt(#[from] std::io::Error),
}
```

状态码可以是诸如 `402` 的数字代码，也可以是诸如 `StatusCode::PAYMENT_REQUIRED` 的 `StatusCode` 常量。

你无法为定义在其他 crate 中的错误类型派生 `Status`。相反，请改为在 `src/app.rs` 的 `with_errors` 中映射其状态码。在那里映射类型也会覆盖已派生的状态码（例如来自某个扩展包的状态码）：

```rust
use laravel::prelude::*;

Application::configure()
    .with_errors(|errors, _| {
        errors.status::<laravel::db::sqlx::Error>(503);
    })
```

要在返回单个错误时为其指定状态码，请使用 `laravel::Error::new` 将其包装：

```rust
return Err(laravel::Error::new(409, BookingConflict));
```

<a id="adding-context" name="adding-context"></a>
### 添加上下文

诸如 `"No such file or directory"` 之类的底层错误很少能说明发生错误时你的应用正在做什么。要为日志附加上下文，请在任何 `Result` 上调用 `context` 或 `with_context`。`ErrorContext` Trait 已包含在 [Prelude](/rust/docs/0.x/prelude) 中：

```rust
use laravel::prelude::*;

let license = tokio::fs::read_to_string("license.txt")
    .await
    .context("the license can't be read")?;

let post = Post::find_or_fail(id)
    .await
    .with_context(|| format!("the post `{id}` can't be loaded"))?;
```

上下文会成为外层消息，而原始错误会成为其原因，因此你的日志将显示为 ``the post `42` can't be loaded: no such table: posts``。该错误仍保留其原始类型、调用位置和状态码，因此带有上下文的 `404` 依然是 `404`，而 JSON 日志仍会报告底层错误类型，而非 `anyhow::Error`。

上下文（Context）是面向开发者的，而非最终用户。Laravel 会记录并报告它，并在[调试页面](#debug-mode)上显示它，但在常规响应中会将其省略，因此你可以放心地包含 ID 或租户名称。带有上下文的 `404` 仍会响应 `"Not Found"`。要自定义用户看到的消息，请自定义你的[错误页面](#error-pages)。

<a id="http-errors" name="http-errors"></a>
## HTTP 错误

有时，处理器需要停止执行并直接返回 HTTP 状态码，例如 `404 Not Found` 或 `403 Forbidden`。`abort!` 宏会使用你提供的状态码和可选消息立即从处理器返回。例如，如果你的 `User` 模型包含 `banned` 字段，下面的处理器会隐藏已封禁用户的个人资料：

```rust
use laravel::prelude::*;

use crate::models::User;

pub async fn show(Params(id): Params<i64>) -> laravel::Result<Json<User>> {
    let user = User::find_or_fail(id).await?;

    if user.banned {
        laravel::abort!(404);
    }

    Ok(Json(user))
}
```

状态码可以是数字或 `StatusCode`，可选消息支持 `format!` 参数：

```rust
laravel::abort!(StatusCode::FORBIDDEN);

laravel::abort!(409, "The name `{}` is taken.", user.name);
```

要将 `Option::None` 转换为 HTTP 错误，请调用 `or_abort`。其 `OrAbort` Trait 已包含在 [Prelude](/rust/docs/0.x/prelude) 中：

```rust
let user = User::find(id).await?.or_abort(404)?;
```

<a id="aborting-when-a-condition-holds" name="aborting-when-a-condition-holds"></a>
### 满足条件时中止

你可以使用 `abort_if`（条件为 `true` 时失败）和 `abort_unless`（条件为 `false` 时失败）按条件中止。例如，如果你的 `Post` 模型包含 `user_id` 字段，下面的处理器只允许文章的作者进行编辑：

```rust
use laravel::prelude::*;
use laravel::view::View;

use crate::models::{Post, User};

pub async fn edit(
    user: Authenticated<User>,
    Params(id): Params<i64>,
) -> laravel::Result<View> {
    let post = Post::find_or_fail(id).await?;

    laravel::abort_if(post.user_id != user.id, 403)?;

    Ok(view("posts.edit", data! { post }))
}
```

对于跨多个处理器复用的权限检查，使用[策略](/rust/docs/0.x/authorization)通常比在每个处理器中重复编写条件更清晰。

<a id="headers" name="headers"></a>
### 响应头

任何错误都可以携带响应头（例如在 `429 Too Many Requests` 响应中携带 `Retry-After`），无论错误最终渲染为 JSON 还是 HTML，Laravel 都会包含这些响应头。`abort` 和 `abort_with` 函数会构建一个 `Error` 而不立即返回它，因此你可以在返回之前附加响应头：

```rust
return Err(laravel::abort(429).with_header("retry-after", "60"));
```

<a id="invalid-input" name="invalid-input"></a>
## 无效输入

验证规则会在你的处理器运行前捕获大多数无效输入。当你的处理器发现验证规则无法表达的问题时（例如某个电子邮箱地址已经被邀请过），可以使用 `invalid!` 宏返回一个包含每个无效字段消息的 `InvalidInput` 错误：

```rust
use laravel::validation::invalid;

invalid!(email => "That email is already invited.");
```

Laravel 会将 `InvalidInput` 视为一次失败的[验证](/rust/docs/0.x/validation#adding-errors-after-validation)。对于浏览器表单提交，Laravel 会重定向回表单并附带错误和旧输入。对于 API 请求，Laravel 会响应 `422 Unprocessable Content` 以及列出每个字段错误的 JSON 负载：

```json
{
    "message": "That email is already invited.",
    "errors": {
        "email": ["That email is already invited."]
    }
}
```

要了解更多关于定义验证规则和返回验证错误的内容，请查看[验证指南](/rust/docs/0.x/validation)。

<a id="failures-and-expected-outcomes" name="failures-and-expected-outcomes"></a>
## 故障与预期结果

Laravel 会根据错误的 HTTP 状态码采用不同的处理方式：

- **故障**具有 `5xx` 服务器状态码，例如 `500` 或 `503`。Laravel 会通过记录错误日志并将其传递给你的[报告器](#reporting-errors)来报告这些错误，除非你使用 `abort_with` 抛出错误，否则会向用户隐藏其内部消息。
- **预期结果**具有任何非 `5xx` 的状态码，通常是 `4xx` 客户端状态码，例如 `404`、`403` 或 `422`。Laravel 不会报告它们。JSON 响应会包含该错误的消息，而 HTML 错误页面则会显示其状态码。

<a id="reporting-and-carrying-on" name="reporting-and-carrying-on"></a>
### 报告并继续执行

有时，某个故障不应中断整个请求。例如，即使没有推荐内容，商品页面仍然可以正常渲染，尽管你希望知道推荐服务已经宕机。你可以调用 `laravel::report` 来记录并报告该错误，同时让处理器继续执行。

下面的处理器使用 [HTTP 客户端](/rust/docs/0.x/http-client) 获取推荐内容。如果请求失败，它会报告该错误，并使用空列表渲染页面：

```rust
use laravel::http::client;
use laravel::prelude::*;
use laravel::view::View;

use crate::models::Product;

pub async fn show(Params(id): Params<i64>) -> laravel::Result<View> {
    let product = Product::find_or_fail(id).await?;

    let recommendations = client::get(format!(
        "https://recommendations.example.com/products/{id}",
    ))
        .ensure_successful()
        .await
        .and_then(|response| response.json::<Vec<serde_json::Value>>())
        .unwrap_or_else(|error| {
            laravel::report(error);

            Vec::new()
        });

    Ok(view("products.show", data! { product, recommendations }))
}
```

`laravel::report` 会附带请求的[上下文](/rust/docs/0.x/logging#adding-context)记录该错误，并将其传递给你的报告器。它会跳过预期结果，因此 `laravel::report(laravel::abort(404))` 不会执行任何操作。

<a id="panics" name="panics"></a>
### Panic

如果处理器发生 panic，Laravel 会捕获该 panic，[记录](/rust/docs/0.x/logging#errors-and-panics)发生 panic 的文件和行号，并渲染 `500` 响应，同时你的应用会继续为其他请求提供服务。即便如此，对于你可预见的故障仍应返回 `Result` 错误，并将 panic 留给程序缺陷（bug）。
<a id="error-pages" name="error-pages"></a>
## 错误页面

[期望返回 JSON](/rust/docs/0.x/requests#content-negotiation) 的请求，以及指向 `api` 路由组中任意路由的所有请求，都会收到 JSON 格式的错误响应，例如 `{ "message": "Not Found" }`。所有其他请求则会收到 HTML 错误页面。

在 JSON 响应中，`"message"` 来自设置该状态码的错误，无论是传递给 `abort!` 或 `abort_with`，还是在[派生了 `Status`](#errors-with-their-own-status) 的错误类型上通过 `#[error("...")]` 定义：

```rust
laravel::abort!(404, "That post doesn't exist.");
```

例如，返回 `BookingConflict`（`409`）会生成 `"This time slot is already booked"`，即使你附加了内部上下文。找不到模型时会生成包含模型名称和键的 `ModelNotFound` 消息，而服务器故障则会返回 `"Server Error"`，除非启用了调试模式或使用了 `abort_with`。

无论是否开启调试模式，HTML 错误页面都会显示状态码和原因短语，例如 `"404 Not Found"` 或 `"419 Page Expired"`。而 `403` 页面则会显示错误消息本身，以便[策略的拒绝响应](/rust/docs/0.x/authorization#denying-with-a-message)能够说明拒绝访问的原因。当调试模式开启时，服务器故障会改为渲染调试页面。

要自定义错误页面，请创建一个以状态码命名的[视图](/rust/docs/0.x/views)，例如 `resources/views/errors/404.html`。你也可以在 `errors/4xx.html` 和 `errors/5xx.html` 创建回退视图，用于处理没有专属视图的任何状态码。每个视图都会接收到 `status` 和 `message`：

```html
{% extends "layouts.app" %}

{% block content %}
    <h1>{{ status }}</h1>
    <p>{{ message }}</p>
{% endblock %}
```

如果你的应用使用了 [Inertia](/rust/docs/0.x/inertia)，也可以改用前端页面组件来渲染错误。只需在 `HandleInertiaRequests` 中间件的 `error_page` 方法中返回该组件的名称即可。该组件会收到一个包含 `status` 和 `message` 的 `error` prop，以及你的共享 props。新建的应用已包含一个可供你自定义的 `Error` 页面组件：

```rust
use laravel::inertia;

impl inertia::Middleware for HandleInertiaRequests {
    fn error_page(&self) -> Option<&str> {
        Some("Error")
    }
}
```

要了解更多关于在错误页面上设置标题和其他元数据的内容，请查阅页面头部元数据指南中的[错误页面](/rust/docs/0.x/head#error-pages)章节。

<a id="customizing-the-error-handler" name="customizing-the-error-handler"></a>
## 自定义错误处理器

要自定义应用报告和渲染错误的方式，请在 `src/app.rs` 中调用 `with_errors`。其闭包接收 `Errors` 构建器和你的应用配置，因此你可以在配置了错误追踪器的密钥时按条件注册报告器：

```rust
use laravel::prelude::*;

Application::configure()
    .with_errors(|errors, config| {
        // ...
    })
```

<a id="reporting-errors" name="reporting-errors"></a>
### 报告错误

Laravel 会自动记录每一次服务器故障。如果还需要将特定类型的故障发送到外部服务，可以在 `with_errors` 中为该类型注册一个报告器：

```rust
errors.report(|error: &PaymentError| {
    // Send the error to your error tracker...
});
```

若要无论类型如何都报告每一次故障，请使用 `report_all`。其闭包接收 `laravel::Error`，你可以对其进行[检查](#inspecting-errors)：

```rust
errors.report_all(|error| {
    // Send every failure to your error tracker...
});
```

如果你的错误追踪器集成了 `tracing`（例如 Sentry），则无需编写自定义报告器。Laravel 会以 `error` 级别记录每一次故障，因此只需[添加该追踪器的 tracing 层](/rust/docs/0.x/logging#sentry)即可自动捕获它们。

<a id="ignoring-errors-by-type" name="ignoring-errors-by-type"></a>
### 按类型忽略错误

为了避免预期中的故障进入日志和报告器，可以使用 `dont_report` 忽略它们的类型。例如，一个已经会对合作伙伴 API 的失败调用进行重试的应用，可能会选择忽略 [HTTP 客户端](/rust/docs/0.x/http-client)错误：

```rust
use laravel::http::client;

errors.dont_report::<client::Error>();
```

被忽略的错误仍然会照常渲染响应。

<a id="rendering-errors" name="rendering-errors"></a>
### 渲染错误

要以自定义方式渲染特定错误类型，请使用 `render` 注册一个渲染器。你的闭包会接收该错误、请求以及错误的状态码，并返回 `Option<Response>`。返回 `None` 时将回退到 Laravel 的默认渲染逻辑。

Laravel 会原样发送你的渲染器返回的任何响应，因此务必包含状态码，否则响应状态码将是 `200 OK`。当渲染器同时服务于 API 客户端和浏览器时，请检查 `request.wants_json()`。例如，下面这个渲染器会为 API 客户端以 JSON 格式返回拒绝原因，并为浏览器渲染一个 [Inertia 页面](/rust/docs/0.x/inertia#rendering-an-error-as-a-page)：

```rust
use laravel::inertia::props;
use serde_json::json;

errors.render(|error: &PaymentError, request, status| {
    let PaymentError::Declined { reason } = error else {
        return None;
    };

    if request.wants_json() {
        let body = json!({
            "message": error.to_string(),
            "reason": reason,
        });

        return Some((status, Json(body)).into_response());
    }

    let page = request
        .inertia()?
        .render("Billing/CardDeclined", props! { reason => reason });

    Some((status, page).into_response())
});
```

<a id="adjusting-every-error-response" name="adjusting-every-error-response"></a>
### 调整所有错误响应

要修改每一个已渲染的错误响应，请使用 `respond` 注册一个回调。它接收已渲染的 `Response`、错误以及请求，并返回最终要发送的响应。例如，下面这个响应器可防止浏览器和代理缓存错误页面：

```rust
errors.respond(|response, _error, _request| {
    response.with_header("cache-control", "no-store")
});
```

如果你的应用使用了 Inertia，你还可以使用 `respond` 在发生 `419` 页面过期错误时，将用户重定向回其表单并附带提示消息。要了解更多信息，请查阅 Inertia 指南中的[过期页面](/rust/docs/0.x/inertia#expired-pages)章节。

<a id="keeping-input-out-of-old-input" name="keeping-input-out-of-old-input"></a>
### 避免将输入保留在旧输入中

当无效表单重定向返回时，Laravel 会将提交的字段作为[旧输入](/rust/docs/0.x/validation#errors-and-old-input)闪存到会话中。Laravel 绝不会闪存 `password`、`password_confirmation` 或 `current_password`。要排除其他敏感字段，请使用 `dont_flash` 列出它们，对于嵌套字段请使用「点」表示法：

```rust
errors.dont_flash(["ssn", "card.number", "card.cvc"]);
```

<a id="errors-from-packages" name="errors-from-packages"></a>
### 来自扩展包的错误

扩展包会在其服务提供者的 `register` 方法中通过 `app.errors()` 配置自身的错误，使用的正是与 `with_errors` 相同的 `Errors` 构建器。由于你应用的 `with_errors` 会在所有服务提供者之后运行，因此对于相同的错误类型，你的状态码映射会覆盖扩展包的映射，且你的渲染器会优先执行（返回 `None` 时才会回退到扩展包的渲染器）。要了解更多关于在扩展包中注册错误的内容，请查阅扩展包开发指南中的[错误](/rust/docs/0.x/packages#errors)章节。

<a id="inspecting-errors" name="inspecting-errors"></a>
### 检查错误

在报告器、响应器和测试中，你可以使用以下方法检查 `laravel::Error`：

| 方法 | 返回值 |
| --- | --- |
| `status()` | 其状态码，例如 `StatusCode::PAYMENT_REQUIRED`。 |
| `is::<PaymentError>()` | 是否为 `PaymentError`。 |
| `downcast_ref::<PaymentError>()` | 若属于 `PaymentError`，则返回底层的 `PaymentError`。 |
| `chain()` | 其上下文消息，紧随其后的是该错误及其原因链。 |
| `location()` | 错误创建的位置，例如 `src/http/handlers/orders.rs:42:31`。 |

<a id="testing-errors" name="testing-errors"></a>
## 测试错误

在 [HTTP 测试](/rust/docs/0.x/testing)中，每个响应都会保留渲染出它的原始错误，因此你可以直接针对错误类型进行断言，而无需匹配 HTML 文本。使用 `assert_error` 检查渲染出的错误类型，使用 `assert_reported` 和 `assert_not_reported` 检查特定错误类型是否已被报告（包括通过 `laravel::report` 报告的错误），以及使用 `assert_nothing_reported` 验证完全没有任何故障被报告：

```rust
use laravel::http::client;
use laravel::model::create;
use laravel::testing::prelude::*;

use crate::models::Product;

#[laravel::test]
async fn a_declined_card_is_a_payment_error(app: Application) {
    app.post("/checkout")
        .await
        .assert_payment_required()
        .assert_error::<PaymentError>()
        .assert_nothing_reported();
}

#[laravel::test]
async fn products_show_without_recommendations(app: Application) -> laravel::Result<()> {
    let product = create!(Product { name: "Desk lamp" }).await?;

    let _http = client::fake()
        .with("recommendations.example.com/*", client::failed_connection());

    app.get(format!("/products/{}", product.id))
        .await
        .assert_ok()
        .assert_reported::<client::Error>();

    Ok(())
}
```
