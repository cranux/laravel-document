# Laravel Passport

- [简介](#introduction)
    - [Passport 还是 Sanctum？](#passport-or-sanctum)
- [安装](#installation)
    - [部署 Passport](#deploying-passport)
    - [升级 Passport](#upgrading-passport)
- [配置](#configuration)
    - [令牌有效期](#token-lifetimes)
    - [覆盖默认模型](#overriding-default-models)
    - [覆盖路由](#overriding-routes)
- [授权码模式](#authorization-code-grant)
    - [管理客户端](#managing-clients)
    - [请求令牌](#requesting-tokens)
    - [管理令牌](#managing-tokens)
    - [刷新令牌](#refreshing-tokens)
    - [吊销令牌](#revoking-tokens)
    - [清理令牌](#purging-tokens)
- [带 PKCE 的授权码模式](#code-grant-pkce)
    - [创建客户端](#creating-a-auth-pkce-grant-client)
    - [请求令牌](#requesting-auth-pkce-grant-tokens)
- [设备授权模式](#device-authorization-grant)
    - [创建设备授权模式客户端](#creating-a-device-authorization-grant-client)
    - [请求令牌](#requesting-device-authorization-grant-tokens)
- [密码模式](#password-grant)
    - [创建密码模式客户端](#creating-a-password-grant-client)
    - [请求令牌](#requesting-password-grant-tokens)
    - [请求所有作用域](#requesting-all-scopes)
    - [自定义用户提供者](#customizing-the-user-provider)
    - [自定义用户名字段](#customizing-the-username-field)
    - [自定义密码验证](#customizing-the-password-validation)
- [简化模式](#implicit-grant)
- [客户端凭证模式](#client-credentials-grant)
    - [获取令牌](#retrieving-tokens)
- [个人访问令牌](#personal-access-tokens)
    - [创建个人访问客户端](#creating-a-personal-access-client)
    - [自定义用户提供者](#customizing-the-user-provider-for-pat)
    - [管理个人访问令牌](#managing-personal-access-tokens)
- [保护路由](#protecting-routes)
    - [通过中间件](#via-middleware)
    - [传递访问令牌](#passing-the-access-token)
- [令牌作用域](#token-scopes)
    - [定义作用域](#defining-scopes)
    - [默认作用域](#default-scope)
    - [为令牌分配作用域](#assigning-scopes-to-tokens)
    - [检查作用域](#checking-scopes)
- [SPA 认证](#spa-authentication)
- [事件](#events)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Passport](https://github.com/laravel/passport) 可以在几分钟内为你的 Laravel 应用提供完整的 OAuth2 服务器实现。Passport 基于由 Andy Millington 和 Simon Hamp 维护的 [League OAuth2 server](https://github.com/thephpleague/oauth2-server) 构建。

> [!NOTE]
> 本文档假设你已经熟悉 OAuth2。如果你对 OAuth2 一无所知，在继续之前请先了解 OAuth2 的基本[术语](https://oauth2.thephpleague.com/terminology/)与特性。

<a id="passport-or-sanctum" name="passport-or-sanctum"></a>
### Passport 还是 Sanctum？

在开始之前，你可能希望确定你的应用是更适合使用 Laravel Passport 还是 [Laravel Sanctum](/php/docs/13.x/sanctum)。如果你的应用确实需要支持 OAuth2，那么应该使用 Laravel Passport。

但是，如果你只是想为单页应用（SPA）、移动应用进行认证，或者签发 API 令牌，则应该使用 [Laravel Sanctum](/php/docs/13.x/sanctum)。Laravel Sanctum 不支持 OAuth2，但它提供了更加简洁的 API 认证开发体验。

<a id="installation" name="installation"></a>
## 安装

你可以通过 `install:api` Artisan 命令来安装 Laravel Passport：

```shell
php artisan install:api --passport
```

该命令会发布并运行创建存储 OAuth2 客户端和访问令牌所需数据表的数据库迁移。该命令还会创建生成安全访问令牌所需的加密密钥。

运行 `install:api` 命令后，将 `Laravel\Passport\HasApiTokens` Trait 和 `Laravel\Passport\Contracts\OAuthenticatable` 接口添加到你的 `App\Models\User` 模型中。该 Trait 会为你的模型提供一些辅助方法，使你可以检查已认证用户的令牌和作用域：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Laravel\Passport\Contracts\OAuthenticatable;
use Laravel\Passport\HasApiTokens;

class User extends Authenticatable implements OAuthenticatable
{
    use HasApiTokens, HasFactory, Notifiable;
}
```

最后，在应用的 `config/auth.php` 配置文件中，你应该定义一个 `api` 认证守卫，并将 `driver` 选项设置为 `passport`。这将指示你的应用在认证传入的 API 请求时使用 Passport 的 `TokenGuard`：

```php
'guards' => [
    'web' => [
        'driver' => 'session',
        'provider' => 'users',
    ],

    'api' => [
        'driver' => 'passport',
        'provider' => 'users',
    ],
],
```

<a id="deploying-passport" name="deploying-passport"></a>
### 部署 Passport

首次将 Passport 部署到应用服务器时，你通常需要运行 `passport:keys` 命令。该命令会生成 Passport 签发访问令牌所需的加密密钥。生成的密钥通常不会保存在版本控制中：

```shell
php artisan passport:keys
```

如有必要，你可以定义加载 Passport 密钥的路径。可以使用 `Passport::loadKeysFrom` 方法来实现这一点。通常，应在应用 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用该方法：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::loadKeysFrom(__DIR__.'/../secrets/oauth');
}
```

<a id="loading-keys-from-the-environment" name="loading-keys-from-the-environment"></a>
#### 从环境变量加载密钥

或者，你可以使用 `vendor:publish` Artisan 命令发布 Passport 的配置文件：

```shell
php artisan vendor:publish --tag=passport-config
```

发布配置文件后，你可以通过将应用加密密钥定义为环境变量来加载它们：

```ini
PASSPORT_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----
<private key here>
-----END RSA PRIVATE KEY-----"

PASSPORT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----
<public key here>
-----END PUBLIC KEY-----"
```

<a id="upgrading-passport" name="upgrading-passport"></a>
### 升级 Passport

当升级到 Passport 的新主版本时，务必仔细阅读[升级指南](https://github.com/laravel/passport/blob/master/UPGRADE.md)。

<a id="configuration" name="configuration"></a>
## 配置

<a id="token-lifetimes" name="token-lifetimes"></a>
### 令牌有效期

默认情况下，Passport 签发一年后过期的长期访问令牌。如果你想配置更长或更短的令牌有效期，可以使用 `tokensExpireIn`、`refreshTokensExpireIn` 和 `personalAccessTokensExpireIn` 方法。这些方法应在应用 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用：

```php
use Carbon\CarbonInterval;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::tokensExpireIn(CarbonInterval::days(15));
    Passport::refreshTokensExpireIn(CarbonInterval::days(30));
    Passport::personalAccessTokensExpireIn(CarbonInterval::months(6));
}
```

> [!WARNING]
> Passport 数据库表中的 `expires_at` 列是只读的，仅用于展示目的。在签发令牌时，Passport 会将过期信息存储在签名并加密的令牌中。如果你需要使某个令牌失效，应当[吊销该令牌](#revoking-tokens)。

<a id="overriding-default-models" name="overriding-default-models"></a>
### 覆盖默认模型

你可以自由扩展 Passport 内部使用的模型，只需定义自己的模型并继承对应的 Passport 模型即可：

```php
use Laravel\Passport\Client as PassportClient;

class Client extends PassportClient
{
    // ...
}
```

定义模型后，你可以通过 `Laravel\Passport\Passport` 类指示 Passport 使用你的自定义模型。通常，你应在应用 `App\Providers\AppServiceProvider` 类的 `boot` 方法中告知 Passport 使用你的自定义模型：

```php
use App\Models\Passport\AuthCode;
use App\Models\Passport\Client;
use App\Models\Passport\DeviceCode;
use App\Models\Passport\RefreshToken;
use App\Models\Passport\Token;
use Laravel\Passport\Passport;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::useTokenModel(Token::class);
    Passport::useRefreshTokenModel(RefreshToken::class);
    Passport::useAuthCodeModel(AuthCode::class);
    Passport::useClientModel(Client::class);
    Passport::useDeviceCodeModel(DeviceCode::class);
}
```

<a id="overriding-routes" name="overriding-routes"></a>
### 覆盖路由

有时你可能希望自定义 Passport 定义的路由。为此，你首先需要通过在应用 `AppServiceProvider` 的 `register` 方法中添加 `Passport::ignoreRoutes` 来忽略 Passport 注册的路由：

```php
use Laravel\Passport\Passport;

/**
 * Register any application services.
 */
public function register(): void
{
    Passport::ignoreRoutes();
}
```

然后，你可以将 Passport 在[其路由文件](https://github.com/laravel/passport/blob/master/routes/web.php)中定义的路由复制到应用的 `routes/web.php` 文件中，并根据需要进行修改：

```php
Route::group([
    'as' => 'passport.',
    'prefix' => config('passport.path', 'oauth'),
    'namespace' => '\Laravel\Passport\Http\Controllers',
], function () {
    // Passport routes...
});
```

<a id="authorization-code-grant" name="authorization-code-grant"></a>
## 授权码模式

通过授权码使用 OAuth2 是大多数开发者最为熟悉的 OAuth2 用法。使用授权码时，客户端应用会将用户重定向到你的服务器，用户将在服务器上批准或拒绝向客户端签发访问令牌的请求。

首先，我们需要告知 Passport 如何返回“授权”视图。

授权视图的所有渲染逻辑都可以通过 `Laravel\Passport\Passport` 类上提供的方法进行自定义。通常，你应在应用 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用该方法：

```php
use Inertia\Inertia;
use Laravel\Passport\Passport;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    // By providing a view name...
    Passport::authorizationView('auth.oauth.authorize');

    // By providing a closure...
    Passport::authorizationView(
        fn ($parameters) => Inertia::render('Auth/OAuth/Authorize', [
            'request' => $parameters['request'],
            'authToken' => $parameters['authToken'],
            'client' => $parameters['client'],
            'user' => $parameters['user'],
            'scopes' => $parameters['scopes'],
        ])
    );
}
```

Passport 会自动定义返回该视图的 `/oauth/authorize` 路由。你的 `auth.oauth.authorize` 模板应包含一个向 `passport.authorizations.approve` 路由发起 POST 请求以批准授权的表单，以及一个向 `passport.authorizations.deny` 路由发起 DELETE 请求以拒绝授权的表单。`passport.authorizations.approve` 和 `passport.authorizations.deny` 路由期望接收 `state`、`client_id` 和 `auth_token` 字段。

<a id="managing-clients" name="managing-clients"></a>
### 管理客户端

构建需要与你的应用 API 交互的应用时，开发者需要通过创建“客户端”来向你的应用注册他们的应用。通常，这包括提供其应用的名称以及在用户批准授权请求后你的应用可以重定向到的 URI。

<a id="managing-first-party-clients" name="managing-first-party-clients"></a>
#### 第一方客户端

创建客户端最简单的方法是使用 `passport:client` Artisan 命令。此命令可用于创建第一方客户端或测试 OAuth2 功能。当你运行 `passport:client` 命令时，Passport 会提示你输入有关客户端的更多信息，并为你提供客户端 ID 和密钥（Secret）：

```shell
php artisan passport:client
```

如果你想为客户端允许多个重定向 URI，可以在 `passport:client` 命令提示输入 URI 时使用逗号分隔的列表来指定。任何包含逗号的 URI 都应进行 URI 编码：

```shell
https://third-party-app.com/callback,https://example.com/oauth/redirect
```

<a id="managing-third-party-clients" name="managing-third-party-clients"></a>
#### 第三方客户端

由于你的应用用户无法使用 `passport:client` 命令，你可以使用 `Laravel\Passport\ClientRepository` 类的 `createAuthorizationCodeGrantClient` 方法为指定用户注册客户端：

```php
use App\Models\User;
use Laravel\Passport\ClientRepository;

$user = User::find($userId);

// Creating an OAuth app client that belongs to the given user...
$client = app(ClientRepository::class)->createAuthorizationCodeGrantClient(
    user: $user,
    name: 'Example App',
    redirectUris: ['https://third-party-app.com/callback'],
    confidential: false,
    enableDeviceFlow: true
);

// Retrieving all the OAuth app clients that belong to the user...
$clients = $user->oauthApps()->get();
```

`createAuthorizationCodeGrantClient` 方法返回一个 `Laravel\Passport\Client` 实例。你可以将 `$client->id` 作为客户端 ID、将 `$client->plainSecret` 作为客户端密钥展示给用户。

<a id="requesting-tokens" name="requesting-tokens"></a>
### 请求令牌

<a id="requesting-tokens-redirecting-for-authorization" name="requesting-tokens-redirecting-for-authorization"></a>
#### 重定向以获取授权

创建客户端后，开发者即可使用其客户端 ID 和密钥向你的应用请求授权码和访问令牌。首先，消费方应用应向你应用的 `/oauth/authorize` 路由发起重定向请求，如下所示：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Str;

Route::get('/redirect', function (Request $request) {
    $request->session()->put('state', $state = Str::random(40));

    $query = http_build_query([
        'client_id' => 'your-client-id',
        'redirect_uri' => 'https://third-party-app.com/callback',
        'response_type' => 'code',
        'scope' => 'user:read orders:create',
        'state' => $state,
        // 'prompt' => '', // "none", "consent", or "login"
    ]);

    return redirect('https://passport-app.test/oauth/authorize?'.$query);
});
```

`prompt` 参数可用于指定 Passport 应用的认证行为。

如果 `prompt` 的值为 `none`，且用户尚未在 Passport 应用中通过认证，Passport 将始终抛出认证错误。如果该值为 `consent`，即使先前已向消费方应用授予所有作用域，Passport 也始终会显示授权批准界面。当该值为 `login` 时，即使用户已经存在活跃会话，Passport 应用也始终会提示用户重新登录应用。

如果未提供 `prompt` 值，则仅当用户此前未曾就所请求的作用域授权消费方应用访问时，才会向用户弹出授权提示。

> [!NOTE]
> 请记住，`/oauth/authorize` 路由已由 Passport 定义，你无需手动定义此路由。

<a id="approving-the-request" name="approving-the-request"></a>
#### 批准请求

在收到授权请求时，Passport 会自动根据 `prompt` 参数（如果存在）的值作出响应，并可能向用户显示一个模板，允许用户批准或拒绝该授权请求。如果用户批准了请求，他们将被重定向回消费方应用指定的 `redirect_uri`。该 `redirect_uri` 必须与创建客户端时指定的 `redirect` URL 一致。

有时你可能希望跳过授权提示，例如在授权第一方客户端时。你可以通过[扩展 `Client` 模型](#overriding-default-models)并定义 `skipsAuthorization` 方法来实现。如果 `skipsAuthorization` 返回 `true`，除非消费方应用在重定向获取授权时显式设置了 `prompt` 参数，否则客户端将被自动批准，用户将立即被重定向回 `redirect_uri`：

```php
<?php

namespace App\Models\Passport;

use Illuminate\Contracts\Auth\Authenticatable;
use Laravel\Passport\Client as BaseClient;

class Client extends BaseClient
{
    /**
     * Determine if the client should skip the authorization prompt.
     *
     * @param  \Laravel\Passport\Scope[]  $scopes
     */
    public function skipsAuthorization(Authenticatable $user, array $scopes): bool
    {
        return $this->firstParty();
    }
}
```

<a id="requesting-tokens-converting-authorization-codes-to-access-tokens" name="requesting-tokens-converting-authorization-codes-to-access-tokens"></a>
#### 将授权码转换为访问令牌

如果用户批准了授权请求，他们将被重定向回消费方应用。消费方应首先将 `state` 参数与重定向前存储的值进行比对验证。如果 state 参数匹配，消费方应向你的应用发起 `POST` 请求以获取访问令牌。该请求应包含用户批准授权请求时你的应用所签发的授权码：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

Route::get('/callback', function (Request $request) {
    $state = $request->session()->pull('state');

    throw_unless(
        strlen($state) > 0 && $state === $request->state,
        InvalidArgumentException::class,
        'Invalid state value.'
    );

    $response = Http::asForm()->post('https://passport-app.test/oauth/token', [
        'grant_type' => 'authorization_code',
        'client_id' => 'your-client-id',
        'client_secret' => 'your-client-secret',
        'redirect_uri' => 'https://third-party-app.com/callback',
        'code' => $request->code,
    ]);

    return $response->json();
});
```

该 `/oauth/token` 路由将返回一个包含 `access_token`、`refresh_token` 和 `expires_in` 属性的 JSON 响应。`expires_in` 属性包含访问令牌过期前的秒数。

> [!NOTE]
> 与 `/oauth/authorize` 路由一样，`/oauth/token` 路由也已由 Passport 为你定义，无需手动定义此路由。

<a id="managing-tokens" name="managing-tokens"></a>
### 管理令牌

你可以使用 `Laravel\Passport\HasApiTokens` Trait 的 `tokens` 方法获取用户已授权的令牌。例如，这可用于为用户提供仪表盘，以跟踪他们与第三方应用的连接情况：

```php
use App\Models\User;
use Illuminate\Database\Eloquent\Collection;
use Illuminate\Support\Facades\Date;
use Laravel\Passport\Token;

$user = User::find($userId);

// Retrieving all of the valid tokens for the user...
$tokens = $user->tokens()
    ->where('revoked', false)
    ->where('expires_at', '>', Date::now())
    ->get();

// Retrieving all the user's connections to third-party OAuth app clients...
$connections = $tokens->load('client')
    ->reject(fn (Token $token) => $token->client->firstParty())
    ->groupBy('client_id')
    ->map(fn (Collection $tokens) => [
        'client' => $tokens->first()->client,
        'scopes' => $tokens->pluck('scopes')->flatten()->unique()->values()->all(),
        'tokens_count' => $tokens->count(),
    ])
    ->values();
```

<a id="refreshing-tokens" name="refreshing-tokens"></a>
### 刷新令牌

如果你的应用签发的是短期有效的访问令牌，用户将需要通过签发访问令牌时提供给他们的刷新令牌来刷新访问令牌：

```php
use Illuminate\Support\Facades\Http;

$response = Http::asForm()->post('https://passport-app.test/oauth/token', [
    'grant_type' => 'refresh_token',
    'refresh_token' => 'the-refresh-token',
    'client_id' => 'your-client-id',
    'client_secret' => 'your-client-secret', // Required for confidential clients only...
    'scope' => 'user:read orders:create',
]);

return $response->json();
```

该 `/oauth/token` 路由将返回一个包含 `access_token`、`refresh_token` 和 `expires_in` 属性的 JSON 响应。`expires_in` 属性包含访问令牌过期前的秒数。
<a id="revoking-tokens" name="revoking-tokens"></a>
### 撤销令牌

你可以使用 `Laravel\Passport\Token` 模型上的 `revoke` 方法来撤销令牌。也可以使用 `Laravel\Passport\RefreshToken` 模型上的 `revoke` 方法来撤销令牌的刷新令牌：

```php
use Laravel\Passport\Passport;
use Laravel\Passport\Token;

$token = Passport::token()->find($tokenId);

// Revoke an access token...
$token->revoke();

// Revoke the token's refresh token...
$token->refreshToken?->revoke();

// Revoke all of the user's tokens...
User::find($userId)->tokens()->each(function (Token $token) {
    $token->revoke();
    $token->refreshToken?->revoke();
});
```

<a id="purging-tokens" name="purging-tokens"></a>
### 清理令牌

当令牌已被撤销或过期时，你可能希望将它们从数据库中清理。Passport 自带的 `passport:purge` Artisan 命令可以为你完成这项工作：

```shell
# Purge revoked and expired tokens, auth codes, and device codes...
php artisan passport:purge

# Only purge tokens expired for more than 6 hours...
php artisan passport:purge --expired --hours=6

# Only purge revoked tokens, auth codes, and device codes...
php artisan passport:purge --revoked

# Only purge expired tokens, auth codes, and device codes...
php artisan passport:purge --expired
```

你也可以在应用的 `routes/console.php` 文件中配置一个[调度任务](/php/docs/13.x/scheduling)，以按计划自动清理你的令牌：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('passport:purge')->hourly();
```

<a id="code-grant-pkce" name="code-grant-pkce"></a>
## 带 PKCE 的授权码模式

带“代码交换证明密钥”（PKCE，Proof Key for Code Exchange）的授权码模式是一种用于验证单页应用或移动应用访问你 API 的安全方式。当你无法保证客户端密钥能够被安全保密地存储，或者为了降低授权码被攻击者拦截的风险时，应该使用这种授权模式。在用授权码交换访问令牌时，“代码校验器（code verifier）”和“代码挑战（code challenge）”的组合将替代客户端密钥。

<a id="creating-a-auth-pkce-grant-client" name="creating-a-auth-pkce-grant-client"></a>
### 创建客户端

在你的应用能够通过带 PKCE 的授权码模式签发令牌之前，你需要先创建一个启用了 PKCE 的客户端。你可以使用带 `--public` 选项的 `passport:client` Artisan 命令来创建：

```shell
php artisan passport:client --public
```

<a id="requesting-auth-pkce-grant-tokens" name="requesting-auth-pkce-grant-tokens"></a>
### 请求令牌

<a id="code-verifier-code-challenge" name="code-verifier-code-challenge"></a>
#### 代码校验器与代码挑战

由于这种授权模式不提供客户端密钥，开发者需要生成一对代码校验器（code verifier）和代码挑战（code challenge）来请求令牌。

正如 [RFC 7636 规范](https://tools.ietf.org/html/rfc7636)所定义的那样，代码校验器应是一个长度在 43 到 128 个字符之间的随机字符串，包含字母、数字以及 `"-"`、`"."`、`"_"`、`"~"` 字符。

代码挑战应是一个使用 URL 和文件名安全字符进行 Base64 编码的字符串。应移除末尾的 `'='` 字符，且不应包含换行符、空白字符或其他额外字符。

```php
$encoded = base64_encode(hash('sha256', $codeVerifier, true));

$codeChallenge = strtr(rtrim($encoded, '='), '+/', '-_');
```

<a id="code-grant-pkce-redirecting-for-authorization" name="code-grant-pkce-redirecting-for-authorization"></a>
#### 重定向进行授权

创建客户端后，你可以使用客户端 ID 以及生成的代码校验器和代码挑战，向你的应用请求授权码和访问令牌。首先，使用方应用应向你应用的 `/oauth/authorize` 路由发起重定向请求：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Str;

Route::get('/redirect', function (Request $request) {
    $request->session()->put('state', $state = Str::random(40));

    $request->session()->put(
        'code_verifier', $codeVerifier = Str::random(128)
    );

    $codeChallenge = strtr(rtrim(
        base64_encode(hash('sha256', $codeVerifier, true))
    , '='), '+/', '-_');

    $query = http_build_query([
        'client_id' => 'your-client-id',
        'redirect_uri' => 'https://third-party-app.com/callback',
        'response_type' => 'code',
        'scope' => 'user:read orders:create',
        'state' => $state,
        'code_challenge' => $codeChallenge,
        'code_challenge_method' => 'S256',
        // 'prompt' => '', // "none", "consent", or "login"
    ]);

    return redirect('https://passport-app.test/oauth/authorize?'.$query);
});
```

<a id="code-grant-pkce-converting-authorization-codes-to-access-tokens" name="code-grant-pkce-converting-authorization-codes-to-access-tokens"></a>
#### 将授权码转换为访问令牌

如果用户批准了授权请求，他们将被重定向回使用方应用。与标准的授权码模式一样，使用方应将 `state` 参数与重定向前存储的值进行校验。

如果 state 参数匹配，使用方应向你的应用发送 `POST` 请求以请求访问令牌。该请求应包含用户批准授权请求时由你的应用签发的授权码，以及最初生成的代码校验器：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

Route::get('/callback', function (Request $request) {
    $state = $request->session()->pull('state');

    $codeVerifier = $request->session()->pull('code_verifier');

    throw_unless(
        strlen($state) > 0 && $state === $request->state,
        InvalidArgumentException::class
    );

    $response = Http::asForm()->post('https://passport-app.test/oauth/token', [
        'grant_type' => 'authorization_code',
        'client_id' => 'your-client-id',
        'redirect_uri' => 'https://third-party-app.com/callback',
        'code_verifier' => $codeVerifier,
        'code' => $request->code,
    ]);

    return $response->json();
});
```

<a id="device-authorization-grant" name="device-authorization-grant"></a>
## 设备授权模式

OAuth2 设备授权模式允许无浏览器或输入受限的设备（例如电视和游戏主机）通过交换“设备码”来获取访问令牌。使用设备流时，设备客户端会指示用户使用第二台设备（如电脑或智能手机）连接到你的服务器，并在服务器上输入提供的“用户码”，然后批准或拒绝该访问请求。

在开始之前，我们需要告知 Passport 如何返回“用户码”和“授权”视图。

所有授权视图的渲染逻辑都可以通过 `Laravel\Passport\Passport` 类提供的相应方法进行自定义。通常，你应该在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用这些方法。

```php
use Inertia\Inertia;
use Laravel\Passport\Passport;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    // By providing a view name...
    Passport::deviceUserCodeView('auth.oauth.device.user-code');
    Passport::deviceAuthorizationView('auth.oauth.device.authorize');

    // By providing a closure...
    Passport::deviceUserCodeView(
        fn ($parameters) => Inertia::render('Auth/OAuth/Device/UserCode')
    );

    Passport::deviceAuthorizationView(
        fn ($parameters) => Inertia::render('Auth/OAuth/Device/Authorize', [
            'request' => $parameters['request'],
            'authToken' => $parameters['authToken'],
            'client' => $parameters['client'],
            'user' => $parameters['user'],
            'scopes' => $parameters['scopes'],
        ])
    );

    // ...
}
```

Passport 会自动定义返回这些视图的路由。你的 `auth.oauth.device.user-code` 模板应包含一个向 `passport.device.authorizations.authorize` 路由发送 GET 请求的表单。`passport.device.authorizations.authorize` 路由期望接收一个 `user_code` 查询参数。

你的 `auth.oauth.device.authorize` 模板应包含一个向 `passport.device.authorizations.approve` 路由发送 POST 请求以批准授权的表单，以及一个向 `passport.device.authorizations.deny` 路由发送 DELETE 请求以拒绝授权的表单。`passport.device.authorizations.approve` 和 `passport.device.authorizations.deny` 路由期望接收 `state`、`client_id` 和 `auth_token` 字段。

<a id="creating-a-device-authorization-grant-client" name="creating-a-device-authorization-grant-client"></a>
### 创建设备授权模式客户端

在你的应用能够通过设备授权模式签发令牌之前，你需要先创建一个启用了设备流的客户端。你可以使用带 `--device` 选项的 `passport:client` Artisan 命令来创建。该命令将创建一个启用设备流的第一方客户端，并为你提供客户端 ID 和密钥：

```shell
php artisan passport:client --device
```

此外，你也可以使用 `ClientRepository` 类上的 `createDeviceAuthorizationGrantClient` 方法来注册一个属于指定用户的第三方客户端：

```php
use App\Models\User;
use Laravel\Passport\ClientRepository;

$user = User::find($userId);

$client = app(ClientRepository::class)->createDeviceAuthorizationGrantClient(
    user: $user,
    name: 'Example Device',
    confidential: false,
);
```

<a id="requesting-device-authorization-grant-tokens" name="requesting-device-authorization-grant-tokens"></a>
### 请求令牌

<a id="device-code" name="device-code"></a>
#### 请求设备码

创建客户端后，开发者可以使用其客户端 ID 向你的应用请求设备码。首先，使用方设备应向你应用的 `/oauth/device/code` 路由发送 `POST` 请求以请求设备码：

```php
use Illuminate\Support\Facades\Http;

$response = Http::asForm()->post('https://passport-app.test/oauth/device/code', [
    'client_id' => 'your-client-id',
    'scope' => 'user:read orders:create',
]);

return $response->json();
```

这将返回一个包含 `device_code`、`user_code`、`verification_uri`、`interval` 和 `expires_in` 属性的 JSON 响应。`expires_in` 属性包含设备码过期前的秒数。`interval` 属性包含使用方设备在轮询 `/oauth/token` 路由时应在请求之间等待的秒数，以避免触发限流错误。

> [!NOTE]
> 请记住，`/oauth/device/code` 路由已由 Passport 定义，你无需手动定义该路由。

<a id="user-code" name="user-code"></a>
#### 显示验证 URI 和用户码

获取设备码请求后，使用方设备应指示用户使用另一台设备访问所提供的 `verification_uri` 并输入 `user_code`，以批准授权请求。

<a id="polling-token-request" name="polling-token-request"></a>
#### 轮询令牌请求

由于用户将使用另一台设备来授予（或拒绝）访问权限，使用方设备应轮询你应用的 `/oauth/token` 路由，以确定用户何时对该请求作出了响应。使用方设备应使用请求设备码时在 JSON 响应中提供的最小轮询间隔 `interval`，以避免触发限流错误：

```php
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Sleep;

$interval = 5;

do {
    Sleep::for($interval)->seconds();

    $response = Http::asForm()->post('https://passport-app.test/oauth/token', [
        'grant_type' => 'urn:ietf:params:oauth:grant-type:device_code',
        'client_id' => 'your-client-id',
        'client_secret' => 'your-client-secret', // Required for confidential clients only...
        'device_code' => 'the-device-code',
    ]);

    if ($response->json('error') === 'slow_down') {
        $interval += 5;
    }
} while (in_array($response->json('error'), ['authorization_pending', 'slow_down']));

return $response->json();
```

如果用户批准了授权请求，这将返回一个包含 `access_token`、`refresh_token` 和 `expires_in` 属性的 JSON 响应。`expires_in` 属性包含访问令牌过期前的秒数。

<a id="password-grant" name="password-grant"></a>
## 密码模式

> [!WARNING]
> 我们不再建议使用密码模式令牌。相反，你应该选择 [OAuth2 Server 当前推荐的授权类型](https://oauth2.thephpleague.com/authorization-server/which-grant/)。

OAuth2 密码模式允许你的其他第一方客户端（例如移动应用）使用邮箱地址 / 用户名和密码来获取访问令牌。这使你能够安全地向第一方客户端签发访问令牌，而无需用户经历完整的 OAuth2 授权码重定向流程。

要启用密码模式，请在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用 `enablePasswordGrant` 方法：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::enablePasswordGrant();
}
```

<a id="creating-a-password-grant-client" name="creating-a-password-grant-client"></a>
### 创建密码模式客户端

在你的应用能够通过密码模式签发令牌之前，你需要先创建一个密码模式客户端。你可以使用带 `--password` 选项的 `passport:client` Artisan 命令来创建。

```shell
php artisan passport:client --password
```

<a id="requesting-password-grant-tokens" name="requesting-password-grant-tokens"></a>
### 请求令牌

启用该授权模式并创建密码模式客户端后，你可以通过向 `/oauth/token` 路由发送包含用户邮箱地址和密码的 `POST` 请求来请求访问令牌。请记住，此路由已由 Passport 注册，因此无需手动定义。如果请求成功，你将从服务器返回的 JSON 响应中收到 `access_token` 和 `refresh_token`：

```php
use Illuminate\Support\Facades\Http;

$response = Http::asForm()->post('https://passport-app.test/oauth/token', [
    'grant_type' => 'password',
    'client_id' => 'your-client-id',
    'client_secret' => 'your-client-secret', // Required for confidential clients only...
    'username' => 'taylor@laravel.com',
    'password' => 'my-password',
    'scope' => 'user:read orders:create',
]);

return $response->json();
```

> [!NOTE]
> 请记住，访问令牌默认是长期有效的。不过，如果需要的话，你可以自由[配置访问令牌的最大有效期](#configuration)。

<a id="requesting-all-scopes" name="requesting-all-scopes"></a>
### 请求所有作用域

在使用密码模式或客户端凭证模式时，你可能希望为令牌授予应用支持的所有作用域。你可以通过请求 `*` 作用域来实现这一点。如果你请求了 `*` 作用域，令牌实例上的 `can` 方法将始终返回 `true`。该作用域只能分配给使用 `password` 或 `client_credentials` 模式签发的令牌：

```php
use Illuminate\Support\Facades\Http;

$response = Http::asForm()->post('https://passport-app.test/oauth/token', [
    'grant_type' => 'password',
    'client_id' => 'your-client-id',
    'client_secret' => 'your-client-secret', // Required for confidential clients only...
    'username' => 'taylor@laravel.com',
    'password' => 'my-password',
    'scope' => '*',
]);
```

<a id="customizing-the-user-provider" name="customizing-the-user-provider"></a>
### 自定义用户提供者

如果你的应用使用了多个[身份验证用户提供者](/php/docs/13.x/authentication#introduction)，你可以在通过 `artisan passport:client --password` 命令创建客户端时提供 `--provider` 选项，来指定密码模式客户端使用的用户提供者。指定的提供者名称应与你应用的 `config/auth.php` 配置文件中定义的有效提供者相匹配。然后，你可以[使用中间件保护你的路由](#multiple-authentication-guards)，以确保只有来自该守卫指定提供者的用户才能获得授权。

<a id="customizing-the-username-field" name="customizing-the-username-field"></a>
### 自定义用户名字段

使用密码模式进行身份验证时，Passport 会使用可认证模型的 `email` 属性作为“用户名”。不过，你可以通过在模型上定义 `findForPassport` 方法来自定义此行为：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Laravel\Passport\Bridge\Client;
use Laravel\Passport\Contracts\OAuthenticatable;
use Laravel\Passport\HasApiTokens;

class User extends Authenticatable implements OAuthenticatable
{
    use HasApiTokens, Notifiable;

    /**
     * Find the user instance for the given username.
     */
    public function findForPassport(string $username, Client $client): User
    {
        return $this->where('username', $username)->first();
    }
}
```

<a id="customizing-the-password-validation" name="customizing-the-password-validation"></a>
### 自定义密码验证

使用密码模式进行身份验证时，Passport 会使用模型的 `password` 属性来验证给定的密码。如果你的模型没有 `password` 属性，或者你希望自定义密码验证逻辑，可以在模型上定义 `validateForPassportPasswordGrant` 方法：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Illuminate\Support\Facades\Hash;
use Laravel\Passport\Contracts\OAuthenticatable;
use Laravel\Passport\HasApiTokens;

class User extends Authenticatable implements OAuthenticatable
{
    use HasApiTokens, Notifiable;

    /**
     * Validate the password of the user for the Passport password grant.
     */
    public function validateForPassportPasswordGrant(string $password): bool
    {
        return Hash::check($password, $this->password);
    }
}
```

<a id="implicit-grant" name="implicit-grant"></a>
## 隐式模式

> [!WARNING]
> 我们不再建议使用隐式模式令牌。相反，你应该选择 [OAuth2 Server 当前推荐的授权类型](https://oauth2.thephpleague.com/authorization-server/which-grant/)。

隐式模式与授权码模式类似；不过，令牌会直接返回给客户端，而无需交换授权码。这种授权模式最常用于无法安全存储客户端凭证的 JavaScript 或移动应用。要启用此模式，请在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用 `enableImplicitGrant` 方法：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::enableImplicitGrant();
}
```

在你的应用能够通过隐式模式签发令牌之前，你需要先创建一个隐式模式客户端。你可以使用带 `--implicit` 选项的 `passport:client` Artisan 命令来创建。

```shell
php artisan passport:client --implicit
```

启用该授权模式并创建隐式客户端后，开发者可以使用其客户端 ID 向你的应用请求访问令牌。使用方应用应按如下方式向你应用的 `/oauth/authorize` 路由发起重定向请求：

```php
use Illuminate\Http\Request;

Route::get('/redirect', function (Request $request) {
    $request->session()->put('state', $state = Str::random(40));

    $query = http_build_query([
        'client_id' => 'your-client-id',
        'redirect_uri' => 'https://third-party-app.com/callback',
        'response_type' => 'token',
        'scope' => 'user:read orders:create',
        'state' => $state,
        // 'prompt' => '', // "none", "consent", or "login"
    ]);

    return redirect('https://passport-app.test/oauth/authorize?'.$query);
});
```

> [!NOTE]
> 请记住，`/oauth/authorize` 路由已由 Passport 定义，你无需手动定义该路由。

<a id="client-credentials-grant" name="client-credentials-grant"></a>
## 客户端凭证模式

客户端凭证模式适用于机器对机器的身份验证。例如，你可能会在通过 API 执行维护任务的调度任务中使用此模式。

在你的应用能够通过客户端凭证模式签发令牌之前，你需要先创建一个客户端凭证模式客户端。你可以使用 `passport:client` Artisan 命令的 `--client` 选项来创建：

```shell
php artisan passport:client --client
```

接下来，将 `Laravel\Passport\Http\Middleware\EnsureClientIsResourceOwner` 中间件分配给路由：

```php
use Laravel\Passport\Http\Middleware\EnsureClientIsResourceOwner;

Route::get('/orders', function (Request $request) {
    // Access token is valid and the client is resource owner...
})->middleware(EnsureClientIsResourceOwner::class);
```

要将路由的访问限制为特定的作用域，你可以向 `using` 方法提供所需作用域的列表：

```php
Route::get('/orders', function (Request $request) {
    // Access token is valid, the client is resource owner, and has both "servers:read" and "servers:create" scopes...
})->middleware(EnsureClientIsResourceOwner::using('servers:read', 'servers:create'));
```

> [!WARNING]
> 对于客户端凭证令牌，[底层 OAuth2 服务器](https://oauth2.thephpleague.com/database-setup/#:~:text=Please%20note%20that,the%20bearer%20token.)会将令牌的 `sub` 声明设置为客户端的标识符。默认情况下，Passport 对客户端使用 UUID，因此不会与用户的整型主键冲突。但是，如果你将 `Passport::$clientUuids` 设置为 `false`，客户端凭证令牌可能会意外解析出 ID 与客户端 ID 相同的用户。在这种情况下，使用此中间件无法保证传入的令牌一定是客户端凭证令牌。

<a id="retrieving-tokens" name="retrieving-tokens"></a>
### 获取令牌

要使用此授权类型获取令牌，请向 `oauth/token` 端点发起请求：

```php
use Illuminate\Support\Facades\Http;

$response = Http::asForm()->post('https://passport-app.test/oauth/token', [
    'grant_type' => 'client_credentials',
    'client_id' => 'your-client-id',
    'client_secret' => 'your-client-secret',
    'scope' => 'servers:read servers:create',
]);

return $response->json()['access_token'];
```

<a id="personal-access-tokens" name="personal-access-tokens"></a>
## 个人访问令牌

有时，你的用户可能希望在不经过典型授权码重定向流程的情况下为自己签发访问令牌。允许用户通过应用的用户界面为自己签发令牌，不仅有助于用户测试你的 API，通常也可作为一种更简单的访问令牌签发方式。

> [!NOTE]
> 如果你的应用使用 Passport 主要是为了签发个人访问令牌，请考虑使用 [Laravel Sanctum](/php/docs/13.x/sanctum)，它是 Laravel 用于签发 API 访问令牌的轻量级第一方库。
<a id="creating-a-personal-access-client" name="creating-a-personal-access-client"></a>
### 创建个人访问客户端

在你的应用能够签发个人访问令牌之前，你需要先创建一个个人访问客户端。你可以通过带 `--personal` 选项执行 `passport:client` Artisan 命令来完成此操作。如果你已经运行过 `passport:install` 命令，则无需再运行此命令：

```shell
php artisan passport:client --personal
```

<a id="customizing-the-user-provider-for-pat" name="customizing-the-user-provider-for-pat"></a>
### 自定义用户提供者

如果你的应用使用了多个[认证用户提供者](/php/docs/13.x/authentication#introduction)，你可以在通过 `artisan passport:client --personal` 命令创建客户端时，提供 `--provider` 选项来指定个人访问授权客户端所使用的用户提供者。给定的提供者名称应与你应用的 `config/auth.php` 配置文件中定义的有效提供者相匹配。然后，你可以[使用中间件保护你的路由](#multiple-authentication-guards)，以确保只有来自该守卫指定提供者的用户才能获得授权。

<a id="managing-personal-access-tokens" name="managing-personal-access-tokens"></a>
### 管理个人访问令牌

一旦你创建了个人访问客户端，就可以使用 `App\Models\User` 模型实例上的 `createToken` 方法为给定用户签发令牌。`createToken` 方法接受令牌名称作为第一个参数，以及可选的[作用域](#token-scopes)数组作为第二个参数：

```php
use App\Models\User;
use Illuminate\Support\Facades\Date;
use Laravel\Passport\Token;

$user = User::find($userId);

// Creating a token without scopes...
$token = $user->createToken('My Token')->accessToken;

// Creating a token with scopes...
$token = $user->createToken('My Token', ['user:read', 'orders:create'])->accessToken;

// Creating a token with all scopes...
$token = $user->createToken('My Token', ['*'])->accessToken;

// Retrieving all the valid personal access tokens that belong to the user...
$tokens = $user->tokens()
    ->with('client')
    ->where('revoked', false)
    ->where('expires_at', '>', Date::now())
    ->get()
    ->filter(fn (Token $token) => $token->client->hasGrantType('personal_access'));
```

<a id="protecting-routes" name="protecting-routes"></a>
## 保护路由

<a id="via-middleware" name="via-middleware"></a>
### 通过中间件

Passport 包含一个[认证守卫](/php/docs/13.x/authentication#adding-custom-guards)，用于验证传入请求上的访问令牌。一旦你配置了 `api` 守卫使用 `passport` 驱动，你只需在任何需要有效访问令牌的路由上指定 `auth:api` 中间件即可：

```php
Route::get('/user', function () {
    // Only API authenticated users may access this route...
})->middleware('auth:api');
```

> [!WARNING]
> 如果你正在使用[客户端凭证授权](#client-credentials-grant)，则应当使用 [`Laravel\Passport\Http\Middleware\EnsureClientIsResourceOwner` 中间件](#client-credentials-grant)来保护你的路由，而不是 `auth:api` 中间件。

<a id="multiple-authentication-guards" name="multiple-authentication-guards"></a>
#### 多认证守卫

如果你的应用需要认证不同类型的用户（它们可能使用完全不同的 Eloquent 模型），你很可能需要为应用中的每种用户提供者类型定义一个守卫配置。这使你可以保护针对特定用户提供者的请求。例如，在 `config/auth.php` 配置文件中有如下守卫配置：

```php
'guards' => [
    'api' => [
        'driver' => 'passport',
        'provider' => 'users',
    ],

    'api-customers' => [
        'driver' => 'passport',
        'provider' => 'customers',
    ],
],
```

以下路由将利用 `api-customers` 守卫（该守卫使用 `customers` 用户提供者）来认证传入请求：

```php
Route::get('/customer', function () {
    // ...
})->middleware('auth:api-customers');
```

> [!NOTE]
> 有关在 Passport 中使用多个用户提供者的更多信息，请参阅[个人访问令牌文档](#customizing-the-user-provider-for-pat)和[密码授权文档](#customizing-the-user-provider)。

<a id="passing-the-access-token" name="passing-the-access-token"></a>
### 传递访问令牌

当调用受 Passport 保护的路由时，你的应用的 API 使用方应在请求的 `Authorization` 请求头中将其访问令牌指定为 `Bearer` 令牌。例如，使用 `Http` 门面时：

```php
use Illuminate\Support\Facades\Http;

$response = Http::withHeaders([
    'Accept' => 'application/json',
    'Authorization' => "Bearer $accessToken",
])->get('https://passport-app.test/api/user');

return $response->json();
```

<a id="token-scopes" name="token-scopes"></a>
## 令牌作用域

作用域允许你的 API 客户端在请求访问账户的授权时，请求一组特定的权限。例如，如果你正在构建一个电子商务应用，并非所有 API 使用方都需要下单能力。相反，你可以只允许使用方请求访问订单发货状态的授权。换句话说，作用域允许你的应用用户限制第三方应用代表他们执行的操作。

<a id="defining-scopes" name="defining-scopes"></a>
### 定义作用域

你可以在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中使用 `Passport::tokensCan` 方法来定义你的 API 的作用域。`tokensCan` 方法接受一个包含作用域名称和作用域描述的数组。作用域描述可以是你希望的任意内容，并且会显示在授权确认页面上供用户查看：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::tokensCan([
        'user:read' => 'Retrieve the user info',
        'orders:create' => 'Place orders',
        'orders:read:status' => 'Check order status',
    ]);
}
```

<a id="default-scope" name="default-scope"></a>
### 默认作用域

如果客户端没有请求任何特定作用域，你可以使用 `defaultScopes` 方法配置 Passport 服务器为令牌附加默认作用域。通常，你应在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用此方法：

```php
use Laravel\Passport\Passport;

Passport::tokensCan([
    'user:read' => 'Retrieve the user info',
    'orders:create' => 'Place orders',
    'orders:read:status' => 'Check order status',
]);

Passport::defaultScopes([
    'user:read',
    'orders:create',
]);
```

<a id="assigning-scopes-to-tokens" name="assigning-scopes-to-tokens"></a>
### 为令牌分配作用域

<a id="when-requesting-authorization-codes" name="when-requesting-authorization-codes"></a>
#### 请求授权码时

当使用授权码授权请求访问令牌时，使用方应将所需的作用域指定为 `scope` 查询字符串参数。`scope` 参数应为空格分隔的作用域列表：

```php
Route::get('/redirect', function () {
    $query = http_build_query([
        'client_id' => 'your-client-id',
        'redirect_uri' => 'https://third-party-app.com/callback',
        'response_type' => 'code',
        'scope' => 'user:read orders:create',
    ]);

    return redirect('https://passport-app.test/oauth/authorize?'.$query);
});
```

<a id="when-issuing-personal-access-tokens" name="when-issuing-personal-access-tokens"></a>
#### 签发个人访问令牌时

如果你正在使用 `App\Models\User` 模型的 `createToken` 方法签发个人访问令牌，可以将所需作用域的数组作为第二个参数传递给该方法：

```php
$token = $user->createToken('My Token', ['orders:create'])->accessToken;
```

<a id="checking-scopes" name="checking-scopes"></a>
### 检查作用域

Passport 包含两个中间件，可用于验证传入请求是否通过已授予给定作用域的令牌进行了认证。

<a id="check-for-all-scopes" name="check-for-all-scopes"></a>
#### 检查所有作用域

`Laravel\Passport\Http\Middleware\CheckToken` 中间件可以分配给路由，以验证传入请求的访问令牌是否拥有列出的所有作用域：

```php
use Laravel\Passport\Http\Middleware\CheckToken;

Route::get('/orders', function () {
    // Access token has both "orders:read" and "orders:create" scopes...
})->middleware(['auth:api', CheckToken::using('orders:read', 'orders:create')]);
```

<a id="check-for-any-scopes" name="check-for-any-scopes"></a>
#### 检查任意作用域

`Laravel\Passport\Http\Middleware\CheckTokenForAnyScope` 中间件可以分配给路由，以验证传入请求的访问令牌是否拥有所列作用域中的 *至少一个*：

```php
use Laravel\Passport\Http\Middleware\CheckTokenForAnyScope;

Route::get('/orders', function () {
    // Access token has either "orders:read" or "orders:create" scope...
})->middleware(['auth:api', CheckTokenForAnyScope::using('orders:read', 'orders:create')]);
```

<a id="scope-attributes" name="scope-attributes"></a>
#### 作用域属性

如果你的应用使用了[控制器中间件属性（Attribute）](/php/docs/13.x/controllers#middleware-attributes)，你可以使用 `Laravel\Passport\Attributes\AuthorizeToken` 属性作为 Passport 作用域中间件的便捷简写：

```php
<?php

namespace App\Http\Controllers;

use Laravel\Passport\Attributes\AuthorizeToken;

#[AuthorizeToken('orders:read')]
#[AuthorizeToken('orders:create', only: ['store'])]
class OrderController
{
    #[AuthorizeToken(['orders:read', 'orders:create'], anyScope: true)]
    public function index()
    {
        // Access token has either "orders:read" or "orders:create" scope...
    }

    public function store()
    {
        // Access token has both "orders:read" and "orders:create" scopes...
    }
}
```

默认情况下，`AuthorizeToken` 属性要求令牌具备所有给定的作用域。如果你传入 `anyScope: true`，则当令牌拥有给定作用域中的至少一个时，请求即会获得授权。

<a id="checking-scopes-on-a-token-instance" name="checking-scopes-on-a-token-instance"></a>
#### 在令牌实例上检查作用域

当通过访问令牌认证的请求进入你的应用后，你仍然可以使用已认证 `App\Models\User` 实例上的 `tokenCan` 方法来检查令牌是否拥有给定的作用域：

```php
use Illuminate\Http\Request;

Route::get('/orders', function (Request $request) {
    if ($request->user()->tokenCan('orders:create')) {
        // ...
    }
});
```

<a id="additional-scope-methods" name="additional-scope-methods"></a>
#### 其他作用域方法

`scopeIds` 方法将返回所有已定义 ID / 名称的数组：

```php
use Laravel\Passport\Passport;

Passport::scopeIds();
```

`scopes` 方法将以 `Laravel\Passport\Scope` 实例数组的形式返回所有已定义的作用域：

```php
Passport::scopes();
```

`scopesFor` 方法将返回与给定 ID / 名称匹配的 `Laravel\Passport\Scope` 实例数组：

```php
Passport::scopesFor(['user:read', 'orders:create']);
```

你可以使用 `hasScope` 方法判断给定作用域是否已定义：

```php
Passport::hasScope('orders:create');
```

<a id="spa-authentication" name="spa-authentication"></a>
## SPA 认证

在构建 API 时，能够从你自己的 JavaScript 应用中消费该 API 会非常有用。这种 API 开发方式允许你自己的应用使用你向外界开放的同一个 API。同一个 API 可以被你的 Web 应用、移动应用、第三方应用以及你在各类包管理器上发布的任何 SDK 共同消费。

通常情况下，如果你想从 JavaScript 应用中消费自己的 API，你需要手动将访问令牌发送给应用，并在每次向应用发起请求时携带该令牌。不过，Passport 内置了一个中间件可以为你处理这一过程。你只需在应用的 `bootstrap/app.php` 文件中，将 `CreateFreshApiToken` 中间件追加到 `web` 中间件组即可：

```php
use Laravel\Passport\Http\Middleware\CreateFreshApiToken;

->withMiddleware(function (Middleware $middleware): void {
    $middleware->web(append: [
        CreateFreshApiToken::class,
    ]);
})
```

> [!WARNING]
> 你应确保 `CreateFreshApiToken` 中间件是你中间件栈中列出的最后一个中间件。

该中间件会在你的传出响应中附加一个 `laravel_token` Cookie。此 Cookie 包含一个加密的 JWT，Passport 将使用它来认证来自你 JavaScript 应用的 API 请求。该 JWT 的生命周期等于你的 `session.lifetime` 配置值。现在，由于浏览器会在所有后续请求中自动发送该 Cookie，你可以直接向应用的 API 发起请求，而无需显式传递访问令牌：

```js
axios.get('/api/user')
    .then(response => {
        console.log(response.data);
    });
```

<a id="customizing-the-cookie-name" name="customizing-the-cookie-name"></a>
#### 自定义 Cookie 名称

如有需要，你可以使用 `Passport::cookie` 方法自定义 `laravel_token` Cookie 的名称。通常，你应在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用此方法：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::cookie('custom_name');
}
```

<a id="csrf-protection" name="csrf-protection"></a>
#### CSRF 保护

使用这种认证方式时，你需要确保请求中包含有效的 CSRF 令牌请求头。骨架应用及所有入门套件自带的默认 Laravel JavaScript 脚手架中包含了一个 [Axios](https://github.com/axios/axios) 实例，它会自动使用加密的 `XSRF-TOKEN` Cookie 值在同源请求中发送 `X-XSRF-TOKEN` 请求头。

> [!NOTE]
> 如果你选择发送 `X-CSRF-TOKEN` 请求头而不是 `X-XSRF-TOKEN`，则需要使用 `csrf_token()` 提供的未加密令牌。

<a id="events" name="events"></a>
## 事件

Passport 会在签发访问令牌和刷新令牌时触发事件。你可以[监听这些事件](/php/docs/13.x/events)，以清理或吊销数据库中的其他访问令牌：

<div class="overflow-auto">

| 事件名称                                      |
| --------------------------------------------- |
| `Laravel\Passport\Events\AccessTokenCreated`  |
| `Laravel\Passport\Events\AccessTokenRevoked`  |
| `Laravel\Passport\Events\RefreshTokenCreated` |

</div>

<a id="testing" name="testing"></a>
## 测试

Passport 的 `actingAs` 方法可用于指定当前已认证的用户及其作用域。传给 `actingAs` 方法的第一个参数是用户实例，第二个参数是应授予该用户令牌的作用域数组：

```php tab=Pest
use App\Models\User;
use Laravel\Passport\Passport;

test('orders can be created', function () {
    Passport::actingAs(
        User::factory()->create(),
        ['orders:create']
    );

    $response = $this->post('/api/orders');

    $response->assertStatus(201);
});
```

```php tab=PHPUnit
use App\Models\User;
use Laravel\Passport\Passport;

public function test_orders_can_be_created(): void
{
    Passport::actingAs(
        User::factory()->create(),
        ['orders:create']
    );

    $response = $this->post('/api/orders');

    $response->assertStatus(201);
}
```

Passport 的 `actingAsClient` 方法可用于指定当前已认证的客户端及其作用域。传给 `actingAsClient` 方法的第一个参数是客户端实例，第二个参数是应授予该客户端令牌的作用域数组：

```php tab=Pest
use Laravel\Passport\Client;
use Laravel\Passport\Passport;

test('servers can be retrieved', function () {
    Passport::actingAsClient(
        Client::factory()->create(),
        ['servers:read']
    );

    $response = $this->get('/api/servers');

    $response->assertStatus(200);
});
```

```php tab=PHPUnit
use Laravel\Passport\Client;
use Laravel\Passport\Passport;

public function test_servers_can_be_retrieved(): void
{
    Passport::actingAsClient(
        Client::factory()->create(),
        ['servers:read']
    );

    $response = $this->get('/api/servers');

    $response->assertStatus(200);
}
```
