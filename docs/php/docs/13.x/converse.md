# Laravel Converse

- [简介](#introduction)
- [安装](#installation)
- [配置](#configuration)
    - [Webhooks](#webhooks)
    - [队列](#queues)
    - [限流](#rate-limits)
    - [数据库、缓存与存储](#database-and-cache)
- [平台](#platforms)
    - [Slack](#slack)
    - [Telegram](#telegram)
    - [GitHub](#github)
- [定义机器人](#defining-bots)
    - [从终端聊天](#chatting-from-the-terminal)
    - [消息防抖](#debouncing-messages)
    - [中间件](#middleware)
- [AI Agent](#ai-agents)
    - [Agent 机器人](#agent-bots)
    - [Agent 工具](#agent-tools)
    - [工具审批](#tool-approvals)
    - [定时对话轮次](#scheduled-turns)
    - [向 Agent 发送提示词](#prompting-agents)
- [处理器](#handlers)
    - [创建处理器](#creating-handlers)
    - [机器人事件](#bot-events)
    - [关联平台账号](#linking-platform-accounts)
    - [订阅](#subscriptions)
    - [批量消息](#batched-messages)
    - [结合使用 Agent 与处理器](#combining-agents-and-handlers)
- [会话线程](#threads)
    - [发送消息](#sending-messages)
    - [编辑、删除与表态](#editing-deleting-and-reacting)
    - [输入状态指示器](#typing-indicators)
    - [会话线程元数据](#thread-metadata)
    - [消息历史](#message-history)
    - [频道与私信](#channels-and-direct-messages)
    - [平台能力](#capabilities)
- [卡片](#cards)
    - [处理按钮点击](#handling-button-clicks)
    - [菜单](#menus)
    - [链接按钮](#link-buttons)
    - [原始平台载荷](#raw-platform-payloads)
- [附件](#attachments)
- [Web 聊天](#web-chat)
    - [渲染聊天界面](#rendering-the-chat)
    - [运行 Web 对话轮次](#running-web-turns)
    - [消息分页](#paginating-messages)
    - [开启新会话线程](#starting-new-threads)
    - [从浏览器发送消息](#sending-messages-from-the-browser)
    - [从浏览器发送文件](#sending-files-from-the-browser)
    - [在浏览器中审批工具](#approving-tools-in-the-browser)
    - [在聊天中添加表态](#reacting-to-the-chat)
    - [处理错误](#handling-errors)
    - [识别 Web 用户](#identifying-web-users)
    - [允许访客访问](#allowing-guests)
    - [构建自定义聊天界面](#building-your-own-chat)
- [自定义驱动](#custom-drivers)
- [清理会话线程](#pruning-threads)
- [测试](#testing)
    - [测试 Web 聊天](#testing-web-chats)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Converse](https://github.com/laravel/converse) 为你提供了一套统一的 API，用于构建可在 Slack、Telegram、GitHub 以及你自己的应用网页间通信的聊天机器人。你只需编写一次机器人代码，Converse 就会处理各个平台的 Webhook、会话线程和消息格式。

例如，你可以构建一个客服支持机器人，在团队的 Slack 频道中回答问题、回复新的 GitHub Issue，并在应用的帮助页面上与客户聊天。Converse 还与 [Laravel AI SDK](/php/docs/13.x/ai-sdk) 集成，因此可以让 AI Agent 回复机器人的消息，同时由 Converse 管理对话记忆、输入状态指示器、[工具](#agent-tools)以及[工具审批](#tool-approvals)。

如果你正在从零开始一个新的 Agent 项目，可以了解 [Agent Kit](/php/docs/13.x/agent-kit)，它已预配置好 Converse 和 AI SDK。

<a id="installation" name="installation"></a>
## 安装

Converse 需要 PHP 8.4 或更高版本。使用 Composer 将其安装到你的应用中：

```shell
composer require laravel/converse
```

接下来，运行 `converse:install` Artisan 命令：

```shell
php artisan converse:install
```

该命令会发布 `config/converse.php`、`routes/bot.php` 以及 Converse 和 AI SDK 的数据库迁移文件。它还会在 `app/Ai/Agents` 中生成一个 `Assistant` Agent，将其注册为 `assistant` 机器人，并询问是否运行数据库迁移。

在安装过程中，该命令会询问你是否计划构建 Web 聊天功能。回答“是”会将 `assistant` 机器人注册到 `web` 连接上，并在使用 Vue 或 React 的 Inertia 应用中生成[Web 聊天指南](#web-chat)中描述的聊天页面脚手架。回答“否”则会使 `assistant` 暂不绑定任何平台连接，直到你在 `routes/bot.php` 中手动添加。你也可以通过传入 `--without-web` 来跳过此提示。

`Assistant` Agent 使用 AI SDK 的默认提供商，因此请将你的提供商凭证（例如 `OPENAI_API_KEY`）添加到 `.env` 中。要配置其他提供商，请参阅 [AI SDK 配置指南](/php/docs/13.x/ai-sdk#configuration)。

安装 Converse 后，你可以直接在终端中使用 `php artisan converse:chat assistant` 测试 `assistant` 机器人。要了解更多终端聊天选项，请参阅[从终端聊天](#chatting-from-the-terminal)。

> [!WARNING]
> Converse 会通过你的队列处理来自聊天平台和 Web 聊天的消息，因此只有在[队列工作进程](/php/docs/13.x/queues#running-the-queue-worker)运行时，你的机器人才会进行回复。

<a id="configuration" name="configuration"></a>
## 配置

Converse 将其设置保存在 `config/converse.php` 中。它的 `connections` 数组将每个驱动与单个平台账号的凭证配对，并默认包含每个受支持平台的一个连接：

```php
'connections' => [
    'slack' => [
        'driver' => 'slack',
        'bot_token' => env('SLACK_BOT_TOKEN'),
        'webhook_secret' => env('SLACK_WEBHOOK_SECRET'),
    ],

    'telegram' => [
        'driver' => 'telegram',
        'bot_token' => env('TELEGRAM_BOT_TOKEN'),
        'bot_username' => env('TELEGRAM_BOT_USERNAME'),
        'webhook_secret' => env('TELEGRAM_WEBHOOK_SECRET'),
    ],

    'github' => [
        'driver' => 'github',
        'app_id' => env('GITHUB_APP_ID'),
        'private_key' => env('GITHUB_PRIVATE_KEY'),
        'webhook_secret' => env('GITHUB_WEBHOOK_SECRET'),
    ],

    'web' => [
        'driver' => 'web',
        // ...
    ],
],
```

由于每个连接代表一个账号，你可以使用同一个驱动定义多个连接，例如为不同的 Slack 工作区配置两个 Slack 连接。要了解 `web` 连接的选项，请参阅[运行 Web 对话轮次](#running-web-turns)。

<a id="webhooks" name="webhooks"></a>
### Webhooks

每个机器人都会通过以下 URL 接收其各连接的 Webhook：

```text
{APP_URL}/converse/{bot}/{connection}
```

例如，名为 `support` 的机器人会在 `/converse/support/slack` 接收 Slack 的 Webhook。Converse 会立即验证并确认每个传入的 Webhook，然后将其事件放入队列中处理。

机器人仅接收在 `routes/bot.php` 中[已注册到该机器人](#defining-bots)的连接的 Webhook。对于发送到任何未注册连接的 Webhook（包括平台的验证请求），Converse 都会返回 `404` 状态码。请在配置平台之前，先将机器人注册到其对应的连接上。

<a id="queues" name="queues"></a>
### 队列

除非你通过 `CONVERSE_QUEUE_CONNECTION` 和 `CONVERSE_QUEUE_NAME` 覆盖默认配置，否则 Converse 会使用应用的默认队列连接和队列名称：

```ini
CONVERSE_QUEUE_CONNECTION=redis
CONVERSE_QUEUE_NAME=converse
```

用于回复机器人消息的队列任务默认在 60 秒后超时。如果你的 Agent 调用了多个较慢的工具，可以通过 `CONVERSE_TURN_TIMEOUT` 提高该限制，同时确保队列连接的 [`retry_after`](/php/docs/13.x/queues#job-expiration) 值大于该超时时间：

```ini
CONVERSE_TURN_TIMEOUT=180
```

此超时时间同样适用于 Web 聊天轮次，详情请参阅[运行 Web 对话轮次](#running-web-turns)。

<a id="rate-limits" name="rate-limits"></a>
### 限流

当 Slack、Telegram 或 GitHub 对 API 请求进行限流时，Converse 会在重试前等待平台所要求的时间。对于较短的等待时间（默认最长 5 秒），Converse 会暂停当前任务并就地重试该请求。你可以通过在 `config/converse.php` 的 `turns` 数组中添加 `rate_limit_wait` 来调整该阈值：

```php
'turns' => [
    // ...
    'rate_limit_wait' => 10,
],
```

对于更长的等待时间，Converse 会将任务释放回[队列](#queues)，使其在等待时间结束后再次运行，同时也会将触发限流的操作、表态和命令释放回队列。每个任务默认最多尝试 3 次，你可以通过 `turns` 数组中的 `max_attempts` 进行更改。一旦尝试次数耗尽，Converse 会丢弃该轮次，且不发送失败消息。由于 `sync`、`deferred` 和 `background` 队列驱动不支持延迟任务，这些驱动上触发限流的任务会立即失败，而 Converse 会在下一条消息到达时重新处理其消息。

被重试的处理器会从头开始运行，因此它会重新发送在触发限流前已经发送过的任何消息。对于 Agent 机器人，Converse 会缓存已生成的回复并在下一次尝试时直接发送，而不会再次向 Agent 发送提示词，除非在此期间有新消息到达。

在对话轮次之外（例如在你自己的队列任务中），触发限流的请求会抛出 `RateLimitedException`。调用它的 `retryAfter` 方法即可获取需要等待的秒数：

```php
use Laravel\Converse\Exceptions\RateLimitedException;

try {
    $thread->send('Your deployment finished.');
} catch (RateLimitedException $exception) {
    $this->release($exception->retryAfter());
}
```

<a id="database-and-cache" name="database-and-cache"></a>
### 数据库、缓存与存储

Converse 使用应用的默认数据库连接来存储会话线程和消息，并使用默认缓存存储在机器人回复期间锁定每个会话线程。该缓存存储必须支持[原子锁](/php/docs/13.x/cache#atomic-locks)；如果你在多台服务器上运行队列工作进程，每个工作进程都必须共享同一个缓存存储。设置 `CONVERSE_DB_CONNECTION` 和 `CONVERSE_CACHE_STORE` 可选择不同的数据库连接或缓存存储：

```ini
CONVERSE_DB_CONNECTION=pgsql
CONVERSE_CACHE_STORE=redis
```

Converse 会将[用户发送的文件](#attachments)保存到应用的默认文件系统磁盘中。由于队列工作进程在处理消息时负责存储每个文件，而 Web 服务器稍后可能需要将其提供给浏览器访问，因此这两个进程必须能够访问同一个磁盘。当队列工作进程与 Web 服务器运行在不同的服务器上时（例如在 [Laravel Cloud](https://cloud.laravel.com) 上），请将附件存储在对象存储（如 S3 存储桶）中。

<a id="platforms" name="platforms"></a>
## 平台

Converse 内置了适用于 Slack、Telegram 和 GitHub 的驱动。每个平台都需要各自的凭证，并将 Webhook 发送到公共 HTTPS URL，例如你的 [Laravel Cloud](https://cloud.laravel.com) 域名，或通过 [Laravel Herd](https://herd.laravel.com)、[Expose](https://expose.dev) 或 [Ngrok](https://ngrok.com/) 建立的隧道。

运行 `converse:setup` Artisan 命令即可连接平台并将凭证写入本地 `.env` 文件。如果 Webhook URL 指向已部署的环境，请将这些变量也复制到你的生产环境中。每当你的 URL 发生变化时，都可以重新运行 `converse:setup`；当多个机器人共享同一个连接时，可以传入 `--bot`。

<a id="slack" name="slack"></a>
### Slack

连接 Slack 机器人最快的方式是使用 `converse:setup`。请先确保你已[将机器人注册到 `slack` 连接](#webhooks)，然后运行：

```shell
php artisan converse:setup slack
```

该命令会使用应用配置令牌（你可以在 [api.slack.com/apps](https://api.slack.com/apps) 下的 **Your App Configuration Tokens** 中生成）来创建 Slack App。Converse 不会保存该令牌。在你安装应用并粘贴其机器人令牌后，该命令会将 `SLACK_BOT_TOKEN` 和 `SLACK_WEBHOOK_SECRET` 写入 `.env`，并将应用指向你的 Webhook URL，随后 Slack 会立即对其进行验证。

<a id="configuring-slack-manually" name="configuring-slack-manually"></a>
#### 手动配置 Slack

如果你更希望自己创建 Slack App，请先确保你的应用可以通过公共 HTTPS URL 访问，并且你的机器人已[注册到 `slack` 连接](#webhooks)，因为一旦你创建应用，Slack 就会立即发送验证请求。在本地开发时，可以使用 [Cloudflare Tunnel](https://developers.cloudflare.com/tunnel/)、[Expose](https://expose.dev) 或 [Ngrok](https://ngrok.com/) 等隧道工具将应用暴露到公网。

打开 [api.slack.com/apps](https://api.slack.com/apps)，点击 **Create New App**，选择 **From a manifest**，并选择你的工作区。粘贴下方的清单（manifest），将 `support` 替换为你的机器人名称，并将每个 URL 替换为你的机器人的 [Webhook URL](#webhooks)：

```json
{
    "display_information": {
        "name": "support"
    },
    "features": {
        "app_home": {
            "home_tab_enabled": false,
            "messages_tab_enabled": true,
            "messages_tab_read_only_enabled": false
        },
        "bot_user": {
            "display_name": "support",
            "always_online": true
        },
        "agent_view": {
            "agent_description": "Answers questions from the support team."
        },
        "slash_commands": [
            {
                "command": "/support",
                "url": "https://example.com/converse/support/slack",
                "description": "Talk to the support bot",
                "should_escape": false
            }
        ]
    },
    "oauth_config": {
        "scopes": {
            "bot": [
                "app_mentions:read",
                "assistant:write",
                "channels:history",
                "channels:read",
                "chat:write",
                "chat:write.public",
                "commands",
                "files:read",
                "files:write",
                "groups:history",
                "groups:read",
                "im:history",
                "im:read",
                "im:write",
                "mpim:history",
                "mpim:read",
                "reactions:read",
                "reactions:write",
                "users:read"
            ]
        },
        "pkce_enabled": false
    },
    "settings": {
        "event_subscriptions": {
            "request_url": "https://example.com/converse/support/slack",
            "bot_events": [
                "app_mention",
                "message.channels",
                "message.groups",
                "message.im",
                "message.mpim",
                "reaction_added",
                "reaction_removed"
            ]
        },
        "interactivity": {
            "is_enabled": true,
            "request_url": "https://example.com/converse/support/slack"
        },
        "org_deploy_enabled": false,
        "socket_mode_enabled": false,
        "token_rotation_enabled": false,
        "is_mcp_enabled": false
    }
}
```

创建 Slack App 后，Slack 会警告请求 URL 尚未验证。这是正常现象，因为在配置签名密钥之前，Converse 会拒绝 Slack 的验证请求。

将 Slack App 安装到你的工作区中，然后从 **Install App** 复制“Bot User OAuth Token”，并从 **Basic Information** 复制“Signing Secret”到你的环境变量中：

```ini
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_WEBHOOK_SECRET=your-signing-secret
```

重新部署你的应用，然后点击 **App Manifest** 页面警告中的 **Click here to verify**。Slack 会重新发送验证挑战请求，Converse 随即确认该端点。

接下来，在机器人需要读取消息的每个频道中发送 `/invite @support`，将机器人邀请进频道。机器人无需邀请即可接收私信。每当你更改 Slack App 的权限范围时，都需要在工作区中重新安装该应用。

只有当机器人的[处理器](#creating-handlers)实现了 `HandlesCommands` 时，你的机器人才会响应清单中的 `/support` 斜杠命令，因为 Agent 机器人本身不会自行响应斜杠命令。如果你不需要斜杠命令，请从清单中移除 `slash_commands` 代码块。

<a id="telegram" name="telegram"></a>
### Telegram

连接 Telegram 机器人最快的方式是使用 `converse:setup`。请先确保你已[将机器人注册到 `telegram` 连接](#webhooks)，然后运行：

```shell
php artisan converse:setup telegram
```

该命令会引导你通过 [@BotFather](https://t.me/botfather) 创建机器人，将 `TELEGRAM_BOT_TOKEN`、`TELEGRAM_BOT_USERNAME` 和 `TELEGRAM_WEBHOOK_SECRET` 写入 `.env`，并向 Telegram 注册你的机器人 Webhook URL。

<a id="configuring-telegram-manually" name="configuring-telegram-manually"></a>
#### 手动配置 Telegram

如果你更希望自己配置机器人，请向 [@BotFather](https://t.me/botfather) 发送 `/newbot`。将机器人的令牌、不带 `@` 的用户名以及一个随机的 Webhook 密钥添加到 `.env` 中。Telegram 允许在密钥中使用字母、数字、下划线和连字符：

```ini
TELEGRAM_BOT_TOKEN=123456789:your-bot-token
TELEGRAM_BOT_USERNAME=support_bot
TELEGRAM_WEBHOOK_SECRET=your-random-secret
```

接下来，向 Telegram 注册机器人的 Webhook URL 和密钥，并将占位内容替换为你的机器人令牌、Webhook URL 和密钥：

```shell
curl -X POST "https://api.telegram.org/bot<your-bot-token>/setWebhook" \
    -d "url=https://example.com/converse/support/telegram" \
    -d "secret_token=<your-webhook-secret>" \
    -d "allowed_updates=[\"message\",\"edited_message\",\"channel_post\",\"edited_channel_post\",\"callback_query\",\"message_reaction\"]"
```

默认情况下，Telegram 的隐私模式会限制机器人仅能接收群组中直接指向它的消息（例如命令以及对机器人的回复）。要接收群组中的所有消息，请向 BotFather 发送 `/setprivacy`，选择“Disable”，然后先将机器人移出每个群组再重新添加。此外，Telegram 仅向身为群组管理员的机器人推送表态事件。

在 Telegram 中，每个聊天都是一个频道。在启用了话题功能的群组中，每个话题各自是一个独立的会话线程；否则，整个聊天构成单个会话线程。

<a id="github" name="github"></a>
### GitHub

在 GitHub 上，一个仓库就是一个频道，每个 Issue 或 Pull Request 是一个会话线程，而每条评论就是一条消息。你的机器人会以 GitHub App 的身份发表评论。

连接 GitHub 机器人最快的方式是使用 `converse:setup`。请先确保你已[将机器人注册到 `github` 连接](#webhooks)，然后运行：

```shell
php artisan converse:setup github
```

该命令会打开一个 GitHub 页面，其中预填了机器人所需的权限、事件和 Webhook URL。一旦你在 GitHub 上确认，该命令会将 `GITHUB_APP_ID`、`GITHUB_PRIVATE_KEY`、`GITHUB_WEBHOOK_SECRET`、`GITHUB_CLIENT_ID` 和 `GITHUB_CLIENT_SECRET` 写入 `.env`，并输出用于安装该应用的链接。
<a id="configuring-github-manually" name="configuring-github-manually"></a>
#### 手动配置 GitHub

如果你更倾向于自己创建 GitHub App，请打开个人或组织账号下的 **Settings > Developer settings > GitHub Apps**，点击 **New GitHub App**，并配置以下设置：

<div class="content-list" markdown="1">

- **Webhook URL**：你的机器人的 [Webhook URL](#webhooks)，例如 `https://example.com/converse/support/github`。
- **Webhook secret**：Converse 用于验证每个 Webhook 的随机字符串。
- **Repository permissions**：为 **Issues** 和 **Pull requests** 选择 "Read and write"，为 **Metadata** 选择 "Read-only"。
- **Subscribe to events**：勾选 **Issues**、**Issue comment**、**Pull request** 和 **Pull request review comment**。
- **Where can this GitHub App be installed?**：如果该应用需要服务你本人以外的账号，请选择 "Any account"。

</div>

创建应用后，复制其 "App ID" 并点击 **Generate a private key**。将该应用安装到你的机器人所服务的仓库中，然后将 App ID、私钥和 Webhook 密钥添加到 `.env` 中。使用双引号将私钥包裹起来以支持多行内容，或者传入指向私钥文件的 `file://` URL：

```ini
GITHUB_APP_ID=123456
GITHUB_WEBHOOK_SECRET=your-random-secret
GITHUB_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA...
-----END RSA PRIVATE KEY-----"

# Or...
GITHUB_PRIVATE_KEY=file:///path/to/your-app.private-key.pem
```

对于托管在 GitHub Enterprise Server 上的仓库，请在 `config/converse.php` 的 `github` 连接中添加一个 `base_url` 选项，值为你实例的 API URL：

```php
'github' => [
    'driver' => 'github',
    // ...
    'base_url' => 'https://github.example.com/api/v3',
],
```

<a id="github-platform-differences" name="github-platform-differences"></a>
#### GitHub 平台差异

Issue 或 Pull Request 的正文是其线程中的第一条消息。Pull Request 的 **Files changed** 标签页下的评论会形成独立的线程，因此你的机器人的回复会显示在它所回应的评审评论下方。Converse 会将 `@{slug}` 和 `@{slug}[bot]` 都视为提及，其中 `{slug}` 是你的 GitHub App 的 slug。

GitHub 会将评论渲染为 GitHub Flavored Markdown。Converse 会将普通字符串作为纯文本发布，因此 Markdown 字符会被转义，且 `@` 用户名不会通知任何人。要格式化评论或提及用户，请发送一个 [`Markdown` 实例](#sending-messages)。Converse 还会将[卡片](#cards)渲染为 Markdown，将链接按钮转换为链接，并将其他控件转换为加粗标签。

由于 GitHub 不支持交互式按钮，[工具审批](#tool-approvals)请求会要求用户回复诸如 `approve` 或 `reject` 之类的词语。回复时可以提及机器人，例如 `@support approve`。

在 GitHub 上，事件的 [user](#bot-events) 的 `id` 方法会返回作者的 GitHub 登录名，例如 `taylorotwell`。

你的机器人可以添加和移除 GitHub 支持的八种表情回应，它们分别对应以下 `Emoji` 枚举成员：`ThumbsUp`、`ThumbsDown`、`Laugh`、`Thinking`、`Heart`、`Party`、`Rocket` 和 `Eyes`。GitHub 不会将表情回应事件推送给你的机器人；此外，虽然你的机器人可以编辑 Issue 或 Pull Request 的正文，但无法删除它。要了解 GitHub 还支持哪些其他功能，请查阅[平台能力](#capabilities)表格。

<a id="github-installation-tokens" name="github-installation-tokens"></a>
#### GitHub 安装令牌

有时候，另一个 GitHub 客户端（例如 GitHub 的 MCP 服务器）需要以你的机器人的身份执行操作。你无需自己签发 GitHub App 令牌，而是可以使用 `installationToken` 方法向 GitHub 驱动请求安装访问令牌。由于 `Converse::connection` 可能返回任意驱动，请在调用前检查是否为 `GithubDriver`：

```php
use Laravel\Converse\Drivers\Github\GithubDriver;
use Laravel\Converse\Facades\Converse;

$github = Converse::connection('github');

if ($github instanceof GithubDriver) {
    $token = $github->installationToken('laravel/converse');
}
```

默认情况下，该令牌只能访问你指定的仓库，因此可以安全地交给智能体的工具使用。如果客户端需要访问你的 GitHub App 安装所服务的全部仓库，请将 `scoped` 参数设为 `false`。此时，Converse 会返回它自身发起 GitHub 请求时所用的同一个令牌：

```php
$token = $github->installationToken('laravel/converse', scoped: false);
```

GitHub 安装令牌会在一小时后过期。Converse 会缓存每个令牌并在过期前自动替换，因此每次需要令牌时都应当直接调用 `installationToken`，而不要自行保存该值。

<a id="defining-bots" name="defining-bots"></a>
## 定义机器人

你可以在 `routes/bot.php` 中使用 `Converse` 门面来注册机器人。运行 `converse:install` 时已经在该文件中注册了 `assistant` 机器人：

```php
use App\Ai\Agents\Assistant;
use Laravel\Converse\Facades\Converse;

Converse::agent('assistant', Assistant::class)
    ->connections([
        'web',
        // 'slack',
        // 'telegram',
    ]);
```

每个机器人都有一个名称、一个或多个[连接](#configuration)，以及一个用于回复传入消息的 AI 智能体或处理器：

<div class="content-list" markdown="1">

- **智能体机器人**使用 [AI 智能体](#ai-agents)回复消息，通过 `Converse::agent` 注册。对于开放式对话（例如回答客服问题），请选择智能体机器人。
- **处理器机器人**使用你编写的 PHP [处理器](#handlers)类回复消息，通过 `Converse::bot` 注册。对于可预期的命令和工作流（例如在用户输入 `/deploy` 时运行部署），请选择处理器机器人。

</div>

智能体机器人也可以与处理器搭配使用，以处理诸如斜杠命令之类的特定事件。要了解它们如何协同工作，请查阅[结合使用智能体与处理器](#combining-agents-and-handlers)。

你可以使用 `php artisan make:bot SupportAgent --agent` 生成智能体，或使用 `php artisan make:bot DeployBot` 生成处理器。要了解如何自定义这两个类，请查阅[智能体机器人](#agent-bots)和[创建处理器](#creating-handlers)。在 `routes/bot.php` 中，使用 `connection` 传入一个或多个连接名称，或使用 `connections` 传入连接名称数组来注册它们：

```php
use App\Ai\Agents\SupportAgent;
use App\Bots\DeployBot;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->connection('slack', 'telegram');

Converse::bot('deploy', DeployBot::class)
    ->connection('slack');
```

机器人每次在线程中回复新消息的过程称为一个“回合”。Converse 在同一时间对每个线程最多只运行一个回合。

要查看所有已注册的机器人及其连接，请运行 `converse:list` Artisan 命令：

```shell
php artisan converse:list
```

<a id="chatting-from-the-terminal" name="chatting-from-the-terminal"></a>
### 从终端对话

在构建机器人时，你可以使用 `converse:chat` 在本地终端中与它对话：

```shell
php artisan converse:chat support
```

要以应用中某个用户的身份进行对话，请将用户 ID 传给 `--user`。Converse 会通过机器人 `web` 连接上配置的认证守卫（或应用的默认守卫）加载该用户，并在你定义了[用户解析器](#identifying-web-users)时通过它进行处理。每个机器人事件的 `user` 方法都会返回该用户，而智能体机器人则会像在 `web` 连接中那样将其作为 [`$participant`](#agent-bots) 接收：

```shell
php artisan converse:chat support --user=1
```

终端对话会在你的 Shell 中同步运行，因此不需要聊天平台、部署或队列工作进程。对于智能体机器人，它还会打印出智能体发起的每一次工具调用。

你输入的每一行都会作为私信送达。如果处理器实现了 `HandlesMentions` 但未实现 `HandlesDirectMessages` 或 `HandlesMessages`，Converse 会将终端消息分发给 `handleMention`，因此由 `make:bot` 生成的处理器开箱即可回复这些消息。

以 `/` 开头的行会作为斜杠命令送达，但内置的终端对话命令除外（你可以输入 `/help` 查看这些内置命令列表）。输入 `exit` 或按 Escape 键可退出对话。该命令会打印线程 ID，以便你之后使用 `--thread` 恢复对话。恢复某个用户的对话时，请传入与开始时相同的 `--user` ID。

当你的应用只定义了一个机器人时，可以省略机器人名称。你还可以将消息作为第二个参数传入，以发送单条提示、打印回复并退出：

```shell
php artisan converse:chat support "Where is my order?"
```

<a id="debouncing-messages" name="debouncing-messages"></a>
### 消息防抖

人们通常会连续发送几条短消息，而不是合成一段话。调用 `debounce` 可以在收到消息后等待几秒再开始一个回合，从而让 Converse 将后续消息合并到同一个回合中：

```php
use App\Ai\Agents\SupportAgent;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->connection('slack')
    ->debounce(3);
```

要为所有机器人设置默认的防抖延迟，请在 `.env` 中配置 `CONVERSE_TURN_DEBOUNCE`。

<a id="middleware" name="middleware"></a>
### 中间件

中间件允许你在机器人处理传入事件之前检查、转换或丢弃这些事件。使用 `make:bot-middleware` 在 `app/Bots/Middleware` 中生成一个中间件类：

```shell
php artisan make:bot-middleware EnsureUserIsEmployee
```

调用 `$next($event)` 将事件传递给你的机器人，或返回 `null` 将其丢弃：

```php
<?php

namespace App\Bots\Middleware;

use Closure;
use Laravel\Converse\Contracts\BotEvent;

class EnsureUserIsEmployee
{
    /**
     * Handle an incoming bot event.
     */
    public function handle(BotEvent $event, Closure $next): mixed
    {
        if (! in_array($event->user()->id(), config('services.slack.employees', []))) {
            return null;
        }

        return $next($event);
    }
}
```

在 `routes/bot.php` 中使用 `middleware` 为机器人附加中间件，它接受类名、闭包和中间件实例：

```php
use App\Ai\Agents\SupportAgent;
use App\Bots\Middleware\EnsureUserIsEmployee;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->connection('slack')
    ->middleware(EnsureUserIsEmployee::class);
```

例如，要将机器人限制为仅处理私信，可以传入一个丢弃所有其他事件的闭包：

```php
use App\Ai\Agents\SupportAgent;
use Closure;
use Laravel\Converse\Contracts\BotEvent;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->connection('slack')
    ->middleware(function (BotEvent $event, Closure $next) {
        return $event->isDirectMessage() ? $next($event) : null;
    });
```

当 Converse 将回合进行期间到达的消息[批处理](#batched-messages)到下一个回合时，你的中间件会对该批次中的每条消息各运行一次。被中间件丢弃的消息不会纳入该回合，而最新通过中间件的消息将驱动该回合。

中间件也会在[定时](#scheduled-turns)回合和[主动提示](#prompting-agents)回合中运行，这类回合中的用户是匿名的，因此上面的 `EnsureUserIsEmployee` 会将它们丢弃。如果你想放行这些回合，请检查 `$event->isScheduled()`。

<a id="ai-agents" name="ai-agents"></a>
## AI 智能体

任何使用 [Laravel AI SDK](/php/docs/13.x/ai-sdk) 构建的智能体都可以回复机器人的消息。Converse 已将 AI SDK 作为依赖安装，且 `converse:install` 会发布智能体存储对话历史所需的数据库迁移。

<a id="agent-bots" name="agent-bots"></a>
### 智能体机器人

用于回复机器人消息的智能体应当使用 AI SDK 的 [`RemembersConversations`](/php/docs/13.x/ai-sdk#remembering-conversations) Trait，以便在对话历史中保留每个线程此前的消息。带 `--agent` 参数运行 `make:bot` 会生成一个已应用该 Trait 的智能体，你也可以使用 AI SDK 的 `make:agent` 命令生成智能体后自行添加该 Trait：

```shell
php artisan make:bot SupportAgent --agent
```

通过 `Converse::agent` 注册后，该智能体会回复提及、私信以及已订阅线程中的消息，并且 Converse 会在其处理期间显示“正在输入”状态指示。与处理器机器人不同，智能体机器人不会等待正在进行的回合结束：如果在回合进行期间收到新消息，Converse 会中止当前回合，并使用所有等待中的消息开启一个新回合。中止回合不会撤销工具已经执行的操作。

在 Slack、Telegram 和 `converse:chat` 中，智能体机器人不会响应斜杠命令。要处理斜杠命令，请[将智能体与处理器搭配使用](#combining-agents-and-handlers)，并让该处理器实现 `HandlesCommands`。在 `web` 连接上，只有当机器人的处理器实现了 `HandlesCommands` 时，以 `/` 开头的消息才会被视为斜杠命令；否则，它将作为普通消息传递给智能体。

默认情况下，智能体机器人会自动订阅任何有人提及它的线程，因此后续回复无需再次提及。在 `routes/bot.php` 中调用 `unsubscribeFromMentions` 可以要求每条消息都必须提及机器人：

```php
use App\Ai\Agents\SupportAgent;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->connection('slack')
    ->unsubscribeFromMentions();
```

如果需要在运行时动态选择由哪个智能体处理某个回合，可以向 `Converse::agent` 传入一个闭包。Converse 会将当前的 `Thread` 传给该闭包：

```php
use App\Ai\Agents\ConciergeAgent;
use App\Ai\Agents\SupportAgent;
use Laravel\Converse\Facades\Converse;
use Laravel\Converse\Thread;

Converse::agent('support', fn (Thread $thread) => $thread->isDirectMessage()
    ? new ConciergeAgent
    : new SupportAgent
)->connection('slack');
```

你的闭包还可以声明一个 `$message` 参数来接收最新的 `BotEvent`，例如将发送者传递给你的智能体。在定时回合和[主动提示](#prompting-agents)回合中，该用户是匿名的：

```php
use App\Ai\Agents\SupportAgent;
use Laravel\Converse\Contracts\BotEvent;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', fn (BotEvent $message) => new SupportAgent($message->user()))
    ->connection('slack');
```

在 [`web` 连接](#web-chat)上，或使用 `--user` [从终端对话](#chatting-from-the-terminal)时，你的闭包还可以声明一个 `$participant` 参数来接收该对话的所有者。通常这就是你应用中已认证的用户，因此你可以将其传递给智能体及其工具，从而将查询范围限定在用户自己的记录内：

```php
use App\Ai\Agents\Assistant;
use App\Models\User;
use Laravel\Converse\Facades\Converse;

Converse::agent('assistant', fn (?User $participant) => new Assistant($participant))
    ->connection('web');
```

> [!WARNING]
> Web 回合在队列中运行，此时没有已认证的用户，因此 `auth()->user()` 在智能体及其工具内部会返回 `null`。请改为将 `$participant` 传递给你的智能体。对于[访客](#allowing-guests)以及其他连接，除非你使用 `--user` 从终端对话，否则 `$participant` 为 `null`。

<a id="agent-tools" name="agent-tools"></a>
### 智能体工具

Converse 为每个智能体机器人提供了用于与当前线程交互的内置工具。借助这些工具，智能体可以读取线程历史记录、查询用户和频道、下载附件、添加和移除表情回应，以及管理线程订阅。这些工具按功能分组如下：

<div class="overflow-auto">

| 分组 | 工具 | 默认启用 |
| --- | --- | --- |
| `threadContext` | `ListMessages`, `ListUsers`, `GetUser`, `GetChannel`, `DownloadAttachment` | 是 |
| `reactions` | `AddReaction`, `RemoveReaction` | 是 |
| `subscriptions` | `Subscribe`, `Unsubscribe` | 是 |
| `messaging` | `SendMessage`, `EditMessage`, `DeleteMessage`, `UpdateStatus` | 否 |
| `cards` | `SendCard`, `EditCard` | 否 |

</div>

Converse 只会注册当前线程所支持的工具。例如，只有在平台支持[表情回应](#capabilities)时才会注册表情回应工具，而 `ListUsers`、`GetChannel`、`Subscribe` 和 `Unsubscribe` 不会在私信中注册。由于网页对话只有单个用户且没有频道，因此 `web` 连接上的智能体不会接收任何默认工具。

要为某个智能体机器人禁用特定的默认工具，请在 `routes/bot.php` 中调用 `withoutTools`：

```php
use App\Ai\Agents\SupportAgent;
use Laravel\Converse\Ai\Tools\Subscribe;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->connection('slack')
    ->withoutTools([Subscribe::class]);
```

`messaging` 和 `cards` 分组默认处于禁用状态。要启用它们，请在智能体的 `tools` 方法中使用 `Converse::tools()` 返回它们：

```php
use Laravel\Converse\Facades\Converse;

/**
 * Get the tools available to the agent.
 *
 * @return Tool[]
 */
public function tools(): iterable
{
    return [
        ...Converse::tools()->messaging(),
        ...Converse::tools()->cards(),
    ];
}
```

`cards` 工具允许智能体发送带有按钮的交互式[卡片](#cards)。点击其中一个按钮会为该智能体开启一个新回合。如果你想改用自己的 PHP 代码来处理按钮点击，请[将智能体与处理器搭配使用](#combining-agents-and-handlers)，并让该处理器实现 [`HandlesActions`](#handling-button-clicks)。Converse 仍会自动处理工具审批按钮。

在 Slack 上，你还可以在智能体的 `tools` 方法中返回 `SendEphemeralMessage`，以发送仅对发起该回合的用户可见的回复。与上述分组工具不同，`SendEphemeralMessage` 默认[需要审批](#tool-approvals)。如果你希望智能体无需询问即可发送临时消息，请调用 `withoutApproval`：

```php
use Laravel\Converse\Ai\Tools\Slack\SendEphemeralMessage;

/**
 * Get the tools available to the agent.
 *
 * @return Tool[]
 */
public function tools(): iterable
{
    return [
        (new SendEphemeralMessage)->withoutApproval(),
    ];
}
```

你自己的 [AI SDK 工具](/php/docs/13.x/ai-sdk#tools)会与 Converse 的工具一同运行。要根据线程条件性地注册自定义工具，请为该工具添加 `shouldRegister` 方法。Converse 会传入当前的 `Thread`，从[服务容器](/php/docs/13.x/container)注入任何其他带类型提示的依赖，并仅在该方法返回 `true` 时注册该工具：

```php
use Laravel\Converse\Enums\Capability;
use Laravel\Converse\Thread;

/**
 * Determine if the tool should be registered for the given thread.
 */
public function shouldRegister(Thread $thread): bool
{
    return $thread->supports(Capability::EditMessage);
}
```

Converse 仅在机器人回复线程时调用 `shouldRegister`。如果你直接向智能体发起提示（例如 `(new SupportAgent)->prompt('...')`），你的自定义工具始终会被注册，而 `Converse::tools()` 返回的分组则为空，因为它们需要一个活跃的线程。

<a id="using-the-current-thread-in-tools" name="using-the-current-thread-in-tools"></a>
#### 在工具中使用当前线程

你的自定义工具也可以对当前线程执行操作，例如发送卡片。从[服务容器](/php/docs/13.x/container)解析 `Laravel\Converse\ThreadContext` 并调用其 `thread` 方法，当你在机器人外部直接向智能体发起提示时，该方法会返回 `null`：

```php
use App\Models\Order;
use Laravel\Ai\Tools\Request;
use Laravel\Converse\Cards\Card;
use Laravel\Converse\Cards\Text;
use Laravel\Converse\ThreadContext;
use Stringable;

/**
 * Execute the tool.
 */
public function handle(Request $request): Stringable|string
{
    $thread = app(ThreadContext::class)->thread();

    if ($thread === null) {
        return 'This tool may only be used in a chat.';
    }

    $order = Order::findOrFail($request['order_id']);

    $thread->send(
        Card::make("Order #{$order->id}")
            ->withChildren(Text::make("**Total:** {$order->total}"))
            ->withFallback("Order #{$order->id}"),
    );

    return 'The order card was sent.';
}
```
<a id="tool-approvals" name="tool-approvals"></a>
### 工具审批

每当智能体机器人调用[需要审批](/php/docs/13.x/ai-sdk#human-tool-approval)的工具时，Converse 会暂停当前轮次，并发送一张包含 **Approve** 和 **Reject** 按钮的卡片。用户响应后，Converse 会恢复该轮次。你自己编写的需要审批的工具无需额外配置即可自动生效。

> [!NOTE]
> 工具审批要求智能体使用 `RemembersConversations` Trait。

Converse 的内置工具组默认不需要审批。如需为特定工具启用审批，请将其类名传递给工具组的 `requireApproval` 方法：

```php
use Laravel\Converse\Ai\Tools\SendMessage;
use Laravel\Converse\Facades\Converse;

/**
 * Get the tools available to the agent.
 *
 * @return Tool[]
 */
public function tools(): iterable
{
    return [
        ...Converse::tools()->messaging()->requireApproval(SendMessage::class),
    ];
}
```

不带参数调用 `requireApproval` 会为该组中所有支持审批的工具启用审批。`threadContext` 工具和 `UpdateStatus` 永远不需要审批。

只有发送消息启动该轮次的用户才能响应审批请求。在没有特定用户启动轮次的[定时轮次](#scheduled-turns)和[主动提示轮次](#prompting-agents)中，线程内的任何成员都可以响应。

用户可以通过点击按钮或回复单个词（如 `yes`、`approve`、`no` 或 `reject`）来响应。在没有按钮的平台上（例如 [GitHub](#github-platform-differences)），回复文本是唯一的方式。

审批卡片会完整显示该工具的所有参数。如果参数过大导致平台无法显示，Converse 会拒绝运行该工具，并在线程中通知用户该请求过大而无法审查。

在聊天平台上，待处理的审批默认在一小时后过期。如需更改该时长，请在 `config/converse.php` 的 `turns` 数组中添加以秒为单位的 `approval_ttl`：

```php
'turns' => [
    // ...
    'approval_ttl' => 7200,
],
```

在聊天平台上请求和决定审批时，Converse 会分发 `ApprovalRequested` 和 `ApprovalResolved` [事件](/php/docs/13.x/events)。在 `AppServiceProvider` 的 `boot` 方法中注册监听器，即可审计或记录每次审批决定：

```php
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\Log;
use Laravel\Converse\Events\ApprovalResolved;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(function (ApprovalResolved $event) {
        Log::info('Tool approval resolved.', ['approved' => $event->isApproved()]);
    });
}
```

在 `web` 连接上，则由浏览器来渲染和提交审批请求，此时 Converse 会分发 `WebApprovalRequested` 和 `WebApprovalResolved`。要在前端处理审批，请参阅[在浏览器中审批工具](#approving-tools-in-the-browser)。

<a id="scheduled-turns" name="scheduled-turns"></a>
### 定时轮次

智能体机器人可以通过 Laravel 的[任务调度](/php/docs/13.x/scheduling)按计划运行。在 `routes/bot.php` 中，传入提示词和可选的调度名称来调用 `schedule`，调用 `in` 选择目标位置，并链式调用任意[调度器频率方法](/php/docs/13.x/scheduling#schedule-frequency-options)：

```php
use App\Ai\Agents\SupportAgent;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->connection('slack')
    ->schedule('Summarize yesterday and flag anything unusual.', 'daily-summary')
    ->in('slack', '#general')
    ->weekdays()
    ->dailyAt('09:00');
```

可选的第二个参数用于命名该调度任务，以便你通过 `converse:schedule:run` 触发它。由于名称默认使用机器人的名称，当一个机器人定义了多个调度任务时，请为每个调度任务指定唯一的名称。

`in` 方法接受频道 ID 或名称（例如 `#general`），在 Slack 上还接受用户名（例如 `@taylor`）以发送私信。在调用 `connection` 之后，你可以多次链式调用 `in` 来指定多个目标位置。

如果智能体判定没有内容需要报告（例如被要求发布失败的部署，但没有任何部署失败），Converse 不会发送任何消息。当智能体确实发送了消息时，用户可以在该线程中直接回复，无需提及机器人。

调度任务默认使用你应用的时区。在 `.env` 中设置 `CONVERSE_SCHEDULES_TIMEZONE` 可更改所有调度任务的默认时区，或者在单个调度任务上链式调用 `timezone`：

```php
->weekdays()
->dailyAt('09:00')
->timezone('Europe/Lisbon');
```

如需禁用所有定时轮次（例如在本地开发机上），请在 `.env` 中设置 `CONVERSE_SCHEDULES_ENABLED=false`。

使用 `converse:schedule:list` 列出所有已注册的调度任务，或使用 `converse:schedule:run` 立即将一个调度任务分发到队列：

```shell
php artisan converse:schedule:list

php artisan converse:schedule:run support daily-summary
```

> [!NOTE]
> 定时轮次需要同时运行[调度器](/php/docs/13.x/scheduling#running-the-scheduler)和队列工作进程。

<a id="prompting-agents" name="prompting-agents"></a>
### 主动提示智能体

当应用中的某个事件需要触发智能体轮次时（例如在事件监听器或队列任务中发生部署失败），可以从智能体机器人获取线程并调用 `prompt`。与定时轮次一样，主动提示轮次会在你的队列上运行：

```php
use Laravel\Converse\Facades\Converse;

Converse::bot('support')
    ->thread('slack', '#deployments')
    ->prompt("Deployment {$deployment->id} failed. Find out why and tell the team.");
```

传入 `key` 参数可使提示具有幂等性。Converse 会忽略同一线程中具有相同键的后续提示，从而防止重试的任务触发重复的轮次：

```php
->prompt('Summarize the incident.', key: "incident-{$incident->id}");
```

与传入的用户消息不同，主动提示轮次会等待线程中任何正在进行的轮次完成，而不会中断它。与定时轮次一样，如果智能体判定没有内容需要报告，Converse 不会发送任何消息。

<a id="handlers" name="handlers"></a>
## 处理器

处理器机器人使用你自己的 PHP 代码而不是 AI 智能体来回复消息。例如，处理器机器人可以在有人运行 `/deploy` 时触发部署，或在订单需要审核时发送交互式卡片。

<a id="creating-handlers" name="creating-handlers"></a>
### 创建处理器

使用 `make:bot` Artisan 命令在 `app/Bots` 中生成一个新的处理器：

```shell
php artisan make:bot DeployBot
```

Converse 通过[服务容器](/php/docs/13.x/container)解析处理器，因此你可以在构造函数中为任何依赖项添加类型提示。为处理器应接收的每种事件类型实现对应的契约：

```php
<?php

namespace App\Bots;

use Laravel\Converse\BotEvents\Message;
use Laravel\Converse\Contracts\HandlesMentions;

class DeployBot implements HandlesMentions
{
    /**
     * Handle a message that mentions the bot.
     */
    public function handleMention(Message $message): void
    {
        $message->thread()->send('Hello, '.($message->user()->name() ?? 'there').'!');
    }
}
```

Converse 在 `Laravel\Converse\Contracts` 中提供了以下处理器契约，按 Converse 检查它们的顺序列出：

<div class="overflow-auto">

| 契约 | 方法 | 接收内容 |
| --- | --- | --- |
| `HandlesDirectMessages` | `handleDirectMessage` | 直接发送给机器人的消息。 |
| `HandlesSubscribedMessages` | `handleSubscribedMessage` | [已订阅线程](#subscriptions)中的消息。 |
| `HandlesMentions` | `handleMention` | 提及机器人的消息。 |
| `HandlesMessages` | `handleMessage` | 任何其他消息。 |
| `HandlesMessageUpdates` | `handleMessageUpdate` | 已编辑的消息。 |
| `HandlesMessageDeletions` | `handleMessageDeletion` | 已删除的消息。 |
| `HandlesCommands` | `handleCommand` | 斜杠命令。 |
| `HandlesActions` | `handleAction` | 按钮点击和菜单选择。 |
| `HandlesReactions` | `handleReaction` | 表情回应。 |
| `HandlesFallback` | `handleFallback` | 没有其他方法处理的任何事件。 |

</div>

即使一条消息匹配多个契约，Converse 也只会调用此表中第一个匹配的方法，并且始终会忽略由机器人自身触发的事件。

由 `make:bot` 生成的处理器仅实现了 `HandlesMentions`。在[终端聊天](#chatting-from-the-terminal)和 [Web 聊天](#web-chat)中，每条消息都是私信，Converse 会将这些消息路由到 `handleMention`，使生成的处理器开箱即用。

<a id="bot-events" name="bot-events"></a>
### 机器人事件

每个处理器方法都会接收一个来自 `Laravel\Converse\BotEvents` 的事件，例如传递给 `handleMention` 的 `Message` 事件。每个事件都提供了一个 `thread` 方法，返回该事件的 [`Thread`](#threads)：

<div class="overflow-auto">

| 事件 | 方法 |
| --- | --- |
| `Message` | `id`, `text`, `user`, `sentAt`, `isMention`, `isDirectMessage`, `isEdited`, `isScheduled`, `attachments`, `batch`, `others`, `addReaction`, `removeReaction` |
| `Command` | `name`, `text`, `user` |
| `Action` | `actionId`, `value`, `messageId`, `user` |
| `Reaction` | `emoji`, `is`, `isAdded`, `messageId`, `user` |
| `MessageUpdated` | `message` |
| `MessageDeleted` | `messageId`, `deletedAt` |

</div>

事件的 `user` 方法返回一个 `Laravel\Converse\User` 实例，其中包含 `id`、`name`、`username`、`isBot` 和 `isAnonymous` 方法。当平台未提供 `name` 和 `username` 时，它们会返回 `null`；对于访客和定时轮次，`isAnonymous` 会返回 `true`。

在 `Command` 事件上，`name` 返回不带前导斜杠的命令名称：

```php
use App\Jobs\DeployApplication;
use Laravel\Converse\BotEvents\Command;

/**
 * Handle a slash command.
 */
public function handleCommand(Command $command): void
{
    match ($command->name()) {
        'deploy' => DeployApplication::dispatch($command->thread()),
        default => $command->thread()->send("Unknown command [/{$command->name()}]."),
    };
}
```

由于各个平台对表情符号的命名方式不同，请使用 `is` 将回应与 `Emoji` 枚举的枚举项进行比较：

```php
use Laravel\Converse\BotEvents\Reaction;
use Laravel\Converse\Enums\Emoji;

/**
 * Handle an emoji reaction.
 */
public function handleReaction(Reaction $reaction): void
{
    if ($reaction->is(Emoji::ThumbsUp) && $reaction->isAdded()) {
        // ...
    }
}
```

<a id="linking-platform-accounts" name="linking-platform-accounts"></a>
### 关联平台账号

每个平台都会分配各自的用户 ID（例如 Slack 上的 `U0123456789`），因此同一个人在每个平台上都有不同的 ID。Converse 可以将每个平台账号关联到你应用中的某位用户。首先，发布并运行用于存储关联关系的数据库迁移：

```shell
php artisan vendor:publish --tag=converse-account-migrations

php artisan migrate
```

该数据库迁移将应用用户存储在 `morphs` 列中。如果你的用户使用的是 UUID 或 ULID 主键，请在执行迁移前将已发布迁移文件中的该列更改为 `uuidMorphs` 或 `ulidMorphs`。

一旦平台账号完成关联，[机器人事件](#bot-events)的 `account` 方法就会返回拥有该账号的应用用户；如果尚未有人关联该账号，则返回 `null`：

```php
public function handleMessage(Message $message): void
{
    $user = $message->account();

    // ...
}
```

由于智能体机器人闭包可以同时接收 Web 聊天的 [`$participant`](#agent-bots) 和传入的 `$message`，因此只需一个机器人定义即可在所有连接上解析应用用户：

```php
use App\Ai\Agents\SupportAgent;
use App\Models\User;
use Laravel\Converse\BotEvents\Message;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', fn (?User $participant, Message $message) => new SupportAgent(
    $participant ?? $message->account(),
))->connection('web', 'slack', 'telegram');
```

<a id="requiring-linked-accounts" name="requiring-linked-accounts"></a>
#### 要求关联账号

如需仅回复已关联账号的用户，请为你的机器人添加 `RequireLinkedAccount` [中间件](#middleware)：

```php
use Laravel\Converse\Accounts\RequireLinkedAccount;

Converse::agent('support', SupportAgent::class)
    ->connection('slack', 'telegram', 'github')
    ->middleware(RequireLinkedAccount::class);
```

该中间件会丢弃来自未关联账号用户的事件，并向其发送一个关联链接。任何打开该链接的人都将成为该平台账号的所有者，因此该中间件只会在仅发送者本人可见的位置发送链接：在用户发起消息的私信中、作为 Slack 上的临时消息，或通过 Telegram 私信发送。当机器人无法主动向 Telegram 用户发消息时，它会请用户先向机器人发送一条私信。在用户完成关联之前，机器人会持续提供同一个链接。来自其他机器人和 Telegram 频道的事件无法关联，因此中间件会直接丢弃它们而不会发送链接。该中间件不适用于 Web 聊天或终端，在这些场景下由[连接的守卫和访客设置](#web-chat)决定谁可以聊天，且 `account` 方法在那里会返回 `null`。

该链接会在你的应用中打开一个受 `web` 和 `auth` 中间件保护的确认页面。与 [Laravel Fortify](/php/docs/13.x/fortify) 类似，Converse 不自带此页面，因此你应该使用 `linkAccountView` 方法（通常在应用 `AppServiceProvider` 的 `boot` 方法中）告诉 Converse 如何渲染该页面。该闭包会接收一个描述平台账号的 `PendingLink`：

```php
use Laravel\Converse\Accounts\PendingLink;
use Laravel\Converse\Facades\Converse;

Converse::linkAccountView(fn (PendingLink $link) => view('accounts.link', [
    'platform' => $link->platform(),
    'handle' => $link->user()->username() ?? $link->user()->id(),
    'action' => $link->url(),
]));
```

该页面应要求已登录用户进行确认，并向该链接的 `url` 提交一个 `POST` 请求。有人可能会将自己的链接发给其他用户并诱导对方打开，一旦确认，该人的聊天账号就能以该用户的身份行事。因此，页面应当标明平台名称和账号的用户名标识，并提示用户仅在自己确实向机器人请求过该链接时才继续操作。由于显示名称可能被伪造，请显示用户名标识而非显示名称：

```blade
<form method="POST" action="{{ $action }}">
    @csrf

    <p>Connect the {{ $platform }} account <strong>{{ $handle }}</strong> to your account?</p>

    <p>Only continue if you asked the bot for this link yourself.</p>

    <button type="submit">Connect</button>
</form>
```

一旦用户确认，Converse 会关联该账号、分发 `Laravel\Converse\Events\AccountLinked` 事件，并将浏览器重定向到 `/`，同时将连接名称以 `converse.linked` 闪存到 Session 中。随后机器人会告知用户账号已连接，并回复用户在关联前发送的消息，因此用户无需再次发送。你可以在 `config/converse.php` 配置文件的 `accounts` 部分更改重定向路径、保护这些路由的中间件以及链接保持有效的秒数。

在 GitHub 上，所有评论都是公开的，因此机器人会改为发布一个使用 GitHub 登录的链接。登录操作会验证谁拥有该 GitHub 账号，因此陌生人打开该链接时只能关联自己的账号。为此，请将 GitHub App 的 Client ID 和 Client Secret 添加到你的 `.env` 文件中，并将 `https://example.com/converse/accounts/github/callback` 添加为该应用的回调 URL。`converse:setup` 命令在创建应用时会自动为你完成这两项配置。对于已存在的应用，请在 GitHub 上的应用设置中生成 Client Secret 并添加回调 URL；如果你已经发布了 `config/converse.php` 配置文件，请将 `client_id` 和 `client_secret` 选项添加到其 `github` 连接中：

```ini
GITHUB_CLIENT_ID=Iv1.0123456789abcdef
GITHUB_CLIENT_SECRET=your-client-secret
```

GitHub 登录名可能会更改，且新用户之后可能会占用他人放弃的登录名。因此，Converse 通过从每条评论的 Webhook 中读取的数字 ID 来关联每个 GitHub 账号，从而确保关联关系绝不会随着登录名转移给新的所有者。

<a id="linking-accounts-from-your-application" name="linking-accounts-from-your-application"></a>
#### 从应用内关联账号

用户也可以从你的应用内发起关联，例如从设置页面。`linkCode` 方法会为指定用户和连接创建一个短期有效的关联码：

```php
use Laravel\Converse\Facades\Converse;

$code = Converse::linkCode($request->user(), 'telegram');

$code->code(); // link-...
$code->url();  // https://t.me/your_bot?start=link-...
```

当用户在私信中将该关联码发送给你的机器人时，Converse 会将其平台账号关联到你的用户，并回复账号已连接。谁先发送该关联码就会关联到谁，因此你应当只向已登录用户展示它。每个关联码仅可使用一次，且发布在机器人可读的频道或群组中的关联码会立即失效。关联码绝不会转移已经关联到其他用户的平台账号，该用户必须先解除关联。在 Telegram 上，`url` 方法会返回一个链接，用于打开与机器人的聊天并代用户发送该关联码。在 GitHub 上，它会返回使用 GitHub 登录的 URL。在 Slack 上，`url` 返回 `null`，因此你应当展示该关联码，并引导用户在私信中将其发送给你的机器人。

如需自行关联、查询或解除关联账号，请使用 `linkAccount`、`linkedAccount` 和 `unlinkAccount` 方法。每条关联记录都存储为 `Laravel\Converse\Models\LinkedAccount` 模型，因此你可以在 `User` 模型中添加关联关系，以列出或移除用户的关联账号：

```php
use Illuminate\Database\Eloquent\Relations\MorphMany;
use Laravel\Converse\Facades\Converse;
use Laravel\Converse\Models\LinkedAccount;

Converse::linkAccount('slack', 'U0123456789', $user);

Converse::linkedAccount('slack', 'U0123456789'); // App\Models\User

Converse::unlinkAccount('slack', 'U0123456789');

/**
 * Get the user's linked chat accounts.
 */
public function linkedAccounts(): MorphMany
{
    return $this->morphMany(LinkedAccount::class, 'account');
}
```

<a id="subscriptions" name="subscriptions"></a>
### 订阅

当你的处理器需要在某个线程中接收每一条后续消息而无需再次被提及时，请在该线程上调用 `subscribe`。Converse 会将已订阅线程中的后续消息路由到 `handleSubscribedMessage`：

```php
use Laravel\Converse\BotEvents\Message;

/**
 * Handle a message that mentions the bot.
 */
public function handleMention(Message $message): void
{
    $message->thread()->subscribe();
}
```

调用 `unsubscribe` 可停止监听该线程，调用 `isSubscribed` 可检查机器人当前是否处于订阅状态。

<a id="batched-messages" name="batched-messages"></a>
### 批量消息

在处理器机器人处于轮次执行中或正在进行[消息防抖](#debouncing-messages)期间到达的消息会等待到下一轮次，Converse 会将最新的一条消息传递给你的处理器。调用 `batch` 可以按从旧到新的顺序遍历该轮次中的每一条消息：

```php
foreach ($message->batch() as $turnMessage) {
    // ...
}
```

调用 `others` 可获取除最新消息之外的其余消息。
<a id="combining-agents-and-handlers" name="combining-agents-and-handlers"></a>
### 结合使用 Agent 和处理器

有时你可能希望由 AI Agent 处理开放式对话，而由你自己的 PHP 代码处理斜杠命令或按钮点击等特定事件。你可以在 `routes/bot.php` 中为 Agent 机器人调用 `handler` 并传入一个处理器类：

```php
use App\Ai\Agents\SupportAgent;
use App\Bots\SupportBot;
use Laravel\Converse\Facades\Converse;

Converse::agent('support', SupportAgent::class)
    ->handler(SupportBot::class)
    ->connection('slack');
```

你的处理器会接收其所实现的契约所涵盖的所有事件类型。Agent 则会继续接收其余所有提及、私信、已订阅话题和由机器人发起的话题中的消息、按钮点击，以及[定时触发](#scheduled-turns)或[提示词触发](#prompting-agents)的对话轮次。如果你的处理器实现了 `HandlesFallback`，`handleFallback` 只会接收处理器和 Agent 均未认领的事件。

请注意，`HandlesMessages` 会捕获未被其他处理器契约认领的每一条消息，包括提及和私信。如果你的处理器实现了 `HandlesMessages`，那么 Agent 将只响应按钮点击以及定时触发或提示词触发的轮次。

<a id="threads" name="threads"></a>
## 话题

一个 `Laravel\Converse\Thread` 代表平台上的一个对话话题，例如 Slack 的话题或 GitHub 的 Issue。在 AI 工具内部，可以通过[话题上下文](#using-the-current-thread-in-tools)访问当前活跃的话题。

若要在对话轮次之外发布消息（例如从队列任务中），可以在任意机器人上使用 `thread` 方法获取一个话题。传入连接名称、频道 ID 或名称以及可选的话题 ID。如果不传话题 ID，Converse 会直接向频道发送消息，GitHub 不支持此方式：

```php
use Laravel\Converse\Facades\Converse;

$channel = Converse::bot('support')->thread('slack', '#support');

$thread = Converse::bot('support')->thread('slack', '#support', '1712345678.000100');

$issue = Converse::bot('support')->thread('github', 'laravel/converse', '42');
```

`Converse::bot` 会返回任何已注册的机器人，无论是 Agent 机器人还是处理器机器人。与[定时轮次](#scheduled-turns)上的 `in` 方法一样，`thread` 会将诸如 `#support` 的频道名称解析为其平台 ID。

若要在稍后回复某个话题（例如在耗时较长的任务完成时），可以保存该话题的 `connection`、`channel()->id()` 和 `id` 值，之后再将它们传回 `thread`：

```php
$order->update([
    'chat_connection' => $thread->connection(),
    'chat_channel' => $thread->channel()->id(),
    'chat_thread' => $thread->id(),
]);

Converse::bot('support')
    ->thread($order->chat_connection, $order->chat_channel, $order->chat_thread)
    ->send('Your order has shipped.');
```

<a id="sending-messages" name="sending-messages"></a>
### 发送消息

使用字符串、`Markdown` 实例或[卡片](#cards)调用 `send` 方法。它会返回一个 `SentMessage` 实例：

```php
use Laravel\Converse\Markdown;

$thread->send('Deployment complete.');

$thread->send(Markdown::make('**Deployed**. See the [release notes](https://example.com).'));
```

要提及某位用户，可以在 `Markdown` 消息中插值嵌入 `$thread->mention($user)`：

```php
$thread->send(Markdown::make('Reviewed by '.$thread->mention($message->user())));
```

调用 `sendEphemeral` 可以发送一条仅对触发事件的用户可见的临时消息。在不支持临时消息的平台上，Converse 会改为向该用户发送一条私信；而在私信对话中，则会发送一条常规回复。在对话轮次之外调用时，请将接收者作为第二个参数传入：

```php
$message->thread()->sendEphemeral('Only you can see this message.');

$thread->sendEphemeral('Only you can see this message.', $userId);
```

由于 GitHub 既不支持临时消息也不支持私信，因此在 GitHub 上调用 `sendEphemeral` 会抛出 `UnsupportedCapabilityException` 异常。

<a id="editing-deleting-and-reacting" name="editing-deleting-and-reacting"></a>
### 编辑、删除与表情回应

你可以对 `send` 返回的 `SentMessage` 进行编辑、删除以及添加表情回应：

```php
use Laravel\Converse\Enums\Emoji;

$sent = $thread->send('Working on it...');

$sent->edit('All done!');
$sent->addReaction(Emoji::ThumbsUp);
$sent->removeReaction(Emoji::ThumbsUp);
$sent->delete();
```

你也可以在处理器中直接对传入的 `Message` 添加表情回应，例如用于确认你的机器人已收到该消息：

```php
$message->addReaction(Emoji::Eyes);
```

当你只有消息的 ID 时（例如来自 `Action` 或 `Reaction` 事件的 `$action->messageId()`），可以在话题上调用 `edit`、`delete`、`addReaction` 或 `removeReaction`：

```php
$thread->edit($messageId, 'All done!');

$thread->addReaction($messageId, Emoji::ThumbsUp);
```

除了 `Emoji` 枚举值之外，表情回应方法还接受 emoji 字符或简码，例如 `'👀'` 或 `'eyes'`。各个平台都会限制机器人可用的表情回应类型。`ThumbsUp`、`ThumbsDown`、`Heart`、`Party` 和 `Eyes` 在 Slack、Telegram 和 GitHub 上均可通用。

> [!NOTE]
> Telegram 允许你的机器人对每条消息添加一个表情回应，因此添加新的表情回应会替换掉之前的那一个。

<a id="typing-indicators" name="typing-indicators"></a>
### 输入状态指示器

调用 `updateStatus` 可显示平台的输入状态指示器，调用 `clearStatus` 则可将其隐藏。Slack 和 `converse:chat` 还会显示你传入的状态文本，省略时默认为 "is thinking..."。Slack 仅在话题内部显示状态文本，Telegram 会忽略该文本，而在 GitHub 等不支持输入状态指示器的平台上，这两个方法都不会执行任何操作：

```php
$thread->updateStatus('Searching the docs...');

$thread->clearStatus();
```

<a id="thread-metadata" name="thread-metadata"></a>
### 话题元数据

每个话题都可以在你的数据库中持久化存储键值元数据，从而使你的机器人能够在多个对话轮次之间保持状态：

```php
$thread->putMeta('step', 'awaiting-order-number');

$step = $thread->meta('step', 'start');

$thread->forgetMeta('step');
```

当某个键可能尚不存在时，可以将默认值作为第二个参数传给 `meta`。

<a id="message-history" name="message-history"></a>
### 消息历史

调用 `messages` 可从话题中按从新到旧的顺序获取最多 500 条消息。将你已读取的最早一条消息的 ID 作为 `cursor` 传入，即可继续向前翻页。在 Telegram 等没有历史记录 API 的平台上，Converse 会改为返回你的数据库中为该话题存储的消息：

```php
foreach ($thread->messages(limit: 20) as $message) {
    // ...
}

$older = $thread->messages(limit: 20, cursor: $message->id());
```

调用 `users` 可列出话题中的人类参与者（不包括机器人），调用 `attachments` 可列出 Converse 为该话题存储的所有附件。调用 `getUser` 可查询用户的详细信息，在不支持用户查询的平台上会返回 `null`：

```php
$user = $thread->getUser($userId);
```

<a id="channels-and-direct-messages" name="channels-and-direct-messages"></a>
### 频道与私信

如果要在父频道中发布消息而不是在话题内回复，可以调用 `forChannel`，它会返回一个指向该频道本身的 `Thread`。由于每条 GitHub 评论都存在于某个 Issue 或 Pull Request 中，因此 GitHub 上不提供频道话题：

```php
$thread->forChannel()->send('Deployment v2.0 is live.');
```

调用 `channel` 可获取一个带有 `id`、`name`、`memberCount` 和 `isDirectMessage` 方法的 `Channel` 实例。平台未提供的任何字段均为 `null`。

要向某个用户发起私信，请在机器人上调用 `directMessage`：

```php
use Laravel\Converse\Facades\Converse;

Converse::bot('support')
    ->directMessage('slack', $userId)
    ->send('Your export is ready.');
```

在 Telegram 上，你的机器人只能向已经主动与其发起过聊天的用户发送私信。

<a id="capabilities" name="capabilities"></a>
### 平台能力

每个平台支持的功能集各不相同。如果你在不支持相应功能的平台上执行编辑、删除、添加表情回应、发送附件、发送临时消息或打开私信等操作，Converse 会抛出 `UnsupportedCapabilityException` 异常。你可以使用 `supports` 方法和 `Capability` 枚举提前检查支持情况：

```php
use Laravel\Converse\Enums\Capability;

if ($thread->supports(Capability::EditMessage)) {
    $sent->edit('Updated.');
}
```

下表列出了各平台对最常用 `Capability` 枚举值的支持情况：

<div class="overflow-auto">

| 能力 | Slack | Telegram | GitHub |
| --- | --- | --- | --- |
| `EditMessage` | 是 | 是 | 是 |
| `DeleteMessage` | 是 | 是 | 是 |
| `AddReaction` | 是 | 是 | 是 |
| `RemoveReaction` | 是 | 是 | 是 |
| `UpdateStatus` | 是 | 是 | 否 |
| `SendAttachment` | 是 | 是 | 否 |
| `DownloadAttachment` | 是 | 是 | 否 |
| `SendEphemeralMessage` | 是 | 否 | 否 |
| `OpenDirectMessage` | 是 | 是 | 否 |
| `ListMessages` | 是 | 否 | 是 |
| `GetUser` | 是 | 否 | 是 |
| `GetChannel` | 是 | 是 | 是 |

</div>

<a id="cards" name="cards"></a>
## 卡片

卡片是结构化消息，各个驱动会以原生方式进行渲染。Slack 会收到 Block Kit 区块，Telegram 会收到带有内联键盘的格式化文本，而 GitHub 则会收到 GitHub Flavored Markdown。在 `web` 连接上，卡片仅渲染其回退文本，不包含按钮或菜单：

```php
use Laravel\Converse\Cards\Actions;
use Laravel\Converse\Cards\Button;
use Laravel\Converse\Cards\Card;
use Laravel\Converse\Cards\Field;
use Laravel\Converse\Cards\Fields;
use Laravel\Converse\Cards\Text;

$thread->send(
    Card::make('Refund request')
        ->withChildren(
            Text::make('**Order #1042** on the _Pro_ plan'),
            Fields::make(Field::make('Amount', '$49.00')),
            Actions::make(
                Button::make('approve-refund')
                    ->withLabel('Approve')
                    ->withValue('1042')
                    ->primary(),
                Button::make('deny-refund')
                    ->withLabel('Deny')
                    ->withValue('1042')
                    ->danger(),
            ),
        )
        ->withFallback('Refund request for order #1042'),
);
```

Slack 会在通知中显示回退文本，而其他平台则在卡片没有可见内容时使用它。如果你省略了回退文本，Converse 会回退使用卡片的标题。`Laravel\Converse\Cards` 命名空间提供了以下元素：

<div class="overflow-auto">

| 元素 | 说明 |
| --- | --- |
| `Text` | 一段 Markdown 文本区块。 |
| `Image` | 一张带有可选替代文本（alt text）的图片。 |
| `Fields` 和 `Field` | 成对的标签与值。 |
| `Table` | 表头、数据行以及可选的表格标题。 |
| `Section` | 一组元素。 |
| `Divider` | 分隔线。 |
| `Link` | 链接。 |
| `Actions` | 一行控件。 |
| `Button` | 向你的机器人发送动作（action）的按钮。 |
| `LinkButton` | 打开 URL 的按钮。 |
| `Select` 和 `RadioSelect` | 选项菜单。 |

</div>

卡片及其元素都是不可变的。诸如 `withLabel` 和 `primary` 之类的方法会返回一个新实例，因此请使用链式调用或将返回的实例赋值给变量。

当卡片超出平台限制时（例如单个 `Actions` 行中的控件超过 25 个，或单个 `Select` 中的选项超过 100 个），Converse 会抛出 `InvalidCardException` 异常。

<a id="handling-button-clicks" name="handling-button-clicks"></a>
### 处理按钮点击

当用户点击 `Button` 时，只要你的处理器实现了 `HandlesActions`，Converse 就会将一个 `Action` 事件传递给处理器的 `handleAction` 方法。调用 `actionId` 可读取按钮的 ID，调用 `value` 可读取其值。通常情况下，你会在处理完点击后编辑卡片，以防止按钮被再次点击：

```php
use App\Models\Order;
use Laravel\Converse\BotEvents\Action;

/**
 * Handle a button click or menu selection.
 */
public function handleAction(Action $action): void
{
    if ($action->actionId() !== 'approve-refund') {
        return;
    }

    Order::findOrFail($action->value())->refund();

    if ($action->messageId() !== null) {
        $action->thread()->edit($action->messageId(), "Refund for order #{$action->value()} approved.");
    }
}
```

如果要将点击事件转发给另一个应用，而不是在你的机器人中处理，可以调用 `withCallbackUrl` 并传入一个公开的 HTTPS URL。Converse 会通过队列任务发送每次点击请求，而链式调用 `once` 则只会投递第一次点击：

```php
use Laravel\Converse\Cards\Button;

Button::make('approve-refund')
    ->withLabel('Approve')
    ->withCallbackUrl('https://example.com/webhooks/refunds')
    ->once();
```

每次回调请求都会发送一个包含 `type`、`actionId`、`value`、`user`、`threadId`、`messageId` 和 `deliveryId` 的 JSON 请求体。`deliveryId` 的值（也会出现在 `Converse-Delivery` 请求头中）在重试期间保持不变，以便你对投递请求进行去重。

Converse 会将回调按钮缓存 30 天。在 `once` 按钮首次被点击后，或者按钮过期后，点击事件会回退并作为普通的 `Action` 事件发送给你的机器人，因此 `handleAction` 应当忽略非预期的动作 ID。

Converse 会使用 `CONVERSE_CALLBACKS_SIGNING_SECRET` 对每个回调请求进行签名，该环境变量必须设置为一个专用的随机密钥。未设置此密钥时发送回调按钮会抛出 `InvalidActionCallbackException` 异常。如果接收方应用也使用了 Converse，请将 `converse.signed` 中间件附加到该端点。当签名无效、时间戳偏差超过五分钟或随机数（nonce）被重放时，`converse.signed` 会返回 `403` 响应。由于 Converse 不会发送 CSRF Token，请在 `routes/api.php` 中定义该路由，或将其排除在 CSRF 保护之外：

```php
use Illuminate\Support\Facades\Route;

Route::post('/webhooks/refunds', function () {
    // ...
})->middleware('converse.signed');
```

传入一个秒数作为中间件参数，即可收紧或延长时间戳窗口：

```php
->middleware('converse.signed:60');
```

如果接收方应用未使用 Converse，请将共享密钥存储在诸如 `services.converse.signing_secret` 的配置项中，并自行验证 `Converse-Signature`。该请求头的值为 `v1=` 后跟由句点连接的 `Converse-Timestamp`、`Converse-Nonce` 与原始请求体的 HMAC SHA-256 哈希值。请拒绝 `Converse-Timestamp` 过旧的请求：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::post('/webhooks/refunds', function (Request $request) {
    $payload = $request->header('Converse-Timestamp').'.'.$request->header('Converse-Nonce').'.'.$request->getContent();

    $signature = 'v1='.hash_hmac('sha256', $payload, config('services.converse.signing_secret'));

    abort_unless(hash_equals($signature, (string) $request->header('Converse-Signature')), 403);
    abort_unless(abs(time() - (int) $request->header('Converse-Timestamp')) <= 300, 403);

    // ...
});
```

<a id="menus" name="menus"></a>
### 菜单

当用户选择某个选项时，`Select` 和 `RadioSelect` 元素也会发送一个 `Action` 事件。`actionId` 会返回菜单的 ID，`value` 会返回所选选项的值：

```php
use Laravel\Converse\Cards\Actions;
use Laravel\Converse\Cards\Select;

Actions::make(
    Select::make('priority')
        ->withPlaceholder('Choose a priority')
        ->option('High', 'high')
        ->option('Low', 'low'),
);
```

Slack 会将 `Select` 渲染为下拉菜单，将 `RadioSelect` 渲染为单选按钮。Telegram 会将每个选项渲染为一个按钮，而 GitHub 则会将选项渲染为文本。

<a id="link-buttons" name="link-buttons"></a>
### 链接按钮

当按钮需要在用户的浏览器中直接打开一个 URL，而不是向你的机器人发送 `Action` 事件时，请使用 `LinkButton`：

```php
use Laravel\Converse\Cards\LinkButton;

LinkButton::make('View the order', 'https://example.com/orders/1042');
```

<a id="raw-platform-payloads" name="raw-platform-payloads"></a>
### 原始平台负载

当你需要超出 `Card` 所提供范围的特定平台格式时，可以将驱动名称和原始负载传给 `withRaw`。其他平台仍会渲染标准卡片：

```php
use Laravel\Converse\Cards\Card;
use Laravel\Converse\Cards\Text;

Card::make('Release notes')
    ->withChildren(Text::make('Version 2.0 has shipped.'))
    ->withRaw('slack', ['blocks' => [
        ['type' => 'section', 'text' => ['type' => 'mrkdwn', 'text' => '*Version 2.0* has shipped.']],
    ]]);
```

对于 GitHub，请将评论的 Markdown 内容放在原始负载的 `body` 键中：

```php
->withRaw('github', ['body' => "> [!TIP]\n> **Version 2.0** has shipped."]);
```

<a id="attachments" name="attachments"></a>
## 附件

在将消息传递给你的机器人之前，Converse 会下载每个附件文件并将其存储到你配置的附件磁盘上。使用 `$message->attachments()` 读取已存储的文件：

```php
foreach ($message->attachments() as $attachment) {
    $name = $attachment->name();
    $mimeType = $attachment->mimeType();
    $contents = $attachment->contents();

    $attachment->store('exports/'.$name);
}
```

默认情况下，Converse 每条消息最多接收 5 个文件，每个文件最大 10 MB，且仅限于图片、PDF、纯文本和 CSV 文件。Converse 会根据文件内容而非文件名来验证每个文件的 MIME 类型。你可以在 `config/converse.php` 中的 `attachments` 下调整这些限制，其中 `mime_types` 支持诸如 `image/*` 的通配符。相同的限制也适用于 [`web` 连接](#web-chat)上的文件上传，超出这些限制的消息将被拒绝并返回 `422` 响应。

未通过这些检查的文件不会被存储。你可以使用 `unavailableAttachments` 检查被跳过的文件，并通过 `unavailable` 读取每个文件被拒绝的原因：

```php
foreach ($message->unavailableAttachments() as $attachment) {
    $message->thread()->send(
        "I skipped {$attachment->name()}: {$attachment->unavailable()}."
    );
}
```

GitHub 不会向机器人发送附件，因此 `attachments` 在 GitHub 上始终返回一个空集合。

> [!WARNING]
> 由于这些文件由用户上传，Converse 拒绝将它们存储在公开磁盘上。当你的队列工作进程与 Web 服务器运行在不同的服务器上时，请使用 S3 等[对象存储](#database-and-cache)，以便两个进程都能访问这些文件。

要从你的机器人发送文件，请将 `Attachment` 实例和可选的说明文字（caption）传给 `sendAttachment`：

```php
use Laravel\Converse\Attachment;

$thread->sendAttachment(Attachment::fromStorage('reports/summary.pdf'), "This month's summary.");

$thread->sendAttachment(Attachment::fromPath(storage_path('app/exports/orders.csv')));

$thread->sendAttachment(Attachment::fromContents($csv, 'export.csv', 'text/csv'));
```

<a id="web-chat" name="web-chat"></a>
## Web 聊天

Converse 还可以直接在你的应用网页中驱动聊天功能。Web 聊天会将注册在 `web` 连接上的机器人与来自 `@laravel/converse-react` 或 `@laravel/converse-vue` 的 `Chat` 组件配对使用。

在执行 `converse:install` 期间，对 Web 聊天提示回答“是”将为你生成所有脚手架：它会在 `web` 连接上注册 `assistant`，发布 Web 聊天数据库迁移，发布聊天页面及其组件，添加 `/chat` 路由，并提示你安装和构建前端包。

安装器会将聊天页面发布到 `resources/js/pages`，并将其组件发布到 `resources/js/components/converse`，你可以在那里自由自定义它们。除非传入 `--force`，否则重新运行 `converse:install` 绝不会覆盖已发布的文件。
<a id="rendering-the-chat" name="rendering-the-chat"></a>
### 渲染聊天界面

要手动接入 Web 聊天，请先发布并运行 Web 聊天数据库迁移，该迁移会创建用于存储每个 Web 轮次及其事件的数据表：

```shell
php artisan vendor:publish --tag=converse-web-migrations

php artisan migrate
```

接着，在 `routes/bot.php` 中将你的机器人注册到 `web` 连接上：

```php
use App\Ai\Agents\Assistant;
use Laravel\Converse\Facades\Converse;

Converse::agent('assistant', Assistant::class)
    ->connection('web');
```

任何挂载在 `web` 连接上的智能体都必须使用 AI SDK 的 `RemembersConversations` Trait，因为 Converse 会从智能体存储的对话中读取浏览器的消息记录。

处理器机器人同样适用于 `web` 连接。每条 Web 消息都会作为私信到达；如果处理器既未实现 `HandlesDirectMessages` 也未实现 `HandlesMessages`，则会在 `handleMention` 中接收这些消息。

`web` 连接会注册用于发送消息、流式传输事件、下载附件和取消轮次的路由。这些路由会应用 `config/converse.php` 中 `middleware` 下配置的所有中间件，默认为 `['web']`。你的[机器人中间件](#middleware)同样会在 Web 轮次中运行。

接下来，使用 `Converse::chat` 将聊天属性（props）传递给你的 Inertia 页面。这些属性包含已认证用户与该机器人的最新会话线程，以及机器人各个端点的 URL。请使用 `auth` 中间件保护该页面路由，以确保聊天归属于已登录用户。除非你[允许访客](#allowing-guests)，否则在没有已认证用户的情况下调用 `Converse::chat` 会抛出 `AuthenticationException`，且机器人的路由会响应 `401`：

```php
use Illuminate\Support\Facades\Route;
use Inertia\Inertia;
use Laravel\Converse\Facades\Converse;

Route::get('/chat', function () {
    return Inertia::render('Chat', [
        'chat' => Converse::chat('assistant'),
    ]);
})->middleware('auth')->name('chat');
```

为你的前端框架安装对应的前端包：

```shell tab=React
npm install @laravel/converse-react
```

```shell tab=Vue
npm install @laravel/converse-vue
```

最后，使用页面传入的 `chat` 属性渲染 `Chat` 组件。它的 render prop 或插槽（slot）会暴露会话线程的 `messages`、用于用户输入草稿的 `composer` 以及 `isAwaitingContent`。调用 `composer.submit` 会发送并清空草稿，而 `composer.clear` 会直接清空草稿而不发送。当回复已经开始但尚未返回任何内容时，`isAwaitingContent` 会返回 `true`，因此你可以显示一个“Thinking...”指示器：

```tsx tab=React
import { Chat } from "@laravel/converse-react";
import type { ChatPayload } from "@laravel/converse-react";

export default function ChatPage({ chat }: { chat: ChatPayload }) {
    return (
        <Chat chat={chat}>
            {({ messages, composer, isAwaitingContent }) => (
                <>
                    {messages.map((message) => (
                        <div key={message.key}>
                            <strong>{message.role}</strong>
                            <p>{isAwaitingContent(message) ? "Thinking..." : message.content}</p>
                        </div>
                    ))}

                    <form
                        onSubmit={(event) => {
                            event.preventDefault();
                            composer.submit();
                        }}
                    >
                        <input
                            value={composer.draft}
                            onChange={(event) => composer.setDraft(event.target.value)}
                        />

                        <button type="submit">Send</button>
                    </form>
                </>
            )}
        </Chat>
    );
}
```

```vue tab=Vue
<script setup lang="ts">
import { Chat } from "@laravel/converse-vue";
import type { ChatPayload } from "@laravel/converse-vue";

defineProps<{ chat: ChatPayload }>();
</script>

<template>
    <Chat :chat v-slot="{ messages, composer, isAwaitingContent }">
        <div v-for="message in messages" :key="message.key">
            <strong>{{ message.role }}</strong>
            <p>{{ isAwaitingContent(message) ? "Thinking..." : message.content }}</p>
        </div>

        <form @submit.prevent="composer.submit()">
            <input v-model="composer.draft" />

            <button type="submit">Send</button>
        </form>
    </Chat>
</template>
```

每条消息的 `content` 属性保存着完整文本。当一个轮次包含工具调用或推理过程时，可以改为渲染 `message.parts`，以按接收顺序显示每个片段。与 `isAwaitingContent` 不同，`isAwaitingNextPart` 在工具调用完成后、模型准备下一个片段期间也会返回 `true`，因此你可以在各个片段下方继续显示“Thinking...”指示器，直到回复恢复输出。

由 AI 提供商自身运行的工具（例如 `WebSearch` 或 `WebFetch`）每次调用会显示为单个 `provider-tool` 片段。其中 `toolName` 保存工具名称，`state` 会从 `running` 转换到 `complete` 或 `error`，而 `data` 则携带提供商返回的最新详情（例如搜索查询词）。

每条消息的 `citations` 数组会列出所有被引用的来源（每个来源仅列一次）。每个条目提供 `title`、`url` 和 `host`（例如 `laravel.com`），方便你在回复下方展示引用来源。

若要在回复流式输出时将每条新提示词滚动到对话记录顶部，请参阅[滚动对话记录](#scrolling-the-transcript)。

聊天的 `status` 值会追踪当前状态：`ready`、`submitted`、`streaming`、`resuming` 或 `error`。例如，在 `status` 为 `submitted` 或 `streaming` 时显示一条状态提示：

```tsx tab=React
<Chat chat={chat}>
    {({ messages, composer, status }) => (
        <>
            {/* ... */}

            {(status === "submitted" || status === "streaming") && <p>Answering...</p>}
        </>
    )}
</Chat>
```

```vue tab=Vue
<Chat :chat v-slot="{ messages, composer, status }">
    <!-- ... -->

    <p v-if="status === 'submitted' || status === 'streaming'">Answering...</p>
</Chat>
```

由于在轮次进行期间发送的消息会[自动排队](#sending-messages-from-the-browser)，因此机器人回复时无需禁用输入框。

轮次结束后，消息的 `id` 会更新为持久化到数据库中的 ID，而 `key` 始终保持不变。请务必使用 `message.key` 作为渲染消息列表的 key，这样 React 或 Vue 就不会在轮次结束时重新挂载这些消息组件。

Converse 会向浏览器流式传输 Markdown 而非 HTML。在回复流式输出期间，Markdown 内容可能暂时不完整（例如尚未闭合的链接）。将 `message.content` 传给 `renderStreamingMarkdown`，它会对不安全的输入进行转义，并返回可安全用于 React `dangerouslySetInnerHTML` 或 Vue `v-html` 的 HTML：

```tsx tab=React
import { renderStreamingMarkdown } from "@laravel/converse-react";

{messages.map((message) => (
    <div
        key={message.key}
        dangerouslySetInnerHTML={{ __html: renderStreamingMarkdown(message.content) }}
    />
))}
```

```vue tab=Vue
<script setup lang="ts">
import { renderStreamingMarkdown } from "@laravel/converse-vue";
</script>

<template>
    <div
        v-for="message in messages"
        :key="message.key"
        v-html="renderStreamingMarkdown(message.content)"
    />
</template>
```

<a id="scrolling-the-transcript" name="scrolling-the-transcript"></a>
#### 滚动对话记录

与大多数 AI 聊天界面一样，`Chat` 可以将每条新的用户提示词滚动到对话记录顶部并固定在那里，同时在其下方流式输出回复。这样用户就可以从回答的第一行开始阅读，而不必一直追着屏幕底部滚动。

要启用此行为，请将 `composer.container` 作为 `ref` 绑定到可滚动的对话记录元素上，为每个用户消息元素添加 `promptAttribute`，并在对话记录末尾放置一个带有 `composer.spacerStyle` 的空元素。该占位元素会在底部留出足够的空间，使最新的提示词能够滚动到顶部。

由于滚动的是对话记录容器而非整个页面，全屏聊天界面会在一个占满视口的 flex 列布局中，将可滚动容器放置在表单上方。由 `converse:install` 生成的聊天脚手架已经采用了这一布局：

```tsx tab=React
import { promptAttribute } from "@laravel/converse-react";

<div className="flex h-dvh flex-col">
    <div ref={composer.container} className="flex min-h-0 flex-1 flex-col gap-6 overflow-y-auto">
        {messages.map((message) => (
            <div key={message.key} {...(message.role === "user" ? { [promptAttribute]: "" } : {})}>
                {message.content}
            </div>
        ))}

        <div style={composer.spacerStyle} />
    </div>

    <form>{/* ... */}</form>
</div>
```

```vue tab=Vue
<script setup lang="ts">
import { promptAttribute } from "@laravel/converse-vue";
</script>

<template>
    <div class="flex h-dvh flex-col">
        <div :ref="composer.container" class="flex min-h-0 flex-1 flex-col gap-6 overflow-y-auto">
            <div
                v-for="message in messages"
                :key="message.key"
                v-bind="message.role === 'user' ? { [promptAttribute]: '' } : {}"
            >
                {{ message.content }}
            </div>

            <div :style="composer.spacerStyle" />
        </div>

        <form><!-- ... --></form>
    </div>
</template>
```

在包含顶部导航栏（header）的布局（例如 starter kit 的应用布局）中，请将该列的高度设置为填满 header 下方的剩余空间，而不是整个视口。

默认情况下，`Chat` 会将每条新提示词锚定在可滚动容器顶部下方 24 像素处。你可以在可滚动元素上通过 `scroll-padding-top` 修改该偏移量。由于 `Chat` 会在每次出现新提示词时读取该属性，因此该偏移量可以响应响应式断点：

```tsx tab=React
<div ref={composer.container} className="overflow-y-auto scroll-pt-6 md:scroll-pt-12">
```

```vue tab=Vue
<div :ref="composer.container" class="overflow-y-auto scroll-pt-6 md:scroll-pt-12">
```

你也可以向 `Chat` 的 `anchorOffset` 属性传入一个像素数值，这会覆盖对应的 CSS 属性：

```tsx tab=React
<Chat chat={chat} anchorOffset={48}>
```

```vue tab=Vue
<Chat :chat :anchor-offset="48">
```

无论使用 `scroll-padding-top` 还是 `anchorOffset`，消息之间都应保留至少同样大小的间距，以确保上一条消息保持在可视区域之外。上面的 `gap-6` 工具类正好对应默认的 24 像素偏移量。

若要完全禁用提示词锚定功能（例如在紧凑的侧边栏聊天中），请向 `Chat` 的 `anchorPrompts` 属性传入 `false`。

<a id="running-web-turns" name="running-web-turns"></a>
### 运行 Web 轮次

`web` 连接在 `config/converse.php` 中进行配置：

```php
'web' => [
    'driver' => 'web',
    'middleware' => ['web'],
    'guard' => env('CONVERSE_WEB_GUARD'),
    'guests' => env('CONVERSE_WEB_GUESTS', false),
    'transport' => env('CONVERSE_WEB_TRANSPORT', 'stream'),
],
```

默认情况下，Converse 会将每个 Web 轮次分发到你的队列，因此必须运行[队列工作进程](/php/docs/13.x/queues#running-the-queue-worker)。每个轮次最多可运行 `CONVERSE_TURN_TIMEOUT` 秒，除非你在各连接中通过 `run_timeout` 覆盖该值。

> [!WARNING]
> 你的队列连接的 [`retry_after`](/php/docs/13.x/queues#job-expiration) 值必须大于此超时时间。否则，当用户发送消息时，Converse 将抛出异常。

当应用使用 `sync` 队列驱动时，Converse 会在发送 HTTP 响应后再运行轮次，因此无需启动队列工作进程。但这在 `php artisan serve` 下无法工作，因为 PHP 内置服务器无法提前结束响应。在本地开发时，请改用 [Laravel Herd](https://herd.laravel.com)。对于在响应之后运行的轮次，不会强制执行轮次超时限制。

<a id="streaming-and-polling" name="streaming-and-polling"></a>
#### 流式传输与轮询

默认情况下，浏览器会通过服务端推送事件流读取每个轮次的事件，这会在轮次运行期间占用一个 PHP 工作进程。若要避免在长轮次期间占用 PHP 工作进程，可以通过 `CONVERSE_WEB_TRANSPORT` 切换为轮询模式：

```ini
CONVERSE_WEB_TRANSPORT=poll
```

在轮询模式下，浏览器会每 2 秒检查一次新事件（如果连接上配置了 `poll_interval`，则每隔 `poll_interval` 秒检查一次），因此回答会以短块（chunk）形式返回，而不是逐个 token 返回。你也可以在 `routes/bot.php` 中使用 `poll` 或 `stream` 为单个机器人设置传输方式，并可选地传入以秒为单位的间隔时间：

```php
use App\Ai\Agents\Assistant;
use Laravel\Converse\Facades\Converse;

Converse::agent('assistant', Assistant::class)
    ->connection('web')
    ->poll(5);
```

Converse 限制每个用户每分钟最多订阅会话线程流 10 次，以防止单个访客通过反复重开流来占用工作进程。轮询和追赶（catch-up）请求不受此限流限制。要调整此限制，可以在 `AppServiceProvider` 的 `boot` 方法中定义 `converse-stream` [限流器](/php/docs/13.x/routing#rate-limiting)：

```php
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;

RateLimiter::for('converse-stream', function (Request $request) {
    return $request->boolean('follow', true)
        ? Limit::perMinute(5)->by(($request->user()?->id ?: $request->ip()).'|'.$request->route('thread'))
        : Limit::none();
});
```

你的限流器会在每次流请求时运行，因此对于 `follow` 为 `false` 的追赶请求，请返回 `Limit::none()`。

<a id="limiting-turns" name="limiting-turns"></a>
#### 限制轮次

由于每个轮次都可能调用 AI 提供商，Converse 默认限制每个用户在所有会话线程中对单个机器人每分钟最多发起 10 个轮次。又因为[访客](#allowing-guests)可以通过开启新会话来重置其单会话计数器，Converse 还会将共享同一 IP 地址的所有访客限制为对单个机器人每分钟最多 30 个轮次。被拒绝的请求（例如重复请求或在会话线程被锁定时发送的消息）不计入该限制。要自定义此限制，可以在 `AppServiceProvider` 的 `boot` 方法中定义 `converse-send` [限流器](/php/docs/13.x/routing#rate-limiting)：

```php
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;

RateLimiter::for('converse-send', function (Request $request) {
    return Limit::perMinute(30)->by(($request->user()?->id ?: $request->ip()).'|'.$request->route('bot'));
});
```

按用户和机器人作为键（key）进行限流，可以为每个机器人提供独立的配额。如果你的 `web` 连接使用了自定义的 [`guard`](#identifying-web-users)，请从该 guard 中读取用户，例如 `$request->user('admin')`。返回 `Limit::none()` 可禁用轮次限流。由于 Converse 会在轮次生成响应之前检查限流，因此 `converse-send` 不支持 `after` 限流规则。

你也可以同时返回多个限流规则。例如，将用于防止突发流量的每分钟限制与用于控制单用户 AI 支出的每日限制结合起来：

```php
RateLimiter::for('converse-send', function (Request $request) {
    $key = ($request->user()?->id ?: $request->ip()).'|'.$request->route('bot');

    return [
        Limit::perMinute(10)->by($key),
        Limit::perDay(200)->by($key),
    ];
});
```

当用户超出限制时，Converse 会响应 `429`。聊天组件会将 [`errorCode`](#handling-errors) 设置为 `rate_limited`，并在 `error` 中填充需要等待的秒数。`Chat` 会自动将该消息以及在等待期间发送的所有消息重新放入队列，并在冷却结束后自动发送。`waitingUntil` 保存冷却结束时的时间戳（Unix 毫秒数），而 `waitingSeconds` 会每秒递减，方便你展示实时倒计时：

```tsx tab=React
{waitingSeconds !== null && <p>Sending again in {waitingSeconds}s.</p>}
```

```vue tab=Vue
<p v-if="waitingSeconds !== null">Sending again in {{ waitingSeconds }}s.</p>
```

此外，Converse 还会限制每个用户在所有会话线程中对单个机器人最多同时运行 3 个并发轮次；超出该上限时，会响应 `429` 并返回 `concurrent_turn_limit` 错误码。你可以在 `config/converse.php` 中通过 `web` 连接上的 `concurrent_turns` 修改此上限：

```php
'web' => [
    'driver' => 'web',
    // ...
    'concurrent_turns' => 5,
],
```

将 `concurrent_turns` 设为 `0` 可允许不限数量的并发轮次。请不要将 Laravel 的 `throttle` 中间件添加到 `web` 连接的 `middleware` 数组中，因为这会同时对流请求、取消请求和文件下载请求进行限流。

<a id="paginating-messages" name="paginating-messages"></a>
### 消息分页

在 [Inertia](https://inertiajs.com) 应用中，`Converse::chat` 会将最新的 50 条消息作为 Inertia 滚动属性（scroll prop）加载。你可以通过 `perPage` 修改每页数量：

```php
'chat' => Converse::chat('assistant')->perPage(20),
```

若要在用户向上滚动时加载更早的消息，可将 `infiniteScrollProps` 展开并传递给 Inertia 的 `InfiniteScroll` 组件，且仅在其中包裹消息列表：

```tsx tab=React
import { InfiniteScroll } from "@inertiajs/react";

<Chat chat={chat}>
    {({ messages, infiniteScrollProps }) => (
        <InfiniteScroll {...infiniteScrollProps!}>
            {messages.map((message) => (
                <article key={message.key}>{message.content}</article>
            ))}
        </InfiniteScroll>
    )}
</Chat>
```

```vue tab=Vue
<script setup lang="ts">
import { InfiniteScroll } from "@inertiajs/vue3";
</script>

<template>
    <Chat :chat v-slot="{ messages, infiniteScrollProps }">
        <InfiniteScroll v-bind="infiniteScrollProps!">
            <article v-for="message in messages" :key="message.key">
                {{ message.content }}
            </article>
        </InfiniteScroll>
    </Chat>
</template>
```

在非 Inertia 环境下，`infiniteScrollProps` 为 `null`，聊天属性中仅包含最新一页的消息。由于 `Converse::chat` 返回的 `ChatProps` 对象实现了 `Arrayable` 和 `Jsonable`，你也可以将其传递给 Blade 视图，或直接从路由中作为 JSON 返回。

<a id="starting-new-threads" name="starting-new-threads"></a>
### 开启新的会话线程

向 `Converse::chat` 传入 `new: true` 可以开启一个全新的会话线程，而不是恢复用户的最新线程。若要构建一个“New conversation”按钮，可添加一个 POST 路由，将 `new_conversation` 闪存（flash）到 session 中并重定向回聊天页面，然后将该 session 标志转发给 `Converse::chat`：

```php
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use Inertia\Inertia;
use Laravel\Converse\Facades\Converse;

Route::get('/chat', function (Request $request) {
    return Inertia::render('Chat', [
        'chat' => Converse::chat('assistant', new: $request->session()->has('new_conversation')),
    ]);
})->middleware('auth')->name('chat');

Route::post('/chat/new', function () {
    return to_route('chat')->with('new_conversation', true);
})->middleware('auth')->name('chat.new');
```

由于闪存值仅在单次请求期间有效，重定向后只会开启一个新线程。一旦用户在其中发送了消息，重新加载页面便会恢复该新线程。

在 Inertia 页面中，请将该按钮包裹在 Inertia 的 `Form` 组件内，并在提交时重置 `chat.messages`。否则，`InfiniteScroll` 会在同页面访问之间保留滚动状态，从而显示上一个会话线程中的旧消息：

```tsx tab=React
import { Form } from "@inertiajs/react";

<Form action="/chat/new" method="post" options={{ reset: ["chat.messages"] }}>
    <button type="submit">New conversation</button>
</Form>
```

```vue tab=Vue
<script setup lang="ts">
import { Form } from "@inertiajs/vue3";
</script>

<template>
    <Form action="/chat/new" method="post" :options="{ reset: ['chat.messages'] }">
        <button type="submit">New conversation</button>
    </Form>
</template>
```

<a id="sending-messages-from-the-browser" name="sending-messages-from-the-browser"></a>
### 从浏览器发送消息

除了使用 `composer` 之外，你还可以使用聊天组件的 `send` 函数以编程方式发送消息。默认情况下，在轮次运行期间发送的消息会在浏览器中等待，直到该轮次结束。`queued` 会暴露这些待发送消息；由于它们仅存储在浏览器内存中，重新加载页面将会丢弃它们。

可以通过 `Chat` 上的 `queue` 属性来控制轮次进行期间发送消息的行为：

<div class="content-list" markdown="1">

- `queue`：暂存该消息，直到当前轮次结束。这是默认行为。
- `drop`：丢弃该消息。
- `interrupt`：停止当前轮次并发送新消息。

</div>

例如，每当用户发送新消息时中断正在进行的回复：

```tsx tab=React
<Chat chat={chat} queue="interrupt">
```

```vue tab=Vue
<Chat :chat queue="interrupt">
```

当消息被丢弃时，`send` 会解析为 `false`。被中断的轮次会在下一个流式事件处停止，但你的 AI 提供商仍会为已生成的 token 计费。

若要允许用户手动停止回复，可调用 `cancel`。已经流式输出的部分回答仍会保留在屏幕上。

Web 聊天仅在轮次运行期间从服务器读取更新，因此从另一个浏览器标签页或设备发送的消息通常会在下次发送消息或刷新页面时出现。若要更早拉取更新，可以通过 `Chat` 上的 ref 调用 `sync`，例如在收到[事件广播](/php/docs/13.x/broadcasting)时调用：

```tsx tab=React
import { Chat, type ChatPayload, type ChatRef } from "@laravel/converse-react";
import { useRef } from "react";

export default function ChatPage({ chat }: { chat: ChatPayload }) {
    const conversation = useRef<ChatRef>(null);

    function onThreadChanged() {
        conversation.current?.sync();
    }

    return <Chat chat={chat} ref={conversation}>{/* ... */}</Chat>;
}
```

```vue tab=Vue
<script setup lang="ts">
import { Chat, type ChatPayload } from "@laravel/converse-vue";
import { useTemplateRef } from "vue";

defineProps<{ chat: ChatPayload }>();

const conversation = useTemplateRef("conversation");

function onThreadChanged() {
    conversation.value?.sync();
}
</script>

<template>
    <Chat ref="conversation" :chat>
        <!-- ... -->
    </Chat>
</template>
```

Converse 会在轮次开始和完成时分别派发 `WebTurnAccepted` 和 `WebTurnFinished` 事件。这两个事件都会暴露 `thread` 和 `owner`，因此你可以在所有者的私有频道上广播一个轻量级的通知信号而无需发送任何负载，因为 `sync` 会直接从会话线程流中获取新事件：

```php
use App\Models\User;
use Illuminate\Support\Facades\Broadcast;
use Illuminate\Support\Facades\Event;
use Laravel\Converse\Events\WebTurnAccepted;
use Laravel\Converse\Events\WebTurnFinished;

Event::listen(function (WebTurnAccepted|WebTurnFinished $event) {
    $owner = $event->owner();

    if ($owner instanceof User) {
        Broadcast::private("App.Models.User.{$owner->id}")->as('ChatUpdated')->send();
    }
});
```

在你的页面中使用 Laravel Echo 监听 `.ChatUpdated` 并调用 `onThreadChanged`。由于访客调用 `$event->owner()` 会返回 `null`，因此此示例仅向已登录用户进行广播。

在 `WebTurnAccepted` 上，当消息属于全新会话线程中的第一条消息时，`isFirstTurn()` 会返回 `true`，这在你需要刷新侧边栏的对话列表时非常有用。
<a id="sending-files-from-the-browser" name="sending-files-from-the-browser"></a>
### 从浏览器发送文件

消息编辑器可以随消息草稿一起附加文件。当用户选择或粘贴文件时调用 `composer.addFiles`，调用 `composer.removeFile` 移除文件，并读取 `composer.files` 来渲染待发送的附件。提交消息编辑器时，附加的文件会随草稿一并发送：

```tsx tab=React
<form
    onSubmit={(event) => {
        event.preventDefault();
        composer.submit();
    }}
>
    <input
        type="file"
        multiple
        accept={composer.accept}
        onChange={(event) => {
            composer.addFiles(event.target.files ?? []);
            event.target.value = "";
        }}
    />

    {composer.files.map((file, index) => (
        <button
            key={`${file.name}-${index}`}
            type="button"
            onClick={() => composer.removeFile(file)}
        >
            Remove {file.name}
        </button>
    ))}

    <input
        value={composer.draft}
        onChange={(event) => composer.setDraft(event.target.value)}
    />

    <button type="submit">Send</button>
</form>
```

```vue tab=Vue
<script setup lang="ts">
function pickedFiles(event: Event): File[] {
    const input = event.target as HTMLInputElement;
    const files = Array.from(input.files ?? []);

    input.value = "";

    return files;
}
</script>

<template>
    <form @submit.prevent="composer.submit()">
        <input
            type="file"
            multiple
            :accept="composer.accept"
            @change="composer.addFiles(pickedFiles($event))"
        />

        <button
            v-for="(file, index) in composer.files"
            :key="`${file.name}-${index}`"
            type="button"
            @click="composer.removeFile(file)"
        >
            Remove {{ file.name }}
        </button>

        <input v-model="composer.draft" />

        <button type="submit">Send</button>
    </form>
</template>
```

每次选择后清空文件输入框，可以让用户再次选择同一个文件。

`composer.accept` 为文件输入框的 `accept` 属性提供了允许的 MIME 类型。消息编辑器还会在添加文件时根据你的[附件限制](#attachments)进行校验，从而在上传前拦截无效文件，并在 `composer.rejectedFiles` 中列出被拒绝的文件及其原因：

```tsx tab=React
{composer.rejectedFiles.map(({ file, reason }, index) => (
    <p key={`${file.name}-${index}`}>
        {file.name}: {reason}
    </p>
))}
```

```vue tab=Vue
<p
    v-for="({ file, reason }, index) in composer.rejectedFiles"
    :key="`${file.name}-${index}`"
>
    {{ file.name }}: {{ reason }}
</p>
```

由于浏览器仅根据文件名推断 MIME 类型，因此消息编辑器会允许文本文件以及未报告 MIME 类型的文件传递给服务器，并由 Converse 在服务器端检查文件内容。

你也可以将文件直接传递给 `send`，并且消息可以只包含文件而不包含文本：

```ts
send("Here is the receipt.", { files: [file] });
```

附加的文件会作为 `file` 部分立即显示在用户的消息上。对于新发送的文件，其 `url` 属性保存的是浏览器对象 URL；对于已存储的文件，则保存签名下载 URL。签名 URL 仅对会话线程的所有者可访问，默认在一天后过期，或者在 `config/converse.php` 的 `attachments` 数组中由 `url_ttl` 指定的秒数后过期。浏览器会内联显示图片、音频和视频，而其他文件类型则会触发下载。

Converse 会将浏览器上传的文件与[来自其他平台的附件](#attachments)一起保存到你的附件磁盘中。处理器通过 `$message->attachments()` 读取它们，而[智能体](#ai-agents)会将其作为提示词附件接收。由于队列工作进程负责写入每个文件，而 Web 服务器负责将其返回给浏览器，因此当它们运行在不同服务器上时，请配置诸如 S3 之类的[对象存储](#database-and-cache)。

服务器端同样会强制执行你的[附件限制](#attachments)，并以 `422` 响应拒绝无效的上传。`validationErrors` 会在 `files.0`、`files.1` 等键下按文件列出错误，并在 `files` 键下整批列出整体上传错误（例如超出文件数量限制）。由于只有常规消息才能携带文件，因此向[审批响应](#approving-tools-in-the-browser)或斜杠命令附加文件同样会校验失败并返回 `422` 响应。

浏览器会以 multipart 请求的形式提交带有文件的消息。PHP 会丢弃大于 `upload_max_filesize` 的文件，而 PHP 的 `post_max_size` 以及 Web 服务器的请求体限制（例如 Nginx 的 `client_max_body_size`）则会以 `413` 拒绝过大的请求。请确保这些服务器限制至少不小于你在 `config/converse.php` 中允许的最大文件和消息大小。

<a id="approving-tools-in-the-browser" name="approving-tools-in-the-browser"></a>
### 在浏览器中审批工具

当智能体因等待[工具审批](#tool-approvals)而暂停时，其消息状态会变为 `awaiting_approval`，且 `message.approvals` 会列出所有等待中的工具调用。在该消息上渲染待审批项，并将**批准**和**拒绝**按钮分别绑定到 `approve` 和 `reject`：

```tsx tab=React
<Chat chat={chat}>
    {({ messages, can, approve, reject, streaming }) =>
        messages.map((message) => (
            <article key={message.key}>
                <p>{message.content}</p>

                {can.approve &&
                    message.approvals.map((approval) => (
                        <div key={approval.id}>
                            <p>{approval.tool}</p>
                            {approval.reason && <p>{approval.reason}</p>}

                            <button disabled={streaming} onClick={() => approve(approval.id)}>
                                Approve
                            </button>

                            <button disabled={streaming} onClick={() => reject(approval.id)}>
                                Reject
                            </button>
                        </div>
                    ))}
            </article>
        ))
    }
</Chat>
```

```vue tab=Vue
<Chat :chat v-slot="{ messages, can, approve, reject, streaming }">
    <article v-for="message in messages" :key="message.key">
        <p>{{ message.content }}</p>

        <template v-if="can.approve">
            <div v-for="approval in message.approvals" :key="approval.id">
                <p>{{ approval.tool }}</p>
                <p v-if="approval.reason">{{ approval.reason }}</p>

                <button :disabled="streaming" @click="approve(approval.id)">Approve</button>
                <button :disabled="streaming" @click="reject(approval.id)">Reject</button>
            </div>
        </template>
    </article>
</Chat>
```

由于处理器机器人永远不会因工具审批而暂停，因此对于处理器机器人，`can.approve` 为 `false`。

聊天的 `pendingApprovals` 值还会暴露最新一条等待中消息上的审批项，因此你可以在对话记录之外渲染审批提示，例如放在消息表单上方。

当一轮对话同时在多个工具调用处暂停时，`approve` 和 `reject` 会按审批 ID 为键将每个决定收集到 `decisions` 中，并在所有工具调用都有答复后一并发送所有决定。可以使用 `decisions` 来显示用户已经答复了哪些项目：

```tsx tab=React
{decisions[approval.id] && <p>Waiting for the other approvals...</p>}
```

```vue tab=Vue
<p v-if="decisions[approval.id]">Waiting for the other approvals...</p>
```

若要在单次调用中提交所有决定，请向 `respond` 传入一个以审批 ID 为键的映射：

```ts
await respond({
    "call-1": { action: "approve" },
    "call-2": { action: "reject" },
});
```

当 Web 轮次因等待审批而暂停时，Converse 会派发 `WebApprovalRequested` 事件；当浏览器提交其决定时，则会派发 `WebApprovalResolved` 事件。这两个事件都暴露了 `thread` 和 `approvals`，并且 `WebApprovalResolved` 还提供了 `decisionFor` 用于检查特定审批的决定。

<a id="reacting-to-the-chat" name="reacting-to-the-chat"></a>
### 响应聊天

`Chat` 上的 `onToolResult` 回调会在工具调用返回结果时立即触发。当智能体的工具修改了应用数据时，可使用 `onToolResult` 刷新受影响的 Inertia 属性：

```tsx tab=React
<Chat chat={chat} onToolResult={() => router.reload({ only: ["todos"] })}>
```

```vue tab=Vue
<Chat :chat :on-tool-result="() => router.reload({ only: ['todos'] })">
```

该回调会接收包含 `toolName`、`input`、`output`、`errorText` 和 `state` 的工具调用部分，其中 `state` 的值为 `complete`、`error` 或 `denied`。对于需要[审批](#approving-tools-in-the-browser)的工具，`onToolResult` 会在用户完成审批后运行。

`onFinish` 回调会在每轮对话结束时接收机器人的消息。由于因等待审批而暂停也会结束当前轮次，因此 `message.status` 可能会是 `awaiting_approval`：

```tsx tab=React
<Chat chat={chat} onFinish={(message) => console.log(message.content)}>
```

```vue tab=Vue
<Chat :chat :on-finish="(message) => console.log(message.content)">
```

当聊天读取到从其他标签页或设备发送的轮次时（例如调用 [`sync`](#sending-messages-from-the-browser) 之后），这两个回调也会触发。如果某个标签页在这些事件被[修剪](#pruning-threads)后重新连接，聊天会从已存储的对话记录中追赶进度，而不会调用这两个回调。

对于更底层的集成，`onEvent` 会在每个原始 AG-UI 事件流式传入时接收它们。

<a id="handling-errors" name="handling-errors"></a>
### 处理错误

当请求失败时，用户的消息会保留在屏幕上，且 `error` 会保存错误信息。调用 `retry` 可重新发送失败的请求，调用 `clearError` 可清除错误提示。由于处理器机器人不会重放失败的轮次，因此在渲染重试按钮之前请检查 `can.retry`：

```tsx tab=React
<Chat chat={chat}>
    {({ messages, composer, error, can, retry, clearError }) => (
        <>
            {/* ... */}

            {error && (
                <div>
                    <p>{error}</p>

                    {can.retry && <button onClick={() => retry()}>Retry</button>}

                    <button onClick={() => clearError()}>Dismiss</button>
                </div>
            )}
        </>
    )}
</Chat>
```

```vue tab=Vue
<Chat :chat v-slot="{ messages, composer, error, can, retry, clearError }">
    <!-- ... -->

    <div v-if="error">
        <p>{{ error }}</p>

        <button v-if="can.retry" @click="retry()">Retry</button>

        <button @click="clearError()">Dismiss</button>
    </div>
</Chat>
```

除 `error` 外，`errorCode` 还提供了机器可读的错误码，例如当用户答复一个不再处于待处理状态的审批时，会返回 `approval_mismatch`。当服务器以 `422` 拒绝请求时（例如上传超出了你的[附件限制](#attachments)），`validationErrors` 会按字段名保存错误信息。调用 `clearError` 会重置这三个值。

若要在请求失败时执行副作用操作，请向 `Chat` 传入 `onError` 回调：

```tsx tab=React
<Chat chat={chat} onError={(error) => console.error(error)}>
```

```vue tab=Vue
<Chat :chat :on-error="(error) => console.error(error)">
```

<a id="identifying-web-users" name="identifying-web-users"></a>
### 识别 Web 用户

默认情况下，Converse 会将每个 Web 聊天与登录到应用默认认证守卫的用户关联起来。若要使用其他守卫（例如管理后台守卫），请在 `config/converse.php` 中为 `web` 连接设置 `guard`，并使用匹配的中间件（如 `auth:admin`）来保护你的聊天页面路由：

```php
'guard' => 'admin',
```

如果 Web 聊天需要限定在 `User` 模型以外的对象上（例如 `TeamMember`），请在 `AppServiceProvider` 的 `boot` 方法中使用 `Converse::resolveUsersUsing` 注册一个闭包。该闭包会接收传入的 `Request` 和 Web 连接的名称：

```php
use App\Models\TeamMember;
use Illuminate\Http\Request;
use Laravel\Converse\Facades\Converse;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Converse::resolveUsersUsing(function (Request $request, string $connection): ?TeamMember {
        return $request->user()?->currentTeamMember;
    });
}
```

你的解析器必须返回一个 Eloquent 模型或带有 `id` 属性的对象，并且应仅返回当前请求有权以其身份进行聊天的参与者。一旦注册了解析器，Converse 就会忽略该连接的 `guard` 选项，因此请在闭包内部从你所需的守卫读取用户，例如 `$request->user('admin')`。

当使用 `--user` 进行[终端聊天](#chatting-from-the-terminal)时，你的解析器也会运行。在这种情况下，Converse 会传入终端连接名称，以及一个其 `user` 方法返回从该守卫加载的用户的请求对象。

在 `web` 连接上，每个机器人事件的 `user` 方法都会返回一个根据所解析模型的主键和 `name` 属性构建的 `Laravel\Converse\User` 实例。若要自定义这些字段，请在你的 `User` 模型或解析器返回的模型上定义 `toConverseUser` 方法：

```php
use Laravel\Converse\User as ConverseUser;

/**
 * Get the Converse representation of the user.
 */
public function toConverseUser(): ConverseUser
{
    return new ConverseUser(
        id: (string) $this->getKey(),
        name: $this->name,
        username: $this->email,
    );
}
```

<a id="allowing-guests" name="allowing-guests"></a>
### 允许访客

默认情况下，Converse 会拦截来自未登录访客的 Web 聊天请求。若要在 `web` 连接上允许访客，请在 `config/converse.php` 中将 `guests` 设置为 `true`，或在 `.env` 中设置 `CONVERSE_WEB_GUESTS=true`：

```php
'guests' => true,
```

由于访客聊天会为任意访问者运行你的智能体，Converse 会自动应用 [`converse-send` 限流器](#limiting-turns)，限制为每个会话每分钟 10 轮以及每个 IP 地址每分钟 30 轮。你可以在 `converse-send` 中收紧这些限制，或调低该连接上的 `concurrent_turns`。

请从你的聊天页面路由中移除 `auth` 和 `verified` 中间件，以便访客能够加载该页面。Converse 会将每位访客的会话线程限定在其 Session 范围内，且每个机器人事件的 `user` 方法都会返回一个匿名用户。

若只想为单个机器人允许访客而不开放整个连接，请在 `routes/bot.php` 中调用 `allowGuests`。此设置优先于连接配置中的 `guests` 选项：

```php
use App\Ai\Agents\SalesAgent;
use Laravel\Converse\Facades\Converse;

Converse::agent('sales', SalesAgent::class)
    ->connection('web')
    ->allowGuests();
```

即使连接允许访客，也可以传入 `false` 来禁止访客访问特定的机器人：

```php
use App\Ai\Agents\BillingAgent;
use Laravel\Converse\Facades\Converse;

Converse::agent('billing', BillingAgent::class)
    ->connection('web')
    ->allowGuests(false);
```

由于每个 Web 连接都会注册独立的路由和选项，你还可以定义一个专用的 `guest` 连接并设置更严格的限制（例如更少的并发轮次），同时让已登录用户继续使用 `web` 连接：

```php
'guest' => [
    'driver' => 'web',
    'middleware' => ['web'],
    'guests' => true,
    'concurrent_turns' => 1,
],
```

在 `routes/bot.php` 中同时为这两个连接注册你的机器人，并在公开页面中将 `connection: 'guest'` 传递给 `Converse::chat`：

```php
Converse::agent('sales', SalesAgent::class)
    ->connection('web', 'guest');
```

```php
'chat' => Converse::chat('sales', connection: 'guest'),
```

<a id="building-your-own-chat" name="building-your-own-chat"></a>
### 自行构建聊天界面

`Chat` 组件是渲染 Web 聊天的推荐方式。在底层，它在 React 中封装了 `useChat` Hook，在 Vue 中封装了组合式函数（composable），它们在不渲染任何 HTML 标记的情况下暴露了相同的聊天状态和操作。当你想完全控制组件结构并自行连接消息编辑器和[对话记录滚动](#scrolling-the-transcript)时，可以直接调用 `useChat`：

```tsx tab=React
import { useChat, type ChatPayload } from "@laravel/converse-react";

export default function ChatPage({ chat }: { chat: ChatPayload }) {
    const { messages, send, status } = useChat(chat);

    // ...
}
```

```vue tab=Vue
<script setup lang="ts">
import { useChat, type ChatPayload } from "@laravel/converse-vue";

const props = defineProps<{ chat: ChatPayload }>();

const { messages, send, status } = useChat(() => props.chat);
</script>
```

在 Vue 中，请将聊天载荷作为 getter 传入，以便部分 Inertia 重新加载和较早的消息分页能够响应式地更新对话记录。要了解 `useChat` 接受的所有选项，请查阅 [React 包 README](https://github.com/laravel/converse/tree/1.x/packages/react#readme) 或 [Vue 包 README](https://github.com/laravel/converse/tree/1.x/packages/vue#readme)。

<a id="custom-drivers" name="custom-drivers"></a>
## 自定义驱动

要集成其他聊天平台，请在 `AppServiceProvider` 的 `boot` 方法中使用 `Converse::extend` 注册自定义驱动：

```php
use App\Bots\Drivers\DiscordDriver;
use Laravel\Converse\Facades\Converse;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Converse::extend('discord', fn ($app, array $config) => new DiscordDriver($config));
}
```

然后在 `config/converse.php` 中配置一个使用该驱动的连接：

```php
'connections' => [
    'discord' => [
        'driver' => 'discord',
        'bot_token' => env('DISCORD_BOT_TOKEN'),
    ],
],
```

继承 `Laravel\Converse\Drivers\Driver` 并实现 `events`（用于将传入的 Webhook 载荷转换为机器人事件）和 `sendMessage`。若要接收 Webhook，还需实现 `ReceivesWebhooks` 接口并在 `verify` 方法中验证请求的真实性：

```php
<?php

namespace App\Bots\Drivers;

use Illuminate\Http\Request;
use Laravel\Converse\Cards\Card;
use Laravel\Converse\Contracts\Drivers\ReceivesWebhooks;
use Laravel\Converse\Drivers\Driver;
use Laravel\Converse\Markdown;
use Laravel\Converse\SentMessage;
use Laravel\Converse\Thread;

class DiscordDriver extends Driver implements ReceivesWebhooks
{
    /**
     * Determine if the incoming webhook is authentic.
     */
    public function verify(Request $request): bool
    {
        // ...
    }

    /**
     * Convert the webhook payload into bot events.
     */
    public function events(array $payload): iterable
    {
        // ...
    }

    /**
     * Send a message to the given thread.
     */
    public function sendMessage(Thread $thread, Card|Markdown|string $content): SentMessage
    {
        // ...
    }
}
```

驱动的连接配置可通过 `$this->config` 访问。

在 `events` 中，为每条传入的消息 yield 一个机器人事件。使用 `withId` 附加平台的消息 ID，使用 `withEventId` 附加事件 ID，以便 Converse 能够对重复的 Webhook 进行去重；对于机器人自身发送的消息，请在 `User` 上传入 `isSelf: true`，以便 Converse 忽略它们：

```php
use DateTimeImmutable;
use Laravel\Converse\BotEvents\Message;
use Laravel\Converse\Thread;
use Laravel\Converse\User;

/**
 * Convert the webhook payload into bot events.
 */
public function events(array $payload): iterable
{
    $author = $payload['author'];

    yield Message::make(
        new Thread($this->connection(), $payload['channel_id']),
        $payload['content'],
        new User($author['id'], name: $author['username'], isSelf: $author['id'] === $this->config['bot_id']),
        new DateTimeImmutable($payload['timestamp']),
    )->withId($payload['id'])->withEventId($payload['event_id']);
}
```

为你的平台所支持的每项功能实现 `Laravel\Converse\Contracts\Drivers` 下对应的接口。每个接口都会启用其匹配的[能力](#capabilities)，例如 `SupportsEditMessages` 会启用 `Capability::EditMessage`。另外还有两个接口用于自定义 Webhook 和智能体行为：

<div class="content-list" markdown="1">

- `SupportsCreateInlineResponses`：对于需要立即响应的 Webhook（例如平台验证质询），从 `createInlineResponse` 返回一个即时的 HTTP 响应。
- `SuppliesAgentHistory`：告知 Converse 智能体已经从其他地方（例如已存储的对话中）获取了消息历史记录，从而使 Converse 不再注册 `ListMessages` 工具。

</div>

你还可以实现 `ProvidesSetup` 接口，以便 `php artisan converse:setup` 能够以交互方式配置你的平台。其 `setup` 方法会接收一个 `Laravel\Converse\Setup` 辅助类，并可以使用 [Laravel Prompts](/php/docs/13.x/prompts) 来收集凭据：

```php
use Laravel\Converse\Setup;

use function Laravel\Prompts\password;

/**
 * Connect the platform to the bot.
 */
public function setup(Setup $setup): void
{
    $token = password('Bot token', required: true);

    $setup->writeEnvironment([
        'bot_token' => $token,
        'webhook_secret' => $setup->webhookSecret(),
    ]);

    // Register $setup->webhookUrl() with the platform using $token...
}
```

`$setup->webhookUrl()` 会提示输入应用的公开 URL 并返回机器人的 Webhook URL。`$setup->webhookSecret()` 会返回已配置的密钥或生成一个新的随机密钥。`$setup->writeEnvironment()` 会使用连接名和键名（例如 `DISCORD_BOT_TOKEN`）将每个已更改的值写入 `.env` 并更新运行时配置数组，不过当前驱动实例仍会保留其原有的 `$this->config`。

<a id="pruning-threads" name="pruning-threads"></a>
## 修剪会话线程

Converse 会将会话线程和 Web 聊天事件保留 `CONVERSE_STORAGE_RETENTION` 天，默认为 60 天。任何没有活跃订阅且超过该天数没有活动的会话线程，都会连同其消息和已存储的附件一起被纳入修剪范围。Converse 不会修剪由 AI SDK 单独存储的对话。

`Thread` 和 `ThreadEvent` 都是[可修剪的 Eloquent 模型](/php/docs/13.x/eloquent#pruning-models)。由于 `model:prune` 只会发现 `app/Models` 目录下的模型，因此在 `routes/console.php` 中调度修剪任务时，请显式传入 Converse 的模型。如果你的应用未使用 [Web 聊天](#web-chat)，则只需传入 `Thread::class`：

```php
use Illuminate\Support\Facades\Schedule;
use Laravel\Converse\Models\Thread;
use Laravel\Converse\Models\ThreadEvent;

Schedule::command('model:prune', [
    '--model' => [ThreadEvent::class, Thread::class],
])->daily();
```
<a id="testing" name="testing"></a>
## 测试

在你的测试套件中，你不会希望机器人去请求真实的 Slack 或 Telegram API。调用 `Converse::fake()` 将发出的消息捕获到内存中，使用 `Converse::incoming()` 分发传入事件，并针对该模拟对象进行断言。

由于 Converse 会将传入消息持久化到你的数据库中并在队列上运行对话轮次，请在测试中使用 `RefreshDatabase` 和 `sync` 队列驱动：

```php tab=Pest
use Laravel\Converse\BotEvents\Message;
use Laravel\Converse\Facades\Converse;
use Laravel\Converse\Thread;
use Laravel\Converse\User;

test('the bot replies to a mention', function () {
    $fake = Converse::fake();

    Converse::incoming('deploy', Message::make(
        new Thread('slack', 'C0123456789'),
        'Hello @deploy',
        new User('U0000001', name: 'Jane'),
        now()->toDateTimeImmutable(),
    )->withMention());

    $fake->assertSent('Hello, Jane!');
});
```

```php tab=PHPUnit
use Laravel\Converse\BotEvents\Message;
use Laravel\Converse\Facades\Converse;
use Laravel\Converse\Thread;
use Laravel\Converse\User;

public function test_the_bot_replies_to_a_mention(): void
{
    $fake = Converse::fake();

    Converse::incoming('deploy', Message::make(
        new Thread('slack', 'C0123456789'),
        'Hello @deploy',
        new User('U0000001', name: 'Jane'),
        now()->toDateTimeImmutable(),
    )->withMention());

    $fake->assertSent('Hello, Jane!');
}
```

该机器人必须已在该事件的连接上注册。字符串断言会匹配任何包含给定文本的已记录消息，卡片会匹配其回退文本，附件在有说明文字时匹配其说明文字、没有说明文字时匹配其文件名，而临时消息则作为已发送消息被记录。该模拟对象提供了以下断言方法：

```php
use Laravel\Converse\Enums\Emoji;

// Assert a message was sent...
$fake->assertSent('Hello, Jane!');
$fake->assertSentCount(1);
$fake->assertNothingSent();

// Assert a message was edited or deleted...
$fake->assertEdited('approved');
$fake->assertDeleted();

// Assert a reaction was added or removed...
$fake->assertReactionAdded(Emoji::Eyes);
$fake->assertReactionRemoved(Emoji::Eyes);

// Assert an attachment or a direct message was sent...
$fake->assertAttachmentSent();
$fake->assertDirectMessageSent('slack', 'U0000001');

// Assert a typing indicator status was shown...
$fake->assertStatus('Searching the docs...');

// Assert a tool approval was requested or resolved...
$fake->assertApprovalRequested();
$fake->assertApprovalRequested('SendMessage');
$fake->assertApprovalResolved(approved: true);
```

大多数断言方法还提供对应的反向断言，包括 `assertNotSent`、`assertNotEdited`、`assertNotDeleted`、`assertReactionNotAdded`、`assertAttachmentNotSent` 和 `assertNoApprovalRequested`。

如需更精细的断言，可以将一个闭包传递给 `assertSent`、`assertNotSent`、`assertEdited`、`assertNotEdited`、`assertAttachmentSent`、`assertAttachmentNotSent` 或 `assertDirectMessageSent`。该闭包会接收消息内容（可能是字符串、`Markdown` 或 `Card`）以及目标 `Thread`：

```php
use Laravel\Converse\Cards\Card;
use Laravel\Converse\Thread;

$fake->assertSent(function (mixed $content, Thread $thread) {
    return $content instanceof Card && $thread->channel()->id() === 'C0123456789';
});
```

要在不调用 AI 提供商的情况下测试代理机器人，请在发送事件之前先[模拟代理](/php/docs/13.x/ai-sdk#testing-agents)：

```php
use App\Ai\Agents\SupportAgent;
use Laravel\Converse\BotEvents\Message;
use Laravel\Converse\Facades\Converse;
use Laravel\Converse\Thread;
use Laravel\Converse\User;

SupportAgent::fake(['Hello, Jane!']);

$fake = Converse::fake();

Converse::incoming('support', Message::make(
    new Thread('slack', 'C0123456789'),
    'Hello @support',
    new User('U0000001', name: 'Jane'),
    now()->toDateTimeImmutable(),
)->withMention());

$fake->assertSent('Hello, Jane!');
```

要测试按钮点击，请向一个其处理器实现了 `HandlesActions` 的机器人发送 `Action` 事件，例如[组合代理与处理器示例](#combining-agents-and-handlers)中的 `SupportBot`：

```php
use Laravel\Converse\BotEvents\Action;
use Laravel\Converse\Facades\Converse;
use Laravel\Converse\Thread;
use Laravel\Converse\User;

Converse::incoming('support', new Action(
    new Thread('slack', 'C0123456789'),
    'approve-refund',
    new User('U0000001', name: 'Jane'),
    value: '1042',
    messageId: '1712345678.000100',
));

$fake->assertEdited('approved');
```

当代理的工具需要查找用户或下载附件时，可以使用 `withUsers` 和 `withAttachmentContents` 为模拟对象预置数据。`withUsers` 和 `withChannels` 还会提供由[定时轮次](#scheduled-turns)解析的 `@user` 和 `#channel` 目标：

```php
use Laravel\Converse\Channel;
use Laravel\Converse\Facades\Converse;
use Laravel\Converse\User;

$fake = Converse::fake()
    ->withUsers(new User('U0000001', name: 'Jane', username: 'jane'))
    ->withChannels(new Channel('C0123456789', '#support'))
    ->withAttachmentContents('F0000001', 'Invoice contents');
```

<a id="testing-web-chats" name="testing-web-chats"></a>
### 测试 Web 聊天

由于 [Web 聊天](#web-chat) 通过 HTTP 接收消息，因此可以以已认证用户的身份向机器人的 `web` 路由发送 POST 请求，并从 `Converse::chat` 读取生成的消息来进行测试：

```php tab=Pest
use App\Ai\Agents\Assistant;
use App\Models\User;
use Laravel\Converse\Facades\Converse;

test('the assistant answers in the web chat', function () {
    Assistant::fake(['Hello, Jane!']);

    $this->actingAs(User::factory()->create());

    $this->postJson('/converse/assistant/web', [
        'messages' => [['id' => 'message-1', 'role' => 'user', 'content' => 'Hello']],
    ])->assertAccepted();

    $messages = collect(Converse::chat('assistant')->toArray()['messages']);

    expect($messages->firstWhere('role', 'assistant')['content'])->toBe('Hello, Jane!');
});
```

```php tab=PHPUnit
use App\Ai\Agents\Assistant;
use App\Models\User;
use Laravel\Converse\Facades\Converse;

public function test_the_assistant_answers_in_the_web_chat(): void
{
    Assistant::fake(['Hello, Jane!']);

    $this->actingAs(User::factory()->create());

    $this->postJson('/converse/assistant/web', [
        'messages' => [['id' => 'message-1', 'role' => 'user', 'content' => 'Hello']],
    ])->assertAccepted();

    $messages = collect(Converse::chat('assistant')->toArray()['messages']);

    $this->assertSame('Hello, Jane!', $messages->firstWhere('role', 'assistant')['content']);
}
```

使用 `sync` 队列驱动时，该对话轮次会在 HTTP 请求返回之前完成。
