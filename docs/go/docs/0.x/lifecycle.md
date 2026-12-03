# 请求生命周期

- [简介](#introduction)
- [启动](#starting-up)
    - [创建应用](#creating-the-application)
    - [运行命令](#running-a-command)
- [处理请求](#handling-a-request)
    - [内核](#the-kernel)
    - [全局中间件与路由](#global-middleware-and-routing)
    - [路由](#the-route)
    - [发送响应](#sending-the-response)
- [关闭](#shutting-down)
- [启动代码的编写位置](#where-your-startup-code-goes)

<a id="introduction" name="introduction"></a>
## 简介

当你了解一个工具的工作原理时，使用起来就会更有把握。本指南将带你从宏观上了解 Laravel 应用的运作方式：它是如何启动的、请求在到达你的处理器之前会经历什么，以及响应是如何返回到浏览器的。在此过程中，你还将了解在哪里构建服务、添加中间件以及处理错误。如果其中有些术语对你来说比较陌生，也不用担心——每个术语都链接到了对应的专题指南，起步阶段只需对整体流程有一个大致认识即可。

<a id="starting-up" name="starting-up"></a>
## 启动

<a id="creating-the-application" name="creating-the-application"></a>
### 创建应用

你在 `bootstrap/app.go` 中描述你的应用，其中的 `Options` 函数会返回一个 `laravel.Options` 值。这些选项列出了你的路由、中间件、数据库迁移、命令及其他设置，但此时尚未运行任何代码。`main.go` 中的 `main` 函数会将它们传递给 `laravel.Run`：

```go
func main() {
	laravel.Run(bootstrap.Options())
}
```

你的测试也会通过 `tests/tests.go` 中的 `tests.New` 函数，基于相同的选项构建同样的应用。

无论你的应用是在处理请求还是运行测试，Laravel 都会按以下顺序进行组装：

1. **加载配置。** Laravel 会定位应用的根目录，从环境变量和 `.env` 文件中读取你的[配置](/go/docs/0.x/configuration)，如果你定义了 [`Configure`](/go/docs/0.x/configuration#changing-laravels-configuration) 函数，还会运行它来配置环境变量不便表达的设置（例如第二个数据库）。
2. **注册扩展包。** 你的每个[扩展包](/go/docs/0.x/packages)都会读取最终的配置，并添加各自的路由、中间件、视图、数据库迁移和命令。
3. **注册应用自身组件。** 如果你在 `bootstrap/app.go` 中提供了 `Register` 函数，Laravel 会在扩展包之后调用它，以便你使用 `app.Env()` 添加自定义的存储驱动、邮件发送器、队列连接或 OAuth 提供者。接着，Laravel 会构建其[默认中间件](/go/docs/0.x/middleware#laravels-default-middleware)，允许扩展包修改中间件列表，然后再将列表传递给你的 `Middleware` 函数，从而确保你的修改最后生效。位于 `routes/` 目录下的路由文件会在扩展包的路由之后加载运行。Laravel 还会准备好配置中定义的[数据库](/go/docs/0.x/database)、缓存、Session 和队列，不过直到执行第一条查询时才会真正连接到数据库。
4. **Laravel 检查构建结果。** 诸如无效的环境变量或两个路由响应同一个请求之类的错误会导致应用停止启动。Laravel 会一次性列出所有问题，随后 `laravel.Run` 会在应用接收任何请求之前打印这些错误并退出。

最后，Laravel 会调用 `services.New`，用于构建应用自身的[服务](/go/docs/0.x/services)（例如用于调用外部 API 的客户端）。这些服务只会构建一次，此后的每个请求、任务和命令都会共享它们。

Laravel 不会将任何应用状态保存在全局变量中。相反，它会将应用放入每次运行的请求、任务和命令的[上下文（Context）](/go/docs/0.x/context)中。正因如此，你的每个测试都可以构建各自独立的应用实例（拥有独立的路由、Session 和配置），并与其他测试并行运行。

<a id="running-a-command" name="running-a-command"></a>
### 运行命令

应用构建完成后，`laravel.Run` 会将应用的日志记录器设为默认的 `slog` 日志记录器，并将 `.env` 文件中的变量复制到当前进程的环境变量中，这样自行读取环境变量的第三方库也能获取到它们。随后，它会从命令行读取命令名称。

如果未指定命令名称，`laravel.Run` 会运行 `serve`，默认在 `127.0.0.1:8000` 上提供应用服务。当你指定一个[控制台命令](/go/docs/0.x/console)（例如 `laravel route:list` 或应用自定义的命令）时，`laravel.Run` 会改为使用相同的配置、数据库和服务来运行该命令。

<a id="handling-a-request" name="handling-a-request"></a>
## 处理请求

<a id="the-kernel" name="the-kernel"></a>
### 内核

每个请求都会首先进入 Laravel 的 HTTP 内核。Go 的 HTTP 服务器会使用标准的 `*http.Request` 调用你的应用，而内核会将其封装为一个 [`web.Request`](/go/docs/0.x/requests)。只有当请求经由[受信任的代理](/go/docs/0.x/middleware#trusting-proxies)传入时，内核才会从 `X-Forwarded-*` 请求头中读取访客地址和协议方案。它还会为请求分配一个用于日志记录的[请求 ID](/go/docs/0.x/logging#request-ids)，并去掉路径末尾的斜杠，使 `/users/` 能够匹配到 `/users` 的路由。此外，它还会将应用放入请求的[上下文（Context）](/go/docs/0.x/context#where-each-context-comes-from)中，从而让你传入 `r` 的代码可以访问配置、数据库和服务。

如果你的应用定义了[健康检查路由](/go/docs/0.x/routing#the-health-route)（例如 `/up`），内核会在此阶段、在任何中间件运行之前直接响应它。

<a id="global-middleware-and-routing" name="global-middleware-and-routing"></a>
### 全局中间件与路由

接下来，请求会穿过全局[中间件](/go/docs/0.x/middleware)，这些中间件会在每个请求上运行。它们负责添加安全响应头、拒绝应用未托管的主机请求、响应 CORS 请求以及修剪表单输入中的字符串空白。它们在路由匹配之前运行，因此[请求方法伪造](/go/docs/0.x/routing#form-method-spoofing)可以将 HTML 表单的 `POST` 请求转换为路由所需的 `PUT` 或 `DELETE` 请求。

随后，路由器会查找与请求匹配的路由。如果存在匹配路径的路由，但其中没有路由接受当前请求的 HTTP 方法，则会返回 `405` 响应。如果没有任何路由匹配，Laravel 会尝试从 `public/` 目录提供对应的静态文件。如果也没有匹配的文件，则由你的[回退路由](/go/docs/0.x/routing#fallback-routes)处理该请求，或者返回 `404` 响应。

<a id="the-route" name="the-route"></a>
### 路由

一旦 Laravel 确定了目标路由，该路由的[超时计时](/go/docs/0.x/routing#timeouts)便会开始，随后请求依次通过路由的中间件和处理器：

1. **路由文件所属的中间件组。** `routes/web.go` 中的路由会运行 `web` [中间件组](/go/docs/0.x/middleware#laravels-default-middleware)中的中间件，用于解密 Cookie、启动 Session 以及校验 CSRF 令牌。你的应用还会在 `bootstrap/app.go` 中向 `web` 组添加 Session 认证和 Inertia 中间件。而 `routes/api.go` 中的路由则运行 `api` 中间件组，在你手动添加之前，该组默认不包含任何中间件，因此 API 路由不会启用 Session 或 Cookie。
2. **路由自身的中间件。** 这些是[你分配给](/go/docs/0.x/middleware#assigning-middleware-to-routes)该路由或其所在路由组的中间件，例如 `auth.Authenticate`。
3. **处理器。** Laravel 会先读取请求体，因此格式错误或[体积过大](/go/docs/0.x/routing#request-limits)的请求体会在你的代码接触到之前直接失败。随后，你的[处理器](/go/docs/0.x/handlers)执行业务逻辑并返回一个 `*web.Response`。

<a id="sending-the-response" name="sending-the-response"></a>
### 发送响应

响应会按相反的顺序依次穿过路由中间件返回，以便每个中间件都能检查或修改响应的状态码、响应头和 Cookie。当处理器返回 `web.Fail(err)` 或发生 panic 时，Laravel 会先将[错误渲染](/go/docs/0.x/errors)为响应。之后路由中间件看到的仍然是一个普通响应（例如 `404` 或 `500` 页面），就像处理器正常执行成功时一样。

如果发生失败或 panic 的是中间件，Laravel 同样会将其转换为错误响应。单个请求的失败永远不会导致整个服务器崩溃。

一旦最外层的中间件返回，内核便会写入响应。此时 Session 已经保存完毕，因此[流式响应](/go/docs/0.x/responses#streamed-responses)或文件传输只会在那之后才开始发送。最后，内核会运行处理器通过 [`r.OnFinish`](/go/docs/0.x/context#running-work-after-the-response) 注册的函数，并记录该请求的状态码和耗时。

<a id="shutting-down" name="shutting-down"></a>
## 关闭

当服务器收到 `SIGTERM` 信号或你按下 Ctrl+C 时，它会停止接收新连接，关闭已打开的[事件流](/go/docs/0.x/responses#event-streams)，并最多等待 `SERVER_SHUTDOWN_TIMEOUT`（默认为 20 秒），让正在处理的请求、[定时任务（tick）](/go/docs/0.x/tasks#ticks)以及[后台任务](/go/docs/0.x/context#background-work)完成执行，然后再运行标记为 `RunOnShutdown` 的定时任务。如需了解更多信息，请参阅部署指南中的[优雅停止](/go/docs/0.x/deployment#stopping-gracefully)一节。

<a id="where-your-startup-code-goes" name="where-your-startup-code-goes"></a>
## 启动代码的编写位置

扩展包通过自身的 `Register` 方法参与上述各个步骤，用于添加各自的路由、中间件、服务和命令，并且可以在应用启动时[检查自身配置](/go/docs/0.x/packages#checks-at-startup)。你的应用不需要单独编写一个扩展包，因为 `bootstrap/app.go` 中的选项已经提供了相同的钩子（例如 `Configure`、`Register`、`Middleware` 和 `Services`），且 Laravel 始终会在所有扩展包之后应用它们。请将应用自身的启动代码放在那里。

如果你编写了一个希望发布并与社区分享的 Laravel 扩展包，则需要实现 `Register` 方法，以从环境变量中读取扩展包的设置、添加路由、中间件和命令，以及完成应用在 `bootstrap/app.go` 中所做的其他初始化工作。[扩展包开发指南](/go/docs/0.x/packages)详细介绍了具体做法。
