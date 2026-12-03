# 测试

- [简介](#introduction)
- [编写测试](#unit-and-application-tests)
    - [运行测试](#running-tests)
- [配置测试](#configuring-your-tests)
- [发起请求](#making-requests)
    - [自定义请求头](#customizing-request-headers)
    - [发送输入数据](#sending-input)
    - [上传文件](#uploading-files)
    - [Cookie 与 Session](#cookies-and-sessions)
    - [模拟登录用户](#acting-as-a-user)
    - [跟随重定向](#following-redirects)
    - [重定向回上一页](#redirecting-back)
- [可用断言](#available-assertions)
    - [状态码断言](#status-assertions)
    - [重定向断言](#redirect-assertions)
    - [响应头与下载断言](#header-and-download-assertions)
    - [内容断言](#content-assertions)
    - [验证断言](#validation-assertions)
    - [直接检查响应](#inspecting-responses-directly)
- [测试 JSON API](#testing-json-apis)
    - [链式 JSON 断言](#fluent-json-assertions)
- [测试 Inertia 页面](#testing-inertia-pages)
- [测试视图](#testing-views)
- [测试 Head 元数据](#testing-head-metadata)
- [测试错误](#testing-errors)
- [测试数据库](#testing-the-database)
    - [刷新数据库](#refreshing-the-database)
    - [数据填充](#seeding-the-database)
    - [数据库断言](#database-assertions)
- [模拟（Fakes）](#fakes)
- [替换服务](#swapping-services)
- [时间旅行](#time-travel)
- [无请求测试](#testing-without-requests)
- [测试控制台命令](#testing-console-commands)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 在设计之初就充分考虑了可测试性。你无需绑定网络端口，就能直接通过应用的完整中间件、路由和处理器栈发送 HTTP 请求，并在几行代码内对返回的响应进行断言：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_application_returns_a_successful_response(app: Application) {
    app.get("/").await.assert_ok();
}
```

在这个测试中，`app.get("/")` 会将 `GET` 请求派发经过应用的完整中间件、路由和错误处理管道，而 `assert_ok()` 会验证状态码是否为 `200`。编写这样的功能测试可以像真实浏览器请求一样，将路由、中间件和处理器作为一个整体进行测试。

`laravel::testing::prelude` 会从 [Prelude](/rust/docs/0.x/prelude) 导入所有内容，同时导入 `Application` 上的测试客户端 Trait 以及用于构造 JSON 载荷和断言的 `json!` 宏。

<a id="unit-and-application-tests" name="unit-and-application-tests"></a>
## 编写测试

将集成测试放在 `tests/` 目录中，并使用 `#[laravel::test]` 标注每个测试函数。测试函数的参数声明了它所需要的依赖，因此不带参数的测试会作为轻量级单元测试运行，而不会启动应用：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
fn titles_become_slugs() {
    assert_eq!("Laravel Is Here!".slug(), "laravel-is-here");
}
```

对于常规的值断言，请使用 Rust 内置的 `assert!`、`assert_eq!` 和 `assert_ne!` 宏：

```rust
assert!(user.is_admin);
assert!(!user.is_suspended);
assert_eq!(invoice.total, 12_000);
assert_ne!(user.email, "other@example.com");
```

传入 `Application` 参数会为该测试提供一个全新的独立应用实例，具体方式请参阅[配置测试](#configuring-your-tests)。整个测试都在该应用内部运行，因此你可以直接调用 `crypt::encrypt_string` 或 `laravel::config()` 等函数。如果你只需要使用这些函数而无需直接操作应用实例，可以将参数命名为 `_app`：

```rust
use laravel::crypt;
use laravel::testing::prelude::*;

#[laravel::test]
fn secrets_can_be_decrypted(_app: Application) -> laravel::Result<()> {
    let payload = crypt::encrypt_string("secret")?;

    assert_eq!(crypt::decrypt_string(&payload)?, "secret");

    Ok(())
}
```

测试函数可以是 `async` 的，也可以返回 `Result` 以便使用 `?` 运算符。每个测试都在隔离的服务、时钟和记忆化（memoized）值环境中运行，因此并发测试之间永远不会相互干扰。

<a id="running-tests" name="running-tests"></a>
### 运行测试

使用 Cargo 运行你的测试。若要只运行其中部分测试，只需传入测试名称的一部分：

```shell
cargo test

cargo test invitations
```

Cargo 会并行运行你的测试，同时也支持使用 `cargo nextest run`。每个测试都在隔离的应用中运行；当你启用 [`refresh_database`](#refreshing-the-database) 时，每个测试还拥有隔离的数据库，因此测试之间无需相互等待。

<a id="configuring-your-tests" name="configuring-your-tests"></a>
## 配置测试

应用测试会调用定义在 `src/testing.rs` 中的 `app::testing::create`。它使用 `for_testing` 来构建你的应用，该方法会加载 `.env` 文件（Shell 中设置的环境变量优先级更高），将 `APP_ENV` 设为 `testing`，并应用 `src/testing.rs` 中列出的测试覆盖配置：

```rust
use laravel::Application;
use laravel::foundation::ApplicationBuilder;

pub fn create() -> Application {
    configure().create()
}

pub fn configure() -> ApplicationBuilder {
    crate::configure()
        .for_testing(env!("CARGO_MANIFEST_DIR"))
        .with_envs([
            ("APP_ENV", "testing"),
            ("APP_DEBUG", "true"),
            ("BCRYPT_ROUNDS", "4"),
            ("BROADCAST_CONNECTION", "discard"),
            ("CACHE_STORE", "memory"),
            ("FEATURE_STORE", "memory"),
            ("INERTIA_SSR", "false"),
            ("MAIL_MAILER", "log"),
            ("OTEL_SDK_DISABLED", "true"),
            ("QUEUE_CONNECTION", "sync"),
            ("SESSION_DRIVER", "memory"),
            ("SMS_SENDER", "log"),
            ("WORKFLOW_STORE", "memory"),
        ])
        .refresh_database()
}
```

`.env` 中未被 `src/testing.rs` 覆盖的任何变量（例如 `DATABASE_URL` 或你自己的应用 API 密钥）仍会正常生效。如果 `.env` 中的某个变量缺失或为空（例如在没有 `.env` 文件的 CI 环境中缺少 `APP_KEY`），`for_testing` 会自动填充一个新的 `APP_KEY` 以及上述同样的快速内存后备配置，以确保测试能够正常运行。

若要为所有测试更改某个环境变量，请在 `src/testing.rs` 的 `with_envs` 中添加或编辑对应条目。若要让 `.env` 中的值生效而非使用上述覆盖配置（例如针对 `.env` 中配置的 Redis 缓存进行测试），请从 `with_envs` 中移除对应行。

在 `testing` 环境中，每个任务都会发送到默认队列连接（即使该任务指定了自己的连接），从而确保队列任务能够在测试期间运行。

你也可以在项目根目录中创建一个 `.env.testing` 文件。当 `.env.testing` 存在时，`for_testing` 会读取它而不是 `.env`，并且 `src/testing.rs` 中的覆盖配置仍会叠加应用在其之上。

若要仅为部分测试覆盖环境变量，可以编写一个函数，从 `app::testing::configure()` 开始链式调用 `with_env` 或 `with_envs` 并返回 `Application`，然后在测试属性中指定该函数名：

```rust
use laravel::testing::prelude::*;

fn app_in_euros() -> Application {
    app::testing::configure().with_env("BILLING_CURRENCY", "eur").create()
}

#[laravel::test(app = app_in_euros)]
async fn prices_are_shown_in_euros(app: Application) {
    app.get("/pricing").await.assert_see("€");
}
```

指定了工厂函数的测试即使不接收参数，依然会在其应用内部运行；因此当测试仅调用 `laravel::config()` 等函数时，可以省略该参数。

<a id="making-requests" name="making-requests"></a>
## 发起请求

在测试中，通过调用 `app` 上的 `get`、`post`、`put`、`patch` 或 `delete` 方法并 await 请求来发送 HTTP 请求，这会返回一个用于链式调用[断言](#available-assertions)的 `TestResponse`：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn posts_are_listed(app: Application) {
    app.get("/posts").await.assert_ok().assert_see("Posts");
}
```

请求会从 `127.0.0.1` 发往 `APP_URL` 中配置的主机，测试客户端会自动将其标记为同源请求，从而使 [CSRF 保护](/rust/docs/0.x/csrf) 允许其通过。

<a id="customizing-request-headers" name="customizing-request-headers"></a>
### 自定义请求头

使用 `header` 为测试请求附加自定义请求头：

```rust
app.get("/users")
    .header("accept", "application/json")
    .header("accept-language", "fr")
    .await
    .assert_ok();
```

若要使用 Bearer Token 对 API 请求进行身份验证，请调用 `token`，它会自动设置 `Authorization` 请求头：

```rust
app.get("/api/me").token("my-api-token").await.assert_ok();
```

若要模拟来自特定 IP 地址的请求（例如在测试[受信任的代理](/rust/docs/0.x/middleware#trusting-proxies)或[限流](/rust/docs/0.x/rate-limiting#testing)时），请调用 `with_ip`：

```rust
app.post("/login").with_ip([203, 0, 113, 7]).await.assert_redirect();
```

<a id="sending-input" name="sending-input"></a>
### 发送输入数据

使用 `form` 像浏览器一样向 Web 和 [Inertia](/rust/docs/0.x/inertia) 路由提交表单字段（这样验证失败时会重定向回上一页并携带错误信息），或者使用 `json` 配合 `Accept: application/json` 请求头向 API 端点发送 JSON 载荷：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn users_can_sign_up(app: Application) {
    app.post("/sign-up")
        .form([
            ("name", "Taylor"),
            ("email", "taylor@laravel.com"),
            ("password", "secret123"),
            ("password_confirmation", "secret123"),
        ])
        .await
        .assert_redirect_to("/dashboard");

    app.post("/api/users")
        .json(json!({ "name": "Abigail", "email": "abigail@laravel.com" }))
        .await
        .assert_created();
}
```

若要原样发送原始请求体（例如带签名的 Webhook 载荷），请将 `body` 与用于指定内容类型的 `header` 结合使用：

```rust
app.post("/webhooks/stripe")
    .header("content-type", "application/json")
    .body(r#"{"type": "invoice.paid"}"#)
    .await
    .assert_ok();
```

<a id="uploading-files" name="uploading-files"></a>
### 上传文件

要测试文件上传，请将一个 [`Attachment`](/rust/docs/0.x/http-client#attaching-files) 传给 `attach`，这会将请求与所有 `form` 字段一起编码为 multipart 表单。`Attachment::from_path` 会相对于你的应用根路径读取测试夹具（fixture）文件：

```rust
use laravel::http::client::Attachment;

app.post("/avatar")
    .attach("avatar", Attachment::from_path("tests/fixtures/taylor.png"))
    .form([("name", "Taylor")])
    .await
    .assert_ok();
```

对于在测试期间内联创建的文件，请使用 `Attachment::from_data(bytes, "taylor.png")`。

若要在不将测试文件提交到代码仓库的情况下测试文件大小限制或图片上传，请使用 `Attachment::fake(name, kilobytes)` 或 `Attachment::fake_image(name, width, height)`（它会生成一张有效的 PNG 图片）：

```rust
app.post("/avatar")
    .attach("avatar", Attachment::fake_image("taylor.png", 640, 480))
    .await
    .assert_ok();

app.post("/documents")
    .attach("document", Attachment::fake("report.pdf", 6_000))
    .await
    .assert_invalid(&["document"]);
```

由于 `Attachment::fake` 会用零字节填充文件，因此检查文件内容的验证规则（例如 `image` 或 `mimes`）会拒绝它。

<a id="cookies-and-sessions" name="cookies-and-sessions"></a>
### Cookie 与 Session

每个测试请求初始都带有一个空的 Cookie jar。若要将某个响应中的 Cookie（包括 Session Cookie）传递到后续请求中，请将第一个响应传给 `with_cookies_from`：

```rust
let first = app.post("/settings/theme").form([("theme", "dark")]).await;

app.get("/settings")
    .with_cookies_from(&first)
    .await
    .assert_see("Dark theme");
```

使用 `with_session` 在请求运行前预置 Session 数据，并使用 `assert_session_has` 或 `assert_session_missing` 验证处理器存储或闪存（flash）了哪些数据：

```rust
app.post("/checkout")
    .with_session(json!({ "coupon": "WELCOME10" }))
    .await
    .assert_redirect_to("/orders")
    .assert_session_has("status", "Order placed!")
    .assert_session_missing("coupon");
```

Session 键支持点号表示法，例如 `settings.theme`。使用 `assert_session_present` 可以仅检查某个键是否存在，或者使用 `assert_session_where` 通过闭包检查反序列化后的 Session 值：

```rust
app.post("/cart")
    .form([("product", "7")])
    .await
    .assert_session_present("cart")
    .assert_session_where("cart", |cart: Vec<u64>| cart.contains(&7));
```

Session 辅助方法仅适用于运行了 Session 中间件的路由（例如 `web` 分组中的路由）。

若要随请求发送 Cookie，请将其明文值传递给 `cookie(name, value)`。Laravel 会自动处理 Cookie 加密，因此无论该路由是否运行 [`EncryptCookies`](/rust/docs/0.x/cookies)，你的处理器都能收到该值。在响应上，可以使用 `assert_cookie` 断言解密后的 Cookie 值、使用 `assert_cookie_expired` 断言已移除的 Cookie，或使用 `assert_cookie_present` 和 `assert_cookie_missing` 检查 Cookie 是否存在：

```rust
app.get("/").cookie("theme", "dark").await.assert_see("dark");

app.post("/theme")
    .form([("theme", "dark")])
    .await
    .assert_cookie("theme", "dark");

app.post("/tour/dismiss").await.assert_cookie_expired("tour");
```

<a id="acting-as-a-user" name="acting-as-a-user"></a>
### 模拟登录用户

若要以已登录用户的身份发送请求，请使用 `acting_as`：

```rust
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn users_see_their_dashboard(app: Application) -> laravel::Result<()> {
    let user = create!(User {
        name: "Taylor",
        email: "taylor@laravel.com",
        password: "password",
    })
    .await?;

    app.get("/dashboard").acting_as(&user).await.assert_ok();

    Ok(())
}
```

若要在登录、注册或退出登录请求之后验证认证状态，请使用 `assert_authenticated`、`assert_authenticated_as(&user)` 或 `assert_guest`：

```rust
app.post("/login")
    .form([("email", "taylor@laravel.com"), ("password", "password")])
    .await
    .assert_redirect_to("/dashboard")
    .assert_authenticated_as(&user);

app.post("/login")
    .form([("email", "taylor@laravel.com"), ("password", "wrong")])
    .await
    .assert_guest();
```

<a id="following-redirects" name="following-redirects"></a>
### 跟随重定向

若要测试表单重定向到的目标页面，请调用 `follow_redirects`：

```rust
app.post("/posts")
    .form([("title", "Hello")])
    .follow_redirects()
    .await
    .assert_ok()
    .assert_see("Post created!");
```

测试客户端会使用 `GET` 请求跟随每一次重定向并携带 Cookie，因此 Session 及其闪存数据能够传递到最终页面。当遇到指向其他站点（例如支付服务提供商）的重定向时，它会停止跟随并返回该重定向响应，以便你使用 `assert_redirect_to` 进行检查。

<a id="redirecting-back" name="redirecting-back"></a>
### 重定向回上一页

验证失败的表单会携带验证错误和闪存的输入数据重定向回上一页。使用 `from` 告知测试客户端该请求来自哪个页面，然后使用 `assert_redirect_back_with_errors` 验证重定向：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn sign_ups_need_a_valid_email(app: Application) {
    app.post("/sign-up")
        .from("/sign-up")
        .form([("name", "Taylor"), ("email", "taylor"), ("password", "secret123")])
        .await
        .assert_redirect_back_with_errors(&["email"])
        .assert_session_has_input("email", "taylor")
        .assert_session_missing_input("password");
}
```

`from` 会设置请求的 `Referer` 请求头。`assert_redirect_back` 仅检查重定向本身，而 `assert_redirect_back_without_errors` 还会检查 Session 中不包含验证错误。`assert_session_has_input` 用于检查下一页通过 `request.old` 读取的旧输入数据，密码字段永远不会被闪存。

<a id="available-assertions" name="available-assertions"></a>
## 可用断言

`TestResponse` 上的每个断言都会借用并返回该响应，因此你可以链式调用多个检查。除了下面的断言之外，还有专门的章节介绍 [Cookie 与 Session](#cookies-and-sessions)、[身份认证](#acting-as-a-user)、[JSON](#testing-json-apis)、[Inertia](#testing-inertia-pages)、[视图](#testing-views)、[Head 元数据](#testing-head-metadata)以及[错误](#testing-errors)。

<a id="status-assertions" name="status-assertions"></a>
### 状态码断言

使用 `assert_status` 并传入状态码数字或 `StatusCode`，或者调用常见 HTTP 状态对应的具名辅助方法：

```rust
app.get("/posts").await.assert_ok();
app.post("/api/posts").json(json!({ "title": "Hello" })).await.assert_created();
app.delete("/api/posts/1").await.assert_no_content();
app.get("/missing").await.assert_not_found();
app.get("/custom").await.assert_status(418);
```

| 方法 | 断言内容 |
| --- | --- |
| `assert_status(code)` | 精确的状态码，可传入数字或 `StatusCode` |
| `assert_ok()`, `assert_created()`, `assert_accepted()`, `assert_no_content()` | 状态码为 `200`、`201`、`202`，或响应体为空的 `204` |
| `assert_successful()`, `assert_client_error()`, `assert_server_error()` | 任意 `2xx`、`4xx` 或 `5xx` 状态码 |
| `assert_bad_request()`, `assert_unauthorized()`, `assert_forbidden()`, `assert_not_found()` | 状态码为 `400`、`401`、`403` 或 `404` |
| `assert_unprocessable()`, `assert_too_many_requests()`, `assert_internal_server_error()` | 状态码为 `422`、`429` 或 `500` |

<a id="redirect-assertions" name="redirect-assertions"></a>
### 重定向断言

验证重定向响应及其目标 URL 或路由：

```rust
app.post("/posts")
    .form([("title", "Hello")])
    .await
    .assert_redirect_to(route!(posts::index)?);

app.post("/orders")
    .form([("plan", "pro")])
    .await
    .assert_redirect_to(route!(orders::show, &order)?);

app.post("/invitations")
    .form([("email", "abigail@laravel.com")])
    .await
    .assert_redirect_to_signed_route(invitations::accept, &invitation);
```

| 方法 | 断言内容 |
| --- | --- |
| `assert_redirect()`, `assert_found()`, `assert_moved_permanently()` | 任意重定向、`302` 或 `301` |
| `assert_redirect_to(path)`, `assert_redirect_contains(text)` | 重定向到指定路径或 URL，或目标 URL 包含指定文本 |
| `assert_redirect_to_route(handler, params)` | 重定向到处理器对应的路由 |
| `assert_redirect_to_signed_route(handler, params)` | 重定向到该路由有效的[签名 URL](/rust/docs/0.x/urls#signed-urls) |
| `assert_redirect_back()`, `assert_redirect_back_with_errors(&[..])`, `assert_redirect_back_without_errors()` | 重定向回请求[来源](#redirecting-back)的页面 |

<a id="header-and-download-assertions" name="header-and-download-assertions"></a>
### 响应头与下载断言

检查响应头或验证响应是否触发了文件下载：

```rust
app.get("/api/posts")
    .await
    .assert_header("x-request-id", "req_123")
    .assert_header_contains("cache-control", "no-store")
    .assert_header_present("etag")
    .assert_header_missing("x-powered-by");

app.get("/invoices/1/download")
    .await
    .assert_ok()
    .assert_download("invoice-1.pdf");
```

| 方法 | 断言内容 |
| --- | --- |
| `assert_header(name, value)`, `assert_header_contains(name, text)` | 响应头的精确值，或包含指定子串 |
| `assert_header_present(name)`, `assert_header_missing(name)` | 指定响应头存在或不存在 |
| `assert_download(name)` | 响应会下载指定文件名的文件 |

<a id="content-assertions" name="content-assertions"></a>
### 内容断言

对响应体中渲染的文本或原始 HTML 进行断言：

```rust
app.get("/posts")
    .await
    .assert_ok()
    .assert_see("Taylor's Post")
    .assert_dont_see("Draft Post")
    .assert_see_in_order(&["First Post", "Second Post"])
    .assert_see_html("<h1>Posts</h1>");
```

| 方法 | 断言内容 |
| --- | --- |
| `assert_see(text)`, `assert_dont_see(text)` | 响应体包含（或不包含）指定文本，同时匹配纯文本和 HTML 转义后的文本 |
| `assert_see_in_order(&[..])` | 响应体按顺序包含数组中的每个字符串 |
| `assert_see_html(markup)`, `assert_dont_see_html(markup)` | 响应体原样包含（或不包含）原始 HTML 标记 |

<a id="validation-assertions" name="validation-assertions"></a>
### 验证断言

检查哪些字段未通过或通过了验证。这些断言同时适用于 JSON `422` 响应和闪存到 Session 中的 Web 错误：

```rust
app.post("/sign-up")
    .form([("name", "Taylor"), ("email", "not-an-email")])
    .await
    .assert_invalid(&["email", "password"])
    .assert_valid(&["name"])
    .assert_invalid_messages(&[("email", "valid email")]);

app.post("/settings/password")
    .form([("password", "short")])
    .await
    .assert_invalid_in("password", &["password"]);
```

| 方法 | 断言内容 |
| --- | --- |
| `assert_invalid(&[..])`, `assert_valid(&[..])` | 列出的字段存在验证错误，或没有任何验证错误 |
| `assert_invalid_messages(&[(field, text)])` | 每个字段都有包含指定文本的错误消息 |
| `assert_invalid_in(form, &[..])` | 列出的字段在[命名表单](/rust/docs/0.x/validation#pages-with-several-forms)中存在错误 |

<a id="inspecting-responses-directly" name="inspecting-responses-directly"></a>
### 直接检查响应

若要执行这些辅助方法之外的自定义断言，可以使用 `status()`、`header(name)`、`cookie(name)`、`text()` 和 `json()` 直接检查响应。由于每个断言都会借用响应，因此如果你还想在调试时复用其 Cookie 或打印响应体，请将其绑定到一个变量上：

```rust
let response = app.get("/posts").await;

response.assert_ok().assert_see("Posts");

println!("{}", response.text());
```

除非向 `cargo test` 传入 `-- --nocapture`，否则 Cargo 会隐藏通过的测试的输出。
<a id="testing-json-apis" name="testing-json-apis"></a>
## 测试 JSON API

`assert_json` 会从响应 JSON 的根节点开始执行部分匹配。你只需按响应结构写出所关心的字段，Laravel 会忽略对象上的任何额外键（如 `id`、`email` 或 `meta`）以及数组末尾的额外元素。数组元素会从索引 `0` 开始按顺序进行比较。

例如，如果 `/api/users` 返回：

```json
{
    "data": [
        { "id": 1, "name": "Taylor", "email": "taylor@laravel.com" },
        { "id": 2, "name": "Abigail", "email": "abigail@laravel.com" }
    ],
    "meta": { "total": 2 }
}
```

你只需指定想要验证的键：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn users_are_listed(app: Application) {
    app.get("/api/users")
        .await
        .assert_ok()
        .assert_json(json!({
            "data": [
                { "name": "Taylor" },
                { "name": "Abigail" },
            ],
        }));
}
```

当断言失败时，失败信息会直接指向第一个不匹配的路径，例如 `data.1.name`。

要使用点号表示法断言单个值，请调用 `assert_json_path`；要检查数组长度，请使用 `assert_json_count` 或 `assert_json_count_at`：

```rust
app.get("/api/users")
    .await
    .assert_json_path("data.0.name", "Taylor")
    .assert_json_count_at("data", 2);
```

要使用自定义逻辑检查反序列化后的值，可将带类型的闭包传递给 `assert_json_path_where`，或使用 `assert_json_missing_path` 验证某个键不存在：

```rust
app.get("/api/users")
    .await
    .assert_json_path_where("meta.total", |total: u64| total >= 2)
    .assert_json_missing_path("data.0.password");
```

当你希望完全匹配整个 JSON 负载且不允许有任何额外的键或元素时，请使用 `assert_exact_json`；若要忽略数组顺序，则使用 `assert_similar_json`。

与 `assert_json` 从响应根节点开始匹配不同，`assert_json_fragment` 用于验证某个 JSON 对象是否出现在负载的任意位置（例如数组中的某一项），而 `assert_json_missing` 则验证它未出现在任何位置：

```rust
app.get("/api/users")
    .await
    .assert_json_fragment(json!({ "name": "Taylor", "role": "admin" }))
    .assert_json_missing(json!({ "name": "Jess" }));
```

要验证 JSON 负载的键名与嵌套结构而不限定具体值，请使用 `assert_json_structure`。数组用于列出必需的键，对象将键映射到嵌套结构，而 `"*"` 用于验证数组中的每一项：

```rust
app.get("/api/users")
    .await
    .assert_json_structure(json!({
        "data": { "*": ["id", "name", { "team": ["id", "name"] }] },
        "meta": ["total"],
    }));
```

如果出现意外的额外键时也应使测试失败，请使用 `assert_exact_json_structure`。

<a id="fluent-json-assertions" name="fluent-json-assertions"></a>
### 流式 JSON 断言

API 响应有时可能会意外暴露本不该公开的字段，例如模型中新添加的敏感属性。`assert_json_matches` 会向你的闭包传递一个流式断言构建器，除非你显式调用 `etc()` 跳过检查，否则只要响应中存在任何未被检查的键，断言就会失败：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn users_are_shown_without_their_password(app: Application) {
    app.get("/api/users/1").await.assert_json_matches(|json| {
        json.equals("id", 1)
            .equals("name", "Taylor")
            .missing("password")
            .scope("team", |team| team.has("id").etc())
    });
}
```

使用 `scope` 可以深入检查嵌套的对象或数组（闭包内的路径均相对于该路径），使用 `first` 检查数组的第一个元素，使用 `each` 对每个元素执行断言，并使用 `etc()` 允许保留其余未检查的键：

```rust
app.get("/api/users").await.assert_json_matches(|json| {
    json.has_count("data", 2)
        .first("data", |user| user.equals("name", "Taylor").etc())
        .each("data", |user| user.satisfies("id", |id: u64| id > 0).missing("password").etc())
        .etc()
});
```

| 方法 | 断言内容 |
| --- | --- |
| `has(path)`、`has_any(&[..])`、`missing(path)` | 某个路径具有值、多个路径之一具有值，或某个路径不存在值 |
| `equals(path, value)` | 指定路径上的值 |
| `satisfies(path, check)` | 指定路径上的值按闭包参数类型读取后能通过你的检查 |
| `contains(path, item)` | 列表项或对象值与 `item` 完全相等 |
| `has_count(path, n)`、`has_count_in(path, range)` | 列表或对象包含的元素数量 |
| `scope(path, ..)`、`first(path, ..)`、`each(path, ..)` | 在闭包中检查指定路径的值、列表的第一项或每一项 |
| `etc()` | 不做任何断言：允许闭包未对其断言的其余键存在 |

<a id="testing-inertia-pages" name="testing-inertia-pages"></a>
## 测试 Inertia 页面

要测试 [Inertia](/rust/docs/0.x/inertia) 页面，请调用 `assert_inertia`，然后对页面的组件和 props 进行断言：

```rust
app.get("/users/1")
    .await
    .assert_inertia()
    .component("Users/Show")
    .has("user")
    .equals("user.name", "Taylor")
    .missing("user.password");
```

有关 Inertia 页面断言及局部重载（partial reload）测试的完整列表，请参阅 Inertia 指南中的[测试页面](/rust/docs/0.x/inertia#testing-pages)。

<a id="testing-views" name="testing-views"></a>
## 测试视图

渲染了[视图](/rust/docs/0.x/views)的响应会记录视图名称以及传递给它的模板数据：

```rust
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_user_list_shows_each_user(app: Application) -> laravel::Result<()> {
    create!(User { name: "Taylor", email: "taylor@laravel.com", password: "password" }).await?;

    app.get("/users")
        .await
        .assert_view_is("users.index")
        .assert_view_has("users.0.name", "Taylor");

    Ok(())
}
```

<a id="testing-head-metadata" name="testing-head-metadata"></a>
## 测试 head 元数据

无论是 HTML 页面还是 Inertia 页面，`assert_head` 都可以读取响应的 [head 元数据](/rust/docs/0.x/head)：

```rust
app.get("/posts/1")
    .await
    .assert_head()
    .title("Hello World · Laravel")
    .meta("og:title", "Hello World · Laravel")
    .missing("robots");
```

有关 `<head>` 断言的完整列表，请参阅 head 元数据指南中的[测试 head](/rust/docs/0.x/head#testing-the-head)。

<a id="testing-errors" name="testing-errors"></a>
## 测试错误

为[错误](/rust/docs/0.x/errors)渲染的响应会保留原始错误，因此你可以直接对错误类型进行断言，而无需去匹配 HTML 输出。例如，假设你的结账处理器因自定义的 `PaymentFailed` 错误而失败。`assert_error` 可用于检查错误类型，而 `assert_error_where` 还可以进一步检查其字段：

```rust
app.post("/checkout").await.assert_payment_required().assert_error::<PaymentFailed>();

app.post("/checkout")
    .await
    .assert_error_where(|error: &PaymentFailed| error.reason == "insufficient funds");
```

`assert_reported::<E>()` 用于验证类型为 `E` 的错误已被[报告](/rust/docs/0.x/errors#failures-and-expected-outcomes)（无论是因为它导致请求失败，还是因为它被传给了 [`laravel::report`](/rust/docs/0.x/errors#reporting-and-carrying-on)）。使用 `assert_not_reported::<E>()` 可验证未报告任何类型为 `E` 的错误，使用 `assert_nothing_reported()` 则可断言完全没有报告任何错误。

<a id="testing-the-database" name="testing-the-database"></a>
## 测试数据库

创建用户或下单的测试需要一个已完成数据库迁移且与其他测试隔离的数据库。Laravel 会为每个测试提供专属的数据库副本，并在测试结束时自动回滚所有写入操作。

<a id="refreshing-the-database" name="refreshing-the-database"></a>
### 刷新数据库

要为每个测试提供一个根据你的[数据库迁移](/rust/docs/0.x/migrations)构建的干净数据库，请在 `src/testing.rs` 中调用 `refresh_database`（新创建的应用默认已包含该调用）。它会从 `.env` 或 `.env.testing` 文件读取 `DATABASE_URL`，或者你也可以在 `src/testing.rs` 中将其指向一个独立的测试数据库：

```rust
use laravel::foundation::ApplicationBuilder;

pub fn configure() -> ApplicationBuilder {
    crate::configure()
        .for_testing(env!("CARGO_MANIFEST_DIR"))
        .with_env("DATABASE_URL", "postgres://postgres@127.0.0.1/laravel_test")
        .refresh_database()
}
```

每个测试都会借用该数据库的一个带编号副本（例如 `laravel_test_1`），该副本不会被其他正在运行的测试同时使用，因此测试可以并行运行。Laravel 会在 PostgreSQL 和 MySQL 上创建这些副本，因此数据库用户需要具备创建数据库的权限。

这些副本会在多次测试运行之间保留，因此测试无需每次都等待数据库迁移完成。当你修改应用代码（包括数据库迁移或 schema 文件）时，Laravel 会重新构建这些副本；仅修改测试代码则不会触发重建。如果无论如何都需要重建副本（例如修改了某个数据库迁移会读取的文件后），可以在运行测试前更新一个源文件的时间戳：

```shell
touch src/app.rs && cargo test
```

每个测试都在一个永远不会提交的事务中运行，因此其更改会在测试结束时消失。请注意以下差异：

- 自增 ID 会在测试之间持续递增，因为事务回滚不会重置它们。请断言应用返回的 ID，而不要使用诸如 `1` 这样的固定值。
- 请在数据库迁移中创建表，而不要在测试中创建。在 MySQL 上，`CREATE TABLE` 等语句会隐式提交事务。
- 测试写入的数据行对其他进程（例如你自己启动的队列工作进程）不可见。

如果你的应用有数百个数据库迁移，重建副本可能会耗时较长。为了加快构建速度，可以将[数据库迁移合并](/rust/docs/0.x/migrations#squashing-migrations)为一个 schema 文件。Laravel 会将该文件加载到每个副本中，然后仅运行自那之后新增的数据库迁移。

要为测试准备所需的数据行，可以使用 [`create!`](/rust/docs/0.x/models#creating-models)（如[模拟用户身份](#acting-as-a-user)中所示）或使用[模型工厂](/rust/docs/0.x/factories)来创建。

<a id="seeding-the-database" name="seeding-the-database"></a>
### 数据填充

如果某个测试只需要一两条记录，建议优先使用[模型工厂](/rust/docs/0.x/factories)而非填充器（Seeder），这样每个测试都能清晰地展示其依赖的数据：

```rust
let user = User::factory().create().await?;

let posts = Post::factory()
    .for_(Post::user, &user)
    .count(3)
    .create()
    .await?;
```

当测试需要较大规模的预设数据时，请传入你的某个[数据填充器](/rust/docs/0.x/seeding)并调用 `seed`。它会在测试的事务中运行，因此其写入的数据行会在测试结束时消失：

```rust
use app::seeders;
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_archive_lists_every_post(app: Application) -> laravel::Result<()> {
    app.seed(seeders::posts).await;

    app.get("/archive").await.assert_ok().assert_see("Archive");

    Ok(())
}
```

当大多数测试都需要相同的数据行（例如角色数据）时，可以改为只对每个测试数据库执行一次数据填充。在 `src/testing.rs` 中调用 `seed_once`：

```rust
pub fn configure() -> ApplicationBuilder {
    crate::configure()
        .for_testing(env!("CARGO_MANIFEST_DIR"))
        .refresh_database()
        .seed_once(crate::seeders::roles)
}
```

该填充器会在数据库迁移完成之后，为每个测试数据库副本运行一次。每个测试只会回滚自身的更改，因此所有测试在开始时都会拥有这些已填充的数据行，包括统计或列举数据行的测试。与数据库迁移一样，当你修改应用代码时，填充器也会重新运行。

测试仍然可以调用 `seed` 来额外添加数据行。已经在该副本上运行过的填充器不会再次运行，因此如果测试填充了 `users`（而后者内部调用了 `roles`），角色数据也不会被重复创建。

如果希望在测试应用的每个测试之前运行某个填充器，且不在测试之间保留其数据行，请在构建器上调用 `seed`：

```rust
fn app_with_posts() -> Application {
    app::testing::configure().seed(app::seeders::posts).create()
}

#[laravel::test(app = app_with_posts)]
async fn the_archive_paginates(app: Application) {
    app.get("/archive?page=2").await.assert_ok();
}
```

`seed` 和 `seed_once` 都要求测试应用启用 [`refresh_database`](#refreshing-the-database)。由于 `refresh_database` 会在隔离的数据库副本上运行每个测试并自动回滚更改，这一要求可以防止测试填充器意外将测试预设数据写入共享数据库或本地开发数据库。

<a id="database-assertions" name="database-assertions"></a>
### 数据库断言

要检查应用写入的内容，请使用 `assert_database_has` 及其他数据库断言。每个断言都会在你 `await` 它时读取数据表：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn cancelling_an_import_fails_it(app: Application) {
    app.post("/imports/7/cancel").await.assert_redirect();

    app.assert_database_has("imports", json!({ "id": 7, "status": "failed" })).await;
    app.assert_database_missing("imports", json!({ "id": 7, "failed_at": null })).await;
    app.assert_database_empty("import_chunks").await;
}
```

| 断言 | 断言内容 |
| --- | --- |
| `assert_database_has(table, columns)` | 存在一条包含所有给定列值的记录 |
| `assert_database_missing(table, columns)` | 不存在包含所有给定列值的记录 |
| `assert_database_count(table, count)` | 数据表恰好包含 `count` 条记录 |
| `assert_database_empty(table)` | 数据表没有任何记录 |
| `assert_model_exists(&model)` | 模型对应的数据表中存在具有该模型主键的记录 |
| `assert_model_missing(&model)` | 模型对应的数据表中不存在具有该模型主键的记录 |

`null` 对应 SQL 的 NULL，数字和布尔值会按照数据库的实际存储方式进行匹配。日期和时间请按照数据库自身的文本格式书写：PostgreSQL 将 `timestamptz` 写为 `2026-10-23 12:00:00+00`，而 MySQL 将 `DATETIME` 写为 `2026-10-23 12:00:00`。当 `assert_database_has` 失败时，它会以该格式显示最接近的数据行。

要读取默认连接之外的数据库连接，请使用 `connection` 指定连接名称，例如 `app.assert_database_count("audits", 1).connection("reporting").await`。

你也可以直接在测试中查询模型，并使用 `assert_eq!` 和 `assert!` 等标准断言来检查其字段；在验证枚举、日期或计算值时，这种方式往往更加简洁：

```rust
let import = Import::find_or_fail(import.id).await?;

assert_eq!(import.status, "failed");
assert!(import.failed_at.is_some());
```

<a id="fakes" name="fakes"></a>
## 模拟（Fakes）

Laravel 提供了内置的模拟替身（Fake），可在测试中拦截调用并记录下来以供断言，从而避免请求外部 API、发送真实邮件或运行外部进程。每个 `fake()` 函数都会返回一个守卫句柄，该句柄在被销毁（drop）前一直有效，因此请将其绑定到一个变量（例如 `let mail = mail::fake();`），而不要使用 `let _ = ...` 将其丢弃。

请参阅各个子系统的测试指南，了解其模拟替身与断言 API：

- [事件广播](/rust/docs/0.x/broadcasting#testing) (`broadcast::fake`)
- [事件](/rust/docs/0.x/events#testing-events) (`event::fake`)
- [功能开关](/rust/docs/0.x/feature-flags#testing) (`feature::fake`)
- [文件存储](/rust/docs/0.x/filesystem#testing) (`storage::fake`)
- [HTTP 客户端](/rust/docs/0.x/http-client#testing) (`client::fake`)
- [邮件](/rust/docs/0.x/mail#testing) (`mail::fake`)
- [通知](/rust/docs/0.x/notifications#testing) (`notification::fake`)
- [进程](/rust/docs/0.x/processes#testing) (`process::fake`)
- [队列](/rust/docs/0.x/queues#testing) (`queue::fake`)
- [短信](/rust/docs/0.x/sms#testing) (`sms::fake`)

<a id="swapping-services" name="swapping-services"></a>
## 替换服务

要测试与外部系统（例如支付网关）交互的代码，可以在服务容器中将真实的[服务](/rust/docs/0.x/container)替换为模拟实现。例如，假设你的结账处理器注入了一个 `Stripe` 服务：

```rust
use app::services::Stripe;
use laravel::prelude::*;

pub async fn store(stripe: Inject<Stripe>) -> laravel::Result<Redirect> {
    stripe.charge(2_000).await?;

    Ok(Redirect::to("/orders"))
}
```

你可以为 `Stripe` 添加一个 `fake` 构造函数，在内存中记录扣款操作，而不是调用 Stripe API：

```rust
// src/services/stripe.rs
use std::sync::Mutex;

pub struct Stripe {
    mode: Mode,
}

enum Mode {
    Live { api_key: String },
    Fake(Mutex<Vec<u64>>),
}

impl Stripe {
    pub fn fake() -> Self {
        Self { mode: Mode::Fake(Mutex::default()) }
    }

    pub async fn charge(&self, cents: u64) -> laravel::Result<()> {
        match &self.mode {
            Mode::Live { api_key } => {
                // Send the charge request to Stripe...
                Ok(())
            }
            Mode::Fake(charges) => {
                charges.lock().unwrap().push(cents);
                Ok(())
            }
        }
    }

    pub fn assert_charged(&self, cents: u64) {
        let Mode::Fake(charges) = &self.mode else {
            panic!("Stripe is not faked");
        };

        assert!(charges.lock().unwrap().contains(&cents));
    }
}
```

在测试中，`app.swap` 会替换服务容器中的该服务，并返回一个用于断言的 `Arc<Stripe>` 句柄：

```rust
use app::services::Stripe;
use laravel::testing::prelude::*;

#[laravel::test]
async fn checkout_charges_the_customer(app: Application) {
    let stripe = app.swap(Stripe::fake());

    app.post("/checkout").await.assert_redirect();

    stripe.assert_charged(2_000);
}
```

请务必在发送任何会解析该服务的请求之前完成服务替换。

当你的处理器接收一个 [Trait 契约](/rust/docs/0.x/container#trait-contracts)（例如 `Inject<dyn Geocoder>`）时，你的模拟实现可以是一个实现了该 Trait 的小型自定义结构体。保留一份它自己的 `Arc` 引用用于断言，并通过 `swap_as` 将其替换进去。下面这个模拟地理编码器会返回固定坐标并记录查询过的每个地址，从而使测试永远不会调用真实的地理编码服务：

```rust
use std::sync::{Arc, Mutex};

use app::services::geocoder::{Coordinates, Geocoder};
use async_trait::async_trait;
use laravel::testing::prelude::*;

#[derive(Default)]
struct FakeGeocoder {
    addresses: Mutex<Vec<String>>,
}

#[async_trait]
impl Geocoder for FakeGeocoder {
    async fn locate(&self, address: &str) -> laravel::Result<Coordinates> {
        self.addresses.lock().unwrap().push(address.to_owned());

        Ok(Coordinates { latitude: 41.8781, longitude: -87.6298 })
    }
}

#[laravel::test]
async fn stores_are_found_near_the_address(app: Application) {
    let geocoder = Arc::new(FakeGeocoder::default());

    app.swap_as(Arc::clone(&geocoder) as Arc<dyn Geocoder>);

    app.get("/stores?address=Chicago").await.assert_ok();

    assert_eq!(*geocoder.addresses.lock().unwrap(), ["Chicago"]);
}
```

<a id="time-travel" name="time-travel"></a>
## 时间旅行

要测试依赖时间的行为（例如邀请过期），请推进应用的时钟，而不是让线程休眠。例如，假设邀请链接在 24 小时后过期：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn invitations_expire_after_a_day(app: Application) {
    let invitation = app.post("/invitations").await;

    let link = invitation.json()["link"].as_str().unwrap().to_owned();

    app.travel(25.hours());

    app.get(&link).await.assert_forbidden();
}
```

`travel` 接收任意单位的时间跨度，例如 `25.hours()` 或 `1.month()`。时间推进后，应用的时间会保持静止，直到你调用 `travel_back`。你还可以调用以下方法：

- `travel_to(time)` 跳转到指定时间，例如 `ZonedDateTime` 或 `Timestamp`。
- `freeze_time()` 将时间冻结在当前时刻。
- `freeze_second()` 将时间冻结在当前秒的起始时刻，从而使测试中用于比较的时间与数据库按秒存储的时间精确匹配。
- `travel_back()` 返回当前真实时间。

每个测试应用都会维护一个独立的时钟，因此并发执行的测试绝不会相互影响时间。请使用 [`laravel::now()`](/rust/docs/0.x/time#the-current-time) 而非 `ZonedDateTime::now()` 或 `SystemTime::now()` 读取当前时间，以便测试能够对其进行控制。

<a id="testing-without-requests" name="testing-without-requests"></a>
## 不通过请求进行测试

有些代码直接调用比通过 HTTP 请求来测试更为简单。由于接收 `Application` 的测试运行在应用上下文（Context）中，你可以直接调用自己的函数，并通过 `app.resolve::<T>()` 解析[服务](/rust/docs/0.x/container)，它会返回与处理器所接收的相同的实例。例如，假设你的应用注册了一个带有 `count` 方法的 `Cart` 服务：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_cart_starts_empty(app: Application) {
    let cart = app.resolve::<Cart>().await;

    assert_eq!(cart.count(), 0);
}
```

<a id="testing-console-commands" name="testing-console-commands"></a>
## 测试控制台命令

调用 `app.command(...)` 可以执行[控制台命令](/rust/docs/0.x/console)、捕获其输出，并对退出状态和输出流进行断言：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn newsletters_can_be_sent(app: Application) {
    app.command("newsletter:send --queue=high")
        .await
        .assert_successful()
        .assert_error_output_contains("Sent.");
}
```

诸如 `console.success` 等状态消息会写入 stderr，因此请使用 `assert_error_output_contains` 进行验证。使用 `assert_output_contains` 验证 stdout 输出（来自 `line` 和表格）。你也可以使用 `assert_output_missing`、`assert_error_output_missing` 和 `assert_no_output` 来断言不存在特定输出。

要模拟交互式用户输入，请在 `await` 该命令之前链式调用 `expects_question`、`expects_confirmation` 或其他 `expects_` 辅助方法。要了解更多信息，请参阅控制台指南中的[测试命令](/rust/docs/0.x/console#testing-commands)。
