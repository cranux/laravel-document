# 搜索

- [简介](#introduction)
- [配置](#configuration)
    - [搜索引擎](#search-engines)
    - [创建索引](#creating-indexes)
- [使模型可被搜索](#making-models-searchable)
    - [搜索标签](#search-tags)
    - [特定引擎的行为](#engine-specific-behavior)
    - [命名索引](#naming-the-index)
    - [选择可搜索的数据行](#choosing-which-rows-are-searchable)
- [搜索](#searching)
    - [过滤与排序](#filtering-and-ordering)
    - [加载关联](#loading-relationships)
    - [分页](#pagination)
    - [引擎选项](#engine-options)
- [语义搜索](#semantic-search)
    - [为模型生成向量嵌入](#embedding-your-models)
    - [按语义搜索](#searching-by-meaning)
    - [混合搜索](#hybrid-search)
    - [让引擎生成向量嵌入](#letting-the-engine-embed)
- [保持索引同步](#keeping-the-index-in-sync)
    - [将同步放入队列](#queueing-syncs)
    - [跳过模型事件的写入操作](#writes-that-skip-model-events)
    - [暂停同步](#pausing-syncing)
    - [导入与清空](#importing-and-flushing)
- [自定义引擎](#custom-engines)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

`search` 包可以为你的[模型](/go/docs/0.x/models)添加全文搜索和语义搜索功能。例如，博客应用可以让读者按标题和正文搜索文章，同时只显示已发布的条目。你只需在模型上为搜索需要读取的字段添加标签，`search.Query` 就会返回匹配的模型，并像普通的模型查询一样支持过滤、排序和分页：

```go
// models/post.go
package models

import "time"

type Post struct {
	ID        int64     `json:"id"`
	UserID    int64     `json:"user_id" search:"filterable"`
	Title     string    `json:"title" search:"text,weight=3"`
	Body      string    `json:"body" search:"fulltext"`
	Published bool      `json:"published" search:"filterable"`
	CreatedAt time.Time `json:"created_at" search:"filterable,sortable"`
	UpdatedAt time.Time `json:"updated_at"`
}
```

随后，处理器会将读者的搜索词传递给 `search.Query` 以检索匹配的文章：

```go
posts, err := search.Query[models.Post](terms).
	WhereEq("published", true).
	Limit(15).
	Get(r)
```

默认情况下，Laravel 使用 `database` 引擎，它会在 PostgreSQL、MySQL 和 MariaDB 上使用 `like` 条件以及数据库的全文索引，直接针对模型的数据表执行每次搜索。由于它不需要额外的服务，也不需要单独维护一份数据副本，因此非常适合作为起步方案。

当你的应用发展到超出数据库搜索的能力范围时（例如读者需要拼写容错，或数据表包含数百万行数据），你只需修改环境变量即可切换到 [Meilisearch](#meilisearch)、[Typesense](#typesense) 或 [Turbopuffer](#turbopuffer)。这些服务会为可搜索的数据行维护一个专用索引，并且当你的模型发生变更时，Laravel 会保持该索引[处于同步状态](#keeping-the-index-in-sync)。你的模型定义和搜索查询在不同引擎之间保持完全一致。

<a id="configuration" name="configuration"></a>
## 配置

在 `bootstrap/app.go` 中的 `Searchable` 里列出每个可搜索模型的零值：

```go
// bootstrap/app.go
Searchable: []any{models.Post{}},
```

应用启动时，Laravel 会验证列出的每个模型的搜索标签；如果某个模型没有搜索标签或使用了未知标签，则会返回错误。

Laravel 从环境变量读取搜索设置。默认配置适用于大多数应用：

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `SEARCH_ENGINE` | `database` | 选择搜索引擎：`database`、`meilisearch`、`typesense`、`turbopuffer` 或 `discard`。 |
| `SEARCH_QUEUE` | `false` | 通过[队列任务](#queueing-syncs)执行索引同步，而不是在请求处理期间同步执行。 |
| `SEARCH_PREFIX` | 无前缀 | 在每个索引名称和同步锁键前添加文本前缀（例如 `staging_`），以便共享搜索服务或缓存的应用之间不会发生冲突。 |

<a id="search-engines" name="search-engines"></a>
### 搜索引擎

`database` 引擎直接搜索 PostgreSQL、MySQL、MariaDB 和 SQLite，无需额外配置环境变量。当你希望禁用索引和搜索时（例如在与生产环境共享数据库的预发布服务器上），可以设置 `SEARCH_ENGINE=discard`。`discard` 引擎不存储任何数据、不查找任何内容，也不生成任何向量嵌入，因此永远不会调用你的[向量嵌入器](#embedding-your-models)。

要使用专用搜索服务，请在 `.env` 文件中设置 `SEARCH_ENGINE` 以及该服务的凭据。

<a id="meilisearch" name="meilisearch"></a>
#### Meilisearch

[Meilisearch](https://www.meilisearch.com) 是一款开源搜索引擎，你可以自行托管或运行在 Meilisearch Cloud 上。请设置 `SEARCH_ENGINE`、服务器 URL 以及主密钥（master key）或 API 密钥：

```ini
SEARCH_ENGINE=meilisearch
MEILISEARCH_HOST=http://127.0.0.1:7700
MEILISEARCH_KEY=masterKey
```

`MEILISEARCH_HOST` 默认为 `http://localhost:7700`。对于未设置主密钥而启动的本地服务器，你可以不配置 `MEILISEARCH_KEY`。

<a id="typesense" name="typesense"></a>
#### Typesense

[Typesense](https://typesense.org) 是一款开源搜索引擎，你可以自行托管或运行在 Typesense Cloud 上。请设置 `SEARCH_ENGINE` 以及服务器的主机、端口、协议和 API 密钥：

```ini
SEARCH_ENGINE=typesense
TYPESENSE_HOST=127.0.0.1
TYPESENSE_PORT=8108
TYPESENSE_PROTOCOL=http
TYPESENSE_API_KEY=xyz
```

`TYPESENSE_HOST` 默认为 `localhost`，`TYPESENSE_PORT` 默认为 `8108`，`TYPESENSE_PROTOCOL` 默认为 `http`。

<a id="turbopuffer" name="turbopuffer"></a>
#### Turbopuffer

[Turbopuffer](https://turbopuffer.com) 是一款基于对象存储构建的托管搜索引擎。请设置 `SEARCH_ENGINE`、API 密钥，以及与默认值 `gcp-us-central1` 不同的区域（region）：

```ini
SEARCH_ENGINE=turbopuffer
TURBOPUFFER_API_KEY=tpuf_your_key
TURBOPUFFER_REGION=gcp-us-central1
```

<a id="creating-indexes" name="creating-indexes"></a>
### 创建索引

专用搜索引擎会跟踪由你的[搜索标签](#search-tags)派生的索引设置，例如哪些字段可搜索、可过滤以及可排序。运行 `search:index` 以创建缺失的索引并推送这些设置：

```shell
laravel search:index
```

是否需要预先运行 `search:index` 取决于所使用的引擎：

- **Meilisearch** 需要在执行过滤、排序或使用向量嵌入器之前先运行 `search:index`，因为在推送这些设置之前，Meilisearch 会拒绝过滤和排序操作。Laravel 会等待设置更新完成，从而确保部署后立即发起的搜索能够使用这些设置。
- **Typesense** 会在首次写入时自动创建缺失的集合（collection），因此你只需向现有集合添加新的带标签字段时才需要运行 `search:index`。
- **Turbopuffer** 会在每次写入时自动创建命名空间（namespace）并应用你的 Schema，因此你无需先运行 `search:index` 即可立即开始写入文档（运行该命令会在下一次写入前提前推送 Schema 变更）。
- **`database` 和 `discard`** 不维护独立索引，因此 `search:index` 和 `search:delete-index` 会报告无需执行任何操作。

Typesense 和 Turbopuffer 都无法更改现有字段的类型，因此修改带标签字段的 Go 类型后，请运行 `search:delete-index`、`search:index` 和 `search:import` 来重建索引。当没有任何变更时，再次运行 `search:index` 也是安全的，因此你仍然可以在部署脚本中于 `search:import` 之前保留该命令。

要为特定模型创建或更新索引，请传入模型名称：

```shell
laravel search:index Post
```

搜索尚未创建的索引会返回空结果而不会失败，因此页面在首次导入之前仍能正常工作。如果新服务器上的搜索完全找不到任何结果，请检查 `SEARCH_PREFIX` 是否与创建索引时使用的前缀一致。

要删除索引及其所有文档和设置（例如在使用 `SearchIndex` 重命名索引之后），请使用模型名称或索引名称运行 `search:delete-index`。除非名称已包含该前缀，否则系统会自动添加 `SEARCH_PREFIX`：

```shell
laravel search:delete-index Post
laravel search:delete-index old_posts
```

当索引不存在时，该命令会提示没有可删除的内容并依然执行成功，因此用于清理旧索引的部署脚本可以安全地多次运行。

<a id="making-models-searchable" name="making-models-searchable"></a>
## 使模型可被搜索

要使模型可被搜索，请为搜索需要读取的字段添加 `search` 结构体标签，并在 `bootstrap/app.go` 的 `Searchable` 中列出该模型的零值：

```go
// models/post.go
package models

type Post struct {
	ID        int64  `json:"id"`
	Title     string `json:"title" search:"text"`
	Published bool   `json:"published" search:"filterable"`
}
```

<a id="search-tags" name="search-tags"></a>
### 搜索标签

搜索只会读取你添加了标签的字段，因此像 `stripe_customer_id` 这样未加标签的列不会进入索引。为字段添加 `text` 标签会将其标记为可搜索文本。若要让一个文本字段中的匹配结果排名高于另一个文本字段（在支持字段权重的引擎上），请添加 `weight=N`：

```go
// models/post.go
package models

type Post struct {
	ID    int64  `json:"id"`
	Title string `json:"title" search:"text,weight=3"`
	Body  string `json:"body" search:"text"`
}
```

过滤和排序同样需要标签，因为搜索只能针对索引跟踪的字段进行过滤或排序。为字段添加 `filterable` 标签可使其在搜索查询中用于过滤，添加 `sortable` 标签可使其用于排序。你可以使用逗号组合多个标签，例如 `search:"filterable,sortable"` 或 `search:"text,filterable"`。

每个搜索标签控制索引如何处理该字段：

| 标签 | 用途 |
| --- | --- |
| `text` | 将该字段标记为可搜索文本。 |
| `weight=N` | 在支持权重的引擎上，使该文本字段中的匹配结果排名高于权重较低的字段。 |
| `filterable` | 使该字段可用于搜索过滤。 |
| `sortable` | 使该字段可用于对搜索结果排序。 |

文本标签适用于字符串字段，且每个可搜索模型至少需要一个文本标签字段。`filterable` 和 `sortable` 适用于字符串、数字、布尔值、`time.Time` 字段以及可序列化为文本的类型（如 `uuid.UUID`）。模型的主键始终会被索引，且无需标签即可用于过滤或排序。主键不能被标记为用于文本搜索；如果查询条件可能是 ID，请在你的处理器中改用主键直接查找该行。

<a id="engine-specific-behavior" name="engine-specific-behavior"></a>
### 特定引擎的行为

虽然你的模型定义和搜索查询在不同引擎之间保持一致，但每个引擎在匹配文本、索引字段和结果排序方面都有各自的优势与细微差别。在选择或切换引擎时，请留意以下细节。

<a id="database-engine" name="database-engine"></a>
#### 数据库

在 `database` 引擎上，`text` 会执行不区分大小写的子串 `like` 匹配（`%terms%`），且 `weight=N` 会被忽略。为了在数据库查询中获得更好的性能或更严格的匹配，你可以使用另外两个文本标签：

- `prefix` 执行可以使用标准索引的前缀 `like` 匹配（`terms%`），适合电子邮箱地址或 slug 等字段。
- `fulltext` 执行按相关性排序的基于词的全文搜索，适合个人简介或文章正文等长文本。

```go
// models/user.go
package models

type User struct {
	ID    int64  `json:"id"`
	Name  string `json:"name" search:"text"`
	Email string `json:"email" search:"prefix"`
	Bio   string `json:"bio" search:"fulltext"`
}
```

专用引擎会将 `prefix` 和 `fulltext` 视为与 `text` 相同，因为它们本身就已经自动处理分词、前缀匹配和全文索引。

在 PostgreSQL、MySQL 和 MariaDB 上，`fulltext` 字段需要全文索引。请使用 [`table.FullText`](/go/docs/0.x/schema#creating-indexes) 在数据库迁移中创建它：

```go
table.Text("body")
table.FullText("body")
```

<a id="meilisearch-and-typesense" name="meilisearch-and-typesense"></a>
#### Meilisearch 与 Typesense

Meilisearch 和 Typesense 匹配的是带有拼写容错的完整单词和单词前缀，而不是任意子串，因此 `onara` 不会匹配 "Editorial Carbonara"，而 `otw` 可以匹配 "Taylor Otwell"。

在 Typesense 上，主键以文本形式存储，因此搜索无法按主键排序，也无法使用 `WhereLt`、`WhereLe`、`WhereGt` 或 `WhereGe` 对其进行过滤（仅支持 `WhereEq`、`WhereNe`、`WhereIn` 和 `WhereNotIn`）。

<a id="turbopuffer-engine" name="turbopuffer-engine"></a>
#### Turbopuffer

Turbopuffer 匹配完整单词，并将搜索词中的最后一个单词视为前缀。Turbopuffer 不支持对包含搜索词的查询进行排序，因此除非搜索词为空，否则调用 `OrderBy`、`Latest` 和 `Oldest` 在该引擎上会返回错误。

<a id="naming-the-index" name="naming-the-index"></a>
### 命名索引

默认情况下，每个可搜索模型的索引都以其表名命名，并在前面加上 `SEARCH_PREFIX`。在 `database` 引擎上，索引就是数据表本身。如果你想使用不同的索引名称（例如两个模型共享同一张表时），请在模型上定义一个 `SearchIndex` 方法：

```go
func (Post) SearchIndex() string {
	return "articles"
}
```

<a id="choosing-which-rows-are-searchable" name="choosing-which-rows-are-searchable"></a>
### 选择可搜索的数据行

默认情况下，模型数据表中的每一行都是可搜索的。当只有部分行应该出现在搜索结果中时（例如只显示已发布的文章，绝不显示草稿），请在模型上定义一个 `SearchIndexed` 方法。它会接收该模型的查询并缩小查询范围。每次搜索、同步和导入都会从它返回的查询开始，因此即使不调用 `WhereEq("published", true)`，草稿也绝不会出现：

```go
func (Post) SearchIndexed(q *model.Builder[Post]) *model.Builder[Post] {
	return q.WhereEq("published", true)
}
```

由于 `SearchIndexed` 使用的是普通的模型查询，因此它支持任何条件以及使用 `With` 进行预加载。

<a id="searching" name="searching"></a>
## 搜索

使用模型类型和要查找的搜索词调用 `search.Query`，然后通过终结方法（例如 `Get`、`First`、`Keys`、`Paginate` 或 `SimplePaginate`）执行查询。默认情况下，结果按相关性排序。例如，以下处理器使用 [`r.Query`](/go/docs/0.x/requests#query-string-input) 读取 `q` 查询参数，并将匹配的文章作为 JSON 返回：

```go
// handlers/posts/index.go
package posts

import (
	"go.laravel.com/search"
	"go.laravel.com/web"

	"app/models"
)

type PostSearch struct {
	Q string `json:"q"`
}

func Index(r *web.Request) *web.Response {
	params, err := r.Query[PostSearch]()
	if err != nil {
		return web.Fail(err)
	}

	posts, err := search.Query[models.Post](params.Q).Get(r)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(posts)
}
```

除了 `Get` 之外，你还可以只获取最佳匹配项、限制返回结果的数量，或者仅检索匹配的主键而不加载模型：

```go
post, err := search.Query[models.Post]("carbonara").First(r)

posts, err := search.Query[models.Post]("carbonara").Limit(5).Get(r)

ids, err := search.Query[models.Post]("carbonara").Keys(r)
```

当没有匹配结果时，`First` 会返回 `*db.NotFoundError`（响应状态码为 `404`）。要对结果进行分页，请调用 `Paginate` 或 `SimplePaginate`，详见[分页](#pagination)。

<a id="filtering-and-ordering" name="filtering-and-ordering"></a>
### 过滤与排序

搜索支持与模型查询相同的过滤条件。使用 `WhereEq`、`WhereNe`、`WhereLt`、`WhereLe`、`WhereGt` 和 `WhereGe` 将列与值进行比较，并使用 `WhereIn` 或 `WhereNotIn` 与值的切片进行比较：

```go
posts, err := search.Query[models.Post](terms).
	WhereEq("published", true).
	WhereNe("user_id", user.ID).
	WhereGe("created_at", time.Now().AddDate(0, 0, -30)).
	Limit(20).
	Get(r)
```

默认情况下，结果按相关性排序。如果你的搜索页面允许用户覆盖相关性排序（例如将匹配的文章按最新优先排序，或将商品按价格排序），请调用 `OrderBy`、`OrderByDesc`、`Latest` 或 `Oldest`：

```go
posts, err := search.Query[models.Post](terms).
	WhereEq("published", true).
	Latest("created_at").
	Get(r)
```

外键是最常见的过滤条件之一，例如在多租户应用中将文档范围限定在当前团队内。请为外键添加 `search:"filterable"` 标签，并在每次搜索中按该外键过滤：

```go
type Document struct {
	ID     int64  `json:"id"`
	TeamID int64  `json:"team_id" search:"filterable"`
	Title  string `json:"title" search:"text"`
}

documents, err := search.Query[models.Document](terms).
	WhereEq("team_id", team.ID).
	Paginate(r, r.Page(15))
```

有些过滤条件仅在读者要求时才生效，例如从搜索框旁的菜单中选择的分类。将条件和用于添加过滤的函数传递给 `When`，`When` 仅在条件为 `true` 时调用该函数，从而让搜索保持单一链式调用，无需重新为变量赋值：

```go
type PostSearch struct {
	Q        string `json:"q"`
	Category string `json:"category"`
}

params, err := r.Query[PostSearch]()
if err != nil {
	return web.Fail(err)
}

posts, err := search.Query[models.Post](params.Q).
	WhereEq("published", true).
	When(params.Category != "", func(
		q *search.Builder[models.Post],
	) *search.Builder[models.Post] {
		return q.WhereEq("category", params.Category)
	}).
	Paginate(r, r.Page(15))
```

为每个过滤器传入与字段类型一致的值，例如为 `team_id` 传入整数、为 `published` 传入 `bool`，或为 `created_at` 传入 `time.Time`。Laravel 会按你传入的值将其发送给引擎，并将 `time.Time` 转换为索引中保存的 Unix 秒数，因此在按从查询字符串读取的日期或数字进行过滤之前，请先对其进行解析。

每个 `Where` 方法都会添加一个所有匹配项都必须满足的条件。要匹配同一字段的多个值中的任意一个（例如属于两个分类之一的文章），请使用 `WhereIn`：

```go
posts, err := search.Query[models.Post](terms).
	WhereEq("published", true).
	WhereIn("category", []string{"go", "rust"}).
	Get(r)
```

搜索只能按主键或带有 `filterable` 标签的字段进行过滤，且只能按主键或带有 `sortable` 标签的字段进行排序。
<a id="loading-relationships" name="loading-relationships"></a>
### 加载关联

由于搜索返回的是普通模型，你可以像在模型查询中一样，使用 `With` 预加载它们的[关联关系](/go/docs/0.x/model-relationships)：

```go
posts, err := search.Query[models.Post](terms).
	With("user").
	Paginate(r, r.Page(15))
```

若要在每次搜索该模型时都预加载某个关联，请在 [`SearchIndexed`](#choosing-which-rows-are-searchable) 内部调用 `With`。

<a id="pagination" name="pagination"></a>
### 分页

要对搜索结果进行分页，请调用 `Paginate` 或 `SimplePaginate`。两者返回的均是[分页指南](/go/docs/0.x/pagination)中介绍的 `*pagination.Paginator` 和 `*pagination.SimplePaginator` 类型。它们的分页链接会保留请求的完整查询字符串，因此 `/posts?q=carbonara&sort=new` 的第 2 页会链接到 `/posts?q=carbonara&sort=new&page=2`：

```go
posts, err := search.Query[models.Post](terms).
	WhereEq("published", true).
	Paginate(r, r.Page(15))
```

`Paginate` 会统计所有匹配行以便显示总页数。如果你只需要上一页和下一页链接，请调用 `SimplePaginate` 来跳过计数。

<a id="engine-options" name="engine-options"></a>
### 引擎选项

每种搜索服务都提供了 Laravel 未做封装的特性，例如 Meilisearch 用于按字段值统计匹配数的分面（facets）功能。使用 `Options` 传入服务自身的原生参数，Laravel 会将其合并到发出的请求中；当你需要以 `map[string]any` 形式获取服务的完整 JSON 响应时，请调用 `Raw`。由于 `database` 引擎不会发送网络请求，因此在该引擎上使用 `Options` 或 `Raw` 进行搜索会返回错误。在下面的示例中，一个处理器按作者统计匹配的文章数：

```go
results, err := search.Query[models.Post](terms).
	Options(map[string]any{"facets": []string{"user_id"}}).
	Raw(r)
if err != nil {
	return web.Fail(err)
}

return web.JSON(results["facetDistribution"])
```

任何与 Laravel 所发送参数同名的选项都会替换 Laravel 的值。例如，传入 Meilisearch 的 `filter` 或 Typesense 的 `filter_by` 会替换 Laravel 生成的过滤器，而传入 `per_page` 等分页选项则会覆盖 `Limit` 和 `Paginate`。

传入原生过滤器选项也是跨不同字段表达 `OR` 条件的方式。由于它会替换 Laravel 构建的所有过滤器（包括 `team_id` 等租户过滤器），因此请在表达式中包含所有必需的条件。例如，在 Meilisearch 中，当 `team_id`、`shared` 和 `owner_id` 都带有 `filterable` 标签时：

```go
filter := fmt.Sprintf(
	"team_id = %d AND (shared = true OR owner_id = %d)",
	team.ID,
	user.ID,
)

documents, err := search.Query[models.Document](terms).
	Options(map[string]any{"filter": filter}).
	Get(r)
```

<a id="semantic-search" name="semantic-search"></a>
## 语义搜索

文本搜索会查找包含读者输入词语的文章，但读者经常会用不同的词语来描述他们想要的内容。输入 “pasta recipes” 的人想找的正是你那篇标题为 “How I make carbonara” 的文章，尽管文章中从未出现过 “pasta” 这个词。

语义搜索根据含义来匹配文章。嵌入模型（embedding model）会将每篇文章的文本转换为一个向量嵌入（embedding，即一组将含义相近的文本放置在彼此邻近位置的数字列表），而每次搜索都会将读者的搜索词与已存储的向量嵌入进行比对。

<a id="embedding-your-models" name="embedding-your-models"></a>
### 为模型生成向量嵌入

要使模型能够按语义进行搜索，请在模型上定义 `SearchEmbeddingDimensions`，返回你的嵌入模型所生成的维度数，例如 OpenAI `text-embedding-3-small` 的 1,536 维：

```go
// models/post.go
func (Post) SearchEmbeddingDimensions() int {
	return 1536
}
```

Laravel 存储这些向量的方式取决于你的搜索引擎：

- **Meilisearch、Typesense 和 Turbopuffer** 会将每个模型的向量嵌入与其他字段一起直接存储在搜索索引中，因此你的数据库表不需要 `embedding` 列。添加 `SearchEmbeddingDimensions` 后，请运行 `search:index`（针对 Meilisearch 和 Typesense）使索引包含该向量字段，然后运行 [`search:import`](#importing-and-flushing) 为现有数据行生成向量嵌入。
- **`database`** 会将每个模型的向量嵌入存储在模型对应数据表中名为 `embedding` 的向量列中（支持带 pgvector 的 PostgreSQL 以及 MariaDB 11.7+）。

<a id="storing-embeddings-in-your-database" name="storing-embeddings-in-your-database"></a>
#### 在数据库中存储向量嵌入

如果你使用的是 `database` 引擎，请在数据库迁移中添加一个维度数相同且可为空的 `embedding` 向量列。你的模型结构体中无需为此定义字段。在 PostgreSQL 上，请先调用 `schema.EnsureVectorExtension` 以便在需要时安装 pgvector：

```go
// database/migrations/2026_11_21_090000_add_embedding_to_posts_table.go
func addEmbeddingToPostsTable(ctx context.Context) error {
	if err := schema.EnsureVectorExtension(ctx); err != nil {
		return err
	}

	return schema.Alter(ctx, "posts", func(table *schema.Blueprint) {
		table.Vector("embedding", 1536).Nullable()
	})
}
```

在 PostgreSQL 上，你可以链式调用 `.Index()`（或调用 `table.VectorIndex("embedding")`）来添加 HNSW 向量索引，从而加快大型数据表上的语义搜索速度。要了解更多信息，请查阅[数据库结构构造器指南中的向量列章节](/go/docs/0.x/schema#vector-columns)：

```go
table.Vector("embedding", 1536).Nullable().Index()
```

<a id="registering-an-embedder" name="registering-an-embedder"></a>
#### 注册嵌入器

Laravel 本身不会直接调用嵌入服务提供商，因此请实现 `search.Embedder`（按相同顺序为每段输入文本返回一个 `db.Vector`），并在 `bootstrap/app.go` 中将其注册为 `SearchEmbedder`：

```go
// services/embedder.go
package services

import (
	"context"

	"go.laravel.com/db"
)

type Embedder struct{}

func (Embedder) Embed(ctx context.Context, texts []string) ([]db.Vector, error) {
	// Generate embeddings with OpenAI or another provider...
	return nil, nil
}
```

```go
// bootstrap/app.go
return laravel.Options{
	SearchEmbedder: services.Embedder{},
	// ...
}
```

注册完成后，每当模型[同步](#keeping-the-index-in-sync)时，Laravel 都会为其生成向量嵌入（每次调用最多处理 100 行）。在 `database` 引擎上，Laravel 仍会在 `model.Create` 之后以及带有标签的字段更新之后为模型生成向量嵌入，并将向量保存到 `embedding` 列中，而不会触发另一次同步。要为已存在的数据行生成向量嵌入，请运行 [`search:import`](#importing-and-flushing)。

<a id="customizing-the-embedded-text" name="customizing-the-embedded-text"></a>
#### 自定义用于嵌入的文本

默认情况下，Laravel 会将所有带有 `text`、`prefix` 或 `fulltext` 标签的非空文本字段以空行拼接后进行向量嵌入。未加标签的列绝不会被嵌入或发送到索引中。

要自定义进行向量嵌入的文本（例如，当正文超出模型的 token 上限时仅对标题进行嵌入），请定义 `SearchEmbeddingInput`。由于 Laravel 无法判断 `SearchEmbeddingInput` 读取了哪些字段，定义该方法会导致每次更新都触发同步，除非你同时定义了 [`SearchNeedsReindex`](#keeping-the-index-in-sync)：

```go
func (p Post) SearchEmbeddingInput() string {
	return p.Title
}
```

当要嵌入的文本为空白时，Laravel 会跳过调用你的嵌入器，并清除模型已存储的向量嵌入。

<a id="searching-by-meaning" name="searching-by-meaning"></a>
### 按语义搜索

调用 `Semantic` 可根据文章已存储的向量嵌入与读者搜索词向量嵌入之间的接近程度进行排序，最相似的排在最前面。Laravel 会在运行搜索时对搜索词进行嵌入处理，而不会直接匹配文章的文本内容，因此 “pasta recipes” 可以搜到那篇关于 carbonara 的文章：

```go
posts, err := search.Query[models.Post]("pasta recipes").
	Semantic().
	Limit(10).
	Get(r)
```

接近程度通过余弦相似度（cosine similarity）来衡量，其中 1 表示含义完全相同，对于不相关的文本，数值会趋近于 0。在 `database` 引擎上，语义搜索默认只保留相似度至少为 `0.4` 的文章。Meilisearch、Typesense 和 Turbopuffer 会按相似度对每篇文章进行排序，自身不设阈值截断。你可以通过传入 `MinSimilarity` 自行设置截断阈值。Turbopuffer 不支持相似度截断，因此在那里使用 `MinSimilarity` 会返回错误：

```go
posts, err := search.Query[models.Post](q).
	Semantic().
	MinSimilarity(0.5).
	Paginate(r, r.Page(15))
```

在 Meilisearch 中，`MinSimilarity` 是针对 Meilisearch 排序分数的阈值，而非余弦相似度，在那里含义不相关的文章得分大约在 0.5 左右。

由于不同的嵌入模型对余弦相似度分数的分布各不相同，你可能需要结合自己的数据，通过测试几组示例查询并在开始出现无关结果的位置提高阈值，来调整 `MinSimilarity`。

过滤器、`With`、`Limit` 以及所有终结方法（terminal methods）的工作方式均与文本搜索中相同。由于排序由相似度决定，在语义搜索中调用 `OrderBy`、`OrderByDesc`、`Latest` 或 `Oldest` 会返回一个指出冲突的错误。以空搜索词执行语义搜索或混合搜索同样会返回错误，因此当搜索框为空时，请回退到文本搜索。

<a id="hybrid-search" name="hybrid-search"></a>
### 混合搜索

语义搜索可能会漏掉包含精确关键词或产品编号的文章，而文本搜索则会漏掉用不同措辞表达相同意思的文章。调用 `Hybrid` 可以结合两者，将文本排序和语义排序合并，使在两方面都得分较高的文章排在最前面：

```go
posts, err := search.Query[models.Post](q).
	Hybrid().
	Paginate(r, r.Page(15))
```

默认情况下，文本排序和语义排序具有相同的权重（`1` 和 `1`）。如果要侧重其中某一方，请调用 `Weights`，依次传入文本权重和语义权重。这些数字是相对值：传入 `1` 和 `2` 会使语义含义的影响力达到文本匹配的两倍，这在读者很少能猜中你准确术语的帮助中心场景中非常有效：

```go
posts, err := search.Query[models.Post](q).
	Hybrid().
	Weights(1, 2).
	Paginate(r, r.Page(15))
```

`MinSimilarity` 用于设置混合搜索中语义部分的最低相似度，从而确保既不匹配读者用词也不匹配其语义的文章绝不会出现。

每种引擎合并这两种排序的方式各不相同，因此同一搜索在不同引擎上的文章排序结果可能会有所差异。

<a id="letting-the-engine-embed" name="letting-the-engine-embed"></a>
### 由引擎自动生成向量嵌入

如果你不希望从应用程序中调用嵌入服务提供商，Meilisearch、Typesense 和 Turbopuffer 可以自行生成文档和搜索词的向量嵌入。你的模型只需保留标准的 `search` 标签，无需定义 `SearchEmbeddingDimensions` 方法，也无需注册 `SearchEmbedder`：

```go
// models/post.go
package models

type Post struct {
	ID    int64  `json:"id"`
	Title string `json:"title" search:"text,weight=3"`
	Body  string `json:"body" search:"text"`
}
```

一旦你按照下面的任一示例为所选引擎配置好嵌入环境变量，`Semantic()` 和 `Hybrid()` 就会自动生效。

<a id="typesense-embeddings" name="typesense-embeddings"></a>
#### Typesense

将 `TYPESENSE_EMBEDDING_MODEL` 设置为 Typesense 支持的模型（例如内置的 `ts/all-MiniLM-L12-v2`），然后运行 `laravel search:index`。该命令会添加一个 `embedding` 字段，由 Typesense 根据你模型的文本字段自动计算生成：

```ini
TYPESENSE_EMBEDDING_MODEL=ts/all-MiniLM-L12-v2
```

<a id="turbopuffer-embeddings" name="turbopuffer-embeddings"></a>
#### Turbopuffer

将 `TURBOPUFFER_EMBEDDING_MODEL` 设置为你所在区域可用的 [Turbopuffer 嵌入模型](https://turbopuffer.com/docs/embedding)之一。Laravel 会将每篇文章的文本字段以空行拼接后写入 `embedding_input` 属性，再由 Turbopuffer 对其生成向量嵌入：

```ini
TURBOPUFFER_EMBEDDING_MODEL=openai/text-embedding-3-small
```

由于 Turbopuffer 按嵌入的 token 数量计费，请仅运行一次 `laravel search:import` 为现有数据行生成向量嵌入，而不要在每次部署时都运行。如果在设置 `TURBOPUFFER_EMBEDDING_MODEL` 之前命名空间中就已经存有文档，请依次使用 `search:delete-index`、`search:index` 和 `search:import` 重建该命名空间。

<a id="meilisearch-embeddings" name="meilisearch-embeddings"></a>
#### Meilisearch

将 `MEILISEARCH_EMBEDDING_SOURCE` 设置为 `huggingFace`（用于由 Meilisearch 自行运行的 Hugging Face 模型）或 `openAi`，并在 `MEILISEARCH_EMBEDDING_MODEL` 中指定模型名称。使用 OpenAI 模型时还需要设置 `MEILISEARCH_EMBEDDING_API_KEY`：

```ini
MEILISEARCH_EMBEDDING_SOURCE=huggingFace
MEILISEARCH_EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
```

```ini
MEILISEARCH_EMBEDDING_SOURCE=openAi
MEILISEARCH_EMBEDDING_MODEL=text-embedding-3-small
MEILISEARCH_EMBEDDING_API_KEY=sk-your-key
```

由于 Meilisearch 将嵌入器配置保存在每个索引的设置中，请运行 `laravel search:index`（即使在尚无数据的新应用中也要运行），以在你的可搜索索引上注册嵌入器。Meilisearch 会将每个模型中带标签的文本字段以空行拼接，并对其前 400 个字节生成向量嵌入。

如果你之后更改了嵌入源、模型或带标签的文本字段（或取消设置 `MEILISEARCH_EMBEDDING_SOURCE`），请再次运行 `laravel search:index` 以更新或移除嵌入器。

如果你更倾向于自行配置嵌入器（例如按照 [Meilisearch 的 AI 驱动搜索指南](https://www.meilisearch.com/docs/capabilities/hybrid_search/getting_started)所述配置带自定义 `documentTemplate` 的嵌入器），请改为将 `MEILISEARCH_EMBEDDER` 设置为该嵌入器的名称，这样 `search:index` 就不会修改它的设置：

```ini
MEILISEARCH_EMBEDDER=posts
```

<a id="keeping-the-index-in-sync" name="keeping-the-index-in-sync"></a>
## 保持索引同步

每当你的应用程序在可搜索模型上调用 `model.Create`、`model.Update`、`model.Save` 或 `model.Delete` 时，Laravel 都会在写入操作的[数据库事务](/go/docs/0.x/database#transactions)提交后同步该行数据。如果事务回滚，则不会执行任何同步。

Typesense 和 Turbopuffer 在同步写入返回后会立即反映更改。Meilisearch 则在后台异步应用写入操作，因此在 `model.Create` 或 `model.Update` 返回后，新增或更新的文章可能需要片刻才会出现在搜索结果中。

每次同步都会通过 [`SearchIndexed`](#choosing-which-rows-are-searchable) 重新读取该行数据。如果 `SearchIndexed` 仍返回该行，Laravel 会将其带标签的字段发送到索引。如果不再返回（例如文章已取消发布或被删除），Laravel 会将该行从索引中移除。

仅带有搜索标签的模型只有在带标签字段发生变化时才会在更新时同步，因此每次页面浏览时调用 `model.Increment(r, &post, "views", 1)` 会跳过同步。而定义了 `SearchIndexed` 或 `SearchEmbeddingInput` 的模型会在每次更新时同步，因为对任意列的更新都可能影响该行是否应属于索引或其索引内容。若要改为显式指定触发同步的列，请定义 `SearchNeedsReindex`：

```go
func (Post) SearchNeedsReindex(e model.Updated[Post]) bool {
	for _, column := range []string{"title", "body", "published"} {
		if _, ok := e.Changed(column); ok {
			return true
		}
	}

	return false
}
```

如果搜索引擎在同步过程中发生故障（例如搜索服务不可达），数据库写入仍会成功，因为数据行已经保存，且重试请求可能会导致重复保存。无论是否在 `db.Transaction` 内部，`model.Create` 和其他模型写入方法都会返回 `nil`，而 Laravel 会将同步错误报告给应用程序的错误报告器。要在短暂中断期间自动重试，请启用[队列同步](#queueing-syncs)。待服务恢复后，可调用 `search.Sync` 或运行 [`search:import`](#importing-and-flushing) 来补发遗漏的数据行。由于 `search.Sync` 由你直接调用，它会将同步错误返回给调用方。

`database` 引擎直接查询你的数据表，没有单独需要同步的索引，除非模型定义了 [`SearchEmbeddingDimensions`](#embedding-your-models) 而需要同步向量嵌入。

<a id="queueing-syncs" name="queueing-syncs"></a>
### 队列同步

默认情况下，Laravel 会在写入模型的请求过程中同步索引。在生产环境中，请设置 `SEARCH_QUEUE=true`，使同步在你的[队列](/go/docs/0.x/queues)上运行，从而避免缓慢的搜索服务拖慢 Web 请求：

```ini
SEARCH_QUEUE=true
```

队列同步任务会携带模型的主键，并在工作进程执行时重新读取该行数据，从而确保索引接收到最新保存的版本。当编辑者在几秒内多次自动保存文章时，Laravel 会在执行前对单行同步进行 5 秒的[防抖](/go/docs/0.x/queues#debounced-jobs)处理（最长等待 1 分钟）。如果搜索服务暂时不可用，队列同步会按 1 秒、5 秒和 30 秒的退避间隔最多重试 10 次，之后再将其移入失败任务表，并记录包含模型和主键值在内的错误信息（例如 `search: syncing models.Post 42: ...`）。

每次单行同步还会在你的默认[缓存](/go/docs/0.x/cache)存储中对该行加锁，以防止较旧、较慢的同步覆盖较新的同步。如果队列同步发现该行已被锁定，它会将任务释放回队列并在 1 秒后重试，这会计入其 10 次尝试次数中。由于防抖和行锁都存储在缓存中，请在生产环境中使用 `database` 或 `redis` 等共享缓存存储。

要调整防抖时间窗口，请在 `bootstrap/app.go` 中 `laravel.Options` 的 [`Configure` 回调](/go/docs/0.x/configuration#changing-laravels-configuration)里设置 `cfg.Search.DebounceFor` 和 `cfg.Search.MaxWait`：

```go
// bootstrap/app.go
return laravel.Options{
	Configure: func(cfg *config.Config, env *config.Env) {
		cfg.Search.DebounceFor = 10 * time.Second
		cfg.Search.MaxWait = 2 * time.Minute
	},
	// ...
}
```
<a id="writes-that-skip-model-events" name="writes-that-skip-model-events"></a>
### 跳过模型事件的写入操作

诸如 `db.Table("posts").Update` 或 `Insert` 之类的批量查询操作不会派发[模型事件](/go/docs/0.x/models#events)，因此 Laravel 不会自动同步这些数据。执行批量写入后，请将一个模型、模型切片或模型查询传递给 `search.Sync`：

```go
_, err := db.Table("posts").
	WhereEq("user_id", user.ID).
	Update(r, db.Values{"published": false})
if err != nil {
	return web.Fail(err)
}

err = search.Sync(r, model.Query[models.Post]().WhereEq("user_id", user.ID))
```

`search.Sync` 会从你传入的模型、切片或查询中提取主键，按每批 500 行的大小通过 [`SearchIndexed`](#choosing-which-rows-are-searchable) 重新查询数据库，对仍然匹配的行执行更新或插入，并移除不再存在或不再匹配 `SearchIndexed` 的任意键。当 `SEARCH_QUEUE=true` 时，它会为每 500 行派发一个队列任务，且不进行防抖处理。

查询只能找到仍然存在的行，因此在批量删除之后，传递给 `search.Sync` 的查询无法找到已删除的文章来将其移除。请在删除前先读取它们的键，然后将仅包含这些键的文章模型传递给 `search.Sync`。每次同步在运行时都会重新读取对应的行，并移除已不存在的行所对应的键：

```go
posts := model.Query[models.Post]().WhereEq("user_id", user.ID)

ids, err := posts.Pluck[int64](r, "id")
if err != nil {
	return web.Fail(err)
}

if _, err := posts.Delete(r); err != nil {
	return web.Fail(err)
}

deleted := make([]models.Post, len(ids))
for i, id := range ids {
	deleted[i] = models.Post{ID: id}
}

err = search.Sync(r, deleted)
```

<a id="pausing-syncing" name="pausing-syncing"></a>
### 暂停同步

当你需要写入大量行而又不想逐行同步时（例如在随后会导入整张表的数据填充器中），请传入一个使用 `search.Muted` 包装的上下文（Context）：

```go
muted := search.Muted(ctx)

for _, post := range posts {
	if err := model.Create(muted, &post); err != nil {
		return err
	}
}
```

由于 `search.Muted` 会返回一个派生的上下文（Context）而不会修改原有的 `ctx`，因此之后使用 `ctx` 进行的任何写入仍会继续正常同步。其他模型事件监听器仍会继续接收这些写入触发的事件，并且显式调用 `search.Sync` 仍然会同步处于静默上下文中的行。若要跳过包括同步在内的所有事件监听器，请使用 `event.Muted`。

<a id="importing-and-flushing" name="importing-and-flushing"></a>
### 导入与清空

当你使一个现有模型变为可搜索，或更改其标签时，请携带模型名称（例如 `Post` 或 `models.Post`）运行 `search:import`，它会按每批 500 行对 `SearchIndexed` 返回的每一行执行更新或插入操作，并原地更新已有文档。当 `SEARCH_QUEUE=true` 时，Laravel 会改为每 500 行入队一个任务。传入 `--fresh` 可先清空索引（例如用于移除不再匹配 `SearchIndexed` 的过期文档）：

```shell
laravel search:import Post
laravel search:import Post --fresh
```

如果只想从模型的索引中移除所有文档而不重新导入，请运行 `search:flush`：

```shell
laravel search:flush Post
```

对于定义了 [`SearchEmbeddingDimensions`](#embedding-your-models) 的模型，`search:import` 还会为每一行重新生成向量嵌入（包括在 `database` 引擎上填充 `embedding` 列）。请在切换嵌入模型或更改模型要嵌入的文本后运行该命令。由于 Laravel 会按每批 100 行调用你的嵌入服务提供方，导入大表可能需要一些时间。

<a id="custom-engines" name="custom-engines"></a>
## 自定义引擎

如果你想使用 Laravel 未内置的搜索服务（例如 Algolia），可以实现 `search.Engine`。引擎负责存储文档，并在搜索时返回匹配的键。Laravel 会将每次查询转换为 `search.Request`，根据你的标签校验过滤条件和排序规则，并为引擎返回的键加载对应的模型，因此引擎永远不会直接接触模型或数据库查询：

```go
type Engine interface {
	Upsert(
		ctx context.Context,
		index *search.Index,
		documents []search.Document,
	) error
	Delete(ctx context.Context, index *search.Index, keys []any) error
	Search(
		ctx context.Context,
		index *search.Index,
		request search.Request,
	) (search.Hits, error)
	Flush(ctx context.Context, index *search.Index) error
	SyncIndex(ctx context.Context, index *search.Index) error
	DeleteIndex(ctx context.Context, name string) (bool, error)
}
```

`search.Index` 描述了模型中带有标签的字段，以便你的引擎据此推导出索引配置。`SyncIndex` 会在索引缺失时创建索引并发送这些配置，而 `search:index` 会为每个可搜索模型调用它。请在 `bootstrap/app.go` 的 `Register` 选项中按名称注册你的引擎，然后通过 `SEARCH_ENGINE=algolia` 选用它：

```go
// bootstrap/app.go
return laravel.Options{
	// ...

	Register: func(app *laravel.Registrar) error {
		app.SearchEngine("algolia", algolia.New())

		return nil
	},
}
```

[扩展包](/go/docs/0.x/packages#what-a-package-can-add)也可以采用同样的方式，在其 `Register` 方法中通过 `app.SearchEngine` 注册搜索引擎。在 `bootstrap/app.go` 中注册的引擎会覆盖扩展包中同名的引擎。

<a id="testing" name="testing"></a>
## 测试

我们建议在 `database` 引擎上运行测试。它会直接检索你的测试数据库，因此测试无需借助外部搜索服务即可创建文章并对其执行搜索。新建应用已在 `tests/tests.go` 中将 `SEARCH_ENGINE` 设置为 `database`：

```go
// tests/tests.go
laraveltest.Env(map[string]string{
	// ...
	"SEARCH_ENGINE": "database",
	// ...
}),
```

在此示例中，测试创建了两篇文章，并搜索其中已发布的那一篇：

```go
// tests/feature/search_test.go
package feature_test

import (
	"testing"

	"go.laravel.com/search"

	"app/database/factories"
	"app/models"
	"app/tests"
)

func TestSearchesFindOnlyPublishedPosts(t *testing.T) {
	client := tests.New(t)
	client.Create(factories.Post, func(p *models.Post) {
		p.Title, p.Published = "Carbonara at home", true
	})
	client.Create(factories.Post, func(p *models.Post) {
		p.Title, p.Published = "Draft about carbonara", false
	})

	posts, err := search.Query[models.Post]("carbonara").
		WhereEq("published", true).
		Get(client.Context())
	if err != nil || len(posts) != 1 || posts[0].Title != "Carbonara at home" {
		t.Errorf("found %v, %v, want only the published post", posts, err)
	}
}
```

如果你的大多数测试并不关心搜索功能，也可以在 `tests/tests.go` 中将 `SEARCH_ENGINE` 设置为 `discard`。`discard` 引擎不会保留任何数据，也不会查找到任何结果，同时 Laravel 也不会在该引擎上生成向量嵌入，因此创建定义了 [`SearchEmbeddingDimensions`](#embedding-your-models) 的模型时不会调用你的嵌入器。需要执行搜索的测试随后可以通过 `laraveltest.Env(map[string]string{"SEARCH_ENGINE": "database"})` 重新启用 `database` 引擎。

<a id="testing-against-a-dedicated-engine" name="testing-against-a-dedicated-engine"></a>
#### 针对专用引擎进行测试

特定于引擎的行为（例如 Typesense 的拼写容错）只有在对接真实服务时才会体现出来（参见[特定引擎的行为](#engine-specific-behavior)）。请将这些测试放在带有构建标签（例如 `integration`）的文件中，使用 `laraveltest.Env` 覆盖 `SEARCH_ENGINE`，并设置专用的 `SEARCH_PREFIX`（例如 `test_blog_`），以确保清空或删除测试索引时永远不会影响到你的开发索引：

```go
//go:build integration

// tests/feature/search_integration_test.go
package feature_test

import (
	"testing"

	"go.laravel.com/laraveltest"
	"go.laravel.com/search"

	"app/database/factories"
	"app/models"
	"app/tests"
)

func TestTypesenseToleratesTypos(t *testing.T) {
	client := tests.New(t, laraveltest.Env(map[string]string{
		"SEARCH_ENGINE": "typesense",
		"SEARCH_PREFIX": "test_blog_",
	}))

	client.Command("search:flush Post").AssertSuccessful()
	client.Command("search:index Post").AssertSuccessful()

	// Defer deletion so it runs before the test context ends...
	defer client.Command("search:delete-index Post")

	client.Create(factories.Post, func(p *models.Post) {
		p.Title = "Carbonara at home"
	})

	posts, err := search.Query[models.Post]("carbonra").Get(client.Context())
	if err != nil || len(posts) != 1 {
		t.Errorf("found %v, %v, want the carbonara post", posts, err)
	}
}
```

使用 `-tags` 运行带有 `integration` 标签的测试。普通的 `go test ./...` 会忽略带有构建标签的文件，因此你的日常测试运行不需要启动搜索服务：

```shell
go test -tags integration ./...
```

语义搜索会调用你的 `SearchEmbedder` 对读者的检索词生成向量嵌入，因此也请将语义搜索测试归入集成测试组中。

> [!NOTE]
> 在 MySQL 和 MariaDB 上，全文搜索无法看到未提交事务中写入的行，而使用数据库刷新的测试永远不会提交事务。要在 MySQL 或 MariaDB 上测试 `fulltext` 搜索，请使用 [`laraveltest.SeedOnce`](/go/docs/0.x/testing#seeding-the-database) 在数据填充器中插入数据行，通过这种方式写入的数据行会被提交。
