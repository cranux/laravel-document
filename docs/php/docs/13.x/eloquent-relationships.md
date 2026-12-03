# Eloquent：关联关系

- [简介](#introduction)
- [定义关联关系](#defining-relationships)
    - [一对一 / Has One](#one-to-one)
    - [一对多 / Has Many](#one-to-many)
    - [一对多（反向）/ Belongs To](#one-to-many-inverse)
    - [多中取一（Has One of Many）](#has-one-of-many)
    - [远程一对一（Has One Through）](#has-one-through)
    - [远程一对多（Has Many Through）](#has-many-through)
- [作用域关联](#scoped-relationships)
- [多对多关联](#many-to-many)
    - [获取中间表字段](#retrieving-intermediate-table-columns)
    - [通过中间表字段过滤查询](#filtering-queries-via-intermediate-table-columns)
    - [通过中间表字段排序查询](#ordering-queries-via-intermediate-table-columns)
    - [定义自定义中间表模型](#defining-custom-intermediate-table-models)
        - [自动填充 Pivot 关联](#automatically-hydrating-pivot-relationships)
- [多态关联](#polymorphic-relationships)
    - [一对一](#one-to-one-polymorphic-relations)
    - [一对多](#one-to-many-polymorphic-relations)
    - [多中取一](#one-of-many-polymorphic-relations)
    - [多对多](#many-to-many-polymorphic-relations)
    - [自定义多态类型](#custom-polymorphic-types)
- [动态关联](#dynamic-relationships)
- [查询关联](#querying-relations)
    - [关联方法与动态属性](#relationship-methods-vs-dynamic-properties)
    - [查询关联存在性](#querying-relationship-existence)
    - [查询关联不存在性](#querying-relationship-absence)
    - [查询 Morph To 关联](#querying-morph-to-relationships)
- [聚合关联模型](#aggregating-related-models)
    - [关联模型计数](#counting-related-models)
    - [其他聚合函数](#other-aggregate-functions)
    - [Morph To 关联的关联模型计数](#counting-related-models-on-morph-to-relationships)
- [预加载（Eager Loading）](#eager-loading)
    - [约束预加载](#constraining-eager-loads)
    - [延迟预加载](#lazy-eager-loading)
    - [自动预加载](#automatic-eager-loading)
    - [防止延迟加载](#preventing-lazy-loading)
- [插入和更新关联模型](#inserting-and-updating-related-models)
    - [`save` 方法](#the-save-method)
    - [`create` 方法](#the-create-method)
    - [Belongs To 关联](#updating-belongs-to-relationships)
    - [多对多关联](#updating-many-to-many-relationships)
- [更新父级时间戳](#touching-parent-timestamps)

<a id="introduction" name="introduction"></a>
## 简介

数据库表之间通常会相互关联。例如，一篇博客文章可能有很多评论，或者一个订单可能与下单的用户相关联。Eloquent 使管理和使用这些关联关系变得非常简单，并支持多种常见的关联类型：

<div class="content-list" markdown="1">

- [一对一](#one-to-one)
- [一对多](#one-to-many)
- [多对多](#many-to-many)
- [远程一对一](#has-one-through)
- [远程一对多](#has-many-through)
- [一对一（多态）](#one-to-one-polymorphic-relations)
- [一对多（多态）](#one-to-many-polymorphic-relations)
- [多对多（多态）](#many-to-many-polymorphic-relations)

</div>

<a id="defining-relationships" name="defining-relationships"></a>
## 定义关联关系

Eloquent 关联关系是作为方法定义在 Eloquent 模型类上的。由于关联关系同时也是功能强大的[查询构造器](/php/docs/13.x/queries)，将关联关系定义为方法可以提供强大的链式调用和查询能力。例如，我们可以在这个 `posts` 关联上链式添加额外的查询约束：

```php
$user->posts()->where('active', 1)->get();
```

不过，在深入学习如何使用关联关系之前，让我们先了解如何定义 Eloquent 所支持的每一种关联类型。

<a id="one-to-one" name="one-to-one"></a>
### 一对一 / Has One

一对一关联是一种非常基础的数据库关联类型。例如，一个 `User` 模型可能与一个 `Phone` 模型相关联。要定义此关联，我们将在 `User` 模型中放置一个 `phone` 方法。`phone` 方法应当调用 `hasOne` 方法并返回其结果。`hasOne` 方法通过模型的 `Illuminate\Database\Eloquent\Model` 基类提供给你的模型：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasOne;

class User extends Model
{
    /**
     * Get the phone associated with the user.
     */
    public function phone(): HasOne
    {
        return $this->hasOne(Phone::class);
    }
}
```

传递给 `hasOne` 方法的第一个参数是关联模型的类名。定义好关联关系后，我们就可以使用 Eloquent 的动态属性来检索关联记录。动态属性允许你像访问模型上定义的属性一样访问关联方法：

```php
$phone = User::find(1)->phone;
```

Eloquent 会根据父模型名称来确定关联的外键。在此例中，系统会自动假定 `Phone` 模型拥有一个 `user_id` 外键。如果你想覆盖这一约定，可以向 `hasOne` 方法传递第二个参数：

```php
return $this->hasOne(Phone::class, 'foreign_key');
```

此外，Eloquent 默认假定外键的值应与父模型的主键列相匹配。换句话说，Eloquent 会在 `Phone` 记录的 `user_id` 列中查找用户的 `id` 列的值。如果你希望关联使用 `id` 或模型主键之外的主键值，可以向 `hasOne` 方法传递第三个参数：

```php
return $this->hasOne(Phone::class, 'foreign_key', 'local_key');
```

<a id="one-to-one-defining-the-inverse-of-the-relationship" name="one-to-one-defining-the-inverse-of-the-relationship"></a>
#### 定义反向关联

现在，我们可以从 `User` 模型访问 `Phone` 模型了。接下来，让我们在 `Phone` 模型上定义一个关联关系，使我们能够访问拥有该电话的用户。我们可以使用 `belongsTo` 方法来定义 `hasOne` 关联的反向关系：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Phone extends Model
{
    /**
     * Get the user that owns the phone.
     */
    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}
```

当调用 `user` 方法时，Eloquent 会尝试查找一个 `id` 与 `Phone` 模型上的 `user_id` 列相匹配的 `User` 模型。

Eloquent 通过检查关联方法的名称，并在方法名后加上 `_id` 后缀来确定外键名称。因此，在此例中，Eloquent 假定 `Phone` 模型拥有一个 `user_id` 列。但是，如果 `Phone` 模型上的外键不是 `user_id`，你可以将自定义的键名作为第二个参数传递给 `belongsTo` 方法：

```php
/**
 * Get the user that owns the phone.
 */
public function user(): BelongsTo
{
    return $this->belongsTo(User::class, 'foreign_key');
}
```

如果父模型不使用 `id` 作为其主键，或者你希望使用其他列来查找关联模型，可以向 `belongsTo` 方法传递第三个参数，以指定父表的自定义键：

```php
/**
 * Get the user that owns the phone.
 */
public function user(): BelongsTo
{
    return $this->belongsTo(User::class, 'foreign_key', 'owner_key');
}
```

<a id="one-to-many" name="one-to-many"></a>
### 一对多 / Has Many

一对多关联用于定义单个模型作为父模型拥有一个或多个子模型的关联关系。例如，一篇博客文章可能拥有无限数量的评论。与所有其他 Eloquent 关联一样，一对多关联也是通过在 Eloquent 模型上定义一个方法来定义的：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Post extends Model
{
    /**
     * Get the comments for the blog post.
     */
    public function comments(): HasMany
    {
        return $this->hasMany(Comment::class);
    }
}
```

请记住，Eloquent 会自动确定 `Comment` 模型对应的正确外键列。按照约定，Eloquent 会取父模型名称的「蛇形命名（snake case）」形式，并为其加上 `_id` 后缀。因此，在此例中，Eloquent 会假定 `Comment` 模型上的外键列是 `post_id`。

定义好关联方法后，我们可以通过访问 `comments` 属性来获取关联评论的[集合](/php/docs/13.x/eloquent-collections)。请记住，由于 Eloquent 提供了「动态关联属性」，我们可以像访问模型上定义的属性一样访问关联方法：

```php
use App\Models\Post;

$comments = Post::find(1)->comments;

foreach ($comments as $comment) {
    // ...
}
```

由于所有关联关系同时也是查询构造器，你可以通过调用 `comments` 方法并继续在查询上链式添加条件，来为关联查询添加进一步的约束：

```php
$comment = Post::find(1)->comments()
    ->where('title', 'foo')
    ->first();
```

与 `hasOne` 方法一样，你也可以通过向 `hasMany` 方法传递额外参数来覆盖外键和本地键：

```php
return $this->hasMany(Comment::class, 'foreign_key');

return $this->hasMany(Comment::class, 'foreign_key', 'local_key');
```

<a id="automatically-hydrating-parent-models-on-children" name="automatically-hydrating-parent-models-on-children"></a>
#### 在子模型上自动填充父模型

即使在使用 Eloquent 预加载的情况下，如果你在遍历子模型时尝试从子模型访问父模型，仍然可能会出现「N + 1」查询问题：

```php
$posts = Post::with('comments')->get();

foreach ($posts as $post) {
    foreach ($post->comments as $comment) {
        echo $comment->post->title;
    }
}
```

在上面的示例中，引入了「N + 1」查询问题，因为即使已经为每个 `Post` 模型预加载了评论，Eloquent 也不会自动将父 `Post` 填充到每个子 `Comment` 模型上。

如果你希望 Eloquent 自动将父模型填充到其子模型上，可以在定义 `hasMany` 关联时调用 `chaperone` 方法：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Post extends Model
{
    /**
     * Get the comments for the blog post.
     */
    public function comments(): HasMany
    {
        return $this->hasMany(Comment::class)->chaperone();
    }
}
```

或者，如果你希望在运行时按需启用自动填充父模型，可以在预加载该关联时调用 `chaperone`：

```php
use App\Models\Post;

$posts = Post::with([
    'comments' => fn ($comments) => $comments->chaperone(),
])->get();
```

<a id="one-to-many-inverse" name="one-to-many-inverse"></a>
### 一对多（反向）/ Belongs To

既然我们已经可以访问一篇文章的所有评论了，接下来让我们定义一个关联关系，使一条评论能够访问其所属的父文章。要定义 `hasMany` 关联的反向关系，请在子模型上定义一个调用 `belongsTo` 方法的关联方法：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Comment extends Model
{
    /**
     * Get the post that owns the comment.
     */
    public function post(): BelongsTo
    {
        return $this->belongsTo(Post::class);
    }
}
```

定义好关联关系后，我们可以通过访问 `post`「动态关联属性」来获取评论的父文章：

```php
use App\Models\Comment;

$comment = Comment::find(1);

return $comment->post->title;
```

在上面的示例中，Eloquent 会尝试查找一个 `id` 与 `Comment` 模型上的 `post_id` 列相匹配的 `Post` 模型。

Eloquent 通过检查关联方法的名称，并在方法名后加上 `_` 以及父模型主键列的名称来确定默认外键名称。因此，在此例中，Eloquent 会假定 `comments` 表上对应 `Post` 模型的外键是 `post_id`。

但是，如果你的关联关系的外键不遵循这些约定，你可以将自定义外键名称作为第二个参数传递给 `belongsTo` 方法：

```php
/**
 * Get the post that owns the comment.
 */
public function post(): BelongsTo
{
    return $this->belongsTo(Post::class, 'foreign_key');
}
```

如果你的父模型不使用 `id` 作为其主键，或者你希望使用其他列来查找关联模型，可以向 `belongsTo` 方法传递第三个参数，以指定父表的自定义键：

```php
/**
 * Get the post that owns the comment.
 */
public function post(): BelongsTo
{
    return $this->belongsTo(Post::class, 'foreign_key', 'owner_key');
}
```

<a id="default-models" name="default-models"></a>
#### 默认模型

`belongsTo`、`hasOne`、`hasOneThrough` 和 `morphOne` 关联允许你定义一个默认模型，当给定的关联为 `null` 时将返回该默认模型。这种模式通常被称为[空对象模式](https://en.wikipedia.org/wiki/Null_Object_pattern)，有助于消除代码中的条件检查。在下面的示例中，如果 `Post` 模型没有关联任何用户，`user` 关联将返回一个空的 `App\Models\User` 模型：

```php
/**
 * Get the author of the post.
 */
public function user(): BelongsTo
{
    return $this->belongsTo(User::class)->withDefault();
}
```

要为默认模型填充属性，你可以向 `withDefault` 方法传递一个数组或闭包：

```php
/**
 * Get the author of the post.
 */
public function user(): BelongsTo
{
    return $this->belongsTo(User::class)->withDefault([
        'name' => 'Guest Author',
    ]);
}

/**
 * Get the author of the post.
 */
public function user(): BelongsTo
{
    return $this->belongsTo(User::class)->withDefault(function (User $user, Post $post) {
        $user->name = 'Guest Author';
    });
}
```

<a id="querying-belongs-to-relationships" name="querying-belongs-to-relationships"></a>
#### 查询 Belongs To 关联

在查询「belongs to」关联的子模型时，你可以手动构建 `where` 子句以检索相应的 Eloquent 模型：

```php
use App\Models\Post;

$posts = Post::where('user_id', $user->id)->get();
```

不过，你可能会发现使用 `whereBelongsTo` 方法更加方便，它会自动为给定的模型确定正确的关联关系和外键：

```php
$posts = Post::whereBelongsTo($user)->get();
```

你也可以向 `whereBelongsTo` 方法提供一个[集合](/php/docs/13.x/eloquent-collections)实例。这样做时，Laravel 将检索属于该集合中任意父模型的子模型：

```php
$users = User::where('vip', true)->get();

$posts = Post::whereBelongsTo($users)->get();
```

默认情况下，Laravel 会根据模型的类名来确定与给定模型关联的关联关系；不过，你也可以通过将关联名称作为第二个参数传递给 `whereBelongsTo` 方法来手动指定关联名称：

```php
$posts = Post::whereBelongsTo($user, 'author')->get();
```

<a id="has-one-of-many" name="has-one-of-many"></a>
### 多中取一（Has One of Many）

有时一个模型可能拥有许多关联模型，但你希望轻松地获取该关联中「最新」或「最旧」的关联模型。例如，一个 `User` 模型可能关联许多 `Order` 模型，但你想定义一个便捷的方式来与用户最近下的订单进行交互。你可以使用 `hasOne` 关联类型结合 `ofMany` 系列方法来实现这一点：

```php
/**
 * Get the user's most recent order.
 */
public function latestOrder(): HasOne
{
    return $this->hasOne(Order::class)->latestOfMany();
}
```

同样，你也可以定义一个方法来获取关联中「最旧」或第一个关联模型：

```php
/**
 * Get the user's oldest order.
 */
public function oldestOrder(): HasOne
{
    return $this->hasOne(Order::class)->oldestOfMany();
}
```

默认情况下，`latestOfMany` 和 `oldestOfMany` 方法将根据模型的主键（必须可排序）来获取最新或最旧的关联模型。但是，有时你可能希望使用不同的排序标准从较大的关联中获取单个模型。

例如，使用 `ofMany` 方法，你可以获取用户最昂贵的订单。`ofMany` 方法接受可排序的列作为第一个参数，以及在查询关联模型时要应用的聚合函数（`min` 或 `max`）作为第二个参数：

```php
/**
 * Get the user's largest order.
 */
public function largestOrder(): HasOne
{
    return $this->hasOne(Order::class)->ofMany('price', 'max');
}
```

> [!WARNING]
> 由于 PostgreSQL 不支持对 UUID 列执行 `MAX` 函数，因此目前无法将多中取一（one-of-many）关联与 PostgreSQL UUID 列结合使用。

<a id="converting-many-relationships-to-has-one-relationships" name="converting-many-relationships-to-has-one-relationships"></a>
#### 将「一对多」关联转换为 Has One 关联

通常，在使用 `latestOfMany`、`oldestOfMany` 或 `ofMany` 方法检索单个模型时，你已经为同一个模型定义了「has many」关联。为了方便起见，Laravel 允许你通过在关联上调用 `one` 方法，轻松地将该关联转换为「has one」关联：

```php
/**
 * Get the user's orders.
 */
public function orders(): HasMany
{
    return $this->hasMany(Order::class);
}

/**
 * Get the user's largest order.
 */
public function largestOrder(): HasOne
{
    return $this->orders()->one()->ofMany('price', 'max');
}
```

你也可以使用 `one` 方法将 `HasManyThrough` 关联转换为 `HasOneThrough` 关联：

```php
public function latestDeployment(): HasOneThrough
{
    return $this->deployments()->one()->latestOfMany();
}
```
<a id="advanced-has-one-of-many-relationships" name="advanced-has-one-of-many-relationships"></a>
#### 高级 Has One of Many 关联

我们还可以构建更高级的“一对多取其一（has one of many）”关联。例如，一个 `Product` 模型可能关联多个 `Price` 模型，即使在发布新定价后，这些历史定价模型仍会保留在系统中。此外，产品的新定价数据也可以通过 `published_at` 字段提前发布，以便在未来某个日期生效。

综上所述，我们需要检索已发布且发布日期不在未来的最新定价。此外，如果两个定价具有相同的发布日期，我们将优先选择 ID 更大的那个。为了实现这一点，我们必须向 `ofMany` 方法传递一个数组，其中包含用于确定最新定价的可排序字段。此外，还需要将一个闭包作为第二个参数传递给 `ofMany` 方法，该闭包负责向关联查询添加额外的发布日期约束：

```php
/**
 * Get the current pricing for the product.
 */
public function currentPricing(): HasOne
{
    return $this->hasOne(Price::class)->ofMany([
        'published_at' => 'max',
        'id' => 'max',
    ], function (Builder $query) {
        $query->where('published_at', '<', now());
    });
}
```

<a id="has-one-through" name="has-one-through"></a>
### 远程一对一

“远程一对一（has-one-through）”关联定义了与另一个模型之间的一对一关系。不过，这种关联表示声明该关联的模型可以_通过_第三个模型来匹配另一个模型的单个实例。

例如，在汽车维修店应用中，每个 `Mechanic` 模型可能关联一个 `Car` 模型，而每个 `Car` 模型可能关联一个 `Owner` 模型。虽然维修工和车主在数据库中没有直接关联，但维修工可以_通过_ `Car` 模型访问车主。让我们来看一下定义此关联所需的数据库表：

```text
mechanics
    id - integer
    name - string

cars
    id - integer
    model - string
    mechanic_id - integer

owners
    id - integer
    name - string
    car_id - integer
```

了解了该关联的表结构后，接下来在 `Mechanic` 模型上定义该关联：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasOneThrough;

class Mechanic extends Model
{
    /**
     * Get the car's owner.
     */
    public function carOwner(): HasOneThrough
    {
        return $this->hasOneThrough(Owner::class, Car::class);
    }
}
```

传递给 `hasOneThrough` 方法的第一个参数是我们希望访问的最终模型的名称，第二个参数是中间模型的名称。

或者，如果相关联的关联关系已经在所有涉及的模型上定义好了，你也可以通过调用 `through` 方法并传入这些关联的名称，流式地定义“远程一对一”关联。例如，如果 `Mechanic` 模型定义了 `cars` 关联，且 `Car` 模型定义了 `owner` 关联，你可以像这样定义连接维修工和车主的“远程一对一”关联：

```php
// String based syntax...
return $this->through('cars')->has('owner');

// Dynamic syntax...
return $this->throughCars()->hasOwner();
```

<a id="has-one-through-key-conventions" name="has-one-through-key-conventions"></a>
#### 键名约定

在执行该关联的查询时，Eloquent 会使用常规的外键约定。如果你想自定义关联的键名，可以将它们作为第三个和第四个参数传递给 `hasOneThrough` 方法。第三个参数是中间模型上的外键名称，第四个参数是最终模型上的外键名称，第五个参数是本地键，而第六个参数是中间模型的本地键：

```php
class Mechanic extends Model
{
    /**
     * Get the car's owner.
     */
    public function carOwner(): HasOneThrough
    {
        return $this->hasOneThrough(
            Owner::class,
            Car::class,
            'mechanic_id', // Foreign key on the cars table...
            'car_id', // Foreign key on the owners table...
            'id', // Local key on the mechanics table...
            'id' // Local key on the cars table...
        );
    }
}
```

或者，如前所述，如果相关联的关联关系已经在所有涉及的模型上定义好了，你可以调用 `through` 方法并传入这些关联的名称，流式地定义“远程一对一”关联。这种方式的优势在于可以复用现有模型关联上已经定义好的键名约定：

```php
// String based syntax...
return $this->through('cars')->has('owner');

// Dynamic syntax...
return $this->throughCars()->hasOwner();
```

<a id="has-many-through" name="has-many-through"></a>
### 远程一对多

“远程一对多（has-many-through）”关联提供了一种通过中间关联访问远端关联的便捷方式。例如，假设我们正在构建一个类似 [Laravel Cloud](https://cloud.laravel.com) 的部署平台。一个 `Application` 模型可以通过中间的 `Environment` 模型访问多个 `Deployment` 模型。利用这个示例，你可以轻松获取指定应用的所有部署记录。让我们来看一下定义此关联所需的数据库表：

```text
applications
    id - integer
    name - string

environments
    id - integer
    application_id - integer
    name - string

deployments
    id - integer
    environment_id - integer
    commit_hash - string
```

了解了该关联的表结构后，接下来在 `Application` 模型上定义该关联：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasManyThrough;

class Application extends Model
{
    /**
     * Get all of the deployments for the application.
     */
    public function deployments(): HasManyThrough
    {
        return $this->hasManyThrough(Deployment::class, Environment::class);
    }
}
```

传递给 `hasManyThrough` 方法的第一个参数是我们希望访问的最终模型的名称，第二个参数是中间模型的名称。

或者，如果相关联的关联关系已经在所有涉及的模型上定义好了，你也可以通过调用 `through` 方法并传入这些关联的名称，流式地定义“远程一对多”关联。例如，如果 `Application` 模型定义了 `environments` 关联，且 `Environment` 模型定义了 `deployments` 关联，你可以像这样定义连接应用和部署记录的“远程一对多”关联：

```php
// String based syntax...
return $this->through('environments')->has('deployments');

// Dynamic syntax...
return $this->throughEnvironments()->hasDeployments();
```

尽管 `Deployment` 模型的表中不包含 `application_id` 字段，但 `hasManyThrough` 关联支持通过 `$application->deployments` 访问某个应用的部署记录。为了检索这些模型，Eloquent 会检查中间 `Environment` 模型表中的 `application_id` 字段。找到相关的环境 ID 后，再使用它们去查询 `Deployment` 模型的表。

<a id="has-many-through-key-conventions" name="has-many-through-key-conventions"></a>
#### 键名约定

在执行该关联的查询时，Eloquent 会使用常规的外键约定。如果你想自定义关联的键名，可以将它们作为第三个和第四个参数传递给 `hasManyThrough` 方法。第三个参数是中间模型上的外键名称，第四个参数是最终模型上的外键名称，第五个参数是本地键，而第六个参数是中间模型的本地键：

```php
class Application extends Model
{
    public function deployments(): HasManyThrough
    {
        return $this->hasManyThrough(
            Deployment::class,
            Environment::class,
            'application_id', // Foreign key on the environments table...
            'environment_id', // Foreign key on the deployments table...
            'id', // Local key on the applications table...
            'id' // Local key on the environments table...
        );
    }
}
```

或者，如前所述，如果相关联的关联关系已经在所有涉及的模型上定义好了，你可以调用 `through` 方法并传入这些关联的名称，流式地定义“远程一对多”关联。这种方式的优势在于可以复用现有模型关联上已经定义好的键名约定：

```php
// String based syntax...
return $this->through('environments')->has('deployments');

// Dynamic syntax...
return $this->throughEnvironments()->hasDeployments();
```

<a id="scoped-relationships" name="scoped-relationships"></a>
### 作用域关联

在模型中添加额外的方法来约束关联是很常见的做法。例如，你可以在 `User` 模型中添加一个 `featuredPosts` 方法，通过额外的 `where` 约束来限定范围更广的 `posts` 关联：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class User extends Model
{
    /**
     * Get the user's posts.
     */
    public function posts(): HasMany
    {
        return $this->hasMany(Post::class)->latest();
    }

    /**
     * Get the user's featured posts.
     */
    public function featuredPosts(): HasMany
    {
        return $this->posts()->where('featured', true);
    }
}
```

但是，如果你尝试通过 `featuredPosts` 方法创建模型，它的 `featured` 属性不会被设置为 `true`。如果你想通过关联方法创建模型，并同时指定应添加到通过该关联创建的所有模型上的属性，可以在构建关联查询时使用 `withAttributes` 方法：

```php
/**
 * Get the user's featured posts.
 */
public function featuredPosts(): HasMany
{
    return $this->posts()->withAttributes(['featured' => true]);
}
```

`withAttributes` 方法会使用给定的属性向查询添加 `where` 条件，同时还会将给定的属性添加到通过该关联方法创建的任何模型中：

```php
$post = $user->featuredPosts()->create(['title' => 'Featured Post']);

$post->featured; // true
```

若要指示 `withAttributes` 方法不要向查询添加 `where` 条件，可以将 `asConditions` 参数设置为 `false`：

```php
return $this->posts()->withAttributes(['featured' => true], asConditions: false);
```

<a id="many-to-many" name="many-to-many"></a>
## 多对多关联

多对多关联比 `hasOne` 和 `hasMany` 关联稍微复杂一些。多对多关联的一个例子是：一个用户拥有多个角色，同时这些角色也被应用中的其他用户所共享。例如，一个用户可能被分配了“Author”和“Editor”角色；然而，这些角色也可能同时被分配给其他用户。也就是说，一个用户拥有多个角色，一个角色也属于多个用户。

<a id="many-to-many-table-structure" name="many-to-many-table-structure"></a>
#### 表结构

要定义这种关联，需要三张数据库表：`users`、`roles` 和 `role_user`。`role_user` 表的命名源自相关模型名称的字母顺序，并包含 `user_id` 和 `role_id` 字段。该表作为连接用户和角色的中间表使用。

请记住，由于一个角色可以属于多个用户，我们不能简单地在 `roles` 表中放置一个 `user_id` 字段。否则将意味着一个角色只能属于单个用户。为了支持将角色分配给多个用户，必须使用 `role_user` 表。我们可以将此关联的表结构概括如下：

```text
users
    id - integer
    name - string

roles
    id - integer
    name - string

role_user
    user_id - integer
    role_id - integer
```

<a id="many-to-many-model-structure" name="many-to-many-model-structure"></a>
#### 模型结构

多对多关联是通过编写一个返回 `belongsToMany` 方法结果的方法来定义的。`belongsToMany` 方法由应用中的所有 Eloquent 模型所继承的 `Illuminate\Database\Eloquent\Model` 基类提供。例如，让我们在 `User` 模型上定义一个 `roles` 方法。传递给该方法的第一个参数是关联模型类的名称：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsToMany;

class User extends Model
{
    /**
     * The roles that belong to the user.
     */
    public function roles(): BelongsToMany
    {
        return $this->belongsToMany(Role::class);
    }
}
```

定义好关联后，你可以使用动态关联属性 `roles` 来访问用户的角色：

```php
use App\Models\User;

$user = User::find(1);

foreach ($user->roles as $role) {
    // ...
}
```

由于所有关联同时也充当查询构造器，你可以调用 `roles` 方法并在查询上继续链式添加条件，从而为关联查询添加进一步的约束：

```php
$roles = User::find(1)->roles()->orderBy('name')->get();
```

为了确定关联的中间表名称，Eloquent 会按字母顺序拼接两个相关模型的名称。不过，你可以自由覆盖这一约定。只需向 `belongsToMany` 方法传递第二个参数即可：

```php
return $this->belongsToMany(Role::class, 'role_user');
```

除了自定义中间表的名称外，你还可以向 `belongsToMany` 方法传递额外的参数来自定义该表上键的字段名称。第三个参数是定义该关联的当前模型的外键名称，第四个参数是要连接的关联模型的外键名称：

```php
return $this->belongsToMany(Role::class, 'role_user', 'user_id', 'role_id');
```

<a id="many-to-many-defining-the-inverse-of-the-relationship" name="many-to-many-defining-the-inverse-of-the-relationship"></a>
#### 定义反向关联

要定义多对多关联的“反向”关联，你应在关联模型上定义一个同样返回 `belongsToMany` 方法结果的方法。为了完善我们的用户 / 角色示例，让我们在 `Role` 模型上定义 `users` 方法：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsToMany;

class Role extends Model
{
    /**
     * The users that belong to the role.
     */
    public function users(): BelongsToMany
    {
        return $this->belongsToMany(User::class);
    }
}
```

如你所见，除了引用的模型是 `App\Models\User` 外，该关联的定义方式与 `User` 模型中的对应方法完全相同。由于我们复用了 `belongsToMany` 方法，在定义多对多关联的“反向”关联时，所有常规的表名和键名自定义选项同样可用。

<a id="retrieving-intermediate-table-columns" name="retrieving-intermediate-table-columns"></a>
### 获取中间表字段

如前所述，处理多对多关联需要存在一张中间表。Eloquent 提供了一些非常实用的方法来与这张表交互。例如，假设我们的 `User` 模型关联了多个 `Role` 模型。在访问该关联后，我们可以通过模型上的 `pivot` 属性访问中间表：

```php
use App\Models\User;

$user = User::find(1);

foreach ($user->roles as $role) {
    echo $role->pivot->created_at;
}
```

请注意，我们检索到的每个 `Role` 模型都会被自动赋予一个 `pivot` 属性。该属性包含一个代表中间表的模型。

默认情况下，`pivot` 模型上只会包含模型的键。如果你的中间表包含额外的属性，必须在定义关联时指定它们：

```php
return $this->belongsToMany(Role::class)->withPivot('active', 'created_by');
```

如果你希望中间表拥有由 Eloquent 自动维护的 `created_at` 和 `updated_at` 时间戳，请在定义关联时调用 `withTimestamps` 方法：

```php
return $this->belongsToMany(Role::class)->withTimestamps();
```

> [!WARNING]
> 使用 Eloquent 自动维护时间戳的中间表必须同时包含 `created_at` 和 `updated_at` 时间戳字段。

<a id="customizing-the-pivot-attribute-name" name="customizing-the-pivot-attribute-name"></a>
#### 自定义 `pivot` 属性名称

如前所述，可以通过模型上的 `pivot` 属性访问来自中间表的属性。不过，你可以自由自定义该属性的名称，以更好地反映它在应用中的用途。

例如，如果你的应用中有可以订阅播客的用户，那么用户和播客之间很可能存在多对多关联。在这种情况下，你可能希望将中间表属性重命名为 `subscription`，而不是 `pivot`。这可以在定义关联时使用 `as` 方法来实现：

```php
return $this->belongsToMany(Podcast::class)
    ->as('subscription')
    ->withTimestamps();
```

指定自定义中间表属性后，你就可以使用自定义的名称来访问中间表数据：

```php
$users = User::with('podcasts')->get();

foreach ($users->flatMap->podcasts as $podcast) {
    echo $podcast->subscription->created_at;
}
```

<a id="filtering-queries-via-intermediate-table-columns" name="filtering-queries-via-intermediate-table-columns"></a>
### 通过中间表字段过滤查询

在定义关联时，你还可以使用 `wherePivot`、`wherePivotIn`、`wherePivotNotIn`、`wherePivotBetween`、`wherePivotNotBetween`、`wherePivotNull` 和 `wherePivotNotNull` 方法来过滤 `belongsToMany` 关联查询返回的结果：

```php
return $this->belongsToMany(Role::class)
    ->wherePivot('approved', 1);

return $this->belongsToMany(Role::class)
    ->wherePivotIn('priority', [1, 2]);

return $this->belongsToMany(Role::class)
    ->wherePivotNotIn('priority', [1, 2]);

return $this->belongsToMany(Podcast::class)
    ->as('subscriptions')
    ->wherePivotBetween('created_at', ['2020-01-01 00:00:00', '2020-12-31 00:00:00']);

return $this->belongsToMany(Podcast::class)
    ->as('subscriptions')
    ->wherePivotNotBetween('created_at', ['2020-01-01 00:00:00', '2020-12-31 00:00:00']);

return $this->belongsToMany(Podcast::class)
    ->as('subscriptions')
    ->wherePivotNull('expired_at');

return $this->belongsToMany(Podcast::class)
    ->as('subscriptions')
    ->wherePivotNotNull('expired_at');
```

`wherePivot` 会向查询添加一个 where 子句约束，但在通过所定义的关联创建新模型时不会添加指定的值。如果你需要在查询和创建关联时都使用特定的中间表（pivot）值，可以使用 `withPivotValue` 方法：

```php
return $this->belongsToMany(Role::class)
    ->withPivotValue('approved', 1);
```

<a id="ordering-queries-via-intermediate-table-columns" name="ordering-queries-via-intermediate-table-columns"></a>
### 通过中间表字段排序查询

你可以使用 `orderByPivot` 和 `orderByPivotDesc` 方法对 `belongsToMany` 关联查询返回的结果进行排序。在下面的示例中，我们将检索用户的所有最新徽章：

```php
return $this->belongsToMany(Badge::class)
    ->where('rank', 'gold')
    ->orderByPivotDesc('created_at');
```
<a id="defining-custom-intermediate-table-models" name="defining-custom-intermediate-table-models"></a>
### 定义自定义中间表模型

如果你想定义一个自定义模型来表示多对多关联的中间表，可以在定义关联时调用 `using` 方法。自定义中间表模型（pivot model）让你有机会在中间表模型上定义额外的行为，例如方法和属性类型转换。

自定义多对多中间表模型应继承 `Illuminate\Database\Eloquent\Relations\Pivot` 类，而自定义多态多对多中间表模型应继承 `Illuminate\Database\Eloquent\Relations\MorphPivot` 类。例如，我们可以定义一个使用自定义 `RoleUser` 中间表模型的 `Role` 模型：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsToMany;

class Role extends Model
{
    /**
     * The users that belong to the role.
     */
    public function users(): BelongsToMany
    {
        return $this->belongsToMany(User::class)->using(RoleUser::class);
    }
}
```

在定义 `RoleUser` 模型时，你应该继承 `Illuminate\Database\Eloquent\Relations\Pivot` 类：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Relations\Pivot;

class RoleUser extends Pivot
{
    // ...
}
```

> [!WARNING]
> 中间表模型不能使用 `SoftDeletes` Trait。如果你需要软删除中间表记录，请考虑将你的中间表模型转换为一个实际的 Eloquent 模型。

<a id="custom-pivot-models-and-incrementing-ids" name="custom-pivot-models-and-incrementing-ids"></a>
#### 自定义中间表模型与自增 ID

如果你定义了一个使用自定义中间表模型的多对多关联，并且该中间表模型拥有自增主键，你应当确保你的自定义中间表模型类使用了 `Table` 注解属性且将 `incrementing` 设置为 `true`：

```php
use Illuminate\Database\Eloquent\Attributes\Table;
use Illuminate\Database\Eloquent\Relations\Pivot;

#[Table(incrementing: true)]
class RoleUser extends Pivot
{
    // ...
}
```

<a id="automatically-hydrating-pivot-relationships" name="automatically-hydrating-pivot-relationships"></a>
#### 自动填充中间表关联

当自定义中间表模型为声明关联的模型和被关联的模型定义了 `belongsTo` 关联时，你可以调用 `chaperone` 方法在每个中间表模型上自动填充这些关联。这可以避免在通过中间表访问这些模型时产生额外的查询：

```php
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\BelongsToMany;
use Illuminate\Database\Eloquent\Relations\Pivot;

class RoleUser extends Pivot
{
    public function role(): BelongsTo
    {
        return $this->belongsTo(Role::class);
    }

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}

class Role extends Model
{
    public function users(): BelongsToMany
    {
        return $this->belongsToMany(User::class)
            ->using(RoleUser::class)
            ->chaperone();
    }
}
```

Eloquent 会尝试推断中间表关联的名称。如果你的中间表模型使用了非标准名称，请将声明方关联名称和被关联方关联名称传递给 `chaperone`：

```php
return $this->belongsToMany(User::class)
    ->using(RoleUser::class)
    ->chaperone(declaring: 'role', related: 'user');
```

<a id="polymorphic-relationships" name="polymorphic-relationships"></a>
## 多态关联

多态关联允许子模型通过单个关联属于多个不同类型的模型。例如，假设你正在构建一个允许用户分享博客文章和视频的应用。在这样的应用中，`Comment` 模型可能同时属于 `Post` 模型和 `Video` 模型。

<a id="one-to-one-polymorphic-relations" name="one-to-one-polymorphic-relations"></a>
### 一对一（多态）

<a id="one-to-one-polymorphic-table-structure" name="one-to-one-polymorphic-table-structure"></a>
#### 表结构

一对一多态关联与普通的一对一关联类似；不过，子模型可以通过单个关联属于多种不同类型的模型。例如，博客中的 `Post` 和 `User` 可以共享与 `Image` 模型的多态关联。使用一对一多态关联可以让你拥有一张存储唯一图片的单独数据表，这些图片既可以关联到文章，也可以关联到用户。首先，让我们来看看表结构：

```text
posts
    id - integer
    name - string

users
    id - integer
    name - string

images
    id - integer
    url - string
    imageable_type - string
    imageable_id - integer
```

请注意 `images` 表上的 `imageable_id` 和 `imageable_type` 字段。`imageable_id` 字段将包含文章或用户的 ID 值，而 `imageable_type` 字段将包含父模型的类名。Eloquent 使用 `imageable_type` 字段来确定在访问 `imageable` 关联时应返回哪种「类型」的父模型。在这个例子中，该字段将包含 `App\Models\Post` 或 `App\Models\User`。

<a id="one-to-one-polymorphic-model-structure" name="one-to-one-polymorphic-model-structure"></a>
#### 模型结构

接下来，让我们来看看构建此关联所需的模型定义：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphTo;

class Image extends Model
{
    /**
     * Get the parent imageable model (user or post).
     */
    public function imageable(): MorphTo
    {
        return $this->morphTo();
    }
}

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphOne;

class Post extends Model
{
    /**
     * Get the post's image.
     */
    public function image(): MorphOne
    {
        return $this->morphOne(Image::class, 'imageable');
    }
}

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphOne;

class User extends Model
{
    /**
     * Get the user's image.
     */
    public function image(): MorphOne
    {
        return $this->morphOne(Image::class, 'imageable');
    }
}
```

<a id="one-to-one-polymorphic-retrieving-the-relationship" name="one-to-one-polymorphic-retrieving-the-relationship"></a>
#### 检索关联

定义好数据库表和模型后，你就可以通过模型来访问这些关联了。例如，要检索文章的图片，我们可以访问 `image` 动态关联属性：

```php
use App\Models\Post;

$post = Post::find(1);

$image = $post->image;
```

你可以通过访问调用了 `morphTo` 的方法名来检索多态模型的父模型。在这个例子中，就是 `Image` 模型上的 `imageable` 方法。因此，我们将把该方法作为动态关联属性来访问：

```php
use App\Models\Image;

$image = Image::find(1);

$imageable = $image->imageable;
```

`Image` 模型上的 `imageable` 关联将返回一个 `Post` 或 `User` 实例，具体取决于拥有该图片的模型类型。

<a id="morph-one-to-one-key-conventions" name="morph-one-to-one-key-conventions"></a>
#### 键名约定

如有需要，你可以指定多态子模型所使用的「id」和「type」字段名称。如果这样做，请确保始终将关联名称作为第一个参数传递给 `morphTo` 方法。通常，该值应与方法名匹配，因此你可以使用 PHP 的 `__FUNCTION__` 常量：

```php
/**
 * Get the model that the image belongs to.
 */
public function imageable(): MorphTo
{
    return $this->morphTo(__FUNCTION__, 'imageable_type', 'imageable_id');
}
```

<a id="one-to-many-polymorphic-relations" name="one-to-many-polymorphic-relations"></a>
### 一对多（多态）

<a id="one-to-many-polymorphic-table-structure" name="one-to-many-polymorphic-table-structure"></a>
#### 表结构

一对多多态关联与普通的一对多关联类似；不过，子模型可以通过单个关联属于多种不同类型的模型。例如，假设你的应用用户可以「评论」文章和视频。使用多态关联，你可以使用单张 `comments` 表来同时存储文章和视频的评论。首先，让我们来看看构建此关联所需的表结构：

```text
posts
    id - integer
    title - string
    body - text

videos
    id - integer
    title - string
    url - string

comments
    id - integer
    body - text
    commentable_type - string
    commentable_id - integer
```

<a id="one-to-many-polymorphic-model-structure" name="one-to-many-polymorphic-model-structure"></a>
#### 模型结构

接下来，让我们来看看构建此关联所需的模型定义：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphTo;

class Comment extends Model
{
    /**
     * Get the parent commentable model (post or video).
     */
    public function commentable(): MorphTo
    {
        return $this->morphTo();
    }
}

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphMany;

class Post extends Model
{
    /**
     * Get all of the post's comments.
     */
    public function comments(): MorphMany
    {
        return $this->morphMany(Comment::class, 'commentable');
    }
}

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphMany;

class Video extends Model
{
    /**
     * Get all of the video's comments.
     */
    public function comments(): MorphMany
    {
        return $this->morphMany(Comment::class, 'commentable');
    }
}
```

<a id="one-to-many-polymorphic-retrieving-the-relationship" name="one-to-many-polymorphic-retrieving-the-relationship"></a>
#### 检索关联

定义好数据库表和模型后，你就可以通过模型的动态关联属性来访问这些关联了。例如，要访问一篇文章的所有评论，我们可以使用 `comments` 动态属性：

```php
use App\Models\Post;

$post = Post::find(1);

foreach ($post->comments as $comment) {
    // ...
}
```

你也可以通过访问调用了 `morphTo` 的方法名来检索多态子模型的父模型。在这个例子中，就是 `Comment` 模型上的 `commentable` 方法。因此，我们将把该方法作为动态关联属性来访问，以获取该评论的父模型：

```php
use App\Models\Comment;

$comment = Comment::find(1);

$commentable = $comment->commentable;
```

`Comment` 模型上的 `commentable` 关联将返回一个 `Post` 或 `Video` 实例，具体取决于哪个类型的模型是该评论的父模型。

<a id="polymorphic-automatically-hydrating-parent-models-on-children" name="polymorphic-automatically-hydrating-parent-models-on-children"></a>
#### 在子模型上自动填充父模型

即使使用了 Eloquent 预加载，如果你在遍历子模型时尝试从子模型访问父模型，仍然可能会出现「N + 1」查询问题：

```php
$posts = Post::with('comments')->get();

foreach ($posts as $post) {
    foreach ($post->comments as $comment) {
        echo $comment->commentable->title;
    }
}
```

在上面的示例中，引入了「N + 1」查询问题，因为尽管为每个 `Post` 模型预加载了评论，但 Eloquent 并不会自动在每个子 `Comment` 模型上填充其父级 `Post` 模型。

如果你希望 Eloquent 自动将父模型填充到其子模型上，可以在定义 `morphMany` 关联时调用 `chaperone` 方法：

```php
class Post extends Model
{
    /**
     * Get all of the post's comments.
     */
    public function comments(): MorphMany
    {
        return $this->morphMany(Comment::class, 'commentable')->chaperone();
    }
}
```

或者，如果你想在运行时选择启用自动填充父模型，可以在预加载该关联时调用 `chaperone`：

```php
use App\Models\Post;

$posts = Post::with([
    'comments' => fn ($comments) => $comments->chaperone(),
])->get();
```

<a id="one-of-many-polymorphic-relations" name="one-of-many-polymorphic-relations"></a>
### 多中取一（多态）

有时一个模型可能有多个关联模型，但你希望轻松地检索该关联中「最新」或「最旧」的关联模型。例如，一个 `User` 模型可能关联了多个 `Image` 模型，但你想定义一个便捷的方式来与用户最近上传的那张图片进行交互。你可以将 `morphOne` 关联类型与 `ofMany` 系列方法结合使用来实现这一点：

```php
/**
 * Get the user's most recent image.
 */
public function latestImage(): MorphOne
{
    return $this->morphOne(Image::class, 'imageable')->latestOfMany();
}
```

同样地，你也可以定义一个方法来检索关联中「最旧」或第一个关联模型：

```php
/**
 * Get the user's oldest image.
 */
public function oldestImage(): MorphOne
{
    return $this->morphOne(Image::class, 'imageable')->oldestOfMany();
}
```

默认情况下，`latestOfMany` 和 `oldestOfMany` 方法会根据模型的主键检索最新或最旧的关联模型，因此该主键必须是可排序的。不过，有时你可能希望使用不同的排序条件从较大的关联集合中检索单个模型。

例如，使用 `ofMany` 方法，你可以检索用户获「赞」最多的图片。`ofMany` 方法接受可排序的列名作为第一个参数，以及在查询关联模型时要应用的聚合函数（`min` 或 `max`）作为第二个参数：

```php
/**
 * Get the user's most popular image.
 */
public function bestImage(): MorphOne
{
    return $this->morphOne(Image::class, 'imageable')->ofMany('likes', 'max');
}
```

> [!NOTE]
> 还可以构建更高级的「多中取一」关联。如需了解更多信息，请参阅[多中取一关联文档](#advanced-has-one-of-many-relationships)。

<a id="many-to-many-polymorphic-relations" name="many-to-many-polymorphic-relations"></a>
### 多对多（多态）

<a id="many-to-many-polymorphic-table-structure" name="many-to-many-polymorphic-table-structure"></a>
#### 表结构

多对多多态关联比「一对一多态」和「一对多多态」关联稍微复杂一些。例如，`Post` 模型和 `Video` 模型可以共享与 `Tag` 模型的多态关联。在这种情况下使用多对多多态关联，可以让你的应用拥有一张存储唯一标签的单独数据表，这些标签既可以关联到文章，也可以关联到视频。首先，让我们来看看构建此关联所需的表结构：

```text
posts
    id - integer
    name - string

videos
    id - integer
    name - string

tags
    id - integer
    name - string

taggables
    tag_id - integer
    taggable_type - string
    taggable_id - integer
```

> [!NOTE]
> 在深入了解多态多对多关联之前，先阅读普通[多对多关联](#many-to-many)文档可能会对你有所帮助。

<a id="many-to-many-polymorphic-model-structure" name="many-to-many-polymorphic-model-structure"></a>
#### 模型结构

接下来，我们准备在模型上定义关联。`Post` 和 `Video` 模型都将包含一个 `tags` 方法，用于调用基础 Eloquent 模型类提供的 `morphToMany` 方法。

`morphToMany` 方法接受被关联模型的名称以及「关联名称」。根据我们为中间表及其包含的键所分配的名称，我们将此关联命名为 "taggable"：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphToMany;

class Post extends Model
{
    /**
     * Get all of the tags for the post.
     */
    public function tags(): MorphToMany
    {
        return $this->morphToMany(Tag::class, 'taggable');
    }
}
```

<a id="many-to-many-polymorphic-defining-the-inverse-of-the-relationship" name="many-to-many-polymorphic-defining-the-inverse-of-the-relationship"></a>
#### 定义反向关联

接下来，在 `Tag` 模型上，你应该为它每一个可能的父模型定义一个方法。因此，在这个例子中，我们将定义一个 `posts` 方法和一个 `videos` 方法。这两个方法都应该返回 `morphedByMany` 方法的结果。

`morphedByMany` 方法接受被关联模型的名称以及「关联名称」。根据我们为中间表及其包含的键所分配的名称，我们将此关联命名为 "taggable"：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphToMany;

class Tag extends Model
{
    /**
     * Get all of the posts that are assigned this tag.
     */
    public function posts(): MorphToMany
    {
        return $this->morphedByMany(Post::class, 'taggable');
    }

    /**
     * Get all of the videos that are assigned this tag.
     */
    public function videos(): MorphToMany
    {
        return $this->morphedByMany(Video::class, 'taggable');
    }
}
```

<a id="many-to-many-polymorphic-retrieving-the-relationship" name="many-to-many-polymorphic-retrieving-the-relationship"></a>
#### 检索关联

定义好数据库表和模型后，你就可以通过模型来访问这些关联了。例如，要访问一篇文章的所有标签，你可以使用 `tags` 动态关联属性：

```php
use App\Models\Post;

$post = Post::find(1);

foreach ($post->tags as $tag) {
    // ...
}
```

你可以通过在多态子模型上访问调用了 `morphedByMany` 的方法名来检索多态关联的父模型。在这个例子中，就是 `Tag` 模型上的 `posts` 或 `videos` 方法：

```php
use App\Models\Tag;

$tag = Tag::find(1);

foreach ($tag->posts as $post) {
    // ...
}

foreach ($tag->videos as $video) {
    // ...
}
```

<a id="custom-polymorphic-types" name="custom-polymorphic-types"></a>
### 自定义多态类型

默认情况下，Laravel 会使用完全限定类名来存储关联模型的「类型」。例如，在上面 `Comment` 模型可以属于 `Post` 或 `Video` 模型的一对多关联示例中，默认的 `commentable_type` 将分别是 `App\Models\Post` 或 `App\Models\Video`。不过，你可能希望将这些值与应用的内部结构解耦。

例如，我们可以使用简单的字符串（如 `post` 和 `video`）来代替模型名作为「类型」。这样做的话，即使模型被重命名，数据库中多态「类型」字段的值依然有效：

```php
use Illuminate\Database\Eloquent\Relations\Relation;

Relation::enforceMorphMap([
    'post' => 'App\Models\Post',
    'video' => 'App\Models\Video',
]);
```

你可以在 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用 `enforceMorphMap` 方法，或者如果你愿意，也可以创建一个单独的服务提供者。

你可以在运行时使用模型的 `getMorphClass` 方法来确定给定模型的多态别名。相反，你可以使用 `Relation::getMorphedModel` 方法来确定与多态别名关联的完全限定类名：

```php
use Illuminate\Database\Eloquent\Relations\Relation;

$alias = $post->getMorphClass();

$class = Relation::getMorphedModel($alias);
```

> [!WARNING]
> 当向现有应用添加「多态映射（morph map）」时，数据库中每一个仍然包含完全限定类名的可多态 `*_type` 字段值都需要转换为其对应的「映射」名称。

<a id="dynamic-relationships" name="dynamic-relationships"></a>
### 动态关联

你可以使用 `resolveRelationUsing` 方法在运行时定义 Eloquent 模型之间的关联。虽然在常规应用开发中通常不推荐这样做，但在开发 Laravel 扩展包时这偶尔会很有用。

`resolveRelationUsing` 方法接受所需的关联名称作为第一个参数。传递给该方法的第二个参数应该是一个闭包，该闭包接收模型实例并返回一个有效的 Eloquent 关联定义。通常，你应该在[服务提供者](/php/docs/13.x/providers)的 boot 方法中配置动态关联：

```php
use App\Models\Order;
use App\Models\Customer;

Order::resolveRelationUsing('customer', function (Order $orderModel) {
    return $orderModel->belongsTo(Customer::class, 'customer_id');
});
```

> [!WARNING]
> 在定义动态关联时，务必为 Eloquent 关联方法显式提供键名参数。

<a id="querying-relations" name="querying-relations"></a>
## 查询关联

由于所有 Eloquent 关联都是通过方法定义的，你可以调用这些方法来获取关联实例，而无需实际执行查询来加载关联模型。此外，所有类型的 Eloquent 关联也都可以作为[查询构造器](/php/docs/13.x/queries)使用，从而允许你在最终对数据库执行 SQL 查询之前，继续向关联查询链式添加约束条件。

例如，假设在一个博客应用中，一个 `User` 模型拥有多个关联的 `Post` 模型：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class User extends Model
{
    /**
     * Get all of the posts for the user.
     */
    public function posts(): HasMany
    {
        return $this->hasMany(Post::class);
    }
}
```

你可以像这样查询 `posts` 关联并向其添加额外的约束条件：

```php
use App\Models\User;

$user = User::find(1);

$user->posts()->where('active', 1)->get();
```

你可以在关联上使用 Laravel [查询构造器](/php/docs/13.x/queries)的任意方法，因此请务必查阅查询构造器文档，以了解所有可用的方法。
<a id="chaining-orwhere-clauses-after-relationships" name="chaining-orwhere-clauses-after-relationships"></a>
#### 在关联之后链式调用 `orWhere` 子句

如上例所示，你在查询关联时可以自由添加额外的约束条件。但是，在关联之后链式调用 `orWhere` 子句时需谨慎，因为 `orWhere` 子句在逻辑上会与关联约束处于同一层级：

```php
$user->posts()
    ->where('active', 1)
    ->orWhere('votes', '>=', 100)
    ->get();
```

上面的示例将生成以下 SQL。正如你所看到的，`or` 子句指示查询返回_任何_投票数大于 100 的文章，该查询不再受限于特定用户：

```sql
select *
from posts
where user_id = ? and active = 1 or votes >= 100
```

在大多数情况下，你应该使用[逻辑分组](/php/docs/13.x/queries#logical-grouping)将条件检查放在括号内：

```php
use Illuminate\Database\Eloquent\Builder;

$user->posts()
    ->where(function (Builder $query) {
        return $query->where('active', 1)
            ->orWhere('votes', '>=', 100);
    })
    ->get();
```

上面的示例将生成以下 SQL。请注意，逻辑分组已正确地对约束条件进行了分组，并且该查询仍然受限于特定用户：

```sql
select *
from posts
where user_id = ? and (active = 1 or votes >= 100)
```

<a id="relationship-methods-vs-dynamic-properties" name="relationship-methods-vs-dynamic-properties"></a>
### 关联方法与动态属性

如果你不需要向 Eloquent 关联查询添加额外的约束条件，你可以像访问属性一样访问关联。例如，继续使用我们的 `User` 和 `Post` 示例模型，我们可以像这样访问用户的所有文章：

```php
use App\Models\User;

$user = User::find(1);

foreach ($user->posts as $post) {
    // ...
}
```

动态关联属性执行的是“延迟加载”，这意味着它们只会在你实际访问它们时才加载其关联数据。正因如此，开发者经常使用[预加载](#eager-loading)来预先加载那些在加载模型后必然会被访问的关联。预加载可以显著减少加载模型关联时必须执行的 SQL 查询次数。

<a id="querying-relationship-existence" name="querying-relationship-existence"></a>
### 查询关联的存在性

在检索模型记录时，你可能希望根据关联是否存在来限制结果。例如，假设你想检索至少有一条评论的所有博客文章。为此，你可以将关联的名称传递给 `has` 和 `orHas` 方法：

```php
use App\Models\Post;

// Retrieve all posts that have at least one comment...
$posts = Post::has('comments')->get();
```

你还可以指定运算符和计数值以进一步自定义查询：

```php
// Retrieve all posts that have three or more comments...
$posts = Post::has('comments', '>=', 3)->get();
```

可以使用“点”语法构造嵌套的 `has` 语句。例如，你可以检索所有至少有一条评论且该评论至少有一张图片的文章：

```php
// Retrieve posts that have at least one comment with images...
$posts = Post::has('comments.images')->get();
```

如果你需要更强大的功能，可以使用 `whereHas` 和 `orWhereHas` 方法在 `has` 查询上定义额外的查询约束，例如检查评论的内容：

```php
use Illuminate\Database\Eloquent\Builder;

// Retrieve posts with at least one comment containing words like code%...
$posts = Post::whereHas('comments', function (Builder $query) {
    $query->where('content', 'like', 'code%');
})->get();

// Retrieve posts with at least ten comments containing words like code%...
$posts = Post::whereHas('comments', function (Builder $query) {
    $query->where('content', 'like', 'code%');
}, '>=', 10)->get();
```

> [!WARNING]
> Eloquent 目前不支持跨数据库查询关联的存在性。关联必须位于同一个数据库中。

<a id="many-to-many-relationship-existence-queries" name="many-to-many-relationship-existence-queries"></a>
#### 多对多关联存在性查询

`whereAttachedTo` 方法可用于查询与某个模型或模型集合存在多对多关联关系的模型：

```php
$users = User::whereAttachedTo($role)->get();
```

你也可以向 `whereAttachedTo` 方法提供一个[集合](/php/docs/13.x/eloquent-collections)实例。这样做时，Laravel 将检索与该集合中任意模型存在关联的模型：

```php
$tags = Tag::whereLike('name', '%laravel%')->get();

$posts = Post::whereAttachedTo($tags)->get();
```

<a id="inline-relationship-existence-queries" name="inline-relationship-existence-queries"></a>
#### 内联关联存在性查询

如果你想查询关联的存在性，并同时在关联查询上附加单个简单的 where 条件，使用 `whereRelation`、`orWhereRelation`、`whereMorphRelation` 和 `orWhereMorphRelation` 方法可能会更方便。例如，我们可以查询所有包含未审核评论的文章：

```php
use App\Models\Post;

$posts = Post::whereRelation('comments', 'is_approved', false)->get();
```

当然，就像调用查询构造器的 `where` 方法一样，你也可以指定一个运算符：

```php
$posts = Post::whereRelation(
    'comments', 'created_at', '>=', now()->minus(hours: 1)
)->get();
```

<a id="querying-relationship-absence" name="querying-relationship-absence"></a>
### 查询关联的不存在性

在检索模型记录时，你可能希望根据关联是否不存在来限制结果。例如，假设你想检索所有**没有**任何评论的博客文章。为此，你可以将关联的名称传递给 `doesntHave` 和 `orDoesntHave` 方法：

```php
use App\Models\Post;

$posts = Post::doesntHave('comments')->get();
```

如果你需要更强大的功能，可以使用 `whereDoesntHave` 和 `orWhereDoesntHave` 方法向 `doesntHave` 查询添加额外的查询约束，例如检查评论的内容：

```php
use Illuminate\Database\Eloquent\Builder;

$posts = Post::whereDoesntHave('comments', function (Builder $query) {
    $query->where('content', 'like', 'code%');
})->get();
```

你可以使用“点”语法对嵌套关联执行查询。例如，以下查询将检索所有没有评论的文章，以及虽然有评论但其中没有任何一条评论来自被封禁用户的文章：

```php
use Illuminate\Database\Eloquent\Builder;

$posts = Post::whereDoesntHave('comments.author', function (Builder $query) {
    $query->where('banned', 1);
})->get();
```

<a id="querying-morph-to-relationships" name="querying-morph-to-relationships"></a>
### 查询多态关联（Morph To）

要查询“morph to”关联的存在性，你可以使用 `whereHasMorph` 和 `whereDoesntHaveMorph` 方法。这些方法接受关联的名称作为第一个参数。接下来，这些方法接受你希望包含在查询中的关联模型名称。最后，你可以提供一个用于自定义关联查询的闭包：

```php
use App\Models\Comment;
use App\Models\Post;
use App\Models\Video;
use Illuminate\Database\Eloquent\Builder;

// Retrieve comments associated to posts or videos with a title like code%...
$comments = Comment::whereHasMorph(
    'commentable',
    [Post::class, Video::class],
    function (Builder $query) {
        $query->where('title', 'like', 'code%');
    }
)->get();

// Retrieve comments associated to posts with a title not like code%...
$comments = Comment::whereDoesntHaveMorph(
    'commentable',
    Post::class,
    function (Builder $query) {
        $query->where('title', 'like', 'code%');
    }
)->get();
```

有时你可能需要根据关联多态模型的“类型”添加查询约束。传递给 `whereHasMorph` 方法的闭包可以接收一个 `$type` 值作为其第二个参数。此参数允许你检查正在构建的查询的“类型”：

```php
use Illuminate\Database\Eloquent\Builder;

$comments = Comment::whereHasMorph(
    'commentable',
    [Post::class, Video::class],
    function (Builder $query, string $type) {
        $column = $type === Post::class ? 'content' : 'title';

        $query->where($column, 'like', 'code%');
    }
)->get();
```

有时你可能想要查询“morph to”关联父级的子模型。你可以使用 `whereMorphedTo` 和 `whereNotMorphedTo` 方法来实现这一点，它们会自动为给定模型确定正确的多态类型映射。这些方法接受 `morphTo` 关联的名称作为第一个参数，关联的父模型作为第二个参数：

```php
$comments = Comment::whereMorphedTo('commentable', $post)
    ->orWhereMorphedTo('commentable', $video)
    ->get();
```

<a id="querying-all-morph-to-related-models" name="querying-all-morph-to-related-models"></a>
#### 查询所有关联模型

你可以提供 `*` 作为通配符值，而无需传递可能的多态模型数组。这将指示 Laravel 从数据库中检索所有可能的多态类型。Laravel 将执行一次额外的查询来完成此操作：

```php
use Illuminate\Database\Eloquent\Builder;

$comments = Comment::whereHasMorph('commentable', '*', function (Builder $query) {
    $query->where('title', 'like', 'foo%');
})->get();
```

<a id="aggregating-related-models" name="aggregating-related-models"></a>
## 聚合关联模型

<a id="counting-related-models" name="counting-related-models"></a>
### 统计关联模型数量

有时你可能想要统计给定关联的关联模型数量，而无需实际加载这些模型。为此，你可以使用 `withCount` 方法。`withCount` 方法会在结果模型上添加一个 `{relation}_count` 属性：

```php
use App\Models\Post;

$posts = Post::withCount('comments')->get();

foreach ($posts as $post) {
    echo $post->comments_count;
}
```

通过向 `withCount` 方法传递一个数组，你可以为多个关联添加“计数”，同时还可以向查询添加额外的约束：

```php
use Illuminate\Database\Eloquent\Builder;

$posts = Post::withCount(['votes', 'comments' => function (Builder $query) {
    $query->where('content', 'like', 'code%');
}])->get();

echo $posts[0]->votes_count;
echo $posts[0]->comments_count;
```

你还可以为关联计数结果起别名，从而允许对同一个关联进行多次计数：

```php
use Illuminate\Database\Eloquent\Builder;

$posts = Post::withCount([
    'comments',
    'comments as pending_comments_count' => function (Builder $query) {
        $query->where('approved', false);
    },
])->get();

echo $posts[0]->comments_count;
echo $posts[0]->pending_comments_count;
```

<a id="deferred-count-loading" name="deferred-count-loading"></a>
#### 延迟计数加载

使用 `loadCount` 方法，你可以在父模型已经检索出来之后再加载关联计数：

```php
$book = Book::first();

$book->loadCount('genres');
```

如果你需要在计数查询上设置额外的查询约束，可以传递一个以你希望计数的关联为键的数组。数组的值应当是接收查询构造器实例的闭包：

```php
$book->loadCount(['reviews' => function (Builder $query) {
    $query->where('rating', 5);
}]);
```

<a id="relationship-counting-and-custom-select-statements" name="relationship-counting-and-custom-select-statements"></a>
#### 关联计数与自定义 Select 语句

如果你将 `withCount` 与 `select` 语句结合使用，请确保在 `select` 方法之后调用 `withCount`：

```php
$posts = Post::select(['title', 'body'])
    ->withCount('comments')
    ->get();
```

<a id="other-aggregate-functions" name="other-aggregate-functions"></a>
### 其他聚合函数

除了 `withCount` 方法之外，Eloquent 还提供了 `withMin`、`withMax`、`withAvg`、`withSum` 和 `withExists` 方法。这些方法会在结果模型上添加一个 `{relation}_{function}_{column}` 属性：

```php
use App\Models\Post;

$posts = Post::withSum('comments', 'votes')->get();

foreach ($posts as $post) {
    echo $post->comments_sum_votes;
}
```

如果你希望使用其他名称访问聚合函数的结果，可以指定自己的别名：

```php
$posts = Post::withSum('comments as total_comments', 'votes')->get();

foreach ($posts as $post) {
    echo $post->total_comments;
}
```

与 `loadCount` 方法类似，这些方法也提供了延迟加载版本。可以对已经检索出来的 Eloquent 模型执行这些额外的聚合操作：

```php
$post = Post::first();

$post->loadSum('comments', 'votes');
```

如果你将这些聚合方法与 `select` 语句结合使用，请确保在 `select` 方法之后调用这些聚合方法：

```php
$posts = Post::select(['title', 'body'])
    ->withExists('comments')
    ->get();
```

<a id="counting-related-models-on-morph-to-relationships" name="counting-related-models-on-morph-to-relationships"></a>
### 统计 Morph To 关联上的关联模型数量

如果你想预加载一个“morph to”关联，同时加载该关联可能返回的不同实体的关联模型数量，可以将 `with` 方法与 `morphTo` 关联的 `morphWithCount` 方法结合使用。

在此示例中，假设 `Photo` 和 `Post` 模型可以创建 `ActivityFeed` 模型。我们假设 `ActivityFeed` 模型定义了一个名为 `parentable` 的“morph to”关联，允许我们为给定的 `ActivityFeed` 实例检索其父级 `Photo` 或 `Post` 模型。此外，假设 `Photo` 模型“拥有多个（has many）”`Tag` 模型，而 `Post` 模型“拥有多个（has many）”`Comment` 模型。

现在，假设我们想要检索 `ActivityFeed` 实例，并为每个 `ActivityFeed` 实例预加载 `parentable` 父模型。此外，我们还希望检索与每个父级照片关联的标签数量，以及与每篇父级文章关联的评论数量：

```php
use Illuminate\Database\Eloquent\Relations\MorphTo;

$activities = ActivityFeed::with([
    'parentable' => function (MorphTo $morphTo) {
        $morphTo->morphWithCount([
            Photo::class => ['tags'],
            Post::class => ['comments'],
        ]);
    }])->get();
```

<a id="morph-to-deferred-count-loading" name="morph-to-deferred-count-loading"></a>
#### 延迟计数加载

假设我们已经检索了一组 `ActivityFeed` 模型，现在想要为与动态信息流关联的各种 `parentable` 模型加载嵌套关联计数。你可以使用 `loadMorphCount` 方法来实现这一点：

```php
$activities = ActivityFeed::with('parentable')->get();

$activities->loadMorphCount('parentable', [
    Photo::class => ['tags'],
    Post::class => ['comments'],
]);
```

<a id="eager-loading" name="eager-loading"></a>
## 预加载

当将 Eloquent 关联作为属性访问时，关联模型是“延迟加载”的。这意味着在首次访问该属性之前，关联数据实际上并不会被加载。然而，Eloquent 可以在查询父模型的同时“预加载”关联。预加载可以缓解“N + 1”查询问题。为了说明 N + 1 查询问题，请考虑一个“属于（belongs to）”`Author` 模型的 `Book` 模型：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Book extends Model
{
    /**
     * Get the author that wrote the book.
     */
    public function author(): BelongsTo
    {
        return $this->belongsTo(Author::class);
    }
}
```

现在，让我们检索所有书籍及其作者：

```php
use App\Models\Book;

$books = Book::all();

foreach ($books as $book) {
    echo $book->author->name;
}
```

这个循环将先执行一次查询以检索数据库表中的所有书籍，然后为每本书再执行一次查询以检索该书的作者。因此，如果我们有 25 本书，上面的代码将运行 26 次查询：1 次查询用于获取所有书籍，另外 25 次查询用于检索每本书的作者。

幸运的是，我们可以使用预加载将此操作减少到仅两次查询。在构建查询时，你可以使用 `with` 方法指定应该预加载哪些关联：

```php
$books = Book::with('author')->get();

foreach ($books as $book) {
    echo $book->author->name;
}
```

对于此操作，只会执行两次查询 —— 一次查询用于检索所有书籍，另一次查询用于检索所有书籍对应的所有作者：

```sql
select * from books

select * from authors where id in (1, 2, 3, 4, 5, ...)
```

<a id="eager-loading-multiple-relationships" name="eager-loading-multiple-relationships"></a>
#### 预加载多个关联

有时你可能需要预加载多个不同的关联。为此，只需向 `with` 方法传递一个关联数组即可：

```php
$books = Book::with(['author', 'publisher'])->get();
```

<a id="nested-eager-loading" name="nested-eager-loading"></a>
#### 嵌套预加载

要预加载关联的关联，你可以使用“点”语法。例如，让我们预加载书籍的所有作者以及作者的所有个人联系方式：

```php
$books = Book::with('author.contacts')->get();
```

或者，你也可以通过向 `with` 方法提供嵌套数组来指定嵌套预加载的关联，这在预加载多个嵌套关联时会非常方便：

```php
$books = Book::with([
    'author' => [
        'contacts',
        'publisher',
    ],
])->get();
```

<a id="nested-eager-loading-morphto-relationships" name="nested-eager-loading-morphto-relationships"></a>
#### 嵌套预加载 `morphTo` 关联

如果你想预加载一个 `morphTo` 关联，以及该关联可能返回的不同实体上的嵌套关联，可以将 `with` 方法与 `morphTo` 关联的 `morphWith` 方法结合使用。为了帮助说明此方法，请考虑以下模型：

```php
<?php

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphTo;

class ActivityFeed extends Model
{
    /**
     * Get the parent of the activity feed record.
     */
    public function parentable(): MorphTo
    {
        return $this->morphTo();
    }
}
```

在此示例中，假设 `Event`、`Photo` 和 `Post` 模型可以创建 `ActivityFeed` 模型。此外，假设 `Event` 模型属于一个 `Calendar` 模型，`Photo` 模型与 `Tag` 模型关联，而 `Post` 模型属于一个 `Author` 模型。

使用这些模型定义和关联，我们可以检索 `ActivityFeed` 模型实例并预加载所有 `parentable` 模型及其各自的嵌套关联：

```php
use Illuminate\Database\Eloquent\Relations\MorphTo;

$activities = ActivityFeed::query()
    ->with(['parentable' => function (MorphTo $morphTo) {
        $morphTo->morphWith([
            Event::class => ['calendar'],
            Photo::class => ['tags'],
            Post::class => ['author'],
        ]);
    }])->get();
```

<a id="eager-loading-specific-columns" name="eager-loading-specific-columns"></a>
#### 预加载指定列

你可能并不总是需要所检索关联中的每一列。为此，Eloquent 允许你指定要检索关联的哪些列：

```php
$books = Book::with('author:id,name,book_id')->get();
```

> [!WARNING]
> 使用此功能时，你应该始终在要检索的列列表中包含 `id` 列以及任何相关的外键列。

<a id="eager-loading-by-default" name="eager-loading-by-default"></a>
#### 默认预加载

有时你可能希望在检索模型时始终加载某些关联。为此，你可以在模型上定义一个 `$with` 属性：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Book extends Model
{
    /**
     * The relationships that should always be loaded.
     *
     * @var array
     */
    protected $with = ['author'];

    /**
     * Get the author that wrote the book.
     */
    public function author(): BelongsTo
    {
        return $this->belongsTo(Author::class);
    }

    /**
     * Get the genre of the book.
     */
    public function genre(): BelongsTo
    {
        return $this->belongsTo(Genre::class);
    }
}
```

如果你想在单次查询中从 `$with` 属性中移除某一项，可以使用 `without` 方法：

```php
$books = Book::without('author')->get();
```

如果你想在单次查询中覆盖 `$with` 属性中的所有项，可以使用 `withOnly` 方法：

```php
$books = Book::withOnly('genre')->get();
```

<a id="constraining-eager-loads" name="constraining-eager-loads"></a>
### 约束预加载

有时你可能希望预加载一个关联，但同时也为预加载查询指定额外的查询条件。你可以通过向 `with` 方法传递一个关联数组来实现这一点，其中数组键是关联名称，数组值是一个向预加载查询添加额外约束的闭包：

```php
use App\Models\User;

$users = User::with(['posts' => function ($query) {
    $query->where('title', 'like', '%code%');
}])->get();
```

在此示例中，Eloquent 将仅预加载文章的 `title` 列包含单词 `code` 的文章。你可以调用其他[查询构造器](/php/docs/13.x/queries)方法来进一步自定义预加载操作：

```php
$users = User::with(['posts' => function ($query) {
    $query->orderBy('created_at', 'desc');
}])->get();
```
<a id="constraining-eager-loading-of-morph-to-relationships" name="constraining-eager-loading-of-morph-to-relationships"></a>
#### 约束 `morphTo` 关联的预加载

如果你正在预加载一个 `morphTo` 关联，Eloquent 将运行多个查询来获取每种类型的关联模型。你可以使用 `MorphTo` 关联的 `constrain` 方法为这些查询分别添加额外的约束条件：

```php
use Illuminate\Database\Eloquent\Relations\MorphTo;

$comments = Comment::with(['commentable' => function (MorphTo $morphTo) {
    $morphTo->constrain([
        Post::class => function ($query) {
            $query->whereNull('hidden_at');
        },
        Video::class => function ($query) {
            $query->where('type', 'educational');
        },
    ]);
}])->get();
```

在此示例中，Eloquent 将仅预加载未被隐藏的文章以及 `type` 值为 "educational" 的视频。

<a id="constraining-eager-loads-with-relationship-existence" name="constraining-eager-loads-with-relationship-existence"></a>
#### 根据关联存在性约束预加载

有时，你可能需要检查关联是否存在，同时根据相同的条件加载该关联。例如，你可能希望仅检索具有符合给定查询条件的子 `Post` 模型的 `User` 模型，同时预加载匹配的文章。你可以使用 `withWhereHas` 方法来实现这一点：

```php
use App\Models\User;

$users = User::withWhereHas('posts', function ($query) {
    $query->where('featured', true);
})->get();
```

<a id="lazy-eager-loading" name="lazy-eager-loading"></a>
### 延迟预加载

有时，你可能需要在父模型已经被检索出来之后再预加载关联。例如，当你需要动态决定是否加载关联模型时，这会非常有用：

```php
use App\Models\Book;

$books = Book::all();

if ($condition) {
    $books->load('author', 'publisher');
}
```

如果你需要为预加载查询设置额外的查询约束，可以传入一个以要加载的关联名称为键的数组。数组的值应当是接收查询实例的闭包实例：

```php
$author->load(['books' => function ($query) {
    $query->orderBy('published_date', 'asc');
}]);
```

如果只想在关联尚未加载时才加载它，请使用 `loadMissing` 方法：

```php
$book->loadMissing('author');
```

<a id="nested-lazy-eager-loading-morphto" name="nested-lazy-eager-loading-morphto"></a>
#### 嵌套延迟预加载与 `morphTo`

如果你想预加载一个 `morphTo` 关联，以及该关联可能返回的各种实体上的嵌套关联，可以使用 `loadMorph` 方法。

该方法接受 `morphTo` 关联的名称作为第一个参数，以及一个模型 / 关联键值对数组作为第二个参数。为了说明此方法，我们来看下面这个模型：

```php
<?php

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\MorphTo;

class ActivityFeed extends Model
{
    /**
     * Get the parent of the activity feed record.
     */
    public function parentable(): MorphTo
    {
        return $this->morphTo();
    }
}
```

在此示例中，假设 `Event`、`Photo` 和 `Post` 模型都可以创建 `ActivityFeed` 模型。此外，假设 `Event` 模型属于一个 `Calendar` 模型，`Photo` 模型关联了 `Tag` 模型，而 `Post` 模型属于一个 `Author` 模型。

利用这些模型定义和关联关系，我们可以检索 `ActivityFeed` 模型实例，并预加载所有 `parentable` 模型及其各自的嵌套关联：

```php
$activities = ActivityFeed::with('parentable')
    ->get()
    ->loadMorph('parentable', [
        Event::class => ['calendar'],
        Photo::class => ['tags'],
        Post::class => ['author'],
    ]);
```

<a id="automatic-eager-loading" name="automatic-eager-loading"></a>
### 自动预加载

在许多情况下，Laravel 可以自动预加载你访问的关联。要启用自动预加载，你应当在应用程序的 `AppServiceProvider` 的 `boot` 方法中调用 `Model::automaticallyEagerLoadRelationships` 方法：

```php
use Illuminate\Database\Eloquent\Model;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Model::automaticallyEagerLoadRelationships();
}
```

启用此功能后，Laravel 将尝试自动加载你访问的、此前尚未加载的任何关联。例如，考虑以下场景：

```php
use App\Models\User;

$users = User::all();

foreach ($users as $user) {
    foreach ($user->posts as $post) {
        foreach ($post->comments as $comment) {
            echo $comment->content;
        }
    }
}
```

通常情况下，上述代码会为每个用户执行一次查询以检索其文章，并为每篇文章执行一次查询以检索其评论。然而，当启用 `automaticallyEagerLoadRelationships` 功能后，当你尝试访问任意已检索用户的文章时，Laravel 会自动为该用户集合中的所有用户[延迟预加载](#lazy-eager-loading)文章。同样地，当你尝试访问任意已检索文章的评论时，系统也会为最初检索出的所有文章自动延迟预加载全部评论。

如果你不想全局启用自动预加载，仍然可以通过在集合上调用 `withRelationshipAutoloading` 方法，为单个 Eloquent 集合实例启用此功能：

```php
$users = User::where('vip', true)->get();

return $users->withRelationshipAutoloading();
```

<a id="preventing-lazy-loading" name="preventing-lazy-loading"></a>
### 防止延迟加载

如前所述，预加载关联通常能为你的应用程序带来显著的性能提升。因此，如果你愿意，可以指示 Laravel 始终禁止关联的延迟加载。为此，你可以调用 Eloquent 模型基类提供的 `preventLazyLoading` 方法。通常，你应当在应用程序的 `AppServiceProvider` 类的 `boot` 方法中调用该方法。

`preventLazyLoading` 方法接受一个可选的布尔参数，用于指示是否应该禁止延迟加载。例如，你可能希望仅在非生产环境中禁用延迟加载，这样即使生产代码中意外存在延迟加载的关联，生产环境也能继续正常运行：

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

禁止延迟加载后，当你的应用程序尝试延迟加载任何 Eloquent 关联时，Eloquent 将抛出 `Illuminate\Database\LazyLoadingViolationException` 异常。

你可以使用 `handleLazyLoadingViolationUsing` 方法自定义违反延迟加载规则时的行为。例如，使用此方法，你可以指示仅记录延迟加载违规日志，而不是通过抛出异常来中断应用程序的执行：

```php
Model::handleLazyLoadingViolationUsing(function (Model $model, string $relation) {
    $class = $model::class;

    info("Attempted to lazy load [{$relation}] on model [{$class}].");
});
```

<a id="inserting-and-updating-related-models" name="inserting-and-updating-related-models"></a>
## 插入和更新关联模型

<a id="the-save-method" name="the-save-method"></a>
### `save` 方法

Eloquent 提供了便捷的方法来向关联中添加新模型。例如，你可能需要为一篇文章添加一条新评论。无需手动设置 `Comment` 模型上的 `post_id` 属性，你可以直接使用关联的 `save` 方法来插入评论：

```php
use App\Models\Comment;
use App\Models\Post;

$comment = new Comment(['message' => 'A new comment.']);

$post = Post::find(1);

$post->comments()->save($comment);
```

请注意，我们没有将 `comments` 关联作为动态属性来访问，而是调用了 `comments` 方法以获取关联实例。`save` 方法会自动为新的 `Comment` 模型添加正确的 `post_id` 值。

如果需要保存多个关联模型，可以使用 `saveMany` 方法：

```php
$post = Post::find(1);

$post->comments()->saveMany([
    new Comment(['message' => 'A new comment.']),
    new Comment(['message' => 'Another new comment.']),
]);
```

`save` 和 `saveMany` 方法会持久化给定的模型实例，但不会将新持久化的模型添加到父模型上已加载的任何内存关联中。如果你计划在使用 `save` 或 `saveMany` 方法后访问该关联，可以使用 `refresh` 方法重新加载模型及其关联：

```php
$post->comments()->save($comment);

$post->refresh();

// All comments, including the newly saved comment...
$post->comments;
```

<a id="the-push-method" name="the-push-method"></a>
#### 递归保存模型和关联

如果你想保存模型及其所有关联关系，可以使用 `push` 方法。在此示例中，`Post` 模型及其评论和评论的作者都会被保存：

```php
$post = Post::find(1);

$post->comments[0]->message = 'Message';
$post->comments[0]->author->name = 'Author Name';

$post->push();
```

`pushQuietly` 方法可用于保存模型及其关联关系而不触发任何事件：

```php
$post->pushQuietly();
```

<a id="the-create-method" name="the-create-method"></a>
### `create` 方法

除了 `save` 和 `saveMany` 方法外，你还可以使用 `create` 方法，它接受一个属性数组，创建一个模型并将其插入数据库。`save` 与 `create` 的区别在于，`save` 接受一个完整的 Eloquent 模型实例，而 `create` 接受一个普通的 PHP `array`。`create` 方法将返回新创建的模型：

```php
use App\Models\Post;

$post = Post::find(1);

$comment = $post->comments()->create([
    'message' => 'A new comment.',
]);
```

你可以使用 `createMany` 方法来创建多个关联模型：

```php
$post = Post::find(1);

$post->comments()->createMany([
    ['message' => 'A new comment.'],
    ['message' => 'Another new comment.'],
]);
```

`createQuietly` 和 `createManyQuietly` 方法可用于创建单个或多个模型而不分发任何事件：

```php
$user = User::find(1);

$user->posts()->createQuietly([
    'title' => 'Post title.',
]);

$user->posts()->createManyQuietly([
    ['title' => 'First post.'],
    ['title' => 'Second post.'],
]);
```

你也可以使用 `findOrNew`、`firstOrNew`、`firstOrCreate` 和 `updateOrCreate` 方法在关联上[创建和更新模型](/php/docs/13.x/eloquent#upserts)。

> [!NOTE]
> 在使用 `create` 方法之前，请务必查阅[批量赋值](/php/docs/13.x/eloquent#mass-assignment)文档。

<a id="updating-belongs-to-relationships" name="updating-belongs-to-relationships"></a>
### Belongs To 关联

如果你想将一个子模型分配给一个新的父模型，可以使用 `associate` 方法。在此示例中，`User` 模型定义了一个指向 `Account` 模型的 `belongsTo` 关联。该 `associate` 方法会在子模型上设置外键：

```php
use App\Models\Account;

$account = Account::find(10);

$user->account()->associate($account);

$user->save();
```

要从子模型中移除父模型，可以使用 `dissociate` 方法。此方法会将该关联的外键设置为 `null`：

```php
$user->account()->dissociate();

$user->save();
```

<a id="updating-many-to-many-relationships" name="updating-many-to-many-relationships"></a>
### 多对多关联

<a id="attaching-detaching" name="attaching-detaching"></a>
#### 附加 / 移除

Eloquent 还提供了使多对多关联操作更加便捷的方法。例如，假设一个用户可以拥有多个角色，一个角色也可以属于多个用户。你可以使用 `attach` 方法，通过在关联的中间表中插入一条记录来将角色附加到用户：

```php
use App\Models\User;

$user = User::find(1);

$user->roles()->attach($roleId);
```

将关联附加到模型时，你还可以传入一个包含额外数据的数组，以便插入到中间表中：

```php
$user->roles()->attach($roleId, ['expires' => $expires]);
```

有时可能需要从用户中移除某个角色。要移除多对多关联记录，请使用 `detach` 方法。`detach` 方法会从中间表中删除对应的记录；不过，两个模型本身仍会保留在数据库中：

```php
// Detach a single role from the user...
$user->roles()->detach($roleId);

// Detach all roles from the user...
$user->roles()->detach();
```

为了方便起见，`attach` 和 `detach` 也接受 ID 数组作为输入：

```php
$user = User::find(1);

$user->roles()->detach([1, 2, 3]);

$user->roles()->attach([
    1 => ['expires' => $expires],
    2 => ['expires' => $expires],
]);
```

<a id="syncing-associations" name="syncing-associations"></a>
#### 同步关联

你还可以使用 `sync` 方法来构建多对多关联。`sync` 方法接受一个要写入中间表的 ID 数组。任何不在给定数组中的 ID 都会从中间表中移除。因此，此操作完成后，中间表中将只存在给定数组中的 ID：

```php
$user->roles()->sync([1, 2, 3]);
```

你也可以随 ID 一同传入额外的中间表字段值：

```php
$user->roles()->sync([1 => ['expires' => true], 2, 3]);
```

如果你想为每个同步的模型 ID 插入相同的中间表字段值，可以使用 `syncWithPivotValues` 方法：

```php
$user->roles()->syncWithPivotValues([1, 2, 3], ['active' => true]);
```

如果你不想移除给定数组中缺少的现有 ID，可以使用 `syncWithoutDetaching` 方法：

```php
$user->roles()->syncWithoutDetaching([1, 2, 3]);
```

<a id="toggling-associations" name="toggling-associations"></a>
#### 切换关联

多对多关联还提供了 `toggle` 方法，用于“切换”给定关联模型 ID 的附加状态。如果给定的 ID 当前已附加，它将被移除；同样地，如果它当前未附加，它将被附加：

```php
$user->roles()->toggle([1, 2, 3]);
```

你也可以随 ID 一同传入额外的中间表字段值：

```php
$user->roles()->toggle([
    1 => ['expires' => true],
    2 => ['expires' => true],
]);
```

<a id="transactional-pivot-operations" name="transactional-pivot-operations"></a>
#### 事务性中间表操作

上述讨论的每一个中间表操作都有对应的 `OrFail` 变体（`attachOrFail`、`detachOrFail`、`syncOrFail`、`syncWithoutDetachingOrFail` 和 `toggleOrFail`），它们会将操作包裹在数据库事务中，因此如果抛出异常，所有更改都会自动回滚：

```php
$user->roles()->attachOrFail([1, 2, 3]);

$user->roles()->syncOrFail([1, 2, 3]);
```

<a id="updating-a-record-on-the-intermediate-table" name="updating-a-record-on-the-intermediate-table"></a>
#### 更新中间表中的记录

如果你需要更新关联的中间表中已存在的行，可以使用 `updateExistingPivot` 方法。该方法接受中间记录的外键和要更新的属性数组：

```php
$user = User::find(1);

$user->roles()->updateExistingPivot($roleId, [
    'active' => false,
]);
```

<a id="touching-parent-timestamps" name="touching-parent-timestamps"></a>
## 更新父级时间戳

当一个模型定义了一个指向另一个模型的 `belongsTo` 或 `belongsToMany` 关联时（例如属于 `Post` 的 `Comment`），有时在更新子模型的同时更新父模型的时间戳会很有用。

例如，当 `Comment` 模型更新时，你可能希望自动“触发更新”（touch）所属 `Post` 的 `updated_at` 时间戳，使其设置为当前日期和时间。为此，你可以在子模型上使用 `Touches` 属性，其中包含在子模型更新时应当同步更新其 `updated_at` 时间戳的关联名称：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Touches;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

#[Touches(['post'])]
class Comment extends Model
{
    /**
     * Get the post that the comment belongs to.
     */
    public function post(): BelongsTo
    {
        return $this->belongsTo(Post::class);
    }
}
```

> [!WARNING]
> 只有当子模型使用 Eloquent 的 `save` 方法更新时，父模型的时间戳才会被更新。
