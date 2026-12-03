# 集合

- [简介](#introduction)
    - [创建集合](#creating-collections)
    - [扩展集合](#extending-collections)
- [可用方法](#available-methods)
- [高阶消息](#higher-order-messages)
- [惰性集合](#lazy-collections)
    - [简介](#lazy-collection-introduction)
    - [创建惰性集合](#creating-lazy-collections)
    - [Enumerable 契约](#the-enumerable-contract)
    - [惰性集合方法](#lazy-collection-methods)

<a id="introduction" name="introduction"></a>
## 简介

`Illuminate\Support\Collection` 类为处理数组数据提供了一个流畅、便捷的包装器。例如，查看以下代码。我们将使用 `collect` 辅助函数从数组创建一个新的集合实例，对每个元素运行 `strtoupper` 函数，然后移除所有空元素：

```php
$collection = collect(['Taylor', 'Abigail', null])->map(function (?string $name) {
    return strtoupper($name);
})->reject(function (string $name) {
    return empty($name);
});
```

如你所见，`Collection` 类允许你链式调用其方法，从而流畅地对底层数组执行映射和归约操作。通常情况下，集合是不可变的，这意味着每个 `Collection` 方法都会返回一个全新的 `Collection` 实例。

<a id="creating-collections" name="creating-collections"></a>
### 创建集合

如上所述，`collect` 辅助函数会为给定数组返回一个新的 `Illuminate\Support\Collection` 实例。因此，创建一个集合非常简单：

```php
$collection = collect([1, 2, 3]);
```

你也可以使用 [make](#method-make) 和 [fromJson](#method-fromjson) 方法来创建集合。

> [!NOTE]
> [Eloquent](/php/docs/13.x/eloquent) 查询的结果始终作为 `Collection` 实例返回。

<a id="extending-collections" name="extending-collections"></a>
### 扩展集合

集合支持“宏”（macroable），这使你可以在运行时向 `Collection` 类添加额外的方法。`Illuminate\Support\Collection` 类的 `macro` 方法接受一个闭包，该闭包将在调用你的宏时执行。宏闭包可以通过 `$this` 访问集合的其他方法，就像它是集合类的真实方法一样。例如，以下代码向 `Collection` 类添加了一个 `toUpper` 方法：

```php
use Illuminate\Support\Collection;
use Illuminate\Support\Str;

Collection::macro('toUpper', function () {
    return $this->map(function (string $value) {
        return Str::upper($value);
    });
});

$collection = collect(['first', 'second']);

$upper = $collection->toUpper();

// ['FIRST', 'SECOND']
```

通常，你应该在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中声明集合宏。

<a id="macro-arguments" name="macro-arguments"></a>
#### 宏参数

如有必要，你可以定义接受额外参数的宏：

```php
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\Lang;

Collection::macro('toLocale', function (string $locale) {
    return $this->map(function (string $value) use ($locale) {
        return Lang::get($value, [], $locale);
    });
});

$collection = collect(['first', 'second']);

$translated = $collection->toLocale('es');

// ['primero', 'segundo'];
```

<a id="available-methods" name="available-methods"></a>
## 可用方法

在集合文档剩余的大部分内容中，我们将逐一介绍 `Collection` 类上的每个可用方法。请记住，所有这些方法都可以链式调用，以流畅地操作底层数组。此外，几乎每个方法都会返回一个新的 `Collection` 实例，从而在需要时保留集合的原始副本：

<div class="collection-method-list" markdown="1">

[after](#method-after)
[all](#method-all)
[average](#method-average)
[avg](#method-avg)
[before](#method-before)
[chunk](#method-chunk)
[chunkBy](#method-chunkby)
[chunkWhile](#method-chunkwhile)
[collapse](#method-collapse)
[collapseWithKeys](#method-collapsewithkeys)
[collect](#method-collect)
[combine](#method-combine)
[concat](#method-concat)
[contains](#method-contains)
[containsStrict](#method-containsstrict)
[count](#method-count)
[countBy](#method-countBy)
[crossJoin](#method-crossjoin)
[dd](#method-dd)
[diff](#method-diff)
[diffAssoc](#method-diffassoc)
[diffAssocUsing](#method-diffassocusing)
[diffKeys](#method-diffkeys)
[doesntContain](#method-doesntcontain)
[doesntContainStrict](#method-doesntcontainstrict)
[dot](#method-dot)
[dump](#method-dump)
[duplicates](#method-duplicates)
[duplicatesStrict](#method-duplicatesstrict)
[each](#method-each)
[eachSpread](#method-eachspread)
[ensure](#method-ensure)
[every](#method-every)
[except](#method-except)
[filter](#method-filter)
[first](#method-first)
[firstOrFail](#method-first-or-fail)
[firstWhere](#method-first-where)
[flatMap](#method-flatmap)
[flatten](#method-flatten)
[flip](#method-flip)
[forget](#method-forget)
[forPage](#method-forpage)
[fromJson](#method-fromjson)
[get](#method-get)
[groupBy](#method-groupby)
[has](#method-has)
[hasAny](#method-hasany)
[hasMany](#method-hasmany)
[hasSole](#method-hassole)
[implode](#method-implode)
[intersect](#method-intersect)
[intersectUsing](#method-intersectusing)
[intersectAssoc](#method-intersectAssoc)
[intersectAssocUsing](#method-intersectassocusing)
[intersectByKeys](#method-intersectbykeys)
[isEmpty](#method-isempty)
[isNotEmpty](#method-isnotempty)
[join](#method-join)
[keyBy](#method-keyby)
[keys](#method-keys)
[last](#method-last)
[lazy](#method-lazy)
[macro](#method-macro)
[make](#method-make)
[map](#method-map)
[mapInto](#method-mapinto)
[mapSpread](#method-mapspread)
[mapToGroups](#method-maptogroups)
[mapWithKeys](#method-mapwithkeys)
[max](#method-max)
[median](#method-median)
[merge](#method-merge)
[mergeRecursive](#method-mergerecursive)
[min](#method-min)
[mode](#method-mode)
[multiply](#method-multiply)
[nth](#method-nth)
[only](#method-only)
[pad](#method-pad)
[partition](#method-partition)
[percentage](#method-percentage)
[pipe](#method-pipe)
[pipeInto](#method-pipeinto)
[pipeThrough](#method-pipethrough)
[pluck](#method-pluck)
[pop](#method-pop)
[prepend](#method-prepend)
[pull](#method-pull)
[push](#method-push)
[put](#method-put)
[random](#method-random)
[range](#method-range)
[reduce](#method-reduce)
[reduceInto](#method-reduce-into)
[reduceSpread](#method-reduce-spread)
[reject](#method-reject)
[replace](#method-replace)
[replaceRecursive](#method-replacerecursive)
[reverse](#method-reverse)
[search](#method-search)
[select](#method-select)
[shift](#method-shift)
[shuffle](#method-shuffle)
[skip](#method-skip)
[skipUntil](#method-skipuntil)
[skipWhile](#method-skipwhile)
[slice](#method-slice)
[sliding](#method-sliding)
[sole](#method-sole)
[some](#method-some)
[sort](#method-sort)
[sortBy](#method-sortby)
[sortByDesc](#method-sortbydesc)
[sortDesc](#method-sortdesc)
[sortKeys](#method-sortkeys)
[sortKeysDesc](#method-sortkeysdesc)
[sortKeysUsing](#method-sortkeysusing)
[splice](#method-splice)
[split](#method-split)
[splitIn](#method-splitin)
[sum](#method-sum)
[take](#method-take)
[takeUntil](#method-takeuntil)
[takeWhile](#method-takewhile)
[tap](#method-tap)
[times](#method-times)
[toArray](#method-toarray)
[toJson](#method-tojson)
[toPrettyJson](#method-to-pretty-json)
[transform](#method-transform)
[undot](#method-undot)
[union](#method-union)
[unique](#method-unique)
[uniqueStrict](#method-uniquestrict)
[unless](#method-unless)
[unlessEmpty](#method-unlessempty)
[unlessNotEmpty](#method-unlessnotempty)
[unwrap](#method-unwrap)
[value](#method-value)
[values](#method-values)
[when](#method-when)
[whenEmpty](#method-whenempty)
[whenNotEmpty](#method-whennotempty)
[where](#method-where)
[whereStrict](#method-wherestrict)
[whereBetween](#method-wherebetween)
[whereIn](#method-wherein)
[whereInStrict](#method-whereinstrict)
[whereInstanceOf](#method-whereinstanceof)
[whereNotBetween](#method-wherenotbetween)
[whereNotIn](#method-wherenotin)
[whereNotInStrict](#method-wherenotinstrict)
[whereNotNull](#method-wherenotnull)
[whereNull](#method-wherenull)
[wrap](#method-wrap)
[zip](#method-zip)

</div>

<a id="method-listing" name="method-listing"></a>
## 方法列表

<a id="method-after" name="method-after"></a>
#### `after()`

`after` 方法返回给定项之后的项。如果未找到给定项或该项为最后一项，则返回 `null`：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->after(3);

// 4

$collection->after(5);

// null
```

该方法使用“宽松”比较来搜索给定项，这意味着包含整数值的字符串将被视为等于相同值的整数。若要使用“严格”比较，你可以向该方法提供 `strict` 参数：

```php
collect([2, 4, 6, 8])->after('4', strict: true);

// null
```

或者，你也可以提供自己的闭包，以搜索第一个通过给定真值测试的项：

```php
collect([2, 4, 6, 8])->after(function (int $item, int $key) {
    return $item > 5;
});

// 8
```

<a id="method-all" name="method-all"></a>
#### `all()`

`all` 方法返回由集合表示的底层数组：

```php
collect([1, 2, 3])->all();

// [1, 2, 3]
```

<a id="method-average" name="method-average"></a>
#### `average()`

[avg](#method-avg) 方法的别名。

<a id="method-avg" name="method-avg"></a>
#### `avg()`

`avg` 方法返回给定键的[平均值](https://en.wikipedia.org/wiki/Average)：

```php
$average = collect([
    ['foo' => 10],
    ['foo' => 10],
    ['foo' => 20],
    ['foo' => 40]
])->avg('foo');

// 20

$average = collect([1, 1, 2, 4])->avg();

// 2
```

<a id="method-before" name="method-before"></a>
#### `before()`

`before` 方法与 [after](#method-after) 方法相反。它返回给定项之前的项。如果未找到给定项或该项为第一项，则返回 `null`：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->before(3);

// 2

$collection->before(1);

// null

collect([2, 4, 6, 8])->before('4', strict: true);

// null

collect([2, 4, 6, 8])->before(function (int $item, int $key) {
    return $item > 5;
});

// 4
```

<a id="method-chunk" name="method-chunk"></a>
#### `chunk()`

`chunk` 方法将集合拆分为多个指定大小的较小集合：

```php
$collection = collect([1, 2, 3, 4, 5, 6, 7]);

$chunks = $collection->chunk(4);

$chunks->all();

// [[1, 2, 3, 4], [5, 6, 7]]
```

此方法在[视图](/php/docs/13.x/views)中使用诸如 [Bootstrap](https://getbootstrap.com/docs/5.3/layout/grid/) 等网格系统时尤为有用。例如，假设你有一个要在网格中显示的 [Eloquent](/php/docs/13.x/eloquent) 模型集合：

```blade
@foreach ($products->chunk(3) as $chunk)
    <div class="row">
        @foreach ($chunk as $product)
            <div class="col-xs-4">{{ $product->name }}</div>
        @endforeach
    </div>
@endforeach
```

<a id="method-chunkby" name="method-chunkby"></a>
#### `chunkBy()`

`chunkBy` 方法通过将给定键或回调具有相同值的相邻项分组，将集合拆分为多个较小的集合。例如，你可以将共享同一父级的相邻产品分组：

```php
$chunks = $products->chunkBy('parent');
```

与 `groupBy` 方法不同，值相同但不相邻的项会被放入不同的分块中：

```php
$collection = collect([1, 1, 2, 2, 1]);

$chunks = $collection->chunkBy(fn (int $value) => $value);

$chunks->all();

// [[1, 1], [2, 2], [1]]
```

<a id="method-chunkwhile" name="method-chunkwhile"></a>
#### `chunkWhile()`

`chunkWhile` 方法根据给定回调的求值结果将集合拆分为多个较小的集合。传递给闭包的 `$chunk` 变量可用于检查上一个元素：

```php
$collection = collect(str_split('AABBCCCD'));

$chunks = $collection->chunkWhile(function (string $value, int $key, Collection $chunk) {
    return $value === $chunk->last();
});

$chunks->all();

// [['A', 'A'], ['B', 'B'], ['C', 'C', 'C'], ['D']]
```

<a id="method-collapse" name="method-collapse"></a>
#### `collapse()`

`collapse` 方法将由数组或集合组成的集合折叠为单个一维集合：

```php
$collection = collect([
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9],
]);

$collapsed = $collection->collapse();

$collapsed->all();

// [1, 2, 3, 4, 5, 6, 7, 8, 9]
```

<a id="method-collapsewithkeys" name="method-collapsewithkeys"></a>
#### `collapseWithKeys()`

`collapseWithKeys` 方法将由数组或集合组成的集合展平为单个集合，同时完整保留原始键名。如果集合本身已经是一维的，它将返回一个空集合：

```php
$collection = collect([
    ['first'  => collect([1, 2, 3])],
    ['second' => [4, 5, 6]],
    ['third'  => collect([7, 8, 9])]
]);

$collapsed = $collection->collapseWithKeys();

$collapsed->all();

// [
//     'first'  => [1, 2, 3],
//     'second' => [4, 5, 6],
//     'third'  => [7, 8, 9],
// ]
```
<a id="method-collect" name="method-collect"></a>
#### `collect()`

`collect` 方法会返回一个包含当前集合中元素的新 `Collection` 实例：

```php
$collectionA = collect([1, 2, 3]);

$collectionB = $collectionA->collect();

$collectionB->all();

// [1, 2, 3]
```

`collect` 方法主要用于将[惰性集合](#lazy-collections)转换为标准的 `Collection` 实例：

```php
$lazyCollection = LazyCollection::make(function () {
    yield 1;
    yield 2;
    yield 3;
});

$collection = $lazyCollection->collect();

$collection::class;

// 'Illuminate\Support\Collection'

$collection->all();

// [1, 2, 3]
```

> [!NOTE]
> 当你持有一个 `Enumerable` 实例且需要一个非惰性的集合实例时，`collect` 方法尤其有用。由于 `collect()` 是 `Enumerable` 契约的一部分，你可以安全地使用它来获取一个 `Collection` 实例。

<a id="method-combine" name="method-combine"></a>
#### `combine()`

`combine` 方法将当前集合的值作为键，与另一个数组或集合的值进行合并：

```php
$collection = collect(['name', 'age']);

$combined = $collection->combine(['George', 29]);

$combined->all();

// ['name' => 'George', 'age' => 29]
```

<a id="method-concat" name="method-concat"></a>
#### `concat()`

`concat` 方法将给定数组或集合的值追加到另一个集合的末尾：

```php
$collection = collect(['John Doe']);

$concatenated = $collection->concat(['Jane Doe'])->concat(['name' => 'Johnny Doe']);

$concatenated->all();

// ['John Doe', 'Jane Doe', 'Johnny Doe']
```

`concat` 方法会对追加到原集合中的元素重新建立数字索引键。若要在关联集合中保留原有的键，请参阅 [merge](#method-merge) 方法。

<a id="method-contains" name="method-contains"></a>
#### `contains()`

`contains` 方法用于判断集合是否包含给定的元素。你可以向 `contains` 方法传入一个闭包，以判断集合中是否存在满足给定真值测试的元素：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->contains(function (int $value, int $key) {
    return $value > 5;
});

// false
```

或者，你也可以向 `contains` 方法传入一个字符串，以判断集合是否包含给定的元素值：

```php
$collection = collect(['name' => 'Desk', 'price' => 100]);

$collection->contains('Desk');

// true

$collection->contains('New York');

// false
```

你还可以向 `contains` 方法传入一个键 / 值对，以判断集合中是否存在给定的键值对：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 100],
]);

$collection->contains('product', 'Bookcase');

// false
```

`contains` 方法在检查元素值时使用「松散」比较，这意味着包含整数值的字符串会被视为等于相同值的整数。如需使用「严格」比较进行过滤，请使用 [containsStrict](#method-containsstrict) 方法。

如需执行与 `contains` 相反的判断，请参阅 [doesntContain](#method-doesntcontain) 方法。

<a id="method-containsstrict" name="method-containsstrict"></a>
#### `containsStrict()`

此方法与 [contains](#method-contains) 方法具有相同的签名；不过，所有值都会使用「严格」比较进行对比。

> [!NOTE]
> 在使用 [Eloquent 集合](/php/docs/13.x/eloquent-collections#method-contains)时，此方法的行为会有所修改。

<a id="method-count" name="method-count"></a>
#### `count()`

`count` 方法返回集合中元素的总数：

```php
$collection = collect([1, 2, 3, 4]);

$collection->count();

// 4
```

<a id="method-countBy" name="method-countBy"></a>
#### `countBy()`

`countBy` 方法统计集合中值出现的次数。默认情况下，该方法会统计每个元素的出现次数，使你能够统计集合中特定「类型」元素的数量：

```php
$collection = collect([1, 2, 2, 2, 3]);

$counted = $collection->countBy();

$counted->all();

// [1 => 1, 2 => 3, 3 => 1]
```

你可以向 `countBy` 方法传入一个闭包，以便按自定义值统计所有元素：

```php
$collection = collect(['alice@gmail.com', 'bob@yahoo.com', 'carlos@gmail.com']);

$counted = $collection->countBy(function (string $email) {
    return substr(strrchr($email, '@'), 1);
});

$counted->all();

// ['gmail.com' => 2, 'yahoo.com' => 1]
```

<a id="method-crossjoin" name="method-crossjoin"></a>
#### `crossJoin()`

`crossJoin` 方法将集合的值与给定的数组或集合进行交叉连接，返回包含所有可能组合的笛卡尔积：

```php
$collection = collect([1, 2]);

$matrix = $collection->crossJoin(['a', 'b']);

$matrix->all();

/*
    [
        [1, 'a'],
        [1, 'b'],
        [2, 'a'],
        [2, 'b'],
    ]
*/

$collection = collect([1, 2]);

$matrix = $collection->crossJoin(['a', 'b'], ['I', 'II']);

$matrix->all();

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

<a id="method-dd" name="method-dd"></a>
#### `dd()`

`dd` 方法会打印集合中的元素并终止脚本执行：

```php
$collection = collect(['John Doe', 'Jane Doe']);

$collection->dd();

/*
    array:2 [
        0 => "John Doe"
        1 => "Jane Doe"
    ]
*/
```

如果你不想终止脚本执行，请改用 [dump](#method-dump) 方法。

<a id="method-diff" name="method-diff"></a>
#### `diff()`

`diff` 方法根据集合的值将其与另一个集合或原生 PHP `array` 进行比较。此方法将返回原集合中存在但给定集合中不存在的值：

```php
$collection = collect([1, 2, 3, 4, 5]);

$diff = $collection->diff([2, 4, 6, 8]);

$diff->all();

// [1, 3, 5]
```

> [!NOTE]
> 在使用 [Eloquent 集合](/php/docs/13.x/eloquent-collections#method-diff)时，此方法的行为会有所修改。

<a id="method-diffassoc" name="method-diffassoc"></a>
#### `diffAssoc()`

`diffAssoc` 方法根据集合的键和值将其与另一个集合或原生 PHP `array` 进行比较。此方法将返回原集合中存在但给定集合中不存在的键 / 值对：

```php
$collection = collect([
    'color' => 'orange',
    'type' => 'fruit',
    'remain' => 6,
]);

$diff = $collection->diffAssoc([
    'color' => 'yellow',
    'type' => 'fruit',
    'remain' => 3,
    'used' => 6,
]);

$diff->all();

// ['color' => 'orange', 'remain' => 6]
```

<a id="method-diffassocusing" name="method-diffassocusing"></a>
#### `diffAssocUsing()`

与 `diffAssoc` 不同，`diffAssocUsing` 接受一个用户提供的回调函数用于索引比较：

```php
$collection = collect([
    'color' => 'orange',
    'type' => 'fruit',
    'remain' => 6,
]);

$diff = $collection->diffAssocUsing([
    'Color' => 'yellow',
    'Type' => 'fruit',
    'Remain' => 3,
], 'strnatcasecmp');

$diff->all();

// ['color' => 'orange', 'remain' => 6]
```

该回调函数必须是一个返回小于、等于或大于零的整数的比较函数。有关更多信息，请参阅 `diffAssocUsing` 方法内部使用的 PHP 函数 [array_diff_uassoc](https://www.php.net/array_diff_uassoc#refsect1-function.array-diff-uassoc-parameters) 的 PHP 文档。

<a id="method-diffkeys" name="method-diffkeys"></a>
#### `diffKeys()`

`diffKeys` 方法根据集合的键将其与另一个集合或原生 PHP `array` 进行比较。此方法将返回原集合中存在但给定集合中不存在的键 / 值对：

```php
$collection = collect([
    'one' => 10,
    'two' => 20,
    'three' => 30,
    'four' => 40,
    'five' => 50,
]);

$diff = $collection->diffKeys([
    'two' => 2,
    'four' => 4,
    'six' => 6,
    'eight' => 8,
]);

$diff->all();

// ['one' => 10, 'three' => 30, 'five' => 50]
```

<a id="method-doesntcontain" name="method-doesntcontain"></a>
#### `doesntContain()`

`doesntContain` 方法用于判断集合是否不包含给定的元素。你可以向 `doesntContain` 方法传入一个闭包，以判断集合中是否不存在满足给定真值测试的元素：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->doesntContain(function (int $value, int $key) {
    return $value < 5;
});

// false
```

或者，你也可以向 `doesntContain` 方法传入一个字符串，以判断集合是否不包含给定的元素值：

```php
$collection = collect(['name' => 'Desk', 'price' => 100]);

$collection->doesntContain('Table');

// true

$collection->doesntContain('Desk');

// false
```

你还可以向 `doesntContain` 方法传入一个键 / 值对，以判断集合中是否不存在给定的键值对：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 100],
]);

$collection->doesntContain('product', 'Bookcase');

// true
```

`doesntContain` 方法在检查元素值时使用「松散」比较，这意味着包含整数值的字符串会被视为等于相同值的整数。

<a id="method-doesntcontainstrict" name="method-doesntcontainstrict"></a>
#### `doesntContainStrict()`

此方法与 [doesntContain](#method-doesntcontain) 方法具有相同的签名；不过，所有值都会使用「严格」比较进行对比。

<a id="method-dot" name="method-dot"></a>
#### `dot()`

`dot` 方法将多维集合扁平化为一维集合，并使用「点」记法来表示层级深度：

```php
$collection = collect(['products' => ['desk' => ['price' => 100]]]);

$flattened = $collection->dot();

$flattened->all();

// ['products.desk.price' => 100]
```

<a id="method-dump" name="method-dump"></a>
#### `dump()`

`dump` 方法用于打印集合中的元素：

```php
$collection = collect(['John Doe', 'Jane Doe']);

$collection->dump();

/*
    array:2 [
        0 => "John Doe"
        1 => "Jane Doe"
    ]
*/
```

如果你想在打印集合后终止脚本执行，请改用 [dd](#method-dd) 方法。

<a id="method-duplicates" name="method-duplicates"></a>
#### `duplicates()`

`duplicates` 方法用于检索并返回集合中的重复值：

```php
$collection = collect(['a', 'b', 'a', 'c', 'b']);

$collection->duplicates();

// [2 => 'a', 4 => 'b']
```

如果集合中包含数组或对象，你可以传入要检查重复值的属性键名：

```php
$employees = collect([
    ['email' => 'abigail@example.com', 'position' => 'Developer'],
    ['email' => 'james@example.com', 'position' => 'Designer'],
    ['email' => 'victoria@example.com', 'position' => 'Developer'],
]);

$employees->duplicates('position');

// [2 => 'Developer']
```

<a id="method-duplicatesstrict" name="method-duplicatesstrict"></a>
#### `duplicatesStrict()`

此方法与 [duplicates](#method-duplicates) 方法具有相同的签名；不过，所有值都会使用「严格」比较进行对比。

<a id="method-each" name="method-each"></a>
#### `each()`

`each` 方法遍历集合中的元素，并将每个元素传入一个闭包：

```php
$collection = collect([1, 2, 3, 4]);

$collection->each(function (int $item, int $key) {
    // ...
});
```

如果你想提前停止遍历元素，可以从闭包中返回 `false`：

```php
$collection->each(function (int $item, int $key) {
    if (/* condition */) {
        return false;
    }
});
```

<a id="method-eachspread" name="method-eachspread"></a>
#### `eachSpread()`

`eachSpread` 方法遍历集合中的元素，并将每个嵌套元素的值依次传入给定的回调函数：

```php
$collection = collect([['John Doe', 35], ['Jane Doe', 33]]);

$collection->eachSpread(function (string $name, int $age) {
    // ...
});
```

你可以通过从回调函数中返回 `false` 来停止遍历元素：

```php
$collection->eachSpread(function (string $name, int $age) {
    return false;
});
```

<a id="method-ensure" name="method-ensure"></a>
#### `ensure()`

`ensure` 方法可用于验证集合中的所有元素是否均属于给定类型或类型列表。否则，将抛出 `UnexpectedValueException` 异常：

```php
return $collection->ensure(User::class);

return $collection->ensure([User::class, Customer::class]);
```

也可以指定原始类型，例如 `string`、`int`、`float`、`bool` 和 `array`：

```php
return $collection->ensure('int');
```

> [!WARNING]
> `ensure` 方法无法保证之后不会向集合中添加其他类型的元素。

<a id="method-every" name="method-every"></a>
#### `every()`

`every` 方法可用于验证集合中的所有元素是否都能通过给定的真值测试：

```php
collect([1, 2, 3, 4])->every(function (int $value, int $key) {
    return $value > 2;
});

// false
```

如果集合为空，`every` 方法将返回 true：

```php
$collection = collect([]);

$collection->every(function (int $value, int $key) {
    return $value > 2;
});

// true
```

<a id="method-except" name="method-except"></a>
#### `except()`

`except` 方法返回集合中除具有指定键以外的所有元素：

```php
$collection = collect(['product_id' => 1, 'price' => 100, 'discount' => false]);

$filtered = $collection->except(['price', 'discount']);

$filtered->all();

// ['product_id' => 1]
```

如需执行与 `except` 相反的操作，请参阅 [only](#method-only) 方法。

> [!NOTE]
> 在使用 [Eloquent 集合](/php/docs/13.x/eloquent-collections#method-except)时，此方法的行为会有所修改。

<a id="method-filter" name="method-filter"></a>
#### `filter()`

`filter` 方法使用给定的回调函数过滤集合，仅保留通过给定真值测试的元素：

```php
$collection = collect([1, 2, 3, 4]);

$filtered = $collection->filter(function (int $value, int $key) {
    return $value > 2;
});

$filtered->all();

// [3, 4]
```

如果未提供回调函数，集合中所有等价于 `false` 的条目都将被移除：

```php
$collection = collect([1, 2, 3, null, false, '', 0, []]);

$collection->filter()->all();

// [1, 2, 3]
```

如需执行与 `filter` 相反的操作，请参阅 [reject](#method-reject) 方法。

<a id="method-first" name="method-first"></a>
#### `first()`

`first` 方法返回集合中第一个通过给定真值测试的元素：

```php
collect([1, 2, 3, 4])->first(function (int $value, int $key) {
    return $value > 2;
});

// 3
```

你也可以不传任何参数调用 `first` 方法，以获取集合中的第一个元素。如果集合为空，则返回 `null`：

```php
collect([1, 2, 3, 4])->first();

// 1
```

<a id="method-first-or-fail" name="method-first-or-fail"></a>
#### `firstOrFail()`

`firstOrFail` 方法与 `first` 方法完全相同；不过，如果未找到结果，则会抛出 `Illuminate\Support\ItemNotFoundException` 异常：

```php
collect([1, 2, 3, 4])->firstOrFail(function (int $value, int $key) {
    return $value > 5;
});

// Throws ItemNotFoundException...
```

你也可以不传任何参数调用 `firstOrFail` 方法，以获取集合中的第一个元素。如果集合为空，则会抛出 `Illuminate\Support\ItemNotFoundException` 异常：

```php
collect([])->firstOrFail();

// Throws ItemNotFoundException...
```

<a id="method-first-where" name="method-first-where"></a>
#### `firstWhere()`

`firstWhere` 方法返回集合中第一个匹配给定键 / 值对的元素：

```php
$collection = collect([
    ['name' => 'Regena', 'age' => null],
    ['name' => 'Linda', 'age' => 14],
    ['name' => 'Diego', 'age' => 23],
    ['name' => 'Linda', 'age' => 84],
]);

$collection->firstWhere('name', 'Linda');

// ['name' => 'Linda', 'age' => 14]
```

你还可以向 `firstWhere` 方法传入一个比较运算符来调用它：

```php
$collection->firstWhere('age', '>=', 18);

// ['name' => 'Diego', 'age' => 23]
```

与 [where](#method-where) 方法一样，你可以向 `firstWhere` 方法传入一个参数。在这种情况下，`firstWhere` 方法将返回给定键对应的值为「真值（truthy）」的第一个元素：

```php
$collection->firstWhere('age');

// ['name' => 'Linda', 'age' => 14]
```
<a id="method-flatmap" name="method-flatmap"></a>
#### `flatMap()`

`flatMap` 方法遍历集合并将每个值传递给给定的闭包。闭包可以自由修改元素并返回它，从而形成一个包含已修改元素的新集合。然后，该数组会被扁平化一层：

```php
$collection = collect([
    ['name' => 'Sally'],
    ['school' => 'Arkansas'],
    ['age' => 28]
]);

$flattened = $collection->flatMap(function (array $values) {
    return array_map('strtoupper', $values);
});

$flattened->all();

// ['name' => 'SALLY', 'school' => 'ARKANSAS', 'age' => '28'];
```

<a id="method-flatten" name="method-flatten"></a>
#### `flatten()`

`flatten` 方法将多维集合扁平化为一维集合：

```php
$collection = collect([
    'name' => 'Taylor',
    'languages' => [
        'PHP', 'JavaScript'
    ]
]);

$flattened = $collection->flatten();

$flattened->all();

// ['Taylor', 'PHP', 'JavaScript'];
```

如有需要，你可以向 `flatten` 方法传递一个“深度（depth）”参数：

```php
$collection = collect([
    'Apple' => [
        [
            'name' => 'iPhone 6S',
            'brand' => 'Apple'
        ],
    ],
    'Samsung' => [
        [
            'name' => 'Galaxy S7',
            'brand' => 'Samsung'
        ],
    ],
]);

$products = $collection->flatten(1);

$products->values()->all();

/*
    [
        ['name' => 'iPhone 6S', 'brand' => 'Apple'],
        ['name' => 'Galaxy S7', 'brand' => 'Samsung'],
    ]
*/
```

在此示例中，如果调用 `flatten` 时未提供深度参数，嵌套数组也会被扁平化，从而得到 `['iPhone 6S', 'Apple', 'Galaxy S7', 'Samsung']`。提供深度参数可以让你指定嵌套数组需要被扁平化的层数。

<a id="method-flip" name="method-flip"></a>
#### `flip()`

`flip` 方法将集合的键与其对应的值互换：

```php
$collection = collect(['name' => 'Taylor', 'framework' => 'Laravel']);

$flipped = $collection->flip();

$flipped->all();

// ['Taylor' => 'name', 'Laravel' => 'framework']
```

<a id="method-forget" name="method-forget"></a>
#### `forget()`

`forget` 方法通过键从集合中移除一个元素：

```php
$collection = collect(['name' => 'Taylor', 'framework' => 'Laravel']);

// Forget a single key...
$collection->forget('name');

// ['framework' => 'Laravel']

// Forget multiple keys...
$collection->forget(['name', 'framework']);

// []
```

> [!WARNING]
> 与大多数其他集合方法不同，`forget` 不会返回修改后的新集合；它会直接修改并返回调用它的集合。

<a id="method-forpage" name="method-forpage"></a>
#### `forPage()`

`forPage` 方法返回一个包含指定页码上应有元素的新集合。该方法接受页码作为第一个参数，以及每页显示的元素数量作为第二个参数：

```php
$collection = collect([1, 2, 3, 4, 5, 6, 7, 8, 9]);

$chunk = $collection->forPage(2, 3);

$chunk->all();

// [4, 5, 6]
```

<a id="method-fromjson" name="method-fromjson"></a>
#### `fromJson()`

静态方法 `fromJson` 使用 PHP 的 `json_decode` 函数解码给定的 JSON 字符串，从而创建一个新的集合实例：

```php
use Illuminate\Support\Collection;

$json = json_encode([
    'name' => 'Taylor Otwell',
    'role' => 'Developer',
    'status' => 'Active',
]);

$collection = Collection::fromJson($json);
```

<a id="method-get" name="method-get"></a>
#### `get()`

`get` 方法返回给定键对应的元素。如果该键不存在，则返回 `null`：

```php
$collection = collect(['name' => 'Taylor', 'framework' => 'Laravel']);

$value = $collection->get('name');

// Taylor
```

你可以选择性地将默认值作为第二个参数传入：

```php
$collection = collect(['name' => 'Taylor', 'framework' => 'Laravel']);

$value = $collection->get('age', 34);

// 34
```

你甚至可以传递一个回调函数作为该方法的默认值。如果指定的键不存在，则会返回该回调函数的结果：

```php
$collection->get('email', function () {
    return 'taylor@example.com';
});

// taylor@example.com
```

<a id="method-groupby" name="method-groupby"></a>
#### `groupBy()`

`groupBy` 方法根据给定的键对集合元素进行分组：

```php
$collection = collect([
    ['account_id' => 'account-x10', 'product' => 'Chair'],
    ['account_id' => 'account-x10', 'product' => 'Bookcase'],
    ['account_id' => 'account-x11', 'product' => 'Desk'],
]);

$grouped = $collection->groupBy('account_id');

$grouped->all();

/*
    [
        'account-x10' => [
            ['account_id' => 'account-x10', 'product' => 'Chair'],
            ['account_id' => 'account-x10', 'product' => 'Bookcase'],
        ],
        'account-x11' => [
            ['account_id' => 'account-x11', 'product' => 'Desk'],
        ],
    ]
*/
```

除了传递字符串 `key` 外，你还可以传递一个回调函数。该回调函数应返回你希望用来作为分组键的值：

```php
$grouped = $collection->groupBy(function (array $item, int $key) {
    return substr($item['account_id'], -3);
});

$grouped->all();

/*
    [
        'x10' => [
            ['account_id' => 'account-x10', 'product' => 'Chair'],
            ['account_id' => 'account-x10', 'product' => 'Bookcase'],
        ],
        'x11' => [
            ['account_id' => 'account-x11', 'product' => 'Desk'],
        ],
    ]
*/
```

可以通过数组传递多个分组条件。每个数组元素将应用于多维数组中的对应层级：

```php
$data = new Collection([
    10 => ['user' => 1, 'skill' => 1, 'roles' => ['Role_1', 'Role_3']],
    20 => ['user' => 2, 'skill' => 1, 'roles' => ['Role_1', 'Role_2']],
    30 => ['user' => 3, 'skill' => 2, 'roles' => ['Role_1']],
    40 => ['user' => 4, 'skill' => 2, 'roles' => ['Role_2']],
]);

$result = $data->groupBy(['skill', function (array $item) {
    return $item['roles'];
}], preserveKeys: true);

/*
[
    1 => [
        'Role_1' => [
            10 => ['user' => 1, 'skill' => 1, 'roles' => ['Role_1', 'Role_3']],
            20 => ['user' => 2, 'skill' => 1, 'roles' => ['Role_1', 'Role_2']],
        ],
        'Role_3' => [
            10 => ['user' => 1, 'skill' => 1, 'roles' => ['Role_1', 'Role_3']],
        ],
        'Role_2' => [
            20 => ['user' => 2, 'skill' => 1, 'roles' => ['Role_1', 'Role_2']],
        ],
    ],
    2 => [
        'Role_1' => [
            30 => ['user' => 3, 'skill' => 2, 'roles' => ['Role_1']],
        ],
        'Role_2' => [
            40 => ['user' => 4, 'skill' => 2, 'roles' => ['Role_2']],
        ],
    ],
];
*/
```

<a id="method-has" name="method-has"></a>
#### `has()`

`has` 方法判断集合中是否存在给定的键：

```php
$collection = collect(['account_id' => 1, 'product' => 'Desk', 'amount' => 5]);

$collection->has('product');

// true

$collection->has(['product', 'amount']);

// true

$collection->has(['amount', 'price']);

// false
```

<a id="method-hasany" name="method-hasany"></a>
#### `hasAny()`

`hasAny` 方法判断集合中是否存在给定的任意一个键：

```php
$collection = collect(['account_id' => 1, 'product' => 'Desk', 'amount' => 5]);

$collection->hasAny(['product', 'price']);

// true

$collection->hasAny(['name', 'price']);

// false
```

<a id="method-hasmany" name="method-hasmany"></a>
#### `hasMany()`

`hasMany` 方法判断集合中是否包含多个元素：

```php
collect([])->hasMany();

// false

collect(['1'])->hasMany();

// false

collect([1, 2, 3])->hasMany();

// true

collect([
    ['age' => 2],
    ['age' => 3],
])->hasMany(fn ($item) => $item['age'] === 2);

// false
```

<a id="method-hassole" name="method-hassole"></a>
#### `hasSole()`

`hasSole` 方法判断集合中是否仅包含单个元素，并可选择性地匹配给定条件：

```php
collect([])->hasSole();

// false

collect(['1'])->hasSole();

// true

collect([1, 2, 3])->hasSole(fn (int $item) => $item === 2);

// true
```

<a id="method-implode" name="method-implode"></a>
#### `implode()`

`implode` 方法将集合中的元素连接起来。它的参数取决于集合中元素的类型。如果集合包含数组或对象，你应该传入希望连接的属性键，以及希望放置在值之间的“连接符（glue）”字符串：

```php
$collection = collect([
    ['account_id' => 1, 'product' => 'Desk'],
    ['account_id' => 2, 'product' => 'Chair'],
]);

$collection->implode('product', ', ');

// 'Desk, Chair'
```

如果集合包含简单的字符串或数值，你只需将“连接符（glue）”作为唯一参数传入该方法：

```php
collect([1, 2, 3, 4, 5])->implode('-');

// '1-2-3-4-5'
```

如果你想格式化要连接的值，可以向 `implode` 方法传递一个闭包：

```php
$collection->implode(function (array $item, int $key) {
    return strtoupper($item['product']);
}, ', ');

// 'DESK, CHAIR'
```

<a id="method-intersect" name="method-intersect"></a>
#### `intersect()`

`intersect` 方法从原集合中移除所有未出现在给定数组或集合中的值。结果集合将保留原集合的键：

```php
$collection = collect(['Desk', 'Sofa', 'Chair']);

$intersect = $collection->intersect(['Desk', 'Chair', 'Bookcase']);

$intersect->all();

// [0 => 'Desk', 2 => 'Chair']
```

> [!NOTE]
> 当使用[Eloquent 集合](/php/docs/13.x/eloquent-collections#method-intersect)时，此方法的行为会有所不同。

<a id="method-intersectusing" name="method-intersectusing"></a>
#### `intersectUsing()`

`intersectUsing` 方法使用自定义回调函数比较值，从原集合中移除所有未出现在给定数组或集合中的值。结果集合将保留原集合的键：

```php
$collection = collect(['Desk', 'Sofa', 'Chair']);

$intersect = $collection->intersectUsing(['desk', 'chair', 'bookcase'], function (string $a, string $b) {
    return strcasecmp($a, $b);
});

$intersect->all();

// [0 => 'Desk', 2 => 'Chair']
```

<a id="method-intersectAssoc" name="method-intersectAssoc"></a>
#### `intersectAssoc()`

`intersectAssoc` 方法将原集合与另一个集合或数组进行比较，返回所有给定集合中都存在的键 / 值对：

```php
$collection = collect([
    'color' => 'red',
    'size' => 'M',
    'material' => 'cotton'
]);

$intersect = $collection->intersectAssoc([
    'color' => 'blue',
    'size' => 'M',
    'material' => 'polyester'
]);

$intersect->all();

// ['size' => 'M']
```

<a id="method-intersectassocusing" name="method-intersectassocusing"></a>
#### `intersectAssocUsing()`

`intersectAssocUsing` 方法使用自定义比较回调函数来比较键，将原集合与另一个集合或数组进行比较，返回两者中都存在的键 / 值对：

```php
$collection = collect([
    'color' => 'red',
    'Size' => 'M',
    'material' => 'cotton',
]);

$intersect = $collection->intersectAssocUsing([
    'color' => 'blue',
    'size' => 'M',
    'material' => 'polyester',
], function (string $a, string $b) {
    return strcasecmp($a, $b);
});

$intersect->all();

// ['Size' => 'M']
```

<a id="method-intersectbykeys" name="method-intersectbykeys"></a>
#### `intersectByKeys()`

`intersectByKeys` 方法从原集合中移除所有未出现在给定数组或集合中的键及其对应的值：

```php
$collection = collect([
    'serial' => 'UX301', 'type' => 'screen', 'year' => 2009,
]);

$intersect = $collection->intersectByKeys([
    'reference' => 'UX404', 'type' => 'tab', 'year' => 2011,
]);

$intersect->all();

// ['type' => 'screen', 'year' => 2009]
```

<a id="method-isempty" name="method-isempty"></a>
#### `isEmpty()`

如果集合为空，`isEmpty` 方法返回 `true`；否则返回 `false`：

```php
collect([])->isEmpty();

// true
```

<a id="method-isnotempty" name="method-isnotempty"></a>
#### `isNotEmpty()`

如果集合不为空，`isNotEmpty` 方法返回 `true`；否则返回 `false`：

```php
collect([])->isNotEmpty();

// false
```

<a id="method-join" name="method-join"></a>
#### `join()`

`join` 方法使用字符串连接集合的值。通过该方法的第二个参数，你还可以指定最后一个元素应如何追加到字符串末尾：

```php
collect(['a', 'b', 'c'])->join(', '); // 'a, b, c'
collect(['a', 'b', 'c'])->join(', ', ', and '); // 'a, b, and c'
collect(['a', 'b'])->join(', ', ' and '); // 'a and b'
collect(['a'])->join(', ', ' and '); // 'a'
collect([])->join(', ', ' and '); // ''
```

<a id="method-keyby" name="method-keyby"></a>
#### `keyBy()`

`keyBy` 方法根据给定的键为集合建立索引键。如果多个元素具有相同的键，则只有最后一个元素会出现在新集合中：

```php
$collection = collect([
    ['product_id' => 'prod-100', 'name' => 'Desk'],
    ['product_id' => 'prod-200', 'name' => 'Chair'],
]);

$keyed = $collection->keyBy('product_id');

$keyed->all();

/*
    [
        'prod-100' => ['product_id' => 'prod-100', 'name' => 'Desk'],
        'prod-200' => ['product_id' => 'prod-200', 'name' => 'Chair'],
    ]
*/
```

你也可以向该方法传递一个回调函数。该回调函数应返回用于为集合建立索引键的值：

```php
$keyed = $collection->keyBy(function (array $item, int $key) {
    return strtoupper($item['product_id']);
});

$keyed->all();

/*
    [
        'PROD-100' => ['product_id' => 'prod-100', 'name' => 'Desk'],
        'PROD-200' => ['product_id' => 'prod-200', 'name' => 'Chair'],
    ]
*/
```

<a id="method-keys" name="method-keys"></a>
#### `keys()`

`keys` 方法返回集合的所有键：

```php
$collection = collect([
    'prod-100' => ['product_id' => 'prod-100', 'name' => 'Desk'],
    'prod-200' => ['product_id' => 'prod-200', 'name' => 'Chair'],
]);

$keys = $collection->keys();

$keys->all();

// ['prod-100', 'prod-200']
```

<a id="method-last" name="method-last"></a>
#### `last()`

`last` 方法返回集合中最后一个通过给定真值测试的元素：

```php
collect([1, 2, 3, 4])->last(function (int $value, int $key) {
    return $value < 3;
});

// 2
```

你也可以不带任何参数调用 `last` 方法，以获取集合中的最后一个元素。如果集合为空，则返回 `null`：

```php
collect([1, 2, 3, 4])->last();

// 4
```

<a id="method-lazy" name="method-lazy"></a>
#### `lazy()`

`lazy` 方法根据底层的元素数组返回一个新的 [LazyCollection](#lazy-collections) 实例：

```php
$lazyCollection = collect([1, 2, 3, 4])->lazy();

$lazyCollection::class;

// Illuminate\Support\LazyCollection

$lazyCollection->all();

// [1, 2, 3, 4]
```

当你需要对包含大量元素的庞大 `Collection` 执行转换操作时，这尤其有用：

```php
$count = $hugeCollection
    ->lazy()
    ->where('country', 'FR')
    ->where('balance', '>', '100')
    ->count();
```

通过将集合转换为 `LazyCollection`，我们可以避免分配大量额外内存。虽然原集合仍会在内存中保留*其自身*的值，但后续的过滤操作不会再占用额外内存。因此，在过滤集合结果时几乎不会分配额外的内存。

<a id="method-macro" name="method-macro"></a>
#### `macro()`

静态方法 `macro` 允许你在运行时向 `Collection` 类添加方法。有关更多信息，请参阅[扩展集合](#extending-collections)文档。

<a id="method-make" name="method-make"></a>
#### `make()`

静态方法 `make` 创建一个新的集合实例。请参阅[创建集合](#creating-collections)部分。

```php
use Illuminate\Support\Collection;

$collection = Collection::make([1, 2, 3]);
```

<a id="method-map" name="method-map"></a>
#### `map()`

`map` 方法遍历集合并将每个值传递给给定的回调函数。回调函数可以自由修改元素并返回它，从而形成一个包含已修改元素的新集合：

```php
$collection = collect([1, 2, 3, 4, 5]);

$multiplied = $collection->map(function (int $item, int $key) {
    return $item * 2;
});

$multiplied->all();

// [2, 4, 6, 8, 10]
```

> [!NOTE]
> 与大多数其他集合方法不同，`map` 会返回一个新的集合实例；它不会修改调用它的原集合。如果你想直接转换原集合，请使用 [transform](#method-transform) 方法。

<a id="method-mapinto" name="method-mapinto"></a>
#### `mapInto()`

`mapInto()` 方法遍历集合，通过将值传入构造函数来创建给定类的新实例：

```php
class Currency
{
    /**
     * Create a new currency instance.
     */
    function __construct(
        public string $code,
    ) {}
}

$collection = collect(['USD', 'EUR', 'GBP']);

$currencies = $collection->mapInto(Currency::class);

$currencies->all();

// [Currency('USD'), Currency('EUR'), Currency('GBP')]
```

<a id="method-mapspread" name="method-mapspread"></a>
#### `mapSpread()`

`mapSpread` 方法遍历集合元素，将每个嵌套元素的值传递给给定的闭包。闭包可以自由修改元素并返回它，从而形成一个包含已修改元素的新集合：

```php
$collection = collect([0, 1, 2, 3, 4, 5, 6, 7, 8, 9]);

$chunks = $collection->chunk(2);

$sequence = $chunks->mapSpread(function (int $even, int $odd) {
    return $even + $odd;
});

$sequence->all();

// [1, 5, 9, 13, 17]
```

<a id="method-maptogroups" name="method-maptogroups"></a>
#### `mapToGroups()`

`mapToGroups` 方法根据给定的闭包对集合元素进行分组。该闭包应返回一个包含单个键 / 值对的关联数组，从而形成一个包含分组值的新集合：

```php
$collection = collect([
    [
        'name' => 'John Doe',
        'department' => 'Sales',
    ],
    [
        'name' => 'Jane Doe',
        'department' => 'Sales',
    ],
    [
        'name' => 'Johnny Doe',
        'department' => 'Marketing',
    ]
]);

$grouped = $collection->mapToGroups(function (array $item, int $key) {
    return [$item['department'] => $item['name']];
});

$grouped->all();

/*
    [
        'Sales' => ['John Doe', 'Jane Doe'],
        'Marketing' => ['Johnny Doe'],
    ]
*/

$grouped->get('Sales')->all();

// ['John Doe', 'Jane Doe']
```

<a id="method-mapwithkeys" name="method-mapwithkeys"></a>
#### `mapWithKeys()`

`mapWithKeys` 方法遍历集合并将每个值传递给给定的回调函数。该回调函数应返回一个包含单个键 / 值对的关联数组：

```php
$collection = collect([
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
]);

$keyed = $collection->mapWithKeys(function (array $item, int $key) {
    return [$item['email'] => $item['name']];
});

$keyed->all();

/*
    [
        'john@example.com' => 'John',
        'jane@example.com' => 'Jane',
    ]
*/
```

<a id="method-max" name="method-max"></a>
#### `max()`

`max` 方法返回给定键的最大值：

```php
$max = collect([
    ['foo' => 10],
    ['foo' => 20]
])->max('foo');

// 20

$max = collect([1, 2, 3, 4, 5])->max();

// 5
```

<a id="method-median" name="method-median"></a>
#### `median()`

`median` 方法返回给定键的[中位数](https://en.wikipedia.org/wiki/Median)：

```php
$median = collect([
    ['foo' => 10],
    ['foo' => 10],
    ['foo' => 20],
    ['foo' => 40]
])->median('foo');

// 15

$median = collect([1, 1, 2, 4])->median();

// 1.5
```

<a id="method-merge" name="method-merge"></a>
#### `merge()`

`merge` 方法将给定的数组或集合合并到原集合中。如果给定元素中的字符串键与原集合中的字符串键匹配，给定元素的值将覆盖原集合中的值：

```php
$collection = collect(['product_id' => 1, 'price' => 100]);

$merged = $collection->merge(['price' => 200, 'discount' => false]);

$merged->all();

// ['product_id' => 1, 'price' => 200, 'discount' => false]
```

如果给定元素的键是数字，这些值将被追加到集合的末尾：

```php
$collection = collect(['Desk', 'Chair']);

$merged = $collection->merge(['Bookcase', 'Door']);

$merged->all();

// ['Desk', 'Chair', 'Bookcase', 'Door']
```
<a id="method-mergerecursive" name="method-mergerecursive"></a>
#### `mergeRecursive()`

`mergeRecursive` 方法将给定的数组或集合递归地合并到原集合中。如果给定项中的字符串键与原集合中的字符串键匹配，则这些键对应的值将被合并到一个数组中，并且该过程会递归进行：

```php
$collection = collect(['product_id' => 1, 'price' => 100]);

$merged = $collection->mergeRecursive([
    'product_id' => 2,
    'price' => 200,
    'discount' => false
]);

$merged->all();

// ['product_id' => [1, 2], 'price' => [100, 200], 'discount' => false]
```

<a id="method-min" name="method-min"></a>
#### `min()`

`min` 方法返回给定键的最小值：

```php
$min = collect([
    ['foo' => 10],
    ['foo' => 20]
])->min('foo');

// 10

$min = collect([1, 2, 3, 4, 5])->min();

// 1
```

<a id="method-mode" name="method-mode"></a>
#### `mode()`

`mode` 方法返回给定键的[众数](https://en.wikipedia.org/wiki/Mode_(statistics))：

```php
$mode = collect([
    ['foo' => 10],
    ['foo' => 10],
    ['foo' => 20],
    ['foo' => 40]
])->mode('foo');

// [10]

$mode = collect([1, 1, 2, 4])->mode();

// [1]

$mode = collect([1, 1, 2, 2])->mode();

// [1, 2]
```

<a id="method-multiply" name="method-multiply"></a>
#### `multiply()`

`multiply` 方法为集合中的所有项创建指定数量的副本：

```php
$users = collect([
    ['name' => 'User #1', 'email' => 'user1@example.com'],
    ['name' => 'User #2', 'email' => 'user2@example.com'],
])->multiply(3);

/*
    [
        ['name' => 'User #1', 'email' => 'user1@example.com'],
        ['name' => 'User #2', 'email' => 'user2@example.com'],
        ['name' => 'User #1', 'email' => 'user1@example.com'],
        ['name' => 'User #2', 'email' => 'user2@example.com'],
        ['name' => 'User #1', 'email' => 'user1@example.com'],
        ['name' => 'User #2', 'email' => 'user2@example.com'],
    ]
*/
```

<a id="method-nth" name="method-nth"></a>
#### `nth()`

`nth` 方法创建一个由每隔 n 个元素组成的新集合：

```php
$collection = collect(['a', 'b', 'c', 'd', 'e', 'f']);

$collection->nth(4);

// ['a', 'e']
```

你也可以选择传递一个起始偏移量作为第二个参数：

```php
$collection->nth(4, 1);

// ['b', 'f']
```

<a id="method-only" name="method-only"></a>
#### `only()`

`only` 方法返回集合中具有指定键的项：

```php
$collection = collect([
    'product_id' => 1,
    'name' => 'Desk',
    'price' => 100,
    'discount' => false
]);

$filtered = $collection->only(['product_id', 'name']);

$filtered->all();

// ['product_id' => 1, 'name' => 'Desk']
```

有关 `only` 的反向操作，请参阅 [except](#method-except) 方法。

> [!NOTE]
> 使用 [Eloquent 集合](/php/docs/13.x/eloquent-collections#method-only)时，此方法的行为会有所不同。

<a id="method-pad" name="method-pad"></a>
#### `pad()`

`pad` 方法将使用给定值填充数组，直到数组达到指定的长度。此方法的行为类似于 PHP 的 [array_pad](https://secure.php.net/manual/en/function.array-pad.php) 函数。

要向左填充，你应当指定一个负数的长度。如果给定长度的绝对值小于或等于数组长度，则不会进行填充：

```php
$collection = collect(['A', 'B', 'C']);

$filtered = $collection->pad(5, 0);

$filtered->all();

// ['A', 'B', 'C', 0, 0]

$filtered = $collection->pad(-5, 0);

$filtered->all();

// [0, 0, 'A', 'B', 'C']
```

<a id="method-partition" name="method-partition"></a>
#### `partition()`

`partition` 方法可以与 PHP 数组解构结合使用，将通过给定真值测试的元素与未通过的元素分离开来：

```php
$collection = collect([1, 2, 3, 4, 5, 6]);

[$underThree, $equalOrAboveThree] = $collection->partition(function (int $i) {
    return $i < 3;
});

$underThree->all();

// [1, 2]

$equalOrAboveThree->all();

// [3, 4, 5, 6]
```

> [!NOTE]
> 与 [Eloquent 集合](/php/docs/13.x/eloquent-collections#method-partition)交互时，此方法的行为会有所不同。

<a id="method-percentage" name="method-percentage"></a>
#### `percentage()`

`percentage` 方法可用于快速确定集合中通过给定真值测试的项所占的百分比：

```php
$collection = collect([1, 1, 2, 2, 2, 3]);

$percentage = $collection->percentage(fn (int $value) => $value === 1);

// 33.33
```

默认情况下，百分比将四舍五入到小数点后两位。不过，你可以通过向该方法提供第二个参数来自定义此行为：

```php
$percentage = $collection->percentage(fn (int $value) => $value === 1, precision: 3);

// 33.333
```

<a id="method-pipe" name="method-pipe"></a>
#### `pipe()`

`pipe` 方法将集合传递给给定的闭包，并返回该闭包执行后的结果：

```php
$collection = collect([1, 2, 3]);

$piped = $collection->pipe(function (Collection $collection) {
    return $collection->sum();
});

// 6
```

<a id="method-pipeinto" name="method-pipeinto"></a>
#### `pipeInto()`

`pipeInto` 方法创建给定类的新实例，并将集合传递给构造函数：

```php
class ResourceCollection
{
    /**
     * Create a new ResourceCollection instance.
     */
    public function __construct(
        public Collection $collection,
    ) {}
}

$collection = collect([1, 2, 3]);

$resource = $collection->pipeInto(ResourceCollection::class);

$resource->collection->all();

// [1, 2, 3]
```

<a id="method-pipethrough" name="method-pipethrough"></a>
#### `pipeThrough()`

`pipeThrough` 方法将集合传递给给定的闭包数组，并返回这些闭包执行后的结果：

```php
use Illuminate\Support\Collection;

$collection = collect([1, 2, 3]);

$result = $collection->pipeThrough([
    function (Collection $collection) {
        return $collection->merge([4, 5]);
    },
    function (Collection $collection) {
        return $collection->sum();
    },
]);

// 15
```

<a id="method-pluck" name="method-pluck"></a>
#### `pluck()`

`pluck` 方法检索给定键的所有值：

```php
$collection = collect([
    ['product_id' => 'prod-100', 'name' => 'Desk'],
    ['product_id' => 'prod-200', 'name' => 'Chair'],
]);

$plucked = $collection->pluck('name');

$plucked->all();

// ['Desk', 'Chair']
```

你还可以指定希望结果集合如何设置键名：

```php
$plucked = $collection->pluck('name', 'product_id');

$plucked->all();

// ['prod-100' => 'Desk', 'prod-200' => 'Chair']
```

`pluck` 方法还支持使用「点（dot）」语法检索嵌套值：

```php
$collection = collect([
    [
        'name' => 'Laracon',
        'speakers' => [
            'first_day' => ['Rosa', 'Judith'],
        ],
    ],
    [
        'name' => 'VueConf',
        'speakers' => [
            'first_day' => ['Abigail', 'Joey'],
        ],
    ],
]);

$plucked = $collection->pluck('speakers.first_day');

$plucked->all();

// [['Rosa', 'Judith'], ['Abigail', 'Joey']]
```

如果存在重复的键，最后一个匹配的元素将被插入到提取后的集合中：

```php
$collection = collect([
    ['brand' => 'Tesla',  'color' => 'red'],
    ['brand' => 'Pagani', 'color' => 'white'],
    ['brand' => 'Tesla',  'color' => 'black'],
    ['brand' => 'Pagani', 'color' => 'orange'],
]);

$plucked = $collection->pluck('color', 'brand');

$plucked->all();

// ['Tesla' => 'black', 'Pagani' => 'orange']
```

<a id="method-pop" name="method-pop"></a>
#### `pop()`

`pop` 方法从集合中移除并返回最后一项。如果集合为空，则将返回 `null`：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->pop();

// 5

$collection->all();

// [1, 2, 3, 4]
```

你可以向 `pop` 方法传递一个整数，以从集合末尾移除并返回多项：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->pop(3);

// collect([5, 4, 3])

$collection->all();

// [1, 2]
```

<a id="method-prepend" name="method-prepend"></a>
#### `prepend()`

`prepend` 方法将一项添加到集合的开头：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->prepend(0);

$collection->all();

// [0, 1, 2, 3, 4, 5]
```

你也可以传递第二个参数来指定前置项的键名：

```php
$collection = collect(['one' => 1, 'two' => 2]);

$collection->prepend(0, 'zero');

$collection->all();

// ['zero' => 0, 'one' => 1, 'two' => 2]
```

<a id="method-pull" name="method-pull"></a>
#### `pull()`

`pull` 方法根据键从集合中移除并返回一项：

```php
$collection = collect(['product_id' => 'prod-100', 'name' => 'Desk']);

$collection->pull('name');

// 'Desk'

$collection->all();

// ['product_id' => 'prod-100']
```

<a id="method-push" name="method-push"></a>
#### `push()`

`push` 方法将一项追加到集合的末尾：

```php
$collection = collect([1, 2, 3, 4]);

$collection->push(5);

$collection->all();

// [1, 2, 3, 4, 5]
```

你也可以提供多项以追加到集合的末尾：

```php
$collection = collect([1, 2, 3, 4]);

$collection->push(5, 6, 7);

$collection->all();

// [1, 2, 3, 4, 5, 6, 7]
```

<a id="method-put" name="method-put"></a>
#### `put()`

`put` 方法在集合中设置给定的键和值：

```php
$collection = collect(['product_id' => 1, 'name' => 'Desk']);

$collection->put('price', 100);

$collection->all();

// ['product_id' => 1, 'name' => 'Desk', 'price' => 100]
```

<a id="method-random" name="method-random"></a>
#### `random()`

`random` 方法从集合中返回一个随机项：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->random();

// 4 - (retrieved randomly)
```

你可以向 `random` 传递一个整数，以指定你希望随机检索多少项。当显式传递你希望接收的项数时，总是会返回一个包含这些项的集合：

```php
$random = $collection->random(3);

$random->all();

// [2, 4, 5] - (retrieved randomly)
```

如果集合实例拥有的项数少于请求的数量，`random` 方法将抛出 `InvalidArgumentException`。

`random` 方法还接受一个闭包，该闭包将接收当前集合实例：

```php
use Illuminate\Support\Collection;

$random = $collection->random(fn (Collection $items) => min(10, count($items)));

$random->all();

// [1, 2, 3, 4, 5] - (retrieved randomly)
```

<a id="method-range" name="method-range"></a>
#### `range()`

`range` 方法返回一个包含指定范围内整数的集合：

```php
$collection = collect()->range(3, 6);

$collection->all();

// [3, 4, 5, 6]
```

<a id="method-reduce" name="method-reduce"></a>
#### `reduce()`

`reduce` 方法将集合归约为单个值，并将每次迭代的结果传递给下一次迭代：

```php
$collection = collect([1, 2, 3]);

$total = $collection->reduce(function (?int $carry, int $item) {
    return $carry + $item;
});

// 6
```

首次迭代时 `$carry` 的值为 `null`；不过，你可以通过向 `reduce` 传递第二个参数来指定其初始值：

```php
$collection->reduce(function (int $carry, int $item) {
    return $carry + $item;
}, 4);

// 10
```

`reduce` 方法还会将数组键传递给给定的回调：

```php
$collection = collect([
    'usd' => 1400,
    'gbp' => 1200,
    'eur' => 1000,
]);

$ratio = [
    'usd' => 1,
    'gbp' => 1.37,
    'eur' => 1.22,
];

$collection->reduce(function (int $carry, int $value, string $key) use ($ratio) {
    return $carry + ($value * $ratio[$key]);
}, 0);

// 4264
```

<a id="method-reduce-into" name="method-reduce-into"></a>
#### `reduceInto()`

`reduceInto` 方法通过直接修改给定的初始值来将集合归约为单个值。与 `reduce` 方法不同，给定的回调不需要返回累加值：

```php
class OrderStats
{
    public int $total = 0;

    public int $count = 0;
}

$orders = collect([
    ['amount' => 100],
    ['amount' => 250],
    ['amount' => 50],
]);

$stats = $orders->reduceInto(new OrderStats, function (OrderStats $stats, array $order) {
    $stats->total += $order['amount'];
    $stats->count++;
});

$stats->total;

// 400
```

归约为标量或数组时，你应在回调中按引用接收它，以便将你的修改应用到原始值上：

```php
$collection = collect([1, 2, 3, 4, 5]);

$even = $collection->reduceInto([], function (array &$result, int $value) {
    if ($value % 2 === 0) {
        $result[] = $value;
    }
});

// [2, 4]
```

<a id="method-reduce-spread" name="method-reduce-spread"></a>
#### `reduceSpread()`

`reduceSpread` 方法将集合归约为一组值，并将每次迭代的结果传递给下一次迭代。此方法类似于 `reduce` 方法；不过，它可以接受多个初始值：

```php
[$creditsRemaining, $batch] = Image::where('status', 'unprocessed')
    ->get()
    ->reduceSpread(function (int $creditsRemaining, Collection $batch, Image $image) {
        if ($creditsRemaining >= $image->creditsRequired()) {
            $batch->push($image);

            $creditsRemaining -= $image->creditsRequired();
        }

        return [$creditsRemaining, $batch];
    }, $creditsAvailable, collect());
```

<a id="method-reject" name="method-reject"></a>
#### `reject()`

`reject` 方法使用给定的闭包过滤集合。如果该项应从结果集合中移除，闭包应返回 `true`：

```php
$collection = collect([1, 2, 3, 4]);

$filtered = $collection->reject(function (int $value, int $key) {
    return $value > 2;
});

$filtered->all();

// [1, 2]
```

有关 `reject` 方法的反向操作，请参阅 [filter](#method-filter) 方法。

<a id="method-replace" name="method-replace"></a>
#### `replace()`

`replace` 方法的行为类似于 `merge`；不过，除了覆盖具有字符串键的匹配项之外，`replace` 方法还会覆盖集合中具有匹配数字键的项：

```php
$collection = collect(['Taylor', 'Abigail', 'James']);

$replaced = $collection->replace([1 => 'Victoria', 3 => 'Finn']);

$replaced->all();

// ['Taylor', 'Victoria', 'James', 'Finn']
```

<a id="method-replacerecursive" name="method-replacerecursive"></a>
#### `replaceRecursive()`

`replaceRecursive` 方法的行为类似于 `replace`，但它会递归进入数组并对内部值应用相同的替换过程：

```php
$collection = collect([
    'Taylor',
    'Abigail',
    [
        'James',
        'Victoria',
        'Finn'
    ]
]);

$replaced = $collection->replaceRecursive([
    'Charlie',
    2 => [1 => 'King']
]);

$replaced->all();

// ['Charlie', 'Abigail', ['James', 'King', 'Finn']]
```

<a id="method-reverse" name="method-reverse"></a>
#### `reverse()`

`reverse` 方法反转集合中各项的顺序，并保留原始键名：

```php
$collection = collect(['a', 'b', 'c', 'd', 'e']);

$reversed = $collection->reverse();

$reversed->all();

/*
    [
        4 => 'e',
        3 => 'd',
        2 => 'c',
        1 => 'b',
        0 => 'a',
    ]
*/
```

<a id="method-search" name="method-search"></a>
#### `search()`

`search` 方法在集合中搜索给定的值，如果找到则返回其键名。如果未找到该项，则返回 `false`：

```php
$collection = collect([2, 4, 6, 8]);

$collection->search(4);

// 1
```

搜索使用「松散（loose）」比较，这意味着包含整数值的字符串将被视为等于具有相同值的整数。要使用「严格（strict）」比较，请将 `true` 作为第二个参数传递给该方法：

```php
collect([2, 4, 6, 8])->search('4', strict: true);

// false
```

或者，你也可以提供自己的闭包来搜索通过给定真值测试的第一项：

```php
collect([2, 4, 6, 8])->search(function (int $item, int $key) {
    return $item > 5;
});

// 2
```

<a id="method-select" name="method-select"></a>
#### `select()`

`select` 方法从集合中选择给定的键，类似于 SQL 的 `SELECT` 语句：

```php
$users = collect([
    ['name' => 'Taylor Otwell', 'role' => 'Developer', 'status' => 'active'],
    ['name' => 'Victoria Faith', 'role' => 'Researcher', 'status' => 'active'],
]);

$users->select(['name', 'role']);

/*
    [
        ['name' => 'Taylor Otwell', 'role' => 'Developer'],
        ['name' => 'Victoria Faith', 'role' => 'Researcher'],
    ],
*/
```

<a id="method-shift" name="method-shift"></a>
#### `shift()`

`shift` 方法从集合中移除并返回第一项：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->shift();

// 1

$collection->all();

// [2, 3, 4, 5]
```

你可以向 `shift` 方法传递一个整数，以从集合开头移除并返回多项：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->shift(3);

// collect([1, 2, 3])

$collection->all();

// [4, 5]
```

<a id="method-shuffle" name="method-shuffle"></a>
#### `shuffle()`

`shuffle` 方法随机打乱集合中的项：

```php
$collection = collect([1, 2, 3, 4, 5]);

$shuffled = $collection->shuffle();

$shuffled->all();

// [3, 2, 5, 1, 4] - (generated randomly)
```

<a id="method-skip" name="method-skip"></a>
#### `skip()`

`skip` 方法返回一个新集合，其中从集合开头移除了指定数量的元素：

```php
$collection = collect([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);

$collection = $collection->skip(4);

$collection->all();

// [5, 6, 7, 8, 9, 10]
```

<a id="method-skipuntil" name="method-skipuntil"></a>
#### `skipUntil()`

`skipUntil` 方法会在给定回调返回 `false` 时跳过集合中的项。一旦回调返回 `true`，集合中所有剩余的项都将作为一个新集合返回：

```php
$collection = collect([1, 2, 3, 4]);

$subset = $collection->skipUntil(function (int $item) {
    return $item >= 3;
});

$subset->all();

// [3, 4]
```

你也可以向 `skipUntil` 方法传递一个简单值，以跳过所有项直到找到给定值为止：

```php
$collection = collect([1, 2, 3, 4]);

$subset = $collection->skipUntil(3);

$subset->all();

// [3, 4]
```

> [!WARNING]
> 如果未找到给定值或回调从未返回 `true`，`skipUntil` 方法将返回一个空集合。

<a id="method-skipwhile" name="method-skipwhile"></a>
#### `skipWhile()`

`skipWhile` 方法会在给定回调返回 `true` 时跳过集合中的项。一旦回调返回 `false`，集合中所有剩余的项都将作为一个新集合返回：

```php
$collection = collect([1, 2, 3, 4]);

$subset = $collection->skipWhile(function (int $item) {
    return $item <= 3;
});

$subset->all();

// [4]
```

> [!WARNING]
> 如果回调从未返回 `false`，`skipWhile` 方法将返回一个空集合。
<a id="method-slice" name="method-slice"></a>
#### `slice()`

`slice` 方法返回集合中从指定索引开始的一部分切片：

```php
$collection = collect([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);

$slice = $collection->slice(4);

$slice->all();

// [5, 6, 7, 8, 9, 10]
```

如果你想限制返回切片的大小，可以将期望的大小作为第二个参数传递给该方法：

```php
$slice = $collection->slice(4, 2);

$slice->all();

// [5, 6]
```

返回的切片默认会保留键名。如果你不想保留原始键名，可以使用 [values](#method-values) 方法重新为其建立索引。

<a id="method-sliding" name="method-sliding"></a>
#### `sliding()`

`sliding` 方法返回一个新的分块集合，表示集合中各元素的“滑动窗口”视图：

```php
$collection = collect([1, 2, 3, 4, 5]);

$chunks = $collection->sliding(2);

$chunks->toArray();

// [[1, 2], [2, 3], [3, 4], [4, 5]]
```

这在与 [eachSpread](#method-eachspread) 方法结合使用时尤其有用：

```php
$transactions->sliding(2)->eachSpread(function ($previous, $current) {
    $current->total = $previous->total + $current->amount;
});
```

你也可以选择性地传入第二个“步长”值，它决定了每个分块的第一个元素之间的距离：

```php
$collection = collect([1, 2, 3, 4, 5]);

$chunks = $collection->sliding(3, step: 2);

$chunks->toArray();

// [[1, 2, 3], [3, 4, 5]]
```

<a id="method-sole" name="method-sole"></a>
#### `sole()`

`sole` 方法返回集合中通过给定真值测试的第一个元素，但仅当该真值测试恰好匹配一个元素时才会返回：

```php
collect([1, 2, 3, 4])->sole(function (int $value, int $key) {
    return $value === 2;
});

// 2
```

你也可以向 `sole` 方法传递一个键 / 值对，它将返回集合中匹配该键值对的第一个元素，但同样仅当恰好只有一个元素匹配时才会返回：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 100],
]);

$collection->sole('product', 'Chair');

// ['product' => 'Chair', 'price' => 100]
```

或者，如果集合中只有一个元素，你也可以不传任何参数直接调用 `sole` 方法来获取集合中的第一个元素：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
]);

$collection->sole();

// ['product' => 'Desk', 'price' => 200]
```

如果集合中没有应由 `sole` 方法返回的元素，将会抛出 `\Illuminate\Support\ItemNotFoundException` 异常。如果应返回的元素不止一个，则会抛出 `\Illuminate\Support\MultipleItemsFoundException` 异常。

<a id="method-some" name="method-some"></a>
#### `some()`

[contains](#method-contains) 方法的别名。

<a id="method-sort" name="method-sort"></a>
#### `sort()`

`sort` 方法对集合进行排序。排序后的集合会保留原始数组键，因此在下面的示例中，我们将使用 [values](#method-values) 方法将键重置为连续编号的索引：

```php
$collection = collect([5, 3, 1, 2, 4]);

$sorted = $collection->sort();

$sorted->values()->all();

// [1, 2, 3, 4, 5]
```

如果你的排序需求更高级，可以向 `sort` 传递一个包含自定义算法的回调函数。请参阅 PHP 文档中关于 [uasort](https://secure.php.net/manual/en/function.uasort.php#refsect1-function.uasort-parameters) 的说明，集合的 `sort` 方法在内部正是调用了该函数。

> [!NOTE]
> 如果你需要对包含嵌套数组或对象的集合进行排序，请参阅 [sortBy](#method-sortby) 和 [sortByDesc](#method-sortbydesc) 方法。

<a id="method-sortby" name="method-sortby"></a>
#### `sortBy()`

`sortBy` 方法根据给定的键对集合进行排序。排序后的集合会保留原始数组键，因此在下面的示例中，我们将使用 [values](#method-values) 方法将键重置为连续编号的索引：

```php
$collection = collect([
    ['name' => 'Desk', 'price' => 200],
    ['name' => 'Chair', 'price' => 100],
    ['name' => 'Bookcase', 'price' => 150],
]);

$sorted = $collection->sortBy('price');

$sorted->values()->all();

/*
    [
        ['name' => 'Chair', 'price' => 100],
        ['name' => 'Bookcase', 'price' => 150],
        ['name' => 'Desk', 'price' => 200],
    ]
*/
```

`sortBy` 方法接受 [排序标志](https://www.php.net/manual/en/function.sort.php) 作为第二个参数：

```php
$collection = collect([
    ['title' => 'Item 1'],
    ['title' => 'Item 12'],
    ['title' => 'Item 3'],
]);

$sorted = $collection->sortBy('title', SORT_NATURAL);

$sorted->values()->all();

/*
    [
        ['title' => 'Item 1'],
        ['title' => 'Item 3'],
        ['title' => 'Item 12'],
    ]
*/
```

或者，你也可以传入自己的闭包来决定如何对集合的值进行排序：

```php
$collection = collect([
    ['name' => 'Desk', 'colors' => ['Black', 'Mahogany']],
    ['name' => 'Chair', 'colors' => ['Black']],
    ['name' => 'Bookcase', 'colors' => ['Red', 'Beige', 'Brown']],
]);

$sorted = $collection->sortBy(function (array $product, int $key) {
    return count($product['colors']);
});

$sorted->values()->all();

/*
    [
        ['name' => 'Chair', 'colors' => ['Black']],
        ['name' => 'Desk', 'colors' => ['Black', 'Mahogany']],
        ['name' => 'Bookcase', 'colors' => ['Red', 'Beige', 'Brown']],
    ]
*/
```

如果你想按多个属性对集合进行排序，可以向 `sortBy` 方法传递一个包含多个排序操作的数组。每个排序操作都应该是一个由你要排序的属性和期望的排序方向组成的数组：

```php
$collection = collect([
    ['name' => 'Taylor Otwell', 'age' => 34],
    ['name' => 'Abigail Otwell', 'age' => 30],
    ['name' => 'Taylor Otwell', 'age' => 36],
    ['name' => 'Abigail Otwell', 'age' => 32],
]);

$sorted = $collection->sortBy([
    ['name', 'asc'],
    ['age', 'desc'],
]);

$sorted->values()->all();

/*
    [
        ['name' => 'Abigail Otwell', 'age' => 32],
        ['name' => 'Abigail Otwell', 'age' => 30],
        ['name' => 'Taylor Otwell', 'age' => 36],
        ['name' => 'Taylor Otwell', 'age' => 34],
    ]
*/
```

按多个属性对集合进行排序时，你也可以提供定义每个排序操作的闭包：

```php
$collection = collect([
    ['name' => 'Taylor Otwell', 'age' => 34],
    ['name' => 'Abigail Otwell', 'age' => 30],
    ['name' => 'Taylor Otwell', 'age' => 36],
    ['name' => 'Abigail Otwell', 'age' => 32],
]);

$sorted = $collection->sortBy([
    fn (array $a, array $b) => $a['name'] <=> $b['name'],
    fn (array $a, array $b) => $b['age'] <=> $a['age'],
]);

$sorted->values()->all();

/*
    [
        ['name' => 'Abigail Otwell', 'age' => 32],
        ['name' => 'Abigail Otwell', 'age' => 30],
        ['name' => 'Taylor Otwell', 'age' => 36],
        ['name' => 'Taylor Otwell', 'age' => 34],
    ]
*/
```

<a id="method-sortbydesc" name="method-sortbydesc"></a>
#### `sortByDesc()`

此方法与 [sortBy](#method-sortby) 方法具有相同的签名，但会以相反的顺序对集合进行排序。

<a id="method-sortdesc" name="method-sortdesc"></a>
#### `sortDesc()`

此方法将以与 [sort](#method-sort) 方法相反的顺序对集合进行排序：

```php
$collection = collect([5, 3, 1, 2, 4]);

$sorted = $collection->sortDesc();

$sorted->values()->all();

// [5, 4, 3, 2, 1]
```

与 `sort` 不同，你不能向 `sortDesc` 传递闭包。相反，你应该使用 [sort](#method-sort) 方法并反转比较逻辑。

<a id="method-sortkeys" name="method-sortkeys"></a>
#### `sortKeys()`

`sortKeys` 方法根据底层关联数组的键对集合进行排序：

```php
$collection = collect([
    'id' => 22345,
    'first' => 'John',
    'last' => 'Doe',
]);

$sorted = $collection->sortKeys();

$sorted->all();

/*
    [
        'first' => 'John',
        'id' => 22345,
        'last' => 'Doe',
    ]
*/
```

<a id="method-sortkeysdesc" name="method-sortkeysdesc"></a>
#### `sortKeysDesc()`

此方法与 [sortKeys](#method-sortkeys) 方法具有相同的签名，但会以相反的顺序对集合进行排序。

<a id="method-sortkeysusing" name="method-sortkeysusing"></a>
#### `sortKeysUsing()`

`sortKeysUsing` 方法使用回调函数根据底层关联数组的键对集合进行排序：

```php
$collection = collect([
    'ID' => 22345,
    'first' => 'John',
    'last' => 'Doe',
]);

$sorted = $collection->sortKeysUsing('strnatcasecmp');

$sorted->all();

/*
    [
        'first' => 'John',
        'ID' => 22345,
        'last' => 'Doe',
    ]
*/
```

该回调函数必须是一个返回小于、等于或大于零的整数的比较函数。有关更多信息，请参阅 PHP 文档中关于 [uksort](https://www.php.net/manual/en/function.uksort.php#refsect1-function.uksort-parameters) 的说明，它是 `sortKeysUsing` 方法在内部使用的 PHP 函数。

<a id="method-splice" name="method-splice"></a>
#### `splice()`

`splice` 方法移除并返回从指定索引开始的集合元素切片：

```php
$collection = collect([1, 2, 3, 4, 5]);

$chunk = $collection->splice(2);

$chunk->all();

// [3, 4, 5]

$collection->all();

// [1, 2]
```

你可以传入第二个参数来限制结果集合的大小：

```php
$collection = collect([1, 2, 3, 4, 5]);

$chunk = $collection->splice(2, 1);

$chunk->all();

// [3]

$collection->all();

// [1, 2, 4, 5]
```

此外，你还可以传入包含新元素的第三个参数，以替换从集合中移除的元素：

```php
$collection = collect([1, 2, 3, 4, 5]);

$chunk = $collection->splice(2, 1, [10, 11]);

$chunk->all();

// [3]

$collection->all();

// [1, 2, 10, 11, 4, 5]
```

<a id="method-split" name="method-split"></a>
#### `split()`

`split` 方法将集合拆分为指定数量的组：

```php
$collection = collect([1, 2, 3, 4, 5]);

$groups = $collection->split(3);

$groups->all();

// [[1, 2], [3, 4], [5]]
```

<a id="method-splitin" name="method-splitin"></a>
#### `splitIn()`

`splitIn` 方法将集合拆分为指定数量的组，在将剩余元素分配给最后一组之前，先完全填满前面的非末尾分组：

```php
$collection = collect([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);

$groups = $collection->splitIn(3);

$groups->all();

// [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10]]
```

<a id="method-sum" name="method-sum"></a>
#### `sum()`

`sum` 方法返回集合中所有元素的总和：

```php
collect([1, 2, 3, 4, 5])->sum();

// 15
```

如果集合包含嵌套数组或对象，你应该传入一个键，用于决定对哪些值求和：

```php
$collection = collect([
    ['name' => 'JavaScript: The Good Parts', 'pages' => 176],
    ['name' => 'JavaScript: The Definitive Guide', 'pages' => 1096],
]);

$collection->sum('pages');

// 1272
```

此外，你也可以传入自己的闭包来决定对集合中的哪些值求和：

```php
$collection = collect([
    ['name' => 'Chair', 'colors' => ['Black']],
    ['name' => 'Desk', 'colors' => ['Black', 'Mahogany']],
    ['name' => 'Bookcase', 'colors' => ['Red', 'Beige', 'Brown']],
]);

$collection->sum(function (array $product) {
    return count($product['colors']);
});

// 6
```

<a id="method-take" name="method-take"></a>
#### `take()`

`take` 方法返回一个包含指定数量元素的新集合：

```php
$collection = collect([0, 1, 2, 3, 4, 5]);

$chunk = $collection->take(3);

$chunk->all();

// [0, 1, 2]
```

你也可以传入一个负整数，从集合末尾获取指定数量的元素：

```php
$collection = collect([0, 1, 2, 3, 4, 5]);

$chunk = $collection->take(-2);

$chunk->all();

// [4, 5]
```

<a id="method-takeuntil" name="method-takeuntil"></a>
#### `takeUntil()`

`takeUntil` 方法会一直返回集合中的元素，直到给定的回调函数返回 `true` 为止：

```php
$collection = collect([1, 2, 3, 4]);

$subset = $collection->takeUntil(function (int $item) {
    return $item >= 3;
});

$subset->all();

// [1, 2]
```

你也可以向 `takeUntil` 方法传入一个简单的值，以获取元素直到找到该给定值为止：

```php
$collection = collect([1, 2, 3, 4]);

$subset = $collection->takeUntil(3);

$subset->all();

// [1, 2]
```

> [!WARNING]
> 如果未找到给定的值，或回调函数从未返回 `true`，`takeUntil` 方法将返回集合中的所有元素。

<a id="method-takewhile" name="method-takewhile"></a>
#### `takeWhile()`

`takeWhile` 方法会一直返回集合中的元素，直到给定的回调函数返回 `false` 为止：

```php
$collection = collect([1, 2, 3, 4]);

$subset = $collection->takeWhile(function (int $item) {
    return $item < 3;
});

$subset->all();

// [1, 2]
```

> [!WARNING]
> 如果回调函数从未返回 `false`，`takeWhile` 方法将返回集合中的所有元素。

<a id="method-tap" name="method-tap"></a>
#### `tap()`

`tap` 方法将集合传递给给定的回调函数，允许你在特定节点“探入”集合并对元素执行操作，同时不会影响集合本身。随后，`tap` 方法会返回该集合：

```php
collect([2, 4, 3, 1, 5])
    ->sort()
    ->tap(function (Collection $collection) {
        Log::debug('Values after sorting', $collection->values()->all());
    })
    ->shift();

// 1
```

<a id="method-times" name="method-times"></a>
#### `times()`

静态方法 `times` 通过调用给定闭包指定次数来创建一个新集合：

```php
$collection = Collection::times(10, function (int $number) {
    return $number * 9;
});

$collection->all();

// [9, 18, 27, 36, 45, 54, 63, 72, 81, 90]
```

<a id="method-toarray" name="method-toarray"></a>
#### `toArray()`

`toArray` 方法将集合转换为纯 PHP `array`。如果集合的值是 [Eloquent](/php/docs/13.x/eloquent) 模型，这些模型也会被转换为数组：

```php
$collection = collect(['name' => 'Desk', 'price' => 200]);

$collection->toArray();

// ['name' => 'Desk', 'price' => 200]
```

> [!WARNING]
> `toArray` 还会将集合中所有作为 `Arrayable` 实例的嵌套对象转换为数组。如果你想获取集合底层的原始数组，请改用 [all](#method-all) 方法。

<a id="method-tojson" name="method-tojson"></a>
#### `toJson()`

`toJson` 方法将集合转换为 JSON 序列化字符串：

```php
$collection = collect(['name' => 'Desk', 'price' => 200]);

$collection->toJson();

// '{"name":"Desk","price":200}'
```

<a id="method-to-pretty-json" name="method-to-pretty-json"></a>
#### `toPrettyJson()`

`toPrettyJson` 方法使用 `JSON_PRETTY_PRINT` 选项将集合转换为格式化后的 JSON 字符串：

```php
$collection = collect(['name' => 'Desk', 'price' => 200]);

$collection->toPrettyJson();
```

<a id="method-transform" name="method-transform"></a>
#### `transform()`

`transform` 方法遍历集合，并对集合中的每个元素调用给定的回调函数。集合中的元素将被回调函数返回的值所替换：

```php
$collection = collect([1, 2, 3, 4, 5]);

$collection->transform(function (int $item, int $key) {
    return $item * 2;
});

$collection->all();

// [2, 4, 6, 8, 10]
```

> [!WARNING]
> 与大多数其他集合方法不同，`transform` 会修改集合本身。如果你想创建一个新集合，请改用 [map](#method-map) 方法。

<a id="method-undot" name="method-undot"></a>
#### `undot()`

`undot` 方法将使用“点”表示法的一维集合展开为多维集合：

```php
$person = collect([
    'name.first_name' => 'Marie',
    'name.last_name' => 'Valentine',
    'address.line_1' => '2992 Eagle Drive',
    'address.line_2' => '',
    'address.suburb' => 'Detroit',
    'address.state' => 'MI',
    'address.postcode' => '48219'
]);

$person = $person->undot();

$person->toArray();

/*
    [
        "name" => [
            "first_name" => "Marie",
            "last_name" => "Valentine",
        ],
        "address" => [
            "line_1" => "2992 Eagle Drive",
            "line_2" => "",
            "suburb" => "Detroit",
            "state" => "MI",
            "postcode" => "48219",
        ],
    ]
*/
```

<a id="method-union" name="method-union"></a>
#### `union()`

`union` 方法将给定的数组添加到集合中。如果给定数组包含原集合中已有的键，则会优先保留原集合的值：

```php
$collection = collect([1 => ['a'], 2 => ['b']]);

$union = $collection->union([3 => ['c'], 1 => ['d']]);

$union->all();

// [1 => ['a'], 2 => ['b'], 3 => ['c']]
```

<a id="method-unique" name="method-unique"></a>
#### `unique()`

`unique` 方法返回集合中所有唯一的元素。返回的集合会保留原始数组键，因此在下面的示例中，我们将使用 [values](#method-values) 方法将键重置为连续编号的索引：

```php
$collection = collect([1, 1, 2, 2, 3, 4, 2]);

$unique = $collection->unique();

$unique->values()->all();

// [1, 2, 3, 4]
```

在处理嵌套数组或对象时，你可以指定用于判断唯一性的键：

```php
$collection = collect([
    ['name' => 'iPhone 6', 'brand' => 'Apple', 'type' => 'phone'],
    ['name' => 'iPhone 5', 'brand' => 'Apple', 'type' => 'phone'],
    ['name' => 'Apple Watch', 'brand' => 'Apple', 'type' => 'watch'],
    ['name' => 'Galaxy S6', 'brand' => 'Samsung', 'type' => 'phone'],
    ['name' => 'Galaxy Gear', 'brand' => 'Samsung', 'type' => 'watch'],
]);

$unique = $collection->unique('brand');

$unique->values()->all();

/*
    [
        ['name' => 'iPhone 6', 'brand' => 'Apple', 'type' => 'phone'],
        ['name' => 'Galaxy S6', 'brand' => 'Samsung', 'type' => 'phone'],
    ]
*/
```

最后，你也可以向 `unique` 方法传入自己的闭包，以指定应由哪个值来决定元素的唯一性：

```php
$unique = $collection->unique(function (array $item) {
    return $item['brand'].$item['type'];
});

$unique->values()->all();

/*
    [
        ['name' => 'iPhone 6', 'brand' => 'Apple', 'type' => 'phone'],
        ['name' => 'Apple Watch', 'brand' => 'Apple', 'type' => 'watch'],
        ['name' => 'Galaxy S6', 'brand' => 'Samsung', 'type' => 'phone'],
        ['name' => 'Galaxy Gear', 'brand' => 'Samsung', 'type' => 'watch'],
    ]
*/
```

`unique` 方法在检查元素值时使用“宽松”比较，这意味着具有整数值的字符串将被视为等于具有相同值的整数。若要使用“严格”比较进行过滤，请使用 [uniqueStrict](#method-uniquestrict) 方法。

> [!NOTE]
> 当使用 [Eloquent 集合](/php/docs/13.x/eloquent-collections#method-unique) 时，此方法的行为会有所不同。
<a id="method-uniquestrict" name="method-uniquestrict"></a>
#### `uniqueStrict()`

此方法与 [unique](#method-unique) 方法具有相同的签名；不过，所有值都将使用“严格”比较进行对比。

<a id="method-unless" name="method-unless"></a>
#### `unless()`

除非传入的第一个参数计算结果为 `true`，否则 `unless` 方法将执行给定的回调。集合实例和传入 `unless` 方法的第一个参数都会提供给闭包：

```php
$collection = collect([1, 2, 3]);

$collection->unless(true, function (Collection $collection, bool $value) {
    return $collection->push(4);
});

$collection->unless(false, function (Collection $collection, bool $value) {
    return $collection->push(5);
});

$collection->all();

// [1, 2, 3, 5]
```

你也可以向 `unless` 方法传入第二个回调。当传入 `unless` 方法的第一个参数计算结果为 `true` 时，将执行第二个回调：

```php
$collection = collect([1, 2, 3]);

$collection->unless(true, function (Collection $collection, bool $value) {
    return $collection->push(4);
}, function (Collection $collection, bool $value) {
    return $collection->push(5);
});

$collection->all();

// [1, 2, 3, 5]
```

与 `unless` 相反的方法，请参见 [when](#method-when) 方法。

<a id="method-unlessempty" name="method-unlessempty"></a>
#### `unlessEmpty()`

[whenNotEmpty](#method-whennotempty) 方法的别名。

<a id="method-unlessnotempty" name="method-unlessnotempty"></a>
#### `unlessNotEmpty()`

[whenEmpty](#method-whenempty) 方法的别名。

<a id="method-unwrap" name="method-unwrap"></a>
#### `unwrap()`

静态 `unwrap` 方法会在适用时从给定值中返回集合底层的元素：

```php
Collection::unwrap(collect('John Doe'));

// ['John Doe']

Collection::unwrap(['John Doe']);

// ['John Doe']

Collection::unwrap('John Doe');

// 'John Doe'
```

<a id="method-value" name="method-value"></a>
#### `value()`

`value` 方法从集合的第一个元素中检索给定的值：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Speaker', 'price' => 400],
]);

$value = $collection->value('price');

// 200
```

<a id="method-values" name="method-values"></a>
#### `values()`

`values` 方法返回一个新集合，其键名被重置为连续整数：

```php
$collection = collect([
    10 => ['product' => 'Desk', 'price' => 200],
    11 => ['product' => 'Speaker', 'price' => 400],
]);

$values = $collection->values();

$values->all();

/*
    [
        0 => ['product' => 'Desk', 'price' => 200],
        1 => ['product' => 'Speaker', 'price' => 400],
    ]
*/
```

<a id="method-when" name="method-when"></a>
#### `when()`

当传入的第一个参数计算结果为 `true` 时，`when` 方法将执行给定的回调。集合实例和传入 `when` 方法的第一个参数都会提供给闭包：

```php
$collection = collect([1, 2, 3]);

$collection->when(true, function (Collection $collection, bool $value) {
    return $collection->push(4);
});

$collection->when(false, function (Collection $collection, bool $value) {
    return $collection->push(5);
});

$collection->all();

// [1, 2, 3, 4]
```

你也可以向 `when` 方法传入第二个回调。当传入 `when` 方法的第一个参数计算结果为 `false` 时，将执行第二个回调：

```php
$collection = collect([1, 2, 3]);

$collection->when(false, function (Collection $collection, bool $value) {
    return $collection->push(4);
}, function (Collection $collection, bool $value) {
    return $collection->push(5);
});

$collection->all();

// [1, 2, 3, 5]
```

与 `when` 相反的方法，请参见 [unless](#method-unless) 方法。

<a id="method-whenempty" name="method-whenempty"></a>
#### `whenEmpty()`

当集合为空时，`whenEmpty` 方法将执行给定的回调：

```php
$collection = collect(['Michael', 'Tom']);

$collection->whenEmpty(function (Collection $collection) {
    return $collection->push('Adam');
});

$collection->all();

// ['Michael', 'Tom']

$collection = collect();

$collection->whenEmpty(function (Collection $collection) {
    return $collection->push('Adam');
});

$collection->all();

// ['Adam']
```

可以向 `whenEmpty` 方法传入第二个闭包，当集合不为空时将执行该闭包：

```php
$collection = collect(['Michael', 'Tom']);

$collection->whenEmpty(function (Collection $collection) {
    return $collection->push('Adam');
}, function (Collection $collection) {
    return $collection->push('Taylor');
});

$collection->all();

// ['Michael', 'Tom', 'Taylor']
```

与 `whenEmpty` 相反的方法，请参见 [whenNotEmpty](#method-whennotempty) 方法。

<a id="method-whennotempty" name="method-whennotempty"></a>
#### `whenNotEmpty()`

当集合不为空时，`whenNotEmpty` 方法将执行给定的回调：

```php
$collection = collect(['Michael', 'Tom']);

$collection->whenNotEmpty(function (Collection $collection) {
    return $collection->push('Adam');
});

$collection->all();

// ['Michael', 'Tom', 'Adam']

$collection = collect();

$collection->whenNotEmpty(function (Collection $collection) {
    return $collection->push('Adam');
});

$collection->all();

// []
```

可以向 `whenNotEmpty` 方法传入第二个闭包，当集合为空时将执行该闭包：

```php
$collection = collect();

$collection->whenNotEmpty(function (Collection $collection) {
    return $collection->push('Adam');
}, function (Collection $collection) {
    return $collection->push('Taylor');
});

$collection->all();

// ['Taylor']
```

与 `whenNotEmpty` 相反的方法，请参见 [whenEmpty](#method-whenempty) 方法。

<a id="method-where" name="method-where"></a>
#### `where()`

`where` 方法通过给定的键 / 值对过滤集合：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 100],
    ['product' => 'Bookcase', 'price' => 150],
    ['product' => 'Door', 'price' => 100],
]);

$filtered = $collection->where('price', 100);

$filtered->all();

/*
    [
        ['product' => 'Chair', 'price' => 100],
        ['product' => 'Door', 'price' => 100],
    ]
*/
```

`where` 方法在检查元素值时使用“宽松”比较，这意味着包含整数值的字符串将被视为等于相同数值的整数。若要使用“严格”比较进行过滤，请使用 [whereStrict](#method-wherestrict) 方法；若要过滤 `null` 值，请使用 [whereNull](#method-wherenull) 和 [whereNotNull](#method-wherenotnull) 方法。

你还可以选择性地将比较运算符作为第二个参数传入。支持的运算符有：`'==='`、`'!=='`、`'!='`、`'=='`、`'='`、`'<>'`、`'>'`、`'<'`、`'>='` 和 `'<='`：

```php
$collection = collect([
    ['name' => 'Jim', 'platform' => 'Mac'],
    ['name' => 'Sally', 'platform' => 'Mac'],
    ['name' => 'Sue', 'platform' => 'Linux'],
]);

$filtered = $collection->where('platform', '!=', 'Linux');

$filtered->all();

/*
    [
        ['name' => 'Jim', 'platform' => 'Mac'],
        ['name' => 'Sally', 'platform' => 'Mac'],
    ]
*/
```

<a id="method-wherestrict" name="method-wherestrict"></a>
#### `whereStrict()`

此方法与 [where](#method-where) 方法具有相同的签名；不过，所有值都将使用“严格”比较进行对比。

<a id="method-wherebetween" name="method-wherebetween"></a>
#### `whereBetween()`

`whereBetween` 方法通过判断指定元素的值是否位于给定范围内来过滤集合：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 80],
    ['product' => 'Bookcase', 'price' => 150],
    ['product' => 'Pencil', 'price' => 30],
    ['product' => 'Door', 'price' => 100],
]);

$filtered = $collection->whereBetween('price', [100, 200]);

$filtered->all();

/*
    [
        ['product' => 'Desk', 'price' => 200],
        ['product' => 'Bookcase', 'price' => 150],
        ['product' => 'Door', 'price' => 100],
    ]
*/
```

<a id="method-wherein" name="method-wherein"></a>
#### `whereIn()`

`whereIn` 方法会从集合中移除指定元素值不包含在给定数组中的元素：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 100],
    ['product' => 'Bookcase', 'price' => 150],
    ['product' => 'Door', 'price' => 100],
]);

$filtered = $collection->whereIn('price', [150, 200]);

$filtered->all();

/*
    [
        ['product' => 'Desk', 'price' => 200],
        ['product' => 'Bookcase', 'price' => 150],
    ]
*/
```

`whereIn` 方法在检查元素值时使用“宽松”比较，这意味着包含整数值的字符串将被视为等于相同数值的整数。请使用 [whereInStrict](#method-whereinstrict) 方法进行“严格”比较过滤。

<a id="method-whereinstrict" name="method-whereinstrict"></a>
#### `whereInStrict()`

此方法与 [whereIn](#method-wherein) 方法具有相同的签名；不过，所有值都将使用“严格”比较进行对比。

<a id="method-whereinstanceof" name="method-whereinstanceof"></a>
#### `whereInstanceOf()`

`whereInstanceOf` 方法按给定的类类型过滤集合：

```php
use App\Models\User;
use App\Models\Post;

$collection = collect([
    new User,
    new User,
    new Post,
]);

$filtered = $collection->whereInstanceOf(User::class);

$filtered->all();

// [App\Models\User, App\Models\User]
```

<a id="method-wherenotbetween" name="method-wherenotbetween"></a>
#### `whereNotBetween()`

`whereNotBetween` 方法通过判断指定元素的值是否位于给定范围之外来过滤集合：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 80],
    ['product' => 'Bookcase', 'price' => 150],
    ['product' => 'Pencil', 'price' => 30],
    ['product' => 'Door', 'price' => 100],
]);

$filtered = $collection->whereNotBetween('price', [100, 200]);

$filtered->all();

/*
    [
        ['product' => 'Chair', 'price' => 80],
        ['product' => 'Pencil', 'price' => 30],
    ]
*/
```

<a id="method-wherenotin" name="method-wherenotin"></a>
#### `whereNotIn()`

`whereNotIn` 方法会从集合中移除指定元素值包含在给定数组中的元素：

```php
$collection = collect([
    ['product' => 'Desk', 'price' => 200],
    ['product' => 'Chair', 'price' => 100],
    ['product' => 'Bookcase', 'price' => 150],
    ['product' => 'Door', 'price' => 100],
]);

$filtered = $collection->whereNotIn('price', [150, 200]);

$filtered->all();

/*
    [
        ['product' => 'Chair', 'price' => 100],
        ['product' => 'Door', 'price' => 100],
    ]
*/
```

`whereNotIn` 方法在检查元素值时使用“宽松”比较，这意味着包含整数值的字符串将被视为等于相同数值的整数。请使用 [whereNotInStrict](#method-wherenotinstrict) 方法进行“严格”比较过滤。

<a id="method-wherenotinstrict" name="method-wherenotinstrict"></a>
#### `whereNotInStrict()`

此方法与 [whereNotIn](#method-wherenotin) 方法具有相同的签名；不过，所有值都将使用“严格”比较进行对比。

<a id="method-wherenotnull" name="method-wherenotnull"></a>
#### `whereNotNull()`

`whereNotNull` 方法返回集合中给定键不为 `null` 的元素：

```php
$collection = collect([
    ['name' => 'Desk'],
    ['name' => null],
    ['name' => 'Bookcase'],
    ['name' => 0],
    ['name' => ''],
]);

$filtered = $collection->whereNotNull('name');

$filtered->all();

/*
    [
        ['name' => 'Desk'],
        ['name' => 'Bookcase'],
        ['name' => 0],
        ['name' => ''],
    ]
*/
```

<a id="method-wherenull" name="method-wherenull"></a>
#### `whereNull()`

`whereNull` 方法返回集合中给定键为 `null` 的元素：

```php
$collection = collect([
    ['name' => 'Desk'],
    ['name' => null],
    ['name' => 'Bookcase'],
    ['name' => 0],
    ['name' => ''],
]);

$filtered = $collection->whereNull('name');

$filtered->all();

/*
    [
        ['name' => null],
    ]
*/
```

<a id="method-wrap" name="method-wrap"></a>
#### `wrap()`

静态 `wrap` 方法会在适用时将给定值包装在集合中：

```php
use Illuminate\Support\Collection;

$collection = Collection::wrap('John Doe');

$collection->all();

// ['John Doe']

$collection = Collection::wrap(['John Doe']);

$collection->all();

// ['John Doe']

$collection = Collection::wrap(collect('John Doe'));

$collection->all();

// ['John Doe']
```

<a id="method-zip" name="method-zip"></a>
#### `zip()`

`zip` 方法将给定数组的值与原始集合在对应索引处的值合并在一起：

```php
$collection = collect(['Chair', 'Desk']);

$zipped = $collection->zip([100, 200]);

$zipped->all();

// [['Chair', 100], ['Desk', 200]]
```

<a id="higher-order-messages" name="higher-order-messages"></a>
## 高阶消息

集合还支持“高阶消息”，这是在集合上执行常见操作的快捷方式。支持高阶消息的集合方法包括：[average](#method-average)、[avg](#method-avg)、[contains](#method-contains)、[each](#method-each)、[every](#method-every)、[filter](#method-filter)、[first](#method-first)、[flatMap](#method-flatmap)、[groupBy](#method-groupby)、[keyBy](#method-keyby)、[map](#method-map)、[max](#method-max)、[min](#method-min)、[partition](#method-partition)、[reject](#method-reject)、[skipUntil](#method-skipuntil)、[skipWhile](#method-skipwhile)、[some](#method-some)、[sortBy](#method-sortby)、[sortByDesc](#method-sortbydesc)、[sum](#method-sum)、[takeUntil](#method-takeuntil)、[takeWhile](#method-takewhile) 以及 [unique](#method-unique)。

每个高阶消息都可以作为集合实例上的动态属性进行访问。例如，让我们使用 `each` 高阶消息对集合中的每个对象调用一个方法：

```php
use App\Models\User;

$users = User::where('votes', '>', 500)->get();

$users->each->markAsVip();
```

同样，我们可以使用 `sum` 高阶消息来统计用户集合的“votes”总数：

```php
$users = User::where('group', 'Development')->get();

return $users->sum->votes;
```

<a id="lazy-collections" name="lazy-collections"></a>
## 惰性集合

<a id="lazy-collection-introduction" name="lazy-collection-introduction"></a>
### 简介

> [!NOTE]
> 在深入学习 Laravel 的惰性集合之前，请花点时间熟悉一下 [PHP 生成器](https://www.php.net/manual/en/language.generators.overview.php)。

为了补充功能已经非常强大的 `Collection` 类，`LazyCollection` 类利用 PHP 的[生成器](https://www.php.net/manual/en/language.generators.overview.php)，让你能够在保持较低内存占用的同时处理非常大的数据集。

例如，假设你的应用需要处理一个数 GB 大小的日志文件，同时又希望利用 Laravel 的集合方法来解析日志。使用惰性集合，可以在任意时刻仅将文件的一小部分保留在内存中，而不必一次性将整个文件读入内存：

```php
use App\Models\LogEntry;
use Illuminate\Support\LazyCollection;

LazyCollection::make(function () {
    $handle = fopen('log.txt', 'r');

    while (($line = fgets($handle)) !== false) {
        yield $line;
    }

    fclose($handle);
})->chunk(4)->map(function (LazyCollection $lines) {
    return LogEntry::fromLines($lines);
})->each(function (LogEntry $logEntry) {
    // Process the log entry...
});
```

又或者，假设你需要遍历 10,000 个 Eloquent 模型。使用传统的 Laravel 集合时，所有 10,000 个 Eloquent 模型都必须同时加载到内存中：

```php
use App\Models\User;

$users = User::all()->filter(function (User $user) {
    return $user->id > 500;
});
```

然而，查询构造器的 `cursor` 方法返回一个 `LazyCollection` 实例。这使你仍然只需对数据库执行一次查询，同时内存中一次也只保留一个 Eloquent 模型。在此示例中，`filter` 回调直到我们实际逐个遍历每个用户时才会执行，从而大幅降低了内存占用：

```php
use App\Models\User;

$users = User::cursor()->filter(function (User $user) {
    return $user->id > 500;
});

foreach ($users as $user) {
    echo $user->id;
}
```

<a id="creating-lazy-collections" name="creating-lazy-collections"></a>
### 创建惰性集合

要创建一个惰性集合实例，你应将一个 PHP 生成器函数传递给集合的 `make` 方法：

```php
use Illuminate\Support\LazyCollection;

LazyCollection::make(function () {
    $handle = fopen('log.txt', 'r');

    while (($line = fgets($handle)) !== false) {
        yield $line;
    }

    fclose($handle);
});
```
<a id="the-enumerable-contract" name="the-enumerable-contract"></a>
### Enumerable 契约

`Collection` 类上几乎所有可用的方法在 `LazyCollection` 类上也都可用。这两个类都实现了 `Illuminate\Support\Enumerable` 契约，该契约定义了以下方法：

<div class="collection-method-list" markdown="1">

[after](#method-after)
[all](#method-all)
[average](#method-average)
[avg](#method-avg)
[before](#method-before)
[chunk](#method-chunk)
[chunkBy](#method-chunkby)
[chunkWhile](#method-chunkwhile)
[collapse](#method-collapse)
[collect](#method-collect)
[combine](#method-combine)
[concat](#method-concat)
[contains](#method-contains)
[containsStrict](#method-containsstrict)
[count](#method-count)
[countBy](#method-countBy)
[crossJoin](#method-crossjoin)
[dd](#method-dd)
[diff](#method-diff)
[diffAssoc](#method-diffassoc)
[diffAssocUsing](#method-diffassocusing)
[diffKeys](#method-diffkeys)
[doesntContain](#method-doesntcontain)
[dump](#method-dump)
[duplicates](#method-duplicates)
[duplicatesStrict](#method-duplicatesstrict)
[each](#method-each)
[eachSpread](#method-eachspread)
[every](#method-every)
[except](#method-except)
[filter](#method-filter)
[first](#method-first)
[firstOrFail](#method-first-or-fail)
[firstWhere](#method-first-where)
[flatMap](#method-flatmap)
[flatten](#method-flatten)
[flip](#method-flip)
[forPage](#method-forpage)
[get](#method-get)
[groupBy](#method-groupby)
[has](#method-has)
[hasAny](#method-hasany)
[hasMany](#method-hasmany)
[hasSole](#method-hassole)
[implode](#method-implode)
[intersect](#method-intersect)
[intersectUsing](#method-intersectusing)
[intersectAssoc](#method-intersectAssoc)
[intersectAssocUsing](#method-intersectassocusing)
[intersectByKeys](#method-intersectbykeys)
[isEmpty](#method-isempty)
[isNotEmpty](#method-isnotempty)
[join](#method-join)
[keyBy](#method-keyby)
[keys](#method-keys)
[last](#method-last)
[macro](#method-macro)
[make](#method-make)
[map](#method-map)
[mapInto](#method-mapinto)
[mapSpread](#method-mapspread)
[mapToGroups](#method-maptogroups)
[mapWithKeys](#method-mapwithkeys)
[max](#method-max)
[median](#method-median)
[merge](#method-merge)
[mergeRecursive](#method-mergerecursive)
[min](#method-min)
[mode](#method-mode)
[nth](#method-nth)
[only](#method-only)
[pad](#method-pad)
[partition](#method-partition)
[pipe](#method-pipe)
[pipeInto](#method-pipeinto)
[pipeThrough](#method-pipethrough)
[pluck](#method-pluck)
[random](#method-random)
[range](#method-range)
[reduce](#method-reduce)
[reduceInto](#method-reduce-into)
[reduceSpread](#method-reduce-spread)
[reject](#method-reject)
[replace](#method-replace)
[replaceRecursive](#method-replacerecursive)
[reverse](#method-reverse)
[search](#method-search)
[shuffle](#method-shuffle)
[skip](#method-skip)
[skipUntil](#method-skipuntil)
[skipWhile](#method-skipwhile)
[slice](#method-slice)
[sliding](#method-sliding)
[sole](#method-sole)
[some](#method-some)
[sort](#method-sort)
[sortBy](#method-sortby)
[sortByDesc](#method-sortbydesc)
[sortDesc](#method-sortdesc)
[sortKeys](#method-sortkeys)
[sortKeysDesc](#method-sortkeysdesc)
[sortKeysUsing](#method-sortkeysusing)
[split](#method-split)
[splitIn](#method-splitin)
[sum](#method-sum)
[take](#method-take)
[takeUntil](#method-takeuntil)
[takeWhile](#method-takewhile)
[tap](#method-tap)
[times](#method-times)
[toArray](#method-toarray)
[toJson](#method-tojson)
[toPrettyJson](#method-to-pretty-json)
[undot](#method-undot)
[union](#method-union)
[unique](#method-unique)
[uniqueStrict](#method-uniquestrict)
[unless](#method-unless)
[unlessEmpty](#method-unlessempty)
[unlessNotEmpty](#method-unlessnotempty)
[unwrap](#method-unwrap)
[values](#method-values)
[when](#method-when)
[whenEmpty](#method-whenempty)
[whenNotEmpty](#method-whennotempty)
[where](#method-where)
[whereStrict](#method-wherestrict)
[whereBetween](#method-wherebetween)
[whereIn](#method-wherein)
[whereInStrict](#method-whereinstrict)
[whereInstanceOf](#method-whereinstanceof)
[whereNotBetween](#method-wherenotbetween)
[whereNotIn](#method-wherenotin)
[whereNotInStrict](#method-wherenotinstrict)
[whereNotNull](#method-wherenotnull)
[whereNull](#method-wherenull)
[wrap](#method-wrap)
[zip](#method-zip)

</div>

> [!WARNING]
> 会修改集合本身的方法（例如 `shift`、`pop`、`prepend` 等）在 `LazyCollection` 类上**不**可用。

<a id="lazy-collection-methods" name="lazy-collection-methods"></a>
### 惰性集合方法

除了 `Enumerable` 契约中定义的方法外，`LazyCollection` 类还包含以下方法：

<a id="method-takeUntilTimeout" name="method-takeUntilTimeout"></a>
#### `takeUntilTimeout()`

`takeUntilTimeout` 方法会返回一个新的惰性集合，该集合将持续枚举值直到指定的时间点。超过该时间后，集合将停止枚举：

```php
$lazyCollection = LazyCollection::times(INF)
    ->takeUntilTimeout(now()->plus(minutes: 1));

$lazyCollection->each(function (int $number) {
    dump($number);

    sleep(1);
});

// 1
// 2
// ...
// 58
// 59
```

为了说明此方法的用法，假设有一个应用使用游标从数据库中提交发票。你可以定义一个每 15 分钟运行一次、且每次最多处理 14 分钟发票的[定时任务](/php/docs/13.x/scheduling)：

```php
use App\Models\Invoice;
use Illuminate\Support\Carbon;

Invoice::pending()->cursor()
    ->takeUntilTimeout(
        Carbon::createFromTimestamp(LARAVEL_START)->add(14, 'minutes')
    )
    ->each(fn (Invoice $invoice) => $invoice->submit());
```

<a id="method-tapEach" name="method-tapEach"></a>
#### `tapEach()`

`each` 方法会立即为集合中的每一项调用给定的回调，而 `tapEach` 方法只会在元素从列表中逐个被取出时才调用给定的回调：

```php
// Nothing has been dumped so far...
$lazyCollection = LazyCollection::times(INF)->tapEach(function (int $value) {
    dump($value);
});

// Three items are dumped...
$array = $lazyCollection->take(3)->all();

// 1
// 2
// 3
```

<a id="method-throttle" name="method-throttle"></a>
#### `throttle()`

`throttle` 方法会对惰性集合进行节流控制，使每个值都在等待指定的秒数后才返回。当你需要与会对传入请求进行限流的外部 API 交互时，该方法尤其有用：

```php
use App\Models\User;

User::where('vip', true)
    ->cursor()
    ->throttle(seconds: 1)
    ->each(function (User $user) {
        // Call external API...
    });
```

<a id="method-remember" name="method-remember"></a>
#### `remember()`

`remember` 方法会返回一个新的惰性集合，该集合会记住所有已经枚举过的值，并在后续对集合进行枚举时不再重复获取这些值：

```php
// No query has been executed yet...
$users = User::cursor()->remember();

// The query is executed...
// The first 5 users are hydrated from the database...
$users->take(5)->all();

// First 5 users come from the collection's cache...
// The rest are hydrated from the database...
$users->take(20)->all();
```

<a id="method-with-heartbeat" name="method-with-heartbeat"></a>
#### `withHeartbeat()`

`withHeartbeat` 方法允许你在枚举惰性集合期间按固定时间间隔执行一个回调。这对于需要定期执行维护任务的长时间运行操作（例如延长锁的有效期或发送进度更新）特别有用：

```php
use Carbon\CarbonInterval;
use Illuminate\Support\Facades\Cache;

$lock = Cache::lock('generate-reports', seconds: 60 * 5);

if ($lock->get()) {
    try {
        Report::where('status', 'pending')
            ->lazy()
            ->withHeartbeat(
                CarbonInterval::minutes(4),
                fn () => $lock->refresh()
            )
            ->each(fn ($report) => $report->process());
    } finally {
        $lock->release();
    }
}
```
