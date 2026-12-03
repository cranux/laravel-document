# 数据库：查询构造器

- [简介](#introduction)
- [运行查询](#running-queries)
    - [检索行](#retrieving-rows)
    - [聚合](#aggregates)
    - [分块与流式处理](#chunking-and-streaming)
- [Select 语句](#select-statements)
- [条件](#conditions)
    - [比较列与值](#comparing-columns-and-values)
    - [组合条件](#combining-conditions)
    - [列表与范围](#lists-and-ranges)
    - [子查询与 exists](#subqueries-and-exists)
    - [JSON 列](#json-columns)
    - [日期](#dates)
    - [全文搜索](#full-text-search)
    - [向量相似度](#vector-similarity)
- [排序、分组、限制与偏移](#ordering-grouping-limit-and-offset)
- [条件子句](#conditional-clauses)
- [连接查询](#joins)
- [联合查询](#unions)
- [原生表达式](#raw-expressions)
- [插入](#inserts)
    - [更新或插入（Upsert）](#upserts)
- [更新](#updates)
- [删除](#deletes)
- [连接与事务](#connections-and-transactions)
    - [悲观锁](#pessimistic-locking)
- [调试](#debugging)

<a id="introduction" name="introduction"></a>
## 简介

大多数数据库交互归根结底都是读写数据行：列出近期文章、统计订单数量或归档非活跃记录。查询构造器允许你将这些查询构建为 Go 方法调用，并将读取到的行扫描到你自己的结构体中。

Laravel 会为你的数据库编写 SQL，将每个值绑定为参数，并在 PostgreSQL、MySQL、MariaDB 或 SQLite 上运行查询，使用与[原生查询](/go/docs/0.x/database#running-queries)相同的连接、只读副本和事务。由于[模型](/go/docs/0.x/models)构建在查询构造器之上，本页介绍的读取、更新和删除操作同样适用于模型查询。

你可以使用 `db.Table` 来开始对某张表的查询。它会返回一个 `*db.Query`，因此你可以在使用 `Get` 等方法运行查询之前链式调用各个子句。例如，这个处理器列出了最受欢迎的十篇已发布文章：

```go
// handlers/posts/posts.go
package posts

import (
	"time"

	"go.laravel.com/db"
	"go.laravel.com/web"
)

type Post struct {
	ID          int64      `json:"id"`
	UserID      int64      `json:"user_id"`
	Title       string     `json:"title"`
	Votes       int64      `json:"votes"`
	PublishedAt *time.Time `json:"published_at"`
}

func Index(r *web.Request) *web.Response {
	posts, err := db.Table("posts").
		WhereGt("votes", 100).
		WhereNotNull("published_at").
		OrderByDesc("votes").
		Limit(10).
		Get[Post](r)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(posts)
}
```

`Get` 会返回一个行切片，按名称将列与字段进行匹配，具体如[将行映射到结构体](/go/docs/0.x/database#mapping-rows-to-structs)所述。

查询是一个普通的 Go 值。每个子句方法都会返回一个新的查询，并保持原查询不变，因此你可以保存查询、将其传递给函数，并多次运行它。在你调用接收上下文（Context）的方法（如 `Get`、`Count` 或 `Update`）之前，不会向数据库发送任何请求。在处理器中，传入请求 `r`。在任务、命令或你自己的函数中，传入它所接收的 `context.Context`。查询会在该上下文所携带的数据库上运行，并加入该上下文所在的任何[事务](#connections-and-transactions)：

```go
published := db.Table("posts").WhereNotNull("published_at")

total, err := published.Count(ctx)
if err != nil {
	return err
}

posts, err := published.OrderByDesc("votes").Limit(20).Get[Post](ctx)
```

<a id="running-queries" name="running-queries"></a>
## 运行查询

<a id="retrieving-rows" name="retrieving-rows"></a>
### 检索行

以下每个方法都会运行查询，并将其读取的内容扫描到你在方括号中指定的类型中：

| 方法 | 返回值 |
| --- | --- |
| `Get[T](ctx)` | 所有行，类型为 `[]T` |
| `First[T](ctx)` | 第一行，类型为 `T`。若无匹配行则返回 `*db.NotFoundError` |
| `Find[T](ctx, id)` | `id` 列等于 `id` 的行，类型为 `T`。若无匹配行则返回 `*db.NotFoundError` |
| `Sole[T](ctx)` | 唯一匹配的行，类型为 `T`。若无匹配行则返回 `*db.NotFoundError`，若有多个匹配行则返回 `*db.MultipleRowsError` |
| `Value[V](ctx, column)` | 第一行的某一列。若无匹配行则返回 `*db.NotFoundError` |
| `Pluck[V](ctx, column)` | 所有行的某一列，类型为 `[]V` |
| `Exists(ctx)` | 是否存在任何匹配行 |

例如，你可以读取用户的电子邮箱地址，或精选文章的标题：

```go
email, err := db.Table("users").WhereEq("name", "Taylor").Value[string](ctx, "email")

titles, err := db.Table("posts").WhereEq("featured", true).Pluck[string](ctx, "title")
```

对于可能为 `NULL` 的列，请读取为指针类型，例如 `Value[*string]`，当值为 `NULL` 时其结果为 `nil`。（当扫描到已有指针中时，`GetInto`、`FirstInto`、`FindInto` 和 `SoleInto` 接受指针作为目标参数。）

`*db.NotFoundError` 会响应 `404`，因此展示单条记录的处理器只需将错误传给 `web.Fail`，无需自行检查。请向 `Find` 传入来自 `r.PathInt` 的整数，而不是来自 `r.PathValue` 的字符串，因为 PostgreSQL 会拒绝将 `hello` 这类文本用于整数列，从而导致请求返回 `500` 而非 `404`：

```go
func Show(r *web.Request) *web.Response {
	id, err := r.PathInt("post")
	if err != nil {
		return web.Fail(err)
	}

	post, err := db.Table("posts").Find[Post](r, id)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(post)
}
```

<a id="aggregates" name="aggregates"></a>
### 聚合

`Count` 和 `CountDistinct` 返回一个 `int`。`Sum`、`Avg`、`Min` 和 `Max` 则按方括号中指定的类型返回该列的聚合结果：

```go
users, err := db.Table("users").Count(ctx)

votes, err := db.Table("posts").WhereEq("user_id", 42).Sum[int64](ctx, "votes")

rating, err := db.Table("reviews").Avg[*float64](ctx, "stars")

buyers, err := db.Table("orders").WhereMonth("created_at", "=", 11).CountDistinct(ctx, "user_id")
```

当没有行匹配时，`Sum` 返回 `0`，而 `Avg`、`Min` 和 `Max` 会读取到 `NULL`。如果查询可能没有匹配行，请从这些方法中读取指针类型，例如 `Max[*int64]`，它在值为 `NULL` 时为 `nil`。

将 `decimal` 列（例如订单总额）求和到 [`numeric.Decimal`](/go/docs/0.x/database#dates-times-and-decimals) 中，这样可以保留 `float64` 会进行舍入的每一位数字：

```go
import "go.laravel.com/numeric"

revenue, err := db.Table("orders").WhereEq("status", "paid").Sum[numeric.Decimal](ctx, "total")
```

<a id="chunking-and-streaming" name="chunking-and-streaming"></a>
### 分块与流式处理

当你需要处理数千行数据时，你不会希望将它们一次性全部加载到内存中。`ChunkByID` 会返回一个按整数键列排序的分页行迭代器。每一页都从上一页最后一个键之后开始，因此循环中可以更新或删除所读取的行。请在方括号中指定行类型：

```go
type User struct {
	ID    int64
	Email string
}

inactive := db.Table("users").WhereEq("active", false)

for users, err := range inactive.ChunkByID[User](ctx, 100, "id") {
	if err != nil {
		return err
	}

	ids := make([]int64, len(users))
	for i, user := range users {
		ids[i] = user.ID
	}

	_, err = db.Table("users").
		WhereIn("id", ids).
		Update(ctx, db.Values{"archived": true})
	if err != nil {
		return err
	}
}
```

若要按键值从高到低遍历，请使用 `ChunkByIDDesc`。`LazyByID` 和 `LazyByIDDesc` 接受相同的参数，每次产出一行数据，但底层仍然每次查询一页：

```go
for user, err := range db.Table("users").LazyByIDDesc[User](ctx, 500, "id") {
	if err != nil {
		return err
	}

	fmt.Println(user.ID, user.Email)
}
```

`Chunk(ctx, size)` 则使用 limit 和 offset 进行分页，因此查询需要配合 `OrderBy`。仅当循环不会改变匹配行的集合时才应使用它。`Cursor` 会流式读取单次查询的所有行，并在循环结束前一直占用连接。在事务内部，游标循环中的查询会因 `db.ErrCursorOpen` 而失败，因此当循环内需要执行写入操作时，请先使用 `Get` 读取所有行。

<a id="select-statements" name="select-statements"></a>
## Select 语句

你可能并不总是希望从数据库表中查询所有列。使用 `Select` 指定你需要的列（包括可选的 `as` 别名），并使用 `Distinct` 仅返回唯一行。每次调用 `Select` 都会在查询已有读取列的基础上追加新列：

```go
type author struct {
	ID     int64
	Author string
}
authors, err := db.Table("users").Select("id", "users.name as author").Get[author](ctx)

roles, err := db.Table("users").Distinct().Pluck[string](ctx, "role")
```

Laravel 会为你传递给 `Select` 的每个名称加上引号，因此 `Select("count(*)")` 会读取名为 `count(*)` 的列。若要查询表达式，请使用 `SelectRaw`：

```go
type userTotal struct {
	UserID        int64
	LifetimeTotal int64
}
totals, err := db.Table("orders").
	Select("user_id").
	SelectRaw("sum(total) as lifetime_total").
	GroupBy("user_id").
	Get[userTotal](ctx)
```

> [!WARNING]
> 尽管 Laravel 会为每个表名和列名加上引号以防止 SQL 注入，但将不受信任的请求输入作为列名传递，仍然可能暴露用户本不应读取或用于排序的列。在将用户提供的列名传递给查询之前，请务必根据明确的白名单进行校验。

<a id="conditions" name="conditions"></a>
## 条件

<a id="comparing-columns-and-values" name="comparing-columns-and-values"></a>
### 比较列与值

对于常见的比较操作，可以使用运算符辅助方法；当你想显式传入运算符时，则使用 `Where`：

```go
db.Table("users").WhereEq("active", true).WhereGe("votes", 100)

db.Table("users").Where("votes", ">=", 100)
```

| 辅助方法 | `Or` 辅助方法 | 运算符 | SQL |
| --- | --- | --- | --- |
| `WhereEq(column, value)` | `OrWhereEq` | `=` | `=` |
| `WhereNe(column, value)` | `OrWhereNe` | `<>`, `!=` | `<>` |
| `WhereLt(column, value)` | `OrWhereLt` | `<` | `<` |
| `WhereLe(column, value)` | `OrWhereLe` | `<=` | `<=` |
| `WhereGt(column, value)` | `OrWhereGt` | `>` | `>` |
| `WhereGe(column, value)` | `OrWhereGe` | `>=` | `>=` |
| `Where(column, "like", value)` | `OrWhere` | `like`, `not like` | `like`, `not like` |

带有任何其他运算符的查询在运行时都会失败，因此来自变量的运算符无法注入 SQL。

`Where` 的值始终是一个绑定参数，因此其中的字符串永远不会被当作列名读取。若要比较同一行的两列（例如在创建后被编辑过的文章），请使用 `WhereColumn`：

```go
db.Table("posts").WhereColumn("updated_at", ">", "created_at")
```

`like` 运算符在 MySQL 和 SQLite 上会忽略大小写，但在 PostgreSQL 上不会，在 PostgreSQL 中 `T%` 不会匹配 `taylor`。若要让模式匹配在所有数据库上保持一致行为，请使用 `WhereLike`，其最后一个参数用于指定是否区分大小写。搜索框通常会忽略大小写，而优惠券代码可能不会，因此 `SUMMER25` 和 `summer25` 是不同的代码：

```go
db.Table("users").WhereLike("name", "%taylor%", false)
db.Table("coupons").WhereLike("code", "SUMMER%", true)
```

`WhereNotLike` 接受相同的参数，并保留不匹配的行。`OrWhereLike` 和 `OrWhereNotLike` 则使用 `or` 连接它们的条件。

`WhereNull` 用于检查是否为 `NULL`，而 `WhereNotNull` 用于检查是否为 `IS NOT NULL`。与 `nil` 进行比较（例如 `Where("deleted_at", "=", nil)`）同样会生成 `is null`：

```go
db.Table("users").WhereNotNull("email_verified_at")
```

在 SQL 中，`Where("team_id", "<>", 2)` 会排除 `team_id` 为 `NULL` 的行。当你希望包含这些行时，请使用 `WhereDistinctFrom`，它会将 `NULL` 视为一个独立的值。`WhereNotDistinctFrom` 与之相反，是一种 `NULL` 与 `NULL` 相匹配的相等比较：

```go
var teamID *int64 // nil for users without a team

db.Table("users").WhereDistinctFrom("team_id", 2)
db.Table("users").WhereNotDistinctFrom("team_id", teamID)
```

对于没有对应方法的数据库特定运算符（例如 PostgreSQL 的正则运算符 `~*`），请使用 [`WhereRaw`](#raw-expressions) 编写条件：

```go
db.Table("users").WhereRaw("email ~* ?", pattern)
```

<a id="combining-conditions" name="combining-conditions"></a>
### 组合条件

每个 `Where` 都会添加一个以 `and` 连接的条件，而 `OrWhere` 会添加一个以 `or` 连接的条件。它们的分组方式与 SQL 一致，即 `and` 优先级高于 `or`，因此 `Where(a).OrWhere(b).Where(c)` 的求值逻辑为 `a or (b and c)`。若要手动分组条件，请向 `WhereGroup` 传入一个函数，它会将该函数中添加的条件包裹在括号内：

```go
posts := db.Table("posts").
	WhereNotNull("published_at").
	WhereGroup(func(q *db.Query) *db.Query {
		return q.WhereEq("featured", true).OrWhereGe("votes", 50)
	})
```

```sql
select * from "posts" where "published_at" is not null and ("featured" = $1 or "votes" >= $2)
```

`OrWhereGroup` 会使用 `or` 连接其条件分组。当查询在 `OrWhere` 之外还有其他条件时，请将 `OrWhere` 放入分组内，这样公共函数后续添加的条件仍然能够作用于每一行。

<a id="lists-and-ranges" name="lists-and-ranges"></a>
### 列表与范围

`WhereIn` 会保留值位于切片中的行，而 `WhereNotIn` 会保留值不在切片中的行。空切片在 `WhereIn` 中不匹配任何行，在 `WhereNotIn` 中则匹配所有行：

```go
ids := []int64{3, 7, 42}

db.Table("users").WhereIn("id", ids)
db.Table("posts").WhereNotIn("status", []string{"draft", "archived"})
```

`WhereBetween` 会保留值处于闭区间范围内的行：

```go
db.Table("users").WhereBetween("votes", 1, 100)
```
<a id="subqueries-and-exists" name="subqueries-and-exists"></a>
### 子查询与存在性检查

你可以将另一个查询传递给 `WhereIn` 和 `WhereNotIn`，以根据子查询的结果进行过滤；也可以将其作为 `Where` 的值，与子查询返回的单个值进行比较。使用 `db.Table` 构建子查询，并省略实际执行查询的方法：

```go
following := db.Table("follows").Select("followed_id").WhereEq("follower_id", 42)

feed := db.Table("posts").WhereIn("user_id", following)

largest := db.Table("orders").SelectRaw("max(total)")

biggestOrders := db.Table("orders").WhereEq("total", largest)
```

当你希望将子查询放在比较运算的左侧时，可以使用 `WhereSub`。子查询通过表名配合 `WhereColumn` 来引用外层查询的列。例如，以下查询会检索所有套餐名称为 `"Pro"` 的用户：

```go
plan := db.Table("plans").Select("name").WhereColumn("plans.id", "=", "users.plan_id")

proUsers := db.Table("users").WhereSub(plan, "=", "Pro")
```

要将子查询的值作为列来查询，可以使用带别名的 `SelectSub`。例如，以下查询会同时选出每位用户的姓名及其文章总数（别名为 `posts_count`）：

```go
posts := db.Table("posts").SelectRaw("count(*)").WhereColumn("posts.user_id", "=", "users.id")

type author struct {
	Name       string
	PostsCount int64
}
authors, err := db.Table("users").Select("name").SelectSub(posts, "posts_count").Get[author](ctx)
```

要按子查询的值对行进行排序，可以使用 `OrderBySub` 或 `OrderBySubDesc`。例如，以下查询按用户最近一次登录时间列出用户，最近登录的用户排在最前：

```go
lastLogin := db.Table("logins").
	SelectRaw("max(created_at)").
	WhereColumn("logins.user_id", "=", "users.id")

users := db.Table("users").OrderBySubDesc(lastLogin)
```

`WhereExists` 匹配子查询至少返回一行的记录，而 `WhereNotExists` 匹配其余记录。例如，以下查询会检索至少下过一笔订单的每位用户：

```go
orders := db.Table("orders").WhereColumn("orders.user_id", "=", "users.id")

customers := db.Table("users").WhereExists(orders)
```

<a id="json-columns" name="json-columns"></a>
### JSON 列

在列名中使用 `->` 来读取 JSON 列内部的数据，并使用 `[n]` 来访问数组元素。包含路径的列名可用于 `Where`、`WhereIn`、`WhereNull`、`Select`、`OrderBy`、`GroupBy` 以及各类聚合方法：

```go
db.Table("users").WhereEq("options->language", "en")
db.Table("users").WhereEq("options->languages[0]", "en")
db.Table("users").WhereEq("options->notifications->mentions", true)
```

比较时请使用 JSON 文档中实际存储的类型：JSON 数值对应数字，JSON 字符串对应字符串。在 SQLite 上，`WhereEq("options->size", "3")` 不会匹配 `{"size": 3}`。

你还可以查询 JSON 数组和对象键。`WhereJSONContains` 保留数组中包含某个值（或包含切片中所有值）的行，而 `WhereJSONDoesntContain` 保留其余行。`WhereJSONContainsKey` 保留文档中存在指定键（即使其值为 `null`）的行，而 `WhereJSONDoesntContainKey` 保留其余行。`WhereJSONLength` 用于比较数组的长度：

```go
db.Table("users").WhereJSONContains("options->languages", "en")
db.Table("users").WhereJSONContains("options->languages", []string{"en", "de"})
db.Table("users").WhereJSONDoesntContainKey("options->theme")
db.Table("users").WhereJSONLength("options->languages", ">", 1)
```

当选中的 JSON 路径保存的是文本时，它会被扫描到 `string` 中。要将该路径扫描到结构体字段中，请为其指定与字段匹配的别名：

```go
type userLanguage struct {
	Name     string
	Language string
}
users, err := db.Table("users").Select("name", "options->language as language").Get[userLanguage](ctx)
```

<a id="dates" name="dates"></a>
### 日期

你可以使用 `WhereDate`、`WhereTime`、`WhereYear`、`WhereMonth` 或 `WhereDay` 来比较日期和时间列中的某一部分。`WhereDate` 和 `WhereTime` 接收文本或 `time.Time`：

```go
db.Table("orders").WhereDate("created_at", "=", "2026-10-31")
db.Table("orders").WhereYear("created_at", "=", 2026)
```

这些子句会将列包裹在数据库函数中，因此数据库无法使用该列上的索引。在大型数据表上，请改用范围比较，例如 `WhereBetween("created_at", start, end)`。

许多日期条件都需要与当前时间进行比较，例如已逾期的账单或今天下的订单。`WherePast` 和 `WhereFuture` 将列与当前时间进行比较。`WhereToday`、`WhereBeforeToday` 和 `WhereAfterToday` 则将列的日期与今天的日期进行比较：

```go
db.Table("invoices").WherePast("due_at").WhereNull("paid_at")
db.Table("orders").WhereToday("created_at")
db.Table("events").WhereAfterToday("starts_at")
```

若要包含当前时间或当天，请使用 `WhereNowOrPast`、`WhereNowOrFuture`、`WhereTodayOrBefore` 或 `WhereTodayOrAfter`。日期列为 `NULL` 的行不会匹配上述任何条件。

这些条件在查询执行时会从上下文（Context）中读取 Laravel 的 UTC 时钟。如果你需要基于特定用户所在时区的“今天”，请改为查询该用户当天开始与结束时间之间的范围：

```go
chicago, err := time.LoadLocation("America/Chicago")
if err != nil {
	return err
}

start := date.TodayIn(ctx, chicago).In(chicago)
end := start.AddDate(0, 0, 1)

db.Table("orders").WhereGe("created_at", start).WhereLt("created_at", end)
```

<a id="full-text-search" name="full-text-search"></a>
### 全文搜索

`like` 条件在大型文本列上会变慢，且无法对匹配结果进行相关性排序。对于文章或帖子的搜索框，请改用全文搜索。`db.FullText` 描述了一种按词匹配（而非精确子串匹配）列内容的搜索，它支持 PostgreSQL、MySQL 和 MariaDB。使用 `WhereFullText` 进行过滤并不会对结果排序；如果你希望最相关的匹配项排在前面，请将相同的搜索对象传递给 `OrderByRelevance`：

```go
func Search(r *web.Request) *web.Response {
	var params struct {
		Q string `json:"q"`
	}
	if err := r.QueryInto(&params); err != nil {
		return web.Fail(err)
	}

	search := db.FullText{Columns: []string{"title", "body"}, Terms: params.Q}

	posts, err := db.Table("posts").
		WhereFullText(search).
		OrderByRelevance(search).
		Limit(10).
		Get[Post](r)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(posts)
}
```

被搜索的列上必须建有与所搜索列完全一致的全文索引。你可以在数据库迁移中使用 [`table.FullText`](/go/docs/0.x/schema#creating-indexes) 来创建该索引，例如 `table.FullText("title", "body")`。

你可以通过 `db.FullText` 的 `Mode` 字段自定义数据库解析搜索词的方式，并通过 `Language` 字段设置 PostgreSQL 的文本搜索配置（除非另有指定，否则默认为 `english`）：

```go
search := db.FullText{
	Columns:  []string{"title", "body"},
	Terms:    `"query builder" -legacy`,
	Mode:     db.WebSearch,
	Language: "english",
}
```

| 模式 | 数据库 | 说明 |
| --- | --- | --- |
| `db.NaturalLanguage` | PostgreSQL, MySQL, MariaDB | 默认模式。PostgreSQL 匹配包含所有词的行，而 MySQL 和 MariaDB 匹配包含其中任意一词的行 |
| `db.WebSearch` | PostgreSQL | 搜索引擎语法：使用引号表示短语，使用 `or`，以及使用 `-` 排除某个词 |
| `db.Phrase` | PostgreSQL | 按顺序匹配彼此相邻的词 |
| `db.Boolean` | MySQL, MariaDB | 布尔模式：必需词前加 `+`，排除词前加 `-`，前缀后加 `*` |
| `db.Expanded` | MySQL, MariaDB | 使用最佳匹配结果中的词来扩展搜索 |

使用其他数据库专有模式的查询在运行时会失败。PostgreSQL 会对词进行词干提取，因此搜索 "running" 可以找到 "run"。MySQL 不会进行词干提取，因此在 `db.Boolean` 模式下可以搜索 `run*` 来匹配词头。

MySQL 和 MariaDB 无法搜索尚未提交的行，而测试中的行永远不会提交，因此如果测试自行插入数据并立即搜索，将找不到任何结果。请改为在数据填充器中插入这些行，并在测试中通过 [`laraveltest.SeedOnce`](/go/docs/0.x/testing#seeding-the-database) 运行该数据填充器，其插入的行是已提交的。

> [!WARNING]
> 在普通用户输入（例如 `taylor@example.com` 或 `C++`）上使用 `db.Boolean` 模式会报语法错误并失败。请仅对应用程序自身构造的搜索词使用该模式。对于来自搜索框的文本，在 MySQL 上请使用默认模式，在 PostgreSQL 上请使用 `db.WebSearch`。

<a id="vector-similarity" name="vector-similarity"></a>
### 向量相似度

向量搜索基于语义而非精确的词匹配来查找行。你可以为每一行存储一个向量嵌入（例如由 AI 模型返回的嵌入向量），然后查询与目标向量最接近的行。向量查询可在安装了 [pgvector](https://github.com/pgvector/pgvector) 扩展的 PostgreSQL 以及 MariaDB 11.7 及更高版本上运行。请使用 [`table.Vector`](/go/docs/0.x/schema#vector-columns) 创建向量列。

要存储向量嵌入，请将其包装在 `db.Vector`（底层为 `[]float32`）中：

```go
// The embedding your AI provider returns for the document's text...
embedding := []float32{0.12, -0.53, 0.88}

err := db.Table("documents").Insert(ctx, db.Values{
	"title":     "Napa Valley wineries",
	"embedding": db.Vector(embedding),
})
```

`WhereVectorSimilarTo(column, embedding, minSimilarity)` 会过滤出与给定嵌入向量相似度至少达到 `minSimilarity` 的行，并按最接近的匹配项优先排序。相似度分数范围为 0 到 1，其中 1 表示完全匹配：

```go
type Document struct {
	ID        int64     `json:"id"`
	Title     string    `json:"title"`
	Embedding db.Vector `json:"-"`
}

documents, err := db.Table("documents").
	WhereVectorSimilarTo("embedding", embedding, 0.4).
	Limit(10).
	Get[Document](ctx)
```

用于搜索的向量嵌入必须与该列具有相同的维度。无论相似度高低，若只想查找最接近的几行（例如与读者正在浏览的文档最接近的五篇文档），请使用 `OrderByVectorDistance("embedding", document.Embedding)` 并配合限制条数。已存储的向量会扫描到 `db.Vector` 字段中，你可以将其原样传递给上述任一方法。

<a id="ordering-grouping-limit-and-offset" name="ordering-grouping-limit-and-offset"></a>
## 排序、分组、限制与偏移

`OrderBy` 按指定列对查询结果进行升序排序，而 `OrderByDesc` 进行降序排序。你可以链式调用多个排序方法来按多个列排序：

```go
db.Table("users").OrderByDesc("created_at").OrderBy("name")
```

`Latest` 和 `Oldest` 按日期列排序，分别将最新或最旧的记录排在最前，这适用于大多数信息流和活动日志：

```go
db.Table("logins").Latest("created_at").Limit(10)
```

请对不会为 `NULL` 的列（例如 `created_at`）进行排序，因为不同数据库对 `NULL` 值的排序位置并不一致。

要按你指定的自定义值列表顺序对行进行排序（例如按客服团队处理工单的状态顺序），请使用 `InOrderOf`。列值不在该列表中的行将排在最后：

```go
db.Table("tickets").InOrderOf("status", "escalated", "open", "pending").OrderBy("id")
```

你可以使用 `InRandomOrder` 按随机顺序对行进行排序。要清除你正在复用的查询（例如共享的信息流查询）中已有的排序规则，请调用 `Reorder`，之后调用的 `OrderBy` 将开启新的排序：

```go
quote, err := db.Table("quotes").InRandomOrder().Value[string](ctx, "body")

newest := db.Table("posts").Latest("created_at")
byTitle := newest.Reorder().OrderBy("title")
```

要按请求中传入的排序方向（例如 `?direction=desc`）进行排序，请使用 `db.ParseDirection` 解析该方向并将其传递给 `OrderByDirection`。它接受任意大小写的 `asc` 和 `desc`，其他任何值都会返回错误并响应 `400`：

```go
var params struct {
	Direction string `json:"direction"`
}
if err := r.QueryInto(&params); err != nil {
	return web.Fail(err)
}

direction, err := db.ParseDirection(cmp.Or(params.Direction, "asc"))
if err != nil {
	return web.Fail(err)
}

posts := db.Table("posts").OrderByDirection("title", direction)
```

`GroupBy` 和 `Having` 方法用于对查询结果进行分组并过滤分组后的结果。请在 `Having` 中重复写出聚合表达式，而不要引用其别名，因为 PostgreSQL 不允许在 `having` 子句中使用列别名。`OrHaving` 使用 `or` 连接条件，而 `HavingRaw` 接收任意其他原始表达式：

```go
type authorCount struct {
	UserID int64
	Posts  int64
}
authors, err := db.Table("posts").
	Select("user_id").
	SelectRaw("count(*) as posts").
	GroupBy("user_id").
	Having("count(*)", ">", 10).
	Get[authorCount](ctx)
```

你可以使用 `Limit` 和 `Offset` 来限制返回的行数或跳过指定数量的行。`ForPage(page, perPage)` 方法使用从 1 开始的页码同时设置这两项：

```go
db.Table("users").OrderBy("id").ForPage(3, 15) // limit 15 offset 30
```

展示文章列表的页面通常需要显示每篇文章最新的评论。直接使用 `Limit(3)` 只会总共返回三条评论，因此请添加 `LimitPer("post_id")`，将数量限制分别应用到每篇文章的评论上。当你通过模型关联加载评论时，带有限制条件的[带约束的预加载](/go/docs/0.x/model-relationships#constraining-eager-loads)会自动为你完成这一处理：

```go
newest := db.Table("comments").
	WhereIn("post_id", postIDs).
	Latest("created_at").
	Limit(3).
	LimitPer("post_id")
```

要从请求中读取当前页码并自动生成分页链接，请改用 `Paginate`。要了解更多信息，请参阅[分页](/go/docs/0.x/pagination)指南。

<a id="conditional-clauses" name="conditional-clauses"></a>
## 条件子句

有时你可能希望仅在满足特定条件时才应用查询子句，例如根据传入请求中的可选参数进行过滤。`When` 仅在其条件为 true 时才应用函数中的子句。例如，以下处理器会根据查询字符串中的任意过滤条件搜索文章，当请求中没有任何过滤条件时则列出所有文章：

```go
func Search(r *web.Request) *web.Response {
	var filters struct {
		Title  string `json:"title"`
		Author int    `json:"author"`
	}
	if err := r.QueryInto(&filters); err != nil {
		return web.Fail(err)
	}

	posts, err := db.Table("posts").
		When(filters.Title != "", func(q *db.Query) *db.Query {
			return q.WhereLike("title", "%"+filters.Title+"%", false)
		}).
		When(filters.Author != 0, func(q *db.Query) *db.Query {
			return q.WhereEq("user_id", filters.Author)
		}).
		Latest("created_at").
		Get[Post](r)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(posts)
}
```

当多个查询共享相同的约束条件时，可以将其提取为一个接收并返回 `*db.Query` 的函数，并通过 `Scope` 应用它：

```go
func published(q *db.Query) *db.Query {
	return q.WhereEq("status", "published").WhereNotNull("published_at")
}

posts := db.Table("posts").Scope(published).Latest("published_at").Limit(10)
count, err := db.Table("posts").Scope(published).WhereEq("user_id", 42).Count(ctx)
```

<a id="joins" name="joins"></a>
## 连接查询

你可以使用 `Join`、`LeftJoin` 和 `RightJoin` 将其他表连接到当前查询。每个方法都接收一个表名（可包含别名）以及两个用于通过运算符进行比较的列。在连接查询中，请使用表名限定每个列名（例如 `o.id`），并将左连接的列扫描到指针字段中，因为当没有行匹配时这些列的值为 `NULL`：

```go
type orderLine struct {
	ID       int64
	Email    string
	Refunded *int64
}
lines, err := db.Table("orders as o").
	Join("users as u", "u.id", "=", "o.user_id").
	LeftJoin("refunds as r", "r.order_id", "=", "o.id").
	Select("o.id", "u.email", "r.amount as refunded").
	Get[orderLine](ctx)
```

当连接需要多个条件时（例如仅连接已批准的退款），请使用 `JoinOn`、`LeftJoinOn` 或 `RightJoinOn`。你传入的函数用于添加连接条件，其中列与列的比较使用 `WhereColumn`，列与值的比较使用其他 `Where` 方法：

```go
refunds := db.Table("orders as o").
	LeftJoinOn("refunds as r", func(q *db.Query) *db.Query {
		return q.WhereColumn("r.order_id", "=", "o.id").WhereEq("r.status", "approved")
	}).
	Select("o.id", "r.amount as refunded")
```

若要执行不带连接条件的笛卡尔积连接，请使用 `CrossJoin`：

```go
variants := db.Table("sizes").CrossJoin("colors")
```

你也可以使用 `JoinSub` 或 `LeftJoinSub` 与子查询进行连接，并为其指定别名。例如，以下查询将每位用户与其最近一篇文章的时间戳连接起来：

```go
latest := db.Table("posts").
	Select("user_id").
	SelectRaw("max(created_at) as last_posted_at").
	GroupBy("user_id")

authors := db.Table("users").
	JoinSub(latest, "latest", "latest.user_id", "=", "users.id").
	Select("users.name", "latest.last_posted_at")
```

你还可以将子查询和别名传递给 `db.TableSub`，直接从派生表中进行查询，例如查找累计消费超过 1,000 的客户：

```go
totals := db.Table("orders").Select("user_id").SelectRaw("sum(total) as spent").GroupBy("user_id")

bigSpenders, err := db.TableSub(totals, "totals").WhereGt("spent", 1000).Pluck[int64](ctx, "user_id")
```
<a id="unions" name="unions"></a>
## 联合查询

你可以使用 `Union`（移除重复行）或 `UnionAll`（保留所有行）来合并两个或多个查询的结果。这些查询必须选择相同数量的列。第一个查询的排序、限制（limit）和偏移（offset）将应用于合并后的结果集，并且 `Count`、`Exists` 以及[分页器](/go/docs/0.x/pagination)都会对合并后的行进行计数：

```go
noFirstName := db.Table("users").Select("id", "email").WhereNull("first_name")

type userEmail struct {
	ID    int64
	Email string
}
users, err := db.Table("users").
	Select("id", "email").
	WhereNull("last_name").
	Union(noFirstName).
	OrderBy("id").
	Get[userEmail](ctx)
```

<a id="raw-expressions" name="raw-expressions"></a>
## 原生表达式

有时你可能需要插入查询构造器无法直接建模的 SQL 表达式，例如窗口函数或自定义算术运算。原生方法会将你的 SQL 嵌入到查询中，并为每个 `?` 绑定一个值，就像[原生查询](/go/docs/0.x/database#binding-values)那样。要绑定一个列表，请使用 [`db.In`](/go/docs/0.x/database#binding-values) 传递：

| 方法 | 添加内容 |
| --- | --- |
| `SelectRaw(sql, args...)` | 一个查询列 |
| `WhereRaw(sql, args...)`, `OrWhereRaw(sql, args...)` | 一个带括号的条件 |
| `HavingRaw(sql, args...)` | 一个分组条件 |
| `OrderByRaw(sql, args...)` | 一个排序规则 |

```go
multiplier, minimum := 1.5, 1000
seasons := []int{2025, 2026}

type rankedPlayer struct {
	Name     string
	Position int64
}
ranked, err := db.Table("players").
	Select("name").
	SelectRaw("rank() over (order by score desc) as position").
	WhereRaw("score * ? > ?", multiplier, minimum).
	WhereRaw("season in (?)", db.In(seasons)).
	OrderByRaw("score * ? desc", multiplier).
	Get[rankedPlayer](ctx)
```

要在需要值的位置使用表达式（例如赞成票数超过反对票数两倍的帖子），请将其包裹在 `db.Raw` 中。`db.Raw` 可以作为 `Where`、插入或更新操作中的值：

```go
db.Table("posts").WhereGt("votes", db.Raw("downvotes * ?", 2))
```

> [!WARNING]
> Laravel 会将原生表达式的 SQL 原封不动地嵌入到查询中。请通过参数为 `?` 传递输入值，切勿使用用户输入来拼接 SQL 字符串。

<a id="inserts" name="inserts"></a>
## 插入

下面的写入方法通过 `db.Table` 直接在数据库表上进行操作。如果你正在处理模型，请改用 [`model.Create`](/go/docs/0.x/models#creating-models)，这样 Laravel 会为你设置模型的时间戳。查询构造器不会自动设置 `created_at` 等时间戳列，因此需要你自己包含这些列。

使用 `Insert` 并传入将列名映射到值的 `db.Values` 来向表中插入新行：

```go
err := db.Table("users").Insert(ctx, db.Values{
	"name":  "Taylor",
	"email": "taylor@example.com",
	"votes": 0,
})
```

要在单条语句中插入多行，请传入多个指定相同列的 `db.Values`。当行数据来自切片时，请使用 `...` 展开传入：

```go
emails := []string{"taylor@example.com", "abigail@example.com", "jess@example.com"}

rows := make([]db.Values, len(emails))
for i, email := range emails {
	rows[i] = db.Values{"email": email, "subscribed": true}
}

err := db.Table("subscribers").Insert(ctx, rows...)
```

由于每个值都是作为绑定参数发送的，非常大的批量插入可能会触及数据库的参数数量上限。对于大量数据的导入，请将行数据分块（例如使用 `slices.Chunk(rows, 1000)`），并对每个分块分别执行 `Insert`。

如果表有自增 ID，请使用 `InsertGetID` 插入行并获取其生成的 `id`，例如用于重定向到新行的页面。在 MySQL 和 MariaDB 中，`id` 必须是该表的自增列：

```go
func Store(r *web.Request) *web.Response {
	var form struct {
		Title string `json:"title"`
	}
	if err := r.BindInto(&form); err != nil {
		return web.Fail(err)
	}

	now := date.Now(r)

	id, err := db.Table("posts").InsertGetID(r, db.Values{
		"title":      form.Title,
		"created_at": now,
		"updated_at": now,
	})
	if err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("posts.show", "post", id)
}
```

在你的应用程序中，请在插入数据之前先对输入进行[验证](/go/docs/0.x/validation)。

要静默跳过会违反唯一索引的行，请使用 `InsertOrIgnore`。它会返回实际插入的行数：

```go
inserted, err := db.Table("users").InsertOrIgnore(ctx,
	db.Values{"id": 1, "email": "taylor@example.com"},
	db.Values{"id": 2, "email": "abigail@example.com"},
)
```

要直接从另一个查询的结果中插入行，请使用 `InsertUsing`。它会按照子查询中选定列的相同顺序填充你指定的列，并返回实际插入的行数：

```go
inactive := db.Table("users").Select("id", "email").WhereEq("active", false)

archived, err := db.Table("archived_users").InsertUsing(ctx, []string{"user_id", "email"}, inactive)
```

<a id="upserts" name="upserts"></a>
### 更新或插入（Upsert）

`Upsert` 方法会插入尚不存在的行，并更新已存在的匹配行。上下文之后的第一个参数提供要插入的行，第二个参数列出用于标识现有记录的唯一列，第三个参数列出在找到匹配行时要更新的列：

```go
_, err := db.Table("flights").Upsert(ctx,
	[]db.Values{
		{"departure": "Oakland", "destination": "San Diego", "price": 99},
		{"departure": "Chicago", "destination": "New York", "price": 150},
	},
	[]string{"departure", "destination"},
	[]string{"price"},
)
```

用于标识记录的列必须具有唯一索引。将最后一个参数传入 `nil` 可更新除这些标识列之外的所有列。

当你需要基于现有行来计算更新后的值，而不是直接完全替换它们时，请使用 `UpsertSet`，它接收要设置的值而不是列名列表，并通过 `db.Excluded(column)` 引用传入的新值。请使用表名限定现有列名，以便 PostgreSQL 能够将它们与传入的新值区分开来。例如，以下 upsert 会在路径已存在时递增页面的浏览计数：

```go
_, err := db.Table("page_views").UpsertSet(ctx,
	[]db.Values{{"path": "/", "views": 1}},
	[]string{"path"},
	db.Values{"views": db.Raw("page_views.views + ?", db.Excluded("views"))},
)
```

<a id="updates" name="updates"></a>
## 更新

使用 `Update` 并配合 `db.Values` 来修改符合查询约束条件的行。它会返回匹配的行数，且每个值都可以是 Go 值、`db.Raw` 表达式或 [`validation.Sometimes`](/go/docs/0.x/validation#fields-a-request-may-leave-out) 字段（存在时写入该值，缺失时则省略该列）：

```go
_, err := db.Table("users").
	WhereEq("id", 1).
	Update(ctx, db.Values{"votes": db.Raw("votes + ?", 1), "name": "Taylor"})
```

对于更新计数器或余额等数值列，查询构造器提供了 `Increment` 和 `Decrement`。对于金额和其他精确数值，请传入 `numeric.Decimal`：

```go
_, err := db.Table("users").WhereEq("id", 1).Increment(ctx, "votes", 5)

_, err = db.Table("accounts").WhereEq("id", 42).Decrement(ctx, "balance", numeric.MustParse("25.00"))
```

要在不覆盖文档其余部分的情况下更新 JSON 列中的单个字段，请在列键中使用 `->` 语法：

```go
_, err := db.Table("users").WhereEq("id", 1).Update(ctx, db.Values{"options->theme": "dark"})
```

如果你想更新现有记录，或者在不存在匹配记录时插入它，请使用 `UpdateOrInsert`。第一个 `db.Values` 参数定义用于查找现有行的属性，第二个参数提供要更新或插入的值：

```go
err := db.Table("users").UpdateOrInsert(ctx,
	db.Values{"email": "taylor@example.com"},
	db.Values{"name": "Taylor", "votes": 2},
)
```

由于 `UpdateOrInsert` 会在写入前先检查是否存在匹配行，两个并发请求可能会同时执行插入。当你需要原子性的冲突处理时，请优先使用 [`Upsert`](#upserts)。

表级别的更新和删除不能包含连接（join）、分组、排序或限制（limit）子句，如果包含则会返回错误。如果你需要使用这些子句来约束写入操作，请改用 `WhereIn("id", db.Table(...))` 等子查询进行过滤。

<a id="deletes" name="deletes"></a>
## 删除

使用 `Delete` 移除符合查询约束条件的行。它会返回已删除的行数。要移除表中的所有行并重置其自增计数器，请调用 `Truncate`：

```go
_, err := db.Table("users").WhereLt("votes", 10).Delete(ctx)

err = db.Table("sessions").Truncate(ctx)
```

在 PostgreSQL 和 MySQL 中，如果有其他表的外键引用了某张表，在该表上执行 `Truncate` 会失败，因此请改用 `Delete` 来清空此类表。

<a id="connections-and-transactions" name="connections-and-transactions"></a>
## 连接与事务

除非上下文选择了另一个已配置的连接，否则查询将针对你的默认数据库连接运行。使用 `db.Connection` 可以获取一个按名称在指定连接上运行查询的上下文：

```go
reporting := db.Connection(ctx, "reporting")

signups, err := db.Table("events").WhereEq("kind", "signup").Count(reporting)
```

在 `db.Transaction` 函数内部，你使用该函数的上下文运行的每个查询都会在该事务中执行，因此所有语句会一起提交或回滚：

```go
func Transfer(ctx context.Context, from, to, amount int64) error {
	return db.Transaction(ctx, func(ctx context.Context) error {
		_, err := db.Table("accounts").
			WhereEq("id", from).
			Decrement(ctx, "balance", amount)
		if err != nil {
			return err
		}

		_, err = db.Table("accounts").
			WhereEq("id", to).
			Increment(ctx, "balance", amount)
		if err != nil {
			return err
		}

		return db.Table("transfers").Insert(ctx, db.Values{
			"from_id": from,
			"to_id":   to,
			"amount":  amount,
		})
	})
}
```

当连接配置了[读写连接](/go/docs/0.x/database#read-and-write-connections)时，读查询会自动使用从库（replica）。要改为强制特定查询从主库（writer）读取——例如读取另一个请求刚刚写入的行——请在 `db.Writer(r)` 上运行它：

```go
order, err := db.Table("orders").On(db.Writer(r)).Find[Order](r, id)
```

<a id="pessimistic-locking" name="pessimistic-locking"></a>
### 悲观锁

当两个并发请求读取并更新同一行（例如账户余额）时，其中一个写入可能会静默覆盖另一个写入。在事务内部，你可以使用 `LockForUpdate`（在你的事务结束之前，阻止其他事务修改或锁定所选行）或 `SharedLock`（允许其他读取但阻止修改）来防止竞态条件：

```go
var ErrInsufficientFunds = errors.New("the account's balance is too low")

func Withdraw(ctx context.Context, id, amount int64) error {
	return db.Transaction(ctx, func(ctx context.Context) error {
		balance, err := db.Table("accounts").
			WhereEq("id", id).
			LockForUpdate().
			Value[int64](ctx, "balance")
		if err != nil {
			return err
		}
		if balance < amount {
			return ErrInsufficientFunds
		}

		_, err = db.Table("accounts").WhereEq("id", id).Decrement(ctx, "balance", amount)

		return err
	})
}
```

加锁查询始终针对主库（writer）运行。SQLite 不支持行级锁，因此这两个方法在 SQLite 上不会执行任何操作；但由于 SQLite 一次只允许一个写入者，你可以使用 [`db.TransactionWithAttempts`](/go/docs/0.x/database#handling-deadlocks) 安全地重试发生争用的事务。

默认情况下，加锁查询会等待直到冲突的锁被释放。调用 `SkipLocked` 可以跳过被其他事务锁定的行（这在多个工作进程从共享表中认领任务时非常有用），而调用 `NoWait` 则会在行被锁定时立即失败。对于该错误，`db.FailureOf` 会返回 `db.LockTimeout`。当查询本身没有指定锁时，这两个方法都会对行加上排他更新锁（for update）。在 MySQL 中，这两个方法需要 MySQL 8.0 或更高版本；在 MariaDB 中，需要 MariaDB 10.6 或更高版本：

```go
id, err := db.Table("exports").
	WhereNull("started_at").
	OrderBy("id").
	SkipLocked().
	Value[int64](ctx, "id")
```

<a id="debugging" name="debugging"></a>
## 调试

要在不实际运行查询的情况下检查查询将发送到数据库的 SQL 和绑定值，请调用 `ToSQL`：

```go
sql, args, err := db.Table("users").WhereGt("votes", 100).ToSQL(ctx)

// On PostgreSQL, sql is: select * from "users" where "votes" > $1
// and args is []any{100}.
```

要查看应用程序运行的每一条查询，请将 `LOG_LEVEL` 设置为 `debug`。要对每条查询执行操作（例如报告慢查询），请注册一个[查询监听器](/go/docs/0.x/database#listening-for-queries)。
