# 哈希

- [简介](#introduction)
- [配置](#configuration)
- [基本用法](#basic-usage)
    - [对密码进行哈希](#hashing-passwords)
    - [存储哈希值](#storing-hashes)
    - [验证密码是否与哈希值匹配](#verifying-that-a-password-matches-a-hash)
    - [判断密码是否需要重新哈希](#determining-if-a-password-needs-to-be-rehashed)

<a id="introduction" name="introduction"></a>
## 简介

`laravel::hash` 模块使用 bcrypt 对用户密码进行哈希处理。bcrypt 非常适合用于密码哈希，因为你可以调节生成哈希的耗时，并在硬件性能提升时相应调高该值。对密码进行哈希时，越慢越安全：每次猜测耗费的时间越长，攻击者破解被盗哈希所需的时间就越久。

在大多数应用中，你无需直接调用该模块。[用户认证](/rust/docs/0.x/authentication)会自动验证并更新密码哈希，而 [`create!` 和 `update!`](/rust/docs/0.x/models#creating-models) 也会自动对赋值给 `PasswordHash` 列的明文密码进行哈希处理。当你需要在模型写入操作之外生成哈希时，可以直接调用 `hash::make`。

<a id="configuration" name="configuration"></a>
## 配置

默认情况下，Laravel 使用成本因子为 `12` 的 bcrypt 对密码进行哈希。你可以通过 `BCRYPT_ROUNDS` 调整工作因子，每增加 1 都会使哈希耗时翻倍：

```ini
BCRYPT_ROUNDS=12
```

使用 [`for_testing`](/rust/docs/0.x/testing#configuring-your-tests) 的测试会自动采用更少的轮数进行哈希，以保持测试快速执行。

<a id="basic-usage" name="basic-usage"></a>
## 基本用法

<a id="hashing-passwords" name="hashing-passwords"></a>
### 对密码进行哈希

你可以调用 `make` 对密码进行哈希。它会返回一个 [`PasswordHash`](#storing-hashes)，用于存储到你的用户表中。下面这个注册处理器会对表单中的密码进行哈希并创建用户：

```rust
use laravel::hash::{self, Password};
use laravel::model::create;
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct SignUp {
    #[validate(required, max_length(255))]
    name: String,
    #[validate(required, email)]
    email: String,
    #[validate(required, password, confirmed)]
    password: Password,
}

pub async fn sign_up(Valid(form): Valid<SignUp>) -> laravel::Result<Redirect> {
    let password = hash::make(&form.password).await?;

    create!(User { name: &form.name, email: &form.email, password }).await?;

    Ok(Redirect::to("/login"))
}
```

由于在向 `PasswordHash` 列赋值时，`create!` 和 `update!` 会自动对明文密码进行哈希，上面的处理器也可以跳过 `hash::make`，直接传入 `password: &form.password`。当你在模型操作之外需要哈希值时，请自行调用 `hash::make`。

<a id="password-fields" name="password-fields"></a>
#### 密码字段

在表单中，请将密码字段声明为 `Password` 而非 `String`。它的调试输出为 `Password([redacted])`，从而避免明文密码被写入日志。

`Password` 还会强制执行 bcrypt 的长度限制。bcrypt 仅使用密码的前 72 个字节，因此 `make` 会以 `422` 错误拒绝更长的输入。而 `Password` 字段则会在验证阶段失败，并将错误信息附加到该字段上以便向用户展示。

<a id="storing-hashes" name="storing-hashes"></a>
### 存储哈希值

请将哈希值存储在 `PasswordHash` 字段中。[数据库查询](/rust/docs/0.x/database)会将其作为文本绑定并读取，且它的调试输出为 `PasswordHash([redacted])`：

```rust
use laravel::hash::PasswordHash;
use laravel::model::model;

#[model]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    #[serde(skip)]
    pub password: PasswordHash,
}
```

`PasswordHash` 未实现 `Serialize`，因此 JSON 响应不会意外包含该哈希值。派生了 `Serialize` 的结构体必须使用 `#[serde(skip)]` 标记该字段，否则无法通过编译。

<a id="verifying-that-a-password-matches-a-hash" name="verifying-that-a-password-matches-a-hash"></a>
### 验证密码是否与哈希值匹配

`hash::check` 函数用于验证给定的明文密码是否与存储的 bcrypt 哈希值匹配；如果密码不匹配或哈希格式无效，则返回 `false`：

```rust
use laravel::hash;

if hash::check(&form.password, &user.password).await {
    // The passwords match...
}
```

要登录用户，请改用 [`Auth::attempt`](/rust/docs/0.x/authentication#attempting-a-login)。它会为你校验密码，并且无论账号是否存在，失败时的耗时都保持一致。

<a id="determining-if-a-password-needs-to-be-rehashed" name="determining-if-a-password-needs-to-be-rehashed"></a>
### 判断密码是否需要重新哈希

当存储的哈希值所使用的成本因子与当前配置不同时，`needs_rehash` 会返回 `true`。请在 `check` 验证成功后、仍持有明文密码时立即重新计算哈希：

```rust
use laravel::hash;

if hash::check(&form.password, &user.password).await {
    if hash::needs_rehash(&user.password) {
        let password = hash::make(&form.password).await?;
        // Store the new hash...
    }

    // Log the user in...
}
```

`Auth::attempt` 会自动为你完成这一操作，因此当你调高 `BCRYPT_ROUNDS` 后，每位用户的哈希值都会在下次登录时自动升级。生成新的哈希值还会使该用户在[其他设备](/rust/docs/0.x/authentication#changing-a-password)上退出登录，因此调高轮数会导致每位用户在其他设备上退出登录一次。
