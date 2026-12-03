# 数据库测试

- [简介](#introduction)
    - [每次测试后重置数据库](#resetting-the-database-after-each-test)
- [模型工厂](#model-factories)
- [运行数据填充器](#running-seeders)
- [可用断言](#available-assertions)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 提供了多种实用的工具和断言，让你可以更轻松地测试数据库驱动的应用。此外，Laravel 的模型工厂和数据填充器使你能够使用应用的 Eloquent 模型和关联关系，轻松创建测试数据库记录。我们将在下面的文档中详细讨论这些强大的功能。

<a id="resetting-the-database-after-each-test" name="resetting-the-database-after-each-test"></a>
### 每次测试后重置数据库

在进一步深入之前，让我们先讨论如何在每次测试后重置数据库，以免上一次测试的数据干扰后续测试。Laravel 内置的 `Illuminate\Foundation\Testing\RefreshDatabase` Trait 可以为你处理这一问题。只需在你的测试类中使用该 Trait：

```php tab=Pest
<?php

use Illuminate\Foundation\Testing\RefreshDatabase;

pest()->use(RefreshDatabase::class);

test('basic example', function () {
    $response = $this->get('/');

    // ...
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    use RefreshDatabase;

    /**
     * A basic functional test example.
     */
    public function test_basic_example(): void
    {
        $response = $this->get('/');

        // ...
    }
}
```

如果你的数据库结构已经是最新的，`Illuminate\Foundation\Testing\RefreshDatabase` Trait 不会重新迁移数据库，而是仅在数据库事务中执行测试。因此，未使用此 Trait 的测试用例向数据库中添加的任何记录仍可能保留在数据库中。

如果你想完全重置数据库，可以改用 `Illuminate\Foundation\Testing\DatabaseMigrations` 或 `Illuminate\Foundation\Testing\DatabaseTruncation` Trait。不过，这两种方式都比 `RefreshDatabase` Trait 慢得多。

<a id="model-factories" name="model-factories"></a>
## 模型工厂

在测试时，你可能需要在执行测试之前向数据库中插入一些记录。与其在创建这些测试数据时手动指定每一列的值，Laravel 允许你使用[模型工厂](/php/docs/13.x/eloquent-factories)为每个 [Eloquent 模型](/php/docs/13.x/eloquent)定义一组默认属性。

要了解更多关于创建和使用模型工厂来生成模型的信息，请参阅完整的[模型工厂文档](/php/docs/13.x/eloquent-factories)。一旦定义好模型工厂，你就可以在测试中使用该工厂来创建模型：

```php tab=Pest
use App\Models\User;

test('models can be instantiated', function () {
    $user = User::factory()->create();

    // ...
});
```

```php tab=PHPUnit
use App\Models\User;

public function test_models_can_be_instantiated(): void
{
    $user = User::factory()->create();

    // ...
}
```

<a id="running-seeders" name="running-seeders"></a>
## 运行数据填充器

如果你想在功能测试期间使用[数据填充器](/php/docs/13.x/seeding)来填充数据库，可以调用 `seed` 方法。默认情况下，`seed` 方法会执行 `DatabaseSeeder`，而它应当会执行你所有的其他填充器。或者，你也可以向 `seed` 方法传入特定的填充器类名：

```php tab=Pest
<?php

use Database\Seeders\OrderStatusSeeder;
use Database\Seeders\TransactionStatusSeeder;
use Illuminate\Foundation\Testing\RefreshDatabase;

pest()->use(RefreshDatabase::class);

test('orders can be created', function () {
    // Run the DatabaseSeeder...
    $this->seed();

    // Run a specific seeder...
    $this->seed(OrderStatusSeeder::class);

    // ...

    // Run an array of specific seeders...
    $this->seed([
        OrderStatusSeeder::class,
        TransactionStatusSeeder::class,
        // ...
    ]);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Database\Seeders\OrderStatusSeeder;
use Database\Seeders\TransactionStatusSeeder;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    use RefreshDatabase;

    /**
     * Test creating a new order.
     */
    public function test_orders_can_be_created(): void
    {
        // Run the DatabaseSeeder...
        $this->seed();

        // Run a specific seeder...
        $this->seed(OrderStatusSeeder::class);

        // ...

        // Run an array of specific seeders...
        $this->seed([
            OrderStatusSeeder::class,
            TransactionStatusSeeder::class,
            // ...
        ]);
    }
}
```

或者，你也可以指示 Laravel 在每个使用 `RefreshDatabase` Trait 的测试之前自动填充数据库。你可以通过在基础测试类上添加 `Seed` 属性（Attribute）来实现这一点：

```php
<?php

namespace Tests;

use Illuminate\Foundation\Testing\Attributes\Seed;
use Illuminate\Foundation\Testing\TestCase as BaseTestCase;

#[Seed]
abstract class TestCase extends BaseTestCase
{
}
```

当存在 `Seed` 属性时，测试会在每个使用 `RefreshDatabase` Trait 的测试之前运行 `Database\Seeders\DatabaseSeeder` 类。不过，你也可以通过在测试类上使用 `Seeder` 属性来指定要执行的特定填充器：

```php
<?php

namespace Tests\Feature;

use Database\Seeders\OrderStatusSeeder;
use Illuminate\Foundation\Testing\Attributes\Seeder;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

#[Seeder(OrderStatusSeeder::class)]
class OrderTest extends TestCase
{
    use RefreshDatabase;

    // ...
}
```

<a id="available-assertions" name="available-assertions"></a>
## 可用断言

Laravel 为你的 [Pest](https://pestphp.com) 或 [PHPUnit](https://phpunit.de) 功能测试提供了多个数据库断言。下面我们将逐一介绍这些断言。

<a id="assert-database-count" name="assert-database-count"></a>
#### assertDatabaseCount

断言数据库中的某张表包含指定数量的记录：

```php
$this->assertDatabaseCount('users', 5);
```

你也可以传入一个包含表名及其预期记录数的数组，以便一次性断言多张表的记录数。模型类名可以代替表名使用：

```php
$this->assertDatabaseCount([
    'users' => 5,
    Post::class => 10,
]);
```

<a id="assert-database-empty" name="assert-database-empty"></a>
#### assertDatabaseEmpty

断言数据库中的某张表不包含任何记录：

```php
$this->assertDatabaseEmpty('users');
```

<a id="assert-database-has" name="assert-database-has"></a>
#### assertDatabaseHas

断言数据库中的某张表包含符合给定键 / 值查询条件的记录：

```php
$this->assertDatabaseHas('users', [
    'email' => 'sally@example.com',
]);
```

<a id="assert-database-missing" name="assert-database-missing"></a>
#### assertDatabaseMissing

断言数据库中的某张表不包含符合给定键 / 值查询条件的记录：

```php
$this->assertDatabaseMissing('users', [
    'email' => 'sally@example.com',
]);
```

<a id="assert-deleted" name="assert-deleted"></a>
#### assertSoftDeleted

可以使用 `assertSoftDeleted` 方法断言给定的 Eloquent 模型已被「软删除」：

```php
$this->assertSoftDeleted($user);
```

<a id="assert-not-deleted" name="assert-not-deleted"></a>
#### assertNotSoftDeleted

可以使用 `assertNotSoftDeleted` 方法断言给定的 Eloquent 模型尚未被「软删除」：

```php
$this->assertNotSoftDeleted($user);
```

<a id="assert-model-exists" name="assert-model-exists"></a>
#### assertModelExists

断言给定的模型或模型集合存在于数据库中：

```php
use App\Models\User;

$user = User::factory()->create();

$this->assertModelExists($user);
```

<a id="assert-model-missing" name="assert-model-missing"></a>
#### assertModelMissing

断言给定的模型或模型集合不存在于数据库中：

```php
use App\Models\User;

$user = User::factory()->create();

$user->delete();

$this->assertModelMissing($user);
```

<a id="expects-database-query-count" name="expects-database-query-count"></a>
#### expectsDatabaseQueryCount

可以在测试开始时调用 `expectsDatabaseQueryCount` 方法，以指定你期望在测试期间运行的数据库查询总次数。如果实际执行的查询次数与该预期不完全匹配，测试将会失败：

```php
$this->expectsDatabaseQueryCount(5);

// Test...
```
