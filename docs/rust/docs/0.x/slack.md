# Slack

- [简介](#introduction)
- [设置 Slack 应用](#setting-up-a-slack-app)
- [路由通知](#routing-notifications)
    - [发送到你自己的工作区](#posting-to-your-own-workspace)
    - [发送到用户的工作区](#posting-to-your-users-workspaces)
- [编写消息](#writing-messages)
    - [文本与转义](#text-and-escaping)
    - [区块](#blocks)
    - [消息选项](#message-options)
    - [Slack 的限制](#slacks-limits)
- [按钮与菜单](#buttons-and-menus)
    - [接收交互请求](#receiving-interactions)
    - [编写动作](#writing-actions)
    - [菜单](#menus)
    - [回复用户](#replying-to-the-user)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

许多团队已经习惯在 Slack 中关注部署、付款和运维告警，因此它也是发送通知的理想渠道。Laravel 可以将[通知](/rust/docs/0.x/notifications)以 [Block Kit](https://docs.slack.dev/block-kit) 消息的形式发送到 Slack，消息中可包含分段、字段、图片以及能够直接触发应用程序代码的交互按钮，例如直接从付款告警中为发票执行退款。

例如，假设你的应用程序有一个 `Team` 模型。以下通知会在团队的站点完成部署时向该团队发送提醒：

```rust
use laravel::notification;
use laravel::slack::{self, Button, Message, Section};

pub struct Deployed {
    pub site: String,
    pub commit: String,
    pub url: String,
}

#[notification]
impl Deployed {
    fn slack(&self, _team: &Team) -> Message {
        Message::new(format!("{} was deployed", self.site))
            .header("Deployment finished")
            .section(Section::new(slack::markdown!(
                "Deployed `{}` to *{}*.",
                self.commit,
                self.site,
            )))
            .actions([Button::link("View deployment", &self.url).primary()])
    }
}
```

在你[设置好 Slack 应用](#setting-up-a-slack-app)并为团队配置好 [Slack 路由](#routing-notifications)后，即可通过 `notification::to(&team).send(deployed)` 发送该通知。

<a id="setting-up-a-slack-app" name="setting-up-a-slack-app"></a>
## 设置 Slack 应用

在发送 Slack 消息之前，你需要先创建一个 Slack 应用。该应用将作为发布消息的机器人，其令牌需配置在 `SLACK_BOT_TOKEN` 中。如需向你自己的工作区发送消息（例如向你的团队发送告警）：

1. 打开 [Your Apps](https://api.slack.com/apps)，选择 **Create New App**，然后选择 **From scratch**。为应用命名并选择你的工作区。
2. 打开 **OAuth & Permissions**。在 **Bot Token Scopes** 下添加 `chat:write`。
3. 选择 **Install to Workspace**，然后点击 **Allow**。
4. 将以 `xoxb-` 开头的 **Bot User OAuth Token** 复制到 `SLACK_BOT_TOKEN` 中。
5. 在要发布消息的每个频道中输入 `/invite @YourApp`，邀请该应用加入频道。

如果希望无需邀请即可向任意公开频道发送消息，请一并添加 `chat:write.public` 权限范围。私有频道则始终需要手动邀请。

当你的消息包含按钮或菜单时，还需配置 `SLACK_SIGNING_SECRET` 以用于[接收交互请求](#receiving-interactions)。如果应用程序仅向客户的工作区发送消息，则会按工作区分别存储令牌，无需设置全局的 `SLACK_BOT_TOKEN`；具体配置方式请参阅[发送到用户的工作区](#posting-to-your-users-workspaces)。

<a id="routing-notifications" name="routing-notifications"></a>
## 路由通知

可通知实体通过实现 `ReceivesSlack` Trait 来指定其 Slack 消息的投递目标。

<a id="posting-to-your-own-workspace" name="posting-to-your-own-workspace"></a>
### 发送到你自己的工作区

假设你的 `teams` 表有一个可空的 `slack_channel_id` 列：

```rust
use laravel::notification::ReceivesSlack;
use laravel::slack::Route;

impl ReceivesSlack for Team {
    fn slack_route(&self) -> Option<Route> {
        self.slack_channel_id.as_deref().map(Route::channel)
    }
}
```

当 `slack_route` 返回 `None` 时（例如此处的团队尚未选择频道），该可通知实体将不会收到 Slack 消息。

`Route::channel` 接受频道 ID（例如 `C0123ABCDEF`）或频道名称（例如 `#ops`）。建议优先使用频道 ID，因为即使有人重命名了频道，ID 依然有效。你可以在 Slack 中打开频道详情并在底部找到该频道的 ID。当你在 Slack 应用设置的 **App Home** 下启用 **Messages Tab** 后，传入用户 ID（例如 `U0123ABCDEF`）即可将消息发送到该用户与你应用的私信对话中。

如果你不需要动态选择频道或管理机器人令牌，也可以使用 `Route::webhook` 将通知路由到 Slack 的[传入 Webhook](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks)。这非常适合让客户在通知设置中自行粘贴 Webhook URL，或在不配置 `SLACK_BOT_TOKEN` 的情况下发送内部告警：

```rust
use laravel::notification::ReceivesSlack;
use laravel::slack::Route;

impl ReceivesSlack for Team {
    fn slack_route(&self) -> Option<Route> {
        self.slack_webhook_url.as_deref().map(Route::webhook)
    }
}
```

每个传入 Webhook 都绑定到在 Slack 中创建时所选定的特定频道，因此 Laravel 会将所有消息直接发送到该频道。与机器人令牌不同，传入 Webhook 无法向任意频道发送消息，也无法自定义发送者的用户名和头像图标。

<a id="posting-to-your-users-workspaces" name="posting-to-your-users-workspaces"></a>
### 发送到用户的工作区

需要向客户发送通知的平台（例如在每个团队的频道中发送部署消息），必须将应用安装到每个客户的工作区中。每位客户通过 Slack 的 OAuth 流程添加你的应用后，你的应用程序便会获得对应工作区的机器人令牌。

<a id="distributing-your-app" name="distributing-your-app"></a>
#### 分发你的应用

1. 在应用的设置中，打开 **OAuth & Permissions**。在 **Redirect URLs** 下添加你的回调 URL，例如 `https://example.com/slack/callback`。该 URL 必须使用 HTTPS。
2. 添加应用所需的机器人令牌权限范围，例如 `chat:write` 和 `incoming-webhook`。包含 `incoming-webhook` 时，添加应用的用户可以在 Slack 的授权页面中选择目标频道。
3. 打开 **Manage Distribution** 并激活公开分发。这样其他工作区无需在 Slack Marketplace 上架即可添加你的应用。
4. 从 **Basic Information** 复制 **Client ID** 和 **Client Secret**，并将其添加到你的 `.env` 文件中：

```ini
SLACK_CLIENT_ID=1234567890.1234567890
SLACK_CLIENT_SECRET=your-client-secret
```

Laravel 会将这两个值读取到 `slack` 配置中，使 `slack::authorize_url` 和 `slack::install` 自动使用它们。

<a id="adding-the-app-to-a-workspace" name="adding-the-app-to-a-workspace"></a>
#### 将应用添加到工作区

添加应用需要两个处理器：一个负责将客户重定向到 Slack，另一个负责接收 Slack 重定向回来的请求。第一个处理器会在会话中存储一个随机 `state`，第二个处理器则会校验该值，以防止其他站点将自己的工作区连接到你客户的团队。

假设每个用户都有一个 `team_id` 列，并且你的 `Team` 模型定义了可空的 `slack_channel_id` 列以及一个[加密](/rust/docs/0.x/encryption#encrypting-model-columns)列 `slack_bot_token: Option<Encrypted<String>>`。`slack::authorize_url` 会使用你的 Client ID、请求的权限范围和 `state` 构建 Slack 授权页面的 URL。客户批准你的应用后，`slack::install` 会用 Slack 返回的授权码换取工作区的机器人令牌以及客户选择的频道，随后回调处理器会将这两者保存到该团队记录中：

```rust
use laravel::auth::Authenticated;
use laravel::model::update;
use laravel::prelude::*;
use laravel::slack;

pub async fn connect(session: Session) -> laravel::Result<Redirect> {
    let state = laravel::str::random(40);

    session.put("slack_state", &state);

    Ok(Redirect::to(slack::authorize_url(
        &state,
        ["chat:write", "incoming-webhook"],
    )?))
}

#[laravel::query]
pub struct Callback {
    code: String,
    state: String,
}

pub async fn callback(
    user: Authenticated<User>,
    session: Session,
    Query(Callback { code, state: sent }): Query<Callback>,
) -> laravel::Result<Redirect> {
    let state = session.pull::<String>("slack_state");
    laravel::abort_unless(state.as_deref() == Some(sent.as_str()), 403)?;

    let installation = slack::install(&code).await?;

    let mut team = Team::find_or_fail(user.team_id).await?;

    update!(team {
        slack_channel_id: installation.webhook.map(|webhook| webhook.channel_id),
        slack_bot_token: installation.bot_token,
    })
    .await?;

    Ok(Redirect::to("/settings/notifications"))
}
```

当客户取消授权时，Slack 会在重定向回来时附带 `error` 查询参数而非 `code`，因此回调处理器会返回 `400` 响应。

在 `routes::web` 中为已认证用户注册这两个处理器，以确保会话中间件处于启用状态。假设这两个处理器位于 `http::handlers::slack_app`：

```rust
use laravel::auth::Authenticate;

pub fn routes(route: &mut Router) {
    route.middleware(Authenticate).group(|route| {
        route.get("/slack/connect", slack_app::connect);
        route.get("/slack/callback", slack_app::callback);
    });
}
```

然后，在团队设置页面上添加一个链接到第一个路由的 **Add to Slack** 按钮：

```html
<a href="/slack/connect">Add to Slack</a>
```

<a id="routing-to-an-installation" name="routing-to-an-installation"></a>
#### 路由到已安装的应用

一旦团队连接了其工作区，请更新你的 `ReceivesSlack` 实现，使用该团队自己的机器人令牌而非全局 `SLACK_BOT_TOKEN` 为每条通知进行身份验证。由于 `slack_bot_token` 是 `Encrypted<String>` 列，Laravel 会在加载模型时自动对其解密，因此你可以直接将其传入 `.token(...)`：

```rust
use laravel::notification::ReceivesSlack;
use laravel::slack::Route;

impl ReceivesSlack for Team {
    fn slack_route(&self) -> Option<Route> {
        Some(
            Route::channel(self.slack_channel_id.as_deref()?)
                .token(self.slack_bot_token.as_ref()?.as_str()),
        )
    }
}
```

团队后续往往会希望将消息发送到其他频道，例如他们在你的设置页面中选择的频道。只需将该频道的 ID 存入 `slack_channel_id`，并提示团队在频道中使用 `/invite @YourApp` 邀请你的应用即可。当应用拥有 `chat:write.public` 权限范围时，公开频道无需邀请。

<a id="writing-messages" name="writing-messages"></a>
## 编写消息

通知的 `slack` 方法返回一个使用回退文本初始化的 `slack::Message`。Slack 会在桌面端和移动端系统通知中显示该文本，并将其提供给屏幕阅读器而不是区块内容，因此请保持该文本与你的区块内容一致：

```rust
use laravel::slack::Message;

let message = Message::new("Invoice #42 was paid by Taylor");
```

<a id="text-and-escaping" name="text-and-escaping"></a>
### 文本与转义

Slack 会将 `&`、`<` 和 `>` 解析为标记符号。例如，`<!channel>` 会提醒整个频道，而 `<https://example.com|click>` 表示一个链接。Laravel 会对你传入消息的每个字符串中的这些字符进行转义，这样即使有客户将自己的名称设为 `<!channel>`，也无法触发全频道提醒。Slack 的其他格式语法在字符串中依然有效，例如 `*bold*`、`_italic_` 和 `` `code` ``。

如需发送提及、链接和日期，请构建 `slack::Markdown`，Laravel 会按原样将其发送给 Slack：

| 函数 | 返回值 |
| --- | --- |
| `slack::markdown!("*{}* paid", name)` | 类似 `format!` 的格式化 Markdown，除非插值参数本身是 `Markdown`，否则会自动转义 |
| `slack::mention(user_id)` | 提醒指定用户的提及格式，如 `<@U0123ABCDEF>` |
| `slack::link(url, label)` | 带有已转义标签文本的链接 |
| `slack::date(timestamp)` | 每位读者都会按自己所在时区看到的日期和时间 |
| `Markdown::raw(markup)` | 你自己编写的原始标记，例如 `<!here>` |

使用 `markdown!` 将它们组合起来：

```rust
use laravel::slack;

let text = slack::markdown!(
    "{} deployed {} at {}",
    slack::mention("U0123ABCDEF"),
    slack::link("https://forge.test", "forge.test"),
    slack::date(laravel::now()),
);
```

切勿将用户编写的文本直接传给 `Markdown::raw`。

<a id="blocks" name="blocks"></a>
### 区块

![包含金额与方案字段，以及查看发票和打开账单按钮的已付款发票 Slack 消息](images/slack-invoice-paid.webp)

在 `Message` 上链式调用区块方法，即可从上到下按顺序堆叠 [Block Kit 元素](https://docs.slack.dev/reference/block-kit/block-elements)：

```rust
use laravel::slack::{Button, Image, Message, Section};

let message = Message::new("Invoice #42 was paid")
    .header("Invoice paid")
    .section(
        Section::new("Taylor paid invoice *#42*.")
            .field("Amount", "$1,200")
            .field("Plan", "Pro")
            .accessory(Image::new("https://example.com/avatars/taylor.png", "Taylor")),
    )
    .divider()
    .image("https://example.com/charts/revenue.png", "Revenue this month")
    .actions([
        Button::link("View invoice", "https://example.com/invoices/42").primary(),
        Button::link("Billing", "https://example.com/billing"),
    ])
    .context(["Sent by Example"]);
```

| 方法 | 添加内容 |
| --- | --- |
| `header(text)` | 大号加粗纯文本 |
| `section(section)` | 一个 `Section`，或用于构建它的文本 |
| `divider()` | 区块之间的分隔线 |
| `image(url, alt_text)` | 图片 |
| `actions(elements)` | 并排排列的按钮与菜单 |
| `context(elements)` | 小号文本与图片 |
| `block(block)` | 任意区块，包括用于尚无构建器的区块（如 `rich_text`）的 `serde_json::Value` |

一个 `Section` 可以包含 Markdown 文本、最多十个双栏字段，以及一个附加元素（按钮、菜单或图片）。`actions` 和 `context` 接受同构元素数组，或在混合多种元素类型时接受元组（例如 `.context((Image::new(avatar_url, "Taylor"), "Deployed by Taylor"))`）。

使用 `Button::link(label, url)` 打开 URL，使用 `Button::action(label, action)` 触发[交互动作](#writing-actions)。链式调用 `.primary()` 可将按钮设为绿色，`.danger()` 可设为红色，而 `.confirm("Refund $1,200?")` 则会在执行动作前要求确认。

> [!NOTE]
> 在设计消息布局时，可以打印 `message.builder_url()`，它会打开已预加载你当前区块内容的 Slack Block Kit Builder。

<a id="message-options" name="message-options"></a>
### 消息选项

除了区块之外，`Message` 还支持话题回复与链接预览选项：调用 `thread(ts)` 可在已有话题中回复，调用 `reply_broadcast()` 可同时将该回复同步广播到频道中，调用 `unfurl_links(false)` 或 `unfurl_media(false)` 则可禁用自动预览。

如需以其他名称或图标发布消息（例如带火箭图标的“Deploy bot”），可调用 `username(name)`、`icon_emoji(":rocket:")` 或 `icon_url(url)`。这些选项需要 `chat:write.customize` 权限范围，且会被 Webhook 忽略：

```rust
use laravel::slack::Message;

Message::new("Deploy finished.")
    .thread(&self.thread_ts)
    .unfurl_links(false)
    .username("Deploy bot")
    .icon_emoji(":rocket:")
```

<a id="slacks-limits" name="slacks-limits"></a>
### Slack 的限制

Slack 会拒绝超过其 Block Kit 限制的消息，例如每条消息最多 50 个区块、分段文本最多 3,000 个字符以及按钮标签最多 75 个字符。Laravel 会在实际发送前对照这些限制检查每条消息，因此超出限制的消息在测试阶段就会失败，而不会等到生产环境才暴露问题。

当 Slack 因其他原因拒绝消息时，发送操作会失败并返回 Slack 的错误（例如 `channel_not_found` 或 `not_in_channel`）。

<a id="buttons-and-menus" name="buttons-and-menus"></a>
## 按钮与菜单

某些消息需要用户做出响应，例如带有 **Refund** 按钮的付款告警，或带有用于设置优先级菜单的故障通知。当有人点击按钮或从菜单中进行选择时，Slack 会向你的应用程序发送请求。Laravel 会验证该请求是否由 Slack 签名，然后执行按钮对应的动作，该动作可以更新原消息或向点击者回复消息。

<a id="receiving-interactions" name="receiving-interactions"></a>
### 接收交互请求

只有当你的 Slack 消息包含交互动作按钮（`Button::action`）或菜单时，才需要配置交互端点。如果你只发送单向通知或链接按钮（`Button::link`），则可以跳过此配置。

1. 在 `routes::api` 中为 `slack::interactions` 添加一条路由（其中的路由会自动跳过 CSRF 保护）：

    ```rust
    use laravel::slack;

    pub fn routes(route: &mut Router) {
        route.post("/slack/interactions", slack::interactions);
    }
    ```

2. 在应用设置中，打开 **Interactivity & Shortcuts** 并启用 **Interactivity**。将 **Request URL** 设置为该路由的 URL，例如 `https://example.com/api/slack/interactions`。如果此前启用了 **Socket Mode**，请先在 **Settings** 中将其关闭，因为 `slack::interactions` 是通过 HTTP 接收请求的。
3. 从 **Basic Information** 复制 **Signing Secret** 并填入 `SLACK_SIGNING_SECRET`。

Slack 要求在三秒内收到响应，因此 `slack::interactions` 会将每个动作推入队列并立即响应。请[运行队列工作进程](/rust/docs/0.x/queues#running-the-worker)，或在开发环境中设置 `QUEUE_CONNECTION=sync` 以便在请求期间同步执行动作。

<a id="writing-actions" name="writing-actions"></a>
### 编写动作

动作是一个可序列化的结构体，其定义了异步 `handle` 方法的 `impl` 块上标注有 `#[slack::action]`。只要动作所在的模块在 `src/lib.rs` 中声明，Laravel 就会自动发现它们；因此你可以直接将动作定义在渲染其按钮的通知旁边（例如放在 `src/notifications/` 中），也可以随着应用规模的增长将它们归类到专门的 `src/slack/` 模块中。

例如，假设你的 `users` 表有可空的 `slack_id` 和 `is_admin` 列，且 `invoices` 表有可空的 `refunded_at` 列。以下动作会在管理员点击按钮时为发票执行退款：

```rust
use laravel::model::update;
use laravel::slack::{self, Interaction};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
pub struct Refund {
    pub invoice_id: i64,
}

#[slack::action]
impl Refund {
    async fn handle(self, interaction: &Interaction) -> laravel::Result<()> {
        let user = User::first_where(User::slack_id.eq(interaction.user_id())).await?;

        let Some(user) = user else {
            return interaction.reply("Connect your Slack account to refund invoices.").await;
        };

        if !user.is_admin {
            return interaction.reply("Only admins can refund invoices.").await;
        }

        let mut invoice = Invoice::find_or_fail(self.invoice_id).await?;

        update!(invoice { refunded_at: laravel::now() }).await?;

        let message = slack::markdown!(
            "Invoice #{} refunded by {}",
            self.invoice_id,
            slack::mention(interaction.user_id()),
        );

        interaction.update(message).await
    }
}
```

将该动作放入按钮中，每次点击时 Slack 都会将其回传：

```rust
use laravel::slack::Button;

Button::action("Refund", Refund { invoice_id: 42 }).danger().confirm("Refund $1,200?")
```

`handle` 接收 `self`，以及可选的 `&Interaction`、`Inject<T>` 服务和 `Section<T>` 配置分段。它返回 `()` 或 `laravel::Result<()>`。

消息中会存储该动作的字段，因此请只保留 ID 类字段，并在 `handle` 中加载其余数据。由于 Slack 会对每个请求进行签名，没有人可以篡改这些字段，但任何能看到该消息的人都可以点击按钮。请务必像上面 `Refund` 所做的那样，在 `handle` 中校验点击者是否有权执行该动作。

由于动作作为[队列任务](/rust/docs/0.x/queues)运行，`#[slack::action]` 接受与 [`#[job]`](/rust/docs/0.x/queues#job-options) 相同的选项，例如 `queue`、`tries` 以及稳定的 `name`：

```rust
#[slack::action(name = "refund", queue = "slack", tries = 3)]
impl Refund {
    async fn handle(self, interaction: &Interaction) -> laravel::Result<()> {
        // ...
    }
}
```

> [!NOTE]
> 要填充用户的 `slack_id`，大多数应用要么使用 Slack 的 [`users.lookupByEmail`](https://docs.slack.dev/reference/methods/users.lookupByEmail) Web API 方法通过邮箱查找并缓存该 ID 到用户记录中（这需要 `users:read.email` 机器人权限范围），要么在用户通过 OAuth 连接其 Slack 账号时保存该 ID。
<a id="menus" name="menus"></a>
### 菜单

你可以在 `actions` 区块中添加交互式菜单，或者使用 `Section::accessory` 将菜单附加到区块文本旁边。

`Select` 会显示一个最多包含 100 个自定义选项的下拉菜单，这些选项绑定到同一类型的动作，并在选中时分发所选选项对应的动作。例如，假设你的应用定义了一个带有 `incident_id` 和 `Level` 枚举的 `SetPriority` 动作：

```rust
use laravel::slack::{Message, Select};

let priority = Select::new("Set priority")
    .option("Low", SetPriority { incident_id: 7, level: Level::Low })
    .option("High", SetPriority { incident_id: 7, level: Level::High });

Message::new("Incident #7 opened").actions([priority])
```

当你想要一个紧凑的“⋯”按钮而不是完整的下拉菜单时，可以使用最多包含五个选项的 `Overflow`。它与 `Section::accessory` 搭配使用来放置次要操作非常自然：

```rust
use laravel::slack::{Overflow, Section};

let menu = Overflow::new()
    .option(
        "Acknowledge",
        ManageIncident { incident_id: 7, action: IncidentAction::Acknowledge },
    )
    .option("Close", ManageIncident { incident_id: 7, action: IncidentAction::Close });

Section::new("Incident *#7*: API latency spike").accessory(menu)
```

要让用户从工作区成员中进行选择，请将 `UsersSelect` 与要分发的动作配合使用：

```rust
use laravel::slack::{Message, UsersSelect};

Message::new("Incident #7 opened").actions([
    UsersSelect::new("Assign to...", AssignIncident { incident_id: 7 }),
])
```

在动作的 `handle` 方法内部，调用 `interaction.selected_user()` 即可读取所选用户的 Slack ID：

```rust
if let Some(slack_user_id) = interaction.selected_user() {
    // Assign the incident...
}
```

同样地，`ConversationsSelect` 允许用户从工作区中选择一个 Slack 频道或会话，而 `interaction.selected_conversation()` 会在 `handle` 内部返回所选会话的 ID：

```rust
use laravel::slack::{ConversationsSelect, Message};

Message::new("Incident #7 opened").actions([
    ConversationsSelect::new("Forward to channel...", ForwardIncident { incident_id: 7 }),
])
```

<a id="replying-to-the-user" name="replying-to-the-user"></a>
### 回复用户

`Interaction` 会通过 Slack 在每次交互载荷中附带的响应 URL 进行回复，因此不需要机器人令牌。

要发送仅对点击按钮或菜单的用户可见的临时消息，请调用 `reply`：

```rust
interaction.reply("Only admins can refund invoices.").await?;
```

要替换包含该按钮或菜单的原始消息，请调用 `update`。`reply` 和 `update` 都接受纯文本、`slack::Markdown` 或带有区块的完整 `slack::Message`：

```rust
use laravel::slack::{Message, Section};

interaction
    .update(
        Message::new("Invoice #42 refunded")
            .section(Section::new("Invoice *#42* has been refunded.")),
    )
    .await?;
```

要彻底移除原始消息，请调用 `delete`：

```rust
interaction.delete().await?;
```

Slack 允许每次交互在 30 分钟内最多回复五次；超过该时间窗口后，请改用常规通知发送消息。

<a id="testing" name="testing"></a>
## 测试

在测试中，你可以验证是否已按预期内容发送了 Slack 通知，而无需实际发布到真实的工作区。[通知模拟](/rust/docs/0.x/notifications#testing) 会与其他通道一起记录 Slack 消息，而 `message::<Slack>()` 会返回构建好的消息：

```rust
use laravel::model::create;
use laravel::notification::{self, Slack};
use laravel::testing::prelude::*;

#[laravel::test]
async fn deploying_notifies_the_team(app: Application) -> laravel::Result<()> {
    let team = create!(Team { name: "Forge", slack_channel_id: "C0123ABCDEF" }).await?;

    let notifications = notification::fake();

    app.post(format!("/teams/{}/deployments", team.id)).await.assert_ok();

    notifications.assert_sent_to_where::<Deployed>(&team, |sent| {
        sent.message::<Slack>().is_some_and(|message| message.text().contains("was deployed"))
    });

    Ok(())
}
```

超过 [Slack 限制](#slacks-limits) 的消息会导致测试失败，就像在实际发送时也会失败一样。若要检查 Slack 收到的 JSON，请改为模拟 [HTTP 客户端](/rust/docs/0.x/http-client#testing)，并读取发送到 `slack.com/api/chat.postMessage` 的请求体。
