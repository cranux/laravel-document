# HTTP 响应

- [创建响应](#creating-responses)
    - [为响应附加响应头](#attaching-headers-to-responses)
    - [为响应附加 Cookie](#attaching-cookies-to-responses)
    - [Cookie 与加密](#cookies-and-encryption)
- [重定向](#redirects)
    - [重定向到命名路由](#redirecting-named-routes)
    - [重定向到控制器操作](#redirecting-controller-actions)
    - [重定向到外部域名](#redirecting-external-domains)
    - [带闪存 Session 数据的重定向](#redirecting-with-flashed-session-data)
- [其他响应类型](#other-response-types)
    - [视图响应](#view-responses)
    - [JSON 响应](#json-responses)
    - [Markdown 响应](#markdown-responses)
    - [文件下载](#file-downloads)
    - [文件响应](#file-responses)
- [流式响应](#streamed-responses)
    - [消费流式响应](#consuming-streamed-responses)
    - [流式 JSON 响应](#streamed-json-responses)
    - [事件流（SSE）](#event-streams)
    - [流式下载](#streamed-downloads)
- [响应宏](#response-macros)

<a id="creating-responses" name="creating-responses"></a>
## 创建响应

<a id="strings-arrays" name="strings-arrays"></a>
#### 字符串与数组

所有路由和控制器都应该返回一个发送回用户浏览器的响应。Laravel 提供了几种不同的方式来返回响应。最基本的响应是从路由或控制器返回一个字符串。框架会自动将该字符串转换为完整的 HTTP 响应：

```php
Route::get('/', function () {
    return 'Hello World';
});
```

除了从路由和控制器返回字符串外，你还可以返回数组。框架会自动将该数组转换为 JSON 响应：

```php
Route::get('/', function () {
    return [1, 2, 3];
});
```

> [!NOTE]
> 你知道还可以从路由或控制器返回 [Eloquent 集合](/php/docs/13.x/eloquent-collections) 吗？它们也会自动转换为 JSON。不妨试试看！

<a id="response-objects" name="response-objects"></a>
#### 响应对象

通常情况下，你不会只从路由操作中返回简单的字符串或数组，而是会返回完整的 `Illuminate\Http\Response` 实例或[视图](/php/docs/13.x/views)。

返回完整的 `Response` 实例可以让你自定义响应的 HTTP 状态码和响应头。`Response` 实例继承自 `Symfony\Component\HttpFoundation\Response` 类，该类提供了多种用于构建 HTTP 响应的方法：

```php
Route::get('/home', function () {
    return response('Hello World', 200)
        ->header('Content-Type', 'text/plain');
});
```

<a id="eloquent-models-and-collections" name="eloquent-models-and-collections"></a>
#### Eloquent 模型与集合

你还可以直接从路由和控制器返回 [Eloquent ORM](/php/docs/13.x/eloquent) 模型和集合。这样做时，Laravel 会自动将模型和集合转换为 JSON 响应，同时遵循模型的[隐藏属性](/php/docs/13.x/eloquent-serialization#hiding-attributes-from-json)设置：

```php
use App\Models\User;

Route::get('/user/{user}', function (User $user) {
    return $user;
});
```

<a id="attaching-headers-to-responses" name="attaching-headers-to-responses"></a>
### 为响应附加响应头

请记住，大多数响应方法都是支持链式调用的，从而可以流畅地构建响应实例。例如，在将响应发送回用户之前，你可以使用 `header` 方法向响应添加一系列响应头：

```php
return response($content)
    ->header('Content-Type', $type)
    ->header('X-Header-One', 'Header Value')
    ->header('X-Header-Two', 'Header Value');
```

或者，你也可以使用 `withHeaders` 方法来指定一个要添加到响应中的响应头数组：

```php
return response($content)
    ->withHeaders([
        'Content-Type' => $type,
        'X-Header-One' => 'Header Value',
        'X-Header-Two' => 'Header Value',
    ]);
```

你可以使用 `withoutHeader` 方法从传出响应中移除特定的响应头：

```php
return response($content)->withoutHeader('X-Debug');

return response($content)->withoutHeader(['X-Debug', 'X-Powered-By']);
```

<a id="cache-control-middleware" name="cache-control-middleware"></a>
#### 缓存控制中间件

Laravel 内置了一个 `cache.headers` 中间件，可用于快速为一组路由设置 `Cache-Control` 响应头。指令应使用对应 cache-control 指令的「蛇形命名（snake case）」形式提供，并使用分号分隔。如果在指令列表中指定了 `etag`，系统会自动将响应内容的 xxh128 哈希值设置为 ETag 标识符：

```php
Route::middleware('cache.headers:public;max_age=30;s_maxage=300;stale_while_revalidate=600;etag')->group(function () {
    Route::get('/privacy', function () {
        // ...
    });

    Route::get('/terms', function () {
        // ...
    });
});
```

<a id="attaching-cookies-to-responses" name="attaching-cookies-to-responses"></a>
### 为响应附加 Cookie

你可以使用 `cookie` 方法将 Cookie 附加到传出的 `Illuminate\Http\Response` 实例上。你需要向该方法传入 Cookie 的名称、值以及有效分钟数：

```php
return response('Hello World')->cookie(
    'name', 'value', $minutes
);
```

`cookie` 方法还接受几个不太常用的额外参数。通常，这些参数的用途和含义与传给 PHP 原生 [setcookie](https://secure.php.net/manual/en/function.setcookie.php) 方法的参数相同：

```php
return response('Hello World')->cookie(
    'name', 'value', $minutes, $path, $domain, $secure, $httpOnly
);
```

如果你想确保某个 Cookie 随传出响应一起发送，但此时还没有该响应的实例，可以使用 `Cookie` 门面将 Cookie「加入队列（queue）」，以便在发送响应时附加到响应上。`queue` 方法接受创建 Cookie 实例所需的参数。这些 Cookie 会在响应发送到浏览器之前附加到传出响应中：

```php
use Illuminate\Support\Facades\Cookie;

Cookie::queue('name', 'value', $minutes);
```

<a id="generating-cookie-instances" name="generating-cookie-instances"></a>
#### 生成 Cookie 实例

如果你想生成一个稍后可以附加到响应实例的 `Symfony\Component\HttpFoundation\Cookie` 实例，可以使用全局 `cookie` 辅助函数。除非附加到响应实例上，否则此 Cookie 不会被发送回客户端：

```php
$cookie = cookie('name', 'value', $minutes);

return response('Hello World')->cookie($cookie);
```

<a id="expiring-cookies-early" name="expiring-cookies-early"></a>
#### 提前使 Cookie 过期

你可以通过传出响应的 `withoutCookie` 或 `withoutCookies` 方法使 Cookie 过期，从而将其移除：

```php
return response('Hello World')->withoutCookie('name');

return response('Hello World')->withoutCookies([
    'name',
    'email',
    'preferences',
]);
```

如果你还没有传出响应的实例，可以使用 `Cookie` 门面的 `expire` 方法来使 Cookie 过期：

```php
Cookie::expire('name');
```

<a id="cookies-and-encryption" name="cookies-and-encryption"></a>
### Cookie 与加密

默认情况下，得益于 `Illuminate\Cookie\Middleware\EncryptCookies` 中间件，Laravel 生成的所有 Cookie 都会经过加密和签名，以防止被客户端修改或读取。如果你想为你应用程序生成的部分 Cookie 禁用加密，可以在应用的 `bootstrap/app.php` 文件中使用 `encryptCookies` 方法：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->encryptCookies(except: [
        'cookie_name',
    ]);
})
```

> [!NOTE]
> 通常情况下，绝不应禁用 Cookie 加密，因为这会使你的 Cookie 面临客户端数据泄露和篡改的风险。

<a id="redirects" name="redirects"></a>
## 重定向

重定向响应是 `Illuminate\Http\RedirectResponse` 类的实例，包含将用户重定向到另一个 URL 所需的适当响应头。有几种方法可以生成 `RedirectResponse` 实例。最简单的方法是使用全局 `redirect` 辅助函数：

```php
Route::get('/dashboard', function () {
    return redirect('/home/dashboard');
});
```

有时你可能希望将用户重定向回他们之前的位置，例如当提交的表单无效时。你可以通过使用全局 `back` 辅助函数来实现这一点。由于此功能使用了 [Session](/php/docs/13.x/session)，请确保调用 `back` 函数的路由使用了 `web` 中间件组：

```php
Route::post('/user/profile', function () {
    // Validate the request...

    return back()->withInput();
});
```

<a id="redirecting-named-routes" name="redirecting-named-routes"></a>
### 重定向到命名路由

当不带参数调用 `redirect` 辅助函数时，会返回一个 `Illuminate\Routing\Redirector` 实例，使你可以调用 `Redirector` 实例上的任何方法。例如，要生成指向命名路由的 `RedirectResponse`，可以使用 `route` 方法：

```php
return redirect()->route('login');
```

如果你的路由包含参数，可以将其作为第二个参数传递给 `route` 方法：

```php
// For a route with the following URI: /profile/{id}

return redirect()->route('profile', ['id' => 1]);
```

<a id="populating-parameters-via-eloquent-models" name="populating-parameters-via-eloquent-models"></a>
#### 通过 Eloquent 模型填充参数

如果你要重定向到一个带有从 Eloquent 模型填充的「ID」参数的路由，可以直接传递该模型本身。系统会自动提取其 ID：

```php
// For a route with the following URI: /profile/{id}

return redirect()->route('profile', [$user]);
```

如果你想自定义放入路由参数中的值，可以在路由参数定义中指定字段（`/profile/{id:slug}`），或者重写 Eloquent 模型上的 `getRouteKey` 方法：

```php
/**
 * Get the value of the model's route key.
 */
public function getRouteKey(): mixed
{
    return $this->slug;
}
```

<a id="redirecting-controller-actions" name="redirecting-controller-actions"></a>
### 重定向到控制器操作

你也可以生成指向[控制器操作](/php/docs/13.x/controllers)的重定向。为此，请将控制器和操作名称传递给 `action` 方法：

```php
use App\Http\Controllers\UserController;

return redirect()->action([UserController::class, 'index']);
```

如果你的控制器路由需要参数，可以将其作为第二个参数传递给 `action` 方法：

```php
return redirect()->action(
    [UserController::class, 'profile'], ['id' => 1]
);
```

<a id="redirecting-external-domains" name="redirecting-external-domains"></a>
### 重定向到外部域名

有时你可能需要重定向到应用程序外部的域名。你可以通过调用 `away` 方法来实现，该方法会创建一个不进行任何额外 URL 编码、验证或校验的 `RedirectResponse`：

```php
return redirect()->away('https://www.google.com');
```

<a id="redirecting-with-flashed-session-data" name="redirecting-with-flashed-session-data"></a>
### 带闪存 Session 数据的重定向

重定向到新 URL 和[将数据闪存到 Session](/php/docs/13.x/session#flash-data) 通常会同时进行。这通常发生在成功执行某项操作后，向 Session 闪存一条成功消息之时。为方便起见，你可以通过单个流畅的方法链创建 `RedirectResponse` 实例并将数据闪存到 Session：

```php
Route::post('/user/profile', function () {
    // ...

    return redirect('/dashboard')->with('status', 'Profile updated!');
});
```

用户重定向后，你可以显示来自 [Session](/php/docs/13.x/session) 的闪存消息。例如，使用 [Blade 语法](/php/docs/13.x/blade)：

```blade
@if (session('status'))
    <div class="alert alert-success">
        {{ session('status') }}
    </div>
@endif
```

<a id="redirecting-with-input" name="redirecting-with-input"></a>
#### 携带输入数据的重定向

在将用户重定向到新位置之前，你可以使用 `RedirectResponse` 实例提供的 `withInput` 方法将当前请求的输入数据闪存到 Session 中。这通常在用户遇到验证错误时使用。一旦输入数据被闪存到 Session 中，你就可以在下一次请求时轻松[获取它](/php/docs/13.x/requests#retrieving-old-input)以重新填充表单：

```php
return back()->withInput();
```

<a id="other-response-types" name="other-response-types"></a>
## 其他响应类型

`response` 辅助函数可用于生成其他类型的响应实例。当不带参数调用 `response` 辅助函数时，会返回 `Illuminate\Contracts\Routing\ResponseFactory` [契约](/php/docs/13.x/contracts)的一个实现。该契约提供了几种用于生成响应的实用方法。

<a id="view-responses" name="view-responses"></a>
### 视图响应

如果你需要控制响应的状态码和响应头，同时还需要返回一个[视图](/php/docs/13.x/views)作为响应内容，则应使用 `view` 方法：

```php
return response()
    ->view('hello', $data, 200)
    ->header('Content-Type', $type);
```

当然，如果你不需要传递自定义的 HTTP 状态码或自定义响应头，可以直接使用全局 `view` 辅助函数。
<a id="json-responses" name="json-responses"></a>
### JSON 响应

`json` 方法会自动将 `Content-Type` 响应头设置为 `application/json`，并使用 PHP 的 `json_encode` 函数将给定的数组转换为 JSON：

```php
return response()->json([
    'name' => 'Abigail',
    'state' => 'CA',
]);
```

如果你想创建 JSONP 响应，可以将 `json` 方法与 `withCallback` 方法结合使用：

```php
return response()
    ->json(['name' => 'Abigail', 'state' => 'CA'])
    ->withCallback($request->input('callback'));
```

<a id="markdown-responses" name="markdown-responses"></a>
### Markdown 响应

`markdown` 方法可用于返回 `Content-Type` 响应头设置为 `text/markdown` 的 Markdown 内容：

```php
return response()->markdown("# Hello\n\nWorld");
```

你可以将自定义 HTTP 状态码和附加响应头数组分别作为第二个和第三个参数传入：

```php
return response()->markdown('# Not Found', 404, ['X-Custom-Header' => 'Value']);
```

<a id="file-downloads" name="file-downloads"></a>
### 文件下载

`download` 方法可用于生成强制用户浏览器下载指定路径文件的响应。`download` 方法接受一个文件名作为第二个参数，该文件名将决定用户下载文件时看到的文件名。最后，你可以将 HTTP 响应头数组作为第三个参数传递给该方法：

```php
return response()->download($pathToFile);

return response()->download($pathToFile, $name, $headers);
```

> [!WARNING]
> 管理文件下载的 Symfony HttpFoundation 要求被下载的文件必须使用 ASCII 文件名。

<a id="file-responses" name="file-responses"></a>
### 文件响应

`file` 方法可用于直接在用户的浏览器中显示图像或 PDF 等文件，而不是发起下载。该方法接受文件的绝对路径作为第一个参数，响应头数组作为第二个参数：

```php
return response()->file($pathToFile);

return response()->file($pathToFile, $headers);
```

<a id="streamed-responses" name="streamed-responses"></a>
## 流式响应

通过在生成数据时将其流式传输到客户端，你可以显著降低内存占用并提升性能，这对于非常大的响应尤为有效。流式响应允许客户端在服务器尚未发送完数据之前就开始处理数据：

```php
Route::get('/stream', function () {
    return response()->stream(function (): void {
        foreach (['developer', 'admin'] as $string) {
            echo $string;
            ob_flush();
            flush();
            sleep(2); // Simulate delay between chunks...
        }
    }, 200, ['X-Accel-Buffering' => 'no']);
});
```

为方便起见，如果你提供给 `stream` 方法的闭包返回一个 [Generator](https://www.php.net/manual/en/language.generators.overview.php)，Laravel 会在生成器返回的字符串之间自动刷新输出缓冲区，并禁用 Nginx 输出缓冲：

```php
Route::post('/chat', function () {
    return response()->stream(function (): Generator {
        $stream = OpenAI::client()->chat()->createStreamed(...);

        foreach ($stream as $response) {
            yield $response->choices[0];
        }
    });
});
```

<a id="consuming-streamed-responses" name="consuming-streamed-responses"></a>
### 消费流式响应

流式响应可以使用 Laravel 的 `stream` npm 包来消费，该包提供了与 Laravel 响应流和事件流交互的便捷 API。首先，安装 `@laravel/stream-react`、`@laravel/stream-vue` 或 `@laravel/stream-svelte` 包：

```shell tab=React
npm install @laravel/stream-react
```

```shell tab=Vue
npm install @laravel/stream-vue
```

```shell tab=Svelte
npm install @laravel/stream-svelte
```

然后，可以使用 `useStream` 来消费事件流。提供你的流 URL 后，随着你的 Laravel 应用不断返回内容，该 Hook 会自动使用拼接后的响应更新 `data`：

```tsx tab=React
import { useStream } from "@laravel/stream-react";

function App() {
    const { data, isFetching, isStreaming, send } = useStream("chat");

    const sendMessage = () => {
        send({
            message: `Current timestamp: ${Date.now()}`,
        });
    };

    return (
        <div>
            <div>{data}</div>
            {isFetching && <div>Connecting...</div>}
            {isStreaming && <div>Generating...</div>}
            <button onClick={sendMessage}>Send Message</button>
        </div>
    );
}
```

```vue tab=Vue
<script setup lang="ts">
import { useStream } from "@laravel/stream-vue";

const { data, isFetching, isStreaming, send } = useStream("chat");

const sendMessage = () => {
    send({
        message: `Current timestamp: ${Date.now()}`,
    });
};
</script>

<template>
    <div>
        <div>{{ data }}</div>
        <div v-if="isFetching">Connecting...</div>
        <div v-if="isStreaming">Generating...</div>
        <button @click="sendMessage">Send Message</button>
    </div>
</template>
```

```svelte tab=Svelte
<script>
import { useStream } from "@laravel/stream-svelte";

const stream = useStream("chat");

const sendMessage = () => {
    stream.send({
        message: `Current timestamp: ${Date.now()}`,
    });
};
</script>

<div>
    <div>{$stream.data}</div>
    {#if $stream.isFetching}
        <div>Connecting...</div>
    {/if}
    {#if $stream.isStreaming}
        <div>Generating...</div>
    {/if}
    <button onclick={sendMessage}>Send Message</button>
</div>
```

当通过 `send` 将数据发回流时，在发送新数据之前会先取消与流的活动连接。所有请求均以 JSON `POST` 请求的形式发送。

> [!WARNING]
> 由于 `useStream` Hook 会向你的应用发起 `POST` 请求，因此需要有效的 CSRF 令牌。提供 CSRF 令牌最简单的方法是[在应用布局的 head 中通过 meta 标签引入](/php/docs/13.x/csrf#csrf-x-csrf-token)。

传给 `useStream` 的第二个参数是一个选项对象，你可以用它自定义流的消费行为。该对象的默认值如下所示：

```tsx tab=React
import { useStream } from "@laravel/stream-react";

function App() {
    const { data } = useStream("chat", {
        id: undefined,
        initialInput: undefined,
        headers: undefined,
        csrfToken: undefined,
        onResponse: (response: Response) => void,
        onData: (data: string) => void,
        onCancel: () => void,
        onFinish: () => void,
        onError: (error: Error) => void,
    });

    return <div>{data}</div>;
}
```

```vue tab=Vue
<script setup lang="ts">
import { useStream } from "@laravel/stream-vue";

const { data } = useStream("chat", {
    id: undefined,
    initialInput: undefined,
    headers: undefined,
    csrfToken: undefined,
    onResponse: (response: Response) => void,
    onData: (data: string) => void,
    onCancel: () => void,
    onFinish: () => void,
    onError: (error: Error) => void,
});
</script>

<template>
    <div>{{ data }}</div>
</template>
```

```svelte tab=Svelte
<script>
import { useStream } from "@laravel/stream-svelte";

const stream = useStream("chat", {
    id: undefined,
    initialInput: undefined,
    headers: undefined,
    csrfToken: undefined,
    onResponse: (response) => {},
    onData: (data) => {},
    onCancel: () => {},
    onFinish: () => {},
    onError: (error) => {},
});
</script>

<div>{$stream.data}</div>
```

`onResponse` 在从流收到成功的初始响应后触发，并将原始的 [Response](https://developer.mozilla.org/en-US/docs/Web/API/Response) 传递给回调函数。`onData` 在收到每个数据块时调用——当前数据块会传递给回调函数。`onFinish` 在流结束时以及在获取 / 读取周期中抛出错误时调用。

默认情况下，初始化时不会向流发起请求。你可以使用 `initialInput` 选项向流传递初始负载：

```tsx tab=React
import { useStream } from "@laravel/stream-react";

function App() {
    const { data } = useStream("chat", {
        initialInput: {
            message: "Introduce yourself.",
        },
    });

    return <div>{data}</div>;
}
```

```vue tab=Vue
<script setup lang="ts">
import { useStream } from "@laravel/stream-vue";

const { data } = useStream("chat", {
    initialInput: {
        message: "Introduce yourself.",
    },
});
</script>

<template>
    <div>{{ data }}</div>
</template>
```

```svelte tab=Svelte
<script>
import { useStream } from "@laravel/stream-svelte";

const stream = useStream("chat", {
    initialInput: {
        message: "Introduce yourself.",
    },
});
</script>

<div>{$stream.data}</div>
```

要手动取消流，可以使用该 Hook 返回的 `cancel` 方法：

```tsx tab=React
import { useStream } from "@laravel/stream-react";

function App() {
    const { data, cancel } = useStream("chat");

    return (
        <div>
            <div>{data}</div>
            <button onClick={cancel}>Cancel</button>
        </div>
    );
}
```

```vue tab=Vue
<script setup lang="ts">
import { useStream } from "@laravel/stream-vue";

const { data, cancel } = useStream("chat");
</script>

<template>
    <div>
        <div>{{ data }}</div>
        <button @click="cancel">Cancel</button>
    </div>
</template>
```

```svelte tab=Svelte
<script>
import { useStream } from "@laravel/stream-svelte";

const stream = useStream("chat");
</script>

<div>
    <div>{$stream.data}</div>
    <button onclick={() => stream.cancel()}>Cancel</button>
</div>
```

每次使用 `useStream` Hook 时，都会生成一个随机 `id` 来标识该流。该标识会在每次请求中通过 `X-STREAM-ID` 请求头发送回服务器。当从多个组件消费同一个流时，你可以通过提供自己的 `id` 来读写该流：

```tsx tab=React
// App.tsx
import { useStream } from "@laravel/stream-react";

function App() {
    const { data, id } = useStream("chat");

    return (
        <div>
            <div>{data}</div>
            <StreamStatus id={id} />
        </div>
    );
}

// StreamStatus.tsx
import { useStream } from "@laravel/stream-react";

function StreamStatus({ id }) {
    const { isFetching, isStreaming } = useStream("chat", { id });

    return (
        <div>
            {isFetching && <div>Connecting...</div>}
            {isStreaming && <div>Generating...</div>}
        </div>
    );
}
```

```vue tab=Vue
<!-- App.vue -->
<script setup lang="ts">
import { useStream } from "@laravel/stream-vue";
import StreamStatus from "./StreamStatus.vue";

const { data, id } = useStream("chat");
</script>

<template>
    <div>
        <div>{{ data }}</div>
        <StreamStatus :id="id" />
    </div>
</template>

<!-- StreamStatus.vue -->
<script setup lang="ts">
import { useStream } from "@laravel/stream-vue";

const props = defineProps<{
    id: string;
}>();

const { isFetching, isStreaming } = useStream("chat", { id: props.id });
</script>

<template>
    <div>
        <div v-if="isFetching">Connecting...</div>
        <div v-if="isStreaming">Generating...</div>
    </div>
</template>
```

```svelte tab=Svelte
<!-- App.svelte -->
<script>
import { useStream } from "@laravel/stream-svelte";
import StreamStatus from "./StreamStatus.svelte";

const stream = useStream("chat");
</script>

<div>
    <div>{$stream.data}</div>
    <StreamStatus id={stream.id} />
</div>

<!-- StreamStatus.svelte -->
<script>
import { useStream } from "@laravel/stream-svelte";

let { id } = $props();

const stream = useStream("chat", { id });
</script>

<div>
    {#if $stream.isFetching}
        <div>Connecting...</div>
    {/if}
    {#if $stream.isStreaming}
        <div>Generating...</div>
    {/if}
</div>
```

<a id="streamed-json-responses" name="streamed-json-responses"></a>
### 流式 JSON 响应

如果你需要增量式地流式传输 JSON 数据，可以使用 `streamJson` 方法。对于需要以 JavaScript 易于解析的格式逐步发送到浏览器的大型数据集，该方法尤为有用：

```php
use App\Models\User;

Route::get('/users.json', function () {
    return response()->streamJson([
        'users' => User::cursor(),
    ]);
});
```

`useJsonStream` Hook 与 [useStream Hook](#consuming-streamed-responses) 完全相同，唯一区别在于它会在流式传输完成后尝试将数据解析为 JSON：

```tsx tab=React
import { useJsonStream } from "@laravel/stream-react";

type User = {
    id: number;
    name: string;
    email: string;
};

function App() {
    const { data, send } = useJsonStream<{ users: User[] }>("users");

    const loadUsers = () => {
        send({
            query: "taylor",
        });
    };

    return (
        <div>
            <ul>
                {data?.users.map((user) => (
                    <li>
                        {user.id}: {user.name}
                    </li>
                ))}
            </ul>
            <button onClick={loadUsers}>Load Users</button>
        </div>
    );
}
```

```vue tab=Vue
<script setup lang="ts">
import { useJsonStream } from "@laravel/stream-vue";

type User = {
    id: number;
    name: string;
    email: string;
};

const { data, send } = useJsonStream<{ users: User[] }>("users");

const loadUsers = () => {
    send({
        query: "taylor",
    });
};
</script>

<template>
    <div>
        <ul>
            <li v-for="user in data?.users" :key="user.id">
                {{ user.id }}: {{ user.name }}
            </li>
        </ul>
        <button @click="loadUsers">Load Users</button>
    </div>
</template>
```

```svelte tab=Svelte
<script>
import { useJsonStream } from "@laravel/stream-svelte";

const stream = useJsonStream("users");

const loadUsers = () => {
    stream.send({
        query: "taylor",
    });
};
</script>

<div>
    <ul>
        {#if $stream.data?.users}
            {#each $stream.data.users as user (user.id)}
                <li>{user.id}: {user.name}</li>
            {/each}
        {/if}
    </ul>
    <button onclick={loadUsers}>Load Users</button>
</div>
```

<a id="event-streams" name="event-streams"></a>
### 事件流（SSE）

`eventStream` 方法可用于使用 `text/event-stream` 内容类型返回服务器发送事件（SSE）流式响应。`eventStream` 方法接受一个闭包，该闭包应在响应可用时向流 [yield](https://www.php.net/manual/en/language.generators.overview.php) 响应：

```php
Route::get('/chat', function () {
    return response()->eventStream(function () {
        $stream = OpenAI::client()->chat()->createStreamed(...);

        foreach ($stream as $response) {
            yield $response->choices[0];
        }
    });
});
```

如果你想自定义事件名称，可以 yield 一个 `StreamedEvent` 类的实例：

```php
use Illuminate\Http\StreamedEvent;

yield new StreamedEvent(
    event: 'update',
    data: $response->choices[0],
);
```

<a id="consuming-event-streams" name="consuming-event-streams"></a>
#### 消费事件流

事件流可以使用 Laravel 的 `stream` npm 包来消费，该包提供了与 Laravel 事件流交互的便捷 API。首先，安装 `@laravel/stream-react`、`@laravel/stream-vue` 或 `@laravel/stream-svelte` 包：

```shell tab=React
npm install @laravel/stream-react
```

```shell tab=Vue
npm install @laravel/stream-vue
```

```shell tab=Svelte
npm install @laravel/stream-svelte
```

然后，可以使用 `useEventStream` 来消费事件流。提供你的流 URL 后，随着你的 Laravel 应用不断返回消息，该 Hook 会自动使用拼接后的响应更新 `message`：

```jsx tab=React
import { useEventStream } from "@laravel/stream-react";

function App() {
  const { message } = useEventStream("/chat");

  return <div>{message}</div>;
}
```

```vue tab=Vue
<script setup lang="ts">
import { useEventStream } from "@laravel/stream-vue";

const { message } = useEventStream("/chat");
</script>

<template>
  <div>{{ message }}</div>
</template>
```

```svelte tab=Svelte
<script>
import { useEventStream } from "@laravel/stream-svelte";

const eventStream = useEventStream("/chat");
</script>

<div>{$eventStream.message}</div>
```

传给 `useEventStream` 的第二个参数是一个选项对象，你可以用它自定义流的消费行为。该对象的默认值如下所示：

```jsx tab=React
import { useEventStream } from "@laravel/stream-react";

function App() {
  const { message } = useEventStream("/stream", {
    eventName: "update",
    onMessage: (message) => {
      //
    },
    onError: (error) => {
      //
    },
    onComplete: () => {
      //
    },
    endSignal: "</stream>",
    glue: " ",
  });

  return <div>{message}</div>;
}
```

```vue tab=Vue
<script setup lang="ts">
import { useEventStream } from "@laravel/stream-vue";

const { message } = useEventStream("/chat", {
  eventName: "update",
  onMessage: (message) => {
    // ...
  },
  onError: (error) => {
    // ...
  },
  onComplete: () => {
    // ...
  },
  endSignal: "</stream>",
  glue: " ",
});
</script>
```

```svelte tab=Svelte
<script>
import { useEventStream } from "@laravel/stream-svelte";

const eventStream = useEventStream("/chat", {
    eventName: "update",
    onMessage: (event) => {
        //
    },
    onError: (error) => {
        //
    },
    onComplete: () => {
        //
    },
    endSignal: "</stream>",
    glue: " ",
    replace: false,
});
</script>
```

事件流也可以由应用前端通过 [EventSource](https://developer.mozilla.org/en-US/docs/Web/API/EventSource) 对象手动消费。当流完成时，`eventStream` 方法会自动向事件流发送一个 `</stream>` 更新：

```js
const source = new EventSource('/chat');

source.addEventListener('update', (event) => {
    if (event.data === '</stream>') {
        source.close();

        return;
    }

    console.log(event.data);
});
```

要自定义发送到事件流的最终事件，你可以向 `eventStream` 方法的 `endStreamWith` 参数提供一个 `StreamedEvent` 实例：

```php
return response()->eventStream(function () {
    // ...
}, endStreamWith: new StreamedEvent(event: 'update', data: '</stream>'));
```

<a id="streamed-downloads" name="streamed-downloads"></a>
### 流式下载

有时你可能希望将某个操作的字符串响应转换为可下载的响应，而无需先将该操作的内容写入磁盘。在这种情况下，你可以使用 `streamDownload` 方法。该方法接受回调函数、文件名以及可选的响应头数组作为参数：

```php
use App\Services\GitHub;

return response()->streamDownload(function () {
    echo GitHub::api('repo')
        ->contents()
        ->readme('laravel', 'laravel')['contents'];
}, 'laravel-readme.md');
```

<a id="response-macros" name="response-macros"></a>
## 响应宏

如果你想定义一个可在多个路由和控制器中复用的自定义响应，可以使用 `Response` 门面上的 `macro` 方法。通常，你应在应用的某个[服务提供者](/php/docs/13.x/providers)（例如 `App\Providers\AppServiceProvider` 服务提供者）的 `boot` 方法中调用此方法：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Response;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Response::macro('caps', function (string $value) {
            return Response::make(strtoupper($value));
        });
    }
}
```

`macro` 函数接受名称作为第一个参数，闭包作为第二个参数。当从 `ResponseFactory` 实现或 `response` 辅助函数调用该宏名称时，就会执行该宏的闭包：

```php
return response()->caps('foo');
```
