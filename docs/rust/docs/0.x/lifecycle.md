# 请求生命周期

- [简介](#introduction)
- [启动流程](#starting-up)
    - [创建应用](#creating-the-application)
    - [引导启动](#booting)
- [处理请求](#handling-a-request)
    - [内核](#the-kernel)
    - [全局中间件与路由](#global-middleware-and-routing)
    - [路由](#the-route)
    - [发送响应](#sending-the-response)
- [启动代码应放在何处](#focus-on-service-providers)

<a id="introduction" name="introduction"></a>
## 简介

当你理解一个工具的工作原理时，使用起来就会更有把握。本指南将带你从宏观上了解 Laravel 应用的运行机制：它是如何启动的、请求在到达处理器之前经历了什么，以及响应如何返回给浏览器。在此过程中，你还将看到在哪里注册服务、添加中间件以及处理错误。如果其中有些术语对你来说比较陌生，也不用担心——每个术语都链接到了对应的详细指南，入门时只需要对整体流程有一个大致认识就足够了。

<a id="starting-up" name="starting-up"></a>
## 启动流程

<a id="creating-the-application" name="creating-the-application"></a>
### 创建应用

你在 `src/app.rs` 中描述你的应用，其中的 `configure` 函数会调用 `Application::configure()`。该构建器会收集你的服务提供者、路由、中间件和其他设置，但此时尚未运行任何逻辑。`src/main.rs` 中的 `main` 函数会在该构建器上调用 `run`：

```rust
use std::process::ExitCode;

fn main() -> ExitCode {
    app::configure().run()
}
```

你的测试则通过 `src/testing.rs` 中的 `app::testing::create` 来构建同一个应用。

无论你的应用是在处理请求还是运行测试，Laravel 都会按以下顺序完成组装：

1. **配置。** Laravel 会读取环境变量和 `.env` 文件。[服务提供者](/rust/docs/0.x/packages#service-providers)会先设置各自扩展包的默认值，随后执行你的[配置文件](/rust/docs/0.x/configuration#config-files)，从而使你的配置值覆盖扩展包的默认值。
2. **服务提供者注册。** 每个扩展包的服务提供者会注册其服务，并添加其路由、中间件、命令和其他定义。
3. **应用注册。** Laravel 会查找你的 [`#[singleton]` 和 `#[bind]` 服务](/rust/docs/0.x/container#service-functions)、监听器以及命令。接着，在所有服务提供者之后，运行 `src/app.rs` 中的 `with_services`、`with_routing`、`with_middleware` 以及其他回调。
4. **Laravel 检查结果。** 若存在无效的环境变量、两个相互冲突的路由，或为不存在的命令安排了定时任务等错误，应用就会停止启动。

<a id="booting" name="booting"></a>
### 引导启动

接下来，应用会进行引导启动。每个服务提供者的 `boot` 方法会依次执行，随后运行 `src/app.rs` 中的 `booted` 回调。应用只会在处理第一个请求或运行第一个命令之前引导启动一次，之后的每一个请求和命令都会共享其[服务](/rust/docs/0.x/container#services-are-shared)。如果某个引导钩子返回了错误，应用会在处理任何请求或命令之前停止运行。

引导启动阶段并不会立即构建你的服务。Laravel 会在某个地方第一次请求某项服务时（例如处理器的 `Inject<T>` 参数）才构建该服务，并从那时起一直共享它。

应用引导启动完成后，`run` 会启动服务，默认监听在 `127.0.0.1:8000`。当你指定了一个[控制台命令](/rust/docs/0.x/console)（例如 `laravel route:list`）时，`run` 会改用相同的配置和服务来执行该命令。

<a id="handling-a-request" name="handling-a-request"></a>
## 处理请求

<a id="the-kernel" name="the-kernel"></a>
### 内核

每个请求首先都会进入 Laravel 的 HTTP 内核。对服务器而言，内核就代表你的整个应用：它接收请求并返回响应。除非请求来自[受信任的代理](/rust/docs/0.x/middleware#trusting-proxies)，否则内核会移除转发头。它会为请求分配用于日志记录的[请求 ID](/rust/docs/0.x/logging#request-ids) 以及[上下文（Context）](/rust/docs/0.x/context)，`laravel::config()` 和 `laravel::url::route` 等辅助函数都会读取该上下文。

<a id="global-middleware-and-routing" name="global-middleware-and-routing"></a>
### 全局中间件与路由

接着，请求会经过全局[中间件](/rust/docs/0.x/middleware)，它们会在每个请求上运行。这些中间件会拒绝应用不提供服务的主机名、响应 CORS 请求，并修剪表单输入中的字符串首尾空白。它们在路由匹配之前运行，因此[请求方法伪造](/rust/docs/0.x/routing#form-method-spoofing)可以将 HTML 表单的 `POST` 请求转换为路由所需的 `PUT` 或 `DELETE` 请求。

随后，路由器会查找与请求匹配的路由。如果没有任何路由匹配，Laravel 会尝试从 `public/` 目录中提供对应的静态文件；如果也没有匹配的文件，则交由你的回退路由处理该请求，或者直接返回 `404` 响应。

<a id="the-route" name="the-route"></a>
### 路由

匹配到的路由会先运行其中间件，然后再执行其处理器：

1. **路由文件所属的中间件组。** `src/routes/web.rs` 中的路由会运行 `web` [中间件组](/rust/docs/0.x/middleware#laravels-default-middleware)中的中间件，负责解密 Cookie、启动会话并校验 CSRF 令牌。你的应用还会向 `web` 组添加 `HandleInertiaRequests`，用于与 Inertia 页面共享数据。而 `src/routes/api.rs` 中的路由则运行 `api` 中间件组；在你手动添加中间件之前，该组不包含任何中间件，因此 API 路由默认没有会话或 Cookie。
2. **路由自身的中间件。** 这些是[你分配](/rust/docs/0.x/middleware#assigning-middleware-to-routes)给该路由或包含它的路由组的中间件，例如 `Authenticate`。
3. **处理器。** 它执行你的应用业务逻辑并返回一个响应。

<a id="sending-the-response" name="sending-the-response"></a>
### 发送响应

响应会按相反顺序沿路由中间件层层返回，使每个中间件都可以检查或修改它。当处理器返回错误或发生 panic 时，Laravel 会先将[错误渲染](/rust/docs/0.x/errors)为响应；之后路由的中间件看到的就会是一个普通响应（例如 `404` 或 `500` 页面），与处理器正常成功时没有区别。

如果出错或发生 panic 的是中间件本身，内核同样会将其转换为错误响应。单个失败的请求绝不会拖垮整个服务器。最后，内核会记录请求的状态码与耗时，并将响应发送出去。

<a id="focus-on-service-providers" name="focus-on-service-providers"></a>
## 启动代码应放在何处

扩展包通过服务提供者参与上述每一步流程——添加各自的服务、路由、中间件和命令，并在应用引导启动时校验其配置。你的应用自身并不需要单独的服务提供者，因为 `src/app.rs` 已经提供了相同的钩子（例如 `with_services` 和 `booted`），并且它们总会在所有扩展包的服务提供者之后运行。请将你应用自身的启动代码放在这里。

如果你编写了一个想要发布并与社区分享的 Laravel Rust 扩展包，你将使用服务提供者来设置它的默认配置、添加路由、中间件和命令，以及完成应用在 `src/app.rs` 中所做的其他任何工作。[扩展包开发指南](/rust/docs/0.x/packages#service-providers)展示了具体做法，并列出了每个构建器方法及其在 `src/app.rs` 中对应的配置项。
