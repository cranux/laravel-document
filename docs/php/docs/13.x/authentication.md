# 用户认证

- [简介](#introduction)
    - [入门套件](#starter-kits)
    - [数据库注意事项](#introduction-database-considerations)
    - [生态概览](#ecosystem-overview)
- [认证快速入门](#authentication-quickstart)
    - [安装入门套件](#install-a-starter-kit)
    - [获取已认证用户](#retrieving-the-authenticated-user)
    - [保护路由](#protecting-routes)
    - [登录限流](#login-throttling)
- [手动认证用户](#authenticating-users)
    - [记住用户](#remembering-users)
    - [其他认证方法](#other-authentication-methods)
- [HTTP 基本认证](#http-basic-authentication)
    - [无状态 HTTP 基本认证](#stateless-http-basic-authentication)
- [退出登录](#logging-out)
    - [使其他设备上的 Session 失效](#invalidating-sessions-on-other-devices)
- [密码确认](#password-confirmation)
    - [配置](#password-confirmation-configuration)
    - [路由](#password-confirmation-routing)
    - [保护路由](#password-confirmation-protecting-routes)
- [添加自定义看守器](#adding-custom-guards)
    - [闭包请求看守器](#closure-request-guards)
- [添加自定义用户提供者](#adding-custom-user-providers)
    - [用户提供者契约](#the-user-provider-contract)
    - [可认证契约](#the-authenticatable-contract)
- [密码自动重哈希](#automatic-password-rehashing)
- [社交账号认证](/php/docs/13.x/socialite)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

许多 Web 应用都会为用户提供向应用进行身份认证并“登录”的方式。在 Web 应用中实现这一功能往往既复杂又存在潜在风险。正因如此，Laravel 致力于为你提供所需工具，让你能够快速、安全且轻松地实现用户认证。

从核心来看，Laravel 的认证系统由“看守器（guards）”和“提供者（providers）”组成。看守器定义了如何在每次请求中对用户进行认证。例如，Laravel 内置了一个 `session` 看守器，它使用 Session 存储和 Cookie 来维护状态。

提供者定义了如何从持久化存储中检索用户。Laravel 内置支持通过 [Eloquent](/php/docs/13.x/eloquent) 和数据库查询构造器来检索用户。不过，你也可以根据应用的需要自由定义其他提供者。

应用的认证配置文件位于 `config/auth.php`。该文件包含多个注释详尽的选项，用于调整 Laravel 认证服务的行为。

> [!NOTE]
> 请不要将看守器和提供者与“角色”和“权限”混淆。如需了解如何通过权限对用户操作进行授权，请参阅[用户授权](/php/docs/13.x/authorization)文档。

<a id="starter-kits" name="starter-kits"></a>
### 入门套件

想要快速上手？你可以在全新的 Laravel 应用中安装一个 [Laravel 应用入门套件](/php/docs/13.x/starter-kits)。执行数据库迁移后，在浏览器中访问 `/register` 或分配给你应用的任何其他 URL。入门套件会为你搭建好整套认证系统的基础脚手架！

**即使你最终决定不在 Laravel 应用中使用入门套件，安装一个[入门套件](/php/docs/13.x/starter-kits)也是学习如何在真实 Laravel 项目中实现全套认证功能的绝佳机会。**由于 Laravel 入门套件已经为你提供了认证控制器、路由和视图，你可以查看这些文件中的代码，了解 Laravel 的认证特性是如何实现的。

<a id="introduction-database-considerations" name="introduction-database-considerations"></a>
### 数据库注意事项

默认情况下，Laravel 在你的 `app/Models` 目录中包含了一个 `App\Models\User` [Eloquent 模型](/php/docs/13.x/eloquent)。该模型可与默认的 Eloquent 认证驱动配合使用。

如果你的应用未使用 Eloquent，可以使用基于 Laravel 查询构造器的 `database` 认证提供者。如果你的应用使用 MongoDB，请查阅 MongoDB 官方的 [Laravel 用户认证文档](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/user-authentication/)。

在为 `App\Models\User` 模型构建数据库表结构时，请确保密码列的长度至少为 60 个字符。当然，新建 Laravel 应用自带的 `users` 表数据库迁移已经创建了超过此长度的列。

此外，你还应确认 `users`（或等效）表中包含一个可为空、长度为 100 个字符的字符串类型 `remember_token` 列。该列用于为登录应用时勾选“记住我”选项的用户存储令牌。同样地，新建 Laravel 应用自带的默认 `users` 表数据库迁移也已经包含了这一列。

<a id="ecosystem-overview" name="ecosystem-overview"></a>
### 生态概览

Laravel 提供了多个与认证相关的扩展包。在继续之前，我们先回顾一下 Laravel 的整体认证生态，并讨论每个扩展包的适用场景。

首先，我们来了解一下认证的工作原理。当使用 Web 浏览器时，用户会通过登录表单提供用户名和密码。如果凭据正确，应用就会将已认证用户的相关信息存储在用户的 [Session](/php/docs/13.x/session) 中。随后，应用会向浏览器签发一个包含 Session ID 的 Cookie，以便后续发送到应用的请求能够将用户与正确的 Session 关联起来。收到 Session Cookie 后，应用会根据 Session ID 获取 Session 数据，发现其中已存储认证信息，从而认定该用户处于“已认证”状态。

当远程服务需要通过认证来访问 API 时，由于没有 Web 浏览器，通常不会使用 Cookie 进行认证。相反，远程服务会在每次请求中向 API 发送一个 API 令牌。应用会将传入的令牌与有效 API 令牌表进行比对验证，并将该请求“认证”为由与该 API 令牌关联的用户所发起。

<a id="laravels-built-in-browser-authentication-services" name="laravels-built-in-browser-authentication-services"></a>
#### Laravel 内置的浏览器认证服务

Laravel 内置了认证和 Session 服务，通常通过 `Auth` 和 `Session` 门面来访问。这些功能为来自 Web 浏览器的请求提供了基于 Cookie 的认证机制。它们提供了多种方法，可用于验证用户凭据并对用户进行认证。此外，这些服务还会自动将正确的认证数据存入用户的 Session，并签发用户的 Session Cookie。关于如何使用这些服务的详细说明均包含在本文档中。

**应用入门套件**

如本文档所述，你可以手动与这些认证服务交互，自行构建应用的认证层。不过，为了帮助你更快上手，我们推出了[免费的入门套件](/php/docs/13.x/starter-kits)，为整个认证层提供健壮且现代化的脚手架。

<a id="laravels-api-authentication-services" name="laravels-api-authentication-services"></a>
#### Laravel 的 API 认证服务

Laravel 提供了两个可选扩展包，用于协助管理 API 令牌并认证携带 API 令牌发起的请求：[Passport](/php/docs/13.x/passport) 和 [Sanctum](/php/docs/13.x/sanctum)。请注意，这些库与 Laravel 内置的基于 Cookie 的认证库并不互斥。这些库主要专注于 API 令牌认证，而内置认证服务则专注于基于 Cookie 的浏览器认证。许多应用会同时使用 Laravel 内置的基于 Cookie 的认证服务以及其中一个 Laravel API 认证扩展包。

**Passport**

Passport 是一个 OAuth2 认证提供者，提供多种 OAuth2“授权类型（grant types）”，可用于签发各种类型的令牌。总体而言，它是一个功能强大但也较为复杂的 API 认证扩展包。然而，大多数应用并不需要 OAuth2 规范所提供的复杂特性，这些特性往往会让用户和开发者感到困惑。此外，一直以来，开发者也常常对如何使用像 Passport 这样的 OAuth2 认证提供者来认证单页应用（SPA）或移动应用感到困惑。

**Sanctum**

为了解决 OAuth2 的复杂性以及开发者的困惑，我们着手打造了一个更简单、更精简的认证扩展包，使其既能处理来自 Web 浏览器的第一方 Web 请求，又能处理通过令牌发起的 API 请求。随着 [Laravel Sanctum](/php/docs/13.x/sanctum) 的发布，这一目标得以实现。对于在提供 API 的同时还提供第一方 Web 界面、由独立于后端 Laravel 应用的单页应用（SPA）驱动，或是提供移动端客户端的应用而言，Sanctum 应被视为首选和推荐的认证扩展包。

Laravel Sanctum 是一个 Web / API 混合认证扩展包，能够管理整个应用的认证流程。之所以能做到这一点，是因为基于 Sanctum 的应用在收到请求时，Sanctum 会首先判断请求中是否包含指向已认证 Session 的 Session Cookie。Sanctum 通过调用我们前文讨论过的 Laravel 内置认证服务来完成这一判断。如果请求未通过 Session Cookie 进行认证，Sanctum 则会检查请求中是否包含 API 令牌。如果存在 API 令牌，Sanctum 就会使用该令牌对请求进行认证。如需了解此过程的更多细节，请参阅 Sanctum 的[“工作原理”](/php/docs/13.x/sanctum#how-it-works)文档。

<a id="summary-choosing-your-stack" name="summary-choosing-your-stack"></a>
#### 总结与技术栈选择

总而言之，如果你的应用将通过浏览器访问，并且你正在构建一个单体式的 Laravel 应用，那么你的应用可以直接使用 Laravel 的内置认证服务。

其次，如果你的应用提供了供第三方调用的 API，你可以从 [Passport](/php/docs/13.x/passport) 或 [Sanctum](/php/docs/13.x/sanctum) 中二选一，为应用提供 API 令牌认证。通常情况下，应尽可能优先选择 Sanctum，因为它是针对 API 认证、SPA 认证和移动端认证的简洁而完整的解决方案，并且支持“作用域（scopes）”或“权限能力（abilities）”。

如果你正在构建一个由 Laravel 后端驱动的单页应用（SPA），你应当使用 [Laravel Sanctum](/php/docs/13.x/sanctum)。使用 Sanctum 时，你需要选择[手动实现自己的后端认证路由](#authenticating-users)，或者使用 [Laravel Fortify](/php/docs/13.x/fortify) 作为无头（headless）认证后端服务，它为注册、密码重置、邮箱验证等功能提供了开箱即用的路由和控制器。

当你的应用确实需要 OAuth2 规范提供的全部功能时，可以选择 Passport。此外，如果你正在构建供 AI 客户端访问的 [MCP 服务器](/php/docs/13.x/mcp)，也应使用 Passport，因为 MCP 客户端通常期望[使用 OAuth 进行认证](/php/docs/13.x/mcp#oauth)。

如果你希望快速开始，我们非常推荐直接使用[我们的应用入门套件](/php/docs/13.x/starter-kits)，它可以让你快速创建一个已经集成了我们首选认证技术栈（即 Laravel 内置认证服务）的新 Laravel 应用。

<a id="authentication-quickstart" name="authentication-quickstart"></a>
## 认证快速入门

> [!NOTE]
> 文档的这一部分讨论如何通过 [Laravel 应用入门套件](/php/docs/13.x/starter-kits)来认证用户，其中包含帮助你快速上手的 UI 脚手架。如果你希望直接集成 Laravel 的认证系统，请查阅[手动认证用户](#authenticating-users)文档。

<a id="install-a-starter-kit" name="install-a-starter-kit"></a>
### 安装入门套件

首先，你应该[安装一个 Laravel 应用入门套件](/php/docs/13.x/starter-kits)。我们的入门套件设计精美，为将认证功能集成到全新的 Laravel 应用中提供了极佳的起点。

<a id="retrieving-the-authenticated-user" name="retrieving-the-authenticated-user"></a>
### 获取已认证用户

使用入门套件创建应用并允许用户注册和认证后，你经常需要与当前已认证的用户进行交互。在处理传入请求时，你可以通过 `Auth` 门面的 `user` 方法来访问已认证用户：

```php
use Illuminate\Support\Facades\Auth;

// Retrieve the currently authenticated user...
$user = Auth::user();

// Retrieve the currently authenticated user's ID...
$id = Auth::id();
```

此外，一旦用户通过认证，你也可以通过 `Illuminate\Http\Request` 实例来访问已认证用户。请记住，带有类型提示的类会自动注入到控制器方法中。通过类型提示 `Illuminate\Http\Request` 对象，你可以借助请求的 `user` 方法，在应用的任意控制器方法中方便地获取已认证用户：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

class FlightController extends Controller
{
    /**
     * Update the flight information for an existing flight.
     */
    public function update(Request $request): RedirectResponse
    {
        $user = $request->user();

        // ...

        return redirect('/flights');
    }
}
```

<a id="determining-if-the-current-user-is-authenticated" name="determining-if-the-current-user-is-authenticated"></a>
#### 判断当前用户是否已认证

要判断发起当前传入 HTTP 请求的用户是否已认证，可以使用 `Auth` 门面上的 `check` 方法。如果用户已认证，该方法将返回 `true`：

```php
use Illuminate\Support\Facades\Auth;

if (Auth::check()) {
    // The user is logged in...
}
```

> [!NOTE]
> 尽管可以使用 `check` 方法判断用户是否已认证，但你通常会在允许用户访问特定路由或控制器之前，使用中间件来验证用户是否已认证。如需了解更多相关信息，请查阅[保护路由](/php/docs/13.x/authentication#protecting-routes)文档。

<a id="protecting-routes" name="protecting-routes"></a>
### 保护路由

可以使用[路由中间件](/php/docs/13.x/middleware)来限制仅允许已认证用户访问指定路由。Laravel 内置了一个 `auth` 中间件，它是 `Illuminate\Auth\Middleware\Authenticate` 类的[中间件别名](/php/docs/13.x/middleware#middleware-aliases)。由于 Laravel 已在内部为该中间件定义了别名，你只需将其附加到路由定义上即可：

```php
Route::get('/flights', function () {
    // Only authenticated users may access this route...
})->middleware('auth');
```

<a id="redirecting-unauthenticated-users" name="redirecting-unauthenticated-users"></a>
#### 重定向未认证用户

当 `auth` 中间件检测到未认证用户时，会将用户重定向到名为 `login` 的[命名路由](/php/docs/13.x/routing#named-routes)。你可以在应用的 `bootstrap/app.php` 文件中使用 `redirectGuestsTo` 方法来修改此行为：

```php
use Illuminate\Http\Request;

->withMiddleware(function (Middleware $middleware): void {
    $middleware->redirectGuestsTo('/login');

    // Using a closure...
    $middleware->redirectGuestsTo(fn (Request $request) => route('login'));
})
```
<a id="redirecting-authenticated-users" name="redirecting-authenticated-users"></a>
#### 重定向已认证用户

当 `guest` 中间件检测到已认证的用户时，它会将用户重定向到名为 `dashboard` 或 `home` 的命名路由。你可以在应用的 `bootstrap/app.php` 文件中使用 `redirectUsersTo` 方法来修改此行为：

```php
use Illuminate\Http\Request;

->withMiddleware(function (Middleware $middleware): void {
    $middleware->redirectUsersTo('/panel');

    // Using a closure...
    $middleware->redirectUsersTo(fn (Request $request) => route('panel'));
})
```

<a id="specifying-a-guard" name="specifying-a-guard"></a>
#### 指定看守器

在为路由附加 `auth` 中间件时，你还可以指定应使用哪个“看守器”（guard）来认证用户。指定的看守器应对应于 `auth.php` 配置文件中 `guards` 数组的键之一：

```php
Route::get('/flights', function () {
    // Only authenticated users may access this route...
})->middleware('auth:admin');
```

<a id="login-throttling" name="login-throttling"></a>
### 登录限流

如果你使用了我们的任意一款[应用入门套件](/php/docs/13.x/starter-kits)，登录尝试将自动应用限流。默认情况下，如果用户在多次尝试后仍未能提供正确的凭据，在一分钟内将无法再次登录。限流规则基于用户的用户名 / 邮箱地址及其 IP 地址进行独立计算。

> [!NOTE]
> 如果你想对应用中的其他路由进行限流，请查看[限流文档](/php/docs/13.x/routing#rate-limiting)。

<a id="authenticating-users" name="authenticating-users"></a>
## 手动认证用户

你并非必须使用 Laravel [应用入门套件](/php/docs/13.x/starter-kits)中包含的认证脚手架。如果你选择不使用该脚手架，则需要直接使用 Laravel 认证类来管理用户认证。别担心，这非常简单！

我们将通过 `Auth` [门面](/php/docs/13.x/facades)来访问 Laravel 的认证服务，因此需要确保在类顶部导入 `Auth` 门面。接下来，让我们看看 `attempt` 方法。`attempt` 方法通常用于处理来自应用“登录”表单的认证尝试。如果认证成功，你应该重新生成用户的[会话](/php/docs/13.x/session)，以防止[会话固定攻击](https://en.wikipedia.org/wiki/Session_fixation)：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Http\RedirectResponse;
use Illuminate\Support\Facades\Auth;

class LoginController extends Controller
{
    /**
     * Handle an authentication attempt.
     */
    public function authenticate(Request $request): RedirectResponse
    {
        $credentials = $request->validate([
            'email' => ['required', 'email'],
            'password' => ['required'],
        ]);

        if (Auth::attempt($credentials)) {
            $request->session()->regenerate();

            return redirect()->intended('dashboard');
        }

        return back()->withErrors([
            'email' => 'The provided credentials do not match our records.',
        ])->onlyInput('email');
    }
}
```

`attempt` 方法接受一个键值对数组作为第一个参数。数组中的值将用于在你的数据库表中查找用户。因此，在上面的示例中，将根据 `email` 列的值来检索用户。如果找到了该用户，就会将数据库中存储的哈希密码与通过数组传递给该方法的 `password` 值进行比较。你不应该对传入请求中的 `password` 值进行哈希处理，因为框架在将其与数据库中的哈希密码进行比较之前会自动对其哈希处理。如果两个哈希密码匹配，则会为用户开启一个已认证的会话。

请记住，Laravel 的认证服务会根据你的认证看守器的“提供者”（provider）配置从数据库中检索用户。在默认的 `config/auth.php` 配置文件中，指定了 Eloquent 用户提供者，并指示其在检索用户时使用 `App\Models\User` 模型。你可以根据应用的需求在该配置文件中修改这些值。

如果认证成功，`attempt` 方法将返回 `true`；否则将返回 `false`。

Laravel 重定向器提供的 `intended` 方法会将用户重定向到他们在被认证中间件拦截之前试图访问的 URL。如果目标地址不可用，还可以向该方法提供一个回退 URI。

<a id="specifying-additional-conditions" name="specifying-additional-conditions"></a>
#### 指定额外条件

如果你愿意，还可以在用户的邮箱和密码之外，向认证查询中添加额外的查询条件。为此，只需将查询条件添加到传递给 `attempt` 方法的数组中即可。例如，我们可以验证用户是否被标记为“active”：

```php
if (Auth::attempt(['email' => $email, 'password' => $password, 'active' => 1])) {
    // Authentication was successful...
}
```

对于复杂的查询条件，你可以在凭据数组中提供一个闭包。该闭包将以查询实例作为参数被调用，从而允许你根据应用的需求自定义查询：

```php
use Illuminate\Database\Eloquent\Builder;

if (Auth::attempt([
    'email' => $email,
    'password' => $password,
    fn (Builder $query) => $query->has('activeSubscription'),
])) {
    // Authentication was successful...
}
```

> [!NOTE]
> 在这些示例中，`email` 并不是必需选项，仅作为示例使用。你应该使用与数据库表中“用户名”相对应的任何列名。

`attemptWhen` 方法接收一个闭包作为第二个参数，可用于在真正认证用户之前对潜在用户进行更深入的检查。该闭包接收潜在用户作为参数，并应返回 `true` 或 `false` 以指示是否可以认证该用户：

```php
if (Auth::attemptWhen([
    'email' => $email,
    'password' => $password,
], function (User $user) {
    return $user->isNotBanned();
})) {
    // Authentication was successful...
}
```

<a id="accessing-specific-guard-instances" name="accessing-specific-guard-instances"></a>
#### 访问特定看守器实例

通过 `Auth` 门面的 `guard` 方法，你可以指定在认证用户时想要使用的看守器实例。这使你能够使用完全独立的可认证模型或用户表来管理应用不同部分的认证。

传递给 `guard` 方法的看守器名称应对应于 `auth.php` 配置文件中配置的看守器之一：

```php
if (Auth::guard('admin')->attempt($credentials)) {
    // ...
}
```

<a id="remembering-users" name="remembering-users"></a>
### 记住用户

许多 Web 应用在其登录表单上都提供“记住我”复选框。如果你想在应用中提供“记住我”功能，可以将一个布尔值作为第二个参数传递给 `attempt` 方法。

当该值为 `true` 时，Laravel 将无限期地保持用户处于已认证状态，直到他们手动退出登录为止。你的 `users` 表必须包含字符串类型的 `remember_token` 列，该列将用于存储“记住我”令牌。新建 Laravel 应用自带的 `users` 表数据库迁移已经包含此列：

```php
use Illuminate\Support\Facades\Auth;

if (Auth::attempt(['email' => $email, 'password' => $password], $remember)) {
    // The user is being remembered...
}
```

如果你的应用提供了“记住我”功能，你可以使用 `viaRemember` 方法来确定当前已认证的用户是否是通过“记住我”Cookie 完成认证的：

```php
use Illuminate\Support\Facades\Auth;

if (Auth::viaRemember()) {
    // ...
}
```

<a id="other-authentication-methods" name="other-authentication-methods"></a>
### 其他认证方法

<a id="authenticate-a-user-instance" name="authenticate-a-user-instance"></a>
#### 认证用户实例

如果你需要将现有的用户实例设置为当前已认证的用户，可以将该用户实例传递给 `Auth` 门面的 `login` 方法。给定的用户实例必须是 `Illuminate\Contracts\Auth\Authenticatable` [契约](/php/docs/13.x/contracts)的实现。Laravel 自带的 `App\Models\User` 模型已经实现了该接口。当你已经拥有一个有效的用户实例时（例如在用户刚刚注册完你的应用之后），这种认证方式非常有用：

```php
use Illuminate\Support\Facades\Auth;

Auth::login($user);
```

你可以将布尔值作为第二个参数传递给 `login` 方法。该值指示是否需要为该已认证会话启用“记住我”功能。请记住，这意味着该会话将无限期保持已认证状态，或者直到用户手动退出应用为止：

```php
Auth::login($user, $remember = true);
```

如果需要，你可以在调用 `login` 方法之前指定一个认证看守器：

```php
Auth::guard('admin')->login($user);
```

<a id="authenticate-a-user-by-id" name="authenticate-a-user-by-id"></a>
#### 通过 ID 认证用户

要使用用户数据库记录的主键来认证用户，可以使用 `loginUsingId` 方法。该方法接受你希望认证的用户的主键：

```php
Auth::loginUsingId(1);
```

你可以向 `loginUsingId` 方法的 `remember` 参数传递一个布尔值。该值指示是否需要为该已认证会话启用“记住我”功能。请记住，这意味着该会话将无限期保持已认证状态，或者直到用户手动退出应用为止：

```php
Auth::loginUsingId(1, remember: true);
```

<a id="authenticate-a-user-once" name="authenticate-a-user-once"></a>
#### 仅在单次请求中认证用户

你可以使用 `once` 方法在单次请求中认证用户。调用此方法时不会使用任何会话或 Cookie，也不会分发 `Login` 事件：

```php
if (Auth::once($credentials)) {
    // ...
}
```

<a id="http-basic-authentication" name="http-basic-authentication"></a>
## HTTP Basic 认证

[HTTP Basic 认证](https://en.wikipedia.org/wiki/Basic_access_authentication)提供了一种无需设置专门的“登录”页面即可快速认证应用用户的方法。要开始使用，只需将 `auth.basic` [中间件](/php/docs/13.x/middleware)附加到路由上。`auth.basic` 中间件已包含在 Laravel 框架中，因此你无需自行定义：

```php
Route::get('/profile', function () {
    // Only authenticated users may access this route...
})->middleware('auth.basic');
```

将该中间件附加到路由后，在浏览器中访问该路由时，系统会自动提示你输入凭据。默认情况下，`auth.basic` 中间件会假定 `users` 数据库表中的 `email` 列为用户的“用户名”。

<a id="a-note-on-fastcgi" name="a-note-on-fastcgi"></a>
#### FastCGI 注意事项

如果你使用 [PHP FastCGI](https://www.php.net/manual/en/install.fpm.php) 和 Apache 来托管你的 Laravel 应用，HTTP Basic 认证可能无法正常工作。要解决这些问题，可以将以下几行添加到应用的 `.htaccess` 文件中：

```apache
RewriteCond %{HTTP:Authorization} ^(.+)$
RewriteRule .* - [E=HTTP_AUTHORIZATION:%{HTTP:Authorization}]
```

<a id="stateless-http-basic-authentication" name="stateless-http-basic-authentication"></a>
### 无状态 HTTP Basic 认证

你也可以在不向会话中设置用户标识 Cookie 的情况下使用 HTTP Basic 认证。如果你选择使用 HTTP 认证来认证对应用 API 的请求，这会非常有用。为此，请[定义一个中间件](/php/docs/13.x/middleware)并调用 `onceBasic` 方法。如果 `onceBasic` 方法没有返回响应，请求就可以继续向下传递到应用中：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Symfony\Component\HttpFoundation\Response;

class AuthenticateOnceWithBasicAuth
{
    /**
     * Handle an incoming request.
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        return Auth::onceBasic() ?: $next($request);
    }

}
```

接下来，将该中间件附加到路由：

```php
Route::get('/api/user', function () {
    // Only authenticated users may access this route...
})->middleware(AuthenticateOnceWithBasicAuth::class);
```

<a id="logging-out" name="logging-out"></a>
## 退出登录

要手动将用户从你的应用中退出登录，可以使用 `Auth` 门面提供的 `logout` 方法。这将从用户的会话中移除认证信息，从而使后续请求不再处于已认证状态。

除了调用 `logout` 方法之外，建议你使用户的会话失效并重新生成其 [CSRF 令牌](/php/docs/13.x/csrf)。在将用户退出登录后，通常会将用户重定向到应用的根路径：

```php
use Illuminate\Http\Request;
use Illuminate\Http\RedirectResponse;
use Illuminate\Support\Facades\Auth;

/**
 * Log the user out of the application.
 */
public function logout(Request $request): RedirectResponse
{
    Auth::logout();

    $request->session()->invalidate();

    $request->session()->regenerateToken();

    return redirect('/');
}
```

<a id="invalidating-sessions-on-other-devices" name="invalidating-sessions-on-other-devices"></a>
### 使其他设备上的会话失效

Laravel 还提供了一种机制，用于使用户在其他设备上处于活动状态的会话失效并“退出登录”，同时不会使当前设备上的会话失效。当用户修改或更新密码，而你希望在保持当前设备已认证状态的同时使其他设备上的会话失效时，通常会使用此功能。

在开始之前，你应确保在需要接收会话认证的路由中包含 `Illuminate\Session\Middleware\AuthenticateSession` 中间件。通常，你应该将该中间件放在路由组定义上，以便它可以应用到应用的大多数路由。默认情况下，可以使用 `auth.session` [中间件别名](/php/docs/13.x/middleware#middleware-aliases)将 `AuthenticateSession` 中间件附加到路由：

```php
Route::middleware(['auth', 'auth.session'])->group(function () {
    Route::get('/', function () {
        // ...
    });
});
```

然后，你可以使用 `Auth` 门面提供的 `logoutOtherDevices` 方法。该方法要求用户确认其当前密码，你的应用应通过输入表单接收该密码：

```php
use Illuminate\Support\Facades\Auth;

Auth::logoutOtherDevices($currentPassword);
```

当调用 `logoutOtherDevices` 方法时，用户的其他会话将被完全失效，这意味着他们将从先前已认证的所有看守器中“退出登录”。

<a id="password-confirmation" name="password-confirmation"></a>
## 密码确认

在构建应用时，有时你可能会有一些操作，需要在执行该操作之前或将用户重定向到应用的敏感区域之前，要求用户确认其密码。Laravel 内置了中间件，使这一过程变得轻而易举。实现此功能需要你定义两个路由：一个路由用于显示要求用户确认密码的视图，另一个路由用于确认密码是否有效并将用户重定向到其目标位置。

> [!NOTE]
> 以下文档讨论了如何直接集成 Laravel 的密码确认功能；不过，如果你想更快地上手，[Laravel 应用入门套件](/php/docs/13.x/starter-kits)已经包含对该功能的支持！

<a id="password-confirmation-configuration" name="password-confirmation-configuration"></a>
### 配置

在确认密码后，用户在三小时内不会再次被要求确认密码。不过，你可以通过更改应用 `config/auth.php` 配置文件中 `password_timeout` 配置项的值，来配置再次提示用户输入密码的间隔时间。

<a id="password-confirmation-routing" name="password-confirmation-routing"></a>
### 路由

<a id="the-password-confirmation-form" name="the-password-confirmation-form"></a>
#### 密码确认表单

首先，我们将定义一个路由，用于显示要求用户确认密码的视图：

```php
Route::get('/confirm-password', function () {
    return view('auth.confirm-password');
})->middleware('auth')->name('password.confirm');
```

正如你所料，该路由返回的视图应包含一个带有 `password` 字段的表单。此外，你还可以随时在视图中加入说明文字，告知用户正在进入应用的受保护区域，必须确认其密码。

<a id="confirming-the-password" name="confirming-the-password"></a>
#### 确认密码

接下来，我们将定义一个路由来处理来自“确认密码”视图的表单请求。该路由将负责验证密码并将用户重定向到其目标位置：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;

Route::post('/confirm-password', function (Request $request) {
    if (! Hash::check($request->password, $request->user()->password)) {
        return back()->withErrors([
            'password' => ['The provided password does not match our records.']
        ]);
    }

    $request->session()->passwordConfirmed();

    return redirect()->intended();
})->middleware(['auth', 'throttle:6,1']);
```

在继续之前，让我们更详细地研究一下这个路由。首先，系统会判定请求的 `password` 字段是否确实与已认证用户的密码相匹配。如果密码有效，我们需要通知 Laravel 的会话用户已确认其密码。`passwordConfirmed` 方法会在用户的会话中设置一个时间戳，Laravel 可以使用该时间戳来确定用户上次确认密码的时间。最后，我们可以将用户重定向到其目标位置。
<a id="password-confirmation-protecting-routes" name="password-confirmation-protecting-routes"></a>
### 保护路由

你应确保任何执行需要近期确认密码的操作的路由都分配了 `password.confirm` 中间件。Laravel 默认安装中已包含该中间件，它会自动将用户预期访问的目标地址存储到会话中，以便用户在确认密码后能够被重定向到该位置。在将用户的预期目标地址存储到会话后，该中间件会将用户重定向到 `password.confirm` [命名路由](/php/docs/13.x/routing#named-routes)：

```php
Route::get('/settings', function () {
    // ...
})->middleware(['password.confirm']);

Route::post('/settings', function () {
    // ...
})->middleware(['password.confirm']);
```

<a id="adding-custom-guards" name="adding-custom-guards"></a>
## 添加自定义看守器

你可以使用 `Auth` 门面上的 `extend` 方法来定义自己的认证看守器。你应该将 `extend` 方法的调用放在[服务提供者](/php/docs/13.x/providers)中。由于 Laravel 已经自带了 `AppServiceProvider`，我们可以将代码放在该服务提供者中：

```php
<?php

namespace App\Providers;

use App\Services\Auth\JwtGuard;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    // ...

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Auth::extend('jwt', function (Application $app, string $name, array $config) {
            // Return an instance of Illuminate\Contracts\Auth\Guard...

            return new JwtGuard(Auth::createUserProvider($config['provider']));
        });
    }
}
```

正如你在上面的示例中所看到的，传递给 `extend` 方法的回调函数应该返回一个 `Illuminate\Contracts\Auth\Guard` 的实现。该接口包含几个你需要实现的方法，以用于定义自定义看守器。一旦定义了自定义看守器，你就可以在 `auth.php` 配置文件的 `guards` 配置中引用该看守器：

```php
'guards' => [
    'api' => [
        'driver' => 'jwt',
        'provider' => 'users',
    ],
],
```

<a id="closure-request-guards" name="closure-request-guards"></a>
### 闭包请求看守器

实现基于 HTTP 请求的自定义认证系统最简单的方法是使用 `Auth::viaRequest` 方法。该方法允许你使用单个闭包快速定义认证流程。

首先，在应用程序的 `AppServiceProvider` 的 `boot` 方法中调用 `Auth::viaRequest` 方法。`viaRequest` 方法接受一个认证驱动名称作为其第一个参数。该名称可以是任何描述你自定义看守器的字符串。传递给该方法的第二个参数应该是一个闭包，它接收传入的 HTTP 请求并返回一个用户实例，如果认证失败则返回 `null`：

```php
use App\Models\User;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Auth::viaRequest('custom-token', function (Request $request) {
        return User::where('token', (string) $request->token)->first();
    });
}
```

定义好自定义认证驱动后，你可以将其配置为 `auth.php` 配置文件中 `guards` 配置项内的一个驱动：

```php
'guards' => [
    'api' => [
        'driver' => 'custom-token',
    ],
],
```

最后，在将认证中间件分配给路由时，你可以引用该看守器：

```php
Route::middleware('auth:api')->group(function () {
    // ...
});
```

<a id="adding-custom-user-providers" name="adding-custom-user-providers"></a>
## 添加自定义用户提供者

如果你没有使用传统的关系型数据库来存储用户，则需要使用自己的认证用户提供者来扩展 Laravel。我们将使用 `Auth` 门面上的 `provider` 方法来定义自定义用户提供者。用户提供者解析器应返回一个 `Illuminate\Contracts\Auth\UserProvider` 的实现：

```php
<?php

namespace App\Providers;

use App\Extensions\MongoUserProvider;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    // ...

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Auth::provider('mongo', function (Application $app, array $config) {
            // Return an instance of Illuminate\Contracts\Auth\UserProvider...

            return new MongoUserProvider($app->make('mongo.connection'));
        });
    }
}
```

使用 `provider` 方法注册该提供者后，你可以在 `auth.php` 配置文件中切换到新的用户提供者。首先，定义一个使用你新驱动的 `provider`：

```php
'providers' => [
    'users' => [
        'driver' => 'mongo',
    ],
],
```

最后，你可以在 `guards` 配置中引用此提供者：

```php
'guards' => [
    'web' => [
        'driver' => 'session',
        'provider' => 'users',
    ],
],
```

<a id="the-user-provider-contract" name="the-user-provider-contract"></a>
### 用户提供者契约

`Illuminate\Contracts\Auth\UserProvider` 的实现负责从持久存储系统（例如 MySQL、MongoDB 等）中获取 `Illuminate\Contracts\Auth\Authenticatable` 的实现。无论用户数据如何存储，或者使用何种类型的类来表示已认证的用户，这两个接口都能让 Laravel 的认证机制持续正常工作：

让我们来看一下 `Illuminate\Contracts\Auth\UserProvider` 契约：

```php
<?php

namespace Illuminate\Contracts\Auth;

interface UserProvider
{
    public function retrieveById($identifier);
    public function retrieveByToken($identifier, $token);
    public function updateRememberToken(Authenticatable $user, $token);
    public function retrieveByCredentials(array $credentials);
    public function validateCredentials(Authenticatable $user, array $credentials);
    public function rehashPasswordIfRequired(Authenticatable $user, array $credentials, bool $force = false);
}
```

`retrieveById` 函数通常接收一个代表用户的键，例如来自 MySQL 数据库的自增 ID。该方法应检索并返回与该 ID 匹配的 `Authenticatable` 实现。

`retrieveByToken` 函数通过用户的唯一 `$identifier` 和“记住我” `$token`（通常存储在类似 `remember_token` 的数据库列中）来检索用户。与上一个方法一样，此方法应返回具有匹配令牌值的 `Authenticatable` 实现。

`updateRememberToken` 方法使用新的 `$token` 更新 `$user` 实例的 `remember_token`。当“记住我”认证尝试成功或用户退出登录时，都会为用户分配一个新的令牌。

`retrieveByCredentials` 方法接收在尝试向应用程序进行认证时传递给 `Auth::attempt` 方法的凭据数组。然后，该方法应在底层持久存储中“查询”匹配这些凭据的用户。通常，此方法会运行一个带有“where”条件的查询，搜索“username”与 `$credentials['username']` 的值相匹配的用户记录。该方法应返回一个 `Authenticatable` 的实现。**此方法不应尝试执行任何密码验证或认证。**

`validateCredentials` 方法应将给定的 `$user` 与 `$credentials` 进行比较以认证用户。例如，该方法通常会使用 `Hash::check` 方法将 `$user->getAuthPassword()` 的值与 `$credentials['password']` 的值进行比较。此方法应返回 `true` 或 `false`，以指示密码是否有效。

`rehashPasswordIfRequired` 方法应在需要且支持的情况下对给定 `$user` 的密码进行重新哈希。例如，该方法通常会使用 `Hash::needsRehash` 方法来确定 `$credentials['password']` 的值是否需要重新哈希。如果密码需要重新哈希，该方法应使用 `Hash::make` 方法重新哈希密码，并更新底层持久存储中的用户记录。

<a id="the-authenticatable-contract" name="the-authenticatable-contract"></a>
### Authenticatable 契约

既然我们已经探讨了 `UserProvider` 上的每个方法，现在让我们来看一下 `Authenticatable` 契约。请记住，用户提供者应该从 `retrieveById`、`retrieveByToken` 和 `retrieveByCredentials` 方法中返回此接口的实现：

```php
<?php

namespace Illuminate\Contracts\Auth;

interface Authenticatable
{
    public function getAuthIdentifierName();
    public function getAuthIdentifier();
    public function getAuthPasswordName();
    public function getAuthPassword();
    public function getRememberToken();
    public function setRememberToken($value);
    public function getRememberTokenName();
}
```

这个接口很简单。`getAuthIdentifierName` 方法应返回用户“主键”列的名称，`getAuthIdentifier` 方法应返回用户的“主键”。当使用 MySQL 后端时，这很可能是分配给用户记录的自增主键。`getAuthPasswordName` 方法应返回用户密码列的名称。`getAuthPassword` 方法应返回用户经过哈希处理的密码。

该接口允许认证系统与任何“用户”类一起工作，无论你使用的是什么 ORM 或存储抽象层。默认情况下，Laravel 在 `app/Models` 目录中包含了一个实现了此接口的 `App\Models\User` 类。

<a id="automatic-password-rehashing" name="automatic-password-rehashing"></a>
## 自动密码重新哈希

Laravel 默认的密码哈希算法是 bcrypt。bcrypt 哈希的“工作因子”可以通过应用程序的 `config/hashing.php` 配置文件或 `BCRYPT_ROUNDS` 环境变量进行调整。

通常，随着 CPU / GPU 处理能力的提升，应随时间推移提高 bcrypt 的工作因子。如果你提高了应用程序的 bcrypt 工作因子，当用户通过 Laravel 入门套件向你的应用程序进行认证，或者当你通过 `attempt` 方法[手动认证用户](#authenticating-users)时，Laravel 将优雅地自动重新哈希用户密码。

通常情况下，自动密码重新哈希不会对你的应用程序造成干扰；不过，你可以通过发布 `hashing` 配置文件来禁用此行为：

```shell
php artisan config:publish hashing
```

发布配置文件后，你可以将 `rehash_on_login` 配置值设置为 `false`：

```php
'rehash_on_login' => false,
```

<a id="events" name="events"></a>
## 事件

Laravel 在认证过程中会分发各种[事件](/php/docs/13.x/events)。你可以为以下任何事件[定义监听器](/php/docs/13.x/events)：

<div class="overflow-auto">

| 事件名称 |
| ---------------------------------------------- |
| `Illuminate\Auth\Events\Registered`            |
| `Illuminate\Auth\Events\Attempting`            |
| `Illuminate\Auth\Events\Authenticated`         |
| `Illuminate\Auth\Events\Login`                 |
| `Illuminate\Auth\Events\Failed`                |
| `Illuminate\Auth\Events\Validated`             |
| `Illuminate\Auth\Events\Verified`              |
| `Illuminate\Auth\Events\Logout`                |
| `Illuminate\Auth\Events\CurrentDeviceLogout`   |
| `Illuminate\Auth\Events\OtherDeviceLogout`     |
| `Illuminate\Auth\Events\Lockout`               |
| `Illuminate\Auth\Events\PasswordReset`         |
| `Illuminate\Auth\Events\PasswordResetLinkSent` |

</div>
