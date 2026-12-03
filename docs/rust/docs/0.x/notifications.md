# 通知

- [简介](#introduction)
- [编写通知](#writing-notifications)
    - [邮件消息](#mail-messages)
    - [短信消息](#sms-messages)
    - [Slack 消息](#slack-messages)
- [可通知对象](#notifiables)
- [发送通知](#sending-notifications)
    - [队列化通知](#queueing-notifications)
- [为每个可通知对象选择频道](#choosing-channels)
- [扩展包频道](#package-channels)
    - [通过扩展包频道发送](#sending-through-a-package-channel)
    - [编写频道](#writing-a-channel)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

当客户支付发票时，你可能会向他们发送电子邮件、发送短信，并将付款信息发布到其团队的 Slack 频道。通知会一次性描述该事件并为每个频道构建消息，然后由 Laravel 将这些消息投递给你指定的每位用户或团队。

Laravel 支持通过电子邮件、短信、Slack 以及诸如 Discord 等[自定义扩展包频道](#package-channels)投递通知。电子邮件使用[邮件](/rust/docs/0.x/mail)功能，短信使用[短信](/rust/docs/0.x/sms)功能，并继承了这些指南中的配置与队列设置，因此请先配置好你计划使用的各个频道。

请保持通知简短且仅用于传递信息。若要发送带有独立布局和附件的单一邮件（例如订单收据），请直接发送[可邮寄对象](/rust/docs/0.x/mail)。

<a id="writing-notifications" name="writing-notifications"></a>
## 编写通知

每个通知都是一个持有其消息所需数据的结构体，并配有一个标注了 `#[notification]` 的 `impl` 块。在其中为该通知支持的每个频道定义一个 `mail`、`sms` 或 `slack` 方法，通常放在诸如 `src/notifications.rs` 的模块中。

例如，假设你的应用有一个 `Invoice` [模型](/rust/docs/0.x/models)和一个 `InvoicePaidEmail` [可邮寄对象](#mail-messages)。下面这个通知会在用户的发票已支付时提醒用户：

```rust
use laravel::mail::Mailable;
use laravel::notification;

use crate::mail::InvoicePaidEmail;

pub struct InvoicePaid {
    pub invoice: Invoice,
}

#[notification]
impl InvoicePaid {
    fn mail(&self, user: &User) -> impl Mailable {
        InvoicePaidEmail { name: user.name.clone(), invoice_id: self.invoice.id }
    }

    fn sms(&self, _user: &User) -> String {
        format!("Invoice #{} is paid. Thanks!", self.invoice.id)
    }
}
```

每个方法的第二个参数是接收该消息的可通知对象，这里是 `&User`。同一个 `impl` 块中的每个方法都接收相同的可通知对象类型。若要同时向团队发送该通知，请再编写第二个 `#[notification]` impl 块，使其方法接收 `&Team`，正如 [Slack 示例](#slack-messages)中所做的那样。

频道方法是同步的，因此在发送通知之前，请先加载你需要的任何关联模型或数据。由于 Laravel 会在分派通知的处理器或任务中调用这些方法，因此路由 URL、配置以及[上下文值](/rust/docs/0.x/context)都可以直接访问。如果某个频道方法可能会失败（例如在生成路由 URL 时），可以改为返回 `laravel::Result`；任何错误都会在任何消息被投递之前中止发送。

通知与[可邮寄对象](/rust/docs/0.x/mail#writing-mailables)一样拥有其数据，因此[模拟工具](#testing)可以为你的测试保留这些数据。如果你在发送之后仍然需要某个值，请将其克隆到通知中，例如 `InvoicePaid { invoice: invoice.clone() }`。

<a id="mail-messages" name="mail-messages"></a>
### 邮件消息

`mail` 返回单个可通知对象接收的电子邮件。它可以是一个派生（derived）的可邮寄对象、一个[自行构建消息](/rust/docs/0.x/mail#building-the-message-yourself)的可邮寄对象，或者一个 `Message`。`InvoicePaidEmail` 是一个派生的可邮寄对象，它会使用自身的 `name` 和 `invoice_id` 渲染 `resources/views/mail/invoice-paid-email.html`：

```rust
use laravel::mail::Mailable;

#[derive(Mailable)]
#[mail(subject = "Invoice #{invoice_id} is paid")]
pub struct InvoicePaidEmail {
    pub name: String,
    pub invoice_id: i64,
}
```

Laravel 会自动将可通知对象的电子邮件地址附加为收件人，因此该可邮寄对象无需指定 `to`。要了解更多关于视图、主题和附件的信息，请参阅[邮件](/rust/docs/0.x/mail#writing-mailables)指南。

<a id="sms-messages" name="sms-messages"></a>
### 短信消息

`sms` 将文本作为 `String` 或 `&str` 返回，并通过你的 `SMS_FROM` 号码发出。若要使用其他号码发送，请改为返回 `sms::Message`：

```rust
use laravel::sms;

fn sms(&self, _user: &User) -> sms::Message {
    sms::Message::new(format!("Invoice #{} is paid.", self.invoice.id)).from("+15555550199")
}
```

<a id="slack-messages" name="slack-messages"></a>
### Slack 消息

`slack` 返回一个 [`slack::Message`](/rust/docs/0.x/slack#writing-messages)，其中包含诸如区块和按钮等块元素。Slack 消息通常发送到团队的频道，而不是单个用户。例如，假设你的应用有一个带有 `slack_channel_id` 列的 `Team` 模型：

```rust
use laravel::notification;
use laravel::prelude::*;
use laravel::slack::{Button, Message, Section};

#[notification]
impl InvoicePaid {
    fn slack(&self, _team: &Team) -> laravel::Result<Message> {
        let url = route!(invoices::show, &self.invoice)?;
        let amount = format!("${:.2}", self.invoice.total as f64 / 100.0);

        Ok(Message::new(format!("Invoice #{} is paid", self.invoice.id))
            .section(Section::new("Invoice paid.").field("Amount", amount))
            .actions([Button::link("View invoice", url)]))
    }
}
```

该消息会发送到团队的 [Slack 路由](#notifiables)。要设置你的 Slack 应用并处理按钮点击，请参阅 [Slack 指南](/rust/docs/0.x/slack)。

<a id="notifiables" name="notifiables"></a>
## 可通知对象

可通知对象是指接收通知的类型，例如 `User` 或 `Team`。为其支持的每个频道实现 `ReceivesMail`、`ReceivesSms` 或 `ReceivesSlack`，以提供其电子邮件地址、电话号码或 [Slack 路由](/rust/docs/0.x/slack#routing-notifications)。假设你的 `users` 表有一个可空的 `phone` 列：

```rust
use laravel::mail::Address;
use laravel::notification::{ReceivesMail, ReceivesSlack, ReceivesSms};
use laravel::slack::Route;
use laravel::sms::PhoneNumber;

impl ReceivesMail for User {
    fn mail_address(&self) -> Option<Address> {
        Some(Address::new(&self.email).with_name(&self.name))
    }
}

impl ReceivesSms for User {
    fn sms_number(&self) -> Option<PhoneNumber> {
        self.phone.as_deref().map(PhoneNumber::new)
    }
}

impl ReceivesSlack for Team {
    fn slack_route(&self) -> Option<Route> {
        self.slack_channel_id.as_deref().map(Route::channel)
    }
}
```

当这些方法中的某一个返回 `None` 时，发送过程会为该可通知对象跳过对应频道，而不会产生错误。注册时未填写电话号码的用户仍然会收到电子邮件。

可通知对象需要为其通知所构建的每一个频道提供实现。向未实现 `ReceivesSms` 的类型发送 `InvoicePaid` 将无法通过编译。

<a id="sending-notifications" name="sending-notifications"></a>
## 发送通知

要发送通知，请使用 `notification::to` 指定其接收者，然后调用 `queue` 或 `send`。大多数处理器应当将通知[加入队列](#queueing-notifications)，这样 HTTP 响应就不必等待外部服务商。下面这个处理器会对发票扣款并通知客户：

```rust
use laravel::notification;
use laravel::prelude::*;

use crate::models::Invoice;
use crate::notifications::InvoicePaid;

pub async fn pay(Params(id): Params<i64>) -> laravel::Result<Redirect> {
    let invoice = Invoice::query()
        .with(Invoice::user)
        .find_or_fail(id)
        .await?;

    // Charge the invoice...

    notification::to(&invoice.user)
        .queue(InvoicePaid { invoice: invoice.clone() })
        .await?;

    Ok(Redirect::back())
}
```

`send` 会立即投递消息，并等待每个服务商接收它们。`to` 接受单个可通知对象的引用、可通知对象的切片或 `Vec`、引用的 `Vec`、[`Authenticated<User>`](/rust/docs/0.x/authentication#retrieving-the-logged-in-user)，或者已加载的[关联关系](/rust/docs/0.x/model-relationships#eager-loading)（例如 `&invoice.user` 或 `&team.members`）。若要一次通知多个团队：

```rust
let teams = Team::all().await?;

notification::to(&teams).send(WeeklySummary { report }).await?;
```

当单个通知为多个可通知对象类型实现 `#[notification]` 时，Rust 无法从 `&Vec<T>`、`&Authenticated<T>` 或已加载的关联包装器中推断目标类型。在这种情况下，请改为传入切片或对包装器解引用：

```rust
let teams = Team::all().await?;

notification::to(teams.as_slice()).send(InvoicePaid { invoice }).await?;
```

<a id="queueing-notifications" name="queueing-notifications"></a>
### 队列化通知

`queue` 会通过[队列工作进程](/rust/docs/0.x/queues#running-the-worker)发送消息，当消息的服务商失败时工作进程会对其进行重试，因此在将通知加入队列之前请先启动工作进程。在 await `queue` 之前，你可以延迟发送消息并选择其任务进入的队列：

```rust
use laravel::time::ToSpan;

notification::to(&user)
    .queue(InvoicePaid { invoice })
    .delay(5.minutes())
    .on_queue("notifications")
    .await?;
```

`queue` 会为每个可通知对象和每个频道分派一个任务，就像[队列化邮件](/rust/docs/0.x/mail#queueing-mail)和[队列化短信](/rust/docs/0.x/sms#queueing-messages)一样。三位用户和两个频道会生成六个任务，而失败的短信只会重试那一条短信，绝不会重试电子邮件。

在未调用 `on_connection` 和 `on_queue` 时，邮件任务使用 `MAIL_QUEUE_CONNECTION` 和 `MAIL_QUEUE`，短信任务使用 `SMS_QUEUE_CONNECTION` 和 `SMS_QUEUE`，而 Slack 和扩展包频道任务使用默认连接和默认队列。

如果你在[数据库事务](/rust/docs/0.x/database#transactions)中将通知加入队列，Laravel 会等到事务提交后才分派这些任务。如果事务回滚，已入队的通知将被丢弃，从而确保用户永远不会收到关于未保存更改的通知。

<a id="choosing-channels" name="choosing-channels"></a>
## 为每个可通知对象选择频道

默认情况下，通知会通过其 `#[notification]` 块中定义的每一个频道进行投递。不过，你可能会希望让单个用户选择开启或退出特定频道，或者根据通知的数据来决定使用哪些频道。要按接收者控制投递，请为你的通知添加一个 `channels` 方法。例如，假设你的 `users` 表有一个在设置页面中配置的 `sms_alerts` 列：

```rust
use laravel::notification;
use laravel::notification::{Mail, Selected, Sms};

#[notification]
impl InvoicePaid {
    // `mail` and `sms` as before...

    fn channels(&self, user: &User, channels: &mut Selected<Self, User>) {
        channels.add(Mail);

        if user.sms_alerts && self.invoice.total >= 10_000 {
            channels.add(Sms);
        }
    }
}
```

`channels` 会在 Laravel 构建任何消息之前为每个可通知对象运行一次。它不能等待（await）或失败，因此不能查询数据库。请在发送之前将它所需的数据加载到可通知对象或通知上。

<a id="package-channels" name="package-channels"></a>
## 扩展包频道

你的用户可能希望在 Laravel 未内置频道的平台（例如 Discord）上接收通知。扩展包可以添加该频道，而你的通知可以在电子邮件和短信旁一并构建它的消息。

<a id="sending-through-a-package-channel" name="sending-through-a-package-channel"></a>
### 通过扩展包频道发送

要通过扩展包频道发送通知，请在你的 `#[notification]` impl 中使用 `#[via(..)]` 和频道类型标注一个方法。例如，假设 `discord_notifications` 扩展包提供了一个将 `DiscordMessage` 发送到 Webhook URL 的 `Discord` 频道：

```rust
use discord_notifications::{Discord, DiscordMessage};
use laravel::notification;
use laravel::notification::Receives;

#[notification]
impl InvoicePaid {
    // `mail` and `sms` as before...

    #[via(Discord)]
    fn discord(&self, _user: &User) -> DiscordMessage {
        DiscordMessage::new(format!("Invoice #{} is paid.", self.invoice.id))
    }
}
```

可通知对象需要实现 `Receives<Discord>`，其 `route` 方法返回该扩展包定义的目标值。假设你的 `users` 表有一个可空的 `discord_webhook_url` 列：

```rust
impl Receives<Discord> for User {
    fn route(&self) -> Option<String> {
        self.discord_webhook_url.clone()
    }
}
```

与内置频道一样，只要 `Receives<Discord>::route` 返回 `Some`，默认就会包含该扩展包频道。如果你的通知定义了 [`channels`](#choosing-channels) 方法以按接收者选择频道，请通过将该频道类型传递给 `channels.add` 来包含此扩展包频道：

```rust
use discord_notifications::Discord;
use laravel::notification;
use laravel::notification::{Mail, Selected};

#[notification]
impl InvoicePaid {
    // `mail`, `sms`, and `discord` as before...

    fn channels(&self, user: &User, channels: &mut Selected<Self, User>) {
        channels.add(Mail);

        if user.discord_alerts {
            channels.add(Discord);
        }
    }
}
```

将频道类型传递给 `channels.add` 是经过类型检查的：只有当通知定义了 `#[via(Discord)]` 方法且可通知对象实现了 `Receives<Discord>` 时，代码才能通过编译。

<a id="writing-a-channel" name="writing-a-channel"></a>
### 编写频道

频道是一个单元结构体，其 `impl` 上标注了 `#[notification::channel]`。该 `impl` 包含一个异步 `send` 函数，该函数接收一个路由和一条消息，并在服务商接收消息后返回。下面是该扩展包会提供的 Discord 频道：

```rust
use laravel::http::client;
use laravel::notification;
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy)]
pub struct Discord;

#[derive(Serialize, Deserialize)]
pub struct DiscordMessage {
    pub content: String,
}

impl DiscordMessage {
    pub fn new(content: impl Into<String>) -> Self {
        Self { content: content.into() }
    }
}

#[notification::channel(name = "discord")]
impl Discord {
    async fn send(webhook_url: String, message: DiscordMessage) -> laravel::Result<()> {
        client::post(webhook_url).json(&message).ensure_successful().await?;

        Ok(())
    }

    fn check(message: &DiscordMessage) -> laravel::Result<()> {
        if message.content.chars().count() > 2000 {
            return Err(laravel::abort_with(
                500,
                "a Discord message holds at most 2,000 characters",
            ));
        }

        Ok(())
    }
}
```

`send` 的参数类型会成为该频道的路由类型和消息类型。两者都必须实现 `Serialize` 和 `Deserialize`，因为队列化的任务会存储它们。`send` 在应用的上下文中运行，因此它可以读取配置并解析服务，例如保存 API 令牌的[配置节](/rust/docs/0.x/configuration#your-own-config-sections)。

可选的 `check` 函数会在通知构建每条消息时运行。这样一来，服务商将会拒绝的消息会在发送它的代码中以及你的测试里失败，而不是等到队列工作进程执行时才失败。你可以用它来校验服务商文档中规定的限制，例如 Discord 的 2,000 个字符限制。

当你为自定义频道将通知加入队列时，Laravel 会在入队的任务负载中记录该频道的 `name`，以便工作进程知道要调用哪个频道的 `send` 函数。如果省略 `name`，Laravel 默认使用该结构体的完整 Rust 模块路径（例如 `discord_notifications::channels::Discord`）。

为你的频道指定一个显式的 `name` 可以将队列任务与你的模块布局解耦。这样，如果你日后将该结构体移动到其他模块或重命名它，已经在队列中的任务仍会继续运行而不会失败：

```rust
#[notification::channel(name = "discord")]
impl DiscordWebhook {
    async fn send(webhook_url: String, message: DiscordMessage) -> laravel::Result<()> {
        // ...
    }
}
```

<a id="testing" name="testing"></a>
## 测试

大多数测试应当检查你的代码是否发送了通知，而不是检查服务商是否成功投递了它。`notification::fake()` 会记录通知而不是实际发送它们。该模拟工具仍会像真实发送一样构建并渲染每条消息，因此模板错误或无效的电话号码都会导致测试失败：

```rust
use laravel::model::create;
use laravel::notification;
use laravel::testing::prelude::*;

#[laravel::test]
async fn paying_an_invoice_notifies_the_customer(app: Application) -> laravel::Result<()> {
    let user = create!(User {
        name: "Taylor",
        email: "taylor@laravel.com",
        password: "password",
    })
    .await?;

    let invoice = create!(Invoice { user_id: user.id, total: 120_000 }).await?;

    let notifications = notification::fake();

    app.post(format!("/invoices/{}/pay", invoice.id)).await.assert_redirect();

    notifications.assert_sent_to_where::<InvoicePaid>(&user, |sent| {
        sent.notification().invoice.id == invoice.id && sent.sms().is_none()
    });

    Ok(())
}
```

传递给谓词的每个 `SentNotification` 都会通过 `notification()` 暴露原始通知，同时提供 `queued()` 来检查它是通过队列发送还是同步发送的。你也可以使用 `mail()` 检查渲染后的电子邮件，或使用 `mailable::<M>()` 检查构建它的可邮寄对象结构体：

```rust
notifications.assert_sent_to_where::<InvoicePaid>(&user, |sent| {
    sent.queued()
        && sent
            .mail()
            .is_some_and(|email| email.subject() == format!("Invoice #{} is paid", invoice.id))
        && sent.mailable::<InvoicePaidEmail>().is_some_and(|mail| mail.name == user.name)
});
```

当某个频道对可通知对象被跳过时，对应的频道访问器会返回 `None`（例如上面的 Taylor 没有电话号码，因此 `sent.sms()` 为 `None`）。当短信已发送时，可以使用 `sms()` 来检查消息：

```rust
notifications.assert_sent_to_where::<InvoicePaid>(&user, |sent| {
    sent.sms().is_some_and(|sms| sms.text().contains("Thanks!"))
});
```

对于 Slack 和自定义扩展包频道，请将频道类型传递给 `message::<C>()` 以检查构建好的消息：

```rust
use discord_notifications::Discord;
use laravel::notification::Slack;

notifications.assert_sent_to_where::<InvoicePaid>(&team, |sent| {
    sent.message::<Slack>()
        .is_some_and(|message| message.text().contains(&format!("Invoice #{}", invoice.id)))
});

notifications.assert_sent_to_where::<InvoicePaid>(&user, |sent| {
    sent.message::<Discord>()
        .is_some_and(|message| message.content.contains(&format!("Invoice #{}", invoice.id)))
});
```

该模拟工具提供以下断言方法：

| 方法 | 断言或返回值 |
| --- | --- |
| `assert_sent::<T>()` | 类型为 `T` 的通知至少被发送或入队了一次 |
| `assert_sent_to::<T>(&notifiable)` | 类型为 `T` 的通知已发送或入队给该可通知对象 |
| `assert_sent_to_where::<T>(&notifiable, predicate)` | 发送给该可通知对象的类型为 `T` 的通知满足给定谓词 |
| `assert_not_sent_to::<T>(&notifiable)` | 没有类型为 `T` 的通知被发送或入队给该可通知对象 |
| `assert_sent_where::<T>(predicate)` | 发送给某个可通知对象的类型为 `T` 的通知满足给定谓词 |
| `assert_sent_times::<T>(count)` | 类型为 `T` 的通知恰好送达了 `count` 个可通知对象 |
| `assert_not_sent::<T>()` | 没有类型为 `T` 的通知被发送或入队 |
| `assert_nothing_sent()` | 没有任何通知被发送或入队 |
| `sent::<T>()` | 按顺序返回每个类型为 `T` 的 `SentNotification` 及其对应的通知 |

模拟工具会同时记录已发送和已入队的通知；可以使用 `SentNotification::queued()` 来区分它们。

当通知模拟工具处于激活状态时，通知不会到达[邮件模拟工具](/rust/docs/0.x/mail#testing)或[短信模拟工具](/rust/docs/0.x/sms#testing)。若未启用通知模拟工具，这些模拟工具会将通知消息与常规电子邮件和短信一起记录下来。
