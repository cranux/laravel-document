# 数据库：迁移

- [简介](#introduction)
- [生成数据库迁移](#generating-migrations)
    - [压缩数据库迁移](#squashing-migrations)
- [数据库迁移结构](#migration-structure)
- [运行数据库迁移](#running-migrations)
    - [回滚数据库迁移](#rolling-back-migrations)
- [数据表](#tables)
    - [创建数据表](#creating-tables)
    - [更新数据表](#updating-tables)
    - [重命名 / 删除数据表](#renaming-and-dropping-tables)
- [字段](#columns)
    - [创建字段](#creating-columns)
    - [可用字段类型](#available-column-types)
    - [字段修饰符](#column-modifiers)
    - [修改字段](#modifying-columns)
    - [重命名字段](#renaming-columns)
    - [删除字段](#dropping-columns)
- [索引](#indexes)
    - [创建索引](#creating-indexes)
    - [重命名索引](#renaming-indexes)
    - [删除索引](#dropping-indexes)
    - [外键约束](#foreign-key-constraints)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

数据库迁移就像是数据库的版本控制，它允许你的团队定义和共享应用的数据库结构定义。如果你曾经在从版本控制系统中拉取更改后，不得不告诉队友手动向其本地数据库结构中添加一个字段，那么你遇到的正是数据库迁移所要解决的问题。

Laravel 的 `Schema` [门面](/php/docs/13.x/facades) 为在 Laravel 支持的所有数据库系统中创建和操作数据表提供了与数据库无关的支持。通常情况下，数据库迁移会使用这个门面来创建和修改数据表及字段。

<a id="generating-migrations" name="generating-migrations"></a>
## 生成数据库迁移

你可以使用 `make:migration` [Artisan 命令](/php/docs/13.x/artisan) 来生成数据库迁移。新的迁移文件将被放置在 `database/migrations` 目录中。每个迁移文件名都包含一个时间戳，以便 Laravel 确定迁移的执行顺序：

```shell
php artisan make:migration create_flights_table
```

Laravel 会根据迁移的名称尝试猜测数据表的名称，以及该迁移是否要创建新表。如果 Laravel 能够从迁移名称中确定表名，它会在生成的迁移文件中预先填充指定的数据表；否则，你可以直接在迁移文件中手动指定数据表。

如果你想为生成的迁移指定自定义路径，可以在执行 `make:migration` 命令时使用 `--path` 选项。给定的路径应相对于应用的根目录。

> [!NOTE]
> 可以使用 [stub 发布](/php/docs/13.x/artisan#stub-customization) 来自定义数据库迁移模板（stub）。

<a id="squashing-migrations" name="squashing-migrations"></a>
### 压缩数据库迁移

随着应用的不断开发，你可能会积累越来越多的数据库迁移文件。这会导致 `database/migrations` 目录变得臃肿，甚至可能包含数百个迁移文件。如有需要，你可以将迁移“压缩”为一个单独的 SQL 文件。要开始压缩，请执行 `schema:dump` 命令：

```shell
php artisan schema:dump

# Dump the current database schema and prune all existing migrations...
php artisan schema:dump --prune
```

当你执行此命令时，Laravel 会在应用的 `database/schema` 目录中写入一个“结构（schema）”文件，该文件的名称将对应于所使用的数据库连接。之后，当你尝试迁移数据库且尚未执行过其他迁移时，Laravel 会首先执行当前所用数据库连接对应的结构文件中的 SQL 语句。执行完结构文件中的 SQL 语句后，Laravel 会继续执行任何未包含在该结构转储中的剩余迁移。

如果你的应用测试使用的数据库连接与本地开发时通常使用的连接不同，你应当确保也使用该测试数据库连接导出一份结构文件，以便测试能够构建你的数据库。你可以在导出本地开发常用数据库连接的结构文件之后执行此操作：

```shell
php artisan schema:dump
php artisan schema:dump --database=testing --prune
```

你应当将数据库结构文件提交到版本控制系统中，以便团队中的其他新开发者可以快速创建应用的初始数据库结构。

> [!WARNING]
> 数据库迁移压缩仅适用于 MariaDB、MySQL、PostgreSQL 和 SQLite 数据库，并且依赖于数据库的命令行客户端。

<a id="migration-structure" name="migration-structure"></a>
## 数据库迁移结构

一个数据库迁移类包含两个方法：`up` 和 `down`。`up` 方法用于向数据库添加新的数据表、字段或索引，而 `down` 方法则应当撤销 `up` 方法所执行的操作。

在这两个方法中，你都可以使用 Laravel 结构构造器（schema builder）以富有表现力的方式创建和修改数据表。要了解 `Schema` 构造器上可用的所有方法，请[查阅其文档](#creating-tables)。例如，以下迁移创建了一个 `flights` 表：

```php
<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        Schema::create('flights', function (Blueprint $table) {
            $table->id();
            $table->string('name');
            $table->string('airline');
            $table->timestamps();
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::drop('flights');
    }
};
```

<a id="setting-the-migration-connection" name="setting-the-migration-connection"></a>
#### 设置迁移连接

如果你的迁移需要与除应用默认数据库连接之外的其他数据库连接进行交互，你应当设置迁移的 `$connection` 属性：

```php
/**
 * The database connection that should be used by the migration.
 *
 * @var string
 */
protected $connection = 'pgsql';

/**
 * Run the migrations.
 */
public function up(): void
{
    // ...
}
```

<a id="skipping-migrations" name="skipping-migrations"></a>
#### 跳过迁移

有时，某个迁移可能是为了支持尚未启用的功能，而你暂时不希望它运行。在这种情况下，你可以在迁移类中定义一个 `shouldRun` 方法。如果 `shouldRun` 方法返回 `false`，该迁移将被跳过：

```php
use App\Models\Flight;
use Laravel\Pennant\Feature;

/**
 * Determine if this migration should run.
 */
public function shouldRun(): bool
{
    return Feature::active(Flight::class);
}
```

<a id="running-migrations" name="running-migrations"></a>
## 运行数据库迁移

要运行所有尚未执行的迁移，请执行 `migrate` Artisan 命令：

```shell
php artisan migrate
```

如果你想查看哪些迁移已经运行、哪些仍处于待执行状态，可以使用 `migrate:status` Artisan 命令：

```shell
php artisan migrate:status
```

如果你为 `migrate` 命令提供 `--step` 选项，该命令会将每个迁移作为独立的批次（batch）运行，从而允许你之后使用 `migrate:rollback` 命令回滚单个迁移：

```shell
php artisan migrate --step
```

如果你想查看迁移将要执行的 SQL 语句而不实际运行它们，可以为 `migrate` 命令提供 `--pretend` 标志：

```shell
php artisan migrate --pretend
```

<a id="isolating-migration-execution" name="isolating-migration-execution"></a>
#### 隔离迁移执行

如果你将应用部署到多台服务器上，并在部署过程中运行迁移，你通常不希望两台服务器同时尝试迁移数据库。为避免这种情况，可以在调用 `migrate` 命令时使用 `isolated` 选项。

当提供 `isolated` 选项时，Laravel 会在尝试运行迁移之前使用应用的缓存驱动获取一个原子锁。在持有该锁期间，所有其他运行 `migrate` 命令的尝试都不会执行；不过，该命令仍会以成功的退出状态码结束：

```shell
php artisan migrate --isolated
```

> [!WARNING]
> 要使用此功能，你的应用必须将 `memcached`、`redis`、`dynamodb`、`database`、`file` 或 `array` 缓存驱动作为默认缓存驱动。此外，所有服务器必须与同一个中心缓存服务器进行通信。

<a id="forcing-migrations-to-run-in-production" name="forcing-migrations-to-run-in-production"></a>
#### 在生产环境中强制运行迁移

某些迁移操作具有破坏性，这意味着它们可能会导致数据丢失。为了防止你在生产数据库上误执行这些命令，系统会在执行前提示你进行确认。要强制运行命令而不显示确认提示，请使用 `--force` 标志：

```shell
php artisan migrate --force
```

<a id="rolling-back-migrations" name="rolling-back-migrations"></a>
### 回滚数据库迁移

要回滚最近一次的迁移操作，可以使用 `rollback` Artisan 命令。该命令会回滚最后一个“批次”的迁移，其中可能包含多个迁移文件：

```shell
php artisan migrate:rollback
```

你可以通过向 `rollback` 命令提供 `step` 选项来回滚指定数量的迁移。例如，以下命令将回滚最后的 5 个迁移：

```shell
php artisan migrate:rollback --step=5
```

你可以通过向 `rollback` 命令提供 `batch` 选项来回滚特定“批次”的迁移，其中 `batch` 选项对应于应用 `migrations` 数据库表中的批次值。例如，以下命令将回滚第 3 批次中的所有迁移：

```shell
php artisan migrate:rollback --batch=3
```

如果你想查看迁移将要执行的 SQL 语句而不实际运行它们，可以为 `migrate:rollback` 命令提供 `--pretend` 标志：

```shell
php artisan migrate:rollback --pretend
```

`migrate:reset` 命令将回滚应用中的所有迁移：

```shell
php artisan migrate:reset
```

<a id="roll-back-migrate-using-a-single-command" name="roll-back-migrate-using-a-single-command"></a>
#### 使用单个命令回滚并迁移

`migrate:refresh` 命令会回滚所有迁移，然后再执行 `migrate` 命令。该命令实际上会重建整个数据库：

```shell
php artisan migrate:refresh

# Refresh the database and run all database seeds...
php artisan migrate:refresh --seed
```

你可以通过向 `refresh` 命令提供 `step` 选项来回滚并重新迁移指定数量的迁移。例如，以下命令将回滚并重新迁移最后的 5 个迁移：

```shell
php artisan migrate:refresh --step=5
```

<a id="drop-all-tables-migrate" name="drop-all-tables-migrate"></a>
#### 删除所有表并迁移

`migrate:fresh` 命令会删除数据库中的所有表，然后再执行 `migrate` 命令：

```shell
php artisan migrate:fresh

php artisan migrate:fresh --seed
```

默认情况下，`migrate:fresh` 命令只会删除默认数据库连接中的数据表。不过，你可以使用 `--database` 选项来指定需要迁移的数据库连接。数据库连接名称应对应于应用的 `database` [配置文件](/php/docs/13.x/configuration) 中定义的连接：

```shell
php artisan migrate:fresh --database=admin
```

> [!WARNING]
> `migrate:fresh` 命令会删除所有数据库表，无论它们的前缀是什么。在与其他应用共享的数据库上进行开发时，应谨慎使用此命令。

<a id="tables" name="tables"></a>
## 数据表

<a id="creating-tables" name="creating-tables"></a>
### 创建数据表

要创建新的数据库表，请使用 `Schema` 门面上的 `create` 方法。`create` 方法接收两个参数：第一个是表名，第二个是一个闭包，该闭包接收一个可用于定义新表的 `Blueprint` 对象：

```php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

Schema::create('users', function (Blueprint $table) {
    $table->id();
    $table->string('name');
    $table->string('email');
    $table->timestamps();
});
```

创建表时，你可以使用结构构造器的任意[字段方法](#creating-columns)来定义表的字段。

<a id="determining-table-column-existence" name="determining-table-column-existence"></a>
#### 检查表 / 字段是否存在

你可以使用 `hasTable`、`hasColumn` 和 `hasIndex` 方法来检查表、字段或索引是否存在：

```php
if (Schema::hasTable('users')) {
    // The "users" table exists...
}

if (Schema::hasColumn('users', 'email')) {
    // The "users" table exists and has an "email" column...
}

if (Schema::hasIndex('users', ['email'], 'unique')) {
    // The "users" table exists and has a unique index on the "email" column...
}
```

<a id="database-connection-table-options" name="database-connection-table-options"></a>
#### 数据库连接与表选项

如果你想在非应用默认数据库连接上执行结构操作，请使用 `connection` 方法：

```php
Schema::connection('sqlite')->create('users', function (Blueprint $table) {
    $table->id();
});
```

此外，还可以使用其他一些属性和方法来定义创建表的其他方面。使用 MariaDB 或 MySQL 时，可以使用 `engine` 属性指定表的存储引擎：

```php
Schema::create('users', function (Blueprint $table) {
    $table->engine('InnoDB');

    // ...
});
```

使用 MariaDB 或 MySQL 时，可以使用 `charset` 和 `collation` 属性指定所创建表的字符集和排序规则：

```php
Schema::create('users', function (Blueprint $table) {
    $table->charset('utf8mb4');
    $table->collation('utf8mb4_unicode_ci');

    // ...
});
```

可以使用 `temporary` 方法指示该表应为“临时表”。临时表仅对当前连接的数据库会话可见，并在连接关闭时自动删除：

```php
Schema::create('calculations', function (Blueprint $table) {
    $table->temporary();

    // ...
});
```

如果你想为数据库表添加“注释”，可以在表实例上调用 `comment` 方法。目前仅 MariaDB、MySQL 和 PostgreSQL 支持表注释：

```php
Schema::create('calculations', function (Blueprint $table) {
    $table->comment('Business calculations');

    // ...
});
```

<a id="updating-tables" name="updating-tables"></a>
### 更新数据表

可以使用 `Schema` 门面上的 `table` 方法来更新现有数据表。与 `create` 方法一样，`table` 方法接收两个参数：表名和一个接收 `Blueprint` 实例的闭包，你可以使用该实例向表中添加字段或索引：

```php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

Schema::table('users', function (Blueprint $table) {
    $table->integer('votes');
});
```

<a id="renaming-and-dropping-tables" name="renaming-and-dropping-tables"></a>
### 重命名 / 删除数据表

要重命名现有数据库表，请使用 `rename` 方法：

```php
use Illuminate\Support\Facades\Schema;

Schema::rename($from, $to);
```

要删除现有表，可以使用 `drop` 或 `dropIfExists` 方法：

```php
Schema::drop('users');

Schema::dropIfExists('users');
```

<a id="renaming-tables-with-foreign-keys" name="renaming-tables-with-foreign-keys"></a>
#### 重命名带有外键的数据表

在重命名数据表之前，你应确保迁移文件中该表上的所有外键约束都具有显式名称，而不是让 Laravel 按约定分配默认名称。否则，外键约束名称仍将引用旧的表名。

<a id="columns" name="columns"></a>
## 字段

<a id="creating-columns" name="creating-columns"></a>
### 创建字段

可以使用 `Schema` 门面上的 `table` 方法来更新现有数据表。与 `create` 方法一样，`table` 方法接收两个参数：表名和一个接收 `Illuminate\Database\Schema\Blueprint` 实例的闭包，你可以使用该实例向表中添加字段：

```php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

Schema::table('users', function (Blueprint $table) {
    $table->integer('votes');
});
```

<a id="available-column-types" name="available-column-types"></a>
### 可用字段类型

结构构造器蓝图（blueprint）提供了多种方法，对应于你可以添加到数据库表中的不同字段类型。下表列出了所有可用的方法：

<a id="booleans-method-list" name="booleans-method-list"></a>
#### 布尔类型

<div class="collection-method-list" markdown="1">

[boolean](#column-method-boolean)

</div>

<a id="strings-and-texts-method-list" name="strings-and-texts-method-list"></a>
#### 字符串与文本类型

<div class="collection-method-list" markdown="1">

[char](#column-method-char)
[longText](#column-method-longText)
[mediumText](#column-method-mediumText)
[string](#column-method-string)
[text](#column-method-text)
[tinyText](#column-method-tinyText)

</div>
<a id="numbers--method-list" name="numbers--method-list"></a>
#### 数值类型

<div class="collection-method-list" markdown="1">

[bigIncrements](#column-method-bigIncrements)
[bigInteger](#column-method-bigInteger)
[decimal](#column-method-decimal)
[double](#column-method-double)
[float](#column-method-float)
[id](#column-method-id)
[increments](#column-method-increments)
[integer](#column-method-integer)
[mediumIncrements](#column-method-mediumIncrements)
[mediumInteger](#column-method-mediumInteger)
[smallIncrements](#column-method-smallIncrements)
[smallInteger](#column-method-smallInteger)
[tinyIncrements](#column-method-tinyIncrements)
[tinyInteger](#column-method-tinyInteger)
[unsignedBigInteger](#column-method-unsignedBigInteger)
[unsignedInteger](#column-method-unsignedInteger)
[unsignedMediumInteger](#column-method-unsignedMediumInteger)
[unsignedSmallInteger](#column-method-unsignedSmallInteger)
[unsignedTinyInteger](#column-method-unsignedTinyInteger)

</div>

<a id="dates-and-times-method-list" name="dates-and-times-method-list"></a>
#### 日期与时间类型

<div class="collection-method-list" markdown="1">

[dateTime](#column-method-dateTime)
[dateTimeTz](#column-method-dateTimeTz)
[date](#column-method-date)
[time](#column-method-time)
[timeTz](#column-method-timeTz)
[timestamp](#column-method-timestamp)
[timestamps](#column-method-timestamps)
[timestampsTz](#column-method-timestampsTz)
[softDeletes](#column-method-softDeletes)
[softDeletesTz](#column-method-softDeletesTz)
[year](#column-method-year)

</div>

<a id="binaries-method-list" name="binaries-method-list"></a>
#### 二进制类型

<div class="collection-method-list" markdown="1">

[binary](#column-method-binary)

</div>

<a id="object-and-jsons-method-list" name="object-and-jsons-method-list"></a>
#### 对象与 JSON 类型

<div class="collection-method-list" markdown="1">

[json](#column-method-json)
[jsonb](#column-method-jsonb)

</div>

<a id="uuids-and-ulids-method-list" name="uuids-and-ulids-method-list"></a>
#### UUID 与 ULID 类型

<div class="collection-method-list" markdown="1">

[ulid](#column-method-ulid)
[ulidMorphs](#column-method-ulidMorphs)
[uuid](#column-method-uuid)
[uuidMorphs](#column-method-uuidMorphs)
[nullableUlidMorphs](#column-method-nullableUlidMorphs)
[nullableUuidMorphs](#column-method-nullableUuidMorphs)

</div>

<a id="spatials-method-list" name="spatials-method-list"></a>
#### 空间类型

<div class="collection-method-list" markdown="1">

[geography](#column-method-geography)
[geometry](#column-method-geometry)

</div>

<a id="relationship-method-list" name="relationship-method-list"></a>
#### 关联类型

<div class="collection-method-list" markdown="1">

[foreignId](#column-method-foreignId)
[foreignIdFor](#column-method-foreignIdFor)
[foreignUlid](#column-method-foreignUlid)
[foreignUuid](#column-method-foreignUuid)
[foreignUuidFor](#column-method-foreignUuidFor)
[morphs](#column-method-morphs)
[nullableMorphs](#column-method-nullableMorphs)

</div>

<a id="specifics-method-list" name="specifics-method-list"></a>
#### 特殊类型

<div class="collection-method-list" markdown="1">

[enum](#column-method-enum)
[set](#column-method-set)
[macAddress](#column-method-macAddress)
[ipAddress](#column-method-ipAddress)
[rememberToken](#column-method-rememberToken)
[vector](#column-method-vector)

</div>

<a id="column-method-bigIncrements" name="column-method-bigIncrements"></a>
#### `bigIncrements()`

`bigIncrements` 方法用于创建自增的 `UNSIGNED BIGINT`（主键）等效列：

```php
$table->bigIncrements('id');
```

<a id="column-method-bigInteger" name="column-method-bigInteger"></a>
#### `bigInteger()`

`bigInteger` 方法用于创建 `BIGINT` 等效列：

```php
$table->bigInteger('votes');
```

<a id="column-method-binary" name="column-method-binary"></a>
#### `binary()`

`binary` 方法用于创建 `BLOB` 等效列：

```php
$table->binary('photo');
```

当使用 MySQL、MariaDB 或 SQL Server 时，你可以传入 `length` 和 `fixed` 参数来创建 `VARBINARY` 或 `BINARY` 等效列：

```php
$table->binary('data', length: 16); // VARBINARY(16)

$table->binary('data', length: 16, fixed: true); // BINARY(16)
```

<a id="column-method-boolean" name="column-method-boolean"></a>
#### `boolean()`

`boolean` 方法用于创建 `BOOLEAN` 等效列：

```php
$table->boolean('confirmed');
```

<a id="column-method-char" name="column-method-char"></a>
#### `char()`

`char` 方法用于创建指定长度的 `CHAR` 等效列：

```php
$table->char('name', length: 100);
```

<a id="column-method-dateTimeTz" name="column-method-dateTimeTz"></a>
#### `dateTimeTz()`

`dateTimeTz` 方法用于创建 `DATETIME`（带时区）等效列，并可指定可选的小数秒精度：

```php
$table->dateTimeTz('created_at', precision: 0);
```

<a id="column-method-dateTime" name="column-method-dateTime"></a>
#### `dateTime()`

`dateTime` 方法用于创建 `DATETIME` 等效列，并可指定可选的小数秒精度：

```php
$table->dateTime('created_at', precision: 0);
```

<a id="column-method-date" name="column-method-date"></a>
#### `date()`

`date` 方法用于创建 `DATE` 等效列：

```php
$table->date('created_at');
```

<a id="column-method-decimal" name="column-method-decimal"></a>
#### `decimal()`

`decimal` 方法用于创建指定精度（总位数）和小数位数（小数点后位数）的 `DECIMAL` 等效列：

```php
$table->decimal('amount', total: 8, places: 2);
```

<a id="column-method-double" name="column-method-double"></a>
#### `double()`

`double` 方法用于创建 `DOUBLE` 等效列：

```php
$table->double('amount');
```

<a id="column-method-enum" name="column-method-enum"></a>
#### `enum()`

`enum` 方法用于创建具有给定有效值的 `ENUM` 等效列：

```php
$table->enum('difficulty', ['easy', 'hard']);
```

当然，你也可以使用 `Enum::cases()` 方法，而不必手动定义允许值的数组：

```php
use App\Enums\Difficulty;

$table->enum('difficulty', Difficulty::cases());
```

<a id="column-method-float" name="column-method-float"></a>
#### `float()`

`float` 方法用于创建指定精度的 `FLOAT` 等效列：

```php
$table->float('amount', precision: 53);
```

<a id="column-method-foreignId" name="column-method-foreignId"></a>
#### `foreignId()`

`foreignId` 方法用于创建 `UNSIGNED BIGINT` 等效列：

```php
$table->foreignId('user_id');
```

<a id="column-method-foreignIdFor" name="column-method-foreignIdFor"></a>
#### `foreignIdFor()`

`foreignIdFor` 方法用于为给定的模型类添加 `{column}_id` 等效列。根据模型主键类型的不同，该列的类型将为 `UNSIGNED BIGINT`、`CHAR(36)` 或 `CHAR(26)`：

```php
$table->foreignIdFor(User::class);
```

<a id="column-method-foreignUlid" name="column-method-foreignUlid"></a>
#### `foreignUlid()`

`foreignUlid` 方法用于创建 `ULID` 等效列：

```php
$table->foreignUlid('user_id');
```

<a id="column-method-foreignUuid" name="column-method-foreignUuid"></a>
#### `foreignUuid()`

`foreignUuid` 方法用于创建 `UUID` 等效列：

```php
$table->foreignUuid('user_id');
```

<a id="column-method-foreignUuidFor" name="column-method-foreignUuidFor"></a>
#### `foreignUuidFor()`

`foreignUuidFor` 方法用于为给定的模型类添加 `{column}_id` UUID 等效列：

```php
$table->foreignUuidFor(User::class);
```

<a id="column-method-geography" name="column-method-geography"></a>
#### `geography()`

`geography` 方法用于创建具有指定空间类型和 SRID（空间参考系统标识符）的 `GEOGRAPHY` 等效列：

```php
$table->geography('coordinates', subtype: 'point', srid: 4326);
```

> [!NOTE]
> 对空间类型的支持取决于你所使用的数据库驱动。请参阅对应数据库的文档。如果你的应用使用的是 PostgreSQL 数据库，则必须先安装 [PostGIS](https://postgis.net) 扩展，然后才能使用 `geography` 方法。

<a id="column-method-geometry" name="column-method-geometry"></a>
#### `geometry()`

`geometry` 方法用于创建具有指定空间类型和 SRID（空间参考系统标识符）的 `GEOMETRY` 等效列：

```php
$table->geometry('positions', subtype: 'point', srid: 0);
```

> [!NOTE]
> 对空间类型的支持取决于你所使用的数据库驱动。请参阅对应数据库的文档。如果你的应用使用的是 PostgreSQL 数据库，则必须先安装 [PostGIS](https://postgis.net) 扩展，然后才能使用 `geometry` 方法。

<a id="column-method-id" name="column-method-id"></a>
#### `id()`

`id` 方法是 `bigIncrements` 方法的别名。默认情况下，该方法会创建一个 `id` 列；不过，如果你想为该列指定其他名称，也可以传入一个列名：

```php
$table->id();
```

<a id="column-method-increments" name="column-method-increments"></a>
#### `increments()`

`increments` 方法用于创建自增的 `UNSIGNED INTEGER` 等效列作为主键：

```php
$table->increments('id');
```

<a id="column-method-integer" name="column-method-integer"></a>
#### `integer()`

`integer` 方法用于创建 `INTEGER` 等效列：

```php
$table->integer('votes');
```

<a id="column-method-ipAddress" name="column-method-ipAddress"></a>
#### `ipAddress()`

`ipAddress` 方法用于创建 `VARCHAR` 等效列：

```php
$table->ipAddress('visitor');
```

当使用 PostgreSQL 时，将创建一个 `INET` 列。

<a id="column-method-json" name="column-method-json"></a>
#### `json()`

`json` 方法用于创建 `JSON` 等效列：

```php
$table->json('options');
```

当使用 SQLite 时，将创建一个 `TEXT` 列。

<a id="column-method-jsonb" name="column-method-jsonb"></a>
#### `jsonb()`

`jsonb` 方法用于创建 `JSONB` 等效列：

```php
$table->jsonb('options');
```

当使用 SQLite 时，将创建一个 `TEXT` 列。

<a id="column-method-longText" name="column-method-longText"></a>
#### `longText()`

`longText` 方法用于创建 `LONGTEXT` 等效列：

```php
$table->longText('description');
```

当使用 MySQL 或 MariaDB 时，你可以为该列指定 `binary` 字符集，以创建 `LONGBLOB` 等效列：

```php
$table->longText('data')->charset('binary'); // LONGBLOB
```

<a id="column-method-macAddress" name="column-method-macAddress"></a>
#### `macAddress()`

`macAddress` 方法用于创建旨在存储 MAC 地址的列。部分数据库系统（例如 PostgreSQL）为此类数据提供了专用列类型，而其他数据库系统则会使用字符串等效列：

```php
$table->macAddress('device');
```

<a id="column-method-mediumIncrements" name="column-method-mediumIncrements"></a>
#### `mediumIncrements()`

`mediumIncrements` 方法用于创建自增的 `UNSIGNED MEDIUMINT` 等效列作为主键：

```php
$table->mediumIncrements('id');
```

<a id="column-method-mediumInteger" name="column-method-mediumInteger"></a>
#### `mediumInteger()`

`mediumInteger` 方法用于创建 `MEDIUMINT` 等效列：

```php
$table->mediumInteger('votes');
```

<a id="column-method-mediumText" name="column-method-mediumText"></a>
#### `mediumText()`

`mediumText` 方法用于创建 `MEDIUMTEXT` 等效列：

```php
$table->mediumText('description');
```

当使用 MySQL 或 MariaDB 时，你可以为该列指定 `binary` 字符集，以创建 `MEDIUMBLOB` 等效列：

```php
$table->mediumText('data')->charset('binary'); // MEDIUMBLOB
```

<a id="column-method-morphs" name="column-method-morphs"></a>
#### `morphs()`

`morphs` 是一个便捷方法，用于添加一个 `{column}_type` `VARCHAR` 等效列和一个 `{column}_id` 等效列。根据模型主键类型的不同，`{column}_id` 的列类型将为 `UNSIGNED BIGINT`、`CHAR(36)` 或 `CHAR(26)`。

该方法旨在定义多态 [Eloquent 关联](/php/docs/13.x/eloquent-relationships)所需的列。在下面的示例中，将创建 `taggable_type` 和 `taggable_id` 列：

```php
$table->morphs('taggable');
```

<a id="column-method-nullableMorphs" name="column-method-nullableMorphs"></a>
#### `nullableMorphs()`

该方法与 [morphs](#column-method-morphs) 方法类似；不过，所创建的列将是“可为空的”：

```php
$table->nullableMorphs('taggable');
```

<a id="column-method-nullableUlidMorphs" name="column-method-nullableUlidMorphs"></a>
#### `nullableUlidMorphs()`

该方法与 [ulidMorphs](#column-method-ulidMorphs) 方法类似；不过，所创建的列将是“可为空的”：

```php
$table->nullableUlidMorphs('taggable');
```

<a id="column-method-nullableUuidMorphs" name="column-method-nullableUuidMorphs"></a>
#### `nullableUuidMorphs()`

该方法与 [uuidMorphs](#column-method-uuidMorphs) 方法类似；不过，所创建的列将是“可为空的”：

```php
$table->nullableUuidMorphs('taggable');
```

<a id="column-method-rememberToken" name="column-method-rememberToken"></a>
#### `rememberToken()`

`rememberToken` 方法用于创建一个可为空的 `VARCHAR(100)` 等效列，用于存储当前“记住我”的[认证令牌](/php/docs/13.x/authentication#remembering-users)：

```php
$table->rememberToken();
```

<a id="column-method-set" name="column-method-set"></a>
#### `set()`

`set` 方法用于创建具有给定有效值列表的 `SET` 等效列：

```php
$table->set('flavors', ['strawberry', 'vanilla']);
```

<a id="column-method-smallIncrements" name="column-method-smallIncrements"></a>
#### `smallIncrements()`

`smallIncrements` 方法用于创建自增的 `UNSIGNED SMALLINT` 等效列作为主键：

```php
$table->smallIncrements('id');
```

<a id="column-method-smallInteger" name="column-method-smallInteger"></a>
#### `smallInteger()`

`smallInteger` 方法用于创建 `SMALLINT` 等效列：

```php
$table->smallInteger('votes');
```

<a id="column-method-softDeletesTz" name="column-method-softDeletesTz"></a>
#### `softDeletesTz()`

`softDeletesTz` 方法用于添加一个可为空的 `deleted_at` `TIMESTAMP`（带时区）等效列，并可指定可选的小数秒精度。该列用于存储 Eloquent “软删除”功能所需的 `deleted_at` 时间戳：

```php
$table->softDeletesTz('deleted_at', precision: 0);
```

<a id="column-method-softDeletes" name="column-method-softDeletes"></a>
#### `softDeletes()`

`softDeletes` 方法用于添加一个可为空的 `deleted_at` `TIMESTAMP` 等效列，并可指定可选的小数秒精度。该列用于存储 Eloquent “软删除”功能所需的 `deleted_at` 时间戳：

```php
$table->softDeletes('deleted_at', precision: 0);
```

<a id="column-method-string" name="column-method-string"></a>
#### `string()`

`string` 方法用于创建指定长度的 `VARCHAR` 等效列：

```php
$table->string('name', length: 100);
```

<a id="column-method-text" name="column-method-text"></a>
#### `text()`

`text` 方法用于创建 `TEXT` 等效列：

```php
$table->text('description');
```

当使用 MySQL 或 MariaDB 时，你可以为该列指定 `binary` 字符集，以创建 `BLOB` 等效列：

```php
$table->text('data')->charset('binary'); // BLOB
```

<a id="column-method-timeTz" name="column-method-timeTz"></a>
#### `timeTz()`

`timeTz` 方法用于创建 `TIME`（带时区）等效列，并可指定可选的小数秒精度：

```php
$table->timeTz('sunrise', precision: 0);
```

<a id="column-method-time" name="column-method-time"></a>
#### `time()`

`time` 方法用于创建 `TIME` 等效列，并可指定可选的小数秒精度：

```php
$table->time('sunrise', precision: 0);
```

<a id="column-method-timestampTz" name="column-method-timestampTz"></a>
#### `timestampTz()`

`timestampTz` 方法用于创建 `TIMESTAMP`（带时区）等效列，并可指定可选的小数秒精度：

```php
$table->timestampTz('added_at', precision: 0);
```

<a id="column-method-timestamp" name="column-method-timestamp"></a>
#### `timestamp()`

`timestamp` 方法用于创建 `TIMESTAMP` 等效列，并可指定可选的小数秒精度：

```php
$table->timestamp('added_at', precision: 0);
```

<a id="column-method-timestampsTz" name="column-method-timestampsTz"></a>
#### `timestampsTz()`

`timestampsTz` 方法用于创建 `created_at` 和 `updated_at` `TIMESTAMP`（带时区）等效列，并可指定可选的小数秒精度：

```php
$table->timestampsTz(precision: 0);
```
<a id="column-method-timestamps" name="column-method-timestamps"></a>
#### `timestamps()`

`timestamps` 方法用于创建等效于 `TIMESTAMP` 的 `created_at` 和 `updated_at` 列，并可选择指定小数秒精度：

```php
$table->timestamps(precision: 0);
```

<a id="column-method-tinyIncrements" name="column-method-tinyIncrements"></a>
#### `tinyIncrements()`

`tinyIncrements` 方法用于创建一个自增的等效于 `UNSIGNED TINYINT` 的列作为主键：

```php
$table->tinyIncrements('id');
```

<a id="column-method-tinyInteger" name="column-method-tinyInteger"></a>
#### `tinyInteger()`

`tinyInteger` 方法用于创建等效于 `TINYINT` 的列：

```php
$table->tinyInteger('votes');
```

<a id="column-method-tinyText" name="column-method-tinyText"></a>
#### `tinyText()`

`tinyText` 方法用于创建等效于 `TINYTEXT` 的列：

```php
$table->tinyText('notes');
```

使用 MySQL 或 MariaDB 时，你可以为该列应用 `binary` 字符集，从而创建等效于 `TINYBLOB` 的列：

```php
$table->tinyText('data')->charset('binary'); // TINYBLOB
```

<a id="column-method-unsignedBigInteger" name="column-method-unsignedBigInteger"></a>
#### `unsignedBigInteger()`

`unsignedBigInteger` 方法用于创建等效于 `UNSIGNED BIGINT` 的列：

```php
$table->unsignedBigInteger('votes');
```

<a id="column-method-unsignedInteger" name="column-method-unsignedInteger"></a>
#### `unsignedInteger()`

`unsignedInteger` 方法用于创建等效于 `UNSIGNED INTEGER` 的列：

```php
$table->unsignedInteger('votes');
```

<a id="column-method-unsignedMediumInteger" name="column-method-unsignedMediumInteger"></a>
#### `unsignedMediumInteger()`

`unsignedMediumInteger` 方法用于创建等效于 `UNSIGNED MEDIUMINT` 的列：

```php
$table->unsignedMediumInteger('votes');
```

<a id="column-method-unsignedSmallInteger" name="column-method-unsignedSmallInteger"></a>
#### `unsignedSmallInteger()`

`unsignedSmallInteger` 方法用于创建等效于 `UNSIGNED SMALLINT` 的列：

```php
$table->unsignedSmallInteger('votes');
```

<a id="column-method-unsignedTinyInteger" name="column-method-unsignedTinyInteger"></a>
#### `unsignedTinyInteger()`

`unsignedTinyInteger` 方法用于创建等效于 `UNSIGNED TINYINT` 的列：

```php
$table->unsignedTinyInteger('votes');
```

<a id="column-method-ulidMorphs" name="column-method-ulidMorphs"></a>
#### `ulidMorphs()`

`ulidMorphs` 是一个便捷方法，用于添加等效于 `VARCHAR` 的 `{column}_type` 列和等效于 `CHAR(26)` 的 `{column}_id` 列。

该方法用于在定义使用 ULID 标识符的多态 [Eloquent 关联](/php/docs/13.x/eloquent-relationships) 所需的列时使用。在下面的示例中，将创建 `taggable_type` 和 `taggable_id` 列：

```php
$table->ulidMorphs('taggable');
```

<a id="column-method-uuidMorphs" name="column-method-uuidMorphs"></a>
#### `uuidMorphs()`

`uuidMorphs` 是一个便捷方法，用于添加等效于 `VARCHAR` 的 `{column}_type` 列和等效于 `CHAR(36)` 的 `{column}_id` 列。

该方法用于在定义使用 UUID 标识符的 [多态 Eloquent 关联](/php/docs/13.x/eloquent-relationships#polymorphic-relationships) 所需的列时使用。在下面的示例中，将创建 `taggable_type` 和 `taggable_id` 列：

```php
$table->uuidMorphs('taggable');
```

<a id="column-method-ulid" name="column-method-ulid"></a>
#### `ulid()`

`ulid` 方法用于创建等效于 `ULID` 的列：

```php
$table->ulid('id');
```

<a id="column-method-uuid" name="column-method-uuid"></a>
#### `uuid()`

`uuid` 方法用于创建等效于 `UUID` 的列：

```php
$table->uuid('id');
```

<a id="column-method-vector" name="column-method-vector"></a>
#### `vector()`

`vector` 方法用于创建等效于 `vector` 的列：

```php
$table->vector('embedding', dimensions: 1536);
```

使用 `pgvector` 扩展的 PostgreSQL 连接以及 MariaDB 11.7 或更高版本支持向量列。使用 PostgreSQL 时，必须先加载 `pgvector` 才能创建 `vector` 列：

```php
Schema::ensureVectorExtensionExists();
```

为了加快 [向量相似度查询](/php/docs/13.x/queries#vector-similarity-clauses)，你可以为该列添加向量索引。在 `vector` 列上调用 `index` 方法会创建一个使用余弦距离的向量索引：

```php
$table->vector('embedding', dimensions: 1536)->index();
```

<a id="column-method-year" name="column-method-year"></a>
#### `year()`

`year` 方法用于创建等效于 `YEAR` 的列：

```php
$table->year('birth_year');
```

<a id="column-modifiers" name="column-modifiers"></a>
### 列修饰符

除了上面列出的列类型之外，在向数据库表添加列时，还可以使用多种列“修饰符”。例如，要使列“可为空”，可以使用 `nullable` 方法：

```php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

Schema::table('users', function (Blueprint $table) {
    $table->string('email')->nullable();
});
```

下表包含所有可用的列修饰符。此列表不包含 [索引修饰符](#creating-indexes)：

<div class="overflow-auto">

| 修饰符 | 描述 |
| --- | --- |
| `->after('column')` | 将该列放置在另一列“之后”（MariaDB / MySQL）。 |
| `->autoIncrement()` | 将 `INTEGER` 列设置为自增（主键）。 |
| `->charset('utf8mb4')` | 为该列指定字符集（MariaDB / MySQL）。 |
| `->collation('utf8mb4_unicode_ci')` | 为该列指定排序规则。 |
| `->comment('my comment')` | 为列添加注释（MariaDB / MySQL / PostgreSQL）。 |
| `->default($value)` | 为该列指定“默认”值。 |
| `->first()` | 将该列放置在表的“最前面”（MariaDB / MySQL）。 |
| `->from($integer)` | 设置自增字段的起始值（MariaDB / MySQL / PostgreSQL）。 |
| `->instant()` | 使用即时操作添加或修改列（MySQL）。 |
| `->invisible()` | 使该列对 `SELECT *` 查询“不可见”（MariaDB / MySQL）。 |
| `->lock($mode)` | 为列操作指定锁模式（MySQL）。 |
| `->nullable($value = true)` | 允许向该列插入 `NULL` 值。 |
| `->storedAs($expression)` | 创建存储生成列（MariaDB / MySQL / PostgreSQL / SQLite）。 |
| `->unsigned()` | 将 `INTEGER` 列设置为 `UNSIGNED`（MariaDB / MySQL）。 |
| `->using($expression)` | 在更改列类型时指定类型转换表达式（PostgreSQL）。 |
| `->useCurrent()` | 将 `TIMESTAMP` 列设置为使用 `CURRENT_TIMESTAMP` 作为默认值。 |
| `->useCurrentOnUpdate()` | 将 `TIMESTAMP` 列设置为在记录更新时使用 `CURRENT_TIMESTAMP`（MariaDB / MySQL）。 |
| `->virtualAs($expression)` | 创建虚拟生成列（MariaDB / MySQL / SQLite）。 |
| `->generatedAs($expression)` | 创建带有指定序列选项的标识列（PostgreSQL）。 |
| `->always()` | 定义标识列中序列值优先于输入值的规则（PostgreSQL）。 |

</div>

<a id="default-expressions" name="default-expressions"></a>
#### 默认表达式

`default` 修饰符接受一个值或一个 `Illuminate\Database\Query\Expression` 实例。使用 `Expression` 实例可以防止 Laravel 用引号包裹该值，并允许你使用特定于数据库的函数。在需要为 JSON 列分配默认值时，这一点尤为有用：

```php
<?php

use Illuminate\Support\Facades\Schema;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Database\Query\Expression;
use Illuminate\Database\Migrations\Migration;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        Schema::create('flights', function (Blueprint $table) {
            $table->id();
            $table->json('movies')->default(new Expression('(JSON_ARRAY())'));
            $table->timestamps();
        });
    }
};
```

> [!NOTE]
> 对默认表达式的支持取决于你的数据库驱动、数据库版本以及字段类型。请参阅你的数据库文档。

<a id="column-order" name="column-order"></a>
#### 列顺序

使用 MariaDB 或 MySQL 数据库时，可以使用 `after` 方法将列添加到表结构中现有列的后面：

```php
$table->after('password', function (Blueprint $table) {
    $table->string('address_line1');
    $table->string('address_line2');
    $table->string('city');
});
```

<a id="instant-column-operations" name="instant-column-operations"></a>
#### 即时列操作

使用 MySQL 时，可以在列定义后链式调用 `instant` 修饰符，以指示应使用 MySQL 的“即时（instant）”算法来添加或修改该列。该算法允许在不重建整张表的情况下执行某些表结构变更，无论表有多大，都能几乎瞬间完成：

```php
$table->string('name')->nullable()->instant();
```

即时添加列只能将列追加到表的末尾，因此 `instant` 修饰符不能与 `after` 或 `first` 修饰符组合使用。此外，该算法并不支持所有列类型或操作。如果请求的操作不兼容，MySQL 将抛出错误。

请参阅 [MySQL 文档](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) 以确定哪些操作兼容即时列修改。

<a id="ddl-locking" name="ddl-locking"></a>
#### DDL 锁

使用 MySQL 时，可以在列、索引或外键定义后链式调用 `lock` 修饰符，以控制在表结构操作期间的表锁定。MySQL 支持多种锁模式：`none` 允许并发读写，`shared` 允许并发读但会阻塞写，`exclusive` 会阻塞所有并发访问，`default` 则由 MySQL 自动选择最合适的模式：

```php
$table->string('name')->lock('none');

$table->index('email')->lock('shared');
```

如果请求的锁模式与操作不兼容，MySQL 将抛出错误。`lock` 修饰符可以与 `instant` 修饰符组合使用，以进一步优化表结构变更：

```php
$table->string('name')->instant()->lock('none');
```

<a id="modifying-columns" name="modifying-columns"></a>
### 修改列

`change` 方法允许你修改现有列的类型和属性。例如，你可能希望增大 `string` 列的长度。为了演示 `change` 方法的作用，让我们将 `name` 列的长度从 25 增加到 50。为此，我们只需定义该列的新状态，然后调用 `change` 方法即可：

```php
Schema::table('users', function (Blueprint $table) {
    $table->string('name', 50)->change();
});
```

修改列时，你必须显式包含希望保留在该列定义上的所有修饰符——任何缺失的属性都将被删除。例如，若要保留 `unsigned`、`default` 和 `comment` 属性，必须在修改列时显式调用每个修饰符：

```php
Schema::table('users', function (Blueprint $table) {
    $table->integer('votes')->unsigned()->default(1)->comment('my comment')->change();
});
```

`change` 方法不会更改列的索引。因此，在修改列时，你可以使用索引修饰符显式添加或删除索引：

```php
// Add an index...
$table->bigIncrements('id')->primary()->change();

// Drop an index...
$table->char('postal_code', 10)->unique(false)->change();
```

<a id="postgresql-column-modifications" name="postgresql-column-modifications"></a>
#### PostgreSQL 列修改

在 PostgreSQL 上更改列的类型时，可以使用 `using` 修饰符来指定用于转换现有值的表达式：

```php
Schema::table('users', function (Blueprint $table) {
    $table->date('birthday')->using('birthday::date')->change();
});
```

<a id="renaming-columns" name="renaming-columns"></a>
### 重命名列

要重命名列，可以使用 Schema 构造器提供的 `renameColumn` 方法：

```php
Schema::table('users', function (Blueprint $table) {
    $table->renameColumn('from', 'to');
});
```

<a id="dropping-columns" name="dropping-columns"></a>
### 删除列

要删除列，可以使用 Schema 构造器上的 `dropColumn` 方法：

```php
Schema::table('users', function (Blueprint $table) {
    $table->dropColumn('votes');
});
```

你可以通过向 `dropColumn` 方法传递一个列名数组，从表中一次删除多个列：

```php
Schema::table('users', function (Blueprint $table) {
    $table->dropColumn(['votes', 'avatar', 'location']);
});
```

<a id="available-command-aliases" name="available-command-aliases"></a>
#### 可用的命令别名

Laravel 提供了几个与删除常见类型列相关的便捷方法。下表介绍了其中的每一个方法：

<div class="overflow-auto">

| 命令 | 描述 |
| --- | --- |
| `$table->dropMorphs('morphable');` | 删除 `morphable_type` 和 `morphable_id` 列。 |
| `$table->dropRememberToken();` | 删除 `remember_token` 列。 |
| `$table->dropSoftDeletes();` | 删除 `deleted_at` 列。 |
| `$table->dropSoftDeletesTz();` | `dropSoftDeletes()` 方法的别名。 |
| `$table->dropTimestamps();` | 删除 `created_at` 和 `updated_at` 列。 |
| `$table->dropTimestampsTz();` | `dropTimestamps()` 方法的别名。 |

</div>

<a id="indexes" name="indexes"></a>
## 索引

<a id="creating-indexes" name="creating-indexes"></a>
### 创建索引

Laravel 的 Schema 构造器支持多种类型的索引。以下示例创建了一个新的 `email` 列，并指定其值应唯一。为了创建该索引，我们可以在列定义后链式调用 `unique` 方法：

```php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

Schema::table('users', function (Blueprint $table) {
    $table->string('email')->unique();
});
```

或者，你也可以在定义列之后再创建索引。为此，你应该在 Schema 构造器蓝图上调用 `unique` 方法。该方法接受应创建唯一索引的列名：

```php
$table->unique('email');
```

你甚至可以向索引方法传递一个列名数组，以创建复合索引（组合索引）：

```php
$table->index(['account_id', 'created_at']);
```

创建索引时，Laravel 会根据表名、列名和索引类型自动生成索引名称，但你也可以向该方法传递第二个参数来自行指定索引名称：

```php
$table->unique('email', 'unique_email');
```
<a id="available-index-types" name="available-index-types"></a>
#### 可用索引类型

Laravel 的表结构构造器蓝图类提供了创建 Laravel 所支持的每种索引类型的方法。每个索引方法都接受一个可选的第二个参数来指定索引名称。如果省略该参数，索引名称将根据表名、用于建立索引的列名以及索引类型自动推导。下表列出了所有可用的索引方法：

<div class="overflow-auto">

| 命令                                             | 描述                                                   |
| ------------------------------------------------ | ------------------------------------------------------ |
| `$table->primary('id');`                         | 添加主键。                                             |
| `$table->primary(['id', 'parent_id']);`          | 添加复合主键。                                         |
| `$table->unique('email');`                       | 添加唯一索引。                                         |
| `$table->index('state');`                        | 添加索引。                                             |
| `$table->fullText('body');`                      | 添加全文索引（MariaDB / MySQL / PostgreSQL）。         |
| `$table->fullText('body')->language('english');` | 添加指定语言的全文索引（PostgreSQL）。                 |
| `$table->spatialIndex('location');`              | 添加空间索引（SQLite 除外）。                          |
| `$table->vectorIndex('embedding');`              | 添加向量索引（MariaDB / PostgreSQL）。                 |

</div>

<a id="online-index-creation" name="online-index-creation"></a>
#### 在线创建索引

默认情况下，在大表上创建索引可能会在构建索引期间锁定数据表并阻塞读写操作。使用 PostgreSQL 或 SQL Server 时，可以在索引定义上链式调用 `online` 方法，从而在不锁表的情况下创建索引，使应用在创建索引期间能够继续读写数据：

```php
$table->unique('email')->online();
```

使用 PostgreSQL 时，这会在创建索引的语句中添加 `CONCURRENTLY` 选项。使用 SQL Server 时，则会添加 `WITH (online = on)` 选项。

使用 MySQL 时，可以在索引或外键定义上链式调用 `inplace` 修饰符，以指定该操作应使用 `INPLACE` 算法：

```php
$table->index('email')->inplace();

$table->foreign('user_id')->references('id')->on('users')->inplace();
```

`inplace` 修饰符可以与 `lock` 修饰符结合使用，以控制操作期间的表锁行为：

```php
$table->index('email')->inplace()->lock('none');
```

对外键操作使用 `inplace` 修饰符时，必须禁用外键检查。

请参阅 [MySQL 文档](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html)，以确定哪些操作支持 `INPLACE` 算法和锁模式。

<a id="renaming-indexes" name="renaming-indexes"></a>
### 重命名索引

要重命名索引，可以使用表结构构造器蓝图提供的 `renameIndex` 方法。该方法接受当前索引名称作为第一个参数，期望的新名称作为第二个参数：

```php
$table->renameIndex('from', 'to');
```

<a id="dropping-indexes" name="dropping-indexes"></a>
### 删除索引

要删除索引，必须指定索引名称。默认情况下，Laravel 会根据表名、被索引的列名以及索引类型自动分配索引名称。以下是一些示例：

<div class="overflow-auto">

| 命令                                                          | 描述                                      |
| ------------------------------------------------------------- | ----------------------------------------- |
| `$table->dropPrimary('users_id_primary');`                    | 从 "users" 表中删除主键。                 |
| `$table->dropUnique('users_email_unique');`                   | 从 "users" 表中删除唯一索引。             |
| `$table->dropIndex('geo_state_index');`                       | 从 "geo" 表中删除基本索引。               |
| `$table->dropFullText('posts_body_fulltext');`                | 从 "posts" 表中删除全文索引。             |
| `$table->dropSpatialIndex('geo_location_spatialindex');`      | 从 "geo" 表中删除空间索引（SQLite 除外）。 |
| `$table->dropVectorIndex('documents_embedding_vectorindex');` | 从 "documents" 表中删除向量索引。         |

</div>

如果向删除索引的方法传入一个列名数组，系统将根据表名、列名和索引类型生成符合约定的索引名称：

```php
Schema::table('geo', function (Blueprint $table) {
    $table->dropIndex(['state']); // Drops index 'geo_state_index'
});
```

<a id="foreign-key-constraints" name="foreign-key-constraints"></a>
### 外键约束

Laravel 还支持创建外键约束，用于在数据库层面强制执行引用完整性。例如，我们在 `posts` 表上定义一个 `user_id` 列，用于引用 `users` 表上的 `id` 列：

```php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

Schema::table('posts', function (Blueprint $table) {
    $table->unsignedBigInteger('user_id');

    $table->foreign('user_id')->references('id')->on('users');
});
```

由于这种语法较为繁琐，Laravel 提供了更加简洁的约定式方法，以带来更好的开发体验。使用 `foreignId` 方法创建列时，上述示例可以改写如下：

```php
Schema::table('posts', function (Blueprint $table) {
    $table->foreignId('user_id')->constrained();
});
```

`foreignId` 方法会创建一个等效于 `UNSIGNED BIGINT` 类型的列，而 `constrained` 方法将使用约定来确定所引用的表和列。如果你的表名不符合 Laravel 的约定，可以手动将其传给 `constrained` 方法。此外，还可以指定应分配给所生成索引的名称：

```php
Schema::table('posts', function (Blueprint $table) {
    $table->foreignId('user_id')->constrained(
        table: 'users', indexName: 'posts_user_id'
    );
});
```

你还可以为约束的 “on delete” 和 “on update” 属性指定期望执行的操作：

```php
$table->foreignId('user_id')
    ->constrained()
    ->onUpdate('cascade')
    ->onDelete('cascade');
```

此外，Laravel 还为这些操作提供了另一种富有表现力的语法：

<div class="overflow-auto">

| 方法                          | 描述                       |
| ----------------------------- | -------------------------- |
| `$table->cascadeOnUpdate();`  | 更新应级联执行。           |
| `$table->restrictOnUpdate();` | 更新应受到限制。           |
| `$table->nullOnUpdate();`     | 更新应将外键值设为 null。  |
| `$table->noActionOnUpdate();` | 更新时不执行任何操作。     |
| `$table->cascadeOnDelete();`  | 删除应级联执行。           |
| `$table->restrictOnDelete();` | 删除应受到限制。           |
| `$table->nullOnDelete();`     | 删除应将外键值设为 null。  |
| `$table->noActionOnDelete();` | 如果存在子记录，则阻止删除。 |

</div>

任何额外的[列修饰符](#column-modifiers)都必须在 `constrained` 方法之前调用：

```php
$table->foreignId('user_id')
    ->nullable()
    ->constrained();
```

<a id="dropping-foreign-keys" name="dropping-foreign-keys"></a>
#### 删除外键

要删除外键，可以使用 `dropForeign` 方法，并将要删除的外键约束名称作为参数传入。外键约束使用与索引相同的命名约定。换句话说，外键约束名称基于表名和约束中的列名，后跟 "\_foreign" 后缀：

```php
$table->dropForeign('posts_user_id_foreign');
```

或者，你也可以向 `dropForeign` 方法传入一个包含外键所在列名的数组。该数组将使用 Laravel 的约束命名约定转换为外键约束名称：

```php
$table->dropForeign(['user_id']);
```

<a id="toggling-foreign-key-constraints" name="toggling-foreign-key-constraints"></a>
#### 切换外键约束

你可以使用以下方法在数据库迁移中启用或禁用外键约束：

```php
Schema::enableForeignKeyConstraints();

Schema::disableForeignKeyConstraints();

Schema::withoutForeignKeyConstraints(function () {
    // Constraints disabled within this closure...
});
```

> [!WARNING]
> SQLite 默认禁用外键约束。使用 SQLite 时，在尝试在数据库迁移中创建外键之前，请务必在数据库配置中[启用外键支持](/php/docs/13.x/database#configuration)。

<a id="events" name="events"></a>
## 事件

为了方便起见，每次数据库迁移操作都会分发一个[事件](/php/docs/13.x/events)。除 `SchemaDumped` 和 `SchemaLoaded` 之外，以下所有事件均实现了 `Illuminate\Contracts\Database\Events\MigrationEvent` 接口：

<div class="overflow-auto">

| 类                                               | 描述                                       |
| ------------------------------------------------ | ------------------------------------------ |
| `Illuminate\Database\Events\DatabaseRefreshed`   | `migrate:fresh` 或 `migrate:refresh` 命令已完成。 |
| `Illuminate\Database\Events\MigrationsStarted`   | 一批数据库迁移即将执行。                   |
| `Illuminate\Database\Events\MigrationsEnded`     | 一批数据库迁移已执行完成。                 |
| `Illuminate\Database\Events\MigrationStarted`    | 单个数据库迁移即将执行。                   |
| `Illuminate\Database\Events\MigrationEnded`      | 单个数据库迁移已执行完成。                 |
| `Illuminate\Database\Events\MigrationFailed`     | 单个数据库迁移执行失败。                   |
| `Illuminate\Database\Events\NoPendingMigrations` | 数据库迁移命令未发现待执行的迁移。         |
| `Illuminate\Database\Events\SchemaDumped`        | 数据库结构转储已完成。                     |
| `Illuminate\Database\Events\SchemaLoaded`        | 现有的数据库结构转储已加载。               |

</div>
