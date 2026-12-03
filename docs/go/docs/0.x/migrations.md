# 数据库：迁移

- [简介](#introduction)
- [生成迁移](#generating-migrations)
- [迁移结构](#migration-structure)
    - [框架数据表](#framework-tables)
    - [修改已运行的迁移](#changing-a-migration-that-has-run)
    - [不使用事务运行迁移](#running-a-migration-without-a-transaction)
    - [支持多种数据库](#supporting-several-databases)
- [运行迁移](#running-migrations)
    - [创建缺失的数据库](#creating-a-missing-database)
    - [检查哪些迁移已运行](#checking-which-migrations-have-run)
    - [重建数据库](#rebuilding-the-database)
    - [选择连接](#choosing-a-connection)
    - [在生产环境中运行迁移](#running-migrations-in-production)
- [注册迁移](#registering-migrations)
    - [扩展包迁移](#package-migrations)
- [压缩迁移](#squashing-migrations)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

数据库迁移就像是数据库的版本控制。它让你的团队能够在代码中定义数据库结构（schema）并进行共享。如果你曾经不得不在队友拉取你的更改后，提醒他们在本地数据库中添加一个列，那么你遇到的正是数据库迁移所要解决的问题。

每个迁移都是 `database/migrations` 中的一个 Go 函数，用于通过[结构构造器](/go/docs/0.x/schema)或 SQL 来更改你的数据库结构。Laravel 会在 `migrations` 表中记录它运行过的每一个迁移，因此 `migrate` 命令只会运行数据库尚未执行过的迁移。迁移会编译到你的应用程序二进制文件中，因此部署后的服务器无需源代码文件即可运行它们。

<a id="generating-migrations" name="generating-migrations"></a>
## 生成迁移

你可以使用 `make:migration` 命令来生成迁移。它会在 `database/migrations` 中写入一个文件名以当前 UTC 时间开头的文件，从而确保迁移按照你的创建顺序运行：

```shell
laravel make:migration create_posts_table
```

该命令还会将新迁移添加到 `database/migrations/migrations.go` 的 `All` 列表中，这就是你的应用程序找到它的方式。要了解有关该列表的更多信息，请查看[注册迁移](#registering-migrations)一节。

`make:migration` 会根据迁移的名称来推断表名以及该迁移是否用于创建该表。诸如 `create_posts_table` 或 `create_posts` 这样的名称会生成一个包含带有 `id` 和时间戳的新 `posts` 表的迁移；而诸如 `add_slug_to_posts_table` 这样的名称则会从针对 `posts` 的空 `schema.Alter` 开始，其中表名取自最后一个 `_to_`、`_from_` 或 `_in_` 之后的部分。

如果名称中没有指明表名，生成的迁移初始内容将为空。你也可以自己指定表名，使用 `--create=posts` 指定新建表，或使用 `--table=posts` 指定已有表：

```shell
laravel make:migration add_featured_flag --table=posts
```

<a id="migration-structure" name="migration-structure"></a>
## 迁移结构

每个迁移都是一个接收上下文（Context）并返回错误的函数，Laravel 会在每个数据库上调用它一次。`make:migration` 会以迁移名称来命名该函数，因此 `create_posts_table` 会变为 `createPostsTable`。例如，下面的迁移使用[结构构造器](/go/docs/0.x/schema)创建 `posts` 表，它会为 PostgreSQL、MySQL、MariaDB 或 SQLite 生成正确的 SQL：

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
		table.Timestamp("published_at").Nullable()
		table.Timestamps()

		table.Index("user_id", "published_at")
	})
}
```

要查看可添加到表中的所有列类型、索引和约束，请查阅[结构构造器指南](/go/docs/0.x/schema)。迁移也可以像应用程序的其他部分一样，使用 [`db.Exec`](/go/docs/0.x/database#running-queries)、[查询构造器](/go/docs/0.x/queries)或[模型](/go/docs/0.x/models)来查询数据库，例如为现有数据行填充新列。

Laravel 会在同一个事务中运行每个迁移及其在 `migrations` 表中的记录写入，该事务由迁移的 `ctx` 携带。你使用 `ctx` 运行的每次结构构造器调用、查询和模型写入都会加入该事务。在 PostgreSQL 和 SQLite 上，失败的迁移会干净地回滚，不会留下部分结构更改，因此你可以修复迁移后再次运行 `migrate`。

MySQL 和 MariaDB 在执行更改表的语句（例如 `CREATE TABLE`）时会隐式提交事务，因此在这类数据库上失败的迁移可能会保留其先前已执行的语句。为了避免在 MySQL 和 MariaDB 上出现只应用了一半的迁移，请将每次表更改放在单独的迁移中。

<a id="framework-tables" name="framework-tables"></a>
### 框架数据表

Laravel 的部分数据库驱动会将数据存储在你很少修改的表中，例如 `database` 缓存存储的 `cache` 表，或 `database` 队列驱动的 `jobs` 表。与其在应用程序中手动编写每个驱动的列定义，不如直接在 `database/migrations/migrations.go` 中将驱动的迁移辅助函数作为 `Run` 传入：

```go
// database/migrations/migrations.go
package migrations

import (
	"go.laravel.com/cache"
	"go.laravel.com/db"
	"go.laravel.com/queue"
)

var All = []db.Migration{
	{Name: "0001_01_01_000001_create_cache_table", Run: cache.CreateTables},
	{Name: "0001_01_01_000002_create_jobs_table", Run: queue.CreateTables},
}
```

| 辅助函数 | 创建的表 |
| --- | --- |
| `cache.CreateTables` | [缓存存储](/go/docs/0.x/cache#the-database-store)的 `cache` 和 `cache_locks` 表 |
| `feature.CreateTable` | [功能开关存储](/go/docs/0.x/feature-flags#the-features-table)的 `features` 表 |
| `queue.CreateTables` | [队列](/go/docs/0.x/queues#the-jobs-table)的 `jobs`、`failed_jobs`、`job_batches` 和 `job_batch_jobs` 表 |
| `session.CreateTable` | [会话驱动](/go/docs/0.x/session#the-database-session-table)的 `sessions` 表 |
| `workflow.CreateTables` | [工作流存储](/go/docs/0.x/workflows#the-workflow-tables)的五个 `workflow_*` 表 |

如果你之后想要自定义这些表中的某一张（例如添加索引或列），请在它运行之后编写一个新的向前迁移。

<a id="changing-a-migration-that-has-run" name="changing-a-migration-that-has-run"></a>
### 修改已运行的迁移

迁移只会向前运行：这里没有 `down` 函数，也没有回滚命令。在生产环境中回滚数据库结构更改通常是不安全的，因为删除表或列有丢失线上数据的风险。要在运行中的应用程序里修改或撤销早期迁移所做的操作，请编写一个新的迁移，例如删除早期迁移添加的某一列：

```go
// database/migrations/2026_11_12_090000_drop_posts_published_at.go
func dropPostsPublishedAt(ctx context.Context) error {
	return schema.Alter(ctx, "posts", func(table *schema.Blueprint) {
		table.DropColumn("published_at")
	})
}
```

Laravel 通过 `All` 中条目所指定的 `Name` 来追踪每个迁移，`make:migration` 会将其设为不含 `.go` 后缀的文件名。一旦某个迁移在共享环境或生产环境中运行过，就绝对不要再编辑或重命名它：编辑后的迁移不会再次运行，而重命名后的迁移则会重新运行第二次。

> [!NOTE]
> 在本地开发期间，在应用程序上线之前或新迁移部署之前，你可以直接编辑该表的现有迁移，并运行 [`migrate:fresh`](#rebuilding-the-database) 从头重建本地数据库。

<a id="running-a-migration-without-a-transaction" name="running-a-migration-without-a-transaction"></a>
### 不使用事务运行迁移

有些语句无法在事务内运行，例如在 PostgreSQL 上构建 [`Online`](/go/docs/0.x/schema#changing-large-tables) 索引；此外，大型数据回填通常需要分批提交，而不是一直维持一个长事务。要在不使用自动事务的情况下运行迁移，请在 `All` 中的对应条目上设置 `NoTransaction`：

```go
// database/migrations/migrations.go
var All = []db.Migration{
	// ...
	{Name: "2026_11_10_160000_index_posts_slug", Run: indexPostsSlug, NoTransaction: true},
}
```

此时迁移的 `ctx` 将携带连接池而非事务。例如，下面的迁移会在 PostgreSQL 上构建索引，而不会阻塞对 `posts` 的写入：

```go
// database/migrations/2026_11_10_160000_index_posts_slug.go
func indexPostsSlug(ctx context.Context) error {
	// A failed concurrent build leaves an invalid index behind, so drop it before trying again.
	if _, err := db.Exec(ctx, "drop index concurrently if exists posts_slug_index"); err != nil {
		return err
	}

	return schema.Alter(ctx, "posts", func(table *schema.Blueprint) {
		table.Index("slug").Online()
	})
}
```

每条语句都会立即提交，一旦函数返回 `nil`，Laravel 就会记录该迁移。如果不使用事务的迁移在中途失败，已经运行过的语句会保持已应用状态，而下一次 `migrate` 会从头重新运行整个迁移。编写这类迁移时，请确保它们可以安全地重复运行，例如像上面那样使用 `if exists`。

<a id="supporting-several-databases" name="supporting-several-databases"></a>
### 支持多种数据库

虽然大多数应用程序只针对单一数据库，但[扩展包](#package-migrations)通常会附带需要在应用程序所使用的任意数据库上运行的迁移。结构构造器会为你转换可移植的结构定义，但 Laravel 会原封不动地将你传给 `db.Exec` 的 SQL 发送给数据库。当迁移需要针对特定数据库的 SQL 时，可以使用 `db.From(ctx).Dialect()` 检查连接的方言：

```go
// database/migrations/2026_11_11_090000_index_published_posts.go
func indexPublishedPosts(ctx context.Context) error {
	var query string

	switch db.From(ctx).Dialect() {
	case db.Postgres, db.SQLite:
		query = "create index posts_published_at_index on posts (published_at) " +
			"where published_at is not null"
	case db.MySQL, db.MariaDB:
		// MySQL and MariaDB have no partial indexes, so they index every row.
		query = "create index posts_published_at_index on posts (published_at)"
	}

	_, err := db.Exec(ctx, query)

	return err
}
```

<a id="running-migrations" name="running-migrations"></a>
## 运行迁移

要运行所有尚未运行过的迁移，请使用 `migrate` 命令：

```shell
laravel migrate
```

`migrate` 会在首次运行时创建 `migrations` 表，然后按名称顺序运行待处理的迁移。如果某个迁移失败，`migrate` 会停止并打印数据库错误以及导致该错误的 SQL。在此之前已执行的迁移会保持已应用状态，因此一旦你修复了失败的迁移，只需再次运行 `migrate` 即可继续运行其余迁移。

<a id="creating-a-missing-database" name="creating-a-missing-database"></a>
### 创建缺失的数据库

在新机器上，`DATABASE_URL` 指定的数据库可能还不存在。在 PostgreSQL、MySQL 和 MariaDB 上，`migrate` 和 `migrate:fresh` 会提示是否创建该数据库，你也可以传入 `--force` 以跳过询问直接创建。Laravel 会使用该 URL 中的凭据进行连接，因此该 URL 对应的用户必须拥有创建数据库的权限。

对于 SQLite，只要数据库文件所在的目录存在，应用程序首次打开它时就会自动创建该数据库文件，如[数据库指南](/go/docs/0.x/database#sqlite)所示。

<a id="checking-which-migrations-have-run" name="checking-which-migrations-have-run"></a>
### 检查哪些迁移已运行

`migrate:status` 会列出每个迁移及其是否已运行的状态。每次运行 `migrate` 时，该次运行所执行的所有迁移会共享同一个批次号：

```text
Migration                                Batch  Status
2026_09_01_120000_create_audits_table    1      ran, not registered
2026_10_20_090000_create_teams_table     1      ran
2026_10_21_110000_add_team_to_users             pending, out of order
2026_10_27_143000_create_posts_table     2      ran
2026_10_28_101500_create_comments_table         pending
```

`pending, out of order` 标记的是一个早于某个已运行迁移的待执行迁移（例如从另一个分支合并过来的迁移），`migrate` 仍然会运行它。`ran, not registered` 标记的是数据库已经运行过但 `All` 中不再列出的迁移，通常是因为你重命名或删除了它。

当 `database/migrations` 中存在未列在 `All` 中的迁移文件（例如你手动添加的文件）时，`migrate:status` 会向你发出警告，因为在将其添加到 `All` 之前，`migrate` 不会运行它。

<a id="rebuilding-the-database" name="rebuilding-the-database"></a>
### 重建数据库

在本地开发期间，你可能需要从头重建数据库。`migrate:fresh` 命令会删除数据库中的所有表和视图，然后从头开始运行所有迁移。在 PostgreSQL 上，它还会删除搜索路径（search path）中各 schema 下的函数、存储过程、自定义类型（包括枚举）、域（domain）以及序列，同时保留已安装的扩展（例如 `citext`）及其对象不受影响：

```shell
laravel migrate:fresh
```

`migrate:fresh` 会删除数据库中的每一张表，包括非迁移创建的表，因此请勿在与其他应用程序共享的数据库上运行该命令。

要在重建数据库后立即向其中填充数据行，请传入 `--seed` 以运行你的[数据填充器](/go/docs/0.x/seeding)，或者传入 `--seeder=posts` 按名称运行单个数据填充器：

```shell
laravel migrate:fresh --seed
```
<a id="choosing-a-connection" name="choosing-a-connection"></a>
### 选择连接

默认情况下，数据库迁移会在默认数据库（即 `DATABASE_URL` 所指定的数据库）上运行，除非你向 `migrate`、`migrate:fresh` 或 `migrate:status` 传入 `--database` 参数并指定[其他连接](/go/docs/0.x/database#using-more-than-one-database)的名称，例如报表数据库：

```shell
laravel migrate --database reporting
```

迁移的 `ctx` 会携带该连接，因此迁移内部的表结构构造器和 `db.Exec` 调用也会以该连接为目标。每个连接都会维护自己的 `migrations` 表，从而让每个数据库各自记录已运行的迁移。

<a id="running-migrations-in-production" name="running-migrations-in-production"></a>
### 在生产环境中运行数据库迁移

由于数据库迁移可能会修改或删除生产数据，每当 `APP_ENV` 为 `production` 或未设置时，`migrate` 和 `migrate:fresh` 都会请求确认。传入 `--force` 可在无交互提示的情况下运行，例如在部署脚本中使用。如果不传入 `--force`，没有终端可响应确认提示的部署脚本将会执行失败，而不会运行迁移。在服务器上，请直接运行编译后的二进制文件，而不是使用 `laravel` 命令：

```shell
./app migrate --force
```

当你部署到多台服务器时，请仅在单台服务器或单一部署步骤中运行 `migrate`。即使有两台服务器同时运行该命令，`migrate` 在执行期间也会持有数据库锁，因此每项迁移依然只会运行一次。

> [!NOTE]
> 当你部署到 [Laravel Cloud](https://laravel.com/cloud) 时，只需将 `./app migrate --force` 放入部署命令中即可。无论你运行了多少个实例，Cloud 在每次部署时都只会执行一次这些命令，因此你无需自行协调。

<a id="registering-migrations" name="registering-migrations"></a>
## 注册数据库迁移

Go 无法在运行时自动发现目录中的函数，因此 `database/migrations/migrations.go` 会在 `All` 中列出你的迁移，而 `make:migration` 会将每个新建的迁移追加到该列表末尾：

```go
// database/migrations/migrations.go
package migrations

import "go.laravel.com/db"

// All are the application's migrations, which migrate runs in name order.
var All = []db.Migration{
	{Name: "2026_11_10_120000_create_posts_table", Run: createPostsTable},
	{Name: "2026_11_10_160000_index_posts_slug", Run: indexPostsSlug, NoTransaction: true},
}
```

新应用会在 `bootstrap/app.go` 中将该列表传递给 Laravel，因此 `All` 中的每个迁移都会自动运行：

```go
return laravel.Options{
	// ...
	Migrations: migrations.All,
}
```

无论迁移在 `All` 中的顺序如何，`migrate` 都会按名称顺序运行它们，因此从其他分支合并过来的迁移可以放在列表中的任意位置。如果两个迁移共享相同的名称，`migrate` 将拒绝运行。

<a id="package-migrations" name="package-migrations"></a>
### 扩展包迁移

扩展包可以自带迁移（例如计费扩展包用于存储发票的表），并在其 [`Register` 方法](/go/docs/0.x/packages#the-register-method)中添加这些迁移。Laravel 会将扩展包迁移与你的应用迁移一起按名称顺序运行：

```go
func (b *Billing) Register(app *laravel.Registrar) error {
	app.Migrations(migrations.All...)

	return nil
}
```

扩展包会将其迁移保存在各自独立的 `migrations` 包中，其中包含一个与你的应用类似的 `All` 列表。如需了解更多信息，请参阅[扩展包开发指南中关于迁移的章节](/go/docs/0.x/packages#migrations)。

<a id="squashing-migrations" name="squashing-migrations"></a>
## 合并数据库迁移

随着应用不断开发，`database/migrations` 目录可能会积累数百个迁移文件，而每个新数据库（包括你的测试数据库）都必须逐一运行这些迁移。如果需要，你可以使用 `schema:dump` 命令将迁移合并为单个 SQL 文件：

```shell
laravel schema:dump

# Dump the database schema and delete the migrations it holds...
laravel schema:dump --prune
```

运行此命令时，Laravel 会将你的数据库表结构以及 `migrations` 表中的记录写入 `database/schema/<connection>-schema.sql`。对于默认连接，该文件为 `database/schema/default-schema.sql`（当 `DB_CONNECTION` 选择了具名[连接](/go/docs/0.x/database#using-more-than-one-database)时，则为 `<name>-schema.sql`）。传入 `--database` 可导出其他连接，传入 `--path` 可将文件写入其他路径，传入 `--without-migration-data` 则可省略 `migrations` 表的记录。

传入 `--prune` 会删除 `database/migrations` 中的迁移文件（保留 `migrations.go` 和所有 `_test.go` 文件），并清空 `All` 列表以确保该包能够继续正常编译。

当你在 `migrations` 表为空的数据库（例如新数据库或执行 `migrate:fresh` 之后）上运行 `migrate` 时，Laravel 会先加载该连接的表结构文件，然后再运行自导出以来新增的迁移。`migrate:status` 会从表格中省略已合并的迁移，并在一行中对其进行汇总：

```text
Migration                              Batch  Status
2026_11_20_090000_add_avatar_to_users         pending

42 migrations are squashed into the schema dump.
```

新应用会在 `database/schema/schema.go` 中嵌入 `database/schema`，并在 `bootstrap/app.go` 中将其传递给 Laravel，这样即使服务器上只运行了编译后的二进制文件，依然可以从导出文件中构建新数据库：

```go
return laravel.Options{
	// ...
	Migrations: migrations.All,
	Schema:     schema.Dumps,
}
```

与添加迁移后一样，导出表结构后请重新编译二进制文件。如果某个连接没有嵌入的导出文件，Laravel 会改为从磁盘读取 `database/schema/<connection>-schema.sql`。你可以向 `migrate` 或 `migrate:fresh` 传入 `--schema-path` 来加载指定文件，或传入 `--schema-only` 仅加载表结构而不运行待处理的迁移。

你应当将表结构文件提交到版本控制中，以便团队中的其他开发者能够快速创建应用的初始数据库结构。

你的测试也会加载默认连接的表结构文件。如果你的测试使用的数据库驱动与本地开发不同（例如你在 PostgreSQL 上开发，而测试使用 SQLite），请在 `bootstrap/app.go` 中定义一个专用的[连接](/go/docs/0.x/database#defining-more-connections)，使其拥有独立的表结构文件：

```go
// bootstrap/app.go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Database.Connections = map[string]config.Connection{
		"testing": {
			URL: env.String("TESTING_DATABASE_URL", "sqlite:database/testing.sqlite"),
		},
	}
}
```

在 [`.env.testing`](/go/docs/0.x/testing#configuring-your-tests) 中选择该连接：

```ini
DB_CONNECTION=testing
```

然后导出这两个连接，以便 `laraveltest.RefreshDatabase` 将 `database/schema/testing-schema.sql` 加载到每个测试数据库中：

```shell
laravel schema:dump
laravel migrate --database=testing
laravel schema:dump --database=testing --prune
```

> [!WARNING]
> 数据库迁移合并支持 PostgreSQL、MySQL、MariaDB 和 SQLite，并依赖数据库的命令行客户端（`pg_dump` 与 `psql`、`mysqldump` 与 `mysql` 或 `sqlite3`）。请在任何需要导出或加载表结构的机器（包括 CI 和生产服务器）上安装相应的客户端。内存中的 SQLite 测试数据库无需客户端即可直接加载表结构文件。

<a id="testing" name="testing"></a>
## 测试

要在测试前运行数据库迁移，只需像新应用默认的那样，在构建测试客户端时传入 [`laraveltest.RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database)。Laravel 会在多次测试运行之间保留已迁移的测试数据库，并在你的代码或表结构文件发生变化时，自动根据[表结构文件](#squashing-migrations)和所有迁移重新构建它，因此你无需手动迁移测试数据库。
