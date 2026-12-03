# 路由

- [基本路由](#basic-routing)
    - [默认路由文件](#the-default-route-files)
    - [可用的路由器方法](#available-router-methods)
    - [重定向路由](#redirect-routes)
    - [视图与 Inertia 路由](#view-and-inertia-routes)
    - [列出你的路由](#listing-your-routes)
- [路由参数](#route-parameters)
    - [可选参数](#optional-parameters)
    - [限制参数值](#restricting-parameter-values)
    - [路由参数中的模型](#records-in-route-parameters)
- [链接到路由](#routes-are-identified-by-their-handlers)
- [路由组](#route-groups)
    - [前缀](#prefixes)
    - [中间件](#middleware)
    - [域名路由](#domain-routing)
    - [Head 元数据](#head-metadata)
- [资源路由](#resource-routes)
    - [仅注册部分动作](#partial-resources)
    - [将资源嵌套在其父模块中](#nested-resources)
    - [将资源标记为单一资源](#single-resources)
    - [为部分动作添加中间件](#resource-middleware)
- [回退路由](#fallback-routes)
- [表单方法伪造](#form-method-spoofing)
- [访问当前路由](#accessing-the-current-route)
- [CORS](#cors)
- [健康检查路由](#the-health-route)

<a id="basic-routing" name="basic-routing"></a>
## 基本路由

当有人访问你应用中的页面或提交表单时，Laravel 会查看请求的方法和 URI（例如 `GET /greeting`），并查找与之匹配的路由。路由会告诉 Laravel 应该由哪段代码来处理该请求。最简单的路由将一个 URI 与一个返回响应的闭包配对：

```rust
use laravel::prelude::*;

pub fn routes(route: &mut Router) {
    route.get("/greeting", async || "Hello World");
}
```

闭包还可以通过其参数请求所需的数据，当请求到达时，Laravel 会自动提供这些数据。例如，接收 `User` 参数的闭包会收到 URI 中对应 ID 的用户，因此请求 `/users/1` 会返回 ID 为 1 的用户的名称。如果没有对应 ID 的用户，Laravel 则会返回 `404` 页面：

```rust
use crate::models::User;

pub fn routes(route: &mut Router) {
    route.get("/users/{user}", async |user: User| user.name);
}
```

对于快速编写页面而言，闭包非常方便，但随着应用的增长，充斥着大量闭包的路由文件会变得难以阅读，因为每个页面的逻辑都堆在一处。因此，大多数路由会改为指向一个[处理器](/rust/docs/0.x/handlers)：即位于 `src/http/handlers` 下各自模块中的异步函数。路由文件只保留一份简短的 URI 列表，而每个处理器则保存单个页面的代码。处理器的参数是提取器（extractor），例如[请求](/rust/docs/0.x/requests)、[服务](/rust/docs/0.x/container)或[路由参数](#route-parameters)，并且它会返回一个[响应](/rust/docs/0.x/responses)：

```rust
use crate::http::handlers::users;

pub fn routes(route: &mut Router) {
    route.get("/users", users::index);
    route.get("/users/{user}", users::show);
    route.post("/users", users::store);
}
```

<a id="the-default-route-files" name="the-default-route-files"></a>
### 默认路由文件

路由文件是一个接收 `Router` 的函数。你的应用将路由文件保存在 `src/routes` 中，并在 `src/app.rs` 中注册它们：

```rust
Application::configure()
    .with_routing(|routing, _| {
        routing
            .web(routes::web::routes)
            .api(routes::api::routes);
    })
```

对于大多数应用，你会从在 `src/routes/web.rs` 中定义路由开始。使用 `web` 注册的路由会运行在 `web` [中间件组](/rust/docs/0.x/middleware#middleware-groups)中，该中间件组提供了会话（session）、加密 Cookie 和 [CSRF 保护](/rust/docs/0.x/csrf)。

如果其他应用、脚本或服务需要调用你应用的 API，请在 `src/routes/api.rs` 中定义这些路由。使用 `api` 注册的路由是无状态的，并运行在 `api` 中间件组中。Laravel 会在 `src/routes/api.rs` 中每个 URI 的开头添加 `/api`，因此在该文件中定义的 `/users` 路由会响应 `/api/users`。你可以使用 `api_prefix` 更改此前缀：

```rust
routing.api(routes::api::routes).api_prefix("/api/v1");
```

要注册一个不运行上述任何中间件组的路由文件，请使用 `routes`。其中的路由不会启用会话、不会进行 CSRF 检查，也没有前缀，因此你可以自行选择它们的中间件：

```rust
// src/app.rs
.with_routing(|routing, _| {
    routing
        .web(routes::web::routes)
        .api(routes::api::routes)
        .routes(routes::webhooks::routes);
})
```

```rust
// src/routes/webhooks.rs
use laravel::prelude::*;

use crate::http::handlers::webhooks;
use crate::http::middleware::verify_stripe_signature;

pub fn routes(route: &mut Router) {
    route.middleware(verify_stripe_signature).group(|route| {
        route.post("/webhooks/stripe", webhooks::stripe);
    });
}
```

你可以多次调用 `web`、`api` 和 `routes`，以便将路由拆分到多个文件中。

闭包的第二个参数是你应用的配置，因此你可以仅在特定环境中注册某些路由：

```rust
.with_routing(|routing, config| {
    routing.web(routes::web::routes);

    if config.app.debug {
        routing.web(routes::debug::routes);
    }
})
```

<a id="available-router-methods" name="available-router-methods"></a>
### 可用的路由器方法

路由器为每种 HTTP 动词都提供了对应的方法：

```rust
route.get(uri, handler);
route.post(uri, handler);
route.put(uri, handler);
route.patch(uri, handler);
route.delete(uri, handler);
route.options(uri, handler);
```

`GET` 路由也会响应 `HEAD` 请求。要响应多个方法，请使用 `on`。要响应所有方法，请使用 `any`：

```rust
use laravel::http::Method;

route.on(&[Method::GET, Method::POST], "/search", search::show);
route.any("/webhooks/stripe", webhooks::stripe);
```

<a id="redirect-routes" name="redirect-routes"></a>
### 重定向路由

仅用于重定向到另一个 URI 的路由不需要处理器。使用 `redirect` 可返回 `302` 重定向，使用 `permanent_redirect` 可返回 `301` 重定向：

```rust
route.redirect("/here", "/there");
route.permanent_redirect("/here", "/there");
```

当你重命名站点的某一部分时，重定向会非常有用。假设你的博客文章从 `/posts` 移动到了 `/articles`。访客和搜索引擎仍然保留着旧链接，因此需要将它们重定向到新链接。目标地址可以使用与旧 URI 相同的参数：

```rust
route.permanent_redirect("/posts/{post}", "/articles/{post}");
route.permanent_redirect("/blog/{*slug}", "https://blog.example.com/{*slug}");
```

第二个重定向使用了通配符参数 `{*slug}`，它会捕获剩余的整个路径（包括其中的斜杠）。因此，`/blog/2026/hello-world` 会重定向到 `https://blog.example.com/2026/hello-world`，这在你将站点的整个板块迁移到另一个域名时非常实用。

<a id="view-and-inertia-routes" name="view-and-inertia-routes"></a>
### 视图与 Inertia 路由

有些页面背后没有任何业务逻辑，例如“关于我们”页面或定价页面，它们的内容完全存在于模板中。如果专门编写一个仅用于渲染页面的处理器，就会多出一个没有任何实质逻辑的空函数，因此路由本身可以直接渲染[视图](/rust/docs/0.x/views)或 [Inertia](/rust/docs/0.x/inertia) 页面。将视图名称传给 `view`，或将页面组件名称传给 `inertia` 即可：

```rust
route.view("/about", "about");
route.inertia("/pricing", "Pricing");
```

该视图只会接收到[与所有视图共享的数据](/rust/docs/0.x/views#sharing-data-with-all-views)，而页面也只会接收到你的[共享属性（shared props）](/rust/docs/0.x/inertia#shared-data)。如果需要传递更多数据，请编写一个处理器。这类路由以及重定向路由没有可用于[链接](#routes-are-identified-by-their-handlers)的处理器，因此请通过它们的 URI 进行链接。

<a id="listing-your-routes" name="listing-your-routes"></a>
### 列出你的路由

`route:list` [控制台命令](/rust/docs/0.x/console)可以为你展示应用中定义的每一条路由的概览：

```shell
laravel route:list
```

你还可以为该命令添加几个选项。`-v` 会显示每条路由的中间件，`--json` 则会以 JSON 格式输出列表，以便脚本和其他工具使用。如果只想查看部分路由，可以使用 `--path=admin` 按 URI 过滤，或使用 `--handler=users` 按处理器过滤。

<a id="route-parameters" name="route-parameters"></a>
## 路由参数

要捕获 URI 中的某个片段（例如用户的 ID），可以在花括号中定义一个路由参数：

```rust
route.get("/users/{user}", users::show);
route.get("/posts/{post}/comments/{comment}", comments::show);
```

处理器使用 `Params` 提取器来接收参数，它会将每个参数解析为你指定的类型，例如 `u64` 或 `String`。多个参数会按照它们在 URI 中的命名顺序以元组形式传入：

```rust
use laravel::prelude::*;

pub async fn show(Params(id): Params<u64>) -> String {
    format!("User {id}")
}

pub async fn show_comment(Params((post, comment)): Params<(u64, u64)>) -> String {
    format!("Comment {comment} on post {post}")
}
```

如果参数无法解析为其目标类型（例如当期望类型为 `u64` 时请求 `/users/taylor`），该请求会收到 `404` 响应，而你的处理器不会运行。

通配符参数写作 `{*path}`，它会捕获 URI 的剩余部分，包括其中的斜杠：

```rust
route.get("/files/{*path}", files::show);
```

当多条路由都能匹配同一个 URI 时，Laravel 会逐段进行比较。固定片段（如 `create`）优先于参数（如 `{user}`），而参数又优先于通配符（如 `{*path}`）。因此，即使你先注册了 `/users/{user}`，`/users/create` 仍然会匹配到 `/users/create` 路由。

<a id="optional-parameters" name="optional-parameters"></a>
### 可选参数

在参数名称后添加 `?` 可以使其对应的片段变为可选。可选参数必须位于 URI 的末尾：

```rust
route.get("/archive/{year?}/{month?}", archive::show);
```

这条路由会匹配 `/archive`、`/archive/2026` 和 `/archive/2026/10`。请为每个可选参数指定 `Option` 类型，并在处理器中自行决定默认值。下面这个处理器通过结构体来接收参数，这样可以让参数保持具名且条理清晰，从而避免将 `params.year` 与 `params.month` 混淆：

```rust
use laravel::prelude::*;

#[derive(Deserialize)]
pub struct ArchiveParams {
    year: Option<u16>,
    month: Option<u8>,
}

pub async fn show(Params(params): Params<ArchiveParams>) -> String {
    match params.year {
        Some(year) => format!("Archive for {year}, month {:?}", params.month),
        None => "All archives".to_owned(),
    }
}
```

使用元组同样可以，而且在只有一两个参数时更加简短。例如，`Params<(u16, Option<u8>)>` 就适用于 `/archive/{year}/{month?}`。

<a id="restricting-parameter-values" name="restricting-parameter-values"></a>
### 限制参数值

无法解析为其类型的参数会返回 `404`，因此你选择的类型本身就是对该参数的约束。如果只想接受一组固定值（例如商店的分类），可以将参数接收为枚举类型：

```rust
use laravel::prelude::*;

#[derive(Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Category {
    Movies,
    Songs,
    Paintings,
}

pub async fn show(Params(category): Params<Category>) -> &'static str {
    match category {
        Category::Movies => "Movies",
        Category::Songs => "Songs",
        Category::Paintings => "Paintings",
    }
}
```

当该处理器绑定到 `/categories/{category}` 时，`/categories/songs` 会进入处理器，而 `/categories/podcasts` 则会返回 `404`。

<a id="records-in-route-parameters" name="records-in-route-parameters"></a>
### 路由参数中的模型

当参数保存着某个模型的键（例如 `/posts/{post}` 中的文章 ID）时，可以直接将该[模型](/rust/docs/0.x/models#route-model-binding)作为处理器的参数。在处理器运行之前，Laravel 会自动从数据库中检索对应 ID 的文章并将其传入。如果不存在该 ID 的文章，Laravel 会返回 `404` 响应，你的处理器也不会运行：

```rust
use crate::models::Post;

pub async fn show(post: Post) -> String {
    post.title
}
```

如果要按其他字段（例如 slug）查找文章，请在冒号后指定该字段名，如 `/blog/{post:slug}`。要了解更多关于按 ID 以外的字段查找模型的内容，请参阅模型指南中的[自定义键](/rust/docs/0.x/models#customizing-the-key)一节。

如果需要在处理器参数之外的位置（例如在中间件中）查找模型，可以传入参数名来调用 `request.model`：

```rust
let post: Post = request.model("post").await?;
```

处理器可以同时接收一个模型和其他路由参数。将模型作为单独的参数接收，并使用 `Params` 接收其他参数。这里最适合使用结构体，因为它只会命名你需要的参数，从而跳过模型参数。例如，对于 `/posts/{post}/comments/{sort}` 路由：

```rust
use laravel::prelude::*;

use crate::models::Post;

#[derive(Deserialize)]
pub struct CommentParams {
    sort: String,
}

pub async fn index(post: Post, Params(params): Params<CommentParams>) -> String {
    format!("Comments on {}, sorted by {}", post.title, params.sort)
}
```

<a id="routes-are-identified-by-their-handlers" name="routes-are-identified-by-their-handlers"></a>
## 链接到路由

你可以通过路由的处理器（即注册路由时使用的函数）来链接到该路由。在处理器或中间件中，将处理器和所需参数传递给 `route!` 或 `redirect!`（两者均位于 [Prelude](/rust/docs/0.x/prelude) 中）：

```rust
let url = route!(users::show, 1)?; // http://localhost/users/1

let response = redirect!(users::show, 1);
```

你可以传入一个模型来代替其 ID。Laravel 会使用该模型的路由键来填充参数；除非你[自定义了键](/rust/docs/0.x/models#customizing-the-key)，否则默认即为其 ID：

```rust
let url = route!(posts::show, &post)?; // http://localhost/posts/42

let response = redirect!(posts::show, &post);
```

对于包含多个参数的路由，请按 URI 中命名的顺序传入它们，或者使用 `key = value` 按名称传入：

```rust
// http://localhost/posts/42/comments/7
let url = route!(comments::show, &post, &comment)?;
```

由于你的链接指向的是处理器而非 URI，因此你可以更改路由的 URI，而无需修改任何链接到它的代码。如果你重命名或移除了某个处理器，编译器会指出所有仍在使用它的 `route!` 和 `redirect!` 调用。

如果需要在[模板](/rust/docs/0.x/templates#urls)中生成 URL，请将按 `route:list` 输出格式书写好的处理器路径传给 `route`，后跟该路由的参数：

```html
<a href="{{ route("posts::show", post) }}">{{ post.title }}</a>
```

要了解更多关于生成 URL 的内容（包括添加查询字符串和创建签名 URL），请参阅 [URL 生成文档](/rust/docs/0.x/urls)。
<a id="route-groups" name="route-groups"></a>
## 路由组

路由组允许多个路由共享诸如前缀或中间件之类的属性，而无需在每个路由上重复定义。你也可以在一个路由组中嵌套另一个路由组。内部路由组的前缀会追加在外部路由组的前缀之后，并且内部路由组的路由会同时运行这两个路由组的中间件。

<a id="prefixes" name="prefixes"></a>
### 路由前缀

`prefix` 方法会为路由组中的每个路由添加 URI 前缀。例如，你可能希望每个管理后台路由都以 `/admin` 开头：

```rust
route.prefix("/admin").group(|route| {
    route.get("/users", admin::users::index); // Matches "/admin/users"...
});
```

<a id="middleware" name="middleware"></a>
### 中间件

要为路由组中的每个路由分配 [中间件](/rust/docs/0.x/middleware)，可以在调用 `group` 之前调用 `middleware`。你可以将其与其他属性组合使用：

```rust
use laravel::auth::Authenticate;

route.prefix("/admin").middleware(Authenticate).group(|route| {
    route.get("/", admin::dashboard);
    route.get("/reports", admin::reports);
});
```

你也可以为单个路由分配中间件。在路由组内部，路由会在路由组的中间件之后运行其自身的中间件。在这里，每个管理后台页面都要求用户已登录，而账单页面还额外要求已验证的电子邮箱地址：

```rust
use laravel::auth::{Authenticate, RequireVerifiedEmail};

route.prefix("/admin").middleware(Authenticate).group(|route| {
    route.get("/", admin::dashboard);
    route.get("/billing", admin::billing).middleware(RequireVerifiedEmail);
});
```

有时，路由组中的某个路由不应该运行该路由组的某项中间件。在该路由上调用 `without_middleware` 即可。下面这个状态页面位于 `/admin` 下，但任何人都可以访问它：

```rust
route.prefix("/admin").middleware(Authenticate).group(|route| {
    route.get("/", admin::dashboard);
    route.get("/status", admin::status).without_middleware::<Authenticate>();
});
```

`without_middleware` 同样适用于来自 `web` 和 `api` 路由组的中间件（例如 CSRF 保护），并且在 `group` 之前调用时也可作用于整个路由组。要了解更多信息，请查阅中间件指南中的 [排除中间件](/rust/docs/0.x/middleware#excluding-middleware) 部分。

<a id="domain-routing" name="domain-routing"></a>
### 域名路由

使用 `domain` 可以将路由组限制在特定主机上。域名可以将主机名的一部分捕获为参数，例如多租户应用中每个客户的账户：

```rust
route.domain("admin.example.com").group(|route| {
    route.get("/dashboard", admin::dashboard);
});

route.domain("{account}.example.com").group(|route| {
    route.get("/users/{user}", users::show);
});
```

第二个路由组匹配 `acme.example.com/users/42`。它的处理器会同时接收来自域名的账户参数和来自路径的用户参数。域名参数排在前面：

```rust
use laravel::prelude::*;

pub async fn show(Params((account, user)): Params<(String, u64)>) -> String {
    format!("User {user} on the {account} account")
}
```

带有域名的路由优先于没有域名的路由。在带有域名的路由中，最先注册的路由会优先匹配，因此请将具体的主机名注册在 `{account}.example.com` 这类模式之前。

> [!WARNING]
> 在生产环境中，Laravel 仅响应 `APP_URL` 中配置的主机及其子域名的请求。如果域名路由使用了其他域名（例如当你的 `APP_URL` 为 `https://example.com` 时使用了 `example.org`），请将该域名添加到你的 [受信任主机](/rust/docs/0.x/middleware#trusting-hosts) 中。否则，Laravel 会以 `400` 状态码拒绝其请求。

当你链接到这些域名上的某个路由时，请先传入域名参数，再传入路径参数：

```rust
let url = route!(users::show, "acme", 42)?; // http://acme.example.com/users/42
```

要了解更多信息，请查阅 URL 生成指南中的 [域名参数](/rust/docs/0.x/urls#domain-parameters) 部分。

<a id="head-metadata" name="head-metadata"></a>
### Head 元数据

`with_head` 用于为路由或路由组设置其 [head 元数据](/rust/docs/0.x/head)，例如页面标题：

```rust
use laravel::head::{Head, Robots};

route.get("/", welcome::show).with_head(Head::new().title("Welcome"));

route.with_head(Head::new().robots(Robots::None)).prefix("/admin").group(|route| {
    route.get("/dashboard", admin::dashboard).with_head(Head::new().title("Dashboard"));
});
```

当路由和其所属路由组同时设置了相同的标签（例如标题）时，Laravel 会使用路由上的值。处理器仍然可以通过调用 [`head::merge`](/rust/docs/0.x/head) 为自己的页面更改任意标签。

<a id="resource-routes" name="resource-routes"></a>
## 资源路由

大多数应用中的模型都需要同一套增删改查（CRUD）路由。例如，一个照片画廊需要一个列出所有照片的页面、一个上传新照片的表单、一个展示单张照片的页面，以及用于编辑和删除照片的路由。为每个模型逐一注册这七个路由会显得非常繁琐，因此 Laravel 可以一次性将它们全部注册。只需编写一个以对应操作命名的 [处理器](/rust/docs/0.x/handlers) 模块，然后使用 `resource!` 注册该模块即可：

```rust
use laravel::routing::resource;

use crate::http::handlers::photos;

pub fn routes(route: &mut Router) {
    resource!(photos);
}
```

`photos` 中每个与操作同名的公共函数都会获得对应操作的路由：

| 请求方法 | URI | 处理器 |
| --- | --- | --- |
| `GET` | `/photos` | `photos::index` |
| `GET` | `/photos/create` | `photos::create` |
| `POST` | `/photos` | `photos::store` |
| `GET` | `/photos/{photo}` | `photos::show` |
| `GET` | `/photos/{photo}/edit` | `photos::edit` |
| `PUT`, `PATCH` | `/photos/{photo}` | `photos::update` |
| `DELETE` | `/photos/{photo}` | `photos::destroy` |

不包含 `create` 或 `edit` 的模块（例如 API 模块）只会获得其余路由。

这些路由都是普通路由，因此它们的处理器可以接收照片作为 [模型](#records-in-route-parameters)。Laravel 会根据 `{photo}` 参数查找照片，若未找到则返回 `404`，并且你也可以直接使用模型本身来链接到该路由：

```rust
// src/http/handlers/photos.rs
use crate::models::Photo;

pub async fn show(photo: Photo) -> String {
    photo.title
}
```

```rust
let url = route!(photos::show, &photo)?; // http://localhost/photos/42
```

资源名称来自模块名称，其中的下划线会转换为连字符，因此 `blog_posts` 的路由为 `/blog-posts/{blog_post}`。路由参数是名称的单数形式，因此 `photos` 对应 `{photo}`，而 `categories` 对应 `{category}`。

<a id="partial-resources" name="partial-resources"></a>
### 仅注册部分操作

有时你只需要资源的部分路由。例如，发票（invoices）可能只需要列出和查看，而永远不会被编辑，因此你可以像编写 `use` 声明那样列出你需要的操作。如果你需要大部分操作，使用 `except` 指定要排除的操作会更简短。在下面的例子中，照片资源会获得除 `create` 和 `edit` 表单之外的所有路由：

```rust
use laravel::routing::{Action, resource};

resource!(invoices::{index, show});
resource!(photos).except([Action::Create, Action::Edit]);
```

<a id="nested-resources" name="nested-resources"></a>
### 在父级模块中嵌套资源

有些资源只有在另一个资源的上下文中才有意义。例如，照片画廊中的每条评论都是针对某张照片发布的。你会在 `/photos/42/comments` 列出照片 42 的评论，并在 `/photos/42/comments/7` 显示单条评论。要像这样嵌套资源，请将其处理器放在父级模块内的子模块中。评论处理器位于 `src/http/handlers/photos/comments.rs`，并在 photos 模块中声明：

```rust
// src/http/handlers/photos.rs
pub mod comments;
```

然后注册这个嵌套模块。Laravel 会根据这两个模块构建每个 URI：

```rust
resource!(photos::comments);
```

| 请求方法 | URI | 处理器 |
| --- | --- | --- |
| `GET` | `/photos/{photo}/comments` | `photos::comments::index` |
| `GET` | `/photos/{photo}/comments/create` | `photos::comments::create` |
| `POST` | `/photos/{photo}/comments` | `photos::comments::store` |
| `GET` | `/photos/{photo}/comments/{comment}` | `photos::comments::show` |
| `GET` | `/photos/{photo}/comments/{comment}/edit` | `photos::comments::edit` |
| `PUT`, `PATCH` | `/photos/{photo}/comments/{comment}` | `photos::comments::update` |
| `DELETE` | `/photos/{photo}/comments/{comment}` | `photos::comments::destroy` |

你的处理器可以同时接收照片和评论作为模型。Laravel 会从 `{photo}` 查找照片，并从 `{comment}` 查找评论：

```rust
// src/http/handlers/photos/comments.rs
use crate::models::{Comment, Photo};

pub async fn show(photo: Photo, comment: Comment) -> String {
    format!("{} on {}", comment.body, photo.title)
}
```

一旦评论存在，通常仅凭它自己的 ID 就足以找到它，而不需要前面加上照片的 ID。在这种情况下，如果你希望使用更短的 URI，可以调用 `shallow`。这样一来，针对单条评论的路由会省略照片参数，而用于列出和创建评论的路由则会保留它，因为它们需要知道评论属于哪张照片：

```rust
resource!(photos::comments).shallow();
```

| 请求方法 | URI | 处理器 |
| --- | --- | --- |
| `GET` | `/photos/{photo}/comments` | `photos::comments::index` |
| `GET` | `/photos/{photo}/comments/create` | `photos::comments::create` |
| `POST` | `/photos/{photo}/comments` | `photos::comments::store` |
| `GET` | `/comments/{comment}` | `photos::comments::show` |
| `GET` | `/comments/{comment}/edit` | `photos::comments::edit` |
| `PUT`, `PATCH` | `/comments/{comment}` | `photos::comments::update` |
| `DELETE` | `/comments/{comment}` | `photos::comments::destroy` |

并非每个存放处理器的文件夹都是父级资源。例如，如果你将管理后台页面保存在 `src/http/handlers/admin/` 中，`resource!(admin::users)` 会把 `admin` 视为父级资源，并将路由生成为 `/admin/{admin}/users`。在这种情况下，由于 `admin` 并不是一个实际的资源，请导入该模块并使用 [路由组](#prefixes) 添加 `/admin` 前缀：

```rust
use crate::http::handlers::admin::users;

route.prefix("/admin").group(|route| {
    resource!(users); // /admin/users, /admin/users/{user}, ...
});
```

<a id="single-resources" name="single-resources"></a>
### 将资源标记为单一资源

有些资源并不是一组事物的列表。每位用户都只有一个个人资料（profile），因此它的 URI 中不需要 ID：`/profile` 用于展示已登录用户的个人资料，`/profile/edit` 用于展示修改资料的表单。要注册这类 URI 中不含 ID 的资源，请调用 `single`：

```rust
resource!(profile).single();
```

如果在 `profile` 模块中有 `show`、`edit` 和 `update` 处理器，将会注册以下路由：

| 请求方法 | URI | 处理器 |
| --- | --- | --- |
| `GET` | `/profile` | `profile::show` |
| `GET` | `/profile/edit` | `profile::edit` |
| `PUT`, `PATCH` | `/profile` | `profile::update` |

单一资源可以拥有除 `index` 之外的任意操作，因为该资源只有一个实例，不需要列表页。

<a id="resource-middleware" name="resource-middleware"></a>
### 为部分操作添加中间件

`resource!` 会返回该资源的路由，因此你可以使用 `middleware` 为所有路由添加 [中间件](/rust/docs/0.x/middleware)，或使用 `middleware_for` 仅为其部分操作添加中间件。若要阻止某些操作运行路由组中的某个中间件，请调用 `without_middleware_for`。在下面的示例中，任何人都可以浏览照片，但只有已登录且验证了电子邮箱地址的用户才能上传、修改或删除照片：

```rust
use laravel::auth::{Authenticate, RequireVerifiedEmail};
use laravel::routing::{Action, resource};

route.middleware(Authenticate).group(|route| {
    resource!(photos)
        .middleware_for(
            [Action::Store, Action::Update, Action::Destroy],
            RequireVerifiedEmail,
        )
        .without_middleware_for::<Authenticate>([Action::Index, Action::Show]);
});
```

<a id="fallback-routes" name="fallback-routes"></a>
## 回退路由

如果没有回退路由，未匹配到任何路由的请求将会收到一个 `404` 页面。`fallback` 方法可以定义一个路由来代替处理这些请求：

```rust
route.fallback(pages::not_found);
```

应用的回退路由 `async || laravel::abort(404)` 会使用 Inertia [错误页面](/rust/docs/0.x/errors#error-pages) 来渲染未知页面。Web 路由文件中的回退路由会像该文件中的其他路由一样运行 `web` 中间件组。回退路由仅处理其所属路由组前缀下的 URI，例如，API 的回退路由处理 `/api/..`，而 Web 回退路由则处理其余所有请求。

<a id="static-files" name="static-files"></a>
在请求到达回退路由之前，如果 `public` 目录中存在匹配的文件，Laravel 会先提供该文件。

<a id="form-method-spoofing" name="form-method-spoofing"></a>
## 表单方法伪造

HTML 表单只能发送 `GET` 和 `POST` 请求。要从表单中调用 `PUT`、`PATCH` 或 `DELETE` 路由，可以添加一个隐藏的 `_method` 字段。Laravel 会将其值作为请求方法：

```html
<form action="/posts/1" method="POST">
    <input type="hidden" name="_method" value="DELETE">
    {{ csrf_field() }}
</form>
```

在上传文件的表单中，请将 `_method` 放在文件输入字段之前。[Inertia](/rust/docs/0.x/inertia) 和其他 JavaScript 客户端会发送真实的 `PUT`、`PATCH` 和 `DELETE` 请求，因此它们不需要 `_method`。
<a id="accessing-the-current-route" name="accessing-the-current-route"></a>
## 访问当前路由

有时，处理器之外的代码也需要知道匹配到了哪个路由，例如仅应用于部分页面的[中间件](/rust/docs/0.x/middleware)。要从请求中读取域名或路径参数，请调用 `request.route`。它会以字符串形式返回该参数；当路由没有该参数时，则返回 `None`：

```rust
if let Some(account) = request.route("account") {
    tracing::info!(account, "Serving an account page");
}
```

如果你需要将参数作为其他类型（例如数字）获取，请改用指定该类型的 `route_as`。与处理器的 `Params` 一样，当参数值不符合该类型时，它会响应 `404`：

```rust
let user_id: u64 = request.route_as("user")?;
```

`current_route` 方法返回匹配该请求的路由，而 `route_is` 则告诉你给定的处理器是否负责处理该请求：

```rust
if let Some(route) = request.current_route() {
    route.uri();     // "/users/{user}"
    route.handler(); // "app::http::handlers::users::show"
}

if request.route_is(users::show) {
    // ...
}
```

全局中间件在路由之前运行，因此 `current_route()` 在其中会返回 `None`。路由中间件和处理器则可以获取到匹配到的路由。

<a id="cors" name="cors"></a>
## CORS

当其他域上的 JavaScript 调用你的应用时（例如单页应用调用你的 API），浏览器会先询问你是否允许该请求。Laravel 会使用你[配置](/rust/docs/0.x/configuration)中的 `cors` 部分为你响应这些跨域资源共享（CORS）请求。默认情况下，任何源都可以调用 `api/*` 下的路由。

要更改允许哪些源调用你的应用，请编辑应用的 `src/config/cors.rs` [配置文件](/rust/docs/0.x/configuration#config-files)。以下示例添加了 `webhooks/*` 路径，仅允许 `https://app.example.com`，并允许请求携带 Cookie：

```rust
// src/config/cors.rs
use laravel::config;
use laravel::config::cors::{Allowed, Cors};
use laravel::time::ToSpan;

#[config::section]
fn cors() -> Cors {
    Cors {
        paths: vec!["api/*".to_owned(), "webhooks/*".to_owned()],
        methods: Allowed::Any,
        origins: Allowed::only(["https://app.example.com"]),
        origin_patterns: Vec::new(),
        headers: Allowed::Any,
        exposed_headers: Vec::new(),
        max_age: Some(0.seconds().into()),
        credentials: true,
    }
}
```

| 字段 | 允许的内容 | 默认值 |
| --- | --- | --- |
| `paths` | 响应跨域请求的路径，其中 `*` 为通配符 | `api/*` |
| `origins` | 可以调用你应用的源，其中 `*` 为通配符：`https://*.example.com` | 任意 |
| `origin_patterns` | 匹配其他源的正则表达式：`OriginPattern::new(r"https://pr-\d+\.preview\.dev")` | 无 |
| `methods` | 允许使用的方法 | 任意 |
| `headers` | 允许发送的请求头 | 任意 |
| `exposed_headers` | 其 JavaScript 允许读取的响应头 | 无 |
| `max_age` | 浏览器可以缓存预检请求结果的时长 | 无 |
| `credentials` | 请求是否可以携带 Cookie | `false` |

<a id="the-health-route" name="the-health-route"></a>
## 健康检查路由

你的应用会在 `/up` 处响应来自负载均衡器和正常运行时间监控器的健康检查，该路由在 `src/app.rs` 中设置：

```rust
.with_routing(|routing, _| {
    routing
        .web(routes::web::routes)
        .api(routes::api::routes)
        .health("/up");
})
```

一旦你的应用启动完成，它会响应 `200`；如果无法启动（例如某个扩展包的启动检查失败），则会响应 `503`。它在所有中间件之前运行，因此通过 IP 地址进行的探测也能正常工作。

健康检查路由不会检查你的数据库。如果你的应用在数据库不可用时不应该处理请求，可以在 `src/app.rs` 的 `booted` 回调中查询数据库。如果查询失败，应用将不会启动：

```rust
use laravel::db;

Application::configure()
    .booted(async |_| {
        db::query!("SELECT 1").statement().await?;

        Ok(())
    })
```
