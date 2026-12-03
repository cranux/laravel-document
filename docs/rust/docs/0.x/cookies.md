# Cookie

- [简介](#introduction)
- [读取 Cookie](#reading-cookies)
- [发送 Cookie](#sending-cookies)
    - [Cookie 属性](#cookie-attributes)
    - [删除 Cookie](#deleting-cookies)
- [Cookie 与加密](#cookies-and-encryption)
    - [从加密中排除 Cookie](#excluding-cookies-from-encryption)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Cookie 允许你的应用在访客的浏览器中存储少量数据，并在后续请求中将其读回，例如访客偏好的颜色主题，或他们是否已关闭产品导览。你可以从 `Request` 中读取传入的 Cookie，并将传出的 Cookie 附加到处理器返回的响应中。

`web` 中间件组中的路由会自动对 Cookie 进行加密和签名，使访客无法读取或篡改它们。`web` 组之外的路由（例如 `src/routes/api.rs` 中的路由）则会以未加密的形式发送 Cookie。对于应该保留在服务器上的数据，请改用 [Session](/rust/docs/0.x/session)。

<a id="reading-cookies" name="reading-cookies"></a>
## 读取 Cookie

要从传入请求中获取 Cookie，请在 `Request` 上调用 `cookie`。它会返回 `Option<String>`，如果浏览器未发送该 Cookie，则返回 `None`：

```rust
use laravel::prelude::*;

pub async fn show(request: Request) -> String {
    let theme = request.cookie("theme").unwrap_or_else(|| "light".to_owned());

    format!("Your theme is {theme}")
}
```

在 `web` 中间件组中的路由上，`request.cookie(...)` 会自动返回解密后的值。如果 Cookie 的值被客户端修改并导致解密失败，`cookie` 将返回 `None`。

<a id="sending-cookies" name="sending-cookies"></a>
## 发送 Cookie

要将 Cookie 附加到传出响应，请调用 `with_cookie`。传入 `(name, value)` 元组会创建一个会话作用域的 Cookie，它会一直保留到用户关闭浏览器为止：

```rust
use laravel::prelude::*;

pub async fn update() -> Response {
    Response::new("Saved").with_cookie(("theme", "dark"))
}
```

每种响应类型都支持 `with_cookie`，包括重定向、视图和 `Json`。例如，一个在更新设置后执行重定向的处理器可以直接将 Cookie 附加到 `Redirect` 上：

```rust
pub async fn update() -> Redirect {
    Redirect::to("/settings").with_cookie(("theme", "dark"))
}
```

附加 Cookie 会替换响应上已有的、具有相同名称、路径和域名的 Cookie。[中间件](/rust/docs/0.x/middleware)也可以将 Cookie 附加到 `next.run(request)` 返回的响应上。

<a id="cookie-attributes" name="cookie-attributes"></a>
### Cookie 属性

要为 Cookie 设置有效期或自定义其属性，请构建一个 `Cookie` 实例，而不是传入元组。有效期以[时间跨度（span）](/rust/docs/0.x/time)的形式传入，例如 `30.days()`：

```rust
use laravel::cookie::{Cookie, SameSite};
use laravel::prelude::*;

pub async fn update() -> Response {
    Response::new("Saved")
        .with_cookie(Cookie::new("theme", "dark").max_age(30.days()))
        .with_cookie(Cookie::new("cookie_consent", "accepted").forever())
        .with_cookie(Cookie::new("embed", "1").same_site(SameSite::None).secure(true))
}
```

| 方法 | 属性 | 作用 |
| --- | --- | --- |
| `max_age(span)` | `Max-Age` | 将 Cookie 保留指定的时长。 |
| `expires(time)` | `Expires` | 将 Cookie 保留到指定时间为止，例如 `laravel::now().end_of_day()?`。 |
| `forever()` | `Max-Age` | 将 Cookie 保留 400 天，这是浏览器允许的最长有效期。 |
| `path(path)`, `domain(domain)` | `Path`, `Domain` | 指定浏览器将 Cookie 发送到哪些路径和域名。 |
| `secure(bool)` | `Secure` | 仅通过 HTTPS 发送 Cookie。 |
| `http_only(bool)` | `HttpOnly` | 对 JavaScript 隐藏 Cookie。传入 `false` 可允许脚本读取它。 |
| `same_site(SameSite)` | `SameSite` | 控制浏览器是否在来自其他站点的请求中发送该 Cookie：`Lax`、`Strict` 或 `None`。 |

除非你显式覆盖它们，否则新建的 Cookie 会从你的 [Session 配置](/rust/docs/0.x/session#configuration)继承 `Path`、`Domain`、`Secure` 和 `SameSite` 的默认值，并默认启用 `HttpOnly`。这些默认值对于大多数 Cookie 来说都是安全的，因此通常你只需要设置有效期即可。

<a id="deleting-cookies" name="deleting-cookies"></a>
### 删除 Cookie

要从浏览器中移除 Cookie，请在响应上调用 `without_cookie`。Laravel 会发送一个已过期的 Cookie 来替代它，从而让浏览器将其删除：

```rust
use laravel::prelude::*;

pub async fn dismiss() -> Response {
    Response::new("Dismissed").without_cookie("tour")
}
```

如果 Cookie 最初设置时指定了自定义路径或域名，只有当用于移除的 Cookie 指定了相同的路径和域名时，浏览器才会将其删除。在这种情况下，请传入带有这些属性的 `Cookie`：

```rust
use laravel::cookie::Cookie;

Response::new("Dismissed").without_cookie(Cookie::new("tour", "").path("/admin"))
```

<a id="cookies-and-encryption" name="cookies-and-encryption"></a>
## Cookie 与加密

`EncryptCookies` 中间件会在 `web` [中间件组](/rust/docs/0.x/middleware#middleware-groups)中最先运行，并使用应用的[加密密钥](/rust/docs/0.x/encryption#configuration)对每个传出 Cookie 进行加密。当浏览器在后续请求中发回这些 Cookie 时，`EncryptCookies` 会在你的处理器运行之前将其解密。如果某个 Cookie 因访客篡改而解密失败，`EncryptCookies` 会将其丢弃，并且 `request.cookie(...)` 会返回 `None`。

> [!WARNING]
> `EncryptCookies` 仅对回流经过它的响应上的 Cookie 进行加密。在 `web` 组之外运行的中间件（例如全局中间件）会以未加密的形式发送其 Cookie。

<a id="excluding-cookies-from-encryption" name="excluding-cookies-from-encryption"></a>
### 从加密中排除 Cookie

有时 JavaScript 或其他应用程序需要读取某个 Cookie，例如在页面渲染前应用访客颜色主题的脚本。要将特定 Cookie 排除在加密之外，请在 `src/app.rs` 的 `with_middleware` 中替换 `EncryptCookies`：

```rust
use laravel::cookie::EncryptCookies;
use laravel::prelude::*;

Application::configure()
    .with_middleware(|middleware, _| {
        middleware.replace(EncryptCookies::except(["theme"]));
    })
```

为了让浏览器中的 JavaScript 能够读取该 Cookie，你还需要在附加它时禁用 `HttpOnly`：

```rust
Response::new("Saved").with_cookie(Cookie::new("theme", "dark").http_only(false))
```

> [!WARNING]
> 请仅排除不包含敏感数据的 Cookie。访客可以读取和修改未加密的 Cookie，因此务必始终将其值视为不可信输入。

<a id="testing" name="testing"></a>
## 测试

在测试中，可以使用 `cookie` 发送传入的 Cookie，并使用 `assert_cookie` 和 `assert_cookie_expired` 断言传出的 Cookie。它们都直接使用明文值，因此你无需自行加密或解密 Cookie：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_theme_can_be_changed(app: Application) {
    app.get("/").cookie("theme", "dark").await.assert_see("Your theme is dark");

    app.post("/theme").await.assert_cookie("theme", "dark");

    app.post("/tour/dismiss").await.assert_cookie_expired("tour");
}
```

要了解更多关于使用 `with_cookies_from` 将 Cookie 从一个响应传递到下一个请求的用法，请参阅测试指南中的 [Cookie 与 Session](/rust/docs/0.x/testing#cookies-and-sessions) 部分。
