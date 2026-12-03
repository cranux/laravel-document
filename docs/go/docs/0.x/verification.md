# 邮箱验证

- [简介](#introduction)
- [配置验证](#setting-up-verification)
- [发送验证链接](#sending-verification-links)
- [验证邮箱](#verifying-the-email)
- [要求已验证的邮箱](#requiring-a-verified-email)
- [修改用户邮箱](#changing-the-email)
- [自定义验证邮件](#customizing-the-verification-email)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

许多 Web 应用都要求用户在使用敏感功能或接收事务性邮件之前，先确认自己的邮箱地址。例如，一家商店可能会允许新用户立即浏览商品，但在允许其付款之前，会要求先完成邮箱地址验证。Laravel 可以向用户发送包含签名验证链接的邮件，在用户打开链接时校验该链接，并将未验证的用户拦截在你指定的路由之外，同时你的应用依然完全掌控路由和页面。

在开始之前，请先配置[用户认证](/go/docs/0.x/authentication)，以便用户能够登录。

<a id="setting-up-verification" name="setting-up-verification"></a>
## 配置验证

Laravel 会从 `User` 模型的 `Email` 字段读取用户的邮箱地址，从 `EmailVerifiedAt` 字段读取验证时间，并在用户完成验证时设置 `email_verified_at` 列。新建应用在 `models/user.go` 的 `User` 中已经包含了这两个字段，其 `users` 数据库迁移也会创建可为空的 `email_verified_at` 列：

```go
package models

import "time"

type User struct {
	ID              int64      `json:"id"`
	Email           string     `json:"email"`
	EmailVerifiedAt *time.Time `json:"email_verified_at"`
	// ...
}
```

Laravel 会通过[邮件](/go/docs/0.x/mail)系统向你的 `User` 模型的 `MailAddress` 方法所返回的地址发送验证链接。请按照邮件指南中关于[收件人](/go/docs/0.x/mail#recipients)一节的说明，在 `models/user.go` 中为你的 `User` 模型添加该方法：

```go
func (u User) MailAddress() mail.Address {
	return mail.Address{Name: u.Name, Email: u.Email}
}
```

邮箱验证需要在 `routes/web.go` 中的 `Authenticate` 之后配置三个路由：一个提示用户检查收件箱的提醒页面、一个发送新验证邮件的路由，以及一个处理用户点击链接的路由。请为重发和验证路由加上限流，以防单个用户向自己的收件箱狂发邮件，并防止他人猜测链接。请为每个限流器分配各自的[令牌桶](/go/docs/0.x/rate-limiting#throttling-routes)，这样即使某个用户已经请求了六个新链接，依然可以打开最新的那个链接：

```go
import (
	"go.laravel.com/auth"
	"go.laravel.com/middleware"
	"go.laravel.com/routing"

	"app/handlers/verification"
)

route.Middleware(auth.Authenticate{}).Group(func(route *routing.Router) {
	route.Get("/email/verify", verification.Notice).Name("verification.notice")

	route.Post("/email/verification-notification", verification.Resend).
		Middleware(middleware.ThrottlePerMinute(6).WithBucket("verification-resend"))

	route.Get("/email/verify/{id}/{hash}", verification.Verify).Name("verification.verify").
		Middleware(middleware.ThrottlePerMinute(6).WithBucket("verification-verify"))
})
```

Laravel 通过路由[名称](/go/docs/0.x/authentication#naming-pages)来查找提醒页面和验证路由，因此请将它们分别命名为 `verification.notice` 和 `verification.verify`。每个验证链接都会在 `{id}` 和 `{hash}` 参数中携带用户的 ID 及其邮箱地址的哈希值，因此 `verification.verify` 路由需要同时包含这两个参数。如果缺少其中任意一个，应用将拒绝启动并报告缺失的参数。

<a id="sending-verification-links" name="sending-verification-links"></a>
## 发送验证链接

用户注册后，将新用户传给 `auth.SendVerificationLink` 即可立即发送第一个验证链接。下面这个注册处理器会创建用户、为其登录并发送链接：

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

	if err := auth.SendVerificationLink(r, &user); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("dashboard")
}
```

`SendVerificationLink` 会将一封包含有效期为 60 分钟的签名链接的 `auth.VerificationEmail` [加入队列](/go/docs/0.x/mail#queueing-mail)，这样请求无需等待邮件服务商响应，而是由工作进程负责发送。如果用户的邮箱已经验证过，该方法不会执行任何操作。

邮件可能会丢失，链接也可能会过期，因此提醒页面上有一个请求新链接的表单，它会将请求提交到 `Resend` 处理器。如果用户已经验证过邮箱（例如在另一个标签页中完成了验证），这两个处理器都会将用户重定向到他们原本想访问的页面：

```go
package verification

import (
	"go.laravel.com/auth"
	"go.laravel.com/inertia"
	"go.laravel.com/web"

	"app/models"
)

func Notice(r *web.Request) *web.Response {
	user := r.User[models.User]()
	if user.EmailVerifiedAt != nil {
		return auth.RedirectIntended("/dashboard")
	}

	return inertia.Render("auth/VerifyEmail", inertia.Props{"email": user.Email})
}

func Resend(r *web.Request) *web.Response {
	user := r.User[models.User]()
	if user.EmailVerifiedAt != nil {
		return auth.RedirectIntended("/dashboard")
	}

	if err := auth.SendVerificationLink(r, user); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "We've sent you a new verification link.")

	return web.Back()
}
```

Inertia 页面会在其 `flash` 字段中接收闪存消息，因此 `Resend` 会在重定向之前使用 [`inertia.Flash`](/go/docs/0.x/inertia#flash-data) 闪存状态消息。

<a id="verifying-the-email" name="verifying-the-email"></a>
## 验证邮箱

当用户打开该链接时，会运行你的 `verification.verify` 路由的处理器。请在其中调用 `auth.VerifyEmail`：

```go
func Verify(r *web.Request) *web.Response {
	if _, err := auth.VerifyEmail[models.User](r); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "Your email is verified.")

	return auth.RedirectIntended("/dashboard")
}
```

`VerifyEmail` 会检查该链接未被篡改且未过期，并且确认它是 Laravel 发送给当前已登录用户当前邮箱地址的链接。然后，它会将用户的 `email_verified_at` 设置为当前时间，并返回该用户。同一用户两次打开相同的链接会得到相同的结果。

`VerifyEmail` 会在以下三种情况下拒绝无效请求：

- 访客会先前往登录页面，登录后 [`RedirectIntended`](/go/docs/0.x/authentication#attempting-a-login) 会将其带回该验证链接。
- 已过期或被篡改的链接会返回包装了 [`urls.ErrExpired` 或 `urls.ErrInvalidSignature`](/go/docs/0.x/urls#responding-to-invalid-signed-routes) 的 `403` 响应。
- Laravel 发送给其他用户，或发送给该用户已不再使用的邮箱地址的链接，会返回 `auth.ErrInvalidVerificationLink`，即提示“This verification link is invalid.”的 `403` 响应。

如果你不想为过期或无效的链接显示 `403` 错误页面，也可以直接在处理器内部使用 `errors.Is` 检查该错误，并携带一条状态消息将用户送回提醒页面：

```go
import (
	"errors"

	"go.laravel.com/auth"
	"go.laravel.com/inertia"
	"go.laravel.com/urls"
	"go.laravel.com/web"

	"app/models"
)

func Verify(r *web.Request) *web.Response {
	_, err := auth.VerifyEmail[models.User](r)
	switch {
	case errors.Is(err, urls.ErrExpired), errors.Is(err, urls.ErrInvalidSignature),
		errors.Is(err, auth.ErrInvalidVerificationLink):
		inertia.Flash(
			r,
			"status",
			"That verification link has expired or is invalid. Please request a new one.",
		)

		return web.RedirectRoute("verification.notice")
	case err != nil:
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "Your email is verified.")

	return auth.RedirectIntended("/dashboard")
}
```

你也可以通过[自行渲染错误](/go/docs/0.x/errors#rendering-errors)来为所有路由统一处理这些错误。

<a id="requiring-a-verified-email" name="requiring-a-verified-email"></a>
## 要求已验证的邮箱

某些页面（例如账单页面）应当在用户验证邮箱之后才允许访问。`auth.RequireVerifiedEmail` 中间件仅允许已验证邮箱的用户通过。由于它需要已登录的用户，请将其放在 `Authenticate` 之后：

```go
route.Middleware(auth.Authenticate{}, auth.RequireVerifiedEmail{}).Group(func(route *routing.Router) {
	route.Get("/billing", billing.Show)
})
```

`RequireVerifiedEmail` 会将未验证的用户重定向到你的 `verification.notice` 页面。一旦他们打开验证链接，`Verify` 处理器中的 `RedirectIntended` 就会将他们送回最初请求的页面。对于期望返回 JSON 的请求，则会返回 `403` 响应。

要在你自己的代码中检查用户是否已验证邮箱，请检查其 `EmailVerifiedAt` 字段：

```go
if user.EmailVerifiedAt == nil {
	// ...
}
```

<a id="changing-the-email" name="changing-the-email"></a>
## 修改用户邮箱

每当用户修改邮箱地址时，请在同一次更新中清除 `email_verified_at`，并向新地址发送新的验证链接：

```go
package profile

import (
	"go.laravel.com/auth"
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type UpdateEmail struct {
	Email string `json:"email" transform:"lowercase"`
}

func (f *UpdateEmail) Rules(r *web.Request) (validation.Rules, error) {
	return validation.For(f,
		rule.Field(&f.Email,
			rule.Required,
			rule.Email,
			model.Unique[models.User]().Ignore(r.User[models.User]()),
		),
	), nil
}

func UpdateEmailAddress(r *web.Request) *web.Response {
	form, err := r.Validate[UpdateEmail]()
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	if err := model.Update(r, user, db.Values{
		"email":             form.Email,
		"email_verified_at": nil,
	}); err != nil {
		return web.Fail(err)
	}

	if err := auth.SendVerificationLink(r, user); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

`model.Update` 还会同步更新该用户的 `Email` 和 `EmailVerifiedAt` 字段，因此 `SendVerificationLink` 会识别到该用户尚未验证，并将链接发送到新地址。此前发送到旧地址的任何链接都会立即失效，因为每个链接都是基于用户当前的邮箱地址进行哈希计算的。

<a id="customizing-the-verification-email" name="customizing-the-verification-email"></a>
## 自定义验证邮件

默认情况下，Laravel 使用 `auth.VerificationEmail` 可邮寄对象（mailable）发送验证链接，其邮件主题为“Verify your email address”，并使用 Laravel 的[邮件组件](/go/docs/0.x/mail#mail-components)进行渲染。

如果你不想自己编写可邮寄对象，而只想修改邮件文案（例如添加一行说明完成验证后可以解锁哪些功能），可以使用 `vendor:publish` 将 Laravel 的 `auth::verify-email` 视图复制到你的应用中：

```shell
laravel vendor:publish auth verify-email
```

该命令会生成 `resources/views/vendor/auth/verify-email.html`。你可以编辑该文件以契合你的品牌风格，之后每当 Laravel 发送验证邮件时，都会渲染你修改后的副本。该视图会以 `.URL` 接收签名链接，并以 `.Minutes` 接收链接的有效分钟数：

```html
{{template "mail::layout" .}}

{{define "content"}}
<h1>Welcome to {{config.App.Name}}!</h1>
<p>Confirm your email address to start your free trial.</p>
{{template "mail::button" (dict "Label" "Confirm my email" "URL" .URL)}}
<p>This link expires in {{.Minutes}} minutes.</p>
{{end}}
```

要发送你自己编写的[可邮寄对象](/go/docs/0.x/mail#writing-mailables)（例如使用自定义主题的邮件），请在原本调用 `SendVerificationLink` 的地方改为调用 `auth.SendVerificationLinkWith`。它接受一个接收用户及签名链接的函数。下面的 `VerifyYourEmail` 可邮寄对象会按姓名向用户问候，并渲染 `resources/views/mails/verify-your-email.html`：

```go
import (
	"context"

	"go.laravel.com/auth"
	"go.laravel.com/inertia"
	"go.laravel.com/mail"
	"go.laravel.com/web"

	"app/models"
)

type VerifyYourEmail struct {
	Name string
	URL  string
}

func (m VerifyYourEmail) Build() mail.Message {
	return mail.Message{
		Subject: "Confirm your email address",
		View:    "mails.verify-your-email",
		Data:    m,
	}
}

func Resend(r *web.Request) *web.Response {
	user := r.User[models.User]()
	if user.EmailVerifiedAt != nil {
		return auth.RedirectIntended("/dashboard")
	}

	err := auth.SendVerificationLinkWith(
		r,
		user,
		func(ctx context.Context, user *models.User, link string) error {
			return mail.To(user).Queue(ctx, VerifyYourEmail{Name: user.Name, URL: link})
		},
	)
	if err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "We've sent you a new verification link.")

	return web.Back()
}
```

与 `SendVerificationLink` 一样，`SendVerificationLinkWith` 也只会对尚未验证邮箱的用户调用你的函数。如果你无论用户是否已验证都想将链接放入其他邮件中（例如欢迎邮件），请调用 `auth.VerificationLink(r, user)`，它会直接返回该链接。

<a id="testing" name="testing"></a>
## 测试

要测试邮箱验证，请为你的应用配置一个[邮件伪造（mail fake）](/go/docs/0.x/mail#testing)，从已入队的 `auth.VerificationEmail` 中读取签名 `URL`，然后以该用户的身份访问它：

```go
package feature_test

import (
	"net/url"
	"testing"

	"go.laravel.com/auth"
	"go.laravel.com/mailtest"

	"app/database/factories"
	"app/tests"
)

func TestUsersCanVerifyTheirEmail(t *testing.T) {
	client := tests.New(t)
	emails := mailtest.New(client)
	user := client.Create(factories.User.State(factories.Unverified))

	client.ActingAs(&user).Post("/email/verification-notification", nil)

	sent := emails.Queued[auth.VerificationEmail]()
	if len(sent) != 1 {
		t.Fatalf("queued %d verification emails, want one", len(sent))
	}
	link, _ := url.Parse(sent[0].Mailable.URL)

	client.ActingAs(&user).Get(link.RequestURI()).AssertRedirect("/dashboard")
}
```

新建应用中的 `User` [工厂](/go/docs/0.x/factories)默认创建已验证邮箱的用户，因此在测试已验证用户时可使用 `client.Create(factories.User)`，而在测试未验证账号时则使用 `factories.Unverified` 状态。
