# 授权

- [简介](#introduction)
- [编写策略](#writing-policies)
    - [策略响应](#denying-with-a-message)
    - [不涉及记录的权限](#abilities-without-a-record)
    - [访客](#guests)
    - [允许管理员执行所有操作](#before)
    - [异步检查](#asynchronous-checks)
- [检查权限](#checking-abilities)
    - [通过 Auth 或 Request 进行授权](#checking-the-current-user)
    - [传递更多参数](#passing-more-arguments)
    - [表单授权](#authorizing-a-form)
    - [检查用户以外的类型](#checking-types-other-than-users)
- [与前端共享权限](#sharing-abilities-with-the-frontend)
    - [在视图中](#sharing-abilities-in-views)
    - [结合 Inertia](#sharing-abilities-with-inertia)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

[身份认证](/rust/docs/0.x/authentication)用于识别当前用户是谁，而授权则用于决定他们被允许执行哪些操作。例如，在博客应用中，任何用户都可以阅读已发布的文章，但只有文章作者才能编辑或删除它。

Laravel 将授权规则组织到策略中。每个策略都是一个结构体，其方法为特定模型或资源定义权限（如 `update` 或 `delete`）。由于在检查权限时直接传入策略方法本身，因此拼写错误的名称或不匹配的模型类型都会在编译时被捕获：

```rust
user.authorize(PostPolicy::update, &post).await?;
```

<a id="writing-policies" name="writing-policies"></a>
## 编写策略

通过在 `impl` 块上标注 `#[policy]` 来定义策略，通常挂载在以模型命名的单元结构体上。每个方法首先接收用户，然后接收模型（如果适用），并返回是否允许该操作。

例如，假设每个 `Post` 模型都存储了作者的 `user_id`。下面这个策略（放置在 `src/policies/post.rs` 中，或直接与模型一起放在 `src/models/post.rs` 中）仅允许作者更新或删除文章：

```rust
use laravel::auth::policy;

use crate::models::{Post, User};

pub struct PostPolicy;

#[policy]
impl PostPolicy {
    pub fn update(user: &User, post: &Post) -> bool {
        user.id == post.user_id
    }

    pub fn delete(user: &User, post: &Post) -> bool {
        user.id == post.user_id
    }
}
```

如果你将策略与模型一起定义在 `src/models/post.rs` 中，请从 `src/models/mod.rs` 重新导出它：

```rust
// src/models/mod.rs
mod post;
mod user;

pub use post::{Post, PostFactory, PostPolicy};
pub use user::{User, UserFactory};
```

如果你更倾向于将策略保留在独立的 `src/policies` 目录中，请在 `src/lib.rs` 中声明 `policies` 模块（如[添加你自己的模块](/rust/docs/0.x/structure#adding-your-own-modules)所述），并从 `src/policies/mod.rs` 重新导出每个策略：

```rust
// src/lib.rs
pub mod policies;

// src/policies/mod.rs
mod post;

pub use post::PostPolicy;
```

按照方法所允许的操作来命名每个方法。常见名称包括 `view_any`、`view`、`create`、`update`、`delete`、`restore` 和 `force_delete`，但你也可以添加应用所需的任何权限。

由于 `#[policy]` 会将块中的每个函数都视为一个权限，因此请将共享的辅助函数放在另一个不带 `#[policy]` 的 `impl` 块中：

```rust
#[policy]
impl PostPolicy {
    pub fn update(user: &User, post: &Post) -> bool {
        Self::owns(user, post)
    }

    pub fn delete(user: &User, post: &Post) -> bool {
        Self::owns(user, post)
    }
}

impl PostPolicy {
    fn owns(user: &User, post: &Post) -> bool {
        user.id == post.user_id
    }
}
```

<a id="denying-with-a-message" name="denying-with-a-message"></a>
### 策略响应

返回 `false` 的策略方法会以 `403` 状态码和默认消息 "This action is unauthorized." 拒绝该操作。如果想改为返回自定义的拒绝消息，可以使用 `Access::allow()` 和 `Access::deny(..)` 返回一个 `Access` 响应：

```rust
use laravel::auth::{Access, policy};

#[policy]
impl PostPolicy {
    pub fn update(user: &User, post: &Post) -> Access {
        if user.id == post.user_id {
            Access::allow()
        } else {
            Access::deny("You do not own this post.")
        }
    }
}
```

如果你想对未授权用户隐藏某条记录是否存在（例如其他团队的私有项目），可以返回 `Access::deny_as_not_found()`，它将以 `404` 状态码而不是 `403` 进行响应：

```rust
#[policy]
impl ProjectPolicy {
    pub fn view(user: &User, project: &Project) -> Access {
        if user.team_id == project.team_id {
            Access::allow()
        } else {
            Access::deny_as_not_found()
        }
    }
}
```

如果你需要完全不同的 HTTP 状态码，可以调用 `Access::deny_with_status(..)`，它将以该状态码及其标准原因短语进行响应：

```rust
Access::deny_with_status(401)
```

<a id="abilities-without-a-record" name="abilities-without-a-record"></a>
### 不涉及记录的权限

有些权限尚不涉及具体记录，例如创建文章。这些方法只接收用户参数。下面这个方法允许用户在验证邮箱后创建文章：

```rust
#[policy]
impl PostPolicy {
    pub fn create(user: &User) -> bool {
        user.email_verified_at.is_some()
    }

    // ...
}
```

不涉及特定模型的权限（例如查看管理后台）可以放在各自独立的策略中。例如，假设你的用户拥有 `is_admin` 字段：

```rust
use laravel::auth::policy;

use crate::models::User;

pub struct AdminPolicy;

#[policy]
impl AdminPolicy {
    pub fn view_dashboard(user: &User) -> bool {
        user.is_admin
    }
}
```

<a id="guests" name="guests"></a>
### 访客

默认情况下，接收 `&User` 的策略方法会自动拒绝访客而不会执行。若要显式评估访客，请接收 `Option<&User>`，对于未认证的访问者，该参数会收到 `None`。例如，假设文章有一个 `published` 字段，使得任何人都可以查看已发布的文章，而只有作者可以查看草稿：

```rust
#[policy]
impl PostPolicy {
    pub fn view(user: Option<&User>, post: &Post) -> bool {
        post.published || user.is_some_and(|user| user.id == post.user_id)
    }

    // ...
}
```

<a id="before" name="before"></a>
### 允许管理员执行所有操作

有时你可能会有允许执行策略所涵盖的每一项操作的管理员。与其在每个方法中都检查 `is_admin`，不如添加一个 `before` 方法。它接收用户并返回 `Option<bool>`：

```rust
#[policy]
impl PostPolicy {
    fn before(user: &User) -> Option<bool> {
        user.is_admin.then_some(true)
    }

    // ...
}
```

`before` 方法会在策略中的其他每个方法之前自动执行：

- 返回 `Some(true)` 会立即授予权限，而不再运行所请求的权限方法。
- 返回 `Some(false)` 会立即拒绝权限。
- 返回 `None` 则会继续交由所请求的权限方法（如 `update` 或 `delete`）自行决定。

由于 `before` 接收的是 `&User`，对于未认证的访客会跳过该方法，从而允许接收 `Option<&User>` 的访客可访问方法直接对访客进行评估。

如果你的 `before` 检查需要知道正在评估哪项权限（例如，允许管理员执行除永久删除文章之外的所有操作），可以接收方法名称作为第二个 `&str` 参数：

```rust
#[policy]
impl PostPolicy {
    fn before(user: &User, ability: &str) -> Option<bool> {
        if ability == "force_delete" {
            return None;
        }

        user.is_admin.then_some(true)
    }

    // ...
}
```

<a id="asynchronous-checks" name="asynchronous-checks"></a>
### 异步检查

当授权检查需要查询数据库时，请将策略方法设为 `async` 并返回 `laravel::Result`。例如，下面这个策略仅允许作者在文章没有评论时删除该文章：

```rust
use laravel::auth::{Access, policy};

use crate::models::{Comment, Post, User};

#[policy]
impl PostPolicy {
    pub async fn delete(user: &User, post: &Post) -> laravel::Result<Access> {
        if user.id != post.user_id {
            return Ok(Access::deny("You do not own this post."));
        }

        if Comment::query().filter(Comment::post_id.eq(post.id)).exists().await? {
            return Ok(Access::deny("You can't delete a post with comments."));
        }

        Ok(Access::allow())
    }

    // ...
}
```

如果异步策略方法返回了 `Err`（例如数据库查询失败），Laravel 会以 `500` 服务器错误使请求失败，而不是将其视为授权拒绝。

<a id="checking-abilities" name="checking-abilities"></a>
## 检查权限

定义好策略后，可以在处理器中使用用户类型上的 `authorize` 或 `can` 来检查权限，依次传入策略方法以及任何额外参数。

在处理器中，使用 `Authenticated<User>` 提取已登录的用户，并通过[路由模型绑定](/rust/docs/0.x/models#route-model-binding)解析目标模型：

```rust
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;

use crate::models::{Post, User};
use crate::policies::post::PostPolicy;

pub async fn edit(
    user: Authenticated<User>,
    post: Post,
) -> laravel::Result<Page> {
    user.authorize(PostPolicy::update, &post).await?;

    Ok(inertia::render("Posts/Edit", props! { "post" => &post }))
}

pub async fn show(
    user: Authenticated<User>,
    post: Post,
) -> laravel::Result<Page> {
    let can_delete = user.can(PostPolicy::delete, &post).await?;

    Ok(inertia::render("Posts/Show", props! { "post" => &post, "canDelete" => can_delete }))
}
```

`authorize` 在被拒绝时会返回错误，因此 `?` 会以[配置的状态码和消息](#denying-with-a-message)中止处理器；而 `can` 会返回一个 `bool`，以便你自行进行分支处理。

这两个方法均来自 [Prelude](/rust/docs/0.x/prelude) 导入的 `Authorizable` Trait，并为每个 `Authenticatable` 模型自动实现。

对于不需要模型或用户之外任何额外参数的权限（例如 `PostPolicy::create`），请将 `()` 作为第二个参数传入：

```rust
pub async fn create(user: Authenticated<User>) -> laravel::Result<Page> {
    user.authorize(PostPolicy::create, ()).await?;

    Ok(inertia::render("Posts/Create", props! {}))
}
```

<a id="checking-the-current-user" name="checking-the-current-user"></a>
### 通过 Auth 或 Request 进行授权

当路由同时对访客和已登录用户开放时，可在 `Auth<User>` 或 `Request` 上调用 `can` 或 `authorize`：

```rust
use laravel::auth::Auth;
use laravel::inertia::Page;
use laravel::prelude::*;

use crate::models::{Post, User};
use crate::policies::post::PostPolicy;

pub async fn show(auth: Auth<User>, post: Post) -> laravel::Result<Page> {
    auth.authorize(PostPolicy::view, &post).await?;

    // ...
}

pub async fn create(request: Request) -> laravel::Result<Page> {
    request.authorize(PostPolicy::create, ()).await?;

    // ...
}
```

除非策略方法接收 [`Option<&User>`](#guests)，否则访客调用 `authorize` 会收到 `403`，调用 `can` 会得到 `false`。

<a id="passing-more-arguments" name="passing-more-arguments"></a>
### 传递更多参数

当授权决策依赖于多个模型时，策略方法在用户之后最多可以再接收三个额外参数。例如，假设只有当目标 `Category` 未被锁定时，作者才可以将文章移动到该分类中：

```rust
use laravel::auth::policy;

use crate::models::{Category, Post, User};

#[policy]
impl PostPolicy {
    pub fn move_to(user: &User, post: &Post, category: &Category) -> bool {
        user.id == post.user_id && !category.locked
    }

    // ...
}
```

按方法定义的顺序，将两个或三个参数作为元组传入：

```rust
user.authorize(PostPolicy::move_to, (&post, &category)).await?;
```

<a id="authorizing-a-form" name="authorizing-a-form"></a>
### 表单授权

[表单类型](/rust/docs/0.x/validation#authorizing-the-request)可以使用 `#[validate(authorize(..))]` 自动对传入请求进行授权，因此你的处理器无需自己调用 `authorize`。当策略方法期望接收一个模型时（例如 `/posts/{post}` 路由上的 `Post`），传入 `route("post")` 来解析该路由参数并将模型传递给策略：

```rust
use laravel::prelude::*;

use crate::models::Post;
use crate::policies::post::PostPolicy;

#[laravel::input]
#[validate(authorize(PostPolicy::update, route("post")))]
pub struct UpdatePost {
    #[validate(required, max_length(255))]
    title: String,
}

pub async fn update(post: Post, Valid(input): Valid<UpdatePost>) -> laravel::Result<Redirect> {
    // Only users who may update the post get here, with a valid title...

    Ok(Redirect::back())
}
```

`Valid<UpdatePost>` 会在验证输入之前为当前用户检查 `PostPolicy::update`。无权更新该文章的用户将收到拒绝响应，而不是验证错误。

对于不涉及记录的权限，可省略参数，如 `#[validate(authorize(PostPolicy::create))]`。若涉及多条记录，则按方法顺序列出，如 `authorize(PostPolicy::move_to, route("post"), route("category"))`。

<a id="checking-types-other-than-users" name="checking-types-other-than-users"></a>
### 检查用户以外的类型

策略也可以为除用户之外的类型决定权限，例如一个受限于套餐项目数量上限的团队。使用空 `impl` 为该类型实现 `Authorizable`，并在编写策略时将该类型放在第一个参数位置：

```rust
use laravel::auth::{Authorizable, policy};

use crate::models::Team;

impl Authorizable for Team {}

pub struct ProjectPolicy;

#[policy]
impl ProjectPolicy {
    pub fn create(team: &Team) -> bool {
        team.projects_count < team.project_limit
    }
}
```

然后像检查用户一样检查该团队，例如在路由 `/teams/{team}/projects` 的处理器中：

```rust
pub async fn store(team: Team) -> laravel::Result<Redirect> {
    team.authorize(ProjectPolicy::create, ()).await?;

    // ...
}
```

策略中的每个方法第一个参数都接收相同的类型。若要同时为用户和团队检查权限，请分别为它们各自编写一个策略。

<a id="sharing-abilities-with-the-frontend" name="sharing-abilities-with-the-frontend"></a>
## 与前端共享权限

你的页面通常需要知道用户可以执行哪些操作，以便向无法编辑的用户隐藏 **编辑** 按钮。请在服务端检查权限，并将结果传递给视图或 Inertia 页面。

<a id="sharing-abilities-in-views" name="sharing-abilities-in-views"></a>
### 在视图中

对于服务端渲染的[视图](/rust/docs/0.x/views)，在处理器中评估权限并通过 `data!` 传递它们：

```rust
use laravel::prelude::*;
use laravel::view::View;

use crate::models::{Post, User};
use crate::policies::post::PostPolicy;

pub async fn show(user: Authenticated<User>, post: Post) -> laravel::Result<View> {
    let can = data! {
        update => user.can(PostPolicy::update, &post).await?,
        delete => user.can(PostPolicy::delete, &post).await?,
    };

    Ok(view("posts.show", data! { post, can }))
}
```

然后在模板中根据这些布尔值进行分支渲染：

```html
{% if can.update %}
    <a href="/posts/{{ post.id }}/edit">Edit</a>
{% endif %}
```

对于每个模板都需要的权限，可以在中间件中使用 [`laravel::view::share`](/rust/docs/0.x/views#sharing-data-with-all-views) 为当前请求共享它们。

<a id="sharing-abilities-with-inertia" name="sharing-abilities-with-inertia"></a>
### 结合 Inertia

使用 [Inertia](/rust/docs/0.x/inertia) 时，将检查后的权限作为 props 传递：

```rust
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;
use serde_json::json;

use crate::models::{Post, User};
use crate::policies::post::PostPolicy;

pub async fn show(
    user: Authenticated<User>,
    post: Post,
) -> laravel::Result<Page> {
    let can = json!({
        "update": user.can(PostPolicy::update, &post).await?,
        "delete": user.can(PostPolicy::delete, &post).await?,
    });

    Ok(inertia::render("Posts/Show", props! { "post" => &post, "can" => can }))
}
```

对于每个页面都需要的权限（例如用户是否可以创建文章），请从位于 `src/http/middleware` 的 Inertia 中间件的 [`share`](/rust/docs/0.x/inertia#shared-data) 方法中返回它们：

```rust
use laravel::http::Request;
use laravel::inertia::{self, Props, props};
use serde_json::json;

use crate::models::User;
use crate::policies::post::PostPolicy;

impl inertia::Middleware for HandleInertiaRequests {
    async fn share(&self, request: &Request) -> laravel::Result<Props> {
        let user: Option<User> = request.user().await?;

        Ok(props! {
            auth => json!({
                "user": user,
                "permissions": {
                    "post": { "create": request.can(PostPolicy::create, ()).await? },
                },
            }),
        })
    }
}
```

隐藏按钮并不能保护端点，因此对应操作的处理器仍然必须调用 `authorize`。

<a id="testing" name="testing"></a>
## 测试

要测试处理器的授权逻辑，可以使用 [`acting_as`](/rust/docs/0.x/authentication#testing) 以不同用户身份发送请求，并检查每个响应：

```rust
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn only_the_author_may_update_a_post(app: Application) -> laravel::Result<()> {
    let author = create!(User {
        name: "Taylor",
        email: "taylor@laravel.com",
        password: "password",
    })
    .await?;

    let other = create!(User {
        name: "Abigail",
        email: "abigail@laravel.com",
        password: "password",
    })
    .await?;

    let post = create!(Post { user_id: author.id, title: "Hello", published: true }).await?;

    app.put(format!("/posts/{}", post.id))
        .acting_as(&other)
        .json(json!({ "title": "Goodbye" }))
        .await
        .assert_forbidden()
        .assert_json_path("message", "You do not own this post.");

    app.put(format!("/posts/{}", post.id))
        .acting_as(&author)
        .json(json!({ "title": "Goodbye" }))
        .await
        .assert_redirect();

    Ok(())
}
```

策略方法本身就是普通函数，因此单元测试也可以直接使用你在测试中构建的记录来调用它，例如 `PostPolicy::update(&user, &post)`。直接调用时 `before` 同样会运行。
