# 服务容器

- [简介](#introduction)
    - [零配置解析](#zero-configuration-resolution)
    - [何时使用容器](#when-to-use-the-container)
- [绑定](#binding)
    - [绑定基础](#binding-basics)
    - [将接口绑定到实现](#binding-interfaces-to-implementations)
    - [上下文绑定](#contextual-binding)
    - [上下文属性](#contextual-attributes)
    - [绑定原始值](#binding-primitives)
    - [绑定带类型的可变参数](#binding-typed-variadics)
    - [标签](#tagging)
    - [扩展绑定](#extending-bindings)
- [解析](#resolving)
    - [Make 方法](#the-make-method)
    - [自动注入](#automatic-injection)
- [方法调用与注入](#method-invocation-and-injection)
- [容器事件](#container-events)
    - [重新绑定](#rebinding)
- [PSR-11](#psr-11)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 服务容器是用于管理类依赖关系并执行依赖注入的强大工具。依赖注入是一个听起来很高级的术语，但本质上就是指：类的依赖项通过构造函数（或在某些情况下通过「setter」方法）「注入」到该类中。

让我们看一个简单的例子：

```php
<?php

namespace App\Http\Controllers;

use App\Services\AppleMusic;
use Illuminate\View\View;

class PodcastController extends Controller
{
    /**
     * Create a new controller instance.
     */
    public function __construct(
        protected AppleMusic $apple,
    ) {}

    /**
     * Show information about the given podcast.
     */
    public function show(string $id): View
    {
        return view('podcasts.show', [
            'podcast' => $this->apple->findPodcast($id)
        ]);
    }
}
```

在这个例子中，`PodcastController` 需要从 Apple Music 等数据源获取播客。因此，我们将**注入**一个能够获取播客的服务。由于该服务是通过注入提供的，我们在测试应用时就可以轻松地「模拟（mock）」或创建一个 `AppleMusic` 服务的虚拟实现。

深入理解 Laravel 服务容器，对于构建强大、大型的应用以及向 Laravel 核心本身贡献代码都至关重要。

<a id="zero-configuration-resolution" name="zero-configuration-resolution"></a>
### 零配置解析

如果一个类没有依赖项，或者只依赖其他具体类（而非接口），容器就不需要被告知如何解析该类。例如，你可以将以下代码放在 `routes/web.php` 文件中：

```php
<?php

class Service
{
    // ...
}

Route::get('/', function (Service $service) {
    dd($service::class);
});
```

在这个例子中，访问应用的 `/` 路由将自动解析 `Service` 类并将其注入到路由的处理器中。这带来了革命性的便利——意味着你在开发应用时可以直接享受依赖注入带来的优势，而无需为臃肿的配置文件操心。

值得庆幸的是，在构建 Laravel 应用时你编写的许多类都会自动通过容器接收其依赖项，包括[控制器](/php/docs/13.x/controllers)、[事件监听器](/php/docs/13.x/events)、[中间件](/php/docs/13.x/middleware)等。此外，你还可以在[队列任务](/php/docs/13.x/queues)的 `handle` 方法中对依赖项进行类型提示。一旦体会到自动且零配置的依赖注入所带来的威力，你就会觉得离开它几乎无法开发。

<a id="when-to-use-the-container" name="when-to-use-the-container"></a>
### 何时使用容器

得益于零配置解析，你经常会在路由、控制器、事件监听器及其他地方对依赖项进行类型提示，而无需手动与容器交互。例如，你可以在路由定义中对 `Illuminate\Http\Request` 对象进行类型提示，以便轻松访问当前请求。尽管我们在编写这段代码时完全不需要直接与容器交互，但容器仍在幕后管理着这些依赖项的注入：

```php
use Illuminate\Http\Request;

Route::get('/', function (Request $request) {
    // ...
});
```

在许多情况下，得益于自动依赖注入和[门面](/php/docs/13.x/facades)，你可以构建 Laravel 应用而**完全无需**手动向容器绑定或从中解析任何内容。**那么，你什么时候才需要手动与容器交互呢？** 让我们来看两种情况。

首先，如果你编写了一个实现某个接口的类，并希望在路由或类构造函数中对该接口进行类型提示，你就必须[告诉容器如何解析该接口](#binding-interfaces-to-implementations)。其次，如果你正在[编写一个计划与其他 Laravel 开发者分享的 Laravel 扩展包](/php/docs/13.x/packages)，你可能需要将扩展包的服务绑定到容器中。

<a id="binding" name="binding"></a>
## 绑定

<a id="binding-basics" name="binding-basics"></a>
### 绑定基础

<a id="simple-bindings" name="simple-bindings"></a>
#### 简单绑定

几乎所有的服务容器绑定都会注册在[服务提供者](/php/docs/13.x/providers)中，因此这些示例中的大多数都将演示在该上下文中使用容器。

在服务提供者内部，你始终可以通过 `$this->app` 属性访问容器。我们可以使用 `bind` 方法注册绑定，传入我们希望注册的类名或接口名，以及一个返回该类实例的闭包：

```php
use App\Services\Transistor;
use App\Services\PodcastParser;
use Illuminate\Contracts\Foundation\Application;

$this->app->bind(Transistor::class, function (Application $app) {
    return new Transistor($app->make(PodcastParser::class));
});
```

请注意，我们会收到容器本身作为解析器的参数。随后我们可以使用该容器来解析正在构建的对象的子依赖项。

如前所述，你通常会在服务提供者内部与容器交互；不过，如果你希望在服务提供者之外与容器交互，可以通过 `App` [门面](/php/docs/13.x/facades)来实现：

```php
use App\Services\Transistor;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\Facades\App;

App::bind(Transistor::class, function (Application $app) {
    // ...
});
```

你可以使用 `bindIf` 方法，仅在给定类型尚未注册容器绑定时才注册绑定：

```php
$this->app->bindIf(Transistor::class, function (Application $app) {
    return new Transistor($app->make(PodcastParser::class));
});
```

为了方便起见，你可以省略将要注册的类名或接口名作为单独参数传递，而是让 Laravel 根据你提供给 `bind` 方法的闭包的返回类型来推断类型：

```php
App::bind(function (Application $app): Transistor {
    return new Transistor($app->make(PodcastParser::class));
});
```

> [!NOTE]
> 如果类不依赖任何接口，则无需将其绑定到容器中。不需要告知容器如何构建这些对象，因为它可以使用反射自动解析这些对象。

<a id="binding-a-singleton" name="binding-a-singleton"></a>
#### 绑定单例

`singleton` 方法将只应解析一次的类或接口绑定到容器中。一旦单例绑定被解析，后续对容器的调用将返回同一个对象实例：

```php
use App\Services\Transistor;
use App\Services\PodcastParser;
use Illuminate\Contracts\Foundation\Application;

$this->app->singleton(Transistor::class, function (Application $app) {
    return new Transistor($app->make(PodcastParser::class));
});
```

你可以使用 `singletonIf` 方法，仅在给定类型尚未注册绑定时才注册单例容器绑定：

```php
$this->app->singletonIf(Transistor::class, function (Application $app) {
    return new Transistor($app->make(PodcastParser::class));
});
```

<a id="singleton-attribute" name="singleton-attribute"></a>
#### Singleton 属性

或者，你可以用 `#[Singleton]` 属性标记接口或类，以指示容器它只应被解析一次：

```php
<?php

namespace App\Services;

use Illuminate\Container\Attributes\Singleton;

#[Singleton]
class Transistor
{
    // ...
}
```

<a id="binding-scoped" name="binding-scoped"></a>
#### 绑定作用域单例

`scoped` 方法将只应在给定的 Laravel 请求 / 任务生命周期内解析一次的类或接口绑定到容器中。虽然此方法与 `singleton` 方法类似，但每当 Laravel 应用启动新的「生命周期」时，使用 `scoped` 方法注册的实例都会被刷新，例如当 [Laravel Octane](/php/docs/13.x/octane) 工作进程处理新请求或当 Laravel [队列工作进程](/php/docs/13.x/queues)处理新任务时：

```php
use App\Services\Transistor;
use App\Services\PodcastParser;
use Illuminate\Contracts\Foundation\Application;

$this->app->scoped(Transistor::class, function (Application $app) {
    return new Transistor($app->make(PodcastParser::class));
});
```

你可以使用 `scopedIf` 方法，仅在给定类型尚未注册绑定时才注册作用域容器绑定：

```php
$this->app->scopedIf(Transistor::class, function (Application $app) {
    return new Transistor($app->make(PodcastParser::class));
});
```

<a id="scoped-attribute" name="scoped-attribute"></a>
#### Scoped 属性

或者，你可以用 `#[Scoped]` 属性标记接口或类，以指示容器它只应在给定的 Laravel 请求 / 任务生命周期内被解析一次：

```php
<?php

namespace App\Services;

use Illuminate\Container\Attributes\Scoped;

#[Scoped]
class Transistor
{
    // ...
}
```

<a id="binding-instances" name="binding-instances"></a>
#### 绑定实例

你也可以使用 `instance` 方法将现有的对象实例绑定到容器中。后续对容器的调用将始终返回给定的实例：

```php
use App\Services\Transistor;
use App\Services\PodcastParser;

$service = new Transistor(new PodcastParser);

$this->app->instance(Transistor::class, $service);
```

<a id="binding-interfaces-to-implementations" name="binding-interfaces-to-implementations"></a>
### 将接口绑定到实现

服务容器一个非常强大的特性是它能够将接口绑定到给定的实现。例如，假设我们有一个 `EventPusher` 接口和一个 `RedisEventPusher` 实现。一旦我们编写好该接口的 `RedisEventPusher` 实现，就可以像这样将其注册到服务容器中：

```php
use App\Contracts\EventPusher;
use App\Services\RedisEventPusher;

$this->app->bind(EventPusher::class, RedisEventPusher::class);
```

这条语句告诉容器，当某个类需要 `EventPusher` 的实现时，应当注入 `RedisEventPusher`。现在，我们可以在由容器解析的类的构造函数中对 `EventPusher` 接口进行类型提示。请记住，Laravel 应用中的控制器、事件监听器、中间件以及各种其他类型的类始终是通过容器解析的：

```php
use App\Contracts\EventPusher;

/**
 * Create a new class instance.
 */
public function __construct(
    protected EventPusher $pusher,
) {}
```

<a id="bind-attribute" name="bind-attribute"></a>
#### Bind 属性

为了更加便捷，Laravel 还提供了 `Bind` 属性。你可以将该属性应用于任何接口，以告知 Laravel 每当请求该接口时应自动注入哪个实现。使用 `Bind` 属性时，无需在应用的服务提供者中执行任何额外的服务注册。

此外，可以在一个接口上放置多个 `Bind` 属性，以便为给定的一组环境配置不同的应注入实现：

```php
<?php

namespace App\Contracts;

use App\Services\FakeEventPusher;
use App\Services\RedisEventPusher;
use Illuminate\Container\Attributes\Bind;

#[Bind(RedisEventPusher::class)]
#[Bind(FakeEventPusher::class, environments: ['local', 'testing'])]
interface EventPusher
{
    // ...
}
```

此外，还可以应用 [Singleton](#singleton-attribute) 和 [Scoped](#scoped-attribute) 属性，以指示容器绑定是应只解析一次，还是在每个请求 / 任务生命周期内解析一次：

```php
use App\Services\RedisEventPusher;
use Illuminate\Container\Attributes\Bind;
use Illuminate\Container\Attributes\Singleton;

#[Bind(RedisEventPusher::class)]
#[Singleton]
interface EventPusher
{
    // ...
}
```

对于依赖于任意条件的绑定，你可以使用 `BindWhen` 属性。闭包可以接收容器，并在应应用该绑定时返回 `true`。`Bind` 和 `BindWhen` 属性按照它们的声明顺序依次求值：

```php
use App\Services\BetaEventPusher;
use Illuminate\Container\Attributes\BindWhen;
use Laravel\Pennant\Feature;

#[BindWhen(BetaEventPusher::class, static fn () => Feature::active('beta-events'))]
interface EventPusher
{
    // ...
}
```

> [!NOTE]
> `BindWhen` 属性需要 PHP 8.5 或更高版本。

<a id="contextual-binding" name="contextual-binding"></a>
### 上下文绑定

有时你可能有两个类使用相同的接口，但你希望向每个类注入不同的实现。例如，两个控制器可能依赖于 `Illuminate\Contracts\Filesystem\Filesystem` [契约](/php/docs/13.x/contracts)的不同实现。Laravel 提供了一个简单、流畅的接口来定义这种行为：

```php
use App\Http\Controllers\PhotoController;
use App\Http\Controllers\UploadController;
use App\Http\Controllers\VideoController;
use Illuminate\Contracts\Filesystem\Filesystem;
use Illuminate\Support\Facades\Storage;

$this->app->when(PhotoController::class)
    ->needs(Filesystem::class)
    ->give(function () {
        return Storage::disk('local');
    });

$this->app->when([VideoController::class, UploadController::class])
    ->needs(Filesystem::class)
    ->give(function () {
        return Storage::disk('s3');
    });
```
<a id="contextual-attributes" name="contextual-attributes"></a>
### 上下文属性

由于上下文绑定常用于注入驱动实现或配置值，Laravel 提供了多种上下文绑定属性，使你无需在服务提供者中手动定义上下文绑定即可注入这些类型的值。

例如，`Storage` 属性可用于注入特定的[存储磁盘](/php/docs/13.x/filesystem)：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Container\Attributes\Storage;
use Illuminate\Contracts\Filesystem\Filesystem;

class PhotoController extends Controller
{
    public function __construct(
        #[Storage('local')] protected Filesystem $filesystem
    ) {
        // ...
    }
}
```

除了 `Storage` 属性外，Laravel 还提供了 `Auth`、`Cache`、`Config`、`Context`、`DB`、`Give`、`Log`、`RequestAttribute`、`RouteParameter` 以及 [Tag](#tagging) 属性：

```php
<?php

namespace App\Http\Controllers;

use App\Contracts\UserRepository;
use App\Models\Organization;
use App\Models\Photo;
use App\Repositories\DatabaseRepository;
use Illuminate\Container\Attributes\Auth;
use Illuminate\Container\Attributes\Cache;
use Illuminate\Container\Attributes\Config;
use Illuminate\Container\Attributes\Context;
use Illuminate\Container\Attributes\DB;
use Illuminate\Container\Attributes\Give;
use Illuminate\Container\Attributes\Log;
use Illuminate\Container\Attributes\RequestAttribute;
use Illuminate\Container\Attributes\RouteParameter;
use Illuminate\Container\Attributes\Tag;
use Illuminate\Contracts\Auth\Guard;
use Illuminate\Contracts\Cache\Repository;
use Illuminate\Database\Connection;
use Psr\Log\LoggerInterface;

class PhotoController extends Controller
{
    public function __construct(
        #[Auth('web')] protected Guard $auth,
        #[Cache('redis')] protected Repository $cache,
        #[Config('app.timezone')] protected string $timezone,
        #[Context('uuid')] protected string $uuid,
        #[Context('ulid', hidden: true)] protected string $ulid,
        #[DB('mysql')] protected Connection $connection,
        #[Give(DatabaseRepository::class)] protected UserRepository $users,
        #[Log('daily')] protected LoggerInterface $log,
        #[RequestAttribute('organization')] protected Organization $organization,
        #[RouteParameter] protected Photo $photo,
        #[Tag('reports')] protected iterable $reports,
    ) {
        // ...
    }
}
```

`RouteParameter` 属性会解析与变量名匹配的路由参数。如有需要，你也可以显式指定路由参数名称：`#[RouteParameter('photo')]`。

`RequestAttribute` 属性会解析当前请求的[属性包（attribute bag）](https://symfony.com/doc/current/components/http_foundation.html#accessing-request-data)中指定键下存储的值：`#[RequestAttribute('organization')]`。

此外，Laravel 还提供了 `CurrentUser` 属性，用于将当前已认证的用户注入到指定的路由或类中：

```php
use App\Models\User;
use Illuminate\Container\Attributes\CurrentUser;

Route::get('/user', function (#[CurrentUser] User $user) {
    return $user;
})->middleware('auth');
```

<a id="defining-custom-attributes" name="defining-custom-attributes"></a>
#### 定义自定义属性

你可以通过实现 `Illuminate\Contracts\Container\ContextualAttribute` 契约来创建自己的上下文属性。容器会调用该属性的 `resolve` 方法，该方法应解析要注入到使用此属性的类的具体值。在下面的示例中，我们将重新实现 Laravel 内置的 `Config` 属性：

```php
<?php

namespace App\Attributes;

use Attribute;
use Illuminate\Contracts\Container\Container;
use Illuminate\Contracts\Container\ContextualAttribute;
use ReflectionParameter;

#[Attribute(Attribute::TARGET_PARAMETER)]
class Config implements ContextualAttribute
{
    /**
     * Create a new attribute instance.
     */
    public function __construct(public string $key, public mixed $default = null)
    {
    }

    /**
     * Resolve the configuration value.
     *
     * @param  self  $attribute
     * @param  \Illuminate\Contracts\Container\Container  $container
     * @param  \ReflectionParameter  $parameter
     * @return mixed
     */
    public static function resolve(self $attribute, Container $container, ReflectionParameter $parameter)
    {
        return $container->make('config')->get($attribute->key, $attribute->default);
    }
}
```

<a id="binding-primitives" name="binding-primitives"></a>
### 绑定原始值

有时，你的类不仅需要注入某些类，还需要注入诸如整数之类的原始值。你可以轻松使用上下文绑定来注入你的类所需的任何值：

```php
use App\Http\Controllers\UserController;

$this->app->when(UserController::class)
    ->needs('$variableName')
    ->give($value);
```

有时，类可能会依赖一组[带标签的](#tagging)实例。使用 `giveTagged` 方法，你可以轻松注入所有带有该标签的容器绑定：

```php
$this->app->when(ReportAggregator::class)
    ->needs('$reports')
    ->giveTagged('reports');
```

如果你需要从应用程序的某个配置文件中注入值，可以使用 `giveConfig` 方法：

```php
$this->app->when(ReportAggregator::class)
    ->needs('$timezone')
    ->giveConfig('app.timezone');
```

<a id="binding-typed-variadics" name="binding-typed-variadics"></a>
### 绑定带类型的可变参数

有时，你的类可能会使用可变构造函数参数接收一组指定类型的对象：

```php
<?php

use App\Models\Filter;
use App\Services\Logger;

class Firewall
{
    /**
     * The filter instances.
     *
     * @var array
     */
    protected $filters;

    /**
     * Create a new class instance.
     */
    public function __construct(
        protected Logger $logger,
        Filter ...$filters,
    ) {
        $this->filters = $filters;
    }
}
```

使用上下文绑定，你可以通过向 `give` 方法传入一个返回已解析 `Filter` 实例数组的闭包来解析此依赖：

```php
$this->app->when(Firewall::class)
    ->needs(Filter::class)
    ->give(function (Application $app) {
          return [
              $app->make(NullFilter::class),
              $app->make(ProfanityFilter::class),
              $app->make(TooLongFilter::class),
          ];
    });
```

为了方便起见，你也可以直接提供一个类名数组，每当 `Firewall` 需要 `Filter` 实例时，由容器负责解析：

```php
$this->app->when(Firewall::class)
    ->needs(Filter::class)
    ->give([
        NullFilter::class,
        ProfanityFilter::class,
        TooLongFilter::class,
    ]);
```

<a id="variadic-tag-dependencies" name="variadic-tag-dependencies"></a>
#### 可变参数标签依赖

有时，类可能会有一个被类型提示为特定类的可变参数依赖（`Report ...$reports`）。使用 `needs` 和 `giveTagged` 方法，你可以轻松为该依赖注入所有带有该[标签](#tagging)的容器绑定：

```php
$this->app->when(ReportAggregator::class)
    ->needs(Report::class)
    ->giveTagged('reports');
```

<a id="tagging" name="tagging"></a>
### 标签

有时，你可能需要解析某个特定「类别」的所有绑定。例如，你可能正在构建一个报告分析器，它接收包含多个不同 `Report` 接口实现的数组。在注册了 `Report` 实现之后，你可以使用 `tag` 方法为它们分配一个标签：

```php
$this->app->bind(CpuReport::class, function () {
    // ...
});

$this->app->bind(MemoryReport::class, function () {
    // ...
});

$this->app->tag([CpuReport::class, MemoryReport::class], 'reports');
```

一旦服务被加上标签，你就可以通过容器的 `tagged` 方法轻松解析所有这些服务：

```php
$this->app->bind(ReportAnalyzer::class, function (Application $app) {
    return new ReportAnalyzer($app->tagged('reports'));
});
```

<a id="extending-bindings" name="extending-bindings"></a>
### 扩展绑定

`extend` 方法允许修改已解析的服务。例如，当某个服务被解析时，你可以运行额外代码来装饰或配置该服务。`extend` 方法接收两个参数：你要扩展的服务类，以及一个应返回修改后服务的闭包。该闭包会接收正在被解析的服务以及容器实例：

```php
$this->app->extend(Service::class, function (Service $service, Application $app) {
    return new DecoratedService($service);
});
```

<a id="resolving" name="resolving"></a>
## 解析

<a id="the-make-method" name="the-make-method"></a>
### `make` 方法

你可以使用 `make` 方法从容器中解析一个类实例。`make` 方法接收你希望解析的类名或接口名：

```php
use App\Services\Transistor;

$transistor = $this->app->make(Transistor::class);
```

如果类的某些依赖无法通过容器解析，你可以将它们作为关联数组传入 `makeWith` 方法来进行注入。例如，我们可以手动传递 `Transistor` 服务所需的 `$id` 构造函数参数：

```php
use App\Services\Transistor;

$transistor = $this->app->makeWith(Transistor::class, ['id' => 1]);
```

`bound` 方法可用于判断某个类或接口是否已在容器中显式绑定：

```php
if ($this->app->bound(Transistor::class)) {
    // ...
}
```

如果你的代码位于服务提供者之外且无法访问 `$app` 变量，你可以使用 `App` [门面](/php/docs/13.x/facades)或 `app` [辅助函数](/php/docs/13.x/helpers#method-app)从容器中解析类实例：

```php
use App\Services\Transistor;
use Illuminate\Support\Facades\App;

$transistor = App::make(Transistor::class);

$transistor = app(Transistor::class);
```

如果你希望将 Laravel 容器实例本身注入到由容器解析的类中，可以在该类的构造函数上对 `Illuminate\Container\Container` 类进行类型提示：

```php
use Illuminate\Container\Container;

/**
 * Create a new class instance.
 */
public function __construct(
    protected Container $container,
) {}
```

<a id="automatic-injection" name="automatic-injection"></a>
### 自动注入

另外，更重要的是，你可以在由容器解析的类的构造函数中对依赖进行类型提示，包括[控制器](/php/docs/13.x/controllers)、[事件监听器](/php/docs/13.x/events)、[中间件](/php/docs/13.x/middleware)等。此外，你也可以在[队列任务](/php/docs/13.x/queues)的 `handle` 方法中对依赖进行类型提示。在实践中，你的大多数对象都应该通过这种方式由容器来解析。

例如，你可以在控制器的构造函数中对应用程序定义的服务进行类型提示。该服务将自动被解析并注入到该类中：

```php
<?php

namespace App\Http\Controllers;

use App\Services\AppleMusic;

class PodcastController extends Controller
{
    /**
     * Create a new controller instance.
     */
    public function __construct(
        protected AppleMusic $apple,
    ) {}

    /**
     * Show information about the given podcast.
     */
    public function show(string $id): Podcast
    {
        return $this->apple->findPodcast($id);
    }
}
```

<a id="method-invocation-and-injection" name="method-invocation-and-injection"></a>
## 方法调用与注入

有时，你可能希望调用对象实例上的某个方法，同时让容器自动注入该方法的依赖。例如，给定以下类：

```php
<?php

namespace App;

use App\Services\AppleMusic;

class PodcastStats
{
    /**
     * Generate a new podcast stats report.
     */
    public function generate(AppleMusic $apple): array
    {
        return [
            // ...
        ];
    }
}
```

你可以像这样通过容器调用 `generate` 方法：

```php
use App\PodcastStats;
use Illuminate\Support\Facades\App;

$stats = App::call([new PodcastStats, 'generate']);
```

`call` 方法接收任何 PHP 可调用对象（callable）。容器的 `call` 方法甚至可以用于调用闭包，同时自动注入其依赖：

```php
use App\Services\AppleMusic;
use Illuminate\Support\Facades\App;

$result = App::call(function (AppleMusic $apple) {
    // ...
});
```

<a id="container-events" name="container-events"></a>
## 容器事件

每次服务容器解析对象时，都会触发一个事件。你可以使用 `resolving` 方法监听此事件：

```php
use App\Services\Transistor;
use Illuminate\Contracts\Foundation\Application;

$this->app->resolving(Transistor::class, function (Transistor $transistor, Application $app) {
    // Called when container resolves objects of type "Transistor"...
});

$this->app->resolving(function (mixed $object, Application $app) {
    // Called when container resolves object of any type...
});
```

正如你所见，正在被解析的对象会被传递给回调函数，使你能够在将其交给调用方之前为该对象设置任何额外的属性。

<a id="rebinding" name="rebinding"></a>
### 重新绑定

`rebinding` 方法允许你监听服务何时被重新绑定到容器中，即在初始绑定之后再次注册或覆盖该服务。当你需要每次更新特定绑定时更新依赖或修改行为，这会非常有用：

```php
use App\Contracts\PodcastPublisher;
use App\Services\SpotifyPublisher;
use App\Services\TransistorPublisher;
use Illuminate\Contracts\Foundation\Application;

$this->app->bind(PodcastPublisher::class, SpotifyPublisher::class);

$this->app->rebinding(
    PodcastPublisher::class,
    function (Application $app, PodcastPublisher $newInstance) {
        //
    },
);

// New binding will trigger rebinding closure...
$this->app->bind(PodcastPublisher::class, TransistorPublisher::class);
```

<a id="psr-11" name="psr-11"></a>
## PSR-11

Laravel 的服务容器实现了 [PSR-11](https://github.com/php-fig/fig-standards/blob/master/accepted/PSR-11-container.md) 接口。因此，你可以对 PSR-11 容器接口进行类型提示，以获取 Laravel 容器的实例：

```php
use App\Services\Transistor;
use Psr\Container\ContainerInterface;

Route::get('/', function (ContainerInterface $container) {
    $service = $container->get(Transistor::class);

    // ...
});
```

如果无法解析给定的标识符，将会抛出异常。如果该标识符从未被绑定，则异常将是 `Psr\Container\NotFoundExceptionInterface` 的实例；如果该标识符已绑定但无法解析，则会抛出 `Psr\Container\ContainerExceptionInterface` 的实例。
