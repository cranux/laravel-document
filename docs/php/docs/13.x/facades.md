# 门面

- [简介](#introduction)
- [何时使用门面](#when-to-use-facades)
    - [门面 vs. 依赖注入](#facades-vs-dependency-injection)
    - [门面 vs. 辅助函数](#facades-vs-helper-functions)
- [门面的工作原理](#how-facades-work)
- [实时门面](#real-time-facades)
- [门面类参考](#facade-class-reference)

<a id="introduction" name="introduction"></a>
## 简介

在整份 Laravel 文档中，你会看到许多通过“门面（Facade）”与 Laravel 特性交互的代码示例。门面为应用程序[服务容器](/php/docs/13.x/container)中可用的类提供了一个“静态”接口。Laravel 内置了大量门面，几乎可以访问 Laravel 的所有功能。

Laravel 门面充当服务容器中底层类的“静态代理”，既提供了简洁且富有表现力的语法优势，又保持了比传统静态方法更高的可测试性和灵活性。如果你目前还不能完全理解门面是如何工作的也没关系——顺其自然，继续学习 Laravel 即可。

Laravel 的所有门面都定义在 `Illuminate\Support\Facades` 命名空间下。因此，我们可以像下面这样轻松地访问一个门面：

```php
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Route;

Route::get('/cache', function () {
    return Cache::get('key');
});
```

在整份 Laravel 文档中，许多示例都会使用门面来演示框架的各项功能。

<a id="helper-functions" name="helper-functions"></a>
#### 辅助函数

作为门面的补充，Laravel 还提供了各种全局“辅助函数”，让你更轻松地与常用的 Laravel 功能进行交互。你可能会用到的一些常见辅助函数包括 `view`、`response`、`url`、`config` 等。Laravel 提供的每个辅助函数都在其对应的功能文档中有详细说明；不过，你也可以在专门的[辅助函数文档](/php/docs/13.x/helpers)中查看完整列表。

例如，与其使用 `Illuminate\Support\Facades\Response` 门面来生成 JSON 响应，我们可以直接使用 `response` 函数。由于辅助函数是全局可用的，因此你无需导入任何类即可使用它们：

```php
use Illuminate\Support\Facades\Response;

Route::get('/users', function () {
    return Response::json([
        // ...
    ]);
});

Route::get('/users', function () {
    return response()->json([
        // ...
    ]);
});
```

<a id="when-to-use-facades" name="when-to-use-facades"></a>
## 何时使用门面

门面有许多优点。它们提供了简洁、易记的语法，使你无需记住那些必须手动注入或配置的长类名就能使用 Laravel 的功能。此外，由于它们对 PHP 动态方法的独特运用，门面也非常易于测试。

不过，在使用门面时也需要注意一些事项。门面的主要风险是类的“职责膨胀（scope creep）”。由于门面使用起来非常简单且无需注入，你很容易放任类不断膨胀，并在单个类中使用大量门面。而使用依赖注入时，庞大的构造函数会给你直观的视觉反馈，提醒你类正在变得过于庞大，从而减轻这种隐患。因此，在使用门面时，请特别留意类的大小，确保其职责范围保持单一和精简。如果类变得过大，请考虑将其拆分为多个更小的类。

<a id="facades-vs-dependency-injection" name="facades-vs-dependency-injection"></a>
### 门面 vs. 依赖注入

依赖注入的主要优势之一是能够替换被注入类的实现。这在测试期间非常有用，因为你可以注入模拟对象（mock）或桩对象（stub），并断言桩对象上的各个方法是否被调用。

通常情况下，你无法模拟或打桩真正的静态类方法。然而，由于门面使用动态方法将方法调用代理到从服务容器中解析出的对象，因此我们实际上可以像测试注入的类实例一样测试门面。例如，假设有如下路由：

```php
use Illuminate\Support\Facades\Cache;

Route::get('/cache', function () {
    return Cache::get('key');
});
```

使用 Laravel 的门面测试方法，我们可以编写以下测试来验证 `Cache::get` 方法是否以我们预期的参数被调用：

```php tab=Pest
use Illuminate\Support\Facades\Cache;

test('basic example', function () {
    Cache::shouldReceive('get')
        ->with('key')
        ->andReturn('value');

    $response = $this->get('/cache');

    $response->assertSee('value');
});
```

```php tab=PHPUnit
use Illuminate\Support\Facades\Cache;

/**
 * A basic functional test example.
 */
public function test_basic_example(): void
{
    Cache::shouldReceive('get')
        ->with('key')
        ->andReturn('value');

    $response = $this->get('/cache');

    $response->assertSee('value');
}
```

<a id="facades-vs-helper-functions" name="facades-vs-helper-functions"></a>
### 门面 vs. 辅助函数

除了门面之外，Laravel 还包含各种“辅助”函数，可用于执行生成视图、触发事件、分发任务或发送 HTTP 响应等常见任务。其中许多辅助函数与对应的门面具有完全相同的功能。例如，下面这组门面调用和辅助函数调用是等价的：

```php
return Illuminate\Support\Facades\View::make('profile');

return view('profile');
```

门面和辅助函数之间没有任何实质性区别。在使用辅助函数时，你依然可以完全按照测试对应门面的方式来测试它们。例如，假设有如下路由：

```php
Route::get('/cache', function () {
    return cache('key');
});
```

`cache` 辅助函数会调用 `Cache` 门面底层类上的 `get` 方法。因此，尽管我们使用的是辅助函数，我们仍然可以编写以下测试来验证该方法是否以我们预期的参数被调用：

```php
use Illuminate\Support\Facades\Cache;

/**
 * A basic functional test example.
 */
public function test_basic_example(): void
{
    Cache::shouldReceive('get')
        ->with('key')
        ->andReturn('value');

    $response = $this->get('/cache');

    $response->assertSee('value');
}
```

<a id="how-facades-work" name="how-facades-work"></a>
## 门面的工作原理

在 Laravel 应用中，门面是一个提供从服务容器访问对象的类。实现这一机制的核心位于 `Facade` 类中。Laravel 的内置门面以及你创建的任何自定义门面，都将继承基础的 `Illuminate\Support\Facades\Facade` 类。

`Facade` 基类利用 `__callStatic()` 魔术方法，将对门面的调用转发到从容器中解析出的对象上。在下面的示例中，我们对 Laravel 缓存系统发起了一次调用。乍一看这段代码，你可能会以为是在 `Cache` 类上调用静态方法 `get`：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Support\Facades\Cache;
use Illuminate\View\View;

class UserController extends Controller
{
    /**
     * Show the profile for the given user.
     */
    public function showProfile(string $id): View
    {
        $user = Cache::get('user:'.$id);

        return view('profile', ['user' => $user]);
    }
}
```

请注意，在文件顶部附近我们“导入”了 `Cache` 门面。该门面充当访问 `Illuminate\Contracts\Cache\Factory` 接口底层实现的代理。我们通过该门面进行的任何调用，都会被传递给 Laravel 缓存服务的底层实例。

如果我们查看 `Illuminate\Support\Facades\Cache` 这个类，你会发现其中并没有静态方法 `get`：

```php
class Cache extends Facade
{
    /**
     * Get the registered name of the component.
     */
    protected static function getFacadeAccessor(): string
    {
        return 'cache';
    }
}
```

相反，`Cache` 门面继承了基类 `Facade`，并定义了 `getFacadeAccessor()` 方法。该方法的作用是返回服务容器绑定的名称。当用户引用 `Cache` 门面上的任何静态方法时，Laravel 会从[服务容器](/php/docs/13.x/container)中解析出 `cache` 绑定，并在该对象上执行请求的方法（在本例中为 `get`）。

<a id="real-time-facades" name="real-time-facades"></a>
## 实时门面

借助实时门面，你可以将应用中的任意类当作门面来使用。为了演示这一用法，我们先来看一段不使用实时门面的代码。例如，假设我们的 `Podcast` 模型有一个 `publish` 方法。然而，为了发布播客，我们需要注入一个 `Publisher` 实例：

```php
<?php

namespace App\Models;

use App\Contracts\Publisher;
use Illuminate\Database\Eloquent\Model;

class Podcast extends Model
{
    /**
     * Publish the podcast.
     */
    public function publish(Publisher $publisher): void
    {
        $this->update(['publishing' => now()]);

        $publisher->publish($this);
    }
}
```

向该方法注入发布器实现可以让我们轻松地进行隔离测试，因为我们可以模拟注入的发布器。不过，这也要求我们在每次调用 `publish` 方法时都必须传入一个发布器实例。使用实时门面，我们既能保持同样的可测试性，又无需显式传入 `Publisher` 实例。要生成实时门面，只需在所导入类的命名空间前加上 `Facades` 前缀：

```php
<?php

namespace App\Models;

use App\Contracts\Publisher; // [tl! remove]
use Facades\App\Contracts\Publisher; // [tl! add]
use Illuminate\Database\Eloquent\Model;

class Podcast extends Model
{
    /**
     * Publish the podcast.
     */
    public function publish(Publisher $publisher): void // [tl! remove]
    public function publish(): void // [tl! add]
    {
        $this->update(['publishing' => now()]);

        $publisher->publish($this); // [tl! remove]
        Publisher::publish($this); // [tl! add]
    }
}
```

使用实时门面时，系统会利用 `Facades` 前缀之后的接口名或类名部分，从服务容器中解析出发布器实现。在测试时，我们可以使用 Laravel 内置的门面测试辅助方法来模拟这次方法调用：

```php tab=Pest
<?php

use App\Models\Podcast;
use Facades\App\Contracts\Publisher;
use Illuminate\Foundation\Testing\RefreshDatabase;

pest()->use(RefreshDatabase::class);

test('podcast can be published', function () {
    $podcast = Podcast::factory()->create();

    Publisher::shouldReceive('publish')->once()->with($podcast);

    $podcast->publish();
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Models\Podcast;
use Facades\App\Contracts\Publisher;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class PodcastTest extends TestCase
{
    use RefreshDatabase;

    /**
     * A test example.
     */
    public function test_podcast_can_be_published(): void
    {
        $podcast = Podcast::factory()->create();

        Publisher::shouldReceive('publish')->once()->with($podcast);

        $podcast->publish();
    }
}
```
<a id="facade-class-reference" name="facade-class-reference"></a>
## 门面类参考

下面列出了每个门面及其底层类。这是快速查阅特定门面根类 API 文档的实用工具。在适用的情况下，还包含了[服务容器绑定](/php/docs/13.x/container)键名。

<div class="overflow-auto">

| 门面 | 类 | 服务容器绑定 |
| --- | --- | --- |
| App | [Illuminate\Foundation\Application](https://api.laravel.com/docs/13.x/Illuminate/Foundation/Application.html) | `app` |
| Artisan | [Illuminate\Contracts\Console\Kernel](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Console/Kernel.html) | &nbsp; |
| Auth（实例） | [Illuminate\Contracts\Auth\Guard](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Auth/Guard.html) | `auth.driver` |
| Auth | [Illuminate\Auth\AuthManager](https://api.laravel.com/docs/13.x/Illuminate/Auth/AuthManager.html) | `auth` |
| Blade | [Illuminate\View\Compilers\BladeCompiler](https://api.laravel.com/docs/13.x/Illuminate/View/Compilers/BladeCompiler.html) | `blade.compiler` |
| Broadcast（实例） | [Illuminate\Contracts\Broadcasting\Broadcaster](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Broadcasting/Broadcaster.html) | &nbsp; |
| Broadcast | [Illuminate\Contracts\Broadcasting\Factory](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Broadcasting/Factory.html) | &nbsp; |
| Bus | [Illuminate\Contracts\Bus\Dispatcher](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Bus/Dispatcher.html) | &nbsp; |
| Cache（实例） | [Illuminate\Cache\Repository](https://api.laravel.com/docs/13.x/Illuminate/Cache/Repository.html) | `cache.store` |
| Cache | [Illuminate\Cache\CacheManager](https://api.laravel.com/docs/13.x/Illuminate/Cache/CacheManager.html) | `cache` |
| Cloud | [Illuminate\Foundation\Cloud\CloudManager](https://api.laravel.com/docs/13.x/Illuminate/Foundation/Cloud/CloudManager.html) | &nbsp; |
| Config | [Illuminate\Config\Repository](https://api.laravel.com/docs/13.x/Illuminate/Config/Repository.html) | `config` |
| Context | [Illuminate\Log\Context\Repository](https://api.laravel.com/docs/13.x/Illuminate/Log/Context/Repository.html) | &nbsp; |
| Cookie | [Illuminate\Cookie\CookieJar](https://api.laravel.com/docs/13.x/Illuminate/Cookie/CookieJar.html) | `cookie` |
| Crypt | [Illuminate\Encryption\Encrypter](https://api.laravel.com/docs/13.x/Illuminate/Encryption/Encrypter.html) | `encrypter` |
| Date | [Illuminate\Support\DateFactory](https://api.laravel.com/docs/13.x/Illuminate/Support/DateFactory.html) | `date` |
| DB（实例） | [Illuminate\Database\Connection](https://api.laravel.com/docs/13.x/Illuminate/Database/Connection.html) | `db.connection` |
| DB | [Illuminate\Database\DatabaseManager](https://api.laravel.com/docs/13.x/Illuminate/Database/DatabaseManager.html) | `db` |
| Event | [Illuminate\Events\Dispatcher](https://api.laravel.com/docs/13.x/Illuminate/Events/Dispatcher.html) | `events` |
| Exceptions（实例） | [Illuminate\Contracts\Debug\ExceptionHandler](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Debug/ExceptionHandler.html) | &nbsp; |
| Exceptions | [Illuminate\Foundation\Exceptions\Handler](https://api.laravel.com/docs/13.x/Illuminate/Foundation/Exceptions/Handler.html) | &nbsp; |
| File | [Illuminate\Filesystem\Filesystem](https://api.laravel.com/docs/13.x/Illuminate/Filesystem/Filesystem.html) | `files` |
| Gate | [Illuminate\Contracts\Auth\Access\Gate](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Auth/Access/Gate.html) | &nbsp; |
| Hash | [Illuminate\Contracts\Hashing\Hasher](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Hashing/Hasher.html) | `hash` |
| Http | [Illuminate\Http\Client\Factory](https://api.laravel.com/docs/13.x/Illuminate/Http/Client/Factory.html) | &nbsp; |
| Lang | [Illuminate\Translation\Translator](https://api.laravel.com/docs/13.x/Illuminate/Translation/Translator.html) | `translator` |
| Log | [Illuminate\Log\LogManager](https://api.laravel.com/docs/13.x/Illuminate/Log/LogManager.html) | `log` |
| Mail（实例） | [Illuminate\Mail\Mailer](https://api.laravel.com/docs/13.x/Illuminate/Mail/Mailer.html) | `mailer` |
| Mail | [Illuminate\Mail\MailManager](https://api.laravel.com/docs/13.x/Illuminate/Mail/MailManager.html) | `mail.manager` |
| Notification | [Illuminate\Notifications\ChannelManager](https://api.laravel.com/docs/13.x/Illuminate/Notifications/ChannelManager.html) | &nbsp; |
| Password（实例） | [Illuminate\Auth\Passwords\PasswordBroker](https://api.laravel.com/docs/13.x/Illuminate/Auth/Passwords/PasswordBroker.html) | `auth.password.broker` |
| Password | [Illuminate\Auth\Passwords\PasswordBrokerManager](https://api.laravel.com/docs/13.x/Illuminate/Auth/Passwords/PasswordBrokerManager.html) | `auth.password` |
| Pipeline（实例） | [Illuminate\Pipeline\Pipeline](https://api.laravel.com/docs/13.x/Illuminate/Pipeline/Pipeline.html) | &nbsp; |
| Process | [Illuminate\Process\Factory](https://api.laravel.com/docs/13.x/Illuminate/Process/Factory.html) | &nbsp; |
| Queue（基类） | [Illuminate\Queue\Queue](https://api.laravel.com/docs/13.x/Illuminate/Queue/Queue.html) | &nbsp; |
| Queue（实例） | [Illuminate\Contracts\Queue\Queue](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Queue/Queue.html) | `queue.connection` |
| Queue | [Illuminate\Queue\QueueManager](https://api.laravel.com/docs/13.x/Illuminate/Queue/QueueManager.html) | `queue` |
| RateLimiter | [Illuminate\Cache\RateLimiter](https://api.laravel.com/docs/13.x/Illuminate/Cache/RateLimiter.html) | &nbsp; |
| Redirect | [Illuminate\Routing\Redirector](https://api.laravel.com/docs/13.x/Illuminate/Routing/Redirector.html) | `redirect` |
| Redis（实例） | [Illuminate\Redis\Connections\Connection](https://api.laravel.com/docs/13.x/Illuminate/Redis/Connections/Connection.html) | `redis.connection` |
| Redis | [Illuminate\Redis\RedisManager](https://api.laravel.com/docs/13.x/Illuminate/Redis/RedisManager.html) | `redis` |
| Request | [Illuminate\Http\Request](https://api.laravel.com/docs/13.x/Illuminate/Http/Request.html) | `request` |
| Response（实例） | [Illuminate\Http\Response](https://api.laravel.com/docs/13.x/Illuminate/Http/Response.html) | &nbsp; |
| Response | [Illuminate\Contracts\Routing\ResponseFactory](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Routing/ResponseFactory.html) | &nbsp; |
| Route | [Illuminate\Routing\Router](https://api.laravel.com/docs/13.x/Illuminate/Routing/Router.html) | `router` |
| Schedule | [Illuminate\Console\Scheduling\Schedule](https://api.laravel.com/docs/13.x/Illuminate/Console/Scheduling/Schedule.html) | &nbsp; |
| Schema | [Illuminate\Database\Schema\Builder](https://api.laravel.com/docs/13.x/Illuminate/Database/Schema/Builder.html) | &nbsp; |
| Session（实例） | [Illuminate\Session\Store](https://api.laravel.com/docs/13.x/Illuminate/Session/Store.html) | `session.store` |
| Session | [Illuminate\Session\SessionManager](https://api.laravel.com/docs/13.x/Illuminate/Session/SessionManager.html) | `session` |
| Storage（实例） | [Illuminate\Contracts\Filesystem\Filesystem](https://api.laravel.com/docs/13.x/Illuminate/Contracts/Filesystem/Filesystem.html) | `filesystem.disk` |
| Storage | [Illuminate\Filesystem\FilesystemManager](https://api.laravel.com/docs/13.x/Illuminate/Filesystem/FilesystemManager.html) | `filesystem` |
| URL | [Illuminate\Routing\UrlGenerator](https://api.laravel.com/docs/13.x/Illuminate/Routing/UrlGenerator.html) | `url` |
| Validator（实例） | [Illuminate\Validation\Validator](https://api.laravel.com/docs/13.x/Illuminate/Validation/Validator.html) | &nbsp; |
| Validator | [Illuminate\Validation\Factory](https://api.laravel.com/docs/13.x/Illuminate/Validation/Factory.html) | `validator` |
| View（实例） | [Illuminate\View\View](https://api.laravel.com/docs/13.x/Illuminate/View/View.html) | &nbsp; |
| View | [Illuminate\View\Factory](https://api.laravel.com/docs/13.x/Illuminate/View/Factory.html) | `view` |
| Vite | [Illuminate\Foundation\Vite](https://api.laravel.com/docs/13.x/Illuminate/Foundation/Vite.html) | &nbsp; |

</div>
