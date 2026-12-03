# 重置密码

- [简介](#introduction)
- [准备应用程序](#preparing-your-application)
- [路由](#routing)
- [发送重置链接](#sending-reset-links)
- [重置密码](#resetting-the-password)
    - [重置后登录用户](#logging-the-user-in-after-a-reset)
    - [在显示表单前检查链接](#checking-a-link-before-showing-the-form)
- [自定义重置邮件](#customizing-the-reset-email)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了密码重置支持，可用于创建和验证重置令牌、通过邮件发送重置链接以及更新哈希密码，同时将路由和表单的控制权保留在你的应用程序手中。

在开始之前，请先设置好[用户认证](/go/docs/0.x/authentication)，以便用户能够登录。

<a id="preparing-your-application" name="preparing-your-application"></a>
## 准备应用程序

Laravel 通过你的[邮件发送器](/go/docs/0.x/mail)将密码重置邮件发送到 `User` 模型的 `MailAddress` 方法所返回的地址。按照邮件指南中[收件人](/go/docs/0.x/mail#recipients)一节的说明，在 `models/user.go` 中将该方法添加到你的 `User` 模型：

```go
func (u User) MailAddress() mail.Address {
	return mail.Address{Name: u.Name, Email: u.Email}
}
```

重置邮件会被[放入队列](/go/docs/0.x/mail#queueing-mail)发送，这样响应无需等待邮件服务商完成处理；这意味着必须有一个[队列工作进程](/go/docs/0.x/queues#running-the-worker)正在运行才能投递这些邮件。

Laravel 将重置令牌保存在你的默认[缓存](/go/docs/0.x/cache)存储中。当你运行多台服务器时，请使用所有服务器共享的存储（例如 `database` 或 `redis`），而不要使用 `memory`。

重置链接以请求的主机名开头。在生产环境中，Laravel 仅响应 `APP_URL` 中配置的主机及其子域名的请求，因此伪造的 `Host` 请求头无法将链接指向其他站点。如果你同时还为其他域名提供服务，请将它们添加到你的[受信任主机](/go/docs/0.x/middleware#trusting-hosts)配置中。

<a id="routing" name="routing"></a>
## 路由

密码重置需要四个路由：两个用于显示忘记密码表单并发送重置链接，另两个用于显示重置密码表单并保存新密码。将它们添加到 `routes/web.go` 中，指向你自己编写的 `passwords` 包中的处理器，并置于 `RedirectIfAuthenticated` 中间件之后，该中间件会将已登录的用户重定向到其首页。

请将重置密码表单的路由命名为 `password.reset`，因为重置邮件中的链接会[指向该路由](/go/docs/0.x/authentication#naming-pages)。每个链接都会在路由的 `{token}` 参数中携带重置令牌，因此如果 `password.reset` 路由缺少该参数，应用程序将拒绝启动：

```go
import (
	"go.laravel.com/auth"
	"go.laravel.com/routing"

	"app/handlers/passwords"
)

route.Middleware(auth.RedirectIfAuthenticated{}).Group(func(route *routing.Router) {
	route.Get("/forgot-password", passwords.ShowForgotPassword)
	route.Post("/forgot-password", passwords.SendResetLink)
	route.Get("/reset-password/{token}", passwords.ShowResetPassword).Name("password.reset")
	route.Post("/reset-password", passwords.ResetPassword)
})
```

<a id="sending-reset-links" name="sending-reset-links"></a>
## 发送重置链接

你的忘记密码页面应显示一个包含 `email` 字段的表单。当用户提交表单时，验证该邮箱并将其传递给 `auth.SendResetLink`，该方法会向用户发送一封包含重置页面链接的邮件：

```go
package passwords

import (
	"go.laravel.com/auth"
	"go.laravel.com/inertia"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type ForgotPassword struct {
	Email string `json:"email"`
}

func (f *ForgotPassword) Rules() validation.Rules {
	return validation.For(f, rule.Field(&f.Email, rule.Required, rule.Email))
}

func ShowForgotPassword(r *web.Request) *web.Response {
	return inertia.Render("auth/ForgotPassword")
}

func SendResetLink(r *web.Request) *web.Response {
	form, err := r.Validate[ForgotPassword]()
	if err != nil {
		return web.Fail(err)
	}

	if err := auth.SendResetLink[models.User](r, form.Email); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "If that email has an account, we've sent it a reset link.")

	return web.Back()
}
```

处理器在重定向之前使用 `inertia.Flash` 闪存其状态，因此忘记密码页面会在其 `flash` 字段中收到该消息。如需了解更多信息，请参阅 Inertia 指南中的[闪存数据](/go/docs/0.x/inertia#flash-data)一节。

如果没有任何用户匹配该邮箱，`SendResetLink` 不会发送任何邮件并返回 `nil`，因此响应绝不会泄露账号是否存在。请在两种情况下保持状态提示消息完全一致。如果用户在 60 秒内再次请求重置链接，`SendResetLink` 会跳过发送；否则，新链接将替换之前的链接。

<a id="resetting-the-password" name="resetting-the-password"></a>
## 重置密码

邮件中的链接会打开你的 `password.reset` 路由。重置令牌通过 `{token}` 路由参数传入，邮箱地址则通过查询字符串传入，例如 `https://acme.test/reset-password/4Fq…?email=taylor%40laravel.com`。

你的重置密码页面应显示一个包含邮箱、新密码及其确认密码的表单，并将令牌放在一个隐藏字段中。当用户提交表单时，将表单的值传递给 `auth.ResetPassword`：

```go
package passwords

import (
	"go.laravel.com/auth"
	"go.laravel.com/hash"
	"go.laravel.com/inertia"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type NewPassword struct {
	Token    string `json:"token"`
	Email    string `json:"email"`
	Password string `json:"password"`
}

func (f *NewPassword) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Token, rule.Required),
		rule.Field(&f.Email, rule.Required, rule.Email),
		rule.Field(&f.Password, rule.Required, rule.Min(8), hash.Password, rule.Confirmed),
	)
}

func ShowResetPassword(r *web.Request) *web.Response {
	return inertia.Render("auth/ResetPassword", inertia.Props{
		"token": r.PathValue("token"),
		"email": r.URL.Query().Get("email"),
	})
}

func ResetPassword(r *web.Request) *web.Response {
	form, err := r.Validate[NewPassword]()
	if err != nil {
		return web.Fail(err)
	}

	if _, err := auth.ResetPassword[models.User](r, form.Email, form.Token, form.Password); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "status", "Your password has been reset.")

	return web.RedirectRoute("login")
}
```

请将邮箱字段设为只读，并添加 `autocomplete="username"` 属性，以便密码管理器为该账号保存新密码。

`ResetPassword` 会验证重置令牌、保存新密码并返回该用户。每个重置令牌均为一次性使用，有效期为 60 分钟。如果重置令牌无效或已过期，`ResetPassword` 会在 `email` 字段上返回一条消息为 "This password reset token is invalid." 的验证错误，因此请显示该字段的错误信息。与[更改密码](/go/docs/0.x/authentication#changing-a-password)一样，重置密码会将用户在所有设备上退出登录。

<a id="logging-the-user-in-after-a-reset" name="logging-the-user-in-after-a-reset"></a>
### 重置后登录用户

`ResetPassword` 不会自动登录用户。如果你想在重置后直接让用户登录，而不是将其跳转到登录页面，可以将 `ResetPassword` 返回的用户传递给 `auth.Login`：

```go
func ResetPassword(r *web.Request) *web.Response {
	form, err := r.Validate[NewPassword]()
	if err != nil {
		return web.Fail(err)
	}

	user, err := auth.ResetPassword[models.User](r, form.Email, form.Token, form.Password)
	if err != nil {
		return web.Fail(err)
	}

	if err := auth.Login(r, user, false); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("dashboard")
}
```

<a id="checking-a-link-before-showing-the-form" name="checking-a-link-before-showing-the-form"></a>
### 在显示表单前检查链接

用户可能会打开一个已过期或已使用过的链接。为了在用户输入新密码前提示他们，请在重置页面的处理器中调用 `auth.ValidateResetToken`。它会返回匹配的用户（或 `nil`），且不会消耗该重置令牌：

```go
func ShowResetPassword(r *web.Request) *web.Response {
	token, email := r.PathValue("token"), r.URL.Query().Get("email")

	user, err := auth.ValidateResetToken[models.User](r, email, token)
	if err != nil {
		return web.Fail(err)
	}
	if user == nil {
		return inertia.Render("auth/ResetLinkExpired")
	}

	return inertia.Render("auth/ResetPassword", inertia.Props{"token": token, "email": email})
}
```

<a id="customizing-the-reset-email" name="customizing-the-reset-email"></a>
## 自定义重置邮件

默认情况下，Laravel 使用内置的 `auth.ResetPasswordEmail` 邮件类发送密码重置链接，该邮件使用 "Reset your password" 作为主题，并通过 Laravel 的[邮件布局](/go/docs/0.x/mail#customizing-the-layout)进行渲染。

如果你想在不编写自定义邮件类的情况下修改邮件文案，可以指定 `auth` 命名空间和视图名称来运行 `vendor:publish`：

```shell
laravel vendor:publish auth reset-password
```

该命令会将 Laravel 的视图复制到 `resources/views/vendor/auth/reset-password.html`。根据你的品牌风格编辑该文件后，Laravel 在每次发送重置邮件时都会渲染你的副本。该视图会接收表示重置链接的 `.URL` 以及表示有效时长窗口的 `.Minutes`。

如需修改邮件主题，或发送你自己的[邮件类](/go/docs/0.x/mail#writing-mailables)（例如按用户名问候用户的 `mails.ResetPassword` 邮件），请调用 `auth.SendResetLinkWith` 来替代 `SendResetLink`。它会生成一个重置令牌，并将用户及其重置链接传递给你的函数，以便你可以将邮件放入队列。与 `SendResetLink` 一样，只有当该邮箱属于某个用户且该用户在最近一分钟内未曾请求过链接时，它才会调用你的函数：

```go
err := auth.SendResetLinkWith(
	r,
	form.Email,
	func(ctx context.Context, user *models.User, link string) error {
		return mail.To(user).Queue(ctx, mails.ResetPassword{Name: user.Name, Link: link})
	},
)
```

由于重置链接可用于更改用户密码，请勿将其记录到日志或未加密的存储中。请使用会加密队列邮件的 `mail.To(..).Queue(..)` 来将邮件放入队列，而不要直接将链接放入普通的[队列任务](/go/docs/0.x/queues)中。

<a id="testing" name="testing"></a>
## 测试

要测试密码重置流程，请为你的应用程序配置[邮件模拟](/go/docs/0.x/mail#testing)，从已入队的 `auth.ResetPasswordEmail` 邮件中的链接读取重置令牌，并使用该令牌提交重置表单：

```go
package feature_test

import (
	"net/url"
	"strings"
	"testing"

	"go.laravel.com/auth"
	"go.laravel.com/mailtest"

	"app/database/factories"
	"app/tests"
)

func TestUsersCanResetTheirPassword(t *testing.T) {
	client := tests.New(t)
	emails := mailtest.New(client)
	user := client.Create(factories.User)

	client.Post("/forgot-password", url.Values{"email": {user.Email}}).AssertRedirect("/")

	sent := emails.Queued[auth.ResetPasswordEmail]()
	link, _ := url.Parse(sent[0].Mailable.URL)
	token := strings.TrimPrefix(link.Path, "/reset-password/")

	client.Post("/reset-password", url.Values{
		"token":                 {token},
		"email":                 {user.Email},
		"password":              {"new-password"},
		"password_confirmation": {"new-password"},
	}).AssertRedirect("/login")
}
```
