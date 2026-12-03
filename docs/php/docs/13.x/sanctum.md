# Laravel Sanctum

- [简介](#introduction)
    - [工作原理](#how-it-works)
- [安装](#installation)
- [配置](#configuration)
    - [覆盖默认模型](#overriding-default-models)
- [API 令牌认证](#api-token-authentication)
    - [签发 API 令牌](#issuing-api-tokens)
    - [令牌能力](#token-abilities)
    - [保护路由](#protecting-routes)
    - [撤销令牌](#revoking-tokens)
    - [令牌过期](#token-expiration)
- [SPA 认证](#spa-authentication)
    - [配置](#spa-configuration)
    - [认证](#spa-authenticating)
    - [保护路由](#protecting-spa-routes)
    - [授权私有广播频道](#authorizing-private-broadcast-channels)
- [移动应用认证](#mobile-application-authentication)
    - [签发 API 令牌](#issuing-mobile-api-tokens)
    - [保护路由](#protecting-mobile-api-routes)
    - [撤销令牌](#revoking-mobile-api-tokens)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Sanctum](https://github.com/laravel/sanctum) 为 SPA（单页应用）、移动应用以及简单的基于令牌的 API 提供了一个轻量级认证系统。Sanctum 允许应用程序的每个用户为其账户生成多个 API 令牌。这些令牌可以被授予能力 / 作用域，用于指定令牌允许执行的操作。

<a id="how-it-works" name="how-it-works"></a>
### 工作原理

Laravel Sanctum 旨在解决两个独立的问题。在深入研究这个库之前，让我们先分别讨论这两个问题。

<a id="how-it-works-api-tokens" name="how-it-works-api-tokens"></a>
#### API 令牌

首先，Sanctum 是一个简单的扩展包，你可以用它向用户签发 API 令牌，而无需 OAuth 的复杂配置。此功能受到 GitHub 和其他签发“个人访问令牌”的应用的启发。例如，想象一下你的应用的“账户设置”中有一个页面，用户可以在其中为其账户生成 API 令牌。你可以使用 Sanctum 来生成和管理这些令牌。这些令牌通常具有很长的过期时间（数年），但用户可以随时手动撤销它们。

Laravel Sanctum 通过将用户的 API 令牌存储在单个数据库表中，并通过应包含有效 API 令牌的 `Authorization` 请求头来认证传入的 HTTP 请求，从而提供此功能。

<a id="how-it-works-spa-authentication" name="how-it-works-spa-authentication"></a>
#### SPA 认证

其次，Sanctum 提供了一种简单的方法来认证需要与基于 Laravel 的 API 通信的单页应用（SPA）。这些 SPA 可以与你的 Laravel 应用位于同一个代码仓库中，也可以是完全独立的代码仓库，例如使用 Next.js 或 Nuxt 创建的 SPA。

对于此功能，Sanctum 不使用任何类型的令牌。相反，Sanctum 使用 Laravel 内置的基于 Cookie 的会话认证服务。通常，Sanctum 会利用 Laravel 的 `web` 认证守卫来实现这一点。这提供了 CSRF 保护、会话认证的好处，同时也能防止通过 XSS 泄露认证凭据。

只有当传入请求来自你自己的 SPA 前端时，Sanctum 才会尝试使用 Cookie 进行认证。当 Sanctum 检查传入的 HTTP 请求时，它会首先检查认证 Cookie；如果不存在，Sanctum 随后会检查 `Authorization` 请求头中是否包含有效的 API 令牌。

> [!NOTE]
> 仅将 Sanctum 用于 API 令牌认证，或仅将其用于 SPA 认证，都是完全可以的。使用 Sanctum 并不意味着你必须同时使用它提供的两种功能。

<a id="installation" name="installation"></a>
## 安装

你可以通过 `install:api` Artisan 命令安装 Laravel Sanctum：

```shell
php artisan install:api
```

接下来，如果你计划使用 Sanctum 来认证 SPA，请参考本文档的 [SPA 认证](#spa-authentication) 部分。

<a id="configuration" name="configuration"></a>
## 配置

<a id="overriding-default-models" name="overriding-default-models"></a>
### 覆盖默认模型

虽然通常不需要，但你可以自由扩展 Sanctum 内部使用的 `PersonalAccessToken` 模型：

```php
use Laravel\Sanctum\PersonalAccessToken as SanctumPersonalAccessToken;

class PersonalAccessToken extends SanctumPersonalAccessToken
{
    // ...
}
```

然后，你可以通过 Sanctum 提供的 `usePersonalAccessTokenModel` 方法指示 Sanctum 使用你的自定义模型。通常，你应该在应用的 `AppServiceProvider` 文件的 `boot` 方法中调用此方法：

```php
use App\Models\Sanctum\PersonalAccessToken;
use Laravel\Sanctum\Sanctum;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Sanctum::usePersonalAccessTokenModel(PersonalAccessToken::class);
}
```

<a id="api-token-authentication" name="api-token-authentication"></a>
## API 令牌认证

> [!NOTE]
> 你不应该使用 API 令牌来认证你自己的第一方 SPA。相反，请使用 Sanctum 内置的 [SPA 认证功能](#spa-authentication)。

<a id="issuing-api-tokens" name="issuing-api-tokens"></a>
### 签发 API 令牌

Sanctum 允许你签发 API 令牌 / 个人访问令牌，用于认证向你的应用发起的 API 请求。使用 API 令牌发起请求时，令牌应作为 `Bearer` 令牌包含在 `Authorization` 请求头中。

要开始为用户签发令牌，你的 User 模型应使用 `Laravel\Sanctum\HasApiTokens` Trait：

```php
use Laravel\Sanctum\HasApiTokens;

class User extends Authenticatable
{
    use HasApiTokens, HasFactory, Notifiable;
}
```

要签发令牌，你可以使用 `createToken` 方法。`createToken` 方法会返回一个 `Laravel\Sanctum\NewAccessToken` 实例。API 令牌在存储到数据库之前会使用 SHA-256 哈希算法进行散列处理，但你可以通过 `NewAccessToken` 实例的 `plainTextToken` 属性访问令牌的明文值。你应该在令牌创建后立即向用户展示该值：

```php
use Illuminate\Http\Request;

Route::post('/tokens/create', function (Request $request) {
    $token = $request->user()->createToken($request->token_name);

    return ['token' => $token->plainTextToken];
});
```

你可以使用 `HasApiTokens` Trait 提供的 `tokens` Eloquent 关联来访问用户的所有令牌：

```php
foreach ($user->tokens as $token) {
    // ...
}
```

<a id="token-abilities" name="token-abilities"></a>
### 令牌能力

Sanctum 允许你为令牌分配“能力（abilities）”。能力的作用类似于 OAuth 的“作用域（scopes）”。你可以将字符串能力数组作为第二个参数传递给 `createToken` 方法：

```php
return $user->createToken('token-name', ['server:update'])->plainTextToken;
```

在处理由 Sanctum 认证的传入请求时，你可以使用 `tokenCan` 或 `tokenCant` 方法来判断令牌是否具有指定的能力：

```php
if ($user->tokenCan('server:update')) {
    // ...
}

if ($user->tokenCant('server:update')) {
    // ...
}
```

<a id="token-ability-middleware" name="token-ability-middleware"></a>
#### 令牌能力中间件

Sanctum 还包含两个中间件，可用于验证传入请求是否使用已被授予特定能力的令牌进行了认证。首先，在应用的 `bootstrap/app.php` 文件中定义以下中间件别名：

```php
use Laravel\Sanctum\Http\Middleware\CheckAbilities;
use Laravel\Sanctum\Http\Middleware\CheckForAnyAbility;

->withMiddleware(function (Middleware $middleware): void {
    $middleware->alias([
        'abilities' => CheckAbilities::class,
        'ability' => CheckForAnyAbility::class,
    ]);
})
```

可以将 `abilities` 中间件分配给路由，以验证传入请求的令牌是否具有列出的所有能力：

```php
Route::get('/orders', function () {
    // Token has both "check-status" and "place-orders" abilities...
})->middleware(['auth:sanctum', 'abilities:check-status,place-orders']);
```

可以将 `ability` 中间件分配给路由，以验证传入请求的令牌是否具有列出的能力中的 *至少一项*：

```php
Route::get('/orders', function () {
    // Token has the "check-status" or "place-orders" ability...
})->middleware(['auth:sanctum', 'ability:check-status,place-orders']);
```

<a id="first-party-ui-initiated-requests" name="first-party-ui-initiated-requests"></a>
#### 第一方 UI 发起的请求

为了方便起见，如果传入的已认证请求来自你的第一方 SPA，并且你使用的是 Sanctum 内置的 [SPA 认证](#spa-authentication)，`tokenCan` 方法将始终返回 `true`。

然而，这并不一定意味着你的应用必须允许用户执行该操作。通常，你的应用的 [授权策略](/php/docs/13.x/authorization#creating-policies) 将决定令牌是否已被授予执行这些能力的权限，并检查用户实例本身是否应被允许执行该操作。

例如，如果我们想象一个管理服务器的应用，这可能意味着既要检查令牌是否被授权更新服务器，**又要**检查该服务器是否属于该用户：

```php
return $request->user()->id === $server->user_id &&
       $request->user()->tokenCan('server:update');
```

起初，允许调用 `tokenCan` 方法并使其对第一方 UI 发起的请求始终返回 `true` 可能会显得有些奇怪；然而，能够始终假设 API 令牌存在并可通过 `tokenCan` 方法进行检查是非常方便的。通过采用这种方式，你可以在应用的授权策略中始终调用 `tokenCan` 方法，而无需担心请求是由你的应用 UI 触发的，还是由 API 的第三方使用者发起的。

<a id="protecting-routes" name="protecting-routes"></a>
### 保护路由

为了保护路由使所有传入请求都必须经过认证，你应该在 `routes/web.php` 和 `routes/api.php` 路由文件中，为你受保护的路由附加 `sanctum` 认证守卫。该守卫将确保传入请求要么作为有状态的 Cookie 认证请求进行认证，要么在请求来自第三方时包含有效的 API 令牌请求头。

你可能会好奇为什么我们建议在应用的 `routes/web.php` 文件中也使用 `sanctum` 守卫来认证路由。请记住，Sanctum 会首先尝试使用 Laravel 常规的会话认证 Cookie 来认证传入请求。如果该 Cookie 不存在，Sanctum 才会尝试使用请求 `Authorization` 请求头中的令牌来认证请求。此外，使用 Sanctum 认证所有请求可确保我们始终可以在当前已认证的用户实例上调用 `tokenCan` 方法：

```php
use Illuminate\Http\Request;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');
```

<a id="revoking-tokens" name="revoking-tokens"></a>
### 撤销令牌

你可以通过 `Laravel\Sanctum\HasApiTokens` Trait 提供的 `tokens` 关联从数据库中删除令牌来“撤销”它们：

```php
// Revoke all tokens...
$user->tokens()->delete();

// Revoke the token that was used to authenticate the current request...
$request->user()->currentAccessToken()->delete();

// Revoke a specific token...
$user->tokens()->where('id', $tokenId)->delete();
```

<a id="token-expiration" name="token-expiration"></a>
### 令牌过期

默认情况下，Sanctum 令牌永不过期，只能通过 [撤销令牌](#revoking-tokens) 使其失效。不过，如果你想为应用的 API 令牌配置过期时间，可以通过在应用的 `sanctum` 配置文件中定义的 `expiration` 配置选项来实现。该配置选项定义了签发的令牌在多少分钟后将被视为已过期：

```php
'expiration' => 525600,
```

如果你想单独指定每个令牌的过期时间，可以通过将过期时间作为第三个参数传递给 `createToken` 方法来实现：

```php
return $user->createToken(
    'token-name', ['*'], now()->plus(weeks: 1)
)->plainTextToken;
```

如果你为应用配置了令牌过期时间，你可能还希望 [调度一个任务](/php/docs/13.x/scheduling) 来清理应用中已过期的令牌。幸运的是，Sanctum 提供了一个 `sanctum:prune-expired` Artisan 命令供你使用。例如，你可以配置一个调度任务，删除所有已过期至少 24 小时的过期令牌数据库记录：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('sanctum:prune-expired --hours=24')->daily();
```

<a id="spa-authentication" name="spa-authentication"></a>
## SPA 认证

Sanctum 还提供了一种简单的方法来认证需要与基于 Laravel 的 API 通信的单页应用（SPA）。这些 SPA 可以与你的 Laravel 应用位于同一个代码仓库中，也可以是完全独立的代码仓库。

对于此功能，Sanctum 不使用任何类型的令牌。相反，Sanctum 使用 Laravel 内置的基于 Cookie 的会话认证服务。这种认证方式提供了 CSRF 保护、会话认证的好处，同时也能防止通过 XSS 泄露认证凭据。

> [!WARNING]
> 为了能够进行认证，你的 SPA 和 API 必须共享同一个顶级域名。不过，它们可以放置在不同的子域名上。此外，你应该确保在请求中发送 `Accept: application/json` 请求头，以及 `Referer` 或 `Origin` 请求头之一。

<a id="spa-configuration" name="spa-configuration"></a>
### 配置

<a id="configuring-your-first-party-domains" name="configuring-your-first-party-domains"></a>
#### 配置你的第一方域名

首先，你应该配置你的 SPA 将从哪些域名发起请求。你可以使用 `sanctum` 配置文件中的 `stateful` 配置选项来配置这些域名。此配置设置决定了哪些域名在向你的 API 发起请求时将使用 Laravel 会话 Cookie 来维持“有状态”的认证。

为了帮助你设置第一方有状态域名，Sanctum 提供了两个辅助函数，你可以将其包含在配置中。首先，`Sanctum::currentApplicationUrlWithPort()` 将从 `APP_URL` 环境变量返回当前应用的 URL，而 `Sanctum::currentRequestHost()` 将向有状态域名列表中注入一个占位符，在运行时该占位符将被当前请求的主机名替换，从而使具有相同域名的所有请求都被视为有状态的。

> [!WARNING]
> 如果你通过包含端口号的 URL（`127.0.0.1:8000`）访问你的应用，你应该确保在域名中一并包含端口号。

<a id="sanctum-middleware" name="sanctum-middleware"></a>
#### Sanctum 中间件

接下来，你应该指示 Laravel，来自你的 SPA 的传入请求可以使用 Laravel 的会话 Cookie 进行认证，同时仍然允许来自第三方或移动应用的请求使用 API 令牌进行认证。这可以通过在应用的 `bootstrap/app.php` 文件中调用 `statefulApi` 中间件方法轻松实现：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->statefulApi();
})
```

<a id="cors-and-cookies" name="cors-and-cookies"></a>
#### CORS 与 Cookie

如果你从运行在独立子域名上的 SPA 向应用发起认证时遇到问题，你很可能错误配置了 CORS（跨源资源共享）或会话 Cookie 设置。

`config/cors.php` 配置文件默认情况下不会发布。如果你需要自定义 Laravel 的 CORS 选项，你应该使用 `config:publish` Artisan 命令发布完整的 `cors` 配置文件：

```shell
php artisan config:publish cors
```

接下来，你应该确保应用的 CORS 配置返回值为 `True` 的 `Access-Control-Allow-Credentials` 响应头。这可以通过将应用的 `config/cors.php` 配置文件中的 `supports_credentials` 选项设置为 `true` 来实现。

此外，你应该在应用的全局 `axios` 实例上启用 `withCredentials` 和 `withXSRFToken` 选项。这可以在你的 `resources/js/app.js` 文件中完成。如果你没有使用 Axios 从前端发起 HTTP 请求，你应该在自己的 HTTP 客户端上执行等效的配置：

```js
axios.defaults.withCredentials = true;
axios.defaults.withXSRFToken = true;
```

最后，你应该确保应用的会话 Cookie 域名配置支持根域名的任何子域名。你可以通过在应用的 `config/session.php` 配置文件中为域名加上前导 `.` 来实现这一点：

```php
'domain' => '.domain.com',
```

<a id="spa-authenticating" name="spa-authenticating"></a>
### 认证
<a id="csrf-protection" name="csrf-protection"></a>
#### CSRF 保护

要对你的 SPA 进行身份验证，SPA 的“登录”页面应首先向 `/sanctum/csrf-cookie` 端点发起请求，以初始化应用程序的 CSRF 保护：

```js
axios.get('/sanctum/csrf-cookie').then(response => {
    // Login...
});
```

在此请求期间，Laravel 将设置一个包含当前 CSRF 令牌的 `XSRF-TOKEN` Cookie。随后，该令牌需要经过 URL 解码，并在后续请求中通过 `X-XSRF-TOKEN` 请求头传递；部分 HTTP 客户端库（如 Axios 和 Angular HttpClient）会自动为你完成此操作。如果你使用的 JavaScript HTTP 库不会自动设置该值，则需要手动将 `X-XSRF-TOKEN` 请求头设置为该路由所设置的 `XSRF-TOKEN` Cookie 经 URL 解码后的值。

<a id="logging-in" name="logging-in"></a>
#### 登录

CSRF 保护初始化完成后，你应向 Laravel 应用程序的 `/login` 路由发起 `POST` 请求。该 `/login` 路由可以[手动实现](/php/docs/13.x/authentication#authenticating-users)，也可以使用诸如 [Laravel Fortify](/php/docs/13.x/fortify) 等无头身份验证包来实现。

如果登录请求成功，你将通过身份验证，随后对应用程序路由的请求将自动通过 Laravel 应用程序颁发给客户端的会话 Cookie 进行身份验证。此外，由于你的应用程序已经向 `/sanctum/csrf-cookie` 路由发起了请求，只要你的 JavaScript HTTP 客户端在 `X-XSRF-TOKEN` 请求头中发送 `XSRF-TOKEN` Cookie 的值，后续请求就会自动受到 CSRF 保护。

当然，如果用户的会话因长期无活动而过期，后续向 Laravel 应用程序发起的请求可能会收到 401 或 419 HTTP 错误响应。在这种情况下，你应当将用户重定向到 SPA 的登录页面。

由于这种 SPA 身份验证方式基于会话，你可以使用 Laravel 的标准身份验证服务，包括[“记住我”](/php/docs/13.x/authentication#remembering-users)功能。

> [!WARNING]
> 你可以自由编写自己的 `/login` 端点；不过，你应确保它使用 [Laravel 提供的标准基于会话的身份验证服务](/php/docs/13.x/authentication#authenticating-users)来验证用户身份。通常，这意味着使用 `web` 身份验证守卫。

<a id="protecting-spa-routes" name="protecting-spa-routes"></a>
### 保护路由

为了保护路由使所有传入请求都必须经过身份验证，你应在 `routes/api.php` 文件中将 `sanctum` 身份验证守卫附加到你的 API 路由上。该守卫将确保传入请求要么是来自你的 SPA 的有状态已认证请求，要么（当请求来自第三方时）包含有效的 API 令牌请求头：

```php
use Illuminate\Http\Request;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');
```

<a id="authorizing-private-broadcast-channels" name="authorizing-private-broadcast-channels"></a>
### 授权私有广播频道

如果你的 SPA 需要对[私有 / 存在广播频道](/php/docs/13.x/broadcasting#authorizing-channels)进行身份验证，你应当从应用程序 `bootstrap/app.php` 文件中的 `withRouting` 方法里移除 `channels` 项。取而代之的是，你应该调用 `withBroadcasting` 方法，以便为应用程序的事件广播路由指定正确的中间件：

```php
return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        // ...
    )
    ->withBroadcasting(
        __DIR__.'/../routes/channels.php',
        ['prefix' => 'api', 'middleware' => ['api', 'auth:sanctum']],
    )
    ->create();
```

接下来，为了使 Pusher 的授权请求成功，你需要在初始化 [Laravel Echo](/php/docs/13.x/broadcasting#client-side-installation) 时提供一个自定义的 Pusher `authorizer`。这样你的应用程序就可以将 Pusher 配置为使用已[正确配置跨域请求](#cors-and-cookies)的 `axios` 实例：

```js
window.Echo = new Echo({
    broadcaster: "pusher",
    cluster: import.meta.env.VITE_PUSHER_APP_CLUSTER,
    encrypted: true,
    key: import.meta.env.VITE_PUSHER_APP_KEY,
    authorizer: (channel, options) => {
        return {
            authorize: (socketId, callback) => {
                axios.post('/api/broadcasting/auth', {
                    socket_id: socketId,
                    channel_name: channel.name
                })
                .then(response => {
                    callback(false, response.data);
                })
                .catch(error => {
                    callback(true, error);
                });
            }
        };
    },
})
```

<a id="mobile-application-authentication" name="mobile-application-authentication"></a>
## 移动应用身份验证

你也可以使用 Sanctum 令牌来验证移动应用向你的 API 发起的请求。验证移动应用请求的过程与验证第三方 API 请求类似；不过，在颁发 API 令牌的方式上存在一些细微差别。

<a id="issuing-mobile-api-tokens" name="issuing-mobile-api-tokens"></a>
### 颁发 API 令牌

首先，创建一个接收用户邮箱 / 用户名、密码和设备名称的路由，然后将这些凭据交换为一个新的 Sanctum 令牌。传递给此端点的“设备名称”仅用于信息标识，可以是你希望的任何值。通常，设备名称的值应当是用户能够识别的名称，例如 "Nuno's iPhone 17"。

通常，你会从移动应用的“登录”界面向该令牌端点发起请求。该端点将返回纯文本格式的 API 令牌，随后可将其存储在移动设备上，用于发起后续的 API 请求：

```php
use App\Models\User;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use Illuminate\Validation\ValidationException;

Route::post('/sanctum/token', function (Request $request) {
    $request->validate([
        'email' => 'required|email',
        'password' => 'required',
        'device_name' => 'required',
    ]);

    $user = User::where('email', $request->email)->first();

    if (! $user || ! Hash::check($request->password, $user->password)) {
        throw ValidationException::withMessages([
            'email' => ['The provided credentials are incorrect.'],
        ]);
    }

    return $user->createToken($request->device_name)->plainTextToken;
});
```

当移动应用使用该令牌向你的应用程序发起 API 请求时，应将该令牌作为 `Bearer` 令牌放入 `Authorization` 请求头中传递。

> [!NOTE]
> 为移动应用颁发令牌时，你也可以自由指定[令牌权限](#token-abilities)。

<a id="protecting-mobile-api-routes" name="protecting-mobile-api-routes"></a>
### 保护路由

如前所述，你可以通过将 `sanctum` 身份验证守卫附加到路由上，来保护路由使所有传入请求都必须经过身份验证：

```php
Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');
```

<a id="revoking-mobile-api-tokens" name="revoking-mobile-api-tokens"></a>
### 撤销令牌

为了让用户能够撤销颁发给移动设备的 API 令牌，你可以在 Web 应用程序界面的“账户设置”区域按名称列出这些令牌，并附带一个“撤销”按钮。当用户点击“撤销”按钮时，即可从数据库中删除该令牌。请记住，你可以通过 `Laravel\Sanctum\HasApiTokens` Trait 提供的 `tokens` 关联关系来访问用户的 API 令牌：

```php
// Revoke all tokens...
$user->tokens()->delete();

// Revoke a specific token...
$user->tokens()->where('id', $tokenId)->delete();
```

<a id="testing" name="testing"></a>
## 测试

在测试期间，可以使用 `Sanctum::actingAs` 方法对用户进行身份验证，并指定应授予其令牌哪些权限：

```php tab=Pest
use App\Models\User;
use Laravel\Sanctum\Sanctum;

test('task list can be retrieved', function () {
    Sanctum::actingAs(
        User::factory()->create(),
        ['view-tasks']
    );

    $response = $this->get('/api/task');

    $response->assertOk();
});
```

```php tab=PHPUnit
use App\Models\User;
use Laravel\Sanctum\Sanctum;

public function test_task_list_can_be_retrieved(): void
{
    Sanctum::actingAs(
        User::factory()->create(),
        ['view-tasks']
    );

    $response = $this->get('/api/task');

    $response->assertOk();
}
```

如果你想向令牌授予所有权限，应在提供给 `actingAs` 方法的权限列表中包含 `*`：

```php
Sanctum::actingAs(
    User::factory()->create(),
    ['*']
);
```
