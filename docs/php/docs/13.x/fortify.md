# Laravel Fortify

- [简介](#introduction)
    - [什么是 Fortify？](#what-is-fortify)
    - [何时应该使用 Fortify？](#when-should-i-use-fortify)
- [安装](#installation)
    - [Fortify 功能](#fortify-features)
    - [禁用视图](#disabling-views)
- [用户认证](#authentication)
    - [自定义用户认证](#customizing-user-authentication)
    - [自定义认证管道](#customizing-the-authentication-pipeline)
    - [自定义重定向](#customizing-authentication-redirects)
- [双因素认证](#two-factor-authentication)
    - [启用双因素认证](#enabling-two-factor-authentication)
    - [使用双因素认证进行认证](#authenticating-with-two-factor-authentication)
    - [禁用双因素认证](#disabling-two-factor-authentication)
- [通行密钥](#passkeys)
    - [启用通行密钥](#enabling-passkeys)
    - [JavaScript 客户端](#passkeys-javascript-client)
    - [使用通行密钥进行认证](#authenticating-with-passkeys)
    - [使用通行密钥确认密码](#confirming-password-with-passkeys)
    - [注册通行密钥](#registering-passkeys)
    - [删除通行密钥](#deleting-passkeys)
- [用户注册](#registration)
    - [自定义注册](#customizing-registration)
- [密码重置](#password-reset)
    - [请求密码重置链接](#requesting-a-password-reset-link)
    - [重置密码](#resetting-the-password)
    - [自定义密码重置](#customizing-password-resets)
- [邮箱验证](#email-verification)
    - [保护路由](#protecting-routes)
- [密码确认](#password-confirmation)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Fortify](https://github.com/laravel/fortify) 是一个与前端无关的 Laravel 认证后端实现。Fortify 会注册实现 Laravel 所有认证功能所需的路由和控制器，包括登录、注册、密码重置、邮箱验证等。安装 Fortify 后，你可以运行 `route:list` Artisan 命令来查看 Fortify 注册的路由。

由于 Fortify 不提供自己的用户界面，因此它需要配合你自己的用户界面使用，由你的前端界面向 Fortify 注册的路由发送请求。本文档的其余部分将详细讨论如何向这些路由发送请求。

> [!NOTE]
> 请记住，Fortify 是一个旨在帮助你快速实现 Laravel 认证功能的扩展包。**你并不是必须使用它。**你随时可以按照[用户认证](/php/docs/13.x/authentication)、[密码重置](/php/docs/13.x/passwords)和[邮箱验证](/php/docs/13.x/verification)文档中的说明，手动与 Laravel 的认证服务进行交互。

<a id="what-is-fortify" name="what-is-fortify"></a>
### 什么是 Fortify？

如前所述，Laravel Fortify 是一个与前端无关的 Laravel 认证后端实现。Fortify 会注册实现 Laravel 所有认证功能所需的路由和控制器，包括登录、注册、密码重置、邮箱验证等。

**你并不是必须使用 Fortify 才能使用 Laravel 的认证功能。**你随时可以按照[用户认证](/php/docs/13.x/authentication)、[密码重置](/php/docs/13.x/passwords)和[邮箱验证](/php/docs/13.x/verification)文档中的说明，手动与 Laravel 的认证服务进行交互。

如果你是 Laravel 新手，不妨先了解一下我们的[应用入门套件](/php/docs/13.x/starter-kits)。Laravel 的应用入门套件在内部使用了 Fortify，为你的应用提供包含基于 [Tailwind CSS](https://tailwindcss.com) 构建的用户界面的认证脚手架。这可以让你研究并熟悉 Laravel 的各项认证功能。

本质上，Laravel Fortify 提取了应用入门套件中的路由和控制器，并将它们作为一个不包含用户界面的扩展包提供给你。这样一来，你仍然可以快速搭建应用认证层的后端实现，同时不受任何特定前端技术栈的束缚。

<a id="when-should-i-use-fortify" name="when-should-i-use-fortify"></a>
### 何时应该使用 Fortify？

你可能会疑惑什么时候适合使用 Laravel Fortify。首先，如果你正在使用 Laravel 的任意一款[应用入门套件](/php/docs/13.x/starter-kits)，则无需安装 Laravel Fortify，因为 Laravel 的所有应用入门套件都已经使用了 Fortify 并提供了完整的认证实现。

如果你没有使用应用入门套件，并且你的应用需要认证功能，那么你有两个选择：手动实现应用的认证功能，或者使用 Laravel Fortify 来提供这些功能的后端实现。

如果你选择安装 Fortify，你的用户界面将向本文档中详述的 Fortify 认证路由发送请求，以完成用户的认证与注册。

如果你选择手动与 Laravel 的认证服务交互而不使用 Fortify，你可以按照[用户认证](/php/docs/13.x/authentication)、[密码重置](/php/docs/13.x/passwords)和[邮箱验证](/php/docs/13.x/verification)文档中的指南进行开发。

<a id="laravel-fortify-and-laravel-sanctum" name="laravel-fortify-and-laravel-sanctum"></a>
#### Laravel Fortify 与 Laravel Sanctum

有些开发者容易混淆 [Laravel Sanctum](/php/docs/13.x/sanctum) 与 Laravel Fortify 之间的区别。由于这两个扩展包解决的是两个不同但相关的问题，Laravel Fortify 和 Laravel Sanctum 并不是互斥或相互竞争的扩展包。

Laravel Sanctum 只负责管理 API 令牌，以及通过会话 Cookie 或令牌对现有用户进行认证。Sanctum 不提供任何用于处理用户注册、密码重置等的路由。

如果你正在为一个提供 API 或作为单页应用（SPA）后端的应用程序手动构建认证层，你完全有可能同时使用 Laravel Fortify（用于用户注册、密码重置等）和 Laravel Sanctum（用于 API 令牌管理、会话认证）。

<a id="installation" name="installation"></a>
## 安装

首先，使用 Composer 包管理器安装 Fortify：

```shell
composer require laravel/fortify
```

接下来，使用 `fortify:install` Artisan 命令发布 Fortify 的资源：

```shell
php artisan fortify:install
```

该命令会将 Fortify 的 Action 发布到你的 `app/Actions` 目录中（如果该目录不存在则会自动创建）。此外，还会发布 `FortifyServiceProvider`、配置文件以及所有必需的数据库迁移文件。

接下来，你应该执行数据库迁移：

```shell
php artisan migrate
```

<a id="fortify-features" name="fortify-features"></a>
### Fortify 功能

`fortify` 配置文件中包含一个 `features` 配置数组。该数组定义了 Fortify 默认暴露哪些后端路由 / 功能。我们建议你仅启用以下功能，它们是大多数 Laravel 应用所提供的基础认证功能：

```php
'features' => [
    Features::registration(),
    Features::resetPasswords(),
    Features::emailVerification(),
],
```

<a id="disabling-views" name="disabling-views"></a>
### 禁用视图

默认情况下，Fortify 会定义用于返回视图的路由，例如登录页面或注册页面。但是，如果你正在构建一个由 JavaScript 驱动的单页应用，你可能不需要这些路由。因此，你可以在应用的 `config/fortify.php` 配置文件中将 `views` 配置项设置为 `false`，从而完全禁用这些路由：

```php
'views' => false,
```

<a id="disabling-views-and-password-reset" name="disabling-views-and-password-reset"></a>
#### 禁用视图与密码重置

如果你选择禁用 Fortify 的视图，同时又需要为你的应用实现密码重置功能，你仍然应该定义一个名为 `password.reset` 的路由，用于显示应用的“重置密码”视图。这是必需的，因为 Laravel 的 `Illuminate\Auth\Notifications\ResetPassword` 通知会通过名为 `password.reset` 的路由来生成密码重置 URL。

<a id="authentication" name="authentication"></a>
## 用户认证

首先，我们需要告诉 Fortify 如何返回“登录”视图。请记住，Fortify 是一个无头（headless）认证库。如果你想要一套已经为你构建好前端界面的 Laravel 认证功能实现，应该使用[应用入门套件](/php/docs/13.x/starter-kits)。

所有认证视图的渲染逻辑都可以通过 `Laravel\Fortify\Fortify` 类上提供的方法进行自定义。通常，你应该在应用的 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用此方法。Fortify 会自动定义返回该视图的 `/login` 路由：

```php
use Laravel\Fortify\Fortify;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::loginView(function () {
        return view('auth.login');
    });

    // ...
}
```

你的登录模板应包含一个向 `/login` 发送 POST 请求的表单。`/login` 端点期望接收字符串类型的 `email` / `username` 以及 `password`。邮箱 / 用户名字段的名称应与 `config/fortify.php` 配置文件中的 `username` 值保持一致。此外，还可以提供一个布尔类型的 `remember` 字段，用于指示用户是否希望使用 Laravel 提供的“记住我”功能。

如果登录尝试成功，Fortify 会将用户重定向到你在应用的 `fortify` 配置文件中通过 `home` 配置项设置的 URI。如果该登录请求是一个 XHR 请求，则会返回 200 HTTP 响应。

如果请求失败，用户将被重定向回登录页面，并且你可以通过共享的 `$errors` [Blade 模板变量](/php/docs/13.x/validation#quick-displaying-the-validation-errors)获取验证错误信息。或者，如果是 XHR 请求，验证错误信息将随 422 HTTP 响应一同返回。

<a id="customizing-user-authentication" name="customizing-user-authentication"></a>
### 自定义用户认证

Fortify 会根据提供的凭据以及为应用配置的认证守卫（Guard）自动检索并认证用户。但有时你可能希望完全自定义登录凭据的认证方式以及用户的检索方式。幸运的是，Fortify 允许你使用 `Fortify::authenticateUsing` 方法轻松实现这一点。

该方法接收一个闭包，闭包会接收到传入的 HTTP 请求。该闭包负责验证请求中附带的登录凭据并返回关联的用户实例。如果凭据无效或找不到用户，闭包应返回 `null` 或 `false`。通常，应在 `FortifyServiceProvider` 的 `boot` 方法中调用此方法：

```php
use App\Models\User;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use Laravel\Fortify\Fortify;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::authenticateUsing(function (Request $request) {
        $user = User::where('email', $request->email)->first();

        if ($user &&
            Hash::check($request->password, $user->password)) {
            return $user;
        }
    });

    // ...
}
```

<a id="authentication-guard" name="authentication-guard"></a>
#### 认证守卫

你可以在应用的 `fortify` 配置文件中自定义 Fortify 使用的认证守卫。不过，你应确保所配置的守卫是 `Illuminate\Contracts\Auth\StatefulGuard` 的实现。如果你打算使用 Laravel Fortify 为单页应用（SPA）提供认证，应将 Laravel 默认的 `web` 守卫与 [Laravel Sanctum](https://laravel.com/docs/sanctum) 结合使用。

<a id="customizing-the-authentication-pipeline" name="customizing-the-authentication-pipeline"></a>
### 自定义认证管道

Laravel Fortify 通过一个由可调用（invokable）类组成的管道来对登录请求进行认证。如有需要，你可以自定义登录请求所经过的类管道。每个类都应包含一个 `__invoke` 方法，该方法接收传入的 `Illuminate\Http\Request` 实例，并且像[中间件](/php/docs/13.x/middleware)一样，接收一个 `$next` 变量，通过调用 `$next` 将请求传递给管道中的下一个类。

要定义你的自定义管道，可以使用 `Fortify::authenticateThrough` 方法。该方法接收一个闭包，闭包应返回用于处理登录请求的类数组。通常，应在 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用此方法。

下面的示例展示了默认的管道定义，你可以在进行自定义修改时将其作为起点：

```php
use Laravel\Fortify\Actions\AttemptToAuthenticate;
use Laravel\Fortify\Actions\CanonicalizeUsername;
use Laravel\Fortify\Actions\EnsureLoginIsNotThrottled;
use Laravel\Fortify\Actions\PrepareAuthenticatedSession;
use Laravel\Fortify\Actions\RedirectIfTwoFactorAuthenticatable;
use Laravel\Fortify\Features;
use Laravel\Fortify\Fortify;
use Illuminate\Http\Request;

Fortify::authenticateThrough(function (Request $request) {
    return array_filter([
            config('fortify.limiters.login') ? null : EnsureLoginIsNotThrottled::class,
            config('fortify.lowercase_usernames') ? CanonicalizeUsername::class : null,
            Features::enabled(Features::twoFactorAuthentication()) ? RedirectIfTwoFactorAuthenticatable::class : null,
            AttemptToAuthenticate::class,
            PrepareAuthenticatedSession::class,
    ]);
});
```

#### 认证限流

默认情况下，Fortify 会使用 `EnsureLoginIsNotThrottled` 中间件对登录尝试进行限流。该中间件会对特定用户名与 IP 地址组合的登录尝试进行限流。

某些应用可能需要采用不同的方式对认证尝试进行限流，例如仅按 IP 地址限流。因此，Fortify 允许你通过 `fortify.limiters.login` 配置项指定自己的[限流器](/php/docs/13.x/routing#rate-limiting)。

当配置了自定义登录限流器后，Fortify 会自动将对应的 `throttle` 中间件应用到其登录路由上，因此你无需手动附加该中间件。

该配置项位于应用的 `config/fortify.php` 配置文件中。

> [!NOTE]
> 结合使用限流、[双因素认证](/php/docs/13.x/fortify#two-factor-authentication)以及外部 Web 应用防火墙（WAF），能够为你的合法应用用户提供最稳固的防护。

<a id="customizing-authentication-redirects" name="customizing-authentication-redirects"></a>
### 自定义重定向

如果登录尝试成功，Fortify 会将用户重定向到你在应用的 `fortify` 配置文件中通过 `home` 配置项设置的 URI。如果该登录请求是一个 XHR 请求，则会返回 200 HTTP 响应。用户退出应用后，将被重定向到 `/` URI。

如果你需要对这一行为进行更高级的自定义，可以将 `LoginResponse` 和 `LogoutResponse` 契约的实现绑定到 Laravel [服务容器](/php/docs/13.x/container)中。通常，这应该在应用的 `App\Providers\FortifyServiceProvider` 类的 `register` 方法中完成：

```php
use Laravel\Fortify\Contracts\LogoutResponse;

/**
 * Register any application services.
 */
public function register(): void
{
    $this->app->instance(LogoutResponse::class, new class implements LogoutResponse {
        public function toResponse($request)
        {
            return redirect('/');
        }
    });
}
```
<a id="two-factor-authentication" name="two-factor-authentication"></a>
## 双因素认证

启用 Fortify 的双因素认证功能后，用户在认证过程中需要输入一个 6 位数字令牌。该令牌通过基于时间的一次性密码（TOTP）生成，可从任意兼容 TOTP 的移动认证应用（如 Google Authenticator）中获取。

在开始之前，你应先确保应用的 `App\Models\User` 模型使用了 `Laravel\Fortify\TwoFactorAuthenticatable` Trait：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Laravel\Fortify\TwoFactorAuthenticatable;

class User extends Authenticatable
{
    use Notifiable, TwoFactorAuthenticatable;
}
```

接下来，你应在应用中构建一个页面，让用户可以管理自己的双因素认证设置。该页面应允许用户启用和禁用双因素认证，以及重新生成双因素认证恢复码。

> 默认情况下，`fortify` 配置文件中的 `features` 数组会指示 Fortify 的双因素认证设置在修改前需要密码确认。因此，在继续之前，你的应用应先实现 Fortify 的[密码确认](#password-confirmation)功能。

<a id="enabling-two-factor-authentication" name="enabling-two-factor-authentication"></a>
### 启用双因素认证

要开始启用双因素认证，你的应用应向 Fortify 定义的 `/user/two-factor-authentication` 端点发送 POST 请求。如果请求成功，用户将被重定向回之前的 URL，且 `status` 会话变量将被设置为 `two-factor-authentication-enabled`。你可以在模板中检测该 `status` 会话变量，以显示相应的成功提示信息。如果该请求是 XHR 请求，则会返回 `200` HTTP 响应。

选择启用双因素认证后，用户仍需通过提供有效的双因素认证验证码来“确认”其双因素认证配置。因此，你的“成功”提示信息应告知用户仍需进行双因素认证确认：

```html
@if (session('status') == 'two-factor-authentication-enabled')
    <div class="mb-4 font-medium text-sm">
        Please finish configuring two-factor authentication below.
    </div>
@endif
```

接下来，你应显示双因素认证二维码，以便用户扫描到其认证器应用中。如果你使用 Blade 来渲染应用前端，可以通过用户实例上的 `twoFactorQrCodeSvg` 方法获取二维码 SVG：

```php
$request->user()->twoFactorQrCodeSvg();
```

如果你正在构建基于 JavaScript 的前端，可以向 `/user/two-factor-qr-code` 端点发送 XHR GET 请求，以获取用户的双因素认证二维码。该端点将返回一个包含 `svg` 键的 JSON 对象。

<a id="confirming-two-factor-authentication" name="confirming-two-factor-authentication"></a>
#### 确认双因素认证

除了显示用户的双因素认证二维码外，你还应提供一个文本输入框，让用户提交有效的认证验证码以“确认”其双因素认证配置。该验证码应通过向 Fortify 定义的 `/user/confirmed-two-factor-authentication` 端点发送 POST 请求提交给 Laravel 应用。

如果请求成功，用户将被重定向回之前的 URL，且 `status` 会话变量将被设置为 `two-factor-authentication-confirmed`：

```html
@if (session('status') == 'two-factor-authentication-confirmed')
    <div class="mb-4 font-medium text-sm">
        Two-factor authentication confirmed and enabled successfully.
    </div>
@endif
```

如果向双因素认证确认端点发送的请求是 XHR 请求，则会返回 `200` HTTP 响应。

<a id="displaying-the-recovery-codes" name="displaying-the-recovery-codes"></a>
#### 显示恢复码

你还应显示用户的双因素恢复码。当用户无法访问其移动设备时，这些恢复码允许用户完成认证。如果你使用 Blade 来渲染应用前端，可以通过已认证的用户实例访问恢复码：

```php
(array) $request->user()->recoveryCodes();
```

如果你正在构建基于 JavaScript 的前端，可以向 `/user/two-factor-recovery-codes` 端点发送 XHR GET 请求。该端点将返回一个包含用户恢复码的 JSON 数组。

要重新生成用户的恢复码，你的应用应向 `/user/two-factor-recovery-codes` 端点发送 POST 请求。

<a id="authenticating-with-two-factor-authentication" name="authenticating-with-two-factor-authentication"></a>
### 使用双因素认证进行认证

在认证过程中，Fortify 会自动将用户重定向到应用的双因素认证质询页面。不过，如果你的应用发送的是 XHR 登录请求，在认证尝试成功后返回的 JSON 响应中会包含一个带有 `two_factor` 布尔属性的 JSON 对象。你应检查该值，以判断是否需要重定向到应用的双因素认证质询页面。

要开始实现双因素认证功能，我们需要指示 Fortify 如何返回双因素认证质询视图。Fortify 所有的认证视图渲染逻辑都可以通过 `Laravel\Fortify\Fortify` 类提供的相应方法进行自定义。通常，你应在应用的 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用该方法：

```php
use Laravel\Fortify\Fortify;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::twoFactorChallengeView(function () {
        return view('auth.two-factor-challenge');
    });

    // ...
}
```

Fortify 会负责定义返回该视图的 `/two-factor-challenge` 路由。你的 `two-factor-challenge` 模板应包含一个向 `/two-factor-challenge` 端点发送 POST 请求的表单。`/two-factor-challenge` 操作期望接收包含有效 TOTP 令牌的 `code` 字段，或包含用户恢复码之一的 `recovery_code` 字段。

如果登录尝试成功，Fortify 会将用户重定向到应用 `fortify` 配置文件中通过 `home` 配置项配置的 URI。如果登录请求是 XHR 请求，则会返回 204 HTTP 响应。

如果请求未成功，用户将被重定向回双因素质询页面，验证错误将通过共享的 `$errors` [Blade 模板变量](/php/docs/13.x/validation#quick-displaying-the-validation-errors) 提供。或者，如果是 XHR 请求，验证错误将随 422 HTTP 响应一起返回。

<a id="disabling-two-factor-authentication" name="disabling-two-factor-authentication"></a>
### 禁用双因素认证

要禁用双因素认证，你的应用应向 `/user/two-factor-authentication` 端点发送 DELETE 请求。请记住，在调用 Fortify 的双因素认证端点之前需要先进行[密码确认](#password-confirmation)。

<a id="passkeys" name="passkeys"></a>
## 通行密钥（Passkeys）

Fortify 支持使用 WebAuthn 进行通行密钥认证。通行密钥允许用户无需密码，而是通过 Face ID、Touch ID、Windows Hello 或硬件安全密钥等平台认证器完成身份认证。

<a id="enabling-passkeys" name="enabling-passkeys"></a>
### 启用通行密钥

要开始使用，请确保在应用的 `fortify` 配置文件中启用了 `passkeys` 功能：

```php
use Laravel\Fortify\Features;

'features' => [
    // ...
    Features::passkeys([
        'confirmPassword' => true,
    ]),
],
```

`confirmPassword` 选项决定了在注册或删除通行密钥之前，Fortify 是否要求进行[密码确认](#password-confirmation)。

接下来，请确保应用的 `App\Models\User` 模型实现了 `Laravel\Fortify\Contracts\PasskeyUser` 接口，并使用了 `Laravel\Fortify\PasskeyAuthenticatable` Trait：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Laravel\Fortify\Contracts\PasskeyUser;
use Laravel\Fortify\PasskeyAuthenticatable;

class User extends Authenticatable implements PasskeyUser
{
    use Notifiable, PasskeyAuthenticatable;
}
```

可以使用应用 `config/fortify.php` 文件中的 `passkeys` 配置数组来自定义 Fortify 的通行密钥配置选项：

```php
'passkeys' => [
    'relying_party_id' => parse_url(config('app.url'), PHP_URL_HOST),
    'allowed_origins' => [config('app.url')],
    'user_handle_secret' => config('app.key'),
    'timeout' => 60000,
],
```

> [!NOTE]
> Fortify 封装了 `laravel/passkeys` Composer 包并为你完成了配置。如果你正在使用 Fortify 的通行密钥功能，应通过应用的 `config/fortify.php` 文件来配置通行密钥。你无需发布 `laravel/passkeys` 配置文件，且其中定义的任何值都会被 Fortify 覆盖。

`relying_party_id` 应与你的应用域名匹配。`allowed_origins` 数组列出了允许完成通行密钥注册和认证的浏览器源（origin）。`user_handle_secret` 用于派生不透明的用户标识符，以确保在多次通行密钥注册中能够识别同一用户。`timeout` 选项控制通行密钥注册和认证操作可保持有效的时间长度。

Fortify 为其通行密钥登录、确认和注册路由应用了专用的通行密钥限流器。如有需要，你可以通过 `fortify.limiters.passkeys` 配置选项以及相应的 `RateLimiter::for(...)` 定义来进行自定义。

<a id="passkeys-javascript-client" name="passkeys-javascript-client"></a>
### JavaScript 客户端

如果你正在构建自定义前端（包括带有浏览器端脚本的 Blade 应用），可以使用官方的 [`@laravel/passkeys`](https://www.npmjs.com/package/@laravel/passkeys) 包。该包负责处理浏览器 WebAuthn 交互流程，并向 Fortify 的通行密钥端点发送请求。

通过 npm 安装该包：

```shell
npm install @laravel/passkeys
```

然后，你可以从前端发起通行密钥的注册与验证：

```js
import { Passkeys } from "@laravel/passkeys";

await Passkeys.register({ name: "MacBook Pro" });
await Passkeys.verify();
```

如果你的应用使用了自定义的通行密钥端点 URI，可以在每次调用时单独覆盖这些路由：

```js
await Passkeys.verify({
    routes: {
        options: "/passkeys/confirm/options",
        submit: "/passkeys/confirm",
    },
});

await Passkeys.register({
    name: "MacBook Pro",
    routes: {
        options: "/user/passkeys/options",
        submit: "/user/passkeys",
    },
});
```

该包还通过 `@laravel/passkeys/react`、`@laravel/passkeys/vue` 和 `@laravel/passkeys/svelte` 提供了 React、Vue 和 Svelte 辅助工具。

<a id="authenticating-with-passkeys" name="authenticating-with-passkeys"></a>
### 使用通行密钥进行认证

要使用通行密钥对用户进行认证，你的应用应首先向 `/passkeys/login/options` 端点发送 GET 请求。该端点会返回 WebAuthn 质询选项，你的前端应将其传递给 `navigator.credentials.get(...)`。

浏览器返回凭据后，你的应用应携带该凭据载荷向 `/passkeys/login` 发送 POST 请求。你也可以包含一个布尔类型的 `remember` 字段。

如果请求成功，Fortify 将把用户登录到所配置的守卫（guard）中，并返回以下内容之一：

<div class="content-list" markdown="1">

- 对于标准请求，返回重定向到预期目标地址的响应。
- 对于 XHR 请求，返回包含带有 `redirect` 键的 JSON 载荷的 `200` HTTP 响应。

</div>

<a id="confirming-password-with-passkeys" name="confirming-password-with-passkeys"></a>
### 使用通行密钥确认密码

对于已认证的会话，Fortify 提供了通行密钥确认端点，用于满足 Laravel 对当前会话的密码确认要求。

要使用通行密钥进行确认，你的应用应首先向 `/passkeys/confirm/options` 发送 GET 请求。该端点会返回 WebAuthn 质询选项，你的前端应将其传递给 `navigator.credentials.get(...)`。

浏览器返回凭据后，你的应用应携带该凭据载荷向 `/passkeys/confirm` 发送 POST 请求。

如果请求成功，Fortify 会将当前会话标记为已确认密码，并返回以下内容之一：

<div class="content-list" markdown="1">

- 对于标准请求，返回重定向到预期目标地址的响应。
- 对于 XHR 请求，返回包含带有 `redirect` 键的 JSON 载荷的 `200` HTTP 响应。

</div>

<a id="registering-passkeys" name="registering-passkeys"></a>
### 注册通行密钥

要为已认证用户注册通行密钥，你的应用应首先向 `/user/passkeys/options` 发送 GET 请求。该端点会返回 WebAuthn 创建选项，你的前端应将其传递给 `navigator.credentials.create(...)`。

浏览器返回凭据后，你的应用应向 `/user/passkeys` 发送 POST 请求，请求中需包含 `name` 字段以及一个 `credential` 字段，该字段包含由 `navigator.credentials.create(...)` 返回的序列化 [`PublicKeyCredential`](https://developer.mozilla.org/en-US/docs/Web/API/PublicKeyCredential) 对象。

如果请求成功，Fortify 将返回以下内容之一：

<div class="content-list" markdown="1">

- 对于标准请求，返回重定向回上一页的响应，并在会话中附带 `passkey-registered` 状态。
- 包含带有 `status` 键以及新注册通行密钥的 `id` 和 `name` 的 JSON 载荷的 `200` HTTP 响应。

</div>

<a id="deleting-passkeys" name="deleting-passkeys"></a>
### 删除通行密钥

要删除通行密钥，你的应用应向 `/user/passkeys/{passkey}` 发送 DELETE 请求。

如果请求成功，Fortify 将返回以下内容之一：

<div class="content-list" markdown="1">

- 对于标准请求，返回重定向回上一页的响应，并在会话中附带 `passkey-deleted` 状态。
- 对于 XHR 请求，返回包含带有 `status` 键的 JSON 载荷的 `200` HTTP 响应。

</div>

<a id="registration" name="registration"></a>
## 注册

要开始实现应用的注册功能，我们需要指示 Fortify 如何返回“注册”视图。请记住，Fortify 是一个无头（headless）认证库。如果你希望直接使用已为你构建好的 Laravel 认证功能前端实现，应使用[应用入门套件](/php/docs/13.x/starter-kits)。

Fortify 所有的视图渲染逻辑都可以通过 `Laravel\Fortify\Fortify` 类提供的相应方法进行自定义。通常，你应在 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用该方法：

```php
use Laravel\Fortify\Fortify;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::registerView(function () {
        return view('auth.register');
    });

    // ...
}
```

Fortify 会负责定义返回该视图的 `/register` 路由。你的 `register` 模板应包含一个向 Fortify 定义的 `/register` 端点发送 POST 请求的表单。

`/register` 端点期望接收字符串类型的 `name`、字符串类型的电子邮件地址 / 用户名、`password` 和 `password_confirmation` 字段。电子邮件 / 用户名字段的名称应与应用中 `fortify` 配置文件定义的 `username` 配置值一致。

如果注册尝试成功，Fortify 会将用户重定向到应用 `fortify` 配置文件中通过 `home` 配置项配置的 URI。如果该请求是 XHR 请求，则会返回 201 HTTP 响应。

如果请求未成功，用户将被重定向回注册页面，验证错误将通过共享的 `$errors` [Blade 模板变量](/php/docs/13.x/validation#quick-displaying-the-validation-errors) 提供。或者，如果是 XHR 请求，验证错误将随 422 HTTP 响应一起返回。

<a id="customizing-registration" name="customizing-registration"></a>
### 自定义注册

可以通过修改安装 Laravel Fortify 时生成的 `App\Actions\Fortify\CreateNewUser` 操作类，来自定义用户验证和创建过程。

<a id="password-reset" name="password-reset"></a>
## 密码重置
<a id="requesting-a-password-reset-link" name="requesting-a-password-reset-link"></a>
### 请求密码重置链接

为了开始实现应用的密码重置功能，我们需要告诉 Fortify 如何返回“忘记密码”视图。请记住，Fortify 是一个无头（headless）认证库。如果你想要一套已经为你完成前端实现的 Laravel 认证功能，应当使用 [应用入门套件](/php/docs/13.x/starter-kits)。

Fortify 的所有视图渲染逻辑都可以通过 `Laravel\Fortify\Fortify` 类提供的相应方法进行自定义。通常，你应该在应用的 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用该方法：

```php
use Laravel\Fortify\Fortify;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::requestPasswordResetLinkView(function () {
        return view('auth.forgot-password');
    });

    // ...
}
```

Fortify 会负责定义返回该视图的 `/forgot-password` 端点。你的 `forgot-password` 模板应包含一个向 `/forgot-password` 端点发起 POST 请求的表单。

`/forgot-password` 端点期望接收一个字符串类型的 `email` 字段。该字段 / 数据库列的名称应与你应用的 `fortify` 配置文件中的 `email` 配置值保持一致。

<a id="handling-the-password-reset-link-request-response" name="handling-the-password-reset-link-request-response"></a>
#### 处理密码重置链接请求的响应

如果密码重置链接请求成功，Fortify 会将用户重定向回 `/forgot-password` 端点，并向用户发送一封包含可用于重置密码的安全链接的电子邮件。如果该请求是 XHR 请求，则会返回 200 HTTP 响应。

在请求成功并重定向回 `/forgot-password` 端点后，可以使用 `status` 会话变量来显示尝试请求密码重置链接的状态。

`$status` 会话变量的值将匹配你应用的 `passwords` [语言文件](/php/docs/13.x/localization) 中定义的某个翻译字符串。如果你想自定义该值且尚未发布 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令来发布：

```html
@if (session('status'))
    <div class="mb-4 font-medium text-sm text-green-600">
        {{ session('status') }}
    </div>
@endif
```

如果请求未成功，用户将被重定向回请求密码重置链接页面，你可以通过共享的 `$errors` [Blade 模板变量](/php/docs/13.x/validation#quick-displaying-the-validation-errors) 获取验证错误。或者，如果是 XHR 请求，验证错误将伴随 422 HTTP 响应一起返回。

<a id="resetting-the-password" name="resetting-the-password"></a>
### 重置密码

为了完成应用密码重置功能的实现，我们需要告诉 Fortify 如何返回“重置密码”视图。

Fortify 的所有视图渲染逻辑都可以通过 `Laravel\Fortify\Fortify` 类提供的相应方法进行自定义。通常，你应该在应用的 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用该方法：

```php
use Laravel\Fortify\Fortify;
use Illuminate\Http\Request;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::resetPasswordView(function (Request $request) {
        return view('auth.reset-password', ['request' => $request]);
    });

    // ...
}
```

Fortify 会负责定义用于显示该视图的路由。你的 `reset-password` 模板应包含一个向 `/reset-password` 发起 POST 请求的表单。

`/reset-password` 端点期望接收一个字符串类型的 `email` 字段、一个 `password` 字段、一个 `password_confirmation` 字段，以及一个名为 `token`、包含 `request()->route('token')` 值的隐藏字段。“email”字段 / 数据库列的名称应与你应用的 `fortify` 配置文件中定义的 `email` 配置值保持一致。

<a id="handling-the-password-reset-response" name="handling-the-password-reset-response"></a>
#### 处理密码重置的响应

如果密码重置请求成功，Fortify 会重定向回 `/login` 路由，以便用户可以使用新密码登录。此外，还会设置一个 `status` 会话变量，以便你可以在登录页面上显示重置成功的状态：

```blade
@if (session('status'))
    <div class="mb-4 font-medium text-sm text-green-600">
        {{ session('status') }}
    </div>
@endif
```

如果该请求是 XHR 请求，则会返回 200 HTTP 响应。

如果请求未成功，用户将被重定向回重置密码页面，你可以通过共享的 `$errors` [Blade 模板变量](/php/docs/13.x/validation#quick-displaying-the-validation-errors) 获取验证错误。或者，如果是 XHR 请求，验证错误将伴随 422 HTTP 响应一起返回。

<a id="customizing-password-resets" name="customizing-password-resets"></a>
### 自定义密码重置

你可以通过修改在安装 Laravel Fortify 时生成的 `App\Actions\Fortify\ResetUserPassword` Action 来自定义密码重置流程。

<a id="email-verification" name="email-verification"></a>
## 邮箱验证

在用户注册后，你可能希望他们先验证电子邮箱地址，然后再继续访问你的应用。首先，请确保在 `fortify` 配置文件的 `features` 数组中启用了 `emailVerification` 功能。接着，你应确保 `App\Models\User` 类实现了 `Illuminate\Contracts\Auth\MustVerifyEmail` 接口。

完成这两个设置步骤后，新注册的用户就会收到一封电子邮件，提示他们验证其电子邮箱地址的所有权。不过，我们还需要告诉 Fortify 如何显示邮箱验证页面，以通知用户需要去点击邮件中的验证链接。

Fortify 的所有视图渲染逻辑都可以通过 `Laravel\Fortify\Fortify` 类提供的相应方法进行自定义。通常，你应该在应用的 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用该方法：

```php
use Laravel\Fortify\Fortify;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::verifyEmailView(function () {
        return view('auth.verify-email');
    });

    // ...
}
```

当用户被 Laravel 内置的 `verified` 中间件重定向到 `/email/verify` 端点时，Fortify 会负责定义用于显示该视图的路由。

你的 `verify-email` 模板应包含一条提示信息，指引用户点击已发送到其电子邮箱地址的邮箱验证链接。

<a id="resending-email-verification-links" name="resending-email-verification-links"></a>
#### 重新发送邮箱验证链接

如果需要，你可以在应用的 `verify-email` 模板中添加一个按钮，用于向 `/email/verification-notification` 端点发起 POST 请求。当该端点收到请求时，系统会向用户发送一封包含新验证链接的电子邮件，以便用户在之前的链接被意外删除或丢失时获取新的验证链接。

如果重新发送验证链接邮件的请求成功，Fortify 会将用户重定向回 `/email/verify` 端点，并附带一个 `status` 会话变量，以便你向用户显示告知操作成功的提示信息。如果该请求是 XHR 请求，则会返回 202 HTTP 响应：

```blade
@if (session('status') == 'verification-link-sent')
    <div class="mb-4 font-medium text-sm text-green-600">
        A new email verification link has been emailed to you!
    </div>
@endif
```

<a id="protecting-routes" name="protecting-routes"></a>
### 保护路由

要指定某个路由或路由组要求用户必须已验证其电子邮箱地址，你应当为该路由附加 Laravel 内置的 `verified` 中间件。`verified` 中间件别名由 Laravel 自动注册，是 `Illuminate\Auth\Middleware\EnsureEmailIsVerified` 中间件的别名：

```php
Route::get('/dashboard', function () {
    // ...
})->middleware(['verified']);
```

<a id="password-confirmation" name="password-confirmation"></a>
## 密码确认

在构建应用时，你偶尔可能会有一些操作需要用户在执行前先确认密码。通常，这些路由由 Laravel 内置的 `password.confirm` 中间件保护。

为了开始实现密码确认功能，我们需要告诉 Fortify 如何返回应用的“密码确认”视图。请记住，Fortify 是一个无头（headless）认证库。如果你想要一套已经为你完成前端实现的 Laravel 认证功能，应当使用 [应用入门套件](/php/docs/13.x/starter-kits)。

Fortify 的所有视图渲染逻辑都可以通过 `Laravel\Fortify\Fortify` 类提供的相应方法进行自定义。通常，你应该在应用的 `App\Providers\FortifyServiceProvider` 类的 `boot` 方法中调用该方法：

```php
use Laravel\Fortify\Fortify;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Fortify::confirmPasswordView(function () {
        return view('auth.confirm-password');
    });

    // ...
}
```

Fortify 会负责定义返回该视图的 `/user/confirm-password` 端点。你的 `confirm-password` 模板应包含一个向 `/user/confirm-password` 端点发起 POST 请求的表单。`/user/confirm-password` 端点期望接收一个包含用户当前密码的 `password` 字段。

如果该密码与用户当前的密码匹配，Fortify 会将用户重定向到他们此前试图访问的路由。如果该请求是 XHR 请求，则会返回 201 HTTP 响应。

如果请求未成功，用户将被重定向回确认密码页面，你可以通过共享的 `$errors` Blade 模板变量获取验证错误。或者，如果是 XHR 请求，验证错误将伴随 422 HTTP 响应一起返回。
