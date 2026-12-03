# 视图

- [简介](#introduction)
    - [使用 React / Svelte / Vue 编写视图](#writing-views-in-react-svelte-or-vue)
- [创建和渲染视图](#creating-and-rendering-views)
    - [嵌套视图目录](#nested-view-directories)
    - [创建第一个可用的视图](#creating-the-first-available-view)
    - [判断视图是否存在](#determining-if-a-view-exists)
- [向视图传递数据](#passing-data-to-views)
    - [与所有视图共享数据](#sharing-data-with-all-views)
- [视图合成器](#view-composers)
    - [视图创建器](#view-creators)
- [优化视图](#optimizing-views)

<a id="introduction" name="introduction"></a>
## 简介

当然，直接从路由和控制器返回完整的 HTML 文档字符串是不切实际的。值得庆幸的是，视图提供了一种便捷的方式，可以将我们所有的 HTML 放置在单独的文件中。

视图将控制器 / 应用逻辑与展示逻辑分离开来，并存储在 `resources/views` 目录中。在使用 Laravel 时，视图模板通常使用 [Blade 模板语言](/php/docs/13.x/blade)编写。一个简单的视图可能如下所示：

```blade
<!-- View stored in resources/views/greeting.blade.php -->

<html>
    <body>
        <h1>Hello, {{ $name }}</h1>
    </body>
</html>
```

由于该视图存储在 `resources/views/greeting.blade.php` 中，我们可以使用全局辅助函数 `view` 来返回它，如下所示：

```php
Route::get('/', function () {
    return view('greeting', ['name' => 'James']);
});
```

> [!NOTE]
> 想了解更多关于如何编写 Blade 模板的信息？请查阅完整的 [Blade 文档](/php/docs/13.x/blade)以快速入门。

<a id="writing-views-in-react-svelte-or-vue" name="writing-views-in-react-svelte-or-vue"></a>
### 使用 React / Svelte / Vue 编写视图

许多开发者不再选择通过 Blade 在 PHP 中编写前端模板，而是更倾向于使用 React、Svelte 或 Vue 来编写模板。得益于 [Inertia](https://inertiajs.com/)，Laravel 让这一过程变得轻松无痛——这是一个能将你的 React / Svelte / Vue 前端与 Laravel 后端无缝连接起来的库，而无需承担构建 SPA（单页应用）通常带来的复杂性。

我们的 [React、Svelte 和 Vue 应用入门套件](/php/docs/13.x/starter-kits)为你基于 Inertia 构建下一个 Laravel 应用提供了绝佳的起点。

<a id="creating-and-rendering-views" name="creating-and-rendering-views"></a>
## 创建和渲染视图

你可以在应用的 `resources/views` 目录中放置一个以 `.blade.php` 为扩展名的文件，或者使用 `make:view` Artisan 命令来创建视图：

```shell
php artisan make:view greeting
```

`.blade.php` 扩展名会告知框架该文件包含一个 [Blade 模板](/php/docs/13.x/blade)。Blade 模板不仅包含 HTML，还包含 Blade 指令，使你能够轻松地输出变量值、编写「if」条件语句、遍历数据等。

创建好视图后，你可以使用全局辅助函数 `view` 从应用的路由或控制器中返回该视图：

```php
Route::get('/', function () {
    return view('greeting', ['name' => 'James']);
});
```

也可以使用 `View` 门面来返回视图：

```php
use Illuminate\Support\Facades\View;

return View::make('greeting', ['name' => 'James']);
```

如你所见，传递给 `view` 辅助函数的第一个参数对应于 `resources/views` 目录中的视图文件名。第二个参数是一个数据数组，其中的数据将在视图中可用。在这个例子中，我们传递了 `name` 变量，并在视图中使用 [Blade 语法](/php/docs/13.x/blade)将其展示出来。

<a id="nested-view-directories" name="nested-view-directories"></a>
### 嵌套视图目录

视图也可以嵌套在 `resources/views` 目录的子目录中。可以使用「点」表示法来引用嵌套视图。例如，如果你的视图存储在 `resources/views/admin/profile.blade.php` 中，你可以从应用的路由或控制器中按如下方式返回它：

```php
return view('admin.profile', $data);
```

> [!WARNING]
> 视图目录名称不应包含 `.` 字符。

<a id="creating-the-first-available-view" name="creating-the-first-available-view"></a>
### 创建第一个可用的视图

使用 `View` 门面的 `first` 方法，你可以创建给定视图数组中第一个存在的视图。如果你的应用或扩展包允许自定义或覆盖视图，这会非常有用：

```php
use Illuminate\Support\Facades\View;

return View::first(['custom.admin', 'admin'], $data);
```

<a id="determining-if-a-view-exists" name="determining-if-a-view-exists"></a>
### 判断视图是否存在

如果你需要判断某个视图是否存在，可以使用 `View` 门面。如果视图存在，`exists` 方法将返回 `true`：

```php
use Illuminate\Support\Facades\View;

if (View::exists('admin.profile')) {
    // ...
}
```

<a id="passing-data-to-views" name="passing-data-to-views"></a>
## 向视图传递数据

正如你在前面的示例中所看到的，你可以向视图传递一个数据数组，使这些数据在视图中可用：

```php
return view('greetings', ['name' => 'Victoria']);
```

以这种方式传递信息时，数据应该是一个包含键值对的数组。向视图提供数据后，你就可以在视图中使用数据的键来访问对应的值，例如 `<?php echo $name; ?>`。

除了向 `view` 辅助函数传递一个完整的数据数组外，你还可以使用 `with` 方法向视图添加单个数据项。`with` 方法会返回视图对象的实例，因此你可以在返回视图之前继续进行链式调用：

```php
return view('greeting')
    ->with('name', 'Victoria')
    ->with('occupation', 'Astronaut');
```

<a id="sharing-data-with-all-views" name="sharing-data-with-all-views"></a>
### 与所有视图共享数据

有时，你可能需要与应用渲染的所有视图共享数据。你可以使用 `View` 门面的 `share` 方法来实现这一点。通常，你应该将对 `share` 方法的调用放置在服务提供者的 `boot` 方法中。你可以自由地将它们添加到 `App\Providers\AppServiceProvider` 类中，或者生成一个单独的服务提供者来专门管理它们：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\View;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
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
        View::share('key', 'value');
    }
}
```

<a id="view-composers" name="view-composers"></a>
## 视图合成器

视图合成器是在视图被渲染时调用的回调或类方法。如果你希望在每次渲染某个视图时都将数据绑定到该视图，视图合成器可以帮助你将该逻辑组织到同一个位置。如果应用中的多个路由或控制器都返回同一个视图，并且该视图总是需要某些特定的数据，那么视图合成器会显得尤为有用。

通常，视图合成器会在应用的某个[服务提供者](/php/docs/13.x/providers)中注册。在这个例子中，我们假设由 `App\Providers\AppServiceProvider` 来承载这段逻辑。

我们将使用 `View` 门面的 `composer` 方法来注册视图合成器。Laravel 默认没有为基于类的视图合成器提供目录，因此你可以根据自己的喜好自由组织它们。例如，你可以创建一个 `app/View/Composers` 目录来存放应用中所有的视图合成器：

```php
<?php

namespace App\Providers;

use App\View\Composers\ProfileComposer;
use Illuminate\Support\Facades;
use Illuminate\Support\ServiceProvider;
use Illuminate\View\View;

class AppServiceProvider extends ServiceProvider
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
        // Using class-based composers...
        Facades\View::composer('profile', ProfileComposer::class);

        // Using closure-based composers...
        Facades\View::composer('welcome', function (View $view) {
            // ...
        });

        Facades\View::composer('dashboard', function (View $view) {
            // ...
        });
    }
}
```

现在我们已经注册了视图合成器，每次渲染 `profile` 视图时，`App\View\Composers\ProfileComposer` 类的 `compose` 方法都会被执行。让我们来看一个视图合成器类的示例：

```php
<?php

namespace App\View\Composers;

use App\Repositories\UserRepository;
use Illuminate\View\View;

class ProfileComposer
{
    /**
     * Create a new profile composer.
     */
    public function __construct(
        protected UserRepository $users,
    ) {}

    /**
     * Bind data to the view.
     */
    public function compose(View $view): void
    {
        $view->with('count', $this->users->count());
    }
}
```

如你所见，所有视图合成器都是通过[服务容器](/php/docs/13.x/container)解析的，因此你可以在合成器的构造函数中通过类型提示注入任何所需的依赖项。

<a id="attaching-a-composer-to-multiple-views" name="attaching-a-composer-to-multiple-views"></a>
#### 将视图合成器附加到多个视图

你可以通过向 `composer` 方法的第一个参数传递一个视图数组，一次性将视图合成器附加到多个视图：

```php
use App\Views\Composers\MultiComposer;
use Illuminate\Support\Facades\View;

View::composer(
    ['profile', 'dashboard'],
    MultiComposer::class
);
```

`composer` 方法也接受 `*` 字符作为通配符，从而允许你将视图合成器附加到所有视图：

```php
use Illuminate\Support\Facades;
use Illuminate\View\View;

Facades\View::composer('*', function (View $view) {
    // ...
});
```

<a id="view-creators" name="view-creators"></a>
### 视图创建器

视图「创建器」与视图合成器非常相似；不过，视图创建器会在视图实例化后立即执行，而不是等到视图即将渲染时才执行。要注册视图创建器，请使用 `creator` 方法：

```php
use App\View\Creators\ProfileCreator;
use Illuminate\Support\Facades\View;

View::creator('profile', ProfileCreator::class);
```

<a id="optimizing-views" name="optimizing-views"></a>
## 优化视图

默认情况下，Blade 模板视图是按需编译的。当执行渲染视图的请求时，Laravel 会判断该视图是否存在已编译版本。如果文件存在，Laravel 接着会判断未编译视图的修改时间是否比已编译视图更晚。如果已编译视图不存在，或者未编译视图已被修改，Laravel 将重新编译该视图。

在请求期间编译视图可能会对性能产生轻微的负面影响，因此 Laravel 提供了 `view:cache` Artisan 命令，用于预编译应用所使用的所有视图。为了获得更高的性能，你可以将此命令作为部署流程的一部分来运行：

```shell
php artisan view:cache
```

你可以使用 `view:clear` 命令来清除视图缓存：

```shell
php artisan view:clear
```
