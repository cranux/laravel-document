# 邮箱验证

- [简介](#introduction)
- [配置邮箱验证](#setting-up-verification)
- [发送验证链接](#sending-verification-links)
- [验证邮箱](#verifying-the-email)
- [要求已验证的邮箱](#requiring-a-verified-email)
- [更改用户邮箱](#changing-the-email)
- [自定义验证邮件](#customizing-the-verification-email)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

许多 Web 应用要求用户在访问敏感功能或接收事务性邮件之前，先确认其邮箱地址。Laravel 可以向用户的收件箱发送签名验证链接，在用户打开链接时进行校验，并通过中间件保护路由，同时将验证提示页面的渲染交由你的应用自行负责。

在开始之前，请先配置[用户认证](/rust/docs/0.x/authentication)，以便用户能够登录。

<a id="setting-up-verification" name="setting-up-verification"></a>
## 配置邮箱验证

要启用邮箱验证，请在 `User` 模型上派生 `MustVerifyEmail`。该派生宏会从 `email` 读取用户的邮箱地址，并从 `email_verified_at` 读取验证时间戳。新建的应用在 `User` 模型及其数据库迁移中已包含这两个字段：

```rust
use laravel::auth::{Authenticatable, MustVerifyEmail};
use laravel::model::model;
use laravel::time::Timestamp;

#[model]
#[derive(Authenticatable, MustVerifyEmail)]
pub struct User {
    pub id: i64,
    pub email: String,
    pub email_verified_at: Option<Timestamp>,
    // ...
}
```

Laravel 通过[邮件](/rust/docs/0.x/mail)系统发送验证链接，方式是将用户传递给 `mail::to(&user)`。为了让 `User` 可以作为收件人使用，请在 `src/models/user.rs` 中实现 `From<&User> for Address`（参见[收件人](/rust/docs/0.x/mail#recipients)）：

```rust
use laravel::mail::Address;

impl From<&User> for Address {
    fn from(user: &User) -> Self {
        Address::new(&user.email).with_name(&user.name)
    }
}
```

邮箱验证需要在 `Authenticate` 中间件之后配置三个路由：提示用户查收收件箱的提示页面、重新发送验证邮件的路由，以及处理点击验证链接的路由。请使用独立的[限流桶](/rust/docs/0.x/rate-limiting#throttling-routes)对重新发送和验证路由进行限流，以防止邮件轰炸和暴力破解尝试，同时确保请求新链接的用户能够立即打开该链接：

```rust
use laravel::auth::Authenticate;
use laravel::http::middleware::Throttle;

route.middleware(Authenticate).group(|route| {
    route.get("/verify-email", verification::notice);

    route
        .post("/verify-email", verification::resend)
        .middleware(Throttle::per_minute(6).bucket("verification-resend"));

    route
        .get("/verify-email/{id}/{hash}", verification::verify)
        .middleware(Throttle::per_minute(6).bucket("verification-verify"));
});
```

每个验证链接都会在 `{id}` 和 `{hash}` 参数中携带用户的 ID 及其邮箱地址的哈希值，因此验证路由需要同时包含这两个参数。为了让 Laravel 能够定位提示页面和验证路由，请使用 `#[laravel::auth::page(..)]` [标记](/rust/docs/0.x/authentication#marking-pages)这两个处理器：

```rust
#[laravel::auth::page(verification_notice)]
pub async fn notice(user: Authenticated<User>) -> laravel::Result<Response> {
    // ...
}

#[laravel::auth::page(verify_email)]
pub async fn verify(verification: EmailVerification<User>) -> laravel::Result<Redirect> {
    // ...
}
```

<a id="sending-verification-links" name="sending-verification-links"></a>
## 发送验证链接

在用户注册后立即发送第一封验证链接。将 `EmailVerification<User>` 作为处理器参数，并将新用户传递给 `send_link`。以下注册处理器会创建用户、为其登录并发送验证链接：

```rust
use laravel::auth::{Auth, EmailVerification};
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
    verification: EmailVerification<User>,
    Valid(form): Valid<SignUp>,
) -> laravel::Result<Redirect> {
    let user = create!(User {
        name: &form.name,
        email: &form.email,
        password: &form.password,
    })
    .await?;

    auth.login(&user).await?;

    verification.send_link(&user).await?;

    Ok(redirect!(dashboard::show))
}
```

`send_link` 会将一封包含有效期为 60 分钟的签名链接的 `VerificationEmail` [加入队列](/rust/docs/0.x/mail#queueing-mail)。如果用户的邮箱已经完成验证，则不会执行任何操作。

由于邮件可能会丢失且链接会过期，提示页面上通常会提供一个用于请求新链接的表单，并将其提交到 `resend` 处理器。对于已经验证过邮箱的用户（例如在另一个标签页中完成了验证），这两个处理器都会将其导向原本想访问的页面：

```rust
use laravel::auth::{EmailVerification, MustVerifyEmail};
use laravel::inertia::{self, props};
use laravel::prelude::*;

#[laravel::auth::page(verification_notice)]
pub async fn notice(user: Authenticated<User>) -> Response {
    if user.has_verified_email() {
        return Redirect::intended(dashboard::show, ()).into_response();
    }

    inertia::render("auth/VerifyEmail", props! { "email" => &user.email }).into_response()
}

pub async fn resend(
    user: Authenticated<User>,
    verification: EmailVerification<User>,
) -> laravel::Result<Redirect> {
    if user.has_verified_email() {
        return Ok(Redirect::intended(dashboard::show, ()));
    }

    verification.send_link(&user).await?;

    Ok(Redirect::back().with("status", "We've sent you a new verification link."))
}
```

提示处理器返回 `Response`，以便一个分支执行重定向，另一个分支渲染页面。

<a id="verifying-the-email" name="verifying-the-email"></a>
## 验证邮箱

当用户打开链接时，会运行标记了 `#[laravel::auth::page(verify_email)]` 的处理器。请在该处理器中调用 `verify`：

```rust
use laravel::auth::EmailVerification;
use laravel::prelude::*;

#[laravel::auth::page(verify_email)]
pub async fn verify(verification: EmailVerification<User>) -> laravel::Result<Redirect> {
    verification.verify().await?;

    Ok(Redirect::intended(dashboard::show, ()).with("status", "Your email is verified."))
}
```

`verify` 会检查链接未被篡改且未过期，并且确实是发送给当前已登录用户的当前邮箱地址。随后，它会将用户的 `email_verified_at` 设置为当前时间并返回该用户。同一用户两次打开同一个链接会得到相同的结果。

`verify` 会在以下三种情况下拒绝无效请求：

- 访客会被重定向到登录页面；登录后，`Redirect::intended` 会将其带回验证链接。
- 已过期或被篡改的链接会返回带有 [`InvalidSignature`](/rust/docs/0.x/urls#responding-to-invalid-signed-routes) 的 `403` 响应。
- 属于其他用户或已过时邮箱地址的链接会返回带有 `InvalidVerificationLink` 的 `403` 响应。

除了针对过期或无效链接直接显示 `403` 错误页面外，你也可以直接在处理器内部捕获 `InvalidSignature` 和 `InvalidVerificationLink`，并将用户重定向回带有状态消息的验证提示页面：

```rust
use laravel::auth::{EmailVerification, InvalidVerificationLink};
use laravel::prelude::*;
use laravel::url::InvalidSignature;

#[laravel::auth::page(verify_email)]
pub async fn verify(verification: EmailVerification<User>) -> laravel::Result<Redirect> {
    if let Err(error) = verification.verify().await {
        if error.is::<InvalidSignature>() || error.is::<InvalidVerificationLink>() {
            return Ok(redirect!(notice).with(
                "status",
                "That verification link has expired or is invalid. Please request a new one.",
            ));
        }

        return Err(error);
    }

    Ok(Redirect::intended(dashboard::show, ()).with("status", "Your email is verified."))
}
```

你也可以通过注册自定义的[错误渲染器](/rust/docs/0.x/errors#rendering-errors)来全局处理这两种错误。

<a id="requiring-a-verified-email" name="requiring-a-verified-email"></a>
## 要求已验证的邮箱

某些页面（例如账单页面）应当在用户完成邮箱验证后才允许访问。`RequireVerifiedEmail` 中间件仅允许已验证邮箱的用户通过。请将其放在 `Authenticate` 之后：

```rust
use laravel::auth::{Authenticate, RequireVerifiedEmail};

route.middleware(Authenticate).middleware(RequireVerifiedEmail).group(|route| {
    route.get("/billing", billing::show);
});
```

`RequireVerifiedEmail` 会将未验证的用户重定向到你的提示页面。一旦用户打开验证链接，`verify` 处理器中的 `Redirect::intended` 会将其送回最初请求的页面。期望接收 JSON 的请求则会收到 `403` 响应。

如果 `User` 未派生 `MustVerifyEmail`，`RequireVerifiedEmail` 会放行所有已登录的用户。要在自己的代码中直接检查验证状态，请调用 `user.has_verified_email()`：

```rust
use laravel::auth::MustVerifyEmail;

if !user.has_verified_email() {
    // ...
}
```

<a id="changing-the-email" name="changing-the-email"></a>
## 更改用户邮箱

每当用户更新其邮箱地址时，请在同一更新操作中清空 `email_verified_at`，并向更新后的地址发送新的验证链接：

```rust
use laravel::auth::EmailVerification;
use laravel::model::update;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct UpdateEmail {
    #[transform(lowercase)]
    #[validate(required, email)]
    email: String,
}

pub async fn update_email(
    Authenticated(mut user): Authenticated<User>,
    verification: EmailVerification<User>,
    Valid(form): Valid<UpdateEmail>,
) -> laravel::Result<Redirect> {
    update!(user { email: &form.email, email_verified_at: None }).await?;

    verification.send_link(&user).await?;

    Ok(Redirect::back())
}
```

之前发送到旧地址的任何验证链接都会立即失效，因为每个链接都是基于用户当前的邮箱地址生成哈希的。

<a id="customizing-the-verification-email" name="customizing-the-verification-email"></a>
## 自定义验证邮件

默认情况下，Laravel 使用内置的 `laravel::auth::VerificationEmail` 可邮寄类（mailable）发送验证链接，其邮件主题为 "Verify your email address"，并使用 Laravel 的[邮件组件](/rust/docs/0.x/mail#mail-components)进行渲染。

如果不想编写自定义可邮寄类，只想自定义邮件的文案或布局，可以将 `resources/views/auth/verify-email.html` 复制到应用中的 `resources/views/vendor/laravel/auth/verify-email.html` 并按品牌风格进行编辑。该模板会接收表示签名验证链接的 `url` 以及表示有效期的 `minutes`。

要发送自定义的[可邮寄类](/rust/docs/0.x/mail#writing-mailables)，请使用 `url` 构建链接，并在原本调用 `send_link` 的位置将你的可邮寄类加入队列。下面的 `VerifyYourEmail` 可邮寄类会按姓名向用户问候，并渲染 `resources/views/mail/verify-your-email.html`：

```rust
use laravel::auth::{EmailVerification, MustVerifyEmail};
use laravel::mail::{self, Mailable};
use laravel::prelude::*;

#[derive(Mailable)]
#[mail(subject = "Verify your email address")]
pub struct VerifyYourEmail {
    pub name: String,
    pub url: String,
}

pub async fn resend(
    user: Authenticated<User>,
    verification: EmailVerification<User>,
) -> laravel::Result<Redirect> {
    if user.has_verified_email() {
        return Ok(Redirect::intended(dashboard::show, ()));
    }

    let url = verification.url(&user)?;

    mail::to(&user).queue(VerifyYourEmail { name: user.name.clone(), url }).await?;

    Ok(Redirect::back().with("status", "We've sent you a new verification link."))
}
```

与 `send_link` 不同，自定义的邮件即使对已经验证过邮箱的用户也会发出，因此请先像该处理器中那样进行检查。

<a id="testing" name="testing"></a>
## 测试

要测试邮箱验证，请[模拟邮件发送](/rust/docs/0.x/mail#testing)，从已入队的 `VerificationEmail` 中读取签名 `url`，并以该用户的身份访问它：

```rust
use app::models::User;
use laravel::auth::VerificationEmail;
use laravel::mail;
use laravel::testing::prelude::*;

#[laravel::test]
async fn users_can_verify_their_email(app: Application) -> laravel::Result<()> {
    let mail = mail::fake();
    let user = User::factory().unverified().create().await?;

    app.post("/verify-email").acting_as(&user).await.assert_redirect();

    let emails = mail.queued::<VerificationEmail>();
    let link = &emails[0].mailable().url;

    app.get(link)
        .acting_as(&user)
        .await
        .assert_redirect_to(route!(dashboard::show)?);

    Ok(())
}
```

默认的 `User` [模型工厂](/rust/docs/0.x/factories)开箱即用即可创建已验证的用户，因此使用 `User::factory().create().await?` 创建已验证用户，而在测试未验证账号时使用 `.unverified()`。
