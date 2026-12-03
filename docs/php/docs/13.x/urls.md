# URL 生成

- [简介](#introduction)
- [基础知识](#the-basics)
    - [生成 URL](#generating-urls)
    - [访问当前 URL](#accessing-the-current-url)
- [命名路由的 URL](#urls-for-named-routes)
    - [签名 URL](#signed-urls)
- [控制器动作的 URL](#urls-for-controller-actions)
- [流畅的 URI 对象](#fluent-uri-objects)
- [默认值](#default-values)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 提供了多个辅助函数来帮助你为应用程序生成 URL。这些辅助函数在模板和 API 响应中构建链接，或者在生成跳转到应用程序其他部分的重定向响应时尤为有用。

<a id="the-basics" name="the-basics"></a>
## 基础知识

<a id="generating-urls" name="generating-urls"></a>
### 生成 URL

`url` 辅助函数可用于为你的应用程序生成任意 URL。生成的 URL 将自动使用应用程序当前正在处理的请求的协议（HTTP 或 HTTPS）和主机名：

```php
$post = App\Models\Post::find(1);

echo url("/posts/{$post->id}");

// http://example.com/posts/1
```

要生成带有查询字符串参数的 URL，可以使用 `query` 方法：

```php
echo url()->query('/posts', ['search' => 'Laravel']);

// https://example.com/posts?search=Laravel

echo url()->query('/posts?sort=latest', ['search' => 'Laravel']);

// http://example.com/posts?sort=latest&search=Laravel
```

如果提供的查询字符串参数已存在于路径中，将会覆盖其原有值：

```php
echo url()->query('/posts?sort=latest', ['sort' => 'oldest']);

// http://example.com/posts?sort=oldest
```

也可以将值数组作为查询参数传递。这些值将在生成的 URL 中被正确键名化并编码：

```php
echo $url = url()->query('/posts', ['columns' => ['title', 'body']]);

// http://example.com/posts?columns%5B0%5D=title&columns%5B1%5D=body

echo urldecode($url);

// http://example.com/posts?columns[0]=title&columns[1]=body
```

<a id="accessing-the-current-url" name="accessing-the-current-url"></a>
### 访问当前 URL

如果未向 `url` 辅助函数提供路径，它将返回一个 `Illuminate\Routing\UrlGenerator` 实例，使你可以访问有关当前 URL 的信息：

```php
// Get the current URL without the query string...
echo url()->current();

// Get the current URL including the query string...
echo url()->full();
```

上述每个方法也可以通过 `URL` [门面](/php/docs/13.x/facades)来访问：

```php
use Illuminate\Support\Facades\URL;

echo URL::current();
```

<a id="accessing-the-previous-url" name="accessing-the-previous-url"></a>
#### 访问上一个 URL

有时了解用户是从哪个 URL 访问过来的会很有帮助。你可以通过 `url` 辅助函数的 `previous` 和 `previousPath` 方法访问上一个 URL：

```php
// Get the full URL for the previous request...
echo url()->previous();

// Get the path for the previous request...
echo url()->previousPath();
```

或者，通过 [session](/php/docs/13.x/session)，你可以将上一个 URL 作为[流畅的 URI](#fluent-uri-objects) 实例进行访问：

```php
use Illuminate\Http\Request;

Route::post('/users', function (Request $request) {
    $previousUri = $request->session()->previousUri();

    // ...
});
```

也可以通过 session 检索先前访问 URL 的路由名称：

```php
$previousRoute = $request->session()->previousRoute();
```

<a id="urls-for-named-routes" name="urls-for-named-routes"></a>
## 命名路由的 URL

`route` 辅助函数可用于生成指向[命名路由](/php/docs/13.x/routing#named-routes)的 URL。命名路由允许你在不与路由上定义的实际 URL 耦合的情况下生成 URL。因此，如果路由的 URL 发生变化，则无需修改对 `route` 函数的调用。例如，假设你的应用程序包含一个如下定义的路由：

```php
Route::get('/post/{post}', function (Post $post) {
    // ...
})->name('post.show');
```

要生成指向此路由的 URL，可以像这样使用 `route` 辅助函数：

```php
echo route('post.show', ['post' => 1]);

// http://example.com/post/1
```

当然，`route` 辅助函数也可以用于为带有多个参数的路由生成 URL：

```php
Route::get('/post/{post}/comment/{comment}', function (Post $post, Comment $comment) {
    // ...
})->name('comment.show');

echo route('comment.show', ['post' => 1, 'comment' => 3]);

// http://example.com/post/1/comment/3
```

任何与路由定义参数不对应的额外数组元素都会被添加到 URL 的查询字符串中：

```php
echo route('post.show', ['post' => 1, 'search' => 'rocket']);

// http://example.com/post/1?search=rocket
```

<a id="eloquent-models" name="eloquent-models"></a>
#### Eloquent 模型

你通常会使用 [Eloquent 模型](/php/docs/13.x/eloquent)的路由键（通常是主键）来生成 URL。为此，你可以直接将 Eloquent 模型作为参数值传递。`route` 辅助函数会自动提取该模型的路由键：

```php
echo route('post.show', ['post' => $post]);
```

<a id="signed-urls" name="signed-urls"></a>
### 签名 URL

Laravel 允许你轻松地为命名路由创建“签名”URL。这些 URL 在查询字符串中附加了一个“签名”哈希值，使 Laravel 能够验证该 URL 自创建以来未被篡改。签名 URL 对于可公开访问但仍需要一层防篡改保护的路由特别有用。

例如，你可以使用签名 URL 来实现通过电子邮件发送给客户的公开“退订”链接。要为命名路由创建签名 URL，请使用 `URL` 门面的 `signedRoute` 方法：

```php
use Illuminate\Support\Facades\URL;

return URL::signedRoute('unsubscribe', ['user' => 1]);
```

你可以通过向 `signedRoute` 方法提供 `absolute` 参数，将域名排除在签名 URL 哈希之外：

```php
return URL::signedRoute('unsubscribe', ['user' => 1], absolute: false);
```

如果你想生成一个在指定时间后过期的临时签名路由 URL，可以使用 `temporarySignedRoute` 方法。当 Laravel 验证临时签名路由 URL 时，它会确保编码在签名 URL 中的过期时间戳尚未过期：

```php
use Illuminate\Support\Facades\URL;

return URL::temporarySignedRoute(
    'unsubscribe', now()->plus(minutes: 30), ['user' => 1]
);
```

<a id="validating-signed-route-requests" name="validating-signed-route-requests"></a>
#### 验证签名路由请求

要验证传入请求是否具有有效签名，应该在传入的 `Illuminate\Http\Request` 实例上调用 `hasValidSignature` 方法：

```php
use Illuminate\Http\Request;

Route::get('/unsubscribe/{user}', function (Request $request) {
    if (! $request->hasValidSignature()) {
        abort(401);
    }

    // ...
})->name('unsubscribe');
```

有时，你可能需要允许应用程序的前端向签名 URL 追加数据，例如在执行客户端分页时。因此，你可以使用 `hasValidSignatureWhileIgnoring` 方法指定在验证签名 URL 时应忽略的请求查询参数。请记住，忽略参数意味着允许任何人在请求中修改这些参数：

```php
if (! $request->hasValidSignatureWhileIgnoring(['page', 'order'])) {
    abort(401);
}
```

除了使用传入请求实例来验证签名 URL 之外，你还可以将 `signed`（`Illuminate\Routing\Middleware\ValidateSignature`）[中间件](/php/docs/13.x/middleware)分配给路由。如果传入请求没有有效签名，该中间件将自动返回 `403` HTTP 响应：

```php
Route::post('/unsubscribe/{user}', function (Request $request) {
    // ...
})->name('unsubscribe')->middleware('signed');
```

如果你的签名 URL 在 URL 哈希中不包含域名，你应该向该中间件提供 `relative` 参数：

```php
Route::post('/unsubscribe/{user}', function (Request $request) {
    // ...
})->name('unsubscribe')->middleware('signed:relative');
```

> [!WARNING]
> 签名仅覆盖 URL 的路径和查询字符串。任何其他请求输入（例如表单或 JSON 请求体）均未经过签名，用户可以自由修改。由于 Laravel 会将这些输入源合并在一起，并使请求体优先于查询字符串，因此使用除 `query` 之外的任何方法（例如 `input`、`all` 或动态请求属性）检索输入，都可能返回覆盖已签名查询字符串值的未签名值。因此，你应始终使用 `query` 方法来检索已签名的值，例如 `$request->query('email')`。这也适用于 `GET` 请求，因为经过特殊构造的 `GET` 请求仍可能包含 JSON 请求体。

<a id="responding-to-invalid-signed-routes" name="responding-to-invalid-signed-routes"></a>
#### 响应无效的签名路由

当有人访问已过期的签名 URL 时，他们将收到一个 `403` HTTP 状态码的通用错误页面。不过，你可以通过在应用程序的 `bootstrap/app.php` 文件中为 `InvalidSignatureException` 异常定义自定义的“render”闭包来自定义此行为：

```php
use Illuminate\Routing\Exceptions\InvalidSignatureException;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->render(function (InvalidSignatureException $e) {
        return response()->view('errors.link-expired', status: 403);
    });
})
```

<a id="urls-for-controller-actions" name="urls-for-controller-actions"></a>
## 控制器动作的 URL

`action` 函数用于为给定的控制器动作生成 URL：

```php
use App\Http\Controllers\HomeController;

$url = action([HomeController::class, 'index']);
```

如果控制器方法接受路由参数，你可以将路由参数的关联数组作为第二个参数传递给该函数：

```php
$url = action([UserController::class, 'profile'], ['id' => 1]);
```

<a id="fluent-uri-objects" name="fluent-uri-objects"></a>
## 流畅的 URI 对象

Laravel 的 `Uri` 类提供了一个便捷且流畅的接口，用于通过对象创建和操作 URI。该类封装了底层 League URI 包提供的功能，并与 Laravel 的路由系统无缝集成。

你可以使用静态方法轻松创建一个 `Uri` 实例：

```php
use App\Http\Controllers\UserController;
use App\Http\Controllers\InvokableController;
use Illuminate\Support\Uri;

// Generate a URI instance from the given string...
$uri = Uri::of('https://example.com/path');

// Generate URI instances to paths, named routes, or controller actions...
$uri = Uri::to('/dashboard');
$uri = Uri::route('users.show', ['user' => 1]);
$uri = Uri::signedRoute('users.show', ['user' => 1]);
$uri = Uri::temporarySignedRoute('user.index', now()->plus(minutes: 5));
$uri = Uri::action([UserController::class, 'index']);
$uri = Uri::action(InvokableController::class);

// Generate a URI instance from the current request URL...
$uri = $request->uri();

// Generate a URI instance from the previous request URL...
$uri = $request->session()->previousUri();
```

一旦拥有了 URI 实例，就可以流畅地对其进行操作修改：

```php
$uri = Uri::of('https://example.com')
    ->withScheme('http')
    ->withHost('test.com')
    ->withPort(8000)
    ->withPath('/users')
    ->withQuery(['page' => 2])
    ->withFragment('section-1');
```

有关使用流畅 URI 对象的更多信息，请参阅 [URI 文档](/php/docs/13.x/helpers#uri)。

<a id="default-values" name="default-values"></a>
## 默认值

对于某些应用程序，你可能希望为特定 URL 参数指定请求级别的默认值。例如，假设你的许多路由都定义了一个 `{locale}` 参数：

```php
Route::get('/{locale}/posts', function () {
    // ...
})->name('post.index');
```

每次调用 `route` 辅助函数时都要传递 `locale` 会非常繁琐。因此，你可以使用 `URL::defaults` 方法为该参数定义一个默认值，该值将始终在当前请求期间应用。你可能希望从[路由中间件](/php/docs/13.x/middleware#assigning-middleware-to-routes)中调用此方法，以便能够访问当前请求：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\URL;
use Symfony\Component\HttpFoundation\Response;

class SetDefaultLocaleForUrls
{
    /**
     * Handle an incoming request.
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        URL::defaults(['locale' => $request->user()->locale]);

        return $next($request);
    }
}
```

一旦为 `locale` 参数设置了默认值，在通过 `route` 辅助函数生成 URL 时就不再需要传递它的值了。

<a id="url-defaults-middleware-priority" name="url-defaults-middleware-priority"></a>
#### URL 默认值与中间件优先级

设置 URL 默认值可能会干扰 Laravel 对隐式模型绑定的处理。因此，你应该[优先排序你的中间件](/php/docs/13.x/middleware#sorting-middleware)，使设置 URL 默认值的中间件在 Laravel 自身的 `SubstituteBindings` 中间件之前执行。你可以在应用程序的 `bootstrap/app.php` 文件中使用 `priority` 中间件方法来实现这一点：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->prependToPriorityList(
        before: \Illuminate\Routing\Middleware\SubstituteBindings::class,
        prepend: \App\Http\Middleware\SetDefaultLocaleForUrls::class,
    );
})
```
