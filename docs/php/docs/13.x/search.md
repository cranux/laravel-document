# 搜索

- [简介](#introduction)
    - [全文搜索](#introduction-full-text-search)
    - [语义 / 向量搜索](#introduction-semantic-vector-search)
    - [重排序](#introduction-reranking)
    - [Scout 搜索引擎](#introduction-scout-search-engines)
- [全文搜索](#full-text-search)
    - [添加全文索引](#adding-full-text-indexes)
    - [执行全文查询](#running-full-text-queries)
- [语义 / 向量搜索](#semantic-vector-search)
    - [生成向量嵌入](#generating-embeddings)
    - [存储与索引向量](#storing-and-indexing-vectors)
    - [按相似度查询](#querying-by-similarity)
- [结果重排序](#reranking-results)
- [Laravel Scout](#laravel-scout)
    - [数据库引擎](#database-engine)
    - [第三方引擎](#third-party-engines)
- [组合使用多种技术](#combining-techniques)

<a id="introduction" name="introduction"></a>
## 简介

几乎每个应用程序都需要搜索功能。无论你的用户是在知识库中搜索相关文章、浏览商品目录，还是针对大量文档以自然语言提问，Laravel 都提供了内置工具来应对上述各种场景——而且通常你无需借助任何外部服务即可实现。

大多数应用程序会发现 Laravel 提供的内置数据库搜索方案已经绰绰有余；只有在超大规模下需要分面过滤（faceted filtering）或地理位置搜索（geo-search）等高级特性时，才需要引入外部搜索服务。

<a id="introduction-full-text-search" name="introduction-full-text-search"></a>
#### 全文搜索

当你需要按关键词相关性排序——即由数据库根据搜索词的匹配程度对结果进行评分和排序——Laravel 查询构造器的 `whereFullText` 方法可以利用 MariaDB、MySQL 和 PostgreSQL 原生的全文索引。全文搜索能够理解词边界与词干提取（stemming），因此搜索 "running" 可以匹配包含 "run" 的记录。整个过程无需任何外部服务。

<a id="introduction-semantic-vector-search" name="introduction-semantic-vector-search"></a>
#### 语义 / 向量搜索

对于由 AI 驱动、根据*语义*而非精确关键词来匹配结果的语义搜索，查询构造器的 `whereVectorSimilarTo` 方法会使用存储在 PostgreSQL（需启用 `pgvector` 扩展）或 MariaDB 中的向量嵌入（vector embeddings）。例如，搜索 "best wineries in Napa Valley" 可以召回一篇题为 "Top Vineyards to Visit" 的文章——即使两者在字面词汇上完全没有重叠。向量搜索需要安装有 `pgvector` 扩展的 PostgreSQL 或 MariaDB 11.7 及更高版本，同时还需要使用 [Laravel AI SDK](/php/docs/13.x/ai-sdk)。

<a id="introduction-reranking" name="introduction-reranking"></a>
#### 重排序

Laravel 的 [AI SDK](/php/docs/13.x/ai-sdk) 提供了重排序（reranking）能力，可以使用 AI 模型根据结果与查询之间的语义相关性对任意结果集重新排序。重排序非常适合作为全文搜索等快速初筛检索之后的第二阶段——为你同时带来检索速度与语义准确性。

<a id="introduction-scout-search-engines" name="introduction-scout-search-engines"></a>
#### Laravel Scout 搜索

对于希望通过 `Searchable` Trait 自动保持搜索索引与 Eloquent 模型同步的应用程序，[Laravel Scout](/php/docs/13.x/scout) 既提供了内置的数据库引擎，也提供了面向 Algolia、Meilisearch、Typesense 和 Turbopuffer 等第三方服务的驱动。

<a id="full-text-search" name="full-text-search"></a>
## 全文搜索

虽然 `LIKE` 查询很适合简单的子串匹配，但它并不理解自然语言。使用 `LIKE` 搜索 "running" 无法匹配包含 "run" 的记录，而且结果也不会按相关性排序——它们只会按照数据库查找到的顺序直接返回。全文搜索通过使用专门的索引解决了这两个问题：该索引理解词边界、词干提取与相关性评分，使数据库能够优先返回最相关的结果。

MariaDB、MySQL 和 PostgreSQL 均已内置高速全文搜索功能——无需任何外部搜索服务。你只需为要搜索的列添加全文索引，然后使用查询构造器的 `whereFullText` 方法对其进行搜索即可。

> [!WARNING]
> 目前 MariaDB、MySQL 和 PostgreSQL 支持全文搜索。

<a id="adding-full-text-indexes" name="adding-full-text-indexes"></a>
### 添加全文索引

要使用全文搜索，首先应为需要搜索的列添加全文索引。你可以为单个列添加索引，也可以传入一个列名数组以创建跨多个字段同时搜索的复合索引：

```php
Schema::create('articles', function (Blueprint $table) {
    $table->id();
    $table->string('title');
    $table->text('body');
    $table->timestamps();

    $table->fullText(['title', 'body']);
});
```

在 PostgreSQL 上，你可以为索引指定语言配置，用于控制分词与词干提取的方式：

```php
$table->fullText('body')->language('english');
```

有关创建索引的更多信息，请参阅[数据库迁移文档](/php/docs/13.x/migrations#available-index-types)。

<a id="running-full-text-queries" name="running-full-text-queries"></a>
### 执行全文查询

索引就绪后，使用查询构造器的 `whereFullText` 方法即可针对该索引进行搜索。Laravel 会为你的数据库驱动生成对应的 SQL——例如，在 MariaDB 和 MySQL 上生成 `MATCH(...) AGAINST(...)`，在 PostgreSQL 上生成 `to_tsvector(...) @@ plainto_tsquery(...)`：

```php
$articles = Article::whereFullText('body', 'web developer')->get();
```

在使用 MariaDB 和 MySQL 时，结果会自动按相关性评分排序。而在 PostgreSQL 上，`whereFullText` 仅筛选匹配的记录，不会按相关性排序——如果你需要在 PostgreSQL 上实现自动相关性排序，可以考虑使用 [Scout 的数据库引擎](#database-engine)，它会为你处理排序。

如果你创建了跨多个列的复合全文索引，只需向 `whereFullText` 传入相同的列名数组，即可同时在这些列中搜索：

```php
$articles = Article::whereFullText(
    ['title', 'body'], 'web developer'
)->get();
```

`orWhereFullText` 方法可用于以 "or" 条件添加全文搜索子句。有关完整细节，请参阅[查询构造器文档](/php/docs/13.x/queries#full-text-where-clauses)。

<a id="semantic-vector-search" name="semantic-vector-search"></a>
## 语义 / 向量搜索

全文搜索依赖于关键词匹配——查询中的词必须（以某种形式）出现在数据中。语义搜索则采取了截然不同的方式：它使用 AI 生成的向量嵌入将文本的*语义*表示为数字数组，然后找出与查询语义最相似的结果。例如，搜索 "best wineries in Napa Valley" 可以召回一篇题为 "Top Vineyards to Visit" 的文章——即使两者的用词完全没有重合。

向量搜索的基本工作流程是：为每条内容生成一个向量嵌入（即数值数组）并与数据一同存储；然后在搜索时，为用户的查询生成向量嵌入，并找出向量空间中距离其最近的已存储向量嵌入。

> [!NOTE]
> 向量搜索需要 [Laravel AI SDK](/php/docs/13.x/ai-sdk)，并由 PostgreSQL（需要 `pgvector` 扩展）、MariaDB 11.7 或更高版本以及 MongoDB（需要 [Laravel MongoDB 扩展包](https://laravel.com/docs/13.x/mongodb)）提供支持。[Laravel Cloud](https://laravel.com/cloud) 上的所有 Postgres 数据库均已预装 `pgvector`。

<a id="generating-embeddings" name="generating-embeddings"></a>
### 生成向量嵌入

向量嵌入是一个高维数值数组（通常包含数百或数千个数字），用于表示一段文本的语义含义。你可以使用 Laravel `Stringable` 类上提供的 `toEmbeddings` 方法为字符串生成向量嵌入：

```php
use Illuminate\Support\Str;

$embedding = Str::of('Napa Valley has great wine.')->toEmbeddings();
```

若要一次性为多个输入生成向量嵌入——这比逐个生成更高效，因为只需向向量嵌入提供商发起一次 API 调用——请使用 `Embeddings` 类：

```php
use Laravel\Ai\Embeddings;

$response = Embeddings::for([
    'Napa Valley has great wine.',
    'Laravel is a PHP framework.',
])->generate();

$response->embeddings; // [[0.123, 0.456, ...], [0.789, 0.012, ...]]
```

有关配置向量嵌入提供商、自定义维度及缓存的更多详情，请参阅 [AI SDK 文档](/php/docs/13.x/ai-sdk#embeddings)。

<a id="storing-and-indexing-vectors" name="storing-and-indexing-vectors"></a>
### 存储与索引向量

要存储向量嵌入，请在数据库迁移中定义一个 `vector` 列，并指定与向量嵌入提供商输出相匹配的维度数（例如 OpenAI 的 `text-embedding-3-small` 模型为 1536 维）。你还应在该列上调用 `index` 以创建 HNSW（Hierarchical Navigable Small World）索引，这能大幅提升大型数据集上的相似度搜索速度：

```php
Schema::ensureVectorExtensionExists();

Schema::create('documents', function (Blueprint $table) {
    $table->id();
    $table->string('title');
    $table->text('content');
    $table->vector('embedding', dimensions: 1536)->index();
    $table->timestamps();
});
```

`Schema::ensureVectorExtensionExists` 方法可确保在创建数据表之前，你的 PostgreSQL 数据库已启用 `pgvector` 扩展。

在你的 Eloquent 模型上，使用 `AsVector` 类型转换（cast），以便 Laravel 自动处理 PHP 数组与数据库向量格式之间的转换：

```php
use Illuminate\Database\Eloquent\Casts\AsVector;

protected function casts(): array
{
    return [
        'embedding' => AsVector::class,
    ];
}
```

有关向量列和索引的更多详情，请参阅[数据库迁移文档](/php/docs/13.x/migrations#available-column-types)。

<a id="querying-by-similarity" name="querying-by-similarity"></a>
### 按相似度查询

为内容存储好向量嵌入后，你可以使用 `whereVectorSimilarTo` 方法搜索相似记录。该方法使用余弦相似度将给定向量与已存储的向量进行比较，过滤掉低于 `minSimilarity` 阈值的结果，并自动按相关性排序——最相似的记录排在最前面。该阈值应为介于 `0.0` 和 `1.0` 之间的数值，其中 `1.0` 表示两个向量完全相同：

```php
$documents = Document::query()
    ->whereVectorSimilarTo('embedding', $queryEmbedding, minSimilarity: 0.4)
    ->limit(10)
    ->get();
```

为了使用方便，当传入普通字符串而非向量嵌入数组时，Laravel 会自动使用你配置的向量嵌入提供商为你生成向量嵌入。这意味着你可以直接传入用户的搜索查询，而无需先手动将其转换为向量嵌入：

```php
$documents = Document::query()
    ->whereVectorSimilarTo('embedding', 'best wineries in Napa Valley')
    ->limit(10)
    ->get();
```

如果需要对向量查询进行更底层的控制，还可以使用 `whereVectorDistanceLessThan`、`selectVectorDistance` 和 `orderByVectorDistance` 方法。这些方法允许你直接基于距离值而非相似度得分进行查询、将计算出的距离作为结果列选出，或手动控制排序方式。有关完整细节，请参阅[查询构造器文档](/php/docs/13.x/queries#vector-similarity-clauses)和 [AI SDK 文档](/php/docs/13.x/ai-sdk#querying-embeddings)。

<a id="reranking-results" name="reranking-results"></a>
## 结果重排序

重排序（Reranking）是一种由 AI 模型根据每条结果与给定查询的语义相关度，对一组结果重新排序的技术。与需要预先计算并存储向量嵌入的向量搜索不同，重排序适用于任意文本集合——它以原始内容和查询作为输入，并返回按相关性排序的条目。

重排序特别适合作为快速初筛检索之后的第二阶段。例如，你可以先用全文搜索迅速将数千条记录缩小到前 50 个候选项，然后再利用重排序将最相关的结果排到最前面。这种“先检索后重排（retrieve then rerank）”的模式兼顾了速度与语义准确性。

你可以使用 `Reranking` 类对字符串数组进行重排序：

```php
use Laravel\Ai\Reranking;

$response = Reranking::of([
    'Django is a Python web framework.',
    'Laravel is a PHP web application framework.',
    'React is a JavaScript library for building user interfaces.',
])->rerank('PHP frameworks');

$response->first()->document; // "Laravel is a PHP web application framework."
```

Laravel 集合还提供了一个 `rerank` 宏，它接受一个字段名（或闭包）和查询字符串，从而可以轻松地对 Eloquent 查询结果进行重排序：

```php
$articles = Article::all()
    ->rerank('body', 'Laravel tutorials');
```

有关配置重排序提供商及可用选项的完整细节，请参阅 [AI SDK 文档](/php/docs/13.x/ai-sdk#reranking)。

<a id="laravel-scout" name="laravel-scout"></a>
## Laravel Scout

上面介绍的搜索技术都是你在代码中直接调用的查询构造器方法。[Laravel Scout](/php/docs/13.x/scout) 则采用了另一种方式：它提供了一个 `Searchable` Trait，你可以将其添加到 Eloquent 模型中，Scout 会在记录创建、更新和删除时自动保持搜索索引同步。当你希望模型始终保持可搜索状态而不想手动管理索引更新时，这种方式尤为便捷。

<a id="database-engine" name="database-engine"></a>
### 数据库引擎

Scout 内置的数据库引擎直接针对你现有的数据库执行全文搜索和 `LIKE` 搜索——无需外部服务或额外的基础设施。只需将 `Searchable` Trait 添加到你的模型中，并定义一个返回需要被搜索的列的 `toSearchableArray` 方法即可。

你可以使用 PHP 属性（attribute）来控制每一列的搜索策略。`SearchUsingFullText` 将使用数据库的全文索引，`SearchUsingPrefix` 仅从字符串开头进行匹配（`example%`），而未添加任何属性的列则默认使用两侧带通配符的 `LIKE` 策略（`%example%`）：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Laravel\Scout\Attributes\SearchUsingFullText;
use Laravel\Scout\Attributes\SearchUsingPrefix;
use Laravel\Scout\Searchable;

class Article extends Model
{
    use Searchable;

    #[SearchUsingPrefix(['id'])]
    #[SearchUsingFullText(['title', 'body'])]
    public function toSearchableArray(): array
    {
        return [
            'id' => $this->id,
            'title' => $this->title,
            'body' => $this->body,
        ];
    }
}
```

> [!WARNING]
> 在指定某列使用全文查询约束之前，请确保该列已经配置了[全文索引](/php/docs/13.x/migrations#available-index-types)。

添加该 Trait 后，你就可以使用 Scout 的 `search` 方法搜索模型。即使在 PostgreSQL 上，Scout 的数据库引擎也会自动按相关性对结果进行排序：

```php
$articles = Article::search('Laravel')->get();
```

当你的搜索需求较为适中，且希望享受 Scout 自动同步索引的便利而不想部署外部服务时，数据库引擎是一个极佳的选择。它能够很好地处理最常见的搜索用例，包括过滤、分页以及软删除记录处理。有关完整细节，请参阅 [Scout 文档](/php/docs/13.x/scout#database-engine)。

在 PostgreSQL 上，Scout 还支持基于存储 `tsvector` 列和 `pg_trgm` 扩展的[加权全文搜索与拼写容错](/php/docs/13.x/scout#postgresql-full-text-search)。

<a id="third-party-engines" name="third-party-engines"></a>
### 第三方引擎

Scout 还支持第三方搜索引擎，例如 [Algolia](https://www.algolia.com/)、[Meilisearch](https://www.meilisearch.com) 和 [Typesense](https://typesense.org)。这些专用的搜索服务提供拼写容错、分面过滤、地理位置搜索和自定义排序规则等高级功能——在超大规模场景下，或当你需要高度打磨的“边输入边搜索（search-as-you-type）”体验时，这些功能会变得至关重要。

由于 Scout 为其所有驱动提供了统一的 API，日后从数据库引擎切换到第三方引擎只需极少的代码改动。你可以先从数据库引擎起步，只有当应用需求超出现有数据库的能力范围时，再迁移至第三方服务。

有关配置第三方引擎的完整细节，请参阅 [Scout 文档](/php/docs/13.x/scout)。

> [!NOTE]
> 许多应用程序根本不需要外部搜索引擎。本页介绍的内置技术已经覆盖了绝大多数使用场景。
<a id="combining-techniques" name="combining-techniques"></a>
## 组合使用技术

本页介绍的搜索技术并非互斥——将它们组合使用往往能获得最佳效果。以下是两个常见模式，展示了这些工具如何协同工作。

**全文检索 + 重排序**

使用全文搜索快速将大型数据集缩小为候选集，然后应用重排序，按语义相关性对这些候选结果进行排序。这使你能够兼具数据库原生全文搜索的速度与 AI 驱动的相关性评分的准确性：

```php
$articles = Article::query()
    ->whereFullText('body', $request->input('query'))
    ->limit(50)
    ->get()
    ->rerank('body', $request->input('query'), limit: 10);
```

**向量搜索 + 传统过滤条件**

将向量相似度与标准的 `where` 子句相结合，将语义搜索的范围限定在部分记录子集内。当你需要基于语义进行搜索，同时又需要按归属关系、分类或任何其他属性限制结果时，这种方式非常有用：

```php
$documents = Document::query()
    ->where('team_id', $user->team_id)
    ->whereVectorSimilarTo('embedding', $request->input('query'))
    ->limit(10)
    ->get();
```
