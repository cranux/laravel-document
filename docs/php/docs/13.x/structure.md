# 目录结构

- [简介](#introduction)
- [根目录](#the-root-directory)
    - [`app` 目录](#the-root-app-directory)
    - [`bootstrap` 目录](#the-bootstrap-directory)
    - [`config` 目录](#the-config-directory)
    - [`database` 目录](#the-database-directory)
    - [`public` 目录](#the-public-directory)
    - [`resources` 目录](#the-resources-directory)
    - [`routes` 目录](#the-routes-directory)
    - [`storage` 目录](#the-storage-directory)
    - [`tests` 目录](#the-tests-directory)
    - [`vendor` 目录](#the-vendor-directory)
- [App 目录](#the-app-directory)
    - [`Broadcasting` 目录](#the-broadcasting-directory)
    - [`Console` 目录](#the-console-directory)
    - [`Events` 目录](#the-events-directory)
    - [`Exceptions` 目录](#the-exceptions-directory)
    - [`Http` 目录](#the-http-directory)
    - [`Jobs` 目录](#the-jobs-directory)
    - [`Listeners` 目录](#the-listeners-directory)
    - [`Mail` 目录](#the-mail-directory)
    - [`Models` 目录](#the-models-directory)
    - [`Notifications` 目录](#the-notifications-directory)
    - [`Policies` 目录](#the-policies-directory)
    - [`Providers` 目录](#the-providers-directory)
    - [`Rules` 目录](#the-rules-directory)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 默认的应用目录结构旨在为大型和小型应用都提供一个良好的起点。不过，你可以按照自己喜欢的任何方式组织应用。只要 Composer 能够自动加载类，Laravel 几乎不会对任意类的存放位置做任何限制。

<a id="the-root-directory" name="the-root-directory"></a>
## 根目录

<a id="the-root-app-directory" name="the-root-app-directory"></a>
### App 目录

`app` 目录包含应用的核心代码。我们很快会更详细地探讨这个目录；不过，你应用中的几乎所有类都会放在这个目录中。

<a id="the-bootstrap-directory" name="the-bootstrap-directory"></a>
### Bootstrap 目录

`bootstrap` 目录包含用于引导启动框架的 `app.php` 文件。该目录还包含一个 `cache` 目录，用于存放框架为优化性能而生成的文件，例如路由和服务缓存文件。

<a id="the-config-directory" name="the-config-directory"></a>
### Config 目录

顾名思义，`config` 目录包含应用的所有配置文件。通读这些文件并熟悉所有可用的配置选项是一个非常好的习惯。

<a id="the-database-directory" name="the-database-directory"></a>
### Database 目录

`database` 目录包含你的数据库迁移、模型工厂和数据填充文件。如果你愿意，也可以使用该目录来存放 SQLite 数据库。

<a id="the-public-directory" name="the-public-directory"></a>
### Public 目录

`public` 目录包含 `index.php` 文件，它是所有进入应用请求的入口点，并负责配置自动加载。该目录还存放你的资源文件，例如图片、JavaScript 和 CSS。

<a id="the-resources-directory" name="the-resources-directory"></a>
### Resources 目录

`resources` 目录包含你的[视图](/php/docs/13.x/views)以及原始、未编译的资源文件，例如 CSS 或 JavaScript。

<a id="the-routes-directory" name="the-routes-directory"></a>
### Routes 目录

`routes` 目录包含应用的所有路由定义。默认情况下，Laravel 包含两个路由文件：`web.php` 和 `console.php`。

`web.php` 文件包含 Laravel 放入 `web` 中间件组中的路由，该中间件组提供会话状态、CSRF 保护和 Cookie 加密。如果你的应用不提供无状态的 RESTful API，那么你所有的路由大概率都会定义在 `web.php` 文件中。

`console.php` 文件用于定义所有基于闭包的控制台命令。每个闭包都绑定到一个命令实例，从而提供一种简单的方式与每个命令的 IO 方法进行交互。尽管该文件不定义 HTTP 路由，但它定义了进入应用的基于控制台的入口点（路由）。你也可以在 `console.php` 文件中[调度](/php/docs/13.x/scheduling)任务。

你也可以选择通过 `install:api` 和 `install:broadcasting` Artisan 命令，为 API 路由（`api.php`）和事件广播频道（`channels.php`）安装额外的路由文件。

`api.php` 文件包含旨在无状态的路由，因此通过这些路由进入应用的请求旨在[通过令牌](/php/docs/13.x/sanctum)进行认证，并且无法访问会话状态。

`channels.php` 文件用于注册应用所支持的所有[事件广播](/php/docs/13.x/broadcasting)频道。

<a id="the-storage-directory" name="the-storage-directory"></a>
### Storage 目录

`storage` 目录包含日志、编译后的 Blade 模板、基于文件的会话、文件缓存以及框架生成的其他文件。该目录分为 `app`、`framework` 和 `logs` 目录。`app` 目录可用于存储应用生成的任何文件。`framework` 目录用于存储框架生成的文件和缓存。最后，`logs` 目录包含应用的日志文件。

`storage/app/public` 目录可用于存储应当公开访问的用户生成文件，例如个人头像。你应该在 `public/storage` 创建一个指向该目录的符号链接。你可以使用 `php artisan storage:link` Artisan 命令创建该链接。

<a id="the-tests-directory" name="the-tests-directory"></a>
### Tests 目录

`tests` 目录包含你的自动化测试。框架开箱即用地提供了示例性的 [Pest](https://pestphp.com) 或 [PHPUnit](https://phpunit.de/) 单元测试和功能测试。每个测试类都应以 `Test` 作为后缀。你可以使用 `/vendor/bin/pest` 或 `/vendor/bin/phpunit` 命令运行测试。或者，如果你希望获得更详细、美观的测试结果展示，也可以使用 `php artisan test` Artisan 命令运行测试。

<a id="the-vendor-directory" name="the-vendor-directory"></a>
### Vendor 目录

`vendor` 目录包含你的 [Composer](https://getcomposer.org) 依赖项。

<a id="the-app-directory" name="the-app-directory"></a>
## App 目录

应用的大部分代码都存放在 `app` 目录中。默认情况下，该目录的命名空间为 `App`，并由 Composer 使用 [PSR-4 自动加载标准](https://www.php-fig.org/psr/psr-4/) 进行自动加载。

默认情况下，`app` 目录包含 `Http`、`Models` 和 `Providers` 目录。不过，随着你使用各种 make Artisan 命令生成类，随着时间的推移，`app` 目录内还会生成许多其他目录。例如，在你执行 `make:command` Artisan 命令生成命令类之前，`app/Console` 目录是不会存在的。

下面的各自章节会进一步介绍 `Console` 和 `Http` 目录，但你可以把 `Console` 和 `Http` 目录看作是通往应用核心的 API。HTTP 协议和 CLI 都是与你的应用交互的机制，但实际上并不包含应用逻辑。换句话说，它们是向你的应用发出命令的两种方式。`Console` 目录包含你所有的 Artisan 命令，而 `Http` 目录则包含你的控制器、中间件和请求。

> [!NOTE]
> `app` 目录中的许多类都可以通过 Artisan 命令生成。要查看可用的命令，请在终端中运行 `php artisan list make` 命令。

<a id="the-broadcasting-directory" name="the-broadcasting-directory"></a>
### Broadcasting 目录

`Broadcasting` 目录包含应用的所有事件广播频道类。这些类使用 `make:channel` 命令生成。该目录默认不存在，但在你创建第一个频道时会自动为你创建。要了解更多关于频道的信息，请查阅[事件广播](/php/docs/13.x/broadcasting)文档。

<a id="the-console-directory" name="the-console-directory"></a>
### Console 目录

`Console` 目录包含应用的所有自定义 Artisan 命令。这些命令可以使用 `make:command` 命令生成。

<a id="the-events-directory" name="the-events-directory"></a>
### Events 目录

该目录默认不存在，但会在你运行 `event:generate` 和 `make:event` Artisan 命令时自动创建。`Events` 目录存放[事件类](/php/docs/13.x/events)。事件可用于通知应用的其他部分某个给定操作已经发生，从而提供极大的灵活性和解耦能力。

<a id="the-exceptions-directory" name="the-exceptions-directory"></a>
### Exceptions 目录

`Exceptions` 目录包含应用的所有自定义异常类。这些异常类可以使用 `make:exception` 命令生成。

<a id="the-http-directory" name="the-http-directory"></a>
### Http 目录

`Http` 目录包含你的控制器、中间件和表单请求。几乎所有用于处理进入应用请求的逻辑都会放在这个目录中。

<a id="the-jobs-directory" name="the-jobs-directory"></a>
### Jobs 目录

该目录默认不存在，但如果你执行 `make:job` Artisan 命令，系统会为你创建它。`Jobs` 目录存放应用的[可队列化任务](/php/docs/13.x/queues)。任务可以由应用推入队列，也可以在当前请求生命周期内同步运行。在当前请求期间同步运行的任务有时也被称为“命令”，因为它们是[命令模式](https://en.wikipedia.org/wiki/Command_pattern)的一种实现。

<a id="the-listeners-directory" name="the-listeners-directory"></a>
### Listeners 目录

该目录默认不存在，但如果你执行 `event:generate` 或 `make:listener` Artisan 命令，系统会为你创建它。`Listeners` 目录包含处理[事件](/php/docs/13.x/events)的类。事件监听器接收一个事件实例，并响应触发的事件执行相应逻辑。例如，`UserRegistered` 事件可能会由 `SendWelcomeEmail` 监听器进行处理。

<a id="the-mail-directory" name="the-mail-directory"></a>
### Mail 目录

该目录默认不存在，但如果你执行 `make:mail` Artisan 命令，系统会为你创建它。`Mail` 目录包含所有[表示应用所发送电子邮件的类](/php/docs/13.x/mail)。Mail 对象允许你将构建电子邮件的所有逻辑封装在一个简单且独立的类中，并可使用 `Mail::send` 方法进行发送。
<a id="the-models-directory" name="the-models-directory"></a>
### Models 目录

`Models` 目录包含所有的 [Eloquent 模型类](/php/docs/13.x/eloquent)。Laravel 内置的 Eloquent ORM 为数据库操作提供了优雅、简洁的 ActiveRecord 实现。每张数据库表都有一个对应的「模型（Model）」，用于与该表进行交互。模型使你可以查询表中的数据，以及向表中插入新记录。

<a id="the-notifications-directory" name="the-notifications-directory"></a>
### Notifications 目录

此目录默认不存在，但如果你执行 `make:notification` Artisan 命令，系统会自动为你创建该目录。`Notifications` 目录包含你的应用程序发送的所有「事务性」[通知](/php/docs/13.x/notifications)，例如关于应用内部发生事件的简单通知。Laravel 的通知功能对通过多种驱动（如邮件、Slack、短信或存储在数据库中）发送通知进行了抽象。

<a id="the-policies-directory" name="the-policies-directory"></a>
### Policies 目录

此目录默认不存在，但如果你执行 `make:policy` Artisan 命令，系统会自动为你创建该目录。`Policies` 目录包含应用程序的[授权策略类](/php/docs/13.x/authorization)。策略（Policy）用于判断用户是否可以对某个资源执行指定的操作。

<a id="the-providers-directory" name="the-providers-directory"></a>
### Providers 目录

`Providers` 目录包含应用程序的所有[服务提供者](/php/docs/13.x/providers)。服务提供者通过在服务容器中绑定服务、注册事件或执行任何其他任务来引导你的应用程序，从而为接收传入请求做好准备。

在全新安装的 Laravel 应用程序中，该目录已经包含 `AppServiceProvider`。你可以根据需要随时将自己的服务提供者添加到此目录中。

<a id="the-rules-directory" name="the-rules-directory"></a>
### Rules 目录

此目录默认不存在，但如果你执行 `make:rule` Artisan 命令，系统会自动为你创建该目录。`Rules` 目录包含应用程序的自定义验证规则对象。规则（Rule）用于将复杂的验证逻辑封装在一个简单的对象中。欲了解更多信息，请参阅[表单验证文档](/php/docs/13.x/validation)。
