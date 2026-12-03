# 扩展包开发

- [简介](#introduction)
    - [创建扩展包](#creating-a-package)
    - [关于门面的说明](#a-note-on-facades)
- [扩展包自动发现](#package-discovery)
- [服务提供者](#service-providers)
- [资源](#resources)
    - [配置](#configuration)
    - [路由](#routes)
    - [数据库迁移](#migrations)
    - [语言文件](#language-files)
    - [视图](#views)
    - [视图组件](#view-components)
    - [“About” Artisan 命令](#about-artisan-command)
- [命令](#commands)
    - [优化命令](#optimize-commands)
    - [重载命令](#reload-commands)
- [公共资源](#public-assets)
- [发布文件组](#publishing-file-groups)

<a id="introduction" name="introduction"></a>
## 简介

扩展包是为 Laravel 添加功能的主要方式。扩展包可以是像 [Carbon](https://github.com/briannesbitt/Carbon) 这样用于处理日期的工具，也可以是像 Spatie 的 [Laravel Media Library](https://github.com/spatie/laravel-medialibrary) 这样允许你将文件与 Eloquent 模型关联的扩展包。

扩展包有不同的类型。有些扩展包是独立（stand-alone）的，这意味着它们可以与任何 PHP 框架配合使用。Carbon 和 Pest 就是独立扩展包的例子。只需在你的 `composer.json` 文件中引入这些扩展包，即可在 Laravel 中使用它们。

另一方面，也有一些扩展包是专门为 Laravel 设计的。这些扩展包可能包含专门用于增强 Laravel 应用的路由、控制器、视图和配置。本指南主要介绍这些专为 Laravel 开发的扩展包。

<a id="creating-a-package" name="creating-a-package"></a>
### 创建扩展包

开始构建新 Laravel 扩展包最简单的方式是使用官方的 [Laravel 扩展包骨架](https://github.com/laravel/package-skeleton)。该骨架提供了构建 Laravel 扩展包所需的一切，包括服务提供者、基于 Pest 的测试、基于 Larastan 的静态分析、基于 Pint 的代码格式化，以及用于端到端扩展包开发的 workbench 应用。你可以使用 [Laravel 安装器 CLI](/php/docs/13.x/installation#creating-a-laravel-project) 的 `package` 命令来创建一个新的扩展包：

```shell
laravel package my-package
```

交互式配置脚本会为你的扩展包个性化定制骨架，设置命名空间、服务提供者，以及仅保留你所需的功能，例如配置文件、路由、视图、翻译、数据库迁移、静态资源、命令以及门面。

<a id="a-note-on-facades" name="a-note-on-facades"></a>
### 关于门面的说明

在编写 Laravel 应用时，使用契约（Contract）还是门面通常并无太大差别，因为两者提供了基本相同的可测试性。然而，在编写扩展包时，你的扩展包通常无法访问 Laravel 的所有测试辅助函数。如果你希望像扩展包已安装在典型 Laravel 应用中那样编写扩展包测试，可以使用 [Orchestral Testbench](https://github.com/orchestral/testbench) 扩展包。

<a id="package-discovery" name="package-discovery"></a>
## 扩展包自动发现

Laravel 应用的 `bootstrap/providers.php` 文件包含应由 Laravel 加载的服务提供者列表。不过，你可以不必强制用户手动将你的服务提供者添加到该列表中，而是在扩展包的 `composer.json` 文件的 `extra` 部分定义服务提供者，以便由 Laravel 自动加载。除了服务提供者之外，你还可以列出希望注册的任意[门面](/php/docs/13.x/facades)：

```json
"extra": {
    "laravel": {
        "providers": [
            "Barryvdh\\Debugbar\\ServiceProvider"
        ],
        "aliases": {
            "Debugbar": "Barryvdh\\Debugbar\\Facade"
        }
    }
},
```

一旦你的扩展包配置了自动发现，Laravel 就会在安装时自动注册其服务提供者和门面，从而为你的扩展包用户提供便捷的安装体验。

<a id="opting-out-of-package-discovery" name="opting-out-of-package-discovery"></a>
#### 禁用扩展包自动发现

如果你是扩展包的使用者，并希望为某个扩展包禁用包自动发现，可以在应用的 `composer.json` 文件的 `extra` 部分列出该扩展包名称：

```json
"extra": {
    "laravel": {
        "dont-discover": [
            "barryvdh/laravel-debugbar"
        ]
    }
},
```

你也可以在应用的 `dont-discover` 指令中使用 `*` 字符来禁用所有扩展包的自动发现：

```json
"extra": {
    "laravel": {
        "dont-discover": [
            "*"
        ]
    }
},
```

<a id="service-providers" name="service-providers"></a>
## 服务提供者

[服务提供者](/php/docs/13.x/providers)是扩展包与 Laravel 之间的连接点。服务提供者负责将内容绑定到 Laravel 的[服务容器](/php/docs/13.x/container)中，并告知 Laravel 从何处加载视图、配置和语言文件等扩展包资源。

服务提供者继承自 `Illuminate\Support\ServiceProvider` 类，并包含两个方法：`register` 和 `boot`。基础的 `ServiceProvider` 类位于 `illuminate/support` Composer 包中，你应将其添加到自己扩展包的依赖中。要了解更多关于服务提供者的结构和用途，请查看[服务提供者文档](/php/docs/13.x/providers)。

<a id="resources" name="resources"></a>
## 资源

<a id="configuration" name="configuration"></a>
### 配置

通常，你需要将扩展包的配置文件发布到应用的 `config` 目录中。这将允许扩展包用户轻松覆盖你的默认配置选项。要使你的配置文件可以被发布，请在服务提供者的 `boot` 方法中调用 `publishes` 方法：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->publishes([
        __DIR__.'/../config/courier.php' => config_path('courier.php'),
    ]);
}
```

现在，当扩展包用户执行 Laravel 的 `vendor:publish` 命令时，你的文件将被复制到指定的发布位置。一旦配置文件发布完成，就可以像访问其他配置文件一样访问其中的配置值：

```php
$value = config('courier.option');
```

> [!WARNING]
> 不应在配置文件中定义闭包。当用户执行 `config:cache` Artisan 命令时，闭包无法被正确序列化。

<a id="default-package-configuration" name="default-package-configuration"></a>
#### 默认扩展包配置

你还可以将自己扩展包的配置文件与应用中已发布的副本进行合并。这样，用户就可以只在已发布的配置文件副本中定义他们真正想要覆盖的选项。要合并配置文件中的值，请在服务提供者的 `register` 方法中使用 `mergeConfigFrom` 方法。

`mergeConfigFrom` 方法接收扩展包配置文件的路径作为第一个参数，接收应用中配置文件副本的名称作为第二个参数：

```php
/**
 * Register any package services.
 */
public function register(): void
{
    $this->mergeConfigFrom(
        __DIR__.'/../config/courier.php', 'courier'
    );
}
```

> [!WARNING]
> 此方法仅合并配置数组的第一层。如果用户只部分定义了多维配置数组，缺少的选项将不会被合并。

<a id="routes" name="routes"></a>
### 路由

如果你的扩展包包含路由，可以使用 `loadRoutesFrom` 方法来加载它们。此方法会自动判断应用的路由是否已缓存，如果路由已被缓存，则不会再加载你的路由文件：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->loadRoutesFrom(__DIR__.'/../routes/web.php');
}
```

<a id="migrations" name="migrations"></a>
### 数据库迁移

如果你的扩展包包含[数据库迁移](/php/docs/13.x/migrations)，可以使用 `publishesMigrations` 方法告知 Laravel 指定目录或文件包含数据库迁移。当 Laravel 发布数据库迁移时，会自动更新文件名中的时间戳以反映当前的日期和时间：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->publishesMigrations([
        __DIR__.'/../database/migrations' => database_path('migrations'),
    ]);
}
```

<a id="language-files" name="language-files"></a>
### 语言文件

如果你的扩展包包含[语言文件](/php/docs/13.x/localization)，可以使用 `loadTranslationsFrom` 方法告知 Laravel 如何加载它们。例如，如果你的扩展包名为 `courier`，应在服务提供者的 `boot` 方法中添加以下代码：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->loadTranslationsFrom(__DIR__.'/../lang', 'courier');
}
```

扩展包翻译条目使用 `package::file.line` 语法约定来引用。因此，你可以像这样从 `courier` 扩展包的 `messages` 文件中加载 `welcome` 翻译条目：

```php
echo trans('courier::messages.welcome');
```

你可以使用 `loadJsonTranslationsFrom` 方法为扩展包注册 JSON 翻译文件。该方法接收包含扩展包 JSON 翻译文件的目录路径：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->loadJsonTranslationsFrom(__DIR__.'/../lang');
}
```

<a id="publishing-language-files" name="publishing-language-files"></a>
#### 发布语言文件

如果你想将扩展包的语言文件发布到应用的 `lang/vendor` 目录，可以使用服务提供者的 `publishes` 方法。`publishes` 方法接收一个包含扩展包路径及其目标发布位置的数组。例如，要发布 `courier` 扩展包的语言文件，可以这样做：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->loadTranslationsFrom(__DIR__.'/../lang', 'courier');

    $this->publishes([
        __DIR__.'/../lang' => $this->app->langPath('vendor/courier'),
    ]);
}
```

现在，当扩展包用户执行 Laravel 的 `vendor:publish` Artisan 命令时，你的扩展包语言文件将被发布到指定的发布位置。

<a id="views" name="views"></a>
### 视图

要向 Laravel 注册扩展包的[视图](/php/docs/13.x/views)，你需要告知 Laravel 视图所在的位置。可以通过服务提供者的 `loadViewsFrom` 方法实现。`loadViewsFrom` 方法接收两个参数：视图模板的路径和扩展包名称。例如，如果你的扩展包名为 `courier`，可以在服务提供者的 `boot` 方法中添加以下代码：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->loadViewsFrom(__DIR__.'/../resources/views', 'courier');
}
```

扩展包视图使用 `package::view` 语法约定来引用。因此，一旦在服务提供者中注册了视图路径，你就可以像这样加载 `courier` 扩展包中的 `dashboard` 视图：

```php
Route::get('/dashboard', function () {
    return view('courier::dashboard');
});
```

<a id="overriding-package-views" name="overriding-package-views"></a>
#### 覆盖扩展包视图

当你使用 `loadViewsFrom` 方法时，Laravel 实际上会为你的视图注册两个位置：应用的 `resources/views/vendor` 目录和你指定的目录。因此，以 `courier` 扩展包为例，Laravel 会首先检查开发者是否已在 `resources/views/vendor/courier` 目录中放置了自定义版本的视图；如果该视图尚未被自定义，Laravel 则会在你调用 `loadViewsFrom` 时指定的扩展包视图目录中查找。这使得扩展包用户可以轻松地自定义或覆盖你的扩展包视图。

<a id="publishing-views" name="publishing-views"></a>
#### 发布视图

如果你想让视图可以发布到应用的 `resources/views/vendor` 目录，可以使用服务提供者的 `publishes` 方法。`publishes` 方法接收一个包含扩展包视图路径及其目标发布位置的数组：

```php
/**
 * Bootstrap the package services.
 */
public function boot(): void
{
    $this->loadViewsFrom(__DIR__.'/../resources/views', 'courier');

    $this->publishes([
        __DIR__.'/../resources/views' => resource_path('views/vendor/courier'),
    ]);
}
```

现在，当扩展包用户执行 Laravel 的 `vendor:publish` Artisan 命令时，你的扩展包视图将被复制到指定的发布位置。
<a id="view-components" name="view-components"></a>
### 视图组件

如果你正在构建一个使用 Blade 组件的扩展包，或者将组件放置在非常规目录中，你需要手动注册你的组件类及其 HTML 标签别名，以便 Laravel 知道在哪里找到该组件。通常，你应该在扩展包服务提供者的 `boot` 方法中注册你的组件：

```php
use Illuminate\Support\Facades\Blade;
use VendorPackage\View\Components\AlertComponent;

/**
 * Bootstrap your package's services.
 */
public function boot(): void
{
    Blade::component('package-alert', AlertComponent::class);
}
```

组件注册完成后，即可使用其标签别名进行渲染：

```blade
<x-package-alert/>
```

<a id="autoloading-package-components" name="autoloading-package-components"></a>
#### 自动加载扩展包组件

或者，你也可以使用 `componentNamespace` 方法按约定自动加载组件类。例如，`Nightshade` 扩展包可能包含位于 `Nightshade\Views\Components` 命名空间下的 `Calendar` 和 `ColorPicker` 组件：

```php
use Illuminate\Support\Facades\Blade;

/**
 * Bootstrap your package's services.
 */
public function boot(): void
{
    Blade::componentNamespace('Nightshade\\Views\\Components', 'nightshade');
}
```

这样就可以使用 `package-name::` 语法通过供应商命名空间来使用扩展包组件：

```blade
<x-nightshade::calendar />
<x-nightshade::color-picker />
```

Blade 会通过将组件名称转换为帕斯卡命名法（PascalCase）来自动检测与该组件关联的类。同时，也支持使用“点”语法来指定子目录。

<a id="anonymous-components" name="anonymous-components"></a>
#### 匿名组件

如果你的扩展包包含匿名组件，它们必须放置在扩展包“views”目录（由 [loadViewsFrom 方法](#views) 指定）下的 `components` 目录中。然后，你可以通过在组件名称前加上扩展包的视图命名空间前缀来渲染它们：

```blade
<x-courier::alert />
```

<a id="about-artisan-command" name="about-artisan-command"></a>
### “About” Artisan 命令

Laravel 内置的 `about` Artisan 命令提供了应用程序环境和配置的概要信息。扩展包可以通过 `AboutCommand` 类向该命令的输出中添加额外信息。通常，可以在扩展包服务提供者的 `boot` 方法中添加这些信息：

```php
use Illuminate\Foundation\Console\AboutCommand;

/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    AboutCommand::add('My Package', fn () => ['Version' => '1.0.0']);
}
```

<a id="commands" name="commands"></a>
## 命令

要向 Laravel 注册扩展包的 Artisan 命令，可以使用 `commands` 方法。该方法接收一个由命令类名组成的数组。命令注册完成后，即可使用 [Artisan CLI](/php/docs/13.x/artisan) 来执行它们：

```php
use Courier\Console\Commands\InstallCommand;
use Courier\Console\Commands\NetworkCommand;

/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    if ($this->app->runningInConsole()) {
        $this->commands([
            InstallCommand::class,
            NetworkCommand::class,
        ]);
    }
}
```

<a id="optimize-commands" name="optimize-commands"></a>
### 优化命令

Laravel 的 [optimize 命令](/php/docs/13.x/deployment#optimization) 会缓存应用程序的配置、事件、路由和视图。使用 `optimizes` 方法，你可以注册扩展包自己的 Artisan 命令，使其在执行 `optimize` 和 `optimize:clear` 命令时被调用：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    if ($this->app->runningInConsole()) {
        $this->optimizes(
            optimize: 'package:optimize',
            clear: 'package:clear-optimizations',
        );
    }
}
```

<a id="reload-commands" name="reload-commands"></a>
### 重载命令

Laravel 的 [reload 命令](/php/docs/13.x/deployment#reloading-services) 会终止所有正在运行的服务，以便系统进程监控器可以自动重启它们。使用 `reloads` 方法，你可以注册扩展包自己的 Artisan 命令，使其在执行 `reload` 命令时被调用：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    if ($this->app->runningInConsole()) {
        $this->reloads('package:reload');
    }
}
```

<a id="public-assets" name="public-assets"></a>
## 公共资源

你的扩展包可能包含 JavaScript、CSS 和图片等前端资源。要将这些资源发布到应用程序的 `public` 目录，请使用服务提供者的 `publishes` 方法。在此示例中，我们还将添加一个 `public` 资源组标签，以便轻松发布相关资源组：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->publishes([
        __DIR__.'/../public' => public_path('vendor/courier'),
    ], 'public');
}
```

现在，当你的扩展包用户执行 `vendor:publish` 命令时，你的资源将被复制到指定的发布位置。由于用户通常需要在每次更新扩展包时覆盖这些资源，因此他们可以使用 `--force` 选项：

```shell
php artisan vendor:publish --tag=public --force
```

<a id="publishing-file-groups" name="publishing-file-groups"></a>
## 发布文件组

你可能希望分别发布成组的扩展包前端资源和其他资源。例如，你可能希望允许用户仅发布扩展包的配置文件，而不必强制发布扩展包的前端资源。你可以在扩展包服务提供者中调用 `publishes` 方法时为它们添加“标签”来实现这一点。例如，让我们在扩展包服务提供者的 `boot` 方法中使用标签为 `courier` 扩展包定义两个发布组（`courier-config` 和 `courier-migrations`）：

```php
/**
 * Bootstrap any package services.
 */
public function boot(): void
{
    $this->publishes([
        __DIR__.'/../config/package.php' => config_path('package.php')
    ], 'courier-config');

    $this->publishesMigrations([
        __DIR__.'/../database/migrations/' => database_path('migrations')
    ], 'courier-migrations');
}
```

现在，你的用户在执行 `vendor:publish` 命令时，可以通过引用对应的标签来分别发布这些文件组：

```shell
php artisan vendor:publish --tag=courier-config
```

你的用户还可以使用 `--provider` 选项，发布你的扩展包服务提供者所定义的所有可发布文件：

```shell
php artisan vendor:publish --provider="Your\Package\ServiceProvider"
```
