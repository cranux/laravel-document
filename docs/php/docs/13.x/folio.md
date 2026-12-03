# Laravel Folio

- [简介](#introduction)
- [安装](#installation)
    - [页面路径 / URI](#page-paths-uris)
    - [子域名路由](#subdomain-routing)
- [创建路由](#creating-routes)
    - [嵌套路由](#nested-routes)
    - [索引路由](#index-routes)
- [路由参数](#route-parameters)
- [路由模型绑定](#route-model-binding)
    - [软删除模型](#soft-deleted-models)
- [渲染钩子](#render-hooks)
- [命名路由](#named-routes)
- [中间件](#middleware)
- [路由缓存](#route-caching)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Folio](https://github.com/laravel/folio) 是一个功能强大的基于页面的路由器，旨在简化 Laravel 应用中的路由定义。借助 Laravel Folio，生成路由就像在应用的 `resources/views/pages` 目录中创建 Blade 模板一样轻松。

例如，要创建一个可通过 `/greeting` URL 访问的页面，只需在应用的 `resources/views/pages` 目录中创建一个 `greeting.blade.php` 文件：

```blade
<div>
    Hello World
</div>
```

<a id="installation" name="installation"></a>
## 安装

首先，使用 Composer 包管理器将 Folio 安装到你的项目中：

```shell
composer require laravel/folio
```

安装 Folio 后，你可以执行 `folio:install` Artisan 命令，该命令会将 Folio 的服务提供者安装到你的应用中。此服务提供者会注册 Folio 搜索路由 / 页面的目录：

```shell
php artisan folio:install
```

<a id="page-paths-uris" name="page-paths-uris"></a>
### 页面路径 / URI

默认情况下，Folio 会从应用的 `resources/views/pages` 目录提供页面服务，但你可以在 Folio 服务提供者的 `boot` 方法中自定义这些目录。

例如，有时在同一个 Laravel 应用中指定多个 Folio 路径会非常方便。你可能希望为应用的“管理后台（admin）”区域设立一个单独的 Folio 页面目录，同时为应用其余页面使用另一个目录。

你可以使用 `Folio::path` 和 `Folio::uri` 方法来实现这一点。`path` 方法注册一个目录，Folio 在路由传入的 HTTP 请求时会扫描该目录中的页面；而 `uri` 方法则指定该页面目录的“基础 URI”：

```php
use Laravel\Folio\Folio;

Folio::path(resource_path('views/pages/guest'))->uri('/');

Folio::path(resource_path('views/pages/admin'))
    ->uri('/admin')
    ->middleware([
        '*' => [
            'auth',
            'verified',

            // ...
        ],
    ]);
```

<a id="subdomain-routing" name="subdomain-routing"></a>
### 子域名路由

你还可以根据传入请求的子域名路由到相应页面。例如，你可能希望将来自 `admin.example.com` 的请求路由到与其他 Folio 页面不同的目录。你可以通过在调用 `Folio::path` 方法之后链式调用 `domain` 方法来实现这一点：

```php
use Laravel\Folio\Folio;

Folio::domain('admin.example.com')
    ->path(resource_path('views/pages/admin'));
```

`domain` 方法还允许你将域名或子域名的一部分捕获为参数。这些参数将会被注入到你的页面模板中：

```php
use Laravel\Folio\Folio;

Folio::domain('{account}.example.com')
    ->path(resource_path('views/pages/admin'));
```

<a id="creating-routes" name="creating-routes"></a>
## 创建路由

你可以通过将 Blade 模板放入任意已挂载的 Folio 目录中来创建 Folio 路由。默认情况下，Folio 会挂载 `resources/views/pages` 目录，但你可以在 Folio 服务提供者的 `boot` 方法中自定义这些目录。

将 Blade 模板放入已挂载的 Folio 目录后，你就可以立即通过浏览器访问它。例如，放置在 `pages/schedule.blade.php` 的页面可以在浏览器中通过 `http://example.com/schedule` 访问。

要快速查看所有 Folio 页面 / 路由的列表，你可以调用 `folio:list` Artisan 命令：

```shell
php artisan folio:list
```

<a id="nested-routes" name="nested-routes"></a>
### 嵌套路由

你可以通过在某个 Folio 目录内创建一个或多个子目录来创建嵌套路由。例如，要创建一个可通过 `/user/profile` 访问的页面，请在 `pages/user` 目录中创建一个 `profile.blade.php` 模板：

```shell
php artisan folio:page user/profile

# pages/user/profile.blade.php → /user/profile
```

<a id="index-routes" name="index-routes"></a>
### 索引路由

有时，你可能希望将某个页面设为目录的“索引页”。通过在 Folio 目录中放置一个 `index.blade.php` 模板，任何指向该目录根路径的请求都会路由到该页面：

```shell
php artisan folio:page index
# pages/index.blade.php → /

php artisan folio:page users/index
# pages/users/index.blade.php → /users
```

<a id="route-parameters" name="route-parameters"></a>
## 路由参数

通常，你需要将传入请求 URL 中的某些片段注入到页面中，以便与之交互。例如，你可能需要获取正在显示个人资料的用户的“ID”。为此，你可以用方括号将页面文件名中的某个片段括起来：

```shell
php artisan folio:page "users/[id]"

# pages/users/[id].blade.php → /users/1
```

捕获到的片段可以在你的 Blade 模板中作为变量访问：

```html
<div>
    User {{ $id }}
</div>
```

要捕获多个片段，你可以在被括起来的片段前加上三个点 `...`：

```shell
php artisan folio:page "users/[...ids]"

# pages/users/[...ids].blade.php → /users/1/2/3
```

当捕获多个片段时，捕获到的片段将作为一个数组注入到页面中：

```html
<ul>
    @foreach ($ids as $id)
        <li>User {{ $id }}</li>
    @endforeach
</ul>
```

<a id="route-model-binding" name="route-model-binding"></a>
## 路由模型绑定

如果页面模板文件名中的通配符片段与你应用中的某个 Eloquent 模型相对应，Folio 将自动利用 Laravel 的路由模型绑定功能，并尝试将解析出的模型实例注入到你的页面中：

```shell
php artisan folio:page "users/[User]"

# pages/users/[User].blade.php → /users/1
```

捕获到的模型可以在你的 Blade 模板中作为变量访问。模型的变量名将转换为“驼峰命名法（camel case）”：

```html
<div>
    User {{ $user->id }}
</div>
```

#### 自定义键名

有时你可能希望使用 `id` 之外的字段来解析绑定的 Eloquent 模型。为此，你可以在页面文件名中指定该字段。例如，文件名为 `[Post:slug].blade.php` 的页面将尝试通过 `slug` 字段而不是 `id` 字段来解析绑定的模型。

在 Windows 系统上，你应该使用 `-` 来分隔模型名称和键名：`[Post-slug].blade.php`。

#### 模型位置

默认情况下，Folio 会在应用的 `app/Models` 目录中搜索你的模型。不过，如有需要，你可以在模板文件名中指定完全限定的模型类名：

```shell
php artisan folio:page "users/[.App.Models.User]"

# pages/users/[.App.Models.User].blade.php → /users/1
```

<a id="soft-deleted-models" name="soft-deleted-models"></a>
### 软删除模型

默认情况下，在解析隐式模型绑定时不会检索已被软删除的模型。不过，如果你愿意，可以通过在页面模板中调用 `withTrashed` 函数来指示 Folio 检索软删除模型：

```php
<?php

use function Laravel\Folio\{withTrashed};

withTrashed();

?>

<div>
    User {{ $user->id }}
</div>
```

<a id="render-hooks" name="render-hooks"></a>
## 渲染钩子

默认情况下，Folio 会将页面 Blade 模板的内容作为传入请求的响应返回。不过，你可以通过在页面模板中调用 `render` 函数来自定义响应。

`render` 函数接收一个闭包，该闭包会收到 Folio 正在渲染的 `View` 实例，使你能够向视图添加额外数据或自定义整个响应。除了接收 `View` 实例外，任何额外的路由参数或模型绑定也会一并提供给 `render` 闭包：

```php
<?php

use App\Models\Post;
use Illuminate\Support\Facades\Auth;
use Illuminate\View\View;

use function Laravel\Folio\render;

render(function (View $view, Post $post) {
    if (! Auth::user()->can('view', $post)) {
        return response('Unauthorized', 403);
    }

    return $view->with('photos', $post->author->photos);
}); ?>

<div>
    {{ $post->content }}
</div>

<div>
    This author has also taken {{ count($photos) }} photos.
</div>
```

<a id="named-routes" name="named-routes"></a>
## 命名路由

你可以使用 `name` 函数为给定页面的路由指定名称：

```php
<?php

use function Laravel\Folio\name;

name('users.index');
```

与 Laravel 的命名路由一样，你可以使用 `route` 函数为已分配名称的 Folio 页面生成 URL：

```blade
<a href="{{ route('users.index') }}">
    All Users
</a>
```

如果页面包含参数，只需将参数值传递给 `route` 函数即可：

```php
route('users.show', ['user' => $user]);
```

<a id="middleware" name="middleware"></a>
## 中间件

你可以通过在页面模板中调用 `middleware` 函数，将中间件应用到特定页面：

```php
<?php

use function Laravel\Folio\{middleware};

middleware(['auth', 'verified']);

?>

<div>
    Dashboard
</div>
```

或者，要为一组页面分配中间件，可以在调用 `Folio::path` 方法之后链式调用 `middleware` 方法。

为了指定中间件应该应用到哪些页面，可以使用与目标页面对应的 URL 模式作为中间件数组的键。可以使用 `*` 字符作为通配符：

```php
use Laravel\Folio\Folio;

Folio::path(resource_path('views/pages'))->middleware([
    'admin/*' => [
        'auth',
        'verified',

        // ...
    ],
]);
```

你可以在中间件数组中包含闭包，以定义内联的匿名中间件：

```php
use Closure;
use Illuminate\Http\Request;
use Laravel\Folio\Folio;

Folio::path(resource_path('views/pages'))->middleware([
    'admin/*' => [
        'auth',
        'verified',

        function (Request $request, Closure $next) {
            // ...

            return $next($request);
        },
    ],
]);
```

<a id="route-caching" name="route-caching"></a>
## 路由缓存

使用 Folio 时，你应该始终充分利用 [Laravel 的路由缓存功能](/php/docs/13.x/routing#route-caching)。Folio 会监听 `route:cache` Artisan 命令，以确保正确缓存 Folio 页面定义和路由名称，从而获得最佳性能。
