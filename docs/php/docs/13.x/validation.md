# 数据验证

- [简介](#introduction)
- [验证快速入门](#validation-quickstart)
    - [定义路由](#quick-defining-the-routes)
    - [创建控制器](#quick-creating-the-controller)
    - [编写验证逻辑](#quick-writing-the-validation-logic)
    - [显示验证错误](#quick-displaying-the-validation-errors)
    - [回填表单数据](#repopulating-forms)
    - [关于可选字段的说明](#a-note-on-optional-fields)
    - [验证错误响应格式](#validation-error-response-format)
- [表单请求验证](#form-request-validation)
    - [创建表单请求](#creating-form-requests)
    - [授权表单请求](#authorizing-form-requests)
    - [自定义错误消息](#customizing-the-error-messages)
    - [准备验证输入数据](#preparing-input-for-validation)
- [手动创建验证器](#manually-creating-validators)
    - [自动重定向](#automatic-redirection)
    - [命名错误包](#named-error-bags)
    - [自定义错误消息](#manual-customizing-the-error-messages)
    - [执行额外验证](#performing-additional-validation)
- [处理已验证的输入](#working-with-validated-input)
- [处理错误消息](#working-with-error-messages)
    - [在语言文件中指定自定义消息](#specifying-custom-messages-in-language-files)
    - [在语言文件中指定属性](#specifying-attribute-in-language-files)
    - [在语言文件中指定值](#specifying-values-in-language-files)
- [可用的验证规则](#available-validation-rules)
    - [规则构造器](#rule-builders)
- [按条件添加规则](#conditionally-adding-rules)
- [验证数组](#validating-arrays)
    - [验证嵌套数组输入](#validating-nested-array-input)
    - [错误消息索引与位置](#error-message-indexes-and-positions)
- [验证文件](#validating-files)
- [验证密码](#validating-passwords)
- [从 JSON Schema 派生规则](#deriving-rules-from-json-schemas)
- [自定义验证规则](#custom-validation-rules)
    - [使用规则对象](#using-rule-objects)
    - [使用闭包](#using-closures)
    - [隐式规则](#implicit-rules)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 提供了几种不同的方法来验证传入应用程序的数据。最常见的方法是使用所有传入 HTTP 请求上提供的 `validate` 方法。不过，我们也会讨论其他验证方法。

Laravel 内置了丰富便捷的验证规则，你可以将其应用于数据，甚至还可以验证值在指定数据库表中是否唯一。我们将详细介绍每一条验证规则，帮助你全面掌握 Laravel 的所有验证特性。

<a id="validation-quickstart" name="validation-quickstart"></a>
## 验证快速入门

为了了解 Laravel 强大的验证特性，让我们来看一个验证表单并向用户显示错误消息的完整示例。通过阅读这个高层概览，你将对如何使用 Laravel 验证传入请求数据有一个良好的整体认识：

<a id="quick-defining-the-routes" name="quick-defining-the-routes"></a>
### 定义路由

首先，假设我们在 `routes/web.php` 文件中定义了以下路由：

```php
use App\Http\Controllers\PostController;

Route::get('/post/create', [PostController::class, 'create']);
Route::post('/post', [PostController::class, 'store']);
```

`GET` 路由将向用户显示一个用于创建新博客文章的表单，而 `POST` 路由则会将新的博客文章存储到数据库中。

<a id="quick-creating-the-controller" name="quick-creating-the-controller"></a>
### 创建控制器

接下来，让我们看一个处理这些路由传入请求的简单控制器。我们暂且将 `store` 方法留空：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class PostController extends Controller
{
    /**
     * Show the form to create a new blog post.
     */
    public function create(): View
    {
        return view('post.create');
    }

    /**
     * Store a new blog post.
     */
    public function store(Request $request): RedirectResponse
    {
        // Validate and store the blog post...

        $post = /** ... */

        return to_route('post.show', ['post' => $post->id]);
    }
}
```

<a id="quick-writing-the-validation-logic" name="quick-writing-the-validation-logic"></a>
### 编写验证逻辑

现在我们可以用验证新博客文章的逻辑来填充 `store` 方法了。为此，我们将使用 `Illuminate\Http\Request` 对象提供的 `validate` 方法。如果验证规则通过，代码将继续正常执行；但如果验证失败，则会抛出 `Illuminate\Validation\ValidationException` 异常，并自动将相应的错误响应发送回用户。

如果验证在传统 HTTP 请求期间失败，系统会生成一个重定向到上一个 URL 的响应。如果传入请求是 XHR 请求，则会返回一个[包含验证错误消息的 JSON 响应](#validation-error-response-format)。

为了更好地理解 `validate` 方法，让我们回到 `store` 方法中：

```php
/**
 * Store a new blog post.
 */
public function store(Request $request): RedirectResponse
{
    $validated = $request->validate([
        'title' => ['required', 'unique:posts', 'max:255'],
        'body' => ['required'],
    ]);

    // The blog post is valid...

    return redirect('/posts');
}
```

如你所见，验证规则被传入了 `validate` 方法。不用担心——所有可用的验证规则都已[记录在文档中](#available-validation-rules)。同样地，如果验证失败，系统会自动生成适当的响应。如果验证通过，控制器将继续正常执行。

此外，你还可以使用 `validateWithBag` 方法来验证请求，并将所有错误消息存储在一个[命名错误包](#named-error-bags)中：

```php
$validated = $request->validateWithBag('post', [
    'title' => ['required', 'unique:posts', 'max:255'],
    'body' => ['required'],
]);
```

<a id="stopping-on-first-validation-failure" name="stopping-on-first-validation-failure"></a>
#### 在首次验证失败时停止

有时你可能希望在某条属性第一次验证失败后就停止对其运行后续验证规则。为此，可以为该属性分配 `bail` 规则：

```php
$request->validate([
    'title' => ['bail', 'required', 'unique:posts', 'max:255'],
    'body' => ['required'],
]);
```

在此示例中，如果 `title` 属性上的 `unique` 规则失败，则不会检查 `max` 规则。规则将按照它们被分配的顺序进行验证。

<a id="a-note-on-nested-attributes" name="a-note-on-nested-attributes"></a>
#### 关于嵌套属性的说明

如果传入的 HTTP 请求包含“嵌套”字段数据，你可以在验证规则中使用“点”语法来指定这些字段：

```php
$request->validate([
    'title' => ['required', 'unique:posts', 'max:255'],
    'author.name' => ['required'],
    'author.description' => ['required'],
]);
```

另一方面，如果你的字段名称本身包含字面意义上的句点，可以通过反斜杠对句点进行转义，从而显式防止其被解释为“点”语法：

```php
$request->validate([
    'title' => ['required', 'unique:posts', 'max:255'],
    'v1\.0' => ['required'],
]);
```

<a id="quick-displaying-the-validation-errors" name="quick-displaying-the-validation-errors"></a>
### 显示验证错误

那么，如果传入的请求字段未通过给定的验证规则会发生什么呢？如前所述，Laravel 会自动将用户重定向回他们之前的位置。此外，所有验证错误和[请求输入](/php/docs/13.x/requests#retrieving-old-input)都会自动[闪存到 Session 中](/php/docs/13.x/session#flash-data)。

`web` 中间件组提供的 `Illuminate\View\Middleware\ShareErrorsFromSession` 中间件会向你应用程序的所有视图共享一个 `$errors` 变量。当应用了此中间件时，你的视图中将始终存在 `$errors` 变量，使你可以放心地假设 `$errors` 变量始终已定义并可以安全使用。`$errors` 变量将是 `Illuminate\Support\MessageBag` 的一个实例。关于如何操作此对象的更多信息，请[查阅其文档](#working-with-error-messages)。

因此，在我们的示例中，当验证失败时，用户将被重定向到控制器的 `create` 方法，从而允许我们在视图中显示错误消息：

```blade
<!-- /resources/views/post/create.blade.php -->

<h1>Create Post</h1>

@if ($errors->any())
    <div class="alert alert-danger">
        <ul>
            @foreach ($errors->all() as $error)
                <li>{{ $error }}</li>
            @endforeach
        </ul>
    </div>
@endif

<!-- Create Post Form -->
```

<a id="quick-customizing-the-error-messages" name="quick-customizing-the-error-messages"></a>
#### 自定义错误消息

Laravel 的每条内置验证规则都有一条错误消息，位于应用程序的 `lang/en/validation.php` 文件中。如果你的应用程序没有 `lang` 目录，可以使用 `lang:publish` Artisan 命令指示 Laravel 创建它。

在 `lang/en/validation.php` 文件中，你会找到每条验证规则对应的翻译条目。你可以根据应用程序的需要自由更改或修改这些消息。

此外，你还可以将该文件复制到其他语言目录，以便为应用程序的语言翻译这些消息。要了解有关 Laravel 本地化的更多信息，请查看完整的[本地化文档](/php/docs/13.x/localization)。

> [!NOTE]
> 默认情况下，Laravel 应用骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令将其发布。

<a id="quick-xhr-requests-and-validation" name="quick-xhr-requests-and-validation"></a>
#### XHR 请求与验证

在此示例中，我们使用传统表单向应用程序发送数据。然而，许多应用程序会接收来自 JavaScript 驱动的前端的 XHR 请求。在 XHR 请求期间使用 `validate` 方法时，Laravel 不会生成重定向响应。相反，Laravel 会生成一个[包含所有验证错误的 JSON 响应](#validation-error-response-format)。该 JSON 响应将随 422 HTTP 状态码一起发送。

<a id="the-at-error-directive" name="the-at-error-directive"></a>
#### `@error` 指令

你可以使用 `@error` [Blade](/php/docs/13.x/blade) 指令快速判断给定属性是否存在验证错误消息。在 `@error` 指令内部，你可以输出 `$message` 变量来显示错误消息：

```blade
<!-- /resources/views/post/create.blade.php -->

<label for="title">Post Title</label>

<input
    id="title"
    type="text"
    name="title"
    class="@error('title') is-invalid @enderror"
/>

@error('title')
    <div class="alert alert-danger">{{ $message }}</div>
@enderror
```

如果你正在使用[命名错误包](#named-error-bags)，可以将错误包的名称作为第二个参数传递给 `@error` 指令：

```blade
<input ... class="@error('title', 'post') is-invalid @enderror">
```

<a id="repopulating-forms" name="repopulating-forms"></a>
### 回填表单数据

当 Laravel 因验证错误生成重定向响应时，框架会自动[将请求的所有输入数据闪存到 Session 中](/php/docs/13.x/session#flash-data)。这样做的目的是让你可以在下一次请求期间方便地访问这些输入，并重新填充用户尝试提交的表单。

要从上一次请求中检索闪存的输入，请在 `Illuminate\Http\Request` 实例上调用 `old` 方法。`old` 方法会从 [Session](/php/docs/13.x/session) 中提取先前闪存的输入数据：

```php
$title = $request->old('title');
```

Laravel 还提供了一个全局 `old` 辅助函数。如果你在 [Blade 模板](/php/docs/13.x/blade)中显示旧输入，使用 `old` 辅助函数来回填表单会更加方便。如果给定字段没有旧输入，则会返回 `null`：

```blade
<input type="text" name="title" value="{{ old('title') }}">
```

<a id="a-note-on-optional-fields" name="a-note-on-optional-fields"></a>
### 关于可选字段的说明

默认情况下，Laravel 在应用程序的全局中间件栈中包含了 `TrimStrings` 和 `ConvertEmptyStringsToNull` 中间件。正因如此，如果你不希望验证器将 `null` 值视为无效，通常需要将“可选”请求字段标记为 `nullable`。例如：

```php
$request->validate([
    'title' => ['required', 'unique:posts', 'max:255'],
    'body' => ['required'],
    'publish_at' => ['nullable', 'date'],
]);
```

在此示例中，我们指定 `publish_at` 字段既可以是 `null`，也可以是有效的日期表示。如果规则定义中没有添加 `nullable` 修饰符，验证器就会将 `null` 视为无效日期。
<a id="validation-error-response-format" name="validation-error-response-format"></a>
### 验证错误响应格式

当你的应用程序抛出 `Illuminate\Validation\ValidationException` 异常，且传入的 HTTP 请求期望获得 JSON 响应时，Laravel 会自动为你格式化错误消息，并返回一个 `422 Unprocessable Entity` HTTP 响应。

下面你可以查看验证错误的 JSON 响应格式示例。请注意，嵌套的错误键会被扁平化为“点（dot）”表示法格式：

```json
{
    "message": "The team name field must be a string. (and 4 more errors)",
    "errors": {
        "team_name": [
            "The team name field must be a string.",
            "The team name field must be at least 1 characters."
        ],
        "authorization.role": [
            "The selected authorization.role is invalid."
        ],
        "users.0.email": [
            "The users.0.email field is required."
        ],
        "users.2.email": [
            "The users.2.email field must be a valid email address."
        ]
    }
}
```

<a id="form-request-validation" name="form-request-validation"></a>
## 表单请求验证

<a id="creating-form-requests" name="creating-form-requests"></a>
### 创建表单请求

对于更复杂的验证场景，你可能希望创建一个“表单请求（form request）”。表单请求是自定义的请求类，封装了自身的验证和授权逻辑。要创建表单请求类，可以使用 `make:request` Artisan CLI 命令：

```shell
php artisan make:request StorePostRequest
```

生成的表单请求类将放置在 `app/Http/Requests` 目录中。如果该目录不存在，运行 `make:request` 命令时将会自动创建它。Laravel 生成的每个表单请求都有两个方法：`authorize` 和 `rules`。

正如你可能猜到的，`authorize` 方法负责确定当前已认证的用户是否可以执行该请求所代表的操作，而 `rules` 方法则返回应用于该请求数据的验证规则：

```php
/**
 * Get the validation rules that apply to the request.
 *
 * @return array<string, \Illuminate\Contracts\Validation\ValidationRule|array<mixed>|string>
 */
public function rules(): array
{
    return [
        'title' => ['required', 'unique:posts', 'max:255'],
        'body' => ['required'],
    ];
}
```

> [!NOTE]
> 你可以在 `rules` 方法的签名中为任何所需的依赖项添加类型提示。它们将自动通过 Laravel [服务容器](/php/docs/13.x/container)解析。

那么，这些验证规则是如何评估的呢？你只需在控制器方法上对该请求进行类型提示。传入的表单请求会在控制器方法被调用之前进行验证，这意味着你无需在控制器中杂乱地编写任何验证逻辑：

```php
/**
 * Store a new blog post.
 */
public function store(StorePostRequest $request): RedirectResponse
{
    // The incoming request is valid...

    // Retrieve the validated input data...
    $validated = $request->validated();

    // Retrieve a portion of the validated input data...
    $validated = $request->safe()->only(['name', 'email']);
    $validated = $request->safe()->except(['name', 'email']);

    // Store the blog post...

    return redirect('/posts');
}
```

如果验证失败，将会生成一个重定向响应，将用户发送回其之前的位置。错误消息也会被闪存到会话（session）中，以便用于显示。如果该请求是 XHR 请求，则会向用户返回一个状态码为 422 的 HTTP 响应，其中包含[验证错误的 JSON 表示形式](#validation-error-response-format)。

> [!NOTE]
> 需要为基于 Inertia 构建的 Laravel 前端添加实时表单请求验证吗？请查看 [Laravel Precognition](/php/docs/13.x/precognition)。

<a id="performing-additional-validation-on-form-requests" name="performing-additional-validation-on-form-requests"></a>
#### 执行额外验证

有时你需要在初始验证完成后执行额外的验证。你可以使用表单请求的 `after` 方法来实现这一点。

`after` 方法应返回一个由可调用对象（callable）或闭包组成的数组，这些可调用对象或闭包将在验证完成后被调用。传入的可调用对象会接收一个 `Illuminate\Validation\Validator` 实例，使你能够在必要时添加额外的错误消息：

```php
use Illuminate\Validation\Validator;

/**
 * Get the "after" validation callables for the request.
 */
public function after(): array
{
    return [
        function (Validator $validator) {
            if ($this->somethingElseIsInvalid()) {
                $validator->errors()->add(
                    'field',
                    'Something is wrong with this field!'
                );
            }
        }
    ];
}
```

如前所述，`after` 方法返回的数组中也可以包含可调用类（invokable classes）。这些类的 `__invoke` 方法将接收一个 `Illuminate\Validation\Validator` 实例：

```php
use App\Validation\ValidateShippingTime;
use App\Validation\ValidateUserStatus;
use Illuminate\Validation\Validator;

/**
 * Get the "after" validation callables for the request.
 */
public function after(): array
{
    return [
        new ValidateUserStatus,
        new ValidateShippingTime,
        function (Validator $validator) {
            //
        }
    ];
}
```

<a id="request-stopping-on-first-validation-rule-failure" name="request-stopping-on-first-validation-rule-failure"></a>
#### 在首次验证失败时停止

通过向你的请求类添加 `StopOnFirstFailure` 属性（attribute），你可以通知验证器：一旦发生单个验证失败，就应停止验证所有属性：

```php
<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\Attributes\StopOnFirstFailure;
use Illuminate\Foundation\Http\FormRequest;

#[StopOnFirstFailure]
class StorePostRequest extends FormRequest
{
    // ...
}
```

<a id="request-failing-on-unknown-fields" name="request-failing-on-unknown-fields"></a>
#### 对未知字段校验失败

通过向你的请求类添加 `FailOnUnknownFields` 属性，你可以指示 Laravel 拒绝任何未在请求验证规则中定义的传入字段：

```php
<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\Attributes\FailOnUnknownFields;
use Illuminate\Foundation\Http\FormRequest;

#[FailOnUnknownFields]
class StorePostRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'title' => ['required', 'string'],
            'body' => ['required', 'string'],
        ];
    }
}
```

你也可以在 `AppServiceProvider` 中为所有表单请求全局启用此行为：

```php
use Illuminate\Foundation\Http\FormRequest;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    FormRequest::failOnUnknownFields();
}
```

如果需要，你可以向该属性传入 `false`，为特定请求禁用此行为：

```php
#[FailOnUnknownFields(false)]
class PublicWebhookRequest extends FormRequest
{
    // ...
}
```

拒绝未知字段可以防止意外的输入键流入应用程序的更深层，从而针对类似批量赋值（mass-assignment）的问题提供额外保护。不过，你仍应配置模型的 `$fillable` / `$guarded` 属性，并仅持久化受信任的、经过验证的输入。

<a id="customizing-the-redirect-location" name="customizing-the-redirect-location"></a>
#### 自定义重定向位置

当表单请求验证失败时，将会生成一个重定向响应，将用户发送回其之前的位置。不过，你可以自由地自定义此行为。为此，你可以在表单请求上使用 `RedirectTo` 属性：

```php
<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\Attributes\RedirectTo;
use Illuminate\Foundation\Http\FormRequest;

#[RedirectTo('/dashboard')]
class StorePostRequest extends FormRequest
{
    // ...
}
```

或者，如果你想将用户重定向到命名路由，可以改用 `RedirectToRoute` 属性：

```php
<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\Attributes\RedirectToRoute;
use Illuminate\Foundation\Http\FormRequest;

#[RedirectToRoute('dashboard')]
class StorePostRequest extends FormRequest
{
    // ...
}
```

<a id="customizing-the-error-bag" name="customizing-the-error-bag"></a>
#### 自定义错误包

当表单请求验证失败时，错误消息会被闪存到 `default` 错误包中。如果你需要将错误消息存储在不同的[命名错误包](#named-error-bags)中，可以在表单请求上使用 `ErrorBag` 属性：

```php
<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\Attributes\ErrorBag;
use Illuminate\Foundation\Http\FormRequest;

#[ErrorBag('login')]
class LoginRequest extends FormRequest
{
    // ...
}
```

<a id="authorizing-form-requests" name="authorizing-form-requests"></a>
### 授权表单请求

表单请求类还包含一个 `authorize` 方法。在该方法中，你可以确定已认证的用户是否确实有权更新给定的资源。例如，你可以判断用户是否确实拥有他们正尝试更新的博客评论。通常，你会在该方法中与你的[授权 Gate 和策略](/php/docs/13.x/authorization)进行交互：

```php
use App\Models\Comment;

/**
 * Determine if the user is authorized to make this request.
 */
public function authorize(): bool
{
    $comment = Comment::find($this->route('comment'));

    return $comment && $this->user()->can('update', $comment);
}
```

由于所有表单请求都继承自 Laravel 的基础请求类，因此我们可以使用 `user` 方法来访问当前已认证的用户。另外，请注意上面示例中对 `route` 方法的调用。该方法允许你访问正在被调用的路由上定义的 URI 参数，例如下面示例中的 `{comment}` 参数：

```php
Route::post('/comment/{comment}');
```

因此，如果你的应用程序使用了[路由模型绑定](/php/docs/13.x/routing#route-model-binding)，你可以通过将解析后的模型作为请求的属性来访问，从而使你的代码更加简洁：

```php
return $this->user()->can('update', $this->comment);
```

如果 `authorize` 方法返回 `false`，系统将自动返回状态码为 403 的 HTTP 响应，且你的控制器方法将不会执行。

如果你打算在应用程序的其他部分处理该请求的授权逻辑，可以完全移除 `authorize` 方法，或者直接返回 `true`：

```php
/**
 * Determine if the user is authorized to make this request.
 */
public function authorize(): bool
{
    return true;
}
```

> [!NOTE]
> 你可以在 `authorize` 方法的签名中为任何所需的依赖项添加类型提示。它们将自动通过 Laravel [服务容器](/php/docs/13.x/container)解析。

<a id="customizing-the-error-messages" name="customizing-the-error-messages"></a>
### 自定义错误消息

你可以通过重写 `messages` 方法来自定义表单请求所使用的错误消息。该方法应返回一个由“属性 / 规则”键值对及其对应错误消息组成的数组：

```php
/**
 * Get the error messages for the defined validation rules.
 *
 * @return array<string, string>
 */
public function messages(): array
{
    return [
        'title.required' => 'A title is required',
        'body.required' => 'A message is required',
    ];
}
```

<a id="customizing-the-validation-attributes" name="customizing-the-validation-attributes"></a>
#### 自定义验证属性名称

Laravel 的许多内置验证规则错误消息都包含一个 `:attribute` 占位符。如果你希望将验证消息中的 `:attribute` 占位符替换为自定义的属性名称，可以通过重写 `attributes` 方法来指定自定义名称。该方法应返回一个由“属性 / 名称”键值对组成的数组：

```php
/**
 * Get custom attributes for validator errors.
 *
 * @return array<string, string>
 */
public function attributes(): array
{
    return [
        'email' => 'email address',
    ];
}
```

<a id="preparing-input-for-validation" name="preparing-input-for-validation"></a>
### 为验证准备输入数据

如果你需要在应用验证规则之前准备或清理请求中的任何数据，可以使用 `prepareForValidation` 方法：

```php
use Illuminate\Support\Str;

/**
 * Prepare the data for validation.
 */
protected function prepareForValidation(): void
{
    $this->merge([
        'slug' => Str::slug($this->slug),
    ]);
}
```

同样，如果你需要在验证完成后对任何请求数据进行规范化处理，可以使用 `passedValidation` 方法：

```php
/**
 * Handle a passed validation attempt.
 */
protected function passedValidation(): void
{
    $this->replace(['name' => 'Taylor']);
}
```

<a id="manually-creating-validators" name="manually-creating-validators"></a>
## 手动创建验证器

如果你不想使用请求上的 `validate` 方法，可以使用 `Validator` [门面](/php/docs/13.x/facades)手动创建一个验证器实例。该门面上的 `make` 方法会生成一个新的验证器实例：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Validator;

class PostController extends Controller
{
    /**
     * Store a new blog post.
     */
    public function store(Request $request): RedirectResponse
    {
        $validator = Validator::make($request->all(), [
            'title' => ['required', 'unique:posts', 'max:255'],
            'body' => ['required'],
        ]);

        if ($validator->fails()) {
            return redirect('/post/create')
                ->withErrors($validator)
                ->withInput();
        }

        // Retrieve the validated input...
        $validated = $validator->validated();

        // Retrieve a portion of the validated input...
        $validated = $validator->safe()->only(['name', 'email']);
        $validated = $validator->safe()->except(['name', 'email']);

        // Store the blog post...

        return redirect('/posts');
    }
}
```

传递给 `make` 方法的第一个参数是待验证的数据。第二个参数是应应用于该数据的验证规则数组。

在确定请求验证失败后，你可以使用 `withErrors` 方法将错误消息闪存到会话中。使用此方法时，`$errors` 变量会在重定向后自动共享给你的视图，方便你轻松地将其展示给用户。`withErrors` 方法接收一个验证器、一个 `MessageBag` 或一个 PHP `array`。

#### 在首次验证失败时停止

`stopOnFirstFailure` 方法会通知验证器：一旦发生单个验证失败，就应停止验证所有属性：

```php
if ($validator->stopOnFirstFailure()->fails()) {
    // ...
}
```

<a id="automatic-redirection" name="automatic-redirection"></a>
### 自动重定向

如果你想手动创建一个验证器实例，但仍希望利用 HTTP 请求的 `validate` 方法所提供的自动重定向功能，可以在现有的验证器实例上调用 `validate` 方法。如果验证失败，用户将被自动重定向，或者在 XHR 请求的情况下，[将返回 JSON 响应](#validation-error-response-format)：

```php
Validator::make($request->all(), [
    'title' => ['required', 'unique:posts', 'max:255'],
    'body' => ['required'],
])->validate();
```

如果验证失败，你可以使用 `validateWithBag` 方法将错误消息存储在一个[命名错误包](#named-error-bags)中：

```php
Validator::make($request->all(), [
    'title' => ['required', 'unique:posts', 'max:255'],
    'body' => ['required'],
])->validateWithBag('post');
```

<a id="named-error-bags" name="named-error-bags"></a>
### 命名错误包

如果单个页面上有多个表单，你可能希望为包含验证错误的 `MessageBag` 命名，以便你能够获取特定表单的错误消息。为此，请将名称作为第二个参数传递给 `withErrors`：

```php
return redirect('/register')->withErrors($validator, 'login');
```

然后，你可以从 `$errors` 变量中访问该命名的 `MessageBag` 实例：

```blade
{{ $errors->login->first('email') }}
```

<a id="manual-customizing-the-error-messages" name="manual-customizing-the-error-messages"></a>
### 自定义错误消息

如果需要，你可以提供自定义的错误消息，让验证器实例使用它们来替代 Laravel 提供的默认错误消息。有多种方式可以指定自定义消息。首先，你可以将自定义消息作为第三个参数传递给 `Validator::make` 方法：

```php
$validator = Validator::make($input, $rules, $messages = [
    'required' => 'The :attribute field is required.',
]);
```

在此示例中，`:attribute` 占位符将被替换为正在验证的字段的实际名称。你也可以在验证消息中使用其他占位符。例如：

```php
$messages = [
    'same' => 'The :attribute and :other must match.',
    'size' => 'The :attribute must be exactly :size.',
    'between' => 'The :attribute value :input is not between :min - :max.',
    'in' => 'The :attribute must be one of the following types: :values',
];
```
<a id="specifying-a-custom-message-for-a-given-attribute" name="specifying-a-custom-message-for-a-given-attribute"></a>
#### 为指定属性指定自定义消息

有时你可能希望仅为特定属性指定自定义错误消息。你可以使用“点”表示法来实现。先指定属性名称，然后跟上验证规则：

```php
$messages = [
    'email.required' => 'We need to know your email address!',
];
```

<a id="specifying-custom-attribute-values" name="specifying-custom-attribute-values"></a>
#### 指定自定义属性值

Laravel 的许多内置错误消息都包含一个 `:attribute` 占位符，它会被替换为正在验证的字段或属性的名称。要为特定字段自定义用于替换这些占位符的值，你可以将自定义属性数组作为第四个参数传递给 `Validator::make` 方法：

```php
$validator = Validator::make($input, $rules, $messages, [
    'email' => 'email address',
]);
```

<a id="performing-additional-validation" name="performing-additional-validation"></a>
### 执行额外验证

有时你需要在初始验证完成后执行额外的验证。你可以使用验证器的 `after` 方法来实现这一点。`after` 方法接受一个闭包或可调用对象数组，它们将在验证完成后被调用。传入的可调用对象会接收一个 `Illuminate\Validation\Validator` 实例，使你能够在必要时添加额外的错误消息：

```php
use Illuminate\Support\Facades\Validator;

$validator = Validator::make(/* ... */);

$validator->after(function ($validator) {
    if ($this->somethingElseIsInvalid()) {
        $validator->errors()->add(
            'field', 'Something is wrong with this field!'
        );
    }
});

if ($validator->fails()) {
    // ...
}
```

如前所述，`after` 方法也接受可调用对象数组，如果你的“验证后”逻辑封装在可调用类中，这会特别方便；这些类将通过其 `__invoke` 方法接收一个 `Illuminate\Validation\Validator` 实例：

```php
use App\Validation\ValidateShippingTime;
use App\Validation\ValidateUserStatus;

$validator->after([
    new ValidateUserStatus,
    new ValidateShippingTime,
    function ($validator) {
        // ...
    },
]);
```

<a id="working-with-validated-input" name="working-with-validated-input"></a>
## 处理已验证的输入

使用表单请求或手动创建的验证器实例验证传入的请求数据后，你可能希望获取实际经过验证的传入请求数据。这可以通过多种方式实现。首先，你可以在表单请求或验证器实例上调用 `validated` 方法。该方法返回一个包含已验证数据的数组：

```php
$validated = $request->validated();

$validated = $validator->validated();
```

或者，你也可以在表单请求或验证器实例上调用 `safe` 方法。该方法返回一个 `Illuminate\Support\ValidatedInput` 实例。该对象公开了 `only`、`except` 和 `all` 方法，用于获取已验证数据的子集或完整的已验证数据数组：

```php
$validated = $request->safe()->only(['name', 'email']);

$validated = $request->safe()->except(['name', 'email']);

$validated = $request->safe()->all();
```

此外，还可以像数组一样遍历和访问 `Illuminate\Support\ValidatedInput` 实例：

```php
// Validated data may be iterated...
foreach ($request->safe() as $key => $value) {
    // ...
}

// Validated data may be accessed as an array...
$validated = $request->safe();

$email = $validated['email'];
```

如果你想向已验证数据中添加额外字段，可以调用 `merge` 方法：

```php
$validated = $request->safe()->merge(['name' => 'Taylor Otwell']);
```

如果你想以[集合](/php/docs/13.x/collections)实例的形式获取已验证数据，可以调用 `collect` 方法：

```php
$collection = $request->safe()->collect();
```

<a id="working-with-error-messages" name="working-with-error-messages"></a>
## 处理错误消息

在 `Validator` 实例上调用 `errors` 方法后，你将收到一个 `Illuminate\Support\MessageBag` 实例，它提供了各种处理错误消息的便捷方法。自动提供给所有视图的 `$errors` 变量也是 `MessageBag` 类的实例。

<a id="retrieving-the-first-error-message-for-a-field" name="retrieving-the-first-error-message-for-a-field"></a>
#### 获取字段的第一条错误消息

要获取给定字段的第一条错误消息，请使用 `first` 方法：

```php
$errors = $validator->errors();

echo $errors->first('email');
```

<a id="retrieving-all-error-messages-for-a-field" name="retrieving-all-error-messages-for-a-field"></a>
#### 获取字段的所有错误消息

如果你需要获取给定字段的所有消息数组，请使用 `get` 方法：

```php
foreach ($errors->get('email') as $message) {
    // ...
}
```

如果你正在验证数组表单字段，可以使用 `*` 字符获取每个数组元素的所有消息：

```php
foreach ($errors->get('attachments.*') as $message) {
    // ...
}
```

<a id="retrieving-all-error-messages-for-all-fields" name="retrieving-all-error-messages-for-all-fields"></a>
#### 获取所有字段的所有错误消息

要获取所有字段的所有消息数组，请使用 `all` 方法：

```php
foreach ($errors->all() as $message) {
    // ...
}
```

<a id="determining-if-messages-exist-for-a-field" name="determining-if-messages-exist-for-a-field"></a>
#### 判断字段是否存在错误消息

`has` 方法可用于判断给定字段是否存在任何错误消息：

```php
if ($errors->has('email')) {
    // ...
}
```

<a id="specifying-custom-messages-in-language-files" name="specifying-custom-messages-in-language-files"></a>
### 在语言文件中指定自定义消息

Laravel 的每个内置验证规则都有一条错误消息，位于应用程序的 `lang/en/validation.php` 文件中。如果你的应用程序没有 `lang` 目录，可以使用 `lang:publish` Artisan 命令指示 Laravel 创建该目录。

在 `lang/en/validation.php` 文件中，你可以找到每条验证规则的翻译条目。你可以根据应用程序的需要自由更改或修改这些消息。

此外，你可以将该文件复制到其他语言目录，以将消息翻译为你的应用程序所用语言。要了解有关 Laravel 本地化的更多信息，请查看完整的[本地化文档](/php/docs/13.x/localization)。

> [!NOTE]
> 默认情况下，Laravel 应用程序骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令发布它们。

<a id="custom-messages-for-specific-attributes" name="custom-messages-for-specific-attributes"></a>
#### 特定属性的自定义消息

你可以在应用程序的验证语言文件中自定义用于指定属性和规则组合的错误消息。为此，请将你的自定义消息添加到应用程序的 `lang/xx/validation.php` 语言文件的 `custom` 数组中：

```php
'custom' => [
    'email' => [
        'required' => 'We need to know your email address!',
        'max' => 'Your email address is too long!'
    ],
],
```

<a id="specifying-attribute-in-language-files" name="specifying-attribute-in-language-files"></a>
### 在语言文件中指定属性

Laravel 的许多内置错误消息都包含一个 `:attribute` 占位符，它会被替换为正在验证的字段或属性的名称。如果你希望将验证消息中的 `:attribute` 部分替换为自定义值，可以在 `lang/xx/validation.php` 语言文件的 `attributes` 数组中指定自定义属性名称：

```php
'attributes' => [
    'email' => 'email address',
],
```

> [!NOTE]
> 默认情况下，Laravel 应用程序骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令发布它们。

<a id="specifying-values-in-language-files" name="specifying-values-in-language-files"></a>
### 在语言文件中指定值

Laravel 的部分内置验证规则错误消息包含一个 `:value` 占位符，它会被替换为请求属性的当前值。不过，有时你可能需要将验证消息中的 `:value` 部分替换为该值的自定义表示形式。例如，考虑以下规则，该规则指定当 `payment_type` 的值为 `cc` 时，信用卡号为必填项：

```php
Validator::make($request->all(), [
    'credit_card_number' => ['required_if:payment_type,cc']
]);
```

如果此验证规则失败，将生成以下错误消息：

```text
The credit card number field is required when payment type is cc.
```

与其将 `cc` 显示为支付类型值，你可以通过在 `lang/xx/validation.php` 语言文件中定义一个 `values` 数组来指定更友好的值表示形式：

```php
'values' => [
    'payment_type' => [
        'cc' => 'credit card'
    ],
],
```

> [!NOTE]
> 默认情况下，Laravel 应用程序骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令发布它们。

定义此值后，该验证规则将生成以下错误消息：

```text
The credit card number field is required when payment type is credit card.
```
<a id="available-validation-rules" name="available-validation-rules"></a>
## 可用的验证规则

以下是所有可用验证规则及其功能的列表：

#### 布尔值

<div class="collection-method-list" markdown="1">

[已接受](#rule-accepted)
[条件接受](#rule-accepted-if)
[布尔值](#rule-boolean)
[已拒绝](#rule-declined)
[条件拒绝](#rule-declined-if)

</div>

#### 字符串

<div class="collection-method-list" markdown="1">

[有效 URL](#rule-active-url)
[纯字母](#rule-alpha)
[字母数字与连接符](#rule-alpha-dash)
[字母与数字](#rule-alpha-num)
[ASCII 字符](#rule-ascii)
[确认字段](#rule-confirmed)
[当前密码](#rule-current-password)
[不同于](#rule-different)
[不以指定值开头](#rule-doesnt-start-with)
[不以指定值结尾](#rule-doesnt-end-with)
[电子邮件](#rule-email)
[以指定值结尾](#rule-ends-with)
[枚举](#rule-enum)
[十六进制颜色](#rule-hex-color)
[在列表中](#rule-in)
[IP 地址](#rule-ip)
[JSON](#rule-json)
[小写](#rule-lowercase)
[MAC 地址](#rule-mac)
[最大值](#rule-max)
[最小值](#rule-min)
[不在列表中](#rule-not-in)
[正则表达式](#rule-regex)
[不匹配正则表达式](#rule-not-regex)
[相同](#rule-same)
[大小](#rule-size)
[以指定值开头](#rule-starts-with)
[字符串](#rule-string)
[大写](#rule-uppercase)
[URL](#rule-url)
[ULID](#rule-ulid)
[UUID](#rule-uuid)

</div>

#### 数字

<div class="collection-method-list" markdown="1">

[范围](#rule-between)
[小数](#rule-decimal)
[不同于](#rule-different)
[位数](#rule-digits)
[位数范围](#rule-digits-between)
[大于](#rule-gt)
[大于等于](#rule-gte)
[整数](#rule-integer)
[小于](#rule-lt)
[小于等于](#rule-lte)
[最大值](#rule-max)
[最大位数](#rule-max-digits)
[最小值](#rule-min)
[最小位数](#rule-min-digits)
[倍数](#rule-multiple-of)
[数值](#rule-numeric)
[相同](#rule-same)
[大小](#rule-size)

</div>

#### 数组

<div class="collection-method-list" markdown="1">

[数组](#rule-array)
[数组键](#rule-array-keys)
[范围](#rule-between)
[包含](#rule-contains)
[不包含](#rule-doesnt-contain)
[无重复](#rule-distinct)
[在数组中](#rule-in-array)
[在数组键中](#rule-in-array-keys)
[列表](#rule-list)
[最大值](#rule-max)
[最小值](#rule-min)
[大小](#rule-size)

</div>

#### 日期

<div class="collection-method-list" markdown="1">

[晚于](#rule-after)
[晚于或等于](#rule-after-or-equal)
[早于](#rule-before)
[早于或等于](#rule-before-or-equal)
[日期](#rule-date)
[等于日期](#rule-date-equals)
[日期格式](#rule-date-format)
[不同于](#rule-different)
[时区](#rule-timezone)

</div>

#### 文件

<div class="collection-method-list" markdown="1">

[范围](#rule-between)
[图片尺寸](#rule-dimensions)
[编码](#rule-encoding)
[文件扩展名](#rule-extensions)
[文件](#rule-file)
[图片](#rule-image)
[最大值](#rule-max)
[最小值](#rule-min)
[MIME 类型](#rule-mimetypes)
[按扩展名检查 MIME 类型](#rule-mimes)
[大小](#rule-size)

</div>

#### 数据库

<div class="collection-method-list" markdown="1">

[存在于数据库](#rule-exists)
[数据库唯一](#rule-unique)

</div>

#### 实用工具

<div class="collection-method-list" markdown="1">

[任一规则](#rule-anyof)
[遇错停止](#rule-bail)
[排除](#rule-exclude)
[条件排除](#rule-exclude-if)
[除非条件否则排除](#rule-exclude-unless)
[存在任一字段时排除](#rule-exclude-with)
[缺少任一字段时排除](#rule-exclude-without)
[不为空](#rule-filled)
[必须缺失](#rule-missing)
[条件缺失](#rule-missing-if)
[除非条件否则缺失](#rule-missing-unless)
[存在任一字段时缺失](#rule-missing-with)
[存在所有字段时缺失](#rule-missing-with-all)
[可为 null](#rule-nullable)
[必须存在](#rule-present)
[条件存在](#rule-present-if)
[除非条件否则存在](#rule-present-unless)
[存在任一字段时存在](#rule-present-with)
[存在所有字段时存在](#rule-present-with-all)
[禁止](#rule-prohibited)
[条件禁止](#rule-prohibited-if)
[若接受则禁止](#rule-prohibited-if-accepted)
[若拒绝则禁止](#rule-prohibited-if-declined)
[除非条件否则禁止](#rule-prohibited-unless)
[禁止其他字段](#rule-prohibits)
[必填](#rule-required)
[条件必填](#rule-required-if)
[若接受则必填](#rule-required-if-accepted)
[若拒绝则必填](#rule-required-if-declined)
[除非条件否则必填](#rule-required-unless)
[存在任一字段时必填](#rule-required-with)
[存在所有字段时必填](#rule-required-with-all)
[缺少任一字段时必填](#rule-required-without)
[缺少所有字段时必填](#rule-required-without-all)
[必填数组键](#rule-required-array-keys)
[存在时验证](#validating-when-present)

</div>

<a id="rule-builders" name="rule-builders"></a>
### 规则构建器

除了字符串外，许多验证规则还可以通过 `Illuminate\Validation\Rule` 类上的方法来定义。这些方法提供 IDE 自动补全，并且可以与字符串规则结合使用：

```php
use Illuminate\Validation\Rule;

'name' => [Rule::required(), Rule::string()->max(255)],
'terms' => [Rule::accepted()],
'enabled' => [Rule::boolean()],
'website' => [Rule::nullable(), Rule::activeUrl()],
```

方法名采用驼峰命名法，例如 `Rule::hexColor()`、`Rule::macAddress()` 和 `Rule::requiredArrayKeys(['name', 'email'])`。依赖于其他字段的规则接收字段名或比较值作为参数：

```php
'terms' => [Rule::acceptedIf('account_type', ['personal', 'business'])],
'nickname' => [Rule::excludeWith('name')],
'email' => [Rule::requiredWithout(['phone', 'mobile'])],
'settings' => [Rule::presentIf('account_type', 'business')],
```

`acceptedIf`、`declinedIf`、`missingIf`、`missingUnless`、`presentIf` 和 `presentUnless` 方法接受单个比较值或比较值数组。而 `requiredWith`、`requiredWithAll`、`requiredWithout`、`requiredWithoutAll`、`missingWith`、`missingWithAll`、`presentWith`、`presentWithAll` 和 `prohibits` 等方法接受字段名数组或多个字段名参数。

正则表达式也可以使用 `regex` 和 `notRegex` 方法来定义：

```php
'username' => [Rule::required(), Rule::regex('/^[a-z]+$/i')],
'code' => [Rule::notRegex('/^test-/i')],
```

<a id="rule-accepted" name="rule-accepted"></a>
#### accepted

待验证字段的值必须为 `"yes"`、`"on"`、`1`、`"1"`、`true` 或 `"true"`。这在验证“服务条款”同意状态或类似字段时非常有用。

<a id="rule-accepted-if" name="rule-accepted-if"></a>
#### accepted_if:anotherfield,value,...

如果另一个待验证字段等于指定的值，则当前待验证字段的值必须为 `"yes"`、`"on"`、`1`、`"1"`、`true` 或 `"true"`。这在验证“服务条款”同意状态或类似字段时非常有用。

<a id="rule-active-url" name="rule-active-url"></a>
#### active_url

根据 PHP 的 `dns_get_record` 函数检查，待验证字段必须具有有效的 A 或 AAAA 记录。在将所提供 URL 传递给 `dns_get_record` 之前，会使用 PHP 的 `parse_url` 函数提取其主机名。

在测试执行 DNS 查询的验证规则（例如 `active_url` 和 `email:dns`）时，可以使用 `Validator::fakeDnsLookups` 方法。这会模拟 DNS 查询，同时保留这些规则的其他验证行为：

```php
use Illuminate\Support\Facades\Validator;

Validator::fakeDnsLookups();
```

<a id="rule-after" name="rule-after"></a>
#### after:_date_

待验证字段的值必须是晚于给定日期的值。日期将被传递给 PHP 的 `strtotime` 函数，以转换为有效的 `DateTime` 实例：

```php
'start_date' => ['required', 'date', 'after:tomorrow']
```

除了传递由 `strtotime` 解析的日期字符串外，你还可以指定另一个字段来与该日期进行比较：

```php
'finish_date' => ['required', 'date', 'after:start_date']
```

为方便起见，可以使用链式的 `date` 规则构建器来构造基于日期的规则：

```php
use Illuminate\Validation\Rule;

'start_date' => [
    'required',
    Rule::date()->after(today()->addDays(7)),
],
```

`afterToday` 和 `todayOrAfter` 方法可用于以链式方式分别表达日期必须晚于今天，或为今天及之后：

```php
'start_date' => [
    'required',
    Rule::date()->afterToday(),
],
```

<a id="rule-after-or-equal" name="rule-after-or-equal"></a>
#### after\_or\_equal:_date_

待验证字段的值必须晚于或等于给定日期。更多信息请参阅 [after](#rule-after) 规则。

为方便起见，可以使用链式的 `date` 规则构建器来构造基于日期的规则：

```php
use Illuminate\Validation\Rule;

'start_date' => [
    'required',
    Rule::date()->afterOrEqual(today()->addDays(7)),
],
```

<a id="rule-anyof" name="rule-anyof"></a>
#### anyOf

`Rule::anyOf` 验证规则允许你指定待验证字段必须满足给定验证规则集中的任意一个。例如，以下规则将验证 `username` 字段是一个电子邮件地址，或者是一个长度至少为 6 个字符的字母数字字符串（包含短横线）：

```php
use Illuminate\Validation\Rule;

'username' => [
    'required',
    Rule::anyOf([
        ['string', 'email'],
        ['string', 'alpha_dash', 'min:6'],
    ]),
],
```

<a id="rule-alpha" name="rule-alpha"></a>
#### alpha

待验证字段必须完全由包含在 [\p{L}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AL%3A%5D&g=&i=) 和 [\p{M}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AM%3A%5D&g=&i=) 中的 Unicode 字母字符组成。

要将此验证规则限制为 ASCII 范围内的字符（`a-z` 和 `A-Z`），可以向该验证规则提供 `ascii` 选项：

```php
'username' => ['alpha:ascii'],
```

<a id="rule-alpha-dash" name="rule-alpha-dash"></a>
#### alpha_dash

待验证字段必须完全由包含在 [\p{L}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AL%3A%5D&g=&i=)、[\p{M}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AM%3A%5D&g=&i=)、[\p{N}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AN%3A%5D&g=&i=) 中的 Unicode 字母数字字符，以及 ASCII 短横线（`-`）和 ASCII 下划线（`_`）组成。

要将此验证规则限制为 ASCII 范围内的字符（`a-z`、`A-Z` 和 `0-9`），可以向该验证规则提供 `ascii` 选项：

```php
'username' => ['alpha_dash:ascii'],
```

<a id="rule-alpha-num" name="rule-alpha-num"></a>
#### alpha_num

待验证字段必须完全由包含在 [\p{L}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AL%3A%5D&g=&i=)、[\p{M}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AM%3A%5D&g=&i=) 和 [\p{N}](https://util.unicode.org/UnicodeJsps/list-unicodeset.jsp?a=%5B%3AN%3A%5D&g=&i=) 中的 Unicode 字母数字字符组成。

要将此验证规则限制为 ASCII 范围内的字符（`a-z`、`A-Z` 和 `0-9`），可以向该验证规则提供 `ascii` 选项：

```php
'username' => ['alpha_num:ascii'],
```

<a id="rule-array" name="rule-array"></a>
#### array

待验证字段必须是一个 PHP `array`。

当向 `array` 规则提供额外的值时，输入数组中的每个键都必须存在于提供给该规则的值列表中。在下面的示例中，输入数组中的 `admin` 键是无效的，因为它未包含在提供给 `array` 规则的值列表中：

```php
use Illuminate\Support\Facades\Validator;

$input = [
    'user' => [
        'name' => 'Taylor Otwell',
        'username' => 'taylorotwell',
        'admin' => true,
    ],
];

Validator::make($input, [
    'user' => ['array:name,username'],
]);
```

通常情况下，你应该始终指定数组中允许出现的数组键。

<a id="rule-array-keys" name="rule-array-keys"></a>
#### array_keys:_foo_,_bar_,...

待验证字段必须是一个 PHP `array`，且其所有键都包含在给定的列表中。必须至少提供一个键：

```php
'user' => ['array_keys:name,username'],
```

为方便起见，你可以使用 `Rule::arrayKeys` 方法：

```php
'user' => [Rule::arrayKeys('name', 'username')],
```

<a id="rule-ascii" name="rule-ascii"></a>
#### ascii

待验证字段必须完全由 7 位 ASCII 字符组成。
<a id="rule-bail" name="rule-bail"></a>
#### bail

在首次验证失败后停止运行该字段的后续验证规则。

虽然 `bail` 规则只会在遇到验证失败时停止验证特定字段，但 `stopOnFirstFailure` 方法会通知验证器，一旦发生任何单个验证失败，就应停止验证所有属性：

```php
if ($validator->stopOnFirstFailure()->fails()) {
    // ...
}
```

<a id="rule-before" name="rule-before"></a>
#### before:_date_

待验证字段的值必须在指定日期之前。日期将被传入 PHP 的 `strtotime` 函数，以便转换为有效的 `DateTime` 实例。此外，与 [after](#rule-after) 规则类似，也可以将另一个待验证字段的名称作为 `date` 的值提供。

为了方便起见，也可以使用流式的 `date` 规则构造器来构造基于日期的规则：

```php
use Illuminate\Validation\Rule;

'start_date' => [
    'required',
    Rule::date()->before(today()->subDays(7)),
],
```

`beforeToday` 和 `todayOrBefore` 方法可用于以流式方式分别表达日期必须在今天之前，或者在今天及之前：

```php
'start_date' => [
    'required',
    Rule::date()->beforeToday(),
],
```

<a id="rule-before-or-equal" name="rule-before-or-equal"></a>
#### before\_or\_equal:_date_

待验证字段的值必须早于或等于指定日期。日期将被传入 PHP 的 `strtotime` 函数，以便转换为有效的 `DateTime` 实例。此外，与 [after](#rule-after) 规则类似，也可以将另一个待验证字段的名称作为 `date` 的值提供。

为了方便起见，也可以使用流式的 `date` 规则构造器来构造基于日期的规则：

```php
use Illuminate\Validation\Rule;

'start_date' => [
    'required',
    Rule::date()->beforeOrEqual(today()->subDays(7)),
],
```

<a id="rule-between" name="rule-between"></a>
#### between:_min_,_max_

待验证字段的大小必须在给定的 _min_ 和 _max_ 之间（包含边界值）。字符串、数值、数组和文件的评估方式与 [size](#rule-size) 规则相同。

<a id="rule-boolean" name="rule-boolean"></a>
#### boolean

待验证字段必须能够被转换为布尔值。可接受的输入包括 `true`、`false`、`1`、`0`、`"1"` 和 `"0"`。

你可以使用 `strict` 参数，仅在字段值为 `true` 或 `false` 时才将其视为有效：

```php
'foo' => ['boolean:strict']
```

或者，你可以使用 `Rule::boolean` 方法，并传入 `true` 来启用严格验证：

```php
'foo' => [Rule::boolean(true)],
```

<a id="rule-confirmed" name="rule-confirmed"></a>
#### confirmed

待验证字段必须有一个与之匹配的 `{field}_confirmation` 字段。例如，如果待验证字段是 `password`，则输入中必须存在一个与之匹配的 `password_confirmation` 字段。

你也可以传入自定义的确认字段名称。例如，`confirmed:repeat_username` 会期望 `repeat_username` 字段与待验证字段相匹配。

你也可以使用 `Rule::confirmed` 方法，并通过 `customField` 方法指定自定义确认字段：

```php
'username' => [Rule::confirmed()->customField('repeat_username')],
```

<a id="rule-contains" name="rule-contains"></a>
#### contains:_foo_,_bar_,...

待验证字段必须是一个包含所有给定参数值的数组。由于该规则通常需要你对数组执行 `implode`，因此可以使用 `Rule::contains` 方法以流式方式构造该规则：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($data, [
    'roles' => [
        'required',
        'array',
        Rule::contains(['admin', 'editor']),
    ],
]);
```

<a id="rule-doesnt-contain" name="rule-doesnt-contain"></a>
#### doesnt_contain:_foo_,_bar_,...

待验证字段必须是一个不包含任何给定参数值的数组。由于该规则通常需要你对数组执行 `implode`，因此可以使用 `Rule::doesntContain` 方法以流式方式构造该规则：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($data, [
    'roles' => [
        'required',
        'array',
        Rule::doesntContain(['admin', 'editor']),
    ],
]);
```

<a id="rule-current-password" name="rule-current-password"></a>
#### current_password

待验证字段必须与已认证用户的密码相匹配。你可以使用该规则的第一个参数指定一个[身份验证守卫](/php/docs/13.x/authentication)：

```php
'password' => ['current_password:api']
```

或者，你可以使用 `Rule::currentPassword` 方法，并通过 `guard` 方法指定身份验证守卫：

```php
'password' => [Rule::currentPassword()->guard('api')],
```

<a id="rule-date" name="rule-date"></a>
#### date

根据 PHP 的 `strtotime` 函数，待验证字段必须是一个有效的非相对日期。

<a id="rule-date-equals" name="rule-date-equals"></a>
#### date_equals:_date_

待验证字段必须等于指定的日期。日期将被传入 PHP 的 `strtotime` 函数，以便转换为有效的 `DateTime` 实例。

为了方便起见，可以使用流式的 `date` 规则构造器来构造基于日期的规则：

```php
use Illuminate\Validation\Rule;

'start_date' => [Rule::date()->equals('2026-01-01')],
```

`equals` 方法接受日期字符串、`DateTimeInterface` 实例或用于比较的另一个字段名称。

<a id="rule-date-format" name="rule-date-format"></a>
#### date_format:_format_,...

待验证字段必须匹配给定的 _formats_ 之一。在验证字段时，你应当在 `date` 和 `date_format` 中**择一**使用，而不要同时使用。此验证规则支持 PHP 的 [DateTime](https://www.php.net/manual/en/class.datetime.php) 类所支持的所有格式。

为了方便起见，可以使用流式的 `date` 规则构造器来构造基于日期的规则：

```php
use Illuminate\Validation\Rule;

'start_date' => [
    'required',
    Rule::date()->format('Y-m-d'),
],
```

<a id="rule-decimal" name="rule-decimal"></a>
#### decimal:_min_,_max_

待验证字段必须是数值，并且必须包含指定位数的小数：

```php
// Must have exactly two decimal places (9.99)...
'price' => ['decimal:2']

// Must have between 2 and 4 decimal places...
'price' => ['decimal:2,4']
```

<a id="rule-declined" name="rule-declined"></a>
#### declined

待验证字段必须是 `"no"`、`"off"`、`0`、`"0"`、`false` 或 `"false"`。

<a id="rule-declined-if" name="rule-declined-if"></a>
#### declined_if:anotherfield,value,...

如果另一个待验证字段等于指定的值，则当前待验证字段必须是 `"no"`、`"off"`、`0`、`"0"`、`false` 或 `"false"`。

<a id="rule-different" name="rule-different"></a>
#### different:_field_

待验证字段的值必须与 _field_ 不同。

<a id="rule-digits" name="rule-digits"></a>
#### digits:_value_

待验证的整数必须具有精确为 _value_ 的长度。

<a id="rule-digits-between" name="rule-digits-between"></a>
#### digits_between:_min_,_max_

待验证的整数长度必须在给定的 _min_ 和 _max_ 之间。

<a id="rule-dimensions" name="rule-dimensions"></a>
#### dimensions

待验证的文件必须是一张满足规则参数所指定尺寸约束的图片：

```php
'avatar' => ['dimensions:min_width=100,min_height=200']
```

可用的约束条件包括：_min\_width_、_max\_width_、_min\_height_、_max\_height_、_width_、_height_、_ratio_、_min\_ratio_、_max\_ratio_。

_ratio_ 约束应表示为宽度除以高度。这可以通过像 `3/2` 这样的分数或像 `1.5` 这样的浮点数来指定：

```php
'avatar' => ['dimensions:ratio=3/2']
```

_min\_ratio_ 和 _max\_ratio_ 约束可用于定义可接受的宽高比范围：

```php
'avatar' => ['dimensions:min_ratio=1/2,max_ratio=3/2']
```

由于该规则需要多个参数，通常使用 `Rule::dimensions` 方法以流式方式构造该规则会更加方便：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($data, [
    'avatar' => [
        'required',
        Rule::dimensions()
            ->maxWidth(1000)
            ->maxHeight(500)
            ->ratio(3 / 2),
    ],
]);
```

你也可以使用 `minRatio`、`maxRatio` 和 `ratioBetween` 方法以流式方式定义比例约束：

```php
Rule::dimensions()->ratioBetween(min: 1 / 2, max: 3 / 2);
```

<a id="rule-distinct" name="rule-distinct"></a>
#### distinct

在验证数组时，待验证字段不能包含任何重复值：

```php
'foo.*.id' => ['distinct']
```

`distinct` 默认使用宽松的变量比较。如需使用严格比较，可以在验证规则定义中添加 `strict` 参数：

```php
'foo.*.id' => ['distinct:strict']
```

你可以在验证规则的参数中添加 `ignore_case`，使规则忽略大小写差异：

```php
'foo.*.id' => ['distinct:ignore_case']
```

或者，你可以使用 `Rule::distinct` 方法，并根据需要链式调用 `strict` 和 `ignoreCase` 方法：

```php
'foo.*.id' => [Rule::distinct()->strict()->ignoreCase()],
```

<a id="rule-doesnt-start-with" name="rule-doesnt-start-with"></a>
#### doesnt_start_with:_foo_,_bar_,...

待验证字段不能以任何给定的值开头。

<a id="rule-doesnt-end-with" name="rule-doesnt-end-with"></a>
#### doesnt_end_with:_foo_,_bar_,...

待验证字段不能以任何给定的值结尾。

<a id="rule-email" name="rule-email"></a>
#### email

待验证字段必须符合电子邮件地址格式。此验证规则使用 [egulias/email-validator](https://github.com/egulias/EmailValidator) 扩展包来验证电子邮件地址。默认情况下会应用 `RFCValidation` 验证器，但你也可以应用其他验证风格：

```php
'email' => ['email:rfc,dns']
```

上述示例将应用 `RFCValidation` 和 `DNSCheckValidation` 验证。以下是你可以应用的验证风格的完整列表：

<div class="content-list" markdown="1">

- `rfc`: `RFCValidation` - 根据[受支持的 RFC](https://github.com/egulias/EmailValidator?tab=readme-ov-file#supported-rfcs) 验证电子邮件地址。
- `strict`: `NoRFCWarningsValidation` - 根据[受支持的 RFC](https://github.com/egulias/EmailValidator?tab=readme-ov-file#supported-rfcs) 验证电子邮件，当发现警告时（例如末尾点号和多个连续点号）判定为失败。
- `dns`: `DNSCheckValidation` - 确保电子邮件地址的域名具有有效的 MX 记录。
- `spoof`: `SpoofCheckValidation` - 确保电子邮件地址不包含同形异义字符或欺骗性 Unicode 字符。
- `filter`: `FilterEmailValidation` - 确保电子邮件地址根据 PHP 的 `filter_var` 函数是有效的。
- `filter_unicode`: `FilterEmailValidation::unicode()` - 确保电子邮件地址根据 PHP 的 `filter_var` 函数是有效的，同时允许部分 Unicode 字符。

</div>

为了方便起见，可以使用流式规则构造器来构建电子邮件验证规则：

```php
use Illuminate\Validation\Rule;

$request->validate([
    'email' => [
        'required',
        Rule::email()
            ->rfcCompliant(strict: false)
            ->validateMxRecord()
            ->preventSpoofing()
    ],
]);
```

`dns` 验证器会执行真实的 DNS 查询，以确认该地址的域名具有有效的 MX 记录。它不会判断单个邮箱是否存在。

由于你的测试不应依赖实时的 DNS 查询，你可以使用 `Validator::fakeDnsLookups` 方法来[模拟 DNS 查询](#rule-active-url)，同时其他已请求的验证（例如 `rfc`）仍会继续运行：

```php
use Illuminate\Support\Facades\Validator;

Validator::fakeDnsLookups();
```

这使得你的应用在测试期间可以继续使用其现有的验证规则：

```php
'email' => ['required', 'email:rfc,dns'],
```

> [!WARNING]
> `dns` 和 `spoof` 验证器需要 PHP `intl` 扩展。

<a id="rule-encoding" name="rule-encoding"></a>
#### encoding:*encoding_type*

待验证字段必须匹配指定的字符编码。该规则使用 PHP 的 `mb_check_encoding` 函数来验证给定文件或字符串值的编码。为了方便起见，可以使用 Laravel 的流式文件规则构造器来构造 `encoding` 规则：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rules\File;

Validator::validate($input, [
    'attachment' => [
        'required',
        File::types(['csv'])
            ->encoding('utf-8'),
    ],
]);
```

<a id="rule-ends-with" name="rule-ends-with"></a>
#### ends_with:_foo_,_bar_,...

待验证字段必须以给定的值之一结尾。

<a id="rule-enum" name="rule-enum"></a>
#### enum

`Enum` 规则是一个基于类的规则，用于验证待验证字段是否包含有效的枚举值。`Enum` 规则接受枚举类的名称作为其唯一的构造函数参数。在验证原始值时，应向 `Enum` 规则提供一个有支持值的枚举（backed Enum）：

```php
use App\Enums\ServerStatus;
use Illuminate\Validation\Rule;

$request->validate([
    'status' => [Rule::enum(ServerStatus::class)],
]);
```

`Enum` 规则的 `only` 和 `except` 方法可用于限制哪些枚举成员（enum cases）应被视为有效：

```php
Rule::enum(ServerStatus::class)
    ->only([ServerStatus::Pending, ServerStatus::Active]);

Rule::enum(ServerStatus::class)
    ->except([ServerStatus::Pending, ServerStatus::Active]);
```

`when` 方法可用于有条件地修改 `Enum` 规则：

```php
use Illuminate\Support\Facades\Auth;
use Illuminate\Validation\Rule;

Rule::enum(ServerStatus::class)
    ->when(
        Auth::user()->isAdmin(),
        fn ($rule) => $rule->only(...),
        fn ($rule) => $rule->only(...),
    );
```
<a id="rule-exclude" name="rule-exclude"></a>
#### exclude

验证的字段将从 `validate` 和 `validated` 方法返回的请求数据中排除。

<a id="rule-exclude-if" name="rule-exclude-if"></a>
#### exclude_if:_anotherfield_,_value_

如果 _anotherfield_ 字段等于 _value_，则验证的字段将从 `validate` 和 `validated` 方法返回的请求数据中排除。

如果需要复杂的条件排除逻辑，你可以使用 `Rule::excludeIf` 方法。该方法接受一个布尔值或一个闭包。当传入闭包时，该闭包应返回 `true` 或 `false`，以指示是否应排除正在验证的字段：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($request->all(), [
    'role_id' => [Rule::excludeIf($request->user()->is_admin)],
]);

Validator::make($request->all(), [
    'role_id' => [Rule::excludeIf(fn () => $request->user()->is_admin)],
]);
```

<a id="rule-exclude-unless" name="rule-exclude-unless"></a>
#### exclude_unless:_anotherfield_,_value_

除非 _anotherfield_ 字段等于 _value_，否则验证的字段将从 `validate` 和 `validated` 方法返回的请求数据中排除。如果 _value_ 为 `null`（`exclude_unless:name,null`），除非用于比较的字段为 `null` 或该比较字段在请求数据中缺失，否则验证的字段将被排除。

如果需要复杂的条件排除逻辑，你可以使用 `Rule::excludeUnless` 方法。该方法接受一个布尔值或一个闭包。当传入闭包时，该闭包应返回 `true` 或 `false`，以指示是否不应排除正在验证的字段：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($request->all(), [
    'role_id' => [Rule::excludeUnless($request->user()->is_admin)],
]);

Validator::make($request->all(), [
    'role_id' => [Rule::excludeUnless(fn () => $request->user()->is_admin)],
]);
```

<a id="rule-exclude-with" name="rule-exclude-with"></a>
#### exclude_with:_anotherfield_

如果 _anotherfield_ 字段存在，则验证的字段将从 `validate` 和 `validated` 方法返回的请求数据中排除。

<a id="rule-exclude-without" name="rule-exclude-without"></a>
#### exclude_without:_anotherfield_

如果 _anotherfield_ 字段不存在，则验证的字段将从 `validate` 和 `validated` 方法返回的请求数据中排除。

<a id="rule-exists" name="rule-exists"></a>
#### exists:_table_,_column_

验证的字段必须存在于给定的数据库表中。

<a id="basic-usage-of-exists-rule" name="basic-usage-of-exists-rule"></a>
#### Exists 规则的基本用法

```php
'state' => ['exists:states']
```

如果未指定 `column` 选项，则会使用字段名。因此，在此例中，该规则将验证 `states` 数据库表中是否包含一条 `state` 列值与请求中 `state` 属性值相匹配的记录。

<a id="specifying-a-custom-column-name" name="specifying-a-custom-column-name"></a>
#### 指定自定义列名

你可以将验证规则应使用的数据库列名放在数据库表名之后，从而显式指定它：

```php
'state' => ['exists:states,abbreviation']
```

有时，你可能需要为 `exists` 查询指定特定的数据库连接。你可以通过在表名前加上连接名称来实现这一点：

```php
'email' => ['exists:connection.staff,email']
```

你也可以不直接指定表名，而是指定用于确定表名的 Eloquent 模型：

```php
'user_id' => ['exists:App\Models\User,id']
```

如果你想自定义该验证规则执行的查询，可以使用 `Rule` 类来流畅地定义该规则。

```php
use Illuminate\Database\Query\Builder;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($data, [
    'email' => [
        'required',
        Rule::exists('staff')->where(function (Builder $query) {
            $query->where('account_id', 1);
        }),
    ],
]);
```

你可以通过将列名作为第二个参数传递给 `exists` 方法，显式指定由 `Rule::exists` 方法生成的 `exists` 规则应使用的数据库列名：

```php
'state' => [Rule::exists('states', 'abbreviation')],
```

有时，你可能希望验证一组值是否存在于数据库中。你可以通过为被验证的字段同时添加 `exists` 和 [array](#rule-array) 规则来实现：

```php
'states' => ['array', Rule::exists('states', 'abbreviation')],
```

当这两个规则同时分配给一个字段时，Laravel 会自动构建单条查询，以确定所有给定的值是否都存在于指定的表中。

<a id="rule-extensions" name="rule-extensions"></a>
#### extensions:_foo_,_bar_,...

验证的文件必须具有与所列扩展名之一对应的用户指定扩展名：

```php
'photo' => ['required', 'extensions:jpg,png'],
```

> [!WARNING]
> 你永远不应仅凭用户指定的文件扩展名来验证文件。通常应始终将此规则与 [mimes](#rule-mimes) 或 [mimetypes](#rule-mimetypes) 规则结合使用。

<a id="rule-file" name="rule-file"></a>
#### file

验证的字段必须是成功上传的文件。

<a id="rule-filled" name="rule-filled"></a>
#### filled

验证的字段在存在时不能为空。

<a id="rule-gt" name="rule-gt"></a>
#### gt:_field_

验证的字段必须大于给定的 _field_ 或 _value_。两个字段必须属于同一类型。字符串、数值、数组和文件的评估方式与 [size](#rule-size) 规则相同。

<a id="rule-gte" name="rule-gte"></a>
#### gte:_field_

验证的字段必须大于或等于给定的 _field_ 或 _value_。两个字段必须属于同一类型。字符串、数值、数组和文件的评估方式与 [size](#rule-size) 规则相同。

<a id="rule-hex-color" name="rule-hex-color"></a>
#### hex_color

验证的字段必须包含有效的[十六进制](https://developer.mozilla.org/en-US/docs/Web/CSS/hex-color)格式的颜色值。

<a id="rule-image" name="rule-image"></a>
#### image

验证的文件必须是图片（jpg、jpeg、png、bmp、gif、webp、avif、heic 或 heif）。

> [!WARNING]
> 默认情况下，由于可能存在 XSS 漏洞，`image` 规则不允许 SVG 文件。如果你需要允许 SVG 文件，可以向 `image` 规则提供 `allow_svg` 指令（`image:allow_svg`）。

<a id="rule-in" name="rule-in"></a>
#### in:_foo_,_bar_,...

验证的字段必须包含在给定的值列表中。由于该规则通常需要你对数组执行 `implode` 操作，因此可以使用 `Rule::in` 方法流畅地构造该规则：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($data, [
    'zones' => [
        'required',
        Rule::in(['first-zone', 'second-zone']),
    ],
]);
```

当 `in` 规则与 `array` 规则结合使用时，输入数组中的每个值都必须出现在提供给 `in` 规则的值列表中。在下面的示例中，输入数组中的 `LAS` 机场代码无效，因为它不包含在提供给 `in` 规则的机场列表中：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

$input = [
    'airports' => ['NYC', 'LAS'],
];

Validator::make($input, [
    'airports' => [
        'required',
        'array',
    ],
    'airports.*' => Rule::in(['NYC', 'LIT']),
]);
```

<a id="rule-in-array" name="rule-in-array"></a>
#### in_array:_anotherfield_.*

验证的字段必须存在于 _anotherfield_ 的值中。

<a id="rule-in-array-keys" name="rule-in-array-keys"></a>
#### in_array_keys:_value_.*

验证的字段必须是一个数组，且该数组中至少包含一个给定的 _values_ 作为键：

```php
'config' => ['array', 'in_array_keys:timezone']
```

<a id="rule-integer" name="rule-integer"></a>
#### integer

验证的字段必须是整数。

你可以使用 `strict` 参数，仅在字段类型为 `integer` 时才将其视为有效。包含整数值的字符串将被视为无效：

```php
'age' => ['integer:strict']
```

> [!WARNING]
> 此验证规则不会验证输入是否为「integer」变量类型，而仅验证输入是否为 PHP 的 `FILTER_VALIDATE_INT` 规则所接受的类型。如果你需要验证输入是否为数字，请将此规则与 [`numeric` 验证规则](#rule-numeric)结合使用。

<a id="rule-ip" name="rule-ip"></a>
#### ip

验证的字段必须是 IP 地址。

你也可以使用 `Rule::ip` 方法，并可选择将 IP 版本限制为 `4` 或 `6`：

```php
'ip_address' => [Rule::ip()],
'ipv4_address' => [Rule::ip()->version(4)],
'ipv6_address' => [Rule::ip()->version(6)],
```

<a id="ipv4" name="ipv4"></a>
#### ipv4

验证的字段必须是 IPv4 地址。

<a id="ipv6" name="ipv6"></a>
#### ipv6

验证的字段必须是 IPv6 地址。

<a id="rule-json" name="rule-json"></a>
#### json

验证的字段必须是有效的 JSON 字符串。

<a id="rule-lt" name="rule-lt"></a>
#### lt:_field_

验证的字段必须小于给定的 _field_。两个字段必须属于同一类型。字符串、数值、数组和文件的评估方式与 [size](#rule-size) 规则相同。

<a id="rule-lte" name="rule-lte"></a>
#### lte:_field_

验证的字段必须小于或等于给定的 _field_。两个字段必须属于同一类型。字符串、数值、数组和文件的评估方式与 [size](#rule-size) 规则相同。

<a id="rule-lowercase" name="rule-lowercase"></a>
#### lowercase

验证的字段必须为小写。

<a id="rule-list" name="rule-list"></a>
#### list

验证的字段必须是一个列表类型的数组。如果数组的键由从 0 到 `count($array) - 1` 的连续数字组成，则该数组被视为列表。

<a id="rule-mac" name="rule-mac"></a>
#### mac_address

验证的字段必须是 MAC 地址。

<a id="rule-max" name="rule-max"></a>
#### max:_value_

验证的字段必须小于或等于最大值 _value_。字符串、数值、数组和文件的评估方式与 [size](#rule-size) 规则相同。

<a id="rule-max-digits" name="rule-max-digits"></a>
#### max_digits:_value_

验证的整数最大长度必须为 _value_ 位。

<a id="rule-mimetypes" name="rule-mimetypes"></a>
#### mimetypes:_text/plain_,...

验证的文件必须匹配给定的 MIME 类型之一：

```php
'video' => ['mimetypes:video/avi,video/mpeg,video/quicktime'],

'media' => ['mimetypes:image/*,video/*'],
```

为了确定上传文件的 MIME 类型，框架将读取文件内容并尝试猜测其 MIME 类型，这可能与客户端提供的 MIME 类型不同。

<a id="rule-mimes" name="rule-mimes"></a>
#### mimes:_foo_,_bar_,...

验证的文件必须具有与所列扩展名之一对应的 MIME 类型：

```php
'photo' => ['mimes:jpg,bmp,png']
```

即使你只需要指定扩展名，该规则实际上仍会通过读取文件内容并猜测其 MIME 类型来验证文件的 MIME 类型。完整的 MIME 类型及其对应扩展名列表可在以下位置找到：

[https://svn.apache.org/repos/asf/httpd/httpd/trunk/docs/conf/mime.types](https://svn.apache.org/repos/asf/httpd/httpd/trunk/docs/conf/mime.types)

<a id="mime-types-and-extensions" name="mime-types-and-extensions"></a>
#### MIME 类型与扩展名

此验证规则不会验证 MIME 类型与用户为文件指定的扩展名是否一致。例如，即使文件名为 `photo.txt`，`mimes:png` 验证规则仍会将包含有效 PNG 内容的文件视为有效的 PNG 图片。如果你想验证用户为文件指定的扩展名，可以使用 [extensions](#rule-extensions) 规则。

> [!WARNING]
> 如果文件以 `.php` 扩展名存储，通过图片验证并不能阻止该文件作为 PHP 执行。以 GIF 或 JPEG 魔数（magic bytes）开头的文件可以在包含 PHP 载荷的同时通过 `mimes:gif` 或 `mimes:jpg` 验证。存储上传的文件时，请始终使用系统生成的文件名（例如 `hashName()`），并配置你的 Web 服务器以禁止在存储目录内执行 PHP。

<a id="rule-min" name="rule-min"></a>
#### min:_value_

验证的字段必须具有最小值 _value_。字符串、数值、数组和文件的评估方式与 [size](#rule-size) 规则相同。

<a id="rule-min-digits" name="rule-min-digits"></a>
#### min_digits:_value_

验证的整数最小长度必须为 _value_ 位。

<a id="rule-multiple-of" name="rule-multiple-of"></a>
#### multiple_of:_value_

验证的字段必须是 _value_ 的倍数。
<a id="rule-missing" name="rule-missing"></a>
#### missing

待验证的字段不得出现在输入数据中。

<a id="rule-missing-if" name="rule-missing-if"></a>
#### missing_if:_anotherfield_,_value_,...

如果 _anotherfield_ 字段等于任意 _value_，则待验证的字段不得出现。

<a id="rule-missing-unless" name="rule-missing-unless"></a>
#### missing_unless:_anotherfield_,_value_

除非 _anotherfield_ 字段等于任意 _value_，否则待验证的字段不得出现。

<a id="rule-missing-with" name="rule-missing-with"></a>
#### missing_with:_foo_,_bar_,...

*仅当* 指定的其他任意字段存在时，待验证的字段才不得出现。

<a id="rule-missing-with-all" name="rule-missing-with-all"></a>
#### missing_with_all:_foo_,_bar_,...

*仅当* 指定的其他所有字段都存在时，待验证的字段才不得出现。

<a id="rule-not-in" name="rule-not-in"></a>
#### not_in:_foo_,_bar_,...

待验证的字段不得包含在给定的值列表中。可以使用 `Rule::notIn` 方法以流式语法构建该规则：

```php
use Illuminate\Validation\Rule;

Validator::make($data, [
    'toppings' => [
        'required',
        Rule::notIn(['sprinkles', 'cherries']),
    ],
]);
```

<a id="rule-not-regex" name="rule-not-regex"></a>
#### not_regex:_pattern_

待验证的字段不得匹配给定的正则表达式。

在内部，此规则使用 PHP `preg_match` 函数。指定的模式应遵循 `preg_match` 所需的相同格式，因此也必须包含有效的分隔符。例如：`'email' => ['not_regex:/^.+$/i']`。

<a id="rule-nullable" name="rule-nullable"></a>
#### nullable

待验证的字段可以为 `null`。

<a id="rule-numeric" name="rule-numeric"></a>
#### numeric

待验证的字段必须是[数值](https://www.php.net/manual/en/function.is-numeric.php)。

你可以使用 `strict` 参数，仅在字段值为整数或浮点数类型时才视为有效。数字字符串将被视为无效：

```php
'amount' => ['numeric:strict']
```

<a id="rule-present" name="rule-present"></a>
#### present

待验证的字段必须存在于输入数据中。

<a id="rule-present-if" name="rule-present-if"></a>
#### present_if:_anotherfield_,_value_,...

如果 _anotherfield_ 字段等于任意 _value_，则待验证的字段必须存在。

<a id="rule-present-unless" name="rule-present-unless"></a>
#### present_unless:_anotherfield_,_value_

除非 _anotherfield_ 字段等于任意 _value_，否则待验证的字段必须存在。

<a id="rule-present-with" name="rule-present-with"></a>
#### present_with:_foo_,_bar_,...

*仅当* 指定的其他任意字段存在时，待验证的字段才必须存在。

<a id="rule-present-with-all" name="rule-present-with-all"></a>
#### present_with_all:_foo_,_bar_,...

*仅当* 指定的其他所有字段都存在时，待验证的字段才必须存在。

<a id="rule-prohibited" name="rule-prohibited"></a>
#### prohibited

待验证的字段必须缺失或为空。如果字段满足以下条件之一，则被视为“空”：

<div class="content-list" markdown="1">

- 值为 `null`。
- 值为空字符串。
- 值为空数组或空的 `Countable` 对象。
- 值为路径为空的上传文件。

</div>

<a id="rule-prohibited-if" name="rule-prohibited-if"></a>
#### prohibited_if:_anotherfield_,_value_,...

如果 _anotherfield_ 字段等于任意 _value_，则待验证的字段必须缺失或为空。如果字段满足以下条件之一，则被视为“空”：

<div class="content-list" markdown="1">

- 值为 `null`。
- 值为空字符串。
- 值为空数组或空的 `Countable` 对象。
- 值为路径为空的上传文件。

</div>

如果需要复杂的条件禁止逻辑，可以使用 `Rule::prohibitedIf` 方法。该方法接受一个布尔值或一个闭包。传入闭包时，闭包应返回 `true` 或 `false`，以指示是否应禁止待验证的字段：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($request->all(), [
    'role_id' => [Rule::prohibitedIf($request->user()->is_admin)],
]);

Validator::make($request->all(), [
    'role_id' => [Rule::prohibitedIf(fn () => $request->user()->is_admin)],
]);
```
<a id="rule-prohibited-if-accepted" name="rule-prohibited-if-accepted"></a>
#### prohibited_if_accepted:_anotherfield_,...

如果 _anotherfield_ 字段等于 `"yes"`、`"on"`、`1`、`"1"`、`true` 或 `"true"`，则待验证的字段必须缺失或为空。

<a id="rule-prohibited-if-declined" name="rule-prohibited-if-declined"></a>
#### prohibited_if_declined:_anotherfield_,...

如果 _anotherfield_ 字段等于 `"no"`、`"off"`、`0`、`"0"`、`false` 或 `"false"`，则待验证的字段必须缺失或为空。

<a id="rule-prohibited-unless" name="rule-prohibited-unless"></a>
#### prohibited_unless:_anotherfield_,_value_,...

除非 _anotherfield_ 字段等于任意 _value_，否则待验证的字段必须缺失或为空。如果字段满足以下条件之一，则被视为“空”：

<div class="content-list" markdown="1">

- 值为 `null`。
- 值为空字符串。
- 值为空数组或空的 `Countable` 对象。
- 值为路径为空的上传文件。

</div>

如果需要复杂的条件禁止逻辑，可以使用 `Rule::prohibitedUnless` 方法。该方法接受一个布尔值或一个闭包。传入闭包时，闭包应返回 `true` 或 `false`，以指示是否不应禁止待验证的字段：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($request->all(), [
    'role_id' => [Rule::prohibitedUnless($request->user()->is_admin)],
]);

Validator::make($request->all(), [
    'role_id' => [Rule::prohibitedUnless(fn () => $request->user()->is_admin)],
]);
```

<a id="rule-prohibits" name="rule-prohibits"></a>
#### prohibits:_anotherfield_,...

如果待验证的字段未缺失且不为空，则 _anotherfield_ 中的所有字段必须缺失或为空。如果字段满足以下条件之一，则被视为“空”：

<div class="content-list" markdown="1">

- 值为 `null`。
- 值为空字符串。
- 值为空数组或空的 `Countable` 对象。
- 值为路径为空的上传文件。

</div>

<a id="rule-regex" name="rule-regex"></a>
#### regex:_pattern_

待验证的字段必须匹配给定的正则表达式。

在内部，此规则使用 PHP `preg_match` 函数。指定的模式应遵循 `preg_match` 所需的相同格式，因此也必须包含有效的分隔符。例如：`'email' => ['regex:/^.+@.+$/i']`。

<a id="rule-required" name="rule-required"></a>
#### required

待验证的字段必须存在于输入数据中且不为空。如果字段满足以下条件之一，则被视为“空”：

<div class="content-list" markdown="1">

- 值为 `null`。
- 值为空字符串。
- 值为空数组或空的 `Countable` 对象。
- 值为没有路径的上传文件。

</div>

<a id="rule-required-if" name="rule-required-if"></a>
#### required_if:_anotherfield_,_value_,...

如果 _anotherfield_ 字段等于任意 _value_，则待验证的字段必须存在且不为空。

如果想为 `required_if` 规则构建更复杂的条件，可以使用 `Rule::requiredIf` 方法。该方法接受一个布尔值或一个闭包。传入闭包时，闭包应返回 `true` 或 `false`，以指示待验证的字段是否为必填：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($request->all(), [
    'role_id' => [Rule::requiredIf($request->user()->is_admin)],
]);

Validator::make($request->all(), [
    'role_id' => [Rule::requiredIf(fn () => $request->user()->is_admin)],
]);
```

<a id="rule-required-if-accepted" name="rule-required-if-accepted"></a>
#### required_if_accepted:_anotherfield_,...

如果 _anotherfield_ 字段等于 `"yes"`、`"on"`、`1`、`"1"`、`true` 或 `"true"`，则待验证的字段必须存在且不为空。

<a id="rule-required-if-declined" name="rule-required-if-declined"></a>
#### required_if_declined:_anotherfield_,...

如果 _anotherfield_ 字段等于 `"no"`、`"off"`、`0`、`"0"`、`false` 或 `"false"`，则待验证的字段必须存在且不为空。

<a id="rule-required-unless" name="rule-required-unless"></a>
#### required_unless:_anotherfield_,_value_,...

除非 _anotherfield_ 字段等于任意 _value_，否则待验证的字段必须存在且不为空。这也意味着除非 _value_ 为 `null`，否则 _anotherfield_ 必须存在于请求数据中。如果 _value_ 为 `null`（`required_unless:name,null`），则除非比较字段为 `null` 或请求数据中缺少该比较字段，否则待验证的字段将为必填。

如果想为 `required_unless` 规则构建更复杂的条件，可以使用 `Rule::requiredUnless` 方法。该方法接受一个布尔值或一个闭包。传入闭包时，闭包应返回 `true` 或 `false`，以指示待验证的字段是否不为必填：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($request->all(), [
    'role_id' => [Rule::requiredUnless($request->user()->is_admin)],
]);

Validator::make($request->all(), [
    'role_id' => [Rule::requiredUnless(fn () => $request->user()->is_admin)],
]);
```

<a id="rule-required-with" name="rule-required-with"></a>
#### required_with:_foo_,_bar_,...

*仅当* 指定的其他任意字段存在且不为空时，待验证的字段才必须存在且不为空。

<a id="rule-required-with-all" name="rule-required-with-all"></a>
#### required_with_all:_foo_,_bar_,...

*仅当* 指定的其他所有字段都存在且不为空时，待验证的字段才必须存在且不为空。

<a id="rule-required-without" name="rule-required-without"></a>
#### required_without:_foo_,_bar_,...

*仅当* 指定的其他任意字段为空或不存在时，待验证的字段才必须存在且不为空。

<a id="rule-required-without-all" name="rule-required-without-all"></a>
#### required_without_all:_foo_,_bar_,...

*仅当* 指定的其他所有字段都为空或不存在时，待验证的字段才必须存在且不为空。

<a id="rule-required-array-keys" name="rule-required-array-keys"></a>
#### required_array_keys:_foo_,_bar_,...

待验证的字段必须是数组，且必须至少包含指定的键。

<a id="rule-same" name="rule-same"></a>
#### same:_field_

给定的 _field_ 必须与待验证的字段相匹配。

<a id="rule-size" name="rule-size"></a>
#### size:_value_

待验证的字段必须具有与给定 _value_ 相匹配的大小。对于字符串数据，_value_ 对应字符数；对于数值数据，_value_ 对应给定的整数值（该属性还必须具有 `numeric` 或 `integer` 规则）；对于数组，_size_ 对应数组的 `count`；对于文件，_size_ 对应以 KB 为单位的文件大小。下面来看一些示例：

```php
// Validate that a string is exactly 12 characters long...
'title' => ['size:12'];

// Validate that a provided integer equals 10...
'seats' => ['integer', 'size:10'];

// Validate that an array has exactly 5 elements...
'tags' => ['array', 'size:5'];

// Validate that an uploaded file is exactly 512 kilobytes...
'image' => ['file', 'size:512'];
```

<a id="rule-starts-with" name="rule-starts-with"></a>
#### starts_with:_foo_,_bar_,...

待验证的字段必须以给定值之一开头。

<a id="rule-string" name="rule-string"></a>
#### string

待验证的字段必须是字符串。如果希望该字段也允许为 `null`，应为该字段分配 `nullable` 规则。

为了方便起见，也可以使用流式规则构建器 `Rule::string()` 来构建字符串验证规则：

```php
use Illuminate\Validation\Rule;

'title' => [
    'required',
    Rule::string()
        ->min(3)
        ->max(255)
        ->alphaDash(ascii: true),
],
```

字符串规则构建器为常见的字符串约束提供了方法，包括 `alpha`、`alphaDash`、`alphaNumeric`、`ascii`、`between`、`doesntEndWith`、`doesntStartWith`、`endsWith`、`exactly`、`lowercase`、`max`、`min`、`startsWith` 和 `uppercase`。由于该规则构建器支持条件判断（conditionable），你也可以使用 `when` 和 `unless` 方法按条件应用约束。

<a id="rule-timezone" name="rule-timezone"></a>
#### timezone

根据 `DateTimeZone::listIdentifiers` 方法，待验证的字段必须是有效的时区标识符。

也可以向此验证规则提供 [`DateTimeZone::listIdentifiers` 方法所接受的参数](https://www.php.net/manual/en/datetimezone.listidentifiers.php)：

```php
'timezone' => ['required', 'timezone:all'];

'timezone' => ['required', 'timezone:Africa'];

'timezone' => ['required', 'timezone:per_country,US'];
```

或者，你也可以使用 `Rule::timezone` 方法，并将任意 `listIdentifiers` 参数作为数组传入：

```php
'timezone' => [Rule::timezone(['per_country', 'US'])],
```
<a id="rule-unique" name="rule-unique"></a>
#### unique:_table_,_column_

验证的字段不能存在于给定的数据库表中。

**指定自定义表名 / 列名：**

除了直接指定表名外，你还可以指定用于确定表名的 Eloquent 模型：

```php
'email' => ['unique:App\Models\User,email_address']
```

可以使用 `column` 选项来指定该字段对应的数据库列。如果未指定 `column` 选项，则会使用待验证字段的名称。

```php
'email' => ['unique:users,email_address']
```

**指定自定义数据库连接**

有时，你可能需要为验证器执行的数据库查询设置自定义连接。为此，可以在表名前加上连接名称作为前缀：

```php
'email' => ['unique:connection.users,email_address']
```

**强制 Unique 规则忽略给定 ID：**

有时，你可能希望在唯一性验证期间忽略给定的 ID。例如，考虑一个包含用户姓名、电子邮箱地址和所在地区的「更新个人资料」界面。你通常需要验证电子邮箱地址是否唯一。但是，如果用户只修改了姓名字段而没有修改电子邮箱字段，你肯定不希望因为用户本来就是该电子邮箱地址的所有者而抛出验证错误。

为了指示验证器忽略用户的 ID，我们将使用 `Rule` 类来流式地定义规则。

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

Validator::make($data, [
    'email' => [
        'required',
        Rule::unique('users')->ignore($user->id),
    ],
]);
```

> [!WARNING]
> 切勿将任何由用户控制的请求输入传递给 `ignore` 方法。相反，你应该只传递系统生成的唯一 ID，例如来自 Eloquent 模型实例的自增 ID 或 UUID。否则，你的应用程序将容易受到 SQL 注入攻击。

除了向 `ignore` 方法传递模型主键的值之外，你还可以传递整个模型实例。Laravel 会自动从模型中提取主键：

```php
Rule::unique('users')->ignore($user);
```

如果你的数据表使用了除 `id` 之外的主键列名，可以在调用 `ignore` 方法时指定该列名：

```php
Rule::unique('users')->ignore($user->id, 'user_id');
```

默认情况下，`unique` 规则会检查与正在验证的属性同名的列的唯一性。不过，你可以向 `unique` 方法传递另一个列名作为第二个参数：

```php
Rule::unique('users', 'email_address')->ignore($user->id);
```

**添加额外的 Where 子句：**

你可以通过使用 `where` 方法自定义查询来指定额外的查询条件。例如，让我们添加一个查询条件，将查询范围限定为仅搜索 `account_id` 列值为 `1` 的记录：

```php
'email' => Rule::unique('users')->where(fn (Builder $query) => $query->where('account_id', 1))
```

**在唯一性检查中忽略软删除记录：**

默认情况下，unique 规则在判断唯一性时会包含软删除记录。要从唯一性检查中排除软删除记录，可以调用 `withoutTrashed` 方法：

```php
Rule::unique('users')->withoutTrashed();
```

如果你的模型使用除 `deleted_at` 之外的列名来表示软删除记录，可以在调用 `withoutTrashed` 方法时提供该列名：

```php
Rule::unique('users')->withoutTrashed('was_deleted_at');
```

<a id="rule-uppercase" name="rule-uppercase"></a>
#### uppercase

验证的字段必须为大写字母。

<a id="rule-url" name="rule-url"></a>
#### url

验证的字段必须是有效的 URL。

如果你想指定应被视为有效的 URL 协议，可以将协议作为验证规则参数传递：

```php
'url' => ['url:http,https'],

'game' => ['url:minecraft,steam'],
```

或者，你也可以使用 `Rule::url` 方法，通过 `protocols` 方法指定允许的协议：

```php
'url' => [Rule::url()->protocols(['http', 'https'])],
```

<a id="rule-ulid" name="rule-ulid"></a>
#### ulid

验证的字段必须是有效的[通用唯一词典排序标识符](https://github.com/ulid/spec)（ULID）。

<a id="rule-uuid" name="rule-uuid"></a>
#### uuid

验证的字段必须是有效的 RFC 9562（版本 1、3、4、5、6、7 或 8）通用唯一标识符（UUID）。

你还可以按版本验证给定的 UUID 是否符合对应的 UUID 规范：

```php
'uuid' => ['uuid:4']
```

或者，你也可以使用 `Rule::uuid` 方法，并通过 `version` 方法指定 UUID 版本：

```php
'uuid' => [Rule::uuid()->version(4)],
```

<a id="conditionally-adding-rules" name="conditionally-adding-rules"></a>
## 按条件添加规则

<a id="skipping-validation-when-fields-have-certain-values" name="skipping-validation-when-fields-have-certain-values"></a>
#### 当字段具有特定值时跳过验证

有时，你可能希望在另一个字段具有特定值时不验证某个字段。可以使用 `exclude_if` 验证规则来实现这一点。在此示例中，如果 `has_appointment` 字段的值为 `false`，则不会验证 `appointment_date` 和 `doctor_name` 字段：

```php
use Illuminate\Support\Facades\Validator;

$validator = Validator::make($data, [
    'has_appointment' => ['required', 'boolean'],
    'appointment_date' => ['exclude_if:has_appointment,false', 'required', 'date'],
    'doctor_name' => ['exclude_if:has_appointment,false', 'required', 'string'],
]);
```

或者，你也可以使用 `exclude_unless` 规则，除非另一个字段具有特定值，否则不验证给定字段：

```php
$validator = Validator::make($data, [
    'has_appointment' => ['required', 'boolean'],
    'appointment_date' => ['exclude_unless:has_appointment,true', 'required', 'date'],
    'doctor_name' => ['exclude_unless:has_appointment,true', 'required', 'string'],
]);
```

<a id="validating-when-present" name="validating-when-present"></a>
#### 存在时验证

在某些情况下，你可能希望**仅当**字段存在于待验证的数据中时才对其运行验证检查。要快速实现这一点，请将 `sometimes` 规则添加到你的规则列表中：

```php
$validator = Validator::make($data, [
    'email' => ['sometimes', 'required', 'email'],
]);
```

在上面的示例中，只有当 `$data` 数组中存在 `email` 字段时，才会对其进行验证。

> [!NOTE]
> 如果你尝试验证一个始终应该存在但可能为空的字段，请查看[关于可选字段的说明](#a-note-on-optional-fields)。

<a id="complex-conditional-validation" name="complex-conditional-validation"></a>
#### 复杂的条件验证

有时，你可能希望基于更复杂的条件逻辑来添加验证规则。例如，你可能希望仅当另一个字段的值大于 100 时才要求某个字段为必填项。或者，你可能需要在另一个字段存在时才要求两个字段具有指定值。添加这些验证规则并不复杂。首先，使用永远不会改变的_静态规则_创建一个 `Validator` 实例：

```php
use Illuminate\Support\Facades\Validator;

$validator = Validator::make($request->all(), [
    'email' => ['required', 'email'],
    'games' => ['required', 'integer', 'min:0'],
]);
```

假设我们的 Web 应用程序是面向游戏收藏家的。如果一名游戏收藏家注册我们的应用，并且他们拥有超过 100 款游戏，我们希望他们解释为什么拥有这么多游戏。例如，他们可能经营着一家游戏转售商店，或者他们只是喜欢收藏游戏。为了有条件地添加这一要求，我们可以在 `Validator` 实例上使用 `sometimes` 方法。

```php
use Illuminate\Support\Fluent;

$validator->sometimes('reason', ['required', 'max:500'], function (Fluent $input) {
    return $input->games >= 100;
});
```

传递给 `sometimes` 方法的第一个参数是我们要有条件验证的字段名称。第二个参数是我们要添加的规则列表。如果作为第三个参数传递的闭包返回 `true`，则会添加这些规则。这种方法让构建复杂的条件验证变得轻而易举。你甚至可以一次为多个字段添加条件验证：

```php
$validator->sometimes(['reason', 'cost'], 'required', function (Fluent $input) {
    return $input->games >= 100;
});
```

> [!NOTE]
> 传递给闭包的 `$input` 参数将是 `Illuminate\Support\Fluent` 的实例，可用于访问正在验证的输入和文件。

<a id="complex-conditional-array-validation" name="complex-conditional-array-validation"></a>
#### 复杂的条件数组验证

有时，你可能希望根据同一嵌套数组中另一个未知索引的字段来验证某个字段。在这些情况下，你可以让闭包接收第二个参数，该参数将是正在验证的数组中的当前单个元素：

```php
$input = [
    'channels' => [
        [
            'type' => 'email',
            'address' => 'abigail@example.com',
        ],
        [
            'type' => 'url',
            'address' => 'https://example.com',
        ],
    ],
];

$validator->sometimes('channels.*.address', 'email', function (Fluent $input, Fluent $item) {
    return $item->type === 'email';
});

$validator->sometimes('channels.*.address', 'url', function (Fluent $input, Fluent $item) {
    return $item->type !== 'email';
});
```

与传递给闭包的 `$input` 参数一样，当属性数据是数组时，`$item` 参数是 `Illuminate\Support\Fluent` 的实例；否则，它是一个字符串。

<a id="validating-arrays" name="validating-arrays"></a>
## 验证数组

<a id="validating-arrays-intro" name="validating-arrays-intro"></a>
如[数组验证规则文档](#rule-array)所述，`array` 规则接受一个允许的数组键列表。如果数组中存在任何额外的键，验证将会失败：

```php
use Illuminate\Support\Facades\Validator;

$input = [
    'user' => [
        'name' => 'Taylor Otwell',
        'username' => 'taylorotwell',
        'admin' => true,
    ],
];

Validator::make($input, [
    'user' => ['array:name,username'],
]);
```

通常，你应该始终指定数组中允许存在的键。否则，验证器的 `validate` 和 `validated` 方法将返回所有已验证的数据，包括该数组及其所有键，即使这些键没有经过其他嵌套数组验证规则的验证。

<a id="validating-nested-array-input" name="validating-nested-array-input"></a>
### 验证嵌套数组输入

验证基于嵌套数组的表单输入字段并不麻烦。你可以使用「点号表示法」来验证数组中的属性。例如，如果传入的 HTTP 请求包含 `photos[profile]` 字段，你可以像这样验证它：

```php
use Illuminate\Support\Facades\Validator;

$validator = Validator::make($request->all(), [
    'photos.profile' => ['required', 'image'],
]);
```

你也可以验证数组中的每个元素。例如，要验证给定数组输入字段中的每个电子邮件是否唯一，可以执行以下操作：

```php
$validator = Validator::make($request->all(), [
    'users.*.email' => ['email', 'unique:users'],
    'users.*.first_name' => ['required_with:users.*.last_name'],
]);
```

同样，在[语言文件中指定自定义验证消息](#custom-messages-for-specific-attributes)时，你也可以使用 `*` 字符，从而轻松地为基于数组的字段使用单条验证消息：

```php
'custom' => [
    'users.*.email' => [
        'unique' => 'Each user must have a unique email address',
    ]
],
```

<a id="accessing-nested-array-data" name="accessing-nested-array-data"></a>
#### 访问嵌套数组数据

有时，在为属性分配验证规则时，你可能需要访问给定嵌套数组元素的值。可以使用 `Rule::forEach` 方法来实现这一点。`forEach` 方法接受一个闭包，该闭包会在遍历正在验证的数组属性的每一项时被调用，并接收该属性的值以及明确的、完全展开的属性名称。该闭包应返回一个要分配给该数组元素的规则数组：

```php
use App\Rules\HasPermission;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

$validator = Validator::make($request->all(), [
    'companies.*.id' => Rule::forEach(function (string|null $value, string $attribute) {
        return [
            Rule::exists(Company::class, 'id'),
            new HasPermission('manage-company', $value),
        ];
    }),
]);
```

<a id="error-message-indexes-and-positions" name="error-message-indexes-and-positions"></a>
### 错误消息索引和位置

验证数组时，你可能希望在应用程序显示的错误消息中引用验证失败的特定项的索引或位置。为此，你可以在[自定义验证消息](#manual-customizing-the-error-messages)中包含 `:index`（从 `0` 开始）、`:position`（从 `1` 开始）或 `:ordinal-position`（从 `1st` 开始）占位符：

```php
use Illuminate\Support\Facades\Validator;

$input = [
    'photos' => [
        [
            'name' => 'BeachVacation.jpg',
            'description' => 'A photo of my beach vacation!',
        ],
        [
            'name' => 'GrandCanyon.jpg',
            'description' => '',
        ],
    ],
];

Validator::validate($input, [
    'photos.*.description' => ['required'],
], [
    'photos.*.description.required' => 'Please describe photo #:position.',
]);
```

在上述示例中，验证将会失败，用户将看到如下错误提示：_「Please describe photo #2.」_

如有必要，你还可以通过 `second-index`、`second-position`、`third-index`、`third-position` 等来引用更深层嵌套的索引和位置。

```php
'photos.*.attributes.*.string' => 'Invalid attribute for photo #:second-position.',
```

<a id="validating-files" name="validating-files"></a>
## 验证文件

Laravel 提供了多种可用于验证上传文件的验证规则，例如 `mimes`、`image`、`min` 和 `max`。虽然你可以在验证文件时自由地单独指定这些规则，但 Laravel 也提供了一个非常方便的流式文件验证规则构造器：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rules\File;

Validator::validate($input, [
    'attachment' => [
        'required',
        File::types(['mp3', 'wav'])
            ->min(1024)
            ->max(12 * 1024),
    ],
]);
```
<a id="validating-files-file-types" name="validating-files-file-types"></a>
#### 验证文件类型

即使你在调用 `types` 方法时只需要指定扩展名，该方法实际上也会通过读取文件内容并推测其 MIME 类型来验证文件的 MIME 类型。完整的 MIME 类型及其对应扩展名列表可在以下位置找到：

[https://svn.apache.org/repos/asf/httpd/httpd/trunk/docs/conf/mime.types](https://svn.apache.org/repos/asf/httpd/httpd/trunk/docs/conf/mime.types)

<a id="validating-files-file-sizes" name="validating-files-file-sizes"></a>
#### 验证文件大小

为了方便起见，最小和最大文件大小可以指定为带有文件大小单位后缀的字符串。支持 `kb`、`mb`、`gb` 和 `tb` 后缀：

```php
File::types(['mp3', 'wav'])
    ->min('1kb')
    ->max('10mb');
```

<a id="validating-files-image-files" name="validating-files-image-files"></a>
#### 验证图片文件

如果你的应用程序接受用户上传的图片，可以使用 `File` 规则的 `image` 构造方法来确保正在验证的文件是图片（jpg、jpeg、png、bmp、gif、webp、avif、heic 或 heif）。

此外，还可以使用 `dimensions` 规则来限制图片的尺寸：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;
use Illuminate\Validation\Rules\File;

Validator::validate($input, [
    'photo' => [
        'required',
        File::image()
            ->min(1024)
            ->max(12 * 1024)
            ->dimensions(Rule::dimensions()->maxWidth(1000)->maxHeight(500)),
    ],
]);
```

> [!NOTE]
> 有关验证图片尺寸的更多信息，请参阅[尺寸规则文档](#rule-dimensions)。

> [!WARNING]
> 默认情况下，由于可能存在 XSS 漏洞，`image` 规则不允许使用 SVG 文件。如果你需要允许 SVG 文件，可以向 `image` 规则传入 `allowSvg: true`：`File::image(allowSvg: true)`。

<a id="validating-files-image-dimensions" name="validating-files-image-dimensions"></a>
#### 验证图片尺寸

你还可以验证图片的尺寸。例如，要验证上传的图片至少为 1000 像素宽和 500 像素高，可以使用 `dimensions` 规则：

```php
use Illuminate\Validation\Rule;
use Illuminate\Validation\Rules\File;

File::image()->dimensions(
    Rule::dimensions()
        ->maxWidth(1000)
        ->maxHeight(500)
);
```

> [!NOTE]
> 有关验证图片尺寸的更多信息，请参阅[尺寸规则文档](#rule-dimensions)。

<a id="validating-passwords" name="validating-passwords"></a>
## 验证密码

为确保密码具有足够的复杂度，你可以使用 Laravel 的 `Password` 规则对象：

```php
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rules\Password;

$validator = Validator::make($request->all(), [
    'password' => ['required', 'confirmed', Password::min(8)],
]);
```

`Password` 规则对象允许你轻松地为应用程序自定义密码复杂度要求，例如指定密码至少需要包含一个字母、数字、符号或大小写混合字符：

```php
// Require at least 8 characters...
Password::min(8);

// Require at most 256 characters...
Password::min(16)->max(256);

// Require at least one letter...
Password::min(8)->letters();

// Require at least one uppercase and one lowercase letter...
Password::min(8)->mixedCase();

// Require at least one number...
Password::min(8)->numbers();

// Require at least one symbol...
Password::min(8)->symbols();
```

此外，你还可以使用 `uncompromised` 方法来确保密码未在公开的密码数据泄露事件中遭到泄露：

```php
Password::min(8)->uncompromised();
```

在内部，`Password` 规则对象使用 [k-匿名（k-Anonymity）](https://en.wikipedia.org/wiki/K-anonymity)模型，通过 [haveibeenpwned.com](https://haveibeenpwned.com) 服务在不牺牲用户隐私或安全性的前提下判断密码是否已泄露。

默认情况下，如果密码在数据泄露中至少出现过一次，就会被视为已泄露。你可以使用 `uncompromised` 方法的第一个参数来自定义此阈值：

```php
// Ensure the password appears no more than 3 times in the same data leak...
Password::min(8)->uncompromised(3);
```

当然，你可以链式调用上述示例中的所有方法：

```php
Password::min(8)
    ->max(256)
    ->letters()
    ->mixedCase()
    ->numbers()
    ->symbols()
    ->uncompromised();
```

你可以使用 `toPasswordRulesString` 方法将 `Password` 规则对象转换为适用于 HTML `passwordrules` 属性的字符串：

```blade
<input
    type="password"
    name="password"
    autocomplete="new-password"
    passwordrules="{{ Password::defaults()->toPasswordRulesString() }}"
/>
```

<a id="defining-default-password-rules" name="defining-default-password-rules"></a>
#### 定义默认密码规则

你可能会发现在应用程序的一个位置指定密码的默认验证规则非常方便。你可以使用接受闭包的 `Password::defaults` 方法轻松实现这一点。传递给 `defaults` 方法的闭包应返回 Password 规则的默认配置。通常，应在应用程序某个服务提供者的 `boot` 方法中调用 `defaults` 规则：

```php
use Illuminate\Validation\Rules\Password;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Password::defaults(function () {
        $rule = Password::min(8);

        return $this->app->isProduction()
            ? $rule->mixedCase()->uncompromised()
            : $rule;
    });
}
```

然后，当你希望将默认规则应用于正在验证的特定密码时，可以不带参数调用 `defaults` 方法：

```php
'password' => ['required', Password::defaults()],
```

有时，你可能希望在默认密码验证规则之外附加额外的验证规则。你可以使用 `rules` 方法来实现这一点：

```php
use App\Rules\ZxcvbnRule;

Password::defaults(function () {
    $rule = Password::min(8)->rules([new ZxcvbnRule]);

    // ...
});
```

<a id="deriving-rules-from-json-schemas" name="deriving-rules-from-json-schemas"></a>
## 从 JSON Schema 推导规则

如果你的应用程序使用 Laravel 的 [JSON Schema](/php/docs/13.x/ai-sdk#tool-input-schemas) 构建器或原始 JSON Schema 定义（例如 [Laravel MCP](/php/docs/13.x/mcp#tool-input-schemas) 中的工具输入）来描述数据模式，你可以使用 `JsonSchema::rules` 方法从对象模式自动推导出 Laravel 验证规则：

```php
use Illuminate\JsonSchema\JsonSchema;
use Illuminate\Support\Facades\Validator;

$schema = JsonSchema::object(fn ($s) => [
    'name' => $s->string()->max(50)->required(),
    'age' => $s->integer()->min(18),
    'role' => $s->string()->enum(['admin', 'user'])->required(),
]);

$validator = Validator::make($request->all(), JsonSchema::rules($schema));
```

`JsonSchema::rules` 方法也接受原始 JSON Schema 数组：

```php
use Illuminate\JsonSchema\JsonSchema;

$rules = JsonSchema::rules([
    'type' => 'object',
    'properties' => [
        'email' => ['type' => 'string', 'format' => 'email'],
    ],
    'required' => ['email'],
]);

// ['email' => ['required', 'string', 'email']]
```

你可以在 Laravel 接受验证规则的任何地方使用推导出的规则，包括在[表单请求](#creating-form-requests)的 `rules` 方法中：

```php
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\JsonSchema\JsonSchema;

class StoreUserRequest extends FormRequest
{
    /**
     * Get the validation rules that apply to the request.
     *
     * @return array<string, \Illuminate\Contracts\Validation\ValidationRule|array<mixed>|string>
     */
    public function rules(): array
    {
        return JsonSchema::rules(JsonSchema::object(fn ($s) => [
            'name' => $s->string()->max(50)->required(),
            'email' => $s->string()->email()->required(),
        ]));
    }
}
```

<a id="custom-validation-rules" name="custom-validation-rules"></a>
## 自定义验证规则

<a id="using-rule-objects" name="using-rule-objects"></a>
### 使用规则对象

Laravel 提供了多种实用的验证规则；不过，你可能仍希望指定一些自己的规则。注册自定义验证规则的一种方法是使用规则对象。要生成新的规则对象，可以使用 `make:rule` Artisan 命令。让我们使用此命令生成一个验证字符串是否为大写的规则。Laravel 会将新规则放在 `app/Rules` 目录中。如果该目录不存在，Laravel 将在你执行 Artisan 命令创建规则时自动创建它：

```shell
php artisan make:rule Uppercase
```

规则创建后，我们就可以定义它的行为了。一个规则对象只包含一个方法：`validate`。该方法接收属性名称、属性值以及一个在验证失败时应连同验证错误消息一起调用的回调：

```php
<?php

namespace App\Rules;

use Closure;
use Illuminate\Contracts\Validation\ValidationRule;

class Uppercase implements ValidationRule
{
    /**
     * Run the validation rule.
     */
    public function validate(string $attribute, mixed $value, Closure $fail): void
    {
        if (strtoupper($value) !== $value) {
            $fail('The :attribute must be uppercase.');
        }
    }
}
```

定义好规则后，你可以将规则对象的实例与其他验证规则一起传递，从而将其附加到验证器上：

```php
use App\Rules\Uppercase;

$request->validate([
    'name' => ['required', 'string', new Uppercase],
]);
```

#### 翻译验证消息

除了向 `$fail` 闭包提供字面错误消息外，你还可以提供一个[翻译字符串键](/php/docs/13.x/localization)并指示 Laravel 翻译该错误消息：

```php
if (strtoupper($value) !== $value) {
    $fail('validation.uppercase')->translate();
}
```

如有必要，你可以将占位符替换数组和首选语言分别作为第一个和第二个参数传递给 `translate` 方法：

```php
$fail('validation.location')->translate([
    'value' => $this->value,
], 'fr');
```

#### 访问其他数据

如果你的自定义验证规则类需要访问正在验证的所有其他数据，你的规则类可以实现 `Illuminate\Contracts\Validation\DataAwareRule` 接口。该接口要求你的类定义一个 `setData` 方法。Laravel 会在验证开始前自动调用此方法，并传入所有正在验证的数据：

```php
<?php

namespace App\Rules;

use Illuminate\Contracts\Validation\DataAwareRule;
use Illuminate\Contracts\Validation\ValidationRule;

class Uppercase implements DataAwareRule, ValidationRule
{
    /**
     * All of the data under validation.
     *
     * @var array<string, mixed>
     */
    protected $data = [];

    // ...

    /**
     * Set the data under validation.
     *
     * @param  array<string, mixed>  $data
     */
    public function setData(array $data): static
    {
        $this->data = $data;

        return $this;
    }
}
```

或者，如果你的验证规则需要访问执行验证的验证器实例，你可以实现 `ValidatorAwareRule` 接口：

```php
<?php

namespace App\Rules;

use Illuminate\Contracts\Validation\ValidationRule;
use Illuminate\Contracts\Validation\ValidatorAwareRule;
use Illuminate\Validation\Validator;

class Uppercase implements ValidationRule, ValidatorAwareRule
{
    /**
     * The validator instance.
     *
     * @var \Illuminate\Validation\Validator
     */
    protected $validator;

    // ...

    /**
     * Set the current validator.
     */
    public function setValidator(Validator $validator): static
    {
        $this->validator = $validator;

        return $this;
    }
}
```

<a id="using-closures" name="using-closures"></a>
### 使用闭包

如果你在整个应用程序中只需要使用一次某个自定义规则的功能，可以使用闭包代替规则对象。该闭包接收属性名称、属性值以及一个在验证失败时应调用的 `$fail` 回调：

```php
use Illuminate\Support\Facades\Validator;
use Closure;

$validator = Validator::make($request->all(), [
    'title' => [
        'required',
        'max:255',
        function (string $attribute, mixed $value, Closure $fail) {
            if ($value === 'foo') {
                $fail("The {$attribute} is invalid.");
            }
        },
    ],
]);
```

<a id="implicit-rules" name="implicit-rules"></a>
### 隐式规则

默认情况下，当正在验证的属性不存在或包含空字符串时，正常的验证规则（包括自定义规则）不会运行。例如，[unique](#rule-unique) 规则不会针对空字符串运行：

```php
use Illuminate\Support\Facades\Validator;

$rules = ['name' => ['unique:users,name']];

$input = ['name' => ''];

Validator::make($input, $rules)->passes(); // true
```

为了让自定义规则在属性为空时也能运行，该规则必须隐含该属性是必填的。要快速生成新的隐式规则对象，可以使用带 `--implicit` 选项的 `make:rule` Artisan 命令：

```shell
php artisan make:rule Uppercase --implicit
```

> [!WARNING]
> “隐式”规则只是 _隐含_ 该属性是必填的。它是否真正使缺失或为空的属性验证失败，由你自己决定。
