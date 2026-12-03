# 哈希

- [简介](#introduction)
- [配置](#configuration)
- [基本用法](#basic-usage)
    - [哈希密码](#hashing-passwords)
    - [存储哈希值](#storing-hashes)
    - [验证密码是否与哈希值匹配](#verifying-that-a-password-matches-a-hash)
    - [判断密码是否需要重新哈希](#determining-if-a-password-needs-to-be-rehashed)

<a id="introduction" name="introduction"></a>
## 简介

`hash` 包使用 bcrypt 对用户密码进行哈希处理。Bcrypt 是处理密码的绝佳选择，因为你可以调节生成哈希的耗时，并随着硬件性能的提升而提高计算成本。在对密码进行哈希时，越慢越好：每次猜测耗时越长，攻击者破解被盗哈希所需的时间就越长。

在大多数应用中，你不需要经常直接调用 `hash` 包。[身份验证](/go/docs/0.x/authentication) 会在用户登录时校验密码哈希、自动对其进行升级，并在用户更改密码时对新密码进行哈希处理。当你自行创建用户时（例如在注册处理器或数据填充器中），可以自己调用 `hash.Make`。

<a id="configuration" name="configuration"></a>
## 配置

默认情况下，Laravel 使用 12 轮 bcrypt 对密码进行哈希处理，这对大多数应用来说已经足够。你可以通过 `BCRYPT_ROUNDS` 更改工作因子。每增加一轮，生成哈希所需的时间就会翻倍：

```ini
BCRYPT_ROUNDS=12
```

使用 [`laraveltest.New`](/go/docs/0.x/testing#configuring-your-tests) 的测试（新应用中的测试均采用此方式）会自动使用 4 轮进行哈希，以保持测试高速运行。

<a id="basic-usage" name="basic-usage"></a>
## 基本用法

<a id="hashing-passwords" name="hashing-passwords"></a>
### 哈希密码

你可以通过调用 `hash.Make` 并传入上下文（Context）和密码来对密码进行哈希处理。它会使用 `BCRYPT_ROUNDS` 设置的轮数进行哈希，并返回用于存储在你的用户表中的哈希值。下面的注册处理器会从表单中获取密码进行哈希处理，并创建用户：

```go
package registrations

import (
	"go.laravel.com/hash"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type SignUp struct {
	Name     string `json:"name"`
	Email    string `json:"email"`
	Password string `json:"password"`
}

func (f *SignUp) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
		rule.Field(&f.Email, rule.Required, rule.Email),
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

	return web.Redirect("/login")
}
```

处理器会传入 `r`。[数据填充器](/go/docs/0.x/seeding)、[命令](/go/docs/0.x/console)或[队列任务](/go/docs/0.x/queues)则会传入它们接收到的 `ctx`：`hash.Make(ctx, "password")`。

<a id="password-length" name="password-length"></a>
#### 密码长度

Bcrypt 仅使用密码的前 72 个字节，因此 `Make` 会拒绝超过此长度的密码并返回 `hash.ErrTooLong`，这会响应一个 `422` 错误页面，而不是将用户重定向回表单。请像上面的注册表单那样，为密码字段设置 `hash.Password` 规则。这样一来，过长的密码会触发验证失败，用户会在密码字段上看到“The password field must not be greater than 72 bytes.”提示。

使用 `rule.Max(72)` 是不够的，因为它统计的是字符数，而 ASCII 之外的字符会占用超过一个字节。例如，由 25 个日文字符组成的密码短语可以通过 `rule.Max(72)` 验证，但它实际上占用了 75 个字节。

<a id="storing-hashes" name="storing-hashes"></a>
### 存储哈希值

将哈希值存储在用户模型的 `string` 字段中，并为该字段添加 `json:"-"` 标签。新应用中位于 `models/user.go` 的 `User` 模型已经这样做了。下面是省略了其他字段后的示例：

```go
package models

type User struct {
	ID       int64  `json:"id"`
	Name     string `json:"name"`
	Email    string `json:"email"`
	Password string `json:"-"`
}
```

`json:"-"` 标签可以将哈希值排除在所有包含该用户的 Inertia 页面和 JSON 响应之外。如果没有这个标签，这些响应会将用户的密码哈希发送给浏览器，因此请务必在所有保存哈希值的字段上保留该标签。

<a id="verifying-that-a-password-matches-a-hash" name="verifying-that-a-password-matches-a-hash"></a>
### 验证密码是否与哈希值匹配

`hash.Check` 用于验证明文密码（例如来自表单的密码）是否与用户存储的哈希值匹配。对于错误的密码或无法读取的哈希值，它会返回 `false`：

```go
import "go.laravel.com/hash"

if hash.Check(form.Password, user.Password) {
	// The passwords match...
}
```

要让用户登录，请改用 [`auth.Attempt`](/go/docs/0.x/authentication#attempting-a-login)。它会为你校验密码，并且无论账号是否存在，验证失败所花费的时间都相同。

<a id="determining-if-a-password-needs-to-be-rehashed" name="determining-if-a-password-needs-to-be-rehashed"></a>
### 判断密码是否需要重新哈希

当你提高 `BCRYPT_ROUNDS` 的值时，数据库中已有的哈希值仍会保留其原有的轮数。对于未使用当前设置的轮数生成的哈希，`hash.NeedsRehash` 会返回 `true`。你可以在 `Check` 验证通过后、手中仍有明文密码时，立即对密码重新进行哈希处理：

```go
import (
	"go.laravel.com/db"
	"go.laravel.com/hash"
	"go.laravel.com/model"
	"go.laravel.com/web"
)

if hash.Check(form.Password, user.Password) {
	if hash.NeedsRehash(r, user.Password) {
		hashed, err := hash.Make(r, form.Password)
		if err != nil {
			return web.Fail(err)
		}

		if err := model.Update(r, &user, db.Values{"password": hashed}); err != nil {
			return web.Fail(err)
		}
	}

	// Log the user in...
}
```

`auth.Attempt` 会自动为你完成这一步，因此在你提高 `BCRYPT_ROUNDS` 后，每位用户的哈希都会在下次登录时自动升级。生成新的哈希还会将用户从其[其他设备](/go/docs/0.x/authentication#changing-a-password)上退出登录，因此提高轮数会使每位用户在其他设备上退出登录一次。
