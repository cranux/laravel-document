# 中间件

- [简介](#introduction)
- [定义中间件](#defining-middleware)
    - [中间件参数](#middleware-arguments)
    - [中间件与响应](#middleware-and-responses)
- [注册中间件](#registering-middleware)
    - [全局中间件](#global-middleware)
    - [为路由分配中间件](#assigning-middleware-to-routes)
    - [中间件组](#middleware-groups)
    - [排除中间件](#excluding-middleware)
    - [执行顺序](#ordering)
- [中间件传递参数](#middleware-parameters)
- [Laravel 的默认中间件](#laravels-default-middleware)
    - [自定义默认中间件](#customizing-the-defaults)
    - [信任代理](#trusting-proxies)
    - [信任主机](#trusting-hosts)
    - [安全响应头](#security-headers)
- [限制](#limits)
    - [请求体大小](#body-size)
    - [超时](#timeouts)
- [限流](#rate-limiting)
- [缓存响应头](#cache-headers)
- [Tower 层](#tower-layers)

<a id="introduction" name="introduction"></a>
## 简介

中间件让你可以检查并过滤进入应用程序的 HTTP 请求。例如，Laravel 内置了一个检查用户是否已登录的中间件。如果用户未登录，该中间件会将其重定向到应用的登录页面；如果用户已登录，该中间件则会放行请求，使其继续传递给你的处理器。

除了身份验证之外，你还可以为各种任务编写自己的中间件。例如，日志中间件可以记录应用收到的每一个请求，另一个中间件可以为每个响应添加响应头。Laravel 自带了多个中间件，例如启动会话以及保护表单免受跨站请求伪造攻击的中间件。你自己的中间件通常位于应用的 `src/http/middleware` 目录中。

<a id="defining-middleware" name="defining-middleware"></a>
## 定义中间件

中间件是一个使用 `#[middleware]` 标记的异步函数。它接收请求和 `next`（用于将请求继续传递给应用其余部分），并返回响应。你可以将中间件放在 `src/http/middleware` 中。例如，下面的中间件仅在请求携带正确的 API 令牌时才放行：

```rust
use laravel::http::{Next, Request, Response, middleware};

#[middleware]
pub async fn ensure_token_is_valid(request: Request, next: Next) -> laravel::Result<Response> {
    if request.header("x-api-token") != Some("my-secret-token") {
        laravel::abort!(403);
    }

    Ok(next.run(request).await)
}
```

如果令牌不匹配，该中间件会通过 `403` [错误页面](/rust/docs/0.x/errors)中止请求。否则，`next.run(request)` 会将请求继续向下传递给应用，中间件随后返回返回的响应。永远不会失败的中间件可以返回 `Response` 而不是 `laravel::Result<Response>`。

> [!NOTE]
> 此示例仅读取一个请求头。在有代码显式请求之前，Laravel 不会读取请求体，因此需要表单或 JSON 输入的中间件必须先加载请求体。要了解更多信息，请查看请求指南中关于[中间件中的输入](/rust/docs/0.x/requests#input-in-middleware)的小节。

<a id="middleware-arguments" name="middleware-arguments"></a>
### 中间件参数

中间件可以请求与处理器相同的参数，例如[服务](/rust/docs/0.x/container)、[配置节](/rust/docs/0.x/configuration#your-own-config-sections)、[路由参数](/rust/docs/0.x/routing#route-parameters)或当前登录的用户。请将这些参数放在 `request` 之前。例如，下面的中间件会记录发起每个请求的用户：

```rust
use laravel::auth::Auth;
use laravel::http::{Next, Request, Response, middleware};

#[middleware]
pub async fn log_user(
    auth: Auth<User>,
    request: Request,
    next: Next,
) -> laravel::Result<Response> {
    if let Some(user) = auth.user().await? {
        tracing::info!(user.id = user.id, path = request.path(), "Handling request");
    }

    Ok(next.run(request).await)
}
```

请记住，`log_user` 只有在会话启动后才能找到已登录的用户，而全局中间件在此之前运行。因此，不要像这样全局注册该中间件，而是应将其附加到路由上或添加到 `web` 中间件组中。

<a id="middleware-and-responses" name="middleware-and-responses"></a>
### 中间件与响应

有些中间件会在处理器之后执行工作，例如向每个响应添加响应头。`next.run` 之前的代码会在处理器之前运行，之后的代码则会在响应就绪后运行。例如，下面的中间件测量请求耗时，并向响应添加 `Server-Timing` 响应头：

```rust
use std::time::Instant;

use laravel::http::{Next, Request, Response, middleware};

#[middleware]
pub async fn add_server_timing(request: Request, next: Next) -> Response {
    let started = Instant::now();

    let response = next.run(request).await;

    response.with_header("server-timing", format!("app;dur={}", started.elapsed().as_millis()))
}
```

<a id="registering-middleware" name="registering-middleware"></a>
## 注册中间件

<a id="global-middleware" name="global-middleware"></a>
### 全局中间件

要让中间件在应用的每一个 HTTP 请求上运行（例如上面的 `add_server_timing` 中间件），请在 `src/app.rs` 中将其追加到全局中间件中：

```rust
use crate::http::middleware::add_server_timing;

Application::configure()
    .with_middleware(|middleware, _| {
        middleware.append(add_server_timing);
    })
```

`append` 会将中间件添加到全局中间件的末尾，而 `prepend` 会将其添加到开头。闭包的第二个参数是应用的配置，因此你可以仅在某些环境中添加中间件。例如，下面的代码仅在开启调试模式时添加计时响应头：

```rust
.with_middleware(|middleware, config| {
    if config.app.debug {
        middleware.append(add_server_timing);
    }
})
```

<a id="assigning-middleware-to-routes" name="assigning-middleware-to-routes"></a>
### 为路由分配中间件

大多数中间件只属于部分路由，而不是所有路由。要为路由或[路由组](/rust/docs/0.x/routing#route-groups)分配中间件，请在路由文件中调用 `middleware`：

```rust
use laravel::auth::Authenticate;

route.get("/profile", profile::show).middleware(Authenticate);

route.middleware(Authenticate).group(|route| {
    route.get("/settings", settings::show);
});
```

要一次分配多个中间件，请传入一个元组。Laravel 会按你列出的顺序运行它们，因此在此示例中，`Authenticate` 会确保用户已登录，然后 `RequireVerifiedEmail` 再检查其电子邮件地址：

```rust
use laravel::auth::{Authenticate, RequireVerifiedEmail};

route.get("/billing", billing::show).middleware((Authenticate, RequireVerifiedEmail));
```

<a id="middleware-groups" name="middleware-groups"></a>
### 中间件组

当多个路由共享同一组中间件时（例如需要已登录且已验证电子邮件地址的用户才能访问的计费页面），你可以将这些中间件打包为一个 `MiddlewareGroup`。在一个函数中构建该组，然后像附加单个中间件一样将其附加到路由上：

```rust
use laravel::auth::{Authenticate, RequireVerifiedEmail};
use laravel::http::MiddlewareGroup;

pub fn verified() -> MiddlewareGroup {
    MiddlewareGroup::new().with(Authenticate).with(RequireVerifiedEmail)
}

pub fn routes(route: &mut Router) {
    route.prefix("/billing").middleware(verified()).group(|route| {
        // ...
    });
}
```

Laravel 还自带了两个中间件组。`src/routes/web.rs` 中的路由在 `web` 组内运行，而 `src/routes/api.rs` 中的路由在 `api` 组内运行。要向任一组添加中间件，请在 `src/app.rs` 中调用 `web` 或 `api`。在此示例中，每个 Web 页面都会获得计时响应头，而每个 API 请求都必须携带有效的令牌：

```rust
.with_middleware(|middleware, _| {
    middleware.web(|web| {
        web.append(add_server_timing);
    });

    middleware.api(|api| {
        api.prepend(ensure_token_is_valid);
    });
})
```

<a id="excluding-middleware" name="excluding-middleware"></a>
### 排除中间件

有时某个路由不应运行其所属组中的某个中间件。例如，Stripe 无法在其 Webhook 请求中发送 CSRF 令牌，因此你的 Webhook 路由需要跳过 `web` 组的 CSRF 保护。请使用中间件的类型调用 `without_middleware`：

```rust
use laravel::http::middleware::PreventRequestForgery;

route
    .post("/webhooks/stripe", webhooks::stripe)
    .without_middleware::<PreventRequestForgery>();
```

如果多个路由需要相同的例外处理（例如你所有的 Webhook），则可以在 `group` 之前调用 `without_middleware`。嵌套组中的路由同样会跳过该中间件：

```rust
route.prefix("/webhooks").without_middleware::<PreventRequestForgery>().group(|route| {
    route.post("/stripe", webhooks::stripe);
    route.post("/github", webhooks::github);
});
```

要排除使用 `#[middleware]` 编写的中间件，请指定其函数名，如 `without_middleware::<ensure_token_is_valid>()`。

`without_middleware` 无法排除全局中间件，因为全局中间件在 Laravel 知道匹配了哪个路由之前就已运行。要更改全局中间件，请[替换或移除](#customizing-the-defaults)它。

<a id="ordering" name="ordering"></a>
### 执行顺序

当请求到达某个路由时，其中间件会按以下顺序运行：

1. 全局中间件，在每个请求上运行。
2. `web` 或 `api` 中间件组，取决于路由定义在 `src/routes/web.rs` 还是 `src/routes/api.rs` 中。
3. 你分配给包含该路由的[路由组](/rust/docs/0.x/routing#route-groups)的任何中间件。当路由组嵌套时，外层组的中间件先于内层组的中间件运行。
4. 直接附加到路由定义上的任何中间件，例如 `route.get(..).middleware(Authenticate)`。

在每一步中，中间件都按你添加的顺序运行。在返回途中，它们会按相反的顺序看到响应。

全局中间件在 Laravel 匹配路由之前运行，因此它们也会对未匹配到任何路由的请求运行。它们也在 `web` 组启动会话之前运行，因此无法看到会话或已登录的用户。需要其中任一信息的中间件应当放在你的路由上，或者放在 `web` 组中，在那里它会在 `StartSession` 之后运行。

<a id="middleware-parameters" name="middleware-parameters"></a>
## 中间件传递参数

有些中间件需要来自使用它们的路由的值，例如用户查看页面所必须具备的角色。请将这些参数放在 `next` 之后。例如，假设每个 `User` 都有一个 `role`，且某些路由仅限编辑或管理员访问：

```rust
use laravel::auth::Auth;
use laravel::http::{Next, Request, Response, middleware};

#[derive(Clone, Copy, PartialEq)]
pub enum Role {
    Editor,
    Admin,
}

#[middleware]
pub async fn ensure_role(
    auth: Auth<User>,
    request: Request,
    next: Next,
    role: Role,
) -> laravel::Result<Response> {
    let user = auth.user().await?;

    laravel::abort_unless(user.is_some_and(|user| user.role == role), 403)?;

    Ok(next.run(request).await)
}
```

要在路由上使用 `ensure_role`，请传入路由所需的角色来调用它，例如 `ensure_role(Role::Admin)`。你无需自己传入 `auth`、`request` 或 `next`，因为 Laravel 会在请求到来时提供这些参数。在此示例中，编辑可以更新文章，但只有管理员可以删除文章：

```rust
route.put("/posts/{post}", posts::update).middleware(ensure_role(Role::Editor));
route.delete("/posts/{post}", posts::destroy).middleware(ensure_role(Role::Admin));
```

Laravel 会为每个请求克隆这些参数，因此它们的类型必须实现 `Clone`。

<a id="laravels-default-middleware" name="laravels-default-middleware"></a>
## Laravel 的默认中间件

新建的 Laravel 应用已经预先注册了多个中间件。其中一些会在每个请求上运行，例如清除表单输入两端空白字符以及响应 API 跨域请求的中间件。另一些则仅对 `web` 组中的路由运行，用于启动会话、加密 Cookie 以及保护表单免受跨站请求伪造攻击。你不需要自己设置其中任何一个，但了解它们各自的作用会很有帮助。它们按列出的顺序运行：

| 中间件 | 位置 | 作用 |
| --- | --- | --- |
| Trusted proxies | 所有中间件之前 | 移除 `X-Forwarded-*` 请求头，除非请求来自[受信任的代理](#trusting-proxies)。 |
| `SecurityHeaders` | 全局 | 为每个响应添加[安全响应头](#security-headers)。 |
| `TrustHosts` | 全局 | 拒绝来自[你的应用不提供服务的主机](#trusting-hosts)的请求。 |
| `HandleCors` | 全局 | 响应对 API 的[跨域请求](/rust/docs/0.x/routing#cors)。 |
| `SpoofMethods` | 全局 | 允许 [HTML 表单](/rust/docs/0.x/routing#form-method-spoofing)发送 `PUT`、`PATCH` 和 `DELETE` 请求。 |
| `TrimStrings` | 全局 | 去除字符串输入两端的空白字符（密码除外）。 |
| `ConvertEmptyStringsToNull` | 全局 | 将空字符串输入转换为 `null`。 |
| `EncryptCookies` | `web` | 加密你设置的 [Cookie](/rust/docs/0.x/cookies)，并在它们返回时进行解密。 |
| `StartSession` | `web` | 在请求前加载[会话](/rust/docs/0.x/session)，并在请求后保存。 |
| `PreventRequestForgery` | `web` | 拒绝更改状态的跨站请求，详见 [CSRF 保护](/rust/docs/0.x/csrf)。 |
<a id="customizing-the-defaults" name="customizing-the-defaults"></a>
### 自定义默认设置

有时默认中间件需要不同的设置，或者根本不需要。例如，你可能希望除 Webhook 之外的所有地方都启用 CSRF 保护、防止 `secret` 字段被去除首尾空格，或者将空字符串保持为字符串。`replace` 会在原位置替换为配置不同的中间件，而 `remove` 则将其移除。两者都会遍历全局中间件以及 `web` 和 `api` 中间件组。如果某个中间件出现在多个位置中（例如同时存在于 `web` 和 `api` 组中），它会在每个位置中被替换或移除：

```rust
use laravel::http::middleware::{ConvertEmptyStringsToNull, PreventRequestForgery, TrimStrings};

.with_middleware(|middleware, _| {
    middleware.replace(PreventRequestForgery::new().except(["webhooks/*"]));
    middleware.replace(TrimStrings::except(["secret"]));
    middleware.remove::<ConvertEmptyStringsToNull>();
})
```

你的 `with_middleware` 闭包会在所有[扩展包](/rust/docs/0.x/packages#service-providers)添加完各自中间件之后执行，因此你也可以对扩展包提供的中间件使用 `replace` 和 `remove`。

<a id="trusting-proxies" name="trusting-proxies"></a>
### 信任代理

当你的应用运行在终止 TLS 的负载均衡器后面时，负载均衡器会通过 `X-Forwarded-*` 请求头来描述原始请求：包括客户端的 IP 地址以及是否使用了 HTTPS。任何客户端都可以发送这些请求头，因此除非请求经过你信任的代理，否则 Laravel 会忽略它们。如果没有配置受信任的代理，`request.ip()` 返回的将是负载均衡器的地址，生成的 URL 也会以 `http://` 开头。

在 `src/app.rs` 中列出你的负载均衡器 IP 地址或网段：

```rust
.with_middleware(|middleware, _| {
    middleware.trust_proxies(["10.0.0.0/8"]);
})
```

如果你不知道负载均衡器的地址，可以使用 `"*"` 来信任所有代理。此时客户端的 IP 地址将是 `X-Forwarded-For` 中的第一个地址。

在 [Laravel Cloud](https://laravel.com/cloud) 上，你无需进行任何配置。除非你自己显式列出代理，否则 Laravel 在该平台上会信任所有代理。

> [!WARNING]
> 仅当你的负载均衡器会替换客户端发送的任意 `X-Forwarded-For` 请求头时，才应信任 `"*"`。否则，第一个地址就会是客户端自己声称的任意地址。

<a id="trusting-hosts" name="trusting-hosts"></a>
### 信任主机

Laravel 会根据请求的主机名来构建绝对 URL（例如密码重置链接），因此伪造的 `Host` 请求头可能会将这些链接指向其他站点。在生产环境中，Laravel 仅响应 `APP_URL` 中配置的主机及其子域名的请求，其他主机则会收到 `400 Bad Request` 响应。在 `local` 和 `testing` 环境中，Laravel 不会检查主机名。

如果你的应用还需要为其他主机提供服务，请将它们列出来。该列表会覆盖默认设置，因此别忘了把 `APP_URL` 中的主机也包含进去。`*.example.com` 表示 `example.com` 的所有子域名，但不包含 `example.com` 本身：

```rust
.with_middleware(|middleware, _| {
    middleware.trust_hosts(["example.com", "*.example.com", "example.org"]);
})
```

<a id="security-headers" name="security-headers"></a>
### 安全响应头

Laravel 会自动为每个响应（包括错误页面和 `public/` 目录下的静态文件）添加两个安全响应头，以保护你的用户免受点击劫持和 MIME 类型嗅探的威胁：

| 响应头 | 作用 |
| --- | --- |
| `X-Frame-Options: SAMEORIGIN` | 防止其他站点通过 `<iframe>` 嵌入你的页面，同时仍允许同源页面进行嵌套。 |
| `X-Content-Type-Options: nosniff` | 告诉浏览器严格遵守你发送的 `Content-Type` 响应头，而不是根据响应内容自行猜测类型。 |

如果响应中已经设置了其中任一响应头，Laravel 会保留你提供的值。如果你的反向代理或 CDN 已经为你管理了安全响应头，你可以使用 `middleware.remove::<SecurityHeaders>()` 全局禁用 `SecurityHeaders`。

有时特定页面需要被嵌入到其他站点中，例如公开的小组件。由于 `SecurityHeaders` 是全局中间件，单个路由无法通过 `without_middleware` 跳过它。你可以改为在 `src/app.rs` 中将 `SecurityHeaders` 从全局中间件栈移动到 `web` 组中（如果希望 API 响应也保留这些响应头，也可以一并加入 `api` 组）：

```rust
// src/app.rs
use laravel::http::middleware::SecurityHeaders;

.with_middleware(|middleware, _| {
    middleware
        .remove::<SecurityHeaders>()
        .web(|web| {
            web.prepend(SecurityHeaders);
        })
        .api(|api| {
            api.prepend(SecurityHeaders);
        });
})
```

接着在 `src/routes/web.rs` 中从可嵌入的路由排除 `SecurityHeaders`：

```rust
// src/routes/web.rs
route.get("/widget", widget::show).without_middleware::<SecurityHeaders>();
```

请注意，将 `SecurityHeaders` 移出全局中间件意味着来自 `public/` 的静态文件以及未匹配到路由时的 `404` 响应将不再包含这些响应头。

<a id="limits" name="limits"></a>
## 限制

每个路由都会限制请求体的最大体积以及处理请求的最长耗时。默认设置适用于大多数路由，但某些路由（例如视频上传或大型导出）可能需要更大的空间。每项限制都是一个中间件，因此你可以全局设置、在路由组上设置或针对单个路由设置。当你在多个位置设置了相同的限制时，Laravel 会采用距离该路由最近的设置。

<a id="body-size" name="body-size"></a>
### 请求体大小

读入内存的请求体（例如 JSON 或普通表单）最大可达 2 MB。文件会流式写入磁盘的 multipart 表单最大可达 16 MB。如果请求体超过限制，即使没有任何代码读取它，在路由中间件和处理器运行之前就会直接返回 `413 Content Too Large` 响应。表单最多还只能包含 1,000 个字段和最多上传 20 个文件，你可以通过 `SERVER_MAX_INPUT_VARS` 和 `SERVER_MAX_FILE_UPLOADS` 环境变量提高这些上限。

`LimitBody` 用于设置读入内存的请求体大小限制，而 `LimitUploads` 用于设置 multipart 表单的大小限制：

```rust
use laravel::http::middleware::{LimitBody, LimitUploads};

route.post("/videos", videos::store).middleware(LimitUploads::megabytes(500));
route.post("/imports", imports::store).middleware(LimitBody::megabytes(10));
```

两者都提供了 `bytes(..)` 方法来指定精确的字节大小，以及 `none()` 方法来取消限制（例如适用于自行流式读取请求体的路由）。要更改所有路由的限制，请将它们追加到 `src/app.rs` 的全局中间件中：

```rust
.with_middleware(|middleware, _| {
    middleware
        .append(LimitBody::megabytes(8))
        .append(LimitUploads::megabytes(64));
})
```

<a id="timeouts" name="timeouts"></a>
### 超时时间

处理单个请求的最长耗时默认为 30 秒。耗时更长的请求会收到 `503 Service Unavailable` 响应。如需为某个路由分配更多时间，可以设置 `Timeout`：

```rust
use laravel::http::middleware::Timeout;

route.get("/reports/export", reports::export).middleware(Timeout::after(2.minutes()));
```

`Timeout::none()` 会取消时间限制，例如用于长轮询。一旦处理器返回，超时计时就会停止，因此[流式响应](/rust/docs/0.x/responses#streamed-responses)在超过该时间后仍可继续传输数据。

<a id="rate-limiting" name="rate-limiting"></a>
## 限流

某些路由很容易被滥用，例如会向你发送邮件的联系表单，或执行高开销操作的 API 端点。为了保护这些路由，你可以通过向路由添加 `Throttle` 中间件来限制每个客户端可以发起的请求次数。一旦客户端超出限制，Laravel 就会返回 `429 Too Many Requests` 响应，直到经过足够的时间。例如，以下路由每分钟最多接收来自每个客户端的 60 条消息：

```rust
use laravel::http::middleware::Throttle;

route.post("/messages", messages::store).middleware(Throttle::per_minute(60));
```

要了解更多信息（包括如何按用户单独限流以及如何为每个请求选择不同的限流策略），请参阅[限流文档](/rust/docs/0.x/rate-limiting)。

<a id="cache-headers" name="cache-headers"></a>
## 缓存响应头

有些页面对每位访客而言内容都是相同的，例如定价页面。为了让浏览器和 CDN 能够缓存某个路由的响应，可以向该路由或路由组添加 `CacheHeaders`。它的方法对应 `Cache-Control` 指令：`public`、`private`、`no_cache`、`no_store`、`must_revalidate`、`immutable`、`max_age` 和 `s_maxage`。启用 `etag` 后，已经拥有响应内容的浏览器将收到不包含响应体的 `304 Not Modified`：

```rust
use laravel::http::middleware::CacheHeaders;

route
    .get("/pricing", pages::pricing)
    .middleware(CacheHeaders::new().public().max_age(5.minutes()).etag());
```

`CacheHeaders` 仅会修改针对 `GET` 和 `HEAD` 请求的成功响应，因此错误页面永远不会被缓存。

> [!WARNING]
> `web` 中间件组会在响应中设置 Cookie（例如会话 Cookie），而共享缓存不应保存包含设置 Cookie 操作的响应。请仅在 `web` 组之外的路由（例如你的 API 路由）上使用 `public`。

<a id="tower-layers" name="tower-layers"></a>
## Tower 层

Laravel 基于 Axum 构建，因此任何 Tower 层都可以用作中间件。将该层所属的 crate 添加到你的 `Cargo.toml` 中（例如启用了 `compression-gzip` 特性的 `tower-http`），然后使用 `layer` 包装该层即可：

```rust
use laravel::http::layer;
use tower_http::compression::CompressionLayer;

.with_middleware(|middleware, _| {
    middleware.append(layer(CompressionLayer::new()));
})
```

要移除以这种方式添加的层，只需指定该层的类型，例如 `middleware.remove::<CompressionLayer>()`。
