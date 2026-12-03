# HTTP 客户端

- [简介](#introduction)
- [发起请求](#making-requests)
    - [响应](#responses)
    - [请求数据](#request-data)
    - [附加文件](#attaching-files)
    - [请求头](#headers)
    - [身份认证](#authentication)
    - [基础 URL 与可复用请求](#base-urls-and-reusable-requests)
    - [URL 参数](#url-parameters)
    - [超时](#timeouts)
    - [重试](#retries)
    - [错误处理](#error-handling)
- [并发请求](#concurrent-requests)
- [流式响应](#streaming-responses)
    - [服务器发送事件](#server-sent-events)
- [配置客户端](#configuring-the-client)
    - [传输选项](#transport-options)
    - [专用客户端](#dedicated-clients)
- [日志记录](#logging)
- [测试](#testing)
    - [模拟响应](#faking-responses)
    - [响应序列](#response-sequences)
    - [模拟回调](#fake-callbacks)
    - [模拟流式响应](#faking-streamed-responses)
    - [检查请求](#inspecting-requests)
    - [意外请求](#stray-requests)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 基于 [reqwest](https://docs.rs/reqwest) 提供了富有表现力的 HTTP 客户端，用于向外部 API 和 Web 服务发起出站请求。它内置了合理的超时设置、可配置的重试机制和一流的错误处理，并支持在测试中模拟出站响应，从而让你的测试套件完全无需访问真实网络。

所有客户端函数和类型均位于 `laravel::http::client` 模块中。

<a id="making-requests" name="making-requests"></a>
## 发起请求

使用 `get`、`post`、`put`、`patch`、`delete` 或 `head` 开始构建请求，链式调用所需选项，然后等待（await）其完成：

```rust
use laravel::http::client;

let response = client::get("https://example.com/users").await?;
```

`await` 会发送请求并读取完整的响应体。像 `404` 或 `500` 这样的 HTTP 错误状态码仍会返回 `Ok(response)`；仅当请求无法发送或超时时，`?` 才会返回错误。若要自动将非 2xx 状态码转换为错误，请参阅[错误处理](#error-handling)。

你可以在处理器、控制台命令、队列任务和监听器中发送请求。在你自己生成的任务中，请使用 [`laravel::task::spawn`](/rust/docs/0.x/tasks#spawned-tasks) 而不是 `tokio::spawn`，以便该任务继承应用的 HTTP 客户端上下文（Context）。

<a id="responses" name="responses"></a>
### 响应

`Response` 提供了以下方法用于检查服务端返回的结果：

| 方法 | 返回值 |
| --- | --- |
| `status()` | `StatusCode`，可直接与整数进行比较（`response.status() == 404`）。 |
| `successful()` | 状态码为 2xx 时返回 `true`。 |
| `redirect()` | 状态码为 3xx 时返回 `true`。 |
| `failed()` | 状态码为 4xx 或 5xx 时返回 `true`。 |
| `client_error()`, `server_error()` | 分别在状态码为 4xx 或 5xx 时返回 `true`。 |
| `header("x-name")` | 以 `Option<&str>` 形式返回对应的响应头值。 |
| `headers()` | 以 `&HeaderMap` 形式返回所有响应头。 |
| `url()` | 跟随重定向后的最终 URL。 |
| `bytes()`, `text()` | 以 `&Bytes` 或 `&str` 形式返回响应体。 |
| `json::<T>()` | 将响应体从 JSON 反序列化，返回 `Result<T, Error>`。 |

由于请求完成时响应体已经被缓冲到内存中，因此 `json()` 和 `text()` 都是同步方法。你可以将 JSON 解码到自定义结构体中；若只需要部分字段，也可以解码为 `serde_json::Value`：

```rust
use laravel::http::client;
use serde::Deserialize;

#[derive(Deserialize)]
pub struct GitHubUser {
    pub login: String,
    pub name: String,
}

let user: GitHubUser = client::get("https://api.github.com/users/taylorotwell")
    .await?
    .json()?;

let raw: serde_json::Value = client::get("https://api.github.com/users/taylorotwell")
    .await?
    .json()?;

let name = &raw["name"];
```

<a id="request-data" name="request-data"></a>
### 请求数据

使用 `json` 将任意实现了 `Serialize` 的值作为 JSON 请求体发送：

```rust
use laravel::http::client;
use serde_json::json;

client::post("https://example.com/users")
    .json(json!({ "name": "Steve", "role": "Network Administrator" }))
    .await?;
```

使用 `query` 从键值对、`json!` 对象或实现了 `Serialize` 的结构体（会自动忽略 `None` 字段）追加查询字符串参数：

```rust
use laravel::http::client;
use serde::Serialize;
use serde_json::json;

client::get("https://example.com/users")
    .query([("name", "Taylor"), ("role", "admin")])
    .await?;

client::get("https://example.com/users")
    .query(json!({ "name": "Taylor", "page": 2 }))
    .await?;

#[derive(Serialize)]
struct Search {
    q: String,
    page: u32,
    sort: Option<String>,
}

client::get("https://example.com/search")
    .query(Search {
        q: "laravel".into(),
        page: 2,
        sort: None,
    })
    .await?;
```

由于 Rust 数组要求元素类型一致，当混合不同类型的值时，请使用 `json!` 或实现了 `Serialize` 的结构体，或者链式调用多个 `.query(..)`。

使用 `form` 发送 URL 编码的表单请求体，使用 `body` 发送带有显式内容类型的原始请求体，或者使用 `body_file` 直接从磁盘流式传输文件而无需将其缓冲到内存中：

```rust
client::post("https://example.com/users")
    .form([("name", "Sara"), ("role", "Privacy Consultant")])
    .await?;

client::put("https://example.com/notes/1")
    .body("Remember the milk.", "text/plain")
    .await?;

client::put("https://example.com/backups/latest")
    .body_file("storage/app/backup.zip", "application/zip")
    .await?;
```

<a id="attaching-files" name="attaching-files"></a>
### 附加文件

使用 `attach` 发送 multipart 文件上传请求，传入表单字段名称和 `Attachment`。所有 `form` 字段都会与附加的文件一起包含在请求中：

```rust
use laravel::http::client::{self, Attachment};

client::post("https://example.com/reports")
    .attach("report", Attachment::from_path("storage/app/reports/q3.pdf"))
    .form([("quarter", "Q3")])
    .await?;
```

`Attachment::from_path` 会从磁盘流式读取文件，并根据应用的基础路径解析相对路径。`Attachment::from_data(bytes, "avatar.png")` 则以指定的文件名发送内存中的字节数据。内容类型会根据文件名自动推断，除非你使用 `named` 和 `mime` 显式覆盖文件名或 MIME 类型：

```rust
Attachment::from_path("storage/app/exports/1234.tmp")
    .named("export.csv")
    .mime("text/csv")
```

你也可以直接在处理器中转发传入的 `UploadedFile`：

```rust
use laravel::http::{UploadedFile, client};
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct StorePhoto {
    #[validate(required, image)]
    photo: UploadedFile,
}

pub async fn store(Valid(form): Valid<StorePhoto>) -> laravel::Result<Redirect> {
    client::post("https://storage.example.com/photos")
        .attach("photo", &form.photo)
        .await?;

    Ok(Redirect::back())
}
```

请在请求处理器内部直接转发上传的文件，而不要放到队列任务或后台任务中处理，因为一旦请求完成，Laravel 便会[清理临时上传文件](/rust/docs/0.x/requests#keeping-uploaded-files)。

<a id="headers" name="headers"></a>
### 请求头

使用 `header` 添加单个请求头，或使用 `headers` 一次性添加多个请求头。设置请求头会替换此前同名的请求头：

```rust
use laravel::http::client;
use serde_json::json;

client::post("https://example.com/users")
    .headers([("x-tenant", "acme"), ("x-locale", "en")])
    .header("idempotency-key", "user-1234")
    .json(json!({ "name": "Taylor" }))
    .await?;
```

使用 `accept` 或简写方法 `accept_json` 设置 `Accept` 请求头：

```rust
client::get("https://example.com/users").accept_json().await?;

client::get("https://example.com/reports/monthly")
    .accept("text/csv")
    .await?;
```

<a id="authentication" name="authentication"></a>
### 身份认证

你可以使用 Bearer 令牌或 HTTP 基本认证（Basic Authentication）对出站请求进行身份认证。若要在请求的 `Authorization` 头中附加 Bearer 令牌（`Authorization: Bearer <token>`），请使用 `token` 方法：

```rust
use laravel::http::client;

let response = client::get("https://api.github.com/user")
    .token("your-token")
    .await?;
```

你可以使用 `basic_auth` 方法指定 HTTP 基本认证凭据，该方法会将用户名和密码进行 Base64 编码后放入 `Authorization: Basic` 请求头：

```rust
use laravel::http::client;

let response = client::get("https://example.com/user")
    .basic_auth("taylor@laravel.com", "secret")
    .await?;
```

对于期望自定义认证方案或 API 密钥请求头的 API，请直接使用 `header` 传入该请求头：

```rust
use laravel::http::client;

let response = client::get("https://api.example.com/events")
    .header("x-api-key", "your-api-key")
    .await?;
```

在生产应用中，请将 API 密钥和令牌保存在[自定义配置节](/rust/docs/0.x/configuration#your-own-config-sections)中，并将其注入到处理器或服务中，避免将它们硬编码在源代码里：

```rust
// src/config/services.rs
use laravel::config::Section;

#[derive(Clone, Section)]
pub struct GitHub {
    #[env("GITHUB_TOKEN", required)]
    pub token: String,
}
```

```rust
use laravel::config::Section;
use laravel::http::client;

use crate::config::services::GitHub;

pub async fn show(github: Section<GitHub>) -> laravel::Result<String> {
    let response = client::get("https://api.github.com/user")
        .token(&github.token)
        .await?;

    Ok(response.text().into_owned())
}
```

Laravel 会自动将 `Authorization`、`Proxy-Authorization` 和 `Cookie` 请求头的值标记为敏感信息，从而在调试输出中对其进行脱敏处理。

<a id="base-urls-and-reusable-requests" name="base-urls-and-reusable-requests"></a>
### 基础 URL 与可复用请求

当从多个位置调用同一个 API 时，可以使用 `client::base_url` 构建一个可复用的 `PendingRequest` 模板。只需配置一次共享的请求头、令牌和错误处理，即可使用相对路径调用 `get`、`post` 以及其他 HTTP 方法：

```rust
use laravel::config::Section;
use laravel::http::client::{self, PendingRequest};
use laravel::prelude::*;
use serde_json::json;

use crate::config::services::GitHub;

fn github(config: &GitHub) -> PendingRequest {
    client::base_url("https://api.github.com")
        .token(&config.token)
        .accept_json()
        .ensure_successful()
}

pub async fn show(config: Section<GitHub>) -> laravel::Result<Json<serde_json::Value>> {
    let github = github(&config);

    let user: serde_json::Value = github.get("/user").await?.json()?;

    let repositories: serde_json::Value = github
        .get("/user/repos")
        .query([("per_page", 100)])
        .await?
        .json()?;

    Ok(Json(json!({ "user": user, "repositories": repositories })))
}
```

<a id="url-parameters" name="url-parameters"></a>
### URL 参数

请避免使用 `format!` 将用户输入直接拼接进 URL 中，因为类似 `../admin` 的值可能会改变目标路径。相反，请使用 `{name}` 占位符并通过 `url_parameters` 传入值，它会将每个参数作为单个路径段进行百分号编码：

```rust
use laravel::http::client;

client::get("https://api.github.com/repos/{owner}/{repo}")
    .url_parameters([("owner", "laravel"), ("repo", "framework")])
    .await?;
```

与 `query` 类似，`url_parameters` 接受键值对或实现了 `Serialize` 的结构体。使用 `{+name}` 可以在不进行路径段编码的情况下展开参数，例如用于完整的基础 URL。

<a id="timeouts" name="timeouts"></a>
### 超时

默认情况下，请求最多等待 30 秒以获取完整响应，并在 10 秒内建立连接。你可以使用 `timeout` 覆盖单个请求的超时限制：

```rust
use laravel::http::client;
use laravel::prelude::*;

client::get("https://example.com").timeout(3.seconds()).await?;
```

超时的请求会返回 `Error::Connection`，且其中 `error.is_timeout()` 为 `true`。若要在全应用范围内更改默认值，请参阅[配置客户端](#configuring-the-client)。

<a id="retries" name="retries"></a>
### 重试

如果你希望 HTTP 客户端在发生连接错误或非 2xx 错误时自动重试请求，请使用 `retry` 方法。传入最大尝试次数，以及两次尝试之间的固定延迟或 `Backoff::exponential` 指数退避延迟：

```rust
use laravel::http::client::{self, Backoff};
use laravel::prelude::*;
use serde_json::json;

client::post("https://example.com/webhooks")
    .json(json!({ "event": "order.shipped" }))
    .retry(3, 100.milliseconds())
    .await?;

client::get("https://example.com")
    .retry(5, Backoff::exponential(100.milliseconds())) // 100ms, 200ms, 400ms, 800ms
    .await?;
```

如果所有尝试均失败，客户端将返回最后一次尝试的错误。

当 `429` 或 `503` 响应包含 `Retry-After` 头（秒数或 HTTP 日期格式）时，只要该等待时间未超出请求的 [timeout](#timeouts) 或 `total_timeout`，Laravel 就会在重试前至少等待该时长。如果请求的延迟超出了剩余时间预算，客户端会立即停止重试并返回错误，以便你自行处理或重新将工作入队。

由于每次尝试都会使用各自的[超时](#timeouts)限制，多次重试可能会超出处理器的延迟预算。请使用 `total_timeout` 来限制所有尝试及退避延迟的总持续时间：

```rust
use laravel::http::client::{self, Backoff};
use laravel::prelude::*;

client::get("https://api.github.com/users/taylorotwell")
    .timeout(2.seconds())
    .retry(5, Backoff::exponential(200.milliseconds()))
    .total_timeout(5.seconds())
    .await?;
```

使用 `total_timeout(5.seconds())` 时，即使单次尝试的超时上限为 2 秒，只要还剩余 3 秒，3 秒的 `Retry-After` 仍会被遵守；而 24 小时的 `Retry-After` 则会立即失败。

若要仅对特定错误进行重试，请向 `retry_when` 传入一个断言函数（尝试次数从 1 开始计数）：

```rust
use laravel::http::client::{self, Error};
use laravel::prelude::*;

client::get("https://example.com")
    .retry(3, 100.milliseconds())
    .retry_when(|error, _attempt| matches!(error, Error::Connection(_)))
    .await?;
```

> [!WARNING]
> 重试会重新发送相同的 HTTP 请求。请仅对幂等操作或受幂等键（idempotency key）保护的请求进行重试。

<a id="error-handling" name="error-handling"></a>
### 错误处理

默认情况下，4xx 和 5xx 响应会返回 `Ok(response)`。调用 `ensure_successful` 可将任何非 2xx 状态码转换为 `Error::Status`：

```rust
use laravel::http::client;

let user: serde_json::Value = client::get("https://api.github.com/users/taylorotwell")
    .ensure_successful()
    .await?
    .json()?;
```

你也可以在检查响应之后再调用 `response.ensure_successful()?`。

`client::Error` 将失败分为四种变体：

| 变体 | 原因 |
| --- | --- |
| `Error::Connection` | 未收到响应（主机不可达、TLS 失败或超时）。 |
| `Error::Status` | 在使用 `ensure_successful` 或 `retry` 时返回了非 2xx 状态码。可调用 `error.response()` 检查该响应。 |
| `Error::Decode` | `json()` 无法将响应体反序列化为目标类型。 |
| `Error::Invalid` | 无法构建请求（无效的 URL 或请求头）。 |

对 `client::Error` 进行模式匹配即可处理特定的失败情况：

```rust
use laravel::http::client::{self, Error};

let request = client::get("https://api.github.com/users/taylorotwell")
    .ensure_successful();

match request.await {
    Ok(response) => {
        // ...
    }
    Err(Error::Connection(error)) if error.is_timeout() => {
        // ...
    }
    Err(Error::Status(response)) if response.status() == 404 => {
        // ...
    }
    Err(error) => return Err(error.into()),
}
```

当通过 `?` 转换为 `laravel::Error` 并从处理器返回时，Laravel 会[报告](/rust/docs/0.x/errors)该失败并返回 `500` 响应，同时记录请求 URL 以及响应体的开头部分：

```text
the HTTP request to https://api.example.com/users returned 404 Not Found: {"message":"Not found"}
```

<a id="concurrent-requests" name="concurrent-requests"></a>
## 并发请求

当你需要从多个独立端点获取响应时，可以调用 `.send()` 获取每个请求的 Future，再使用 [`task::try_join!`](/rust/docs/0.x/tasks#concurrent-operations) 并发发送它们：

```rust
use laravel::http::client;
use laravel::task;

let (repository, release) = task::try_join!(
    client::get("https://api.github.com/repos/laravel/framework").send(),
    client::get("https://api.github.com/repos/laravel/framework/releases/latest").send(),
)?;
```

若要在大量请求之间限制并发数，请将它们包装为流（stream）并调用 `.buffered(limit)`，该方法会保留输入的顺序：

```rust
use laravel::http::client;
use laravel::stream::{self, StreamExt};

let responses: Vec<_> = stream::iter(["laravel", "symfony", "rust-lang"])
    .map(|org| {
        client::get("https://api.github.com/orgs/{org}")
            .url_parameters([("org", org)])
            .send()
    })
    .buffered(5)
    .collect()
    .await;
```
<a id="streaming-responses" name="streaming-responses"></a>
## 流式响应

对于大文件下载或流式 API（例如 AI 对话补全），请调用 `stream()`，而不是等待将完整响应体加载到内存中。一旦响应头到达，`stream()` 就会解析为 `StreamedResponse`。

调用 `chunks()` 以逐块字节的形式迭代响应体：

```rust
use laravel::http::client;
use laravel::stream::TryStreamExt;

let mut chunks = client::get("https://example.com/exports/orders.csv")
    .ensure_successful()
    .stream()
    .await?
    .chunks();

while let Some(chunk) = chunks.try_next().await? {
    // Process each chunk of bytes...
}
```

你也可以将 `chunks()` 直接通过管道传输到[文件存储](/rust/docs/0.x/filesystem#streaming-large-files)中，而无需在内存中缓冲下载内容：

```rust
use laravel::http::client;
use laravel::storage;

let response = client::get("https://example.com/exports/orders.csv")
    .ensure_successful()
    .stream()
    .await?;

storage::disk("local")?
    .write_stream("exports/orders.csv", response.chunks())
    .await?;
```

`StreamedResponse` 公开了与 `Response` 相同的 `status()`、`header()` 以及状态辅助方法。使用 `chunks()` 读取原始字节、使用 `events()` 读取[服务器发送事件](#server-sent-events)，或使用 `into_response()` 将剩余内容缓冲为常规 `Response`，均可一次性消费其响应体。

在流式传输过程中，请求[超时时间](#timeouts)按每次读取分块计算，而不是应用于整个流，因此处于活跃状态的长连接流不会超时。

<a id="server-sent-events" name="server-sent-events"></a>
### 服务器发送事件

许多 AI 和实时 API 会以[服务器发送事件](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)的形式流式返回响应。调用 `events()` 会产出每个已完成的事件，并公开 `data()` 和 `json()` 方法。

例如，下面这个处理器会将流式 OpenAI 补全结果作为 [`EventStream`](/rust/docs/0.x/responses#event-streams) 响应代理转发给浏览器：

```rust
use laravel::config::Section;
use laravel::http::client;
use laravel::http::sse::EventStream;
use laravel::stream::TryStreamExt;
use serde_json::json;

use crate::config::services::OpenAi;

pub async fn chat(openai: Section<OpenAi>) -> laravel::Result<EventStream> {
    let mut events = client::post("https://api.openai.com/v1/chat/completions")
        .token(&openai.key)
        .json(json!({
            "model": "gpt-6.2-sol",
            "stream": true,
            "messages": [{ "role": "user", "content": "Write a haiku about Rust." }],
        }))
        .ensure_successful()
        .stream()
        .await?
        .events();

    Ok(EventStream::channel(async move |sender| {
        while let Some(event) = events.try_next().await? {
            if event.data() == "[DONE]" {
                break;
            }

            let delta: serde_json::Value = event.json()?;

            if let Some(content) = delta["choices"][0]["delta"]["content"].as_str() {
                sender.send(content).await?;
            }
        }

        Ok(())
    }))
}
```

<a id="configuring-the-client" name="configuring-the-client"></a>
## 配置客户端

`laravel::http::client` 中的所有顶层辅助函数（如 `client::get`、`client::post`、`client::base_url` 等）都会通过应用管理的单个共享 `Client` 来分发请求。共享同一个 `Client` 可以让整个应用的请求复用池化的 TCP 和 TLS 连接、默认超时配置以及请求钩子。

开箱即用时，共享客户端使用以下默认值：

| 设置 | 默认值 |
| --- | --- |
| `timeout` | 30 秒 |
| `connect_timeout` | 10 秒 |
| `user_agent` | `Laravel-Rust/<version>` |

要在整个应用范围内自定义这些默认值，请构造一个 `Client`，并在 `src/app.rs` 的 `.with_services` 中使用 `app.instance` 注册它：

```rust
use laravel::http::client::Client;
use laravel::prelude::*;

Application::configure()
    .with_services(|app| {
        app.instance(
            Client::new()
                .timeout(10.seconds())
                .connect_timeout(5.seconds())
                .user_agent("Acme/1.0")
                .before_sending(|request| request.header("x-tenant", "acme"))
                .after_response(|response| {
                    tracing::debug!(status = %response.status(), "API response");
                }),
        );
    })
```

使用 `app.instance`（而不是懒加载的 `singleton`）来注册客户端，可确保当其他服务在应用启动期间发送 HTTP 请求时，该客户端已经处于可用状态。

生命周期钩子允许你检查或转换经过客户端的每一个出站请求和响应。`before_sending` 钩子会在每个请求发出前按注册顺序执行，而 `after_response` 钩子会观察返回的每一个响应，包括每次重试尝试以及测试中的模拟响应。

如果某个 `before_sending` 钩子只应作用于特定 API，请在修改请求前先检查 `request.url()`：

```rust
use laravel::http::client::Client;

let client = Client::new().before_sending(|request| {
    if request
        .url()
        .is_ok_and(|url| url.host_str() == Some("api.example.com"))
    {
        request.token("secret")
    } else {
        request
    }
});
```

<a id="transport-options" name="transport-options"></a>
### 传输选项

当你需要直接配置底层的 `reqwest` 传输层时（例如添加自定义 CA 证书、配置双向 TLS 或 HTTP 代理，或更改重定向策略），可以向 `configure_transport` 传递一个闭包。该闭包会接收 reqwest 的 `ClientBuilder` 并返回配置后的构建器。

请从 `laravel::http::client::reqwest` 导入 reqwest 类型，以确保你的代码始终与 Laravel 内置的 reqwest 版本保持一致：

```rust
use laravel::http::client::{Client, reqwest};

let client = Client::new().configure_transport(|transport| {
    transport.redirect(reqwest::redirect::Policy::none())
});
```

你也可以在单个请求上调用 `configure_transport`，而不是在共享的 `Client` 上调用。这样做会为该请求创建一个隔离的连接池，而不会影响应用中的任何其他请求。

<a id="dedicated-clients" name="dedicated-clients"></a>
### 专用客户端

有时，单个第三方集成需要拥有自己的 `User-Agent`、更严格的超时时间、自定义 TLS 证书或不同的重定向策略，而你不希望这些配置应用到所有出站请求上。在这些情况下，你可以构造一个专用的 `Client`，并直接在其上调用 `get`、`post`、`base_url` 及其他请求方法。

由于每个 `Client` 都维护着自己的连接池，请避免在每个请求处理器内部构造新的实例。相反，应该将专用 `Client` 包装为一个[服务](/rust/docs/0.x/container)，在 `src/app.rs` 中注册一次，并在需要的地方进行注入：

```rust
// src/services/reports.rs
use laravel::http::client::Client;
use laravel::prelude::*;

pub struct ReportsClient {
    http: Client,
}

impl ReportsClient {
    pub fn new() -> Self {
        Self {
            http: Client::new()
                .timeout(60.seconds())
                .user_agent("Acme Reports/1.0"),
        }
    }

    pub async fn monthly(&self) -> laravel::Result<String> {
        let response = self
            .http
            .get("https://reports.example.com/monthly")
            .ensure_successful()
            .await?;

        Ok(response.text().into_owned())
    }
}
```

在 `src/app.rs` 中注册该服务，然后在处理器中使用 `Inject` 解析它：

```rust
// src/app.rs
use laravel::prelude::*;

use crate::services::reports::ReportsClient;

Application::configure()
    .with_services(|app| {
        app.instance(ReportsClient::new());
    })
```

```rust
use laravel::prelude::*;

use crate::services::reports::ReportsClient;

pub async fn show(reports: Inject<ReportsClient>) -> laravel::Result<String> {
    reports.monthly().await
}
```

即使请求是通过专用 `Client` 发送的，`client::fake()` 依然会在你的[测试](#testing)中自动拦截它们。

<a id="logging" name="logging"></a>
## 日志记录

HTTP 客户端会针对每个出站请求在 `laravel::http::client` 目标下发出一条 `debug` 日志条目，记录请求方法、URL、状态码以及 `duration_ms`（或失败原因）。可通过 `LOG_LEVEL=info,laravel::http::client=debug` 启用该日志。记录的 URL 和错误消息中的凭据及查询字符串会自动被剥离，从而确保 API 密钥绝不会泄露。

当启用[分布式追踪](/rust/docs/0.x/tracing#traces-across-services)时，请求的每次尝试都会创建各自独立的 span 并发送各自的 W3C `traceparent` 请求头，因此发生重试的请求会为每次尝试显示一个 span。

<a id="testing" name="testing"></a>
## 测试

<a id="faking-responses" name="faking-responses"></a>
### 模拟响应

在测试中调用 `client::fake()` 可拦截出站请求并返回模拟响应，而无需访问真实网络。默认情况下，每个请求都会收到一个空的 `200` 响应：

```rust
use laravel::http::client;
use laravel::testing::prelude::*;

#[laravel::test]
async fn shows_a_github_profile(app: Application) {
    let http = client::fake();

    app.get("/profile").await.assert_ok();

    http.assert_sent_count(1);
}
```

在执行应用测试期间，请保持返回的 fake 句柄处于存活状态；释放（drop）该句柄会恢复真实网络请求。每个测试的 fake 都隔离在其自身的应用中，因此并发测试之间绝不会相互干扰。

向 `.with(..)` 传递 URL 模式以返回自定义响应。模式会匹配 URL 中的任意位置并支持 `*` 通配符，且按注册顺序进行匹配。响应可以是状态码、字符串、JSON 值或 `client::response()` 构建器：

```rust
use serde_json::json;

let http = client::fake()
    .with(
        "api.github.com/users/*",
        json!({ "login": "taylorotwell", "name": "Taylor Otwell" }),
    )
    .with(
        "api.stripe.com/*",
        client::response()
            .status(402)
            .json(json!({ "error": "card_declined" })),
    )
    .with("example.com/health", 503)
    .with("*", "Hello World");
```

使用 `client::failed_connection()` 来模拟网络故障，它会返回 `Error::Connection`：

```rust
let http = client::fake().with("api.github.com/*", client::failed_connection());
```

模拟请求仍然会执行客户端钩子和重试逻辑，只是在重试之间不会休眠等待。

> [!NOTE]
> `client::fake()` 会拦截通过 `laravel::http::client` 发送的请求。自行创建内部 HTTP 客户端的第三方 SDK 会绕过此模拟机制。

<a id="response-sequences" name="response-sequences"></a>
### 响应序列

使用 `client::sequence()` 可以为同一个 URL 模式返回一系列不同的响应，这在测试重试逻辑时非常有用：

```rust
use laravel::http::client;
use serde_json::json;

let http = client::fake().with(
    "api.github.com/*",
    client::sequence()
        .push(client::failed_connection())
        .push(503)
        .push(json!({ "login": "taylorotwell" })),
);
```

一旦序列中的响应耗尽，后续请求将会失败并返回 `Error::Invalid`，除非你使用 `when_empty` 配置了回退响应。与 `push` 类似，`when_empty` 接受任何模拟响应值：状态码、字符串、JSON 值、`client::response()` 构建器、`client::failed_connection()` 或[回调闭包](#fake-callbacks)：

```rust
let http = client::fake().with(
    "api.github.com/*",
    client::sequence().push("Hello World").when_empty(
        client::response()
            .status(404)
            .json(json!({ "error": "not_found" })),
    ),
);
```

<a id="fake-callbacks" name="fake-callbacks"></a>
### 模拟回调

当模拟响应取决于传入请求时，可以向 `with` 传递一个闭包。该闭包会接收一个 `&Request`，并可以返回任意模拟响应值（状态码、字符串、JSON 值或 `client::response()` 构建器）：

```rust
use laravel::http::client::{self, Request};

let http = client::fake().with("api.example.com/*", |request: &Request| {
    if request.has_header("authorization", "Bearer secret") {
        200
    } else {
        401
    }
});
```

你可以在回调内部使用与断言中相同的 [`Request` 方法](#inspecting-requests)来检查出站请求的任意部分。

<a id="faking-streamed-responses" name="faking-streamed-responses"></a>
### 模拟流式响应

当代码调用 `stream()` 时，模拟响应体会按行到达。例如，下面这个测试为[对话处理器](#server-sent-events)模拟了一个 OpenAI 服务器发送事件流：

```rust
use laravel::http::client;
use laravel::testing::prelude::*;

#[laravel::test]
async fn chat_replies_stream(app: Application) {
    let http = client::fake().with(
        "api.openai.com/*",
        client::response()
            .header("content-type", "text/event-stream")
            .body(concat!(
                "data: {\"choices\":[{\"delta\":{\"content\":\"Hel\"}}]}\n\n",
                "data: {\"choices\":[{\"delta\":{\"content\":\"lo!\"}}]}\n\n",
                "data: [DONE]\n\n",
            )),
    );

    app.get("/chat")
        .await
        .assert_ok()
        .assert_see("data: Hel")
        .assert_see("data: lo!");
}
```

<a id="inspecting-requests" name="inspecting-requests"></a>
### 检查请求

模拟机制会在启用期间记录每一个出站请求，包括重试请求。使用 `assert_sent` 来验证至少有一个已记录的请求满足指定谓词：

```rust
use laravel::http::Method;

http.assert_sent(|request| {
    request.method() == Method::POST
        && request.url() == "https://example.com/users"
        && request.has_header("x-tenant", "acme")
        && request.data()["name"] == "Taylor"
});

http.assert_not_sent(|request| request.url().contains("/posts"));
http.assert_sent_count(5);
http.assert_nothing_sent();
```

`Request` 在 `assert_sent` 谓词和[模拟回调](#fake-callbacks)内部都会公开完整的出站请求：

| 方法 | 说明 |
| --- | --- |
| `method()` | HTTP `Method`（`GET`、`POST` 等） |
| `url()` | 解析后的完整 URL，包含基础 URL 和查询字符串 |
| `header(name)` | 请求头的文本值，类型为 `Option<&str>` |
| `has_header(name, value)` | 请求头是否以给定值发送 |
| `headers()` | 作为 `HeaderMap` 的所有出站请求头 |
| `body()` | 原始请求体字节（`&[u8]`） |
| `data()` | 解析后的 JSON、表单或 multipart 文本字段，类型为 `serde_json::Value` |
| `json::<T>()` | 将 JSON 请求体反序列化为带类型的结构体 |
| `files()` | 附加的 multipart 文件（`&[SentFile]`） |
| `has_file(name, file_name)` | 是否附加了具有给定字段名和文件名的 multipart 文件 |

例如，使用 `has_file` 检查 multipart 文件上传：

```rust
http.assert_sent(|request| request.has_file("report", "q3.pdf"));
```

对于自定义断言，`sent()` 会返回所有已记录的请求，而 `recorded()` 会返回 `(Request, Response)` 对：

```rust
let [(request, response)] = http.recorded().try_into().unwrap();

assert_eq!(response.status(), 500);
```

<a id="stray-requests" name="stray-requests"></a>
### 未匹配请求

默认情况下，未匹配的请求会收到一个空的 `200` 响应。调用 `prevent_stray_requests` 可使任何意外请求失败并返回 `Error::Invalid`：

```rust
use serde_json::json;

let http = client::fake()
    .with("api.github.com/*", json!({ "login": "taylorotwell" }))
    .prevent_stray_requests();
```

若要在阻止所有其他未匹配请求的同时允许特定的真实主机（例如本地测试服务器），请使用 `allow_stray_requests`：

```rust
use serde_json::json;

let http = client::fake()
    .with("api.github.com/*", json!({ "login": "taylorotwell" }))
    .allow_stray_requests(["http://127.0.0.1:5000/*"]);
```
