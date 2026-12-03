# 数据库：快速入门

- [简介](#introduction)
    - [配置](#configuration)
    - [读写连接](#read-and-write-connections)
    - [PostgreSQL 连接池](#pooled-postgresql-connections)
- [运行 SQL 查询](#running-queries)
    - [使用多个数据库连接](#using-multiple-database-connections)
    - [在 Vitess 上运行分析查询](#running-analytical-queries-on-vitess)
    - [监听查询事件](#listening-for-query-events)
    - [监控累计查询时间](#monitoring-cumulative-query-time)
- [数据库事务](#database-transactions)
- [连接到数据库 CLI](#connecting-to-the-database-cli)
- [检查数据库](#inspecting-your-databases)
- [监控数据库](#monitoring-your-databases)

<a id="introduction" name="introduction"></a>
## 简介

几乎每一个现代 Web 应用程序都会与数据库进行交互。Laravel 通过原生 SQL、[流畅的查询构造器](/php/docs/13.x/queries)以及 [Eloquent ORM](/php/docs/13.x/eloquent)，使跨多种受支持数据库的交互变得极其简单。目前，Laravel 为五种数据库提供第一方支持：

<div class="content-list" markdown="1">

- MariaDB 10.3+（[版本策略](https://mariadb.org/about/#maintenance-policy)）
- MySQL 5.7+（[版本策略](https://en.wikipedia.org/wiki/MySQL#Release_history)）
- PostgreSQL 10.0+（[版本策略](https://www.postgresql.org/support/versioning/)）
- SQLite 3.26.0+
- SQL Server 2017+（[版本策略](https://docs.microsoft.com/en-us/lifecycle/products/?products=sql-server)）

</div>

此外，MongoDB 通过 `mongodb/laravel-mongodb` 扩展包提供支持，该扩展包由 MongoDB 官方维护。有关更多信息，请查阅 [Laravel MongoDB](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/) 文档。

<a id="configuration" name="configuration"></a>
### 配置

Laravel 数据库服务的配置位于应用程序的 `config/database.php` 配置文件中。在该文件中，你可以定义所有的数据库连接，并指定默认应使用哪个连接。此文件中的大多数配置选项都由应用程序环境变量的值驱动。该文件中提供了 Laravel 所支持的大多数数据库系统的配置示例。

默认情况下，Laravel 的示例[环境配置](/php/docs/13.x/configuration#environment-configuration)已可与 [Laravel Sail](/php/docs/13.x/sail) 配合使用，Laravel Sail 是一个用于在本地计算机上开发 Laravel 应用程序的 Docker 配置。不过，你可以根据本地数据库的需要自由修改数据库配置。

<a id="sqlite-configuration" name="sqlite-configuration"></a>
#### SQLite 配置

SQLite 数据库包含在文件系统上的单个文件中。你可以在终端中使用 `touch` 命令创建一个新的 SQLite 数据库：`touch database/database.sqlite`。创建数据库后，你可以通过将数据库的绝对路径放入 `DB_DATABASE` 环境变量中，轻松地将环境变量配置为指向该数据库：

```ini
DB_CONNECTION=sqlite
DB_DATABASE=/absolute/path/to/database.sqlite
```

默认情况下，SQLite 连接会启用外键约束。如果你想禁用它们，应将 `DB_FOREIGN_KEYS` 环境变量设置为 `false`：

```ini
DB_FOREIGN_KEYS=false
```

> [!NOTE]
> 如果你使用 [Laravel 安装器](/php/docs/13.x/installation#creating-a-laravel-project)创建 Laravel 应用程序并选择 SQLite 作为数据库，Laravel 将自动创建一个 `database/database.sqlite` 文件并为你运行默认的[数据库迁移](/php/docs/13.x/migrations)。

<a id="mssql-configuration" name="mssql-configuration"></a>
#### Microsoft SQL Server 配置

要使用 Microsoft SQL Server 数据库，你应确保已安装 `sqlsrv` 和 `pdo_sqlsrv` PHP 扩展，以及它们可能需要的任何依赖项（例如 Microsoft SQL ODBC 驱动程序）。

<a id="configuration-using-urls" name="configuration-using-urls"></a>
#### 使用 URL 进行配置

通常，数据库连接是使用多个配置值进行配置的，例如 `host`、`database`、`username`、`password` 等。这些配置值中的每一个都有其对应的环境变量。这意味着在生产服务器上配置数据库连接信息时，你需要管理多个环境变量。

一些托管数据库提供商（例如 AWS 和 Heroku）提供了单个数据库“URL”，在单个字符串中包含了数据库的所有连接信息。一个数据库 URL 示例可能如下所示：

```html
mysql://root:password@127.0.0.1/forge?charset=UTF-8
```

这些 URL 通常遵循标准的模式约定：

```html
driver://username:password@host:port/database?options
```

为方便起见，Laravel 支持使用这些 URL 作为通过多个配置选项配置数据库的替代方案。如果存在 `url`（或对应的 `DB_URL` 环境变量）配置选项，它将用于提取数据库连接和凭据信息。

<a id="read-and-write-connections" name="read-and-write-connections"></a>
### 读写连接

有时你可能希望使用一个数据库连接来执行 SELECT 语句，而使用另一个数据库连接来执行 INSERT、UPDATE 和 DELETE 语句。Laravel 让这变得轻而易举，无论你是使用原生查询、查询构造器还是 Eloquent ORM，始终都会使用正确的连接。

要了解应如何配置读 / 写连接，请看下面这个示例：

```php
'mysql' => [
    'driver' => 'mysql',
    
    'read' => [
        'host' => [
            '192.168.1.1',
            '196.168.1.2',
        ],
    ],
    'write' => [
        'host' => [
            '192.168.1.3',
        ],
    ],
    'sticky' => true,
    
    'port' => env('DB_PORT', '3306'),
    'database' => env('DB_DATABASE', 'laravel'),
    'username' => env('DB_USERNAME', 'root'),
    'password' => env('DB_PASSWORD', ''),
    'unix_socket' => env('DB_SOCKET', ''),
    'charset' => env('DB_CHARSET', 'utf8mb4'),
    'collation' => env('DB_COLLATION', 'utf8mb4_unicode_ci'),
    'prefix' => '',
    'prefix_indexes' => true,
    'strict' => true,
    'engine' => null,
    'options' => extension_loaded('pdo_mysql') ? array_filter([
        (PHP_VERSION_ID >= 80500 ? \Pdo\Mysql::ATTR_SSL_CA : \PDO::MYSQL_ATTR_SSL_CA) => env('MYSQL_ATTR_SSL_CA'),
    ]) : [],
],
```

请注意，配置数组中添加了三个键：`read`、`write` 和 `sticky`。`read` 和 `write` 键的值为包含单个键 `host` 的数组。`read` 和 `write` 连接的其余数据库选项将从主 `mysql` 配置数组中合并。

只有当你希望覆盖主 `mysql` 数组中的值时，才需要在 `read` 和 `write` 数组中放置配置项。因此，在此示例中，`192.168.1.1` 将用作“读”连接的主机，而 `192.168.1.3` 将用作“写”连接的主机。主 `mysql` 数组中的数据库凭据、前缀、字符集以及所有其他选项将在两个连接之间共享。当 `host` 配置数组中存在多个值时，每次请求都会随机选择一个数据库主机。

<a id="the-sticky-option" name="the-sticky-option"></a>
#### `sticky` 选项

`sticky` 选项是一个*可选*值，可用于允许立即读取在当前请求周期内已写入数据库的记录。如果启用了 `sticky` 选项，并且在当前请求周期内对数据库执行了“写”操作，则任何后续的“读”操作都将使用“写”连接。这可确保在请求周期内写入的任何数据都可以在同一请求期间立即从数据库中读回。这是否是你的应用程序所期望的行为，由你自行决定。

如果你需要执行写操作而不触发后续读取的粘性（sticky）（例如，更新任务进度或记录审计时间戳），可以在 `withoutAffectingStickiness` 方法中执行这些操作：

```php
use Illuminate\Support\Facades\DB;

DB::withoutAffectingStickiness(function () {
    DB::table('jobs')->where('id', $jobId)->update(['started_at' => now()]);
});

// Subsequent reads will continue using the read connection...
```

<a id="preventing-stale-database-reads" name="preventing-stale-database-reads"></a>
#### 防止读取到陈旧的数据库数据

`sticky` 选项仅影响当前请求，而 `Illuminate\Foundation\Http\Middleware\PreventStaleDatabaseReads` 中间件则允许同一会话中的后续请求从写连接读取最近写入的数据。这有助于防止用户在只读副本同步追赶主写数据库期间看到陈旧的数据。

要启用此行为，请将该中间件追加到应用程序 `bootstrap/app.php` 文件中的 `web` 中间件组：

```php
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Foundation\Http\Middleware\PreventStaleDatabaseReads;

->withMiddleware(function (Middleware $middleware): void {
    $middleware->web(append: [
        PreventStaleDatabaseReads::class,
    ]);
})
```

该中间件会在用户的会话中跟踪对默认数据库连接的写入操作。默认情况下，写入后两秒内的请求将使用写连接来执行该连接上的读取操作。你可以使用中间件的 `for` 方法自定义此时长：

```php
$middleware->web(append: [
    PreventStaleDatabaseReads::for(5),
]);
```

由于此中间件依赖会话，因此它必须在 `Illuminate\Session\Middleware\StartSession` 中间件之后运行。它不会影响其他会话或在其他数据库连接上进行的读取操作。

<a id="using-the-write-connection-for-reads" name="using-the-write-connection-for-reads"></a>
#### 使用写连接进行读取

如果你需要确保在执行回调期间，某个连接上的所有读取都使用写数据库，可以使用该连接的 `usingWritePdo` 方法：

```php
use Illuminate\Support\Facades\DB;

$users = DB::connection()->usingWritePdo(fn ($connection) => $connection->table('users')->get());
```

这也适用于在回调中使用同一连接执行的 Eloquent 查询和关联查询。该方法会返回回调的结果，并在回调完成时恢复连接之前的读取偏好设置，即使抛出了异常也是如此。

<a id="pooled-postgresql-connections" name="pooled-postgresql-connections"></a>
### PostgreSQL 连接池

许多托管 PostgreSQL 提供商通过 PgBouncer 或连接代理等服务提供事务模式的连接池。这些连接池非常适合应用程序查询，但某些模式（schema）操作、数据库迁移和维护命令需要直接的数据库连接。

要在 PostgreSQL 中使用事务连接池，请像往常一样配置连接池连接，并通过 `direct` 配置选项提供直连详细信息：

```php
'pgsql' => [
    'driver' => 'pgsql',
    // ...
    'pooled' => env('DB_POOLED', false),
    'direct' => array_filter([
        'host' => env('DB_DIRECT_HOST'),
        'port' => env('DB_DIRECT_PORT'),
        'username' => env('DB_DIRECT_USERNAME'),
        'password' => env('DB_DIRECT_PASSWORD'),
        'sslmode' => env('DB_DIRECT_SSLMODE'),
    ]),
],
```

当 PostgreSQL 连接配置为连接池模式时，Laravel 会自动为连接池连接启用模拟预处理（emulated prepares）。直连将继承 `direct` 配置中未明确定义的任何选项，并默认使用原生预处理（native prepares）。

Laravel 会自动为数据库迁移、结构转储与恢复、`db:wipe`、`db:show` 和 `db:table` 使用直连。当启用连接池模式且配置了直连时，`db` 命令默认也会使用直连；你可以传递 `--pooled` 选项以改为连接到连接池连接：

```shell
php artisan db --pooled
```

如果你需要在应用程序中显式使用直连，请在连接名称后追加 `::direct` 后缀：

```php
DB::connection('pgsql::direct')->statement('create extension if not exists "uuid-ossp"');
```

<a id="running-queries" name="running-queries"></a>
## 运行 SQL 查询

配置好数据库连接后，你可以使用 `DB` 门面运行查询。`DB` 门面为每种类型的查询提供了相应的方法：`select`、`update`、`insert`、`delete` 和 `statement`。

<a id="running-a-select-query" name="running-a-select-query"></a>
#### 运行 Select 查询

要运行基本的 SELECT 查询，可以使用 `DB` 门面上的 `select` 方法：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Support\Facades\DB;
use Illuminate\View\View;

class UserController extends Controller
{
    /**
     * Show a list of all of the application's users.
     */
    public function index(): View
    {
        $users = DB::select('select * from users where active = ?', [1]);

        return view('user.index', ['users' => $users]);
    }
}
```

传递给 `select` 方法的第一个参数是 SQL 查询语句，而第二个参数是需要绑定到查询中的任何参数绑定。通常，这些是 `where` 子句约束的值。参数绑定可以防止 SQL 注入。

`select` 方法将始终返回一个结果数组（`array`）。数组中的每个结果都是一个 PHP `stdClass` 对象，表示数据库中的一条记录：

```php
use Illuminate\Support\Facades\DB;

$users = DB::select('select * from users');

foreach ($users as $user) {
    echo $user->name;
}
```

<a id="selecting-scalar-values" name="selecting-scalar-values"></a>
#### 查询标量值

有时你的数据库查询可能只会产生单个标量值。你无需从记录对象中提取查询的标量结果，Laravel 允许你使用 `scalar` 方法直接获取该值：

```php
$burgers = DB::scalar(
    "select count(case when food = 'burger' then 1 end) as burgers from menu"
);
```

<a id="selecting-multiple-result-sets" name="selecting-multiple-result-sets"></a>
#### 查询多个结果集

如果你的应用程序调用返回多个结果集的存储过程，可以使用 `selectResultSets` 方法来获取存储过程返回的所有结果集：

```php
[$options, $notifications] = DB::selectResultSets(
    "CALL get_user_options_and_notifications(?)", [$request->user()->id]
);
```

<a id="using-named-bindings" name="using-named-bindings"></a>
#### 使用命名绑定

除了使用 `?` 表示参数绑定之外，你还可以使用命名绑定来执行查询：

```php
$results = DB::select('select * from users where id = :id', ['id' => 1]);
```

<a id="running-an-insert-statement" name="running-an-insert-statement"></a>
#### 运行 Insert 语句

要执行 `insert` 语句，可以使用 `DB` 门面上的 `insert` 方法。与 `select` 一样，该方法接收 SQL 查询作为第一个参数，绑定参数作为第二个参数：

```php
use Illuminate\Support\Facades\DB;

DB::insert('insert into users (id, name) values (?, ?)', [1, 'Marc']);
```

<a id="running-an-update-statement" name="running-an-update-statement"></a>
#### 运行 Update 语句

`update` 方法应用于更新数据库中的现有记录。该方法将返回受语句影响的行数：

```php
use Illuminate\Support\Facades\DB;

$affected = DB::update(
    'update users set votes = 100 where name = ?',
    ['Anita']
);
```

<a id="running-a-delete-statement" name="running-a-delete-statement"></a>
#### 运行 Delete 语句

`delete` 方法应用于从数据库中删除记录。与 `update` 一样，该方法将返回受影响的行数：

```php
use Illuminate\Support\Facades\DB;

$deleted = DB::delete('delete from users');
```

<a id="running-a-general-statement" name="running-a-general-statement"></a>
#### 运行通用语句

某些数据库语句不返回任何值。对于这些类型的操作，可以使用 `DB` 门面上的 `statement` 方法：

```php
DB::statement('drop table users');
```

<a id="running-an-unprepared-statement" name="running-an-unprepared-statement"></a>
#### 运行非预处理语句

有时你可能希望在没有任何参数绑定的情况下执行 SQL 语句。你可以使用 `DB` 门面的 `unprepared` 方法来实现这一点：

```php
DB::unprepared('update users set votes = 100 where name = "Dries"');
```

> [!WARNING]
> 由于非预处理语句不绑定参数，因此它们可能容易受到 SQL 注入攻击。你绝不应允许在非预处理语句中使用用户可控的值。

<a id="implicit-commits-in-transactions" name="implicit-commits-in-transactions"></a>
#### 隐式提交

在事务中使用 `DB` 门面的 `statement` 和 `unprepared` 方法时，必须注意避免使用会导致[隐式提交](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)的语句。这些语句会导致数据库引擎间接提交整个事务，使 Laravel 无法感知数据库的事务层级。此类语句的一个示例是创建数据库表：

```php
DB::unprepared('create table a (col varchar(1) null)');
```

有关触发隐式提交的[所有语句列表](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)，请参阅 MySQL 手册。

<a id="using-multiple-database-connections" name="using-multiple-database-connections"></a>
### 使用多个数据库连接

如果你的应用程序在 `config/database.php` 配置文件中定义了多个连接，你可以通过 `DB` 门面提供的 `connection` 方法访问每个连接。传递给 `connection` 方法的连接名称应对应于 `config/database.php` 配置文件中列出的某个连接，或使用 `config` 辅助函数在运行时配置的连接：

```php
use Illuminate\Support\Facades\DB;

$users = DB::connection('sqlite')->select(/* ... */);
```

你可以使用连接实例上的 `getPdo` 方法访问连接的原生底层 PDO 实例：

```php
$pdo = DB::connection()->getPdo();
```
<a id="running-analytical-queries-on-vitess" name="running-analytical-queries-on-vitess"></a>
### 在 Vitess 上执行分析查询

使用 Vitess 数据库（如 PlanetScale）时，可以使用 `olap` 方法以 OLAP 工作负载执行分析查询：

```php
use Illuminate\Support\Facades\DB;

$totals = DB::connection('mysql')->olap(fn ($connection) => $connection->table('orders')
    ->selectRaw('customer_id, sum(total) as total')
    ->groupBy('customer_id')
    ->get()
);
```

Laravel 会在读写连接上同时设置该工作负载，并在回调结束时（即使抛出异常）将其重置为 OLTP。`olap` 方法返回回调的结果。在未使用 Vitess 的 MySQL 连接上，回调会直接执行，不会更改工作负载。

可以通过 `isVitess` 方法判断 MySQL 连接是否正在使用 Vitess：

```php
$isVitess = DB::connection('mysql')->isVitess();
```

<a id="listening-for-query-events" name="listening-for-query-events"></a>
### 监听查询事件

如果你想为应用程序执行的每条 SQL 查询指定一个调用的闭包，可以使用 `DB` 门面的 `listen` 方法。此方法对于记录查询日志或调试非常有用。你可以在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中注册查询监听器闭包：

```php
<?php

namespace App\Providers;

use Illuminate\Database\Events\QueryExecuted;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        // ...
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        DB::listen(function (QueryExecuted $query) {
            // $query->sql;
            // $query->bindings;
            // $query->time;
            // $query->toRawSql();
        });
    }
}
```

<a id="monitoring-cumulative-query-time" name="monitoring-cumulative-query-time"></a>
### 监控累计查询时间

现代 Web 应用程序的一个常见性能瓶颈在于查询数据库所花费的时间。幸运的是，当单次请求期间数据库查询耗时过长时，Laravel 可以调用你指定的闭包或回调。首先，向 `whenQueryingForLongerThan` 方法传入查询时间阈值（以毫秒为单位）和闭包。你可以在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用此方法：

```php
<?php

namespace App\Providers;

use Illuminate\Database\Connection;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\ServiceProvider;
use Illuminate\Database\Events\QueryExecuted;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        // ...
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        DB::whenQueryingForLongerThan(500, function (Connection $connection, QueryExecuted $event) {
            // Notify development team...
        });
    }
}
```

<a id="database-transactions" name="database-transactions"></a>
## 数据库事务

你可以使用 `DB` 门面提供的 `transaction` 方法在数据库事务中执行一组操作。如果事务闭包中抛出异常，事务将自动回滚并重新抛出该异常。如果闭包执行成功，事务将自动提交。使用 `transaction` 方法时，你无需担心手动回滚或提交：

```php
use Illuminate\Support\Facades\DB;

DB::transaction(function () {
    DB::update('update users set votes = 1');

    DB::delete('delete from posts');
});
```

<a id="handling-deadlocks" name="handling-deadlocks"></a>
#### 处理死锁

`transaction` 方法接受一个可选的第二个参数，用于定义发生死锁时事务应重试的次数。当重试次数耗尽后，将会抛出异常：

```php
use Illuminate\Support\Facades\DB;

DB::transaction(function () {
    DB::update('update users set votes = 1');

    DB::delete('delete from posts');
}, attempts: 5);
```

<a id="manually-using-transactions" name="manually-using-transactions"></a>
#### 手动使用事务

如果你想手动开启事务并完全控制回滚与提交，可以使用 `DB` 门面提供的 `beginTransaction` 方法：

```php
use Illuminate\Support\Facades\DB;

DB::beginTransaction();
```

你可以通过 `rollBack` 方法回滚事务：

```php
DB::rollBack();
```

最后，你可以通过 `commit` 方法提交事务：

```php
DB::commit();
```

> [!NOTE]
> `DB` 门面的事务方法同时控制[查询构造器](/php/docs/13.x/queries)和 [Eloquent ORM](/php/docs/13.x/eloquent) 的事务。

<a id="connecting-to-the-database-cli" name="connecting-to-the-database-cli"></a>
## 连接到数据库 CLI

如果你想连接到数据库的 CLI，可以使用 `db` Artisan 命令：

```shell
php artisan db
```

如有需要，你可以指定数据库连接名称，以连接到非默认数据库连接：

```shell
php artisan db mysql
```

<a id="inspecting-your-databases" name="inspecting-your-databases"></a>
## 检查数据库

使用 `db:show` 和 `db:table` Artisan 命令，你可以深入了解数据库及其关联的数据表。要查看数据库概览（包括大小、类型、打开的连接数以及数据表摘要），可以使用 `db:show` 命令：

```shell
php artisan db:show
```

你可以通过 `--database` 选项向该命令传入数据库连接名称，以指定要检查的数据库连接：

```shell
php artisan db:show --database=pgsql
```

如果你想在命令输出中包含数据表行数和数据库视图详情，可以分别传入 `--counts` 和 `--views` 选项。在大型数据库上，获取行数和视图详情可能会比较慢：

```shell
php artisan db:show --counts --views
```

此外，你还可以使用以下 `Schema` 方法检查数据库：

```php
use Illuminate\Support\Facades\Schema;

$tables = Schema::getTables();
$views = Schema::getViews();
$columns = Schema::getColumns('users');
$indexes = Schema::getIndexes('users');
$foreignKeys = Schema::getForeignKeys('users');
```

如果你想检查非应用程序默认连接的数据库连接，可以使用 `connection` 方法：

```php
$columns = Schema::connection('sqlite')->getColumns('users');
```

<a id="table-overview" name="table-overview"></a>
#### 数据表概览

如果你想获取数据库中单个数据表的概览，可以执行 `db:table` Artisan 命令。此命令提供数据表的整体概览，包括列、类型、属性、键和索引：

```shell
php artisan db:table users
```

<a id="monitoring-your-databases" name="monitoring-your-databases"></a>
## 监控数据库

使用 `db:monitor` Artisan 命令，你可以指示 Laravel 在数据库管理的打开连接数超过指定数量时分发 `Illuminate\Database\Events\DatabaseBusy` 事件。

首先，你应该将 `db:monitor` 命令调度为[每分钟运行一次](/php/docs/13.x/scheduling)。该命令接受要监控的数据库连接配置名称，以及在分发事件前可容忍的最大打开连接数：

```shell
php artisan db:monitor --databases=mysql,pgsql --max=100
```

仅调度此命令还不足以触发提醒你关注打开连接数的通知。当命令检测到数据库的打开连接数超过阈值时，就会分发 `DatabaseBusy` 事件。你应该在应用程序的 `AppServiceProvider` 中监听此事件，以便向你或你的开发团队发送通知：

```php
use App\Notifications\DatabaseApproachingMaxConnections;
use Illuminate\Database\Events\DatabaseBusy;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\Notification;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(function (DatabaseBusy $event) {
        Notification::route('mail', 'dev@example.com')
            ->notify(new DatabaseApproachingMaxConnections(
                $event->connectionName,
                $event->connections
            ));
    });
}
```
