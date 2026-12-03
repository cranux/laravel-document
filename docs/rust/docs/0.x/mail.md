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
    - [自行构建消息](#building-the-message-yourself)
- [邮件视图](#mail-views)
    - [邮件组件](#mail-components)
    - [纯文本版本](#plain-text-versions)
    - [自定义布局](#customizing-the-layout)
    - [自定义组件](#customizing-the-components)
    - [预览邮件](#previewing-mail)
- [发送邮件](#sending-mail)
    - [收件人](#recipients)
    - [将邮件加入队列](#queueing-mail)
    - [在后台发送](#sending-in-the-background)
- [附件](#attachments)
    - [内联图片](#inline-images)
- [追踪与日志](#tracing-and-logging)
- [编写传输器](#writing-a-transport)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

发送订单确认和密码重置等事务性邮件应当简洁且可预测。借助 `laravel::mail`，你可以将每种类型的邮件表示为一个 Mailable 结构体，其字段用于填充邮件[视图](/rust/docs/0.x/views)，并通过 Resend、Amazon SES 或自定义传输器进行投递。

Laravel 默认未内置 SMTP 传输器，但应用程序和扩展包可以通过[编写自定义传输器](#writing-a-transport)来添加。

<a id="configuration" name="configuration"></a>
## 配置

邮件配置指定了默认的邮件发送器、发件人以及各个邮件发送器本身。要开始使用，请在 `.env` 中设置以下变量：

| 变量 | 设置内容 | 默认值 |
| --- | --- | --- |
| `MAIL_MAILER` | 默认邮件发送器 | `log` |
| `MAIL_FROM_ADDRESS`, `MAIL_FROM_NAME` | 所有未单独设置发件人的邮件的发件人 | `hello@example.com`，名称取自 `APP_NAME` |
| `MAIL_QUEUE_CONNECTION`, `MAIL_QUEUE` | [队列邮件](#queueing-mail)发送到的队列位置 | 默认队列连接和队列 |
| `MAIL_LOGO_URL` | [邮件页眉](#mail-views)中的图片 | 无，因此页眉显示 `APP_NAME` |

<a id="mailers" name="mailers"></a>
### 邮件发送器

每个邮件发送器都通过一个传输器发送邮件：

| 传输器 | 说明 |
| --- | --- |
| `resend` | 通过 [Resend 的 API](#resend) 发送。 |
| `ses` | 通过 [Amazon SES](#amazon-ses) 发送。需要启用 `ses` feature。 |
| `log` | 将每封邮件写入应用程序日志，而不是实际发送。 |
| `failover` | 在[故障转移](#failing-over)时按顺序尝试各邮件发送器，直到有一个成功。 |

`log` 邮件发送器是默认配置，因此新建的应用程序在你选择服务商之前不会实际发送任何邮件。请在本地开发时保留此配置。它会以 `info` 级别记录每封邮件的发件人、收件人、主题和纯文本正文，并以 `debug` 级别记录 HTML 正文，以便你查看应用程序原本会发送的内容。

要通过非默认的邮件发送器（例如 `ses` 邮件发送器）发送单封邮件，请使用 `mail::mailer` 而不是 `mail::to` 作为起点：

```rust
mail::mailer("ses").to(&customer).send(OrderShipped::new(order)?).await?;
```

<a id="resend" name="resend"></a>
### Resend

[Resend](https://resend.com) 只需要一个 API 密钥，无需任何 Cargo feature，因此是从 `log` 邮件发送器切换到真实发送邮件的最快捷方式。将 `RESEND_API_KEY` 设置为你的 API 密钥，并选择该邮件发送器：

```ini
MAIL_MAILER=resend
RESEND_API_KEY=re_123
```

<a id="transport-options" name="transport-options"></a>
#### 模板与主题

Resend 可以将邮件设计存储为托管模板，并允许收件人按主题退订。`with` 会添加一个仅由 `resend` 传输器读取的选项：

```rust
use laravel::mail::{Message, resend};
use laravel::view::{data, view};

Message::new()
    .subject("Welcome to Acme")
    .with(
        resend::Template::new("welcome")
            .variable("CTA_LINK", "https://acme.test/start"),
    );

Message::new()
    .subject("What's new in October")
    .view(view("mail.changelog", data! { month => "October" }))
    .with(resend::Topic::new("product-updates"));
```

Resend 模板会提供邮件正文，因此第一条消息没有 `view`、`html` 或 `text`。其他传输器会忽略 Resend 的选项，因此模板邮件在 SES 上会发送失败，因为 SES 没有可发送的正文。

<a id="amazon-ses" name="amazon-ses"></a>
### Amazon SES

要通过 Amazon SES 发送邮件，请在 `Cargo.toml` 中启用 Laravel 的 `ses` feature：

```toml
laravel-rust = { version = "0.1", features = ["ses"] }
```

`ses` 邮件发送器会读取 `AWS_DEFAULT_REGION`、`AWS_ACCESS_KEY_ID`、`AWS_SECRET_ACCESS_KEY` 和 `AWS_SESSION_TOKEN`。如果未设置这些变量，它将使用 AWS SDK 的默认凭据配置，例如服务器的 IAM 角色。`SES_CONFIGURATION_SET` 会为每封发送的邮件附带该配置集：

```ini
MAIL_MAILER=ses
AWS_DEFAULT_REGION=us-east-1
SES_CONFIGURATION_SET=transactional
```

<a id="failing-over" name="failing-over"></a>
### 故障转移

当你的邮件服务商出现故障时，故障转移邮件发送器会通过备用发送器发送邮件。内置的 `failover` 邮件发送器会先尝试 `resend`，再尝试 `ses`，并在其中一个失败时记录一条警告日志，然后继续尝试下一个。要使用它，请将其选为默认邮件发送器：

```ini
MAIL_MAILER=failover
```

若要按不同顺序或在其他邮件发送器之间进行故障转移，请[自定义](#defining-your-own-mailers) `failover` 邮件发送器：

```rust
mail.add_mailer("failover", MailerConfig::failover(["ses", "resend"]));
```

<a id="defining-your-own-mailers" name="defining-your-own-mailers"></a>
### 自定义邮件发送器

当你在默认邮件发送器之外还需要另一个发送器时（例如用于营销邮件的第二个 Resend 账号），请创建一个 `src/config/mail.rs` [配置文件](/rust/docs/0.x/configuration#config-files)。从已经包含上述发送器的 `Mail::from_env` 开始，并添加你的发送器：

```rust
// src/config/mail.rs
use laravel::config::mail::{Mail, Resend};
use laravel::config::{self, Env};

#[config::section]
fn mail(env: &Env) -> Mail {
    let mut mail = Mail::from_env(env);

    mail.add_mailer("marketing", Resend::new(env.require::<String>("RESEND_MARKETING_KEY")));

    mail
}
```

然后将该文件添加到 `src/config/mod.rs` 中：

```rust
mod mail;
```

之后你就可以按名称通过该邮件发送器发送邮件，例如 `mail::mailer("marketing")`。

<a id="writing-mailables" name="writing-mailables"></a>
## 编写 Mailable

Mailable 是一个表示某一类邮件的结构体，通常放在 `src/mail.rs` 中。通过派生 `Mailable`，可以将其字段直接暴露给对应的邮件视图。例如，假设你的应用程序有一个 `Order` [模型](/rust/docs/0.x/models)：

```rust
use laravel::mail::Mailable;

#[derive(Mailable)]
#[mail(subject = "Your order has shipped")]
pub struct OrderShipped {
    pub order: Order,
    pub url: String,
}
```

邮件视图以结构体名称的短横线命名法（kebab case）命名，因此 `OrderShipped` 会渲染 `resources/views/mail/order-shipped.html`。视图会按字段名称读取每个字段，例如 `{{ order.id }}`，因此每个字段的类型都必须实现 `Serialize`。

默认情况下，`#[derive(Mailable)]` 会将该视图渲染为邮件的 HTML 正文，并自动据此生成对应的[纯文本版本](#plain-text-versions)，从而确保邮件客户端和垃圾邮件过滤器同时收到这两种格式，而无需你维护两套独立的模板。

你可以使用 `#[mail(..)]` 中的选项来自定义主题、HTML 视图和纯文本视图。如果省略 `subject`，Laravel 会将结构体名称转换为多个单词（例如 `"Order Shipped"`）。主题字符串还可以使用 `{field}` 占位符来插值结构体字段，而 `view` 则用于覆盖默认模板路径：

```rust
#[derive(Mailable)]
#[mail(subject = "Order #{order_id} has shipped", view = "mail.shipped")]
pub struct OrderShipped {
    pub order_id: i64,
    pub url: String,
}
```

如果你更倾向于编写专用的纯文本模板而不是使用自动生成的文本正文，可以在 `view` 旁传入 `text`（或者单独指定 `text` 以发送纯文本邮件）：

```rust
#[derive(Mailable)]
#[mail(
    subject = "Your order has shipped",
    view = "mail.shipped",
    text = "mail.shipped-text",
)]
pub struct OrderShipped {
    pub order: Order,
    pub url: String,
}
```

当 Mailable 需要计算字段（例如路由 URL 或格式化后的总金额）时，可以在结构体上定义一个构造函数，这样调用方就不必每次发送邮件时都手动构建这些值。由于你是在处理器或任务内部构造 Mailable 的，因此构造函数可以访问 `route!`、`laravel::config()` 以及当前请求上下文（Context）：

```rust
use laravel::prelude::*;

impl OrderShipped {
    pub fn new(order: Order) -> laravel::Result<Self> {
        let url = route!(orders::show, &order)?;

        Ok(Self { order, url })
    }
}
```

你还可以注解结构体字段，从而直接在 Mailable 上设置收件人和附件。`#[mail(to)]`、`#[mail(cc)]`、`#[mail(bcc)]` 和 `#[mail(reply_to)]` 接受任何可转换为[收件人](#recipients)的类型，同时仍保留该字段在模板中的可用性；而 `#[mail(attach)]` 会附加一个 [`Attachment`](#attachments)，且不会将其传递给模板：

```rust
use laravel::mail::{Attachment, Mailable};

#[derive(Mailable)]
pub struct InvoicePaid {
    #[mail(to)]
    pub user: User,
    pub total: String,
    #[mail(attach)]
    pub pdf: Attachment,
}
```

<a id="building-the-message-yourself" name="building-the-message-yourself"></a>
### 自行构建消息

如果需要设置标签、邮件头或随数据动态变化的消息，请自行实现 `Mailable`。其 `build` 方法会返回要发送的 `Message`：

```rust
use laravel::mail::{Mailable, Message};
use laravel::prelude::*;
use laravel::view::{data, view};

pub struct OrderShipped {
    pub order: Order,
}

impl Mailable for OrderShipped {
    fn build(&self) -> laravel::Result<Message> {
        let url = route!(orders::show, &self.order)?;

        Ok(Message::new()
            .subject(format!("Order #{} has shipped", self.order.id))
            .view(view("mail.order-shipped", data! { order => self.order, url }))
            .tag("category", "shipping"))
    }
}
```

`Message` 是一个包含以下方法的构建器：

| 方法 | 设置内容 |
| --- | --- |
| `from` | 发件人，用于替代 `MAIL_FROM_ADDRESS`。 |
| `reply_to` | 回复邮件发送到的地址。 |
| `to`, `cc`, `bcc` | 收件人，会追加到发送调用中指定的收件人列表中。 |
| `subject` | 邮件主题。 |
| `view` | HTML 正文，以及根据同一视图生成的纯文本正文。 |
| `html`, `text` | 单独设置的 HTML 或纯文本正文，可来自 `View` 或字符串。 |
| `attach` | [附件](#attachments)。 |
| `embed` | [内联图片](#inline-images)。 |
| `header` | 自定义邮件头，例如 `List-Unsubscribe`。 |
| `tag` | 服务商随邮件一起存储的名称和值，用于筛选和 Webhook。 |
| `with` | 针对特定服务商的选项，例如 [Resend 模板](#transport-options)。 |

`build` 借用了 `&self`，以便[邮件模拟器](#testing)在测试中保留该 Mailable 以供断言。请按引用传递字段（例如 `.to(&self.user)` 和 `.text(&self.summary)`），并在需要时克隆拥有所有权的值（例如 `.attach(self.pdf.clone())`，因为 `Attachment` 会以极低开销共享其底层字节）。

由于 `Message` 本身也实现了 `Mailable`，你可以直接发送临时性的单封邮件，而无需定义专门的结构体：

```rust
use laravel::mail::{self, Message};

mail::to("ops@example.com")
    .send(Message::new().subject("Import finished").text("The nightly import finished."))
    .await?;
```

<a id="mail-views" name="mail-views"></a>
## 邮件视图

邮件视图是存储在 `resources/views` 中的标准[视图](/rust/docs/0.x/views)。继承 `laravel::mail.message` 会将你的邮件包裹在 Laravel 默认的响应式布局中，包含品牌化的页眉（显示链接到 `APP_URL` 的 Logo 或 `APP_NAME`）和页脚。请将邮件正文放在 `content` 区块内：

```html
<!-- resources/views/mail/order-shipped.html -->
{% extends "laravel::mail.message" %}
{% import "laravel::mail.components" as mail %}

{% block content %}
    <h1>Your order shipped</h1>
    <p>
        Thanks for shopping with us! We've packed up order #{{ order.id }} and handed it
        to the carrier.
    </p>
    <p>
        Use the tracking link below for the latest updates. It may take a few hours for
        the first scan to appear.
    </p>

    {% call mail.panel() %}
        <strong>Estimated delivery</strong><br>
        {{ order.eta }}
    {% endcall %}

    {{ mail.button("Track your order", url) }}
{% endblock %}
```

邮件视图是在没有当前请求的情况下渲染的，因此它们不会收到会话、验证错误或通过 `laravel::view::share` 共享的数据。

要在页眉中显示你的 Logo，请将 `MAIL_LOGO_URL` 设置为一个公开的 URL。请使用高度为 64 像素、宽度不超过 400 像素的 PNG 图片，因为 Gmail 和 Outlook 不会显示 SVG 图片。

<a id="mail-components" name="mail-components"></a>
### 邮件组件

![一封包含预计送达日期范围和“Track your order”按钮的订单已发货邮件](images/mail-order-shipped.webp)

Laravel 内置的邮件组件为你的邮件提供了简洁、现代的设计，开箱即用且效果出众，适用于绝大多数应用程序，让你无需再为邮件 HTML 和内联样式而烦恼。如上所示，在每个使用它们的视图中从 `laravel::mail.components` 导入[宏组件](/rust/docs/0.x/templates#components-with-macros)：

| 组件 | 显示效果 |
| --- | --- |
| `mail.button(label, url, color="primary", align="left")` | 按钮样式的链接：默认为黑色，当 `color` 为 `"secondary"` 时为带边框的白色。`align` 还支持 `"center"` 和 `"right"` |
| `{% call mail.panel() %}..{% endcall %}` | 用于突出显示内容的方框 |
| `{% call mail.table() %}..{% endcall %}` | HTML `<table>` 的包装器 |
| `{% call mail.subcopy() %}..{% endcall %}` | 正文下方的小字说明。请将其放在 `subcopy` 区块中 |
| `mail.header(name, url, logo=none)` | `laravel::mail.message` 所显示的页眉行 |
| `{% call mail.footer() %}..{% endcall %}` | `laravel::mail.message` 所显示的页脚行 |

`laravel::mail.message` 包含以下区块：

| 区块 | 内容 | 默认值 |
| --- | --- | --- |
| `content` | 邮件正文 | 空 |
| `subcopy` | 附属小字说明，例如按钮的 URL | 空 |
| `header` | 页眉行 | `mail.header(app_name, app_url, logo=mail_logo)` |
| `footer` | 页脚行 | `© {{ app_name }}. All rights reserved.` |
| `head` | `<head>` 中的额外标签 | 空 |

每个邮件视图都可以读取分别来自 `APP_NAME`、`APP_URL` 和 `MAIL_LOGO_URL` 的 `app_name`、`app_url` 和 `mail_logo`。

<a id="plain-text-versions" name="plain-text-versions"></a>
### 纯文本版本

有些人会以纯文本形式阅读邮件，而且当邮件包含纯文本正文时，垃圾邮件过滤器也会更加信任该邮件。`view` 会使用简化后的组件标记来渲染模板，并将该 HTML 转换为纯文本，从而为每封邮件生成纯文本正文。上面的订单邮件会变成：

```text
Acme: https://acme.test

Your order shipped
==================

Order #42 is on its way.

    Arriving Friday

Track your order: https://acme.test/orders/42/track

© Acme. All rights reserved.
```

在第二次渲染期间，`mail_text` 变量为真，因此你自己的视图可以省略在纯文本中无用的标记，例如 `{% if not mail_text %}<img src="..." alt="">{% endif %}`。如果你想自行编写纯文本正文，请向 `text` 传入一个视图或字符串，或在派生的 Mailable 上设置 `text` 选项。

<a id="customizing-the-layout" name="customizing-the-layout"></a>
### 自定义布局

要为每封邮件设置相同的页脚、页眉或额外的 CSS，请编写你自己的基础视图。继承 `laravel::mail.message` 并重写其区块：

```html
<!-- resources/views/mail/base.html -->
{% extends "laravel::mail.message" %}
{% import "laravel::mail.components" as mail %}

{% block footer %}
    {% call mail.footer() %}
        Acme Inc. · <a href="{{ url('/settings/email') }}">Email preferences</a>
    {% endcall %}
{% endblock %}

{% block head %}
    <style>.content h1 { font-size: 20px; }</style>
{% endblock %}
```

然后继承你的基础视图，而不是 `laravel::mail.message`：

```html
<!-- resources/views/mail/order-shipped.html -->
{% extends "mail.base" %}
{% import "laravel::mail.components" as mail %}

{% block content %}
    <h1>Your order shipped</h1>

    {{ mail.button("Track your order", url) }}
{% endblock %}
```

生成的纯文本正文也会使用你的区块。`head` 区块中的 CSS 可以重新设置标题、段落、链接、列表和表格的样式。但它无法更改组件的颜色，因为部分邮件客户端会忽略 `<style>` 区块，所以组件采用了内联样式。要修改这些样式，请[复制组件](#customizing-the-components)。

<a id="customizing-the-components" name="customizing-the-components"></a>
### 自定义组件

要修改组件或布局框架本身，请将框架的视图从其 `resources/views/mail/` 目录复制到 `resources/views/vendor/laravel/mail/`，保持文件名不变，并编辑你的副本。Laravel 会使用你的副本替代内置视图：

| 框架视图 | 你的副本 |
| --- | --- |
| `laravel::mail.components` | `resources/views/vendor/laravel/mail/components.html` |
| `laravel::mail.message` | `resources/views/vendor/laravel/mail/message.html` |
| `laravel::mail.layout` | `resources/views/vendor/laravel/mail/layout.html` |

`components.html` 的副本会替换所有组件，因此请保留你未修改的组件。在组件中，`{% if mail_text %}` 用于选择纯文本渲染时的标记。

<a id="previewing-mail" name="previewing-mail"></a>
### 预览邮件

在设计邮件时，你可以直接在浏览器中预览邮件，而无需实际发送。派生了 `Mailable` 的结构体会自动实现 `IntoResponse`，因此开发路由可以直接返回一个 Mailable：

```rust
use laravel::prelude::*;

pub async fn preview(order: Order) -> laravel::Result<OrderShipped> {
    OrderShipped::new(order)
}
```

`Message` 和 `Email` 也实现了 `IntoResponse`。对于手动实现 `Mailable`（未使用 `#[derive(Mailable)]`）的 Mailable，请将其传递给 `mail::render` 并返回渲染后的 `Email`：

```rust
use laravel::mail::{self, Email};
use laravel::prelude::*;

pub async fn preview(order: Order) -> laravel::Result<Email> {
    mail::render(OrderShipped::new(order)?)
}
```

两者在存在 HTML 正文时都会渲染 HTML 正文，对于纯文本邮件则会回退显示其纯文本正文。
<a id="sending-mail" name="sending-mail"></a>
## 发送邮件

要发送可邮寄对象（mailable），请使用 `mail::to` 指定收件人，然后调用 `queue`、`send` 或 `send_background`。大多数处理器应当使用 `queue` 发送邮件，这样 HTTP 响应就无需等待邮件服务商返回，且队列工作进程可以对瞬时故障进行重试：

```rust
use laravel::mail;
use laravel::prelude::*;

use crate::mail::OrderShipped;
use crate::models::Order;

pub async fn ship(Params(id): Params<i64>) -> laravel::Result<Redirect> {
    let order = Order::query().with(Order::user).find_or_fail(id).await?;

    // Ship the order...

    mail::to(&order.user).queue(OrderShipped::new(order)?).await?;

    Ok(Redirect::back())
}
```

发送操作会获取可邮寄对象的所有权。如果你希望在发送后继续使用某个值，请向可邮寄对象传入克隆后的副本，例如 `OrderShipped::new(order.clone())?`。

这三种发送方式都会在返回前立即渲染并校验邮件，因此模板错误或无效地址会在调用处暴露，而不会先传到你的邮件服务商：

- **`queue`** 会将渲染后的邮件推送到你的[队列](#queueing-mail)中并立即返回，随后由队列工作进程负责投递，并支持在崩溃和部署后依然生效的自动重试。
- **`send`** 会同步投递邮件并等待服务商响应，适用于控制台命令或本身已处理重试逻辑的后台任务中：

```rust
mail::to(&order.user).send(OrderShipped::new(order)?).await?;
```

- **`send_background`** 会生成一个进程内任务来投递邮件，既无需等待服务商响应，也不依赖队列工作进程，但失败时不会重试，也无法在进程重启后继续执行。

如果可邮寄对象已经使用 `#[mail(to)]` 定义了收件人，你可以完全省略 `mail::to`，直接将可邮寄对象传给 `mail::queue`、`mail::send` 或 `mail::send_background`：

```rust
mail::queue(InvoicePaid { user, total, pdf }).await?;
```

<a id="recipients" name="recipients"></a>
### 收件人

`to`、`cc` 和 `bcc` 接受 `&str`、`String`、`(email, name)` 元组、`Address`，或由它们组成的数组、`Vec` 或切片。要直接向你的用户发送邮件，只需实现一次 `From<&User> for Address`，例如在 `src/models/user.rs` 中：

```rust
use laravel::mail::Address;

impl From<&User> for Address {
    fn from(user: &User) -> Self {
        Address::new(&user.email).with_name(&user.name)
    }
}
```

实现后，你就可以直接将 `&User`（以及已加载的关联对象，如 `&order.user` 或 `&team.members`、纯邮箱字符串、`(email, name)` 元组或它们的集合）传给 `to`、`cc` 和 `bcc`：

```rust
mail::to(&user);
mail::to(&order.user);
mail::to(("taylor@laravel.com", "Taylor Otwell"));
mail::to(["taylor@laravel.com", "james@laravel.com"]);
mail::to(&user).cc("sales@example.com").bcc("audit@example.com");
```

同一转换也适用于 [`Authenticated<User>`](/rust/docs/0.x/authentication#retrieving-the-logged-in-user)，因此处理器可以直接向当前已登录的用户发送邮件。例如，假设你的应用定义了一个 `Welcome` 可邮寄对象：

```rust
use laravel::auth::Authenticated;

pub async fn resend_welcome(user: Authenticated<User>) -> laravel::Result<&'static str> {
    mail::to(&user).queue(Welcome).await?;

    Ok("We've sent the welcome email again.")
}
```

<a id="queueing-mail" name="queueing-mail"></a>
### 邮件入队

`queue` 会由[队列工作进程](/rust/docs/0.x/queues#running-the-worker)负责发送邮件，并在邮件服务商失败时进行重试。在对其执行 `.await` 之前，你可以延迟发送邮件，并指定其任务进入哪个队列。以上述 `ship` 处理器为例：

```rust
use laravel::time::ToSpan;

mail::to(&order.user)
    .queue(OrderShipped::new(order)?)
    .delay(10.minutes())
    .on_connection("redis")
    .on_queue("mail")
    .await?;
```

Laravel 会在你将邮件加入队列时渲染邮件，并使用你的应用密钥对其进行加密，因此密码重置链接和其他敏感信息在队列中是安全的。与所有任务一样，该邮件会等待当前[数据库事务](/rust/docs/0.x/queues#database-transactions)提交后再入队，若事务回滚则会将其丢弃。

邮件内容在入队时即已固定，因此延迟发送的邮件展示的是订单入队时的状态。如果邮件必须展示发送时刻的最新数据，请派发一个你自己的[任务](/rust/docs/0.x/queues)，在任务中加载数据并调用 `send`：

```rust
use laravel::mail;
use laravel::queue::{Queueable, job};

#[derive(Queueable)]
pub struct SendDeliveryUpdate {
    pub order_id: i64,
}

#[job]
impl SendDeliveryUpdate {
    async fn handle(self) -> laravel::Result<()> {
        let order = Order::query()
            .with(Order::user)
            .find_or_fail(self.order_id)
            .await?;

        mail::to(&order.user).send(OrderShipped::new(order)?).await?;

        Ok(())
    }
}
```

<a id="sending-in-the-background" name="sending-in-the-background"></a>
### 后台发送

如果你想在不等待邮件服务商响应、也不运行队列工作进程的情况下发送邮件，可以调用 `send_background`。与 `send` 和 `queue` 不同，`send_background` 是同步调用（无需 `.await`），因为它会立即渲染邮件，并将投递工作交给一个进程内后台任务：

```rust
mail::to(&order.user).send_background(OrderShipped::new(order)?)?;
```

如果在数据库事务中调用，后台发送会等到事务提交后再投递邮件，并且任何投递错误都会被自动报告。由于后台任务不会被持久化，它们在失败时不会重试，也无法在进程重启或部署后存活，因此对于必须可靠送达的邮件，请使用 [`queue`](#queueing-mail)。

<a id="attachments" name="attachments"></a>
## 附件

要为派生的可邮寄对象添加附件，请添加一个标注了 `#[mail(attach)]` 的 `Attachment` 字段（或者在[手动构建 `Message`](#building-the-message-yourself) 时链式调用 `.attach(..)`）：

```rust
use laravel::mail::{self, Attachment, Mailable};

#[derive(Mailable)]
#[mail(subject = "Invoice #{number}")]
pub struct InvoicePaid {
    pub number: i64,
    #[mail(attach)]
    pub invoice: Attachment,
    #[mail(attach)]
    pub terms: Attachment,
}

mail::to(&user)
    .queue(InvoicePaid {
        number,
        invoice: Attachment::from_bytes(pdf, format!("Invoice-{number}.pdf")),
        terms: Attachment::from_path("resources/terms.pdf"),
    })
    .await?;
```

一封邮件的附件总大小最高可达 25 MiB。你可以在任意 `Attachment` 上链式调用 `.name(..)` 和 `.content_type(..)`，以覆盖展示给收件人的文件名和 MIME 类型（默认情况下，文件名取自路径或 URL，MIME 类型根据扩展名推断）。

#### 从磁盘或 URL 添加附件

使用 `Attachment::from_path` 附加随应用程序一起分发的本地文件（相对于应用根目录），或使用 `Attachment::from_url` 通过 HTTPS 附加远程文件。两者都会在发送邮件时读取文件：

```rust
let terms = Attachment::from_path("resources/terms.pdf");

let guide = Attachment::from_url("https://acme.test/guides/onboarding.pdf")
    .name("Onboarding.pdf")
    .content_type("application/pdf");
```

#### 附加内存字节与上传文件

当你已经在内存中拥有文件内容时（例如生成的 `Vec<u8>` 或 `String`），请使用 `Attachment::from_bytes`；或者使用 `Attachment::from_upload` 附加一个[上传文件](/rust/docs/0.x/requests#files)，例如已验证表单中的 `receipt` 字段：

```rust
let invoice = Attachment::from_bytes(pdf, format!("Invoice-{number}.pdf"));

let receipt = Attachment::from_upload(&form.receipt).await?;
```

#### 从存储系统添加附件

使用 `Attachment::from_storage`（用于默认的[存储磁盘](/rust/docs/0.x/filesystem)）或 `Attachment::from_storage_disk` 来附加存储在本地磁盘或 S3 上的文件。

`from_bytes` 和 `from_upload` 会将完整的文件字节序列化到入队邮件的任务载荷中，而存储附件仅保存文件路径，并在工作进程发送邮件时再读取文件。对于包含大文件的队列邮件，请先将上传文件保存到共享磁盘，再通过 `from_storage_disk` 添加为附件：

```rust
use laravel::auth::Authenticated;
use laravel::http::UploadedFile;
use laravel::mail::{self, Attachment, Mailable};
use laravel::prelude::*;

#[derive(Mailable)]
pub struct ContractReceived {
    #[mail(attach)]
    pub contract: Attachment,
}

#[laravel::input]
#[validate(authenticated)]
pub struct StoreContract {
    #[validate(required, mimes("pdf"))]
    contract: UploadedFile,
}

pub async fn store(
    user: Authenticated<User>,
    Valid(form): Valid<StoreContract>,
) -> laravel::Result<Redirect> {
    let path = form.contract.store("mail-attachments").disk("s3").await?;

    mail::to(&user)
        .queue(ContractReceived {
            contract: Attachment::from_storage_disk("s3", path)
                .name("Contract.pdf"),
        })
        .await?;

    Ok(Redirect::back())
}
```

由于 `store` 会生成随机文件名，请链式调用 `.name(..)` 让收件人看到友好的文件名。请确保文件在邮件及其所有重试完成之前一直保留在磁盘上；可通过存储生命周期规则或[计划任务](/rust/docs/0.x/scheduling)来清理旧附件。

<a id="inline-images" name="inline-images"></a>
### 内联图片

要在邮件正文中直接显示图片而不是作为附件，请使用 `embed` 并指定一个内容 ID（content ID）。HTML 正文或邮件视图可通过 `cid:` URL 来显示它：

```rust
use laravel::mail::{Attachment, Message};

Message::new()
    .subject("Welcome to Acme")
    .embed("logo", Attachment::from_path("resources/images/logo.png"))
    .html(r#"<img src="cid:logo" alt="Acme"><p>Thanks for signing up.</p>"#)
```

<a id="tracing-and-logging" name="tracing-and-logging"></a>
## 追踪与日志

Laravel 会在 `mail.render` span 和 `mail.send` span 中[追踪](/rust/docs/0.x/tracing)每封邮件。这些 span 包含可邮寄对象的类型、邮件发送器（mailer）和相关 ID，但不包含邮箱地址、主题或正文。入队邮件的任务会延续将其入队的代码所处的追踪上下文。每次成功发送还会以 `laravel::mail` 为 target 写入一条 `debug` 日志，详见[框架日志行](/rust/docs/0.x/logging#framework-log-lines)。

<a id="writing-a-transport" name="writing-a-transport"></a>
## 编写传输器

要通过其他邮件服务商投递邮件，请实现 `laravel::mail::Transport` Trait。例如，下面这个 Postmark 传输器使用了 Laravel 的 [HTTP 客户端](/rust/docs/0.x/http-client)，因此你可以使用 HTTP 伪造器（fake）对其进行简洁的测试：

```rust
use laravel::http::client;
use laravel::mail::{Email, SentMessage, Transport};
use serde::Deserialize;
use serde_json::json;

pub struct PostmarkTransport {
    pub token: String,
}

#[derive(Deserialize)]
struct Accepted {
    #[serde(rename = "MessageID")]
    id: String,
}

impl Transport for PostmarkTransport {
    async fn send(&self, email: &Email) -> laravel::Result<SentMessage> {
        let to: Vec<String> = email.to().iter().map(ToString::to_string).collect();

        let accepted: Accepted = client::post("https://api.postmarkapp.com/email")
            .header("X-Postmark-Server-Token", &self.token)
            .json(json!({
                "From": email.from().to_string(),
                "To": to.join(","),
                "Subject": email.subject(),
                "HtmlBody": email.html(),
                "TextBody": email.text(),
            }))
            .ensure_successful()
            .await?
            .json()?;

        Ok(SentMessage::new(accepted.id))
    }
}
```

传输器接收到的是 Laravel 已经渲染并校验过的邮件。请从 `send` 返回服务商错误，以便队列工作进程对失败的投递进行重试。`ensure_successful` 返回的 `4xx` 响应（`408`、`409` 和 `429` 除外）会立即使邮件失败而不进行重试，因为重复请求只会收到相同的拒绝响应。

在 `src/app.rs` 中注册传输器驱动并为其添加邮件发送器。驱动工厂会在该邮件发送器首次发送时延迟执行（如果你要将可复用的传输器作为 crate 发布，请改为在[服务提供者](/rust/docs/0.x/packages#service-providers)中注册）：

```rust
// src/app.rs
use laravel::Application;
use laravel::config::mail::MailerConfig;

pub struct PostmarkConfig {
    pub token: String,
}

Application::configure()
    .with_config(|config, env| {
        config.set(PostmarkConfig {
            token: env.get("POSTMARK_TOKEN").unwrap_or_default(),
        });

        config
            .mail
            .add_mailer("postmark", MailerConfig::custom("postmark"));
    })
    .with_services(|app| {
        app.mail().extend("postmark", async |app, _mailer| {
            let token = app.config().section::<PostmarkConfig>().token.clone();

            Ok(PostmarkTransport { token })
        });
    })
```

然后在 `.env` 中选择该邮件发送器并提供其令牌：

```ini
MAIL_MAILER=postmark
POSTMARK_TOKEN=pm_123
```

自定义传输器还可以通过实现 `TransportOption` 来定义特定于服务商的选项（例如 Resend 的模板和主题）：

```rust
use laravel::mail::TransportOption;
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
pub struct MessageStream(pub String);

impl TransportOption for MessageStream {
    const NAME: &'static str = "postmark.message_stream";
}
```

使用 `with` 构建 `Message` 时附加该选项，然后在传输器的 `send` 方法中通过 `email.option` 读取它：

```rust
// When building the message...
Message::new()
    .subject("Product updates")
    .view(view("mail.updates", data! {}))
    .with(MessageStream("broadcast".into()));

// Inside PostmarkTransport::send...
let stream = email
    .option::<MessageStream>()?
    .map(|option| option.0)
    .unwrap_or_else(|| "outbound".into());
```

<a id="testing" name="testing"></a>
## 测试

在测试发送邮件的代码时，你可能希望知道发送了哪封邮件以及发给了谁，而无需真正请求邮件服务商。`mail::fake()` 会记录邮件而不是实际发送。该伪造器会将每个可邮寄对象与其渲染后的邮件一同保存，因此你的断言既可以检查可邮寄对象的字段，也可以检查视图内容。它还会读取通过 `from_path` 或 `from_storage` 附加的每个文件，因此模板错误或缺失附件都会导致测试失败，即使是对入队邮件也是如此：

```rust
use laravel::mail;
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn shipping_an_order_emails_the_customer(app: Application) -> laravel::Result<()> {
    let user = create!(User {
        name: "Taylor",
        email: "taylor@laravel.com",
        password: "password",
    })
    .await?;

    let order = create!(Order { user_id: user.id, total: 2500 }).await?;

    let mail = mail::fake();

    app.post(format!("/orders/{}/ship", order.id)).await.assert_redirect();

    mail.assert_queued_where::<OrderShipped>(|queued| {
        queued.mailable().order.id == order.id
            && queued.has_to("taylor@laravel.com")
    });

    Ok(())
}
```

`send` 和 `send_background` 计为已发送（sent），`queue` 计为已入队（queued）：

| 方法 | 断言或返回内容 |
| --- | --- |
| `assert_sent::<T>()`, `assert_queued::<T>()` | 类型为 `T` 的可邮寄对象至少被发送或入队了一次 |
| `assert_sent_where::<T>(predicate)`, `assert_queued_where::<T>(predicate)` | 存在一条类型为 `T` 的已发送或已入队邮件满足谓词条件 |
| `assert_sent_times::<T>(count)`, `assert_queued_times::<T>(count)` | 类型为 `T` 的可邮寄对象恰好被发送或入队了 `count` 次 |
| `assert_not_sent::<T>()` | 没有任何类型为 `T` 的可邮寄对象被发送或入队 |
| `assert_nothing_sent()` | 没有任何邮件被发送或入队 |
| `sent::<T>()`, `queued::<T>()` | 按顺序返回每封类型为 `T` 的已发送或已入队邮件及其可邮寄对象 |

传给 `assert_sent_where` 或 `assert_queued_where` 的谓词会接收一条已记录的邮件，它提供了 `subject()`、`html()`、`text()`、`has_to`、`has_cc`、`has_bcc` 和 `mailable()` 方法，用于检查渲染后的消息以及原始可邮寄对象的字段：

```rust
mail.assert_sent_where::<OrderShipped>(|sent| {
    sent.has_to("taylor@laravel.com")
        && sent.has_cc("sales@example.com")
        && sent.subject() == "Your order has shipped"
        && sent.html().is_some_and(|html| html.contains("Track your order"))
        && sent.mailable().order.id == order.id
});
```

对于已入队的邮件，该谓词还可以通过 `connection()`、`queue()` 和 `delay()` 验证配置了哪个队列连接、队列名称和延迟时间：

```rust
mail.assert_queued_where::<OrderShipped>(|queued| {
    queued.connection() == "redis"
        && queued.queue() == "mail"
        && queued.delay() == 10.minutes()
});
```

要在不经过路由的情况下单独测试可邮寄对象，请使用 `mail::render` 进行渲染，并检查返回的 `Email`：

```rust
let email = mail::render(OrderShipped::new(order)?)?;

assert_eq!(email.subject(), "Your order has shipped");
assert!(email.text().unwrap().contains("Order #42 is on its way."));
```
