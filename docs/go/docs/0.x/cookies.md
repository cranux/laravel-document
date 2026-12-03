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

Cookie 允许你的应用程序在访客的浏览器中存储少量数据，并在后续请求中将其读回，例如他们偏好的配色主题或是否已关闭产品引导。你可以从传入的请求中读取 Cookie，并将传出的 Cookie 附加到处理器返回的响应中。每个 Cookie 都是一个标准的 `*http.Cookie`，而 `cookie` 包可以构建一个带有大多数 Cookie 所需属性的实例。

位于 `web` 中间件组中的路由会自动对 Cookie 进行加密和签名，使访客无法读取或篡改它们。位于 `web` 组之外的路由（例如 `routes/api.go` 中的路由）则会以未加密的方式发送 Cookie。对于应当保留在服务器上的数据，请改用 [会话](/go/docs/0.x/session)。

<a id="reading-cookies" name="reading-cookies"></a>
## 读取 Cookie

要从传入的请求中获取 Cookie，请在请求上调用 `Cookie`。它会返回 `*http.Cookie`；如果浏览器未发送该 Cookie，则返回 `http.ErrNoCookie`：

```go
package settings

import "go.laravel.com/web"

func Show(r *web.Request) *web.Response {
	theme := "light"
	if c, err := r.Cookie("theme"); err == nil {
		theme = c.Value
	}

	return web.Text("Your theme is " + theme)
}
```

在 `web` 中间件组的路由中，`c.Value` 会自动保存解密后的值。如果客户端修改了 Cookie 的值并导致解密失败，`r.Cookie` 将返回 `http.ErrNoCookie`。要获取请求发送的所有 Cookie，请调用 `r.Cookies`。

<a id="sending-cookies" name="sending-cookies"></a>
## 发送 Cookie

要将 Cookie 附加到传出响应中，请调用 `WithCookie`。向 `cookie.New` 传入 Cookie 的名称、值以及作为 [`time.Duration`](/go/docs/0.x/time#lengths-of-time) 的生命周期，例如 `30*24*time.Hour`：

```go
package settings

import (
	"time"

	"go.laravel.com/cookie"
	"go.laravel.com/web"
)

func Update(r *web.Request) *web.Response {
	return web.Text("Saved").WithCookie(cookie.New("theme", "dark", 30*24*time.Hour))
}
```

所有响应都支持 `WithCookie`，包括重定向、视图和 JSON 响应。例如，在更新设置后进行重定向的处理器可以直接将 Cookie 附加到重定向响应上：

```go
func Update(r *web.Request) *web.Response {
	return web.Redirect("/settings").WithCookie(cookie.New("theme", "dark", 30*24*time.Hour))
}
```

附加 Cookie 会替换响应中已有的具有相同名称、路径和域名的 Cookie。[中间件](/go/docs/0.x/middleware#middleware-and-responses)也可以将 Cookie 附加到 `next` 返回的响应上。

<a id="cookie-attributes" name="cookie-attributes"></a>
### Cookie 属性

若要让 Cookie 仅保留到访客关闭浏览器为止，请使用 `cookie.Session` 构建它，或者向 `cookie.New` 传入 `0` 作为生命周期。若要将 Cookie 保留至浏览器允许的最长时间，请使用 `cookie.Forever`。每个 `cookie` 函数都会返回一个标准的 `*http.Cookie`，因此你可以通过设置其字段来自定义任何其他属性：

```go
package settings

import (
	"net/http"
	"time"

	"go.laravel.com/cookie"
	"go.laravel.com/web"
)

func Update(r *web.Request) *web.Response {
	embed := cookie.Session("embed", "1")
	embed.SameSite = http.SameSiteNoneMode
	embed.Secure = true

	return web.Text("Saved").
		WithCookie(cookie.New("theme", "dark", 30*24*time.Hour)).
		WithCookie(cookie.Forever("cookie_consent", "accepted")).
		WithCookie(embed)
}
```

| 函数或字段 | 属性 | 效果 |
| --- | --- | --- |
| `cookie.New(name, value, lifetime)` | `Max-Age` | 将 Cookie 保留此时长。传入 `0` 表示会话 Cookie。 |
| `cookie.Session(name, value)` | | 将 Cookie 保留至访客关闭浏览器为止。 |
| `cookie.Forever(name, value)` | `Max-Age` | 将 Cookie 保留 400 天，这是浏览器允许的最长时间。 |
| `Expires` | `Expires` | 将 Cookie 保留至指定时间，例如 `date.EndOfDay(date.Now(r))`。 |
| `Path`, `Domain` | `Path`, `Domain` | 浏览器发送该 Cookie 的目标路径和域名。 |
| `Secure` | `Secure` | 仅通过 HTTPS 发送该 Cookie。 |
| `HttpOnly` | `HttpOnly` | 对 JavaScript 隐藏该 Cookie。将其设为 `false` 可允许脚本读取它。 |
| `SameSite` | `SameSite` | 浏览器是否随来自其他站点的请求发送该 Cookie：`http.SameSiteLaxMode`、`http.SameSiteStrictMode` 或 `http.SameSiteNoneMode`。 |

除非你自行设置，否则 Cookie 会从你的[会话配置](/go/docs/0.x/session#configuration)继承 `Path`、`Domain`、`Secure` 和 `SameSite` 默认值，并且 `cookie` 函数默认启用 `HttpOnly`。这些默认值对于大多数 Cookie 而言都是安全的，因此你通常只需选择一个生命周期即可。

<a id="deleting-cookies" name="deleting-cookies"></a>
### 删除 Cookie

要从浏览器中移除 Cookie，请在响应上调用 `WithoutCookie`。Laravel 会发送一个已过期的同名 Cookie 来替代它，从而使浏览器将其删除：

```go
func Dismiss(r *web.Request) *web.Response {
	return web.Text("Dismissed").WithoutCookie("tour")
}
```

如果该 Cookie 最初设置时指定了自定义路径或域名，则只有当用于删除的 Cookie 指定了相同的路径和域名时，浏览器才会将其删除。在这种情况下，请使用 `cookie.Forget` 构建用于删除的 Cookie，设置这些字段，然后通过 `WithCookie` 将其附加到响应中：

```go
tour := cookie.Forget("tour")
tour.Path = "/admin"

return web.Text("Dismissed").WithCookie(tour)
```

<a id="cookies-and-encryption" name="cookies-and-encryption"></a>
## Cookie 与加密

`EncryptCookies` 中间件在 `web` [中间件组](/go/docs/0.x/middleware#middleware-groups)中率先运行，并使用你应用的[加密密钥](/go/docs/0.x/encryption#configuration)对每个传出的 Cookie 进行加密。当浏览器在后续请求中将这些 Cookie 发回时，`EncryptCookies` 会在你的处理器运行之前对其进行解密。如果某个 Cookie 因访客篡改而导致解密失败，`EncryptCookies` 会将其丢弃，且 `r.Cookie` 会返回 `http.ErrNoCookie`，就像浏览器从未发送过该 Cookie 一样。

> [!WARNING]
> `EncryptCookies` 仅对经过它返回的响应上的 Cookie 进行加密。在 `web` 组之外运行的中间件（例如全局中间件）会以未加密的方式发送其 Cookie。

<a id="excluding-cookies-from-encryption" name="excluding-cookies-from-encryption"></a>
### 从加密中排除 Cookie

有时 JavaScript 或其他应用程序需要读取某个 Cookie，例如在页面渲染前应用访客配色主题的脚本。要从加密中排除特定的 Cookie，请在 `bootstrap/app.go` 的 [`Middleware` 选项](/go/docs/0.x/middleware#customizing-the-defaults)中替换 `EncryptCookies`：

```go
import (
	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/middleware"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Replace(middleware.EncryptCookies{Except: []string{"theme"}})
},
```

为了让浏览器中的 JavaScript 能够读取该 Cookie，在构建它时还应清除其 `HttpOnly` 字段：

```go
theme := cookie.Forever("theme", "dark")
theme.HttpOnly = false

return web.Text("Saved").WithCookie(theme)
```

> [!WARNING]
> 请仅排除不包含敏感数据的 Cookie。访客可以读取和修改未加密的 Cookie，因此务必将其值视为不可信的输入。

<a id="testing" name="testing"></a>
## 测试

在测试中，可以使用客户端的 `WithCookie` 发送传入 Cookie，并使用 `AssertCookie` 和 `AssertCookieExpired` 断言传出 Cookie。它们均直接使用明文值，因此你无需自行加密或解密 Cookie：

```go
package feature_test

import (
	"testing"

	"app/tests"
)

func TestTheThemeCanBeChanged(t *testing.T) {
	client := tests.New(t)

	client.WithCookie("theme", "dark").Get("/").AssertSee("Your theme is dark")

	client.Post("/theme", nil).AssertCookie("theme", "dark")

	client.Post("/tour/dismiss", nil).AssertCookieExpired("tour")
}
```

要了解更多关于测试客户端如何将 Cookie 从一个响应传递到下一个请求的信息，请查看测试指南中关于 [Cookie 与会话](/go/docs/0.x/testing#cookies-and-sessions) 的章节。
