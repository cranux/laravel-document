# 数据库：Schema 构造器

- [简介](#introduction)
- [数据表](#tables)
    - [创建数据表](#creating-tables)
    - [修改数据表](#changing-tables)
    - [重命名与删除数据表](#renaming-and-dropping-tables)
    - [表选项](#table-options)
- [字段](#columns)
    - [字段类型](#column-types)
    - [字段修饰符](#column-modifiers)
    - [默认值](#defaults)
    - [生成字段](#generated-columns)
    - [修改字段](#changing-columns)
    - [重命名与删除字段](#renaming-and-dropping-columns)
- [索引](#indexes)
    - [创建索引](#creating-indexes)
    - [重命名与删除索引](#renaming-and-dropping-indexes)
- [外键](#foreign-keys)
    - [关闭外键检查](#turning-foreign-key-checks-off)
- [检查约束](#check-constraints)
- [向量字段](#vector-columns)
- [修改大表](#changing-large-tables)
- [检查表结构](#inspecting-the-schema)

<a id="introduction" name="introduction"></a>
## 简介

每种数据库在 `CREATE TABLE` 和 `ALTER TABLE` 的写法上都略有不同，因此为 PostgreSQL 编写的 SQL 建表语句，可能无法在同事笔记本电脑上的 SQLite 数据库中运行。Laravel 的 Schema 构造器让你只需在 Go 中描述一次数据表、字段和索引，随后由 Laravel 为你的数据库生成对应的 SQL，从而使同一份代码能够运行在 PostgreSQL、MySQL、MariaDB 和 SQLite 上。

大多数情况下，你会在[数据库迁移](/go/docs/0.x/migrations)中使用 Schema 构造器。`schema` 包中的函数会修改 `ctx` 所运行的数据库中的数据表，而在数据库迁移中，这正是该迁移所在的事务。例如，下面这个数据库迁移向 `schema.Create` 传入了一个用于描述 `posts` 表的函数：

```go
// database/migrations/2026_11_10_120000_create_posts_table.go
package migrations

import (
	"context"

	"go.laravel.com/schema"
)

func createPostsTable(ctx context.Context) error {
	return schema.Create(ctx, "posts", func(table *schema.Blueprint) {
		table.ID()
		table.ForeignID("user_id").Constrained().CascadeOnDelete()
		table.String("title")
		table.String("slug").Unique()
		table.Text("body").Nullable()
		table.Timestamp("published_at").Nullable()
		table.Timestamps()

		table.Index("user_id", "published_at")
	})
}
```

`schema` 包中的每个函数在被调用时都会立即执行对应的变更并返回一个错误，因此执行多项修改的数据库迁移会在进行下一项修改前检查每一步的错误：

```go
if err := schema.DropIfExists(ctx, "drafts"); err != nil {
	return err
}

return schema.Rename(ctx, "articles", "posts")
```

<a id="tables" name="tables"></a>
## 数据表

<a id="creating-tables" name="creating-tables"></a>
### 创建数据表

要创建新表，请向 `schema.Create` 传入表名和一个函数。该函数会接收一个 `*schema.Blueprint`，你可以在此蓝图上添加表的字段、索引和外键：

```go
return schema.Create(ctx, "flights", func(table *schema.Blueprint) {
	table.ID()
	table.String("name")
	table.String("airline")
	table.Timestamps()
})
```

<a id="changing-tables" name="changing-tables"></a>
### 修改数据表

要修改已存在的数据表，请使用同类型的函数调用 `schema.Alter`。`Alter` 会将你定义的每个字段添加到表中，而 `RenameColumn` 和 `DropColumn` 等方法则会修改表中已有的字段：

```go
return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
	table.Integer("votes").Default(0)
	table.RenameColumn("bio", "about")
	table.DropColumn("legacy_flags")
})
```

SQLite 无法就地执行某些修改，例如修改或删除字段，以及添加外键。对于这些修改，Laravel 会为你重建数据表，并保留其中的行和索引。

<a id="renaming-and-dropping-tables" name="renaming-and-dropping-tables"></a>
### 重命名与删除数据表

要为数据表设置新名称，请调用 `schema.Rename`。要删除数据表及其所有行，请调用 `schema.Drop` 或 `schema.DropIfExists`：

```go
if err := schema.Rename(ctx, "articles", "posts"); err != nil {
	return err
}

return schema.Drop(ctx, "legacy_posts")
```

当数据表不存在时，`Drop` 会返回错误，而 `DropIfExists` 不会。重命名数据表不会重命名其索引或外键，因此后续的数据库迁移仍需使用它们的旧名称来删除它们，例如 `articles_user_id_foreign`。

<a id="table-options" name="table-options"></a>
### 表选项

你可以在 `Create` 的蓝图上设置以下选项。MySQL 和 MariaDB 支持所有这些选项，其他数据库则会忽略其不支持的选项：

| 方法 | 作用 |
| --- | --- |
| `table.Temporary()` | 创建一张仅当前数据库会话可见的临时表 |
| `table.Engine("InnoDB")` | 设置 MySQL 和 MariaDB 的存储引擎 |
| `table.Charset("utf8mb4")` | 设置 MySQL 和 MariaDB 的默认字符集 |
| `table.Collation("utf8mb4_unicode_ci")` | 设置 MySQL 和 MariaDB 的默认排序规则 |
| `table.Comment("Blog posts")` | 在 PostgreSQL、MySQL 和 MariaDB 上添加表注释，也可用于 `Alter` |

<a id="columns" name="columns"></a>
## 字段

<a id="column-types" name="column-types"></a>
### 字段类型

蓝图为每种常见字段类型都提供了对应的方法。除非方法中标有 `()`，否则均接收字段名作为参数：

| 方法 | 字段 |
| --- | --- |
| `ID()` | 名为 `id` 的自增大整型主键 |
| `Increments`, `BigIncrements`, `MediumIncrements`, `SmallIncrements`, `TinyIncrements` | 对应大小的自增整型主键 |
| `Integer`, `BigInteger`, `MediumInteger`, `SmallInteger`, `TinyInteger` | 对应大小的整数 |
| `Float`, `Double` | 浮点数 |
| `Decimal(name, total, places)` | 总位数为 `total`、小数点后占 `places` 位的精确十进制小数 |
| `Boolean` | 布尔值 |
| `Char`, `String` | 最多 255 个字符的文本。可通过 `.Length(n)` 设置其他长度 |
| `TinyText`, `Text`, `MediumText`, `LongText` | 更长的文本。仅 MySQL 和 MariaDB 会区分这些大小 |
| `Enum(name, "draft", "published")` | 必须为所列值之一的文本 |
| `Set(name, "parking", "wifi")` | 所列值中的任意数量个值，仅适用于 MySQL 和 MariaDB |
| `JSON`, `JSONB` | JSON 文档。仅 PostgreSQL 会区分 `JSONB` |
| `Date`, `Time`, `TimeTZ` | 日历日期或一天中的时间。仅 PostgreSQL 会存储 `TimeTZ` 的时区 |
| `DateTime` | 不含时区的挂钟日期和时间，例如无论在何地进行的上午 9:00 的预约 |
| `Timestamp` | 某个时间点，Laravel 会以 UTC 格式写入：在 PostgreSQL 上为 `timestamp`，在 MySQL、MariaDB 和 SQLite 上为 `datetime` |
| `Timestamps()` | 可为 null 的 `created_at` 和 `updated_at` 时间戳 |
| `SoftDeletes()` | 可为 null 的 `deleted_at` 时间戳 |
| `Year` | 年份 |
| `Binary` | 二进制数据 |
| `UUID`, `ULID` | UUID 或 ULID |
| `ForeignID`, `ForeignUUID`, `ForeignULID` | 另一张表的键，可用于[外键](#foreign-keys) |
| `IPAddress`, `MACAddress` | 网络地址 |
| `Geometry`, `Geography` | 空间值。PostgreSQL 需要安装 PostGIS 扩展 |
| `Vector(name, dimensions)` | 用于[向量字段](#vector-columns)的定长嵌入向量 |
| `Morphs`, `UUIDMorphs`, `ULIDMorphs` 及其 `Nullable` 形式 | `{name}_type` 和 `{name}_id` 字段，且两者均带有索引 |
| `RememberToken()` | 可为 null 的 100 个字符的 `remember_token` |

无论你是将其扫描到[模型](/go/docs/0.x/models)还是你自己的结构体中，每个字段在所有数据库上都会读取为相同的 Go 类型：

| 字段 | Go 类型 |
| --- | --- |
| `ID`、`ForeignID` 及各整型 | `int64`，或更小的整数类型，如 `int32` |
| `Float`、`Double` | `float64` |
| `Decimal` | [`numeric.Decimal`](/go/docs/0.x/database#dates-times-and-decimals)，确保不会丢失任何位数 |
| `Boolean` | `bool` |
| `Char`、`String`、文本类型、`Enum`、`Set`、`ULID` 和 `MACAddress` | `string` |
| `UUID`、`ForeignUUID` | 来自标准库 `uuid` 包的 `uuid.UUID` |
| `IPAddress` | 来自 `net/netip` 的 `netip.Addr` |
| `JSON`、`JSONB` | [`db.JSON`](/go/docs/0.x/database#json-columns-and-types-of-your-own) 中你自己的类型，或 `string` 或 `[]byte` |
| `Date` | [`date.Date`](/go/docs/0.x/time#calendar-dates)，或 `time.Time` |
| `DateTime`、`Timestamp`，以及 `Timestamps()` 和 `SoftDeletes()` 的字段 | `time.Time` |
| `Time`、`TimeTZ` | `string` |
| `Year` | `int64` |
| `Binary` | `[]byte` |
| `Vector` | `db.Vector` |

当某个字段带有 `.Nullable()` 时，将其读取为对应类型的指针，例如 `*string` 或 `*time.Time`。当该字段存储 NULL 时，指针为 nil。

<a id="column-modifiers" name="column-modifiers"></a>
### 字段修饰符

除非另有说明，否则字段默认均为 `not null`。要修改字段定义，可以在字段后链式调用修饰符。例如，下面这个字段最多可存储 50 个字符、允许为 NULL，并且带有注释：

```go
return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
	table.String("nickname").Length(50).Nullable().Comment("Shown next to posts")
})
```

| 修饰符 | 作用 |
| --- | --- |
| `.Nullable()` | 允许为 NULL |
| `.Default(value)` | 为插入时省略该字段的操作设置字段的[默认值](#defaults) |
| `.UseCurrent()` | 将日期或时间字段的默认值设为当前时间 |
| `.UseCurrentOnUpdate()` | 在 MySQL 和 MariaDB 上，每当所在行发生变化时将时间戳设为当前时间 |
| `.StoredAs(expr)`, `.VirtualAs(expr)` | 定义[生成字段](#generated-columns) |
| `.Unsigned()` | 在 MySQL 和 MariaDB 上将数值设为无符号 |
| `.AutoIncrement()` | 将整数设为自增，同时也会将其设为主键 |
| `.StartingValue(1000)` | 在 PostgreSQL、MySQL 和 MariaDB 上设置自增字段的起始值 |
| `.Length(n)` | 设置 `String`、`Char` 或 `Binary` 字段的长度 |
| `.Precision(n)` | 设置时间字段保留的秒小数位数（替代连接的[时间精度](/go/docs/0.x/database#time-precision)），或设置 `Float` 的位数 |
| `.Comment(text)` | 在 PostgreSQL、MySQL 和 MariaDB 上添加注释 |
| `.Charset(name)`, `.Collation(name)` | 在 MySQL 和 MariaDB 上设置文本字段的字符集或排序规则 |
| `.After(column)`, `.First()` | 在 MySQL 和 MariaDB 上指定新字段的位置 |
| `.Invisible()` | 在 MySQL 和 MariaDB 上使该字段不出现在 `select *` 的结果中 |
| `.Instant()`, `.Lock(schema.LockNone)` | 在 MySQL 和 MariaDB 上修改[大表](#changing-large-tables)而无需复制行或阻塞写入 |
| `.Primary()`, `.Unique()`, `.Index()`, `.FullText()`, `.SpatialIndex()` | 在该字段上添加[索引](#indexes) |

要在 MySQL 或 MariaDB 上将多个字段添加到指定字段之后（例如将地址的多行字段放在 `password` 之后），可以在 `table.After` 内部定义它们。每个字段都会紧跟在前一个字段之后，因此这些字段会保持你编写时的顺序。其他数据库则会将这些字段添加到表的末尾：

```go
return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
	table.After("password", func(table *schema.Blueprint) {
		table.String("address_line1")
		table.String("address_line2").Nullable()
		table.String("city")
	})
})
```

<a id="defaults" name="defaults"></a>
### 默认值

当插入操作省略某个字段时，默认值会填充该字段。`.Default` 接收字符串、数字、布尔值或来自 `db.Raw` 的原始表达式。Laravel 会将字符串、数字或布尔值转义为适用于你所用数据库的字面量，并按你编写的原样将 `db.Raw` 表达式复制到 SQL 中：

```go
return schema.Create(ctx, "flights", func(table *schema.Blueprint) {
	table.ID()
	table.String("status").Default("scheduled")
	table.Integer("seats").Default(180)
	table.Boolean("international").Default(false)
	table.JSON("movies").Default("[]")
	table.Date("booked_on").Default(db.Raw("(current_date)"))
})
```

MySQL 仅接受带括号的表达式默认值，例如本例中的 `(current_date)`，而 PostgreSQL 和 SQLite 也同样支持带括号的写法。

为了让[模型](/go/docs/0.x/models)在插入时省略某个字段以便应用数据库的默认值，请为模型字段添加 [`db:",default"`](/go/docs/0.x/models#database-defaults) 标签。

<a id="generated-columns" name="generated-columns"></a>
### 生成字段

有时，某个字段的值总是根据同一行中的其他字段计算得出，例如订单明细的总价。生成字段可以让数据库为你计算该值。只需将 SQL 表达式传给 `StoredAs` 或 `VirtualAs`：

```go
return schema.Create(ctx, "line_items", func(table *schema.Blueprint) {
	table.ID()
	table.Integer("price")
	table.Integer("quantity")
	table.Integer("total").StoredAs("price * quantity")
})
```

`StoredAs` 会在每次插入或更新行时计算该值，并将其存储在数据表中。`VirtualAs` 会在每次读取该字段时计算该值，在 PostgreSQL 上需要 PostgreSQL 18 及以上版本。
<a id="changing-columns" name="changing-columns"></a>
### 修改列

要修改现有列的类型或修饰符，请在 `Alter` 中重新定义该列，并在链式调用的末尾加上 `.Change()`：

```go
return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
	table.String("name").Length(100).Nullable().Change()
})
```

新定义会覆盖旧定义，因此请列出该列应当保留的每一个修饰符。例如，一个原本可为空的列，如果你没有再次将其标记为 `.Nullable()`，它就会变成 `not null`。

当 PostgreSQL 无法自行将某列的现有值转换为新类型时，可以向 `.Using` 传入一个类型转换表达式：

```go
table.Date("birthday").Change().Using("birthday::date")
```

<a id="renaming-and-dropping-columns" name="renaming-and-dropping-columns"></a>
### 重命名和删除列

要重命名或移除列，请在 `Alter` 中调用 `RenameColumn` 和 `DropColumn`：

```go
return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
	table.RenameColumn("bio", "about")
	table.DropColumn("legacy_flags", "legacy_notes")
})
```

`DropColumn` 接收一个或多个列名，并且也会一并删除这些列上的索引。你还可以调用 `DropTimestamps`、`DropSoftDeletes`、`DropRememberToken` 和 `DropMorphs`，分别用于删除由 `Timestamps`、`SoftDeletes`、`RememberToken` 和 `Morphs` 添加的列。

<a id="indexes" name="indexes"></a>
## 索引

<a id="creating-indexes" name="creating-indexes"></a>
### 创建索引

索引能让数据库无需读取整张表即可找到对应行，而唯一索引还会拒绝写入具有相同值的第二行。你可以通过列修饰符为单个列添加索引，也可以通过蓝图方法为多个列添加索引：

```go
return schema.Create(ctx, "users", func(table *schema.Blueprint) {
	table.ID()
	table.String("email").Unique()
	table.ForeignID("team_id")
	table.Timestamps()

	table.Index("team_id", "created_at")
})
```

| 方法 | 索引 |
| --- | --- |
| `Primary(columns...)` | 主键 |
| `Unique(columns...)` | 唯一索引 |
| `Index(columns...)` | 普通索引 |
| `FullText(columns...)` | 用于[全文搜索](/go/docs/0.x/queries#full-text-search)的全文索引，支持 PostgreSQL、MySQL 和 MariaDB |
| `SpatialIndex(columns...)` | 在 `Geometry` 或 `Geography` 列上的空间索引，SQLite 除外 |
| `VectorIndex(column)` | 用于[向量相似度](/go/docs/0.x/queries#vector-similarity)搜索的余弦距离索引，支持 PostgreSQL 和 MariaDB |

Laravel 默认按 `{table}_{columns}_{kind}` 的格式命名索引，例如 `users_email_unique` 或 `users_team_id_created_at_index`。要为索引指定其他名称，请调用 `.Name`：

```go
table.Unique("team_id", "email").Name("users_team_email_unique")
```

要选择索引算法（例如为 PostgreSQL 的 `JSONB` 列指定 `gin`），请调用 `.Algorithm`：

```go
table.Index("attributes").Algorithm("gin")
```

在 PostgreSQL 上，全文索引默认使用 `english` 文本搜索配置。要使用其他配置，请在索引上调用 `.Language("simple")`，并在你的[全文搜索](/go/docs/0.x/queries#full-text-search)中指定相同的语言，以便搜索能够利用该索引。

<a id="renaming-and-dropping-indexes" name="renaming-and-dropping-indexes"></a>
### 重命名和删除索引

要删除或重命名索引，请在 `Alter` 中传入索引的名称：

```go
return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
	table.DropUnique("users_email_unique")
	table.DropIndex("users_team_id_created_at_index")
	table.RenameIndex("users_name_index", "users_display_name_index")
})
```

请使用与索引类型匹配的删除方法：唯一索引使用 `DropUnique`，全文索引、空间索引和向量索引分别使用 `DropFullText`、`DropSpatialIndex` 或 `DropVectorIndex`，普通索引使用 `DropIndex`。`DropPrimary()` 不接收参数，因为一张表只有一个主键。

<a id="foreign-keys" name="foreign-keys"></a>
## 外键

外键会让数据库检查某一行的键是否指向确实存在的行。例如，每篇文章都属于某个用户，因此文章的 `user_id` 应当始终匹配某个用户的 `id`。`Constrained` 会为键列添加外键，并根据列名推断所引用的表，因此 `user_id` 会引用 `users` 表的 `id`：

```go
return schema.Create(ctx, "posts", func(table *schema.Blueprint) {
	table.ID()
	table.ForeignID("user_id").Constrained().CascadeOnDelete()
})
```

当列名与表名不匹配时，可以调用 `References` 并传入表名，如果引用的列不是 `id`，则一并传入所引用的列名。要为已经定义的列（例如由多个列组成的复合键）添加外键，请将这些列传给 `Foreign`。请务必在 `Constrained` 或 `References` 之前链式调用 `.Nullable()` 等列修饰符，因为这两个方法返回的是外键而不是列：

```go
table.ForeignID("author_id").Nullable().References("users").NullOnDelete()
table.ForeignUUID("team_uuid").References("teams", "uuid")
table.Foreign("order_number").References("orders", "number").CascadeOnUpdate()
```

当被引用的行被删除或其键发生变化时，数据库需要知道该如何处理引用它的行。你可以通过以下方法进行选择：

| 方法 | 效果 |
| --- | --- |
| `CascadeOnDelete()`, `CascadeOnUpdate()` | 级联删除该行，或更新其键 |
| `RestrictOnDelete()`, `RestrictOnUpdate()` | 拒绝该变更 |
| `NullOnDelete()`, `NullOnUpdate()` | 将该键设为 NULL |
| `NoActionOnDelete()`, `NoActionOnUpdate()` | 拒绝该变更，并在语句执行结束时进行检查 |

Laravel 按 `{table}_{columns}_foreign` 的格式命名外键，例如 `posts_user_id_foreign`，你也可以通过 `.Name` 为其指定其他名称。要删除外键，请将其名称传给 `DropForeign`。要同时删除外键及其所在列，请调用 `DropConstrainedForeignID` 并传入列名：

```go
table.DropForeign("posts_user_id_foreign")
table.DropConstrainedForeignID("author_id")
```

<a id="turning-foreign-key-checks-off" name="turning-foreign-key-checks-off"></a>
### 关闭外键检查

当你清空或填充关联表时，外键会强制要求操作顺序。例如，你必须先删除评论，才能删除它们所属的文章。`schema.WithoutForeignKeyConstraints` 会在关闭外键检查的事务中运行你的函数，并在事务结束时重新开启检查，即使你的函数返回了错误也是如此。你可以在数据库迁移、[数据填充器](/go/docs/0.x/seeding)或控制台命令中调用它：

```go
err := schema.WithoutForeignKeyConstraints(ctx, func(ctx context.Context) error {
	if _, err := db.Table("posts").Delete(ctx); err != nil {
		return err
	}

	_, err := db.Table("comments").Delete(ctx)

	return err
})
```

在函数内部执行查询时请使用传入的 `ctx`，因为外键检查仅在该事务的连接上处于关闭状态。

在 PostgreSQL 和 SQLite 上，到你的函数返回时，所有引用都必须重新变为有效。SQLite 会在提交前检查每一个引用。PostgreSQL 无法关闭外键检查，因此它只会将带有 `.Deferrable()` 创建的外键的检查延迟到提交时执行：

```go
table.ForeignID("post_id").Constrained().Deferrable()
```

<a id="check-constraints" name="check-constraints"></a>
## 检查约束

检查约束是每一行都必须满足的条件，例如商品价格永远不能为负数。无论哪段代码写入数据，数据库都会拒绝任何违反该条件的插入或更新操作。请为检查约束指定一个名称，并用 SQL 编写其条件：

```go
return schema.Create(ctx, "products", func(table *schema.Blueprint) {
	table.ID()
	table.Decimal("price", 8, 2)
	table.Check("products_price_check", "price >= 0")
})
```

检查约束的条件不能接收绑定参数，因此请将每个值直接写入 SQL 中。要移除检查约束，请在 `Alter` 中将其名称传给 `table.DropCheck("products_price_check")`。

<a id="vector-columns" name="vector-columns"></a>
## 向量列

如果你的应用需要按语义搜索文档（例如查找与用户问题相似的帮助文章），就需要把每篇文档的嵌入向量存储在向量列中。向量列用于保存你的 AI 模型嵌入向量的维度数，并与[向量相似度](/go/docs/0.x/queries#vector-similarity)查询配合使用。向量列支持带有 pgvector 扩展的 PostgreSQL，以及 MariaDB 11.7 及以上版本。

在 PostgreSQL 上，如果数据库尚未安装 pgvector 扩展，`schema.EnsureVectorExtension` 会自动安装它。MariaDB 内置了向量支持，因此该函数在 MariaDB 上不执行任何操作：

```go
func createDocumentsTable(ctx context.Context) error {
	if err := schema.EnsureVectorExtension(ctx); err != nil {
		return err
	}

	return schema.Create(ctx, "documents", func(table *schema.Blueprint) {
		table.ID()
		table.String("title")
		table.Vector("embedding", 1536).Index()
	})
}
```

在向量列上调用 `.Index()` 会添加一个余弦距离索引，使相似度搜索无需读取每一行。要为已存在的向量列创建索引，请在 `Alter` 中调用 `table.VectorIndex("embedding")`，而不是 `table.Index("embedding")`。MariaDB 每张表最多只允许为一个向量列建立索引，且该列必须为 `not null`。

<a id="changing-large-tables" name="changing-large-tables"></a>
## 修改大型表

在新表上瞬间完成的变更，到了繁忙的生产表上可能会因为数据库复制行数据或持有表锁而阻塞数分钟。PostgreSQL、MySQL 和 MariaDB 各自提供了选项，让你在修改表的同时保持其可用性。

在 PostgreSQL 上，构建索引会阻塞对表的写入，直到索引构建完成。调用 `.Online()` 可以并发构建索引，使写入操作得以继续。PostgreSQL 无法在事务内部并发构建索引，因此请在 `All` 中该数据库迁移的条目上设置 `NoTransaction`，以[在不使用事务的情况下运行数据库迁移](/go/docs/0.x/migrations#running-a-migration-without-a-transaction)。其他数据库会忽略 `.Online()`：

```go
// database/migrations/migrations.go
var All = []db.Migration{
	// ...
	{Name: "2026_11_12_090000_index_users_last_seen_at", Run: indexUsersLastSeenAt, NoTransaction: true},
}
```

```go
// database/migrations/2026_11_12_090000_index_users_last_seen_at.go
func indexUsersLastSeenAt(ctx context.Context) error {
	return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
		table.Index("last_seen_at").Online()
	})
}
```

在 MySQL 和 MariaDB 上，`.Instant()` 仅通过修改表的元数据来添加、修改或删除列，而无需复制行数据。在列、索引或外键上调用 `.Lock(...)` 可以设置数据库在执行变更期间允许获取的最强锁级别：`schema.LockNone` 允许读取和写入继续进行，`schema.LockShared` 允许读取继续而写入等待。如果数据库无法在这些限制内完成变更，语句会直接失败而不是复制或锁定整张表，从而让你在部署卡死前提前发现问题。其他数据库会忽略这两个方法：

```go
return schema.Alter(ctx, "orders", func(table *schema.Blueprint) {
	table.String("coupon").Nullable().Instant()
	table.Index("coupon").Lock(schema.LockNone)
	table.DropColumn("legacy_notes").Instant()
})
```

<a id="inspecting-the-schema" name="inspecting-the-schema"></a>
## 检查数据库结构

有时，数据库迁移需要了解数据库中已有哪些结构，例如先前的部署是否曾手动添加过某个列。`schema.HasTable` 和 `schema.HasColumn` 可以读取数据库当前的结构：

```go
has, err := schema.HasColumn(ctx, "users", "email")
if err != nil {
	return err
}
if !has {
	return schema.Alter(ctx, "users", func(table *schema.Blueprint) {
		table.String("email").Nullable()
	})
}

return nil
```

`schema` 包提供了以下用于读取数据库结构的函数：

| 函数 | 返回值 |
| --- | --- |
| `HasTable(ctx, table)` | 表是否存在 |
| `HasColumn(ctx, table, column)`, `HasColumns(ctx, table, columns...)` | 表中是否包含指定列，或是否包含所有指定列 |
| `HasView(ctx, view)` | 视图是否存在 |
| `HasIndex(ctx, table, nameOrColumns...)`, `HasUnique(...)` | 表中是否包含具有该名称或按顺序覆盖这些列的索引或唯一索引 |
| `Tables(ctx)`, `Views(ctx)` | 数据库中的所有表和视图 |
| `Columns(ctx, table)`, `Indexes(ctx, table)`, `ForeignKeys(ctx, table)` | 指定表的列、索引和外键 |
| `Types(ctx)` | PostgreSQL 数据库的自有类型，例如其枚举类型 |

`Columns` 会按照数据库自身报告的格式返回每个列的类型和默认值，因此同一个列在 PostgreSQL、MySQL、MariaDB 和 SQLite 上的读取结果会有所不同。
