# 数据库：数据填充

- [简介](#introduction)
- [编写填充器](#writing-seeders)
    - [使用模型工厂](#using-model-factories)
    - [调用其他填充器](#calling-additional-seeders)
    - [静默模型事件](#muting-model-events)
- [运行填充器](#running-seeders)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 内置了使用填充类向数据库填充数据的功能。所有填充类都存放在 `database/seeders` 目录中。默认情况下，框架已经为你定义了一个 `DatabaseSeeder` 类。在该类中，你可以使用 `call` 方法来运行其他填充类，从而控制数据填充的执行顺序。

> [!NOTE]
> 在数据库填充期间，[批量赋值保护](/php/docs/13.x/eloquent#mass-assignment)会自动禁用。

<a id="writing-seeders" name="writing-seeders"></a>
## 编写填充器

要生成填充器，请执行 `make:seeder` [Artisan 命令](/php/docs/13.x/artisan)。框架生成的所有填充器都将存放在 `database/seeders` 目录中：

```shell
php artisan make:seeder UserSeeder
```

默认情况下，填充器类只包含一个方法：`run`。当执行 `db:seed` [Artisan 命令](/php/docs/13.x/artisan)时，就会调用该方法。在 `run` 方法中，你可以按任何需要的方式向数据库插入数据。你可以使用[查询构造器](/php/docs/13.x/queries)手动插入数据，也可以使用 [Eloquent 模型工厂](/php/docs/13.x/eloquent-factories)。

例如，让我们修改默认的 `DatabaseSeeder` 类，并在 `run` 方法中添加一条数据库插入语句：

```php
<?php

namespace Database\Seeders;

use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;

class DatabaseSeeder extends Seeder
{
    /**
     * Run the database seeders.
     */
    public function run(): void
    {
        DB::table('users')->insert([
            'name' => Str::random(10),
            'email' => Str::random(10).'@example.com',
            'password' => Hash::make('password'),
        ]);
    }
}
```

> [!NOTE]
> 你可以在 `run` 方法的签名中为所需的任何依赖声明类型提示。它们将通过 Laravel [服务容器](/php/docs/13.x/container)自动解析。

<a id="using-model-factories" name="using-model-factories"></a>
### 使用模型工厂

当然，手动为每个模型填充数据指定属性会非常繁琐。相反，你可以使用[模型工厂](/php/docs/13.x/eloquent-factories)方便地生成大量数据库记录。首先，请查阅[模型工厂文档](/php/docs/13.x/eloquent-factories)，了解如何定义工厂。

例如，让我们创建 50 个用户，并且每个用户都有一篇关联的文章：

```php
use App\Models\User;

/**
 * Run the database seeders.
 */
public function run(): void
{
    User::factory()
        ->count(50)
        ->hasPosts(1)
        ->create();
}
```

<a id="calling-additional-seeders" name="calling-additional-seeders"></a>
### 调用其他填充器

在 `DatabaseSeeder` 类中，你可以使用 `call` 方法来执行其他填充类。使用 `call` 方法可以将数据库填充拆分为多个文件，从而避免单个填充器类变得过于庞大。`call` 方法接受一个包含待执行填充器类的数组：

```php
/**
 * Run the database seeders.
 */
public function run(): void
{
    $this->call([
        UserSeeder::class,
        PostSeeder::class,
        CommentSeeder::class,
    ]);
}
```

<a id="muting-model-events" name="muting-model-events"></a>
### 静默模型事件

在运行数据填充时，你可能希望阻止模型分发事件。你可以使用 `WithoutModelEvents` Trait 来实现这一点。使用后，即使通过 `call` 方法执行了其他填充类，`WithoutModelEvents` Trait 也会确保不会分发任何模型事件：

```php
<?php

namespace Database\Seeders;

use Illuminate\Database\Seeder;
use Illuminate\Database\Console\Seeds\WithoutModelEvents;

class DatabaseSeeder extends Seeder
{
    use WithoutModelEvents;

    /**
     * Run the database seeders.
     */
    public function run(): void
    {
        $this->call([
            UserSeeder::class,
        ]);
    }
}
```

<a id="running-seeders" name="running-seeders"></a>
## 运行填充器

你可以执行 `db:seed` Artisan 命令来填充数据库。默认情况下，`db:seed` 命令会运行 `Database\Seeders\DatabaseSeeder` 类，而该类又可以依次调用其他填充类。不过，你也可以使用 `--class` 选项指定单独运行某个特定的填充器类：

```shell
php artisan db:seed

php artisan db:seed --class=UserSeeder
```

你也可以将 `migrate:fresh` 命令与 `--seed` 选项结合使用来填充数据库，该命令会删除所有数据表并重新运行所有数据库迁移，非常适合用来彻底重建数据库。还可以使用 `--seeder` 选项来指定要运行的特定填充器：

```shell
php artisan migrate:fresh --seed

php artisan migrate:fresh --seed --seeder=UserSeeder
```

<a id="forcing-seeding-production" name="forcing-seeding-production"></a>
#### 在生产环境中强制运行填充器

某些数据填充操作可能会导致你更改或丢失数据。为了防止你误在生产数据库上运行填充命令，在 `production` 环境中执行填充器之前，系统会提示你进行确认。若要不经提示强制运行填充器，请使用 `--force` 标志：

```shell
php artisan db:seed --force
```
