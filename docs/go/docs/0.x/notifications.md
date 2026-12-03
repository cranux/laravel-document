# 消息通知

- [简介](#introduction)
- [编写通知](#writing-notifications)
    - [邮件消息](#mail-messages)
    - [短信消息](#sms-messages)
    - [Slack 消息](#slack-messages)
- [可通知对象](#notifiables)
- [发送通知](#sending-notifications)
    - [队列化通知](#queueing-notifications)
    - [按需通知](#on-demand-notifications)
- [为每个可通知对象选择频道](#choosing-channels)
- [扩展包频道](#package-channels)
    - [通过扩展包频道发送](#sending-through-a-package-channel)
    - [编写频道](#writing-a-channel)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

当客户支付账单时，你可能需要向其发送电子邮件、发送短信，并将付款信息推送到其团队的 Slack 频道。通知只需描述一次该事件并为每个频道构建相应的消息，Laravel 就会将这些消息投递给你指定的每个用户或团队。

Laravel 支持通过电子邮件、短信、Slack 以及诸如 Discord 之类的[扩展包频道](#package-channels)发送通知。电子邮件使用 [邮件](/go/docs/0.x/mail) 功能，短信使用 [SMS](/go/docs/0.x/sms) 功能。这两个频道都会使用对应指南中的配置和队列，因此请先配置好你计划使用的每个频道。

通知应保持简短且以传递信息为主。如果要发送具有独立布局和附件的单个电子邮件（例如订单收据），请直接发送一个 [Mailable](/go/docs/0.x/mail)。

<a id="writing-notifications" name="writing-notifications"></a>
## 编写通知

通知是一个保存其消息所需数据的类型。它的 `Messages` 方法返回一个 `notification.Messages`，其中 `Mail` 字段保存电子邮件，而 `Channels` 字段则保存所有其他频道（例如短信）的消息。你可以将通知存放在诸如 `app/notifications` 的包中，每个通知对应一个文件。

例如，假设你的应用有一个 `Invoice` [模型](/go/docs/0.x/models) 和一个 `InvoicePaidEmail` [Mailable](#mail-messages)。下面这个通知会在账单支付时提醒用户：

```go
// notifications/invoice_paid.go
package notifications

import (
	"fmt"

	"go.laravel.com/notification"
	"go.laravel.com/sms"

	"app/mails"
	"app/models"
)

type InvoicePaid struct {
	Invoice models.Invoice
}

func (n InvoicePaid) Messages(user *models.User) (notification.Messages, error) {
	return notification.Messages{
		Mail: mails.InvoicePaidEmail{Name: user.Name, InvoiceID: n.Invoice.ID},
		Channels: []any{
			sms.Text{Body: fmt.Sprintf("Invoice #%d is paid. Thanks!", n.Invoice.ID)},
		},
	}, nil
}
```

该方法的参数是接收消息的可通知对象（此处为 `*models.User`），其类型决定了通知可以发送给谁。如果也要向团队发送相同的消息，可以再编写第二个通知类型，让它的 `Messages` 方法接收 `*models.Team`，就像 [Slack 示例](#slack-messages) 那样。

在发送任何内容之前，Laravel 会在发送通知的处理器或任务中为每个可通知对象调用一次 `Messages`。`Messages` 不接收 `ctx`，因此无法查询数据库或生成路由 URL。请在发送通知前加载所需的关联模型并构建好所有 URL，并在通知中为它们各自提供一个字段。如果 `Messages` 返回错误，发送操作会在任何消息发出前停止。

<a id="mail-messages" name="mail-messages"></a>
### 邮件消息

`Mail` 保存单个可通知对象接收的电子邮件。它可以是你自定义的 [Mailable](/go/docs/0.x/mail#writing-mailables)，也可以是 `mail.Message`（它本身也是一个 Mailable）。`InvoicePaidEmail` 是一个使用自身的 `Name` 和 `InvoiceID` 渲染 `resources/views/mails/invoice-paid.html` 的 Mailable：

```go
// mails/invoice_paid.go
package mails

import (
	"fmt"

	"go.laravel.com/mail"
)

type InvoicePaidEmail struct {
	Name      string
	InvoiceID int64
}

func (m InvoicePaidEmail) Build() mail.Message {
	return mail.Message{
		Subject: fmt.Sprintf("Invoice #%d is paid", m.InvoiceID),
		View:    "mails.invoice-paid",
		Data:    m,
	}
}
```

Laravel 会自动将邮件收件人设置为可通知对象的 [邮箱地址](#notifiables)，因此 Mailable 中无需指定收件人。如需了解有关视图、主题和附件的更多信息，请参阅 [邮件指南](/go/docs/0.x/mail#writing-mailables)。

<a id="sms-messages" name="sms-messages"></a>
### 短信消息

短信是通知的 `Channels` 中的一个 `sms.Text`。Laravel 会使用你的 `SMS_FROM` 号码发送其中的 `Body`。如需使用其他号码发送，请设置短信的 `From`：

```go
sms.Text{Body: fmt.Sprintf("Invoice #%d is paid.", n.Invoice.ID), From: "+15555550199"}
```

<a id="slack-messages" name="slack-messages"></a>
### Slack 消息

Slack 消息是通知的 `Channels` 中的一个 [`slack.Message`](/go/docs/0.x/slack#writing-messages)，包含诸如区块（section）和按钮（button）等组件。Slack 消息通常发送到团队频道而非单个用户，因此它们位于 `Messages` 方法接收团队对象的通知中。例如，假设你的应用有一个带有 `slack_channel_id` 列的 `Team` 模型。由于 `Messages` 无法生成路由 URL，处理器会使用 `urls.Route(r, "invoices.show", "invoice", invoice.ID)` 构建账单的 URL 并将其传入：

```go
// notifications/team_invoice_paid.go
package notifications

import (
	"go.laravel.com/notification"
	"go.laravel.com/slack"

	"app/models"
)

type TeamInvoicePaid struct {
	Invoice models.Invoice
	URL     string
}

func (n TeamInvoicePaid) Messages(team *models.Team) (notification.Messages, error) {
	amount := slack.Markdownf("$%.2f", float64(n.Invoice.Total)/100)

	return notification.Messages{
		Channels: []any{slack.Message{
			Text: slack.Markdownf("Invoice #%d is paid", n.Invoice.ID),
			Blocks: []slack.Block{
				slack.Section{
					Text:   "Invoice paid.",
					Fields: []slack.Field{{Label: "Amount", Value: amount}},
				},
				slack.Actions{Elements: []slack.Element{
					slack.Button{Label: "View invoice", URL: n.URL},
				}},
			},
		}},
	}, nil
}
```

该消息会发送到团队的 [Slack 路由](#notifiables)。如需配置 Slack 应用以及处理按钮点击事件，请参阅 [Slack 指南](/go/docs/0.x/slack)。

<a id="notifiables" name="notifiables"></a>
## 可通知对象

可通知对象是接收通知的类型，例如 `*models.User` 或 `*models.Team`。对于其支持的每个频道，可通知对象都具有对应的 `MailAddress`、`SMSNumber` 或 `SlackRoute` 方法，用于返回其邮箱地址、电话号码或 [Slack 路由](/go/docs/0.x/slack#routing-notifications)。假设你的 users 表还有一个 `phone` 列（保存 [E.164 格式](/go/docs/0.x/sms#phone-numbers) 的号码或为空），且 teams 表有一个 `slack_channel_id` 列：

```go
// models/user.go
func (u User) MailAddress() mail.Address {
	return mail.Address{Name: u.Name, Email: u.Email}
}

func (u User) SMSNumber() string {
	return u.Phone
}

// models/team.go
func (t Team) SlackRoute() slack.Route {
	return slack.Route{Channel: t.SlackChannelID}
}
```

当其中一个方法返回零值（例如空的电话号码）时，发送操作会为该可通知对象跳过对应频道而不会报错。注册时未填写电话号码的用户仍然可以收到电子邮件。

可通知对象需要为其通知所构建的每一个频道提供相应方法。如果 `User` 没有 `SMSNumber` 方法，那么在发送构建了短信的 `InvoicePaid` 时就会发生 panic，并在错误信息中指出需要实现的接口（此处为 `sms.Notifiable`）。

<a id="sending-notifications" name="sending-notifications"></a>
## 发送通知

要发送通知，请将请求、通知以及可通知对象传递给 `notification.Queue` 或 `notification.Send`。大多数处理器都应该将通知 [加入队列](#queueing-notifications)，这样 HTTP 响应就无需等待外部服务商。下面这个处理器会为账单扣款并通知客户：

```go
// handlers/invoices/pay.go
package invoices

import (
	"go.laravel.com/model"
	"go.laravel.com/notification"
	"go.laravel.com/web"

	"app/models"
	"app/notifications"
)

func Pay(r *web.Request) *web.Response {
	invoice, err := model.FromRoute[models.Invoice](r, "invoice")
	if err != nil {
		return web.Fail(err)
	}
	customer, err := model.Find[models.User](r, invoice.UserID)
	if err != nil {
		return web.Fail(err)
	}

	// Charge the invoice...

	if err := notification.Queue(r, notifications.InvoicePaid{Invoice: invoice}, &customer); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

`Send` 会立即投递消息，并等待每个服务商接收它们。[命令](/go/docs/0.x/console)、任务或监听器会传入其收到的 `ctx` 来代替 `r`。这两个函数都可以接收任意数量的可通知对象；而当你有一个来自查询的模型切片（例如 `[]models.Team`）时，可以直接将其传递给 `notification.QueueAll` 或 `notification.SendAll`：

```go
err := notification.SendAll(ctx, notifications.WeeklySummary{Report: report}, teams)
```

<a id="queueing-notifications" name="queueing-notifications"></a>
### 队列化通知

`Queue` 会通过 [队列工作进程](/go/docs/0.x/queues#running-the-worker) 发送消息，当服务商失败时工作进程会重试每条消息，因此在将通知加入队列前请先启动工作进程。你可以通过 `notification.Delay`、`notification.OnQueue` 或 `notification.OnConnection` 开头，并在调用 `Queue` 之前链式调用其他方法来延迟消息发送以及指定任务所属的队列：

```go
err := notification.OnQueue("notifications").
	Delay(5*time.Minute).
	Queue(r, notifications.InvoicePaid{Invoice: invoice}, &customer)
```

`Queue` 会立即构建并渲染每条消息，因此如果发生模板错误，则不会有任何任务入队。随后，它会为每个可通知对象和每个频道各分发一个任务，就像 [队列邮件](/go/docs/0.x/mail#queueing-mail) 和 [队列短信](/go/docs/0.x/sms#queueing-messages) 那样。3 个用户和 2 个频道会生成 6 个任务，且失败的短信只会重试该短信本身，绝不会重新发送电子邮件。

如果不指定 `OnConnection` 和 `OnQueue`，邮件任务将使用 `MAIL_QUEUE_CONNECTION` 和 `MAIL_QUEUE`，短信任务将使用 `SMS_QUEUE_CONNECTION` 和 `SMS_QUEUE`，而 Slack 及扩展包频道任务将使用默认连接和队列。

如果你在 [数据库事务](/go/docs/0.x/database#transactions) 内部通过传入事务的 `ctx` 来将通知加入队列，Laravel 会等到事务提交后才分发任务。如果事务回滚，已入队的通知会被丢弃，从而确保用户永远不会收到未保存更改的通知。`Send` 不会等待事务提交，因此在事务中发送通知时请使用队列方式。

<a id="on-demand-notifications" name="on-demand-notifications"></a>
### 按需通知

有时你需要通知并非系统模型的对象，例如运维团队的邮箱。`notification.Routes` 是一个可通知对象，它将每个频道名称映射到该频道上的地址。例如，一个导入数据的 [命令](/go/docs/0.x/console) 可以在导入完成时通知运维团队：

```go
ops := notification.Routes{
	"mail":  mail.Addr("ops@example.com", "Operations"),
	"slack": slack.Route{Channel: "C0123ABCDEF"},
}

err := notification.Send(ctx, notifications.ImportFinished{Rows: count}, ops)
```

`"mail"` 使用 `mail.Address`，`"sms"` 使用电话号码字符串，`"slack"` 使用 `slack.Route`。Laravel 会跳过路由中未指定名称的频道。按需发送的通知会以 `notification.Routes` 作为其 `Messages` 方法的参数：

```go
func (n ImportFinished) Messages(ops notification.Routes) (notification.Messages, error) {
	return notification.Messages{
		Mail:     mail.Message{Subject: fmt.Sprintf("Imported %d rows", n.Rows)},
		Channels: []any{slack.Message{Text: slack.Markdownf("Imported %d rows", n.Rows)}},
	}, nil
}
```

<a id="choosing-channels" name="choosing-channels"></a>
## 为每个可通知对象选择频道

默认情况下，可通知对象会在 `Messages` 为其填充的每一个频道上收到消息。不过，你可能希望允许个别用户启用或退订特定频道，或者根据通知中的数据来决定使用哪些频道。由于 `Messages` 会接收可通知对象，因此它可以针对该接收者省略某个频道的消息。例如，假设你的 users 表中有一个在设置页面中配置的 `sms_alerts` 列：

```go
func (n InvoicePaid) Messages(user *models.User) (notification.Messages, error) {
	messages := notification.Messages{
		Mail: mails.InvoicePaidEmail{Name: user.Name, InvoiceID: n.Invoice.ID},
	}

	if user.SMSAlerts && n.Invoice.Total >= 10_000 {
		text := sms.Text{Body: fmt.Sprintf("Invoice #%d is paid.", n.Invoice.ID)}
		messages.Channels = append(messages.Channels, text)
	}

	return messages, nil
}
```

在此示例中，每位用户都会收到电子邮件，而只有开启了短信提醒的用户才会收到短信，且仅在账单金额达到 100 美元或以上时才会发送。

<a id="package-channels" name="package-channels"></a>
## 扩展包频道

你的用户可能希望通过 Laravel 未内置的频道（例如 Discord）接收通知。扩展包可以添加此类频道，而你的通知只需在邮件和短信旁边一并构建该频道的消息即可。

<a id="sending-through-a-package-channel" name="sending-through-a-package-channel"></a>
### 通过扩展包频道发送

要通过扩展包频道发送通知，只需将该频道的消息添加到通知的 `Channels` 中。Laravel 会根据消息类型查找对应的频道。例如，假设 `github.com/example/discord` 扩展包提供了一个将 `discord.Message` 发送到 Webhook URL 的频道：

```go
func (n InvoicePaid) Messages(user *models.User) (notification.Messages, error) {
	return notification.Messages{
		Mail: mails.InvoicePaidEmail{Name: user.Name, InvoiceID: n.Invoice.ID},
		Channels: []any{
			discord.Message{Content: fmt.Sprintf("Invoice #%d is paid.", n.Invoice.ID)},
		},
	}, nil
}
```

可通知对象需要实现该扩展包的 `discord.Notifiable` 接口，其 `DiscordWebhookURL` 方法用于返回 Webhook URL。假设你的 users 表中有一个可空的 `discord_webhook_url` 列：

```go
// models/user.go
func (u User) DiscordWebhookURL() string {
	if u.DiscordWebhook == nil {
		return ""
	}

	return *u.DiscordWebhook
}
```

与内置频道一样，只要 `DiscordWebhookURL` 返回一个 URL，用户就会收到 Discord 消息。要让用户能够 [选择自己的频道](#choosing-channels)，只需为关闭了该功能的用户将 Discord 消息从 `Channels` 中省略即可。

<a id="writing-a-channel" name="writing-a-channel"></a>
### 编写频道

一个频道包含名称、可通知对象为提供路由而实现的方法，以及一个将单条消息发送到单个路由并在服务商接收后返回的发送函数。`notification.NewChannel` 会基于这三部分构建一个频道。下面是该扩展包提供的 Discord 频道实现，它使用 Laravel 的 [HTTP 客户端](/go/docs/0.x/http-client) 提交每条消息：

```go
// Package discord sends Laravel notifications to Discord webhooks.
package discord

import (
	"context"
	"errors"

	"go.laravel.com/httpclient"
	"go.laravel.com/notification"
)

// Notifiable receives Discord notifications at a webhook URL.
type Notifiable interface {
	DiscordWebhookURL() string
}

// Message is a Discord message.
type Message struct {
	Content string `json:"content"`
}

// Validate checks the message against Discord's limits.
func (m Message) Validate() error {
	if len([]rune(m.Content)) > 2000 {
		return errors.New("a Discord message holds at most 2,000 characters")
	}

	return nil
}

// Channel sends Discord messages to each notifiable's webhook URL.
var Channel = notification.NewChannel("discord", Notifiable.DiscordWebhookURL, send)

func send(ctx context.Context, webhookURL string, message Message) error {
	_, err := httpclient.JSON(message).EnsureSuccessful().Post(ctx, webhookURL)

	return err
}
```

发送函数的参数类型即成为该频道的路由类型和消息类型。队列任务会将这两者存储为 JSON，因此它们必须支持编码为 JSON 并反序列化回来，就像字符串和带有 `json` 标签的结构体那样。发送函数会接收工作进程或发送方的 `ctx`，因此它可以读取配置以及应用服务（例如 API 令牌）。

当消息类型包含 `Validate() error` 方法时（如上面的 `Message`），Laravel 会在通知构建每条消息时调用该方法。这样，会被服务商拒绝的消息就会在发送代码以及你的测试中直接失败，而不是等到队列工作进程执行时才失败。你可以用它来校验服务商文档中规定的限制，例如 Discord 的 2,000 个字符上限。

当发送函数失败时，队列任务会进行重试，除非该错误拥有返回 true 的 `Permanent() bool` 方法。`EnsureSuccessful` 针对已删除 Webhook 返回的 `404` 错误已经内置了该方法，因此上述 Discord 频道无需编写额外代码即可停止重试。

当你为扩展包频道将通知加入队列时，Laravel 会在队列任务中记录频道名称（此处为 `"discord"`），以便工作进程知道应调用哪个频道的发送函数。一旦你的扩展包投入使用，请保持该名称不变，以确保已在队列中的任务能够继续运行。

扩展包会在其 `Register` 方法中注册该频道，之后所有安装了该扩展包的应用都可以通过它发送通知：

```go
func (p *Package) Register(app *laravel.Registrar) error {
	app.NotificationChannels(Channel)

	return nil
}
```

如果你是在自己的应用内部编写频道，则应在 `bootstrap/app.go` 的应用选项中列出它，例如 `NotificationChannels: []notification.Channel{discord.Channel}`。当两个频道共享相同的名称或消息类型时，应用将无法启动。
<a id="testing" name="testing"></a>
## 测试

大多数测试应当检查你的代码是否发送了通知，而不是检查服务商是否成功投递。`notificationtest.Fake` 会记录通知而不是实际发送它们。构建客户端后，将其传给 `notificationtest.New`，该函数会将 fake 安装到客户端的应用程序中。该 fake 仍会像真实发送那样构建、渲染并校验每条消息，因此模板错误或过长的 Discord 消息都会导致测试失败：

```go
package feature_test

import (
	"fmt"
	"testing"

	"go.laravel.com/model"
	"go.laravel.com/notificationtest"

	"app/models"
	"app/notifications"
	"app/tests"
)

func TestPayingAnInvoiceNotifiesTheCustomer(t *testing.T) {
	client := tests.New(t)
	sent := notificationtest.New(client)

	customer := models.User{Name: "Taylor", Email: "taylor@laravel.com"}
	if err := model.Create(client.Context(), &customer); err != nil {
		t.Fatal(err)
	}

	invoice := models.Invoice{UserID: customer.ID, Total: 120_000}
	if err := model.Create(client.Context(), &invoice); err != nil {
		t.Fatal(err)
	}

	client.Post(fmt.Sprintf("/invoices/%d/pay", invoice.ID), nil).AssertRedirectBack()

	sent.AssertSentTo(&customer, func(paid notificationtest.Sent[notifications.InvoicePaid]) bool {
		return paid.Notification.Invoice.ID == invoice.ID && paid.Mail != nil
	})
}
```

该 fake 会为每个可通知对象记录一条 `notificationtest.Sent`。其 `Notification` 字段是原始通知，`Queued` 字段则告诉你该通知是被放入队列而不是直接发送。你还可以在其 `Mail` 字段中检查渲染后的邮件，并使用 `Mailable` 提取构建该邮件的 mailable：

```go
sent.AssertSentTo(&customer, func(paid notificationtest.Sent[notifications.InvoicePaid]) bool {
	if !paid.Queued || paid.Mail == nil {
		return false
	}
	email, ok := paid.Mailable[mails.InvoicePaidEmail]()

	return ok &&
		paid.Mail.Subject == fmt.Sprintf("Invoice #%d is paid", invoice.ID) &&
		email.Name == customer.Name
})
```

当可通知对象未收到邮件时，`Mail` 为 `nil`。对于其他所有频道，`Message` 会返回可通知对象收到的消息；如果该频道被跳过，则返回 `false`。例如，上面的 Taylor 没有电话号码，因此没有发送短信。对于有电话号码的客户，可以这样检查短信内容：

```go
sent.AssertSentTo(&customer, func(paid notificationtest.Sent[notifications.InvoicePaid]) bool {
	text, ok := paid.Message[sms.Text]()

	return ok && strings.Contains(text.Body, "Thanks!")
})
```

要检查 Slack 或扩展包频道消息，请在调用 `Message` 时一并传入该消息的类型：

```go
sent.AssertSentTo(&team, func(paid notificationtest.Sent[notifications.TeamInvoicePaid]) bool {
	message, ok := paid.Message[slack.Message]()

	return ok && strings.Contains(string(message.Text), fmt.Sprintf("Invoice #%d", invoice.ID))
})

sent.AssertSentTo(&customer, func(paid notificationtest.Sent[notifications.InvoicePaid]) bool {
	message, ok := paid.Message[discord.Message]()

	return ok && strings.Contains(message.Content, fmt.Sprintf("Invoice #%d", invoice.ID))
})
```

fake 的断言方法接收通知的类型。`AssertSent` 和 `AssertSentTo` 还可以接收可选的匹配函数，该函数会接收每条 `notificationtest.Sent`；当你传入匹配函数时，Go 会像上面的示例那样从中推断出类型。如果没有传入匹配函数，则需要显式指定类型，例如 `sent.AssertSentTo[notifications.InvoicePaid](&customer)`。该 fake 提供以下断言方法：

| 方法 | 断言内容或返回值 |
| --- | --- |
| `AssertSent[T](match...)` | 类型为 `T` 的通知至少被发送或入队一次，且在传入 `match` 时满足匹配条件 |
| `AssertSentTo[T](notifiable, match...)` | 类型为 `T` 的通知被发送或入队给了该可通知对象，且在传入 `match` 时满足匹配条件 |
| `AssertNotSentTo[T](notifiable)` | 没有类型为 `T` 的通知被发送或入队给该可通知对象 |
| `AssertSentTimes[T](count)` | 类型为 `T` 的通知恰好送达了 `count` 个可通知对象 |
| `AssertNotSent[T]()` | 没有类型为 `T` 的通知被发送或入队 |
| `AssertNothingSent()` | 没有任何通知被发送或入队 |
| `Sent[T]()` | 按顺序返回每个包含对应通知的 `notificationtest.Sent`（类型为 `T`） |

该 fake 通过可通知对象的地址和路由来区分它们，因此测试中自己的 `customer` 能够匹配处理器加载的用户。它会直接记录入队通知而不会真正将其放入队列，所以测试不需要工作进程；而在事务中入队的通知会在事务提交时被记录。可以使用 `Queued` 字段来区分直接发送和入队的通知。

当通知 fake 处于激活状态时，通知不会到达 [邮件 fake](/go/docs/0.x/mail#testing) 或 [短信 fake](/go/docs/0.x/sms#testing)。如果不启用它，这些 fake 会将通知消息与你的其他邮件和短信一起记录下来。
