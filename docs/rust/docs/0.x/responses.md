# 响应

- [简介](#introduction)
- [创建响应](#creating-responses)
    - [字符串与 JSON](#strings-and-json)
    - [HTML](#html)
    - [Inertia](#inertia)
    - [已创建与无内容](#created-and-no-content)
    - [状态码与响应头](#status-codes-and-headers)
    - [Cookies](#cookies)
- [重定向](#redirects)
    - [重定向到路由](#redirecting-to-routes)
    - [重定向并闪存会话数据](#redirecting-with-flashed-session-data)
    - [重定向到预期页面](#redirecting-to-the-intended-page)
    - [重定向状态码](#redirect-status-codes)
- [文件](#files)
    - [文件下载](#file-downloads)
    - [文件响应](#file-responses)
    - [下载生成的内容](#downloads-of-generated-content)
- [流式响应](#streamed-responses)
    - [流式 JSON 响应](#streamed-json-responses)
    - [事件流](#event-streams)
- [自定义响应](#responses-of-your-own)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

应用程序中的每个路由和处理器都会返回一个 HTTP 响应，以发送回用户的浏览器或 API 客户端。你很少需要手动构建 HTTP 响应，因为 Laravel 会将任何实现了 `IntoResponse` 的值转换为完整的响应。

无论处理器返回纯文本、JSON、渲染后的视图、重定向、文件下载还是实时流，Laravel 都会为你处理好状态码、响应头和响应体。

<a id="creating-responses" name="creating-responses"></a>
## 创建响应

<a id="strings-and-json" name="strings-and-json"></a>
### 字符串与 JSON

最基本的响应是字符串，Laravel 会将其作为纯文本发送：

```rust
use laravel::prelude::*;

pub fn routes(route: &mut Router) {
    route.get("/", async || "Hello World");
}
```

在构建 API 或返回结构化数据时，可以将任何 `Serialize` 值包装在 `Json` 中。Laravel 会序列化该值，并将 `Content-Type` 响应头设置为 `application/json`：

```rust
use laravel::prelude::*;

#[derive(Serialize)]
pub struct Health {
    pub status: &'static str,
    pub version: &'static str,
}

pub async fn health() -> Json<Health> {
    Json(Health {
        status: "ok",
        version: "1.0.0",
    })
}
```

对于临时的 JSON 负载，如果定义结构体显得过于繁琐，可以改用 `serde_json::json!`：

```rust
use laravel::prelude::*;
use serde_json::{Value, json};

pub async fn status() -> Json<Value> {
    Json(json!({
        "status": "ok",
        "version": "1.0.0",
    }))
}
```

由于[模型](/rust/docs/0.x/models)实现了 `Serialize`，你也可以将单个模型或模型列表包装在 `Json` 中返回：

```rust
use laravel::prelude::*;

use crate::models::User;

pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?;

    Ok(Json(users))
}
```

任何标记为 `#[serde(skip)]` 的字段都会从 JSON 输出中排除。应用程序的 `User` 模型正是通过这种方式跳过 `password` 和 `remember_token` 字段，从而避免它们在 JSON 响应中暴露。

<a id="html" name="html"></a>
### HTML

当你想在服务端渲染 HTML 页面时，可以返回一个[视图](/rust/docs/0.x/views)：

```rust
use laravel::prelude::*;
use laravel::view::View;

pub async fn about() -> View {
    view("about", data! { company => "Laravel" })
}
```

有时你已经拥有可信任的 HTML，例如构建步骤从 Markdown 生成的服务条款页面。将其包装在 `Html::raw` 中，即可作为 HTML 直接发送而不进行转义：

```rust
use laravel::view::Html;

pub async fn terms() -> Html {
    Html::raw(include_str!("../../../resources/terms.html"))
}
```

<a id="inertia" name="inertia"></a>
### Inertia

如果你想使用 React、Vue 或 Svelte 构建前端，而无需单独构建和维护一套 API，可以返回 [Inertia](/rust/docs/0.x/inertia) 响应来代替服务端渲染的视图。只需将前端页面组件的名称及其 props 传递给 `inertia::render`：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::Post;

pub async fn show(post: Post) -> Page {
    inertia::render("Posts/Show", props! { post })
}
```

如需了解更多关于渲染 Inertia 页面、共享数据以及在前端处理表单的内容，请查看 [Inertia 指南](/rust/docs/0.x/inertia)。

<a id="created-and-no-content" name="created-and-no-content"></a>
### 已创建与无内容

在构建 JSON API 时，通常会在创建资源后返回 `201 Created`，并在删除资源后返回 `204 No Content`。Laravel 提供了 `Created` 来将值序列化为 JSON 并附带 `201` 状态码，以及 `NoContent` 来发送空的 `204` 响应。

在这个 `posts` 处理器模块中，`NewPost` 是文章的[填充结构体](/rust/docs/0.x/models#fill-structs)，`store` 为已登录用户创建文章，`destroy` 删除路由指定的文章：

```rust
use laravel::http::{Created, NoContent};
use laravel::model::create;
use laravel::prelude::*;

use crate::models::{Post, User};

#[laravel::input(fills = Post)]
#[validate(authenticated)]
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[validate(required)]
    pub body: String,
}

pub async fn store(
    Authenticated(user): Authenticated<User>,
    Valid(input): Valid<NewPost>,
) -> laravel::Result<Created<Post>> {
    let post = create!(Post { user: &user, ..input }).await?;

    Ok(Created(post))
}

pub async fn destroy(post: Post) -> laravel::Result<NoContent> {
    post.delete().await?;

    Ok(NoContent)
}
```

如果你还想告知客户端新资源所在的位置，可以附加带有其 URL 的 `Location` 响应头。在 `Created` 上调用 `with_header` 会将其转换为 `Response`，因此处理器返回 `laravel::Result<Response>`：

```rust
pub async fn store(
    Authenticated(user): Authenticated<User>,
    Valid(input): Valid<NewPost>,
) -> laravel::Result<Response> {
    let post = create!(Post { user: &user, ..input }).await?;

    let location = route!(posts::show, &post)?;

    Ok(Created(post).with_header("location", location))
}
```

<a id="status-codes-and-headers" name="status-codes-and-headers"></a>
### 状态码与响应头

有时处理器需要返回 `200 OK` 以外的状态码，例如在将后台导出加入队列后返回 `202 Accepted`。要设置状态码，可以将其与响应体一起放在元组中返回：

```rust
use laravel::prelude::*;

pub async fn export() -> (StatusCode, &'static str) {
    // Queue the export...

    (StatusCode::ACCEPTED, "Your export is being prepared.")
}
```

你也可以使用 `with_status` 更改任何响应的状态码，传入 `StatusCode` 或数字状态码即可。在 `View` 和 `Page` 上，`with_status` 会保留具体类型：

```rust
pub async fn readiness() -> Response {
    "Database unavailable".with_status(StatusCode::SERVICE_UNAVAILABLE)
}
```

要向任何响应附加响应头，请调用 `with_header`，或者调用 `with_headers` 一次性附加多个响应头。你附加的响应头会替换任何同名的现有响应头，包括视图的 `Content-Type` 等默认响应头：

```rust
use laravel::prelude::*;
use laravel::view::View;

pub async fn feed() -> View {
    view("feed", data! {}).with_header("content-type", "application/rss+xml")
}

pub async fn show() -> View {
    view("reports.show", data! {}).with_headers([
        ("cache-control", "no-store"),
        ("x-frame-options", "DENY"),
    ])
}
```

当处理器的不同分支返回不同类型的响应时，Rust 要求处理器返回单一类型。此时请返回 `Response`，并在每个分支上调用 `.into_response()`。如果处理器中还使用了 `?`，请返回 `laravel::Result<Response>` 并将每个分支包装在 `Ok(..)` 中：

```rust
use laravel::prelude::*;

pub async fn show(request: Request) -> Response {
    let report = json!({ "title": "Q3 Sales", "total": 1_200 });

    if request.wants_json() {
        return Json(report).into_response();
    }

    view("reports.show", data! { report }).into_response()
}
```

<a id="cookies" name="cookies"></a>
### Cookies

有时处理器需要在用户的浏览器中存储一个小型值，例如他们偏好的配色主题。你可以使用 `with_cookie` 向任何传出响应附加 Cookie，并使用 `without_cookie` 使 Cookie 提前过期：

```rust
use laravel::prelude::*;

pub async fn update_theme() -> Redirect {
    Redirect::back().with_cookie(("theme", "dark"))
}

pub async fn forget_theme() -> Redirect {
    Redirect::back().without_cookie("theme")
}
```

如需了解更多关于 Cookie 生命周期、属性以及 Laravel 如何加密 Cookie 的信息，请查看 [Cookie 指南](/rust/docs/0.x/cookies)。

<a id="redirects" name="redirects"></a>
## 重定向

在保存表单或完成某个操作后，你通常会将用户发送到另一个页面，而不是直接渲染页面。要重定向到某个路径或完整 URL（例如支付服务商的结账页面），请返回 `Redirect::to`。要将用户送回他们来源的页面，请返回 `Redirect::back()`：

```rust
use laravel::prelude::*;

pub async fn dashboard() -> Redirect {
    Redirect::to("/home/dashboard")
}

pub async fn update() -> Redirect {
    // Save the user's settings...

    Redirect::back()
}
```

当提交的表单无效时，你无需自行重定向回原页面。[验证](/rust/docs/0.x/validation#validation-responses)会为你处理好这一过程，将用户重定向回表单页面并附带验证错误和他们之前的输入。

<a id="redirecting-to-routes" name="redirecting-to-routes"></a>
### 重定向到路由

要重定向到应用程序的某个路由，请将[其处理器](/rust/docs/0.x/routing#routes-are-identified-by-their-handlers)传递给 `redirect!`（可在 [Prelude](/rust/docs/0.x/prelude) 中直接使用）。路由参数的工作方式与 [`route!`](/rust/docs/0.x/urls#route-parameters) 相同：当路由没有参数时仅传入处理器；传入模型等位置参数；或传入命名的 `key = value` 键值对。此处理器会根据 [`NewPost`](#created-and-no-content) 表单创建一篇文章，并重定向到新文章的页面：

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::models::{Post, User};

pub async fn store(
    Authenticated(user): Authenticated<User>,
    Valid(input): Valid<NewPost>,
) -> laravel::Result<Redirect> {
    let post = create!(Post { user: &user, ..input }).await?;

    Ok(redirect!(posts::show, &post))
}
```

要在重定向中附加查询参数（例如当前激活的标签页或筛选条件），可以直接传入命名参数，或者链式调用 `with_query` 并传入任何 `Serialize` 值（例如键值对或结构体）。要将用户滚动到目标页面的特定区域（例如文章的评论区），请链式调用 `with_fragment`。例如，以下代码会重定向到 `/posts/42?tab=comments#reply`：

```rust
redirect!(posts::show, &post)
    .with_query([("tab", "comments")])
    .with_fragment("reply")
```

当你需要使用函数而非宏时，可以直接调用 `Redirect::route(handler, params)`。

<a id="redirecting-with-flashed-session-data" name="redirecting-with-flashed-session-data"></a>
### 重定向并闪存会话数据

重定向到新页面与[将数据闪存到会话中](/rust/docs/0.x/session#flash-data)经常一起使用，例如显示确认表单已保存的横幅提示。要为下一个请求闪存一个值，请在重定向后链式调用 `with`：

```rust
use laravel::prelude::*;

pub async fn update() -> Redirect {
    // Update the user's profile...

    Redirect::back().with("status", "Profile updated!")
}
```

闪存的值仅在下一个请求中可用。视图可以通过 [`session("status")`](/rust/docs/0.x/templates#session-data) 读取它。由于 `with` 将该值存储在会话中，因此它仅适用于 `web` 中间件组中的路由。

当从 Inertia 处理器重定向时，请使用 [`inertia::flash`](/rust/docs/0.x/inertia#flash-data)，以便目标页面在其 `flash` 字段中接收到该消息。只有当你将 `Redirect::with` 中的值作为 prop 传递时（例如通过[共享会话键](/rust/docs/0.x/inertia#expired-pages)），Inertia 页面才能读取到该值。

<a id="redirecting-to-the-intended-page" name="redirecting-to-the-intended-page"></a>
### 重定向到预期页面

当访客访问需要身份验证的页面时，[`Authenticate`](/rust/docs/0.x/authentication#redirecting-guests) 会将该 URL 存储在会话中，并将他们发送到你的登录页面。在他们登录后，`Redirect::intended` 会将他们转发回最初请求的页面。如果会话中没有存储预期 URL，则会回退到你传入的路由：

```rust
use laravel::prelude::*;

pub async fn store() -> Redirect {
    // Log the user in...

    Redirect::intended(dashboard::show, ())
}
```

<a id="redirect-status-codes" name="redirect-status-codes"></a>
### 重定向状态码

默认情况下，重定向会以 `302 Found` 状态码响应。如果你需要不同的状态码，可以向 `status` 传入数字或 `StatusCode`，或者调用 `permanent` 进行 `301 Moved Permanently` 重定向：

```rust
Redirect::to("/login").status(303);
Redirect::to("/new-home").permanent();
```

如果你的应用程序使用 Inertia，Laravel 会在 `PUT`、`PATCH` 和 `DELETE` 请求之后[自动将 `302` 重定向转换为 `303`](/rust/docs/0.x/inertia#redirects)，因此你无需自己设置状态码。

<a id="files" name="files"></a>
## 文件

某些文件不应公开访问，例如只有其所有者才能查看的发票和报告。在检查用户拥有访问权限后，你可以从处理器中以 `File` 的形式返回磁盘上的文件。

<a id="file-downloads" name="file-downloads"></a>
### 文件下载

要提示用户的浏览器下载文件，请传入文件路径并返回 `File::download`。除非你使用 `name` 指定了其他名称，否则浏览器会按文件在磁盘上的名称保存该文件：

```rust
use laravel::http::File;

pub async fn report() -> File {
    File::download("storage/reports/q3.pdf").name("Q3 Report.pdf")
}
```
<a id="file-responses" name="file-responses"></a>
### 文件响应

若要在浏览器中直接显示文件（例如图片或 PDF）而不是下载它，可以返回 `File::new`：

```rust
use laravel::http::File;
use laravel::prelude::*;

pub async fn invoice(Params(id): Params<u64>) -> File {
    File::new(format!("storage/invoices/{id}.pdf"))
}
```

对于 `File::download` 和 `File::new`，Laravel 都会根据文件扩展名设置 `Content-Type` 响应头，并支持条件请求和范围请求，因此浏览器可以缓存文件并断点续传。如果磁盘上不存在该文件，Laravel 将返回 `404` 响应。相对路径会基于你的应用的[基础路径](/rust/docs/0.x/configuration#the-base-path)解析，而不是进程的工作目录。

> [!WARNING]
> 切勿直接根据不受信任的用户输入（例如来自请求的原始文件名）构建 `File` 路径。包含 `..` 或前导 `/` 的路径可能会让用户读取磁盘上的任意文件。请改用类型化的 ID、从数据库查询路径，或通过[文件系统磁盘](/rust/docs/0.x/filesystem)来提供文件。

如果存储的文件没有扩展名，可以使用 `content_type` 显式指定其内容类型：

```rust
pub async fn avatar(Params(id): Params<u64>) -> File {
    File::new(format!("storage/avatars/{id}")).content_type("image/png")
}
```

如果你仅为本次响应在磁盘上生成了临时文件（例如一次性导出），可以调用 `delete_after_send`，让 Laravel 在文件发送完成后将其删除：

```rust
pub async fn export() -> File {
    File::download("storage/exports/tmp-users.csv")
        .name("users.csv")
        .delete_after_send()
}
```

> [!NOTE]
> Laravel 无需路由即可直接提供 `public` 目录中的静态文件。请仅将 `File` 用于需要由路由决定是否提供访问的私有文件。

<a id="downloads-of-generated-content" name="downloads-of-generated-content"></a>
### 下载动态生成的内容

有时你可能希望将动态生成的内容（例如 CSV 导出）作为下载提供，而无需先将临时文件写入磁盘。只需返回包含文件名和内容的 `Download`，Laravel 便会根据文件名自动设置内容类型：

```rust
use laravel::http::Download;

use crate::models::User;

pub async fn export() -> laravel::Result<Download> {
    let users = User::all().await?;

    let mut csv = String::from("name,email\n");

    for user in users {
        csv.push_str(&format!("{},{}\n", user.name, user.email));
    }

    Ok(Download::new("users.csv", csv))
}
```

对于大型导出任务，将整个文件保存在内存中并不现实。当生成数据块可能会失败时（例如使用模型的 `cursor` 逐行读取数据），可以向 `Download::try_stream` 传入一个由数据块组成的[流](#streamed-responses)。Laravel 会在每个数据块生成后立即发送：

```rust
use laravel::http::Download;
use laravel::stream::StreamExt;

use crate::models::User;

pub async fn export() -> Download {
    let rows = User::query()
        .cursor()
        .map(|row| row.map(|user| format!("{},{}\n", user.name, user.email)));

    Download::try_stream("users.csv", rows)
}
```

如果你的数据块流不会失败，请改用 `Download::stream`。

<a id="streamed-responses" name="streamed-responses"></a>
## 流式响应

有些响应需要较长时间才能生成，例如 AI 模型逐 token 返回的回复或部署过程中的实时输出。流式响应无需等到整个响应准备就绪，而是在每个数据块可用时立即将其发送给客户端。

若要从异步闭包中流式传输数据块，可以返回 `Streamed::channel`。该闭包会在你的处理器返回后开始运行，并通过 `sender.send` 发送数据块：

```rust
use laravel::http::Streamed;

pub async fn deploy() -> Streamed {
    Streamed::channel(async |sender| {
        for step in ["Building", "Migrating", "Done"] {
            // Run the step...

            sender.send(format!("{step}\n")).await?;
        }

        Ok(())
    })
}
```

一旦客户端断开连接，`sender.send` 就会失败，因此 `?` 会干净地中止闭包。如果闭包返回任何其他错误，Laravel 会[报告](/rust/docs/0.x/errors#reporting-errors)该错误并立即中断响应，以便客户端能够感知到流被提前切断。

流式响应默认使用 `text/plain`。若要发送其他内容类型，可以在响应上链式调用 `content_type`：

```rust
pub async fn answer() -> Streamed {
    Streamed::channel(async |sender| {
        sender.send("# Summary\n\n").await?;
        sender.send("Here is the streamed Markdown reply.").await?;

        Ok(())
    })
    .content_type("text/markdown")
}
```

> [!NOTE]
> Laravel 会在你的处理器返回之后、发送响应体之前保存会话。请务必在返回流式响应之前的处理器代码中完成所有[会话](/rust/docs/0.x/session)修改，而不要放在生产者闭包内部。

如果你已经拥有一个不会失败的字节流或字符串 `Stream`（或使用 `stream!` 构建了一个），可以直接将其传入 `Streamed::new`。`laravel::stream` 模块重新导出了你所需的流工具，包括提供 `map` 和 `filter` 等方法的 `StreamExt`，以及用于通过 `yield` 构建异步流的 `stream!` 和 `try_stream!` 宏。

在前端，你可以使用 `@laravel/stream-react` 或 `@laravel/stream-vue` 中的 `useStream` hook 来消费流式响应。为你的前端安装对应的包：

```shell
npm install @laravel/stream-react
```

`useStream` 会发送 `POST` 请求，因此请在 `src/routes/web.rs` 中使用 `route.post` 注册路由，例如 `route.post("/deploy", deploys::deploy)`。该 hook 会从 `web` 路由组设置的 `XSRF-TOKEN` Cookie 中读取 CSRF 令牌。调用 `send` 后，该 hook 会自动将每个传入的数据块追加到 `data` 中：

```tsx
import { useStream } from "@laravel/stream-react";

export default function Deploy() {
    const { data, isFetching, isStreaming, send } = useStream("/deploy");

    return (
        <div>
            <pre>{data}</pre>
            {isFetching && <p>Connecting...</p>}
            <button onClick={() => send({})} disabled={isStreaming}>
                Deploy
            </button>
        </div>
    );
}
```

<a id="streamed-json-responses" name="streamed-json-responses"></a>
### 流式 JSON 响应

当你需要以 JSON 格式返回一个大型列表时（例如数据库中的所有用户），一次性将整个列表加载到内存中可能会既缓慢又昂贵。你可以改用 `JsonStream`，它会在每条数据到达时逐一序列化并发送。

对于可能会失败的流（例如模型查询的 `cursor`，每次从数据库读取一行），请使用 `JsonStream::try_new`。默认情况下，`JsonStream` 会将这些数据项作为一个 JSON 数组发送：

```rust
use laravel::http::JsonStream;

use crate::models::User;

pub async fn users() -> JsonStream {
    JsonStream::try_new(User::query().cursor()) // [{"id":1,...},...]
}
```

如果你更希望将该数组包装在一个顶层键下的 JSON 对象中，可以在流上链式调用 `key`：

```rust
pub async fn users() -> JsonStream {
    JsonStream::try_new(User::query().cursor()).key("users") // {"users":[{"id":1,...},...]}
}
```

如果查询在中途失败，Laravel 会[报告](/rust/docs/0.x/errors#reporting-errors)该错误并立即终止响应，因此客户端看到的是不完整的 JSON，而不是一个看似已完成的列表。如果你的流不会失败，请改用 `JsonStream::new`。若要自己构建一个可能失败的流而不使用查询游标，可以使用 `laravel::stream` 中的 `try_stream!`，它允许你在流主体内使用 `?`，并在每项准备就绪时通过 `yield` 输出。

在前端，`@laravel/stream-react` 或 `@laravel/stream-vue` 中的 `useJsonStream` hook 会读取流式响应，并在流结束时解析 JSON：

```tsx
import { useJsonStream } from "@laravel/stream-react";

type User = {
    id: number;
    name: string;
    email: string;
};

export default function Users() {
    const { data, send } = useJsonStream<{ users: User[] }>("/users");

    return (
        <div>
            <ul>
                {data?.users.map((user) => (
                    <li key={user.id}>{user.name}</li>
                ))}
            </ul>
            <button onClick={() => send({})}>Load Users</button>
        </div>
    );
}
```

<a id="event-streams" name="event-streams"></a>
### 事件流

当你希望在服务器上发生事件时向页面推送更新（例如实时的任务进度或添加到列表中的新任务），可以返回 `EventStream` 以发送服务器发送事件（`text/event-stream`）。向 `EventStream::channel` 传入一个异步闭包，为每个事件调用 `sender.send(...)`，并使用 `?` 处理错误。你发送的每个值可以是文本、`Json`、`Html` 或视图，Laravel 默认会将其作为 `update` 事件发送：

```rust
use laravel::http::sse::EventStream;
use laravel::prelude::*;
use laravel::task;
use serde_json::json;

use crate::models::Export;

pub async fn progress(mut export: Export) -> EventStream {
    EventStream::channel(async move |sender| {
        loop {
            sender.send(Json(json!({ "percent": export.percent }))).await?;

            if export.percent >= 100 {
                break;
            }

            task::sleep(1.seconds()).await;

            let Some(updated) = Export::find(export.id).await? else {
                break;
            };

            export = updated;
        }

        Ok(())
    })
}
```

一旦客户端断开连接，`sender.send` 就会失败，因此 `?` 会干净地中止闭包。如果闭包返回任何其他错误，Laravel 会[报告](/rust/docs/0.x/errors#reporting-errors)该错误并结束流，而不会发送最终的 `</stream>` 事件。

如果你想为事件指定一个自定义名称，以便浏览器可以单独监听，请将其数据包装在 `Event` 中：

```rust
use laravel::http::sse::Event;

sender.send(Event::new("export-progress", Json(json!({ "percent": export.percent })))).await?;
```

如果你已经拥有一个不会失败的 `Stream`（例如通过 `StreamExt::map` 转换后的 [Redis 订阅](/rust/docs/0.x/redis#pubsub)），可以直接将其传入 `EventStream::new`。

在前端，`@laravel/stream-react` 或 `@laravel/stream-vue` 中的 `useEventStream` hook 会监听 `update` 事件，并在每条消息到达时更新 `message`：

```tsx
import { useEventStream } from "@laravel/stream-react";

export default function Progress() {
    const { message } = useEventStream("/progress");

    return <div>{message}</div>;
}
```

当流中的所有事件发送完毕时，Laravel 会发送一个包含 `</stream>` 的最终 `update` 事件，以便 `@laravel/stream` hooks 知道流已经结束。如果你使用浏览器的 `EventSource` API 手动消费该流，请在收到 `</stream>` 时关闭连接，以防止浏览器自动重连：

```js
const source = new EventSource("/progress");

source.addEventListener("update", (event) => {
    if (event.data === "</stream>") {
        source.close();

        return;
    }

    console.log(event.data);
});
```

你可以使用 `end_with` 自定义最终事件，或使用 `without_end_event` 省略它：

```rust
EventStream::new(events).end_with(Event::new("done", "complete"));

EventStream::new(events).without_end_event();
```

在没有事件到达期间，Laravel 每 15 秒会发送一条注释，以防止代理服务器关闭连接。

<a id="responses-of-your-own" name="responses-of-your-own"></a>
## 自定义响应

如果你的应用中有多个处理器返回相同类型的响应，可以将其包装在实现了 `IntoResponse` 的自定义类型中。例如，一个将后台任务放入队列的 API 可以定义一个 `Accepted` 类型，将载荷序列化为 JSON 并附带 `202 Accepted` 状态码：

```rust
use laravel::prelude::*;

pub struct Accepted<T>(pub T);

impl<T: Serialize> IntoResponse for Accepted<T> {
    fn into_response(self) -> Response {
        (StatusCode::ACCEPTED, Json(self.0)).into_response()
    }
}
```

处理器现在可以直接返回 `Accepted(job)`，并且由于 `Accepted` 实现了 `IntoResponse`，它还自动获得了 `with_header`、`with_headers`、`with_cookie` 和 `without_cookie` 方法。

<a id="testing" name="testing"></a>
## 测试

若要测试你的路由返回的响应，可以通过测试 `Application` 发送请求，并在响应上链式调用断言。例如，以下测试验证了 `/feed` 返回 RSS 内容类型，以及 `/dashboard` 重定向到 `/home/dashboard`：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_feed_is_rss(app: Application) {
    app.get("/feed")
        .await
        .assert_ok()
        .assert_header("content-type", "application/rss+xml");
}

#[laravel::test]
async fn the_old_dashboard_redirects(app: Application) {
    app.get("/dashboard").await.assert_redirect_to("/home/dashboard");
}
```

要了解更多关于断言状态码、响应头、Cookie、重定向和 JSON 响应的内容，请查阅测试指南中的[可用断言](/rust/docs/0.x/testing#available-assertions)章节。如果你想检查重定向目标页面的内容，请查阅[跟踪重定向](/rust/docs/0.x/testing#following-redirects)。
