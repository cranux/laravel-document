# 搜索

- [简介](#introduction)
- [配置](#configuration)
    - [搜索引擎](#search-engines)
    - [创建索引](#creating-indexes)
- [使模型可搜索](#making-models-searchable)
    - [标记字段](#marking-fields)
    - [引擎特定行为](#engine-specific-behavior)
    - [命名索引](#naming-the-index)
    - [选择可搜索的数据行](#choosing-which-rows-are-searchable)
- [搜索](#searching)
    - [过滤与排序](#filtering-and-ordering)
    - [加载关联关系](#loading-relationships)
    - [分页](#pagination)
    - [引擎选项](#engine-options)
- [语义搜索](#semantic-search)
    - [为模型生成向量嵌入](#embedding-your-models)
    - [按语义搜索](#searching-by-meaning)
    - [混合搜索](#hybrid-search)
    - [由引擎生成向量嵌入](#letting-the-engine-embed)
- [保持索引同步](#keeping-the-index-in-sync)
    - [队列化同步](#queueing-syncs)
    - [跳过模型事件的写入](#writes-that-skip-model-events)
    - [暂停同步](#pausing-syncing)
    - [导入与清空](#importing-and-flushing)
- [自定义引擎](#custom-engines)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 可以为你的[模型](/rust/docs/0.x/models)添加全文搜索和语义搜索功能。例如，博客可以让读者按标题和正文搜索文章，同时只显示已发布的条目。你在模型上标记搜索应读取的字段，随后 `Post::search("rust")` 就会返回匹配的文章，并可以像普通模型查询一样进行过滤、排序和分页：

```rust
use laravel::model::model;
use laravel::search::Searchable;
use laravel::time::Timestamp;

#[model(searchable)]
pub struct Post {
    pub id: i64,
    #[search]
    pub title: String,
    #[search(full_text)]
    pub body: String,
    #[search(filterable)]
    pub published: bool,
    #[search(filterable, sortable)]
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}

impl Searchable for Post {}
```

接着，处理器会将读者的搜索词传递给 `Post::search`，以获取匹配的文章：

```rust
let posts = Post::search(terms)
    .filter(Post::published.eq(true))
    .limit(15)
    .get()
    .await?;
```

默认情况下，Laravel 使用 `database` 引擎，它通过 `LIKE` 条件和数据库的全文索引直接在模型的数据表上执行每次搜索。由于它不需要额外的服务，也不需要单独存储一份数据副本，因此非常适合作为起步方案。

当你的应用需求超出数据库搜索的能力时——例如当读者期望支持拼写容错，或数据表包含数百万行数据时——你可以通过修改环境变量切换到 [Meilisearch](#meilisearch)、[Typesense](#typesense) 或 [Turbopuffer](#turbopuffer)。这些服务会为你的可搜索行维护一个专用索引，而 Laravel 会在你的模型发生变化时保持该索引[同步](#keeping-the-index-in-sync)。你的模型定义和搜索查询在不同引擎之间保持完全一致。

<a id="configuration" name="configuration"></a>
## 配置

搜索是一个可选的 Cargo 特性。请在应用的 `Cargo.toml` 中为 `laravel-rust` 启用 `search`：

```toml
[dependencies]
laravel-rust = { version = "1", features = ["database-postgres", "search"] }
```

Laravel 会从环境变量中读取你的搜索设置。默认配置适用于大多数应用：

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `SEARCH_ENGINE` | `database` | 选择搜索引擎：`database`、`meilisearch`、`typesense`、`turbopuffer` 或 `discard`。 |
| `SEARCH_QUEUE` | `false` | 在[队列任务](#queueing-syncs)中执行索引同步，而不是在请求期间执行。 |
| `SEARCH_PREFIX` | 无前缀 | 在每个索引名称和同步锁键前添加文本（例如 `staging_`），使共享同一搜索服务或缓存的应用不会发生冲突。 |

<a id="search-engines" name="search-engines"></a>
### 搜索引擎

`database` 引擎直接搜索 PostgreSQL、MySQL、MariaDB 和 SQLite，无需任何额外的环境变量。当你希望禁用索引和搜索时——例如在共享生产环境数据库的预发布（staging）服务器上——可以设置 `SEARCH_ENGINE=discard`。`discard` 引擎不会存储任何内容、不会查找到任何内容，也永远不会调用你的[嵌入器](#embedding-your-models)。

要使用专用的搜索服务，请在 `.env` 文件中设置 `SEARCH_ENGINE` 以及该服务的凭据。

<a id="meilisearch" name="meilisearch"></a>
#### Meilisearch

[Meilisearch](https://www.meilisearch.com) 是一个开源搜索引擎，你可以自行托管或运行在 Meilisearch Cloud 上。设置 `SEARCH_ENGINE`、服务器 URL 以及主密钥或 API 密钥：

```ini
SEARCH_ENGINE=meilisearch
MEILISEARCH_HOST=http://127.0.0.1:7700
MEILISEARCH_KEY=masterKey
```

`MEILISEARCH_HOST` 默认为 `http://localhost:7700`。对于在未设置主密钥的情况下启动的本地服务器，你可以不设置 `MEILISEARCH_KEY`。

<a id="typesense" name="typesense"></a>
#### Typesense

[Typesense](https://typesense.org) 是一个开源搜索引擎，你可以自行托管或运行在 Typesense Cloud 上。设置 `SEARCH_ENGINE` 以及服务器的主机、端口、协议和 API 密钥：

```ini
SEARCH_ENGINE=typesense
TYPESENSE_HOST=localhost
TYPESENSE_PORT=8108
TYPESENSE_PROTOCOL=http
TYPESENSE_API_KEY=xyz
```

`TYPESENSE_HOST` 默认为 `localhost`，`TYPESENSE_PORT` 默认为 `8108`，`TYPESENSE_PROTOCOL` 默认为 `http`。

<a id="turbopuffer" name="turbopuffer"></a>
#### Turbopuffer

[Turbopuffer](https://turbopuffer.com) 是一个构建在对象存储之上的托管搜索引擎。设置 `SEARCH_ENGINE`、你的 API 密钥，以及区域（如果与默认的 `gcp-us-central1` 不同）：

```ini
SEARCH_ENGINE=turbopuffer
TURBOPUFFER_API_KEY=your-api-key
TURBOPUFFER_REGION=gcp-us-central1
```

<a id="creating-indexes" name="creating-indexes"></a>
### 创建索引

专用搜索引擎会跟踪根据你的[字段标记](#marking-fields)派生的索引设置，例如哪些字段可搜索、可过滤和可排序。运行 `search:index` 来创建缺失的索引并推送这些设置：

```shell
laravel search:index
```

是否需要提前运行 `search:index` 取决于所使用的引擎：

- **Meilisearch** 在过滤、排序或使用嵌入器之前必须运行 `search:index`，因为在这些设置被推送之前，Meilisearch 会拒绝过滤和排序操作。Laravel 会等待设置更新完成，以确保部署后紧接着执行的搜索就能使用这些设置。
- **Typesense** 会在首次写入时自动创建缺失的集合，因此你只需要在向现有集合添加新的已标记字段时运行 `search:index`。
- **Turbopuffer** 会在每次写入时自动创建命名空间并应用你的 Schema，因此你可以立即开始写入文档，而无需先运行 `search:index`（运行它会在下一次写入前预先推送 Schema 变更）。
- **`database` 和 `discard`** 不维护单独的索引，因此 `search:index` 和 `search:delete-index` 会报告无需执行任何操作。

Typesense 和 Turbopuffer 都无法更改现有字段的类型，因此在修改已标记字段的 Rust 类型后，请运行 `search:delete-index`、`search:index` 和 `search:import` 来重建索引。当没有任何变更时再次运行 `search:index` 也是安全的，因此你仍然可以在部署脚本中将它放在 `search:import` 之前。

要创建或更新单个模型的索引，请传入其结构体名称或索引名称（无论是否带 `SEARCH_PREFIX` 均可，因此当存在 `staging_` 前缀时，`staging_posts` 和 `posts` 都能匹配到 `Post`）：

```shell
laravel search:index Post
```

搜索尚未存在的索引会返回空结果（对于 `raw` 则返回 `null`）而不是报错，因此页面在首次导入前仍可正常工作。如果新服务器上的搜索完全找不到任何结果，请检查 `SEARCH_PREFIX` 是否与创建索引时使用的前缀一致。

要删除索引及其所有文档和设置——例如在使用 `searchable(index = "..")` 重命名索引后——请传入模型名称或索引名称来运行 `search:delete-index`。除非名称已经以 `SEARCH_PREFIX` 开头，否则会自动添加该前缀：

```shell
laravel search:delete-index Post
laravel search:delete-index old_posts
```

当索引不存在时，该命令会提示没有可删除的内容但仍然会成功退出；这在每个引擎和任何名称下都成立，因此用于删除旧索引的部署脚本可以重复运行。

<a id="making-models-searchable" name="making-models-searchable"></a>
## 使模型可搜索

要使模型可搜索，请在其 `#[model(..)]` 属性中添加 `searchable`，使用 `#[search]` 标记搜索需要读取的字段，并实现 `Searchable`。`Searchable` 上的每个方法都有默认实现，因此一个空块就足够开始使用：

```rust
// src/models/post.rs
use laravel::model::model;
use laravel::search::Searchable;

#[model(searchable)]
pub struct Post {
    pub id: i64,
    #[search]
    pub title: String,
    #[search(filterable)]
    pub published: bool,
}

impl Searchable for Post {}
```

<a id="marking-fields" name="marking-fields"></a>
### 标记字段

搜索只会读取你标记的字段，因此像 `stripe_customer_id` 这样未标记的列不会进入你的索引。单独的 `#[search]` 会将字段标记为可搜索文本。若要在支持字段权重的引擎上让某个文本字段的匹配排名高于另一个字段，请传入 `weight`：

```rust
use laravel::model::model;
use laravel::search::Searchable;

#[model(searchable)]
pub struct Post {
    pub id: i64,
    #[search(weight = 3)]
    pub title: String,
    #[search]
    pub body: String,
}

impl Searchable for Post {}
```

过滤和排序同样需要标记，因为搜索只能对索引跟踪的字段进行过滤或排序。将字段标记为 `filterable` 即可在搜索查询中对其进行过滤，标记为 `sortable` 即可用于排序。单个字段可以同时带有这两种标记：

```rust
#[search(filterable, sortable)]
pub created_at: Timestamp,
```

文本字段也可以同时是可过滤或可排序的。当一个字段既要匹配搜索词，又要允许过滤时——例如读者既可以通过输入搜索，也可以从下拉菜单中选择的分类——请在 `filterable` 或 `sortable` 旁边写上 `text`：

```rust
#[search(text, filterable)]
pub category: String,
```

每个字段标记都控制着索引如何处理该字段：

| 标记 | 用途 |
| --- | --- |
| `#[search]` 或 `#[search(text)]` | 将字段标记为可搜索文本。 |
| `#[search(weight = 3)]` | 在支持权重的引擎上，使该文本字段的匹配排名高于权重较低的字段。 |
| `#[search(filterable)]` | 使该字段可用于搜索过滤。 |
| `#[search(sortable)]` | 使该字段可用于对搜索结果排序。 |

文本标记适用于 `String` 字段，而 `filterable` 和 `sortable` 适用于任何标量列。模型的主键始终会被索引，无需标记即可用于过滤或排序。主键不能标记为文本搜索；如果查询词可能是一个 ID，请改为在处理器中按主键查找该行。

<a id="engine-specific-behavior" name="engine-specific-behavior"></a>
### 引擎特定行为

虽然你的模型定义和搜索查询在不同引擎之间保持一致，但每个引擎在匹配文本、索引字段和排序结果方面都有各自的优缺点和细微差异。在选择或切换引擎时，请牢记以下细节。

<a id="database-engine" name="database-engine"></a>
#### Database

在 `database` 引擎上，单独的 `#[search]` 会执行不区分大小写的子串 `LIKE` 匹配（`%terms%`），且 `weight` 会被忽略。为了在数据库查询中获得更好的性能或更严格的匹配，你可以使用另外两种文本标记：

- `#[search(prefix)]` 执行前缀 `LIKE` 匹配（`terms%`），可以利用标准索引，适合电子邮件地址或 slug 等字段。
- `#[search(full_text)]` 执行按相关性排序的基于词的全文搜索，适合个人简介或文章正文等长文本。

```rust
use laravel::model::model;
use laravel::search::Searchable;

#[model(searchable)]
pub struct User {
    pub id: i64,
    #[search]
    pub name: String,
    #[search(prefix)]
    pub email: String,
    #[search(full_text)]
    pub bio: String,
}

impl Searchable for User {}
```

专用引擎会将 `prefix` 和 `full_text` 视为与 `#[search]` 相同，因为它们已经会自动处理分词、前缀匹配和全文索引。

在 PostgreSQL、MySQL 和 MariaDB 上，`full_text` 字段需要有全文索引。请在数据表的数据库迁移中使用 [`table.full_text`](/rust/docs/0.x/schema#creating-indexes) 创建它：

```rust
table.text("body");
table.full_text(["body"]);
```

<a id="meilisearch-and-typesense" name="meilisearch-and-typesense"></a>
#### Meilisearch 与 Typesense

Meilisearch 和 Typesense 匹配的是整词以及带拼写容错的词前缀，而不是任意子串，因此 `onara` 不会匹配 "Editorial Carbonara"，而 `otw` 可以匹配 "Taylor Otwell"。

在 Typesense 上，主键以文本形式存储，因此搜索无法按主键排序，也无法使用 `lt`、`le`、`gt` 或 `ge` 对其过滤（仅支持 `eq`、`ne`、`is_in` 和 `is_not_in`）。

<a id="turbopuffer-engine" name="turbopuffer-engine"></a>
#### Turbopuffer

Turbopuffer 匹配整词，并将搜索词的最后一个词视为前缀。Turbopuffer 不支持对包含搜索词的查询进行排序，因此除非搜索词为空白，否则 `order_by`、`latest` 和 `oldest` 在该引擎上会失败。

<a id="naming-the-index" name="naming-the-index"></a>
### 命名索引

默认情况下，每个可搜索模型的索引以其数据表名命名，并在前面加上 `SEARCH_PREFIX`。在 `database` 引擎上，索引就是数据表本身。如果你想使用不同的索引名称——例如当两个模型共享同一张数据表时——请向 `searchable` 传入 `index`：

```rust
#[model(searchable(index = "articles"))]
pub struct Post {
    // ...
}
```

<a id="choosing-which-rows-are-searchable" name="choosing-which-rows-are-searchable"></a>
### 选择可搜索的数据行

默认情况下，模型数据表中的每一行都是可搜索的。当只有部分行应当出现在搜索结果中时——例如只包含已发布的文章而绝不包含草稿——请在 `Searchable` 上实现 `indexed`。它会接收该模型的查询并对其进行收窄。每一次搜索、同步和导入都会从它返回的查询开始：

```rust
use laravel::db::Builder;
use laravel::search::Searchable;

impl Searchable for Post {
    fn indexed(query: Builder<Self>) -> Builder<Self> {
        query.filter(Post::published.eq(true))
    }
}
```

由于 `indexed` 使用的是普通模型查询，因此它支持任何条件，包括关联关系条件和通过 `with` 进行的预加载。例如，论坛可能只让至少有一条回复的帖子主题可被搜索。关联关系的 `exists` 条件来自 `Relation` Trait，因此请在模型文件中导入它：

```rust
use laravel::db::Builder;
use laravel::model::Relation;
use laravel::search::Searchable;

impl Searchable for Post {
    fn indexed(query: Builder<Self>) -> Builder<Self> {
        query.filter(Post::comments.exists())
    }
}
```

<a id="searching" name="searching"></a>
## 搜索

在模型的 `#[model(searchable)]` 属性中添加 `searchable` 会为该模型提供 `search` 方法。将搜索词传给 `Post::search` 并调用 `get` 即可获取匹配的模型，默认按相关性排序。例如，下面这个处理器使用 [`#[laravel::query]`](/rust/docs/0.x/requests#query-string-input) 结构体读取 `q` 查询参数，并将匹配的文章作为 JSON 返回：

```rust
use laravel::prelude::*;

use crate::models::Post;

#[laravel::query]
pub struct PostSearch {
    #[default]
    q: String,
}

pub async fn index(
    Query(search): Query<PostSearch>,
) -> laravel::Result<Json<Vec<Post>>> {
    let posts = Post::search(&search.q).get().await?;

    Ok(Json(posts))
}
```

除了 `get` 之外，你还可以只获取最佳匹配项、限制结果数量，或在不加载模型的情况下只获取匹配的主键：

```rust
let post = Post::search("rust").first().await?;

let posts = Post::search("rust").limit(5).get().await?;

let ids = Post::search("rust").keys().await?;
```

`first` 返回 `Option<Post>`，当没有匹配行时为 `None`。

`Post::search` 返回一个 `laravel::search::Query<Post>`。如果多个处理器都在搜索中添加相同的过滤条件——例如公开搜索页面和管理后台页面都只搜索已发布的文章——你可以编写一个接收并返回该类型的函数：

```rust
use laravel::search::Query;

use crate::models::Post;

fn published(search: Query<Post>) -> Query<Post> {
    search.filter(Post::published.eq(true))
}
```
<a id="filtering-and-ordering" name="filtering-and-ordering"></a>
### 过滤与排序

搜索支持与模型查询相同的过滤条件。例如，博客的搜索框可以将结果限制为已发布的文章：

```rust
let posts = Post::search(terms)
    .filter(Post::published.eq(true))
    .get()
    .await?;
```

默认情况下，结果按相关性排序。如果你的搜索页面允许用户覆盖相关性排序（例如，按最新优先排序匹配的文章，或按价格排序商品），可以调用 `order_by`、`latest` 或 `oldest`：

```rust
let posts = Post::search(terms)
    .filter(Post::published.eq(true))
    .latest(Post::created_at)
    .get()
    .await?;
```

某些过滤条件仅在读者需要时才会应用，例如从搜索框旁边的下拉菜单中选择的分类。无需分多步构建搜索，你可以直接将可选值传递给 `when_some`。Laravel 仅在值为 `Some` 时应用该过滤条件，并将内部值传递给它。如果 `Post` 拥有标记为 `#[search(filterable)]` 的 `category` 字段，处理器可以仅在请求包含 `category` 查询参数时对其进行过滤：

```rust
use laravel::prelude::*;

use crate::models::Post;

#[laravel::query]
pub struct PostSearch {
    #[default]
    q: String,
    category: Option<String>,
}

pub async fn index(
    Query(search): Query<PostSearch>,
) -> laravel::Result<Json<Vec<Post>>> {
    let posts = Post::search(&search.q)
        .when_some(search.category, |query, category| {
            query.filter(Post::category.eq(category))
        })
        .get()
        .await?;

    Ok(Json(posts))
}
```

`when` 对 `bool` 具有相同的作用，例如 `.when(only_published, |search| search.filter(Post::published.eq(true)))`。

每个 `filter` 会使用 `eq`、`ne`、`lt`、`le`、`gt` 或 `ge` 将单个字段与一个值进行比较，或者使用 `is_in` 或 `is_not_in` 与一组值进行比较。每个匹配项都必须满足你添加的所有过滤条件。若要匹配单个字段的多个值中的任意一个（例如属于两个分类之一的文章），请使用 `is_in`：

```rust
let posts = Post::search(terms)
    .filter(Post::published.eq(true))
    .filter(Post::category.is_in(["go", "rust"]))
    .get()
    .await?;
```

过滤必须针对标记为 `filterable` 的字段或模型的主键，排序必须针对标记为 `sortable` 的字段或模型的主键。

搜索查询不支持复合条件（`&`、`|`、`!`）以及仅限 SQL 的条件（`like`、关联关系 `has`、`db::raw!`）。请改为将仅限 SQL 的约束放在 [`indexed`](#choosing-which-rows-are-searchable) 中。

<a id="loading-relationships" name="loading-relationships"></a>
### 加载关联关系

当你的结果需要关联模型时（例如每篇文章的作者），可以调用 `with`。它会像模型查询的 `with` 一样，将[关联关系预加载](/rust/docs/0.x/model-relationships#eager-loading)到返回的模型上：

```rust
let posts = Post::search(terms)
    .with(Post::author)
    .get()
    .await?;
```

若要在每次搜索该模型时都预加载关联关系，请在 [`indexed`](#choosing-which-rows-are-searchable) 内部调用 `with`。

<a id="pagination" name="pagination"></a>
### 分页

若要对搜索结果进行分页，请调用 `paginate` 或 `simple_paginate`。两者都会返回与模型查询相同的[分页器](/rust/docs/0.x/pagination)，并且它们的分页链接会保留请求的完整查询字符串，因此 `/posts?q=rust` 的第 2 页会链接到 `/posts?q=rust&page=2`：

```rust
use laravel::pagination::Paginator;
use laravel::prelude::*;

use crate::models::Post;

#[laravel::query]
pub struct PostSearch {
    #[default]
    q: String,
}

pub async fn index(
    Query(search): Query<PostSearch>,
) -> laravel::Result<Json<Paginator<Post>>> {
    let posts = Post::search(&search.q)
        .filter(Post::published.eq(true))
        .paginate(15)
        .await?;

    Ok(Json(posts))
}
```

`paginate` 会统计每一行匹配的数据，以便显示总页数。如果你只需要上一页和下一页链接，请调用 `simple_paginate` 以跳过计数。

<a id="engine-options" name="engine-options"></a>
### 引擎选项

每个搜索服务都提供了 Laravel 未封装的设置，例如 Meilisearch 的 `matchingStrategy` 或 Typesense 的 `num_typos`。将它们作为 JSON 传递给 `options`，Laravel 会将其合并到发出的请求中。`database` 引擎不会发送请求，因此在其中使用 `options` 或 `raw` 进行搜索将会失败：

```rust
use serde_json::json;

let posts = Post::search(terms)
    .options(json!({ "matchingStrategy": "all" }))
    .get()
    .await?;
```

当你需要引擎响应中除已加载模型之外的更多内容时（例如 Meilisearch 的高亮片段），请调用 `raw` 而非 `get`。它会以 `serde_json::Value` 的形式返回引擎的完整 JSON 响应。默认情况下，Laravel 仅向 Meilisearch 和 Typesense 请求每个文档的主键，因此当你希望在原始响应中获取额外字段时，请在 Meilisearch 上传递 `attributesToRetrieve`（或在 Typesense 上传递 `include_fields`）：

```rust
use serde_json::json;

let response = Post::search(terms)
    .options(json!({
        "attributesToRetrieve": ["id", "title"],
        "attributesToHighlight": ["title"],
    }))
    .raw()
    .await?;

if let Some(hits) = response["hits"].as_array() {
    for hit in hits {
        let id = hit["id"].as_i64();
        let highlighted = hit["_formatted"]["title"].as_str();
        // ...
    }
}
```

任何与 Laravel 发送的参数同名的选项都会替换 Laravel 的值。例如，传递 Meilisearch 的 `filter` 会替换 Laravel 生成的过滤条件，而传递 `limit` 会覆盖 Laravel 的分页大小。

传递原生过滤选项也是你在不同字段之间表达 `OR` 条件的方式。因为它会替换 Laravel 构建的所有过滤条件（包括诸如 `team_id` 之类的租户过滤条件），所以请在表达式中包含所有必需的条件。例如，在 Meilisearch 上，当 `team_id`、`shared` 和 `user_id` 均标记为 `filterable` 时：

```rust
let filter = format!(
    "team_id = {} AND (shared = true OR user_id = {})",
    user.team_id, user.id
);

let posts = Post::search(terms)
    .options(json!({ "filter": filter }))
    .get()
    .await?;
```

<a id="semantic-search" name="semantic-search"></a>
## 语义搜索

文本搜索可以找到包含读者输入词汇的文章，但读者常常会用不同的措辞描述他们想要的内容。输入“pasta recipes”的人想找的可能是你标题为“How I make carbonara”的文章，即使其中根本没有用到“pasta”这个词。

语义搜索通过含义来匹配文章。嵌入模型（embedding model）会将每篇文章的文本转换为向量嵌入（embedding），即一组使含义相近的文本彼此靠近的数字列表，而每次搜索都会将读者的搜索词与存储的向量嵌入进行比较。

<a id="embedding-your-models" name="embedding-your-models"></a>
### 为模型生成向量嵌入

若要使模型支持按含义搜索，请在 `#[model(..)]` 中声明其向量嵌入及嵌入模型生成的维度数，例如 OpenAI `text-embedding-3-small` 的 1,536 维：

```rust
use laravel::model::model;
use laravel::search::Searchable;

#[model(searchable(embedding(dimensions = 1536)))]
pub struct Post {
    pub id: i64,
    #[search(weight = 3)]
    pub title: String,
    #[search(full_text)]
    pub body: String,
}

impl Searchable for Post {}
```

Laravel 如何存储这些向量取决于你的搜索引擎：

- **Meilisearch、Typesense 和 Turbopuffer** 会将每个模型的向量嵌入与其他字段一起直接存储在搜索索引中，因此你的数据库表不需要 `embedding` 列。在添加 `embedding(...)` 后，请运行 `search:index`（在 Meilisearch 和 Typesense 上）以使索引包含该向量字段，然后运行 [`search:import`](#importing-and-flushing) 为现有数据行生成向量嵌入。
- **`database`** 会将每个模型的向量嵌入存储在模型表上一个名为 `embedding` 的向量列中（支持带有 pgvector 的 PostgreSQL 以及 MariaDB 11.7+）。

<a id="storing-embeddings-in-your-database" name="storing-embeddings-in-your-database"></a>
#### 在数据库中存储向量嵌入

如果你使用的是 `database` 引擎，请在数据库迁移中添加一个具有相同维度数的可空 `embedding` 向量列。你的模型结构体不需要为其定义字段：

```rust
table.vector("embedding", 1536).nullable();
```

在 PostgreSQL 上，你可以链式调用 `.index()` 来添加 HNSW 向量索引，从而加快大型表上的语义搜索速度。要了解更多信息，请查阅[结构构造器指南中关于向量列的部分](/rust/docs/0.x/schema#vector-columns)：

```rust
table.vector("embedding", 1536).nullable().index();
```

<a id="registering-an-embedder" name="registering-an-embedder"></a>
#### 注册嵌入器

Laravel 本身不会调用嵌入服务提供商，因此请在 `src/app.rs` 中使用 `app.search().embed_with` 注册一个嵌入器函数。你的嵌入器接收一个 `Vec<String>`，并按相同顺序为每个输入文本返回一个 `laravel::db::Vector`：

```rust
// src/app.rs
use laravel::db::Vector;

Application::configure()
    .with_services(|app| {
        app.search().embed_with(|texts: Vec<String>| async move {
            // Generate embeddings with OpenAI or another provider...
            Ok(Vec::<Vector>::new())
        });
    })
    // ...
```

注册完成后，每当 Laravel [同步](#keeping-the-index-in-sync)模型时都会为其生成向量嵌入（每次调用最多 100 行）。在 `database` 引擎上，Laravel 仍会在 `create!` 之后以及更新标记字段之后为模型生成向量嵌入，并将向量保存到 `embedding` 列中，而不会触发另一次同步。若要为已存在的数据行生成向量嵌入，请运行 [`search:import`](#importing-and-flushing)。

<a id="customizing-the-embedded-text" name="customizing-the-embedded-text"></a>
#### 自定义嵌入文本

默认情况下，Laravel 会对所有标记为可搜索的非空文本字段（`#[search]`、`prefix`、`full_text` 或 `weight`）进行向量嵌入，并使用空行连接。未标记的列永远不会被嵌入或发送到索引。

若要自定义要嵌入的文本（例如，当正文超过模型的 token 限制时仅嵌入标题），请实现 `embedding_input`。由于 Laravel 无法判断 `embedding_input` 读取了哪些列，除非你同时覆盖 [`needs_reindex`](#keeping-the-index-in-sync)，否则返回 `Some` 会在每次更新时触发同步：

```rust
use laravel::search::Searchable;

impl Searchable for Post {
    fn embedding_input(&self) -> Option<String> {
        Some(self.title.clone())
    }
}
```

当要嵌入的文本为空白时，Laravel 会跳过调用你的嵌入器，并清除模型已存储的向量嵌入。

<a id="searching-by-meaning" name="searching-by-meaning"></a>
### 按含义搜索

调用 `semantic` 可以根据文章存储的向量嵌入与读者搜索词的向量嵌入之间的接近程度对文章进行排序，最相似的排在最前面。Laravel 会在运行搜索时为搜索词生成向量嵌入，而不会直接匹配文章文本，因此“pasta recipes”能够找到关于 carbonara 的文章：

```rust
let posts = Post::search("pasta recipes")
    .semantic()
    .limit(10)
    .get()
    .await?;
```

接近程度通过余弦相似度来衡量，其中 1 表示含义完全相同，对于不相关的文本，该值趋近于 0。在 `database` 引擎上，语义搜索默认保留相似度至少为 `0.4` 的文章。Meilisearch、Typesense 和 Turbopuffer 会按相似度对每篇文章进行排序，不设阈值截断。传递 `min_similarity` 可以自行设置阈值：

```rust
let posts = Post::search(terms)
    .semantic()
    .min_similarity(0.5)
    .paginate(15)
    .await?;
```

在 Meilisearch 上，`min_similarity` 是 Meilisearch 排序分数的阈值，而不是余弦相似度的阈值，在那里含义不相关的文章得分约为 0.5。Turbopuffer 没有相似度截断功能，因此在其中使用 `min_similarity` 会失败。

由于不同的嵌入模型对余弦相似度分数的分布各不相同，你可能需要针对自己的数据测试几个示例查询，并在开始出现不相关结果的临界点提高阈值，以此来调整 `min_similarity`。

过滤、`with`、`limit` 和分页的用法与文本搜索中相同。由于排序由相似度决定，在语义搜索中使用 `order_by`、`latest` 或 `oldest` 会失败并返回指出该冲突的错误。带有空白搜索词的语义搜索或混合搜索同样会失败，因为没有可供比较的含义，因此当搜索框为空时请回退到文本搜索。

<a id="hybrid-search" name="hybrid-search"></a>
### 混合搜索

语义搜索可能会遗漏包含精确关键词或产品代码的文章，而文本搜索则会遗漏用不同措辞表达相同想法的文章。调用 `hybrid` 可以将两者结合起来，合并文本排序和语义排序，使在两方面得分都高的文章排在最前面：

```rust
let posts = Post::search(terms).hybrid().paginate(15).await?;
```

文本排序和语义排序默认具有相同的权重（`1.0` 和 `1.0`）。若要强调其中某一方面，请调用 `weights` 并依次传入文本权重和语义权重。这些数字是相对的：传入 `1.0` 和 `2.0` 会赋予语义含义两倍于文本匹配的影响力，这在读者很少能猜中你精确术语的帮助中心里非常有效：

```rust
let posts = Post::search(terms)
    .hybrid()
    .weights(1.0, 2.0)
    .paginate(15)
    .await?;
```

`min_similarity` 用于设置混合搜索中语义部分的最低相似度，因此既不匹配读者用词也不匹配其含义的文章绝不会出现。

每个引擎都会以各自的方式合并这两种排序，因此同一搜索在不同引擎上对文章的排序可能会有所不同。

<a id="letting-the-engine-embed" name="letting-the-engine-embed"></a>
### 由引擎生成向量嵌入

如果你不希望从应用程序中调用嵌入服务提供商，Meilisearch、Typesense 和 Turbopuffer 可以自行生成文档和搜索词的向量嵌入。你的模型只需要标准的 `#[model(searchable)]` 属性和文本标记，无需 `embedding(...)` 声明，也无需 `embed_with` 回调：

```rust
use laravel::model::model;
use laravel::search::Searchable;

#[model(searchable)]
pub struct Post {
    pub id: i64,
    #[search(weight = 3)]
    pub title: String,
    #[search]
    pub body: String,
}

impl Searchable for Post {}
```

使用以下示例之一为你所选的引擎配置好嵌入环境变量后，`semantic()` 和 `hybrid()` 即可自动工作。

<a id="typesense-embeddings" name="typesense-embeddings"></a>
#### Typesense

将 `TYPESENSE_EMBEDDING_MODEL` 设置为 Typesense 支持的模型，例如其内置的 `ts/all-MiniLM-L12-v2`，然后运行 `laravel search:index`。该命令会添加一个 `embedding` 字段，由 Typesense 根据你模型的文本字段进行计算：

```ini
TYPESENSE_EMBEDDING_MODEL=ts/all-MiniLM-L12-v2
```

<a id="turbopuffer-embeddings" name="turbopuffer-embeddings"></a>
#### Turbopuffer

将 `TURBOPUFFER_EMBEDDING_MODEL` 设置为你所在区域可用的 [Turbopuffer 嵌入模型](https://turbopuffer.com/docs/embedding)之一。Laravel 会将每篇文章的文本字段用空行连接并写入 `embedding_input` 属性，由 Turbopuffer 对其进行向量嵌入：

```ini
TURBOPUFFER_EMBEDDING_MODEL=openai/text-embedding-3-small
```

由于 Turbopuffer 按嵌入的 token 数量计费，请运行一次 `laravel search:import` 为现有数据行生成向量嵌入，而不要在每次部署时都运行。如果在你设置 `TURBOPUFFER_EMBEDDING_MODEL` 之前该命名空间中已经包含文档，请依次使用 `search:delete-index`、`search:index` 和 `search:import` 重建该命名空间。

<a id="meilisearch-embeddings" name="meilisearch-embeddings"></a>
#### Meilisearch

对于由 Meilisearch 自行运行的模型，请将 `MEILISEARCH_EMBEDDING_SOURCE` 设置为 `huggingFace`，或者设置为 `openAi`，并在 `MEILISEARCH_EMBEDDING_MODEL` 中指定模型名称。使用 OpenAI 模型还需要配置 `MEILISEARCH_EMBEDDING_API_KEY`：

```ini
MEILISEARCH_EMBEDDING_SOURCE=huggingFace
MEILISEARCH_EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
```

```ini
MEILISEARCH_EMBEDDING_SOURCE=openAi
MEILISEARCH_EMBEDDING_MODEL=text-embedding-3-small
MEILISEARCH_EMBEDDING_API_KEY=sk-...
```

由于 Meilisearch 会将嵌入器配置保存在每个索引的设置中，请运行 `laravel search:index`（即使是在尚无数据的新应用程序中），以在你的可搜索索引上注册该嵌入器。Meilisearch 会对每个模型中用空行连接的已标记文本字段的前 400 个字节生成向量嵌入。

如果你之后更改了来源、模型或已标记的文本字段（或取消设置 `MEILISEARCH_EMBEDDING_SOURCE`），请再次运行 `laravel search:index` 以更新或移除该嵌入器。

如果你更倾向于自己在每个索引的设置中配置嵌入器（例如按照 [Meilisearch 的 AI 驱动搜索指南](https://www.meilisearch.com/docs/capabilities/hybrid_search/getting_started)所述配置带有自定义 `documentTemplate` 的嵌入器），请改为将 `MEILISEARCH_EMBEDDER` 设置为它的名称。随后 Laravel 会使用该嵌入器进行搜索，而不会修改其设置：

```ini
MEILISEARCH_EMBEDDER=posts
```

<a id="keeping-the-index-in-sync" name="keeping-the-index-in-sync"></a>
## 保持索引同步

每当你的应用程序在可搜索模型上调用 `create!`、`update!`、`delete` 或 `destroy` 时，Laravel 都会在该写入操作的[数据库事务](/rust/docs/0.x/database#transactions)提交后同步该行。如果事务回滚，则不会进行任何同步。

Typesense 和 Turbopuffer 会在同步写入返回后立即生效。Meilisearch 会在后台异步应用写入操作，因此新建或更新的文章在写入完成后可能需要片刻才会出现在搜索结果中。

每次同步都会通过 [`indexed`](#choosing-which-rows-are-searchable) 重新读取该行。如果 `indexed` 仍然返回该行，Laravel 会将其已标记的字段发送到索引。如果没有返回（例如文章被取消发布或删除时），Laravel 会将该行从索引中移除。

更新操作仅在更改了已标记字段或主键时才会同步，因此更新未标记的列（例如浏览量计数）会跳过同步。定义了 `indexed` 或 `embedding_input` 的模型会在每次更新时进行同步，因为 Laravel 无法判断这些方法检查了哪些列。若要改为控制哪些列的更改会触发同步，请覆盖 `needs_reindex`：

```rust
use laravel::model::Changes;
use laravel::search::Searchable;

impl Searchable for Post {
    fn needs_reindex(&self, changes: &Changes<Self>) -> bool {
        changes.has(Post::title) || changes.has(Post::author_id)
    }
}
```

如果在同步期间搜索引擎发生故障（例如搜索服务无法访问），数据库写入仍然会成功，因为该行已经保存。Laravel 不会让写入失败，而是会连同模型名称和键一起[报告](/rust/docs/0.x/errors#reporting-errors)该同步错误，并且 `create!`、`update!`、`delete` 或外围事务会照常返回。若要在短暂中断期间自动重试，请启用[队列同步](#queueing-syncs)。服务恢复后，请将受影响的行传递给 `search::sync` 或运行 `search:import` 以重新同步该表。由于你是直接调用 `search::sync`，它会将同步错误返回给调用方。

`database` 引擎直接查询数据表，没有单独的索引需要同步，[声明了向量嵌入](#embedding-your-models)的模型的向量嵌入除外。
<a id="queueing-syncs" name="queueing-syncs"></a>
### 队列化同步

默认情况下，Laravel 会在模型写入返回之前同步索引。在生产环境中，请设置 `SEARCH_QUEUE=true`，以便同步在你的[队列](/rust/docs/0.x/queues)上运行，从而避免较慢的搜索服务延迟 Web 请求：

```ini
SEARCH_QUEUE=true
```

当编辑在一分钟内多次保存一篇文章时，索引只需要最终版本。Laravel 会对单行同步进行[防抖](/rust/docs/0.x/queues#debounced-jobs)处理，使任务在运行前等待 5 秒以观察是否有后续编辑（最长不超过 1 分钟）。如果搜索服务暂时不可用，队列中的同步任务会按 1 秒、5 秒和 30 秒的退避时间最多重试 10 次，之后才会移入失败任务表，并附带指明模型和键名的错误信息（例如 ``syncing `Post` 42: ...``）。

每次单行同步还会在你的默认[缓存](/rust/docs/0.x/cache)存储中对该行获取锁，以防止较旧且较慢的同步覆盖较新的同步。如果队列中的同步任务发现该行已被锁定，它会重新放回队列等待 1 秒，这也计入其 10 次尝试次数之一。由于防抖和行锁都存储在缓存中，在生产环境中请使用诸如 `database` 或 `redis` 等共享缓存存储。

要调整防抖窗口，请创建 `src/config/search.rs` [配置文件](/rust/docs/0.x/configuration#config-files)并在 `src/config/mod.rs` 中注册它：

```rust
// src/config/search.rs
use laravel::config::search::Search;
use laravel::config::{self, Env};
use laravel::time::ToSpan;

#[config::section]
fn search(env: &Env) -> Search {
    Search {
        debounce_for: 10.seconds().into(),
        max_wait: 2.minutes().into(),
        ..Search::from_env(env)
    }
}
```

<a id="writes-that-skip-model-events" name="writes-that-skip-model-events"></a>
### 跳过模型事件的写入操作

诸如 `Post::query().filter(..).update()`、`insert` 和 `upsert` 等批量查询操作不会派发[模型事件](/rust/docs/0.x/models#events)，因此 Laravel 不会自动同步它们。在执行批量写入后，将同一个查询传递给 `search::sync`：

```rust
use laravel::search;

Post::query()
    .filter(Post::author_id.eq(author.id))
    .update()
    .published(false)
    .await?;

search::sync(Post::query().filter(Post::author_id.eq(author.id))).await?;
```

`search::sync` 接受一个模型查询、单个模型（例如 `&post`）或模型列表。它会提取它们的主键，以每 500 行为一批通过 [`indexed`](#choosing-which-rows-are-searchable) 重新查询数据库，更新或插入（upsert）仍然匹配的行，并移除不再存在或不再匹配 `indexed` 的所有键。当 `SEARCH_QUEUE=true` 时，它会每 500 行派发一个队列任务，且不进行防抖。

如果你已经拥有要移除记录的 ID，`Post::destroy(ids).await?` 会删除它们并自动同步索引。对于基于查询的批量删除，`search::sync` 无法看到已被删除的行，因此请先加载这些文章，执行删除操作，然后将它们传递给 `search::sync` 以从索引中移除：

```rust
use laravel::search;

let posts = Post::query().filter(Post::author_id.eq(author.id));
let deleted = posts.get().await?;

posts.delete().await?;

search::sync(&deleted).await?;
```

<a id="pausing-syncing" name="pausing-syncing"></a>
### 暂停同步

当你需要写入大量行而无需逐行同步时（例如在随后会导入整张表的数据填充器中），请将写入操作包裹在 `search::without_syncing` 中：

```rust
use laravel::search;

search::without_syncing(async || {
    // Create the posts...
    Ok(())
})
.await?;
```

在 `without_syncing` 内部，其他模型事件监听器仍会继续运行。在闭包内显式调用 `search::sync` 仍然会同步你传递给它的行。在[数据库事务](/rust/docs/0.x/database#transactions)内部执行的写入操作，即使在事务提交后也不会同步，无论 `without_syncing` 是包裹在事务外部还是运行在事务内部。

在暂停同步的数据填充器或使用批量 `insert` 插入行的数据填充器运行之后，请执行 `search:import`，以便索引包含新的文章：

```shell
laravel db:seed
laravel search:import Post
```

<a id="importing-and-flushing" name="importing-and-flushing"></a>
### 导入与清空

当你将现有模型设为可搜索或更改其标记（marks）时，请运行 `search:import`，以每 500 行为一批更新或插入（upsert）`indexed` 返回的每一行，从而就地更新现有文档。当 `SEARCH_QUEUE=true` 时，Laravel 会改为每 500 行向队列推送一个任务。请传入模型的结构体名称或索引名称（带或不带 `SEARCH_PREFIX` 均可）：

```shell
laravel search:import Post
```

要在导入前清除索引（例如，移除不再匹配 `indexed` 的过期文档），请传入 `--fresh`。要从模型的索引中移除所有文档而不重新导入，请运行 `search:flush`：

```shell
laravel search:import Post --fresh
laravel search:flush Post
```

对于[声明了向量嵌入（embeddings）](#embedding-your-models)的模型，`search:import` 还会为每一行重新生成向量嵌入（包括在 `database` 引擎上，它会填充 `embedding` 列）。在切换嵌入模型或更改模型所嵌入的文本后，请运行该命令。由于 Laravel 会以每批 100 行的形式调用你的嵌入服务提供商，导入大表可能需要一些时间。

<a id="custom-engines" name="custom-engines"></a>
## 自定义引擎

如果你想使用 Laravel 未内置的搜索服务（例如 Algolia），请为自己的类型实现 `search::Engine`。引擎会存储 Laravel 发送的文档，并以匹配行的键响应搜索请求。Laravel 会在调用引擎之前根据你的标记验证过滤条件和排序规则，然后根据返回的键加载模型：

```rust
use laravel::search::{Document, Engine, Hits, Index, Search};
use serde_json::Value;

pub struct Algolia {
    pub app_id: String,
}

impl Engine for Algolia {
    async fn upsert(
        &self,
        index: &Index,
        documents: &[Document],
    ) -> laravel::Result<()> {
        // Send the documents to Algolia...
        todo!()
    }

    async fn delete(&self, index: &Index, keys: &[Value]) -> laravel::Result<()> {
        // Remove the documents with these keys...
        todo!()
    }

    async fn search(&self, index: &Index, search: &Search) -> laravel::Result<Hits> {
        // Search Algolia and return the keys it finds...
        todo!()
    }

    async fn flush(&self, index: &Index) -> laravel::Result<()> {
        // Remove every document...
        todo!()
    }

    async fn sync_index(&self, index: &Index) -> laravel::Result<()> {
        // Create the index when it's missing, and send its settings...
        todo!()
    }

    async fn delete_index(&self, name: &str) -> laravel::Result<bool> {
        // Delete the index, returning whether it existed...
        todo!()
    }
}
```

接下来，在 `src/config/search.rs` 中使用 `EngineConfig::custom` 选择该引擎，并附加你的设置结构体：

```rust
// src/config/search.rs
use laravel::config::search::{EngineConfig, Search};
use laravel::config::{self, Env};

#[derive(Debug)]
pub struct AlgoliaSettings {
    pub app_id: String,
}

#[config::section]
fn search(env: &Env) -> Search {
    let settings = AlgoliaSettings {
        app_id: env.get("ALGOLIA_APP_ID").unwrap_or_default(),
    };

    Search {
        engine: EngineConfig::custom("algolia").settings(settings).into(),
        ..Search::from_env(env)
    }
}
```

最后，在 `src/app.rs` 中以相同的名称注册引擎工厂。Laravel 会在首次搜索或同步时调用该工厂，并通过 `definition.settings` 传入你的设置：

```rust
// src/app.rs
Application::configure()
    .with_services(|app| {
        app.search().extend("algolia", async |_app, definition| {
            let settings = definition.settings::<AlgoliaSettings>()?;

            Ok(Algolia {
                app_id: settings.app_id.clone(),
            })
        });
    })
```

扩展包也可以在其[服务提供者](/rust/docs/0.x/packages#service-providers)的 `register` 方法中注册自定义引擎。如果 `SEARCH_ENGINE` 指定的引擎名称没有任何代码注册，应用程序将启动失败并报告包含该名称的错误。

<a id="testing" name="testing"></a>
## 测试

大多数针对可搜索模型的测试都应在 `database` 引擎上运行。新应用在 `src/testing.rs` 中固定了 `SEARCH_ENGINE=database`，因此即使你的 `.env` 在开发时选择了 Meilisearch，你的测试仍会使用 `database` 引擎。`database` 引擎会直接搜索你的测试数据库，因此创建一篇文章并搜索它的测试不需要任何搜索服务，除了常规的[测试数据库](/rust/docs/0.x/testing#refreshing-the-database)外也无需额外设置：

```rust
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_search_page_finds_published_posts(
    app: Application,
) -> laravel::Result<()> {
    create!(Post { title: "Rust tips", published: true }).await?;
    create!(Post { title: "Rust drafts", published: false }).await?;

    app.get("/posts?q=rust")
        .await
        .assert_ok()
        .assert_json(json!({ "data": [{ "title": "Rust tips" }] }));

    Ok(())
}
```

[声明了向量嵌入](#embedding-your-models)的模型在每次同步时都会调用你的嵌入器（embedder），即使在 `database` 引擎上也是如此，因此这些测试会调用你的嵌入服务提供商。当测试不关心搜索功能时（例如测试文章编辑表单），请改在 `discard` 引擎上运行。`discard` 引擎不索引任何内容，不返回任何结果，也从不调用你的嵌入器。要为所有测试启用它，请更改 `src/testing.rs` 中的 `SEARCH_ENGINE` 覆盖设置：

```rust
// src/testing.rs
.with_envs([
    // ...
    ("SEARCH_ENGINE", "discard"),
])
```

<a id="testing-against-a-dedicated-engine" name="testing-against-a-dedicated-engine"></a>
#### 针对专用引擎进行测试

特定于引擎的行为（例如 Typesense 的拼写容错）只有在针对真实服务测试时才会体现出来。请将这些测试保留在单独的文件中（例如 `tests/search_engines.rs`），并使用 `#[ignore]` 标记它们。通过 `with_envs` 覆盖 `SEARCH_ENGINE`，并设置专用的 `SEARCH_PREFIX`（例如 `test_blog_`），以确保删除测试索引时绝不会影响你的开发索引：

```rust
// tests/search_engines.rs
use laravel::model::create;
use laravel::testing::prelude::*;

fn app_on_typesense() -> Application {
    app::testing::configure()
        .with_envs([
            ("SEARCH_ENGINE", "typesense"),
            ("SEARCH_PREFIX", "test_blog_"),
        ])
        .create()
}

#[laravel::test(app = app_on_typesense)]
#[ignore = "needs Typesense"]
async fn typesense_tolerates_typos(app: Application) -> laravel::Result<()> {
    app.command("search:index Post").await.assert_successful();
    let post = create!(Post { title: "Carbonara at home" }).await?;

    let found = Post::search("carbonra").keys().await;
    app.command("search:delete-index Post").await.assert_successful();

    assert_eq!(found?, [post.id]);

    Ok(())
}
```

要仅运行这一组测试，请传入 `--ignored`；加上 `--test search_engines` 则只运行该文件中的测试：

```shell
cargo test -- --ignored

cargo test --test search_engines -- --ignored
```

> [!NOTE]
> 在 MySQL 和 MariaDB 上，全文搜索无法看到在未提交事务中写入的行。由于使用 [`refresh_database`](/rust/docs/0.x/testing#refreshing-the-database) 的测试会直接回滚而不提交，因此在 MySQL 或 MariaDB 上的测试找不到 `full_text` 匹配结果。请在 PostgreSQL 上进行此类测试。
