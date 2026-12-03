# 身份认证

- [简介](#introduction)
- [配置与设置](#setting-up)
    - [你的用户类型](#your-user-type)
    - [Session 中间件](#the-session-middleware)
    - [自行查找用户](#finding-users-yourself)
    - [命名页面](#naming-pages)
- [登录用户](#logging-users-in)
    - [尝试登录](#attempting-a-login)
    - [限制登录尝试频率](#throttling-login-attempts)
    - [记住用户](#remembering-users)
    - [登录已有用户](#logging-in-a-user-you-already-have)
    - [自行处理登录失败](#handling-a-failed-login-yourself)
- [获取已登录用户](#retrieving-the-logged-in-user)
- [保护路由](#protecting-routes)
    - [重定向访客](#redirecting-guests)
    - [仅限访客访问的页面](#pages-for-guests-only)
- [退出登录](#logging-out)
    - [在其他设备上退出登录](#logging-out-other-devices)
- [修改密码](#changing-a-password)
- [无状态认证](#stateless-authentication)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了基于会话（Session）的身份认证功能，用于校验密码、通过 [Session](/go/docs/0.x/session) 和“记住我”Cookie 保持用户登录状态、[重置忘记的密码](/go/docs/0.x/passwords) 以及[验证电子邮箱地址](/go/docs/0.x/verification)。你的应用负责提供相应的页面和表单。如果你希望用户通过 Google、GitHub 或 Microsoft 登录，请查看[社交登录指南](/go/docs/0.x/social-login)。

身份认证通过中间件和一组用户查询来工作。`auth.Session` 中间件会根据 `web` 路由上的会话 Cookie 为每个请求识别用户，而用户查询则负责从存储（通常是你的 `users` 表）中加载该用户。对于发送令牌而非会话 Cookie 的 API 客户端，你可以编写一个[请求守卫](#stateless-authentication)。

一旦身份认证确定了用户是谁，[授权](/go/docs/0.x/authorization) 就会决定他们可以执行哪些操作。

<a id="setting-up" name="setting-up"></a>
## 配置与设置

新建的应用已经包含了一个 `User` 模型、用于创建 `users` 表的数据库迁移，以及位于 `bootstrap/app.go` 中的会话中间件，同时将登录、注册和退出登录路由留给你的应用自行定义。下文将逐一介绍各个部分，以便你根据需要进行自定义，例如使用用户名而非电子邮箱让用户登录。

<a id="your-user-type" name="your-user-type"></a>
### 你的用户类型

你的用户是一个包含 `ID`、用于存储密码[哈希](/go/docs/0.x/hashing) 的 `Password` 以及 `RememberToken` 的[模型](/go/docs/0.x/models)。Laravel 按名称读取这些字段。新建应用中位于 `models/user.go` 的 `User` 模型如下所示：

```go
package models

import "time"

type User struct {
	ID              int64      `json:"id"`
	Name            string     `json:"name"`
	Email           string     `json:"email"`
	EmailVerifiedAt *time.Time `json:"email_verified_at"`
	Password        string     `json:"-"`
	RememberToken   *string    `json:"-"`
	CreatedAt       time.Time  `json:"created_at"`
	UpdatedAt       time.Time  `json:"updated_at"`
}
```

`json:"-"` 标签可以防止密码哈希和记住令牌出现在任何包含用户数据的页面和 JSON 响应中，因此当你添加自己的字段时也请保留它们。

`users` 表需要一个 `password` 列和一个可空的 `remember_token` 列。新建应用中的[数据库迁移](/go/docs/0.x/migrations) 会同时创建这两列：

```go
package migrations

import (
	"context"

	"go.laravel.com/schema"
)

func createUsersTable(ctx context.Context) error {
	return schema.Create(ctx, "users", func(table *schema.Blueprint) {
		table.ID()
		table.String("name")
		table.String("email").Unique()
		table.Timestamp("email_verified_at").Nullable()
		table.String("password")
		table.RememberToken()
		table.Timestamps()
	})
}
```

<a id="the-session-middleware" name="the-session-middleware"></a>
### Session 中间件

`auth.Session` 中间件将已登录用户的 ID 保存在会话中，并在每个请求中加载该用户。由于它依赖会话，因此需要将其追加到 `web` 路由组中，并置于 `StartSession` 之后。新建的应用会在 `bootstrap/app.go` 中完成此配置：

```go
import (
	laravel "go.laravel.com"
	"go.laravel.com/auth"
	"go.laravel.com/config"

	"app/models"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Web.Append(auth.Session[models.User]{})
},
```

类型参数指定了你的用户类型。如果没有其他设置，`auth.Session` 会在该模型对应的表中查找用户，且用户使用其电子邮箱地址登录。若要改用其他列（例如用户名）进行登录，请设置 `Username`：

```go
m.Web.Append(auth.Session[models.User]{Username: "username"})
```

如果你需要将特定账号排除在应用之外（例如被封禁的用户），你可以[自行查找用户](#finding-users-yourself)，或者在[登录](#handling-a-failed-login-yourself) 期间检查其账号状态。

一个应用只有一个 `auth.Session` 中间件，对应一种用户类型。对于管理员等角色，请将角色存储在你的 `User` 模型上，并在[权限能力（Ability）](/go/docs/0.x/authorization) 中进行检查。

<a id="finding-users-yourself" name="finding-users-yourself"></a>
### 自行查找用户

Laravel 通过 `auth.ModelUsers` 来查找登录的用户、在每个请求中加载已登录用户以及存储新密码，它会读写你的用户模型所在的表。如果你需要自定义这些查询（例如阻止被封禁的账号登录），可以编写一个嵌入 `auth.ModelUsers` 的类型并替换所需的方法。例如，如果你的 `users` 表有一个可空的 `suspended_at` 列，下面这个位于 `models/users.go` 中的类型会排除被封禁的账号：

```go
package models

import (
	"context"

	"go.laravel.com/auth"
	"go.laravel.com/model"
)

type Users struct {
	auth.ModelUsers[User]
}

func (Users) Find(ctx context.Context, id string) (*User, error) {
	user, err := model.Query[User]().WhereNull("suspended_at").Find(ctx, id)

	return auth.Found(&user, err)
}

func (Users) FindForLogin(ctx context.Context, email string) (*User, error) {
	user, err := model.Query[User]().WhereNull("suspended_at").Where("email", "=", email).First(ctx)

	return auth.Found(&user, err)
}
```

接着在 `bootstrap/app.go` 中注册该类型，并将你的用户类型作为类型参数传入：

```go
Users: []laravel.UserProvider{laravel.Users[models.User](models.Users{})},
```

随后 Laravel 会在所有查找用户的场景中使用你的自定义类型：通过 `auth.Session` 进行登录、通过[请求守卫](#stateless-authentication) 进行认证的路由、[密码重置](/go/docs/0.x/passwords) 以及[邮箱验证](/go/docs/0.x/verification)。已经处于登录状态的被封禁用户，将在其下一次请求时被退出登录。

<a id="naming-pages" name="naming-pages"></a>
### 命名页面

Laravel 需要知道哪些路由负责提供几个核心的身份认证页面，这样才能将访客重定向到你的登录表单，并生成密码重置和邮箱验证链接。Laravel 通过[路由名称](/go/docs/0.x/routing#named-routes) 来查找这些页面，因此请为你的应用所拥有的路由赋予以下名称：

| 路由名称 | 页面 | 谁会将用户发送至此 |
| --- | --- | --- |
| `login` | 登录页面 | 针对访客的 [`Authenticate`](#redirecting-guests) |
| `dashboard`，或 `home` | 已登录用户的首页 | 针对已登录用户的 [`RedirectIfAuthenticated`](#pages-for-guests-only) |
| `password.reset` | 设置新密码的表单 | [密码重置邮件](/go/docs/0.x/passwords#sending-reset-links) 中的链接 |
| `verification.notice` | 提示用户验证邮箱的页面 | [`RequireVerifiedEmail`](/go/docs/0.x/verification#requiring-a-verified-email) |
| `verification.verify` | 验证邮箱的处理器 | [验证邮件](/go/docs/0.x/verification#sending-verification-links) 中的链接 |

例如，下面这条位于 `routes/web.go` 中的路由命名了你的登录页面：

```go
route.Get("/login", sessions.Create).Name("login")
```

你不需要命名每一个页面，只需命名你的应用实际包含的页面即可。例如，如果你的用户无需验证邮箱，则可以省略 `verification.notice` 和 `verification.verify`。Laravel 发送的邮件中的链接会填充对应路由的部分参数，因此 `password.reset` 路由需要一个 `{token}` 参数，而 `verification.verify` 路由则需要 `{id}` 和 `{hash}` 参数。

<a id="logging-users-in" name="logging-users-in"></a>
## 登录用户

用户通过登录页面上的表单进行登录。表单提交目标对应的处理器会校验用户的电子邮箱和密码，然后将用户存入会话中，以便你的处理器在后续请求中获取该用户。

<a id="attempting-a-login" name="attempting-a-login"></a>
### 尝试登录

在该处理器中，验证表单并将电子邮箱和密码传给 `auth.Attempt`。它会查找用户、校验密码并使其登录：

```go
package sessions

import (
	"go.laravel.com/auth"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type Login struct {
	Email    string `json:"email" transform:"lowercase"`
	Password string `json:"password"`
	Remember bool   `json:"remember"`
}

func (f *Login) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Email, rule.Required, rule.Email),
		rule.Field(&f.Password, rule.Required),
	)
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[Login]()
	if err != nil {
		return web.Fail(err)
	}

	if err := auth.Attempt(r, form.Email, form.Password, form.Remember); err != nil {
		return web.Fail(err)
	}

	return auth.RedirectIntendedRoute("dashboard")
}
```

当电子邮箱或密码错误时，`Attempt` 会返回一个[验证](/go/docs/0.x/validation) 错误。浏览器会返回表单页面，并在 `email` 字段上显示 "These credentials do not match our records."，而 JSON 客户端则会收到 `422` 状态码。如果你在 `auth.Session` 上设置了 `Username`，错误信息则会附加到该字段上，因此请确保表单字段使用相同的名称。

如果你的登录页面还包含注册表单，请使用 `r.ValidateIn[Login]("login")` 而不是 `r.Validate` 来验证登录表单。这样凭据错误就会与该表单的其他错误一起放入 `login` 错误包中，视图可以通过 `{{error "email" "login"}}` 读取该错误。要了解更多信息，请查阅验证指南中关于[包含多个表单的页面](/go/docs/0.x/validation#pages-with-several-forms) 的章节。

登录成功后，`Attempt` 会为会话生成一个新的 ID 并将用户存入其中。`auth.RedirectIntendedRoute` 会将用户重定向到他们在被 [`Authenticate`](#redirecting-guests) 送去登录之前原本尝试访问的页面，否则跳转到你指定的命名路由（`auth.RedirectIntended` 则会改为回退到路径字符串）。

Laravel 使用 bcrypt 对密码进行哈希处理。当你调高 `BCRYPT_ROUNDS` 时，`Attempt` 会在用户下次登录时使用新的轮数重新对密码进行哈希，正如[哈希](/go/docs/0.x/hashing#determining-if-a-password-needs-to-be-rehashed) 指南中所述。

<a id="throttling-login-attempts" name="throttling-login-attempts"></a>
### 限制登录尝试频率

请对你的登录处理器进行限流，以防止攻击者每分钟尝试数千次密码。若要仅统计失败的尝试并在用户登录后清除计数，请在调用 `auth.Attempt` 之前检查[限流](/go/docs/0.x/rate-limiting#counting-only-some-attempts)，并仅在失败时调用 `rate.Hit`：

```go
package sessions

import (
	"errors"
	"strings"

	"go.laravel.com/auth"
	"go.laravel.com/rate"
	"go.laravel.com/web"
)

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[Login]()
	if err != nil {
		return web.Fail(err)
	}

	limit := rate.PerMinute(5)
	key := "login:" + strings.ToLower(form.Email) + "|" + r.IP()

	if _, err := rate.Check(r, key, limit); err != nil {
		if tooMany, ok := errors.AsType[*rate.TooManyAttemptsError](err); ok {
			return web.Fail(tooMany.On("email", "Too many login attempts. Please try again later."))
		}

		return web.Fail(err)
	}

	if err := auth.Attempt(r, form.Email, form.Password, form.Remember); err != nil {
		_, _ = rate.Hit(r, key, limit)

		return web.Fail(err)
	}

	_ = rate.Clear(r, key)

	return auth.RedirectIntendedRoute("dashboard")
}
```

<a id="remembering-users" name="remembering-users"></a>
### 记住用户

许多应用会在登录表单上显示一个“记住我”复选框。将该复选框的值作为最后一个参数传递给 `Attempt` 即可：

```go
if err := auth.Attempt(r, form.Email, form.Password, form.Remember); err != nil {
	return web.Fail(err)
}
```

被记住的用户会获得一个名为 `remember_web` 的加密 Cookie，有效期为 400 天。在会话过期后，该 Cookie 会在用户下次访问时自动将其重新登录。

<a id="logging-in-a-user-you-already-have" name="logging-in-a-user-you-already-have"></a>
### 登录已有用户

若要在不校验密码的情况下登录用户（例如在注册后立即登录），请将其传递给 `auth.Login`。最后一个参数用于指定是否记住该用户：

```go
package registrations

import (
	"go.laravel.com/auth"
	"go.laravel.com/hash"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type SignUp struct {
	Name     string `json:"name"`
	Email    string `json:"email" transform:"lowercase"`
	Password string `json:"password"`
}

func (f *SignUp) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
		rule.Field(&f.Email, rule.Required, rule.Email, model.Unique[models.User]()),
		rule.Field(&f.Password, rule.Required, rule.Min(8), hash.Password, rule.Confirmed),
	)
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[SignUp]()
	if err != nil {
		return web.Fail(err)
	}

	hashed, err := hash.Make(r, form.Password)
	if err != nil {
		return web.Fail(err)
	}

	user := models.User{Name: form.Name, Email: form.Email, Password: hashed}
	if err := model.Create(r, &user); err != nil {
		return web.Fail(err)
	}

	if err := auth.Login(r, &user, false); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("dashboard")
}
```

在存储密码之前请先对其[哈希](/go/docs/0.x/hashing)，这样明文密码永远不会进入你的数据库。对于过长而无法哈希的密码，`hash.Password` 规则会使验证失败，从而让用户在密码字段上看到错误提示，而不是跳转到错误页面。

在 PostgreSQL 和 SQLite 上，文本比较是区分大小写的，因此在注册或登录时，`Taylor@example.com` 和 `taylor@example.com` 并不匹配。添加 `transform:"lowercase"` 会在 `model.Unique` 和 `auth.Attempt` 运行之前将电子邮箱地址规范化为小写。要了解更多信息，请查阅验证指南中关于[转换输入字段](/go/docs/0.x/validation#transforming-input-fields) 的章节。

<a id="handling-a-failed-login-yourself" name="handling-a-failed-login-yourself"></a>
### 自行处理登录失败

`Attempt` 会先调用 `auth.Validate`，然后调用 `auth.Login`。当你希望自行决定登录失败时的处理逻辑时，可以亲自调用这两个函数。`Validate` 会返回电子邮箱和密码匹配的用户（但不会使其登录），若不匹配则返回 nil。

例如，假设你的 `users` 表有一个可空的 `suspended_at` 列，且你的 `User` 模型用 `SuspendedAt *time.Time` 字段保存该值。下面这个对应[上文](#attempting-a-login) `Login` 表单的处理器会记录失败的尝试，并告知被封禁的用户无法登录的原因：

```go
import (
	"log/slog"

	"go.laravel.com/auth"
	"go.laravel.com/web"

	"app/models"
)

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[Login]()
	if err != nil {
		return web.Fail(err)
	}

	user, err := auth.Validate[models.User](r, form.Email, form.Password)
	if err != nil {
		return web.Fail(err)
	}
	if user == nil {
		slog.InfoContext(r, "failed login", "email", form.Email)

		return web.Invalid("email", "These credentials do not match our records.")
	}
	if user.SuspendedAt != nil {
		return web.Invalid("email", "This account has been suspended.")
	}

	if err := auth.Login(r, user, form.Remember); err != nil {
		return web.Fail(err)
	}

	return auth.RedirectIntended("/dashboard")
}
```

<a id="retrieving-the-logged-in-user" name="retrieving-the-logged-in-user"></a>
## 获取已登录用户

在处理器中，使用你的用户类型调用 `r.User` 来获取已登录用户；如果是访客，则返回 `nil`：

```go
package dashboard

import (
	"go.laravel.com/inertia"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	user := r.User[models.User]()

	return inertia.Render("Dashboard", inertia.Props{"name": user.Name})
}
```

在受 [`Authenticate`](#protecting-routes) 保护的路由上，用户永远不会为 nil。会话中间件会在你的处理器运行之前加载一次用户，因此 `r.User` 不会返回错误，并且在请求期间的每次调用都会共享这一次查询结果。

处理器下方的代码可以通过 `auth.User` 从其 `ctx` 中读取用户，从而无需将用户作为参数传递。在访客也可以访问的页面上，请检查是否为 nil：

```go
package dashboard

import (
	"context"

	"go.laravel.com/auth"

	"app/models"
)

func greeting(ctx context.Context) string {
	if user := auth.User[models.User](ctx); user != nil {
		return "Welcome back, " + user.Name
	}

	return "Welcome"
}
```

处理器可以调用 `greeting(r)`。同样的调用方式也适用于[监听器](/go/docs/0.x/events)，在监听器中 `auth.User` 会返回触发该事件的用户。新建的应用会在 `models/user.go` 中将 `auth.User` 封装为 `models.CurrentUser`，这样读取用户的代码就不必在方括号中重复书写类型：

```go
func CurrentUser(ctx context.Context) *User {
	return auth.User[User](ctx)
}
```

当你只需要知道是否有人已登录而不需要获取用户本身时，可以调用 `auth.Check`。`auth.ID` 则会以文本形式返回已登录用户的 ID，若为访客则返回 `""`：

```go
if auth.Check(r) {
	// The user is logged in...
}

if id := auth.ID(r); id != "" {
	// ...
}
```

这两个函数同样接收上下文（Context），因此它们在[中间件](/go/docs/0.x/middleware) 以及处理器调用的代码中都可以使用。

你页面的布局通常也会显示用户信息，例如在导航栏中。你可以通过 `bootstrap/app.go` 中的 `share` 函数将已登录用户作为 `auth.user` 属性共享给每一个 Inertia 页面，这样就无需在每个处理器中手动传入。要了解更多信息，请查阅 Inertia 指南中关于[共享数据](/go/docs/0.x/inertia#shared-data) 的章节。在[视图](/go/docs/0.x/templates) 中，`user` 函数会返回已登录用户，具体可参考模板指南中关于[用户与权限能力](/go/docs/0.x/templates#users-and-abilities) 的章节。

[队列任务](/go/docs/0.x/queues)、命令行命令以及定时任务中都没有已登录用户，因此在这些场景下调用 `auth.User` 会触发 panic。相反，请通过[模型字段](/go/docs/0.x/queues#models-in-jobs) 将任务所代理的用户传递给任务。如果任务运行的代码会从上下文（Context）中读取已登录用户（例如记录是谁发布了文章的监听器），请使用 `auth.WithUser` 登录该用户。它会返回一个已登录该用户的上下文（Context）副本，从而使 `auth.User`、`auth.Check` 和 `auth.Authorize` 能像在请求中一样正常工作：

```go
package jobs

import (
	"context"

	"go.laravel.com/auth"

	"app/models"
	"app/posts"
)

type PublishPost struct {
	Author models.User `queue:"model"`
	Post   models.Post `queue:"model"`
}

func (j PublishPost) Handle(ctx context.Context) error {
	ctx = auth.WithUser(ctx, &j.Author)

	return posts.Publish(ctx, &j.Author, &j.Post)
}
```

这里的 `app/posts` 代表一个由你[自行添加的包](/go/docs/0.x/structure#adding-your-own-packages)，它接收作者作为参数。

<a id="protecting-routes" name="protecting-routes"></a>
## 保护路由

`auth.Authenticate` 中间件仅允许已登录的用户通过。请在你的路由文件中将其附加到一组路由上：

```go
package routes

import (
	"go.laravel.com/auth"
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/dashboard"
	"app/handlers/settings"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Middleware(auth.Authenticate{}).Group(func(route *routing.Router) {
		route.Get("/dashboard", dashboard.Show).Name("dashboard")
		route.Get("/settings", settings.Show)
	})
}
```

<a id="redirecting-guests" name="redirecting-guests"></a>
### 重定向访客

`Authenticate` 会将访客发送到名为 [`login`](#naming-pages) 的路由。如果访客当时正在通过 `GET` 请求访问某个页面，`Authenticate` 会将该页面的 URL 保存在会话中，以便在他们登录后由 `auth.RedirectIntended` 将其送回该页面。期望返回 JSON 的请求，或者没有配置 `login` 路由的应用，则会收到 `401` 状态码。

处理器或表单也可以通过返回 `auth.ErrUnauthenticated` 错误将访客发送到登录页面。

<a id="pages-for-guests-only" name="pages-for-guests-only"></a>
### 仅限访客访问的页面

`auth.RedirectIfAuthenticated` 中间件会将已登录用户发送到名为 `dashboard` 的路由；如果不存在则发送到 `home`，否则发送到 `/`。请将其用于仅访客需要的页面，例如登录页面：

```go
route.Middleware(auth.RedirectIfAuthenticated{}).Group(func(route *routing.Router) {
	route.Get("/login", sessions.Create).Name("login")
	route.Post("/login", sessions.Store)
})
```

<a id="logging-out" name="logging-out"></a>
## 退出登录

要让用户退出登录，请调用 `auth.Logout`。它会清除会话数据，为会话生成新的 ID 和 CSRF 令牌，并使该用户在所有设备上的“记住我”Cookie 失效：

```go
import (
	"go.laravel.com/auth"
	"go.laravel.com/inertia"
	"go.laravel.com/web"
)

func Destroy(r *web.Request) *web.Response {
	if err := auth.Logout(r); err != nil {
		return web.Fail(err)
	}

	inertia.ClearHistory(r)

	return web.Redirect("/")
}
```

退出登录后，浏览器的后退按钮仍然可能显示用户登录时浏览过的页面。如果你使用 [Inertia](/go/docs/0.x/inertia#history-encryption)，请在 `bootstrap/app.go` 的 `inertia.Middleware` 中开启历史记录加密，并在用户退出登录时如上所示调用 `inertia.ClearHistory`。这样后退按钮就无法恢复这些页面了：

```go
m.Web.Append(inertia.Middleware{
	Share:          share,
	ErrorPage:      "Error",
	EncryptHistory: true,
})
```
<a id="logging-out-other-devices" name="logging-out-other-devices"></a>
### 登出其他设备

在共享计算机上保持登录状态的用户，可能希望从自己的设备上登出该处的登录会话。要在不登出当前所用设备的情况下将用户从其他会话中登出，请确认其当前密码并将其传递给 `auth.UpdatePassword`：

```go
import (
	"go.laravel.com/auth"
	"go.laravel.com/inertia"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type LogoutOtherDevices struct {
	Password string `json:"password"`
}

func (f *LogoutOtherDevices) Rules() validation.Rules {
	return validation.For(f, rule.Field(&f.Password, rule.Required, auth.CurrentPassword))
}

func LogoutOthers(r *web.Request) *web.Response {
	form, err := r.Validate[LogoutOtherDevices]()
	if err != nil {
		return web.Fail(err)
	}

	if err := auth.UpdatePassword(r, form.Password); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "You're logged out on your other devices.")

	return web.Back()
}
```

当字段与已登录用户的密码不匹配时，[`auth.CurrentPassword`](/go/docs/0.x/validation#current-password) 规则会拒绝该表单。

在底层，Laravel 会在每个会话和“记住我” Cookie 中存储用户密码哈希的签名指纹，并在每次请求时进行校验。由于 Bcrypt 每次对密码进行哈希时都会生成新的随机盐值，因此即使密码相同，`UpdatePassword` 也会存储一个不同的哈希。Laravel 会为当前设备颁发新的指纹，使其保持登录状态，而其他所有设备的会话和“记住我” Cookie 在下一次请求时都会校验失败并被登出。

<a id="changing-a-password" name="changing-a-password"></a>
## 修改密码

要修改已登录用户的密码，请调用 `auth.UpdatePassword`。它会对密码进行哈希处理、存储该哈希，并保持当前设备处于登录状态。同时也要要求用户输入当前密码，以防他人趁用户的笔记本电脑未锁定时接管账户：

```go
import (
	"go.laravel.com/auth"
	"go.laravel.com/hash"
	"go.laravel.com/inertia"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type UpdatePassword struct {
	CurrentPassword string `json:"current_password"`
	Password        string `json:"password"`
}

func (UpdatePassword) Authorize(r *web.Request) error {
	return auth.Authenticated(r)
}

func (f *UpdatePassword) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.CurrentPassword, rule.Required, auth.CurrentPassword),
		rule.Field(&f.Password, rule.Required, rule.Min(8), hash.Password, rule.Confirmed),
	)
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[UpdatePassword]()
	if err != nil {
		return web.Fail(err)
	}

	if err := auth.UpdatePassword(r, form.Password); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "Password updated.")

	return web.Back()
}
```

表单的 [`Authorize`](/go/docs/0.x/validation#authorizing-the-request) 方法会在表单验证之前将访客重定向至登录页面，而 `hash.Password` 会确保密码长度保持在 bcrypt 可[读取](/go/docs/0.x/hashing#password-length)的范围内。

修改密码会将用户从所有其他会话和“记住我” Cookie 中登出，包括攻击者正在使用的任何会话。只要存储的哈希发生变化就会触发这一机制，即使你是通过其他方式（例如通过命令）存储新哈希也是如此。

<a id="stateless-authentication" name="stateless-authentication"></a>
## 无状态认证

API 客户端（如移动应用或其他服务器）通常使用 Bearer 令牌、API 密钥请求头或签名凭据（而非会话 Cookie）对每次请求进行身份验证。要对这些无状态请求进行认证，请编写一个请求守卫（request guard）。请求守卫是一个检查传入请求并返回匹配用户的函数；当请求无法通过认证时，则返回 `nil`。

请存储每个 API 令牌的哈希，而不是 API 令牌本身，这样即使数据库泄露，也不会泄露可用的令牌。对于较长的随机令牌来说，SHA-256 哈希已经足够安全，而且与 bcrypt 哈希不同，数据库可以直接根据它来查找对应记录。例如，假设你的 `users` 表中有一个保存 SHA-256 哈希的 `api_token` 列。下面这个位于 `handlers/apitokens/apitokens.go` 的守卫会从 `Authorization: Bearer` 请求头中读取 API 令牌：

```go
package apitokens

import (
	"crypto/sha256"
	"encoding/hex"

	"go.laravel.com/auth"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func User(r *web.Request) (*models.User, error) {
	token := r.BearerToken()
	if token == "" {
		return nil, nil
	}
	sum := sha256.Sum256([]byte(token))

	user, err := model.Query[models.User]().Where("api_token", "=", hex.EncodeToString(sum[:])).First(r)

	return auth.Found(&user, err)
}
```

要使用该守卫保护路由，请使用 `auth.Via`，它会在每次请求时运行该守卫：

```go
func API(route *routing.Router, cfg *config.Config) {
	route.Middleware(auth.Via(apitokens.User)).Get("/me", users.Me)
}
```

如果守卫返回 nil，该请求将收到 `Authenticate` 返回给访客的响应：在 API 路由上返回 `401`。否则，`r.User`、`auth.Can` 及其他函数会在你的处理器中返回该守卫所对应的用户：

```go
func Me(r *web.Request) *web.Response {
	return web.JSON(r.User[models.User]())
}
```

请求守卫不需要会话，因此它适用于 `api` 路由组中的路由。由于这些路由上没有会话，`Attempt`、`Login`、`Logout` 和 `UpdatePassword` 在这些路由上都会返回错误。

<a id="testing" name="testing"></a>
## 测试

要以已登录用户的身份发送测试请求，请在测试客户端上使用 `ActingAs`：

```go
package feature_test

import (
	"testing"

	"app/database/factories"
	"app/tests"
)

func TestTheDashboardGreetsTheUser(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)

	client.ActingAs(&user).Get("/dashboard").AssertOK().AssertSee("Hello, " + user.Name)
}
```

`ActingAs` 同样适用于受[请求守卫](#stateless-authentication)保护的路由，并且不会实际运行该守卫。

新应用中的 [`User` 工厂](/go/docs/0.x/factories) 会创建一个密码为 `password` 的用户。要测试登录过程本身，请使用工厂创建一个用户，并将其凭据发送到你的登录路由。测试客户端会保留响应中的 Cookie 以及随之关联的会话，供下一次请求使用：

```go
import "net/url"

func TestUsersCanLogIn(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)

	client.Post("/login", url.Values{"email": {user.Email}, "password": {"password"}}).
		AssertRedirect("/dashboard").
		AssertAuthenticatedAs(&user)

	client.Get("/dashboard").AssertOK()
}
```

`AssertAuthenticated` 用于在请求完成后检查会话中是否存在已登录用户，`AssertAuthenticatedAs(&user)` 用于检查具体是哪个用户，而 `AssertGuest` 用于检查会话中没有任何已登录用户（例如登录失败后）。要检查登录是否记住了用户，请使用 `AssertCookiePresent("remember_web")`。

> [!NOTE]
> 这些认证断言会读取会话，而 `ActingAs` 在登录用户时并不使用会话。除非处理器本身执行了用户登录，否则使用 `ActingAs` 发送的请求在这些断言中会被视为访客。
