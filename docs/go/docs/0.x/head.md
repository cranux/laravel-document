# Head 元数据

- [简介](#introduction)
- [渲染 head](#rendering-the-head)
    - [在视图中](#in-views)
    - [在 Inertia 页面中](#in-inertia-pages)
- [设置默认值](#setting-defaults)
    - [标题](#titles)
    - [错误页面](#error-pages)
- [路由元数据](#metadata-for-routes)
- [页面元数据](#metadata-for-a-page)
    - [各层如何合并](#how-layers-combine)
- [Open Graph 与 Twitter](#open-graph-and-twitter)
- [图标、提示及其他标签](#icons-hints-and-other-tags)
- [结构化数据](#structured-data)
- [测试 head](#testing-the-head)

<a id="introduction" name="introduction"></a>
## 简介

当有人在搜索结果中发现你的某篇博客文章，或在聊天中分享该文章的链接时，他们看到的标题、描述和预览图都来自页面的 `<head>`。由于搜索引擎爬虫和链接预览会在任何 JavaScript 运行之前读取首次返回的 HTML 响应，因此这些标签需要在服务器端渲染。`head` 包同时为[视图](/go/docs/0.x/views)和 [Inertia](/go/docs/0.x/inertia) 页面在服务器端构建页面的 head 元数据。

你可以使用 `head.Head` 来描述元数据。你的应用可以为每个页面设置默认值，路由可以添加固定不变的元数据，而处理器则可以在返回响应前合并依赖请求的元数据。例如，下面的处理器会根据文章模型的字段来设置标题和描述：

```go
package posts

import (
	"go.laravel.com/head"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	head.Merge(r, head.Head{Title: post.Title, Description: post.Summary})

	return web.View("posts.show", post)
}
```

<a id="rendering-the-head" name="rendering-the-head"></a>
## 渲染 head

新应用已经在 Inertia 的根视图中渲染了 head 元数据。如果你为自己的视图创建了布局，也请在布局中渲染 head。

<a id="in-views" name="in-views"></a>
### 在视图中

在布局的 `<head>` 元素中调用 `head`，紧跟在每个页面都相同的标签（例如 `charset` 和 `viewport`）之后：

```html
<!-- resources/views/layout.html -->

<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {{head}}
    {{vite "resources/css/app.css"}}
</head>
```

由于 head 会随视图一同渲染，请在处理器返回之前调用 `head.Merge`。在 `{{head}}` 之后使用 [`vite`](/go/docs/0.x/templates#assets-with-vite) 加载你的样式表和脚本。

视图也可以通过向 `head` 传参来设置自己的标题，例如 `{{head "Users"}}`。Laravel 会通过[标题模板](#titles)渲染该标题，并用它替换处理器合并的任何标题。要了解页面如何在布局内部设置标题，请参阅模板指南中的[布局](/go/docs/0.x/templates#layouts)一节。

<a id="in-inertia-pages" name="in-inertia-pages"></a>
### 在 Inertia 页面中

Inertia 的[根视图](/go/docs/0.x/inertia#the-root-view)使用 `{{.Head}}` 而不是 `head` 来渲染 head。Laravel 还会将页面的标签包含在 `head` prop 中，从而让 Inertia 客户端在用户切换页面时更新文档的 head。新应用通过在 `resources/js/app.tsx` 中配置 `serverHead` 选项来启用此功能：

```ts
createInertiaApp({
    serverHead: true,
    // ...
});
```

请省略 Inertia 客户端的 `title` 回调，因为 Laravel 已经在服务器端应用了你的[标题模板](#titles)。使用 `head.Merge` 设置标题、描述和社交标签，并将 Inertia 的 `<Head>` 组件保留用于服务器端未渲染的标签。如果两者都设置了 `<title>`，页面水合完成后客户端会替换服务器端的标题，而爬虫仍会读取服务器端的标题。

[局部重载](/go/docs/0.x/inertia#lazy-deferred-and-other-props)（例如 `router.reload({ only: ['reviews'] })`）会省略 `head` prop，因此页面在刷新其他 props 时会保留现有的 head 标签。

<a id="setting-defaults" name="setting-defaults"></a>
## 设置默认值

开箱即用时，Laravel 会在每个页面标题中加上你的应用名称，例如 `About · Laravel`。大多数应用还希望在每个页面上包含默认描述、规范链接（canonical link）和社交标签。要设置这些默认值，请为 `bootstrap/app.go` 中的 `Head` 选项传入一个 `head.Config`：

```go
package bootstrap

import (
	laravel "go.laravel.com"
	"go.laravel.com/head"
)

func Options() laravel.Options {
	return laravel.Options{
		// ...
		Head: head.Config{
			Defaults: head.Head{
				Description: "Build something great.",
				Canonical:   head.CurrentURL(),
				Type:        "website",
				SiteName:    "Laravel",
				TwitterCard: "summary_large_image",
			},
		},
	}
}
```

`head.CurrentURL()` 会为当前 URL 渲染一个不带查询字符串的 `<link rel="canonical">` 标签，因此 `/posts?utm_source=news` 和 `/posts` 会共享同一个规范 URL。若要保留特定的查询参数（例如列表的页码），请将其作为参数传入，如 `head.CurrentURL("page")`。若要完全指向另一个 URL，请使用 `head.CanonicalURL("/posts/1")`。

<a id="titles" name="titles"></a>
### 标题

页面标题通过标题模板渲染，其中的 `%s` 会被替换为页面的标题。默认情况下，模板为 `%s · ` 后接你的应用名称，因此标题为 `About` 的页面会渲染为 `About · Laravel`。没有设置标题的页面仅渲染应用名称，而在默认值中设置的 `Title` 会按原样渲染，不会套用模板。

要为所有页面或某个[路由组](#metadata-for-routes)（例如管理后台区域）自定义模板，请设置 `TitleTemplate`。若要按原样渲染单个页面的标题，请将 `"%s"` 模板与标题一起合并：

```go
Defaults: head.Head{
	TitleTemplate: "%s | Laravel News",
},
```

```go
head.Merge(r, head.Head{Title: "Laravel News: Every update in one place", TitleTemplate: "%s"})
```

<a id="error-pages" name="error-pages"></a>
### 错误页面

默认情况下，每个错误页面都会使用其状态码的原因短语作为标题，例如 `Not Found · Laravel`。由于搜索引擎不应该索引错误页面，且 `404` 页面配合更清晰的描述会更好，可以为 `head.Config` 提供一个 `Errors` 函数。Laravel 会传入响应的状态码来调用它，并由其返回错误页面的元数据：

```go
Head: head.Config{
	Errors: func(status int) head.Head {
		if status == http.StatusNotFound {
			return head.Head{
				Robots:      "noindex, follow",
				Description: "The page you are looking for could not be found.",
			}
		}

		return head.Head{Robots: "noindex, follow"}
	},
},
```

错误元数据会覆盖任何路由或处理器元数据，并应用于[错误视图](/go/docs/0.x/errors#error-pages)和 [Inertia 错误页面](/go/docs/0.x/inertia#error-pages)。如果你的 [`Render` 函数](/go/docs/0.x/errors#rendering-errors)自行构建错误页面，请在返回响应前调用 `head.ErrorPage(r, status)`，以便该页面获取相同的元数据。除非你在错误元数据中专门设置了规范链接，否则错误页面不会输出规范链接。

<a id="metadata-for-routes" name="metadata-for-routes"></a>
## 路由元数据

当页面的元数据固定不变时（例如联系页面的标题或整个管理后台区域的 robots 规则），可以在 `routes/web.go` 中使用 `WithHead` 将 `head.Head` 直接附加到路由或路由组上：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/head"
	"go.laravel.com/routing"

	"app/handlers/dashboard"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.View("/contact", "contact", nil).
		WithHead(head.Head{Title: "Contact Us", Description: "Get in touch."})

	admin := route.Prefix("/admin").WithHead(head.Head{Robots: "noindex, nofollow"})

	admin.Get("/dashboard", dashboard.Show).WithHead(head.Head{Title: "Dashboard"})
}
```

当嵌套路由组或路由设置了相同的标签时，Laravel 会采用最具体的值：路由的元数据会覆盖其所属路由组的元数据，而内层路由组的元数据会覆盖外层路由组的元数据。

<a id="metadata-for-a-page" name="metadata-for-a-page"></a>
## 页面元数据

大多数元数据取决于当前请求，例如特定文章的标题和图片。请在渲染响应之前，在处理器或中间件中调用 `head.Merge` 并传入 `r`。处理器调用的函数也可以通过传递从处理器接收到的 `ctx` 来合并元数据。在单次请求中可以多次调用 `head.Merge`，后面的调用会覆盖前面的设置。

例如，下面的处理器根据文章的 `image_url` 和 `image_alt` 列设置 Open Graph 图片，并将未发布的草稿对搜索引擎隐藏：

```go
package posts

import (
	"go.laravel.com/head"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	head.Merge(r, head.Head{
		Title: post.Title,
		Type:  "article",
		Images: []head.Image{
			{URL: post.ImageURL, Alt: post.ImageAlt, Width: 1200, Height: 630},
		},
	})

	if post.PublishedAt == nil {
		head.Merge(r, head.Head{Robots: "noindex, nofollow"})
	}

	return web.View("posts.show", post)
}
```

如果多个处理器都要描述同一个模型，可以在模型字段旁边为模型定义一个返回 `head.Head` 的方法，并在处理器中将该方法的返回值传给 `head.Merge`：

```go
func (p Post) Head() head.Head {
	return head.Head{Title: p.Title, Description: p.Summary}
}
```

```go
head.Merge(r, post.Head())
```

<a id="how-layers-combine" name="how-layers-combine"></a>
### 各层如何合并

Laravel 按优先级从低到高合并以下六个层级的元数据：

1. 你的应用名称，用作兜底标题。
2. 在 `bootstrap/app.go` 中配置的 `head.Config` 默认值。
3. 附加到路由组的元数据，其次是直接附加到路由的元数据。
4. 请求期间按调用顺序执行的每次 `head.Merge` 调用。
5. 视图传递给 `head` 的标题，例如 `{{head "Users"}}`。
6. 在错误页面上，状态码的原因短语作为标题，其次是 `Errors` 函数返回的元数据。

对于 `Title` 或 `Description` 等每个字段，由设置该字段的最高层级优先生效，而较低层级中的其他字段仍会保留。因此，当处理器只设置标题时，路由的描述依然有效。`Meta`、`Links`、`ThemeColors`、`Icons`、`Preconnect`、`Preloads` 和 `Feeds` 会跨层级合并，而较高层级会替换匹配的条目，例如相同的 `Meta` 名称、相同的 `ThemeColor` 媒体查询，或者具有相同 `Rel` 和 `Hreflang` 的链接。页面的 `Images` 会替换较低层级的图片，从而避免文章配图与站点的默认社交图片同时被渲染。

<a id="open-graph-and-twitter" name="open-graph-and-twitter"></a>
## Open Graph 与 Twitter

当有人在社交媒体或聊天应用中分享链接时，链接预览会读取页面的 Open Graph 和 Twitter Card 标签。使用[前面设置的默认值](#setting-defaults)，在 `/posts/1` 处理器中调用 `head.Merge`：

```go
head.Merge(r, head.Head{
	Title:       "Introducing head metadata",
	Description: "Titles and social tags for every page.",
	Images:      []head.Image{{URL: "/images/social.jpg", Alt: "Introducing head metadata"}},
})
```

会在文档的 `<head>` 中生成以下标签：

```html
<title>Introducing head metadata · Laravel</title>
<meta name="description" content="Titles and social tags for every page.">
<link rel="canonical" href="https://example.com/posts/1">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Laravel">
<meta property="og:title" content="Introducing head metadata · Laravel">
<meta property="og:description" content="Titles and social tags for every page.">
<meta property="og:image" content="https://example.com/images/social.jpg">
<meta property="og:image:alt" content="Introducing head metadata">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Introducing head metadata · Laravel">
<meta name="twitter:description" content="Titles and social tags for every page.">
<meta name="twitter:image" content="https://example.com/images/social.jpg">
<meta name="twitter:image:alt" content="Introducing head metadata">
```

一旦页面设置了任意 Open Graph 字段（例如 `Type`），`og:title` 和 `og:description` 就会回退到页面的标题和描述。同样，一旦页面设置了 `TwitterCard`，Twitter 标签就会回退到 Open Graph 的值。若要为社交平台提供不同的文本，请在 `Meta` 中设置对应标签。`Meta` 条目始终优先于这些回退值，且 Twitter 标签会跟随你设置的 `og:title` 或 `og:description`：

```go
head.Merge(r, head.Head{Meta: map[string]string{"og:title": "Read this first"}})
```

像 `/images/social.jpg` 这样的相对图片路径会被扩展为绝对 URL，因为社交平台爬虫需要完整的 URL。

<a id="icons-hints-and-other-tags" name="icons-hints-and-other-tags"></a>
## 图标、提示及其他标签

浏览器还会从 `<head>` 中读取站点图标（favicon）、主题色、资源预加载以及 RSS 或 Atom 订阅源。大多数应用会在 `bootstrap/app.go` 的 `Head.Defaults` 中统一设置一次这些内容：

```go
Head: head.Config{
	Defaults: head.Head{
		ThemeColors: []head.ThemeColor{
			{Color: "#ffffff"},
			{Color: "#111827", Media: head.Dark},
		},
		Icons: []head.Icon{
			{Href: "/favicon.svg", Type: "image/svg+xml"},
			head.AppleTouchIcon("/apple-touch-icon.png", "180x180"),
		},
		Manifest:   "/site.webmanifest",
		Preconnect: []string{"https://fonts.bunny.net"},
		Preloads: []head.Preload{
			{Href: "/fonts/inter.woff2", As: "font", Type: "font/woff2"},
		},
		Feeds: []head.Feed{
			head.Atom("/feed.atom", "Laravel Atom"),
		},
	},
},
```

对于 `As: "font"` 的 `Preloads`，除非显式设置了 `CrossOrigin`，否则 Laravel 会自动添加 `crossorigin` 属性，因为浏览器始终以 CORS 模式获取预加载的字体。对于 RSS 订阅源，请使用 `head.RSS` 代替 `head.Atom`。

对于没有专用字段的任意 `<meta>` 标签（例如文章作者），请按名称将该标签添加到 `Meta` 中。Open Graph 名称（如 `og:locale` 和 `article:author`）会使用 `property` 属性渲染，其他名称则使用 `name` 属性渲染：

```go
head.Merge(r, head.Head{Meta: map[string]string{
	"article:author": post.Author,
	"twitter:site":   "@laravelphp",
}})
```

对于任何其他 `<link>` 标签（例如指向其他语言版本的页面链接或 OpenSearch 描述），请将条目添加到 `Links` 中：

```go
head.Merge(r, head.Head{Links: []head.Link{
	{Rel: "alternate", Href: "/fr/posts", Hreflang: "fr"},
	{Rel: "search", Href: "/opensearch.xml", Type: "application/opensearchdescription+xml", Title: "Search"},
}})
```

在分页页面上，将你的分页器传递给 `head.Paginated`。它会在规范 URL 中保留分页器的页码参数（例如 `page` 或 `cursor`），并在存在上一页或下一页时添加 `<link rel="prev">` 和 `<link rel="next">` 标签：

```go
package posts

import (
	"go.laravel.com/head"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Index(r *web.Request) *web.Response {
	posts, err := model.Query[models.Post]().Latest("published_at").Paginate(r, r.Page(15))
	if err != nil {
		return web.Fail(err)
	}

	head.Merge(r, head.Paginated(posts))

	return web.View("posts.index", posts)
}
```
<a id="structured-data" name="structured-data"></a>
## 结构化数据

搜索引擎会读取 JSON-LD 结构化数据以展示富媒体搜索结果，例如在搜索结果列表旁显示商品的价格和库存状态。将数据添加到页面的 `Schemas` 中，每个 schema 都会渲染为一个 `<script type="application/ld+json">` 标签。`head/jsonld` 包包含了 `Article`、`BlogPosting`、`Product`、`Offer`、`Brand`、`Breadcrumbs`、`FAQ`、`Organization`、`Person`、`WebPage` 和 `WebSite` 类型：

```go
package products

import (
	"go.laravel.com/head"
	"go.laravel.com/head/jsonld"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	product, err := model.FromRoute[models.Product](r, "product")
	if err != nil {
		return web.Fail(err)
	}

	head.Merge(r, head.Head{
		Title: product.Name,
		Schemas: []head.Schema{
			jsonld.Product{
				Name: product.Name,
				Offers: &jsonld.Offer{
					Price:        product.Price,
					Currency:     "USD",
					Availability: jsonld.InStock,
				},
			},
			jsonld.Breadcrumbs{
				{Name: "Home", URL: "https://example.com"},
				{Name: "Shop", URL: "https://example.com/shop"},
			},
		},
	})

	return web.View("products.show", product)
}
```

与其他字段不同，某一层的 schema 会累加到更低层级的 schema 中，因此你可以在[默认配置](#setting-defaults)中使用 `jsonld.WebSite` 一次性描述你的站点，同时由各个页面添加各自专属的 schema。

对于其他任意 schema.org 类型，可以使用 `jsonld.Thing` 并在 `@type` 键下指定类型，例如 `jsonld.Thing{"@type": "Recipe", "name": "Pancakes"}`。如果你需要在整个应用中复用自定义的 schema 类型，可以为自己的结构体定义一个 `SchemaType` 方法：

```go
type JobPosting struct {
	Title    string `json:"title"`
	Location string `json:"jobLocation,omitzero"`
}

func (JobPosting) SchemaType() string { return "JobPosting" }
```

请像 `Location` 那样使用 `omitzero` 省略空字段，而不要发送空字符串或 `nil`。包含空值的 schema 会导致页面返回 `500` 错误，并且在[调试模式](/go/docs/0.x/errors#debug-mode)下，错误页面会指出该空值的路径。

<a id="testing-the-head" name="testing-the-head"></a>
## 测试 head

在你的 [HTTP 测试](/go/docs/0.x/testing)中，head 断言会检查 HTML 响应的 `<head>` 或 Inertia 页面的 `head` prop，因此同一套断言同时适用于视图和 Inertia 页面：

```go
package feature_test

import (
	"testing"

	"app/tests"
)

func TestPostPagesHaveSocialTags(t *testing.T) {
	client := tests.New(t)

	client.Get("/posts/1").AssertOK().
		AssertTitle("Hello World · Laravel").
		AssertMeta("og:title", "Hello World · Laravel").
		AssertLink("canonical", "http://example.com/posts/1").
		AssertMetaMissing("robots")
}
```

| 断言 | 检查内容 |
| --- | --- |
| `AssertTitle(text)` | head 中包含单个具有指定文本的 `<title>` 标签。 |
| `AssertMeta(name, content)` | 具有指定 `name` 或 `property` 的 `<meta>` 标签包含预期的内容。 |
| `AssertMetaMissing(name)` | head 中不存在具有指定 `name` 或 `property`（例如 `robots`）的 `<meta>` 标签。 |
| `AssertLink(rel, href)` | `<link>` 标签具有指定的 `rel` 和 URL。 |
| `AssertLinkMissing(rel)` | head 中不存在具有指定 `rel`（例如错误页面上的 `canonical`）的 `<link>` 标签。 |
| `AssertSchema(type)` | JSON-LD schema 具有指定的 `@type`（例如 `Product`）。 |

要验证[局部重载](/go/docs/0.x/inertia#testing-partial-reloads)是否省略了 `head` prop，可以重新加载页面并断言 `AssertPropMissing("head")`：

```go
func TestReviewsReloadWithoutTheHead(t *testing.T) {
	client := tests.New(t)

	client.Get("/products/1").ReloadOnly("reviews").AssertPropMissing("head")
}
```
