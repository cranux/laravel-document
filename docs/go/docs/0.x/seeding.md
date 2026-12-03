# 数据库：数据填充

- [简介](#introduction)
- [编写填充器](#writing-seeders)
    - [填充器的存放位置](#where-seeders-live)
    - [使用模型工厂](#using-model-factories)
    - [调用其他填充器](#calling-other-seeders)
    - [静默模型事件](#muting-model-events)
    - [可重复运行的填充器](#seeders-you-can-run-again)
- [运行填充器](#running-seeders)
    - [迁移后执行数据填充](#seeding-after-migrating)
    - [选择数据库连接](#choosing-a-connection)
    - [在生产环境中强制运行填充器](#forcing-seeders-to-run-in-production)
- [在测试中进行数据填充](#seeding-in-tests)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了使用填充器向数据库填充测试数据的功能，让你在运行数据库迁移后即可立即获得测试账号、示例记录以及基础参考数据。

填充器是一个用于写入数据行的命名函数。新建的应用会在 `database/seeders/seeders.go` 中列出所有填充器，`db:seed` 会按顺序运行列表中的每一个填充器。例如，下面这个填充器使用新建应用自带的 `User` [工厂](/go/docs/0.x/factories)创建了一个测试用户：

```go
// database/seeders/seeders.go
package seeders

import (
	"context"

	laravel "go.laravel.com"

	"app/database/factories"
	"app/models"
)

var All = []laravel.Seeder{
	{Name: "users", Run: users},
}

func users(ctx context.Context) error {
	_, err := factories.User.Create(ctx, func(user *models.User) {
		user.Name = "Test User"
		user.Email = "test@example.com"
	})

	return err
}
```

要使用列表中的所有填充器来填充数据库，请运行 `db:seed` 命令：

```shell
laravel db:seed
```

<a id="writing-seeders" name="writing-seeders"></a>
## 编写填充器

填充器的 `Run` 函数接收一个上下文（Context）并返回一个错误。该上下文携带了本次数据填充运行的事务，因此你使用该 `ctx` 写入的每一行数据都会与本次运行的其余操作一同提交或回滚。在填充器内部，你可以使用[模型](/go/docs/0.x/models)、[查询构造器](/go/docs/0.x/queries)、原生 SQL 或[模型工厂](/go/docs/0.x/factories)来写入数据行。填充器的 `Name` 是你在单独运行它时传递给 `db:seed` 的名称。例如，下面这个填充器创建了应用的默认角色：

```go
// database/seeders/roles.go
package seeders

import (
	"context"

	"go.laravel.com/db"
)

func roles(ctx context.Context) error {
	_, err := db.Table("roles").InsertOrIgnore(ctx,
		db.Values{"name": "admin"},
		db.Values{"name": "editor"},
		db.Values{"name": "viewer"},
	)

	return err
}
```

由于 `InsertOrIgnore` 会跳过已存在的数据行（假设 `name` 上存在唯一索引），再次运行此填充器也不会插入重复的角色。

与[控制台命令](/go/docs/0.x/console)一样，填充器的 `ctx` 可以访问应用的其余部分，因此你可以在填充器中调用 `config.From(ctx)`、`storage.From(ctx)` 以及你的模型：

```go
disk := storage.From(ctx)
```

<a id="where-seeders-live" name="where-seeders-live"></a>
### 填充器的存放位置

新建的应用会为每个填充器在 `database/seeders` 目录中分配一个独立的文件，并将它们列在 `database/seeders/seeders.go` 的 `All` 中。添加一个填充器只需两步：编写其函数，然后将其添加到 `All` 中。`db:seed` 会按照列表顺序运行填充器，因此请将填充器放在它所依赖的数据行所属填充器之后：

```go
// database/seeders/seeders.go
var All = []laravel.Seeder{
	{Name: "users", Run: users},
	{Name: "roles", Run: roles},
	{Name: "posts", Run: posts},
}
```

新建的应用会在 `bootstrap/app.go` 中将该列表传递给 Laravel：

```go
// bootstrap/app.go
return laravel.Options{
	// ...
	Migrations: migrations.All,
	Seeders:    seeders.All,
}
```

已安装的[扩展包](/go/docs/0.x/packages#seeders)也可能会添加自己的填充器，例如计费扩展包的订阅方案。`db:seed` 会在你的填充器之前先运行扩展包的填充器，因此你的填充器可以使用它们写入的数据行。

<a id="using-model-factories" name="using-model-factories"></a>
### 使用模型工厂

手动为几十条记录编写各个字段很快就会变得繁琐。你可以在填充器中使用[模型工厂](/go/docs/0.x/factories#using-factories-in-seeders)来生成逼真的测试数据。例如，下面这个填充器使用 `User` 工厂以及与工厂指南中类似的 `Post` 工厂，创建 10 个用户，每个用户拥有 5 篇已发布的文章：

```go
// database/seeders/posts.go
package seeders

import (
	"context"

	"app/database/factories"
)

func posts(ctx context.Context) error {
	published := factories.Post.State(factories.Published)

	_, err := factories.User.Has("posts", 5, published).CreateMany(ctx, 10)

	return err
}
```

当需要填充数千行数据且不需要将其作为模型返回时，请调用工厂上的 [`InsertMany`](/go/docs/0.x/factories#inserting-many-rows) 而不是 `CreateMany`，它会在每条语句中写入多行数据，而不是为每个模型执行一次插入。

<a id="calling-other-seeders" name="calling-other-seeders"></a>
### 调用其他填充器

当某个填充器需要另一个填充器写入的数据行时，你可以先运行那个填充器。使用你的填充器接收到的 `ctx` 以及另一个填充器的名称来调用 `laravel.CallSeeder`。另一个填充器写入的数据行将加入本次运行的事务中。

在每次 `db:seed` 运行期间，每个填充器最多只运行一次，即使它同时列在 `All` 中且被其他填充器调用也是如此。这意味着填充器可以安全地调用它所依赖的填充器，而不会创建重复记录。例如，`comments` 调用了 `posts` 填充器，因此单独运行 `db:seed comments` 时仍然会有可供评论的文章。然后它使用与[工厂指南中关于复用模型的章节](/go/docs/0.x/factories#recycling-models)中类似的 `Comment` 工厂，将 300 条评论分布到现有的用户和文章中：

```go
// database/seeders/comments.go
package seeders

import (
	"context"

	laravel "go.laravel.com"
	"go.laravel.com/model"

	"app/database/factories"
	"app/models"
)

func comments(ctx context.Context) error {
	if err := laravel.CallSeeder(ctx, "posts"); err != nil {
		return err
	}

	users, err := model.Query[models.User]().Get(ctx)
	if err != nil {
		return err
	}

	posts, err := model.Query[models.Post]().Get(ctx)
	if err != nil {
		return err
	}

	return factories.Comment.Recycle(users, posts).InsertMany(ctx, 300)
}
```

如果你需要一个可以使用不同参数多次运行的可复用辅助函数（例如创建两个不同规模的团队），请编写一个接收 `ctx` 和这些值的普通函数，而不是编写填充器，并在你的填充器中调用它。它写入的数据同样会加入本次运行的事务中。

<a id="muting-model-events" name="muting-model-events"></a>
### 静默模型事件

在填充开发数据时，通常不希望触发发送欢迎邮件之类的模型事件副作用。在 `database/seeders/seeders.go` 中为填充器设置 `WithoutEvents: true` 可以对整个填充器静默[模型事件](/go/docs/0.x/models#muting-events)，或者使用 `event.Muted(ctx)` 包裹单次写入操作：

```go
// database/seeders/users.go
package seeders

import (
	"context"

	"go.laravel.com/event"

	"app/database/factories"
)

func users(ctx context.Context) error {
	_, err := factories.User.CreateMany(event.Muted(ctx), 50)

	return err
}
```

模型[钩子](/go/docs/0.x/models#hooks)仍然会运行，因此在 `Creating` 钩子中设置的字段（例如 slug）仍会被设置。如果还要同时静默某填充器所调用的其他填充器的事件，请将 `event.Muted(ctx)` 传递给 `laravel.CallSeeder`。

<a id="seeders-you-can-run-again" name="seeders-you-can-run-again"></a>
### 可重复运行的填充器

将简介中的 `users` 填充器运行两次会在 `email` 列的唯一索引上失败，因为测试用户已经存在。在本地开发期间，`migrate:fresh --seed` 通过从空数据库开始来避免这一问题。对于打算在生产环境中运行的填充器（例如添加默认角色的填充器），请使用 [`model.FirstOrCreate`](/go/docs/0.x/models#finding-or-creating-models)、`model.UpdateOrCreate`、`model.Upsert` 或 `InsertOrIgnore`（如上面的 `roles` 填充器所示）使其可以安全地重复运行。

例如，下面这个版本的 `users` 填充器按邮箱地址查找测试用户，并且仅在没有匹配的数据行时才使用这两组值创建用户：

```go
password, err := hash.Make(ctx, "password")
if err != nil {
	return err
}

_, _, err = model.FirstOrCreate[models.User](ctx,
	db.Values{"email": "test@example.com"},
	db.Values{"name": "Test User", "password": password},
)
```

应用在处理请求之前所必需的数据行应该放在[数据库迁移](/go/docs/0.x/migrations)中，这样它们会作为每次部署的一部分，在每个数据库上仅写入一次。

<a id="running-seeders" name="running-seeders"></a>
## 运行填充器

运行 `db:seed` 会运行 `All` 中的所有填充器，也可以传入某个填充器的名称以仅运行该填充器：

```shell
laravel db:seed
laravel db:seed posts
```

`db:seed` 会在每个填充器完成时打印其名称及耗时。[调用其他填充器](#calling-other-seeders)的填充器会在其所调用的填充器之后完成：

```text
◆ roles  2.1ms
◆ posts  118.0ms
◆ comments  41.6ms
◆ Database seeded.
```

Laravel 会将每次 `db:seed` 运行包裹在单个事务中，因此如果任何填充器失败，Laravel 会回滚本次运行写入的所有内容。在 MySQL 和 MariaDB 上，会修改表结构的语句（例如 `TRUNCATE` 或 `CREATE TABLE`）会提前提交事务，因此在此之前写入的数据行会被保留。

如果外键约束使插入顺序难以安排，请将写入操作包裹在 [`schema.WithoutForeignKeyConstraints`](/go/docs/0.x/schema#turning-foreign-key-checks-off) 中。在 PostgreSQL 上，这仅适用于使用 `.Deferrable()` 创建的外键。

<a id="seeding-after-migrating" name="seeding-after-migrating"></a>
### 迁移后执行数据填充

要在一条命令中重建并填充你的开发数据库，请向 `migrate:fresh` 传入 `--seed`，或者传入 `--seeder` 和填充器名称以仅运行该填充器。`migrate` 命令也接受相同的选项：

```shell
laravel migrate:fresh --seed
laravel migrate:fresh --seeder posts
```

<a id="choosing-a-connection" name="choosing-a-connection"></a>
### 选择数据库连接

除非你使用 `--database` 指定另一个[连接](/go/docs/0.x/database#using-more-than-one-database)，否则填充器会写入你的默认数据库。在命令运行期间，填充器的 `ctx` 会携带该连接上的事务，因此你的模型和查询都会写入该连接：

```shell
laravel db:seed --database reporting
```

<a id="forcing-seeders-to-run-in-production" name="forcing-seeders-to-run-in-production"></a>
### 在生产环境中强制运行填充器

由于数据填充可能会更改或替换数据，`db:seed` 在生产环境中会请求确认。传入 `--force` 可以在不出现提示的情况下运行，例如在部署脚本中。在服务器上，请运行你编译好的二进制文件而不是 `laravel`：

```shell
./app db:seed roles --force
```

<a id="seeding-in-tests" name="seeding-in-tests"></a>
## 在测试中进行数据填充

要在测试套件中运行填充器（针对单个测试，或为每份测试数据库副本运行一次），请查阅[测试指南中关于数据库填充的章节](/go/docs/0.x/testing#seeding-the-database)。
