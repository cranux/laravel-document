# 社交登录

- [简介](#introduction)
- [配置](#configuration)
    - [Google](#google)
    - [GitHub](#github)
    - [Microsoft](#microsoft)
- [准备 users 表](#preparing-your-users-table)
- [认证](#authentication)
    - [路由](#routing)
    - [登录用户](#logging-the-user-in)
    - [关联已有账号](#linking-existing-accounts)
    - [当用户取消授权时](#when-the-user-cancels)
    - [访问作用域与可选参数](#access-scopes-and-optional-parameters)
- [获取用户详情](#retrieving-user-details)
    - [限制仅允许组织内成员登录](#restricting-logins-to-your-organization)
- [添加服务提供商](#adding-providers)
    - [从服务提供商的 API 读取个人资料](#reading-profiles-from-the-providers-api)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

允许用户使用现有的 Google、GitHub 或 Microsoft 账号登录，可以省去他们再创建一个新密码的麻烦。你也可以[添加其他服务提供商](#adding-providers)，例如 GitLab、Discord 或你公司自己的 OAuth 服务器。`laravel::auth::social` 模块负责处理 OAuth 重定向、状态验证以及个人资料查询，并返回用户的服务提供商 ID、姓名和电子邮箱地址，以便你的应用存储所需信息并通过 [`Auth`](/rust/docs/0.x/authentication#logging-in-a-user-you-already-have) 让用户登录。

由于社交登录会在 [Session](/rust/docs/0.x/session) 中存储 OAuth 状态，请将其路由注册在 `web` 中间件组中。

<a id="configuration" name="configuration"></a>
## 配置

在用户可以使用某个服务提供商登录之前，请先在该服务提供商的开发者控制台中创建一个 OAuth 应用。控制台会为你提供一个客户端 ID（client ID）和客户端密钥（client secret），你需要将它们添加到 `.env` 文件中。只需添加你的应用所提供的服务提供商即可：

```ini
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

MICROSOFT_CLIENT_ID=
MICROSOFT_CLIENT_SECRET=
```

创建应用时，控制台还会要求填写回调 URL（callback URL）。这是用户批准你的应用授权后，服务提供商将其跳转回的地址。Laravel 期望在你的应用 URL 下提供 `/auth/{provider}/callback`，例如 `https://example.com/auth/google/callback`。对于本地开发，也请同时注册 `http://localhost:8000/auth/google/callback`。

如需使用其他回调 URL，请将 `GOOGLE_REDIRECT_URI`、`GITHUB_REDIRECT_URI` 或 `MICROSOFT_REDIRECT_URI` 设置为你在服务提供商处注册的 URL，并为你的[回调路由](#routing)配置相同的路径。单独填写路径时，它将相对于你的应用 URL 解析：

```ini
GOOGLE_REDIRECT_URI=/login/google/callback
```

<a id="google" name="google"></a>
### Google

在 [Google Cloud 控制台](https://console.cloud.google.com/apis/credentials) 中，创建一个类型为 **Web application**（Web 应用）的 **OAuth client ID**，并在 **Authorized redirect URIs**（已获授权的重定向 URI）下添加你的回调 URL。

<a id="github" name="github"></a>
### GitHub

在你的 GitHub 设置中，打开 **Developer settings**，然后进入 **OAuth Apps** 并创建一个新应用。其中的 **Authorization callback URL** 即为你的回调 URL。

如果你的公司运行着 GitHub Enterprise Server，请改在该服务器上创建 OAuth 应用，并将 `GITHUB_URL` 设置为你的服务器地址。Laravel 会将用户发送到该地址进行登录，并从其 `/api/v3` API 读取用户资料：

```ini
GITHUB_URL=https://github.example.com
```

<a id="microsoft" name="microsoft"></a>
### Microsoft

在 Microsoft Entra 管理中心中，打开 **App registrations**（应用注册）并注册一个新应用。将你的回调 URL 添加为 **Web** 重定向 URI，然后在 **Certificates & secrets**（证书和密码）下创建一个客户端密钥。

你所选择的 **Supported account types**（支持的账户类型）必须与 `MICROSOFT_TENANT` 相匹配：

| `MICROSOFT_TENANT` | 允许登录的用户范围 |
| --- | --- |
| `common` | 拥有工作、学校或个人 Microsoft 账号的任意用户（默认值） |
| `organizations` | 拥有工作或学校账号的任意用户 |
| `consumers` | 拥有个人 Microsoft 账号的任意用户 |
| 租户 ID | 仅限该单一组织内的人员 |

在 **Token configuration**（令牌配置）下，将 `xms_edov` 可选声明添加到 ID 令牌中。该声明用于确认工作或学校账号的电子邮箱地址已由 Microsoft 验证；如果没有该声明，Laravel 会将这些地址视为未验证，并且不会将账号[关联到已有用户](#linking-existing-accounts)。个人 Microsoft 账号不需要此声明。

<a id="preparing-your-users-table" name="preparing-your-users-table"></a>
## 准备 users 表

你的 `users` 表需要 `provider` 和 `provider_id` 列来存储每位用户关联的社交账号，并需要一个可空的 `password` 列，以支持未设置密码即注册的用户。以下数据库迁移会更新默认的 `users` 表：

```rust
// database/migrations/2026_11_06_120000_add_social_login_to_users_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .alter("users", |table| {
            table.string("password").nullable().change();
            table.string("provider").nullable();
            table.string("provider_id").nullable();

            table.unique(["provider", "provider_id"]);
        })
        .await
}
```

随后将这些字段添加到你的 `User` 模型中，并将密码字段设为 `Option`。`Provider` 字段用于存储服务提供商的名称，例如 `google` 或 `github`：

```rust
// src/models/user.rs
use laravel::auth::social::Provider;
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
    pub password: Option<PasswordHash>,
    #[serde(skip)]
    pub remember_token: Option<RememberToken>,
    pub provider: Option<Provider>,
    pub provider_id: Option<String>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}
```

对于拥有密码的用户，你的登录表单依然可以正常使用。通过服务提供商注册的用户在通过[密码重置](/rust/docs/0.x/passwords)设置密码之前，无法通过登录表单登录。

<a id="authentication" name="authentication"></a>
## 认证

<a id="routing" name="routing"></a>
### 路由

要让用户通过服务提供商登录，你需要两个路由：一个将用户发送到服务提供商，另一个在用户返回时接收请求。使用 `{provider}` 参数可以让这一对路由服务所有服务提供商。将它们添加到 `src/routes/web.rs` 中的 [`RedirectIfAuthenticated`](/rust/docs/0.x/authentication#pages-for-guests-only) 路由组里，与其他仅限访客访问的页面放在一起：

```rust
use laravel::auth::RedirectIfAuthenticated;
use laravel::prelude::*;

use crate::http::handlers::social;

pub fn routes(route: &mut Router) {
    route.middleware(RedirectIfAuthenticated).group(|route| {
        route.get("/auth/{provider}/redirect", social::redirect);
        route.get("/auth/{provider}/callback", social::callback);
    });
}
```

重定向处理器会将服务提供商传递给 `social::redirect`，从而将用户发送到该服务提供商的登录页面：

```rust
// src/http/handlers/social.rs
use laravel::auth::social::{self, Provider};
use laravel::prelude::*;

pub async fn redirect(Params(provider): Params<Provider>) -> laravel::Result<Redirect> {
    social::redirect(provider)
}
```

`social::redirect` 接受 `google`、`github`、`microsoft` 以及[你添加的服务提供商](#adding-providers)的名称。URL 中的任何其他名称都会返回 `404`。未配置客户端 ID 和密钥的服务提供商也会返回 `404`，并记录一条包含缺失环境变量名称的警告日志。

在你的登录页面中链接到该重定向路由。Inertia 的 `<Link>` 与普通的 `<a>` 标签同样适用。对于 `<Link>` 访问，`social::redirect` 会指示 Inertia 通过整页加载离开你的应用，因为后台请求无法跟随重定向跳转到服务提供商：

```tsx
import { Link } from "@inertiajs/react";

<Link href="/auth/google/redirect">Continue with Google</Link>
<Link href="/auth/microsoft/redirect">Continue with Microsoft</Link>
```

<a id="logging-the-user-in" name="logging-the-user-in"></a>
### 登录用户

当用户批准你的应用授权后，服务提供商会将他们重定向回你的回调路由。`social::user` 会验证回调状态是否与当前 Session 中的登录尝试匹配，并从服务提供商处获取用户资料。以下回调处理器会在用户首次登录时创建账号并让其登录：

```rust
use laravel::auth::Auth;
use laravel::auth::social::{self, Provider};
use laravel::model::{create, update};
use laravel::prelude::*;

use crate::http::handlers::{dashboard, login};
use crate::models::User;

pub async fn callback(
    Params(provider): Params<Provider>,
    auth: Auth<User>,
) -> laravel::Result<Redirect> {
    let profile = social::user(provider).await?;

    let Some(user) = find_or_create_user(&profile).await? else {
        return Ok(
            redirect!(login::show)
                .with("status", "We couldn't confirm your email address."),
        );
    };

    auth.login(&user).remember(true).await?;

    Ok(Redirect::intended(dashboard::show, ()))
}

async fn find_or_create_user(profile: &social::User) -> laravel::Result<Option<User>> {
    let linked = User::first_where(
        User::provider.eq(&profile.provider) & User::provider_id.eq(&profile.id),
    )
    .await?;

    if linked.is_some() {
        return Ok(linked);
    }

    let Some(email) = profile.verified_email() else {
        return Ok(None);
    };

    if let Some(mut user) = User::first_where(User::email.eq(email)).await? {
        if user.email_verified_at.is_none() {
            update!(user { password: None, email_verified_at: laravel::now() }).await?;
        }

        if user.provider.is_none() {
            update!(user { provider: &profile.provider, provider_id: &profile.id }).await?;
        }

        return Ok(Some(user));
    }

    let user = create!(User {
        name: profile.name.as_deref().unwrap_or(email),
        email,
        email_verified_at: laravel::now(),
        provider: &profile.provider,
        provider_id: &profile.id,
    })
    .await?;

    Ok(Some(user))
}
```

该处理器通过用户在服务提供商处的 ID 查找回访用户，即使用户在服务提供商处更改了电子邮箱地址，该 ID 也会保持不变。请始终优先通过 `profile.provider` 和 `profile.id` 查找用户，切勿仅凭电子邮箱查找。

由于服务提供商已确认新用户的电子邮箱地址，因此处理器会将其标记为已验证，用户也不会收到[验证邮件](/rust/docs/0.x/verification)。当服务提供商未发送已验证的邮箱地址时，处理器会改为附带一条提示消息将用户送回登录页面。

<a id="linking-existing-accounts" name="linking-existing-accounts"></a>
### 关联已有账号

先前使用密码注册的用户之后可能会点击 **Continue with Google**（使用 Google 继续）。上述处理器会通过电子邮箱地址找到他们的账号，将其与 Google 账号关联，并让他们登录。

在关联一个电子邮箱地址从未经过验证的账号之前，处理器会清除该账号的密码。如果没有这一步，攻击者就可以使用别人的邮箱和自己设定的密码注册，等待真正的邮箱所有者使用 Google 登录，然后再用那个密码登录该账号。清除密码还会使所有现有的 Session 和“记住我”Cookie 失效。由于服务提供商已经验证了该电子邮箱地址的所有权，处理器会将其标记为已验证；如果用户日后需要密码，可以通过[密码重置](/rust/docs/0.x/passwords)来设置。

仅允许通过 `verified_email` 返回的电子邮箱地址来关联账号。只有当服务提供商确认用户控制该邮箱时，它才会返回该地址。未验证的地址可能属于任何人。例如，任何 Microsoft 组织的管理员都可以将其名下某个账号的电子邮箱设置为你用户的邮箱地址。如果按该地址进行关联，就会让他们得以冒充你的用户登录。

当你获取电子邮箱是用于展示或联系，而非用于关联账号时，请读取 `profile.email`。即使邮箱未验证，它也会提供该地址，同时 `verified` 会表明服务提供商是否已确认所有权。

<a id="when-the-user-cancels" name="when-the-user-cancels"></a>
### 当用户取消授权时

当用户在服务提供商的授权确认页面拒绝授权时，`social::user` 会返回 `social::Error::Denied`；如果使用 `?` 向上传播该错误，则会响应 `403`。若要改为将用户重定向回登录页面，请在回调处理器中对结果进行模式匹配：

```rust
let profile = match social::user(provider).await {
    Ok(profile) => profile,
    Err(social::Error::Denied) => return Ok(redirect!(login::show)),
    Err(error) => return Err(error.into()),
};
```

其余错误可使用 `?` 继续传播。当回调状态与当前 Session 中发起的登录不匹配时（例如重新打开旧的回调 URL），`Error::InvalidState` 会返回 `403`。当服务提供商返回错误或不可信的响应时，`Error::Provider` 会返回 `502`，并且 Laravel 会自动记录详细信息。

<a id="access-scopes-and-optional-parameters" name="access-scopes-and-optional-parameters"></a>
### 访问作用域与可选参数

默认情况下，每个服务提供商都会请求用户的个人资料和电子邮箱地址。如需请求更多权限（例如访问用户的 GitHub 仓库），请先调用 `social::provider` 并在重定向前添加作用域。所添加的作用域会追加到默认作用域中：

```rust
use laravel::auth::social::{self, Provider};
use laravel::prelude::*;

pub async fn connect_github() -> laravel::Result<Redirect> {
    social::provider(Provider::GITHUB).scopes(["repo"]).redirect()
}
```

部分服务提供商还支持在重定向时传入其他参数。例如，`prompt=select_account` 会让 Google 和 Microsoft 始终显示账号选择器，即使用户当前仅登录了一个账号：

```rust
social::provider(Provider::GOOGLE).with([("prompt", "select_account")]).redirect()
```

社交登录本身会自动设置 `state`、`scope`、`redirect_uri` 以及其他几个参数，如果你向 `with` 传入其中之一，程序将会 panic。请使用 `scopes` 来请求作用域。

<a id="retrieving-user-details" name="retrieving-user-details"></a>
## 获取用户详情

`social::user` 返回一个 `social::User`，其中包含服务提供商返回的个人资料字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `provider` | `Provider` | 用户登录所使用的服务提供商 |
| `id` | `String` | 用户在服务提供商处的稳定 ID |
| `name` | `Option<String>` | 用户的全名 |
| `nickname` | `Option<String>` | 用户的用户名，例如其 GitHub 用户名（Google 和 Microsoft 为 `None`） |
| `email` | `Option<Email>` | 电子邮箱地址（`email.address`）以及服务提供商是否已验证该邮箱（`email.verified`） |
| `avatar` | `Option<String>` | 用户的头像 URL（Microsoft 为 `None`） |
| `token` | `Token` | 用于代表用户调用服务提供商 API 的 OAuth 访问令牌 |
| `raw` | `serde_json::Value` | 服务提供商返回的原始声明或个人资料载荷 |

`Token` 保存着 OAuth 凭据：`access`（`String`）、`refresh`（`Option<String>`）、`expires_at`（`Option<Timestamp>`）和 `scopes`（`Vec<String>`）。如果后续需要调用服务提供商的 API，请将 `Token` 存储在[加密列](/rust/docs/0.x/encryption#encrypted-lists-and-structs)中：

```rust
// src/models/user.rs
use laravel::auth::social::Token;
use laravel::crypt::Encrypted;
use laravel::model::model;

#[model]
pub struct User {
    pub id: i64,
    // ...
    #[serde(skip)]
    pub github_token: Option<Encrypted<Token>>,
}
```

在回调期间保存 `profile.token`，之后每当需要调用服务提供商的 API 时读取 `token.access` 即可：

```rust
use laravel::http::client;
use laravel::model::update;

// Store the encrypted token in your callback...
update!(user { github_token: profile.token }).await?;

// Later, read the decrypted token to call the provider's API...
if let Some(token) = &user.github_token {
    let repos = client::get("https://api.github.com/user/repos")
        .token(&token.access)
        .await?;
}
```

对于服务提供商发送的任何其他信息，可在回调中读取 `raw`。对于 Google 和 Microsoft，`raw` 保存着用户 ID 令牌的声明信息。对于 GitHub，它保存着 GitHub `/user` API 的响应，其中包括用户所在的公司：

```rust
let company = profile.raw["company"].as_str();
```

<a id="restricting-logins-to-your-organization" name="restricting-logins-to-your-organization"></a>
### 限制仅允许组织内成员登录

若要仅允许你自己组织内的 Microsoft 账号登录，请将 [`MICROSOFT_TENANT`](#microsoft) 设置为你的租户 ID。Microsoft 随后会拒绝其他所有人。

Google 需要在 `social::user` 返回个人资料后，立即在回调处理器中进行检查。Google Workspace 账号会在 `hd` 声明中携带其域名，而个人账号则没有该声明：

```rust
laravel::abort_if(profile.provider == Provider::GOOGLE && profile.raw["hd"] != "example.com", 403)?;
```

你也可以向 [`with`](#access-scopes-and-optional-parameters) 传入 `("hd", "example.com")`，这样 Google 的账号选择器就只会提供你所在组织的账号。无论如何请保留上述检查，因为任何人都可以从 URL 中移除该参数。
<a id="adding-providers" name="adding-providers"></a>
## 添加提供商

如果你的用户通过 Laravel 未内置开箱即用支持的服务（例如 GitLab、Okta 或 Keycloak）登录，你可以使用任意名称注册自己的 OAuth 2.0 提供商。注册后，`social::redirect`、`social::user` 和 `social::fake` 就会像支持 `google` 一样接受该名称，因此本页中的路由、回调处理器和测试无需更改即可工作。像配置 Google 一样，将 `/auth/gitlab/callback` 注册为该提供商的回调 URL。

Laravel 会自动为自定义提供商处理 OAuth state、PKCE、会话验证以及令牌交换。

要添加提供商，请实现 `social::Driver` Trait。你的驱动需要提供该提供商的授权 URL、令牌 URL 和默认作用域，其 `user` 方法则从颁发的令牌中加载用户资料。例如，下面的 GitLab 驱动从一个字段读取其服务器地址，因此它既适用于 `gitlab.com`，也适用于自托管的 GitLab 实例：

```rust
// src/social.rs
use laravel::auth::social::{self, Driver, Profile, Tokens};

pub struct GitLab {
    pub url: String,
}

impl Driver for GitLab {
    fn authorize_url(&self) -> String {
        format!("{}/oauth/authorize", self.url)
    }

    fn token_url(&self) -> String {
        format!("{}/oauth/token", self.url)
    }

    fn scopes(&self) -> &[&str] {
        &["openid", "profile", "email"]
    }

    async fn user(&self, tokens: &Tokens<'_>) -> Result<Profile, social::Error> {
        tokens.user_info(format!("{}/oauth/userinfo", self.url)).await
    }
}
```

`tokens.user_info` 会从 OpenID Connect 用户信息端点获取资料，GitLab、Okta、Keycloak 和 Auth0 均提供该端点。它会将 `sub` 映射到 `id`，将 `preferred_username` 映射到 `nickname`，将 `picture` 映射到 `avatar`，并将 `name`、`email` 和 `email_verified` 映射到同名字段，同时将所有声明保留在 `raw` 中，以便你读取诸如 GitLab 的 `groups` 等额外信息。请在 `scopes` 中包含 `openid` 作用域，以便提供商返回这些标准声明。

在其他服务配置旁边为服务器地址单独添加一个[配置节](/rust/docs/0.x/configuration#your-own-config-sections)，以便每个环境都能在 `.env` 中进行设置：

```rust
// src/config/services.rs
use laravel::config::Section;

#[derive(Debug, Clone, Section)]
pub struct GitLabConfig {
    #[env("GITLAB_URL", default = "https://gitlab.com")]
    pub url: String,
}
```

然后在 `src/app.rs` 中以对应名称注册该驱动。你传递给 `social().extend` 的闭包会接收应用程序的配置，因此它可以读取该配置节：

```rust
// src/app.rs
use crate::config::services::GitLabConfig;
use crate::social::GitLab;

pub fn configure() -> ApplicationBuilder {
    Application::configure()
        .with_services(|app| {
            app.social().extend("gitlab", |config| GitLab {
                url: config.section::<GitLabConfig>().url.clone(),
            });
        })
        // ...
}
```

Laravel 会从以提供商命名的环境变量中读取该提供商的客户端 ID 和密钥（将 `-` 替换为 `_`，因此 `gitlab-work` 会读取 `GITLAB_WORK_CLIENT_ID`）：

```ini
GITLAB_URL=https://gitlab.example.com
GITLAB_CLIENT_ID=
GITLAB_CLIENT_SECRET=
```

在同时设置这两个凭据之前，该提供商的路由将返回 `404`，并记录一条指出缺失变量名称的警告日志。要为单次登录请求额外的作用域，请将它们传递给 [`scopes`](#access-scopes-and-optional-parameters)。

使用 `google`、`github` 或 `microsoft` 名称注册提供商将会替换 Laravel 的内置驱动。如果你在[扩展包](/rust/docs/0.x/packages)中提供某个提供商，请改为在服务提供者的 `register` 方法中调用 `app.social().extend(..)`。应用程序的注册在扩展包之后运行，因此应用程序始终可以通过以相同名称注册自己的提供商来覆盖扩展包中的提供商。

> [!WARNING]
> `verified_email` 会信任提供商的 `email_verified` 声明。在由其他人管理的提供商（例如客户的 Okta 组织）上，由该管理员决定哪些邮箱地址被视为已验证。仅通过你信任其管理员的提供商按邮箱地址[关联现有账户](#linking-existing-accounts)。

<a id="reading-profiles-from-the-providers-api" name="reading-profiles-from-the-providers-api"></a>
### 从提供商的 API 读取资料

某些提供商返回其自定义的 JSON 格式，而不是 OpenID Connect 的标准声明。例如，Discord 将用户名存储在 `username` 中，并在 `verified` 中报告邮箱验证状态。对于像 Discord 这样的提供商，请在 `user` 中使用 [HTTP 客户端](/rust/docs/0.x/http-client)获取用户资料，并将字段映射到 `social::Profile`：

```rust
// src/social.rs
use laravel::auth::social::{self, Driver, Email, Profile, Tokens};
use laravel::http::client;
use serde_json::Value;

pub struct Discord;

impl Driver for Discord {
    fn authorize_url(&self) -> String {
        "https://discord.com/oauth2/authorize".to_owned()
    }

    fn token_url(&self) -> String {
        "https://discord.com/api/oauth2/token".to_owned()
    }

    fn scopes(&self) -> &[&str] {
        &["identify", "email"]
    }

    async fn user(&self, tokens: &Tokens<'_>) -> Result<Profile, social::Error> {
        let user: Value = client::get("https://discord.com/api/users/@me")
            .token(tokens.access_token())
            .ensure_successful()
            .await
            .and_then(|response| response.json())
            .map_err(|error| social::Error::Provider(error.to_string()))?;

        Ok(Profile {
            id: user["id"].as_str().unwrap_or_default().to_owned(),
            name: user["global_name"].as_str().map(str::to_owned),
            nickname: user["username"].as_str().map(str::to_owned),
            email: user["email"].as_str().map(|address| Email {
                address: address.to_owned(),
                verified: user["verified"] == true,
            }),
            avatar: None,
            raw: user,
        })
    }
}
```

Laravel 会将提供商名称和访问令牌附加到你的 `Profile` 上，以构建 `social::user` 返回的 `social::User`。如果 `user` 返回错误或空的 `id`，Laravel 会以 `502` 响应使登录失败并报告该错误。仅当提供商明确报告已验证邮箱地址时才设置 `verified: true`，因为[账户关联](#linking-existing-accounts)依赖此字段。

如果提供商像 Google 一样在返回访问令牌的同时还返回了 OpenID Connect ID 令牌，你可以使用 `tokens.id_token()` 解码其声明，而无需调用 API。Laravel 会验证该 ID 令牌是否颁发给你的客户端 ID，而你的 `user` 方法应验证其 `iss`（签发者）声明。

<a id="testing" name="testing"></a>
## 测试

你的测试不应该真正登录 Google。只要你持有 `social::fake()` 返回的句柄，它就会替换所有提供商。在此期间，`social::redirect` 会将用户重定向到一个模拟 URL，而 `social::user` 会直接返回你提供的用户，无需请求提供商或检查会话。

使用 `social::User::fake` 构建该用户，它接受提供商分配给该用户的 ID：

```rust
use laravel::auth::social::{self, Provider};
use laravel::testing::prelude::*;

#[laravel::test]
async fn people_can_sign_up_with_google(app: Application) {
    let social = social::fake().with(
        Provider::GOOGLE,
        social::User::fake("google-123")
            .name("Taylor Otwell")
            .verified_email("taylor@laravel.com"),
    );

    app.get("/auth/google/redirect").await.assert_redirect();

    social.assert_redirected(Provider::GOOGLE);

    let response = app.get("/auth/google/callback").await;

    response.assert_redirect_to("/dashboard");

    app.get("/dashboard").with_cookies_from(&response).await.assert_ok();

    app.assert_database_has(
        "users",
        json!({ "email": "taylor@laravel.com", "provider_id": "google-123" }),
    ).await;
}
```

模拟用户的 `raw` 为 `null`，因此读取它的代码（例如 [`hd` 检查](#restricting-logins-to-your-organization)）将找不到任何声明并拒绝该用户。你可以使用 `raw` 为模拟用户提供提供商通常会发送的声明：

```rust
let _social = social::fake().with(
    Provider::GOOGLE,
    social::User::fake("google-123")
        .verified_email("taylor@example.com")
        .raw(json!({ "hd": "example.com" })),
);
```

要测试携带未验证邮箱地址登录的用户，请使用 `unverified_email` 代替 `verified_email`。要测试取消登录的用户，请使用 `denied`。此测试预期执行[当用户取消时](#when-the-user-cancels)中的回调，将用户送回登录页面：

```rust
let _social = social::fake().denied(Provider::MICROSOFT);

app.get("/auth/microsoft/callback").await.assert_redirect_to("/login");
```

`social::fake()` 也接受[你添加的提供商](#adding-providers)的名称，例如 `.with("gitlab", social::User::fake("1234"))`。
