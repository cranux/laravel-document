# Agent Kit

- [简介](#introduction)
- [创建应用](#creating-an-application)
    - [配置你的 AI 提供商](#configuring-your-ai-provider)
    - [应用结构](#application-structure)
- [构建你的第一个智能体](#building-your-first-agent)
    - [编写指令](#writing-the-instructions)
    - [为智能体提供工具](#giving-the-agent-a-tool)
    - [注册机器人](#registering-the-bot)
    - [与智能体对话](#chatting-with-the-agent)
    - [评估智能体](#evaluating-the-agent)
    - [部署智能体](#deploying-the-agent)
    - [将智能体连接到 Slack](#connecting-the-agent-to-slack)
- [后续步骤](#next-steps)

<a id="introduction" name="introduction"></a>
## 简介

[Agent Kit](https://github.com/laravel/agent-kit) 是一个 Laravel 入门套件，用于构建在 Slack、Telegram 和 GitHub 中与团队协同工作的 AI 智能体。它整合了用于编写智能体与工具的 [Laravel AI SDK](/php/docs/13.x/ai-sdk)、用于将它们连接到聊天平台的 [Laravel Converse](/php/docs/13.x/converse)，以及用于调用外部 MCP 服务器工具的 [Laravel MCP](/php/docs/13.x/mcp)。对话记忆、Webhook 路由和队列处理均已预先配置好，因此你可以专注于智能体本身的功能逻辑。

Agent Kit 不包含 Web 前端或用户认证功能。如果你希望用户在你应用的自有页面中与智能体对话，请改用 Laravel 的全栈[入门套件](/php/docs/13.x/starter-kits)之一，并遵循 Converse [Web 聊天指南](/php/docs/13.x/converse#web-chat)。

<a id="creating-an-application" name="creating-an-application"></a>
## 创建应用

Agent Kit 需要 PHP 8.4 或更高版本。使用 Composer 的 `create-project` 命令创建一个新应用：

```shell
composer create-project laravel/agent-kit my-agent
```

该命令会安装应用依赖、创建 `.env` 文件和 SQLite 数据库、生成应用密钥，并运行数据库迁移。随后它会运行 [Laravel Boost](/php/docs/13.x/boost) 安装程序，询问你所使用的编程智能体（例如 Claude Code 或 Cursor），并为 AI SDK、Converse 和 Agent Kit 配置开发指南。

<a id="configuring-your-ai-provider" name="configuring-your-ai-provider"></a>
### 配置你的 AI 提供商

新应用默认使用 OpenAI。将你的 OpenAI API 密钥添加到 `.env` 中：

```ini
OPENAI_API_KEY=sk-your-key
```

你可以使用 [AI SDK 支持](/php/docs/13.x/ai-sdk#provider-support)的任何提供商。例如，如果你更倾向于使用 Anthropic，请在 `.env` 中设置 `ANTHROPIC_API_KEY`，并将 `config/ai.php` 中的 `default` 选项更改为 `anthropic`。

<a id="application-structure" name="application-structure"></a>
### 应用结构

Agent Kit 遵循 Laravel 的[目录结构](/php/docs/13.x/structure)，针对智能体进行了精简并新增了几项内容：

<div class="content-list" markdown="1">

- `app/Ai/Agents` 存放你的智能体。新应用默认包含一个 `Assistant` 智能体。
- `app/Ai/Tools` 存放智能体可以调用的工具。当你首次运行 `make:tool` 时，Artisan 会创建该目录。
- `routes/bot.php` 用于注册将你的智能体连接到聊天平台的机器人。
- `tests/Evals` 存放你的评估测试（eval），它们会向智能体发送真实提示词并对其回答进行评分。

</div>

<a id="building-your-first-agent" name="building-your-first-agent"></a>
## 构建你的第一个智能体

为了了解各部分是如何协同工作的，我们将构建一个可在 Slack 中回答问题的天气智能体。你将编写它的指令、为其提供查询实时天气数据的工具、在终端中与它对话、通过评估测试验证其回答，并将其连接到 Slack。

<a id="writing-the-instructions" name="writing-the-instructions"></a>
### 编写指令

新应用在 `app/Ai/Agents/Assistant.php` 中默认包含一个 `Assistant` 智能体。该类定义了智能体遵循的指令以及它可以调用的工具：

```php
<?php

namespace App\Ai\Agents;

use Laravel\Ai\Concerns\RemembersConversations;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\Conversational;
use Laravel\Ai\Contracts\HasTools;
use Laravel\Ai\Contracts\Tool;
use Laravel\Ai\Promptable;
use Laravel\Ai\Providers\Tools\ProviderTool;
use Stringable;

class Assistant implements Agent, Conversational, HasTools
{
    use Promptable, RemembersConversations;

    /**
     * Get the instructions that the agent should follow.
     */
    public function instructions(): Stringable|string
    {
        return <<<'MD'
        You are a helpful assistant.
        MD;
    }

    /**
     * Get the tools available to the agent.
     *
     * @return list<Agent|Tool|ProviderTool>
     */
    public function tools(): iterable
    {
        return [
            // ...Mcp::client('github')->tools(),
        ];
    }
}
```

[`RemembersConversations`](/php/docs/13.x/ai-sdk#remembering-conversations) Trait 会将每次对话存储在你的数据库中，因此智能体会在其对话历史中保留 Slack 话题中的早期消息。

智能体的 `instructions` 方法可以返回纯字符串或 [Blade 视图](/php/docs/13.x/blade)。返回视图使你能够将实时应用数据（例如今天的日期）直接包含在提示词中。由于新应用不包含 `resources` 目录，请创建 `resources/views/instructions/assistant.blade.php`：

```blade
You are a weather assistant for a team spread across many cities.

Answer questions about the weather and nothing else. Keep replies to a
sentence or two. You are talking in a chat window, not writing a report.
Always name the city a reading is for.

Today is {{ now()->toFormattedDateString() }}.
```

接下来，更新 `app/Ai/Agents/Assistant.php`，使其 `instructions` 方法返回该视图：

```php
/**
 * Get the instructions that the agent should follow.
 */
public function instructions(): Stringable|string
{
    return view('instructions.assistant');
}
```

<a id="giving-the-agent-a-tool" name="giving-the-agent-a-tool"></a>
### 为智能体提供工具

工具使智能体能够查询实时数据并执行操作。如果没有工具，模型只能依赖训练期间学到的知识，因此无法查询今天的天气。使用 `make:tool` Artisan 命令生成一个天气工具：

```shell
php artisan make:tool CurrentWeatherTool
```

每个工具都定义三个方法：`description` 说明工具的功能，`schema` 声明它接受的参数，而 `handle` 在模型调用该工具时运行。此工具从 [Open-Meteo](https://open-meteo.com) 获取实时天气数据，该服务免费且无需 API 密钥。将 `app/Ai/Tools/CurrentWeatherTool.php` 的内容替换为以下内容：

```php
<?php

namespace App\Ai\Tools;

use Illuminate\Contracts\JsonSchema\JsonSchema;
use Illuminate\Support\Facades\Http;
use Laravel\Ai\Contracts\Tool;
use Laravel\Ai\Tools\Request;
use Stringable;

class CurrentWeatherTool implements Tool
{
    /**
     * Get the description of the tool's purpose.
     */
    public function description(): Stringable|string
    {
        return 'Get the current weather in a city.';
    }

    /**
     * Execute the tool.
     */
    public function handle(Request $request): Stringable|string
    {
        $city = $request->string('city')->trim()->toString();

        $place = Http::get('https://geocoding-api.open-meteo.com/v1/search', [
            'name' => $city,
            'count' => 1,
        ])->json('results.0');

        if ($place === null) {
            return "No city named [{$city}] could be found. Ask the user to confirm the spelling.";
        }

        $current = Http::get('https://api.open-meteo.com/v1/forecast', [
            'latitude' => $place['latitude'],
            'longitude' => $place['longitude'],
            'current' => 'temperature_2m,wind_speed_10m',
        ])->json('current');

        return "{$place['name']}, {$place['country']}: {$current['temperature_2m']}°C, wind {$current['wind_speed_10m']} km/h.";
    }

    /**
     * Get the tool's schema definition.
     */
    public function schema(JsonSchema $schema): array
    {
        return [
            'city' => $schema->string()
                ->description('The city to look up, such as "Lisbon" or "Austin, Texas".')
                ->required(),
        ];
    }
}
```

第一个请求用于解析城市的经纬度坐标，第二个请求则获取该坐标处的当前温度和风速。如果 Open-Meteo 找不到该城市，工具会返回一条普通提示消息，以便模型能够请用户检查拼写。模型会读取 `description` 以及 `schema` 中的参数描述，以决定何时调用该工具以及传入什么参数。

接下来，在 `app/Ai/Agents/Assistant.php` 中通过 `tools` 方法返回该工具以完成注册：

```php
use App\Ai\Tools\CurrentWeatherTool;

/**
 * Get the tools available to the agent.
 *
 * @return list<Agent|Tool|ProviderTool>
 */
public function tools(): iterable
{
    return [
        new CurrentWeatherTool,
    ];
}
```

AI SDK 会以类名将每个工具传递给模型，因此你可以在提示词中直接按名称引用 `CurrentWeatherTool`。更新 `resources/views/instructions/assistant.blade.php`，要求模型在回答每个天气问题时都必须使用该工具：

```blade
You are a weather assistant for a team spread across many cities.

Use the `CurrentWeatherTool` tool before answering any question about the weather.
It is your only source, so never answer from memory.

Answer questions about the weather and nothing else. Keep replies to a
sentence or two. You are talking in a chat window, not writing a report.
Always name the city a reading is for.

Today is {{ now()->toFormattedDateString() }}.
```

<a id="registering-the-bot" name="registering-the-bot"></a>
### 注册机器人

[机器人](/php/docs/13.x/converse#defining-bots)将智能体连接到一个或多个聊天平台。你可以在 `routes/bot.php` 中注册机器人，为每个机器人指定名称、智能体类以及它所监听的连接。新应用默认将 `Assistant` 注册为 `assistant`，且未配置任何平台连接。替换 `routes/bot.php` 的内容，将该机器人命名为 `weather` 并启用 `slack` 连接：

```php
<?php

use App\Ai\Agents\Assistant;
use Laravel\Converse\Facades\Converse;

Converse::agent('weather', Assistant::class)
    ->connection('slack');
```

机器人的名称会成为其 Webhook 路径的一部分，因此该机器人会在 `/converse/weather/slack` 接收 Slack 事件。连接后，机器人会回复私信和频道提及。当有人在频道话题中提及该机器人后，Converse 会让机器人订阅该话题，这样后续回复就无需再次提及它。

要验证机器人的注册情况，请运行 `converse:list` Artisan 命令：

```shell
php artisan converse:list
```

输出会将 `weather` 列为监听 `slack` 和 `terminal` 的 `agent` 机器人。Converse 会自动为每个机器人附加 `terminal` 连接，以便你可以从命令行与其对话：

```text
+---------+-------+-------------------------+-----------------+----------+-----------+
| Bot     | Kind  | Handlers                | Connections     | Debounce | Schedules |
+---------+-------+-------------------------+-----------------+----------+-----------+
| weather | agent | App\Ai\Agents\Assistant | slack, terminal | 0s       | -         |
+---------+-------+-------------------------+-----------------+----------+-----------+
```

<a id="chatting-with-the-agent" name="chatting-with-the-agent"></a>
### 与智能体对话

在将智能体连接到 Slack 之前，可以先使用 `converse:chat` 在本地终端中试用它。终端对话会在你的 Shell 中同步运行，因此无需队列工作进程、线上部署或 Slack 应用：

```shell
php artisan converse:chat weather
```

提出一个关于天气的问题。在智能体响应时，终端会打印每次工具调用及其输出，随后显示智能体的回复、Token 数量以及耗时：

```text
 ┌ You ─────────────────────────────────────────────────────────┐
 │ Do I need a jacket in Lisbon?                                │
 └──────────────────────────────────────────────────────────────┘

  ⋮ is thinking...
  ⋮ Running CurrentWeatherTool...
  ⏺ CurrentWeatherTool(city: "Lisbon") 812ms
    ⎿ Lisbon, Portugal: 18.4°C, wind 12.6 km/h.

  weather ───────────────────────────────────────────────────────
  It is 18°C and breezy in Lisbon, so a light jacket is enough.

  498 tokens · 2.4s
```

输入 `exit` 或按 Escape 键即可退出对话。

<a id="evaluating-the-agent" name="evaluating-the-agent"></a>
### 评估智能体

由于智能体每次运行的措辞都会有所不同，精确字符串断言往往很脆弱。评估测试会向你的智能体发送真实提示词，并由模型根据你描述的标准对每个回答是否达标进行评分。Agent Kit 内置了 [Pest](https://pestphp.com) 的 evals 插件，该插件提供了 `toSatisfy` 断言期望。将 `tests/Evals/AssistantTest.php` 中的示例评估测试替换为针对天气智能体的测试：

```php
<?php

use App\Ai\Agents\Assistant;

it('reports the weather for a city', function () {
    expect(Assistant::class)
        ->prompt('Do I need a jacket in Lisbon?')
        ->toSatisfy('Gives the current temperature in Lisbon');
});
```

由于该评估测试直接向 `Assistant` 发送提示词，而不是通过 Converse 对话线程，因此智能体不会收到 Converse 在聊天期间添加的[内置工具](/php/docs/13.x/converse#agent-tools)（例如 `ListMessages`）。

Pest 在常规测试运行期间会跳过评估测试，以保持你的单元测试快速且免费。通过在 `test` Composer 脚本中传入 `--evals` 来运行你的评估测试：

```shell
composer test -- --evals
```

> [!WARNING]
> 评估测试会向你的 AI 提供商发送实时请求，并默认使用 OpenAI 对每个回答进行评分，因此每次运行都会产生 API 费用。如需使用其他提供商对回答进行评分，请在 `.env` 中设置 `PEST_EVALS_LARAVEL_SCORING_PROVIDER` 和 `PEST_EVALS_LARAVEL_SCORING_MODEL`。

<a id="deploying-the-agent" name="deploying-the-agent"></a>
### 部署智能体

在将机器人连接到 Slack 之前，你的应用必须能够通过公网 HTTPS URL 访问，以便 Slack 验证你的 Webhook 端点并投递事件。让智能体上线的最快方式是将其部署到 [Laravel Cloud](https://cloud.laravel.com)，它会为每个环境提供一个带有 HTTPS 的免费 `laravel.cloud` 域名，并允许你稍后绑定自定义域名。

将你的应用推送到 GitHub、GitLab 或 Bitbucket 上的 Git 仓库，然后从该仓库创建一个 Laravel Cloud 应用。在部署前，在你的环境设置中关联一个数据库、启用队列工作进程，并添加 `OPENAI_API_KEY` 环境变量。Converse 会在队列中处理每一个传入的 Slack 事件，因此必须有队列工作进程处于运行状态，机器人才能做出回复。

部署完成后，机器人的 Slack Webhook URL 即为你的环境域名加上机器人的 Webhook 路径：

```text
https://weather-agent.laravel.cloud/converse/weather/slack
```

> [!NOTE]
> 如果你想在部署前先在 Slack 中试用智能体，可以运行 `composer run dev` 同时启动本地开发服务器和队列工作进程。使用诸如 [Expose](https://expose.dev)、[ngrok](https://ngrok.com) 或 [Cloudflare Tunnel](https://developers.cloudflare.com/tunnel/) 等内网穿透工具将该服务器暴露到公网，并在 `converse:setup` 询问应用 URL 时输入该隧道的 HTTPS URL。

<a id="connecting-the-agent-to-slack" name="connecting-the-agent-to-slack"></a>
### 将智能体连接到 Slack

Converse 通过 `converse:setup` Artisan 命令将你的机器人连接到聊天平台。请确保你的机器人已在 `routes/bot.php` 中注册了 `slack` 连接，因为对于机器人未注册的连接，Converse 会对发往其 Webhook 的请求返回 `404` 状态码。运行 Slack 的设置命令：

```shell
php artisan converse:setup slack
```

该命令会引导你创建 Slack 应用，将其凭据写入本地 `.env` 文件，并将该 Slack 应用指向你的机器人 Webhook URL。将 `converse:setup` 写入的环境变量复制到你的 Laravel Cloud 环境变量中并重新部署。然后再次运行 `php artisan converse:setup slack` 并输入你部署后的 URL。每当你的应用 URL 发生变化时，都需要重新运行此命令。

接下来，在机器人需要读取消息的每个频道中发送 `/invite @weather`，将其邀请至该频道。机器人无需邀请即可接收私信。

现在，在你已邀请它的频道中提及 `@weather`。在 `CurrentWeatherTool` 运行期间，Slack 会显示状态「Running CurrentWeatherTool...」，随后机器人会在话题中回复。

如果你的机器人使用了斜杠命令，请在 Slack 应用的 **Slash Commands** 页面中添加它们，因为 `converse:setup` 不会为你创建这些命令。再次运行 `converse:setup slack` 时，也会同时更新现有斜杠命令使其指向新的 URL。

> [!NOTE]
> 如果机器人在被提及时没有回复，请检查你的环境中是否有队列工作进程正在运行，以及是否已设置 `OPENAI_API_KEY`。

<a id="next-steps" name="next-steps"></a>
## 后续步骤

现在你的天气智能体已经可以在 Slack 中回答问题了，你可以进一步扩展它的能力。若要返回结构化输出、要求[人工工具审批](/php/docs/13.x/ai-sdk#human-tool-approval)、配置提供商故障转移或在测试中模拟智能体，请查阅 [AI SDK 文档](/php/docs/13.x/ai-sdk)。

若要发送交互式卡片、处理斜杠命令或在聊天中对消息作出表情回应，请查阅 [Converse 文档](/php/docs/13.x/converse)。其中的 [AI 智能体](/php/docs/13.x/converse#ai-agents)章节详细介绍了[内置智能体工具](/php/docs/13.x/converse#agent-tools)、[工具审批](/php/docs/13.x/converse#tool-approvals)和[定时轮次](/php/docs/13.x/converse#scheduled-turns)。

你还可以将机器人连接到 [Telegram](/php/docs/13.x/converse#telegram) 或 [GitHub](/php/docs/13.x/converse#github)。在 `routes/bot.php` 中添加相应连接：

```php
use App\Ai\Agents\Assistant;
use Laravel\Converse\Facades\Converse;

Converse::agent('weather', Assistant::class)
    ->connection('slack', 'telegram', 'github');
```

然后为每个新连接运行 `converse:setup`，例如 `php artisan converse:setup telegram`。

Agent Kit 还内置了 [Laravel MCP](/php/docs/13.x/mcp)，且 `config/mcp.php` 中已经定义了 GitHub、Linear 和 Playwright 的客户端。要为你的智能体提供[来自 MCP 服务器的工具](/php/docs/13.x/ai-sdk#mcp-tools)，请在 `app/Ai/Agents/Assistant.php` 的 `tools` 方法中返回它们：

```php
use App\Ai\Tools\CurrentWeatherTool;
use Laravel\Mcp\Facades\Mcp;

/**
 * Get the tools available to the agent.
 *
 * @return list<Agent|Tool|ProviderTool>
 */
public function tools(): iterable
{
    return [
        new CurrentWeatherTool,
        ...Mcp::client('github')->tools(),
    ];
}
```

`github` 客户端使用 GitHub 个人访问令牌进行身份验证，因此在返回其工具之前，请先在 `.env` 中设置 `MCP_GITHUB_TOKEN`。
