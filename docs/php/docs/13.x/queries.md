# 数据库：查询构造器

- [简介](#introduction)
- [执行数据库查询](#running-database-queries)
    - [结果分块](#chunking-results)
    - [惰性流式传输结果](#streaming-results-lazily)
    - [聚合](#aggregates)
- [Select 语句](#select-statements)
- [原生表达式](#raw-expressions)
- [表连接](#joins)
- [联合查询](#unions)
- [基础 Where 子句](#basic-where-clauses)
    - [Where 子句](#where-clauses)
    - [Or Where 子句](#or-where-clauses)
    - [Where Not 子句](#where-not-clauses)
    - [Where Any / All / None 子句](#where-any-all-none-clauses)
    - [JSON Where 子句](#json-where-clauses)
    - [其他 Where 子句](#additional-where-clauses)
    - [逻辑分组](#logical-grouping)
- [高级 Where 子句](#advanced-where-clauses)
    - [Where Exists 子句](#where-exists-clauses)
    - [子查询 Where 子句](#subquery-where-clauses)
    - [全文索引 Where 子句](#full-text-where-clauses)
    - [向量相似度子句](#vector-similarity-clauses)
- [排序、分组、Limit 和 Offset](#ordering-grouping-limit-and-offset)
    - [排序](#ordering)
    - [分组](#grouping)
    - [Limit 和 Offset](#limit-and-offset)
- [条件子句](#conditional-clauses)
- [Insert 语句](#insert-statements)
    - [Upserts](#upserts)
- [Update 语句](#update-statements)
    - [更新 JSON 列](#updating-json-columns)
    - [自增与自减](#increment-and-decrement)
- [Delete 语句](#delete-statements)
- [悲观锁](#pessimistic-locking)
- [可复用查询组件](#reusable-query-components)
- [调试](#debugging)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的数据库查询构造器为创建和执行数据库查询提供了一个便捷、流畅的接口。它可用于在应用程序中执行大多数数据库操作，并且与 Laravel 支持的所有数据库系统完美兼容。

Laravel 查询构造器使用 PDO 参数绑定来保护您的应用程序免受 SQL 注入攻击。无需对作为查询绑定传入查询构造器的字符串进行清理或转义。

> [!WARNING]
> PDO 不支持绑定列名。因此，绝不应允许用户输入决定查询所引用的列名，包括“order by”列。

<a id="running-database-queries" name="running-database-queries"></a>
## 执行数据库查询

<a id="retrieving-all-rows-from-a-table" name="retrieving-all-rows-from-a-table"></a>
#### 从表中检索所有行

您可以使用 `DB` 门面提供的 `table` 方法来开始一次查询。`table` 方法会为指定数据表返回一个流畅的查询构造器实例，允许您在该查询上链式调用更多约束条件，最后使用 `get` 方法检索查询结果：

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
        $users = DB::table('users')->get();

        return view('user.index', ['users' => $users]);
    }
}
```

`get` 方法返回一个包含查询结果的 `Illuminate\Support\Collection` 实例，其中每条结果都是 PHP `stdClass` 对象的实例。您可以通过将列作为对象的属性来访问每一列的值：

```php
use Illuminate\Support\Facades\DB;

$users = DB::table('users')->get();

foreach ($users as $user) {
    echo $user->name;
}
```

> [!NOTE]
> Laravel 集合提供了各种极其强大的方法来映射和归约数据。有关 Laravel 集合的更多信息，请查阅[集合文档](/php/docs/13.x/collections)。

<a id="retrieving-a-single-row-column-from-a-table" name="retrieving-a-single-row-column-from-a-table"></a>
#### 从表中检索单行 / 单列

如果您只需要从数据库表中检索单行数据，可以使用 `DB` 门面的 `first` 方法。该方法将返回一个单独的 `stdClass` 对象：

```php
$user = DB::table('users')->where('name', 'John')->first();

return $user->email;
```

如果您想从数据库表中检索单行数据，并在未找到匹配行时抛出 `Illuminate\Database\RecordNotFoundException`，可以使用 `firstOrFail` 方法。如果未捕获 `RecordNotFoundException`，系统会自动向客户端发回 404 HTTP 响应：

```php
$user = DB::table('users')->where('name', 'John')->firstOrFail();
```

如果您不需要整行数据，可以使用 `value` 方法从记录中提取单个值。该方法将直接返回该列的值：

```php
$email = DB::table('users')->where('name', 'John')->value('email');
```

`soleValue` 方法仅在恰好有一行匹配查询时才检索该列的值。如果未找到匹配行，将抛出 `Illuminate\Database\RecordsNotFoundException`。如果有多行匹配，将抛出 `Illuminate\Database\MultipleRecordsFoundException`：

```php
$email = DB::table('users')->where('name', 'John')->soleValue('email');
```

要通过 `id` 列的值检索单行数据，请使用 `find` 方法：

```php
$user = DB::table('users')->find(3);
```

<a id="retrieving-a-list-of-column-values" name="retrieving-a-list-of-column-values"></a>
#### 检索列值列表

如果您想检索包含单列值的 `Illuminate\Support\Collection` 实例，可以使用 `pluck` 方法。在此示例中，我们将检索用户标题的集合：

```php
use Illuminate\Support\Facades\DB;

$titles = DB::table('users')->pluck('title');

foreach ($titles as $title) {
    echo $title;
}
```

您可以通过向 `pluck` 方法提供第二个参数，来指定生成的集合应使用哪一列作为其键：

```php
$titles = DB::table('users')->pluck('title', 'name');

foreach ($titles as $name => $title) {
    echo $title;
}
```

<a id="chunking-results" name="chunking-results"></a>
### 结果分块

如果您需要处理数千条数据库记录，请考虑使用 `DB` 门面提供的 `chunk` 方法。该方法一次检索一小块结果，并将每个数据块传入一个闭包进行处理。例如，让我们每次以 100 条记录为一块来检索整个 `users` 表：

```php
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;

DB::table('users')->orderBy('id')->chunk(100, function (Collection $users) {
    foreach ($users as $user) {
        // ...
    }
});
```

您可以通过从闭包中返回 `false` 来停止处理后续的数据块：

```php
DB::table('users')->orderBy('id')->chunk(100, function (Collection $users) {
    // Process the records...

    return false;
});
```

如果您在分块检索结果的同时更新数据库记录，您的分块结果可能会以意想不到的方式发生变化。如果您计划在分块的同时更新检索到的记录，最好改用 `chunkById` 方法。该方法将根据记录的主键自动对结果进行分页：

```php
DB::table('users')->where('active', false)
    ->chunkById(100, function (Collection $users) {
        foreach ($users as $user) {
            DB::table('users')
                ->where('id', $user->id)
                ->update(['active' => true]);
        }
    });
```

由于 `chunkById` 和 `lazyById` 方法会向正在执行的查询添加它们自己的“where”条件，您通常应将自己的条件在闭包中进行[逻辑分组](#logical-grouping)：

```php
DB::table('users')->where(function ($query) {
    $query->where('credits', 1)->orWhere('credits', 2);
})->chunkById(100, function (Collection $users) {
    foreach ($users as $user) {
        DB::table('users')
            ->where('id', $user->id)
            ->update(['credits' => 3]);
    }
});
```

> [!WARNING]
> 在分块回调内部更新或删除记录时，对主键或外键的任何更改都可能影响分块查询。这可能会导致部分记录未被包含在分块结果中。

<a id="streaming-results-lazily" name="streaming-results-lazily"></a>
### 惰性流式传输结果

`lazy` 方法的工作方式与[分块方法](#chunking-results)类似，都是分块执行查询。然而，`lazy()` 方法不是将每个分块传入回调，而是返回一个 [LazyCollection](/php/docs/13.x/collections#lazy-collections)，使您能够像处理单个流一样与结果进行交互：

```php
use Illuminate\Support\Facades\DB;

DB::table('users')->orderBy('id')->lazy()->each(function (object $user) {
    // ...
});
```

同样，如果您计划在遍历检索到的记录时更新它们，最好改用 `lazyById` 或 `lazyByIdDesc` 方法。这些方法将根据记录的主键自动对结果进行分页：

```php
DB::table('users')->where('active', false)
    ->lazyById()->each(function (object $user) {
        DB::table('users')
            ->where('id', $user->id)
            ->update(['active' => true]);
    });
```

> [!WARNING]
> 在遍历记录的同时更新或删除记录时，对主键或外键的任何更改都可能影响分块查询。这可能会导致部分记录未被包含在结果中。

<a id="aggregates" name="aggregates"></a>
### 聚合

查询构造器还提供了多种用于检索聚合值的方法，例如 `count`、`max`、`min`、`avg` 和 `sum`。您可以在构建查询后调用这些方法中的任意一个：

```php
use Illuminate\Support\Facades\DB;

$users = DB::table('users')->count();

$price = DB::table('orders')->max('price');
```

当然，您也可以将这些方法与其他子句结合使用，以微调聚合值的计算方式：

```php
$price = DB::table('orders')
    ->where('finalized', 1)
    ->avg('price');
```

<a id="determining-if-records-exist" name="determining-if-records-exist"></a>
#### 判断记录是否存在

除了使用 `count` 方法来确定是否存在满足查询约束的记录之外，您还可以使用 `exists` 和 `doesntExist` 方法：

```php
if (DB::table('orders')->where('finalized', 1)->exists()) {
    // ...
}

if (DB::table('orders')->where('finalized', 1)->doesntExist()) {
    // ...
}
```

<a id="select-statements" name="select-statements"></a>
## Select 语句

<a id="specifying-a-select-clause" name="specifying-a-select-clause"></a>
#### 指定 Select 子句

您可能并不总是希望从数据库表中选择所有列。使用 `select` 方法，您可以为查询指定自定义的“select”子句：

```php
use Illuminate\Support\Facades\DB;

$users = DB::table('users')
    ->select('name', 'email as user_email')
    ->get();
```

`distinct` 方法允许您强制查询返回不重复的结果：

```php
$users = DB::table('users')->distinct()->get();
```

如果您已经有一个查询构造器实例，并且希望向其现有的 select 子句中添加一列，可以使用 `addSelect` 方法：

```php
$query = DB::table('users')->select('name');

$users = $query->addSelect('age')->get();
```

<a id="raw-expressions" name="raw-expressions"></a>
## 原生表达式

有时您可能需要在查询中插入任意字符串。要创建原生字符串表达式，您可以使用 `DB` 门面提供的 `raw` 方法：

```php
$users = DB::table('users')
    ->select(DB::raw('count(*) as user_count, status'))
    ->where('status', '<>', 1)
    ->groupBy('status')
    ->get();
```

> [!WARNING]
> 原生语句将作为字符串直接注入到查询中，因此您应极其小心，避免产生 SQL 注入漏洞。

<a id="raw-methods" name="raw-methods"></a>
### 原生方法

除了使用 `DB::raw` 方法之外，您还可以使用以下方法将原生表达式插入到查询的各个部分中。**请记住，Laravel 无法保证任何使用原生表达式的查询都能免受 SQL 注入漏洞的侵害。**

<a id="selectraw" name="selectraw"></a>
#### `selectRaw`

`selectRaw` 方法可用于替代 `addSelect(DB::raw(/* ... */))`。该方法接受一个可选的绑定数组作为其第二个参数：

```php
$orders = DB::table('orders')
    ->selectRaw('price * ? as price_with_tax', [1.0825])
    ->get();
```

<a id="whereraw-orwhereraw" name="whereraw-orwhereraw"></a>
#### `whereRaw / orWhereRaw`

`whereRaw` 和 `orWhereRaw` 方法可用于向查询中注入原生的“where”子句。这些方法接受一个可选的绑定数组作为其第二个参数：

```php
$orders = DB::table('orders')
    ->whereRaw('price > IF(state = "TX", ?, 100)', [200])
    ->get();
```

<a id="havingraw-orhavingraw" name="havingraw-orhavingraw"></a>
#### `havingRaw / orHavingRaw`

`havingRaw` 和 `orHavingRaw` 方法可用于提供原生字符串作为“having”子句的值。这些方法接受一个可选的绑定数组作为其第二个参数：

```php
$orders = DB::table('orders')
    ->select('department', DB::raw('SUM(price) as total_sales'))
    ->groupBy('department')
    ->havingRaw('SUM(price) > ?', [2500])
    ->get();
```

<a id="orderbyraw" name="orderbyraw"></a>
#### `orderByRaw`

`orderByRaw` 方法可用于提供原生字符串作为“order by”子句的值：

```php
$orders = DB::table('orders')
    ->orderByRaw('updated_at - created_at DESC')
    ->get();
```

<a id="groupbyraw" name="groupbyraw"></a>
#### `groupByRaw`

`groupByRaw` 方法可用于提供原生字符串作为 `group by` 子句的值：

```php
$orders = DB::table('orders')
    ->select('city', 'state')
    ->groupByRaw('city, state')
    ->get();
```

<a id="joins" name="joins"></a>
## 表连接

<a id="inner-join-clause" name="inner-join-clause"></a>
#### 内连接子句

查询构造器也可用于向查询中添加连接（join）子句。要执行基本的“内连接（inner join）”，可以在查询构造器实例上使用 `join` 方法。传入 `join` 方法的第一个参数是需要连接的表名，其余参数则指定连接的列约束。您甚至可以在单个查询中连接多张表：

```php
use Illuminate\Support\Facades\DB;

$users = DB::table('users')
    ->join('contacts', 'users.id', '=', 'contacts.user_id')
    ->join('orders', 'users.id', '=', 'orders.user_id')
    ->select('users.*', 'contacts.phone', 'orders.price')
    ->get();
```

<a id="left-join-right-join-clause" name="left-join-right-join-clause"></a>
#### 左连接 / 右连接子句

如果您想执行“左连接（left join）”或“右连接（right join）”而不是“内连接”，请使用 `leftJoin` 或 `rightJoin` 方法。这些方法与 `join` 方法具有相同的签名：

```php
$users = DB::table('users')
    ->leftJoin('posts', 'users.id', '=', 'posts.user_id')
    ->get();

$users = DB::table('users')
    ->rightJoin('posts', 'users.id', '=', 'posts.user_id')
    ->get();
```

<a id="cross-join-clause" name="cross-join-clause"></a>
#### 交叉连接子句

您可以使用 `crossJoin` 方法执行“交叉连接（cross join）”。交叉连接会在第一张表与被连接表之间生成笛卡尔积：

```php
$sizes = DB::table('sizes')
    ->crossJoin('colors')
    ->get();
```

<a id="advanced-join-clauses" name="advanced-join-clauses"></a>
#### 高级连接子句

您还可以指定更高级的连接子句。首先，将一个闭包作为第二个参数传入 `join` 方法。该闭包将接收一个 `Illuminate\Database\Query\JoinClause` 实例，使您可以在“join”子句上指定约束条件：

```php
DB::table('users')
    ->join('contacts', function (JoinClause $join) {
        $join->on('users.id', '=', 'contacts.user_id')->orOn(/* ... */);
    })
    ->get();
```

如果您想在连接中使用“where”子句，可以使用 `JoinClause` 实例提供的 `where` 和 `orWhere` 方法。这些方法不会比较两列，而是将列与指定值进行比较：

```php
DB::table('users')
    ->join('contacts', function (JoinClause $join) {
        $join->on('users.id', '=', 'contacts.user_id')
            ->where('contacts.user_id', '>', 5);
    })
    ->get();
```

<a id="subquery-joins" name="subquery-joins"></a>
#### 子查询连接

您可以使用 `joinSub`、`leftJoinSub` 和 `rightJoinSub` 方法将查询连接到子查询。这些方法各自接收三个参数：子查询、其表别名以及定义关联列的闭包。在此示例中，我们将检索一个用户集合，其中每条用户记录还包含该用户最近发布的博客文章的 `created_at` 时间戳：

```php
$latestPosts = DB::table('posts')
    ->select('user_id', DB::raw('MAX(created_at) as last_post_created_at'))
    ->where('is_published', true)
    ->groupBy('user_id');

$users = DB::table('users')
    ->joinSub($latestPosts, 'latest_posts', function (JoinClause $join) {
        $join->on('users.id', '=', 'latest_posts.user_id');
    })->get();
```

<a id="lateral-joins" name="lateral-joins"></a>
#### 横向连接

> [!WARNING]
> 横向连接（Lateral joins）目前受 PostgreSQL、MySQL >= 8.0.14 和 SQL Server 支持。

您可以使用 `joinLateral` 和 `leftJoinLateral` 方法对子查询执行“横向连接（lateral join）”。这些方法各自接收两个参数：子查询及其表别名。连接条件应在给定子查询的 `where` 子句中指定。横向连接会针对每一行进行求值，并且可以引用子查询外部的列。

在此示例中，我们将检索一个用户集合以及每位用户最近的三篇博客文章。每位用户在结果集中最多可产生三行：每行对应其最近的一篇博客文章。连接条件通过子查询中的 `whereColumn` 子句指定，用以引用当前的用户行：

```php
$latestPosts = DB::table('posts')
    ->select('id as post_id', 'title as post_title', 'created_at as post_created_at')
    ->whereColumn('user_id', 'users.id')
    ->orderBy('created_at', 'desc')
    ->limit(3);

$users = DB::table('users')
    ->joinLateral($latestPosts, 'latest_posts')
    ->get();
```

<a id="unions" name="unions"></a>
## 联合查询

查询构造器还提供了一种便捷的方法来将两个或多个查询“联合（union）”在一起。例如，您可以创建一个初始查询，并使用 `union` 方法将其与更多查询联合：

```php
use Illuminate\Support\Facades\DB;

$usersWithoutFirstName = DB::table('users')
    ->whereNull('first_name');

$users = DB::table('users')
    ->whereNull('last_name')
    ->union($usersWithoutFirstName)
    ->get();
```

除了 `union` 方法之外，查询构造器还提供了 `unionAll` 方法。使用 `unionAll` 方法合并的查询不会去除重复的结果。`unionAll` 方法与 `union` 方法具有相同的方法签名。

<a id="basic-where-clauses" name="basic-where-clauses"></a>
## 基础 Where 子句
<a id="where-clauses" name="where-clauses"></a>
### Where 子句

你可以使用查询构造器的 `where` 方法向查询添加 "where" 子句。最基本的 `where` 方法调用需要三个参数。第一个参数是列名，第二个参数是操作符（可以是数据库支持的任意操作符），第三个参数是要与列的值进行比较的值。

例如，以下查询用于检索 `votes` 列的值等于 `100` 且 `age` 列的值大于 `35` 的用户：

```php
$users = DB::table('users')
    ->where('votes', '=', 100)
    ->where('age', '>', 35)
    ->get();
```

为了方便起见，如果你想验证某列是否 `=` 给定的值，可以直接将该值作为第二个参数传递给 `where` 方法。Laravel 会默认你要使用 `=` 操作符：

```php
$users = DB::table('users')->where('votes', 100)->get();
```

你还可以向 `where` 方法传递一个关联数组，以快速对多个列进行查询：

```php
$users = DB::table('users')->where([
    'first_name' => 'Jane',
    'last_name' => 'Doe',
])->get();
```

如前所述，你可以使用数据库系统支持的任何操作符：

```php
$users = DB::table('users')
    ->where('votes', '>=', 100)
    ->get();

$users = DB::table('users')
    ->where('votes', '<>', 100)
    ->get();

$users = DB::table('users')
    ->where('name', 'like', 'T%')
    ->get();
```

你还可以向 `where` 方法传递一个条件数组。数组中的每个元素都应是一个包含通常传递给 `where` 方法的三个参数的数组：

```php
$users = DB::table('users')->where([
    ['status', '=', '1'],
    ['subscribed', '<>', '1'],
])->get();
```

> [!WARNING]
> PDO 不支持绑定列名。因此，绝对不要允许用户输入决定查询所引用的列名，包括 "order by" 的列名。

> [!WARNING]
> MySQL 和 MariaDB 在进行字符串与数字的比较时，会自动将字符串转换为整数。在此过程中，非数字字符串会被转换为 `0`，这可能会导致意外结果。例如，如果你的表有一个 `secret` 列，值为 `aaa`，而你运行了 `User::where('secret', 0)`，该行数据将被返回。为避免这种情况，请确保在查询中使用所有值之前，将其类型转换为适当的类型。

<a id="or-where-clauses" name="or-where-clauses"></a>
### Or Where 子句

链式调用查询构造器的 `where` 方法时，这些 "where" 子句会使用 `and` 操作符连接在一起。不过，你可以使用 `orWhere` 方法通过 `or` 操作符向查询添加子句。`orWhere` 方法接受与 `where` 方法相同的参数：

```php
$users = DB::table('users')
    ->where('votes', '>', 100)
    ->orWhere('name', 'John')
    ->get();
```

如果你需要在括号内对 "or" 条件进行分组，可以将一个闭包作为第一个参数传递给 `orWhere` 方法：

```php
use Illuminate\Database\Query\Builder;

$users = DB::table('users')
    ->where('votes', '>', 100)
    ->orWhere(function (Builder $query) {
        $query->where('name', 'Abigail')
            ->where('votes', '>', 50);
        })
    ->get();
```

上面的示例将生成以下 SQL：

```sql
select * from users where votes > 100 or (name = 'Abigail' and votes > 50)
```

> [!WARNING]
> 你应该始终对 `orWhere` 调用进行分组，以避免在应用全局作用域时出现意外行为。

<a id="where-not-clauses" name="where-not-clauses"></a>
### Where Not 子句

`whereNot` 和 `orWhereNot` 方法可用于对一组给定的查询约束条件取反。例如，以下查询将排除处于清仓状态或价格低于十的产品：

```php
$products = DB::table('products')
    ->whereNot(function (Builder $query) {
        $query->where('clearance', true)
            ->orWhere('price', '<', 10);
        })
    ->get();
```

<a id="where-any-all-none-clauses" name="where-any-all-none-clauses"></a>
### Where Any / All / None 子句

有时你可能需要对多个列应用相同的查询约束条件。例如，你可能希望检索给定列表中任意列 `LIKE` 给定值的所有记录。你可以使用 `whereAny` 方法来实现这一点：

```php
$users = DB::table('users')
    ->where('active', true)
    ->whereAny([
        'name',
        'email',
        'phone',
    ], 'like', 'Example%')
    ->get();
```

上面的查询将生成以下 SQL：

```sql
SELECT *
FROM users
WHERE active = true AND (
    name LIKE 'Example%' OR
    email LIKE 'Example%' OR
    phone LIKE 'Example%'
)
```

同样，可以使用 `whereAll` 方法来检索所有给定列都匹配给定约束条件的记录：

```php
$posts = DB::table('posts')
    ->where('published', true)
    ->whereAll([
        'title',
        'content',
    ], 'like', '%Laravel%')
    ->get();
```

上面的查询将生成以下 SQL：

```sql
SELECT *
FROM posts
WHERE published = true AND (
    title LIKE '%Laravel%' AND
    content LIKE '%Laravel%'
)
```

可以使用 `whereNone` 方法来检索没有任何给定列匹配给定约束条件的记录：

```php
$albums = DB::table('albums')
    ->where('published', true)
    ->whereNone([
        'title',
        'lyrics',
        'tags',
    ], 'like', '%explicit%')
    ->get();
```

上面的查询将生成以下 SQL：

```sql
SELECT *
FROM albums
WHERE published = true AND NOT (
    title LIKE '%explicit%' OR
    lyrics LIKE '%explicit%' OR
    tags LIKE '%explicit%'
)
```

<a id="json-where-clauses" name="json-where-clauses"></a>
### JSON Where 子句

Laravel 还支持在提供 JSON 列类型支持的数据库上查询 JSON 列类型。目前包括 MariaDB 10.3+、MySQL 8.0+、PostgreSQL 12.0+、SQL Server 2017+ 以及 SQLite 3.39.0+。要查询 JSON 列，请使用 `->` 操作符：

```php
$users = DB::table('users')
    ->where('preferences->dining->meal', 'salad')
    ->get();

$users = DB::table('users')
    ->whereIn('preferences->dining->meal', ['pasta', 'salad', 'sandwiches'])
    ->get();
```

你可以使用 `whereJsonContains` 和 `whereJsonDoesntContain` 方法来查询 JSON 数组：

```php
$users = DB::table('users')
    ->whereJsonContains('options->languages', 'en')
    ->get();

$users = DB::table('users')
    ->whereJsonDoesntContain('options->languages', 'en')
    ->get();
```

如果你的应用使用的是 MariaDB、MySQL 或 PostgreSQL 数据库，可以向 `whereJsonContains` 和 `whereJsonDoesntContain` 方法传递一个值数组：

```php
$users = DB::table('users')
    ->whereJsonContains('options->languages', ['en', 'de'])
    ->get();

$users = DB::table('users')
    ->whereJsonDoesntContain('options->languages', ['en', 'de'])
    ->get();
```

此外，你还可以使用 `whereJsonContainsKey` 或 `whereJsonDoesntContainKey` 方法来检索包含或不包含某个 JSON 键的结果：

```php
$users = DB::table('users')
    ->whereJsonContainsKey('preferences->dietary_requirements')
    ->get();

$users = DB::table('users')
    ->whereJsonDoesntContainKey('preferences->dietary_requirements')
    ->get();
```

最后，你可以使用 `whereJsonLength` 方法按长度查询 JSON 数组：

```php
$users = DB::table('users')
    ->whereJsonLength('options->languages', 0)
    ->get();

$users = DB::table('users')
    ->whereJsonLength('options->languages', '>', 1)
    ->get();
```

<a id="additional-where-clauses" name="additional-where-clauses"></a>
### 其他 Where 子句

**whereLike / orWhereLike / whereNotLike / orWhereNotLike**

`whereLike` 方法允许你向查询添加用于模式匹配的 "LIKE" 子句。这些方法提供了一种与数据库无关的字符串匹配查询方式，并支持切换是否区分大小写。默认情况下，字符串匹配不区分大小写：

```php
$users = DB::table('users')
    ->whereLike('name', '%John%')
    ->get();
```

你可以通过 `caseSensitive` 参数启用区分大小写的搜索：

```php
$users = DB::table('users')
    ->whereLike('name', '%John%', caseSensitive: true)
    ->get();
```

`orWhereLike` 方法允许你添加带有 LIKE 条件的 "or" 子句：

```php
$users = DB::table('users')
    ->where('votes', '>', 100)
    ->orWhereLike('name', '%John%')
    ->get();
```

`whereNotLike` 方法允许你向查询添加 "NOT LIKE" 子句：

```php
$users = DB::table('users')
    ->whereNotLike('name', '%John%')
    ->get();
```

同样，你可以使用 `orWhereNotLike` 添加带有 NOT LIKE 条件的 "or" 子句：

```php
$users = DB::table('users')
    ->where('votes', '>', 100)
    ->orWhereNotLike('name', '%John%')
    ->get();
```

> [!WARNING]
> `whereLike` 的区分大小写搜索选项目前在 SQL Server 上不受支持。

**whereIn / whereNotIn / orWhereIn / orWhereNotIn**

`whereIn` 方法用于验证给定列的值是否包含在给定的数组中：

```php
$users = DB::table('users')
    ->whereIn('id', [1, 2, 3])
    ->get();
```

`whereNotIn` 方法用于验证给定列的值是否不包含在给定的数组中：

```php
$users = DB::table('users')
    ->whereNotIn('id', [1, 2, 3])
    ->get();
```

你也可以将一个查询对象作为 `whereIn` 方法的第二个参数提供：

```php
$activeUsers = DB::table('users')->select('id')->where('is_active', 1);

$comments = DB::table('comments')
    ->whereIn('user_id', $activeUsers)
    ->get();
```

上面的示例将生成以下 SQL：

```sql
select * from comments where user_id in (
    select id
    from users
    where is_active = 1
)
```

> [!NOTE]
> 如果你向查询中添加了大量整数绑定数组，可以使用 `whereIntegerInRaw` 或 `whereIntegerNotInRaw` 方法来大幅减少内存占用。

**whereBetween / orWhereBetween**

`whereBetween` 方法用于验证某列的值是否介于两个值之间：

```php
$users = DB::table('users')
    ->whereBetween('votes', [1, 100])
    ->get();
```

**whereNotBetween / orWhereNotBetween**

`whereNotBetween` 方法用于验证某列的值是否位于两个值之外：

```php
$users = DB::table('users')
    ->whereNotBetween('votes', [1, 100])
    ->get();
```

**whereBetweenColumns / whereNotBetweenColumns / orWhereBetweenColumns / orWhereNotBetweenColumns**

`whereBetweenColumns` 方法用于验证某列的值是否介于同一数据表行中另外两列的值之间：

```php
$patients = DB::table('patients')
    ->whereBetweenColumns('weight', ['minimum_allowed_weight', 'maximum_allowed_weight'])
    ->get();
```

`whereNotBetweenColumns` 方法用于验证某列的值是否位于同一数据表行中另外两列的值之外：

```php
$patients = DB::table('patients')
    ->whereNotBetweenColumns('weight', ['minimum_allowed_weight', 'maximum_allowed_weight'])
    ->get();
```

**whereValueBetween / whereValueNotBetween / orWhereValueBetween / orWhereValueNotBetween**

`whereValueBetween` 方法用于验证给定的值是否介于同一数据表行中两个同类型列的值之间：

```php
$products = DB::table('products')
    ->whereValueBetween(100, ['min_price', 'max_price'])
    ->get();
```

`whereValueNotBetween` 方法用于验证给定的值是否位于同一数据表行中两列的值之外：

```php
$products = DB::table('products')
    ->whereValueNotBetween(100, ['min_price', 'max_price'])
    ->get();
```

**whereNull / whereNotNull / orWhereNull / orWhereNotNull**

`whereNull` 方法用于验证给定列的值是否为 `NULL`：

```php
$users = DB::table('users')
    ->whereNull('updated_at')
    ->get();
```

`whereNotNull` 方法用于验证列的值是否不为 `NULL`：

```php
$users = DB::table('users')
    ->whereNotNull('updated_at')
    ->get();
```

**whereNullSafeEquals / orWhereNullSafeEquals**

`whereNullSafeEquals` 和 `orWhereNullSafeEquals` 方法可用于将列的值与给定值进行比较，同时将两个 `NULL` 值视为相等：

```php
$lastLoginIp = $request->input('last_login_ip');

$users = DB::table('users')
    ->whereNullSafeEquals('last_login_ip', $lastLoginIp)
    ->get();
```

**whereDate / whereMonth / whereDay / whereYear / whereTime**

`whereDate` 方法可用于将列的值与日期进行比较：

```php
$users = DB::table('users')
    ->whereDate('created_at', '2016-12-31')
    ->get();
```

`whereMonth` 方法可用于将列的值与特定月份进行比较：

```php
$users = DB::table('users')
    ->whereMonth('created_at', '12')
    ->get();
```

`whereDay` 方法可用于将列的值与某个月中的特定日期进行比较：

```php
$users = DB::table('users')
    ->whereDay('created_at', '31')
    ->get();
```

`whereYear` 方法可用于将列的值与特定年份进行比较：

```php
$users = DB::table('users')
    ->whereYear('created_at', '2016')
    ->get();
```

`whereTime` 方法可用于将列的值与特定时间进行比较：

```php
$users = DB::table('users')
    ->whereTime('created_at', '=', '11:20:45')
    ->get();
```

**wherePast / whereFuture / whereToday / whereBeforeToday / whereAfterToday**

`wherePast` 和 `whereFuture` 方法可用于判断列的值是在过去还是将来：

```php
$invoices = DB::table('invoices')
    ->wherePast('due_at')
    ->get();

$invoices = DB::table('invoices')
    ->whereFuture('due_at')
    ->get();
```

`whereNowOrPast` 和 `whereNowOrFuture` 方法可用于判断列的值是在过去还是将来（包含当前日期和时间）：

```php
$invoices = DB::table('invoices')
    ->whereNowOrPast('due_at')
    ->get();

$invoices = DB::table('invoices')
    ->whereNowOrFuture('due_at')
    ->get();
```

`whereToday`、`whereBeforeToday` 和 `whereAfterToday` 方法可分别用于判断列的值是今天、今天之前还是今天之后：

```php
$invoices = DB::table('invoices')
    ->whereToday('due_at')
    ->get();

$invoices = DB::table('invoices')
    ->whereBeforeToday('due_at')
    ->get();

$invoices = DB::table('invoices')
    ->whereAfterToday('due_at')
    ->get();
```

同样，`whereTodayOrBefore` 和 `whereTodayOrAfter` 方法可用于判断列的值是在今天之前还是今天之后（包含今天日期）：

```php
$invoices = DB::table('invoices')
    ->whereTodayOrBefore('due_at')
    ->get();

$invoices = DB::table('invoices')
    ->whereTodayOrAfter('due_at')
    ->get();
```

**whereColumn / orWhereColumn**

`whereColumn` 方法可用于验证两列是否相等：

```php
$users = DB::table('users')
    ->whereColumn('first_name', 'last_name')
    ->get();
```

你还可以向 `whereColumn` 方法传递一个比较操作符：

```php
$users = DB::table('users')
    ->whereColumn('updated_at', '>', 'created_at')
    ->get();
```

你还可以向 `whereColumn` 方法传递一个列比较数组。这些条件将使用 `and` 操作符连接：

```php
$users = DB::table('users')
    ->whereColumn([
        ['first_name', '=', 'last_name'],
        ['updated_at', '>', 'created_at'],
    ])->get();
```

<a id="logical-grouping" name="logical-grouping"></a>
### 逻辑分组

有时你可能需要将多个 "where" 子句分组在括号内，以实现查询所需的逻辑分组。事实上，你通常应该始终将 `orWhere` 方法调用放在括号内进行分组，以避免出现意外的查询行为。为此，你可以向 `where` 方法传递一个闭包：

```php
$users = DB::table('users')
    ->where('name', '=', 'John')
    ->where(function (Builder $query) {
        $query->where('votes', '>', 100)
            ->orWhere('title', '=', 'Admin');
    })
    ->get();
```

如你所见，向 `where` 方法传递闭包会指示查询构造器开启一个约束组。该闭包将接收一个查询构造器实例，你可以使用它来设置应包含在括号组内的约束条件。上面的示例将生成以下 SQL：

```sql
select * from users where name = 'John' and (votes > 100 or title = 'Admin')
```

> [!WARNING]
> 你应该始终对 `orWhere` 调用进行分组，以避免在应用全局作用域时出现意外行为。

<a id="advanced-where-clauses" name="advanced-where-clauses"></a>
## 高级 Where 子句

<a id="where-exists-clauses" name="where-exists-clauses"></a>
### Where Exists 子句

`whereExists` 方法允许你编写 "where exists" SQL 子句。`whereExists` 方法接受一个闭包，该闭包将接收一个查询构造器实例，允许你定义应放在 "exists" 子句内部的查询：

```php
$users = DB::table('users')
    ->whereExists(function (Builder $query) {
        $query->select(DB::raw(1))
            ->from('orders')
            ->whereColumn('orders.user_id', 'users.id');
    })
    ->get();
```

或者，你也可以向 `whereExists` 方法提供一个查询对象来替代闭包：

```php
$orders = DB::table('orders')
    ->select(DB::raw(1))
    ->whereColumn('orders.user_id', 'users.id');

$users = DB::table('users')
    ->whereExists($orders)
    ->get();
```

上面的两个示例都将生成以下 SQL：

```sql
select * from users
where exists (
    select 1
    from orders
    where orders.user_id = users.id
)
```

<a id="subquery-where-clauses" name="subquery-where-clauses"></a>
### 子查询 Where 子句

有时你可能需要构造一个将子查询结果与给定值进行比较的 "where" 子句。你可以通过向 `where` 方法传递一个闭包和一个值来实现这一点。例如，以下查询将检索所有拥有指定类型近期 "membership" 的用户：

```php
use App\Models\User;
use Illuminate\Database\Query\Builder;

$users = User::where(function (Builder $query) {
    $query->select('type')
        ->from('membership')
        ->whereColumn('membership.user_id', 'users.id')
        ->orderByDesc('membership.start_date')
        ->limit(1);
}, 'Pro')->get();
```

或者，你可能需要构造一个将某列与子查询结果进行比较的 "where" 子句。你可以通过向 `where` 方法传递列、操作符和闭包来实现这一点。例如，以下查询将检索金额低于平均值的所有收入记录：

```php
use App\Models\Income;
use Illuminate\Database\Query\Builder;

$incomes = Income::where('amount', '<', function (Builder $query) {
    $query->selectRaw('avg(i.amount)')->from('incomes as i');
})->get();
```

<a id="full-text-where-clauses" name="full-text-where-clauses"></a>
### 全文检索 Where 子句

> [!WARNING]
> 全文检索 where 子句目前受 MariaDB、MySQL 和 PostgreSQL 支持。

`whereFullText` 和 `orWhereFullText` 方法可用于为具有[全文索引](/php/docs/13.x/migrations#available-index-types)的列添加全文检索 "where" 子句。Laravel 会将这些方法转换为底层数据库系统对应的适当 SQL。例如，对于使用 MariaDB 或 MySQL 的应用，将会生成 `MATCH AGAINST` 子句：

```php
$users = DB::table('users')
    ->whereFullText('bio', 'web developer')
    ->get();
```

<a id="vector-similarity-clauses" name="vector-similarity-clauses"></a>
### 向量相似度子句

> [!NOTE]
> 向量相似度子句目前在使用 `pgvector` 扩展的 PostgreSQL 连接以及 MariaDB 11.7 或更高版本上受支持。有关定义向量列和索引的信息，请参阅[数据库迁移文档](/php/docs/13.x/migrations#available-column-types)。

`whereVectorSimilarTo` 方法根据与给定向量的余弦相似度来过滤结果，并按相关性对结果进行排序。`minSimilarity` 阈值应为一个介于 `0.0` 和 `1.0` 之间的值，其中 `1.0` 表示完全相同：

```php
$documents = DB::table('documents')
    ->whereVectorSimilarTo('embedding', $queryEmbedding, minSimilarity: 0.4)
    ->limit(10)
    ->get();
```

当将纯字符串作为向量参数传入时，Laravel 会自动使用 [Laravel AI SDK](/php/docs/13.x/ai-sdk#embeddings) 为其生成向量嵌入（embeddings）：

```php
$documents = DB::table('documents')
    ->whereVectorSimilarTo('embedding', 'Best wineries in Napa Valley')
    ->limit(10)
    ->get();
```

默认情况下，`whereVectorSimilarTo` 还会按距离对结果进行排序（最相似的排在最前面）。你可以通过将 `false` 作为 `order` 参数传递来禁用此排序：

```php
$documents = DB::table('documents')
    ->whereVectorSimilarTo('embedding', $queryEmbedding, minSimilarity: 0.4, order: false)
    ->orderBy('created_at', 'desc')
    ->limit(10)
    ->get();
```

如果需要更精细的控制，你可以独立使用 `selectVectorDistance`、`whereVectorDistanceLessThan` 和 `orderByVectorDistance` 方法：

```php
$documents = DB::table('documents')
    ->select('*')
    ->selectVectorDistance('embedding', $queryEmbedding, as: 'distance')
    ->whereVectorDistanceLessThan('embedding', $queryEmbedding, maxDistance: 0.3)
    ->orderByVectorDistance('embedding', $queryEmbedding)
    ->limit(10)
    ->get();
```

使用 PostgreSQL 时，必须先加载 `pgvector` 扩展，然后才能创建 `vector` 列：

```php
Schema::ensureVectorExtensionExists();
```

<a id="ordering-grouping-limit-and-offset" name="ordering-grouping-limit-and-offset"></a>
## 排序、分组、Limit 与 Offset

<a id="ordering" name="ordering"></a>
### 排序

<a id="orderby" name="orderby"></a>
#### `orderBy` 方法

`orderBy` 方法允许你按给定列对查询结果进行排序。`orderBy` 方法接受的第一个参数应该是你要排序的列，而第二个参数决定排序方向，可以是 `asc` 或 `desc`：

```php
$users = DB::table('users')
    ->orderBy('name', 'desc')
    ->get();
```

要按多个列排序，只需根据需要多次调用 `orderBy` 即可：

```php
$users = DB::table('users')
    ->orderBy('name', 'desc')
    ->orderBy('email', 'asc')
    ->get();
```

排序方向是可选的，默认为升序。如果你想按降序排序，可以为 `orderBy` 方法指定第二个参数，或者直接使用 `orderByDesc`：

```php
$users = DB::table('users')
    ->orderByDesc('verified_at')
    ->get();
```

最后，使用 `->` 操作符，可以按 JSON 列中的某个值对结果进行排序：

```php
$corporations = DB::table('corporations')
    ->where('country', 'US')
    ->orderBy('location->state')
    ->get();
```

<a id="latest-oldest" name="latest-oldest"></a>
#### `latest` 与 `oldest` 方法

`latest` 和 `oldest` 方法允许你轻松地按日期对结果进行排序。默认情况下，结果将按数据表的 `created_at` 列排序。或者，你可以传递希望用于排序的列名：

```php
$user = DB::table('users')
    ->latest()
    ->first();
```
<a id="sequence-ordering" name="sequence-ordering"></a>
#### 序列排序

`inOrderOf` 方法允许你使用一组值序列（例如字符串或枚举）对查询结果进行排序：

```php
$orders = DB::table('orders')
    ->inOrderOf('status', [OrderStatus::Shipped, OrderStatus::Delivered, OrderStatus::Cancelled])
    ->get();
```

<a id="random-ordering" name="random-ordering"></a>
#### 随机排序

`inRandomOrder` 方法可用于对查询结果进行随机排序。例如，你可以使用此方法获取一个随机用户：

```php
$randomUser = DB::table('users')
    ->inRandomOrder()
    ->first();
```

<a id="removing-existing-orderings" name="removing-existing-orderings"></a>
#### 移除已有排序

`reorder` 方法用于移除此前已应用于查询的所有“order by”子句：

```php
$query = DB::table('users')->orderBy('name');

$unorderedUsers = $query->reorder()->get();
```

你可以在调用 `reorder` 方法时传入字段和排序方向，从而移除所有现有的“order by”子句并对查询应用全新的排序：

```php
$query = DB::table('users')->orderBy('name');

$usersOrderedByEmail = $query->reorder('email', 'desc')->get();
```

为方便起见，你也可以使用 `reorderDesc` 方法按降序重新排列查询结果：

```php
$query = DB::table('users')->orderBy('name');

$usersOrderedByEmail = $query->reorderDesc('email')->get();
```

<a id="grouping" name="grouping"></a>
### 分组

<a id="groupby-having" name="groupby-having"></a>
#### `groupBy` 与 `having` 方法

正如你所预期的那样，`groupBy` 和 `having` 方法可用于对查询结果进行分组。`having` 方法的签名与 `where` 方法类似：

```php
$users = DB::table('users')
    ->groupBy('account_id')
    ->having('account_id', '>', 100)
    ->get();
```

你可以使用 `havingBetween` 方法在给定范围内过滤结果：

```php
$report = DB::table('orders')
    ->selectRaw('count(id) as number_of_orders, customer_id')
    ->groupBy('customer_id')
    ->havingBetween('number_of_orders', [5, 15])
    ->get();
```

你可以向 `groupBy` 方法传入多个参数，以按多个字段进行分组：

```php
$users = DB::table('users')
    ->groupBy('first_name', 'status')
    ->having('account_id', '>', 100)
    ->get();
```

要构建更高级的 `having` 语句，请参阅 [havingRaw](#raw-methods) 方法。

<a id="limit-and-offset" name="limit-and-offset"></a>
### Limit 与 Offset

你可以使用 `limit` 和 `offset` 方法来限制查询返回的结果数量，或在查询中跳过指定数量的结果：

```php
$users = DB::table('users')
    ->offset(10)
    ->limit(5)
    ->get();
```

<a id="conditional-clauses" name="conditional-clauses"></a>
## 条件子句

有时你可能希望仅在满足另一条件时才将某些查询子句应用于查询。例如，你可能只希望在传入的 HTTP 请求中存在给定输入值时才应用 `where` 语句。你可以使用 `when` 方法来实现这一点：

```php
$role = $request->input('role');

$users = DB::table('users')
    ->when($role, function (Builder $query, string $role) {
        $query->where('role_id', $role);
    })
    ->get();
```

`when` 方法仅在第一个参数为 `true` 时才执行给定的闭包。如果第一个参数为 `false`，则不会执行该闭包。因此，在上面的示例中，只有当传入请求中存在 `role` 字段且其求值为 `true` 时，传给 `when` 方法的闭包才会被调用。

你可以将另一个闭包作为第三个参数传给 `when` 方法。只有当第一个参数求值为 `false` 时，才会执行该闭包。为了说明如何使用这一特性，我们将用它来配置查询的默认排序：

```php
$sortByVotes = $request->boolean('sort_by_votes');

$users = DB::table('users')
    ->when($sortByVotes, function (Builder $query, bool $sortByVotes) {
        $query->orderBy('votes');
    }, function (Builder $query) {
        $query->orderBy('name');
    })
    ->get();
```

<a id="insert-statements" name="insert-statements"></a>
## 插入语句

查询构造器还提供了 `insert` 方法，可用于向数据库表中插入记录。`insert` 方法接收一个包含字段名与值的数组：

```php
DB::table('users')->insert([
    'email' => 'kayla@example.com',
    'votes' => 0
]);
```

你可以通过传入二维数组一次性插入多条记录。每个数组代表一条应插入表中的记录：

```php
DB::table('users')->insert([
    ['email' => 'picard@example.com', 'votes' => 0],
    ['email' => 'janeway@example.com', 'votes' => 0],
]);
```

`insertOrIgnore` 方法会在向数据库插入记录时忽略错误。使用此方法时，请注意重复记录错误将被忽略，且根据数据库引擎的不同，其他类型的错误也可能会被忽略。例如，`insertOrIgnore` 将[绕过 MySQL 的严格模式](https://dev.mysql.com/doc/refman/en/sql-mode.html#ignore-effect-on-execution)：

```php
DB::table('users')->insertOrIgnore([
    ['id' => 1, 'email' => 'sisko@example.com'],
    ['id' => 2, 'email' => 'archer@example.com'],
]);
```

`insertUsing` 方法会在使用子查询确定要插入的数据的同时，向表中插入新记录：

```php
DB::table('pruned_users')->insertUsing([
    'id', 'name', 'email', 'email_verified_at'
], DB::table('users')->select(
    'id', 'name', 'email', 'email_verified_at'
)->where('updated_at', '<=', now()->minus(months: 1)));
```

<a id="auto-incrementing-ids" name="auto-incrementing-ids"></a>
#### 自增 ID

如果表拥有自增 ID，可以使用 `insertGetId` 方法插入记录并获取该 ID：

```php
$id = DB::table('users')->insertGetId(
    ['email' => 'john@example.com', 'votes' => 0]
);
```

> [!WARNING]
> 使用 PostgreSQL 时，`insertGetId` 方法预期自增字段名为 `id`。如果你想从其他“序列（sequence）”获取 ID，可以将字段名作为第二个参数传给 `insertGetId` 方法。

<a id="upserts" name="upserts"></a>
### Upsert（更新或插入）

`upsert` 方法会插入不存在的记录，并使用你指定的新值更新已存在的记录。该方法的第一个参数包含要插入或更新的值，第二个参数列出了用于在关联表中唯一标识记录的字段，第三个也是最后一个参数是一个数组，指定当数据库中已存在匹配记录时应更新哪些字段：

```php
DB::table('flights')->upsert(
    [
        ['departure' => 'Oakland', 'destination' => 'San Diego', 'price' => 99],
        ['departure' => 'Chicago', 'destination' => 'New York', 'price' => 150]
    ],
    ['departure', 'destination'],
    ['price']
);
```

在上面的示例中，Laravel 会尝试插入两条记录。如果已经存在具有相同 `departure` 和 `destination` 字段值的记录，Laravel 将更新该记录的 `price` 字段。

> [!WARNING]
> 除 SQL Server 外，所有数据库都要求 `upsert` 方法第二个参数中的字段具有“primary（主键）”或“unique（唯一）”索引。此外，MariaDB 和 MySQL 数据库驱动会忽略 `upsert` 方法的第二个参数，始终使用表的“primary”和“unique”索引来检测已存在的记录。

<a id="update-statements" name="update-statements"></a>
## 更新语句

除了向数据库中插入记录外，查询构造器还可以使用 `update` 方法更新现有记录。与 `insert` 方法类似，`update` 方法接收一个包含要更新字段及其值的键值对数组。`update` 方法返回受影响的行数。你可以使用 `where` 子句约束 `update` 查询：

```php
$affected = DB::table('users')
    ->where('id', 1)
    ->update(['votes' => 1]);
```

<a id="update-or-insert" name="update-or-insert"></a>
#### 更新或插入

有时你可能希望更新数据库中的现有记录，或者在不存在匹配记录时创建该记录。在这种情况下，可以使用 `updateOrInsert` 方法。`updateOrInsert` 方法接收两个参数：用于查找记录的条件数组，以及指示要更新字段的键值对数组。

`updateOrInsert` 方法会尝试使用第一个参数中的字段和值来定位匹配的数据库记录。如果记录存在，则使用第二个参数中的值进行更新；如果找不到该记录，则会使用合并了两个参数属性的新属性插入一条新记录：

```php
DB::table('users')
    ->updateOrInsert(
        ['email' => 'john@example.com', 'name' => 'John'],
        ['votes' => '2']
    );
```

你可以向 `updateOrInsert` 方法提供一个闭包，以根据匹配记录是否存在来自定义要更新或插入到数据库中的属性：

```php
DB::table('users')->updateOrInsert(
    ['user_id' => $user_id],
    fn ($exists) => $exists ? [
        'name' => $data['name'],
        'email' => $data['email'],
    ] : [
        'name' => $data['name'],
        'email' => $data['email'],
        'marketable' => true,
    ],
);
```

<a id="updating-json-columns" name="updating-json-columns"></a>
### 更新 JSON 字段

更新 JSON 字段时，应使用 `->` 语法来更新 JSON 对象中对应的键。MariaDB 10.3+、MySQL 5.7+ 和 PostgreSQL 9.5+ 支持此操作：

```php
$affected = DB::table('users')
    ->where('id', 1)
    ->update(['options->enabled' => true]);
```

<a id="increment-and-decrement" name="increment-and-decrement"></a>
### 自增与自减

查询构造器还提供了用于递增或递减指定字段值的便捷方法。这两个方法都至少接收一个参数：要修改的字段。还可以提供第二个参数，用于指定字段递增或递减的数量：

```php
DB::table('users')->increment('votes');

DB::table('users')->increment('votes', 5);

DB::table('users')->decrement('votes');

DB::table('users')->decrement('votes', 5);
```

如有需要，你还可以指定在自增或自减操作期间要更新的其他字段：

```php
DB::table('users')->increment('votes', 1, ['name' => 'John']);
```

此外，你可以使用 `incrementEach` 和 `decrementEach` 方法一次性递增或递减多个字段：

```php
DB::table('users')->incrementEach([
    'votes' => 5,
    'balance' => 100,
]);
```

<a id="delete-statements" name="delete-statements"></a>
## 删除语句

查询构造器的 `delete` 方法可用于从表中删除记录。`delete` 方法返回受影响的行数。你可以在调用 `delete` 方法之前添加“where”子句来约束 `delete` 语句：

```php
$deleted = DB::table('users')->delete();

$deleted = DB::table('users')->where('votes', '>', 100)->delete();
```

<a id="pessimistic-locking" name="pessimistic-locking"></a>
## 悲观锁

查询构造器还包含几个函数，可帮助你在执行 `select` 语句时实现“悲观锁”。要使用“共享锁”执行语句，可以调用 `sharedLock` 方法。共享锁会防止选中的行在你的事务提交之前被修改：

```php
DB::table('users')
    ->where('votes', '>', 100)
    ->sharedLock()
    ->get();
```

或者，你也可以使用 `lockForUpdate` 方法。“for update”锁会防止选中的记录被修改，也防止它们被其他共享锁选中：

```php
DB::table('users')
    ->where('votes', '>', 100)
    ->lockForUpdate()
    ->get();
```

虽然并非强制要求，但建议将悲观锁包裹在[事务](/php/docs/13.x/database#database-transactions)中。这能确保检索到的数据在整个操作完成之前在数据库中保持不被更改。如果发生失败，事务将自动回滚所有更改并释放锁：

```php
DB::transaction(function () {
    $sender = DB::table('users')
        ->lockForUpdate()
        ->find(1);

    $receiver = DB::table('users')
        ->lockForUpdate()
        ->find(2);

    if ($sender->balance < 100) {
        throw new RuntimeException('Balance too low.');
    }

    DB::table('users')
        ->where('id', $sender->id)
        ->update([
            'balance' => $sender->balance - 100
        ]);

    DB::table('users')
        ->where('id', $receiver->id)
        ->update([
            'balance' => $receiver->balance + 100
        ]);
});
```

<a id="reusable-query-components" name="reusable-query-components"></a>
## 可复用查询组件

如果你在整个应用程序中有重复的查询逻辑，可以使用查询构造器的 `tap` 和 `pipe` 方法将这些逻辑提取为可复用的对象。假设你的应用程序中有如下两个不同的查询：

```php
use Illuminate\Database\Query\Builder;
use Illuminate\Support\Facades\DB;

$destination = $request->query('destination');

DB::table('flights')
    ->when($destination, function (Builder $query, string $destination) {
        $query->where('destination', $destination);
    })
    ->orderByDesc('price')
    ->get();

// ...

$destination = $request->query('destination');

DB::table('flights')
    ->when($destination, function (Builder $query, string $destination) {
        $query->where('destination', $destination);
    })
    ->where('user', $request->user()->id)
    ->orderBy('destination')
    ->get();
```

你可能希望将这两个查询之间共有的目的地过滤逻辑提取到一个可复用对象中：

```php
<?php

namespace App\Scopes;

use Illuminate\Database\Query\Builder;

class DestinationFilter
{
    public function __construct(
        private ?string $destination,
    ) {
        //
    }

    public function __invoke(Builder $query): void
    {
        $query->when($this->destination, function (Builder $query) {
            $query->where('destination', $this->destination);
        });
    }
}
```

然后，你可以使用查询构造器的 `tap` 方法将该对象的逻辑应用到查询中：

```php
use App\Scopes\DestinationFilter;
use Illuminate\Database\Query\Builder;
use Illuminate\Support\Facades\DB;

DB::table('flights')
    ->when($destination, function (Builder $query, string $destination) { // [tl! remove]
        $query->where('destination', $destination); // [tl! remove]
    }) // [tl! remove]
    ->tap(new DestinationFilter($destination)) // [tl! add]
    ->orderByDesc('price')
    ->get();

// ...

DB::table('flights')
    ->when($destination, function (Builder $query, string $destination) { // [tl! remove]
        $query->where('destination', $destination); // [tl! remove]
    }) // [tl! remove]
    ->tap(new DestinationFilter($destination)) // [tl! add]
    ->where('user', $request->user()->id)
    ->orderBy('destination')
    ->get();
```

<a id="query-pipes" name="query-pipes"></a>
#### 查询管道

`tap` 方法始终会返回查询构造器。如果你想提取一个用于执行查询并返回其他值的对象，可以改用 `pipe` 方法。

考虑以下包含整个应用程序中共用的[分页](/php/docs/13.x/pagination)逻辑的查询对象。与向查询应用条件的 `DestinationFilter` 不同，`Paginate` 对象会执行查询并返回一个分页器实例：

```php
<?php

namespace App\Scopes;

use Illuminate\Contracts\Pagination\LengthAwarePaginator;
use Illuminate\Database\Query\Builder;

class Paginate
{
    public function __construct(
        private string $sortBy = 'timestamp',
        private string $sortDirection = 'desc',
        private int $perPage = 25,
    ) {
        //
    }

    public function __invoke(Builder $query): LengthAwarePaginator
    {
        return $query->orderBy($this->sortBy, $this->sortDirection)
            ->paginate($this->perPage, pageName: 'p');
    }
}
```

使用查询构造器的 `pipe` 方法，我们可以利用此对象来应用共用的分页逻辑：

```php
$flights = DB::table('flights')
    ->tap(new DestinationFilter($destination))
    ->pipe(new Paginate);
```

<a id="debugging" name="debugging"></a>
## 调试

你可以在构建查询时使用 `dd` 和 `dump` 方法来输出当前查询的绑定参数和 SQL。`dd` 方法会显示调试信息，然后停止执行请求。`dump` 方法则会显示调试信息，但允许请求继续执行：

```php
DB::table('users')->where('votes', '>', 100)->dd();

DB::table('users')->where('votes', '>', 100)->dump();
```

可以在查询上调用 `dumpRawSql` 和 `ddRawSql` 方法，以输出已正确替换所有参数绑定的查询 SQL：

```php
DB::table('users')->where('votes', '>', 100)->dumpRawSql();

DB::table('users')->where('votes', '>', 100)->ddRawSql();
```
