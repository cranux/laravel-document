# CSRF 保护

- [简介](#introduction)
- [Laravel 如何保护你的应用](#how-laravel-protects-your-application)
- [发送令牌](#sending-the-token)
    - [表单](#forms)
    - [JavaScript 与 Inertia](#javascript-and-inertia)
- [从保护中排除 URI](#excluding-uris-from-protection)
- [接受来自子域名的请求](#accepting-requests-from-subdomains)

<a id="introduction" name="introduction"></a>
## 简介

跨站请求伪造（CSRF）是一种攻击方式，攻击者通过另一个网站诱导已登录用户的浏览器向你的应用发送请求。例如，假设你的应用有一个 `/user/email` 路由，接收 `POST` 请求以更改用户的电子邮箱地址。如果没有保护措施，恶意网站可能会在页面中包含一个表单，在页面加载时立即向该路由提交攻击者自己的电子邮箱地址：

```html
<form action="https://your-application.com/user/email" method="POST">
    <input type="email" name="email" value="malicious-email@example.com">
</form>

<script>
    document.forms[0].submit();
</script>
```

用户的浏览器会在发送该请求时一并携带其会话 Cookie。因此，只要攻击者诱骗你的某个用户访问该页面，你的应用就会将该用户的电子邮箱地址更改为攻击者的邮箱地址。

Laravel 默认会保护你的应用免受此类请求攻击。`web` [中间件组](/rust/docs/0.x/middleware#middleware-groups)包含一个中间件，它会检查除 `GET`、`HEAD` 和 `OPTIONS` 之外的所有请求。由于这三种方法不会被检查，请确保响应这些方法的路由不会修改任何数据。

<a id="how-laravel-protects-your-application" name="how-laravel-protects-your-application"></a>
## Laravel 如何保护你的应用

`web` 组中的 `PreventRequestForgery` 中间件分两步检查每个请求：

1. 如果浏览器的 `Sec-Fetch-Site` 请求头表明该请求来自你的应用自身的源（origin），中间件就会放行。现代浏览器会在 HTTPS 下发送该请求头，因此这一步几乎涵盖了来自你自身页面的所有请求。
2. 否则，请求必须携带存储在用户[会话](/rust/docs/0.x/session)中的 CSRF 令牌。如果令牌缺失或不匹配，中间件会返回 `419` 响应并拒绝该请求。

其他网站无法读取用户的令牌，因此无法伪造携带该令牌的请求。此外，每次用户登录或退出登录时，Laravel 都会重新生成该令牌。

如果你的应用使用了 [Inertia](/rust/docs/0.x/inertia)，你可以将用户重定向回原表单并附带提示消息，而不是直接向他们显示 `419` 页面。要了解更多信息，请查阅 Inertia 指南中关于[页面过期](/rust/docs/0.x/inertia#expired-pages)的章节。

<a id="sending-the-token" name="sending-the-token"></a>
## 发送令牌

来自你自身页面的大多数请求都会通过 `Sec-Fetch-Site` 检查，因此 `PreventRequestForgery` 无需查看其 CSRF 令牌。不过，较旧的浏览器不会发送 `Sec-Fetch-Site` 请求头，而且任何浏览器在纯 HTTP 下都不会发送该请求头，因此这些请求必须携带令牌。为确保所有请求都能正常工作，请在你的所有表单和 JavaScript 请求中发送 CSRF 令牌。

<a id="forms" name="forms"></a>
### 表单

HTML 表单会通过一个隐藏的 `_token` 字段发送令牌。你无需手动编写该字段。在[视图](/rust/docs/0.x/templates#forms-and-csrf)中的表单内部调用 `csrf_field()`，Laravel 就会渲染出包含当前令牌的隐藏字段：

```html
<form method="POST" action="/profile">
    {{ csrf_field() }}

    <!-- Renders <input type="hidden" name="_token" value="..."> -->
</form>
```

<a id="javascript-and-inertia" name="javascript-and-inertia"></a>
### JavaScript 与 Inertia

JavaScript 请求通常无需额外处理。对于 `web` 组中路由返回的每一个响应，`PreventRequestForgery` 中间件都会将 CSRF 令牌写入 `XSRF-TOKEN` Cookie 中。Axios 等 HTTP 客户端以及 [Inertia](/rust/docs/0.x/inertia) 客户端会读取该 Cookie，并自动在 `X-XSRF-TOKEN` 请求头中将其值发回。

有些客户端（例如浏览器内置的 `fetch`）不会读取该 Cookie。对于这类客户端，请改为在 `X-CSRF-TOKEN` 请求头中发送令牌。首先，在布局视图中使用 `csrf_token()` 将令牌渲染到 `<meta>` 标签中：

```html
<meta name="csrf-token" content="{{ csrf_token() }}">
```

然后，在每次发送请求时读取该标签的值，而不是仅在页面加载时读取一次，因为令牌会在用户登录时发生变化：

```js
fetch("/messages", {
    method: "POST",
    headers: {
        "Content-Type": "application/json",
        "X-CSRF-TOKEN": document.querySelector('meta[name="csrf-token"]').content,
    },
    body: JSON.stringify({ body: "Hello!" }),
});
```

<a id="excluding-uris-from-protection" name="excluding-uris-from-protection"></a>
## 从保护中排除 URI

有时你可能需要将某些 URI 从 CSRF 保护中排除。例如，如果你使用 Stripe 处理支付并使用了其 Webhook，Stripe 的服务器会直接向你的应用发送 POST 请求，而 Stripe 无从得知你用户的 CSRF 令牌。在适用的情况下，应改用服务提供商发送的签名来验证这些请求。

Webhook 极少需要会话支持，因此通常最适合放在 `src/routes/api.rs` 中，该文件不受 CSRF 保护覆盖。如果你希望将 Webhook 保留在 `src/routes/web.rs` 中，则可以将其从 `PreventRequestForgery` 中排除。

要一次排除多个 URI（例如所有 Webhook 路由），可以在 `src/app.rs` 中替换 `PreventRequestForgery` 中间件，并列出要跳过的 URI。`*` 可匹配 URI 的任意部分，因此 `stripe/*` 会排除 `/stripe/webhook`、`/stripe/refunds` 以及 `/stripe` 下的所有其他 URI：

```rust
use laravel::http::middleware::PreventRequestForgery;

.with_middleware(|middleware, _| {
    middleware.replace(
        PreventRequestForgery::new().except(["stripe/*", "webhooks/*"]),
    );
})
```

要排除单个路由，你也可以在路由文件中针对该路由的定义调用 `without_middleware`。这样可以将排除规则直接放在它所应用的路由旁边：

```rust
use laravel::http::middleware::PreventRequestForgery;

route
    .post("/stripe/webhook", webhooks::stripe)
    .without_middleware::<PreventRequestForgery>();
```

<a id="accepting-requests-from-subdomains" name="accepting-requests-from-subdomains"></a>
## 接受来自子域名的请求

有些应用跨越多个子域名，且彼此之间会发送请求。例如，`dashboard.example.com` 上的页面可能会向 `example.com` 提交表单。浏览器会将该请求标记为来自同站（same site）而非同源（same origin），因此 `PreventRequestForgery` 会检查其是否带有 CSRF 令牌。若要允许来自其他子域名的请求在不携带令牌的情况下通过，请在 `src/app.rs` 中替换该中间件，并调用 `allow_same_site`：

```rust
use laravel::http::middleware::PreventRequestForgery;

.with_middleware(|middleware, _| {
    middleware.replace(PreventRequestForgery::new().allow_same_site());
})
```
