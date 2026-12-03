# Laravel Pennant

- [简介](#introduction)
- [安装](#installation)
- [配置](#configuration)
- [定义功能](#defining-features)
    - [基于类的功能](#class-based-features)
- [检查功能](#checking-features)
    - [条件执行](#conditional-execution)
    - [`HasFeatures` Trait](#the-has-features-trait)
    - [Blade 指令](#blade-directive)
    - [中间件](#middleware)
    - [拦截功能检查](#intercepting-feature-checks)
    - [内存缓存](#in-memory-cache)
- [作用域](#scope)
    - [指定作用域](#specifying-the-scope)
    - [全局作用域](#global-scope)
    - [默认作用域](#default-scope)
    - [可空作用域](#nullable-scope)
    - [标识作用域](#identifying-scope)
    - [序列化作用域](#serializing-scope)
- [丰富的功能值](#rich-feature-values)
- [获取多个功能](#retrieving-multiple-features)
- [预加载](#eager-loading)
- [更新值](#updating-values)
    - [批量更新](#bulk-updates)
    - [清除功能](#purging-features)
- [测试](#testing)
- [添加自定义 Pennant 驱动](#adding-custom-pennant-drivers)
    - [实现驱动](#implementing-the-driver)
    - [注册驱动](#registering-the-driver)
    - [在外部定义功能](#defining-features-externally)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Pennant](https://github.com/laravel/pennant) 是一个简单且轻量级的功能开关（Feature Flags）扩展包，毫无冗余复杂之处。功能开关使你能够自信地渐进式发布新的应用功能、对新界面设计进行 A/B 测试、配合基于主干的开发策略，以及实现更多应用场景。

<a id="installation" name="installation"></a>
## 安装

首先，使用 Composer 包管理器将 Pennant 安装到你的项目中：

```shell
composer require laravel/pennant
```

接下来，你应该使用 `vendor:publish` Artisan 命令发布 Pennant 的配置文件和数据库迁移文件：

```shell
php artisan vendor:publish --provider="Laravel\Pennant\PennantServiceProvider"
```

最后，你应该运行应用的数据库迁移。这将创建一个 Pennant 用于支持其 `database` 驱动的 `features` 表：

```shell
php artisan migrate
```

<a id="configuration" name="configuration"></a>
## 配置

发布 Pennant 的资源后，其配置文件将位于 `config/pennant.php`。该配置文件允许你指定 Pennant 用于存储已解析功能开关值的默认存储机制。

Pennant 支持通过 `array` 驱动将已解析的功能开关值存储在内存数组中。或者，Pennant 也可以通过 `database` 驱动将已解析的功能开关值持久化存储在关系型数据库中，这也是 Pennant 默认使用的存储机制。

<a id="defining-features" name="defining-features"></a>
## 定义功能

要定义一个功能，你可以使用 `Feature` 门面提供的 `define` 方法。你需要为该功能提供一个名称，以及一个用于解析该功能初始值的闭包。

通常，功能是在服务提供者中使用 `Feature` 门面来定义的。该闭包将接收功能检查的“作用域（scope）”。最常见的情况是，作用域为当前已认证的用户。在此示例中，我们将定义一个用于向应用用户渐进式推出新 API 的功能：

```php
<?php

namespace App\Providers;

use App\Models\User;
use Illuminate\Support\Lottery;
use Illuminate\Support\ServiceProvider;
use Laravel\Pennant\Feature;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Feature::define('new-api', fn (User $user) => match (true) {
            $user->isInternalTeamMember() => true,
            $user->isHighTrafficCustomer() => false,
            default => Lottery::odds(1 / 100),
        });
    }
}
```

如你所见，我们为该功能制定了以下规则：

- 所有内部团队成员都应使用新 API。
- 任何高流量客户都不应使用新 API。
- 除此之外，该功能应以 1/100 的激活概率随机分配给用户。

当首次为给定用户检查 `new-api` 功能时，闭包的结果将由存储驱动保存。下次针对同一用户检查该功能时，将直接从存储中获取该值，而不会再次调用闭包。

为了方便起见，如果功能定义仅返回一个抽奖（lottery），你可以完全省略闭包：

    Feature::define('site-redesign', Lottery::odds(1, 1000));

<a id="class-based-features" name="class-based-features"></a>
### 基于类的功能

Pennant 还允许你定义基于类的功能。与基于闭包的功能定义不同，基于类的功能无需在服务提供者中注册。要创建基于类的功能，你可以调用 `pennant:feature` Artisan 命令。默认情况下，功能类将被放置在应用的 `app/Features` 目录中：

```shell
php artisan pennant:feature NewApi
```

编写功能类时，你只需定义一个 `resolve` 方法，该方法将被调用以解析给定作用域的功能初始值。同样，该作用域通常是当前已认证的用户：

```php
<?php

namespace App\Features;

use App\Models\User;
use Illuminate\Support\Lottery;

class NewApi
{
    /**
     * Resolve the feature's initial value.
     */
    public function resolve(User $user): mixed
    {
        return match (true) {
            $user->isInternalTeamMember() => true,
            $user->isHighTrafficCustomer() => false,
            default => Lottery::odds(1 / 100),
        };
    }
}
```

如果你想手动解析基于类的功能实例，可以在 `Feature` 门面上调用 `instance` 方法：

```php
use App\Features\NewApi;
use Laravel\Pennant\Feature;

$instance = Feature::instance(NewApi::class);
```

> [!NOTE]
> 功能类是通过[服务容器](/php/docs/13.x/container)解析的，因此你可以根据需要在功能类的构造函数中注入依赖项。

#### 自定义存储的功能名称

默认情况下，Pennant 将存储功能类的完全限定类名。如果你想将存储的功能名称与应用的内部结构解耦，可以在功能类上添加 `Name` 特性（Attribute）。该特性的值将代替类名进行存储：

```php
<?php

namespace App\Features;

use Laravel\Pennant\Attributes\Name;

#[Name('new-api')]
class NewApi
{
    // ...
}
```

<a id="checking-features" name="checking-features"></a>
## 检查功能

要确定某个功能是否处于激活状态，你可以使用 `Feature` 门面上的 `active` 方法。默认情况下，功能是针对当前已认证的用户进行检查的：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Laravel\Pennant\Feature;

class PodcastController
{
    /**
     * Display a listing of the resource.
     */
    public function index(Request $request): Response
    {
        return Feature::active('new-api')
            ? $this->resolveNewApiResponse($request)
            : $this->resolveLegacyApiResponse($request);
    }

    // ...
}
```

尽管默认情况下是针对当前已认证的用户检查功能，但你也可以轻松地针对其他用户或[作用域](#scope)检查功能。为此，请使用 `Feature` 门面提供的 `for` 方法：

```php
return Feature::for($user)->active('new-api')
    ? $this->resolveNewApiResponse($request)
    : $this->resolveLegacyApiResponse($request);
```

Pennant 还提供了一些其他便捷方法，在判断功能是否处于激活状态时可能会很有用：

```php
// Determine if all of the given features are active...
Feature::allAreActive(['new-api', 'site-redesign']);

// Determine if any of the given features are active...
Feature::someAreActive(['new-api', 'site-redesign']);

// Determine if a feature is inactive...
Feature::inactive('new-api');

// Determine if all of the given features are inactive...
Feature::allAreInactive(['new-api', 'site-redesign']);

// Determine if any of the given features are inactive...
Feature::someAreInactive(['new-api', 'site-redesign']);
```

> [!NOTE]
> 在 HTTP 上下文之外使用 Pennant 时（例如在 Artisan 命令或队列任务中），通常应[显式指定功能的作用域](#specifying-the-scope)。或者，你也可以定义一个同时兼顾已认证 HTTP 上下文和未认证上下文的[默认作用域](#default-scope)。

<a id="checking-class-based-features" name="checking-class-based-features"></a>
#### 检查基于类的功能

对于基于类的功能，在检查功能时应提供类名：

```php
<?php

namespace App\Http\Controllers;

use App\Features\NewApi;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Laravel\Pennant\Feature;

class PodcastController
{
    /**
     * Display a listing of the resource.
     */
    public function index(Request $request): Response
    {
        return Feature::active(NewApi::class)
            ? $this->resolveNewApiResponse($request)
            : $this->resolveLegacyApiResponse($request);
    }

    // ...
}
```

<a id="conditional-execution" name="conditional-execution"></a>
### 条件执行

如果某个功能处于激活状态，可以使用 `when` 方法流畅地执行给定的闭包。此外，还可以提供第二个闭包，当该功能处于未激活状态时将会执行它：

```php
<?php

namespace App\Http\Controllers;

use App\Features\NewApi;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Laravel\Pennant\Feature;

class PodcastController
{
    /**
     * Display a listing of the resource.
     */
    public function index(Request $request): Response
    {
        return Feature::when(NewApi::class,
            fn () => $this->resolveNewApiResponse($request),
            fn () => $this->resolveLegacyApiResponse($request),
        );
    }

    // ...
}
```

`unless` 方法的作用与 `when` 方法相反，如果功能处于未激活状态，则会执行第一个闭包：

```php
return Feature::unless(NewApi::class,
    fn () => $this->resolveLegacyApiResponse($request),
    fn () => $this->resolveNewApiResponse($request),
);
```

<a id="the-has-features-trait" name="the-has-features-trait"></a>
### `HasFeatures` Trait

你可以将 Pennant 的 `HasFeatures` Trait 添加到应用的 `User` 模型（或任何其他具有功能的模型）中，从而提供一种直接从模型检查功能的流畅、便捷方式：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Laravel\Pennant\Concerns\HasFeatures;

class User extends Authenticatable
{
    use HasFeatures;

    // ...
}
```

将该 Trait 添加到模型后，你就可以通过调用 `features` 方法轻松地检查功能：

```php
if ($user->features()->active('new-api')) {
    // ...
}
```

当然，`features` 方法还提供了许多其他与功能交互的便捷方法：

```php
// Values...
$value = $user->features()->value('purchase-button');
$values = $user->features()->values(['new-api', 'purchase-button']);

// State...
$user->features()->active('new-api');
$user->features()->allAreActive(['new-api', 'server-api']);
$user->features()->someAreActive(['new-api', 'server-api']);

$user->features()->inactive('new-api');
$user->features()->allAreInactive(['new-api', 'server-api']);
$user->features()->someAreInactive(['new-api', 'server-api']);

// Conditional execution...
$user->features()->when('new-api',
    fn () => /* ... */,
    fn () => /* ... */,
);

$user->features()->unless('new-api',
    fn () => /* ... */,
    fn () => /* ... */,
);
```

<a id="blade-directive" name="blade-directive"></a>
### Blade 指令

为了在 Blade 中提供无缝的功能检查体验，Pennant 提供了 `@feature` 和 `@featureany` 指令：

```blade
@feature('site-redesign')
    <!-- 'site-redesign' is active -->
@else
    <!-- 'site-redesign' is inactive -->
@endfeature

@featureany(['site-redesign', 'beta'])
    <!-- 'site-redesign' or `beta` is active -->
@endfeatureany
```

<a id="middleware" name="middleware"></a>
### 中间件

Pennant 还包含一个[中间件](/php/docs/13.x/middleware)，可用于在路由被调用之前验证当前已认证的用户是否有权访问某个功能。你可以将该中间件分配给路由，并指定访问该路由所需的功能。如果任何指定的功能对于当前已认证的用户未激活，路由将返回 `400 Bad Request` HTTP 响应。可以将多个功能传递给静态 `using` 方法。

```php
use Illuminate\Support\Facades\Route;
use Laravel\Pennant\Middleware\EnsureFeaturesAreActive;

Route::get('/api/servers', function () {
    // ...
})->middleware(EnsureFeaturesAreActive::using('new-api', 'servers-api'));
```

<a id="customizing-the-response" name="customizing-the-response"></a>
#### 自定义响应

如果你想自定义当列出的某个功能未激活时中间件返回的响应，可以使用 `EnsureFeaturesAreActive` 中间件提供的 `whenInactive` 方法。通常，应在应用某个服务提供者的 `boot` 方法中调用此方法：

```php
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Laravel\Pennant\Middleware\EnsureFeaturesAreActive;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    EnsureFeaturesAreActive::whenInactive(
        function (Request $request, array $features) {
            return new Response(status: 403);
        }
    );

    // ...
}
```

<a id="intercepting-feature-checks" name="intercepting-feature-checks"></a>
### 拦截功能检查

有时，在获取给定功能的存储值之前执行一些内存检查会非常有用。假设你正在功能开关之后开发一个新 API，并希望能够在不丢失存储中任何已解析功能值的情况下禁用该新 API。如果你在新 API 中发现了一个 Bug，你可以轻松地对除内部团队成员以外的所有人禁用它，修复该 Bug，然后为之前拥有访问权限的用户重新启用该新 API。

你可以通过[基于类的功能](#class-based-features)中的 `before` 方法来实现这一点。当存在 `before` 方法时，它总会在从存储中获取值之前在内存中运行。如果该方法返回非 `null` 值，则将在当前请求期间使用该值代替功能的存储值：

```php
<?php

namespace App\Features;

use App\Models\User;
use Illuminate\Support\Facades\Config;
use Illuminate\Support\Lottery;

class NewApi
{
    /**
     * Run an always-in-memory check before the stored value is retrieved.
     */
    public function before(User $user): mixed
    {
        if (Config::get('features.new-api.disabled')) {
            return $user->isInternalTeamMember();
        }
    }

    /**
     * Resolve the feature's initial value.
     */
    public function resolve(User $user): mixed
    {
        return match (true) {
            $user->isInternalTeamMember() => true,
            $user->isHighTrafficCustomer() => false,
            default => Lottery::odds(1 / 100),
        };
    }
}
```

你还可以利用此特性来安排先前位于功能开关之后的某个功能的全局发布：

```php
<?php

namespace App\Features;

use Illuminate\Support\Carbon;
use Illuminate\Support\Facades\Config;

class NewApi
{
    /**
     * Run an always-in-memory check before the stored value is retrieved.
     */
    public function before(User $user): mixed
    {
        if (Config::get('features.new-api.disabled')) {
            return $user->isInternalTeamMember();
        }

        if (Carbon::parse(Config::get('features.new-api.rollout-date'))->isPast()) {
            return true;
        }
    }

    // ...
}
```

<a id="in-memory-cache" name="in-memory-cache"></a>
### 内存缓存

在检查功能时，Pennant 会为结果创建一个内存缓存。如果你使用的是 `database` 驱动，这意味着在单个请求中重复检查同一个功能开关不会触发额外的数据库查询。这也确保了功能在当前请求期间具有一致的结果。

如果你需要手动刷新内存缓存，可以使用 `Feature` 门面提供的 `flushCache` 方法：

```php
Feature::flushCache();
```

<a id="scope" name="scope"></a>
## 作用域

<a id="specifying-the-scope" name="specifying-the-scope"></a>
### 指定作用域

如前所述，功能通常是针对当前已认证的用户进行检查的。然而，这并不总能满足你的需求。因此，你可以通过 `Feature` 门面的 `for` 方法指定要针对哪个作用域检查给定功能：

```php
return Feature::for($user)->active('new-api')
    ? $this->resolveNewApiResponse($request)
    : $this->resolveLegacyApiResponse($request);
```

当然，功能作用域不仅限于“用户”。假设你构建了一个新的计费体验，并且正在向整个团队而不是单个用户推出它。也许你希望注册时间较早的团队比新团队的发布节奏更慢。你的功能解析闭包可能如下所示：

```php
use App\Models\Team;
use Illuminate\Support\Carbon;
use Illuminate\Support\Lottery;
use Laravel\Pennant\Feature;

Feature::define('billing-v2', function (Team $team) {
    if ($team->created_at->isAfter(new Carbon('1st Jan, 2023'))) {
        return true;
    }

    if ($team->created_at->isAfter(new Carbon('1st Jan, 2019'))) {
        return Lottery::odds(1 / 100);
    }

    return Lottery::odds(1 / 1000);
});
```

你会注意到，我们定义的闭包期望接收的不是 `User`，而是一个 `Team` 模型。要确定此功能对用户的团队是否处于激活状态，你应该将该团队传递给 `Feature` 门面提供的 `for` 方法：

```php
if (Feature::for($user->team)->active('billing-v2')) {
    return redirect('/billing/v2');
}

// ...
```

<a id="global-scope" name="global-scope"></a>
### 全局作用域

要忽略已配置的默认作用域解析器并使用全局作用域检查或操作功能，请使用 `globally` 方法。这对于应用级别的功能开关非常有用，例如临时启用维护行为或向所有用户推出某项功能：

```php
Feature::globally()->active('new-api');

Feature::globally()->activate('new-api');
```

<a id="default-scope" name="default-scope"></a>
### 默认作用域

你还可以自定义 Pennant 用于检查功能的默认作用域。例如，也许你的所有功能都是针对当前已认证用户的团队而不是用户本身进行检查的。与其在每次检查功能时都调用 `Feature::for($user->team)`，你可以直接将团队指定为默认作用域。通常，这应该在应用的某个服务提供者中完成：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Auth;
use Illuminate\Support\ServiceProvider;
use Laravel\Pennant\Feature;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Feature::resolveScopeUsing(fn ($driver) => Auth::user()?->team);

        // ...
    }
}
```

如果没有通过 `for` 方法显式提供作用域，功能检查现在将使用当前已认证用户的团队作为默认作用域：

```php
Feature::active('billing-v2');

// Is now equivalent to...

Feature::for($user->team)->active('billing-v2');
```

<a id="nullable-scope" name="nullable-scope"></a>
### 可空作用域

如果在检查功能时提供的作用域为 `null`，并且该功能的定义未通过可空类型或在联合类型中包含 `null` 来支持 `null`，则 Pennant 将自动返回 `false` 作为功能的结果值。

因此，如果你传递给功能的作用域可能为 `null`，并且你希望调用该功能的值解析器，则应在功能定义中考虑到这一点。当你在 Artisan 命令、队列任务或未认证的路由中检查功能时，可能会出现 `null` 作用域。由于在这些上下文中通常没有已认证的用户，默认作用域将为 `null`。

如果你并非总是[显式指定功能作用域](#specifying-the-scope)，则应确保作用域的类型是“可空的”，并在功能定义逻辑中处理 `null` 作用域值：

```php
use App\Models\User;
use Illuminate\Support\Lottery;
use Laravel\Pennant\Feature;

Feature::define('new-api', fn (User $user) => match (true) {// [tl! remove]
Feature::define('new-api', fn (User|null $user) => match (true) {// [tl! add]
    $user === null => true,// [tl! add]
    $user->isInternalTeamMember() => true,
    $user->isHighTrafficCustomer() => false,
    default => Lottery::odds(1 / 100),
});
```

<a id="identifying-scope" name="identifying-scope"></a>
### 标识作用域

Pennant 内置的 `array` 和 `database` 存储驱动知道如何正确存储所有 PHP 数据类型以及 Eloquent 模型的作用域标识符。但是，如果你的应用使用了第三方 Pennant 驱动，该驱动可能不知道如何正确存储 Eloquent 模型或应用中其他自定义类型的标识符。

鉴于此，Pennant 允许你通过在用作 Pennant 作用域的应用对象上实现 `FeatureScopeable` 契约，来格式化用于存储的作用域值。

例如，假设你在同一个应用中使用了两种不同的功能驱动：内置的 `database` 驱动和第三方的“Flag Rocket”驱动。“Flag Rocket”驱动不知道如何正确存储 Eloquent 模型，相反，它需要一个 `FlagRocketUser` 实例。通过实现 `FeatureScopeable` 契约中定义的 `toFeatureIdentifier` 方法，我们可以为应用使用的每个驱动自定义可存储的作用域值：

```php
<?php

namespace App\Models;

use FlagRocket\FlagRocketUser;
use Illuminate\Database\Eloquent\Model;
use Laravel\Pennant\Contracts\FeatureScopeable;

class User extends Model implements FeatureScopeable
{
    /**
     * Cast the object to a feature scope identifier for the given driver.
     */
    public function toFeatureIdentifier(string $driver): mixed
    {
        return match($driver) {
            'database' => $this,
            'flag-rocket' => FlagRocketUser::fromId($this->flag_rocket_id),
        };
    }
}
```

<a id="serializing-scope" name="serializing-scope"></a>
### 序列化作用域

默认情况下，在存储与 Eloquent 模型关联的功能时，Pennant 将使用完全限定类名。如果你已经在使用 [Eloquent 多态映射](/php/docs/13.x/eloquent-relationships#custom-polymorphic-types)，可以选择让 Pennant 也使用该多态映射，从而将存储的功能与你的应用结构解耦。

为此，在服务提供者中定义 Eloquent 多态映射后，你可以调用 `Feature` 门面的 `useMorphMap` 方法：

```php
use Illuminate\Database\Eloquent\Relations\Relation;
use Laravel\Pennant\Feature;

Relation::enforceMorphMap([
    'post' => 'App\Models\Post',
    'video' => 'App\Models\Video',
]);

Feature::useMorphMap();
```
<a id="rich-feature-values" name="rich-feature-values"></a>
## 丰富的功能值

到目前为止，我们主要展示的功能都处于二元状态，即它们要么是“启用（active）”要么是“禁用（inactive）”，但 Pennant 也允许你存储更丰富的值。

例如，假设你正在为应用的“立即购买（Buy now）”按钮测试三种新颜色。你可以不在功能定义中返回 `true` 或 `false`，而是返回一个字符串：

```php
use Illuminate\Support\Arr;
use Laravel\Pennant\Feature;

Feature::define('purchase-button', fn (User $user) => Arr::random([
    'blue-sapphire',
    'seafoam-green',
    'tart-orange',
]));
```

你可以使用 `value` 方法获取 `purchase-button` 功能的值：

```php
$color = Feature::value('purchase-button');
```

Pennant 内置的 Blade 指令还可以让你根据功能当前的值轻松地进行条件渲染：

```blade
@feature('purchase-button', 'blue-sapphire')
    <!-- 'blue-sapphire' is active -->
@elsefeature('purchase-button', 'seafoam-green')
    <!-- 'seafoam-green' is active -->
@elsefeature('purchase-button', 'tart-orange')
    <!-- 'tart-orange' is active -->
@endfeature
```

> [!NOTE]
> 使用丰富值时，请务必注意：只要一个功能的值不是 `false`，它就会被视为“启用”状态。

在调用[条件方法 `when`](#conditional-execution) 时，功能的丰富值将作为参数传递给第一个闭包：

```php
Feature::when('purchase-button',
    fn ($color) => /* ... */,
    fn () => /* ... */,
);
```

同样，在调用条件方法 `unless` 时，功能的丰富值将作为参数传递给可选的第二个闭包：

```php
Feature::unless('purchase-button',
    fn () => /* ... */,
    fn ($color) => /* ... */,
);
```

<a id="retrieving-multiple-features" name="retrieving-multiple-features"></a>
## 获取多个功能

`values` 方法允许你为给定作用域获取多个功能的值：

```php
Feature::values(['billing-v2', 'purchase-button']);

// [
//     'billing-v2' => false,
//     'purchase-button' => 'blue-sapphire',
// ]
```

或者，你可以使用 `all` 方法为给定作用域获取所有已定义功能的值：

```php
Feature::all();

// [
//     'billing-v2' => false,
//     'purchase-button' => 'blue-sapphire',
//     'site-redesign' => true,
// ]
```

不过，基于类的功能是动态注册的，在被显式检查之前，Pennant 并不知晓它们的存在。这意味着，如果你的应用中基于类的功能在当前请求期间尚未被检查过，它们可能不会出现在 `all` 方法返回的结果中。

如果你希望确保在使用 `all` 方法时始终包含功能类，可以使用 Pennant 的功能发现（feature discovery）能力。要开始使用，请在应用的某个服务提供者中调用 `discover` 方法：

```php
<?php

namespace App\Providers;

use Illuminate\Support\ServiceProvider;
use Laravel\Pennant\Feature;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Feature::discover();

        // ...
    }
}
```

`discover` 方法将注册应用 `app/Features` 目录中的所有功能类。现在，无论这些类在当前请求期间是否被检查过，`all` 方法都会在结果中包含它们：

```php
Feature::all();

// [
//     'App\Features\NewApi' => true,
//     'billing-v2' => false,
//     'purchase-button' => 'blue-sapphire',
//     'site-redesign' => true,
// ]
```

<a id="eager-loading" name="eager-loading"></a>
## 预加载

尽管 Pennant 会为单个请求中的所有已解析功能保留内存缓存，但仍然可能会遇到性能问题。为了缓解这一问题，Pennant 提供了预加载（eager load）功能值的能力。

举例来说，假设我们在一个循环中检查某个功能是否启用：

```php
use Laravel\Pennant\Feature;

foreach ($users as $user) {
    if (Feature::for($user)->active('notifications-beta')) {
        $user->notify(new RegistrationSuccess);
    }
}
```

假设我们使用的是数据库驱动，这段代码将为循环中的每个用户执行一次数据库查询——可能会执行数百次查询。不过，通过使用 Pennant 的 `load` 方法，我们可以为一组用户或作用域预加载功能值，从而消除这一潜在的性能瓶颈：

```php
Feature::for($users)->load(['notifications-beta']);

foreach ($users as $user) {
    if (Feature::for($user)->active('notifications-beta')) {
        $user->notify(new RegistrationSuccess);
    }
}
```

如果只希望加载尚未加载的功能值，可以使用 `loadMissing` 方法：

```php
Feature::for($users)->loadMissing([
    'new-api',
    'purchase-button',
    'notifications-beta',
]);
```

你可以使用 `loadAll` 方法加载所有已定义的功能：

```php
Feature::for($users)->loadAll();
```

<a id="updating-values" name="updating-values"></a>
## 更新值

当某个功能的值首次被解析时，底层驱动会将结果存储在存储介质中。这对于确保用户在多次请求之间获得一致的体验通常是必要的。不过，有时你可能需要手动更新功能的存储值。

为此，你可以使用 `activate` 和 `deactivate` 方法来“开启”或“关闭”某个功能：

```php
use Laravel\Pennant\Feature;

// Activate the feature for the default scope...
Feature::activate('new-api');

// Deactivate the feature for the given scope...
Feature::for($user->team)->deactivate('billing-v2');
```

也可以通过向 `activate` 方法传递第二个参数，手动为功能设置一个丰富值：

```php
Feature::activate('purchase-button', 'seafoam-green');
```

要指示 Pennant 清除某个功能的存储值，可以使用 `forget` 方法。当再次检查该功能时，Pennant 将从其功能定义中重新解析该功能的值：

```php
Feature::forget('purchase-button');
```

<a id="bulk-updates" name="bulk-updates"></a>
### 批量更新

要批量更新已存储的功能值，可以使用 `activateForEveryone` 和 `deactivateForEveryone` 方法。

例如，假设你现在对 `new-api` 功能的稳定性充满信心，并且已经为结账流程确定了最佳的 `'purchase-button'` 颜色——你可以相应地为所有用户更新存储值：

```php
use Laravel\Pennant\Feature;

Feature::activateForEveryone('new-api');

Feature::activateForEveryone('purchase-button', 'seafoam-green');
```

或者，你也可以为所有用户禁用该功能：

```php
Feature::deactivateForEveryone('new-api');
```

> [!NOTE]
> 这只会更新 Pennant 存储驱动已保存的已解析功能值。你还需要同步更新应用中的功能定义。

<a id="purging-features" name="purging-features"></a>
### 清除功能

有时，从存储中彻底清除整个功能会很有用。如果你已经从应用中移除了该功能，或者对功能定义进行了调整并希望向所有用户推送更新，通常就需要这样做。

你可以使用 `purge` 方法移除某个功能的所有已存储值：

```php
// Purging a single feature...
Feature::purge('new-api');

// Purging multiple features...
Feature::purge(['new-api', 'purchase-button']);
```

如果你想从存储中清除 _所有_ 功能，可以不带任何参数调用 `purge` 方法：

```php
Feature::purge();
```

由于将清除功能作为应用部署流程的一部分非常有用，Pennant 提供了一个 `pennant:purge` Artisan 命令，用于从存储中清除指定的功能：

```shell
php artisan pennant:purge new-api

php artisan pennant:purge new-api purchase-button
```

你也可以清除 _除了_ 给定功能列表之外的所有功能。例如，假设你想清除所有功能，但保留存储中 "new-api" 和 "purchase-button" 功能的值。为此，你可以将这些功能名称传递给 `--except` 选项：

```shell
php artisan pennant:purge --except=new-api --except=purchase-button
```

为了方便起见，`pennant:purge` 命令还支持 `--except-registered` 标志。该标志表示应清除除已在服务提供者中显式注册的功能之外的所有功能：

```shell
php artisan pennant:purge --except-registered
```

<a id="testing" name="testing"></a>
## 测试

在测试与功能开关交互的代码时，在测试中控制功能开关返回值最简单的方法就是直接重新定义该功能。例如，假设你在应用的某个服务提供者中定义了如下功能：

```php
use Illuminate\Support\Arr;
use Laravel\Pennant\Feature;

Feature::define('purchase-button', fn () => Arr::random([
    'blue-sapphire',
    'seafoam-green',
    'tart-orange',
]));
```

要在测试中修改该功能的返回值，你可以在测试开始时重新定义该功能。即使服务提供者中仍然存在 `Arr::random()` 实现，以下测试也始终会通过：

```php tab=Pest
use Laravel\Pennant\Feature;

test('it can control feature values', function () {
    Feature::define('purchase-button', 'seafoam-green');

    expect(Feature::value('purchase-button'))->toBe('seafoam-green');
});
```

```php tab=PHPUnit
use Laravel\Pennant\Feature;

public function test_it_can_control_feature_values()
{
    Feature::define('purchase-button', 'seafoam-green');

    $this->assertSame('seafoam-green', Feature::value('purchase-button'));
}
```

同样的方法也适用于基于类的功能：

```php tab=Pest
use Laravel\Pennant\Feature;

test('it can control feature values', function () {
    Feature::define(NewApi::class, true);

    expect(Feature::value(NewApi::class))->toBeTrue();
});
```

```php tab=PHPUnit
use App\Features\NewApi;
use Laravel\Pennant\Feature;

public function test_it_can_control_feature_values()
{
    Feature::define(NewApi::class, true);

    $this->assertTrue(Feature::value(NewApi::class));
}
```

如果你的功能返回的是 `Lottery` 实例，还有一些非常实用的[测试辅助函数可用](/php/docs/13.x/helpers#testing-lotteries)。

<a id="store-configuration" name="store-configuration"></a>
#### 存储配置

你可以通过在应用的 `phpunit.xml` 文件中定义 `PENNANT_STORE` 环境变量，来配置 Pennant 在测试期间使用的存储：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<phpunit colors="true">
    <!-- ... -->
    <php>
        <env name="PENNANT_STORE" value="array"/>
        <!-- ... -->
    </php>
</phpunit>
```

<a id="adding-custom-pennant-drivers" name="adding-custom-pennant-drivers"></a>
## 添加自定义 Pennant 驱动

<a id="implementing-the-driver" name="implementing-the-driver"></a>
#### 实现驱动

如果 Pennant 现有的存储驱动都不符合你的应用需求，你可以编写自己的存储驱动。你的自定义驱动应实现 `Laravel\Pennant\Contracts\Driver` 接口：

```php
<?php

namespace App\Extensions;

use Laravel\Pennant\Contracts\Driver;

class RedisFeatureDriver implements Driver
{
    public function define(string $feature, callable $resolver): void {}
    public function defined(): array {}
    public function getAll(array $features): array {}
    public function get(string $feature, mixed $scope): mixed {}
    public function set(string $feature, mixed $scope, mixed $value): void {}
    public function setForAllScopes(string $feature, mixed $value): void {}
    public function delete(string $feature, mixed $scope): void {}
    public function purge(array|null $features): void {}
}
```

现在，我们只需要使用 Redis 连接来实现这些方法中的每一个即可。有关如何实现这些方法的示例，请查看 [Pennant 源码](https://github.com/laravel/pennant/blob/1.x/src/Drivers/DatabaseDriver.php)中的 `Laravel\Pennant\Drivers\DatabaseDriver`。

> [!NOTE]
> Laravel 并没有自带用于存放扩展的目录。你可以随意将它们放置在任何你喜欢的位置。在本例中，我们创建了一个 `Extensions` 目录来存放 `RedisFeatureDriver`。

<a id="registering-the-driver" name="registering-the-driver"></a>
#### 注册驱动

实现驱动后，你就可以将其注册到 Laravel 中了。要向 Pennant 添加其他驱动，可以使用 `Feature` 门面提供的 `extend` 方法。你应该在应用的某个[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用 `extend` 方法：

```php
<?php

namespace App\Providers;

use App\Extensions\RedisFeatureDriver;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\ServiceProvider;
use Laravel\Pennant\Feature;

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
        Feature::extend('redis', function (Application $app) {
            return new RedisFeatureDriver($app->make('redis'), $app->make('events'), []);
        });
    }
}
```

驱动注册完成后，你就可以在应用的 `config/pennant.php` 配置文件中使用 `redis` 驱动了：

```php
'stores' => [

    'redis' => [
        'driver' => 'redis',
        'connection' => null,
    ],

    // ...

],
```

<a id="defining-features-externally" name="defining-features-externally"></a>
### 在外部定义功能

如果你的驱动是对第三方功能开关平台的封装，你很可能会在平台上定义功能，而不是使用 Pennant 的 `Feature::define` 方法。在这种情况下，你的自定义驱动还应该实现 `Laravel\Pennant\Contracts\DefinesFeaturesExternally` 接口：

```php
<?php

namespace App\Extensions;

use Laravel\Pennant\Contracts\Driver;
use Laravel\Pennant\Contracts\DefinesFeaturesExternally;

class FeatureFlagServiceDriver implements Driver, DefinesFeaturesExternally
{
    /**
     * Get the features defined for the given scope.
     */
    public function definedFeaturesForScope(mixed $scope): array {}

    /* ... */
}
```

`definedFeaturesForScope` 方法应返回为所提供作用域定义的功能名称列表。

<a id="events" name="events"></a>
## 事件

Pennant 会派发多种事件，这些事件在追踪整个应用中的功能开关状态时非常有用。

### `Laravel\Pennant\Events\FeatureRetrieved`

每当[检查功能](#checking-features)时都会派发此事件。该事件可用于为整个应用中功能开关的使用情况创建和追踪指标。

### `Laravel\Pennant\Events\FeatureResolved`

当首次为特定作用域解析某个功能的值时，会派发此事件。

### `Laravel\Pennant\Events\UnknownFeatureResolved`

当首次为特定作用域解析一个未知功能时，会派发此事件。如果你本打算移除某个功能开关，但不小心在应用中遗留了对它的引用，监听此事件将会非常有用：

```php
<?php

namespace App\Providers;

use Illuminate\Support\ServiceProvider;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\Log;
use Laravel\Pennant\Events\UnknownFeatureResolved;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Event::listen(function (UnknownFeatureResolved $event) {
            Log::error("Resolving unknown feature [{$event->feature}].");
        });
    }
}
```

### `Laravel\Pennant\Events\DynamicallyRegisteringFeatureClass`

当在请求期间首次动态检查[基于类的功能](#class-based-features)时，会派发此事件。

### `Laravel\Pennant\Events\UnexpectedNullScopeEncountered`

当将 `null` 作用域传递给[不支持 null](#nullable-scope) 的功能定义时，会派发此事件。

这种情况会被优雅地处理，并且该功能将返回 `false`。不过，如果你想选择退出此功能的默认优雅处理行为，可以在应用 `AppServiceProvider` 的 `boot` 方法中为该事件注册一个监听器：

```php
use Illuminate\Support\Facades\Log;
use Laravel\Pennant\Events\UnexpectedNullScopeEncountered;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(UnexpectedNullScopeEncountered::class, fn () => abort(500));
}
```

### `Laravel\Pennant\Events\FeatureUpdated`

当为某个作用域更新功能时（通常通过调用 `activate` 或 `deactivate`）会派发此事件。

### `Laravel\Pennant\Events\FeatureUpdatedForAllScopes`

当为所有作用域更新功能时（通常通过调用 `activateForEveryone` 或 `deactivateForEveryone`）会派发此事件。

### `Laravel\Pennant\Events\FeatureDeleted`

当为某个作用域删除功能时（通常通过调用 `forget`）会派发此事件。

### `Laravel\Pennant\Events\FeaturesPurged`

当清除特定功能时会派发此事件。

### `Laravel\Pennant\Events\AllFeaturesPurged`

当清除所有功能时会派发此事件。
