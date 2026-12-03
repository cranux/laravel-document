# 处理器

- [简介](#introduction)
- [编写处理器](#writing-handlers)
    - [基础处理器](#basic-handlers)
    - [处理器与路由](#handlers-and-routes)
- [处理器参数](#handler-arguments)
    - [当函数无法处理请求时](#when-a-function-cant-handle-requests)

<a id="introduction" name="introduction"></a>
## 简介

你可以将请求处理逻辑组织在处理器中，而无需在路由文件中把所有逻辑都写成闭包。处理器是一个用于处理请求的异步函数，相关的处理器会存放在同一个模块中。例如，`posts` 模块可以包含用于列出、展示和创建博客文章的处理器。应用程序将这些模块存放在 `src/http/handlers` 目录中。

<a id="writing-handlers" name="writing-handlers"></a>
## 编写处理器

<a id="basic-handlers" name="basic-handlers"></a>
### 基础处理器

处理器通过其参数请求所需的数据，并返回一个[响应](/rust/docs/0.x/responses)。例如，下面是一个位于 `src/http/handlers/posts.rs` 中的 `posts` 模块。它的 `index` 处理器用于列出所有文章，`show` 用于展示单篇文章，`store` 用于根据提交的表单创建一篇文章：

```rust
use laravel::inertia::{self, Page, props};
use laravel::model::create;
use laravel::prelude::*;

use crate::models::Post;

#[laravel::input(fills = Post)]
#[validate(authenticated)]
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[validate(required)]
    pub body: String,
}

pub async fn index() -> laravel::Result<Page> {
    let posts = Post::all().await?;

    Ok(inertia::render("Posts/Index", props! { posts }))
}

pub async fn show(post: Post) -> Page {
    inertia::render("Posts/Show", props! { post })
}

pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..input }).await?;

    Ok(redirect!(show, &post))
}
```

每个处理器只接收它需要的参数，Laravel 会在请求到来时提供这些参数：

- `show` 接收[路由 URI 指定的文章](/rust/docs/0.x/models#route-model-binding)，例如 `/posts/42` 对应的文章 42。如果没有文章具有该 ID，Laravel 会返回 `404` 页面，而 `show` 永远不会运行。
- `store` 接收经过[验证](/rust/docs/0.x/validation)的表单输入。如果输入无效，Laravel 会带着错误信息将用户重定向回表单页面。否则，`store` 会创建该文章并重定向到新文章的页面。

每个处理器都会返回一个 `laravel::Result`，因此它可以对任何错误使用 `?`。当处理器返回错误时，Laravel 会将错误[渲染](/rust/docs/0.x/errors)为响应，例如错误页面。

编写好模块后，请在 `src/http/handlers/mod.rs` 中声明它，以便路由文件可以使用其中的处理器：

```rust
pub mod posts;
```

<a id="handlers-and-routes" name="handlers-and-routes"></a>
### 处理器与路由

编写好处理器后，在路由文件（例如 `src/routes/web.rs`）中将路由指向该处理器。当请求匹配该路由的 URI 时，Laravel 会根据请求构建处理器的参数并调用该处理器：

```rust
use laravel::prelude::*;

use crate::http::handlers::posts;

pub fn routes(route: &mut Router) {
    route.get("/posts", posts::index);
    route.get("/posts/{post}", posts::show);
    route.post("/posts", posts::store);
}
```

由于每个路由都是由其处理器标识的，因此你可以通过指定处理器名称来链接到某个路由。例如，`route!(posts::show, &post)?` 会返回该文章的 URL，如 `http://example.com/posts/42`。要了解更多信息，请查阅路由指南中关于[链接到路由](/rust/docs/0.x/routing#routes-are-identified-by-their-handlers)的章节。

有些处理器只应针对特定用户运行，例如创建文章的处理器只应允许已登录用户访问。为了在处理器运行之前检查请求，可以将[中间件](/rust/docs/0.x/middleware)附加到处理器的路由上。例如，`Authenticate` 会将访客重定向到登录页面：

```rust
use laravel::auth::Authenticate;

route.post("/posts", posts::store).middleware(Authenticate);
```

许多模块都包含同一组处理器：`index`、`create`、`store`、`show`、`edit`、`update` 和 `destroy`，分别用于列出、创建、展示、修改和删除模型。你可以使用 `resource!(posts)` 一次性注册它们，而无需为每个处理器单独注册路由。要了解更多信息，请查阅路由指南中关于[资源路由](/rust/docs/0.x/routing#resource-routes)的章节。

<a id="handler-arguments" name="handler-arguments"></a>
## 处理器参数

处理器可以接收任意数量的参数。每个参数都是一个提取器：即 Laravel 在调用你的处理器之前从请求中构建的类型。如果 Laravel 无法构建某个参数，它会直接返回响应而不会调用处理器。例如，当文章不存在时返回 `404`，当输入无效时重定向回表单页面。

以下是处理器最常接收的参数：

| 参数 | 说明 |
| --- | --- |
| 模型，例如 `Post` | 由同名[路由参数](/rust/docs/0.x/models#route-model-binding)查找到的模型。 |
| `Authenticated<User>` | [已登录用户](/rust/docs/0.x/authentication#retrieving-the-logged-in-user)。它会将访客重定向到登录页面。 |
| `Auth<User>` | [认证](/rust/docs/0.x/authentication)状态，用于登录和退出用户，以及访客也可以访问的页面。 |
| `Valid<T>` | 请求的输入，已[验证](/rust/docs/0.x/validation)并转换为 `T`。 |
| `Query<T>` | [查询字符串](/rust/docs/0.x/requests#query-string-input)，已解析为 `#[laravel::query]` 结构体 `T`。 |
| `Request` | [请求](/rust/docs/0.x/requests)对象，包含其输入、通过 `request.session()` 获取的 [Session](/rust/docs/0.x/session)，以及通过 `request.user()` 获取的已登录用户。 |
| `Session` | 请求的 [Session](/rust/docs/0.x/session)，适用于 `web` 路由组中的路由。 |
| `Params<T>` | [路由参数](/rust/docs/0.x/routing#route-parameters)。 |
| `Inject<T>` | 来自服务容器的[服务](/rust/docs/0.x/container)。 |
| `Section<T>` | 你自己的[配置节](/rust/docs/0.x/configuration#your-own-config-sections)之一。 |
| `Inertia` | 请求的 [Inertia](/rust/docs/0.x/inertia) 状态，用于除 `inertia::render` 之外的页面选项。 |

`Valid<T>` 和 `Request` 都会读取请求体，而请求体只能读取一次。因此，处理器只能接收其中之一，且它必须是处理器的最后一个参数。例如，下面这个处理器用于更新已登录用户的个人资料，它先接收用户，最后接收经过验证的表单：

```rust
use laravel::model::update;
use laravel::prelude::*;

use crate::models::User;

#[laravel::input(fills = User)]
#[validate(authenticated)]
pub struct EditProfile {
    #[validate(required, max_length(255))]
    pub name: String,
}

pub async fn update(
    Authenticated(mut user): Authenticated<User>,
    Valid(input): Valid<EditProfile>,
) -> laravel::Result<Redirect> {
    update!(user { ..input }).await?;

    Ok(Redirect::back())
}
```

处理器也可以接收任何 Axum 提取器。不过，建议优先使用 Laravel 的 `Query<T>` 和 `Valid<T>`，而不是 Axum 的 `Query` 和 `Form` 提取器。当输入无效时，Axum 的 `Query` 和 `Form` 会直接返回纯文本响应并跳过应用程序的[错误处理](/rust/docs/0.x/errors)，导致用户永远看不到具体的错误信息。而使用 Laravel 的 `Query<T>`、`Valid<T>` 和 `Request::parse` 时，表单在重定向后能够收到错误信息，JSON 客户端会收到结构化的 JSON 错误，查询结构体也会干净地忽略无效的可选过滤条件。

<a id="when-a-function-cant-handle-requests" name="when-a-function-cant-handle-requests"></a>
### 当函数无法处理请求时

如果路由的处理器接收了 Laravel 无法构建的参数，或者参数顺序有误，该路由将无法编译，并报错 `"this function can't handle requests"`。常见原因是读取请求体的参数（例如 `Request`）被放在了另一个参数之前。该报错信息不会指出是哪个参数出了问题，因此可以给处理器加上 `#[debug_handler]` 来排查：

```rust
use laravel::prelude::*;
use laravel::routing::debug_handler;

#[debug_handler]
pub async fn update(request: Request, session: Session) -> Redirect {
    // Save the form, then redirect...
    todo!()
}
```

加上 `#[debug_handler]` 后，编译器会指向 `Request`，并提示它不能放在最后一个参数之前。要修复该处理器，只需将 `request` 移到 `session` 之后即可。你可以保留 `#[debug_handler]`，因为它只在编译期添加检查。
