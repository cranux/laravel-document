# 加密

- [简介](#introduction)
- [配置](#configuration)
    - [轮换加密密钥](#gracefully-rotating-encryption-keys)
- [使用加密器](#using-the-encrypter)
    - [加密值](#encrypting-a-value)
    - [解密值](#decrypting-a-value)
    - [加密其他类型](#encrypting-other-types)
- [加密模型列](#encrypting-model-columns)
    - [列表与结构体](#encrypted-lists-and-structs)
    - [查询加密列](#querying-encrypted-columns)
    - [使用新密钥重新加密列](#re-encrypting-columns)

<a id="introduction" name="introduction"></a>
## 简介

有时你需要存储一些稍后需要读取的机密信息，例如用户在其他服务上的 API 令牌。[哈希](/rust/docs/0.x/hashing)无法满足这一需求，因为你无法从中还原出原始值。`laravel::crypt` 模块使用 AES-256 加密数据，并使用消息认证码（MAC）对每个加密值进行签名，因此任何被篡改的值都无法通过解密。

Laravel 也会使用该加密器来加密你的 [Cookie](/rust/docs/0.x/cookies)（包括会话 Cookie），因此即使你从未亲自调用过该模块，你的应用也依赖于它。

<a id="configuration" name="configuration"></a>
## 配置

加密器使用 `.env` 文件中 `APP_KEY` 变量的密钥。Laravel CLI 会在你[创建应用](/rust/docs/0.x/installation#creating-your-application)时自动设置它。如果你还没有 `.env` 文件（例如将应用克隆到另一台机器后），请运行 `key:generate` 命令。它会基于 `.env.example` 创建 `.env` 并写入一个安全的随机密钥：

```shell
laravel key:generate
```

请务必妥善保管该密钥。任何获取该密钥的人都可以读取你的加密值、伪造你的 Cookie，并生成受你应用信任的[签名 URL](/rust/docs/0.x/urls#signed-urls)。

默认情况下，Laravel 使用 `AES-256-CBC` 进行加密。你可以通过 `APP_CIPHER` 选择 `AES-128-CBC`、`AES-128-GCM` 或 `AES-256-GCM`。请在生成 `APP_KEY` 之前配置加密算法，因为 AES-128 算法需要更短的密钥。之后更改加密算法会导致已有密文无法读取，即使在 `APP_PREVIOUS_KEYS` 中列出了旧密钥也是如此。

<a id="gracefully-rotating-encryption-keys" name="gracefully-rotating-encryption-keys"></a>
### 轮换加密密钥

如果你更改应用的密钥，所有加密 Cookie（包括会话 Cookie）都将无法读取，从而导致所有用户退出登录。使用旧密钥加密的其他数据也将无法解密。

为避免这种情况，请将旧密钥按其在 `APP_KEY` 中设置时的原样，以逗号分隔列在 `APP_PREVIOUS_KEYS` 中：

```ini
APP_KEY="base64:J63qRTDLub5NuZvP+kb8YIorGS6qFYHKVo6u7179stY="
APP_PREVIOUS_KEYS="base64:2nLsGFGzyoae2ax3EF2Lyq/hH6QghBGLIq5uL+Gp8/w="
```

Laravel 始终使用当前密钥进行加密。解密时，它会先尝试当前密钥，再依次尝试每个旧密钥，这样你的用户就能保持登录状态，之前发送的签名 URL 和密码重置链接也能继续正常使用。

要轮换密钥，请先将当前的 `APP_KEY` 复制到 `APP_PREVIOUS_KEYS` 中，然后生成新密钥。`key:generate` 默认不会替换已设置的密钥，因此需要传入 `--force`：

```shell
laravel key:generate --force
```

现有的数据库记录在重新写入前仍使用旧密钥保持加密状态，因此在迁移这些行之前，请将旧密钥保留在 `APP_PREVIOUS_KEYS` 中。若要了解具体方法，请参阅[使用新密钥重新加密列](#re-encrypting-columns)。

<a id="using-the-encrypter" name="using-the-encrypter"></a>
## 使用加密器

`laravel::crypt` 模块提供了用于直接加密和解密字符串及可序列化值的函数。如果你希望 Laravel 自动处理模型字段的加密和解密，请参阅[加密模型列](#encrypting-model-columns)。

<a id="encrypting-a-value" name="encrypting-a-value"></a>
### 加密值

你可以使用 `encrypt_string` 加密字符串。假设你的 `users` 表有一个可空的 `github_token` 列（对应 `String` 字段），且设置页面允许用户粘贴 GitHub 令牌。下面这个处理器会在存储之前对 GitHub 令牌进行加密：

```rust
use laravel::crypt;
use laravel::model::update;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct GitHubToken {
    #[validate(required)]
    token: String,
}

pub async fn store(
    Authenticated(mut user): Authenticated<User>,
    Valid(form): Valid<GitHubToken>,
) -> laravel::Result<Redirect> {
    let github_token = crypt::encrypt_string(&form.token)?;

    update!(user { github_token: Some(github_token) }).await?;

    Ok(Redirect::to("/settings"))
}
```

<a id="decrypting-a-value" name="decrypting-a-value"></a>
### 解密值

你可以使用 `decrypt_string` 解密值。当值无法解密时（例如被他人篡改，或使用你已不再拥有的密钥加密），它会返回一个错误。下面这个处理器会解密上述处理器存储的令牌，以同步用户的代码仓库：

```rust
use laravel::crypt;
use laravel::prelude::*;

pub async fn sync(user: Authenticated<User>) -> laravel::Result<Redirect> {
    let Some(encrypted) = &user.github_token else {
        return Ok(Redirect::to("/settings"));
    };

    let Ok(token) = crypt::decrypt_string(encrypted) else {
        return Ok(
            Redirect::to("/settings")
                .with("status", "Please connect your GitHub account again."),
        );
    };

    // Call GitHub with the token...

    Ok(Redirect::to("/repositories"))
}
```

如果你不需要自行处理解密失败的情况，可以使用 `crypt::decrypt_string(encrypted)?` 直接返回错误，此时请求将收到一个服务器错误响应。

<a id="encrypting-other-types" name="encrypting-other-types"></a>
### 加密其他类型

若要加密非字符串类型的值（例如结构体），请使用 `encrypt`。它会将任何实现了 `Serialize` 的值作为 JSON 进行加密，而 `decrypt` 则会将其还原为你的类型。下面这个[社交登录](/rust/docs/0.x/social-login)回调将 GitHub 颁发的令牌存储到可空的 `github_token` 列中：

```rust
use laravel::auth::social::{self, Provider};
use laravel::crypt;
use laravel::model::update;
use laravel::prelude::*;

pub async fn github_callback(
    Authenticated(mut user): Authenticated<User>,
) -> laravel::Result<Redirect> {
    let token = social::user(Provider::GITHUB).await?.token;

    let github_token = crypt::encrypt(token)?;

    update!(user { github_token: Some(github_token) }).await?;

    Ok(Redirect::to("/repositories"))
}
```

读取该列时，请指定 `decrypt` 应返回的类型：

```rust
if let Some(encrypted) = &user.github_token {
    let token: social::Token = crypt::decrypt(encrypted)?;

    // Call GitHub with token.access...
}
```

<a id="encrypting-model-columns" name="encrypting-model-columns"></a>
## 加密模型列

当需要在模型上存储敏感值（例如在设置页面中输入的第三方 API 令牌）时，请将字段声明为 `Encrypted<String>`。Laravel 会在创建和更新时自动加密该值，并在加载模型时自动解密，从而使你的应用代码始终处理明文，而数据库中仅存储密文。

密文比所加密的原始值更长，且长度不固定，因此在数据库迁移中应将该列定义为 `text` 类型，例如 `table.text("github_token").nullable()`。然后在模型上声明该字段：

```rust
// src/models/user.rs
use laravel::crypt::Encrypted;
use laravel::model::model;

#[model]
pub struct User {
    pub id: i64,
    pub name: String,
    #[serde(skip)]
    pub github_token: Option<Encrypted<String>>,
}
```

与[密码哈希](/rust/docs/0.x/hashing)一样，加密值默认不会出现在序列化后的响应中。`Encrypted<T>` 会将其 `Debug` 输出脱敏为 `Encrypted([redacted])`，且未实现 `Serialize`，因此除非为该字段标记 `#[serde(skip)]`，否则模型将无法编译。当响应明确需要明文值时，请手动传递。

创建或更新操作直接接收明文值。例如，下面这个处理器会存储从设置表单提交的 API 令牌：

```rust
use laravel::model::update;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct GitHubToken {
    #[validate(required)]
    token: String,
}

pub async fn store(
    Authenticated(mut user): Authenticated<User>,
    Valid(form): Valid<GitHubToken>,
) -> laravel::Result<Redirect> {
    update!(user { github_token: &form.token }).await?;

    Ok(Redirect::to("/settings"))
}
```

加载后的模型会持有解密后的值。`Encrypted<String>` 可解引用为 `String`（及 `&str`）并实现了 `AsRef<str>`，因此你可以直接将其传递给期望 `&str` 或 `impl AsRef<str>` 的函数：

```rust
use laravel::http::client;
use laravel::prelude::*;

pub async fn sync(user: Authenticated<User>) -> laravel::Result<Redirect> {
    let Some(token) = &user.github_token else {
        return Ok(Redirect::to("/settings"));
    };

    let response = client::get("https://api.github.com/user/repos")
        .token(token)
        .await?;

    // ...

    Ok(Redirect::to("/repositories"))
}
```

加载模型时，会先使用当前密钥解密，再依次尝试 `APP_PREVIOUS_KEYS` 中的每个密钥。当没有任何密钥能够解密该值（例如该值是使用你已不再拥有的密钥加密的）时，查询将失败并返回一个指明对应列名的错误。

<a id="encrypted-lists-and-structs" name="encrypted-lists-and-structs"></a>
### 列表与结构体

若要加密列表或映射，请将字段声明为 `Encrypted<Vec<T>>`、`Encrypted<HashMap<K, V>>` 或 `Encrypted<serde_json::Value>`，Laravel 会对其 JSON 进行加密。下面这个字段用于保存用户的双因素恢复代码：

```rust
use laravel::crypt::Encrypted;

#[serde(skip)]
pub recovery_codes: Option<Encrypted<Vec<String>>>,
```

创建或更新操作接收明文列表，例如 `update!(user { recovery_codes: codes })`，加载后的字段可解引用为该列表，因此 `user.recovery_codes.as_ref().map(|codes| codes.len())` 可以统计恢复代码的数量。

若要加密自定义结构体，请像处理 JSON 列一样为其派生 [`db::Json`](/rust/docs/0.x/database#json-collections-and-identifiers)。下面的示例中，项目存储了每次部署后调用的 Webhook 的 URL 和签名密钥：

```rust
use laravel::crypt::Encrypted;
use laravel::db;
use laravel::model::{model, update};
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Serialize, Deserialize, db::Json)]
pub struct DeployHook {
    pub url: String,
    pub secret: String,
}

#[model]
pub struct Project {
    pub id: i64,
    #[serde(skip)]
    pub deploy_hook: Option<Encrypted<DeployHook>>,
}

let hook = DeployHook { url, secret };

update!(project { deploy_hook: hook }).await?;
```

[社交登录](/rust/docs/0.x/social-login)的 `Token` 类型也可用于 `Encrypted<Token>` 中以存储 OAuth 令牌。`Encrypted<String>` 会直接加密原始字符串，而其他类型则会先被序列化为 JSON。

<a id="querying-encrypted-columns" name="querying-encrypted-columns"></a>
### 查询加密列

由于对同一值进行两次加密会产生不同的密文，数据库无法直接按加密值进行过滤。因此，像 `User::github_token` 这样的强类型列不会暴露值比较方法（`User::github_token.eq(token)` 将无法编译），不过 `is_null()` 仍可用于 `Option` 列。当你需要通过 API 密钥等机密信息查找记录时，请在旁边的单独索引列中存储其单向[哈希](/rust/docs/0.x/hashing)，并改为查询该列。

<a id="re-encrypting-columns" name="re-encrypting-columns"></a>
### 使用新密钥重新加密列

在[轮换加密密钥](#gracefully-rotating-encryption-keys)后，现有的数据库行在重新写入之前仍使用旧密钥保持加密。在更新操作中为该列重新赋值会使用当前密钥重新加密它，而保持不变则会跳过写入。在从 `APP_PREVIOUS_KEYS` 中移除旧密钥之前，请检查 `uses_previous_key()` 以找出仍需要重新加密的行：

```rust
use laravel::console::{Console, command};
use laravel::model::update;
use laravel::stream::TryStreamExt;

use crate::models::User;

/// Encrypt every user's GitHub token with the current key.
#[command("users:reencrypt-tokens")]
pub async fn reencrypt_tokens(console: &mut Console) -> laravel::Result<()> {
    let mut users = User::query().filter(!User::github_token.is_null()).lazy_by_id(100);

    while let Some(mut user) = users.try_next().await? {
        let Some(token) = user.github_token.clone() else {
            continue;
        };

        if token.uses_previous_key() {
            update!(user { github_token: token.into_inner() }).await?;
        }
    }

    console.success("Tokens re-encrypted.");

    Ok(())
}
```
