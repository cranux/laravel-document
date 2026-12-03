# 验证

- [简介](#introduction)
- [验证快速入门](#validation-quickstart)
    - [定义输入](#typed-input)
    - [处理请求](#handling-the-request)
    - [可选字段](#optional-fields)
    - [请求中可省略的字段](#fields-a-request-may-leave-out)
    - [枚举和 ID 字段](#enum-and-id-fields)
    - [转换输入字段](#transforming-input-fields)
    - [在字段首次验证失败时停止](#bail)
    - [验证响应](#validation-responses)
- [显示错误与旧输入](#errors-and-old-input)
    - [包含多个表单的页面](#pages-with-several-forms)
- [请求中的授权与规则](#request-hooks)
    - [授权请求](#authorizing-the-request)
    - [从请求中添加规则](#adding-rules-from-the-request)
- [在处理器中进行验证](#validating-in-a-handler)
    - [验证后添加错误](#adding-errors-after-validation)
- [在请求之外进行验证](#validating-outside-a-request)
- [忽略无效值的过滤器](#lenient-input)
- [可用规则](#rules)
    - [文本与选项](#text-and-choices)
    - [数字](#numeric-bounds)
    - [日期与时间](#calendar-dates)
    - [格式](#formats)
    - [存在性与同意](#presence-and-acceptance)
    - [数据库记录](#database-records)
    - [密码](#passwords)
    - [当前密码](#current-password)
    - [文件](#files)
- [条件规则](#conditional-rules)
- [嵌套对象](#nested-objects)
- [验证列表](#validating-lists)
    - [包含与唯一性](#contains-and-distinct)
- [自定义消息与标签](#custom-messages-and-labels)
- [自定义规则](#custom-rules)
    - [异步检查](#async-rules)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

验证可以让你在使用应用接收到的输入之前先对其进行检查。例如，注册表单提交时应当包含电子邮件地址，且 API 客户端不能订购数量为 `-3` 的商品。在 Laravel 中，你可以将期望的输入描述为一个 Rust 结构体，并在其字段上添加规则。只有当输入通过所有规则时，你的处理器才会收到该结构体。如果未通过，Laravel 会将用户重定向回表单页面并显示需要修正的内容；而 API 客户端则会收到一个列出所有错误的 JSON 响应。

Laravel 内置了针对文本、数字、日期、电子邮件地址等格式、文件以及数据库记录的规则，你也可以编写自己的规则。为了了解各部分是如何协同工作的，让我们来看一个验证表单的完整示例。

<a id="validation-quickstart" name="validation-quickstart"></a>
## 验证快速入门

例如，假设你的应用允许用户撰写博客文章。在 `src/routes/web.rs` 中，一个路由用于显示新建文章的表单，另一个路由则在用户提交表单后保存该文章：

```rust
use laravel::prelude::*;

use crate::http::handlers::posts;

pub fn routes(route: &mut Router) {
    route.get("/posts/create", posts::create);
    route.post("/posts", posts::store);
}
```

<a id="typed-input" name="typed-input"></a>
### 定义输入

接下来，在存放文章处理器的模块中，将表单输入描述为一个结构体。使用 `#[laravel::input(fills = Post)]` 标记该结构体，这会为其派生 `Deserialize` 和 `Validate`，并允许你将其保存到 `Post` 中。然后，将每个字段的规则放在 `#[validate(...)]` 属性中：

```rust
use laravel::prelude::*;

use crate::models::Post;

#[laravel::input(fills = Post)]
#[validate(anyone)]
pub struct StorePost {
    #[validate(required, max_length(255), unique(Post::title))]
    title: String,
    #[validate(required)]
    body: String,
}
```

Laravel 会按照你编写的顺序检查每个字段的规则。要了解更多可用规则，请参阅[可用规则](#rules)。

`#[validate(anyone)]` 表示任何能够访问该路由的人都可以提交表单。从请求中验证的每个类型都必须声明谁可以提交它。因此，如果处理器验证的类型没有指定 `anyone`、`authenticated` 或 [`authorize` 函数](#authorizing-the-request)，则无法通过编译。为了将重点放在规则本身，本页后面的规则示例省略了该属性，但你自己的类型需要加上它。

`String` 字段只接受文本，而诸如 `u32` 之类的数字字段只接受符合其范围的数字，因此你无需为类型本身额外编写规则。

<a id="handling-the-request" name="handling-the-request"></a>
### 处理请求

现在，在你的 `store` 处理器中接收一个 `Valid<T>` 参数。由于它需要读取请求体，因此必须是处理器的最后一个参数：

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::models::Post;

pub async fn store(Valid(form): Valid<StorePost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..form }).await?;

    Ok(redirect!(show, post.id))
}
```

只有当输入符合结构体定义并通过所有规则时，你的 `store` 处理器才会执行。否则，Laravel 会将用户重定向回表单并附带错误信息，而你的处理器根本不会运行。

<a id="saving-the-input-to-a-model" name="saving-the-input-to-a-model"></a>
`fills = Post` 使 `StorePost` 成为 `Post` 模型的填充结构体。它的每个字段都会填充 `Post` 中同名的列，而 `create!` 末尾的 `..form` 会将这些字段复制到新文章中。填充结构体同时还限定了请求唯一可以写入的列。Laravel 会忽略结构体中未声明的任何提交字段，因此用户无法通过在表单中添加 `is_admin=1` 来修改你从未展示给他们的列。要了解更多信息，请参阅模型指南中关于[填充结构体](/rust/docs/0.x/models#fill-structs)的章节。

<a id="reading-the-request-with-the-input" name="reading-the-request-with-the-input"></a>
`Valid<T>` 和 `Request` 都会读取请求体，因此处理器不能同时接收这两个参数。如果你的处理器还需要访问请求对象，请改用 `ValidRequest<T>` 作为最后一个参数。它会像 `Valid<T>` 一样验证 `T`，且其 `into_parts` 方法会返回输入和请求对象。例如，如果你的 `posts` 表中有一个用于审核垃圾信息的 `ip_address` 列，下面的处理器会记录每篇文章的来源地址：

```rust
use laravel::validation::ValidRequest;

pub async fn store(input: ValidRequest<StorePost>) -> laravel::Result<Redirect> {
    let (form, request) = input.into_parts();

    let post = create!(Post { ip_address: request.ip().to_string(), ..form }).await?;

    Ok(redirect!(show, post.id))
}
```

如果你只需要读取输入，就不需要调用 `into_parts`。你可以直接通过 `ValidRequest` 本身读取输入字段（例如 `input.title`），并通过其 `request` 方法获取请求对象。

<a id="optional-fields" name="optional-fields"></a>
### 可选字段

如果用户可以留空某个字段（例如文章的发布日期），请将该字段声明为 `Option`。Laravel 默认的 `TrimStrings` 和 `ConvertEmptyStringsToNull` [中间件](/rust/docs/0.x/middleware)会在验证运行前将空文本输入转换为 `null`，而 `Option` 字段会将 `null` 接收为 `None`。如果用户确实填写了该字段，字段上的其他规则仍会检查其值：

```rust
#[laravel::input]
pub struct StorePost {
    #[validate(required, max_length(255))]
    title: String,
    #[validate(date)]
    publish_on: Option<laravel::time::civil::Date>,
}
```

诸如 `max_length` 和 `date` 之类的普通规则会跳过缺失字段和空白字符串；但只有在可空字段（例如 `Option`）上，它们才会跳过 `null`。如果你希望空值验证失败，请添加 `required`。

<a id="fields-a-request-may-leave-out" name="fields-a-request-may-leave-out"></a>
### 请求中可省略的字段

`Option` 字段无法区分请求中省略的字段和发送为空的字段。HTML 表单会发送所有字段，因此这通常没问题。但 JSON `PATCH` 请求或仅发送变更内容的 Inertia 表单会省略用户未修改的字段。在这些场景下，缺失字段通常意味着“保留当前值”，而 `null` 则意味着“清除该值”。

将这类字段声明为 `Sometimes<T>`。请求中省略的字段会成为 `Sometimes::Missing`，验证会跳过其所有规则（包括 `required`）。请求中发送的字段会成为 `Sometimes::Present`，其规则会照常运行：

```rust
use laravel::validation::Sometimes;

#[laravel::input]
#[validate(authenticated)]
pub struct EditProfile {
    #[validate(required, max_length(255))]
    pub name: Sometimes<String>,
    #[validate(max_length(1000))]
    pub bio: Sometimes<Option<String>>,
}
```

| 请求情况 | `name` | `bio` |
| --- | --- | --- |
| 省略两个字段 | `Missing` | `Missing` |
| 将 `name` 发送为 `"Taylor"` | `Present("Taylor")` | `Missing` |
| 将 `bio` 发送为 `null` 或空白 | `Missing` | `Present(None)` |
| 将 `name` 发送为 `null` 或空白 | 失败："The name field is required." | `Missing` |

因此，`Sometimes` 字段上的 `required` 表示“如果发送了，则不能为空”。对于 `Sometimes<String>` 字段，只要请求中发送了它，即使没有 `required`，也必须包含文本。若要允许已发送的字段为空，请像 `bio` 那样将其声明为 `Sometimes<Option<String>>`。

在处理器中，你可以对该字段进行模式匹配或使用其辅助方法。`present()` 以 `Option` 形式返回已发送的值，`is_missing()` 表示请求是否省略了该字段，而 `is_null()` 表示 `Sometimes<Option<T>>` 字段是否发送为空。当你将[填充结构体](#saving-the-input-to-a-model)保存到模型时，Laravel 会跳过所有 `Missing` 字段，因此这些列会保留其当前值。要了解更多信息，请参阅模型指南中关于[仅更新请求发送的字段](/rust/docs/0.x/models#updating-only-the-fields-a-request-sends)的章节。

<a id="enum-and-id-fields" name="enum-and-id-fields"></a>
### 枚举和 ID 字段

表单通常提供一组固定选项，例如新文章是存为草稿还是立即发布。要接受这些选项之一，请将字段声明为你自己的枚举并为其派生 `Enum`，就像定义[枚举列](/rust/docs/0.x/models#enum-columns)一样。这样，该字段只接受枚举变体的 Serde 名称；例如使用 `#[serde(rename_all = "snake_case")]` 时，`visibility=published` 会解码为 `Visibility::Published`，而 `visibility=archived` 则无法通过验证：

```rust
use laravel::prelude::*;

#[derive(Clone, Copy, Debug, Serialize, Deserialize, Enum)]
#[serde(rename_all = "snake_case")]
pub enum Visibility {
    Draft,
    Published,
}

#[laravel::input]
pub struct StorePost {
    #[validate(required, max_length(255))]
    title: String,
    visibility: Visibility,
}
```

诸如 `one_of` 和 `distinct` 之类的规则会按变体的 Serde 名称进行比较，因此应编写 `one_of("draft")`，而不是变体的 Rust 名称。

有些应用会将 ID 包装在自定义类型中，从而防止将 `CategoryId` 传入原本需要 `UserId` 的地方。为此类包装类型派生 `Newtype` 后，该字段即可接受并验证与其所包装类型相同的输入：

```rust
#[derive(Clone, Copy, Debug, Deserialize, Newtype)]
pub struct CategoryId(i64);

#[laravel::input]
pub struct StorePost {
    #[validate(required, max_length(255))]
    title: String,
    #[validate(min_value(1))]
    category_id: CategoryId,
}
```

<a id="transforming-input-fields" name="transforming-input-fields"></a>
### 转换输入字段

有时你会希望在验证或存储字段之前规范化其大小写，例如将电子邮件地址转为小写，使数据库唯一索引无论用户输入何种大小写都能匹配；或者将国家代码和优惠券代码转为大写。你可以在输入或查询结构体的任意字符串字段上添加 `#[transform(lowercase)]` 或 `#[transform(uppercase)]`：

```rust
use laravel::prelude::*;

use crate::models::User;

#[laravel::input(fills = User)]
#[validate(anyone)]
pub struct RegisterUser {
    #[validate(required, max_length(255))]
    name: String,
    #[transform(lowercase)]
    #[validate(required, email, unique(User::email))]
    email: String,
    #[transform(uppercase)]
    #[validate(required, min_length(2), max_length(2))]
    country: String,
}
```

Laravel 会在请求绑定到结构体时立即运行 `#[transform(..)]`，早于验证规则、动态 `rules` 钩子以及处理器读取该值的时间点。如果用户提交 `Taylor@Example.com`，`unique` 规则会在数据库中查询 `taylor@example.com`，你的处理器也会收到 `taylor@example.com`。当浏览器表单验证失败时，旧输入仍会保留用户最初输入的内容。

`#[transform(..)]` 适用于 `String` 字段、围绕 `String` 的 `Newtype` 包装类型，以及包含字符串的 `Option`、`Sometimes`、`Box`、`Vec`、集合（set）和映射（map）字段。它在 `Valid<T>`、`ValidRequest<T>`、`request.parse()`、`request.json()` 和 `Query<T>` 中均会生效。若要在所有请求中对某个字段进行转换（无论绑定到哪个结构体），请改用带有 [`transform_input`](/rust/docs/0.x/requests#transforming-input) 的中间件。

<a id="bail" name="bail"></a>
### 在字段首次验证失败时停止

有时你会希望在某个字段首次验证失败后停止继续检查该字段，例如在标题已经过长时跳过数据库查询。为此，只需在该字段的规则中添加 `bail`。在下面的示例中，如果标题超过 255 个字符，`unique` 规则就不会查询数据库：

```rust
#[validate(bail, required, max_length(255), unique(Post::title))]
title: String,
```

`bail` 仅停止当前字段的后续检查，其他字段仍会继续验证，因此用户依然可以看到所有需要修正的字段。当诸如 `required` 之类的[存在性规则](#presence-and-acceptance)失败时，即使没有添加 `bail`，Laravel 也会跳过该字段其余的规则。
<a id="validation-responses" name="validation-responses"></a>
### 验证响应

当验证失败时，Laravel 会根据请求类型返回相应的响应：

- 位于 `web` 路由组中的浏览器表单会重定向回上一页。错误信息和已提交的输入会存入会话中，以便表单可以[显示它们](#errors-and-old-input)。
- [Inertia](/rust/docs/0.x/inertia#validation-errors) 表单会收到相同的重定向，且页面会在其 `errors` prop 中接收这些错误。
- 期望接收 JSON 的请求，或位于 `api` 路由组中的路由，会收到包含 JSON 格式错误的 `422 Unprocessable Content` 响应。
- 发送到无会话路由的浏览器请求无法通过重定向传递错误，因此会返回 `422` 错误页面。

JSON 响应包含一个 `message` 字段（其中带有第一条错误以及其余错误的数量）和一个 `errors` 对象（包含每个字段的错误消息）。嵌套字段的键使用点号分隔：

```json
{
    "message": "The title field is required. (and 1 more error)",
    "errors": {
        "title": ["The title field is required."],
        "author.name": ["The author.name field is required."]
    }
}
```

<a id="errors-and-old-input" name="errors-and-old-input"></a>
## 显示错误与旧输入

当 Web 路由上的验证失败时，Laravel 会附带验证错误将用户重定向回原页面，以便你的页面在每个字段旁或在表单上方的摘要中显示这些错误。

#### Inertia

如果你的应用使用 [Inertia](/rust/docs/0.x/inertia#validation-errors)，Laravel 会自动填充页面的 `errors` prop，同时完整保留用户的输入。Inertia 的 `<Form>` 组件通过其 render prop 暴露 `errors`，因此你可以显示单个字段的错误消息，或者遍历表单上的所有错误：

```tsx
import { Form } from "@inertiajs/react";

export default function CreatePost() {
    return (
        <Form action="/posts" method="post">
            {({ errors }) => (
                <>
                    {Object.keys(errors).length > 0 && (
                        <ul className="errors">
                            {Object.entries(errors).map(([field, message]) => (
                                <li key={field}>{message}</li>
                            ))}
                        </ul>
                    )}

                    <label htmlFor="title">Title</label>
                    <input id="title" name="title" />
                    {errors.title && <p className="error">{errors.title}</p>}
                </>
            )}
        </Form>
    );
}
```

#### MiniJinja

当使用 MiniJinja 渲染服务端模板时，Laravel 会将错误信息和已提交的输入闪存到会话中，供下一个请求使用。使用 `error` 读取字段的第一条错误，使用 `old` 将用户之前输入的内容重新填入字段，并传入默认值作为第二个参数用于初始渲染：

```html
<!-- resources/views/posts/create.html -->

<label for="title">Title</label>
<input id="title" name="title" value="{{ old('title', '') }}">

{% if error('title') %}
    <p class="error">{{ error('title') }}</p>
{% endif %}
```

你的视图还会收到一个按字段名作为键的 `errors` 映射，其中包含所有错误，因此 `errors.title` 保存着 `title` 字段的所有错误消息。要在表单上方列出所有错误消息，可以遍历该映射：

```html
{% if errors %}
    <ul class="errors">
        {% for field, messages in errors|items %}
            {% for message in messages %}
                <li>{{ message }}</li>
            {% endfor %}
        {% endfor %}
    </ul>
{% endif %}
```

要查看包含错误显示功能的完整表单示例，请参阅模板指南中的[验证错误与旧输入](/rust/docs/0.x/templates#validation-errors-and-old-input)章节。

如果你需要在处理器中获取旧输入，[`request.old::<String>("title")`](/rust/docs/0.x/requests#old-input) 会按你指定的类型返回提交的值。它支持点分路径（例如 `author.name`），并在该字段未提交或类型不匹配时返回 `None`。

旧输入永远不会包含密码或上传的文件，因此用户需要重新输入这些内容。Laravel 会排除已验证类型中的每一个 [`Password`](/rust/docs/0.x/hashing#password-fields) 字段，以及任何名为 `password`、`password_confirmation` 或 `current_password` 的字段。如果要将其他字段排除在会话之外，可以使用 [`dont_flash`](/rust/docs/0.x/errors#keeping-input-out-of-old-input) 列出它们。

<a id="pages-with-several-forms" name="pages-with-several-forms"></a>
### 包含多个表单的页面

当一个页面包含两个带有相同字段的表单时（例如登录表单和注册表单都有 `email` 字段），可以在每个表单对应的输入类型上为表单命名，以区分各自的错误：

```rust
use laravel::hash::Password;

#[laravel::input]
#[validate(anyone, form = "login")]
pub struct Login {
    #[validate(required, email)]
    email: String,
    #[validate(required)]
    password: Password,
}
```

#### Inertia

Inertia 页面会在对应表单名称下接收已命名表单的错误，例如 `errors.login.email`。向 `<Form>` 传入 `errorBag`，即可自动将其 `errors` render prop 的作用域限定到该表单：

```tsx
import { Form } from "@inertiajs/react";

export default function LoginForm() {
    return (
        <Form action="/login" method="post" errorBag="login">
            {({ errors }) => (
                <>
                    {Object.keys(errors).length > 0 && (
                        <ul className="errors">
                            {Object.entries(errors).map(([field, message]) => (
                                <li key={field}>{message}</li>
                            ))}
                        </ul>
                    )}

                    <label htmlFor="email">Email</label>
                    <input id="email" name="email" type="email" />
                    {errors.email && <p className="error">{errors.email}</p>}
                </>
            )}
        </Form>
    );
}
```

#### MiniJinja

在 MiniJinja 模板中，将表单名称传给 `error` 即可读取该表单的错误消息。`errors` 映射仅保存未命名表单的错误：

```html
{% if error("email", form="login") %}
    <p class="error">{{ error("email", form="login") }}</p>
{% endif %}
```

所有已命名表单的错误也保存在 `form_errors` 中，并以表单名称为键。使用 `form_errors.login` 可以列出 `login` 表单的所有错误，或使用 `form_errors.login.email` 列出单个字段的错误消息：

```html
{% if form_errors.login %}
    <ul class="errors">
        {% for field, messages in form_errors.login|items %}
            {% for message in messages %}
                <li>{{ message }}</li>
            {% endfor %}
        {% endfor %}
    </ul>
{% endif %}
```

#### 限定处理器错误的作用域

处理器在验证之后返回的错误（例如通过 [`invalid!`](#adding-errors-after-validation) 返回的错误）会自动限定到同一个已命名表单的作用域下。例如，由于下面这个处理器接收 `Valid<Login>`，当 `auth.attempt` 拒绝无效凭据时，该错误会在 Inertia 页面中出现在 `errors.login.email` 下，并在 MiniJinja 模板中通过 `error("email", form="login")` 获取：

```rust
use laravel::auth::Auth;
use laravel::prelude::*;

pub async fn login(
    auth: Auth<User>,
    Valid(form): Valid<Login>,
) -> laravel::Result<Redirect> {
    auth.attempt(&form.email, &form.password).await?;

    Ok(Redirect::intended(dashboard::show, ()))
}
```

当页面上的多个表单提交相同的输入类型时（例如每条评论下方的回复表单），请改用隐藏的 `_form` 字段为每个表单命名，例如 `<input type="hidden" name="_form" value="reply-7">`。如果请求为一个本身也定义了名称的类型发送了 `_form` 字段，Laravel 会采用 `_form` 字段中的名称。

<a id="request-hooks" name="request-hooks"></a>
## 基于请求的授权与验证规则

有时，表单需要的不仅仅是静态规则。例如，用于重命名团队的表单应该检查用户是否有权执行该操作，而某条规则也可能取决于当前发起请求的用户。为了将这些逻辑放在表单规则附近，而不是分散在每个接收该表单的处理器中，可以在输入类型上实现 `ValidatesRequest`。

`ValidatesRequest` 包含两个函数。`authorize` 决定谁可以提交该类型，而 `rules` 用于添加依赖于请求的规则。`Valid<T>` 会在你的处理器执行之前运行这两个函数。假设每个 `User` 都有一个 `is_admin` 标记和一个 `is_premium` 套餐。只有管理员可以重命名自己的团队，并且高级版团队可以使用更长的名称：

```rust
use laravel::prelude::*;
use laravel::validation::{Rule, Rules, ValidatesRequest};

#[laravel::input]
pub struct UpdateTeam {
    #[validate(required, max_length(255))]
    name: String,
}

impl ValidatesRequest for UpdateTeam {
    async fn authorize(request: &Request) -> laravel::Result<bool> {
        let admin = request
            .user::<User>()
            .await?
            .is_some_and(|user| user.is_admin);

        Ok(admin)
    }

    async fn rules(&self, request: &Request, rules: Rules) -> laravel::Result<Rules> {
        let premium = request
            .user::<User>()
            .await?
            .is_some_and(|user| user.is_premium);

        Ok(rules.field("name", [Rule::max_length(if premium { 255 } else { 50 })]))
    }
}

pub async fn update(Valid(team): Valid<UpdateTeam>) -> laravel::Result<Redirect> {
    // Only admins get here, with a name that fits their plan...

    Ok(Redirect::back())
}
```

`authorize` 是必需的，而 `rules` 是可选的。如果你省略 `rules`，Laravel 会使用结构体字段上声明的规则进行验证。当你编写了 `rules` 时，它的 `rules` 参数已经包含了结构体上声明的规则。调用 `rules.field("name", ..)` 会向 `name` 字段追加更多规则，而不是替换它原有的规则。因此在这个例子中，团队名称仍然必须通过结构体上的 `required` 和 `max_length(255)`，然后再通过针对用户套餐的长度限制。

只有处理器直接验证的结构体才需要实现 `ValidatesRequest`。无论是[嵌套结构体](#nested-objects)还是[列表项](#validating-lists)，始终使用其自身字段上声明的规则。例如，如果团队表单还接收团队的账单地址，只有 `UpdateTeam` 需要实现 `ValidatesRequest`。Laravel 会使用 `Address` 字段上的规则来校验 `billing_address`：

```rust
#[laravel::input]
pub struct UpdateTeam {
    #[validate(required, max_length(255))]
    name: String,
    billing_address: Address,
}

#[laravel::input]
pub struct Address {
    #[validate(required, max_length(255))]
    street: String,
    #[validate(required)]
    city: String,
}
```

<a id="authorizing-the-request" name="authorizing-the-request"></a>
### 请求授权

`authorize` 会在验证之前运行。如果它返回 `false`，请求将以 `403` 状态码以及 "This action is unauthorized." 消息失败，且 Laravel 不会验证输入。

如果要告诉用户拒绝请求的原因，可以中止请求并返回自定义消息，而不是返回 `false`：

```rust
async fn authorize(request: &Request) -> laravel::Result<bool> {
    let admin = request
        .user::<User>()
        .await?
        .is_some_and(|user| user.is_admin);

    if !admin {
        laravel::abort!(403, "Only team admins can rename a team.");
    }

    Ok(true)
}
```

对于最常见的两种情况，你可以省略编写 `authorize`：

- `#[validate(anyone)]` 允许任何人提交该表单，例如联系表单或登录表单。
- `#[validate(authenticated)]` 允许任何已登录用户提交该表单，例如修改密码表单。访客会收到与 [`Authenticate`](/rust/docs/0.x/authentication#redirecting-guests) 中间件相同的响应：重定向到登录页面，或者对于期望接收 JSON 的请求返回 `401`。

```rust
#[laravel::input]
#[validate(authenticated)]
pub struct UpdateProfile {
    #[validate(required, max_length(255))]
    name: String,
}
```

如果类型同时还需要 `rules` 函数，请自行实现 `ValidatesRequest`，而不要使用这些属性。对于任何已登录用户都可以提交的表单，只需让 `authorize` 返回 `request.authenticated()`：

```rust
impl ValidatesRequest for UpdateProfile {
    async fn authorize(request: &Request) -> laravel::Result<bool> {
        Ok(request.authenticated().await?)
    }

    async fn rules(&self, request: &Request, rules: Rules) -> laravel::Result<Rules> {
        // Add rules that depend on the request...

        Ok(rules)
    }
}
```

当 `authorize` 返回 `false` 时，访客会收到 `403` 响应，而不会被重定向到登录页面。如果需要将访客引导至登录页面，请将 [`Authenticate`](/rust/docs/0.x/authentication#protecting-routes) 中间件附加到该表单的路由上。

<a id="authorizing-with-a-policy" name="authorizing-with-a-policy"></a>
#### 使用策略进行授权

当由[策略（Policy）](/rust/docs/0.x/authorization)决定谁可以提交表单时，可以直接指定策略方法，而无需编写 `authorize`。对于该方法接收的每条记录，传入带有对应路由参数名称的 `route("...")`：

```rust
use crate::policies::PostPolicy;

#[laravel::input]
#[validate(authorize(PostPolicy::update, route("post")))]
pub struct UpdatePost {
    #[validate(required, max_length(255))]
    title: String,
}
```

在诸如 `PUT /posts/{post}` 的路由上，Laravel 会查找该文章，并针对当前用户检查 `PostPolicy::update`。如果被拒绝，则会返回该策略的响应，例如带有相应消息的 `403`。对于不接收记录的方法，请省略参数，例如 `authorize(PostPolicy::create)`。要了解更多信息，请参阅授权指南中的[为表单授权](/rust/docs/0.x/authorization#authorizing-a-form)章节。

<a id="adding-rules-from-the-request" name="adding-rules-from-the-request"></a>
### 根据请求动态添加规则

有时，规则需要用到 URL 中指定的记录。例如，假设客户在 `POST /products/{product}/orders` 下单购买商品，且每个 `Product` 都有一个 `stock` 列。订单请求的数量不应超过该商品的库存。要在 `rules` 函数中查找该商品，请使用路由参数名称调用 `request.model`：

```rust
use laravel::prelude::*;
use laravel::validation::{Rule, Rules, ValidatesRequest};

use crate::models::Product;

#[laravel::input]
pub struct StoreOrder {
    #[validate(required, min_value(1))]
    quantity: u32,
}

impl ValidatesRequest for StoreOrder {
    async fn authorize(request: &Request) -> laravel::Result<bool> {
        Ok(request.authenticated().await?)
    }

    async fn rules(&self, request: &Request, rules: Rules) -> laravel::Result<Rules> {
        let product: Product = request.model("product").await?;

        Ok(rules.field("quantity", [Rule::max_value(product.stock)]))
    }
}
```

如果 URL 中的 ID 没有对应的商品，请求将收到 `404` 响应。Laravel 每次请求只会查询一次该商品，因此你的处理器也可以直接接收 `product: Product` 参数，而不会触发额外查询。

由于 Laravel 会在调用 `rules` 之前将输入解码到你的结构体中，因此在选择要添加哪些规则时，你还可以检查 `self` 上的字段。例如，Webhook 表单可能要求 HTTP Webhook 提供 HTTPS URL，而队列 Webhook 则需要提供标识符：

```rust
use laravel::prelude::*;
use laravel::validation::{Rule, Rules, ValidatesRequest};

#[laravel::input]
pub struct StoreWebhook {
    #[validate(required, one_of("http", "queue"))]
    kind: String,
    #[validate(required)]
    target: String,
}

impl ValidatesRequest for StoreWebhook {
    async fn authorize(request: &Request) -> laravel::Result<bool> {
        Ok(request.authenticated().await?)
    }

    async fn rules(&self, _request: &Request, rules: Rules) -> laravel::Result<Rules> {
        if self.kind == "http" {
            Ok(rules.field("target", [Rule::url(["https"])]))
        } else {
            Ok(rules.field("target", [Rule::alpha_dash()]))
        }
    }
}
```

<a id="validating-in-a-handler" name="validating-in-a-handler"></a>
## 在处理器中进行验证

大多数处理器直接接收 `Valid<T>`。如果你想自行决定验证失败时的处理方式，可以改为接收 `Request` 并调用 `request.validate::<T>()`。如果你对其结果使用 `?`，Laravel 会将浏览器重定向回表单并附带错误信息与用户输入，同时向 API 客户端返回列出错误详情的 `422` JSON 响应：

```rust
use laravel::prelude::*;

pub async fn store(request: Request) -> laravel::Result<Redirect> {
    let form: StorePost = request.validate().await?;

    // Store the post...

    Ok(Redirect::back())
}
```

如果要改为发送自定义响应，可以对 `ValidationError` 进行模式匹配。例如，在一个无需整页刷新即可就地替换表单的页面上，下面的处理器仅返回表单的模板片段。该片段会显示错误信息，并通过 `with_input` 保留用户输入的内容，同时响应状态码为 `422`：

```rust
use laravel::prelude::*;
use laravel::validation::ValidationError;

pub async fn store(request: Request) -> laravel::Result<Response> {
    let form = match request.validate::<StorePost>().await {
        Ok(form) => form,
        Err(ValidationError::Invalid(errors)) => {
            return Ok(view("posts.create", data! {})
                .with_errors(errors)
                .with_input(&request)
                .fragment("form")
                .with_status(StatusCode::UNPROCESSABLE_ENTITY)
                .into_response());
        }
        Err(ValidationError::Failed(error)) => return Err(error),
    };

    // Store the post...

    Ok(redirect!(index).into_response())
}
```

`ValidationError::Invalid` 保存字段验证错误。`ValidationError::Failed` 保存导致验证中止的错误，例如在 [`unique` 规则](#database-records)中发生的数据库故障。使用 `?` 将其返回，以便你的错误处理器能够上报该错误。
<a id="adding-errors-after-validation" name="adding-errors-after-validation"></a>
### 在验证后添加错误

规则每次只检查一个字段，因此它们无法表达应用程序中的每一条业务逻辑。例如，酒店房间是否空闲，不仅取决于客人选择的两个日期，还取决于数据库中已有的预订记录。

对于此类检查，可以先用规则验证能验证的部分，然后在处理器中完成其余检查。如果输入未通过检查，可以使用 `invalid!` 为该字段返回错误。用户将收到与验证失败相同的响应：重定向回表单并附带错误信息和用户输入，或者针对 API 客户端返回 `422` JSON 响应：

```rust
use laravel::prelude::*;
use laravel::time::civil::Date;
use laravel::validation::invalid;

use crate::models::{Booking, Room};

#[laravel::input]
#[validate(authenticated)]
pub struct StoreBooking {
    #[validate(required, exists(Room::id))]
    room_id: i64,
    #[validate(required, label = "arrival date")]
    starts_on: Date,
    #[validate(required, after(starts_on), label = "departure date")]
    ends_on: Date,
}

pub async fn store(Valid(form): Valid<StoreBooking>) -> laravel::Result<Redirect> {
    let taken = Booking::query()
        .filter(Booking::room_id.eq(form.room_id))
        .filter(Booking::starts_on.lt(form.ends_on))
        .filter(Booking::ends_on.gt(form.starts_on))
        .exists()
        .await?;

    if taken {
        invalid!(starts_on => "The room is already booked for some of those dates.");
    }

    // Store the booking...

    Ok(redirect!(bookings::index))
}
```

要使用 `invalid!` 为嵌套字段添加错误，请使用“点”表示法书写字段路径，可以是带引号的字面量（如 `"items.0.quantity"`），也可以是字符串表达式（如 `format!("items.{index}.quantity")`）。要为一个字段提供多条错误消息，请传入一个列表：

```rust
invalid!(
    password => ["The password is too common.", "The password appeared in a data breach."],
    "items.0.quantity" => "Only 3 are left in stock.",
    format!("members.{index}.user_id") => "This user is already a member.",
);
```

如果你想在检查过程中逐步收集错误，可以构建一个 `InvalidInput`，并在每次发现问题时调用 `add` 传入字段名和错误消息。当你从处理器返回这些错误时，Laravel 会将用户重定向回表单并附带你添加的所有错误，或者向 API 客户端返回列出这些错误的 `422` JSON 响应。

例如，下面这个处理器会对照商品库存检查订单中的每一项：

```rust
use laravel::validation::InvalidInput;

use crate::models::Product;

pub async fn store(Valid(order): Valid<StoreOrder>) -> laravel::Result<Redirect> {
    let mut errors = InvalidInput::new();

    for (index, item) in order.items.iter().enumerate() {
        let product = Product::find_or_fail(item.product_id).await?;

        if i64::from(item.quantity) > product.stock {
            errors.add(
                format!("items.{index}.quantity"),
                format!("Only {} are left in stock.", product.stock),
            );
        }
    }

    if !errors.is_empty() {
        return Err(errors.into());
    }

    // Store the order...

    Ok(redirect!(orders::index))
}
```

如果你想将用户发送到表单以外的其他位置（例如他们的购物车），可以自己携带错误进行重定向：

```rust
return Ok(redirect!(cart::show).with_errors(errors));
```

在包含[多个表单](#pages-with-several-forms)的页面上，你添加的错误会自动限定在与验证错误相同的表单作用域内。如果提交了 `_form` 名称，Laravel 会优先使用它，否则回退到该类型上的 `#[validate(form = "...")]` 名称。无论你是直接返回错误，还是将它们附加到重定向或视图上，此规则都适用。如果要改用其他表单作为目标，请调用 `errors.for_form("register")`。

<a id="validating-outside-a-request" name="validating-outside-a-request"></a>
## 在请求之外进行验证

有时你需要检查并非来自请求的数据，例如控制台命令导入的 CSV 文件中的每一行。只需在结构体上派生 `Validate` 来声明该行的规则，构建该结构体，然后调用 `validate`：

```rust
use laravel::validation::{Validate, ValidationError};

#[derive(Validate)]
struct ImportedPost {
    #[validate(required, max_length(255))]
    title: String,
    #[validate(required)]
    body: String,
}

pub async fn import_row(row: &[String]) -> laravel::Result<()> {
    let post = ImportedPost {
        title: row[0].clone(),
        body: row[1].clone(),
    };

    match post.validate().await {
        Ok(()) => {
            // Store the post...
        }
        Err(ValidationError::Invalid(errors)) => {
            for (field, messages) in errors.errors() {
                for message in messages {
                    println!("{field}: {message}");
                }
            }
        }
        Err(ValidationError::Failed(error)) => return Err(error),
    }

    Ok(())
}
```

`validate` 会像检查任何其他 `Validate` 结构体一样检查该结构体的字段。在返回 `laravel::Result` 的处理器内部，你可以直接使用 `?` 传播 `post.validate().await?`，Laravel 会将 `ValidationError::Invalid` 转换为 API 请求的 `422` JSON 响应，或浏览器请求的携带错误的重定向响应。在派生 `Validate` 的同时通过 `#[fills(Post)]` 派生 `Fill`，即可将验证后的结构体直接传递给 `create!` 或 `update!`：

```rust
use laravel::model::{Fill, create};
use laravel::prelude::*;
use laravel::validation::Validate;

use crate::models::{Post, User};

#[derive(Validate, Fill)]
#[fills(Post)]
struct ImportedPost {
    #[validate(required, max_length(255))]
    title: String,
    #[validate(required)]
    body: String,
}

pub async fn import(Authenticated(user): Authenticated<User>) -> laravel::Result<Redirect> {
    let input = ImportedPost {
        title: "Imported post".into(),
        body: "Post contents...".into(),
    };

    input.validate().await?;

    let post = create!(Post { user: &user, ..input }).await?;

    Ok(redirect!(posts::show, &post))
}
```

要了解有关 `Fill` 结构体的更多信息，请查看模型指南中关于 [Fill 结构体](/rust/docs/0.x/models#fill-structs)的章节。

<a id="lenient-input" name="lenient-input"></a>
## 忽略无效值的筛选器

列表页面通常会从查询字符串中读取筛选条件，例如 `/issues?priority=high&assignee=7`。用户会收藏和分享这些 URL，因此某个筛选条件传入时其值可能已经不再有效。对于打开书签的用户来说，重定向回上一页并无帮助，因为没有包含表单的上一页可以用来显示错误。更好的做法是丢弃无效的筛选条件并直接显示列表。

使用 `#[laravel::query]` 标记你的筛选器结构体，并通过 `Query<T>` 提取它。每个带有回退值（`Option<T>`、`#[default]` 或 `#[default = value]`）的字段都是宽松处理的：如果参数为空白、无法解码（例如未知的枚举值，或者 `i64` 字段收到 `assignee=abc`）或未通过其 `#[validate(..)]` 规则，Laravel 会丢弃该字段并使用其回退值，同时保留其余字段：

```rust
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;

#[derive(Deserialize, Serialize, Enum)]
#[serde(rename_all = "snake_case")]
pub enum Priority {
    Low,
    High,
}

#[laravel::query]
#[derive(Serialize)]
pub struct IssueFilters {
    priority: Option<Priority>,
    assignee: Option<i64>,
    #[default]
    #[validate(max_length(100))]
    q: String,
    #[default = 1]
    #[validate(min_value(1))]
    page: u32,
    #[default]
    labels: Vec<i64>,
}

pub async fn index(Query(filters): Query<IssueFilters>) -> Page {
    // Query the issues that match the filters...

    inertia::render("Issues/Index", props! { filters })
}
```

访问 `/issues?priority=bogus&assignee=7&page=0` 时，到达处理器的 `priority` 为 `None`，`assignee` 为 `Some(7)`，`page` 为 `1`。没有 `Option` 或 `#[default]` 的字段仍为必填项，在缺失或无效时会返回 `400 Bad Request` 响应。要了解更多信息，请查看[查询字符串输入](/rust/docs/0.x/requests#query-string-input)。

处理器会将筛选条件传回页面，以便页面展示当前应用了哪些筛选条件。由于 Inertia 会以 JSON 格式将 props 发送到浏览器，因此 `IssueFilters` 和 `Priority` 也派生了 `Serialize`。

<a id="rules" name="rules"></a>
## 可用规则

以下各节列出了 Laravel 包含的所有规则，并按每条规则所检查的值类型进行了分组。每个小节的表格都展示了规则在字段的 `#[validate(...)]` 属性中的写法，这也是你通常放置它们的位置：

```rust
#[laravel::input]
pub struct StorePost {
    #[validate(required, max_length(100))]
    title: String,
    #[validate(required, one_of("draft", "published"))]
    status: String,
}
```

如果你选择在代码中添加规则（例如在 [`rules` 函数](#adding-rules-from-the-request)中），每条规则都有一个同名的 `Rule` 构造函数。接受多个值的规则（如 `one_of`）则以数组形式接收这些值：

```rust
rules
    .field("title", [Rule::required(), Rule::max_length(100)])
    .field("status", [Rule::required(), Rule::one_of(["draft", "published"])])
```

大多数规则会跳过缺失的字段和空白字符串。对于必须有值的字段，请添加 `required`。

<a id="text-and-choices" name="text-and-choices"></a>
### 文本与选项

| 属性 | 值满足以下条件时通过 |
| --- | --- |
| `string` | 文本。`String` 字段默认已包含此规则 |
| `min_length(3)` | 至少包含 3 个字符的文本 |
| `max_length(255)` | 最多包含 255 个字符的文本 |
| `one_of("draft", "published")` | 给定选项之一 |
| `not_one_of("admin", "root")` | 不属于任何给定选项 |
| `confirmed` | 与 `<name>_confirmation` 字段相同，例如 `password_confirmation` |
| `same(email)` | 与另一个字段相同 |
| `different(username)` | 与另一个字段不同 |
| `alpha` | 仅包含字母（支持任意语言），例如 `José` |
| `alpha_num` | 任意语言的字母和数字 |
| `alpha_dash` | 任意语言的字母、数字、短横线和下划线 |
| `ascii` | 仅包含 ASCII 字符。可将其与 `alpha_dash` 组合使用，用于验证诸如 `jane_doe` 的用户名 |
| `lowercase` | 全为小写字母 |
| `uppercase` | 全为大写字母 |
| `starts_with("+1", "+44")` | 以给定前缀之一开头 |
| `ends_with(".jpg", ".png")` | 以给定后缀之一结尾 |
| `doesnt_start_with("_")` | 不以任何给定前缀开头 |
| `doesnt_end_with(".exe")` | 不以任何给定后缀结尾 |
| `digits(4)` | 恰好为 4 位数字 |
| `digits_between(4, 6)` | 4 到 6 位数字之间 |
| `min_digits(4)` | 至少 4 位数字 |
| `max_digits(6)` | 最多 6 位数字 |

长度按字符数而非字节数计算，且边界值包含在内。

<a id="numeric-bounds" name="numeric-bounds"></a>
### 数字

| 属性 | 值满足以下条件时通过 |
| --- | --- |
| `min_value(1)` | 至少为 1 |
| `max_value(100)` | 至多为 100 |
| `between(0.0, 5.0)` | 介于 0 到 5 之间（含边界） |
| `gt(minimum)` | 大于另一个字段 |
| `gte(minimum)` | 大于或等于另一个字段 |
| `lt(price)` | 小于另一个字段 |
| `lte(price)` | 小于或等于另一个字段 |
| `decimal(2)` | 恰好包含 2 位小数的数字 |
| `decimal(2, 4)` | 包含 2 到 4 位小数的数字 |
| `multiple_of(12)` | 12 的倍数 |

这些规则比较的是数值而非文本长度，并且支持以文本形式发送的数字（例如表单中的 `"12.50"`）。例如，下面这个表单接受 1 到 100 件商品的订单，以及一个可选的 0 到 5 分的评分：

```rust
#[laravel::input]
pub struct StoreOrder {
    #[validate(required, min_value(1), max_value(100))]
    quantity: u32,
    #[validate(between(0.0, 5.0))]
    rating: Option<f64>,
}
```

<a id="comparing-numeric-fields" name="comparing-numeric-fields"></a>
`gt`、`gte`、`lt` 和 `lte` 指定的始终是另一个字段，绝不能是字面量数字。若要指定固定限制，请使用 `min_value`、`max_value` 或 `between`。当另一个字段缺失时比较会失败，因此如果客户端必须发送该字段，请为其添加 `required`：

```rust
#[laravel::input]
pub struct PriceRange {
    #[validate(required, min_value(0), label = "minimum price")]
    minimum: u64,
    #[validate(required, gte(minimum), label = "maximum price")]
    maximum: u64,
}
```

<a id="decimal-places-and-multiples" name="decimal-places-and-multiples"></a>
#### 小数位数与倍数

`decimal` 统计的是用户输入的小数位数。使用 `decimal(2)` 时，`"12.50"` 会通过验证，而 `"12"`、`"12.5"` 和 `"12.500"` 则会失败。如果价格不能为负数，请添加 `min_value(0)`：

```rust
use laravel::numeric::Decimal;

#[laravel::input]
pub struct StoreProduct {
    #[validate(required, decimal(2), min_value(0))]
    price: Decimal,
    #[validate(required, multiple_of(12))]
    quantity: u32,
}
```

对于金额及其他需要精确表示的数值，请使用 `laravel::numeric::Decimal` 而非 `f64`。`Valid<T>` 会将表单文本和 JSON 数字解码为 `Decimal` 而不进行舍入，并且[数据库](/rust/docs/0.x/database#decimals)也会精确存储该值。`f64` 字段接收到的则只是近似值。

<a id="calendar-dates" name="calendar-dates"></a>
### 日期与时间

| 属性 | 值满足以下条件时通过 |
| --- | --- |
| `date` | 真实有效的日历日期，例如 `2024-02-29` |
| `datetime` | 带有 UTC 偏移量的时间戳，例如 `2024-02-29T09:30:00Z` |
| `date_format("%d/%m/%Y")` | 符合指定格式之一的文本 |
| `timezone` | 时区名称，例如 `America/Chicago` |
| `after(starts_on)` | 晚于另一个字段的日期或时间 |
| `after_or_equal(starts_on)` | 等于或晚于另一个字段的日期或时间 |
| `before(ends_on)` | 早于另一个字段的日期或时间 |
| `before_or_equal(ends_on)` | 等于或早于另一个字段的日期或时间 |
| `date_equals(starts_on)` | 与另一个字段的日期或时间相同 |
| `after_today` | 晚于今天的日期 |
| `today_or_after` | 今天或之后的日期 |
| `before_today` | 早于今天的日期 |
| `today_or_before` | 今天或之前的日期 |

HTML 的 `<input type="date">` 会提交类似 `2024-02-29` 的日期。将字段声明为 [`laravel::time::civil::Date`](/rust/docs/0.x/time)，Laravel 就会像 `date` 规则一样检查该值是否为真实有效的日历日期。随后你的处理器将收到一个强类型的日期值：

```rust
use laravel::time::civil::Date;

#[laravel::input]
pub struct StoreBooking {
    #[validate(required, today_or_after, label = "arrival date")]
    starts_on: Date,
    #[validate(required, after_or_equal(starts_on), label = "departure date")]
    ends_on: Date,
}
```

在此示例中，客人可以预订从今天或之后开始、且在开始当天或之后结束的住宿。Laravel 使用其时钟所采用的 UTC 时区中的今天日期进行比较，因此对于世界其他地区的用户来说，UTC 的今天可能已经是当地的明天。

`timezone` 接受来自 IANA 时区数据库的名称，例如 `America/Chicago` 或 `UTC`。将该字段声明为 `String`，当你希望以用户所在时区显示时间时，将其传递给 `in_tz`。例如，`laravel::now().in_tz(&form.timezone)?` 会以 `ZonedDateTime` 的形式返回该时区的当前时间。要了解更多信息，请查看日期与时间指南中关于[时区](/rust/docs/0.x/time#timezones)的章节。

<a id="date-times" name="date-times"></a>
#### 日期时间

`datetime` 要求提供包含秒数和 UTC 偏移量的 RFC 3339 时间戳，例如 `2024-02-29T09:30:00Z` 或 `2024-02-29T09:30:00-05:00`。[`laravel::time::Timestamp`](/rust/docs/0.x/time) 字段会像 `datetime` 规则一样自行检查此格式，而你的处理器则会接收到该值所描述的时间点。当 `after` 等规则比较两个时间戳时，它们比较的是时间戳所表示的实际时刻，而非字面上的时钟时间。例如，`2024-02-29T09:30:00-05:00` 晚于 `2024-02-29T10:00:00Z`，因为纽约的 9:30 相当于 UTC 的 14:30：

```rust
use laravel::time::Timestamp;

#[laravel::input]
pub struct StoreAppointment {
    #[validate(required, label = "start time")]
    starts_at: Timestamp,
    #[validate(required, after(starts_at), label = "end time")]
    ends_at: Timestamp,
}
```

> [!NOTE]
> HTML 的 `<input type="datetime-local">` 提交的时间不带时区偏移量，因此无法通过 `datetime` 验证。请使用 `date_format("%Y-%m-%dT%H:%M")` 对其进行验证，并在处理器中自行选择时区。
<a id="date-formats" name="date-formats"></a>
#### 日期格式

`date` 和 `datetime` 规则仅接受浏览器日期输入框和大多数 API 发送的标准格式，例如 `2024-02-29`。有时日期会以其他格式传入，例如用户在普通文本输入框中输入的生日 `29/02/2024`。对于这些字段，请改用 `date_format`，并传入你期望的格式，该格式使用 [strftime 格式](https://docs.rs/jiff/latest/jiff/fmt/strtime/index.html) 编写，例如 `%d/%m/%Y`。文本必须是严格符合该格式的真实日期，因此 `%d/%m/%Y` 会同时拒绝 `29/02/2023` 和 `1/02/2024`。

由于该文本不是标准格式，请将字段声明为 `String`，并在验证后再将其解析为日期：

```rust
use laravel::time::civil::Date;
use laravel::validation::Valid;

#[laravel::input]
#[validate(authenticated)]
pub struct UpdateProfile {
    #[validate(required, date_format("%d/%m/%Y"))]
    birthday: String,
}

pub async fn update(Valid(form): Valid<UpdateProfile>) -> laravel::Result<Redirect> {
    let birthday = Date::strptime("%d/%m/%Y", &form.birthday)?;

    // Store the birthday...

    Ok(Redirect::back())
}
```

诸如 `after` 和 `today_or_after` 之类的日期比较规则仅支持标准格式。因此，如果要比较以其他格式传入的日期，请在处理器中解析它并在其中进行比较。

<a id="formats" name="formats"></a>
### 格式

| 属性 | 当值为以下情况时通过 |
| --- | --- |
| `email` | 电子邮件地址 |
| `url` | `http` 或 `https` URL |
| `url("https", "wss")` | 使用其中任一协议方案的 URL |
| `uuid` | 带连字符形式的 UUID |
| `uuid(7)` | 版本 7 的 UUID |
| `ulid` | ULID |
| `ip` | IPv4 或 IPv6 地址 |
| `ipv4` | IPv4 地址 |
| `ipv6` | IPv6 地址 |
| `mac_address` | MAC 地址 |
| `hex_color` | 颜色值，例如 `#1e90ff` |
| `json` | JSON 文本 |
| `base64` | 带填充的 Base64 文本 |
| `regex(r"\A[A-Z]{3}\z")` | 匹配该模式的文本 |
| `not_regex(r"(?i)admin")` | 不匹配该模式的文本 |

例如，下面的表单会检查联系人的电子邮件地址、可选的网站以及必须使用 HTTPS 的回调 URL：

```rust
#[laravel::input]
pub struct UpdateContact {
    #[validate(required, email)]
    email: String,
    #[validate(url)]
    website: Option<String>,
    #[validate(url("https").message("Please enter an HTTPS callback URL."))]
    callback: Option<String>,
}
```

大多数情况下，你不需要使用 `ip`、`uuid` 或 `ulid` 规则。相反，直接使用字段所保存的类型来声明该字段即可，例如用 `std::net::IpAddr`、`Ipv4Addr` 或 `Ipv6Addr` 表示 IP 地址，或用 `laravel::str::Uuid` 或 `laravel::str::Ulid` 表示 ID。Laravel 会像对应规则那样检查值的格式，并在格式错误时显示该规则的错误消息。随后你的处理器就会收到已解析的值：

```rust
use std::net::IpAddr;

use laravel::str::Uuid;

#[laravel::input]
pub struct StoreDevice {
    device_id: Uuid,
    address: IpAddr,
}
```

仅在 `String` 字段上使用这些规则，或者在需要指定 UUID 版本时使用（例如 `uuid(7)`）。

<a id="regular-expressions" name="regular-expressions"></a>
#### 正则表达式

模式使用 [Rust 正则表达式语法](https://docs.rs/regex/latest/regex/#syntax)，无需 `/` 分隔符。模式默认会在文本中的任意位置进行匹配，因此请使用 `\A` 和 `\z` 进行锚定以匹配整个值：

```rust
#[laravel::input]
pub struct StoreProduct {
    #[validate(required, regex(r"\A[A-Z]{3}-[0-9]{4}\z"))]
    sku: String,
}
```

Rust 的正则表达式语法不支持环视（look-around）或反向引用。

<a id="presence-and-acceptance" name="presence-and-acceptance"></a>
### 存在性与接受度

| 属性 | 当字段为以下情况时通过 |
| --- | --- |
| `required` | 存在且不为空。`0` 和 `false` 可以通过 |
| `filled` | 如果存在，则不为空 |
| `present` | 存在，即使为空 |
| `missing` | 缺失。即使是 `null` 也会失败 |
| `prohibited` | 缺失或为空 |
| `accepted` | `"yes"`、`"on"`、`"1"`、`1`、`true` 或 `"true"` |
| `declined` | `"no"`、`"off"`、`"0"`、`0`、`false` 或 `"false"` |

空值指的是 `null`、空白文本或空列表。与其他规则不同，这些规则会检查缺失或为空的字段。当其中某条规则失败时，Laravel 会跳过该字段后续的规则。唯一例外的是 `prohibited` 规则：如果用户本不该发送的字段同时格式有误，用户会看到这两条错误。要了解仅当另一个字段具有特定值时才生效的规则（例如 `required_if`），请参阅[条件规则](#conditional-rules)。

对于用户必须勾选的复选框（例如接受服务条款），请使用 `accepted`。浏览器根本不会提交未勾选的复选框，因此请为可选复选框的 `bool` 字段加上 `#[serde(default)]`。如果没有它，未勾选的复选框会失败并提示 "The newsletter field is required."：

```rust
use laravel::hash::Password;

#[laravel::input]
pub struct Register {
    #[validate(required, email)]
    email: String,
    #[validate(required, password, confirmed)]
    password: Password,
    #[validate(accepted)]
    terms: bool,
    #[serde(default)]
    newsletter: bool,
}
```

<a id="database-records" name="database-records"></a>
### 数据库记录

`unique` 用于检查表中没有任何行已包含提交的值，例如已被占用的电子邮件地址。`exists` 用于检查表中存在某一行包含提交的值，例如用户选择的分类 ID。向每条规则传入要检查的[模型](/rust/docs/0.x/models)列：

```rust
use crate::models::{Category, Post, Tag};

#[laravel::input]
pub struct StorePost {
    #[validate(required, max_length(255), unique(Post::slug))]
    slug: String,
    #[validate(required, exists(Category::id))]
    category_id: i64,
    #[validate(bail, max_items(20), each(exists(Tag::id)))]
    tag_ids: Vec<i64>,
}
```

这些规则会在模型的[数据库连接](/rust/docs/0.x/database)上查询该模型对应的表。字段的类型必须与列的类型匹配，因此带有 `exists(Category::id)` 的 `String` 字段无法通过编译。

对于没有模型的表，请依次传入表名和列名，例如 `exists("categories", "id")`。如果省略列名，规则会使用字段的 Rust 名称，因此在 `slug` 字段上使用 `unique("posts")` 会检查 `posts.slug`。使用表名时始终查询默认连接。

每条规则检查一个值。要检查列表中的每个 ID，请使用 `each(exists(..))`。这会为每一项执行一次查询，因此请使用 `max_items` 限制列表长度并添加 `bail`，以便在执行任何查询之前拦截过长的列表。

比较操作遵循列的排序规则（collation）。使用不区分大小写排序规则的 MySQL 列在行数据为 `taylor@example.com` 时也能匹配到 `Taylor@example.com`，而 PostgreSQL 和 SQLite 则会精确比较文本。对于电子邮件地址等字段，请添加 `#[transform(lowercase)]`，以便在验证和存储之前对值进行规范化，详见[转换输入字段](#transforming-input-fields)。

<a id="ignoring-a-row" name="ignoring-a-row"></a>
#### 忽略特定行

当用户更新个人资料时，他们当前的电子邮件地址已经存在于 `users` 表中，因此普通的 `unique` 规则会将其报告为已被占用。添加 `ignore = user` 可以跳过当前已登录用户对应的行：

```rust
#[laravel::input]
pub struct UpdateProfile {
    #[validate(required, email, unique(User::email, ignore = user))]
    email: String,
}
```

编辑其他记录的页面也有同样的问题。在 `PUT /teams/{team}` 中，团队自己的行已经保存了它当前的名称。添加 `ignore = route("team")` 即可跳过 URL 中指定的团队：

```rust
use laravel::model::update;
use laravel::prelude::*;

use crate::models::Team;

#[laravel::input(fills = Team)]
#[validate(authenticated)]
pub struct UpdateTeam {
    #[validate(required, unique(Team::name, ignore = route("team")))]
    name: String,
}

// PUT /teams/{team}
pub async fn update(
    mut team: Team,
    Valid(input): Valid<UpdateTeam>,
) -> laravel::Result<Redirect> {
    update!(team { ..input }).await?;

    Ok(Redirect::back())
}
```

该规则会像处理器参数 `team: Team` 一样查找该团队，因此它同样适用于使用 slug 的团队路由。

`ignore = user` 会从会话中读取用户，因此它需要带有会话或[请求守卫](/rust/docs/0.x/authentication)的路由。当 ID 来自其他地方时，请在 [`rules` 函数](#adding-rules-from-the-request)中通过 `Rule::unique(..).ignore(id)` 添加规则，或者在处理器中检查记录并使用 [`invalid!`](#adding-errors-after-validation) 返回错误。

<a id="filtering-rows" name="filtering-rows"></a>
#### 过滤行

有时只有部分行应当被纳入检查，例如尚未归档的分类。`filter` 可将 `unique` 或 `exists` 规则限制在满足特定[查询构造器条件](/rust/docs/0.x/queries#conditions)的行上。例如，下面这条规则只接受未归档的分类：

```rust
use crate::models::Category;

#[laravel::input]
pub struct StorePost {
    #[validate(required, exists(Category::id, filter = Category::archived_at.is_null()))]
    category_id: i64,
}
```

可以使用 `&`、`|` 和 `!` 组合条件，例如 `filter = Category::active.eq(true) & !Category::hidden.eq(true)`。当使用表名时，请使用 `laravel::db::col` 编写条件，例如 `exists("categories", "id", filter = col("archived_at").is_null())`。

在使用[路由模型绑定](/rust/docs/0.x/models#route-model-binding)的路由上（例如 `POST /projects/{project}/issues`），过滤条件通常需要用到绑定的模型。在这里，Issue 的标签必须属于 URL 中的项目。要将某个列与该项目的主键进行比较，请在条件中编写 `route::<Project>("project")`。规则会查找 `{project}` 所指代的项目，并将该列与其主键进行比较：

```rust
use laravel::prelude::*;

use crate::models::{Label, Project};

#[laravel::input]
#[validate(authenticated)]
pub struct StoreIssue {
    #[validate(required, max_length(255))]
    title: String,
    #[serde(default)]
    #[validate(
        max_items(10),
        each(exists(Label::id, filter = Label::project_id.eq(route::<Project>("project")))),
    )]
    label_ids: Vec<i64>,
}

// POST /projects/{project}/issues
pub async fn store(
    project: Project,
    Valid(input): Valid<StoreIssue>,
) -> laravel::Result<Redirect> {
    // Create the issue...

    Ok(Redirect::back())
}
```

来自其他项目的标签会验证失败，并提示 "The selected label_ids.0 is invalid."。

当条件需要一个非模型的路由参数时，请在 [`rules` 函数](#adding-rules-from-the-request)中添加规则。例如，如果邀请的电子邮件地址必须在路由指定的团队内唯一，可以读取该路由参数并用它来过滤 `Rule::unique`：

```rust
use laravel::prelude::*;
use laravel::validation::{Rule, Rules, ValidatesRequest};

use crate::models::Member;

#[laravel::input]
pub struct StoreInvitation {
    #[validate(required, email)]
    email: String,
}

impl ValidatesRequest for StoreInvitation {
    async fn authorize(request: &Request) -> laravel::Result<bool> {
        Ok(request.authenticated().await?)
    }

    async fn rules(&self, request: &Request, rules: Rules) -> laravel::Result<Rules> {
        let team: i64 = request
            .route("team")
            .and_then(|id| id.parse().ok())
            .or_abort(404)?;

        Ok(rules.field(
            "email",
            [Rule::unique(Member::email).filter(Member::team_id.eq(team))],
        ))
    }
}
```

`Rule::unique` 和 `Rule::exists` 会返回构建器（builder），因此你可以链式调用 `ignore` 和 `filter` 等选项。由于构建器与其他规则的类型不同，请将它与其他规则组合在元组（tuple）中，而不是数组中：

```rust
rules.field(
    "email",
    (
        Rule::max_length(255),
        Rule::unique(Member::email).filter(Member::team_id.eq(team)),
    ),
)
```

<a id="passwords" name="passwords"></a>
### 密码

当用户设置新密码时（例如在注册和密码重置表单中），你通常希望所有表单都执行相同的复杂度要求。`password` 规则会根据应用程序的默认密码规则验证字段：

```rust
use laravel::hash::Password;

#[laravel::input]
pub struct ResetPassword {
    #[validate(required, email)]
    email: String,
    #[validate(required, password, confirmed)]
    password: Password,
}
```

默认情况下，`password` 规则要求至少 8 个字符。要在同一处自定义应用程序的密码要求，请在 `src/app.rs` 的 `with_services` 中注册一个 `PasswordRule`：

```rust
use laravel::validation::PasswordRule;

Application::configure()
    .with_services(|app| {
        app.instance(PasswordRule::min(8).letters().mixed_case().numbers());
    })
```

| 方法 | 要求 |
| --- | --- |
| `PasswordRule::min(8)` | 至少 8 个字符 |
| `max(64)` | 最多 64 个字符 |
| `letters()` | 至少一个字母 |
| `mixed_case()` | 至少一个大写字母和一个小写字母 |
| `numbers()` | 至少一个数字 |
| `symbols()` | 至少一个符号，例如标点符号或空格 |

如果特定表单需要不同于应用程序默认设置的密码要求（例如管理员密码需要 12 个字符和一个符号），请直接将这些选项传递给 `password` 规则：

```rust
#[validate(required, password(min = 12, symbols), confirmed)]
password: Password,
```

<a id="current-password" name="current-password"></a>
### 当前密码

`current_password` 用于检查字段是否与当前已登录用户的密码匹配。请将其用于更改用户密码或电子邮件地址的表单中：

```rust
use laravel::hash::Password;

#[laravel::input]
pub struct UpdatePassword {
    #[validate(required, current_password)]
    current_password: Password,
    #[validate(required, password, confirmed)]
    password: Password,
}
```

对于密码错误的情况以及访客用户，该规则都会验证失败并提示 "The password is incorrect."。与 `ignore = user` 一样，它会从会话或[请求守卫](/rust/docs/0.x/authentication)中读取用户。

请像该表单这样，将密码字段声明为 `laravel::hash::Password` 而不是 `String`。`Password` 可以防止明文密码出现在日志中，并且 Laravel 永远不会将其作为旧输入闪存到会话中。要了解更多信息，请参阅哈希指南中关于[密码字段](/rust/docs/0.x/hashing#password-fields)的章节。
<a id="files" name="files"></a>
### 文件

要验证[上传的文件](/rust/docs/0.x/requests#files)，请将其声明为 `UploadedFile` 字段并在该字段上添加文件规则。随后，你的处理器便会在验证后的结构体中接收到该文件，从而可以对其进行存储：

```rust
use laravel::http::UploadedFile;
use laravel::prelude::*;

#[laravel::input]
#[validate(authenticated)]
pub struct UpdateProfile {
    #[validate(required, max_length(255))]
    name: String,
    #[validate(required, image, max_kilobytes(2048))]
    avatar: UploadedFile,
    #[validate(mimes("pdf"), max_kilobytes(10240))]
    resume: Option<UploadedFile>,
}

pub async fn update(Valid(form): Valid<UpdateProfile>) -> laravel::Result<Redirect> {
    let path = form.avatar.store("avatars").disk("public").await?;

    // Save the avatar's path...

    Ok(Redirect::back())
}
```

对于可选文件，请使用 `Option<UploadedFile>`。对于名为 `photos[]` 的 `<input type="file" multiple>`，请使用 `Vec<UploadedFile>`，规则会检查其中的每一个文件。`min_items` 和 `max_items` 用于限制列表中包含的文件数量。

| 属性 | 字段满足以下条件时通过验证 |
| --- | --- |
| `file` | 是一个上传的文件 |
| `image` | 是 JPEG、PNG、GIF、BMP 或 WebP 图片 |
| `mimes("pdf", "video/*")` | 是这些类型之一的文件，按扩展名指定（如 `pdf`）或按 MIME 类型指定（如 `video/*` 表示任意视频） |
| `extensions("csv")` | 文件名包含这些扩展名之一的文件 |
| `min_kilobytes(10)` | 大小至少为 10 KB 的文件 |
| `max_kilobytes(2048)` | 大小至多为 2,048 KB 的文件 |

`image` 和 `mimes` 会检查文件的内容，而不是用户为其指定的名称，因此重命名后的文本文件无法通过 `image` 验证。SVG 也无法通过 `image` 验证，因为 SVG 可能包含脚本。

像 CSV 这样的文本格式，其内容中没有任何可用于识别它的特征，因此 `mimes("csv")` 会拒绝所有 CSV 文件。对于这类文件，请改用 `extensions` 进行检查。它只查看文件名的末尾（例如 `.csv`），因此无法判断名为 `contacts.csv` 的文件是否真的是 CSV。

[`LimitUploads`](/rust/docs/0.x/middleware#body-size) 中间件会在验证读取表单之前拒绝过大的表单，因此请将其限制设置为高于你最大的 `max_kilobytes` 值。

<a id="conditional-rules" name="conditional-rules"></a>
## 条件规则

某些字段仅在另一个字段具有特定值时才有意义。当客户选择配送时，收货地址是必需的，而此时自提说明则毫无意义。将此类字段声明为 `Option`，以便在其条件不适用时可以缺省：

```rust
#[laravel::input]
pub struct StoreShipment {
    #[validate(required, one_of("ship", "pickup"))]
    delivery: String,
    #[validate(required_if(delivery, "ship"))]
    address: Option<String>,
    #[validate(prohibited_if(delivery, "ship"))]
    pickup_notes: Option<String>,
}
```

| 属性 | 字段必须填写，或必须为空 |
| --- | --- |
| `required_if(delivery, "ship")` | 当 `delivery` 为 `ship` 时必填 |
| `required_unless(delivery, "pickup")` | 除非 `delivery` 为 `pickup`，否则必填 |
| `required_with(phone, email)` | 当任一指定字段不为空时必填 |
| `required_with_all(phone, email)` | 当所有指定字段都不为空时必填 |
| `required_without(phone, email)` | 当任一指定字段为空时必填 |
| `required_without_all(phone, email)` | 当所有指定字段都为空时必填 |
| `required_if_accepted(terms)` | 当该字段被[接受](#presence-and-acceptance)时必填 |
| `required_if_declined(terms)` | 当该字段被拒绝时必填 |
| `prohibited_if(delivery, "pickup")` | 当 `delivery` 为 `pickup` 时必须为空 |
| `prohibited_unless(delivery, "ship")` | 除非 `delivery` 为 `ship`，否则必须为空 |
| `prohibited_if_accepted(terms)` | 当该字段被接受时必须为空 |
| `prohibited_if_declined(terms)` | 当该字段被拒绝时必须为空 |
| `prohibits(phone, email)` | 当前字段不为空时，其他指定字段必须为空 |
| `accepted_if(delivery, "ship")` | 当 `delivery` 为 `ship` 时必须为已接受 |
| `declined_if(delivery, "ship")` | 当 `delivery` 为 `ship` 时必须为已拒绝 |

若要无论字段值如何都检查该字段是否已提交，请使用 `present_if`、`present_unless`、`present_with`、`present_with_all`、`missing_if`、`missing_unless`、`missing_with` 或 `missing_with_all`。

条件规则中指定的字段与该规则属于同一个结构体。因此，当表单发送一个地址列表时，每个地址都会检查其自身的国家/地区。在这个示例中，美国的地址必须包含州（state），而加拿大的地址则不需要：

```rust
#[laravel::input]
pub struct StoreShipments {
    #[validate(required)]
    addresses: Vec<Address>,
}

#[laravel::input]
pub struct Address {
    #[validate(required)]
    country: String,
    #[validate(required_if(country, "US"))]
    state: Option<String>,
}
```

要检查嵌套结构体中的字段，请通过结构体的字段路径来引用它。例如，当订单的收货地址位于美国时，该订单要求提供电话号码：

```rust
#[laravel::input]
pub struct StoreOrder {
    shipping: Address,
    #[validate(required_if(shipping.country, "US"))]
    phone: Option<String>,
}
```

条件规则通过其他字段的 Rust 名称来引用它们，即使请求使用不同的名称发送这些字段也是如此。例如，JavaScript 客户端可能会发送 `shippingCountry` 和 `phoneNumber`，而 `#[serde(rename_all = "camelCase")]` 会将它们映射到结构体的 `shipping_country` 和 `phone_number` 字段。规则中仍然写为 `shipping_country`，并且字段路径的每一段都会在编译时进行检查，因此拼写错误的字段无法通过编译：

```rust
#[laravel::input]
#[serde(rename_all = "camelCase")]
pub struct StoreOrder {
    shipping_country: String,
    #[validate(required_if(shipping_country, "US"))]
    phone_number: Option<String>,
}
```

你在代码中添加的规则（例如在 [`rules` 函数](#adding-rules-from-the-request)中）直接作用于请求的输入，因此它们会按照请求发送的名称来指定字段，例如 `"phoneNumber"`。

规则用于比较的值必须完全匹配，因此当请求发送 `"us"` 时，`required_if(country, "US")` 不会生效。

布尔值和数字的匹配则更为宽松。HTML 表单会将所有值作为文本发送，因此选中的复选框在到达时会是 `"on"` 而不是 `true`。Laravel 考虑到了这一点，因此无论 JSON 客户端发送 `true` 还是表单发送 `"on"`，`required_if(enabled, true)` 都会生效。同样，`required_if(count, 2)` 可以同时匹配 `2` 和 `"2"`。

<a id="nested-objects" name="nested-objects"></a>
## 嵌套对象

有时请求会将相关字段嵌套在一个对象中，例如结账时的收货地址和账单地址。JSON 客户端会将每个地址作为一个对象发送，如 `{"shipping": {"city": "Chicago"}}`，而 HTML 表单则使用方括号命名地址字段，如 `<input name="shipping[city]">`。Laravel 会将这两种形式读取为相同的结构。

要验证嵌套对象，请将其声明为带有 `#[laravel::input]` 标记的独立结构体，例如 `Address` 结构体。随后，该类型的字段（如 `shipping: Address`）就会使用 `Address` 结构体的规则来检查该嵌套对象：

```rust
#[laravel::input]
pub struct StoreOrder {
    shipping: Address,
    billing: Option<Address>,
}

#[laravel::input]
pub struct Address {
    #[validate(required, max_length(255))]
    street: String,
    #[validate(required)]
    city: String,
    country: String,
    #[validate(required_if(country, "US"))]
    postal_code: Option<String>,
}
```

如果收货地址缺少城市，Laravel 会在 `shipping.city` 下报告该错误，以便你的表单将其显示在对应的输入框旁边。`billing` 字段是一个 `Option`，因此客户可以省略账单地址（例如将账单寄往收货地址）。当请求确实包含账单地址时，Laravel 会使用相同的 `Address` 规则对其进行检查。

只有 `StoreOrder` 需要声明谁可以提交表单（例如使用 `#[validate(anyone)]`）。`Address` 结构体则不需要，因为 Laravel 仅将其作为订单的一部分进行检查。

当你使用映射（map）而不是结构体来接收嵌套对象时，可以使用 `allowed_keys` 和 `required_keys` 来限制它的键。例如，你可以只允许联系人的 `name` 和 `email` 键而拒绝其他任何键，并要求 `email` 键始终存在（即使其值为 `null`）：

```rust
use std::collections::HashMap;

#[laravel::input]
#[validate(anyone)]
pub struct UpdateContact {
    #[validate(allowed_keys("name", "email"), required_keys("email"))]
    contact: HashMap<String, Option<String>>,
}
```

映射的值支持与列表相同的逐项验证。当 `HashMap` 或 `BTreeMap` 的值为带有 `#[laravel::input]` 标记的结构体时，会使用该结构体的规则验证每一项；而 `each(...)` 则会将规则应用于由字符串、数字或文件组成的映射中的每一个值。例如，一个为每种语言提交翻译标题（`titles[en]`、`titles[fr]`）的表单可能会限制每个标题的长度：

```rust
use std::collections::HashMap;

#[laravel::input]
#[validate(anyone)]
pub struct StorePost {
    #[validate(required, each(required, max_length(255)))]
    titles: HashMap<String, String>,
}
```

Laravel 会在值对应的键下报告其错误，例如 `titles.fr`。

<a id="validating-lists" name="validating-lists"></a>
## 验证列表

许多表单会发送列表，例如订单中的商品或文章上的标签。如果某个 `Vec` 字段的元素是带有 `#[laravel::input]` 标记的结构体，则会使用该结构体的规则验证每一项。对于文本或数字列表，请将每一项的规则放入 `each(...)` 中：

```rust
use crate::models::Product;

#[laravel::input]
pub struct StoreOrder {
    #[validate(required, max_items(50))]
    items: Vec<OrderItem>,
    #[validate(max_items(10), distinct, each(required, max_length(50)))]
    tags: Vec<String>,
}

#[laravel::input]
pub struct OrderItem {
    #[validate(required, exists(Product::id))]
    product_id: i64,
    #[validate(required, min_value(1))]
    quantity: u32,
}
```

`each(...)` 之外的规则作用于列表本身，因此 `required` 会拒绝空列表。Laravel 使用“点号”表示法并结合元素在列表中的位置来报告元素错误，例如用 `items.2.quantity` 表示第三个商品的数量，或用 `tags.3` 表示第四个标签。表单使用方括号提交列表（如 `tags[]=rust` 或 `items[0][quantity]=2`），而 JSON 客户端则发送数组。

| 属性 | 列表满足以下条件时通过验证 |
| --- | --- |
| `min_items(1)` | 至少包含 1 个元素 |
| `max_items(10)` | 至多包含 10 个元素 |
| `distinct` | 不包含重复元素 |
| `contains("editor")` | 包含所有列出的值 |
| `doesnt_contain("admin")` | 不包含任何列出的值 |
| `list` | 键按顺序为 `0`、`1`、`2` 等 |

`Option<Vec<T>>` 允许省略整个列表，而 `Vec<Option<T>>` 允许列表中包含 `null` 元素。

<a id="contains-and-distinct" name="contains-and-distinct"></a>
### 包含（Contains）与不重复（Distinct）

`contains`、`doesnt_contain` 和 `distinct` 在比较文本时区分大小写，在比较无类型 JSON 值时采用严格比较。对于 `Vec<u64>` 或 `Vec<bool>` 等数字或布尔集合，它们会比较解码后的数字或布尔值，因此 `"1"` 和 `1` 能够匹配：

```rust
#[laravel::input]
pub struct UpdateRoles {
    #[validate(required, contains("member"), doesnt_contain("owner"), distinct)]
    roles: Vec<String>,
}
```

<a id="custom-messages-and-labels" name="custom-messages-and-labels"></a>
## 自定义错误消息与标签

每个内置规则都有一条填入字段名称的英文消息，例如 "The email field is required."。要在消息中显示不同的名称（例如用 "email address" 替代 "email"），请设置字段的 `label`。要替换某条规则的消息，请直接在该规则后链式调用 `.message(...)`：

```rust
#[laravel::input]
pub struct StoreUser {
    #[validate(
        required.message("Please enter your :attribute."),
        email,
        label = "email address",
    )]
    email: String,
}
```

现在，缺少邮箱时的提示会显示为 "Please enter your email address."，而格式无效时则会显示为 "The email address field must be a valid email address."。标签只会更改提示消息，不会改变 `errors` 中的字段键名。

当一条规则的消息中提到另一个字段时，它也会使用那个字段的标签。例如，如果 `starts_on` 的标签是 "arrival date"，而 `ends_on` 的标签是 "departure date"，那么 `ends_on` 上的 `after(starts_on)` 规则验证失败时会显示 "The departure date field must be a date after arrival date."。

对于列表，请将检查整个列表的规则（如 `distinct`）放在字段上，将检查单个元素的规则放在 `each(...)` 中。你可以为这两种规则都指定自定义消息，也可以在 `each(...)` 后链式调用 `.label(...)` 来为列表项命名：

```rust
#[laravel::input]
pub struct StoreArticle {
    #[validate(
        max_items(10).message("Choose at most :max tags."),
        distinct.message("Choose a different name for each tag."),
        each(
            required.message("Tag #:position can't be blank."),
            max_length(50).message(":Attribute #:position must be at most :max characters."),
        )
        .label("tag"),
    )]
    tags: Vec<String>,
}
```

消息中可以使用以下占位符：

| 占位符 | 值 |
| --- | --- |
| `:attribute` | 字段的标签。若未设置标签，则为其单词形式的名称，例如 `last_name` 会显示为 "last name" |
| `:Attribute`, `:ATTRIBUTE` | 首字母大写或全大写的标签 |
| `:min`, `:max`, `:digits` | 规则的限制值或位数 |
| `:other`, `:date` | 规则进行比较的另一个字段的标签 |
| `:value`, `:values` | 规则进行比较的值 |
| `:format` | `date_format` 的格式 |
| `:index`, `:position` | 列表元素的索引（从 0 开始）或位置（从 1 开始） |

即使没有任何规则，字段的类型本身也会检查其值。例如，`u32` 字段会拒绝 `"two"`，`Uuid` 字段会拒绝非 UUID 的文本。要替换该类型检查的消息，请在字段上设置 `invalid`（或对于列表项，在 `each(...)` 后链式调用 `.invalid(...)`）：

```rust
use laravel::str::Uuid;

#[laravel::input]
pub struct StoreTickets {
    #[validate(invalid = "Enter a whole number of tickets.")]
    quantity: u32,
    #[validate(invalid = "That event ID isn't valid.")]
    event_id: Uuid,
}
```

`invalid` 消息仅替换值不符合字段类型时的提示消息。你所声明的规则（如 `required` 或 `max_length`）在验证失败时仍保留各自的消息。
<a id="custom-rules" name="custom-rules"></a>
## 自定义规则

当内置规则无法满足某项校验需求时，你可以自行编写规则。只需实现 `ValidationRule` 并在 `#[validate(...)]` 中使用该规则即可，无需在任何地方进行注册：

```rust
use laravel::validation::{Field, RuleError, ValidationRule};

pub struct Slug;

impl ValidationRule for Slug {
    async fn validate(&self, field: &Field<'_>) -> Result<(), RuleError> {
        match field.value.and_then(|value| value.as_str()) {
            Some(value) if value.chars().all(|c| c.is_ascii_lowercase() || c == '-') => Ok(()),
            _ => Err(field.reject("The :attribute field must be a slug.")),
        }
    }
}

#[laravel::input]
pub struct StoreArticle {
    #[validate(required, max_length(100), Slug)]
    slug: String,
}
```

自定义规则可以是任意 Rust 表达式，例如 `Slug`、`my_package::Slug` 或 `Slug::new().max_length(50)`。如果要在代码中添加自定义规则（例如在 [`rules` 函数](#adding-rules-from-the-request) 中），请使用 `Rule::custom(Slug)` 进行包装。

`Field` 为规则提供了校验所需的信息：

- `value` 是提交的 `InputValue`，当字段缺失时为 `None`。它可以容纳文本、数字、布尔值、数组、对象以及上传的文件，因此自定义规则可以通过 `value.as_file()` 检查文件，或通过 `value.as_str()` 读取文本。
- `name` 是字段的路径，例如 `items.7.slug`。
- `get("other")` 用于读取同一结构体中的其他字段；若请求未发送该字段，则返回 `None`。在地址列表或映射中，`get("country")` 会读取同一地址的 `country` 字段。使用“点”表示法可以访问嵌套对象，例如 `get("shipping.country")`。
- `input` 是整个请求的输入，用于读取当前对象之外的字段，例如在列表项内部读取顶层字段。

`get` 和 `input` 均使用请求发送时的字段名称（例如带有 `#[serde(rename_all = "camelCase")]` 的结构体对应 `"shippingCountry"`），并返回 `InputValue` 值。例如，下面这条规则会读取其所校验地址的国家：

```rust
impl ValidationRule for PostalCode {
    async fn validate(&self, field: &Field<'_>) -> Result<(), RuleError> {
        let country = field.get("country").and_then(|value| value.as_str());

        // Check the postal code's format for the country...

        Ok(())
    }
}
```

返回 `Ok(())` 表示接受该值，返回 `Err(field.reject(message))` 表示拒绝该值。Laravel 会在规则的错误消息中填充以下占位符：

| 占位符 | 值 |
| --- | --- |
| `:attribute` | 字段的标签，或以空格分隔的字段名称，例如 `postal_code` 会显示为 "postal code" |
| `:Attribute`, `:ATTRIBUTE` | 首字母大写或全大写的相同名称 |
| `:index`, `:position` | 对于列表中的元素，表示从 0 开始的索引或从 1 开始的位置 |

若要添加自定义占位符，可以构建一个 `Message` 并使用 `with` 为每个占位符赋值。例如，`PostalCode` 规则可以指明邮政编码格式不匹配的国家名称：

```rust
use laravel::validation::Message;

return Err(field.reject(
    Message::new("The :attribute doesn't match the format for :country.")
        .with("country", country),
));
```

若要为单个字段替换自定义规则的错误消息，可以像使用内置规则一样在规则后链式调用 `.message(...)`。替换后的消息同样可以使用该规则的占位符：

```rust
#[validate(required, Slug.message("Choose a valid :attribute."))]
slug: String,
```

与大多数内置规则一样，自定义规则会跳过缺失的字段、空字符串以及可空字段上的 `null` 值。如果也需要校验这些值，请让规则的 `implicit` 方法返回 `true`。

<a id="async-rules" name="async-rules"></a>
### 异步校验

规则本身是异步的，因此规则可以查询数据库或发送 HTTP 请求，并使用 `?` 返回其中的错误。假设你的应用维护了一个 `BlockedDomain` 模型，用于存储不允许用于注册的邮箱域名。`unique(BlockedDomain::domain)` 规则会将整个邮箱地址与该列进行比较，因此下面这条规则只查询 `@` 之后的部分：

```rust
use laravel::validation::{Field, RuleError, ValidationRule};

use crate::models::BlockedDomain;

pub struct AllowedEmailDomain;

impl ValidationRule for AllowedEmailDomain {
    async fn validate(&self, field: &Field<'_>) -> Result<(), RuleError> {
        let Some((_, domain)) = field
            .value
            .and_then(|value| value.as_str()?.rsplit_once('@'))
        else {
            return Ok(());
        };

        let blocked = BlockedDomain::query()
            .filter(BlockedDomain::domain.eq(domain.to_lowercase()))
            .exists()
            .await?;

        if blocked {
            return Err(field.reject("The :attribute uses a domain we don't accept."));
        }

        Ok(())
    }
}

#[laravel::input]
pub struct Register {
    #[validate(bail, required, email, AllowedEmailDomain)]
    email: String,
}
```

将开销较小的规则放在前面并加上 `bail`，这样本就无效的输入就不会触发数据库查询。通过 `?` 返回的错误（例如数据库中断）会终止验证并交由错误处理器处理，而不会作为字段错误显示。

<a id="testing" name="testing"></a>
## 测试

应用的[测试客户端](/rust/docs/0.x/testing)提供了针对验证错误的断言方法。它们会从 JSON 响应或重定向后的会话中读取错误信息：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn a_post_needs_a_title(app: Application) {
    app.post("/posts")
        .json(json!({ "title": "", "body": "Hello, world." }))
        .await
        .assert_status(422)
        .assert_invalid(&["title"])
        .assert_invalid_messages(&[("title", "required")])
        .assert_valid(&["body"]);
}
```

`assert_invalid_messages` 用于检查每个字段是否包含带有指定文本的错误。`assert_valid(&[])` 用于检查是否完全没有错误。对于包含[多个表单](#pages-with-several-forms)的页面，可以使用 `assert_invalid_in("login", &["email"])` 检查指定名称表单的错误。

在浏览器中，验证失败的表单会返回来源页面。因此，测试表单时应使用 `from` 指定该来源页面来发送请求，然后检查重定向、错误信息以及 Laravel 闪存到会话中的输入数据：

```rust
app.post("/posts")
    .from("/posts/create")
    .form([("title", ""), ("body", "Hello, world.")])
    .await
    .assert_redirect_back_with_errors(&["title"])
    .assert_session_has_input("body", "Hello, world.");
```

要了解更多信息，请查阅测试指南中关于[重定向回上一页](/rust/docs/0.x/testing#redirecting-back)的章节。
