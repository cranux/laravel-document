# Prelude

- [简介](#introduction)
- [Prelude 包含的内容](#what-the-prelude-includes)
- [导入其他内容](#importing-everything-else)
- [测试 Prelude](#the-testing-prelude)

<a id="introduction" name="introduction"></a>
## 简介

应用程序中的大多数文件都会用到相同的那几个 Laravel 类型：请求、响应、重定向、路由器和视图。你可以在文件顶部导入 Laravel 的 Prelude，而不必逐一导入它们：

```rust
use laravel::prelude::*;

#[laravel::input]
pub struct Rename {
    name: Option<String>,
}

pub async fn store(request: Request) -> laravel::Result<Redirect> {
    let name = request.parse::<Rename>()?.name.or_abort(422)?;

    // ...

    Ok(Redirect::back())
}
```

本文档中的大多数示例都默认已包含此导入。

<a id="what-the-prelude-includes" name="what-the-prelude-includes"></a>
## Prelude 包含的内容

Prelude 包含了大多数处理器和路由文件都会使用的类型：

- `Request`、`Response`、`Redirect`、`Json`、`Query` 和 `StatusCode`
- 用于路由的 `Router` 和 `Params`
- `Session`、`Inject` 和 `Application`
- 用于[已验证输入](/rust/docs/0.x/validation#validation-quickstart)的 `Valid`，以及用于[已登录用户](/rust/docs/0.x/authentication#retrieving-the-logged-in-user)的 `Authenticated`
- 用于[路由 URL](/rust/docs/0.x/urls#urls-for-routes) 和[重定向](/rust/docs/0.x/responses#redirecting-to-routes)的 `route!` 和 `redirect!` 宏
- 用于[视图](/rust/docs/0.x/views)的 `view` 函数和 `data!` 宏
- `Enum` 和 `Newtype` 派生宏，用于在[模型列](/rust/docs/0.x/models#enum-columns)和[表单字段](/rust/docs/0.x/validation#enum-and-id-fields)中使用自定义枚举和单字段结构体

它还会为你已经在使用的类型添加方法：

- Result 上的 `context` 和 `with_context`，用于[添加错误上下文（Context）](/rust/docs/0.x/errors#adding-context)
- Option 上的 `or_abort`
- 用于[授权](/rust/docs/0.x/authorization#checking-abilities)的 `can` 和 `authorize`
- 用于[功能开关](/rust/docs/0.x/feature-flags#checking-features)的 `features`
- 用于[数据库验证规则](/rust/docs/0.x/validation#database-records)的 `Rule::unique` 和 `Rule::exists`
- [字符串辅助函数](/rust/docs/0.x/strings)（如 `snake`）和[日期辅助函数](/rust/docs/0.x/time)（如 `is_past`）
- 时间跨度（Span），例如 `5.minutes()`
- 响应上的 `with_cookie` 和 `without_cookie`
- 用于[预加载](/rust/docs/0.x/model-relationships#eager-loading)的模型列表上的 `load` 和关联关系上的 `with`

这些方法来自 Trait，因此只有在导入了 Prelude 的文件中才有效。如果编译器提示 `or_abort` 等方法不存在，请检查该文件的导入语句。

<a id="importing-everything-else" name="importing-everything-else"></a>
## 导入其他内容

其他所有内容都需要从各自所属的模块中导入，例如 `laravel::foundation::ServiceProvider` 或 `laravel::view::View`。本文档每个小节的第一个示例都会展示其导入语句，后续示例则默认已包含这些导入。

Prelude 没有包含 Laravel 的 `Result` 和 `Error` 类型，以免它们覆盖 Rust 自身的类型。请像上面的处理器那样，将其写为 `laravel::Result` 和 `laravel::Error`。

<a id="the-testing-prelude" name="the-testing-prelude"></a>
## 测试 Prelude

在测试中，请改为导入测试 Prelude。它包含 Prelude 中的所有内容，外加测试应用程序所需的工具：

- `get`、`post` 及其他请求方法，用于向你的应用程序发送请求
- `command`，用于运行控制台命令
- `assert_database_has` 及其他数据库断言
- `json!` 宏，用于构造 JSON 请求体和编写断言

只需这一个导入，测试就可以发送请求并检查你的应用程序存储了什么数据：

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn messages_can_be_posted(app: Application) {
    app.post("/messages")
        .json(json!({ "body": "Hello!" }))
        .await
        .assert_redirect();

    app.assert_database_has("messages", json!({ "body": "Hello!" })).await;
}
```

当你准备好编写自己的测试时，[测试指南](/rust/docs/0.x/testing)会带你了解测试客户端所能完成的一切，从模拟已登录用户、检查数据库，到伪造 HTTP 请求以及时间旅行。
