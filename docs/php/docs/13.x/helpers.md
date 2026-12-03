# 辅助函数

- [简介](#introduction)
- [可用方法](#available-methods)
- [其他工具](#other-utilities)
    - [基准测试](#benchmarking)
    - [日期与时间](#dates)
    - [延迟函数](#deferred-functions)
    - [概率抽奖（Lottery）](#lottery)
    - [管道（Pipeline）](#pipeline)
    - [休眠（Sleep）](#sleep)
    - [时间盒（Timebox）](#timebox)
    - [URI](#uri)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 包含各种全局 PHP “辅助”函数。其中许多函数供框架自身使用；不过，如果你觉得方便，也可以在自己的应用中自由使用它们。

<a id="available-methods" name="available-methods"></a>
## 可用方法

<a id="arrays-and-objects-method-list" name="arrays-and-objects-method-list"></a>
### 数组与对象

<div class="collection-method-list" markdown="1">

[Arr::accessible](#method-array-accessible)
[Arr::add](#method-array-add)
[Arr::array](#method-array-array)
[Arr::boolean](#method-array-boolean)
[Arr::collapse](#method-array-collapse)
[Arr::crossJoin](#method-array-crossjoin)
[Arr::divide](#method-array-divide)
[Arr::dot](#method-array-dot)
[Arr::every](#method-array-every)
[Arr::except](#method-array-except)
[Arr::exceptValues](#method-array-except-values)
[Arr::exists](#method-array-exists)
[Arr::first](#method-array-first)
[Arr::flatten](#method-array-flatten)
[Arr::float](#method-array-float)
[Arr::forget](#method-array-forget)
[Arr::from](#method-array-from)
[Arr::get](#method-array-get)
[Arr::has](#method-array-has)
[Arr::hasAll](#method-array-hasall)
[Arr::hasAny](#method-array-hasany)
[Arr::integer](#method-array-integer)
[Arr::isAssoc](#method-array-isassoc)
[Arr::isList](#method-array-islist)
[Arr::join](#method-array-join)
[Arr::keyBy](#method-array-keyby)
[Arr::last](#method-array-last)
[Arr::map](#method-array-map)
[Arr::mapSpread](#method-array-map-spread)
[Arr::mapWithKeys](#method-array-map-with-keys)
[Arr::only](#method-array-only)
[Arr::onlyValues](#method-array-only-values)
[Arr::partition](#method-array-partition)
[Arr::pluck](#method-array-pluck)
[Arr::prepend](#method-array-prepend)
[Arr::prependKeysWith](#method-array-prependkeyswith)
[Arr::pull](#method-array-pull)
[Arr::push](#method-array-push)
[Arr::query](#method-array-query)
[Arr::random](#method-array-random)
[Arr::reject](#method-array-reject)
[Arr::select](#method-array-select)
[Arr::set](#method-array-set)
[Arr::shuffle](#method-array-shuffle)
[Arr::sole](#method-array-sole)
[Arr::some](#method-array-some)
[Arr::sort](#method-array-sort)
[Arr::sortDesc](#method-array-sort-desc)
[Arr::sortRecursive](#method-array-sort-recursive)
[Arr::string](#method-array-string)
[Arr::take](#method-array-take)
[Arr::toCssClasses](#method-array-to-css-classes)
[Arr::toCssStyles](#method-array-to-css-styles)
[Arr::undot](#method-array-undot)
[Arr::where](#method-array-where)
[Arr::whereNotNull](#method-array-where-not-null)
[Arr::wrap](#method-array-wrap)
[data_fill](#method-data-fill)
[data_get](#method-data-get)
[data_set](#method-data-set)
[data_forget](#method-data-forget)
[head](#method-head)
[last](#method-last)
</div>

<a id="numbers-method-list" name="numbers-method-list"></a>
### 数字

<div class="collection-method-list" markdown="1">

[Number::abbreviate](#method-number-abbreviate)
[Number::clamp](#method-number-clamp)
[Number::currency](#method-number-currency)
[Number::defaultCurrency](#method-default-currency)
[Number::defaultLocale](#method-default-locale)
[Number::fileSize](#method-number-file-size)
[Number::forHumans](#method-number-for-humans)
[Number::format](#method-number-format)
[Number::ordinal](#method-number-ordinal)
[Number::pairs](#method-number-pairs)
[Number::parse](#method-number-parse)
[Number::parseInt](#method-number-parse-int)
[Number::parseFloat](#method-number-parse-float)
[Number::percentage](#method-number-percentage)
[Number::spell](#method-number-spell)
[Number::spellOrdinal](#method-number-spell-ordinal)
[Number::trim](#method-number-trim)
[Number::useLocale](#method-number-use-locale)
[Number::withLocale](#method-number-with-locale)
[Number::useCurrency](#method-number-use-currency)
[Number::withCurrency](#method-number-with-currency)

</div>

<a id="paths-method-list" name="paths-method-list"></a>
### 路径

<div class="collection-method-list" markdown="1">

[app_path](#method-app-path)
[base_path](#method-base-path)
[config_path](#method-config-path)
[database_path](#method-database-path)
[lang_path](#method-lang-path)
[public_path](#method-public-path)
[resource_path](#method-resource-path)
[storage_path](#method-storage-path)

</div>

<a id="urls-method-list" name="urls-method-list"></a>
### URL

<div class="collection-method-list" markdown="1">

[action](#method-action)
[asset](#method-asset)
[route](#method-route)
[secure_asset](#method-secure-asset)
[secure_url](#method-secure-url)
[to_action](#method-to-action)
[to_route](#method-to-route)
[uri](#method-uri)
[url](#method-url)

</div>

<a id="miscellaneous-method-list" name="miscellaneous-method-list"></a>
### 杂项

<div class="collection-method-list" markdown="1">

[abort](#method-abort)
[abort_if](#method-abort-if)
[abort_unless](#method-abort-unless)
[app](#method-app)
[auth](#method-auth)
[back](#method-back)
[bcrypt](#method-bcrypt)
[blank](#method-blank)
[broadcast](#method-broadcast)
[broadcast_if](#method-broadcast-if)
[broadcast_unless](#method-broadcast-unless)
[cache](#method-cache)
[class_uses_recursive](#method-class-uses-recursive)
[collect](#method-collect)
[config](#method-config)
[context](#method-context)
[cookie](#method-cookie)
[csrf_field](#method-csrf-field)
[csrf_token](#method-csrf-token)
[decrypt](#method-decrypt)
[dd](#method-dd)
[dispatch](#method-dispatch)
[dispatch_sync](#method-dispatch-sync)
[dump](#method-dump)
[encrypt](#method-encrypt)
[env](#method-env)
[event](#method-event)
[fake](#method-fake)
[filled](#method-filled)
[info](#method-info)
[literal](#method-literal)
[logger](#method-logger)
[method_field](#method-method-field)
[now](#method-now)
[old](#method-old)
[once](#method-once)
[optional](#method-optional)
[policy](#method-policy)
[redirect](#method-redirect)
[report](#method-report)
[report_if](#method-report-if)
[report_unless](#method-report-unless)
[request](#method-request)
[rescue](#method-rescue)
[resolve](#method-resolve)
[response](#method-response)
[retry](#method-retry)
[session](#method-session)
[tap](#method-tap)
[throw_if](#method-throw-if)
[throw_unless](#method-throw-unless)
[today](#method-today)
[trait_uses_recursive](#method-trait-uses-recursive)
[transform](#method-transform)
[validator](#method-validator)
[value](#method-value)
[view](#method-view)
[with](#method-with)
[when](#method-when)

</div>

<a id="arrays" name="arrays"></a>
## 数组与对象

<a id="method-array-accessible" name="method-array-accessible"></a>
#### `Arr::accessible()`

`Arr::accessible` 方法用于判断给定值是否可作为数组访问：

```php
use Illuminate\Support\Arr;
use Illuminate\Support\Collection;

$isAccessible = Arr::accessible(['a' => 1, 'b' => 2]);

// true

$isAccessible = Arr::accessible(new Collection);

// true

$isAccessible = Arr::accessible('abc');

// false

$isAccessible = Arr::accessible(new stdClass);

// false
```

<a id="method-array-add" name="method-array-add"></a>
#### `Arr::add()`

如果给定的键在数组中不存在或被设为 `null`，`Arr::add` 方法会将给定的键 / 值对添加到数组中：

```php
use Illuminate\Support\Arr;

$array = Arr::add(['name' => 'Desk'], 'price', 100);

// ['name' => 'Desk', 'price' => 100]

$array = Arr::add(['name' => 'Desk', 'price' => null], 'price', 100);

// ['name' => 'Desk', 'price' => 100]
```

<a id="method-array-array" name="method-array-array"></a>
#### `Arr::array()`

`Arr::array` 方法使用“点”表示法从深度嵌套的数组中检索值（与 [Arr::get()](#method-array-get) 相同），但如果请求的值不是 `array`，则会抛出 `InvalidArgumentException`：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Joe', 'languages' => ['PHP', 'Ruby']];

$value = Arr::array($array, 'languages');

// ['PHP', 'Ruby']

$value = Arr::array($array, 'name');

// throws InvalidArgumentException
```

<a id="method-array-boolean" name="method-array-boolean"></a>
#### `Arr::boolean()`

`Arr::boolean` 方法使用“点”表示法从深度嵌套的数组中检索值（与 [Arr::get()](#method-array-get) 相同），但如果请求的值不是 `boolean`，则会抛出 `InvalidArgumentException`：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Joe', 'available' => true];

$value = Arr::boolean($array, 'available');

// true

$value = Arr::boolean($array, 'name');

// throws InvalidArgumentException
```


<a id="method-array-collapse" name="method-array-collapse"></a>
#### `Arr::collapse()`

`Arr::collapse` 方法将包含多个数组或集合的数组折叠为单个数组：

```php
use Illuminate\Support\Arr;

$array = Arr::collapse([[1, 2, 3], [4, 5, 6], [7, 8, 9]]);

// [1, 2, 3, 4, 5, 6, 7, 8, 9]
```

<a id="method-array-crossjoin" name="method-array-crossjoin"></a>
#### `Arr::crossJoin()`

`Arr::crossJoin` 方法对给定的数组进行交叉连接，返回包含所有可能排列组合的笛卡尔积：

```php
use Illuminate\Support\Arr;

$matrix = Arr::crossJoin([1, 2], ['a', 'b']);

/*
    [
        [1, 'a'],
        [1, 'b'],
        [2, 'a'],
        [2, 'b'],
    ]
*/

$matrix = Arr::crossJoin([1, 2], ['a', 'b'], ['I', 'II']);

/*
    [
        [1, 'a', 'I'],
        [1, 'a', 'II'],
        [1, 'b', 'I'],
        [1, 'b', 'II'],
        [2, 'a', 'I'],
        [2, 'a', 'II'],
        [2, 'b', 'I'],
        [2, 'b', 'II'],
    ]
*/
```

<a id="method-array-divide" name="method-array-divide"></a>
#### `Arr::divide()`

`Arr::divide` 方法返回两个数组：一个包含给定数组的键，另一个包含给定数组的值：

```php
use Illuminate\Support\Arr;

[$keys, $values] = Arr::divide(['name' => 'Desk']);

// $keys: ['name']

// $values: ['Desk']
```

<a id="method-array-dot" name="method-array-dot"></a>
#### `Arr::dot()`

`Arr::dot` 方法将多维数组扁平化为一维数组，并使用“点”表示法来指示深度：

```php
use Illuminate\Support\Arr;

$array = ['products' => ['desk' => ['price' => 100]]];

$flattened = Arr::dot($array);

// ['products.desk.price' => 100]
```

<a id="method-array-every" name="method-array-every"></a>
#### `Arr::every()`

`Arr::every` 方法用于确保数组中的所有值都通过给定的真值测试：

```php
use Illuminate\Support\Arr;

$array = [1, 2, 3];

Arr::every($array, fn ($i) => $i > 0);

// true

Arr::every($array, fn ($i) => $i > 2);

// false
```

<a id="method-array-except" name="method-array-except"></a>
#### `Arr::except()`

`Arr::except` 方法从数组中移除给定的键 / 值对：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Desk', 'price' => 100];

$filtered = Arr::except($array, ['price']);

// ['name' => 'Desk']
```

<a id="method-array-except-values" name="method-array-except-values"></a>
#### `Arr::exceptValues()`

`Arr::exceptValues` 方法从数组中移除指定的值：

```php
use Illuminate\Support\Arr;

$array = ['foo', 'bar', 'baz', 'qux'];

$filtered = Arr::exceptValues($array, ['foo', 'baz']);

// ['bar', 'qux']
```

你还可以向 `strict` 参数传入 `true`，以便在过滤时使用严格类型比较：

```php
use Illuminate\Support\Arr;

$array = [1, '1', 2, '2'];

$filtered = Arr::exceptValues($array, [1, 2], strict: true);

// ['1', '2']
```

<a id="method-array-exists" name="method-array-exists"></a>
#### `Arr::exists()`

`Arr::exists` 方法检查给定的键是否存在于所提供的数组中：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'John Doe', 'age' => 17];

$exists = Arr::exists($array, 'name');

// true

$exists = Arr::exists($array, 'salary');

// false
```

<a id="method-array-first" name="method-array-first"></a>
#### `Arr::first()`

`Arr::first` 方法返回数组中第一个通过给定真值测试的元素：

```php
use Illuminate\Support\Arr;

$array = [100, 200, 300];

$first = Arr::first($array, function (int $value, int $key) {
    return $value >= 150;
});

// 200
```

还可以将默认值作为第三个参数传递给该方法。如果没有值通过真值测试，将返回该默认值：

```php
use Illuminate\Support\Arr;

$first = Arr::first($array, $callback, $default);
```

<a id="method-array-flatten" name="method-array-flatten"></a>
#### `Arr::flatten()`

`Arr::flatten` 方法将多维数组扁平化为一维数组：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Joe', 'languages' => ['PHP', 'Ruby']];

$flattened = Arr::flatten($array);

// ['Joe', 'PHP', 'Ruby']
```

<a id="method-array-float" name="method-array-float"></a>
#### `Arr::float()`

`Arr::float` 方法使用“点”表示法从深度嵌套的数组中检索值（与 [Arr::get()](#method-array-get) 相同），但如果请求的值不是 `float`，则会抛出 `InvalidArgumentException`：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Joe', 'balance' => 123.45];

$value = Arr::float($array, 'balance');

// 123.45

$value = Arr::float($array, 'name');

// throws InvalidArgumentException
```

<a id="method-array-forget" name="method-array-forget"></a>
#### `Arr::forget()`

`Arr::forget` 方法使用“点”表示法从深度嵌套的数组中移除给定的键 / 值对：

```php
use Illuminate\Support\Arr;

$array = ['products' => ['desk' => ['price' => 100]]];

Arr::forget($array, 'products.desk');

// ['products' => []]
```
<a id="method-array-from" name="method-array-from"></a>
#### `Arr::from()`

`Arr::from` 方法可将多种输入类型转换为普通的 PHP 数组。它支持一系列输入类型，包括数组、对象以及多个常用的 Laravel 接口，例如 `Arrayable`、`Enumerable`、`Jsonable` 和 `JsonSerializable`。此外，它还能处理 `Traversable` 和 `WeakMap` 实例：

```php
use Illuminate\Support\Arr;

Arr::from((object) ['foo' => 'bar']); // ['foo' => 'bar']

class TestJsonableObject implements Jsonable
{
    public function toJson($options = 0)
    {
        return json_encode(['foo' => 'bar']);
    }
}

Arr::from(new TestJsonableObject); // ['foo' => 'bar']
```

<a id="method-array-get" name="method-array-get"></a>
#### `Arr::get()`

`Arr::get` 方法使用“点”表示法从深层嵌套的数组中检索值：

```php
use Illuminate\Support\Arr;

$array = ['products' => ['desk' => ['price' => 100]]];

$price = Arr::get($array, 'products.desk.price');

// 100
```

`Arr::get` 方法还接受一个默认值，如果数组中不存在指定的键，则会返回该默认值：

```php
use Illuminate\Support\Arr;

$discount = Arr::get($array, 'products.desk.discount', 0);

// 0
```

<a id="method-array-has" name="method-array-has"></a>
#### `Arr::has()`

`Arr::has` 方法使用“点”表示法检查给定的单个或多个项目是否存在于数组中：

```php
use Illuminate\Support\Arr;

$array = ['product' => ['name' => 'Desk', 'price' => 100]];

$contains = Arr::has($array, 'product.name');

// true

$contains = Arr::has($array, ['product.price', 'product.discount']);

// false
```

<a id="method-array-hasall" name="method-array-hasall"></a>
#### `Arr::hasAll()`

`Arr::hasAll` 方法使用“点”表示法判断指定的所有键是否都存在于给定数组中：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Taylor', 'language' => 'PHP'];

Arr::hasAll($array, ['name']); // true
Arr::hasAll($array, ['name', 'language']); // true
Arr::hasAll($array, ['name', 'IDE']); // false
```

<a id="method-array-hasany" name="method-array-hasany"></a>
#### `Arr::hasAny()`

`Arr::hasAny` 方法使用“点”表示法检查给定集合中的任意一项是否存在于数组中：

```php
use Illuminate\Support\Arr;

$array = ['product' => ['name' => 'Desk', 'price' => 100]];

$contains = Arr::hasAny($array, 'product.name');

// true

$contains = Arr::hasAny($array, ['product.name', 'product.discount']);

// true

$contains = Arr::hasAny($array, ['category', 'product.discount']);

// false
```

<a id="method-array-integer" name="method-array-integer"></a>
#### `Arr::integer()`

`Arr::integer` 方法使用“点”表示法从深层嵌套的数组中检索值（就像 [Arr::get()](#method-array-get) 一样），但如果请求的值不是 `int` 类型，则会抛出 `InvalidArgumentException`：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Joe', 'age' => 42];

$value = Arr::integer($array, 'age');

// 42

$value = Arr::integer($array, 'name');

// throws InvalidArgumentException
```

<a id="method-array-isassoc" name="method-array-isassoc"></a>
#### `Arr::isAssoc()`

如果给定的数组是关联数组，`Arr::isAssoc` 方法会返回 `true`。如果一个数组不具有从 0 开始的连续数字键，则该数组被视为“关联数组”：

```php
use Illuminate\Support\Arr;

$isAssoc = Arr::isAssoc(['product' => ['name' => 'Desk', 'price' => 100]]);

// true

$isAssoc = Arr::isAssoc([1, 2, 3]);

// false
```

<a id="method-array-islist" name="method-array-islist"></a>
#### `Arr::isList()`

如果给定数组的键是从 0 开始的连续整数，`Arr::isList` 方法会返回 `true`：

```php
use Illuminate\Support\Arr;

$isList = Arr::isList(['foo', 'bar', 'baz']);

// true

$isList = Arr::isList(['product' => ['name' => 'Desk', 'price' => 100]]);

// false
```

<a id="method-array-join" name="method-array-join"></a>
#### `Arr::join()`

`Arr::join` 方法使用字符串连接数组元素。通过该方法的第三个参数，你还可以指定数组最后一个元素的连接字符串：

```php
use Illuminate\Support\Arr;

$array = ['Tailwind', 'Alpine', 'Laravel', 'Livewire'];

$joined = Arr::join($array, ', ');

// Tailwind, Alpine, Laravel, Livewire

$joined = Arr::join($array, ', ', ', and ');

// Tailwind, Alpine, Laravel, and Livewire
```

<a id="method-array-keyby" name="method-array-keyby"></a>
#### `Arr::keyBy()`

`Arr::keyBy` 方法按给定的键为数组建立键名索引。如果多个项目具有相同的键，则只有最后一个会出现在新数组中：

```php
use Illuminate\Support\Arr;

$array = [
    ['product_id' => 'prod-100', 'name' => 'Desk'],
    ['product_id' => 'prod-200', 'name' => 'Chair'],
];

$keyed = Arr::keyBy($array, 'product_id');

/*
    [
        'prod-100' => ['product_id' => 'prod-100', 'name' => 'Desk'],
        'prod-200' => ['product_id' => 'prod-200', 'name' => 'Chair'],
    ]
*/
```

<a id="method-array-last" name="method-array-last"></a>
#### `Arr::last()`

`Arr::last` 方法返回数组中通过给定真值测试的最后一个元素：

```php
use Illuminate\Support\Arr;

$array = [100, 200, 300, 110];

$last = Arr::last($array, function (int $value, int $key) {
    return $value >= 150;
});

// 300
```

可以向该方法传入第三个参数作为默认值。如果没有任何值通过真值测试，则会返回该值：

```php
use Illuminate\Support\Arr;

$last = Arr::last($array, $callback, $default);
```

<a id="method-array-map" name="method-array-map"></a>
#### `Arr::map()`

`Arr::map` 方法遍历数组，并将每个值和键传递给给定的回调函数。数组的值将被回调函数返回的值替换：

```php
use Illuminate\Support\Arr;

$array = ['first' => 'james', 'last' => 'kirk'];

$mapped = Arr::map($array, function (string $value, string $key) {
    return ucfirst($value);
});

// ['first' => 'James', 'last' => 'Kirk']
```

<a id="method-array-map-spread" name="method-array-map-spread"></a>
#### `Arr::mapSpread()`

`Arr::mapSpread` 方法遍历数组，将每个嵌套项的值传入给定的闭包中。闭包可以自由修改该项并将其返回，从而构成一个包含已修改项的新数组：

```php
use Illuminate\Support\Arr;

$array = [
    [0, 1],
    [2, 3],
    [4, 5],
    [6, 7],
    [8, 9],
];

$mapped = Arr::mapSpread($array, function (int $even, int $odd) {
    return $even + $odd;
});

/*
    [1, 5, 9, 13, 17]
*/
```

<a id="method-array-map-with-keys" name="method-array-map-with-keys"></a>
#### `Arr::mapWithKeys()`

`Arr::mapWithKeys` 方法遍历数组并将每个值传递给给定的回调函数。回调函数应返回一个包含单个键值对的关联数组：

```php
use Illuminate\Support\Arr;

$array = [
    [
        'name' => 'John',
        'department' => 'Sales',
        'email' => 'john@example.com',
    ],
    [
        'name' => 'Jane',
        'department' => 'Marketing',
        'email' => 'jane@example.com',
    ]
];

$mapped = Arr::mapWithKeys($array, function (array $item, int $key) {
    return [$item['email'] => $item['name']];
});

/*
    [
        'john@example.com' => 'John',
        'jane@example.com' => 'Jane',
    ]
*/
```

<a id="method-array-only" name="method-array-only"></a>
#### `Arr::only()`

`Arr::only` 方法仅从给定数组中返回指定的键值对：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Desk', 'price' => 100, 'orders' => 10];

$slice = Arr::only($array, ['name', 'price']);

// ['name' => 'Desk', 'price' => 100]
```

<a id="method-array-only-values" name="method-array-only-values"></a>
#### `Arr::onlyValues()`

`Arr::onlyValues` 方法仅从数组中返回指定的值：

```php
use Illuminate\Support\Arr;

$array = ['foo', 'bar', 'baz', 'qux'];

$filtered = Arr::onlyValues($array, ['foo', 'baz']);

// ['foo', 'baz']
```

你还可以将 `true` 传递给 `strict` 参数，以便在过滤时使用严格类型比较：

```php
use Illuminate\Support\Arr;

$array = [1, '1', 2, '2'];

$filtered = Arr::onlyValues($array, [1, 2], strict: true);

// [1, 2]
```

<a id="method-array-partition" name="method-array-partition"></a>
#### `Arr::partition()`

`Arr::partition` 方法可以与 PHP 数组解构结合使用，将通过给定真值测试的元素与未通过的元素分离开来：

```php
<?php

use Illuminate\Support\Arr;

$numbers = [1, 2, 3, 4, 5, 6];

[$underThree, $equalOrAboveThree] = Arr::partition($numbers, function (int $i) {
    return $i < 3;
});

dump($underThree);

// [1, 2]

dump($equalOrAboveThree);

// [3, 4, 5, 6]
```

<a id="method-array-pluck" name="method-array-pluck"></a>
#### `Arr::pluck()`

`Arr::pluck` 方法从数组中检索给定键对应的所有值：

```php
use Illuminate\Support\Arr;

$array = [
    ['developer' => ['id' => 1, 'name' => 'Taylor']],
    ['developer' => ['id' => 2, 'name' => 'Abigail']],
];

$names = Arr::pluck($array, 'developer.name');

// ['Taylor', 'Abigail']
```

你还可以指定希望如何为结果列表设置键名：

```php
use Illuminate\Support\Arr;

$names = Arr::pluck($array, 'developer.name', 'developer.id');

// [1 => 'Taylor', 2 => 'Abigail']
```

<a id="method-array-prepend" name="method-array-prepend"></a>
#### `Arr::prepend()`

`Arr::prepend` 方法会将一个项目添加到数组的开头：

```php
use Illuminate\Support\Arr;

$array = ['one', 'two', 'three', 'four'];

$array = Arr::prepend($array, 'zero');

// ['zero', 'one', 'two', 'three', 'four']
```

如果需要，你可以指定该值应使用的键名：

```php
use Illuminate\Support\Arr;

$array = ['price' => 100];

$array = Arr::prepend($array, 'Desk', 'name');

// ['name' => 'Desk', 'price' => 100]
```

<a id="method-array-prependkeyswith" name="method-array-prependkeyswith"></a>
#### `Arr::prependKeysWith()`

`Arr::prependKeysWith` 方法会为关联数组的所有键名添加给定的前缀：

```php
use Illuminate\Support\Arr;

$array = [
    'name' => 'Desk',
    'price' => 100,
];

$keyed = Arr::prependKeysWith($array, 'product.');

/*
    [
        'product.name' => 'Desk',
        'product.price' => 100,
    ]
*/
```

<a id="method-array-pull" name="method-array-pull"></a>
#### `Arr::pull()`

`Arr::pull` 方法从数组中返回并移除一个键值对：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Desk', 'price' => 100];

$name = Arr::pull($array, 'name');

// $name: Desk

// $array: ['price' => 100]
```

可以向该方法传入第三个参数作为默认值。如果键不存在，则会返回该值：

```php
use Illuminate\Support\Arr;

$value = Arr::pull($array, $key, $default);
```

<a id="method-array-push" name="method-array-push"></a>
#### `Arr::push()`

`Arr::push` 方法使用“点”表示法将项目推入数组。如果给定键的位置尚不存在数组，则会创建一个新数组：

```php
use Illuminate\Support\Arr;

$array = [];

Arr::push($array, 'office.furniture', 'Desk');

// $array: ['office' => ['furniture' => ['Desk']]]
```

<a id="method-array-query" name="method-array-query"></a>
#### `Arr::query()`

`Arr::query` 方法将数组转换为查询字符串：

```php
use Illuminate\Support\Arr;

$array = [
    'name' => 'Taylor',
    'order' => [
        'column' => 'created_at',
        'direction' => 'desc'
    ]
];

Arr::query($array);

// name=Taylor&order%5Bcolumn%5D=created_at&order%5Bdirection%5D=desc
```

<a id="method-array-random" name="method-array-random"></a>
#### `Arr::random()`

`Arr::random` 方法从数组中返回一个随机值：

```php
use Illuminate\Support\Arr;

$array = [1, 2, 3, 4, 5];

$random = Arr::random($array);

// 4 - (retrieved randomly)
```

你还可以传入可选的第二个参数来指定要返回的项目数量。请注意，即使只需要一个项目，只要提供了此参数，该方法就会返回一个数组：

```php
use Illuminate\Support\Arr;

$items = Arr::random($array, 2);

// [2, 5] - (retrieved randomly)
```

<a id="method-array-reject" name="method-array-reject"></a>
#### `Arr::reject()`

`Arr::reject` 方法使用给定的闭包从数组中移除项目：

```php
use Illuminate\Support\Arr;

$array = [100, '200', 300, '400', 500];

$filtered = Arr::reject($array, function (string|int $value, int $key) {
    return is_string($value);
});

// [0 => 100, 2 => 300, 4 => 500]
```

<a id="method-array-select" name="method-array-select"></a>
#### `Arr::select()`

`Arr::select` 方法从数组中选择一组值：

```php
use Illuminate\Support\Arr;

$array = [
    ['id' => 1, 'name' => 'Desk', 'price' => 200],
    ['id' => 2, 'name' => 'Table', 'price' => 150],
    ['id' => 3, 'name' => 'Chair', 'price' => 300],
];

Arr::select($array, ['name', 'price']);

// [['name' => 'Desk', 'price' => 200], ['name' => 'Table', 'price' => 150], ['name' => 'Chair', 'price' => 300]]
```

<a id="method-array-set" name="method-array-set"></a>
#### `Arr::set()`

`Arr::set` 方法使用“点”表示法在深层嵌套的数组中设置值：

```php
use Illuminate\Support\Arr;

$array = ['products' => ['desk' => ['price' => 100]]];

Arr::set($array, 'products.desk.price', 200);

// ['products' => ['desk' => ['price' => 200]]]
```

<a id="method-array-shuffle" name="method-array-shuffle"></a>
#### `Arr::shuffle()`

`Arr::shuffle` 方法随机打乱数组中的项目：

```php
use Illuminate\Support\Arr;

$array = Arr::shuffle([1, 2, 3, 4, 5]);

// [3, 2, 5, 1, 4] - (generated randomly)
```

<a id="method-array-sole" name="method-array-sole"></a>
#### `Arr::sole()`

`Arr::sole` 方法使用给定的闭包从数组中检索单个值。如果数组中有多个值匹配给定的真值测试，将抛出 `Illuminate\Support\MultipleItemsFoundException` 异常。如果没有任何值匹配该真值测试，将抛出 `Illuminate\Support\ItemNotFoundException` 异常：

```php
use Illuminate\Support\Arr;

$array = ['Desk', 'Table', 'Chair'];

$value = Arr::sole($array, fn (string $value) => $value === 'Desk');

// 'Desk'
```

<a id="method-array-some" name="method-array-some"></a>
#### `Arr::some()`

`Arr::some` 方法确保数组中至少有一个值通过给定的真值测试：

```php
use Illuminate\Support\Arr;

$array = [1, 2, 3];

Arr::some($array, fn ($i) => $i > 2);

// true
```

<a id="method-array-sort" name="method-array-sort"></a>
#### `Arr::sort()`

`Arr::sort` 方法按数组的值对数组进行排序：

```php
use Illuminate\Support\Arr;

$array = ['Desk', 'Table', 'Chair'];

$sorted = Arr::sort($array);

// ['Chair', 'Desk', 'Table']
```

你还可以根据给定闭包的返回结果对数组进行排序：

```php
use Illuminate\Support\Arr;

$array = [
    ['name' => 'Desk'],
    ['name' => 'Table'],
    ['name' => 'Chair'],
];

$sorted = array_values(Arr::sort($array, function (array $value) {
    return $value['name'];
}));

/*
    [
        ['name' => 'Chair'],
        ['name' => 'Desk'],
        ['name' => 'Table'],
    ]
*/
```

<a id="method-array-sort-desc" name="method-array-sort-desc"></a>
#### `Arr::sortDesc()`

`Arr::sortDesc` 方法按数组的值对数组进行降序排序：

```php
use Illuminate\Support\Arr;

$array = ['Desk', 'Table', 'Chair'];

$sorted = Arr::sortDesc($array);

// ['Table', 'Desk', 'Chair']
```

你还可以根据给定闭包的返回结果对数组进行排序：

```php
use Illuminate\Support\Arr;

$array = [
    ['name' => 'Desk'],
    ['name' => 'Table'],
    ['name' => 'Chair'],
];

$sorted = array_values(Arr::sortDesc($array, function (array $value) {
    return $value['name'];
}));

/*
    [
        ['name' => 'Table'],
        ['name' => 'Desk'],
        ['name' => 'Chair'],
    ]
*/
```

<a id="method-array-sort-recursive" name="method-array-sort-recursive"></a>
#### `Arr::sortRecursive()`

`Arr::sortRecursive` 方法会递归地对数组进行排序，其中数字索引的子数组使用 `sort` 函数排序，关联子数组使用 `ksort` 函数排序：

```php
use Illuminate\Support\Arr;

$array = [
    ['Roman', 'Taylor', 'Li'],
    ['PHP', 'Ruby', 'JavaScript'],
    ['one' => 1, 'two' => 2, 'three' => 3],
];

$sorted = Arr::sortRecursive($array);

/*
    [
        ['JavaScript', 'PHP', 'Ruby'],
        ['one' => 1, 'three' => 3, 'two' => 2],
        ['Li', 'Roman', 'Taylor'],
    ]
*/
```

如果希望按降序对结果进行排序，可以使用 `Arr::sortRecursiveDesc` 方法。

```php
$sorted = Arr::sortRecursiveDesc($array);
```

<a id="method-array-string" name="method-array-string"></a>
#### `Arr::string()`

`Arr::string` 方法使用“点”表示法从深层嵌套的数组中检索值（就像 [Arr::get()](#method-array-get) 一样），但如果请求的值不是 `string` 类型，则会抛出 `InvalidArgumentException`：

```php
use Illuminate\Support\Arr;

$array = ['name' => 'Joe', 'languages' => ['PHP', 'Ruby']];

$value = Arr::string($array, 'name');

// Joe

$value = Arr::string($array, 'languages');

// throws InvalidArgumentException
```

<a id="method-array-take" name="method-array-take"></a>
#### `Arr::take()`

`Arr::take` 方法返回一个包含指定数量项目的新数组：

```php
use Illuminate\Support\Arr;

$array = [0, 1, 2, 3, 4, 5];

$chunk = Arr::take($array, 3);

// [0, 1, 2]
```

你还可以传入一个负整数，从数组末尾获取指定数量的项目：

```php
$array = [0, 1, 2, 3, 4, 5];

$chunk = Arr::take($array, -2);

// [4, 5]
```

<a id="method-array-to-css-classes" name="method-array-to-css-classes"></a>
#### `Arr::toCssClasses()`

`Arr::toCssClasses` 方法按条件编译 CSS 类名字符串。该方法接受一个类名数组，其中数组键包含你希望添加的单个或多个类名，而值是一个布尔表达式。如果数组元素具有数字键，它将始终包含在渲染后的类名列表中：

```php
use Illuminate\Support\Arr;

$isActive = false;
$hasError = true;

$array = ['p-4', 'font-bold' => $isActive, 'bg-red' => $hasError];

$classes = Arr::toCssClasses($array);

/*
    'p-4 bg-red'
*/
```

<a id="method-array-to-css-styles" name="method-array-to-css-styles"></a>
#### `Arr::toCssStyles()`

`Arr::toCssStyles` 方法按条件编译 CSS 样式字符串。该方法接受一个 CSS 声明数组，其中数组键包含你希望添加的 CSS 声明，而值是一个布尔表达式。如果数组元素具有数字键，它将始终包含在编译后的 CSS 样式字符串中：

```php
use Illuminate\Support\Arr;

$hasColor = true;

$array = ['background-color: blue', 'color: blue' => $hasColor];

$classes = Arr::toCssStyles($array);

/*
    'background-color: blue; color: blue;'
*/
```

该方法为 Laravel 的相关功能提供了底层支持，允许[将类名与 Blade 组件的属性包合并](/php/docs/13.x/blade#conditionally-merge-classes)，同时也支持 `@class` [Blade 指令](/php/docs/13.x/blade#conditional-classes)。

<a id="method-array-undot" name="method-array-undot"></a>
#### `Arr::undot()`

`Arr::undot` 方法将使用“点”表示法的一维数组展开为多维数组：

```php
use Illuminate\Support\Arr;

$array = [
    'user.name' => 'Kevin Malone',
    'user.occupation' => 'Accountant',
];

$array = Arr::undot($array);

// ['user' => ['name' => 'Kevin Malone', 'occupation' => 'Accountant']]
```

<a id="method-array-where" name="method-array-where"></a>
#### `Arr::where()`

`Arr::where` 方法使用给定的闭包对数组进行过滤：

```php
use Illuminate\Support\Arr;

$array = [100, '200', 300, '400', 500];

$filtered = Arr::where($array, function (string|int $value, int $key) {
    return is_string($value);
});

// [1 => '200', 3 => '400']
```
<a id="method-array-where-not-null" name="method-array-where-not-null"></a>
#### `Arr::whereNotNull()`

`Arr::whereNotNull` 方法会从给定数组中移除所有 `null` 值：

```php
use Illuminate\Support\Arr;

$array = [0, null];

$filtered = Arr::whereNotNull($array);

// [0 => 0]
```

<a id="method-array-wrap" name="method-array-wrap"></a>
#### `Arr::wrap()`

`Arr::wrap` 方法会将给定值包装到数组中。如果给定值已经是一个数组，则会原样返回而不会修改：

```php
use Illuminate\Support\Arr;

$string = 'Laravel';

$array = Arr::wrap($string);

// ['Laravel']
```

如果给定值为 `null`，则会返回一个空数组：

```php
use Illuminate\Support\Arr;

$array = Arr::wrap(null);

// []
```

<a id="method-data-fill" name="method-data-fill"></a>
#### `data_fill()`

`data_fill` 函数使用“点”表示法在嵌套数组或对象中设置缺失的值：

```php
$data = ['products' => ['desk' => ['price' => 100]]];

data_fill($data, 'products.desk.price', 200);

// ['products' => ['desk' => ['price' => 100]]]

data_fill($data, 'products.desk.discount', 10);

// ['products' => ['desk' => ['price' => 100, 'discount' => 10]]]
```

此函数还接受星号作为通配符，并将相应地填充目标：

```php
$data = [
    'products' => [
        ['name' => 'Desk 1', 'price' => 100],
        ['name' => 'Desk 2'],
    ],
];

data_fill($data, 'products.*.price', 200);

/*
    [
        'products' => [
            ['name' => 'Desk 1', 'price' => 100],
            ['name' => 'Desk 2', 'price' => 200],
        ],
    ]
*/
```

<a id="method-data-get" name="method-data-get"></a>
#### `data_get()`

`data_get` 函数使用“点”表示法从嵌套数组或对象中检索值：

```php
$data = ['products' => ['desk' => ['price' => 100]]];

$price = data_get($data, 'products.desk.price');

// 100
```

`data_get` 函数还接受一个默认值，如果未找到指定的键，将返回该默认值：

```php
$discount = data_get($data, 'products.desk.discount', 0);

// 0
```

该函数还接受使用星号的通配符，它可以匹配数组或对象的任意键：

```php
$data = [
    'product-one' => ['name' => 'Desk 1', 'price' => 100],
    'product-two' => ['name' => 'Desk 2', 'price' => 150],
];

data_get($data, '*.name');

// ['Desk 1', 'Desk 2'];
```

`{first}` 和 `{last}` 占位符可用于检索数组中的第一个或最后一个元素：

```php
$flight = [
    'segments' => [
        ['from' => 'LHR', 'departure' => '9:00', 'to' => 'IST', 'arrival' => '15:00'],
        ['from' => 'IST', 'departure' => '16:00', 'to' => 'PKX', 'arrival' => '20:00'],
    ],
];

data_get($flight, 'segments.{first}.arrival');

// 15:00
```

<a id="method-data-set" name="method-data-set"></a>
#### `data_set()`

`data_set` 函数使用“点”表示法在嵌套数组或对象中设置值：

```php
$data = ['products' => ['desk' => ['price' => 100]]];

data_set($data, 'products.desk.price', 200);

// ['products' => ['desk' => ['price' => 200]]]
```

此函数还接受使用星号的通配符，并将相应地在目标上设置值：

```php
$data = [
    'products' => [
        ['name' => 'Desk 1', 'price' => 100],
        ['name' => 'Desk 2', 'price' => 150],
    ],
];

data_set($data, 'products.*.price', 200);

/*
    [
        'products' => [
            ['name' => 'Desk 1', 'price' => 200],
            ['name' => 'Desk 2', 'price' => 200],
        ],
    ]
*/
```

默认情况下，任何现有值都会被覆盖。如果你希望仅在值不存在时才设置它，可以将 `false` 作为第四个参数传递给该函数：

```php
$data = ['products' => ['desk' => ['price' => 100]]];

data_set($data, 'products.desk.price', 200, overwrite: false);

// ['products' => ['desk' => ['price' => 100]]]
```

<a id="method-data-forget" name="method-data-forget"></a>
#### `data_forget()`

`data_forget` 函数使用“点”表示法从嵌套数组或对象中移除值：

```php
$data = ['products' => ['desk' => ['price' => 100]]];

data_forget($data, 'products.desk.price');

// ['products' => ['desk' => []]]
```

此函数还接受使用星号的通配符，并将相应地从目标中移除值：

```php
$data = [
    'products' => [
        ['name' => 'Desk 1', 'price' => 100],
        ['name' => 'Desk 2', 'price' => 150],
    ],
];

data_forget($data, 'products.*.price');

/*
    [
        'products' => [
            ['name' => 'Desk 1'],
            ['name' => 'Desk 2'],
        ],
    ]
*/
```

<a id="method-head" name="method-head"></a>
#### `head()`

`head` 函数返回给定数组中的第一个元素。如果数组为空，将返回 `false`：

```php
$array = [100, 200, 300];

$first = head($array);

// 100
```

<a id="method-last" name="method-last"></a>
#### `last()`

`last` 函数返回给定数组中的最后一个元素。如果数组为空，将返回 `false`：

```php
$array = [100, 200, 300];

$last = last($array);

// 300
```

<a id="numbers" name="numbers"></a>
## 数字

<a id="method-number-abbreviate" name="method-number-abbreviate"></a>
#### `Number::abbreviate()`

`Number::abbreviate` 方法返回所提供数值的人类可读格式，并带有单位缩写：

```php
use Illuminate\Support\Number;

$number = Number::abbreviate(1000);

// 1K

$number = Number::abbreviate(489939);

// 490K

$number = Number::abbreviate(1230000, precision: 2);

// 1.23M
```

<a id="method-number-clamp" name="method-number-clamp"></a>
#### `Number::clamp()`

`Number::clamp` 方法确保给定的数字保持在指定范围内。如果数字小于最小值，则返回最小值；如果数字大于最大值，则返回最大值：

```php
use Illuminate\Support\Number;

$number = Number::clamp(105, min: 10, max: 100);

// 100

$number = Number::clamp(5, min: 10, max: 100);

// 10

$number = Number::clamp(10, min: 10, max: 100);

// 10

$number = Number::clamp(20, min: 10, max: 100);

// 20
```

<a id="method-number-currency" name="method-number-currency"></a>
#### `Number::currency()`

`Number::currency` 方法以字符串形式返回给定值的货币表示：

```php
use Illuminate\Support\Number;

$currency = Number::currency(1000);

// $1,000.00

$currency = Number::currency(1000, in: 'EUR');

// €1,000.00

$currency = Number::currency(1000, in: 'EUR', locale: 'de');

// 1.000,00 €

$currency = Number::currency(1000, in: 'EUR', locale: 'de', precision: 0);

// 1.000 €
```

<a id="method-default-currency" name="method-default-currency"></a>
#### `Number::defaultCurrency()`

`Number::defaultCurrency` 方法返回 `Number` 类正在使用的默认货币：

```php
use Illuminate\Support\Number;

$currency = Number::defaultCurrency();

// USD
```

<a id="method-default-locale" name="method-default-locale"></a>
#### `Number::defaultLocale()`

`Number::defaultLocale` 方法返回 `Number` 类正在使用的默认区域设置：

```php
use Illuminate\Support\Number;

$locale = Number::defaultLocale();

// en
```

<a id="method-number-file-size" name="method-number-file-size"></a>
#### `Number::fileSize()`

`Number::fileSize` 方法以字符串形式返回给定字节值的文件大小表示：

```php
use Illuminate\Support\Number;

$size = Number::fileSize(1024);

// 1 KB

$size = Number::fileSize(1024 * 1024);

// 1 MB

$size = Number::fileSize(1024, precision: 2);

// 1.00 KB
```

<a id="method-number-for-humans" name="method-number-for-humans"></a>
#### `Number::forHumans()`

`Number::forHumans` 方法返回所提供数值的人类可读格式：

```php
use Illuminate\Support\Number;

$number = Number::forHumans(1000);

// 1 thousand

$number = Number::forHumans(489939);

// 490 thousand

$number = Number::forHumans(1230000, precision: 2);

// 1.23 million
```

<a id="method-number-format" name="method-number-format"></a>
#### `Number::format()`

`Number::format` 方法将给定数字格式化为特定于区域设置的字符串：

```php
use Illuminate\Support\Number;

$number = Number::format(100000);

// 100,000

$number = Number::format(100000, precision: 2);

// 100,000.00

$number = Number::format(100000.123, maxPrecision: 2);

// 100,000.12

$number = Number::format(100000, locale: 'de');

// 100.000
```

<a id="method-number-ordinal" name="method-number-ordinal"></a>
#### `Number::ordinal()`

`Number::ordinal` 方法返回数字的序数表示：

```php
use Illuminate\Support\Number;

$number = Number::ordinal(1);

// 1st

$number = Number::ordinal(2);

// 2nd

$number = Number::ordinal(21);

// 21st
```

<a id="method-number-pairs" name="method-number-pairs"></a>
#### `Number::pairs()`

`Number::pairs` 方法根据指定的范围和步长值生成数字对（子范围）数组。此方法对于将较大的数字范围划分为更小、更易管理的子范围非常有用，例如用于分页或批处理任务。`pairs` 方法返回一个由数组组成的数组，其中每个内部数组代表一对（子范围）数字：

```php
use Illuminate\Support\Number;

$result = Number::pairs(25, 10);

// [[0, 9], [10, 19], [20, 25]]

$result = Number::pairs(25, 10, offset: 0);

// [[0, 10], [10, 20], [20, 25]]
```

<a id="method-number-parse" name="method-number-parse"></a>
#### `Number::parse()`

`Number::parse` 方法使用 PHP 的 `NumberFormatter` 解析本地化的数字字符串：

```php
use Illuminate\Support\Number;

$result = Number::parse('10,123', locale: 'en');

// 10123.0

$result = Number::parse('10,123', locale: 'fr');

// 10.123
```

<a id="method-number-parse-int" name="method-number-parse-int"></a>
#### `Number::parseInt()`

`Number::parseInt` 方法根据指定的区域设置将字符串解析为整数：

```php
use Illuminate\Support\Number;

$result = Number::parseInt('10.123');

// (int) 10

$result = Number::parseInt('10,123', locale: 'fr');

// (int) 10
```

<a id="method-number-parse-float" name="method-number-parse-float"></a>
#### `Number::parseFloat()`

`Number::parseFloat` 方法根据指定的区域设置将字符串解析为浮点数：

```php
use Illuminate\Support\Number;

$result = Number::parseFloat('10');

// (float) 10.0

$result = Number::parseFloat('10', locale: 'fr');

// (float) 10.0
```

<a id="method-number-percentage" name="method-number-percentage"></a>
#### `Number::percentage()`

`Number::percentage` 方法以字符串形式返回给定值的百分比表示：

```php
use Illuminate\Support\Number;

$percentage = Number::percentage(10);

// 10%

$percentage = Number::percentage(10, precision: 2);

// 10.00%

$percentage = Number::percentage(10.123, maxPrecision: 2);

// 10.12%

$percentage = Number::percentage(10, precision: 2, locale: 'de');

// 10,00%
```

<a id="method-number-spell" name="method-number-spell"></a>
#### `Number::spell()`

`Number::spell` 方法将给定的数字转换为单词字符串：

```php
use Illuminate\Support\Number;

$number = Number::spell(102);

// one hundred and two

$number = Number::spell(88, locale: 'fr');

// quatre-vingt-huit
```

`after` 参数允许你指定一个值，超过该值的所有数字都将被拼写出来：

```php
$number = Number::spell(10, after: 10);

// 10

$number = Number::spell(11, after: 10);

// eleven
```

`until` 参数允许你指定一个值，小于该值的所有数字都将被拼写出来：

```php
$number = Number::spell(5, until: 10);

// five

$number = Number::spell(10, until: 10);

// 10
```

<a id="method-number-spell-ordinal" name="method-number-spell-ordinal"></a>
#### `Number::spellOrdinal()`

`Number::spellOrdinal` 方法以单词字符串的形式返回数字的序数表示：

```php
use Illuminate\Support\Number;

$number = Number::spellOrdinal(1);

// first

$number = Number::spellOrdinal(2);

// second

$number = Number::spellOrdinal(21);

// twenty-first
```

<a id="method-number-trim" name="method-number-trim"></a>
#### `Number::trim()`

`Number::trim` 方法移除给定数字小数点后末尾的所有零：

```php
use Illuminate\Support\Number;

$number = Number::trim(12.0);

// 12

$number = Number::trim(12.30);

// 12.3
```

<a id="method-number-use-locale" name="method-number-use-locale"></a>
#### `Number::useLocale()`

`Number::useLocale` 方法全局设置默认数字区域设置，这会影响后续调用 `Number` 类方法时数字和货币的格式化方式：

```php
use Illuminate\Support\Number;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Number::useLocale('de');
}
```

<a id="method-number-with-locale" name="method-number-with-locale"></a>
#### `Number::withLocale()`

`Number::withLocale` 方法使用指定的区域设置执行给定的闭包，然后在回调执行完成后恢复原始区域设置：

```php
use Illuminate\Support\Number;

$number = Number::withLocale('de', function () {
    return Number::format(1500);
});
```

<a id="method-number-use-currency" name="method-number-use-currency"></a>
#### `Number::useCurrency()`

`Number::useCurrency` 方法全局设置默认数字货币，这会影响后续调用 `Number` 类方法时货币的格式化方式：

```php
use Illuminate\Support\Number;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Number::useCurrency('GBP');
}
```

<a id="method-number-with-currency" name="method-number-with-currency"></a>
#### `Number::withCurrency()`

`Number::withCurrency` 方法使用指定的货币执行给定的闭包，然后在回调执行完成后恢复原始货币：

```php
use Illuminate\Support\Number;

$number = Number::withCurrency('GBP', function () {
    // ...
});
```

<a id="paths" name="paths"></a>
## 路径

<a id="method-app-path" name="method-app-path"></a>
#### `app_path()`

`app_path` 函数返回应用程序 `app` 目录的完整路径。你也可以使用 `app_path` 函数生成相对于应用程序目录的文件的完整路径：

```php
$path = app_path();

$path = app_path('Http/Controllers/Controller.php');
```

<a id="method-base-path" name="method-base-path"></a>
#### `base_path()`

`base_path` 函数返回应用程序根目录的完整路径。你也可以使用 `base_path` 函数生成相对于项目根目录的给定文件的完整路径：

```php
$path = base_path();

$path = base_path('vendor/bin');
```

<a id="method-config-path" name="method-config-path"></a>
#### `config_path()`

`config_path` 函数返回应用程序 `config` 目录的完整路径。你也可以使用 `config_path` 函数生成应用程序配置目录中给定文件的完整路径：

```php
$path = config_path();

$path = config_path('app.php');
```

<a id="method-database-path" name="method-database-path"></a>
#### `database_path()`

`database_path` 函数返回应用程序 `database` 目录的完整路径。你也可以使用 `database_path` 函数生成数据库目录中给定文件的完整路径：

```php
$path = database_path();

$path = database_path('factories/UserFactory.php');
```

<a id="method-lang-path" name="method-lang-path"></a>
#### `lang_path()`

`lang_path` 函数返回应用程序 `lang` 目录的完整路径。你也可以使用 `lang_path` 函数生成该目录中给定文件的完整路径：

```php
$path = lang_path();

$path = lang_path('en/messages.php');
```

> [!NOTE]
> 默认情况下，Laravel 应用程序骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令发布它们。

<a id="method-public-path" name="method-public-path"></a>
#### `public_path()`

`public_path` 函数返回应用程序 `public` 目录的完整路径。你也可以使用 `public_path` 函数生成公共目录中给定文件的完整路径：

```php
$path = public_path();

$path = public_path('css/app.css');
```

<a id="method-resource-path" name="method-resource-path"></a>
#### `resource_path()`

`resource_path` 函数返回应用程序 `resources` 目录的完整路径。你也可以使用 `resource_path` 函数生成资源目录中给定文件的完整路径：

```php
$path = resource_path();

$path = resource_path('sass/app.scss');
```

<a id="method-storage-path" name="method-storage-path"></a>
#### `storage_path()`

`storage_path` 函数返回应用程序 `storage` 目录的完整路径。你也可以使用 `storage_path` 函数生成存储目录中给定文件的完整路径：

```php
$path = storage_path();

$path = storage_path('app/file.txt');
```

<a id="urls" name="urls"></a>
## URL
<a id="method-action" name="method-action"></a>
#### `action()`

`action` 函数为给定的控制器方法生成 URL：

```php
use App\Http\Controllers\HomeController;

$url = action([HomeController::class, 'index']);
```

如果该方法接收路由参数，可以将其作为第二个参数传递给此方法：

```php
$url = action([UserController::class, 'profile'], ['id' => 1]);
```

<a id="method-asset" name="method-asset"></a>
#### `asset()`

`asset` 函数使用当前请求的协议方案（HTTP 或 HTTPS）为资源文件生成 URL：

```php
$url = asset('img/photo.jpg');
```

你可以通过在 `.env` 文件中设置 `ASSET_URL` 变量来配置资源 URL 的主机名。如果你将资源托管在 Amazon S3 或其他 CDN 等外部服务上，这会非常有用：

```php
// ASSET_URL=http://example.com/assets

$url = asset('img/photo.jpg'); // http://example.com/assets/img/photo.jpg
```

<a id="method-route" name="method-route"></a>
#### `route()`

`route` 函数为给定的[命名路由](/php/docs/13.x/routing#named-routes)生成 URL：

```php
$url = route('route.name');
```

如果路由接收参数，可以将其作为第二个参数传递给该函数：

```php
$url = route('route.name', ['id' => 1]);
```

默认情况下，`route` 函数生成绝对 URL。如果你想生成相对 URL，可以将 `false` 作为第三个参数传递给该函数：

```php
$url = route('route.name', ['id' => 1], false);
```

<a id="method-secure-asset" name="method-secure-asset"></a>
#### `secure_asset()`

`secure_asset` 函数使用 HTTPS 为资源文件生成 URL：

```php
$url = secure_asset('img/photo.jpg');
```

<a id="method-secure-url" name="method-secure-url"></a>
#### `secure_url()`

`secure_url` 函数为给定路径生成完整的 HTTPS URL。额外的 URL 片段可以作为函数的第二个参数传入：

```php
$url = secure_url('user/profile');

$url = secure_url('user/profile', [1]);
```

<a id="method-to-action" name="method-to-action"></a>
#### `to_action()`

`to_action` 函数为给定的控制器方法生成[重定向 HTTP 响应](/php/docs/13.x/responses#redirects)：

```php
use App\Http\Controllers\UserController;

return to_action([UserController::class, 'show'], ['user' => 1]);
```

如有需要，你可以将分配给重定向的 HTTP 状态码以及任何额外的响应头作为第三个和第四个参数传递给 `to_action` 方法：

```php
return to_action(
    [UserController::class, 'show'],
    ['user' => 1],
    302,
    ['X-Framework' => 'Laravel']
);
```

<a id="method-to-route" name="method-to-route"></a>
#### `to_route()`

`to_route` 函数为给定的[命名路由](/php/docs/13.x/routing#named-routes)生成[重定向 HTTP 响应](/php/docs/13.x/responses#redirects)：

```php
return to_route('users.show', ['user' => 1]);
```

如有需要，你可以将分配给重定向的 HTTP 状态码以及任何额外的响应头作为第三个和第四个参数传递给 `to_route` 方法：

```php
return to_route('users.show', ['user' => 1], 302, ['X-Framework' => 'Laravel']);
```

<a id="method-uri" name="method-uri"></a>
#### `uri()`

`uri` 函数为给定的 URI 生成一个[流式 URI 实例](#uri)：

```php
$uri = uri('https://example.com')
    ->withPath('/users')
    ->withQuery(['page' => 1]);
```

如果向 `uri` 函数传入一个包含可调用控制器与方法对的数组，该函数将为该控制器方法的路由路径创建一个 `Uri` 实例：

```php
use App\Http\Controllers\UserController;

$uri = uri([UserController::class, 'show'], ['user' => $user]);
```

如果控制器是单行为（invokable）控制器，只需提供控制器类名即可：

```php
use App\Http\Controllers\UserIndexController;

$uri = uri(UserIndexController::class);
```

如果传递给 `uri` 函数的值与某个[命名路由](/php/docs/13.x/routing#named-routes)的名称匹配，则会为该路由的路径生成一个 `Uri` 实例：

```php
$uri = uri('users.show', ['user' => $user]);
```

<a id="method-url" name="method-url"></a>
#### `url()`

`url` 函数为给定路径生成完整的 URL：

```php
$url = url('user/profile');

$url = url('user/profile', [1]);
```

如果未提供路径，则会返回一个 `Illuminate\Routing\UrlGenerator` 实例：

```php
$current = url()->current();

$full = url()->full();

$previous = url()->previous();
```

有关使用 `url` 函数的更多信息，请参阅 [URL 生成文档](/php/docs/13.x/urls#generating-urls)。

<a id="miscellaneous" name="miscellaneous"></a>
## 杂项

<a id="method-abort" name="method-abort"></a>
#### `abort()`

`abort` 函数抛出一个将由[异常处理器](/php/docs/13.x/errors#handling-exceptions)渲染的 [HTTP 异常](/php/docs/13.x/errors#http-exceptions)：

```php
abort(403);
```

你也可以提供异常消息以及应发送给浏览器的自定义 HTTP 响应头：

```php
abort(403, 'Unauthorized.', $headers);
```

<a id="method-abort-if" name="method-abort-if"></a>
#### `abort_if()`

如果给定的布尔表达式求值为 `true`，`abort_if` 函数将抛出一个 HTTP 异常：

```php
abort_if(! Auth::user()->isAdmin(), 403);
```

与 `abort` 方法一样，你也可以将异常的响应文本作为第三个参数，将自定义响应头数组作为第四个参数传递给该函数。

<a id="method-abort-unless" name="method-abort-unless"></a>
#### `abort_unless()`

如果给定的布尔表达式求值为 `false`，`abort_unless` 函数将抛出一个 HTTP 异常：

```php
abort_unless(Auth::user()->isAdmin(), 403);
```

与 `abort` 方法一样，你也可以将异常的响应文本作为第三个参数，将自定义响应头数组作为第四个参数传递给该函数。

<a id="method-app" name="method-app"></a>
#### `app()`

`app` 函数返回[服务容器](/php/docs/13.x/container)实例：

```php
$container = app();
```

你可以传入类名或接口名，从容器中解析它：

```php
$api = app('HelpSpot\API');
```

<a id="method-auth" name="method-auth"></a>
#### `auth()`

`auth` 函数返回一个[认证器](/php/docs/13.x/authentication)实例。你可以将其作为 `Auth` 门面的替代方案：

```php
$user = auth()->user();
```

如果需要，你可以指定要访问的守卫（guard）实例：

```php
$user = auth('admin')->user();
```

<a id="method-back" name="method-back"></a>
#### `back()`

`back` 函数生成一个指向用户先前位置的[重定向 HTTP 响应](/php/docs/13.x/responses#redirects)：

```php
return back($status = 302, $headers = [], $fallback = '/');

return back();
```

<a id="method-bcrypt" name="method-bcrypt"></a>
#### `bcrypt()`

`bcrypt` 函数使用 Bcrypt 对给定值进行[哈希](/php/docs/13.x/hashing)处理。你可以将此函数作为 `Hash` 门面的替代方案：

```php
$password = bcrypt('my-secret-password');
```

<a id="method-blank" name="method-blank"></a>
#### `blank()`

`blank` 函数判断给定值是否为“空白（blank）”：

```php
blank('');
blank('   ');
blank(null);
blank(collect());

// true

blank(0);
blank(true);
blank(false);

// false
```

关于 `blank` 的反向操作，请参阅 [filled](#method-filled) 函数。

<a id="method-broadcast" name="method-broadcast"></a>
#### `broadcast()`

`broadcast` 函数将给定的[事件](/php/docs/13.x/events)[广播](/php/docs/13.x/broadcasting)给其监听器：

```php
broadcast(new UserRegistered($user));

broadcast(new UserRegistered($user))->toOthers();
```

<a id="method-broadcast-if" name="method-broadcast-if"></a>
#### `broadcast_if()`

如果给定的布尔表达式求值为 `true`，`broadcast_if` 函数将给定的[事件](/php/docs/13.x/events)[广播](/php/docs/13.x/broadcasting)给其监听器：

```php
broadcast_if($user->isActive(), new UserRegistered($user));

broadcast_if($user->isActive(), new UserRegistered($user))->toOthers();
```

<a id="method-broadcast-unless" name="method-broadcast-unless"></a>
#### `broadcast_unless()`

如果给定的布尔表达式求值为 `false`，`broadcast_unless` 函数将给定的[事件](/php/docs/13.x/events)[广播](/php/docs/13.x/broadcasting)给其监听器：

```php
broadcast_unless($user->isBanned(), new UserRegistered($user));

broadcast_unless($user->isBanned(), new UserRegistered($user))->toOthers();
```

<a id="method-cache" name="method-cache"></a>
#### `cache()`

`cache` 函数可用于从[缓存](/php/docs/13.x/cache)中获取值。如果给定的键在缓存中不存在，将返回可选的默认值：

```php
$value = cache('key');

$value = cache('key', 'default');
```

你可以通过向该函数传递一个键值对数组来向缓存中添加条目。你还应该传递缓存值有效期的秒数或持续时间：

```php
cache(['key' => 'value'], 300);

cache(['key' => 'value'], now()->plus(seconds: 10));
```

<a id="method-class-uses-recursive" name="method-class-uses-recursive"></a>
#### `class_uses_recursive()`

`class_uses_recursive` 函数返回一个类所使用的所有 Trait，包括其所有父类所使用的 Trait：

```php
$traits = class_uses_recursive(App\Models\User::class);
```

<a id="method-collect" name="method-collect"></a>
#### `collect()`

`collect` 函数从给定值创建一个[集合](/php/docs/13.x/collections)实例：

```php
$collection = collect(['Taylor', 'Abigail']);
```

<a id="method-config" name="method-config"></a>
#### `config()`

`config` 函数获取[配置](/php/docs/13.x/configuration)变量的值。配置值可以使用“点”语法访问，其中包括文件名和你想访问的选项。如果配置选项不存在，你也可以提供一个将要返回的默认值：

```php
$value = config('app.timezone');

$value = config('app.timezone', $default);
```

你可以在运行时通过传递键值对数组来设置配置变量。但请注意，此函数仅影响当前请求的配置值，不会更新你实际的配置值：

```php
config(['app.debug' => true]);
```

<a id="method-context" name="method-context"></a>
#### `context()`

`context` 函数从当前[上下文（Context）](/php/docs/13.x/context)中获取值。如果上下文键不存在，你也可以提供一个将要返回的默认值：

```php
$value = context('trace_id');

$value = context('trace_id', $default);
```

你可以通过传递键值对数组来设置上下文值：

```php
use Illuminate\Support\Str;

context(['trace_id' => Str::uuid()->toString()]);
```

<a id="method-cookie" name="method-cookie"></a>
#### `cookie()`

`cookie` 函数创建一个新的 [cookie](/php/docs/13.x/requests#cookies) 实例：

```php
$cookie = cookie('name', 'value', $minutes);
```

<a id="method-csrf-field" name="method-csrf-field"></a>
#### `csrf_field()`

`csrf_field` 函数生成一个包含 CSRF 令牌值的 HTML `hidden` 输入字段。例如，使用 [Blade 语法](/php/docs/13.x/blade)：

```blade
{{ csrf_field() }}
```

<a id="method-csrf-token" name="method-csrf-token"></a>
#### `csrf_token()`

`csrf_token` 函数获取当前 CSRF 令牌的值：

```php
$token = csrf_token();
```

<a id="method-decrypt" name="method-decrypt"></a>
#### `decrypt()`

`decrypt` 函数对给定值进行[解密](/php/docs/13.x/encryption)。你可以将此函数作为 `Crypt` 门面的替代方案：

```php
$password = decrypt($value);
```

关于 `decrypt` 的反向操作，请参阅 [encrypt](#method-encrypt) 函数。

<a id="method-dd" name="method-dd"></a>
#### `dd()`

`dd` 函数打印给定的变量并终止脚本的执行：

```php
dd($value);

dd($value1, $value2, $value3, ...);
```

如果你不想停止脚本的执行，请改用 [dump](#method-dump) 函数。

<a id="method-dispatch" name="method-dispatch"></a>
#### `dispatch()`

`dispatch` 函数将给定的[任务](/php/docs/13.x/queues#creating-jobs)推送到 Laravel [任务队列](/php/docs/13.x/queues)中：

```php
dispatch(new App\Jobs\SendEmails);
```

<a id="method-dispatch-sync" name="method-dispatch-sync"></a>
#### `dispatch_sync()`

`dispatch_sync` 函数将给定任务推送到 [sync](/php/docs/13.x/queues#synchronous-dispatching) 队列，以便立即处理：

```php
dispatch_sync(new App\Jobs\SendEmails);
```

<a id="method-dump" name="method-dump"></a>
#### `dump()`

`dump` 函数打印给定的变量：

```php
dump($value);

dump($value1, $value2, $value3, ...);
```

如果你想在打印变量后停止执行脚本，请改用 [dd](#method-dd) 函数。

<a id="method-encrypt" name="method-encrypt"></a>
#### `encrypt()`

`encrypt` 函数对给定值进行[加密](/php/docs/13.x/encryption)。你可以将此函数作为 `Crypt` 门面的替代方案：

```php
$secret = encrypt('my-secret-value');
```

关于 `encrypt` 的反向操作，请参阅 [decrypt](#method-decrypt) 函数。
<a id="method-env" name="method-env"></a>
#### `env()`

`env` 函数用于获取[环境变量](/php/docs/13.x/configuration#environment-configuration)的值或返回默认值：

```php
$env = env('APP_ENV');

$env = env('APP_ENV', 'production');
```

> [!WARNING]
> 如果你在部署过程中执行了 `config:cache` 命令，请务必确保你仅在配置文件内部调用 `env` 函数。一旦配置被缓存，`.env` 文件将不再被加载，所有对 `env` 函数的调用都将返回外部环境变量（例如服务器级或系统级环境变量）或 `null`。

<a id="method-event" name="method-event"></a>
#### `event()`

`event` 函数将给定的[事件](/php/docs/13.x/events)分发给其监听器：

```php
event(new UserRegistered($user));
```

<a id="method-fake" name="method-fake"></a>
#### `fake()`

`fake` 函数会从容器中解析一个 [Faker](https://github.com/FakerPHP/Faker) 单例，这在模型工厂、数据填充、测试和视图原型设计中生成模拟数据时非常有用：

```blade
@for ($i = 0; $i < 10; $i++)
    <dl>
        <dt>Name</dt>
        <dd>{{ fake()->name() }}</dd>

        <dt>Email</dt>
        <dd>{{ fake()->unique()->safeEmail() }}</dd>
    </dl>
@endfor
```

默认情况下，`fake` 函数会使用你 `config/app.php` 配置文件中的 `app.faker_locale` 配置项。通常，该配置项通过 `APP_FAKER_LOCALE` 环境变量设置。你也可以通过将区域设置传递给 `fake` 函数来指定它。每个区域设置都会解析为一个独立的单例：

```php
fake('nl_NL')->name();
```

<a id="method-filled" name="method-filled"></a>
#### `filled()`

`filled` 函数用于判断给定的值是否不为“空（blank）”：

```php
filled(0);
filled(true);
filled(false);

// true

filled('');
filled('   ');
filled(null);
filled(collect());

// false
```

与 `filled` 相反的函数，请参阅 [blank](#method-blank) 函数。

<a id="method-info" name="method-info"></a>
#### `info()`

`info` 函数会将信息写入应用程序的[日志](/php/docs/13.x/logging)中：

```php
info('Some helpful information!');
```

也可以向该函数传递一个上下文数据数组：

```php
info('User login attempt failed.', ['id' => $user->id]);
```

<a id="method-literal" name="method-literal"></a>
#### `literal()`

`literal` 函数会创建一个新的 [stdClass](https://www.php.net/manual/en/class.stdclass.php) 实例，并将给定的命名参数作为其属性：

```php
$obj = literal(
    name: 'Joe',
    languages: ['PHP', 'Ruby'],
);

$obj->name; // 'Joe'
$obj->languages; // ['PHP', 'Ruby']
```

<a id="method-logger" name="method-logger"></a>
#### `logger()`

`logger` 函数可用于向[日志](/php/docs/13.x/logging)中写入一条 `debug` 级别的消息：

```php
logger('Debug message');
```

也可以向该函数传递一个上下文数据数组：

```php
logger('User has logged in.', ['id' => $user->id]);
```

如果没有向该函数传递任何值，则会返回一个[日志记录器](/php/docs/13.x/logging)实例：

```php
logger()->error('You are not allowed here.');
```

<a id="method-method-field" name="method-method-field"></a>
#### `method_field()`

`method_field` 函数会生成一个包含表单伪造 HTTP 动词值的 HTML `hidden` 输入字段。例如，使用 [Blade 语法](/php/docs/13.x/blade)：

```blade
<form method="POST">
    {{ method_field('DELETE') }}
</form>
```

<a id="method-now" name="method-now"></a>
#### `now()`

`now` 函数为当前时间创建一个新的 `Illuminate\Support\Carbon` 实例：

```php
$now = now();
```

<a id="method-old" name="method-old"></a>
#### `old()`

`old` 函数用于[获取](/php/docs/13.x/requests#retrieving-input)闪存到会话中的[旧输入](/php/docs/13.x/requests#old-input)值：

```php
$value = old('value');

$value = old('value', 'default');
```

由于作为第二个参数传递给 `old` 函数的“默认值”通常是 Eloquent 模型的某个属性，Laravel 允许你直接将整个 Eloquent 模型作为第二个参数传递给 `old` 函数。这样做时，Laravel 会假定传递给 `old` 函数的第一个参数就是应被视为“默认值”的 Eloquent 属性名称：

```blade
{{ old('name', $user->name) }}

// Is equivalent to...

{{ old('name', $user) }}
```

<a id="method-once" name="method-once"></a>
#### `once()`

`once` 函数会执行给定的回调，并在当前请求的生命周期内将结果缓存在内存中。后续使用同一回调调用 `once` 函数时，都会返回先前缓存的结果：

```php
function random(): int
{
    return once(function () {
        return random_int(1, 1000);
    });
}

random(); // 123
random(); // 123 (cached result)
random(); // 123 (cached result)
```

当在对象实例内部执行 `once` 函数时，缓存的结果对于该对象实例将是唯一的：

```php
<?php

class NumberService
{
    public function all(): array
    {
        return once(fn () => [1, 2, 3]);
    }
}

$service = new NumberService;

$service->all();
$service->all(); // (cached result)

$secondService = new NumberService;

$secondService->all();
$secondService->all(); // (cached result)
```
<a id="method-optional" name="method-optional"></a>
#### `optional()`

`optional` 函数接受任意参数，并允许你访问该对象的属性或调用其方法。如果给定的对象为 `null`，访问属性和调用方法将返回 `null`，而不会引发错误：

```php
return optional($user->address)->street;

{!! old('name', optional($user)->name) !!}
```

`optional` 函数还接受一个闭包作为其第二个参数。如果作为第一个参数提供的值不为 `null`，则会调用该闭包：

```php
return optional(User::find($id), function (User $user) {
    return $user->name;
});
```

<a id="method-policy" name="method-policy"></a>
#### `policy()`

`policy` 方法用于获取给定类的[策略](/php/docs/13.x/authorization#creating-policies)实例：

```php
$policy = policy(App\Models\User::class);
```

<a id="method-redirect" name="method-redirect"></a>
#### `redirect()`

`redirect` 函数返回一个[重定向 HTTP 响应](/php/docs/13.x/responses#redirects)，如果在不带参数的情况下调用，则返回重定向器实例：

```php
return redirect($to = null, $status = 302, $headers = [], $secure = null);

return redirect('/home');

return redirect()->route('route.name');
```

<a id="method-report" name="method-report"></a>
#### `report()`

`report` 函数将使用你的[异常处理器](/php/docs/13.x/errors#handling-exceptions)来报告异常：

```php
report($e);
```

`report` 函数还接受一个字符串作为参数。当向该函数传入字符串时，该函数会创建一个以该字符串作为消息的异常：

```php
report('Something went wrong.');
```

<a id="method-report-if" name="method-report-if"></a>
#### `report_if()`

如果给定的布尔表达式计算结果为 `true`，`report_if` 函数将使用你的[异常处理器](/php/docs/13.x/errors#handling-exceptions)报告异常：

```php
report_if($shouldReport, $e);

report_if($shouldReport, 'Something went wrong.');
```

<a id="method-report-unless" name="method-report-unless"></a>
#### `report_unless()`

如果给定的布尔表达式计算结果为 `false`，`report_unless` 函数将使用你的[异常处理器](/php/docs/13.x/errors#handling-exceptions)报告异常：

```php
report_unless($reportingDisabled, $e);

report_unless($reportingDisabled, 'Something went wrong.');
```

<a id="method-request" name="method-request"></a>
#### `request()`

`request` 函数返回当前[请求](/php/docs/13.x/requests)实例，或从当前请求中获取输入字段的值：

```php
$request = request();

$value = request('key', $default);
```

<a id="method-rescue" name="method-rescue"></a>
#### `rescue()`

`rescue` 函数执行给定的闭包并捕获其执行期间发生的任何异常。所有被捕获的异常都会发送给你的[异常处理器](/php/docs/13.x/errors#handling-exceptions)；但请求会继续处理：

```php
return rescue(function () {
    return $this->method();
});
```

你也可以向 `rescue` 函数传递第二个参数。该参数将作为执行闭包时发生异常时应返回的“默认”值：

```php
return rescue(function () {
    return $this->method();
}, false);

return rescue(function () {
    return $this->method();
}, function () {
    return $this->failure();
});
```

可以向 `rescue` 函数提供一个 `report` 参数，以决定是否通过 `report` 函数报告该异常：

```php
return rescue(function () {
    return $this->method();
}, report: function (Throwable $throwable) {
    return $throwable instanceof InvalidArgumentException;
});
```

<a id="method-resolve" name="method-resolve"></a>
#### `resolve()`

`resolve` 函数使用[服务容器](/php/docs/13.x/container)将给定的类或接口名称解析为一个实例：

```php
$api = resolve('HelpSpot\API');
```

<a id="method-response" name="method-response"></a>
#### `response()`

`response` 函数创建一个[响应](/php/docs/13.x/responses)实例，或获取响应工厂的实例：

```php
return response('Hello World', 200, $headers);

return response()->json(['foo' => 'bar'], 200, $headers);
```

<a id="method-retry" name="method-retry"></a>
#### `retry()`

`retry` 函数会尝试执行给定的回调，直到达到给定的最大尝试次数阈值。如果回调没有抛出异常，将返回其返回值。如果回调抛出异常，将自动进行重试。如果超过了最大尝试次数，则会抛出该异常：

```php
return retry(5, function () {
    // Attempt 5 times while resting 100ms between attempts...
}, 100);
```

休眠时长也接受一个 `CarbonInterval` 实例：

```php
use function Illuminate\Support\seconds;

return retry(5, function () {
    // Attempt 5 times while resting 5 seconds between attempts...
}, seconds(5));
```

如果你想手动计算两次尝试之间要休眠的毫秒数，可以向 `retry` 函数传递一个闭包作为第三个参数：

```php
use Exception;

return retry(5, function () {
    // ...
}, function (int $attempt, Exception $exception) {
    return $attempt * 100;
});
```

为方便起见，你可以向 `retry` 函数传递一个数组作为第一个参数。该数组将用于确定后续尝试之间各自要休眠多少毫秒：

```php
return retry([100, 200], function () {
    // Sleep for 100ms on first retry, 200ms on second retry...
});
```

若要仅在特定条件下重试，你可以向 `retry` 函数传递一个闭包作为第四个参数：

```php
use App\Exceptions\TemporaryException;
use Exception;

return retry(5, function () {
    // ...
}, 100, function (Exception $exception) {
    return $exception instanceof TemporaryException;
});
```

<a id="method-session" name="method-session"></a>
#### `session()`

`session` 函数可用于获取或设置 [session](/php/docs/13.x/session) 值：

```php
$value = session('key');
```

你可以通过向该函数传递一个键值对数组来设置值：

```php
session(['chairs' => 7, 'instruments' => 3]);
```

如果没有向该函数传递任何值，则会返回 session 存储实例：

```php
$value = session()->get('key');

session()->put('key', $value);
```

<a id="method-tap" name="method-tap"></a>
#### `tap()`

`tap` 函数接受两个参数：任意的 `$value` 和一个闭包。`$value` 将被传递给该闭包，然后由 `tap` 函数返回。闭包的返回值无关紧要：

```php
$user = tap(User::first(), function (User $user) {
    $user->name = 'Taylor';

    $user->save();
});
```

如果没有向 `tap` 函数传递闭包，你可以对给定的 `$value` 调用任意方法。无论你调用的方法在其定义中实际返回什么，该方法的返回值始终都是 `$value`。例如，Eloquent 的 `update` 方法通常返回一个整数。不过，我们可以通过 `tap` 函数链式调用 `update` 方法，强制该方法返回模型本身：

```php
$user = tap($user)->update([
    'name' => $name,
    'email' => $email,
]);
```

要向类中添加 `tap` 方法，你可以将 `Illuminate\Support\Traits\Tappable` Trait 添加到该类中。该 Trait 的 `tap` 方法只接受一个闭包作为参数。对象实例本身将被传递给该闭包，然后由 `tap` 方法返回：

```php
return $user->tap(function (User $user) {
    // ...
});
```

<a id="method-throw-if" name="method-throw-if"></a>
#### `throw_if()`

如果给定的布尔表达式计算结果为 `true`，`throw_if` 函数会抛出给定的异常：

```php
throw_if(! Auth::user()->isAdmin(), AuthorizationException::class);

throw_if(
    ! Auth::user()->isAdmin(),
    AuthorizationException::class,
    'You are not allowed to access this page.'
);
```

<a id="method-throw-unless" name="method-throw-unless"></a>
#### `throw_unless()`

如果给定的布尔表达式计算结果为 `false`，`throw_unless` 函数会抛出给定的异常：

```php
throw_unless(Auth::user()->isAdmin(), AuthorizationException::class);

throw_unless(
    Auth::user()->isAdmin(),
    AuthorizationException::class,
    'You are not allowed to access this page.'
);
```

<a id="method-today" name="method-today"></a>
#### `today()`

`today` 函数为当前日期创建一个新的 `Illuminate\Support\Carbon` 实例：

```php
$today = today();
```

<a id="method-trait-uses-recursive" name="method-trait-uses-recursive"></a>
#### `trait_uses_recursive()`

`trait_uses_recursive` 函数返回某个 Trait 使用的所有 Trait：

```php
$traits = trait_uses_recursive(\Illuminate\Notifications\Notifiable::class);
```
<a id="method-transform" name="method-transform"></a>
#### `transform()`

如果给定值不为[空白](#method-blank)，`transform` 函数会对该值执行闭包，然后返回该闭包的返回值：

```php
$callback = function (int $value) {
    return $value * 2;
};

$result = transform(5, $callback);

// 10
```

你可以将默认值或闭包作为第三个参数传递给该函数。如果给定值为空白，则会返回该值：

```php
$result = transform(null, $callback, 'The value is blank');

// The value is blank
```

<a id="method-validator" name="method-validator"></a>
#### `validator()`

`validator` 函数使用给定的参数创建一个新的[验证器](/php/docs/13.x/validation)实例。你可以将其作为 `Validator` 门面的替代方案：

```php
$validator = validator($data, $rules, $messages);
```

<a id="method-value" name="method-value"></a>
#### `value()`

`value` 函数会返回传递给它的值。不过，如果你向该函数传递一个闭包，该闭包将被执行并返回其返回值：

```php
$result = value(true);

// true

$result = value(function () {
    return false;
});

// false
```

你可以向 `value` 函数传递额外的参数。如果第一个参数是闭包，则这些额外参数将作为参数传递给该闭包；否则，它们将被忽略：

```php
$result = value(function (string $name) {
    return $name;
}, 'Taylor');

// 'Taylor'
```

<a id="method-view" name="method-view"></a>
#### `view()`

`view` 函数用于获取一个[视图](/php/docs/13.x/views)实例：

```php
return view('auth.login');
```

<a id="method-with" name="method-with"></a>
#### `with()`

`with` 函数会返回传递给它的值。如果将闭包作为第二个参数传递给该函数，该闭包将被执行并返回其返回值：

```php
$callback = function (mixed $value) {
    return is_numeric($value) ? $value * 2 : 0;
};

$result = with(5, $callback);

// 10

$result = with(null, $callback);

// 0

$result = with(5, null);

// 5
```

<a id="method-when" name="method-when"></a>
#### `when()`

如果给定条件的求值结果为 `true`，`when` 函数会返回传递给它的值；否则返回 `null`。如果将闭包作为第二个参数传递给该函数，该闭包将被执行并返回其返回值：

```php
$value = when(true, 'Hello World');

$value = when(true, fn () => 'Hello World');
```

`when` 函数主要用于按条件渲染 HTML 属性：

```blade
<div {!! when($condition, 'wire:poll="calculate"') !!}>
    ...
</div>
```

<a id="other-utilities" name="other-utilities"></a>
## 其他实用工具

<a id="benchmarking" name="benchmarking"></a>
### 基准测试

有时，你可能希望快速测试应用某些部分的性能。在这种情况下，你可以使用 `Benchmark` 辅助类来测量给定回调执行完成所需的毫秒数：

```php
<?php

use App\Models\User;
use Illuminate\Support\Benchmark;

Benchmark::dd(fn () => User::find(1)); // 0.1 ms

Benchmark::dd([
    'Scenario 1' => fn () => User::count(), // 0.5 ms
    'Scenario 2' => fn () => User::all()->count(), // 20.0 ms
]);
```

默认情况下，给定的回调只会执行一次（单次迭代），并且其耗时将显示在浏览器或控制台中。

要多次调用回调，你可以将回调应执行的迭代次数作为第二个参数传递给该方法。当多次执行回调时，`Benchmark` 类将返回所有迭代中执行该回调所需的平均毫秒数：

```php
Benchmark::dd(fn () => User::count(), iterations: 10); // 0.5 ms
```

有时，你可能希望在对回调的执行进行基准测试的同时，仍然获取该回调返回的值。`value` 方法会返回一个元组，其中包含回调返回的值以及执行该回调所花费的毫秒数：

```php
[$count, $duration] = Benchmark::value(fn () => User::count());
```

<a id="dates" name="dates"></a>
### 日期与时间

Laravel 内置了强大的日期和时间处理库 [Carbon](https://carbon.nesbot.com/guide/getting-started/introduction.html)。要创建一个新的 `Carbon` 实例，你可以调用 `now` 函数。该函数在 Laravel 应用中全局可用：

```php
$now = now();
```

或者，你也可以使用 `Illuminate\Support\Carbon` 类创建一个新的 `Carbon` 实例：

```php
use Illuminate\Support\Carbon;

$now = Carbon::now();
```

Laravel 还为 `Carbon` 实例扩展了 `plus` 和 `minus` 方法，以便轻松操作实例的日期和时间：

```php
return now()->plus(minutes: 5);
return now()->plus(hours: 8);
return now()->plus(weeks: 4);

return now()->minus(minutes: 5);
return now()->minus(hours: 8);
return now()->minus(weeks: 4);
```

有关 Carbon 及其功能的全面介绍，请参阅 [Carbon 官方文档](https://carbon.nesbot.com/guide/getting-started/introduction.html)。

<a id="interval-functions" name="interval-functions"></a>
#### 时间间隔函数

Laravel 还提供了 `milliseconds`、`seconds`、`minutes`、`hours`、`days`、`weeks`、`months` 和 `years` 函数，它们返回继承自 PHP [DateInterval](https://www.php.net/manual/en/class.dateinterval.php) 类的 `CarbonInterval` 实例。这些函数可用于 Laravel 中任何接受 `DateInterval` 实例的地方：

```php
use Illuminate\Support\Facades\Cache;

use function Illuminate\Support\{minutes};

Cache::put('metrics', $metrics, minutes(10));
```

<a id="deferred-functions" name="deferred-functions"></a>
### 延迟函数

虽然 Laravel 的[队列任务](/php/docs/13.x/queues)允许你将任务推入队列以进行后台处理，但有时你可能会有一些简单的任务，希望在不配置或维护长期运行的队列工作进程的情况下延迟执行。

延迟函数允许你将闭包的执行延迟到 HTTP 响应发送给用户之后，从而让你的应用保持快速且响应灵敏。要延迟执行闭包，只需将该闭包传递给 `Illuminate\Support\defer` 函数：

```php
use App\Services\Metrics;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use function Illuminate\Support\defer;

Route::post('/orders', function (Request $request) {
    // Create order...

    defer(fn () => Metrics::reportOrder($order));

    return $order;
});
```

默认情况下，只有当调用 `Illuminate\Support\defer` 的 HTTP 响应、Artisan 命令或队列任务成功完成时，延迟函数才会执行。这意味着如果请求产生了 `4xx` 或 `5xx` HTTP 响应，延迟函数将不会执行。如果你希望某个延迟函数始终执行，可以在延迟函数上链式调用 `always` 方法：

```php
defer(fn () => Metrics::reportOrder($order))->always();
```

> [!WARNING]
> 如果你安装了 [Swoole PHP 扩展](https://www.php.net/manual/en/book.swoole.php)，Laravel 的 `defer` 函数可能会与 Swoole 自身的全局 `defer` 函数发生冲突，从而导致 Web 服务器错误。请务必通过显式指定命名空间来调用 Laravel 的 `defer` 辅助函数：`use function Illuminate\Support\defer;`

<a id="cancelling-deferred-functions" name="cancelling-deferred-functions"></a>
#### 取消延迟函数

如果你需要在延迟函数执行之前取消它，可以使用 `forget` 方法按名称取消该函数。要为延迟函数命名，请向 `Illuminate\Support\defer` 函数提供第二个参数：

```php
defer(fn () => Metrics::report(), 'reportMetrics');

defer()->forget('reportMetrics');
```

<a id="disabling-deferred-functions-in-tests" name="disabling-deferred-functions-in-tests"></a>
#### 在测试中禁用延迟函数

在编写测试时，禁用延迟函数可能会很有用。你可以在测试中调用 `withoutDefer`，指示 Laravel 立即调用所有延迟函数：

```php tab=Pest
test('without defer', function () {
    $this->withoutDefer();

    // ...
});
```

```php tab=PHPUnit
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_without_defer(): void
    {
        $this->withoutDefer();

        // ...
    }
}
```

如果你想为某个测试用例中的所有测试禁用延迟函数，可以在基础 `TestCase` 类的 `setUp` 方法中调用 `withoutDefer` 方法：

```php
<?php

namespace Tests;

use Illuminate\Foundation\Testing\TestCase as BaseTestCase;

abstract class TestCase extends BaseTestCase
{
    protected function setUp(): void// [tl! add:start]
    {
        parent::setUp();

        $this->withoutDefer();
    }// [tl! add:end]
}
```

<a id="lottery" name="lottery"></a>
### 概率抽奖（Lottery）

Laravel 的抽奖类可用于根据一组给定的概率来执行回调。当你只想为部分传入请求执行代码时，这会特别有用：

```php
use Illuminate\Support\Lottery;

Lottery::odds(1, 20)
    ->winner(fn () => $user->won())
    ->loser(fn () => $user->lost())
    ->choose();
```

你可以将 Laravel 的抽奖类与其他 Laravel 功能结合使用。例如，你可能只希望向异常处理器报告一小部分慢查询。此外，由于该抽奖类是可调用的，我们可以将该类的实例传递给任何接受可调用对象的方法：

```php
use Carbon\CarbonInterval;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Lottery;

DB::whenQueryingForLongerThan(
    CarbonInterval::seconds(2),
    Lottery::odds(1, 100)->winner(fn () => report('Querying > 2 seconds.')),
);
```

<a id="testing-lotteries" name="testing-lotteries"></a>
#### 测试抽奖

Laravel 提供了一些简单的方法，让你可以轻松测试应用中的抽奖调用：

```php
// Lottery will always win...
Lottery::alwaysWin();

// Lottery will always lose...
Lottery::alwaysLose();

// Lottery will win then lose, and finally return to normal behavior...
Lottery::fix([true, false]);

// Lottery will return to normal behavior...
Lottery::determineResultsNormally();
```

<a id="pipeline" name="pipeline"></a>
### 管道（Pipeline）

Laravel 的 `Pipeline` 门面提供了一种便捷的方式，可将给定输入“管道化”地依次通过一系列可调用类、闭包或可调用对象，使每个类都有机会检查或修改输入，并调用管道中的下一个可调用对象：

```php
use Closure;
use App\Models\User;
use Illuminate\Support\Facades\Pipeline;

$user = Pipeline::send($user)
    ->through([
        function (User $user, Closure $next) {
            // ...

            return $next($user);
        },
        function (User $user, Closure $next) {
            // ...

            return $next($user);
        },
    ])
    ->then(fn (User $user) => $user);
```

如你所见，管道中的每个可调用类或闭包都会接收输入以及一个 `$next` 闭包。调用 `$next` 闭包将调用管道中的下一个可调用对象。正如你可能注意到的那样，这与[中间件](/php/docs/13.x/middleware)非常相似。

当管道中的最后一个可调用对象调用 `$next` 闭包时，提供给 `then` 方法的可调用对象将被调用。通常，该可调用对象只是简单地返回给定输入。为了方便起见，如果你只想在处理完成后直接返回输入，可以使用 `thenReturn` 方法。

当然，如前所述，你不仅限于向管道提供闭包，还可以提供可调用类。如果提供了类名，该类将通过 Laravel 的[服务容器](/php/docs/13.x/container)进行实例化，从而允许将依赖注入到该可调用类中：

```php
$user = Pipeline::send($user)
    ->through([
        GenerateProfilePhoto::class,
        ActivateSubscription::class,
        SendWelcomeEmail::class,
    ])
    ->thenReturn();
```

可以在管道上调用 `withinTransaction` 方法，自动将管道的所有步骤包裹在单个数据库事务中：

```php
$user = Pipeline::send($user)
    ->withinTransaction()
    ->through([
        ProcessOrder::class,
        TransferFunds::class,
        UpdateInventory::class,
    ])
    ->thenReturn();
```

<a id="sleep" name="sleep"></a>
### 休眠（Sleep）

Laravel 的 `Sleep` 类是对 PHP 原生 `sleep` 和 `usleep` 函数的轻量级封装，在提供更高可测试性的同时，还为处理时间提供了开发者友好的 API：

```php
use Illuminate\Support\Sleep;

$waiting = true;

while ($waiting) {
    Sleep::for(1)->second();

    $waiting = /* ... */;
}
```

`Sleep` 类提供了多种方法，使你能够使用不同的时间单位：

```php
// Return a value after sleeping...
$result = Sleep::for(1)->second()->then(fn () => 1 + 1);

// Sleep while a given value is true...
Sleep::for(1)->second()->while(fn () => shouldKeepSleeping());

// Pause execution for 90 seconds...
Sleep::for(1.5)->minutes();

// Pause execution for 2 seconds...
Sleep::for(2)->seconds();

// Pause execution for 500 milliseconds...
Sleep::for(500)->milliseconds();

// Pause execution for 5,000 microseconds...
Sleep::for(5000)->microseconds();

// Pause execution until a given time...
Sleep::until(now()->plus(minutes: 1));

// Alias of PHP's native "sleep" function...
Sleep::sleep(2);

// Alias of PHP's native "usleep" function...
Sleep::usleep(5000);
```

要轻松组合多个时间单位，你可以使用 `and` 方法：

```php
Sleep::for(1)->second()->and(10)->milliseconds();
```
<a id="testing-sleep" name="testing-sleep"></a>
#### 测试休眠

在测试使用了 `Sleep` 类或 PHP 原生休眠函数的代码时，测试会暂停执行。不出所料，这会显著拖慢整个测试套件的运行速度。例如，假设你正在测试以下代码：

```php
$waiting = /* ... */;

$seconds = 1;

while ($waiting) {
    Sleep::for($seconds++)->seconds();

    $waiting = /* ... */;
}
```

通常情况下，测试这段代码_至少_需要一秒钟。幸运的是，`Sleep` 类允许我们“模拟”休眠，从而让测试套件保持高速运行：

```php tab=Pest
it('waits until ready', function () {
    Sleep::fake();

    // ...
});
```

```php tab=PHPUnit
public function test_it_waits_until_ready()
{
    Sleep::fake();

    // ...
}
```

在模拟 `Sleep` 类时，实际的执行暂停会被跳过，从而使测试运行得大幅加快。

一旦模拟了 `Sleep` 类，你就可以针对预期应当发生的“休眠”进行断言。为了说明这一点，假设我们正在测试一段会暂停执行三次的代码，且每次暂停的时间递增一秒。使用 `assertSequence` 方法，我们可以在保持测试高速运行的同时，断言代码是否“休眠”了正确的时长：

```php tab=Pest
it('checks if ready three times', function () {
    Sleep::fake();

    // ...

    Sleep::assertSequence([
        Sleep::for(1)->second(),
        Sleep::for(2)->seconds(),
        Sleep::for(3)->seconds(),
    ]);
});
```

```php tab=PHPUnit
public function test_it_checks_if_ready_three_times()
{
    Sleep::fake();

    // ...

    Sleep::assertSequence([
        Sleep::for(1)->second(),
        Sleep::for(2)->seconds(),
        Sleep::for(3)->seconds(),
    ]);
}
```

当然，`Sleep` 类还提供了多种其他断言供你在测试时使用：

```php
use Carbon\CarbonInterval as Duration;
use Illuminate\Support\Sleep;

// Assert that sleep was called 3 times...
Sleep::assertSleptTimes(3);

// Assert against the duration of sleep...
Sleep::assertSlept(function (Duration $duration): bool {
    return /* ... */;
}, times: 1);

// Assert that the Sleep class was never invoked...
Sleep::assertNeverSlept();

// Assert that, even if Sleep was called, no execution paused occurred...
Sleep::assertInsomniac();
```

有时，在每次发生模拟休眠时执行特定操作会很有用。为此，你可以向 `whenFakingSleep` 方法传入一个回调函数。在下面的示例中，我们使用 Laravel 的[时间操作辅助函数](/php/docs/13.x/mocking#interacting-with-time)，在每次休眠时将时间立即推进相应的时长：

```php
use Carbon\CarbonInterval as Duration;

$this->freezeTime();

Sleep::fake();

Sleep::whenFakingSleep(function (Duration $duration) {
    // Progress time when faking sleep...
    $this->travel($duration->totalMilliseconds)->milliseconds();
});
```

由于推进时间是一个常见需求，`fake` 方法接受一个 `syncWithCarbon` 参数，用于在测试中休眠时使 Carbon 保持同步：

```php
Sleep::fake(syncWithCarbon: true);

$start = now();

Sleep::for(1)->second();

$start->diffForHumans(); // 1 second ago
```

Laravel 在内部暂停执行时都会使用 `Sleep` 类。例如，[retry](#method-retry) 辅助函数在休眠时就使用了 `Sleep` 类，从而提升了使用该辅助函数时的可测试性。

<a id="timebox" name="timebox"></a>
### Timebox

Laravel 的 `Timebox` 类可确保给定的回调始终耗时固定的时长来执行，即使其实际执行更早完成也是如此。这对于加密操作和用户认证检查尤为有用，因为攻击者可能会利用执行时间的差异来推断敏感信息。

如果实际执行时间超过了设定的固定时长，`Timebox` 不会产生任何影响。开发者需要自行选择一个足够长的固定时长，以应对最坏情况下的耗时。

call 方法接受一个闭包和以微秒为单位的时间限制，然后执行该闭包并等待直至达到时间限制：

```php
use Illuminate\Support\Timebox;

(new Timebox)->call(function ($timebox) {
    // ...
}, microseconds: 10000);
```

如果在闭包中抛出了异常，该类仍会遵循设定的延迟时间，并在延迟结束后重新抛出该异常。

<a id="uri" name="uri"></a>
### URI

Laravel 的 `Uri` 类为创建和操作 URI 提供了便捷且流畅的接口。该类封装了底层 League URI 扩展包提供的功能，并与 Laravel 的路由系统无缝集成。

你可以使用静态方法轻松创建 `Uri` 实例：

```php
use App\Http\Controllers\UserController;
use App\Http\Controllers\InvokableController;
use Illuminate\Support\Uri;

// Generate a URI instance from the given string...
$uri = Uri::of('https://example.com/path');

// Generate URI instances to paths, named routes, or controller actions...
$uri = Uri::to('/dashboard');
$uri = Uri::route('users.show', ['user' => 1]);
$uri = Uri::signedRoute('users.show', ['user' => 1]);
$uri = Uri::temporarySignedRoute('user.index', now()->plus(minutes: 5));
$uri = Uri::action([UserController::class, 'index']);
$uri = Uri::action(InvokableController::class);

// Generate a URI instance from the current request URL...
$uri = $request->uri();
```

一旦拥有了 URI 实例，你就可以流畅地对其进行修改：

```php
$uri = Uri::of('https://example.com')
    ->withScheme('http')
    ->withHost('test.com')
    ->withPort(8000)
    ->withPath('/users')
    ->withQuery(['page' => 2])
    ->withFragment('section-1');
```

<a id="inspecting-uris" name="inspecting-uris"></a>
#### 检查 URI

`Uri` 类还允许你轻松检查底层 URI 的各个组成部分：

```php
$origin = $uri->origin();
$scheme = $uri->scheme();
$authority = $uri->authority();
$host = $uri->host();
$port = $uri->port();
$path = $uri->path();
$segments = $uri->pathSegments();
$query = $uri->query();
$fragment = $uri->fragment();
```

<a id="manipulating-query-strings" name="manipulating-query-strings"></a>
#### 操作查询字符串

`Uri` 类提供了多个用于操作 URI 查询字符串的方法。`withQuery` 方法可用于将额外的查询字符串参数合并到现有的查询字符串中：

```php
$uri = $uri->withQuery(['sort' => 'name']);
```

`withQueryIfMissing` 方法可用于在给定的键尚未存在于查询字符串中时，将额外的查询字符串参数合并到现有的查询字符串中：

```php
$uri = $uri->withQueryIfMissing(['page' => 1]);
```

`replaceQuery` 方法可用于用新的查询字符串完全替换现有的查询字符串：

```php
$uri = $uri->replaceQuery(['page' => 1]);
```

`pushOntoQuery` 方法可用于将额外的参数追加到值为数组的查询字符串参数中：

```php
$uri = $uri->pushOntoQuery('filter', ['active', 'pending']);
```

`withoutQuery` 方法可用于从查询字符串中移除参数：

```php
$uri = $uri->withoutQuery(['page']);
```

<a id="generating-responses-from-uris" name="generating-responses-from-uris"></a>
#### 从 URI 生成响应

`redirect` 方法可用于生成指向给定 URI 的 `RedirectResponse` 实例：

```php
$uri = Uri::of('https://example.com');

return $uri->redirect();
```

或者，你也可以直接从路由或控制器动作中返回 `Uri` 实例，这将自动生成指向所返回 URI 的重定向响应：

```php
use Illuminate\Support\Facades\Route;
use Illuminate\Support\Uri;

Route::get('/redirect', function () {
    return Uri::to('/index')
        ->withQuery(['sort' => 'name']);
});
```
