# 数据库：分页

- [简介](#introduction)
- [基本用法](#basic-usage)
    - [对查询结果分页](#paginating-query-results)
    - [对模型分页](#paginating-models)
    - [游标分页](#cursor-pagination)
    - [分页器方法](#paginator-methods)
    - [自定义分页 URL](#customizing-pagination-urls)
    - [每页多个分页器](#multiple-paginators-per-page)
    - [获取指定页码](#fetching-a-specific-page)
    - [手动创建分页器](#manually-creating-a-paginator)
- [显示分页结果](#displaying-pagination-results)
    - [将结果转换为 JSON](#converting-results-to-json)
    - [在视图中渲染链接](#rendering-links-in-views)
    - [使用 Inertia 渲染链接](#rendering-links-with-inertia)
    - [无限滚动](#infinite-scroll)

<a id="introduction" name="introduction"></a>
## 简介

随着应用程序的增长，在单个响应中返回整张数据库表很快就会变得不切实际。Laravel 的分页器可与[查询构造器](/go/docs/0.x/queries)和[模型](/go/docs/0.x/models)无缝配合使用，无需额外配置。在处理器中，`r.Page` 会从请求的 `page` 查询参数读取当前页码，而查询的 `Paginate` 方法则仅获取该页对应的行，并构建指向前后页面的链接。你可以将分页器作为 JSON 从 API 处理器返回、传递给 [Inertia](/go/docs/0.x/inertia) 页面，或在[视图](/go/docs/0.x/views)中渲染其链接。

<a id="basic-usage" name="basic-usage"></a>
## 基本用法

<a id="paginating-query-results" name="paginating-query-results"></a>
### 对查询结果分页

要对查询进行分页，请传入请求和所需的页码调用 `Paginate`，并在方括号中指定每一行的类型。`r.Page(15)` 会从请求的 `page` 查询参数读取页码，并在每页放置 15 行数据。请务必对查询进行排序，以确保每次请求中每一行都落在相同的页面上。例如，下面这个处理器以 JSON 形式返回每页 15 位订阅者：

```go
package subscribers

import (
	"go.laravel.com/db"
	"go.laravel.com/web"
)

type Subscriber struct {
	ID    int64  `json:"id"`
	Email string `json:"email"`
}

func Index(r *web.Request) *web.Response {
	subscribers, err := db.Table("subscribers").OrderBy("email").Paginate[Subscriber](r, r.Page(15))
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(subscribers)
}
```

`Paginate` 返回一个 `*pagination.Paginator[Subscriber]`。除了将分页器作为 JSON 返回或传递给视图外，你还可以在处理器中调用它的方法，以读取当前页的数据行、总数以及导航 URL（完整列表请查看[分页器方法](#paginator-methods)）：

```go
for _, subscriber := range subscribers.Items() {
	fmt.Println(subscriber.Email)
}

page := subscribers.CurrentPage()
total := subscribers.Total()
nextURL := subscribers.NextPageURL()
```

由于 `Paginate` 需要报告总页数，它会执行第二次查询来统计所有匹配的行数。如果你的页面仅显示“上一页”和“下一页”链接，请改用 `SimplePaginate`。它会在大表上跳过计数查询，并返回一个 `SimplePaginator`：

```go
subscribers, err := db.Table("subscribers").OrderBy("id").SimplePaginate[Subscriber](r, r.Page(15))
```

<a id="paginating-models" name="paginating-models"></a>
### 对模型分页

你也可以对模型查询进行分页。模型查询的每一行本身就是一个模型，因此 `Paginate` 无需方括号。例如，下面这个处理器使用[模型指南](/go/docs/0.x/models)中的 `Post` 模型，按最新发布顺序列出已发布的文章：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Index(r *web.Request) *web.Response {
	posts, err := model.Query[models.Post]().
		WhereNotNull("published_at").
		Latest("published_at").
		Paginate(r, r.Page(15))
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(posts)
}
```

分页的模型查询会像 `Get` 一样，预加载传递给 [`With`](/go/docs/0.x/model-relationships#eager-loading) 的所有关联关系。如果你想在返回分页器之前转换每个模型（例如转换为更精简的响应结构体），可以调用 `Map`。它会返回一个新的分页器，其中每一项都被替换为你的函数返回的值，同时保留页码和链接：

```go
type PostSummary struct {
	ID    int64  `json:"id"`
	Title string `json:"title"`
}

summaries := posts.Map(func(post models.Post) PostSummary {
	return PostSummary{ID: post.ID, Title: post.Title}
})
```

<a id="cursor-pagination" name="cursor-pagination"></a>
### 游标分页

`Paginate` 和 `SimplePaginate` 使用 SQL 的 `offset` 子句跳过数据行。在较深的页码上，数据库仍然必须读取并丢弃所有被跳过的行；并且如果用户在翻页期间有新记录插入，数据行就会下移，从而可能在相邻页面中重复出现。

`CursorPaginate` 将当前页最后一行有序字段的值编码为一个不透明的 `cursor` 查询参数，使下一次请求直接从该行之后继续读取，从而避免了上述两个问题。在处理器中，`r.Page` 会从请求中读取该游标。`CursorPaginate` 返回一个 `CursorPaginator`：

```go
posts, err := model.Query[models.Post]().
	Latest("created_at").
	Latest("id").
	CursorPaginate(r, r.Page(15))
```

例如，在第 500 页时，`Paginate` 会要求数据库读取并丢弃 7,485 行数据：

```sql
select * from posts order by created_at desc, id desc limit 15 offset 7485
```

相比之下，`CursorPaginate` 请求的是上一页游标之后的数据行，有序字段上的索引可以直接定位到这些行。它会多读取一行，以判断是否存在下一页：

```sql
select * from posts
where (created_at < ? or (created_at = ? and (id < ?)))
order by created_at desc, id desc
limit 16
```

我们建议在信息流、无限滚动以及大型数据表中使用游标分页。由于游标分页器仅提供上一页和下一页的链接，当你的页面需要显示带编号的页码链接时，请使用 `Paginate`。

请按能够唯一标识每一行的列组合进行排序，例如时间戳后跟 ID。未指定排序的查询将按 `id` 分页。用于排序的列不能包含 `NULL`。

<a id="paginator-methods" name="paginator-methods"></a>
### 分页器方法

每个分页器（`Paginator`、`SimplePaginator` 和 `CursorPaginator`）都提供以下方法：

| 方法 | 说明 |
| --- | --- |
| `Items()` | 返回当前页的条目。 |
| `PerPage()` | 返回每页的条目数。 |
| `HasMorePages()` | 返回当前页之后是否还有下一页。 |
| `PreviousPageURL()`, `NextPageURL()` | 返回上一页或下一页的 URL，若位于首尾两端则返回 `""`。 |
| `Map(fn)` | 返回一个新的分页器，当前页的每一项都替换为 `fn` 的返回值。 |
| `WithQueryString()`, `Appends(values)`, `WithPath(path)` | 返回一个带有自定义分页 URL 的新分页器。 |

基于偏移量的分页器（`Paginator` 和 `SimplePaginator`）还提供：

| 方法 | 说明 |
| --- | --- |
| `CurrentPage()` | 返回当前页码，从 1 开始。 |
| `URL(page)` | 返回指定页码对应的 URL。 |

`Paginator`（由 `Paginate` 返回）额外增加了基于总行数的相关方法：

| 方法 | 说明 |
| --- | --- |
| `Total()` | 返回所有页面中匹配行的总数。 |
| `LastPage()` | 返回最后一页的页码。 |
| `Links()` | 返回用于渲染的页码链接，与 JSON 中 `links` 数组的内容一致。 |
| `OnEachSide(count)` | 返回一个新的分页器，使 `Links` 在当前页两侧各显示 `count` 个页码链接。 |

`CursorPaginator`（由 `CursorPaginate` 返回）额外增加了游标辅助方法：

| 方法 | 说明 |
| --- | --- |
| `PreviousCursor()`, `NextCursor()` | 返回上一页或下一页的游标，若位于首尾两端则返回零值游标。 |
| `OnFirstPage()` | 返回当前页是否为第一页。 |

<a id="customizing-pagination-urls" name="customizing-pagination-urls"></a>
### 自定义分页 URL

默认情况下，分页 URL 基于当前请求的 URL 构建，仅添加 `page` 参数，例如 `https://example.com/users?page=2`。请求中的其他查询参数会被忽略，因此跳转到第 2 页时会丢失当前激活的搜索条件或排序方式。调用 `WithQueryString` 可以保留完整的查询字符串：

```go
users, err := model.Query[models.User]().OrderBy("name").Paginate(r, r.Page(15))
if err != nil {
	return web.Fail(err)
}

return web.JSON(users.WithQueryString())
```

`WithQueryString` 会保留请求中的所有参数，包括你的处理器从未读取的参数。如果你只想保留处理器实际使用的参数，可以将其作为标准库 `net/url` 包中的 `url.Values` 传递给 `Appends`。`Appends` 会省略空值，因此当请求中没有搜索条件时，分页 URL 中也不会包含 `search=` 参数。例如，下面这个处理器按姓名搜索用户，并在每个分页链接中保留搜索条件：

```go
var filters struct {
	Search string `json:"search"`
}
if err := r.QueryInto(&filters); err != nil {
	return web.Fail(err)
}

users, err := model.Query[models.User]().
	When(filters.Search != "", func(q *model.Builder[models.User]) *model.Builder[models.User] {
		return q.Where("name", "like", "%"+filters.Search+"%")
	}).
	OrderBy("name").
	Paginate(r, r.Page(15))
if err != nil {
	return web.Fail(err)
}

return web.JSON(users.Appends(url.Values{"search": {filters.Search}}))
```

若要基于其他路径构建分页 URL（例如 `https://example.com/admin/users?page=2`），请调用 `WithPath`：

```go
return web.JSON(users.WithPath("/admin/users"))
```

`WithQueryString`、`Appends` 和 `WithPath` 都会返回一个新的分页器，而不会修改原分页器，因此请返回或继续传递它们返回的新分页器。

<a id="multiple-paginators-per-page" name="multiple-paginators-per-page"></a>
### 每页多个分页器

当在同一页面上渲染多个分页列表时（例如在仪表盘中同时展示用户列表和文章列表），可以使用 `r.PageNamed` 为每个列表指定各自的查询参数。它会从你指定的参数中读取页码（或用于 `CursorPaginate` 的游标），并在分页 URL 中将页码写入该参数。请对两个分页器都调用 `WithQueryString`，以便在对其中一个列表翻页时保留另一个列表的位置：

```go
users, err := model.Query[models.User]().OrderBy("name").Paginate(r, r.PageNamed("users", 15))
if err != nil {
	return web.Fail(err)
}

posts, err := model.Query[models.Post]().Latest("id").Paginate(r, r.PageNamed("posts", 15))
if err != nil {
	return web.Fail(err)
}

return inertia.Render("Dashboard", inertia.Props{
	"users": users.WithQueryString(),
	"posts": posts.WithQueryString(),
})
```

<a id="fetching-a-specific-page" name="fetching-a-specific-page"></a>
### 获取指定页码

默认情况下，`r.Page` 从请求的查询字符串中读取页码或游标。当页码来自其他位置（例如 JSON 请求体）时，可以设置 `r.Page` 返回的 `pagination.Page` 中的 `Number` 字段。对于游标，则使用 `pagination.ParseCursor` 解析文本并改设 `Cursor` 字段：

```go
type UserSearch struct {
	Page int `json:"page"`
}

func Search(r *web.Request) *web.Response {
	search, err := r.Bind[UserSearch]()
	if err != nil {
		return web.Fail(err)
	}

	page := r.Page(15)
	page.Number = search.Page

	users, err := model.Query[models.User]().OrderBy("id").Paginate(r, page)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(users)
}
```

[控制台命令](/go/docs/0.x/console)或测试中没有可供读取的请求，因此请自行构建 `pagination.Page` 并传入命令的上下文（Context）。在没有指定 `URL` 时，分页 URL 会从 `/` 开始：

```go
posts, err := model.Query[models.Post]().
	OrderBy("id").
	Paginate(ctx, pagination.Page{Number: 2, Size: 15})
```

<a id="manually-creating-a-paginator" name="manually-creating-a-paginator"></a>
### 手动创建分页器

有时数据项来自查询构造器之外的数据源，例如原生 SQL 或外部 API。你可以自行获取一页的数据项，然后将该页的数据项、总数量以及分页对象传递给 `pagination.New`。`page.Offset()` 会返回当前页之前的行数，可用于查询的 `offset`：

```go
package subscribers

import (
	"go.laravel.com/db"
	"go.laravel.com/pagination"
	"go.laravel.com/web"
)

func Index(r *web.Request) *web.Response {
	page := r.Page(15)

	subscribers, err := db.Select[Subscriber](r,
		"select id, email from subscribers order by id limit ? offset ?", page.Size, page.Offset())
	if err != nil {
		return web.Fail(err)
	}

	total, err := db.SelectOne[int](r, "select count(*) from subscribers")
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(pagination.New(subscribers, total, page))
}
```

<a id="displaying-pagination-results" name="displaying-pagination-results"></a>
## 显示分页结果

<a id="converting-results-to-json" name="converting-results-to-json"></a>
### 将结果转换为 JSON

分页器实现了 `json.Marshaler`，会将数据项编码在 `data` 字段下，同时附带分页元数据和 URL。使用 `web.JSON` 直接返回分页器；`r.Page(15)` 第 2 页的编码结果如下所示：

```json
{
    "current_page": 2,
    "data": [{ "id": 16, "name": "Taylor" }],
    "first_page_url": "https://example.com/users?page=1",
    "from": 16,
    "last_page": 3,
    "last_page_url": "https://example.com/users?page=3",
    "links": [
        { "url": "https://example.com/users?page=1", "label": "&laquo; Previous", "page": 1, "active": false },
        { "url": "https://example.com/users?page=1", "label": "1", "page": 1, "active": false },
        { "url": "https://example.com/users?page=2", "label": "2", "page": 2, "active": true },
        { "url": "https://example.com/users?page=3", "label": "3", "page": 3, "active": false },
        { "url": "https://example.com/users?page=3", "label": "Next &raquo;", "page": 3, "active": false }
    ],
    "next_page_url": "https://example.com/users?page=3",
    "path": "https://example.com/users",
    "per_page": 15,
    "prev_page_url": "https://example.com/users?page=1",
    "to": 16,
    "total": 45
}
```

当页数较多时，`links` 会包含前两页、当前页两侧各三页以及最后两页，并为省略的间隔插入 `{ "url": null, "label": "...", "active": false }` 条目。在分页器上调用 `OnEachSide` 可以调整当前页两侧显示的页数：

```go
return web.JSON(users.OnEachSide(1))
```

例如，在共 20 页的第 10 页使用 `OnEachSide(1)` 时，`links` 数组会包含 `1`、`2`、`...`、`9`、`10`、`11`、`...`、`19` 和 `20` 对应的条目：

```json
[
    { "url": "https://example.com/users?page=9", "label": "&laquo; Previous", "page": 9, "active": false },
    { "url": "https://example.com/users?page=1", "label": "1", "page": 1, "active": false },
    { "url": "https://example.com/users?page=2", "label": "2", "page": 2, "active": false },
    { "url": null, "label": "...", "active": false },
    { "url": "https://example.com/users?page=9", "label": "9", "page": 9, "active": false },
    { "url": "https://example.com/users?page=10", "label": "10", "page": 10, "active": true },
    { "url": "https://example.com/users?page=11", "label": "11", "page": 11, "active": false },
    { "url": null, "label": "...", "active": false },
    { "url": "https://example.com/users?page=19", "label": "19", "page": 19, "active": false },
    { "url": "https://example.com/users?page=20", "label": "20", "page": 20, "active": false },
    { "url": "https://example.com/users?page=11", "label": "Next &raquo;", "page": 11, "active": false }
]
```

`SimplePaginator` 会在其 JSON 输出中省略 `last_page`、`last_page_url`、`links` 和 `total`，并增加 `current_page_url`。`CursorPaginator` 则会编码 `data`、`path`、`per_page`、`next_cursor`、`next_page_url`、`prev_cursor` 和 `prev_page_url`。
<a id="rendering-links-in-views" name="rendering-links-in-views"></a>
### 在视图中渲染链接

在[视图](/go/docs/0.x/views)中，Laravel 内置了一个 `pagination::links` 视图，可以为你渲染分页器链接。将分页器作为视图数据传入，然后在需要显示链接的位置引入 `pagination::links`。它会渲染带有 Tailwind CSS 样式的页码链接，两端分别带有 **Previous** 和 **Next**；当所有项目都能放在同一页时，则不会渲染任何内容：

```go
return web.View("posts.index", posts)
```

```html
<!-- resources/views/posts/index.html -->

{{range .Items}}
    <article>{{.Title}}</article>
{{end}}

{{template "pagination::links" .}}
```

来自 [`SimplePaginate`](#paginating-query-results) 或 [`CursorPaginate`](#cursor-pagination) 的分页器不会统计总页数，因此无法渲染页码链接。此时可以改为引入 `pagination::simple`，它只渲染 **Previous** 和 **Next**，并且适用于所有类型的分页器：

```html
{{template "pagination::simple" .}}
```

Tailwind CSS 只会生成它在你自己的文件中找到的类名，因此新应用中的 `resources/css/app.css` 会声明这些链接所使用的类名。如果你的应用样式表中没有这一行，请将其添加进去，否则链接在渲染时将没有任何样式：

```css
@source inline("flex items-center justify-between gap-1 rounded-md border border-gray-200 border-gray-300 border-gray-900 bg-gray-900 hover:bg-gray-50 px-3 py-1.5 text-sm text-white text-gray-400 text-gray-700");
```

如果你想自己编写 HTML 标记，可以遍历分页器的 `.Links`。每个链接都包含一个 `URL`、一个 `Label`、一个 `Page` 页码，以及一个用于标记当前页的 `Active` 标志。标签均为纯文本，例如 `« Previous`、`2` 和 `Next »`，省略间隔处的标签为 `...`：

```html
<nav>
    {{range .Links}}
        {{if .URL}}
            <a href="{{.URL}}" {{if .Active}}aria-current="page"{{end}}>{{.Label}}</a>
        {{else}}
            <span>{{.Label}}</span>
        {{end}}
    {{end}}
</nav>
```

要在整个应用中自定义 `pagination::links` 和 `pagination::simple` 所渲染链接的样式，可以使用 `vendor:publish` 将 Laravel 的分页视图复制到你的应用中，然后编辑 `resources/views/vendor/pagination/link.html`：

```shell
laravel vendor:publish pagination
```

<a id="rendering-links-with-inertia" name="rendering-links-with-inertia"></a>
### 使用 Inertia 渲染链接

将分页器作为 prop 传入，例如 `inertia.Props{"users": users}`，并使用 Inertia 的 `Link` 组件渲染它的 `links`。“Previous” 和 “Next” 标签包含 HTML 实体，因此需要将其作为 HTML 进行渲染：

```tsx
import { Link } from '@inertiajs/react';

export default function Index({ users }) {
    return (
        <nav>
            {users.links.map((link, index) =>
                link.url ? (
                    <Link
                        key={index}
                        href={link.url}
                        className={link.active ? 'font-bold' : ''}
                        dangerouslySetInnerHTML={{ __html: link.label }}
                    />
                ) : (
                    <span key={index} dangerouslySetInnerHTML={{ __html: link.label }} />
                ),
            )}
        </nav>
    );
}
```

如果你在多个页面上都需要渲染分页链接，可以将其提取为一个可复用的组件（例如 `<Pagination links={users.links} />`），以便将分页标记和样式集中在一处维护。

<a id="infinite-scroll" name="infinite-scroll"></a>
### 无限滚动

对于信息流页面，随着用户滚动而不断增长的长列表通常比带页码的分页体验更好。Inertia 的 `<InfiniteScroll>` 组件会在用户接近列表末尾时自动加载下一页。向 `inertia.Scroll` 传入一个用于获取该页数据的函数：

```go
package posts

import (
	"context"

	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Index(r *web.Request) *web.Response {
	return inertia.Render("Posts/Index", inertia.Props{
		"posts": inertia.Scroll(func(ctx context.Context) (any, error) {
			return model.Query[models.Post]().Latest("id").CursorPaginate(ctx, r.Page(15))
		}),
		"authors": inertia.Lazy(model.Query[models.User]().OrderBy("name").Get),
	})
}
```

加载下一页时，该组件只会请求 `posts` prop。由于 Inertia 只在响应包含某个 prop 时才执行对应的函数，因此滚动加载请求只会执行 posts 查询，而跳过 authors 查询。

`inertia.Scroll(posts)` 也可以接收一个你已经获取好的分页器。但这样一来，处理器会在 Inertia 得知请求需要哪些 props 之前就先执行所有查询，因此只要页面包含其他 props，就应该优先传入函数。

在页面中，用 `<InfiniteScroll>` 包裹列表项并将 `data` 设为对应 prop 的名称，还可以选择传入 `loading` prop，以便在获取下一页数据时渲染加载指示器：

```tsx
import { InfiniteScroll } from '@inertiajs/react';

export default function Index({ posts }) {
    return (
        <InfiniteScroll data="posts" loading={() => <div>Loading more posts...</div>}>
            {posts.data.map((post) => (
                <article key={post.id}>{post.title}</article>
            ))}
        </InfiniteScroll>
    );
}
```

如果你更希望使用“加载更多”按钮而不是自动滚动，可以添加 `manual` prop，并传入一个接收 `loading`、`fetch` 和 `hasMore` 参数的 `next` 渲染 prop：

```tsx
import { InfiniteScroll } from '@inertiajs/react';

export default function Index({ posts }) {
    return (
        <InfiniteScroll
            data="posts"
            manual
            next={({ loading, fetch, hasMore }) =>
                hasMore ? (
                    <button onClick={fetch} disabled={loading}>
                        {loading ? 'Loading...' : 'Load more'}
                    </button>
                ) : null
            }
        >
            {posts.data.map((post) => (
                <article key={post.id}>{post.title}</article>
            ))}
        </InfiniteScroll>
    );
}
```

有关反向滚动、滚动缓冲区和表格布局等更多选项，请参阅 [Inertia 无限滚动文档](https://inertiajs.com/docs/v3/data-props/infinite-scroll)。
