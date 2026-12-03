# 会话

- [简介](#introduction)
    - [配置](#configuration)
    - [数据库会话表](#the-database-session-table)
    - [Redis 会话](#redis-sessions)
- [与会话交互](#interacting-with-the-session)
    - [获取数据](#retrieving-data)
    - [存储数据](#storing-data)
    - [闪存数据](#flash-data)
    - [删除数据](#deleting-data)
    - [重新生成会话 ID](#regenerating-the-session-id)
- [自定义会话存储](#session-stores-of-your-own)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

由于 HTTP 是无状态的，会话（Session）提供了一种跨多个请求存储用户信息的方式。例如，会话可以记录当前登录的用户、保存用户选择的颜色主题，或在重定向期间传递状态消息。

Laravel 的 `StartSession` 中间件会在每个请求开始时加载会话，并在发送响应时保存会话。由于 `web` [中间件组](/rust/docs/0.x/middleware#middleware-groups)包含 `StartSession`，`src/routes/web.rs` 中的每个路由都会自动访问会话。`src/routes/api.rs` 中的路由是无状态的，不会启动会话。

<a id="configuration" name="configuration"></a>
### 配置

`SESSION_DRIVER` 环境变量用于配置 Laravel 存储会话数据的位置。新应用默认使用 `database` 驱动，这对大多数应用来说是正确的选择，因为每台服务器都可以共享相同的会话，并且会话在部署后依然保留。

Laravel 内置了多种会话驱动：

- `database` 将会话存储在数据库中的一张[数据表](#the-database-session-table)中。
- `redis` 将会话存储在 [Redis / Valkey](#redis-sessions) 中。
- `file` 将会话存储在磁盘上的 `storage/framework/sessions` 目录中。
- `cookie` 将会话存储在加密的 Cookie 中，不需要服务端存储。当未设置 `SESSION_DRIVER` 时，这是默认选项。
- `memory` 将会话存储在内存中，并在服务器重启时清除，非常适合用于测试。

会话在无操作 `SESSION_LIFETIME` 分钟后过期（默认为 120 分钟）。`cookie` 驱动始终会加密会话数据。若要同时加密其他驱动存储的会话数据，请设置 `SESSION_ENCRYPT=true`：

```ini
SESSION_DRIVER=database
SESSION_LIFETIME=120
SESSION_ENCRYPT=false
```

你可以使用以下环境变量来自定义会话 Cookie 本身，不过默认值对大多数应用来说已经足够适用：

| 环境变量 | 设置项 | 默认值 |
| --- | --- | --- |
| `SESSION_COOKIE` | Cookie 的名称 | 应用名称，例如 `my_app_session` |
| `SESSION_DOMAIN` | Cookie 的 `Domain` | 无 |
| `SESSION_SECURE_COOKIE` | 是否仅通过 HTTPS 发送 Cookie | 当 `APP_URL` 为 `https` 时启用 |
| `SESSION_SAME_SITE` | Cookie 的 `SameSite` 属性 | `lax` |
| `SESSION_EXPIRE_ON_CLOSE` | 浏览器关闭时是否结束会话 | `false` |

只要会话体积保持较小，`cookie` 驱动就能很好地工作。浏览器会忽略超过 4 KB 的 Cookie，并且该限制还包含表单提交失败后闪存的所有旧输入和验证错误，因此单个长文本字段就可能使 Cookie 溢出。在调试模式和测试中，超出 Cookie 大小限制的会话会导致请求失败。如果你遇到了此限制，请减少会话中存储的数据，或切换到 `database` 或 `redis` 驱动。

<a id="the-database-session-table" name="the-database-session-table"></a>
### 数据库会话表

`database` 驱动将会话存储在 `sessions` 表中。新应用在其初始数据库迁移中已连同 `users` 表一起包含了该表。如果你的应用还没有此表，可以添加一个仅包含 `session::table!` 宏的[数据库迁移](/rust/docs/0.x/migrations)来创建该表：

```rust
// database/migrations/2026_01_01_000000_create_sessions_table.rs
laravel::session::table!();
```

如果你想修改该表结构（例如由于用户使用 UUID 作为主键，需要在 `user_id` 中存储 UUID），可以将该宏替换为其对应的迁移代码并进行编辑。对于 UUID，可使用 `table.uuid("user_id")` 定义 `user_id`：

```rust
// database/migrations/2026_01_01_000000_create_sessions_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("sessions", |table| {
            table.string("id").primary();
            table.big_integer("user_id").nullable().index();
            table.string("ip_address").length(45).nullable();
            table.text("user_agent").nullable();
            table.long_text("payload");
            table.timestamp("last_activity").index();
        })
        .await
}
```

每一行都会记录该会话最近一次请求中已登录用户的 ID、IP 地址和 User-Agent，从而使你能够向用户展示活跃设备列表。

默认情况下，`database` 驱动使用你的默认[数据库连接](/rust/docs/0.x/database#configuration)和名为 `sessions` 的表。若要使用不同的连接或表名，请设置 `SESSION_CONNECTION` 或 `SESSION_TABLE`。

你无需安排清理任务，因为 Laravel 会使用[抽奖机制（lottery）](/rust/docs/0.x/lottery)在每 100 次请求中的 2 次自动删除过期行。若要自定义清理概率，请在 `src/config/session.rs` 中设置 `lottery` 字段：

```rust
// src/config/session.rs
use laravel::config::session::Session;
use laravel::config::{self, Env};
use laravel::lottery::Lottery;

#[config::section]
fn session(env: &Env) -> Session {
    Session {
        lottery: Lottery::odds(1, 50),
        ..Session::from_env(env)
    }
}
```

<a id="redis-sessions" name="redis-sessions"></a>
### Redis 会话

若要将会话存储在 Redis 中，请在 `Cargo.toml` 中为 `laravel-rust` 添加 Laravel 的 `redis` Cargo 特性：

```toml
[dependencies]
laravel-rust = { version = "0.1", features = ["database-postgres", "redis"] }
```

然后在你的 `.env` 文件中选择 `redis` 驱动：

```ini
SESSION_DRIVER=redis
```

该驱动会使用你的默认 [Redis 连接](/rust/docs/0.x/redis#configuration)，或由 `SESSION_CONNECTION` 指定的连接。Redis 会自动使空闲会话过期，并且默认情况下会话使用与缓存分开的 Redis 数据库，因此清除缓存不会导致用户退出登录。

<a id="interacting-with-the-session" name="interacting-with-the-session"></a>
## 与会话交互

若要在处理器中读写会话数据，请接收一个 `Session` 参数。`Session` 已包含在 [Prelude](/rust/docs/0.x/prelude) 中：

```rust
use laravel::prelude::*;

pub async fn show(session: Session) -> String {
    let theme: Option<String> = session.get("theme");

    format!("You're using the {} theme", theme.as_deref().unwrap_or("light"))
}
```

路由中间件同样可以接收 `Session` 参数。在未运行 `StartSession` 的路由（例如 `api` 路由）上接收 `Session` 会导致请求以服务器错误失败。如果你的处理器已经接收了 `Request` 参数，或者运行在可能没有会话的路由上，请改用 `request.session()`，它会返回一个 `laravel::Result<&Session>`。

> [!NOTE]
> Laravel 会在处理器返回之后、发送响应体之前保存会话。如果你返回的是[流式响应](/rust/docs/0.x/responses#streamed-responses)，请在返回流之前在处理器中完成所有会话修改。

<a id="retrieving-data" name="retrieving-data"></a>
### 获取数据

`get` 方法用于从会话中获取一项数据，并将其反序列化为你指定的类型。如果键不存在，或存储的值与请求的类型不匹配，则返回 `None`。你可以使用“点”语法来读取嵌套值：

```rust
let theme: Option<String> = session.get("settings.theme");

let locale: String = session.get("settings.locale").unwrap_or_else(|| "en".to_owned());
```

若要检查某项是否存在且不为 `null`，请使用 `has`。若要检查键是否存在（即使其值为 `null`），请使用 `exists`：

```rust
if session.has("settings") {
    // ...
}

if session.exists("settings") {
    // ...
}
```

若要一步获取某项并将其从会话中移除，请使用 `pull`。若要将整个会话中的所有数据作为 JSON 映射获取，请使用 `all`：

```rust
let coupon: Option<String> = session.pull("coupon");

let data = session.all();
```

<a id="storing-data" name="storing-data"></a>
### 存储数据

若要在会话中存储一项数据，请使用键以及任何实现了 `Serialize` 的值调用 `put`：

```rust
session.put("theme", "dark");
```

你也可以使用“点”语法来存储嵌套值。Laravel 会自动创建嵌套的 JSON 对象，因此之后你可以通过 `session.get("settings")` 将其读取回结构体（或 `serde_json::Value`）：

```rust
#[derive(Deserialize)]
pub struct Settings {
    pub theme: String,
    pub locale: String,
}

session.put("settings.theme", "dark");
session.put("settings.locale", "fr");

let settings: Option<Settings> = session.get("settings");
```

<a id="flash-data" name="flash-data"></a>
### 闪存数据

有时你可能只想在会话中为下一次请求存储某项数据，例如表单提交后的确认横幅。`flash` 方法会为当前请求和下一次请求存储一个值，之后 Laravel 会将其删除：

```rust
use laravel::prelude::*;

pub async fn store(session: Session) -> laravel::Result<Redirect> {
    // Create the post...

    session.flash("status", "Post published!");

    Ok(Redirect::to("/posts"))
}
```

在下一次请求中，可以使用 `session.get("status")` 读取闪存的值。你也可以在重定向时直接通过 [`with`](/rust/docs/0.x/responses#redirecting-with-flashed-session-data) 闪存数据：

```rust
Ok(Redirect::to("/posts").with("status", "Post published!"))
```

如果你需要将闪存数据额外保留一个请求，可以调用 `reflash` 保留所有闪存项，或者调用 `keep` 仅保留指定的键：

```rust
session.reflash();
session.keep(["status", "error"]);
```

若要仅为当前请求闪存某项数据，请使用 `now`：

```rust
session.now("status", "Post published!");
```

<a id="deleting-data" name="deleting-data"></a>
### 删除数据

若要从会话中移除单个数据项，请调用 `forget`。若要一次性清除会话中的所有数据，请调用 `flush`。调用 `flush` 会保留会话的 [CSRF 令牌](/rust/docs/0.x/csrf)，因此用户已经打开的表单仍然可以提交：

```rust
session.forget("coupon");

session.flush();
```

<a id="regenerating-the-session-id" name="regenerating-the-session-id"></a>
### 重新生成会话 ID

重新生成会话 ID 可以防止攻击者在用户登录前向其浏览器植入已知的会话 ID，从而利用会话固定攻击。Laravel 的[身份认证](/rust/docs/0.x/authentication)会在用户登录时自动重新生成会话 ID，但如果你构建了自定义登录流程，请调用 `regenerate`。你现有的会话数据将会保留在新的 ID 下：

```rust
session.regenerate()?;
```

当用户退出登录时，可调用 `invalidate` 一步清除所有会话数据并生成新的会话 ID。如果你使用的是 Laravel 内置的身份认证，[`auth.logout()`](/rust/docs/0.x/authentication#logging-out) 已经为你调用了 `invalidate`：

```rust
session.invalidate()?;
```

`regenerate` 和 `invalidate` 还会同时生成新的 CSRF 令牌。对于 `database` 或 `redis` 等服务端驱动，旧的会话 ID 会立即失效。由于 `cookie` 驱动不在服务端存储任何状态，旧会话 Cookie 的副本在其过期前仍然有效，因此当退出登录必须在所有位置吊销会话时，请使用服务端驱动。

<a id="session-stores-of-your-own" name="session-stores-of-your-own"></a>
## 自定义会话存储

如果你需要将会话存储在 Laravel 内置驱动未涵盖的后端中（例如 Memcached），请实现 `SessionStore` Trait：

```rust
use std::time::Duration;

use laravel::session::{Identity, SessionStore, Write};

pub struct MemcachedStore {
    // Your Memcached client...
}

impl SessionStore for MemcachedStore {
    async fn read(&self, id: &str, lifetime: Duration) -> laravel::Result<Option<String>> {
        // Return the payload stored under the ID...
        todo!()
    }

    async fn write(
        &self,
        id: &str,
        payload: String,
        lifetime: Duration,
        identity: &Identity,
        write: Write,
    ) -> laravel::Result<()> {
        // Store the payload under the ID, and expire it after the lifetime...
        todo!()
    }

    async fn destroy(&self, id: &str) -> laravel::Result<()> {
        // Delete the payload stored under the ID...
        todo!()
    }
}
```

Laravel 会为你完成会话的序列化和加密，因此你的存储只需要保存每个载荷并原样返回即可：

- `read` 返回存储在该 ID 下的载荷；如果会话不存在或会话空闲时间已超过 `lifetime`，则返回 `None`。
- `write` 用于存储载荷。当 `write` 为 `Write::Existing` 时，仅在会话仍然存在时才更新记录，以确保在请求运行期间因退出登录而被销毁的会话保持销毁状态。对于需要记录用户信息的存储，`identity` 保存了用户的 ID、IP 地址和 User-Agent。
- `destroy` 用于删除会话，例如在会话 ID 被重新生成或失效之后。

另外两个方法是可选的。当你的后端不会自动使键过期时，可以实现 `collect_garbage` 来删除过期会话；如果你的存储支持按用户 ID 查找会话，可以实现 `destroy_others` 以在用户更改密码时删除其其他会话。

实现该存储后，在 `src/app.rs` 中将其注册为驱动，并通过 `SESSION_DRIVER=memcached` 选中它：

```rust
use laravel::prelude::*;

Application::configure()
    .with_services(|app| {
        app.sessions().extend("memcached", |_app| async { Ok(MemcachedStore {}) });
    })
```

该工厂函数会接收[服务容器](/rust/docs/0.x/container)，因此它可以解析诸如注册为单例的客户端之类的服务。扩展包可以在其[服务提供者](/rust/docs/0.x/packages#service-providers)的 `register` 方法中调用 `app.sessions().extend(...)` 来注册自定义驱动。
<a id="testing" name="testing"></a>
## 测试

测试默认使用 `memory` 会话驱动。要为请求预置会话数据，请调用 `with_session`。要断言请求在会话中留下的内容（包括闪存数据），请使用 `assert_session_has` 和 `assert_session_missing`：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn placing_an_order_uses_the_coupon(app: Application) {
    app.post("/orders")
        .with_session(json!({ "coupon": "WELCOME10" }))
        .await
        .assert_session_has("status", "Order placed!")
        .assert_session_missing("coupon");
}
```

如果只想验证会话中是否存在某个键，而不断言其确切值，请使用 `assert_session_present`。要了解更多关于使用自定义断言检查会话值或在多个请求之间保留会话的内容，请参阅测试指南中的 [Cookie 与会话](/rust/docs/0.x/testing#cookies-and-sessions) 一节。
