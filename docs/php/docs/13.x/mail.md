# 邮件

- [简介](#introduction)
    - [配置](#configuration)
    - [驱动前提条件](#driver-prerequisites)
    - [故障转移配置](#failover-configuration)
    - [轮询配置](#round-robin-configuration)
- [生成可邮寄类](#generating-mailables)
- [编写可邮寄类](#writing-mailables)
    - [配置发件人](#configuring-the-sender)
    - [配置视图](#configuring-the-view)
    - [视图数据](#view-data)
    - [附件](#attachments)
    - [内联附件](#inline-attachments)
    - [可附加对象](#attachable-objects)
    - [邮件头](#headers)
    - [标签与元数据](#tags-and-metadata)
    - [自定义 Symfony 消息](#customizing-the-symfony-message)
- [Markdown 可邮寄类](#markdown-mailables)
    - [生成 Markdown 可邮寄类](#generating-markdown-mailables)
    - [编写 Markdown 消息](#writing-markdown-messages)
    - [自定义组件](#customizing-the-components)
- [发送邮件](#sending-mail)
    - [邮件队列](#queueing-mail)
- [渲染可邮寄类](#rendering-mailables)
    - [在浏览器中预览可邮寄类](#previewing-mailables-in-the-browser)
- [本地化可邮寄类](#localizing-mailables)
- [测试](#testing-mailables)
    - [测试可邮寄类内容](#testing-mailable-content)
    - [测试可邮寄类发送](#testing-mailable-sending)
- [邮件与本地开发](#mail-and-local-development)
- [事件](#events)
- [自定义传输器](#custom-transports)
    - [其他 Symfony 传输器](#additional-symfony-transports)

<a id="introduction" name="introduction"></a>
## 简介

发送电子邮件并不需要那么复杂。Laravel 基于广受欢迎的 [Symfony Mailer](https://symfony.com/doc/current/mailer.html) 组件，提供了一套简洁、易用的邮件 API。Laravel 和 Symfony Mailer 提供了通过 SMTP、Cloudflare、Mailgun、Postmark、Resend、Amazon SES 和 `sendmail` 发送邮件的驱动，使你能够快速开始通过自己选择的本地或云端服务发送邮件。

<a id="configuration" name="configuration"></a>
### 配置

Laravel 的邮件服务可以通过应用的 `config/mail.php` 配置文件进行配置。在此文件中配置的每个邮件器（mailer）都可以拥有自己独特的配置，甚至拥有自己独特的“传输器（transport）”，从而允许你的应用使用不同的邮件服务来发送特定的邮件消息。例如，你的应用可以使用 Postmark 发送事务性邮件，同时使用 Amazon SES 发送批量邮件。

在你的 `mail` 配置文件中，你会找到一个 `mailers` 配置数组。该数组包含 Laravel 支持的每个主要邮件驱动 / 传输器的示例配置项，而 `default` 配置值则决定了当你的应用需要发送电子邮件消息时默认使用的邮件器。

<a id="driver-prerequisites" name="driver-prerequisites"></a>
### 驱动 / 传输器前提条件

基于 API 的驱动（例如 Mailgun、Postmark 和 Resend）通常比通过 SMTP 服务器发送邮件更简单、更快速。只要条件允许，我们建议你使用这些驱动之一。

<a id="cloudflare-driver" name="cloudflare-driver"></a>
#### Cloudflare 驱动

要使用 Cloudflare 驱动，请通过 Composer 安装 Symfony 的 HTTP Client：

```shell
composer require symfony/http-client
```

接下来，你需要在应用的 `config/mail.php` 配置文件中进行两处修改。首先，将默认邮件器设置为 `cloudflare`：

```php
'default' => env('MAIL_MAILER', 'cloudflare'),
```

其次，将以下配置数组添加到你的 `mailers` 数组中：

```php
'cloudflare' => [
    'transport' => 'cloudflare',
],
```

配置好应用的默认邮件器后，将以下选项添加到你的 `config/services.php` 配置文件中：

```php
'cloudflare' => [
    'account_id' => env('CLOUDFLARE_ACCOUNT_ID'),
    'key' => env('CLOUDFLARE_KEY'),
],
```

<a id="mailgun-driver" name="mailgun-driver"></a>
#### Mailgun 驱动

要使用 Mailgun 驱动，请通过 Composer 安装 Symfony 的 Mailgun Mailer 传输器：

```shell
composer require symfony/mailgun-mailer symfony/http-client
```

接下来，你需要在应用的 `config/mail.php` 配置文件中进行两处修改。首先，将默认邮件器设置为 `mailgun`：

```php
'default' => env('MAIL_MAILER', 'mailgun'),
```

其次，将以下配置数组添加到你的 `mailers` 数组中：

```php
'mailgun' => [
    'transport' => 'mailgun',
    // 'client' => [
    //     'timeout' => 5,
    // ],
],
```

配置好应用的默认邮件器后，将以下选项添加到你的 `config/services.php` 配置文件中：

```php
'mailgun' => [
    'domain' => env('MAILGUN_DOMAIN'),
    'secret' => env('MAILGUN_SECRET'),
    'endpoint' => env('MAILGUN_ENDPOINT', 'api.mailgun.net'),
    'scheme' => 'https',
],
```

如果你使用的不是美国 [Mailgun 区域](https://documentation.mailgun.com/docs/mailgun/api-reference/api-overview#mailgun-regions)，可以在 `services` 配置文件中定义你所在区域的端点：

```php
'mailgun' => [
    'domain' => env('MAILGUN_DOMAIN'),
    'secret' => env('MAILGUN_SECRET'),
    'endpoint' => env('MAILGUN_ENDPOINT', 'api.eu.mailgun.net'),
    'scheme' => 'https',
],
```

<a id="postmark-driver" name="postmark-driver"></a>
#### Postmark 驱动

要使用 [Postmark](https://postmarkapp.com/) 驱动，请通过 Composer 安装 Symfony 的 Postmark Mailer 传输器：

```shell
composer require symfony/postmark-mailer symfony/http-client
```

接下来，将应用的 `config/mail.php` 配置文件中的 `default` 选项设置为 `postmark`。配置好应用的默认邮件器后，确保你的 `config/services.php` 配置文件包含以下选项：

```php
'postmark' => [
    'key' => env('POSTMARK_API_KEY'),
],
```

如果你想指定某个邮件器应使用的 Postmark 消息流（message stream），可以在该邮件器的配置数组中添加 `message_stream_id` 配置选项。该配置数组可以在应用的 `config/mail.php` 配置文件中找到：

```php
'postmark' => [
    'transport' => 'postmark',
    'message_stream_id' => env('POSTMARK_MESSAGE_STREAM_ID'),
    // 'client' => [
    //     'timeout' => 5,
    // ],
],
```

通过这种方式，你还可以配置多个具有不同消息流的 Postmark 邮件器。

<a id="resend-driver" name="resend-driver"></a>
#### Resend 驱动

要使用 [Resend](https://resend.com/) 驱动，请通过 Composer 安装 Resend 的 PHP SDK：

```shell
composer require resend/resend-php
```

接下来，将应用的 `config/mail.php` 配置文件中的 `default` 选项设置为 `resend`。配置好应用的默认邮件器后，确保你的 `config/services.php` 配置文件包含以下选项：

```php
'resend' => [
    'key' => env('RESEND_API_KEY'),
],
```

<a id="ses-driver" name="ses-driver"></a>
#### SES 驱动

要使用 Amazon SES 驱动，你必须先安装适用于 PHP 的 Amazon AWS SDK。你可以通过 Composer 包管理器安装此库：

```shell
composer require aws/aws-sdk-php
```

接下来，将应用的 `config/mail.php` 配置文件中的 `default` 选项设置为 `ses`，并确认你的 `config/services.php` 配置文件包含以下选项：

```php
'ses' => [
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
],
```

要通过会话令牌使用 AWS [临时凭证](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_use-resources.html)，可以在应用的 SES 配置中添加一个 `token` 键：

```php
'ses' => [
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    'token' => env('AWS_SESSION_TOKEN'),
],
```

要与 SES 的[订阅管理功能](https://docs.aws.amazon.com/ses/latest/dg/sending-email-subscription-management.html)交互，可以在邮件消息的 [headers](#headers) 方法返回的数组中返回 `X-Ses-List-Management-Options` 头：

```php
/**
 * Get the message headers.
 */
public function headers(): Headers
{
    return new Headers(
        text: [
            'X-Ses-List-Management-Options' => 'contactListName=MyContactList;topicName=MyTopic',
        ],
    );
}
```

要通过 SES [租户](https://docs.aws.amazon.com/ses/latest/dg/tenants.html)发送电子邮件，可以从 `headers` 方法返回 `X-Ses-Tenant-Name` 头。Laravel 在发送消息时会将该头的值作为 `TenantName` 选项传递给 SES：

```php
public function headers(): Headers
{
    return new Headers(
        text: [
            'X-Ses-Tenant-Name' => 'tenant-id',
        ],
    );
}
```

如果你想定义 Laravel 在发送电子邮件时应传递给 AWS SDK 的 `SendEmail` 方法的[附加选项](https://docs.aws.amazon.com/aws-sdk-php/v3/api/api-sesv2-2019-09-27.html#sendemail)，可以在你的 `ses` 配置中定义一个 `options` 数组：

```php
'ses' => [
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    'options' => [
        'ConfigurationSetName' => 'MyConfigurationSet',
        'EmailTags' => [
            ['Name' => 'foo', 'Value' => 'bar'],
        ],
    ],
],
```

<a id="failover-configuration" name="failover-configuration"></a>
### 故障转移配置

有时，你配置用于发送应用邮件的外部服务可能会宕机。在这些情况下，定义一个或多个备用邮件投递配置会非常有用，以便在主投递驱动宕机时使用。

为此，你应该在应用的 `mail` 配置文件中定义一个使用 `failover` 传输器的邮件器。你的应用 `failover` 邮件器的配置数组应包含一个 `mailers` 数组，用于指定在投递时应按什么顺序选择已配置的邮件器：

```php
'mailers' => [
    'failover' => [
        'transport' => 'failover',
        'mailers' => [
            'postmark',
            'mailgun',
            'sendmail',
        ],
        'retry_after' => 60,
    ],

    // ...
],
```

配置好使用 `failover` 传输器的邮件器后，你需要在应用的 `.env` 文件中将故障转移邮件器设置为默认邮件器，以启用故障转移功能：

```ini
MAIL_MAILER=failover
```

<a id="round-robin-configuration" name="round-robin-configuration"></a>
### 轮询配置

`roundrobin` 传输器允许你将邮件发送工作负载分配到多个邮件器上。首先，在应用的 `mail` 配置文件中定义一个使用 `roundrobin` 传输器的邮件器。你的应用 `roundrobin` 邮件器的配置数组应包含一个 `mailers` 数组，用于指定应使用哪些已配置的邮件器进行投递：

```php
'mailers' => [
    'roundrobin' => [
        'transport' => 'roundrobin',
        'mailers' => [
            'ses',
            'postmark',
        ],
        'retry_after' => 60,
    ],

    // ...
],
```

定义好轮询邮件器后，你应该在应用的 `mail` 配置文件中将其名称指定为 `default` 配置键的值，从而将该邮件器设置为应用使用的默认邮件器：

```php
'default' => env('MAIL_MAILER', 'roundrobin'),
```

轮询传输器会从已配置的邮件器列表中随机选择一个邮件器，然后针对随后的每封电子邮件切换到下一个可用的邮件器。与用于实现*[高可用性](https://en.wikipedia.org/wiki/High_availability)*的 `failover` 传输器不同，`roundrobin` 传输器提供的是*[负载均衡](https://en.wikipedia.org/wiki/Load_balancing_(computing))*。

<a id="generating-mailables" name="generating-mailables"></a>
## 生成可邮寄类

在构建 Laravel 应用时，应用发送的每种类型的电子邮件都由一个“可邮寄（mailable）”类表示。这些类存储在 `app/Mail` 目录中。如果在你的应用中没有看到此目录也不必担心，当你使用 `make:mail` Artisan 命令创建第一个可邮寄类时，系统会自动为你生成该目录：

```shell
php artisan make:mail OrderShipped
```

<a id="writing-mailables" name="writing-mailables"></a>
## 编写可邮寄类

生成可邮寄类后，打开它以查看其中的内容。可邮寄类的配置是在多个方法中完成的，包括 `envelope`、`content` 和 `attachments` 方法。

`envelope` 方法返回一个 `Illuminate\Mail\Mailables\Envelope` 对象，用于定义消息的主题以及（有时）收件人。`content` 方法返回一个 `Illuminate\Mail\Mailables\Content` 对象，用于定义将用于生成消息内容的 [Blade 模板](/php/docs/13.x/blade)。

<a id="configuring-the-sender" name="configuring-the-sender"></a>
### 配置发件人

<a id="using-the-envelope" name="using-the-envelope"></a>
#### 使用 Envelope

首先，让我们探讨如何配置电子邮件的发件人——换句话说，也就是邮件将“来自（from）”谁。有两种方法可以配置发件人。第一种，你可以在消息的信封（envelope）上指定“from”地址：

```php
use Illuminate\Mail\Mailables\Address;
use Illuminate\Mail\Mailables\Envelope;

/**
 * Get the message envelope.
 */
public function envelope(): Envelope
{
    return new Envelope(
        from: new Address('jeffrey@example.com', 'Jeffrey Way'),
        subject: 'Order Shipped',
    );
}
```

如果需要，你还可以指定一个 `replyTo` 地址：

```php
return new Envelope(
    from: new Address('jeffrey@example.com', 'Jeffrey Way'),
    replyTo: [
        new Address('taylor@example.com', 'Taylor Otwell'),
    ],
    subject: 'Order Shipped',
);
```

<a id="using-a-global-from-address" name="using-a-global-from-address"></a>
#### 使用全局 `from` 地址

但是，如果你的应用对所有电子邮件都使用相同的“from”地址，那么在生成的每个可邮寄类中都添加它就会变得很繁琐。相反，你可以在 `config/mail.php` 配置文件中指定一个全局的“from”地址。如果可邮寄类中没有指定其他“from”地址，就会使用该地址：

```php
'from' => [
    'address' => env('MAIL_FROM_ADDRESS', 'hello@example.com'),
    'name' => env('MAIL_FROM_NAME', 'Example'),
],
```

此外，你还可以在 `config/mail.php` 配置文件中定义一个全局的“reply_to”地址：

```php
'reply_to' => [
    'address' => 'example@example.com',
    'name' => 'App Name',
],
```

<a id="configuring-the-view" name="configuring-the-view"></a>
### 配置视图

在可邮寄类的 `content` 方法中，你可以定义 `view`，即渲染邮件内容时应使用的模板。由于每封邮件通常都使用 [Blade 模板](/php/docs/13.x/blade)来渲染其内容，因此你在构建邮件 HTML 时可以充分享受 Blade 模板引擎的强大功能与便利性：

```php
/**
 * Get the message content definition.
 */
public function content(): Content
{
    return new Content(
        view: 'mail.orders.shipped',
    );
}
```

> [!NOTE]
> 你可以创建一个 `resources/views/mail` 目录来存放所有的电子邮件模板；不过，你也可以自由地将它们放置在 `resources/views` 目录中的任何位置。

<a id="plain-text-emails" name="plain-text-emails"></a>
#### 纯文本邮件

如果你想定义电子邮件的纯文本版本，可以在创建消息的 `Content` 定义时指定纯文本模板。与 `view` 参数一样，`text` 参数应为用于渲染邮件内容的模板名称。你可以自由地同时定义消息的 HTML 版本和纯文本版本：

```php
/**
 * Get the message content definition.
 */
public function content(): Content
{
    return new Content(
        view: 'mail.orders.shipped',
        text: 'mail.orders.shipped-text'
    );
}
```

为了表意更清晰，`html` 参数也可以作为 `view` 参数的别名使用：

```php
return new Content(
    html: 'mail.orders.shipped',
    text: 'mail.orders.shipped-text'
);
```

<a id="view-data" name="view-data"></a>
### 视图数据

<a id="via-public-properties" name="via-public-properties"></a>
#### 通过公共属性

通常，你会希望向视图传递一些数据，以便在渲染邮件的 HTML 时使用。有两种方法可以使数据在视图中可用。第一种，可邮寄类上定义的任何公共（public）属性都会自动在视图中可用。因此，举例来说，你可以将数据传入可邮寄类的构造函数，并将其赋值给类上定义的公共属性：

```php
<?php

namespace App\Mail;

use App\Models\Order;
use Illuminate\Bus\Queueable;
use Illuminate\Mail\Mailable;
use Illuminate\Mail\Mailables\Content;
use Illuminate\Queue\SerializesModels;

class OrderShipped extends Mailable
{
    use Queueable, SerializesModels;

    /**
     * Create a new message instance.
     */
    public function __construct(
        public Order $order,
    ) {}

    /**
     * Get the message content definition.
     */
    public function content(): Content
    {
        return new Content(
            view: 'mail.orders.shipped',
        );
    }
}
```

一旦数据被赋值给公共属性，它就会自动在视图中可用，因此你可以像在 Blade 模板中访问任何其他数据一样访问它：

```blade
<div>
    Price: {{ $order->price }}
</div>
```

<a id="via-the-with-parameter" name="via-the-with-parameter"></a>
#### 通过 `with` 参数：

如果你想在电子邮件数据发送到模板之前自定义其格式，可以通过 `Content` 定义的 `with` 参数手动将数据传递给视图。通常，你仍然会通过可邮寄类的构造函数传入数据；不过，你应该将这些数据赋值给 `protected` 或 `private` 属性，这样数据就不会自动在模板中可用：

```php
<?php

namespace App\Mail;

use App\Models\Order;
use Illuminate\Bus\Queueable;
use Illuminate\Mail\Mailable;
use Illuminate\Mail\Mailables\Content;
use Illuminate\Queue\SerializesModels;

class OrderShipped extends Mailable
{
    use Queueable, SerializesModels;

    /**
     * Create a new message instance.
     */
    public function __construct(
        protected Order $order,
    ) {}

    /**
     * Get the message content definition.
     */
    public function content(): Content
    {
        return new Content(
            view: 'mail.orders.shipped',
            with: [
                'orderName' => $this->order->name,
                'orderPrice' => $this->order->price,
            ],
        );
    }
}
```

一旦通过 `with` 参数传递了数据，它就会自动在视图中可用，因此你可以像在 Blade 模板中访问任何其他数据一样访问它：

```blade
<div>
    Price: {{ $orderPrice }}
</div>
```

<a id="attachments" name="attachments"></a>
### 附件

要向电子邮件添加附件，你需要将附件添加到消息的 `attachments` 方法返回的数组中。首先，你可以通过向 `Attachment` 类提供的 `fromPath` 方法提供文件路径来添加附件：

```php
use Illuminate\Mail\Mailables\Attachment;

/**
 * Get the attachments for the message.
 *
 * @return array<int, \Illuminate\Mail\Mailables\Attachment>
 */
public function attachments(): array
{
    return [
        Attachment::fromPath('/path/to/file'),
    ];
}
```

向消息附加文件时，你还可以使用 `as` 和 `withMime` 方法指定附件的显示名称和 / 或 MIME 类型：

```php
/**
 * Get the attachments for the message.
 *
 * @return array<int, \Illuminate\Mail\Mailables\Attachment>
 */
public function attachments(): array
{
    return [
        Attachment::fromPath('/path/to/file')
            ->as('name.pdf')
            ->withMime('application/pdf'),
    ];
}
```
<a id="attaching-files-from-disk" name="attaching-files-from-disk"></a>
#### 从磁盘附加文件

如果你已将文件存储在某个[文件系统磁盘](/php/docs/13.x/filesystem)上，可以使用 `fromStorage` 附件方法将其附加到邮件中：

```php
/**
 * Get the attachments for the message.
 *
 * @return array<int, \Illuminate\Mail\Mailables\Attachment>
 */
public function attachments(): array
{
    return [
        Attachment::fromStorage('/path/to/file'),
    ];
}
```

当然，你也可以指定附件的名称和 MIME 类型：

```php
/**
 * Get the attachments for the message.
 *
 * @return array<int, \Illuminate\Mail\Mailables\Attachment>
 */
public function attachments(): array
{
    return [
        Attachment::fromStorage('/path/to/file')
            ->as('name.pdf')
            ->withMime('application/pdf'),
    ];
}
```

如果你需要指定默认磁盘之外的存储磁盘，可以使用 `fromStorageDisk` 方法：

```php
/**
 * Get the attachments for the message.
 *
 * @return array<int, \Illuminate\Mail\Mailables\Attachment>
 */
public function attachments(): array
{
    return [
        Attachment::fromStorageDisk('s3', '/path/to/file')
            ->as('name.pdf')
            ->withMime('application/pdf'),
    ];
}
```

<a id="raw-data-attachments" name="raw-data-attachments"></a>
#### 原始数据附件

可以使用 `fromData` 附件方法将原始字节字符串作为附件附加到邮件中。例如，如果你在内存中生成了一个 PDF，希望在不写入磁盘的情况下将其附加到邮件中，就可以使用此方法。`fromData` 方法接受一个用于解析原始数据字节的闭包，以及应分配给该附件的名称：

```php
/**
 * Get the attachments for the message.
 *
 * @return array<int, \Illuminate\Mail\Mailables\Attachment>
 */
public function attachments(): array
{
    return [
        Attachment::fromData(fn () => $this->pdf, 'Report.pdf')
            ->withMime('application/pdf'),
    ];
}
```

<a id="inline-attachments" name="inline-attachments"></a>
### 内联附件

在邮件中嵌入内联图片通常比较繁琐；不过，Laravel 提供了一种便捷的方式来为邮件附加图片。要嵌入内联图片，请在邮件模板中使用 `$message` 变量的 `embed` 方法。Laravel 会自动让 `$message` 变量在你的所有邮件模板中可用，因此你无需担心手动传入该变量：

```blade
<body>
    Here is an image:

    <img src="{{ $message->embed($pathToImage) }}">
</body>
```

> [!WARNING]
> `$message` 变量在纯文本邮件模板中不可用，因为纯文本邮件不使用内联附件。

<a id="embedding-raw-data-attachments" name="embedding-raw-data-attachments"></a>
#### 嵌入原始数据附件

如果你已经拥有想要嵌入邮件模板中的原始图片数据字符串，可以调用 `$message` 变量的 `embedData` 方法。调用 `embedData` 方法时，你需要提供一个应分配给该嵌入图片的文件名：

```blade
<body>
    Here is an image from raw data:

    <img src="{{ $message->embedData($data, 'example-image.jpg') }}">
</body>
```

<a id="attachable-objects" name="attachable-objects"></a>
### 可附加对象

虽然通过简单的字符串路径将文件附加到邮件通常已经足够，但在许多情况下，应用程序中的可附加实体是由类表示的。例如，如果你的应用程序正在向邮件附加一张照片，应用程序中可能还有一个表示该照片的 `Photo` 模型。在这种情况下，直接将 `Photo` 模型传递给 `attach` 方法岂不是非常方便？可附加对象正是为此而生。

要开始使用，请在需要支持附加到邮件的对象上实现 `Illuminate\Contracts\Mail\Attachable` 接口。该接口要求你的类定义一个 `toMailAttachment` 方法，并返回一个 `Illuminate\Mail\Attachment` 实例：

```php
<?php

namespace App\Models;

use Illuminate\Contracts\Mail\Attachable;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Mail\Attachment;

class Photo extends Model implements Attachable
{
    /**
     * Get the attachable representation of the model.
     */
    public function toMailAttachment(): Attachment
    {
        return Attachment::fromPath('/path/to/file');
    }
}
```

定义好可附加对象后，你可以在构建邮件时从 `attachments` 方法中返回该对象的实例：

```php
/**
 * Get the attachments for the message.
 *
 * @return array<int, \Illuminate\Mail\Mailables\Attachment>
 */
public function attachments(): array
{
    return [$this->photo];
}
```

当然，附件数据也可能存储在 Amazon S3 等远程文件存储服务上。因此，Laravel 也允许你从存储在应用程序某个[文件系统磁盘](/php/docs/13.x/filesystem)上的数据生成附件实例：

```php
// Create an attachment from a file on your default disk...
return Attachment::fromStorage($this->path);

// Create an attachment from a file on a specific disk...
return Attachment::fromStorageDisk('backblaze', $this->path);
```

此外，你还可以通过内存中的数据创建附件实例。为此，请向 `fromData` 方法提供一个闭包。该闭包应返回表示该附件的原始数据：

```php
return Attachment::fromData(fn () => $this->content, 'Photo Name');
```

Laravel 还提供了其他方法供你自定义附件。例如，你可以使用 `as` 和 `withMime` 方法来自定义文件的名称和 MIME 类型：

```php
return Attachment::fromPath('/path/to/file')
    ->as('Photo Name')
    ->withMime('image/jpeg');
```

<a id="headers" name="headers"></a>
### 邮件头

有时你可能需要向发送的邮件附加额外的邮件头。例如，你可能需要设置自定义的 `Message-Id` 或其他任意文本邮件头。

为此，请在你的 Mailable 类中定义一个 `headers` 方法。`headers` 方法应返回一个 `Illuminate\Mail\Mailables\Headers` 实例。该类接受 `messageId`、`references` 和 `text` 参数。当然，你只需提供特定邮件所需的参数即可：

```php
use Illuminate\Mail\Mailables\Headers;

/**
 * Get the message headers.
 */
public function headers(): Headers
{
    return new Headers(
        messageId: 'custom-message-id@example.com',
        references: ['previous-message@example.com'],
        text: [
            'X-Custom-Header' => 'Custom Value',
        ],
    );
}
```

<a id="tags-and-metadata" name="tags-and-metadata"></a>
### 标签与元数据

一些第三方邮件服务商（如 Mailgun 和 Postmark）支持邮件“标签”和“元数据”，可用于对应用程序发送的邮件进行分组和追踪。你可以通过 `Envelope` 定义向邮件添加标签和元数据：

```php
use Illuminate\Mail\Mailables\Envelope;

/**
 * Get the message envelope.
 *
 * @return \Illuminate\Mail\Mailables\Envelope
 */
public function envelope(): Envelope
{
    return new Envelope(
        subject: 'Order Shipped',
        tags: ['shipment'],
        metadata: [
            'order_id' => $this->order->id,
        ],
    );
}
```

如果你的应用程序使用的是 Mailgun 驱动，可以查阅 Mailgun 文档以了解有关[标签](https://documentation.mailgun.com/docs/mailgun/user-manual/tracking-messages/#tags)和[元数据](https://documentation.mailgun.com/docs/mailgun/user-manual/sending-messages/#attaching-metadata-to-messages)的更多信息。同样，你也可以查阅 Postmark 文档以了解其对[标签](https://postmarkapp.com/blog/tags-support-for-smtp)和[元数据](https://postmarkapp.com/support/article/1125-custom-metadata-faq)的支持情况。

如果你的应用程序使用 Amazon SES 发送邮件，则应使用 `metadata` 方法将 [SES “标签”](https://docs.aws.amazon.com/ses/latest/APIReference/API_MessageTag.html)附加到邮件中。

<a id="customizing-the-symfony-message" name="customizing-the-symfony-message"></a>
### 自定义 Symfony Message

Laravel 的邮件功能由 Symfony Mailer 提供支持。Laravel 允许你注册自定义回调，这些回调会在发送邮件前接收 Symfony Message 实例并被调用，从而让你有机会在发送之前对邮件进行深度自定义。为此，请在你的 `Envelope` 定义中设置 `using` 参数：

```php
use Illuminate\Mail\Mailables\Envelope;
use Symfony\Component\Mime\Email;

/**
 * Get the message envelope.
 */
public function envelope(): Envelope
{
    return new Envelope(
        subject: 'Order Shipped',
        using: [
            function (Email $message) {
                // ...
            },
        ]
    );
}
```

<a id="markdown-mailables" name="markdown-mailables"></a>
## Markdown Mailable

Markdown Mailable 邮件消息使你能够在 Mailable 中利用[邮件通知](/php/docs/13.x/notifications#mail-notifications)预构建的模板和组件。由于邮件是使用 Markdown 编写的，Laravel 能够为其渲染美观且响应式的 HTML 模板，同时自动生成对应的纯文本版本。

<a id="generating-markdown-mailables" name="generating-markdown-mailables"></a>
### 生成 Markdown Mailable

要生成带有对应 Markdown 模板的 Mailable，可以使用 `make:mail` Artisan 命令的 `--markdown` 选项：

```shell
php artisan make:mail OrderShipped --markdown=mail.orders.shipped
```

然后，在 `content` 方法中配置 Mailable 的 `Content` 定义时，使用 `markdown` 参数代替 `view` 参数：

```php
use Illuminate\Mail\Mailables\Content;

/**
 * Get the message content definition.
 */
public function content(): Content
{
    return new Content(
        markdown: 'mail.orders.shipped',
        with: [
            'url' => $this->orderUrl,
        ],
    );
}
```

<a id="writing-markdown-messages" name="writing-markdown-messages"></a>
### 编写 Markdown 邮件

Markdown Mailable 结合了 Blade 组件与 Markdown 语法，使你能够在利用 Laravel 预构建邮件 UI 组件的同时轻松编写邮件内容：

```blade
<x-mail::message>
# Order Shipped

Your order has been shipped!

<x-mail::button :url="$url">
View Order
</x-mail::button>

Thanks,<br>
{{ config('app.name') }}
</x-mail::message>
```

> [!NOTE]
> 编写 Markdown 邮件时请勿使用多余的缩进。根据 Markdown 标准，Markdown 解析器会将缩进的内容渲染为代码块。

> [!WARNING]
> Blade 的 `{{ }}` 输出语句会转义 HTML 但不会转义 Markdown，因此用户提供的数据中包含的 Markdown 语法（如链接和图片）会在邮件中被渲染。如需转义链接和图片语法，请在 `AppServiceProvider` 的 `boot` 方法中调用 `Illuminate\Mail\Markdown::withSecuredEncoding()`。

<a id="button-component" name="button-component"></a>
#### 按钮组件

按钮组件会渲染一个居中的按钮链接。该组件接受两个参数：`url` 和可选的 `color`。支持的颜色包括 `primary`、`success` 和 `error`。你可以根据需要向邮件中添加任意数量的按钮组件：

```blade
<x-mail::button :url="$url" color="success">
View Order
</x-mail::button>
```

<a id="panel-component" name="panel-component"></a>
#### 面板组件

面板组件会将给定的文本块渲染在一个背景色与邮件其余部分略有不同的面板中，从而让你能够吸引读者对特定文本块的注意力：

```blade
<x-mail::panel>
This is the panel content.
</x-mail::panel>
```

<a id="table-component" name="table-component"></a>
#### 表格组件

表格组件允许你将 Markdown 表格转换为 HTML 表格。该组件接受 Markdown 表格作为其内容，并支持使用默认的 Markdown 表格对齐语法设置列对齐方式：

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

你可以将所有 Markdown 邮件组件导出到自己的应用程序中进行自定义。要导出这些组件，请使用 `vendor:publish` Artisan 命令发布 `laravel-mail` 资源标签：

```shell
php artisan vendor:publish --tag=laravel-mail
```

该命令会将 Markdown 邮件组件发布到 `resources/views/vendor/mail` 目录。`mail` 目录将包含 `html` 和 `text` 两个目录，分别存放每个可用组件的对应表示形式。你可以随心所欲地自定义这些组件。

<a id="customizing-the-css" name="customizing-the-css"></a>
#### 自定义 CSS

导出组件后，`resources/views/vendor/mail/html/themes` 目录中将包含一个 `default.css` 文件。你可以自定义此文件中的 CSS，你的样式将自动转换为 Markdown 邮件 HTML 版本中的内联 CSS 样式。

如果你想为 Laravel 的 Markdown 组件构建一个全新的主题，可以在 `html/themes` 目录中放置一个 CSS 文件。命名并保存 CSS 文件后，请更新应用程序 `config/mail.php` 配置文件中的 `theme` 选项，使其与新主题的名称相匹配。

要为单个 Mailable 自定义主题，可以将 Mailable 类的 `$theme` 属性设置为发送该 Mailable 时应使用的主题名称。

<a id="sending-mail" name="sending-mail"></a>
## 发送邮件

要发送邮件，请使用 `Mail` [门面](/php/docs/13.x/facades)上的 `to` 方法。`to` 方法接受电子邮件地址、用户实例或用户集合。如果你传入一个对象或对象集合，邮件发送器在确定收件人时会自动使用它们的 `email` 和 `name` 属性，因此请确保你的对象上存在这些属性。指定收件人后，你可以将 Mailable 类的实例传递给 `send` 方法：

```php
<?php

namespace App\Http\Controllers;

use App\Mail\OrderShipped;
use App\Models\Order;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Mail;

class OrderShipmentController extends Controller
{
    /**
     * Ship the given order.
     */
    public function store(Request $request): RedirectResponse
    {
        $order = Order::findOrFail($request->order_id);

        // Ship the order...

        Mail::to($request->user())->send(new OrderShipped($order));

        return redirect('/orders');
    }
}
```

在发送邮件时，你不仅限于指定“收件人（to）”。你可以通过链式调用对应的方法自由设置“收件人（to）”、“抄送（cc）”和“密送（bcc）”：

```php
Mail::to($request->user())
    ->cc($moreUsers)
    ->bcc($evenMoreUsers)
    ->send(new OrderShipped($order));
```

<a id="looping-over-recipients" name="looping-over-recipients"></a>
#### 遍历收件人

有时，你可能需要通过遍历收件人 / 电子邮件地址数组来向一组收件人发送 Mailable。但是，由于 `to` 方法会将电子邮件地址追加到 Mailable 的收件人列表中，循环的每次迭代都会再次向之前的所有收件人发送邮件。因此，你应该始终为每个收件人重新创建 Mailable 实例：

```php
foreach (['taylor@example.com', 'dries@example.com'] as $recipient) {
    Mail::to($recipient)->send(new OrderShipped($order));
}
```

<a id="sending-mail-via-a-specific-mailer" name="sending-mail-via-a-specific-mailer"></a>
#### 通过指定邮件发送器发送邮件

默认情况下，Laravel 将使用应用程序 `mail` 配置文件中配置的 `default` 邮件发送器来发送邮件。不过，你也可以使用 `mailer` 方法，通过指定的邮件发送器配置来发送邮件：

```php
Mail::mailer('postmark')
    ->to($request->user())
    ->send(new OrderShipped($order));
```

<a id="queueing-mail" name="queueing-mail"></a>
### 队列邮件

<a id="queueing-a-mail-message" name="queueing-a-mail-message"></a>
#### 将邮件加入队列

由于发送电子邮件可能会对应用程序的响应时间产生负面影响，许多开发者会选择将电子邮件放入队列中以在后台发送。Laravel 通过其内置的[统一队列 API](/php/docs/13.x/queues) 让这变得非常简单。要将邮件加入队列，请在指定收件人后使用 `Mail` 门面上的 `queue` 方法：

```php
Mail::to($request->user())
    ->cc($moreUsers)
    ->bcc($evenMoreUsers)
    ->queue(new OrderShipped($order));
```

该方法会自动将任务推送到队列中，以便在后台发送邮件。使用此功能前，你需要先[配置队列](/php/docs/13.x/queues)。

<a id="delayed-message-queueing" name="delayed-message-queueing"></a>
#### 延迟邮件队列

如果你希望延迟发送已加入队列的邮件，可以使用 `later` 方法。`later` 方法的第一个参数接受一个 `DateTime` 实例，用于指定邮件应何时发送：

```php
Mail::to($request->user())
    ->cc($moreUsers)
    ->bcc($evenMoreUsers)
    ->later(now()->plus(minutes: 10), new OrderShipped($order));
```

<a id="pushing-to-specific-queues" name="pushing-to-specific-queues"></a>
#### 推送到指定队列

由于所有使用 `make:mail` 命令生成的 Mailable 类都使用了 `Illuminate\Bus\Queueable` Trait，因此你可以在任何 Mailable 类实例上调用 `onQueue` 和 `onConnection` 方法，从而指定邮件所使用的连接和队列名称：

```php
$message = (new OrderShipped($order))
    ->onConnection('sqs')
    ->onQueue('emails');

Mail::to($request->user())
    ->cc($moreUsers)
    ->bcc($evenMoreUsers)
    ->queue($message);
```

或者，你也可以在 Mailable 类上使用 `Connection` 和 `Queue` 属性（Attribute）来指定连接和队列：

```php
use Illuminate\Queue\Attributes\Connection;
use Illuminate\Queue\Attributes\Queue;

#[Connection('sqs')]
#[Queue('emails')]
class OrderShipped extends Mailable
{
    // ...
}
```

<a id="queueing-by-default" name="queueing-by-default"></a>
#### 默认加入队列

如果你有希望始终通过队列发送的 Mailable 类，可以在该类上实现 `ShouldQueue` 契约。这样一来，即使你在发送邮件时调用 `send` 方法，由于该类实现了该契约，Mailable 仍然会被加入队列：

```php
use Illuminate\Contracts\Queue\ShouldQueue;

class OrderShipped extends Mailable implements ShouldQueue
{
    // ...
}
```

<a id="queued-mailables-and-database-transactions" name="queued-mailables-and-database-transactions"></a>
#### 队列 Mailable 与数据库事务

当在数据库事务中分发队列 Mailable 时，队列可能会在数据库事务提交之前就处理该任务。发生这种情况时，你在数据库事务期间对模型或数据库记录所做的任何更新可能尚未反映到数据库中。此外，事务中创建的任何模型或数据库记录可能还不存在于数据库中。如果你的 Mailable 依赖这些模型，在处理发送队列 Mailable 的任务时就可能会出现意外错误。

如果你的队列连接的 `after_commit` 配置选项设置为 `false`，你仍可以在发送邮件时调用 `afterCommit` 方法，以指明特定的队列 Mailable 应在所有打开的数据库事务提交后再进行分发：

```php
Mail::to($request->user())->send(
    (new OrderShipped($order))->afterCommit()
);
```

或者，你也可以在 Mailable 的构造函数中调用 `afterCommit` 方法：

```php
<?php

namespace App\Mail;

use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Mail\Mailable;
use Illuminate\Queue\SerializesModels;

class OrderShipped extends Mailable implements ShouldQueue
{
    use Queueable, SerializesModels;

    /**
     * Create a new message instance.
     */
    public function __construct()
    {
        $this->afterCommit();
    }
}
```

> [!NOTE]
> 要了解如何应对这些问题的更多信息，请查阅有关[队列任务与数据库事务](/php/docs/13.x/queues#jobs-and-database-transactions)的文档。

<a id="queued-email-failures" name="queued-email-failures"></a>
#### 队列邮件发送失败

当队列邮件发送失败时，如果队列 Mailable 类中定义了 `failed` 方法，该方法将会被调用。导致队列邮件发送失败的 `Throwable` 实例将被传递给 `failed` 方法：

```php
<?php

namespace App\Mail;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Mail\Mailable;
use Illuminate\Queue\SerializesModels;
use Throwable;

class OrderDelayed extends Mailable implements ShouldQueue
{
    use SerializesModels;

    /**
     * Handle a queued email's failure.
     */
    public function failed(Throwable $exception): void
    {
        // ...
    }
}
```

<a id="rendering-mailables" name="rendering-mailables"></a>
## 渲染 Mailable

有时你可能希望捕获 Mailable 的 HTML 内容而不实际发送它。为此，你可以调用 Mailable 的 `render` 方法。该方法将以字符串形式返回计算后的 Mailable HTML 内容：

```php
use App\Mail\InvoicePaid;
use App\Models\Invoice;

$invoice = Invoice::find(1);

return (new InvoicePaid($invoice))->render();
```
<a id="previewing-mailables-in-the-browser" name="previewing-mailables-in-the-browser"></a>
### 在浏览器中预览可邮寄类

在设计可邮寄类的模板时，像常规 Blade 模板一样在浏览器中快速预览渲染后的可邮寄类会非常方便。为此，Laravel 允许你直接从路由闭包或控制器中返回任何可邮寄类。当返回一个可邮寄类时，它会被渲染并直接显示在浏览器中，使你无需发送到真实的电子邮件地址即可快速预览其设计效果：

```php
Route::get('/mailable', function () {
    $invoice = App\Models\Invoice::find(1);

    return new App\Mail\InvoicePaid($invoice);
});
```

<a id="localizing-mailables" name="localizing-mailables"></a>
## 本地化可邮寄类

Laravel 允许你以不同于当前请求语言环境（locale）的语言发送可邮寄类，甚至在邮件加入队列时也会记住该语言环境。

为此，`Mail` 门面提供了一个 `locale` 方法来设置所需的语言。在评估可邮寄类模板时，应用将切换到该语言环境，并在评估完成后恢复为之前的语言环境：

```php
Mail::to($request->user())->locale('es')->send(
    new OrderShipped($order)
);
```

<a id="user-preferred-locales" name="user-preferred-locales"></a>
#### 用户首选语言环境

有时，应用会存储每个用户的首选语言环境。通过在一个或多个模型上实现 `HasLocalePreference` 契约，你可以指示 Laravel 在发送邮件时使用这个存储的语言环境：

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

一旦你实现了该接口，Laravel 在向该模型发送可邮寄类和通知时就会自动使用其首选语言环境。因此，使用该接口时无需再调用 `locale` 方法：

```php
Mail::to($request->user())->send(new OrderShipped($order));
```

<a id="testing-mailables" name="testing-mailables"></a>
## 测试

<a id="testing-mailable-content" name="testing-mailable-content"></a>
### 测试可邮寄类内容

Laravel 提供了多种用于检查可邮寄类结构的方法。此外，Laravel 还提供了几种便捷的方法，用于测试可邮寄类是否包含你期望的内容：

```php tab=Pest
use App\Mail\InvoicePaid;
use App\Models\User;

test('mailable content', function () {
    $user = User::factory()->create();

    $mailable = new InvoicePaid($user);

    $mailable->assertFrom('jeffrey@example.com');
    $mailable->assertTo('taylor@example.com');
    $mailable->assertHasCc('abigail@example.com');
    $mailable->assertHasBcc('victoria@example.com');
    $mailable->assertHasReplyTo('tyler@example.com');
    $mailable->assertHasSubject('Invoice Paid');
    $mailable->assertHasTag('example-tag');
    $mailable->assertHasMetadata('key', 'value');

    $mailable->assertSeeInHtml($user->email);
    $mailable->assertDontSeeInHtml('Invoice Not Paid');
    $mailable->assertSeeInOrderInHtml(['Invoice Paid', 'Thanks']);

    $mailable->assertSeeInText($user->email);
    $mailable->assertDontSeeInText('Invoice Not Paid');
    $mailable->assertSeeInOrderInText(['Invoice Paid', 'Thanks']);

    $mailable->assertHasAttachment('/path/to/file');
    $mailable->assertHasAttachment(Attachment::fromPath('/path/to/file'));
    $mailable->assertHasAttachedData($pdfData, 'name.pdf', ['mime' => 'application/pdf']);
    $mailable->assertHasAttachmentFromStorage('/path/to/file', 'name.pdf', ['mime' => 'application/pdf']);
    $mailable->assertHasAttachmentFromStorageDisk('s3', '/path/to/file', 'name.pdf', ['mime' => 'application/pdf']);
});
```

```php tab=PHPUnit
use App\Mail\InvoicePaid;
use App\Models\User;

public function test_mailable_content(): void
{
    $user = User::factory()->create();

    $mailable = new InvoicePaid($user);

    $mailable->assertFrom('jeffrey@example.com');
    $mailable->assertTo('taylor@example.com');
    $mailable->assertHasCc('abigail@example.com');
    $mailable->assertHasBcc('victoria@example.com');
    $mailable->assertHasReplyTo('tyler@example.com');
    $mailable->assertHasSubject('Invoice Paid');
    $mailable->assertHasTag('example-tag');
    $mailable->assertHasMetadata('key', 'value');

    $mailable->assertSeeInHtml($user->email);
    $mailable->assertDontSeeInHtml('Invoice Not Paid');
    $mailable->assertSeeInOrderInHtml(['Invoice Paid', 'Thanks']);

    $mailable->assertSeeInText($user->email);
    $mailable->assertDontSeeInText('Invoice Not Paid');
    $mailable->assertSeeInOrderInText(['Invoice Paid', 'Thanks']);

    $mailable->assertHasAttachment('/path/to/file');
    $mailable->assertHasAttachment(Attachment::fromPath('/path/to/file'));
    $mailable->assertHasAttachedData($pdfData, 'name.pdf', ['mime' => 'application/pdf']);
    $mailable->assertHasAttachmentFromStorage('/path/to/file', 'name.pdf', ['mime' => 'application/pdf']);
    $mailable->assertHasAttachmentFromStorageDisk('s3', '/path/to/file', 'name.pdf', ['mime' => 'application/pdf']);
}
```

正如你所预期的那样，“HTML”断言用于断言可邮寄类的 HTML 版本包含给定的字符串，而“text”断言则用于断言可邮寄类的纯文本版本包含给定的字符串。

<a id="testing-mailable-sending" name="testing-mailable-sending"></a>
### 测试可邮寄类发送

我们建议将可邮寄类的内容测试与断言特定可邮寄类已“发送”给特定用户的测试分开进行。通常情况下，可邮寄类的内容与你正在测试的代码无关，只需简单断言 Laravel 已被指示发送给定的可邮寄类即可。

你可以使用 `Mail` 门面的 `fake` 方法来阻止实际发送邮件。在调用 `Mail` 门面的 `fake` 方法之后，你就可以断言系统已指示向用户发送了可邮寄类，甚至可以检查可邮寄类接收到的数据：

```php tab=Pest
<?php

use App\Mail\OrderShipped;
use Illuminate\Support\Facades\Mail;

test('orders can be shipped', function () {
    Mail::fake();

    // Perform order shipping...

    // Assert that no mailables were sent...
    Mail::assertNothingSent();

    // Assert that a mailable was sent...
    Mail::assertSent(OrderShipped::class);

    // Assert a mailable was sent twice...
    Mail::assertSent(OrderShipped::class, 2);

    // Assert a mailable was sent to an email address...
    Mail::assertSent(OrderShipped::class, 'example@laravel.com');

    // Assert a mailable was sent to multiple email addresses...
    Mail::assertSent(OrderShipped::class, ['example@laravel.com', '...']);

    // Assert a mailable was not sent...
    Mail::assertNotSent(AnotherMailable::class);

    // Assert a mailable was sent twice...
    Mail::assertSentTimes(OrderShipped::class, 2);

    // Assert that a mailable was sent exactly once...
    Mail::assertSentOnce(OrderShipped::class);

    // Assert 3 total mailables were sent...
    Mail::assertSentCount(3);
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use App\Mail\OrderShipped;
use Illuminate\Support\Facades\Mail;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_orders_can_be_shipped(): void
    {
        Mail::fake();

        // Perform order shipping...

        // Assert that no mailables were sent...
        Mail::assertNothingSent();

        // Assert that a mailable was sent...
        Mail::assertSent(OrderShipped::class);

        // Assert a mailable was sent twice...
        Mail::assertSent(OrderShipped::class, 2);

        // Assert a mailable was sent to an email address...
        Mail::assertSent(OrderShipped::class, 'example@laravel.com');

        // Assert a mailable was sent to multiple email addresses...
        Mail::assertSent(OrderShipped::class, ['example@laravel.com', '...']);

        // Assert a mailable was not sent...
        Mail::assertNotSent(AnotherMailable::class);

        // Assert a mailable was sent twice...
        Mail::assertSentTimes(OrderShipped::class, 2);

        // Assert that a mailable was sent exactly once...
        Mail::assertSentOnce(OrderShipped::class);

        // Assert 3 total mailables were sent...
        Mail::assertSentCount(3);
    }
}
```

如果你将可邮寄类加入队列以在后台投递，则应使用 `assertQueued` 方法，而不是 `assertSent`：

```php
Mail::assertQueued(OrderShipped::class);
Mail::assertQueuedOnce(OrderShipped::class);
Mail::assertNotQueued(OrderShipped::class);
Mail::assertNothingQueued();
Mail::assertQueuedCount(3);
```

你还可以使用 `assertOutgoingCount` 方法来断言已发送或已加入队列的可邮寄类总数：

```php
Mail::assertOutgoingCount(3);
```

你可以向 `assertSent`、`assertNotSent`、`assertQueued` 或 `assertNotQueued` 方法传递一个闭包，以断言发送了通过给定“真值测试”的可邮寄类。如果至少有一封已发送的可邮寄类通过了给定的真值测试，则该断言成功：

```php
Mail::assertSent(function (OrderShipped $mail) use ($order) {
    return $mail->order->id === $order->id;
});
```

在调用 `Mail` 门面的断言方法时，所提供闭包接收的可邮寄类实例公开了一些用于检查该可邮寄类的实用方法：

```php
Mail::assertSent(OrderShipped::class, function (OrderShipped $mail) use ($user) {
    return $mail->hasTo($user->email) &&
           $mail->hasCc('...') &&
           $mail->hasBcc('...') &&
           $mail->hasReplyTo('...') &&
           $mail->hasFrom('...') &&
           $mail->hasSubject('...') &&
           $mail->hasMetadata('order_id', $mail->order->id) &&
           $mail->usesMailer('ses');
});
```

可邮寄类实例还包含几个用于检查可邮寄类附件的实用方法：

```php
use Illuminate\Mail\Mailables\Attachment;

Mail::assertSent(OrderShipped::class, function (OrderShipped $mail) {
    return $mail->hasAttachment(
        Attachment::fromPath('/path/to/file')
            ->as('name.pdf')
            ->withMime('application/pdf')
    );
});

Mail::assertSent(OrderShipped::class, function (OrderShipped $mail) {
    return $mail->hasAttachment(
        Attachment::fromStorageDisk('s3', '/path/to/file')
    );
});

Mail::assertSent(OrderShipped::class, function (OrderShipped $mail) use ($pdfData) {
    return $mail->hasAttachment(
        Attachment::fromData(fn () => $pdfData, 'name.pdf')
    );
});
```

你可能已经注意到，有两个用于断言邮件未发送的方法：`assertNotSent` 和 `assertNotQueued`。有时你可能希望断言既没有发送邮件，**也**没有将邮件加入队列。为此，你可以使用 `assertNothingOutgoing` 和 `assertNotOutgoing` 方法：

```php
Mail::assertNothingOutgoing();

Mail::assertNotOutgoing(function (OrderShipped $mail) use ($order) {
    return $mail->order->id === $order->id;
});
```

<a id="mail-and-local-development" name="mail-and-local-development"></a>
## 邮件与本地开发

在开发发送电子邮件的应用时，你很可能不希望真正将邮件发送到线上的真实邮箱地址。Laravel 提供了多种在本地开发期间“禁用”实际发送邮件的方法。

<a id="log-driver" name="log-driver"></a>
#### Log 驱动

`log` 邮件驱动不会真正发送你的电子邮件，而是将所有邮件消息写入你的日志文件以便检查。通常，该驱动仅在本地开发期间使用。有关按环境配置应用的更多信息，请参阅[配置文档](/php/docs/13.x/configuration#environment-configuration)。

<a id="mailtrap" name="mailtrap"></a>
#### HELO / Mailtrap Email Sandbox / Mailpit

或者，你也可以使用 [HELO](https://usehelo.com) 或 [Mailtrap Email Sandbox](https://mailtrap.io/email-sandbox/) 等服务并配合 `smtp` 驱动，将电子邮件发送到“虚拟”邮箱，从而在真正的邮件客户端中查看它们。这种方式的好处是，你可以直接在 Mailtrap Email Sandbox 的消息查看器中实际检查最终生成的邮件。

如果你正在使用 [Laravel Sail](/php/docs/13.x/sail)，则可以使用 [Mailpit](https://github.com/axllent/mailpit) 预览邮件消息。当 Sail 运行时，你可以通过 `http://localhost:8025` 访问 Mailpit 界面。

<a id="using-a-global-to-address" name="using-a-global-to-address"></a>
#### 使用全局 `to` 地址

最后，你还可以通过调用 `Mail` 门面提供的 `alwaysTo` 方法来指定全局“收件人（to）”地址。通常，该方法应在你应用的某个服务提供者的 `boot` 方法中调用：

```php
use Illuminate\Support\Facades\Mail;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    if ($this->app->environment('local')) {
        Mail::alwaysTo('taylor@example.com');
    }
}
```

使用 `alwaysTo` 方法时，邮件消息上任何额外的“抄送（cc）”或“密送（bcc）”地址都会被移除。

<a id="events" name="events"></a>
## 事件

Laravel 在发送邮件消息时会分发两个事件。`MessageSending` 事件会在消息发送之前分发，而 `MessageSent` 事件会在消息发送之后分发。请记住，这些事件是在邮件实际*发送*时分发的，而不是在将其加入队列时分发的。你可以在应用中为这些事件创建[事件监听器](/php/docs/13.x/events)：

```php
use Illuminate\Mail\Events\MessageSending;
// use Illuminate\Mail\Events\MessageSent;

class LogMessage
{
    /**
     * Handle the event.
     */
    public function handle(MessageSending $event): void
    {
        // ...
    }
}
```

<a id="custom-transports" name="custom-transports"></a>
## 自定义传输器

Laravel 内置了多种邮件传输器；不过，你可能希望编写自己的传输器，以便通过 Laravel 尚未开箱即用支持的其他服务来投递邮件。要开始编写，请定义一个继承自 `Symfony\Component\Mailer\Transport\AbstractTransport` 类的子类，然后在该传输器上实现 `doSend` 和 `__toString` 方法：

```php
<?php

namespace App\Mail;

use MailchimpTransactional\ApiClient;
use Symfony\Component\Mailer\SentMessage;
use Symfony\Component\Mailer\Transport\AbstractTransport;
use Symfony\Component\Mime\Address;
use Symfony\Component\Mime\MessageConverter;

class MailchimpTransport extends AbstractTransport
{
    /**
     * Create a new Mailchimp transport instance.
     */
    public function __construct(
        protected ApiClient $client,
    ) {
        parent::__construct();
    }

    /**
     * {@inheritDoc}
     */
    protected function doSend(SentMessage $message): void
    {
        $email = MessageConverter::toEmail($message->getOriginalMessage());

        $this->client->messages->send(['message' => [
            'from_email' => $email->getFrom(),
            'to' => collect($email->getTo())->map(function (Address $email) {
                return ['email' => $email->getAddress(), 'type' => 'to'];
            })->all(),
            'subject' => $email->getSubject(),
            'text' => $email->getTextBody(),
        ]]);
    }

    /**
     * Get the string representation of the transport.
     */
    public function __toString(): string
    {
        return 'mailchimp';
    }
}
```

定义好自定义传输器后，你可以通过 `Mail` 门面提供的 `extend` 方法来注册它。通常，这应当在应用的 `AppServiceProvider` 的 `boot` 方法中完成。传递给 `extend` 方法的闭包将会接收到一个 `$config` 参数，该参数包含在应用 `config/mail.php` 配置文件中为该邮件发送器（mailer）定义的配置数组：

```php
use App\Mail\MailchimpTransport;
use Illuminate\Support\Facades\Mail;
use MailchimpTransactional\ApiClient;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Mail::extend('mailchimp', function (array $config = []) {
        $client = new ApiClient;

        $client->setApiKey($config['key']);

        return new MailchimpTransport($client);
    });
}
```

自定义传输器定义并注册完成后，你就可以在应用的 `config/mail.php` 配置文件中创建一个使用该新传输器的邮件发送器定义：

```php
'mailchimp' => [
    'transport' => 'mailchimp',
    'key' => env('MAILCHIMP_API_KEY'),
    // ...
],
```

<a id="additional-symfony-transports" name="additional-symfony-transports"></a>
### 更多 Symfony 传输器

Laravel 已内置支持部分由 Symfony 维护的邮件传输器，例如 Mailgun 和 Postmark。不过，你可能希望扩展 Laravel 以支持更多由 Symfony 维护的传输器。你可以通过 Composer 引入所需的 Symfony mailer 包并将其传输器注册到 Laravel 来实现。例如，你可以安装并注册“Brevo”（原名“Sendinblue”）Symfony mailer：

```shell
composer require symfony/brevo-mailer symfony/http-client
```

安装好 Brevo mailer 包后，你可以在应用的 `services` 配置文件中为你的 Brevo API 凭据添加一条配置项：

```php
'brevo' => [
    'key' => env('BREVO_API_KEY'),
],
```

接下来，你可以使用 `Mail` 门面的 `extend` 方法向 Laravel 注册该传输器。通常，这应当在某个服务提供者的 `boot` 方法中完成：

```php
use Illuminate\Support\Facades\Mail;
use Symfony\Component\Mailer\Bridge\Brevo\Transport\BrevoTransportFactory;
use Symfony\Component\Mailer\Transport\Dsn;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Mail::extend('brevo', function () {
        return (new BrevoTransportFactory)->create(
            new Dsn(
                'brevo+api',
                'default',
                config('services.brevo.key')
            )
        );
    });
}
```

注册好传输器后，你就可以在应用的 `config/mail.php` 配置文件中创建一个使用该新传输器的邮件发送器定义：

```php
'brevo' => [
    'transport' => 'brevo',
    // ...
],
```
