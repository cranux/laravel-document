# Laravel AI SDK

- [简介](#introduction)
- [安装](#installation)
    - [配置](#configuration)
    - [自定义基础 URL](#custom-base-urls)
    - [OpenAI 兼容提供商](#openai-compatible-providers)
    - [按需提供商](#on-demand-providers)
    - [提供商支持](#provider-support)
- [智能体](#agents)
    - [发送提示词](#prompting)
    - [对话上下文](#conversation-context)
    - [结构化输出](#structured-output)
    - [附件](#attachments)
    - [流式输出](#streaming)
    - [事件广播](#broadcasting)
    - [队列化](#queueing)
    - [工具](#tools)
    - [延迟加载工具](#deferred-tool-loading)
    - [文件存储工具](#file-storage-tools)
    - [MCP 工具](#mcp-tools)
    - [技能](#skills)
    - [提供商工具](#provider-tools)
    - [子智能体](#sub-agents)
    - [中间件](#middleware)
    - [匿名智能体](#anonymous-agents)
    - [智能体配置](#agent-configuration)
    - [提供商选项](#provider-options)
    - [提示词缓存](#prompt-caching)
- [人工工具审批](#human-tool-approval)
    - [完整审批流程](#complete-approval-flow)
- [图像](#images)
- [音频（TTS）](#audio)
- [音频转录（STT）](#transcription)
- [文本摘要](#text-summarization)
- [向量嵌入](#embeddings)
    - [多模态向量嵌入](#multimodal-embeddings)
    - [查询向量嵌入](#querying-embeddings)
    - [缓存向量嵌入](#caching-embeddings)
- [重排序](#reranking)
    - [重排序集合](#reranking-collections)
- [分类](#classification)
    - [图像分类](#classifying-images)
    - [是或否决策](#yes-or-no-decisions)
    - [从集合中选择](#choosing-from-collections)
- [文件](#files)
    - [在对话中使用已存储的文件](#using-stored-files-in-conversations)
- [向量存储](#vector-stores)
    - [向存储中添加文件](#adding-files-to-stores)
- [用量统计](#usage)
- [故障转移](#failover)
- [测试](#testing)
    - [智能体](#testing-agents)
    - [图像](#testing-images)
    - [音频](#testing-audio)
    - [音频转录](#testing-transcriptions)
    - [向量嵌入](#testing-embeddings)
    - [重排序](#testing-reranking)
    - [分类](#testing-classification)
    - [文件](#testing-files)
    - [向量存储](#testing-vector-stores)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel AI SDK](https://github.com/laravel/ai) 提供了统一且富有表现力的 API，用于与 OpenAI、Anthropic、Gemini 等 AI 提供商进行交互。借助 AI SDK，你可以构建带有工具和结构化输出的智能体、生成图像、合成与转录音频、创建向量嵌入等——所有这些都通过一致且符合 Laravel 风格的接口实现。

<a id="installation" name="installation"></a>
## 安装

你可以通过 Composer 安装 Laravel AI SDK：

```shell
composer require laravel/ai
```

接下来，你应该使用 `vendor:publish` Artisan 命令发布 AI SDK 的配置文件和数据库迁移文件：

```shell
php artisan vendor:publish --provider="Laravel\Ai\AiServiceProvider"
```

最后，你应该运行应用程序的数据库迁移。这将创建 AI SDK 用于支持其对话存储的 `agent_conversations` 和 `agent_conversation_messages` 表：

```shell
php artisan migrate
```

<a id="configuration" name="configuration"></a>
### 配置

你可以在应用程序的 `config/ai.php` 配置文件中定义 AI 提供商凭证，或者在应用程序的 `.env` 文件中将其定义为环境变量：

```ini
ANTHROPIC_API_KEY=
AZURE_OPENAI_API_KEY=
COHERE_API_KEY=
DEEPSEEK_API_KEY=
ELEVENLABS_API_KEY=
GEMINI_API_KEY=
GROQ_API_KEY=
MISTRAL_API_KEY=
OLLAMA_API_KEY=
OPENAI_API_KEY=
OPENAI_COMPATIBLE_API_KEY=
OPENAI_COMPATIBLE_URL=
OPENROUTER_API_KEY=
JINA_API_KEY=
TYPESAFE_API_KEY=
VOYAGEAI_API_KEY=
XAI_API_KEY=
```

用于文本、图像、音频、转录和向量嵌入的默认模型也可以在应用程序的 `config/ai.php` 配置文件中进行配置。

<a id="custom-base-urls" name="custom-base-urls"></a>
### 自定义基础 URL

默认情况下，Laravel AI SDK 会直接连接到每个提供商的公共 API 端点。但是，你可能需要通过不同的端点路由请求——例如，在使用代理服务集中管理 API 密钥、实现限流或通过企业网关路由流量时。

你可以通过在提供商配置中添加 `url` 参数来配置自定义基础 URL：

```php
'providers' => [
    'openai' => [
        'driver' => 'openai',
        'key' => env('OPENAI_API_KEY'),
        'url' => env('OPENAI_URL'),
    ],

    'anthropic' => [
        'driver' => 'anthropic',
        'key' => env('ANTHROPIC_API_KEY'),
        'url' => env('ANTHROPIC_URL'),
    ],
],
```

这在通过代理服务（例如 LiteLLM 或 Azure OpenAI Gateway）路由请求或使用备用端点时非常有用。

以下提供商支持自定义基础 URL：OpenAI、Anthropic、Gemini、Groq、Cohere、DeepSeek、xAI、OpenRouter 和 TypeSafe。

<a id="openai-compatible-providers" name="openai-compatible-providers"></a>
### OpenAI 兼容提供商

如果你使用的是与 OpenAI 兼容的 API（例如 LM Studio、vLLM、Together、Fireworks 或本地网关），可以配置一个 `openai-compatible` 提供商。`url` 选项是必需的，而 `key` 选项是可选的，存在时将作为 Bearer 令牌发送：

```php
'providers' => [
    'local' => [
        'driver' => 'openai-compatible',
        'url' => env('LOCAL_AI_URL'),
        'key' => env('LOCAL_AI_API_KEY'),
    ],
],
```

配置完成后，你可以像使用其他任何提供商一样使用该已命名的提供商：

```php
agent()->prompt('What is Laravel?', provider: 'local', model: 'local-model');
```

你还可以为该提供商配置默认文本模型，这样就无需显式传递模型：

```php
'local' => [
    'driver' => 'openai-compatible',
    'url' => env('LOCAL_AI_URL'),
    'key' => env('LOCAL_AI_API_KEY'),
    'models' => [
        'text' => [
            'default' => env('LOCAL_AI_MODEL'),
        ],
    ],
],
```

通过在提供商配置中定义 `headers` 数组，你可以为该提供商的每个传出请求添加自定义 HTTP 请求头。当端点在 Bearer 令牌之外还需要额外的身份标识或认证请求头时，这非常有用：

```php
'local' => [
    'driver' => 'openai-compatible',
    'url' => env('LOCAL_AI_URL'),
    'key' => env('LOCAL_AI_API_KEY'),
    'headers' => [
        'X-Tenant-Id' => env('LOCAL_AI_TENANT_ID'),
    ],
],
```

OpenAI 兼容提供商支持文本生成、流式输出、工具、结构化输出、图像附件、向量嵌入、音频转录和分类。如果你的端点需要额外的请求体字段，请使用[提供商选项](#provider-options)来提供。

<a id="openai-compatible-embeddings" name="openai-compatible-embeddings"></a>
#### OpenAI 兼容向量嵌入

由于任意端点没有已知的模型列表，你必须配置一个默认的向量嵌入模型，才能在 OpenAI 兼容提供商中使用 `embeddings()`。你还可以配置一个固定的维度值；如果省略，请求将在不带 `dimensions` 参数的情况下发送，并使用模型的原生维度。

```php
'local' => [
    'driver' => 'openai-compatible',
    'url' => env('LOCAL_AI_URL'),
    'key' => env('LOCAL_AI_API_KEY'),
    'models' => [
        'embeddings' => [
            'default' => 'text-embedding-qwen3-embedding-0.6b',
            'dimensions' => 1024, // optional
        ],
    ],
],
```

<a id="openai-compatible-transcriptions" name="openai-compatible-transcriptions"></a>
#### OpenAI 兼容音频转录

同样，你必须配置一个默认的转录模型，才能在 OpenAI 兼容提供商中使用 `Transcription`。音频将作为标准 multipart 请求上传到端点的 `/audio/transcriptions` 路由：

```php
'local' => [
    'driver' => 'openai-compatible',
    'url' => env('LOCAL_AI_URL'),
    'key' => env('LOCAL_AI_API_KEY'),
    'models' => [
        'transcription' => [
            'default' => 'whisper-1',
        ],
    ],
],
```

> [!NOTE]
> OpenAI 兼容提供商和 Groq 提供商不支持说话人分离（diarization）。在使用这些提供商时调用 `diarize` 方法将抛出异常。

<a id="openai-compatible-classification" name="openai-compatible-classification"></a>
#### OpenAI 兼容分类

如果你的端点实现了 OpenAI 的 decisions 端点，你可以将[分类](#classification)功能与 OpenAI 兼容提供商配合使用。SDK 会将问题发送到端点的 `/decisions` 路由，并支持[图像附件](#classifying-images)。由于 SDK 不知道你的端点支持哪些模型，请配置一个默认分类模型或向 `classify` 方法传递一个模型：

```php
'local' => [
    'driver' => 'openai-compatible',
    'url' => env('LOCAL_AI_URL'),
    'key' => env('LOCAL_AI_API_KEY'),
    'models' => [
        'classification' => [
            'default' => env('LOCAL_AI_MODEL'),
        ],
    ],
],
```

<a id="on-demand-providers" name="on-demand-providers"></a>
### 按需提供商

有时你可能需要使用未在应用程序配置文件中定义的提供商凭证，例如在多租户应用程序中为每个租户存储在数据库中的 API 密钥。你可以使用 `Ai::build` 方法从配置数组创建一个提供商。该数组应具有与应用程序 `config/ai.php` 配置文件中提供商条目相同的结构：

```php
use App\Ai\Agents\SalesCoach;
use Laravel\Ai\Ai;

$response = (new SalesCoach)->prompt('Analyze this sales transcript...', provider: [
    Ai::build([
        'driver' => 'anthropic',
        'key' => $user->anthropic_key,
    ]),
]);
```

按需提供商可用于任何接受提供商的地方，包括[故障转移](#failover)列表以及生成图像、音频、转录和向量嵌入时。要为按需提供商指定模型，请在其配置中包含 `models` 数组：

```php
$response = (new SalesCoach)->prompt('Analyze this sales transcript...', provider: [
    Ai::build(['driver' => 'anthropic', 'key' => $user->anthropic_key]),
    Ai::build([
        'driver' => 'openai',
        'key' => $user->openai_key,
        'models' => ['text' => ['default' => 'gpt-6']],
    ]),
]);
```

当智能体应始终使用按需提供商时，你可以从智能体的 `provider` 方法中返回该提供商。由于提供商会在使用智能体时重新构建，因此这种方法也非常适合[队列化的](#queueing)智能体：

```php
use Laravel\Ai\Ai;
use Laravel\Ai\Providers\Provider;

public function provider(): Provider
{
    return Ai::build($this->user->aiConfiguration());
}
```

> [!NOTE]
> 如上例所示，你应该在数组中传递按需提供商。如果你在按需提供商的配置数组中为其指定了 `name`，则该名称不可与内置提供商或 `config/ai.php` 配置文件中定义的提供商相同。

<a id="provider-support" name="provider-support"></a>
### 提供商支持

AI SDK 在其各项功能中支持多种提供商。下表总结了每项功能可用的提供商：

<div class="overflow-auto">

| 功能 | 提供商 |
|---|---|
| 文本 | OpenAI, OpenAI Compatible, Anthropic, Gemini, Azure, Bedrock, Groq, xAI, DeepSeek, Mistral, Ollama, OpenRouter, Cohere |
| 图像 | OpenAI, Gemini, xAI, Azure, Bedrock, OpenRouter |
| TTS | OpenAI, ElevenLabs, Gemini, Mistral, OpenRouter |
| STT | OpenAI, OpenAI Compatible, ElevenLabs, Groq, Mistral, Gemini, OpenRouter |
| 向量嵌入 | OpenAI, OpenAI Compatible, Gemini, Azure, Bedrock, Cohere, Mistral, Jina, VoyageAI, Ollama, OpenRouter |
| 重排序 | Cohere, Jina, VoyageAI, Bedrock, OpenRouter |
| 分类 | OpenAI, OpenAI Compatible, Gemini, TypeSafe, OpenRouter |
| 文件 | OpenAI, Anthropic, Gemini, Azure, OpenRouter |

</div>

你可以在整个代码中使用 `Laravel\Ai\Enums\Lab` 枚举来引用提供商，而无需使用纯字符串：

```php
use Laravel\Ai\Enums\Lab;

Lab::Anthropic;
Lab::OpenAI;
Lab::OpenAICompatible;
Lab::Gemini;
// ...
```

<a id="agents" name="agents"></a>
## 智能体

在 Laravel AI SDK 中，智能体（Agent）是与 AI 提供商交互的基本构建块。每个智能体都是一个专用的 PHP 类，封装了与大语言模型交互所需的指令、对话上下文、工具和输出模式（Schema）。你可以将智能体视为一个专业助手——如销售教练、文档分析器、客服机器人——只需配置一次，即可在应用程序中按需向其发送提示词。

你可以通过 `make:agent` Artisan 命令创建智能体：

```shell
php artisan make:agent SalesCoach

php artisan make:agent SalesCoach --structured
```

在生成的智能体类中，你可以定义系统提示词/指令、消息上下文、可用工具以及输出模式（如适用）：

```php
<?php

namespace App\Ai\Agents;

use App\Ai\Tools\RetrievePreviousTranscripts;
use App\Models\History;
use App\Models\User;
use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\Conversational;
use Laravel\Ai\Contracts\HasStructuredOutput;
use Laravel\Ai\Contracts\HasTools;
use Laravel\Ai\Messages\Message;
use Laravel\Ai\Promptable;
use Stringable;

class SalesCoach implements Agent, Conversational, HasTools, HasStructuredOutput
{
    use Promptable;

    public function __construct(public User $user) {}

    /**
     * Get the instructions that the agent should follow.
     */
    public function instructions(): Stringable|string
    {
        return 'You are a sales coach, analyzing transcripts and providing feedback and an overall sales strength score.';
    }

    /**
     * Get the list of messages comprising the conversation so far.
     */
    public function messages(): iterable
    {
        return History::where('user_id', $this->user->id)
            ->latest()
            ->limit(50)
            ->get()
            ->reverse()
            ->map(function ($message) {
                return new Message($message->role, $message->content);
            })->all();
    }

    /**
     * Get the tools available to the agent.
     *
     * @return Tool[]
     */
    public function tools(): iterable
    {
        return [
            new RetrievePreviousTranscripts,
        ];
    }

    /**
     * Get the agent's structured output schema definition.
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'feedback' => $schema->string()->required(),
            'score' => $schema->integer()->min(1)->max(10)->required(),
        ];
    }
}
```

<a id="prompting" name="prompting"></a>
### 发送提示词

要向智能体发送提示词，请先使用 `make` 方法或常规实例化创建一个实例，然后调用 `prompt`：

```php
$response = (new SalesCoach)
    ->prompt('Analyze this sales transcript...');

return (string) $response;
```

`make` 方法会从容器中解析你的智能体，从而支持自动依赖注入。你也可以向智能体的构造函数传递参数：

```php
$agent = SalesCoach::make(user: $user);
```

通过向 `prompt` 方法传递额外参数，你可以在发送提示词时覆盖默认的提供商、模型或 HTTP 超时时间：

```php
$response = (new SalesCoach)->prompt(
    'Analyze this sales transcript...',
    provider: Lab::Anthropic,
    model: 'claude-sonnet-5',
    timeout: 120,
);
```

<a id="raw-http-responses" name="raw-http-responses"></a>
#### 原始 HTTP 响应

文本生成智能体返回的每个响应都会通过 `raw` 属性公开底层提供商 API 调用的原始 HTTP 响应。这使你可以访问不包含在 AI SDK 通用响应中的提供商特定信息——例如限流响应头、请求 ID 或其他精确的载荷字段：

```php
$response = (new SalesCoach)->prompt('Analyze this sales transcript...');

$response->raw; // Illuminate\Http\Client\Response|null

$response->raw->header('X-RateLimit-Remaining-Requests');
$response->raw->json('id');
```

在工具调用循环中，每一步都会保留各自请求的原始响应：

```php
foreach ($response->steps as $step) {
    $step->raw?->header('X-RateLimit-Remaining-Requests');
}
```

图像、音频转录、向量嵌入、重排序、分类和文件响应也公开了相同的 `raw` 属性。例如，你可以读取 OpenRouter 为请求报告的费用：

```php
use Laravel\Ai\Embeddings;

$response = Embeddings::for(['Hello world'])->generate(provider: 'openrouter');

$response->raw?->json('usage.cost');
```

> **注意：** 当流式传输响应、使用 Bedrock 提供商（它通过 AWS SDK 而不是 HTTP 客户端执行 API 调用）、完全从[缓存](#caching-embeddings)提供的向量嵌入、序列化响应以及伪造响应（除非通过 `withRawResponse` 显式提供）时，`raw` 属性为 `null`。

<a id="conversation-context" name="conversation-context"></a>
### 对话上下文

如果你的智能体实现了 `Conversational` 接口，你可以使用 `messages` 方法返回先前的对话上下文（如适用）：

```php
/**
 * Get the list of messages comprising the conversation so far.
 */
public function messages(): iterable
{
    return $this->user->history()
        ->latest()
        ->limit(50)
        ->get()
        ->reverse()
        ->map(fn ($message) => new Message(
            $message->role, $message->content,
        ))->all();
}
```

如果你的智能体没有实现 `Conversational` 接口，你可以使用 `withMessages` 方法为单次运行提供对话历史记录，例如由应用程序前端提交的历史记录：

```php
use Laravel\Ai\Messages\Message;

$response = (new SalesCoach)
    ->withMessages([
        new Message('user', 'Analyze this sales transcript...'),
        new Message('assistant', 'The rep never asked for the close.'),
    ])
    ->prompt('What should they say next time?');
```

实现了 `Conversational` 接口的智能体会自行加载其历史记录，因此同时结合这两种方式将会抛出 `LogicException`。

<a id="remembering-conversations" name="remembering-conversations"></a>
#### 记住对话

> **警告：** 在使用 `RemembersConversations` Trait 之前，你应该使用 `vendor:publish` Artisan 命令发布并运行 AI SDK 数据库迁移。这些数据库迁移将创建存储对话所需的数据库表。

如果你希望 Laravel 自动为你的智能体存储和检索对话历史记录，可以使用 `RemembersConversations` Trait。该 Trait 提供了一种简单的方式来将对话消息持久化到数据库，而无需手动实现 `Conversational` 接口：

```php
<?php

namespace App\Ai\Agents;

use Laravel\Ai\Concerns\RemembersConversations;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\Conversational;
use Laravel\Ai\Promptable;

class SalesCoach implements Agent, Conversational
{
    use Promptable, RemembersConversations;

    /**
     * Get the instructions that the agent should follow.
     */
    public function instructions(): string
    {
        return 'You are a sales coach...';
    }
}
```

在使用 `RemembersConversations` Trait 时，请勿在智能体类中手动定义 `messages` 方法。如果存在 `messages` 方法，它将优先于该 Trait 的实现，从而不会从数据库加载对话历史记录。

要为用户开启新对话，请在发送提示词之前调用 `forUser` 方法：

```php
$response = (new SalesCoach)->forUser($user)->prompt('Hello!');

$conversationId = $response->conversationId;
```

响应中会返回对话 ID，可将其存储以供日后引用。如果你想使用 Eloquent 检索用户的所有对话，可以将 `HasConversations` Trait 添加到你的用户模型中：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Laravel\Ai\Concerns\HasConversations;

class User extends Authenticatable
{
    use HasConversations;
}
```

将该 Trait 添加到模型后，你可以通过 `conversations` 关联关系检索和查询用户的对话：

```php
$conversations = $user->conversations()
    ->latest('updated_at')
    ->paginate(20);
```

要继续现有对话，请使用 `continue` 方法：

```php
$response = (new SalesCoach)
    ->continue($conversationId, as: $user)
    ->prompt('Tell me more about that.');
```

`continueOrStart` 方法可用于继续给定的对话，或者在给定 ID 为 `null` 时开启新对话：

```php
$response = (new SalesCoach)
    ->continueOrStart($conversationId, as: $user)
    ->prompt('Hello!');
```

使用 `RemembersConversations` Trait 时，发送提示词会自动加载先前的消息并将其包含在对话上下文中。每次交互后，新消息（包括用户消息和助手消息）都会自动存储。每个响应还包含已存储的对话和消息的 ID：

```php
$response->conversationId;
$response->userMessageId;
$response->assistantMessageId;
```
<a id="conversation-participants" name="conversation-participants"></a>
#### 对话参与者

虽然用户是最常见的对话参与者，但对话也可以属于任何 Eloquent 模型。使用 `forParticipant` 方法可以为其他类型的模型开启对话：

```php
$response = (new SalesCoach)
    ->forParticipant($team)
    ->prompt('Review our latest sales results.');
```

参与者的多态类型（morph class）和主键会随对话一起存储。因此，具有相同主键的不同类型模型（例如 ID 为 `1` 的 `User` 和 ID 为 `1` 的 `Team`）拥有各自独立的对话历史。`forUser` 方法是 `forParticipant` 的别名。

你可以使用 `continueLastConversation` 方法继续该参与者与智能体的最近一次对话。对话的作用域限定在当前智能体范围内，因此只有该智能体参与过的对话才会被继续：

```php
$response = (new SalesCoach)
    ->continueLastConversation($team)
    ->prompt('Tell me more about that.');
```

继续某段特定对话时，请将参与者传递给 `continue` 方法：

```php
$response = (new SalesCoach)
    ->continue($conversationId, as: $team)
    ->prompt('Tell me more about that.');
```

可以将 `HasConversations` Trait 添加到任何参与对话的 Eloquent 模型中。由此产生的 `conversations` 关联关系是一个作用域限定在该模型类型和主键上的多态关联。你还可以通过其反向关联访问拥有该对话的参与者：

```php
$conversations = $team->conversations;

$participant = $conversation->participant;
```

如果你的应用使用了多种参与者模型类型，建议定义一个 [Eloquent 多态映射](/php/docs/13.x/eloquent-relationships#custom-polymorphic-types)，这样存储的参与者类型就不会与你的模型类名强耦合。

> [!WARNING]
> `continue` 和 `continueOrStart` 方法不会验证给定参与者是否拥有该对话。在继续对话之前，你的应用应当自行授权验证对该对话的访问权限。

<a id="inspecting-stored-conversations" name="inspecting-stored-conversations"></a>
#### 检查已存储的对话

向用户展示对话时，你通常需要消息 ID、时间戳和工具调用等详细信息。你可以从服务容器中解析对话存储来读取已存储的消息，而无需直接查询 AI SDK 的数据表：

```php
use Laravel\Ai\Contracts\ConversationStore;

$store = app(ConversationStore::class);
```

消息使用游标按最新优先的顺序分页，并作为 `StoredMessage` 实例返回，其中包含每条消息的 ID、时间戳、用量、元数据和附件：

```php
$messages = $store->paginateConversationMessages($conversationId, perPage: 25);

foreach ($messages as $message) {
    $message->id;
    $message->role;
    $message->content;
    $message->createdAt;
    $message->usage;
    $message->status;
}
```

每个回合由一条用户提示词和助手的回复组成，并以步骤列表的形式存储。一个步骤对应向模型提供方发起的一次请求，因此模型调用工具的回合会包含多个步骤。每个工具结果都会记录在产生该结果的工具调用上。`toolCalls`、`providerToolCalls` 和 `toolResults` 方法会按顺序将这些步骤展平，因此你无需自行遍历它们：

```php
$message->steps;

$message->toolCalls();
$message->providerToolCalls();
$message->toolResults();
```

工具调用在执行完毕后会包含一个 `result`。包含 `approval_reason` 但没有 `result` 的工具调用仍在等待[工具审批](#human-tool-approval)。

`status` 属性包含一个 `Laravel\Ai\Enums\MessageStatus` 实例。在中途失败的回合会被标记为 `Failed`，连同其已完成的步骤一起存储，因此失败前已运行的工具调用仍保留在历史记录中。当对话继续时，任何没有记录结果的工具调用都会被标记为已中断并发送给模型，因为 Laravel 无法确定该工具调用是否已经运行。

在通过应用前端提供的 ID 继续对话之前，你应当验证该对话确实是为给定参与者存储的：

```php
abort_unless($store->conversationBelongsTo(
    $conversationId, $user->getMorphClass(), $user->getKey()
), 403);
```

如果最近的回合正暂停等待[工具审批](#human-tool-approval)，你可以在页面重新加载后渲染其待处理的工具调用，而无需恢复运行：

```php
foreach ($store->pendingApprovalsFor($conversationId) as $approval) {
    // $approval->id, $approval->tool, $approval->arguments, $approval->reason...
}
```

这些方法由 `PaginatesConversations`、`VerifiesConversationOwnership` 和 `ResolvesPendingApprovals` 契约定义。内置的数据库存储实现了全部三个契约，而自定义存储可以只实现它所需的契约。

<a id="structured-output" name="structured-output"></a>
### 结构化输出

如果你希望智能体返回结构化输出，请实现 `HasStructuredOutput` 接口，该接口要求你的智能体定义一个 `schema` 方法：

```php
<?php

namespace App\Ai\Agents;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasStructuredOutput;
use Laravel\Ai\Promptable;

class SalesCoach implements Agent, HasStructuredOutput
{
    use Promptable;

    // ...

    /**
     * Get the agent's structured output schema definition.
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'score' => $schema->integer()->required(),
        ];
    }
}
```

向返回结构化输出的智能体发起提示请求时，你可以像访问数组一样访问返回的 `StructuredAgentResponse`：

```php
$response = (new SalesCoach)->prompt('Analyze this sales transcript...');

return $response['score'];
```

<a id="structured-output-nested-objects" name="structured-output-nested-objects"></a>
#### 嵌套对象

要定义嵌套的结构化输出，请将 `object` 方法与闭包配合使用：

```php
<?php

namespace App\Ai\Agents;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasStructuredOutput;
use Laravel\Ai\Promptable;

class SalesCoach implements Agent, HasStructuredOutput
{
    use Promptable;

    // ...

    /**
     * Get the agent's structured output schema definition.
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'score' => $schema->integer()->required(),
            'metadata' => $schema->object(fn ($schema) => [
                'confidence' => $schema->string()->enum(['low', 'medium', 'high'])->required(),
                'language' => $schema->string()->required(),
            ])->required(),
        ];
    }
}
```

<a id="structured-output-arrays-of-objects" name="structured-output-arrays-of-objects"></a>
#### 对象数组

如果智能体需要返回结构化条目列表，请组合使用 `array` 和 `object` 方法：

```php
public function schema(JsonSchema $schema): array
{
    return [
        'feedback' => $schema->array()
            ->items(
                $schema->object(fn ($schema) => [
                    'comment' => $schema->string()->required(),
                    'score' => $schema->integer()->required(),
                ])
            )
            ->required(),
    ];
}
```

如果某个值可能匹配多个 Schema 之一，请使用 `anyOf` 方法：

```php
public function schema(JsonSchema $schema): array
{
    return [
        'content' => $schema->anyOf([
            $schema->object(fn ($schema) => [
                'type' => $schema->string()->enum(['article'])->required(),
                'title' => $schema->string()->required(),
            ]),
            $schema->object(fn ($schema) => [
                'type' => $schema->string()->enum(['image'])->required(),
                'url' => $schema->string()->required(),
            ]),
        ])->required(),
    ];
}
```

<a id="attachments" name="attachments"></a>
### 附件

发起提示请求时，你还可以一并传入附件，让模型能够查看图片和文档：

```php
use App\Ai\Agents\SalesCoach;
use Laravel\Ai\Files;

$response = (new SalesCoach)->prompt(
    'Analyze the attached sales transcript...',
    attachments: [
        Files\Document::fromStorage('transcript.pdf'), // Attach a document from a filesystem disk...
        Files\Document::fromPath('/home/laravel/transcript.md'), // Attach a document from a local path...
        $request->file('transcript'), // Attach an uploaded file...
    ]
);
```

同样，可以使用 `Laravel\Ai\Files\Image` 类将图片附加到提示请求中：

```php
use App\Ai\Agents\ImageAnalyzer;
use Laravel\Ai\Files;

$response = (new ImageAnalyzer)->prompt(
    'What is in this image?',
    attachments: [
        Files\Image::fromStorage('photo.jpg'), // Attach an image from a filesystem disk...
        Files\Image::fromPath('/home/laravel/photo.jpg'), // Attach an image from a local path...
        $request->file('photo'), // Attach an uploaded file...
    ]
);
```

<a id="streaming" name="streaming"></a>
### 流式输出

你可以通过调用 `stream` 方法来流式传输智能体的响应。返回的 `StreamableAgentResponse` 可以直接从路由返回，从而自动向客户端发送流式响应（SSE）：

```php
use App\Ai\Agents\SalesCoach;

Route::get('/coach', function () {
    return (new SalesCoach)->stream('Analyze this sales transcript...');
});
```

可以使用 `then` 方法提供一个闭包，当整个响应都流式传输到客户端后，该闭包将被调用：

```php
use App\Ai\Agents\SalesCoach;
use Laravel\Ai\Responses\StreamedAgentResponse;

Route::get('/coach', function () {
    return (new SalesCoach)
        ->stream('Analyze this sales transcript...')
        ->then(function (StreamedAgentResponse $response) {
            // $response->text, $response->events, $response->usage...
        });
});
```

或者，你也可以手动遍历流式事件：

```php
$stream = (new SalesCoach)->stream('Analyze this sales transcript...');

foreach ($stream as $event) {
    // ...
}
```

响应中还包含模型的推理过程及其引用的任何来源。在使用 `RemembersConversations` Trait 时，这两者都会与助手消息一起存储：

```php
use Laravel\Ai\Responses\StreamedAgentResponse;

(new SalesCoach)
    ->stream('Analyze this sales transcript...')
    ->then(function (StreamedAgentResponse $response) {
        $response->reasoning; // '' unless the model returned reasoning text...
        $response->meta->citations;
    });
```

通过 `prompt` 方法返回的响应同样包含推理过程。

<a id="streaming-using-the-vercel-ai-sdk-protocol" name="streaming-using-the-vercel-ai-sdk-protocol"></a>
<a id="stream-protocols" name="stream-protocols"></a>
#### 流协议

默认情况下，流式响应使用 AI SDK 自身的事件格式。不过，你也可以改用前端流协议，从而将你的智能体与现有的聊天界面搭配使用，而无需从头构建自己的界面。

你可以通过在可流式响应上调用 `usingVercelDataProtocol` 方法，使用 [Vercel AI SDK 流协议](https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol) 来流式传输事件：

```php
use App\Ai\Agents\SalesCoach;

Route::get('/coach', function () {
    return (new SalesCoach)
        ->stream('Analyze this sales transcript...')
        ->usingVercelDataProtocol();
});
```

如果你的应用前端会自行分配消息 ID，你可以传入该消息 ID：

```php
->usingVercelDataProtocol($request->string('messageId'));
```

或者，可以使用 `usingAgentUserInteractionProtocol` 方法，通过 [Agent User Interaction (AG-UI) 协议](https://docs.ag-ui.com) 进行流式传输：

```php
Route::post('/coach', function (Request $request) {
    return (new SalesCoach)
        ->forUser($request->user())
        ->stream($request->string('prompt'))
        ->usingAgentUserInteractionProtocol();
});
```

`threadId` 和 `runId` 参数是可选的，默认分别为对话 ID 和调用 ID：

```php
->usingAgentUserInteractionProtocol(
    threadId: $request->input('threadId'),
    runId: $request->input('runId'),
);
```

要使用 AI SDK 未实现的协议，你可以将自己实现的 `Laravel\Ai\Streaming\Protocols\StreamProtocol` 传递给 `usingProtocol` 方法：

```php
use App\Ai\Protocols\CustomProtocol;

return (new SalesCoach)
    ->stream('Analyze this sales transcript...')
    ->usingProtocol(new CustomProtocol);
```

<a id="chat-requests" name="chat-requests"></a>
<a id="frontend-integration" name="frontend-integration"></a>
#### 前端集成

使用 Vercel 的 `useChat` 或 CopilotKit 等库构建的聊天界面已经能够渲染消息、工具调用和审批提示，因此你的应用只需处理它们发送的请求即可。每个请求都包含对话历史、最新的用户消息以及任何工具审批响应。

`Vercel::chat` 和 `AgentUserInteraction::chat` 方法会将此类请求转换为可直接传递给智能体 `stream` 方法的对象：

```php
use Laravel\Ai\Vercel\Vercel;

Route::post('/chat', function (Request $request) {
    $chat = Vercel::chat($request);

    return (new SupportAgent)
        ->withMessages($chat->history())
        ->stream($chat)
        ->usingProtocol($chat->protocol());
});
```

如果请求中包含[审批决定](#human-tool-approval)，智能体将使用这些决定恢复运行。否则，智能体将使用请求中最新的用户消息和附件进行提示交互。`protocol` 方法返回客户端使用的协议。

> [!NOTE]
> 实现了 `Conversational` 接口的智能体会自行加载其历史记录，因此可以省略 `withMessages` 方法。

`AgentUserInteraction::chat` 方法为 AG-UI 客户端提供了相同的 API，此外还包含请求的 thread ID 和 run ID：

```php
use Laravel\Ai\AgentUserInteraction\AgentUserInteraction;

$chat = AgentUserInteraction::chat($request);

$chat->threadId();
$chat->runId();
```

你还可以将已存储的消息转换回客户端期望的格式，从而允许客户端显示先前的对话，例如在页面重新加载之后：

```php
$messages = $conversation->messages()->oldest()->get();

return ['messages' => Vercel::toUiMessages($messages)];
```

`AgentUserInteraction::toClientState` 方法会为 AG-UI 客户端执行相同的转换，同时还会返回任何待处理的审批中断：

```php
return AgentUserInteraction::toClientState($messages);
```

<a id="broadcasting" name="broadcasting"></a>
### 事件广播

你可以通过几种不同的方式广播流式事件。首先，你可以直接在流式事件上调用 `broadcast` 或 `broadcastNow` 方法：

```php
use App\Ai\Agents\SalesCoach;
use Illuminate\Broadcasting\Channel;

$stream = (new SalesCoach)->stream('Analyze this sales transcript...');

foreach ($stream as $event) {
    $event->broadcast(new Channel('channel-name'));
}
```

或者，你可以调用智能体的 `broadcastOnQueue` 方法，将智能体操作加入队列，并在流式事件可用时进行广播：

```php
(new SalesCoach)->broadcastOnQueue(
    'Analyze this sales transcript...',
    new Channel('channel-name'),
);
```

每个事件都会以其类型名称进行广播，例如 `stream_start`、`text_delta`、`tool_call`、`tool_result` 和 `stream_end`。由模型提供方返回的错误始终以 `error` 作为事件名称进行广播，且提供方自身的错误代码可在载荷的 `type` 键中获取。当队列中的广播失败时，会广播一个 `stream_failed` 事件，以便你的前端可以停止等待响应。由于这些属于[自定义广播名称](/php/docs/13.x/broadcasting#broadcast-name)，在[使用 Laravel Echo 监听](/php/docs/13.x/broadcasting#listening-for-events)时，你需要在名称前加上 `.` 前缀：

```js
Echo.channel('channel-name')
    .listen('.text_delta', (event) => {
        // event.delta...
    })
    .listen('.error', (event) => {
        // event.type, event.message...
    })
    .listen('.stream_failed', (event) => {
        // ...
    });
```

<a id="skipping-oversized-events" name="skipping-oversized-events"></a>
#### 跳过超大事件

部分事件广播平台会将 WebSocket 消息大小限制在 10KB 左右。数据量较大的流事件（例如大型工具结果）可能会超出此限制并导致广播失败。你可以使用 `WithoutBroadcasting` 属性将特定事件类型排除在广播之外：

```php
<?php

namespace App\Ai\Agents;

use Laravel\Ai\Attributes\WithoutBroadcasting;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasTools;
use Laravel\Ai\Promptable;
use Laravel\Ai\Streaming\Events\ToolCall;
use Laravel\Ai\Streaming\Events\ToolResult;

#[WithoutBroadcasting(ToolCall::class, ToolResult::class)]
class SearchAgent implements Agent, HasTools
{
    use Promptable;

    // ...
}
```

被排除的事件永远不会被广播，但它们仍会持久化到 `agent_conversation_messages` 表中，因此你的前端可以在流完成后加载完整的工具数据。这适用于队列广播（`broadcastOnQueue`）和同步广播（`broadcast` / `broadcastNow`）。

<a id="queueing" name="queueing"></a>
### 队列

使用智能体的 `queue` 方法，你可以向智能体发起提示请求，同时让它在后台处理响应，从而保持应用的快速响应体验。可以使用 `then` 和 `catch` 方法注册闭包，分别在响应可用时或发生异常时调用：

```php
use Illuminate\Http\Request;
use Laravel\Ai\Responses\AgentResponse;
use Throwable;

Route::post('/coach', function (Request $request) {
    (new SalesCoach)
        ->queue($request->input('transcript'))
        ->then(function (AgentResponse $response) {
            // ...
        })
        ->catch(function (Throwable $e) {
            // ...
        });

    return back();
});
```

<a id="tools" name="tools"></a>
### 工具

工具可用于为智能体提供额外的功能，使其在响应提示时能够加以利用。可以使用 `make:tool` Artisan 命令创建工具：

```shell
php artisan make:tool RandomNumberGenerator
```

生成的工具将放置在应用的 `app/Ai/Tools` 目录中。每个工具都包含一个 `handle` 方法，当智能体需要使用该工具时，会调用该方法：

```php
<?php

namespace App\Ai\Tools;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Ai\Contracts\Tool;
use Laravel\Ai\Tools\Request;
use Stringable;

class RandomNumberGenerator implements Tool
{
    /**
     * Get the description of the tool's purpose.
     */
    public function description(): Stringable|string
    {
        return 'This tool may be used to generate cryptographically secure random numbers.';
    }

    /**
     * Execute the tool.
     */
    public function handle(Request $request): Stringable|string
    {
        return (string) random_int($request['min'], $request['max']);
    }

    /**
     * Get the tool's schema definition.
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'min' => $schema->integer()->min(0)->required(),
            'max' => $schema->integer()->required(),
        ];
    }
}
```

定义好工具后，你可以从任何智能体的 `tools` 方法中返回它：

```php
use App\Ai\Tools\RandomNumberGenerator;

/**
 * Get the tools available to the agent.
 *
 * @return Tool[]
 */
public function tools(): iterable
{
    return [
        new RandomNumberGenerator,
    ];
}
```

<a id="runtime-tool-overrides" name="runtime-tool-overrides"></a>
#### 运行时工具覆盖

可以使用 `withTools` 方法替换智能体实例所声明的工具。这对于按租户或按功能开关区分的工具集非常有用：

```php
$response = (new SupportAgent)
    ->withTools([new LookupOrder])
    ->prompt('Where is order 12345?');
```

你还可以传入一个闭包，该闭包会接收智能体已声明的工具，从而允许你向其中追加或过滤工具：

```php
$response = (new SupportAgent)
    ->withTools(fn (array $tools) => [...$tools, new LookupOrder])
    ->prompt('Where is order 12345?');
```

<a id="validating-tool-arguments" name="validating-tool-arguments"></a>
#### 验证工具参数

虽然工具的 Schema 会限制模型可提供的参数，但你仍可以使用请求的 `validate` 方法来验证传入的参数：

```php
public function handle(Request $request): Stringable|string
{
    $validated = $request->validate([
        'city' => 'required|string',
        'days' => 'required|integer|max:7',
    ]);

    return $this->forecast($validated['city'], $validated['days']);
}
```

当验证失败时，验证消息会作为工具的结果返回给模型，使其能够修正参数并再次调用该工具。

<a id="repairing-tool-calls" name="repairing-tool-calls"></a>
#### 修复工具调用

使用 `RepairToolCalls` 属性可以让智能体在模型调用未知的本地工具时自动恢复。Laravel 会将失败的调用连同可用本地工具的名称一并返回给模型，从而使其能够修正该调用：

```php
use Laravel\Ai\Attributes\RepairToolCalls;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasTools;
use Laravel\Ai\Promptable;

#[RepairToolCalls]
class SupportAgent implements Agent, HasTools
{
    use Promptable;

    // ...
}
```

当 Laravel 自动推导最大步数时，此属性会为修复后的调用增加一步。显式设置的 `MaxSteps` 限制则保持不变。

<a id="handling-tool-failures" name="handling-tool-failures"></a>
#### 处理工具失败

当工具抛出异常时，智能体的运行会继续。该异常会报告给应用的异常处理器，派发一个 `ToolFailed` [事件](#events)，并将失败信息作为工具结果返回给模型，使其能够解释出错原因或尝试其他方法。例如，如果工具抛出了消息为“Order 1234 can no longer be refunded.”的异常，模型将收到：

```text
The tool call failed: Order 1234 can no longer be refunded.
```

失败的结果可通过响应的 `toolResults` 获取，而流式响应则会将其作为失败的 `tool_result` 事件发出。用作工具的[子智能体](#sub-agents)在抛出异常时也会以相同方式处理。

<a id="similarity-search" name="similarity-search"></a>
#### 相似度搜索

`SimilaritySearch` 工具允许智能体使用存储在数据库中的向量嵌入，搜索与给定查询相似的文档。当你希望让智能体能够检索应用中的数据时，这非常适用于检索增强生成（RAG）。

创建相似度搜索工具最简单的方法是，结合包含向量嵌入的 Eloquent 模型使用 `usingModel` 方法：

```php
use App\Models\Document;
use Laravel\Ai\Tools\SimilaritySearch;

public function tools(): iterable
{
    return [
        SimilaritySearch::usingModel(Document::class, 'embedding'),
    ];
}
```

第一个参数是 Eloquent 模型类，第二个参数是包含向量嵌入的列名。

你还可以提供介于 `0.0` 和 `1.0` 之间的最小相似度阈值，以及用于自定义查询的闭包：

```php
SimilaritySearch::usingModel(
    model: Document::class,
    column: 'embedding',
    minSimilarity: 0.7,
    limit: 10,
    query: fn ($query) => $query->where('published', true),
),
```

为了获得更精细的控制，你可以使用一个返回搜索结果的自定义闭包来创建相似度搜索工具：

```php
use App\Models\Document;
use Laravel\Ai\Tools\SimilaritySearch;

public function tools(): iterable
{
    return [
        new SimilaritySearch(using: function (string $query) {
            return Document::query()
                ->where('user_id', $this->user->id)
                ->whereVectorSimilarTo('embedding', $query)
                ->limit(10)
                ->get();
        }),
    ];
}
```

你可以使用 `withDescription` 方法自定义工具的描述：

```php
SimilaritySearch::usingModel(Document::class, 'embedding')
    ->withDescription('Search the knowledge base for relevant articles.'),
```
<a id="deferred-tool-loading" name="deferred-tool-loading"></a>
### 延迟工具加载

默认情况下，Agent 公开的每个工具都会随每次请求一起发送给提供商。当 Agent 提供大量工具时，这会消耗大量 Token，并可能降低模型选择工具的准确性。在 OpenAI、Azure 或 Anthropic 中使用 `ToolSearch` 提供商工具，你可以延迟加载工具定义，使提供商仅在需要时才加载它们：

```php
use App\Ai\Tools\RefundOrder;
use App\Ai\Tools\SearchInvoices;
use App\Ai\Tools\Weather;
use Laravel\Ai\Providers\Tools\ToolSearch;

public function tools(): iterable
{
    return [
        new Weather,
        new ToolSearch(tools: [
            new SearchInvoices,
            new RefundOrder,
        ]),
    ];
}
```

被包装的工具无需任何修改。当它们与提示词相关时，提供商会自动搜索并加载这些工具，之后 Agent 即可像调用其他工具一样调用它们。

使用 Anthropic 时，可以通过 `strategy` 参数指定提供商搜索延迟工具的策略。支持的策略包括 `regex`（默认）和 `bm25`：

```php
new ToolSearch(tools: [new SearchInvoices], strategy: 'bm25'),
```

使用 Anthropic 时，还可以使用 `withProviderOptions` 方法向搜索工具传递额外的提供商特定选项：

```php
(new ToolSearch(tools: [new SearchInvoices]))
    ->withProviderOptions(['cache_control' => ['type' => 'ephemeral']]),
```

> [!WARNING]
> 不支持工具搜索的提供商将会抛出异常，而不是静默忽略这些延迟加载的工具。此外，Anthropic 要求在 `ToolSearch` 包装之外至少提供一个工具。

<a id="file-storage-tools" name="file-storage-tools"></a>
### 文件存储工具

`FileStorage` 工具工厂允许你为 Agent 提供访问 Laravel [文件系统磁盘](/php/docs/13.x/filesystem) 的能力。`all` 方法返回一系列工具，使 Agent 能够在指定磁盘上列出、读取、检查、生成 URL、写入、删除、复制和移动文件：

```php
use Laravel\Ai\Tools\FileStorage;

public function tools(): iterable
{
    return FileStorage::all('local');
}
```

如果你只希望 Agent 能够检查和查看文件，请使用 `readOnly` 方法：

```php
return FileStorage::readOnly('local');
```

这些方法返回一个 `Illuminate\Support\Collection`，你可以进一步筛选提供给 Agent 的工具：

```php
use Laravel\Ai\Tools\Filesystem\DeleteFile;

return FileStorage::all('s3')
    ->reject(fn ($tool) => $tool instanceof DeleteFile);
```

<a id="mcp-tools" name="mcp-tools"></a>
### MCP 工具

如果你的应用使用了 [Laravel MCP](/php/docs/13.x/mcp)，你可以将 [Model Context Protocol](https://modelcontextprotocol.io) 服务器公开的工具提供给你的 Agent。借助 [Laravel MCP 客户端](/php/docs/13.x/mcp#client)，你可以连接到远程或本地 MCP 服务器，并将其工具直接传递给 Agent。

> [!NOTE]
> 使用 MCP 工具需要你的应用中已安装 [Laravel MCP](/php/docs/13.x/mcp) 扩展包。

由于 MCP 客户端的 `tools` 方法返回一个集合，可以使用 `...` 运算符将其展开到 Agent 的 `tools` 数组中：

```php
use App\Ai\Tools\RandomNumberGenerator;
use Laravel\Mcp\Client;

/**
 * Get the tools available to the agent.
 *
 * @return Tool[]
 */
public function tools(): iterable
{
    return [
        ...Client::web('https://mcp.example.com')
            ->withToken($token)
            ->tools(),

        new RandomNumberGenerator,
    ];
}
```

AI SDK 会自动包装每个 MCP 工具，使 Agent 可以像调用其他工具一样调用它们。你也可以使用 [命名 MCP 客户端](/php/docs/13.x/mcp#named-clients)：

```php
use Laravel\Mcp\Facades\Mcp;

public function tools(): iterable
{
    return [
        ...Mcp::client('github')->tools(),
    ];
}
```

或者连接到 [本地 MCP 服务器](/php/docs/13.x/mcp#client-connecting)：

```php
use Laravel\Mcp\Client;

public function tools(): iterable
{
    return [
        ...Client::local('php', ['artisan', 'mcp:start'])->tools(),
    ];
}
```

有关创建和认证 MCP 客户端（包括 Bearer 令牌和 OAuth）的更多信息，请参阅 [MCP 客户端文档](/php/docs/13.x/mcp#client)。

<a id="skills" name="skills"></a>
### 技能（Skills）

[Agent Skills](https://agentskills.io) 是包含指令和辅助文件的文件夹，用于教导 Agent 如何执行特定任务。由于技能遵循开放标准，同一套技能可以在你应用的 Agent 与你用来构建应用的编程 Agent 之间共享。

每个技能都是位于应用 `resources/skills` 目录下的一个目录，其中包含一个 `SKILL.md` 文件。该目录中的任何其他文件（如参考文档）也会随技能一起打包：

```text
resources/skills/
└── refund-policy/
    ├── SKILL.md
    └── references/EDGE-CASES.md
```

`SKILL.md` 文件以 YAML frontmatter 开头，其中包含技能的 `name` 以及说明何时应使用该技能的 `description`，随后是技能的具体指令：

```markdown
---
name: refund-policy
description: Use when a customer asks for a refund or disputes a charge.
---

# Refund Policy

Customers may request a full refund within 30 days of purchase...
```

如果省略 `name`，将使用技能目录的名称。没有 `description` 的技能会被忽略。

要让 Agent 能够访问你的技能，请实现 `HasSkills` 接口，并从 `skills` 方法返回技能来源：

```php
use Laravel\Ai\Contracts\HasSkills;
use Laravel\Ai\Skills\Skill;

class SupportAgent implements Agent, HasSkills
{
    use Promptable;

    public function skills(): iterable
    {
        return [
            resource_path('skills'),
            base_path('.agents/skills'),
            new Skill('house-style', 'Use when you write copy for a customer.', view('skills.house-style')),
            fn () => $this->user->team->skills->map(
                fn ($skill) => new Skill($skill->name, $skill->description, $skill->instructions)
            ),
        ];
    }
}
```

技能来源可以是目录、`Skill` 实例或返回技能的闭包，闭包仅在 Agent 需要时才会被调用。当两个技能同名时，排在前面的来源优先。

Agent 会获得一个 `LoadSkill` 工具，该工具会列出每个技能的名称和描述，并仅在提示词需要时才加载技能的完整指令和打包的文本文件。二进制文件以及大于 256 KB 的文件不会被返回。

<a id="provider-tools" name="provider-tools"></a>
### 提供商工具

提供商工具是由 AI 提供商原生实现的特殊工具，提供诸如网络搜索、URL 获取和文件搜索等能力。与常规工具不同，提供商工具由提供商自身执行，而不是由你的应用执行。

提供商工具可以从 Agent 的 `tools` 方法中返回。

<a id="web-search" name="web-search"></a>
#### 网络搜索

`WebSearch` 提供商工具允许 Agent 在互联网上搜索实时信息。这对于回答关于时事、近期数据或模型训练截止日期之后可能发生变化的话题非常有用。

**支持的提供商：** Anthropic、OpenAI、Azure、Gemini、xAI、Groq、OpenRouter

```php
use Laravel\Ai\Providers\Tools\WebSearch;

public function tools(): iterable
{
    return [
        new WebSearch,
    ];
}
```

你可以配置网络搜索工具，以限制搜索次数或将结果限制在特定域名范围内：

```php
(new WebSearch)->max(5)->allow(['laravel.com', 'php.net']),
```

要根据用户所在位置优化搜索结果，请使用 `location` 方法：

```php
(new WebSearch)->location(
    city: 'New York',
    region: 'NY',
    country: 'US'
);
```

> [!NOTE]
> Groq 仅在其 GPT-OSS 模型上支持网络搜索，并且会忽略 `max`、`allow` 和 `location` 方法。

<a id="web-fetch" name="web-fetch"></a>
#### 网页获取

`WebFetch` 提供商工具允许 Agent 获取并读取网页内容。当你需要 Agent 分析特定 URL 或从已知网页检索详细信息时，这非常有用。

**支持的提供商：** Anthropic、Gemini、OpenRouter

```php
use Laravel\Ai\Providers\Tools\WebFetch;

public function tools(): iterable
{
    return [
        new WebFetch,
    ];
}
```

你可以配置网页获取工具，以限制获取次数或将其限制在特定域名范围内：

```php
(new WebFetch)->max(3)->allow(['docs.laravel.com']),
```

<a id="file-search" name="file-search"></a>
#### 文件搜索

`FileSearch` 提供商工具允许 Agent 搜索存储在 [向量存储](#vector-stores) 中的 [文件](#files)。这使 Agent 能够从你上传的文档中检索相关信息，从而实现检索增强生成（RAG）。

**支持的提供商：** OpenAI、Azure、Gemini、xAI

```php
use Laravel\Ai\Providers\Tools\FileSearch;

public function tools(): iterable
{
    return [
        new FileSearch(stores: ['store_id']),
    ];
}
```

你可以提供多个向量存储 ID，以跨多个存储进行搜索：

```php
new FileSearch(stores: ['store_1', 'store_2']);
```

如果你的文件带有 [元数据](#adding-files-to-stores)，可以通过提供 `where` 参数来过滤搜索结果。对于简单的等值过滤，可以传入一个数组：

```php
new FileSearch(stores: ['store_id'], where: [
    'author' => 'Taylor Otwell',
    'year' => 2026,
]);
```

对于更复杂的过滤条件，可以传入一个接收 `FileSearchQuery` 实例的闭包：

```php
use Laravel\Ai\Providers\Tools\FileSearchQuery;

new FileSearch(stores: ['store_id'], where: fn (FileSearchQuery $query) =>
    $query->where('author', 'Taylor Otwell')
        ->whereNot('status', 'draft')
        ->whereIn('category', ['news', 'updates'])
);
```

<a id="code-execution" name="code-execution"></a>
#### 代码执行

`CodeExecution` 提供商工具允许 Agent 在 AI 提供商托管的沙盒中运行代码。这对于执行计算和分析数据非常有用。

**支持的提供商：** Anthropic、OpenAI、Azure、Gemini、xAI、Groq

```php
use Laravel\Ai\Providers\Tools\CodeExecution;

public function tools(): iterable
{
    return [new CodeExecution];
}
```

使用 OpenAI 或 Azure 时，可以通过提供商选项让 [已存储的文件](#files) 在沙盒中可用：

```php
(new CodeExecution)->withProviderOptions([
    'container' => ['type' => 'auto', 'file_ids' => ['file_123']],
]);
```

> [!NOTE]
> Groq 仅在其 GPT-OSS 模型上支持代码执行。

<a id="sub-agents" name="sub-agents"></a>
### 子 Agent

Agent 也可以从另一个 Agent 的 `tools` 方法中返回。当一个 Agent 作为工具被返回时，父 Agent 可以将特定任务委派给子 Agent，并在回答原始提示词时使用子 Agent 的响应。当通用 Agent 需要调用具有各自指令、工具、模型配置或提供商偏好的专用 Agent 时，这非常有用。

例如，客服 Agent 可以将退款资格问题委派给专门的退款 Agent：

```php
<?php

namespace App\Ai\Agents;

use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasTools;
use Laravel\Ai\Promptable;

class CustomerSupportAgent implements Agent, HasTools
{
    use Promptable;

    /**
     * Get the instructions that the agent should follow.
     */
    public function instructions(): string
    {
        return 'You help customers with account, order, and billing questions. Delegate refund policy questions to the refunds specialist.';
    }

    /**
     * Get the tools available to the agent.
     *
     * @return Tool[]
     */
    public function tools(): iterable
    {
        return [
            new RefundsAgent,
        ];
    }
}
```

要自定义子 Agent 向父 Agent 暴露的方式，请在子 Agent 上实现 `CanActAsTool` 接口，并定义面向工具的名称和描述：

```php
use Laravel\Ai\Attributes\Provider;
use Laravel\Ai\Contracts\CanActAsTool;
use Laravel\Ai\Enums\Lab;

#[Provider(Lab::Anthropic)]
class RefundsAgent implements Agent, CanActAsTool, HasTools
{
    /**
     * Get the agent's tool name.
     */
    public function name(): string
    {
        return 'refunds_specialist';
    }

    /**
     * Get the agent's tool description.
     */
    public function description(): string
    {
        return 'Determine whether an order is eligible for a refund and explain the next step.';
    }

    // ...
}
```

如果子 Agent 没有实现 `CanActAsTool`，Laravel 将使用 Agent 类的基础类名作为工具名称，并使用一段通用描述来要求父 Agent 传递清晰、独立完整的任务描述。每次子 Agent 调用都在隔离环境中运行，不会接收父 Agent 的对话历史。

> [!WARNING]
> 子 Agent 目前不支持需要 [人工审批](#human-tool-approval) 的工具。如果子 Agent 的某个工具需要审批，子 Agent 会暂停；然而父 Agent 会收到一个正常的工具结果并继续执行，而不会向你的应用通知存在待处理的审批。请将需要审批的工具注册在顶层 Agent 上。

当父 Agent 进行 [流式输出](#streaming) 时，其子 Agent 也会进行流式输出，除非它们生成 [结构化输出](#structured-output)。对于流式输出的子 Agent，父 Agent 会发出包含子 Agent 截至当前所生成文本的初步 `ToolResult` 事件。工具调用的最终结果会紧随这些事件之后，因此在手动迭代事件时你可以跳过初步事件：

```php
use Laravel\Ai\Streaming\Events\ToolResult;

foreach ($stream as $event) {
    if ($event instanceof ToolResult && $event->preliminary) {
        continue;
    }

    // ...
}
```

`text`、`usage` 和 `toolResults` 等响应值会忽略初步事件。[Vercel 协议](#stream-protocols) 会将它们渲染为原生的流式工具输出，因此 `useChat` 无需任何自定义代码即可显示进度，而 AG-UI 协议则会将它们报告为活动快照。子 Agent 的最终文本会成为工具调用的结果，可通过已完成响应的 `toolResults` 获取。已完成响应的 `text`、`reasoning`、`citations` 和 `usage` 仅包含父 Agent 自身的输出。要追踪子 Agent 的用量，你可以监听 `AgentStreamed` [事件](#events)，并将事件的 `prompt->parentInvocationId` 与父响应的 `invocationId` 进行比较。

<a id="middleware" name="middleware"></a>
### 中间件

Agent 支持中间件，允许你在每个生成步骤发送给提供商之前对其进行拦截和修改。每个步骤都会调用一次中间件，因此一次包含三个步骤的运行会调用三次中间件。可以使用 `make:agent-middleware` Artisan 命令创建中间件：

```shell
php artisan make:agent-middleware LogPrompts
```

生成的中间件将放置在应用的 `app/Ai/Middleware` 目录中。要为 Agent 添加中间件，请实现 `HasMiddleware` 接口，并定义一个返回中间件类数组的 `middleware` 方法：

```php
<?php

namespace App\Ai\Agents;

use App\Ai\Middleware\LogPrompts;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasMiddleware;
use Laravel\Ai\Promptable;

class SalesCoach implements Agent, HasMiddleware
{
    use Promptable;

    // ...

    /**
     * Get the agent's middleware.
     */
    public function middleware(): array
    {
        return [
            new LogPrompts,
        ];
    }
}
```

每个中间件类都应定义一个 `handle` 方法，该方法接收一个 `PendingStep` 以及一个将步骤传递给下一个中间件的 `Closure`（闭包）：

```php
<?php

namespace App\Ai\Middleware;

use Closure;
use Illuminate\Support\Facades\Log;
use Laravel\Ai\PendingStep;

class LogPrompts
{
    /**
     * Handle the pending generation step.
     */
    public function handle(PendingStep $step, Closure $next)
    {
        Log::info('Prompting agent', ['model' => $step->model]);

        return $next($step);
    }
}
```

除了即将发送的 `provider`、`model`、`instructions`、`messages` 和 `tools` 之外，该步骤对象还公开了已经完成的步骤、它们的合并用量以及运行的进度：

```php
$step->steps;
$step->usage;

$step->number;
$step->isFirstStep();
$step->isFinalStep;
```

`withModel`、`withInstructions`、`withMessages`、`withTools`、`onlyTools`、`withoutTools`、`withToolChoice`、`withMaxTokens` 和 `withProviderOptions` 方法各自返回当前步骤的一个副本。例如，你可以在 Agent 使用过某个昂贵的工具后将其移除：

```php
public function handle(PendingStep $step, Closure $next)
{
    if (! $step->isFirstStep()) {
        $step = $step->withoutTools('SearchDocumentation');
    }

    return $next($step);
}
```

或者，你可以通过对对话的中间部分进行摘要，使较长的工具调用循环保持在上下文窗口（Context Window）限制之内：

```php
use App\Ai\Agents\Summarizer;
use Laravel\Ai\Messages\UserMessage;

public function handle(PendingStep $step, Closure $next)
{
    if (count($step->messages) > 40) {
        $summary = (new Summarizer)->prompt(
            collect(array_slice($step->messages, 1, -10))->map->content->implode("\n"),
        )->text;

        $step = $step->withMessages([
            $step->messages[0],
            new UserMessage("Summary of the conversation so far: {$summary}"),
            ...array_slice($step->messages, -10),
        ]);
    }

    return $next($step);
}
```

传递给 `withMessages` 方法的消息仅会更改当前步骤发送的内容。后续步骤以及存储的对话仍会继续使用完整、未经摘要的历史记录。

你可以使用 `then` 方法在模型回答完当前步骤之后、执行其工具调用之前运行代码。这同时适用于同步响应和流式响应：

```php
use Laravel\Ai\Gateway\StepResponse;

public function handle(PendingStep $step, Closure $next)
{
    return $next($step)->then(function (StepResponse $response) {
        Log::info('Agent responded', ['text' => $response->text]);
    });
}
```

中间件必须返回 `$next` 的结果、一个 `StepResponse` 或 `StepResult::stop()`。返回 `StepResponse` 可以在不调用模型的情况下直接响应当前步骤（例如提供缓存响应时）。返回 `StepResult::stop()` 则会结束本次运行。返回任何其他值都会引发 `LogicException`。

<a id="stopping-runs" name="stopping-runs"></a>
#### 停止运行

要在 Agent 下一次调用模型之前结束运行，请使用 `Stop` 中间件。例如，当用户点击“停止”按钮或运行达到输入 Token 预算上限时，你可以停止运行。响应会保留已完成的步骤及其合并用量：

```php
use Illuminate\Support\Facades\Cache;
use Laravel\Ai\Contracts\HasMiddleware;
use Laravel\Ai\Middleware\Stop;
use Laravel\Ai\PendingStep;

public function middleware(): array
{
    return [
        // Stop when the user has pressed the "stop" button...
        Stop::when(fn (PendingStep $step) => Cache::has("chat:{$this->user->id}:stopped")),

        // Stop when the run has used at least 50,000 input tokens...
        Stop::unless(fn (PendingStep $step) => $step->usage->inputTokens < 50_000),
    ];
}
```

在每个步骤之前，如果条件为真，`when` 会停止运行；如果条件为假，`unless` 会停止运行。被停止的流式运行具有 `cancelled` 完成原因。

自定义中间件也可以通过返回 `StepResult::stop()`（而不是 `$next` 的结果）来结束运行：

```php
use Laravel\Ai\Gateway\StepResult;

public function handle(PendingStep $step, Closure $next)
{
    return $this->cancelled($step) ? StepResult::stop() : $next($step);
}
```

<a id="anonymous-agents" name="anonymous-agents"></a>
### 匿名 Agent

有时你可能希望在无需创建专用 Agent 类的情况下快速与模型交互。你可以使用 `agent` 函数创建一个临时的匿名 Agent：

```php
use function Laravel\Ai\{agent};

$response = agent(
    instructions: 'You are an expert at software development.',
    messages: [],
    tools: [],
)->prompt('Tell me about Laravel');
```

匿名 Agent 也可以生成结构化输出：

```php
use Illuminate\Contracts\JsonSchema\JsonSchema;

use function Laravel\Ai\{agent};

$response = agent(
    schema: fn (JsonSchema $schema) => [
        'number' => $schema->integer()->required(),
    ],
)->prompt('Generate a random number less than 100');
```

<a id="agent-configuration" name="agent-configuration"></a>
### Agent 配置

你可以使用 PHP 属性（Attribute）为 Agent 配置文本生成选项。可用的属性如下：

- `MaxSteps`：Agent 在使用工具时可执行的最大步数。
- `MaxTokens`：模型可生成的最大 Token 数。
- `Model`：Agent 应使用的模型。
- `Provider`：Agent 要使用的 AI 提供商（或用于故障转移的多个提供商）。
- `Temperature`：用于生成的采样温度（0.0 到 1.0）。
- `Timeout`：Agent 请求的 HTTP 超时时间（单位为秒，默认：60）。
- `TopP`：用于生成的核采样（Nucleus Sampling）概率（0.0 到 1.0）。
- `UseCheapestModel`：使用提供商最便宜的文本模型以优化成本。
- `UseSmartestModel`：使用提供商能力最强的文本模型以处理复杂任务。

```php
<?php

namespace App\Ai\Agents;

use Laravel\Ai\Attributes\MaxSteps;
use Laravel\Ai\Attributes\MaxTokens;
use Laravel\Ai\Attributes\Model;
use Laravel\Ai\Attributes\Provider;
use Laravel\Ai\Attributes\Temperature;
use Laravel\Ai\Attributes\Timeout;
use Laravel\Ai\Attributes\TopP;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Enums\Lab;
use Laravel\Ai\Promptable;

#[Provider(Lab::Anthropic)]
#[Model('claude-sonnet-5')]
#[MaxSteps(10)]
#[MaxTokens(4096)]
#[Temperature(0.7)]
#[Timeout(120)]
#[TopP(0.9)]
class SalesCoach implements Agent
{
    use Promptable;

    // ...
}
```

`UseCheapestModel` 和 `UseSmartestModel` 属性允许你为指定提供商自动选择最具成本效益或能力最强的模型，而无需指定具体模型名称。当你想在不同提供商之间优化成本或能力时，这非常有用：

```php
use Laravel\Ai\Attributes\UseCheapestModel;
use Laravel\Ai\Attributes\UseSmartestModel;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Promptable;

#[UseCheapestModel]
class SimpleSummarizer implements Agent
{
    use Promptable;

    // Will use the cheapest model (e.g., Haiku)...
}

#[UseSmartestModel]
class ComplexReasoner implements Agent
{
    use Promptable;

    // Will use the most capable model (e.g., Opus)...
}
```

> [!NOTE]
> 随着提供商发布新模型，`UseCheapestModel` 和 `UseSmartestModel` 所选择的底层模型可能会在 Laravel AI SDK 的不同版本之间发生变化。切换模型可能会带来行为变更、参数弃用以及显著的成本差异。如果你需要稳定、可预测的模型与定价，请使用 `Model` 属性显式指定模型。
<a id="provider-options" name="provider-options"></a>
### 提供商选项

如果你的智能体需要传递特定于提供商的选项（例如 OpenAI 的推理强度或惩罚设置），请实现 `HasProviderOptions` 契约并定义一个 `providerOptions` 方法：

```php
<?php

namespace App\Ai\Agents;

use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasProviderOptions;
use Laravel\Ai\Enums\Lab;
use Laravel\Ai\Promptable;

class SalesCoach implements Agent, HasProviderOptions
{
    use Promptable;

    // ...

    /**
     * Get provider-specific generation options.
     */
    public function providerOptions(Lab|string $provider): array
    {
        return match ($provider) {
            Lab::OpenAI => [
                'reasoning' => ['effort' => 'low'],
                'frequency_penalty' => 0.5,
                'presence_penalty' => 0.3,
            ],
            Lab::Anthropic => [
                'thinking' => ['budget_tokens' => 1024],
                'cache_control' => ['type' => 'ephemeral'],
            ],
            default => [],
        };
    }
}
```

`providerOptions` 方法会接收当前正在使用的提供商（`Lab` 枚举或字符串），从而允许你为不同提供商返回不同的选项。这在使用[故障转移](#failover)时尤为有用，因为每个备选提供商都可以接收其各自的配置。

上面的 Anthropic 示例还通过 `cache_control` 启用了[提示词缓存](#prompt-caching)。

[图像](#images)、[音频](#audio)、[转录](#transcription)、[向量嵌入](#embeddings)和[重排序](#reranking)构建器同样支持传入提供商选项：

```php
use Laravel\Ai\Audio;

$audio = Audio::of('I love coding with Laravel.')
    ->withProviderOptions(['speed' => 1.25])
    ->generate();
```

你也可以传入一个闭包代替数组，该闭包将接收当前正在使用的提供商。

<a id="custom-http-headers" name="custom-http-headers"></a>
#### 自定义 HTTP 请求头

在应用 `config/ai.php` 配置文件中为某个提供商配置的请求头，会随该提供商发起的每一次请求一并发送。若要按单次请求发送请求头（例如 AI 网关使用的元数据），可以使用 `withHeaders` 方法，该方法适用于图像、音频、转录、向量嵌入和重排序构建器，以及[文件上传](#files)：

```php
use Laravel\Ai\Embeddings;

$embeddings = Embeddings::for($chunks)
    ->withHeaders(['cf-aig-metadata' => json_encode(['team' => $team->id])])
    ->withProviderOptions(['dimensions' => 1024])
    ->generate();
```

请求头也可以通过闭包提供，该闭包将接收当前正在使用的提供商。请求头不会包含在请求体中，也不会影响[向量嵌入缓存键](#caching-embeddings)。

<a id="prompt-caching" name="prompt-caching"></a>
### 提示词缓存

大多数提供商会自动缓存重复的提示词前缀，并对缓存部分按折扣计费。OpenAI、Gemini、Groq、DeepSeek 和 xAI 无需任何配置，你可以通过响应中的用量信息查看节省的 token 情况：

```php
$response->usage->cacheReadInputTokens;
$response->usage->cacheWriteInputTokens;
```

这两个计数都是输入 token 总量的子集，关于此内容的更多介绍请参阅[用量文档](#usage)。

`anthropic` 和 `bedrock` 提供商仅在显式请求时才会进行缓存。`CacheInstructions` 和 `CacheToolDefinitions` 属性（Attribute）会在智能体的指令和工具定义末尾放置一个缓存断点，使每次对话都直接从缓存读取该前缀，而不必重新写入：

```php
use Laravel\Ai\Attributes\CacheInstructions;
use Laravel\Ai\Attributes\CacheToolDefinitions;

#[CacheInstructions]
#[CacheToolDefinitions]
class SalesCoach implements Agent
{
    use Promptable;

    // ...
}
```

如果你的指令在每次请求时都会变化（例如其中嵌入了当前日期），请单独使用 `CacheToolDefinitions`。对每次请求都在变化的前缀进行缓存会在每次请求时创建新的缓存条目，这意味着你不仅需要为写入缓存付费，而且永远无法复用它。

不支持这些属性的提供商会自动忽略它们，因此智能体在使用[故障转移](#failover)时也可以安全地声明这些属性。

缓存前缀默认保留五分钟。如果向该属性传入 TTL，Anthropic 可将其保留一小时：

```php
#[CacheInstructions('1h')]
#[CacheToolDefinitions('1h')]
```

或者，也可以通过顶层的 `cache_control` [提供商选项](#provider-options)启用 Anthropic 的自动缓存。这会在请求的最后一个块之后放置一个断点，随着对话不断增长，断点也会随之推进，每轮对话都会从缓存中读取前面各轮的内容。两种机制可以结合使用。

> [!WARNING]
> 由于提供商按工具、指令和消息的顺序构建提示词，因此将指令缓存一小时的同时，也必须将工具定义缓存一小时。混用两者将抛出 `InvalidArgumentException`。

<a id="human-tool-approval" name="human-tool-approval"></a>
## 人工工具审批

> [!WARNING]
> 工具审批要求在恢复运行时能够获取被暂停轮次的历史记录。你应当使用 `Conversational` 智能体（例如使用了 `RemembersConversations` Trait 的智能体），或者通过 [`withMessages` 方法](#conversation-context)从应用前端提供历史记录。两者均未提供的智能体在工具暂停时将抛出 `ApprovalNotResumableException`。

执行敏感或不可逆操作的工具在执行前可能需要人工审批。要使工具支持审批，请实现 `Approvable` 契约并使用 `InteractsWithApprovals` Trait。支持审批的工具默认都需要审批：

```php
<?php

namespace App\Ai\Tools;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Illuminate\Support\Facades\Storage;
use Laravel\Ai\Concerns\InteractsWithApprovals;
use Laravel\Ai\Contracts\Approvable;
use Laravel\Ai\Contracts\Tool;
use Laravel\Ai\Tools\Request;
use Stringable;

class DeleteFile implements Approvable, Tool
{
    use InteractsWithApprovals;

    /**
     * Get the description of the tool's purpose.
     */
    public function description(): Stringable|string
    {
        return 'Delete a file from storage.';
    }

    /**
     * Execute the tool.
     */
    public function handle(Request $request): Stringable|string
    {
        Storage::delete($request['path']);

        return "Deleted [{$request['path']}].";
    }

    /**
     * Get the tool's schema definition.
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'path' => $schema->string()->required(),
        ];
    }
}
```

若要根据工具调用的参数决定是否需要审批，请在工具上定义 `needsApproval` 方法。该方法可以返回一个布尔值，或者返回一个包含审批请求原因的 `Approval` 实例：

```php
use Laravel\Ai\Approvals\Approval;

/**
 * Determine whether the tool needs approval for the given request.
 */
protected function needsApproval(Request $request): Approval|bool
{
    return str_starts_with($request['path'], 'temporary/')
        ? false
        : Approval::required('This will permanently delete a file.');
}
```

从智能体的 `tools` 方法返回工具时，你可以覆盖该工具的审批要求：

```php
public function tools(): iterable
{
    return [
        (new SendNotification)->withoutApproval(),
        (new DeleteFile)->requireApproval('Deletion review required.'),
    ];
}
```

当调用支持审批的工具时，智能体会在执行该工具前暂停。你可以检查响应中待处理的审批列表，其中包含每次工具调用的 ID、工具名称、参数和审批原因：

```php
$response = (new FileAssistant)
    ->forUser($user)
    ->prompt('Delete the old invoice.');

if ($response->hasPendingApprovals()) {
    foreach ($response->pendingApprovals as $approval) {
        // $approval->id
        // $approval->tool
        // $approval->arguments
        // $approval->reason
    }
}
```

要恢复智能体运行，请继续该对话并提供一个 `Decisions` 实例，其中包含针对每个待处理工具调用的决定。决定可以是批准调用、拒绝调用，或在执行前编辑其参数：

```php
use Laravel\Ai\Approvals\Decision;
use Laravel\Ai\Approvals\Decisions;

$response = (new FileAssistant)
    ->continue($conversationId, as: $user)
    ->prompt(Decisions::from([
        'call_abc' => Decision::approve(),
        'call_ghi' => Decision::reject('The invoice must be retained.'),
    ]));
```

> [!WARNING]
> 暂停的轮次是通过其所属对话和待处理的工具调用进行匹配的，而不是通过触发暂停的参与者。因此，如[完整审批流程](#complete-approval-flow)所示，你的应用应当在恢复对话前对对话访问权限进行鉴权，或者使用对话存储的 `conversationBelongsTo` 方法验证访问权限。

布尔值 `true` 和 `false` 可用作批准和拒绝的简写形式。每个待处理的工具调用都必须收到一个决定。未知、缺失或先前已处理的工具调用 ID 将导致抛出 `ApprovalMismatchException`。你可以使用 `approveRemaining` 或 `rejectRemaining` 方法，为未显式指定决定的调用提供默认处理方式：

```php
$decisions = Decisions::from([
    'call_abc' => true,
])->rejectRemaining('Not approved.');

$response = (new FileAssistant)
    ->continue($conversationId, as: $user)
    ->prompt($decisions);
```

带有结果的拒绝（例如 `Decision::reject('Not approved.')`）会返回给模型，以便其继续生成响应。不带结果的拒绝在记录拒绝后会停止生成循环。

`prompt`、`stream`、`queue`、`broadcast`、`broadcastNow` 和 `broadcastOnQueue` 方法均支持工具审批。

在流式传输和事件广播过程中，暂停通过 `tool_approval_request` 事件表示。使用 [Vercel AI SDK 流协议](#stream-protocols)时，审批请求与结果会使用该协议原生的工具审批部分发出；而 Agent User Interaction 协议则会将其报告为中断。

使用这两种协议之一的客户端会将决定与其余对话内容一并提交，因此可以直接将[聊天请求](#frontend-integration)传递给智能体：

```php
$chat = Vercel::chat($request);

return (new FileAssistant)
    ->continue($conversationId, as: $request->user())
    ->stream($chat)
    ->usingProtocol($chat->protocol());
```

当暂停的轮次恢复时，恢复后的步骤会合并到该轮次中，因此每个轮次都会作为单条助手消息保存。响应的 `assistantMessageId` 包含被暂停消息的 ID，且该消息的用量统计同时涵盖暂停前和恢复后的部分。

对于队列化的智能体，生成的响应会传递给 `then` 回调，同时 Laravel 还会分发一个 `ToolApprovalRequested` 事件。

Laravel 会在请求模型继续之前先保存已批准工具的执行结果。如果随后的生成过程失败，该审批也已经被处理完成。此时应使用普通的文本提示词继续对话，而不是再次提交相同的审批决定。

<a id="complete-approval-flow" name="complete-approval-flow"></a>
### 完整审批流程

以下路由展示了一个完整的审批流程，可接收来自聊天界面的新文本提示词或审批决定。此示例假定应用的 `User` 模型使用了 `HasConversations` Trait：

```php
use App\Ai\Agents\FileAssistant;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Route;
use Illuminate\Validation\Rule;
use Laravel\Ai\Approvals\Decision;
use Laravel\Ai\Approvals\Decisions;
use Laravel\Ai\Models\Conversation;

Route::post('/chat/{conversation}', function (Request $request, Conversation $conversation) {
    Gate::authorize('view', $conversation);

    $validated = $request->validate([
        'message' => ['nullable', 'string', 'required_without:decisions', 'prohibits:decisions'],
        'decisions' => ['nullable', 'array', 'required_without:message', 'prohibits:message'],
        'decisions.*.action' => ['required_with:decisions', Rule::in(['approve', 'reject'])],
        'decisions.*.result' => ['nullable', 'string'],
    ]);

    $prompt = isset($validated['decisions'])
        ? Decisions::from(collect($validated['decisions'])->map(
            fn (array $decision) => match ($decision['action']) {
                'approve' => Decision::approve(),
                'reject' => Decision::reject($decision['result'] ?? null),
            }
        )->all())
        : $validated['message'];

    $response = (new FileAssistant)
        ->continue($conversation->id, as: $request->user())
        ->prompt($prompt);

    return [
        'conversation_id' => $response->conversationId,
        'status' => $response->hasPendingApprovals() ? 'awaiting_approval' : 'complete',
        'message' => $response->text,
        'approvals' => $response->pendingApprovals,
    ];
})->middleware('auth');
```

当响应状态为 `awaiting_approval` 时，聊天界面应当渲染待处理的审批项，并使用工具调用 ID 作为每项决定的键，将用户的选择提交到同一端点。否则，界面可以提交一个普通的 `message` 值：

```json
{
    "decisions": {
        "call_abc": {
            "action": "approve"
        },
        "call_def": {
            "action": "reject",
            "result": "The invoice must be retained."
        }
    }
}
```

<a id="images" name="images"></a>
## 图像

`Laravel\Ai\Image` 类可用于通过 `openai`、`gemini` 或 `xai` 提供商生成图像：

```php
use Laravel\Ai\Image;

$image = Image::of('A donut sitting on the kitchen counter')->generate();

$rawContent = (string) $image;
```

`square`、`portrait` 和 `landscape` 方法可用于控制图像的宽高比，而 `quality` 方法可用于指导模型生成最终图像的质量（`high`、`medium`、`low`）。`timeout` 方法可用于指定 HTTP 超时时间（以秒为单位）：

```php
use Laravel\Ai\Image;

$image = Image::of('A donut sitting on the kitchen counter')
    ->quality('high')
    ->landscape()
    ->timeout(120)
    ->generate();
```

你可以使用 `attachments` 方法附加参考图像：

```php
use Laravel\Ai\Files;
use Laravel\Ai\Image;

$image = Image::of('Update this photo of me to be in the style of an impressionist painting.')
    ->attachments([
        Files\Image::fromStorage('photo.jpg'),
        // Files\Image::fromPath('/home/laravel/photo.jpg'),
        // Files\Image::fromUrl('https://example.com/photo.jpg'),
        // $request->file('photo'),
    ])
    ->landscape()
    ->generate();
```

某些提供商支持在单次请求中生成多张图像。OpenAI、Azure 和 xAI 接受 `n` [提供商选项](#provider-options)，响应中将包含返回的每一张图像：

```php
$response = Image::of('A donut sitting on the kitchen counter')
    ->withProviderOptions(['n' => 4])
    ->generate();

count($response);           // 4
$response->images;          // A collection of generated images...
$response->firstImage();    // The first generated image...
```

生成的图像可以轻松地存储到应用 `config/filesystems.php` 配置文件中配置的默认磁盘上：

```php
$image = Image::of('A donut sitting on the kitchen counter')->generate();

$path = $image->store();
$path = $image->storeAs('image.jpg');
$path = $image->storePublicly();
$path = $image->storePubliclyAs('image.jpg');
```

图像生成也可以加入队列执行：

```php
use Laravel\Ai\Image;
use Laravel\Ai\Responses\ImageResponse;

Image::of('A donut sitting on the kitchen counter')
    ->portrait()
    ->queue()
    ->then(function (ImageResponse $image) {
        $path = $image->store();

        // ...
    });
```

<a id="audio" name="audio"></a>
## 音频

`Laravel\Ai\Audio` 类可用于根据给定文本生成音频：

```php
use Laravel\Ai\Audio;

$audio = Audio::of('I love coding with Laravel.')->generate();

$rawContent = (string) $audio;
```

你也可以使用 Laravel 的 `Stringable` 类提供的 `toAudio` 方法从字符串生成音频：

```php
use Illuminate\Support\Str;

$audio = Str::of('I love coding with Laravel.')->toAudio();
```

`male`、`female` 和 `voice` 方法可用于指定生成音频的声音类型：

```php
$audio = Audio::of('I love coding with Laravel.')
    ->female()
    ->generate();

$audio = Audio::of('I love coding with Laravel.')
    ->voice('voice-id-or-name')
    ->generate();
```

同样，`instructions` 方法可用于动态指导模型生成音频的发声风格：

```php
$audio = Audio::of('I love coding with Laravel.')
    ->female()
    ->instructions('Said like a pirate')
    ->generate();
```

生成的音频可以轻松地存储到应用 `config/filesystems.php` 配置文件中配置的默认磁盘上：

```php
$audio = Audio::of('I love coding with Laravel.')->generate();

$path = $audio->store();
$path = $audio->storeAs('audio.mp3');
$path = $audio->storePublicly();
$path = $audio->storePubliclyAs('audio.mp3');
```

音频生成也可以加入队列执行：

```php
use Laravel\Ai\Audio;
use Laravel\Ai\Responses\AudioResponse;

Audio::of('I love coding with Laravel.')
    ->queue()
    ->then(function (AudioResponse $audio) {
        $path = $audio->store();

        // ...
    });
```

<a id="transcription" name="transcription"></a>
## 音频转录

`Laravel\Ai\Transcription` 类可用于生成给定音频的转录文本：

```php
use Laravel\Ai\Transcription;

$transcript = Transcription::fromPath('/home/laravel/audio.mp3')->generate();
$transcript = Transcription::fromStorage('audio.mp3')->generate();
$transcript = Transcription::fromUpload($request->file('audio'))->generate();

return (string) $transcript;
```

`diarize` 方法可用于指示你希望响应除了原始文本转录之外，还包含说话人分离后的转录结果，从而使你能够按说话人访问分段转录文本：

```php
$transcript = Transcription::fromStorage('audio.mp3')
    ->diarize()
    ->generate();
```

音频转录生成也可以加入队列执行：

```php
use Laravel\Ai\Transcription;
use Laravel\Ai\Responses\TranscriptionResponse;

Transcription::fromStorage('audio.mp3')
    ->queue()
    ->then(function (TranscriptionResponse $transcript) {
        // ...
    });
```

<a id="text-summarization" name="text-summarization"></a>
## 文本摘要

你可以使用 Laravel 的 `Stringable` 类提供的 `summarize` 方法对文本进行摘要。默认情况下，摘要最多包含三句话，并使用已配置提供商成本最低的文本模型生成：

```php
use Illuminate\Support\Str;

$summary = Str::of($article)->summarize();
```

你可以指定用于生成摘要的最大句子数、提供商、模型和超时时间。`Str` 类也提供了该方法的静态版本：

```php
use Laravel\Ai\Enums\Lab;

$summary = Str::of($article)->summarize(
    sentences: 4,
    provider: Lab::Anthropic,
    model: 'claude-sonnet-5',
    timeout: 30,
);

$summary = Str::summarize($article, sentences: 4);
```

<a id="embeddings" name="embeddings"></a>
## 向量嵌入

你可以使用 Laravel 的 `Stringable` 类提供的全新 `toEmbeddings` 方法，轻松地为任何给定字符串生成向量嵌入：

```php
use Illuminate\Support\Str;

$embeddings = Str::of('Napa Valley has great wine.')->toEmbeddings();
```

或者，你也可以使用 `Embeddings` 类一次为多个输入生成向量嵌入：

```php
use Laravel\Ai\Embeddings;

$response = Embeddings::for([
    'Napa Valley has great wine.',
    'Laravel is a PHP framework.',
])->generate();

$response->embeddings; // [[0.123, 0.456, ...], [0.789, 0.012, ...]]
```

你可以为向量嵌入指定维度和提供商：

```php
$response = Embeddings::for(['Napa Valley has great wine.'])
    ->dimensions(1536)
    ->generate(Lab::OpenAI, 'text-embedding-3-small');
```

<a id="multimodal-embeddings" name="multimodal-embeddings"></a>
### 多模态向量嵌入

除字符串外，`Embeddings::for` 方法还接受图像、音频、文档和视频输入，使你能够为非文本内容生成向量嵌入。Gemini 支持图像、音频、文档和视频向量嵌入，而 VoyageAI 支持图像和视频向量嵌入：

```php
use Laravel\Ai\Embeddings;
use Laravel\Ai\Enums\Lab;
use Laravel\Ai\Files\Image;
use Laravel\Ai\Files\Video;

$response = Embeddings::for([
    'A vineyard at sunset.',
    Image::fromStorage('vineyard.jpg'),
    Video::fromPath('/home/laravel/tour.mp4'),
])->generate(Lab::Gemini);
```

多模态输入使用与[附件相同的文件类](#attachments)。这些文件可以从本地路径、文件系统磁盘、远程 URL 或 Base64 编码的内容创建。图像、文档和视频还可以从上传的文件创建，而文档还可以从原始字符串内容创建：

```php
use Laravel\Ai\Files\Audio;
use Laravel\Ai\Files\Document;
use Laravel\Ai\Files\Image;
use Laravel\Ai\Files\Video;

Image::fromPath('/home/laravel/photo.jpg');
Image::fromStorage('photo.jpg');
Image::fromUpload($request->file('photo'));

Audio::fromPath('/home/laravel/clip.mp3');
Audio::fromStorage('clip.mp3');

Video::fromPath('/home/laravel/video.mp4');
Video::fromStorage('video.mp4');
Video::fromUpload($request->file('video'));

Document::fromUrl('https://example.com/report.pdf');
Document::fromString('Laravel is a PHP framework.', 'text/plain');
Document::fromUpload($request->file('report'));
```

> [!NOTE]
> VoyageAI 不允许在单次请求中混用远程 URL 媒体和 Base64 编码的媒体。本地文件、磁盘存储文件和上传文件会以 Base64 编码内容发送，文本输入可以与任一媒体来源结合使用。请查阅你的提供商文档，以确定可用的多模态模型和输入类型。

<a id="querying-embeddings" name="querying-embeddings"></a>
### 查询向量嵌入

生成向量嵌入后，通常会将其存储在数据库的 `vector` 列中以便后续查询。Laravel 通过 `pgvector` 扩展为 PostgreSQL 上的向量列提供原生支持，同时也支持 MariaDB。首先，在数据库迁移中定义一个 `vector` 列，并指定维度数：

```php
Schema::ensureVectorExtensionExists();

Schema::create('documents', function (Blueprint $table) {
    $table->id();
    $table->string('title');
    $table->text('content');
    $table->vector('embedding', dimensions: 1536);
    $table->timestamps();
});
```

你还可以添加向量索引以加速相似度搜索。对向量列调用 `index` 时，Laravel 会自动创建一个使用余弦距离的 HNSW 索引：

```php
$table->vector('embedding', dimensions: 1536)->index();
```

在你的 Eloquent 模型上，应使用 `AsVector` 类型转换来转换向量列：

```php
use Illuminate\Database\Eloquent\Casts\AsVector;

protected function casts(): array
{
    return [
        'embedding' => AsVector::class,
    ];
}
```

要查询相似记录，请使用 `whereVectorSimilarTo` 方法。该方法会根据最小余弦相似度（介于 `0.0` 到 `1.0` 之间，其中 `1.0` 表示完全相同）过滤结果，并按相似度排序：

```php
use App\Models\Document;

$documents = Document::query()
    ->whereVectorSimilarTo('embedding', $queryEmbedding, minSimilarity: 0.4)
    ->limit(10)
    ->get();
```

`$queryEmbedding` 可以是浮点数数组或普通字符串。当传入字符串时，Laravel 会自动为其生成向量嵌入：

```php
$documents = Document::query()
    ->whereVectorSimilarTo('embedding', 'best wineries in Napa Valley')
    ->limit(10)
    ->get();
```

如果需要更细粒度的控制，你可以独立使用更底层的 `whereVectorDistanceLessThan`、`selectVectorDistance` 和 `orderByVectorDistance` 方法：

```php
$documents = Document::query()
    ->select('*')
    ->selectVectorDistance('embedding', $queryEmbedding, as: 'distance')
    ->whereVectorDistanceLessThan('embedding', $queryEmbedding, maxDistance: 0.3)
    ->orderByVectorDistance('embedding', $queryEmbedding)
    ->limit(10)
    ->get();
```

如果你想让智能体具备以工具形式执行相似度搜索的能力，请查阅[相似度搜索](#similarity-search)工具文档。

> [!NOTE]
> 向量查询目前仅支持使用 `pgvector` 扩展的 PostgreSQL 连接，或使用原生向量支持的 MariaDB 11.7 及更高版本。

<a id="caching-embeddings" name="caching-embeddings"></a>
### 缓存向量嵌入

向量嵌入生成可以进行缓存，以避免对相同输入重复发起 API 调用。要启用缓存，请将 `ai.caching.embeddings.cache` 配置项设为 `true`：

```php
'caching' => [
    'embeddings' => [
        'cache' => true,
        'store' => env('CACHE_STORE', 'database'),
        'individually' => true,
        // ...
    ],
],
```

启用缓存后，向量嵌入将缓存 30 天。缓存键基于提供商、模型、维度和输入内容生成，确保相同请求直接返回缓存结果，而不同配置则会重新生成向量嵌入。

默认情况下，每个输入的向量嵌入都会按其自身的键单独缓存，因此即使输入集合或其顺序发生变化，后续请求仍可命中之前见过的输入的缓存。如果希望将整组输入作为一个整体在单个键下缓存，请将 `ai.caching.embeddings.individually` 配置项设为 `false`。

即使全局缓存已禁用，你也可以使用 `cache` 方法为特定请求启用缓存：

```php
$response = Embeddings::for(['Napa Valley has great wine.'])
    ->cache()
    ->generate();
```

你可以以秒为单位指定自定义的缓存时长：

```php
$response = Embeddings::for(['Napa Valley has great wine.'])
    ->cache(seconds: 3600) // Cache for 1 hour
    ->generate();
```

`Stringable` 的 `toEmbeddings` 方法也接受 `cache` 参数：

```php
// Cache with default duration...
$embeddings = Str::of('Napa Valley has great wine.')->toEmbeddings(cache: true);

// Cache for a specific duration...
$embeddings = Str::of('Napa Valley has great wine.')->toEmbeddings(cache: 3600);
```
<a id="reranking" name="reranking"></a>
## 重排序

重排序（Reranking）允许你根据一组文档与给定查询的相关性对它们重新排序。这对于借助语义理解来改善搜索结果非常有用：

可以使用 `Laravel\Ai\Reranking` 类来对文档进行重排序：

```php
use Laravel\Ai\Reranking;

$response = Reranking::of([
    'Django is a Python web framework.',
    'Laravel is a PHP web application framework.',
    'React is a JavaScript library for building user interfaces.',
])->rerank('PHP frameworks');

// Access the top result...
$response->first()->document; // "Laravel is a PHP web application framework."
$response->first()->score;    // 0.95
$response->first()->index;    // 1 (original position)
```

可以使用 `limit` 方法限制返回的结果数量，同时可以使用 `timeout` 方法指定 HTTP 超时时间（单位为秒，默认为 30）：

```php
$response = Reranking::of($documents)
    ->limit(5)
    ->timeout(60)
    ->rerank('search query');
```

<a id="reranking-collections" name="reranking-collections"></a>
### 对集合进行重排序

为了方便起见，可以使用 `rerank` 宏对 Laravel 集合进行重排序。第一个参数指定用于重排序的一个或多个字段，第二个参数则是查询内容：

```php
// Rerank by a single field...
$posts = Post::all()
    ->rerank('body', 'Laravel tutorials');

// Rerank by multiple fields (sent as JSON)...
$reranked = $posts->rerank(['title', 'body'], 'Laravel tutorials');

// Rerank using a closure to build the document...
$reranked = $posts->rerank(
    fn ($post) => $post->title.': '.$post->body,
    'Laravel tutorials'
);
```

你还可以限制结果数量并指定提供商：

```php
$reranked = $posts->rerank(
    by: 'content',
    query: 'Laravel tutorials',
    limit: 10,
    provider: Lab::Cohere,
    timeout: 60,
);
```

<a id="classification" name="classification"></a>
## 分类

> [!WARNING]
> 分类功能目前处于实验阶段，其 API 在 AI SDK 未来的次要版本中可能会发生变化。

分类功能允许你针对给定的字符串或数据数组提出一组固定问题，并为每个问题返回带有概率支撑的类型化答案，而非自由格式的文本。这在路由、内容审核和评分等场景中非常有用——在这些场景下，你需要将答案与阈值进行比较，或在测试中对其结果进行断言。

可以使用 `Laravel\Ai\Classification` 类对内容进行分类。每个问题都会分配一个键，随后可以使用该键从响应中获取对应的答案：

```php
use Laravel\Ai\Classification;
use Laravel\Ai\Classification\Boolean;
use Laravel\Ai\Classification\Choice;
use Laravel\Ai\Classification\Score;

$result = Classification::of($supportRequest)
    ->questions([
        'urgent' => new Boolean('Does this request need an immediate response?', [
            'true' => 'Explicitly time-sensitive',
            'false' => 'No urgency expressed',
        ]),
        'department' => new Choice('Which team should handle this request?', [
            'billing' => 'Payments, invoices, and refunds',
            'technical' => 'Bugs, outages, and integrations',
            'sales' => 'Pricing, plans, and upgrades',
        ]),
        'frustration' => new Score('How frustrated is the customer?', [
            'Calm',
            'Frustrated',
            'Very angry',
        ]),
    ])
    ->classify();
```

`Boolean` 问题返回答案为“true”的概率。可以使用 `isTrue` 方法来判断该概率是否达到给定阈值（默认为 `0.5`）：

```php
$result['urgent']->probability;             // 0.94
$result['urgent']->isTrue(threshold: 0.8);  // true
```

`Choice` 问题会返回给定选项之一以及每个选项的概率。`confidence` 属性表示提供商在整组概率上的确定程度；当提供商无法衡量该指标时，其值为 `null`：

```php
$result['department']->choice;                      // 'technical'
$result['department']->probabilityOf('technical');  // 0.87
$result['department']->probabilities;               // ['billing' => 0.08, 'technical' => 0.87, 'sales' => 0.05]
$result['department']->confidence;                  // 0.82
```

`Score` 问题返回在所提供的有序等级上的位置。`score` 属性是按概率加权计算的结果，可能会落在两个等级之间；而 `level` 和 `label` 方法则用于描述最可能的等级：

```php
$result['frustration']->score;          // 1.24, the probability-weighted level
$result['frustration']->level();        // 1, the most probable level
$result['frustration']->label();        // 'Frustrated'
$result['frustration']->normalized();   // 0.62, the score as a fraction of the highest level
$result['frustration']->probabilities;  // [0.12, 0.52, 0.36]
```

当单句不足以表述时，传递给 `Boolean` 问题的判断标准、传递给 `Choice` 问题的选项描述，以及传递给 `Score` 问题的等级都可以是数组。`Choice` 问题至少需要两个选项，而 `Score` 问题至少需要两个等级。

该响应支持迭代、计数以及像数组一样访问。此外，可以使用 `answer` 方法获取单个答案，而 `collect` 方法则会将所有答案作为一个[集合](/php/docs/13.x/collections)返回：

```php
$result->answer('urgent');
$result->collect();

$result->usage;
$result->meta->provider;
```

<a id="classifying-images" name="classifying-images"></a>
### 图片分类

使用 OpenAI、OpenAI 兼容、Gemini、TypeSafe 或 OpenRouter 提供商时，可以将图片作为第二个参数传递给 `of` 方法，从而与给定内容一起进行分类。图片可以使用与[用于附件的文件类](#attachments)相同的类来创建：

```php
use Laravel\Ai\Classification;
use Laravel\Ai\Classification\Boolean;
use Laravel\Ai\Files\Image;

$result = Classification::of('Inspect the product in this photo.', [
    Image::fromPath($photo),
])
    ->question('damaged', new Boolean('Does the product have visible damage?'))
    ->classify(provider: 'openai');
```

要在问题中引用特定图片，请使用字符串键来附加图片。SDK 会将每张图片的键作为其名称发送给提供商：

```php
$result = Classification::of('Inspect the products in these photos.', [
    'front' => Image::fromPath($front),
    'back' => Image::fromPath($back),
])
    ->question('damaged', new Boolean('Is the product in `front` or `back` damaged?'))
    ->classify();
```

<a id="yes-or-no-decisions" name="yes-or-no-decisions"></a>
### 是或否决策

对于单个“是或否”的决策，你可以使用 Laravel 的 `Stringable` 类上提供的 `decide` 方法，它会直接返回一个布尔值而不是完整的响应对象。你可以描述“是”和“否”分别代表什么含义，并指定答案必须达到的概率阈值（默认为 `0.5`）：

```php
use Illuminate\Support\Str;

if (Str::of($message)->decide('Is this spam?')) {
    // ...
}

$spam = Str::of($message)->decide('Is this spam?', criteria: [
    'true' => 'Unsolicited bulk mail.',
    'false' => 'A genuine message from a customer.',
], threshold: 0.9);
```

<a id="choosing-from-collections" name="choosing-from-collections"></a>
### 从集合中选择

要从选项列表中快速选择单个项目，可以使用 Laravel 的 `Collection` 类上提供的 `decide` 方法。该方法接收一个问题和待分类的文本，并返回集合中被选中的项目。

字符串和枚举集合可以直接使用，而其他类型的项目应通过 `by` 参数进行命名。你还可以通过 `describe` 参数提供一个字段、字段数组或闭包，以便向模型提供关于每个选项的更多细节：

```php
$department = collect(['billing', 'technical', 'sales'])
    ->decide('Which team should handle this request?', $ticket->body);

$priority = collect(Priority::cases())
    ->decide('How urgent is this request?', $ticket->body);

$department = Department::all()->decide(
    'Which department should handle this request?',
    $ticket->body,
    by: 'name',
    describe: 'description',
);
```

通过 `describe` 参数定义的描述将作为模型判断文本是否匹配该选项的依据，这在仅凭选项名称存在歧义时非常有帮助。当向 `describe` 参数传入闭包时，它会接收集合中的每一项，并应返回描述该项的字符串或数组：

```php
$priority = collect(Priority::cases())->decide(
    'How urgent is this request?',
    $ticket->body,
    describe: fn (Priority $priority) => $priority->description(),
);
```

当字符串集合使用字符串作为键时，其键将用作选项，其值将用作对应的描述，最终返回被选中的键。如果指定了 `threshold` 且所选选项的概率低于该阈值，则返回 `null`：

```php
$department = collect([
    'billing' => 'Payments, invoices, and refunds',
    'technical' => 'Bugs, outages, and integrations',
])->decide('Which team should handle this request?', $ticket->body, threshold: 0.6) ?? 'triage';
```

<a id="files" name="files"></a>
## 文件

可以使用 `Laravel\Ai\Files` 类或各个独立的文件类将文件存储到你的 AI 提供商处，以便后续在对话中使用。这对于需要多次引用而不想重复上传的大型文档或文件非常有用：

```php
use Laravel\Ai\Files\Document;
use Laravel\Ai\Files\Image;

// Store a file from a local path...
$response = Document::fromPath('/home/laravel/document.pdf')->put();
$response = Image::fromPath('/home/laravel/photo.jpg')->put();

// Store a file that is stored on a filesystem disk...
$response = Document::fromStorage('document.pdf', disk: 'local')->put();
$response = Image::fromStorage('photo.jpg', disk: 'local')->put();

// Store a file that is stored on a remote URL...
$response = Document::fromUrl('https://example.com/document.pdf')->put();
$response = Image::fromUrl('https://example.com/photo.jpg')->put();

return $response->id;
```

你也可以存储原始内容或已上传的文件：

```php
use Laravel\Ai\Files;
use Laravel\Ai\Files\Document;

// Store raw content...
$stored = Document::fromString('Hello, World!', 'text/plain')->put();

// Store an uploaded file...
$stored = Document::fromUpload($request->file('document'))->put();
```

文件存储完成后，通过 Agent 生成文本时可以直接引用该文件，而无需重新上传：

```php
use App\Ai\Agents\SalesCoach;
use Laravel\Ai\Files;

$response = (new SalesCoach)->prompt(
    'Analyze the attached sales transcript...',
    attachments: [
        Files\Document::fromId('file-id') // Attach a stored document...
    ]
);
```

要检索之前存储的文件，请在文件实例上使用 `get` 方法：

```php
use Laravel\Ai\Files\Document;

$file = Document::fromId('file-id')->get();

$file->id;
$file->mimeType();
```

要从提供商处删除文件，请使用 `delete` 方法：

```php
Document::fromId('file-id')->delete();
```

默认情况下，`Files` 类使用应用程序 `config/ai.php` 配置文件中设置的默认 AI 提供商。对于大多数操作，你可以使用 `provider` 参数指定不同的提供商：

```php
$response = Document::fromPath(
    '/home/laravel/document.pdf'
)->put(provider: Lab::Anthropic);
```

可以使用 `withProviderOptions` 方法传递特定于提供商的上传选项。例如，你可以设置 OpenAI 的文件 `purpose`：

```php
use Laravel\Ai\Files\Document;

$response = Document::fromPath('/home/laravel/knowledge.txt')
    ->withProviderOptions(['purpose' => 'assistants'])
    ->put();
```

要按提供商限定选项作用域，请传入一个接收当前提供商的闭包：

```php
use Laravel\Ai\Enums\Lab;
use Laravel\Ai\Files\Document;

$response = Document::fromPath('/home/laravel/training.jsonl')
    ->withProviderOptions(fn (Lab|string $provider) => match ($provider) {
        Lab::OpenAI => ['purpose' => 'fine-tune'],
        default => [],
    })
    ->put();
```

<a id="using-stored-files-in-conversations" name="using-stored-files-in-conversations"></a>
### 在对话中使用已存储的文件

将文件存储到提供商处后，可以使用 `Document` 或 `Image` 类上的 `fromId` 方法在 Agent 对话中引用该文件：

```php
use App\Ai\Agents\DocumentAnalyzer;
use Laravel\Ai\Files;
use Laravel\Ai\Files\Document;

$stored = Document::fromPath('/path/to/report.pdf')->put();

$response = (new DocumentAnalyzer)->prompt(
    'Summarize this document.',
    attachments: [
        Document::fromId($stored->id),
    ],
);
```

同样，可以使用 `Image` 类来引用已存储的图片：

```php
use Laravel\Ai\Files;
use Laravel\Ai\Files\Image;

$stored = Image::fromPath('/path/to/photo.jpg')->put();

$response = (new ImageAnalyzer)->prompt(
    'What is in this image?',
    attachments: [
        Image::fromId($stored->id),
    ],
);
```

<a id="vector-stores" name="vector-stores"></a>
## 向量存储

向量存储（Vector stores）允许你创建可搜索的文件集合，用于检索增强生成（RAG）。`Laravel\Ai\Stores` 类提供了创建、检索和删除向量存储的方法：

```php
use Laravel\Ai\Stores;

// Create a new vector store...
$store = Stores::create('Knowledge Base');

// Create a store with additional options...
$store = Stores::create(
    name: 'Knowledge Base',
    description: 'Documentation and reference materials.',
    expiresWhenIdleFor: days(30),
);

return $store->id;
```

要按 ID 检索现有的向量存储，请使用 `get` 方法：

```php
use Laravel\Ai\Stores;

$store = Stores::get('store_id');

$store->id;
$store->name;
$store->fileCounts;
$store->ready;
```

要删除向量存储，请在 `Stores` 类或存储实例上使用 `delete` 方法：

```php
use Laravel\Ai\Stores;

// Delete by ID...
Stores::delete('store_id');

// Or delete via a store instance...
$store = Stores::get('store_id');

$store->delete();
```

<a id="adding-files-to-stores" name="adding-files-to-stores"></a>
### 向存储中添加文件

拥有向量存储后，可以使用 `add` 方法向其中添加[文件](#files)。添加到存储中的文件会自动建立索引，以便使用[文件搜索提供商工具](#file-search)进行语义搜索：

```php
use Laravel\Ai\Files\Document;
use Laravel\Ai\Stores;

$store = Stores::get('store_id');

// Add a file that has already been stored with the provider...
$document = $store->add('file_id');
$document = $store->add(Document::fromId('file_id'));

// Or, store and add a file in one step...
$document = $store->add(Document::fromPath('/path/to/document.pdf'));
$document = $store->add(Document::fromStorage('manual.pdf'));
$document = $store->add($request->file('document'));

$document->id;
$document->fileId;
```

> **注意：** 通常情况下，将先前已存储的文件添加到向量存储时，返回的文档 ID 会与该文件先前分配的 ID 一致；不过，部分向量存储提供商可能会返回一个新的、不同的“文档 ID”。因此，建议你始终在数据库中同时保存这两个 ID，以备将来引用。

向 Gemini 存储添加文件时，Laravel 会等待导入完成，从而确保该调用返回后文档即可被搜索。如果导入失败或超过五分钟，将会抛出 `Laravel\Ai\Exceptions\AiException` 异常，因此你可能需要考虑在[队列任务](/php/docs/13.x/queues)中添加 Gemini 文件。

向存储中添加文件时，你可以为文件附加元数据。随后在使用[文件搜索提供商工具](#file-search)时，可以利用这些元数据来过滤搜索结果：

```php
$store->add(Document::fromPath('/path/to/document.pdf'), metadata: [
    'author' => 'Taylor Otwell',
    'department' => 'Engineering',
    'year' => 2026,
]);
```

要从存储中移除文件，请使用 `remove` 方法：

```php
$store->remove('file_id');
```

从向量存储中移除文件并不会将其从提供商的[文件存储](#files)中删除。要从向量存储中移除文件并将其从文件存储中永久删除，请使用 `deleteFile` 参数：

```php
$store->remove('file_abc123', deleteFile: true);
```

<a id="usage" name="usage"></a>
## 用量

每个响应都包含一个 `usage` 属性，其中记录了提供商报告的 token 数量。输入和输出计数均为总计值，因此计为缓存或推理 token 的部分也包含在各自所属的总计中：

```php
$response = (new SalesCoach)->prompt('Analyze this sales transcript...');

$response->usage->inputTokens;
$response->usage->outputTokens;
$response->usage->totalTokens();
```

文本生成会返回一个 `Laravel\Ai\Responses\Data\TextUsage` 实例，对这些总计值进行了进一步细分。当提供商未报告某项数值时，该值将为 `null` 而非 `0`：

```php
$response->usage->cacheReadInputTokens; // Subset of the input tokens read from a prompt cache...
$response->usage->cacheWriteInputTokens; // Subset of the input tokens written to a prompt cache...
$response->usage->reasoningTokens; // Subset of the output tokens spent on reasoning...

$response->usage->uncachedInputTokens(); // Input tokens that were neither read from nor written to the cache...
```

缓存读取、缓存写入以及未缓存的输入会按不同的费率计费，因此你应当分别对这三项计数进行计价，而不是仅使用输入总计。

其余功能会返回包含各自专属计数的用量对象：

<div class="overflow-auto">

| 功能 | 用量对象 | 额外包含 |
|---|---|---|
| 文本、分类 | `TextUsage` | 缓存读取、缓存写入和推理 token |
| 图片 | `ImageUsage` | `imageInputTokens` 和 `imageOutputTokens` |
| 转录 | `TranscriptionUsage` | `audioSeconds`，即所转录音频的时长 |
| 重排序 | `RerankingUsage` | `searchUnits`，部分提供商以此代替 token 进行计费 |
| 音频、向量嵌入 | `Usage` | |

</div>

并非所有提供商都会报告所有计数，提供商未报告的计数将为 `null`：

```php
use Laravel\Ai\Image;
use Laravel\Ai\Transcription;

Image::of('A donut sitting on the kitchen counter')->generate()->usage->imageOutputTokens;

Transcription::fromPath('/home/laravel/meeting.mp3')->generate()->usage->audioSeconds;
```

<a id="failover" name="failover"></a>
## 故障转移

在发起提示词请求或生成其他媒体时，你可以提供一个提供商 / 模型数组，以便在主提供商遇到服务中断或限流时自动故障转移到备用提供商 / 模型：

```php
use App\Ai\Agents\SalesCoach;
use Laravel\Ai\Enums\Lab;
use Laravel\Ai\Image;

$response = (new SalesCoach)->prompt(
    'Analyze this sales transcript...',
    provider: [Lab::OpenAI, Lab::Anthropic],
);

$image = Image::of('A donut sitting on the kitchen counter')
    ->generate(provider: [Lab::Gemini, Lab::xAI]);
```

只有当抛出 `FailoverableException` 异常时才会触发故障转移——例如限流（`RateLimitedException`）、提供商过载或不可用（`ProviderOverloadedException`），或额度不足（`InsufficientCreditsException`）。普通错误（如验证错误或错误请求）不会触发故障转移。

当你传入一个简单的提供商列表（例如 `[Lab::OpenAI, Lab::Anthropic]`）时，每个提供商都会使用其默认模型。要为故障转移链中的每个提供商指定特定模型，请传入一个以提供商为键的关联数组，并使用 `Lab` 枚举的 `value` 作为键（枚举项不能直接用作 PHP 数组键）：

```php
use Laravel\Ai\Enums\Lab;

$response = (new SalesCoach)->prompt(
    'Analyze this sales transcript...',
    provider: [
        Lab::Gemini->value => 'gemini-3-flash-preview',
        Lab::DeepSeek->value => 'deepseek-v4-pro',
    ],
);
```

<a id="testing" name="testing"></a>
## 测试

当模拟队列化的图片、音频、转录或向量嵌入生成时，注册在该队列化生成任务上的任何 `then` 回调都会接收模拟响应并被调用，从而使你能够测试回调内部的逻辑。如果你不希望调用这些回调，也可以同时使用 `Queue::fake()` 来模拟队列。

<a id="testing-agents" name="testing-agents"></a>
### Agent

要在测试期间模拟 Agent 的响应，请在 Agent 类上调用 `fake` 方法。你可以选择性地提供一个响应数组或一个闭包：

```php
use App\Ai\Agents\SalesCoach;
use Laravel\Ai\Prompts\AgentPrompt;

// Automatically generate a fixed response for every prompt...
SalesCoach::fake();

// Provide a list of prompt responses...
SalesCoach::fake([
    'First response',
    'Second response',
]);

// Dynamically handle prompt responses based on the incoming prompt...
SalesCoach::fake(function (AgentPrompt $prompt) {
    return 'Response for: '.$prompt->prompt;
});
```

当模拟返回结构化输出的 Agent 时，你可以提供数组作为响应。Agent 将返回包含给定数据的结构化响应：

```php
SalesCoach::fake([
    ['score' => 87],
]);
```

你还可以模拟正在等待工具批准的响应：

```php
use Laravel\Ai\Approvals\PendingApproval;
use Laravel\Ai\Responses\AgentResponse;

FileAssistant::fake([
    AgentResponse::fakeWithPendingApprovals([
        new PendingApproval(
            id: 'call_abc',
            tool: 'DeleteFile',
            arguments: ['path' => 'invoice.pdf'],
            reason: 'This will permanently delete a file.',
        ),
    ]),
]);

$response = (new FileAssistant)->prompt('Delete the invoice.');

$response->hasPendingApprovals(); // true
```

此外，你还可以模拟包含推理过程（reasoning）的响应。该模拟会触发推理事件，因此推理过程也会在流式运行中上报：

```php
use Laravel\Ai\Responses\AgentResponse;

SalesCoach::fake([
    AgentResponse::fakeWithReasoning('They asked about pricing.', 'Plans start at $10.'),
]);

$response = (new SalesCoach)->stream('What does it cost?');

foreach ($response as $event) {
    // ...
}

$response->reasoning; // 'They asked about pricing.'
```

> **注意：** 当在返回结构化输出的 Agent 上调用 `Agent::fake()` 且未显式提供模拟输出时，Laravel 将自动生成符合该 Agent 所定义输出模式（schema）的模拟数据。

向 Agent 发起提示词请求后，你可以对接收到的提示词进行断言：

```php
use Laravel\Ai\Prompts\AgentPrompt;

SalesCoach::assertPrompted('Analyze this...');

SalesCoach::assertPrompted(function (AgentPrompt $prompt) {
    return $prompt->contains('Analyze');
});

SalesCoach::assertPromptedTimes(3);

SalesCoach::assertNotPrompted('Missing prompt');

SalesCoach::assertNeverPrompted();
```

在断言批准续行（approval continuation）时，你可以检查提示词的批准决策：

```php
use Laravel\Ai\Approvals\Decisions;
use Laravel\Ai\Prompts\AgentPrompt;

FileAssistant::fake();

(new FileAssistant)->prompt(Decisions::from([
    'call_abc' => true,
]));

FileAssistant::assertPrompted(function (AgentPrompt $prompt) {
    return $prompt->hasApprovalDecisions()
        && $prompt->approvalDecisions->get('call_abc')->isApproved();
});
```

对于队列化的 Agent 调用，请使用队列断言方法：

```php
use Laravel\Ai\QueuedAgentPrompt;

SalesCoach::assertQueued('Analyze this...');

SalesCoach::assertQueued(function (QueuedAgentPrompt $prompt) {
    return $prompt->contains('Analyze');
});

SalesCoach::assertNotQueued('Missing prompt');

SalesCoach::assertNeverQueued();
```

为确保所有 Agent 调用都有对应的模拟响应，你可以使用 `preventStrayPrompts`。如果某个 Agent 在未定义模拟响应的情况下被调用，将会抛出异常：

```php
SalesCoach::fake()->preventStrayPrompts();
```

<a id="testing-images" name="testing-images"></a>
### 图片

可以通过在 `Image` 类上调用 `fake` 方法来模拟图片生成。一旦图片生成被模拟，就可以对已记录的图片生成提示词执行各种断言：

```php
use Laravel\Ai\Image;
use Laravel\Ai\Prompts\ImagePrompt;
use Laravel\Ai\Prompts\QueuedImagePrompt;

// Automatically generate a fixed response for every prompt...
Image::fake();

// Provide a list of prompt responses...
Image::fake([
    base64_encode($firstImage),
    base64_encode($secondImage),
]);

// Dynamically handle prompt responses based on the incoming prompt...
Image::fake(function (ImagePrompt $prompt) {
    return base64_encode('...');
});
```

生成图片后，你可以对接收到的提示词进行断言：

```php
Image::assertGenerated(function (ImagePrompt $prompt) {
    return $prompt->contains('sunset') && $prompt->isLandscape();
});

Image::assertNotGenerated(
    fn (ImagePrompt $prompt) => $prompt->contains('Missing prompt')
);

Image::assertNothingGenerated();
```

对于队列化的图片生成，请使用队列断言方法：

```php
Image::assertQueued(
    fn (QueuedImagePrompt $prompt) => $prompt->contains('sunset')
);

Image::assertNotQueued(
    fn (QueuedImagePrompt $prompt) => $prompt->contains('Missing prompt')
);

Image::assertNothingQueued();
```

为确保所有图片生成都有对应的模拟响应，你可以使用 `preventStrayImages`。如果在未定义模拟响应的情况下生成图片，将会抛出异常：

```php
Image::fake()->preventStrayImages();
```

<a id="testing-audio" name="testing-audio"></a>
### 音频

可以通过在 `Audio` 类上调用 `fake` 方法来模拟音频生成。一旦音频生成被模拟，就可以对已记录的音频生成提示词执行各种断言：

```php
use Laravel\Ai\Audio;
use Laravel\Ai\Prompts\AudioPrompt;
use Laravel\Ai\Prompts\QueuedAudioPrompt;

// Automatically generate a fixed response for every prompt...
Audio::fake();

// Provide a list of prompt responses...
Audio::fake([
    base64_encode($firstAudio),
    base64_encode($secondAudio),
]);

// Dynamically handle prompt responses based on the incoming prompt...
Audio::fake(function (AudioPrompt $prompt) {
    return base64_encode('...');
});
```

生成音频后，你可以对接收到的提示词进行断言：

```php
Audio::assertGenerated(function (AudioPrompt $prompt) {
    return $prompt->contains('Hello') && $prompt->isFemale();
});

Audio::assertNotGenerated(
    fn (AudioPrompt $prompt) => $prompt->contains('Missing prompt')
);

Audio::assertNothingGenerated();
```

对于队列化的音频生成，请使用队列断言方法：

```php
Audio::assertQueued(
    fn (QueuedAudioPrompt $prompt) => $prompt->contains('Hello')
);

Audio::assertNotQueued(
    fn (QueuedAudioPrompt $prompt) => $prompt->contains('Missing prompt')
);

Audio::assertNothingQueued();
```

为确保所有音频生成都有对应的模拟响应，你可以使用 `preventStrayAudio`。如果在未定义模拟响应的情况下生成音频，将会抛出异常：

```php
Audio::fake()->preventStrayAudio();
```

<a id="testing-transcriptions" name="testing-transcriptions"></a>
### 转录

可以通过在 `Transcription` 类上调用 `fake` 方法来模拟转录生成。一旦转录生成被模拟，就可以对已记录的转录生成提示词执行各种断言：

```php
use Laravel\Ai\Transcription;
use Laravel\Ai\Prompts\TranscriptionPrompt;
use Laravel\Ai\Prompts\QueuedTranscriptionPrompt;

// Automatically generate a fixed response for every prompt...
Transcription::fake();

// Provide a list of prompt responses...
Transcription::fake([
    'First transcription text.',
    'Second transcription text.',
]);

// Dynamically handle prompt responses based on the incoming prompt...
Transcription::fake(function (TranscriptionPrompt $prompt) {
    return 'Transcribed text...';
});
```

生成转录后，你可以对接收到的提示词进行断言：

```php
Transcription::assertGenerated(function (TranscriptionPrompt $prompt) {
    return $prompt->language === 'en' && $prompt->isDiarized();
});

Transcription::assertNotGenerated(
    fn (TranscriptionPrompt $prompt) => $prompt->language === 'fr'
);

Transcription::assertNothingGenerated();
```

对于队列化的转录生成，请使用队列断言方法：

```php
Transcription::assertQueued(
    fn (QueuedTranscriptionPrompt $prompt) => $prompt->isDiarized()
);

Transcription::assertNotQueued(
    fn (QueuedTranscriptionPrompt $prompt) => $prompt->language === 'fr'
);

Transcription::assertNothingQueued();
```

为确保所有转录生成都有对应的模拟响应，你可以使用 `preventStrayTranscriptions`。如果在未定义模拟响应的情况下生成转录，将会抛出异常：

```php
Transcription::fake()->preventStrayTranscriptions();
```
<a id="testing-embeddings" name="testing-embeddings"></a>
### 向量嵌入

可以通过调用 `Embeddings` 类的 `fake` 方法来模拟向量嵌入生成。模拟向量嵌入后，就可以针对已记录的向量嵌入生成提示词执行各种断言：

```php
use Laravel\Ai\Embeddings;
use Laravel\Ai\Prompts\EmbeddingsPrompt;
use Laravel\Ai\Prompts\QueuedEmbeddingsPrompt;

// Automatically generate fake embeddings of the proper dimensions for every prompt...
Embeddings::fake();

// Provide a list of prompt responses...
Embeddings::fake([
    [$firstEmbeddingVector],
    [$secondEmbeddingVector],
]);

// Dynamically handle prompt responses based on the incoming prompt...
Embeddings::fake(function (EmbeddingsPrompt $prompt) {
    return array_map(
        fn () => Embeddings::fakeEmbedding($prompt->dimensions),
        $prompt->inputs
    );
});
```

生成向量嵌入后，你可以对收到的提示词进行断言：

```php
Embeddings::assertGenerated(function (EmbeddingsPrompt $prompt) {
    return $prompt->contains('Laravel') && $prompt->dimensions === 1536;
});

Embeddings::assertNotGenerated(
    fn (EmbeddingsPrompt $prompt) => $prompt->contains('Other')
);

Embeddings::assertNothingGenerated();
```

对于加入队列的向量嵌入生成操作，请使用队列断言方法：

```php
Embeddings::assertQueued(
    fn (QueuedEmbeddingsPrompt $prompt) => $prompt->contains('Laravel')
);

Embeddings::assertNotQueued(
    fn (QueuedEmbeddingsPrompt $prompt) => $prompt->contains('Other')
);

Embeddings::assertNothingQueued();
```

为确保所有向量嵌入生成都有对应的模拟响应，你可以使用 `preventStrayEmbeddings`。如果在未定义模拟响应的情况下生成向量嵌入，将会抛出异常：

```php
Embeddings::fake()->preventStrayEmbeddings();
```

<a id="testing-reranking" name="testing-reranking"></a>
### 重排序

可以通过调用 `Reranking` 类的 `fake` 方法来模拟重排序操作：

```php
use Laravel\Ai\Reranking;
use Laravel\Ai\Prompts\RerankingPrompt;
use Laravel\Ai\Responses\Data\RankedDocument;

// Automatically generate a fake reranked responses...
Reranking::fake();

// Provide custom responses...
Reranking::fake([
    [
        new RankedDocument(index: 0, document: 'First', score: 0.95),
        new RankedDocument(index: 1, document: 'Second', score: 0.80),
    ],
]);
```

执行重排序后，你可以对已执行的操作进行断言：

```php
Reranking::assertReranked(function (RerankingPrompt $prompt) {
    return $prompt->contains('Laravel') && $prompt->limit === 5;
});

Reranking::assertNotReranked(
    fn (RerankingPrompt $prompt) => $prompt->contains('Django')
);

Reranking::assertNothingReranked();
```

<a id="testing-classification" name="testing-classification"></a>
### 分类

可以通过调用 `Classification` 类的 `fake` 方法来模拟分类操作。如果未提供自定义响应，Laravel 将自动生成符合每个问题格式的答案：

```php
use Laravel\Ai\Classification;
use Laravel\Ai\Prompts\ClassificationPrompt;
use Laravel\Ai\Responses\Data\BooleanAnswer;
use Laravel\Ai\Responses\Data\ChoiceAnswer;

// Automatically generate fake answers...
Classification::fake();

// Provide answers for specific questions...
Classification::fake([
    [
        'urgent' => new BooleanAnswer(0.94),
        'department' => new ChoiceAnswer('technical', [
            'billing' => 0.08,
            'technical' => 0.87,
            'sales' => 0.05,
        ], confidence: 0.82),
    ],
]);

// Build answers from the prompt...
Classification::fake(fn (ClassificationPrompt $prompt) => [
    'urgent' => new BooleanAnswer($prompt->contains('ASAP') ? 1.0 : 0.0),
]);
```

在模拟响应中省略的问题仍然会收到生成的答案，因此你的测试只需提供用于断言的答案即可。

执行分类后，你可以对已执行的操作进行断言：

```php
Classification::assertClassified(function (ClassificationPrompt $prompt) {
    return $prompt->contains('refund') && $prompt->asks('department');
});

Classification::assertNotClassified(
    fn (ClassificationPrompt $prompt) => $prompt->asks('sentiment')
);

Classification::assertNothingClassified();
```

<a id="testing-files" name="testing-files"></a>
### 文件

可以通过调用 `Files` 类的 `fake` 方法来模拟文件操作：

```php
use Laravel\Ai\Files;

Files::fake();
```

模拟文件操作后，你可以对已发生的上传和删除操作进行断言：

```php
use Laravel\Ai\Contracts\Files\StorableFile;
use Laravel\Ai\Files\Document;

// Store files...
Document::fromString('Hello, Laravel!', mimeType: 'text/plain')
    ->as('hello.txt')
    ->put();

// Make assertions...
Files::assertStored(fn (StorableFile $file) =>
    (string) $file === 'Hello, Laravel!' &&
        $file->mimeType() === 'text/plain'
);

Files::assertNotStored(fn (StorableFile $file) =>
    (string) $file === 'Hello, World!'
);

Files::assertNothingStored();
```

如果要针对文件删除进行断言，你可以传入一个文件 ID：

```php
Files::assertDeleted('file-id');
Files::assertNotDeleted('file-id');
Files::assertNothingDeleted();
```

<a id="testing-vector-stores" name="testing-vector-stores"></a>
### 向量存储

可以通过调用 `Stores` 类的 `fake` 方法来模拟向量存储操作。模拟存储也会自动模拟[文件操作](#files)：

```php
use Laravel\Ai\Stores;

Stores::fake();
```

模拟向量存储操作后，你可以对已创建或已删除的存储进行断言：

```php
use Laravel\Ai\Stores;

// Create store...
$store = Stores::create('Knowledge Base');

// Make assertions...
Stores::assertCreated('Knowledge Base');

Stores::assertCreated(fn (string $name, ?string $description) =>
    $name === 'Knowledge Base'
);

Stores::assertNotCreated('Other Store');

Stores::assertNothingCreated();
```

如果要针对存储删除进行断言，你可以提供存储 ID：

```php
Stores::assertDeleted('store_id');
Stores::assertNotDeleted('other_store_id');
Stores::assertNothingDeleted();
```

要断言文件已添加到存储或从存储中移除，请使用给定 `Store` 实例上的断言方法：

```php
Stores::fake();

$store = Stores::get('store_id');

// Add / remove files...
$store->add('added_id');
$store->remove('removed_id');

// Make assertions...
$store->assertAdded('added_id');
$store->assertRemoved('removed_id');

$store->assertNotAdded('other_file_id');
$store->assertNotRemoved('other_file_id');
```

如果文件在同一次请求中保存到提供商的[文件存储](#files)并添加到向量存储，你可能不知道该文件的提供商 ID。在这种情况下，你可以向 `assertAdded` 方法传入一个闭包，以针对已添加文件的内容进行断言：

```php
use Laravel\Ai\Contracts\Files\StorableFile;
use Laravel\Ai\Files\Document;

$store->add(Document::fromString('Hello, World!', 'text/plain')->as('hello.txt'));

$store->assertAdded(fn (StorableFile $file) => $file->name() === 'hello.txt');
$store->assertAdded(fn (StorableFile $file) => $file->content() === 'Hello, World!');
```

<a id="events" name="events"></a>
## 事件

Laravel AI SDK 会分发各种[事件](/php/docs/13.x/events)，包括：

- `AddingFileToStore`
- `AddingFileToStoreFailed`
- `AgentFailed`
- `AgentFailedOver`
- `AgentPrompted`
- `AgentStreamed`
- `AudioFailed`
- `AudioGenerated`
- `ClassificationFailed`
- `Classified`
- `Classifying`
- `CreatingStore`
- `CreatingStoreFailed`
- `EmbeddingsFailed`
- `EmbeddingsGenerated`
- `FileAddedToStore`
- `FileDeleted`
- `FileRemovedFromStore`
- `FileStored`
- `GeneratingAudio`
- `GeneratingEmbeddings`
- `GeneratingImage`
- `GeneratingTranscription`
- `ImageFailed`
- `ImageGenerated`
- `InvokingTool`
- `PromptingAgent`
- `ProviderFailedOver`
- `RemovingFileFromStore`
- `RemovingFileFromStoreFailed`
- `Reranked`
- `Reranking`
- `RerankingFailed`
- `StartingStep`
- `StepCompleted`
- `StepFailed`
- `StoreCreated`
- `StoreDeleted`
- `StoringFile`
- `StoringFileFailed`
- `StreamingAgent`
- `ToolApprovalRequested`
- `ToolApprovalResolved`
- `ToolFailed`
- `ToolInvoked`
- `TranscriptionFailed`
- `TranscriptionGenerated`

你可以监听其中任意事件来记录或存储 AI SDK 的使用信息。
