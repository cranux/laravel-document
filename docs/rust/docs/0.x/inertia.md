# Inertia

- [简介](#introduction)
- [Inertia 中间件](#the-inertia-middleware)
- [根视图](#the-root-view)
    - [使用其他根视图](#using-another-root-view)
- [渲染页面](#rendering-pages)
    - [Props](#props)
    - [延迟 Props](#deferred-props)
    - [可见时加载](#load-when-visible)
    - [惰性及其他 Props](#lazy-deferred-and-other-props)
- [共享数据](#shared-data)
- [链接与预取](#links-and-prefetching)
    - [预取](#prefetching)
- [表单](#forms)
    - [验证错误](#validation-errors)
    - [闪存数据](#flash-data)
    - [重定向](#redirects)
- [轮询](#polling)
- [实时 Props](#live-props)
    - [配置客户端](#set-up-the-client)
    - [监听单个频道](#listen-on-one-channel)
    - [节流刷新](#throttle-refreshes)
    - [广播新值](#broadcast-new-values)
- [错误页面](#error-pages)
    - [将错误渲染为页面](#rendering-an-error-as-a-page)
    - [过期页面](#expired-pages)
- [历史记录加密](#history-encryption)
- [资源版本控制](#asset-versioning)
- [服务端渲染](#server-side-rendering)
- [测试页面](#testing-pages)
    - [作用域断言](#scoping-assertions)
    - [测试局部重载](#testing-partial-reloads)

<a id="introduction" name="introduction"></a>
## 简介

构建单页应用通常意味着需要维护两个独立的应用程序：服务端上的 JSON API，以及负责管理路由与数据获取的前端客户端。[Inertia](https://inertiajs.com) 让你无需编写 API。你可以像编写服务端渲染视图那样定义路由与处理器，每个处理器只需渲染一个 React、Vue 或 Svelte 页面组件并传入所需的 props。

例如，`src/http/handlers/posts.rs` 中的处理器加载一篇文章并将其传递给 `Posts/Show` 组件：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::Post;

pub async fn show(post: Post) -> Page {
    inertia::render("Posts/Show", props! { post })
}
```

`resources/js/pages/Posts/Show.tsx` 中的 React 组件会直接以 prop 的形式接收 `post`：

```tsx
type Post = {
    id: number;
    title: string;
    body: string;
};

export default function Show({ post }: { post: Post }) {
    return (
        <article>
            <h1>{post.title}</h1>
            <p>{post.body}</p>
        </article>
    );
}
```

Laravel 通过默认启用的 `inertia` Cargo 特性内置了 Inertia 支持。新建的 Laravel 应用已预先配置好 React、TypeScript、Tailwind 和 Vite Plus，并为你注册了 Inertia 中间件，因此你可以立即开始[渲染页面](#rendering-pages)。

> [!NOTE]
> 本指南介绍 Inertia 如何与 Laravel 集成以及其最常用的功能。有关持久化布局、手动访问、滚动管理以及 Vue 或 Svelte 适配器等客户端特性的完整详情，请查阅 [Inertia 文档](https://inertiajs.com/docs/v3)。

<a id="the-inertia-middleware" name="the-inertia-middleware"></a>
## Inertia 中间件

你可以在 `src/http/middleware` 中的应用 `HandleInertiaRequests` 中间件里配置 Inertia。它实现了 `inertia::Middleware` Trait，该 Trait 的所有方法都有默认实现，因此你只需重写需要定制的部分。默认情况下，新建的应用会向每个页面共享应用名称，并使用 `Error` 页面组件来渲染错误：

```rust
use laravel::inertia::{self, Props, props};
use laravel::prelude::*;

pub struct HandleInertiaRequests;

impl inertia::Middleware for HandleInertiaRequests {
    async fn share(&self, _request: &Request) -> laravel::Result<Props> {
        Ok(props! {
            name => laravel::config().app.name.clone(),
        })
    }

    fn error_page(&self) -> Option<&str> {
        Some("Error")
    }
}
```

该 Trait 的其他方法用于自定义[根视图](#using-another-root-view)和[资源版本](#asset-versioning)，而 `configure` 则用于调整诸如[历史记录加密](#history-encryption)等设置。

新建的应用会在 `src/app.rs` 中将 `HandleInertiaRequests` 注册到 `web` [中间件组](/rust/docs/0.x/middleware#middleware-groups)：

```rust
.with_middleware(|middleware, _| {
    middleware.web(|web| {
        web.append(inertia::middleware(HandleInertiaRequests));
    });
})
```

Inertia 仅在运行了 `HandleInertiaRequests` 的路由上生效。在 `web` 组之外的路由（例如 `api` 路由）上调用 `inertia::render` 将返回服务端错误。

<a id="the-root-view" name="the-root-view"></a>
## 根视图

用户首次访问你的应用时，会收到一个名为根视图的完整 HTML 文档，用于引导前端并挂载页面。后续的访问则只会获取下一个页面的 JSON 数据。默认情况下，根视图位于 `resources/views/app.html`：

```html
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        {{ vite_react_refresh() }}
        {{ vite("resources/js/app.tsx", "resources/js/pages/" ~ page.component ~ ".tsx") }}
        {{ inertia_head }}
    </head>
    <body>
        {{ inertia }}
    </body>
</html>
```

| 在根视图中 | 渲染内容 |
| --- | --- |
| `{{ inertia }}` | Inertia 挂载页面的根元素。 |
| `{{ inertia_head }}` | 页面的 [head 元数据](/rust/docs/0.x/head#in-inertia-pages)。 |
| `{{ page }}` | 包含 `component`、`props`、`url` 和 `version` 的页面对象。 |
| `{{ vite(...) }}` | Vite 入口文件的资源标签。 |
| `{{ vite_react_refresh() }}` | Vite 开发服务器运行时启用的 React Fast Refresh。 |

根视图是一个标准的[视图](/rust/docs/0.x/views)。它可以访问[与所有视图共享的数据](/rust/docs/0.x/views#sharing-data-with-all-views)，也可以继承布局。若只想为单次响应向根视图传递数据而不将其作为 Inertia prop 发送，可以在 `render` 后链式调用 `with_view_data`：

```rust
inertia::render("Dashboard", ()).with_view_data("theme", "dark")
```

在非[调试模式](/rust/docs/0.x/configuration#debug-mode)下，Laravel 会在启动时缓存根视图和 Vite 清单，因此在重新构建前端资源后请重启你的应用。

<a id="using-another-root-view" name="using-another-root-view"></a>
### 使用其他根视图

要将不同的模板渲染为根视图，请在 `HandleInertiaRequests` 上重写 `root_view`，并将视图名称传递给 `page.view`：

```rust
use laravel::inertia::{self, RootPage};
use laravel::view::Html;

impl inertia::Middleware for HandleInertiaRequests {
    fn root_view(&self, page: &RootPage<'_>) -> laravel::Result<Html> {
        page.view("layouts.inertia").render()
    }
}
```

<a id="rendering-pages" name="rendering-pages"></a>
## 渲染页面

要从处理器渲染 Inertia 页面，请使用页面组件名称及其 props 调用 `inertia::render`：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::User;

pub async fn show(user: User) -> Page {
    inertia::render("Users/Show", props! { user })
}
```

页面组件位于 `resources/js/pages` 目录中，因此 `"Users/Show"` 会渲染 `resources/js/pages/Users/Show.tsx`。

如果页面除了[共享数据](#shared-data)外不需要任何 props，请向 `inertia::render("Dashboard", ())` 传入 `()` 作为第二个参数。如果页面完全不需要处理器，可以直接使用 [`route.inertia("/about", "About")`](/rust/docs/0.x/routing#view-and-inertia-routes) 注册。

<a id="props" name="props"></a>
### Props

使用 `props!` 宏构建 props，其用法与视图的 `data!` 宏类似。它既支持直接传入局部变量名，也支持 `name => value` 键值对。对于非合法 Rust 标识符的键（例如用于嵌套 props 的点号路径），请用引号括起来：

```rust
inertia::render(
    "Users/Show",
    props! { user, can_edit => true, "auth.permissions" => ["edit"] },
)
```

键名会保留你所写的精确大小写，因此 `can_edit` 仍为 `can_edit`。如果前端期望使用驼峰命名，请写成 `canEdit => can_edit`。单独列出的变量会以借用方式传入，因此你之后仍可继续使用该变量；而 `name => value` 键值对则会获取所有权，除非你传入 `&value`。

你可以在 `props!` 内部使用 `if`、`else if`、`else` 和 `if let` 代码块来按条件包含 props：

```rust
inertia::render("Users/Show", props! {
    user,
    if user.is_admin {
        can_edit => true,
    }
    if let Some(team) = &user.team {
        team,
    }
})
```

条件为假的 `if` 代码块中的 prop 会被完全省略，而不会作为 `null` 发送（这与 `Option::None` 值不同）。如果条件表达式在一个分支返回 `inertia::once` 等 prop 辅助函数而在另一个分支返回 `null`，请使用 `inertia::null()`，以便两个分支具有相同的 `Prop` 类型：

```rust
inertia::render("Users/Show", props! {
    user => if let Some(user) = user {
        inertia::once(async move || user)
    } else {
        inertia::null()
    },
})
```

如果你更倾向于使用强类型结构体，也可以将任何实现了 `Serialize` 的结构体传递给 `inertia::render`，以替代 `props!`：

```rust
#[derive(Serialize)]
struct ShowProps {
    user: User,
    can_edit: bool,
}

inertia::render("Users/Show", ShowProps { user, can_edit: true })
```

每个 prop 都会发送到浏览器，并对任何查看页面的人可见。请仅发送页面需要的数据，并使用 `#[serde(skip)]` 标记私有的模型字段。`PasswordHash` 和 `RememberToken` 没有实现 `Serialize`，因此绝不会意外暴露在 props 中。

<a id="deferred-props" name="deferred-props"></a>
### 延迟 Props

当页面包含不应该延迟初始页面渲染的昂贵数据时（例如用户的文章列表或仪表盘分析数据），请将其包裹在 `inertia::defer` 中。Inertia 会在首次响应中省略该 prop，并在页面挂载后立即通过后台请求自动获取它：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::{Post, User};

pub async fn show(user: User) -> Page {
    let user_id = user.id;

    inertia::render("Users/Show", props! {
        user,
        posts => inertia::defer(async move || {
            Post::query().filter(Post::user_id.eq(user_id)).get().await
        }),
    })
}
```

由于 prop 回调会在处理器返回之后执行，因此它们无法借用处理器中的局部变量。请使用 `async move` 捕获拥有所有权的值，并复制或克隆处理器同时需要使用的任何数据（例如上面的 `user_id`）。

在前端，将延迟内容包裹在 Inertia 的 `<Deferred>` 组件中，并传入一个在 prop 加载期间显示的 `fallback` 元素：

```tsx
import { Deferred } from "@inertiajs/react";

type User = { id: number; name: string };
type Post = { id: number; title: string };

export default function Show({ user, posts }: { user: User; posts?: Post[] }) {
    return (
        <div>
            <h1>{user.name}</h1>

            <Deferred data="posts" fallback={<div>Loading posts...</div>}>
                <ul>
                    {posts?.map((post) => (
                        <li key={post.id}>{post.title}</li>
                    ))}
                </ul>
            </Deferred>
        </div>
    );
}
```

默认情况下，页面上所有延迟 props 会在同一次后续请求中一并获取。若要在单独的并行请求中获取较慢的 props，可以使用 `.group(...)` 为它们指定一个命名分组。你还可以链式调用 `.rescue()`，以便某个失败的 prop 不会阻止同一请求中的其他 props 加载：

```rust
posts => inertia::defer(async move || {
    Post::query().filter(Post::user_id.eq(user_id)).get().await
})
.group("posts")
.rescue(),
```

<a id="load-when-visible" name="load-when-visible"></a>
### 可见时加载

有时页面下方更靠后的区域（例如评论或相关条目）不需要立即加载，除非用户真正滚动到该位置。可以在服务端使用 `inertia::optional`，并在前端搭配 Inertia 的 `<WhenVisible>` 组件：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::{Comment, Post};

pub async fn show(post: Post) -> Page {
    let post_id = post.id;

    inertia::render("Posts/Show", props! {
        post,
        comments => inertia::optional(async move || {
            Comment::query().filter(Comment::post_id.eq(post_id)).get().await
        }),
    })
}
```

在前端，`<WhenVisible>` 会使用 `IntersectionObserver` 监听元素，并在其进入视口时自动请求 `comments` prop：

```tsx
import { WhenVisible } from "@inertiajs/react";

export default function Show({ post, comments }: { post: Post; comments?: Comment[] }) {
    return (
        <article>
            <h1>{post.title}</h1>
            <p>{post.body}</p>

            <WhenVisible data="comments" fallback={<div>Loading comments...</div>}>
                <ul>
                    {comments?.map((comment) => (
                        <li key={comment.id}>{comment.body}</li>
                    ))}
                </ul>
            </WhenVisible>
        </article>
    );
}
```

你可以传入一个像素级的 `buffer` prop，例如 `buffer={500}`，以便在用户完全滚动到该元素之前就开始加载数据。

<a id="lazy-deferred-and-other-props" name="lazy-deferred-and-other-props"></a>
### 惰性及其他 Props

除了延迟 props 之外，Inertia 还提供了多种 prop 辅助函数，用于控制每个 prop 何时求值以及客户端在局部重载（例如用户更改筛选条件时调用 `router.reload({ only: ['posts'] })`）期间如何更新它们：

| Prop | 行为 |
| --- | --- |
| `inertia::lazy(async \|\| { .. })` | 仅当该 prop 包含在响应中时才进行求值。 |
| `inertia::optional(..)` | 仅当局部重载显式请求时才发送。 |
| `inertia::always(value)` | 包含在每次响应中，即使是未请求它的局部重载也会包含。 |
| `inertia::merge(value)` | 追加到客户端现有的 prop 值中，例如用于“加载更多”列表。 |
| `inertia::once(..)` | 仅解析一次并在客户端缓存。链式调用 `.until(7.days())` 可在一段时间后使其过期，或使用 `.fresh_if(cond)` 按条件强制刷新。 |
| `inertia::scroll_with(async \|\| { .. })` | 为 Inertia 的 `<InfiniteScroll>` 组件包装一个[分页器](/rust/docs/0.x/pagination#infinite-scroll)（`inertia::scroll(paginator)` 则用于包装你已获取的分页器）。 |

你可以在任何 prop 上链式调用 `.when(condition, |prop| ..)` 来按条件应用修饰符。任何 prop 回调都可以返回 `laravel::Result` 并使用 `?`。Laravel 会像处理处理器错误一样处理回调错误，因此 `or_abort` 在回调中同样适用。
<a id="shared-data" name="shared-data"></a>
## 共享数据

有些数据需要在每个页面上都可用，例如导航栏中显示的当前登录用户。与其在每个处理器中手动传递这些数据，不如从 `HandleInertiaRequests::share` 返回，这样每个页面都会在接收自身 props 的同时收到这些数据。由于 `share` 是异步函数且返回 `laravel::Result`，因此它可以在其中查询数据库并使用 `?`。请保持共享数据精简，因为每个 Inertia 响应都会携带它。

要共享当前登录用户，可调用 [`request.user()`](/rust/docs/0.x/authentication#retrieving-the-logged-in-user)。对于访客，页面将接收到 `null`：

```rust
use laravel::inertia::{self, Props, props};
use laravel::prelude::*;
use serde_json::json;

use crate::models::User;

impl inertia::Middleware for HandleInertiaRequests {
    async fn share(&self, request: &Request) -> laravel::Result<Props> {
        let user: Option<User> = request.user().await?;

        Ok(props! {
            auth => json!({ "user": user }),
        })
    }
}
```

`share` 会在每次请求到达处理器之前运行。如果某个共享 prop 的计算开销较大，或者可能会被你的处理器修改（例如存储在 session 中的购物车商品数量），可以将其包装在 [`inertia::lazy`](#lazy-deferred-and-other-props) 中，这样 Inertia 就会在处理器返回后渲染页面时再对其进行求值。由于惰性回调无法借用 `request`，因此需要克隆 `Session` 句柄（它与当前请求共享 session 数据）并将其移动到闭包中：

```rust
async fn share(&self, request: &Request) -> laravel::Result<Props> {
    let session = request.session()?.clone();

    Ok(props! {
        cartCount => inertia::lazy(async move || {
            session.get::<Vec<String>>("cart").unwrap_or_default().len()
        }),
    })
}
```

由于 `share` 会在处理器运行之前读取已认证的用户，因此在用户登录或退出登录后务必执行重定向，以便下一个页面接收到更新后的用户信息。

<a id="links-and-prefetching" name="links-and-prefetching"></a>
## 链接与预取

要在页面之间导航而不触发完整的浏览器重新加载，请使用 Inertia 的 `<Link>` 组件来替代标准的 `<a>` 标签：

```tsx
import { Link } from "@inertiajs/react";

export default function Navigation() {
    return (
        <nav>
            <Link href="/dashboard">Dashboard</Link>
            <Link href="/posts">Posts</Link>
            <Link href="/logout" method="post" as="button">
                Log out
            </Link>
        </nav>
    );
}
```

当链接使用 `GET` 以外的请求方法（例如 `POST` 或 `DELETE`）时，请传入 `as="button"`，以便 Inertia 渲染 `<button>` 元素而不是锚点标签。

<a id="prefetching" name="prefetching"></a>
### 预取

为了让导航体验更加流畅迅速，可以为任意 `<Link>` 添加 `prefetch` prop。默认情况下，当用户将鼠标悬停在链接上超过 75 毫秒时，Inertia 会预取目标页面的数据并短暂缓存响应，从而在点击链接时立即渲染页面：

```tsx
import { Link } from "@inertiajs/react";

<Link href="/dashboard" prefetch>
    Dashboard
</Link>
```

如果希望在链接挂载时立即预取页面而不是等待鼠标悬停，可以传入 `prefetch="mount"`。你也可以使用 `cacheFor` 自定义预取响应的缓存时长：

```tsx
<Link href="/dashboard" prefetch="mount" cacheFor="1m">
    Dashboard
</Link>
```

由于用户可能只是将鼠标悬停在链接上而并未真正点击，因此你可以在 Rust 处理器中检查 [`request.prefetch()`](/rust/docs/0.x/requests#content-negotiation)，以跳过诸如增加页面浏览计数之类的副作用。

<a id="forms" name="forms"></a>
## 表单

Inertia 的 `<Form>` 组件和 `useForm` hook 可以向你的 Laravel 处理器提交标准的 HTTP 请求，而无需触发完整的浏览器重新加载。你的处理器只需验证输入、保存数据并返回重定向，Inertia 便会自动更新页面（或显示验证错误）。

对于大多数表单，Inertia 的 `<Form>` 组件用起来就像标准的 HTML `<form>`，同时通过 render prop 暴露 `errors`、`processing` 等状态：

```tsx
import { Form } from "@inertiajs/react";

export default function CreatePost() {
    return (
        <Form action="/posts" method="post">
            {({ errors, processing }) => (
                <>
                    <div>
                        <input type="text" name="title" placeholder="Title" />
                        {errors.title && <p>{errors.title}</p>}
                    </div>

                    <div>
                        <textarea name="body" placeholder="Write your post..." />
                        {errors.body && <p>{errors.body}</p>}
                    </div>

                    <button type="submit" disabled={processing}>
                        {processing ? "Publishing..." : "Publish"}
                    </button>
                </>
            )}
        </Form>
    );
}
```

当你需要以编程方式控制表单状态（例如动态修改字段或在提交后重置表单值）时，可以改用 `useForm` hook：

```tsx
import { useForm } from "@inertiajs/react";

export default function CreatePost() {
    const { data, setData, post, processing, errors } = useForm({
        title: "",
        body: "",
    });

    function submit(event: React.FormEvent) {
        event.preventDefault();
        post("/posts");
    }

    return (
        <form onSubmit={submit}>
            <div>
                <input
                    type="text"
                    value={data.title}
                    onChange={(event) => setData("title", event.target.value)}
                />
                {errors.title && <p>{errors.title}</p>}
            </div>

            <div>
                <textarea
                    value={data.body}
                    onChange={(event) => setData("body", event.target.value)}
                />
                {errors.body && <p>{errors.body}</p>}
            </div>

            <button type="submit" disabled={processing}>
                Publish
            </button>
        </form>
    );
}
```

在服务端，你的处理器使用 `Valid<T>` 验证提交的数据、保存记录并返回重定向：

```rust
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
) -> laravel::Result<Redirect> {
    let post = create!(Post { user: &user, ..input }).await?;

    Ok(redirect!(posts::show, &post))
}
```

如果验证失败，Laravel 会自动重定向回上一页并在页面上填充 `errors`，这样 `<Form>` 和 `useForm` 就能立即显示每个字段的错误信息，同时完整保留用户的输入。

> [!NOTE]
> 要了解有关文件上传、重置字段、脏状态（dirty state）以及其他客户端表单选项的更多信息，请参阅 [Inertia 表单文档](https://inertiajs.com/docs/v3/the-basics/forms)。

<a id="validation-errors" name="validation-errors"></a>
### 验证错误

使用 `Valid<T>` 或 `request.validate::<T>().await?` 通过[类型化验证](/rust/docs/0.x/validation)来校验表单提交。当验证失败时，Laravel 会自动重定向回上一页并填充页面的 `errors` prop，使 Inertia 的表单辅助工具能够显示每个字段的错误信息。

如果你的处理器检测到了验证规则未能捕获的错误（例如名称已被占用），可以使用 `invalid!` 返回该错误，它会自动重定向回上一页并填充 `errors` prop：

```rust
use laravel::validation::invalid;

invalid!(name => "This name is already in use.");
```

<a id="flash-data" name="flash-data"></a>
### 闪存数据

保存表单后，你通常希望在下一个页面上显示一条提示消息（toast）或确认横幅。此时可以调用 `inertia::flash`，它的工作方式类似于 [session 闪存数据](/rust/docs/0.x/session#flash-data)，但它会将值放入页面的 `flash` 字段而非 props 中，从而避免用户点击浏览器后退按钮时该消息再次出现：

```rust
use laravel::inertia;
use laravel::prelude::*;

pub async fn store() -> laravel::Result<Redirect> {
    // Create the user...

    inertia::flash("toast", "User created!")?;

    Ok(Redirect::back())
}
```

闪存的值可以是任意可序列化为 JSON 的类型。如果要将数据闪存到你正在直接渲染的页面上，可以在 `inertia::render` 后链式调用 `flash`：

```rust
inertia::render("Users/Index", props! { users }).flash("toast", "Welcome back!")
```

如果你想在单次链式调用中完成闪存消息并重定向，可以将 `Inertia` 作为处理器参数接收：

```rust
use laravel::inertia::{HttpResponse, Inertia};

pub async fn update(inertia: Inertia) -> HttpResponse {
    // Update the user...

    inertia.flash("toast", "User updated!").back()
}
```

在你的 React 布局中，可以从 `usePage().flash` 读取闪存的值。Inertia 默认将闪存值的类型定义为 `unknown`，因此在渲染 `toast` 之前请先检查它是否为字符串：

```tsx
import { usePage } from '@inertiajs/react';
import type { ReactNode } from 'react';

export default function Layout({ children }: { children: ReactNode }) {
    const { toast } = usePage().flash;

    return (
        <main>
            {typeof toast === 'string' && <div role="status">{toast}</div>}
            {children}
        </main>
    );
}
```

<a id="redirects" name="redirects"></a>
### 重定向

在 Inertia 处理器中，可以像往常一样使用 [`Redirect`](/rust/docs/0.x/responses#redirects) 进行重定向。在 `PUT`、`PATCH` 或 `DELETE` 请求之后，Laravel 会自动将 `302` 重定向转换为 `303`，以便浏览器使用 `GET` 请求跟随重定向。

由于 Inertia 的 XHR 访问无法跟随重定向到其他域名，因此在重定向到外部 URL（例如 Stripe 结账页面）或希望强制执行完整页面重新加载时，请返回 `inertia::location`：

```rust
use laravel::inertia::{self, HttpResponse};

pub async fn billing() -> laravel::Result<HttpResponse> {
    inertia::location("https://billing.stripe.com/p/session/test_123")
}
```

<a id="polling" name="polling"></a>
## 轮询

当页面需要在不配置 WebSockets 的情况下按固定时间间隔保持数据最新时，可以使用 Inertia 的 `usePoll` hook。只需传入以毫秒为单位的轮询间隔，Inertia 就会按该计划自动重新加载页面，并在组件卸载时停止轮询：

```tsx
import { usePoll } from "@inertiajs/react";

export default function Dashboard({ stats }: { stats: Stats }) {
    usePoll(5000);

    return <div>Active users: {stats.activeUsers}</div>;
}
```

要在每次轮询时仅刷新特定 props，可以将部分重载选项作为第二个参数传入。你还可以解构出 `start` 和 `stop` 来手动控制轮询：

```tsx
import { usePoll } from "@inertiajs/react";

export default function Notifications({ notifications }: { notifications: Notification[] }) {
    const { start, stop } = usePoll(
        5000,
        { only: ["notifications"] },
        { autoStart: false },
    );

    return (
        <div>
            <button onClick={start}>Start polling</button>
            <button onClick={stop}>Stop polling</button>
        </div>
    );
}
```

<a id="live-props" name="live-props"></a>
## 实时 Props

有些页面会展示在用户浏览期间可能发生变化的值，例如订单状态或未读通知数量。每当页面接收到匹配的[广播事件](/rust/docs/0.x/broadcasting)时，实时 prop 就会自动刷新。默认情况下，Inertia 客户端会针对该 prop 触发一次部分重载，从而从你的处理器获取最新值。

要使一个 prop 成为实时 prop，请将 `inertia::on(&event)` 传入其 `live` 方法。该 prop 会监听此事件所广播的每一个频道：

```rust
use laravel::event::Event;
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;

use crate::models::Order;

#[derive(Event)]
#[event(broadcast(private = "orders.{order_id}"))]
pub struct OrderUpdated {
    pub order_id: i64,
}

pub async fn show(Params(order_id): Params<i64>) -> laravel::Result<Page> {
    Ok(inertia::render("Orders/Show", props! {
        order => inertia::lazy(async move || Order::find(order_id).await)
            .live(inertia::on(&OrderUpdated { order_id })?),
    }))
}
```

`inertia::on` 只会读取事件的频道名称和事件名称，而不会派发该事件。要响应多个事件来刷新同一个 prop，可以为每个事件分别调用一次 `.live(...)`。实时 props 也可以是 `defer`、`optional`、`once` 或 `always`，但 `merge` props 不能设为实时。

<a id="set-up-the-client" name="set-up-the-client"></a>
### 配置客户端

实时 props 需要 Inertia 前端客户端 `3.11` 或更高版本，并且需要将一个传输层（transport）传递给 `createInertiaApp` 的 `live` 选项。当将 Reverb 与 React 结合使用时，请先[安装并配置 Echo](/rust/docs/0.x/broadcasting#installing-echo)，然后在 `resources/js/app.tsx` 中传入 `echo()` 传输层：

```js
import { createInertiaApp } from '@inertiajs/react';
import { echo } from '@inertiajs/react/echo';
import { configureEcho } from '@laravel/echo-react';

configureEcho({
    broadcaster: 'reverb',
    namespace: false,
});

createInertiaApp({
    live: echo(),
    // ...
});
```

当用户在页面之间导航时，Inertia 会自动完成订阅和取消订阅。私有频道和存在频道需要频道授权；要了解更多信息，请参阅事件广播指南中的[授权订阅](/rust/docs/0.x/broadcasting#authorizing-subscriptions)部分。

要在本地测试实时 props，请将[事件广播](/rust/docs/0.x/broadcasting#configuration)配置为使用 Reverb，并在运行应用程序和队列工作进程的同时运行 `laravel reverb:start`。要了解有关运行本地服务器的更多信息，请参阅 [WebSockets 指南](/rust/docs/0.x/websockets)。

<a id="listen-on-one-channel" name="listen-on-one-channel"></a>
### 监听单个频道

默认情况下，实时 prop 会监听其事件所广播的每一个频道。如果 `OrderUpdated` 同时在 `orders.42` 和 `orders` 上广播，那么每当任意订单发生变化时，该 prop 都会刷新。如果只想监听单个特定频道，或者在不构造事件实例的情况下进行订阅，请使用 `inertia::on_channel`：

```rust
use laravel::broadcast::Channel;

orders => inertia::defer(async || Order::all().await)
    .live(inertia::on_channel::<OrderUpdated>(Channel::private("orders")?)),
```

`on_channel` 会使用由 `#[derive(Event)]` 生成的事件名称。如果你的事件手动重写了 `broadcast_as`，请改用带事件实例的 `inertia::on`。

<a id="throttle-refreshes" name="throttle-refreshes"></a>
### 限制刷新频率

默认情况下，Inertia 客户端每秒最多刷新每个实时 prop 一次。要更改特定 prop 的这一时间间隔，可以链式调用 `.throttle(...)` 并传入一个时长。在该时间间隔内接收到的多个事件会合并为一次刷新：

```rust
orders => inertia::defer(async || Order::all().await)
    .live(inertia::on_channel::<OrderUpdated>(Channel::private("orders")?))
    .throttle(5.seconds()),
```

<a id="broadcast-new-values" name="broadcast-new-values"></a>
### 广播新值

默认情况下，每个正在监听事件的打开标签页都会向你的服务器发送一次部分重载请求；如果某个仪表盘同时在数千个浏览器中打开，这可能会引发流量峰值。若要在广播负载（payload）中直接推送更新后的 prop 值，可以在[自定义 `Broadcast` 实现](/rust/docs/0.x/broadcasting#custom-broadcasts)中实现 `broadcast_props`，并以 prop 名称作为键：

```rust
use laravel::broadcast::{Broadcast, Channel};
use laravel::event::Event;
use serde_json::{Value, json};

#[derive(Event)]
#[event(broadcast)]
pub struct OrderUpdated {
    pub order_id: u64,
    pub status: String,
}

impl Broadcast for OrderUpdated {
    fn broadcast_on(&self) -> laravel::Result<Vec<Channel>> {
        Ok(vec![Channel::private(format!("orders.{}", self.order_id))?])
    }

    fn broadcast_props(&self) -> laravel::Result<Value> {
        Ok(json!({ "order": { "id": self.order_id, "status": self.status } }))
    }
}
```

Inertia 客户端会直接在浏览器中更新这些 props，而无需发起额外的 HTTP 请求。

Inertia 客户端会在每次请求中发送页面的 socket ID，因此使用 `broadcast::event(event).to_others()` 派发事件可以跳过刷新触发此次变更的当前标签页。要了解有关广播派发选项的更多信息，请参阅事件广播指南中的[派发选项](/rust/docs/0.x/broadcasting#dispatch-options)部分。

> [!WARNING]
> 频道上的每个订阅者都会收到完全相同的广播负载。请仅广播所有订阅者都有权查看的 prop 值，而让与单个用户相关的数据通过常规的部分重载来刷新。
<a id="error-pages" name="error-pages"></a>
## 错误页面

当发生错误或访问者请求不存在的 URL 时，你通常希望错误页面能够匹配应用的布局。从 `HandleInertiaRequests::error_page` 返回一个组件名称，即可使用该 Inertia 组件渲染错误：

```rust
use laravel::inertia;

impl inertia::Middleware for HandleInertiaRequests {
    fn error_page(&self) -> Option<&str> {
        Some("Error")
    }
}
```

你的 `Error` 组件会接收一个 `error` prop（包含错误的 `status` 和 `message`，与内置[错误页面](/rust/docs/0.x/errors#error-pages)上显示的消息一致），以及你的共享 props。在 `Error` 组件内部请将共享 props 视为可选值，因为任何解析失败的共享 prop 都会从错误页面中省略。期望获取 JSON 的 API 请求仍会收到 JSON 响应，而在[调试模式](/rust/docs/0.x/errors#debug-mode)下的服务器故障仍会显示调试页面。

在运行 `HandleInertiaRequests` 的路由上，该组件会替换 HTML [错误视图](/rust/docs/0.x/errors#error-pages)。由于未匹配的 URL 不会运行路由中间件，新建应用会在 `src/routes/web.rs` 末尾添加 `route.fallback(async || laravel::abort(404))`，从而使 `404` 页面也通过你的 Inertia `Error` 组件进行渲染。

<a id="rendering-an-error-as-a-page" name="rendering-an-error-as-a-page"></a>
### 将错误渲染为页面

要使用专门的 Inertia 页面渲染特定错误类型（例如带有更新账单信息链接的银行卡被拒页面），请在 `src/app.rs` 中注册一个错误[渲染器](/rust/docs/0.x/errors#rendering-errors)，并通过 `request.inertia()` 渲染该页面：

```rust
use laravel::inertia::props;
use laravel::prelude::*;
use serde_json::json;

#[derive(Debug, thiserror::Error)]
#[error("Your card was declined.")]
pub struct CardDeclined {
    pub code: String,
}

Application::configure()
    .with_errors(|errors, _| {
        errors
            .status::<CardDeclined>(402)
            .render(|error: &CardDeclined, request, status| {
                if request.wants_json() {
                    let body = json!({
                        "message": error.to_string(),
                        "code": error.code,
                    });

                    return Some((status, Json(body)).into_response());
                }

                let page = request
                    .inertia()?
                    .render("Billing/CardDeclined", props! { code => &error.code });

                Some((status, page).into_response())
            });
    })
```

在未运行 `HandleInertiaRequests` 的路由上，`request.inertia()` 会返回 `None`，因此 `?` 会在这些路由上回退到 Laravel 的默认错误渲染。

<a id="expired-pages" name="expired-pages"></a>
### 过期页面

未通过 [CSRF 保护](/rust/docs/0.x/csrf#how-laravel-protects-your-application)的请求会收到 `419 Page Expired` 响应。HTTPS 上的现代浏览器可通过来源校验，但在纯 HTTP 环境或较旧的浏览器中，如果用户在打开表单期间会话过期，就会收到 `419` 响应。由于 CSRF 保护在 `HandleInertiaRequests` 之前运行，Laravel 会渲染内置的 `419` 页面，而 Inertia 客户端会在表单上方的模态框中将其显示出来。

为了获得更流畅的体验，可以通过在 `src/app.rs` 中注册一个[响应器](/rust/docs/0.x/errors#adjusting-every-error-response)，将用户连同提示信息一起重定向回其表单：

```rust
use laravel::prelude::*;

Application::configure()
    .with_errors(|errors, _| {
        errors.respond(|response, _error, request| {
            if response.status() == 419 && request.header("X-Inertia").is_some() {
                return Redirect::back()
                    .status(303)
                    .with("status", "The page expired. Please try again.")
                    .into_response();
            }

            response
        });
    })
```

请同时保留 `X-Inertia` 请求头检查和 `303` 状态码：

- 检查 `X-Inertia` 可将重定向限制在 Inertia 访问范围内，从而使 JSON 客户端仍能收到 `419` JSON 响应，跨站表单提交仍能收到错误页面。
- 返回 `303` 可指示浏览器使用 `GET` 请求跟随重定向。由于此时 `HandleInertiaRequests` 尚未运行，Laravel 还没有将 `PUT`、`PATCH` 或 `DELETE` 请求的 `302` 转换为 `303`，因此返回 `302` 会重复原始请求方法。

由于 `HandleInertiaRequests` 尚未运行，请使用 `Redirect::with` 将提示信息存储为[会话闪存数据](/rust/docs/0.x/session#flash-data)。要显示该提示信息，请在 `HandleInertiaRequests::share` 中从会话读取 `status`。目标页面会以 `props.status` 接收该提示信息，而不是在其 `flash` 字段中接收：

```rust
async fn share(&self, request: &Request) -> laravel::Result<Props> {
    Ok(props! {
        status => request.session()?.get::<String>("status"),
    })
}
```

<a id="history-encryption" name="history-encryption"></a>
## 历史记录加密

Inertia 会将每个页面的 props 缓存在浏览器的历史记录状态（history state）中，以便后退按钮无需向服务器发送请求即可立即恢复之前的页面。然而，在用户退出登录后，其他人点击后退按钮仍可能看到其会话中的私有页面。为防止这种情况，请在 `HandleInertiaRequests::configure` 中启用历史记录加密：

```rust
use laravel::inertia;

impl inertia::Middleware for HandleInertiaRequests {
    fn configure(&self, config: inertia::Config) -> inertia::Config {
        config.encrypt_history(true)
    }
}
```

然后在用户[退出登录](/rust/docs/0.x/authentication#logging-out)时调用 `inertia::clear_history()?`。Inertia 会丢弃其加密密钥，使浏览器的后退按钮无法再解密之前访问过的页面。

如果你只想加密特定页面，可以保持 `configure` 不变，并在 `inertia::render` 后链式调用 `.encrypt_history(true)`：

```rust
inertia::render("Billing/Invoices", props! { invoices }).encrypt_history(true)
```

历史记录加密依赖浏览器的 Web Crypto API，该 API 仅在 HTTPS 和 `localhost` 环境下可用。

<a id="asset-versioning" name="asset-versioning"></a>
## 资源版本控制

当你部署新的前端资源时，已经打开应用的用户仍在运行旧版本的 JavaScript。Inertia 会在他们下次访问时检测到版本不匹配，并执行一次整页重新加载，使他们自动获取最新资源。

默认情况下，Laravel 会通过对 Vite 构建清单（build manifest）进行哈希计算来生成资源版本。如果你想提供自己的资源版本，可以在 `HandleInertiaRequests` 上重写 `version`：

```rust
use laravel::inertia;

impl inertia::Middleware for HandleInertiaRequests {
    fn version(&self) -> Option<String> {
        Some(env!("CARGO_PKG_VERSION").to_owned())
    }
}
```

<a id="server-side-rendering" name="server-side-rendering"></a>
## 服务端渲染

如果没有服务端渲染，访问者首次加载页面时只会收到一个空的根容器，直到浏览器下载并执行你的 JavaScript bundle。服务端渲染（SSR）会在服务器上渲染该初始 HTML，从而使浏览器和搜索引擎能够立即收到完整的页面标记。

SSR 默认处于禁用状态。请在 `.env` 中启用它：

```ini
INERTIA_SSR=true
```

在本地开发期间，Vite 会按需渲染你的页面。在生产环境中，请使用 `npm run build:ssr` 构建 SSR bundle，并通过 `node bootstrap/ssr/app.js` 与你的 Laravel 二进制文件一起运行 SSR 服务器。请确保在启动应用前该 bundle 已存在，因为在非调试模式下 Laravel 仅在启动时检查一次。

如果 SSR 服务器不可达或页面渲染失败，Laravel 会自动回退到正常的客户端渲染。

> [!NOTE]
> 如果你部署到 [Laravel Cloud](https://laravel.com/cloud)，Cloud 可以自动为你构建并运行 Inertia SSR 服务器，无需额外的服务器管理。

<a id="testing-pages" name="testing-pages"></a>
## 测试页面

在你的 [HTTP 测试](/rust/docs/0.x/testing)中，对测试响应调用 `assert_inertia()`，即可对渲染的页面组件和 props 进行断言：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_user_page_shows_the_user(app: Application) {
    app.get("/users/1")
        .await
        .assert_inertia()
        .component("Users/Show")
        .has("user")
        .equals("user.name", "Taylor")
        .missing("user.password");
}
```

Prop 路径支持“点”表示法，例如 `user.name` 或 `users.0.name`。调用 `component(...)` 还会验证 `resources/js/pages` 中是否存在匹配的页面文件，因此组件名称拼写错误会导致测试失败。

| 断言 | 说明 |
| --- | --- |
| `component(name)`, `url(url)`, `version(version)` | 页面的组件、URL 或资源版本。 |
| `has(path)`, `missing(path)` | 某个 prop 是否存在或不存在。 |
| `has_any(&[..])` | 列出的 props 中至少存在一个。 |
| `equals(path, value)` | 某个 prop 的值（对象匹配忽略键顺序）。 |
| `satisfies(path, \|value: T\| ..)` | 某个 prop 能够反序列化为 `T` 并满足该闭包，例如 `\|views: u64\| views > 10`。 |
| `contains(path, item)` | 列表项或对象值与 `item` 完全相等。如需进行部分检查，请使用 `satisfies`。 |
| `has_count(path, count)`, `has_count_in(path, 1..=3)` | 列表或对象 prop 包含的项数。 |
| `deferred(group, &[..])` | 在指定分组中延迟加载的 props。 |
| `flash(path, value)`, `has_flash(path)`, `missing_flash(path)` | 页面的闪存数据。 |
| `scope(path, ..)`, `first(path, ..)`, `each(path, ..)` | 嵌套对象或列表项中的 props，如下方[作用域断言](#scoping-assertions)所示。 |

<a id="scoping-assertions" name="scoping-assertions"></a>
### 作用域断言

要对嵌套对象进行断言，请使用 `scope` 限定作用域。闭包内的路径均相对于所限定作用域的 prop。使用 `first` 可限定到列表的第一项，使用 `each` 可对列表中的每一项进行断言：

```rust
app.get("/posts")
    .await
    .assert_inertia()
    .has_count("posts", 2)
    .first("posts", |post| {
        post.equals("title", "Hello")
            .satisfies("views", |views: u64| views > 10)
            .scope("author", |author| author.equals("name", "Taylor").etc())
    })
    .each("posts", |post| post.has("id").missing("author.email").etc());
```

如果所限定作用域的对象中有任何 prop 未被断言，作用域闭包就会失败，从而捕获意外传入页面的 props。如果你想允许保留其余 props 而无需逐一断言，可以在作用域末尾调用 `etc()`。

<a id="testing-partial-reloads" name="testing-partial-reloads"></a>
### 测试局部重载

要测试页面在[局部重载](#lazy-deferred-and-other-props)期间的表现，可以直接重载已断言的页面。`reload_only` 仅请求指定的 props（对应 `router.reload({ only: [..] })`），`reload_except` 请求除列出项之外的所有 props，而 `reload` 会重载整个页面。每次重载都会复用原始请求的请求头、Cookie 以及已认证用户：

```rust
let page = app.get("/posts/1").await.assert_inertia();

page.missing("reviews");

page.reload_only(&["reviews"]).await.has_count("reviews", 3);

page.reload_except(&["reviews"]).await.has("post").missing("reviews");
```

要模拟浏览器在初始渲染后获取[延迟 props](#deferred-props)，请调用 `load_deferred_props`，或调用 `load_deferred_groups` 以仅加载特定的延迟分组：

```rust
let page = app.get("/dashboard").await.assert_inertia();

page.missing("stats").deferred("default", &["stats"]);

page.load_deferred_props().await.has("stats.visits");

page.load_deferred_groups(&["sidebar"]).await.has("teams");
```
