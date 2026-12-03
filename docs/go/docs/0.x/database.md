# 数据库

- [简介](#introduction)
- [配置](#configuration)
    - [驱动](#drivers)
    - [SQLite](#sqlite)
    - [定义更多连接](#defining-more-connections)
    - [时间精度](#time-precision)
    - [驱动选项](#driver-options)
- [运行查询](#running-queries)
    - [运行 select 查询](#running-a-select-query)
    - [运行 insert、update 和 delete 语句](#running-insert-update-and-delete-statements)
    - [绑定值](#binding-values)
    - [将行映射到结构体](#mapping-rows-to-structs)
    - [返回插入的 ID](#returning-inserted-ids)
    - [JSON 列与自定义类型](#json-columns-and-types-of-your-own)
    - [枚举、UUID 与 IP 地址](#enums-uuids-and-ip-addresses)
    - [日期、时间与小数](#dates-times-and-decimals)
    - [流式读取结果](#streaming-results)
    - [错误处理](#handling-errors)
- [事务](#transactions)
    - [处理死锁](#handling-deadlocks)
    - [提交后的工作](#after-commit-work)
    - [手动管理事务](#managing-a-transaction-yourself)
    - [事务中的并发操作](#concurrent-work-in-a-transaction)
- [使用多个数据库](#using-more-than-one-database)
    - [在运行时打开数据库](#opening-databases-at-runtime)
- [读写分离连接](#read-and-write-connections)
    - [防止跨请求的陈旧读取](#preventing-stale-reads-across-requests)
- [记录查询日志](#logging-queries)
- [监听查询](#listening-for-queries)
- [直接使用 database/sql](#using-databasesql-directly)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

几乎所有现代 Web 应用都会与数据库交互。Laravel 基于 Go 的 `database/sql` 构建，无论你是编写原生 SQL、使用流式的[查询构造器](/go/docs/0.x/queries)，还是使用[模型](/go/docs/0.x/models)，Laravel 都为 PostgreSQL、MySQL、MariaDB 和 SQLite 提供第一方支持。这三者都会通过你传入的上下文（Context）来查找数据库，并加入该上下文所在的任何事务。

应用中的大多数查询都会通过模型和查询构造器来完成。本指南将带你了解如何配置数据库连接、使用事务和只读副本，以及在用 SQL 本身表达最为清晰时如何编写原生 SQL。要创建和修改数据表，请参阅[数据库迁移](/go/docs/0.x/migrations)。

<a id="configuration" name="configuration"></a>
## 配置

Laravel 从 `.env` 文件中读取数据库设置。请在 `DATABASE_URL` 中设置数据库的连接字符串。新建应用默认指向 PostgreSQL：

```ini
DATABASE_URL=postgres://postgres@127.0.0.1/laravel
```

Laravel 会根据 URL 协议头选择驱动：`postgres://`、`mysql://`、`mariadb://` 或 `sqlite:`。虽然 MySQL 和 MariaDB 共用同一个驱动，但它们的 SQL 在部分地方存在差异，因此对于 MariaDB 服务器请使用 `mariadb://`，以便查询构造器生成 MariaDB 接受的 SQL。

<a id="drivers" name="drivers"></a>
### 驱动

每个数据库驱动都是一个独立的包，因此你的程序只会编译它所使用的驱动。请在 `bootstrap/app.go` 中应用选项的 `Drivers` 字段里列出它们。新建应用默认列出了 PostgreSQL 驱动：

```go
// bootstrap/app.go
package bootstrap

import (
	laravel "go.laravel.com"
	"go.laravel.com/db"
	"go.laravel.com/db/postgres"
)

func Options() laravel.Options {
	return laravel.Options{
		// ...
		Drivers: []db.Driver{postgres.Driver},
	}
}
```

| 包 | 驱动 | 数据库 |
| --- | --- | --- |
| `db/postgres` | `postgres.Driver` | PostgreSQL |
| `db/mysql` | `mysql.Driver` | MySQL 和 MariaDB |
| `db/sqlite` | `sqlite.Driver` | SQLite |

如果 `DATABASE_URL` 使用了列表中没有任何驱动能处理的协议头，应用在启动时会停止运行，并在错误信息中指明需要添加的驱动。

<a id="sqlite" name="sqlite"></a>
### SQLite

SQLite 将整个数据库保存在单个文件中，无需运行独立的服务端，非常适合本地开发和小型应用。它的驱动使用 Go 编写，因此不需要 C 编译器。要使用它替代 PostgreSQL，请在 `bootstrap/app.go` 中用 `sqlite.Driver` 替换 `postgres.Driver`，然后将 `DATABASE_URL` 指向该文件：

```ini
DATABASE_URL=sqlite:storage/database.sqlite
```

该路径相对于应用的[基础路径](/go/docs/0.x/configuration#the-base-path)，而像 `sqlite:///var/data/app.sqlite` 这样的 URL 则表示绝对路径。只要所在目录已存在，Laravel 会在首次使用时创建该文件，并开启外键约束，使 SQLite 像其他数据库一样强制执行外键约束。

<a id="defining-more-connections" name="defining-more-connections"></a>
### 定义更多连接

当你的应用需要与多个数据库通信时（例如单独的报表数据库），请在应用选项的 [`configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)中将命名连接添加到 `cfg.Database.Connections`，Laravel 会在运行应用及其测试时执行该函数。你可以从任意自定义环境变量中读取每个连接的 URL：

```go
// bootstrap/app.go
package bootstrap

import "go.laravel.com/config"

func configure(cfg *config.Config, env *config.Env) {
	cfg.Database.Connections = map[string]config.Connection{
		"reporting": {
			URL:            env.String("REPORTING_DATABASE_URL", ""),
			MaxConnections: 20,
		},
	}
}
```

命名连接会使用 `Options.Drivers` 中的驱动，因此请为每个 URL 的协议头列出对应的驱动。如果某个连接的 URL 为空（例如该变量未在你的机器上设置），该连接上的每次查询都会失败并返回相应提示的错误。

一旦应用定义了命名连接，`DB_CONNECTION` 就可以将其中之一设为默认数据库以替代 `DATABASE_URL`，例如在本地 SQLite 文件和 PostgreSQL 之间切换：

```ini
DB_CONNECTION=sqlite
```

默认情况下，每个连接会维护一个最多包含 10 个打开连接的连接池。在高并发场景下，你可以通过 `DB_MAX_CONNECTIONS` 提高默认连接的连接池大小，同时确保应用所有实例的连接总数低于数据库服务器的连接数上限：

```ini
DB_MAX_CONNECTIONS=25
```

对于命名连接，请像上面 `reporting` 那样设置 `config.Connection` 的 `MaxConnections` 字段。Laravel 会在首次查询时延迟打开连接，因此不可达的数据库不会阻止应用启动。

如果每个新建的池化连接都需要会话设置（例如 PostgreSQL 的 `search_path` 或 SQLite 的 `PRAGMA`），请在 `cfg.Database.Init` 或命名 `config.Connection` 的 `Init` 中列出这些语句：

```go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Database.Init = []string{"set search_path to app, public"}
}
```

要在命名连接上运行查询，请参阅[使用多个数据库](#using-more-than-one-database)。

> [!NOTE]
> 测试会忽略 `DB_CONNECTION`，因为 [`RefreshDatabase`](#testing) 会根据 `DATABASE_URL` 来命名其测试数据库。要在其他数据库上运行测试，请在该次运行中设置 `DATABASE_URL`，例如 `DATABASE_URL=mysql://root@127.0.0.1/laravel go test ./...`。

<a id="time-precision" name="time-precision"></a>
### 时间精度

默认情况下，每个数据库连接都以微秒精度（秒后的 6 位小数）存储时间，这与 PostgreSQL 和 MySQL 支持的最大精度相匹配。在查询写入 `time.Time` 之前，Laravel 会将其截断为该连接的精度，而不是交由数据库四舍五入；[Schema 构造器](/go/docs/0.x/schema#column-types)的时间列默认也使用相同的精度。这样一来，在 `date.Now(ctx)` 写入的行绝不会被向前舍入到未来时间，因此查询截至当前时间的记录总能找到它。

如果要改为存储整秒，或存储 `0` 到 `6` 位的任意精度，请在 `.env` 文件中设置 `DB_TIME_PRECISION`：

```ini
DB_TIME_PRECISION=0
```

对于命名连接，请在 `configure` 函数中设置 `config.Connection` 的 `TimePrecision` 字段，取值范围为 `time.Microsecond` 到 `time.Second`：

```go
cfg.Database.Connections = map[string]config.Connection{
	"legacy": {
		URL:           env.String("LEGACY_DATABASE_URL", ""),
		TimePrecision: time.Second,
	},
}
```

在数据库迁移中使用 `.Precision(n)` 自定义列时，请为其指定至少不低于连接精度的位数。精度低于其连接的列会导致数据库对传入值进行四舍五入而非截断，而精度更高的列仍然只会接收被截断到连接精度的值。

> [!NOTE]
> 如果你在已经运行过数据库迁移的应用中更改了 `DB_TIME_PRECISION`，请编写一个新的数据库迁移，使用 `.Precision(n).Change()` 更新现有的时间列。

<a id="driver-options" name="driver-options"></a>
### 驱动选项

你的数据库主机可能需要 TLS，或者你可能希望使用比默认值更短的连接超时时间。请使用你的驱动所读取的参数名，将此类设置放在 URL 的查询字符串中：

```ini
# PostgreSQL
DATABASE_URL=postgres://app:secret@db.internal/app?sslmode=require

# MySQL and MariaDB
DATABASE_URL=mysql://app:secret@db.internal/app?tls=true
```

PostgreSQL 接受与其 `psql` 工具相同的参数，例如 `sslmode` 和 `connect_timeout`。MySQL 和 MariaDB 接受 [Go MySQL 驱动的选项](https://github.com/go-sql-driver/mysql#parameters)，例如 `tls` 和 `timeout`。如果你的密码包含 `@`、`/` 或 `:` 等字符，请在 URL 中对其进行百分号编码，例如将 `p@ss` 写为 `p%40ss`。

<a id="running-queries" name="running-queries"></a>
## 运行查询

配置好连接后，你就可以使用 `db.Select`、`db.SelectOne` 和 `db.Exec` 运行查询。像往常一样编写 SQL，并在需要传值的位置放一个 `?`。Laravel 会将每个值作为查询参数进行绑定，因此传入的值永远不会造成 SQL 注入。下面这个处理器根据 URL 中的 ID 查找用户，并在不存在该用户时返回 `404` 响应：

```go
// handlers/users/users.go
package users

import (
	"go.laravel.com/db"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	id, err := r.PathInt("user")
	if err != nil {
		return web.Fail(err)
	}

	type userSummary struct {
		ID   int64  `json:"id"`
		Name string `json:"name"`
	}
	user, err := db.SelectOne[userSummary](r, "select id, name from users where id = ?", id)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(user)
}
```

`?` 适用于所有数据库。在 PostgreSQL 上，Laravel 会在发送查询前将占位符依次编号为 `$1`、`$2` 等，因此你在它的报错和日志中看到的会是这种形式。

第一个参数是携带你的应用的 `context.Context`，`db` 会通过它查找你的数据库。在处理器中请传入请求对象，这样当[请求结束](/go/docs/0.x/context#when-a-request-ends)时查询也会随之停止。位于处理器下层的代码则接收 `context.Context`，并使用它来运行查询：

```go
// orders/orders.go
package orders

import (
	"context"

	"go.laravel.com/db"
)

func Ship(ctx context.Context, id int64) error {
	_, err := db.Exec(ctx, "update orders set status = 'shipped' where id = ?", id)

	return err
}
```

处理器调用 `orders.Ship(r, id)`。控制台命令、队列任务、监听器和测试同样会接收携带应用的上下文（Context），因此它们也可以调用 `orders.Ship`。当调用方处于[事务](#transactions)中时，该函数中的查询会自动加入该事务。

<a id="running-a-select-query" name="running-a-select-query"></a>
### 运行 select 查询

要读取行数据，请在方括号中为 `db.Select` 指定行类型，它会返回包含所有行的切片。`db.SelectOne` 只返回第一行。每一行都会按列名扫描到结构体中，详见[将行映射到结构体](#mapping-rows-to-structs)：

```go
// users/users.go
package users

import (
	"context"

	"go.laravel.com/db"

	"app/models"
)

func Verified(ctx context.Context) ([]models.User, error) {
	return db.Select[models.User](ctx, "select * from users where email_verified_at is not null")
}
```

当查询只选择单个列时（例如每个用户的电子邮件地址或计数），每一行则会扫描到一个普通值中：

```go
emails, err := db.Select[string](ctx, "select email from users where name like ?", "T%")

count, err := db.SelectOne[int64](ctx, "select count(*) from users")
```

当没有行匹配时，`Select` 返回空切片，而 `SelectOne` 返回 `*db.NotFoundError`，该错误会返回 `404` 响应，详见[错误处理](#handling-errors)。（当你需要扫描到现有指针中时，例如在反射辅助函数中，`db.SelectInto` 和 `db.SelectOneInto` 接受指针目标。）

在 MySQL 或 MariaDB 上调用返回多个结果集的存储过程时（例如先返回客户详情，再返回其订单），请使用 `db.SelectSets`。它会将每个结果集扫描到参数列表中对应位置的切片中：

```go
var users []models.User
var orders []models.Order

err := db.SelectSets(ctx, []any{&users, &orders}, "call customer_summary(?)", 42)
```
<a id="running-insert-update-and-delete-statements" name="running-insert-update-and-delete-statements"></a>
### 执行 insert、update 和 delete 语句

使用 `Exec` 执行会修改数据行的语句。它会返回一个 `sql.Result`，其 `RowsAffected` 方法会返回该语句修改的行数：

```go
_, err := db.Exec(ctx, "insert into users (name, email) values (?, ?)", "Taylor", "taylor@example.com")
if err != nil {
	return err
}

result, err := db.Exec(ctx, "update users set votes = 100 where name = ?", "Taylor")
if err != nil {
	return err
}

updated, err := result.RowsAffected()
```

对于不返回任何结果的语句（例如 `drop table`），也使用 `Exec` 执行。若需获取新插入行的 ID，请参阅[返回插入的 ID](#returning-inserted-ids)。

若要在不进行预处理或绑定参数值的情况下，运行多条以分号分隔的语句，请使用 `db.Unprepared`：

```go
_, err := db.Unprepared(ctx, `
	create table audit_logs (id integer primary key, message text);
	create index audit_logs_message_index on audit_logs (message);
`)
```

> [!WARNING]
> 切勿将用户输入拼接或插值到 `db.Unprepared` 中。它会直接发送 SQL，而不会进行参数绑定。

<a id="binding-values" name="binding-values"></a>
### 绑定值

每个 `?` 按你传入的顺序绑定一个值。值可以是字符串、数字、`bool`、`time.Time`、`[]byte`，或指向这些类型的指针；而 `nil` 指针会绑定为 `NULL`：

```go
var nickname *string // nil, so the column becomes NULL

_, err := db.Exec(ctx, "update users set nickname = ? where id = ?", nickname, 42)
```

若要针对列表进行匹配（例如拥有多个角色中任意一个的用户），请将该切片包装在 `db.In` 中。它会在对应的 `?` 位置为每个元素绑定一个值：

```go
roles := []string{"admin", "editor"}

users, err := db.Select[models.User](ctx, "select * from users where role in (?)", db.In(roles))
```

由于 `in ()` 不是有效的 SQL，空切片会在不执行查询的情况下直接返回错误，因此当列表来自外部输入时请先检查是否为空。未使用 `db.In` 包装而直接传入切片时，它会被绑定为单个值，而大多数驱动都会拒绝这种用法。

<a id="inserting-many-rows" name="inserting-many-rows"></a>
#### 批量插入多行

若要在一条语句中插入一个切片（例如你正在导入的用户列表），请在 `values` 之后通过 `db.Rows` 传入该切片。`db.Rows` 会为每个元素生成一对括号括起来的行数据，按你指定的列顺序包含对应的值。每个元素既可以是一个结构体（其字段按[将行映射到结构体](#mapping-rows-to-structs)所述规则映射到列），也可以是一个 `db.Values`：

```go
type NewUser struct {
	Name  string
	Email string
}

users := []NewUser{
	{Name: "Taylor", Email: "taylor@example.com"},
	{Name: "Jess", Email: "jess@example.com"},
}

result, err := db.Exec(ctx, "insert into users (name, email) values ?", db.Rows(users, "name", "email"))
```

请将 `db.Rows` 对应的 `?` 直接放在 `values` 后面，不要在外面加括号。每一行的每一列都会占用一个参数；PostgreSQL 和 MySQL 在单次查询中最多允许 65,535 个参数，而 SQLite 允许 32,766 个。如果切片较大，请分批插入。

<a id="mapping-rows-to-structs" name="mapping-rows-to-structs"></a>
### 将行映射到结构体

大多数查询都会将行数据读取到你自己的结构体中。Laravel 会按字段名的蛇形命名（snake case）来匹配对应的列，因此 `CreatedAt` 会读取 `created_at`，`UserID` 会读取 `user_id`。使用 `db` 标签可以指定其他列名，而 `db:"-"` 则会跳过该字段。对于可能为 `NULL` 的列，请使用指针字段，当值为 `NULL` 时该指针为 `nil`：

```go
type Subscriber struct {
	ID          int64      `json:"id"`
	Email       string     `json:"email" db:"email_address"`
	Nickname    *string    `json:"nickname"`
	GitHubLogin string     `json:"github_login" db:"github_login"`
	ConfirmedAt *time.Time `json:"confirmed_at"`
	Unread      int        `json:"unread" db:"-"`
}

subscribers, err := db.Select[Subscriber](ctx, "select * from subscribers order by id")
```

请注意 Go 中在单词内部出现大写字母的命名：`GitHubLogin` 默认会读取 `git_hub_login`，除非通过标签指定为 `github_login`。`db` 和 `json` 标签相互独立，因此如果你需要将结构体作为 JSON 返回，就需要同时标注这两种标签。

映射过程会忽略多余的列。如果非指针字段遇到了 `NULL` 值，则会返回错误。当[模型](/go/docs/0.x/models)或[查询构造器](/go/docs/0.x/queries)查询读取所有列时，没有对应列的字段同样会报错，因此拼写错误的标签会触发 `db: subscribers has no column git_hub_login for Subscriber.GitHubLogin` 错误。对于不对应数据库列的字段，请像上面示例中的 `Unread` 那样为其标注 `db:"-"`。

当多个数据表共享一些列（例如 `created_at` 和 `updated_at`）时，你可以将这些字段放进一个单独的结构体并将其嵌入。被嵌入结构体的字段会像外层结构体直接声明的那样映射到对应的列：

```go
type Timestamps struct {
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}

type Post struct {
	ID    int64  `json:"id"`
	Title string `json:"title"`
	Timestamps
}
```

<a id="returning-inserted-ids" name="returning-inserted-ids"></a>
### 返回插入的 ID

执行插入操作后，你经常会需要新行的 ID，例如用于重定向到展示该记录的页面。查询构造器的 [`InsertGetID`](/go/docs/0.x/queries#inserts) 方法在所有数据库上都可以返回该 ID。在 PostgreSQL、SQLite 和 MariaDB 中使用原生 SQL 时，可以编写 `returning` 子句，并通过 `SelectOne` 读取该 ID：

```go
id, err := db.SelectOne[int64](ctx, "insert into users (name) values (?) returning id", "Taylor")
```

MySQL 不支持 `returning`。请使用 `Exec` 执行插入操作，并通过 `sql.Result` 的 `LastInsertId` 方法读取自增 ID，该方法适用于 MySQL、MariaDB 和 SQLite：

```go
result, err := db.Exec(ctx, "insert into users (name) values (?)", "Taylor")
if err != nil {
	return err
}

id, err := result.LastInsertId()
```

若要在插入、更新或删除操作中取回整行数据（包含数据库自动填充的默认值和键），请使用查询构造器的 `InsertReturning`、`UpdateReturning` 或 `DeleteReturning` 方法（PostgreSQL 和 SQLite 全部支持，MariaDB 支持插入和删除操作）。

<a id="json-columns-and-types-of-your-own" name="json-columns-and-types-of-your-own"></a>
### JSON 列与自定义类型

某些数据具有固定的结构，但并不适合拆分为独立的列，例如用户的通知偏好设置。你可以将其存储在 `json` 列中，并将对应的字段声明为包含目标 Go 类型的 `db.JSON`：

```go
import "go.laravel.com/db"

type Preferences struct {
	Theme         string `json:"theme"`
	Notifications bool   `json:"notifications"`
}

type User struct {
	ID          int64                 `json:"id"`
	Roles       db.JSON[[]string]     `json:"roles"`
	Preferences *db.JSON[Preferences] `json:"preferences"`
}
```

与标准库中的 `sql.Null` 类似，`db.JSON` 将其实际值保存在 `V` 字段中。你可以使用 `db.NewJSON` 包装值，像绑定字符串或数字一样在查询中绑定它们，并在行数据扫描完成后读取 `V`：

```go
preferences := db.NewJSON(Preferences{Theme: "dark", Notifications: true})

_, err := db.Exec(ctx, "update users set preferences = ? where id = ?", preferences, 42)

user, err := db.SelectOne[User](ctx, "select id, roles, preferences from users where id = ?", 42)

theme := user.Preferences.V.Theme
```

对于可空列，请将字段声明为指针类型（例如 `*db.JSON[Preferences]`），当列值为 `NULL` 时该指针为 `nil`。当你将用户结构体作为 JSON 返回时，`db.JSON` 字段会直接编码为它所持有的值（例如 `"roles": ["admin", "billing"]`），而不是编码为带有 `V` 键的对象。若要按 JSON 文档内部的键进行过滤（例如筛选所有主题为深色的用户），请参阅查询构造器文档中的 [JSON 列](/go/docs/0.x/queries#json-columns)一节。

如果需要自定义类型转换（例如以 `#ff2d20` 这样的文本形式存储品牌颜色），请为你的类型实现一个用于返回写入值的 `Value` 方法和一个用于读回列值的 `Scan` 方法。它们对应标准库中的 `driver.Valuer` 和 `sql.Scanner` 接口：

```go
import (
	"database/sql/driver"
	"fmt"
)

type Color struct {
	R, G, B uint8
}

func (c Color) Value() (driver.Value, error) {
	return fmt.Sprintf("#%02x%02x%02x", c.R, c.G, c.B), nil
}

func (c *Color) Scan(src any) error {
	var text string
	switch src := src.(type) {
	case string:
		text = src
	case []byte:
		text = string(src)
	default:
		return fmt.Errorf("color: can't scan a %T", src)
	}

	_, err := fmt.Sscanf(text, "#%02x%02x%02x", &c.R, &c.G, &c.B)

	return err
}
```

`Scan` 同时接受字符串和字节切片，因为部分驱动会将文本列作为字符串返回，而另一部分驱动则作为字节切片返回。

<a id="enums-uuids-and-ip-addresses" name="enums-uuids-and-ip-addresses"></a>
### 枚举、UUID 和 IP 地址

若要存储少数几个固定值之一（例如文章的状态），可以定义一个字符串类型，并为每个可选值声明常量。字符串类型会直接以其所持有的字符串形式进行绑定和扫描，因此不需要实现任何额外方法：

```go
type Status string

const (
	Draft     Status = "draft"
	Published Status = "published"
)

_, err := db.Exec(ctx, "update posts set status = ? where id = ?", Published, 42)
```

对于 UUID，请使用标准库的 `uuid.UUID`，对于 IP 地址，请使用 `netip.Addr`。在所有数据库上，Laravel 都会将它们以文本形式（例如 `203.0.113.7`）写入，并将该文本读回对应的类型中。表结构构造器的 [`UUID` 和 `IPAddress` 列](/go/docs/0.x/schema#column-types)正用于存储这些文本：

```go
import (
	"context"
	"net/netip"
	"uuid"

	"go.laravel.com/db"
)

func RecordLogin(ctx context.Context, userID int64, ip netip.Addr) error {
	_, err := db.Exec(ctx,
		"insert into logins (id, user_id, ip_address) values (?, ?, ?)",
		uuid.NewV7(), userID, ip,
	)

	return err
}
```

任何同时实现了 `MarshalText` 和 `UnmarshalText` 方法的自定义类型同样会以文本形式写入和读取，除非它是字符串、数字或布尔类型，或者已经实现了 `Value` 和 `Scan` 方法。读取 `UnmarshalText` 拒绝接受的值时会返回错误。可空列需要使用指针字段，例如 `*netip.Addr`。

<a id="dates-times-and-decimals" name="dates-times-and-decimals"></a>
### 日期、时间与小数

使用 `time.Time` 存储具体时刻（例如订单支付时间），使用 [`date.Date`](/go/docs/0.x/time#calendar-dates) 存储不含一天中具体时间的日历日期（例如订单发货日期）。可空列需要使用指针字段，例如 `*time.Time`：

```go
import (
	"context"
	"time"

	"go.laravel.com/date"
	"go.laravel.com/db"
)

type Order struct {
	ID      int64      `json:"id"`
	ShipsOn date.Date  `json:"ships_on"`
	PaidAt  *time.Time `json:"paid_at"`
}

func MarkPaid(ctx context.Context, id int64) (Order, error) {
	_, err := db.Exec(ctx, "update orders set paid_at = ? where id = ?", date.Now(ctx), id)
	if err != nil {
		return Order{}, err
	}

	return db.SelectOne[Order](ctx, "select id, ships_on, paid_at from orders where id = ?", id)
}
```

| Go 类型 | 存储内容 | PostgreSQL | MySQL | SQLite |
| --- | --- | --- | --- | --- |
| `date.Date` | 日历日期 | `date` | `DATE` | 文本 |
| `time.Time` | 具体时刻 | `timestamptz` 或 `timestamp` | `TIMESTAMP` 或 `DATETIME` | 文本 |

无论 `time.Time` 原本的时区（location）是什么，Laravel 都会将其以 UTC 写入，并以 UTC 读回；因此即使部分数据库的时间戳列本身不带时区信息，`time.Time` 字段依然可以在所有数据库上正确读取表结构构造器的 `Timestamps()` 列。

对于价格或账户余额等需要精确计算的小数，请使用 `numeric.Decimal` 而非 `float64`，因为浮点数存在舍入误差：`0.1 + 0.2` 的结果是 `0.30000000000000004`。例如，以下函数将运费加到订单总额中：

```go
import (
	"context"

	"go.laravel.com/db"
	"go.laravel.com/numeric"
)

func AddShipping(ctx context.Context, id int64) error {
	total, err := db.SelectOne[numeric.Decimal](ctx, "select total from orders where id = ?", id)
	if err != nil {
		return err
	}

	total = total.Add(numeric.MustParse("4.99"))
	_, err = db.Exec(ctx, "update orders set total = ? where id = ?", total, id)

	return err
}
```

`Add`、`Sub` 和 `Mul` 运算是精确的，而 `Div` 和 `Round` 会按远离零的四舍五入规则舍入到你指定的小数位数。请使用 `Cmp` 或 `Equal` 比较小数，而不是使用 `==`，因为 `==` 可能会将两个相等的金额（例如 `1.5` 和 `1.50`）判定为不相等。对于可空列，请使用 `*numeric.Decimal` 字段。`Decimal` 会编码为 JSON 字符串（例如 `"149.99"`），从而确保 JavaScript 客户端保留每一位数字。

`Decimal` 映射到 `decimal` 列，该列可通过表结构构造器的 `table.Decimal` 创建。请使用 `numeric.Parse` 从文本而非浮点数解析小数，以保留每一位有效数字。由于 SQLite 没有精确的小数类型，它会将 `decimal` 列的小数部分存储为浮点数（大约保留 15 位有效数字），因此在 SQLite 上存储更高精度的小数时请使用文本列。

<a id="streaming-results" name="streaming-results"></a>
### 流式读取结果

`Select` 会一次性将所有匹配的行加载到内存中，这在处理大型数据表（例如完整的订阅者列表）时可能会耗尽内存。若要逐行处理数据，请遍历 `db.Cursor`，它会在数据库返回数据时将每一行扫描到你指定的类型中：

```go
for subscriber, err := range db.Cursor[Subscriber](ctx, "select * from subscribers order by id") {
	if err != nil {
		return err
	}

	// Send the newsletter...
}
```

游标在循环结束前会一直占用连接池中的一个连接，因此请避免在循环内部执行耗时操作。若需要在遍历的同时更新行数据，请使用查询构造器的 [`LazyByID`](/go/docs/0.x/queries#chunking-and-streaming) 方法，它会每次分页读取一批数据行。

<a id="handling-errors" name="handling-errors"></a>
### 错误处理

执行失败的查询会返回 `*db.QueryError`，因此从处理器中将其传递给 `web.Fail` 会生成 `500` 响应并上报该错误。错误消息包含数据库错误信息和 SQL 语句，但不包含绑定的参数值，从而避免密码和令牌等敏感信息泄露到日志中。

以下两种失败情况通常需要返回不同于 `500` 的响应：

- 当 `SelectOne` 未找到任何行时，它会返回 `*db.NotFoundError`，该错误会自动响应 `404`，因此用于展示单条记录的处理器无需自行检查。若需要自己处理行不存在的情况，请检查 `db.IsNotFound(err)`，它会同时匹配 `*db.NotFoundError` 和 `sql.ErrNoRows`。
- 当写入操作违反唯一索引（例如使用相同的电子邮箱创建第二个账户）时，`db.IsUniqueViolation(err)` 会将其报告出来。

例如，以下处理器用于将电子邮箱订阅到简报中。当该邮箱已经订阅时，它会向用户显示验证错误，而不是返回 `500`：

```go
// handlers/subscribers/subscribers.go
package subscribers

import (
	"go.laravel.com/db"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type Subscribe struct {
	Email string `json:"email"`
}

func (f *Subscribe) Rules() validation.Rules {
	return validation.For(f, rule.Field(&f.Email, rule.Required, rule.Email))
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[Subscribe]()
	if err != nil {
		return web.Fail(err)
	}

	_, err = db.Exec(r, "insert into subscribers (email_address) values (?)", form.Email)
	if db.IsUniqueViolation(err) {
		return web.Invalid("email", "That email address is already subscribed.")
	}
	if err != nil {
		return web.Fail(err)
	}

	return web.Back().With("status", "You're subscribed!")
}
```

为了在 PostgreSQL、MySQL、MariaDB 和 SQLite 之间统一归类其他常见的数据库错误，`db.FailureOf(err)` 会返回对应的失败类型：

| 失败类型 | 匹配情况 |
| --- | --- |
| `db.UniqueViolation` | 违反唯一约束或主键约束 |
| `db.ForeignKeyViolation` | 违反外键约束 |
| `db.CheckViolation` | 违反[检查约束](/go/docs/0.x/schema#check-constraints) |
| `db.Deadlock`, `db.LockTimeout` | 被数据库取消的事务，或因等待锁超时而放弃的语句 |
| `db.ConnectionFailure`, `db.MissingDatabase` | 无法建立的连接，或不存在的数据库 |
| `db.LostConnection` | 连接中断、服务器重启，或主节点故障转移后不再接受写入 |
| `db.InvalidValue` | 列类型无法容纳的值 |
<a id="transactions" name="transactions"></a>
## 事务

在两个账户之间转账时，两次更新必须同时成功或同时失败。使用 `db.Transaction` 在数据库事务中运行函数。当函数返回 `nil` 时，Laravel 会提交事务；当函数返回错误或发生 panic 时，则会回滚事务。该函数会接收一个处于事务中的上下文（Context），你通过它执行的每一条查询都会加入该事务：

```go
// accounts/accounts.go
package accounts

import (
	"context"

	"go.laravel.com/db"
)

func Transfer(ctx context.Context, from, to, amount int64) error {
	return db.Transaction(ctx, func(ctx context.Context) error {
		_, err := db.Exec(ctx, "update accounts set balance = balance - ? where id = ?", amount, from)
		if err != nil {
			return err
		}

		_, err = db.Exec(ctx, "update accounts set balance = balance + ? where id = ?", amount, to)

		return err
	})
}
```

`Transaction` 会原样返回函数的错误，因此内部的 `*db.NotFoundError` 仍然会响应 `404`，`errors.Is` 也依然能匹配你自己的错误。当事务需要返回一个值时，可以使用 `db.TransactionValue`（或 `db.TransactionValueWithAttempts`），这样就无需在闭包外部预先声明变量：

```go
order, err := db.TransactionValue(r, func(ctx context.Context) (models.Order, error) {
	return createOrder(ctx, form)
})
```

要在命名连接上运行事务，请将 [`db.Connection`](#using-more-than-one-database) 返回的上下文传给 `Transaction` 或 `TransactionValue`。

在函数内部，所有使用该上下文运行的操作都会加入该事务：原始查询、[查询构造器](/go/docs/0.x/queries)、[模型](/go/docs/0.x/models)写入及其钩子、[模型工厂](/go/docs/0.x/factories)、[`Unique` 和 `Exists`](/go/docs/0.x/validation#database-records) 验证规则，以及你传入该上下文的任何自定义函数。当缓存位于同一个数据库中时，对[数据库缓存存储](/go/docs/0.x/cache#the-database-store)的写入也会加入其中。

使用已经处于事务中的上下文调用 `db.Transaction` 会创建一个保存点（savepoint）。当内层函数失败时，只有它的写入会被回滚，而外层事务会继续执行。因此，像 `accounts.Transfer` 这样的函数可以用 `db.Transaction` 包裹自身的写入操作，无论调用方是否已经处于事务中，它的行为都完全一致。

有少数查询在事务内部的行为会有所不同：

- 你自行启动的 goroutine 如果在 `Transaction` 返回之后执行查询，会因 `db.ErrTransactionEnded` 而失败，因为此时事务已经结束。请在函数内部等待该工作完成，或者向该 goroutine 传入 `db.Outside(ctx)`。
- 若要写入必须在回滚后仍保留的数据（例如一次失败的支付尝试记录），请使用 `db.Outside(ctx)` 来执行，它会返回一个上下文副本，通过该副本执行的查询会在事务之外运行。在每次只允许一个事务进行写入的 SQLite 上，请在事务开始前或结束后执行这类写入，因为它们会等待事务的锁。
- 在 [`db.Cursor`](#streaming-results) 循环内部执行查询会因 `db.ErrCursorOpen` 而失败，因为游标占用着事务的连接。请先使用 `Select` 读取行数据。
- MySQL 和 MariaDB 在执行修改表的语句（例如 `create table`）时会自动提交事务，因此请避免在事务中进行表结构变更。

<a id="handling-deadlocks" name="handling-deadlocks"></a>
### 处理死锁

在高并发场景下，两个事务可能会发生死锁，数据库会取消其中一个。当发生死锁或锁等待超时时，`TransactionWithAttempts` 会重新运行该函数，最多尝试你指定的总次数：

```go
err := db.TransactionWithAttempts(ctx, 3, func(ctx context.Context) error {
	_, err := db.Exec(ctx, "update accounts set balance = balance + 1 where id = ?", 42)

	return err
})
```

其他错误（例如唯一性约束冲突）不会触发重试。请勿将不能重复执行的副作用（如发送电子邮件）放在该函数内，而是改用 [`AfterCommit`](#after-commit-work) 将它们延后到事务提交后再执行。

<a id="after-commit-work" name="after-commit-work"></a>
### 事务提交后的工作

有些工作只能在相关数据提交后才能执行，例如发送订单收据邮件。`db.AfterCommit` 允许你在事务内的任意位置注册此类工作，而无需四处传递事务对象。下面的函数会记录订单，并在订单提交后发送收据：

```go
import (
	"context"

	"go.laravel.com/db"

	"app/store"
)

func PlaceOrder(ctx context.Context, email string, total int64) error {
	_, err := db.Exec(ctx, "insert into orders (email, total) values (?, ?)", email, total)
	if err != nil {
		return err
	}

	return db.AfterCommit(ctx, func(ctx context.Context) error {
		return store.SendReceipt(ctx, email, total)
	})
}

err := db.Transaction(ctx, func(ctx context.Context) error {
	return PlaceOrder(ctx, "taylor@example.com", 4999)
})
```

这里的 `app/store` 代表你自己的包。当没有活动事务时，该函数会立即运行。如果事务回滚，Laravel 会将其丢弃。在保存点内部调用时，该函数会等到最外层事务提交后才执行。

如果暂存的函数执行失败，数据此时已经提交，调用方也无法撤回任何操作。`Transaction` 会将该错误作为 `*db.AfterCommitError` 进行[报告](/go/docs/0.x/errors#reporting-and-carrying-on)并返回 `nil`，而排在失败函数之后的其余暂存函数将不会运行。

暂存的函数保存在内存中，因此如果进程在它们运行前终止，这些函数就会丢失。对于需要持久化的后续工作，请改用[分发队列任务](/go/docs/0.x/queues#jobs-and-database-transactions)。使用处于事务中的上下文分发的任务和[事件](/go/docs/0.x/events#database-transactions)会自动等待事务提交。

<a id="managing-a-transaction-yourself" name="managing-a-transaction-yourself"></a>
### 手动管理事务

`db.Transaction` 会自动为你处理提交与回滚，适合大多数代码场景。当你需要自行决定何时提交或回滚时，可以在 `db.From` 返回的 `*db.DB` 上调用 `Begin`，然后在 `Begin` 返回的事务上调用 `Commit` 或 `Rollback`。对已提交的事务执行回滚不会产生任何效果，因此在 `Begin` 之后立即 `defer` 调用 `Rollback`，任何提前返回都会自动回滚事务：

```go
tx, err := db.From(ctx).Begin(ctx)
if err != nil {
	return err
}
defer tx.Rollback(ctx)

if _, err := tx.Exec(ctx, "insert into notes (body) values ('Keep this note')"); err != nil {
	return err
}

savepoint, err := tx.Begin(ctx)
if err != nil {
	return err
}

if _, err := savepoint.Exec(ctx, "insert into notes (body) values ('Discard this note')"); err != nil {
	return err
}
if err := savepoint.Rollback(ctx); err != nil {
	return err
}

return tx.Commit(ctx)
```

如示例所示，在事务上调用 `Begin` 会创建一个保存点。只有当你向查询构造器和模型传入 `tx.Context(ctx)`（它会返回一个在 `tx` 上运行查询的上下文副本）时，它们才会加入该事务。

<a id="concurrent-work-in-a-transaction" name="concurrent-work-in-a-transaction"></a>
### 事务中的并发操作

有时事务内部的工作可以拆分为彼此互不依赖的多个部分，例如在调用仓库服务的同时为订单中的每件商品预留库存。事务运行在单个连接上，该连接一次只能执行一条查询，因此各部分的查询会轮流执行，而它们的其他工作则可以同时进行。嵌套的 `db.Transaction` 会一直持有该连接直到结束，从而防止其他部分的写入落入其保存点内。要在你自己创建的 goroutine 中运行这些部分，请为每个 goroutine 传入 `db.Concurrent(ctx)`，这会将其查询标记为需要等待其他操作完成的工作：

```go
// orders/orders.go
package orders

import (
	"context"
	"errors"
	"sync"

	"go.laravel.com/db"

	"app/inventory"
	"app/models"
)

func Reserve(ctx context.Context, items []models.OrderItem) error {
	return db.Transaction(ctx, func(ctx context.Context) error {
		var wg sync.WaitGroup
		errs := make([]error, len(items))
		for i, item := range items {
			wg.Go(func() {
				errs[i] = inventory.Reserve(db.Concurrent(ctx), item)
			})
		}
		wg.Wait()

		return errors.Join(errs...)
	})
}
```

这里的 `app/inventory` 代表你自己的包，其中的 `Reserve` 会运行自身的查询和嵌套事务。[`task`](/go/docs/0.x/tasks#tasks-in-a-transaction) 包中的函数（例如 `task.Run`）会自动为每个函数传入一个 `db.Concurrent` 上下文。

当另一个 goroutine 的嵌套事务处于打开状态时，未使用 `db.Concurrent` 的 goroutine 会因 `db.ErrSavepointOpen` 而失败。在嵌套的 `db.Transaction` 内部，请使用内层函数接收到的 `ctx` 执行查询，因为使用外层函数的 `ctx` 执行查询也会报同样的错误。

<a id="using-more-than-one-database" name="using-more-than-one-database"></a>
## 使用多个数据库

`db.Select`、`db.Exec` 以及其他方法默认在主数据库上运行。要在[命名连接](#defining-more-connections)上执行查询，请将上下文和连接名称传给 `db.Connection`。它会返回一个上下文副本，通过该副本执行的查询都会在该连接上运行，因此只要将此上下文传给原始 SQL、[查询构造器](/go/docs/0.x/queries)、[模型](/go/docs/0.x/models)和事务，它们都会在该连接上执行：

```go
func Totals(r *web.Request) *web.Response {
	type regionTotal struct {
		Region string `json:"region"`
		Total  int64  `json:"total"`
	}

	reporting := db.Connection(r, "reporting")

	totals, err := db.Select[regionTotal](
		reporting,
		"select region, sum(total) as total from sales group by region",
	)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(totals)
}
```

如果传入的名称不在 `cfg.Database.Connections` 中，程序会触发 panic 并列出可用的连接名称，因为拼写错误属于代码中的失误，而非请求本身的问题。要在命名连接上运行[数据库迁移](/go/docs/0.x/migrations#choosing-a-connection)，请将连接名称传给 `migrate --database`。

由于 Laravel 不会在不同数据库引擎之间转换原始 SQL，你在编写特定于数据库的 SQL 时可以检查连接的 `Dialect`。例如，PostgreSQL 的 `like` 区分大小写，因此在其中按名称搜索应使用 `ilike`：

```go
query := "select * from users where name like ?"
if db.From(ctx).Dialect() == db.Postgres {
	query = "select * from users where name ilike ?"
}

users, err := db.Select[models.User](ctx, query, "tay%")
```

可用的方言包括 `db.Postgres`、`db.MySQL`、`db.MariaDB` 和 `db.SQLite`。

<a id="opening-databases-at-runtime" name="opening-databases-at-runtime"></a>
### 在运行时打开数据库

有些应用会为每个客户分配独立的数据库，并将各客户的数据库 URL 存储在数据表而非配置文件中。可以使用 `db.Open` 打开此类数据库，它接收数据库 URL 以及可供选择的驱动列表。`*db.DB` 的 `Context` 方法会返回一个上下文副本，通过该副本执行的查询都会在该数据库上运行：

```go
conn, err := db.Open(db.Config{URL: customer.DatabaseURL, MaxConnections: 5}, postgres.Driver)
if err != nil {
	return err
}

ctx = conn.Context(ctx)

unpaid, err := db.Table("invoices").WhereEq("paid", false).Count(ctx)
```

`*db.DB` 是一个连接池，`db.Open` 直到第一次执行查询时才会实际建立连接。请为每位客户只打开一次数据库（例如在你的某个[服务](/go/docs/0.x/services)中使用互斥锁保护的 map 来保存）并加以复用，因为为每个请求都重新打开一次会导致连接一直保持开启状态。当不再需要某个 `*db.DB` 时，请调用其 `Close` 方法关闭连接池。

<a id="read-and-write-connections" name="read-and-write-connections"></a>
## 读写分离连接

随着流量的增长，你可能希望将 `select` 语句发送到只读副本，而将所有写入操作发送到主数据库。只需在 `DB_READ_HOSTS` 中列出副本主机即可：

```ini
DATABASE_URL=postgres://app:secret@primary.internal/app
DB_READ_HOSTS=replica-1.internal,replica-2.internal:5433
DB_STICKY=true
```

每个副本都会使用 `DATABASE_URL` 中的凭据、数据库名和连接选项进行连接，仅替换主机部分。未指定端口的主机（例如 `replica-1.internal`）会使用 `DATABASE_URL` 的端口。Laravel 会在每次执行 select 查询时随机选择一个副本。

有时副本需要拥有自己的凭据（例如只读用户）或不同的数据库名。对于这类副本，请直接列出其完整 URL 而非仅主机名，Laravel 会按原样使用该 URL。你可以在同一个列表中混合使用这两种形式：

```ini
DATABASE_URL=postgres://app:secret@primary.internal/app
DB_READ_HOSTS=replica-1.internal,postgres://reader:secret@replica-2.internal/app
```

如果你的服务商为主库提供了独立 URL（例如在故障转移时会切换到新主库的写入端点），请将其配置在 `DB_WRITE_URL` 中。此后写入操作和事务都会使用 `DB_WRITE_URL`，而仅配置主机名的副本仍会沿用 `DATABASE_URL` 的凭据、数据库名和选项：

```ini
DATABASE_URL=postgres://app:secret@db.internal/app
DB_WRITE_URL=postgres://app:secret@writer.db.internal/app
DB_READ_HOSTS=reader-1.db.internal,reader-2.db.internal
```

同一个连接上的所有 URL 必须使用相同的数据库驱动，因此不能将 PostgreSQL 写入库与 MySQL 只读副本混用。对于命名连接，请改设其 `config.Connection` 中的 `WriteURL`、`ReadHosts` 和 `Sticky` 字段。

事务之外的 select 查询会从副本读取数据，除非它使用 `LockForUpdate` 或 `SharedLock` 对行加锁。其他所有语句以及事务中的所有查询都会使用主库：若设置了 `DB_WRITE_URL` 则使用它，否则使用 `DATABASE_URL`。原始查询、查询构造器和模型均遵循这些规则。

只读副本可能会短暂滞后于主库。将 `DB_STICKY` 设为 `true` 后，一旦某个请求、队列任务或控制台命令向连接执行了写入，该连接后续的读取操作都会路由到主库，从而确保始终能读到自己刚写入的数据。若要强制单条查询在主库上执行（例如读取另一个请求刚刚写入的行），请在 `db.Writer(r)` 上运行该查询：

```go
post, err := db.Table("posts").On(db.Writer(r)).Find[models.Post](r, id)
```

若要在当前请求的剩余生命周期内将所有读取都发送到主库，请传入该请求调用 `db.ReadFromWriter`：

```go
db.ReadFromWriter(r)
```
<a id="preventing-stale-reads-across-requests" name="preventing-stale-reads-across-requests"></a>
### 防止跨请求读取到过期数据

当用户编辑了一篇文章并由浏览器重新加载时，只读副本可能仍保留着旧标题。为了让副本有时间同步追赶，请将 `PreventStaleDatabaseReads` 追加到 `bootstrap/app.go` 中的 `web` 中间件组里：

```go
import (
	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/middleware"
)

Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Web.Append(middleware.PreventStaleDatabaseReads{})
},
```

当一个请求向默认数据库连接写入数据并结束后，在接下来的两秒内，同一会话中的后续请求将从该连接的主库读取数据。其他连接上的读取操作以及来自其他会话的请求则维持其常规路由。如果发起写入的当前请求内的读取操作也应当使用主库，请保持 `DB_STICKY=true`。

如果副本通常需要更长的时间来同步追赶，可以使用 `middleware.PreventStaleDatabaseReads{Window: 5 * time.Second}` 设置更长的时间窗口。该中间件必须在[会话启动](/go/docs/0.x/session#interacting-with-the-session)之后运行，并且需要同时应用于执行写入的路由和执行读取的路由。

<a id="logging-queries" name="logging-queries"></a>
## 记录查询日志

要在开发期间查看应用程序运行的每条查询，请将 `LOG_LEVEL` 设置为 `debug`：

```ini
LOG_LEVEL=debug
```

随后，Laravel 会[记录](/go/docs/0.x/logging)每条查询的 SQL 语句及其耗时，同时省略绑定参数值。由处理器运行的查询会携带该请求的 ID，因此你可以找出单个请求所发起的所有查询：

```text
time=2026-11-10T14:03:27.512Z level=DEBUG msg=query sql="select * from users where id = $1" duration_ms=0.42 dialect=postgres request_id=6f1c0a9d2b3e4f5a8c7d9e0f1a2b3c4d
```

<a id="listening-for-queries" name="listening-for-queries"></a>
## 监听查询

要对应用程序运行的每条查询执行相应操作（例如上报慢查询），请在 `bootstrap/app.go` 中为你的选项配置 `QueryListener`：

```go
// bootstrap/app.go
package bootstrap

import (
	"context"
	"log/slog"
	"time"

	laravel "go.laravel.com"
	"go.laravel.com/db"
)

func Options() laravel.Options {
	return laravel.Options{
		// ...
		QueryListener: func(ctx context.Context, q db.ExecutedQuery) {
			if q.Duration > 500*time.Millisecond {
				slog.WarnContext(
					ctx,
					"slow query",
					"connection", q.Connection,
					"sql", q.SQL,
					"duration", q.Duration,
				)
			}
		},
	}
}
```

Laravel 会在所有连接上的每次成功查询后调用该监听器，包括[事务](#transactions)的开启、提交、回滚以及保存点。监听器接收执行该查询的上下文（Context）以及一个 `db.ExecutedQuery`，后者公开了 `SQL`、`Duration`、`Dialect` 和 `Connection`（例如 `default` 或 `reporting`）。SQL 会保留占位符但不包含绑定参数值，从而避免密码和令牌进入你的日志。监听器会在查询返回之前运行（对于返回行数据的查询，则在行关闭后运行），因此请确保其执行迅速。对于你使用 `db.Open` 手动打开的连接，请设置其 `db.Config` 中的 `Listener` 字段。

<a id="using-databasesql-directly" name="using-databasesql-directly"></a>
## 直接使用 database/sql

当你需要使用 Laravel 未封装的功能时，可以直接调用 `database/sql` 自身的方法。`*db.DB` 提供了 `ExecContext`、`QueryContext`、`QueryRowContext` 和 `PrepareContext`，因此你可以将其传递给调用这些方法的库，例如由 [sqlc](https://sqlc.dev) 生成的代码。`db.From` 会返回上下文（Context）中的 `*db.DB`。在 `db.Transaction` 内部，该 `*db.DB` 即为当前事务，因此该库执行的查询也会加入该事务：

```go
// sqlc generated the queries package from your SQL.
post, err := queries.New(db.From(r)).FindPost(r, id)
```

这些方法会将编写好的 SQL 原样发送给驱动，因此查询需要使用驱动自身的占位符：PostgreSQL 中为 `$1`、`$2` 等，MySQL 和 SQLite 中为 `?`。未找到记录时返回的是 `sql.ErrNoRows` 而非 `*db.NotFoundError`，因此当你需要处理该情况时，请使用 `errors.Is` 进行检查并返回 `web.Abort(http.StatusNotFound)`。

如果某个库需要原生的 `*sql.DB`，可以使用 `Pool` 方法获取底层的连接池实例。通过该 `*sql.DB` 执行的查询会跳过 Laravel 的查询监听器，且绝不会加入事务——即使你是在事务上调用 `Pool` 也是如此。

<a id="testing" name="testing"></a>
## 测试

涉及数据库的测试需要有可供查询的数据表，并且每次测试都应处于干净的初始状态。新建的应用程序会在 `tests/tests.go` 中传入 [`laraveltest.RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database)，这样每个测试都会在你的数据库旁获得一个独立数据库（例如 `laravel_test_1`），该数据库由你的[数据库迁移](/go/docs/0.x/migrations)构建而成，并在一个事务中运行，测试结束时事务会自动回滚。测试发起的请求以及你通过 `client.Context()` 调用的代码都会在该事务中运行。有关测试中数据库断言、数据填充和刷新数据库的完整概览，请参阅测试指南中关于[测试数据库](/go/docs/0.x/testing#testing-the-database)的章节。
