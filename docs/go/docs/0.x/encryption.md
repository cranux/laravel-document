# 加密

- [简介](#introduction)
- [配置](#configuration)
    - [轮换加密密钥](#rotating-your-encryption-key)
- [使用加密器](#using-the-encrypter)
    - [加密值](#encrypting-a-value)
    - [解密值](#decrypting-a-value)
    - [加密其他类型](#encrypting-other-types)
- [加密模型列](#encrypting-model-columns)
    - [列表与结构体](#encrypted-lists-and-structs)
    - [查询加密列](#querying-encrypted-columns)
    - [使用新密钥重新加密列](#re-encrypting-columns)

<a id="introduction" name="introduction"></a>
## 简介

有时你需要存储稍后会读取回来的敏感信息，例如用户在其他服务上的 API 令牌。[哈希](/go/docs/0.x/hashing)并不适用，因为你无法从中还原出原始值。`crypt` 包使用 AES-256 对值进行加密，并使用消息认证码（MAC）为每个值签名，因此任何被篡改的值都无法通过解密。

Laravel 还会使用加密器来加密你的 [Cookie](/go/docs/0.x/cookies#cookies-and-encryption)（包括会话 Cookie），因此即使你从未亲自调用过该包，你的应用程序也依然依赖它。

<a id="configuration" name="configuration"></a>
## 配置

加密器使用 `.env` 文件中 `APP_KEY` 变量配置的密钥。当你[创建应用程序](/go/docs/0.x/installation#creating-your-application)时，Laravel CLI 会自动设置该密钥。如果你还没有 `.env` 文件（例如在将应用程序克隆到另一台机器后），请运行 `key:generate` 命令。它会基于 `.env.example` 创建 `.env` 并写入一个安全的随机密钥：

```shell
laravel key:generate
```

请妥善保管该密钥。任何拥有它的人都可以读取你加密的值、伪造你的 Cookie，并创建受你的应用程序信任的[签名 URL](/go/docs/0.x/urls#signed-urls)。

默认情况下，Laravel 使用 `AES-256-CBC` 进行加密。你可以通过 `APP_CIPHER` 选择 `AES-128-CBC`、`AES-128-GCM` 或 `AES-256-GCM`。请在生成 `APP_KEY` 之前先设置好加密算法，因为 AES-128 算法需要更短的密钥。之后再更改加密算法会导致此前所有已加密的内容都无法读取，即使你在 `APP_PREVIOUS_KEYS` 中列出了旧密钥也是如此。

<a id="rotating-your-encryption-key" name="rotating-your-encryption-key"></a>
### 轮换加密密钥

如果你更改了应用程序的密钥，所有已加密的 Cookie（包括会话 Cookie）都将变得无法读取，导致所有用户被退出登录。你使用旧密钥加密的其他任何内容也同样无法解密。

为了避免这种情况，请将你的旧密钥按逗号分隔，以原本在 `APP_KEY` 中设置的格式完整列出在 `APP_PREVIOUS_KEYS` 中：

```ini
APP_KEY=base64:J63qRTDLub5NuZvP+kb8YIorGS6qFYHKVo6u7179stY=
APP_PREVIOUS_KEYS=base64:2nLsGFGzyoae2ax3EF2Lyq/hH6QghBGLIq5uL+Gp8/w=
```

Laravel 始终使用当前密钥进行加密。而在解密时，它会先尝试当前密钥，然后再依次尝试每个旧密钥，这样你的用户就能保持登录状态，你已经发送出去的签名 URL 和密码重置链接也能继续有效。

要轮换密钥，请先将当前的 `APP_KEY` 复制到 `APP_PREVIOUS_KEYS` 中，然后再生成新密钥。由于 `key:generate` 默认会拒绝替换已设置的密钥，因此请传入 `--force`：

```shell
laravel key:generate --force
```

数据库中的值在被重新写入之前会一直保持使用旧密钥加密的状态，因此请将旧密钥保留在 `APP_PREVIOUS_KEYS` 中，直到你将这些行迁移到新密钥为止。如需了解具体做法，请参阅[使用新密钥重新加密列](#re-encrypting-columns)。

<a id="using-the-encrypter" name="using-the-encrypter"></a>
## 使用加密器

`crypt` 包提供了用于自行加密和解密字符串及其他值的函数。每个函数都会从你传入的上下文（Context）中查找密钥，因此处理器会传入 `r`，而任务或命令则会传入它接收到的 `ctx`。如果你希望 Laravel 自动为你加密和解密模型字段，请参阅[加密模型列](#encrypting-model-columns)。

<a id="encrypting-a-value" name="encrypting-a-value"></a>
### 加密值

你可以使用 `crypt.EncryptString` 加密字符串。假设你的 `users` 表有一个可空的 `github_token` 列，对应 `User` 模型上的 `*string` 字段，且你的设置页面允许用户粘贴 GitHub 令牌。下面这个位于已登录用户路由上的处理器会在存储 GitHub 令牌前将其加密：

```go
package settings

import (
	"go.laravel.com/crypt"
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type GitHubToken struct {
	Token string `json:"token"`
}

func (f *GitHubToken) Rules() validation.Rules {
	return validation.For(f, rule.Field(&f.Token, rule.Required))
}

func StoreGitHubToken(r *web.Request) *web.Response {
	form, err := r.Validate[GitHubToken]()
	if err != nil {
		return web.Fail(err)
	}

	githubToken, err := crypt.EncryptString(r, form.Token)
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	if err := model.Update(r, user, db.Values{"github_token": githubToken}); err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/settings")
}
```

<a id="decrypting-a-value" name="decrypting-a-value"></a>
### 解密值

你可以使用 `crypt.DecryptString` 解密一个值。当值无法解密时（例如被他人篡改，或者它是用你已不再拥有的密钥加密的），该方法会返回一个错误。下面这个处理器会解密上面那个处理器存储的令牌，并通过 [HTTP 客户端](/go/docs/0.x/http-client)使用它调用 GitHub API 来同步用户的仓库：

```go
import "go.laravel.com/httpclient"

func SyncRepositories(r *web.Request) *web.Response {
	user := r.User[models.User]()
	if user.GitHubToken == nil {
		return web.Redirect("/settings")
	}

	token, err := crypt.DecryptString(r, *user.GitHubToken)
	if err != nil {
		return web.Redirect("/settings").With("status", "Please connect your GitHub account again.")
	}

	if _, err := httpclient.Token(token).Get(r, "https://api.github.com/user/repos"); err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/repositories")
}
```

当你不需要单独处理失败情况时，可以将错误传给 `web.Fail`，这样请求会直接返回服务器错误。

<a id="encrypting-other-types" name="encrypting-other-types"></a>
### 加密其他类型

要加密非字符串类型的值（例如结构体），请使用 `crypt.Encrypt`。它可以加密任何能够编码为 JSON 的值，而 `crypt.Decrypt` 则会将其还原回你的类型。下面这个位于已登录用户路由上的[社交登录](/go/docs/0.x/social-login)回调，会将 GitHub 签发的令牌存储在同一个可空的 `github_token` 列中：

```go
package github

import (
	"go.laravel.com/auth/social"
	"go.laravel.com/crypt"
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Callback(r *web.Request) *web.Response {
	profile, err := social.User(r, social.GitHub)
	if err != nil {
		return web.Fail(err)
	}

	githubToken, err := crypt.Encrypt(r, profile.Token)
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	if err := model.Update(r, user, db.Values{"github_token": githubToken}); err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/repositories")
}
```

当你重新读取该列时，请在方括号中为 `crypt.Decrypt` 指定你加密时的类型：

```go
token, err := crypt.Decrypt[social.Token](r, *user.GitHubToken)
if err != nil {
	return web.Fail(err)
}

// Call GitHub with token.Access...
```

<a id="encrypting-model-columns" name="encrypting-model-columns"></a>
## 加密模型列

当你在[模型](/go/docs/0.x/models)上存储敏感值时（例如在设置页面中输入的第三方 API 令牌），可以将该字段声明为 `crypt.Encrypted[string]`。每当创建或更新操作写入该值时，Laravel 都会对其加密；每当查询加载该模型时，Laravel 都会对其解密。这样你的代码处理的是明文值，而数据库中保存的始终只有密文。

密文比它所加密的原始值更长，且长度不固定，因此请在数据库迁移中为该列指定 `text` 类型，例如 `table.Text("github_token").Nullable()`。然后在模型上声明该字段。指针用于表示可空列，因此没有令牌的用户对应的字段值为 `nil`：

```go
// models/user.go
package models

import "go.laravel.com/crypt"

type User struct {
	ID          int64                    `json:"id"`
	Name        string                   `json:"name"`
	GitHubToken *crypt.Encrypted[string] `json:"-" db:"github_token"`
}
```

`db` 标签指定了列名，因为该字段名转换为蛇形命名（snake case）后会变成 `git_hub_token`。

与[密码哈希](/go/docs/0.x/hashing#storing-hashes)类似，加密值不会出现在你的响应中。`Encrypted` 值在打印时会显示为 `Encrypted([redacted])`，并且拒绝被编码为 JSON；因此包含该模型的页面或 JSON 响应会报错失败，除非你为该字段加上 `json:"-"` 标签。如果某个响应确实需要明文值，请自行传递。

创建或更新操作接收明文值。例如，下面这个处理器会保存从设置表单提交的 API 令牌：

```go
package settings

import (
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type GitHubToken struct {
	Token string `json:"token"`
}

func (f *GitHubToken) Rules() validation.Rules {
	return validation.For(f, rule.Field(&f.Token, rule.Required))
}

func StoreGitHubToken(r *web.Request) *web.Response {
	form, err := r.Validate[GitHubToken]()
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	if err := model.Update(r, user, db.Values{"github_token": form.Token}); err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/settings")
}
```

若要自行设置该字段（例如在调用 `model.Create` 之前），请使用 `crypt.NewEncrypted` 包装明文值，如 `user.GitHubToken = new(crypt.NewEncrypted(token))`。

加载后的模型会将解密后的值保存在该字段的 `Value` 中，因此你可以将它传递给任何接收 `string` 的函数：

```go
import "go.laravel.com/httpclient"

func SyncRepositories(r *web.Request) *web.Response {
	user := r.User[models.User]()
	if user.GitHubToken == nil {
		return web.Redirect("/settings")
	}

	_, err := httpclient.Token(user.GitHubToken.Value).
		Get(r, "https://api.github.com/user/repos")
	if err != nil {
		return web.Fail(err)
	}

	// ...

	return web.Redirect("/repositories")
}
```

加载时会先使用你的当前密钥解密，然后再依次使用 `APP_PREVIOUS_KEYS` 中的每个密钥。如果没有任何密钥能解密该值（例如它是用你已不再拥有的密钥加密的），查询就会失败并返回一个指明该列名的错误。

<a id="encrypted-lists-and-structs" name="encrypted-lists-and-structs"></a>
### 列表与结构体

要加密列表或映射（map），请将字段声明为切片或映射的 `Encrypted` 类型，例如 `crypt.Encrypted[[]string]` 或 `crypt.Encrypted[map[string]string]`，Laravel 会加密其 JSON 表示。下面这个字段用于保存用户的双因素认证恢复码：

```go
RecoveryCodes *crypt.Encrypted[[]string] `json:"-"`
```

创建或更新操作接收明文切片，如 `db.Values{"recovery_codes": codes}`，而加载后的字段会将其保存在 `Value` 中，因此 `len(user.RecoveryCodes.Value)` 可以统计恢复码的数量。

要加密你自己的结构体，请像处理 JSON 列那样为其字段添加 `json` 标签。在这里，项目存储了每次部署后调用的 webhook 的 URL 和签名密钥：

```go
package models

import "go.laravel.com/crypt"

type DeployHook struct {
	URL    string `json:"url"`
	Secret string `json:"secret"`
}

type Project struct {
	ID         int64                        `json:"id"`
	DeployHook *crypt.Encrypted[DeployHook] `json:"-"`
}
```

更新操作接收明文结构体：

```go
hook := models.DeployHook{URL: url, Secret: secret}

if err := model.Update(r, &project, db.Values{"deploy_hook": hook}); err != nil {
	return web.Fail(err)
}
```

[社交登录](/go/docs/0.x/social-login)的 `social.Token` 类型也可以放在 `crypt.Encrypted[social.Token]` 中用于存储 OAuth 令牌。`crypt.Encrypted[string]` 会直接加密原始字符串，而其他类型则会先被编码为 JSON。

<a id="querying-encrypted-columns" name="querying-encrypted-columns"></a>
### 查询加密列

由于对同一个值加密两次会得到两个不同的密文，因此数据库无法根据加密值来查找行。诸如 `Where("github_token", "=", token)` 这样的条件不会匹配到任何行，不过 `WhereNull` 和 `WhereNotNull` 依然有效。当你需要根据某个敏感信息（例如客户端发送的 API 密钥）查找行时，请将其[哈希](/go/docs/0.x/authentication#stateless-authentication)存储在另一个带索引的列中，并改为查询该列。

<a id="re-encrypting-columns" name="re-encrypting-columns"></a>
### 使用新密钥重新加密列

在你[轮换加密密钥](#rotating-your-encryption-key)之后，数据库中的值在被重新写入之前会一直保持使用旧密钥加密的状态。`UsesPreviousKey` 会报告字段值是否是由旧密钥解密的。更新操作通常会跳过值未发生变化的列，但对于由旧密钥解密的字段，它总是会执行写入，因此赋入相同的值就会使用当前密钥重新对其进行加密。在从 `APP_PREVIOUS_KEYS` 中移除旧密钥之前，请先重新加密仍需要更新的行。例如，下面这个[命令](/go/docs/0.x/console#writing-commands)会将每个用户的 GitHub 令牌迁移到当前密钥：

```go
package commands

import (
	"context"

	"go.laravel.com/console"
	"go.laravel.com/db"
	"go.laravel.com/model"

	"app/models"
)

// ReencryptTokens encrypts every user's GitHub token with the current key.
type ReencryptTokens struct{}

func (*ReencryptTokens) Name() string { return "users:reencrypt-tokens" }

func (*ReencryptTokens) Description() string {
	return "Encrypt every user's GitHub token with the current key"
}

func (*ReencryptTokens) Run(ctx context.Context, c *console.Console) error {
	users := model.Query[models.User]().WhereNotNull("github_token")

	for user, err := range users.LazyByID(ctx, 100) {
		if err != nil {
			return err
		}
		if !user.GitHubToken.UsesPreviousKey() {
			continue
		}

		if err := model.Update(ctx, &user, db.Values{
			"github_token": user.GitHubToken.Value,
		}); err != nil {
			return err
		}
	}

	c.Success("Tokens re-encrypted.")

	return nil
}
```

按照控制台指南中[注册命令](/go/docs/0.x/console#registering-commands)一节的说明，将该命令添加到 `commands/commands.go` 的 `All` 列表中，然后在部署新密钥后运行它：

```shell
laravel users:reencrypt-tokens
```
