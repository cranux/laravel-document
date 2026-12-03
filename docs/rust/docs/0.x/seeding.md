# 数据库：数据填充

- [简介](#introduction)
- [编写 Seeder](#writing-seeders)
    - [Seeder 的存放位置](#where-seeders-live)
    - [使用模型工厂](#using-model-factories)
    - [调用其他 Seeder](#calling-additional-seeders)
    - [静默模型事件](#muting-model-events)
    - [可重复运行的 Seeder](#seeders-you-can-run-again)
- [运行 Seeder](#running-seeders)
    - [迁移后进行数据填充](#seeding-after-migrating)
    - [选择数据库连接](#choosing-a-connection)
    - [强制在生产环境中运行 Seeder](#forcing-seeding-production)
- [在测试中进行数据填充](#seeding-in-tests)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 支持使用 Seeder 函数为数据库填充测试数据，让你在运行数据库迁移后即可获得测试账号、示例记录以及基础参考数据。

Seeder 是一个标注了 `#[seeder]` 的异步函数。新创建的应用程序会将 Seeder 放置在 `database/seeders` 目录中，除非你另行指定，否则 `db:seed` 会运行默认的 `database` Seeder：

```rust
// database/seeders/mod.rs
use laravel::db::seeder;
use laravel::model::create;

use crate::models::User;

/// Seed the application's database.
#[seeder(default, without_events)]
pub async fn database() -> laravel::Result<()> {
    // User::factory().count(10).create().await?;

    create!(User::factory() {
        name: "Test User",
        email: "test@example.com",
    })
    .await?;

    Ok(())
}
```

要使用默认 Seeder 填充数据库，请执行 `db:seed` 命令：

```shell
laravel db:seed
```

<a id="writing-seeders" name="writing-seeders"></a>
## 编写 Seeder

Seeder 不接受任何参数，并返回 `laravel::Result<()>`。在 Seeder 内部，你可以使用 [`create!`](/rust/docs/0.x/models#creating-models)、[查询构造器](/rust/docs/0.x/queries)、原生 SQL 或[模型工厂](/rust/docs/0.x/factories)来插入记录。函数名将作为该 Seeder 的 CLI 名称。例如，下面这个 Seeder 用于创建应用程序的默认角色：

```rust
// database/seeders/roles.rs
use laravel::db::seeder;
use laravel::model::row;

use crate::models::Role;

#[seeder]
pub async fn roles() -> laravel::Result<()> {
    let roles = ["admin", "editor", "viewer"].map(|name| row!(Role { name }));

    Role::upsert(roles, [Role::name], [Role::name]).await?;

    Ok(())
}
```

由于 `upsert` 会按 `name` 匹配角色（假设 `name` 上建有唯一索引），因此重复运行此 Seeder 不会插入重复行。

与[控制台命令](/rust/docs/0.x/console)一样，Seeder 在应用上下文（Context）中运行，因此 `config()`、`laravel::resolve` 以及你的模型均可使用：

```rust
let importer = laravel::resolve::<CatalogImporter>().await?;
```

<a id="where-seeders-live" name="where-seeders-live"></a>
### Seeder 的存放位置

新创建的应用程序会在 `src/lib.rs` 中将 `database/seeders` 挂载为 `seeders` 模块：

```rust
// src/lib.rs
#[path = "../database/seeders/mod.rs"]
pub mod seeders;
```

Laravel 会自动发现编译到你的 crate 中的每一个 `#[seeder]` 函数，因此添加新的 Seeder 只需在 `database/seeders/mod.rs` 中声明其模块即可。同时请重新导出该 Seeder 函数，以便其他 Seeder 和测试可以调用它：

```rust
// database/seeders/mod.rs
mod posts;
mod roles;

pub use posts::posts;
pub use roles::roles;
```

<a id="using-model-factories" name="using-model-factories"></a>
### 使用模型工厂

手动为几十条记录编写各个字段很快就会变得枯燥乏味。你可以在 Seeder 中使用[模型工厂](/rust/docs/0.x/factories)来生成逼真的测试数据。例如，下面这个 Seeder 会创建十个用户，且每个用户拥有五篇已发布的文章：

```rust
// database/seeders/posts.rs
use laravel::db::seeder;

use crate::models::{Post, User};

#[seeder]
pub async fn posts() -> laravel::Result<()> {
    User::factory()
        .count(10)
        .has(User::posts, Post::factory().published().count(5))
        .create()
        .await?;

    Ok(())
}
```

当需要填充数千行数据且无需返回模型实例时，可以在工厂上调用 [`insert`](/rust/docs/0.x/factories#inserting-many-rows) 而非 `create`，以批量语句写入数据，而不是每条记录执行一次插入。

<a id="calling-additional-seeders" name="calling-additional-seeders"></a>
### 调用其他 Seeder

随着填充数据不断增长，你可以将其拆分为职责单一的 Seeder 函数，并在默认的 `database` Seeder 中按顺序调用它们：

```rust
#[seeder(default, without_events)]
pub async fn database() -> laravel::Result<()> {
    roles().await?;
    posts().await?;
    comments().await?;

    Ok(())
}
```

在每次 `db:seed` 运行期间，每个 Seeder 最多只会执行一次，即使有多个 Seeder 调用它也是如此。这意味着 Seeder 可以安全地调用其依赖的其他 Seeder，而不会产生重复记录。例如，`comments` 调用了 `super::posts()`，这样即使单独运行 `db:seed comments`，依然会有可供评论的文章：

```rust
// database/seeders/comments.rs
use laravel::db::seeder;

use crate::models::{Comment, Post, User};

#[seeder]
pub async fn comments() -> laravel::Result<()> {
    super::posts().await?;

    let users = User::all().await?;
    let posts = Post::all().await?;

    Comment::factory()
        .count(300)
        .recycle(&users)
        .recycle(&posts)
        .insert()
        .await?;

    Ok(())
}
```

如果你需要一个可复用的辅助函数，以便使用不同参数多次运行（例如创建两个不同规模的团队），请编写普通的 `async fn` 而非 `#[seeder]`，并在你的 Seeder 中调用它。

<a id="muting-model-events" name="muting-model-events"></a>
### 静默模型事件

在填充开发数据时，通常不希望触发模型事件的副作用（例如发送欢迎邮件）。在 `#[seeder(without_events)]` 中添加 `without_events` 会为该 Seeder 及其调用的所有 Seeder 静默[模型事件](/rust/docs/0.x/models#muting-events)，因此诸如 `Created<User>` 之类的监听器不会运行：

```rust
// database/seeders/users.rs
use laravel::db::seeder;

use crate::models::User;

#[seeder(without_events)]
pub async fn users() -> laravel::Result<()> {
    User::factory().count(50).create().await?;

    Ok(())
}
```

模型钩子仍会执行，因此在 `creating` 钩子中填充的字段（例如 slug）仍会被设置。默认的 `database` Seeder 开箱即启用了 `without_events`。

<a id="seeders-you-can-run-again" name="seeders-you-can-run-again"></a>
### 可重复运行的 Seeder

由于测试用户已经存在，连续两次运行默认 Seeder 会在 `email` 列的唯一索引上失败。在本地开发期间，使用 `migrate:fresh --seed` 从空数据库开始即可避免此问题。对于打算在生产环境中运行的 Seeder（例如添加默认角色的 Seeder），请使用 [`first_or_create`](/rust/docs/0.x/models#finding-or-creating-models)、`update_or_create` 或 `upsert`（如上文的 `roles` Seeder 所示）使其保持幂等。

向 `first_or_create` 传入工厂时，也应在工厂属性中包含用于查找的列：

```rust
User::first_or_create(
    User::email.eq("test@example.com"),
    create!(User::factory() { name: "Test User", email: "test@example.com" }),
)
.await?;
```

如果不覆盖工厂中的 `email`，每次运行都会生成一个随机邮箱地址并插入重复用户。

应用程序在处理请求之前所依赖的必要参考数据，应放在[数据库迁移](/rust/docs/0.x/migrations)中，以便在每次部署时对每个数据库运行一次。

<a id="running-seeders" name="running-seeders"></a>
## 运行 Seeder

运行 `db:seed` 以执行默认 Seeder，或传入某个 Seeder 的名称以仅运行该 Seeder：

```shell
laravel db:seed
laravel db:seed posts
```

`db:seed` 会打印每个已完成的 Seeder 及其执行耗时：

```text
◆ roles  2.1ms
◆ posts  118.0ms
◆ comments  41.6ms
◆ database  163.2ms
◆ Database seeded.
```

Laravel 会将每次 `db:seed` 调用包裹在单个事务中，因此如果任何 Seeder 失败，所有更改都会干净地回滚。在 MySQL 和 MariaDB 上，诸如 `TRUNCATE` 或 `CREATE TABLE` 之类的语句会触发隐式提交，因此在此之前插入的行会被保留。

如果外键约束使插入顺序难以处理，请将操作包裹在 [`without_foreign_key_constraints`](/rust/docs/0.x/schema#turning-foreign-key-checks-off) 中（在 PostgreSQL 上，这仅适用于通过 `.deferrable()` 定义的外键）。

<a id="seeding-after-migrating" name="seeding-after-migrating"></a>
### 迁移后进行数据填充

要通过一条命令重建并填充开发数据库，请向 `migrate:fresh` 传入 `--seed`（或传入 `--seeder=posts` 以运行特定 Seeder）。`migrate` 命令也接受相同的选项：

```shell
laravel migrate:fresh --seed
laravel migrate:fresh --seeder=posts
```

<a id="choosing-a-connection" name="choosing-a-connection"></a>
### 选择数据库连接

除非使用 `--database` 指定其他连接，否则 Seeder 将针对默认连接运行。在该命令运行期间，所指定的连接将成为默认连接，因此你的模型和查询会自动以它为目标：

```shell
laravel db:seed --database=reporting
```

<a id="forcing-seeding-production" name="forcing-seeding-production"></a>
### 强制在生产环境中运行 Seeder

由于数据填充可能会修改或覆盖数据，因此在生产环境中运行 `db:seed` 时会提示确认。传入 `--force` 即可跳过提示直接运行，例如在部署脚本中使用：

```shell
./app db:seed roles --force
```

<a id="seeding-in-tests" name="seeding-in-tests"></a>
## 在测试中进行数据填充

要在测试套件中运行 Seeder（针对单个测试、每次测试之前或每个测试数据库运行一次），请查阅[测试指南中关于数据库填充的章节](/rust/docs/0.x/testing#seeding-the-database)。
