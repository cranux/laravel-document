# 数据库

- [简介](#introduction)
- [配置](#configuration)
    - [驱动](#drivers)
    - [SQLite](#sqlite)
    - [定义更多连接](#defining-more-connections)
    - [时间精度](#time-precision)
    - [驱动选项](#typed-options-and-session-policy)
- [运行查询](#raw-queries)
    - [运行 select 查询](#running-a-select-query)
    - [运行 insert、update 和 delete 语句](#running-insert-update-and-delete-statements)
    - [绑定参数值](#captured-bindings)
    - [将行映射到结构体](#mapping-rows-to-structs)
    - [返回插入的 ID 和行](#typed-and-bulk-returning-writes)
    - [JSON 列](#json-collections-and-identifiers)
    - [枚举、UUID 和 IP 地址](#enums-and-ip-addresses)
    - [日期和时间戳](#dates-and-timestamps)
    - [小数](#decimals)
    - [流式读取结果](#scalars-streaming-and-multiple-results)
    - [错误处理](#metadata-errors-and-escaping)
- [事务](#transactions)
    - [处理死锁](#retrying-concurrency-failures)
    - [提交后执行的工作](#after-commit-work-from-business-logic)
    - [手动管理事务](#managing-a-transaction-yourself)
- [使用多个连接](#driver-neutral-connections)
    - [限定作用域的默认连接](#scoped-default-connections)
    - [在运行时添加连接](#laziness-and-dynamic-connections)
- [读写连接](#read-and-write-connections)
    - [防止跨请求读取到过期数据](#preventing-stale-database-reads)
- [监听查询](#query-diagnostics)
- [原生 SQLx 访问](#native-sqlx-access)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

几乎所有现代 Web 应用都需要与数据库交互。Laravel 基于 [SQLx](https://github.com/launchbadge/sqlx) 构建，为 PostgreSQL、MySQL、MariaDB 和 SQLite 提供官方原生支持，无论你是通过 `db::query!` 编写原生 SQL，还是使用流畅的[查询构造器](/rust/docs/0.x/queries)或[模型](/rust/docs/0.x/models)进行操作，都能获得一致的体验。

应用中的大多数查询都会通过模型和查询构造器来完成。本指南将介绍如何配置数据库连接、使用事务和只读副本，以及在直接用 SQL 表达最清晰时编写原生 SQL。如需创建和修改数据表，请参阅[数据库迁移](/rust/docs/0.x/migrations)。

<a id="configuration" name="configuration"></a>
## 配置

数据库设置位于 `src/config/database.rs` 中。新建的应用默认只定义一个 `postgres` 连接。你可以通过 `DB_CONNECTION` 配置默认连接名称，并通过 `DATABASE_URL` 配置其连接字符串：

```ini
DB_CONNECTION=postgres
DATABASE_URL=postgres://postgres@127.0.0.1/laravel
```

Laravel 会根据 URL 协议前缀自动选择驱动：`postgres://`、`mysql://`、`mariadb://` 或 `sqlite:`。尽管 MySQL 和 MariaDB 共用同一套传输协议，但它们的 SQL 语法在某些方面存在差异，因此连接 MariaDB 服务器时请使用 `mariadb://`，以便查询构造器生成兼容 MariaDB 的 SQL。

<a id="drivers" name="drivers"></a>
### 驱动

每个数据库驱动都通过 `laravel-rust` 的 Cargo feature 启用，从而确保应用只编译实际使用的驱动。新建的应用在 `Cargo.toml` 中默认启用了 `database-postgres`。如需切换驱动或添加其他数据库引擎，请更新 `Cargo.toml` 中的 feature 列表：

```toml
[dependencies]
laravel-rust = { version = "0.1", features = ["database-postgres", "database-sqlite"] }
```

| Feature | 数据库 |
| --- | --- |
| `database-postgres` | PostgreSQL |
| `database-mysql` | MySQL 和 MariaDB |
| `database-sqlite` | SQLite |

如果未启用任何驱动 feature，`laravel::db` 模块将不存在，基于数据库的会话、缓存和队列驱动也无法运行。

<a id="sqlite" name="sqlite"></a>
### SQLite

SQLite 将整个数据库保存在单个文件中，无需运行独立的服务端，非常适合本地开发和小型应用。要改用 SQLite 而非 PostgreSQL，请在 `Cargo.toml` 中将 `database-postgres` 替换为 `database-sqlite`，然后配置 `.env` 文件：

```ini
DB_CONNECTION=sqlite
DATABASE_URL=sqlite://storage/app/database.sqlite?mode=rwc
```

该路径相对于应用的根目录。只要父目录已存在，`mode=rwc` 会在首次使用时自动创建该文件。

你还可以在 URL 中设置 SQLite 的 [`journal_mode`](https://www.sqlite.org/pragma.html#pragma_journal_mode)、[`synchronous`](https://www.sqlite.org/pragma.html#pragma_synchronous) 以及 `busy_timeout`（单位为毫秒）。未指定的选项将保留其默认值。例如，`wal` 日志模式允许在另一个连接执行写入时继续进行读取操作：

```ini
DATABASE_URL=sqlite://storage/app/database.sqlite?mode=rwc&journal_mode=wal&synchronous=normal
```

<a id="defining-more-connections" name="defining-more-connections"></a>
### 定义更多连接

当你的应用需要与多个数据库（例如独立的报表数据库）交互时，可以在 `src/config/database.rs` 中注册额外的命名连接。请从 `Database::from_env(env)` 开始构建配置，以便默认连接继续从环境变量读取 `DB_CONNECTION`、`DATABASE_URL`、`DB_MAX_CONNECTIONS`、`DB_TIME_PRECISION` 以及[读写连接](#read-and-write-connections)相关变量：

```rust
use laravel::config::database::{ConnectionConfig, Database};
use laravel::config::{self, Env};

#[config::section]
fn database(env: &Env) -> Database {
    let mut database = Database::from_env(env);

    database.add_connection(
        "reporting",
        ConnectionConfig::new(env.get("REPORTING_DATABASE_URL").unwrap_or_default())
            .max_connections(20),
    );

    database
}
```

默认情况下，每个连接都会维护一个最多包含 10 个打开连接的连接池。在高并发场景下，你可以通过 `DB_MAX_CONNECTIONS` 提高默认连接的连接池大小，同时确保所有应用实例的连接总数低于数据库服务器的连接上限：

```ini
DB_MAX_CONNECTIONS=20
```

对于额外连接，可以像上面 `reporting` 示例那样在 `ConnectionConfig` 上链式调用 `max_connections`。查询在从连接池获取连接时最多等待 30 秒，超时后将返回错误。如需调整连接池超时设置，可以在 `ConnectionConfig` 上调用 `acquire_timeout`、`idle_timeout` 或 `max_lifetime`，例如 `.acquire_timeout(5.seconds())`。

Laravel 会在首次执行查询时按需惰性打开连接池，因此除非你自己的启动钩子发起了查询，否则不可达的数据库不会阻止应用启动。

要在指定名称的连接上运行查询，请参阅[使用多个连接](#driver-neutral-connections)。

<a id="time-precision" name="time-precision"></a>
### 时间精度

默认情况下，每个数据库连接都会以微秒精度（小数秒保留 6 位）存储时间戳、日期时间和时间值，这与 PostgreSQL 和 MySQL 支持的最大精度相匹配。在将时间值发送到数据库之前，Laravel 会将其截断至当前连接的精度，而不是交由数据库进行四舍五入；同时，[表结构构造器](/rust/docs/0.x/schema#column-types)中的时间列默认也使用相同的精度。这样一来，在 `laravel::now()` 时刻写入的数据行绝不会被向前舍入到未来的时间点，因此查询截至 `laravel::now()` 的记录时总能将其查出。

如果你希望只存储整秒，或使用 `0` 到 `6` 之间的任意其他精度，可以在 `.env` 文件中设置 `DB_TIME_PRECISION`：

```ini
DB_TIME_PRECISION=0
```

对于额外连接，请在 `src/config/database.rs` 的 `ConnectionConfig` 上链式调用 `time_precision`：

```rust
database.add_connection(
    "legacy",
    ConnectionConfig::new("mysql://app@10.0.0.5/legacy").time_precision(0),
);
```

在数据库迁移中使用 `.precision(n)` 自定义列精度时，请确保该精度不低于对应连接的精度。如果列的精度低于连接精度，数据库会对传入的值进行四舍五入而非截断；而精度更高的列依然只会接收到已截断至连接精度的值。

> [!NOTE]
> 如果在已经执行过数据库迁移的应用中更改了 `DB_TIME_PRECISION`，请编写一个新的数据库迁移，使用 `.precision(n).change()` 来更新现有的时间列。

<a id="typed-options-and-session-policy" name="typed-options-and-session-policy"></a>
### 驱动选项

对于 TLS、Unix 套接字或其他不适合放在 URL 中的设置，你可以在 `src/config/database.rs` 中根据对应驱动的 SQLx 选项来构建连接。每当连接池打开一个新连接时，`initialize` 都会执行指定的 SQL：

```rust
use laravel::config::database::{ConnectionConfig, Database};
use laravel::config::{self, Env};
use laravel::db::sqlx::postgres::{PgConnectOptions, PgSslMode};

#[config::section]
fn database(env: &Env) -> Database {
    let mut database = Database::from_env(env);

    let postgres = ConnectionConfig::postgres(
        PgConnectOptions::new()
            .host("db.internal")
            .username("app")
            .database("app")
            .ssl_mode(PgSslMode::Require),
    )
    .initialize("SET search_path TO app, public");

    database.add_connection("postgres", postgres);

    database
}
```

`ConnectionConfig::mysql`、`ConnectionConfig::mariadb` 和 `ConnectionConfig::sqlite` 均接受相同的构造器选项。如果使用驱动选项替换默认连接，且需要自定义连接池大小或时间精度，可直接在该 `ConnectionConfig` 上链式调用 `max_connections` 或 `time_precision`。

<a id="raw-queries" name="raw-queries"></a>
## 运行查询

配置好连接后，你可以使用 `db::query!` 宏来运行查询。像往常一样编写 SQL，并将需要传入的 Rust 变量用花括号包裹起来。该宏会将每个变量绑定为查询参数，因此变量绝不会引发 SQL 注入。下面这个处理器根据 URL 中的 ID 查找用户，并在用户不存在时返回 `404` 响应：

```rust
use laravel::db;
use laravel::prelude::*;

pub async fn show(Params(id): Params<i64>) -> laravel::Result<String> {
    let user = db::query!("SELECT id, name FROM users WHERE id = {id}")
        .select_one()
        .await?
        .or_abort(404)?;

    let name: String = user.try_get("name")?;

    Ok(name)
}
```

该宏会在默认连接上运行查询。它在编译时不会对照你的数据库表结构检查 SQL，因此列名拼写错误会在查询运行时报错，而不是在编译期报错。

<a id="running-a-select-query" name="running-a-select-query"></a>
### 运行 select 查询

`select` 会返回所有匹配的行，而 `select_one` 会返回第一行（如果存在）。你可以使用 `try_get` 按列名或从零开始的列索引读取行中的列值：

```rust
use laravel::db;

let active = true;

let users = db::query!("SELECT id, name FROM users WHERE active = {active}")
    .select()
    .await?;

for user in users {
    let name: String = user.try_get("name")?;
}
```

大多数情况下，你会希望直接将行映射为结构体，具体做法请参阅[将行映射到结构体](#mapping-rows-to-structs)。当查询只返回单个值（例如计数）时，`scalar` 会直接返回该值；如果没有匹配的行，则返回 `None`：

```rust
let count = db::query!("SELECT COUNT(*) FROM users").scalar::<i64>().await?.unwrap_or(0);
```

当调用返回多个结果集的存储过程时，请使用 `select_result_sets` 按顺序收集每个结果集，并读取其中的 `rows`：

```rust
let account_id = 42;

let sets = db::query!("CALL account_summary({account_id})")
    .select_result_sets()
    .await?;

for row in &sets[0].rows {
    let balance: i64 = row.try_get("balance")?;
}

for row in &sets[1].rows {
    let invoice_id: i64 = row.try_get("id")?;
}
```

<a id="running-insert-update-and-delete-statements" name="running-insert-update-and-delete-statements"></a>
### 运行 insert、update 和 delete 语句

使用 `insert`、`update` 和 `delete` 方法对数据库执行写入语句。`update` 和 `delete` 都会返回受查询影响的行数：

```rust
use laravel::db;

let (name, email) = ("Taylor", "taylor@example.com");

db::query!("INSERT INTO users (name, email) VALUES ({name}, {email})")
    .insert()
    .await?;

let updated = db::query!("UPDATE users SET votes = 100 WHERE name = {name}")
    .update()
    .await?;

let deleted = db::query!("DELETE FROM users WHERE votes < 10").delete().await?;
```

如需获取新插入行的 ID，请参阅[返回插入的 ID 和行](#typed-and-bulk-returning-writes)。对于不返回任何内容的语句（例如 `DROP TABLE`），请使用 `statement`：

```rust
db::query!("DROP TABLE users").statement().await?;
```

要运行由分号分隔的多条语句，请使用 `unprepared`。由于它会直接按原样发送 SQL 而不会进行预处理，因此无法绑定参数值；如果查询中包含任何捕获的变量，将会返回错误：

```rust
db::query!(
    "CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, message TEXT);
     CREATE INDEX audit_logs_message_index ON audit_logs (message);"
)
.unprepared()
.await?;
```

<a id="captured-bindings" name="captured-bindings"></a>
### 绑定参数值

捕获表达式可以是一个变量名或字段，例如 `{email}`、`{user.id}` 或 `{form.address.city}`。该宏会借用每一个变量，因此你之后仍可继续使用它们。它只接受变量名和字段访问，因此对于方法调用等其他表达式，请先将结果计算并存入变量中。

要匹配列表，可以使用 `{...name}` 展开一个 `Vec`、数组或切片。它会为列表中的每一项绑定一个参数：

```rust
use laravel::db;

let roles = vec!["admin", "editor"];

let users = db::query!("SELECT * FROM users WHERE role IN ({...roles})")
    .select()
    .await?;
```

空列表会直接返回错误而不会执行查询，因此当列表来自外部输入时，请先检查其是否为空。请将捕获表达式放在 SQL 引号和注释之外；如果需要字面意义上的花括号，请写作 `{{` 或 `}}`。
<a id="bulk-row-expansion" name="bulk-row-expansion"></a>
#### 插入多行

要在一条语句中插入一个集合，可以使用 `{...users(name, email)}` 对其进行展开。该展开会为每个元素生成一对括号包裹的行，并绑定你列出的字段：

```rust
use laravel::db;

struct NewUser {
    name: String,
    email: String,
}

let users = vec![
    NewUser { name: "Taylor".into(), email: "taylor@example.com".into() },
    NewUser { name: "Jess".into(), email: "jess@example.com".into() },
];

let inserted = db::query!("INSERT INTO users (name, email) VALUES {...users(name, email)}")
    .insert()
    .await?;

let count = inserted.rows_affected();
```

将展开表达式直接放在 `VALUES` 之后，不要在其外侧添加括号。每个字段都会作为一个参数，PostgreSQL 和 MySQL 在单次查询中最多允许 65,535 个参数，而 SQLite 允许 32,766 个。对于更大的集合，请分批插入。

<a id="mapping-rows-to-structs" name="mapping-rows-to-structs"></a>
### 将行映射到结构体

要将行映射到你自己的结构体中，请派生 `db::FromRow` 并调用 `select_as` 或 `select_one_as`。字段会按名称映射到列，而 `#[db(rename = "...")]` 可以将字段映射到其他名称的列：

```rust
use laravel::db;

#[derive(Debug, db::FromRow)]
struct Subscriber {
    id: i64,
    #[db(rename = "email_address")]
    email: String,
    nickname: Option<String>,
}

let id = 42;

let subscriber: Option<Subscriber> =
    db::query!("SELECT id, email_address, nickname FROM subscribers WHERE id = {id}")
        .select_one_as()
        .await?;

let subscribers = db::query!("SELECT id, email_address, nickname FROM subscribers")
    .select_as::<Subscriber>()
    .await?;
```

映射过程会忽略多余的列。如果缺少某列，或者非 `Option` 类型的字段遇到了 NULL 值，则会返回错误。要从每一行中读取单个列，可以将每一行映射为该列的类型：

```rust
let ids = db::query!("SELECT id FROM users WHERE active").select_as::<i64>().await?;
```

`#[db(json)]` 会将 JSON 列解码为任何实现了 `Deserialize` 的字段。对于 `Option` 字段，SQL NULL 和 JSON `null` 都会被读取为 `None`：

```rust
#[derive(db::FromRow)]
struct User {
    id: i64,
    #[db(json)]
    roles: Vec<String>,
    #[db(json)]
    preferences: Option<serde_json::Value>,
}
```

要将列映射到单字段包装结构体，请派生由 [Prelude](/rust/docs/0.x/prelude) 导入的 `Newtype`。之后该结构体将按其包装的值进行绑定和解码，因此既可以用作 `FromRow` 字段，也可以用作[模型](/rust/docs/0.x/models)列：

```rust
use laravel::db;
use laravel::prelude::*;

#[derive(Debug, Newtype)]
struct Email(String);

#[derive(Debug, db::FromRow)]
struct Subscriber {
    id: i64,
    email: Email,
}
```

对于自定义转换（例如将文本列中的 IANA 时区名称解析为 `TimeZone`），请实现 `db::Decode`。`index` 是该列在行中从零开始的索引位置，你可以将其传给 `row.try_get` 以读取底层的数据库值：

```rust
use laravel::db::{AnyRow, Decode};
use laravel::time::tz::TimeZone;

struct UserTimeZone(TimeZone);

impl Decode for UserTimeZone {
    fn decode(row: &AnyRow, index: usize) -> laravel::Result<Self> {
        let name: String = row.try_get(index)?;

        Ok(Self(TimeZone::get(&name)?))
    }
}
```

<a id="typed-and-bulk-returning-writes" name="typed-and-bulk-returning-writes"></a>
### 返回插入的 ID 与行

要获取新插入行的 ID，请调用 `insert_returning_id`。在 PostgreSQL 和 SQLite 上需要包含 `RETURNING id` 子句；在 MySQL 和 MariaDB 上则省略该子句，Laravel 会自动读取自增 ID：

```rust
use laravel::db;

let name = "Taylor";

let id: Option<i64> = db::query!("INSERT INTO users (name) VALUES ({name}) RETURNING id")
    .insert_returning_id()
    .await?;
```

要在写入操作中取回整行数据，请编写 `RETURNING` 子句并使用相应的 returning 方法。带有 `_as` 后缀的方法会通过 `db::FromRow` 映射返回的行：

```rust
#[derive(db::FromRow)]
struct User {
    id: i64,
    name: String,
}

let (id, name) = (42, "Taylor Otwell");

let user = db::query!("UPDATE users SET name = {name} WHERE id = {id} RETURNING id, name")
    .update_returning_as::<User>()
    .await?;
```

| 语句 | 首行，返回 `Option<T>` | 所有行，返回 `Vec<T>` |
| --- | --- | --- |
| `INSERT` | `insert_returning_as` | `insert_returning_all_as` |
| `UPDATE` | `update_returning_as` | `update_returning_all_as` |
| `DELETE` | `delete_returning_as` | `delete_returning_all_as` |

每个方法还对应一个不带 `_as` 后缀的原始变体（例如 `insert_returning` 或 `update_returning_all`），它们会返回 `AnyRow` 值，你可以使用 `try_get` 读取其中的字段：

```rust
if let Some(row) = db::query!(
    "UPDATE users SET name = {name} WHERE id = {id} RETURNING id, name"
)
.update_returning()
.await?
{
    let updated_name: String = row.try_get("name")?;
}
```

PostgreSQL 和 SQLite 在 `INSERT`、`UPDATE` 和 `DELETE` 上都支持 `RETURNING`，MariaDB 在 `INSERT` 和 `DELETE` 上支持该子句，而 MySQL 不支持 `RETURNING`。

<a id="json-collections-and-identifiers" name="json-collections-and-identifiers"></a>
### JSON 列

要将自定义 Rust 类型存储为 JSON，请在派生 Serde 的 Trait 的同时派生 `db::Json`。在查询中像普通参数一样绑定它，并通过 `try_get` 或作为 `FromRow` 字段将其读回：

```rust
use laravel::db;
use laravel::prelude::*;
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, db::Json)]
struct Preferences {
    theme: String,
    notifications: bool,
}

let id = 42;
let preferences = Preferences { theme: "dark".into(), notifications: true };

db::query!("UPDATE users SET preferences = {preferences} WHERE id = {id}")
    .update()
    .await?;

let row = db::query!("SELECT preferences FROM users WHERE id = {id}")
    .select_one()
    .await?
    .or_abort(404)?;

let preferences: Preferences = row.try_get("preferences")?;
```

以 `{roles}` 捕获的 `Vec` 或其他集合会绑定为单个 JSON 值，而 `{...roles}` 会将其展开为每个元素一个参数。PostgreSQL 和 MySQL 会将 JSON 存储在原生 JSON 列中，而 SQLite 会将其存储为文本。

<a id="enums-and-ip-addresses" name="enums-and-ip-addresses"></a>
### 枚举、UUID 与 IP 地址

要将无字段的枚举存储为文本，请派生由 [Prelude](/rust/docs/0.x/prelude) 导入的 `Enum`。它使用与 Serde 相同的名称规则，因此 `#[serde(rename_all)]` 和 `#[serde(rename)]` 会决定实际存储的值：

```rust
use laravel::db;
use laravel::prelude::*;
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Enum)]
#[serde(rename_all = "snake_case")]
enum Status {
    PendingReview,
    Active,
}

let id = 42;
let status = Status::PendingReview;

db::query!("UPDATE posts SET status = {status} WHERE id = {id}")
    .update()
    .await?;
```

这会存储 `pending_review`。读取到不匹配任何变体的字符串时会返回错误。对于包含数据的枚举变体，请改用派生 `db::Json`，并将其存储在如 `table.json("payment_method")` 或 `table.jsonb("payment_method")` 这样的 JSON 列中：

```rust
use laravel::db;
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, db::Json)]
enum PaymentMethod {
    Card { last4: String },
    BankTransfer,
}

let id = 42;
let method = PaymentMethod::Card { last4: "4242".into() };

db::query!("UPDATE orders SET payment_method = {method} WHERE id = {id}")
    .update()
    .await?;
```

对于 UUID 和 ULID，请使用 `laravel::str::Uuid` 和 `laravel::str::Ulid`。`Uuid` 在 PostgreSQL 上绑定为原生 UUID，在其他数据库上绑定为文本，而 `Ulid` 始终绑定为文本。`IpAddr` 同样绑定为文本，因此请将其存储在文本列中，就像表结构构造器的 `ip_address` 列所做的那样：

```rust
use std::net::IpAddr;

use laravel::db;
use laravel::str::{self, Ulid, Uuid};

let id: Uuid = str::uuid();
let trace_id: Ulid = str::ulid();
let ip_address: IpAddr = "203.0.113.7".parse()?;

db::query!(
    "INSERT INTO logins (id, trace_id, ip_address) VALUES ({id}, {trace_id}, {ip_address})"
)
.insert()
.await?;
```

<a id="dates-and-timestamps" name="dates-and-timestamps"></a>
### 日期与时间戳

日期和时间使用 [`laravel::time`](/rust/docs/0.x/time) 中的类型：

```rust
use laravel::db;
use laravel::prelude::*;
use laravel::time::Timestamp;
use laravel::time::civil::Date;

let id = 42;
let ships_on: Date = "2026-11-20".parse()?;
let paid_at = laravel::now().timestamp();

db::query!("UPDATE orders SET ships_on = {ships_on}, paid_at = {paid_at} WHERE id = {id}")
    .update()
    .await?;

let order = db::query!("SELECT ships_on, paid_at FROM orders WHERE id = {id}")
    .select_one()
    .await?
    .or_abort(404)?;

let paid_at: Option<Timestamp> = order.try_get("paid_at")?;
```

| Rust 类型 | 存储内容 | PostgreSQL | MySQL | SQLite |
| --- | --- | --- | --- | --- |
| `time::civil::Date` | 日历日期 | `DATE` | `DATE` | 文本 |
| `time::civil::Time` | 一天中的时间 | `TIME` | `TIME` | 文本 |
| `time::civil::DateTime` | 不带时区的日期和时间 | `TIMESTAMP` | `DATETIME` | 文本 |
| `time::Timestamp` | 瞬时时间点 | `TIMESTAMPTZ` 或 `TIMESTAMP` | `TIMESTAMP` 或 `DATETIME` | 文本 |

Laravel 以 UTC 存储时间，因此 `Timestamp` 字段可以在所有数据库上读取表结构构造器 `timestamps()` 生成的列，即便其中部分列本身不包含时区信息。

<a id="decimals" name="decimals"></a>
### 精确小数

对于价格或账户余额等精确小数，请使用 `laravel::numeric::Decimal`，而不要使用浮点数：

```rust
use laravel::db;
use laravel::numeric::Decimal;
use laravel::prelude::*;

let id = 42;
let subtotal: Decimal = "149.99".parse()?;
let tax: Decimal = "12.37".parse()?;
let total = (&subtotal + &tax).round(2);

db::query!("UPDATE orders SET total = {total} WHERE id = {id}")
    .update()
    .await?;

let order = db::query!("SELECT total FROM orders WHERE id = {id}")
    .select_one()
    .await?
    .or_abort(404)?;

let total: Decimal = order.try_get("total")?;
```

`Decimal` 支持标准算术运算（`+`、`-`、`*`、`/`）、比较运算，以及 `.round(2)` 和 `.with_scale(2)` 等舍入辅助函数。如果后续还需要复用操作数，请像 `&subtotal + &tax` 这样对它们进行借用。

`Decimal` 在 PostgreSQL 上映射为 `NUMERIC`，在 MySQL 上映射为 `DECIMAL`，在 SQLite 上映射为 `NUMERIC` 或文本。请从字符串而非浮点数解析 `Decimal`，以保留每一位数字。由于 SQLite 没有原生的精确小数类型，且会将带小数的 `NUMERIC` 值存储为浮点数（精度大约为 15 位数字），因此在 SQLite 上请将更高精度的十进制小数存储在文本列中。

<a id="scalars-streaming-and-multiple-results" name="scalars-streaming-and-multiple-results"></a>
### 流式读取结果

`select` 会一次性将所有匹配的行加载到内存中，在处理大型数据表（例如完整的订阅者列表）时可能会耗尽内存。要逐行处理数据，请传入异步闭包调用 `each`；迭代会在遇到第一个错误时立即停止：

```rust
use laravel::db;

db::query!("SELECT email FROM subscribers").each(async |row| {
    let email: String = row.try_get("email")?;

    // Send the newsletter...

    Ok(())
}).await?;
```

`each` 在执行结束前会一直占用连接池中的一个连接，因此请避免在闭包中执行耗时操作。该闭包也无法修改外部变量。如果需要收集行数据、维护累计总和或提前终止迭代，请使用 `cursor`，它会返回一个行数据流：

```rust
use laravel::db;
use laravel::stream::TryStreamExt;

let mut cursor = db::query!("SELECT id, email FROM subscribers ORDER BY id").cursor();
let mut sent = 0;

while let Some(row) = cursor.try_next().await? {
    let email: String = row.try_get("email")?;

    // Send the newsletter...

    sent += 1;
}
```

要将流中的每一行直接映射为派生了 `db::FromRow` 的结构体，请使用 `cursor_as`：

```rust
use laravel::db;
use laravel::stream::TryStreamExt;

#[derive(db::FromRow)]
struct Subscriber {
    id: i64,
    email: String,
}

let mut cursor = db::query!("SELECT id, email FROM subscribers ORDER BY id")
    .cursor_as::<Subscriber>();

while let Some(subscriber) = cursor.try_next().await? {
    tracing::info!(id = subscriber.id, email = %subscriber.email, "Processing subscriber");
}
```

<a id="metadata-errors-and-escaping" name="metadata-errors-and-escaping"></a>
### 错误处理

查询失败会返回标准的 `laravel::Error` 值，因此在处理器中使用 `?` 向上传播该错误时会生成 `500` 响应。每条错误信息都包含数据库错误、连接名称、驱动以及 SQL 查询语句，例如 `no such table: subscribers (Connection: primary, Driver: SQLite, SQL: INSERT INTO subscribers (email) VALUES (?))`。绑定的参数值会从信息中省略，并且该错误会记录构建查询时的调用位置。要处理特定的约束失败（例如重复的邮箱地址），可以使用 `db::is_unique_violation` 检查错误：

```rust
use laravel::db;
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct Subscribe {
    #[validate(required, email)]
    email: String,
}

pub async fn subscribe(
    Valid(Subscribe { email }): Valid<Subscribe>,
) -> laravel::Result<Redirect> {
    match db::query!("INSERT INTO subscribers (email) VALUES ({email})").insert().await {
        Ok(_) => {}
        Err(error) if db::is_unique_violation(&error) => {
            // Already subscribed...
        }
        Err(error) => return Err(error),
    }

    Ok(Redirect::back())
}
```

Laravel 提供了辅助函数，用于对 PostgreSQL、MySQL、MariaDB 和 SQLite 中的常见数据库错误进行分类：

| 辅助函数 | 匹配条件 |
| --- | --- |
| `db::is_unique_violation(&error)` | 唯一约束或主键约束冲突 |
| `db::is_foreign_key_violation(&error)` | 外键约束冲突 |
| `db::is_check_violation(&error)` | `CHECK` 约束冲突 |
| `db::is_lost_connection(&error)` | 连接断开、服务器重启或故障转移后的只读主库 |

<a id="transactions" name="transactions"></a>
## 事务

在两个账户之间转账时，两笔更新必须同时成功或同时失败。可以使用 `db::transaction` 在默认连接的数据库事务中运行异步闭包；当闭包返回 `Ok` 时，Laravel 会自动提交事务，而在返回错误时自动回滚：

```rust
use laravel::db;

let (from, to, amount) = (1_i64, 2_i64, 25_i64);

db::transaction(async |tx| {
    db::query!(tx, "UPDATE accounts SET balance = balance - {amount} WHERE id = {from}")
        .update()
        .await?;

    db::query!(tx, "UPDATE accounts SET balance = balance + {amount} WHERE id = {to}")
        .update()
        .await?;

    Ok(())
})
.await?;
```

该闭包可以借用外部变量并返回一个值，`db::transaction` 会在提交后将该值返回：

```rust
let order_id: i64 = db::transaction(async |tx| {
    let order_id = db::query!(
        tx,
        "INSERT INTO orders (user_id, total) VALUES ({user_id}, {total}) RETURNING id"
    )
        .insert_returning_id()
        .await?
        .expect("inserted order ID");

    db::query!(tx, "INSERT INTO order_items (order_id, sku) VALUES ({order_id}, {sku})")
        .insert()
        .await?;

    Ok(order_id)
})
.await?;
```

要在其他连接上运行事务，请在该连接上调用 `transaction`：`db::connection("reporting")?.transaction(async |tx| { .. })`。

在闭包内部，该事务所属连接上的每一个查询都会加入当前事务，即使这些查询没有通过 `tx` 执行。辅助函数可以运行普通的 `db::query!` 或模型查询，依然能够看到未提交的行，且它的写入操作也会随你的事务一同回滚。数据库会话、缓存和队列存储、`unique` 与 `exists` [验证规则](/rust/docs/0.x/validation#database-records)，以及被 await 的监听器都会参与到当前活跃的事务中。

在另一个事务的闭包内部调用 `db::transaction` 会创建一个保存点（savepoint）。当内层闭包失败时，只会回滚内层的写入操作，外层事务则会继续执行。函数可以将自身的写入操作包裹在 `db::transaction` 中，无论你是否在自己的事务内部调用它，其行为都保持一致。

有少数查询在事务内部的行为有所不同：

- 通过 `task::spawn` 启动的任务中发起的查询会失败，因为该任务的生命周期可能长于事务。请改为在事务内部 await 该工作，或在提交后再启动它。
- 要写入在回滚时仍需保留的数据（例如审计记录），请在 `db::default_connection()?.outside_transaction()` 上执行。
- 在 MySQL 和 SQLite 上，于 `each` 闭包内部执行查询会失败，因为游标正占用着当前事务的连接。请先使用 `select` 读取行数据。
- MySQL 在执行修改表结构的语句（例如 `CREATE TABLE`）时会隐式提交事务，因此请勿在事务中执行表结构变更。

<a id="retrying-concurrency-failures" name="retrying-concurrency-failures"></a>
### 处理死锁

在高并发情况下，两个事务可能会发生死锁，导致数据库中止其中之一。当发生死锁或 MySQL / SQLite 锁等待超时时，`transaction_with_attempts` 会自动重试该闭包，最多达到指定的总尝试次数：

```rust
use laravel::db;

let id = 42_i64;

db::transaction_with_attempts(3, async |tx| {
    db::query!(tx, "UPDATE accounts SET balance = balance + 1 WHERE id = {id}")
        .update()
        .await?;

    Ok(())
})
.await?;
```

每次尝试都会运行该闭包的一个全新副本，因此闭包必须实现 `Clone`。它可以借用外部变量，但不能修改它们。其他错误（如约束冲突）不会触发重试。请将不能重复执行的副作用（如发送电子邮件）移出闭包，改为将它们注册为[提交后操作](#after-commit-work-from-business-logic)。
<a id="after-commit-work-from-business-logic" name="after-commit-work-from-business-logic"></a>
### 提交后操作

有些操作应当仅在其描述的数据提交后才执行，例如发送订单确认信息。`db::after_commit` 可以在事务内的任何位置注册此类操作，而无需四处传递事务对象。以下函数会记录一笔订单，并在订单提交后将其写入日志：

```rust
use laravel::db;

pub async fn place_order(user_id: i64, total: i64) -> laravel::Result<()> {
    db::query!("INSERT INTO orders (user_id, total) VALUES ({user_id}, {total})")
        .insert()
        .await?;

    db::after_commit(async move || {
        tracing::info!(user_id, "Order placed");

        Ok(())
    })
    .await
}

db::transaction(async |_| place_order(1, 4_999).await).await?;
```

当没有活动事务时，回调会立即执行。如果事务回滚，Laravel 会将其丢弃。在嵌套保存点内，回调会等待最外层事务提交后才执行。

回调会在连接释放后执行，因此它可以查询已提交的数据。它的闭包必须拥有其捕获变量的所有权，这就是示例中使用 `async move` 的原因。如果回调失败，`db::transaction` 会返回 `AfterCommitError`，而已提交的数据仍会保留。

提交后回调保存在内存中，因此如果进程在回调运行前停止，这些回调就会丢失。对于需要持久化的后续操作，请改为[分发队列任务](/rust/docs/0.x/queues)。在事务内分发的任务会自动等待提交完成，[事件](/rust/docs/0.x/events#database-transactions)也是如此，但标记了 `at_dispatch` 的监听器除外。

<a id="managing-a-transaction-yourself" name="managing-a-transaction-yourself"></a>
### 手动管理事务

`db::transaction` 会为你自动处理提交和回滚，是大多数代码的正确选择。当你需要自行决定何时提交或回滚时，可以调用 `db::begin`，或在连接上调用 `begin`。在事务上调用 `begin` 会创建一个保存点：

```rust
use laravel::db;

let mut transaction = db::begin().await?;

db::query!(transaction, "INSERT INTO notes (body) VALUES ('Keep this note')")
    .insert()
    .await?;

let mut savepoint = transaction.begin().await?;

db::query!(savepoint, "INSERT INTO notes (body) VALUES ('Discard this note')")
    .insert()
    .await?;

savepoint.rollback().await?;

transaction.commit().await?;
```

丢弃尚未提交的事务会将其回滚。不经过该事务的查询以及 `db::after_commit`，仅在 `transaction.scope(async |tx| { .. })` 内部才会加入该事务。

<a id="driver-neutral-connections" name="driver-neutral-connections"></a>
## 使用多个连接

`db::query!` 会在你的默认连接上运行。要在另一个连接上运行查询，请使用 `db::connection` 按名称查找该连接，并将其传入 SQL 语句之前：

```rust
use laravel::db;

let reporting = db::connection("reporting")?;
let month = "2026-10";

let totals = db::query!(
    reporting,
    "SELECT region, SUM(total) FROM sales WHERE month = {month} GROUP BY region"
)
.select()
.await?;
```

`db::default_connection()` 会返回默认连接。连接句柄克隆成本极低，并且在第一次查询运行前不会打开连接池。由于 Laravel 不会跨数据库引擎转换原生 SQL，因此在编写特定于数据库的 SQL 时，你可以对 `connection.driver()` 进行模式匹配：

```rust
use laravel::db::{self, Driver};

let connection = db::default_connection()?;

let version = match connection.driver() {
    Driver::Postgres => db::query!(connection, "SELECT version()")
        .scalar::<String>()
        .await?,
    Driver::MySql | Driver::MariaDb => db::query!(connection, "SELECT VERSION()")
        .scalar::<String>()
        .await?,
    Driver::Sqlite => db::query!(connection, "SELECT sqlite_version()")
        .scalar::<String>()
        .await?,
};
```

<a id="scoped-default-connections" name="scoped-default-connections"></a>
### 作用域默认连接

有些应用会将每个租户保存在各自的数据库中，因此请求中的每次查询都必须发送到该租户的连接。`db::using_connection` 会在一个 Future 运行期间更改默认连接，作用于其内部的所有查询，包括查询构造器和你的模型：

```rust
use laravel::db;

db::using_connection("tenant_42", async {
    let count = db::query!("SELECT COUNT(*) FROM projects").scalar::<i64>().await?;

    // ...

    Ok::<_, laravel::Error>(())
})
.await?;
```

当 Future 结束时，默认连接会恢复为之前的连接。通过 `task::spawn` 启动的任务会继承此覆盖设置，但原生的 Tokio 任务则不会。

<a id="laziness-and-dynamic-connections" name="laziness-and-dynamic-connections"></a>
### 在运行时添加连接

你可以通过注入 `DatabaseManager` 在运行时注册和移除命名连接。调用 `add_connection` 会延迟注册连接，直到首次执行查询时才打开其连接池；调用 `remove_connection` 则会在当前活动查询完成后注销该连接并关闭其连接池：

```rust
use laravel::config::database::ConnectionConfig;
use laravel::container::Inject;
use laravel::db::DatabaseManager;

pub async fn connect_shard(database: Inject<DatabaseManager>, shard: &str, url: String) {
    database.add_connection(shard, ConnectionConfig::new(url));
}

pub async fn disconnect_shard(database: Inject<DatabaseManager>, shard: &str) {
    database.remove_connection(shard);
}
```

已注册的连接会一直保留在 `DatabaseManager` 中直到被移除，因此请限制命名连接的数量。对于一次性或临时连接（例如从客户提供的数据库导入数据），请改为调用 `database.connect`，以创建一个未注册的连接，其连接池会在句柄被丢弃时自动关闭：

```rust
use laravel::config::database::ConnectionConfig;
use laravel::container::Inject;
use laravel::db::{self, DatabaseManager};

pub async fn import_from(
    database: Inject<DatabaseManager>,
    url: String,
) -> laravel::Result<i64> {
    let external = database.connect(ConnectionConfig::new(url))?;

    let count = db::query!(external, "SELECT COUNT(*) FROM customers")
        .scalar::<i64>()
        .await?
        .unwrap_or(0);

    Ok(count)
}
```

<a id="read-and-write-connections" name="read-and-write-connections"></a>
## 读写连接

随着流量的增长，你可能希望将 `SELECT` 语句发送到只读副本，而将所有写入操作发送到主数据库。你可以在 `DB_READ_HOSTS` 中列出各副本的主机名，以逗号分隔：

```ini
DATABASE_URL=postgres://app:secret@primary.internal/app
DB_READ_HOSTS=replica-1.internal,replica-2.internal:5433
DB_STICKY=true
```

每个副本都会使用 `DATABASE_URL` 中的凭据、数据库名和选项进行连接，仅替换主机名（以及在提供端口号时替换端口）。Laravel 会为每个新连接随机选择一个副本。

有时某个副本需要单独的凭据（例如只读用户）或不同的数据库名称。对于该副本，请直接列出完整 URL 而非主机名，Laravel 会按原样使用该 URL。你可以在同一个列表中混合使用这两种形式：

```ini
DATABASE_URL=postgres://app:secret@primary.internal/app
DB_READ_HOSTS=replica-1.internal,postgres://reader:secret@replica-2.internal/app
```

如果你的数据库服务商为主库提供了独立 URL（例如在故障切换时指向新主库的写入端点），请将其设置在 `DB_WRITE_URL` 中。此时写入和事务会使用 `DB_WRITE_URL`，而仅配置主机名的副本仍会从 `DATABASE_URL` 获取其凭据、数据库名和选项：

```ini
DATABASE_URL=postgres://app:secret@db.internal/app
DB_WRITE_URL=postgres://app:secret@writer.db.internal/app
DB_READ_HOSTS=reader-1.db.internal,reader-2.db.internal
```

同一个连接上的所有 URL 必须使用相同的数据库驱动，因此你不能将 PostgreSQL 写入端与 MySQL 只读副本混用。刷新数据库的测试仍然会基于 `DATABASE_URL` 创建测试数据库。

上述环境变量用于配置默认连接。若要为其他连接配置只读副本，或在代码中进行配置，请在 `src/config/database.rs` 中为该连接设置 `read` 端点，并可选择性设置 `write` 端点：

```rust
use laravel::config::database::{ConnectionConfig, Endpoint};

database.add_connection(
    "reporting",
    ConnectionConfig::new("postgres://app:password@reporting/app")
        .read(Endpoint::hosts(["reporting-replica-1", "reporting-replica-2"]))
        .sticky(true),
);
```

`Endpoint::hosts` 会保留连接的凭据、数据库名和选项，仅更改主机。若要使用其他凭据连接，请改用 `Endpoint::new(url)`。若要从自定义环境变量中读取与 `DB_READ_HOSTS` 相同格式的列表，请使用 `env.get::<Endpoint>("REPORTING_READ_HOSTS")`。

当你在代码中配置默认连接并调用 `apply_env` 时，每个已设置的环境变量都会覆盖其对应的配置项，而未设置对应环境变量的配置项则会保持不变。

Laravel 会根据执行查询的方法来路由每个查询。`select`、`select_one`、`scalar` 以及游标会从只读副本读取。写入操作、returning 方法以及事务中的所有查询都会使用写入端：若设置了 `DB_WRITE_URL` 则使用它，否则使用 `DATABASE_URL`。原生查询、查询构造器和模型都遵循这些规则。

只读副本可能会短暂落后于写入端。启用 `sticky` 后，一旦某个请求、队列任务或控制台命令向该连接写入数据，该请求、任务或命令在剩余生命周期内的后续读取都会使用写入端，从而确保始终能读到自己刚刚写入的数据。若要强制单个查询走写入端（例如读取由另一个请求写入的行），请调用 `use_write_connection`：

```rust
use laravel::db;

let id = 42_i64;

let order = db::query!("SELECT * FROM orders WHERE id = {id}")
    .use_write_connection()
    .select_one()
    .await?;
```

若要在当前请求的剩余期间将所有读取都发送到写入端，请在连接上调用 `use_write_connection_when_reading(true)`。

<a id="preventing-stale-database-reads" name="preventing-stale-database-reads"></a>
### 防止跨请求读取到过期数据

如果用户在更新一篇文章后重新加载页面，只读副本可能仍会显示旧标题。`sticky` 选项的作用范围会在更新请求结束时终止。若要在副本同步追赶期间将用户的后续请求也发送至写入端，请将 `PreventStaleDatabaseReads` 追加到 `src/app.rs` 中的 `web` 中间件组：

```rust
use laravel::http::middleware::PreventStaleDatabaseReads;

.with_middleware(|middleware, _| {
    middleware.web(|web| {
        web.append(PreventStaleDatabaseReads::default());
    });
})
```

在对默认连接执行写入后的两秒内，该中间件会将同一会话中后续请求在该连接上的读取操作发送到写入端。如果你的副本需要更多同步时间，可以改为传入自定义持续时间：

```rust
use laravel::time::ToSpan;

web.append(PreventStaleDatabaseReads::new(5.seconds()));
```

该中间件必须在 `StartSession` 之后运行。当你使用数据库会话驱动时，即使在该中间件运行之前，Laravel 也会从写入端加载会话。来自其他会话以及在其他连接上的读取仍保持常规路由。

<a id="query-diagnostics" name="query-diagnostics"></a>
## 监听查询

若要查看应用执行的每一条查询（例如记录慢查询），请使用 `db::listen` 注册监听器。你可以在 `src/app.rs` 的 `booted` 回调中，或在服务提供者的 `boot` 方法中完成注册：

```rust
use laravel::db;
use laravel::time::ToSpan;

.booted(async |_| {
    db::listen(|query| {
        if query.elapsed > 500.milliseconds() {
            let types: Vec<_> = query
                .bindings
                .iter()
                .map(|binding| binding.type_name)
                .collect();

            tracing::warn!(
                connection = %query.connection,
                sql = %query.sql,
                bindings = ?types,
                elapsed = %query.elapsed,
                location = %query.location,
                "Slow query",
            );
        }
    });
})
```

对于所有连接上每条成功执行的查询，监听器都会收到一个 `QueryInfo`，其中包括[事务](#transactions)的开启、提交、回滚和保存点，并公开 `connection`、`sql`、`elapsed`、`location` 和 `bindings`。`query.bindings` 中的每一项都提供参数的 Rust `type_name`，而默认将 `value` 保持为 `None`，以免密码和令牌进入你的日志。

<a id="native-sqlx-access" name="native-sqlx-access"></a>
## 原生 SQLx 访问

当你需要使用 Laravel 未封装的功能时（例如仅特定数据库拥有的数据类型），可以直接使用 SQLx。Laravel 将其重新导出为 `laravel::db::sqlx`。`db::default_connection_for` 和 `db::connection_for` 会返回针对单个驱动的连接，其查询通过 `bind` 绑定参数值，并返回 SQLx 原生的行对象：

```rust
use laravel::db::{self, sqlx::{Postgres, Row}};

let connection = db::default_connection_for::<Postgres>()?;

let rows = connection
    .query("SELECT name FROM users WHERE tags @> $1")
    .bind(vec!["beta"])
    .select()
    .await?;

let names = rows.iter().map(|row| row.try_get("name")).collect::<Result<Vec<String>, _>>()?;
```

PostgreSQL 使用 `$1`、`$2` 等编号占位符，而 MySQL 和 SQLite 使用 `?`。对于 SQLx 自身的查询函数，请通过 `acquire` 从连接池中借出一个原生连接。当它被丢弃时会自动归还给连接池，因此请在使用完毕后尽快将其丢弃：

```rust
let mut native = connection.acquire().await?;

let count: i64 = db::sqlx::query_scalar("SELECT count(*) FROM users")
    .fetch_one(&mut *native)
    .await?;
```

在此类连接上开启的事务中，请改为在 `tx.native()` 上运行 SQLx 查询，以使这些查询加入该事务。

在原生连接上运行的查询会跳过 Laravel 的查询监听器和粘性读取。在启用了 `sticky` 的连接上通过原生连接执行写入后，请调用 `connection.set_record_modification_state(true)`。

<a id="testing" name="testing"></a>
## 测试

涉及数据库的测试每次都需要可查询的数据表以及干净的初始状态。新建应用会在 `src/testing.rs` 中调用 [`refresh_database`](/rust/docs/0.x/testing#refreshing-the-database)，以便每个测试都从你的数据库迁移开始并在结束时回滚。有关测试中数据库断言、数据填充和刷新数据库的完整概览，请参阅[测试数据库](/rust/docs/0.x/testing#testing-the-database)。
