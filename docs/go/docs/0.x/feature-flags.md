# 功能开关

- [简介](#introduction)
- [配置](#configuration)
    - [features 数据表](#the-features-table)
- [定义功能](#defining-features)
    - [列出你的功能](#listing-your-features)
    - [存储名称](#stored-names)
    - [查询、服务与配置](#services-and-config)
- [富值](#rich-values)
- [检查功能](#checking-features)
    - [用户](#users)
    - [团队与其他作用域](#teams-and-other-scopes)
    - [访客](#guests)
    - [应用级功能](#application-wide-features)
    - [中间件](#middleware)
    - [与页面共享功能](#sharing-features-with-pages)
    - [预加载](#eager-loading)
- [前置钩子](#before-hooks)
- [更新值](#updating-values)
    - [一次性更新所有作用域](#every-scope-at-once)
    - [清除功能](#purging-features)
- [按名称操作功能](#features-by-name)
- [自定义功能存储](#feature-stores-of-your-own)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

功能开关可以让你逐步推出新功能，而无需在每一步都重新部署。你可以先为内部员工开启一个新的 API，接着将其扩展到百分之一的客户，最终对所有用户全面开放。你还可以运行 A/B 实验，例如向每位用户展示“立即购买”按钮的三种颜色之一，并最终保留销量最好的那种颜色。

在 Laravel 中，一个功能就是一个 Go 函数，用于为用户、团队或整个应用决定该功能的初始值。Laravel 会存储该值，因此用户在随后的每次请求中都会得到相同的结果，直到你修改或遗忘它为止。`feature` 包负责定义你的功能，并使用你传入的上下文（Context）（例如处理器中的请求）来检查它们。

<a id="configuration" name="configuration"></a>
## 配置

默认情况下，Laravel 会将功能值存储在你的数据库中，这样每台服务器对每个用户的值都能保持一致，并且已存储的值在部署后依然保留。你可以通过以下环境变量来配置 Laravel 存储功能值的位置：

| 变量 | 默认值 | 用途 |
| --- | --- | --- |
| `FEATURE_STORE` | `database` | `database`、`memory`，或某个[扩展包](/go/docs/0.x/packages#what-a-package-can-add)添加的存储名称。 |
| `DB_FEATURE_CONNECTION` | 默认数据库 | `database` 存储所使用的连接，对应 [`cfg.Database.Connections`](/go/docs/0.x/database#using-more-than-one-database) 中的某一项。 |
| `DB_FEATURE_TABLE` | `features` | `database` 存储所使用的表名。 |

`memory` 存储会将值保存在各个进程的内存中，进程停止后这些值就会丢失。它适用于本地开发和测试；当你的应用没有配置数据库（即未设置 `DATABASE_URL`）时，Laravel 会自动使用它。

<a id="the-features-table" name="the-features-table"></a>
### features 数据表

`database` 存储会将值保存在 `features` 表中。在检查第一个功能之前，请创建一个调用 `feature.CreateTable(ctx)` 的[数据库迁移](/go/docs/0.x/migrations)，并将其列入 [`migrations.All`](/go/docs/0.x/migrations#registering-migrations) 中：

```go
// database/migrations/2026_01_01_000000_create_features_table.go
package migrations

import (
	"context"

	"go.laravel.com/feature"
)

func createFeaturesTable(ctx context.Context) error {
	return feature.CreateTable(ctx)
}
```

然后运行你的数据库迁移：

```shell
laravel migrate
```

`feature.CreateTable` 会创建 `features` 表（或由 `DB_FEATURE_TABLE` 配置的表），并在 `name` 和 `scope` 上建立唯一索引，从而确保并发的首次检查最终只写入并采用同一个存储值。

<a id="defining-features" name="defining-features"></a>
## 定义功能

要定义一个功能，请传入功能名称及其解析函数调用 `feature.Define`，并将返回值保存在 `features` 包的包级变量中。该函数接收一个上下文（Context）和它所判断的作用域（通常是你的 `*models.User`），并返回该功能是否处于激活状态。例如，如果你的 `User` 模型包含 `IsStaff` 字段，下面这个功能会为内部员工以及百分之一的其他用户开启新的 API：

```go
// features/features.go
package features

import (
	"context"

	"go.laravel.com/feature"
	"go.laravel.com/lottery"

	"app/models"
)

var NewAPI = feature.Define("new_api", func(ctx context.Context, user *models.User) (bool, error) {
	return user.IsStaff || lottery.Odds(1, 100).Draw(ctx), nil
})
```

该函数会在首次为某位用户检查该功能时运行一次，随后 Laravel 会存储它的返回值。之后的检查会直接读取已存储的值，而不会再次运行该函数，因此每位用户只会进行一次[抽奖](/go/docs/0.x/lottery)并保留该结果。

<a id="listing-your-features" name="listing-your-features"></a>
### 列出你的功能

Laravel 需要知晓你的应用所定义的每一个功能，因此请将每个功能都列在 `Options.Features` 中。Laravel 会使用该列表来检查是否有两个功能共用了同一个名称、将每个功能[共享](#sharing-features-with-pages)给你的页面，以及在你[清除](#purging-features)已移除的功能时保留列表中各项功能的值。请将该列表保存在你定义功能旁边的 `features.All` 中，并在 `bootstrap/app.go` 中将其传给 `Options.Features`：

```go
// features/features.go
var All = []feature.Definition{NewAPI, PurchaseButton, BillingV2}
```

```go
// bootstrap/app.go
return laravel.Options{
	// ...
	Features: features.All,
}
```

如果检查未列入该列表的功能，程序会 panic 并提示你将其添加进去。[扩展包](/go/docs/0.x/packages#feature-flags)在注册时会通过 `app.Features` 添加它自己的功能，因此你无需手动列出扩展包的功能。

<a id="stored-names" name="stored-names"></a>
### 存储名称

Laravel 会以你传给 `feature.Define` 的名称来存储每个值，而不是以 Go 变量的名称。重命名功能名称会导致旧名称下已存储的所有值变成孤立数据，因此在重命名变量时请保留原有的存储名称：

```go
var NewServersAPI = feature.Define(
	"new_api",
	func(ctx context.Context, user *models.User) (bool, error) {
		return user.IsStaff, nil
	},
)
```

功能名称可以是任意文本，因此你也可以为功能取一个在页面或管理后台中更易读的名称，例如 `purchase-button`。

<a id="services-and-config" name="services-and-config"></a>
### 查询、服务与配置

功能函数会接收当前检查的上下文（Context），因此在做出决定之前，它可以查询数据库或调用其他服务。例如，下面这个功能会为至少发布了十篇文章的作者开启新的编辑器：

```go
// features/features.go
package features

import (
	"context"

	"go.laravel.com/feature"
	"go.laravel.com/model"

	"app/models"
)

var NewEditor = feature.Define("new_editor", func(ctx context.Context, user *models.User) (bool, error) {
	published, err := model.Query[models.Post]().
		Where("user_id", "=", user.ID).
		WhereNotNull("published_at").
		Count(ctx)
	if err != nil {
		return false, err
	}

	return published >= 10, nil
})
```

如果该函数返回错误，此次检查就会以该错误失败，不会存储任何值，并且下一次检查会重新运行该函数。

上下文（Context）中还携带了应用实例，因此该函数可以通过 `services.From(ctx)` 访问你的应用[服务](/go/docs/0.x/services)，并通过 `config.From(ctx)` 访问应用配置。由于该函数仅在某个作用域首次被检查时运行，因此之后修改配置不会改变已经存储的值。

<a id="rich-values" name="rich-values"></a>
## 富值

并非所有功能都只有“开启”或“关闭”两种状态。对于包含多个变体的实验（例如测试“立即购买”按钮的三种颜色），你可以从函数中返回具体变体，其类型可以是任何 `encoding/json` 支持编码的类型。该类型的零值（例如 `""` 或 nil 指针）表示该功能未激活：

```go
// features/features.go
type ButtonColor string

const (
	BlueSapphire ButtonColor = "blue-sapphire"
	SeafoamGreen ButtonColor = "seafoam-green"
	TartOrange   ButtonColor = "tart-orange"
)

var PurchaseButton = feature.Define(
	"purchase-button",
	func(ctx context.Context, user *models.User) (ButtonColor, error) {
		colors := []ButtonColor{BlueSapphire, SeafoamGreen, TartOrange}

		return colors[user.ID%3], nil
	},
)
```

Laravel 会将富值以 JSON 格式存储，例如 `"seafoam-green"`。如果已存储的值无法再解码为该功能的类型（例如你将类型从字符串更改为了结构体），Laravel 会重新运行该函数并存储新的结果。

<a id="checking-features" name="checking-features"></a>
## 检查功能

每次检查都会指定一个功能和一个作用域，即该功能所针对的用户、团队或其他值。要检查某个功能，请将作用域传入 `feature.For`，然后使用请求或其他上下文（Context）调用 `Active` 或 `Value`。

<a id="users" name="users"></a>
### 用户

功能在检查作用域时会调用其 `FeatureScope` 方法，该方法返回 Laravel 用于存储该作用域值的键。请在 `models/user.go` 中为你的 `User` 模型添加使用 `feature.KeyOf` 构建的 `FeatureScope` 方法：

```go
// models/user.go
func (u *User) FeatureScope() string {
	return feature.KeyOf("User", u.ID)
}
```

在处理器中，将 `r.User` 返回的已登录用户传给 `feature.For`，然后调用 `Active`：

```go
package servers

import (
	"go.laravel.com/feature"
	"go.laravel.com/web"

	"app/features"
	"app/handlers/servers/v1"
	"app/handlers/servers/v2"
	"app/models"
)

func Index(r *web.Request) *web.Response {
	user := r.User[models.User]()
	active, err := feature.For(user).Active(r, features.NewAPI)
	if err != nil {
		return web.Fail(err)
	}
	if active {
		return v2.Index(r)
	}

	return v1.Index(r)
}
```

使用 `Value` 可以获取函数返回的具体类型值，无论是 `bool` 还是[富值](#rich-values)：

```go
color, err := feature.For(user).Value(r, features.PurchaseButton)
if err != nil {
	return web.Fail(err)
}

if color == "" {
	// Don't show the button...
} else {
	// Show the button in this color...
}
```

Laravel 会在当前请求的剩余生命周期内将每个值保存在内存中，因此针对同一用户多次检查同一功能时，只会读取一次存储。下一次请求则会重新从存储中读取。[命令](/go/docs/0.x/console)或[队列任务](/go/docs/0.x/queues)会使用其接收到的 `ctx` 来检查功能，每次运行命令以及每次尝试执行任务时都会重新读取存储。

<a id="teams-and-other-scopes" name="teams-and-other-scopes"></a>
### 团队与其他作用域

如果要将功能的作用域限定为整个团队（例如团队所有成员应共同看到的新版计费页面），请同样为你的 `Team` 模型添加一个 `FeatureScope` 方法：

```go
// models/team.go
func (t *Team) FeatureScope() string {
	return feature.KeyOf("Team", t.ID)
}
```

向 `feature.KeyOf` 传入一个简短且永不改变的类型标识，例如 `"Team"`。更改该类型标识会导致已为你的团队存储的所有值变成孤立数据。

团队功能函数接收一个 `*models.Team`。例如，下面这个功能会为拥有 50 个或更多席位的团队，以及百分之一规模更小的团队开启新版计费页面：

```go
var BillingV2 = feature.Define("billing_v2", func(ctx context.Context, team *models.Team) (bool, error) {
	return team.Seats >= 50 || lottery.Odds(1, 100).Draw(ctx), nil
})
```

然后为已加载的团队检查该功能：

```go
active, err := feature.For(team).Active(r, features.BillingV2)
if err != nil {
	return web.Fail(err)
}
if active {
	return web.Redirect("/billing/v2")
}
```

每个功能都与其作用域类型绑定，因此针对用户检查团队功能将无法通过编译。

<a id="guests" name="guests"></a>
### 访客

当没有人登录时，`r.User` 会返回 nil 用户，因此上述处理器同样适用于访客可见的页面。对于 nil 用户，功能默认处于未激活状态，且 Laravel 不会运行该功能的函数。如果你也想为访客决定某个功能的值，请在定义该功能时调用 `ForGuests`。随后 Laravel 会针对访客传入 nil 用户来运行该函数，并且所有访客共享同一个存储值：

```go
var HolidayBanner = feature.Define(
	"holiday_banner",
	func(ctx context.Context, user *models.User) (bool, error) {
		return user == nil || !user.IsStaff, nil
	},
).ForGuests()
```

<a id="application-wide-features" name="application-wide-features"></a>
### 应用级功能

当一个功能对所有人都只有一个统一值时（例如宣布计划维护的横幅），请在定义它时使用接收 `feature.Global` 的函数来替代作用域：

```go
var MaintenanceBanner = feature.Define(
	"maintenance_banner",
	func(ctx context.Context, _ feature.Global) (bool, error) {
		return false, nil
	},
)
```

使用 `feature` 包的顶级函数来检查和更新应用级功能，这些函数无需传入作用域：

```go
active, err := feature.Active(r, features.MaintenanceBanner)
if err != nil {
	return web.Fail(err)
}

if active {
	// Show the banner...
}
```

<a id="middleware" name="middleware"></a>
### 中间件

要将路由限制为仅允许拥有特定功能的用户访问，请在路由文件中附加 `middleware.RequireFeature`。对于用户作用域的功能，它会自动从请求中读取已登录用户；对于 `feature.Global` 功能，它会检查全局作用域。当该功能未激活时，Laravel 会返回 `400 Bad Request` 响应：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/middleware"
	"go.laravel.com/routing"

	"app/features"
	"app/handlers/servers"
)

func API(route *routing.Router, cfg *config.Config) {
	route.Middleware(middleware.RequireFeature(features.NewAPI)).
		Get("/servers", servers.Index)
}
```

如果需要同时要求多个功能，请为每个功能各附加一个 `RequireFeature`。要在功能未激活时返回不同的响应（例如重定向到升级页面），请向 `Otherwise` 传入一个处理器，它将替代该路由原有的处理器运行：

```go
route.Middleware(
	middleware.RequireFeature(features.NewAPI).Otherwise(func(r *web.Request) *web.Response {
		return web.Redirect("/upgrade")
	}),
).Get("/servers", servers.Index)
```

对于团队等自定义作用域，请链式调用 `For` 并传入一个从请求中解析该作用域的函数：

```go
route.Middleware(
	middleware.RequireFeature(features.BillingV2).For(func(r *web.Request) (*models.Team, error) {
		team, err := model.FromRoute[models.Team](r, "team")

		return &team, err
	}),
).Get("/teams/{team}/billing", billing.Show)
```
<a id="sharing-features-with-pages" name="sharing-features-with-pages"></a>
### 与页面共享功能

你的页面通常需要功能值来显示或隐藏 UI 的部分内容，例如链接或按钮的颜色。`All` 会返回该作用域类型的每项功能的值，并以存储名称为键。未激活的功能为 `false`，富值则是变体本身，例如 `"seafoam-green"`，因此该 map 可以编码为供你的页面读取的 JSON：

```json
{ "new_api": true, "purchase-button": "seafoam-green", "holiday_banner": false }
```

如果你的应用使用 [Inertia](/go/docs/0.x/inertia)，可以将该 map 添加到 `bootstrap/app.go` 中 `share` 函数返回的 props 里，这样每个页面都会收到它：

```go
// bootstrap/app.go
func share(r *web.Request) (inertia.Props, error) {
	user := models.CurrentUser(r)

	flags, err := feature.For(user).All(r)
	if err != nil {
		return nil, err
	}

	return inertia.Props{
		"name":      config.From(r).App.Name,
		"auth.user": user,
		"features":  flags,
	}, nil
}
```

`feature.For(user).All` 返回的 map 不包含应用级功能。如果你的页面也需要这些功能，请添加 `feature.All(r)` 返回的 map。

如果你的页面是[视图](/go/docs/0.x/views)，每个视图都内置了一个 `feature` 函数，它会根据存储名称为当前已登录用户检查某项功能，或针对应用级功能进行全局检查。未激活的功能会返回其类型的零值（例如 `false` 或 `""`），富值会返回该值本身，而若没有任何功能拥有该名称，则会使渲染失败：

```html
{{if feature "new_api"}}
	<a href="/api/docs">Try the new API</a>
{{end}}

{{if eq (feature "purchase-button") "tart-orange"}}
	<button class="bg-orange-500">Buy now</button>
{{end}}
```

对于作用域为其他模型（例如团队）的功能，或在没有已登录用户的邮件视图中，请将该作用域作为第二个参数传入：

```html
{{if feature "billing_v2" .Team}}
	<a href="/billing">Manage billing</a>
{{end}}
```

> [!WARNING]
> 隐藏链接或按钮并不能保护其背后的路由。请务必同时在路由的处理器中检查该功能，或使用 [`RequireFeature`](#middleware) 保护该路由。

<a id="eager-loading" name="eager-loading"></a>
### 预加载

当你渲染一个作用域列表（例如团队表格）并为每个作用域检查某项功能时，Laravel 会为每个团队查询一次存储。要在一次查询中读取所有团队的值，请在循环之前使用团队列表调用 `feature.Load`：

```go
if err := feature.Load(r, features.BillingV2, teams...); err != nil {
	return web.Fail(err)
}

for _, team := range teams {
	billing, err := feature.For(team).Active(r, features.BillingV2)
	if err != nil {
		return web.Fail(err)
	}

	// ...
}
```

<a id="before-hooks" name="before-hooks"></a>
## 前置钩子

有时你可能需要暂时覆盖某项功能，同时又不丢失其已存储的值。例如，你可能会在新结账功能灰度发布到一半时发现一个 Bug，并希望在修复期间对除内部员工外的所有人隐藏该结账功能。前置钩子会在每次检查时、在 Laravel 读取已存储的值之前运行，因此它可以在不更改已存储内容的情况下决定检查结果。你可以使用 `Before` 为功能添加前置钩子。在下面的示例中，当 `.env` 文件中的 `CHECKOUT_PAUSED` 为 `true` 时，只有内部员工能看到新的结账功能：

```go
// features/features.go
var NewCheckout = feature.Define(
	"new_checkout",
	func(ctx context.Context, user *models.User) (bool, error) {
		return lottery.Odds(1, 10).Draw(ctx), nil
	},
).Before(func(ctx context.Context, user *models.User) (bool, bool) {
	if os.Getenv("CHECKOUT_PAUSED") != "true" {
		return false, false
	}

	return user.IsStaff, true
})
```

该钩子会返回一个值以及该值是否决定本次检查结果。当它返回 `true` 时，检查会直接返回钩子的值，而存储中仍保留原来的值。当它返回 `false` 时，则由已存储的值决定结果，因此一旦你取消设置 `CHECKOUT_PAUSED`，所有用户都会恢复使用各自已存储的值。Laravel 会在应用启动时将 `.env` 读入进程环境变量中，因此 `os.Getenv` 可以读取其中的变量。

<a id="updating-values" name="updating-values"></a>
## 更新值

你可以在处理器、命令或任务中自行更新某个作用域的已存储值，例如让某位客户抢先体验新版 API：

```go
flags := feature.For(user)

err := flags.Activate(r, features.NewAPI)
err = flags.ActivateWith(r, features.PurchaseButton, features.TartOrange)
err = flags.Deactivate(r, features.NewAPI)
err = flags.Forget(r, features.PurchaseButton)
```

对于返回 `bool` 的功能请使用 `Activate`，对于具有富值的功能请使用 `ActivateWith`。`Forget` 会删除已存储的值，因此下次检查时会重新运行定义函数。对于应用级功能，请调用 `feature` 包中的同名函数，例如 `feature.Deactivate(r, features.MaintenanceBanner)`。

<a id="every-scope-at-once" name="every-scope-at-once"></a>
### 一次性更新所有作用域

当某项功能已准备好面向所有人开放，或者某个实验已经决出胜出方案时，可以调用 `feature.ForEveryone` 一次性更新该功能的所有已存储值：

```go
err := feature.ForEveryone().Activate(r, features.NewAPI)

err = feature.ForEveryone().ActivateWith(r, features.PurchaseButton, features.SeafoamGreen)
```

`Activate`、`ActivateWith` 和 `Deactivate` 仅修改已经存储的值。尚未接受过检查的用户在首次检查时仍会得到定义函数的计算结果，因此在完成全量发布时，请记得同时更新该函数。`Forget` 会删除该功能的所有已存储值，从而让每个作用域在下次检查时重新运行定义函数。

<a id="purging-features" name="purging-features"></a>
### 清理功能

`feature:purge` 命令会删除你指定的功能的已存储值。清理代码中仍在定义的功能，会让每个作用域在下次检查时重新运行其定义函数；而清理你已移除的功能，则会清除它遗留下来的存储值：

```shell
laravel feature:purge new_api purchase-button
```

不带名称运行 `feature:purge` 会清理所有已存储的功能，使所有功能都重新进行判定。若要保留部分功能，可以为每个需要保留的功能分别传入一次 `--except`。你也可以传入 `--except-defined`（例如在部署期间），以仅清理不再存在于 `Options.Features` 中的功能：

```shell
laravel feature:purge --except-defined
```

<a id="features-by-name" name="features-by-name"></a>
## 按名称操作功能

管理后台或 API 接收到的功能名称是文本，而不是你的 Go 变量。调用 `feature.Find` 可以根据存储名称查找功能。它会以 `feature.Definition` 的形式返回该功能，并在你的应用未定义该名称的功能时返回 `false`。`ValueOf` 和 `Set` 接收一个 `Definition`，并处理无类型值（例如来自请求的 JSON）。

例如，下面的处理器会在 `PUT /admin/users/{user}/features` 为用户设置一项功能。请按照[授权](/go/docs/0.x/authorization)指南所述保护该路由，确保只有管理员才能访问：

```go
package admin

import (
	"net/http"

	"go.laravel.com/feature"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func UpdateFeature(r *web.Request) *web.Response {
	type featureInput struct {
		Name  string `json:"name"`
		Value any    `json:"value"`
	}
	input, err := r.Bind[featureInput]()
	if err != nil {
		return web.Fail(err)
	}

	flag, ok := feature.Find(r, input.Name)
	if !ok {
		return web.Abort(http.StatusNotFound)
	}

	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	if err := feature.For(&user).Set(r, flag, input.Value); err != nil {
		return web.Fail(err)
	}

	return web.NoContent()
}
```

该值必须符合功能类型所编码的格式（例如对于 `features.SeafoamGreen` 为 `"seafoam-green"`），而 `false` 或 `null` 则会停用该功能。当值与功能类型不匹配时，Laravel 会返回包含该功能名称的 `422` 响应，并且不会存储任何内容。要列出应用定义的所有功能，请调用 `feature.Defined(r)`。

<a id="feature-stores-of-your-own" name="feature-stores-of-your-own"></a>
## 自定义功能存储

若要将功能值保存在其他后端（例如 Redis 或外部功能开关服务）中，请实现 `feature.Store` 接口。每个值都是某个作用域下某项功能的 JSON 数据，以功能名称和作用域键作为标识，因此你的存储只需保存这些字节并原样返回即可：

```go
type Store interface {
	Get(ctx context.Context, features, scopes []string) (map[feature.Pair][]byte, error)
	Add(ctx context.Context, feature, scope string, value []byte) ([]byte, error)
	Set(ctx context.Context, feature, scope string, value []byte) error
	UpdateAll(ctx context.Context, feature string, value []byte) error
	Forget(ctx context.Context, feature, scope string) error
	Purge(ctx context.Context, features ...string) error
	Names(ctx context.Context) ([]string, error)
}
```

每个方法的文档注释都说明了该方法必须完成的工作。`Add` 必须在单个原子步骤中完成检查与存储（例如在唯一键冲突时忽略插入），以确保并发的首次检查能对同一个值达成一致。

在 `bootstrap/app.go` 的 `Register` 选项中按名称注册该存储。在下面的示例中，`stores` 是你自己编写的、包含 Redis 存储的包：

```go
return laravel.Options{
	// ...

	Features: features.All,
	Register: func(app *laravel.Registrar) error {
		app.FeatureStore("redis", stores.NewRedisFeatureStore(
			app.Env().String("REDIS_ADDR", "127.0.0.1:6379"),
		))

		return nil
	},
}
```

然后，在 `.env` 中通过 `FEATURE_STORE=redis` 选择该存储。因为存储是由 `FEATURE_STORE` 决定的，所以你的测试仍会保留它们为你选用的 `memory` 存储。扩展包也可以通过同样的方式，在其 `Register` 方法中使用 `app.FeatureStore` 来注册存储。若要了解更多信息，请参阅扩展包指南中的[扩展包可以添加的内容](/go/docs/0.x/packages#what-a-package-can-add)一节。

<a id="testing" name="testing"></a>
## 测试

测试使用 `memory` 存储，且每个测试都会构建各自的应用实例，因此每个测试在开始时都拥有一个空存储，不需要功能数据表。

要在该测试的剩余时间内为所有作用域固定某项功能的值，请传入客户端的上下文（Context）调用 `feature.Fake`：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/feature"

	"app/features"
	"app/tests"
)

func TestTheNewAPIListsServers(t *testing.T) {
	client := tests.New(t)
	feature.Fake(client.Context(), features.NewAPI, true)
	feature.Fake(client.Context(), features.PurchaseButton, features.TartOrange)

	client.Get("/api/servers").AssertOK()
}
```

要在测试中途更改某个值，请再次调用 `feature.Fake`。要为每个作用域返回不同的值，请调用 `feature.FakeUsing` 并传入一个函数，该函数接收功能的作用域（例如 `*models.User`）并返回该作用域对应的值：

```go
feature.FakeUsing(client.Context(), features.NewAPI, func(user *models.User) bool {
	return user.ID == 1
})
```

对于通过[抽奖](/go/docs/0.x/lottery#testing)决定的功能，你也可以使用 `laraveltest.Lottery(lottery.AlwaysWin)` 或 `laraveltest.Lottery(lottery.AlwaysLose)` 来构建客户端。在涉及特定功能的 HTTP 测试中，请优先使用 `feature.Fake` 而非 `lottery.Fix`，因为会话中间件可能会在你的处理器运行之前就消耗掉预设的抽奖次数。
