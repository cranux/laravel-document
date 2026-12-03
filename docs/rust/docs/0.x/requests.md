# 请求

- [简介](#introduction)
- [获取请求](#accessing-the-request)
- [请求路径、主机与方法](#request-path-host-and-method)
- [请求头](#request-headers)
- [内容协商](#content-negotiation)
- [Cookie](#cookies)
- [输入](#input)
    - [获取输入](#retrieving-input)
    - [查询字符串输入](#query-string-input)
    - [原始请求体与 JSON](#the-raw-body-and-json)
    - [旧输入](#old-input)
- [文件](#files)
    - [获取上传的文件](#retrieving-uploaded-files)
    - [文件名、类型与扩展名](#file-names-types-and-extensions)
    - [保留上传的文件](#keeping-uploaded-files)
- [带类型与验证的输入](#typed-validated-input)
- [中间件中的输入](#input-in-middleware)
    - [转换输入](#transforming-input)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的 `Request` 类型允许你处理应用程序当前正在处理的 HTTP 请求。通过它，你可以读取请求的 URL、请求头和 Cookie，以及客户端提交的输入和文件。例如，注册表单的处理器可能会读取用户输入的姓名和电子邮箱地址，而 API 端点可能会读取其客户端发送的 JSON。

对于大多数表单和 API 端点，你并不需要直接使用 `Request` 本身。相反，你可以将预期的输入描述为一个结构体，Laravel 会在你的处理器运行之前验证该输入。

<a id="accessing-the-request" name="accessing-the-request"></a>
## 获取请求

有时，处理器需要的不仅仅是表单字段，例如请求头、Cookie 或请求的 URL。要在处理器中获取当前请求，请接收一个 `Request` 参数：

```rust
use laravel::prelude::*;

pub async fn store(request: Request) -> laravel::Result<Redirect> {
    let locale = request.header("accept-language").unwrap_or("en");

    // Store the user...

    Ok(redirect!(users::index))
}
```

Laravel 会在你的处理器运行之前读取请求体，因此 JSON 和表单输入随时可用。由于需要读取请求体，`Request` 参数必须是处理器的最后一个参数。如果你的处理器还接收路由参数或其他参数，请将它们放在 `Request` 之前：

```rust
use laravel::prelude::*;

pub async fn update(Params(id): Params<u64>, request: Request) -> laravel::Result<Redirect> {
    // Update the user with the given ID...

    Ok(redirect!(users::index))
}
```

<a id="request-path-host-and-method" name="request-path-host-and-method"></a>
## 请求路径、主机与方法

你的处理器经常需要知道请求发送到了哪里。例如，你可能需要根据请求路径在导航中突出显示当前页面，或者根据其完整 URL 构建链接。请求提供了几种读取其路径、URL、主机和请求方法的方法：

```rust
use laravel::http::Method;

request.path();      // "/users/1"
request.url();       // "https://example.com/users/1", without the query string
request.full_url();  // "https://example.com/users/1?tab=posts"
request.origin();    // "https://example.com"
request.host();      // "example.com"
request.is_secure(); // Whether it was made over HTTPS
request.ip();        // The client's IP address, as an `IpAddr`, such as 203.0.113.5

if request.method() == Method::POST {
    // ...
}
```

要检查路径是否匹配某个模式，请使用 `resembles`。`*` 可匹配路径中的任意部分，因此 `admin/*` 会匹配 `/admin/users` 和 `/admin/users/1`：

```rust
if request.resembles("admin/*") {
    // ...
}
```

如果你的应用程序运行在负载均衡器之后，`ip`、`host` 和 `is_secure` 描述的是负载均衡器向你的应用程序发起的请求，而不是客户端的原始请求。一旦你[将负载均衡器设置为可信代理](/rust/docs/0.x/middleware#trusting-proxies)，它们就会改为描述客户端的请求。

有时你会希望使用不同的查询字符串链接到当前页面，例如用于列表排序或分页切换。使用 `full_url_with_query` 添加或替换查询参数，使用 `full_url_without_query` 移除它们。例如，在 `https://example.com/users?page=2` 页面上：

```rust
// "https://example.com/users?page=2&sort=name"
request.full_url_with_query([("sort", "name")]);
request.full_url_without_query(["page"]);        // "https://example.com/users"
```

要了解更多关于读取路由参数或检查请求匹配了哪个路由的信息（例如在中间件中），请查阅路由指南中关于[获取当前路由](/rust/docs/0.x/routing#accessing-the-current-route)的章节。

<a id="request-headers" name="request-headers"></a>
## 请求头

要读取客户端发送的请求头（例如发起请求的浏览器的 `User-Agent`），请使用 `header`。当客户端未发送该请求头时，它会返回 `None`。如果你的 API 使用令牌验证客户端身份，`bearer_token` 可以从 `Authorization: Bearer` 请求头中读取该令牌：

```rust
let agent = request.header("user-agent"); // Option<&str>
let token = request.bearer_token();       // Option<&str>
```

有时你需要获取客户端发送的所有请求头，例如在设置 Webhook 集成时记录 Webhook 提供方发送的内容。为此，可以使用 `headers`，它会返回请求的 `HeaderMap`。你可以遍历该映射以读取每个请求头的名称和值。请求头的值可能包含非文本字节，因此请使用 `to_str` 进行转换，对于此类值该方法会转换失败：

```rust
for (name, value) in request.headers() {
    tracing::info!(
        header = %name,
        value = value.to_str().unwrap_or("(not text)"),
        "Webhook header",
    );
}
```

该映射中一个请求头名称也可能对应多个值，例如客户端多次发送了 `Accept` 请求头。要读取其中的所有值，请使用 `get_all`：

```rust
for value in request.headers().get_all("accept") {
    // ...
}
```

<a id="content-negotiation" name="content-negotiation"></a>
## 内容协商

有时同一个 URL 需要服务多种类型的客户端，例如需要 HTML 页面的浏览器和需要 JSON 的脚本。每个客户端都会在其 `Accept` 请求头中列出能够处理的响应类型，而请求对象提供了一些读取该列表的方法。

要检查客户端是否接受某种类型，请使用 `accepts`。例如，在提供报表的 CSV 导出之前，你可以先检查客户端是否能够接收 CSV：

```rust
if request.accepts(&["text/csv"]) {
    // Offer the CSV export...
}
```

要以客户端偏好的格式进行响应，请将你提供的类型传递给 `prefers`。它会遵循客户端 `Accept` 请求头中的顺序和质量值，并在客户端不接受你提供的任何类型时返回 `None`。例如，下面的处理器会向请求 Markdown 的 AI 智能体以 Markdown 格式提供文档页面，而向浏览器提供 HTML 页面：

```rust
use laravel::http::header;
use laravel::prelude::*;

pub async fn show(request: Request) -> Response {
    let markdown = "# Installation\n\nRun `cargo install laravel-rust-cli`.";

    match request.prefers(&["text/html", "text/markdown"]) {
        Some("text/markdown") => {
            ([(header::CONTENT_TYPE, "text/markdown")], markdown).into_response()
        }
        _ => view("docs.page", data! { markdown }).into_response(),
    }
}
```

如果你只需要知道客户端是否需要 JSON，请使用 `wants_json`。当客户端最偏好的类型是 JSON 时（例如发送 `Accept: application/json` 的 API 客户端），它会返回 `true`。例如，下面的处理器会向 API 客户端以 JSON 格式返回文章，而向其他所有客户端返回页面：

```rust
use laravel::prelude::*;

use crate::models::Post;

pub async fn index(request: Request) -> laravel::Result<Response> {
    let posts = Post::all().await?;

    if request.wants_json() {
        return Ok(Json(posts).into_response());
    }

    Ok(view("posts.index", data! { posts }).into_response())
}
```

浏览器以及包括 Inertia 在内的一些前端库可以在用户点击链接之前预加载页面，从而使用户点击时页面能够即时显示。这些请求会携带 `Sec-Purpose: prefetch` 或 `Purpose: prefetch` 请求头，`prefetch` 对此类请求会返回 `true`。用户可能永远不会看到预取的页面，因此请跳过诸如统计页面浏览量之类的副作用操作：

```rust
if !request.prefetch() {
    // Count the page view...
}
```

<a id="cookies" name="cookies"></a>
## Cookie

要读取浏览器发送的 Cookie（例如用户选择的颜色主题），请使用 `cookie`。在 `web` 路由组中，Laravel 会加密你的 Cookie，因此 `cookie` 会返回解密后的值。如果浏览器篡改了 Cookie 的值，`cookie` 会返回 `None`：

```rust
let theme = request.cookie("theme"); // Option<String>
```

要了解更多关于设置和删除 Cookie 的信息，请查阅 Cookie 指南中关于[发送 Cookie](/rust/docs/0.x/cookies#sending-cookies) 的章节。

<a id="input" name="input"></a>
## 输入

<a id="retrieving-input" name="retrieving-input"></a>
### 获取输入

要从提交的表单或 JSON 请求体中读取输入，请为处理器预期的字段定义一个结构体。定义结构体可以让处理器专注于其所需的字段，并防止查询字符串参数混入表单或 JSON 载荷中。当这些字段需要最大长度等验证规则时，请使用 [`Valid<T>`](#typed-validated-input)。当你不需要验证规则时，使用 `#[laravel::input]` 标记结构体，并直接使用 `parse` 反序列化请求体：

```rust
use laravel::prelude::*;

#[laravel::input]
pub struct NewUser {
    name: String,
    email: String,
    #[serde(default)]
    subscribe: bool,
}

pub async fn store(request: Request) -> laravel::Result<Redirect> {
    let user: NewUser = request.parse()?;

    // Store the user...

    Ok(redirect!(users::index))
}
```

读取 HTML 表单提交时，`parse` 会自动将文本字段转换为结构体上的对应类型，例如将 `age=42` 转换为 `u32`，或将已勾选复选框的 `"on"` 值转换为 `true`。由于浏览器在提交表单时会省略未勾选的复选框，请为复选框对应的 `bool` 字段标记 `#[serde(default)]`，使其默认值为 `false`。对于可能被省略或为 `null` 的可选字段，请将字段类型包裹在 `Option` 中。

嵌套的表单字段会反序列化为嵌套结构体和列表，就像 JSON 对象和数组一样。因此，`address[city]` 会填充 `address` 结构体的 `city` 字段，而 `items[0][sku]` 会填充 `items` 列表中第一项的 `sku` 字段。

如果输入不符合你的类型要求，`parse` 会失败并返回一个 [`InvalidInput`](/rust/docs/0.x/errors#invalid-input) 错误，其中会列出每个出错字段及类似 "The email field is required." 的消息。Laravel 对该错误的响应方式与验证失败时相同：它会将浏览器重定向回表单，并向其他客户端返回 `422` 响应。这些消息与 Laravel 验证规则使用的英文消息相同。如果你想更改消息内容，或者为字段指定一个更友好的名称，请改用 `Valid<T>`。要了解更多信息，请查阅验证指南中关于[自定义消息与标签](/rust/docs/0.x/validation#custom-messages-and-labels)的章节。

Laravel 的默认中间件会去除除密码之外所有输入值两端的空白字符，并将空字符串转换为 `null`。它们对查询字符串和请求体都会执行此操作。要了解更多关于关闭其中任一项或豁免特定字段的信息，请查阅中间件指南中关于[自定义默认配置](/rust/docs/0.x/middleware#customizing-the-defaults)的章节。

<a id="query-string-input" name="query-string-input"></a>
### 查询字符串输入

搜索或列表页面通常从查询字符串中读取筛选条件，例如 `/products?status=archived&max_price=50`。使用 `#[laravel::query]` 标记一个结构体，并在你的处理器中接收 `Query<T>` 参数。它只读取查询字符串，忽略请求携带的任何请求体，并将文本解析为日期、枚举、数字和其他带类型的字段：

```rust
use laravel::prelude::*;
use laravel::time::civil::Date;

#[derive(Serialize, Deserialize, Enum)]
#[serde(rename_all = "snake_case")]
pub enum Status {
    Active,
    Archived,
}

#[laravel::query]
pub struct ProductFilters {
    #[default]
    q: String,
    #[default = 1]
    #[validate(min_value(1))]
    page: u32,
    status: Option<Status>,
    max_price: Option<f64>,
    since: Option<Date>,
}

pub async fn index(Query(filters): Query<ProductFilters>) -> String {
    let max_price = filters.max_price.unwrap_or(100.0);

    // List the products...

    format!("Page {} for '{}' up to {max_price}", filters.page, filters.q)
}
```

`#[laravel::query]` 对每个带有回退值的字段（`Option<T>`、`#[default]` 或 `#[default = value]`）都非常宽容。当用户提交空搜索表单（`?q=&page=`）或打开过期的书签（`?status=deleted&page=abc`）时，Laravel 会丢弃无效参数并使用 `None` 或字段的默认值，而不会导致页面报错失败。你还可以附加 `#[validate(..)]` 规则，例如上面的 `#[validate(min_value(1))]`，这样 `?page=0` 就会回退到 `1`。

没有 `Option` 或 `#[default]` 的字段是必填的，例如 OAuth 回调中的 `code: String`。如果必填参数缺失、为空或无效，Laravel 会返回 `400 Bad Request` 及 [`InvalidInput`](/rust/docs/0.x/errors#invalid-input) 错误。在 `web` 路由组中，浏览器会收到一个 HTML 错误页面而不是重定向。期望 JSON 的请求以及发往 `api` 路由组的所有请求都会收到一个列出每个字段错误的 JSON 响应。

由于 `Query<T>` 不读取请求体，它可以出现在处理器参数的任意位置，包括 `Valid<T>` 或 `Request` 之前。当你的处理器已经接收了 `Request` 时，你也可以直接调用 `request.query::<ProductFilters>().await?`。
<a id="the-raw-body-and-json" name="the-raw-body-and-json"></a>
### 原始请求体与 JSON

`Valid<T>` 和 `request.parse()` 只会读取具名字段，因此无法读取顶层为数组或单个值的 JSON 请求体，例如 `[{"sku": "A"}]`。要将 JSON 请求体直接反序列化为列表或单个值，请改用 `request.json()`：

```rust
use laravel::prelude::*;

#[laravel::input]
pub struct Item {
    sku: String,
    quantity: u32,
}

pub async fn import(request: Request) -> laravel::Result<String> {
    let items: Vec<Item> = request.json()?;

    // Import the items...

    Ok(format!("Imported {} items", items.len()))
}
```

如果请求体不是 JSON，`json` 会失败并返回 `400` 错误。如果 JSON 不符合你的类型要求，它会失败并返回包含字段名称的 `422` 错误，例如当第二项缺少 `sku` 时返回 "The 1.sku field is required."。

有时你可能需要获取客户端发送的原始字节，例如用于验证来自 Stripe 的 Webhook 签名。此时可以使用 `content`。它会原封不动地返回客户端发送的请求体（在 Laravel 对其进行解析或修剪空白字符之前）。对于 JSON 请求体，它返回的是 JSON 文本，例如 `{"name":"  Taylor  "}`；对于 URL 编码的表单，它返回的是编码后的文本，例如 `name=++Taylor++`。没有请求体的请求会返回一个空值。对于 `multipart/form-data` 请求体，`content` 会返回 `None`，因为 Laravel 会将上传的文件保存到磁盘，而不是将请求体保留在内存中：

```rust
let payload = request.content().or_abort(400)?;
let signature = request.header("stripe-signature").or_abort(400)?;

// Verify the signature against the payload...
```

<a id="old-input" name="old-input"></a>
### 旧输入

当表单验证失败时，Laravel 会将表单输入闪存（flash）到会话中，以便你可以用用户之前输入的内容重新填充表单。你的模板通常可以使用 `old` 来读取这些旧输入。要了解更多信息，请参阅验证指南中关于[显示错误与旧输入](/rust/docs/0.x/validation#errors-and-old-input)的章节。

如果你想在处理器中读取旧输入，可以传入期望的类型并调用请求上的 `old` 方法。当字段不存在、字段值不是你请求的类型，或者当前请求没有会话时，它将返回 `None`：

```rust
let name: Option<String> = request.old("name");
let tags = request.old::<Vec<String>>("tags").unwrap_or_default();
```

如果你想手动闪存输入（例如在自定义的检查失败后），可以携带请求输入重定向回上一页：

```rust
return Ok(Redirect::back().with_input(&request));
```

> [!NOTE]
> 如果你的应用使用了 [Inertia](/rust/docs/0.x/inertia)，则不需要使用旧输入。Inertia 表单会在浏览器中保留用户的输入。

<a id="files" name="files"></a>
## 文件

<a id="retrieving-uploaded-files" name="retrieving-uploaded-files"></a>
### 获取上传的文件

当用户上传头像或为文章附加照片时，文件会通过 `multipart/form-data` 请求体传入。你可以在[已验证的结构体](/rust/docs/0.x/validation#files)中将每个上传的文件接收为 `UploadedFile` 字段（与表单的其他字段并列），并直接在该字段上放置文件的验证规则：

```rust
use laravel::http::UploadedFile;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct UpdateProfile {
    #[validate(required, max_length(255))]
    name: String,
    #[validate(image, max_kilobytes(2048))]
    avatar: Option<UploadedFile>,
}

pub async fn update(Valid(form): Valid<UpdateProfile>) -> laravel::Result<Redirect> {
    if let Some(avatar) = form.avatar {
        // ...
    }

    Ok(Redirect::back())
}
```

对于用户可以不传的文件，请使用 `Option<UploadedFile>`。如果用户在提交表单前未选择文件，该字段将为 `None`。对于名为 `photos[]` 的 `multiple` 多文件输入字段，请使用 `Vec<UploadedFile>`，它会按用户选择文件的顺序保存这些文件。

默认情况下，包含文件上传的表单最大为 16 MB，且最多允许上传 20 个文件。如果某个路由需要接受更大的文件，请为其单独配置 [`LimitUploads`](/rust/docs/0.x/middleware#body-size) 中间件，例如 `.middleware(LimitUploads::megabytes(100))`。要允许上传更多文件，请设置 `SERVER_MAX_FILE_UPLOADS` 环境变量。超出任一限制的表单都会在处理器运行之前收到 `413` 响应。

<a id="file-names-types-and-extensions" name="file-names-types-and-extensions"></a>
### 文件名、类型和扩展名

`UploadedFile` 会提供用户上传文件的相关信息，例如文件大小和类型：

```rust
let name = avatar.client_name();          // "Taylor's photo.PNG"
let size = avatar.size();                 // In bytes
let content_type = avatar.content_type(); // Some("image/png")
let extension = avatar.extension();       // Some("png")
```

Laravel 通过读取文件的前几个字节来确定 `content_type` 和 `extension`，而不是轻信用户提供的文件名。大多数格式（如 PNG 图片和 PDF）都以可识别的签名开头。而文本格式（如 CSV 和纯文本文件）没有此类签名，因此这两个方法对它们都会返回 `None`。要接受 CSV 文件上传，请改用 `extensions` 规则检查文件名，具体用法可参阅验证指南中的[文件](/rust/docs/0.x/validation#files)章节。

> [!WARNING]
> `client_name`、`client_extension` 和 `client_content_type` 返回的是用户浏览器声称的值。切勿轻信它们来判断文件的真实类型，也切勿直接将客户端文件名用作文件路径。

有时你可能需要自行读取上传文件的内容，例如导入 CSV 文件中的联系人。对于小文件，`bytes` 会将整个文件读入内存。例如，下面的处理器会读取上传的 CSV 文件中的每一行：

```rust
use laravel::http::UploadedFile;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct ImportContacts {
    #[validate(required, extensions("csv"), max_kilobytes(1024))]
    contacts: UploadedFile,
}

pub async fn import(Valid(form): Valid<ImportContacts>) -> laravel::Result<Redirect> {
    let bytes = form.contacts.bytes().await?;
    let contents = String::from_utf8_lossy(&bytes);

    for row in contents.lines() {
        // Import the contact...
    }

    Ok(Redirect::back())
}
```

对于大文件，你可能不希望一次性将其全部加载到内存中。Laravel 会将每次上传保存到一个临时文件中，而 `path` 会返回该文件的所在路径，这样你就可以将其传递给自行读取文件的库（例如 CSV 解析器）：

```rust
let path = form.contacts.path(); // &Path
```

<a id="keeping-uploaded-files" name="keeping-uploaded-files"></a>
### 保存上传的文件

Laravel 会将每次上传的文件保存在临时目录中，并在请求完成后将其删除。若要保留上传的文件，请使用 `store` 将其存储到你的某个[文件系统磁盘](/rust/docs/0.x/filesystem)上。传入要存储文件的目录，Laravel 会为该文件生成一个唯一的随机文件名：

```rust
let path = avatar.store("avatars").disk("public").await?;
```

`store` 会返回文件在磁盘上的路径，你可以将其保存到数据库中，以便日后再次找到该文件。如果省略 `.disk(..)`，Laravel 会将文件存储到你的默认磁盘上。

如果你想自己指定文件名，可以使用 `store_as`，并在目录参数之后传入文件名：

```rust
let path = avatar.store_as("avatars", "profile.png").disk("public").await?;
```

要了解更多关于存储上传文件的信息（例如如何先验证上传的文件），请参阅文件存储指南中的[文件上传](/rust/docs/0.x/filesystem#file-uploads)章节。

<a id="typed-validated-input" name="typed-validated-input"></a>
## 类型化、已验证的输入

要将表单字段或 JSON 请求体作为自定义类型接收，请在标有 `#[laravel::input]` 的结构体中描述这些字段，并在处理器中接收一个 `Valid<T>` 参数。例如，下面的处理器接收新用户的姓名和电子邮箱地址：

```rust
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct NewUser {
    #[validate(required, max_length(100))]
    name: String,
    #[validate(required, email)]
    email: String,
}

pub async fn store(Valid(user): Valid<NewUser>) -> Redirect {
    // Store the user...

    redirect!(users::index)
}
```

只有当输入符合该结构体并通过其验证规则时，你的处理器才会运行。否则，Laravel 会将浏览器重定向回表单并附带错误信息和用户输入的内容，而 API 客户端则会收到列出错误详情的 `422` JSON 响应。由于 `Valid<T>` 会读取请求体，因此它必须是处理器的最后一个参数。要了解更多可用的验证规则，请参阅[验证指南](/rust/docs/0.x/validation)。

<a id="input-in-middleware" name="input-in-middleware"></a>
## 中间件中的输入

[中间件](/rust/docs/0.x/middleware)同样会接收一个 `Request`。请求在真正需要之前不会读取其请求体，因此中间件最初无法看到表单或 JSON 请求体中的字段。要在中间件中读取请求体输入，请先调用 `load_input`，然后再使用 `parse` 反序列化所需的字段。例如，下面的中间件会记录每次登录尝试的电子邮箱地址：

```rust
use laravel::http::{Next, Request, Response, middleware};

#[laravel::input]
struct LoginAttempt {
    email: Option<String>,
}

#[middleware]
pub async fn log_login_attempts(
    mut request: Request,
    next: Next,
) -> laravel::Result<Response> {
    request.load_input().await?;

    let attempt: LoginAttempt = request.parse()?;
    tracing::info!(email = attempt.email, "Login attempt");

    Ok(next.run(request).await)
}
```

<a id="transforming-input" name="transforming-input"></a>
### 转换输入

有时，你希望中间件在所有路由中每当读取某个字段时对其进行修改，同时又不强制提前加载请求体。为此，可以使用 `transform_input`。一旦请求读取查询字符串和请求体字段，Laravel 就会对它们运行你的转换逻辑。Laravel 自带的 `TrimStrings` 和 `ConvertEmptyStringsToNull` 中间件正是这样工作的。例如，下面的中间件会将 `email` 字段转换为小写：

```rust
use laravel::http::{Next, Request, Response, middleware};
use serde_json::Value;

#[middleware]
pub async fn lowercase_emails(mut request: Request, next: Next) -> Response {
    request.transform_input(|input| {
        if let Some(Value::String(email)) = input.get_mut("email") {
            *email = email.to_lowercase();
        }
    });

    next.run(request).await
}
```

如果你只需要将输入或查询结构体上的特定字段转换为小写或大写，可以直接使用 `#[transform(lowercase)]` 或 `#[transform(uppercase)]` 注解这些字段，而无需编写中间件。要了解更多信息，请参阅验证指南中关于[转换输入字段](/rust/docs/0.x/validation#transforming-input-fields)的章节。
