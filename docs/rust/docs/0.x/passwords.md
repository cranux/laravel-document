# 重置密码

- [简介](#introduction)
- [准备应用程序](#preparing-your-application)
- [路由](#routing)
- [发送重置链接](#sending-reset-links)
- [重置密码](#resetting-the-password)
    - [重置后登录用户](#logging-in-after-a-reset)
    - [在显示表单前检查链接](#checking-a-link)
- [自定义重置邮件](#customizing-the-reset-email)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 可以通过 `Passwords<User>` 提取器处理密码重置令牌的生成与验证、发送重置邮件以及更新用户密码，同时将路由和表单交由你的应用程序负责。

在开始之前，请先配置[用户认证](/rust/docs/0.x/authentication)，以便用户能够登录。

<a id="preparing-your-application" name="preparing-your-application"></a>
## 准备应用程序

Laravel 通过将用户传递给 `mail::to(&user)`，使用[邮件](/rust/docs/0.x/mail)系统发送密码重置邮件。要使 `User` 可作为收件人使用，请在 `src/models/user.rs` 中实现 `From<&User> for Address`（参见[收件人](/rust/docs/0.x/mail#recipients)）：

```rust
use laravel::mail::Address;

impl From<&User> for Address {
    fn from(user: &User) -> Self {
        Address::new(&user.email).with_name(&user.name)
    }
}
```

重置邮件会被[加入队列](/rust/docs/0.x/mail#queueing-mail)，这样响应无需等待邮件服务商处理，这也意味着必须运行[队列工作进程](/rust/docs/0.x/queues#running-the-worker)才能投递这些邮件。

Laravel 将重置令牌保存在默认的[缓存](/rust/docs/0.x/cache)存储中。当你运行多台服务器时，请使用所有服务器共享的存储（例如 `database` 或 `redis`），而不是 `memory`。

重置链接以请求的主机名开头。在生产环境中，Laravel 仅响应 `APP_URL` 中的主机及其子域名的请求，因此伪造的 `Host` 请求头无法将链接指向其他站点。如果你还为其他域名提供服务，请将它们添加到[受信任主机](/rust/docs/0.x/middleware#trusting-hosts)中。

<a id="routing" name="routing"></a>
## 路由

密码重置需要四个路由：两个用于显示忘记密码表单和发送链接，另外两个用于显示重置表单和保存新密码。将它们添加到你的 `web` 路由中，并置于 `RedirectIfAuthenticated` 之后，该中间件会将已登录的用户重定向到其主页：

```rust
use laravel::auth::RedirectIfAuthenticated;

route.middleware(RedirectIfAuthenticated).group(|route| {
    route.get("/forgot-password", passwords::show_forgot_password);
    route.post("/forgot-password", passwords::send_reset_link);
    route.get("/reset-password/{token}", passwords::show_reset_password);
    route.post("/reset-password", passwords::reset_password);
});
```

<a id="sending-reset-links" name="sending-reset-links"></a>
## 发送重置链接

你的忘记密码页面应显示一个包含 `email` 字段的表单。当用户提交该表单时，验证邮箱并将其传递给 `send_reset_link`，该方法会向用户发送一封包含重置页面链接的邮件：

```rust
use laravel::auth::Passwords;
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct ForgotPassword {
    #[validate(required, email)]
    email: String,
}

pub async fn show_forgot_password() -> Page {
    inertia::render("auth/ForgotPassword", props! {})
}

pub async fn send_reset_link(
    passwords: Passwords<User>,
    Valid(form): Valid<ForgotPassword>,
) -> laravel::Result<Redirect> {
    passwords.send_reset_link(&form.email).await?;

    Ok(
        Redirect::back()
            .with("status", "If that email has an account, we've sent it a reset link."),
    )
}
```

当没有用户匹配该邮箱时，`send_reset_link` 不会发送任何邮件，并返回相同的结果，从而确保响应永远不会泄露账号是否存在。在这两种情况下，请保持你的状态提示消息完全一致。如果用户在 60 秒内再次请求链接，`send_reset_link` 会跳过发送；否则，新链接将替换之前的链接。

<a id="resetting-the-password" name="resetting-the-password"></a>
## 重置密码

邮件中的链接会打开你使用 `#[laravel::auth::page(reset_password)]` [标记](/rust/docs/0.x/authentication#marking-pages)的处理器。重置令牌会通过 `{token}` 路由参数传入，邮箱地址会通过查询字符串传入，例如 `https://acme.test/reset-password/4Fq…?email=taylor%40laravel.com`。

你的重置页面应显示一个包含邮箱、新密码及其确认字段以及隐藏令牌字段的表单。当用户提交该表单时，将表单的值传递给 `reset`：

```rust
use laravel::auth::Passwords;
use laravel::hash::Password;
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct ResetPassword {
    #[validate(required)]
    token: String,
    #[validate(required, email)]
    email: String,
    #[validate(required, password, confirmed)]
    password: Password,
}

#[laravel::query]
pub struct ResetLink {
    #[default]
    email: String,
}

#[laravel::auth::page(reset_password)]
pub async fn show_reset_password(
    Params(token): Params<String>,
    Query(ResetLink { email }): Query<ResetLink>,
) -> Page {
    inertia::render(
        "auth/ResetPassword",
        props! { "token" => token, "email" => email },
    )
}

pub async fn reset_password(
    passwords: Passwords<User>,
    Valid(form): Valid<ResetPassword>,
) -> laravel::Result<Redirect> {
    passwords.reset(&form.email, &form.token, &form.password).await?;

    Ok(redirect!(auth::show_login).with("status", "Your password has been reset."))
}
```

将邮箱字段设为只读，并添加 `autocomplete="username"`，以便密码管理器将该新密码保存到对应的账号下。

`reset` 会验证重置令牌、存储新密码并返回该用户。每个重置令牌均为一次性使用，有效期为 60 分钟。如果重置令牌无效或已过期，`reset` 会在 `email` 字段上返回一条验证错误，消息为 `"This password reset token is invalid."`，因此请显示该字段的错误信息。与[修改密码](/rust/docs/0.x/authentication#changing-a-password)一样，重置密码会将用户从所有设备上登出。

<a id="logging-in-after-a-reset" name="logging-in-after-a-reset"></a>
### 重置后登录用户

`reset` 不会自动登录用户。如果你想直接登录用户而不是将他们跳转到登录页面，可以将 `reset` 返回的用户传递给 `login`：

```rust
use laravel::auth::{Auth, Passwords};
use laravel::prelude::*;

pub async fn reset_password(
    passwords: Passwords<User>,
    auth: Auth<User>,
    Valid(form): Valid<ResetPassword>,
) -> laravel::Result<Redirect> {
    let user = passwords.reset(&form.email, &form.token, &form.password).await?;

    auth.login(&user).await?;

    Ok(redirect!(dashboard::show))
}
```

<a id="checking-a-link" name="checking-a-link"></a>
### 在显示表单前检查链接

用户可能会打开已过期或已使用过的链接。为了在用户输入新密码前通知他们，可以在重置页面上调用 `validate`。它会返回匹配的用户或 `None`，并且不会消耗该重置令牌：

```rust
use laravel::auth::Passwords;
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;

#[laravel::auth::page(reset_password)]
pub async fn show_reset_password(
    passwords: Passwords<User>,
    Params(token): Params<String>,
    Query(ResetLink { email }): Query<ResetLink>,
) -> laravel::Result<Page> {
    if passwords.validate(&email, &token).await?.is_none() {
        return Ok(inertia::render("auth/ResetLinkExpired", props! {}));
    }

    Ok(inertia::render(
        "auth/ResetPassword",
        props! { "token" => token, "email" => email },
    ))
}
```

<a id="customizing-the-reset-email" name="customizing-the-reset-email"></a>
## 自定义重置邮件

默认情况下，Laravel 使用内置的 `laravel::auth::ResetPasswordEmail` 可邮寄类发送密码重置链接，其邮件主题为 "Reset your password"，并使用 Laravel 的[邮件组件](/rust/docs/0.x/mail#mail-components)进行渲染。

如果不想编写自定义可邮寄类而只希望自定义邮件的文案或布局，可以将 `resources/views/auth/reset-password.html` 复制到应用程序中的 `resources/views/vendor/laravel/auth/reset-password.html`，然后根据你的品牌风格进行编辑。该模板会接收表示重置链接的 `url` 和表示有效期窗口的 `minutes`。

要发送自定义[可邮寄类](/rust/docs/0.x/mail#writing-mailables)（例如按用户名向用户问候的 `ResetYourPassword` 邮件），请调用 `send_reset_link_with`。它会生成一个重置令牌，并将用户和重置令牌同时传递给你的闭包，以便你构建链接并将邮件加入队列。由于每个重置令牌都与传入的邮箱地址绑定，因此请在该链接中包含相同的邮箱地址：

```rust
use laravel::auth::Passwords;
use laravel::mail;
use laravel::prelude::*;

pub async fn send_reset_link(
    passwords: Passwords<User>,
    Valid(form): Valid<ForgotPassword>,
) -> laravel::Result<Redirect> {
    passwords
        .send_reset_link_with(&form.email, async |user, token| {
            let url = route!(show_reset_password, token = &token, email = &form.email)?;

            mail::to(&user).queue(ResetYourPassword { name: user.name.clone(), url }).await
        })
        .await?;

    Ok(
        Redirect::back()
            .with("status", "If that email has an account, we've sent it a reset link."),
    )
}
```

由于重置令牌允许修改用户密码，请勿将其保存在未加密的存储中。请通过 `mail::to(..).queue(..)` 将邮件加入队列（它会对队列邮件进行加密），而不要将重置令牌放入普通的[队列任务](/rust/docs/0.x/queues)中。

<a id="testing" name="testing"></a>
## 测试

要测试密码重置，请先[模拟邮件](/rust/docs/0.x/mail#testing)，从已入队的 `ResetPasswordEmail` 中读取 `token`，然后使用它提交重置表单：

```rust
use app::models::User;
use laravel::auth::ResetPasswordEmail;
use laravel::mail;
use laravel::testing::prelude::*;

#[laravel::test]
async fn users_can_reset_their_password(app: Application) -> laravel::Result<()> {
    let mail = mail::fake();
    let user = User::factory().create().await?;

    app.post("/forgot-password")
        .form([("email", user.email.as_str())])
        .await
        .assert_redirect();

    let emails = mail.queued::<ResetPasswordEmail>();
    let token = &emails[0].mailable().token;

    app.post("/reset-password")
        .form([
            ("token", token.as_str()),
            ("email", user.email.as_str()),
            ("password", "new-password"),
            ("password_confirmation", "new-password"),
        ])
        .await
        .assert_redirect_to(route!(auth::show_login)?);

    Ok(())
}
```
