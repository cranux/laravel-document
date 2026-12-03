# 请求生命周期

- [简介](#introduction)
- [生命周期概览](#lifecycle-overview)
    - [第一步](#first-steps)
    - [HTTP / 控制台内核](#http-console-kernels)
    - [服务提供者](#service-providers)
    - [路由](#routing)
    - [收尾阶段](#finishing-up)
- [聚焦服务提供者](#focus-on-service-providers)

<a id="introduction" name="introduction"></a>
## 简介

在“现实世界”中使用任何工具时，如果你了解它的工作原理，就会用得更加自信。应用开发也是如此。当你理解了开发工具是如何运转的，使用起来就会更加得心应手、充满信心。

本文档的目标是为你提供一个清晰且高屋建瓴的概览，介绍 Laravel 框架是如何工作的。通过对整个框架有更深入的了解，一切都会显得不再那么“神奇”，你在构建应用程序时也会更有信心。如果你一时无法理解所有术语，也不必灰心！只需先对整体流程有一个基本概念，随着你继续探索文档的其他章节，你的知识储备自然会不断增长。

<a id="lifecycle-overview" name="lifecycle-overview"></a>
## 生命周期概览

<a id="first-steps" name="first-steps"></a>
### 第一步

所有进入 Laravel 应用程序的请求入口都是 `public/index.php` 文件。你的 Web 服务器（Apache / Nginx）配置会将所有请求导向该文件。`index.php` 文件本身并没有包含太多代码，而是作为加载框架其余部分的起点。

`index.php` 文件会加载 Composer 生成的自动加载器定义，然后从 `bootstrap/app.php` 中获取 Laravel 应用程序实例。Laravel 自身执行的第一个操作就是创建应用程序 / [服务容器](/php/docs/13.x/container) 实例。

<a id="http-console-kernels" name="http-console-kernels"></a>
### HTTP / 控制台内核

接下来，根据进入应用程序的请求类型，传入的请求会通过应用程序实例的 `handleRequest` 或 `handleCommand` 方法，被发送到 HTTP 内核或控制台内核。这两个内核是所有请求流经的核心枢纽。现在，我们先聚焦于 HTTP 内核，它是 `Illuminate\Foundation\Http\Kernel` 的一个实例。

HTTP 内核定义了一个 `bootstrappers` 数组，这些引导程序会在请求执行前运行。它们负责配置错误处理、配置日志记录、[检测应用环境](/php/docs/13.x/configuration#environment-configuration)，以及执行在实际处理请求之前需要完成的其他任务。通常，这些类负责处理 Laravel 的内部配置，你无需为此操心。

HTTP 内核还负责将请求通过应用程序的中间件栈传递。这些中间件负责读写 [HTTP 会话](/php/docs/13.x/session)、判断应用程序是否处于维护模式、[验证 CSRF 令牌](/php/docs/13.x/csrf) 等。我们稍后会详细讨论这些内容。

HTTP 内核的 `handle` 方法签名非常简单：它接收一个 `Request` 并返回一个 `Response`。你可以把内核想象成一个代表整个应用程序的大黑盒：向它输入 HTTP 请求，它就会返回 HTTP 响应。

<a id="service-providers" name="service-providers"></a>
### 服务提供者

内核引导过程中最重要的操作之一就是为应用程序加载[服务提供者](/php/docs/13.x/providers)。服务提供者负责引导框架的各个核心组件，例如数据库、队列、验证和路由组件。

Laravel 会遍历这个提供者列表并逐一实例化它们。在实例化所有提供者之后，会先调用每个提供者的 `register` 方法；等所有提供者都注册完成后，再依次调用每个提供者的 `boot` 方法。这样做是为了确保服务提供者在执行其 `boot` 方法时，所依赖的每一项容器绑定都已经注册并可用。

实际上，Laravel 提供的每一项主要功能都是由服务提供者引导和配置的。正因如此，服务提供者是整个 Laravel 引导过程中最重要的一环。

虽然框架内部使用了数十个服务提供者，但你也可以创建自己的服务提供者。你可以在 `bootstrap/providers.php` 文件中找到应用程序当前使用的用户自定义或第三方服务提供者列表。

<a id="routing" name="routing"></a>
### 路由

一旦应用程序完成引导且所有服务提供者都已注册，`Request` 就会被移交给路由器进行分发。路由器会将请求分发到对应的路由或控制器，并运行所有特定于该路由的中间件。

中间件提供了一种便捷的机制，用于过滤或检查进入应用程序的 HTTP 请求。例如，Laravel 内置了一个用于验证用户是否已认证的中间件。如果用户未认证，该中间件会将用户重定向到登录页面；而如果用户已认证，中间件则允许请求继续进入应用程序内部。有些中间件会被分配给应用程序中的所有路由（例如 `PreventRequestsDuringMaintenance`），而另一些则只分配给特定路由或路由组。你可以阅读完整的[中间件文档](/php/docs/13.x/middleware)来了解更多细节。

如果请求通过了所匹配路由分配的所有中间件，就会执行相应的路由或控制器方法，随后该方法返回的响应会沿着该路由的中间件链逐层返回。

<a id="finishing-up" name="finishing-up"></a>
### 收尾阶段

一旦路由或控制器方法返回了响应，该响应就会沿着路由的中间件向外回传，从而让应用程序有机会修改或检查即将发出的响应。

最后，当响应通过中间件回传完毕后，HTTP 内核的 `handle` 方法会将响应对象返回给应用程序实例的 `handleRequest` 方法，该方法随后在返回的响应上调用 `send` 方法。`send` 方法将响应内容发送到用户的 Web 浏览器。至此，我们就完成了整个 Laravel 请求生命周期的旅程！

<a id="focus-on-service-providers" name="focus-on-service-providers"></a>
## 聚焦服务提供者

服务提供者确实是引导 Laravel 应用程序的关键所在。创建应用程序实例、注册服务提供者，然后将请求交给完成引导的应用程序——就是这么简单！

扎实理解 Laravel 应用程序是如何通过服务提供者构建和引导的，将会非常有价值。应用程序中用户自定义的服务提供者存放在 `app/Providers` 目录中。

默认情况下，`AppServiceProvider` 几乎是空的。这个提供者非常适合用来添加你自己的应用程序引导逻辑和服务容器绑定。对于大型应用程序，你可能会希望创建多个服务提供者，分别针对应用程序所使用的特定服务进行更细粒度的引导。
