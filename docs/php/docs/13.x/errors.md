# 错误处理

- [简介](#introduction)
- [配置](#configuration)
- [处理异常](#handling-exceptions)
    - [报告异常](#reporting-exceptions)
    - [异常日志级别](#exception-log-levels)
    - [按类型忽略异常](#ignoring-exceptions-by-type)
    - [渲染异常](#rendering-exceptions)
    - [可报告和可渲染的异常](#renderable-exceptions)
- [对已报告的异常进行限流](#throttling-reported-exceptions)
- [HTTP 异常](#http-exceptions)
    - [自定义 HTTP 错误页面](#custom-http-error-pages)

<a id="introduction" name="introduction"></a>
## 简介

当你创建一个新的 Laravel 项目时，错误和异常处理就已经为你配置好了；不过，你随时都可以在应用的 `bootstrap/app.php` 文件中使用 `withExceptions` 方法，来管理应用如何报告和渲染异常。

传递给 `withExceptions` 闭包的 `$exceptions` 对象是 `Illuminate\Foundation\Configuration\Exceptions` 的实例，负责管理应用中的异常处理。我们将在本文档中深入探讨这个对象。

<a id="configuration" name="configuration"></a>
## 配置

配置文件 `config/app.php` 中的 `debug` 选项决定了实际向用户显示多少错误信息。默认情况下，该选项设置为遵循存储在 `.env` 文件中的 `APP_DEBUG` 环境变量的值。

在本地开发期间，你应该将 `APP_DEBUG` 环境变量设置为 `true`。

> [!WARNING]
> 在生产环境中，`APP_DEBUG` 的值应始终为 `false`。如果在生产环境中将该值设置为 `true`，你将面临向应用最终用户暴露敏感配置值的风险。

<a id="handling-exceptions" name="handling-exceptions"></a>
## 处理异常

<a id="reporting-exceptions" name="reporting-exceptions"></a>
### 报告异常

在 Laravel 中，异常报告用于记录异常日志或将其发送到外部服务，例如 [Laravel Nightwatch](https://nightwatch.laravel.com)、[Sentry](https://github.com/getsentry/sentry-laravel) 或 [Flare](https://flareapp.io)。默认情况下，异常将根据你的[日志](/php/docs/13.x/logging)配置进行记录。不过，你也可以自由选择任意方式来记录异常。

如果你需要以不同的方式报告不同类型的异常，可以在应用的 `bootstrap/app.php` 中使用 `report` 异常方法注册一个闭包，当需要报告指定类型的异常时执行该闭包。Laravel 将通过检查闭包的类型提示来确定该闭包要报告的异常类型：

```php
use App\Exceptions\InvalidOrderException;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->report(function (InvalidOrderException $e) {
        // ...
    });
})
```

当你使用 `report` 方法注册自定义异常报告回调时，Laravel 仍会使用应用的默认日志配置记录该异常。如果你希望阻止异常继续传播到默认日志栈，可以在定义报告回调时使用 `stop` 方法，或者从回调中返回 `false`：

```php
use App\Exceptions\InvalidOrderException;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->report(function (InvalidOrderException $e) {
        // ...
    })->stop();

    $exceptions->report(function (InvalidOrderException $e) {
        return false;
    });
})
```

> [!NOTE]
> 要自定义特定异常的报告行为，你也可以使用[可报告的异常](/php/docs/13.x/errors#renderable-exceptions)。

<a id="global-log-context" name="global-log-context"></a>
#### 全局日志上下文

如果当前存在已登录用户，Laravel 会自动将当前用户的 ID 作为上下文数据添加到每条异常的日志消息中。你也可以在应用的 `bootstrap/app.php` 文件中使用 `context` 异常方法定义自己的全局上下文数据。这些信息将包含在应用写入的每条异常日志消息中：

```php
->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->context(fn () => [
        'foo' => 'bar',
    ]);
})
```

<a id="exception-log-context" name="exception-log-context"></a>
#### 异常日志上下文

虽然为每条日志消息添加上下文很有用，但有时某个特定异常可能具有你希望包含在日志中的专属上下文。通过在应用的某个异常类中定义 `context` 方法，你可以指定任何与该异常相关的数据，并将其添加到该异常的日志条目中：

```php
<?php

namespace App\Exceptions;

use Exception;

class InvalidOrderException extends Exception
{
    // ...

    /**
     * Get the exception's context information.
     *
     * @return array<string, mixed>
     */
    public function context(): array
    {
        return ['order_id' => $this->orderId];
    }
}
```

<a id="the-report-helper" name="the-report-helper"></a>
#### `report` 辅助函数

有时你可能需要报告一个异常，但同时继续处理当前请求。`report` 辅助函数允许你快速报告异常，而无需向用户渲染错误页面：

```php
public function isValid(string $value): bool
{
    try {
        // Validate the value...
    } catch (Throwable $e) {
        report($e);

        return false;
    }
}
```

<a id="deduplicating-reported-exceptions" name="deduplicating-reported-exceptions"></a>
#### 对已报告的异常去重

如果你在应用各处使用了 `report` 函数，有时可能会多次报告同一个异常，从而在日志中产生重复条目。

如果你想确保单个异常实例只会被报告一次，可以在应用的 `bootstrap/app.php` 文件中调用 `dontReportDuplicates` 异常方法：

```php
->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->dontReportDuplicates();
})
```

现在，当使用同一个异常实例调用 `report` 辅助函数时，只有第一次调用会被报告：

```php
$original = new RuntimeException('Whoops!');

report($original); // reported

try {
    throw $original;
} catch (Throwable $caught) {
    report($caught); // ignored
}

report($original); // ignored
report($caught); // ignored
```

<a id="exception-log-levels" name="exception-log-levels"></a>
### 异常日志级别

当消息写入应用的[日志](/php/docs/13.x/logging)时，消息会以指定的[日志级别](/php/docs/13.x/logging#log-levels)写入，用于表示所记录消息的严重程度或重要性。

如前所述，即使你使用 `report` 方法注册了自定义异常报告回调，Laravel 仍会使用应用的默认日志配置记录该异常；不过，由于日志级别有时会影响消息被记录到的日志通道，你可能希望配置特定异常在记录时使用的日志级别。

为此，你可以在应用的 `bootstrap/app.php` 文件中使用 `level` 异常方法。该方法接收异常类型作为第一个参数，日志级别作为第二个参数：

```php
use PDOException;
use Psr\Log\LogLevel;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->level(PDOException::class, LogLevel::CRITICAL);
})
```

<a id="ignoring-exceptions-by-type" name="ignoring-exceptions-by-type"></a>
### 按类型忽略异常

在构建应用时，总会有一些类型的异常是你永远不想报告的。要忽略这些异常，你可以在应用的 `bootstrap/app.php` 文件中使用 `dontReport` 异常方法。传递给此方法的任何类都永远不会被报告；不过，它们仍然可以拥有自定义的渲染逻辑：

```php
use App\Exceptions\InvalidOrderException;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->dontReport([
        InvalidOrderException::class,
    ]);
})
```

或者，你也可以直接使用 `Illuminate\Contracts\Debug\ShouldntReport` 接口来“标记”一个异常类。当异常被标记了该接口时，Laravel 的异常处理器将永远不会报告它：

```php
<?php

namespace App\Exceptions;

use Exception;
use Illuminate\Contracts\Debug\ShouldntReport;

class PodcastProcessingException extends Exception implements ShouldntReport
{
    //
}
```

如果你需要更精细地控制何时忽略特定类型的异常，可以向 `dontReportWhen` 方法提供一个闭包：

```php
use App\Exceptions\InvalidOrderException;
use Throwable;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->dontReportWhen(function (Throwable $e) {
        return $e instanceof PodcastProcessingException &&
               $e->reason() === 'Subscription expired';
    });
})
```

在内部，Laravel 已经为你忽略了一些类型的错误，例如由 404 HTTP 错误引起的异常、由来源不匹配生成的 403 HTTP 响应，或由无效 CSRF 令牌生成的 419 HTTP 响应。如果你想指示 Laravel 停止忽略指定类型的异常，可以在应用的 `bootstrap/app.php` 文件中使用 `stopIgnoring` 异常方法：

```php
use Symfony\Component\HttpKernel\Exception\HttpException;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->stopIgnoring(HttpException::class);
})
```

<a id="rendering-exceptions" name="rendering-exceptions"></a>
### 渲染异常

默认情况下，Laravel 异常处理器会为你将异常转换为 HTTP 响应。不过，你可以自由地为指定类型的异常注册自定义渲染闭包。你可以通过在应用的 `bootstrap/app.php` 文件中使用 `render` 异常方法来实现这一点。

传递给 `render` 方法的闭包应该返回一个 `Illuminate\Http\Response` 实例，该实例可以通过 `response` 辅助函数生成。Laravel 将通过检查闭包的类型提示来确定该闭包要渲染的异常类型：

```php
use App\Exceptions\InvalidOrderException;
use Illuminate\Http\Request;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->render(function (InvalidOrderException $e, Request $request) {
        return response()->view('errors.invalid-order', status: 500);
    });
})
```

你还可以使用 `render` 方法来覆盖 Laravel 或 Symfony 内置异常（例如 `NotFoundHttpException`）的渲染行为。如果传递给 `render` 方法的闭包没有返回值，则会使用 Laravel 的默认异常渲染：

```php
use Illuminate\Http\Request;
use Symfony\Component\HttpKernel\Exception\NotFoundHttpException;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->render(function (NotFoundHttpException $e, Request $request) {
        if ($request->is('api/*')) {
            return response()->json([
                'message' => 'Record not found.'
            ], 404);
        }
    });
})
```

<a id="rendering-exceptions-as-json" name="rendering-exceptions-as-json"></a>
#### 将异常渲染为 JSON

在渲染异常时，Laravel 会根据请求的 `Accept` 请求头自动判断应该将异常渲染为 HTML 响应还是 JSON 响应。如果你想自定义 Laravel 判断渲染 HTML 还是 JSON 异常响应的方式，可以使用 `shouldRenderJsonWhen` 方法：

```php
use Illuminate\Http\Request;
use Throwable;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->shouldRenderJsonWhen(function (Request $request, Throwable $e) {
        if ($request->is('admin/*')) {
            return true;
        }

        return $request->expectsJson();
    });
})
```

<a id="customizing-the-exception-response" name="customizing-the-exception-response"></a>
#### 自定义异常响应

在极少数情况下，你可能需要自定义 Laravel 异常处理器渲染的整个 HTTP 响应。为此，你可以使用 `respond` 方法注册一个响应自定义闭包：

```php
use Symfony\Component\HttpFoundation\Response;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->respond(function (Response $response) {
        if ($response->getStatusCode() === 419) {
            return back()->with([
                'message' => 'The page expired, please try again.',
            ]);
        }

        return $response;
    });
})
```

<a id="renderable-exceptions" name="renderable-exceptions"></a>
### 可报告和可渲染的异常

除了在应用的 `bootstrap/app.php` 文件中定义自定义报告和渲染行为外，你还可以直接在应用的异常类中定义 `report` 和 `render` 方法。当这些方法存在时，框架会自动调用它们：

```php
<?php

namespace App\Exceptions;

use Exception;
use Illuminate\Http\Request;
use Illuminate\Http\Response;

class InvalidOrderException extends Exception
{
    /**
     * Report the exception.
     */
    public function report(): void
    {
        // ...
    }

    /**
     * Render the exception as an HTTP response.
     */
    public function render(Request $request): Response
    {
        return response(/* ... */);
    }
}
```

如果你的异常继承自一个本身已可渲染的异常（例如内置的 Laravel 或 Symfony 异常），你可以从异常的 `render` 方法中返回 `false`，以渲染该异常的默认 HTTP 响应：

```php
/**
 * Render the exception as an HTTP response.
 */
public function render(Request $request): Response|bool
{
    if (/** Determine if the exception needs custom rendering */) {

        return response(/* ... */);
    }

    return false;
}
```

如果你的异常包含仅在满足特定条件时才需要执行的自定义报告逻辑，你可能需要指示 Laravel 在某些情况下使用默认异常处理配置来报告该异常。为此，你可以从异常的 `report` 方法中返回 `false`：

```php
/**
 * Report the exception.
 */
public function report(): bool
{
    if (/** Determine if the exception needs custom reporting */) {

        // ...

        return true;
    }

    return false;
}
```

> [!NOTE]
> 你可以在 `report` 方法中对任何所需的依赖进行类型提示，它们将由 Laravel 的[服务容器](/php/docs/13.x/container)自动注入到该方法中。
<a id="throttling-reported-exceptions" name="throttling-reported-exceptions"></a>
### 对报告的异常进行限流

如果你的应用报告了非常大量的异常，你可能希望限制实际记录到日志或发送到应用外部错误追踪服务的异常数量。

要对异常按随机采样率进行采样，你可以在应用的 `bootstrap/app.php` 文件中使用 `throttle` 异常方法。`throttle` 方法接收一个闭包，该闭包应返回一个 `Lottery` 实例：

```php
use Illuminate\Support\Lottery;
use Throwable;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->throttle(function (Throwable $e) {
        return Lottery::odds(1, 1000);
    });
})
```

还可以根据异常类型进行条件采样。如果你只想对特定异常类的实例进行采样，可以仅针对该类返回一个 `Lottery` 实例：

```php
use App\Exceptions\ApiMonitoringException;
use Illuminate\Support\Lottery;
use Throwable;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->throttle(function (Throwable $e) {
        if ($e instanceof ApiMonitoringException) {
            return Lottery::odds(1, 1000);
        }
    });
})
```

你也可以通过返回 `Limit` 实例而不是 `Lottery` 来对记录到日志或发送到外部错误追踪服务的异常进行限流。当你想防止突发异常瞬间淹没日志时（例如，当你的应用所使用的第三方服务宕机时），这非常有用：

```php
use Illuminate\Broadcasting\BroadcastException;
use Illuminate\Cache\RateLimiting\Limit;
use Throwable;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->throttle(function (Throwable $e) {
        if ($e instanceof BroadcastException) {
            return Limit::perMinute(300);
        }
    });
})
```

默认情况下，限流器会使用异常的类作为限流键。你可以通过在 `Limit` 上使用 `by` 方法来指定自己的键，从而自定义这一行为：

```php
use Illuminate\Broadcasting\BroadcastException;
use Illuminate\Cache\RateLimiting\Limit;
use Throwable;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->throttle(function (Throwable $e) {
        if ($e instanceof BroadcastException) {
            return Limit::perMinute(300)->by($e->getMessage());
        }
    });
})
```

当然，你也可以针对不同的异常混合返回 `Lottery` 和 `Limit` 实例：

```php
use App\Exceptions\ApiMonitoringException;
use Illuminate\Broadcasting\BroadcastException;
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Support\Lottery;
use Throwable;

->withExceptions(function (Exceptions $exceptions): void {
    $exceptions->throttle(function (Throwable $e) {
        return match (true) {
            $e instanceof BroadcastException => Limit::perMinute(300),
            $e instanceof ApiMonitoringException => Lottery::odds(1, 1000),
            default => Limit::none(),
        };
    });
})
```

<a id="http-exceptions" name="http-exceptions"></a>
## HTTP 异常

有些异常描述了来自服务器的 HTTP 错误码。例如，这可能是“页面未找到”错误（404）、“未授权错误”（401），甚至是由开发者生成的 500 错误。为了在应用中的任何位置生成此类响应，你可以使用 `abort` 辅助函数：

```php
abort(404);
```

<a id="custom-http-error-pages" name="custom-http-error-pages"></a>
### 自定义 HTTP 错误页面

Laravel 使为各种 HTTP 状态码显示自定义错误页面变得非常简单。例如，要自定义 404 HTTP 状态码的错误页面，请创建一个 `resources/views/errors/404.blade.php` 视图模板。你的应用生成的所有 404 错误都将渲染此视图。该目录中的视图命名应与其对应的 HTTP 状态码相匹配。由 `abort` 函数抛出的 `Symfony\Component\HttpKernel\Exception\HttpException` 实例将作为 `$exception` 变量传递给该视图：

```blade
<h2>{{ $exception->getMessage() }}</h2>
```

你可以使用 `vendor:publish` Artisan 命令发布 Laravel 的默认错误页面模板。模板发布后，你可以根据自己的喜好进行自定义：

```shell
php artisan vendor:publish --tag=laravel-errors
```

<a id="fallback-http-error-pages" name="fallback-http-error-pages"></a>
#### 回退 HTTP 错误页面

你还可以为给定系列的 HTTP 状态码定义一个“回退”错误页面。如果发生的特定 HTTP 状态码没有对应的页面，就会渲染此页面。要实现这一点，请在应用的 `resources/views/errors` 目录中定义一个 `4xx.blade.php` 模板和一个 `5xx.blade.php` 模板。

定义回退错误页面时，回退页面不会影响 `401`、`402`、`403`、`404`、`419`、`429`、`500` 和 `503` 错误响应，因为 Laravel 为这些状态码内置了专用的页面。要自定义为这些状态码渲染的页面，你应该分别为它们各自定义一个自定义错误页面。
