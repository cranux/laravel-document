# 数据库：模型

- [简介](#introduction)
- [声明模型](#declaring-models)
    - [表名与列名](#table-and-column-names)
    - [主键](#primary-keys)
    - [定义字段](#defining-fields)
    - [数据库默认值](#database-defaults)
    - [时间戳](#timestamps)
    - [枚举列](#enum-columns)
    - [JSON 列](#json-columns)
    - [跨多列的值](#values-over-several-columns)
- [检索模型](#retrieving-models)
    - [过滤模型](#filtering-models)
    - [聚合](#aggregates)
    - [与子查询比较](#comparing-with-subqueries)
    - [结果分页](#paginating-results)
    - [作用域](#scopes)
    - [分块与流式处理](#chunking-and-streaming)
    - [结果排序](#ordering-results)
    - [比较模型](#comparing-models)
- [从路由查找模型](#finding-a-model-from-a-route)
    - [自定义键名](#customizing-the-key)
    - [嵌套模型](#nested-models)
- [创建模型](#creating-models)
    - [从表单获取值](#taking-values-from-a-form)
    - [批量创建模型](#creating-many-models)
    - [查找或创建模型](#finding-or-creating-models)
    - [更新或插入（Upsert）](#upserts)
    - [复制模型](#replicating-models)
- [更新模型](#updating-models)
    - [仅更新请求发送的字段](#updating-only-the-fields-a-request-sends)
    - [保存所有列](#saving-every-column)
    - [递增列值](#incrementing-a-column)
    - [批量更新多行](#updating-many-rows)
    - [从数据库重新加载](#reloading-from-the-database)
- [删除模型](#deleting-models)
- [事务中的模型](#models-in-transactions)
- [序列化模型](#serializing-models)
- [钩子](#hooks)
- [事件](#events)
    - [静默事件](#muting-events)
    - [哪些写入操作会触发钩子和事件](#which-writes-run-hooks-and-events)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了一个对象关系映射器（ORM），用于通过普通的 Go 结构体操作数据库。每张数据库表都有一个对应的模型，让你无需编写繁琐的样板 SQL，即可简洁地查询、插入、更新和删除记录。

模型是一个 Go 结构体，其中每个字段映射到一个列，每个实例代表一行记录。模型构建于与原始数据表相同的[查询构造器](/go/docs/0.x/queries)之上，并且不需要基础结构体或代码生成。

在开始之前，请先[配置你的数据库](/go/docs/0.x/database#configuration)，并使用[数据库迁移](/go/docs/0.x/migrations)创建模型对应的数据表。模型位于应用程序的 `models` 包中，每个模型对应一个文件，与内置的 `User` 模型放在一起：

```go
// models/post.go
package models

import "time"

type Post struct {
	ID          int64      `json:"id"`
	UserID      int64      `json:"user_id"`
	Title       string     `json:"title"`
	Body        *string    `json:"body"`
	Votes       int64      `json:"votes" db:",default"`
	PublishedAt *time.Time `json:"published_at"`
	CreatedAt   time.Time  `json:"created_at"`
	UpdatedAt   time.Time  `json:"updated_at"`

	User *User `json:"user,omitzero" model:"belongs_to"`
}
```

可为空的列使用指针（`*string`、`*time.Time`），Go 会将 `NULL` 读取为 `nil`。`db:",default"` 标签用于标记具有[数据库默认值](#database-defaults)的列，使你在创建记录时可以省略该字段，并接收数据库分配的值返回。`User` 字段不是数据库列；它定义了指向撰写该文章的用户的[关联关系](/go/docs/0.x/model-relationships#belongs-to)。

你可以直接在路由处理器中查询模型。每个 `model` 函数都接收一个携带应用程序数据库连接的 `context.Context`，而 `*web.Request` 实现了 `context.Context`：

```go
package posts

import (
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Index(r *web.Request) *web.Response {
	posts, err := model.Query[models.Post]().
		WhereGt("votes", 100).
		WhereNotNull("published_at").
		Latest("published_at").
		Get(r)
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Index", inertia.Props{"posts": posts})
}
```

`Get` 返回一个 `[]models.Post`。当没有匹配的行时，它会返回一个空切片而不是 `nil`，因此 JSON 响应会序列化为 `[]` 而不是 `null`。

<a id="declaring-models" name="declaring-models"></a>
## 声明模型

模型是一个带有 `ID` 字段以及对应每个[列](#defining-fields)的字段的 Go 结构体。每个字段的 Go 类型决定了其对应列的读取和写入方式，可为空的列则使用指针（`*T`）。

模型使用标准的 `json` 结构体标签序列化为 JSON。要控制哪些字段出现在 JSON 和 Inertia 响应中，请参阅[序列化模型](#serializing-models)。

<a id="table-and-column-names" name="table-and-column-names"></a>
### 表名与列名

Laravel 会根据约定自动推断表名和列名，因此大多数模型无需额外覆盖配置：

| 约定 | 规则 | 覆盖方式 |
| --- | --- | --- |
| 表名 | 结构体名称的蛇形命名复数形式：`BlogPost` 为 `blog_posts`，`Category` 为 `categories` | 实现 `TableName() string` |
| 列名 | 字段名称的蛇形命名：`UserID` 为 `user_id`，`PublishedAt` 为 `published_at`，`GitHubToken` 为 `git_hub_token` | 在字段上添加 `db:"is_admin"` 标签 |
| 非列字段 | 被 ORM 忽略 | 使用 `db:"-"`，或用于[关联关系](/go/docs/0.x/model-relationships)的 `model` 标签 |

```go
type Person struct {
	ID    int64  `json:"id"`
	Admin bool   `json:"admin" db:"is_admin"`
	Notes string `json:"-" db:"-"`
}

func (Person) TableName() string {
	return "members"
}
```

<a id="primary-keys" name="primary-keys"></a>
### 主键

Laravel 会根据 `ID` 字段的类型和 `db` 标签来决定如何生成新的主键。大多数表使用由数据库分配的自增 `int64` 主键：

| 主键字段 | 新主键生成方式 |
| --- | --- |
| `int64`、`int32` 及其他整数类型 | 由数据库分配，例如通过 `table.ID()` 创建的自增列 |
| `uuid.UUID` | 当值为零值时，`Create`、`FirstOrCreate`、`InsertMany` 和 `Upsert` 会生成一个按时间排序的第 7 版 UUID（添加 `db:",default"` 标签可改为由数据库分配） |
| 带有 `db:",uuid"` 标签的 `string` | 当为空字符串时生成一个第 7 版 UUID 字符串 |
| 带有 `db:",ulid"` 标签的 `string` | 当为空字符串时生成一个 26 个字符的 ULID 字符串 |
| 普通 `string` 或自定义类型 | 必须在创建模型时显式提供 |

如果你在创建模型之前自行设置了 `uuid.UUID`、`db:",uuid"` 或 `db:",ulid"` 主键，Laravel 会保留你设置的值。实现了 `encoding.TextUnmarshaler` 的自定义键类型（例如 `uuid.UUID`）可以让 [`model.FromRoute`](#finding-a-model-from-a-route) 从路由参数中对其进行解析。

<a id="defining-fields" name="defining-fields"></a>
### 定义字段

模型结构体上的每个字段都对应其数据库表中的一个列。可为空的列请使用指针（`*T`），具有数据库默认值的列请使用 `db:",default"` 标签进行标记，以便在创建记录时省略它们。

例如，`Invoice` 模型可能组合了数字、精确小数、日历日期、IP 地址和时间戳：

```go
// models/invoice.go
package models

import (
	"net/netip"
	"time"
	"uuid"

	"go.laravel.com/date"
	"go.laravel.com/numeric"
)

type Invoice struct {
	ID         uuid.UUID       `json:"id"`
	Number     string          `json:"number"`
	Subtotal   numeric.Decimal `json:"subtotal"`
	Paid       bool            `json:"paid" db:",default"`
	DueOn      *date.Date      `json:"due_on"`
	BilledFrom *netip.Addr     `json:"billed_from"`
	CreatedAt  time.Time       `json:"created_at"`
	UpdatedAt  time.Time       `json:"updated_at"`
}
```

Laravel 开箱即用支持以下字段类型（其中任意类型均可作为指针 `*T` 用于可为空的列）：

| Go 类型 | 导入包 | 列类型 |
| --- | --- | --- |
| `int64`、`int32` 及其他整数类型 | 内置 | 有符号与无符号整数 |
| `float32`、`float64` | 内置 | 浮点数 |
| `numeric.Decimal` | `go.laravel.com/numeric` | 精确[小数](/go/docs/0.x/database#dates-times-and-decimals)（金额、费率） |
| `bool` | 内置 | 布尔值 |
| `string` 或自定义字符串类型 | 内置 | 文本 / `VARCHAR` 以及[枚举列](#enum-columns) |
| `[]byte` | 内置 | 二进制 / `BLOB` / `BYTEA` |
| `time.Time` | `time` | 时间戳（`TIMESTAMPTZ` / `TIMESTAMP`） |
| `date.Date` | `go.laravel.com/date` | 日历日期 |
| `uuid.UUID` | `uuid` | [UUID](/go/docs/0.x/database#enums-uuids-and-ip-addresses) |
| `netip.Addr` | `net/netip` | [IP 地址](/go/docs/0.x/database#enums-uuids-and-ip-addresses) |
| `db.JSON[T]` | `go.laravel.com/db` | [JSON 列](#json-columns) |
| `db.Vector` | `go.laravel.com/db` | 向量嵌入（`pgvector` / MariaDB） |
| `crypt.Encrypted[T]` | `go.laravel.com/crypt` | [加密列](/go/docs/0.x/encryption#encrypting-model-columns) |

实现了 `driver.Valuer` 和 `sql.Scanner` 的自定义类型也可以直接作为模型字段使用。当多个模型共享 `CreatedAt` 和 `UpdatedAt` 等列时，你可以将它们归组到一个内嵌结构体中；它的字段会像直接声明在模型上一样映射到对应的列。

<a id="database-defaults" name="database-defaults"></a>
### 数据库默认值

默认情况下，`model.Create` 会写入每一列，包括保持为零值的字段。当某个列具有数据库默认值时（例如 `status` 列的默认值为 `'draft'`），写入 Go 的零值会用 `""` 覆盖该默认值。

请为这些字段加上 `db:",default"` 标签。当带有该标签的字段保持为零值时，`model.Create` 会在 `INSERT` 语句中省略该列，从而使数据库默认值生效，然后再将存储的值读回结构体中：

```go
type Order struct {
	ID        int64     `json:"id"`
	Status    string    `json:"status" db:",default"`
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}
```

显式设置该字段（例如 `Order{Status: "paid"}`）则会写入你提供的值。你可以将 `default` 与自定义列名结合使用，例如 `db:"state,default"`。

由于 Go 无法区分显式设置的零值和被省略的字段，因此当你需要向具有默认值的列写入零值时（例如当 `active` 默认为 `true` 时使用 `Active *bool`），请使用指针类型：`nil` 表示使用数据库默认值，而指向 `false` 的指针则会写入 `false`。

<a id="timestamps" name="timestamps"></a>
### 时间戳

如果你的模型定义了 `CreatedAt` 和 `UpdatedAt` 字段（类型为 `time.Time` 或 `*time.Time`，以匹配 [`table.Timestamps()`](/go/docs/0.x/schema#column-types)），Laravel 会在执行 `model.Create` 时自动填充这两个字段，并在每次更新时刷新 `UpdatedAt`。如果你在创建模型之前显式设置了时间戳，Laravel 会保留你设置的值，这在导入历史记录时非常有用。

模型查询方法（`Update`、`Increment` 和 `Decrement`）也会自动维护 `updated_at`。原生的 [`db.Table`](/go/docs/0.x/queries) 查询不会自动设置时间戳，因此在需要时请显式提供。

<a id="enum-columns" name="enum-columns"></a>
### 枚举列

要在文本列中存储枚举，请定义一个字符串类型并为每个枚举值定义常量。具名字符串类型无需额外方法即可直接作为文本进行读写：

```go
// models/customer.go
package models

type Plan string

const (
	Free Plan = "free"
	Pro  Plan = "pro"
)

type Customer struct {
	ID    int64  `json:"id"`
	Email string `json:"email"`
	Plan  Plan   `json:"plan"`
}
```

枚举字段可直接用于查询和写入操作，例如 `WhereEq("plan", models.Pro)` 和 `db.Values{"plan": models.Pro}`。如果要存储带有额外字段的结构化值，请改用 [JSON 列](#json-columns)。

<a id="json-columns" name="json-columns"></a>
### JSON 列

当某个列存储结构化的 JSON 数据时（例如用户偏好设置或集成配置），请为其数据结构定义一个结构体，并使用 [`db.JSON[T]`](/go/docs/0.x/database#json-columns-and-types-of-your-own) 进行包装。在数据库迁移中使用 `table.JSON` 或 `table.JSONB` 来创建该列：

```go
// models/user.go
type Preferences struct {
	Theme         string `json:"theme"`
	Notifications bool   `json:"notifications"`
}

type User struct {
	ID          int64                `json:"id"`
	Email       string               `json:"email"`
	Preferences db.JSON[Preferences] `json:"preferences"`
}
```

`model.Create` 会将该值序列化为 JSON，读取模型时会将其解码到 `user.Preferences.V` 中。若要原地更新单个嵌套键而不替换整个 JSON 文档，可以在 [`model.Update`](#updating-models) 中使用箭头表示法（`column->key`）。调用 `model.Update` 会在 SQL 中写入变更并重新加载结构体上的该列，而在查询上调用 `Update` 则会在单条语句中更新所有匹配的行：

```go
err := model.Update(r, &user, db.Values{"preferences->theme": "dark"})

_, err = model.Query[models.User]().
	WhereEq("id", user.ID).
	Update(r, db.Values{"preferences->notifications": false})
```

你也可以使用相同的箭头表示法按 JSON 键来过滤模型：

```go
darkModeUsers, err := model.Query[models.User]().
	WhereEq("preferences->theme", "dark").
	Get(r)
```

要了解更多关于 JSON 路径表达式、`WhereJSONContains` 和 `WhereJSONLength` 的信息，请参阅[查询构造器的 JSON 列章节](/go/docs/0.x/queries#json-columns)。

<a id="values-over-several-columns" name="values-over-several-columns"></a>
### 跨多列的值

当一个值跨越多个列时——例如包含金额和货币的价格，且你希望分别对其进行求和和建索引——可以定义一个包含这些列的结构体，并用 `db:",embed"` 标签标记模型字段：

```go
// models/order.go
type Money struct {
	Amount   int64  `json:"amount"`
	Currency string `json:"currency"`
}

type Order struct {
	ID       int64 `json:"id"`
	Total    Money `json:"total" db:",embed"`
	Refunded Money `json:"refunded" db:"refund,embed"`
}
```

默认情况下，Laravel 会为每个内嵌列加上模型字段的列名作为前缀，因此 `Total` 会映射到 `total_amount` 和 `total_currency`，而 `Refunded`（带有 `db:"refund,embed"` 标签）会映射到 `refund_amount` 和 `refund_currency`。若要直接使用内嵌结构体的列名而不加前缀，请采用匿名嵌入方式（`struct { ID int64; Money }`）。

传入一个 `Money` 值即可在 `model.Create`、`model.Update` 和 `WhereEq` 中填充其所有底层列，同时各个子列也可以直接按名称进行过滤、排序或提取：

```go
order := models.Order{Total: models.Money{Amount: 1500, Currency: "USD"}}
err := model.Create(r, &order)

err = model.Update(r, &order, db.Values{"refund": models.Money{Amount: 500, Currency: "USD"}})

matching, err := model.Query[models.Order]().WhereEq("total", order.Total).Get(r)
large, err := model.Query[models.Order]().WhereGt("total_amount", 1000).Get(r)
```

JSON 序列化会将内嵌字段表示为嵌套对象（例如 `"total": {"amount": 1500, "currency": "USD"}`）。`db:",embed"` 标签同样适用于 [`db.Table`](/go/docs/0.x/queries) 查询。

<a id="retrieving-models" name="retrieving-models"></a>
## 检索模型

一旦你声明了模型并迁移了对应的数据表，就可以使用 `model.Query` 和 `Get` 从表中检索所有记录：

```go
posts, err := model.Query[models.Post]().Get(r)
```

如需过滤、排序、限制数量或[分页](/go/docs/0.x/pagination)，请在调用 `Get` 之前链式调用[查询构造器](/go/docs/0.x/queries)子句：

```go
posts, err := model.Query[models.Post]().
	WhereNotNull("published_at").
	Latest("published_at").
	Limit(10).
	Get(r)
```

要通过主键检索单个模型，请调用 `model.Find`。如果没有匹配的行，`Find` 会返回一个 `*db.NotFoundError`，`web.Fail` 会自动将其转换为 `404` 响应：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.Find[models.Post](r, r.PathValue("post"))
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(post)
}
```

当模型的主键来自路由参数时，通常应改用 [`model.FromRoute`](#finding-a-model-from-a-route)，当参数解析失败时（例如 `/posts/hello`），它同样会返回 `404`。如果你需要自行处理记录不存在的情况，请检查 `db.IsNotFound(err)`，它同时匹配 `*db.NotFoundError` 和 `sql.ErrNoRows`。

要在单次查询中通过 ID 检索多个模型，请将这些 ID 传给 `FindMany`。它会按查询顺序返回匹配的模型，并跳过没有对应记录的 ID：

```go
posts, err := model.Query[models.Post]().OrderBy("title").FindMany(r, form.PostIDs)
```

要检索匹配查询的第一个模型，请调用 `First`（当没有匹配行时返回 `*db.NotFoundError`）。当查询必须恰好匹配一行时，请改用 `Sole`，如果匹配到多于一行，它还会返回 `*db.MultipleRowsError`：

```go
post, err := model.Query[models.Post]().
	WhereGt("votes", 100).
	Latest("published_at").
	First(r)

post, err = model.Query[models.Post]().WhereEq("slug", slug).Sole(r)
```

要从模型切片中提取主键，请将该切片传给 `model.Keys`：

```go
users, err := model.Query[models.User]().OrderBy("name").Limit(10).Get(r)
if err != nil {
	return web.Fail(err)
}

posts, err := model.Query[models.Post]().WhereIn("user_id", model.Keys(users)).Get(r)
```

要检索单列而不加载完整的模型，可以调用 `Pluck` 获取值切片，或调用 `Value` 获取第一个匹配行的值：

```go
titles, err := model.Query[models.Post]().OrderBy("title").Pluck[string](r, "title")

title, err := model.Query[models.Post]().WhereEq("id", 1).Value[string](r, "title")
```

> [!NOTE]
> 模型查询会选择所有列来填充结构体。若要包含来自关联行的计算值（例如每篇文章的评论数），请使用 [`WithCount` 及其他关联聚合方法](/go/docs/0.x/model-relationships#counting-related-models)。若要仅查询部分列到自定义结构体中，请改用 [`db.Table`](/go/docs/0.x/queries#retrieving-rows)。
<a id="filtering-models" name="filtering-models"></a>
### 过滤模型

使用运算符辅助方法（`WhereEq`、`WhereNe`、`WhereLt`、`WhereLe`、`WhereGt`、`WhereGe`）或带显式运算符的 `Where` 来缩小结果范围。链式调用的每个子句都会以 `AND` 组合：

```go
posts, err := model.Query[models.Post]().
	WhereEq("user_id", user.ID).
	WhereGe("votes", 10).
	WhereNotNull("published_at").
	Get(r)
```

模型查询支持与查询构造器相同的条件：

| 方法 | 匹配该列满足以下条件的模型 |
| --- | --- |
| `WhereEq`、`WhereNe`、`WhereLt`、`WhereLe`、`WhereGt`、`WhereGe` | 使用 `=`、`<>`、`<`、`<=`、`>` 或 `>=` 与 `value` 比较 |
| `Where(column, operator, value)` | 使用 `=`、`<>`、`<`、`<=`、`>`、`>=`、`like` 或 `not like` 与 `value` 比较 |
| `WhereIn(column, values)`、`WhereNotIn` | 在（或不在）切片或[子查询](#comparing-with-subqueries)中；空切片不匹配任何行 |
| `WhereBetween(column, low, high)` | 介于两个值之间 |
| `WhereNull(column)`、`WhereNotNull` | 为（或不为）`NULL` |
| `WhereLike(column, pattern, caseSensitive)` | 匹配 `like` 模式（还提供 `OrWhereLike`、`WhereNotLike` 和 `OrWhereNotLike`） |
| `WhereColumn(first, operator, second)` | 与同一行上的另一列比较 |
| `WherePast(column)`、`WhereFuture` | 早于（或晚于）当前时间 |
| `WhereToday(column)`、`WhereBeforeToday`、`WhereAfterToday` | 在 UTC 时间的今天之内、之前或之后 |

使用 `OrWhere`（以及 `OrWhereEq`、`OrWhereGt` 等）以 `OR` 连接条件，并使用 `WhereGroup` 将分组条件包裹在括号中：

```go
posts, err := model.Query[models.Post]().
	WhereNotNull("published_at").
	WhereGroup(func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereGt("votes", 100).OrWhereEq("user_id", user.ID)
	}).
	Get(r)
```

Laravel 会在你构建查询时对照模型的 Schema 验证每个列名，并在出现拼写错误时立即 panic：

```text
model: Post has no column "vots": its columns are id, user_id, title, body, votes, published_at, created_at, updated_at
```

由于未知列名会导致 panic，请务必在将用户提供的列名（例如排序参数）传递给查询子句之前，先对照允许列表进行验证。

要按连接的表进行过滤，请在其列名前加上表名作为前缀。未加前缀的列指向模型自身的表：

```go
posts, err := model.Query[models.Post]().
	Join("users", "users.id", "=", "user_id").
	WhereEq("users.active", true).
	Get(r)
```

对于查询方法未涵盖的特定于数据库的表达式，请使用 `WhereRaw`（它会跳过列名验证）：

```go
posts, err := model.Query[models.Post]().
	WhereGt("votes", 100).
	WhereRaw("extract(dow from created_at) = ?", 1).
	Get(r)
```

模型查询是不可变值：每个子句都会返回一个新的构造器而不会修改原始构造器，因此你可以将基础查询存储在变量中，并从中派生出多个查询。

<a id="aggregates" name="aggregates"></a>
### 聚合

模型查询暴露了与 [`db.Table` 查询](/go/docs/0.x/queries#aggregates) 相同的聚合方法：`Count`、`CountDistinct`、`Exists`、`Sum`、`Avg`、`Min` 和 `Max`。`Sum`、`Avg`、`Min` 和 `Max` 接收其结果类型作为类型参数：

```go
published, err := model.Query[models.Post]().WhereNotNull("published_at").Count(r)

hasDrafts, err := model.Query[models.Post]().WhereNull("published_at").Exists(r)

totalVotes, err := model.Query[models.Post]().Sum[int64](r, "votes")
averageVotes, err := model.Query[models.Post]().Avg[*float64](r, "votes")
topVotes, err := model.Query[models.Post]().Max[*int64](r, "votes")
```

当没有行匹配时，`Sum` 返回 `0`。由于 SQL 在空集合上对 `Avg`、`Min` 和 `Max` 返回 `NULL`，当查询可能匹配零行时，请请求指针类型（例如 `*float64` 或 `*int64`）。

<a id="comparing-with-subqueries" name="comparing-with-subqueries"></a>
### 与子查询比较

当过滤条件依赖于另一张表中的值或跨行聚合时，请在模型查询（或 `db.Table` 查询）上调用 `Select`，并将其直接传递给 `WhereIn` 或 `Where`，以便数据库在单条语句中将其作为子查询求值：

```go
banned := model.Query[models.User]().WhereEq("banned", true).Select("id")

posts, err := model.Query[models.Post]().WhereIn("user_id", banned).Get(r)

average := db.Table("posts").SelectRaw("avg(votes)")

popular, err := model.Query[models.Post]().WhereGt("votes", average).Get(r)
```

与所有其他子句一样，`Select` 会对照模型的字段验证其列名。

<a id="paginating-results" name="paginating-results"></a>
### 结果分页

对于长模型列表，请将 `Get` 替换为 `Paginate`，以返回一页记录以及分页元数据。`r.Page` 会从请求中读取当前页码：

```go
posts, err := model.Query[models.Post]().
	WhereNotNull("published_at").
	Latest("published_at").
	Paginate(r, r.Page(15))
```

你也可以使用 `SimplePaginate` 来获取不带总行数的上一页和下一页链接，或者对大型数据集使用 `CursorPaginate`。要了解有关渲染分页链接和自定义 URL 的更多信息，请参阅[分页指南](/go/docs/0.x/pagination)。

<a id="scopes" name="scopes"></a>
### 作用域

作用域允许你将可复用的查询约束作为普通函数封装在模型旁边，并使用 `Scope` 应用它们：

```go
// models/post.go
func Popular(q *model.Builder[Post]) *model.Builder[Post] {
	return q.WhereGt("votes", 100)
}

func Published(q *model.Builder[Post]) *model.Builder[Post] {
	return q.WhereNotNull("published_at")
}
```

```go
posts, err := model.Query[models.Post]().
	Scope(models.Popular).
	Scope(models.Published).
	Latest("published_at").
	Get(r)
```

对于带参数的作用域，返回一个作用域函数：

```go
func By(userID int64) func(*model.Builder[Post]) *model.Builder[Post] {
	return func(q *model.Builder[Post]) *model.Builder[Post] {
		return q.WhereEq("user_id", userID)
	}
}
```

要根据运行时输入有条件地应用子句，请使用 `When`：

```go
posts, err := model.Query[models.Post]().
	When(search != "", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereLike("title", "%"+search+"%", false)
	}).
	Get(r)
```

<a id="chunking-and-streaming" name="chunking-and-streaming"></a>
### 分块与流式处理

在[控制台命令](/go/docs/0.x/console)或后台任务中处理数千行数据时，请分批加载记录，而不是将整张表保存在内存中。`ChunkByID` 会按主键顺序分页遍历表，因此你可以在迭代时安全地更新或删除行：

```go
func DeleteUnvotedPosts(ctx context.Context) error {
	unvoted := model.Query[models.Post]().WhereEq("votes", 0)

	for posts, err := range unvoted.ChunkByID(ctx, 100) {
		if err != nil {
			return err
		}
		for _, post := range posts {
			if err := model.Delete(ctx, &post); err != nil {
				return err
			}
		}
	}

	return nil
}
```

`LazyByID` 在后台获取相同的分页，同时每次产出一个模型（`for post, err := range unvoted.LazyByID(ctx, 100)`）。`ChunkByIDDesc` 和 `LazyByIDDesc` 按主键值降序遍历。

`Chunk` 使用查询自身的 `OrderBy` 和 `OFFSET` 进行分页，这适用于按自定义顺序进行的只读遍历；在修改或删除会影响查询过滤条件或排序的行时，请避免使用它。`Chunk`、`ChunkByID` 和 `LazyByID` 都支持[预加载](/go/docs/0.x/model-relationships#eager-loading)。

`Cursor` 会执行单次查询，并在不缓冲分页的情况下一次流式返回一个模型。它不会预加载关联关系，并且会一直保持数据库游标打开直到迭代结束，因此请保持循环内的工作简短。

<a id="ordering-results" name="ordering-results"></a>
### 结果排序

使用 `OrderBy` 进行升序排序，使用 `OrderByDesc` 进行降序排序。链式调用会按顺序处理并列情况：

```go
posts, err := model.Query[models.Post]().
	OrderByDesc("votes").
	OrderBy("title").
	Get(r)
```

`Latest` 和 `Oldest` 按时间戳列进行降序或升序排序：

```go
posts, err := model.Query[models.Post]().Latest("created_at").Limit(10).Get(r)
```

要按另一张表中的值对模型排序（例如按用户最近一次登录时间排序），请将标量 [`db.Table`](/go/docs/0.x/queries) 子查询传递给 `OrderBySub` 或 `OrderBySubDesc`：

```go
lastLogin := db.Table("logins").
	SelectRaw("max(created_at)").
	WhereColumn("logins.user_id", "=", "users.id")

users, err := model.Query[models.User]().OrderBySubDesc(lastLogin).Get(r)
```

要按关联数量排序，请参阅[按关联数量排序](/go/docs/0.x/model-relationships#filtering-by-the-number-of-related-models)。

要按自定义的领域顺序而不是按字母或数字顺序对行进行排序（例如将紧急工单排在高优先级工单之前），请使用 `InOrderOf`。值不在列表中的行会排在最后：

```go
// models/ticket.go
package models

import "time"

type Priority string

const (
	Low    Priority = "low"
	Medium Priority = "medium"
	High   Priority = "high"
	Urgent Priority = "urgent"
)

type Ticket struct {
	ID        int64     `json:"id"`
	Priority  Priority  `json:"priority"`
	CreatedAt time.Time `json:"created_at"`
}
```

```go
tickets, err := model.Query[models.Ticket]().
	InOrderOf("priority", models.Urgent, models.High).
	OrderBy("created_at").
	Get(r)
```

这会先返回紧急工单，然后是高优先级工单，接着是低优先级和中等优先级工单一起排列，并在每组内按最早创建时间优先排序。

<a id="comparing-models" name="comparing-models"></a>
### 比较模型

要检查两个模型实例是否代表同一条数据库行（例如验证评论作者是否也是帖子的作者），请将指针传递给 `model.Is`：

```go
post, err := model.Query[models.Post]().With("user", "comments.user").Find(r, r.PathValue("post"))
if err != nil {
	return web.Fail(err)
}

for _, comment := range post.Comments {
	fromAuthor := model.Is(comment.User, post.User)
	// ...
}
```

`model.Is` 会比较主键并忽略内存中的字段更改，当任一指针为 `nil` 或任一模型的 ID 为零值时返回 `false`。要在测试中比较字段值，请使用 `==` 或 `cmp.Diff`。

<a id="finding-a-model-from-a-route" name="finding-a-model-from-a-route"></a>
## 从路由查找模型

对于通过键引用模型的路由（例如 `/posts/{post}`），`model.FromRoute` 会解析路由参数并加载匹配的记录：

```go
// routes/web.go
route.Get("/posts/{post}", posts.Show).Name("posts.show")
```

```go
func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Show", inertia.Props{"post": post})
}
```

`FromRoute` 会将参数解析为模型 `ID` 字段的类型，并在解析失败或没有匹配行时返回 `*db.NotFoundError`（一个 `404` 响应）。当你已经拥有类型化的键（例如 `post.UserID`）时，请直接调用 `model.Find`：

```go
author, err := model.Find[models.User](r, post.UserID)
```

<a id="customizing-the-key" name="customizing-the-key"></a>
### 自定义键

如果某个模型的每条路由都应该通过 `id` 之外的列（例如 `slug`）进行解析，请在模型上实现 `RouteKeyName() string`：

```go
// models/post.go
func (Post) RouteKeyName() string { return "slug" }
```

当你传递该模型时，URL 生成会自动遵循 `RouteKeyName`：

```go
return web.RedirectRoute("posts.show", "post", &post) // /posts/hello-world
```

要在单个路由上按另一列进行绑定，同时在其他地方保留 `id`，请在路由路径中的冒号后指定列名：

```go
// routes/web.go
route.Get("/blog/{post:slug}", posts.Show).Name("blog.show")
```

你也可以使用 `model.FromRouteBy` 显式指定列名，或通过模型查询来限定查找范围（对不匹配查询的记录返回 `404`）：

```go
post, err := model.FromRouteBy[models.Post](r, "post", "slug")

post, err = model.Query[models.Post]().Scope(models.Published).FromRoute(r, "post")
```

<a id="nested-models" name="nested-models"></a>
### 嵌套模型

对于诸如 `/users/{user}/posts/{post}` 的嵌套路由，请通过父模型的[关联关系](/go/docs/0.x/model-relationships#querying-related-models)解析子模型。对其他用户帖子的请求将返回 `404`，并且两个用户可以各自拥有具有相同 slug 的帖子：

```go
func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	post, err := model.Related[models.Post](&user, "posts").FromRoute(r, "post")
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Show", inertia.Props{"user": user, "post": post})
}
```

这也适用于 `belongs_to_many` 关联关系（例如 `/teams/{team}/members/{user}`），仅匹配该团队的成员。

<a id="creating-models" name="creating-models"></a>
## 创建模型

`model.Create` 会插入一行，并使用其生成的主键、[时间戳](#timestamps)和[数据库默认值](#database-defaults)填充结构体：

```go
post := models.Post{Title: "My first post", UserID: user.ID}
if err := model.Create(r, &post); err != nil {
	return web.Fail(err)
}

return web.RedirectRoute("posts.show", "post", &post)
```

当插入违反唯一约束（例如重复的电子邮件地址）时，`db.IsUniqueViolation(err)` 会返回 `true`，以便你可以返回友好的验证错误，而不是让请求失败。

<a id="taking-values-from-a-form" name="taking-values-from-a-form"></a>
### 从表单获取值

当根据请求输入创建模型时，客户端可能会提交表单从未渲染过的字段。请将请求验证到一个专用的表单结构体中，并仅将允许的字段复制到模型中：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type StorePost struct {
	Title string `json:"title"`
	Body  string `json:"body"`
}

func (f *StorePost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(255)),
		rule.Field(&f.Body, rule.Required),
	)
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StorePost]()
	if err != nil {
		return web.Fail(err)
	}

	post := models.Post{Title: form.Title, Body: &form.Body}
	if err := model.Create(r, &post); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("posts.show", "post", &post)
}
```

切勿将请求输入直接验证到模型结构体中，因为那样会允许客户端填充 `votes` 或 `is_admin` 等敏感列。

<a id="creating-many-models" name="creating-many-models"></a>
### 创建多个模型

要在单个事务中插入多个模型，请将切片传递给 `model.CreateMany`。每条记录都会运行其[钩子](#hooks)、分发其[事件](#events)并接收其生成的键；如果任何插入失败，事务会回滚且切片保持不变：

```go
posts := []models.Post{
	{Title: "Release notes", UserID: user.ID},
	{Title: "Upgrade guide", UserID: user.ID},
}
if err := model.CreateMany(r, posts); err != nil {
	return web.Fail(err)
}

// posts[0].ID and posts[1].ID hold the new IDs...
```

对于插入数千行数据的批量导入或数据填充器，请改用 `model.InsertMany`。它会执行多行 `INSERT` 语句而不读回生成的键，并且跳过[钩子](#hooks)和[事件](#events)。

要通过关联关系创建模型，请参阅[创建关联模型](/go/docs/0.x/model-relationships#creating-related-models)。

<a id="finding-or-creating-models" name="finding-or-creating-models"></a>
### 查找或创建模型

要检索匹配一组属性的记录，或者在不存在匹配行时创建它，请调用 `model.FirstOrCreate`。先传入查找属性，再传入用于新行的任何附加属性（如果不需要则传入 `nil`）：

```go
// models/tag.go
type Tag struct {
	ID        int64     `json:"id"`
	Slug      string    `json:"slug"`
	Name      string    `json:"name"`
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}
```

```go
tag, _, err := model.FirstOrCreate[models.Tag](r,
	db.Values{"slug": form.Slug},
	db.Values{"name": form.Name},
)
```

`model.UpdateOrCreate` 接收相同的参数，在找到匹配项时会使用第二组属性更新现有行：

```go
tag, _, err := model.UpdateOrCreate[models.Tag](r,
	db.Values{"slug": form.Slug},
	db.Values{"name": form.Name},
)
```

这两个函数都会返回一个 `bool`，用于指示是否创建了新行：

```go
user, created, err := model.FirstOrCreate[models.User](r,
	db.Values{"email": profile.Email},
	db.Values{"name": profile.Name},
)
if err != nil {
	return web.Fail(err)
}

if created {
	// Queue the welcome email to user.Email...
}
```

请为查找列（例如 `slug` 或 `email`）添加唯一索引，以便并发请求无法插入重复行；当两个请求发生竞争时，唯一约束会捕获冲突，第二次调用会返回第一次调用创建的行。

<a id="upserts" name="upserts"></a>
### Upsert

要在单条 SQL 语句中插入新行并更新现有行（例如同步产品源），请使用模型、唯一标识列以及冲突时要更新的列来调用 `model.Upsert`：

```go
func ImportProducts(ctx context.Context) error {
	products := []models.Product{
		{SKU: "TSHIRT-M", Name: "T-shirt, medium", Price: 2500},
		{SKU: "TSHIRT-L", Name: "T-shirt, large", Price: 2500},
	}

	_, err := model.Upsert(ctx, products, []string{"sku"}, "name", "price")

	return err
}
```

标识列必须具有唯一索引。发生冲突时，`Upsert` 会将列出的列连同 `updated_at` 一起更新（如果未传入要更新的列，则更新除 `id` 和 `created_at` 之外的所有非标识列）。与 `InsertMany` 一样，`Upsert` 不会填充生成的 ID，也不会运行钩子和事件。

<a id="replicating-models" name="replicating-models"></a>
### 复制模型

要将现有模型复制为新行（例如从收货地址创建账单地址），请调用 `model.Replicate`。它会返回一个将 ID、时间戳和关联关系清零的副本，你可以修改它并使用 `model.Create` 插入：

```go
billing := model.Replicate(shipping)
billing.Kind = "billing"
billing.Instructions = nil

if err := model.Create(r, &billing); err != nil {
	return web.Fail(err)
}
```

在创建记录时，任何被你重置为零值的字段（例如 `Instructions = nil`）都会存储为 `NULL` 或该列的数据库默认值。

<a id="updating-models" name="updating-models"></a>
## 更新模型

`model.Update` 只会写入你指定的列以及 `updated_at`，然后将更新后的字段重新加载到结构体上：

```go
package posts

import (
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Update(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	form, err := r.Validate[UpdatePost]()
	if err != nil {
		return web.Fail(err)
	}

	if err := model.Update(r, &post, db.Values{"title": form.Title}); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("posts.show", "post", &post)
}
```

`model.Update` 会将每个值与模型的当前字段进行比较，当没有任何变化时跳过查询、[`Updating` 钩子](#hooks)和 [`Updated` 事件](#events)。如果该行不再存在，`Update` 会返回 `*db.NotFoundError`。

要在单条语句中更新多行，请参阅[更新多行](#updating-many-rows)。

<a id="updating-only-the-fields-a-request-sends" name="updating-only-the-fields-a-request-sends"></a>
### 仅更新请求发送的字段

对于 `PATCH` 请求或客户端仅发送其修改过的字段的部分表单，请将可选字段包裹在 [`validation.Sometimes`](/go/docs/0.x/validation#fields-a-request-may-leave-out) 中，并将它们直接传入 `db.Values`。Laravel 会解包每个存在的字段，并忽略请求未包含的任何字段：

```go
package profile

import (
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type EditProfile struct {
	Name validation.Sometimes[string]  `json:"name"`
	Bio  validation.Sometimes[*string] `json:"bio"`
}

func (f *EditProfile) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
		rule.Field(&f.Bio, rule.Max(1000)),
	)
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[EditProfile]()
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	if err := model.Update(r, user, db.Values{
		"name": form.Name,
		"bio":  form.Bio,
	}); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

使用此表单时，`{"name": "Taylor"}` 会更新 `name` 而不影响 `bio`，而 `{"bio": null}` 会清空 `bio` 而不影响 `name`。将 `Sometimes` 值直接传入 `db.Values` 适用于 `model.Update`、`model.Query[T]().Update`、`model.UpdateJoinRow`、`model.AttachWith` 和 `model.SyncWith`。

<a id="saving-every-column" name="saving-every-column"></a>
### 保存所有列

当你已经在模型结构体上修改了多个字段时，`model.Save` 会写入除 `id` 和 `created_at` 之外的所有列，刷新 `updated_at`，并重新加载存储的行：

```go
published := date.Now(r)
post.Title = "Release notes"
post.PublishedAt = &published

err := model.Save(r, &post)
```

`Save` 仅更新现有行，如果模型的 ID 为零值则会返回错误；对于新记录，请使用 `model.Create`。

<a id="incrementing-a-column" name="incrementing-a-column"></a>
### 递增列值

要在并发场景下原子地调整数值计数器（例如帖子的投票数）而不丢失更新，请使用 `model.Increment` 或 `model.Decrement`。两者都在 SQL 中运行（`votes = votes + 1`），刷新 `updated_at`，运行[钩子](#hooks)和[事件](#events)，并使用存储的值更新结构体：

```go
err := model.Increment(r, &post, "votes", 1)
err = model.Decrement(r, &post, "votes", 1)
```

对于其他 SQL 表达式，请向 `model.Update` 传入 `db.Raw`，例如 `db.Values{"rating": db.Raw("rating * ?", 1.1)}`。

<a id="updating-many-rows" name="updating-many-rows"></a>
### 更新多行

要在不将模型加载到内存的情况下通过单条 `UPDATE` 语句更新匹配查询的所有行，请在模型查询上调用 `Update`。它会自动刷新 `updated_at`（除非你显式设置了它），并返回受影响的行数：

```go
package posts

import (
	"go.laravel.com/date"
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func PublishDrafts(r *web.Request) *web.Response {
	user := r.User[models.User]()

	_, err := model.Query[models.Post]().
		WhereEq("user_id", user.ID).
		WhereNull("published_at").
		Update(r, db.Values{"published_at": date.Now(r)})
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

查询还支持 `Increment` 和 `Decrement`：

```go
changed, err := model.Query[models.Post]().WhereNotNull("published_at").Increment(r, "votes", 1)
```

查询更新会对照模型的 Schema 验证列名，并支持 [JSON 路径](#json-columns)和 `db.Raw` 表达式。由于它们直接在 SQL 中修改行而无需实例化模型，因此不会运行[钩子](#hooks)或分发[事件](#events)。查询更新不能包含表连接（join）、`OrderBy` 或 `Limit`。
<a id="reloading-from-the-database" name="reloading-from-the-database"></a>
### 从数据库重新加载

若要从数据库原地重新加载模型及所有已加载的关联，请调用 `model.Refresh`：

```go
if err := model.Refresh(r, &post); err != nil {
	return web.Fail(err)
}
```

若要在不修改现有结构体（且不重新加载关联）的情况下从数据库获取全新副本，请调用 `model.Fresh`。如果该行已被删除，两者都会返回 `*db.NotFoundError`：

```go
stored, err := model.Fresh(r, &post)
```

<a id="deleting-models" name="deleting-models"></a>
## 删除模型

若要删除模型实例，请将其传递给 `model.Delete`。如果该行已被删除，`Delete` 会返回 `*db.NotFoundError`：

```go
func Destroy(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	if err := model.Delete(r, &post); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("posts.index")
}
```

若要通过主键批量删除多个模型，同时仍触发每个模型的 [`Deleting` 钩子](#hooks)和 [`Deleted` 事件](#events)，请调用 `model.Destroy`。它会在单个事务中加载并删除匹配的行，返回已删除的记录数，并跳过不存在的 ID：

```go
deleted, err := model.Destroy[models.Post](r, form.PostIDs...)
```

若要在不加载模型的情况下直接在 SQL 中删除匹配的行，请在模型查询上调用 `Delete`。与[查询更新](#updating-many-rows)一样，查询删除会跳过钩子和事件：

```go
deleted, err := model.Query[models.Post]().WhereNull("published_at").Delete(r)
```

<a id="models-in-transactions" name="models-in-transactions"></a>
## 事务中的模型

`model` 包中的每个函数都会通过其 `context.Context` 所携带的数据库连接来执行。在 [`db.Transaction`](/go/docs/0.x/database#transactions) 内部，请将回调的 `ctx` 传递给每个模型调用，以便所有写入操作一起提交或回滚：

```go
func Vote(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	err = db.Transaction(r, func(ctx context.Context) error {
		vote := models.Vote{PostID: post.ID}
		if err := model.Create(ctx, &vote); err != nil {
			return err
		}

		return model.Increment(ctx, &post, "votes", 1)
	})
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(post)
}
```

任何传递 `r` 而非 `ctx` 的调用都会在事务之外运行，发生错误时不会回滚。

<a id="serializing-models" name="serializing-models"></a>
## 序列化模型

当模型从 `web.JSON` 返回或作为 [Inertia](/go/docs/0.x/inertia) 属性传递时，会使用标准的 `json` 结构体标签直接序列化为 JSON。

若要从 JSON 响应中隐藏敏感列（如密码哈希、记住我令牌或内部备注），请为其添加 `json:"-"` 标签。未标记 `json:"-"` 的 [`crypt.Encrypted`](/go/docs/0.x/encryption#encrypting-model-columns) 字段在序列化时会失败，以防止加密的敏感信息意外泄露到浏览器：

```go
// models/user.go
type User struct {
	ID            int64     `json:"id"`
	Name          string    `json:"name"`
	Email         string    `json:"email"`
	Password      string    `json:"-"`
	RememberToken *string   `json:"-"`
	InternalNotes *string   `json:"-"`
	CreatedAt     time.Time `json:"created_at"`
}
```

标准的 `json` 标签选项均可照常使用，包括 `omitzero`（用于省略未加载的[关联](/go/docs/0.x/model-relationships#serializing-relationships)和零值）以及自定义字段名（如 `json:"createdAt"`）。

当接口需要与模型不同的 JSON 结构时，请定义一个专用的响应结构体并通过 `web.JSON` 返回：

```go
type PublicProfile struct {
	ID   int64  `json:"id"`
	Name string `json:"name"`
}

func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(PublicProfile{ID: user.ID, Name: user.Name})
}
```

<a id="hooks" name="hooks"></a>
## 钩子

某些约束应当应用于模型的每一次写入操作，无论写入来自何处——例如保持文章的 slug 与标题同步，或阻止编辑已锁定的文章。模型钩子是指针接收器方法，会在每次单模型写入操作中于数据行变更前运行，允许你修改待写入的值或返回错误以中止写入。只需实现你需要的钩子即可：

```go
// models/article.go
package models

import (
	"context"
	"errors"
	"strings"
	"time"

	"go.laravel.com/db"
)

var ErrLocked = errors.New("the article is locked")

type Article struct {
	ID        int64     `json:"id"`
	Title     string    `json:"title"`
	Slug      string    `json:"slug"`
	Locked    bool      `json:"locked"`
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}

func (a *Article) Creating(ctx context.Context) error {
	a.Slug = slug(a.Title)

	return nil
}

func (a *Article) Updating(ctx context.Context, values db.Values) error {
	if a.Locked {
		return ErrLocked
	}
	if title, ok := values["title"].(string); ok {
		values["slug"] = slug(title)
	}

	return nil
}

func (a *Article) Deleting(ctx context.Context) error {
	if a.Locked {
		return ErrLocked
	}

	return nil
}

func slug(title string) string {
	return strings.ToLower(strings.Join(strings.Fields(title), "-"))
}
```

| 钩子 | 接收参数 | 运行时机 |
| --- | --- | --- |
| `Creating(ctx)` | 即将插入的模型 | 插入之前；插入操作会写入该钩子所做的任何更改 |
| `Updating(ctx, values)` | 当前模型和正在写入的 `db.Values` | 更新之前；更新操作会写入对 `values` 所做的任何更改 |
| `Deleting(ctx)` | 当前模型 | 删除之前 |

在 `Updating` 期间，模型仍持有其先前的值，而 `values` 包含即将写入的变更（对于 `model.Save` 则是所有列），因此请从 `values` 中读取更新后的字段。

钩子与写入操作在同一个事务中运行，且 `ctx` 携带着该事务，因此如果写入失败，钩子内部执行的任何数据库查询都会回滚。若要将类似 `ErrLocked` 的钩子错误映射到特定的 HTTP 状态码，可以在处理器中检查 `errors.Is(err, models.ErrLocked)`，或为该错误实现一个 [`StatusCode() int`](/go/docs/0.x/errors#errors-with-their-own-status) 方法。

<a id="events" name="events"></a>
## 事件

在每次单模型写入之后，Laravel 会分发一个 `model.Created[M]`、`model.Updated[M]` 或 `model.Deleted[M]` [事件](/go/docs/0.x/events)。你可以注册监听器来响应模型写入，而无需将副作用耦合到处理器中，例如每当新用户注册时发送欢迎邮件：

```go
// listeners/send_welcome_email.go
package listeners

import (
	"context"

	"go.laravel.com/model"

	"app/models"
)

func SendWelcomeEmail(ctx context.Context, e model.Created[models.User]) error {
	// Send the welcome email to e.Model.Email...

	return nil
}
```

在 `listeners.All` 中注册该监听器：

```go
// listeners/listeners.go
var All = []laravel.Listener{
	laravel.Listen(SendWelcomeEmail),
}
```

每个模型事件都会通过 `e.Model` 公开受影响的记录。在[事务](#models-in-transactions)内部，监听器会等待事务提交后才执行，并在事务回滚时跳过，从而避免为失败的注册发送邮件。若希望监听器改为在事务内部同步运行，请使用 [`laravel.ListenAtDispatch`](/go/docs/0.x/events#running-listeners-in-the-transaction) 进行注册。

`model.Updated` 事件还包含 `e.Changes` 和 `e.Changed(column)`，用于检查哪些列发生了变更及其 `Old` 和 `New` 值：

```go
func NotifyPreviousEmail(ctx context.Context, e model.Updated[models.User]) error {
	change, ok := e.Changed("email")
	if !ok {
		return nil
	}

	// Notify change.Old.(string) that the account now uses e.Model.Email...

	return nil
}
```

<a id="muting-events" name="muting-events"></a>
### 静默事件

若要在不分发模型事件的情况下执行写入操作（例如在不应发送欢迎邮件的[数据填充器](/go/docs/0.x/seeding)中），请传入 `event.Muted(ctx)`。模型钩子仍会运行，因此诸如 slug 等派生字段依然会被填充：

```go
// database/seeders/users.go
package seeders

import (
	"context"

	"go.laravel.com/event"
	"go.laravel.com/model"

	"app/models"
)

func users(ctx context.Context) error {
	users := []models.User{
		{Name: "Taylor", Email: "taylor@laravel.com"},
		{Name: "Abigail", Email: "abigail@laravel.com"},
	}

	return model.CreateMany(event.Muted(ctx), users)
}
```

<a id="which-writes-run-hooks-and-events" name="which-writes-run-hooks-and-events"></a>
### 哪些写入操作会运行钩子和事件

钩子和事件仅针对操作模型实例的写入运行。批量查询写入、`model.Upsert` 和 `model.InsertMany` 会直接在 SQL 中修改行而不实例化模型，因此它们会跳过钩子和事件：

| 写入操作 | 钩子 | 事件 |
| --- | --- | --- |
| `model.Create`、`model.CreateMany`、`model.CreateRelated` 和 `model.CreateManyRelated` | `Creating` | `Created` |
| `model.FirstOrCreate` | 插入时触发 `Creating` | 插入时触发 `Created` |
| `model.UpdateOrCreate` | 插入时触发 `Creating`，更新时触发 `Updating` | 插入时触发 `Created`，更新时触发 `Updated` |
| `model.Update`、`model.Save`、`model.Increment` 和 `model.Decrement` | `Updating` | `Updated` |
| `model.Delete` 和 `model.Destroy` | `Deleting` | 每个模型触发 `Deleted` |
| `model.Upsert`、`model.InsertMany` 以及查询上的 `Update` / `Delete` | 无 | 无 |

<a id="testing" name="testing"></a>
## 测试

在测试中，你可以使用[模型工厂](/go/docs/0.x/factories)填充记录、请求你的路由，并使用[数据库断言](/go/docs/0.x/testing#database-assertions)验证数据库状态。应用程序的 `tests.New` 辅助函数会自动[刷新数据库](/go/docs/0.x/testing#refreshing-the-database)，确保每个测试都从干净的数据库结构开始：

```go
// tests/feature/posts_test.go
func TestUsersCanDeleteTheirPosts(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)
	post := client.Create(factories.Post.For("user", user))

	client.ActingAs(&user).Delete(fmt.Sprintf("/posts/%d", post.ID)).AssertRedirect("/posts")

	client.AssertModelMissing(&post)
}
```

由于自增序列在多个测试之间会持续递增，请针对模型工厂返回的 ID（例如 `post.ID`）进行断言，而不是硬编码类似 `1` 的数字。若要了解更多关于数据库断言、刷新和填充测试数据库以及测试模型事件的内容，请参阅测试指南中的[数据库断言](/go/docs/0.x/testing#database-assertions)部分。
