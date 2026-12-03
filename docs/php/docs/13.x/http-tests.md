# HTTP 测试

- [简介](#introduction)
- [发起请求](#making-requests)
    - [自定义请求头](#customizing-request-headers)
    - [Cookie](#cookies)
    - [Session / 身份认证](#session-and-authentication)
    - [调试响应](#debugging-responses)
    - [异常处理](#exception-handling)
- [测试 JSON API](#testing-json-apis)
    - [流畅的 JSON 测试](#fluent-json-testing)
- [测试文件上传](#testing-file-uploads)
- [测试视图](#testing-views)
    - [渲染 Blade 与组件](#rendering-blade-and-components)
- [缓存路由](#caching-routes)
- [可用断言](#available-assertions)
    - [响应断言](#response-assertions)
    - [身份认证断言](#authentication-assertions)
    - [验证断言](#validation-assertions)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 提供了非常流畅的 API，用于向你的应用发起 HTTP 请求并检查响应。例如，看看下面定义的功能测试：

```php tab=Pest
<?php

test('the application returns a successful response', function () {
    $response = $this->get('/');

    $response->assertStatus(200);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic test example.
     */
    public function test_the_application_returns_a_successful_response(): void
    {
        $response = $this->get('/');

        $response->assertStatus(200);
    }
}
```

`get` 方法会向应用发起一个 `GET` 请求，而 `assertStatus` 方法则断言返回的响应应当具有指定的 HTTP 状态码。除了这个简单的断言之外，Laravel 还提供了多种断言，用于检查响应头、响应内容、JSON 结构等。

<a id="making-requests" name="making-requests"></a>
## 发起请求

要向你的应用发起请求，可以在测试中调用 `get`、`post`、`put`、`patch` 或 `delete` 方法。这些方法实际上并不会向你的应用发送「真实的」HTTP 请求，而是在内部模拟整个网络请求。

测试请求方法不会返回 `Illuminate\Http\Response` 实例，而是返回 `Illuminate\Testing\TestResponse` 实例，该实例提供了[各种实用的断言](#available-assertions)，让你可以检查应用的响应：

```php tab=Pest
<?php

test('basic request', function () {
    $response = $this->get('/');

    $response->assertStatus(200);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic test example.
     */
    public function test_a_basic_request(): void
    {
        $response = $this->get('/');

        $response->assertStatus(200);
    }
}
```

通常情况下，你的每个测试应当只向应用发起一次请求。如果在单个测试方法中执行多次请求，可能会出现意料之外的行为。

> [!NOTE]
> 为方便起见，运行测试时会自动禁用 CSRF 中间件。

<a id="customizing-request-headers" name="customizing-request-headers"></a>
### 自定义请求头

你可以使用 `withHeaders` 方法在请求发送到应用之前自定义请求头。该方法允许你向请求中添加任何自定义请求头：

```php tab=Pest
<?php

test('interacting with headers', function () {
    $response = $this->withHeaders([
        'X-Header' => 'Value',
    ])->post('/user', ['name' => 'Sally']);

    $response->assertStatus(201);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic functional test example.
     */
    public function test_interacting_with_headers(): void
    {
        $response = $this->withHeaders([
            'X-Header' => 'Value',
        ])->post('/user', ['name' => 'Sally']);

        $response->assertStatus(201);
    }
}
```

<a id="cookies" name="cookies"></a>
### Cookie

你可以使用 `withCookie` 或 `withCookies` 方法在发起请求前设置 Cookie 值。`withCookie` 方法接收 Cookie 名称和值作为两个参数，而 `withCookies` 方法则接收一个包含名称 / 值对的数组：

```php tab=Pest
<?php

test('interacting with cookies', function () {
    $response = $this->withCookie('color', 'blue')->get('/');

    $response = $this->withCookies([
        'color' => 'blue',
        'name' => 'Taylor',
    ])->get('/');

    //
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_interacting_with_cookies(): void
    {
        $response = $this->withCookie('color', 'blue')->get('/');

        $response = $this->withCookies([
            'color' => 'blue',
            'name' => 'Taylor',
        ])->get('/');

        //
    }
}
```

<a id="session-and-authentication" name="session-and-authentication"></a>
### Session / 身份认证

Laravel 提供了多个辅助方法，用于在 HTTP 测试期间与 Session 进行交互。首先，你可以使用 `withSession` 方法将 Session 数据设置为指定数组。这在向应用发起请求之前预先往 Session 中加载数据时非常有用：

```php tab=Pest
<?php

test('interacting with the session', function () {
    $response = $this->withSession(['banned' => false])->get('/');

    //
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_interacting_with_the_session(): void
    {
        $response = $this->withSession(['banned' => false])->get('/');

        //
    }
}
```

Laravel 的 Session 通常用于维护当前已认证用户的状态。因此，`actingAs` 辅助方法提供了一种简单的方式，将指定用户认证为当前用户。例如，我们可以使用[模型工厂](/php/docs/13.x/eloquent-factories)来生成并认证一个用户：

```php tab=Pest
<?php

use App\Models\User;

test('an action that requires authentication', function () {
    $user = User::factory()->create();

    $response = $this->actingAs($user)
        ->withSession(['banned' => false])
        ->get('/');

    //
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Models\User;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_an_action_that_requires_authentication(): void
    {
        $user = User::factory()->create();

        $response = $this->actingAs($user)
            ->withSession(['banned' => false])
            ->get('/');

        //
    }
}
```

你也可以将守卫（guard）名称作为第二个参数传递给 `actingAs` 方法，以指定用于认证该用户的守卫。传递给 `actingAs` 方法的守卫还将在该测试期间成为默认守卫：

```php
$this->actingAs($user, 'web');
```

如果你想确保请求处于未认证状态，可以使用 `actingAsGuest` 方法：

```php
$this->actingAsGuest();
```

<a id="debugging-responses" name="debugging-responses"></a>
### 调试响应

向应用发起测试请求后，可以使用 `dump`、`dumpHeaders` 和 `dumpSession` 方法来查看并调试响应内容：

```php tab=Pest
<?php

test('basic test', function () {
    $response = $this->get('/');

    $response->dump();
    $response->dumpHeaders();
    $response->dumpSession();
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic test example.
     */
    public function test_basic_test(): void
    {
        $response = $this->get('/');

        $response->dump();
        $response->dumpHeaders();
        $response->dumpSession();
    }
}
```

或者，你也可以使用 `dd`、`ddHeaders`、`ddBody`、`ddJson` 和 `ddSession` 方法来输出响应信息并立即停止执行：

```php tab=Pest
<?php

test('basic test', function () {
    $response = $this->get('/');

    $response->dd();
    $response->ddHeaders();
    $response->ddBody();
    $response->ddJson();
    $response->ddSession();
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic test example.
     */
    public function test_basic_test(): void
    {
        $response = $this->get('/');

        $response->dd();
        $response->ddHeaders();
        $response->ddBody();
        $response->ddJson();
        $response->ddSession();
    }
}
```

<a id="exception-handling" name="exception-handling"></a>
### 异常处理

有时你可能需要测试应用是否抛出了特定的异常。为此，你可以通过 `Exceptions` 门面来「模拟（fake）」异常处理器。模拟异常处理器后，你可以使用 `assertReported` 和 `assertNotReported` 方法对请求期间抛出的异常进行断言：

```php tab=Pest
<?php

use App\Exceptions\InvalidOrderException;
use Illuminate\Support\Facades\Exceptions;

test('exception is thrown', function () {
    Exceptions::fake();

    $response = $this->get('/order/1');

    // Assert an exception was thrown...
    Exceptions::assertReported(InvalidOrderException::class);

    // Assert against the exception...
    Exceptions::assertReported(function (InvalidOrderException $e) {
        return $e->getMessage() === 'The order was invalid.';
    });
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Exceptions\InvalidOrderException;
use Illuminate\Support\Facades\Exceptions;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic test example.
     */
    public function test_exception_is_thrown(): void
    {
        Exceptions::fake();

        $response = $this->get('/');

        // Assert an exception was thrown...
        Exceptions::assertReported(InvalidOrderException::class);

        // Assert against the exception...
        Exceptions::assertReported(function (InvalidOrderException $e) {
            return $e->getMessage() === 'The order was invalid.';
        });
    }
}
```

`assertNotReported` 和 `assertNothingReported` 方法可用于断言请求期间未抛出指定异常，或未抛出任何异常：

```php
Exceptions::assertNotReported(InvalidOrderException::class);

Exceptions::assertNothingReported();
```

在发起请求之前调用 `withoutExceptionHandling` 方法，可以完全禁用指定请求的异常处理：

```php
$response = $this->withoutExceptionHandling()->get('/');
```

此外，如果你想确保应用没有使用 PHP 语言或应用所依赖的库中已弃用的特性，可以在发起请求之前调用 `withoutDeprecationHandling` 方法。禁用弃用处理后，弃用警告将被转换为异常，从而导致你的测试失败：

```php
$response = $this->withoutDeprecationHandling()->get('/');
```

`assertThrows` 方法可用于断言指定闭包中的代码抛出了指定类型的异常：

```php
$this->assertThrows(
    fn () => (new ProcessOrder)->execute(),
    OrderInvalid::class
);
```

如果你想检查抛出的异常并对其执行断言，可以向 `assertThrows` 方法的第二个参数传递一个闭包：

```php
$this->assertThrows(
    fn () => (new ProcessOrder)->execute(),
    fn (OrderInvalid $e) => $e->orderId() === 123
);
```

`assertDoesntThrow` 方法可用于断言指定闭包中的代码没有抛出任何异常：

```php
$this->assertDoesntThrow(fn () => (new ProcessOrder)->execute());
```

<a id="testing-json-apis" name="testing-json-apis"></a>
## 测试 JSON API

Laravel 还提供了多个辅助方法，用于测试 JSON API 及其响应。例如，可以使用 `json`、`getJson`、`postJson`、`putJson`、`patchJson`、`deleteJson` 和 `optionsJson` 方法以不同的 HTTP 动词发起 JSON 请求。你还可以轻松地向这些方法传递数据和请求头。首先，让我们编写一个测试，向 `/api/user` 发起 `POST` 请求，并断言返回了预期的 JSON 数据：

```php tab=Pest
<?php

test('making an api request', function () {
    $response = $this->postJson('/api/user', ['name' => 'Sally']);

    $response
        ->assertStatus(201)
        ->assertJson([
            'created' => true,
        ]);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic functional test example.
     */
    public function test_making_an_api_request(): void
    {
        $response = $this->postJson('/api/user', ['name' => 'Sally']);

        $response
            ->assertStatus(201)
            ->assertJson([
                'created' => true,
            ]);
    }
}
```

此外，JSON 响应数据还可以像数组变量一样直接在响应对象上访问，方便你检查 JSON 响应中返回的各个字段值：

```php tab=Pest
expect($response['created'])->toBeTrue();
```

```php tab=PHPUnit
$this->assertTrue($response['created']);
```

> [!NOTE]
> `assertJson` 方法会将响应转换为数组，以验证给定数组是否存在于应用返回的 JSON 响应中。因此，即使 JSON 响应中还包含其他属性，只要给定的片段存在，该测试仍然会通过。

<a id="verifying-exact-match" name="verifying-exact-match"></a>
#### 断言 JSON 完全匹配

如前所述，`assertJson` 方法可用于断言 JSON 响应中存在某个 JSON 片段。如果你想验证给定的数组是否与应用返回的 JSON **完全匹配**，应该使用 `assertExactJson` 方法：

```php tab=Pest
<?php

test('asserting an exact json match', function () {
    $response = $this->postJson('/user', ['name' => 'Sally']);

    $response
        ->assertStatus(201)
        ->assertExactJson([
            'created' => true,
        ]);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic functional test example.
     */
    public function test_asserting_an_exact_json_match(): void
    {
        $response = $this->postJson('/user', ['name' => 'Sally']);

        $response
            ->assertStatus(201)
            ->assertExactJson([
                'created' => true,
            ]);
    }
}
```

<a id="verifying-json-paths" name="verifying-json-paths"></a>
#### 断言 JSON 路径

如果你想验证 JSON 响应在指定路径下是否包含给定数据，应该使用 `assertJsonPath` 方法：

```php tab=Pest
<?php

test('asserting a json path value', function () {
    $response = $this->postJson('/user', ['name' => 'Sally']);

    $response
        ->assertStatus(201)
        ->assertJsonPath('team.owner.name', 'Darian');
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic functional test example.
     */
    public function test_asserting_a_json_paths_value(): void
    {
        $response = $this->postJson('/user', ['name' => 'Sally']);

        $response
            ->assertStatus(201)
            ->assertJsonPath('team.owner.name', 'Darian');
    }
}
```

`assertJsonPath` 方法也接收一个闭包，可用于动态判断断言是否应该通过：

```php
$response->assertJsonPath('team.owner.name', fn (string $name) => strlen($name) >= 3);
```

如果你需要一次性断言多个 JSON 路径，可以使用 `assertJsonPaths` 方法。每个路径的期望值也可以是一个闭包：

```php
$response->assertJsonPaths([
    'team.owner.name' => 'Darian',
    'team.owner.email' => fn (string $email) => str($email)->is('*@laravel.com'),
    'team.members.0.name' => 'Sally',
]);
```

你可以使用 `assertJsonMissingPaths` 方法来断言响应中缺少多个 JSON 路径：

```php
$response->assertJsonMissingPaths([
    'team.owner.password',
    'team.members.0.api_token',
]);
```

<a id="fluent-json-testing" name="fluent-json-testing"></a>
### 流畅的 JSON 测试

Laravel 还提供了一种优雅的方式，以流畅的语法测试应用的 JSON 响应。首先，向 `assertJson` 方法传递一个闭包。该闭包在调用时会接收一个 `Illuminate\Testing\Fluent\AssertableJson` 实例，你可以使用它对应用返回的 JSON 进行断言。`where` 方法可用于对 JSON 中的特定属性进行断言，而 `missing` 方法可用于断言 JSON 中缺少特定属性：

```php tab=Pest
use Illuminate\Testing\Fluent\AssertableJson;

test('fluent json', function () {
    $response = $this->getJson('/users/1');

    $response
        ->assertJson(fn (AssertableJson $json) =>
            $json->where('id', 1)
                ->where('name', 'Victoria Faith')
                ->where('email', fn (string $email) => str($email)->is('victoria@gmail.com'))
                ->whereNot('status', 'pending')
                ->missing('password')
                ->etc()
        );
});
```

```php tab=PHPUnit
use Illuminate\Testing\Fluent\AssertableJson;

/**
 * A basic functional test example.
 */
public function test_fluent_json(): void
{
    $response = $this->getJson('/users/1');

    $response
        ->assertJson(fn (AssertableJson $json) =>
            $json->where('id', 1)
                ->where('name', 'Victoria Faith')
                ->where('email', fn (string $email) => str($email)->is('victoria@gmail.com'))
                ->whereNot('status', 'pending')
                ->missing('password')
                ->etc()
        );
}
```

#### 理解 `etc` 方法

在上面的示例中，你可能注意到我们在断言链的末尾调用了 `etc` 方法。该方法用于告知 Laravel，JSON 对象上可能还存在其他属性。如果不使用 `etc` 方法，当 JSON 对象上存在你未进行断言的其他属性时，测试将会失败。

这种行为的设计初衷是为了防止你在 JSON 响应中无意暴露敏感信息，强制你必须显式地对属性进行断言，或者通过 `etc` 方法显式允许存在额外属性。

不过你需要注意，不在断言链中包含 `etc` 方法，并不能保证嵌套在 JSON 对象中的数组不会包含额外属性。`etc` 方法仅确保在调用 `etc` 方法的这一层级上不存在额外属性。

<a id="asserting-json-attribute-presence-and-absence" name="asserting-json-attribute-presence-and-absence"></a>
#### 断言属性存在 / 缺失

要断言某个属性是否存在或缺失，可以使用 `has` 和 `missing` 方法：

```php
$response->assertJson(fn (AssertableJson $json) =>
    $json->has('data')
        ->missing('message')
);
```

此外，`hasAll` 和 `missingAll` 方法允许同时断言多个属性的存在或缺失：

```php
$response->assertJson(fn (AssertableJson $json) =>
    $json->hasAll(['status', 'data'])
        ->missingAll(['message', 'code'])
);
```

你可以使用 `hasAny` 方法来判断给定属性列表中是否至少存在其中之一：

```php
$response->assertJson(fn (AssertableJson $json) =>
    $json->has('status')
        ->hasAny('data', 'message', 'code')
);
```

<a id="asserting-against-json-collections" name="asserting-against-json-collections"></a>
#### 对 JSON 集合进行断言

通常，你的路由会返回包含多个条目的 JSON 响应，例如多个用户：

```php
Route::get('/users', function () {
    return User::all();
});
```

在这些情况下，我们可以使用流畅 JSON 对象的 `has` 方法对响应中包含的用户进行断言。例如，我们来断言 JSON 响应包含三个用户。接着，使用 `first` 方法对集合中的第一个用户进行一些断言。`first` 方法接收一个闭包，该闭包会接收另一个可断言的 JSON 字符串，供我们对 JSON 集合中的第一个对象进行断言：

```php
$response
    ->assertJson(fn (AssertableJson $json) =>
        $json->has(3)
            ->first(fn (AssertableJson $json) =>
                $json->where('id', 1)
                    ->where('name', 'Victoria Faith')
                    ->where('email', fn (string $email) => str($email)->is('victoria@gmail.com'))
                    ->missing('password')
                    ->etc()
            )
    );
```

如果你想对 JSON 集合中的每一项执行相同的断言，可以使用 `each` 方法：

```php
$response
  ->assertJson(fn (AssertableJson $json) =>
      $json->has(3)
          ->each(fn (AssertableJson $json) =>
              $json->whereType('id', 'integer')
                  ->whereType('name', 'string')
                  ->whereType('email', 'string')
                  ->missing('password')
                  ->etc()
          )
  );
```

<a id="scoping-json-collection-assertions" name="scoping-json-collection-assertions"></a>
#### 限定 JSON 集合断言的作用域

有时，你应用的路由会返回分配了命名键的 JSON 集合：

```php
Route::get('/users', function () {
    return [
        'meta' => [...],
        'users' => User::all(),
    ];
});
```

在测试这些路由时，你可以使用 `has` 方法对集合中的条目数量进行断言。此外，你还可以使用 `has` 方法来限定一连串断言的作用域：

```php
$response
    ->assertJson(fn (AssertableJson $json) =>
        $json->has('meta')
            ->has('users', 3)
            ->has('users.0', fn (AssertableJson $json) =>
                $json->where('id', 1)
                    ->where('name', 'Victoria Faith')
                    ->where('email', fn (string $email) => str($email)->is('victoria@gmail.com'))
                    ->missing('password')
                    ->etc()
            )
    );
```

不过，与其分两次调用 `has` 方法来对 `users` 集合进行断言，你也可以只调用一次，并将一个闭包作为其第三个参数传入。这样做时，该闭包会自动被调用，并将其作用域限定为集合中的第一项：

```php
$response
    ->assertJson(fn (AssertableJson $json) =>
        $json->has('meta')
            ->has('users', 3, fn (AssertableJson $json) =>
                $json->where('id', 1)
                    ->where('name', 'Victoria Faith')
                    ->where('email', fn (string $email) => str($email)->is('victoria@gmail.com'))
                    ->missing('password')
                    ->etc()
            )
    );
```

<a id="asserting-json-types" name="asserting-json-types"></a>
#### 断言 JSON 类型

有时你可能只想断言 JSON 响应中的属性属于特定类型。`Illuminate\Testing\Fluent\AssertableJson` 类为此提供了 `whereType` 和 `whereAllType` 方法：

```php
$response->assertJson(fn (AssertableJson $json) =>
    $json->whereType('id', 'integer')
        ->whereAllType([
            'users.0.name' => 'string',
            'meta' => 'array'
        ])
);
```

你可以使用 `|` 字符指定多种类型，或者将类型数组作为第二个参数传递给 `whereType` 方法。只要响应值是列出的任意一种类型，断言就会成功：

```php
$response->assertJson(fn (AssertableJson $json) =>
    $json->whereType('name', 'string|null')
        ->whereType('id', ['string', 'integer'])
);
```

`whereType` 和 `whereAllType` 方法支持以下类型：`string`、`integer`、`double`、`boolean`、`array` 和 `null`。

<a id="testing-file-uploads" name="testing-file-uploads"></a>
## 测试文件上传

`Illuminate\Http\UploadedFile` 类提供了一个 `fake` 方法，可用于生成用于测试的虚拟文件或图片。将其与 `Storage` 门面的 `fake` 方法结合使用，可以极大地简化文件上传的测试。例如，你可以结合这两个特性轻松测试头像上传表单：

```php tab=Pest
<?php

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;

test('avatars can be uploaded', function () {
    Storage::fake('avatars');

    $file = UploadedFile::fake()->image('avatar.jpg');

    $response = $this->post('/avatar', [
        'avatar' => $file,
    ]);

    Storage::disk('avatars')->assertExists($file->hashName());
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_avatars_can_be_uploaded(): void
    {
        Storage::fake('avatars');

        $file = UploadedFile::fake()->image('avatar.jpg');

        $response = $this->post('/avatar', [
            'avatar' => $file,
        ]);

        Storage::disk('avatars')->assertExists($file->hashName());
    }
}
```

如果你想断言指定文件不存在，可以使用 `Storage` 门面提供的 `assertMissing` 方法：

```php
Storage::fake('avatars');

// ...

Storage::disk('avatars')->assertMissing('missing.jpg');
```

<a id="fake-file-customization" name="fake-file-customization"></a>
#### 自定义虚拟文件

使用 `UploadedFile` 类提供的 `fake` 方法创建文件时，你可以指定图片的宽度、高度和大小（单位为 KB），以便更好地测试应用的验证规则：

```php
UploadedFile::fake()->image('avatar.jpg', $width, $height)->size(100);
```

除了创建图片之外，你还可以使用 `create` 方法创建任何其他类型的文件：

```php
UploadedFile::fake()->create('document.pdf', $sizeInKilobytes);
```

如有需要，你可以向该方法传递一个 `$mimeType` 参数，以显式定义该文件应返回的 MIME 类型：

```php
UploadedFile::fake()->create(
    'document.pdf', $sizeInKilobytes, 'application/pdf'
);
```

<a id="testing-views" name="testing-views"></a>
## 测试视图

Laravel 还允许你在不向应用发起模拟 HTTP 请求的情况下渲染视图。为此，你可以在测试中调用 `view` 方法。`view` 方法接收视图名称和一个可选的数据数组。该方法会返回一个 `Illuminate\Testing\TestView` 实例，提供了多个用于便捷断言视图内容的方法：

```php tab=Pest
<?php

test('a welcome view can be rendered', function () {
    $view = $this->view('welcome', ['name' => 'Taylor']);

    $view->assertSee('Taylor');
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_a_welcome_view_can_be_rendered(): void
    {
        $view = $this->view('welcome', ['name' => 'Taylor']);

        $view->assertSee('Taylor');
    }
}
```

`TestView` 类提供了以下断言方法：`assertSee`、`assertSeeHtml`、`assertSeeHtmlInOrder`、`assertSeeInOrder`、`assertSeeText`、`assertSeeTextInOrder`、`assertDontSee`、`assertDontSeeHtml` 和 `assertDontSeeText`。

如有需要，可以通过将 `TestView` 实例强制转换为字符串来获取渲染后的原始视图内容：

```php
$contents = (string) $this->view('welcome');
```
<a id="sharing-errors" name="sharing-errors"></a>
#### 共享错误

某些视图可能依赖于 [Laravel 提供的全局错误包](/php/docs/13.x/validation#quick-displaying-the-validation-errors) 中共享的错误。要向错误包中填充错误消息，可以使用 `withViewErrors` 方法：

```php
$view = $this->withViewErrors([
    'name' => ['Please provide a valid name.']
])->view('form');

$view->assertSee('Please provide a valid name.');
```

<a id="rendering-blade-and-components" name="rendering-blade-and-components"></a>
### 渲染 Blade 与组件

如有必要，你可以使用 `blade` 方法来解析并渲染原始的 [Blade](/php/docs/13.x/blade) 字符串。与 `view` 方法一样，`blade` 方法会返回一个 `Illuminate\Testing\TestView` 实例：

```php
$view = $this->blade(
    '<x-component :name="$name" />',
    ['name' => 'Taylor']
);

$view->assertSee('Taylor');
```

你可以使用 `component` 方法来解析并渲染 [Blade 组件](/php/docs/13.x/blade#components)。`component` 方法会返回一个 `Illuminate\Testing\TestComponent` 实例：

```php
$view = $this->component(Profile::class, ['name' => 'Taylor']);

$view->assertSee('Taylor');
```

<a id="caching-routes" name="caching-routes"></a>
## 缓存路由

在运行测试之前，Laravel 会启动一个全新的应用程序实例，其中包含收集所有已定义的路由。如果你的应用程序包含大量路由文件，你可能希望在测试用例中添加 `Illuminate\Foundation\Testing\WithCachedRoutes` Trait。在使用此 Trait 的测试中，路由只会被构建一次并存储在内存中，这意味着整个测试套件中的所有测试只会执行一次路由收集过程：

```php tab=Pest
<?php

use App\Http\Controllers\UserController;
use Illuminate\Foundation\Testing\WithCachedRoutes;

pest()->use(WithCachedRoutes::class);

test('basic example', function () {
    $this->get(action([UserController::class, 'index']));

    // ...
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Http\Controllers\UserController;
use Illuminate\Foundation\Testing\WithCachedRoutes;
use Tests\TestCase;

class BasicTest extends TestCase
{
    use WithCachedRoutes;

    /**
     * A basic functional test example.
     */
    public function test_basic_example(): void
    {
        $response = $this->get(action([UserController::class, 'index']));

        // ...
    }
}
```

<a id="available-assertions" name="available-assertions"></a>
## 可用断言

<a id="response-assertions" name="response-assertions"></a>
### 响应断言

Laravel 的 `Illuminate\Testing\TestResponse` 类提供了多种自定义断言方法，供你在测试应用程序时使用。可以在 `json`、`get`、`post`、`put` 和 `delete` 测试方法返回的响应上调用这些断言：

<div class="collection-method-list" markdown="1">

[assertAccepted](#assert-accepted)
[assertBadRequest](#assert-bad-request)
[assertClientError](#assert-client-error)
[assertConflict](#assert-conflict)
[assertCookie](#assert-cookie)
[assertCookieExpired](#assert-cookie-expired)
[assertCookieNotExpired](#assert-cookie-not-expired)
[assertCookieMissing](#assert-cookie-missing)
[assertCreated](#assert-created)
[assertDontSee](#assert-dont-see)
[assertDontSeeHtml](#assert-dont-see-html)
[assertDontSeeText](#assert-dont-see-text)
[assertDownload](#assert-download)
[assertExactJson](#assert-exact-json)
[assertExactJsonStructure](#assert-exact-json-structure)
[assertFailedDependency](#assert-failed-dependency)
[assertForbidden](#assert-forbidden)
[assertFound](#assert-found)
[assertGone](#assert-gone)
[assertHeader](#assert-header)
[assertHeaderContains](#assert-header-contains)
[assertHeaderMissing](#assert-header-missing)
[assertInternalServerError](#assert-internal-server-error)
[assertJson](#assert-json)
[assertJsonCount](#assert-json-count)
[assertJsonFragment](#assert-json-fragment)
[assertJsonIsArray](#assert-json-is-array)
[assertJsonIsObject](#assert-json-is-object)
[assertJsonMissing](#assert-json-missing)
[assertJsonMissingExact](#assert-json-missing-exact)
[assertJsonMissingValidationErrors](#assert-json-missing-validation-errors)
[assertJsonPath](#assert-json-path)
[assertJsonPaths](#assert-json-paths)
[assertJsonMissingPath](#assert-json-missing-path)
[assertJsonMissingPaths](#assert-json-missing-paths)
[assertJsonStructure](#assert-json-structure)
[assertJsonValidationErrors](#assert-json-validation-errors)
[assertJsonValidationErrorFor](#assert-json-validation-error-for)
[assertLocation](#assert-location)
[assertMethodNotAllowed](#assert-method-not-allowed)
[assertMovedPermanently](#assert-moved-permanently)
[assertContent](#assert-content)
[assertNoContent](#assert-no-content)
[assertStreamed](#assert-streamed)
[assertStreamedContent](#assert-streamed-content)
[assertNotFound](#assert-not-found)
[assertOk](#assert-ok)
[assertPaymentRequired](#assert-payment-required)
[assertPlainCookie](#assert-plain-cookie)
[assertRedirect](#assert-redirect)
[assertRedirectBack](#assert-redirect-back)
[assertRedirectBackWithErrors](#assert-redirect-back-with-errors)
[assertRedirectBackWithoutErrors](#assert-redirect-back-without-errors)
[assertRedirectContains](#assert-redirect-contains)
[assertRedirectToRoute](#assert-redirect-to-route)
[assertRedirectToSignedRoute](#assert-redirect-to-signed-route)
[assertRequestTimeout](#assert-request-timeout)
[assertSee](#assert-see)
[assertSeeHtml](#assert-see-html)
[assertSeeHtmlInOrder](#assert-see-html-in-order)
[assertSeeInOrder](#assert-see-in-order)
[assertSeeText](#assert-see-text)
[assertSeeTextInOrder](#assert-see-text-in-order)
[assertServerError](#assert-server-error)
[assertServiceUnavailable](#assert-service-unavailable)
[assertSessionHas](#assert-session-has)
[assertSessionHasInput](#assert-session-has-input)
[assertSessionHasAll](#assert-session-has-all)
[assertSessionHasErrors](#assert-session-has-errors)
[assertSessionHasErrorsIn](#assert-session-has-errors-in)
[assertSessionHasNoErrors](#assert-session-has-no-errors)
[assertSessionDoesntHaveErrors](#assert-session-doesnt-have-errors)
[assertSessionMissing](#assert-session-missing)
[assertSessionMissingInput](#assert-session-missing-input)
[assertStatus](#assert-status)
[assertSuccessful](#assert-successful)
[assertTooManyRequests](#assert-too-many-requests)
[assertUnauthorized](#assert-unauthorized)
[assertUnprocessable](#assert-unprocessable)
[assertUnsupportedMediaType](#assert-unsupported-media-type)
[assertValid](#assert-valid)
[assertInvalid](#assert-invalid)
[assertViewHas](#assert-view-has)
[assertViewHasAll](#assert-view-has-all)
[assertViewIs](#assert-view-is)
[assertViewMissing](#assert-view-missing)

</div>

<a id="assert-accepted" name="assert-accepted"></a>
#### assertAccepted

断言响应具有已接受（202）HTTP 状态码：

```php
$response->assertAccepted();
```

<a id="assert-bad-request" name="assert-bad-request"></a>
#### assertBadRequest

断言响应具有错误请求（400）HTTP 状态码：

```php
$response->assertBadRequest();
```

<a id="assert-client-error" name="assert-client-error"></a>
#### assertClientError

断言响应具有客户端错误（>= 400，< 500）HTTP 状态码：

```php
$response->assertClientError();
```

<a id="assert-conflict" name="assert-conflict"></a>
#### assertConflict

断言响应具有冲突（409）HTTP 状态码：

```php
$response->assertConflict();
```

<a id="assert-cookie" name="assert-cookie"></a>
#### assertCookie

断言响应包含指定的 Cookie：

```php
$response->assertCookie($cookieName, $value = null);
```

<a id="assert-cookie-expired" name="assert-cookie-expired"></a>
#### assertCookieExpired

断言响应包含指定的 Cookie 且已过期：

```php
$response->assertCookieExpired($cookieName);
```

<a id="assert-cookie-not-expired" name="assert-cookie-not-expired"></a>
#### assertCookieNotExpired

断言响应包含指定的 Cookie 且未过期：

```php
$response->assertCookieNotExpired($cookieName);
```

<a id="assert-cookie-missing" name="assert-cookie-missing"></a>
#### assertCookieMissing

断言响应不包含指定的 Cookie：

```php
$response->assertCookieMissing($cookieName);
```

<a id="assert-created" name="assert-created"></a>
#### assertCreated

断言响应具有 201 HTTP 状态码：

```php
$response->assertCreated();
```

<a id="assert-dont-see" name="assert-dont-see"></a>
#### assertDontSee

断言应用程序返回的响应中不包含指定的字符串。除非将第二个参数设为 `false`，否则此断言会自动对指定的字符串进行转义：

```php
$response->assertDontSee($value, $escape = true);
```

<a id="assert-dont-see-html" name="assert-dont-see-html"></a>
#### assertDontSeeHtml

断言应用程序返回的响应中不包含指定的 HTML 字符串。此断言是 `assertDontSee` 将转义参数设为 `false` 的别名：

```php
$response->assertDontSeeHtml($value);
```

<a id="assert-dont-see-text" name="assert-dont-see-text"></a>
#### assertDontSeeText

断言响应文本中不包含指定的字符串。除非将第二个参数设为 `false`，否则此断言会自动对指定的字符串进行转义。此方法在执行断言前会将响应内容传递给 PHP 的 `strip_tags` 函数：

```php
$response->assertDontSeeText($value, $escape = true);
```

<a id="assert-download" name="assert-download"></a>
#### assertDownload

断言响应为一个“下载”。通常，这意味着被调用并返回响应的路由返回了 `Response::download` 响应、`BinaryFileResponse` 或 `Storage::download` 响应：

```php
$response->assertDownload();
```

如果需要，你可以断言可下载文件被赋予了指定的文件名：

```php
$response->assertDownload('image.jpg');
```

<a id="assert-exact-json" name="assert-exact-json"></a>
#### assertExactJson

断言响应包含与指定 JSON 数据完全匹配的内容：

```php
$response->assertExactJson(array $data);
```

<a id="assert-exact-json-structure" name="assert-exact-json-structure"></a>
#### assertExactJsonStructure

断言响应包含与指定 JSON 结构完全匹配的内容：

```php
$response->assertExactJsonStructure(array $data);
```

此方法是 [assertJsonStructure](#assert-json-structure) 的更严格变体。与 `assertJsonStructure` 不同，如果响应中包含任何未显式包含在预期 JSON 结构中的键，此方法将会失败。

<a id="assert-failed-dependency" name="assert-failed-dependency"></a>
#### assertFailedDependency

断言响应具有失败的依赖（424）HTTP 状态码：

```php
$response->assertFailedDependency();
```

<a id="assert-forbidden" name="assert-forbidden"></a>
#### assertForbidden

断言响应具有禁止访问（403）HTTP 状态码：

```php
$response->assertForbidden();
```

<a id="assert-found" name="assert-found"></a>
#### assertFound

断言响应具有已找到（302）HTTP 状态码：

```php
$response->assertFound();
```

<a id="assert-gone" name="assert-gone"></a>
#### assertGone

断言响应具有已失效（410）HTTP 状态码：

```php
$response->assertGone();
```

<a id="assert-header" name="assert-header"></a>
#### assertHeader

断言响应中存在指定的响应头及其值：

```php
$response->assertHeader($headerName, $value = null);
```

<a id="assert-header-contains" name="assert-header-contains"></a>
#### assertHeaderContains

断言指定的响应头包含给定的子字符串值：

```php
$response->assertHeaderContains($headerName, $value);
```

<a id="assert-header-missing" name="assert-header-missing"></a>
#### assertHeaderMissing

断言响应中不存在指定的响应头：

```php
$response->assertHeaderMissing($headerName);
```

<a id="assert-internal-server-error" name="assert-internal-server-error"></a>
#### assertInternalServerError

断言响应具有“服务器内部错误”（500）HTTP 状态码：

```php
$response->assertInternalServerError();
```

<a id="assert-json" name="assert-json"></a>
#### assertJson

断言响应包含指定的 JSON 数据：

```php
$response->assertJson(array $data, $strict = false);
```

`assertJson` 方法会将响应转换为数组，以验证指定的数组是否存在于应用程序返回的 JSON 响应中。因此，即使 JSON 响应中存在其他属性，只要包含指定的片段，此测试仍会通过。

<a id="assert-json-count" name="assert-json-count"></a>
#### assertJsonCount

断言响应 JSON 中指定键对应的数组包含预期数量的元素：

```php
$response->assertJsonCount($count, $key = null);
```

<a id="assert-json-fragment" name="assert-json-fragment"></a>
#### assertJsonFragment

断言响应的任意位置包含指定的 JSON 数据：

```php
Route::get('/users', function () {
    return [
        'users' => [
            [
                'name' => 'Taylor Otwell',
            ],
        ],
    ];
});

$response->assertJsonFragment(['name' => 'Taylor Otwell']);
```

<a id="assert-json-is-array" name="assert-json-is-array"></a>
#### assertJsonIsArray

断言响应 JSON 是一个数组：

```php
$response->assertJsonIsArray();
```

<a id="assert-json-is-object" name="assert-json-is-object"></a>
#### assertJsonIsObject

断言响应 JSON 是一个对象：

```php
$response->assertJsonIsObject();
```

<a id="assert-json-missing" name="assert-json-missing"></a>
#### assertJsonMissing

断言响应不包含指定的 JSON 数据：

```php
$response->assertJsonMissing(array $data);
```

<a id="assert-json-missing-exact" name="assert-json-missing-exact"></a>
#### assertJsonMissingExact

断言响应不包含完全匹配的指定 JSON 数据：

```php
$response->assertJsonMissingExact(array $data);
```

<a id="assert-json-missing-validation-errors" name="assert-json-missing-validation-errors"></a>
#### assertJsonMissingValidationErrors

断言响应中针对指定的键没有 JSON 验证错误：

```php
$response->assertJsonMissingValidationErrors($keys);
```

> [!NOTE]
> 更通用的 [assertValid](#assert-valid) 方法可用于断言响应既没有以 JSON 形式返回的验证错误，**也**没有闪存到会话存储中的错误。

<a id="assert-json-path" name="assert-json-path"></a>
#### assertJsonPath

断言响应在指定路径处包含给定的数据：

```php
$response->assertJsonPath($path, $expectedValue);
```

例如，如果你的应用程序返回了以下 JSON 响应：

```json
{
    "user": {
        "name": "Steve Schoger"
    }
}
```

你可以像这样断言 `user` 对象的 `name` 属性匹配给定的值：

```php
$response->assertJsonPath('user.name', 'Steve Schoger');
```

<a id="assert-json-paths" name="assert-json-paths"></a>
#### assertJsonPaths

断言响应在多个指定路径处包含给定的数据：

```php
$response->assertJsonPaths(array $paths);
```

例如，你可以一次性断言响应中的多个值：

```php
$response->assertJsonPaths([
    'user.name' => 'Steve Schoger',
    'user.email' => fn (string $email) => str($email)->endsWith('@laravel.com'),
]);
```

<a id="assert-json-missing-path" name="assert-json-missing-path"></a>
#### assertJsonMissingPath

断言响应不包含指定的路径：

```php
$response->assertJsonMissingPath($path);
```

例如，如果你的应用程序返回了以下 JSON 响应：

```json
{
    "user": {
        "name": "Steve Schoger"
    }
}
```

你可以断言它不包含 `user` 对象的 `email` 属性：

```php
$response->assertJsonMissingPath('user.email');
```

<a id="assert-json-missing-paths" name="assert-json-missing-paths"></a>
#### assertJsonMissingPaths

断言响应不包含指定的多个路径：

```php
$response->assertJsonMissingPaths($paths);
```

例如，你可以断言响应中缺少多个路径：

```php
$response->assertJsonMissingPaths([
    'user.email',
    'user.password',
]);
```

<a id="assert-json-structure" name="assert-json-structure"></a>
#### assertJsonStructure

断言响应具有指定的 JSON 结构：

```php
$response->assertJsonStructure(array $structure);
```

例如，如果应用程序返回的 JSON 响应包含以下数据：

```json
{
    "user": {
        "name": "Steve Schoger"
    }
}
```

你可以像这样断言 JSON 结构符合你的预期：

```php
$response->assertJsonStructure([
    'user' => [
        'name',
    ]
]);
```

有时，应用程序返回的 JSON 响应可能包含对象数组：

```json
{
    "user": [
        {
            "name": "Steve Schoger",
            "age": 55,
            "location": "Earth"
        },
        {
            "name": "Mary Schoger",
            "age": 60,
            "location": "Earth"
        }
    ]
}
```

在这种情况下，你可以使用 `*` 字符来断言数组中所有对象的结构：

```php
$response->assertJsonStructure([
    'user' => [
        '*' => [
             'name',
             'age',
             'location'
        ]
    ]
]);
```

<a id="assert-json-validation-errors" name="assert-json-validation-errors"></a>
#### assertJsonValidationErrors

断言响应针对指定的键包含给定的 JSON 验证错误。当验证错误以 JSON 结构返回而不是闪存到会话中时，应使用此方法对响应进行断言：

```php
$response->assertJsonValidationErrors(array $data, $responseKey = 'errors');
```

> [!NOTE]
> 更通用的 [assertInvalid](#assert-invalid) 方法可用于断言响应具有以 JSON 返回的验证错误，**或**具有闪存到会话存储中的错误。

<a id="assert-json-validation-error-for" name="assert-json-validation-error-for"></a>
#### assertJsonValidationErrorFor

断言响应针对指定的键存在任何 JSON 验证错误：

```php
$response->assertJsonValidationErrorFor(string $key, $responseKey = 'errors');
```

<a id="assert-method-not-allowed" name="assert-method-not-allowed"></a>
#### assertMethodNotAllowed

断言响应具有不允许的方法（405）HTTP 状态码：

```php
$response->assertMethodNotAllowed();
```

<a id="assert-moved-permanently" name="assert-moved-permanently"></a>
#### assertMovedPermanently

断言响应具有永久移动（301）HTTP 状态码：

```php
$response->assertMovedPermanently();
```

<a id="assert-location" name="assert-location"></a>
#### assertLocation

断言响应的 `Location` 响应头中包含指定的 URI 值：

```php
$response->assertLocation($uri);
```
<a id="assert-content" name="assert-content"></a>
#### assertContent

断言给定字符串与响应内容匹配：

```php
$response->assertContent($value);
```

<a id="assert-no-content" name="assert-no-content"></a>
#### assertNoContent

断言响应具有给定的 HTTP 状态码且无内容：

```php
$response->assertNoContent($status = 204);
```

<a id="assert-streamed" name="assert-streamed"></a>
#### assertStreamed

断言响应为流式响应：

    $response->assertStreamed();

<a id="assert-streamed-content" name="assert-streamed-content"></a>
#### assertStreamedContent

断言给定字符串与流式响应内容匹配：

```php
$response->assertStreamedContent($value);
```

<a id="assert-not-found" name="assert-not-found"></a>
#### assertNotFound

断言响应具有未找到（404）HTTP 状态码：

```php
$response->assertNotFound();
```

<a id="assert-ok" name="assert-ok"></a>
#### assertOk

断言响应具有 200 HTTP 状态码：

```php
$response->assertOk();
```

<a id="assert-payment-required" name="assert-payment-required"></a>
#### assertPaymentRequired

断言响应具有需要付款（402）HTTP 状态码：

```php
$response->assertPaymentRequired();
```

<a id="assert-plain-cookie" name="assert-plain-cookie"></a>
#### assertPlainCookie

断言响应包含给定的未加密 Cookie：

```php
$response->assertPlainCookie($cookieName, $value = null);
```

<a id="assert-redirect" name="assert-redirect"></a>
#### assertRedirect

断言响应重定向到给定的 URI：

```php
$response->assertRedirect($uri = null);
```

<a id="assert-redirect-back" name="assert-redirect-back"></a>
#### assertRedirectBack

断言响应是否重定向回上一页：

```php
$response->assertRedirectBack();
```

<a id="assert-redirect-back-with-errors" name="assert-redirect-back-with-errors"></a>
#### assertRedirectBackWithErrors

断言响应是否重定向回上一页，且[会话包含给定的错误](#assert-session-has-errors)：

```php
$response->assertRedirectBackWithErrors(
    array $keys = [], $format = null, $errorBag = 'default'
);
```

<a id="assert-redirect-back-without-errors" name="assert-redirect-back-without-errors"></a>
#### assertRedirectBackWithoutErrors

断言响应是否重定向回上一页，且会话不包含任何错误消息：

```php
$response->assertRedirectBackWithoutErrors();
```

<a id="assert-redirect-contains" name="assert-redirect-contains"></a>
#### assertRedirectContains

断言响应是否重定向到包含给定字符串的 URI：

```php
$response->assertRedirectContains($string);
```

<a id="assert-redirect-to-route" name="assert-redirect-to-route"></a>
#### assertRedirectToRoute

断言响应重定向到给定的[命名路由](/php/docs/13.x/routing#named-routes)：

```php
$response->assertRedirectToRoute($name, $parameters = []);
```

<a id="assert-redirect-to-signed-route" name="assert-redirect-to-signed-route"></a>
#### assertRedirectToSignedRoute

断言响应重定向到给定的[签名路由](/php/docs/13.x/urls#signed-urls)：

```php
$response->assertRedirectToSignedRoute($name = null, $parameters = []);
```

<a id="assert-request-timeout" name="assert-request-timeout"></a>
#### assertRequestTimeout

断言响应具有请求超时（408）HTTP 状态码：

```php
$response->assertRequestTimeout();
```

<a id="assert-see" name="assert-see"></a>
#### assertSee

断言响应中包含给定的字符串。除非你传入第二个参数 `false`，否则该断言会自动转义给定的字符串：

```php
$response->assertSee($value, $escape = true);
```

<a id="assert-see-html" name="assert-see-html"></a>
#### assertSeeHtml

断言响应中包含给定的 HTML 字符串或 HTML 字符串数组。该断言是 `assertSee` 将转义参数设为 `false` 时的别名：

```php
$response->assertSeeHtml($value);
```

<a id="assert-see-html-in-order" name="assert-see-html-in-order"></a>
#### assertSeeHtmlInOrder

断言响应中按顺序包含给定的 HTML 字符串。该断言是 `assertSeeInOrder` 将转义参数设为 `false` 时的别名：

```php
$response->assertSeeHtmlInOrder(array $values);
```

<a id="assert-see-in-order" name="assert-see-in-order"></a>
#### assertSeeInOrder

断言响应中按顺序包含给定的字符串。除非你传入第二个参数 `false`，否则该断言会自动转义给定的字符串：

```php
$response->assertSeeInOrder(array $values, $escape = true);
```

<a id="assert-see-text" name="assert-see-text"></a>
#### assertSeeText

断言响应文本中包含给定的字符串。除非你传入第二个参数 `false`，否则该断言会自动转义给定的字符串。在执行断言之前，响应内容会先传给 PHP 的 `strip_tags` 函数处理：

```php
$response->assertSeeText($value, $escape = true);
```

<a id="assert-see-text-in-order" name="assert-see-text-in-order"></a>
#### assertSeeTextInOrder

断言响应文本中按顺序包含给定的字符串。除非你传入第二个参数 `false`，否则该断言会自动转义给定的字符串。在执行断言之前，响应内容会先传给 PHP 的 `strip_tags` 函数处理：

```php
$response->assertSeeTextInOrder(array $values, $escape = true);
```

<a id="assert-server-error" name="assert-server-error"></a>
#### assertServerError

断言响应具有服务器错误（>= 500 且 < 600）HTTP 状态码：

```php
$response->assertServerError();
```

<a id="assert-service-unavailable" name="assert-service-unavailable"></a>
#### assertServiceUnavailable

断言响应具有“服务不可用”（503）HTTP 状态码：

```php
$response->assertServiceUnavailable();
```

<a id="assert-session-has" name="assert-session-has"></a>
#### assertSessionHas

断言会话包含给定的数据项：

```php
$response->assertSessionHas($key, $value = null);
```

如果需要，可以向 `assertSessionHas` 方法提供闭包作为第二个参数。如果该闭包返回 `true`，则断言通过：

```php
$response->assertSessionHas($key, function (User $value) {
    return $value->name === 'Taylor Otwell';
});
```

<a id="assert-session-has-input" name="assert-session-has-input"></a>
#### assertSessionHasInput

断言会话在[闪存输入数组](/php/docs/13.x/responses#redirecting-with-flashed-session-data)中包含给定值：

```php
$response->assertSessionHasInput($key, $value = null);
```

如果需要，可以向 `assertSessionHasInput` 方法提供闭包作为第二个参数。如果该闭包返回 `true`，则断言通过：

```php
use Illuminate\Support\Facades\Crypt;

$response->assertSessionHasInput($key, function (string $value) {
    return Crypt::decryptString($value) === 'secret';
});
```

<a id="assert-session-has-all" name="assert-session-has-all"></a>
#### assertSessionHasAll

断言会话包含给定的键值对数组：

```php
$response->assertSessionHasAll(array $data);
```

例如，如果你的应用会话包含 `name` 和 `status` 键，你可以像这样断言它们都存在且具有指定的值：

```php
$response->assertSessionHasAll([
    'name' => 'Taylor Otwell',
    'status' => 'active',
]);
```

<a id="assert-session-has-errors" name="assert-session-has-errors"></a>
#### assertSessionHasErrors

断言会话包含给定 `$keys` 的错误。如果 `$keys` 是关联数组，则断言会话对每个字段（键）都包含特定的错误消息（值）。当测试将验证错误闪存到会话中而非作为 JSON 结构返回的路由时，应使用此方法：

```php
$response->assertSessionHasErrors(
    array $keys = [], $format = null, $errorBag = 'default'
);
```

例如，要断言 `name` 和 `email` 字段具有已闪存到会话的验证错误消息，你可以像这样调用 `assertSessionHasErrors` 方法：

```php
$response->assertSessionHasErrors(['name', 'email']);
```

或者，你也可以断言给定字段具有特定的验证错误消息：

```php
$response->assertSessionHasErrors([
    'name' => 'The given name was invalid.'
]);
```

> [!NOTE]
> 更通用的 [assertInvalid](#assert-invalid) 方法可用于断言响应具有以 JSON 返回的验证错误，**或**错误已被闪存到会话存储中。

<a id="assert-session-has-errors-in" name="assert-session-has-errors-in"></a>
#### assertSessionHasErrorsIn

断言会话在特定的[错误包](/php/docs/13.x/validation#named-error-bags)中包含给定 `$keys` 的错误。如果 `$keys` 是关联数组，则断言在该错误包中，每个字段（键）都包含特定的错误消息（值）：

```php
$response->assertSessionHasErrorsIn($errorBag, $keys = [], $format = null);
```

<a id="assert-session-has-no-errors" name="assert-session-has-no-errors"></a>
#### assertSessionHasNoErrors

断言会话没有验证错误：

```php
$response->assertSessionHasNoErrors();
```

<a id="assert-session-doesnt-have-errors" name="assert-session-doesnt-have-errors"></a>
#### assertSessionDoesntHaveErrors

断言会话对给定键没有验证错误：

```php
$response->assertSessionDoesntHaveErrors($keys = [], $format = null, $errorBag = 'default');
```

> [!NOTE]
> 更通用的 [assertValid](#assert-valid) 方法可用于断言响应没有以 JSON 返回的验证错误，**并且**没有错误被闪存到会话存储中。

<a id="assert-session-missing" name="assert-session-missing"></a>
#### assertSessionMissing

断言会话不包含给定的键：

```php
$response->assertSessionMissing($key);
```

<a id="assert-session-missing-input" name="assert-session-missing-input"></a>
#### assertSessionMissingInput

断言会话的闪存输入数组中缺少给定的输入键：

```php
$response->assertSessionMissingInput($key);
```

<a id="assert-status" name="assert-status"></a>
#### assertStatus

断言响应具有给定的 HTTP 状态码：

```php
$response->assertStatus($code);
```

<a id="assert-successful" name="assert-successful"></a>
#### assertSuccessful

断言响应具有成功（>= 200 且 < 300）的 HTTP 状态码：

```php
$response->assertSuccessful();
```

<a id="assert-too-many-requests" name="assert-too-many-requests"></a>
#### assertTooManyRequests

断言响应具有请求过多（429）HTTP 状态码：

```php
$response->assertTooManyRequests();
```

<a id="assert-unauthorized" name="assert-unauthorized"></a>
#### assertUnauthorized

断言响应具有未授权（401）HTTP 状态码：

```php
$response->assertUnauthorized();
```

<a id="assert-unprocessable" name="assert-unprocessable"></a>
#### assertUnprocessable

断言响应具有无法处理的实体（422）HTTP 状态码：

```php
$response->assertUnprocessable();
```

<a id="assert-unsupported-media-type" name="assert-unsupported-media-type"></a>
#### assertUnsupportedMediaType

断言响应具有不支持的媒体类型（415）HTTP 状态码：

```php
$response->assertUnsupportedMediaType();
```

<a id="assert-valid" name="assert-valid"></a>
#### assertValid

断言响应对给定键没有验证错误。此方法可用于断言验证错误以 JSON 结构返回或已闪存到会话中的响应：

```php
// Assert that no validation errors are present...
$response->assertValid();

// Assert that the given keys do not have validation errors...
$response->assertValid(['name', 'email']);
```

<a id="assert-invalid" name="assert-invalid"></a>
#### assertInvalid

断言响应对给定键存在验证错误。此方法可用于断言验证错误以 JSON 结构返回或已闪存到会话中的响应：

```php
$response->assertInvalid(['name', 'email']);
```

你也可以断言给定的键具有特定的验证错误消息。这样做时，你可以提供完整消息或仅提供消息的一小部分：

```php
$response->assertInvalid([
    'name' => 'The name field is required.',
    'email' => 'valid email address',
]);
```

如果你想断言给定的字段是唯一存在验证错误的字段，可以使用 `assertOnlyInvalid` 方法：

```php
$response->assertOnlyInvalid(['name', 'email']);
```

<a id="assert-view-has" name="assert-view-has"></a>
#### assertViewHas

断言响应视图包含给定的数据项：

```php
$response->assertViewHas($key, $value = null);
```

将闭包作为第二个参数传递给 `assertViewHas` 方法，可以让你检查特定的视图数据并对其执行断言：

```php
$response->assertViewHas('user', function (User $user) {
    return $user->name === 'Taylor';
});
```

此外，视图数据还可以作为响应上的数组变量进行访问，方便你进行检查：

```php tab=Pest
expect($response['name'])->toBe('Taylor');
```

```php tab=PHPUnit
$this->assertEquals('Taylor', $response['name']);
```

<a id="assert-view-has-all" name="assert-view-has-all"></a>
#### assertViewHasAll

断言响应视图具有给定的数据列表：

```php
$response->assertViewHasAll(array $data);
```

此方法可用于仅断言视图包含与给定键匹配的数据：

```php
$response->assertViewHasAll([
    'name',
    'email',
]);
```

或者，你也可以断言视图数据存在且具有特定值：

```php
$response->assertViewHasAll([
    'name' => 'Taylor Otwell',
    'email' => 'taylor@example.com,',
]);
```

<a id="assert-view-is" name="assert-view-is"></a>
#### assertViewIs

断言路由返回了给定的视图：

```php
$response->assertViewIs($value);
```

<a id="assert-view-missing" name="assert-view-missing"></a>
#### assertViewMissing

断言在应用响应返回的视图中未提供给定的数据键：

```php
$response->assertViewMissing($key);
```

<a id="authentication-assertions" name="authentication-assertions"></a>
### 身份验证断言

Laravel 还提供了多种与身份验证相关的断言，你可以在应用的功能测试中使用它们。请注意，这些方法是在测试类本身上调用的，而不是在 `get` 和 `post` 等方法返回的 `Illuminate\Testing\TestResponse` 实例上调用。

<a id="assert-authenticated" name="assert-authenticated"></a>
#### assertAuthenticated

断言用户已通过身份验证：

```php
$this->assertAuthenticated($guard = null);
```

<a id="assert-guest" name="assert-guest"></a>
#### assertGuest

断言用户未通过身份验证：

```php
$this->assertGuest($guard = null);
```

<a id="assert-authenticated-as" name="assert-authenticated-as"></a>
#### assertAuthenticatedAs

断言特定用户已通过身份验证：

```php
$this->assertAuthenticatedAs($user, $guard = null);
```

<a id="validation-assertions" name="validation-assertions"></a>
## 验证断言

Laravel 提供了两个主要的与验证相关的断言，你可以使用它们来确保请求中提供的数据有效或无效。

<a id="validation-assert-valid" name="validation-assert-valid"></a>
#### assertValid

断言响应对给定键没有验证错误。此方法可用于断言验证错误以 JSON 结构返回或已闪存到会话中的响应：

```php
// Assert that no validation errors are present...
$response->assertValid();

// Assert that the given keys do not have validation errors...
$response->assertValid(['name', 'email']);
```

<a id="validation-assert-invalid" name="validation-assert-invalid"></a>
#### assertInvalid

断言响应对给定键存在验证错误。此方法可用于断言验证错误以 JSON 结构返回或已闪存到会话中的响应：

```php
$response->assertInvalid(['name', 'email']);
```

你也可以断言给定的键具有特定的验证错误消息。这样做时，你可以提供完整消息或仅提供消息的一小部分：

```php
$response->assertInvalid([
    'name' => 'The name field is required.',
    'email' => 'valid email address',
]);
```
