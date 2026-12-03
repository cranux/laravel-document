# 服务提供者

- [简介](#introduction)
- [编写服务提供者](#writing-service-providers)
    - [Register 方法](#the-register-method)
    - [Boot 方法](#the-boot-method)
- [注册服务提供者](#registering-providers)
- [延迟加载服务提供者](#deferred-providers)

<a id="introduction" name="introduction"></a>
## 简介

服务提供者是所有 Laravel 应用启动引导的中心位置。你自己的应用以及所有 Laravel 核心服务，都是通过服务提供者来启动引导的。

不过，我们所说的“启动引导（bootstrapped）”是什么意思呢？一般来说，是指**注册**各种组件，包括注册服务容器绑定、事件监听器、中间件，甚至路由。服务提供者是配置你应用的中心位置。

Laravel 内部使用数十个服务提供者来启动引导其核心服务，例如邮件发送器、队列、缓存等。其中许多提供者都是“延迟加载（deferred）”的提供者，这意味着它们不会在每次请求时都被加载，而是仅在实际需要它们所提供的服务时才会被加载。

所有用户自定义的服务提供者都在 `bootstrap/providers.php` 文件中注册。在接下来的文档中，你将学习如何编写自己的服务提供者，并将其注册到你的 Laravel 应用中。

> [!NOTE]
> 如果你想进一步了解 Laravel 如何处理请求及其内部工作原理，请查阅我们关于 Laravel [请求生命周期](/php/docs/13.x/lifecycle)的文档。

<a id="writing-service-providers" name="writing-service-providers"></a>
## 编写服务提供者

所有服务提供者都继承自 `Illuminate\Support\ServiceProvider` 类。大多数服务提供者都包含一个 `register` 方法和一个 `boot` 方法。在 `register` 方法中，你应该**只将事物绑定到[服务容器](/php/docs/13.x/container)中**。切勿尝试在 `register` 方法中注册任何事件监听器、路由或任何其他功能。

Artisan CLI 可以通过 `make:provider` 命令生成新的服务提供者。Laravel 会自动将新生成的服务提供者注册到应用的 `bootstrap/providers.php` 文件中：

```shell
php artisan make:provider RiakServiceProvider
```

<a id="the-register-method" name="the-register-method"></a>
### Register 方法

如前所述，在 `register` 方法中，你应该只将事物绑定到[服务容器](/php/docs/13.x/container)中。切勿尝试在 `register` 方法中注册任何事件监听器、路由或任何其他功能。否则，你可能会意外地使用尚未加载的服务提供者所提供的服务。

让我们来看一个基础的服务提供者。在服务提供者的任何方法中，你始终都可以访问 `$app` 属性，它提供了对服务容器的访问：

```php
<?php

namespace App\Providers;

use App\Services\Riak\Connection;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\ServiceProvider;

class RiakServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        $this->app->singleton(Connection::class, function (Application $app) {
            return new Connection(config('riak'));
        });
    }
}
```

这个服务提供者只定义了一个 `register` 方法，并使用该方法在服务容器中定义了 `App\Services\Riak\Connection` 的实现。如果你还不熟悉 Laravel 的服务容器，请查阅[服务容器文档](/php/docs/13.x/container)。

<a id="the-bindings-and-singletons-properties" name="the-bindings-and-singletons-properties"></a>
#### `bindings` 和 `singletons` 属性

如果你的服务提供者注册了许多简单的绑定，你可能希望使用 `bindings` 和 `singletons` 属性，而不是手动注册每个容器绑定。当框架加载该服务提供者时，它会自动检查这些属性并注册其中的绑定：

```php
<?php

namespace App\Providers;

use App\Contracts\DowntimeNotifier;
use App\Contracts\ServerProvider;
use App\Services\DigitalOceanServerProvider;
use App\Services\PingdomDowntimeNotifier;
use App\Services\ServerToolsProvider;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * All of the container bindings that should be registered.
     *
     * @var array
     */
    public $bindings = [
        ServerProvider::class => DigitalOceanServerProvider::class,
    ];

    /**
     * All of the container singletons that should be registered.
     *
     * @var array
     */
    public $singletons = [
        DowntimeNotifier::class => PingdomDowntimeNotifier::class,
        ServerProvider::class => ServerToolsProvider::class,
    ];
}
```

<a id="the-boot-method" name="the-boot-method"></a>
### Boot 方法

那么，如果我们需要在服务提供者中注册一个[视图合成器](/php/docs/13.x/views#view-composers)该怎么办呢？这应该在 `boot` 方法中完成。**该方法会在所有其他服务提供者注册完成之后被调用**，这意味着你可以访问框架已注册的所有其他服务：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\View;
use Illuminate\Support\ServiceProvider;

class ComposerServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        View::composer('view', function () {
            // ...
        });
    }
}
```

<a id="boot-method-dependency-injection" name="boot-method-dependency-injection"></a>
#### Boot 方法依赖注入

你可以为服务提供者的 `boot` 方法类型提示依赖项。[服务容器](/php/docs/13.x/container)会自动为你注入所需的任何依赖项：

```php
use Illuminate\Contracts\Routing\ResponseFactory;

/**
 * Bootstrap any application services.
 */
public function boot(ResponseFactory $response): void
{
    $response->macro('serialized', function (mixed $value) {
        // ...
    });
}
```

<a id="registering-providers" name="registering-providers"></a>
## 注册服务提供者

所有服务提供者都在 `bootstrap/providers.php` 配置文件中注册。该文件返回一个包含应用服务提供者类名的数组：

```php
<?php

return [
    App\Providers\AppServiceProvider::class,
];
```

当你调用 `make:provider` Artisan 命令时，Laravel 会自动将生成的服务提供者添加到 `bootstrap/providers.php` 文件中。不过，如果你是手动创建的提供者类，则需要手动将该提供者类添加到数组中：

```php
<?php

return [
    App\Providers\AppServiceProvider::class,
    App\Providers\ComposerServiceProvider::class, // [tl! add]
];
```

<a id="deferred-providers" name="deferred-providers"></a>
## 延迟加载服务提供者

如果你的服务提供者**仅**在[服务容器](/php/docs/13.x/container)中注册绑定，你可以选择延迟其注册，直到实际需要其中一个已注册的绑定时再加载。延迟加载此类服务提供者将提升应用性能，因为它不会在每次请求时都从文件系统中加载。

Laravel 会编译并存储由延迟服务提供者提供的所有服务列表及其对应的服务提供者类名。然后，只有当你尝试解析其中某项服务时，Laravel 才会加载该服务提供者。

要延迟加载服务提供者，请实现 `\Illuminate\Contracts\Support\DeferrableProvider` 接口并定义一个 `provides` 方法。`provides` 方法应返回该服务提供者所注册的服务容器绑定：

```php
<?php

namespace App\Providers;

use App\Services\Riak\Connection;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Contracts\Support\DeferrableProvider;
use Illuminate\Support\ServiceProvider;

class RiakServiceProvider extends ServiceProvider implements DeferrableProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        $this->app->singleton(Connection::class, function (Application $app) {
            return new Connection($app['config']['riak']);
        });
    }

    /**
     * Get the services provided by the provider.
     *
     * @return array<int, string>
     */
    public function provides(): array
    {
        return [Connection::class];
    }
}
```
