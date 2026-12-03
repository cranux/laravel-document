# 数据库：迁移

- [简介](#introduction)
- [生成数据库迁移](#generating-migrations)
- [数据库迁移结构](#migration-structure)
    - [框架表](#framework-tables)
    - [修改已运行的迁移](#changing-a-migration-that-has-run)
    - [在不使用事务的情况下运行迁移](#running-a-migration-without-a-transaction)
    - [支持多种数据库](#supporting-several-databases)
- [运行数据库迁移](#running-migrations)
    - [创建缺失的数据库](#creating-a-missing-database)
    - [检查哪些迁移已运行](#checking-which-migrations-have-run)
    - [重建数据库](#rebuilding-the-database)
    - [选择连接](#choosing-a-connection)
    - [在生产环境中运行迁移](#running-migrations-in-production)
- [注册数据库迁移](#registering-migrations)
    - [添加迁移后重新构建](#rebuilding-after-adding-a-migration)
    - [扩展包迁移](#package-migrations)
- [压缩数据库迁移](#squashing-migrations)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

数据库迁移就像是数据库的版本控制。它让你的团队能够在代码中定义并共享数据库结构。如果你曾经不得不在队友拉取你的更改后，提醒他们手动在本地数据库中添加一个列，那么你遇到的正是数据库迁移要解决的问题。

每个迁移都是 `database/migrations` 目录下的一个 Rust 文件，用于通过[结构构造器](/rust/docs/0.x/schema)或 SQL 来更改你的数据库结构。Laravel 会在 `migrations` 表中记录每次运行的迁移，因此 `migrate` 命令只会运行数据库尚未执行过的迁移。迁移会编译到应用的二进制文件中，因此部署后的服务器无需源代码文件即可运行它们。

<a id="generating-migrations" name="generating-migrations"></a>
## 生成数据库迁移

你可以使用 `make:migration` 命令来生成迁移。它会在 `database/migrations` 目录下写入一个以当前 UTC 时间开头命名的文件，因此你的迁移会按照创建顺序运行：

```shell
laravel make:migration create_posts_table
```

`make:migration` 会根据迁移名称推断目标表和操作。例如 `create_posts_table` 或 `create_posts` 这样的名称会生成包含 `id` 和时间戳的新 `posts` 表脚手架代码，而诸如 `add_slug_to_posts_table` 的名称则会通过提取最后一个 `_to_`、`_from_` 或 `_in_` 之后的表名来生成 `alter("posts", ..)` 代码块。

如果无法从名称中推断出表名，生成的迁移文件初始将为空。你也可以使用 `--create=posts` 为新表显式指定表名，或使用 `--table=posts` 为现有表显式指定表名。

<a id="migration-structure" name="migration-structure"></a>
## 数据库迁移结构

每个迁移都定义一个公共的 `migrate` 函数，Laravel 会为每个数据库执行一次该函数。例如，以下迁移使用[结构构造器](/rust/docs/0.x/schema)创建一个 `posts` 表，并自动为 PostgreSQL、MySQL、MariaDB 或 SQLite 生成相应的 SQL：

```rust
// database/migrations/2026_10_27_143000_create_posts_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("posts", |table| {
            table.id();
            table.foreign_id("user_id").constrained().cascade_on_delete();
            table.string("title");
            table.timestamp("published_at").nullable();
            table.timestamps();

            table.index(["user_id", "published_at"]);
        })
        .await
}
```

要查看表蓝图上所有可用的列类型、索引和约束，请参阅[结构构造器](/rust/docs/0.x/schema)指南。迁移也可以使用与应用其余部分相同的[查询 API](/rust/docs/0.x/database#raw-queries)来执行查询，例如运行 `db::query!` 来回填新列。由于 `migrate` 在你的应用上下文（Context）中运行，因此 `config()` 和容器服务也同样可用。

当 `migrate` 接收 `&mut AnyTransaction<'_>` 时，Laravel 会将你的迁移及其在 `migrations` 表中的记录包裹在同一个事务中。在 PostgreSQL 和 SQLite 上，失败的迁移会干净地回滚，不会留下部分结构更改，因此你可以修复该文件并重新运行 `migrate`。在该迁移的连接上执行的任何查询都会自动参与此事务。

每当运行诸如 `CREATE TABLE` 之类的 DDL 语句时，MySQL 和 MariaDB 都会执行隐式提交，因此在这些引擎上失败的迁移可能会使先前的语句保持已应用状态。为避免在 MySQL 和 MariaDB 上出现半应用状态的迁移，请将每个表的更改保存在其各自的迁移文件中。

<a id="framework-tables" name="framework-tables"></a>
### 框架表

Laravel 的某些数据库驱动将其数据保存在你很少修改的表中，例如 `database` 缓存存储的 `cache` 表或 `database` 队列驱动的 `jobs` 表。你无需将每个驱动的表结构复制到你的应用中，只需创建一个仅包含该驱动宏的迁移即可创建这些表：

```rust
// database/migrations/0001_01_01_000001_create_cache_table.rs
laravel::cache::tables!();
```

| 宏 | 创建的表 |
| --- | --- |
| `laravel::cache::tables!()` | [缓存存储](/rust/docs/0.x/cache#the-database-store)的 `cache` 和 `cache_locks` 表 |
| `laravel::feature::table!()` | [功能开关存储](/rust/docs/0.x/feature-flags#the-features-table)的 `features` 表 |
| `laravel::queue::tables!()` | [队列](/rust/docs/0.x/queues#the-jobs-table)的 `jobs`、`failed_jobs`、`job_batches` 和 `job_batch_jobs` 表 |
| `laravel::session::table!()` | [会话驱动](/rust/docs/0.x/session#the-database-session-table)的 `sessions` 表 |
| `laravel::workflow::tables!()` | [工作流存储](/rust/docs/0.x/workflows#the-workflow-tables)的五个 `workflow_*` 表 |

每个宏都会定义迁移的 `migrate` 函数并在事务中运行它。如果你之后想要修改其中某张表，例如重命名或添加列，请使用其指南中展示的迁移代码替换该宏并进行编辑。已经运行过的迁移不会再次运行，因此对已存在表的修改应放在新的迁移中进行。

<a id="changing-a-migration-that-has-run" name="changing-a-migration-that-has-run"></a>
### 修改已运行的迁移

数据库迁移是只进不退的：没有 `down` 函数，也没有回滚命令。在生产环境中回滚结构更改通常是不安全的，因为删除表或列可能会导致线上数据丢失，因此在运行中的应用中修改或撤销先前的迁移，需要通过编写一个新的正向迁移来完成（例如删除先前添加的列）：

```rust
// database/migrations/2026_11_02_090000_drop_posts_published_at.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .alter("posts", |table| {
            table.drop_column("published_at");
        })
        .await
}
```

Laravel 通过文件名（不含 `.rs`）来追踪每个迁移。一旦某个迁移已在共享环境或生产环境中运行过，切勿编辑或重命名它：编辑后的迁移不会再次运行，而重命名后的迁移则会第二次运行。

> [!NOTE]
> 在应用上线之前的本地开发期间（或新迁移尚未部署之前），你可以直接修改该表现有的迁移文件，并运行 [`migrate:fresh`](#rebuilding-the-database) 从头重建本地数据库。

<a id="running-a-migration-without-a-transaction" name="running-a-migration-without-a-transaction"></a>
### 在不使用事务的情况下运行迁移

某些语句无法在事务内部执行，例如 PostgreSQL 上的 [`online`](/rust/docs/0.x/schema#changing-large-tables) 并发索引构建，而且大型数据回填通常需要分批提交，而不是持有一个长时间运行的单一事务。要退出自动事务，请接收 `&AnyConnection` 而不是 `&mut AnyTransaction<'_>`：

```rust
// database/migrations/2026_10_27_160000_index_posts_slug.rs
use laravel::db::AnyConnection;

pub async fn migrate(db: &AnyConnection) -> laravel::Result<()> {
    // A failed concurrent build leaves an invalid index behind, so drop it before trying again.
    db.query("DROP INDEX CONCURRENTLY IF EXISTS posts_slug_index").statement().await?;

    db.schema()
        .alter("posts", |table| {
            table.index("slug").online();
        })
        .await?;

    Ok(())
}
```

每条语句都会立即提交，并在 `migrate` 返回 `Ok(())` 后由 Laravel 记录该迁移。如果非事务性迁移在中途失败，已经运行的语句仍会保持已应用状态，并且下次运行 `migrate` 时将从头重新执行该文件，因此请将这些迁移编写为幂等的（例如上面的 `IF EXISTS` 用法）。

<a id="supporting-several-databases" name="supporting-several-databases"></a>
### 支持多种数据库

虽然大多数应用只针对单一数据库引擎，但扩展包通常会附带需要在应用所使用的任何数据库上运行的迁移。结构构造器会为你转换可移植的结构定义，而原生 SQL 则会按原样发送。当迁移需要特定于引擎的 SQL 时，请根据 `tx.driver()` 进行分支处理：

```rust
// database/migrations/2026_10_28_090000_index_published_posts.rs
use laravel::db::{AnyTransaction, Driver};

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    // MySQL and MariaDB have no partial indexes, so they index every row...
    let sql = match tx.driver() {
        Driver::Postgres | Driver::Sqlite => {
            "CREATE INDEX posts_published_at_index ON posts (published_at) WHERE published_at IS NOT NULL"
        }
        Driver::MySql | Driver::MariaDb => {
            "CREATE INDEX posts_published_at_index ON posts (published_at)"
        }
    };

    tx.query(sql).statement().await?;

    Ok(())
}
```

<a id="running-migrations" name="running-migrations"></a>
## 运行数据库迁移

要运行所有尚未运行的迁移，请使用 `migrate` 命令：

```shell
laravel migrate
```

`migrate` 会在首次运行时创建 `migrations` 表，然后按名称顺序运行待执行的迁移。如果某个迁移失败，`migrate` 会停止并打印数据库错误以及导致该错误的 SQL。在此之前的迁移会保持已应用状态，因此修复失败的迁移后，再次运行 `migrate` 即可继续运行其余迁移。

<a id="creating-a-missing-database" name="creating-a-missing-database"></a>
### 创建缺失的数据库

在新机器上，你的配置可能指向一个尚不存在的数据库。在 PostgreSQL、MySQL 和 MariaDB 上，`migrate` 和 `migrate:fresh` 会提示你自动创建该数据库，或者你可以传入 `--force` 以跳过提示直接创建。配置的数据库用户必须具有创建数据库的权限。

当连接 URL 以 `?mode=rwc` 结尾时，SQLite 会自行创建数据库文件，如[数据库指南](/rust/docs/0.x/database#sqlite)所示。

<a id="checking-which-migrations-have-run" name="checking-which-migrations-have-run"></a>
### 检查哪些迁移已运行

`migrate:status` 会列出所有迁移及其是否已运行。每次你运行 `migrate` 时，本次运行的迁移会共享同一个批次号：

```text
Migration                                  Batch  Status
2026_09_01_120000_create_audits_table      1      ran, not registered
2026_10_20_090000_create_teams_table       1      ran
2026_10_21_110000_add_team_to_users               pending, out of order
2026_10_27_143000_create_posts_table       2      ran
2026_10_28_101500_create_comments_table           pending
```

`pending, out of order` 表示一个时间戳早于已运行迁移的待执行迁移（例如从另一个分支合并过来的迁移）；`migrate` 仍会执行它。`ran, not registered` 表示数据库中记录了一个已运行但在你的应用中不再存在的迁移，通常是因为其文件被重命名或删除了。

在你[压缩数据库迁移](#squashing-migrations)之后，结构转储（schema dump）中的迁移不再拥有独立文件。`migrate:status` 会将它们从列表中省略，并在列表下方用一行统计其数量，例如 `42 migrations are squashed into the schema dump.`

<a id="rebuilding-the-database" name="rebuilding-the-database"></a>
### 重建数据库

在本地开发期间，你可能希望从头重建数据库。`migrate:fresh` 命令会删除数据库中的所有表和视图，然后从头开始运行所有迁移：

```shell
laravel migrate:fresh
```

`migrate:fresh` 会删除数据库中的所有表，包括在 Laravel 迁移之外创建的表，因此请避免对与其他应用共享的数据库运行此命令。在 PostgreSQL 上，它还会删除你搜索路径中各 schema 内的函数、存储过程、自定义类型（包括枚举）、域和序列，同时保留已安装的扩展（如 `citext`）及其对象完整无损。

要在重建数据库后立即进行数据填充，请传入 `--seed` 以运行你的[默认填充器](/rust/docs/0.x/seeding)，或传入 `--seeder=posts` 来运行指定的填充器：

```shell
laravel migrate:fresh --seed
```

<a id="choosing-a-connection" name="choosing-a-connection"></a>
### 选择连接

除非向 `migrate`、`migrate:fresh` 或 `migrate:status` 传入 `--database`，否则迁移将针对你的默认连接运行。在命令运行期间，该连接也会成为默认连接，因此迁移内部的原生 `db::query!` 调用也会自动以它为目标：

```shell
laravel migrate --database reporting
```
<a id="running-migrations-in-production" name="running-migrations-in-production"></a>
### 在生产环境中运行数据库迁移

由于数据库迁移可能会修改或删除生产数据，每当 `APP_ENV` 为 `production` 或未设置时，`migrate` 和 `migrate:fresh` 都会请求确认。传入 `--force` 可在不提示确认的情况下运行，例如在部署脚本中（在服务器上，请直接调用编译后的二进制文件，而不是 `laravel`）：

```shell
./app migrate --force
```

在多台服务器上部署时，请仅从单台服务器或单个部署步骤中运行 `migrate`。由于 `migrate` 不会获取分布式锁，从多个实例并发运行可能会导致两台服务器同时执行同一个数据库迁移。

> [!NOTE]
> 在 [Laravel Cloud](https://laravel.com/cloud) 上部署时，部署命令会在每次部署时自动仅运行一次，因此你无需自行协调。

<a id="registering-migrations" name="registering-migrations"></a>
## 注册数据库迁移

新建的应用程序会在 `src/app.rs` 中注册其 `database/migrations` 目录，因此你在其中添加的每个数据库迁移都会自动运行：

```rust
use laravel::Application;
use laravel::foundation::ApplicationBuilder;

pub fn configure() -> ApplicationBuilder {
    Application::configure()
        .with_migrations(laravel::db::migrations!("database/migrations"))
        // ...
}
```

`migrations!` 宏会在编译时读取该目录，并直接嵌入其中的所有 `.rs` 文件。它不会扫描子目录，因此请将所有迁移文件直接存放在 `database/migrations` 中。

<a id="rebuilding-after-adding-a-migration" name="rebuilding-after-adding-a-migration"></a>
### 添加数据库迁移后重新构建

当你编辑现有的数据库迁移时，Cargo 会自动重新编译，但它无法自行检测到新增或删除的文件。你的应用程序的 `build.rs` 会指示 Cargo 监听数据库迁移目录：

```rust
// build.rs
fn main() {
    println!("cargo::rerun-if-changed=database/migrations");
}
```

如果你将数据库迁移移动到了其他目录，请同时更新 `src/app.rs` 和 `build.rs` 中的路径。

<a id="package-migrations" name="package-migrations"></a>
### 扩展包数据库迁移

扩展包可以附带自己的数据库迁移，并在其[服务提供者](/rust/docs/0.x/packages#service-providers)的 `register` 方法中进行注册。Laravel 会按文件名顺序将扩展包的数据库迁移与应用程序的数据库迁移一起运行：

```rust
use laravel::container::Registrar;

fn register(&self, app: &mut Registrar) {
    app.migrations().add(laravel::db::migrations!("database/migrations"));
}
```

该路径相对于扩展包的 `Cargo.toml`，并且扩展包需要一个监听 `database/migrations` 的 `build.rs`，详情请参阅[扩展包开发指南](/rust/docs/0.x/packages#migrations)。

<a id="squashing-migrations" name="squashing-migrations"></a>
## 压缩数据库迁移

随着你不断构建应用程序，随着时间的推移，你可能会积累越来越多的数据库迁移。这可能会导致你的 `database/migrations` 目录中存放数百个迁移文件，而每个新数据库（包括测试数据库）都必须逐一运行它们。如果你愿意，可以将你的数据库迁移“压缩”为单个 SQL 文件。首先，运行 `schema:dump` 命令：

```shell
laravel schema:dump

# Dump the current database schema and prune all existing migrations...
laravel schema:dump --prune
```

当你运行此命令时，Laravel 会在应用程序的 `database/schema` 目录中写入一个以数据库连接命名的 schema 文件，例如 `database/schema/postgres-schema.sql`。该文件包含数据库的表、索引和其他对象，随后是 `migrations` 表中记录的数据行。传入 `--path` 可将文件写入其他位置，如果只需要结构而不需要 `migrations` 表的数据行，则传入 `--without-migration-data`。

传入 `--prune` 会删除 `database/migrations` 中的 `.rs` 迁移文件，同时保留扩展包的数据库迁移不受影响。

当你对尚未记录任何迁移的数据库执行迁移时，Laravel 会先执行该连接对应 schema 文件中的 SQL 语句，然后再运行自导出以来新增的其余数据库迁移。`migrate:fresh` 在删除所有表之后也会执行相同的操作。你可以传入 `--schema-path` 来加载其他文件，或传入 `--schema-only` 来仅加载 schema 而不运行待处理的数据库迁移：

```shell
laravel migrate:fresh --schema-path=database/schema/archive-schema.sql
```

新建的应用程序会将 `database/schema` 与你的数据库迁移一起嵌入到编译后的二进制文件中，因此即使在清理迁移文件后，仅运行该二进制文件的服务器依然可以构建新数据库。这两个目录均已在 `src/app.rs` 中注册，并在 `build.rs` 中进行监听：

```rust
// src/app.rs
pub fn configure() -> ApplicationBuilder {
    Application::configure()
        .with_migrations(laravel::db::migrations!("database/migrations"))
        .with_schema(laravel::db::schema!("database/schema"))
        // ...
}

// build.rs
fn main() {
    println!("cargo::rerun-if-changed=database/migrations");
    println!("cargo::rerun-if-changed=database/schema");
}
```

如果某个连接没有嵌入的 schema 文件，Laravel 会改为从磁盘读取 `database/schema/<connection>-schema.sql`。

如果你的应用程序测试使用了与本地开发不同的数据库连接，请也为该连接导出一份 schema 文件，以便测试能够基于它构建数据库：

```shell
laravel schema:dump
laravel schema:dump --database=testing --prune
```

你应该将 schema 文件提交到版本控制中，以便团队中的其他开发者能够快速创建应用程序的初始数据库结构。

> [!WARNING]
> 数据库迁移压缩支持 PostgreSQL、MySQL、MariaDB 和 SQLite，并使用数据库的命令行客户端（`pg_dump` 和 `psql`、`mysqldump` 和 `mysql`，或 `sqlite3`）。请在任何需要导出或加载 schema 的机器（包括 CI 和生产服务器）上安装相应的客户端。内存中的 SQLite 测试数据库会直接加载 schema 文件，无需该客户端。

<a id="testing" name="testing"></a>
## 测试

要在每次测试前自动运行数据库迁移，请在构建测试应用程序时调用 [`refresh_database`](/rust/docs/0.x/testing#refreshing-the-database)。Laravel 会缓存迁移后的数据库结构，并在迁移文件发生变化时重新运行数据库迁移。如果你已经[压缩了数据库迁移](#squashing-migrations)，Laravel 会先加载 schema 文件，然后再运行其后的数据库迁移。
