# Eloquent：模型工厂

- [简介](#introduction)
- [定义模型工厂](#defining-model-factories)
    - [生成模型工厂](#generating-factories)
    - [工厂状态](#factory-states)
    - [工厂回调](#factory-callbacks)
- [使用模型工厂创建模型](#creating-models-using-factories)
    - [实例化模型](#instantiating-models)
    - [持久化模型](#persisting-models)
    - [序列](#sequences)
- [工厂关联关系](#factory-relationships)
    - [一对多关联](#has-many-relationships)
    - [Belongs To 关联](#belongs-to-relationships)
    - [多对多关联](#many-to-many-relationships)
    - [多态关联](#polymorphic-relationships)
    - [在工厂中定义关联关系](#defining-relationships-within-factories)
    - [为关联关系复用已有模型](#recycling-an-existing-model-for-relationships)

<a id="introduction" name="introduction"></a>
## 简介

在测试应用程序或进行数据填充时，你可能需要向数据库中插入几条记录。与其手动指定每一列的值，Laravel 允许你使用模型工厂为每个 [Eloquent 模型](/php/docs/13.x/eloquent)定义一组默认属性。

要查看如何编写模型工厂的示例，请查看应用程序中的 `database/factories/UserFactory.php` 文件。所有新建的 Laravel 应用程序都包含该工厂文件，其中包含以下工厂定义：

```php
namespace Database\Factories;

use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;

/**
 * @extends \Illuminate\Database\Eloquent\Factories\Factory<\App\Models\User>
 */
class UserFactory extends Factory
{
    /**
     * The current password being used by the factory.
     */
    protected static ?string $password;

    /**
     * Define the model's default state.
     *
     * @return array<string, mixed>
     */
    public function definition(): array
    {
        return [
            'name' => fake()->name(),
            'email' => fake()->unique()->safeEmail(),
            'email_verified_at' => now(),
            'password' => static::$password ??= Hash::make('password'),
            'remember_token' => Str::random(10),
        ];
    }

    /**
     * Indicate that the model's email address should be unverified.
     */
    public function unverified(): static
    {
        return $this->state(fn (array $attributes) => [
            'email_verified_at' => null,
        ]);
    }
}
```

如你所见，在最基本的形式下，工厂就是继承了 Laravel 基础工厂类并定义了 `definition` 方法的类。`definition` 方法返回使用该工厂创建模型时应应用的默认属性值数组。

通过 `fake` 辅助函数，工厂可以访问 [Faker](https://github.com/FakerPHP/Faker) PHP 库，使你可以方便地生成用于测试和数据填充的各种随机数据。

> [!NOTE]
> 你可以通过更新 `config/app.php` 配置文件中的 `faker_locale` 选项来更改应用程序的 Faker 语言环境。

<a id="defining-model-factories" name="defining-model-factories"></a>
## 定义模型工厂

<a id="generating-factories" name="generating-factories"></a>
### 生成模型工厂

要创建一个工厂，请执行 `make:factory` [Artisan 命令](/php/docs/13.x/artisan)：

```shell
php artisan make:factory PostFactory
```

新的工厂类将会被放置在 `database/factories` 目录中。

<a id="factory-and-model-discovery-conventions" name="factory-and-model-discovery-conventions"></a>
#### 模型与工厂的发现约定

定义好工厂后，你可以使用 `Illuminate\Database\Eloquent\Factories\HasFactory` Trait 为模型提供的静态 `factory` 方法，来为该模型实例化一个工厂实例。

`HasFactory` Trait 的 `factory` 方法会遵循约定来确定与该 Trait 所在模型对应的工厂。具体而言，该方法会在 `Database\Factories` 命名空间中查找类名与模型名称匹配且以 `Factory` 为后缀的工厂类。如果这些约定不适用于你特定的应用程序或工厂，你可以为模型添加 `UseFactory` 属性（Attribute），以手动指定该模型的工厂：

```php
use Illuminate\Database\Eloquent\Attributes\UseFactory;
use Database\Factories\Administration\FlightFactory;

#[UseFactory(FlightFactory::class)]
class Flight extends Model
{
    // ...
}
```

或者，你也可以在模型中重写 `newFactory` 方法，直接返回该模型对应工厂的实例：

```php
use Database\Factories\Administration\FlightFactory;

/**
 * Create a new factory instance for the model.
 */
protected static function newFactory()
{
    return FlightFactory::new();
}
```

然后，在对应的工厂上使用 `UseModel` 属性来指定模型：

```php
use App\Administration\Flight;
use Illuminate\Database\Eloquent\Factories\Attributes\UseModel;
use Illuminate\Database\Eloquent\Factories\Factory;

#[UseModel(Flight::class)]
class FlightFactory extends Factory
{
    // ...
}
```

<a id="factory-states" name="factory-states"></a>
### 工厂状态

状态操作方法允许你定义可以按任意组合应用于模型工厂的独立修改。例如，你的 `Database\Factories\UserFactory` 工厂可能包含一个 `suspended` 状态方法，用于修改其某个默认属性值。

状态转换方法通常会调用 Laravel 基础工厂类提供的 `state` 方法。`state` 方法接收一个闭包，该闭包将收到为工厂定义的原始属性数组，并应返回需要修改的属性数组：

```php
use Illuminate\Database\Eloquent\Factories\Factory;

/**
 * Indicate that the user is suspended.
 */
public function suspended(): Factory
{
    return $this->state(function (array $attributes) {
        return [
            'account_status' => 'suspended',
        ];
    });
}
```

<a id="trashed-state" name="trashed-state"></a>
#### “已软删除（Trashed）”状态

如果你的 Eloquent 模型支持[软删除](/php/docs/13.x/eloquent#soft-deleting)，你可以调用内置的 `trashed` 状态方法，以表明创建的模型应该已经处于“软删除”状态。你无需手动定义 `trashed` 状态，因为所有工厂都会自动提供该状态：

```php
use App\Models\User;

$user = User::factory()->trashed()->create();
```

<a id="factory-callbacks" name="factory-callbacks"></a>
### 工厂回调

工厂回调使用 `afterMaking` 和 `afterCreating` 方法进行注册，允许你在构造（making）或创建（creating）模型之后执行额外的任务。你应该通过在工厂类上定义 `configure` 方法来注册这些回调。当工厂实例化时，Laravel 会自动调用该方法：

```php
namespace Database\Factories;

use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;

class UserFactory extends Factory
{
    /**
     * Configure the model factory.
     */
    public function configure(): static
    {
        return $this->afterMaking(function (User $user) {
            // ...
        })->afterCreating(function (User $user) {
            // ...
        });
    }

    // ...
}
```

你也可以在状态方法内部注册工厂回调，以执行特定于某个状态的额外任务：

```php
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;

/**
 * Indicate that the user is suspended.
 */
public function suspended(): Factory
{
    return $this->state(function (array $attributes) {
        return [
            'account_status' => 'suspended',
        ];
    })->afterMaking(function (User $user) {
        // ...
    })->afterCreating(function (User $user) {
        // ...
    });
}
```

<a id="creating-models-using-factories" name="creating-models-using-factories"></a>
## 使用模型工厂创建模型

<a id="instantiating-models" name="instantiating-models"></a>
### 实例化模型

定义好工厂后，你可以使用 `Illuminate\Database\Eloquent\Factories\HasFactory` Trait 为模型提供的静态 `factory` 方法来为该模型实例化一个工厂实例。让我们来看几个创建模型的示例。首先，我们将使用 `make` 方法来创建模型，而不将其持久化到数据库中：

```php
use App\Models\User;

$user = User::factory()->make();
```

你可以使用 `count` 方法创建包含多个模型的集合：

```php
$users = User::factory()->count(3)->make();
```

<a id="applying-states" name="applying-states"></a>
#### 应用状态

你也可以将任何[状态](#factory-states)应用到模型上。如果你想对模型应用多个状态转换，只需直接链式调用这些状态转换方法即可：

```php
$users = User::factory()->count(5)->suspended()->make();
```

<a id="overriding-attributes" name="overriding-attributes"></a>
#### 覆盖属性

如果你想覆盖模型的某些默认值，可以向 `make` 方法传递一个值数组。只有指定的属性会被替换，其余属性仍将保持工厂中指定的默认值：

```php
$user = User::factory()->make([
    'name' => 'Abigail Otwell',
]);
```

或者，也可以直接在工厂实例上调用 `state` 方法来执行内联状态转换：

```php
$user = User::factory()->state([
    'name' => 'Abigail Otwell',
])->make();
```

> [!NOTE]
> 使用工厂创建模型时，[批量赋值保护](/php/docs/13.x/eloquent#mass-assignment)会自动禁用。

<a id="persisting-models" name="persisting-models"></a>
### 持久化模型

`create` 方法会实例化模型实例，并使用 Eloquent 的 `save` 方法将其持久化到数据库中：

```php
use App\Models\User;

// Create a single App\Models\User instance...
$user = User::factory()->create();

// Create three App\Models\User instances...
$users = User::factory()->count(3)->create();
```

你可以通过向 `create` 方法传递一个属性数组来覆盖工厂的默认模型属性：

```php
$user = User::factory()->create([
    'name' => 'Abigail',
]);
```

<a id="sequences" name="sequences"></a>
### 序列

有时你可能希望为每个创建的模型交替设置某个模型属性的值。你可以通过将状态转换定义为序列来实现这一点。例如，你可能希望为每个创建的用户在 `Y` 和 `N` 之间交替设置 `admin` 列的值：

```php
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Sequence;

$users = User::factory()
    ->count(10)
    ->state(new Sequence(
        ['admin' => 'Y'],
        ['admin' => 'N'],
    ))
    ->create();
```

在此示例中，将创建五个 `admin` 值为 `Y` 的用户，以及五个 `admin` 值为 `N` 的用户。

如有需要，你可以将闭包作为序列值传入。每当序列需要新值时，都会调用该闭包：

```php
use Illuminate\Database\Eloquent\Factories\Sequence;

$users = User::factory()
    ->count(10)
    ->state(new Sequence(
        fn (Sequence $sequence) => ['role' => UserRoles::all()->random()],
    ))
    ->create();
```

在序列闭包中，你可以访问注入到闭包中的序列实例上的 `$index` 属性。`$index` 属性包含截至目前为止序列已迭代的次数：

```php
$users = User::factory()
    ->count(10)
    ->state(new Sequence(
        fn (Sequence $sequence) => ['name' => 'Name '.$sequence->index],
    ))
    ->create();
```

为了方便起见，也可以使用 `sequence` 方法应用序列，该方法在内部仅仅是调用 `state` 方法。`sequence` 方法接收一个闭包或一组按序排列的属性数组：

```php
$users = User::factory()
    ->count(2)
    ->sequence(
        ['name' => 'First User'],
        ['name' => 'Second User'],
    )
    ->create();
```

<a id="factory-relationships" name="factory-relationships"></a>
## 工厂关联关系

<a id="has-many-relationships" name="has-many-relationships"></a>
### 一对多关联

接下来，让我们探讨如何使用 Laravel 流畅的工厂方法来构建 Eloquent 模型关联关系。首先，假设我们的应用程序拥有一个 `App\Models\User` 模型和一个 `App\Models\Post` 模型。同时假设 `User` 模型与 `Post` 定义了 `hasMany` 关联。我们可以使用 Laravel 工厂提供的 `has` 方法创建一个拥有三篇文章的用户。`has` 方法接收一个工厂实例：

```php
use App\Models\Post;
use App\Models\User;

$user = User::factory()
    ->has(Post::factory()->count(3))
    ->create();
```

按照约定，当向 `has` 方法传递 `Post` 模型时，Laravel 会假定 `User` 模型必须有一个定义该关联的 `posts` 方法。如有需要，你也可以显式指定要操作的关联名称：

```php
$user = User::factory()
    ->has(Post::factory()->count(3), 'posts')
    ->create();
```

当然，你可以对关联模型执行状态操作。此外，如果你的状态更改需要访问父模型，还可以传递基于闭包的状态转换：

```php
$user = User::factory()
    ->has(
        Post::factory()
            ->count(3)
            ->state(function (array $attributes, User $user) {
                return ['user_type' => $user->type];
            })
    )
    ->create();
```

<a id="has-many-relationships-using-magic-methods" name="has-many-relationships-using-magic-methods"></a>
#### 使用魔术方法

为了方便起见，你可以使用 Laravel 的魔术工厂关联方法来构建关联关系。例如，以下示例将遵循约定，确定应该通过 `User` 模型上的 `posts` 关联方法创建关联模型：

```php
$user = User::factory()
    ->hasPosts(3)
    ->create();
```

使用魔术方法创建工厂关联关系时，你可以传递一个属性数组来覆盖关联模型的属性：

```php
$user = User::factory()
    ->hasPosts(3, [
        'published' => false,
    ])
    ->create();
```

你也可以传递多个属性数组，为每个关联模型创建各自的状态。Laravel 会按顺序应用每个数组：

```php
$user = User::factory()
    ->hasPosts(
        ['title' => 'First Post'],
        ['title' => 'Second Post'],
        ['title' => 'Third Post'],
    )
    ->create();
```

如果你的状态更改需要访问父模型，可以提供基于闭包的状态转换：

```php
$user = User::factory()
    ->hasPosts(3, function (array $attributes, User $user) {
        return ['user_type' => $user->type];
    })
    ->create();
```

<a id="belongs-to-relationships" name="belongs-to-relationships"></a>
### Belongs To 关联

既然我们已经探讨了如何使用工厂构建“一对多（has many）”关联，接下来让我们探讨反向的关联关系。`for` 方法可用于定义工厂所创建模型所属的父模型。例如，我们可以创建三个属于同一个用户的 `App\Models\Post` 模型实例：

```php
use App\Models\Post;
use App\Models\User;

$posts = Post::factory()
    ->count(3)
    ->for(User::factory()->state([
        'name' => 'Jessica Archer',
    ]))
    ->create();
```

如果你已经有一个应与正在创建的模型关联的父模型实例，可以将该模型实例传递给 `for` 方法：

```php
$user = User::factory()->create();

$posts = Post::factory()
    ->count(3)
    ->for($user)
    ->create();
```

<a id="belongs-to-relationships-using-magic-methods" name="belongs-to-relationships-using-magic-methods"></a>
#### 使用魔术方法

为了方便起见，你可以使用 Laravel 的魔术工厂关联方法来定义“belongs to”关联。例如，以下示例将遵循约定，确定这三篇文章应该属于 `Post` 模型上的 `user` 关联：

```php
$posts = Post::factory()
    ->count(3)
    ->forUser([
        'name' => 'Jessica Archer',
    ])
    ->create();
```

<a id="many-to-many-relationships" name="many-to-many-relationships"></a>
### 多对多关联

与[一对多关联](#has-many-relationships)类似，“多对多”关联也可以使用 `has` 方法来创建：

```php
use App\Models\Role;
use App\Models\User;

$user = User::factory()
    ->has(Role::factory()->count(3))
    ->create();
```

<a id="pivot-table-attributes" name="pivot-table-attributes"></a>
#### 中间表属性

如果你需要定义应设置在连接模型的数据透视表 / 中间表上的属性，可以使用 `hasAttached` 方法。该方法接收一个由中间表属性名称和值组成的数组作为第二个参数：

```php
use App\Models\Role;
use App\Models\User;

$user = User::factory()
    ->hasAttached(
        Role::factory()->count(3),
        ['active' => true]
    )
    ->create();
```

如果你的状态更改需要访问关联模型，可以提供基于闭包的状态转换：

```php
$user = User::factory()
    ->hasAttached(
        Role::factory()
            ->count(3)
            ->state(function (array $attributes, User $user) {
                return ['name' => $user->name.' Role'];
            }),
        ['active' => true]
    )
    ->create();
```

你也可以传递一个由中间表属性数组构成的数组，为每个关联模型提供独立的中间表数据：

```php
$user = User::factory()
    ->hasAttached(
        Role::factory(),
        [
            ['active' => true],
            ['active' => false],
        ]
    )
    ->create();
```

如果你已经拥有希望附加到正在创建的模型上的模型实例，可以将这些模型实例传递给 `hasAttached` 方法。在此示例中，相同的三个角色将被附加到所有三个用户上：

```php
$roles = Role::factory()->count(3)->create();

$users = User::factory()
    ->count(3)
    ->hasAttached($roles, ['active' => true])
    ->create();
```

<a id="many-to-many-relationships-using-magic-methods" name="many-to-many-relationships-using-magic-methods"></a>
#### 使用魔术方法

为了方便起见，你可以使用 Laravel 的魔术工厂关联方法来定义多对多关联。例如，以下示例将遵循约定，确定应该通过 `User` 模型上的 `roles` 关联方法创建关联模型：

```php
$user = User::factory()
    ->hasRoles(1, [
        'name' => 'Editor'
    ])
    ->create();
```

<a id="polymorphic-relationships" name="polymorphic-relationships"></a>
### 多态关联

[多态关联](/php/docs/13.x/eloquent-relationships#polymorphic-relationships)也可以使用工厂来创建。多态“morph many”关联的创建方式与普通的“has many”关联相同。例如，如果 `App\Models\Post` 模型与 `App\Models\Comment` 模型具有 `morphMany` 关联：

```php
use App\Models\Post;

$post = Post::factory()->hasComments(3)->create();
```

<a id="morph-to-relationships" name="morph-to-relationships"></a>
#### Morph To 关联

魔术方法不能用于创建 `morphTo` 关联。相反，必须直接使用 `for` 方法，并且必须显式提供关联的名称。例如，假设 `Comment` 模型有一个定义 `morphTo` 关联的 `commentable` 方法。在这种情况下，我们可以直接使用 `for` 方法创建三条属于同一篇文章的评论：

```php
$comments = Comment::factory()->count(3)->for(
    Post::factory(), 'commentable'
)->create();
```

<a id="polymorphic-many-to-many-relationships" name="polymorphic-many-to-many-relationships"></a>
#### 多态多对多关联

多态“多对多”（`morphToMany` / `morphedByMany`）关联的创建方式与非多态的“多对多”关联完全相同：

```php
use App\Models\Tag;
use App\Models\Video;

$video = Video::factory()
    ->hasAttached(
        Tag::factory()->count(3),
        ['public' => true]
    )
    ->create();
```

当然，也可以使用魔术 `has` 方法来创建多态“多对多”关联：

```php
$video = Video::factory()
    ->hasTags(3, ['public' => true])
    ->create();
```

<a id="defining-relationships-within-factories" name="defining-relationships-within-factories"></a>
### 在工厂中定义关联关系

要在模型工厂内部定义关联关系，通常需要将一个新的工厂实例赋值给该关联的外键。这通常用于 `belongsTo` 和 `morphTo` 等“反向”关联。例如，如果你想在创建文章时创建一个新用户，可以按如下方式操作：

```php
use App\Models\User;

/**
 * Define the model's default state.
 *
 * @return array<string, mixed>
 */
public function definition(): array
{
    return [
        'user_id' => User::factory(),
        'title' => fake()->title(),
        'content' => fake()->paragraph(),
    ];
}
```

如果关联的列依赖于定义它的工厂，你可以将一个闭包赋值给属性。该闭包将接收工厂已求值的属性数组：

```php
/**
 * Define the model's default state.
 *
 * @return array<string, mixed>
 */
public function definition(): array
{
    return [
        'user_id' => User::factory(),
        'user_type' => function (array $attributes) {
            return User::find($attributes['user_id'])->type;
        },
        'title' => fake()->title(),
        'content' => fake()->paragraph(),
    ];
}
```
<a id="recycling-an-existing-model-for-relationships" name="recycling-an-existing-model-for-relationships"></a>
### 为关联关系复用现有模型

如果你有多个模型与另一个模型共享同一个关联关系，可以使用 `recycle` 方法，确保工厂创建的所有关联关系都复用该关联模型的同一个实例。

例如，假设你有 `Airline`、`Flight` 和 `Ticket` 模型，其中机票属于某家航空公司和某个航班，而该航班也属于某家航空公司。在创建机票时，你可能希望机票和航班对应同一家航空公司，此时可以将一个航空公司实例传递给 `recycle` 方法：

```php
Ticket::factory()
    ->recycle(Airline::factory()->create())
    ->create();
```

如果你有多个属于同一个用户或团队的模型，会发现 `recycle` 方法尤其有用。

`recycle` 方法也接受一个包含现有模型的集合。当向 `recycle` 方法提供集合时，每当工厂需要该类型的模型，就会从集合中随机选择一个模型：

```php
Ticket::factory()
    ->recycle($airlines)
    ->create();
```
