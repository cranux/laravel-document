# Eloquent：集合

- [简介](#introduction)
- [可用方法](#available-methods)
- [自定义集合](#custom-collections)

<a id="introduction" name="introduction"></a>
## 简介

所有返回多条模型结果的 Eloquent 方法都会返回 `Illuminate\Database\Eloquent\Collection` 类的实例，包括通过 `get` 方法检索或通过关联访问的结果。Eloquent 集合对象继承了 Laravel 的[基础集合](/php/docs/13.x/collections)，因此它天然继承了数十种用于流畅操作底层 Eloquent 模型数组的方法。请务必查阅 Laravel 集合文档，以全面了解这些实用的方法！

所有集合也都可以作为迭代器使用，允许你像遍历普通 PHP 数组一样遍历它们：

```php
use App\Models\User;

$users = User::where('active', 1)->get();

foreach ($users as $user) {
    echo $user->name;
}
```

然而，如前所述，集合比数组强大得多，它提供了各种可通过直观接口进行链式调用的 map / reduce 操作。例如，我们可以移除所有非活跃状态的模型，然后收集其余每个用户的名字：

```php
$names = User::all()->reject(function (User $user) {
    return $user->active === false;
})->map(function (User $user) {
    return $user->name;
});
```

<a id="eloquent-collection-conversion" name="eloquent-collection-conversion"></a>
#### Eloquent 集合转换

虽然大多数 Eloquent 集合方法都会返回一个新的 Eloquent 集合实例，但 `collapse`、`flatten`、`flip`、`keys`、`pluck` 和 `zip` 方法返回的是[基础集合](/php/docs/13.x/collections)实例。同样地，如果 `map` 操作返回的集合中不包含任何 Eloquent 模型，它也会被转换为基础集合实例。

<a id="available-methods" name="available-methods"></a>
## 可用方法

所有 Eloquent 集合都继承了基础的 [Laravel 集合](/php/docs/13.x/collections#available-methods)对象；因此，它们继承了基础集合类提供的所有强大方法。

此外，`Illuminate\Database\Eloquent\Collection` 类还提供了一组超集方法，用于协助管理你的模型集合。大多数方法返回 `Illuminate\Database\Eloquent\Collection` 实例；不过，像 `pluck` 这样的部分方法返回的是 `Illuminate\Support\Collection` 实例。

<div class="collection-method-list" markdown="1">

[append](#method-append)
[contains](#method-contains)
[diff](#method-diff)
[except](#method-except)
[find](#method-find)
[findOrFail](#method-find-or-fail)
[fresh](#method-fresh)
[intersect](#method-intersect)
[load](#method-load)
[loadMissing](#method-loadMissing)
[modelKeys](#method-modelKeys)
[makeVisible](#method-makeVisible)
[makeHidden](#method-makeHidden)
[mergeVisible](#method-mergeVisible)
[mergeHidden](#method-mergeHidden)
[only](#method-only)
[partition](#method-partition)
[setAppends](#method-setAppends)
[setVisible](#method-setVisible)
[setHidden](#method-setHidden)
[toQuery](#method-toquery)
[unique](#method-unique)
[withoutAppends](#method-withoutAppends)

</div>

<a id="method-append" name="method-append"></a>
#### `append($attributes)`

`append` 方法可用于指定集合中每个模型都应[追加](/php/docs/13.x/eloquent-serialization#appending-values-to-json)的属性。该方法接受属性数组或单个属性：

```php
$users->append('team');

$users->append(['team', 'is_admin']);
```

<a id="method-contains" name="method-contains"></a>
#### `contains($key, $operator = null, $value = null)`

`contains` 方法可用于判断集合中是否包含给定的模型实例。该方法接受主键或模型实例：

```php
$users->contains(1);

$users->contains(User::find(1));
```

<a id="method-diff" name="method-diff"></a>
#### `diff($items)`

`diff` 方法返回不在给定集合中的所有模型：

```php
use App\Models\User;

$users = $users->diff(User::whereIn('id', [1, 2, 3])->get());
```

<a id="method-except" name="method-except"></a>
#### `except($keys)`

`except` 方法返回不具有给定主键的所有模型：

```php
$users = $users->except([1, 2, 3]);
```

<a id="method-find" name="method-find"></a>
#### `find($key)`

`find` 方法返回主键与给定键匹配的模型。如果 `$key` 是一个模型实例，`find` 会尝试返回与该主键匹配的模型。如果 `$key` 是一个键数组，`find` 会返回主键位于给定数组中的所有模型：

```php
$users = User::all();

$user = $users->find(1);
```

<a id="method-find-or-fail" name="method-find-or-fail"></a>
#### `findOrFail($key)`

`findOrFail` 方法返回主键与给定键匹配的模型，如果在集合中找不到匹配的模型，则抛出 `Illuminate\Database\Eloquent\ModelNotFoundException` 异常：

```php
$users = User::all();

$user = $users->findOrFail(1);
```

<a id="method-fresh" name="method-fresh"></a>
#### `fresh($with = [])`

`fresh` 方法从数据库中为集合中的每个模型检索一个全新实例。此外，任何指定的关联都会被预加载：

```php
$users = $users->fresh();

$users = $users->fresh('comments');
```

<a id="method-intersect" name="method-intersect"></a>
#### `intersect($items)`

`intersect` 方法返回同时存在于给定集合中的所有模型：

```php
use App\Models\User;

$users = $users->intersect(User::whereIn('id', [1, 2, 3])->get());
```

<a id="method-load" name="method-load"></a>
#### `load($relations)`

`load` 方法为集合中的所有模型预加载给定的关联：

```php
$users->load(['comments', 'posts']);

$users->load('comments.author');

$users->load(['comments', 'posts' => fn ($query) => $query->where('active', 1)]);
```

<a id="method-loadMissing" name="method-loadMissing"></a>
#### `loadMissing($relations)`

如果集合中模型的给定关联尚未加载，`loadMissing` 方法会为集合中的所有模型预加载这些关联：

```php
$users->loadMissing(['comments', 'posts']);

$users->loadMissing('comments.author');

$users->loadMissing(['comments', 'posts' => fn ($query) => $query->where('active', 1)]);
```

<a id="method-modelKeys" name="method-modelKeys"></a>
#### `modelKeys()`

`modelKeys` 方法返回集合中所有模型的主键：

```php
$users->modelKeys();

// [1, 2, 3, 4, 5]
```

<a id="method-makeVisible" name="method-makeVisible"></a>
#### `makeVisible($attributes)`

`makeVisible` 方法会[显示集合中每个模型上通常处于“隐藏”状态的属性](/php/docs/13.x/eloquent-serialization#hiding-attributes-from-json)：

```php
$users = $users->makeVisible(['address', 'phone_number']);
```

<a id="method-makeHidden" name="method-makeHidden"></a>
#### `makeHidden($attributes)`

`makeHidden` 方法会[隐藏集合中每个模型上通常处于“可见”状态的属性](/php/docs/13.x/eloquent-serialization#hiding-attributes-from-json)：

```php
$users = $users->makeHidden(['address', 'phone_number']);
```

<a id="method-mergeVisible" name="method-mergeVisible"></a>
#### `mergeVisible($attributes)`

`mergeVisible` 方法在保留现有可见属性的同时，[使额外属性变为可见](/php/docs/13.x/eloquent-serialization#hiding-attributes-from-json)：

```php
$users = $users->mergeVisible(['middle_name']);
```

<a id="method-mergeHidden" name="method-mergeHidden"></a>
#### `mergeHidden($attributes)`

`mergeHidden` 方法在保留现有隐藏属性的同时，[隐藏额外属性](/php/docs/13.x/eloquent-serialization#hiding-attributes-from-json)：

```php
$users = $users->mergeHidden(['last_login_at']);
```

<a id="method-only" name="method-only"></a>
#### `only($keys)`

`only` 方法返回具有给定主键的所有模型：

```php
$users = $users->only([1, 2, 3]);
```

<a id="method-partition" name="method-partition"></a>
#### `partition`

`partition` 方法返回一个包含多个 `Illuminate\Database\Eloquent\Collection` 集合实例的 `Illuminate\Support\Collection` 实例：

```php
$partition = $users->partition(fn ($user) => $user->age > 18);

dump($partition::class);    // Illuminate\Support\Collection
dump($partition[0]::class); // Illuminate\Database\Eloquent\Collection
dump($partition[1]::class); // Illuminate\Database\Eloquent\Collection
```

<a id="method-setAppends" name="method-setAppends"></a>
#### `setAppends($attributes)`

`setAppends` 方法临时覆盖集合中每个模型上的所有[追加属性](/php/docs/13.x/eloquent-serialization#appending-values-to-json)：

```php
$users = $users->setAppends(['is_admin']);
```

<a id="method-setVisible" name="method-setVisible"></a>
#### `setVisible($attributes)`

`setVisible` 方法[临时覆盖](/php/docs/13.x/eloquent-serialization#temporarily-modifying-attribute-visibility)集合中每个模型上的所有可见属性：

```php
$users = $users->setVisible(['id', 'name']);
```

<a id="method-setHidden" name="method-setHidden"></a>
#### `setHidden($attributes)`

`setHidden` 方法[临时覆盖](/php/docs/13.x/eloquent-serialization#temporarily-modifying-attribute-visibility)集合中每个模型上的所有隐藏属性：

```php
$users = $users->setHidden(['email', 'password', 'remember_token']);
```

<a id="method-toquery" name="method-toquery"></a>
#### `toQuery()`

`toQuery` 方法返回一个 Eloquent 查询构造器实例，其中包含针对集合模型主键的 `whereIn` 约束：

```php
use App\Models\User;

$users = User::where('status', 'VIP')->get();

$users->toQuery()->update([
    'status' => 'Administrator',
]);
```

<a id="method-unique" name="method-unique"></a>
#### `unique($key = null, $strict = false)`

`unique` 方法返回集合中所有唯一的模型。任何与集合中其他模型具有相同主键的模型都会被移除：

```php
$users = $users->unique();
```

<a id="method-withoutAppends" name="method-withoutAppends"></a>
#### `withoutAppends()`

`withoutAppends` 方法临时移除集合中每个模型上的所有[追加属性](/php/docs/13.x/eloquent-serialization#appending-values-to-json)：

```php
$users = $users->withoutAppends();
```

<a id="custom-collections" name="custom-collections"></a>
## 自定义集合

如果你希望在与特定模型交互时使用自定义的 `Collection` 对象，可以在模型上添加 `CollectedBy` 属性：

```php
<?php

namespace App\Models;

use App\Support\UserCollection;
use Illuminate\Database\Eloquent\Attributes\CollectedBy;
use Illuminate\Database\Eloquent\Model;

#[CollectedBy(UserCollection::class)]
class User extends Model
{
    // ...
}
```

或者，你可以在模型上定义一个 `newCollection` 方法：

```php
<?php

namespace App\Models;

use App\Support\UserCollection;
use Illuminate\Database\Eloquent\Collection;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Create a new Eloquent Collection instance.
     *
     * @param  array<int, \Illuminate\Database\Eloquent\Model>  $models
     * @return \Illuminate\Database\Eloquent\Collection<int, \Illuminate\Database\Eloquent\Model>
     */
    public function newCollection(array $models = []): Collection
    {
        $collection = new UserCollection($models);

        if (Model::isAutomaticallyEagerLoadingRelationships()) {
            $collection->withRelationshipAutoloading();
        }

        return $collection;
    }
}
```

一旦你在模型上定义了 `newCollection` 方法或添加了 `CollectedBy` 属性，每当 Eloquent 通常返回 `Illuminate\Database\Eloquent\Collection` 实例时，你都会收到自定义集合的实例。

如果你想为应用中的每个模型都使用自定义集合，则应在应用中所有模型都继承的基础模型类上定义 `newCollection` 方法。
