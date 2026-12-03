# CSRF 保护

- [简介](#csrf-introduction)
- [阻止 CSRF 请求](#preventing-csrf-requests)
    - [来源验证](#origin-verification)
    - [排除 URI](#csrf-excluding-uris)
- [X-CSRF-Token](#csrf-x-csrf-token)
- [X-XSRF-Token](#csrf-x-xsrf-token)

<a id="csrf-introduction" name="csrf-introduction"></a>
## 简介

跨站请求伪造是一种恶意利用方式，攻击者可以通过它代表已认证用户执行未经授权的命令。值得庆幸的是，Laravel 可以轻松地保护你的应用程序免受[跨站请求伪造](https://en.wikipedia.org/wiki/Cross-site_request_forgery)（CSRF）攻击。

<a id="csrf-explanation" name="csrf-explanation"></a>
#### 漏洞说明

如果你对跨站请求伪造还不太熟悉，我们来讨论一个如何利用此漏洞的示例。假设你的应用程序有一个 `/user/email` 路由，它接受一个 `POST` 请求来更改已认证用户的邮箱地址。通常情况下，该路由会期望请求中包含一个 `email` 输入字段，用于提供用户希望开始使用的邮箱地址。

如果没有 CSRF 保护，恶意网站可以创建一个指向你应用程序 `/user/email` 路由的 HTML 表单，并提交恶意用户自己的邮箱地址：

```blade
<form action="https://your-application.com/user/email" method="POST">
    <input type="email" value="malicious-email@example.com">
</form>

<script>
    document.forms[0].submit();
</script>
```

如果恶意网站在页面加载时自动提交该表单，恶意用户只需诱骗你应用程序的毫无防备的用户访问其网站，该用户在你应用程序中的邮箱地址就会被更改。

为了防止此漏洞，我们需要检查每一个传入的 `POST`、`PUT`、`PATCH`、`DELETE` 或 `QUERY` 请求，验证其中是否包含恶意应用程序无法访问的私密会话值。

<a id="preventing-csrf-requests" name="preventing-csrf-requests"></a>
## 阻止 CSRF 请求

默认包含在 `web` 中间件组中的 `Illuminate\Foundation\Http\Middleware\PreventRequestForgery` [中间件](/php/docs/13.x/middleware)使用双层防护机制来保护你的应用程序免受跨站请求伪造攻击。

首先，该中间件会检查浏览器的 `Sec-Fetch-Site` 请求头。现代浏览器会在每次请求时自动设置此请求头，用于指示请求是来自同源、同站还是跨站来源。如果该请求头表明请求来自同源，则会立即放行该请求，无需进行任何令牌验证。

如果来源验证未通过——例如，因为请求来自不发送 `Sec-Fetch-Site` 请求头的旧版浏览器，或者因为连接不安全——该中间件将回退到传统的 CSRF 令牌验证。

Laravel 会为应用程序管理的每个活跃[用户会话](/php/docs/13.x/session)自动生成一个 CSRF “令牌”。该令牌用于验证已认证的用户确实是实际向应用程序发起请求的人。由于此令牌存储在用户的会话中，并且在每次重新生成会话时都会发生变化，因此恶意应用程序无法访问它。

当前会话的 CSRF 令牌可以通过请求的会话或 `csrf_token` 辅助函数获取：

```php
use Illuminate\Http\Request;

Route::get('/token', function (Request $request) {
    $token = $request->session()->token();

    $token = csrf_token();

    // ...
});
```

每当你在应用程序中定义 “POST”、“PUT”、“PATCH” 或 “DELETE” 类型的 HTML 表单时，都应在表单中包含一个隐藏的 CSRF `_token` 字段，以便 CSRF 保护中间件能够验证请求。为方便起见，你可以使用 `@csrf` Blade 指令来生成这个隐藏的令牌输入字段：

```blade
<form method="POST" action="/profile">
    @csrf

    <!-- Equivalent to... -->
    <input type="hidden" name="_token" value="{{ csrf_token() }}" />
</form>
```

<a id="csrf-tokens-and-spas" name="csrf-tokens-and-spas"></a>
#### CSRF 令牌与 SPA

如果你正在构建一个使用 Laravel 作为 API 后端的 SPA，请参阅 [Laravel Sanctum 文档](/php/docs/13.x/sanctum)，了解如何通过 API 进行身份验证以及防范 CSRF 漏洞。

<a id="origin-verification" name="origin-verification"></a>
### 来源验证

如上所述，Laravel 的请求伪造中间件首先会检查 `Sec-Fetch-Site` 请求头，以确定请求是否来自同源。默认情况下，如果此检查未通过，中间件会回退到 CSRF 令牌验证。

不过，如果你想完全依赖来源验证并彻底禁用 CSRF 令牌回退机制，可以在应用程序的 `bootstrap/app.php` 文件中使用 `preventRequestForgery` 方法来实现：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->preventRequestForgery(originOnly: true);
})
```

使用仅来源验证模式时，未通过来源验证的请求将收到 `403` HTTP 响应，而不是通常与 CSRF 令牌不匹配关联的 `419` 响应。

> [!WARNING]
> 浏览器仅在安全（HTTPS）连接下发送 `Sec-Fetch-Site` 请求头。如果你的应用程序未通过 HTTPS 提供服务，来源验证将不可用，中间件会回退到 CSRF 令牌验证。

如果你的应用程序需要接受来自子域名的请求（例如，`dashboard.example.com` 接受来自 `example.com` 的请求），除了同源请求外，你还可以允许同站请求：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->preventRequestForgery(allowSameSite: true);
})
```

<a id="csrf-excluding-uris" name="csrf-excluding-uris"></a>
### 从 CSRF 保护中排除 URI

有时你可能希望将一组 URI 从 CSRF 保护中排除。例如，如果你正在使用 [Stripe](https://stripe.com) 处理支付并使用了其 Webhook 系统，你就需要将 Stripe Webhook 处理器路由从 CSRF 保护中排除，因为 Stripe 不知道应该向你的路由发送什么 CSRF 令牌。

通常，你应该将这类路由放在 `web` 中间件组之外，Laravel 默认会将 `web` 中间件组应用于 `routes/web.php` 文件中的所有路由。不过，你也可以通过在应用程序的 `bootstrap/app.php` 文件中向 `preventRequestForgery` 方法提供特定路由的 URI 来将其排除：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->preventRequestForgery(except: [
        'stripe/*',
        'http://example.com/foo/bar',
        'http://example.com/foo/*',
    ]);
})
```

> [!NOTE]
> 为方便起见，在[运行测试](/php/docs/13.x/testing)时，所有路由的 CSRF 中间件都会自动禁用。

<a id="csrf-x-csrf-token" name="csrf-x-csrf-token"></a>
## X-CSRF-TOKEN

除了检查作为 POST 参数传递的 CSRF 令牌外，`PreventRequestForgery` 中间件还会检查 `X-CSRF-TOKEN` 请求头。例如，你可以将令牌存储在 HTML 的 `meta` 标签中：

```blade
<meta name="csrf-token" content="{{ csrf_token() }}">
```

然后，你可以指示 jQuery 等库自动将令牌添加到所有请求头中。这为使用传统 JavaScript 技术的基于 AJAX 的应用程序提供了简单、便捷的 CSRF 保护：

```js
$.ajaxSetup({
    headers: {
        'X-CSRF-TOKEN': $('meta[name="csrf-token"]').attr('content')
    }
});
```

<a id="csrf-x-xsrf-token" name="csrf-x-xsrf-token"></a>
## X-XSRF-TOKEN

Laravel 会将当前的 CSRF 令牌存储在加密的 `XSRF-TOKEN` Cookie 中，并包含在框架生成的每个响应中。你可以使用该 Cookie 的值来设置 `X-XSRF-TOKEN` 请求头。

发送此 Cookie 主要是为了方便开发者，因为 Angular 和 Axios 等部分 JavaScript 框架和库会在同源请求中自动将其值放入 `X-XSRF-TOKEN` 请求头中。
