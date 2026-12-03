# 重置密码

- [简介](#introduction)
    - [配置](#configuration)
    - [驱动前提条件](#driver-prerequisites)
    - [模型准备](#model-preparation)
    - [配置受信任的主机](#configuring-trusted-hosts)
- [路由](#routing)
    - [请求密码重置链接](#requesting-the-password-reset-link)
    - [重置密码](#resetting-the-password)
- [删除过期令牌](#deleting-expired-tokens)
- [自定义](#password-customization)

<a id="introduction" name="introduction"></a>
## 简介

大多数 Web 应用程序都会为用户提供重置忘记密码的功能。Laravel 没有强迫你在每个创建的应用中手动重新实现这一功能，而是提供了便捷的服务来发送密码重置链接并安全地重置密码。

> [!NOTE]
> 想要快速上手吗？可以在全新的 Laravel 应用中安装 Laravel [应用入门套件](/php/docs/13.x/starter-kits)。Laravel 的入门套件会为你搭建整个身份验证系统脚手架，包括重置忘记的密码。

<a id="configuration" name="configuration"></a>
### 配置

应用的密码重置配置文件存储在 `config/auth.php` 中。请务必查看该文件中提供的可用选项。默认情况下，Laravel 配置为使用 `database` 密码重置驱动。

密码重置的 `driver` 配置选项定义了密码重置数据的存储位置。Laravel 包含两种驱动：

<div class="content-list" markdown="1">

- `database` - 密码重置数据存储在关系型数据库中。
- `cache` - 密码重置数据存储在你的某一个基于缓存的存储中。

</div>

<a id="driver-prerequisites" name="driver-prerequisites"></a>
### 驱动前提条件

<a id="database" name="database"></a>
#### 数据库

使用默认的 `database` 驱动时，必须创建一个数据表来存储应用的密码重置令牌。通常，这已包含在 Laravel 默认的 `0001_01_01_000000_create_users_table.php` 数据库迁移中。

<a id="cache" name="cache"></a>
#### 缓存

Laravel 还提供了一个可用于处理密码重置的缓存驱动，它不需要专用的数据库表。缓存条目以用户邮箱地址的 SHA-256 哈希值作为键：

```php
'passwords' => [
    'users' => [
        'driver' => 'cache',
        'provider' => 'users',
        'store' => 'passwords', // Optional...
        'expire' => 60,
        'throttle' => 60,
    ],
],
```

为了防止调用 `artisan cache:clear` 时清空密码重置数据，你可以选择通过 `store` 配置键指定一个独立的缓存存储。该值应对应于你在 `config/cache.php` 中配置的存储。

<a id="model-preparation" name="model-preparation"></a>
### 模型准备

在使用 Laravel 的密码重置功能之前，你的应用的 `App\Models\User` 模型必须使用 `Illuminate\Notifications\Notifiable` Trait。通常，新建 Laravel 应用时默认创建的 `App\Models\User` 模型已经包含了此 Trait。

接下来，确认你的 `App\Models\User` 模型实现了 `Illuminate\Contracts\Auth\CanResetPassword` 契约。框架自带的 `App\Models\User` 模型已经实现了该接口，并使用了 `Illuminate\Auth\Passwords\CanResetPassword` Trait 来包含实现该接口所需的方法。

<a id="configuring-trusted-hosts" name="configuring-trusted-hosts"></a>
### 配置受信任的主机

默认情况下，无论 HTTP 请求的 `Host` 请求头内容是什么，Laravel 都会响应接收到的所有请求。此外，在 Web 请求期间生成指向应用的绝对 URL 时，也会使用 `Host` 请求头的值。

通常，你应该配置你的 Web 服务器（例如 Nginx 或 Apache），使其仅向你的应用发送匹配给定主机名的请求。但是，如果你无法直接自定义 Web 服务器，并且需要指示 Laravel 仅响应特定主机名，可以在应用的 `bootstrap/app.php` 文件中使用 `trustHosts` 中间件方法来实现。当你的应用提供密码重置功能时，这一点尤为重要。

要了解有关此中间件方法的更多信息，请参阅 [TrustHosts 中间件文档](/php/docs/13.x/requests#configuring-trusted-hosts)。

<a id="routing" name="routing"></a>
## 路由

为了正确实现允许用户重置密码的支持，我们需要定义几个路由。首先，我们需要一对路由来处理允许用户通过其邮箱地址请求密码重置链接。其次，我们需要一对路由来处理当用户访问发送到其邮箱的密码重置链接并填写密码重置表单后，实际执行密码重置的操作。

<a id="requesting-the-password-reset-link" name="requesting-the-password-reset-link"></a>
### 请求密码重置链接

<a id="the-password-reset-link-request-form" name="the-password-reset-link-request-form"></a>
#### 密码重置链接请求表单

首先，我们将定义请求密码重置链接所需的路由。作为开始，我们定义一个返回包含密码重置链接请求表单视图的路由：

```php
Route::get('/forgot-password', function () {
    return view('auth.forgot-password');
})->middleware('guest')->name('password.request');
```

该路由返回的视图应包含一个带有 `email` 字段的表单，允许用户为给定的邮箱地址请求密码重置链接。

<a id="password-reset-link-handling-the-form-submission" name="password-reset-link-handling-the-form-submission"></a>
#### 处理表单提交

接下来，我们将定义一个处理来自“忘记密码”视图的表单提交请求的路由。该路由将负责验证邮箱地址并将密码重置请求发送给相应的用户：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Password;

Route::post('/forgot-password', function (Request $request) {
    $request->validate(['email' => 'required|email']);

    $status = Password::sendResetLink(
        $request->only('email')
    );

    return $status === Password::ResetLinkSent
        ? back()->with(['status' => __($status)])
        : back()->withErrors(['email' => __($status)]);
})->middleware('guest')->name('password.email');
```

在继续之前，让我们更详细地研究一下这个路由。首先，验证请求的 `email` 属性。接下来，我们将使用 Laravel 内置的“密码代理”（通过 `Password` 门面）向用户发送密码重置链接。密码代理将负责根据给定字段（在本例中为邮箱地址）检索用户，并通过 Laravel 内置的[通知系统](/php/docs/13.x/notifications)向用户发送密码重置链接。

`sendResetLink` 方法返回一个“状态”标识符（slug）。可以使用 Laravel 的[本地化](/php/docs/13.x/localization)辅助函数翻译该状态，以便向用户显示关于其请求状态的友好消息。密码重置状态的翻译由应用的 `lang/{lang}/passwords.php` 语言文件决定。状态标识符的每一个可能值都在 `passwords` 语言文件中有一个对应的条目。

> [!NOTE]
> 默认情况下，Laravel 应用骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令发布它们。

你可能会好奇，在调用 `Password` 门面的 `sendResetLink` 方法时，Laravel 是如何知道如何从应用数据库中检索用户记录的。Laravel 密码代理利用身份验证系统的“用户提供者（user providers）”来检索数据库记录。密码代理使用的用户提供者在 `config/auth.php` 配置文件的 `passwords` 配置数组中配置。要了解有关编写自定义用户提供者的更多信息，请参阅[身份验证文档](/php/docs/13.x/authentication#adding-custom-user-providers)。

> [!NOTE]
> 手动实现密码重置时，需要自行定义视图和路由的内容。如果你希望脚手架包含所有必要的身份验证和验证逻辑，请查看 [Laravel 应用入门套件](/php/docs/13.x/starter-kits)。

<a id="resetting-the-password" name="resetting-the-password"></a>
### 重置密码

<a id="the-password-reset-form" name="the-password-reset-form"></a>
#### 密码重置表单

接下来，我们将定义在用户点击发送到其邮箱的密码重置链接并提供新密码后，实际重置密码所需的路由。首先，让我们定义用于显示密码重置表单的路由，该表单会在用户点击重置密码链接时显示。此路由将接收一个 `token` 参数，我们稍后将使用它来验证密码重置请求：

```php
Route::get('/reset-password/{token}', function (string $token) {
    return view('auth.reset-password', ['token' => $token]);
})->middleware('guest')->name('password.reset');
```

该路由返回的视图应显示一个表单，其中包含 `email` 字段、`password` 字段、`password_confirmation` 字段以及一个隐藏的 `token` 字段，该隐藏字段应包含路由接收到的秘密 `$token` 的值。

<a id="password-reset-handling-the-form-submission" name="password-reset-handling-the-form-submission"></a>
#### 处理表单提交

当然，我们还需要定义一个路由来实际处理密码重置表单的提交。该路由将负责验证传入的请求并更新数据库中的用户密码：

```php
use App\Models\User;
use Illuminate\Auth\Events\PasswordReset;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Password;
use Illuminate\Support\Str;

Route::post('/reset-password', function (Request $request) {
    $request->validate([
        'token' => 'required',
        'email' => 'required|email',
        'password' => 'required|min:8|confirmed',
    ]);

    $status = Password::reset(
        $request->only('email', 'password', 'password_confirmation', 'token'),
        function (User $user, string $password) {
            $user->forceFill([
                'password' => Hash::make($password)
            ])->setRememberToken(Str::random(60));

            $user->save();

            event(new PasswordReset($user));
        }
    );

    return $status === Password::PasswordReset
        ? redirect()->route('login')->with('status', __($status))
        : back()->withErrors(['email' => [__($status)]]);
})->middleware('guest')->name('password.update');
```

在继续之前，让我们更详细地研究一下这个路由。首先，验证请求的 `token`、`email` 和 `password` 属性。接下来，我们将使用 Laravel 内置的“密码代理”（通过 `Password` 门面）来验证密码重置请求凭据。

如果提供给密码代理的令牌、邮箱地址和密码均有效，则会调用传递给 `reset` 方法的闭包。在这个接收用户实例和密码重置表单提供的明文密码的闭包中，我们可以更新数据库中的用户密码。

`reset` 方法返回一个“状态”标识符（slug）。可以使用 Laravel 的[本地化](/php/docs/13.x/localization)辅助函数翻译该状态，以便向用户显示关于其请求状态的友好消息。密码重置状态的翻译由应用的 `lang/{lang}/passwords.php` 语言文件决定。状态标识符的每一个可能值都在 `passwords` 语言文件中有一个对应的条目。如果你的应用不包含 `lang` 目录，可以使用 `lang:publish` Artisan 命令创建它。

在继续之前，你可能会好奇在调用 `Password` 门面的 `reset` 方法时，Laravel 是如何知道如何从应用数据库中检索用户记录的。Laravel 密码代理利用身份验证系统的“用户提供者（user providers）”来检索数据库记录。密码代理使用的用户提供者在 `config/auth.php` 配置文件的 `passwords` 配置数组中配置。要了解有关编写自定义用户提供者的更多信息，请参阅[身份验证文档](/php/docs/13.x/authentication#adding-custom-user-providers)。

<a id="deleting-expired-tokens" name="deleting-expired-tokens"></a>
## 删除过期令牌

如果你使用的是 `database` 驱动，已过期的密码重置令牌仍会保留在数据库中。不过，你可以使用 `auth:clear-resets` Artisan 命令轻松删除这些记录：

```shell
php artisan auth:clear-resets
```

如果你想自动化此过程，可以考虑将该命令添加到应用的[任务调度](/php/docs/13.x/scheduling)中：

```php
use Illuminate\Support\Facades\Schedule;

Schedule::command('auth:clear-resets')->everyFifteenMinutes();
```

<a id="password-customization" name="password-customization"></a>
## 自定义

<a id="reset-link-customization" name="reset-link-customization"></a>
#### 重置链接自定义

你可以使用 `ResetPassword` 通知类提供的 `createUrlUsing` 方法来自定义密码重置链接 URL。该方法接收一个闭包，该闭包会收到正在接收通知的用户实例以及密码重置链接令牌。通常，你应该在应用的 `AppServiceProvider` 的 `boot` 方法中调用此方法：

```php
use App\Models\User;
use Illuminate\Auth\Notifications\ResetPassword;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    ResetPassword::createUrlUsing(function (User $user, string $token) {
        return 'https://example.com/reset-password?token='.$token;
    });
}
```

<a id="reset-email-customization" name="reset-email-customization"></a>
#### 重置邮件自定义

你可以轻松修改用于向用户发送密码重置链接的通知类。首先，在 `App\Models\User` 模型上重写 `sendPasswordResetNotification` 方法。在此方法中，你可以使用自己创建的任何[通知类](/php/docs/13.x/notifications)来发送通知。密码重置 `$token` 是该方法接收的第一个参数。你可以使用此 `$token` 构建你选择的密码重置 URL，并将通知发送给用户：

```php
use App\Notifications\ResetPasswordNotification;

/**
 * Send a password reset notification to the user.
 *
 * @param  string  $token
 */
public function sendPasswordResetNotification($token): void
{
    $url = 'https://example.com/reset-password?token='.$token;

    $this->notify(new ResetPasswordNotification($url));
}
```
