# 数据库：模型工厂

- [简介](#introduction)
- [定义工厂](#defining-factories)
    - [工厂的存放位置](#where-factories-live)
    - [在工厂中定义父模型](#parents-in-a-factory)
    - [工厂状态](#factory-states)
- [使用工厂创建模型](#creating-models-with-factories)
    - [在数据填充器中使用工厂](#using-factories-in-seeders)
    - [覆盖列值](#overriding-columns)
    - [创建但不保存模型](#making-models-without-saving-them)
    - [序列](#sequences)
- [工厂关联关系](#factory-relationships)
    - [一对一与一对多](#has-one-and-has-many)
    - [从属关联](#belongs-to)
    - [多对多关联](#belongs-to-many)
    - [复用模型](#recycling-models)
- [创建后回调](#after-creating-callbacks)
- [批量插入多行](#inserting-many-rows)
- [模拟数据](#fake-data)
    - [唯一值](#unique-values)
    - [密码](#passwords)
    - [可重复值](#repeatable-values)
- [在测试中使用工厂](#testing-with-factories)

<a id="introduction" name="introduction"></a>
## 简介

当你测试应用程序或填充数据库时，通常需要一些逼真的数据行来配合工作，例如为授权测试准备一个用户和一篇文章，或者为本地演示准备五十个用户。在每个测试中手动写出每一列的值会增加大量样板代码，而且一旦新增了必填列，所有这些测试都会失败。

模型工厂为每个模型的每一列提供合理的默认值，因此你的测试和数据填充器只需设置它们关心的列即可。在测试中，你可以通过测试客户端创建模型：

```go
user := client.Create(factories.User)
posts := client.CreateMany(3, factories.Post.For("user", user))
```

新应用程序在 `database/factories/user.go` 中为 `User` 模型包含了一个工厂：

```go
// database/factories/user.go
package factories

import (
	"go.laravel.com/factory"

	"app/models"
)

// User makes a verified user whose password is "password".
var User = factory.New(func(fake *factory.Faker) models.User {
	return models.User{
		Name:            fake.Name(),
		Email:           fake.Unique().Email(),
		EmailVerifiedAt: new(fake.Now()),
		Password:        fake.Password(),
	}
})

// Unverified makes the user's email address unverified.
func Unverified(_ *factory.Faker, user *models.User) {
	user.EmailVerifiedAt = nil
}
```

`factory.New` 接收工厂的定义，即一个接收用于生成[模拟数据](#fake-data)的 `*factory.Faker` 并返回带有默认值的模型的函数。它返回一个 `*factory.Factory[models.User]`，你可以将其保存在包变量中。`Unverified` 是一个可复用的[状态](#factory-states)，它是一个普通函数，用于修改工厂构建的模型。你无需在任何地方注册工厂或状态。

工厂使用 [`model.Create`](/go/docs/0.x/models#creating-models) 插入模型，因此[钩子](/go/docs/0.x/models#hooks)、[事件](/go/docs/0.x/models#events)、时间戳和数据库默认值的行为与在处理器中完全一致。每次调用 `Create` 或 `CreateMany` 都会在单个事务中运行，因此模型及其父模型和子模型会一起提交或回滚。

<a id="defining-factories" name="defining-factories"></a>
## 定义工厂

<a id="where-factories-live" name="where-factories-live"></a>
### 工厂的存放位置

将每个模型的工厂及其状态存放在 `database/factories` 目录下，并以模型名命名文件，例如 `database/factories/post.go`。该目录中的每个文件都属于 `factories` 包，因此测试和数据填充器只需导入一次 `app/database/factories`，即可按名称访问每个工厂，例如 `factories.Post`。

工厂定义会设置数据库中没有默认值的每一列。请省略由数据库和 `model.Create` 填充的 ID 和时间戳，以及你标记了 `db:",default"` 的任何列。当你向模型添加必填列时，也请将其添加到该模型的工厂中，这样使用该工厂的测试才能继续通过。

<a id="parents-in-a-factory" name="parents-in-a-factory"></a>
### 在工厂中定义父模型

文章从属于用户，因此文章工厂需要为其创建的每篇文章提供一个用户。例如，下面是一个 `Post` 模型的工厂，就像[模型关联指南](/go/docs/0.x/model-relationships#belongs-to)中的那样，它包含一个 `UserID` 列、一个可能为 NULL 的 `PublishedAt` 列，以及一个标记为 `model:"belongs_to"` 的 `User` 字段。在工厂末尾调用 `For("user", User)` 会为每篇文章分配一个属于它自己的用户：

```go
// database/factories/post.go
package factories

import (
	"go.laravel.com/factory"

	"app/models"
)

// Post makes a draft post, with a user of its own.
var Post = factory.New(func(fake *factory.Faker) models.Post {
	return models.Post{Title: fake.Sentence()}
}).For("user", User)
```

在工厂插入每篇文章之前，它会在同一事务中使用 `User` 工厂创建一个用户，设置文章的 `user_id`，并将该用户放入文章的 `User` 字段中。每当调用方通过后续的 [`For`](#belongs-to)、[`Has`](#has-one-and-has-many) 或设置 `UserID` 的状态自行提供用户时，Laravel 会完全跳过 `User` 工厂。

[`morph_to`](/go/docs/0.x/model-relationships#polymorphic-relationships) 关联也接受工厂，因此评论的工厂可以以 `For("commentable", Post)` 结尾，而调用 `For("commentable", video)` 的测试则会将评论附加到视频上。

<a id="factory-states" name="factory-states"></a>
### 工厂状态

工厂状态允许你为模型的默认值定义可复用的修改，例如已发布的文章或尚未验证邮箱地址的用户。每个状态都可以写成一个接收 faker 和模型指针的函数，并在其中设置要更改的列：

```go
// database/factories/post.go
func Published(fake *factory.Faker, post *models.Post) {
	post.PublishedAt = new(fake.Now().AddDate(0, 0, -1))
}

func Scheduled(fake *factory.Faker, post *models.Post) {
	post.PublishedAt = new(fake.Future(7 * 24 * time.Hour))
}
```

要应用状态，只需将它们传递给工厂的 `State` 方法。状态会在工厂定义之后按照你传入的顺序执行，因此当两个状态设置同一列时，后一个状态的值会生效：

```go
post := client.Create(factories.Post.State(factories.Published))
```

如果某个状态需要调用方传入一个值（例如文章的标题），可以编写一个接收该值并返回该状态的函数：

```go
// database/factories/post.go
func Titled(title string) func(*factory.Faker, *models.Post) {
	return func(_ *factory.Faker, post *models.Post) {
		post.Title = title
	}
}
```

然后像传递其他状态一样，将返回的状态传递给 `State`，例如 `factories.Post.State(factories.Titled("Hello"))`。

工厂的方法会返回一个新工厂，而不会改变调用它的原工厂。如果多个测试使用相同的变体，你可以调用一次 `State` 并将新工厂保存在变量中：

```go
// database/factories/post.go
var PublishedPost = Post.State(Published)
```

> [!NOTE]
> 设置时间的状态应该从 `fake.Now()`、`fake.Past` 或 `fake.Future` 读取时间，而不是使用 `time.Now()`。faker 基于应用程序时钟计时，因此在[时间旅行](/go/docs/0.x/testing#time-travel)的测试中，`Published` 仍会将文章的日期设置为测试时间的前一天。

<a id="creating-models-with-factories" name="creating-models-with-factories"></a>
## 使用工厂创建模型

在测试中，使用测试客户端的 `Create` 和 `CreateMany` 方法创建模型。`Create` 插入单个模型，并按数据库中存储的状态返回它（包含其 ID、时间戳和默认值）。`CreateMany` 插入指定数量的模型并返回一个切片：

```go
user := client.Create(factories.User)

users := client.CreateMany(3, factories.User.State(factories.Unverified))
```

这两个方法都会通过客户端的数据库插入数据，因此配合 [`laraveltest.RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database) 使用时，这些数据行会在测试结束时消失。当插入失败时，两者都会直接让测试失败，因此你无需检查错误。`CreateMany` 会在一个事务中创建所有模型，因此当其中一次插入失败时，不会有任何模型被保留下来。

<a id="using-factories-in-seeders" name="using-factories-in-seeders"></a>
### 在数据填充器中使用工厂

[数据填充器](/go/docs/0.x/seeding)没有测试客户端，因此它调用工厂自身的 `Create`、`CreateMany` 和 `InsertMany` 方法，这些方法接收一个 `context.Context` 并返回一个错误。这些方法通过该上下文（Context）进行写入，因此数据行会加入数据填充器的事务中。例如，下面的数据填充器创建了十个用户，每个用户有三篇文章：

```go
// database/seeders/users.go
package seeders

import (
	"context"

	"app/database/factories"
)

func users(ctx context.Context) error {
	_, err := factories.User.Has("posts", 3, factories.Post).CreateMany(ctx, 10)

	return err
}
```

一次 `db:seed` 运行中的每个工厂都会共享此次运行的 faker，因此 faker 的[唯一值](#unique-values)不会在不同的数据填充器之间重复，并且[密码](#passwords)也只会哈希一次。

> [!NOTE]
> 工厂会为其创建的每个模型派发[模型事件](/go/docs/0.x/models#events)，因此监听器可能会向每个填充的用户发送欢迎邮件。如果要在填充时不触发事件，请传入 `event.Muted(ctx)` 来代替 `ctx`。

<a id="overriding-columns" name="overriding-columns"></a>
### 覆盖列值

要为某次调用设置特定列（例如测试会在个人资料页检查的用户名），可以在工厂之后传入一个函数字面量。该函数会在工厂的状态运行之后接收模型，并且编译器会检查每个字段的名称和类型：

```go
taylor := client.Create(factories.User, func(u *models.User) {
	u.Name = "Taylor"
	u.Email = "taylor@laravel.com"
})
```

你可以将覆盖函数与 [`Has`](#has-one-and-has-many) 结合使用，以同时创建关联模型：

```go
user := client.Create(factories.User.Has("posts", 3, factories.Post), func(u *models.User) {
	u.Name = "Taylor"
})
```

传递给 `CreateMany` 的覆盖函数会应用于它创建的每一个模型。如果要为每个模型赋予不同的值，请改用[序列](#sequences)。

<a id="making-models-without-saving-them" name="making-models-without-saving-them"></a>
### 创建但不保存模型

有些代码会接收一个模型，但从不读取数据库，例如[策略](/go/docs/0.x/authorization)或格式化用户名的函数。对于这类代码，`Make` 会使用工厂定义和状态构建模型，但不会将其插入数据库，因此它的 ID 为零：

```go
post := client.Make(factories.Post.State(factories.Published))
```

`Make` 不会创建任何父模型，因此除非你向 `For` 传入一个已存在的用户，否则上面创建的文章将没有关联用户。

<a id="sequences" name="sequences"></a>
### 序列

当某一列的值需要在连续创建的模型之间有所变化时，请使用 `Sequence`。该函数接收 faker、每个模型以及模型在本次调用中从零开始的索引。例如，下面的代码创建了十个用户，其中每隔一个用户就是未验证状态：

```go
users := client.CreateMany(10, factories.User.Sequence(func(_ *factory.Faker, user *models.User, i int) {
	if i%2 == 1 {
		user.EmailVerifiedAt = nil
	}
}))
```

<a id="factory-relationships" name="factory-relationships"></a>
## 工厂关联关系

大多数测试都需要关联的数据行，例如带有几篇文章的用户或带有标签的文章。工厂的关联方法会随模型一起创建这些数据行。与 `model.Load` 一样，每个方法都接收蛇形命名（snake case）的关联字段名，例如 `User` 对应 `"user"`，`Posts` 对应 `"posts"`。如果模型没有该名称的关联，或关联类型不正确，该方法会 panic 并给出指明修复方式的消息，从而让第一个使用该工厂的测试就能发现错误。

<a id="has-one-and-has-many" name="has-one-and-has-many"></a>
### 一对一与一对多

使用 `Has` 可以通过 `has_one` 或 `has_many` 关联为每个模型创建关联的子模型。向 `Has` 传入关联名称、要创建的子模型数量以及它们的工厂：

```go
user := client.Create(factories.User.Has("posts", 3, factories.Post.State(factories.Published)))

fmt.Println(len(user.Posts)) // 3
```

Laravel 会将每个子模型的外键设置为新父模型的 ID，因此文章工厂自身的 `For("user", User)` 不会再创建另一个用户。返回的模型持有工厂写入的关联数据，因此无需额外查询，`user.Posts` 就会包含这三篇文章，且每篇文章的 `User` 也会持有这个新用户。通过 `morph_one` 或 `morph_many` 关联创建的子模型也会自动设置其类型列和 `morph_to` 字段。你可以嵌套调用 `Has` 来构建多层级树形结构：

```go
users := client.CreateMany(5, factories.User.Has(
	"posts", 3, factories.Post.Has("comments", 2, factories.Comment),
))
```

这会在一个事务中创建 5 个用户、15 篇文章和 30 条评论。

由于 [`has_one`](/go/docs/0.x/model-relationships#has-one-and-has-many) 关联只持有单个模型（例如用户的 `Profile *Profile` 字段），请使用 `HasOne`：

```go
user := client.Create(factories.User.HasOne("profile", factories.Profile))
```

<a id="belongs-to" name="belongs-to"></a>
### 从属关联

使用 `For` 可以通过 `belongs_to` 关联为创建的模型指定父模型。`For` 既可以接收一个已存在的模型，也可以接收另一个工厂：

```go
user := client.Create(factories.User)

posts := client.CreateMany(3, factories.Post.For("user", user))

posts = client.CreateMany(3, factories.Post.For("user", factories.User.State(factories.Unverified)))
```

第一次调用将所有三篇文章都归属于 `user`。第二次调用为每篇文章创建一个未验证的用户。在这两次调用中，`Post` 工厂里的 `For("user", User)` 都不会运行，因为在同一关联上后续调用的 `For` 会覆盖它。如果要让多个模型共享同一个新父模型，请像第一次调用那样先创建父模型，再将该模型传入。

`For` 也支持 [`morph_to`](/go/docs/0.x/model-relationships#polymorphic-relationships) 关联，可以传入实现了该关联接口的任意模型的实例或工厂。`For` 会连同键一起设置类型列：

```go
video := client.Create(factories.Video)

comments := client.CreateMany(3, factories.Comment.For("commentable", video))

comments = client.CreateMany(3, factories.Comment.For("commentable", factories.Post))
```

第一次调用将所有三条评论都关联到 `video` 上，第二次调用则为每条评论创建一篇文章。当你向 `For` 传入一个 ID 为零的模型时，它会触发 panic，因为尚未存在的模型不能作为父模型。请先创建该模型，或传入它的工厂。

<a id="belongs-to-many" name="belongs-to-many"></a>
### 多对多关联

通过 `belongs_to_many` 关联，`Has` 会创建新的关联模型，并使用中间表行将它们逐一链接起来。要链接已经存在的模型，请将这些模型（或它们的键）传递给 `Attach`：

```go
post := client.Create(factories.Post.Has("tags", 3, factories.Tag))

tags := client.CreateMany(3, factories.Tag)

posts := client.CreateMany(5, factories.Post.Attach("tags", tags[0], tags[1], tags[2]))
```

第二次调用会将相同的三个标签链接到这五篇文章中的每一篇，且每篇返回的文章都会持有其标签。要在中间表上设置额外的列（例如标签是否固定到文章上），请使用 `HasWith`，它接收一个函数，该函数根据关联模型从零开始的索引返回每个中间表行的值。在此示例中，第一个标签被固定，而第二个没有：

```go
post := client.Create(factories.Post.HasWith("tags", 2, factories.Tag, func(i int) db.Values {
	return db.Values{"pinned": i == 0}
}))
```

要在链接已存在的标签时设置中间表行的列，请向 `AttachWith` 传入一个将每个标签的键映射到其值的 map，就像 [`model.AttachWith`](/go/docs/0.x/model-relationships#writing-join-row-columns) 所接收的那样：

```go
posts := client.CreateMany(5, factories.Post.AttachWith("tags", map[int64]db.Values{
	tags[0].ID: {"pinned": true},
	tags[1].ID: {"pinned": false},
}))
```

`Has` 和 `Attach` 也适用于 [`morph_to_many` 和 `morphed_by_many`](/go/docs/0.x/model-relationships#many-to-many-polymorphic-relationships) 关联，并会在每个中间表行上设置类型列。

<a id="recycling-models" name="recycling-models"></a>
### 复用模型

当一条评论同时从属于一个用户和一篇文章，且该文章也从属于一个用户时，使用其工厂创建一条评论通常会创建两个独立的用户。`Recycle` 会将一个已存在的模型传递给本次创建过程里的每一个 `For`（包括父模型自身的工厂），只要该 `For` 原本会创建一个相同类型的模型：

```go
user := client.Create(factories.User)

comments := client.CreateMany(3, factories.Comment.Recycle(user))
```

现在每条评论和每篇文章都属于 `user`。`Recycle` 还会作用于你传递给 `For` 的工厂，因此 `factories.Comment.For("commentable", factories.PublishedPost).Recycle(user)` 会为每条评论创建一篇由 `user` 发布的文章。你也可以向 `Recycle` 传入一个切片（例如 `users`），以便为每个父模型随机从中挑选一个模型。

<a id="after-creating-callbacks" name="after-creating-callbacks"></a>
## 创建后回调

当创建模型需要执行超出其列和直接关联之外的操作时，请使用 `AfterCreating` 在创建事务内部对每个已创建的模型运行一个函数。例如，下面的 `Admin` 工厂会查找或创建一个共享的 `admin` 角色，并将其链接到它创建的每个用户：

```go
// database/factories/user.go
var Admin = User.AfterCreating(func(ctx context.Context, user *models.User) error {
	role, _, err := model.FirstOrCreate[models.Role](ctx, db.Values{"name": "admin"}, nil)
	if err != nil {
		return err
	}

	return model.Attach(ctx, user, "roles", role)
})
```

该函数会接收每个模型，且工厂通过 `Has` 写入的关联均已加载完毕。请使用该函数的 `ctx` 进行写入，这样相关操作就会加入创建的事务中。如果该函数返回错误，整个创建过程都会回滚，调用方将收到该错误。

<a id="inserting-many-rows" name="inserting-many-rows"></a>
## 批量插入多行

当你需要填充数千行数据且不需要将其作为模型返回时，请调用 `InsertMany` 代替 `CreateMany`。它通过批量多行插入写入数据，且仅返回一个错误。例如，下面这个[数据填充器](#using-factories-in-seeders)将一万条评论分配给十个用户和五十篇文章：

```go
func comments(ctx context.Context) error {
	users, err := factories.User.CreateMany(ctx, 10)
	if err != nil {
		return err
	}

	posts, err := factories.Post.Recycle(users).CreateMany(ctx, 50)
	if err != nil {
		return err
	}

	return factories.Comment.Recycle(users, posts).InsertMany(ctx, 10_000)
}
```

`InsertMany` 会设置时间戳，但会跳过钩子、事件和 `AfterCreating` 回调。由于它无法创建关联模型，请通过 `Recycle`、向 `For` 传入模型或使用设置外键的状态，为工厂提供已存在的父模型。否则，`InsertMany` 会在写入任何行之前返回错误。在测试中，`client.InsertMany` 以相同的方式写入数据行，并在发生错误时使测试失败。
<a id="fake-data" name="fake-data"></a>
## 模拟数据

工厂定义、状态和序列会接收一个 `*factory.Faker`，它在每次运行时生成逼真的随机值：

| 方法 | 返回值 |
| --- | --- |
| `Name()`, `FirstName()`, `LastName()`, `UserName()` | 人名，或其中的一部分 |
| `Email()` | 位于 `example.com`、`example.org` 或 `example.net` 下的邮箱地址，无法实际接收邮件 |
| `Word()`, `Words(5)`, `Slug()`, `Sentence()`, `Paragraph()`, `Paragraphs(3)` | Lorem ipsum 占位文本，其中 slug 为由连字符连接的三个单词 |
| `Number(1, 100)`, `Decimal(1, 999, 2)`, `Float(0, 5)` | 指定范围内的 `int`、小数点后有两位的 `numeric.Decimal` 或 `float64` |
| `Boolean(25)` | 有 25% 的概率返回 `true` |
| `Pick("draft", "review", "live")` | 参数中的某一个值 |
| `Past(30 * 24 * time.Hour)`, `Future(7 * 24 * time.Hour)`, `Between(start, end)` | 早于或晚于应用当前时间的 `time.Time`，或介于两个时间之间的值 |
| `PastDate(30 * 24 * time.Hour)`, `FutureDate(365 * 24 * time.Hour)`, `DateBetween(start, end)` | 早于或晚于今天的 `date.Date`，或介于两个日历日期之间的值 |
| `Company()`, `StreetAddress()`, `City()`, `State()`, `PostalCode()`, `Country()`, `CountryCode()`, `PhoneNumber()` | 通讯录相关数据 |
| `URL()`, `IPv4()`, `IPv6()` | 保留用于示例和文档的 Web 与网络地址 |
| `UUID()`, `ULID()`, `Alphanumeric(10)` | 标识符 |
| `Password()` | `"password"` 的哈希值 |

<a id="unique-values" name="unique-values"></a>
### 唯一值

对于带有唯一索引的列（例如 `email`），请在调用方法前先调用 `Unique()`，这样 faker 就不会重复生成相同的值：

```go
Email: fake.Unique().Email(),
```

当连续多次生成重复值时，`Unique()` 会附加一个数字（例如 `ayla.hirthe.2@example.net`），从而确保不会耗尽可用值。`Unique().Number(..)` 和 `Unique().Alphanumeric(..)` 无法在不改变值格式的情况下附加数字，因此一旦其取值范围接近耗尽便会触发 panic。请注意，`Unique()` 仅跟踪 faker 已生成的值，不会检查数据库表中已有的记录。

<a id="passwords" name="passwords"></a>
### 密码

`Password()` 返回 `"password"` 的 bcrypt 哈希值，因此测试可以使用该密码以工厂创建的用户身份登录。faker 会使用应用的[哈希器](/go/docs/0.x/hashing)计算一次密码哈希并复用该结果，因此创建 1,000 个测试用户只需计算一次哈希，而不是 1,000 次。

<a id="repeatable-values" name="repeatable-values"></a>
### 可重复值

当测试因某个模拟值而失败时，你会希望下一次运行依然在同一个值上失败。测试客户端会根据测试名称为 faker 设置随机种子，因此每次运行测试时都会得到相同的模拟值。

如果你希望在测试之外（例如构建演示数据库的数据填充器中）也能获得相同的值，可以通过 `factory.WithFaker` 为工厂提供一个带有自定义 `Seed` 的 faker：

```go
ctx = factory.WithFaker(ctx, &factory.Faker{Hasher: hash.From(ctx), Seed: 42})
```

<a id="testing-with-factories" name="testing-with-factories"></a>
## 在测试中使用工厂

在测试中，你可以使用工厂来准备数据库数据、发送请求，并使用 `AssertModelExists`、`AssertModelMissing` 以及其他[数据库断言](/go/docs/0.x/testing#database-assertions)来验证结果：

```go
// tests/feature/posts_test.go
package feature_test

import (
	"fmt"
	"testing"

	"app/database/factories"
	"app/tests"
)

func TestUsersCanDeleteTheirPosts(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)
	post := client.Create(factories.Post.For("user", user))

	client.ActingAs(&user).Delete(fmt.Sprintf("/posts/%d", post.ID)).AssertRedirect("/posts")

	client.AssertModelMissing(&post)
}
```

由于模拟值在不同测试之间会有所变化，请针对测试中显式设置的值进行断言，或直接从工厂返回的模型中读取值（例如 `user.Email`）。
