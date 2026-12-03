# 数据库：Schema 构造器

- [简介](#introduction)
- [数据表](#tables)
    - [创建表](#creating-tables)
    - [修改表](#changing-tables)
    - [重命名和删除表](#renaming-and-dropping-tables)
    - [表选项](#table-options)
- [列](#columns)
    - [列类型](#column-types)
    - [列修饰符](#column-modifiers)
    - [默认值](#defaults)
    - [生成列](#generated-columns)
    - [修改列](#changing-columns)
    - [重命名和删除列](#renaming-and-dropping-columns)
- [索引](#indexes)
    - [创建索引](#creating-indexes)
    - [重命名和删除索引](#renaming-and-dropping-indexes)
- [外键](#foreign-keys)
    - [关闭外键检查](#turning-foreign-key-checks-off)
- [检查约束](#check-constraints)
- [向量列](#vector-columns)
- [修改大表](#changing-large-tables)
- [检查表结构](#inspecting-the-schema)

<a id="introduction" name="introduction"></a>
## 简介

每种数据库引擎在 `CREATE TABLE` 和 `ALTER TABLE` 的 DDL 语法上都略有差异，因此为 PostgreSQL 编写的原生表结构 SQL 在本地测试使用的 SQLite 数据库上可能会执行失败。Laravel 的 Schema 构造器允许你使用 Rust 一次性定义数据表、列和索引，同时为 PostgreSQL、MySQL、MariaDB 和 SQLite 生成各自对应的 SQL。

大多数表结构变更都位于[数据库迁移](/rust/docs/0.x/migrations)中。你可以在数据库迁移的事务上调用 `schema()` 来创建或修改表：

```rust
// database/migrations/2026_10_27_143000_create_posts_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("posts", |table| {
            table.id();
            table.foreign_id("user_id").constrained().cascade_on_delete();
            table.string("title");
            table.string("slug").unique();
            table.text("body").nullable();
            table.timestamp("published_at").nullable();
            table.timestamps();

            table.index(["user_id", "published_at"]);
        })
        .await
}
```

每个表结构操作都会在你对其 `.await` 时执行，因此在数据库迁移的 `migrate` 函数中执行更多语句时，请再次调用 `tx.schema()`：

```rust
tx.schema().drop_if_exists("drafts").await?;
tx.schema().rename("articles", "posts").await?;
```

如果只想查看某个表结构操作将要执行的 SQL 而不实际运行它，可以调用 `to_sql()` 而不是 await 它。

<a id="tables" name="tables"></a>
## 数据表

<a id="creating-tables" name="creating-tables"></a>
### 创建表

要创建新的数据库表，请将表名和一个闭包传递给 `create`。该闭包会接收一个 `Blueprint` 实例，你可以使用它来定义表的列、索引和约束：

```rust
tx.schema()
    .create("flights", |table| {
        table.id();
        table.string("name");
        table.string("airline");
        table.timestamps();
    })
    .await?;
```

<a id="changing-tables" name="changing-tables"></a>
### 修改表

要修改现有表，请使用表名和 `Blueprint` 闭包调用 `alter`。在 `alter` 中定义列会将其添加到表中，而 `rename_column` 和 `drop_column` 等方法则用于修改现有列：

```rust
tx.schema()
    .alter("users", |table| {
        table.integer("votes").default(0);
        table.rename_column("bio", "about");
        table.drop_column("legacy_flags");
    })
    .await?;
```

SQLite 无法就地执行某些修改操作，例如更改列类型或添加外键。对于这些操作，Laravel 会自动重建数据表，同时保留其数据行和索引。

<a id="renaming-and-dropping-tables" name="renaming-and-dropping-tables"></a>
### 重命名和删除表

使用 `rename` 重命名现有表，使用 `drop` 或 `drop_if_exists` 删除表及其数据：

```rust
tx.schema().rename("posts", "articles").await?;
tx.schema().drop("articles").await?;
tx.schema().drop_if_exists("drafts").await?;
```

如果表不存在，调用 `drop` 会返回错误，而 `drop_if_exists` 则会静默成功。由于重命名表不会重命名其现有的索引或外键（例如 `posts_user_id_foreign`），如果你在后续的数据库迁移中需要删除它们，请使用它们原来的名称进行引用。

<a id="table-options" name="table-options"></a>
### 表选项

你可以在 `create` 中配置以下表选项。MySQL 和 MariaDB 支持所有这些选项，而其他数据库会忽略它们不支持的选项：

| 方法 | 效果 |
| --- | --- |
| `table.temporary()` | 创建一个仅当前数据库会话可见的临时表 |
| `table.engine("InnoDB")` | 设置 MySQL 和 MariaDB 的存储引擎 |
| `table.charset("utf8mb4")` | 设置 MySQL 和 MariaDB 的默认字符集 |
| `table.collation("utf8mb4_unicode_ci")` | 设置 MySQL 和 MariaDB 的默认排序规则 |
| `table.comment("Blog posts")` | 在 PostgreSQL、MySQL 和 MariaDB 上添加注释。在 `alter` 中同样有效 |

<a id="columns" name="columns"></a>
## 列

<a id="column-types" name="column-types"></a>
### 列类型

Schema 构造器提供了用于向表蓝图（Blueprint）添加各种常见列类型的方法。除非标注了 `()`，否则每个方法都接受列名作为参数：

| 方法 | 列 |
| --- | --- |
| `id()` | 名为 `id` 的自增大整数主键 |
| `increments`, `big_increments`, `medium_increments`, `small_increments`, `tiny_increments` | 对应大小类型的自增整数主键 |
| `integer`, `big_integer`, `medium_integer`, `small_integer`, `tiny_integer` | 对应大小类型的整数 |
| `float`, `double` | 浮点数 |
| `decimal(name, total, places)` | 精确小数，总位数为 `total`，小数点后位数为 `places` |
| `boolean` | 布尔值 |
| `char`, `string` | 最多 255 个字符的文本。可通过 `.length(n)` 设置其他长度 |
| `tiny_text`, `text`, `medium_text`, `long_text` | 更长的文本。仅 MySQL 和 MariaDB 区分这些大小 |
| `enumeration(name, ["draft", "published"])` | 限定为所列允许值的文本 |
| `set(name, values)` | MySQL 和 MariaDB 的 `set` 类型 |
| `json`, `jsonb` | JSON 文档。仅 PostgreSQL 区分 `jsonb` |
| `date`, `time`, `time_tz` | 日历日期或一天中的时间。仅 PostgreSQL 存储 `time_tz` 的时区 |
| `date_time` | 不含时区的挂钟日期和时间，例如无论在何地发生的 9:00 的预约 |
| `timestamp` | 时间点，Laravel 会以 UTC 格式写入：在 PostgreSQL 上为 `timestamp`，在 MySQL、MariaDB 和 SQLite 上为 `datetime` |
| `timestamps()` | 可为空的 `created_at` 和 `updated_at` 时间戳 |
| `soft_deletes()` | 可为空的 `deleted_at` 时间戳 |
| `year` | 年份 |
| `binary` | 二进制数据 |
| `uuid`, `ulid` | UUID 或 ULID |
| `foreign_id`, `foreign_uuid`, `foreign_ulid` | 另一张表的键，可用于[外键](#foreign-keys) |
| `ip_address`, `mac_address` | 网络地址，以文本形式存储 |
| `geometry`, `geography` | 空间值。PostgreSQL 需要 PostGIS 扩展 |
| `vector(name, dimensions)` | 用于[向量列](#vector-columns)的定长嵌入向量 |
| `morphs`, `uuid_morphs`, `ulid_morphs` 及其 `nullable_` 形式 | `{name}_type` 和 `{name}_id` 列，并在这两列上建立索引 |
| `remember_token()` | 可为空、长度为 100 个字符的 `remember_token` |

无论你将列映射到[模型](/rust/docs/0.x/models)还是 [`db::FromRow`](/rust/docs/0.x/database#mapping-rows-to-structs) 结构体，在所有受支持的数据库中，每列都会解码为相同的 Rust 类型：

| 列 | Rust 类型 |
| --- | --- |
| `id`、`foreign_id` 及整数类型 | `i64`，或更小的整数类型（如 `i32`） |
| `float`、`double` | `f64` |
| `decimal` | `laravel::numeric::Decimal` |
| `boolean` | `bool` |
| `char`、`string`、文本类型、`enumeration`、`set` 和 `mac_address` | `String` |
| `json`、`jsonb` | `serde_json::Value`，或包裹在 `db::Json<T>` 中的自定义类型 |
| `date` | `laravel::time::civil::Date` |
| `time`、`time_tz` | `laravel::time::civil::Time` |
| `timestamps()`、`soft_deletes()` 及其他日期和时间类型 | `laravel::time::Timestamp`，挂钟时间则使用 `civil::DateTime` |
| `year` | `i32` |
| `binary` | `Vec<u8>` |
| `uuid`、`foreign_uuid` | `laravel::str::Uuid` |
| `ulid`、`foreign_ulid` | `laravel::str::Ulid` |
| `ip_address` | `std::net::IpAddr` |
| `vector` | `laravel::db::Vector` |

当列被标记为 `.nullable()` 时，请将其对应的 Rust 字段类型包裹在 `Option<T>` 中。

<a id="column-modifiers" name="column-modifiers"></a>
### 列修饰符

列默认是 `NOT NULL`。通过链式调用列修饰符来定制列的定义：

```rust
tx.schema()
    .alter("users", |table| {
        table.string("nickname").length(50).nullable().comment("Shown next to posts");
    })
    .await?;
```

| 修饰符 | 效果 |
| --- | --- |
| `.nullable()` | 允许为 NULL |
| `.default(value)` | 当插入数据时省略该列，设置该列的[默认值](#defaults) |
| `.use_current()` | 将日期或时间列的默认值设为当前时间 |
| `.use_current_on_update()` | 在 MySQL 和 MariaDB 上，每当该行发生变更时将时间戳设为当前时间 |
| `.stored_as(expr)`, `.virtual_as(expr)` | 定义一个[生成列](#generated-columns) |
| `.unsigned()` | 在 MySQL 和 MariaDB 上将整数设为无符号 |
| `.auto_increment()` | 将整数设为自增，同时也会将其设为主键 |
| `.starting_value(1000)` | 在 PostgreSQL、MySQL 和 MariaDB 上设置自增列的起始值 |
| `.length(n)` | 设置 `string`、`char` 或 `binary` 列的长度 |
| `.precision(n)` | 设置时间列的秒小数位数（覆盖连接的[时间精度](/rust/docs/0.x/database#time-precision)），或设置浮点数的位数 |
| `.comment(text)` | 在 PostgreSQL、MySQL 和 MariaDB 上添加注释 |
| `.charset(name)`, `.collation(name)` | 在 MySQL 和 MariaDB 上设置文本列的字符集或其排序规则 |
| `.after(column)`, `.first()` | 在 MySQL 和 MariaDB 上指定新列的放置位置 |
| `.invisible()` | 在 MySQL 和 MariaDB 上使该列不包含在 `select *` 中 |
| `.instant()`, `.lock(Lock::None)` | 在 MySQL 和 MariaDB 上修改[大表](#changing-large-tables)时无需复制行或阻塞写入 |
| `.primary()`, `.unique()`, `.index()`, `.full_text()`, `.spatial_index()` | 在该列上添加[索引](#indexes) |

要在 MySQL 和 MariaDB 上将多个新列放置在指定列之后，请将它们添加到 `table.after(column, |table| { .. })` 中，其中每一列都会紧跟在前一列之后放置：

```rust
table.after("password", |table| {
    table.string("address_line1");
    table.string("address_line2").nullable();
    table.string("city");
});
```

<a id="defaults" name="defaults"></a>
### 默认值

当插入操作省略某列时，默认值会填充该列。`.default` 既接受字面量值，也接受原生表达式。诸如 `0`、`false` 或 `"draft"` 这样的字面量值会针对当前使用的数据库进行转义，而 `db::raw!` 表达式则会按原样输出：

```rust
use laravel::db;

tx.schema()
    .create("flights", |table| {
        table.id();
        table.string("status").default("scheduled");
        table.integer("seats").default(180);
        table.boolean("international").default(false);
        table.json("movies").default("[]");
        table.date("booked_on").default(db::raw!("current_date"));
    })
    .await?;
```

当你将模型的字段标记为 [`#[default]`](/rust/docs/0.x/models#table-and-column-names) 时，模型会读取该列的数据库默认值。

<a id="generated-columns" name="generated-columns"></a>
### 生成列

生成列会根据同一行中的其他列自动派生其值。请将使用 `col` 构建的表达式传递给 `stored_as` 或 `virtual_as`：

```rust
use laravel::db::col;

tx.schema()
    .create("line_items", |table| {
        table.id();
        table.integer("price");
        table.integer("quantity");
        table.integer("total").stored_as(col("price") * col("quantity"));
    })
    .await?;
```

每当插入或更新行时，`stored_as` 都会计算并持久化该值。`virtual_as` 则在读取时计算该值；在 PostgreSQL 上使用时，需要 PostgreSQL 18 或更高版本。

<a id="changing-columns" name="changing-columns"></a>
### 修改列

要修改现有列的类型或属性，请在 `alter` 中重新定义该列并链式调用 `.change()`：

```rust
tx.schema()
    .alter("users", |table| {
        table.string("name").length(100).nullable().change();
    })
    .await?;
```

由于 `.change()` 会替换该列的完整定义，请包含该列应保留的所有修饰符。任何被你省略的修饰符都会被移除；例如，省略 `.nullable()` 会将可为空的列改回 `NOT NULL`。

当在 PostgreSQL 上更改列类型需要显式类型转换时，请链式调用 `.using(...)` 来转换现有值：

```rust
use laravel::db;

table.date("birthday").change().using(db::raw!("birthday::date"));
```
<a id="renaming-and-dropping-columns" name="renaming-and-dropping-columns"></a>
### 重命名和删除列

在 `alter` 中使用 `rename_column` 和 `drop_column` 来重命名或移除表中的现有列：

```rust
tx.schema()
    .alter("users", |table| {
        table.rename_column("bio", "about");
        table.drop_column(["legacy_flags", "legacy_notes"]);
    })
    .await?;
```

`drop_column` 既可以接受单个列名，也可以接受列名列表。当你从复合索引中删除某一列时，MySQL 和 MariaDB 可能会在其余列上保留该索引。如果你希望在所有数据库中都移除该索引，请先删除索引。

你也可以使用 `drop_timestamps`、`drop_soft_deletes`、`drop_remember_token` 和 `drop_morphs` 来移除由其对应辅助方法创建的列。

<a id="indexes" name="indexes"></a>
## 索引

<a id="creating-indexes" name="creating-indexes"></a>
### 创建索引

索引使数据库无需扫描整张表即可定位匹配的行，而唯一索引还可以防止出现重复值。你可以使用列修饰符为单列添加索引，或在表结构蓝图上跨多列定义复合索引：

```rust
tx.schema()
    .create("users", |table| {
        table.id();
        table.string("email").unique();
        table.foreign_id("team_id");
        table.timestamps();

        table.index(["team_id", "created_at"]);
    })
    .await?;
```

| 方法 | 索引 |
| --- | --- |
| `primary(columns)` | 主键 |
| `unique(columns)` | 唯一索引 |
| `index(columns)` | 普通索引 |
| `full_text(columns)` | 用于 [`db::search`](/rust/docs/0.x/queries#full-text-search) 的全文索引，适用于 PostgreSQL、MySQL 和 MariaDB |
| `spatial_index(columns)` | 空间索引（SQLite 除外） |
| `vector_index(column)` | 用于[向量列](#vector-columns)的余弦距离索引 |

Laravel 会按照 `{table}_{columns}_{kind}` 的约定生成索引名称，例如 `users_email_unique` 或 `users_team_id_created_at_index`。你可以通过 `.name(..)` 指定自定义名称：

```rust
table.unique(["team_id", "email"]).name("users_team_email_unique");
```

要选择特定的索引算法（例如为 PostgreSQL 的 `jsonb` 列指定 `gin`），可以链式调用 `.algorithm(..)`：

```rust
table.index("attributes").algorithm("gin");
```

在 PostgreSQL 上，全文索引默认使用 `english` 文本搜索配置。如需使用其他配置，请在索引上链式调用 `.language("simple")`，并将相同的语言配置传递给 [`db::search`](/rust/docs/0.x/queries#full-text-search)，以便查询能够命中该索引。

<a id="renaming-and-dropping-indexes" name="renaming-and-dropping-indexes"></a>
### 重命名和删除索引

要删除索引，请传入其显式名称或索引列列表，以便 Laravel 推导出其约定名称：

```rust
tx.schema()
    .alter("users", |table| {
        table.drop_unique(["email"]);
        table.drop_index("users_team_id_created_at_index");
        table.rename_index("users_name_index", "users_display_name_index");
    })
    .await?;
```

除了 `drop_index` 和 `drop_unique` 之外，蓝图还提供了 `drop_full_text`、`drop_spatial_index`、`drop_vector_index` 以及 `drop_primary()`（由于每张表只有一个主键，因此无需传参）。

<a id="foreign-keys" name="foreign-keys"></a>
## 外键

外键约束用于在表之间强制维护引用完整性。调用 `constrained` 会根据列名推断所引用的表，因此 `user_id` 会自动引用 `users` 表的 `id` 列：

```rust
tx.schema()
    .create("posts", |table| {
        table.id();
        table.foreign_id("user_id").constrained().cascade_on_delete();
    })
    .await?;
```

使用 `references` 可以显式指定目标表，使用 `.column(..)` 可以引用 `id` 之外的其他列，或者使用 `foreign` 来定义复合外键。请将 `.nullable()` 等列修饰符链式调用在 `constrained` 或 `references` 之前，因为这两个方法会将构造器切换为外键约束定义：

```rust
table.foreign_id("author_id").nullable().references("users").null_on_delete();
table.foreign_uuid("team_uuid").references("teams").column("uuid");
table.foreign(["order_number"]).references("orders", ["number"]).cascade_on_update();
```

使用以下方法配置删除和更新操作：

| 方法 | 效果 |
| --- | --- |
| `cascade_on_delete()`、`cascade_on_update()` | 级联删除该行，或更新其键值 |
| `restrict_on_delete()`、`restrict_on_update()` | 拒绝该变更 |
| `null_on_delete()`、`null_on_update()` | 将该键值设为 NULL |
| `no_action_on_delete()`、`no_action_on_update()` | 拒绝该变更，在语句结束时进行检查 |

Laravel 会按照 `{table}_{columns}_foreign` 的约定生成外键名称（例如 `posts_user_id_foreign`），你也可以通过 `.name(..)` 指定自定义名称。你可以按名称或按其列名删除外键，或者调用 `drop_constrained_foreign_id` 一步同时删除外键约束及其对应列：

```rust
table.drop_foreign("posts_user_id_foreign");
table.drop_foreign(["user_id"]);
table.drop_constrained_foreign_id("author_id");
```

<a id="turning-foreign-key-checks-off" name="turning-foreign-key-checks-off"></a>
### 关闭外键检查

在清空（truncate）或向关联表进行数据填充时，外键约束可能会迫使你采用繁琐的执行顺序。`without_foreign_key_constraints` 会在禁用外键检查的事务中运行你的回调，并在事务结束时自动恢复外键检查，即使回调返回错误也是如此。你可以在数据库连接的 schema 上调用它，例如在数据填充器或控制台命令中：

```rust
use laravel::db;

db::default_connection()?
    .schema()
    .without_foreign_key_constraints(async |_| {
        db::table("posts").truncate().await?;
        db::table("users").truncate().await
    })
    .await?;
```

在 PostgreSQL 和 SQLite 上，所有外键引用必须在事务提交前重新变为有效。SQLite 会在提交时验证每一条引用，而 PostgreSQL 仅对使用 `.deferrable()` 创建的外键延迟检查。

<a id="check-constraints" name="check-constraints"></a>
## 检查约束

检查约束会对写入表中的每一行强制执行指定条件，例如确保商品价格永远不会为负数。数据库会拒绝任何违反该约束的插入或更新操作。你可以使用[查询构造器条件 API](/rust/docs/0.x/queries#conditions) 来构建表达式：

```rust
use laravel::db::col;

tx.schema()
    .create("products", |table| {
        table.id();
        table.decimal("price", 8, 2);
        table.check("products_price_check", col("price").ge(0));
    })
    .await?;
```

要移除现有的检查约束，请调用 `table.drop_check("products_price_check")`。

<a id="vector-columns" name="vector-columns"></a>
## 向量列

向量列用于存储定长向量嵌入（embedding），以支持[向量相似度](/rust/docs/0.x/queries#vector-similarity)查询。该特性受 PostgreSQL（需安装 `pgvector` 扩展）和 MariaDB 11.7 及更高版本支持。在 PostgreSQL 上，需先在服务端安装 `pgvector`，然后调用 `ensure_vector_extension` 为你的数据库启用它；MariaDB 内置了向量支持，因此可跳过此调用：

```rust
use laravel::db::Driver;

if tx.driver() == Driver::Postgres {
    tx.schema().ensure_vector_extension().await?;
}

tx.schema()
    .create("documents", |table| {
        table.id();
        table.string("title");
        table.vector("embedding", 3).index();
    })
    .await?;
```

请使用你的向量嵌入模型所返回的维度数。此示例使用了[向量相似度示例](/rust/docs/0.x/queries#vector-similarity)中的三维向量嵌入。

在 `vector` 列上直接链式调用 `.index()` 会自动创建余弦距离向量索引（在 PostgreSQL 上为使用 `vector_cosine_ops` 的 HNSW 索引，在 MariaDB 上为 `VECTOR INDEX ... DISTANCE=cosine`）。在 `alter` 中为现有列添加向量索引时，请调用 `table.vector_index("embedding")`，而不是 `table.index("embedding")`。MariaDB 每张表最多支持为一个向量列建立索引，且该列必须为 `NOT NULL`。

<a id="changing-large-tables" name="changing-large-tables"></a>
## 修改大表

对于新建的表可以瞬间完成的变更，如果数据库需要重写行数据或锁定写入操作，在繁忙的生产环境大表上可能会造成数分钟的阻塞。每种数据库引擎都提供了特定选项，以在修改表结构期间保持表的可用性。

在 PostgreSQL 上，创建索引通常会阻塞对表的写入，直到索引构建完成。链式调用 `.online()` 可生成 `CREATE INDEX CONCURRENTLY`，从而允许写入操作继续进行。由于 PostgreSQL 不允许在事务内并发创建索引，请将其放在接受 `&AnyConnection` 的[非事务性数据库迁移](/rust/docs/0.x/migrations#running-a-migration-without-a-transaction)中。其他数据库会忽略 `.online()`：

```rust
use laravel::db::AnyConnection;

pub async fn migrate(db: &AnyConnection) -> laravel::Result<()> {
    db.schema()
        .alter("users", |table| {
            table.index("last_seen_at").online();
        })
        .await
}
```

在 MySQL 和 MariaDB 上，链式调用 `.instant()` 仅通过更新表元数据来添加、修改或删除列，而无需复制行数据。在列、索引或外键上链式调用 `.lock(..)` 可以限制该语句允许的锁级别：`Lock::None` 允许并发读写，而 `Lock::Shared` 允许并发读取。如果数据库无法在这些约束下执行操作，语句将会失败，而不会复制或锁定表。其他数据库会忽略这两个选项：

```rust
use laravel::db::schema::Lock;

tx.schema()
    .alter("orders", |table| {
        table.string("coupon").nullable().instant();
        table.index("coupon").lock(Lock::None);
    })
    .await?;
```

<a id="inspecting-the-schema" name="inspecting-the-schema"></a>
## 检查表结构

你可以在数据库迁移或控制台命令中检查数据库中现有的表、列和索引：

```rust
if !tx.schema().has_table("flights").await? {
    // ...
}

if tx.schema().has_column("users", "email").await? {
    // ...
}
```

| 方法 | 返回值 |
| --- | --- |
| `has_table(table)` | 表是否存在 |
| `has_column(table, column)`、`has_columns(table, columns)` | 表是否包含指定列，或包含全部指定列 |
| `has_index(table, index)`、`has_unique(table, index)` | 表是否包含具有该名称或位于这些列上的索引或唯一索引 |
| `has_view(view)` | 视图是否存在 |
| `tables()`、`views()`、`types()` | 数据库的表、视图和 PostgreSQL 类型 |
| `columns(table)`、`indexes(table)`、`foreign_keys(table)` | 表的列、索引和外键 |

列类型名称和默认值表达式会以各自数据库引擎的原生格式返回，因此它们在 PostgreSQL、MySQL、MariaDB 和 SQLite 之间会有所不同。
