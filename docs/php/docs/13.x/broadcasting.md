# 事件广播

- [简介](#introduction)
- [快速开始](#quickstart)
- [服务端安装](#server-side-installation)
    - [Reverb](#reverb)
    - [Pusher Channels](#pusher-channels)
    - [Ably](#ably)
    - [Mercure](#mercure)
- [客户端安装](#client-side-installation)
    - [Reverb](#client-reverb)
    - [Pusher Channels](#client-pusher-channels)
    - [Ably](#client-ably)
    - [Mercure](#client-mercure)
- [概念概述](#concept-overview)
    - [使用示例应用](#using-example-application)
- [定义广播事件](#defining-broadcast-events)
    - [广播名称](#broadcast-name)
    - [广播数据](#broadcast-data)
    - [广播队列](#broadcast-queue)
    - [广播条件](#broadcast-conditions)
    - [事件广播与数据库事务](#broadcasting-and-database-transactions)
- [频道授权](#authorizing-channels)
    - [定义授权回调](#defining-authorization-callbacks)
    - [定义频道类](#defining-channel-classes)
- [广播事件](#broadcasting-events)
    - [仅广播给他人](#only-to-others)
    - [自定义连接](#customizing-the-connection)
    - [匿名事件](#anonymous-events)
    - [广播异常恢复](#rescuing-broadcasts)
- [接收广播](#receiving-broadcasts)
    - [监听事件](#listening-for-events)
    - [离开频道](#leaving-a-channel)
    - [命名空间](#namespaces)
    - [使用 React、Vue 或 Svelte](#using-react-or-vue)
- [Presence 频道](#presence-channels)
    - [授权 Presence 频道](#authorizing-presence-channels)
    - [加入 Presence 频道](#joining-presence-channels)
    - [向 Presence 频道广播](#broadcasting-to-presence-channels)
- [加密私有频道](#encrypted-private-channels)
- [模型广播](#model-broadcasting)
    - [模型广播约定](#model-broadcasting-conventions)
    - [监听模型广播](#listening-for-model-broadcasts)
- [客户端事件](#client-events)
- [通知](#notifications)

<a id="introduction" name="introduction"></a>
## 简介

在许多现代 Web 应用中，WebSocket 被用于实现实时、动态更新的用户界面。当服务端上的某些数据发生更新时，通常会通过 WebSocket 连接发送一条消息，由客户端进行处理。对于需要在用户界面中反映的数据变更，WebSocket 提供了一种比持续轮询应用服务器更高效的替代方案。

例如，假设你的应用支持将用户数据导出为 CSV 文件并通过电子邮件发送给用户。然而，生成这个 CSV 文件需要几分钟时间，因此你选择在[队列任务](/php/docs/13.x/queues)中创建并发送该 CSV 文件。当 CSV 文件创建并发送给用户后，我们可以使用事件广播来分发一个 `App\Events\UserDataExported` 事件，并由应用中的 JavaScript 接收该事件。一旦收到该事件，我们就可以向用户显示一条消息，告知他们 CSV 文件已通过邮件发送，而用户无需刷新页面。

为了帮助你构建此类功能，Laravel 让你可以轻松地通过 WebSocket 连接“广播”服务端的 Laravel [事件](/php/docs/13.x/events)。广播你的 Laravel 事件允许你在服务端 Laravel 应用和客户端 JavaScript 应用之间共享相同的事件名称和数据。

事件广播背后的核心概念非常简单：客户端在前端连接到命名频道，而你的 Laravel 应用在后端向这些频道广播事件。这些事件可以包含你希望提供给前端的任何附加数据。

<a id="supported-drivers" name="supported-drivers"></a>
#### 支持的驱动

默认情况下，Laravel 内置了四种服务端广播驱动供你选择：[Laravel Reverb](https://reverb.laravel.com)、[Pusher Channels](https://pusher.com/channels)、[Ably](https://ably.com) 和 [Mercure](https://mercure.rocks)。

> [!NOTE]
> 在深入了解事件广播之前，请确保你已经阅读过 Laravel 关于[事件与监听器](/php/docs/13.x/events)的文档。

<a id="quickstart" name="quickstart"></a>
## 快速开始

默认情况下，新建的 Laravel 应用并未启用事件广播。你可以使用 `install:broadcasting` Artisan 命令来启用事件广播：

```shell
php artisan install:broadcasting
```

`install:broadcasting` 命令会询问你想使用哪种事件广播服务。此外，它还会创建 `config/broadcasting.php` 配置文件以及 `routes/channels.php` 文件，你可以在该文件中注册应用的广播授权路由和回调。

Laravel 开箱即用支持多种广播驱动：[Laravel Reverb](/php/docs/13.x/reverb)、[Pusher Channels](https://pusher.com/channels)、[Ably](https://ably.com)、[Mercure](https://mercure.rocks)，以及用于本地开发和调试的 `log` 驱动。此外，还包含一个 `null` 驱动，允许你在测试期间禁用事件广播。`config/broadcasting.php` 配置文件中为这些驱动中的每一种都提供了配置示例。

你应用中的所有事件广播配置都存储在 `config/broadcasting.php` 配置文件中。如果该文件在你的应用中尚不存在，不必担心；它会在你运行 `install:broadcasting` Artisan 命令时自动创建。

<a id="quickstart-next-steps" name="quickstart-next-steps"></a>
#### 后续步骤

启用事件广播后，你就可以进一步学习如何[定义广播事件](#defining-broadcast-events)和[监听事件](#listening-for-events)了。如果你使用的是 Laravel 的 React、Vue 或 Svelte [入门套件](/php/docs/13.x/starter-kits)，可以使用 Echo 的 [useEcho hook](#using-react-or-vue) 来监听事件。

> [!NOTE]
> 在广播任何事件之前，你应该先配置并运行一个[队列工作进程](/php/docs/13.x/queues)。所有事件广播都是通过队列任务完成的，从而避免因广播事件而严重影响应用的响应时间。Mercure 驱动是一个例外，因为它在默认情况下会[同步广播事件](#mercure-synchronous-broadcasting)。

<a id="server-side-installation" name="server-side-installation"></a>
## 服务端安装

要开始使用 Laravel 的事件广播功能，我们需要在 Laravel 应用中进行一些配置，并安装几个软件包。

事件广播通过服务端广播驱动实现，它会广播你的 Laravel 事件，以便 Laravel Echo（一个 JavaScript 库）能够在浏览器客户端中接收它们。别担心，我们将一步步带你完成安装过程的各个部分。

<a id="reverb" name="reverb"></a>
### Reverb

要在使用 Reverb 作为事件广播器的同时快速启用对 Laravel 事件广播功能的支持，请带 `--reverb` 选项调用 `install:broadcasting` Artisan 命令。该 Artisan 命令会安装 Reverb 所需的 Composer 和 NPM 包，并使用相应的环境变量更新应用的 `.env` 文件：

```shell
php artisan install:broadcasting --reverb
```

<a id="reverb-manual-installation" name="reverb-manual-installation"></a>
#### 手动安装

运行 `install:broadcasting` 命令时，系统会提示你安装 [Laravel Reverb](/php/docs/13.x/reverb)。当然，你也可以使用 Composer 包管理器手动安装 Reverb：

```shell
composer require laravel/reverb
```

安装该软件包后，你可以运行 Reverb 的安装命令来发布配置文件、添加 Reverb 所需的环境变量，并在你的应用中启用事件广播：

```shell
php artisan reverb:install
```

你可以在 [Reverb 文档](/php/docs/13.x/reverb) 中找到详细的 Reverb 安装与使用说明。

<a id="pusher-channels" name="pusher-channels"></a>
### Pusher Channels

要在使用 Pusher 作为事件广播器的同时快速启用对 Laravel 事件广播功能的支持，请带 `--pusher` 选项调用 `install:broadcasting` Artisan 命令。该 Artisan 命令会提示你输入 Pusher 凭据，安装 Pusher PHP 和 JavaScript SDK，并使用相应的环境变量更新应用的 `.env` 文件：

```shell
php artisan install:broadcasting --pusher
```

<a id="pusher-manual-installation" name="pusher-manual-installation"></a>
#### 手动安装

要手动安装 Pusher 支持，你应该使用 Composer 包管理器安装 Pusher Channels PHP SDK：

```shell
composer require pusher/pusher-php-server
```

接下来，你应该在 `config/broadcasting.php` 配置文件中配置你的 Pusher Channels 凭据。该文件中已经包含了一个 Pusher Channels 配置示例，使你可以快速指定你的密钥、密钥对和应用 ID。通常情况下，你应该在应用的 `.env` 文件中配置 Pusher Channels 凭据：

```ini
PUSHER_APP_ID="your-pusher-app-id"
PUSHER_APP_KEY="your-pusher-key"
PUSHER_APP_SECRET="your-pusher-secret"
PUSHER_HOST=
PUSHER_PORT=443
PUSHER_SCHEME="https"
PUSHER_APP_CLUSTER="mt1"
```

`config/broadcasting.php` 文件中的 `pusher` 配置还允许你指定 Channels 支持的其他 `options`，例如集群。

然后，在应用的 `.env` 文件中将 `BROADCAST_CONNECTION` 环境变量设置为 `pusher`：

```ini
BROADCAST_CONNECTION=pusher
```

最后，你就可以准备安装和配置 [Laravel Echo](#client-side-installation) 了，它将在客户端接收广播事件。

<a id="pusher-manual-installation-encrypted-private-channels" name="pusher-manual-installation-encrypted-private-channels"></a>
#### 加密私有频道

如果你计划使用[端到端加密私有频道](#encrypted-private-channels)，则应在 `pusher` 连接的 `options` 数组中添加一个 `encryption_master_key_base64` 选项，其中包含经过 base64 编码的 32 字节密钥：

```php
'options' => [
    // ...
    'encryption_master_key_base64' => env('PUSHER_ENCRYPTION_MASTER_KEY'),
],
```

你可以使用 `openssl` 命令生成合适的密钥：

```shell
openssl rand -base64 32
```

<a id="ably" name="ably"></a>
### Ably

> [!NOTE]
> 以下文档介绍如何在“Pusher 兼容”模式下使用 Ably。不过，Ably 团队推荐并维护了一个能够充分利用 Ably 独特功能的广播器和 Echo 客户端。有关使用 Ably 维护的驱动的更多信息，请[查阅 Ably 的 Laravel 广播器文档](https://github.com/ably/laravel-broadcaster)。

要在使用 [Ably](https://ably.com) 作为事件广播器的同时快速启用对 Laravel 事件广播功能的支持，请带 `--ably` 选项调用 `install:broadcasting` Artisan 命令。该 Artisan 命令会提示你输入 Ably 凭据，安装 Ably PHP 和 JavaScript SDK，并使用相应的环境变量更新应用的 `.env` 文件：

```shell
php artisan install:broadcasting --ably
```

**在继续之前，你应该在 Ably 应用设置中启用 Pusher 协议支持。你可以在 Ably 应用设置面板的“Protocol Adapter Settings”部分中启用此功能。**
<a id="ably-manual-installation" name="ably-manual-installation"></a>
#### 手动安装

要手动安装 Ably 支持，你应当使用 Composer 包管理器安装 Ably PHP SDK：

```shell
composer require ably/pubsub-server
```

> [!NOTE]
> `ably/pubsub-server` 包已取代 `ably/ably-php` 包。如果你的应用当前正在使用 `ably/ably-php`，应当将其替换为 `ably/pubsub-server`。如果你的 Ably 配置中包含 `environment` 或 `restHost` 选项，应当将它们替换为 `endpoint` 选项，因为 `ably/pubsub-server` 会忽略这些选项。更多信息，请参阅 Ably 的[升级指南](https://github.com/ably/ably-pubsub-php/blob/main/UPDATING.md)。

接下来，你应当在 `config/broadcasting.php` 配置文件中配置你的 Ably 凭据。该文件中已经包含了一个 Ably 示例配置，方便你快速指定密钥。通常，该值应通过 `ABLY_KEY` [环境变量](/php/docs/13.x/configuration#environment-configuration)进行设置：

```ini
ABLY_KEY=your-ably-key
```

然后，在应用的 `.env` 文件中将 `BROADCAST_CONNECTION` 环境变量设置为 `ably`：

```ini
BROADCAST_CONNECTION=ably
```

最后，你就可以安装并配置 [Laravel Echo](#client-side-installation)，它将在客户端接收广播事件。

<a id="mercure" name="mercure"></a>
### Mercure

要在使用 Mercure 作为事件广播器时快速启用 Laravel 的事件广播功能支持，请使用 `--mercure` 选项调用 `install:broadcasting` Artisan 命令。该 Artisan 命令会提示你输入 Mercure 凭据、安装 Mercure PHP 和 JavaScript SDK，并使用相应的变量更新应用的 `.env` 文件：

```shell
php artisan install:broadcasting --mercure
```

<a id="mercure-manual-installation" name="mercure-manual-installation"></a>
#### 手动安装

要手动安装 Mercure 支持，你应当安装 Symfony Mercure 组件和 JWT 库：

```shell
composer require symfony/mercure:^0.8 web-token/jwt-library:^4.1
```

接下来，你应当在应用的 `.env` 文件中配置 Mercure 连接：

```ini
BROADCAST_CONNECTION=mercure

MERCURE_URL=https://mercure.example.com/.well-known/mercure
MERCURE_PUBLIC_URL=https://mercure.example.com/.well-known/mercure
MERCURE_JWT_SECRET=<your-mercure-jwt-secret>
```

`MERCURE_URL` 的值是 Laravel 用于发布更新的 URL，而 `MERCURE_PUBLIC_URL` 是浏览器客户端用于订阅的 URL。你的 Mercure Hub 必须配置相同的 JWT 密钥。

要使用[端到端加密私有频道](#encrypted-private-channels)，请配置一个 32 字节的 `MERCURE_ENCRYPTION_KEY` 环境变量：

```ini
MERCURE_ENCRYPTION_KEY=<your-32-byte-encryption-key>
```

最后，你就可以安装并配置 [Laravel Echo](#client-side-installation)，它将在客户端接收广播事件。

<a id="mercure-frankenphp" name="mercure-frankenphp"></a>
#### FrankenPHP 内置 Hub

[FrankenPHP](https://frankenphp.dev) 包含一个内置的 Mercure Hub。当你的应用由 FrankenPHP 提供服务时，可以将 `MERCURE_URL` 和 `MERCURE_PUBLIC_URL` 环境变量留空。这样 Laravel 会直接向该 Hub 发布更新，无需任何 HTTP 请求，而浏览器则会订阅你应用域名上的 `/.well-known/mercure`。使用 [Laravel Octane](/php/docs/13.x/octane) 时，系统会自动配置内置 Hub。

只有由 FrankenPHP 处理的请求才能直接向内置 Hub 发布更新。要从其他进程（例如 Artisan 命令或队列工作进程）广播事件，请配置 Hub 的 URL：

```ini
MERCURE_URL="${APP_URL}/.well-known/mercure"
```

<a id="mercure-synchronous-broadcasting" name="mercure-synchronous-broadcasting"></a>
#### 同步广播

与其他驱动不同，Mercure 驱动会立即广播事件而不是将其放入队列，因此不需要队列工作进程。由于 Hub 会异步将更新分发给订阅者，发布更新的速度非常快。如果你想改为使用[队列](#broadcast-queue)来广播事件，请将 `MERCURE_ASYNC` 环境变量设置为 `true`：

```ini
MERCURE_ASYNC=true
```

由于队列工作进程通过 HTTP 发布更新，因此 `MERCURE_ASYNC` 需要设置 `MERCURE_URL` 环境变量。当使用 FrankenPHP 的内置 Hub 时，请[如上所述](#mercure-frankenphp)将其设置为 Hub 的 URL。

<a id="client-side-installation" name="client-side-installation"></a>
## 客户端安装

<a id="client-reverb" name="client-reverb"></a>
### Reverb

[Laravel Echo](https://github.com/laravel/echo) 是一个 JavaScript 库，可以让你轻松订阅频道并监听由服务端广播驱动广播的事件。

通过 `install:broadcasting` Artisan 命令安装 Laravel Reverb 时，Reverb 和 Echo 的脚手架代码与配置会自动注入到你的应用中。不过，如果你想手动配置 Laravel Echo，可以按照以下说明进行操作。

<a id="reverb-client-manual-installation" name="reverb-client-manual-installation"></a>
#### 手动安装

要为你的应用前端手动配置 Laravel Echo，请先安装 `pusher-js` 包，因为 Reverb 使用 Pusher 协议处理 WebSocket 订阅、频道和消息：

```shell
npm install --save-dev laravel-echo pusher-js
```

安装 Echo 后，你就可以在应用的 JavaScript 中创建一个新的 Echo 实例了。推荐在 Laravel 框架自带的 `resources/js/app.js` 文件末尾执行此操作：

```js tab=JavaScript
import Echo from 'laravel-echo';

import Pusher from 'pusher-js';
window.Pusher = Pusher;

window.Echo = new Echo({
    broadcaster: 'reverb',
    key: import.meta.env.VITE_REVERB_APP_KEY,
    wsHost: import.meta.env.VITE_REVERB_HOST,
    wsPort: import.meta.env.VITE_REVERB_PORT ?? 80,
    wssPort: import.meta.env.VITE_REVERB_PORT ?? 443,
    forceTLS: (import.meta.env.VITE_REVERB_SCHEME ?? 'https') === 'https',
    enabledTransports: ['ws', 'wss'],
});
```

```js tab=React
import { configureEcho } from "@laravel/echo-react";

configureEcho({
    broadcaster: "reverb",
    // key: import.meta.env.VITE_REVERB_APP_KEY,
    // wsHost: import.meta.env.VITE_REVERB_HOST,
    // wsPort: import.meta.env.VITE_REVERB_PORT,
    // wssPort: import.meta.env.VITE_REVERB_PORT,
    // forceTLS: (import.meta.env.VITE_REVERB_SCHEME ?? 'https') === 'https',
    // enabledTransports: ['ws', 'wss'],
});
```

```js tab=Vue
import { configureEcho } from "@laravel/echo-vue";

configureEcho({
    broadcaster: "reverb",
    // key: import.meta.env.VITE_REVERB_APP_KEY,
    // wsHost: import.meta.env.VITE_REVERB_HOST,
    // wsPort: import.meta.env.VITE_REVERB_PORT,
    // wssPort: import.meta.env.VITE_REVERB_PORT,
    // forceTLS: (import.meta.env.VITE_REVERB_SCHEME ?? 'https') === 'https',
    // enabledTransports: ['ws', 'wss'],
});
```

```js tab=Svelte
import { configureEcho } from "@laravel/echo-svelte";

configureEcho({
    broadcaster: "reverb",
    // key: import.meta.env.VITE_REVERB_APP_KEY,
    // wsHost: import.meta.env.VITE_REVERB_HOST,
    // wsPort: import.meta.env.VITE_REVERB_PORT,
    // wssPort: import.meta.env.VITE_REVERB_PORT,
    // forceTLS: (import.meta.env.VITE_REVERB_SCHEME ?? 'https') === 'https',
    // enabledTransports: ['ws', 'wss'],
});
```

接下来，你应当编译应用的静态资源：

```shell
npm run build
```

> [!WARNING]
> Laravel Echo 的 `reverb` 广播器需要 laravel-echo v1.16.0+。

<a id="client-pusher-channels" name="client-pusher-channels"></a>
### Pusher Channels

[Laravel Echo](https://github.com/laravel/echo) 是一个 JavaScript 库，可以让你轻松订阅频道并监听由服务端广播驱动广播的事件。

通过 `install:broadcasting --pusher` Artisan 命令安装事件广播支持时，Pusher 和 Echo 的脚手架代码与配置会自动注入到你的应用中。不过，如果你想手动配置 Laravel Echo，可以按照以下说明进行操作。

<a id="pusher-client-manual-installation" name="pusher-client-manual-installation"></a>
#### 手动安装

要为你的应用前端手动配置 Laravel Echo，请先安装 `laravel-echo` 和 `pusher-js` 包，它们使用 Pusher 协议处理 WebSocket 订阅、频道和消息：

```shell
npm install --save-dev laravel-echo pusher-js
```

安装 Echo 后，你就可以在应用的 `resources/js/app.js` 文件中创建一个新的 Echo 实例：

```js tab=JavaScript
import Echo from 'laravel-echo';

import Pusher from 'pusher-js';
window.Pusher = Pusher;

window.Echo = new Echo({
    broadcaster: 'pusher',
    key: import.meta.env.VITE_PUSHER_APP_KEY,
    cluster: import.meta.env.VITE_PUSHER_APP_CLUSTER,
    forceTLS: true
});
```

```js tab=React
import { configureEcho } from "@laravel/echo-react";

configureEcho({
    broadcaster: "pusher",
    // key: import.meta.env.VITE_PUSHER_APP_KEY,
    // cluster: import.meta.env.VITE_PUSHER_APP_CLUSTER,
    // forceTLS: true,
    // wsHost: import.meta.env.VITE_PUSHER_HOST,
    // wsPort: import.meta.env.VITE_PUSHER_PORT,
    // wssPort: import.meta.env.VITE_PUSHER_PORT,
    // enabledTransports: ["ws", "wss"],
});
```

```js tab=Vue
import { configureEcho } from "@laravel/echo-vue";

configureEcho({
    broadcaster: "pusher",
    // key: import.meta.env.VITE_PUSHER_APP_KEY,
    // cluster: import.meta.env.VITE_PUSHER_APP_CLUSTER,
    // forceTLS: true,
    // wsHost: import.meta.env.VITE_PUSHER_HOST,
    // wsPort: import.meta.env.VITE_PUSHER_PORT,
    // wssPort: import.meta.env.VITE_PUSHER_PORT,
    // enabledTransports: ["ws", "wss"],
});
```

```js tab=Svelte
import { configureEcho } from "@laravel/echo-svelte";

configureEcho({
    broadcaster: "pusher",
    // key: import.meta.env.VITE_PUSHER_APP_KEY,
    // cluster: import.meta.env.VITE_PUSHER_APP_CLUSTER,
    // forceTLS: true,
    // wsHost: import.meta.env.VITE_PUSHER_HOST,
    // wsPort: import.meta.env.VITE_PUSHER_PORT,
    // wssPort: import.meta.env.VITE_PUSHER_PORT,
    // enabledTransports: ["ws", "wss"],
});
```

接下来，你应当在应用的 `.env` 文件中为 Pusher 环境变量定义合适的值。如果 `.env` 文件中尚不存在这些变量，应当将它们添加进去：

```ini
PUSHER_APP_ID="your-pusher-app-id"
PUSHER_APP_KEY="your-pusher-key"
PUSHER_APP_SECRET="your-pusher-secret"
PUSHER_HOST=
PUSHER_PORT=443
PUSHER_SCHEME="https"
PUSHER_APP_CLUSTER="mt1"

VITE_APP_NAME="${APP_NAME}"
VITE_PUSHER_APP_KEY="${PUSHER_APP_KEY}"
VITE_PUSHER_HOST="${PUSHER_HOST}"
VITE_PUSHER_PORT="${PUSHER_PORT}"
VITE_PUSHER_SCHEME="${PUSHER_SCHEME}"
VITE_PUSHER_APP_CLUSTER="${PUSHER_APP_CLUSTER}"
```

根据应用需求调整好 Echo 配置后，就可以编译应用的静态资源：

```shell
npm run build
```

> [!NOTE]
> 要了解更多关于编译应用 JavaScript 静态资源的信息，请参阅 [Vite](/php/docs/13.x/vite) 文档。

<a id="using-an-existing-client-instance" name="using-an-existing-client-instance"></a>
#### 使用现有的客户端实例

如果你已经有一个预先配置好的 Pusher Channels 客户端实例并希望 Echo 使用它，可以通过 `client` 配置选项将其传递给 Echo：

```js
import Echo from 'laravel-echo';
import Pusher from 'pusher-js';

const options = {
    broadcaster: 'pusher',
    key: import.meta.env.VITE_PUSHER_APP_KEY
}

window.Echo = new Echo({
    ...options,
    client: new Pusher(options.key, options)
});
```

<a id="client-ably" name="client-ably"></a>
### Ably

> [!NOTE]
> 下面的文档讨论了如何在“Pusher 兼容”模式下使用 Ably。不过，Ably 团队推荐并维护了一个能够充分利用 Ably 独特功能的广播器和 Echo 客户端。有关使用 Ably 维护的驱动的更多信息，请[查阅 Ably 的 Laravel 广播器文档](https://github.com/ably/laravel-broadcaster)。

[Laravel Echo](https://github.com/laravel/echo) 是一个 JavaScript 库，可以让你轻松订阅频道并监听由服务端广播驱动广播的事件。

通过 `install:broadcasting --ably` Artisan 命令安装事件广播支持时，Ably 和 Echo 的脚手架代码与配置会自动注入到你的应用中。不过，如果你想手动配置 Laravel Echo，可以按照以下说明进行操作。

<a id="ably-client-manual-installation" name="ably-client-manual-installation"></a>
#### 手动安装

要为你的应用前端手动配置 Laravel Echo，请先安装 `laravel-echo` 和 `pusher-js` 包，它们使用 Pusher 协议处理 WebSocket 订阅、频道和消息：

```shell
npm install --save-dev laravel-echo pusher-js
```

**在继续之前，你应当在 Ably 应用设置中启用 Pusher 协议支持。可以在 Ably 应用设置面板的“Protocol Adapter Settings”部分中启用此功能。**

安装 Echo 后，你就可以在应用的 `resources/js/app.js` 文件中创建一个新的 Echo 实例：

```js tab=JavaScript
import Echo from 'laravel-echo';

import Pusher from 'pusher-js';
window.Pusher = Pusher;

window.Echo = new Echo({
    broadcaster: 'pusher',
    key: import.meta.env.VITE_ABLY_PUBLIC_KEY,
    wsHost: 'realtime-pusher.ably.io',
    wsPort: 443,
    disableStats: true,
    encrypted: true,
});
```

```js tab=React
import { configureEcho } from "@laravel/echo-react";

configureEcho({
    broadcaster: "ably",
    // key: import.meta.env.VITE_ABLY_PUBLIC_KEY,
    // wsHost: "realtime-pusher.ably.io",
    // wsPort: 443,
    // disableStats: true,
    // encrypted: true,
});
```

```js tab=Vue
import { configureEcho } from "@laravel/echo-vue";

configureEcho({
    broadcaster: "ably",
    // key: import.meta.env.VITE_ABLY_PUBLIC_KEY,
    // wsHost: "realtime-pusher.ably.io",
    // wsPort: 443,
    // disableStats: true,
    // encrypted: true,
});
```

```js tab=Svelte
import { configureEcho } from "@laravel/echo-svelte";

configureEcho({
    broadcaster: "ably",
    // key: import.meta.env.VITE_ABLY_PUBLIC_KEY,
    // wsHost: "realtime-pusher.ably.io",
    // wsPort: 443,
    // disableStats: true,
    // encrypted: true,
});
```

你可能已经注意到，我们的 Ably Echo 配置引用了一个 `VITE_ABLY_PUBLIC_KEY` 环境变量。该变量的值应为你的 Ably 公钥。你的公钥是 Ably 密钥中 `:` 字符之前的部分。

根据应用需求调整好 Echo 配置后，就可以编译应用的静态资源：

```shell
npm run dev
```

> [!NOTE]
> 要了解更多关于编译应用 JavaScript 静态资源的信息，请参阅 [Vite](/php/docs/13.x/vite) 文档。

<a id="client-mercure" name="client-mercure"></a>
### Mercure

要将 Mercure 与 Laravel Echo 配合使用，请安装 `laravel-echo` 包：

```shell
npm install --save-dev laravel-echo
```

接下来，使用 `mercure` 广播器创建一个 Echo 实例。`host` 选项默认为当前源下的 `/.well-known/mercure`：

```js tab=JavaScript
import Echo from 'laravel-echo';

window.Echo = new Echo({
    broadcaster: 'mercure',
    host: import.meta.env.VITE_MERCURE_HUB_URL,
});
```

```js tab=React
import { configureEcho } from "@laravel/echo-react";

configureEcho({
    broadcaster: "mercure",
});
```

```js tab=Vue
import { configureEcho } from "@laravel/echo-vue";

configureEcho({
    broadcaster: "mercure",
});
```

```js tab=Svelte
import { configureEcho } from "@laravel/echo-svelte";

configureEcho({
    broadcaster: "mercure",
});
```

在 `.env` 文件中定义 Hub URL：

```ini
VITE_MERCURE_HUB_URL="${MERCURE_PUBLIC_URL}"
```

<a id="concept-overview" name="concept-overview"></a>
## 概念概述

Laravel 的事件广播允许你采用基于驱动的方式，将服务端的 Laravel 事件广播到客户端 JavaScript 应用中。目前，Laravel 内置了 [Laravel Reverb](https://reverb.laravel.com)、[Pusher Channels](https://pusher.com/channels)、[Ably](https://ably.com) 和 [Mercure](https://mercure.rocks) 驱动。在客户端，可以使用 [Laravel Echo](#client-side-installation) JavaScript 包轻松消费这些事件。

事件通过“频道（channel）”进行广播，频道可以指定为公共频道或私有频道。应用的任何访客无需任何认证或授权即可订阅公共频道；但是，要订阅私有频道，用户必须经过认证并获得监听该频道的授权。
<a id="using-example-application" name="using-example-application"></a>
### 使用示例应用

在深入介绍事件广播的各个组件之前，我们先以一家电子商务商店为例，从宏观上了解一下整体流程。

在我们的应用中，假设有一个允许用户查看其订单配送状态的页面。同时假设当应用处理配送状态更新时，会触发一个 `OrderShipmentStatusUpdated` 事件：

```php
use App\Events\OrderShipmentStatusUpdated;

OrderShipmentStatusUpdated::dispatch($order);
```

<a id="the-shouldbroadcast-interface" name="the-shouldbroadcast-interface"></a>
#### `ShouldBroadcast` 接口

当用户查看自己的某个订单时，我们不希望他们必须刷新页面才能看到状态更新。相反，我们希望在更新产生时就将其广播到应用中。因此，我们需要使用 `ShouldBroadcast` 接口来标记 `OrderShipmentStatusUpdated` 事件。这将指示 Laravel 在触发该事件时对其进行广播：

```php
<?php

namespace App\Events;

use App\Models\Order;
use Illuminate\Broadcasting\Channel;
use Illuminate\Broadcasting\InteractsWithSockets;
use Illuminate\Broadcasting\PresenceChannel;
use Illuminate\Contracts\Broadcasting\ShouldBroadcast;
use Illuminate\Queue\SerializesModels;

class OrderShipmentStatusUpdated implements ShouldBroadcast
{
    /**
     * The order instance.
     *
     * @var \App\Models\Order
     */
    public $order;
}
```

`ShouldBroadcast` 接口要求我们的事件定义一个 `broadcastOn` 方法。该方法负责返回事件应该广播到的频道。生成的事件类中已经预先定义了该方法的空存根，因此我们只需填充其具体内容即可。我们只希望订单的创建者能够查看状态更新，因此我们将把该事件广播到一个与该订单绑定的私有频道上：

```php
use Illuminate\Broadcasting\Channel;
use Illuminate\Broadcasting\PrivateChannel;

/**
 * Get the channel the event should broadcast on.
 */
public function broadcastOn(): Channel
{
    return new PrivateChannel('orders.'.$this->order->id);
}
```

如果你希望将事件广播到多个频道，可以改为返回一个 `array`：

```php
use Illuminate\Broadcasting\PrivateChannel;

/**
 * Get the channels the event should broadcast on.
 *
 * @return array<int, \Illuminate\Broadcasting\Channel>
 */
public function broadcastOn(): array
{
    return [
        new PrivateChannel('orders.'.$this->order->id),
        // ...
    ];
}
```

<a id="example-application-authorizing-channels" name="example-application-authorizing-channels"></a>
#### 授权频道

请记住，用户必须经过授权才能监听私有频道。我们可以在应用的 `routes/channels.php` 文件中定义频道授权规则。在此示例中，我们需要验证任何尝试监听私有 `orders.1` 频道的用户确实是该订单的创建者：

```php
use App\Models\Order;
use App\Models\User;

Broadcast::channel('orders.{orderId}', function (User $user, int $orderId) {
    return $user->id === Order::findOrNew($orderId)->user_id;
});
```

`channel` 方法接受两个参数：频道名称，以及一个返回 `true` 或 `false` 的回调函数，用于指示用户是否有权监听该频道。

所有授权回调函数都会将当前已认证的用户作为第一个参数，并将所有额外的通配符参数作为后续参数。在此示例中，我们使用 `{orderId}` 占位符来表明频道名称中的「ID」部分是一个通配符。

<a id="listening-for-event-broadcasts" name="listening-for-event-broadcasts"></a>
#### 监听事件广播

接下来，剩下的工作就是在我们的 JavaScript 应用中监听该事件。我们可以使用 [Laravel Echo](#client-side-installation) 来实现这一点。Laravel Echo 内置的 React、Vue 和 Svelte 钩子让你可以轻松上手，并且默认情况下，事件的所有公共属性都会包含在广播事件中：

```js tab=React
import { useEcho } from "@laravel/echo-react";

useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);
```

```vue tab=Vue
<script setup lang="ts">
import { useEcho } from "@laravel/echo-vue";

useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);
</script>
```

```svelte tab=Svelte
<script>
import { useEcho } from "@laravel/echo-svelte";

useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);
</script>
```

<a id="defining-broadcast-events" name="defining-broadcast-events"></a>
## 定义广播事件

要通知 Laravel 应该广播某个特定事件，你必须在事件类上实现 `Illuminate\Contracts\Broadcasting\ShouldBroadcast` 接口。框架生成的所有事件类中都已经导入了该接口，因此你可以轻松地将其添加到任何事件中。

`ShouldBroadcast` 接口要求你实现一个方法：`broadcastOn`。`broadcastOn` 方法应返回事件要广播到的频道或频道数组。这些频道应该是 `Channel`、`PrivateChannel` 或 `PresenceChannel` 的实例。`Channel` 实例表示任何用户都可以订阅的公共频道，而 `PrivateChannels` 和 `PresenceChannels` 则表示需要[频道授权](#authorizing-channels)的私有频道：

```php
<?php

namespace App\Events;

use App\Models\User;
use Illuminate\Broadcasting\Channel;
use Illuminate\Broadcasting\InteractsWithSockets;
use Illuminate\Broadcasting\PresenceChannel;
use Illuminate\Broadcasting\PrivateChannel;
use Illuminate\Contracts\Broadcasting\ShouldBroadcast;
use Illuminate\Queue\SerializesModels;

class ServerCreated implements ShouldBroadcast
{
    use SerializesModels;

    /**
     * Create a new event instance.
     */
    public function __construct(
        public User $user,
    ) {}

    /**
     * Get the channels the event should broadcast on.
     *
     * @return array<int, \Illuminate\Broadcasting\Channel>
     */
    public function broadcastOn(): array
    {
        return [
            new PrivateChannel('user.'.$this->user->id),
        ];
    }
}
```

实现 `ShouldBroadcast` 接口后，你只需像往常一样[触发事件](/php/docs/13.x/events)即可。一旦事件被触发，一个[队列任务](/php/docs/13.x/queues)就会自动使用你指定的广播驱动来广播该事件。

<a id="broadcast-name" name="broadcast-name"></a>
### 广播名称

默认情况下，Laravel 会使用事件的类名来广播事件。不过，你可以通过在事件上定义 `broadcastAs` 方法来自定义广播名称：

```php
/**
 * The event's broadcast name.
 */
public function broadcastAs(): string
{
    return 'server.created';
}
```

如果你使用 `broadcastAs` 方法自定义了广播名称，请务必在注册监听器时加上前导的 `.` 字符。这将指示 Echo 不要在事件名称前加上应用的命名空间：

```js
.listen('.server.created', function (e) {
    // ...
});
```

<a id="broadcast-data" name="broadcast-data"></a>
### 广播数据

当事件被广播时，它的所有 `public` 属性都会自动被序列化并作为事件的负载进行广播，从而使你能够从 JavaScript 应用中访问其中的任何公共数据。因此，例如，如果你的事件只有一个包含 Eloquent 模型的公共 `$user` 属性，那么该事件的广播负载将会是：

```json
{
    "user": {
        "id": 1,
        "name": "Patrick Stewart"
        ...
    }
}
```

不过，如果你希望对广播负载进行更精细的控制，可以在事件中添加一个 `broadcastWith` 方法。该方法应返回你希望作为事件负载进行广播的数据数组：

```php
/**
 * Get the data to broadcast.
 *
 * @return array<string, mixed>
 */
public function broadcastWith(): array
{
    return ['id' => $this->user->id];
}
```

<a id="broadcast-queue" name="broadcast-queue"></a>
### 广播队列

默认情况下，每个广播事件都会被放入你的 `queue.php` 配置文件中指定的默认队列连接的默认队列中。你可以通过在事件类上使用 `Connection` 和 `Queue` 属性来自定义广播器使用的队列连接和队列名称：

```php
use Illuminate\Queue\Attributes\Connection;
use Illuminate\Queue\Attributes\Queue;

#[Connection('redis')]
#[Queue('default')]
class ServerCreated implements ShouldBroadcast
{
    // ...
}
```

或者，你也可以通过在事件上定义 `broadcastQueue` 方法来自定义队列名称：

```php
/**
 * The name of the queue on which to place the broadcasting job.
 */
public function broadcastQueue(): string
{
    return 'default';
}
```

如果你希望所有广播事件都使用同一个队列而无需单独自定义每个事件类，你可以改为[将 `ShouldBroadcast` 契约路由到指定队列](/php/docs/13.x/queues#queue-routing)。

如果你希望使用 `sync` 队列而不是默认的队列驱动来广播事件，可以实现 `ShouldBroadcastNow` 接口来替代 `ShouldBroadcast`：

```php
<?php

namespace App\Events;

use Illuminate\Contracts\Broadcasting\ShouldBroadcastNow;

class OrderShipmentStatusUpdated implements ShouldBroadcastNow
{
    // ...
}
```

<a id="broadcast-conditions" name="broadcast-conditions"></a>
### 广播条件

有时你可能只希望在特定条件为真时才广播事件。你可以通过向事件类添加 `broadcastWhen` 方法来定义这些条件：

```php
/**
 * Determine if this event should broadcast.
 */
public function broadcastWhen(): bool
{
    return $this->order->value > 100;
}
```

<a id="broadcasting-and-database-transactions" name="broadcasting-and-database-transactions"></a>
#### 事件广播与数据库事务

当在数据库事务中分发广播事件时，它们可能会在数据库事务提交之前就被队列处理。发生这种情况时，你在数据库事务期间对模型或数据库记录所做的任何更新可能尚未反映到数据库中。此外，在事务中创建的任何模型或数据库记录在数据库中可能还不存在。如果你的事件依赖于这些模型，那么在处理广播该事件的任务时就可能会出现意外错误。

如果你的队列连接的 `after_commit` 配置选项设置为 `false`，你仍然可以通过在事件类上实现 `ShouldDispatchAfterCommit` 接口，来指定某个特定的广播事件应在所有打开的数据库事务都提交后再进行分发：

```php
<?php

namespace App\Events;

use Illuminate\Contracts\Broadcasting\ShouldBroadcast;
use Illuminate\Contracts\Events\ShouldDispatchAfterCommit;
use Illuminate\Queue\SerializesModels;

class ServerCreated implements ShouldBroadcast, ShouldDispatchAfterCommit
{
    use SerializesModels;
}
```

> [!NOTE]
> 要进一步了解如何处理这些问题，请查阅关于[队列任务与数据库事务](/php/docs/13.x/queues#jobs-and-database-transactions)的文档。

<a id="authorizing-channels" name="authorizing-channels"></a>
## 授权频道

私有频道要求你验证当前已认证的用户是否确实有权监听该频道。这是通过携带频道名称向你的 Laravel 应用发起 HTTP 请求，并由应用判断用户是否可以监听该频道来实现的。使用 [Laravel Echo](#client-side-installation) 时，用于授权订阅私有频道的 HTTP 请求会自动发出。

安装事件广播时，Laravel 会尝试自动注册 `/broadcasting/auth` 路由来处理授权请求。如果 Laravel 未能自动注册这些路由，你可以在应用的 `/bootstrap/app.php` 文件中手动注册它们：

```php
->withRouting(
    web: __DIR__.'/../routes/web.php',
    channels: __DIR__.'/../routes/channels.php',
    health: '/up',
)
```

<a id="defining-authorization-callbacks" name="defining-authorization-callbacks"></a>
### 定义授权回调

接下来，我们需要定义实际用于判断当前已认证用户是否可以监听指定频道的逻辑。这是在由 `install:broadcasting` Artisan 命令创建的 `routes/channels.php` 文件中完成的。在该文件中，你可以使用 `Broadcast::channel` 方法来注册频道授权回调：

```php
use App\Models\User;

Broadcast::channel('orders.{orderId}', function (User $user, int $orderId) {
    return $user->id === Order::findOrNew($orderId)->user_id;
});
```

`channel` 方法接受两个参数：频道名称，以及一个返回 `true` 或 `false` 的回调函数，用于指示用户是否有权监听该频道。

所有授权回调函数都会将当前已认证的用户作为第一个参数，并将所有额外的通配符参数作为后续参数。在此示例中，我们使用 `{orderId}` 占位符来表明频道名称中的「ID」部分是一个通配符。

你可以使用 `channel:list` Artisan 命令来查看应用的广播授权回调列表：

```shell
php artisan channel:list
```

<a id="authorization-callback-model-binding" name="authorization-callback-model-binding"></a>
#### 授权回调模型绑定

就像 HTTP 路由一样，频道路由也可以利用隐式和显式的[路由模型绑定](/php/docs/13.x/routing#route-model-binding)。例如，你可以直接请求一个实际的 `Order` 模型实例，而不是接收字符串或数字类型的订单 ID：

```php
use App\Models\Order;
use App\Models\User;

Broadcast::channel('orders.{order}', function (User $user, Order $order) {
    return $user->id === $order->user_id;
});
```

> [!WARNING]
> 与 HTTP 路由模型绑定不同，频道模型绑定不支持自动的[隐式模型绑定作用域](/php/docs/13.x/routing#implicit-model-binding-scoping)。不过，这很少会成为问题，因为大多数频道都可以基于单个模型的唯一主键来进行作用域限定。

<a id="authorization-callback-authentication" name="authorization-callback-authentication"></a>
#### 授权回调认证

私有广播频道和存在广播频道会通过应用的默认认证守卫来认证当前用户。如果用户未通过认证，频道授权将自动被拒绝，并且不会执行授权回调函数。不过，如有需要，你也可以指定多个自定义的守卫来认证传入的请求：

```php
Broadcast::channel('channel', function () {
    // ...
}, ['guards' => ['web', 'admin']]);
```
<a id="defining-channel-classes" name="defining-channel-classes"></a>
### 定义频道类

如果你的应用程序使用了许多不同的频道，`routes/channels.php` 文件可能会变得非常臃肿。因此，你可以使用频道类来替代闭包进行频道授权。要生成频道类，请使用 `make:channel` Artisan 命令。该命令将在 `App/Broadcasting` 目录中放置一个新的频道类。

```shell
php artisan make:channel OrderChannel
```

接下来，在你的 `routes/channels.php` 文件中注册你的频道：

```php
use App\Broadcasting\OrderChannel;

Broadcast::channel('orders.{order}', OrderChannel::class);
```

最后，你可以将频道的授权逻辑放在频道类的 `join` 方法中。这个 `join` 方法将包含你通常放在频道授权闭包中的相同逻辑。你还可以利用频道模型绑定：

```php
<?php

namespace App\Broadcasting;

use App\Models\Order;
use App\Models\User;

class OrderChannel
{
    /**
     * Create a new channel instance.
     */
    public function __construct() {}

    /**
     * Authenticate the user's access to the channel.
     */
    public function join(User $user, Order $order): array|bool
    {
        return $user->id === $order->user_id;
    }
}
```

> [!NOTE]
> 与 Laravel 中的许多其他类一样，频道类将由[服务容器](/php/docs/13.x/container)自动解析。因此，你可以在其构造函数中类型提示频道所需的任何依赖项。

<a id="broadcasting-events" name="broadcasting-events"></a>
## 广播事件

一旦你定义了事件并使用 `ShouldBroadcast` 接口标记了它，你只需使用事件的 dispatch 方法触发该事件。事件分发器会注意到该事件已标记为 `ShouldBroadcast` 接口，并将该事件加入队列以进行广播：

```php
use App\Events\OrderShipmentStatusUpdated;

OrderShipmentStatusUpdated::dispatch($order);
```

<a id="only-to-others" name="only-to-others"></a>
### 仅广播给其他人

在构建使用事件广播的应用程序时，你有时可能需要向给定频道的所有订阅者广播事件，但当前用户除外。你可以使用 `broadcast` 辅助函数和 `toOthers` 方法来实现这一点：

```php
use App\Events\OrderShipmentStatusUpdated;

broadcast(new OrderShipmentStatusUpdated($update))->toOthers();
```

为了更好地理解何时可能需要使用 `toOthers` 方法，让我们设想一个任务列表应用程序，用户可以通过输入任务名称来创建新任务。为了创建任务，你的应用程序可能会向 `/task` URL 发送请求，该请求会广播任务的创建并返回新任务的 JSON 表示。当你的 JavaScript 应用程序收到来自该端点的响应时，它可能会像这样直接将新任务插入到任务列表中：

```js
axios.post('/task', task)
    .then((response) => {
        this.tasks.push(response.data);
    });
```

但是，请记住我们也广播了任务的创建。如果你的 JavaScript 应用程序也在监听此事件以将任务添加到任务列表中，那么你的列表中就会出现重复的任务：一个来自端点响应，另一个来自广播。你可以通过使用 `toOthers` 方法来解决此问题，该方法指示广播器不要将事件广播给当前用户。

> [!WARNING]
> 你的事件必须使用 `Illuminate\Broadcasting\InteractsWithSockets` Trait，才能调用 `toOthers` 方法。

<a id="only-to-others-configuration" name="only-to-others-configuration"></a>
#### 配置

当你初始化一个 Laravel Echo 实例时，连接会被分配一个套接字 ID。如果你使用全局 [Axios](https://github.com/axios/axios) 实例从 JavaScript 应用程序发起 HTTP 请求，该套接字 ID 将自动作为 `X-Socket-ID` 请求头附加到每个发出的请求中。然后，当你调用 `toOthers` 方法时，Laravel 会从请求头中提取套接字 ID，并指示广播器不要向具有该套接字 ID 的任何连接进行广播。

如果你未使用全局 Axios 实例，则需要手动配置 JavaScript 应用程序，使其在所有发出的请求中发送 `X-Socket-ID` 请求头。你可以使用 `Echo.socketId` 方法检索套接字 ID：

```js
var socketId = Echo.socketId();
```

<a id="customizing-the-connection" name="customizing-the-connection"></a>
### 自定义连接

如果你的应用程序与多个广播连接交互，并且你想使用默认广播器以外的广播器来广播事件，则可以使用 `via` 方法指定将事件推送到哪个连接：

```php
use App\Events\OrderShipmentStatusUpdated;

broadcast(new OrderShipmentStatusUpdated($update))->via('pusher');
```

或者，你也可以在事件的构造函数中调用 `broadcastVia` 方法来指定事件的广播连接。不过，在此之前，你应确保事件类使用了 `InteractsWithBroadcasting` Trait：

```php
<?php

namespace App\Events;

use Illuminate\Broadcasting\Channel;
use Illuminate\Broadcasting\InteractsWithBroadcasting;
use Illuminate\Broadcasting\InteractsWithSockets;
use Illuminate\Broadcasting\PresenceChannel;
use Illuminate\Broadcasting\PrivateChannel;
use Illuminate\Contracts\Broadcasting\ShouldBroadcast;
use Illuminate\Queue\SerializesModels;

class OrderShipmentStatusUpdated implements ShouldBroadcast
{
    use InteractsWithBroadcasting;

    /**
     * Create a new event instance.
     */
    public function __construct()
    {
        $this->broadcastVia('pusher');
    }
}
```

<a id="anonymous-events" name="anonymous-events"></a>
### 匿名事件

有时，你可能希望在不创建专用事件类的情况下向应用程序的前端广播一个简单的事件。为此，`Broadcast` 门面允许你广播“匿名事件”：

```php
Broadcast::on('orders.'.$order->id)->send();
```

上面的示例将广播以下事件：

```json
{
    "event": "AnonymousEvent",
    "data": "[]",
    "channel": "orders.1"
}
```

使用 `as` 和 `with` 方法，你可以自定义事件的名称和数据：

```php
Broadcast::on('orders.'.$order->id)
    ->as('OrderPlaced')
    ->with($order)
    ->send();
```

上面的示例将广播类似如下的事件：

```json
{
    "event": "OrderPlaced",
    "data": "{ id: 1, total: 100 }",
    "channel": "orders.1"
}
```

如果你想在私有频道或 Presence 频道上广播匿名事件，可以使用 `private` 和 `presence` 方法：

```php
Broadcast::private('orders.'.$order->id)->send();
Broadcast::presence('channels.'.$channel->id)->send();
```

使用 `send` 方法广播匿名事件会将事件分发到应用程序的[队列](/php/docs/13.x/queues)中进行处理。不过，如果你想立即广播该事件，可以使用 `sendNow` 方法：

```php
Broadcast::on('orders.'.$order->id)->sendNow();
```

要将事件广播给除当前已认证用户之外的所有频道订阅者，你可以调用 `toOthers` 方法：

```php
Broadcast::on('orders.'.$order->id)
    ->toOthers()
    ->send();
```

<a id="rescuing-broadcasts" name="rescuing-broadcasts"></a>
### 拯救失败的广播

当你的应用程序队列服务器不可用，或者 Laravel 在广播事件时遇到错误时，系统会抛出异常，这通常会导致最终用户看到应用程序错误。由于事件广播通常是应用程序核心功能的补充，你可以通过在事件上实现 `ShouldRescue` 接口来防止这些异常破坏用户体验。

实现了 `ShouldRescue` 接口的事件在尝试广播期间会自动利用 Laravel 的 [rescue 辅助函数](/php/docs/13.x/helpers#method-rescue)。该辅助函数会捕获所有异常，将其报告给应用程序的异常处理器以记录日志，并允许应用程序在不中断用户工作流程的情况下继续正常执行：

```php
<?php

namespace App\Events;

use Illuminate\Contracts\Broadcasting\ShouldBroadcast;
use Illuminate\Contracts\Broadcasting\ShouldRescue;

class ServerCreated implements ShouldBroadcast, ShouldRescue
{
    // ...
}
```

<a id="receiving-broadcasts" name="receiving-broadcasts"></a>
## 接收广播

<a id="listening-for-events" name="listening-for-events"></a>
### 监听事件

一旦你[安装并实例化了 Laravel Echo](#client-side-installation)，就可以开始监听从 Laravel 应用程序广播的事件了。首先，使用 `channel` 方法获取频道实例，然后调用 `listen` 方法来监听指定的事件：

```js
Echo.channel(`orders.${this.order.id}`)
    .listen('OrderShipmentStatusUpdated', (e) => {
        console.log(e.order.name);
    });
```

如果你想监听私有频道上的事件，请改用 `private` 方法。你可以继续链式调用 `listen` 方法，以在单个频道上监听多个事件：

```js
Echo.private(`orders.${this.order.id}`)
    .listen(/* ... */)
    .listen(/* ... */)
    .listen(/* ... */);
```

<a id="stop-listening-for-events" name="stop-listening-for-events"></a>
#### 停止监听事件

如果你想在不[离开频道](#leaving-a-channel)的情况下停止监听指定事件，可以使用 `stopListening` 方法：

```js
Echo.private(`orders.${this.order.id}`)
    .stopListening('OrderShipmentStatusUpdated');
```

<a id="leaving-a-channel" name="leaving-a-channel"></a>
### 离开频道

要离开频道，你可以在 Echo 实例上调用 `leaveChannel` 方法：

```js
Echo.leaveChannel(`orders.${this.order.id}`);
```

如果你想离开某个频道以及与其关联的私有频道和 Presence 频道，可以调用 `leave` 方法：

```js
Echo.leave(`orders.${this.order.id}`);
```
<a id="namespaces" name="namespaces"></a>
### 命名空间

你可能已经注意到，在上面的示例中，我们没有为事件类指定完整的 `App\Events` 命名空间。这是因为 Echo 会自动假定事件位于 `App\Events` 命名空间中。不过，你可以在实例化 Echo 时通过传入 `namespace` 配置选项来配置根命名空间：

```js
window.Echo = new Echo({
    broadcaster: 'pusher',
    // ...
    namespace: 'App.Other.Namespace'
});
```

或者，在使用 Echo 订阅事件类时，你可以在事件类前加上 `.` 前缀。这样你就可以始终指定完全限定的类名：

```js
Echo.channel('orders')
    .listen('.Namespace\\Event\\Class', (e) => {
        // ...
    });
```

<a id="using-react-or-vue" name="using-react-or-vue"></a>
### 使用 React、Vue 或 Svelte

Laravel Echo 包含 React、Vue 和 Svelte 钩子（hooks），让你能够轻松地监听事件。首先，调用 `useEcho` 钩子，它用于监听私有事件。当使用该钩子的组件卸载时，`useEcho` 钩子会自动离开频道：

```js tab=React
import { useEcho } from "@laravel/echo-react";

useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);
```

```vue tab=Vue
<script setup lang="ts">
import { useEcho } from "@laravel/echo-vue";

useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);
</script>
```

```svelte tab=Svelte
<script>
import { useEcho } from "@laravel/echo-svelte";

useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);
</script>
```

你可以通过向 `useEcho` 提供一个事件数组来监听多个事件：

```js
useEcho(
    `orders.${orderId}`,
    ["OrderShipmentStatusUpdated", "OrderShipped"],
    (e) => {
        console.log(e.order);
    },
);
```

你还可以指定广播事件负载数据的结构，从而提供更高的类型安全性和编辑便利性：

```ts
type OrderData = {
    order: {
        id: number;
        user: {
            id: number;
            name: string;
        };
        created_at: string;
    };
};

useEcho<OrderData>(`orders.${orderId}`, "OrderShipmentStatusUpdated", (e) => {
    console.log(e.order.id);
    console.log(e.order.user.id);
});
```

当使用 `useEcho` 钩子的组件卸载时，它会自动离开频道；不过，如有需要，你也可以利用返回的函数以编程方式手动停止 / 开始监听频道：

```js tab=React
import { useEcho } from "@laravel/echo-react";

const { leaveChannel, leave, stopListening, listen } = useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);

// Stop listening without leaving channel...
stopListening();

// Start listening again...
listen();

// Leave channel...
leaveChannel();

// Leave a channel and also its associated private and presence channels...
leave();
```

```vue tab=Vue
<script setup lang="ts">
import { useEcho } from "@laravel/echo-vue";

const { leaveChannel, leave, stopListening, listen } = useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);

// Stop listening without leaving channel...
stopListening();

// Start listening again...
listen();

// Leave channel...
leaveChannel();

// Leave a channel and also its associated private and presence channels...
leave();
</script>
```

```svelte tab=Svelte
<script>
import { useEcho } from "@laravel/echo-svelte";

const { leaveChannel, leave, stopListening, listen } = useEcho(
    `orders.${orderId}`,
    "OrderShipmentStatusUpdated",
    (e) => {
        console.log(e.order);
    },
);

// Stop listening without leaving channel...
stopListening();

// Start listening again...
listen();

// Leave channel...
leaveChannel();

// Leave a channel and also its associated private and presence channels...
leave();
</script>
```

<a id="react-vue-connecting-to-public-channels" name="react-vue-connecting-to-public-channels"></a>
#### 连接到公共频道

要连接到公共频道，你可以使用 `useEchoPublic` 钩子：

```js tab=React
import { useEchoPublic } from "@laravel/echo-react";

useEchoPublic("posts", "PostPublished", (e) => {
    console.log(e.post);
});
```

```vue tab=Vue
<script setup lang="ts">
import { useEchoPublic } from "@laravel/echo-vue";

useEchoPublic("posts", "PostPublished", (e) => {
    console.log(e.post);
});
</script>
```

```svelte tab=Svelte
<script>
import { useEchoPublic } from "@laravel/echo-svelte";

useEchoPublic("posts", "PostPublished", (e) => {
    console.log(e.post);
});
</script>
```

<a id="react-vue-connecting-to-presence-channels" name="react-vue-connecting-to-presence-channels"></a>
#### 连接到 Presence 频道

要连接到 Presence 频道，你可以使用 `useEchoPresence` 钩子：

```js tab=React
import { useEchoPresence } from "@laravel/echo-react";

useEchoPresence("posts", "PostPublished", (e) => {
    console.log(e.post);
});
```

```vue tab=Vue
<script setup lang="ts">
import { useEchoPresence } from "@laravel/echo-vue";

useEchoPresence("posts", "PostPublished", (e) => {
    console.log(e.post);
});
</script>
```

```svelte tab=Svelte
<script>
import { useEchoPresence } from "@laravel/echo-svelte";

useEchoPresence("posts", "PostPublished", (e) => {
    console.log(e.post);
});
</script>
```

<a id="react-vue-connection-status" name="react-vue-connection-status"></a>
#### 连接状态

你可以使用 `useConnectionStatus` 钩子获取当前的 WebSocket 连接状态，它提供了会在连接状态变化时自动更新的响应式状态：

```js tab=React
import { useConnectionStatus } from "@laravel/echo-react";

function ConnectionIndicator() {
    const status = useConnectionStatus();

    return <div>Connection: {status}</div>;
}
```

```vue tab=Vue
<script setup lang="ts">
import { useConnectionStatus } from "@laravel/echo-vue";

const status = useConnectionStatus();
</script>

<template>
    <div>Connection: {{ status }}</div>
</template>
```

```svelte tab=Svelte
<script>
import { useConnectionStatus } from "@laravel/echo-svelte";

const status = useConnectionStatus();
</script>

<div>Connection: {status()}</div>
```

可能的状态值包括：

<div class="content-list" markdown="1">

- `connected` - 已成功连接到 WebSocket 服务器。
- `connecting` - 正在进行初始连接尝试。
- `reconnecting` - 断开连接后正在尝试重新连接。
- `disconnected` - 未连接且未尝试重新连接。
- `failed` - 连接失败且不会重试。

</div>

<a id="react-vue-socket-id" name="react-vue-socket-id"></a>
#### 套接字 ID

你可以使用 `useSocketId` 钩子获取当前的 WebSocket 套接字 ID，它提供了会在连接以新的套接字 ID 重新连接时自动更新的响应式值：

```js tab=React
import { useSocketId } from "@laravel/echo-react";

function SocketIndicator() {
    const socketId = useSocketId();

    return <div>Socket ID: {socketId}</div>;
}
```

```vue tab=Vue
<script setup lang="ts">
import { useSocketId } from "@laravel/echo-vue";

const socketId = useSocketId();
</script>

<template>
    <div>Socket ID: {{ socketId }}</div>
</template>
```

```svelte tab=Svelte
<script>
import { useSocketId } from "@laravel/echo-svelte";

const socketId = useSocketId();
</script>

<div>Socket ID: {socketId()}</div>
```

<a id="presence-channels" name="presence-channels"></a>
## Presence 频道

Presence 频道建立在私有频道的安全性之上，同时公开了感知谁已订阅该频道的额外功能。这使得构建强大的协作应用功能变得非常容易，例如在另一位用户查看同一页面时通知用户，或者列出聊天室中的当前成员。
<a id="authorizing-presence-channels" name="authorizing-presence-channels"></a>
### 授权 Presence 频道

所有 Presence 频道同时也是私有频道；因此，用户必须先[获得访问授权](#authorizing-channels)。不过，在为 Presence 频道定义授权回调时，如果用户有权加入该频道，你不需要返回 `true`，而是应该返回一个包含该用户数据的数组。

授权回调返回的数据将提供给 JavaScript 应用程序中的 Presence 频道事件监听器。如果用户无权加入该 Presence 频道，则应返回 `false` 或 `null`：

```php
use App\Models\User;

Broadcast::channel('chat.{roomId}', function (User $user, int $roomId) {
    if ($user->canJoinRoom($roomId)) {
        return ['id' => $user->id, 'name' => $user->name];
    }
});
```

<a id="joining-presence-channels" name="joining-presence-channels"></a>
### 加入 Presence 频道

要加入 Presence 频道，可以使用 Echo 的 `join` 方法。`join` 方法会返回一个 `PresenceChannel` 实现，它除了暴露 `listen` 方法外，还允许你订阅 `here`、`joining` 和 `leaving` 事件。

```js
Echo.join(`chat.${roomId}`)
    .here((users) => {
        // ...
    })
    .joining((user) => {
        console.log(user.name);
    })
    .leaving((user) => {
        console.log(user.name);
    })
    .error((error) => {
        console.error(error);
    });
```

一旦成功加入频道，`here` 回调就会立即执行，并接收一个包含当前订阅该频道的所有其他用户信息的数组。当新用户加入频道时会执行 `joining` 方法，而当用户离开频道时会执行 `leaving` 方法。当认证端点返回非 200 的 HTTP 状态码或解析返回的 JSON 出现问题时，则会执行 `error` 方法。

<a id="broadcasting-to-presence-channels" name="broadcasting-to-presence-channels"></a>
### 向 Presence 频道广播

Presence 频道可以像公共频道或私有频道一样接收事件。以聊天室为例，我们可能希望将 `NewMessage` 事件广播到房间的 Presence 频道。为此，只需在事件的 `broadcastOn` 方法中返回一个 `PresenceChannel` 实例：

```php
/**
 * Get the channels the event should broadcast on.
 *
 * @return array<int, \Illuminate\Broadcasting\Channel>
 */
public function broadcastOn(): array
{
    return [
        new PresenceChannel('chat.'.$this->message->room_id),
    ];
}
```

与其他事件一样，你可以使用 `broadcast` 辅助函数和 `toOthers` 方法来排除当前用户接收该广播：

```php
broadcast(new NewMessage($message));

broadcast(new NewMessage($message))->toOthers();
```

与其他类型的事件一样，你可以使用 Echo 的 `listen` 方法来监听发送到 Presence 频道的事件：

```js
Echo.join(`chat.${roomId}`)
    .here(/* ... */)
    .joining(/* ... */)
    .leaving(/* ... */)
    .listen('NewMessage', (e) => {
        // ...
    });
```

<a id="encrypted-private-channels" name="encrypted-private-channels"></a>
## 加密私有频道

私有频道可确保只有经过授权的用户才能监听该频道。然而，事件数据本身仍然会以明文形式经过你的事件广播服务。在使用 Pusher Channels 或 Mercure 时，你可以使用端到端加密私有频道，从而使只有你的应用及其授权客户端能够读取事件数据。

首先，为 [Pusher Channels](#pusher-manual-installation) 或 [Mercure](#mercure-manual-installation) 配置加密密钥。然后，在事件的 `broadcastOn` 方法中返回一个 `EncryptedPrivateChannel` 实例：

```php
use Illuminate\Broadcasting\EncryptedPrivateChannel;

/**
 * Get the channels the event should broadcast on.
 *
 * @return array<int, \Illuminate\Broadcasting\Channel>
 */
public function broadcastOn(): array
{
    return [
        new EncryptedPrivateChannel('orders.'.$this->order->id),
    ];
}
```

加密私有频道的授权方式与私有频道完全相同，因此应用 `routes/channels.php` 文件中的 `orders.{orderId}` 授权回调同样会为加密的 `orders.1` 频道进行授权。

在 JavaScript 应用程序中，你可以使用 Echo 的 `encryptedPrivate` 方法订阅该频道：

```js
Echo.encryptedPrivate(`orders.${orderId}`)
    .listen('OrderShipmentStatusUpdated', (e) => {
        console.log(e.order);
    });
```

使用 Pusher Channels 时，默认的 `pusher-js` 构建包中不包含解密消息所需的代码。因此，你在[配置 Echo](#pusher-client-manual-installation) 时应当引入 `with-encryption` 构建版本：

```js
import Pusher from 'pusher-js/with-encryption';
window.Pusher = Pusher;
```

<a id="model-broadcasting" name="model-broadcasting"></a>
## 模型事件广播

> [!NOTE]
> 在阅读以下关于模型事件广播的文档之前，我们建议你先熟悉 Laravel 模型事件广播服务的通用概念，以及如何手动创建和监听广播事件。

在应用的 [Eloquent 模型](/php/docs/13.x/eloquent) 被创建、更新或删除时广播事件是很常见的需求。当然，你可以通过手动[为 Eloquent 模型状态变更定义自定义事件](/php/docs/13.x/eloquent#events)并为这些事件标记 `ShouldBroadcast` 接口来轻松实现这一点。

但是，如果你在应用中并不将这些事件用于其他目的，仅仅为了广播而创建事件类就会显得非常繁琐。为了解决这个问题，Laravel 允许你指定让 Eloquent 模型自动广播其状态变更。

首先，你的 Eloquent 模型应当使用 `Illuminate\Database\Eloquent\BroadcastsEvents` Trait。此外，模型还应定义一个 `broadcastOn` 方法，用于返回模型事件应当广播到的频道数组：

```php
<?php

namespace App\Models;

use Illuminate\Broadcasting\Channel;
use Illuminate\Broadcasting\PrivateChannel;
use Illuminate\Database\Eloquent\BroadcastsEvents;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Post extends Model
{
    use BroadcastsEvents, HasFactory;

    /**
     * Get the user that the post belongs to.
     */
    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    /**
     * Get the channels that model events should broadcast on.
     *
     * @return array<int, \Illuminate\Broadcasting\Channel|\Illuminate\Database\Eloquent\Model>
     */
    public function broadcastOn(string $event): array
    {
        return [$this, $this->user];
    }
}
```

一旦你的模型引入了这个 Trait 并定义了其广播频道，当模型实例被创建、更新、删除、放入回收站或恢复时，它就会开始自动广播事件。

此外，你可能已经注意到 `broadcastOn` 方法接收一个字符串参数 `$event`。该参数包含模型上发生的事件类型，其值为 `created`、`updated`、`deleted`、`trashed` 或 `restored`。通过检查该变量的值，你可以决定模型针对特定事件应该向哪些频道（如果有的话）进行广播：

```php
/**
 * Get the channels that model events should broadcast on.
 *
 * @return array<string, array<int, \Illuminate\Broadcasting\Channel|\Illuminate\Database\Eloquent\Model>>
 */
public function broadcastOn(string $event): array
{
    return match ($event) {
        'deleted' => [],
        default => [$this, $this->user],
    };
}
```

<a id="customizing-model-broadcasting-event-creation" name="customizing-model-broadcasting-event-creation"></a>
#### 自定义模型广播事件的创建

有时，你可能希望自定义 Laravel 创建底层模型广播事件的方式。你可以在 Eloquent 模型上定义一个 `newBroadcastableEvent` 方法来实现这一点。该方法应返回一个 `Illuminate\Database\Eloquent\BroadcastableModelEventOccurred` 实例：

```php
use Illuminate\Database\Eloquent\BroadcastableModelEventOccurred;

/**
 * Create a new broadcastable model event for the model.
 */
protected function newBroadcastableEvent(string $event): BroadcastableModelEventOccurred
{
    return (new BroadcastableModelEventOccurred(
        $this, $event
    ))->dontBroadcastToCurrentUser();
}
```

<a id="model-broadcasting-conventions" name="model-broadcasting-conventions"></a>
### 模型事件广播约定

<a id="model-broadcasting-channel-conventions" name="model-broadcasting-channel-conventions"></a>
#### 频道约定

你可能已经注意到，上面模型示例中的 `broadcastOn` 方法并没有返回 `Channel` 实例，而是直接返回了 Eloquent 模型。如果你的模型的 `broadcastOn` 方法返回了一个 Eloquent 模型实例（或者该方法返回的数组中包含模型实例），Laravel 会自动使用模型的类名和主键标识符作为频道名称，为该模型实例化一个私有频道实例。

因此，`id` 为 `1` 的 `App\Models\User` 模型会被转换为名称为 `App.Models.User.1` 的 `Illuminate\Broadcasting\PrivateChannel` 实例。当然，除了从模型的 `broadcastOn` 方法返回 Eloquent 模型实例外，你还可以返回完整的 `Channel` 实例，以便对模型的频道名称进行完全控制：

```php
use Illuminate\Broadcasting\PrivateChannel;

/**
 * Get the channels that model events should broadcast on.
 *
 * @return array<int, \Illuminate\Broadcasting\Channel>
 */
public function broadcastOn(string $event): array
{
    return [
        new PrivateChannel('user.'.$this->id)
    ];
}
```

如果你计划从模型的 `broadcastOn` 方法显式返回一个频道实例，可以将 Eloquent 模型实例传递给频道的构造函数。这样做时，Laravel 会使用上面讨论的模型频道约定，将 Eloquent 模型转换为频道名称字符串：

```php
return [new Channel($this->user)];
```

如果你需要获取模型的频道名称，可以在任意模型实例上调用 `broadcastChannel` 方法。例如，对于 `id` 为 `1` 的 `App\Models\User` 模型，该方法会返回字符串 `App.Models.User.1`：

```php
$user->broadcastChannel();
```

<a id="model-broadcasting-event-conventions" name="model-broadcasting-event-conventions"></a>
#### 事件约定

由于模型广播事件并不与你应用 `App\Events` 目录中的“实际”事件相关联，因此它们会依据约定来分配名称和载荷（Payload）。Laravel 的约定是使用模型的类名（不包含命名空间）以及触发广播的模型事件名称来广播该事件。

例如，对 `App\Models\Post` 模型的更新会向客户端应用广播一个名为 `PostUpdated` 的事件，其载荷如下：

```json
{
    "model": {
        "id": 1,
        "title": "My first post"
        ...
    },
    ...
    "socket": "someSocketId"
}
```

删除 `App\Models\User` 模型则会广播一个名为 `UserDeleted` 的事件。

如果你愿意，也可以通过向模型添加 `broadcastAs` 和 `broadcastWith` 方法来自定义广播名称和载荷。这些方法会接收正在发生的模型事件 / 操作的名称，使你可以为每个模型操作自定义事件名称和载荷。如果 `broadcastAs` 方法返回 `null`，Laravel 在广播事件时将使用上文讨论的模型广播事件命名约定：

```php
/**
 * The model event's broadcast name.
 */
public function broadcastAs(string $event): string|null
{
    return match ($event) {
        'created' => 'post.created',
        default => null,
    };
}

/**
 * Get the data to broadcast for the model.
 *
 * @return array<string, mixed>
 */
public function broadcastWith(string $event): array
{
    return match ($event) {
        'created' => ['title' => $this->title],
        default => ['model' => $this],
    };
}
```

<a id="listening-for-model-broadcasts" name="listening-for-model-broadcasts"></a>
### 监听模型事件广播

一旦你向模型添加了 `BroadcastsEvents` Trait 并定义了模型的 `broadcastOn` 方法，就可以开始在客户端应用中监听广播的模型事件了。在开始之前，你可能希望先查阅关于[监听事件](#listening-for-events)的完整文档。

首先，使用 `private` 方法获取频道实例，然后调用 `listen` 方法监听指定事件。通常，传递给 `private` 方法的频道名称应符合 Laravel 的[模型事件广播约定](#model-broadcasting-conventions)。

获取频道实例后，你可以使用 `listen` 方法来监听特定事件。由于模型广播事件并不与你应用 `App\Events` 目录中的“实际”事件相关联，因此[事件名称](#model-broadcasting-event-conventions)必须以 `.` 作为前缀，以表明它不属于任何特定命名空间。每个模型广播事件都包含一个 `model` 属性，其中包含了模型所有可广播的属性：

```js
Echo.private(`App.Models.User.${this.user.id}`)
    .listen('.UserUpdated', (e) => {
        console.log(e.model);
    });
```

<a id="model-broadcasts-with-react-or-vue" name="model-broadcasts-with-react-or-vue"></a>
#### 使用 React、Vue 或 Svelte

如果你正在使用 React、Vue 或 Svelte，可以使用 Laravel Echo 内置的 `useEchoModel` 钩子轻松监听模型事件广播：

```js tab=React
import { useEchoModel } from "@laravel/echo-react";

useEchoModel("App.Models.User", userId, ["UserUpdated"], (e) => {
    console.log(e.model);
});
```

```vue tab=Vue
<script setup lang="ts">
import { useEchoModel } from "@laravel/echo-vue";

useEchoModel("App.Models.User", userId, ["UserUpdated"], (e) => {
    console.log(e.model);
});
</script>
```

```svelte tab=Svelte
<script>
import { useEchoModel } from "@laravel/echo-svelte";

useEchoModel("App.Models.User", userId, ["UserUpdated"], (e) => {
    console.log(e.model);
});
</script>
```

你还可以指定模型事件载荷数据的结构，从而提供更高的类型安全性和编辑便利性：

```ts
type User = {
    id: number;
    name: string;
    email: string;
};

useEchoModel<User, "App.Models.User">("App.Models.User", userId, ["UserUpdated"], (e) => {
    console.log(e.model.id);
    console.log(e.model.name);
});
```
<a id="client-events" name="client-events"></a>
## 客户端事件

> [!NOTE]
> 使用 [Pusher Channels](https://pusher.com/channels) 时，你必须在[应用控制台](https://dashboard.pusher.com/)的 "App Settings" 部分启用 "Client Events" 选项，才能发送客户端事件。

有时，你可能希望在不请求 Laravel 应用的情况下，直接向其他已连接的客户端广播事件。这对于“正在输入”通知等场景非常有用，例如当另一个用户正在某个页面上输入消息时，向应用中的其他用户发出提示。

要广播客户端事件，可以使用 Echo 的 `whisper` 方法：

```js tab=JavaScript
Echo.private(`chat.${roomId}`)
    .whisper('typing', {
        name: this.user.name
    });
```

```js tab=React
import { useEcho } from "@laravel/echo-react";

const { channel } = useEcho(`chat.${roomId}`, ['update'], (e) => {
    console.log('Chat event received:', e);
});

channel().whisper('typing', { name: user.name });
```

```vue tab=Vue
<script setup lang="ts">
import { useEcho } from "@laravel/echo-vue";

const { channel } = useEcho(`chat.${roomId}`, ['update'], (e) => {
    console.log('Chat event received:', e);
});

channel().whisper('typing', { name: user.name });
</script>
```

```svelte tab=Svelte
<script>
import { useEcho } from "@laravel/echo-svelte";

const { channel } = useEcho(`chat.${roomId}`, ['update'], (e) => {
    console.log('Chat event received:', e);
});

channel().whisper('typing', { name: user.name });
</script>
```

要监听客户端事件，可以使用 `listenForWhisper` 方法：

```js tab=JavaScript
Echo.private(`chat.${roomId}`)
    .listenForWhisper('typing', (e) => {
        console.log(e.name);
    });
```

```js tab=React
import { useEcho } from "@laravel/echo-react";

const { channel } = useEcho(`chat.${roomId}`, ['update'], (e) => {
    console.log('Chat event received:', e);
});

channel().listenForWhisper('typing', (e) => {
    console.log(e.name);
});
```

```vue tab=Vue
<script setup lang="ts">
import { useEcho } from "@laravel/echo-vue";

const { channel } = useEcho(`chat.${roomId}`, ['update'], (e) => {
    console.log('Chat event received:', e);
});

channel().listenForWhisper('typing', (e) => {
    console.log(e.name);
});
</script>
```

```svelte tab=Svelte
<script>
import { useEcho } from "@laravel/echo-svelte";

const { channel } = useEcho(`chat.${roomId}`, ['update'], (e) => {
    console.log('Chat event received:', e);
});

channel().listenForWhisper('typing', (e) => {
    console.log(e.name);
});
</script>
```

<a id="notifications" name="notifications"></a>
## 通知

通过将事件广播与[通知](/php/docs/13.x/notifications)相结合，你的 JavaScript 应用可以在新通知发生时立即接收，而无需刷新页面。在开始之前，请务必阅读关于使用[广播通知频道](/php/docs/13.x/notifications#broadcast-notifications)的文档。

一旦配置好通知以使用广播频道，你就可以使用 Echo 的 `notification` 方法来监听广播事件。请记住，频道名称应与接收通知的实体的类名相匹配：

```js tab=JavaScript
Echo.private(`App.Models.User.${userId}`)
    .notification((notification) => {
        console.log(notification.type);
    });
```

```js tab=React
import { useEchoModel } from "@laravel/echo-react";

const { channel } = useEchoModel('App.Models.User', userId);

channel().notification((notification) => {
    console.log(notification.type);
});
```

```vue tab=Vue
<script setup lang="ts">
import { useEchoModel } from "@laravel/echo-vue";

const { channel } = useEchoModel('App.Models.User', userId);

channel().notification((notification) => {
    console.log(notification.type);
});
</script>
```

```svelte tab=Svelte
<script>
import { useEchoModel } from "@laravel/echo-svelte";

const { channel } = useEchoModel('App.Models.User', userId);

channel().notification((notification) => {
    console.log(notification.type);
});
</script>
```

在此示例中，所有通过 `broadcast` 频道发送给 `App\Models\User` 实例的通知都将由该回调接收。应用的 `routes/channels.php` 文件中已经包含了 `App.Models.User.{id}` 频道的授权回调。

<a id="stop-listening-for-notifications" name="stop-listening-for-notifications"></a>
#### 停止监听通知

如果你希望在不[离开频道](#leaving-a-channel)的情况下停止监听通知，可以使用 `stopListeningForNotification` 方法：

```js
const callback = (notification) => {
    console.log(notification.type);
}

// Start listening...
Echo.private(`App.Models.User.${userId}`)
    .notification(callback);

// Stop listening (callback must be the same)...
Echo.private(`App.Models.User.${userId}`)
    .stopListeningForNotification(callback);
```
