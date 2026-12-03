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
- [表连接](#joins)
- [联合查询](#unions)
- [原生表达式](#raw-expressions)
- [插入](#inserts)
    - [更新或插入](#upserts)
- [更新](#updates)
- [删除](#deletes)
- [连接与事务](#connections-and-transactions)
    - [悲观锁](#pessimistic-locking)
- [调试](#debugging)

<a id="introduction" name="introduction"></a>
## 简介

大多数数据库交互归根结底都是读写数据行：列出最新文章、统计订单数量或归档非活跃记录。查询构造器让你可以在 Rust 中以流畅的链式风格构建这些查询，并将结果解码回强类型的数据行。

Laravel 会为当前激活的数据库驱动生成 SQL，将所有值作为参数进行绑定，并使用与[原生查询](/rust/docs/0.x/database#raw-queries)相同的连接、只读副本和事务，在 PostgreSQL、MySQL、MariaDB 和 SQLite 上运行查询。由于[模型](/rust/docs/0.x/models)构建在查询构造器之上，本页介绍的读取、更新和删除操作同样适用于模型查询。

你可以使用 `db::table` 开始对一张表的查询。它会返回一个流畅的查询构造器，允许你在通过 `get` 获取结果之前链式添加约束条件。例如，下面这个处理器列出了最近的十位活跃用户：

```rust
use laravel::db::{self, col};
use laravel::prelude::*;
use serde::Serialize;

#[derive(db::FromRow, Serialize)]
struct User {
    id: i64,
    name: String,
    email: String,
}

pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users: Vec<User> = db::table("users")
        .filter(col("active").eq(true) & col("votes").gt(100))
        .order_by(col("created_at").desc())
        .limit(10)
        .get()
        .await?;

    Ok(Json(users))
}
```

查询是一个普通的 Rust 值。你可以存储它、从函数中返回它，也可以克隆它。在你 await `get`、`count` 或 `update` 等方法之前，不会向数据库发送任何请求；而且运行查询只会借用它，因此同一个查询可以先统计行数，然后再获取数据行：

```rust
let active = db::table("users").filter(col("active").eq(true));

let total = active.count().await?;
let users: Vec<User> = active.order_by("id").limit(20).get().await?;
```

<a id="running-queries" name="running-queries"></a>
## 运行查询

<a id="retrieving-rows" name="retrieving-rows"></a>
### 检索行

`get` 使用 [`db::FromRow`](/rust/docs/0.x/database#mapping-rows-to-structs) 映射每一行，因此查询会返回结构体，或在只选择单列时返回单个值：

| 方法 | 返回值 |
| --- | --- |
| `get::<T>()` | 所有行，类型为 `Vec<T>` |
| `first::<T>()` | 第一行，或 `None` |
| `find::<T>(id)` | `id` 列等于 `id` 的那一行，或 `None` |
| `sole::<T>()` | 唯一匹配的行。没有匹配行时返回 `404` 错误，存在多行匹配时返回 `500` 错误 |
| `value::<T>(column)` | 第一行的某一列，或 `None` |
| `pluck::<T>(column)` | 每一行的某一列，类型为 `Vec<T>` |
| `exists()` | 是否存在任何匹配的行 |

通过类型注解或 turbofish 语法（例如 `first::<User>()`）指定行类型：

```rust
let user: Option<User> = db::table("users").find(42).await?;

let email: Option<String> = db::table("users")
    .filter(col("name").eq("Taylor"))
    .value("email")
    .await?;

let titles: Vec<String> = db::table("posts")
    .filter(col("featured").eq(true))
    .pluck("title")
    .await?;
```

要将缺失的行转换为 `404` 响应，请使用来自 Prelude 的 `or_abort`：

```rust
pub async fn show(Params(id): Params<i64>) -> laravel::Result<Json<User>> {
    let user: User = db::table("users").find(id).await?.or_abort(404)?;

    Ok(Json(user))
}
```

你还可以将行解码为元组，按顺序匹配所选的列。例如，你可以选择两列作为键值对，并将它们收集到 `HashMap` 中：

```rust
use std::collections::HashMap;

let titles: HashMap<String, String> = db::table("roles")
    .select(["name", "title"])
    .get::<(String, String)>()
    .await?
    .into_iter()
    .collect();
```

<a id="aggregates" name="aggregates"></a>
### 聚合

`count` 返回 `u64`，`avg` 返回 `Option<f64>`。`min`、`max` 和 `sum` 对列的解码类型是泛型的，返回 `Option<T>`（适用于任何实现了 [`db::Decode`](/rust/docs/0.x/database#mapping-rows-to-structs) 的类型），在没有匹配行时返回 `None`：

```rust
use laravel::numeric::Decimal;

let users: u64 = db::table("users").count().await?;

let highest: Option<i64> = db::table("users").max("votes").await?;

let revenue: Option<Decimal> = db::table("orders")
    .filter(col("status").eq("paid"))
    .sum("total")
    .await?;

let rating: Option<f64> = db::table("reviews").avg("stars").await?;
```

整数的 `sum` 会解码为 `i64` 或 `Decimal`，小数的求和则会解码为 `Decimal`。要统计不重复的值的数量，请选择 `col("user_id").count_distinct()`。

<a id="chunking-and-streaming" name="chunking-and-streaming"></a>
### 分块与流式处理

当你需要处理数千行数据时，肯定不希望一次性将它们全部加载到内存中。`chunk_by_id` 会返回一个按整数键排序的分页数据行流。每一页都从上一页最后一个键之后开始，因此循环体可以安全地更新或删除它所读取的行：

```rust
use laravel::db::{self, col, values};
use laravel::stream::TryStreamExt;

let mut pages = db::table("users")
    .filter(col("active").eq(false))
    .chunk_by_id::<User>(100, "id");

while let Some(users) = pages.try_next().await? {
    let ids: Vec<i64> = users.iter().map(|user| user.id).collect();

    db::table("users")
        .filter(col("id").is_in(&ids))
        .update(values! { archived: true })
        .await?;
}
```

查询必须选择该键列。要按键值从高到低迭代，请传入 `col("id").desc()` 而不是 `"id"`。`lazy_by_id` 接受相同的参数，在仍然按页查询的同时，每次只产出单行数据：

```rust
let mut newest_first = db::table("users").lazy_by_id::<User>(500, col("id").desc());

while let Some(user) = newest_first.try_next().await? {
    println!("{}: {}", user.id, user.name);
}
```

相比之下，`chunk(size)` 使用 limit 和 offset 进行分页，因此查询需要指定 `order_by`。请仅在循环体不会改变匹配行集合时使用它。`cursor` 会流式传输单个查询的每一行，并一直持有其数据库连接直到流结束。

<a id="select-statements" name="select-statements"></a>
## Select 语句

你可能并不总是想从数据库表中选择所有列。使用 `select` 指定你需要的列（包括可选的 `as` 别名），使用 `add_select` 向现有的 select 子句追加更多列，并使用 `distinct` 仅返回唯一不重复的行：

```rust
let users = db::table("users")
    .select(["id", "users.name as author"])
    .add_select(["email"])
    .distinct();
```

数组只能包含同一类型的元素。要混合传入列名和表达式，请传入元组：

```rust
let totals = db::table("orders")
    .select(("user_id", col("total").sum().alias("lifetime_total")))
    .group_by(["user_id"]);
```

> [!WARNING]
> 尽管 Laravel 会对每个表名和列名加上引号以防止 SQL 注入，但将不受信任的请求输入作为列名传入，仍可能暴露用户本不应读取或用于排序的列。在将用户提供的列名传入查询之前，务必先根据显式的白名单进行校验。

<a id="conditions" name="conditions"></a>
## 条件

<a id="comparing-columns-and-values" name="comparing-columns-and-values"></a>
### 比较列与值

`filter` 将查询结果限制为满足条件的行。使用 `col` 和比较方法来构建条件：

```rust
db::table("users").filter(col("votes").ge(100));
```

| 方法 | SQL |
| --- | --- |
| `eq`, `ne` | `=`, `<>` |
| `lt`, `le`, `gt`, `ge` | `<`, `<=`, `>`, `>=` |
| `like` | `like`，或在 PostgreSQL 上为 `ilike` |
| `starts_with`, `ends_with`, `contains` | 自动转义 `%` 和 `_` 的 `like` |
| `like_case_sensitive` | `like`，或在 SQLite 上为 `glob` |
| `is_in`, `is_not_in` | `in (...)`, `not in (...)` |
| `is_null`, `is_not_null` | `is null`, `is not null` |
| `between` | `between ... and ...` |

比较方法的参数是一个值，因此传入的字符串会作为绑定参数。要比较两个列，请将另一个列也用 `col` 包装起来：

```rust
db::table("posts").filter(col("updated_at").gt(col("created_at")));
```

`like` 会根据各数据库的默认设置忽略大小写进行模式匹配。若要针对用户输入进行字面量前缀、后缀或子串匹配，请使用 `starts_with`、`ends_with` 或 `contains`，它们会自动转义 `%`、`_` 和 `\`。

当需要区分大小写时（例如优惠券代码），请使用 `like_case_sensitive`。无论列的排序规则如何，它在每种数据库上都能区分 `SUMMER25` 和 `summer25`：

```rust
db::table("coupons").filter(col("code").like_case_sensitive("SUMMER%"));
```

在 SQLite 上，它的模式必须是一个值（例如字符串），而不能是另一列。

`is_null` 和 `is_not_null` 用于检查 `NULL` 和 `NOT NULL`。与 `None`（例如 `Option` 字段）进行比较也会生成 `is null`：

```rust
db::table("users").filter(col("email_verified_at").is_not_null());
```

在 SQL 中，`col("team_id").ne(2)` 会排除 `team_id` 为 `NULL` 的行。当你希望包含这些行时，请使用 `is_distinct_from`，它会将 `NULL` 视为一个独立的值：

```rust
let team_id: Option<i64> = Some(2);

db::table("users").filter(col("team_id").is_distinct_from(team_id));
```

对于没有专用方法的数据库特定或自定义运算符（例如 PostgreSQL 的正则运算符 `~*`），请向 `filter` 传入一个 [`db::raw!`](#raw-expressions) 条件：

```rust
db::table("users").filter(db::raw!("email ~* {pattern}"));
```

<a id="combining-conditions" name="combining-conditions"></a>
### 组合条件

使用 `&` 表示 `and`、`|` 表示 `or`、`!` 表示 `not` 来组合条件。运算符优先级与 SQL 一致，因此 `a & b | c` 会按 `(a and b) or c` 求值，你也可以用括号将子表达式括起来以显式分组条件：

```rust
use laravel::time::Timestamp;

let since: Timestamp = "2026-10-01T00:00:00Z".parse()?;

let posts = db::table("posts")
    .filter(col("published").eq(true))
    .filter(
        col("status").eq("featured")
            | (col("votes").ge(50) & col("created_at").gt(since)),
    );
```

```sql
select * from "posts"
where "published" = $1
  and ("status" = $2 or ("votes" >= $3 and "created_at" > $4))
```

多次调用 `filter` 会通过 `and` 组合，且每次调用在生成的 SQL 中都会被包裹在各自的括号内。由于每次调用都以这种方式隔离开来，一个 `filter` 调用中的 `or`（`|`）永远不会绕过另一个 `filter` 调用所添加的约束。

条件本身也是一个值，因此你可以命名它、将它传递给函数，并在循环中构建它。`db::any` 和 `db::all` 用于组合条件列表，而 `filter` 会跳过 `None` 值，这在构建带有可选筛选器的搜索表单时非常方便：

```rust
use laravel::db::{self, Condition, col};
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct UserSearch {
    role: Option<String>,
    name: Option<String>,
    email: Option<String>,
}

pub async fn index(search: Valid<UserSearch>) -> laravel::Result<Json<Vec<User>>> {
    let terms: Vec<Condition> = [
        search.name.as_deref().map(|name| col("name").contains(name)),
        search.email.as_deref().map(|email| col("email").contains(email)),
    ]
    .into_iter()
    .flatten()
    .collect();

    let users = db::table("users")
        .filter(search.role.as_deref().map(|role| col("role").eq(role)))
        .when(!terms.is_empty(), |query| query.filter(db::any(terms)))
        .get()
        .await?;

    Ok(Json(users))
}
```

处理器在过滤之前会先检查列表是否为空，因为没有任何条件的 `db::any` 不会匹配任何行，而空搜索表单应当显示所有人。没有任何条件的 `db::all` 则会匹配每一行。

<a id="lists-and-ranges" name="lists-and-ranges"></a>
### 列表与范围

`is_in` 和 `is_not_in` 接受数组、`Vec`、切片或它们的引用。空的 `is_in` 列表不会匹配任何行，而空的 `is_not_in` 列表会匹配每一行：

```rust
let ids = vec![3, 7, 42];

db::table("users").filter(col("id").is_in(&ids));
db::table("posts").filter(col("status").is_not_in(["draft", "archived"]));
```

`between` 接受一个闭区间。它的上下界可以是值，也可以是列：

```rust
db::table("users").filter(col("votes").between(1, 100));
db::table("patients").filter(col("weight").between(col("min_weight"), col("max_weight")));
```

<a id="subqueries-and-exists" name="subqueries-and-exists"></a>
### 子查询与 exists

你可以直接将另一个查询传入 `is_in` 以根据子查询的结果进行过滤，或者在任何期望传入值的比较位置传入标量子查询：

```rust
let user_id = 42;

let following = db::table("follows")
    .select(["followed_id"])
    .filter(col("follower_id").eq(user_id));

let feed = db::table("posts").filter(col("user_id").is_in(following));

let largest = db::table("orders").select([col("total").max()]);

let biggest_orders = db::table("orders").filter(col("total").eq(largest));
```

当你想要将子查询或普通值放在比较表达式的左侧时，请用 `db::expr` 包装它。例如，下面这个查询会检索所有套餐名称为 `"Pro"` 的用户：

```rust
let plan = db::table("plans")
    .select(["name"])
    .filter(col("plans.id").eq(col("users.plan_id")));

let pro_users = db::table("users").filter(db::expr(plan).eq("Pro"));
```

要将子查询的值作为一列进行选择，请使用 `alias` 为其指定名称。例如，下面这个查询会选择每位用户的姓名以及他们的文章总数（别名为 `posts_count`）：

```rust
let posts = db::table("posts")
    .select([col("*").count()])
    .filter(col("posts.user_id").eq(col("users.id")));

let users = db::table("users").select(("name", posts.alias("posts_count")));
```

如果你想保留表中的所有列，并将子查询作为额外的一列追加，请将该子查询传给 `add_select`：

```rust
let users = db::table("users").add_select([posts.alias("posts_count")]);
```

要按子查询的值对行进行排序，请在 `order_by` 内对子查询调用 `asc` 或 `desc`。例如，下面这个查询按最近一次登录时间列出用户，最晚登录的用户排在最前：

```rust
let last_login = db::table("logins")
    .select([col("created_at").max()])
    .filter(col("logins.user_id").eq(col("users.id")));

let users = db::table("users").order_by(last_login.desc());
```

`db::exists` 会匹配使子查询至少返回一行的记录，并且你可以使用 `col` 引用外层查询的列。例如，下面这个查询会检索至少下过一个订单的每位用户：

```rust
let customers = db::table("users")
    .filter(db::exists(db::table("orders").filter(col("orders.user_id").eq(col("users.id")))));
```
<a id="json-columns" name="json-columns"></a>
### JSON 列

在列名中使用 `->` 读取 JSON 列内部的值，使用 `[n]` 读取数组元素：

```rust
db::table("users").filter(col("options->language").eq("en"));
db::table("users").filter(col("options->languages[0]").eq("en"));
db::table("users").filter(col("options->notifications->mentions").eq(true));
```

请按文档中实际存储的类型进行比较：JSON 数字使用数字类型，JSON 字符串使用字符串类型。在 SQLite 中，`col("options->size").eq("3")` 无法匹配 `{"size": 3}`。

你还可以使用 `json_contains`、`json_has_key` 和 `json_length` 查询 JSON 数组和对象键。与其他条件一样，`json_contains` 和 `json_has_key` 可以使用 `!` 取反：

```rust
db::table("users").filter(col("options->languages").json_contains("en"));
db::table("users").filter(col("options->languages").json_contains(["en", "de"]));
db::table("users").filter(!col("options->theme").json_has_key());
db::table("users").filter(col("options->languages").json_length().gt(1));
```

在 PostgreSQL、MySQL 和 MariaDB 中，`json_contains` 还可以匹配部分 JSON 对象，例如 `col("options").json_contains(json!({ "theme": "dark" }))`。SQLite 仅支持单个值和值数组，因此传入 JSON 对象会返回错误。

当选中的 JSON 路径包含文本时，它会解码为 `String`。PostgreSQL、MySQL 和 MariaDB 会将提取的 JSON 数字和布尔值作为文本返回，而 SQLite 会将它们作为数字返回（布尔值为 `1` 或 `0`），因此对于非文本的 JSON 值，请在条件中进行比较，而不是直接查询选择它们。

<a id="dates" name="dates"></a>
### 日期

你可以使用 `date`、`time`、`year`、`month` 或 `day` 提取日期或时间戳列的一部分，以便按该部分进行过滤或选择：

```rust
use laravel::time::civil::Date;

let halloween: Date = "2026-10-31".parse()?;

db::table("orders").filter(col("created_at").date().eq(halloween));
db::table("orders").filter(col("created_at").year().eq(2026));
```

许多日期条件需要与当前时间进行比较，例如已逾期的账单或今天下的订单。`is_past` 和 `is_future` 将列与 `laravel::now()` 进行比较。`is_today`、`is_before_today` 和 `is_after_today` 将其日期与今天的日期进行比较：

```rust
db::table("invoices").filter(col("due_at").is_past() & col("paid_at").is_null());
db::table("orders").filter(col("created_at").is_today());
db::table("events").filter(col("starts_at").is_after_today());
```

使用 `!` 对条件取反即可包含当前时间或当天：`!col("starts_at").is_future()` 匹配现在或更早开始的事件，而 `!col("due_at").is_before_today()` 匹配今天或之后到期的账单。即使条件取反，日期列中值为 `NULL` 的行仍会被排除。

这些辅助方法在构建条件时会依据 Laravel 应用程序时钟的 UTC 时间进行计算。如果你需要获取特定用户所在时区的“今天”，请改为查询该时区当天开始时间与结束时间之间的范围：

```rust
use laravel::time::{Dates, ToSpan};

let start = laravel::now().in_tz("America/Chicago")?.start_of_day()?;
let end = start.plus(1.day());

db::table("orders").filter(col("created_at").ge(&start) & col("created_at").lt(&end));
```

<a id="full-text-search" name="full-text-search"></a>
### 全文搜索

在大型文本列上使用 `like` 条件会很慢，而且无法对匹配结果进行排序。对于文章或帖子的搜索框，请改用全文搜索。`db::search(columns, terms)` 是一个用于匹配列中包含搜索词（作为单词，而非精确子串）的行的条件。它支持 PostgreSQL、MySQL 和 MariaDB。按搜索条件过滤并不会对结果进行排序，因此如果希望相关性最高的匹配项排在前面，请将同一个搜索表达式传给 `order_by`：

```rust
let search = db::search(["title", "body"], "query builder");

let articles = db::table("articles").filter(search.clone()).order_by(search).limit(10);
```

相关列必须在所搜索的列上精确建立全文索引。请在数据库迁移中使用 [`table.full_text`](/rust/docs/0.x/schema#creating-indexes) 创建该索引，例如 `table.full_text(["title", "body"])`。

你可以通过在 `db::search` 上链式调用各种方法，来自定义数据库解析搜索词的方式：

```rust
let search = db::search(["title", "body"], "\"query builder\" -legacy")
    .language("english")
    .websearch();

let articles = db::table("articles")
    .select(("title", search.relevance().alias("score")))
    .filter(search.clone())
    .order_by(search)
    .limit(10);
```

| 方法 | 数据库 | 描述 |
| --- | --- | --- |
| `websearch()` | PostgreSQL | 搜索引擎语法：使用引号匹配短语，使用 `or`，以及使用 `-` 排除单词 |
| `phrase()` | PostgreSQL | 按顺序匹配相邻的单词 |
| `language(name)` | PostgreSQL | 设置文本搜索配置（默认为 `english`） |
| `boolean()` | MySQL、MariaDB | 布尔模式：必需词前加 `+`，排除词前加 `-`，前缀后加 `*` |
| `expanded()` | MySQL、MariaDB | 使用最佳匹配结果中的词来扩展搜索 |
| `relevance()` | PostgreSQL、MySQL、MariaDB | 返回可作为选择列使用的相关性评分表达式 |

使用了其他数据库专属方法的查询在运行时会失败。PostgreSQL 会进行词干提取，因此搜索“running”可以找到“run”。MySQL 不会进行词干提取，因此需要配合 `boolean()` 搜索 `run*` 来匹配词首。

> [!WARNING]
> MySQL 的 `boolean()` 模式在遇到 `taylor@example.com` 或 `C++` 等常见输入时会因语法错误而失败。请仅在应用程序自己构造的搜索词中使用它。对于来自搜索框的文本，在 MySQL 上请使用默认模式，或在 PostgreSQL 上使用 `websearch()`。

<a id="vector-similarity" name="vector-similarity"></a>
### 向量相似度

向量搜索通过语义而非精确词匹配来查找行。为每一行存储一个向量嵌入（例如由 AI 模型返回的嵌入向量），然后查询与目标嵌入向量最接近的行。向量查询可在安装了 [pgvector](https://github.com/pgvector/pgvector) 扩展的 PostgreSQL 以及 MariaDB 11.7 或更高版本上运行。

要存储嵌入向量，请使用 `db::vector` 将其包装：

```rust
use laravel::db::{self, values};

// The embedding your AI provider returns for the document's text...
let embedding: Vec<f32> = vec![0.12, -0.53, 0.88];

db::table("documents")
    .insert(values! { title: "Napa Valley wineries", embedding: db::vector(&embedding) })
    .await?;
```

`similar_to(column, embedding, min_similarity)` 会过滤出与给定嵌入向量相似度至少达到 `min_similarity` 的行，并将最接近的匹配项排在前面。余弦相似度的取值范围为 -1 到 1。方向相同的向量得分为 1，相互垂直的向量得分为 0，方向相反的向量得分为 -1：

```rust
#[derive(db::FromRow)]
pub struct Document {
    id: i64,
    title: String,
}

let documents: Vec<Document> = db::table("documents")
    .similar_to("embedding", &embedding, 0.4)
    .limit(10)
    .get()
    .await?;
```

用于搜索的嵌入向量必须与该列具有相同的维度。如需更精细的控制，`col("embedding").cosine_distance(&embedding)` 是一个可用于选择、过滤和排序的表达式。要读回存储的向量，可将其解码为 `db::Vector`，之后可直接原样传给 `similar_to`。

<a id="ordering-grouping-limit-and-offset" name="ordering-grouping-limit-and-offset"></a>
## 排序、分组、限制与偏移

`order_by` 方法按给定列对查询结果进行排序。传入列名会按升序排序，你也可以传入带有 `.asc()` 或 `.desc()` 的 `col` 表达式来指定排序方向。你可以链式调用多个 `order_by` 以按多个列进行排序：

```rust
db::table("users").order_by(col("created_at").desc()).order_by("name");
```

`latest` 和 `oldest` 按日期列排序，分别将最新或最旧的记录排在前面，这满足了大多数信息流和活动日志的需求：

```rust
db::table("logins").latest("created_at").limit(10);
```

与 `order_by` 一样，`latest` 和 `oldest` 也接受列表达式和原生 SQL。例如，你可以按最新回复对论坛帖子进行排序，并在帖子尚无回复时回退到 `created_at`：

```rust
db::table("threads").latest(db::raw!("coalesce(last_reply_at, created_at)"));
```

要按你指定顺序的值列表对行进行排序（例如按客服团队处理工单的状态顺序），请使用 `in_order_of`。值不在列表中的行会排在最后。这些值可以是字符串、数字，或者派生了 `Enum` 的枚举：

```rust
db::table("tickets").in_order_of("status", ["escalated", "open", "pending"]).order_by("id");
```

你可以使用 `db::random()` 对行进行随机排序：

```rust
let quote: Option<String> = db::table("quotes").order_by(db::random()).value("body").await?;
```

要从查询中移除所有现有的 `order_by` 子句并可选地应用新的排序方式，请调用 `unordered`：

```rust
let query = db::table("users").order_by("name");

let unordered_users: Vec<User> = query.clone().unordered().get().await?;
let reordered_users: Vec<User> = query.unordered().order_by("email").get().await?;
```

`group_by` 和 `having` 方法可用于对查询结果进行分组并过滤分组后的结果。请在 `having` 中重复编写聚合表达式，而不是引用其别名，因为 PostgreSQL 不允许在 `HAVING` 子句中使用列别名：

```rust
let busy_days = db::table("orders")
    .select((col("created_at").date().alias("day"), col("*").count().alias("orders")))
    .group_by([col("created_at").date()])
    .having(col("*").count().gt(100));
```

你可以使用 `limit` 和 `offset` 来限制返回的行数或跳过指定数量的行。`for_page(page, per_page)` 方法使用从 1 开始的页码一次性同时设置这两者：

```rust
db::table("users").order_by("id").for_page(3, 15); // limit 15 offset 30
```

要从请求中读取当前页码并自动生成分页链接，请改用 `paginate`。欲了解更多信息，请参阅[分页](/rust/docs/0.x/pagination)指南。

<a id="conditional-clauses" name="conditional-clauses"></a>
## 条件子句

有时你可能希望仅在满足特定条件时才应用查询子句，例如根据传入请求中的可选参数进行过滤。使用 `when` 可在布尔值为真时应用子句，使用 `when_some` 可在 `Option` 包含值时应用子句：

```rust
let only_verified = true;
let per_page: Option<u64> = Some(25);

let users = db::table("users")
    .when(only_verified, |query| query.filter(!col("email_verified_at").is_null()))
    .when_some(per_page, |query, per_page| query.limit(per_page));
```

当多个查询共享相同的约束条件时，可以将它们提取到一个接收并返回 `db::Builder` 的辅助函数中：

```rust
use laravel::db::{self, col};

fn published(query: db::Builder) -> db::Builder {
    query.filter(col("published").eq(true) & !col("published_at").is_null())
}

let posts = published(db::table("posts")).latest("published_at").limit(10);
let count = published(db::table("posts")).filter(col("user_id").eq(42)).count().await?;
```

<a id="joins" name="joins"></a>
## 连接查询

你可以使用 `join`、`left_join` 和 `right_join` 将其他表连接到你的查询中。每个方法都接受一个表名（带有可选别名）以及一个使用与 `filter` 相同的条件 API 构建的连接条件。例如，下面的查询将订单与其用户以及任何已批准的退款连接起来：

```rust
let lines = db::table("orders as o")
    .join("users as u", col("u.id").eq(col("o.user_id")))
    .left_join(
        "refunds as r",
        col("r.order_id").eq(col("o.id")) & col("r.status").eq("approved"),
    )
    .select(["o.id", "u.email", "r.amount as refunded"]);
```

对于没有连接条件的笛卡尔积，请使用 `cross_join`：

```rust
let variants = db::table("sizes").cross_join("colors");
```

你还可以通过使用 `db::sub` 为子查询指定别名来连接子查询。例如，下面的查询将每个用户与其最新帖子的时间戳连接起来：

```rust
let latest = db::table("posts")
    .select(("user_id", col("created_at").max().alias("last_posted_at")))
    .group_by(["user_id"]);

let authors = db::table("users")
    .join(db::sub(latest, "latest"), col("latest.user_id").eq(col("users.id")))
    .select(["users.name", "latest.last_posted_at"]);
```

你也可以将 `db::sub` 传给 `db::table`，以直接从派生表中进行查询。

<a id="unions" name="unions"></a>
## 联合查询

你可以使用 `db::union`（移除重复行）或 `db::union_all`（保留所有行）来合并两个或多个查询的结果。链式调用到联合查询上的任何子句（如 `order_by`、`limit` 或 `filter`）都会应用于合并后的结果集：

```rust
use laravel::db::{self, col};

let no_first_name = db::table("users").filter(col("first_name").is_null());
let no_last_name = db::table("users").filter(col("last_name").is_null());

let users = db::union([no_first_name, no_last_name]).order_by("id");
```

联合查询中的每个查询都可以定义自己的排序和行数限制。例如，下面的查询返回金额最大的三笔订单和最小的三笔订单：

```rust
let largest = db::table("orders").order_by(col("total").desc()).limit(3);
let smallest = db::table("orders").order_by("total").limit(3);

let extremes = db::union_all([largest, smallest]);
```

各个查询必须选择相同数量的列。当你合并模型查询时，例如 `db::union([Post::query().filter(..), Post::query().filter(..)])`，联合查询会返回模型。

<a id="raw-expressions" name="raw-expressions"></a>
## 原生表达式

有时你可能需要插入查询构造器未直接建模的 SQL 表达式，例如窗口函数或自定义算术运算。使用 `db::raw!` 嵌入原生 SQL，同时像 [`db::query!`](/rust/docs/0.x/database#captured-bindings) 一样通过 `{name}`（或使用 `{...name}` 展开列表）安全地绑定 Rust 变量。在查询构造器期望传入条件、值、选择列、排序或表的任何位置，都可以传入原生表达式：

```rust
let (multiplier, minimum) = (1.5, 1000);
let seasons = [2025, 2026];

let ranked = db::table("players")
    .select(["name"])
    .add_select([db::raw!("rank() over (order by score desc)").alias("position")])
    .filter(db::raw!("score * {multiplier} > {minimum}"))
    .filter(db::raw!("season in ({...seasons})"))
    .order_by(db::raw!("score * {multiplier}").desc());
```

原生排序默认按升序排列，因此请在 `db::raw!` 上链式调用 `.desc()`，而不是在 SQL 字符串中编写 `DESC`。

你可以使用 `&`、`|` 和 `!` 将 `db::raw!` 条件与其他条件组合。例如，下面的查询会检索非草稿的热门帖子：

```rust
let views = 1000;

let popular = db::table("posts").filter(db::raw!("views > {views}") & col("draft").eq(false));
```

当你需要在运行时动态构造原生 SQL 时，请在确认字符串中不包含任何不可信的用户输入后，将其包装在 `AssertSqlSafe` 中。Laravel 会不带参数绑定直接按原样嵌入该字符串：

```rust
use laravel::db::sqlx::AssertSqlSafe;

let latest = true;
let function = if latest { "max" } else { "min" };

db::table("posts").select([
    db::raw!(AssertSqlSafe(format!("{function}(created_at)"))).alias("at"),
]);
```
<a id="inserts" name="inserts"></a>
## 插入

下面的写入方法通过 `db::table` 直接操作数据库表。如果你正在使用模型，请改用 [`create!`、`insert` 和 `upsert`](/rust/docs/0.x/models#creating-models)，这样 Laravel 会自动检查列并管理时间戳。

将 `insert` 与 `db::values!` 宏配合使用，可以向表中插入新行。将每一列写成 `column: value` 键值对的形式；当列名不是有效的 Rust 标识符时，请使用带引号的字符串作为键：

```rust
use laravel::db::{self, values};

db::table("users")
    .insert(values! {
        name: "Taylor",
        email: "taylor@example.com",
        votes: 0,
    })
    .await?;
```

要在单条语句中插入多行，请传入一个由 `values!` 行组成的数组或 `Vec`，且所有行都指定相同的列。`insert` 方法会返回插入的行数：

```rust
db::table("users")
    .insert([
        values! { name: "Taylor", votes: 0 },
        values! { name: "Abigail", votes: 3 },
    ])
    .await?;
```

当行数据来自诸如 `Vec` 之类的动态集合时，将每一项映射为 `values!` 并收集到一个 `Vec` 中：

```rust
let emails = vec!["taylor@example.com", "abigail@example.com", "jess@example.com"];

let rows: Vec<_> = emails
    .iter()
    .map(|email| values! { email: *email, subscribed: true })
    .collect();

db::table("subscribers").insert(rows).await?;
```

由于每个值都会作为绑定参数发送，超大批量插入可能会触及数据库的参数数量上限（PostgreSQL 和 MySQL 为 65,535，SQLite 为 32,766）。对于大批量导入，请分块迭代（例如 `emails.chunks(1_000)`），并对每个分块分别执行一次 `insert`。

如果表具有自增 ID，请使用 `insert_get_id` 插入一行并立即获取其生成的键值，同时将键列名作为第二个参数传入（在 MySQL 中，这必须是表的自增列）：

```rust
let id = db::table("users").insert_get_id(values! { name: "Taylor" }, "id").await?;
```

要跳过会违反唯一约束的行，请使用 `insert_or_ignore`：

```rust
db::table("users")
    .insert_or_ignore([
        values! { id: 1, email: "taylor@example.com" },
        values! { id: 2, email: "abigail@example.com" },
    ])
    .await?;
```

> [!WARNING]
> `insert_or_ignore` 可能会忽略除重复键之外的其他错误。例如，MySQL 可能会用默认值替换无效值并插入该行。当无效输入必须导致写入失败时，请使用 `insert`。

要直接从另一个查询的结果中插入行，请使用 `insert_using`。目标列名将按照子查询所选列的相同顺序进行填充：

```rust
let inactive = db::table("users").select(["id", "email"]).filter(col("active").eq(false));

db::table("archived_users").insert_using(["user_id", "email"], inactive).await?;
```

<a id="upserts" name="upserts"></a>
### 更新或插入

`upsert` 方法会插入尚不存在的行，并更新已存在的匹配行。第一个参数提供要插入的行，第二个参数列出用于标识现有记录的唯一列，第三个参数列出在找到匹配行时需要更新的列：

```rust
db::table("flights")
    .upsert(
        [
            values! { departure: "Oakland", destination: "San Diego", price: 99 },
            values! { departure: "Chicago", destination: "New York", price: 150 },
        ],
        ["departure", "destination"],
        ["price"],
    )
    .await?;
```

在 PostgreSQL 和 SQLite 中，用于标识记录的列必须具有唯一索引。MySQL 和 MariaDB 会忽略标识列列表，而是使用表上的所有主键索引或唯一索引来检测冲突。

当你需要根据现有行来计算更新后的值，而不是直接替换它们时，请将 `values!` 作为第三个参数传入，并使用 `db::excluded(column)` 引用传入的值。请使用表名限定现有列，以便 PostgreSQL 能够将它们与传入的值区分开来。例如，下面这个 upsert 操作会在路径已存在时递增页面的浏览次数：

```rust
db::table("page_views")
    .upsert(
        values! { path: "/", views: 1 },
        ["path"],
        values! { views: col("page_views.views") + db::excluded("views") },
    )
    .await?;
```

<a id="updates" name="updates"></a>
## 更新

将 `update` 与 `db::values!` 配合使用，可以修改符合查询条件的行。它会返回受影响的行数，并且每个值既可以是字面量，也可以是列表达式：

```rust
db::table("users")
    .filter(col("id").eq(1))
    .update(values! { votes: col("votes") + 1, name: "Taylor" })
    .await?;
```

对于更新计数器或余额等数值列，查询构造器提供了 `increment` 和 `decrement` 方法：

```rust
db::table("users").filter(col("id").eq(1)).increment("votes", 5).await?;
```

要在不覆盖文档其余部分的情况下更新 JSON 列中的单个字段，请在列键中使用 `->` 语法。路径上的父键必须已经存在：

```rust
db::table("users").filter(col("id").eq(1)).update(values! { "options->theme": "dark" }).await?;
```

如果你想更新现有记录，或者在不存在匹配记录时将其插入，请使用 `update_or_insert`。第一个 `values!` 参数定义用于定位现有行的属性，第二个参数提供要更新或插入的值：

```rust
db::table("users")
    .update_or_insert(
        values! { email: "taylor@example.com" },
        values! { name: "Taylor", votes: 2 },
    )
    .await?;
```

由于 `update_or_insert` 在写入前会先检查是否存在匹配行，两个并发请求可能会同时执行插入。当你需要原子性的冲突处理时，请优先使用 [`upsert`](#upserts)。

表级别的更新和删除不能包含连接（join）、`having`、联合查询（union）、排序或限制条数（limit）。如果你需要使用这些子句来限制写入范围，请改用诸如 `col("id").is_in(db::table(..))` 之类的子查询进行过滤。[模型查询](/rust/docs/0.x/models#deleting-models)会自动为你将查询包装在子查询中，因此它们直接支持连接、排序和限制条数。

<a id="deletes" name="deletes"></a>
## 删除

使用 `delete` 删除符合查询条件的行；它会返回被删除的行数。要删除表中的所有行并重置其自增计数器，请调用 `truncate`：

```rust
db::table("users").filter(col("votes").lt(10)).delete().await?;

db::table("sessions").truncate().await?;
```

`truncate` 总是会清空整张表，因此在带有过滤条件、连接、`having`、排序、限制条数或偏移量的查询上调用它会返回错误而不会执行。如果只想删除符合查询条件的行，请使用 `delete`。

在 PostgreSQL 中，`truncate` 还会一并清空通过外键引用目标表的其他表。在 SQLite 中，Laravel 会在单个事务中删除所有行并重置计数器，因此任何通过 `before_starting_transaction` 注册的守卫（guard）都会生效。

<a id="connections-and-transactions" name="connections-and-transactions"></a>
## 连接与事务

除非你使用 `connection` 选择了其他已配置的连接，否则查询默认会在你的默认数据库连接上运行：

```rust
let signups = db::table("events")
    .connection("reporting")
    .filter(col("kind").eq("signup"))
    .count()
    .await?;
```

在 `db::transaction` 回调内部，该连接上的每一次查询构造器调用都会自动在事务中运行，从而使所有语句一同提交或回滚：

```rust
use laravel::db::{self, col, values};

let (from, to, amount) = (1_i64, 2_i64, 25_i64);

db::transaction(async |_| {
    db::table("accounts").filter(col("id").eq(from)).decrement("balance", amount).await?;
    db::table("accounts").filter(col("id").eq(to)).increment("balance", amount).await?;

    db::table("transfers").insert(values! { from_id: from, to_id: to, amount: amount }).await?;

    Ok(())
})
.await?;
```

当连接配置了[读写副本](/rust/docs/0.x/database#read-and-write-connections)时，读查询会自动使用只读副本。若要强制特定查询改为从主写入连接读取，可以在查询上链式调用 `use_write_connection()`。

<a id="pessimistic-locking" name="pessimistic-locking"></a>
### 悲观锁

当两个并发请求读取并更新同一行（例如账户余额）时，一次写入可能会静默覆盖另一次写入。在事务内部，你可以使用 `lock_for_update`（在你的事务结束前阻止其他事务修改或锁定所选行）或 `shared_lock`（允许其他读取但阻止修改）来防止竞态条件：

```rust
use laravel::db::{self, col};
use laravel::numeric::Decimal;

let (id, amount) = (1_i64, Decimal::from(25));

db::transaction(async |_| {
    let balance: Decimal = db::table("accounts")
        .filter(col("id").eq(id))
        .lock_for_update()
        .value("balance")
        .await?
        .or_abort(404)?;

    if balance >= amount {
        db::table("accounts").filter(col("id").eq(id)).decrement("balance", &amount).await?;
    }

    Ok(())
})
.await?;
```

加锁查询始终在主写入连接上运行。SQLite 不支持行级锁，但由于它同一时间只允许一个写入者，你可以使用 [`db::transaction_with_attempts`](/rust/docs/0.x/database#retrying-concurrency-failures) 安全地重试发生争用的事务。

默认情况下，加锁查询会一直等待，直到冲突的锁被释放。调用 `skip_locked()` 可以跳过已被其他事务锁定的行——这在多个工作进程从共享表中认领任务时非常有用；或者调用 `no_wait()`，在行被锁定时立即失败。在 MySQL 上，这两个方法都需要 MySQL 8.0 或更高版本；在 MariaDB 上，`skip_locked` 需要 MariaDB 10.6 或更高版本：

```rust
let next: Option<i64> = db::table("exports")
    .filter(col("started_at").is_null())
    .order_by("id")
    .skip_locked()
    .value("id")
    .await?;
```

<a id="debugging" name="debugging"></a>
## 调试

要在不执行查询的情况下检查它将发送到数据库的 SQL 和绑定参数，请调用 `to_sql`：

```rust
let sql = db::table("users").filter(col("votes").gt(100)).to_sql()?;

assert_eq!(sql.text(), r#"select * from "users" where "votes" > $1"#); // On PostgreSQL.
```

每个已执行的查询也都会分发到你的[查询监听器](/rust/docs/0.x/database#query-diagnostics)。
