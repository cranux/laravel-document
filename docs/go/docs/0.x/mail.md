# 邮件

- [简介](#introduction)
- [配置](#configuration)
    - [邮件发送器](#mailers)
    - [Resend](#resend)
        - [模板与主题](#transport-options)
    - [Amazon SES](#amazon-ses)
    - [故障转移](#failing-over)
    - [自定义邮件发送器](#defining-your-own-mailers)
- [编写 Mailable](#writing-mailables)
    - [消息对象](#the-message)
- [邮件视图](#mail-views)
    - [邮件组件](#mail-components)
    - [纯文本版本](#plain-text-versions)
    - [自定义布局](#customizing-the-layout)
    - [自定义组件](#customizing-the-components)
    - [预览邮件](#previewing-mail)
- [发送邮件](#sending-mail)
    - [收件人](#recipients)
    - [队列发送邮件](#queueing-mail)
    - [后台发送](#sending-in-the-background)
- [附件](#attachments)
    - [内联图片](#inline-images)
- [链路追踪与日志记录](#tracing-and-logging)
- [编写传输驱动](#writing-a-transport)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

大多数应用程序都需要向用户发送电子邮件，例如在订单发货时发送确认邮件，或发送重置忘记密码的链接。借助 `mail` 包，你可以将每种类型的邮件表示为一个 Mailable——即一个通过 `Build` 方法返回待发送消息的类型，并以邮件[视图](/go/docs/0.x/views)作为其正文。然后，你可以通过 Resend、Amazon SES 或[你自行编写的传输驱动](#writing-a-transport)来投递邮件。

<a id="configuration" name="configuration"></a>
## 配置

邮件配置用于指定默认的邮件发送器（Mailer）、发件人以及各个邮件发送器本身。要开始使用，请在 `.env` 中设置以下环境变量：

| 环境变量 | 配置项 | 默认值 |
| --- | --- | --- |
| `MAIL_MAILER` | 默认邮件发送器 | `log` |
| `MAIL_FROM_ADDRESS`, `MAIL_FROM_NAME` | 未单独指定发件人时所有邮件的发件人 | `hello@example.com`，名称取自 `APP_NAME` |
| `MAIL_QUEUE_CONNECTION`, `MAIL_QUEUE` | [队列邮件](#queueing-mail)投递的目标位置 | 队列的默认连接，以及该连接的默认队列 |
| `MAIL_LOGO_URL` | [邮件页眉](#mail-views)中的图片 | 无，因此页眉会显示 `APP_NAME` |

<a id="mailers" name="mailers"></a>
### 邮件发送器

邮件发送器是一种具名的邮件发送方式，例如通过 Resend 或 Amazon SES 发送。除非发送邮件的代码指定了其他邮件发送器，否则每封邮件都会通过 `MAIL_MAILER` 所选定的邮件发送器发送。Laravel 内置了以下邮件发送器：

| 邮件发送器 | 描述 |
| --- | --- |
| `resend` | 通过 [Resend API](#resend) 发送。 |
| `ses` | 通过 [Amazon SES](#amazon-ses) 发送。 |
| `log` | 将每封邮件写入应用日志，而不是实际发送。 |
| `failover` | 在[故障转移](#failing-over)时按顺序尝试各邮件发送器，直至有一个成功。 |

默认使用的邮件发送器是 `log`，因此新创建的应用程序在你选择邮件服务商之前不会实际发送任何邮件。请在本地开发期间保留此设置。它会以 `info` 级别记录每封邮件的发件人、收件人、主题和纯文本正文，并以 `debug` 级别记录 HTML 正文，方便你查看应用程序本应发送的内容。

有时，某类邮件需要通过不同的服务商发送，例如回执邮件通过 SES 发送，而其余邮件通过 Resend 发送。要通过非默认的邮件发送器发送单封邮件，请改用 `mail.Use` 并传入邮件发送器名称作为起始调用，而不是 `mail.To`：

```go
err := mail.Use("ses").To(customer).Send(r, mails.OrderShipped{Order: order})
```

<a id="resend" name="resend"></a>
### Resend

[Resend](https://resend.com) 只需要一个 API 密钥即可使用，因此它是从 `log` 邮件发送器切换到真实发送邮件的最快捷途径。将 `RESEND_API_KEY` 设置为你的 API 密钥，并选择该邮件发送器：

```ini
MAIL_MAILER=resend
RESEND_API_KEY=re_123
```

<a id="transport-options" name="transport-options"></a>
#### 模板与主题

Resend 支持将邮件设计存储为托管模板，并允许收件人按主题（Topic）退订。`mail/resend` 包将这两项作为选项提供，且仅由 `resend` 传输驱动读取。你可以在消息的 `Options` 中列出它们：

```go
import (
	"go.laravel.com/mail"
	"go.laravel.com/mail/resend"
)

welcome := mail.Message{
	Subject: "Welcome to Acme",
	Options: []mail.TransportOption{
		resend.Template{
			ID:        "welcome",
			Variables: map[string]any{"CTA_LINK": "https://acme.test/start"},
		},
	},
}

changelog := mail.Message{
	Subject: "What's new in October",
	View:    "mails.changelog",
	Data:    "October",
	Options: []mail.TransportOption{resend.Topic{ID: "product-updates"}},
}
```

由于 Resend 模板会提供邮件正文，因此第一条消息没有设置 `View`、`HTML` 或 `Text`。其他传输驱动会忽略 Resend 的选项，因此模板邮件在 SES 上会因缺少可发送的正文而失败。

<a id="amazon-ses" name="amazon-ses"></a>
### Amazon SES

要通过 Amazon SES 发送邮件，请选择 `ses` 邮件发送器并使用 `AWS_DEFAULT_REGION` 指定你的区域。`SES_CONFIGURATION_SET` 为可选项，设置后每封邮件都会使用该配置集（Configuration Set）发送：

```ini
MAIL_MAILER=ses
AWS_DEFAULT_REGION=us-east-1
SES_CONFIGURATION_SET=transactional
```

`ses` 邮件发送器会读取 `AWS_ACCESS_KEY_ID`、`AWS_SECRET_ACCESS_KEY` 和 `AWS_SESSION_TOKEN`。如果未提供这些变量，它会像 [S3 磁盘](/go/docs/0.x/filesystem#aws-credentials)那样查找凭证，例如 `AWS_PROFILE` 指定的配置文件，或 EC2 实例、ECS 任务、EKS Pod 上服务器的 IAM 角色。SES 仅支持从你已在其平台上验证过的邮箱地址和域名发送邮件。

<a id="failing-over" name="failing-over"></a>
### 故障转移

当你的邮件服务商发生故障时，故障转移邮件发送器会通过备用发送器发送邮件。内置的 `failover` 邮件发送器会先尝试 `resend`，再尝试 `ses`，并在某一个失败后记录一条警告日志，然后继续尝试下一个。要使用它，请将其选为默认邮件发送器：

```ini
MAIL_MAILER=failover
```

若要按不同的顺序或在不同的邮件发送器之间进行故障转移，请在 `bootstrap/app.go` 中选项的 [`configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)里按顺序列出它要尝试的邮件发送器：

```go
// bootstrap/app.go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Mail.Failover = []string{"ses", "resend"}
}
```

<a id="defining-your-own-mailers" name="defining-your-own-mailers"></a>
### 自定义邮件发送器

当你在默认发送器之外还需要另一个邮件发送器时（例如用于发送营销邮件的第二个 Resend 账号），请在 `bootstrap/app.go` 中选项的 `Register` 函数里以你发送时将使用的名称注册它。从 `app.Env()` 读取凭证可以兼容测试中的 `.env.testing` 和 `laraveltest.Env`：

```go
// bootstrap/app.go
func Options() laravel.Options {
	return laravel.Options{
		Register: func(app *laravel.Registrar) error {
			app.Mailer("marketing", &resend.Transport{
				Key: app.Env().String("RESEND_MARKETING_KEY", ""),
			})

			return nil
		},
		// ...
	}
}
```

随后你就可以按名称通过该邮件发送器发送邮件，例如 `mail.Use("marketing").To(user).Queue(r, mails.Changelog{})`。若要为 Laravel 未内置的服务商添加邮件发送器，请[自行编写传输驱动](#writing-a-transport)。

<a id="writing-mailables" name="writing-mailables"></a>
## 编写 Mailable

Mailable 是表示一类电子邮件的类型，通常放置在应用程序的 `mails` 包中。它的 `Build` 方法会返回待发送的 `mail.Message`。例如，假设你的应用程序有一个 `Order` [模型](/go/docs/0.x/models)：

```go
// mails/order_shipped.go
package mails

import (
	"fmt"

	"go.laravel.com/mail"

	"app/models"
)

type OrderShipped struct {
	Order models.Order
}

func (m OrderShipped) Build() mail.Message {
	return mail.Message{
		Subject: fmt.Sprintf("Order #%d has shipped", m.Order.ID),
		View:    "mails.order-shipped",
		Data:    m,
	}
}
```

`View` 指定邮件的视图名称，因此 `mails.order-shipped` 会渲染 `resources/views/mails/order-shipped.html`。`Data` 是视图要展示的数据。传入 Mailable 本身可以让视图按字段名读取各个字段，例如 `{{.Order.ID}}`。

Laravel 会将该视图渲染为邮件的 HTML 正文，并自动根据它生成对应的[纯文本版本](#plain-text-versions)，这样邮件客户端和垃圾邮件过滤器无需你维护两套模板就能同时收到两种格式。

发送邮件的代码会填充 Mailable 的字段，而当该代码调用 `Send` 或 `Queue` 时，Laravel 会调用 `Build`。`Build` 不接收 `ctx`，因此请改在视图中构建 URL，视图中的 `route` 和 `url` 与你在其他视图中的用法相同。

Mailable 也可以在其消息中指定自己的收件人和附件，例如始终发送给对应用户的发票邮件。`To`、`CC`、`BCC` 和 `ReplyTo` 接收[邮件地址](#recipients)，而 `Attachments` 接收[附件](#attachments)：

```go
type InvoicePaid struct {
	User   models.User
	Number int
	PDF    []byte
}

func (m InvoicePaid) Build() mail.Message {
	return mail.Message{
		To:      []mail.Address{m.User.MailAddress()},
		Subject: fmt.Sprintf("Invoice #%d", m.Number),
		View:    "mails.invoice-paid",
		Data:    m,
		Attachments: []mail.Attachment{
			mail.AttachData(m.PDF, fmt.Sprintf("Invoice-%d.pdf", m.Number)),
		},
	}
}
```

<a id="the-message" name="the-message"></a>
### 消息对象

`mail.Message` 保存了关于一封邮件的所有信息，Mailable 只需设置该邮件所需的字段即可：

| 字段 | 设置内容 |
| --- | --- |
| `From` | 发件人，用于替代 `MAIL_FROM_ADDRESS` 和 `MAIL_FROM_NAME`。 |
| `ReplyTo` | 回复邮件发送到的地址。 |
| `To`, `CC`, `BCC` | 收件人，会追加到发送代码所指定的收件人列表中。 |
| `Subject` | 邮件主题。 |
| `View` | 用于渲染 HTML 正文的视图名称，同时也会基于该视图生成纯文本正文。 |
| `Data` | `View` 和 `TextView` 展示的数据。 |
| `TextView` | 用于渲染纯文本正文的 [`.txt` 视图](#plain-text-versions)名称，以替代自动生成的纯文本正文。 |
| `HTML` | 你自行构建的 HTML 正文（例如使用 Markdown 渲染器生成），适用于不使用 `View` 的邮件。 |
| `Text` | 纯文本正文，用于替代自动生成的纯文本正文。若只设置 `Text` 而不设置 `View`，邮件将仅包含纯文本正文。 |
| `Attachments` | 要[附加的文件](#attachments)。 |
| `Inline` | 按内容 ID 引用的[内联图片](#inline-images)。 |
| `Headers` | 自定义邮件头，例如 `List-Unsubscribe`。 |
| `Tags` | 邮件服务商随邮件存储的名称与值，用于过滤和 Webhook。 |
| `Options` | 特定邮件服务商的选项，例如 [Resend 模板](#transport-options)。 |

由于 `mail.Message` 本身也是一个 Mailable，你可以无需定义专门的类型就快速发送一次性邮件，例如在夜间数据导入完成时向运维团队发送通知：

```go
err := mail.To(mail.Addr("ops@example.com")).Send(ctx, mail.Message{
	Subject: "Import finished",
	Text:    "The nightly import finished.",
})
```

<a id="mail-views" name="mail-views"></a>
## 邮件视图

邮件视图是位于 `resources/views` 中的 `html/template` 文件，与你应用程序中的其他[视图](/go/docs/0.x/views)相同。渲染 `mail::layout` 会将你的邮件包裹在 Laravel 的响应式布局中，该布局包含一个展示你的 Logo 或链接到 `APP_URL` 的 `APP_NAME` 的页眉，以及一个页脚。请将邮件正文放在布局的 `content` 块中：

```html
<!-- resources/views/mails/order-shipped.html -->

{{template "mail::layout" .}}

{{define "content"}}
<h1>Your order shipped</h1>
<p>
    Thanks for shopping with us! We've packed up order #{{.Order.ID}} and handed it
    to the carrier.
</p>
<p>
    Use the tracking link below for the latest updates. It may take a few hours for
    the first scan to appear.
</p>

{{template "mail::panel" (render "delivery" .)}}

{{template "mail::button" (dict
    "Label" "Track your order"
    "URL" (route "orders.show" "order" .Order.ID)
)}}
{{end}}

{{define "delivery"}}<strong>Estimated delivery</strong><br>{{.Order.ETA}}{{end}}
```

邮件经常在任务或命令中发出，因此即使是由处理器发送邮件，邮件视图也是在没有请求上下文的情况下渲染的。你仍然可以使用 `route`、`url` 和 `config`，其中的 URL 会以 `APP_URL` 开头。而读取请求的函数（例如 `old`、`csrfField` 和 `session`）会导致渲染失败。

要在页眉中显示你的 Logo，请将 `MAIL_LOGO_URL` 设置为公开可访问的 URL。请使用高度为 64 像素、宽度不超过 400 像素的 PNG 图片，因为 Gmail 和 Outlook 不会显示 SVG 图片。

<a id="mail-components" name="mail-components"></a>
### 邮件组件

![包含预计送达日期范围和“跟踪订单”按钮的订单发货邮件](images/mail-order-shipped.webp)

Laravel 内置的邮件组件为你的邮件提供了简洁现代的设计，适用于大多数应用程序，并省去了你自己编写棘手的邮件 HTML 和内联样式的麻烦。每个组件只接收一个值，因此如上图所示，请使用 `dict` 向按钮传入配置，并使用 `render` 向包裹内容的组件传入你自己的模板块：

| 组件 | 显示效果 |
| --- | --- |
| `{{template "mail::button" (dict "Label" "Pay" "URL" .URL)}}` | 样式为按钮的链接：默认为黑色，添加 `"Secondary" true` 时为带边框的白色。添加 `"Align" "center"` 或 `"Align" "right"` 可调整对齐方式。 |
| `{{template "mail::panel" (render "eta" .)}}` | 用于突出显示内容的方框面板。 |
| `{{template "mail::table" (render "items" .)}}` | HTML `<table>` 的外层容器。 |
| `{{template "mail::subcopy" (render "link" .)}}` | 位于正文下方的小字附注。请将其放在 `subcopy` 块中。 |
| `{{template "mail::header"}}` | `mail::layout` 所显示的页眉行。 |
| `{{template "mail::footer" "Acme Inc."}}` | `mail::layout` 所显示的页脚。 |

`render` 会使用你传入的值运行视图中自定义的 `{{define}}` 块，并返回该块的 HTML。例如，表格组件所包裹的块可以遍历订单的商品列表：

```html
{{template "mail::table" (render "items" .)}}

{{define "items"}}
<table>
<tr><th>Item</th><th>Qty</th><th>Amount</th></tr>
{{range .Order.Items}}<tr><td>{{.Name}}</td><td>{{.Qty}}</td><td>{{.Amount}}</td></tr>{{end}}
</table>
{{end}}
```

`mail::layout` 包含以下块：

| 块 | 内容 | 默认值 |
| --- | --- | --- |
| `content` | 邮件正文 | 空 |
| `subcopy` | 小字附注，例如按钮对应的 URL | 空 |
| `header` | 页眉行 | `{{template "mail::header"}}` |
| `footer` | 页脚 | `© {{config.App.Name}}. All rights reserved.` |
| `head` | `<head>` 中的额外标签 | 空 |

该布局通过 `config` 读取你的应用程序名称、URL 和 Logo，例如 `{{config.App.Name}}`，你自己的邮件视图也可以这样做。

<a id="plain-text-versions" name="plain-text-versions"></a>
### 纯文本版本

有些用户以纯文本格式阅读邮件，而且当邮件包含纯文本正文时，垃圾邮件过滤器也会更加信任该邮件。Laravel 会使用简化后的组件标记第二次渲染视图，并将生成的 HTML 转换为纯文本，从而为每封邮件生成纯文本正文。上述订单邮件会变为：

```text
Acme: https://acme.test

Your order shipped
==================

Thanks for shopping with us! We've packed up order #42 and handed it to the carrier.

Use the tracking link below for the latest updates. It may take a few hours for the first scan to appear.

    Estimated delivery
    November 27–30

Track your order: https://acme.test/orders/42

© Acme. All rights reserved.
```

在第二次渲染期间，`isText` 为 true，因此你自己的视图可以省略纯文本中不需要的标记，例如 `{{if not isText}}<img src="https://acme.test/images/hero.png" alt="">{{end}}`。

如果你更希望自己编写纯文本正文，请添加一个同名的 `.txt` 视图，例如 `resources/views/mails/order-shipped.txt`，并将消息的 `TextView` 设置为 `mails.order-shipped`。`text/template` 会渲染该文件且不进行任何转义，因此 `&` 和 `<` 会按原样显示：

```text
Your order #{{.Order.ID}} shipped, and arrives {{.Order.ETA}}.

Track it at {{route "orders.show" "order" .Order.ID}}
```

如果纯文本正文完全不需要视图，请直接设置消息的 `Text`。

<a id="customizing-the-layout" name="customizing-the-layout"></a>
### 自定义布局

要为每封邮件提供相同的页脚、页眉或额外的 CSS，请编写你自己的基础视图。渲染 `mail::layout` 并定义你想修改的块：

```html
<!-- resources/views/mails/base.html -->

{{template "mail::layout" .}}

{{define "footer"}}{{template "mail::footer" (render "preferences" .)}}{{end}}

{{define "preferences"}}Acme Inc. · <a href="{{url "/settings/email"}}">Email preferences</a>{{end}}

{{define "head"}}<style>.content h1 { font-size: 20px; }</style>{{end}}
```

然后渲染你的基础视图，而不是 `mail::layout`：

```html
<!-- resources/views/mails/order-shipped.html -->

{{template "mails.base" .}}

{{define "content"}}
<h1>Your order shipped</h1>

{{template "mail::button" (dict
    "Label" "Track your order"
    "URL" (route "orders.show" "order" .Order.ID)
)}}
{{end}}
```

若只想针对单封邮件修改某个块，请改在该邮件的视图中定义该块。自动生成的纯文本正文也会使用你的自定义块。`head` 块中的 CSS 可以重新设置标题、段落、链接、列表和表格的样式。但它无法修改组件的颜色，因为部分邮件客户端会忽略 `<style>` 块，所以组件采用了内联样式。若要修改组件样式，请[复制组件](#customizing-the-components)。

<a id="customizing-the-components" name="customizing-the-components"></a>
### 自定义组件

要修改组件或布局本身，请将 Laravel 的视图复制到 `resources/views/vendor/mail/` 目录中，然后编辑你的副本。`vendor:publish` 命令可以复制单个组件，例如按钮：

```shell
laravel vendor:publish mail button
```

不带组件名称运行该命令则会复制所有组件和布局。此后，无论哪封邮件使用该组件（包括 Laravel 自带的密码重置邮件和邮箱验证邮件），Laravel 都会渲染你的副本；而对于你未复制的视图，Laravel 会继续使用自带的视图：

| Laravel 视图 | 你的副本 |
| --- | --- |
| `mail::button` | `resources/views/vendor/mail/button.html` |
| `mail::layout` | `resources/views/vendor/mail/layout.html` |

每个组件的视图中都包含一个 `{{if isText}}` 分支，用于在纯文本渲染时输出该组件的标记，例如按钮的标签文字和 URL。修改组件的 HTML 时，请保留该分支。

<a id="outlook" name="outlook"></a>
> [!NOTE]
> 由于 `html/template` 会移除 HTML 注释，请使用 `{{mso ...}}` 来输出 Outlook 条件注释（`<!--[if mso]>...<![endif]-->`）。`mso` 会输出未经转义的标记，因此只能传入在视图中编写的字面量字符串，切勿传入用户数据。

<a id="previewing-mail" name="previewing-mail"></a>
### 预览邮件

在设计邮件时，你可以在浏览器中直接预览而无需实际发送。`mail.Render` 会返回传输驱动将要接收的 `*mail.Email`，因此你可以注册一个仅在本地环境中生效的路由来返回邮件的 HTML：

```go
// handlers/mailpreview/mailpreview.go
package mailpreview

import (
	"go.laravel.com/mail"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/mails"
	"app/models"
)

func OrderShipped(r *web.Request) *web.Response {
	order, err := model.FromRoute[models.Order](r, "order")
	if err != nil {
		return web.Fail(err)
	}

	email, err := mail.Render(r, mails.OrderShipped{Order: order})
	if err != nil {
		return web.Fail(err)
	}

	return web.HTML(email.HTML)
}
```
<a id="sending-mail" name="sending-mail"></a>
## 发送邮件

要发送 Mailable，请使用 `mail.To` 指定收件人，然后调用 `Queue` 或 `Send`。大多数处理器都应该将邮件加入队列，这样响应无需等待邮件服务商处理，并且队列工作进程可以在发送失败时进行重试。例如，下面这个处理器会在订单发货时向客户发送邮件：

```go
package orders

import (
	"go.laravel.com/mail"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/mails"
	"app/models"
)

func Ship(r *web.Request) *web.Response {
	order, err := model.FromRoute[models.Order](r, "order")
	if err != nil {
		return web.Fail(err)
	}

	customer, err := model.Find[models.User](r, order.UserID)
	if err != nil {
		return web.Fail(err)
	}

	// Ship the order...

	if err := mail.To(customer).Queue(r, mails.OrderShipped{Order: order}); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("orders.show", "order", order.ID)
}
```

[队列任务](/go/docs/0.x/queues)、[命令行命令](/go/docs/0.x/console)或应用程序更深层的函数也可以像这个处理器一样发送邮件，只需将 `r` 替换为它们接收到的 `ctx` 即可。

这两个方法都会在返回前渲染并校验邮件，因此如果视图渲染失败、地址无效或缺少收件人，都会在数据到达邮件服务商之前直接在调用处返回错误：

- **`Queue`** 会将渲染后的邮件推送到你的[队列](#queueing-mail)并立即返回，随后由队列工作进程负责投递，其重试机制在进程崩溃或重新部署后依然有效。
- **`Send`** 会立即投递邮件并等待邮件服务商响应，当服务商拒收邮件时返回其错误。Laravel 不会自动重试失败的 `Send` 调用，因此请在命令行命令中或自带重试机制的任务中使用 `Send`：

```go
err := mail.To(customer).Send(ctx, mails.OrderShipped{Order: order})
```

如果 Mailable 已经在其消息中指定了收件人（如 [`InvoicePaid`](#writing-mailables) 所示），你可以省略 `mail.To`，直接将 Mailable 传递给 `mail.Queue` 或 `mail.Send`：

```go
err := mail.Queue(r, mails.InvoicePaid{User: user, Number: 42, PDF: pdf})
```

<a id="recipients" name="recipients"></a>
### 收件人

`To`、`CC` 和 `BCC` 接受任意数量带有 `MailAddress` 方法的值，例如 `mail.Address`。在 `models/user.go` 中为你的 `User` 模型添加该方法，即可直接传入用户实例：

```go
// models/user.go
func (u User) MailAddress() mail.Address {
	return mail.Address{Name: u.Name, Email: u.Email}
}
```

请为其他需要接收邮件的模型也各自实现 `MailAddress` 方法，例如通过账单邮箱接收发票的团队模型。对于字面量邮箱地址，可以使用 `mail.Addr(email, name...)` 来构造 `mail.Address`。每次调用都会追加收件人并返回一个新的邮件发送器，因此你可以链式调用这些方法，也可以保留一个邮件发送器实例向同一批人发送多封邮件：

```go
mail.To(user)
mail.To(mail.Addr("taylor@laravel.com", "Taylor Otwell"))
mail.To(
	mail.Addr("taylor@laravel.com"),
	mail.Addr("james@laravel.com"),
)
mail.To(user).
	CC(mail.Addr("sales@example.com")).
	BCC(mail.Addr("audit@example.com"))
```

已登录的用户是 `*models.User` 类型，同样具备该方法，因此处理器可以直接向该用户发送邮件。例如，假设你的应用程序定义了一个 `Welcome` Mailable：

```go
func ResendWelcome(r *web.Request) *web.Response {
	if err := mail.To(models.CurrentUser(r)).Queue(r, mails.Welcome{}); err != nil {
		return web.Fail(err)
	}

	return web.Text("We've sent the welcome email again.")
}
```

<a id="queueing-mail" name="queueing-mail"></a>
### 邮件入队

`Queue` 会通过[队列工作进程](/go/docs/0.x/queues#running-the-worker)发送邮件，并在服务商发送失败时进行重试。入队的邮件会发送到由 `MAIL_QUEUE_CONNECTION` 和 `MAIL_QUEUE` 指定的连接与队列。在调用 `Queue` 之前，你可以设置邮件的延迟发送时间，并指定其任务所属的队列。以上述 `Ship` 处理器为例：

```go
err := mail.To(customer).
	Delay(10*time.Minute).
	OnConnection("redis").
	OnQueue("mail").
	Queue(r, mails.OrderShipped{Order: order})
```

Laravel 会在邮件入队时完成渲染，并使用你的应用密钥对其进行加密，因此密码重置链接等敏感信息在队列中是安全的。工作进程最多会尝试三次，重试间隔依次为 10 秒和 1 分钟。当服务商永久拒收该邮件时（例如邮箱地址不存在），任务会直接标记为失败而不再重试，并由 `laravel queue:failed` 列出。与所有队列任务一样，使用事务 `ctx` 入队的邮件会等待[事务](/go/docs/0.x/queues#jobs-and-database-transactions)提交后再执行，若事务回滚则会将其丢弃。

邮件内容在入队时即已固定，因此延迟发送的邮件呈现的是入队时的订单状态。如果邮件必须展示实际发送时的最新数据，请自行分发一个加载数据并调用 `Send` 的[队列任务](/go/docs/0.x/queues)：

```go
// jobs/send_delivery_update.go
package jobs

import (
	"context"

	"go.laravel.com/mail"
	"go.laravel.com/model"

	"app/mails"
	"app/models"
)

type SendDeliveryUpdate struct {
	OrderID int64
}

func (j SendDeliveryUpdate) Handle(ctx context.Context) error {
	order, err := model.Find[models.Order](ctx, j.OrderID)
	if err != nil {
		return err
	}

	customer, err := model.Find[models.User](ctx, order.UserID)
	if err != nil {
		return err
	}

	return mail.To(customer).Send(ctx, mails.OrderShipped{Order: order})
}
```

<a id="sending-in-the-background" name="sending-in-the-background"></a>
### 后台发送

如果你想在不等待邮件服务商响应、且不运行队列工作进程的情况下发送邮件，可以将其作为[后台任务](/go/docs/0.x/context#background-work)来发送。对于上述 `Ship` 处理器，这样可以让处理器直接返回而无需等待服务商：

```go
r.Background(func(ctx context.Context) error {
	return mail.To(customer).Send(ctx, mails.OrderShipped{Order: order})
})

return web.RedirectRoute("orders.show", "order", order.ID)
```

在[数据库事务](/go/docs/0.x/database#transactions)中，后台发送会在事务提交后启动，若事务回滚则会将其丢弃。Laravel 会报告发送失败的错误，并且服务器在关闭时会等待所有后台发送完成。不过，后台任务不会持久化存储到任何地方，因此发送失败不会重试，进程崩溃也会导致邮件丢失。对于必须送达的邮件，请使用 [`Queue`](#queueing-mail)。

> [!NOTE]
> `Queue` 会自动等待当前活跃的[数据库事务](/go/docs/0.x/database#transactions)提交后再分发任务，而 `Send` 则会立即投递。如果你在事务内部调用 `Send`，请使用 [`db.AfterCommit`](/go/docs/0.x/database#after-commit-work) 将其包裹起来。

<a id="attachments" name="attachments"></a>
## 附件

要向邮件添加附件，只需在消息的 `Attachments` 中列出这些文件即可。例如，下面这个 Mailable 附带了应用程序生成的发票 PDF 以及服务条款文件：

```go
type InvoicePaid struct {
	Number int
	PDF    []byte
}

func (m InvoicePaid) Build() mail.Message {
	return mail.Message{
		Subject: fmt.Sprintf("Invoice #%d", m.Number),
		View:    "mails.invoice-paid",
		Data:    m,
		Attachments: []mail.Attachment{
			mail.AttachData(m.PDF, fmt.Sprintf("Invoice-%d.pdf", m.Number)),
			mail.AttachFile("resources/terms.pdf"),
		},
	}
}
```

附件可以来自内存、应用程序自带的文件、存储磁盘或网络。Laravel 为每种来源都提供了对应的函数：

| 函数 | 附加内容 |
| --- | --- |
| `AttachData(data, name)` | 内存中已有的字节数据，例如应用程序生成的 PDF。 |
| `AttachUpload(upload, name)` | 访客随当前请求[上传](/go/docs/0.x/requests#files)的文件。 |
| `AttachFile(path)` | 随应用程序一起发布的文件。相对路径是相对于应用程序根目录解析的。 |
| `AttachDisk(disk, name)` | 按磁盘名称指定的应用程序[存储磁盘](/go/docs/0.x/filesystem)（如 S3）上的文件。 |
| `AttachFS(fsys, name)` | 任意 `fs.FS` 中的文件，例如你嵌入的文件。 |
| `AttachURL(url)` | 位于 HTTPS URL 上的文件。Resend 会自行拉取该文件，其他传输器则会将其下载下来。 |

单封邮件的附件总大小上限为 25 MiB。你可以在任意附件上链式调用 `As` 和 `WithMime`，以设置收件人看到的文件名和内容类型。默认情况下，文件名为路径或 URL 的最后一段，内容类型则根据文件名的扩展名推断，例如 `Contract.pdf` 对应的类型为 `application/pdf`：

```go
mail.AttachURL("https://acme.test/guides/onboarding").
	As("Onboarding.pdf").
	WithMime("application/pdf")
```

`AttachFile`、`AttachDisk`、`AttachFS` 和 `AttachURL` 会在发送邮件时才读取文件。入队邮件的任务仅保存这些文件的位置信息，因此当工作进程实际发送邮件时文件必须仍然存在；同时，由于任务无法存储 `fs.FS`，如果附件来自 `AttachFS`，`Queue` 会返回错误。`AttachData` 和 `AttachUpload` 是例外，因为任务会直接保存它们的字节内容。

Laravel 会在响应发送后删除上传的临时文件，因此 `AttachUpload` 会在你调用 `Send` 或 `Queue` 时立即读取该文件。它会根据文件内容探测内容类型，而不会轻信访客浏览器声明的类型。例如，下面这个处理器会将用户上传的已签署合同副本通过邮件发送给用户：

```go
func StoreContract(r *web.Request) *web.Response {
	var form struct {
		Contract *web.Upload `json:"contract"`
	}
	if err := r.BindInto(&form); err != nil {
		return web.Fail(err)
	}
	if form.Contract == nil {
		return web.Invalid("contract", "Choose the signed contract to upload.")
	}

	err := mail.To(models.CurrentUser(r)).Queue(r, mail.Message{
		Subject:     "Your signed contract",
		Text:        "Here's a copy of the contract you signed.",
		Attachments: []mail.Attachment{mail.AttachUpload(form.Contract, "Contract.pdf")},
	})
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

由于原始文件名由访客浏览器提供，建议你为附件指定自定义文件名（如 `Contract.pdf`），或者传入 `contract.Name` 以保留访客上传时的文件名。在工作进程发送邮件之前，队列任务会持有整个文件的内容，因此对于较大的文件，请先将[上传的文件保存](/go/docs/0.x/requests#keeping-uploaded-files)到工作进程可访问的磁盘上，再改用 `AttachDisk` 添加附件。请确保文件在邮件及其所有重试发送完成之前一直保留在磁盘上，并通过存储生命周期规则或[定时任务](/go/docs/0.x/scheduling)清理旧附件。

<a id="inline-images" name="inline-images"></a>
### 内嵌图片

若要在邮件正文中直接显示图片（而非作为附件发送），请将其放入消息的 `Inline` 中并指定一个内容 ID（Content ID）：

```go
mail.Message{
	Subject: "Welcome to Acme",
	View:    "mails.welcome",
	Inline:  map[string]mail.Attachment{"logo": mail.AttachFile("resources/images/logo.png")},
}
```

随后即可在视图中使用带有相同内容 ID 的 `cid:` URL 来显示该图片：

```html
<img src="cid:logo" alt="Acme">
```

<a id="tracing-and-logging" name="tracing-and-logging"></a>
## 链路追踪与日志

当你的应用程序[导出链路追踪](/go/docs/0.x/tracing)时，Laravel 会在发送邮件的请求、命令或任务所属的 Span 内，为每封邮件记录一个 `mail.render` Span 和一个 `mail.send` Span。这些 Span 会包含 Mailable 的类型、邮件发送器、传输器、邮件 ID 以及收件人数量，但绝不会记录邮箱地址、主题或正文。Resend 和 SES 邮件发送器均使用 Laravel 的 [HTTP 客户端](/go/docs/0.x/http-client)，因此每个 `mail.send` Span 都包含一个用于服务商请求的子 Span，且 [HTTP 客户端模拟（Fake）](/go/docs/0.x/http-client#testing) 会在测试中拦截这些请求。此外，每次成功发送邮件还会以 `debug` 级别写入一条 `mail sent` 日志，其中记录了邮件发送器、邮件 ID 和 Mailable 类型。

<a id="writing-a-transport" name="writing-a-transport"></a>
## 编写传输器

若要通过其他服务商（如 Postmark）投递邮件，可以编写一个传输器——即任意实现了 `Send(ctx, *mail.Email) error` 方法的类型。例如，下面这个 Postmark 传输器使用了 Laravel 的 [HTTP 客户端](/go/docs/0.x/http-client)，因此你可以使用 HTTP 客户端模拟对其进行测试：

```go
// mails/postmark.go
package mails

import (
	"context"
	"strings"

	"go.laravel.com/httpclient"
	"go.laravel.com/mail"
)

type Postmark struct {
	Token string
}

func (p Postmark) Send(ctx context.Context, email *mail.Email) error {
	var to []string
	for _, address := range email.To {
		to = append(to, address.String())
	}

	_, err := httpclient.Header("X-Postmark-Server-Token", p.Token).
		JSON(map[string]any{
			"From":     email.From.String(),
			"To":       strings.Join(to, ","),
			"Subject":  email.Subject,
			"HtmlBody": email.HTML,
			"TextBody": email.Text,
		}).
		EnsureSuccessful().
		Post(ctx, "https://api.postmarkapp.com/email")

	return err
}
```

传输器收到的是 Laravel 已经渲染并校验完成的邮件。对于接收原始报文的服务商，`email.MIME(ctx)` 会返回包含附件在内的 MIME 格式邮件。请在 `Send` 中返回服务商返回的错误，以便发送邮件的代码能够捕获这些错误，并让队列工作进程在投递失败时进行重试。由 `EnsureSuccessful` 返回的除 `408`、`409` 或 `429` 之外的 `4xx` 响应会立即使入队邮件失败而不再重试，因为重复发送相同的请求依然会被拒绝。

在 `bootstrap/app.go` 选项的 `Register` 函数中，以 `MAIL_MAILER` 所选用的名称将该传输器注册为邮件发送器。以下示例通过 `app.Env()` 从 `POSTMARK_TOKEN` 环境变量读取 API 令牌：

```go
// bootstrap/app.go
func Options() laravel.Options {
	return laravel.Options{
		Register: func(app *laravel.Registrar) error {
			app.Mailer("postmark", mails.Postmark{
				Token: app.Env().String("POSTMARK_TOKEN", ""),
			})

			return nil
		},
		// ...
	}
}
```

然后在 `.env` 中选择该邮件发送器并提供其令牌：

```ini
MAIL_MAILER=postmark
POSTMARK_TOKEN=pm_123
```

使用 Laravel 内置邮件发送器的名称（如 `ses`）进行注册会替换掉 Laravel 默认的发送器。如果你是在[扩展包](/go/docs/0.x/packages)中发布可复用的传输器，请改为在扩展包的 `Register` 方法中通过 `app.Mailer("postmark", transport)` 添加邮件发送器。应用程序自身注册的同名邮件发送器具有更高优先级。

自定义传输器还可以定义特定于服务商的选项，就像 Resend 的模板和主题选项一样。选项是一个实现了返回选项名称的 `TransportOption` 方法的类型。入队邮件会以 JSON 格式保存其选项，因此选项类型必须能够被编码为 JSON：

```go
type MessageStream struct {
	ID string `json:"id"`
}

func (MessageStream) TransportOption() string { return "postmark.message_stream" }
```

在消息的 `Options` 中列出该选项，然后在传输器的 `Send` 方法中使用邮件的 `Option` 方法读取它，该方法同时还会返回邮件是否包含该选项：

```go
// When building the message...
mail.Message{
	Subject: "Product updates",
	View:    "mails.updates",
	Options: []mail.TransportOption{MessageStream{ID: "broadcast"}},
}

// Inside Postmark's Send...
stream, ok, err := email.Option[MessageStream]()
if err != nil {
	return err
}
if !ok {
	stream.ID = "outbound"
}
```

<a id="testing" name="testing"></a>
## 测试

在测试发送邮件的代码时，你通常希望在不实际请求邮件服务商的前提下，验证发送了哪封邮件以及发送给了谁。`mailtest.New` 会为测试中的应用程序提供一个模拟（Fake）邮件发送器，它会记录邮件而不是真正发送。该模拟发送器会将每个 Mailable 与其渲染出的邮件一同保存，因此你的断言既可以检查 Mailable 的字段，也可以检查视图内容，并且视图渲染失败时测试也会随之失败：

```go
package feature_test

import (
	"strings"
	"testing"

	"go.laravel.com/mail"
	"go.laravel.com/mailtest"

	"app/mails"
	"app/tests"
)

func TestShippingAnOrderEmailsTheCustomer(t *testing.T) {
	client := tests.New(t)
	emails := mailtest.New(client)

	// Create the user and order 42...

	client.Post("/orders/42/ship", nil).AssertRedirect("/orders/42")

	emails.AssertQueued(func(m mails.OrderShipped, email mail.QueuedEmail) bool {
		return m.Order.ID == 42 && email.HasTo("taylor@laravel.com")
	})
}
```

`Send` 计为已发送，而 `Queue` 计为已入队。模拟发送器会记录入队邮件而不会真正将其推入队列，因此测试期间无需启动工作进程。断言方法接受 Mailable 类型以及一个可选函数（该函数接收 Mailable 及其渲染后的邮件）。当你传入该函数时，Go 会根据函数的第一个参数自动推断出类型：

| 方法 | 断言或返回值 |
| --- | --- |
| `AssertSent[T](match...)`, `AssertQueued[T](match...)` | 类型为 `T` 的 Mailable 已被发送（或已入队），且在传入 `match` 时满足匹配条件 |
| `AssertSentTimes[T](count)`, `AssertQueuedTimes[T](count)` | 类型为 `T` 的 Mailable 恰好被发送（或入队）了 `count` 次 |
| `AssertNotSent[T]()` | 没有类型为 `T` 的 Mailable 被发送或入队 |
| `AssertNothingSent()` | 没有任何邮件被发送或入队 |
| `Sent[T]()`, `Queued[T]()` | 按顺序返回每个已发送（或已入队）的类型为 `T` 的 Mailable 及其邮件 |
| `Emails()`, `QueuedEmails()` | 按顺序返回所有已发送（或已入队）的邮件 |

传递给匹配函数的邮件包含传输器会读取的字段（如 `Subject`、`HTML`、`Text` 和 `Attachments`），其 `HasTo`、`HasCC` 和 `HasBCC` 方法可用于检查收件人：

```go
emails.AssertSent(func(m mails.OrderShipped, email *mail.Email) bool {
	return m.Order.ID == 42 &&
		email.HasTo("taylor@laravel.com") &&
		email.HasCC("sales@example.com") &&
		email.Subject == "Order #42 has shipped" &&
		strings.Contains(email.HTML, "Track your order")
})
```

对于入队邮件，`AssertQueued` 的匹配函数会接收到一个 `mail.QueuedEmail`，其中还包含邮件入队时使用的 `Connection`、`Queue` 和 `Delay`。`Connection` 或 `Queue` 为空字符串表示使用默认值：

```go
emails.AssertQueued(func(m mails.OrderShipped, email mail.QueuedEmail) bool {
	return email.Connection == "redis" && email.Queue == "mail" && email.Delay == 10*time.Minute
})
```

如果想在不经过路由的情况下单独测试某个 Mailable，可以使用 `mail.Render` 进行渲染并检查返回的邮件：

```go
email, err := mail.Render(client.Context(), mails.OrderShipped{Order: order})
if err != nil {
	t.Fatal(err)
}

if !strings.Contains(email.Text, "We've packed up order #42") {
	t.Errorf("text body = %q", email.Text)
}
```
