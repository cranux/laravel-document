# 发布说明

- [版本规范](#versioning-scheme)
- [支持策略](#support-policy)
- [Laravel 13](#laravel-13)

<a id="versioning-scheme" name="versioning-scheme"></a>
## 版本规范

Laravel 及其其他官方扩展包均遵循[语义化版本规范](https://semver.org)。框架的主版本每年发布一次（大约在第一季度），而次版本和补丁版本每周都可能发布。次版本和补丁版本**绝不**应包含破坏性变更。

在你的应用或扩展包中引用 Laravel 框架或其组件时，应始终使用诸如 `^13.0` 的版本约束，因为 Laravel 的主版本确实包含破坏性变更。不过，我们始终致力于确保你能够在一天甚至更短的时间内完成向新主版本的升级。

<a id="named-arguments" name="named-arguments"></a>
#### 命名参数

[命名参数](https://www.php.net/manual/en/functions.arguments.php#functions.named-arguments)不在 Laravel 的向后兼容性保障范围内。为了改进 Laravel 代码库，我们可能会在必要时重命名函数参数。因此，在调用 Laravel 方法时使用命名参数应保持谨慎，并知晓参数名称未来可能会发生变更。

<a id="support-policy" name="support-policy"></a>
## 支持策略

对于所有 Laravel 版本，我们提供为期 18 个月的错误修复和为期 2 年的安全修复。对于所有其他附属库，仅最新的主版本会接收错误修复。此外，请查看 [Laravel 支持的](/php/docs/13.x/database#introduction)数据库版本。

<div class="overflow-auto">

| 版本 | PHP (*) | 发布日期 | 错误修复截止 | 安全修复截止 |
| ------- |-----------| ------------------- | ------------------- | -------------------- |
| 10 | 8.1 - 8.3 | 2023 年 2 月 14 日 | 2024 年 8 月 6 日 | 2025 年 2 月 4 日 |
| 11 | 8.2 - 8.4 | 2024 年 3 月 12 日 | 2025 年 9 月 3 日 | 2026 年 3 月 12 日 |
| 12 | 8.2 - 8.5 | 2025 年 2 月 24 日 | 2026 年 8 月 13 日 | 2027 年 2 月 24 日 |
| 13 | 8.3 - 8.5 | 2026 年 3 月 17 日 | 2027 年第三季度 | 2028 年 3 月 17 日 |

</div>

<div class="version-colors">
    <div class="end-of-life">
        <div class="color-box"></div>
        <div>生命周期结束</div>
    </div>
    <div class="security-fixes">
        <div class="color-box"></div>
        <div>仅提供安全修复</div>
    </div>
</div>

(*) 支持的 PHP 版本

<a id="laravel-13" name="laravel-13"></a>
## Laravel 13

Laravel 13 延续了 Laravel 的年度发布节奏，重点关注 AI 原生工作流、更可靠的默认配置以及更具表达力的开发者 API。此版本包含官方 AI 原语、JSON:API 资源、语义 / 向量搜索能力，以及队列、缓存和安全性方面的持续改进。

<a id="minimal-breaking-changes" name="minimal-breaking-changes"></a>
### 最小化破坏性变更

在本发布周期中，我们的核心重点之一就是尽量减少破坏性变更。相反，我们致力于在全年持续交付不会破坏现有应用的体验改进。

因此，就升级成本而言，Laravel 13 是一次相对轻量级的更新，同时依然带来了大量新特性。有鉴于此，大多数 Laravel 应用无需修改太多应用代码即可升级到 Laravel 13。

<a id="php-8" name="php-8"></a>
### PHP 8.3

Laravel 13.x 要求最低 PHP 版本为 8.3。

<a id="ai-sdk" name="ai-sdk"></a>
### Laravel AI SDK

Laravel 13 引入了官方的 [Laravel AI SDK](https://laravel.com/ai)，为文本生成、支持工具调用的 Agent、向量嵌入（Embeddings）、音频、图像以及向量存储集成提供了统一的 API。

借助 AI SDK，你可以构建与模型提供商解耦的 AI 功能，同时保持一致的 Laravel 原生开发体验。

例如，只需一次调用即可向基础 Agent 发起提示：

```php
use App\Ai\Agents\SalesCoach;

$response = SalesCoach::make()->prompt('Analyze this sales transcript...');

return (string) $response;
```

Laravel AI SDK 还可以生成图像、音频和向量嵌入：

对于视觉生成场景，SDK 提供了简洁的 API，可根据自然语言提示词生成图像：

```php
use Laravel\Ai\Image;

$image = Image::of('A donut sitting on the kitchen counter')->generate();

$rawContent = (string) $image;
```

对于语音交互体验，你可以将文本合成为自然流畅的音频，用于语音助手、旁白和无障碍功能：

```php
use Laravel\Ai\Audio;

$audio = Audio::of('I love coding with Laravel.')->generate();

$rawContent = (string) $audio;
```

而对于语义搜索和检索工作流，你可以直接从字符串生成向量嵌入：

```php
use Illuminate\Support\Str;

$embeddings = Str::of('Napa Valley has great wine.')->toEmbeddings();
```

<a id="json-api" name="json-api"></a>
### JSON:API 资源

Laravel 现已内置官方的 [JSON:API 资源](/php/docs/13.x/eloquent-resources#jsonapi-resources)，让你能够轻松返回符合 JSON:API 规范的响应。

JSON:API 资源可处理资源对象序列化、关联关系包含（Relationship Inclusion）、稀疏字段集（Sparse Fieldsets）、链接以及符合 JSON:API 规范的响应头。

<a id="request-forgery-protection" name="request-forgery-protection"></a>
### 请求伪造防护

在安全性方面，Laravel 的[请求伪造防护](/php/docs/13.x/csrf#preventing-csrf-requests)中间件得到了增强并正式命名为 `PreventRequestForgery`，在保留与基于令牌的 CSRF 防护兼容性的同时，增加了基于来源（Origin）的请求验证。

<a id="queue-routing" name="queue-routing"></a>
### 队列路由

Laravel 13 通过 `Queue::route(...)` 新增了[按类配置队列路由](/php/docs/13.x/queues#queue-routing)的功能，使你能够在统一的位置为特定任务定义默认的队列 / 连接路由规则：

```php
Queue::route(ProcessPodcast::class, connection: 'redis', queue: 'podcasts');
```

<a id="php-attributes" name="php-attributes"></a>
### 扩展的 PHP 注解（Attributes）

Laravel 13 在整个框架中继续扩展官方 PHP 注解（Attribute）支持，使常见的配置和行为声明更具声明式特征，并与你的类和方法紧密共处。

值得关注的新增功能包括控制器和授权注解，如 [`#[Middleware]`](/php/docs/13.x/controllers#controller-middleware) 和 [`#[Authorize]`](/php/docs/13.x/controllers#authorization-attributes)，以及面向队列的任务控制注解，如 [`#[Tries]`](/php/docs/13.x/queues#max-job-attempts-and-timeout)、[`#[Backoff]`](/php/docs/13.x/queues#dealing-with-failed-jobs)、[`#[Timeout]`](/php/docs/13.x/queues#max-job-attempts-and-timeout) 和 [`#[FailOnTimeout]`](/php/docs/13.x/queues#failing-on-timeout)。

例如，现在可以直接在类和方法上声明控制器中间件和策略检查：

```php
<?php

namespace App\Http\Controllers;

use App\Models\Comment;
use App\Models\Post;
use Illuminate\Routing\Attributes\Controllers\Authorize;
use Illuminate\Routing\Attributes\Controllers\Middleware;

#[Middleware('auth')]
class CommentController
{
    #[Middleware('subscribed')]
    #[Authorize('create', [Comment::class, 'post'])]
    public function store(Post $post)
    {
        // ...
    }
}
```

此外，Eloquent、事件、通知、验证、测试和资源序列化 API 中也引入了更多注解，让你在框架的更多领域都能使用一致的注解优先方案。

<a id="cache-touch" name="cache-touch"></a>
### 缓存 TTL 续期

Laravel 现已包含 [`Cache::touch(...)`](/php/docs/13.x/cache)，可让你在不读取和重新存储缓存值的情况下延长现有缓存项的 TTL。

<a id="semantic-search" name="semantic-search"></a>
### 语义 / 向量搜索

Laravel 13 通过原生向量查询支持、嵌入工作流以及相关 API 进一步深化了语义搜索能力，详情请参阅[搜索](/php/docs/13.x/search#semantic-vector-search)、[查询](/php/docs/13.x/queries#vector-similarity-clauses)和 [AI SDK](/php/docs/13.x/ai-sdk#embeddings) 文档。

这些特性让你能够轻松使用 PostgreSQL + `pgvector` 构建 AI 驱动的搜索体验，包括针对直接从字符串生成的向量嵌入进行相似度搜索。

例如，你可以直接通过查询构造器运行语义相似度搜索：

```php
$documents = DB::table('documents')
    ->whereVectorSimilarTo('embedding', 'Best wineries in Napa Valley')
    ->limit(10)
    ->get();
```
