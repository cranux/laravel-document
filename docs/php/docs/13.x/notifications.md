# 通知

- [简介](#introduction)
- [生成通知](#generating-notifications)
- [发送通知](#sending-notifications)
    - [使用 Notifiable Trait](#using-the-notifiable-trait)
    - [使用 Notification 门面](#using-the-notification-facade)
    - [指定发送渠道](#specifying-delivery-channels)
    - [队列化通知](#queueing-notifications)
    - [按需通知](#on-demand-notifications)
- [邮件通知](#mail-notifications)
    - [格式化邮件消息](#formatting-mail-messages)
    - [自定义发件人](#customizing-the-sender)
    - [自定义收件人](#customizing-the-recipient)
    - [自定义主题](#customizing-the-subject)
    - [自定义邮件发送器](#customizing-the-mailer)
    - [自定义模板](#customizing-the-templates)
    - [附件](#mail-attachments)
    - [添加标签和元数据](#adding-tags-metadata)
    - [自定义 Symfony 消息](#customizing-the-symfony-message)
    - [使用 Mailable](#using-mailables)
    - [预览邮件通知](#previewing-mail-notifications)
- [Markdown 邮件通知](#markdown-mail-notifications)
    - [生成消息](#generating-the-message)
    - [编写消息](#writing-the-message)
    - [自定义组件](#customizing-the-components)
- [数据库通知](#database-notifications)
    - [先决条件](#database-prerequisites)
    - [格式化数据库通知](#formatting-database-notifications)
    - [访问通知](#accessing-the-notifications)
    - [将通知标记为已读](#marking-notifications-as-read)
- [广播通知](#broadcast-notifications)
    - [先决条件](#broadcast-prerequisites)
    - [格式化广播通知](#formatting-broadcast-notifications)
    - [监听通知](#listening-for-notifications)
- [短信通知](#sms-notifications)
    - [先决条件](#sms-prerequisites)
    - [格式化短信通知](#formatting-sms-notifications)
    - [自定义“发件人”号码](#customizing-the-from-number)
    - [添加客户端引用](#adding-a-client-reference)
    - [短信通知路由](#routing-sms-notifications)
- [Slack 通知](#slack-notifications)
    - [先决条件](#slack-prerequisites)
    - [格式化 Slack 通知](#formatting-slack-notifications)
    - [Slack 交互性](#slack-interactivity)
    - [Slack 通知路由](#routing-slack-notifications)
    - [通知外部 Slack 工作区](#notifying-external-slack-workspaces)
- [通知本地化](#localizing-notifications)
- [测试](#testing)
- [通知事件](#notification-events)
- [自定义渠道](#custom-channels)

<a id="introduction" name="introduction"></a>
## 简介

除了支持[发送电子邮件](/php/docs/13.x/mail)外，Laravel 还支持通过多种发送渠道发送通知，包括电子邮件、短信（通过 [Vonage](https://www.vonage.com/communications-apis/)，原名 Nexmo）以及 [Slack](https://slack.com)。此外，社区还创建了各种[社区构建的通知渠道](https://laravel-notification-channels.com/about/#suggesting-a-new-channel)，用于通过数十种不同的渠道发送通知！通知也可以存储在数据库中，以便在你的 Web 界面中展示。

通常情况下，通知应该是简短的提示性消息，用于告知用户应用程序中发生的事情。例如，如果你正在编写一个计费应用程序，你可能会通过电子邮件和短信渠道向用户发送“发票已支付”通知。

<a id="generating-notifications" name="generating-notifications"></a>
## 生成通知

在 Laravel 中，每条通知都由一个单独的类表示，通常存储在 `app/Notifications` 目录中。如果你的应用程序中还没有这个目录，不用担心——当你运行 `make:notification` Artisan 命令时，它会自动为你创建：

```shell
php artisan make:notification InvoicePaid
```

该命令会在你的 `app/Notifications` 目录中生成一个新的通知类。每个通知类都包含一个 `via` 方法以及数量不等的消息构建方法（例如 `toMail` 或 `toDatabase`），这些方法会将通知转换为针对特定渠道定制的消息。

<a id="sending-notifications" name="sending-notifications"></a>
## 发送通知

<a id="using-the-notifiable-trait" name="using-the-notifiable-trait"></a>
### 使用 Notifiable Trait

通知可以通过两种方式发送：使用 `Notifiable` Trait 的 `notify` 方法，或者使用 `Notification` [门面](/php/docs/13.x/facades)。默认情况下，你的应用程序中的 `App\Models\User` 模型已经包含了 `Notifiable` Trait：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

class User extends Authenticatable
{
    use Notifiable;
}
```

该 Trait 提供的 `notify` 方法期望接收一个通知实例：

```php
use App\Notifications\InvoicePaid;

$user->notify(new InvoicePaid($invoice));
```

> [!NOTE]
> 请记住，你可以在任何模型上使用 `Notifiable` Trait，并不局限于只在 `User` 模型中引入它。

<a id="using-the-notification-facade" name="using-the-notification-facade"></a>
### 使用 Notification 门面

或者，你也可以通过 `Notification` [门面](/php/docs/13.x/facades)发送通知。当你需要向多个可通知实体（例如一个用户集合）发送通知时，这种方式非常有用。要使用该门面发送通知，只需将所有可通知实体和通知实例传递给 `send` 方法：

```php
use Illuminate\Support\Facades\Notification;

Notification::send($users, new InvoicePaid($invoice));
```

你也可以使用 `sendNow` 方法立即发送通知。即使通知实现了 `ShouldQueue` 接口，该方法也会立即发送通知：

```php
Notification::sendNow($developers, new DeploymentCompleted($deployment));
```

<a id="specifying-delivery-channels" name="specifying-delivery-channels"></a>
### 指定发送渠道

每个通知类都有一个 `via` 方法，用于决定通知将通过哪些渠道发送。通知可以通过 `mail`、`database`、`broadcast`、`vonage` 和 `slack` 渠道发送。

> [!NOTE]
> 如果你想使用其他发送渠道（例如 Telegram 或 Pusher），可以查看社区驱动的 [Laravel Notification Channels 网站](http://laravel-notification-channels.com)。

`via` 方法接收一个 `$notifiable` 实例，它是接收该通知的类的实例。你可以使用 `$notifiable` 来决定通知应该通过哪些渠道发送：

```php
/**
 * Get the notification's delivery channels.
 *
 * @return array<int, string>
 */
public function via(object $notifiable): array
{
    return $notifiable->prefers_sms ? ['vonage'] : ['mail', 'database'];
}
```

<a id="queueing-notifications" name="queueing-notifications"></a>
### 队列化通知

> [!WARNING]
> 在将通知放入队列之前，你应该先配置好队列并[启动工作进程](/php/docs/13.x/queues#running-the-queue-worker)。

发送通知可能需要一定时间，尤其是当渠道需要调用外部 API 来投递通知时。为了加快应用程序的响应速度，可以通过在通知类中添加 `ShouldQueue` 接口和 `Queueable` Trait，让通知以队列方式发送。使用 `make:notification` 命令生成的所有通知都已预先导入了该接口和 Trait，因此你可以直接将它们添加到你的通知类中：

```php
<?php

namespace App\Notifications;

use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Notifications\Notification;

class InvoicePaid extends Notification implements ShouldQueue
{
    use Queueable;

    // ...
}
```

一旦将 `ShouldQueue` 接口添加到通知中，你就可以像往常一样发送通知了。Laravel 会检测到类上的 `ShouldQueue` 接口，并自动将通知的发送任务放入队列：

```php
$user->notify(new InvoicePaid($invoice));
```

将通知放入队列时，系统会为每个接收者和渠道的组合创建一个队列任务。例如，如果你的通知有三个接收者和两个渠道，将会向队列分发六个任务。

<a id="delaying-notifications" name="delaying-notifications"></a>
#### 延迟发送通知

如果你想延迟发送通知，可以在实例化通知时链式调用 `delay` 方法：

```php
$delay = now()->plus(minutes: 10);

$user->notify((new InvoicePaid($invoice))->delay($delay));
```

你可以向 `delay` 方法传递一个数组，以指定特定渠道的延迟时间：

```php
$user->notify((new InvoicePaid($invoice))->delay([
    'mail' => now()->plus(minutes: 5),
    'sms' => now()->plus(minutes: 10),
]));
```

或者，你也可以在通知类本身上定义一个 `withDelay` 方法。`withDelay` 方法应该返回一个包含渠道名称和延迟时间的数组：

```php
/**
 * Determine the notification's delivery delay.
 *
 * @return array<string, \Illuminate\Support\Carbon>
 */
public function withDelay(object $notifiable): array
{
    return [
        'mail' => now()->plus(minutes: 5),
        'sms' => now()->plus(minutes: 10),
    ];
}
```

<a id="customizing-the-notification-queue-connection" name="customizing-the-notification-queue-connection"></a>
#### 自定义通知队列连接

默认情况下，队列化的通知将使用应用程序默认的队列连接进行排队。如果你想为特定通知指定不同的队列连接，可以在通知的构造函数中调用 `onConnection` 方法：

```php
<?php

namespace App\Notifications;

use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Notifications\Notification;

class InvoicePaid extends Notification implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new notification instance.
     */
    public function __construct()
    {
        $this->onConnection('redis');
    }
}
```

或者，如果你想为通知支持的每个通知渠道指定特定的队列连接，可以在通知上定义一个 `viaConnections` 方法。该方法应该返回一个由渠道名称和队列连接名称组成的键值对数组：

```php
/**
 * Determine which connections should be used for each notification channel.
 *
 * @return array<string, string>
 */
public function viaConnections(): array
{
    return [
        'mail' => 'redis',
        'database' => 'sync',
    ];
}
```

<a id="customizing-notification-channel-queues" name="customizing-notification-channel-queues"></a>
#### 自定义通知渠道队列

如果你想为通知支持的每个通知渠道指定特定的队列，可以在通知上定义一个 `viaQueues` 方法。该方法应该返回一个由渠道名称和队列名称组成的键值对数组：

```php
/**
 * Determine which queues should be used for each notification channel.
 *
 * @return array<string, string>
 */
public function viaQueues(): array
{
    return [
        'mail' => 'mail-queue',
        'slack' => 'slack-queue',
    ];
}
```

<a id="customizing-queued-notification-job-properties" name="customizing-queued-notification-job-properties"></a>
#### 自定义队列通知任务属性

你可以通过在通知类上定义队列属性来自定义底层队列任务的行为。这些属性将被负责发送通知的队列任务继承：

```php
<?php

namespace App\Notifications;

use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Notifications\Notification;
use Illuminate\Queue\Attributes\FailOnTimeout;
use Illuminate\Queue\Attributes\MaxExceptions;
use Illuminate\Queue\Attributes\Timeout;
use Illuminate\Queue\Attributes\Tries;

#[Tries(5)]
#[Timeout(120)]
#[MaxExceptions(3)]
#[FailOnTimeout]
class InvoicePaid extends Notification implements ShouldQueue
{
    use Queueable;

    // ...
}
```

如果你想通过[加密](/php/docs/13.x/encryption)来确保队列通知数据的隐私性和完整性，请将 `ShouldBeEncrypted` 接口添加到你的通知类中：

```php
<?php

namespace App\Notifications;

use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldBeEncrypted;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Notifications\Notification;

class InvoicePaid extends Notification implements ShouldQueue, ShouldBeEncrypted
{
    use Queueable;

    // ...
}
```

除了直接在通知类上定义这些属性外，你还可以定义 `RetryFor` 属性，或者定义 `backoff` 和 `retryUntil` 方法，以指定队列通知任务的退避策略和重试超时时间：

```php
use DateTime;

/**
 * Calculate the number of seconds to wait before retrying the notification.
 */
public function backoff(): int
{
    return 3;
}

/**
 * Determine the time at which the notification should timeout.
 */
public function retryUntil(): DateTime
{
    return now()->plus(minutes: 5);
}
```

> [!NOTE]
> 有关这些任务属性和方法的更多信息，请参阅关于[队列任务](/php/docs/13.x/queues#max-job-attempts-and-timeout)的文档。

<a id="queued-notification-middleware" name="queued-notification-middleware"></a>
#### 队列通知中间件

队列化的通知可以[像队列任务一样](/php/docs/13.x/queues#job-middleware)定义中间件。首先，在通知类上定义一个 `middleware` 方法。`middleware` 方法会接收 `$notifiable` 和 `$channel` 变量，使你可以根据通知的目标自定义返回的中间件：

```php
use Illuminate\Queue\Middleware\RateLimited;

/**
 * Get the middleware the notification job should pass through.
 *
 * @return array<int, object>
 */
public function middleware(object $notifiable, string $channel)
{
    return match ($channel) {
        'mail' => [new RateLimited('postmark')],
        'slack' => [new RateLimited('slack')],
        default => [],
    };
}
```

<a id="queued-notifications-and-database-transactions" name="queued-notifications-and-database-transactions"></a>
#### 队列通知与数据库事务

当在数据库事务中分发队列通知时，队列可能会在数据库事务提交之前就处理该通知。发生这种情况时，你在数据库事务期间对模型或数据库记录所做的任何更新可能尚未反映到数据库中。此外，在事务中创建的任何模型或数据库记录在数据库中可能还不存在。如果你的通知依赖这些模型，在处理发送队列通知的任务时就可能发生意外错误。

如果你的队列连接的 `after_commit` 配置选项设置为 `false`，你仍然可以在发送通知时调用 `afterCommit` 方法，以指示某个特定的队列通知应在所有打开的数据库事务都提交后再进行分发：

```php
use App\Notifications\InvoicePaid;

$user->notify((new InvoicePaid($invoice))->afterCommit());
```

或者，你也可以在通知的构造函数中调用 `afterCommit` 方法：

```php
<?php

namespace App\Notifications;

use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Notifications\Notification;

class InvoicePaid extends Notification implements ShouldQueue
{
    use Queueable;

    /**
     * Create a new notification instance.
     */
    public function __construct()
    {
        $this->afterCommit();
    }
}
```

> [!NOTE]
> 要了解有关解决这些问题的更多信息，请参阅关于[队列任务与数据库事务](/php/docs/13.x/queues#jobs-and-database-transactions)的文档。

<a id="determining-if-the-queued-notification-should-be-sent" name="determining-if-the-queued-notification-should-be-sent"></a>
#### 确定是否应发送队列通知

在队列通知被分发到队列进行后台处理后，通常会被队列工作进程接收并发送给预期的接收者。

但是，如果你想在队列工作进程处理该通知后，最终决定是否发送该队列通知，可以在通知类上定义一个 `shouldSend` 方法。如果该方法返回 `false`，则不会发送该通知：

```php
/**
 * Determine if the notification should be sent.
 */
public function shouldSend(object $notifiable, string $channel): bool
{
    return $this->invoice->isPaid();
}
```

<a id="after-sending-notifications" name="after-sending-notifications"></a>
#### 发送通知之后

如果你想在通知发送后执行代码，可以在通知类上定义一个 `afterSending` 方法。该方法将接收可通知实体、渠道名称以及来自该渠道的响应：

```php
/**
 * Handle the notification after it has been sent.
 */
public function afterSending(object $notifiable, string $channel, mixed $response): void
{
    // ...
}
```

<a id="on-demand-notifications" name="on-demand-notifications"></a>
### 按需通知

有时你可能需要向未作为应用程序“用户”存储的某人发送通知。使用 `Notification` 门面的 `route` 方法，你可以在发送通知之前指定临时的通知路由信息：

```php
use Illuminate\Broadcasting\Channel;
use Illuminate\Support\Facades\Notification;

Notification::route('mail', 'taylor@example.com')
    ->route('vonage', '5555555555')
    ->route('slack', '#slack-channel')
    ->route('broadcast', [new Channel('channel-name')])
    ->notify(new InvoicePaid($invoice));
```

如果你在向 `mail` 路由发送按需通知时想提供收件人的姓名，可以提供一个数组，其中第一个元素的键为电子邮件地址，值为收件人姓名：

```php
Notification::route('mail', [
    'barrett@example.com' => 'Barrett Blair',
])->notify(new InvoicePaid($invoice));
```

使用 `routes` 方法，你可以一次为多个通知渠道提供临时的路由信息：

```php
Notification::routes([
    'mail' => ['barrett@example.com' => 'Barrett Blair'],
    'vonage' => '5555555555',
])->notify(new InvoicePaid($invoice));
```

<a id="mail-notifications" name="mail-notifications"></a>
## 邮件通知
<a id="formatting-mail-messages" name="formatting-mail-messages"></a>
### 格式化邮件消息

如果通知支持作为电子邮件发送，则应在通知类上定义一个 `toMail` 方法。该方法将接收一个 `$notifiable` 实体，并应返回一个 `Illuminate\Notifications\Messages\MailMessage` 实例。

`MailMessage` 类包含几个简单的方法，可帮助你构建事务性电子邮件消息。邮件消息可以包含文本行以及一个「行动号召」。让我们来看一个 `toMail` 方法的示例：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    $url = url('/invoice/'.$this->invoice->id);

    return (new MailMessage)
        ->greeting('Hello!')
        ->line('One of your invoices has been paid!')
        ->lineIf($this->amount > 0, "Amount paid: {$this->amount}")
        ->action('View Invoice', $url)
        ->line('Thank you for using our application!');
}
```

> [!NOTE]
> 请注意，我们在 `toMail` 方法中使用了 `$this->invoice->id`。你可以将通知生成消息所需的任何数据传递给通知的构造函数。

在此示例中，我们注册了一个问候语、一行文本、一个行动号召，然后是另一行文本。`MailMessage` 对象提供的这些方法使格式化小型事务性电子邮件变得简单快捷。随后，邮件频道会将消息组件转换为美观的响应式 HTML 邮件模板，并附带纯文本版本。以下是 `mail` 频道生成的电子邮件示例：

<img src="https://laravel.com/img/docs/notification-example-2.png">

> [!NOTE]
> 发送邮件通知时，请务必在 `config/app.php` 配置文件中设置 `name` 配置项。该值将用于邮件通知消息的页眉和页脚中。

<a id="error-messages" name="error-messages"></a>
#### 错误消息

有些通知用于告知用户发生了错误，例如发票付款失败。你可以在构建消息时调用 `error` 方法来表明该邮件消息涉及错误。在邮件消息上使用 `error` 方法时，行动号召按钮将显示为红色而不是黑色：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->error()
        ->subject('Invoice Payment Failed')
        ->line('...');
}
```

<a id="other-mail-notification-formatting-options" name="other-mail-notification-formatting-options"></a>
#### 其他邮件通知格式化选项

除了在通知类中定义文本「行」之外，你还可以使用 `view` 方法指定用于渲染通知电子邮件的自定义模板：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)->view(
        'mail.invoice.paid', ['invoice' => $this->invoice]
    );
}
```

你可以将视图名称作为传递给 `view` 方法的数组的第二个元素，从而为邮件消息指定纯文本视图：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)->view(
        ['mail.invoice.paid', 'mail.invoice.paid-text'],
        ['invoice' => $this->invoice]
    );
}
```

或者，如果你的消息只有纯文本视图，也可以使用 `text` 方法：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)->text(
        'mail.invoice.paid-text', ['invoice' => $this->invoice]
    );
}
```

<a id="customizing-the-sender" name="customizing-the-sender"></a>
### 自定义发件人

默认情况下，电子邮件的发件人地址定义在 `config/mail.php` 配置文件中。不过，你可以使用 `from` 方法为特定通知指定发件人地址：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->from('barrett@example.com', 'Barrett Blair')
        ->line('...');
}
```

<a id="customizing-the-recipient" name="customizing-the-recipient"></a>
### 自定义收件人

通过 `mail` 频道发送通知时，通知系统会自动查找可通知实体上的 `email` 属性。你可以通过在可通知实体上定义 `routeNotificationForMail` 方法，来自定义用于投递通知的电子邮件地址：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Illuminate\Notifications\Notification;

class User extends Authenticatable
{
    use Notifiable;

    /**
     * Route notifications for the mail channel.
     *
     * @return  array<string, string>|string
     */
    public function routeNotificationForMail(Notification $notification): array|string
    {
        // Return email address only...
        return $this->email_address;

        // Return email address and name...
        return [$this->email_address => $this->name];
    }
}
```

<a id="customizing-the-subject" name="customizing-the-subject"></a>
### 自定义主题

默认情况下，电子邮件的主题是格式化为「标题大小写（Title Case）」的通知类名。因此，如果你的通知类名为 `InvoicePaid`，则电子邮件的主题将为 `Invoice Paid`。如果你想为消息指定不同的主题，可以在构建消息时调用 `subject` 方法：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->subject('Notification Subject')
        ->line('...');
}
```

<a id="customizing-the-mailer" name="customizing-the-mailer"></a>
### 自定义邮件发送器

默认情况下，邮件通知将使用 `config/mail.php` 配置文件中定义的默认邮件发送器（mailer）发送。不过，你可以在构建消息时调用 `mailer` 方法，在运行时指定不同的邮件发送器：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->mailer('postmark')
        ->line('...');
}
```

<a id="customizing-the-templates" name="customizing-the-templates"></a>
### 自定义模板

你可以通过发布通知包的资源，来修改邮件通知使用的 HTML 和纯文本模板。运行此命令后，邮件通知模板将位于 `resources/views/vendor/notifications` 目录中：

```shell
php artisan vendor:publish --tag=laravel-notifications
```

<a id="mail-attachments" name="mail-attachments"></a>
### 附件

要向邮件通知添加附件，请在构建消息时使用 `attach` 方法。`attach` 方法接收文件的绝对路径作为其第一个参数：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->greeting('Hello!')
        ->attach('/path/to/file');
}
```

> [!NOTE]
> 通知邮件消息提供的 `attach` 方法也接受[可附加对象](/php/docs/13.x/mail#attachable-objects)。请查阅详尽的[可附加对象文档](/php/docs/13.x/mail#attachable-objects)以了解更多信息。

将文件附加到消息时，你还可以将 `array` 作为第二个参数传递给 `attach` 方法，以指定显示名称和 / 或 MIME 类型：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->greeting('Hello!')
        ->attach('/path/to/file', [
            'as' => 'name.pdf',
            'mime' => 'application/pdf',
        ]);
}
```

必要时，可以使用 `attachMany` 方法将多个文件附加到消息中：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->greeting('Hello!')
        ->attachMany([
            '/path/to/forge.svg',
            '/path/to/vapor.svg' => [
                'as' => 'Logo.svg',
                'mime' => 'image/svg+xml',
            ],
        ]);
}
```

你可以使用 `attachFromStorageDisk` 方法来附加位于特定[文件系统磁盘](/php/docs/13.x/filesystem)上的文件。该方法接收磁盘名称以及文件在该磁盘上的路径：

```php
use App\Mail\InvoicePaid as InvoicePaidMailable;

/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): Mailable
{
    return (new InvoicePaidMailable($this->invoice))
        ->to($notifiable->email)
        ->attachFromStorageDisk('s3', '/path/to/file', 'invoice.pdf', [
            'mime' => 'application/pdf',
        ]);
}
```

<a id="raw-data-attachments" name="raw-data-attachments"></a>
#### 原始数据附件

`attachData` 方法可用于将原始字节字符串作为附件附加。调用 `attachData` 方法时，你应提供要分配给该附件的文件名：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->greeting('Hello!')
        ->attachData($this->pdf, 'name.pdf', [
            'mime' => 'application/pdf',
        ]);
}
```

<a id="adding-tags-metadata" name="adding-tags-metadata"></a>
### 添加标签和元数据

一些第三方电子邮件服务提供商（如 Mailgun 和 Postmark）支持消息「标签（tags）」和「元数据（metadata）」，可用于对应用发送的电子邮件进行分组和跟踪。你可以通过 `tag` 和 `metadata` 方法向邮件消息添加标签和元数据：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->greeting('Comment Upvoted!')
        ->tag('upvote')
        ->metadata('comment_id', $this->comment->id);
}
```

如果你的应用正在使用 Mailgun 驱动，可以查阅 Mailgun 文档以获取有关[标签](https://documentation.mailgun.com/docs/mailgun/user-manual/tracking-messages/#tags)和[元数据](https://documentation.mailgun.com/docs/mailgun/user-manual/sending-messages/#attaching-metadata-to-messages)的更多信息。同样，也可以查阅 Postmark 文档以获取有关其对[标签](https://postmarkapp.com/blog/tags-support-for-smtp)和[元数据](https://postmarkapp.com/support/article/1125-custom-metadata-faq)支持的更多信息。

如果你的应用正在使用 Amazon SES 发送电子邮件，则应使用 `metadata` 方法将 [SES "标签"](https://docs.aws.amazon.com/ses/latest/APIReference/API_MessageTag.html)附加到消息中。

<a id="customizing-the-symfony-message" name="customizing-the-symfony-message"></a>
### 自定义 Symfony 消息

`MailMessage` 类的 `withSymfonyMessage` 方法允许你注册一个闭包，该闭包将在发送消息之前以 Symfony Message 实例为参数被调用。这使你能够在消息投递之前对其进行深度自定义：

```php
use Symfony\Component\Mime\Email;

/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->withSymfonyMessage(function (Email $message) {
            $message->getHeaders()->addTextHeader(
                'Custom-Header', 'Header Value'
            );
        });
}
```

<a id="using-mailables" name="using-mailables"></a>
### 使用 Mailable

如有需要，你可以从通知的 `toMail` 方法返回一个完整的 [Mailable 对象](/php/docs/13.x/mail)。当返回 `Mailable` 而不是 `MailMessage` 时，你需要使用 Mailable 对象的 `to` 方法指定消息收件人：

```php
use App\Mail\InvoicePaid as InvoicePaidMailable;
use Illuminate\Mail\Mailable;

/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): Mailable
{
    return (new InvoicePaidMailable($this->invoice))
        ->to($notifiable->email);
}
```

<a id="mailables-and-on-demand-notifications" name="mailables-and-on-demand-notifications"></a>
#### Mailable 与按需通知

如果你正在发送[按需通知](#on-demand-notifications)，传递给 `toMail` 方法的 `$notifiable` 实例将是 `Illuminate\Notifications\AnonymousNotifiable` 的实例，它提供了一个 `routeNotificationFor` 方法，可用于获取按需通知应发送到的电子邮件地址：

```php
use App\Mail\InvoicePaid as InvoicePaidMailable;
use Illuminate\Notifications\AnonymousNotifiable;
use Illuminate\Mail\Mailable;

/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): Mailable
{
    $address = $notifiable instanceof AnonymousNotifiable
        ? $notifiable->routeNotificationFor('mail')
        : $notifiable->email;

    return (new InvoicePaidMailable($this->invoice))
        ->to($address);
}
```

<a id="previewing-mail-notifications" name="previewing-mail-notifications"></a>
### 预览邮件通知

在设计邮件通知模板时，像常规 Blade 模板一样在浏览器中快速预览渲染后的邮件消息会非常方便。为此，Laravel 允许你直接从路由闭包或控制器中返回由邮件通知生成的任何邮件消息。当返回 `MailMessage` 时，它将被渲染并显示在浏览器中，从而无需将其发送到实际电子邮件地址即可快速预览其设计：

```php
use App\Models\Invoice;
use App\Notifications\InvoicePaid;

Route::get('/notification', function () {
    $invoice = Invoice::find(1);

    return (new InvoicePaid($invoice))
        ->toMail($invoice->user);
});
```

<a id="markdown-mail-notifications" name="markdown-mail-notifications"></a>
## Markdown 邮件通知

Markdown 邮件通知使你能够利用邮件通知的预构建模板，同时赋予你更大的自由度来编写更长的自定义消息。由于消息使用 Markdown 编写，Laravel 能够为消息渲染美观的响应式 HTML 模板，同时自动生成对应的纯文本版本。

<a id="generating-the-message" name="generating-the-message"></a>
### 生成消息

要生成带有对应 Markdown 模板的通知，可以使用 `make:notification` Artisan 命令的 `--markdown` 选项：

```shell
php artisan make:notification InvoicePaid --markdown=mail.invoice.paid
```

与所有其他邮件通知一样，使用 Markdown 模板的通知应在其通知类上定义一个 `toMail` 方法。但是，不再使用 `line` 和 `action` 方法来构建通知，而是使用 `markdown` 方法指定应使用的 Markdown 模板名称。你希望提供给模板的数据数组可以作为该方法的第二个参数传入：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    $url = url('/invoice/'.$this->invoice->id);

    return (new MailMessage)
        ->subject('Invoice Paid')
        ->markdown('mail.invoice.paid', ['url' => $url]);
}
```

<a id="writing-the-message" name="writing-the-message"></a>
### 编写消息

Markdown 邮件通知结合使用了 Blade 组件和 Markdown 语法，使你能够在利用 Laravel 预先打造的通知组件的同时轻松构建通知：

```blade
<x-mail::message>
# Invoice Paid

Your invoice has been paid!

<x-mail::button :url="$url">
View Invoice
</x-mail::button>

Thanks,<br>
{{ config('app.name') }}
</x-mail::message>
```

> [!NOTE]
> 编写 Markdown 邮件时请勿使用多余的缩进。根据 Markdown 标准，Markdown 解析器会将缩进内容渲染为代码块。

<a id="button-component" name="button-component"></a>
#### 按钮组件

按钮组件用于渲染一个居中的按钮链接。该组件接收两个参数：`url` 和可选的 `color`。支持的颜色有 `primary`、`green` 和 `red`。你可以根据需要向通知中添加任意数量的按钮组件：

```blade
<x-mail::button :url="$url" color="green">
View Invoice
</x-mail::button>
```

<a id="panel-component" name="panel-component"></a>
#### 面板组件

面板组件会将给定的文本块渲染在一个背景颜色与通知其余部分略有不同的面板中。这使你可以突出显示特定的文本块：

```blade
<x-mail::panel>
This is the panel content.
</x-mail::panel>
```

<a id="table-component" name="table-component"></a>
#### 表格组件

表格组件允许你将 Markdown 表格转换为 HTML 表格。该组件接收 Markdown 表格作为其内容。表格列对齐支持使用默认的 Markdown 表格对齐语法：

```blade
<x-mail::table>
| Laravel       | Table         | Example       |
| ------------- | :-----------: | ------------: |
| Col 2 is      | Centered      | $10           |
| Col 3 is      | Right-Aligned | $20           |
</x-mail::table>
```

<a id="customizing-the-components" name="customizing-the-components"></a>
### 自定义组件

你可以将所有 Markdown 通知组件导出到自己的应用以进行自定义。要导出这些组件，请使用 `vendor:publish` Artisan 命令发布 `laravel-mail` 资源标签：

```shell
php artisan vendor:publish --tag=laravel-mail
```

该命令会将 Markdown 邮件组件发布到 `resources/views/vendor/mail` 目录。`mail` 目录将包含一个 `html` 目录和一个 `text` 目录，其中分别包含每个可用组件的对应表示形式。你可以随心所欲地自定义这些组件。

<a id="customizing-the-css" name="customizing-the-css"></a>
#### 自定义 CSS

导出组件后，`resources/views/vendor/mail/html/themes` 目录将包含一个 `default.css` 文件。你可以自定义该文件中的 CSS，你的样式将会自动内联到 Markdown 通知的 HTML 表示形式中。

如果你想为 Laravel 的 Markdown 组件构建一个全新的主题，可以在 `html/themes` 目录中放置一个 CSS 文件。命名并保存 CSS 文件后，更新 `mail` 配置文件中的 `theme` 选项以匹配你新主题的名称。

要为单个通知自定义主题，可以在构建通知的邮件消息时调用 `theme` 方法。`theme` 方法接收发送通知时应使用的主题名称：

```php
/**
 * Get the mail representation of the notification.
 */
public function toMail(object $notifiable): MailMessage
{
    return (new MailMessage)
        ->theme('invoice')
        ->subject('Invoice Paid')
        ->markdown('mail.invoice.paid', ['url' => $url]);
}
```

<a id="database-notifications" name="database-notifications"></a>
## 数据库通知

<a id="database-prerequisites" name="database-prerequisites"></a>
### 前提条件

`database` 通知频道会将通知信息存储在数据库表中。该表将包含诸如通知类型以及描述该通知的 JSON 数据结构等信息。

你可以查询该表以在应用的用户界面中显示通知。不过在此之前，你需要先创建一个数据库表来保存通知。你可以使用 `make:notifications-table` 命令生成包含适当表结构的[数据库迁移](/php/docs/13.x/migrations)：

```shell
php artisan make:notifications-table

php artisan migrate
```

> [!NOTE]
> 如果你的可通知模型正在使用 [UUID 或 ULID 主键](/php/docs/13.x/eloquent#uuid-and-ulid-keys)，则应在通知表的数据库迁移中将 `morphs` 方法替换为 [uuidMorphs](/php/docs/13.x/migrations#column-method-uuidMorphs) 或 [ulidMorphs](/php/docs/13.x/migrations#column-method-ulidMorphs)。

<a id="formatting-database-notifications" name="formatting-database-notifications"></a>
### 格式化数据库通知

如果通知支持存储在数据库表中，你应在通知类上定义一个 `toDatabase` 或 `toArray` 方法。该方法将接收一个 `$notifiable` 实体，并应返回一个纯 PHP 数组。返回的数组将被编码为 JSON，并存储在 `notifications` 表的 `data` 列中。让我们来看一个 `toArray` 方法的示例：

```php
/**
 * Get the array representation of the notification.
 *
 * @return array<string, mixed>
 */
public function toArray(object $notifiable): array
{
    return [
        'invoice_id' => $this->invoice->id,
        'amount' => $this->invoice->amount,
    ];
}
```

当通知存储在应用的数据库中时，默认情况下 `type` 列将被设置为通知的类名，`read_at` 列将为 `null`。不过，你可以通过在通知类中定义 `databaseType` 和 `initialDatabaseReadAtValue` 方法来自定义此行为：

```php
use Illuminate\Support\Carbon;

/**
 * Get the notification's database type.
 */
public function databaseType(object $notifiable): string
{
    return 'invoice-paid';
}

/**
 * Get the initial value for the "read_at" column.
 */
public function initialDatabaseReadAtValue(): ?Carbon
{
    return null;
}
```

<a id="todatabase-vs-toarray" name="todatabase-vs-toarray"></a>
#### `toDatabase` 与 `toArray` 的对比

`broadcast` 频道也会使用 `toArray` 方法来确定要广播到基于 JavaScript 的前端的数据。如果你希望为 `database` 和 `broadcast` 频道提供两种不同的数组表示形式，则应定义一个 `toDatabase` 方法而不是 `toArray` 方法。
<a id="accessing-the-notifications" name="accessing-the-notifications"></a>
### 访问通知

一旦通知被存储在数据库中，你需要一种便捷的方式从可通知实体中访问它们。Laravel 默认的 `App\Models\User` 模型中所包含的 `Illuminate\Notifications\Notifiable` Trait 提供了一个 `notifications` [Eloquent 关联](/php/docs/13.x/eloquent-relationships)，用于返回该实体的通知。要获取通知，你可以像访问其他任何 Eloquent 关联一样访问此方法。默认情况下，通知将按 `created_at` 时间戳排序，最新的通知位于集合的开头：

```php
$user = App\Models\User::find(1);

foreach ($user->notifications as $notification) {
    echo $notification->type;
}
```

如果你只想检索「未读」通知，可以使用 `unreadNotifications` 关联。同样，这些通知也会按 `created_at` 时间戳排序，最新的通知位于集合的开头：

```php
$user = App\Models\User::find(1);

foreach ($user->unreadNotifications as $notification) {
    echo $notification->type;
}
```

如果你只想检索「已读」通知，可以使用 `readNotifications` 关联：

```php
$user = App\Models\User::find(1);

foreach ($user->readNotifications as $notification) {
    echo $notification->type;
}
```

> [!NOTE]
> 要从 JavaScript 客户端访问通知，你应该为应用定义一个通知控制器，用于返回某个可通知实体（例如当前用户）的通知。然后，你可以从 JavaScript 客户端向该控制器的 URL 发起 HTTP 请求。

<a id="marking-notifications-as-read" name="marking-notifications-as-read"></a>
### 将通知标记为已读

通常，当用户查看通知时，你会希望将其标记为「已读」。`Illuminate\Notifications\Notifiable` Trait 提供了一个 `markAsRead` 方法，用于更新通知数据库记录中的 `read_at` 列：

```php
$user = App\Models\User::find(1);

foreach ($user->unreadNotifications as $notification) {
    $notification->markAsRead();
}
```

不过，你无需遍历每一条通知，而是可以直接在通知集合上调用 `markAsRead` 方法：

```php
$user->unreadNotifications->markAsRead();
```

你也可以使用批量更新查询，在不从数据库中检索通知的情况下将所有通知标记为已读：

```php
$user = App\Models\User::find(1);

$user->unreadNotifications()->update(['read_at' => now()]);
```

你还可以对通知调用 `delete`，以将其从数据表中完全移除：

```php
$user->notifications()->delete();
```

<a id="broadcast-notifications" name="broadcast-notifications"></a>
## 广播通知

<a id="broadcast-prerequisites" name="broadcast-prerequisites"></a>
### 前置条件

在广播通知之前，你应该配置并熟悉 Laravel 的[事件广播](/php/docs/13.x/broadcasting)服务。事件广播提供了一种从基于 JavaScript 的前端响应服务端 Laravel 事件的方式。

<a id="formatting-broadcast-notifications" name="formatting-broadcast-notifications"></a>
### 格式化广播通知

`broadcast` 频道使用 Laravel 的[事件广播](/php/docs/13.x/broadcasting)服务来广播通知，从而让基于 JavaScript 的前端能够实时捕获通知。如果某个通知支持广播，你可以在通知类上定义一个 `toBroadcast` 方法。该方法将接收一个 `$notifiable` 实体，并应返回一个 `BroadcastMessage` 实例。如果 `toBroadcast` 方法不存在，则会使用 `toArray` 方法来收集需要广播的数据。返回的数据将被编码为 JSON 并广播到你的 JavaScript 前端。让我们来看一个 `toBroadcast` 方法的示例：

```php
use Illuminate\Notifications\Messages\BroadcastMessage;

/**
 * Get the broadcastable representation of the notification.
 */
public function toBroadcast(object $notifiable): BroadcastMessage
{
    return new BroadcastMessage([
        'invoice_id' => $this->invoice->id,
        'amount' => $this->invoice->amount,
    ]);
}
```

<a id="broadcast-queue-configuration" name="broadcast-queue-configuration"></a>
#### 广播队列配置

所有广播通知都会被放入队列中等待广播。如果你想配置用于将广播操作推入队列的队列连接或队列名称，可以使用 `BroadcastMessage` 的 `onConnection` 和 `onQueue` 方法：

```php
return (new BroadcastMessage($data))
    ->onConnection('sqs')
    ->onQueue('broadcasts');
```

<a id="customizing-the-notification-type" name="customizing-the-notification-type"></a>
#### 自定义通知类型

除了你指定的数据之外，所有广播通知还包含一个 `type` 字段，其中存储了通知的完整类名。如果你想自定义通知的 `type`，可以在通知类上定义一个 `broadcastType` 方法：

```php
/**
 * Get the type of the notification being broadcast.
 */
public function broadcastType(): string
{
    return 'broadcast.message';
}
```

<a id="listening-for-notifications" name="listening-for-notifications"></a>
### 监听通知

通知将在按照 `{notifiable}.{id}` 约定格式化的私有频道上进行广播。因此，如果你向一个 ID 为 `1` 的 `App\Models\User` 实例发送通知，该通知将在 `App.Models.User.1` 私有频道上广播。使用 [Laravel Echo](/php/docs/13.x/broadcasting#client-side-installation) 时，你可以通过 `notification` 方法轻松地在频道上监听通知：

```js
Echo.private('App.Models.User.' + userId)
    .notification((notification) => {
        console.log(notification.type);
    });
```

<a id="using-react-or-vue" name="using-react-or-vue"></a>
#### 使用 React、Vue 或 Svelte

Laravel Echo 内置了 React、Vue 和 Svelte 钩子（hooks），让监听通知变得轻松自如。首先，调用用于监听通知的 `useEchoNotification` 钩子。当使用该钩子的组件卸载时，`useEchoNotification` 钩子会自动离开频道：

```js tab=React
import { useEchoNotification } from "@laravel/echo-react";

useEchoNotification(
    `App.Models.User.${userId}`,
    (notification) => {
        console.log(notification.type);
    },
);
```

```vue tab=Vue
<script setup lang="ts">
import { useEchoNotification } from "@laravel/echo-vue";

useEchoNotification(
    `App.Models.User.${userId}`,
    (notification) => {
        console.log(notification.type);
    },
);
</script>
```

```svelte tab=Svelte
<script>
import { useEchoNotification } from "@laravel/echo-svelte";

useEchoNotification(
    `App.Models.User.${userId}`,
    (notification) => {
        console.log(notification.type);
    },
);
</script>
```

默认情况下，该钩子会监听所有通知。要指定你想监听的通知类型，可以向 `useEchoNotification` 传入一个类型字符串或类型数组：

```js tab=React
import { useEchoNotification } from "@laravel/echo-react";

useEchoNotification(
    `App.Models.User.${userId}`,
    (notification) => {
        console.log(notification.type);
    },
    'App.Notifications.InvoicePaid',
);
```

```vue tab=Vue
<script setup lang="ts">
import { useEchoNotification } from "@laravel/echo-vue";

useEchoNotification(
    `App.Models.User.${userId}`,
    (notification) => {
        console.log(notification.type);
    },
    'App.Notifications.InvoicePaid',
);
</script>
```

```svelte tab=Svelte
<script>
import { useEchoNotification } from "@laravel/echo-svelte";

useEchoNotification(
    `App.Models.User.${userId}`,
    (notification) => {
        console.log(notification.type);
    },
    'App.Notifications.InvoicePaid',
);
</script>
```

你还可以指定通知载荷数据的结构，从而提供更高的类型安全性和编辑便利性：

```ts
type InvoicePaidNotification = {
    invoice_id: number;
    created_at: string;
};

useEchoNotification<InvoicePaidNotification>(
    `App.Models.User.${userId}`,
    (notification) => {
        console.log(notification.invoice_id);
        console.log(notification.created_at);
        console.log(notification.type);
    },
    'App.Notifications.InvoicePaid',
);
```

<a id="customizing-the-notification-channel" name="customizing-the-notification-channel"></a>
#### 自定义通知频道

如果你想自定义某个实体的广播通知所发送到的频道，可以在可通知实体上定义一个 `receivesBroadcastNotificationsOn` 方法：

```php
<?php

namespace App\Models;

use Illuminate\Broadcasting\PrivateChannel;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

class User extends Authenticatable
{
    use Notifiable;

    /**
     * The channels the user receives notification broadcasts on.
     */
    public function receivesBroadcastNotificationsOn(): string
    {
        return 'users.'.$this->id;
    }
}
```

<a id="sms-notifications" name="sms-notifications"></a>
## 短信通知

<a id="sms-prerequisites" name="sms-prerequisites"></a>
### 前置条件

在 Laravel 中发送短信通知由 [Vonage](https://www.vonage.com/)（前身为 Nexmo）提供支持。在通过 Vonage 发送通知之前，你需要安装 `laravel/vonage-notification-channel` 和 `guzzlehttp/guzzle` 扩展包：

```shell
composer require laravel/vonage-notification-channel guzzlehttp/guzzle
```

该扩展包包含一个[配置文件](https://github.com/laravel/vonage-notification-channel/blob/3.x/config/vonage.php)。不过，你并不需要将此配置文件发布到自己的应用中。只需使用 `VONAGE_KEY` 和 `VONAGE_SECRET` 环境变量来定义你的 Vonage 公钥和密钥即可。

定义好密钥后，你应该设置 `VONAGE_SMS_FROM` 环境变量，用于指定默认发送短信的电话号码。你可以在 Vonage 控制面板中生成该电话号码：

```ini
VONAGE_SMS_FROM=15556666666
```

<a id="formatting-sms-notifications" name="formatting-sms-notifications"></a>
### 格式化短信通知

如果某个通知支持以短信形式发送，你应该在通知类上定义一个 `toVonage` 方法。该方法将接收一个 `$notifiable` 实体，并应返回一个 `Illuminate\Notifications\Messages\VonageMessage` 实例：

```php
use Illuminate\Notifications\Messages\VonageMessage;

/**
 * Get the Vonage / SMS representation of the notification.
 */
public function toVonage(object $notifiable): VonageMessage
{
    return (new VonageMessage)
        ->content('Your SMS message content');
}
```

<a id="unicode-content" name="unicode-content"></a>
#### Unicode 内容

如果你的短信内容包含 Unicode 字符，在构造 `VonageMessage` 实例时应该调用 `unicode` 方法：

```php
use Illuminate\Notifications\Messages\VonageMessage;

/**
 * Get the Vonage / SMS representation of the notification.
 */
public function toVonage(object $notifiable): VonageMessage
{
    return (new VonageMessage)
        ->content('Your unicode message')
        ->unicode();
}
```

<a id="customizing-the-from-number" name="customizing-the-from-number"></a>
### 自定义发件人号码

如果你想使用与 `VONAGE_SMS_FROM` 环境变量所指定号码不同的电话号码来发送某些通知，可以在 `VonageMessage` 实例上调用 `from` 方法：

```php
use Illuminate\Notifications\Messages\VonageMessage;

/**
 * Get the Vonage / SMS representation of the notification.
 */
public function toVonage(object $notifiable): VonageMessage
{
    return (new VonageMessage)
        ->content('Your SMS message content')
        ->from('15554443333');
}
```

<a id="adding-a-client-reference" name="adding-a-client-reference"></a>
### 添加客户端引用标识

如果你想按用户、团队或客户跟踪费用，可以为通知添加一个「客户端引用标识（client reference）」。Vonage 允许你使用该客户端引用标识生成报表，从而更好地了解特定客户的短信使用情况。客户端引用标识可以是任意长度不超过 40 个字符的字符串：

```php
use Illuminate\Notifications\Messages\VonageMessage;

/**
 * Get the Vonage / SMS representation of the notification.
 */
public function toVonage(object $notifiable): VonageMessage
{
    return (new VonageMessage)
        ->clientReference((string) $notifiable->id)
        ->content('Your SMS message content');
}
```

<a id="routing-sms-notifications" name="routing-sms-notifications"></a>
### 路由短信通知

要将 Vonage 通知路由到正确的电话号码，请在你的可通知实体上定义一个 `routeNotificationForVonage` 方法：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Illuminate\Notifications\Notification;

class User extends Authenticatable
{
    use Notifiable;

    /**
     * Route notifications for the Vonage channel.
     */
    public function routeNotificationForVonage(Notification $notification): string
    {
        return $this->phone_number;
    }
}
```

<a id="slack-notifications" name="slack-notifications"></a>
## Slack 通知

<a id="slack-prerequisites" name="slack-prerequisites"></a>
### 前置条件

在发送 Slack 通知之前，你应该通过 Composer 安装 Slack 通知频道：

```shell
composer require laravel/slack-notification-channel
```

此外，你还必须为你的 Slack 工作区创建一个 [Slack 应用](https://api.slack.com/apps?new_app=1)。

如果你只需要向创建该应用的同一个 Slack 工作区发送通知，则应确保你的应用具有 `chat:write`、`chat:write.public` 和 `chat:write.customize` 权限范围（scopes）。这些权限范围可以在 Slack 的「OAuth & Permissions」应用管理选项卡中添加。

接下来，复制该应用的「Bot User OAuth Token」，并将其放入应用 `services.php` 配置文件中的 `slack` 配置数组里。该令牌可以在 Slack 的「OAuth & Permissions」选项卡中找到：

```php
'slack' => [
    'notifications' => [
        'bot_user_oauth_token' => env('SLACK_BOT_USER_OAUTH_TOKEN'),
        'channel' => env('SLACK_BOT_USER_DEFAULT_CHANNEL'),
    ],
],
```

<a id="slack-app-distribution" name="slack-app-distribution"></a>
#### 应用分发

如果你的应用需要向应用用户所拥有的外部 Slack 工作区发送通知，则需要通过 Slack「分发（distribute）」你的应用。应用分发可以在 Slack 中你应用的「Manage Distribution」选项卡中进行管理。应用分发后，你可以使用 [Socialite](/php/docs/13.x/socialite) 代表应用用户[获取 Slack Bot 令牌](/php/docs/13.x/socialite#slack-bot-scopes)。

<a id="formatting-slack-notifications" name="formatting-slack-notifications"></a>
### 格式化 Slack 通知

如果某个通知支持以 Slack 消息形式发送，你应该在通知类上定义一个 `toSlack` 方法。该方法将接收一个 `$notifiable` 实体，并应返回一个 `Illuminate\Notifications\Slack\SlackMessage` 实例。你可以使用 [Slack 的 Block Kit API](https://api.slack.com/block-kit) 构建富文本通知。以下示例可以在 [Slack 的 Block Kit 构建器](https://app.slack.com/block-kit-builder/T01KWS6K23Z#%7B%22blocks%22:%5B%7B%22type%22:%22header%22,%22text%22:%7B%22type%22:%22plain_text%22,%22text%22:%22Invoice%20Paid%22%7D%7D,%7B%22type%22:%22context%22,%22elements%22:%5B%7B%22type%22:%22plain_text%22,%22text%22:%22Customer%20%231234%22%7D%5D%7D,%7B%22type%22:%22section%22,%22text%22:%7B%22type%22:%22plain_text%22,%22text%22:%22An%20invoice%20has%20been%20paid.%22%7D,%22fields%22:%5B%7B%22type%22:%22mrkdwn%22,%22text%22:%22*Invoice%20No:*%5Cn1000%22%7D,%7B%22type%22:%22mrkdwn%22,%22text%22:%22*Invoice%20Recipient:*%5Cntaylor@laravel.com%22%7D%5D%7D,%7B%22type%22:%22divider%22%7D,%7B%22type%22:%22section%22,%22text%22:%7B%22type%22:%22plain_text%22,%22text%22:%22Congratulations!%22%7D%7D%5D%7D) 中预览：

```php
use Illuminate\Notifications\Slack\BlockKit\Blocks\ContextBlock;
use Illuminate\Notifications\Slack\BlockKit\Blocks\SectionBlock;
use Illuminate\Notifications\Slack\SlackMessage;

/**
 * Get the Slack representation of the notification.
 */
public function toSlack(object $notifiable): SlackMessage
{
    return (new SlackMessage)
        ->text('One of your invoices has been paid!')
        ->headerBlock('Invoice Paid')
        ->contextBlock(function (ContextBlock $block) {
            $block->text('Customer #1234');
        })
        ->sectionBlock(function (SectionBlock $block) {
            $block->text('An invoice has been paid.');
            $block->field("*Invoice No:*\n1000")->markdown();
            $block->field("*Invoice Recipient:*\ntaylor@laravel.com")->markdown();
        })
        ->dividerBlock()
        ->sectionBlock(function (SectionBlock $block) {
            $block->text('Congratulations!');
        });
}
```

<a id="using-slacks-block-kit-builder-template" name="using-slacks-block-kit-builder-template"></a>
#### 使用 Slack 的 Block Kit 构建器模板

除了使用流式消息构造器方法来构建 Block Kit 消息外，你还可以将 Slack Block Kit 构建器生成的原始 JSON 载荷直接传给 `usingBlockKitTemplate` 方法：

```php
use Illuminate\Notifications\Slack\SlackMessage;
use Illuminate\Support\Str;

/**
 * Get the Slack representation of the notification.
 */
public function toSlack(object $notifiable): SlackMessage
{
    $template = <<<JSON
        {
          "blocks": [
            {
              "type": "header",
              "text": {
                "type": "plain_text",
                "text": "Team Announcement"
              }
            },
            {
              "type": "section",
              "text": {
                "type": "plain_text",
                "text": "We are hiring!"
              }
            }
          ]
        }
    JSON;

    return (new SlackMessage)
        ->usingBlockKitTemplate($template);
}
```

<a id="slack-interactivity" name="slack-interactivity"></a>
### Slack 交互性

Slack 的 Block Kit 通知系统提供了强大的功能来[处理用户交互](https://api.slack.com/interactivity/handling)。要使用这些功能，你的 Slack 应用需要启用「Interactivity」，并配置一个指向你应用所提供 URL 的「Request URL」。这些设置可以在 Slack 的「Interactivity & Shortcuts」应用管理选项卡中进行管理。

在以下使用了 `actionsBlock` 方法的示例中，Slack 会向你的「Request URL」发送一个 `POST` 请求，其载荷包含点击按钮的 Slack 用户、被点击按钮的 ID 等信息。随后，你的应用可以根据该载荷决定要执行的操作。你还应该[验证该请求](https://api.slack.com/authentication/verifying-requests-from-slack)确实来自 Slack：

```php
use Illuminate\Notifications\Slack\BlockKit\Blocks\ActionsBlock;
use Illuminate\Notifications\Slack\BlockKit\Blocks\ContextBlock;
use Illuminate\Notifications\Slack\BlockKit\Blocks\SectionBlock;
use Illuminate\Notifications\Slack\SlackMessage;

/**
 * Get the Slack representation of the notification.
 */
public function toSlack(object $notifiable): SlackMessage
{
    return (new SlackMessage)
        ->text('One of your invoices has been paid!')
        ->headerBlock('Invoice Paid')
        ->contextBlock(function (ContextBlock $block) {
            $block->text('Customer #1234');
        })
        ->sectionBlock(function (SectionBlock $block) {
            $block->text('An invoice has been paid.');
        })
        ->actionsBlock(function (ActionsBlock $block) {
             // ID defaults to "button_acknowledge_invoice"...
            $block->button('Acknowledge Invoice')->primary();

            // Manually configure the ID...
            $block->button('Deny')->danger()->id('deny_invoice');
        });
}
```

<a id="slack-confirmation-modals" name="slack-confirmation-modals"></a>
#### 确认模态框

如果你希望用户在执行操作前必须先进行确认，可以在定义按钮时调用 `confirm` 方法。`confirm` 方法接收一条提示消息和一个接收 `ConfirmObject` 实例的闭包：

```php
use Illuminate\Notifications\Slack\BlockKit\Blocks\ActionsBlock;
use Illuminate\Notifications\Slack\BlockKit\Blocks\ContextBlock;
use Illuminate\Notifications\Slack\BlockKit\Blocks\SectionBlock;
use Illuminate\Notifications\Slack\BlockKit\Composites\ConfirmObject;
use Illuminate\Notifications\Slack\SlackMessage;

/**
 * Get the Slack representation of the notification.
 */
public function toSlack(object $notifiable): SlackMessage
{
    return (new SlackMessage)
        ->text('One of your invoices has been paid!')
        ->headerBlock('Invoice Paid')
        ->contextBlock(function (ContextBlock $block) {
            $block->text('Customer #1234');
        })
        ->sectionBlock(function (SectionBlock $block) {
            $block->text('An invoice has been paid.');
        })
        ->actionsBlock(function (ActionsBlock $block) {
            $block->button('Acknowledge Invoice')
                ->primary()
                ->confirm(
                    'Acknowledge the payment and send a thank you email?',
                    function (ConfirmObject $dialog) {
                        $dialog->confirm('Yes');
                        $dialog->deny('No');
                    }
                );
        });
}
```

<a id="inspecting-slack-blocks" name="inspecting-slack-blocks"></a>
#### 检查 Slack 区块

如果你想快速检查正在构建的区块，可以在 `SlackMessage` 实例上调用 `dd` 方法。`dd` 方法会生成并输出一个指向 Slack [Block Kit 构建器](https://app.slack.com/block-kit-builder/) 的 URL，用于在浏览器中预览载荷和通知。你也可以向 `dd` 方法传入 `true` 来输出原始载荷：

```php
return (new SlackMessage)
    ->text('One of your invoices has been paid!')
    ->headerBlock('Invoice Paid')
    ->dd();
```

<a id="routing-slack-notifications" name="routing-slack-notifications"></a>
### 路由 Slack 通知

要将 Slack 通知路由到合适的 Slack 团队和频道，请在你的可通知模型上定义一个 `routeNotificationForSlack` 方法。该方法可以返回以下三个值之一：

- `null` —— 将路由推迟到通知自身配置的频道上。你可以在构建 `SlackMessage` 时使用 `to` 方法在通知内部配置频道。
- 一个指定目标 Slack 频道的字符串，例如 `#support-channel`。
- 一个 `SlackRoute` 实例，允许你指定 OAuth 令牌和频道名称，例如 `SlackRoute::make($this->slack_channel, $this->slack_token)`。此方式应用于向外部工作区发送通知。

例如，从 `routeNotificationForSlack` 方法返回 `#support-channel`，会将通知发送到你应用 `services.php` 配置文件中所配置 Bot User OAuth 令牌关联工作区的 `#support-channel` 频道：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Illuminate\Notifications\Notification;

class User extends Authenticatable
{
    use Notifiable;

    /**
     * Route notifications for the Slack channel.
     */
    public function routeNotificationForSlack(Notification $notification): mixed
    {
        return '#support-channel';
    }
}
```

<a id="notifying-external-slack-workspaces" name="notifying-external-slack-workspaces"></a>
### 通知外部 Slack 工作区

> [!NOTE]
> 在向外部 Slack 工作区发送通知之前，你的 Slack 应用必须已完成[分发](#slack-app-distribution)。

当然，你通常还需要向应用用户自己拥有的 Slack 工作区发送通知。为此，你首先需要为该用户获取一个 Slack OAuth 令牌。幸运的是，[Laravel Socialite](/php/docs/13.x/socialite) 内置了一个 Slack 驱动，可让你轻松地通过 Slack 对应用用户进行身份验证并[获取 Bot 令牌](/php/docs/13.x/socialite#slack-bot-scopes)。

获取 Bot 令牌并将其存储到应用的数据库中之后，你可以利用 `SlackRoute::make` 方法将通知路由到该用户的工作区。此外，你的应用可能还需要为用户提供一个选择或指定通知发送目标频道的入口：

```php
<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Illuminate\Notifications\Notification;
use Illuminate\Notifications\Slack\SlackRoute;

class User extends Authenticatable
{
    use Notifiable;

    /**
     * Route notifications for the Slack channel.
     */
    public function routeNotificationForSlack(Notification $notification): mixed
    {
        return SlackRoute::make($this->slack_channel, $this->slack_token);
    }
}
```
<a id="localizing-notifications" name="localizing-notifications"></a>
## 通知本地化

Laravel 允许你使用不同于当前 HTTP 请求的语言环境（locale）发送通知，即使该通知被放入队列，Laravel 也会记住该语言环境。

为此，`Illuminate\Notifications\Notification` 类提供了一个 `locale` 方法用于设置所需的语言。当解析评估通知时，应用程序会切换到该语言环境，并在评估完成后恢复为之前的语言环境：

```php
$user->notify((new InvoicePaid($invoice))->locale('es'));
```

也可以通过 `Notification` 门面为多个可通知实体进行本地化设置：

```php
Notification::locale('es')->send(
    $users, new InvoicePaid($invoice)
);
```

<a id="user-preferred-locales" name="user-preferred-locales"></a>
#### 用户首选语言环境

有时，应用程序会存储每个用户的首选语言环境。通过在可通知模型上实现 `HasLocalePreference` 契约，你可以指示 Laravel 在发送通知时使用这个已存储的语言环境：

```php
use Illuminate\Contracts\Translation\HasLocalePreference;

class User extends Model implements HasLocalePreference
{
    /**
     * Get the user's preferred locale.
     */
    public function preferredLocale(): string
    {
        return $this->locale;
    }
}
```

实现该接口后，Laravel 在向该模型发送通知和可邮寄类（Mailable）时将自动使用首选语言环境。因此，使用该接口时无需调用 `locale` 方法：

```php
$user->notify(new InvoicePaid($invoice));
```

<a id="testing" name="testing"></a>
## 测试

你可以使用 `Notification` 门面的 `fake` 方法来阻止通知被实际发送。通常情况下，发送通知与你实际正在测试的代码无关。大多数时候，只需断言 Laravel 被指示发送了指定的通知就足够了。

调用 `Notification` 门面的 `fake` 方法后，你可以断言通知已被指示发送给用户，甚至可以检查通知接收到的数据：

```php tab=Pest
<?php

use App\Notifications\OrderShipped;
use Illuminate\Support\Facades\Notification;

test('orders can be shipped', function () {
    Notification::fake();

    // Perform order shipping...

    // Assert that no notifications were sent...
    Notification::assertNothingSent();

    // Assert a notification was sent to the given users...
    Notification::assertSentTo(
        [$user], OrderShipped::class
    );

    // Assert a notification was not sent...
    Notification::assertNotSentTo(
        [$user], AnotherNotification::class
    );

    // Assert a notification was sent twice...
    Notification::assertSentTimes(WeeklyReminder::class, 2);

    // Assert that a notification was sent to a user exactly once...
    Notification::assertSentToOnce($user, OrderShipped::class);

    // Assert that a given number of notifications were sent...
    Notification::assertCount(3);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Notifications\OrderShipped;
use Illuminate\Support\Facades\Notification;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_orders_can_be_shipped(): void
    {
        Notification::fake();

        // Perform order shipping...

        // Assert that no notifications were sent...
        Notification::assertNothingSent();

        // Assert a notification was sent to the given users...
        Notification::assertSentTo(
            [$user], OrderShipped::class
        );

        // Assert a notification was not sent...
        Notification::assertNotSentTo(
            [$user], AnotherNotification::class
        );

        // Assert a notification was sent twice...
        Notification::assertSentTimes(WeeklyReminder::class, 2);

        // Assert that a notification was sent to a user exactly once...
        Notification::assertSentToOnce($user, OrderShipped::class);

        // Assert that a given number of notifications were sent...
        Notification::assertCount(3);
    }
}
```

你可以向 `assertSentTo` 或 `assertNotSentTo` 方法传递一个闭包，以断言已发送的通知通过了给定的“真实性测试”。如果至少有一条已发送的通知通过了给定的真实性测试，则断言成功：

```php
Notification::assertSentTo(
    $user,
    function (OrderShipped $notification, array $channels) use ($order) {
        return $notification->order->id === $order->id;
    }
);
```

或者，你可以将预期属性值的数组作为第三个参数传递给 `assertSentTo` 或 `assertNotSentTo`：

```php
Notification::assertSentTo($user, OrderShipped::class, ['order' => $order]);
```

所有指定的属性都必须匹配。普通值使用严格相等进行比较，而 Eloquent 模型则使用其 `is` 方法进行比较。你还可以将预期属性值的数组作为第二个参数传递给 `assertSentOnDemand`。

<a id="testing-on-demand-notifications" name="testing-on-demand-notifications"></a>
#### 按需通知

如果你正在测试的代码会发送[按需通知](#on-demand-notifications)，可以通过 `assertSentOnDemand` 方法测试按需通知是否已发送：

```php
Notification::assertSentOnDemand(OrderShipped::class);
Notification::assertSentOnDemandOnce(OrderShipped::class);
```

通过将闭包作为第二个参数传递给 `assertSentOnDemand` 方法，你可以判断按需通知是否发送到了正确的“路由”地址：

```php
Notification::assertSentOnDemand(
    OrderShipped::class,
    function (OrderShipped $notification, array $channels, object $notifiable) use ($user) {
        return $notifiable->routes['mail'] === $user->email;
    }
);
```

<a id="notification-events" name="notification-events"></a>
## 通知事件

<a id="notification-sending-event" name="notification-sending-event"></a>
#### 通知发送中事件

当通知正在发送时，通知系统会分发 `Illuminate\Notifications\Events\NotificationSending` 事件。该事件包含“可通知”实体以及通知实例本身。你可以在应用程序中为该事件创建[事件监听器](/php/docs/13.x/events)：

```php
use Illuminate\Notifications\Events\NotificationSending;

class CheckNotificationStatus
{
    /**
     * Handle the event.
     */
    public function handle(NotificationSending $event): void
    {
        // ...
    }
}
```

如果 `NotificationSending` 事件的事件监听器在其 `handle` 方法中返回 `false`，则该通知将不会被发送：

```php
/**
 * Handle the event.
 */
public function handle(NotificationSending $event): bool
{
    return false;
}
```

在事件监听器中，你可以访问事件上的 `notifiable`、`notification` 和 `channel` 属性，以了解有关通知接收者或通知本身的更多信息：

```php
/**
 * Handle the event.
 */
public function handle(NotificationSending $event): void
{
    // $event->channel
    // $event->notifiable
    // $event->notification
}
```

<a id="notification-sent-event" name="notification-sent-event"></a>
#### 通知已发送事件

当通知已发送时，通知系统会分发 `Illuminate\Notifications\Events\NotificationSent` [事件](/php/docs/13.x/events)。该事件包含“可通知”实体以及通知实例本身。你可以在应用程序中为该事件创建[事件监听器](/php/docs/13.x/events)：

```php
use Illuminate\Notifications\Events\NotificationSent;

class LogNotification
{
    /**
     * Handle the event.
     */
    public function handle(NotificationSent $event): void
    {
        // ...
    }
}
```

在事件监听器中，你可以访问事件上的 `notifiable`、`notification`、`channel` 和 `response` 属性，以了解有关通知接收者或通知本身的更多信息：

```php
/**
 * Handle the event.
 */
public function handle(NotificationSent $event): void
{
    // $event->channel
    // $event->notifiable
    // $event->notification
    // $event->response
}
```

<a id="custom-channels" name="custom-channels"></a>
## 自定义频道

Laravel 内置了若干通知频道，但你可能需要编写自己的驱动，以便通过其他频道投递通知。Laravel 让这一切变得非常简单。首先，定义一个包含 `send` 方法的类。该方法应接收两个参数：`$notifiable` 和 `$notification`。

在 `send` 方法中，你可以调用通知上的方法来获取你的频道所能识别的消息对象，然后以你希望的任何方式将通知发送给 `$notifiable` 实例：

```php
<?php

namespace App\Notifications;

use Illuminate\Notifications\Notification;

class VoiceChannel
{
    /**
     * Send the given notification.
     */
    public function send(object $notifiable, Notification $notification): void
    {
        $message = $notification->toVoice($notifiable);

        // Send notification to the $notifiable instance...
    }
}
```

定义好通知频道类之后，你可以在任意通知的 `via` 方法中返回该类名。在此示例中，通知的 `toVoice` 方法可以返回你选择用来表示语音消息的任何对象。例如，你可以定义自己的 `VoiceMessage` 类来表示这些消息：

```php
<?php

namespace App\Notifications;

use App\Notifications\Messages\VoiceMessage;
use App\Notifications\VoiceChannel;
use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Notifications\Notification;

class InvoicePaid extends Notification
{
    use Queueable;

    /**
     * Get the notification channels.
     */
    public function via(object $notifiable): string
    {
        return VoiceChannel::class;
    }

    /**
     * Get the voice representation of the notification.
     */
    public function toVoice(object $notifiable): VoiceMessage
    {
        // ...
    }
}
```
