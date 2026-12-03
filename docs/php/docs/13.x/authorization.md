# 授权

- [简介](#introduction)
- [Gate](#gates)
    - [编写 Gate](#writing-gates)
    - [授权操作](#authorizing-actions-via-gates)
    - [Gate 响应](#gate-responses)
    - [拦截 Gate 检查](#intercepting-gate-checks)
    - [内联授权](#inline-authorization)
- [创建策略](#creating-policies)
    - [生成策略](#generating-policies)
    - [注册策略](#registering-policies)
- [编写策略](#writing-policies)
    - [策略方法](#policy-methods)
    - [策略响应](#policy-responses)
    - [不包含模型的方法](#methods-without-models)
    - [访客用户](#guest-users)
    - [策略过滤器](#policy-filters)
- [使用策略授权操作](#authorizing-actions-using-policies)
    - [通过 User 模型](#via-the-user-model)
    - [通过 Gate 门面](#via-the-gate-facade)
    - [通过中间件](#via-middleware)
    - [通过 Blade 模板](#via-blade-templates)
    - [提供额外的上下文](#supplying-additional-context)
- [授权与 Inertia](#authorization-and-inertia)

<a id="introduction" name="introduction"></a>
## 简介

除了提供内置的[身份验证](/php/docs/13.x/authentication)服务之外，Laravel 还提供了一种简单的方式来针对指定资源对用户操作进行授权。例如，即使用户已通过身份验证，他们也可能无权更新或删除应用所管理的某些 Eloquent 模型或数据库记录。Laravel 的授权功能提供了一种简单且有条理的方式来管理这类授权检查。

Laravel 提供了两种主要的授权方式：[Gate](#gates) 和[策略（Policy）](#creating-policies)。可以把 Gate 和策略想象成路由和控制器：Gate 提供了一种基于闭包的简单授权方式；而策略则与控制器类似，围绕特定模型或资源来组织授权逻辑。在本文档中，我们将先探讨 Gate，然后再介绍策略。

在构建应用时，你无需在仅使用 Gate 或仅使用策略之间二选一。大多数应用很可能会混合使用 Gate 和策略，这完全没问题！Gate 最适合与任何模型或资源都无关的操作，例如查看管理员仪表盘。相比之下，当你希望针对特定模型或资源授权某项操作时，则应使用策略。

<a id="gates" name="gates"></a>
## Gate

<a id="writing-gates" name="writing-gates"></a>
### 编写 Gate

> [!WARNING]
> Gate 是学习 Laravel 授权功能基础的绝佳方式；不过，在构建健壮的 Laravel 应用时，你应该考虑使用[策略](#creating-policies)来组织你的授权规则。

Gate 本质上就是用于判断用户是否有权执行指定操作的闭包。通常，Gate 会使用 `Gate` 门面定义在 `App\Providers\AppServiceProvider` 类的 `boot` 方法中。Gate 总是将用户实例作为第一个参数，并且可以按需接收额外参数（例如相关的 Eloquent 模型）。

在下面的示例中，我们将定义一个 Gate 来判断用户是否可以更新指定的 `App\Models\Post` 模型。该 Gate 将通过比对用户的 `id` 与创建该文章的用户的 `user_id` 来实现这一判断：

```php
use App\Models\Post;
use App\Models\User;
use Illuminate\Support\Facades\Gate;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Gate::define('update-post', function (User $user, Post $post) {
        return $user->id === $post->user_id;
    });
}
```

与控制器类似，Gate 也可以使用类回调数组来定义：

```php
use App\Policies\PostPolicy;
use Illuminate\Support\Facades\Gate;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Gate::define('update-post', [PostPolicy::class, 'update']);
}
```

<a id="authorizing-actions-via-gates" name="authorizing-actions-via-gates"></a>
### 授权操作

要使用 Gate 对操作进行授权，可以使用 `Gate` 门面提供的 `allows` 或 `denies` 方法。请注意，你无需向这些方法传递当前已认证的用户，Laravel 会自动将用户传入 Gate 闭包中。通常会在应用控制器中执行需要授权的操作之前调用 Gate 授权方法：

```php
<?php

namespace App\Http\Controllers;

use App\Models\Post;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;

class PostController extends Controller
{
    /**
     * Update the given post.
     */
    public function update(Request $request, Post $post): RedirectResponse
    {
        if (! Gate::allows('update-post', $post)) {
            abort(403);
        }

        // Update the post...

        return redirect('/posts');
    }
}
```

如果你想判断当前已认证用户以外的其他用户是否有权执行某项操作，可以使用 `Gate` 门面上的 `forUser` 方法：

```php
if (Gate::forUser($user)->allows('update-post', $post)) {
    // The user can update the post...
}

if (Gate::forUser($user)->denies('update-post', $post)) {
    // The user can't update the post...
}
```

你可以使用 `any` 或 `none` 方法一次性对多个操作进行授权检查：

```php
if (Gate::any(['update-post', 'delete-post'], $post)) {
    // The user can update or delete the post...
}

if (Gate::none(['update-post', 'delete-post'], $post)) {
    // The user can't update or delete the post...
}
```

<a id="authorizing-or-throwing-exceptions" name="authorizing-or-throwing-exceptions"></a>
#### 授权或抛出异常

如果你想尝试授权某项操作，并在用户无权执行该操作时自动抛出 `Illuminate\Auth\Access\AuthorizationException` 异常，可以使用 `Gate` 门面的 `authorize` 方法。Laravel 会自动将 `AuthorizationException` 实例转换为 403 HTTP 响应：

```php
Gate::authorize('update-post', $post);

// The action is authorized...
```

<a id="gates-supplying-additional-context" name="gates-supplying-additional-context"></a>
#### 提供额外的上下文

用于权限授权的 Gate 方法（`allows`、`denies`、`check`、`any`、`none`、`authorize`、`can`、`cannot`）以及授权相关的 [Blade 指令](#via-blade-templates)（`@can`、`@cannot`、`@canany`）都可以接收一个数组作为第二个参数。这些数组元素会作为参数传递给 Gate 闭包，用于在做出授权决策时提供额外的上下文：

```php
use App\Models\Category;
use App\Models\User;
use Illuminate\Support\Facades\Gate;

Gate::define('create-post', function (User $user, Category $category, bool $pinned) {
    if (! $user->canPublishToGroup($category->group)) {
        return false;
    } elseif ($pinned && ! $user->canPinPosts()) {
        return false;
    }

    return true;
});

if (Gate::check('create-post', [$category, $pinned])) {
    // The user can create the post...
}
```

<a id="gate-responses" name="gate-responses"></a>
### Gate 响应

到目前为止，我们只探讨了返回简单布尔值的 Gate。不过，有时你可能希望返回更详细的响应（包括错误消息）。为此，你可以从 Gate 中返回一个 `Illuminate\Auth\Access\Response` 实例：

```php
use App\Models\User;
use Illuminate\Auth\Access\Response;
use Illuminate\Support\Facades\Gate;

Gate::define('edit-settings', function (User $user) {
    return $user->isAdmin
        ? Response::allow()
        : Response::deny('You must be an administrator.');
});
```

即使你在 Gate 中返回了授权响应，`Gate::allows` 方法仍然只会返回一个简单的布尔值；不过，你可以使用 `Gate::inspect` 方法来获取由 Gate 返回的完整授权响应：

```php
$response = Gate::inspect('edit-settings');

if ($response->allowed()) {
    // The action is authorized...
} else {
    echo $response->message();
}
```

当你使用在操作未获授权时会抛出 `AuthorizationException` 的 `Gate::authorize` 方法时，授权响应提供的错误消息会被传递到 HTTP 响应中：

```php
Gate::authorize('edit-settings');

// The action is authorized...
```

<a id="customizing-gate-response-status" name="customizing-gate-response-status"></a>
#### 自定义 HTTP 响应状态码

当操作被 Gate 拒绝时，默认会返回 `403` HTTP 响应；不过，有时返回其他 HTTP 状态码会更有用。你可以使用 `Illuminate\Auth\Access\Response` 类上的 `denyWithStatus` 静态构造器，自定义授权检查失败时返回的 HTTP 状态码：

```php
use App\Models\User;
use Illuminate\Auth\Access\Response;
use Illuminate\Support\Facades\Gate;

Gate::define('edit-settings', function (User $user) {
    return $user->isAdmin
        ? Response::allow()
        : Response::denyWithStatus(404);
});
```

由于通过 `404` 响应隐藏资源是 Web 应用中非常常见的模式，为了方便起见，框架还提供了 `denyAsNotFound` 方法：

```php
use App\Models\User;
use Illuminate\Auth\Access\Response;
use Illuminate\Support\Facades\Gate;

Gate::define('edit-settings', function (User $user) {
    return $user->isAdmin
        ? Response::allow()
        : Response::denyAsNotFound();
});
```

<a id="intercepting-gate-checks" name="intercepting-gate-checks"></a>
### 拦截 Gate 检查

有时，你可能希望为特定用户授予所有权限。可以使用 `before` 方法定义一个在所有其他授权检查之前运行的闭包：

```php
use App\Models\User;
use Illuminate\Support\Facades\Gate;

Gate::before(function (User $user, string $ability) {
    if ($user->isAdministrator()) {
        return true;
    }
});
```

如果 `before` 闭包返回了一个非 `null` 的结果，该结果将被视为本次授权检查的最终结果。

你可以使用 `after` 方法定义一个在所有其他授权检查之后执行的闭包：

```php
use App\Models\User;

Gate::after(function (User $user, string $ability, bool|null $result, mixed $arguments) {
    if ($user->isAdministrator()) {
        return true;
    }
});
```

`after` 闭包返回的值不会覆盖授权检查的结果，除非 Gate 或策略返回了 `null`。

<a id="inline-authorization" name="inline-authorization"></a>
### 内联授权

有时，你可能希望判断当前已认证的用户是否有权执行某项操作，而又不想为此编写专门的 Gate。Laravel 允许你通过 `Gate::allowIf` 和 `Gate::denyIf` 方法执行此类「内联」授权检查。内联授权不会执行任何已定义的[「before」或「after」授权钩子](#intercepting-gate-checks)：

```php
use App\Models\User;
use Illuminate\Support\Facades\Gate;

Gate::allowIf(fn (User $user) => $user->isAdministrator());

Gate::denyIf(fn (User $user) => $user->banned());
```

如果操作未获授权或当前没有已认证用户，Laravel 将自动抛出 `Illuminate\Auth\Access\AuthorizationException` 异常。Laravel 的异常处理器会自动将 `AuthorizationException` 实例转换为 403 HTTP 响应。

<a id="creating-policies" name="creating-policies"></a>
## 创建策略

<a id="generating-policies" name="generating-policies"></a>
### 生成策略

策略（Policy）是围绕特定模型或资源组织授权逻辑的类。例如，如果你的应用是一个博客，你可能会有一个 `App\Models\Post` 模型以及对应的 `App\Policies\PostPolicy`，用于授权诸如创建或更新文章等用户操作。

你可以使用 `make:policy` Artisan 命令生成策略。生成的策略将放置在 `app/Policies` 目录中；如果应用中不存在该目录，Laravel 会为你自动创建：

```shell
php artisan make:policy PostPolicy
```

`make:policy` 命令默认会生成一个空策略类。如果你希望生成一个包含与查看、创建、更新和删除资源相关的示例策略方法的类，可以在执行该命令时提供 `--model` 选项：

```shell
php artisan make:policy PostPolicy --model=Post
```

<a id="registering-policies" name="registering-policies"></a>
### 注册策略

<a id="policy-discovery" name="policy-discovery"></a>
#### 策略自动发现

默认情况下，只要模型和策略遵循标准的 Laravel 命名约定，Laravel 就会自动发现策略。具体来说，策略必须位于包含模型目录的同级或上级目录中的 `Policies` 目录下。例如，模型可以放在 `app/Models` 目录中，而策略可以放在 `app/Policies` 目录中。在这种情况下，Laravel 会先在 `app/Models/Policies` 中查找策略，然后在 `app/Policies` 中查找。此外，策略名称必须与模型名称匹配，并带有 `Policy` 后缀。因此，`User` 模型对应的是 `UserPolicy` 策略类。

如果你想定义自己的策略发现逻辑，可以使用 `Gate::guessPolicyNamesUsing` 方法注册自定义的策略发现回调。通常应在应用的 `AppServiceProvider` 的 `boot` 方法中调用该方法：

```php
use Illuminate\Support\Facades\Gate;

Gate::guessPolicyNamesUsing(function (string $modelClass) {
    // Return the name of the policy class for the given model...
});
```

<a id="manually-registering-policies" name="manually-registering-policies"></a>
#### 手动注册策略

你可以使用 `Gate` 门面，在应用的 `AppServiceProvider` 的 `boot` 方法中手动注册策略及其对应的模型：

```php
use App\Models\Order;
use App\Policies\OrderPolicy;
use Illuminate\Support\Facades\Gate;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Gate::policy(Order::class, OrderPolicy::class);
}
```

或者，你也可以在模型类上放置 `UsePolicy` 属性，以告知 Laravel 该模型对应的策略：

```php
<?php

namespace App\Models;

use App\Policies\OrderPolicy;
use Illuminate\Database\Eloquent\Attributes\UsePolicy;
use Illuminate\Database\Eloquent\Model;

#[UsePolicy(OrderPolicy::class)]
class Order extends Model
{
    //
}
```

<a id="writing-policies" name="writing-policies"></a>
## 编写策略

<a id="policy-methods" name="policy-methods"></a>
### 策略方法

注册策略类后，你可以为它所授权的每项操作添加对应的方法。例如，让我们在 `PostPolicy` 上定义一个 `update` 方法，用于判断指定的 `App\Models\User` 是否可以更新指定的 `App\Models\Post` 实例。

`update` 方法将接收一个 `User` 实例和一个 `Post` 实例作为参数，并应返回 `true` 或 `false`，表示用户是否有权更新给定的 `Post`。因此，在此示例中，我们将验证用户的 `id` 是否与文章上的 `user_id` 相匹配：

```php
<?php

namespace App\Policies;

use App\Models\Post;
use App\Models\User;

class PostPolicy
{
    /**
     * Determine if the given post can be updated by the user.
     */
    public function update(User $user, Post $post): bool
    {
        return $user->id === $post->user_id;
    }
}
```

你可以根据需要继续在策略上为其授权的各种操作定义其他方法。例如，你可以定义 `view` 或 `delete` 方法来授权与 `Post` 相关的各类操作，但请记住，你可以自由地为策略方法起任何名称。

如果你在通过 Artisan 控制台生成策略时使用了 `--model` 选项，那么生成的策略类中就已经包含了 `viewAny`、`view`、`create`、`update`、`delete`、`restore` 和 `forceDelete` 操作对应的方法。

> [!NOTE]
> 所有策略都会通过 Laravel [服务容器](/php/docs/13.x/container)进行解析，因此你可以在策略的构造函数中对任何所需的依赖进行类型提示，使其自动完成依赖注入。

<a id="policy-responses" name="policy-responses"></a>
### 策略响应

到目前为止，我们只探讨了返回简单布尔值的策略方法。不过，有时你可能希望返回更详细的响应（包括错误消息）。为此，你可以从策略方法中返回一个 `Illuminate\Auth\Access\Response` 实例：

```php
use App\Models\Post;
use App\Models\User;
use Illuminate\Auth\Access\Response;

/**
 * Determine if the given post can be updated by the user.
 */
public function update(User $user, Post $post): Response
{
    return $user->id === $post->user_id
        ? Response::allow()
        : Response::deny('You do not own this post.');
}
```

当你从策略中返回授权响应时，`Gate::allows` 方法仍然会返回一个简单的布尔值；不过，你可以使用 `Gate::inspect` 方法来获取由 Gate 返回的完整授权响应：

```php
use Illuminate\Support\Facades\Gate;

$response = Gate::inspect('update', $post);

if ($response->allowed()) {
    // The action is authorized...
} else {
    echo $response->message();
}
```

当你使用在操作未获授权时会抛出 `AuthorizationException` 的 `Gate::authorize` 方法时，授权响应提供的错误消息会被传递到 HTTP 响应中：

```php
Gate::authorize('update', $post);

// The action is authorized...
```

<a id="customizing-policy-response-status" name="customizing-policy-response-status"></a>
#### 自定义 HTTP 响应状态码

当操作被策略方法拒绝时，默认会返回 `403` HTTP 响应；不过，有时返回其他 HTTP 状态码会更有用。你可以使用 `Illuminate\Auth\Access\Response` 类上的 `denyWithStatus` 静态构造器，自定义授权检查失败时返回的 HTTP 状态码：

```php
use App\Models\Post;
use App\Models\User;
use Illuminate\Auth\Access\Response;

/**
 * Determine if the given post can be updated by the user.
 */
public function update(User $user, Post $post): Response
{
    return $user->id === $post->user_id
        ? Response::allow()
        : Response::denyWithStatus(404);
}
```

由于通过 `404` 响应隐藏资源是 Web 应用中非常常见的模式，为了方便起见，框架还提供了 `denyAsNotFound` 方法：

```php
use App\Models\Post;
use App\Models\User;
use Illuminate\Auth\Access\Response;

/**
 * Determine if the given post can be updated by the user.
 */
public function update(User $user, Post $post): Response
{
    return $user->id === $post->user_id
        ? Response::allow()
        : Response::denyAsNotFound();
}
```

<a id="methods-without-models" name="methods-without-models"></a>
### 不包含模型的方法

某些策略方法仅接收当前已认证用户的实例。这种情况在授权 `create` 操作时最为常见。例如，如果你正在构建一个博客，你可能希望判断用户是否完全有权创建任何文章。在这些情况下，你的策略方法只需接收一个用户实例作为参数：

```php
/**
 * Determine if the given user can create posts.
 */
public function create(User $user): bool
{
    return $user->role == 'writer';
}
```

<a id="guest-users" name="guest-users"></a>
### 访客用户

默认情况下，如果传入的 HTTP 请求不是由已认证用户发起的，所有 Gate 和策略都会自动返回 `false`。不过，你可以通过为用户参数定义声明「可选」类型提示或提供 `null` 默认值，来允许这些授权检查继续传递到你的 Gate 和策略中：

```php
<?php

namespace App\Policies;

use App\Models\Post;
use App\Models\User;

class PostPolicy
{
    /**
     * Determine if the given post can be updated by the user.
     */
    public function update(?User $user, Post $post): bool
    {
        return $user?->id === $post->user_id;
    }
}
```
<a id="policy-filters" name="policy-filters"></a>
### 策略过滤器

对于某些用户，你可能希望授权其执行给定策略中的所有操作。要实现这一点，可以在策略上定义一个 `before` 方法。`before` 方法会在策略上的任何其他方法之前执行，使你有机会在实际调用目标策略方法之前授权该操作。此功能最常用于授权应用管理员执行任何操作：

```php
use App\Models\User;

/**
 * Perform pre-authorization checks.
 */
public function before(User $user, string $ability): bool|null
{
    if ($user->isAdministrator()) {
        return true;
    }

    return null;
}
```

如果你想拒绝特定类型用户的所有授权检查，可以从 `before` 方法返回 `false`。如果返回 `null`，授权检查将继续向下传递到对应的策略方法。

> [!WARNING]
> 如果策略类中不包含与正在检查的能力名称相匹配的方法，则不会调用该策略类的 `before` 方法。

<a id="authorizing-actions-using-policies" name="authorizing-actions-using-policies"></a>
## 使用策略授权操作

<a id="via-the-user-model" name="via-the-user-model"></a>
### 通过 User 模型

Laravel 应用自带的 `App\Models\User` 模型包含两个用于授权操作的便捷方法：`can` 和 `cannot`。`can` 和 `cannot` 方法接收你希望授权的操作名称和相关模型。例如，我们来判断用户是否有权更新给定的 `App\Models\Post` 模型。通常，这会在控制器方法中完成：

```php
<?php

namespace App\Http\Controllers;

use App\Models\Post;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class PostController extends Controller
{
    /**
     * Update the given post.
     */
    public function update(Request $request, Post $post): RedirectResponse
    {
        if ($request->user()->cannot('update', $post)) {
            abort(403);
        }

        // Update the post...

        return redirect('/posts');
    }
}
```

如果已为给定模型[注册了策略](#registering-policies)，`can` 方法将自动调用相应的策略并返回布尔值结果。如果未为该模型注册策略，`can` 方法将尝试调用与给定操作名称匹配的基于闭包的 Gate。

<a id="user-model-actions-that-dont-require-models" name="user-model-actions-that-dont-require-models"></a>
#### 不需要模型的操作

请记住，某些操作可能对应于像 `create` 这样不需要模型实例的策略方法。在这些情况下，你可以向 `can` 方法传递一个类名。该类名将用于确定在授权该操作时使用哪个策略：

```php
<?php

namespace App\Http\Controllers;

use App\Models\Post;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class PostController extends Controller
{
    /**
     * Create a post.
     */
    public function store(Request $request): RedirectResponse
    {
        if ($request->user()->cannot('create', Post::class)) {
            abort(403);
        }

        // Create the post...

        return redirect('/posts');
    }
}
```

<a id="via-the-gate-facade" name="via-the-gate-facade"></a>
### 通过 `Gate` 门面

除了 `App\Models\User` 模型提供的便捷方法之外，你还可以随时通过 `Gate` 门面的 `authorize` 方法来授权操作。

与 `can` 方法一样，该方法接收你希望授权的操作名称和相关模型。如果操作未获授权，`authorize` 方法将抛出 `Illuminate\Auth\Access\AuthorizationException` 异常，Laravel 异常处理器会自动将其转换为状态码为 403 的 HTTP 响应：

```php
<?php

namespace App\Http\Controllers;

use App\Models\Post;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;

class PostController extends Controller
{
    /**
     * Update the given blog post.
     *
     * @throws \Illuminate\Auth\Access\AuthorizationException
     */
    public function update(Request $request, Post $post): RedirectResponse
    {
        Gate::authorize('update', $post);

        // The current user can update the blog post...

        return redirect('/posts');
    }
}
```

<a id="controller-actions-that-dont-require-models" name="controller-actions-that-dont-require-models"></a>
#### 不需要模型的操作

如前所述，一些策略方法（如 `create`）不需要模型实例。在这些情况下，你应该向 `authorize` 方法传递一个类名。该类名将用于确定在授权该操作时使用哪个策略：

```php
use App\Models\Post;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;

/**
 * Create a new blog post.
 *
 * @throws \Illuminate\Auth\Access\AuthorizationException
 */
public function create(Request $request): RedirectResponse
{
    Gate::authorize('create', Post::class);

    // The current user can create blog posts...

    return redirect('/posts');
}
```

<a id="via-middleware" name="via-middleware"></a>
### 通过中间件

Laravel 包含一个中间件，可以在传入请求到达你的路由或控制器之前授权操作。默认情况下，可以使用 Laravel 自动注册的 `can` [中间件别名](/php/docs/13.x/middleware#middleware-aliases)将 `Illuminate\Auth\Middleware\Authorize` 中间件附加到路由上。让我们来看一个使用 `can` 中间件来授权用户更新文章的示例：

```php
use App\Models\Post;

Route::put('/post/{post}', function (Post $post) {
    // The current user may update the post...
})->middleware('can:update,post');
```

在此示例中，我们向 `can` 中间件传递了两个参数。第一个是我们希望授权的操作名称，第二个是我们希望传递给策略方法的路由参数。在这个例子中，由于我们使用了[隐式模型绑定](/php/docs/13.x/routing#implicit-binding)，因此会将一个 `App\Models\Post` 模型传递给策略方法。如果用户无权执行给定操作，中间件将返回状态码为 403 的 HTTP 响应。

为方便起见，你还可以使用 `can` 方法将 `can` 中间件附加到你的路由上：

```php
use App\Models\Post;

Route::put('/post/{post}', function (Post $post) {
    // The current user may update the post...
})->can('update', 'post');
```

如果你正在使用[控制器中间件属性](/php/docs/13.x/controllers#middleware-attributes)，可以通过 `Authorize` 属性来应用 `can` 中间件：

```php
use Illuminate\Routing\Attributes\Controllers\Authorize;

#[Authorize('update', 'post')]
public function update(Post $post)
{
    // The current user may update the post...
}
```

<a id="middleware-actions-that-dont-require-models" name="middleware-actions-that-dont-require-models"></a>
#### 不需要模型的操作

同样，一些策略方法（如 `create`）不需要模型实例。在这些情况下，你可以向中间件传递一个类名。该类名将用于确定在授权该操作时使用哪个策略：

```php
Route::post('/post', function () {
    // The current user may create posts...
})->middleware('can:create,App\Models\Post');
```

在字符串中间件定义中指定完整的类名可能会变得繁琐。因此，你可以选择使用 `can` 方法将 `can` 中间件附加到你的路由上：

```php
use App\Models\Post;

Route::post('/post', function () {
    // The current user may create posts...
})->can('create', Post::class);
```

<a id="via-blade-templates" name="via-blade-templates"></a>
### 通过 Blade 模板

编写 Blade 模板时，你可能希望仅在用户被授权执行特定操作时才显示页面的某一部分。例如，你可能希望仅在用户确实可以更新文章时才显示博客文章的更新表单。在这种情况下，你可以使用 `@can` 和 `@cannot` 指令：

```blade
@can('update', $post)
    <!-- The current user can update the post... -->
@elsecan('create', App\Models\Post::class)
    <!-- The current user can create new posts... -->
@else
    <!-- ... -->
@endcan

@cannot('update', $post)
    <!-- The current user cannot update the post... -->
@elsecannot('create', App\Models\Post::class)
    <!-- The current user cannot create new posts... -->
@endcannot
```

这些指令是编写 `@if` 和 `@unless` 语句的便捷方式。上面的 `@can` 和 `@cannot` 语句等价于以下语句：

```blade
@if (Auth::user()->can('update', $post))
    <!-- The current user can update the post... -->
@endif

@unless (Auth::user()->can('update', $post))
    <!-- The current user cannot update the post... -->
@endunless
```

你还可以判断用户是否有权执行给定操作数组中的任意操作。要实现这一点，请使用 `@canany` 指令：

```blade
@canany(['update', 'view', 'delete'], $post)
    <!-- The current user can update, view, or delete the post... -->
@elsecanany(['create'], \App\Models\Post::class)
    <!-- The current user can create a post... -->
@endcanany
```

<a id="blade-actions-that-dont-require-models" name="blade-actions-that-dont-require-models"></a>
#### 不需要模型的操作

与大多数其他授权方法一样，如果操作不需要模型实例，你可以向 `@can` 和 `@cannot` 指令传递一个类名：

```blade
@can('create', App\Models\Post::class)
    <!-- The current user can create posts... -->
@endcan

@cannot('create', App\Models\Post::class)
    <!-- The current user can't create posts... -->
@endcannot
```

<a id="supplying-additional-context" name="supplying-additional-context"></a>
### 提供额外上下文

使用策略授权操作时，你可以将一个数组作为第二个参数传递给各种授权函数和辅助方法。数组中的第一个元素将用于确定应调用哪个策略，而其余数组元素将作为参数传递给策略方法，并可在做出授权决策时用作额外的上下文信息。例如，考虑以下包含额外 `$category` 参数的 `PostPolicy` 方法定义：

```php
/**
 * Determine if the given post can be updated by the user.
 */
public function update(User $user, Post $post, int $category): bool
{
    return $user->id === $post->user_id &&
           $user->canUpdateCategory($category);
}
```

当尝试确定已认证用户是否可以更新给定文章时，我们可以像这样调用该策略方法：

```php
/**
 * Update the given blog post.
 *
 * @throws \Illuminate\Auth\Access\AuthorizationException
 */
public function update(Request $request, Post $post): RedirectResponse
{
    Gate::authorize('update', [$post, $request->category]);

    // The current user can update the blog post...

    return redirect('/posts');
}
```

<a id="authorization-and-inertia" name="authorization-and-inertia"></a>
## 授权与 Inertia

尽管授权必须始终在服务端处理，但向前端应用提供授权数据以便正确渲染应用 UI 通常也很方便。Laravel 并未规定向基于 Inertia 的前端暴露授权信息的强制约定。

不过，如果你使用的是 Laravel 基于 Inertia 的[入门套件](/php/docs/13.x/starter-kits)之一，你的应用中已经包含了一个 `HandleInertiaRequests` 中间件。在该中间件的 `share` 方法中，你可以返回将提供给应用中所有 Inertia 页面的共享数据。这些共享数据可以作为为用户定义授权信息的便捷位置：

```php
<?php

namespace App\Http\Middleware;

use App\Models\Post;
use Illuminate\Http\Request;
use Inertia\Middleware;

class HandleInertiaRequests extends Middleware
{
    // ...

    /**
     * Define the props that are shared by default.
     *
     * @return array<string, mixed>
     */
    public function share(Request $request)
    {
        return [
            ...parent::share($request),
            'auth' => [
                'user' => $request->user(),
                'permissions' => [
                    'post' => [
                        'create' => $request->user()->can('create', Post::class),
                    ],
                ],
            ],
        ];
    }
}
```
