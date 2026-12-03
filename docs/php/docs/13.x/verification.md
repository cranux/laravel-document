# 邮箱验证

- [简介](#introduction)
    - [模型准备](#model-preparation)
    - [数据库准备](#database-preparation)
- [路由](#verification-routing)
    - [邮箱验证通知](#the-email-verification-notice)
    - [邮箱验证处理器](#the-email-verification-handler)
    - [重发验证邮件](#resending-the-verification-email)
    - [保护路由](#protecting-routes)
- [自定义](#customization)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

许多 Web 应用都要求用户在使用应用之前先验证其邮箱地址。Laravel 不必让你在每次创建应用时都手动重新实现这一功能，而是提供了便捷的内置服务来发送和验证邮箱验证请求。

> [!NOTE]
> 想要快速上手吗？在一个全新的 Laravel 应用中安装任一 [Laravel 应用入门套件](/php/docs/13.x/starter-kits) 即可。入门套件会为你搭建完整的认证系统脚手架，其中包括邮箱验证支持。

<a id="model-preparation" name="model-preparation"></a>
### 模型准备

在开始之前，请确认你的 `App\Models\User` 模型实现了 `Illuminate\Contracts\Auth\MustVerifyEmail` 契约：

```php
<?php

namespace App\Models;

use Illuminate\Contracts\Auth\MustVerifyEmail;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

class User extends Authenticatable implements MustVerifyEmail
{
    use Notifiable;

    // ...
}
```

一旦将此接口添加到你的模型中，新注册的用户就会自动收到一封包含邮箱验证链接的电子邮件。这一切都是自动完成的，因为 Laravel 会自动为 `Illuminate\Auth\Events\Registered` 事件注册 `Illuminate\Auth\Listeners\SendEmailVerificationNotification` [监听器](/php/docs/13.x/events)。

如果你是在应用中手动实现注册功能，而不是使用 [入门套件](/php/docs/13.x/starter-kits)，则应确保在用户注册成功后分发 `Illuminate\Auth\Events\Registered` 事件：

```php
use Illuminate\Auth\Events\Registered;

event(new Registered($user));
```

<a id="database-preparation" name="database-preparation"></a>
### 数据库准备

接下来，你的 `users` 表必须包含一个 `email_verified_at` 列，用于存储用户邮箱地址被验证的日期和时间。通常情况下，Laravel 默认的 `0001_01_01_000000_create_users_table.php` 数据库迁移中已经包含了该列。

<a id="verification-routing" name="verification-routing"></a>
## 路由

为了正确实现邮箱验证，需要定义三个路由。首先，需要一个路由来向用户显示一条通知，提示他们点击 Laravel 在注册后发送的验证邮件中的邮箱验证链接。

其次，需要一个路由来处理用户点击邮件中的邮箱验证链接时产生的请求。

第三，如果用户不小心丢失了第一封验证链接，需要一个路由来重新发送验证链接。

<a id="the-email-verification-notice" name="the-email-verification-notice"></a>
### 邮箱验证通知

如前所述，应该定义一个路由，返回一个视图来指导用户点击注册后 Laravel 发送给他们的邮箱验证链接。当用户在尚未验证其邮箱地址的情况下尝试访问应用的其他部分时，系统会向其显示此视图。请记住，只要你的 `App\Models\User` 模型实现了 `MustVerifyEmail` 接口，该链接就会自动通过邮件发送给用户：

```php
Route::get('/email/verify', function () {
    return view('auth.verify-email');
})->middleware('auth')->name('verification.notice');
```

返回邮箱验证通知的路由应当命名为 `verification.notice`。为该路由指定这一确切名称非常重要，因为如果用户尚未验证其邮箱地址，[Laravel 内置的](#protecting-routes) `verified` 中间件会自动重定向到该路由名称。

> [!NOTE]
> 手动实现邮箱验证时，需要你自己定义验证通知视图的内容。如果你希望获得包含所有必要认证与验证视图的脚手架，请查看 [Laravel 应用入门套件](/php/docs/13.x/starter-kits)。

<a id="the-email-verification-handler" name="the-email-verification-handler"></a>
### 邮箱验证处理器

接下来，我们需要定义一个路由，用于处理用户点击发送给他们的邮箱验证链接时产生的请求。该路由应当命名为 `verification.verify`，并分配 `auth` 和 `signed` 中间件：

```php
use Illuminate\Foundation\Auth\EmailVerificationRequest;

Route::get('/email/verify/{id}/{hash}', function (EmailVerificationRequest $request) {
    $request->fulfill();

    return redirect('/home');
})->middleware(['auth', 'signed'])->name('verification.verify');
```

在继续之前，让我们仔细看看这个路由。首先，你会注意到我们使用的是 `EmailVerificationRequest` 请求类型，而不是常规的 `Illuminate\Http\Request` 实例。`EmailVerificationRequest` 是 Laravel 内置的一个 [表单请求](/php/docs/13.x/validation#form-request-validation)。该请求会自动负责校验请求中的 `id` 和 `hash` 参数。

接下来，我们可以直接在该请求上调用 `fulfill` 方法。该方法会在已认证用户上调用 `markEmailAsVerified` 方法，并分发 `Illuminate\Auth\Events\Verified` 事件。默认的 `App\Models\User` 模型通过 `Illuminate\Foundation\Auth\User` 基类即可使用 `markEmailAsVerified` 方法。一旦用户的邮箱地址验证完成，你就可以将其重定向到任何你希望的位置。

<a id="resending-the-verification-email" name="resending-the-verification-email"></a>
### 重发验证邮件

有时用户可能会找不到或误删邮箱地址验证邮件。为了应对这种情况，你可以定义一个路由，允许用户请求重新发送验证邮件。然后，你可以在 [验证通知视图](#the-email-verification-notice) 中放置一个简单的表单提交按钮来向该路由发起请求：

```php
use Illuminate\Http\Request;

Route::post('/email/verification-notification', function (Request $request) {
    $request->user()->sendEmailVerificationNotification();

    return back()->with('message', 'Verification link sent!');
})->middleware(['auth', 'throttle:6,1'])->name('verification.send');
```

<a id="protecting-routes" name="protecting-routes"></a>
### 保护路由

[路由中间件](/php/docs/13.x/middleware) 可用于仅允许已验证邮箱的用户访问指定路由。Laravel 包含一个 `verified` [中间件别名](/php/docs/13.x/middleware#middleware-aliases)，它是 `Illuminate\Auth\Middleware\EnsureEmailIsVerified` 中间件类的别名。由于 Laravel 已经自动注册了该别名，你只需将 `verified` 中间件附加到路由定义中即可。通常，该中间件会与 `auth` 中间件配合使用：

```php
Route::get('/profile', function () {
    // Only verified users may access this route...
})->middleware(['auth', 'verified']);
```

如果未验证的用户尝试访问分配了此中间件的路由，他们将自动被重定向到 `verification.notice` [命名路由](/php/docs/13.x/routing#named-routes)。

<a id="customization" name="customization"></a>
## 自定义

<a id="verification-email-customization" name="verification-email-customization"></a>
#### 自定义验证邮件

尽管默认的邮箱验证通知应该能够满足大多数应用的需求，但 Laravel 仍允许你自定义邮箱验证邮件消息的构建方式。

首先，向 `Illuminate\Auth\Notifications\VerifyEmail` 通知提供的 `toMailUsing` 方法传入一个闭包。该闭包会接收正在接收通知的可通知模型实例，以及用户验证其邮箱地址时必须访问的签名邮箱验证 URL。该闭包应当返回一个 `Illuminate\Notifications\Messages\MailMessage` 实例。通常，你应该在应用的 `AppServiceProvider` 类的 `boot` 方法中调用 `toMailUsing` 方法：

```php
use Illuminate\Auth\Notifications\VerifyEmail;
use Illuminate\Notifications\Messages\MailMessage;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    // ...

    VerifyEmail::toMailUsing(function (object $notifiable, string $url) {
        return (new MailMessage)
            ->subject('Verify Email Address')
            ->line('Click the button below to verify your email address.')
            ->action('Verify Email Address', $url);
    });
}
```

> [!NOTE]
> 要了解更多关于邮件通知的内容，请参阅 [邮件通知文档](/php/docs/13.x/notifications#mail-notifications)。

<a id="events" name="events"></a>
## 事件

在使用 [Laravel 应用入门套件](/php/docs/13.x/starter-kits) 时，Laravel 会在邮箱验证过程中分发 `Illuminate\Auth\Events\Verified` [事件](/php/docs/13.x/events)。如果你是在应用中手动处理邮箱验证，可能需要在验证完成后手动分发这些事件。
