# Inertia

- [简介](#introduction)
- [Inertia 中间件](#the-inertia-middleware)
- [根视图](#the-root-view)
    - [使用其他根视图](#using-another-root-view)
- [渲染页面](#rendering-pages)
    - [Props](#props)
    - [延迟 Props](#deferred-props)
    - [可见时加载](#load-when-visible)
    - [懒加载与其他 Props](#lazy-deferred-and-other-props)
- [共享数据](#shared-data)
- [链接与预取](#links-and-prefetching)
    - [预取](#prefetching)
- [表单](#forms)
    - [验证错误](#validation-errors)
    - [闪存数据](#flash-data)
    - [重定向](#redirects)
- [轮询](#polling)
- [实时 Props](#live-props)
    - [设置客户端](#set-up-the-client)
    - [监听单个频道](#listen-on-one-channel)
    - [限制刷新频率](#throttle-refreshes)
    - [广播新值](#broadcast-new-values)
- [错误页面](#error-pages)
    - [将错误渲染为页面](#rendering-an-error-as-a-page)
    - [过期页面](#expired-pages)
- [历史记录加密](#history-encryption)
- [资源版本控制](#asset-versioning)
- [服务端渲染](#server-side-rendering)
- [测试页面](#testing-pages)
    - [限定断言作用域](#scoping-assertions)
    - [测试部分重载](#testing-partial-reloads)

<a id="introduction" name="introduction"></a>
## 简介

构建单页应用通常意味着需要维护两个独立的应用程序：服务端上的 JSON API，以及负责管理路由和数据获取的前端客户端。[Inertia](https://inertiajs.com) 让你无需编写 API。你可以像编写服务端渲染[视图](/go/docs/0.x/views)一样定义路由和处理器，每个处理器都会使用所需的 props 来渲染 React、Vue 或 Svelte 页面组件。

例如，`handlers/posts/posts.go` 中的处理器加载一篇文章并将其传递给 `Posts/Show` 组件：

```go
package posts

import (
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Show", inertia.Props{"post": post})
}
```

`resources/js/pages/Posts/Show.tsx` 中的 React 组件直接将 `post` 作为 prop 接收：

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

Laravel 内置了对 Inertia 的支持，位于 `inertia` 包中。[新应用](/go/docs/0.x/installation)已预先配置好 React、TypeScript、Tailwind 和 [Vite](/go/docs/0.x/vite)，并为你添加了 Inertia 中间件，因此你可以立即开始[渲染页面](#rendering-pages)。

> [!NOTE]
> 本指南涵盖 Inertia 如何与 Laravel 集成及其最常用的功能。有关持久化布局、手动访问、滚动管理以及 Vue 或 Svelte 适配器等客户端功能的完整详情，请参阅 [Inertia 文档](https://inertiajs.com/docs/v3)。

<a id="the-inertia-middleware" name="the-inertia-middleware"></a>
## Inertia 中间件

你可以通过 `inertia.Middleware` 的字段来配置 Inertia。新应用会在 `bootstrap/app.go` 中将其追加到 `web` [中间件组](/go/docs/0.x/middleware)的[认证](/go/docs/0.x/authentication)中间件之后。每个字段都是可选的，因此你只需设置所需的字段即可。默认情况下，新应用会向每个页面共享应用名称和会话的 `status` 值，并使用 `Error` 页面组件渲染错误：

```go
package bootstrap

import (
	laravel "go.laravel.com"
	"go.laravel.com/auth"
	"go.laravel.com/config"
	"go.laravel.com/inertia"
	"go.laravel.com/web"

	"app/models"
	"app/resources"
)

func Options() laravel.Options {
	return laravel.Options{
		// ...
		Views: resources.Views,
		Middleware: func(m *laravel.Middleware, cfg *config.Config) {
			m.Web.Append(auth.Session[models.User]{})
			m.Web.Append(inertia.Middleware{
				Share:     share,
				ErrorPage: "Error",
			})
		},
	}
}

func share(r *web.Request) (inertia.Props, error) {
	return inertia.Props{
		"name":   config.From(r).App.Name,
		"status": r.Session().Get("status"),
	}, nil
}
```

`inertia.Middleware` 的其他字段用于自定义[根视图](#using-another-root-view)和[资源版本](#asset-versioning)，以及为每个页面开启[历史记录加密](#history-encryption)。`AllErrors` 会发送字段的[每条验证消息](#validation-errors)，而不仅仅是第一条。如果你的 `createInertiaApp` 调用将页面挂载在除 `app` 之外的元素中，请将 `RootID` 设置为相同的 `id`。

Inertia 仅在运行了 `inertia.Middleware` 的路由上有效。在 `web` 组之外的路由（例如 `routes/api.go` 中的路由）上调用 `inertia.Render` 将返回服务端错误。

<a id="the-root-view" name="the-root-view"></a>
## 根视图

用户首次访问你的应用时，会收到一个称为根视图的完整 HTML 文档，用于引导你的前端并挂载页面。后续访问则仅获取下一页的 JSON 数据。默认情况下，根视图为 `resources/views/app.html`：

```html
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        {{viteReactRefresh}}
        {{vite "resources/js/app.tsx" (print "resources/js/pages/" .Component ".tsx")}}
        {{.Head}}
    </head>
    <body>
        {{.Body}}
    </body>
</html>
```

根视图的数据是一个 `inertia.Root`，它包含以下字段：

| 在根视图中 | 渲染内容 |
| --- | --- |
| `{{.Body}}` | Inertia 挂载页面的根元素。 |
| `{{.Head}}` | 页面的[头部元数据](/go/docs/0.x/head#in-inertia-pages)，后跟[服务端渲染](#server-side-rendering)返回的其他任意 head 标签。 |
| `{{.Component}}` | 页面组件的名称，例如 `Users/Show`。 |
| `{{.Props}}`、`{{.URL}}`、`{{.Version}}` | 页面的 props、URL 和[资源版本](#asset-versioning)。 |
| `{{.Data}}` | 处理器通过 `inertia.ViewData` 传递的数据，如下所示。 |

根视图是一个标准[视图](/go/docs/0.x/views)，因此它可以调用任意 [Laravel 辅助函数](/go/docs/0.x/templates#laravels-helpers)（例如 `vite`），也可以使用布局。有时根视图需要一个页面组件不需要的值，例如 `<html>` 元素上用于深色主题的 class。若要在单次响应中仅向根视图传递数据而不将其作为 Inertia prop 发送，请在渲染前调用 `inertia.ViewData`：

```go
func Dashboard(r *web.Request) *web.Response {
	inertia.ViewData(r, "theme", "dark")

	return inertia.Render("Dashboard")
}
```

根视图从 `.Data` 中读取该值，例如 `<html lang="en" class="{{.Data.theme}}">`。Inertia 访问接收的是不含根视图的 JSON 格式页面，因此只有完整页面加载才会使用 `.Data`。

在[调试模式](/go/docs/0.x/errors#debug-mode)之外，Laravel 仅在启动时读取一次你的 Vite 构建产物，因此重新构建前端资源后请重启你的应用。

<a id="using-another-root-view" name="using-another-root-view"></a>
### 使用其他根视图

要将其他模板渲染为根视图，请将 `inertia.Middleware` 的 `RootView` 字段设置为该视图的名称：

```go
m.Web.Append(inertia.Middleware{
	RootView:  "layouts.inertia",
	Share:     share,
	ErrorPage: "Error",
})
```

<a id="rendering-pages" name="rendering-pages"></a>
## 渲染页面

要从处理器渲染 Inertia 页面，请返回带有页面组件名称及其 props 的 `inertia.Render`：

```go
package users

import (
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Users/Show", inertia.Props{"user": user})
}
```

页面组件位于 `resources/js/pages` 目录中，因此 `Users/Show` 会渲染 `resources/js/pages/Users/Show.tsx`。

如果页面除了[共享数据](#shared-data)外不需要其他 props，可以省略 props 参数：

```go
return inertia.Render("Dashboard")
```

对于希望在编译时对 props 进行类型检查的页面，请定义一个带有 `json` 标签和 `Component() string` 方法（满足 `inertia.Page` 接口）的结构体，然后返回 `inertia.RenderPage`。结构体字段可以包含普通值或 `*inertia.Prop` 包装器，例如 [`inertia.Defer`](#deferred-props)、[`inertia.Lazy`](#lazy-deferred-and-other-props) 或 [`inertia.Optional`](#load-when-visible)：

```go
type ShowUserPage struct {
	User     models.User   `json:"user"`
	CanEdit  bool          `json:"canEdit"`
	Posts    *inertia.Prop `json:"posts"`
	Activity *inertia.Prop `json:"activity"`
}

func (ShowUserPage) Component() string { return "Users/Show" }

func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	posts := model.Query[models.Post]().
		WhereEq("user_id", user.ID).
		Latest("created_at")

	activity := model.Query[models.Activity]().
		WhereEq("user_id", user.ID).
		Latest("created_at")

	return inertia.RenderPage(ShowUserPage{
		User:     user,
		CanEdit:  true,
		Posts:    inertia.Defer(posts.Get),
		Activity: inertia.Lazy(activity.Get),
	})
}
```

如果页面完全不需要处理器逻辑，可以直接在 `routes/web.go` 中使用 [`route.Inertia`](/go/docs/0.x/routing#view-and-inertia-routes) 注册它，并传入 URI 和组件名称：

```go
route.Inertia("/about", "About")
```

<a id="props" name="props"></a>
### Props

`inertia.Props` 是一个从每个 prop 名称到其值的映射（map），其值可以是任意可编码为 JSON 的内容，例如模型。要设置嵌套 prop，请使用点号编写其键名，例如 `"auth.permissions"` 会变成 `auth` 内的 `permissions`：

```go
return inertia.Render("Users/Show", inertia.Props{
	"user":             user,
	"canEdit":          true,
	"auth.permissions": []string{"users.edit"},
})
```

键名会严格保留你书写的大小写形式，并且它们正是组件读取的名称，因此请按照前端期望的方式（通常为驼峰命名法 camelCase）来命名 props。

如果只想在特定条件下包含某个 prop，可以在渲染前通过 `if` 语句将其添加到映射中：

```go
props := inertia.Props{"user": user}
if user.EmailVerifiedAt == nil {
	props["verificationNotice"] = "Please verify your email address."
}

return inertia.Render("Users/Show", props)
```

未添加的 prop 会被完全省略，而不会作为 `null` 发送；这与 nil 指针不同，页面会将 nil 指针接收为 `null`。

每个 prop 都会发送到浏览器，并且对查看页面的任何人可见。请仅发送页面所需的数据，并使用 `json:"-"` 将结构体的私有字段排除在 JSON 之外，就像新应用中的 `User` 模型对密码和记住令牌（remember token）所做的那样。

JavaScript 仅能精确表示最大为 `9007199254740991` 的整数，因此浏览器会对更大的整数（例如来自其他系统的 64 位 ID）进行舍入，从而导致基于该 ID 构建的链接指向错误的记录。如果你的 props 包含此类整数，请在 `inertia.Middleware` 上设置 `PreserveBigIntegers: true`，或在单个页面的处理器中调用 `inertia.PreserveBigIntegers(r)`。如果全局启用了 `PreserveBigIntegers`，可以调用 `inertia.PreserveBigIntegers(r, false)` 为特定页面关闭它。随后 Inertia 客户端会将这些整数作为 [`BigInt`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/BigInt) 接收，因此请在你的组件中将该 prop 的类型定义为 `bigint`。

<a id="deferred-props" name="deferred-props"></a>
### 延迟 Props

当页面包含不应延迟初始页面渲染的开销较大的数据时（例如用户的文章列表或仪表盘分析数据），请将其包装在 `inertia.Defer` 中。Inertia 会在首次响应中省略该 prop，并在页面挂载后立即通过后台请求自动获取它：

```go
package users

import (
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	posts := model.Query[models.Post]().WhereEq("user_id", user.ID).Latest("created_at")

	return inertia.Render("Users/Show", inertia.Props{
		"user":  user,
		"posts": inertia.Defer(posts.Get),
	})
}
```

prop 函数接收一个 `context.Context` 并返回一个值和错误，因此你可以直接传入查询的 `Get` 方法。对于其他操作，请传入函数字面量，例如 `inertia.Defer(func(ctx context.Context) (int, error) { ... })`。Laravel 会在处理器返回后、页面渲染时运行 prop 函数，并将请求的上下文（Context）传递给它们。

在前端，使用 Inertia 的 `<Deferred>` 组件包裹延迟加载的内容，并传入一个 `fallback` 元素，以便在 prop 加载期间显示：

```tsx
import { Deferred } from '@inertiajs/react';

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

默认情况下，页面上所有延迟的 props 会合并在单次后续请求中一起获取。若要在单独的并行请求中获取较慢的 props，请将分组名称作为第二个参数传递给 `inertia.Defer`。如果 prop 函数返回错误，页面将按处理器把错误传递给 `web.Fail` 一样处理失败。你可以链式调用 `.Rescue()`，使失败的 prop 被上报并忽略，而请求中的其他 props 仍能正常加载：

```go
"posts": inertia.Defer(posts.Get, "posts").Rescue(),
```

<a id="load-when-visible" name="load-when-visible"></a>
### 可见时加载

有时页面下方较远的部分（例如评论或相关条目）不需要提前加载，除非用户真正滚动到该位置。可以在服务端将 `inertia.Optional` 与前端 Inertia 的 `<WhenVisible>` 组件配合使用：

```go
func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	comments := model.Query[models.Comment]().WhereEq("post_id", post.ID)

	return inertia.Render("Posts/Show", inertia.Props{
		"post":     post,
		"comments": inertia.Optional(comments.Get),
	})
}
```

在前端，`<WhenVisible>` 使用 `IntersectionObserver` 监听该元素，并在其进入视口时通过部分重载（partial reload）请求 `comments` prop：

```tsx
import { WhenVisible } from '@inertiajs/react';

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

你可以传入一个像素值 `buffer` prop（例如 `buffer={500}`），以便在用户尚未完全滚动到该元素之前就开始加载数据。
<a id="lazy-deferred-and-other-props" name="lazy-deferred-and-other-props"></a>
### 惰性与其他 Prop

除了延迟加载的 Prop 之外，Inertia 还提供了其他 Prop 类型，用于控制每个 Prop 何时求值，以及客户端在局部重载（例如当用户更改筛选条件时调用 `router.reload({ only: ['posts'] })`）时如何更新它们：

| Prop | 行为 |
| --- | --- |
| `inertia.Lazy(fn)` | 仅在响应包含该 Prop 时才求值。`inertia.Props` 中的普通函数同样是惰性的。 |
| `inertia.Optional(fn)` | 仅在局部重载显式请求时才发送。 |
| `inertia.Always(value)` | 包含在每一次响应中，即使是未请求它的局部重载也是如此。 |
| `inertia.Merge(value)` | 追加到客户端现有的 Prop 值中，例如用于“加载更多”列表。可链式调用 `.Prepend()` 将新项目放到最前面，调用 `.MatchOn("id")` 替换页面中已有的项目，或调用 `.AppendAt("data")` 仅合并[分页器](/go/docs/0.x/pagination)中的列表。`inertia.DeepMerge(value)` 会在每一层深度上进行合并。 |
| `inertia.Once(value)` | 解析一次并在客户端缓存。可链式调用 `.For(24 * time.Hour)` 在指定时长后过期，调用 `.Until(t)` 在指定的 `time.Time` 过期，或调用 `.Fresh(condition)` 在条件为真时强制刷新。 |
| `inertia.Scroll(fn)` | 为 Inertia 的 `<InfiniteScroll>` 组件包装一个[分页器](/go/docs/0.x/pagination#infinite-scroll)。 |

你可以通过方法调用组合这些类型，例如 `inertia.Defer(fn).Merge()` 就是一个支持合并的延迟加载 Prop。

<a id="shared-data" name="shared-data"></a>
## 共享数据

有些数据需要在每个页面上都可用，例如导航栏中显示的已登录用户信息。与其在每个处理器中手动传递这些数据，不如从 `inertia.Middleware` 的 `Share` 函数中返回它，这样每个页面在接收自身 Prop 的同时也会收到这些共享数据。`Share` 除了返回 Prop 外还会返回一个错误，因此它可以在内部查询数据库；如果它返回了错误，请求就会像处理器返回错误一样失败。页面自身的 Prop 会覆盖同名的共享 Prop。由于每个 Inertia 响应都会携带共享数据，请尽量保持共享数据精简。

要将已登录用户共享给每个页面，可以在 [`bootstrap/app.go`](#the-inertia-middleware) 的 `share` 函数中使用 [`models.CurrentUser`](/go/docs/0.x/authentication#retrieving-the-logged-in-user) 添加 `"auth.user"`。对于未登录的访客，页面将收到 `null`：

```go
func share(r *web.Request) (inertia.Props, error) {
	return inertia.Props{
		"name":      config.From(r).App.Name,
		"auth.user": models.CurrentUser(r),
	}, nil
}
```

`Share` 会在每个请求到达处理器之前运行。如果某个共享 Prop 的计算开销较大，或者可能会被你的处理器修改（例如存储在会话中的购物车商品数量），请使用 [`inertia.Lazy`](#lazy-deferred-and-other-props) 对其进行包装，这样 Inertia 就会在你的处理器返回之后、页面渲染时才对其求值：

```go
package bootstrap

import (
	"context"

	"go.laravel.com/config"
	"go.laravel.com/inertia"
	"go.laravel.com/web"

	"app/models"
)

func share(r *web.Request) (inertia.Props, error) {
	return inertia.Props{
		"name":      config.From(r).App.Name,
		"auth.user": models.CurrentUser(r),
		"cartCount": inertia.Lazy(func(context.Context) (int, error) {
			cart, _ := r.Session().Value[[]string]("cart")

			return len(cart), nil
		}),
	}, nil
}
```

由于 `Share` 会在处理器运行之前读取已认证的用户，因此在用户登录或退出登录后务必执行重定向，以便下一个页面接收到更新后的用户信息。

有时，某个 Prop 只属于一组路由，例如 `/teams/{team}` 下路由中的当前活跃团队。与其在 `bootstrap/app.go` 中检查路由，不如在该路由组的中间件或处理器中调用 `inertia.Share`：

```go
func ShareTeam(r *web.Request, next web.Next) *web.Response {
	team, err := model.FromRoute[models.Team](r, "team")
	if err != nil {
		return web.Fail(err)
	}

	inertia.Share(r, "team", team)

	return next(r)
}
```

通过 `inertia.Share` 共享的 Prop 遵循与 `Middleware.Share` 相同的规则：页面自身的 Prop 会替换同名的共享 Prop，而诸如 `"auth.can"` 这样带点号的键会合并到共享对象中。

<a id="links-and-prefetching" name="links-and-prefetching"></a>
## 链接与预取

要在页面之间导航而不触发完整的浏览器重新加载，请使用 Inertia 的 `<Link>` 组件代替标准的 `<a>` 标签：

```tsx
import { Link } from '@inertiajs/react';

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

当链接使用 `GET` 以外的请求方法（例如 `POST` 或 `DELETE`）时，请传入 `as="button"`，以便 Inertia 渲染一个 `<button>` 元素而非 `<a>` 标签。

<a id="prefetching" name="prefetching"></a>
### 预取

为了让页面导航感觉像瞬时完成一样，可以为任意 `<Link>` 添加 `prefetch` 属性。默认情况下，当用户将鼠标悬停在链接上超过 75 毫秒时，Inertia 会预取目标页面的数据，并对响应进行短暂缓存，从而在点击链接时立即完成渲染：

```tsx
import { Link } from '@inertiajs/react';

<Link href="/dashboard" prefetch>
    Dashboard
</Link>
```

如果希望在链接挂载后立即预取页面而不是等待鼠标悬停，可以传入 `prefetch="mount"`。你也可以使用 `cacheFor` 自定义预取响应的缓存时长：

```tsx
<Link href="/dashboard" prefetch="mount" cacheFor="1m">
    Dashboard
</Link>
```

由于用户可能只是将鼠标悬停在链接上而并未真正点击，你可以在处理器中检查 [`r.IsPrefetch()`](/go/docs/0.x/requests#content-negotiation)，以跳过诸如增加页面浏览量计数器之类的副作用操作：

```go
if !r.IsPrefetch() {
	// Count the view...
}
```

<a id="forms" name="forms"></a>
## 表单

Inertia 的 `<Form>` 组件和 `useForm` Hook 可以向你的 Laravel 处理器提交标准的 HTTP 请求，而不会触发完整的浏览器重新加载。你的处理器负责验证输入、保存数据并返回重定向，随后 Inertia 会更新页面或显示验证错误。

对于大多数表单而言，Inertia 的 `<Form>` 组件用起来就像标准的 HTML `<form>`，同时通过 render prop 暴露 `errors`、`processing` 等状态：

```tsx
import { Form } from '@inertiajs/react';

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

当你需要以编程方式控制表单状态时（例如动态修改字段或在提交后重置表单值），请改用 `useForm` Hook：

```tsx
import { useForm } from '@inertiajs/react';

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

在服务端，你的处理器使用 `r.Validate` 验证提交的数据、保存记录并返回重定向：

```go
package posts

import (
	"go.laravel.com/auth"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type StorePost struct {
	Title string `json:"title"`
	Body  string `json:"body"`
}

func (StorePost) Authorize(r *web.Request) error {
	return auth.Authenticated(r)
}

func (f *StorePost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(255)),
		rule.Field(&f.Body, rule.Required),
	)
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StorePost]()
	if err != nil {
		return web.Fail(err)
	}

	post := models.Post{UserID: models.CurrentUser(r).ID, Title: form.Title, Body: form.Body}
	if err := model.Create(r, &post); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("posts.show", "post", post.ID)
}
```

如果验证失败，Laravel 会重定向回原页面并填充页面上的 `errors`，因此 `<Form>` 和 `useForm` 会立即显示各个字段的错误信息，同时保留用户已输入的内容。

> [!NOTE]
> 要了解有关文件上传、重置字段、脏状态（dirty state）以及其他客户端表单选项的更多信息，请参阅 [Inertia 表单文档](https://inertiajs.com/docs/v3/the-basics/forms)。

<a id="validation-errors" name="validation-errors"></a>
### 验证错误

使用 [`r.Validate`](/go/docs/0.x/validation) 验证表单提交，并将其返回的错误传递给 `web.Fail`。当验证失败时，Laravel 会重定向回原页面，并在页面的 `errors` Prop 中填充每个字段的第一条错误消息（例如 `{"title": "The title field is required."}`），以便 Inertia 的表单辅助工具显示各个字段的错误。

如果你的表单需要一次性显示某个字段的所有问题（例如新密码违反的每一条规则），请在 `inertia.Middleware` 上设置 `AllErrors: true`。此时每个字段都会包含一个消息列表，因此在页面上请将 `errors` 的类型定义为字符串列表。

如果你的处理器检测到了验证规则未能捕获的错误（例如名称已被占用），请返回包含该字段及其错误消息的 [`web.Invalid`](/go/docs/0.x/validation#adding-errors-after-validation)。Laravel 会重定向回原页面并填充 `errors` Prop：

```go
return web.Invalid("name", "This name is already in use.")
```

<a id="flash-data" name="flash-data"></a>
### 闪存数据

保存表单后，你通常希望在下一个页面显示提示条（toast）或确认横幅。此时可以调用 `inertia.Flash`，它的工作方式类似于[会话闪存数据](/go/docs/0.x/session#flash-data)，但会将值放在页面的 `flash` 字段而非 `props` 中返回，这样当用户点击浏览器的后退按钮导航时，该消息不会再次出现：

```go
func Store(r *web.Request) *web.Response {
	// Create the user...

	inertia.Flash(r, "toast", "User created!")

	return web.Back()
}
```

闪存的值可以是任何能够编码为 JSON 的数据。如果要将数据闪存到你直接渲染的页面上，请在调用 `inertia.Render` 之前调用 `inertia.Flash`：

```go
inertia.Flash(r, "toast", "Welcome back!")

return inertia.Render("Users/Index", inertia.Props{"users": users})
```

在你的 React 布局中，可以从 `usePage().flash` 读取闪存的值。Inertia 默认将 `flash` 值的类型定义为 `unknown`，因此在渲染 `toast` 之前，请先检查它是否为字符串：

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

在 Inertia 处理器中，可以像往常一样使用 [`web.Redirect`](/go/docs/0.x/responses#redirects) 进行重定向。在 `PUT`、`PATCH` 或 `DELETE` 请求之后，`inertia.Middleware` 会将 `302` 重定向转换为 `303`，以便浏览器使用 `GET` 请求跟随重定向。

由于 Inertia 访问无法跟随跳转到其他域名的重定向，因此当重定向到外部 URL（例如 Stripe 结账页面）或希望强制执行完整的页面重新加载时，请返回 `inertia.Location`：

```go
func Billing(r *web.Request) *web.Response {
	return inertia.Location("https://billing.stripe.com/p/session/test_123")
}
```

<a id="polling" name="polling"></a>
## 轮询

当页面需要按固定时间间隔保持最新状态而又不想配置 WebSocket 时，可以使用 Inertia 的 `usePoll` Hook。只需传入以毫秒为单位的轮询间隔，Inertia 就会按该计划重新加载页面，并在组件卸载时停止轮询：

```tsx
import { usePoll } from '@inertiajs/react';

export default function Dashboard({ stats }: { stats: Stats }) {
    usePoll(5000);

    return <div>Active users: {stats.activeUsers}</div>;
}
```

如果只想在每次轮询时刷新特定的 Prop，可以将局部重载选项作为第二个参数传入。你还可以解构出 `start` 和 `stop` 来手动控制轮询：

```tsx
import { usePoll } from '@inertiajs/react';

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
## 实时 Prop

有些页面会显示在用户浏览期间发生变化的值，例如订单状态或未读通知数量。每当页面收到匹配的[广播事件](/go/docs/0.x/broadcasting)时，实时 Prop（live prop）就会自动刷新。默认情况下，Inertia 客户端会针对该 Prop 触发一次局部重载，从而从你的处理器获取最新值。

要将某个 Prop 设为实时 Prop，请将事件传入其 `Live` 方法。该 Prop 会监听该事件的 `BroadcastOn` 返回的每一个频道：

```go
package orders

import (
	"context"
	"fmt"

	"go.laravel.com/broadcast"
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

type OrderUpdated struct {
	OrderID int64 `json:"order_id"`
}

func (e OrderUpdated) BroadcastOn() []broadcast.Channel {
	return []broadcast.Channel{broadcast.Private(fmt.Sprintf("orders.%d", e.OrderID))}
}

func Show(r *web.Request) *web.Response {
	id, err := r.PathInt("order")
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Orders/Show", inertia.Props{
		"order": inertia.Lazy(func(ctx context.Context) (models.Order, error) {
			return model.Find[models.Order](ctx, id)
		}).Live(OrderUpdated{OrderID: id}),
	})
}
```

在你的应用中，正如本页后续示例所假设的那样，`OrderUpdated` 会与其他事件一起放在 `events` 包中。`Live` 仅读取事件的频道和名称，并不会广播该事件。要让一个 Prop 响应多个事件并刷新，请将每个事件都传入 `Live`。实时 Prop 也可以与 `Defer`、`Optional`、`Once` 或 `Always` 结合使用，而 `inertia.Live(value, event)` 可以将普通值设为实时 Prop，不过支持合并的 Prop 不能设为实时 Prop。

<a id="set-up-the-client" name="set-up-the-client"></a>
### 配置客户端

实时 Prop 需要 Inertia 前端客户端 `3.11` 或更高版本，并且需要将一个传输层（transport）传递给 `createInertiaApp` 的 `live` 选项。如果你的应用使用的是更早版本的客户端，请先进行更新：

```shell
npm install @inertiajs/react@^3.11.0 @inertiajs/vite@^3.11.0
```

在 React 中使用 Reverb 时，请先[安装并配置 Echo](/go/docs/0.x/broadcasting#installing-echo)，然后在 `resources/js/app.tsx` 中传入 `echo()` 传输层：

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

当用户在页面之间导航时，Inertia 会自动订阅和取消订阅。私有频道和在线状态频道需要频道授权。要了解更多信息，请参阅事件广播指南中关于[授权订阅](/go/docs/0.x/broadcasting#authorizing-subscriptions)的章节。

要在本地测试实时 Prop，请将[事件广播](/go/docs/0.x/broadcasting#configuration)配置为使用 Reverb，并在运行应用和队列工作进程的同时运行 `laravel reverb:start`。要了解有关运行本地服务器的更多信息，请参阅 [WebSockets 指南](/go/docs/0.x/websockets)。

<a id="listen-on-one-channel" name="listen-on-one-channel"></a>
### 监听单个频道

默认情况下，实时 Prop 会监听其事件所广播的每一个频道。如果 `OrderUpdated` 同时在 `orders.42` 和 `orders` 上广播，那么每当任意订单发生变化时，该 Prop 都会刷新。要仅监听单个特定频道，请将该频道和事件传入 `LiveOn`。传入事件的零值即可，因为 `LiveOn` 只会读取事件的名称：

```go
"orders": inertia.Defer(model.Query[models.Order]().Latest("id").Get).
	LiveOn(broadcast.Private("orders"), events.OrderUpdated{}),
```
<a id="throttle-refreshes" name="throttle-refreshes"></a>
### 节流刷新

默认情况下，Inertia 客户端对每个实时 prop 每秒最多刷新一次。如需更改特定 prop 的刷新间隔，可链式调用 `.Throttle(...)` 并传入持续时间。客户端会将该时间间隔内收到的事件合并为单次刷新：

```go
"orders": inertia.Defer(model.Query[models.Order]().Latest("id").Get).
	LiveOn(broadcast.Private("orders"), events.OrderUpdated{}).
	Throttle(5 * time.Second),
```

<a id="broadcast-new-values" name="broadcast-new-values"></a>
### 广播新值

默认情况下，每个正在监听事件的打开标签页都会向服务器发送局部重载请求，如果仪表板同时在数千个浏览器中打开，这可能会引发流量峰值。为避免这种情况，你可以在广播载荷中直接推送更新后的 prop 值——只需为事件添加一个 `BroadcastProps` 方法，返回以 prop 名称为键的新值即可：

```go
type OrderUpdated struct {
	OrderID int64  `json:"order_id"`
	Status  string `json:"status"`
}

func (e OrderUpdated) BroadcastOn() []broadcast.Channel {
	return []broadcast.Channel{broadcast.Private(fmt.Sprintf("orders.%d", e.OrderID))}
}

func (e OrderUpdated) BroadcastProps() any {
	return map[string]any{"order": map[string]any{"id": e.OrderID, "status": e.Status}}
}
```

Inertia 客户端会直接在浏览器中更新这些 props，无需发起额外的 HTTP 请求。对于事件中未携带对应值的监听 prop，仍会像往常一样通过局部重载进行刷新。如需了解有关事件载荷的更多信息，请参阅事件广播指南中关于[自定义广播](/go/docs/0.x/broadcasting#custom-broadcasts)的章节。

由于 Inertia 客户端会在每次请求中发送页面的 socket ID，因此使用来自 [`broadcast.ToOthers`](/go/docs/0.x/broadcasting#dispatch-options) 的上下文（Context）广播该事件，可以跳过刷新触发变更的那个标签页。

> [!WARNING]
> 频道上的每个订阅者都会收到完全相同的广播载荷。请仅广播所有订阅者都有权查看的 prop 值，并让用户专属数据通过正常的局部重载进行刷新。

<a id="error-pages" name="error-pages"></a>
## 错误页面

当发生错误或访问者请求不存在的 URL 时，通常希望错误页面与应用的布局保持一致。在 `inertia.Middleware` 的 `ErrorPage` 字段中指定一个页面组件名称，即可使用该 Inertia 组件渲染错误，正如新建应用在 [`bootstrap/app.go`](#the-inertia-middleware) 中配置 `ErrorPage: "Error"` 所做的那样：

```go
m.Web.Append(inertia.Middleware{
	Share:     share,
	ErrorPage: "Error",
})
```

位于 `resources/js/pages/Error.tsx` 的 `Error` 组件会接收共享 props 以及一个包含错误 `status` 和要显示的 `message` 的 `error` prop，例如 `{"status": 404, "message": "Not Found"}`。该消息通常是状态码对应的原因短语，但 `403` 状态码除外——此时它显示的是错误本身的消息，例如策略拒绝原因。期望返回 JSON 的请求仍会收到 JSON，而[调试模式](/go/docs/0.x/errors#debug-mode)下的服务器错误仍会显示调试页面。

在运行 `inertia.Middleware` 的路由上，该组件会替代你的 HTML [错误视图](/go/docs/0.x/errors#error-pages)。由于未匹配的 URL 不会运行路由中间件，因此新建应用会在 `routes/web.go` 末尾添加一个[回退路由](/go/docs/0.x/routing#fallback-routes)，使 `404` 页面也能通过 Inertia 的 `Error` 组件渲染：

```go
route.Fallback(func(*web.Request) *web.Response {
	return web.Abort(http.StatusNotFound)
})
```

<a id="rendering-an-error-as-a-page" name="rendering-an-error-as-a-page"></a>
### 将错误渲染为页面

如需使用专门的 Inertia 页面来渲染特定错误类型（例如带有更新账单信息链接的银行卡拒付页面），可以为该错误类型实现一个用于渲染页面的 [`Respond` 方法](/go/docs/0.x/errors#errors-that-build-their-own-response)。Laravel 会发送 `Respond` 构建的响应，而不会渲染你的 `Error` 组件：

```go
type CardDeclined struct {
	Code string
}

func (e *CardDeclined) Error() string {
	return "Your card was declined."
}

func (e *CardDeclined) Respond(r *web.Request) *web.Response {
	return inertia.Render("Billing/CardDeclined", inertia.Props{"code": e.Code}).
		WithStatus(http.StatusPaymentRequired)
}
```

<a id="expired-pages" name="expired-pages"></a>
### 过期页面

未通过 [CSRF 保护](/go/docs/0.x/csrf#how-laravel-protects-your-application)的请求会收到 `419 Page Expired` 响应。HTTPS 上的现代浏览器可以通过来源验证，但在纯 HTTP 或较旧的浏览器上，如果用户的会话在表单打开期间过期，就会遇到 `419` 错误。由于 CSRF 保护在 `inertia.Middleware` 之前运行，Laravel 会渲染内置的 `419` 页面，而 Inertia 客户端会将其显示在表单上方的模态框中。

为了提供更流畅的体验，可以将用户重定向回其表单并附带提示消息。编写类似下面 `finishError` 的函数，并在 `bootstrap/app.go` 中将其设置为 `Errors` 选项的 [`Respond` 函数](/go/docs/0.x/errors#adjusting-every-error-response)，例如 `Errors: web.Errors{Respond: finishError}`：

```go
func finishError(r *web.Request, res *web.Response, err error) *web.Response {
	if res.Status == 419 && r.Header.Get("X-Inertia") != "" {
		return web.Back().
			WithStatus(http.StatusSeeOther).
			With("status", "The page expired. Please try again.")
	}

	return res
}
```

请同时保留 `X-Inertia` 请求头检查和 `303` 状态码：

- 检查 `X-Inertia` 可将重定向限制在 Inertia 访问中，从而确保 JSON 客户端仍能收到 `419` JSON 响应，跨站表单提交仍会收到错误页面。
- 返回 `303` 可指示浏览器使用 `GET` 请求跟随重定向。由于 `inertia.Middleware` 尚未运行，Laravel 还没有针对 `PUT`、`PATCH` 或 `DELETE` 请求将 `302` 转换为 `303`，而返回 `302` 会重复原始请求方法。

该重定向使用 `With` 将提示信息存储为 [Session 闪存数据](/go/docs/0.x/session#flash-data)。要显示该提示信息，请在你的 `share` 函数中从会话中读取 `status`。目标页面会以 `props.status`（而非其 `flash` 字段）的形式接收到该提示信息：

```go
func share(r *web.Request) (inertia.Props, error) {
	return inertia.Props{
		// The application's name and user...
		"status": r.Session().Get("status"),
	}, nil
}
```

<a id="history-encryption" name="history-encryption"></a>
## 历史记录加密

Inertia 会将每个页面的 props 缓存在浏览器的历史记录状态中，以便用户点击后退按钮时能够立即恢复之前的页面，无需向服务器发起请求。然而，在用户退出登录后，其他人点击后退按钮仍可能看到该会话中的私密页面。为防止这种情况，请在 `bootstrap/app.go` 中为 `inertia.Middleware` 设置 `EncryptHistory`：

```go
m.Web.Append(inertia.Middleware{
	Share:          share,
	ErrorPage:      "Error",
	EncryptHistory: true,
})
```

然后，在[退出用户登录](/go/docs/0.x/authentication#logging-out)的处理器中调用 `inertia.ClearHistory(r)`。Inertia 会丢弃其加密密钥，使浏览器的后退按钮无法再解密先前访问过的页面。

如果你只想加密特定页面（例如账单页面），可以保持 `EncryptHistory` 关闭，并在这些页面的处理器中调用 `inertia.EncryptHistory(r)`：

```go
inertia.EncryptHistory(r)

return inertia.Render("Billing/Invoices", inertia.Props{"invoices": invoices})
```

如果你在 `inertia.Middleware` 上全局启用了 `EncryptHistory`，也可以通过传入 `false` 为单个页面取消加密：

```go
inertia.EncryptHistory(r, false)

return inertia.Render("Pricing")
```

历史记录加密依赖于浏览器的 Web Crypto API，该 API 仅在 HTTPS 和 `localhost` 下可用。

<a id="asset-versioning" name="asset-versioning"></a>
## 资源版本控制

当你部署新的前端资源时，已经打开应用的用户仍在运行旧版 JavaScript。Inertia 会在用户下次访问时检测到版本不匹配，并执行整页重载以加载最新资源。

默认情况下，Laravel 会通过对 Vite 构建清单进行哈希计算来生成资源版本，因此大多数应用无需修改。如果你想提供自定义的资源版本（例如发布版本的 Git 提交哈希），可以从 `inertia.Middleware` 的 `Version` 函数中返回它：

```go
m.Web.Append(inertia.Middleware{
	Share:     share,
	ErrorPage: "Error",
	Version:   func(r *web.Request) string { return os.Getenv("RELEASE") },
})
```

<a id="server-side-rendering" name="server-side-rendering"></a>
## 服务端渲染

在没有服务端渲染的情况下，访问者初次加载页面时会收到一个空的根容器，直到浏览器下载并执行完 JavaScript 包后才会显示内容。服务端渲染（SSR）会在服务器上渲染初始 HTML，使浏览器和搜索引擎能够立即收到完整的页面标记。

SSR 默认处于禁用状态。可在 `.env` 中启用它：

```ini
INERTIA_SSR=true
```

在本地开发期间，运行 `npm run dev` 时 Vite 会按需渲染你的页面。在生产环境中，使用 `npm run build:ssr` 构建 SSR 包，并使用 `node bootstrap/ssr/app.js` 与你的应用一同运行 SSR 服务器。Laravel 会将每个页面发送到位于 `http://127.0.0.1:13714` 的 SSR 服务器。如果你的 SSR 服务器运行在其他地址，请将 `INERTIA_SSR_URL` 设置为对应地址。

如果 SSR 服务器不可达或页面渲染失败，Laravel 会记录失败日志并回退到常规的客户端渲染。

> [!NOTE]
> 如果你部署到 [Laravel Cloud](https://laravel.com/cloud)，Cloud 可以自动为你构建并运行 Inertia SSR 服务器，无需额外的服务器管理。

<a id="testing-pages" name="testing-pages"></a>
## 测试页面

在你的 [HTTP 测试](/go/docs/0.x/testing)中，在测试响应上调用 `AssertInertia` 来断言渲染的页面组件，并调用 `AssertProp` 来断言其 props：

```go
package feature_test

import (
	"fmt"
	"testing"

	"app/database/factories"
	"app/models"
	"app/tests"
)

func TestTheUserPageShowsTheUser(t *testing.T) {
	client := tests.New(t)

	user := client.Create(factories.User, func(u *models.User) { u.Name = "Taylor" })

	client.Get(fmt.Sprintf("/users/%d", user.ID)).
		AssertOK().
		AssertInertia("Users/Show").
		AssertProp("user.name", "Taylor").
		AssertPropMissing("user.password")
}
```

Prop 路径支持“点”表示法，例如 `user.name` 或 `users.0.name`。`AssertProp` 会将 prop 与期望值编码后的 JSON 进行比较，因此你可以传入结构体、map 或切片。`AssertInertia` 还会验证 `resources/js/pages` 中是否存在匹配的页面文件，因此拼写错误的组件名称会导致测试失败。

| 断言方法 | 断言内容 |
| --- | --- |
| `AssertInertia(component)` | 页面的组件。 |
| `AssertProp(path, want)`, `AssertPropMissing(path)` | prop 的值，或断言页面不包含该 prop。 |
| `AssertDeferred(props...)` | 页面在渲染后加载指定的每个 prop。 |
| `AssertFlash(path, want)` | 页面的[闪存数据](#flash-data)。 |
| `AssertInertiaMatches(check)` | 使用[流式 JSON 断言](/go/docs/0.x/testing#fluent-json-assertions)验证 props，如下方[限定断言作用域](#scoping-assertions)所示。 |
| `AssertTitle(text)`, `AssertMeta(name, content)` | 页面的 [head 元数据](/go/docs/0.x/head#testing-the-head)。 |

有时，测试需要获取某个 prop 的值以用于下一步操作，例如跟踪一个邀请链接。可以使用 `Prop[T]` 直接解码 prop，或使用 `Flash[T]` 解码页面的[闪存数据](#flash-data)，例如页面仅显示一次的新 API 令牌：

```go
link := client.Get("/events/7").AssertOK().Prop[string]("inviteLink")

client.Get(link).AssertOK()
```

<a id="scoping-assertions" name="scoping-assertions"></a>
### 限定断言作用域

如需对嵌套 props 进行断言，可向 `AssertInertiaMatches` 传入一个函数，并使用 `Scope` 限定到某个嵌套对象的作用域内。函数内部的路径相对于所限定的 prop。使用 `First` 限定到列表中的第一项，使用 `Each` 对列表中的每一项进行断言：

```go
client.Get("/posts").AssertInertia("Posts/Index").AssertInertiaMatches(func(props *webtest.JSON) {
	props.Count("posts", 2).
		First("posts", func(post *webtest.JSON) {
			post.Equals("title", "Hello").
				Where("views", func(views int) bool { return views > 10 }).
				Scope("author", func(author *webtest.JSON) { author.Equals("name", "Taylor").Etc() })
		}).
		Each("posts", func(post *webtest.JSON) { post.Has("id").Missing("author.email").Etc() })
})
```

如果限定作用域的对象中有任何 prop 未被断言，作用域函数就会失败，从而捕获意外泄漏到页面上的 prop（例如公开列表中的用户邮箱地址）。当你希望允许保留其余 props 而无需逐一断言时，请在作用域末尾调用 `Etc`。在顶层，你可以对部分 props 不作检查，例如 `errors` 以及每个页面共享的 props。

<a id="testing-partial-reloads" name="testing-partial-reloads"></a>
### 测试局部重载

如需测试页面在[局部重载](#lazy-deferred-and-other-props)期间的行为，可以直接重载已断言的页面。`ReloadOnly` 仅请求指定的 props，对应 `router.reload({ only: [...] })`；`ReloadExcept` 请求除列出项之外的所有 props；`Reload` 则重载整个页面。每次重载都会发送测试客户端的 Cookie 和当前已登录用户：

```go
page := client.Get("/posts/1").AssertPropMissing("reviews")

page.ReloadOnly("reviews").AssertProp("reviews.0.rating", 5)

page.ReloadExcept("reviews").AssertProp("post.id", 1).AssertPropMissing("reviews")
```

如需模拟浏览器在初始渲染后获取[延迟 props](#deferred-props)，请调用 `LoadDeferredProps`，或调用 `LoadDeferredGroups` 仅加载特定的延迟分组：

```go
page := client.Get("/dashboard").AssertDeferred("stats").AssertPropMissing("stats")

page.LoadDeferredProps().AssertProp("stats.visits", 120)

page.LoadDeferredGroups("sidebar").AssertProp("teams.0.name", "Laravel")
```
