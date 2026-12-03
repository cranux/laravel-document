# Eloquent：入门

- [简介](#introduction)
- [生成模型类](#generating-model-classes)
- [Eloquent 模型约定](#eloquent-model-conventions)
    - [表名](#table-names)
    - [主键](#primary-keys)
    - [UUID 和 ULID 键](#uuid-and-ulid-keys)
    - [时间戳](#timestamps)
    - [数据库连接](#database-connections)
    - [默认属性值](#default-attribute-values)
    - [写入后刷新属性](#refreshing-attributes-after-writes)
    - [配置 Eloquent 严格模式](#configuring-eloquent-strictness)
- [检索模型](#retrieving-models)
    - [集合](#collections)
    - [结果分块](#chunking-results)
    - [使用惰性集合分块](#chunking-using-lazy-collections)
    - [游标](#cursors)
    - [高级子查询](#advanced-subqueries)
- [检索单个模型 / 聚合](#retrieving-single-models)
    - [检索或创建模型](#retrieving-or-creating-models)
    - [检索聚合](#retrieving-aggregates)
- [插入和更新模型](#inserting-and-updating-models)
    - [插入](#inserts)
    - [更新](#updates)
    - [批量赋值](#mass-assignment)
    - [更新或插入（Upserts）](#upserts)
- [删除模型](#deleting-models)
    - [软删除](#soft-deleting)
    - [查询软删除模型](#querying-soft-deleted-models)
- [修剪模型](#pruning-models)
- [复制模型](#replicating-models)
- [查询作用域](#query-scopes)
    - [全局作用域](#global-scopes)
    - [局部作用域](#local-scopes)
    - [待定属性](#pending-attributes)
    - [查询后回调](#after-query-callbacks)
- [比较模型](#comparing-models)
- [事件](#events)
    - [使用闭包](#events-using-closures)
    - [观察者](#observers)
    - [静默事件](#muting-events)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 包含 Eloquent，这是一个对象关系映射器（ORM），让你可以愉快地与数据库交互。在使用 Eloquent 时，每张数据库表都有一个对应的「模型（Model）」用于与该表交互。除了从数据库表中检索记录外，Eloquent 模型还允许你向表中插入、更新和删除记录。

> [!NOTE]
> 在开始之前，请务必在应用程序的 `config/database.php` 配置文件中配置数据库连接。有关配置数据库的更多信息，请查阅[数据库配置文档](/php/docs/13.x/database#configuration)。

<a id="generating-model-classes" name="generating-model-classes"></a>
## 生成模型类

首先，让我们创建一个 Eloquent 模型。模型通常位于 `app\Models` 目录中，并继承自 `Illuminate\Database\Eloquent\Model` 类。你可以使用 `make:model` [Artisan 命令](/php/docs/13.x/artisan)来生成一个新的模型：

```shell
php artisan make:model Flight
```

如果你想在生成模型的同时生成一个[数据库迁移](/php/docs/13.x/migrations)，可以使用 `--migration` 或 `-m` 选项：

```shell
php artisan make:model Flight --migration
```

你还可以在生成模型时同时生成各种其他类型的类，例如工厂（factories）、填充器（seeders）、策略（policies）、控制器和表单请求（form requests）。此外，这些选项可以组合使用，一次创建多个类：

```shell
# Generate a model and a FlightFactory class...
php artisan make:model Flight --factory
php artisan make:model Flight -f

# Generate a model and a FlightSeeder class...
php artisan make:model Flight --seed
php artisan make:model Flight -s

# Generate a model and a FlightController class...
php artisan make:model Flight --controller
php artisan make:model Flight -c

# Generate a model, FlightController resource class, and form request classes...
php artisan make:model Flight --controller --resource --requests
php artisan make:model Flight -crR

# Generate a model and a FlightPolicy class...
php artisan make:model Flight --policy

# Generate a model and a migration, factory, seeder, and controller...
php artisan make:model Flight -mfsc

# Shortcut to generate a model, migration, factory, seeder, policy, controller, and form requests...
php artisan make:model Flight --all
php artisan make:model Flight -a

# Generate a pivot model...
php artisan make:model Member --pivot
php artisan make:model Member -p
```

<a id="inspecting-models" name="inspecting-models"></a>
#### 检查模型

有时仅靠浏览代码很难确定模型所有可用的属性和关联关系。此时，你可以尝试使用 `model:show` Artisan 命令，它能方便地展示模型所有属性和关联关系的概览：

```shell
php artisan model:show Flight
```

<a id="eloquent-model-conventions" name="eloquent-model-conventions"></a>
## Eloquent 模型约定

`make:model` 命令生成的模型将放置在 `app/Models` 目录中。让我们来看一个基础的模型类，并讨论 Eloquent 的一些关键约定：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Flight extends Model
{
    // ...
}
```

<a id="table-names" name="table-names"></a>
### 表名

浏览完上面的示例后，你可能注意到我们并没有告诉 Eloquent `Flight` 模型对应哪张数据库表。按照约定，除非显式指定其他名称，否则类名的「蛇形命名（snake case）」复数形式将被用作表名。因此，在这个例子中，Eloquent 会假定 `Flight` 模型将记录存储在 `flights` 表中，而 `AirTrafficController` 模型则会将记录存储在 `air_traffic_controllers` 表中。

如果你的模型对应的数据库表不符合这一约定，你可以使用 `Table` Attribute 手动指定模型的表名：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Table;
use Illuminate\Database\Eloquent\Model;

#[Table('my_flights')]
class Flight extends Model
{
    // ...
}
```


<a id="primary-keys" name="primary-keys"></a>
### 主键

Eloquent 还会假定每个模型对应的数据库表都有一个名为 `id` 的主键列。如有需要，你可以在 `Table` Attribute 上使用 `key` 参数指定作为模型主键的其他列：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Table;
use Illuminate\Database\Eloquent\Model;

#[Table(key: 'flight_id')]
class Flight extends Model
{
    // ...
}
```

此外，Eloquent 假定主键是一个自增整数值，这意味着 Eloquent 会自动将主键转换为整数类型。如果你希望使用非自增或非数字的主键，你应该在 `Table` Attribute 上指定 `keyType` 和 `incrementing` 参数：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Table;
use Illuminate\Database\Eloquent\Model;

#[Table(key: 'uuid', keyType: 'string', incrementing: false)]
class Flight extends Model
{
    // ...
}
```

如果你只需要禁用自增 ID，可以使用 `WithoutIncrementing` Attribute：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\WithoutIncrementing;
use Illuminate\Database\Eloquent\Model;

#[WithoutIncrementing]
class Flight extends Model
{
    // ...
}
```

<a id="composite-primary-keys" name="composite-primary-keys"></a>
#### 「复合」主键

Eloquent 要求每个模型至少有一个可作为主键的唯一标识「ID」。Eloquent 模型不支持「复合」主键。不过，除了表的唯一标识主键之外，你还可以自由地为数据库表添加额外的多列唯一索引。

<a id="uuid-and-ulid-keys" name="uuid-and-ulid-keys"></a>
### UUID 和 ULID 键

除了使用自增整数作为 Eloquent 模型的主键外，你还可以选择使用 UUID。UUID 是长度为 36 个字符的通用唯一字母数字标识符。

如果你想让模型使用 UUID 键而不是自增整数键，可以在模型上使用 `Illuminate\Database\Eloquent\Concerns\HasUuids` Trait。当然，你应该确保模型具有[等效于 UUID 的主键列](/php/docs/13.x/migrations#column-method-uuid)：

```php
use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Model;

class Article extends Model
{
    use HasUuids;

    // ...
}

$article = Article::create(['title' => 'Traveling to Europe']);

$article->id; // "018f2b5c-6a7f-7b12-9d6f-2f8a4e0c9c11"
```

默认情况下，`HasUuids` Trait 将为你的模型生成 [UUIDv7](/php/docs/13.x/strings#method-str-uuid7) 标识符。由于这些 UUID 可以按字典序排序，因此它们在建立索引的数据库存储中更加高效。

你可以通过在模型上定义 `newUniqueId` 方法来重写给定模型的 UUID 生成过程。此外，你还可以通过在模型上定义 `uniqueIds` 方法来指定哪些列应该接收 UUID：

```php
use Ramsey\Uuid\Uuid;

/**
 * Generate a new UUID for the model.
 */
public function newUniqueId(): string
{
    return (string) Uuid::uuid4();
}

/**
 * Get the columns that should receive a unique identifier.
 *
 * @return array<int, string>
 */
public function uniqueIds(): array
{
    return ['id', 'discount_code'];
}
```

如果你愿意，可以选择使用「ULID」来代替 UUID。ULID 与 UUID 类似；不过，它们的长度只有 26 个字符。与有序 UUID 一样，ULID 也可以按字典序排序，以便高效建立数据库索引。要使用 ULID，你应该在模型上使用 `Illuminate\Database\Eloquent\Concerns\HasUlids` Trait。你还应该确保模型具有[等效于 ULID 的主键列](/php/docs/13.x/migrations#column-method-ulid)：

```php
use Illuminate\Database\Eloquent\Concerns\HasUlids;
use Illuminate\Database\Eloquent\Model;

class Article extends Model
{
    use HasUlids;

    // ...
}

$article = Article::create(['title' => 'Traveling to Asia']);

$article->id; // "01gd4d3tgrrfqeda94gdbtdk5c"
```

<a id="timestamps" name="timestamps"></a>
### 时间戳

默认情况下，Eloquent 期望模型对应的数据库表中存在 `created_at` 和 `updated_at` 列。当模型被创建或更新时，Eloquent 会自动设置这些列的值。如果你不希望由 Eloquent 自动管理这些列，可以在模型的 `Table` Attribute 上将 `timestamps` 设置为 `false`：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Table;
use Illuminate\Database\Eloquent\Model;

#[Table(timestamps: false)]
class Flight extends Model
{
    // ...
}
```

如果你只需要禁用时间戳，可以使用 `WithoutTimestamps` Attribute：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\WithoutTimestamps;
use Illuminate\Database\Eloquent\Model;

#[WithoutTimestamps]
class Flight extends Model
{
    // ...
}
```

如果你需要自定义模型时间戳的格式，可以在 `Table` Attribute 上使用 `dateFormat` 参数。这决定了日期属性在数据库中的存储方式：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Table;
use Illuminate\Database\Eloquent\Model;

#[Table(dateFormat: 'U')]
class Flight extends Model
{
    // ...
}
```

如果你只需要定义日期格式，可以使用 `DateFormat` Attribute：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\DateFormat;
use Illuminate\Database\Eloquent\Model;

#[DateFormat('U')]
class Flight extends Model
{
    // ...
}
```

如果你需要自定义用于存储时间戳的列名，可以在模型上定义 `CREATED_AT` 和 `UPDATED_AT` 常量：

```php
<?php

class Flight extends Model
{
    /**
     * The name of the "created at" column.
     *
     * @var string|null
     */
    public const CREATED_AT = 'creation_date';

    /**
     * The name of the "updated at" column.
     *
     * @var string|null
     */
    public const UPDATED_AT = 'updated_date';
}
```

如果你想在不修改模型 `updated_at` 时间戳的情况下执行模型操作，可以在传递给 `withoutTimestamps` 方法的闭包中操作该模型：

```php
Model::withoutTimestamps(fn () => $post->increment('reads'));
```

<a id="database-connections" name="database-connections"></a>
### 数据库连接

默认情况下，所有 Eloquent 模型都将使用为应用程序配置的默认数据库连接。如果你想在与特定模型交互时指定应使用的其他连接，可以使用 `Connection` Attribute：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Connection;
use Illuminate\Database\Eloquent\Model;

#[Connection('mysql')]
class Flight extends Model
{
    // ...
}
```

<a id="default-attribute-values" name="default-attribute-values"></a>
### 默认属性值

默认情况下，新实例化的模型实例不包含任何属性值。如果你想为模型的某些属性定义默认值，可以在模型上定义 `$attributes` 属性。放置在 `$attributes` 数组中的属性值应采用其原始的「可存储」格式，就像它们刚从数据库中读取一样：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Flight extends Model
{
    /**
     * The model's default values for attributes.
     *
     * @var array<string, mixed>
     */
    protected $attributes = [
        'options' => '[]',
        'delayed' => false,
    ];
}
```

<a id="refreshing-attributes-after-writes" name="refreshing-attributes-after-writes"></a>
### 写入后刷新属性

如果你的数据库包含生成列（generated columns），你可以配置 Eloquent 在插入或更新模型后刷新特定属性。为此，请在模型上定义 `Refreshes` Attribute：

```php
use Illuminate\Database\Eloquent\Attributes\Refreshes;

#[Refreshes('name')]
class User extends Model
{
    // ...
}
```

你可以以数组形式指定多个属性：

```php
#[Refreshes(['name', 'slug'])]
```

写入模型后，配置的属性将从数据库中刷新。

<a id="configuring-eloquent-strictness" name="configuring-eloquent-strictness"></a>
### 配置 Eloquent 严格模式

Laravel 提供了多个方法，允许你在各种情况下配置 Eloquent 的行为和「严格程度」。

首先，`preventLazyLoading` 方法接受一个可选的布尔参数，指示是否应阻止延迟加载（lazy loading）。例如，你可能希望仅在非生产环境中禁用延迟加载，这样即使生产代码中意外存在延迟加载的关联关系，你的生产环境仍能继续正常运行。通常，应在应用程序的 `AppServiceProvider` 的 `boot` 方法中调用此方法：

```php
use Illuminate\Database\Eloquent\Model;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Model::preventLazyLoading(! $this->app->isProduction());
}
```

此外，你可以通过调用 `preventSilentlyDiscardingAttributes` 方法，指示 Laravel 在尝试填充不可填充（unfillable）属性时抛出异常。这有助于在本地开发期间尝试设置尚未添加到模型 `fillable` 数组中的属性时，防止出现意外错误：

```php
Model::preventSilentlyDiscardingAttributes(! $this->app->isProduction());
```

<a id="retrieving-models" name="retrieving-models"></a>
## 检索模型

一旦你创建了模型及[其关联的数据库表](/php/docs/13.x/migrations#generating-migrations)，就可以开始从数据库中检索数据了。你可以将每个 Eloquent 模型视为一个强大的[查询构造器](/php/docs/13.x/queries)，让你能够流畅地查询与该模型关联的数据库表。模型的 `all` 方法将检索模型关联数据库表中的所有记录：

```php
use App\Models\Flight;

foreach (Flight::all() as $flight) {
    echo $flight->name;
}
```

<a id="building-queries" name="building-queries"></a>
#### 构建查询

Eloquent 的 `all` 方法将返回模型表中的所有结果。不过，由于每个 Eloquent 模型同时也是一个[查询构造器](/php/docs/13.x/queries)，你可以向查询添加额外的约束条件，然后调用 `get` 方法来检索结果：

```php
$flights = Flight::where('active', 1)
    ->orderBy('name')
    ->limit(10)
    ->get();
```

> [!NOTE]
> 由于 Eloquent 模型就是查询构造器，你应该查看 Laravel 的[查询构造器](/php/docs/13.x/queries)提供的所有方法。编写 Eloquent 查询时，你可以使用其中的任何方法。

<a id="refreshing-models" name="refreshing-models"></a>
#### 刷新模型

如果你已经拥有一个从数据库检索到的 Eloquent 模型实例，可以使用 `fresh` 和 `refresh` 方法「刷新」该模型。`fresh` 方法会从数据库中重新检索该模型，现有的模型实例不会受到影响：

```php
$flight = Flight::where('number', 'FR 900')->first();

$freshFlight = $flight->fresh();
```

`refresh` 方法将使用数据库中的最新数据重新填充（re-hydrate）现有模型。此外，它所有已加载的关联关系也会一并刷新：

```php
$flight = Flight::where('number', 'FR 900')->first();

$flight->number = 'FR 456';

$flight->refresh();

$flight->number; // "FR 900"
```

如果你需要在事务中刷新模型并获取悲观锁，可以使用 `refreshForUpdate` 方法。此方法使用 `FOR UPDATE` 锁重新加载模型：

```php
DB::transaction(function () use ($flight) {
    $flight->refreshForUpdate();

    // Update the locked model...
});
```

<a id="collections" name="collections"></a>
### 集合

如我们所见，像 `all` 和 `get` 这样的 Eloquent 方法会从数据库中检索多条记录。然而，这些方法返回的并不是普通的 PHP 数组，而是 `Illuminate\Database\Eloquent\Collection` 的实例。

Eloquent 的 `Collection` 类继承自 Laravel 的基础 `Illuminate\Support\Collection` 类，后者为处理数据集合提供了[各种有用的方法](/php/docs/13.x/collections#available-methods)。例如，可以使用 `reject` 方法根据所调用闭包的返回结果从集合中移除模型：

```php
$flights = Flight::where('destination', 'Paris')->get();

$flights = $flights->reject(function (Flight $flight) {
    return $flight->cancelled;
});
```

除了 Laravel 基础集合类提供的方法外，Eloquent 集合类还提供了[一些额外的方法](/php/docs/13.x/eloquent-collections#available-methods)，专门用于处理 Eloquent 模型集合。

由于 Laravel 的所有集合都实现了 PHP 的可迭代接口，你可以像遍历数组一样遍历集合：

```php
foreach ($flights as $flight) {
    echo $flight->name;
}
```
<a id="chunking-results" name="chunking-results"></a>
### 分块结果

如果你尝试通过 `all` 或 `get` 方法加载数以万计的 Eloquent 记录，应用程序可能会耗尽内存。作为替代，可以使用 `chunk` 方法更高效地处理大量模型。

`chunk` 方法会检索 Eloquent 模型的子集，并将它们传递给一个闭包进行处理。由于每次只检索当前分块的 Eloquent 模型，因此在处理大量模型时，`chunk` 方法可以显著减少内存使用：

```php
use App\Models\Flight;
use Illuminate\Database\Eloquent\Collection;

Flight::chunk(200, function (Collection $flights) {
    foreach ($flights as $flight) {
        // ...
    }
});
```

传递给 `chunk` 方法的第一个参数是你希望每个“分块”接收的记录数。作为第二个参数传递的闭包将在每次从数据库检索到分块时被调用。每次检索传递给闭包的记录分块时，都会执行一次数据库查询。

如果你根据某个列来过滤 `chunk` 方法的结果，同时又在遍历结果时更新该列，则应使用 `chunkById` 方法。在这些场景下使用 `chunk` 方法可能会导致意外和不一致的结果。在内部，`chunkById` 方法总是会检索 `id` 列大于上一个分块中最后一个模型的模型：

```php
Flight::where('departed', true)
    ->chunkById(200, function (Collection $flights) {
        $flights->each->update(['departed' => false]);
    }, column: 'id');
```

由于 `chunkById` 和 `lazyById` 方法会向正在执行的查询添加自己的 "where" 条件，因此通常应将你自己的条件在闭包中进行[逻辑分组](/php/docs/13.x/queries#logical-grouping)：

```php
Flight::where(function ($query) {
    $query->where('delayed', true)->orWhere('cancelled', true);
})->chunkById(200, function (Collection $flights) {
    $flights->each->update([
        'departed' => false,
        'cancelled' => true
    ]);
}, column: 'id');
```

<a id="chunking-using-lazy-collections" name="chunking-using-lazy-collections"></a>
### 使用惰性集合进行分块

`lazy` 方法的工作方式与 [`chunk` 方法](#chunking-results)类似，在底层都是分块执行查询。然而，`lazy` 方法不会直接将每个分块按原样传递给回调，而是返回一个扁平化的 Eloquent 模型 [LazyCollection](/php/docs/13.x/collections#lazy-collections)，让你能够像操作单个流一样与结果进行交互：

```php
use App\Models\Flight;

foreach (Flight::lazy() as $flight) {
    // ...
}
```

如果你根据某个列来过滤 `lazy` 方法的结果，同时又在遍历结果时更新该列，则应使用 `lazyById` 方法。在内部，`lazyById` 方法总是会检索 `id` 列大于上一个分块中最后一个模型的模型：

```php
Flight::where('departed', true)
    ->lazyById(200, column: 'id')
    ->each->update(['departed' => false]);
```

你可以使用 `lazyByIdDesc` 方法按 `id` 降序来过滤结果。

<a id="cursors" name="cursors"></a>
### 游标

与 `lazy` 方法类似，在遍历数以万计的 Eloquent 模型记录时，可以使用 `cursor` 方法显著减少应用程序的内存消耗。

`cursor` 方法只会执行一次数据库查询；但是，单个 Eloquent 模型直到实际遍历到它们时才会被水合（hydrated）。因此，在遍历游标期间，任何时候内存中都只会保留一个 Eloquent 模型。

> [!WARNING]
> 由于 `cursor` 方法在内存中一次仅保留一个 Eloquent 模型，因此它无法预加载关联。如果你需要预加载关联，请考虑改用 [`lazy` 方法](#chunking-using-lazy-collections)。

在内部，`cursor` 方法使用 PHP [生成器](https://www.php.net/manual/en/language.generators.overview.php)来实现这一功能：

```php
use App\Models\Flight;

foreach (Flight::where('destination', 'Zurich')->cursor() as $flight) {
    // ...
}
```

`cursor` 返回一个 `Illuminate\Support\LazyCollection` 实例。[惰性集合](/php/docs/13.x/collections#lazy-collections)允许你使用常规 Laravel 集合上提供的许多集合方法，同时每次只将单个模型加载到内存中：

```php
use App\Models\User;

$users = User::cursor()->filter(function (User $user) {
    return $user->id > 500;
});

foreach ($users as $user) {
    echo $user->id;
}
```

尽管 `cursor` 方法使用的内存远少于常规查询（因为一次只在内存中保留一个 Eloquent 模型），但它最终仍可能会耗尽内存。这[是因为 PHP 的 PDO 驱动会在内部将所有原始查询结果缓存在其缓冲区中](https://www.php.net/manual/en/mysqlinfo.concepts.buffering.php)。如果你正在处理数量非常庞大的 Eloquent 记录，请考虑改用 [`lazy` 方法](#chunking-using-lazy-collections)。

<a id="advanced-subqueries" name="advanced-subqueries"></a>
### 高级子查询

<a id="subquery-selects" name="subquery-selects"></a>
#### 子查询 Select

Eloquent 还提供高级子查询支持，允许你在单个查询中从关联表中提取信息。例如，假设我们有一张航班目的地表 `destinations` 和一张飞往各目的地的航班表 `flights`。`flights` 表包含一个 `arrived_at` 列，指示航班何时抵达目的地。

使用查询构造器的 `select` 和 `addSelect` 方法所提供的子查询功能，我们可以在单个查询中选择所有 `destinations` 以及最近抵达该目的地的航班名称：

```php
use App\Models\Destination;
use App\Models\Flight;

return Destination::addSelect(['last_flight' => Flight::select('name')
    ->whereColumn('destination_id', 'destinations.id')
    ->orderByDesc('arrived_at')
    ->limit(1)
])->get();
```

<a id="subquery-ordering" name="subquery-ordering"></a>
#### 子查询排序

此外，查询构造器的 `orderBy` 函数支持子查询。继续使用我们的航班示例，我们可以使用此功能根据最后一个航班抵达该目的地的时间对所有目的地进行排序。同样，这可以在执行单个数据库查询时完成：

```php
return Destination::orderByDesc(
    Flight::select('arrived_at')
        ->whereColumn('destination_id', 'destinations.id')
        ->orderByDesc('arrived_at')
        ->limit(1)
)->get();
```

<a id="retrieving-single-models" name="retrieving-single-models"></a>
## 检索单个模型 / 聚合

除了检索与给定查询匹配的所有记录外，你还可以使用 `find`、`first` 或 `firstWhere` 方法检索单条记录。这些方法不会返回模型集合，而是返回单个模型实例：

```php
use App\Models\Flight;

// Retrieve a model by its primary key...
$flight = Flight::find(1);

// Retrieve the first model matching the query constraints...
$flight = Flight::where('active', 1)->first();

// Alternative to retrieving the first model matching the query constraints...
$flight = Flight::firstWhere('active', 1);
```

有时，如果没有找到结果，你可能希望执行其他操作。`findOr` 和 `firstOr` 方法将返回单个模型实例，或者在没有找到结果时执行给定的闭包。闭包返回的值将被视为该方法的结果：

```php
$flight = Flight::findOr(1, function () {
    // ...
});

$flight = Flight::where('legs', '>', 3)->firstOr(function () {
    // ...
});
```

<a id="retrieving-single-column-values" name="retrieving-single-column-values"></a>
#### 检索单列值

如果你不需要整个模型，可以使用 `value` 方法从匹配查询的第一个模型中检索单个列的值。如果没有找到匹配的模型，则返回 `null`：

```php
$name = Flight::where('active', 1)->value('name');
```

`valueOrFail` 方法的行为与 `value` 类似；但是，如果没有找到结果，则会抛出 `Illuminate\Database\Eloquent\ModelNotFoundException` 异常：

```php
$name = Flight::where('active', 1)->valueOrFail('name');
```

`soleValue` 方法仅在恰有一个模型匹配查询时检索该列的值。如果没有找到结果，则会抛出 `Illuminate\Database\Eloquent\ModelNotFoundException` 异常。如果匹配的模型超过一个，则会抛出 `Illuminate\Database\MultipleRecordsFoundException` 异常：

```php
$name = Flight::where('number', 'FR 900')->soleValue('name');
```

<a id="not-found-exceptions" name="not-found-exceptions"></a>
#### 未找到异常

有时，如果找不到模型，你可能希望抛出异常。这在路由或控制器中特别有用。`findOrFail` 和 `firstOrFail` 方法将检索查询的第一个结果；但是，如果没有找到结果，则会抛出 `Illuminate\Database\Eloquent\ModelNotFoundException` 异常：

```php
$flight = Flight::findOrFail(1);

$flight = Flight::where('legs', '>', 3)->firstOrFail();
```

如果未捕获 `ModelNotFoundException` 异常，系统会自动向客户端发回 404 HTTP 响应：

```php
use App\Models\Flight;

Route::get('/api/flights/{id}', function (string $id) {
    return Flight::findOrFail($id);
});
```

<a id="retrieving-or-creating-models" name="retrieving-or-creating-models"></a>
### 检索或创建模型

`firstOrCreate` 方法将尝试使用给定的列 / 值对定位数据库记录。如果在数据库中找不到该模型，则会使用合并第一个数组参数和可选第二个数组参数所得的属性插入一条记录。

`firstOrNew` 方法与 `firstOrCreate` 类似，也会尝试在数据库中定位与给定属性匹配的记录。但是，如果找不到模型，则会返回一个新的模型实例。请注意，`firstOrNew` 返回的模型尚未持久化到数据库中。你需要手动调用 `save` 方法将其持久化：

```php
use App\Models\Flight;

// Retrieve flight by name or create it if it doesn't exist...
$flight = Flight::firstOrCreate([
    'name' => 'London to Paris'
]);

// Retrieve flight by name or create it with the name, delayed, and arrival_time attributes...
$flight = Flight::firstOrCreate(
    ['name' => 'London to Paris'],
    ['delayed' => 1, 'arrival_time' => '11:30']
);

// Retrieve flight by name or instantiate a new Flight instance...
$flight = Flight::firstOrNew([
    'name' => 'London to Paris'
]);

// Retrieve flight by name or instantiate with the name, delayed, and arrival_time attributes...
$flight = Flight::firstOrNew(
    ['name' => 'Tokyo to Sydney'],
    ['delayed' => 1, 'arrival_time' => '11:30']
);
```

<a id="retrieving-aggregates" name="retrieving-aggregates"></a>
### 检索聚合值

在与 Eloquent 模型交互时，你还可以使用 Laravel [查询构造器](/php/docs/13.x/queries)提供的 `count`、`sum`、`max` 等[聚合方法](/php/docs/13.x/queries#aggregates)。正如你所预期的，这些方法返回标量值而不是 Eloquent 模型实例：

```php
$count = Flight::where('active', 1)->count();

$max = Flight::where('active', 1)->max('price');
```

<a id="inserting-and-updating-models" name="inserting-and-updating-models"></a>
## 插入和更新模型

<a id="inserts" name="inserts"></a>
### 插入

当然，在使用 Eloquent 时，我们不仅需要从数据库中检索模型，还需要插入新记录。值得庆幸的是，Eloquent 让这变得非常简单。要向数据库中插入一条新记录，你应该实例化一个新的模型实例并在模型上设置属性。然后，在该模型实例上调用 `save` 方法：

```php
<?php

namespace App\Http\Controllers;

use App\Models\Flight;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class FlightController extends Controller
{
    /**
     * Store a new flight in the database.
     */
    public function store(Request $request): RedirectResponse
    {
        // Validate the request...

        $flight = new Flight;

        $flight->name = $request->name;

        $flight->save();

        return redirect('/flights');
    }
}
```

在这个示例中，我们将传入 HTTP 请求中的 `name` 字段赋值给 `App\Models\Flight` 模型实例的 `name` 属性。当我们调用 `save` 方法时，数据库中将插入一条记录。调用 `save` 方法时，模型的 `created_at` 和 `updated_at` 时间戳会自动设置，因此无需手动设置它们。

如果你想在数据库事务中保存模型，可以使用 `saveOrFail` 方法。如果在保存过程中抛出异常，事务将自动回滚：

```php
$flight->saveOrFail();
```

或者，你可以使用 `create` 方法通过一条 PHP 语句“保存”一个新模型。`create` 方法会将已插入的模型实例返回给你：

```php
use App\Models\Flight;

$flight = Flight::create([
    'name' => 'London to Paris',
]);
```

但是，在使用 `create` 方法之前，你需要在模型类上指定 `Fillable` 或 `Guarded` 属性。这些属性是必需的，因为默认情况下所有 Eloquent 模型都受保护以防止批量赋值漏洞。要了解更多关于批量赋值的信息，请参阅[批量赋值文档](#mass-assignment)。

<a id="updates" name="updates"></a>
### 更新

`save` 方法也可用于更新数据库中已存在的模型。要更新模型，你应该先检索它并设置任何你想更新的属性。然后，你应该调用该模型的 `save` 方法。同样，`updated_at` 时间戳会自动更新，因此无需手动设置它的值：

```php
use App\Models\Flight;

$flight = Flight::find(1);

$flight->name = 'Paris to London';

$flight->save();
```

如果你想在数据库事务中更新模型，可以使用 `updateOrFail` 方法。如果在更新过程中抛出异常，事务将自动回滚：

```php
$flight->updateOrFail(['name' => 'Paris to London']);
```

有时，你可能需要更新现有模型，或者在不存在匹配模型时创建新模型。与 `firstOrCreate` 方法一样，`updateOrCreate` 方法会持久化模型，因此无需手动调用 `save` 方法。

在下面的示例中，如果存在 `departure` 为 `Oakland` 且 `destination` 为 `San Diego` 的航班，其 `price` 和 `discounted` 列将被更新。如果不存在此类航班，则会创建一个新航班，其属性由第一个参数数组与第二个参数数组合并而成：

```php
$flight = Flight::updateOrCreate(
    ['departure' => 'Oakland', 'destination' => 'San Diego'],
    ['price' => 99, 'discounted' => 1]
);
```

当使用诸如 `firstOrCreate` 或 `updateOrCreate` 等方法时，你可能不知道是创建了新模型还是更新了现有模型。`wasRecentlyCreated` 属性用于指示模型是否是在其当前生命周期中创建的：

```php
$flight = Flight::updateOrCreate(
    // ...
);

if ($flight->wasRecentlyCreated) {
    // New flight record was inserted...
}
```

<a id="mass-updates" name="mass-updates"></a>
#### 批量更新

也可以对匹配给定查询的模型执行更新。在这个示例中，所有 `active` 且 `destination` 为 `San Diego` 的航班都将被标记为延误：

```php
Flight::where('active', 1)
    ->where('destination', 'San Diego')
    ->update(['delayed' => 1]);
```

`update` 方法接收一个表示应更新的列的键值对数组。`update` 方法返回受影响的行数。

> [!WARNING]
> 当通过 Eloquent 发起批量更新时，被更新的模型不会触发 `saving`、`saved`、`updating` 和 `updated` 模型事件。这是因为在发起批量更新时，实际上从未检索过这些模型。

<a id="examining-attribute-changes" name="examining-attribute-changes"></a>
#### 检查属性变更

Eloquent 提供了 `isDirty`、`isClean` 和 `wasChanged` 方法来检查模型的内部状态，并确定其属性自最初检索模型以来发生了怎样的变化。

`isDirty` 方法用于确定自检索模型以来是否有任何模型属性发生了更改。你可以向 `isDirty` 方法传递特定属性名称或属性数组，以确定其中是否有任何属性处于“脏（dirty）”状态。`isClean` 方法用于确定某个属性自检索模型以来是否保持未更改。该方法也接受一个可选的属性参数：

```php
use App\Models\User;

$user = User::create([
    'first_name' => 'Taylor',
    'last_name' => 'Otwell',
    'title' => 'Developer',
]);

$user->title = 'Painter';

$user->isDirty(); // true
$user->isDirty('title'); // true
$user->isDirty('first_name'); // false
$user->isDirty(['first_name', 'title']); // true

$user->isClean(); // false
$user->isClean('title'); // false
$user->isClean('first_name'); // true
$user->isClean(['first_name', 'title']); // false

$user->save();

$user->isDirty(); // false
$user->isClean(); // true
```

`wasChanged` 方法用于确定在当前请求周期内上次保存模型时是否有任何属性发生了更改。如果需要，你可以传递一个属性名称，以查看特定属性是否发生了更改：

```php
$user = User::create([
    'first_name' => 'Taylor',
    'last_name' => 'Otwell',
    'title' => 'Developer',
]);

$user->title = 'Painter';

$user->save();

$user->wasChanged(); // true
$user->wasChanged('title'); // true
$user->wasChanged(['title', 'slug']); // true
$user->wasChanged('first_name'); // false
$user->wasChanged(['first_name', 'title']); // true
```

`getOriginal` 方法返回一个包含模型原始属性的数组，无论自检索以来模型是否发生了任何更改。如果需要，你可以传递特定的属性名称以获取特定属性的原始值：

```php
$user = User::find(1);

$user->name; // John
$user->email; // john@example.com

$user->name = 'Jack';
$user->name; // Jack

$user->getOriginal('name'); // John
$user->getOriginal(); // Array of original attributes...
```

`getChanges` 方法返回一个包含上次保存模型时发生更改的属性的数组，而 `getPrevious` 方法返回一个包含上次保存模型之前的原始属性值的数组：

```php
$user = User::find(1);

$user->name; // John
$user->email; // john@example.com

$user->update([
    'name' => 'Jack',
    'email' => 'jack@example.com',
]);

$user->getChanges();

/*
    [
        'name' => 'Jack',
        'email' => 'jack@example.com',
    ]
*/

$user->getPrevious();

/*
    [
        'name' => 'John',
        'email' => 'john@example.com',
    ]
*/
```
<a id="mass-assignment" name="mass-assignment"></a>
### 批量赋值

你可以使用 `create` 方法通过单条 PHP 语句来「保存」一个新模型。该方法会返回插入的模型实例：

```php
use App\Models\Flight;

$flight = Flight::create([
    'name' => 'London to Paris',
]);
```

不过，在使用 `create` 方法之前，你需要在模型类上指定 `Fillable` 或 `Guarded` 特性（Attribute）。之所以需要这些特性，是因为所有 Eloquent 模型默认都开启了批量赋值漏洞防护。

当用户传入了非预期的 HTTP 请求字段，并且该字段意外修改了数据库中的某个列时，就会发生批量赋值漏洞。例如，恶意用户可能会通过 HTTP 请求发送一个 `is_admin` 参数，随后该参数被传入模型的 `create` 方法，从而使该用户将自己提权为管理员。

因此，在开始之前，你应当定义哪些模型属性允许被批量赋值。你可以在模型上使用 `Fillable` 特性来实现。例如，让我们将 `Flight` 模型的 `name` 属性设为可批量赋值：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Fillable;
use Illuminate\Database\Eloquent\Model;

#[Fillable(['name'])]
class Flight extends Model
{
    // ...
}
```

一旦指定了哪些属性允许批量赋值，你就可以使用 `create` 方法向数据库中插入新记录。`create` 方法会返回新创建的模型实例：

```php
$flight = Flight::create(['name' => 'London to Paris']);
```

如果你已经拥有一个模型实例，可以使用 `fill` 方法通过属性数组为其填充数据：

```php
$flight->fill(['name' => 'Amsterdam to Frankfurt']);
```

<a id="mass-assignment-json-columns" name="mass-assignment-json-columns"></a>
#### 批量赋值与 JSON 列

在对 JSON 列进行赋值时，每个列的可批量赋值键名都必须在模型的 `Fillable` 特性中指定。出于安全考虑，在使用 `Guarded` 特性时，Laravel 不支持更新嵌套的 JSON 属性：

```php
use Illuminate\Database\Eloquent\Attributes\Fillable;

#[Fillable(['options->enabled'])]
class Flight extends Model
{
    // ...
}
```

<a id="allowing-mass-assignment" name="allowing-mass-assignment"></a>
#### 允许全部批量赋值

如果你想让所有属性都允许批量赋值，可以在模型上使用 `Unguarded` 特性。如果你选择取消模型的批量赋值保护，则应格外小心，始终手动构造传递给 Eloquent 的 `fill`、`create` 和 `update` 方法的数组：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Unguarded;
use Illuminate\Database\Eloquent\Model;

#[Unguarded]
class Flight extends Model
{
    // ...
}
```

<a id="mass-assignment-exceptions" name="mass-assignment-exceptions"></a>
#### 批量赋值异常

默认情况下，执行批量赋值操作时，未包含在 `Fillable` 特性中的属性会被静默丢弃。在生产环境中这是预期行为；但在本地开发期间，这可能会让人困惑为什么模型更改没有生效。

如果你愿意，可以调用 `preventSilentlyDiscardingAttributes` 方法，指示 Laravel 在尝试填充不可批量赋值的属性时抛出异常。通常，该方法应在应用程序的 `AppServiceProvider` 类的 `boot` 方法中调用：

```php
use Illuminate\Database\Eloquent\Model;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Model::preventSilentlyDiscardingAttributes($this->app->isLocal());
}
```

<a id="upserts" name="upserts"></a>
### Upsert（更新或插入）

Eloquent 的 `upsert` 方法可用于在单个原子操作中更新或创建记录。该方法的第一个参数包含要插入或更新的值，第二个参数列出在关联表中唯一标识记录的列。第三个（也是最后一个）参数是一个数组，指定当数据库中已存在匹配记录时应当更新的列。如果模型启用了时间戳，`upsert` 方法会自动设置 `created_at` 和 `updated_at` 时间戳：

```php
Flight::upsert([
    ['departure' => 'Oakland', 'destination' => 'San Diego', 'price' => 99],
    ['departure' => 'Chicago', 'destination' => 'New York', 'price' => 150]
], uniqueBy: ['departure', 'destination'], update: ['price']);
```

> [!WARNING]
> 除 SQL Server 外，所有数据库都要求 `upsert` 方法第二个参数中的列具有「primary」或「unique」索引。此外，MariaDB 和 MySQL 数据库驱动会忽略 `upsert` 方法的第二个参数，并始终使用表的「primary」和「unique」索引来检测已存在的记录。

<a id="deleting-models" name="deleting-models"></a>
## 删除模型

要删除模型，可以在模型实例上调用 `delete` 方法：

```php
use App\Models\Flight;

$flight = Flight::find(1);

$flight->delete();
```

如果你想在数据库事务中删除模型，可以使用 `deleteOrFail` 方法。如果在删除过程中抛出异常，事务将自动回滚：

```php
$flight->deleteOrFail();
```

<a id="deleting-an-existing-model-by-its-primary-key" name="deleting-an-existing-model-by-its-primary-key"></a>
#### 通过主键删除现有模型

在上面的示例中，我们在调用 `delete` 方法之前先从数据库中检索了模型。不过，如果你知道模型的主键，则可以通过调用 `destroy` 方法来直接删除模型，而无需显式检索它。除了接受单个主键之外，`destroy` 方法还接受多个主键、主键数组或主键的[集合](/php/docs/13.x/collections)：

```php
Flight::destroy(1);

Flight::destroy(1, 2, 3);

Flight::destroy([1, 2, 3]);

Flight::destroy(collect([1, 2, 3]));
```

如果你正在使用[软删除模型](#soft-deleting)，可以通过 `forceDestroy` 方法永久删除模型：

```php
Flight::forceDestroy(1);
```

> [!NOTE]
> `destroy` 方法会逐个加载每个模型并调用 `delete` 方法，以便为每个模型正确触发 `deleting` 和 `deleted` 事件。

<a id="deleting-models-using-queries" name="deleting-models-using-queries"></a>
#### 使用查询删除模型

当然，你也可以构建 Eloquent 查询来删除符合查询条件的所有模型。在这个示例中，我们将删除所有标记为非活跃状态的航班。与批量更新一样，批量删除不会为被删除的模型触发模型事件：

```php
$deleted = Flight::where('active', 0)->delete();
```

要删除表中的所有模型，可以执行不添加任何条件的查询：

```php
$deleted = Flight::query()->delete();
```

> [!WARNING]
> 当通过 Eloquent 执行批量删除语句时，不会为被删除的模型触发 `deleting` 和 `deleted` 模型事件。这是因为在执行删除语句时实际上并未检索这些模型。

<a id="soft-deleting" name="soft-deleting"></a>
### 软删除

除了真正从数据库中移除记录外，Eloquent 还可以对模型进行「软删除」。当模型被软删除时，它们并不会真正从数据库中移除，而是在模型上设置一个 `deleted_at` 属性，指示模型被「删除」的日期和时间。要为模型启用软删除，请将 `Illuminate\Database\Eloquent\SoftDeletes` Trait 添加到模型中：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\SoftDeletes;

class Flight extends Model
{
    use SoftDeletes;
}
```

> [!NOTE]
> `SoftDeletes` Trait 会自动为你将 `deleted_at` 属性转换为 `DateTime` / `Carbon` 实例。

你还应该在数据库表中添加 `deleted_at` 列。Laravel [表结构构造器](/php/docs/13.x/migrations)提供了一个辅助方法来创建此列：

```php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

Schema::table('flights', function (Blueprint $table) {
    $table->softDeletes();
});

Schema::table('flights', function (Blueprint $table) {
    $table->dropSoftDeletes();
});
```

现在，当你在模型上调用 `delete` 方法时，`deleted_at` 列将被设置为当前的日期和时间，而该模型的数据库记录仍会保留在表中。当查询使用软删除的模型时，被软删除的模型会自动从所有查询结果中排除。

要确定给定的模型实例是否已被软删除，可以使用 `trashed` 方法：

```php
if ($flight->trashed()) {
    // ...
}
```

<a id="restoring-soft-deleted-models" name="restoring-soft-deleted-models"></a>
#### 恢复软删除的模型

有时你可能希望「取消删除」一个被软删除的模型。要恢复软删除的模型，可以在模型实例上调用 `restore` 方法。`restore` 方法会将模型的 `deleted_at` 列设置为 `null`：

```php
$flight->restore();
```

你也可以在查询中使用 `restore` 方法来恢复多个模型。同样，与其他「批量」操作一样，这不会为被恢复的模型触发任何模型事件：

```php
Flight::withTrashed()
    ->where('airline_id', 1)
    ->restore();
```

在构建[关联](/php/docs/13.x/eloquent-relationships)查询时，也可以使用 `restore` 方法：

```php
$flight->history()->restore();
```

<a id="permanently-deleting-models" name="permanently-deleting-models"></a>
#### 永久删除模型

有时你可能需要真正从数据库中移除某个模型。你可以使用 `forceDelete` 方法从数据库表中永久移除已软删除的模型：

```php
$flight->forceDelete();
```

在构建 Eloquent 关联查询时，也可以使用 `forceDelete` 方法：

```php
$flight->history()->forceDelete();
```

<a id="querying-soft-deleted-models" name="querying-soft-deleted-models"></a>
### 查询软删除的模型

<a id="including-soft-deleted-models" name="including-soft-deleted-models"></a>
#### 包含软删除的模型

如上所述，软删除的模型会自动从查询结果中排除。不过，你可以通过在查询上调用 `withTrashed` 方法，强制将软删除的模型包含在查询结果中：

```php
use App\Models\Flight;

$flights = Flight::withTrashed()
    ->where('account_id', 1)
    ->get();
```

在构建[关联](/php/docs/13.x/eloquent-relationships)查询时，也可以调用 `withTrashed` 方法：

```php
$flight->history()->withTrashed()->get();
```

<a id="retrieving-only-soft-deleted-models" name="retrieving-only-soft-deleted-models"></a>
#### 仅检索软删除的模型

`onlyTrashed` 方法将**仅**检索已软删除的模型：

```php
$flights = Flight::onlyTrashed()
    ->where('airline_id', 1)
    ->get();
```

<a id="pruning-models" name="pruning-models"></a>
## 清理模型

有时你可能希望定期删除不再需要的模型。为此，可以将 `Illuminate\Database\Eloquent\Prunable` 或 `Illuminate\Database\Eloquent\MassPrunable` Trait 添加到你想要定期清理的模型中。将其中一个 Trait 添加到模型后，实现一个 `prunable` 方法，使其返回一个解析出不再需要的模型的 Eloquent 查询构造器：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Prunable;

class Flight extends Model
{
    use Prunable;

    /**
     * Get the prunable model query.
     */
    public function prunable(): Builder
    {
        return static::where('created_at', '<=', now()->minus(months: 1));
    }
}
```

将模型标记为 `Prunable` 时，你还可以在模型上定义一个 `pruning` 方法。该方法会在模型被删除之前调用。在将模型从数据库中永久移除之前，此方法可用于删除与模型关联的任何其他资源（例如存储的文件）：

```php
/**
 * Prepare the model for pruning.
 */
protected function pruning(): void
{
    // ...
}
```

配置好可清理模型后，你应在应用程序的 `routes/console.php` 文件中调度 `model:prune` Artisan 命令。你可以自由选择运行此命令的合适时间间隔：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('model:prune')->daily();
```

在底层，`model:prune` 命令会自动检测应用程序 `app/Models` 目录中的「Prunable」模型。如果你的模型位于其他位置，可以使用 `--model` 选项指定模型类名：

```php
Schedule::command('model:prune', [
    '--model' => [Address::class, Flight::class],
])->daily();
```

如果你希望在清理所有其他检测到的模型时排除某些模型，可以使用 `--except` 选项：

```php
Schedule::command('model:prune', [
    '--except' => [Address::class, Flight::class],
])->daily();
```

你可以通过带 `--pretend` 选项执行 `model:prune` 命令来测试你的 `prunable` 查询。在模拟运行（pretend）模式下，`model:prune` 命令只会报告如果实际运行该命令将会清理多少条记录：

```shell
php artisan model:prune --pretend
```

> [!WARNING]
> 如果软删除模型匹配 `prunable` 查询，它们将被永久删除（`forceDelete`）。

<a id="mass-pruning" name="mass-pruning"></a>
#### 批量清理

当模型使用 `Illuminate\Database\Eloquent\MassPrunable` Trait 标记时，模型会通过批量删除查询从数据库中删除。因此，既不会调用 `pruning` 方法，也不会触发 `deleting` 和 `deleted` 模型事件。这是因为在删除之前从未实际检索这些模型，从而使清理过程更加高效：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\MassPrunable;

class Flight extends Model
{
    use MassPrunable;

    /**
     * Get the prunable model query.
     */
    public function prunable(): Builder
    {
        return static::where('created_at', '<=', now()->minus(months: 1));
    }
}
```

<a id="replicating-models" name="replicating-models"></a>
## 复制模型

你可以使用 `replicate` 方法创建现有模型实例的未保存副本。当你拥有许多相同属性的模型实例时，此方法尤其有用：

```php
use App\Models\Address;

$shipping = Address::create([
    'type' => 'shipping',
    'line_1' => '123 Example Street',
    'city' => 'Victorville',
    'state' => 'CA',
    'postcode' => '90001',
]);

$billing = $shipping->replicate()->fill([
    'type' => 'billing'
]);

$billing->save();
```

要排除一个或多个属性不被复制到新模型，可以向 `replicate` 方法传递一个数组：

```php
$flight = Flight::create([
    'destination' => 'LAX',
    'origin' => 'LHR',
    'last_flown' => '2020-03-04 11:00:00',
    'last_pilot_id' => 747,
]);

$flight = $flight->replicate([
    'last_flown',
    'last_pilot_id'
]);
```

<a id="query-scopes" name="query-scopes"></a>
## 查询作用域

<a id="global-scopes" name="global-scopes"></a>
### 全局作用域

全局作用域允许你为给定模型的所有查询添加约束。Laravel 自身的[软删除](#soft-deleting)功能正是利用了全局作用域，从而仅从数据库中检索「未删除」的模型。编写自己的全局作用域可以提供一种便捷、简单的方式，确保给定模型的每个查询都带有特定的约束。

<a id="generating-scopes" name="generating-scopes"></a>
#### 生成作用域

要生成新的全局作用域，可以调用 `make:scope` Artisan 命令，该命令会将生成的作用域放置在应用程序的 `app/Models/Scopes` 目录中：

```shell
php artisan make:scope AncientScope
```

<a id="writing-global-scopes" name="writing-global-scopes"></a>
#### 编写全局作用域

编写全局作用域非常简单。首先，使用 `make:scope` 命令生成一个实现 `Illuminate\Database\Eloquent\Scope` 接口的类。`Scope` 接口要求你实现一个方法：`apply`。`apply` 方法可以根据需要向查询添加 `where` 约束或其他类型的子句：

```php
<?php

namespace App\Models\Scopes;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Scope;

class AncientScope implements Scope
{
    /**
     * Apply the scope to a given Eloquent query builder.
     */
    public function apply(Builder $builder, Model $model): void
    {
        $builder->where('created_at', '<', now()->minus(years: 2000));
    }
}
```

> [!NOTE]
> 如果你的全局作用域向查询的 select 子句中添加了列，你应该使用 `addSelect` 方法而不是 `select`。这可以防止意外替换查询现有的 select 子句。

<a id="applying-global-scopes" name="applying-global-scopes"></a>
#### 应用全局作用域

要为模型分配全局作用域，只需在模型上添加 `ScopedBy` 特性即可：

```php
<?php

namespace App\Models;

use App\Models\Scopes\AncientScope;
use Illuminate\Database\Eloquent\Attributes\ScopedBy;

#[ScopedBy([AncientScope::class])]
class User extends Model
{
    //
}
```

或者，你也可以通过重写模型的 `booted` 方法并调用模型的 `addGlobalScope` 方法来手动注册全局作用域。`addGlobalScope` 方法接受你的作用域实例作为唯一参数：

```php
<?php

namespace App\Models;

use App\Models\Scopes\AncientScope;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * The "booted" method of the model.
     */
    protected static function booted(): void
    {
        static::addGlobalScope(new AncientScope);
    }
}
```

将上面示例中的作用域添加到 `App\Models\User` 模型后，调用 `User::all()` 方法将执行以下 SQL 查询：

```sql
select * from `users` where `created_at` < 0021-02-18 00:00:00
```

<a id="anonymous-global-scopes" name="anonymous-global-scopes"></a>
#### 匿名全局作用域

Eloquent 还允许你使用闭包定义全局作用域，这对于不值得单独创建一个类的简单作用域尤其有用。当使用闭包定义全局作用域时，你应该提供自己选择的作用域名称作为 `addGlobalScope` 方法的第一个参数：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * The "booted" method of the model.
     */
    protected static function booted(): void
    {
        static::addGlobalScope('ancient', function (Builder $builder) {
            $builder->where('created_at', '<', now()->minus(years: 2000));
        });
    }
}
```

<a id="removing-global-scopes" name="removing-global-scopes"></a>
#### 移除全局作用域

如果你想为给定查询移除某个全局作用域，可以使用 `withoutGlobalScope` 方法。该方法接受全局作用域的类名作为唯一参数：

```php
User::withoutGlobalScope(AncientScope::class)->get();
```

或者，如果你使用闭包定义了全局作用域，则应传入你分配给该全局作用域的字符串名称：

```php
User::withoutGlobalScope('ancient')->get();
```

如果你想移除查询的多个甚至全部全局作用域，可以使用 `withoutGlobalScopes` 和 `withoutGlobalScopesExcept` 方法：

```php
// Remove all of the global scopes...
User::withoutGlobalScopes()->get();

// Remove some of the global scopes...
User::withoutGlobalScopes([
    FirstScope::class, SecondScope::class
])->get();

// Remove all global scopes except the given ones...
User::withoutGlobalScopesExcept([
    SecondScope::class,
])->get();
```

<a id="local-scopes" name="local-scopes"></a>
### 局部作用域

局部作用域允许你定义通用的查询约束集合，以便在整个应用程序中轻松复用。例如，你可能需要频繁检索所有被视为「热门」的用户。要定义作用域，请向 Eloquent 方法添加 `Scope` 特性。

作用域应始终返回同一个查询构造器实例或 `void`：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Scope;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Scope a query to only include popular users.
     */
    #[Scope]
    protected function popular(Builder $query): void
    {
        $query->where('votes', '>', 100);
    }

    /**
     * Scope a query to only include active users.
     */
    #[Scope]
    protected function active(Builder $query): void
    {
        $query->where('active', 1);
    }
}
```
<a id="utilizing-a-local-scope" name="utilizing-a-local-scope"></a>
#### 使用局部作用域

一旦定义了作用域，你就可以在查询模型时调用作用域方法。你甚至可以链式调用多个不同的作用域：

```php
use App\Models\User;

$users = User::popular()->active()->orderBy('created_at')->get();
```

通过 `or` 查询运算符组合多个 Eloquent 模型作用域时，可能需要使用闭包来实现正确的[逻辑分组](/php/docs/13.x/queries#logical-grouping)：

```php
$users = User::popular()->orWhere(function (Builder $query) {
    $query->active();
})->get();
```

不过，由于这种方式可能略显繁琐，Laravel 提供了一个“高阶” `orWhere` 方法，让你无需使用闭包即可流畅地链式调用多个作用域：

```php
$users = User::popular()->orWhere->active()->get();
```

<a id="dynamic-scopes" name="dynamic-scopes"></a>
#### 动态作用域

有时你可能希望定义一个接受参数的作用域。要开始使用，只需将额外的参数添加到作用域方法的签名中即可。作用域参数应当定义在 `$query` 参数之后：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Scope;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Scope a query to only include users of a given type.
     */
    #[Scope]
    protected function ofType(Builder $query, string $type): void
    {
        $query->where('type', $type);
    }
}
```

一旦将预期的参数添加到作用域方法的签名中，你就可以在调用该作用域时传入这些参数：

```php
$users = User::ofType('admin')->get();
```

带有特性标注的作用域方法应当声明为 `protected`。在模型类内部调用带有特性标注的作用域时，请通过查询构造器实例来调用该作用域，例如 `static::query()->ofType('admin')`，以确保调用会经过 Eloquent 的作用域处理机制。

<a id="pending-attributes" name="pending-attributes"></a>
### 待定属性

如果你想使用作用域来创建具有与该作用域约束条件相同属性的模型，可以在构建作用域查询时使用 `withAttributes` 方法：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Scope;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;

class Post extends Model
{
    /**
     * Scope the query to only include drafts.
     */
    #[Scope]
    protected function draft(Builder $query): void
    {
        $query->withAttributes([
            'hidden' => true,
        ]);
    }
}
```

`withAttributes` 方法会使用给定的属性向查询添加 `where` 条件，并且还会将这些属性添加到通过该作用域创建的任何模型中：

```php
$draft = Post::draft()->create(['title' => 'In Progress']);

$draft->hidden; // true
```

要指示 `withAttributes` 方法不向查询添加 `where` 条件，可以将 `asConditions` 参数设置为 `false`：

```php
$query->withAttributes([
    'hidden' => true,
], asConditions: false);
```

<a id="after-query-callbacks" name="after-query-callbacks"></a>
### 查询后回调

`afterQuery` 方法允许你注册一个闭包，该闭包会在查询执行完成后携带查询结果被调用。这在[局部作用域](#local-scopes)中尤其有用，因为它允许作用域修改所检索到的模型：

```php
#[Scope]
protected function matching(Builder $query, string $term): void
{
    // Add a blog post excerpt property on each Post in the resulting collection...
    $query->whereFullText('body', $term)->afterQuery(function (Collection $posts) use ($term) {
        $posts->each(fn (Post $post) => $post->excerpt = Str::excerpt($post->body, $term));
    });
}
```

<a id="comparing-models" name="comparing-models"></a>
## 比较模型

有时你可能需要判断两个模型是否“相同”。可以使用 `is` 和 `isNot` 方法快速验证两个模型是否具有相同的主键、数据表和数据库连接：

```php
if ($post->is($anotherPost)) {
    // ...
}

if ($post->isNot($anotherPost)) {
    // ...
}
```

在使用 `belongsTo`、`hasOne`、`morphTo` 和 `morphOne` [关联](/php/docs/13.x/eloquent-relationships)时，也可以使用 `is` 和 `isNot` 方法。当你希望在不发出查询以检索关联模型的情况下进行比较时，这个方法尤为有用：

```php
if ($post->author()->is($user)) {
    // ...
}
```

<a id="events" name="events"></a>
## 事件

> [!NOTE]
> 想将 Eloquent 事件直接广播到客户端应用吗？请查阅 Laravel 的[模型事件广播](/php/docs/13.x/broadcasting#model-broadcasting)。

Eloquent 模型会调度多个事件，允许你在模型生命周期的以下时刻挂钩处理：`retrieved`、`creating`、`created`、`updating`、`updated`、`saving`、`saved`、`deleting`、`deleted`、`trashed`、`forceDeleting`、`forceDeleted`、`restoring`、`restored` 以及 `replicating`。

当从数据库中检索现有模型时，会触发 `retrieved` 事件。当首次保存新模型时，会触发 `creating` 和 `created` 事件。当修改现有模型并调用 `save` 方法时，会触发 `updating` / `updated` 事件。当创建或更新模型时——即使模型的属性并未发生更改——也会触发 `saving` / `saved` 事件。以 `-ing` 结尾的事件名会在对模型的任何更改持久化之前触发，而以 `-ed` 结尾的事件则会在对模型的更改持久化之后触发。

要开始监听模型事件，可以在你的 Eloquent 模型上定义一个 `$dispatchesEvents` 属性。该属性将 Eloquent 模型生命周期的各个节点映射到你自己的[事件类](/php/docs/13.x/events)。每个模型事件类都应通过其构造函数接收受影响模型的实例：

```php
<?php

namespace App\Models;

use App\Events\UserDeleted;
use App\Events\UserSaved;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

class User extends Authenticatable
{
    use Notifiable;

    /**
     * The event map for the model.
     *
     * @var array<string, string>
     */
    protected $dispatchesEvents = [
        'saved' => UserSaved::class,
        'deleted' => UserDeleted::class,
    ];
}
```

在定义并映射 Eloquent 事件之后，你可以使用[事件监听器](/php/docs/13.x/events#defining-listeners)来处理这些事件。

> [!WARNING]
> 通过 Eloquent 执行批量更新或批量删除查询时，受影响模型的 `saved`、`updated`、`deleting` 和 `deleted` 模型事件不会被触发。这是因为在执行批量更新或删除时，模型实际上从未被检索出来。

<a id="events-using-closures" name="events-using-closures"></a>
### 使用闭包

除了使用自定义事件类之外，你还可以注册在调度各种模型事件时执行的闭包。通常，你应当在模型的 `booted` 方法中注册这些闭包：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * The "booted" method of the model.
     */
    protected static function booted(): void
    {
        static::created(function (User $user) {
            // ...
        });
    }
}
```

如果需要，你也可以在注册模型事件时使用[可队列化的匿名事件监听器](/php/docs/13.x/events#queueable-anonymous-event-listeners)。这会指示 Laravel 使用你应用的[队列](/php/docs/13.x/queues)在后台执行该模型事件监听器：

```php
use function Illuminate\Events\queueable;

static::created(queueable(function (User $user) {
    // ...
}));
```

<a id="observers" name="observers"></a>
### 观察者

<a id="defining-observers" name="defining-observers"></a>
#### 定义观察者

如果你正在监听某个模型的多个事件，可以使用观察者将所有监听器分组到一个单独的类中。观察者类的方法名对应你希望监听的 Eloquent 事件。这些方法各自接收受影响的模型作为唯一参数。`make:observer` Artisan 命令是创建新观察者类最简单的方式：

```shell
php artisan make:observer UserObserver --model=User
```

该命令会将新观察者放置在 `app/Observers` 目录中。如果该目录不存在，Artisan 会为你创建它。新生成的观察者如下所示：

```php
<?php

namespace App\Observers;

use App\Models\User;

class UserObserver
{
    /**
     * Handle the User "created" event.
     */
    public function created(User $user): void
    {
        // ...
    }

    /**
     * Handle the User "updated" event.
     */
    public function updated(User $user): void
    {
        // ...
    }

    /**
     * Handle the User "deleted" event.
     */
    public function deleted(User $user): void
    {
        // ...
    }

    /**
     * Handle the User "restored" event.
     */
    public function restored(User $user): void
    {
        // ...
    }

    /**
     * Handle the User "forceDeleted" event.
     */
    public function forceDeleted(User $user): void
    {
        // ...
    }
}
```

要注册观察者，你可以将 `ObservedBy` 特性添加到对应的模型上：

```php
use App\Observers\UserObserver;
use Illuminate\Database\Eloquent\Attributes\ObservedBy;

#[ObservedBy([UserObserver::class])]
class User extends Authenticatable
{
    //
}
```

或者，你也可以通过在希望观察的模型上调用 `observe` 方法来手动注册观察者。你可以在应用的 `AppServiceProvider` 类的 `boot` 方法中注册观察者：

```php
use App\Models\User;
use App\Observers\UserObserver;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    User::observe(UserObserver::class);
}
```

> [!NOTE]
> 观察者还可以监听其他事件，例如 `saving` 和 `retrieved`。这些事件在[事件](#events)文档中有详细说明。

<a id="observers-and-database-transactions" name="observers-and-database-transactions"></a>
#### 观察者与数据库事务

当在数据库事务中创建模型时，你可能希望指示观察者仅在数据库事务提交后才执行其事件处理器。你可以通过在观察者上实现 `ShouldHandleEventsAfterCommit` 接口来实现这一点。如果当前没有正在进行的数据库事务，事件处理器将会立即执行：

```php
<?php

namespace App\Observers;

use App\Models\User;
use Illuminate\Contracts\Events\ShouldHandleEventsAfterCommit;

class UserObserver implements ShouldHandleEventsAfterCommit
{
    /**
     * Handle the User "created" event.
     */
    public function created(User $user): void
    {
        // ...
    }
}
```

<a id="muting-events" name="muting-events"></a>
### 静默事件

有时你可能需要临时“静默”模型触发的所有事件。你可以使用 `withoutEvents` 方法来实现这一点。`withoutEvents` 方法接受一个闭包作为唯一参数。在该闭包内执行的任何代码都不会触发模型事件，且闭包返回的任何值都将由 `withoutEvents` 方法返回：

```php
use App\Models\User;

$user = User::withoutEvents(function () {
    User::findOrFail(1)->delete();

    return User::find(2);
});
```

<a id="saving-a-single-model-without-events" name="saving-a-single-model-without-events"></a>
#### 不触发事件保存单个模型

有时你可能希望在不触发任何事件的情况下“保存”给定模型。你可以使用 `saveQuietly` 方法来实现：

```php
$user = User::findOrFail(1);

$user->name = 'Victoria Faith';

$user->saveQuietly();
```

你也可以在不触发任何事件的情况下对给定模型执行“更新”、“删除”、“软删除”、“恢复”和“复制”操作：

```php
$user->deleteQuietly();
$user->forceDeleteQuietly();
$user->restoreQuietly();
```
