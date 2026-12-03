# 身份验证

- [简介](#introduction)
- [配置](#setting-up)
    - [用户类型](#your-user-type)
    - [注册 Session 看守器](#registering-a-guard)
    - [标记页面](#marking-pages)
- [用户登录](#logging-users-in)
    - [尝试登录](#attempting-a-login)
    - [登录尝试限流](#throttling-login-attempts)
    - [记住用户](#remembering-users)
    - [登录已有用户](#logging-in-a-user-you-already-have)
    - [自行处理登录失败](#handling-a-failed-login-yourself)
- [获取已登录用户](#retrieving-the-logged-in-user)
- [保护路由](#protecting-routes)
    - [重定向访客](#redirecting-guests)
    - [仅限访客访问的页面](#pages-for-guests-only)
- [退出登录](#logging-out)
    - [在其他设备上退出登录](#logging-out-other-devices)
- [修改密码](#changing-a-password)
- [无状态身份验证](#request-guards)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 提供了基于 [Session](/rust/docs/0.x/session) 和“记住我” Cookie 的内置身份验证功能，同时还支持[密码重置](/rust/docs/0.x/passwords)和[邮箱验证](/rust/docs/0.x/verification)，并让你的应用能够完全控制自己的登录页面和表单。如果你希望用户使用 Google、GitHub 或 Microsoft 登录，请查阅[社交登录](/rust/docs/0.x/social-login)指南。

身份验证通过“看守器（guard）”和“用户提供器（user provider）”协同工作。看守器负责在每个传入请求中识别用户身份，而提供器负责从存储（通常是你的 `users` 表）中加载该用户。内置的 Session 看守器在 `web` 路由上使用 Session Cookie；对于基于令牌的 API，你可以定义一个[请求看守器](#request-guards)。

一旦身份验证确定了用户是谁，[授权](/rust/docs/0.x/authorization)就会决定他们被允许执行哪些操作。

<a id="setting-up" name="setting-up"></a>
## 配置

新建的应用包含一个 `User` 模型、一个 `users` 数据库迁移以及在 `src/app.rs` 中注册好的 Session 看守器，同时将登录、注册和退出登录路由留给你的应用自行定义。下文将逐步介绍每个部分，以便你根据需要进行自定义，例如让用户通过用户名而不是邮箱登录。

<a id="your-user-type" name="your-user-type"></a>
### 用户类型

你的用户是一个派生了 `Authenticatable` 的[模型](/rust/docs/0.x/models)。该派生宏会从 `id`、`password` 和 `remember_token` 字段中读取用户的 ID、密码哈希和记住令牌。`src/models/user.rs` 中的默认 `User` 模型如下所示：

```rust
use laravel::auth::{Authenticatable, RememberToken};
use laravel::hash::PasswordHash;
use laravel::model::model;
use laravel::time::Timestamp;

#[model]
#[derive(Authenticatable)]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    pub email_verified_at: Option<Timestamp>,
    #[serde(skip)]
    pub password: PasswordHash,
    #[serde(skip)]
    pub remember_token: Option<RememberToken>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}
```

`PasswordHash` 和 `RememberToken` 均未实现 `Serialize`，因此只有在你跳过这两个字段后，`User` 才能通过编译。这样可以确保密码哈希和记住令牌都不会泄露到页面或 JSON 响应中。

用户默认使用邮箱地址登录。若要通过其他列（例如用户名）登录，请使用 `#[auth(username)]` 标记该字段。

`users` 表需要包含一个 `password` 列和一个可空的 `remember_token` 列。默认数据库迁移会创建这两列：

```rust
tx.schema()
    .create("users", |table| {
        table.id();
        table.string("name");
        table.string("email").unique();
        table.timestamp("email_verified_at").nullable();
        table.string("password");
        table.remember_token();
        table.timestamps();
    })
    .await
```

<a id="registering-a-guard" name="registering-a-guard"></a>
### 注册 Session 看守器

Session 看守器将已登录用户的 ID 保存在 Session 中，并在每次请求时向提供器请求该用户。当你的用户是一个模型时，提供器为 `model::Users`，它会通过模型的查询来查找用户。在 `src/app.rs` 中使用它来注册看守器：

```rust
use laravel::model;

use crate::models::User;

Application::configure()
    .with_auth(|auth, _| {
        auth.session::<model::Users<User>>();
    })
```

`model::Users` 会根据邮箱地址（或标记了 `#[auth(username)]` 的列）查找用户。如果你需要阻止特定账号访问应用（例如被停用的用户），可以在[中间件](/rust/docs/0.x/middleware)中拒绝其请求，或在[登录](#handling-a-failed-login-yourself)期间检查其账号状态。

一个应用为一种用户类型注册一个 Session 看守器。对于管理员等角色，请将角色存储在 `User` 模型上，并在[策略](/rust/docs/0.x/authorization)中进行检查。

<a id="marking-pages" name="marking-pages"></a>
### 标记页面

Laravel 需要知道哪些路由负责提供几个核心的身份验证页面，以便将访客重定向到你的登录表单，并生成密码重置或邮箱验证链接。请使用 `#[laravel::auth::page(..)]` 注解对应的处理器：

```rust
use laravel::inertia::{self, Page, props};

#[laravel::auth::page(login)]
pub async fn show_login() -> Page {
    inertia::render("auth/Login", props! {})
}
```

该属性不会改变处理器本身的行为，因此你可以像往常一样为其配置路由和链接。你不需要标记所有页面；只需注解你的应用实际用到的页面即可（例如，如果应用不需要邮箱验证，可以省略 `verification_notice` 和 `verify_email`）：

| 属性 | 页面 | 由谁将用户引导至此 |
| --- | --- | --- |
| `#[laravel::auth::page(login)]` | 登录页面 | [`Authenticate`](#redirecting-guests)，面向访客 |
| `#[laravel::auth::page(home)]` | 已登录用户的主页，例如仪表盘 | [`RedirectIfAuthenticated`](#pages-for-guests-only)，面向已登录用户 |
| `#[laravel::auth::page(reset_password)]` | 设置新密码的表单 | [密码重置邮件](/rust/docs/0.x/passwords#sending-reset-links)中的链接 |
| `#[laravel::auth::page(verification_notice)]` | 提示用户验证邮箱的页面 | [`RequireVerifiedEmail`](/rust/docs/0.x/verification#requiring-a-verified-email)，面向尚未验证邮箱的用户 |
| `#[laravel::auth::page(verify_email)]` | 验证邮箱的处理器 | [验证邮件](/rust/docs/0.x/verification#sending-verification-links)中的链接 |

<a id="logging-users-in" name="logging-users-in"></a>
## 用户登录

用户通过登录页面上的表单进行登录。表单提交到的处理器会校验用户的邮箱和密码，然后将用户存入 Session，以便你的处理器在后续请求中获取该用户。

<a id="attempting-a-login" name="attempting-a-login"></a>
### 尝试登录

在该处理器中，接收 `Auth<User>` 作为参数，并传入表单中的邮箱和密码调用 `attempt`。它会查找用户、校验密码并完成登录：

```rust
use laravel::auth::Auth;
use laravel::hash::Password;
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct Login {
    #[transform(lowercase)]
    #[validate(required, email)]
    email: String,
    #[validate(required)]
    password: Password,
    #[serde(default)]
    remember: bool,
}

pub async fn login(auth: Auth<User>, form: Valid<Login>) -> laravel::Result<Redirect> {
    auth.attempt(&form.email, &form.password).remember(form.remember).await?;

    Ok(Redirect::intended(dashboard::show, ()))
}
```

该表单将 `password` 字段声明为 `laravel::hash::Password`，而不是 `String`。`Password` 类型会避免明文密码出现在日志中，并在密码过长无法进行哈希时使该字段验证失败。如需了解更多信息，请查看哈希指南中关于[密码字段](/rust/docs/0.x/hashing#password-fields)的章节。

当邮箱或密码错误时，`attempt` 会返回一个[验证](/rust/docs/0.x/validation)错误。浏览器会返回表单页面并在 `email` 字段上显示 `"These credentials do not match our records."`，而 JSON 客户端则会收到 `422` 状态码。如果 `User` 使用 `#[auth(username)]` 标记了某个字段，错误则会关联到该字段，因此请确保表单字段使用相同的名称。

登录成功时，`attempt` 会重新生成 Session ID、将用户存入 Session 并返回该用户。`Redirect::intended` 会将用户送回他们在被 [`Authenticate`](#redirecting-guests) 重定向到登录页之前原本尝试访问的 URL，如果不存在则回退到你指定的路由。

Laravel 使用 Bcrypt 对密码进行哈希。当你提高 `BCRYPT_ROUNDS` 时，`attempt` 会在用户下次登录时自动使用新的工作因子重新哈希其密码，如[哈希](/rust/docs/0.x/hashing#determining-if-a-password-needs-to-be-rehashed)文档所述。

<a id="throttling-login-attempts" name="throttling-login-attempts"></a>
### 登录尝试限流

对登录处理器进行限流，可以防止攻击者每分钟尝试数千次密码。如果只想统计失败的尝试并在用户成功登录后清除计数，请提取 `ValidRequest<Login>` 以获取客户端 IP 地址，在调用 `attempt` 之前检查[限流](/rust/docs/0.x/rate-limiting#counting-only-some-attempts)，并且仅在失败时调用 `hit`：

```rust
use laravel::auth::Auth;
use laravel::prelude::*;
use laravel::rate_limit::{self, Limit};
use laravel::validation::ValidRequest;

pub async fn login(auth: Auth<User>, login: ValidRequest<Login>) -> laravel::Result<Redirect> {
    let limit = Limit::per_minute(5);

    let key = format!("login:{}|{}", login.email.to_lowercase(), login.request().ip());

    rate_limit::check(&key, limit).await??;

    if let Err(error) = auth.attempt(&login.email, &login.password).remember(login.remember).await {
        rate_limit::hit(&key, limit).await?;
        return Err(error);
    }

    rate_limit::clear(&key).await?;

    Ok(Redirect::intended(dashboard::show, ()))
}
```

<a id="remembering-users" name="remembering-users"></a>
### 记住用户

许多应用会在登录表单上显示一个“记住我”复选框。调用 `attempt` 时，将它的布尔值传递给 `remember`：

```rust
auth.attempt(&form.email, &form.password)
    .remember(form.remember)
    .await?;
```

被记住的用户会收到一个有效期为 400 天的加密 Cookie。当其 Session 过期后，该 Cookie 会在用户下次访问时自动为其重新登录。

<a id="logging-in-a-user-you-already-have" name="logging-in-a-user-you-already-have"></a>
### 登录已有用户

若要在不校验密码的情况下登录用户（例如在注册后立即登录），请将用户传递给 `login`：

```rust
use laravel::auth::Auth;
use laravel::hash::Password;
use laravel::model::create;
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct SignUp {
    #[validate(required, max_length(255))]
    name: String,
    #[transform(lowercase)]
    #[validate(required, email, unique(User::email))]
    email: String,
    #[validate(required, password, confirmed)]
    password: Password,
}

pub async fn sign_up(
    auth: Auth<User>,
    Valid(form): Valid<SignUp>,
) -> laravel::Result<Redirect> {
    let user = create!(User {
        name: &form.name,
        email: &form.email,
        password: &form.password,
    })
    .await?;

    auth.login(&user).await?;

    Ok(redirect!(dashboard::show))
}
```

`create!` 会为你对密码进行哈希处理，因此明文密码绝不会进入数据库。`login` 同样支持 `.remember(true)`。

在 PostgreSQL 和 SQLite 上，文本比较是区分大小写的，因此 `Taylor@example.com` 和 `taylor@example.com` 在注册或登录时无法匹配。添加 `#[transform(lowercase)]` 会在 `unique(User::email)` 和 `attempt` 执行前对邮箱地址进行规范化处理。如需了解更多信息，请查看验证指南中关于[转换输入字段](/rust/docs/0.x/validation#transforming-input-fields)的章节。

<a id="handling-a-failed-login-yourself" name="handling-a-failed-login-yourself"></a>
### 自行处理登录失败

在内部，`attempt` 会先调用 `validate`，然后调用 `login`。如果你希望在登录失败时执行自定义行为，可以自行调用这两个方法：`validate` 会校验邮箱和密码并返回 `Option<User>`，但不会登录该用户。

例如，假设你的 `users` 表有一个可空的 `suspended_at` 列。下面这个用于处理[上文](#attempting-a-login) `Login` 表单的处理器会记录失败的尝试，并告知被停用的用户其账号被锁定的原因：

```rust
use laravel::auth::Auth;
use laravel::prelude::*;
use laravel::validation::invalid;

pub async fn login(auth: Auth<User>, form: Valid<Login>) -> laravel::Result<Redirect> {
    let Some(user) = auth.validate(&form.email, &form.password).await? else {
        tracing::info!(email = form.email, "failed login");

        invalid!(email => "These credentials do not match our records.");
    };

    if user.suspended_at.is_some() {
        invalid!(email => "This account has been suspended.");
    }

    auth.login(&user).remember(form.remember).await?;

    Ok(Redirect::intended(dashboard::show, ()))
}
```

<a id="retrieving-the-logged-in-user" name="retrieving-the-logged-in-user"></a>
## 获取已登录用户

对于需要已验证用户的处理器，可以提取 `Authenticated<User>`，它会直接解引用为你的 `User` 模型：

```rust
use laravel::auth::Authenticated;
use laravel::inertia::{self, Page, props};

pub async fn show(user: Authenticated<User>) -> Page {
    inertia::render("Dashboard", props! { "name" => &user.name })
}
```

如果访客访问该路由，Laravel 会在处理器运行前将其重定向到登录页面（对于 JSON 请求则返回 `401`），这与 [`Authenticate`](#redirecting-guests) 中间件的行为一致。

对于访客和已登录用户均可访问的路由，请提取 `Auth<User>` 并调用 `auth.user().await?`，它会返回 `Option<User>`：

```rust
use laravel::auth::Auth;
use laravel::inertia::{self, Page, props};

pub async fn home(auth: Auth<User>) -> laravel::Result<Page> {
    let name = auth.user().await?.map(|user| user.name);

    Ok(inertia::render("Home", props! { "name" => name }))
}
```

`Auth<User>` 还提供了 `check()`（返回 `bool`）和 `id()`（返回 `Option<Id>`），并且可以在任何支持提取器的地方使用，包括[中间件](/rust/docs/0.x/middleware)：

```rust
if auth.check().await? {
    // The user is logged in...
}

if let Some(user_id) = auth.id().await? {
    // ...
}
```

当你手头只有 `&Request` 而没有提取器时——例如在 Inertia 中间件的 [`share`](/rust/docs/0.x/inertia#shared-data) 方法中——请附带显式类型注解调用 `request.user()`：

```rust
async fn share(&self, request: &Request) -> laravel::Result<Props> {
    let user: Option<User> = request.user().await?;

    Ok(props! { user => user })
}
```

如果你只需要检查某人是否已登录而无需加载模型，请调用 `request.authenticated()`，它会直接返回 `bool`，无需提供类型参数：

```rust
if request.authenticated().await? {
    // ...
}
```

Laravel 会在当前请求的生命周期内缓存已解析的用户，因此 `Auth`、`Authenticated`、`request.user()` 和 `request.authenticated()` 会共享同一次查询结果。

<a id="protecting-routes" name="protecting-routes"></a>
## 保护路由

`Authenticate` 中间件仅允许已登录用户通过。在你的路由文件中将其附加到一组路由上：

```rust
use laravel::auth::Authenticate;
use laravel::prelude::*;

pub fn routes(route: &mut Router) {
    route.middleware(Authenticate).group(|route| {
        route.get("/dashboard", dashboard::show);
        route.get("/settings", settings::show);
    });
}
```

<a id="redirecting-guests" name="redirecting-guests"></a>
### 重定向访客

`Authenticate` 会将访客发送至[登录页面](#marking-pages)。如果访客当时正在通过 `GET` 访问某个页面，Session 会存储该 URL，以便 `Redirect::intended` 在其登录后将其重定向回原页面。如果请求期望返回 JSON，或者应用没有配置登录页面，则会返回 `401`。

<a id="pages-for-guests-only" name="pages-for-guests-only"></a>
### 仅限访客访问的页面

`RedirectIfAuthenticated` 中间件会将已登录用户发送至[主页](#marking-pages)，如果未标记主页则重定向至 `/`。请将其用于仅访客需要的页面，例如登录页面：

```rust
use laravel::auth::RedirectIfAuthenticated;

route.middleware(RedirectIfAuthenticated).group(|route| {
    route.get("/login", auth::show_login);
    route.post("/login", auth::login);
});
```

<a id="logging-out" name="logging-out"></a>
## 退出登录

要让用户退出登录，请调用 `logout`。它会清除 Session、重新生成 Session ID 和 CSRF 令牌，并使该用户在所有设备上的“记住我” Cookie 失效：

```rust
use laravel::auth::Auth;
use laravel::inertia::Inertia;
use laravel::prelude::*;

pub async fn logout(auth: Auth<User>, inertia: Inertia) -> laravel::Result<Redirect> {
    auth.logout().await?;

    inertia.clear_history();

    Ok(Redirect::to("/"))
}
```

退出登录后，浏览器的后退按钮仍可能显示用户在登录状态下查看过的页面。使用 [Inertia](/rust/docs/0.x/inertia#history-encryption) 时，可以在你的 Inertia 中间件中开启历史记录加密，并在用户退出登录时如上调用 `clear_history`。这样后退按钮就无法恢复这些页面：

```rust
impl inertia::Middleware for HandleInertiaRequests {
    // ...

    fn configure(&self, config: inertia::Config) -> inertia::Config {
        config.encrypt_history(true)
    }
}
```

<a id="logging-out-other-devices" name="logging-out-other-devices"></a>
### 在其他设备上退出登录

若要在不使当前设备退出登录的前提下，让用户退出其他所有活跃 Session，请确认其当前密码并将其传递给 `update_password`：

```rust
use laravel::auth::Auth;
use laravel::hash::Password;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct LogoutOtherDevices {
    #[validate(required, current_password)]
    password: Password,
}

pub async fn logout_other_devices(
    auth: Auth<User>,
    Valid(form): Valid<LogoutOtherDevices>,
) -> laravel::Result<Redirect> {
    auth.update_password(&form.password).await?;

    Ok(Redirect::back().with("status", "You're logged out on your other devices."))
}
```

在底层，Laravel 会在每个 Session 和“记住我” Cookie 中存储用户密码哈希的签名指纹，并在每次请求时进行验证。由于 Bcrypt 每次对密码进行哈希时都会生成新的随机盐，因此即使传入相同的密码，调用 `update_password` 也会生成不同的存储哈希。Laravel 会刷新当前设备上的指纹（保持其登录状态），而其他所有设备的 Session 和“记住我” Cookie 在下次请求时都会因指纹校验失败而自动退出登录。

<a id="changing-a-password" name="changing-a-password"></a>
## 修改密码

要修改已登录用户的密码，请调用 `update_password`。它会对密码进行哈希处理、存储哈希值并保持当前设备处于登录状态。同时应要求用户输入当前密码，以防止他人趁用户电脑未锁定时接管账号：

```rust
use laravel::auth::Auth;
use laravel::hash::Password;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct UpdatePassword {
    #[validate(required, current_password)]
    current_password: Password,
    #[validate(required, password, confirmed)]
    password: Password,
}

pub async fn update(
    auth: Auth<User>,
    Valid(form): Valid<UpdatePassword>,
) -> laravel::Result<Redirect> {
    auth.update_password(&form.password).await?;

    Ok(Redirect::back().with("status", "Password updated."))
}
```

修改密码会让用户从其他所有 Session 和“记住我” Cookie 中退出登录，包括攻击者正在使用的任何会话。只要存储的哈希值发生变化就会触发此行为，即使你是通过其他方式（例如控制台命令）存储的新哈希也不例外。

<a id="request-guards" name="request-guards"></a>
## 无状态身份验证

API 客户端（例如移动应用或其他服务器）通常会使用 Bearer 令牌、API 密钥请求头或签名凭据对每次请求进行身份验证，而不是使用 Session Cookie。要对无状态请求进行身份验证，请在一个[服务](/rust/docs/0.x/container)上实现 `RequestGuard`。它的 `user` 方法会检查传入的 `Request`，并返回匹配的用户；如果请求无法通过验证，则返回 `None`。

请存储每个 API 令牌的哈希值而不是明文令牌，以免数据库泄露时暴露有效凭据。假设你的 `users` 表有一个 `api_token` 列，用于保存通过 [`sha2`](https://docs.rs/sha2) 和 [`hex`](https://docs.rs/hex) crate（使用 `cargo add sha2 hex` 安装）计算出的 SHA-256 哈希。下面位于 `src/http/guards.rs` 中的看守器会从 `Authorization: Bearer` 请求头中读取 Bearer 令牌：

```rust
use laravel::auth::RequestGuard;
use laravel::container::singleton;
use laravel::prelude::*;
use sha2::{Digest, Sha256};

use crate::models::User;

#[singleton]
pub struct ApiTokens;

impl RequestGuard for ApiTokens {
    type User = User;

    async fn user(&self, request: &Request) -> laravel::Result<Option<User>> {
        let Some(token) = request.bearer_token() else {
            return Ok(None);
        };

        let hash = hex::encode(Sha256::digest(token));

        User::first_where(User::api_token.eq(hash)).await
    }
}
```

要使用该看守器保护路由，请使用 `Authenticate::via`，它会在每次请求时运行该看守器：

```rust
use laravel::auth::Authenticate;

route.middleware(Authenticate::via::<ApiTokens>()).group(|route| {
    route.get("/me", users::me);
});
```

如果看守器返回 `None`，Laravel 会返回与 `Authenticate` 相同的未验证响应：JSON 请求返回 `401`，浏览器请求则重定向到登录页面。否则，`Authenticated<User>`、`Auth<User>` 和 `request.user()` 都会解析为已验证的用户：

```rust
use laravel::prelude::*;

pub async fn me(Authenticated(user): Authenticated<User>) -> Json<User> {
    Json(user)
}
```

请求看守器不需要 Session，因此它适用于 `api` 分组中的路由。由于这些路由没有 Session，`login`、`attempt`、`logout` 和 `update_password` 在这些路由上会返回服务器错误。
<a id="testing" name="testing"></a>
## 测试

要以已登录用户的身份发送测试请求，请使用 `acting_as`：

```rust
use app::models::User;
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_dashboard_greets_the_user(app: Application) -> laravel::Result<()> {
    let user = User::factory().create().await?;

    app.get("/dashboard")
        .acting_as(&user)
        .await
        .assert_ok()
        .assert_see(&format!("Hello, {}", user.name));

    Ok(())
}
```

`acting_as` 同样适用于受[请求守卫](#request-guards)保护的路由，并且不会运行该守卫。

要测试登录本身，可以使用工厂创建一个用户，并将其凭据通过 POST 请求发送到你的登录路由：

```rust
use app::models::User;
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn users_can_log_in(app: Application) -> laravel::Result<()> {
    let user = create!(User::factory() { password: "password" }).await?;

    let response = app
        .post("/login")
        .form([("email", user.email.as_str()), ("password", "password")])
        .await;

    response
        .assert_redirect_to("/dashboard")
        .assert_authenticated_as(&user);

    app.get("/dashboard")
        .with_cookies_from(&response)
        .await
        .assert_ok();

    Ok(())
}
```

`assert_authenticated` 用于验证会话中已有用户登录，`assert_authenticated_as(&user)` 用于验证登录的是哪个用户，而 `assert_guest` 则用于确认当前没有用户通过认证（例如在提交无效密码之后）。传入 `with_cookies_from(&response)` 会将该响应的会话 Cookie 携带到下一次请求中。
