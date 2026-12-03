# 上下文（Context）

- [简介](#introduction)
    - [工作原理](#how-it-works)
- [捕获上下文](#capturing-context)
    - [栈](#stacks)
- [获取上下文](#retrieving-context)
    - [判断数据项是否存在](#determining-item-existence)
- [移除上下文](#removing-context)
- [隐藏上下文](#hidden-context)
- [事件](#events)
    - [脱水（Dehydrating）](#dehydrating)
    - [注水（Hydrated）](#hydrated)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的「上下文（Context）」功能使你能够在应用程序内执行的请求、任务和命令的整个过程中捕获、获取和共享信息。这些捕获的信息还会包含在应用程序写入的日志中，让你能够更深入地了解某条日志记录写入之前所发生的相关代码执行历史，并允许你在分布式系统中追踪执行流程。

<a id="how-it-works" name="how-it-works"></a>
### 工作原理

理解 Laravel 上下文功能的最佳方式，就是结合内置的日志功能来观察它的实际运行效果。首先，你可以使用 `Context` 门面[向当前上下文添加信息](#capturing-context)。在这个示例中，我们将使用一个[中间件](/php/docs/13.x/middleware)在每个传入请求上向当前上下文添加请求 URL 和唯一的追踪 ID：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Context;
use Illuminate\Support\Str;
use Symfony\Component\HttpFoundation\Response;

class AddContext
{
    /**
     * Handle an incoming request.
     */
    public function handle(Request $request, Closure $next): Response
    {
        Context::add('url', $request->url());
        Context::add('trace_id', Str::uuid()->toString());

        return $next($request);
    }
}
```

添加到上下文中的信息会自动作为元数据附加到整个请求期间写入的所有[日志条目](/php/docs/13.x/logging)中。将上下文作为元数据附加，可以把传递给单条日志记录的信息与通过 `Context` 共享的信息区分开来。例如，假设我们写入了以下日志条目：

```php
Log::info('User authenticated.', ['auth_id' => Auth::id()]);
```

写入的日志不仅会包含传递给该日志条目的 `auth_id`，还会将上下文中的 `url` 和 `trace_id` 作为元数据包含在内：

```text
User authenticated. {"auth_id":27} {"url":"https://example.com/login","trace_id":"e04e1a11-e75c-4db3-b5b5-cfef4ef56697"}
```

添加到上下文中的信息也可以提供给分发到队列的任务使用。例如，假设我们在向当前上下文添加了一些信息之后，向队列分发了一个 `ProcessPodcast` 任务：

```php
// In our middleware...
Context::add('url', $request->url());
Context::add('trace_id', Str::uuid()->toString());

// In our controller...
ProcessPodcast::dispatch($podcast);
```

当任务被分发时，当前存储在上下文中的所有信息都会被捕获并与该任务共享。随后在任务执行期间，捕获到的信息会重新注水回当前上下文中。因此，如果该任务的 handle 方法写入了日志：

```php
class ProcessPodcast implements ShouldQueue
{
    use Queueable;

    // ...

    /**
     * Execute the job.
     */
    public function handle(): void
    {
        Log::info('Processing podcast.', [
            'podcast_id' => $this->podcast->id,
        ]);

        // ...
    }
}
```

最终生成的日志条目就会包含当初分发该任务的请求期间添加到上下文中的信息：

```text
Processing podcast. {"podcast_id":95} {"url":"https://example.com/login","trace_id":"e04e1a11-e75c-4db3-b5b5-cfef4ef56697"}
```

虽然前面我们重点介绍了 Laravel 上下文与内置日志相关的功能，但接下来的文档将说明上下文如何让你跨越 HTTP 请求与队列任务的边界共享信息，甚至介绍如何添加不会随日志条目一起写入的[隐藏上下文数据](#hidden-context)。

<a id="capturing-context" name="capturing-context"></a>
## 捕获上下文

你可以使用 `Context` 门面的 `add` 方法在当前上下文中存储信息：

```php
use Illuminate\Support\Facades\Context;

Context::add('key', 'value');
```

要一次添加多个数据项，可以向 `add` 方法传递一个关联数组：

```php
Context::add([
    'first_key' => 'value',
    'second_key' => 'value',
]);
```

`add` 方法会覆盖任何具有相同键的现有值。如果你只希望在键尚不存在时才向当前上下文添加信息，可以使用 `addIf` 方法：

```php
Context::add('key', 'first');

Context::get('key');
// "first"

Context::addIf('key', 'second');

Context::get('key');
// "first"
```

Context 还提供了用于递增或递减给定键值的便捷方法。这两个方法都至少接受一个参数：要追踪的键。还可以提供第二个参数，用于指定该键应该递增或递减的数值：

```php
Context::increment('records_added');
Context::increment('records_added', 5);

Context::decrement('records_added');
Context::decrement('records_added', 5);
```

<a id="conditional-context" name="conditional-context"></a>
#### 条件上下文

`when` 方法可根据给定条件向当前上下文添加数据。如果给定条件的求值结果为 `true`，则会调用传递给 `when` 方法的第一个闭包；如果求值结果为 `false`，则会调用第二个闭包：

```php
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Context;

Context::when(
    Auth::user()->isAdmin(),
    fn ($context) => $context->add('permissions', Auth::user()->permissions),
    fn ($context) => $context->add('permissions', []),
);
```

<a id="scoped-context" name="scoped-context"></a>
#### 作用域上下文

`scope` 方法提供了一种在执行给定回调期间临时修改上下文，并在回调执行完成后将上下文恢复到原始状态的方式。此外，你还可以传递额外的数据（作为第二个和第三个参数），使其在闭包执行期间合并到上下文中。

```php
use Illuminate\Support\Facades\Context;
use Illuminate\Support\Facades\Log;

Context::add('trace_id', 'abc-999');
Context::addHidden('user_id', 123);

Context::scope(
    function () {
        Context::add('action', 'adding_friend');

        $userId = Context::getHidden('user_id');

        Log::debug("Adding user [{$userId}] to friends list.");
        // Adding user [987] to friends list.  {"trace_id":"abc-999","user_name":"taylor_otwell","action":"adding_friend"}
    },
    data: ['user_name' => 'taylor_otwell'],
    hidden: ['user_id' => 987],
);

Context::all();
// [
//     'trace_id' => 'abc-999',
// ]

Context::allHidden();
// [
//     'user_id' => 123,
// ]
```

> [!WARNING]
> 如果上下文中的某个对象在作用域闭包内部被修改，该变更也会反映到作用域之外。

<a id="stacks" name="stacks"></a>
### 栈

Context 提供了创建「栈」的功能，栈是按照添加顺序存储的数据列表。你可以通过调用 `push` 方法向栈中添加信息：

```php
use Illuminate\Support\Facades\Context;

Context::push('breadcrumbs', 'first_value');

Context::push('breadcrumbs', 'second_value', 'third_value');

Context::get('breadcrumbs');
// [
//     'first_value',
//     'second_value',
//     'third_value',
// ]
```

栈对于捕获请求的历史信息非常有用，例如记录整个应用程序中正在发生的事件。例如，你可以创建一个事件监听器，在每次执行查询时将其推入栈中，从而以元组形式捕获查询 SQL 和耗时：

```php
use Illuminate\Support\Facades\Context;
use Illuminate\Support\Facades\DB;

// In AppServiceProvider.php...
DB::listen(function ($event) {
    Context::push('queries', [$event->time, $event->sql]);
});
```

你可以使用 `stackContains` 和 `hiddenStackContains` 方法来判断某个值是否在栈中：

```php
if (Context::stackContains('breadcrumbs', 'first_value')) {
    //
}

if (Context::hiddenStackContains('secrets', 'first_value')) {
    //
}
```

`stackContains` 和 `hiddenStackContains` 方法还接受一个闭包作为第二个参数，从而允许对值比较操作进行更精细的控制：

```php
use Illuminate\Support\Facades\Context;
use Illuminate\Support\Str;

return Context::stackContains('breadcrumbs', function ($value) {
    return Str::startsWith($value, 'query_');
});
```

<a id="retrieving-context" name="retrieving-context"></a>
## 获取上下文

你可以使用 `Context` 门面的 `get` 方法从上下文中获取信息：

```php
use Illuminate\Support\Facades\Context;

$value = Context::get('key');
```

`only` 和 `except` 方法可用于获取上下文中信息的一个子集：

```php
$data = Context::only(['first_key', 'second_key']);

$data = Context::except(['first_key']);
```

`pull` 方法可用于从上下文中获取信息，并立即将其从上下文中移除：

```php
$value = Context::pull('key');
```

如果上下文数据存储在[栈](#stacks)中，你可以使用 `pop` 方法从栈中弹出数据项：

```php
Context::push('breadcrumbs', 'first_value', 'second_value');

Context::pop('breadcrumbs');
// second_value

Context::get('breadcrumbs');
// ['first_value']
```

`remember` 和 `rememberHidden` 方法可用于从上下文中获取信息，同时在所请求的信息不存在时，将上下文的值设置为给定闭包的返回值：

```php
$permissions = Context::remember(
    'user-permissions',
    fn () => $user->permissions,
);
```

如果你想获取存储在上下文中的所有信息，可以调用 `all` 方法：

```php
$data = Context::all();
```

<a id="determining-item-existence" name="determining-item-existence"></a>
### 判断数据项是否存在

你可以使用 `has` 和 `missing` 方法来判断上下文中是否存储了给定键的任意值：

```php
use Illuminate\Support\Facades\Context;

if (Context::has('key')) {
    // ...
}

if (Context::missing('key')) {
    // ...
}
```

无论存储的值是什么，`has` 方法都会返回 `true`。因此，例如值为 `null` 的键也会被视为存在：

```php
Context::add('key', null);

Context::has('key');
// true
```

<a id="removing-context" name="removing-context"></a>
## 移除上下文

`forget` 方法可用于从当前上下文中移除指定的键及其值：

```php
use Illuminate\Support\Facades\Context;

Context::add(['first_key' => 1, 'second_key' => 2]);

Context::forget('first_key');

Context::all();

// ['second_key' => 2]
```

你可以通过向 `forget` 方法传递一个数组来一次性移除多个键：

```php
Context::forget(['first_key', 'second_key']);
```

<a id="hidden-context" name="hidden-context"></a>
## 隐藏上下文

Context 提供了存储「隐藏」数据的功能。这些隐藏信息不会被附加到日志中，也无法通过上面介绍的数据获取方法访问。Context 提供了一组单独的方法来与隐藏上下文信息进行交互：

```php
use Illuminate\Support\Facades\Context;

Context::addHidden('key', 'value');

Context::getHidden('key');
// 'value'

Context::get('key');
// null
```

这些「隐藏」方法的功能与上面介绍的非隐藏方法一一对应：

```php
Context::addHidden(/* ... */);
Context::addHiddenIf(/* ... */);
Context::pushHidden(/* ... */);
Context::getHidden(/* ... */);
Context::pullHidden(/* ... */);
Context::popHidden(/* ... */);
Context::onlyHidden(/* ... */);
Context::exceptHidden(/* ... */);
Context::allHidden(/* ... */);
Context::hasHidden(/* ... */);
Context::missingHidden(/* ... */);
Context::forgetHidden(/* ... */);
```

<a id="events" name="events"></a>
## 事件

Context 会分发两个事件，允许你挂钩到上下文的注水（hydration）和脱水（dehydration）过程中。

为了说明这些事件的用法，假设在你的应用程序的某个中间件中，你根据传入 HTTP 请求的 `Accept-Language` 请求头设置了 `app.locale` 配置值。Context 的事件允许你在请求期间捕获该值并在队列上恢复它，从而确保在队列中发送的通知拥有正确的 `app.locale` 值。我们可以结合使用上下文事件和[隐藏](#hidden-context)数据来实现这一点，下文将对此进行演示。

<a id="dehydrating" name="dehydrating"></a>
### 脱水（Dehydrating）

每当一个任务被分发到队列时，上下文中的数据就会被「脱水」并随任务的载荷一起被捕获。`Context::dehydrating` 方法允许你注册一个将在脱水过程中被调用的闭包。在此闭包内，你可以对即将与队列任务共享的数据进行修改。

通常，你应该在应用程序 `AppServiceProvider` 类的 `boot` 方法中注册 `dehydrating` 回调：

```php
use Illuminate\Log\Context\Repository;
use Illuminate\Support\Facades\Config;
use Illuminate\Support\Facades\Context;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Context::dehydrating(function (Repository $context) {
        $context->addHidden('locale', Config::get('app.locale'));
    });
}
```

> [!NOTE]
> 不应在 `dehydrating` 回调中使用 `Context` 门面，因为这会改变当前进程的上下文。请确保只对传递给回调的 repository 实例进行修改。

<a id="hydrated" name="hydrated"></a>
### 注水（Hydrated）

每当队列任务开始在队列中执行时，任何与该任务共享的上下文都会被重新「注水」回当前上下文中。`Context::hydrated` 方法允许你注册一个将在注水过程中被调用的闭包。

通常，你应该在应用程序 `AppServiceProvider` 类的 `boot` 方法中注册 `hydrated` 回调：

```php
use Illuminate\Log\Context\Repository;
use Illuminate\Support\Facades\Config;
use Illuminate\Support\Facades\Context;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Context::hydrated(function (Repository $context) {
        if ($context->hasHidden('locale')) {
            Config::set('app.locale', $context->getHidden('locale'));
        }
    });
}
```

> [!NOTE]
> 不应在 `hydrated` 回调中使用 `Context` 门面，而应确保只对传递给回调的 repository 实例进行修改。
