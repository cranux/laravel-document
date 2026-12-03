# 会话（Session）

- [简介](#introduction)
    - [配置](#configuration)
    - [数据库 Session 表](#the-database-session-table)
    - [Redis Session](#redis-sessions)
- [与 Session 交互](#interacting-with-the-session)
    - [获取数据](#retrieving-data)
    - [存储数据](#storing-data)
    - [闪存数据](#flash-data)
    - [删除数据](#deleting-data)
    - [重新生成 Session ID](#regenerating-the-session-id)
- [自定义 Session 存储](#session-stores-of-your-own)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

由于 HTTP 是无状态的，Session 提供了一种跨多个请求存储用户信息的方式。例如，Session 可以跟踪当前登录的用户、保存用户选择的配色主题，或者在重定向之间传递状态消息。

Laravel 的 `StartSession` 中间件会在你的处理器运行前加载 Session，并在运行后保存它。由于 `web` [中间件组](/go/docs/0.x/middleware#middleware-groups)包含 `StartSession`，因此 `routes/web.go` 中的每个路由都会自动拥有访问 Session 的权限。`api` 组中的路由是无状态的，不会启动 Session。

<a id="configuration" name="configuration"></a>
### 配置

`SESSION_DRIVER` 环境变量用于配置 Laravel 存储 Session 数据的位置。新应用默认使用 `database` 驱动，这对大多数应用来说都是合适的选择，因为每台服务器都可以共享相同的 Session，且部署时 Session 不会丢失。

Laravel 内置了多种 Session 驱动：

- `database` 将 Session 存储在数据库的[数据表](#the-database-session-table)中。
- `redis` 将 Session 存储在 [Redis / Valkey](#redis-sessions) 中。
- `file` 将 Session 存储在磁盘的 `storage/framework/sessions` 目录中。
- `cookie` 将 Session 存储在加密的 Cookie 中，无需服务端存储。当未设置 `SESSION_DRIVER` 时，它是默认驱动。
- `memory` 将 Session 存储在内存中，并在服务器重启时清除，非常适合用于测试。

在 `SESSION_LIFETIME` 分钟内没有活动后，Session 将会过期（默认为 120 分钟）。`cookie` 驱动始终会加密 Session 数据。如果需要同时加密其他驱动存储的 Session 数据，请设置 `SESSION_ENCRYPT=true`：

```ini
SESSION_DRIVER=database
SESSION_LIFETIME=120
SESSION_ENCRYPT=false
```

尽管默认设置适用于大多数应用，你仍可以使用以下环境变量来自定义 Session Cookie 本身：

| 环境变量 | 设置项 | 默认值 |
| --- | --- | --- |
| `SESSION_COOKIE` | Cookie 的名称 | 应用名称，如 `laravel_session` |
| `SESSION_DOMAIN` | Cookie 的 `Domain` 属性 | 无 |
| `SESSION_SECURE_COOKIE` | 是否仅通过 HTTPS 发送 Cookie | 当请求通过 HTTPS 到达时 |
| `SESSION_SAME_SITE` | Cookie 的 `SameSite` 属性 | `lax` |
| `SESSION_EXPIRE_ON_CLOSE` | 浏览器关闭时是否结束 Session | `false` |

只要 Session 体积保持较小，`cookie` 驱动就能很好地工作。浏览器会忽略大于 4 KB 的 Cookie，而这一限制包括表单提交失败后闪存的所有旧输入和验证错误信息，因此单个较长的文本字段就可能导致 Cookie 溢出。在调试模式和测试中，超出 Cookie 大小限制的 Session 会导致请求失败。如果遇到此限制，请减少在 Session 中存储的数据，或者切换到 `database` 或 `redis` 驱动。

<a id="the-database-session-table" name="the-database-session-table"></a>
### 数据库 Session 表

`database` 驱动将 Session 存储在 `sessions` 表中。新应用的初始数据库迁移中已经与 `users` 表一同包含了该表。如果你的应用尚未创建该表，请生成一个[数据库迁移](/go/docs/0.x/migrations)，`make:migration` 也会将其添加到 `database/migrations/migrations.go` 的 `All` 列表中：

```shell
laravel make:migration create_sessions_table
```

接着在数据库迁移中调用 `session.CreateTable(ctx)`，以创建 `database` 驱动所需的包含对应列的 `sessions` 表：

```go
// database/migrations/2026_01_01_000000_create_sessions_table.go
package migrations

import (
	"context"

	"go.laravel.com/session"
)

func createSessionsTable(ctx context.Context) error {
	return session.CreateTable(ctx)
}
```

如果你的用户使用 UUID 作为主键，请改用 `schema.Create` 创建表，并使用 `table.UUID("user_id")` 定义 `user_id`。表中的每一行都会记录该 Session 最近一次请求中已登录用户的 ID、IP 地址和 User-Agent，从而使你可以向用户展示活跃设备列表。

默认情况下，`database` 驱动使用你的默认[数据库连接](/go/docs/0.x/database#configuration)和名为 `sessions` 的表。如需使用[其他连接](/go/docs/0.x/database#using-more-than-one-database)或表名，请设置 `SESSION_CONNECTION` 或 `SESSION_TABLE`。

你无需调度定时清理任务，因为 Laravel 会使用[概率机制（Lottery）](/go/docs/0.x/lottery)在每 100 次请求中随机抽取 2 次自动删除过期记录。如需自定义此清理概率，请在 `bootstrap/app.go` 的选项 [`Configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)中设置 `cfg.Session.Lottery`：

```go
import (
	"go.laravel.com/config"
	"go.laravel.com/lottery"
)

func configure(cfg *config.Config, env *config.Env) {
	cfg.Session.Lottery = lottery.Odds(1, 50)
}
```

<a id="redis-sessions" name="redis-sessions"></a>
### Redis Session

如需将 Session 存储在 Redis 中，请在 `.env` 文件中选择 `redis` 驱动：

```ini
SESSION_DRIVER=redis
```

该驱动会使用读取 `REDIS_URL` 的 `default` [Redis 连接](/go/docs/0.x/redis#configuration)，或者使用 `SESSION_CONNECTION` 指定的连接。Redis 会自动过期空闲 Session，并且默认情况下 Session 使用与[缓存](/go/docs/0.x/cache#the-redis-store)不同的 Redis 数据库，因此清除缓存不会导致用户退出登录。

<a id="interacting-with-the-session" name="interacting-with-the-session"></a>
## 与 Session 交互

要在处理器中读取或写入 Session 数据，请在请求上调用 `r.Session()`：

```go
package settings

import (
	"fmt"

	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	theme, ok := r.Session().Value[string]("theme")
	if !ok {
		theme = "light"
	}

	return web.Text(fmt.Sprintf("You're using the %s theme", theme))
}
```

路由中间件也可以调用 `r.Session()`。在未运行 `StartSession` 的路由（例如 `api` 路由）上调用 `r.Session()` 会触发 panic，导致请求因服务器错误而失败。如果你的中间件可能运行在没有 Session 的路由上，请先检查 `r.HasSession()`。

> [!NOTE]
> Laravel 会在处理器返回之后、发送响应之前保存 Session。如果你返回的是[流式响应](/go/docs/0.x/responses#streamed-responses)，请在返回 `web.Stream` 之前于处理器中完成所有 Session 修改，因为 Laravel 是在保存 Session 之后才调用流函数的。

<a id="retrieving-data" name="retrieving-data"></a>
### 获取数据

`Value` 方法会从 Session 中获取一项数据，并将其转换为方括号中指定的类型。如果键不存在，或存储的值无法转换为目标类型，它的第二个返回值将为 `false`。你可以使用「点」语法来读取嵌套值：

```go
theme, ok := r.Session().Value[string]("settings.theme")

locale, ok := r.Session().Value[string]("settings.locale")
if !ok {
	locale = "en"
}
```

Session 以 JSON 格式存储数据，因此当你需要特定类型时应当使用 `Value` 方法。`Get` 方法会直接返回 JSON 解码后的结果（键不存在时返回 `nil`），所以你以 `int` 存储的数字通过 `Get` 取回时会变成 `float64`，而结构体则会变成 `map[string]any`：

```go
status := r.Session().Get("status")
```

要检查某个数据项是否存在且不为 `nil`，请使用 `Has`。要检查某个键是否存在（即使其值为 `nil`），请使用 `Exists`：

```go
if r.Session().Has("settings") {
	// ...
}

if r.Session().Exists("settings") {
	// ...
}
```

如需在获取指定类型数据项的同时将其从 Session 中移除，请使用 `Pull`。与 `Value` 类似，它会将存储的值转换为方括号中指定的类型，若键不存在或类型不匹配则返回 `false`。如需以 map 形式获取 Session 中所有数据项的副本，请使用 `All`：

```go
coupon, ok := r.Session().Pull[string]("coupon")

data := r.Session().All()
```

<a id="storing-data" name="storing-data"></a>
### 存储数据

要将数据项存入 Session，请调用 `Put` 并传入一个键以及任意可被 JSON 编码的值，例如字符串、数字、切片、map 或包含导出字段的结构体：

```go
r.Session().Put("theme", "dark")
```

你也可以使用「点」语法来存储嵌套值。Laravel 会自动创建嵌套的 JSON 对象，以便你之后通过 `Value` 将其读取回结构体中：

```go
type Settings struct {
	Theme  string `json:"theme"`
	Locale string `json:"locale"`
}

r.Session().Put("settings.theme", "dark")
r.Session().Put("settings.locale", "fr")

settings, ok := r.Session().Value[Settings]("settings")
```

<a id="flash-data" name="flash-data"></a>
### 闪存数据

有时你可能只想将数据项在 Session 中保存到下一次请求，例如表单提交后的确认横幅。`Flash` 方法会在当前请求和下一次请求期间保留该值，之后 Laravel 会将其删除：

```go
package posts

import "go.laravel.com/web"

func Store(r *web.Request) *web.Response {
	// Create the post...

	r.Session().Flash("status", "Post published!")

	return web.Redirect("/posts")
}
```

在下一次请求中，可通过 `r.Session().Value[string]("status")` 读取闪存的值。你也可以在重定向时直接使用 [`With`](/go/docs/0.x/responses#redirecting-with-flashed-session-data) 闪存数据：

```go
return web.Redirect("/posts").With("status", "Post published!")
```

如果你需要将闪存数据多保留一次请求，可以调用 `Reflash` 保留所有闪存项，或调用 `Keep` 仅保留指定的键：

```go
r.Session().Reflash()
r.Session().Keep("status", "error")
```

如果仅需在当前请求中闪存数据项，请使用 `Now`：

```go
r.Session().Now("status", "Post published!")
```

<a id="deleting-data" name="deleting-data"></a>
### 删除数据

要从 Session 中移除数据项，请将它们的键传给 `Forget`。要一次性清空 Session 中的所有数据，请调用 `Flush`。调用 `Flush` 会保留 Session 的 [CSRF 令牌](/go/docs/0.x/csrf)，因此用户已经打开的表单仍然可以正常提交：

```go
r.Session().Forget("coupon")

r.Session().Flush()
```

<a id="regenerating-the-session-id" name="regenerating-the-session-id"></a>
### 重新生成 Session ID

重新生成 Session ID 可以防止攻击者在用户登录前向其浏览器植入已知的 Session ID，从而避免会话固定攻击。Laravel 的[用户认证](/go/docs/0.x/authentication)会在用户登录时自动重新生成 Session ID，但如果你构建了自定义登录流程，请调用 `Regenerate`。原有的 Session 数据会保留在新的 ID 下：

```go
r.Session().Regenerate()
```

当用户退出登录时，请调用 `Invalidate` 以一次性清空所有 Session 数据并生成新的 Session ID。如果你使用的是 Laravel 内置的认证系统，[`auth.Logout`](/go/docs/0.x/authentication#logging-out) 已经为你调用了 `Invalidate`：

```go
r.Session().Invalidate()
```

`Regenerate` 和 `Invalidate` 都会同时生成一个新的 CSRF 令牌。使用 `database` 或 `redis` 等服务端驱动时，旧的 Session ID 会立即失效。由于 `cookie` 驱动不在服务端存储状态，旧 Session Cookie 的副本在过期前仍保持有效，因此当退出登录必须使所有位置的 Session 立即失效时，请使用服务端驱动。
<a id="session-stores-of-your-own" name="session-stores-of-your-own"></a>
## 自定义 Session 存储

如果你需要将 Session 存储在 Laravel 内置驱动未涵盖的后端中（例如 Memcached），可以实现 `session.Store` 接口：

```go
package sessions

import (
	"context"
	"time"

	"go.laravel.com/session"
)

type MemcachedStore struct {
	Addr     string
	Lifetime time.Duration
	// Your Memcached client...
}

func (s *MemcachedStore) Read(ctx context.Context, id string) ([]byte, error) {
	// Return the payload stored under the ID...
	return nil, nil
}

func (s *MemcachedStore) Write(
	ctx context.Context,
	id string,
	payload []byte,
	write session.Write,
) error {
	// Store the payload under the ID, and expire it after the lifetime...
	return nil
}

func (s *MemcachedStore) Destroy(ctx context.Context, id string) error {
	// Delete the payload stored under the ID...
	return nil
}
```

Laravel 会为你编码 Session，并在 `SESSION_ENCRYPT` 为 `true` 时对其加密，因此你的存储只需保存每份负载数据并原样返回即可：

- `Read` 返回该 ID 下存储的负载数据；当 Session 不存在或空闲时间超过其生命周期时，返回 `nil` 且不返回错误。
- `Write` 存储负载数据。当 `write.Existing` 为 `true` 时，仅在 Session 仍然存在的情况下更新记录，以确保在请求运行期间因退出登录而被销毁的 Session 保持销毁状态。对于需要记录相关信息的存储，`write` 还包含用户的 ID、IP 地址和用户代理。
- `Destroy` 删除一个 Session，例如在其 ID 被重新生成或失效之后。

每个方法都会接收请求的上下文（Context），因此你的存储可以通过 `services.From(ctx)` 获取[服务](/go/docs/0.x/services#in-jobs-commands-and-domain-packages)中的客户端。

另外两个接口是可选的。当你的后端不会自动使键过期时，可以实现 `session.GarbageCollector` 来删除过期的 Session；如果你的存储支持按用户 ID 查找 Session，可以实现 `session.UserSessions`，以便在用户更改密码时删除该用户的其他 Session。

实现存储后，在 `bootstrap/app.go` 中选项的 `Register` 函数里为其注册一个名称，然后通过 `SESSION_DRIVER=memcached` 选择使用它：

```go
Register: func(app *laravel.Registrar) error {
	app.SessionStore("memcached", &sessions.MemcachedStore{
		Addr:     app.Env().String("MEMCACHED_ADDR", "127.0.0.1:11211"),
		Lifetime: 2 * time.Hour,
	})

	return nil
},
```

由于存储是通过 `SESSION_DRIVER` 选择的，因此你的测试会继续使用测试默认选用的 `memory` 驱动。扩展包也可以以同样的方式，在其 `Register` 方法内部使用 `app.SessionStore("memcached", store)` 来注册自定义驱动。要了解更多信息，请参阅扩展包指南中的[扩展包可以添加的内容](/go/docs/0.x/packages#what-a-package-can-add)一节。

<a id="testing" name="testing"></a>
## 测试

测试默认使用 `memory` Session 驱动。要为请求预置 Session 数据，请调用 `WithSession`。要断言请求结束后 Session 中保留的数据（包括闪存数据），请使用 `AssertSessionHas` 和 `AssertSessionMissing`：

```go
package feature_test

import (
	"net/url"
	"testing"

	"app/tests"
)

func TestPlacingAnOrderUsesTheCoupon(t *testing.T) {
	client := tests.New(t)

	client.WithSession(map[string]any{"coupon": "WELCOME10"}).
		Post("/orders", url.Values{"product": {"42"}}).
		AssertSessionHas("status", "Order placed!").
		AssertSessionMissing("coupon")
}
```

如果只想验证某个键是否存在于 Session 中而不断言其具体值，请使用 `AssertSessionPresent`。要了解更多关于在多个请求间保持 Session 或模拟第二个浏览器的信息，请参阅测试指南中的 [Cookie 与 Session](/go/docs/0.x/testing#cookies-and-sessions) 一节。
