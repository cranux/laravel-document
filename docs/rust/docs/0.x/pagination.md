# 数据库：分页

- [简介](#introduction)
- [基本用法](#basic-usage)
    - [分页查询结果](#paginating-query-results)
    - [分页模型](#paginating-models)
    - [游标分页](#cursor-pagination)
    - [分页器方法](#paginator-methods)
    - [自定义分页 URL](#customizing-pagination-urls)
    - [每页使用多个分页器](#multiple-paginators-per-page)
    - [获取指定页](#fetching-a-specific-page)
    - [手动创建分页器](#manually-creating-a-paginator)
- [展示分页结果](#displaying-pagination-results)
    - [将结果转换为 JSON](#converting-results-to-json)
    - [在视图中渲染链接](#rendering-links-in-views)
    - [使用 Inertia 渲染链接](#rendering-links-with-inertia)
    - [无限滚动](#infinite-scroll)

<a id="introduction" name="introduction"></a>
## 简介

随着应用的不断增长，在单个响应中返回整张数据库表很快就会变得不切实际。Laravel 的分页器直接与[查询构造器](/rust/docs/0.x/queries)和[模型](/rust/docs/0.x/models)集成，无需任何额外配置。它会从请求的 `page` 查询参数中读取当前页码，仅获取该页的数据行，并构建指向前后相邻页面的链接。你可以直接从 API 处理器返回分页器、将其传递给 Inertia 页面，或在视图中渲染其分页链接。

<a id="basic-usage" name="basic-usage"></a>
## 基本用法

<a id="paginating-query-results" name="paginating-query-results"></a>
### 分页查询结果

要对查询进行分页，请调用 `paginate` 并传入每页期望的条数。Laravel 会根据请求的 `page` 查询参数计算 limit 和 offset。请始终包含显式的 `order_by` 子句，以确保数据行在多次请求之间保持在固定的页面上。例如，下面的处理器以 JSON 格式每页返回 15 位订阅者：

```rust
use laravel::db;
use laravel::pagination::Paginator;
use laravel::prelude::*;
use serde::Serialize;

#[derive(db::FromRow, Serialize)]
pub struct Subscriber {
    id: i64,
    email: String,
}

pub async fn index() -> laravel::Result<Json<Paginator<Subscriber>>> {
    let subscribers = db::table("subscribers")
        .order_by("email")
        .paginate::<Subscriber>(15)
        .await?;

    Ok(Json(subscribers))
}
```

除了将 `Paginator` 作为 JSON 返回或传递给视图之外，你还可以直接在 Rust 中检查分页器，以访问当前页的记录、总数以及导航 URL（完整列表请查阅[分页器方法](#paginator-methods)）：

```rust
let subscribers = db::table("subscribers").order_by("email").paginate::<Subscriber>(15).await?;

for subscriber in subscribers.items() {
    println!("{}", subscriber.email);
}

let page = subscribers.current_page();
let total = subscribers.total();
let next_url = subscribers.next_page_url();
```

由于 `paginate` 需要计算总页数，它会额外执行一条查询来统计所有匹配的行数。如果你的界面只需要“上一页”和“下一页”链接，可以改用 `simple_paginate`。它会在大表上跳过计数查询，并返回一个 `SimplePaginator`：

```rust
let subscribers = db::table("subscribers")
    .order_by("id")
    .simple_paginate::<Subscriber>(15)
    .await?;
```

<a id="paginating-models" name="paginating-models"></a>
### 分页模型

你也可以直接对模型查询进行分页而无需指定行类型，因为该查询已经关联了具体的模型类型：

```rust
use laravel::model::model;
use laravel::pagination::Paginator;
use laravel::prelude::*;
use laravel::time::Timestamp;

#[model]
pub struct Post {
    pub id: i64,
    pub title: String,
    pub published: bool,
    pub created_at: Timestamp,
}

pub async fn index() -> laravel::Result<Json<Paginator<Post>>> {
    let posts = Post::query()
        .filter(Post::published.eq(true))
        .order_by(Post::created_at.desc())
        .paginate(15)
        .await?;

    Ok(Json(posts))
}
```

与 `get` 一样，分页后的模型查询也会预加载传递给 [`with`](/rust/docs/0.x/model-relationships) 的关联关系。如果你想在返回分页器之前对每个模型进行转换（例如转换为更精简的响应结构体），可以调用 `map`：

```rust
#[derive(Serialize)]
pub struct PostSummary {
    id: i64,
    title: String,
}

let posts = Post::query()
    .order_by(Post::id.desc())
    .paginate(15)
    .await?
    .map(|post| PostSummary { id: post.id, title: post.title });
```

<a id="cursor-pagination" name="cursor-pagination"></a>
### 游标分页

基于偏移量的分页（`paginate` 和 `simple_paginate`）使用 SQL 的 `OFFSET` 子句跳过数据行。在页码较深时，数据库仍必须扫描并丢弃所有被跳过的行；此外，如果用户在翻页浏览结果期间有新记录插入，数据行会向下顺移，从而可能导致同一条记录在相邻页面中重复出现。

`cursor_paginate` 通过将最后一行的排序列值编码为不透明的 `cursor` 查询参数来避免这两个问题，从而使下一次请求直接从该行之后恢复查询。它会返回一个 `CursorPaginator`：

```rust
let posts = Post::query()
    .order_by(Post::created_at.desc())
    .order_by(Post::id.desc())
    .cursor_paginate(15)
    .await?;
```

例如，在第 500 页时，`paginate` 会迫使数据库扫描并丢弃 7,485 行数据：

```sql
SELECT * FROM posts ORDER BY created_at DESC, id DESC LIMIT 15 OFFSET 7485
```

相比之下，`cursor_paginate` 直接查询位于上一页游标之后的数据行，从而能够充分利用排序列上的索引。它会多取一行数据以判断是否还存在下一页：

```sql
SELECT * FROM posts
WHERE created_at < ? OR (created_at = ? AND id < ?)
ORDER BY created_at DESC, id DESC
LIMIT 16
```

我们建议在信息流、无限滚动和大型数据表中使用游标分页。由于游标分页仅提供上一页和下一页链接，当你的界面需要带页码数字的链接时，请使用 `paginate`。

请按能够唯一标识每一行的列组合进行排序，例如时间戳后接主键。未指定 `order_by` 的模型查询默认按其主键排序。排序列必须为非空（non-nullable），且 `db::table` 查询必须选择这些列，以便分页器能够根据最后一行构建游标。

<a id="paginator-methods" name="paginator-methods"></a>
### 分页器方法

每个分页器（`Paginator`、`SimplePaginator` 和 `CursorPaginator`）都提供以下方法：

| 方法 | 说明 |
| --- | --- |
| `items()`, `into_items()` | 返回当前页数据项的切片（`&[T]`）或拥有所有权的 `Vec<T>`。 |
| `per_page()` | 返回每页的数据条数。 |
| `has_more_pages()` | 返回当前页之后是否还有下一页。 |
| `previous_page_url()`, `next_page_url()` | 返回上一页或下一页的 URL；若处于首尾页边界，则返回 `None`。 |
| `map(f)` | 使用闭包 `f` 转换当前页的每一项。 |
| `with_query_string()`, `appends(query)`, `with_path(path)` | 自定义生成的分页 URL。 |

基于偏移量的分页器（`Paginator` 和 `SimplePaginator`）还提供：

| 方法 | 说明 |
| --- | --- |
| `current_page()` | 返回当前基于 1 起始的页码。 |
| `url(page)` | 为指定的页码生成 URL。 |

`Paginator`（由 `paginate` 返回）新增了基于总行数的方法：

| 方法 | 说明 |
| --- | --- |
| `total()` | 返回所有页中匹配行的总记录数。 |
| `last_page()` | 返回最后一页的页码。 |
| `on_each_side(count)` | 设置在 `links` 中当前页左右两侧各显示多少个页码链接。 |

`CursorPaginator`（由 `cursor_paginate` 返回）新增了游标辅助方法：

| 方法 | 说明 |
| --- | --- |
| `previous_cursor()`, `next_cursor()` | 返回上一页或下一页编码后的游标；若处于首尾页边界，则返回 `None`。 |
| `on_first_page()` | 返回当前页是否为第一页。 |

<a id="customizing-pagination-urls" name="customizing-pagination-urls"></a>
### 自定义分页 URL

默认情况下，分页 URL 会继承当前请求路径，并仅追加 `page` 参数，例如 `https://example.com/users?page=2`。其他查询参数会被忽略，因此跳转到第 2 页时会丢失当前激活的搜索或排序筛选条件。调用 `with_query_string` 可保留完整的查询字符串：

```rust
let users = User::query().order_by(User::name).paginate(15).await?.with_query_string();
```

若只希望保留特定参数，请将它们传递给 `appends`。它支持键值对（例如 `[("view", "grid")]`）或可序列化的结构体（例如你的查询筛选器），并会自动忽略值为 `None` 的字段。使用 [`#[laravel::query]`](/rust/docs/0.x/requests#query-string-input) 可确保诸如 `?sort=bogus` 这类无效的书签参数被忽略，而不会导致页面报错：

```rust
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;
use serde::Serialize;

#[laravel::query]
#[derive(Serialize)]
pub struct Filters {
    #[validate(max_length(100))]
    search: Option<String>,
    #[validate(one_of("name", "newest"))]
    sort: Option<String>,
}

pub async fn index(Query(filters): Query<Filters>) -> laravel::Result<Page> {
    let users = User::query()
        .filter(filters.search.as_ref().map(|term| User::name.contains(term)))
        .order_by(User::name)
        .paginate(15)
        .await?
        .appends(&filters);

    Ok(inertia::render("Users/Index", props! { users }))
}
```

要基于其他路径构建分页 URL（例如 `https://example.com/admin/users?page=2`），请调用 `with_path`：

```rust
let users = User::query().order_by(User::name).paginate(15).await?.with_path("/admin/users");
```

<a id="multiple-paginators-per-page" name="multiple-paginators-per-page"></a>
### 每页使用多个分页器

在同一页面上渲染多个分页列表时，请使用 `page_name`（游标分页则使用 `cursor_name`）为每个分页器分配不同的查询参数，并调用 `with_query_string`，这样对其中一个列表翻页时可以保留另一个列表的当前位置：

```rust
let users = User::query()
    .order_by(User::name)
    .paginate(15)
    .page_name("users")
    .await?
    .with_query_string();

let posts = Post::query()
    .order_by(Post::id.desc())
    .paginate(15)
    .page_name("posts")
    .await?
    .with_query_string();
```

<a id="fetching-a-specific-page" name="fetching-a-specific-page"></a>
### 获取指定页

默认情况下，分页器会从请求的查询字符串中读取页码或游标。当页码来自其他位置（例如 JSON 请求体）时，可使用 `page`（游标分页则使用 `cursor`）显式传入。两者均接受一个 `Option`，当传入 `None` 时会回退到从请求查询字符串中读取：

```rust
use laravel::pagination::Paginator;
use laravel::prelude::*;

#[laravel::input]
pub struct Search {
    page: Option<u64>,
}

pub async fn search(Json(search): Json<Search>) -> laravel::Result<Json<Paginator<User>>> {
    let users = User::query().order_by(User::id).paginate(15).page(search.page).await?;

    Ok(Json(users))
}
```

<a id="manually-creating-a-paginator" name="manually-creating-a-paginator"></a>
### 手动创建分页器

有时，数据项来自查询构造器之外的来源，例如原生 SQL 或外部 API。你可以自行获取一页数据项，然后使用该页的数据项、总条数、每页大小和当前页码来构造一个 `Paginator`。`pagination::current_page` 会从请求查询字符串中读取当前页码：

```rust
use laravel::db;
use laravel::pagination::{self, Paginator};
use laravel::prelude::*;

pub async fn index() -> laravel::Result<Json<Paginator<Subscriber>>> {
    let page = pagination::current_page();

    let offset = (page - 1) * 15;

    let subscribers = db::query!(
        "SELECT id, email FROM subscribers ORDER BY id LIMIT 15 OFFSET {offset}"
    )
        .select_as::<Subscriber>()
        .await?;

    let total = db::query!("SELECT COUNT(*) FROM subscribers")
        .scalar::<i64>()
        .await?
        .unwrap_or(0);

    Ok(Json(Paginator::new(subscribers, total as u64, 15, page)))
}
```

<a id="displaying-pagination-results" name="displaying-pagination-results"></a>
## 展示分页结果

<a id="converting-results-to-json" name="converting-results-to-json"></a>
### 将结果转换为 JSON

分页器实现了 `Serialize`，会将数据项编码在 `data` 字段下，并附带分页元数据和 URL。直接使用 `Json` 返回分页器即可；`paginate(15)` 的第 2 页会序列化为如下格式：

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
    "to": 30,
    "total": 45
}
```

当页数较多时，`links` 会包含前两页、当前页两侧各三页以及最后两页，并在省略的区间处插入 `{ "url": null, "label": "...", "active": false }` 条目。在分页器上调用 `on_each_side` 可以调整当前页左右两侧各自显示的页码数量：

```rust
let users = User::query()
    .order_by(User::name)
    .paginate(15)
    .await?
    .on_each_side(1);
```

例如，在共 20 页的第 10 页上调用 `on_each_side(1)` 时，`links` 数组会生成对应 `1`、`2`、`...`、`9`、`10`、`11`、`...`、`19` 和 `20` 的条目：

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

`SimplePaginator` 会在其 JSON 输出中省略 `last_page`、`last_page_url`、`links` 和 `total`。`CursorPaginator` 会序列化 `data`、`path`、`per_page`、`next_cursor`、`next_page_url`、`prev_cursor` 和 `prev_page_url`。

<a id="rendering-links-in-views" name="rendering-links-in-views"></a>
### 在视图中渲染链接

在[视图](/rust/docs/0.x/views)中，通过模板数据传递分页器（例如 `data! { users }`），然后遍历其 `links` 数组。使用 `safe` 过滤器标记每个标签，以便“Previous”和“Next”中的 HTML 实体能够正确渲染：

```html
<nav>
    {% for link in users.links %}
        {% if link.url %}
            <a
                href="{{ link.url }}"
                {% if link.active %}aria-current="page"{% endif %}
            >{{ link.label | safe }}</a>
        {% else %}
            <span>{{ link.label | safe }}</span>
        {% endif %}
    {% endfor %}
</nav>
```

当多个视图都需要渲染分页链接时，可以将这段标记提取到一个[模板宏](/rust/docs/0.x/templates#components-with-macros)中：

```html
<!-- resources/views/components/pagination.html -->

{% macro pagination(paginator) %}
    <nav>
        {% for link in paginator.links %}
            {% if link.url %}
                <a
                    href="{{ link.url }}"
                    {% if link.active %}aria-current="page"{% endif %}
                >{{ link.label | safe }}</a>
            {% else %}
                <span>{{ link.label | safe }}</span>
            {% endif %}
        {% endfor %}
    </nav>
{% endmacro %}
```

随后即可在任意视图中导入并调用该宏：

```html
{% from "components.pagination" import pagination %}

{{ pagination(users) }}
```

<a id="rendering-links-with-inertia" name="rendering-links-with-inertia"></a>
### 使用 Inertia 渲染链接

将分页器作为 prop 传递（例如 `props! { users }`），并使用 Inertia 的 `Link` 组件渲染其 `links`。“Previous”和“Next”标签包含 HTML 实体，因此请将标签作为 HTML 进行渲染：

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

如果你在多个页面上渲染分页链接，请将其提取为可复用的组件（例如 `<Pagination links={users.links} />`），以便将分页标记和样式统一维护在一处。
<a id="infinite-scroll" name="infinite-scroll"></a>
### 无限滚动

相比按页码分页，动态信息流通常更适合呈现为随着用户滚动而不断延展的单个长列表。Inertia 的 `<InfiniteScroll>` 组件会在用户接近列表末尾时加载下一页。通过 `inertia::scroll_with` 传入分页器，它接收一个用于获取该页数据的回调函数：

```rust
use laravel::inertia::{self, Page, props};

pub async fn index() -> Page {
    inertia::render("Posts/Index", props! {
        posts => inertia::scroll_with(async || {
            Post::query().order_by(Post::id.desc()).cursor_paginate(15).await
        }),
        authors => inertia::lazy(async || User::query().order_by(User::name).get().await),
    })
}
```

为了加载下一页，该组件仅请求 `posts` prop。由于 Inertia 只会为被请求的 props 求值其闭包，因此滚动请求会执行 posts 查询，同时跳过 authors 查询。

`inertia::scroll(posts)` 用于包装一个已经获取到的分页器。由于立即求值的 props 会在 Inertia 检查请求了哪些 props 之前运行，因此只要页面包含其他 props，就应优先使用 `scroll_with`。

在页面中，使用 `<InfiniteScroll>` 包裹列表项，并将 `data` 设置为该 prop 的名称；还可以选择性地传入一个 `loading` prop，用于在获取下一页时渲染加载指示器：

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

如果你更倾向于使用“加载更多”按钮而不是自动滚动，可以添加 `manual` prop，并传入一个接收 `loading`、`fetch` 和 `hasMore` 的 `next` 渲染 prop：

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
