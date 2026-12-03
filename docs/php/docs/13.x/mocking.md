# 模拟（Mocking）

- [简介](#introduction)
- [模拟对象](#mocking-objects)
- [模拟门面](#mocking-facades)
    - [门面 Spy](#facade-spies)
- [与时间交互](#interacting-with-time)

<a id="introduction" name="introduction"></a>
## 简介

在测试 Laravel 应用时，你可能希望「模拟（mock）」应用中的某些部分，使其在给定测试期间不会真正执行。例如，在测试一个会分发事件的控制器时，你可能希望模拟事件监听器，使其在测试期间不会真正执行。这样你就可以只测试控制器的 HTTP 响应，而无需担心事件监听器的执行，因为事件监听器可以在它们各自的测试用例中进行测试。

Laravel 开箱即提供了用于模拟事件、任务以及其他门面的实用方法。这些辅助方法主要在 Mockery 之上提供了一层便捷封装，使你不必手动编写复杂的 Mockery 方法调用。

<a id="mocking-objects" name="mocking-objects"></a>
## 模拟对象

当模拟一个将通过 Laravel [服务容器](/php/docs/13.x/container) 注入到应用中的对象时，你需要将你的模拟实例作为 `instance` 绑定到容器中。这将指示容器使用你模拟的对象实例，而不是自己构造该对象：

```php tab=Pest
use App\Service;
use Mockery;
use Mockery\MockInterface;

test('something can be mocked', function () {
    $this->instance(
        Service::class,
        Mockery::mock(Service::class, function (MockInterface $mock) {
            $mock->expects('process');
        })
    );
});
```

```php tab=PHPUnit
use App\Service;
use Mockery;
use Mockery\MockInterface;

public function test_something_can_be_mocked(): void
{
    $this->instance(
        Service::class,
        Mockery::mock(Service::class, function (MockInterface $mock) {
            $mock->expects('process');
        })
    );
}
```

为了使这一过程更加便捷，你可以使用 Laravel 基础测试用例类提供的 `mock` 方法。例如，下面这个示例与上面的示例是等效的：

```php
use App\Service;
use Mockery\MockInterface;

$mock = $this->mock(Service::class, function (MockInterface $mock) {
    $mock->expects('process');
});
```

当你只需要模拟一个对象的少数几个方法时，可以使用 `partialMock` 方法。未被模拟的方法在被调用时将正常执行：

```php
use App\Service;
use Mockery\MockInterface;

$mock = $this->partialMock(Service::class, function (MockInterface $mock) {
    $mock->expects('process');
});
```

同样，如果你想对一个对象进行 [spy](http://docs.mockery.io/en/latest/reference/spies.html)（间谍监视），Laravel 的基础测试用例类提供了一个 `spy` 方法，作为对 `Mockery::spy` 方法的便捷封装。Spy 与 mock 类似；不过，spy 会记录其自身与被测代码之间的所有交互，使你可以在代码执行完毕后进行断言：

```php
use App\Service;

$spy = $this->spy(Service::class);

// ...

$spy->shouldHaveReceived('process');
```

<a id="mocking-facades" name="mocking-facades"></a>
## 模拟门面

与传统的静态方法调用不同，[门面](/php/docs/13.x/facades)（包括[实时门面](/php/docs/13.x/facades#real-time-facades)）是可以被模拟的。这相比传统静态方法具有巨大优势，使你能够获得与使用传统依赖注入相同的可测试性。在测试时，你经常会想要模拟控制器中对某个 Laravel 门面的调用。例如，考虑以下控制器动作：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Support\Facades\Cache;

class UserController extends Controller
{
    /**
     * Retrieve a list of all users of the application.
     */
    public function index(): array
    {
        $value = Cache::get('key');

        return [
            // ...
        ];
    }
}
```

我们可以使用 `expects` 方法来模拟对 `Cache` 门面的调用，该方法将返回一个 [Mockery](https://github.com/padraic/mockery) 模拟实例。由于门面实际上是由 Laravel [服务容器](/php/docs/13.x/container) 解析和管理的，因此它们比典型的静态类具有更强的可测试性。例如，让我们模拟对 `Cache` 门面 `get` 方法的调用：

```php tab=Pest
<?php

use Illuminate\Support\Facades\Cache;

test('get index', function () {
    Cache::expects('get')
        ->with('key')
        ->andReturn('value');

    $response = $this->get('/users');

    // ...
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Support\Facades\Cache;
use Tests\TestCase;

class UserControllerTest extends TestCase
{
    public function test_get_index(): void
    {
        Cache::expects('get')
            ->with('key')
            ->andReturn('value');

        $response = $this->get('/users');

        // ...
    }
}
```

> [!WARNING]
> 你不应模拟 `Request` 门面。相反，在运行测试时，你应该将所需的输入传入诸如 `get` 和 `post` 等 [HTTP 测试方法](/php/docs/13.x/http-tests) 中。同样，也不要模拟 `Config` 门面，而是在测试中调用 `Config::set` 方法。

<a id="facade-spies" name="facade-spies"></a>
### 门面 Spy

如果你想对某个门面进行 [spy](http://docs.mockery.io/en/latest/reference/spies.html)，可以在对应的门面上调用 `spy` 方法。Spy 与 mock 类似；不过，spy 会记录其自身与被测代码之间的所有交互，使你可以在代码执行完毕后进行断言：

```php tab=Pest
<?php

use Illuminate\Support\Facades\Cache;

test('values are stored in cache', function () {
    Cache::spy();

    $response = $this->get('/');

    $response->assertStatus(200);

    Cache::shouldHaveReceived('put')->with('name', 'Taylor', 10);
});
```

```php tab=PHPUnit
use Illuminate\Support\Facades\Cache;

public function test_values_are_stored_in_cache(): void
{
    Cache::spy();

    $response = $this->get('/');

    $response->assertStatus(200);

    Cache::shouldHaveReceived('put')->with('name', 'Taylor', 10);
}
```

<a id="interacting-with-time" name="interacting-with-time"></a>
## 与时间交互

在测试时，你偶尔可能需要修改 `now` 或 `Illuminate\Support\Carbon::now()` 等辅助方法返回的时间。值得庆幸的是，Laravel 的基础功能测试类包含了允许你操控当前时间的辅助方法：

```php tab=Pest
test('time can be manipulated', function () {
    // Travel into the future...
    $this->travel(5)->milliseconds();
    $this->travel(5)->seconds();
    $this->travel(5)->minutes();
    $this->travel(5)->hours();
    $this->travel(5)->days();
    $this->travel(5)->weeks();
    $this->travel(5)->years();

    // Travel into the past...
    $this->travel(-5)->hours();

    // Travel to an explicit time...
    $this->travelTo(now()->minus(hours: 6));

    // Return back to the present time...
    $this->travelBack();
});
```

```php tab=PHPUnit
public function test_time_can_be_manipulated(): void
{
    // Travel into the future...
    $this->travel(5)->milliseconds();
    $this->travel(5)->seconds();
    $this->travel(5)->minutes();
    $this->travel(5)->hours();
    $this->travel(5)->days();
    $this->travel(5)->weeks();
    $this->travel(5)->years();

    // Travel into the past...
    $this->travel(-5)->hours();

    // Travel to an explicit time...
    $this->travelTo(now()->minus(hours: 6));

    // Return back to the present time...
    $this->travelBack();
}
```

你还可以向各种时间旅行方法传递一个闭包。该闭包将在时间被冻结在指定时刻的状态下被调用。一旦闭包执行完毕，时间将恢复正常：

```php
$this->travel(5)->days(function () {
    // Test something five days into the future...
});

$this->travelTo(now()->minus(days: 10), function () {
    // Test something during a given moment...
});
```

`freezeTime` 方法可用于冻结当前时间。类似地，`freezeSecond` 方法也会冻结当前时间，但会冻结在当前秒的起始时刻：

```php
use Illuminate\Support\Carbon;

// Freeze time and resume normal time after executing closure...
$this->freezeTime(function (Carbon $time) {
    // ...
});

// Freeze time at the current second and resume normal time after executing closure...
$this->freezeSecond(function (Carbon $time) {
    // ...
});
```

正如你所料，上面讨论的所有方法主要用于测试对时间敏感的应用行为，例如锁定讨论论坛上的不活跃帖子：

```php tab=Pest
use App\Models\Thread;

test('forum threads lock after one week of inactivity', function () {
    $thread = Thread::factory()->create();

    $this->travel(1)->week();

    expect($thread->isLockedByInactivity())->toBeTrue();
});
```

```php tab=PHPUnit
use App\Models\Thread;

public function test_forum_threads_lock_after_one_week_of_inactivity()
{
    $thread = Thread::factory()->create();

    $this->travel(1)->week();

    $this->assertTrue($thread->isLockedByInactivity());
}
```
