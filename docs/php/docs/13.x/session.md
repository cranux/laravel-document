# HTTP 会话

- [简介](#introduction)
    - [配置](#configuration)
    - [驱动前提条件](#driver-prerequisites)
- [与会话交互](#interacting-with-the-session)
    - [获取数据](#retrieving-data)
    - [存储数据](#storing-data)
    - [闪存数据](#flash-data)
    - [删除数据](#deleting-data)
    - [重新生成会话 ID](#regenerating-the-session-id)
- [会话缓存](#session-cache)
- [会话阻塞](#session-blocking)
- [添加自定义会话驱动](#adding-custom-session-drivers)
    - [实现驱动](#implementing-the-driver)
    - [注册驱动](#registering-the-driver)

<a id="introduction" name="introduction"></a>
## 简介

由于基于 HTTP 的应用是无状态的，会话（Session）提供了一种跨多个请求存储用户信息的方式。这些用户信息通常保存在持久化存储 / 后端中，以便在后续请求中访问。

Laravel 内置了多种会话后端，可通过富有表现力且统一的 API 进行访问。其中包括对 [Memcached](https://memcached.org)、[Redis](https://redis.io) 和数据库等常用后端的支持。

<a id="configuration" name="configuration"></a>
### 配置

应用的会话配置文件存储在 `config/session.php` 中。请务必查看该文件中提供的可用选项。默认情况下，Laravel 配置为使用 `database` 会话驱动。

会话的 `driver` 配置选项定义了每次请求的会话数据将存储在哪里。Laravel 内置了多种驱动：

<div class="content-list" markdown="1">

- `file` - 会话存储在 `storage/framework/sessions` 目录中。
- `cookie` - 会话存储在安全、加密的 Cookie 中。
- `database` - 会话存储在关系型数据库中。
- `memcached` / `redis` - 会话存储在这些高速、基于缓存的存储中。
- `dynamodb` - 会话存储在 AWS DynamoDB 中。
- `array` - 会话存储在 PHP 数组中，不会被持久化。

</div>

> [!NOTE]
> array 驱动主要用于[测试](/php/docs/13.x/testing)期间，可防止存储在会话中的数据被持久化。

<a id="driver-prerequisites" name="driver-prerequisites"></a>
### 驱动前提条件

<a id="database" name="database"></a>
#### 数据库

使用 `database` 会话驱动时，你需要确保有一个用于存放会话数据的数据库表。通常，这已包含在 Laravel 默认的 `0001_01_01_000000_create_users_table.php` [数据库迁移](/php/docs/13.x/migrations)中；不过，如果由于任何原因你没有 `sessions` 表，可以使用 `make:session-table` Artisan 命令生成该迁移：

```shell
php artisan make:session-table

php artisan migrate
```

<a id="redis" name="redis"></a>
#### Redis

在 Laravel 中使用 Redis 会话之前，你需要通过 PECL 安装 PhpRedis PHP 扩展，或通过 Composer 安装 `predis/predis` 扩展包。有关配置 Redis 的更多信息，请参阅 Laravel 的 [Redis 文档](/php/docs/13.x/redis#configuration)。

> [!NOTE]
> 可以使用 `SESSION_CONNECTION` 环境变量或 `session.php` 配置文件中的 `connection` 选项，指定用于存储会话的 Redis 连接。

<a id="interacting-with-the-session" name="interacting-with-the-session"></a>
## 与会话交互

<a id="retrieving-data" name="retrieving-data"></a>
### 获取数据

在 Laravel 中处理会话数据主要有两种方式：使用全局 `session` 辅助函数以及通过 `Request` 实例。首先，我们来看看如何通过 `Request` 实例访问会话，你可以在路由闭包或控制器方法中进行类型提示。请记住，控制器方法的依赖会通过 Laravel [服务容器](/php/docs/13.x/container)自动注入：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\View\View;

class UserController extends Controller
{
    /**
     * Show the profile for the given user.
     */
    public function show(Request $request, string $id): View
    {
        $value = $request->session()->get('key');

        // ...

        $user = $this->users->find($id);

        return view('user.profile', ['user' => $user]);
    }
}
```

从会话中获取数据时，你还可以将默认值作为第二个参数传递给 `get` 方法。如果指定的键在会话中不存在，则会返回该默认值。如果你将闭包作为默认值传递给 `get` 方法，并且所请求的键不存在，则会执行该闭包并返回其结果：

```php
$value = $request->session()->get('key', 'default');

$value = $request->session()->get('key', function () {
    return 'default';
});
```

<a id="the-global-session-helper" name="the-global-session-helper"></a>
#### 全局会话辅助函数

你也可以使用全局的 `session` PHP 函数在会话中获取和存储数据。当仅传入单个字符串参数调用 `session` 辅助函数时，它会返回该会话键的值。当传入键值对数组调用该辅助函数时，这些值会被存储到会话中：

```php
Route::get('/home', function () {
    // Retrieve a piece of data from the session...
    $value = session('key');

    // Specifying a default value...
    $value = session('key', 'default');

    // Store a piece of data in the session...
    session(['key' => 'value']);
});
```

> [!NOTE]
> 通过 HTTP 请求实例使用会话与使用全局 `session` 辅助函数之间几乎没有实际差异。这两种方式都可以通过所有测试用例中提供的 `assertSessionHas` 方法进行[测试](/php/docs/13.x/testing)。

<a id="retrieving-all-session-data" name="retrieving-all-session-data"></a>
#### 获取所有会话数据

如果你想获取会话中的所有数据，可以使用 `all` 方法：

```php
$data = $request->session()->all();
```

<a id="retrieving-a-portion-of-the-session-data" name="retrieving-a-portion-of-the-session-data"></a>
#### 获取部分会话数据

可以使用 `only` 和 `except` 方法获取会话数据的子集：

```php
$data = $request->session()->only(['username', 'email']);

$data = $request->session()->except(['username', 'email']);
```

<a id="determining-if-an-item-exists-in-the-session" name="determining-if-an-item-exists-in-the-session"></a>
#### 判断会话中是否存在某项

要判断会话中是否存在某项数据，可以使用 `has` 方法。如果该项存在且不为 `null`，`has` 方法将返回 `true`：

```php
if ($request->session()->has('users')) {
    // ...
}
```

要判断会话中是否存在某项数据（即使其值为 `null`），可以使用 `exists` 方法：

```php
if ($request->session()->exists('users')) {
    // ...
}
```

要判断会话中是否不存在某项数据，可以使用 `missing` 方法。如果该项不存在，`missing` 方法将返回 `true`：

```php
if ($request->session()->missing('users')) {
    // ...
}
```

<a id="storing-data" name="storing-data"></a>
### 存储数据

要在会话中存储数据，通常可以使用请求实例的 `put` 方法或全局 `session` 辅助函数：

```php
// Via a request instance...
$request->session()->put('key', 'value');

// Via the global "session" helper...
session(['key' => 'value']);
```

<a id="pushing-to-array-session-values" name="pushing-to-array-session-values"></a>
#### 向数组类型的会话值追加数据

可以使用 `push` 方法向数组类型的会话值中追加新值。例如，如果 `user.teams` 键包含一个团队名称数组，你可以像这样向该数组中追加一个新值：

```php
$request->session()->push('user.teams', 'developers');
```

<a id="retrieving-deleting-an-item" name="retrieving-deleting-an-item"></a>
#### 获取并删除数据

`pull` 方法会在一条语句中从会话中获取并删除一项数据：

```php
$value = $request->session()->pull('key', 'default');
```

<a id="incrementing-and-decrementing-session-values" name="incrementing-and-decrementing-session-values"></a>
#### 递增和递减会话值

如果你的会话数据包含一个希望进行递增或递减的整数，可以使用 `increment` 和 `decrement` 方法：

```php
$request->session()->increment('count');

$request->session()->increment('count', $incrementBy = 2);

$request->session()->decrement('count');

$request->session()->decrement('count', $decrementBy = 2);
```

<a id="flash-data" name="flash-data"></a>
### 闪存数据

有时你可能希望将数据存储在会话中以供下一个请求使用。可以使用 `flash` 方法来实现。使用此方法存储在会话中的数据会立即生效，并在随后的 HTTP 请求期间可用。在随后的 HTTP 请求完成后，这些闪存数据将被删除。闪存数据主要用于短期状态消息：

```php
$request->session()->flash('status', 'Task was successful!');
```

如果你需要让闪存数据在多个请求中保留，可以使用 `reflash` 方法，它会将所有闪存数据再保留一个请求。如果你只需要保留特定的闪存数据，可以使用 `keep` 方法：

```php
$request->session()->reflash();

$request->session()->keep(['username', 'email']);
```

若要仅在当前请求期间保留闪存数据，可以使用 `now` 方法：

```php
$request->session()->now('status', 'Task was successful!');
```

<a id="deleting-data" name="deleting-data"></a>
### 删除数据

`forget` 方法会从会话中移除一条数据。如果你想移除会话中的所有数据，可以使用 `flush` 方法：

```php
// Forget a single key...
$request->session()->forget('name');

// Forget multiple keys...
$request->session()->forget(['name', 'status']);

$request->session()->flush();
```

<a id="regenerating-the-session-id" name="regenerating-the-session-id"></a>
### 重新生成会话 ID

重新生成会话 ID 通常是为了防止恶意用户对你的应用实施[会话固定](https://owasp.org/www-community/attacks/Session_fixation)攻击。

如果你使用的是 Laravel 的[应用入门套件](/php/docs/13.x/starter-kits)或 [Laravel Fortify](/php/docs/13.x/fortify)，Laravel 会在身份验证期间自动重新生成会话 ID；不过，如果你需要手动重新生成会话 ID，可以使用 `regenerate` 方法：

```php
$request->session()->regenerate();
```

如果你需要在一条语句中重新生成会话 ID 并移除会话中的所有数据，可以使用 `invalidate` 方法：

```php
$request->session()->invalidate();
```

<a id="session-cache" name="session-cache"></a>
## 会话缓存

Laravel 的会话缓存提供了一种便捷的方式，用于缓存作用域限定在单个用户会话中的数据。与全局应用缓存不同，会话缓存数据会按会话自动隔离，并在会话过期或被销毁时清理。会话缓存支持所有熟悉的 [Laravel 缓存方法](/php/docs/13.x/cache)，如 `get`、`put`、`remember`、`forget` 等，但作用域仅限于当前会话。

会话缓存非常适合存储临时的、特定于用户的数据——你希望这些数据在同一会话的多个请求之间保持，但不需要永久存储。这包括表单数据、临时计算结果、API 响应，或任何其他应绑定到特定用户会话的短期数据。

你可以通过会话上的 `cache` 方法访问会话缓存：

```php
$discount = $request->session()->cache()->get('discount');

$request->session()->cache()->put(
    'discount', 10, now()->plus(minutes: 5)
);
```

有关 Laravel 缓存方法的更多信息，请参阅[缓存文档](/php/docs/13.x/cache)。
<a id="session-blocking" name="session-blocking"></a>
## Session 阻塞

> [!WARNING]
> 要使用 Session 阻塞功能，你的应用必须使用支持[原子锁](/php/docs/13.x/cache#atomic-locks)的缓存驱动。目前，这些缓存驱动包括 `memcached`、`dynamodb`、`redis`、`mongodb`（包含在官方 `mongodb/laravel-mongodb` 扩展包中）、`database`、`file` 和 `array` 驱动。此外，你不能使用 `cookie` Session 驱动。

默认情况下，Laravel 允许使用同一 Session 的请求并发执行。例如，如果你使用 JavaScript HTTP 库向应用发起两个 HTTP 请求，这两个请求将会同时执行。对于许多应用来说，这并不是问题；然而，对于少数向两个不同的应用端点发起并发请求且这两个端点都会向 Session 写入数据的应用而言，可能会发生 Session 数据丢失。

为了缓解这一问题，Laravel 提供了允许你限制特定 Session 并发请求的功能。要开始使用，只需在路由定义上链式调用 `block` 方法即可。在此示例中，发送到 `/profile` 端点的传入请求将获取一个 Session 锁。在持有该锁期间，任何共享同一 Session ID 且发送到 `/profile` 或 `/order` 端点的传入请求，都将等待第一个请求执行完成后再继续执行：

```php
Route::post('/profile', function () {
    // ...
})->block($lockSeconds = 10, $waitSeconds = 10);

Route::post('/order', function () {
    // ...
})->block($lockSeconds = 10, $waitSeconds = 10);
```

`block` 方法接受两个可选参数。`block` 方法接受的第一个参数是 Session 锁在释放前最多持有的秒数。当然，如果请求在此时间之前完成执行，锁将会提前释放。

`block` 方法接受的第二个参数是请求在尝试获取 Session 锁时应等待的秒数。如果请求在给定的秒数内无法获取 Session 锁，将会抛出 `Illuminate\Contracts\Cache\LockTimeoutException` 异常。

如果这两个参数均未传递，则获取锁的最大持有时间为 10 秒，且请求在尝试获取锁时最多等待 10 秒：

```php
Route::post('/profile', function () {
    // ...
})->block();
```

<a id="adding-custom-session-drivers" name="adding-custom-session-drivers"></a>
## 添加自定义 Session 驱动

<a id="implementing-the-driver" name="implementing-the-driver"></a>
### 实现驱动

如果现有的 Session 驱动均无法满足你的应用需求，Laravel 允许你编写自己的 Session 处理器。你的自定义 Session 驱动应实现 PHP 内置的 `SessionHandlerInterface` 接口。该接口只包含几个简单的方法。下面是一个存根化的 MongoDB 实现示例：

```php
<?php

namespace App\Extensions;

class MongoSessionHandler implements \SessionHandlerInterface
{
    public function open($savePath, $sessionName) {}
    public function close() {}
    public function read($sessionId) {}
    public function write($sessionId, $data) {}
    public function destroy($sessionId) {}
    public function gc($lifetime) {}
}
```

由于 Laravel 并没有包含用于存放扩展的默认目录，你可以自由地将它们放置在任何你喜欢的位置。在此示例中，我们创建了一个 `Extensions` 目录来存放 `MongoSessionHandler`。

由于这些方法的用途并不容易一眼看懂，以下是每个方法用途的概述：

<div class="content-list" markdown="1">

- `open` 方法通常用于基于文件的 Session 存储系统。由于 Laravel 自带了 `file` Session 驱动，你很少需要在此方法中编写任何逻辑，只需将其留空即可。
- `close` 方法与 `open` 方法类似，通常也可以忽略。对于大多数驱动而言，并不需要该方法。
- `read` 方法应返回与给定 `$sessionId` 关联的 Session 数据的字符串形式。在驱动中检索或存储 Session 数据时，无需进行任何序列化或其他编码操作，因为 Laravel 会为你执行序列化。
- `write` 方法应将与 `$sessionId` 关联的给定 `$data` 字符串写入某种持久化存储系统，例如 MongoDB 或你选择的其他存储系统。同样，你不应执行任何序列化操作——Laravel 已经为你处理好了。
- `destroy` 方法应从持久化存储中移除与 `$sessionId` 关联的数据。
- `gc` 方法应销毁所有早于给定 `$lifetime`（以秒为单位）的 Session 数据。对于像 Memcached 和 Redis 这样支持自动过期的系统，此方法可以留空。

</div>

<a id="registering-the-driver" name="registering-the-driver"></a>
### 注册驱动

实现驱动后，就可以将其注册到 Laravel 中了。要向 Laravel 的 Session 后端添加额外的驱动，可以使用 `Session` [门面](/php/docs/13.x/facades)提供的 `extend` 方法。你应该在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用 `extend` 方法。你可以在现有的 `App\Providers\AppServiceProvider` 中执行此操作，或者创建一个全新的服务提供者：

```php
<?php

namespace App\Providers;

use App\Extensions\MongoSessionHandler;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\Facades\Session;
use Illuminate\Support\ServiceProvider;

class SessionServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        // ...
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Session::extend('mongo', function (Application $app) {
            // Return an implementation of SessionHandlerInterface...
            return new MongoSessionHandler;
        });
    }
}
```

Session 驱动注册完成后，你就可以通过 `SESSION_DRIVER` 环境变量或在应用的 `config/session.php` 配置文件中，将 `mongo` 驱动指定为应用的 Session 驱动。
