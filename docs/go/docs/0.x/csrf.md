# CSRF 保护

- [简介](#introduction)
- [Laravel 如何保护你的应用](#how-laravel-protects-your-application)
- [发送令牌](#sending-the-token)
    - [表单](#forms)
    - [JavaScript 和 Inertia](#javascript-and-inertia)
- [从保护中排除 URI](#excluding-uris-from-protection)
- [接受来自子域名的请求](#accepting-requests-from-subdomains)

<a id="introduction" name="introduction"></a>
## 简介

跨站请求伪造（CSRF）是一种攻击方式，指其他网站诱导已登录用户的浏览器向你的应用发送请求。例如，假设你的应用有一个 `/user/email` 路由，它接受 `POST` 请求以更改用户的电子邮箱地址。如果没有保护措施，恶意网站可以包含一个表单，将攻击者自己的电子邮箱地址提交到该路由，并在页面加载后立即自动提交：

```html
<form action="https://your-application.com/user/email" method="POST">
	<input type="email" name="email" value="malicious-email@example.com">
</form>

<script>
	document.forms[0].submit();
</script>
```

用户的浏览器会随请求一起发送其会话 Cookie。因此，如果攻击者诱骗你的某位用户访问该页面，你的应用就会将该用户的电子邮箱地址更改为攻击者的邮箱。

Laravel 默认会保护你的应用免受此类请求的攻击。`web` [中间件组](/go/docs/0.x/middleware#middleware-groups)包含一个中间件，它会检查除 `GET`、`HEAD` 和 `OPTIONS` 请求之外的每一个请求。由于这三种方法从不进行检查，请确保响应这些方法的路由不会更改任何数据。

<a id="how-laravel-protects-your-application" name="how-laravel-protects-your-application"></a>
## Laravel 如何保护你的应用

`web` 组中的 `ValidateCSRFToken` 中间件分两步检查每个请求：

1. 如果浏览器的 `Sec-Fetch-Site` 请求头表明该请求来自你应用自身的源（origin），中间件就会放行该请求。现代浏览器在 HTTPS 下都会发送此请求头，因此这一步几乎涵盖了来自你自己页面的所有请求。
2. 否则，请求必须携带存储在用户[会话](/go/docs/0.x/session)中的 CSRF 令牌。如果令牌缺失或不匹配，中间件会返回 `419` 响应以拒绝该请求。

其他网站无法读取你用户的令牌，因此无法伪造携带该令牌的请求。此外，每次用户登录或退出登录时，Laravel 都会更换令牌。

如果你的应用使用了 [Inertia](/go/docs/0.x/inertia)，你可以将用户重定向回他们的表单并附带一条提示消息，而不是直接向其显示 `419` 页面。要了解更多信息，请查阅 Inertia 指南中关于[过期页面](/go/docs/0.x/inertia#expired-pages)的章节。

<a id="sending-the-token" name="sending-the-token"></a>
## 发送令牌

来自你自己页面的大多数请求都会通过 `Sec-Fetch-Site` 检查，因此 `ValidateCSRFToken` 根本不需要查看它们的 CSRF 令牌。不过，较旧的浏览器不会发送 `Sec-Fetch-Site` 请求头，而且任何浏览器在纯 HTTP 下都不会发送该请求头，因此这些请求必须改为携带令牌。为了确保每个请求都能正常工作，请在你所有的表单和 JavaScript 请求中都发送 CSRF 令牌。

<a id="forms" name="forms"></a>
### 表单

HTML 表单通过一个隐藏的 `_token` 字段发送令牌。你无需手动编写该字段。在[视图](/go/docs/0.x/templates#forms-and-csrf)中的表单内部调用 `csrfField`，Laravel 就会渲染出包含当前令牌的隐藏字段：

```html
<form method="POST" action="/profile">
    {{csrfField}}

    <!-- Renders <input type="hidden" name="_token" value="..."> -->
</form>
```

<a id="javascript-and-inertia" name="javascript-and-inertia"></a>
### JavaScript 和 Inertia

JavaScript 请求通常不需要额外处理。在 `web` 组中路由的每个响应上，`ValidateCSRFToken` 中间件都会将 CSRF 令牌放入 `XSRF-TOKEN` Cookie 中。诸如 Axios 之类的 HTTP 客户端以及 [Inertia](/go/docs/0.x/inertia) 客户端会读取该 Cookie，并自动在 `X-XSRF-TOKEN` 请求头中将其值发回。

某些客户端（例如浏览器内置的 `fetch`）不会读取该 Cookie。对于这类客户端，请改为在 `X-CSRF-TOKEN` 请求头中发送令牌。首先，在你的布局视图中使用 `csrfToken` 将令牌渲染到一个 `<meta>` 标签中：

```html
<meta name="csrf-token" content="{{csrfToken}}">
```

然后，在每次发送请求时读取该标签，而不是仅在页面加载时读取一次，因为当用户登录时令牌会发生变化：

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

有时你可能需要将某些 URI 排除在 CSRF 保护之外。例如，如果你使用 Stripe 处理支付并使用了它的 Webhook，Stripe 的服务器会直接向你的应用发送 POST 请求，而 Stripe 无法获知你用户的 CSRF 令牌。在适用的情况下，请改用服务提供商发送的签名来验证这些请求。

Webhook 很少需要使用会话，因此放置它的最佳位置通常是 `routes/api.go`，该文件不受 CSRF 保护覆盖。如果你想将 Webhook 保留在 `routes/web.go` 中，也可以改为将其从 `ValidateCSRFToken` 中排除。

若要一次性排除多个 URI（例如所有 Webhook 路由），请在 `bootstrap/app.go` 中将 `ValidateCSRFToken` 中间件替换为列出要跳过 URI 的中间件。`*` 可匹配 URI 的任意部分，因此 `stripe/*` 会排除 `/stripe/webhook`、`/stripe/refunds` 以及 `/stripe` 下的所有其他 URI：

```go
import (
	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/middleware"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Replace(middleware.ValidateCSRFToken{Except: []string{"stripe/*", "webhooks/*"}})
},
```

若要排除单个路由，你也可以在路由文件中将 `Without` 链式调用到该路由的定义上。这样可以将排除配置保留在它所应用的路由旁边：

```go
import "go.laravel.com/middleware"

route.Post("/stripe/webhook", webhooks.Stripe).Without(middleware.ValidateCSRFToken{})
```

<a id="accepting-requests-from-subdomains" name="accepting-requests-from-subdomains"></a>
## 接受来自子域名的请求

有些应用会跨越多个彼此互相发送 POST 请求的子域名。例如，`dashboard.example.com` 上的页面可能会向 `example.com` 提交表单。浏览器会将该请求标记为来自同一站点（same-site）而非同一源（same-origin），因此 `ValidateCSRFToken` 会检查其是否包含 CSRF 令牌。若要在不携带令牌的情况下放行来自你其他子域名的请求，请在 `bootstrap/app.go` 中将该中间件替换为设置了 `AllowSameSite` 的中间件：

```go
import (
	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/middleware"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Replace(middleware.ValidateCSRFToken{AllowSameSite: true})
},
```
