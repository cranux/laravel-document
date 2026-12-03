# Laravel MCP

- [简介](#introduction)
- [安装](#installation)
    - [发布路由](#publishing-routes)
- [创建服务器](#creating-servers)
    - [服务器注册](#server-registration)
    - [Web 服务器](#web-servers)
    - [本地服务器](#local-servers)
    - [缓存提示](#cache-hints)
- [工具](#tools)
    - [创建工具](#creating-tools)
    - [可搜索的工具目录](#searchable-tool-catalogs)
    - [工具输入 Schema](#tool-input-schemas)
    - [工具输出 Schema](#tool-output-schemas)
    - [验证工具参数](#validating-tool-arguments)
    - [工具依赖注入](#tool-dependency-injection)
    - [工具注解](#tool-annotations)
    - [条件注册工具](#conditional-tool-registration)
    - [工具响应](#tool-responses)
- [Prompts](#prompts)
    - [创建 Prompts](#creating-prompts)
    - [Prompt 参数](#prompt-arguments)
    - [验证 Prompt 参数](#validating-prompt-arguments)
    - [Prompt 依赖注入](#prompt-dependency-injection)
    - [条件注册 Prompt](#conditional-prompt-registration)
    - [Prompt 响应](#prompt-responses)
- [资源](#resources)
    - [创建资源](#creating-resources)
    - [资源模板](#resource-templates)
    - [资源 URI 和 MIME 类型](#resource-uri-and-mime-type)
    - [资源请求](#resource-request)
    - [资源依赖注入](#resource-dependency-injection)
    - [资源注解](#resource-annotations)
    - [条件注册资源](#conditional-resource-registration)
    - [资源响应](#resource-responses)
- [应用](#apps)
    - [创建应用资源](#creating-app-resources)
    - [从工具渲染应用](#rendering-apps-from-tools)
    - [应用工具可见性](#app-tool-visibility)
    - [应用配置](#app-configuration)
    - [使用 Boost 构建应用](#building-apps-with-boost)
- [技能](#skills)
- [元数据](#metadata)
- [图标](#icons)
- [客户端能力](#client-capabilities)
- [身份认证](#authentication)
    - [OAuth 2.1](#oauth)
    - [Sanctum](#sanctum)
- [授权](#authorization)
- [MCP 客户端](#client)
    - [连接到服务器](#client-connecting)
    - [命名客户端](#named-clients)
    - [客户端身份认证](#client-authentication)
    - [工具](#client-tools)
    - [Prompts](#client-prompts)
    - [资源](#client-resources)
- [测试服务器](#testing-servers)
    - [MCP Inspector](#mcp-inspector)
    - [单元测试](#unit-tests)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel MCP](https://github.com/laravel/mcp) 为 AI 客户端提供了一种简单且优雅的方式，通过 [Model Context Protocol](https://modelcontextprotocol.io/docs/getting-started/intro) 与你的 Laravel 应用进行交互。它提供了富有表现力的流畅接口，用于定义服务器、工具、资源和 Prompts，从而实现由 AI 驱动的应用交互。

<a id="installation" name="installation"></a>
## 安装

要开始使用，请使用 Composer 包管理器将 Laravel MCP 安装到你的项目中：

```shell
composer require laravel/mcp
```

<a id="publishing-routes" name="publishing-routes"></a>
### 发布路由

安装 Laravel MCP 后，执行 `vendor:publish` Artisan 命令以发布 `routes/ai.php` 文件，你将在该文件中定义你的 MCP 服务器：

```shell
php artisan vendor:publish --tag=ai-routes
```

该命令会在应用的 `routes` 目录中创建 `routes/ai.php` 文件，你可以用它来注册你的 MCP 服务器。

<a id="creating-servers" name="creating-servers"></a>
## 创建服务器

你可以使用 `make:mcp-server` Artisan 命令创建 MCP 服务器。服务器充当核心通信枢纽，向 AI 客户端暴露工具、资源和 Prompts 等 MCP 能力：

```shell
php artisan make:mcp-server WeatherServer
```

该命令将在 `app/Mcp/Servers` 目录中创建一个新的服务器类。生成的服务器类继承自 Laravel MCP 的基础 `Laravel\Mcp\Server` 类，并提供了用于配置服务器以及注册工具、资源和 Prompts 的注解属性（Attribute）和类属性：

```php
<?php

namespace App\Mcp\Servers;

use Laravel\Mcp\Server\Attributes\Instructions;
use Laravel\Mcp\Server\Attributes\Name;
use Laravel\Mcp\Server\Attributes\Version;
use Laravel\Mcp\Server;

#[Name('Weather Server')]
#[Version('1.0.0')]
#[Instructions('This server provides weather information and forecasts.')]
class WeatherServer extends Server
{
    /**
     * The tools registered with this MCP server.
     *
     * @var array<int, class-string<\Laravel\Mcp\Server\Tool>>
     */
    protected array $tools = [
        // GetCurrentWeatherTool::class,
    ];

    /**
     * The resources registered with this MCP server.
     *
     * @var array<int, class-string<\Laravel\Mcp\Server\Resource>>
     */
    protected array $resources = [
        // WeatherGuidelinesResource::class,
    ];

    /**
     * The prompts registered with this MCP server.
     *
     * @var array<int, class-string<\Laravel\Mcp\Server\Prompt>>
     */
    protected array $prompts = [
        // DescribeWeatherPrompt::class,
    ];
}
```

<a id="server-registration" name="server-registration"></a>
### 服务器注册

创建服务器后，你必须在 `routes/ai.php` 文件中注册它，使其可以被访问。Laravel MCP 提供了两种注册服务器的方法：`web` 用于可通过 HTTP 访问的服务器，`local` 用于命令行服务器。

<a id="web-servers" name="web-servers"></a>
### Web 服务器

Web 服务器是最常见的服务器类型，可通过 HTTP POST 请求访问，非常适合远程 AI 客户端或基于 Web 的集成。使用 `web` 方法注册 Web 服务器：

```php
use App\Mcp\Servers\WeatherServer;
use Laravel\Mcp\Facades\Mcp;

Mcp::web('/mcp/weather', WeatherServer::class);
```

与普通路由一样，你可以应用中间件来保护你的 Web 服务器：

```php
Mcp::web('/mcp/weather', WeatherServer::class)
    ->middleware(['throttle:mcp']);
```

<a id="local-servers" name="local-servers"></a>
### 本地服务器

本地服务器作为 Artisan 命令运行，非常适合构建本地 AI 助手集成，例如 [Laravel Boost](/php/docs/13.x/installation#installing-laravel-boost)。使用 `local` 方法注册本地服务器：

```php
use App\Mcp\Servers\WeatherServer;
use Laravel\Mcp\Facades\Mcp;

Mcp::local('weather', WeatherServer::class);
```

注册后，通常不需要你亲自手动运行 `mcp:start` Artisan 命令。相反，请配置你的 MCP 客户端（AI Agent）来启动服务器，或使用 [MCP Inspector](#mcp-inspector)。

<a id="cache-hints" name="cache-hints"></a>
### 缓存提示

Laravel MCP 会在可能被缓存的响应（例如服务器发现、原语列表和资源读取）中包含缓存提示（Cache Hints）。默认情况下，这些响应被标记为私有（private），生存时间（TTL）为 0 毫秒。

你可以使用 `Cacheable` 注解属性为服务器自定义默认缓存提示：

```php
use Laravel\Mcp\Enums\CacheScope;
use Laravel\Mcp\Server\Attributes\Cacheable;

#[Cacheable(ttlMs: 60_000, scope: CacheScope::Public)]
class WeatherServer extends Server
{
    /**
     * Get the cache hints for individual MCP methods.
     *
     * @return array<string, \Laravel\Mcp\Server\Attributes\Cacheable>
     */
    protected function cacheHints(): array
    {
        return [
            'tools/list' => new Cacheable(ttlMs: 30_000, scope: CacheScope::Public),
        ];
    }
}
```

`CacheScope::Private` 作用域将缓存的响应限制在相同的授权上下文（Context）内，而 `CacheScope::Public` 允许在用户之间共享响应。缓存提示仅起建议作用；由 MCP 客户端或宿主决定是否真正缓存响应。由 `cacheHints` 返回的方法级提示优先于服务器的 `Cacheable` 注解属性。

你可以通过将 `Cacheable` 注解属性应用于资源类来覆盖单个资源的服务器缓存提示：

```php
#[Cacheable(ttlMs: 300_000, scope: CacheScope::Public)]
class WeatherGuidelinesResource extends Resource
{
    // ...
}
```

资源的 `Cacheable` 注解属性优先于方法级提示和服务器的默认提示。

<a id="tools" name="tools"></a>
## 工具

工具使你的服务器能够暴露可供 AI 客户端调用的功能。它们允许语言模型执行操作、运行代码或与外部系统交互：

```php
<?php

namespace App\Mcp\Tools;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Tool;

#[Description('Fetches the current weather forecast for a specified location.')]
class CurrentWeatherTool extends Tool
{
    /**
     * Handle the tool request.
     */
    public function handle(Request $request): Response
    {
        $location = $request->get('location');

        // Get weather...

        return Response::text('The weather is...');
    }

    /**
     * Get the tool's input schema.
     *
     * @return array<string, \Illuminate\JsonSchema\Types\Type>
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'location' => $schema->string()
                ->description('The location to get the weather for.')
                ->required(),
        ];
    }
}
```

<a id="creating-tools" name="creating-tools"></a>
### 创建工具

要创建工具，请运行 `make:mcp-tool` Artisan 命令：

```shell
php artisan make:mcp-tool CurrentWeatherTool
```

创建工具后，在服务器的 `$tools` 属性中注册它：

```php
<?php

namespace App\Mcp\Servers;

use App\Mcp\Tools\CurrentWeatherTool;
use Laravel\Mcp\Server;

class WeatherServer extends Server
{
    /**
     * The tools registered with this MCP server.
     *
     * @var array<int, class-string<\Laravel\Mcp\Server\Tool>>
     */
    protected array $tools = [
        CurrentWeatherTool::class,
    ];
}
```

<a id="searchable-tool-catalogs" name="searchable-tool-catalogs"></a>
### 可搜索的工具目录

拥有大量工具的服务器可以将部分工具放入可搜索的目录中，而不是向 AI 客户端公布每一个工具。可搜索目录会暴露两个工具：`search_tools`（按工具名称、描述和输入 Schema 搜索目录）和 `execute_tools`（调用搜索返回的一个或多个工具）。

要创建可搜索的目录，请在服务器的 `$tools` 属性中使用 `ToolSearch` 类作为数组键：

```php
<?php

namespace App\Mcp\Servers;

use App\Mcp\Tools\CurrentWeatherTool;
use App\Mcp\Tools\HistoricalWeatherTool;
use App\Mcp\Tools\WeatherAlertsTool;
use Laravel\Mcp\Server;
use Laravel\Mcp\Server\Tools\ToolSearch;

class WeatherServer extends Server
{
    /**
     * The tools registered with this MCP server.
     *
     * @var array<int|string, \Laravel\Mcp\Server\Tool|class-string<\Laravel\Mcp\Server\Tool>|array<int, \Laravel\Mcp\Server\Tool|class-string<\Laravel\Mcp\Server\Tool>>>
     */
    protected array $tools = [
        CurrentWeatherTool::class,

        ToolSearch::class => [
            HistoricalWeatherTool::class,
            WeatherAlertsTool::class,
        ],
    ];
}
```

在此示例中，`CurrentWeatherTool` 会被直接公布，而历史天气和天气预警工具则通过可搜索目录提供。在搜索或执行目录工具时，条件注册工具依然会生效。

单次 `execute_tools` 调用中可执行的最大工具数量以及最大响应大小由 `mcp.tool_search.max_tool_calls` 和 `mcp.tool_search.max_output_bytes` 配置值控制。

<a id="tool-name-title-description" name="tool-name-title-description"></a>
#### 工具名称、标题和描述

默认情况下，工具的名称和标题派生自类名。例如，`CurrentWeatherTool` 的名称将为 `current-weather`，标题将为 `Current Weather Tool`。你可以使用 `Name` 和 `Title` 注解属性自定义这些值：

```php
use Laravel\Mcp\Server\Attributes\Name;
use Laravel\Mcp\Server\Attributes\Title;

#[Name('get-optimistic-weather')]
#[Title('Get Optimistic Weather Forecast')]
class CurrentWeatherTool extends Tool
{
    // ...
}
```

工具描述不会自动生成。你应该始终使用 `Description` 注解属性提供有意义的描述：

```php
use Laravel\Mcp\Server\Attributes\Description;

#[Description('Fetches the current weather forecast for a specified location.')]
class CurrentWeatherTool extends Tool
{
    //
}
```

> [!NOTE]
> 描述是工具元数据中至关重要的一部分，因为它能帮助 AI 模型理解何时以及如何有效地使用该工具。

<a id="tool-input-schemas" name="tool-input-schemas"></a>
### 工具输入 Schema

工具可以定义输入 Schema，以指定它们接受来自 AI 客户端的哪些参数。使用 Laravel 的 `Illuminate\Contracts\JsonSchema\JsonSchema` 构造器定义工具的输入要求：

```php
<?php

namespace App\Mcp\Tools;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Server\Tool;

class CurrentWeatherTool extends Tool
{
    /**
     * Get the tool's input schema.
     *
     * @return array<string, \Illuminate\JsonSchema\Types\Type>
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'location' => $schema->string()
                ->description('The location to get the weather for.')
                ->required(),

            'units' => $schema->string()
                ->enum(['celsius', 'fahrenheit'])
                ->description('The temperature units to use.')
                ->default('celsius'),
        ];
    }
}
```

<a id="tool-output-schemas" name="tool-output-schemas"></a>
### 工具输出 Schema

工具可以定义[输出 Schema](https://modelcontextprotocol.io/specification/2026-07-28/server/tools#output-schema) 来指定其响应的结构。这能为需要可解析工具结果的 AI 客户端提供更好的集成体验。使用 `outputSchema` 方法定义工具的输出结构：

```php
<?php

namespace App\Mcp\Tools;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Server\Tool;

class CurrentWeatherTool extends Tool
{
    /**
     * Get the tool's output schema.
     *
     * @return array<string, \Illuminate\JsonSchema\Types\Type>
     */
    public function outputSchema(JsonSchema $schema): array
    {
        return [
            'temperature' => $schema->number()
                ->description('Temperature in Celsius')
                ->required(),

            'conditions' => $schema->string()
                ->description('Weather conditions')
                ->required(),

            'humidity' => $schema->integer()
                ->description('Humidity percentage')
                ->required(),
        ];
    }
}
```

<a id="validating-tool-arguments" name="validating-tool-arguments"></a>
### 验证工具参数

JSON Schema 定义为工具参数提供了基本结构，但你可能还需要强制执行更复杂的验证规则。

Laravel MCP 与 Laravel 的[验证功能](/php/docs/13.x/validation)无缝集成。你可以在工具的 `handle` 方法中验证传入的工具参数：

```php
<?php

namespace App\Mcp\Tools;

use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Tool;

class CurrentWeatherTool extends Tool
{
    /**
     * Handle the tool request.
     */
    public function handle(Request $request): Response
    {
        $validated = $request->validate([
            'location' => 'required|string|max:100',
            'units' => 'in:celsius,fahrenheit',
        ]);

        // Fetch weather data using the validated arguments...
    }
}
```

验证失败时，AI 客户端将根据你提供的错误消息采取行动。因此，提供清晰且可操作的错误消息至关重要：

```php
$validated = $request->validate([
    'location' => ['required','string','max:100'],
    'units' => 'in:celsius,fahrenheit',
],[
    'location.required' => 'You must specify a location to get the weather for. For example, "New York City" or "Tokyo".',
    'units.in' => 'You must specify either "celsius" or "fahrenheit" for the units.',
]);
```

<a id="tool-dependency-injection" name="tool-dependency-injection"></a>
#### 工具依赖注入

Laravel [服务容器](/php/docs/13.x/container)用于解析所有工具。因此，你可以在工具的构造函数中为所需的任何依赖项添加类型提示。声明的依赖项将自动被解析并注入到工具实例中：

```php
<?php

namespace App\Mcp\Tools;

use App\Repositories\WeatherRepository;
use Laravel\Mcp\Server\Tool;

class CurrentWeatherTool extends Tool
{
    /**
     * Create a new tool instance.
     */
    public function __construct(
        protected WeatherRepository $weather,
    ) {}

    // ...
}
```

除了构造函数注入之外，你还可以直接在工具的 `handle()` 方法中为依赖项添加类型提示。当调用该方法时，服务容器将自动解析并注入这些依赖项：

```php
<?php

namespace App\Mcp\Tools;

use App\Repositories\WeatherRepository;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Tool;

class CurrentWeatherTool extends Tool
{
    /**
     * Handle the tool request.
     */
    public function handle(Request $request, WeatherRepository $weather): Response
    {
        $location = $request->get('location');

        $forecast = $weather->getForecastFor($location);

        // ...
    }
}
```

<a id="tool-annotations" name="tool-annotations"></a>
### 工具注解

你可以使用[注解](https://modelcontextprotocol.io/specification/2026-07-28/schema#toolannotations)增强工具，向 AI 客户端提供额外的元数据。这些注解有助于 AI 模型理解工具的行为和能力。注解通过 PHP 注解属性添加到工具中：

```php
<?php

namespace App\Mcp\Tools;

use Laravel\Mcp\Server\Tools\Annotations\IsIdempotent;
use Laravel\Mcp\Server\Tools\Annotations\IsReadOnly;
use Laravel\Mcp\Server\Tool;

#[IsIdempotent]
#[IsReadOnly]
class CurrentWeatherTool extends Tool
{
    //
}
```

可用的注解包括：

<div class="overflow-auto">

| 注解               | 类型    | 描述                                                                         |
| ------------------ | ------- | ---------------------------------------------------------------------------- |
| `#[IsReadOnly]`    | boolean | 表示该工具不会修改其所在环境。                                               |
| `#[IsDestructive]` | boolean | 表示该工具可能会执行破坏性更新（仅在非只读时有意义）。                       |
| `#[IsIdempotent]`  | boolean | 表示使用相同参数重复调用不会产生额外影响（在非只读时）。                     |
| `#[IsOpenWorld]`   | boolean | 表示该工具可能会与外部实体进行交互。                                         |

</div>

可以使用布尔参数显式设置注解值：

```php
use Laravel\Mcp\Server\Tools\Annotations\IsReadOnly;
use Laravel\Mcp\Server\Tools\Annotations\IsDestructive;
use Laravel\Mcp\Server\Tools\Annotations\IsOpenWorld;
use Laravel\Mcp\Server\Tools\Annotations\IsIdempotent;
use Laravel\Mcp\Server\Tool;

#[IsReadOnly(true)]
#[IsDestructive(false)]
#[IsOpenWorld(false)]
#[IsIdempotent(true)]
class CurrentWeatherTool extends Tool
{
    //
}
```

<a id="conditional-tool-registration" name="conditional-tool-registration"></a>
### 条件注册工具

你可以通过在工具类中实现 `shouldRegister` 方法，在运行时按条件注册工具。此方法允许你根据应用状态、配置或请求参数来确定某个工具是否应该可用：

```php
<?php

namespace App\Mcp\Tools;

use Laravel\Mcp\Request;
use Laravel\Mcp\Server\Tool;

class CurrentWeatherTool extends Tool
{
    /**
     * Determine if the tool should be registered.
     */
    public function shouldRegister(Request $request): bool
    {
        return $request?->user()?->subscribed() ?? false;
    }
}
```

当工具的 `shouldRegister` 方法返回 `false` 时，它不会出现在可用工具列表中，也无法被 AI 客户端调用。

<a id="tool-responses" name="tool-responses"></a>
### 工具响应

工具必须返回 `Laravel\Mcp\Response` 的实例。Response 类提供了多个便捷方法，用于创建不同类型的响应：

对于简单的文本响应，请使用 `text` 方法：

```php
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;

/**
 * Handle the tool request.
 */
public function handle(Request $request): Response
{
    // ...

    return Response::text('Weather Summary: Sunny, 72°F');
}
```

要指示在工具执行期间发生了错误，请使用 `error` 方法：

```php
return Response::error('Unable to fetch weather data. Please try again.');
```

要返回图片或音频内容，请使用 `image` 和 `audio` 方法：

```php
return Response::image(file_get_contents(storage_path('weather/radar.png')), 'image/png');

return Response::audio(file_get_contents(storage_path('weather/alert.mp3')), 'audio/mp3');
```

你也可以使用 `fromStorage` 方法直接从 Laravel 文件系统磁盘加载图片和音频内容。系统将自动从文件中检测 MIME 类型：

```php
return Response::fromStorage('weather/radar.png');
```

如果需要，你可以指定特定磁盘或覆盖 MIME 类型：

```php
return Response::fromStorage('weather/radar.png', disk: 's3');

return Response::fromStorage('weather/radar.png', mimeType: 'image/webp');
```

<a id="multiple-content-responses" name="multiple-content-responses"></a>
#### 多内容响应

工具可以通过返回 `Response` 实例的数组来返回多段内容：

```php
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;

/**
 * Handle the tool request.
 *
 * @return array<int, \Laravel\Mcp\Response>
 */
public function handle(Request $request): array
{
    // ...

    return [
        Response::text('Weather Summary: Sunny, 72°F'),
        Response::text("**Detailed Forecast**\n- Morning: 65°F\n- Afternoon: 78°F\n- Evening: 70°F")
    ];
}
```

<a id="structured-responses" name="structured-responses"></a>
#### 结构化响应

工具可以使用 `structured` 方法返回[结构化内容](https://modelcontextprotocol.io/specification/2026-07-28/server/tools#structured-content)。这既能为 AI 客户端提供可解析的数据，又能向后兼容 JSON 编码的文本表示：

```php
return Response::structured([
    'temperature' => 22.5,
    'conditions' => 'Partly cloudy',
    'humidity' => 65,
]);
```

如果你需要在结构化内容之外提供自定义文本，请在响应工厂上使用 `withStructuredContent` 方法：

```php
return Response::make(
    Response::text('Weather is 22.5°C and sunny')
)->withStructuredContent([
    'temperature' => 22.5,
    'conditions' => 'Sunny',
]);
```

<a id="streaming-responses" name="streaming-responses"></a>
#### 流式响应

对于长时间运行的操作或实时数据流，工具可以从其 `handle` 方法返回一个[生成器（Generator）](https://www.php.net/manual/en/language.generators.overview.php)。这使得在返回最终响应之前，可以向客户端发送中间更新：

```php
<?php

namespace App\Mcp\Tools;

use Generator;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Tool;

class CurrentWeatherTool extends Tool
{
    /**
     * Handle the tool request.
     *
     * @return \Generator<int, \Laravel\Mcp\Response>
     */
    public function handle(Request $request): Generator
    {
        $locations = $request->array('locations');

        foreach ($locations as $index => $location) {
            yield Response::notification('processing/progress', [
                'current' => $index + 1,
                'total' => count($locations),
                'location' => $location,
            ]);

            yield Response::text($this->forecastFor($location));
        }
    }
}
```

使用基于 Web 的服务器时，流式响应会自动打开一个 SSE（Server-Sent Events）流，将每个 yield 出的消息作为事件发送给客户端。

要发出标准的 MCP 进度通知（`notifications/progress`），请在生成器中 yield `Response::progress`。你可以提供当前进度值以及可选的 `total` 和 `message` 参数：

```php
<?php

namespace App\Mcp\Tools;

use Generator;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Tool;

class ImportFilesTool extends Tool
{
    /**
     * Handle the tool request.
     *
     * @return \Generator<int, \Laravel\Mcp\Response>
     */
    public function handle(Request $request): Generator
    {
        $files = $request->array('files');

        foreach ($files as $index => $file) {
            yield Response::progress(
                $index + 1,
                total: count($files),
                message: "Importing {$file}...",
            );

            $this->import($file);
        }

        yield Response::text('All files imported.');
    }
}
```

服务器会自动将请求的 `_meta.progressToken` 附加到每个进度通知中。如果客户端在请求中未包含 `progressToken`，则会省略进度通知。

<a id="prompts" name="prompts"></a>
## Prompts

[Prompts](https://modelcontextprotocol.io/specification/2026-07-28/server/prompts) 使你的服务器能够共享可复用的 Prompt 模板，AI 客户端可以使用这些模板与语言模型进行交互。它们为构造常见查询和交互提供了一种标准化的方式。

<a id="creating-prompts" name="creating-prompts"></a>
### 创建 Prompts

要创建 Prompt，请运行 `make:mcp-prompt` Artisan 命令：

```shell
php artisan make:mcp-prompt DescribeWeatherPrompt
```

创建 Prompt 后，在服务器的 `$prompts` 属性中注册它：

```php
<?php

namespace App\Mcp\Servers;

use App\Mcp\Prompts\DescribeWeatherPrompt;
use Laravel\Mcp\Server;

class WeatherServer extends Server
{
    /**
     * The prompts registered with this MCP server.
     *
     * @var array<int, class-string<\Laravel\Mcp\Server\Prompt>>
     */
    protected array $prompts = [
        DescribeWeatherPrompt::class,
    ];
}
```
<a id="prompt-name-title-and-description" name="prompt-name-title-and-description"></a>
#### Prompt 名称、标题和描述

默认情况下，Prompt 的名称和标题由类名派生。例如，`DescribeWeatherPrompt` 的名称将为 `describe-weather`，标题将为 `Describe Weather Prompt`。你可以使用 `Name` 和 `Title` 特性自定义这些值：

```php
use Laravel\Mcp\Server\Attributes\Name;
use Laravel\Mcp\Server\Attributes\Title;

#[Name('weather-assistant')]
#[Title('Weather Assistant Prompt')]
class DescribeWeatherPrompt extends Prompt
{
    // ...
}
```

Prompt 描述不会自动生成。你应该始终使用 `Description` 特性提供有意义的描述：

```php
use Laravel\Mcp\Server\Attributes\Description;

#[Description('Generates a natural-language explanation of the weather for a given location.')]
class DescribeWeatherPrompt extends Prompt
{
    //
}
```

> [!NOTE]
> 描述是 Prompt 元数据中至关重要的一部分，因为它能帮助 AI 模型理解何时以及如何最佳地使用该 Prompt。

<a id="prompt-arguments" name="prompt-arguments"></a>
### Prompt 参数

Prompt 可以定义参数，允许 AI 客户端使用特定值来自定义 Prompt 模板。使用 `arguments` 方法来定义你的 Prompt 接受哪些参数：

```php
<?php

namespace App\Mcp\Prompts;

use Laravel\Mcp\Server\Prompt;
use Laravel\Mcp\Server\Prompts\Argument;

class DescribeWeatherPrompt extends Prompt
{
    /**
     * Get the prompt's arguments.
     *
     * @return array<int, \Laravel\Mcp\Server\Prompts\Argument>
     */
    public function arguments(): array
    {
        return [
            new Argument(
                name: 'tone',
                description: 'The tone to use in the weather description (e.g., formal, casual, humorous).',
                required: true,
            ),
        ];
    }
}
```

<a id="validating-prompt-arguments" name="validating-prompt-arguments"></a>
### 验证 Prompt 参数

Prompt 参数会根据其定义自动进行验证，但你可能也希望强制执行更复杂的验证规则。

Laravel MCP 与 Laravel 的[验证功能](/php/docs/13.x/validation)无缝集成。你可以在 Prompt 的 `handle` 方法中验证传入的 Prompt 参数：

```php
<?php

namespace App\Mcp\Prompts;

use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Prompt;

class DescribeWeatherPrompt extends Prompt
{
    /**
     * Handle the prompt request.
     */
    public function handle(Request $request): Response
    {
        $validated = $request->validate([
            'tone' => 'required|string|max:50',
        ]);

        $tone = $validated['tone'];

        // Generate the prompt response using the given tone...
    }
}
```

验证失败时，AI 客户端会根据你提供的错误消息采取相应操作。因此，提供清晰且可操作的错误消息至关重要：

```php
$validated = $request->validate([
    'tone' => ['required','string','max:50'],
],[
    'tone.*' => 'You must specify a tone for the weather description. Examples include "formal", "casual", or "humorous".',
]);
```

<a id="prompt-dependency-injection" name="prompt-dependency-injection"></a>
### Prompt 依赖注入

Laravel [服务容器](/php/docs/13.x/container)用于解析所有 Prompt。因此，你可以在 Prompt 的构造函数中对所需的任何依赖进行类型提示。声明的依赖将被自动解析并注入到 Prompt 实例中：

```php
<?php

namespace App\Mcp\Prompts;

use App\Repositories\WeatherRepository;
use Laravel\Mcp\Server\Prompt;

class DescribeWeatherPrompt extends Prompt
{
    /**
     * Create a new prompt instance.
     */
    public function __construct(
        protected WeatherRepository $weather,
    ) {}

    //
}
```

除了构造函数注入之外，你还可以在 Prompt 的 `handle` 方法中对依赖进行类型提示。当调用该方法时，服务容器将自动解析并注入这些依赖：

```php
<?php

namespace App\Mcp\Prompts;

use App\Repositories\WeatherRepository;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Prompt;

class DescribeWeatherPrompt extends Prompt
{
    /**
     * Handle the prompt request.
     */
    public function handle(Request $request, WeatherRepository $weather): Response
    {
        $isAvailable = $weather->isServiceAvailable();

        // ...
    }
}
```

<a id="conditional-prompt-registration" name="conditional-prompt-registration"></a>
### 条件注册 Prompt

你可以通过在 Prompt 类中实现 `shouldRegister` 方法，在运行时有条件地注册 Prompt。此方法允许你根据应用状态、配置或请求参数来决定某个 Prompt 是否可用：

```php
<?php

namespace App\Mcp\Prompts;

use Laravel\Mcp\Request;
use Laravel\Mcp\Server\Prompt;

class CurrentWeatherPrompt extends Prompt
{
    /**
     * Determine if the prompt should be registered.
     */
    public function shouldRegister(Request $request): bool
    {
        return $request?->user()?->subscribed() ?? false;
    }
}
```

当某个 Prompt 的 `shouldRegister` 方法返回 `false` 时，它将不会出现在可用 Prompt 列表中，也不能被 AI 客户端调用。

<a id="prompt-responses" name="prompt-responses"></a>
### Prompt 响应

Prompt 可以返回单个 `Laravel\Mcp\Response` 或一个可迭代的 `Laravel\Mcp\Response` 实例集合。这些响应封装了将发送给 AI 客户端的内容：

```php
<?php

namespace App\Mcp\Prompts;

use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Prompt;

class DescribeWeatherPrompt extends Prompt
{
    /**
     * Handle the prompt request.
     *
     * @return array<int, \Laravel\Mcp\Response>
     */
    public function handle(Request $request): array
    {
        $tone = $request->string('tone');

        $systemMessage = "You are a helpful weather assistant. Please provide a weather description in a {$tone} tone.";

        $userMessage = "What is the current weather like in New York City?";

        return [
            Response::text($systemMessage)->asAssistant(),
            Response::text($userMessage),
        ];
    }
}
```

你可以使用 `asAssistant()` 方法指明某条响应消息应被视为来自 AI 助手，而常规消息则被视为用户输入。

<a id="resources" name="resources"></a>
## 资源

[资源（Resources）](https://modelcontextprotocol.io/specification/2026-07-28/server/resources)使你的服务器能够公开数据和内容，供 AI 客户端在与语言模型交互时读取并用作上下文（Context）。它们提供了一种共享静态或动态信息的方式，例如文档、配置或任何有助于辅助 AI 响应的数据。

<a id="creating-resources" name="creating-resources"></a>
## 创建资源

要创建资源，请运行 `make:mcp-resource` Artisan 命令：

```shell
php artisan make:mcp-resource WeatherGuidelinesResource
```

创建资源后，请在服务器的 `$resources` 属性中注册它：

```php
<?php

namespace App\Mcp\Servers;

use App\Mcp\Resources\WeatherGuidelinesResource;
use Laravel\Mcp\Server;

class WeatherServer extends Server
{
    /**
     * The resources registered with this MCP server.
     *
     * @var array<int, class-string<\Laravel\Mcp\Server\Resource>>
     */
    protected array $resources = [
        WeatherGuidelinesResource::class,
    ];
}
```

<a id="resource-name-title-and-description" name="resource-name-title-and-description"></a>
#### 资源名称、标题和描述

默认情况下，资源的名称和标题由类名派生。例如，`WeatherGuidelinesResource` 的名称将为 `weather-guidelines`，标题将为 `Weather Guidelines Resource`。你可以使用 `Name` 和 `Title` 特性自定义这些值：

```php
use Laravel\Mcp\Server\Attributes\Name;
use Laravel\Mcp\Server\Attributes\Title;

#[Name('weather-api-docs')]
#[Title('Weather API Documentation')]
class WeatherGuidelinesResource extends Resource
{
    // ...
}
```

资源描述不会自动生成。你应该始终使用 `Description` 特性提供有意义的描述：

```php
use Laravel\Mcp\Server\Attributes\Description;

#[Description('Comprehensive guidelines for using the Weather API.')]
class WeatherGuidelinesResource extends Resource
{
    //
}
```

> [!NOTE]
> 描述是资源元数据中至关重要的一部分，因为它能帮助 AI 模型理解何时以及如何有效地使用该资源。

<a id="resource-templates" name="resource-templates"></a>
### 资源模板

[资源模板（Resource templates）](https://modelcontextprotocol.io/specification/2026-07-28/server/resources#resource-templates)使你的服务器能够公开匹配带有变量的 URI 模式的动态资源。你无需为每个资源定义静态 URI，而是可以创建一个基于模板模式处理多个 URI 的单一资源。

<a id="creating-resource-templates" name="creating-resource-templates"></a>
#### 创建资源模板

要创建资源模板，请在你的资源类上实现 `HasUriTemplate` 接口，并定义一个返回 `UriTemplate` 实例的 `uriTemplate` 方法：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Attributes\MimeType;
use Laravel\Mcp\Server\Contracts\HasUriTemplate;
use Laravel\Mcp\Server\Resource;
use Laravel\Mcp\Support\UriTemplate;

#[Description('Access user files by ID')]
#[MimeType('text/plain')]
class UserFileResource extends Resource implements HasUriTemplate
{
    /**
     * Get the URI template for this resource.
     */
    public function uriTemplate(): UriTemplate
    {
        return new UriTemplate('file://users/{userId}/files/{fileId}');
    }

    /**
     * Handle the resource request.
     */
    public function handle(Request $request): Response
    {
        $userId = $request->get('userId');
        $fileId = $request->get('fileId');

        // Fetch and return the file content...

        return Response::text($content);
    }
}
```

当资源实现 `HasUriTemplate` 接口时，它将被注册为资源模板，而不是静态资源。随后，AI 客户端可以使用匹配该模板模式的 URI 来请求资源，URI 中的变量将被自动提取并在资源的 `handle` 方法中提供使用。

<a id="uri-template-syntax" name="uri-template-syntax"></a>
#### URI 模板语法

URI 模板使用花括号括起来的占位符来定义 URI 中的可变片段：

```php
new UriTemplate('file://users/{userId}');
new UriTemplate('file://users/{userId}/files/{fileId}');
new UriTemplate('https://api.example.com/{version}/{resource}/{id}');
```

<a id="accessing-template-variables" name="accessing-template-variables"></a>
#### 访问模板变量

当 URI 与你的资源模板匹配时，提取的变量会自动合并到请求中，并可以使用 `get` 方法访问：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Contracts\HasUriTemplate;
use Laravel\Mcp\Server\Resource;
use Laravel\Mcp\Support\UriTemplate;

class UserProfileResource extends Resource implements HasUriTemplate
{
    public function uriTemplate(): UriTemplate
    {
        return new UriTemplate('file://users/{userId}/profile');
    }

    public function handle(Request $request): Response
    {
        // Access the extracted variable
        $userId = $request->get('userId');

        // Access the full URI if needed
        $uri = $request->uri();

        // Fetch user profile...

        return Response::text("Profile for user {$userId}");
    }
}
```

`Request` 对象既提供提取出的变量，也提供所请求的原始 URI，为你处理资源请求提供完整的上下文（Context）。

<a id="resource-uri-and-mime-type" name="resource-uri-and-mime-type"></a>
### 资源 URI 和 MIME 类型

每个资源都由一个唯一的 URI 标识，并具有一个关联的 MIME 类型，以帮助 AI 客户端理解资源的格式。

默认情况下，资源的 URI 是根据资源名称生成的，因此 `WeatherGuidelinesResource` 的 URI 将为 `weather://resources/weather-guidelines`。默认的 MIME 类型为 `text/plain`。

你可以使用 `Uri` 和 `MimeType` 特性自定义这些值：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Server\Attributes\MimeType;
use Laravel\Mcp\Server\Attributes\Uri;
use Laravel\Mcp\Server\Resource;

#[Uri('weather://resources/guidelines')]
#[MimeType('application/pdf')]
class WeatherGuidelinesResource extends Resource
{
}
```

URI 和 MIME 类型有助于 AI 客户端确定如何恰当地处理和解释资源内容。

<a id="resource-request" name="resource-request"></a>
### 资源请求

与工具和 Prompt 不同，资源不能定义输入模式或参数。不过，你仍然可以在资源的 `handle` 方法中与请求对象进行交互：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Resource;

class WeatherGuidelinesResource extends Resource
{
    /**
     * Handle the resource request.
     */
    public function handle(Request $request): Response
    {
        // ...
    }
}
```

<a id="resource-dependency-injection" name="resource-dependency-injection"></a>
### 资源依赖注入

Laravel [服务容器](/php/docs/13.x/container)用于解析所有资源。因此，你可以在资源的构造函数中对所需的任何依赖进行类型提示。声明的依赖将被自动解析并注入到资源实例中：

```php
<?php

namespace App\Mcp\Resources;

use App\Repositories\WeatherRepository;
use Laravel\Mcp\Server\Resource;

class WeatherGuidelinesResource extends Resource
{
    /**
     * Create a new resource instance.
     */
    public function __construct(
        protected WeatherRepository $weather,
    ) {}

    // ...
}
```

除了构造函数注入之外，你还可以在资源的 `handle` 方法中对依赖进行类型提示。当调用该方法时，服务容器将自动解析并注入这些依赖：

```php
<?php

namespace App\Mcp\Resources;

use App\Repositories\WeatherRepository;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Resource;

class WeatherGuidelinesResource extends Resource
{
    /**
     * Handle the resource request.
     */
    public function handle(WeatherRepository $weather): Response
    {
        $guidelines = $weather->guidelines();

        return Response::text($guidelines);
    }
}
```

<a id="resource-annotations" name="resource-annotations"></a>
### 资源注解

你可以使用[注解](https://modelcontextprotocol.io/specification/2026-07-28/schema#annotations)增强你的资源，以向 AI 客户端提供额外的元数据。注解通过特性添加到资源上：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Enums\Role;
use Laravel\Mcp\Server\Annotations\Audience;
use Laravel\Mcp\Server\Annotations\LastModified;
use Laravel\Mcp\Server\Annotations\Priority;
use Laravel\Mcp\Server\Resource;

#[Audience(Role::User)]
#[LastModified('2025-01-12T15:00:58Z')]
#[Priority(0.9)]
class UserDashboardResource extends Resource
{
    //
}
```

可用的注解包括：

<div class="overflow-auto">

| 注解 | 类型 | 描述 |
| --- | --- | --- |
| `#[Audience]` | Role 或数组 | 指定目标受众（`Role::User`、`Role::Assistant` 或两者）。 |
| `#[Priority]` | float | 介于 0.0 和 1.0 之间的数值评分，用于指示资源的重要程度。 |
| `#[LastModified]` | string | 显示资源最后更新时间的 ISO 8601 时间戳。 |

</div>

<a id="conditional-resource-registration" name="conditional-resource-registration"></a>
### 条件注册资源

你可以通过在资源类中实现 `shouldRegister` 方法，在运行时有条件地注册资源。此方法允许你根据应用状态、配置或请求参数来决定某个资源是否可用：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Request;
use Laravel\Mcp\Server\Resource;

class WeatherGuidelinesResource extends Resource
{
    /**
     * Determine if the resource should be registered.
     */
    public function shouldRegister(Request $request): bool
    {
        return $request?->user()?->subscribed() ?? false;
    }
}
```

当某个资源的 `shouldRegister` 方法返回 `false` 时，它将不会出现在可用资源列表中，也不能被 AI 客户端访问。

<a id="resource-responses" name="resource-responses"></a>
### 资源响应

资源必须返回一个 `Laravel\Mcp\Response` 实例。`Response` 类提供了几种便捷的方法来创建不同类型的响应：

对于简单的文本内容，请使用 `text` 方法：

```php
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;

/**
 * Handle the resource request.
 */
public function handle(Request $request): Response
{
    // ...

    return Response::text($weatherData);
}
```

<a id="resource-link-responses" name="resource-link-responses"></a>
#### 资源链接响应

要返回资源链接，请使用 `resourceLink` 方法，并提供 URI 和名称。与嵌入式资源不同，资源链接返回一个 URI 指针，由 AI 客户端自行独立获取：

```php
return Response::resourceLink(
    uri: 'file:///data/report.json',
    name: 'monthly-report',
    mimeType: 'application/json',
);
```

你也可以传入已注册的资源类或实例，它会自动继承该资源的 URI、名称、标题、描述和 MIME 类型：

```php
return Response::resourceLink(new WeatherForecastResource);
```

<a id="resource-blob-responses" name="resource-blob-responses"></a>
#### Blob 响应

要返回 Blob 内容，请使用 `blob` 方法并提供 Blob 内容：

```php
return Response::blob(file_get_contents(storage_path('weather/radar.png')));
```

返回 Blob 内容时，MIME 类型将由你为资源配置的 MIME 类型决定：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Server\Attributes\MimeType;
use Laravel\Mcp\Server\Resource;

#[MimeType('image/png')]
class WeatherGuidelinesResource extends Resource
{
    //
}
```

<a id="resource-error-responses" name="resource-error-responses"></a>
#### 错误响应

要指示在获取资源期间发生了错误，请使用 `error()` 方法：

```php
return Response::error('Unable to fetch weather data for the specified location.');
```

<a id="apps" name="apps"></a>
## 应用（Apps）

Laravel MCP 支持 [MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview)，这是 Model Context Protocol 的一项扩展，允许工具在受支持宿主的沙箱 iframe 中渲染交互式 HTML 应用。这使你能够构建仪表板、表单、可视化图表以及其他超越纯文本响应的丰富体验。

一个 MCP 应用由两个协同工作的部分组成：

- 一个**应用资源**，用于返回应用程序的自包含 HTML。
- 一个**工具**，使用 `#[RendersApp]` 特性链接到该应用资源。当调用该工具时，宿主会获取并渲染所链接的资源。

<a id="creating-app-resources" name="creating-app-resources"></a>
### 创建应用资源

你可以使用 `make:mcp-app-resource` Artisan 命令创建应用资源：

```shell
php artisan make:mcp-app-resource WeatherDashboardApp
```

此命令会创建两个文件：位于 `app/Mcp/Resources` 中的 PHP 类，以及位于 `resources/views/mcp` 中的 Blade 视图。视图名称会根据类名自动推断。例如，`WeatherDashboardApp` 映射到 `mcp.weather-dashboard-app`：

```php
<?php

namespace App\Mcp\Resources;

use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\AppMeta;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\AppResource;

#[Description('An interactive weather dashboard.')]
#[AppMeta]
class WeatherDashboardApp extends AppResource
{
    /**
     * Handle the app resource request.
     */
    public function handle(Request $request): Response
    {
        return Response::view('mcp.weather-dashboard-app', [
            'title' => $this->title(),
        ]);
    }
}
```

`AppResource` 继承了基础 `Resource` 类，并自动配置了 MCP Apps 规范所要求的 `ui://` URI 方案和 `text/html;profile=mcp-app` MIME 类型。与任何其他资源一样，你必须在服务器的 `$resources` 数组中注册它。

生成的 Blade 视图使用了 `<x-mcp::app>` 组件，该组件会渲染一个完整的 HTML 文档，并内置了开箱即用的客户端 MCP SDK：

```blade
<x-mcp::app :title="$title">
    <x-slot:head>
        <script type="module">
        createMcpApp(async (app) => {
            document.getElementById('run-btn').addEventListener('click', async () => {
                const result = await app.callServerTool('get-weather-data', {});
                document.getElementById('output').textContent = result.content[0]?.text ?? '';
            });
        });
        </script>
    </x-slot:head>

    <div id="app">
        <button id="run-btn">Refresh</button>
        <p id="output"></p>
    </div>
</x-mcp::app>
```

全局函数 `createMcpApp` 由内置 SDK 提供，负责将 iframe 连接到服务器、应用宿主主题，并公开诸如 `callServerTool`、`sendMessage`、`openLink` 和事件回调等辅助方法。有关完整的客户端 API，请参阅 [MCP Apps 规范](https://modelcontextprotocol.io/extensions/apps/overview)。

<a id="rendering-apps-from-tools" name="rendering-apps-from-tools"></a>
### 从工具渲染应用

要显示应用资源，请使用 `#[RendersApp]` 特性将工具链接到该资源。当调用该工具时，Laravel MCP 会在工具元数据中包含该资源的 URI，以便宿主可以在沙箱 iframe 中渲染该应用：

```php
<?php

namespace App\Mcp\Tools;

use App\Mcp\Resources\WeatherDashboardApp;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\Server\Attributes\RendersApp;
use Laravel\Mcp\Server\Tool;

#[RendersApp(resource: WeatherDashboardApp::class)]
class ShowWeatherDashboard extends Tool
{
    /**
     * Handle the tool request.
     */
    public function handle(Request $request): Response
    {
        return Response::text('Weather dashboard loaded.');
    }
}
```

每当注册任何 `AppResource` 时，Laravel MCP 都会自动在服务器的 `extensions` 能力中声明 `io.modelcontextprotocol/ui` 扩展，因此无需额外的服务器配置。

<a id="app-tool-visibility" name="app-tool-visibility"></a>
### 应用工具可见性

每个带有 `#[RendersApp]` 的工具都可以通过 `visibility` 参数限制谁可以调用它。这对于公开仅供应用内部调用的私有工具非常有用，UI 可以调用这些工具来加载或刷新数据，而不会将这些工具暴露给模型：

```php
use Laravel\Mcp\Server\Attributes\RendersApp;
use Laravel\Mcp\Server\Ui\Enums\Visibility;

#[RendersApp(resource: WeatherDashboardApp::class, visibility: [Visibility::App])]
class GetWeatherData extends Tool
{
    // ...
}
```

`Visibility` 枚举有两个枚举项，`Model` 和 `App`，默认同时包含两者。使用 `[Visibility::App]` 表示由 UI 直接调用的后端操作，或使用 `[Visibility::Model]` 使工具对 UI 不可用。

<a id="app-configuration" name="app-configuration"></a>
### 应用配置

应用资源上的 `#[AppMeta]` 特性用于配置 iframe 的内容安全策略（Content Security Policy）、浏览器权限以及应包含在视图 `<head>` 中的任何库脚本：

```php
use Laravel\Mcp\Server\Attributes\AppMeta;
use Laravel\Mcp\Server\Ui\Enums\Library;
use Laravel\Mcp\Server\Ui\Enums\Permission;

#[AppMeta(
    connectDomains: ['https://api.weather.com'],
    permissions: [Permission::Geolocation],
    libraries: [Library::Tailwind, Library::Alpine],
)]
class WeatherDashboardApp extends AppResource
{
    // ...
}
```

`Library` 枚举包含了常用前端库（如 `Library::Tailwind` 和 `Library::Alpine`）的预配置 CDN 脚本，它们的 CDN 源会自动合并到 CSP 中。`Permission` 枚举涵盖诸如 `Camera`、`Microphone`、`Geolocation` 和 `ClipboardWrite` 等浏览器权限。

对于需要计算或动态生成的配置，可以使用 `Laravel\Mcp\Server\Ui` 命名空间中的流式构建器 `AppMeta`、`Csp` 和 `Permissions`，在资源上重写 `appMeta` 方法。

<a id="building-apps-with-boost" name="building-apps-with-boost"></a>
### 使用 Boost 构建应用

Laravel MCP 包含一个专用的 [Boost](/php/docs/13.x/boost) 技能参考，用于构建 MCP Apps。如果你安装了 [Laravel Boost](/php/docs/13.x/boost)，你的 AI 编程代理可以调用 `mcp-development` 技能，并让它为你搭建应用资源、Blade 视图以及关联工具的脚手架。

有关完整的协议参考（包括完整的客户端 API 和模式详细信息），请参阅官方 [MCP Apps 文档](https://modelcontextprotocol.io/extensions/apps/overview)。
<a id="skills" name="skills"></a>
## 技能

Laravel MCP 支持通过 [MCP Skills 扩展](https://skills.extensions.modelcontextprotocol.io/specification/beta/skills)（`io.modelcontextprotocol/skills`）提供 [Agent 技能](https://agentskills.io/specification)。客户端通过 `skills/list` 和 `skills/get` 发现技能，并通过 `resources/read` 读取其文件。

每个技能都存放在一个目录中，其中包含一个带有 YAML frontmatter（`name` 与目录名匹配，以及 `description`）的 `SKILL.md` 文件，以及任何配套文件：

```markdown
---
name: release-checklist
description: Prepare a release using the bundled checklist.
---

# Release Checklist

Read [the checklist](references/checklist.md) before preparing a release.
```

你可以使用 `$skills` 属性直接在服务器上注册技能目录。相对路径会从 `resource_path()` 解析，且定义 `$skills` 会自动对外声明 skills 扩展和 `resources` 能力：

```php
use App\Mcp\Skills\ReleaseChecklist;
use Laravel\Mcp\Server;

class ProjectServer extends Server
{
    protected array $skills = [
        'skills/house-style',
        ReleaseChecklist::class,
    ];
}
```

当技能需要条件注册或自定义 URI 时，可以使用 `make:mcp-skill` Artisan 命令生成 `Skill` 类和 `SKILL.md` 文件的脚手架：

```shell
php artisan make:mcp-skill ReleaseChecklist
```

你可以定义一个 `shouldRegister` 方法（通过容器解析），使其在返回 `false` 时从所有技能和资源端点中隐藏该技能，并使用 `#[Uri]` 属性自定义其 URI（默认为 `skill://{name}/SKILL.md`）：

```php
<?php

namespace App\Mcp\Skills;

use Laravel\Mcp\Request;
use Laravel\Mcp\Server\Attributes\Uri;
use Laravel\Mcp\Server\Skill;

#[Uri('skill://engineering/release-checklist/SKILL.md')]
class ReleaseChecklist extends Skill
{
    public function path(): string
    {
        return 'skills/release-checklist';
    }

    public function shouldRegister(Request $request): bool
    {
        return $request->user()?->can('prepare-releases') ?? false;
    }
}
```

只有 `SKILL.md` 会出现在 `resources/list` 中，而目录中的所有配套文件都可以通过 `resources/read` 读取。点文件（dotfile）和符号链接会被跳过，且每个技能限制为最多 512 个文件和 16 MiB。

<a id="metadata" name="metadata"></a>
## 元数据

Laravel MCP 还支持 [MCP 规范](https://modelcontextprotocol.io/specification/2026-07-28/basic#_meta) 中定义的 `_meta` 字段，某些 MCP 客户端或集成需要此字段。元数据可以应用于所有 MCP 原语（包括工具、资源和提示词）及其响应。

你可以使用 `withMeta` 方法将元数据附加到单个响应内容上：

```php
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;

/**
 * Handle the tool request.
 */
public function handle(Request $request): Response
{
    return Response::text('The weather is sunny.')
        ->withMeta(['source' => 'weather-api', 'cached' => true]);
}
```

对于应用于整个响应信封（envelope）的结果级元数据，请使用 `Response::make` 包装你的响应，并在返回的响应工厂实例上调用 `withMeta`：

```php
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\ResponseFactory;

/**
 * Handle the tool request.
 */
public function handle(Request $request): ResponseFactory
{
    return Response::make(
        Response::text('The weather is sunny.')
    )->withMeta(['request_id' => '12345']);
}
```

要将元数据附加到工具、资源或提示词本身，请在类上定义 `$meta` 属性：

```php
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Tool;

#[Description('Fetches the current weather forecast.')]
class CurrentWeatherTool extends Tool
{
    protected ?array $meta = [
        'version' => '2.0',
        'author' => 'Weather Team',
    ];

    // ...
}
```

<a id="icons" name="icons"></a>
## 图标

MCP 客户端可以为你的服务器及其原语显示图标。你可以使用 `Icon` 属性在服务器、工具、资源或提示词上声明图标：

```php
use Laravel\Mcp\Enums\IconTheme;
use Laravel\Mcp\Server\Attributes\Icon;

#[Icon('mcp/server.png', mimeType: 'image/png', sizes: ['48x48'])]
#[Icon('mcp/server-dark.svg', theme: IconTheme::Dark)]
class WeatherServer extends Server
{
    // ...
}
```

`Icon` 属性是可重复使用的，因此你可以声明多个图标，以提供不同尺寸或浅色与深色主题变体。

或者，你也可以通过重写 `icons` 方法以编程方式定义图标，这在图标取决于运行时条件时非常有用：

```php
use Laravel\Mcp\Schema\Icon;

class CurrentWeatherTool extends Tool
{
    /**
     * Get the tool's icons.
     *
     * @return array<int, Icon>
     */
    public function icons(): array
    {
        return [
            Icon::from('mcp/tool.png', mimeType: 'image/png'),
        ];
    }
}
```

通过属性和 `icons` 方法定义的图标会自动合并。图标路径按以下方式解析：

<div class="content-list" markdown="1">

- 带有 URI 方案（如 `https:` 或 `data:`）的路径会按原样使用。
- 相对路径会使用 Laravel 的 `asset` 辅助函数解析为 URL。

</div>

<a id="client-capabilities" name="client-capabilities"></a>
## 客户端能力

MCP 客户端会在初始化期间声明其能力，并在请求中包含这些信息。在任何工具、提示词或资源处理器中，你都可以使用 `Laravel\Mcp\Request` 实例上的 `clientSupports` 方法来检查已连接的客户端是否声明了某项能力，对于嵌套能力可使用「点」表示法：

```php
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;

/**
 * Handle the tool request.
 */
public function handle(Request $request): Response
{
    if ($request->clientSupports('sampling.tools')) {
        // ...
    }

    return Response::text('Done.');
}
```

声明为数组的能力对象（包括诸如 `['sampling' => ['tools' => []]]` 之类的空对象）求值结果为 `true`。布尔类型的能力标志会按声明原样返回，因此 `['roots' => ['listChanged' => true]]` 对 `roots.listChanged` 返回 `true`，而 `['sampling' => ['enabled' => false]]` 对 `sampling.enabled` 返回 `false`。

<a id="authentication" name="authentication"></a>
## 身份验证

就像路由一样，你可以使用中间件对 Web MCP 服务器进行身份验证。为你的 MCP 服务器添加身份验证后，用户必须先通过身份验证，才能使用服务器的任何能力。

本节介绍外部 AI 客户端访问**你应用的 MCP 服务器**。要使用用户凭据将你的应用连接到其他服务的 MCP 服务器，请参阅[客户端身份验证](#client-authentication)。

有两种方式可以对 MCP 服务器的访问进行身份验证：通过 [Laravel Sanctum](/php/docs/13.x/sanctum) 或通过 `Authorization` HTTP 请求头传递的任何令牌进行简单的基于令牌的身份验证；或者，你也可以通过 [Laravel Passport](/php/docs/13.x/passport) 使用 OAuth 进行身份验证。

<a id="oauth" name="oauth"></a>
### OAuth 2.1

保护基于 Web 的 MCP 服务器最可靠的方式是使用 [Laravel Passport](/php/docs/13.x/passport) 提供的 OAuth。

通过 OAuth 对 MCP 服务器进行身份验证时，请在 `routes/ai.php` 文件中调用 `Mcp::oauthRoutes` 方法，以注册所需的 OAuth2 发现和客户端注册路由。然后，在 `routes/ai.php` 文件中将 Passport 的 `auth:api` 中间件应用到你的 `Mcp::web` 路由：

```php
use App\Mcp\Servers\WeatherExample;
use Laravel\Mcp\Facades\Mcp;

Mcp::oauthRoutes();

Mcp::web('/mcp/weather', WeatherExample::class)
    ->middleware('auth:api');
```

<a id="new-passport-installation" name="new-passport-installation"></a>
#### 全新安装 Passport

如果你的应用尚未安装 Laravel Passport，请按照 Passport 的[安装和部署指南](/php/docs/13.x/passport#installation)将 Passport 添加到你的应用中。在继续之前，你应该已经准备好了 `OAuthenticatable` 模型、新的身份验证守卫（guard）以及 Passport 密钥。

接下来，你应该发布 Laravel MCP 提供的 Passport 授权视图：

```shell
php artisan vendor:publish --tag=mcp-views
```

然后，使用 `Passport::authorizationView` 方法指示 Passport 使用此视图。通常，该方法应在应用的 `AppServiceProvider` 的 `boot` 方法中调用：

```php
use Laravel\Passport\Passport;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Passport::authorizationView(function ($parameters) {
        return view('mcp.authorize', $parameters);
    });
}
```

此视图将在身份验证期间向终端用户显示，以便拒绝或批准 AI 代理的身份验证请求。
![授权界面示例](data:image/png;base64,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)
> [!NOTE]
> 在这种场景下，我们只是将 OAuth 用作到底层可认证模型的转换层。我们忽略了 OAuth 的许多方面，例如作用域（scopes）。

#### 使用现有的 Passport 环境

如果你的应用已经在使用 Laravel Passport，Laravel MCP 应该能够与你现有的 Passport 环境无缝配合工作，但由于 OAuth 主要用作到底层可认证模型的转换层，目前尚不支持自定义作用域。

如前所述，Laravel MCP 通过 `Mcp::oauthRoutes` 方法添加、声明并使用单一的 `mcp:use` 作用域。

#### Passport 与 Sanctum 对比

OAuth2.1 是 Model Context Protocol 规范中记录的认证机制，也是 MCP 客户端支持最广泛的机制。因此，我们建议在可能的情况下使用 Passport。

如果你的应用已经在使用 [Sanctum](/php/docs/13.x/sanctum)，再添加 Passport 可能会比较繁琐。在这种情况下，我们建议直接单独使用 Sanctum，直到你有明确且必要的需求需要使用仅支持 OAuth 的 MCP 客户端为止。

<a id="rate-limiting-oauth-routes" name="rate-limiting-oauth-routes"></a>
#### 为 OAuth 路由配置限流

根据 MCP 规范和 RFC 7591 的要求，由 `Mcp::oauthRoutes` 注册的动态客户端注册路由是公开可访问的，允许任何 MCP 客户端在未经认证的情况下自行注册。由于每次注册都会在你的数据库中创建一个新的 OAuth 客户端，你应该使用适合你应用流量的限流策略来保护这些路由。你可以通过在应用了 Laravel `throttle` 中间件的路由组中注册这些路由来实现：

```php
use Illuminate\Support\Facades\Route;
use Laravel\Mcp\Facades\Mcp;

Route::middleware('throttle:10,1')->group(function () {
    Mcp::oauthRoutes();
});
```

如果你的 MCP 客户端不需要动态注册自身，可以通过向 `registration` 参数传递 `false` 来完全禁用客户端注册路由：

```php
Mcp::oauthRoutes(registration: false);
```

<a id="sanctum" name="sanctum"></a>
### Sanctum

如果你想使用 [Sanctum](/php/docs/13.x/sanctum) 保护你的 MCP 服务器，只需在 `routes/ai.php` 文件中为你的服务器添加 Sanctum 的认证中间件即可。然后，确保你的 MCP 客户端提供 `Authorization: Bearer <token>` 请求头，以确保认证成功：

```php
use App\Mcp\Servers\WeatherExample;
use Laravel\Mcp\Facades\Mcp;

Mcp::web('/mcp/demo', WeatherExample::class)
    ->middleware('auth:sanctum');
```

<a id="custom-mcp-authentication" name="custom-mcp-authentication"></a>
#### 自定义 MCP 认证

如果你的应用签发自己的自定义 API 令牌，你可以通过为 `Mcp::web` 路由分配任意所需的中间件来对 MCP 服务器进行认证。你的自定义中间件可以手动检查 `Authorization` 请求头，以对传入的 MCP 请求进行认证。

<a id="authorization" name="authorization"></a>
## 授权

你可以通过 `$request->user()` 方法访问当前已认证的用户，从而在你的 MCP 工具和资源中执行[授权检查](/php/docs/13.x/authorization)：

```php
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;

/**
 * Handle the tool request.
 */
public function handle(Request $request): Response
{
    if (! $request->user()->can('read-weather')) {
        return Response::error('Permission denied.');
    }

    // ...
}
```

有关保护 MCP 客户端和服务器的指南，请参阅 MCP [安全最佳实践](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices)。

<a id="client" name="client"></a>
## MCP 客户端

除了构建服务器之外，Laravel MCP 还包含一个客户端，用于连接其他第一方或第三方 MCP 服务器。该客户端允许你的应用发现并调用 MCP 服务器公开的工具，这对于让你的 [AI 智能体](/php/docs/13.x/ai-sdk#mcp-tools)访问外部 MCP 服务器提供的能力尤其有用。

例如，一个聊天应用可以使用每个用户的 GitHub 令牌连接到 GitHub 的 MCP 服务器，从而允许其智能体回答关于该用户仓库的问题。在这种场景下，你的应用就是 MCP 客户端；你无需创建 MCP 服务器或注册 `Mcp::web` 路由。

<a id="client-connecting" name="client-connecting"></a>
### 连接到服务器

你可以使用 `Client::web` 方法并传入服务器 URL，以连接到可通过 HTTP 访问的 MCP 服务器：

```php
use Laravel\Mcp\Client;

$client = Client::web('https://api.githubcopilot.com/mcp/');
```

要连接到作为命令运行的本地 MCP 服务器，请使用 `Client::local` 方法，并提供启动服务器所需的命令和任意参数：

```php
use Laravel\Mcp\Client;

$client = Client::local('php', ['artisan', 'mcp:start']);
```

客户端采用惰性连接，会在你首次列出或调用工具时自动建立连接。如果你需要手动管理连接，可以使用 `connect`、`connected` 和 `disconnect` 方法：

```php
$client->connect();

if ($client->connected()) {
    $capabilities = $client->capabilities();
    $server = $client->serverInfo();
}

$client->disconnect();
```

你可以使用 `withTimeout` 方法自定义请求超时时间：

```php
$client = Client::web('https://api.githubcopilot.com/mcp/')->withTimeout(30);
```

<a id="named-clients" name="named-clients"></a>
### 命名客户端

你可以选择注册可复用的命名客户端，而不必在每次需要时都重新构造一个客户端。`registerClient` 方法用于命名一个出站连接；它不会公开 MCP 服务器，也不会对用户进行授权。注册通常在服务提供者的 `boot` 方法中使用 `Mcp` 门面完成：

```php
use Laravel\Mcp\Client;
use Laravel\Mcp\Facades\Mcp;

Mcp::registerClient('github', fn () => Client::web('https://api.githubcopilot.com/mcp/'));
```

注册完成后，你可以在应用中的任何位置通过名称解析该客户端：

```php
use Laravel\Mcp\Facades\Mcp;

$client = Mcp::client('github');
```

命名客户端在每个请求中只会解析一次，并在请求生命周期结束时自动断开连接。

<a id="client-authentication" name="client-authentication"></a>
### 客户端认证

<a id="client-bearer-tokens" name="client-bearer-tokens"></a>
#### Bearer 令牌

要连接到受 Bearer 令牌保护的 Web MCP 服务器，请使用 `withToken` 方法。你可以传入一个令牌字符串，或者一个惰性解析令牌的闭包：

```php
use Illuminate\Support\Facades\Auth;
use Laravel\Mcp\Client;

$client = Client::web('https://api.githubcopilot.com/mcp/')->withToken(
    config('services.github_mcp.token'),
);

$client = Client::web('https://api.githubcopilot.com/mcp/')->withToken(
    fn () => Auth::user()->github_mcp_token,
);
```

如果你已经通过 [Socialite](/php/docs/13.x/socialite) 或其他账号关联流程获得了合适的令牌，只需将该令牌传递给 `withToken`；你无需注册 MCP OAuth 路由。

<a id="client-oauth" name="client-oauth"></a>
#### 使用 OAuth 关联用户账号

设想一个聊天应用：用户连接了某个项目管理服务，然后向智能体提问，例如“我的哪些任务已逾期？”。外部项目管理服务公开了一个受 OAuth 保护的 MCP 服务器。你的应用必须将每位用户重定向到该服务的授权同意页面，在用户批准后用授权码换取令牌，并将该令牌存储起来以供后续工具调用使用。

Laravel MCP 使用 `withOAuth` 和 `Mcp::oAuthRoutesFor` 来处理此账号关联流程。首先，在服务提供者中注册一个命名客户端。OAuth 客户端凭据用于向该服务标识你的应用，而 `withToken` 则在调用工具时提供已关联用户保存的访问令牌：

```php
use Illuminate\Support\Facades\Auth;
use Laravel\Mcp\Client;
use Laravel\Mcp\Facades\Mcp;

Mcp::registerClient('projects', fn () => Client::web('https://projects.example.com/mcp')
    ->withOAuth(
        clientId: config('services.projects.client_id'),
        clientSecret: config('services.projects.client_secret'),
    )
    ->withToken(fn () => Auth::user()->projects_token));
```

> [!NOTE]
> 可以省略 `clientId` 和 `clientSecret` 参数。当授权服务器支持时，Laravel 将使用[客户端 ID 元数据文档](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration#client-id-metadata-documents)，对于旧版服务器则回退到[动态客户端注册](https://datatracker.ietf.org/doc/html/rfc7591)。

授权服务器必须在其授权服务器元数据中声明支持 `S256` PKCE 质询码（code challenge）方法。如果未声明支持 PKCE，Laravel 将拒绝该授权请求。

接下来，在 `routes/ai.php` 文件中注册账号关联路由。回调会接收客户端名称和生成的 `TokenSet`，使你可以为已登录用户保存令牌：

```php
use Illuminate\Support\Facades\Auth;
use Laravel\Mcp\Client\OAuth\TokenSet;
use Laravel\Mcp\Facades\Mcp;

Mcp::oAuthRoutesFor('projects', function (string $client, TokenSet $token) {
    Auth::user()->update([
        'projects_token' => $token->accessToken,
    ]);

    return redirect('/chat');
}, middleware: ['web', 'auth']);
```

`oAuthRoutesFor` 方法会注册三个命名路由：一个将用户重定向到授权服务器的连接路由（`mcp.oauth.{client}.connect`）、一个换取授权码并调用你的处理器的回调路由（`mcp.oauth.{client}.callback`），以及一个公开的客户端 ID 元数据文档路由（`mcp.oauth.{client}.client-metadata`）。

连接路由和回调路由默认使用 `web` 中间件组；上面的账号关联示例添加了 `auth` 中间件，以要求用户处于已登录状态。元数据路由不使用此中间件，因为授权服务器必须能够访问它。

你的“连接项目服务”按钮应将用户引导至连接路由：

```php
return redirect()->route('mcp.oauth.projects.connect');
```

Laravel 会将用户重定向到该服务以批准访问权限，在用户返回时换取授权码，并调用你的回调。在后续的聊天请求中，该命名客户端会使用保存的令牌。例如，一个 [AI SDK 智能体](/php/docs/13.x/ai-sdk#mcp-tools)可以公开该服务的工具：

```php
public function tools(): iterable
{
    return [
        ...Mcp::client('projects')->tools(),
    ];
}
```

请使用[加密类型转换](/php/docs/13.x/eloquent-mutators#encrypted-casting)存储令牌，并在模型序列化时将其隐藏。如果该服务签发的是会过期的令牌，还应持久化来自 `TokenSet` 的刷新令牌和过期时间信息，并在发起工具调用前处理令牌续期。对于在队列中运行的智能体，应从显式提供的用户解析凭据，而不是使用 `Auth::user()`。

> [!NOTE]
> `Mcp::oAuthRoutesFor` 用于将你的用户连接到外部服务。相比之下，`Mcp::oauthRoutes` 允许外部 AI 客户端使用 Passport 向你自己的 MCP 服务器进行认证。上述账号关联流程不需要 Passport 或 `Mcp::oauthRoutes`。

<a id="client-metadata" name="client-metadata"></a>
#### 客户端元数据

元数据文档将你的应用描述为一个公开的 OAuth 客户端，并使用应用的 `APP_URL` 来生成客户端 ID 和回调 URL。因此，你应确保在生产环境中正确设置了 `APP_URL` 环境变量。你可以使用 `clientMetadataUri` 和 `clientMetadata` 参数来自定义元数据路由并提供额外的元数据：

```php
use Laravel\Mcp\Client\OAuth\TokenSet;
use Laravel\Mcp\Facades\Mcp;

Mcp::oAuthRoutesFor(
    'projects',
    function (string $client, TokenSet $token) {
        // Store the token...

        return redirect('/dashboard');
    },
    clientMetadataUri: 'oauth/projects/client.json',
    clientMetadata: [
        'client_name' => 'Acme Dashboard',
        'logo_uri' => 'https://acme.com/logo.png',
    ],
);
```

<a id="client-tools" name="client-tools"></a>
### 工具

你可以使用 `tools` 方法获取 MCP 服务器公开的工具，该方法返回一个以名称为键的工具集合：

```php
use Laravel\Mcp\Facades\Mcp;

$tools = Mcp::client('github')->tools();

foreach ($tools as $tool) {
    $tool->name;
    $tool->title;
    $tool->description;
    $tool->inputSchema;
}
```

客户端会自动分页获取所有可用的工具。你可以使用 `limit` 参数限制返回的工具数量：

```php
$tools = Mcp::client('github')->tools(limit: 10);
```

要调用工具，请使用 `callTool` 方法，传入工具名称和参数数组。返回的 `ToolResult` 实例公开了工具响应：

```php
use Laravel\Mcp\Facades\Mcp;

$result = Mcp::client('github')->callTool('list_issues', [
    'owner' => 'laravel',
    'repo' => 'framework',
]);

$result->text(); // The text content of the response...
(string) $result; // Equivalent to calling text()...
$result->isError; // Whether the tool reported an error...
$result->structuredContent;  // Structured content, if any...
```

或者，你也可以直接从列出的工具实例调用工具：

```php
$tools = Mcp::client('github')->tools();

$result = $tools['list_issues']->call([
    'owner' => 'laravel',
    'repo' => 'framework',
]);
```

如果你正在使用 [Laravel AI SDK](/php/docs/13.x/ai-sdk) 构建智能体，也可以直接将来自 MCP 客户端的工具提供给智能体，使模型在响应提示词时能够调用它们。有关更多信息，请参阅 AI SDK 文档的 [MCP 工具](/php/docs/13.x/ai-sdk#mcp-tools)章节。

<a id="client-prompts" name="client-prompts"></a>
### 提示词

你可以使用 `prompts` 方法获取 MCP 服务器公开的提示词，该方法返回一个以名称为键的提示词集合：

```php
use Laravel\Mcp\Facades\Mcp;

$prompts = Mcp::client('github')->prompts();

foreach ($prompts as $prompt) {
    $prompt->name;
    $prompt->title;
    $prompt->description;
    $prompt->arguments;
}
```

客户端会自动分页获取所有可用的提示词。你可以使用 `limit` 参数限制返回的提示词数量：

```php
$prompts = Mcp::client('github')->prompts(limit: 10);
```

要获取提示词，请使用 `getPrompt` 方法，传入提示词名称和参数数组。返回的 `PromptResult` 实例公开了生成的消息：

```php
use Laravel\Mcp\Facades\Mcp;

$result = Mcp::client('github')->getPrompt('issue_to_fix_workflow', [
    'owner' => 'laravel',
    'repo' => 'framework',
    'title' => 'Fix typo in README',
    'description' => 'The installation section has a typo.',
]);

$result->text(); // The text content of the messages...
(string) $result; // Equivalent to calling text()...
$result->messages; // The raw messages returned by the prompt...
$result->description; // The prompt description, if any...
```

<a id="client-resources" name="client-resources"></a>
### 资源

你可以使用 `resources` 方法获取 MCP 服务器公开的资源，该方法返回一个以 URI 为键的资源集合：

```php
use Laravel\Mcp\Facades\Mcp;

$resources = Mcp::client('github')->resources();

foreach ($resources as $resource) {
    $resource->uri;
    $resource->name;
    $resource->title;
    $resource->description;
    $resource->mimeType;
    $resource->size;
}
```

客户端会自动分页获取所有可用的资源。你可以使用 `limit` 参数限制返回的资源数量：

```php
$resources = Mcp::client('github')->resources(limit: 10);
```

要读取资源，请使用 `readResource` 方法并传入资源 URI。返回的 `ResourceReadResult` 实例公开了资源内容：

```php
use Laravel\Mcp\Facades\Mcp;

$result = Mcp::client('github')->readResource('repo://laravel/framework/contents/README.md');

$result->content(); // The content of the resource, decoding base64 blobs as needed...
(string) $result; // Equivalent to calling content()...
$result->mimeType(); // The MIME type of the resource, if any...
$result->contents; // The raw contents returned by the resource...
```

<a id="testing-servers" name="testing-servers"></a>
## 测试服务器

你可以使用内置的 MCP Inspector 或通过编写单元测试来测试你的 MCP 服务器。

<a id="mcp-inspector" name="mcp-inspector"></a>
### MCP Inspector

[MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector) 是一个用于测试和调试 MCP 服务器的交互式工具。你可以用它来连接到服务器、验证认证以及试用工具、资源和提示词。

你可以为任何已注册的服务器运行检查器：

```shell
# Web server...
php artisan mcp:inspector mcp/weather

# Local server named "weather"...
php artisan mcp:inspector weather
```

该命令会启动 MCP Inspector，并提供可复制到你 MCP 客户端中的客户端设置，以确保所有配置都正确无误。如果你的 Web 服务器受到认证中间件的保护，请务必在连接时包含所需的请求头，例如 `Authorization` Bearer 令牌。
<a id="unit-tests" name="unit-tests"></a>
### 单元测试

你可以为你的 MCP 服务器、工具、资源和提示词编写单元测试。

首先，创建一个新的测试用例，并在注册了所需原语的服务器上调用该原语。例如，要测试 `WeatherServer` 上的某个工具：

```php tab=Pest
test('tool', function () {
    $response = WeatherServer::tool(CurrentWeatherTool::class, [
        'location' => 'New York City',
        'units' => 'fahrenheit',
    ]);

    $response
        ->assertOk()
        ->assertSee('The current weather in New York City is 72°F and sunny.');
});
```

```php tab=PHPUnit
/**
 * Test a tool.
 */
public function test_tool(): void
{
    $response = WeatherServer::tool(CurrentWeatherTool::class, [
        'location' => 'New York City',
        'units' => 'fahrenheit',
    ]);

    $response
        ->assertOk()
        ->assertSee('The current weather in New York City is 72°F and sunny.');
}
```

同样地，你也可以测试提示词和资源：

```php
$response = WeatherServer::prompt(...);
$response = WeatherServer::resource(...);
```

你还可以在调用原语之前链式调用 `actingAs` 方法，以已认证用户的身份执行操作：

```php
$response = WeatherServer::actingAs($user)->tool(...);
```

要模拟声明了特定[客户端能力](#client-capabilities)的客户端，可以在调用工具、提示词、资源或自动补全之前链式调用 `withClientCapabilities` 方法。默认情况下，测试客户端不会声明任何能力：

```php
$response = WeatherServer::withClientCapabilities([
    'sampling' => ['tools' => []],
])->tool(CurrentWeatherTool::class);
```

收到响应后，你可以使用各种断言方法来验证响应的内容和状态。

你可以使用 `assertOk` 方法断言响应成功。该方法会检查响应是否不包含任何错误：

```php
$response->assertOk();
```

你可以使用 `assertSee` 方法断言响应包含特定文本：

```php
$response->assertSee('The current weather in New York City is 72°F and sunny.');
```

对于返回[结构化内容](#structured-responses)的工具，你可以对响应的数量、特定路径上的值以及结构进行断言：

```php
$response
    ->assertStructuredContentCount(2, 'data')
    ->assertStructuredContentPath('data.0.location', 'New York City')
    ->assertStructuredContentPaths([
        'data.0.temperature' => 72,
        'data.1.temperature' => 68,
    ])
    ->assertStructuredContentStructure([
        'data' => [
            '*' => ['location', 'temperature'],
        ],
    ]);
```

路径支持“点”表示法。`assertStructuredContentPath` 方法还接受一个闭包，用于判断值是否通过给定的真值测试：

```php
$response->assertStructuredContentPath('data.0.temperature', fn (int $temperature): bool => $temperature > 70);
```

以下是可用的结构化内容断言方法：

| 方法 | 描述 |
| --- | --- |
| `assertExactStructuredContent($data)` | 断言结构化内容与给定数组完全匹配。 |
| `assertSimilarStructuredContent($data)` | 断言结构化内容与给定数组匹配（忽略顺序）。 |
| `assertStructuredContentCount($count, $key = null)` | 断言元素数量，可选指定某个键。 |
| `assertStructuredContentPath($path, $expect)` | 断言给定路径上的值。 |
| `assertStructuredContentPaths($paths)` | 断言多个路径 / 值对。 |
| `assertStructuredContentPathCanonicalizing($path, $expect)` | 断言给定路径上的值（忽略顺序）。 |
| `assertStructuredContentPathsCanonicalizing($paths)` | 断言多个路径 / 值对（忽略顺序）。 |
| `assertStructuredContentFragment($data)` | 断言某个片段出现在结构化内容的任意位置。 |
| `assertStructuredContentFragments($data)` | 断言每个给定的片段都出现在结构化内容中。 |
| `assertStructuredContentMissing($data)` | 断言某个片段未出现在结构化内容中。 |
| `assertStructuredContentMissingExact($data)` | 断言完全匹配的片段未出现在结构化内容中。 |
| `assertStructuredContentMissingPath($path)` | 断言某个路径不存在。 |
| `assertStructuredContentMissingPaths($paths)` | 断言多个路径均不存在。 |
| `assertStructuredContentStructure($structure)` | 断言给定的键存在，允许包含额外键。 |
| `assertExactStructuredContentStructure($structure)` | 断言仅存在给定的键。 |
| `assertStructuredContentIsArray($key = null)` | 断言结构化内容（可选指定某个键）是一个 JSON 数组。 |
| `assertStructuredContentIsObject($key = null)` | 断言结构化内容（可选指定某个键）是一个 JSON 对象。 |

你可以使用 `assertHasErrors` 方法断言响应包含错误：

```php
$response->assertHasErrors();

$response->assertHasErrors([
    'Something went wrong.',
]);
```

你可以使用 `assertHasNoErrors` 方法断言响应不包含错误：

```php
$response->assertHasNoErrors();
```

要断言 JSON-RPC 错误响应包含特定的错误代码以及可选的错误 `data`，请使用 `assertErrorCode` 方法：

```php
$response->assertErrorCode(-32602);

$response->assertErrorCode(-32021, [
    'requiredCapabilities' => ['sampling' => []],
]);
```

你可以使用 `assertName()`、`assertTitle()` 和 `assertDescription()` 方法断言响应包含特定的元数据：

```php
$response->assertName('current-weather');
$response->assertTitle('Current Weather Tool');
$response->assertDescription('Fetches the current weather forecast for a specified location.');
```

你可以使用 `assertSentNotification` 和 `assertNotificationCount` 方法断言已发送通知：

```php
$response->assertSentNotification('processing/progress', [
    'step' => 1,
    'total' => 5,
]);

$response->assertSentNotification('processing/progress', [
    'step' => 2,
    'total' => 5,
]);

$response->assertNotificationCount(5);
```

对于产出 `Response::progress` 的流式工具，你可以使用 `assertSentProgress` 方法断言发出的进度通知：

```php
$response
    ->assertSentProgress(1, total: 2, message: 'Importing report.csv...')
    ->assertSentProgress(2, total: 2);
```

最后，如果你想查看原始响应内容，可以使用 `dd` 或 `dump` 方法输出响应以便调试：

```php
$response->dd();
$response->dump();
```
