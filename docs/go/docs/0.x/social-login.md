# 社交登录

- [简介](#introduction)
- [配置](#configuration)
    - [Google](#google)
    - [GitHub](#github)
    - [Microsoft](#microsoft)
- [准备 users 表](#preparing-your-users-table)
- [身份验证](#authentication)
    - [路由](#routing)
    - [登录用户](#logging-the-user-in)
    - [关联现有账号](#linking-existing-accounts)
    - [当用户取消登录时](#when-the-user-cancels)
    - [访问作用域与可选参数](#access-scopes-and-optional-parameters)
- [获取用户详细信息](#retrieving-user-details)
    - [限制仅允许所属组织登录](#restricting-logins-to-your-organization)
- [添加提供商](#adding-providers)
    - [从提供商 API 读取个人资料](#reading-profiles-from-the-providers-api)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

初次尝试使用你的应用的用户，可能不想再专门创建一个新密码。例如，一个 **Continue with Google** 按钮可以让他们直接使用已有账号注册，并在之后一键重新登录。`auth/social` 包允许用户使用 Google、GitHub 或 Microsoft 账号登录，你也可以[添加其他提供商](#adding-providers)，例如 GitLab、Okta 或 Keycloak。它会将用户重定向到提供商，校验返回的响应，并为你提供用户的 ID、姓名和邮箱地址。你可以自行决定要存储哪些信息，然后像处理其他登录方式一样，使用 [`auth.Login`](/go/docs/0.x/authentication#logging-in-a-user-you-already-have) 让用户登录。

由于社交登录会将每次登录的状态保存在 [session](/go/docs/0.x/session) 中，因此请将其路由添加到 `routes/web.go` 中，该文件里的路由会在 `web` 中间件组中运行。

<a id="configuration" name="configuration"></a>
## 配置

在用户能够通过某个提供商登录之前，请先在该提供商的开发者控制台中创建一个 OAuth 应用。控制台会为你提供客户端 ID（client ID）和客户端密钥（client secret），你需要将它们添加到 `.env` 文件中。只需添加你的应用所提供的登录提供商即可：

```ini
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

MICROSOFT_CLIENT_ID=
MICROSOFT_CLIENT_SECRET=
```

创建应用时，控制台还会要求填写回调 URL。这是用户在授权你的应用后，提供商将其重定向回来的地址。Laravel 默认期望应用主机上的 `/auth/{provider}/callback` 路径，例如 `https://example.com/auth/google/callback`。进行本地开发时，请一并注册 `http://localhost:8000/auth/google/callback`。

如需使用其他回调 URL，请将 `GOOGLE_REDIRECT_URI`、`GITHUB_REDIRECT_URI` 或 `MICROSOFT_REDIRECT_URI` 设置为你在提供商处注册的 URL，并为你的[回调路由](#routing)配置相同的路径。单独的路径会相对于当前请求的主机进行解析：

```ini
GOOGLE_REDIRECT_URI=/login/google/callback
```

<a id="google" name="google"></a>
### Google

在 [Google Cloud 控制台](https://console.cloud.google.com/apis/credentials)中，创建一个类型为 **Web application** 的 **OAuth client ID**，并在 **Authorized redirect URIs** 下添加你的回调 URL。

<a id="github" name="github"></a>
### GitHub

在你的 GitHub 设置中，打开 **Developer settings**，然后进入 **OAuth Apps** 并创建一个新应用。其中的 **Authorization callback URL** 即为你的回调 URL。

如果你的组织使用 GitHub Enterprise Server，请在企业实例上创建 OAuth 应用，并将 `GITHUB_URL` 设置为该实例的基础 URL。Laravel 会将登录请求重定向到该服务器，并从 `/api/v3` 读取用户资料：

```ini
GITHUB_URL=https://github.example.com
```

<a id="microsoft" name="microsoft"></a>
### Microsoft

在 Microsoft Entra 管理中心中，打开 **App registrations** 并注册一个新应用。将你的回调 URL 添加为 **Web** 重定向 URI，然后在 **Certificates & secrets** 下创建一个客户端密钥。

你选择的 **Supported account types** 必须与 `MICROSOFT_TENANT` 相匹配：

| `MICROSOFT_TENANT` | 允许登录的用户 |
| --- | --- |
| `common` | 任何拥有工作、学校或个人 Microsoft 账号的用户（默认值） |
| `organizations` | 任何拥有工作或学校账号的用户 |
| `consumers` | 任何拥有个人 Microsoft 账号的用户 |
| 租户 ID | 仅限该单一组织内的成员 |

在 **Token configuration** 下，将 `xms_edov` 可选声明添加到 ID 令牌中。该声明用于告知 Laravel 工作或学校账号的邮箱地址是否确实属于正在登录的用户。如果没有该声明，Laravel 会将这些地址报告为未验证状态，从而导致你的应用无法[将账号关联](#linking-existing-accounts)到现有用户。个人 Microsoft 账号不需要此声明。

<a id="preparing-your-users-table" name="preparing-your-users-table"></a>
## 准备 users 表

你的 `users` 表需要记录每个用户关联的提供商账号，因此请添加 `provider` 和 `provider_id` 列。通过提供商注册的用户没有密码，所以也请将 `password` 列设为可空。以下数据库迁移会修改新建应用时创建的 `users` 表：

```go
// database/migrations/2026_11_12_000000_add_social_login_to_users_table.go
package migrations

import (
	"context"

	"go.laravel.com/schema"
)

func addSocialLoginToUsersTable(ctx context.Context) error {
	return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
		table.String("password").Nullable().Change()
		table.String("provider").Nullable()
		table.String("provider_id").Nullable()

		table.Unique("provider", "provider_id")
	})
}
```

在 `database/migrations/migrations.go` 的 `All` 中列出该数据库迁移，位置放在创建该表的数据库迁移之后：

```go
{Name: "2026_11_12_000000_add_social_login_to_users_table", Run: addSocialLoginToUsersTable},
```

接着将这些字段添加到你的 `User` 模型中，并将密码字段设为指针类型，对于没有密码的用户其值为 `nil`。`social.Provider` 字段用于存储提供商名称，例如 `google` 或 `github`。请保留你已添加到模型中的任何方法，例如[密码重置](/go/docs/0.x/passwords)邮件所需的 `MailAddress` 方法：

```go
// models/user.go
package models

import (
	"time"

	"go.laravel.com/auth/social"
)

type User struct {
	ID              int64            `json:"id"`
	Name            string           `json:"name"`
	Email           string           `json:"email"`
	EmailVerifiedAt *time.Time       `json:"email_verified_at"`
	Password        *string          `json:"-"`
	RememberToken   *string          `json:"-"`
	Provider        *social.Provider `json:"provider"`
	ProviderID      *string          `json:"-"`
	CreatedAt       time.Time        `json:"created_at"`
	UpdatedAt       time.Time        `json:"updated_at"`
}
```

对于拥有密码的用户，你的登录表单依然可以正常使用。通过提供商注册的用户在通过[密码重置](/go/docs/0.x/passwords)设置密码之前，无法通过登录表单登录。

<a id="authentication" name="authentication"></a>
## 身份验证

<a id="routing" name="routing"></a>
### 路由

要使用提供商让用户登录，你需要两个路由：一个将用户发送到提供商，另一个在用户返回时接收他们。通过 `{provider}` 参数，只需一对路由即可服务所有提供商。请将它们与其他仅限访客访问的页面一起，添加到 `routes/web.go` 中的 [`RedirectIfAuthenticated`](/go/docs/0.x/authentication#pages-for-guests-only) 路由组里：

```go
// routes/web.go
package routes

import (
	"go.laravel.com/auth"
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/sociallogin"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Middleware(auth.RedirectIfAuthenticated{}).Group(func(route *routing.Router) {
		route.Get("/auth/{provider}/redirect", sociallogin.Redirect)
		route.Get("/auth/{provider}/callback", sociallogin.Callback)
	})
}
```

位于你自己的 `sociallogin` 包中的重定向处理器会将提供商名称传递给 `social.Redirect`，从而将用户发送到该提供商的登录页面：

```go
// handlers/sociallogin/sociallogin.go
package sociallogin

import (
	"go.laravel.com/auth/social"
	"go.laravel.com/web"
)

func Redirect(r *web.Request) *web.Response {
	return social.Redirect(r, social.Provider(r.PathValue("provider")))
}
```

`social.Redirect` 接受 `google`、`github`、`microsoft` 以及你[自行添加的提供商](#adding-providers)名称，因此 URL 中请求任何其他提供商名称都会返回 `404`。如果你尚未为某个提供商设置客户端 ID 和密钥，请求它时同样会返回 `404`，并在日志中输出警告，指明需要设置的环境变量名称。

在你的登录页面中，使用 Inertia 的 `<Link>` 或普通的 `<a>` 标签链接到该重定向路由。`social.Redirect` 会通知 Inertia 通过完整页面加载离开你的应用：

```tsx
import { Link } from "@inertiajs/react";

<Link href="/auth/google/redirect">Continue with Google</Link>
<Link href="/auth/microsoft/redirect">Continue with Microsoft</Link>
```

<a id="logging-the-user-in" name="logging-the-user-in"></a>
### 登录用户

当用户授权你的应用后，提供商会将他们发送回你的回调路由。在该路由中，`social.User` 会检查回调是否属于当前用户 session 发起的登录，然后向提供商查询用户身份。位于同一文件中的以下回调处理器会在用户首次访问时创建其账号并使其登录：

```go
package sociallogin

import (
	"cmp"
	"context"
	"database/sql"
	"errors"

	"go.laravel.com/auth"
	"go.laravel.com/auth/social"
	"go.laravel.com/date"
	"go.laravel.com/db"
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Callback(r *web.Request) *web.Response {
	profile, err := social.User(r, social.Provider(r.PathValue("provider")))
	if err != nil {
		return web.Fail(err)
	}

	user, err := findOrCreateUser(r, profile)
	if err != nil {
		return web.Fail(err)
	}
	if user == nil {
		inertia.Flash(r, "status", "We couldn't confirm your email address.")

		return web.Redirect("/login")
	}

	if err := auth.Login(r, user, true); err != nil {
		return web.Fail(err)
	}

	return auth.RedirectIntended("/dashboard")
}

func findOrCreateUser(ctx context.Context, profile *social.Profile) (*models.User, error) {
	linked, err := model.Query[models.User]().
		Where("provider", "=", profile.Provider).
		Where("provider_id", "=", profile.ID).
		First(ctx)
	if err == nil {
		return &linked, nil
	}
	if !errors.Is(err, sql.ErrNoRows) {
		return nil, err
	}

	email := profile.VerifiedEmail()
	if email == "" {
		return nil, nil
	}

	user, err := model.Query[models.User]().Where("email", "=", email).First(ctx)
	if errors.Is(err, sql.ErrNoRows) {
		now := date.Now(ctx)
		user = models.User{
			Name:            cmp.Or(profile.Name, email),
			Email:           email,
			EmailVerifiedAt: &now,
			Provider:        &profile.Provider,
			ProviderID:      &profile.ID,
		}

		return &user, model.Create(ctx, &user)
	}
	if err != nil {
		return nil, err
	}

	if user.EmailVerifiedAt == nil {
		values := db.Values{"password": nil, "email_verified_at": date.Now(ctx)}
		if err := model.Update(ctx, &user, values); err != nil {
			return nil, err
		}
	}
	if user.Provider == nil {
		values := db.Values{"provider": profile.Provider, "provider_id": profile.ID}
		if err := model.Update(ctx, &user, values); err != nil {
			return nil, err
		}
	}

	return &user, nil
}
```

该处理器会通过用户在提供商处的 ID 查找回访用户——即使用户在提供商处更改了邮箱地址，该 ID 也不会改变。务必始终优先通过 `profile.Provider` 和 `profile.ID` 查找用户，切勿仅凭邮箱地址查找。

由于提供商已确认新用户的邮箱地址，处理器会将其标记为已验证，因此用户不会收到[验证邮件](/go/docs/0.x/verification)。当提供商未返回已验证的地址时，`findOrCreateUser` 不会返回用户，处理器会附带一条提示消息将用户重定向回登录页面。处理器通过 [`inertia.Flash`](/go/docs/0.x/inertia#flash-data) 闪存该消息，以便登录页面能够接收到它。

<a id="linking-existing-accounts" name="linking-existing-accounts"></a>
### 关联现有账号

此前使用密码注册的用户，之后可能会点击 **Continue with Google**。上面的处理器会通过邮箱地址找到其账号，将其与 Google 账号关联，并让用户登录。

在关联一个你的应用从未验证过邮箱地址的账号之前，处理器会移除该账号的密码，并将该地址标记为已验证。否则，其他人可能会用别人的邮箱地址和自己设置的密码进行注册，并在该邮箱所有者关联其 Google 账号后，仍然继续使用该密码登录。移除密码同时还会注销所有使用该密码创建的 session 和记住登录（remember）Cookie。如果账号所有者希望设置密码，可以通过[密码重置](/go/docs/0.x/passwords)来设置。

仅使用 `VerifiedEmail` 返回的邮箱地址来关联账号。只有当提供商确认用户确实控制该地址时，它才会返回该地址。未验证的地址可能属于任何人。例如，任何 Microsoft 组织的管理员都可以将其旗下的某个账号设置为你用户的邮箱地址；若凭该地址关联账号，就会导致对方能够以你用户的身份登录。

如果你需要将该地址用于其他用途（例如联系邮箱），请读取 `profile.Email`。即使提供商尚未验证该地址，它也会包含该地址，而 `profile.EmailVerified` 则用于说明提供商是否已对其进行验证。

<a id="when-the-user-cancels" name="when-the-user-cancels"></a>
### 当用户取消登录时

当用户在提供商的授权同意界面点击拒绝时，`social.User` 会返回 `social.ErrDenied`。若直接将其传给 `web.Fail`，则会响应 `403`。大多数应用会在回调处理器中先检查该错误，并将用户送回登录页面：

```go
profile, err := social.User(r, social.Provider(r.PathValue("provider")))
if errors.Is(err, social.ErrDenied) {
	return web.Redirect("/login")
}
if err != nil {
	return web.Fail(err)
}
```

其余错误请传递给 `web.Fail`。对于不属于当前 session 所发起登录的回调（例如重新打开旧的回调 URL），`social.ErrInvalidState` 会返回 `403`。当提供商发生故障时，`*social.ProviderError` 会返回 `502`，并且 Laravel 会上报该错误，因此你可以在日志中找到具体原因。

<a id="access-scopes-and-optional-parameters" name="access-scopes-and-optional-parameters"></a>
### 访问作用域与可选参数

默认情况下，每个提供商都会请求用户的个人资料和邮箱地址。如需请求更多权限（例如访问用户的 GitHub 仓库），请传入相应作用域并调用 `social.RedirectWith`。这些作用域会追加到默认作用域中：

```go
func ConnectGitHub(r *web.Request) *web.Response {
	return social.RedirectWith(r, social.GitHub, social.Options{Scopes: []string{"repo"}})
}
```

部分提供商在重定向时还接受其他参数。例如，即使当前用户仅登录了一个账号，`prompt=select_account` 也会让 Google 和 Microsoft 显示账号选择器：

```go
return social.RedirectWith(r, social.Google, social.Options{
	Params: url.Values{"prompt": {"select_account"}},
})
```

不要将 `state`、`scope` 或 `redirect_uri` 放入 `Params` 中。社交登录会自行设置这些参数，若传入它们，`RedirectWith` 会发生 panic。请使用 `Scopes` 来请求作用域。

<a id="retrieving-user-details" name="retrieving-user-details"></a>
## 获取用户详细信息

`social.User` 会返回一个 `*social.Profile`。以下是它的各个字段：

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `Provider` | `social.Provider` | 用户登录所使用的提供商 |
| `ID` | `string` | 用户在提供商处的 ID，永不改变 |
| `Name` | `string` | 用户的全名 |
| `Nickname` | `string` | 用户的用户名，例如其 GitHub 用户名。Google 和 Microsoft 没有该字段 |
| `Email` | `string` | 邮箱地址，无论提供商是否已对其进行验证 |
| `EmailVerified` | `bool` | 提供商是否已验证用户拥有该 `Email` |
| `Avatar` | `string` | 用户头像图片的 URL。Microsoft 不会返回该字段 |
| `Token` | `social.Token` | 访问令牌，用于代表用户调用提供商的 API |
| `Raw` | `map[string]any` | 提供商返回的关于该用户的全部原始信息 |

提供商未返回的字段将为空。`Token` 字段中的 `social.Token` 在 `Access` 中保存访问令牌本身。当提供商返回对应信息时，其 `Refresh` 和 `ExpiresAt` 字段也会被设置，而 `Scopes` 则列出用户已授予的作用域。直接打印 `social.Token` 会隐藏访问令牌，但将其编码为 JSON 时不会隐藏。如果你之后需要调用提供商的 API，请将 `social.Token` 存储在[加密列](/go/docs/0.x/encryption#encrypted-lists-and-structs)中，这需要在数据库迁移中定义一个 `text` 列，例如 `table.Text("github_token").Nullable()`：

```go
// models/user.go
package models

import (
	"go.laravel.com/auth/social"
	"go.laravel.com/crypt"
)

type User struct {
	ID int64 `json:"id"`
	// ...
	GitHubToken *crypt.Encrypted[social.Token] `json:"-" db:"github_token"`
}
```

这里通过 `db` 标签指定了列名，因为该字段名转换为蛇形命名法（snake case）后会变成 `git_hub_token`。在回调中保存 `profile.Token`，随后每当需要通过 [HTTP 客户端](/go/docs/0.x/http-client)调用提供商的 API 时，读取该令牌的 `Access` 即可：

```go
// Store the encrypted token in your callback...
err := model.Update(r, user, db.Values{"github_token": profile.Token})

// Later, read the decrypted token to call the provider's API...
if user.GitHubToken != nil {
	repos, err := httpclient.Token(user.GitHubToken.Value.Access).
		Get(r, "https://api.github.com/user/repos")
}
```

对于提供商返回的其他任何信息，请在回调中读取 `Raw`。对于 Google 和 Microsoft，`Raw` 保存用户 ID 令牌的声明（claims）。对于 GitHub，它保存 GitHub 的 `/user` API 响应，其中包括用户所在的公司等信息：

```go
company, _ := profile.Raw["company"].(string)
```

<a id="restricting-logins-to-your-organization" name="restricting-logins-to-your-organization"></a>
### 限制仅允许所属组织登录

要仅允许你所在组织的 Microsoft 账号登录，请将 [`MICROSOFT_TENANT`](#microsoft) 设置为你的租户 ID。Microsoft 随后会拒绝其他所有人的登录请求。

Google 则需要在你的回调处理器中进行检查，位置紧接在 `social.User` 返回用户资料之后。Google Workspace 账号会在 `hd` 声明中携带其域名，而个人账号没有该声明：

```go
if profile.Provider == social.Google && profile.Raw["hd"] != "example.com" {
	return web.Abort(http.StatusForbidden)
}
```

你也可以在 [`Params`](#access-scopes-and-optional-parameters) 中传入 `"hd": {"example.com"}`，这样 Google 的账号选择器就只会提供你所在组织的账号。无论如何都请保留上述检查，因为任何人都可以从 URL 中移除该参数。
<a id="adding-providers" name="adding-providers"></a>
## 添加提供方

除了 Google、GitHub 和 Microsoft 之外，你还可以用自己选择的名称注册任意 OAuth 2.0 提供方，例如 GitLab、Okta 或 Keycloak。注册完成后，`social.Redirect`、`social.User` 和 `FakeSocial` 都会接受该提供方名称，并采用与内置提供方相同的 state 和 PKCE 验证，因此你的路由、回调处理器和测试都无需修改即可正常工作。请在提供方的开发者设置中将 `/auth/{provider}/callback` 注册为回调 URL，例如 `/auth/gitlab/callback`。

要添加提供方，请在 `bootstrap/app.go` 中选项的 `Register` 函数内注册一个 `social.OAuth2` 条目，并指定该提供方的授权 URL、令牌 URL 和用户信息 URL。从 `app.Env()` 读取配置会在测试中自动遵守 `.env.testing` 和 `laraveltest.Env`。例如，下面的代码注册了 GitLab，并允许你通过 `GITLAB_URL` 将其指向自托管的 GitLab 实例：

```go
// bootstrap/app.go
func Options() laravel.Options {
	return laravel.Options{
		Register: func(app *laravel.Registrar) error {
			gitlab := app.Env().String("GITLAB_URL", "https://gitlab.com")

			app.SocialProvider("gitlab", social.OAuth2{
				AuthorizeURL: gitlab + "/oauth/authorize",
				TokenURL:     gitlab + "/oauth/token",
				Scopes:       []string{"openid", "profile", "email"},
				ClientID:     app.Env().String("GITLAB_CLIENT_ID", ""),
				ClientSecret: app.Env().String("GITLAB_CLIENT_SECRET", ""),
				User:         social.UserInfo(gitlab + "/oauth/userinfo"),
			})

			return nil
		},
		// ...
	}
}
```

```ini
GITLAB_URL=https://gitlab.example.com
GITLAB_CLIENT_ID=
GITLAB_CLIENT_SECRET=
```

`social.UserInfo` 用于读取标准的 OpenID Connect 用户信息端点，GitLab、Okta、Keycloak 和 Auth0 等提供方均支持该标准。它会将 `sub` 映射为 `ID`，`preferred_username` 映射为 `Nickname`，`picture` 映射为 `Avatar`，并将 `name`、`email` 和 `email_verified` 映射为 `social.Profile` 上对应的字段。该端点返回的每个字段（例如 GitLab 的 `groups`）也都会保存在 `Raw` 中。请在 `Scopes` 中包含 `"openid"`，以便提供方返回标准的 OpenID Connect 声明（claims）。

如果某个提供方的 `ClientID` 为空，其对应的路由将返回 `404` 响应。若要在单次登录中请求额外的权限范围（scope），请将它们传递给 [`social.RedirectWith`](#access-scopes-and-optional-parameters)。

如果你要在[扩展包](/go/docs/0.x/packages)中分发某个提供方，请在扩展包的 `Register` 方法中使用 `app.SocialProvider("gitlab", provider)` 进行注册。在应用程序的 `Register` 函数中注册的提供方，优先级高于扩展包提供方以及 Laravel 内置的 `google`、`github` 和 `microsoft` 提供方。

> [!WARNING]
> `VerifiedEmail` 会信任提供方返回的 `email_verified` 字段。在由第三方管理的提供方（例如客户的 Okta 组织）上，由该管理员控制哪些邮箱地址会被标记为已验证。仅在信任提供方管理员的情况下，才应通过电子邮箱地址来[关联已有账号](#linking-existing-accounts)。

<a id="reading-profiles-from-the-providers-api" name="reading-profiles-from-the-providers-api"></a>
### 从提供方的 API 读取用户资料

部分 OAuth 2.0 提供方不会返回标准的 OpenID Connect 字段。例如，Discord 会在 `username` 中返回用户的用户名，并在 `verified` 中返回邮箱验证状态。对于这类提供方，请提供一个 `User` 函数，使用访问令牌来获取用户资料：

```go
// bootstrap/app.go
Register: func(app *laravel.Registrar) error {
	app.SocialProvider("discord", social.OAuth2{
		AuthorizeURL: "https://discord.com/oauth2/authorize",
		TokenURL:     "https://discord.com/api/oauth2/token",
		Scopes:       []string{"identify", "email"},
		ClientID:     app.Env().String("DISCORD_CLIENT_ID", ""),
		ClientSecret: app.Env().String("DISCORD_CLIENT_SECRET", ""),
		User:         sociallogin.DiscordUser,
	})

	return nil
},
```

`User` 函数使用 [HTTP 客户端](/go/docs/0.x/http-client)调用 Discord 的 API，并将响应映射为 `social.Profile`：

```go
// handlers/sociallogin/discord.go
package sociallogin

import (
	"context"

	"go.laravel.com/auth/social"
	"go.laravel.com/httpclient"
)

func DiscordUser(ctx context.Context, token social.Token) (*social.Profile, error) {
	res, err := httpclient.Token(token.Access).
		EnsureSuccessful().
		Get(ctx, "https://discord.com/api/users/@me")
	if err != nil {
		return nil, err
	}

	type discordUser struct {
		ID       string `json:"id"`
		Username string `json:"username"`
		Name     string `json:"global_name"`
		Email    string `json:"email"`
		Verified bool   `json:"verified"`
	}
	user, err := res.JSON[discordUser]()
	if err != nil {
		return nil, err
	}

	return &social.Profile{
		ID:            user.ID,
		Name:          user.Name,
		Nickname:      user.Username,
		Email:         user.Email,
		EmailVerified: user.Verified,
	}, nil
}
```

Laravel 会自动填充返回资料中的 `Provider` 和 `Token` 字段。如果你的 `User` 函数返回错误或空的 `ID`，登录将以 `*social.ProviderError` 失败并返回 `502` 响应。只有当提供方明确确认用户拥有该电子邮箱地址时，才应设置 `EmailVerified`，因为[关联已有账号](#linking-existing-accounts)依赖此字段。

<a id="testing" name="testing"></a>
## 测试

你的测试不应该真正登录到 Google。测试客户端的 `FakeSocial` 方法会返回一个客户端，使用该客户端通过指定提供方登录时会跳过真实的第三方流程。使用该客户端时，`social.Redirect` 会将用户重定向到一个模拟 URL，而 `social.User` 会直接返回你提供的用户资料，既不会请求提供方，也不会检查会话（session）：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/auth/social"
	"go.laravel.com/db"

	"app/tests"
)

func TestPeopleCanSignUpWithGoogle(t *testing.T) {
	client := tests.New(t)
	google := client.FakeSocial(social.Google, &social.Profile{
		ID:            "google-123",
		Name:          "Taylor Otwell",
		Email:         "taylor@laravel.com",
		EmailVerified: true,
	})

	google.Get("/auth/google/redirect").AssertRedirect("https://social.fake/google/authorize")
	google.Get("/auth/google/callback").AssertRedirect("/dashboard")

	client.Get("/dashboard").AssertOK()
	client.AssertDatabaseHas("users", db.Values{
		"email":       "taylor@laravel.com",
		"provider_id": "google-123",
	})
}
```

模拟客户端与 `client` 共享 Cookie，因此通过它登录的用户在后续 `client` 发起的请求中仍会保持登录状态。

模拟资料的 `Raw` 默认为 `nil`，因此读取该字段的代码（例如 [`hd` 检查](#restricting-logins-to-your-organization)）会找不到任何声明并拒绝该用户。你可以在 `Raw` 中为模拟资料提供提供方原本会发送的声明：

```go
google := client.FakeSocial(social.Google, &social.Profile{
	ID:            "google-123",
	Email:         "taylor@example.com",
	EmailVerified: true,
	Raw:           map[string]any{"hd": "example.com"},
})
```

要测试带着未验证电子邮箱地址进入的用户，请将 `EmailVerified` 保持为 false。要测试用户取消登录的情况，请使用 `FakeSocialDenied`。以下测试预期触发来自[当用户取消时](#when-the-user-cancels)的回调，将用户送回登录页面：

```go
client.FakeSocialDenied(social.Microsoft).Get("/auth/microsoft/callback").AssertRedirect("/login")
```
