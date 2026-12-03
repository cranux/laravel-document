# URL 生成

- [简介](#introduction)
- [配置](#configuration)
- [路由 URL](#urls-for-routes)
    - [路由参数](#route-parameters)
    - [域名参数](#domain-parameters)
    - [模型与自定义类型](#models-and-your-own-types)
- [路径 URL](#urls-for-paths)
    - [扩展包资源](#package-assets)
- [当前 URL](#the-current-url)
- [签名 URL](#signed-urls)
    - [验证签名路由请求](#validating-signed-route-requests)
    - [响应无效的签名路由](#responding-to-invalid-signed-routes)

<a id="introduction" name="introduction"></a>
## 简介

`laravel::url` 模块提供了一系列辅助函数，用于为应用的路由、路径以及扩展包资源生成绝对 URL。例如，当你在构建包含文章评论链接的 API 响应，或向客户发送带有退订链接的邮件时，`laravel::url` 会使用正确的协议和主机构建完整的 URL。

你还可以生成签名 URL，以防止路由参数和查询参数被篡改，或使其在一段时间后自动过期。

<a id="configuration" name="configuration"></a>
## 配置

在 HTTP 请求期间，生成的 URL 会使用该请求到达时所用的协议和主机。在请求上下文之外，例如在[队列任务](/rust/docs/0.x/queues)或[控制台命令](/rust/docs/0.x/console)中，Laravel 则会使用 `APP_URL` 环境变量。请务必在生产环境中将 `APP_URL` 设置为应用的公开 URL，以免后台任务发送的链接指向 `http://localhost`：

```ini
APP_URL=https://example.com
```

<a id="urls-for-routes" name="urls-for-routes"></a>
## 路由 URL

你可以通过将路由的处理器函数传递给 `route!` 宏（可在 [Prelude](/rust/docs/0.x/prelude) 中直接使用），为应用中的任意路由生成 URL。由于链接直接引用处理器，如果你修改了路由的 URI，所有生成的 URL 都会自动更新；而重命名或移除处理器则会产生编译时错误，而不是留下失效链接。

例如，假设有一条注册为 `route.get("/users/{user}", users::show)` 的路由，你可以像这样为用户 `1` 生成 URL：

```rust
use laravel::prelude::*;

let url = route!(users::show, 1)?; // "http://example.com/users/1"
```

`route!` 会返回一个 `laravel::Result`，因为该处理器可能尚未注册到路由上，或者可能缺少必填参数。在处理器中，`?` 运算符会将该失败转换为[错误](/rust/docs/0.x/errors)响应。当你需要的不是宏而是函数时（例如在泛型代码中），可以直接调用 `url::route(handler, params)`。

在模板中，请改为以字符串形式传递处理器路径，例如 `{{ route("users::show", user) }}`。要了解如何在视图中生成链接，请参阅模板指南中的 [URL](/rust/docs/0.x/templates#urls) 章节。如果你想在处理器中将用户重定向到某个路由，请返回接受相同参数的 [`redirect!`](/rust/docs/0.x/responses#redirecting-to-routes)。

<a id="route-parameters" name="route-parameters"></a>
### 路由参数

当路由没有参数时，只需传入其处理器即可。对于带有 `{placeholders}` 占位符的路由，请按顺序传入位置参数：

```rust
route!(home::show)?;           // "http://example.com"
route!(users::show, 1)?;       // "http://example.com/users/1"
route!(comments::show, 1, 2)?; // "http://example.com/posts/1/comments/2"
```

你也可以使用 `key = value` 的形式按名称传递参数。命名参数可以在同一次调用中混合使用模型、数字和字符串，而任何未匹配路由占位符的命名参数都会被附加到 URL 的查询字符串中：

```rust
// "http://example.com/users?page=2"
route!(users::index, page = 2)?;

// "http://example.com/users/1?tab=posts"
route!(users::show, user = 1, tab = "posts")?;
```

对于不是合法 Rust 标识符的查询参数名，请用引号将键名括起来，例如 `route!(users::index, "utm-source" = "newsletter")?`。

要省略末尾的[可选参数](/rust/docs/0.x/routing#optional-parameters)，可以直接省略不传或传入 `None`。传入 `None` 使你可以将处理器收到的 `Option` 值直接转发给 `route!`。对于 `/archive/{year?}/{month?}` 路由：

```rust
route!(archive::show)?;                 // "http://example.com/archive"
route!(archive::show, 2026, 10)?;       // "http://example.com/archive/2026/10"
route!(archive::show, 2026, None::<u8>)?; // "http://example.com/archive/2026"
```

<a id="domain-parameters" name="domain-parameters"></a>
### 域名参数

当路由定义在[域名分组](/rust/docs/0.x/routing#domain-routing)内时，`route!` 会根据该域名构建 URL 的主机部分。你必须始终显式传递域名参数，因为 Laravel 永远不会从当前请求中推断它们。位置参数会先填充域名占位符，然后再填充路径占位符。

例如，假设在 `{account}.example.com` 分组中有一条 `/users/{user}` 路由：

```rust
// "http://acme.example.com/users/42"
route!(users::show, "acme", 42)?;

// "http://acme.example.com/users/42"
route!(users::show, account = "acme", user = 42)?;
```

<a id="models-and-your-own-types" name="models-and-your-own-types"></a>
### 模型与自定义类型

由于你经常需要为[模型](/rust/docs/0.x/models)生成链接，你可以直接将模型本身的引用作为路由参数传入。Laravel 会自动提取模型的主键、自定义的 `route_key`，或者路由占位符中指定的列名（例如 `{post:slug}` 中的 `slug`）。

例如，下面这个 API 处理器会返回一篇文章及其评论的 URL：

```rust
use laravel::prelude::*;
use serde_json::{Value, json};

use crate::models::Post;

pub async fn show(post: Post) -> laravel::Result<Json<Value>> {
    Ok(Json(json!({
        "title": post.title,
        // "http://example.com/posts/42/comments"
        "comments_url": route!(comments::index, &post)?,
    })))
}
```

字符串、整数、UUID 和 ULID 都可开箱即用地作为路由参数。如果你想传入自己的自定义类型（例如枚举），请实现 `RouteParam` Trait：

```rust
use laravel::prelude::*;
use laravel::url::RouteParam;

pub enum Category {
    Engineering,
    Design,
    Product,
}

impl RouteParam for Category {
    fn to_route_param(&self) -> String {
        match self {
            Self::Engineering => "engineering",
            Self::Design => "design",
            Self::Product => "product",
        }
        .to_owned()
    }
}

// "http://example.com/articles/engineering"
let url = route!(articles::by_category, Category::Engineering)?;
```

<a id="urls-for-paths" name="urls-for-paths"></a>
## 路径 URL

有时你需要为没有对应路由处理器的路径生成绝对 URL，例如 `public` 目录中的静态文件。将路径传给 `url::to`，Laravel 就会在前面加上应用的协议和主机。如果你传入的是完整 URL（例如 `https://laravel.com`），`url::to` 会原样返回：

```rust
use laravel::url;

let url = url::to("/about"); // "http://example.com/about"
```

<a id="package-assets" name="package-assets"></a>
### 扩展包资源

[扩展包](/rust/docs/0.x/packages#assets)可以提供自己的 CSS、JavaScript 和图片资源。要为其中某个文件生成 URL，请使用该扩展包的资源命名空间和文件路径调用 `url::vendor_asset`。Laravel 会在查询字符串中附加该文件的哈希值，以便文件发生变化时浏览器能自动获取最新版本：

```rust
// "http://example.com/vendor/inspire/inspire.css?id=34b6aba934cd2bfe"
let url = url::vendor_asset("inspire", "inspire.css");
```

<a id="the-current-url" name="the-current-url"></a>
## 当前 URL

要在处理器中读取传入请求的 URL，可以在 `Request` 上调用 `url` 或 `full_url`。要读取用户上次访问的页面，可以在 [Session](/rust/docs/0.x/session) 上调用 `previous_url`：

```rust
use laravel::prelude::*;

pub async fn show(request: Request) -> laravel::Result<String> {
    let current = request.url();                       // "http://example.com/users"
    let with_query = request.full_url();               // "http://example.com/users?page=2"
    let previous = request.session()?.previous_url();  // Some("http://example.com/dashboard")

    // ...
}
```

要了解如何构建带有增删查询参数的当前页面链接，请参阅请求指南中的[请求路径、主机和方法](/rust/docs/0.x/requests#request-path-host-and-method)章节。

<a id="signed-urls" name="signed-urls"></a>
## 签名 URL

某些链接无需用户登录即可代表用户执行操作，例如订阅邮件中的退订链接。由于该路由可以公开访问，你需要验证 URL 中的用户 ID 或其他参数未被篡改。签名 URL 会在查询字符串中附加一个加密的 `signature` 哈希值，从而让 Laravel 能够检测 URL 的任何部分是否被修改过。

要为路由创建签名 URL，请调用 `url::signed_route`，它接受与 `url::route` 相同的参数：

```rust
use laravel::url;

// "http://example.com/unsubscribe/1?signature=…"
let url = url::signed_route(newsletter::unsubscribe, 1)?;
```

如果链接需要在一段时间后过期（例如临时发票下载），请使用 `url::temporary_signed_route`。传入一个从当前算起的时长（例如 `30.minutes()`），或指定一个链接停止生效的具体[时刻](/rust/docs/0.x/time)：

```rust
use laravel::prelude::*;
use laravel::url;

let url = url::temporary_signed_route(invoices::download, 30.minutes(), 42)?;
```

Laravel 使用应用的 `APP_KEY` 对 URL 进行签名，因此如果未设置 `APP_KEY`，签名将会失败。此外，签名 URL 还会保留 `signature` 和 `expires` 查询参数，请避免将这两个名称用于你自己的路由参数或查询参数。

<a id="validating-signed-route-requests" name="validating-signed-route-requests"></a>
### 验证签名路由请求

要拒绝没有有效签名的请求，请在路由文件中为该路由分配 `ValidateSignature` [中间件](/rust/docs/0.x/middleware#assigning-middleware-to-routes)。当签名缺失、无效或已过期时，它会返回 `403` 响应：

```rust
use laravel::http::middleware::ValidateSignature;

route
    .get("/unsubscribe/{user}", newsletter::unsubscribe)
    .middleware(ValidateSignature);
```

如果你更希望在处理器内部手动验证签名，可以在 `Request` 上调用 `has_valid_signature`：

```rust
use laravel::prelude::*;

pub async fn unsubscribe(request: Request) -> laravel::Result<Redirect> {
    laravel::abort_unless(request.has_valid_signature(), 403)?;

    // Unsubscribe the user...

    Ok(Redirect::to("/"))
}
```

> [!WARNING]
> 签名仅覆盖 URL，而不包含请求体。请务必从路由参数中读取已签名的值，或通过 [`Query<T>`](/rust/docs/0.x/requests#query-string-input) 或 `request.query()` 从查询字符串中读取，切勿从 `Valid<T>` 或 `request.parse()` 中读取。

一些电子邮件服务商会自动向发出邮件中的链接附加跟踪参数（例如 `utm_source`），这会导致签名失效。要在单个路由上允许特定的查询参数，请将它们传递给 `ValidateSignature::ignore(...)`：

```rust
route
    .get("/unsubscribe/{user}", newsletter::unsubscribe)
    .middleware(ValidateSignature::ignore(["utm_source", "utm_campaign"]));
```

若要在整个应用的所有签名 URL 上忽略这些跟踪参数，可以改为在 `APP_SIGNED_URL_IGNORE` 环境变量中列出它们。`request.has_valid_signature()` 同样会忽略这些参数：

```ini
APP_SIGNED_URL_IGNORE=utm_source,utm_campaign,fbclid
```

由于被忽略的参数不受签名保护，任何人都可以修改它们，因此切勿信任这些参数的值。

如果你的应用运行在终止 TLS 的负载均衡器之后，请配置[信任该负载均衡器](/rust/docs/0.x/middleware#trusting-proxies)。否则所有请求看起来都会像是通过 `http` 到达的，从而导致为 `https` 签名的 URL 无法通过签名校验。

<a id="responding-to-invalid-signed-routes" name="responding-to-invalid-signed-routes"></a>
### 响应无效的签名路由

当有人打开已过期或被篡改的签名链接时，Laravel 会返回一个通用的 `403` 错误页面。其底层错误类型为 `InvalidSignature`，它区分了表示临时链接已过期的 `InvalidSignature::Expired` 与表示签名缺失或无效的 `InvalidSignature::Incorrect`。

要渲染自定义响应（例如在链接过期时提供重新发送新链接的选项），请在 `src/app.rs` 中注册一个错误[渲染器](/rust/docs/0.x/errors#rendering-errors)：

```rust
use laravel::url::InvalidSignature;

.with_errors(|errors, _| {
    errors.render(|invalid: &InvalidSignature, _request, status| {
        if *invalid == InvalidSignature::Expired {
            return Some((status, "This link has expired. Please request a new one."));
        }

        None
    });
})
```
