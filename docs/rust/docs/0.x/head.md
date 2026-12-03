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
    - [各层级如何组合](#how-layers-combine)
- [Open Graph 与 Twitter](#open-graph-and-twitter)
- [图标、提示及其他标签](#icons-hints-and-other-tags)
- [结构化数据](#structured-data)
- [测试 head](#testing-the-head)

<a id="introduction" name="introduction"></a>
## 简介

当用户在搜索结果中发现你的某个产品，或在聊天中分享链接时，标题、描述和预览图片都来自文档的 `<head>`。由于搜索引擎爬虫和链接预览功能会在任何 JavaScript 执行之前读取初始 HTML 响应，因此这些标签需要在服务端渲染。`laravel::head` 可同时为[视图](/rust/docs/0.x/views)和 [Inertia](/rust/docs/0.x/inertia) 页面在服务端构建文档头部（head）元数据。

你可以使用 `Head` 值来描述元数据。应用程序负责设置全局默认值，路由可以添加静态元数据，而处理器则会在返回响应前合并特定于请求的元数据。例如，以下处理器会从产品模型的字段中设置产品的标题和描述：

```rust
use laravel::head::{self, Head};
use laravel::prelude::*;
use laravel::view::View;

use crate::models::Product;

pub async fn show(product: Product) -> laravel::Result<View> {
    head::merge(Head::new().title(&product.name).description(&product.summary));

    Ok(view("products.show", data! { product }))
}
```

<a id="rendering-the-head" name="rendering-the-head"></a>
## 渲染 head

新建的应用程序已经在 Inertia 的根视图中渲染了 head 元数据。如果你为服务端渲染的视图创建了布局，也请在其中包含该 head 辅助函数。

<a id="in-views" name="in-views"></a>
### 在视图中

在布局的 `<head>` 中紧跟在 `charset` 和 `viewport` 等静态标签之后调用 `head()`：

```html
<!-- resources/views/layouts/app.html -->

<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {{ head() }}
</head>
```

由于 head 会随视图一同渲染，请在处理器返回之前调用 `head::merge`。在 `{{ head() }}` 之后使用 [`vite(..)`](/rust/docs/0.x/templates#assets-with-vite) 加载样式表和脚本。

<a id="in-inertia-pages" name="in-inertia-pages"></a>
### 在 Inertia 页面中

Inertia 的[根视图](/rust/docs/0.x/inertia#the-root-view)使用 `{{ inertia_head }}` 而非 `head()` 来渲染 head。Laravel 还会将页面的标签包含在 `head` prop 中，以便 Inertia 客户端在用户切换页面时更新文档 head。新建的应用程序会在 `resources/js/app.tsx` 中通过 `serverHead` 选项启用此功能：

```ts
createInertiaApp({
    serverHead: true,
    // ...
});
```

请省略 Inertia 客户端的 `title` 回调，因为 Laravel 已经在服务端应用了你的[标题模板](#titles)。请使用 `head::merge` 设置标题、描述和社交标签，并将 Inertia 的 `<Head>` 组件保留用于服务端未渲染的标签（如果两者都设置了 `<title>`，客户端会在水合后覆盖标题，而爬虫看到的仍然是服务端提供的标题）。

[局部重载](/rust/docs/0.x/inertia#lazy-deferred-and-other-props)（例如 `router.reload({ only: ['reviews'] })`）会省略 `head` prop，从而使页面在刷新其他 props 的同时保留现有的 head 标签。

<a id="setting-defaults" name="setting-defaults"></a>
## 设置默认值

开箱即用时，Laravel 会将你的应用程序名称附加到每个页面标题之后，例如 `About · Laravel`。大多数应用程序还希望为每个页面设置默认描述、规范 URL（canonical URL）和社交标签。你可以在 `src/app.rs` 的 `with_head` 中配置默认值：

```rust
use laravel::head::{Head, OgType, TwitterCard};
use laravel::prelude::*;

Application::configure()
    .with_head(|head, config| {
        head.defaults(
            Head::new()
                .description("Build something great.")
                .canonical()
                .og_type(OgType::Website)
                .og_site_name(&config.app.name)
                .twitter_card(TwitterCard::SummaryLargeImage),
        );
    })
```

`canonical()` 会为当前不带查询字符串的 URL 输出 `<link rel="canonical">` 标签，因此 `/products?utm_source=news` 和 `/products` 会共享同一个规范 URL。如需保留分页等特定查询参数，请使用 `canonical_with_query(["page"])`。如需完全指向另一个不同的 URL，请使用 `canonical_url("/products/1")`。

<a id="titles" name="titles"></a>
### 标题

页面标题会通过标题模板进行格式化，其中的 `%s` 会被替换为页面的标题。默认模板为 `%s · {app name}`，因此 `title("About")` 会渲染为 `About · Laravel`。未设置标题的页面将仅渲染应用程序名称，而在全局默认值中设置的 `title(...)` 会直接按原样渲染，不会套用模板。

如需在全局或特定路由分组（例如管理后台区域）中自定义模板，请调用 `title_template`。如需在单个页面上跳过模板，请使用 `exact_title`：

```rust
Head::new().title_template("%s | Laravel News")

Head::new().exact_title("Laravel | The Rust Web Framework")
```

<a id="error-pages" name="error-pages"></a>
### 错误页面

默认情况下，每个错误页面都会使用其 HTTP 状态原因短语作为标题，例如 `Not Found · Laravel`。由于搜索引擎不应索引错误页面（并且 `404` 页面使用更清晰的描述会更好），你可以在 `with_head` 中使用 `errors` 为所有错误页面配置元数据，并使用 `error` 为特定状态码配置元数据：

```rust
use laravel::head::{Head, Robots};
use laravel::prelude::*;

Application::configure()
    .with_head(|head, _| {
        head.errors(Head::new().robots([Robots::NoIndex, Robots::Follow]));

        head.error(
            404,
            Head::new().description("The page you are looking for could not be found."),
        );
    })
```

错误元数据会覆盖任何路由或处理器元数据，并适用于[错误视图](/rust/docs/0.x/errors#error-pages)、[Inertia 错误页面](/rust/docs/0.x/inertia#error-pages)以及自定义[渲染器](/rust/docs/0.x/errors#rendering-errors)。除非你的错误元数据显式设置了规范链接，否则错误页面会省略规范链接。

<a id="metadata-for-routes" name="metadata-for-routes"></a>
## 路由元数据

当页面的元数据是静态的（例如联系页面的标题或整个管理后台区域的 `robots` 规则）时，可以使用 `with_head` 直接将 `Head` 附加到路由、路由分组或资源路由上：

```rust
use laravel::head::{Head, Robots};
use laravel::prelude::*;

pub fn routes(route: &mut Router) {
    route
        .view("/contact", "contact")
        .with_head(Head::new().title("Contact Us").description("Get in touch."));

    route
        .with_head(Head::new().robots(Robots::None))
        .prefix("/admin")
        .group(|route| {
            route
                .get("/dashboard", admin::dashboard)
                .with_head(Head::new().title("Dashboard"));
        });
}
```

当嵌套分组或路由设置了相同的标签时，Laravel 会使用最具体的值：路由的元数据会覆盖其所在分组的元数据，内层分组的元数据会覆盖外层分组的元数据。

<a id="metadata-for-a-page" name="metadata-for-a-page"></a>
## 页面元数据

大多数元数据都依赖于当前请求，例如特定产品的名称和图片。请在响应渲染前，在处理器或中间件中调用 `head::merge`。你可以在单个请求期间多次调用 `head::merge`，后调用的内容会覆盖先调用的内容。

例如，以下处理器会从产品的 `image_url` 和 `image_alt` 列设置 Open Graph 图片，并对搜索引擎隐藏未发布的草稿：

```rust
use laravel::head::{self, Head, OgImage, OgType};
use laravel::prelude::*;
use laravel::view::View;

use crate::models::Product;

pub async fn show(product: Product) -> laravel::Result<View> {
    head::merge(
        Head::new()
            .title(&product.name)
            .og_type(OgType::Website)
            .og_image(
                OgImage::new(&product.image_url)
                    .alt(&product.image_alt)
                    .size(1200, 630),
            ),
    );

    if product.published_at.is_none() {
        head::merge(Head::new().hidden_from_robots());
    }

    Ok(view("products.show", data! { product }))
}
```

由于 `head::merge` 接受任何实现了 `Into<Head>` 的类型，你可以在模型旁实现 `From<&Product> for Head`，并在处理器中直接传入该模型的引用：

```rust
use laravel::head::Head;

impl From<&Product> for Head {
    fn from(product: &Product) -> Self {
        Head::new().title(&product.name).description(&product.summary)
    }
}
```

```rust
pub async fn show(product: Product) -> laravel::Result<View> {
    head::merge(&product);

    Ok(view("products.show", data! { product }))
}
```

<a id="how-layers-combine" name="how-layers-combine"></a>
### 各层级如何组合

Laravel 会按优先级从低到高合并来自五个层级的元数据：

1. 你的应用程序名称，用作后备标题。
2. 在 `src/app.rs` 中通过 `head.defaults(...)` 注册的全局默认值。
3. 附加到路由分组的元数据，随后是直接附加到路由的元数据。
4. 请求期间执行的每一次 `head::merge(...)` 调用，按调用顺序生效。
5. 在错误响应中，先将 HTTP 状态原因短语作为标题，随后应用 `head.errors(...)` 和 `head.error(status, ...)`。

对于 `title` 或 `description` 等单值标签，最高优先级层级会生效，同时较低层级仍会保留其其他标签（因此当处理器仅设置标题时，路由的描述会保持不变）。可重复的标签（如备选语言）会进行合并，除非更高层级再次定义了相同的条目。页面的 Open Graph 图片、视频或音频文件会替换全局默认值中的对应配置，以避免产品照片与站点默认的社交图片同时被渲染。

<a id="open-graph-and-twitter" name="open-graph-and-twitter"></a>
## Open Graph 与 Twitter

当有人在社交媒体或聊天应用中分享链接时，链接预览会读取页面的 Open Graph 和 Twitter Card 标签。结合[前面配置的全局默认值](#setting-defaults)，在 `/products/1` 处理器中调用 `head::merge`：

```rust
use laravel::head::{self, Head, OgImage};

head::merge(
    Head::new()
        .title("Trail Running Shoes")
        .description("Lightweight waterproof shoes built for mountain trails.")
        .og_image(OgImage::new("/images/shoes.jpg").alt("Trail Running Shoes")),
);
```

会在文档的 `<head>` 中生成以下标签：

```html
<title>Trail Running Shoes · Laravel</title>
<meta name="description" content="Lightweight waterproof shoes built for mountain trails.">
<link rel="canonical" href="https://example.com/products/1">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Laravel">
<meta property="og:title" content="Trail Running Shoes · Laravel">
<meta property="og:description" content="Lightweight waterproof shoes built for mountain trails.">
<meta property="og:image" content="https://example.com/images/shoes.jpg">
<meta property="og:image:alt" content="Trail Running Shoes">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Trail Running Shoes · Laravel">
<meta name="twitter:description" content="Lightweight waterproof shoes built for mountain trails.">
<meta name="twitter:image" content="https://example.com/images/shoes.jpg">
<meta name="twitter:image:alt" content="Trail Running Shoes">
```

只要页面包含任意 Open Graph 标签，`og:title` 和 `og:description` 就会自动回退使用页面的标题和描述。同样地，只要页面包含 Twitter 标签（例如默认的 card），Twitter 标签就会回退使用 Open Graph 的值。你通过 `og_title`、`og_description`、`twitter_title`、`twitter_description` 或 `twitter_image` 显式设置的任何值，优先级始终高于这些回退值。

像 `/images/shoes.jpg` 这样的相对图片路径会自动扩展为绝对 URL，因为社交平台爬虫需要完整的 URL。

<a id="icons-hints-and-other-tags" name="icons-hints-and-other-tags"></a>
## 图标、提示及其他标签

浏览器还会读取 `<head>` 中的 favicon、主题颜色、资源预加载以及 RSS 或 Atom 订阅源。大多数应用程序会在 `with_head` 内的 `head.defaults(...)` 中一次性配置这些内容：

```rust
use laravel::head::{Feed, Head, Icon, ImageType, Link, Media, Preload};

head.defaults(
    Head::new()
        .theme_color("#ffffff")
        .theme_color_for(Media::Dark, "#111827")
        .icon(Icon::new("/favicon.svg").mime(ImageType::Svg))
        .apple_touch_icon(Icon::new("/apple-touch-icon.png").sizes("180x180"))
        .manifest("/site.webmanifest")
        .preconnect("https://fonts.bunny.net")
        .preload("/fonts/inter.woff2", Preload::Font)
        .alternate("fr", "https://example.com/fr/about")
        .feed(Feed::atom("/feed.atom").title("Laravel Atom"))
        .meta("format-detection", "telephone=no")
        .link(
            Link::new("search", "/opensearch.xml")
                .attr("type", "application/opensearchdescription+xml"),
        ),
);
```

对于没有专用辅助方法的任何标签，请如最后两行所示使用 `meta` 或 `link`。

在分页页面上，请将分页器传递给 `paginated`。它会在规范 URL 中保留分页器的分页参数（例如 `page` 或 `cursor`），并在存在相邻页面时输出 `<link rel="prev">` 和 `<link rel="next">` 标签：

```rust
use laravel::head::{self, Head};
use laravel::prelude::*;
use laravel::view::View;

use crate::models::Product;

pub async fn index() -> laravel::Result<View> {
    let products = Product::query().order_by(Product::id).paginate(15).await?;

    head::merge(Head::new().paginated(&products));

    Ok(view("products.index", data! { products }))
}
```

如果你是手动构建分页链接而不是使用分页器，请直接设置 `canonical_with_query(["page"])`、`prev_page` 和 `next_page`。

<a id="structured-data" name="structured-data"></a>
## 结构化数据

搜索引擎会读取 JSON-LD 结构化数据来展示富媒体搜索结果，例如在产品搜索条目旁显示价格和库存状态。在 `Head` 上调用 `schema` 即可输出 JSON-LD 脚本。`laravel::head::schema` 模块包含用于 `Article`、`BlogPosting`、`Product`、`Offer`、`Brand`、`Breadcrumbs`、`Faq`、`Organization`、`Person`、`WebPage` 和 `WebSite` 的构建器：

```rust
use laravel::head::schema::{Availability, Breadcrumbs, Offer, Product};
use laravel::head::{self, Head};

head::merge(
    Head::new()
        .schema(
            Product::new().name("Running shoes").offers(
                Offer::new()
                    .price(49.99)
                    .currency("USD")
                    .availability(Availability::InStock),
            ),
        )
        .schema(
            Breadcrumbs::new()
                .item("Home", "https://example.com")
                .item("Shop", "https://example.com/shop"),
        ),
);
```

对于任何其他 schema.org 类型，请使用 `Thing` 动态构建，例如 `Thing::new("Recipe").set("name", "Pancakes")`。如果你需要在应用程序中复用自定义 schema 类型，请为实现了 `Serialize` 的结构体实现 `Schema`：

```rust
use laravel::head::schema::Schema;

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct JobPosting {
    title: String,
}

impl Schema for JobPosting {
    fn schema_type(&self) -> &str {
        "JobPosting"
    }
}
```

请省略空字段，而不要传入空字符串或 `None`。在[调试模式](/rust/docs/0.x/configuration#debug-mode)下，包含空值的 schema 会渲染失败并报告出错的字段路径；在生产环境中，Laravel 会记录一条警告并省略该 schema。

<a id="testing-the-head" name="testing-the-head"></a>
## 测试 head

在你的 [HTTP 测试](/rust/docs/0.x/testing#making-requests)中，对响应调用 `assert_head()` 即可使用相同的断言来检查 HTML 视图的 `<head>` 或 Inertia 页面的 `head` prop：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn product_pages_have_social_tags(app: Application) {
    app.get("/products/1")
        .await
        .assert_head()
        .title("Trail Running Shoes · Laravel")
        .meta("og:title", "Trail Running Shoes · Laravel")
        .link("canonical", "http://localhost/products/1")
        .schema("Product")
        .missing("robots");
}
```

| 断言 | 检查内容 |
| --- | --- |
| `title(text)` | head 中是否包含且仅包含一个带有指定文本的 `<title>`。 |
| `meta(name, content)` | 具有指定 `name` 或 `property` 的 `<meta>` 标签是否包含预期的内容。 |
| `link(rel, href)` | `<link>` 标签是否具有指定的 `rel` 和 URL。 |
| `schema(type)` | JSON-LD schema 是否具有指定的 `@type`，例如 `Product`。 |
| `has(key)`, `missing(key)` | 匹配该键的标签是否存在或缺失（例如 `robots`、`og:title` 或 `canonical`）。 |

如需验证[局部重载](/rust/docs/0.x/inertia#testing-partial-reloads)确实省略了 `head` prop，请重新加载页面并断言 `missing("head")`：

```rust
#[laravel::test]
async fn reviews_reload_without_the_head(app: Application) {
    app.get("/products/1")
        .await
        .assert_inertia()
        .reload_only(&["reviews"])
        .await
        .missing("head");
}
```
