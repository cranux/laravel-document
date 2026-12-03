# 视图

- [简介](#introduction)
- [创建和渲染视图](#creating-and-rendering-views)
    - [嵌套视图目录](#nested-view-directories)
    - [判断视图是否存在](#determining-if-a-view-exists)
    - [将视图渲染为字符串](#rendering-a-view-to-a-string)
- [向视图传递数据](#passing-data-to-views)
    - [与所有视图共享数据](#sharing-data-with-all-views)
    - [传递 HTML 标记](#passing-markup)
- [渲染片段](#rendering-fragments)
- [重载与部署视图](#reloading-views)
- [扩展包中的视图](#views-from-packages)
- [其他模板引擎](#other-template-engines)
- [测试视图](#testing-views)

<a id="introduction" name="introduction"></a>
## 简介

从路由处理器中以字符串形式返回完整的 HTML 文档并不现实。视图可以将你的 HTML 分离到 `resources/views` 下的专用文件中，使你的处理器专注于加载页面所需的数据。

Laravel 的视图是使用 [Jinja](https://jinja.palletsprojects.com) 语法编写的[模板](/rust/docs/0.x/templates)，并且它们渲染的每个值都会自动进行 HTML 转义。例如，位于 `resources/views/greeting.html` 中的一个简单问候视图如下所示：

```html
<!-- resources/views/greeting.html -->

<html>
    <body>
        <h1>Hello, {{ name }}</h1>
    </body>
</html>
```

新的 Laravel 应用大多使用 [Inertia](/rust/docs/0.x/inertia) 和 React 来构建 UI，这是交互式 Web 应用的最佳选择。不过，每当你需要服务端渲染的 HTML 页面（包括配合 [HTMX](https://htmx.org) 等工具），以及用于 Inertia 的[根视图](/rust/docs/0.x/inertia#the-root-view)和 HTML [邮件](/rust/docs/0.x/mail)时，视图依然非常有用。

> [!NOTE]
> 想了解循环、布局、过滤器和组件等模板语法的详细信息吗？请查看[模板指南](/rust/docs/0.x/templates)。

<a id="creating-and-rendering-views" name="creating-and-rendering-views"></a>
## 创建和渲染视图

要创建视图，请将一个扩展名为 `.html` 的文件放入 `resources/views` 中，然后使用 `view` 函数从处理器返回它：

```rust
use laravel::prelude::*;
use laravel::view::View;

pub async fn show() -> View {
    view("greeting", data! { name => "James" })
}
```

第一个参数是视图的名称（即它在 `resources/views` 中去掉 `.html` 扩展名后的路径），第二个参数是要传递给模板的数据。对于不需要数据的视图，可以像 `view("about", ())` 这样传入 `()`。

如果视图不存在，或者引用了未传递给它的变量，Laravel 会响应一个 `500` 错误。在[调试模式](/rust/docs/0.x/errors#debug-mode)下，错误页面会直接指向该模板的文件和行号。

对于不需要任何处理器逻辑或自身数据的静态页面，可以直接使用 [`route.view("/about", "about")`](/rust/docs/0.x/routing#view-and-inertia-routes) 注册它。

<a id="nested-view-directories" name="nested-view-directories"></a>
### 嵌套视图目录

视图可以按子目录组织在 `resources/views` 下。使用“点”表示法来引用嵌套视图，因此 `resources/views/admin/profile.html` 会被渲染为 `admin.profile`：

```rust
view("admin.profile", data! { name => "Taylor" })
```

模板也使用相同的点表示法来引用其他嵌套视图，例如 `{% extends "layouts.app" %}`。

<a id="determining-if-a-view-exists" name="determining-if-a-view-exists"></a>
### 判断视图是否存在

要在渲染视图之前检查其是否存在，请调用 `laravel::view::exists`。它会同时检查你应用中的视图以及由[扩展包](#views-from-packages)注册的视图：

```rust
if laravel::view::exists("admin.profile") {
    // ...
}
```

<a id="rendering-a-view-to-a-string" name="rendering-a-view-to-a-string"></a>
### 将视图渲染为字符串

有时你需要将视图渲染后的 HTML 作为字符串，而不是 HTTP 响应，例如在将生成的报告保存到[文件存储](/rust/docs/0.x/filesystem)时。调用 `render()` 生成一个 `Html` 值，然后使用 `into_string()` 将其转换为 `String`：

```rust
use laravel::prelude::*;
use laravel::storage;

pub async fn store() -> laravel::Result<Redirect> {
    let html = view("reports.summary", data! { month => "October", orders => 42 }).render()?;

    storage::put("reports/october.html", html.into_string()).await?;

    Ok(Redirect::to("/reports"))
}
```

<a id="passing-data-to-views" name="passing-data-to-views"></a>
## 向视图传递数据

使用 `data!` 宏向视图传递变量。直接列出局部变量即可以其自身名称传递，或者使用 `name => value` 为其指定自定义键名。每个条目都会成为一个模板变量，因此下面的视图可以遍历 `users` 并渲染 `{{ title }}`：

```rust
use laravel::prelude::*;
use laravel::view::View;

use crate::models::User;

pub async fn index() -> laravel::Result<View> {
    let users = User::all().await?;

    Ok(view("users.index", data! { users, title => "Users" }))
}
```

你也可以传递任何派生了 `Serialize` 的结构体，结构体的每个字段都会成为模板中的一个变量。当多个处理器渲染同一个视图时，定义结构体尤其有用，因为编译器会验证每个处理器是否都提供了所有必需的字段：

```rust
#[derive(Serialize)]
struct UserList {
    title: &'static str,
    users: Vec<User>,
}

pub async fn index() -> laravel::Result<View> {
    let users = User::all().await?;

    Ok(view("users.index", UserList { title: "Users", users }))
}
```

<a id="sharing-data-with-all-views" name="sharing-data-with-all-views"></a>
### 与所有视图共享数据

当你应用中的每个视图都需要同一个值（例如客服邮箱地址）时，可以在 `src/app.rs` 的 `with_views` 中将其全局共享：

```rust
use laravel::foundation::ApplicationBuilder;
use laravel::prelude::*;

pub fn configure() -> ApplicationBuilder {
    Application::configure()
        // ...
        .with_views(|views, config| {
            views.share("support_email", config.mail.from.email());
        })
}
```

扩展包可以在其服务提供者的 `register` 方法中调用 `app.views().share(...)` 来与所有视图共享数据。

对于因请求而异的数据（例如当前登录的用户），可以在[中间件](/rust/docs/0.x/middleware)中调用 `laravel::view::share`。只有在该次请求期间渲染的视图才会收到这个共享值：

```rust
use laravel::http::{Next, Request, Response, middleware};

use crate::models::User;

#[middleware]
pub async fn share_user(request: Request, next: Next) -> laravel::Result<Response> {
    let user: Option<User> = request.user().await?;

    laravel::view::share("user", user);

    Ok(next.run(request).await)
}
```

当同一个变量名在多个地方都有定义时，Laravel 会优先使用直接传递给 `view(...)` 的数据，其次是为当前请求共享的数据，最后是与所有视图全局共享的数据。

<a id="passing-markup" name="passing-markup"></a>
### 传递 HTML 标记

由于模板会对输出的每个值进行转义，在处理器中构建的原始 HTML 会被显示为纯文本。当你想渲染受信任的 HTML 标记（例如使用 [`markdown`](https://docs.rs/markdown) crate 从 Markdown 转换而来的文章正文）时，请使用 `Html::raw` 对其进行包装，并通过 `with_html` 传递：

```rust
use laravel::prelude::*;
use laravel::view::{Html, View};

use crate::models::Post;

pub async fn show(post: Post) -> View {
    let body = Html::raw(markdown::to_html(&post.body));

    view("posts.show", data! { post }).with_html("body", body)
}
```

`markdown::to_html` 会转义 Markdown 输入中的任何原始 HTML，因此即使对于用户编写的文章，这个示例也是安全的。

> [!WARNING]
> 切勿在未先进行转义或净化的情况下将不受信任的用户输入直接传递给 `Html::raw`。未经转义的 HTML 会被原样渲染，并可能导致跨站脚本（XSS）攻击。

<a id="rendering-fragments" name="rendering-fragments"></a>
## 渲染片段

有时请求只需要页面的某一部分，例如在用户输入时更新搜索结果列表。无需在第二个模板中重复编写标记，你可以从现有视图中渲染单个命名区块。例如，下面的视图将其列表包裹在一个 `results` 区块中：

```html
<!-- resources/views/users/index.html -->

{% extends "layouts.app" %}

{% block content %}
    <form method="GET" action="/users">
        <input type="search" name="q">
        <button type="submit">Search</button>
    </form>

    <ul id="results">
        {% block results %}
            {% for user in users %}
                <li>{{ user.name }}</li>
            {% endfor %}
        {% endblock %}
    </ul>
{% endblock %}
```

在 `View` 上调用 `fragment` 以仅渲染 `results` 区块：

```rust
use laravel::prelude::*;
use laravel::view::View;

use crate::models::User;

#[laravel::query]
pub struct Search {
    #[default]
    q: String,
    fragment: Option<String>,
}

pub async fn results(Query(search): Query<Search>) -> laravel::Result<View> {
    let users = User::query().filter(User::name.contains(&search.q)).get().await?;

    Ok(view("users.index", data! { users }).fragment("results"))
}
```

如果单个处理器同时服务于完整页面加载和局部更新，可以调用 `fragment_if`，使其仅在条件为真时渲染该区块：

```rust
pub async fn index(Query(search): Query<Search>) -> laravel::Result<View> {
    let users = User::query().filter(User::name.contains(&search.q)).get().await?;

    let partial = search.fragment.as_deref() == Some("results");

    Ok(view("users.index", data! { users }).fragment_if(partial, "results"))
}
```

现在 `/users?q=Alice` 会渲染完整页面，而 `/users?q=Alice&fragment=results` 只会渲染 `results` 区块，供你的 JavaScript 替换到 `#results` 中。

<a id="reloading-views" name="reloading-views"></a>
## 重载与部署视图

在[调试模式](/rust/docs/0.x/configuration#debug-mode)下，Laravel 会在每次渲染时从磁盘重新加载模板，因此你的修改在刷新浏览器后会立即生效。在非调试模式下，Laravel 会在首次渲染每个视图时对其进行编译，并将其缓存直到应用重启。

由于你的应用在运行时从 `resources/views` 读取视图，而不是将它们直接编译进二进制文件中，因此在部署到你自己的服务器时，请将 `resources/views` 与编译后的二进制文件一起放在应用的[基础路径](/rust/docs/0.x/configuration#the-base-path)下。如果你部署到 [Laravel Cloud](https://laravel.com/cloud)，这一步会自动为你处理。

<a id="views-from-packages" name="views-from-packages"></a>
## 扩展包中的视图

提供页面或邮件的[扩展包](/rust/docs/0.x/packages)会使用 `laravel::embed!` 将自己的模板嵌入二进制文件中，然后在其服务提供者中通过 `app.views()` 将它们注册到一个命名空间下：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;

pub struct BillingServiceProvider;

impl ServiceProvider for BillingServiceProvider {
    fn register(&self, app: &mut Registrar) {
        app.views().namespace("billing", laravel::embed!("resources/views"));
    }
}
```

扩展包视图使用 `namespace::` 前缀来引用，因此 `billing::invoice` 会解析到该扩展包的 `resources/views/invoice.html`。要在你的应用中覆盖扩展包的视图，请将自定义模板放在 `resources/views/vendor/billing/invoice.html`，Laravel 在回退到扩展包内嵌副本之前会先检查该路径。

如果你想将应用自己的一些视图存放在 `resources/views` 之外，`namespace` 也接受目录路径，例如在 `with_views` 中使用 `views.namespace("mail", "resources/mail")`。

<a id="other-template-engines" name="other-template-engines"></a>
## 其他模板引擎

Laravel 使用 [MiniJinja](https://docs.rs/minijinja) 渲染 `.html` 模板。要支持其他文件扩展名（例如 `.md`），请实现 `laravel::view::Engine` 并在服务提供者中注册它：

```rust
use laravel::container::Registrar;
use laravel::foundation::ServiceProvider;
use laravel::view::{Engine, Html, Template};

pub struct Markdown;

impl Engine for Markdown {
    fn render(&self, template: &Template<'_>) -> laravel::Result<Html> {
        Ok(Html::raw(markdown::to_html(&template.source()?)))
    }
}

pub struct MarkdownServiceProvider;

impl ServiceProvider for MarkdownServiceProvider {
    fn register(&self, app: &mut Registrar) {
        app.views().engine("md", Markdown);
    }
}
```

之后，任何具有该扩展名的视图都会由你的引擎渲染，因此 `view("about", ())` 会渲染 `resources/views/about.md`。

<a id="testing-views" name="testing-views"></a>
## 测试视图

在你的 [HTTP 测试](/rust/docs/0.x/testing)中，你可以断言响应渲染了哪个视图，并检查传递给它的数据：

```rust
use laravel::model::create;
use laravel::testing::prelude::*;

use crate::models::User;

#[laravel::test]
async fn the_users_page_lists_users(app: Application) -> laravel::Result<()> {
    create!(User { name: "Taylor", email: "taylor@laravel.com", password: "password" }).await?;

    app.get("/users")
        .await
        .assert_view_is("users.index")
        .assert_view_has("users.0.name", "Taylor")
        .assert_view_where("users", |users: Vec<User>| users.len() == 1);

    Ok(())
}
```

`assert_view_has`、`assert_view_missing`、`assert_view_present` 和 `assert_view_where` 支持“点”表示法，并检查直接传递给 `view(...)` 的数据（而不是全局[共享](#sharing-data-with-all-views)的数据）。要对渲染后的 HTML 输出本身进行断言，请使用 `assert_see`。
