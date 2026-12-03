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
    - [接收交互](#receiving-interactions)
    - [编写操作](#writing-actions)
    - [菜单](#menus)
    - [回复用户](#replying-to-the-user)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

许多团队日常都会通过 Slack 关注部署、付款和运维告警，因此它自然成为投递通知的理想渠道。Laravel 可以将[通知](/go/docs/0.x/notifications)以 [Block Kit](https://docs.slack.dev/block-kit) 消息的形式发送到 Slack，支持分段、字段、图片以及交互式按钮——当有人点击按钮时即可运行你的应用程序代码，例如从付款告警中直接为发票退款。

例如，假设你的应用程序有一个 `Team` 模型。以下通知会在团队的站点完成部署时向该团队发送提醒：

```go
// notifications/deployed.go
package notifications

import (
	"go.laravel.com/notification"
	"go.laravel.com/slack"

	"app/models"
)

type Deployed struct {
	Site   string
	Commit string
	URL    string
}

func (n Deployed) Messages(team *models.Team) (notification.Messages, error) {
	return notification.Messages{
		Channels: []any{slack.Message{
			Text: slack.Markdownf("%s was deployed", n.Site),
			Blocks: []slack.Block{
				slack.Header{Text: "Deployment finished"},
				slack.Section{Text: slack.Markdownf("Deployed `%s` to *%s*.", n.Commit, n.Site)},
				slack.Actions{Elements: []slack.Element{
					slack.Button{Label: "View deployment", URL: n.URL, Style: slack.Primary},
				}},
			},
		}},
	}, nil
}
```

在[设置好 Slack 应用](#setting-up-a-slack-app)并为团队配置好 [Slack 路由](#routing-notifications)后，即可通过 `notification.Send(r, deployed, team)` 发送该通知。

<a id="setting-up-a-slack-app" name="setting-up-a-slack-app"></a>
## 设置 Slack 应用

在发送 Slack 消息之前，请先创建一个 Slack 应用。该应用就是负责发布消息的机器人，其令牌存放在 `SLACK_BOT_TOKEN` 中。要向你自己的工作区发送消息（例如团队告警）：

1. 打开 [Your Apps](https://api.slack.com/apps)，选择 **Create New App**，然后选择 **From scratch**。为应用命名并选择你的工作区。
2. 打开 **OAuth & Permissions**。在 **Bot Token Scopes** 下，添加 `chat:write`。
3. 选择 **Install to Workspace**，然后点击 **Allow**。
4. 将以 `xoxb-` 开头的 **Bot User OAuth Token** 复制到 `SLACK_BOT_TOKEN` 中。
5. 在每个需要发布消息的频道中输入 `/invite @YourApp`，将应用邀请到该频道。

如果希望无需邀请即可向任意公开频道发送消息，请一并添加 `chat:write.public` 权限范围。私有频道始终需要邀请应用加入。

当你的消息包含按钮或菜单时，还需设置 `SLACK_SIGNING_SECRET` 以用于[接收交互](#receiving-interactions)。仅向客户工作区发送消息的应用程序会为每个工作区单独存储一个令牌，并将 `SLACK_BOT_TOKEN` 留空，详见[发送到用户的工作区](#posting-to-your-users-workspaces)。

<a id="routing-notifications" name="routing-notifications"></a>
## 路由通知

可通知对象（notifiable）具有一个 `SlackRoute` 方法，该方法返回一个 `slack.Route`，用于指定其 Slack 消息的投递目标。

<a id="posting-to-your-own-workspace" name="posting-to-your-own-workspace"></a>
### 发送到你自己的工作区

假设你的 `teams` 表有一个 `slack_channel_id` 列，对于尚未选择频道的团队，该列为空：

```go
// models/team.go
func (t Team) SlackRoute() slack.Route {
	return slack.Route{Channel: t.SlackChannelID}
}
```

当 `SlackRoute` 返回一个既不包含频道也不包含 Webhook 的路由时（如此处尚未选择频道的团队所示），该可通知对象不会收到 Slack 消息。

路由的 `Channel` 接收频道 ID（例如 `C0123ABCDEF`）或频道名称（例如 `#ops`）。建议优先使用 ID，因为即使有人重命名了频道，ID 依然有效。你可以在 Slack 中频道详情的底部找到该频道的 ID。如果传入用户 ID（例如 `U0123ABCDEF`），只要你在 Slack 应用设置的 **App Home** 下开启了 **Messages Tab**，消息就会发送到该用户与你应用之间的私信中。

如果你不需要在应用程序运行时动态选择频道或管理机器人令牌，也可以通过设置路由的 `Webhook`，将通知路由到 Slack 的[传入 Webhook](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks)。这非常适合让客户将 Webhook URL 粘贴到他们的通知设置中，或者在不设置 `SLACK_BOT_TOKEN` 的情况下发送内部告警：

```go
// models/team.go
func (t Team) SlackRoute() slack.Route {
	return slack.Route{Webhook: t.SlackWebhookURL}
}
```

每个传入 Webhook 都绑定到在 Slack 中创建它时所选定的频道，因此 Laravel 会将每条消息都发送到该频道。与机器人令牌不同，传入 Webhook 无法向其他频道发送消息，也无法更改发送者的名称和图标。

<a id="posting-to-your-users-workspaces" name="posting-to-your-users-workspaces"></a>
### 发送到用户的工作区

向客户发送通知的平台（例如向每个团队的频道发送部署消息），需要在每个客户的工作区中都安装该应用。每位客户通过 Slack 的 OAuth 流程添加你的应用，从而让你的应用程序获得其工作区的机器人令牌。

<a id="distributing-your-app" name="distributing-your-app"></a>
#### 分发你的应用

1. 在你的应用设置中，打开 **OAuth & Permissions**。在 **Redirect URLs** 下添加你的回调 URL，例如 `https://example.com/slack/callback`。该地址必须使用 HTTPS。
2. 添加你的应用所需的机器人令牌权限范围，例如 `chat:write` 和 `incoming-webhook`。添加 `incoming-webhook` 后，安装应用的用户会在 Slack 的授权页面上选择一个频道。
3. 打开 **Manage Distribution** 并激活公开分发。这样其他工作区无需你的应用上架 Slack Marketplace 即可添加它。
4. 从 **Basic Information** 复制 **Client ID** 和 **Client Secret**，并将它们添加到你的 `.env` 文件中：

```ini
SLACK_CLIENT_ID=1234567890.1234567890
SLACK_CLIENT_SECRET=your-client-secret
```

Laravel 会自动为你读取这两个值，下一节中的 `slack` 函数会直接使用它们，因此你的应用程序无需自行四处传递这些凭据。

<a id="adding-the-app-to-a-workspace" name="adding-the-app-to-a-workspace"></a>
#### 将应用添加到工作区

添加应用需要两个处理器：一个用于将客户引导至 Slack，另一个用于接收 Slack 重定向回来的请求。第一个处理器会在[会话](/go/docs/0.x/session)中存储一个随机的 `state`，第二个处理器会对其进行校验，以防止其他站点将自己的工作区连接到你客户的团队。

假设每个用户都有一个 `team_id` 列，且你的 `teams` 表包含一个 `slack_channel_id` 列和一个可空的 `text` 列 `slack_bot_token`。任何持有该机器人令牌的人都可以以你应用的身份在客户的工作区中发布消息，因此请[加密该列](/go/docs/0.x/encryption#encrypting-model-columns)：

```go
// models/team.go
type Team struct {
	ID             int64                    `json:"id"`
	Name           string                   `json:"name"`
	SlackChannelID string                   `json:"slack_channel_id"`
	SlackBotToken  *crypt.Encrypted[string] `json:"-"`
	CreatedAt      time.Time                `json:"created_at"`
	UpdatedAt      time.Time                `json:"updated_at"`
}
```

`slack.AuthorizeURL` 会返回 Slack 授权页面的地址，其中包含你的客户端 ID、权限范围和 `state`。客户批准该应用后，`slack.Install` 会使用 Slack 回传的授权码换取该工作区的机器人令牌以及客户选择的频道。回调处理器会将这两者保存在团队记录中：

```go
// handlers/slackapp/slackapp.go
package slackapp

import (
	"crypto/rand"
	"net/http"

	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/slack"
	"go.laravel.com/web"

	"app/models"
)

func Connect(r *web.Request) *web.Response {
	state := rand.Text()

	r.Session().Put("slack.state", state)

	return web.Redirect(slack.AuthorizeURL(r, state, "chat:write", "incoming-webhook"))
}

func Callback(r *web.Request) *web.Response {
	var params struct {
		State string `json:"state"`
		Code  string `json:"code"`
	}
	if err := r.QueryInto(&params); err != nil {
		return web.Fail(err)
	}

	state, _ := r.Session().Pull[string]("slack.state")
	if state == "" || state != params.State {
		return web.Abort(http.StatusForbidden)
	}

	if params.Code == "" {
		return web.Abort(http.StatusBadRequest)
	}

	installation, err := slack.Install(r, params.Code)
	if err != nil {
		return web.Fail(err)
	}

	team, err := model.Find[models.Team](r, r.User[models.User]().TeamID)
	if err != nil {
		return web.Fail(err)
	}

	err = model.Update(r, &team, db.Values{
		"slack_channel_id": installation.Webhook.ChannelID,
		"slack_bot_token":  installation.BotToken,
	})
	if err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/settings/notifications")
}
```

当客户取消授权时，Slack 会在重定向回来时附带 `error` 查询参数而不是 `code`，因此回调会响应 `400`。

在 `routes/web.go` 中为已认证用户注册这两个处理器，以便会话中间件处于激活状态：

```go
// routes/web.go
route.Middleware(auth.Authenticate{}).Group(func(route *routing.Router) {
	route.Get("/slack/connect", slackapp.Connect)
	route.Get("/slack/callback", slackapp.Callback)
})
```

然后，在团队设置页面上使用一个 **Add to Slack** 按钮链接到第一个路由：

```html
<a href="/slack/connect">Add to Slack</a>
```

<a id="routing-to-an-installation" name="routing-to-an-installation"></a>
#### 路由到已安装的工作区

一旦团队连接了其工作区，就更新该团队的 `SlackRoute` 方法，使用该团队自己的机器人令牌而不是 `SLACK_BOT_TOKEN` 来发送每条通知。由于 `SlackBotToken` 是 `crypt.Encrypted[string]` 类型，Laravel 会在加载模型时对其解密，因此你可以直接将其 `Value` 作为路由的 `Token` 传入：

```go
// models/team.go
func (t Team) SlackRoute() slack.Route {
	if t.SlackBotToken == nil || t.SlackChannelID == "" {
		return slack.Route{}
	}

	return slack.Route{Channel: t.SlackChannelID, Token: t.SlackBotToken.Value}
}
```

尚未添加你应用的团队会得到一个空路由，因此该团队不会收到 Slack 消息。

团队之后常常希望将消息发送到另一个频道，例如他们在你的设置页面上选择的频道。此时只需改为将该频道的 ID 存储在 `slack_channel_id` 中，并请团队通过 `/invite @YourApp` 将你的应用邀请至该频道。如果应用拥有 `chat:write.public` 权限范围，公开频道则无需邀请。

<a id="writing-messages" name="writing-messages"></a>
## 编写消息

通知通过在 `Channels` 中添加 `slack.Message` 来向 Slack 发送消息。每条消息都以其回退文本（fallback text）开头。Slack 会在桌面和移动端通知中显示该文本，并将其提供给屏幕阅读器以替代区块内容，因此请确保回退文本与区块内容保持一致：

```go
message := slack.Message{Text: "Invoice #42 was paid by Taylor"}
```

<a id="text-and-escaping" name="text-and-escaping"></a>
### 文本与转义

Slack 会将 `&`、`<` 和 `>` 解析为标记符号。例如，`<!channel>` 会通知整个频道，而 `<https://example.com|click>` 是一个链接。消息的文本、分段的文本以及分段的字段都是 `slack.Markdown` 类型，Laravel 会原样发送它们，因此你在代码中编写的文本可以使用 Slack 的格式，例如 `*bold*`、`_italic_` 和 `` `code` ``。

来自其他任何地方的文本（例如客户名称）都必须进行转义，以防止将自己命名为 `<!channel>` 的客户触发全频道通知。Go 不会将 `string` 变量直接放入 `slack.Markdown` 字段中，因此请使用以下函数来构建 Markdown：

| 函数 | 返回值 |
| --- | --- |
| `slack.Markdownf("*%s* paid", name)` | 按类似 `fmt.Sprintf` 的方式格式化 Markdown，并对每个非 `slack.Markdown` 类型的参数进行转义 |
| `slack.Escape(text)` | 对 `&`、`<` 和 `>` 进行转义后的文本 |
| `slack.Mention(userID)` | 用于提醒用户的提及格式，例如 `<@U0123ABCDEF>` |
| `slack.Link(url, label)` | 带有已转义标签文本的链接 |
| `slack.Date(t)` | 每位读者都会以其自身时区看到的日期和时间 |

可以使用 `Markdownf` 将它们组合在一起，由于它们本身已经是 `slack.Markdown` 类型，`Markdownf` 会保留其原样而不再次转义：

```go
text := slack.Markdownf(
	"%s deployed %s at %s",
	slack.Mention("U0123ABCDEF"),
	slack.Link("https://forge.test", "forge.test"),
	slack.Date(date.Now(ctx)),
)
```

如需发送你自己的标记（例如 `<!here>`），请对常量进行类型转换，如 `slack.Markdown("<!here> The deploy failed.")`。切勿直接转换用户输入的文本。

<a id="blocks" name="blocks"></a>
### 区块

![一张包含金额和套餐字段的已付款发票 Slack 消息截图，并附带查看发票和打开账单的按钮](images/slack-invoice-paid.webp)

在消息的 `Blocks` 中按从上到下的顺序列出 [Block Kit 元素](https://docs.slack.dev/reference/block-kit/block-elements)：

```go
message := slack.Message{
	Text: "Invoice #42 was paid",
	Blocks: []slack.Block{
		slack.Header{Text: "Invoice paid"},
		slack.Section{
			Text: "Taylor paid invoice *#42*.",
			Fields: []slack.Field{
				{Label: "Amount", Value: "$1,200"},
				{Label: "Plan", Value: "Pro"},
			},
			Accessory: slack.Image{URL: "https://example.com/avatars/taylor.png", AltText: "Taylor"},
		},
		slack.Divider{},
		slack.Image{URL: "https://example.com/charts/revenue.png", AltText: "Revenue this month"},
		slack.Actions{Elements: []slack.Element{
			slack.Button{
				Label: "View invoice",
				URL:   "https://example.com/invoices/42",
				Style: slack.Primary,
			},
			slack.Button{Label: "Billing", URL: "https://example.com/billing"},
		}},
		slack.Context{Elements: []slack.ContextElement{slack.Markdown("Sent by Example")}},
	},
}
```

| 区块 | 添加内容 |
| --- | --- |
| `slack.Header` | 大号加粗纯文本 |
| `slack.Section` | Markdown 文本、最多十个双列字段，以及单个附属组件（按钮、菜单或图片） |
| `slack.Divider` | 区块之间的分隔线 |
| `slack.Image` | 一张图片 |
| `slack.Actions` | 并排排列的按钮和菜单 |
| `slack.Context` | 小号文本和图片，例如放置在 `slack.Markdown("Deployed by Taylor")` 旁的 `slack.Image` |
| `slack.JSONBlock` | 以 Slack JSON 格式编写的任意区块，用于此处未提供对应类型的区块，例如 `rich_text` |

带有 `URL` 的 `slack.Button` 会打开该 URL，而带有 `Action` 的按钮则会运行一个[交互操作](#writing-actions)。设置 `Style: slack.Primary` 可显示绿色按钮，设置 `slack.Danger` 可显示红色按钮；设置 `Confirm: &slack.Confirm{Text: "Refund $1,200?"}` 则会在执行操作前要求二次确认。

> [!NOTE]
> 在设计消息布局时如需检查效果，可以打印 `message.BuilderURL()` 返回的链接，打开该链接即可在 Slack 的 Block Kit Builder 中预览已预加载你当前区块的页面。

<a id="message-options" name="message-options"></a>
### 消息选项

除区块外，消息还包含用于话题串和链接预览的字段：将 `Thread` 设置为某条消息的时间戳即可在其话题串内回复，设置 `ReplyBroadcast` 可同时在频道中展示该回复，而设置 `HideLinkPreviews` 或 `HideMediaPreviews` 则可关闭 Slack 的自动预览。

要使用其他名称或图标发布消息（例如带有火箭图标的“Deploy bot”），可设置 `Username` 以及 `IconEmoji` 或 `IconURL`。这些字段需要 `chat:write.customize` 权限范围，且 Webhook 会忽略它们：

```go
message := slack.Message{
	Text:             "Deploy finished.",
	Thread:           "1700000000.000100",
	HideLinkPreviews: true,
	Username:         "Deploy bot",
	IconEmoji:        ":rocket:",
}
```

<a id="slacks-limits" name="slacks-limits"></a>
### Slack 的限制

Slack 会拒绝超过其 Block Kit 限制的消息，例如每条消息最多 50 个区块、分段文本最多 3,000 个字符，以及按钮标签最多 75 个字符。Laravel 会在通知构建消息时（即实际发送任何内容之前）按这些限制对每条消息进行检查，从而确保超限的消息在测试阶段就会失败，而不是等到生产环境才暴露问题。

当 Slack 因其他原因拒绝消息时，发送操作会失败并返回 Slack 的错误（例如 `channel_not_found` 或 `not_in_channel`）。

<a id="buttons-and-menus" name="buttons-and-menus"></a>
## 按钮与菜单

有些消息需要用户响应，例如带有 **Refund** 按钮的付款告警，或带有用于设置优先级菜单的事件通知。当有人点击按钮或从菜单中选择某一项时，Slack 会向你的应用程序发送一个请求。Laravel 会验证该请求是否由 Slack 签名，然后运行按钮对应的操作——该操作可以更新原消息或向点击者回复消息。

<a id="receiving-interactions" name="receiving-interactions"></a>
### 接收交互

只有当你的消息包含带有 `Action` 的按钮或菜单时，才需要配置交互端点。如果你只发送单向通知或仅包含带 `URL` 的按钮，可以跳过此设置。

1. 在 `routes/api.go` 中挂载 `slack.Interactions`，该文件中的路由会跳过 CSRF 保护：

    ```go
    // routes/api.go
    route.Handle("POST /slack/interactions", slack.Interactions{})
    ```

2. 在你的应用设置中，打开 **Interactivity & Shortcuts** 并开启 **Interactivity**。将 **Request URL** 设置为该路由的 URL，例如 `https://example.com/api/slack/interactions`。如果启用了 **Socket Mode**，请先在 **Settings** 下将其关闭，因为 `slack.Interactions` 是通过 HTTP 接收请求的。
3. 将 **Basic Information** 中的 **Signing Secret** 复制到 `SLACK_SIGNING_SECRET` 中。

Slack 要求在三秒内收到响应，因此 `slack.Interactions` 会将每个操作入队并立即返回响应。请[运行队列工作进程](/go/docs/0.x/queues#running-the-worker)，或在开发环境中设置 `QUEUE_CONNECTION=sync` 以在请求期间同步执行操作。
<a id="writing-actions" name="writing-actions"></a>
### 编写操作

操作是一个以其字段作为数据的类型。它的 `Handle` 方法接收 `ctx` 和一个 `*slack.Interaction`。你可以将操作定义在渲染其按钮的通知旁边，或者随着应用规模增长，将操作归类到 `actions` 包中。

例如，假设你的 users 表包含 `slack_id` 和 `is_admin` 列，而 invoices 表包含可为空的 `refunded_at` 列。当管理员点击按钮时，以下操作会为账单退款：

```go
// actions/refund.go
package actions

import (
	"context"
	"database/sql"
	"errors"

	"go.laravel.com/date"
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/slack"

	"app/models"
)

type Refund struct {
	InvoiceID int64 `json:"invoice_id"`
}

func (a Refund) Handle(ctx context.Context, interaction *slack.Interaction) error {
	user, err := model.Query[models.User]().Where("slack_id", "=", interaction.UserID).First(ctx)
	if errors.Is(err, sql.ErrNoRows) {
		return interaction.Reply(ctx, slack.Message{
			Text: "Connect your Slack account to refund invoices.",
		})
	}
	if err != nil {
		return err
	}

	if !user.IsAdmin {
		return interaction.Reply(ctx, slack.Message{Text: "Only admins can refund invoices."})
	}

	_, err = db.Table("invoices").
		Where("id", "=", a.InvoiceID).
		Update(ctx, db.Values{"refunded_at": date.Now(ctx)})
	if err != nil {
		return err
	}

	text := slack.Markdownf("Invoice #%d refunded by %s", a.InvoiceID, slack.Mention(interaction.UserID))

	return interaction.Update(ctx, slack.Message{Text: text})
}
```

在 `bootstrap/app.go` 的应用选项中列出每种操作类型的一个值，以便队列工作进程在 Slack 发回回调时能够找到对应的操作。点击未列出的操作类型不会产生任何效果：

```go
SlackActions: []slack.Action{actions.Refund{}},
```

将操作放入按钮中，Slack 会在每次点击时将其发回：

```go
slack.Button{
	Label:   "Refund",
	Action:  actions.Refund{InvoiceID: 42},
	Style:   slack.Danger,
	Confirm: &slack.Confirm{Text: "Refund $1,200?"},
}
```

`Handle` 返回一个 `error`，它会像其他任务返回错误一样使该操作的任务失败。

消息会以 JSON 形式存储操作的字段，因此字段中应只保留 ID，并在 `Handle` 中加载其余数据。由于 Slack 会对每个请求进行签名，没有人可以篡改这些字段，但任何能看到该消息的人都可以点击按钮。务必像上面的 `Refund` 那样，在 `Handle` 中检查点击者是否有权执行该操作。

由于操作以[队列任务](/go/docs/0.x/queues)的形式运行，操作可以像[其他任务](/go/docs/0.x/queues#job-options)一样拥有 `JobOptions` 方法，例如为其指定专用队列和重试次数：

```go
func (Refund) JobOptions() queue.Options {
	return queue.Options{Queue: "slack", Tries: 3}
}
```

Slack 还会在每次点击时发回操作的名称。默认情况下，该名称是类型的包路径加上类型名，例如 `app/actions.Refund`，因此移动或重命名类型会导致已发送消息中的按钮失效。在重命名操作之前，请为其添加一个返回旧名称的 `ActionName` 方法。例如，如果你将 `Refund` 重命名为 `IssueRefund`：

```go
func (IssueRefund) ActionName() string { return "app/actions.Refund" }
```

> [!NOTE]
> 要填充用户的 `slack_id`，大多数应用要么使用 Slack 的 [`users.lookupByEmail`](https://docs.slack.dev/reference/methods/users.lookupByEmail) Web API 方法（需要 `users:read.email` 机器人权限范围）通过邮箱查询并将该 ID 保存到用户记录中，要么在用户通过 OAuth 连接其 Slack 账号时保存该 ID。

<a id="menus" name="menus"></a>
### 菜单

你可以在 `Actions` 块中添加菜单，或者将其作为区块的 `Accessory` 附加在区块文本旁边。

`slack.Select` 会显示一个最多包含 100 个选项的下拉菜单，每个选项都关联同一个类型的操作，选择某个选项即会运行其对应的操作。例如，假设你的应用定义了一个包含 `IncidentID` 和 `Level` 的 `SetPriority` 操作：

```go
priority := slack.Select{Placeholder: "Set priority", Options: []slack.Option{
	{Label: "Low", Action: actions.SetPriority{IncidentID: 7, Level: "low"}},
	{Label: "High", Action: actions.SetPriority{IncidentID: 7, Level: "high"}},
}}

message := slack.Message{
	Text:   "Incident #7 opened",
	Blocks: []slack.Block{slack.Actions{Elements: []slack.Element{priority}}},
}
```

当你想要一个紧凑的“⋯”按钮而不是完整的下拉菜单时，可以使用最多包含五个选项的 `slack.Overflow`。它非常适合配合区块的 `Accessory` 用于次要操作：

```go
menu := slack.Overflow{Options: []slack.Option{
	{Label: "Acknowledge", Action: actions.ManageIncident{IncidentID: 7, Status: "acknowledged"}},
	{Label: "Close", Action: actions.ManageIncident{IncidentID: 7, Status: "closed"}},
}}

section := slack.Section{Text: "Incident *#7*: API latency spike", Accessory: menu}
```

要让用户从工作区成员中进行选择，可以将 `slack.UsersSelect` 与要运行的操作搭配使用：

```go
assign := slack.UsersSelect{
	Placeholder: "Assign to...",
	Action:      actions.AssignIncident{IncidentID: 7},
}
```

在操作的 `Handle` 方法中，从 `interaction.SelectedUser` 读取所选用户的 Slack ID：

```go
if slackUserID := interaction.SelectedUser; slackUserID != "" {
	// Assign the incident...
}
```

类似地，`slack.ConversationsSelect` 允许用户从工作区中选择一个频道或会话，而在 `Handle` 中，`interaction.SelectedConversation` 保存着所选会话的 ID：

```go
forward := slack.ConversationsSelect{
	Placeholder: "Forward to channel...",
	Action:      actions.ForwardIncident{IncidentID: 7},
}
```

<a id="replying-to-the-user" name="replying-to-the-user"></a>
### 回复用户

`*slack.Interaction` 通过 Slack 随每次点击发送的响应 URL 进行回复，因此不需要机器人令牌。

要发送一条仅点击按钮或菜单的用户本人可见的消息，请调用 `Reply`：

```go
err := interaction.Reply(ctx, slack.Message{Text: "Only admins can refund invoices."})
```

要替换包含该按钮或菜单的消息，请调用 `Update`。`Reply` 和 `Update` 都接收一个 `slack.Message`，因此响应中也可以包含区块：

```go
err := interaction.Update(ctx, slack.Message{
	Text:   "Invoice #42 refunded",
	Blocks: []slack.Block{slack.Section{Text: "Invoice *#42* has been refunded."}},
})
```

要彻底删除该消息，请调用 `Delete`：

```go
err := interaction.Delete(ctx)
```

Slack 允许在 30 分钟内对同一次点击最多发送五次响应。超过此限制后，请改用发送通知的方式。

<a id="testing" name="testing"></a>
## 测试

在测试中，你可以检查 Slack 通知是否按预期内容发送，而无需向真实工作区投递。[通知模拟（fake）](/go/docs/0.x/notifications#testing)会将 Slack 消息与其他频道的通知一并记录下来，而 `Message[slack.Message]()` 会返回构建好的消息：

```go
package feature_test

import (
	"fmt"
	"strings"
	"testing"

	"go.laravel.com/model"
	"go.laravel.com/notificationtest"
	"go.laravel.com/slack"

	"app/models"
	"app/notifications"
	"app/tests"
)

func TestDeployingNotifiesTheTeam(t *testing.T) {
	client := tests.New(t)
	sent := notificationtest.New(client)

	team := &models.Team{Name: "Forge", SlackChannelID: "C0123ABCDEF"}
	if err := model.Create(client.Context(), team); err != nil {
		t.Fatal(err)
	}

	client.Post(fmt.Sprintf("/teams/%d/deployments", team.ID), nil).AssertOK()

	sent.AssertSentTo(team, func(deployed notificationtest.Sent[notifications.Deployed]) bool {
		message, ok := deployed.Message[slack.Message]()

		return ok && strings.Contains(string(message.Text), "was deployed")
	})
}
```

超出 [Slack 限制](#slacks-limits)的消息会使测试失败，就像真实发送时也会失败一样。若要检查 Slack 实际收到的 JSON，请改为模拟 [HTTP 客户端](/go/docs/0.x/http-client#testing)，并读取发送到 `slack.com/api/chat.postMessage` 的请求体。

要测试某个操作，你可以使用自己构造的 `Interaction` 调用其 `Handle` 方法。`slacktest.Fake` 会记录该操作的响应，而不是将其发送到 Slack，并将响应的 `Response` 字段设置为 `slack.Replied`、`slack.Updated` 或 `slack.Deleted`。例如，下面这个测试检查 [`Refund`](#writing-actions) 操作是否会拒绝非管理员用户：

```go
func TestOnlyAdminsCanRefundInvoices(t *testing.T) {
	client := tests.New(t)
	posts := slacktest.New(client)

	// Create a user who isn't an admin, with the Slack ID U0123ABCDEF...

	interaction := &slack.Interaction{UserID: "U0123ABCDEF", ChannelID: "C0123ABCDEF"}

	err := actions.Refund{InvoiceID: 42}.Handle(client.Context(), interaction)
	if err != nil {
		t.Fatal(err)
	}

	posts.AssertSent(func(post slack.Post) bool {
		return post.Response == slack.Replied && post.Message.Text == "Only admins can refund invoices."
	})
}
```
