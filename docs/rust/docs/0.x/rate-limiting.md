# 限流

- [简介](#introduction)
    - [缓存配置](#cache-configuration)
- [路由限流](#throttling-routes)
    - [请求的计数方式](#how-requests-are-counted)
    - [多重限制](#several-limits)
    - [所有客户端共用一个限制](#one-limit-for-every-client)
    - [为每个请求选择限制](#choosing-a-limit-for-each-request)
    - [响应](#responses)
- [限制自定义代码](#limiting-your-own-code)
    - [仅对部分尝试计数](#counting-only-some-attempts)
    - [在请求之外使用](#outside-a-request)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

限流可以让你限制某项操作在给定时间窗口内发生的频率。例如，你可以允许每位用户每分钟发送 60 条消息。一旦用户超出该限制，Laravel 就会以 `429 Too Many Requests` 响应拒绝后续请求。

限流还有助于保护你的应用免受暴力破解登录尝试的攻击、防止高流量的 API 客户端降低其他用户的性能体验，以及使后台任务保持在第三方 API 的配额范围内。

<a id="cache-configuration" name="cache-configuration"></a>
### 缓存配置

Laravel 会在你默认的[缓存存储](/rust/docs/0.x/cache)中跟踪限流尝试次数。内存、数据库和 Redis 存储均支持限流。由于内存存储仅限于单个进程并在重启时重置，因此请仅将其用于本地开发和测试。在生产环境中，请使用数据库或 Redis 存储，以便限流计数器在部署期间保持持久化，并在所有应用服务器之间共享。

<a id="throttling-routes" name="throttling-routes"></a>
## 路由限流

要限制客户端访问路由的频率，请在路由文件中附加 `Throttle` 中间件。例如，此路由允许每个客户端每分钟最多发送 60 条消息：

```rust
use laravel::http::middleware::Throttle;

pub fn routes(route: &mut Router) {
    route
        .post("/messages", messages::store)
        .middleware(Throttle::per_minute(60));
}
```

除了 `per_minute`，`Throttle` 还提供 `per_second`、`per_hour`、`per_day`，以及接受自定义时间跨度的 `per`，例如 `Throttle::per(100, 5.minutes())`。你也可以使用 `Throttle::new(limit)` 从 [`Limit`](#limiting-your-own-code) 构造一个 `Throttle`。

限制并不会在时间窗口结束时一次性全部重置。相反，Laravel 使用[令牌桶](https://en.wikipedia.org/wiki/Token_bucket)算法：客户端可以立即突发消耗其配额，随后容量会随时间推移稳定恢复。若限制为每分钟 60 个请求，在几秒内发送完 60 个请求的客户端大约在 1 秒后即可发起下一个请求，之后每秒可再发起一个请求。

由于 `Throttle` 是标准的[中间件](/rust/docs/0.x/middleware)，你可以将其应用于路由组或中间件栈。要对 API 中的每个路由进行限流，请在 `src/app.rs` 中将限流中间件追加到 `api` 中间件组：

```rust
.with_middleware(|middleware, _| {
    middleware.api(|api| {
        api.append(Throttle::per_minute(60));
    });
})
```

配置了相同限制的路由会为每个客户端共享一个计数器。例如，客户端向上述 `/messages` 发送 60 个请求后，其在任何其他配置了 `per_minute(60)` 限流的路由上的配额也已耗尽。要将某个路由隔离在独立的计数器下，请为限流器指定一个桶名称：

```rust
route
    .post("/uploads", uploads::store)
    .middleware(Throttle::per_minute(60).bucket("uploads"));
```

如果一个路由位于多个各自定义了限流器的路由组中，每个限流器都会对该请求进行评估。要将某个路由排除在继承的限流器之外（例如监控服务轮询的健康检查端点），请使用 [`without_middleware`](/rust/docs/0.x/middleware#excluding-middleware)：

```rust
route.get("/status", status::show).without_middleware::<Throttle>();
```

<a id="how-requests-are-counted" name="how-requests-are-counted"></a>
### 请求的计数方式

限流器会为每个客户端维护一个独立的计数器。对于已认证的用户，Laravel 会以用户 ID 作为计数器的键，因此他们在所有设备和 IP 地址上的请求共享同一份限制。对于访客，Laravel 会以由你的[可信代理](/rust/docs/0.x/middleware#trusting-proxies)解析出的 IP 地址作为计数器的键。

Laravel 会从会话或诸如 `ApiTokens` 守卫之类的[请求守卫](/rust/docs/0.x/authentication#request-guards)中解析已认证的用户。由于请求守卫是在 `Authenticate::via` 内部进行认证的，因此请将 `Throttle` 附加在其后面，以便限流器能够识别用户，而不是回退到按其 IP 地址计数：

```rust
use laravel::auth::Authenticate;

route
    .get("/api/me", users::me)
    .middleware(Authenticate::via::<ApiTokens>())
    .middleware(Throttle::per_minute(60));
```

<a id="several-limits" name="several-limits"></a>
### 多重限制

有时单一的时间窗口并不足够。例如，一个导出路由可能允许每分钟突发 10 次导出，同时将每日总使用量上限设为 100 次。使用 `and` 链式添加额外的限制；只有当请求满足所有限制时才会被放行：

```rust
use laravel::http::middleware::Throttle;
use laravel::rate_limit::Limit;

route
    .prefix("/exports")
    .middleware(Throttle::per_minute(10).and(Limit::per_day(100)))
    .group(|route| {
        // ...
    });
```

<a id="one-limit-for-every-client" name="one-limit-for-every-client"></a>
### 所有客户端共用一个限制

某些限制用于在全局而非按用户保护你的应用，例如限制所有流量下每分钟的总注册人数。调用 `global` 可在所有客户端之间共享同一个计数器，并为其分配一个桶名称，以免与其他全局限流器发生冲突：

```rust
route
    .post("/signups", signups::store)
    .middleware(Throttle::per_minute(1_000).bucket("signups").global());
```

<a id="choosing-a-limit-for-each-request" name="choosing-a-limit-for-each-request"></a>
### 为每个请求选择限制

当合适的限制取决于调用方时（例如为付费方案提供更高的 API 配额），请编写一个 [`#[middleware]` 函数](/rust/docs/0.x/middleware#defining-middleware)，动态构造 `Throttle` 并委托给其 `handle` 方法。

例如，假设每个 `User` 都属于一个 `Team`，且该团队的方案设置了 `api_requests_per_minute`。此中间件调用 `by` 来在已登录用户所在团队的所有成员之间共享按团队计算的限制，并为访客回退到较低的按 IP 限制：

```rust
use laravel::auth::Auth;
use laravel::http::middleware::Throttle;
use laravel::http::{Middleware, Next, middleware};
use laravel::prelude::*;

use crate::models::{Team, User};

#[middleware]
pub async fn throttle_api(
    auth: Auth<User>,
    request: Request,
    next: Next,
) -> laravel::Result<Response> {
    match auth.user().await? {
        Some(user) => {
            let team = Team::find_or_fail(user.team_id).await?;

            Throttle::per_minute(team.api_requests_per_minute)
                .by(format!("team:{}", team.id))
                .handle(request, next)
                .await
        }
        None => {
            Throttle::per_minute(10)
                .handle(request, next)
                .await
        }
    }
}
```

`bucket` 用于命名被计数的功能或路由组，`by` 用于指定计数器跟踪的对象以替代已认证用户或 IP 地址，而 `global` 则在所有客户端之间共享同一个计数器。你可以组合使用 `bucket` 和 `by`，为同一键的不同功能维护独立计数器，或在团队方案限制变更时延续其已用配额。

然后，将 `throttle_api` 附加到你的路由或路由组：

```rust
use laravel::routing::Router;

use crate::http::middleware::throttle_api;
use crate::http::handlers::projects;

pub fn routes(route: &mut Router) {
    route
        .prefix("/api")
        .middleware(throttle_api)
        .group(|route| {
            route.get("/projects", projects::index);
            route.post("/projects", projects::store);
        });
}
```

<a id="responses" name="responses"></a>
### 响应

Laravel 会在限流路由返回的每个响应中包含两个请求头，用于指示配置的限制和剩余尝试次数：

```text
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 42
```

超出限制的请求永远不会到达你的处理器。相反，Laravel 会返回 `429 Too Many Requests` 响应，并附带 `Retry-After` 请求头，指示客户端在重试前应等待多少秒。

由于 `429` 响应是由 `TooManyAttempts` [错误](/rust/docs/0.x/errors)生成的，Laravel 会为 API 请求渲染 JSON，为浏览器请求渲染错误页面。要渲染自定义响应（例如显示剩余等待时间的 Inertia 页面），请在 `src/app.rs` 中为 `TooManyAttempts` 注册一个渲染器。Laravel 仍会自动附加限流请求头：

```rust
use laravel::inertia::props;
use laravel::rate_limit::TooManyAttempts;

.with_errors(|errors, _| {
    errors.render(|error: &TooManyAttempts, request, status| {
        let seconds = error.retry_after().as_secs().max(1);

        Some(
            request
                .inertia()?
                .render("Errors/TooManyAttempts", props! { seconds => seconds })
                .with_status(status),
        )
    });
})
```

<a id="limiting-your-own-code" name="limiting-your-own-code"></a>
## 限制自定义代码

并非所有限流都属于整个路由。你可能希望在更宽泛的处理器内部限制用户每分钟最多发送 5 条消息，或者在后台任务中限制对第三方 API 的调用。对于这些情况，可以直接调用 `laravel::rate_limit` 中的函数。每个函数都接受一个用于标识限流对象的键字符串，例如 `messages:` 后跟用户 ID。由于每个键跟踪一个计数器，如果要对同一操作强制执行多个时间窗口限制，请使用不同的键。

`attempt` 会记录一次尝试并检查其是否在限制范围内。它返回一个嵌套结果：外层 `Result` 报告缓存错误，而内层 `Result` 在允许时返回 `Ok(Quota)`，在被限流时返回 `Err(TooManyAttempts)`。在处理器中，`??` 会同时解包两者，从而使被限流的调用产生与 `Throttle` 相同的 `429` 响应：

```rust
use laravel::prelude::*;
use laravel::rate_limit::{self, Limit};

pub async fn store(user: Authenticated<User>) -> laravel::Result<Redirect> {
    rate_limit::attempt(&format!("messages:{}", user.id), Limit::per_minute(5)).await??;

    // Send the message...

    Ok(Redirect::back())
}
```

<a id="counting-only-some-attempts" name="counting-only-some-attempts"></a>
### 仅对部分尝试计数

有时只应将失败的尝试计入限制。例如，在登录表单上，你希望限制连续输错密码的次数，而不把成功登录计算在内。此时可调用 `check` 在不递增计数器的情况下检查剩余容量，仅在尝试失败时调用 `hit`，并在成功时调用 `clear` 重置计数器。

以下登录处理器允许每个电子邮箱和 IP 地址每分钟最多失败 5 次，并在用户登录后清除计数器：

```rust
use laravel::auth::Auth;
use laravel::hash::Password;
use laravel::prelude::*;
use laravel::rate_limit::{self, Limit};
use laravel::validation::ValidRequest;

#[laravel::input]
#[validate(anyone)]
pub struct Login {
    #[validate(required, email)]
    email: String,
    #[validate(required)]
    password: Password,
}

pub async fn login(auth: Auth<User>, login: ValidRequest<Login>) -> laravel::Result<Redirect> {
    let limit = Limit::per_minute(5);

    let key = format!("login:{}|{}", login.email.to_lowercase(), login.request().ip());

    rate_limit::check(&key, limit).await??;

    if let Err(error) = auth.attempt(&login.email, &login.password).await {
        rate_limit::hit(&key, limit).await?;
        return Err(error);
    }

    rate_limit::clear(&key).await?;

    Ok(Redirect::intended(dashboard::show, ()))
}
```

该处理器提取 [`ValidRequest`](/rust/docs/0.x/validation#reading-the-request-with-the-input) 而非 `Valid`，以便同时访问经过验证的 `Login` 字段以及底层请求上的客户端 IP 地址。

<a id="outside-a-request" name="outside-a-request"></a>
### 在请求之外使用

在[队列任务](/rust/docs/0.x/queues)中，使用 `??` 传播 `TooManyAttempts` 会自动将任务释放回队列，直到限流允许其运行为止，而不会使任务失败。例如，此任务会控制在邮件服务商每秒 14 次发送的限制范围内：

```rust
use laravel::prelude::*;
use laravel::queue::{Queueable, job};
use laravel::rate_limit::{self, Limit};

#[derive(Queueable)]
pub struct SendNewsletter {
    pub user_id: i64,
}

#[job(retry_for = 1.hours())]
impl SendNewsletter {
    async fn handle(self) -> laravel::Result<()> {
        rate_limit::attempt("newsletter", Limit::per_second(14)).await??;

        // Send the newsletter...

        Ok(())
    }
}
```

由于受限流的任务在真正运行前可能会被多次释放，请配置 `retry_for` 而不是固定的 `tries` 次数。如果下一个可用时间槽超出了任务的 `retry_for` 窗口，Laravel 会立即以 `TooManyAttempts` 使任务失败，而不是让其继续等待。若要在允许释放的同时限制真正的失败次数，请按照[限制错误次数](/rust/docs/0.x/queues#limiting-errors)中的说明配置 `max_errors`。

如果你希望在任务触发限流时执行自定义行为（例如删除该任务），请对内层结果进行匹配，而不是使用 `??`：

```rust
use laravel::queue::Attempt;

async fn handle(self, attempt: &Attempt) -> laravel::Result<()> {
    match rate_limit::attempt("newsletter", Limit::per_second(14)).await? {
        Ok(_) => {
            // Send the newsletter...
        }
        Err(_) => attempt.delete(),
    }

    Ok(())
}
```

<a id="testing" name="testing"></a>
## 测试

每个测试都会在隔离的应用和内存缓存中运行，因此限流计数器绝不会在测试之间泄漏。要验证限制是否随时间推移恢复，请使用[时间旅行](/rust/docs/0.x/testing#time-travel)而不是休眠等待：

```rust
use laravel::rate_limit::TooManyAttempts;
use laravel::testing::prelude::*;

#[laravel::test]
async fn messages_are_throttled(app: Application) {
    for _ in 0..60 {
        app.post("/messages").await.assert_ok();
    }

    app.post("/messages")
        .await
        .assert_status(429)
        .assert_header("x-ratelimit-remaining", "0")
        .assert_error::<TooManyAttempts>();

    app.travel(2.minutes());

    app.post("/messages").await.assert_ok();
}
```

测试请求默认来自 `127.0.0.1`。使用 `with_ip` 可模拟多个访客客户端，或使用 `acting_as` 来测试按用户限制的情况：

```rust
app.post("/messages").with_ip([203, 0, 113, 7]).await.assert_ok();

app.post("/messages").acting_as(&user).await.assert_ok();
```
