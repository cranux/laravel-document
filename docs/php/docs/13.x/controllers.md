# 控制器

- [简介](#introduction)
- [编写控制器](#writing-controllers)
    - [基础控制器](#basic-controllers)
    - [单动作控制器](#single-action-controllers)
- [控制器中间件](#controller-middleware)
    - [中间件属性](#middleware-attributes)
    - [授权属性](#authorization-attributes)
- [资源控制器](#resource-controllers)
    - [部分资源路由](#restful-partial-resource-routes)
    - [嵌套资源](#restful-nested-resources)
    - [命名资源路由](#restful-naming-resource-routes)
    - [命名资源路由参数](#restful-naming-resource-route-parameters)
    - [限定资源路由作用域](#restful-scoping-resource-routes)
    - [本地化资源 URI](#restful-localizing-resource-uris)
    - [补充资源控制器](#restful-supplementing-resource-controllers)
    - [单例资源控制器](#singleton-resource-controllers)
    - [中间件与资源控制器](#middleware-and-resource-controllers)
- [依赖注入与控制器](#dependency-injection-and-controllers)

<a id="introduction" name="introduction"></a>
## 简介

与其将所有请求处理逻辑都以闭包的形式定义在路由文件中，你或许更希望使用“控制器”类来组织这些行为。控制器可以将相关的请求处理逻辑归组到同一个类中。例如，`UserController` 类可以处理所有与用户相关的传入请求，包括展示、创建、更新和删除用户。默认情况下，控制器存放在 `app/Http/Controllers` 目录中。

<a id="writing-controllers" name="writing-controllers"></a>
## 编写控制器

<a id="basic-controllers" name="basic-controllers"></a>
### 基础控制器

要快速生成一个新的控制器，你可以运行 `make:controller` Artisan 命令。默认情况下，应用程序的所有控制器都存放在 `app/Http/Controllers` 目录中：

```shell
php artisan make:controller UserController
```

下面我们来看一个基础控制器的示例。一个控制器可以包含任意数量的公共方法，用于响应传入的 HTTP 请求：

```php
<?php

namespace App\Http\Controllers;

use App\Models\User;
use Illuminate\View\View;

class UserController extends Controller
{
    /**
     * Show the profile for a given user.
     */
    public function show(string $id): View
    {
        return view('user.profile', [
            'user' => User::findOrFail($id)
        ]);
    }
}
```

编写好控制器类和方法后，你可以像这样定义一个指向该控制器方法的路由：

```php
use App\Http\Controllers\UserController;

Route::get('/user/{id}', [UserController::class, 'show']);
```

当传入的请求匹配指定的路由 URI 时，系统将调用 `App\Http\Controllers\UserController` 类上的 `show` 方法，并将路由参数传递给该方法。

> [!NOTE]
> 控制器并非**必须**继承基类。不过，有时继承一个包含所有控制器共享方法的基础控制器类会更加方便。

<a id="single-action-controllers" name="single-action-controllers"></a>
### 单动作控制器

如果某个控制器操作特别复杂，你可能会发现将整个控制器类专门用于这单一操作会很方便。为此，你可以在控制器中只定义一个 `__invoke` 方法：

```php
<?php

namespace App\Http\Controllers;

class ProvisionServer extends Controller
{
    /**
     * Provision a new web server.
     */
    public function __invoke()
    {
        // ...
    }
}
```

为单动作控制器注册路由时，你不需要指定控制器方法。相反，只需将控制器的类名传递给路由器即可：

```php
use App\Http\Controllers\ProvisionServer;

Route::post('/server', ProvisionServer::class);
```

你可以通过在 `make:controller` Artisan 命令中使用 `--invokable` 选项来生成一个可调用控制器：

```shell
php artisan make:controller ProvisionServer --invokable
```

> [!NOTE]
> 控制器模板（stub）可以通过[发布模板](/php/docs/13.x/artisan#stub-customization)进行自定义。

<a id="controller-middleware" name="controller-middleware"></a>
## 控制器中间件

你可以在路由文件中为控制器的路由分配[中间件](/php/docs/13.x/middleware)：

```php
Route::get('/profile', [UserController::class, 'show'])->middleware('auth');
```

或者，你可能会发现在控制器类内部指定中间件更加方便。为此，你的控制器应实现 `HasMiddleware` 接口，该接口要求控制器具有一个静态的 `middleware` 方法。在该方法中，你可以返回一个应应用于控制器操作的中间件数组：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Routing\Controllers\HasMiddleware;
use Illuminate\Routing\Controllers\Middleware;

class UserController implements HasMiddleware
{
    /**
     * Get the middleware that should be assigned to the controller.
     */
    public static function middleware(): array
    {
        return [
            'auth',
            new Middleware('log', only: ['index']),
            new Middleware('subscribed', except: ['store']),
        ];
    }

    // ...
}
```

你还可以将控制器中间件定义为闭包，这为定义内联中间件提供了一种便捷方式，无需编写完整的中间件类：

```php
use Closure;
use Illuminate\Http\Request;

/**
 * Get the middleware that should be assigned to the controller.
 */
public static function middleware(): array
{
    return [
        function (Request $request, Closure $next) {
            return $next($request);
        },
    ];
}
```

<a id="middleware-attributes" name="middleware-attributes"></a>
### 中间件属性

你也可以使用 PHP 属性为控制器分配中间件：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Routing\Attributes\Controllers\Middleware;

#[Middleware('auth')]
#[Middleware('log', only: ['index'])]
#[Middleware('subscribed', except: ['store'])]
class UserController
{
    // ...
}
```

你也可以将中间件属性放置在单个控制器方法上。分配给方法的中间件将与类级别分配的中间件合并：

```php
<?php

namespace App\Http\Controllers;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Routing\Attributes\Controllers\Middleware;

#[Middleware('auth')]
class UserController
{
    #[Middleware('log')]
    #[Middleware('subscribed')]
    public function index()
    {
        // ...
    }

    #[Middleware(static function (Request $request, Closure $next) {
        // ...

        return $next($request);
    })]
    public function store()
    {
        // ...
    }
}
```

要从控制器或单个控制器方法中排除中间件，请使用 `WithoutMiddleware` 属性。你可以使用 `only` 和 `except` 参数将类级别的属性限制到特定的控制器方法：

```php
<?php

namespace App\Http\Controllers;

use App\Http\Middleware\EnsureTokenIsValid;
use Illuminate\Routing\Attributes\Controllers\WithoutMiddleware;

#[WithoutMiddleware('subscribed', except: ['index'])]
class UserController
{
    #[WithoutMiddleware(EnsureTokenIsValid::class)]
    public function index()
    {
        // ...
    }

    public function show()
    {
        // ...
    }
}
```

类级别的 `WithoutMiddleware` 属性会被子控制器继承。该属性只能移除路由中间件，不适用于[全局中间件](/php/docs/13.x/middleware#global-middleware)。

<a id="authorization-attributes" name="authorization-attributes"></a>
### 授权属性

如果你正在通过策略对控制器操作进行授权，可以使用 `Authorize` 属性作为 `can` 中间件的便捷简写：

```php
<?php

namespace App\Http\Controllers;

use App\Models\Comment;
use App\Models\Post;
use Illuminate\Routing\Attributes\Controllers\Authorize;

class CommentController
{
    #[Authorize('create', [Comment::class, 'post'])]
    public function store(Post $post)
    {
        // ...
    }

    #[Authorize('delete', 'comment')]
    public function destroy(Comment $comment)
    {
        // ...
    }
}
```

第一个参数是你希望授权的能力。第二个参数是应传递给策略的模型类、路由参数或多个参数。

<a id="resource-controllers" name="resource-controllers"></a>
## 资源控制器

如果你将应用程序中的每个 Eloquent 模型都视为一个“资源”，通常会对应用程序中的每个资源执行同一组操作。例如，假设你的应用程序包含一个 `Photo` 模型和一个 `Movie` 模型，用户很可能会创建、读取、更新或删除这些资源。

针对这种常见用例，Laravel 资源路由只需一行代码即可将典型的创建、读取、更新和删除（“CRUD”）路由分配给控制器。首先，我们可以使用 `make:controller` Artisan 命令的 `--resource` 选项来快速创建一个处理这些操作的控制器：

```shell
php artisan make:controller PhotoController --resource
```

该命令将在 `app/Http/Controllers/PhotoController.php` 生成一个控制器。该控制器将为每个可用的资源操作包含一个方法。接下来，你可以注册一条指向该控制器的资源路由：

```php
use App\Http\Controllers\PhotoController;

Route::resource('photos', PhotoController::class);
```

这一条路由声明会创建多个路由，用于处理该资源上的各种操作。生成的控制器中已经为每个操作预置了方法桩。请记住，你随时可以通过运行 `route:list` Artisan 命令来快速概览应用程序的路由。

你甚至可以通过向 `resources` 方法传递一个数组来一次性注册多个资源控制器：

```php
Route::resources([
    'photos' => PhotoController::class,
    'posts' => PostController::class,
]);
```

`softDeletableResources` 方法会注册多个全部启用了 `withTrashed` 方法的资源控制器：

```php
Route::softDeletableResources([
    'photos' => PhotoController::class,
    'posts' => PostController::class,
]);
```

<a id="actions-handled-by-resource-controllers" name="actions-handled-by-resource-controllers"></a>
#### 资源控制器处理的操作

<div class="overflow-auto">

| 请求方法 | URI | 操作 | 路由名称 |
| --------- | ---------------------- | ------- | -------------- |
| GET       | `/photos`              | index   | photos.index   |
| GET       | `/photos/create`       | create  | photos.create  |
| POST      | `/photos`              | store   | photos.store   |
| GET       | `/photos/{photo}`      | show    | photos.show    |
| GET       | `/photos/{photo}/edit` | edit    | photos.edit    |
| PUT/PATCH | `/photos/{photo}`      | update  | photos.update  |
| DELETE    | `/photos/{photo}`      | destroy | photos.destroy |

</div>

<a id="customizing-missing-model-behavior" name="customizing-missing-model-behavior"></a>
#### 自定义缺失模型行为

通常情况下，如果未找到隐式绑定的资源模型，系统将生成 404 HTTP 响应。不过，你可以在定义资源路由时通过调用 `missing` 方法来自定义此行为。`missing` 方法接收一个闭包，当任何资源路由找不到隐式绑定的模型时，都会调用该闭包：

```php
use App\Http\Controllers\PhotoController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Redirect;

Route::resource('photos', PhotoController::class)
    ->missing(function (Request $request) {
        return Redirect::route('photos.index');
    });
```

<a id="soft-deleted-models" name="soft-deleted-models"></a>
#### 软删除模型

通常情况下，隐式模型绑定不会检索已被[软删除](/php/docs/13.x/eloquent#soft-deleting)的模型，而是直接返回 404 HTTP 响应。不过，你可以在定义资源路由时调用 `withTrashed` 方法，指示框架允许访问已软删除的模型：

```php
use App\Http\Controllers\PhotoController;

Route::resource('photos', PhotoController::class)->withTrashed();
```

不带参数调用 `withTrashed` 将允许 `show`、`edit` 和 `update` 资源路由访问已软删除的模型。你也可以向 `withTrashed` 方法传递一个数组，以指定这些路由的子集：

```php
Route::resource('photos', PhotoController::class)->withTrashed(['show']);
```

<a id="specifying-the-resource-model" name="specifying-the-resource-model"></a>
#### 指定资源模型

如果你正在使用[路由模型绑定](/php/docs/13.x/routing#route-model-binding)，并且希望资源控制器的方法对模型实例进行类型提示，可以在生成控制器时使用 `--model` 选项：

```shell
php artisan make:controller PhotoController --model=Photo --resource
```

<a id="generating-form-requests" name="generating-form-requests"></a>
#### 生成表单请求

你可以在生成资源控制器时提供 `--requests` 选项，以指示 Artisan 为控制器的存储和更新方法生成[表单请求类](/php/docs/13.x/validation#form-request-validation)：

```shell
php artisan make:controller PhotoController --model=Photo --resource --requests
```

<a id="restful-partial-resource-routes" name="restful-partial-resource-routes"></a>
### 部分资源路由

声明资源路由时，你可以指定控制器应处理的部分操作子集，而不是全部默认操作：

```php
use App\Http\Controllers\PhotoController;

Route::resource('photos', PhotoController::class)->only([
    'index', 'show'
]);

Route::resource('photos', PhotoController::class)->except([
    'create', 'store', 'update', 'destroy'
]);
```

<a id="api-resource-routes" name="api-resource-routes"></a>
#### API 资源路由

声明供 API 使用的资源路由时，通常需要排除用于展示 HTML 模板的路由，例如 `create` 和 `edit`。为方便起见，你可以使用 `apiResource` 方法自动排除这两个路由：

```php
use App\Http\Controllers\PhotoController;

Route::apiResource('photos', PhotoController::class);
```

你可以通过向 `apiResources` 方法传递一个数组来一次性注册多个 API 资源控制器：

```php
use App\Http\Controllers\PhotoController;
use App\Http\Controllers\PostController;

Route::apiResources([
    'photos' => PhotoController::class,
    'posts' => PostController::class,
]);
```

要快速生成一个不包含 `create` 或 `edit` 方法的 API 资源控制器，可以在执行 `make:controller` 命令时使用 `--api` 开关：

```shell
php artisan make:controller PhotoController --api
```

<a id="restful-nested-resources" name="restful-nested-resources"></a>
### 嵌套资源

有时你可能需要为嵌套资源定义路由。例如，一张照片资源可能关联有多条评论。要嵌套资源控制器，你可以在路由声明中使用“点”表示法：

```php
use App\Http\Controllers\PhotoCommentController;

Route::resource('photos.comments', PhotoCommentController::class);
```

该路由将注册一个嵌套资源，可以通过如下 URI 访问：

```text
/photos/{photo}/comments/{comment}
```
<a id="scoping-nested-resources" name="scoping-nested-resources"></a>
#### 限定嵌套资源作用域

Laravel 的[隐式模型绑定](/php/docs/13.x/routing#implicit-model-binding-scoping)功能可以自动限定嵌套绑定的作用域，从而确保解析出的子模型确实属于父模型。在定义嵌套资源时使用 `scoped` 方法，即可启用自动作用域限定，并告知 Laravel 应通过哪个字段来检索子资源。有关如何实现此功能的更多信息，请参阅[限定资源路由作用域](#restful-scoping-resource-routes)文档。

<a id="shallow-nesting" name="shallow-nesting"></a>
#### 浅层嵌套

通常情况下，由于子 ID 本身已经是唯一标识符，因此并不一定需要在 URI 中同时包含父 ID 和子 ID。当使用自增主键等唯一标识符在 URI 片段中标识模型时，你可以选择使用“浅层嵌套（shallow nesting）”：

```php
use App\Http\Controllers\CommentController;

Route::resource('photos.comments', CommentController::class)->shallow();
```

该路由定义将生成以下路由：

<div class="overflow-auto">

| 动词 | URI | 操作 | 路由名称 |
| --- | --- | --- | --- |
| GET | `/photos/{photo}/comments` | index | photos.comments.index |
| GET | `/photos/{photo}/comments/create` | create | photos.comments.create |
| POST | `/photos/{photo}/comments` | store | photos.comments.store |
| GET | `/comments/{comment}` | show | comments.show |
| GET | `/comments/{comment}/edit` | edit | comments.edit |
| PUT/PATCH | `/comments/{comment}` | update | comments.update |
| DELETE | `/comments/{comment}` | destroy | comments.destroy |

</div>

<a id="restful-naming-resource-routes" name="restful-naming-resource-routes"></a>
### 命名资源路由

默认情况下，所有资源控制器操作都有一个路由名称；不过，你可以通过传入包含所需路由名称的 `names` 数组来覆盖这些默认名称：

```php
use App\Http\Controllers\PhotoController;

Route::resource('photos', PhotoController::class)->names([
    'create' => 'photos.build'
]);
```

<a id="restful-naming-resource-route-parameters" name="restful-naming-resource-route-parameters"></a>
### 命名资源路由参数

默认情况下，`Route::resource` 会根据资源名称的“单数”形式为资源路由创建路由参数。你可以使用 `parameters` 方法轻松按资源覆盖此默认行为。传递给 `parameters` 方法的数组应为资源名称与参数名称的关联数组：

```php
use App\Http\Controllers\AdminUserController;

Route::resource('users', AdminUserController::class)->parameters([
    'users' => 'admin_user'
]);
```

上面的示例将为该资源的 `show` 路由生成以下 URI：

```text
/users/{admin_user}
```

<a id="restful-scoping-resource-routes" name="restful-scoping-resource-routes"></a>
### 限定资源路由作用域

Laravel 的[作用域限定的隐式模型绑定](/php/docs/13.x/routing#implicit-model-binding-scoping)功能可以自动限定嵌套绑定的作用域，从而确保解析出的子模型确实属于父模型。在定义嵌套资源时使用 `scoped` 方法，即可启用自动作用域限定，并告知 Laravel 应通过哪个字段来检索子资源：

```php
use App\Http\Controllers\PhotoCommentController;

Route::resource('photos.comments', PhotoCommentController::class)->scoped([
    'comment' => 'slug',
]);
```

此路由将注册一个作用域限定的嵌套资源，可以通过类似以下的 URI 进行访问：

```text
/photos/{photo}/comments/{comment:slug}
```

当使用自定义键的隐式绑定作为嵌套路由参数时，Laravel 会自动限定查询作用域，按照约定猜测父模型上的关联关系名称，从而通过父模型检索嵌套模型。在此示例中，系统会假定 `Photo` 模型具有一个名为 `comments`（路由参数名称的复数形式）的关联关系，可用于检索 `Comment` 模型。

<a id="restful-localizing-resource-uris" name="restful-localizing-resource-uris"></a>
### 本地化资源 URI

默认情况下，`Route::resource` 会使用英文动词和复数规则创建资源 URI。如果你需要本地化 `create` 和 `edit` 操作动词，可以使用 `Route::resourceVerbs` 方法。这可以在应用程序 `App\Providers\AppServiceProvider` 的 `boot` 方法开头完成：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Route::resourceVerbs([
        'create' => 'crear',
        'edit' => 'editar',
    ]);
}
```

Laravel 的复数转换器支持[多种不同的语言，你可以根据需要进行配置](/php/docs/13.x/localization#pluralization-language)。一旦自定义了动词和复数语言，像 `Route::resource('publicacion', PublicacionController::class)` 这样的资源路由注册将会生成以下 URI：

```text
/publicacion/crear

/publicacion/{publicacion}/editar
```

<a id="restful-supplementing-resource-controllers" name="restful-supplementing-resource-controllers"></a>
### 补充资源控制器

如果你需要在默认资源路由集之外为资源控制器添加额外路由，则应在调用 `Route::resource` 方法之前定义这些路由；否则，由 `resource` 方法定义的路由可能会无意中覆盖你的补充路由：

```php
use App\Http\Controllers\PhotoController;

Route::get('/photos/popular', [PhotoController::class, 'popular']);
Route::resource('photos', PhotoController::class);
```

> [!NOTE]
> 请记住保持控制器的职责单一。如果你发现自己经常需要超出典型资源操作集的方法，请考虑将控制器拆分为两个更小的控制器。

<a id="singleton-resource-controllers" name="singleton-resource-controllers"></a>
### 单例资源控制器

有时，你的应用程序中会有仅存在单个实例的资源。例如，用户的“个人资料（profile）”可以被编辑或更新，但一个用户不能拥有多个“个人资料”。同样地，一张图片可能只有一个“缩略图（thumbnail）”。这些资源被称为“单例资源（singleton resources）”，意味着该资源有且仅有一个实例可以存在。在这些场景下，你可以注册一个“单例”资源控制器：

```php
use App\Http\Controllers\ProfileController;
use Illuminate\Support\Facades\Route;

Route::singleton('profile', ProfileController::class);
```

上述单例资源定义将注册以下路由。如你所见，单例资源不会注册“创建”路由，且已注册的路由不接受标识符，因为该资源只能存在一个实例：

<div class="overflow-auto">

| 动词 | URI | 操作 | 路由名称 |
| --- | --- | --- | --- |
| GET | `/profile` | show | profile.show |
| GET | `/profile/edit` | edit | profile.edit |
| PUT/PATCH | `/profile` | update | profile.update |

</div>

单例资源也可以嵌套在标准资源中：

```php
Route::singleton('photos.thumbnail', ThumbnailController::class);
```

在此示例中，`photos` 资源将拥有所有[标准资源路由](#actions-handled-by-resource-controllers)；而 `thumbnail` 资源将是一个单例资源，包含以下路由：

<div class="overflow-auto">

| 动词 | URI | 操作 | 路由名称 |
| --- | --- | --- | --- |
| GET | `/photos/{photo}/thumbnail` | show | photos.thumbnail.show |
| GET | `/photos/{photo}/thumbnail/edit` | edit | photos.thumbnail.edit |
| PUT/PATCH | `/photos/{photo}/thumbnail` | update | photos.thumbnail.update |

</div>

<a id="creatable-singleton-resources" name="creatable-singleton-resources"></a>
#### 可创建的单例资源

有时，你可能希望为单例资源定义创建和存储路由。为此，你可以在注册单例资源路由时调用 `creatable` 方法：

```php
Route::singleton('photos.thumbnail', ThumbnailController::class)->creatable();
```

在此示例中，将注册以下路由。如你所见，可创建的单例资源还会注册一个 `DELETE` 路由：

<div class="overflow-auto">

| 动词 | URI | 操作 | 路由名称 |
| --- | --- | --- | --- |
| GET | `/photos/{photo}/thumbnail/create` | create | photos.thumbnail.create |
| POST | `/photos/{photo}/thumbnail` | store | photos.thumbnail.store |
| GET | `/photos/{photo}/thumbnail` | show | photos.thumbnail.show |
| GET | `/photos/{photo}/thumbnail/edit` | edit | photos.thumbnail.edit |
| PUT/PATCH | `/photos/{photo}/thumbnail` | update | photos.thumbnail.update |
| DELETE | `/photos/{photo}/thumbnail` | destroy | photos.thumbnail.destroy |

</div>

如果你希望 Laravel 为单例资源注册 `DELETE` 路由，但不注册创建或存储路由，可以使用 `destroyable` 方法：

```php
Route::singleton(...)->destroyable();
```

<a id="api-singleton-resources" name="api-singleton-resources"></a>
#### API 单例资源

`apiSingleton` 方法可用于注册通过 API 进行操作的单例资源，从而不再需要 `create` 和 `edit` 路由：

```php
Route::apiSingleton('profile', ProfileController::class);
```

当然，API 单例资源也可以设为 `creatable`，这将为该资源注册 `store` 和 `destroy` 路由：

```php
Route::apiSingleton('photos.thumbnail', ProfileController::class)->creatable();
```
<a id="middleware-and-resource-controllers" name="middleware-and-resource-controllers"></a>
### 中间件与资源控制器

Laravel 允许你使用 `middleware`、`middlewareFor` 和 `withoutMiddlewareFor` 方法为资源路由的所有方法或仅特定方法分配中间件。这些方法提供了对每个资源操作所应用中间件的细粒度控制。

#### 为所有方法应用中间件

你可以使用 `middleware` 方法为资源路由或单例资源路由生成的所有路由分配中间件：

```php
Route::resource('users', UserController::class)
    ->middleware(['auth', 'verified']);

Route::singleton('profile', ProfileController::class)
    ->middleware('auth');
```

#### 为特定方法应用中间件

你可以使用 `middlewareFor` 方法为给定资源控制器的一个或多个特定方法分配中间件：

```php
Route::resource('users', UserController::class)
    ->middlewareFor('show', 'auth');

Route::apiResource('users', UserController::class)
    ->middlewareFor(['show', 'update'], 'auth');

Route::resource('users', UserController::class)
    ->middlewareFor('show', 'auth')
    ->middlewareFor('update', 'auth');

Route::apiResource('users', UserController::class)
    ->middlewareFor(['show', 'update'], ['auth', 'verified']);
```

`middlewareFor` 方法也可以与单例资源控制器和 API 单例资源控制器配合使用：

```php
Route::singleton('profile', ProfileController::class)
    ->middlewareFor('show', 'auth');

Route::apiSingleton('profile', ProfileController::class)
    ->middlewareFor(['show', 'update'], 'auth');
```

#### 从特定方法中排除中间件

你可以使用 `withoutMiddlewareFor` 方法从资源控制器的特定方法中排除中间件：

```php
Route::middleware(['auth', 'verified', 'subscribed'])->group(function () {
    Route::resource('users', UserController::class)
        ->withoutMiddlewareFor('index', ['auth', 'verified'])
        ->withoutMiddlewareFor(['create', 'store'], 'verified')
        ->withoutMiddlewareFor('destroy', 'subscribed');
});
```

<a id="dependency-injection-and-controllers" name="dependency-injection-and-controllers"></a>
## 依赖注入与控制器

<a id="constructor-injection" name="constructor-injection"></a>
#### 构造函数注入

Laravel [服务容器](/php/docs/13.x/container)用于解析所有 Laravel 控制器。因此，你可以在控制器的构造函数中对控制器可能需要的任何依赖项进行类型提示。声明的依赖项将自动被解析并注入到控制器实例中：

```php
<?php

namespace App\Http\Controllers;

use App\Repositories\UserRepository;

class UserController extends Controller
{
    /**
     * Create a new controller instance.
     */
    public function __construct(
        protected UserRepository $users,
    ) {}
}
```

<a id="method-injection" name="method-injection"></a>
#### 方法注入

除了构造函数注入之外，你还可以对控制器的方法进行依赖项类型提示。方法注入的一个常见用例是将 `Illuminate\Http\Request` 实例注入到控制器方法中：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class UserController extends Controller
{
    /**
     * Store a new user.
     */
    public function store(Request $request): RedirectResponse
    {
        $name = $request->name;

        // Store the user...

        return redirect('/users');
    }
}
```

如果你的控制器方法还需要接收来自路由参数的输入，请将路由参数列在其他依赖项之后。例如，如果你的路由定义如下：

```php
use App\Http\Controllers\UserController;

Route::put('/user/{id}', [UserController::class, 'update']);
```

你仍然可以对 `Illuminate\Http\Request` 进行类型提示，并通过如下方式定义控制器方法来访问 `id` 参数：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class UserController extends Controller
{
    /**
     * Update the given user.
     */
    public function update(Request $request, string $id): RedirectResponse
    {
        // Update the user...

        return redirect('/users');
    }
}
```
