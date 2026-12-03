# 数据库：模型

- [简介](#introduction)
- [声明模型](#declaring-models)
    - [表名与列名](#table-and-column-names)
    - [主键](#primary-keys)
    - [定义字段](#defining-fields)
    - [时间戳](#timestamps)
    - [枚举列](#enum-columns)
    - [JSON 列](#json-columns)
    - [跨多列的值](#values-over-several-columns)
- [检索模型](#retrieving-models)
    - [使用类型化列过滤](#filtering-with-typed-columns)
    - [聚合](#aggregates)
    - [与子查询比较](#comparing-with-subqueries)
    - [结果分页](#paginating-results)
    - [作用域](#scopes)
    - [分块与流式处理](#chunking-and-streaming)
    - [结果排序](#ordering-results)
    - [模型比较](#comparing-models)
- [路由模型绑定](#route-model-binding)
    - [自定义键名](#customizing-the-key)
    - [嵌套模型](#nested-models)
- [创建模型](#creating-models)
    - [填充结构体](#fill-structs)
    - [必填列](#required-columns)
    - [同时创建关联模型](#creating-related-models-together)
    - [分步构建创建操作](#building-a-create-in-steps)
    - [查找或创建模型](#finding-or-creating-models)
    - [批量插入多行](#inserting-many-rows)
    - [复制模型](#replicating-models)
- [更新模型](#updating-models)
    - [仅更新请求发送的字段](#updating-only-the-fields-a-request-sends)
    - [递增列值](#incrementing-a-column)
    - [分步构建更新操作](#building-an-update-in-steps)
    - [批量更新多行](#updating-many-rows)
    - [从数据库重新加载](#reloading-from-the-database)
- [删除模型](#deleting-models)
- [序列化模型](#serializing-models)
- [钩子](#hooks)
- [事件](#events)
    - [静默事件](#muting-events)
    - [哪些写入操作会运行钩子和事件](#which-writes-run-hooks-and-events)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了一个对象关系映射器（ORM），用于通过强类型 Rust 结构体操作数据库。每张数据库表都有一个对应的模型，使你能够在编译期检查列名、关联关系与类型的同时，对记录执行查询、插入、更新和删除操作。

模型是一个带有 `#[model]` 注解的 Rust 结构体，其中每个字段对应一个列，每个实例代表一行数据。模型构建于与原生表相同的[查询构造器](/rust/docs/0.x/queries)之上，并使用 `create!` 和 `update!` 宏安全地写入变更。

在开始之前，请先[配置数据库连接](/rust/docs/0.x/database#configuration)，并通过[数据库迁移](/rust/docs/0.x/migrations)创建模型对应的表。模型位于 `src/models/` 目录下，每个模型一个文件，与内置的 `User` 模型存放在一起：

```rust
// src/models/post.rs
use laravel::model::{BelongsTo, model};
use laravel::time::Timestamp;

use crate::models::User;

#[model]
pub struct Post {
    pub id: i64,
    pub user_id: i64,
    pub title: String,
    pub body: Option<String>,
    #[default]
    pub votes: i64,
    #[default]
    pub views: i64,
    pub published_at: Option<Timestamp>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,

    #[belongs_to]
    pub user: BelongsTo<User>,
}
```

`#[default]` 用于标记具有数据库默认值的列（例如 `votes` 和 `views`），使你可以在 `create!` 中省略这些字段，并接收数据库分配的返回值。`user` 字段并不是数据库列，它定义了与撰写该文章的用户之间的[关联关系](/rust/docs/0.x/model-relationships#belongs-to)。

你可以直接在路由处理器中查询模型：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::Post;

pub async fn index() -> laravel::Result<Page> {
    let posts = Post::query()
        .filter(Post::votes.gt(100) & Post::published_at.is_not_null())
        .order_by(Post::published_at.desc())
        .get()
        .await?;

    Ok(inertia::render("Posts/Index", props! { posts }))
}
```

`Post::votes` 和 `Post::published_at` 是[类型化列](#filtering-with-typed-columns)。由于每个列都携带其 Rust 类型，将 `Post::votes` 与字符串进行比较会在编译期报错，而不会等到运行时才失败。

<a id="declaring-models" name="declaring-models"></a>
## 声明模型

将 `#[model]` 应用于带有命名[字段](#defining-fields)的结构体。每个字段的 Rust 类型决定了对应列的读取和写入方式，可空列则使用 `Option<T>` 包装。

`#[model]` 宏会自动派生 `Clone`、`Debug` 和 `Serialize`，因此你无需手动派生它们。如需控制哪些字段会出现在 JSON 和 Inertia 响应中，请参阅[序列化模型](#serializing-models)。

<a id="table-and-column-names" name="table-and-column-names"></a>
### 表名与列名

Laravel 会按约定推断表名、主键和列名，因此大多数模型无需任何覆盖配置：

| 约定 | 规则 | 覆盖方式 |
| --- | --- | --- |
| 连接 | 默认连接 | `#[model(connection = "directory")]` |
| 表名 | 结构体名称转为蛇形命名（snake case）并变为复数：`BlogPost` 对应 `blog_posts`，`Category` 对应 `categories` | `#[model(table = "people")]` |
| 主键 | `id` 字段 | 在其他字段上使用 `#[key]` |
| 列名 | 字段名 | 在字段上使用 `#[column("is_admin")]` |
| 路由键 | 主键 | `#[model(route_key = "slug")]` |

```rust
use laravel::model::model;
use laravel::str::Uuid;

#[model(table = "people", connection = "directory", route_key = "slug")]
pub struct Person {
    #[key]
    pub uuid: Uuid,
    pub slug: String,
    #[column("is_admin")]
    pub admin: bool,
}
```

`#[model]` 会生成诸如 `query`、`find`、`create`、`update` 和 `delete` 等关联函数与方法，因此结构体字段不能重用这些名称。如果数据库表中有名为 `query` 的列，请为 Rust 字段起一个其他名称，并在其上标注 `#[column("query")]`。

<a id="primary-keys" name="primary-keys"></a>
### 主键

Laravel 会根据主键字段的类型来决定新主键的生成方式。大多数表使用由数据库分配的自增 `i64` 主键：

| 主键类型 | 新主键生成方式 |
| --- | --- |
| `i64`、`i32` 及其他整数类型 | 由数据库分配，例如通过 `table.id()` 创建的自增列 |
| `Uuid` | `create` 会生成一个按时间排序的 v7 版本 UUID |
| `Ulid` | `create` 会生成一个 ULID |
| `String` | 创建模型时必须显式提供 |

<a id="defining-fields" name="defining-fields"></a>
### 定义字段

模型结构体上的每个字段都对应其数据库表中的一列。可空列请使用 `Option<T>` 包装；具有数据库默认值的列请标注 `#[default]`，以便在创建记录时可以省略它们。

例如，`Invoice` 模型可以组合使用数字、精确小数、日历日期、IP 地址和时间戳：

```rust
use std::net::IpAddr;

use laravel::model::model;
use laravel::numeric::Decimal;
use laravel::str::Uuid;
use laravel::time::{Timestamp, civil::Date};

#[model]
pub struct Invoice {
    pub id: Uuid,
    pub number: String,
    pub subtotal: Decimal,
    #[default]
    pub paid: bool,
    pub due_on: Option<Date>,
    pub billed_from: Option<IpAddr>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}
```

Laravel 开箱即用地支持以下字段类型（其中任意类型均可使用 `Option<T>` 包装以表示可空列）：

| Rust 类型 | 导入路径 | 列类型 |
| --- | --- | --- |
| `i8`、`i16`、`i32`、`i64` | Prelude | 有符号整数 |
| `u8`、`u16`、`u32`、`u64`、`usize` | Prelude | 无符号整数 |
| `f32`、`f64` | Prelude | 浮点数 |
| `Decimal` | `laravel::numeric::Decimal` | 精确[小数](/rust/docs/0.x/database#decimals)（金额、费率） |
| `bool` | Prelude | 布尔值 |
| `String` | Prelude | 文本 / `VARCHAR` |
| `Vec<u8>` | Prelude | 二进制 / `BLOB` / `BYTEA` |
| `Timestamp` | `laravel::time::Timestamp` | 时间戳（`TIMESTAMPTZ` / `TIMESTAMP`） |
| `civil::Date`、`civil::Time`、`civil::DateTime` | `laravel::time::civil` | 日历日期、时间和日期时间 |
| `Uuid`、`Ulid` | `laravel::str` | UUID 与 ULID |
| `IpAddr`、`Ipv4Addr`、`Ipv6Addr` | `std::net` | IP 地址 |
| `Json<T>`、`serde_json::Value`、`#[derive(db::Json)]` | `laravel::db` | [JSON 列](#json-columns) |
| `#[derive(Enum)]` | Prelude | [枚举列](#enum-columns) |
| `Vector` | `laravel::db::Vector` | 向量嵌入（`pgvector` / MariaDB） |
| `Encrypted<T>` | `laravel::crypt::Encrypted` | [加密列](/rust/docs/0.x/encryption#encrypting-model-columns) |
| `PasswordHash` | `laravel::hash::PasswordHash` | 哈希密码 |
| `RememberToken` | `laravel::auth::RememberToken` | 身份认证记住我令牌 |

<a id="timestamps" name="timestamps"></a>
### 时间戳

如果你的模型定义了 `created_at` 和 `updated_at` 字段（类型为 `Timestamp` 或 `Option<Timestamp>`，以匹配 [`table.timestamps()`](/rust/docs/0.x/schema#column-types)），Laravel 会在执行 `create!` 时自动填充这两个字段，并在每次更新时刷新 `updated_at`。如果你在创建或更新时显式传入了时间戳，Laravel 会保留你的值，这在导入历史记录时非常有用。Laravel 会将模型时间戳截断至当前连接的[时间精度](/rust/docs/0.x/database#time-precision)，使其与数据库存储的值一致。

模型查询方法（`update`、`increment` 和 `decrement`）同样会维护 `updated_at`。批量 `insert` 调用和原生 [`db::table`](/rust/docs/0.x/queries) 查询不会自动设置时间戳，因此在需要时请显式提供。

<a id="enum-columns" name="enum-columns"></a>
### 枚举列

若要将 Rust 枚举存储在文本列中，请同时派生 `Enum` 以及 `Clone`、`Debug`、`Serialize` 和 `Deserialize`。Laravel 会使用每个变体的 Serde 名称（例如配合 `#[serde(rename_all = "snake_case")]` 时的 `"pro"`）进行存储：

```rust
// src/models/customer.rs
use laravel::prelude::*;
use laravel::model::model;
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize, Enum)]
#[serde(rename_all = "snake_case")]
pub enum Plan {
    Free,
    Pro,
}

#[model]
pub struct Customer {
    pub id: i64,
    pub email: String,
    pub plan: Plan,
}
```

枚举列支持类型化查询与写入操作，例如 `Customer::plan.eq(Plan::Pro)` 和 `update!(customer { plan: Plan::Pro })`。若要存储变体中携带数据的枚举，请改用派生 [`db::Json`](#json-columns) 并将其存储在 JSON 列中。

<a id="json-columns" name="json-columns"></a>
### JSON 列

当某一列存储结构化 JSON 数据（例如用户偏好设置或集成配置）时，可以为该数据结构定义一个 Rust 结构体，并同时派生 `db::Json` 以及 `Clone`、`Debug`、`Serialize` 和 `Deserialize`。在数据库迁移中，使用 `table.json(..)` 或 `table.jsonb(..)` 为该列提供底层支持：

```rust
// src/models/user.rs
use laravel::db;
use laravel::model::model;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize, db::Json)]
pub struct Preferences {
    pub theme: String,
    pub notifications: bool,
}

#[model]
pub struct User {
    pub id: i64,
    pub email: String,
    pub preferences: Preferences,
}
```

如果不需要专用结构体，字段也可以使用 `Json<Vec<T>>`、`Json<HashMap<K, V>>` 或 `serde_json::Value`。

在创建带有 `db::Json` 字段的模型时，请传入变量或在 `create!` 内部用圆括号包裹内联结构体字面量，以免它被解析为嵌套的[关联模型](#creating-related-models-together)：

```rust
use laravel::model::create;

let preferences = Preferences {
    theme: "light".into(),
    notifications: true,
};

let mut user = create!(User { email: "taylor@laravel.com", preferences }).await?;
```

若要替换整个 JSON 值，请将更新后的结构体传递给 `update!`：

```rust
use laravel::model::update;

let mut preferences = user.preferences.clone();
preferences.theme = "dark".into();

update!(user { preferences }).await?;
```

若要在不替换整个 JSON 文档的情况下原地更新单个嵌套键，请配合 `db::values!` 和箭头表示法（`column->key`）调用 `update_values`。在模型实例上调用 `update_values` 会通过 SQL 写入变更并原地重新加载该模型，而在查询上调用它则会通过单条语句更新所有匹配的行：

```rust
use laravel::db::values;

user.update_values(values! { "preferences->theme": "dark" }).await?;

User::query()
    .filter(User::id.eq(user.id))
    .update_values(values! { "preferences->notifications": false })
    .await?;
```

你还可以直接通过类型化列上的 `path` 按 JSON 键过滤模型，使用 `->` 分隔嵌套键、使用 `[n]` 索引数组，或者使用 `json_contains` 和 `json_length` 检查 JSON 数组的成员资格与长度：

```rust
let dark_mode_users = User::query()
    .filter(User::preferences.path("theme").eq("dark"))
    .get()
    .await?;

let email_subscribers = User::query()
    .filter(User::preferences.path("notifications->email").eq(true))
    .filter(User::preferences.path("languages[0]").eq("en"))
    .get()
    .await?;
```

要了解更多关于 JSON 路径表达式、`json_contains` 和 `json_length` 的内容，请参阅[查询构造器的 JSON 列章节](/rust/docs/0.x/queries#json-columns)。
<a id="values-over-several-columns" name="values-over-several-columns"></a>
### 跨多列的值

当一个值跨越多个列时（例如包含金额和币种的价格，且你希望分别对其进行求和与索引），可以在持有这些列的结构体上派生 `db::Embed`，并使用 `#[embed]` 标记模型字段：

```rust
// src/models/order.rs
use laravel::db;
use laravel::model::model;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize, db::Embed)]
pub struct Money {
    pub amount: i64,
    pub currency: String,
}

#[model]
pub struct Order {
    pub id: i64,
    #[embed]
    pub total: Money,
    #[embed(prefix = "refunded")]
    pub refunded: Money,
}
```

默认情况下，Laravel 会为每个嵌入列添加模型字段名作为前缀，因此 `total` 会映射到 `total_amount` 和 `total_currency`，而 `refunded` 会映射到 `refunded_amount` 和 `refunded_currency`。传入 `#[embed(prefix = "")]` 可以直接使用嵌入结构体的字段名而不加前缀。嵌入结构体应与 `db::Embed` 一起派生 `Clone`、`Debug`、`Serialize` 和 `Deserialize`，且其每个字段都必须是有效的列类型。

传入单个 `Money` 值即可在 `create!`、`update!`、[填充结构体](#fill-structs)以及查询更新中填充其所有底层列。在 `create!` 中需将结构体字面量用括号括起来，以免被解析为嵌套的关联模型：

```rust
use laravel::model::{create, update};

let usd = |amount| Money { amount, currency: "USD".into() };

let mut order = create!(Order {
    total: usd(1500),
    refunded: (Money { amount: 0, currency: "USD".into() }),
})
.await?;

update!(order { refunded: usd(500) }).await?;
```

`Order::total` 会为每个嵌入字段暴露一个强类型列，使你可以对单个子列进行过滤或提取，或者使用 `eq` 和 `ne` 一次性比较整个嵌入值：

```rust
let large_orders = Order::query()
    .filter(Order::total.amount.gt(1000))
    .get()
    .await?;

let currencies = Order::query()
    .pluck(Order::total.currency)
    .await?;

let price = Money { amount: 1500, currency: "USD".into() };

let matching = Order::query().filter(Order::total.eq(&price)).get().await?;
let others = Order::query().filter(Order::total.ne(&price)).get().await?;
```

更新操作只会写入实际发生变化的子列，并且 JSON 序列化会将该字段表示为嵌套对象（例如 `"total": { "amount": 1500, "currency": "USD" }`）。

<a id="retrieving-models" name="retrieving-models"></a>
## 检索模型

声明模型并迁移其数据表后，你可以使用 `all` 检索表中的所有记录：

```rust
use crate::models::Post;

let posts = Post::all().await?;
```

如需进行过滤、排序、限制数量或[分页](/rust/docs/0.x/pagination)，可以使用 `Post::query()` 开启查询（它封装了该模型数据表的[查询构造器](/rust/docs/0.x/queries)），并以 `get` 结束查询：

```rust
let posts = Post::query()
    .filter(Post::published_at.is_not_null())
    .order_by(Post::published_at.desc())
    .limit(10)
    .get()
    .await?;
```

要按主键检索单个模型，请调用 `find`，它会返回 `Option<Post>`：

```rust
let post: Option<Post> = Post::find(1).await?;
```

如果你希望在不存在匹配行时直接以 `404` 响应失败，请使用 `find_or_fail`。它会返回一个 `ModelNotFound` 错误，Laravel 会自动将其转换为 `404` 响应（为 JSON 客户端渲染 ``No query results for model `Post` with the key `1`.``，或为浏览器渲染 404 错误页面）：

```rust
use laravel::prelude::*;

use crate::models::Post;

pub async fn show(Params(id): Params<i64>) -> laravel::Result<Json<Post>> {
    // Returns a 404 response automatically if no post has this ID...
    let post = Post::find_or_fail(id).await?;

    Ok(Json(post))
}
```

当模型的 ID 像这样直接来自路由参数时，你通常可以直接让[路由模型绑定](#route-model-binding)自动为你加载模型并返回 `404`。

要在单次查询中通过主键检索多个模型，请将主键列表传递给 `find_many`：

```rust
let posts = Post::find_many([1, 2, 3]).await?;
```

要检索符合条件的第一个模型，请使用 `first_where`，或在查询上链式调用 `first` 或 `first_or_fail`。与 `find_or_fail` 一样，当没有匹配行时，`first_or_fail` 会返回 `404` 响应：

```rust
let post = Post::first_where(Post::title.eq("Hello")).await?;

let post = Post::query()
    .filter(Post::votes.gt(100))
    .order_by(Post::published_at.desc())
    .first()
    .await?;

let post = Post::query()
    .filter(Post::slug.eq(slug))
    .first_or_fail()
    .await?;
```

当你已经拥有一组模型并需要获取它们的主键时，可以在切片或 `Vec` 上调用 `keys()` 按顺序提取：

```rust
let users = User::query()
    .order_by(User::name)
    .limit(10)
    .get()
    .await?;

let posts = Post::query()
    .filter(Post::user_id.is_in(users.keys()))
    .get()
    .await?;
```

要在不水合（hydrate）完整模型的情况下检索单个列的值，请将强类型列传递给 `pluck`（返回 `Vec<T>`）或 `value`（返回 `Option<T>`）。两者都会自动推断该列的精确 Rust 类型：

```rust
let titles = Post::query()
    .order_by(Post::title)
    .pluck(Post::title)
    .await?;

let title = Post::query()
    .filter(Post::id.eq(1))
    .value(Post::title)
    .await?;
```

> [!NOTE]
> 由于水合模型需要所有列，模型查询始终会查询所有列，且不提供 `select` 或 `add_select`。如需包含来自关联记录的计算值（例如每篇文章的评论数），请使用 [`with_count` 及其他关联聚合方法](/rust/docs/0.x/model-relationships#counting-related-rows)。如果只想将部分列查询到自定义结构体中，请改用 [`db::table`](/rust/docs/0.x/queries#retrieving-rows)。

<a id="filtering-with-typed-columns" name="filtering-with-typed-columns"></a>
### 使用强类型列进行过滤

`#[model]` 会为结构体上的每个字段生成一个强类型列常量，例如 `Post::title` 和 `Post::votes`。每个列都提供经过类型检查的比较方法（如 `eq`、`ne`、`lt`、`gt`、`is_in` 和 `is_null`），因此将列与错误类型进行比较会在编译期报错：

```rust
let posts = Post::query()
    .filter(Post::user_id.eq(user.id))
    .filter(Post::votes.ge(10))
    .filter(Post::published_at.is_not_null())
    .get()
    .await?;

let selected = Post::query()
    .filter(Post::id.is_in([1, 2, 3]))
    .filter(Post::title.ne("Draft"))
    .get()
    .await?;
```

每个比较方法都接受所有权值、引用或同一类型的另一个列；`String` 列还接受 `&str`，`Option<T>` 列还接受 `T`。可以使用 `&`、`|` 和 `!` 来组合条件：

```rust
let posts = Post::query()
    .filter(Post::title.starts_with("Laravel") & Post::votes.ge(10))
    .filter(Post::updated_at.gt(Post::created_at))
    .order_by(Post::votes.desc())
    .get()
    .await?;
```

以下是强类型列上所有可用的比较和排序方法：

| 方法 | 适用列 | SQL |
| --- | --- | --- |
| `eq`、`ne`、`lt`、`le`、`gt`、`ge` | 所有列 | `=`、`<>`、`<`、`<=`、`>`、`>=` |
| `is_in(values)`、`is_not_in(values)` | 所有列 | `in (...)`、`not in (...)`。空的 `is_in` 不匹配任何行，空的 `is_not_in` 匹配所有行，而[子查询](#comparing-with-subqueries)匹配其返回的行 |
| `between(low, high)` | 所有列 | `between ... and ...` |
| `is_null()`、`is_not_null()` | `Option<T>` 列 | `is null`、`is not null` |
| `like(pattern)` | `String` 和 `Option<String>` 列 | `like`，其中 `%` 和 `_` 为通配符 |
| `like_case_sensitive(pattern)` | `String` 和 `Option<String>` 列 | 在所有数据库中均区分大小写的 `like` |
| `starts_with`、`ends_with`、`contains` | `String` 和 `Option<String>` 列 | `like`，其中文本中的 `%` 和 `_` 仅匹配字面字符本身 |
| `is_past()`、`is_future()` | `Timestamp` 和 `Option<Timestamp>` 列 | `<` 或 `>` [当前时间](/rust/docs/0.x/queries#dates) |
| `is_today()`、`is_before_today()`、`is_after_today()` | `Timestamp` 和 `Option<Timestamp>` 列 | 该列的日期 `=`、`<` 或 `>` UTC 今天的日期 |
| `asc()`、`desc()` | 所有列 | 排序方式 |

你还可以在查询构造器期望传入列的任何地方传递强类型列，包括 `order_by`、`pluck` 以及 `group_by([Post::user_id])`。

当你需要强类型列尚未建模的 SQL 条件时，可以将其与 `db::raw!` 结合使用：

```rust
use laravel::db;

let posts = Post::query()
    .filter(Post::votes.gt(100) & db::raw!("extract(dow from created_at) = 1"))
    .get()
    .await?;
```

<a id="aggregates" name="aggregates"></a>
### 聚合查询

模型查询支持与 [`db::table`](/rust/docs/0.x/queries#aggregates) 相同的聚合方法，包括 `count`、`exists`、`sum`、`avg`、`min` 和 `max`：

```rust
let published = Post::query()
    .filter(Post::published_at.is_not_null())
    .count()
    .await?;

let has_drafts = Post::query()
    .filter(Post::published_at.is_null())
    .exists()
    .await?;

let total_votes: Option<i64> = Post::query().sum(Post::votes).await?;
let average_votes: Option<f64> = Post::query().avg(Post::votes).await?;
let top_votes: Option<i64> = Post::query().max(Post::votes).await?;
```

<a id="comparing-with-subqueries" name="comparing-with-subqueries"></a>
### 使用子查询进行比较

有时你想要比较的值位于另一张表中，或者需要跨行进行聚合计算。例如，你可能想列出曾评论过精选文章的用户所撰写的文章，或者列出点赞数高于全站平均水平的文章。与其先将这些值加载出来，不如在模型查询上调用 `select_column`，将其收窄为单个列或聚合表达式，然后将其传递给 `is_in` 或任意比较方法，使数据库将其作为子查询执行：

```rust
let commented = Comment::query()
    .join("posts", Post::id.eq(Comment::post_id))
    .filter(Post::featured.eq(true))
    .select_column(Comment::user_id);

let posts = Post::query()
    .filter(Post::user_id.is_in(commented))
    .get()
    .await?;

let average = Post::query().select_column(Post::votes.avg());

let popular = Post::query()
    .filter(Post::votes.gt(average))
    .get()
    .await?;
```

你可以传入任何强类型列、列聚合方法（`count`、`count_distinct`、`sum`、`avg`、`min`、`max`），或查询单个列的 `db::table` 查询。

<a id="paginating-results" name="paginating-results"></a>
### 结果分页

在展示较长的模型列表时，可以在模型查询上调用 `paginate`，以返回单页记录以及分页链接和总数：

```rust
let posts = Post::query()
    .filter(Post::published_at.is_not_null())
    .order_by(Post::published_at.desc())
    .paginate(15)
    .await?;
```

你也可以调用 `simple_paginate` 实现不执行总数查询的“上一页/下一页”分页，或针对大型数据集调用 `cursor_paginate` 实现基于游标的分页。要了解更多关于渲染分页链接、无限滚动以及自定义分页 URL 的内容，请查阅[分页指南](/rust/docs/0.x/pagination)。

<a id="scopes" name="scopes"></a>
### 查询作用域

如果你发现在多个查询中重复使用相同的过滤条件（例如热门文章或已发布文章），可以在模型上定义一个返回 `db::Condition` 的关联函数作为作用域，然后将其传递给 `filter`：

```rust
use laravel::db::Condition;

impl Post {
    pub fn popular() -> Condition {
        Post::votes.gt(100)
    }

    pub fn is_published() -> Condition {
        Post::published_at.is_not_null()
    }
}

let posts = Post::query()
    .filter(Post::popular() & Post::is_published())
    .get()
    .await?;
```

由于 `#[model]` 会为每个字段定义一个强类型列常量，请为作用域起一个与列字段不同的名称（例如使用 `is_published` 而不是 `published_at`）。

作用域也可以接收参数，例如按特定作者过滤文章：

```rust
impl Post {
    pub fn by(user: &User) -> Condition {
        Post::user_id.eq(user.id)
    }
}

let posts = Post::query()
    .filter(Post::by(&user) & Post::is_published())
    .get()
    .await?;
```

如果一个可复用的作用域除了过滤条件外，还需要应用排序、数量限制或预加载，则可以接收并返回 `Builder<Self>`，并通过 `scope` 将其链式调用到任意查询上：

```rust
use laravel::db::Builder;

impl Post {
    pub fn trending(query: Builder<Post>) -> Builder<Post> {
        query.filter(Post::votes.gt(10)).order_by(Post::votes.desc()).limit(10)
    }
}

let posts = Post::query()
    .filter(Post::is_published())
    .scope(Post::trending)
    .get()
    .await?;
```

<a id="chunking-and-streaming" name="chunking-and-streaming"></a>
### 分块与流式处理

当控制台命令或后台任务需要处理数以万计的模型时，一次性将它们全部加载到内存中是不切实际的。相反，可以使用 `chunk_by_id` 按页流式处理模型；它按主键分页，因此即使你在循环过程中不断更新或删除行，依然能保持安全：

```rust
use laravel::stream::TryStreamExt;

let mut pages = Post::query().filter(Post::votes.eq(0)).chunk_by_id(100);

while let Some(posts) = pages.try_next().await? {
    for post in posts {
        post.delete().await?;
    }
}
```

`lazy_by_id` 会以逐个模型的方式产出相同的分页结果，而 `chunk` 则使用查询自身的 `order_by` 子句进行分页。使用 `chunk_by_id_desc` 或 `lazy_by_id_desc` 可以按主键从大到小遍历。所有这些分块方法都会为每一页预加载通过 `with` 请求的任何[关联关系](/rust/docs/0.x/model-relationships#eager-loading)。相比之下，`cursor` 会在单个查询上流式读取单条记录，因此无法预加载关联关系。

<a id="ordering-results" name="ordering-results"></a>
### 结果排序

要对模型查询进行排序，请将强类型列传递给 `order_by`（默认为升序，或调用 `.desc()` 进行降序排列）。链式调用多个 `order_by` 会按顺序添加次级排序条件：

```rust
let posts = Post::query()
    .order_by(Post::votes.desc())
    .order_by(Post::title)
    .get()
    .await?;
```

对于按时间戳列排序，`latest` 会按最新优先排列，而 `oldest` 会按最早优先排列：

```rust
let posts = Post::query().latest(Post::created_at).limit(10).get().await?;
```

有时你需要按自定义的业务顺序而不是按字母或数字顺序对行进行排序。例如，工单队列应当将紧急工单排在高优先级工单之前，尽管按字母顺序 `"urgent"` 排在 `"high"` 之后：

```rust
// src/models/ticket.rs
use laravel::prelude::*;
use laravel::model::model;
use laravel::time::Timestamp;
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Serialize, Deserialize, Enum)]
#[serde(rename_all = "snake_case")]
pub enum Priority {
    Low,
    Medium,
    High,
    Urgent,
}

#[model]
pub struct Ticket {
    pub id: i64,
    pub priority: Priority,
    pub created_at: Timestamp,
}
```

使用 `in_order_of` 可以根据列值在列表中的位置对行进行排序。任何值不在该列表中的行都会排在最后：

```rust
use crate::models::{Priority, Ticket};

let tickets = Ticket::query()
    .in_order_of(Ticket::priority, [Priority::Urgent, Priority::High])
    .order_by(Ticket::created_at)
    .get()
    .await?;
```

此查询会先返回紧急工单，其次是高优先级工单，最后是低优先级和中优先级工单（每组内部按最早优先排序）。由于 `in_order_of` 会针对列进行类型检查，`[Priority::Urgent]` 可以通过编译，而 `["urgent"]` 则不能。

<a id="comparing-models" name="comparing-models"></a>
### 比较模型

要检查两个模型实例是否代表同一条数据库记录（例如检查评论的作者是否也是文章的作者），请调用 `is` 或 `is_not`。已加载的 `#[belongs_to]` 和 `#[has_one]` 关联关系直接支持这两个方法：

```rust
let post = Post::query()
    .with(Post::user)
    .with(Post::comments.with(Comment::user))
    .find_or_fail(id)
    .await?;

for comment in &post.comments {
    let from_author = comment.user.is(&post.user);
}
```

`is` 仅比较模型的主键和数据库连接，因此从 `archive` 连接加载的用户不会被视为等于默认连接上具有相同主键的用户，而其他列已更新的模型仍然与其原始记录匹配。如果你希望在每个字段上进行值级别的比较（例如在测试中），请派生 `PartialEq` 并使用 `==`。当 `#[belongs_to]` 关联关系尚未加载时，请直接比较外键（`post.user_id == user.id`）。
<a id="route-model-binding" name="route-model-binding"></a>
## 路由模型绑定

查看或修改模型的路由通常会在 URL 中包含该模型的键，例如 `/posts/42`。无需手动查询文章记录，只需将其声明为处理器参数即可。Laravel 会根据与结构体名称对应的蛇形命名（snake case）路由参数来解析模型：`Post` 对应 `{post}`，`BlogPost` 对应 `{blog_post}`：

```rust
// src/routes/web.rs
route.get("/posts/{post}", posts::show);
```

```rust
use laravel::inertia::{self, Page, props};

use crate::models::Post;

pub async fn show(post: Post) -> Page {
    inertia::render("Posts/Show", props! { post })
}
```

Laravel 会将该参数与模型的主键或配置的 `route_key` 进行匹配。如果记录不存在或参数值无法解析（例如主键类型为 `i64` 时请求 `/posts/hello`），系统将自动返回 `404` 响应。

你也可以直接向 `route!` 和 `redirect!` 传入模型实例，以代替原始键值：

```rust
// "/posts/42", or "/posts/hello-world" with route_key = "slug"
Ok(redirect!(posts::show, &post))
```

当一条路由需要绑定两个相同模型类型的参数时（例如 `/users/{user}/friends/{friend}`），可以将其中一个提取为 `user: User`，并使用 `request.model::<User>("friend").await?` 来解析另一个。

<a id="customizing-the-key" name="customizing-the-key"></a>
### 自定义键

有时，某条单独的路由需要按不同的列来解析模型。例如，公开的博客路由可能通过 `slug` 查找文章，而后台管理路由继续使用主键。此时只需在路由参数中用冒号指定列名，同时在处理器中依然提取 `post: Post` 即可：

```rust
// src/routes/web.rs
route.get("/blog/{post:slug}", blog::show);
route.get("/admin/posts/{post}", admin::posts::show);
```

Laravel 会使用该列对应的 Rust 类型来解析路由片段，该类型必须是文本、整数、UUID 或 ULID。如果指定的字段在模型上不存在，则会失败并返回包含该未知字段名称的 `500` 错误。

URL 生成会自动遵循每条路由的参数语法，因此传入同一个 `Post` 实例即可为这两条路由生成正确的 URL：

```rust
route!(blog::show, &post)?;         // "http://localhost/blog/hello-world"
route!(admin::posts::show, &post)?; // "http://localhost/admin/posts/42"
```

如果希望所有路由都按同一列绑定模型，可以如[表名与列名](#table-and-column-names)中所示，改为在 `#[model]` 上设置 `route_key`。

<a id="nested-models" name="nested-models"></a>
### 嵌套模型

路由可以将一个模型嵌套在另一个模型之下，例如 `/users/{user}/blog/{post:slug}`。当子参数使用类似 `{post:slug}` 的[自定义键](#customizing-the-key)时，Laravel 会自动将文章的作用域限定到该用户下。请求其他用户的文章会返回 `404`，从而允许两位用户各自拥有一篇 slug 为 `hello-world` 的文章：

```rust
route.get("/users/{user}/blog/{post:slug}", blog::show);

pub async fn show(user: User, post: Post) -> Page {
    inertia::render("Posts/Show", props! { user, post })
}
```

当子参数按主键绑定时（如 `/users/{user}/posts/{post}`），Laravel 默认会独立绑定它。如果需要要求子模型必须属于父模型，请在路由或嵌套的 [`resource!`](/rust/docs/0.x/routing#nested-resources) 上调用 `scope_bindings`：

```rust
route.get("/users/{user}/posts/{post}", posts::show).scope_bindings();

resource!(users::posts).scope_bindings();
```

若要为整组路由启用作用域绑定，请在 `group` 之前调用 `scope_bindings`：

```rust
route.scope_bindings().group(|route| {
    route.get("/users/{user}/posts/{post}", posts::show);
    route.get("/teams/{team}/members/{user}", members::show);
});
```

Laravel 会通过连接这两个模型的[关联关系](/rust/docs/0.x/model-relationships)来解析限定作用域的子模型。首先，它会在父模型上查找与子参数名称复数形式相匹配的关联关系（例如 `{post}` 对应 `User::posts`），支持 `#[has_one]`、`#[has_many]`、`#[belongs_to_many]` 以及[穿透关联](/rust/docs/0.x/model-relationships#has-many-through)。启用 `scope_bindings` 后，`/teams/{team}/members/{user}` 仅匹配该团队的成员，`/projects/{project}/deployments/{deployment}` 仅匹配属于该项目环境的部署。如果父模型上没有匹配的关联名称，Laravel 会回退到子模型上指向父模型的 `#[belongs_to]` 关联，或这两个模型之间唯一的关联关系。诸如 `latest_order` 之类的[多中有一（Has-one-of-many）](/rust/docs/0.x/model-relationships#has-one-of-many)关联绝不会被用于限定绑定作用域，而诸如 `admins` 之类的[过滤关联](/rust/docs/0.x/model-relationships#filtered-relationships)也绝不会遮蔽诸如 `members` 之类的未过滤关联。

父参数是指紧邻子参数之前的参数，以其模型命名（例如 `User` 对应 `{user}`）。你也可以按照子模型上的 `#[belongs_to]` 关联来命名父参数，例如当 `Post` 声明了 `author` 关联时使用 `{author}`：

```rust
use laravel::model::{BelongsTo, model};

#[model]
pub struct Post {
    pub id: i64,
    pub author_id: i64,
    pub title: String,
    #[belongs_to]
    pub author: BelongsTo<User>,
}
```

```rust
route.get("/authors/{author}/posts/{post}", posts::show).scope_bindings();
```

在这个处理器中，提取 `post: Post` 并使用 `request.model::<User>("author").await?` 来查找作者。

如果两个模型之间存在多个关联关系且没有任何一个与参数名称匹配，Laravel 会返回列出这些存在歧义的关联关系的 `500` 错误。如果两个模型之间不存在任何关联关系，则子模型会在不限定作用域的情况下进行绑定。

若要在带有自定义键的路由上禁用自动作用域绑定，请在路由或路由组上调用 `without_scoped_bindings`：

```rust
route.get("/users/{user}/blog/{post:slug}", blog::show).without_scoped_bindings();
```

路由级别的调用会覆盖其所属路由组的设置，因此 `scope_bindings` 路由组内的单条路由可以使用 `without_scoped_bindings` 选择退出，反之亦然。

<a id="creating-models" name="creating-models"></a>
## 创建模型

`create!` 会插入一行记录并返回已存储的模型，其中已填充生成的键、[时间戳](#timestamps)以及数据库默认值。以下处理器为已登录用户创建一篇文章：

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::models::{Post, User};

pub async fn store(Authenticated(user): Authenticated<User>) -> laravel::Result<Redirect> {
    let post = create!(Post { title: "My first post", user: &user }).await?;

    Ok(redirect!(posts::show, &post))
}
```

每个字段都会设置同名的列，任何被省略的列将接收 `NULL` 或其数据库默认值。字段简写语法与标准 Rust 结构体字面量一致，且 [`#[belongs_to]` 关联](/rust/docs/0.x/model-relationships#belongs-to)可直接接收关联模型，因此 `user: &user` 会自动填充 `user_id`。

每个字段都接受与其列类型相同的值或用于克隆的引用，同时支持常见转换：为 `String` 传入 `&str`，为 `Option<T>` 传入 `T`，为 `Timestamp` 传入 `laravel::now()`，以及为 `PasswordHash` 传入明文密码或 [`Password`](/rust/docs/0.x/hashing#password-fields)（Laravel 会在存储前使用 [`hash::make`](/rust/docs/0.x/hashing) 对其进行哈希处理）。如果传入的值与列类型不匹配，编译器错误会列出可接受的类型。

<a id="fill-structs" name="fill-structs"></a>
### 填充结构体

当根据请求输入创建模型时，客户端可能会提交表单中从未渲染过的字段。允许任意字段填充模型会让攻击者能够发送 `is_admin=1` 并提升其权限。

填充结构体（fill struct）会显式列出允许请求写入的列。使用 `#[laravel::input(fills = Post)]` 对其进行标注以指定目标模型，并派生 `Deserialize`、[`Validate`](/rust/docs/0.x/validation) 和 `Fill`，然后在 `create!` 的末尾使用 `..input` 展开：

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::models::{Post, User};

#[laravel::input(fills = Post)]
#[validate(authenticated)]
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[validate(required)]
    pub body: String,
}

pub async fn store(
    Authenticated(user): Authenticated<User>,
    Valid(input): Valid<NewPost>,
) -> laravel::Result<Redirect> {
    let post = create!(Post { user: &user, ..input }).await?;

    Ok(redirect!(posts::show, &post))
}
```

由于填充结构体只会写入你在其上声明的字段，诸如 `user_id` 之类的列便无法被客户端篡改。请为每个表单定义一个专用的填充结构体，其中仅包含允许该表单修改的字段。放置在 `..input` 之前的显式字段会覆盖来自 `input` 的值，这与 Rust 的结构体更新语法一致。

有两个字段属性可用于自定义字段如何映射到模型：

- `#[fill(column = "nickname")]` 将表单字段映射到模型上不同名称的列。
- `#[fill(skip)]` 将该字段排除在模型写入之外，这非常适合像 `tag_ids` 这样需要单独处理的额外输入。

如果你需要在创建模型后继续使用 `input`（例如读取带有 `#[fill(skip)]` 的字段），请改用 `..&input` 对其进行借用。例如，以下处理器先创建一篇文章，然后通过 [`#[belongs_to_many]` 关联](/rust/docs/0.x/model-relationships#belongs-to-many)附加标签：

```rust
use crate::models::Tag;

#[laravel::input(fills = Post)]
#[validate(authenticated)]
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[fill(skip)]
    #[serde(default)]
    #[validate(max_items(10), each(exists(Tag::id)))]
    pub tag_ids: Vec<i64>,
}

pub async fn store(
    Authenticated(user): Authenticated<User>,
    Valid(input): Valid<NewPost>,
) -> laravel::Result<Redirect> {
    let post = create!(Post { user: &user, ..&input }).await?;

    post.tags().attach(&input.tag_ids).await?;

    Ok(redirect!(posts::show, &post))
}
```

`update!(post { ..&input })` 以及构造器的 `fill(&input)` 同样接受借用引用。

在构建仅提交已更改字段的部分更新接口时，请将可选表单字段包装在 `Sometimes<T>` 中。要了解更多信息，请参阅[仅更新请求发送的字段](#updating-only-the-fields-a-request-sends)。

要了解更多关于 `#[laravel::input]` 结构体、验证规则、授权和自定义错误消息的信息，请参阅[验证指南](/rust/docs/0.x/validation#validation-quickstart)。

<a id="fill-structs-outside-a-request" name="fill-structs-outside-a-request"></a>
#### 在请求之外使用填充结构体

当填充结构体并非来自 HTTP 请求时（例如控制台命令或后台任务所使用的领域结构体），可直接使用 `#[fills(Post)]` 派生 `Fill`；如果还希望使用 [`validate`](/rust/docs/0.x/validation#validating-outside-a-request) 检查其字段，则可以一并添加 `Validate`：

```rust
use laravel::model::{Fill, create};
use laravel::validation::Validate;

use crate::models::{Post, User};

#[derive(Validate, Fill)]
#[fills(Post)]
pub struct PublishPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[validate(required)]
    pub body: String,
}

pub async fn publish(author: &User, input: PublishPost) -> laravel::Result<Post> {
    input.validate().await?;

    create!(Post {
        user: author,
        ..input
    })
    .await
}
```

<a id="required-columns" name="required-columns"></a>
### 必填列

除非带有 `#[default]`、是自动生成的主键或受管时间戳，否则每个非空（non-nullable）列都是必填的。如果你在 `create!` 中省略了必填列，编译将会失败并列出缺失的字段：

```text
error[E0080]: evaluation panicked: can't create a `Post` without `user` (or `user_id`) and `title`
```

当必填列由填充结构体、[`creating` 钩子](#hooks)或诸如 `user.posts()` 之类的关联构造器动态提供时，Laravel 会将该检查推迟到运行时，并在缺失任何列时于执行插入前返回错误。你也可以像 [`first_or_create`](#finding-or-creating-models) 中展示的那样，通过在字段末尾添加 `..` 来显式选择退出编译时检查。

<a id="creating-related-models-together" name="creating-related-models-together"></a>
### 一并创建关联模型

在 `create!` 内部为关联字段传入结构体字面量时，系统会自动插入该关联记录。Laravel 会在插入主记录之前先插入 `#[belongs_to]` 父记录，然后再插入 `#[has_one]`、`#[has_many]`、`#[belongs_to_many]` 以及对应的[多态](/rust/docs/0.x/model-relationships#polymorphic-relationships)关联记录：

```rust
use laravel::model::create;

use crate::models::{Post, User};

let post = create!(Post {
    title: "Hello",
    user: User { name: "Abigail", email: "abigail@laravel.com", password: "secret" },
})
.await?;
```

若要一次性插入多个相同类型的模型，请向 `create!` 传入方括号列表，它会按顺序返回包含已创建模型的 `Vec`：

```rust
let posts = create!([
    Post { title: "One", user: &user },
    Post { title: "Two", user: &user },
])
.await?;
```

这两种形式都会将所有插入操作包裹在单个事务中，因此任何失败都会导致全部回滚。返回的模型已经在内存中填充（hydrate）了其新创建的关联关系，因此读取上面的 `post.user` 无需额外的查询，且与父模型一同创建的子模型也已在其 `#[belongs_to]` 或 `#[morph_to]` 字段中持有了该父模型。

<a id="building-a-create-in-steps" name="building-a-create-in-steps"></a>
### 分步构建创建操作

当要设置的列取决于运行时条件时，请使用 `Post::create()` 返回的构造器来代替 `create!`。它为每个列和关联关系都暴露了 setter 方法，并提供了 `.fill(input)` 作为 `..input` 的构造器等价写法。下面这个版本的 `store` 处理器会在作者的电子邮箱已验证时立即发布文章：

```rust
use laravel::prelude::*;

use crate::models::{Post, User};

pub async fn store(
    Authenticated(user): Authenticated<User>,
    Valid(input): Valid<NewPost>,
) -> laravel::Result<Redirect> {
    let mut create = Post::create().user(&user).fill(input);

    if user.email_verified_at.is_some() {
        create = create.published_at(laravel::now());
    }

    let post = create.await?;

    Ok(redirect!(posts::show, &post))
}
```
<a id="finding-or-creating-models" name="finding-or-creating-models"></a>
### 查找或创建模型

有时你可能希望检索符合条件的现有记录，如果不存在匹配记录则插入一条新记录（例如按邮箱查找用户）。此时可以将条件与 `create!` 表达式或填充结构体传递给 `first_or_create`：

```rust
use laravel::model::create;

use crate::models::User;

let user = User::first_or_create(
    User::email.eq(email),
    create!(User { name, password, .. }),
)
.await?;
```

插入新行时，Laravel 会自动从查询条件中复制所有通过 `&` 组合的 `eq` 值，因此无需在 `create!` 中重复指定 `email`（末尾的 `..` 表示由查询条件提供该字段）。`gt` 或 `|` 等非等值子句仅用于查询。

`update_or_create` 接受相同的参数，但如果匹配的记录已存在，则会使用提供的值更新该行，而不是原样返回：

```rust
let user = User::update_or_create(
    User::email.eq("taylor@laravel.com"),
    create!(User { name: "Taylor Otwell", password: "secret", .. }),
)
.await?;
```

当你需要知道记录是新建的还是原本就已存在时（例如仅在创建时发送欢迎邮件），可以在 await 之前链式调用 `.found_or_created()`。它会返回 `FoundOrCreated::Created(model)` 或 `FoundOrCreated::Found(model)`：

```rust
use laravel::mail;
use laravel::model::FoundOrCreated;

use crate::mail::Welcome;

let user = User::first_or_create(User::email.eq(email), create!(User { name, password, .. }))
    .found_or_created()
    .await?;

if let FoundOrCreated::Created(user) = &user {
    mail::to(user).queue(Welcome::new(user)?).await?;
}

let user = user.into_model();
```

如果另一个并发请求在查询和插入之间插入了该行，较晚插入的请求会解析为 `Found`，从而确保欢迎邮件只发送一次。

请为查询列（如 `email`）添加唯一索引，以确保并发请求不会插入重复行。有了唯一索引后，Laravel 会捕获失败插入引发的约束冲突，并自动获取最先插入的那一行。

<a id="inserting-many-rows" name="inserting-many-rows"></a>
### 批量插入多行

在导入大批量记录时，使用 `create!` 逐条插入速度较慢，而且通常也不需要返回每一个水合后的模型。此时可以将 `insert` 与 `row!` 宏（或[填充结构体](#fill-structs)列表）配合使用，在单条 SQL 语句中写入所有行并返回已插入的行数：

```rust
use laravel::model::row;

use crate::models::User;

let inserted = User::insert(row!([
    User { email: "taylor@laravel.com", name: "Taylor", password: "secret" },
    User { email: "abigail@laravel.com", name: "Abigail", password: "secret" },
]))
.await?;
```

如果要插入动态列表中的记录（例如从 CSV 解析出来的行），请改用单行的 `row!(User { .. })` 来映射每一项：

```rust
let rows = imports.into_iter().map(|item| {
    row!(User {
        email: item.email,
        name: item.name,
        password: item.password,
    })
});

let inserted = User::insert(rows).await?;
```

`insert` 仍会自动设置时间戳并对 `PasswordHash` 列进行哈希处理。`row!` 会在编译时校验必填列，而填充结构体则会在语句执行前进行校验。

<a id="upserts" name="upserts"></a>
当传入的部分行可能已经存在时，可以使用 `upsert` 在单条语句中插入新行并更新已有行。向其传入待写入的行、用于标识现有记录的唯一列，以及发生冲突时需要更新的列：

```rust
let rows = row!([
    User { email: "taylor@laravel.com", name: "Taylor Otwell", password: "secret" },
    User { email: "jess@laravel.com", name: "Jess", password: "secret" },
]);

let affected = User::upsert(rows, [User::email], [User::name]).await?;
```

由于类型化列携带自身的 Rust 类型，Rust 数组只能接收相同类型的列。当需要匹配或更新不同类型的列时（例如 `String` 和 `Option<Timestamp>`），请改用元组传递：

```rust
// Same column types (`i64` and `i64`): pass an array...
Post::upsert(posts, [Post::id], [Post::votes, Post::views]).await?;

// Mixed column types (`String` and `Option<Timestamp>`): pass a tuple...
User::upsert(users, [User::email], (User::name, User::email_verified_at)).await?;
```

当具有相同邮箱的用户已存在时，`upsert` 仅会更新 `name` 和 `updated_at`，其他所有列保持不变。PostgreSQL 和 SQLite 要求用于标识记录的列上存在唯一索引。MySQL 和 MariaDB 则会使用表上的所有主键或唯一索引来检测冲突，这与[查询构造器的 `upsert`](/rust/docs/0.x/queries#upserts) 一致。

由于 `insert` 和 `upsert` 写入行时不会水合模型，因此它们不会执行[钩子](#hooks)、派发[事件](#events)或创建嵌套关联模型（请改用传递已存在的父模型，如 `user: &user`）。

<a id="replicating-models" name="replicating-models"></a>
### 复制模型

当你想创建一条与现有模型共享大部分属性的新记录时（例如将收货地址复制为账单地址），可以在 `create!` 末尾展开 `..shipping.replicate()`，并仅覆盖存在差异的字段：

```rust
use laravel::model::create;

use crate::models::Address;

let shipping = create!(Address {
    kind: "shipping",
    line_1: "123 Example Street",
    city: "Victorville",
    state: "CA",
    postcode: "90001",
})
.await?;

let billing = create!(Address { kind: "billing", ..shipping.replicate() }).await?;
```

新行会获得全新的主键和时间戳，且 `..shipping.replicate()` 之前指定的任何字段都会覆盖复制过来的列。`shipping` 上已加载的关联不会被复制，因为订单等关联行仍然指向原始行；如有需要，请在新模型上[加载它们](/rust/docs/0.x/model-relationships#loading-into-models-you-already-have)。创建构造器也可以通过 `.fill(shipping.replicate())` 接收该副本。

若要从副本中排除特定列，使其回退为数据库默认值或 `NULL`，可以链式调用 `.except(...)` 并传入数组（针对单一类型的列）或元组（针对混合类型的列）。例如，下面这个处理器会复制一个航班，但不复制其最后飞行时间和飞行员：

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::models::Flight;

pub async fn duplicate(flight: Flight) -> laravel::Result<Redirect> {
    let copy = create!(Flight {
        ..flight.replicate().except((Flight::last_flown_at, Flight::last_pilot_id))
    })
    .await?;

    Ok(redirect!(flights::show, &copy))
}
```

<a id="updating-models" name="updating-models"></a>
## 更新模型

`update!` 会修改现有模型，并仅写入发生变更的列以及 `updated_at`。例如，下面这个处理器通过[路由模型绑定](#route-model-binding)解析文章，并根据已验证的表单更新该文章：

```rust
use laravel::model::update;
use laravel::prelude::*;

use crate::models::Post;

#[laravel::input(fills = Post)]
#[validate(anyone)]
pub struct EditPost {
    #[validate(required, max_length(255))]
    pub title: String,
}

pub async fn update(
    mut post: Post,
    Valid(input): Valid<EditPost>,
) -> laravel::Result<Redirect> {
    update!(post { published_at: laravel::now(), ..input }).await?;

    Ok(redirect!(posts::show, &post))
}
```

字段赋值遵循与 `create!` 相同的规则：传入 `None` 会清空 `Option` 列，而向 `#[belongs_to]` 字段传入关联模型（如 `user: &other`）会更新 `user_id`。await 之后，内存中的 `post` 会反映更新后的值。如果实际上没有任何字段值发生变化，Laravel 会完全跳过数据库查询、钩子和事件。

若要在单次查询中更新多条记录，请参阅[更新多行](#updating-many-rows)。

<a id="updating-only-the-fields-a-request-sends" name="updating-only-the-fields-a-request-sends"></a>
### 仅更新请求发送的字段

当请求中省略某个 `Option` 字段时，它会写入 `NULL`。这符合 HTML 表单的行为——HTML 表单会提交所有字段，并将空文本输入发送为 `null`。而 JSON `PATCH` 请求或仅发送已更改字段的 Inertia 表单会省略未修改的字段，因此使用 `Option` 字段会清空这些列。

为了区分被省略的字段和显式传入的 `null` 值，可以将这些字段声明为 `Sometimes<T>`。被省略的字段会解码为 `Sometimes::Missing` 并被 `..input` 跳过，从而保留其现有列值；而已提交的字段则会解码为 `Sometimes::Present`。对于 `Sometimes<Option<T>>` 字段，显式传入的 `null` 会解码为 `Present(None)` 并清空该列。例如，假设 `users` 表有一个可空的 `bio` 列：

```rust
use laravel::model::update;
use laravel::prelude::*;
use laravel::validation::Sometimes;

use crate::models::User;

#[laravel::input(fills = User)]
#[validate(authenticated)]
pub struct EditProfile {
    #[validate(required, max_length(255))]
    pub name: Sometimes<String>,
    #[validate(max_length(1000))]
    pub bio: Sometimes<Option<String>>,
}

pub async fn update(
    Authenticated(mut user): Authenticated<User>,
    Valid(input): Valid<EditProfile>,
) -> laravel::Result<Redirect> {
    update!(user { ..input }).await?;

    Ok(Redirect::back())
}
```

使用该表单时，发送 `{"name": "Taylor"}` 会更新 `name` 而不改动 `bio`，而发送 `{"bio": null}` 则会清空 `bio` 而不改动 `name`。

数据验证会跳过请求中省略的任意 `Sometimes` 字段，因此 `name` 上的 `required` 规则表示该字段存在时值不能为空。要了解更多关于验证规则以及 `present()` 等辅助方法的内容，请参阅[请求可省略的字段](/rust/docs/0.x/validation#fields-a-request-may-leave-out)。

`create!` 同样会跳过缺失的 `Sometimes` 字段，以便其对应的列使用数据库默认值。对于创建表单必须始终提供的字段，请不要使用 `Sometimes`。

<a id="incrementing-a-column" name="incrementing-a-column"></a>
### 递增列值

文章浏览量等计数器经常会被并发请求更新。在 `update!` 中使用 `+=` 或 `-=` 会发出原子性的数据库更新（例如 `views = views + 1`），从而使并发递增永远不会互相覆盖，并在之后更新内存中的模型：

```rust
update!(post { views += 1 }).await?;
update!(post { votes -= 1 }).await?;
```

`+=` 和 `-=` 适用于整数、浮点数以及 `Decimal` 列。你也可以直接调用 `post.increment(Post::views, 1)` 或 `post.decrement(Post::votes, 1)`。

<a id="building-an-update-in-steps" name="building-an-update-in-steps"></a>
### 分步构建更新

正如 `Post::create()` 可以动态构建插入操作一样，`post.update()` 会返回一个构造器，为每一列暴露 setter 方法，同时提供 `fill`、`increment` 和 `decrement`。例如，以下代码会根据表单更新文章，并在保存为草稿时清空 `published_at`：

```rust
use laravel::time::Timestamp;

let mut update = post.update().fill(&input);

if input.draft {
    update = update.published_at(None::<Timestamp>);
}

update.await?;
```

由于 `Option` 列的 setter 接受多种可选类型，请为 `None` 标注其内部类型（例如 `None::<Timestamp>`）。

<a id="updating-many-rows" name="updating-many-rows"></a>
### 更新多行

当你需要对符合查询条件的每条记录应用相同的更改时（例如发布某位用户的所有草稿），可以将查询而非单个模型传递给 `update!`，从而在不将行加载到内存的情况下执行一条批量 `UPDATE` 语句：

```rust
use laravel::model::update;
use laravel::prelude::*;

use crate::models::{Post, User};

pub async fn publish_drafts(
    Authenticated(user): Authenticated<User>,
) -> laravel::Result<Redirect> {
    update!(user.posts().filter(Post::published_at.is_null()) {
        published_at: laravel::now(),
    })
    .await?;

    Ok(Redirect::back())
}
```

`update!` 会返回受影响的行数。字段的用法与单模型更新相同，因此拼写错误的列名和不匹配的类型会在编译时失败，并且 `views += 1`、`..input` 和 `user: &editor` 也都能正常工作。除非你显式设置了 `updated_at`，否则 Laravel 还会自动更新它：

```rust
update!(Post::query().filter(Post::user_id.eq(old_author.id)) {
    user: &new_author,
})
.await?;

update!(Post::query().filter(!Post::published_at.is_null()) {
    views += 1,
})
.await?;
```

由于批量查询更新从不实例化模型，它们不会执行[钩子](#hooks)或派发[事件](#events)。当监听器必须为每条变更的记录接收事件时，请加载这些模型并逐个更新。

你还可以将关联查询（包括 `#[belongs_to_many]` 关联）传递给 `update!`，或者使用 `update()`、`increment` 和 `decrement` 动态构建批量更新：

```rust
update!(post.tags() { featured: true }).await?;

Post::query()
    .filter(Post::published_at.is_null())
    .update()
    .published_at(laravel::now())
    .await?;

Post::query()
    .filter(!Post::published_at.is_null())
    .increment(Post::views, 1)
    .await?;
```

对于类型化 setter 无法表达的写入操作（例如更新单个 JSON 路径，或在 SQL 中根据另一列计算列值），可以结合 `db::values!` 调用 `update_values`。查询的过滤条件、表、连接以及 `updated_at` 时间戳依然生效，但列名和值类型不会在编译时进行检查：

```rust
use laravel::db::{col, values};

Post::query()
    .filter(Post::votes.gt(100))
    .update_values(values! { "options->theme": "dark", score: col("votes") * 2 })
    .await?;
```

模型本身也提供了 `update_values`，它会更新该行并像 [`refresh`](#reloading-from-the-database) 一样重新加载模型，使其反映数据库写入后的列值：

```rust
post.update_values(values! { "options->theme": "dark" }).await?;
```

<a id="reloading-from-the-database" name="reloading-from-the-database"></a>
### 从数据库重新加载

如果在你加载某条记录之后，其他请求、监听器或批量查询更新了该记录，可以使用 `fresh` 从数据库重新获取一个全新的 `Option<Post>`（若该行已被删除则返回 `None`），或者使用 `refresh` 原地重新加载现有模型及其任何[已加载的关联](/rust/docs/0.x/model-relationships#eager-loading)：

```rust
let latest: Option<Post> = post.fresh().await?;

post.refresh().await?;
```
<a id="deleting-models" name="deleting-models"></a>
## 删除模型

在模型上调用 `delete` 可以从数据库中移除其对应行。由于 `delete` 会按值消费该模型，Rust 会防止你在之后意外使用已删除的模型：

```rust
post.delete().await?;
```

如果你已经知道要删除记录的主键（例如在批量操作中选中的 ID），可以将它们传给 `destroy`。它会在删除前加载每个模型，以确保[钩子](#hooks)和[事件](#events)仍会运行，并返回已删除的记录数：

```rust
let deleted = Post::destroy([1, 2, 3]).await?;
```

若要在不加载模型的情况下直接在 SQL 中删除匹配的行，可以在查询上调用 `delete`。它会返回已删除的行数，并且与[批量更新](#updating-many-rows)一样，会跳过钩子和事件：

```rust
let deleted = Post::query()
    .filter(Post::votes.eq(0))
    .delete()
    .await?;
```

注意，在 `#[belongs_to_many]` 关联上调用 `post.tags().delete()` 会删除 `Tag` 行本身；如果只想取消标签与文章的关联，请改为调用 [`detach`](/rust/docs/0.x/model-relationships#attaching-and-syncing-join-rows)。

模型查询删除同样支持 `order_by` 和 `limit`，便于按限定批次清理旧数据行。例如，此查询会删除最旧的 1,000 篇文章：

```rust
let deleted = Post::query().oldest(Post::created_at).limit(1000).delete().await?;
```

[批量更新](#updating-many-rows)同样支持 `order_by` 和 `limit`。例如，此查询会发布最旧的 10 篇草稿：

```rust
let drafts = Post::query()
    .filter(Post::published_at.is_null())
    .oldest(Post::created_at)
    .limit(10);

update!(drafts { published_at: laravel::now() }).await?;
```

<a id="serializing-models" name="serializing-models"></a>
## 序列化模型

由于 `#[model]` 会自动派生 `Serialize`，你可以直接从 JSON 端点返回模型（`Json(post)`），或将它们传递给 Inertia 页面（`props! { post }`）和视图（`data! { post }`）。默认情况下，结构体上的每一列都会包含在序列化输出中。

若要在序列化响应中隐藏某列（例如内部备注或账单标识符），请使用 `#[serde(skip)]` 对其进行注解（如果该模型同时派生了 `Deserialize`，则使用 `#[serde(skip_serializing)]`）：

```rust
use laravel::auth::RememberToken;
use laravel::crypt::Encrypted;
use laravel::hash::PasswordHash;
use laravel::model::model;

#[model]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    #[serde(skip)]
    pub password: PasswordHash,
    #[serde(skip)]
    pub remember_token: Option<RememberToken>,
    #[serde(skip)]
    pub api_secret: Option<Encrypted<String>>,
    #[serde(skip)]
    pub internal_notes: Option<String>,
}
```

敏感包装类型（`PasswordHash`、`RememberToken` 和 `Encrypted<T>`）有意不实现 `Serialize`，除非标记为 `#[serde(skip)]`，否则 `#[model]` 会在编译期拒绝它们，从而防止机密信息意外泄露到前端。

以下几类字段无需任何属性即可自动跳过：

- **未加载的关联：** 除非使用 `with` 预加载，否则 `BelongsTo`、`HasOne`、`HasMany` 以及其他关联字段都会从 JSON 中省略（而诸如 `posts_count` 等关联聚合字段仅在使用 `with_count` 请求时才会出现）。
- **框架元数据：** 由 `#[model]` 添加的内部字段（例如加载该记录时所用的数据库连接）始终会被跳过。

标准的 Serde 属性同样适用于模型：你可以在列上使用 `#[serde(rename = "...")]`，在结构体上使用 `#[serde(rename_all = "camelCase")]`（这会重命名列、已加载的关联以及关联聚合字段），或使用 `#[serde(skip_serializing_if = "Option::is_none")]` 来省略 `None` 值。仅当你需要将模型从 JSON 反序列化回来时（例如将其存入[缓存](/rust/docs/0.x/cache)时），才应在模型上派生 `Deserialize`。

当某个端点需要与模型不同的 JSON 结构时（例如仅向管理员公开额外字段，或包含计算属性），可以定义一个专门的、派生了 `Serialize` 的响应结构体，并通过 `Json` 返回：

```rust
use laravel::prelude::*;
use serde::Serialize;

use crate::models::User;

#[derive(Serialize)]
pub struct PublicProfile {
    pub id: i64,
    pub name: String,
}

impl From<User> for PublicProfile {
    fn from(user: User) -> Self {
        Self {
            id: user.id,
            name: user.name,
        }
    }
}

pub async fn show(user: User) -> Json<PublicProfile> {
    Json(user.into())
}
```

<a id="hooks" name="hooks"></a>
## 钩子

某些不变量应当应用于模型的每一次写入操作，无论写入源自何处，例如保持文章的 slug 与标题同步，或阻止编辑已锁定的文章。模型钩子会在模型写入执行之前运行，可以修改待写入的值，或返回错误以中止该操作。使用 `#[model(hooks)]` 注解模型并实现 `Hooks`。每个方法都有默认的空操作实现，因此只需实现你需要的钩子即可：

```rust
use laravel::model::{Changes, Draft, Hooks, model};
use laravel::str::Str;

#[model(hooks)]
pub struct Article {
    pub id: i64,
    pub title: String,
    pub slug: String,
    pub locked: bool,
}

impl Hooks for Article {
    async fn creating(article: &mut Draft<Self>) -> laravel::Result<()> {
        if let Some(slug) = article.get(Article::title).map(|title| title.slug()) {
            article.set(Article::slug, slug);
        }

        Ok(())
    }

    async fn updating(&mut self, changes: &Changes<Self>) -> laravel::Result<()> {
        if changes.has(Article::title) {
            laravel::abort_if(self.locked, 409)?;

            self.slug = self.title.slug();
        }

        Ok(())
    }

    async fn deleting(&self) -> laravel::Result<()> {
        laravel::abort_if(self.locked, 409)
    }
}
```

| 钩子 | 接收参数 | 运行时机 |
| --- | --- | --- |
| `creating` | 包含即将插入列的 `Draft` | 插入之前 |
| `updating` | 带有变更的模型以及 `Changes` | 更新之前。更新操作也会将该钩子对模型所做的修改一并写入 |
| `deleting` | 模型实例 | 删除之前 |

由于在插入之前尚不存在模型实例，`creating` 接收的是 `Draft` 而不是 `&mut Self`。调用 `draft.get(column)` 可检查待插入的列值（返回 `Option`），调用 `draft.set(column, value)` 可修改该值。同时实现 `creating` 和 `updating`，即可在插入记录以及标题发生变更时始终保持 `slug` 同步。

<a id="events" name="events"></a>
## 事件

在每次单模型写入操作之后，Laravel 会派发来自 `laravel::model` 的 `Created<M>`、`Updated<M>` 或 `Deleted<M>` [事件](/rust/docs/0.x/events)。你可以注册监听器来响应模型写入，而无需将副作用耦合到处理器中，例如每当有新用户注册时发送欢迎邮件：

```rust
// src/listeners/send_welcome_email.rs
use laravel::event::{Event, listener};
use laravel::model::Created;

use crate::models::User;

#[listener]
async fn send_welcome_email(event: Event<Created<User>>) -> laravel::Result<()> {
    let user = &event.model;

    // Send the welcome email to user.email...

    Ok(())
}
```

每个模型事件都会通过 `event.model` 暴露受影响的记录。在[事务](/rust/docs/0.x/database#transactions)内部，模型事件监听器会等待事务提交后才运行，并在事务回滚时跳过，从而防止在注册失败时发送邮件。如果你希望改为在事务内部同步运行监听器，使其自身的数据库写入也能随事务一起回滚，请使用 [`#[listener(at_dispatch)]`](/rust/docs/0.x/events#running-listeners-in-the-transaction) 对其进行注解。

`Updated` 事件还包含 `event.changes`，详细说明了更新期间哪些列发生了变更：

```rust
use laravel::event::{Event, listener};
use laravel::model::Updated;

#[listener]
async fn verify_new_email(event: Event<Updated<User>>) -> laravel::Result<()> {
    if event.changes.has(User::email) {
        let previous: &str = event.changes.old(User::email);

        // Notify the previous address about the change...
    }

    Ok(())
}
```

使用 `changes.new(column)` 可以检查更新后的值，或者遍历 `changes` 以获取每个发生变更的列名及其旧值和新值（适用于编写审计日志）。

若要在队列工作进程上异步处理事件，请将监听器标记为 [`#[listener(queued)]`](/rust/docs/0.x/events#queued-listeners)。Laravel 仅会序列化模型的主键，并在任务运行时重新加载该记录。在队列监听器中，`changes` 仅跟踪发生变更的列名而不包含其值，因此请使用 `changes.has(column)` 或 `changes.columns()` 进行检查。队列监听器无法订阅 `Deleted`，因为该记录已不存在于数据库中。[队列任务](/rust/docs/0.x/queues#models-in-jobs)也使用相同的基于主键的查找方式来序列化和重新加载模型。

<a id="muting-events" name="muting-events"></a>
### 静默事件

若要在不派发模型事件的情况下执行写入（例如在不应发送邮件的数据填充器中），可以在创建或更新操作上链式调用 `quietly()`，或调用 `delete_quietly()`：

```rust
create!(Post { title: "Hello", user: &user }).quietly().await?;
update!(post { views += 1 }).quietly().await?;
post.delete_quietly().await?;
```

若要在多个操作中静默模型事件，可以将异步代码块包裹在 `model::without_events` 中。模型钩子在该代码块内仍会执行，因此 slug 等派生字段依然会被填充：

```rust
use laravel::model::{self, create};

model::without_events(async {
    create!(User { name: "Taylor", email: "taylor@laravel.com", password: "secret" }).await?;
    create!(User { name: "Abigail", email: "abigail@laravel.com", password: "secret" }).await?;

    Ok::<_, laravel::Error>(())
})
.await?;
```

<a id="which-writes-run-hooks-and-events" name="which-writes-run-hooks-and-events"></a>
### 哪些写入操作会运行钩子和事件

钩子和事件仅针对作用于模型实例的写入操作运行。批量查询写入、`insert` 和 `upsert` 会直接在 SQL 中修改行而不实例化模型，因此会同时跳过两者：

| 写入操作 | 钩子 | 事件 |
| --- | --- | --- |
| `create!`、`create`、列表、关联模型以及通过关联进行的创建 | 每行触发 `creating` | 每行触发 `Created` |
| `first_or_create` 和 `update_or_create` | 插入时触发 `creating`，更新时触发 `updating` | 插入时触发 `Created`，更新时触发 `Updated` |
| `update!`、`update`、`increment` 和 `decrement` | `updating` | `Updated` |
| `delete` 和 `destroy` | `deleting` | 每个模型触发 `Deleted` |
| `insert`、`upsert`、`update_values` 以及查询上的 `update!`、`update` 和 `delete` | 无 | 无 |

<a id="testing" name="testing"></a>
## 测试

在测试中，你可以使用[工厂](/rust/docs/0.x/factories)填充记录、测试你的路由，并使用[数据库断言](/rust/docs/0.x/testing#database-assertions)验证数据库状态。启用 [`refresh_database`](/rust/docs/0.x/testing#refreshing-the-database)，使每个测试都在干净的已迁移数据库结构上运行：

```rust
// tests/posts.rs
use laravel::testing::prelude::*;

use app::models::{Post, User};

#[laravel::test]
async fn users_can_delete_their_posts(app: Application) -> laravel::Result<()> {
    let user = User::factory().create().await?;
    let post = Post::factory().for_(Post::user, &user).create().await?;

    app.delete(&format!("/posts/{}", post.id)).acting_as(&user).await.assert_redirect();

    app.assert_model_missing(&post).await;

    Ok(())
}
```

由于自增序列会在不同测试之间持续递增，请根据你所创建模型返回的主键进行断言，而不是硬编码诸如 `1` 之类的 ID。

要了解更多关于数据库断言、刷新和填充测试数据库以及测试模型事件的内容，请参阅[测试指南的数据库测试章节](/rust/docs/0.x/testing#testing-the-database)。
