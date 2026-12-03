# 功能开关

- [简介](#introduction)
- [配置](#storage)
    - [features 表](#the-features-table)
- [定义功能开关](#defining-features)
    - [存储名称](#stored-names)
    - [异步功能、服务与配置](#services-and-config)
- [富值](#rich-values)
- [检查功能开关](#checking-features)
    - [用户](#users)
    - [团队与其他作用域](#teams-and-other-scopes)
    - [访客](#guests)
    - [应用级功能开关](#application-wide-features)
    - [中间件](#middleware)
    - [向页面共享功能开关](#sharing-features-with-pages)
    - [预加载](#eager-loading)
- [更新值](#updating-values)
    - [一次性更新所有作用域](#every-scope-at-once)
    - [清除功能开关](#purging-features)
- [按名称操作开关](#flags-by-name)
- [自定义存储](#custom-stores)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

功能开关让你无需在每一步都重新部署，就能逐步上线新功能。你可以先为员工启用新的 API，再将范围扩大到百分之一的客户，最终对所有人开放。你还可以运行 A/B 实验，例如向每位用户展示三种按钮颜色之一，并保留转化率最高的版本。

在 Laravel 中，功能开关是一个 Rust 函数，用于确定某个用户、团队或整个应用的初始值。Laravel 会存储解析后的值，从而确保用户在后续每次请求中都能获得一致的体验，直到你显式更新或清除该值为止。

<a id="storage" name="storage"></a>
## 配置

默认情况下，Laravel 会将功能值持久化到数据库中，以确保每台服务器对每位用户的开关状态保持一致，并且这些值在部署后依然保留。你可以通过以下环境变量配置功能存储：

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| `FEATURE_STORE` | `database` | `database`、`memory`，或[自定义存储](#custom-stores)的名称。 |
| `DB_FEATURE_CONNECTION` | 默认连接 | `database` 存储使用的数据库连接。 |
| `DB_FEATURE_TABLE` | `features` | `database` 存储使用的表名。 |

`memory` 存储会将解析后的值保留在各自进程的内存中，并在重启时丢弃。它非常适合本地开发与测试，且当你的应用未配置数据库时会自动启用。

<a id="the-features-table" name="the-features-table"></a>
### features 表

`database` 存储需要一张 `features` 表，该表默认不会自动创建。请使用 `laravel::feature::table!()` 在[数据库迁移](/rust/docs/0.x/migrations#framework-tables)中创建它：

```rust
// database/migrations/2026_01_01_000000_create_features_table.rs
laravel::feature::table!();
```

如果你想自定义这张表（例如使用不同的表名或添加列），可以将该宏替换为其所对应的数据库迁移代码并进行编辑：

```rust
// database/migrations/2026_01_01_000000_create_features_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("features", |table| {
            table.id();
            table.string("name");
            table.string("scope");
            table.text("value");
            table.timestamps();
            table.unique(["name", "scope"]);
        })
        .await
}
```

请保留 `name` 和 `scope` 上的唯一索引，这样针对同一用户的并发首次检查才能始终收敛为单一的存储值。

<a id="defining-features" name="defining-features"></a>
## 定义功能开关

使用 `#[flag]` 注解函数即可定义一个功能。Laravel 会自动发现每个 `#[flag]` 函数，无需手动注册，你可以将它们集中整理在 `src/features.rs` 中。该函数接收用于求值的作用域（通常是 `&User`），并返回该功能是否处于激活状态。例如，以下开关为员工以及 1% 的其他用户启用新的 API：

```rust
// src/features.rs
use laravel::feature::flag;
use laravel::lottery::Lottery;

use crate::models::User;

#[flag]
pub fn new_api(user: &User) -> bool {
    user.is_staff || Lottery::odds(1, 100).draw()
}
```

该函数会在每位用户首次检查时运行一次，Laravel 会存储其返回值。后续检查会直接读取存储的值，而不会再次调用该函数，因此每位用户只会进行一次[抽奖](/rust/docs/0.x/lottery)并保持该结果。

`#[flag]` 会生成一个与函数同名的单元结构体，你在检查功能时将该结构体传入即可。如果拼错了功能名称，编译时会直接报错。

> [!NOTE]
> 由于 `#[flag]` 定义了一个与函数同名的单元结构体，编写 `let new_api = user.features().active(new_api).await?` 将无法通过编译，因为 Rust 会将 `let` 模式中的 `new_api` 视为该结构体。请改用导入模块并引用 `features::new_api`。

<a id="stored-names" name="stored-names"></a>
### 存储名称

除非使用 `name` 进行覆盖，否则 Laravel 会以函数名存储每个开关。由于重命名函数会导致现有已存储的数据行变成孤立数据，重构时请保留原始的存储名称：

```rust
use laravel::feature::flag;

use crate::models::User;

#[flag(name = "new_api")]
pub fn new_servers_api(user: &User) -> bool {
    user.is_staff
}
```

你也可以使用 `name` 为模板或管理后台页面提供更简洁的开关标识符，例如 `purchase-button`。

<a id="services-and-config" name="services-and-config"></a>
### 异步功能、服务与配置

`#[flag]` 函数可以是 `async` 的并返回 `laravel::Result`，使其能够查询数据库或外部服务。例如，以下开关为至少发表了十篇文章的作者启用新版编辑器：

```rust
use laravel::feature::flag;

use crate::models::{Post, User};

#[flag]
pub async fn new_editor(user: &User) -> laravel::Result<bool> {
    let published = Post::query()
        .filter(Post::user_id.eq(user.id))
        .filter(!Post::published_at.is_null())
        .count()
        .await?;

    Ok(published >= 10)
}
```

如果函数返回错误，检查会向上传播该错误而不会存储任何内容，下一次检查将再次调用该函数。

在作用域参数之后，开关函数还可以按任意顺序接收 `Inject<T>` [服务](/rust/docs/0.x/container#in-handlers)和 `Section<T>` [配置节](/rust/docs/0.x/configuration#your-own-config-sections)。Laravel 仅在作用域首次检查并运行该函数时解析它们，因此之后更改配置不会影响已经存储的值。

<a id="rich-values" name="rich-values"></a>
## 富值

并非所有功能都是简单的布尔值。对于多变体实验（例如为“立即购买”按钮测试三种颜色），可以返回 `Option<T>`，其中 `Some(value)` 表示以该变体激活，而 `None` 表示未激活。该值类型必须实现 `Serialize`、`Deserialize` 和 `Clone`：

```rust
use laravel::feature::flag;
use serde::{Deserialize, Serialize};

use crate::models::User;

#[derive(Clone, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum ButtonColor {
    BlueSapphire,
    SeafoamGreen,
    TartOrange,
}

#[flag(name = "purchase-button")]
pub fn purchase_button(user: &User) -> Option<ButtonColor> {
    Some(match user.id % 3 {
        0 => ButtonColor::BlueSapphire,
        1 => ButtonColor::SeafoamGreen,
        _ => ButtonColor::TartOrange,
    })
}
```

Laravel 会将富值存储为 JSON，例如 `"seafoam-green"`。如果已存储的值无法再反序列化为预期类型（例如在你移除了某个枚举变体之后），Laravel 会重新运行开关函数并存储新结果。

<a id="checking-features" name="checking-features"></a>
## 检查功能开关

每次检查都会将一个功能与一个作用域（例如用户或团队）配对。在作用域上调用 `.features()`（由 Prelude 中的 `HasFeatures` Trait 提供），然后调用 `active` 或 `value`。

<a id="users" name="users"></a>
### 用户

用户模型默认支持 `.features()`。在处理器中，提取 `Authenticated<User>` 并调用 `active`：

```rust
use laravel::prelude::*;

use crate::features;
use crate::models::User;

pub async fn index(user: Authenticated<User>) -> laravel::Result<Response> {
    if user.features().active(features::new_api).await? {
        return servers::v2::index().await;
    }

    servers::v1::index().await
}
```

使用 `value` 可以获取开关函数返回的强类型结果，无论是 `bool` 还是[富值](#rich-values)：

```rust
match user.features().value(features::purchase_button).await? {
    Some(color) => {
        // Show the button in this color...
    }
    None => {
        // Don't show the button...
    }
}
```

Laravel 会在当前请求的剩余生命周期内将每个解析后的值缓存在内存中，因此在同一请求中为同一用户多次检查同一功能只会查询一次存储。后续请求则会再次从存储中读取。

<a id="teams-and-other-scopes" name="teams-and-other-scopes"></a>
### 团队与其他作用域

若要将功能的作用域限定到整个团队（例如所有团队成员应共同看到的新版计费页面），请在你的 `Team` 模型上实现 `HasFeatures`。`feature_key` 返回 Laravel 用于存储该团队值的稳定标识符：

```rust
use laravel::feature::{HasFeatures, ScopeKey};

use crate::models::Team;

impl HasFeatures for Team {
    fn feature_key(&self) -> ScopeKey {
        ScopeKey::new("Team", self.id)
    }
}
```

请使用简短且永久的作用域类型名称，例如 `"Team"`。更改作用域类型名称会导致此前为该类型存储的值变成孤立数据。

团队作用域的开关函数接收 `&Team`。例如，以下开关为拥有 50 个或更多席位的团队以及 1% 的较小团队启用新版计费页面：

```rust
use laravel::feature::flag;
use laravel::lottery::Lottery;

use crate::models::Team;

#[flag]
pub fn billing_v2(team: &Team) -> bool {
    team.seats >= 50 || Lottery::odds(1, 100).draw()
}
```

直接在已加载的 `Team` 上检查该功能：

```rust
if team.features().active(features::billing_v2).await? {
    return Ok(Redirect::to("/billing/v2").into_response());
}
```

每个开关都与其作用域类型绑定，因此在 `User` 上检查团队功能会无法通过编译。

<a id="guests" name="guests"></a>
### 访客

接收 `&User` 的开关对访客会直接求值为未激活，而不会运行函数。若希望同样为访客求值，请接收 `Option<&User>`。Laravel 会为访客传入 `None`，且所有访客共享同一个存储值：

```rust
use laravel::feature::flag;

use crate::models::User;

#[flag]
pub fn holiday_banner(user: Option<&User>) -> bool {
    user.is_none_or(|user| !user.is_staff)
}
```

在已登录用户和访客均可访问的处理器中，提取 `Auth<User>` 并直接在 `auth.user()` 返回的 `Option<User>` 上调用 `.features()`（当其为 `None` 时，Laravel 会以访客身份求值）：

```rust
use laravel::auth::Auth;
use laravel::prelude::*;

use crate::features;
use crate::models::User;

pub async fn home(auth: Auth<User>) -> laravel::Result<Response> {
    let user = auth.user().await?;

    if user.features().active(features::holiday_banner).await? {
        // Show the banner...
    }

    Ok(view("home", ()).into_response())
}
```

当你希望在没有 `Option<User>` 的情况下直接检查或更新访客作用域时，请调用 `feature::guest::<User>()`。

<a id="application-wide-features" name="application-wide-features"></a>
### 应用级功能开关

当某个功能对所有人都具有统一的值时（例如计划维护横幅），可以定义一个不带作用域参数的 `#[flag]` 函数：

```rust
use laravel::feature::flag;

#[flag]
pub fn maintenance_banner() -> bool {
    false
}
```

使用 `laravel::feature` 中的顶层函数检查和更新应用级功能开关：

```rust
use laravel::feature;

if feature::active(features::maintenance_banner).await? {
    // ...
}
```

<a id="middleware" name="middleware"></a>
### 中间件

若要将路由限制为仅对启用了某功能的用户开放，请附加 `RequireFeature` 中间件。当该功能未激活时，Laravel 会返回 `400 Bad Request` 响应：

```rust
use laravel::feature::RequireFeature;
use laravel::prelude::*;

use crate::features;

pub fn routes(route: &mut Router) {
    route
        .get("/api/servers", servers::index)
        .middleware(RequireFeature::new(features::new_api));
}
```

若要要求多个功能同时启用，请为每个功能各附加一个 `RequireFeature`。若要在功能未激活时返回自定义响应，可以链式调用 `.otherwise(..)` 并传入一个处理器：

```rust
route
    .get("/servers", servers::index)
    .middleware(
        RequireFeature::new(features::new_api)
            .otherwise(async || Redirect::to("/upgrade")),
    );
```

`RequireFeature` 支持用户级功能和应用级功能。对于团队作用域的功能，请编写自定义[中间件](/rust/docs/0.x/middleware)来解析团队并调用 `team.features().active(..)`。

<a id="sharing-features-with-pages" name="sharing-features-with-pages"></a>
### 向页面共享功能开关

前端页面经常需要通过功能开关来显示或隐藏 UI 元素。调用 `.all()` 会将该作用域类型下定义的所有功能作为 JSON 对象返回，键为存储名称，未激活的开关设为 `false`，富值则序列化为 JSON：

```json
{ "new_api": true, "purchase-button": "seafoam-green", "holiday_banner": false }
```

在 [Inertia](/rust/docs/0.x/inertia) 应用中，在中间件的 [`share`](/rust/docs/0.x/inertia#shared-data) 方法中共享该对象，以便每个页面都能接收到它：

```rust
// src/http/middleware/handle_inertia_requests.rs
use laravel::inertia::{self, Props, props};
use laravel::prelude::*;

use crate::models::User;

impl inertia::Middleware for HandleInertiaRequests {
    async fn share(&self, request: &Request) -> laravel::Result<Props> {
        let user: Option<User> = request.user().await?;
        let features = user.features().all().await?;

        Ok(props! {
            features => features,
        })
    }
}
```

对于服务端渲染的[模板](/rust/docs/0.x/templates)，请在 `src/app.rs` 中将 `ShareFeatures` 追加到你的 `web` 中间件组中：

```rust
use laravel::feature::ShareFeatures;

.with_middleware(|middleware, _| {
    middleware.web(|web| {
        web.append(ShareFeatures::<User>::new());
    });
})
```

随后模板便可以使用开关的存储名称调用 `feature(name)`。如果传入未定义的开关名称，模板渲染将会失败：

```jinja
{% if feature("new_api") %}
    <a href="/api/docs">Try the new API</a>
{% endif %}

{% if feature("purchase-button") == "tart-orange" %}
    <button class="bg-orange-500">Buy now</button>
{% endif %}
```

> [!WARNING]
> 在 UI 中隐藏链接或按钮并不能保护其背后的路由。请务必在路由的处理器中检查该功能，或使用 [`RequireFeature`](#middleware) 进行守卫。

<a id="eager-loading" name="eager-loading"></a>
### 预加载

当渲染作用域列表（例如团队表格）并对每一项检查功能时，逐一查询会对存储造成 N+1 查询问题。请在循环之前调用 `feature::load`，通过单次查询获取所有作用域的值：

```rust
use laravel::feature;

feature::load(features::billing_v2, &teams).await?;

for team in &teams {
    let billing = team.features().active(features::billing_v2).await?;

    // ...
}
```

<a id="updating-values" name="updating-values"></a>
## 更新值

你可以在处理器、命令或任务中以编程方式更新作用域的存储值（例如授予客户某项功能的抢先体验权限）：

```rust
use crate::features::{self, ButtonColor};

user.features().activate(features::new_api).await?;

user.features()
    .activate_with(features::purchase_button, ButtonColor::TartOrange)
    .await?;

user.features().deactivate(features::new_api).await?;
user.features().forget(features::purchase_button).await?;
```

对于布尔开关使用 `activate`，对于富值开关使用 `activate_with`。调用 `forget` 会删除已存储的数据行，从而使下一次检查重新运行开关函数。对于应用级功能，请调用对应的顶层函数，例如 `feature::deactivate(features::maintenance_banner).await?`。
<a id="every-scope-at-once" name="every-scope-at-once"></a>
### 一次性更新所有作用域

当某个功能准备好全面发布，或某项实验已经产生胜出方案时，可以调用 `feature::everyone()` 一次性更新该开关的所有已存储条目：

```rust
use laravel::feature;

use crate::features::{self, ButtonColor};

feature::everyone().activate(features::new_api).await?;

feature::everyone()
    .activate_with(features::purchase_button, ButtonColor::SeafoamGreen)
    .await?;
```

`activate`、`activate_with` 和 `deactivate` 仅修改已经存储在数据库中的条目。从未检查过的用户在首次检查时仍会获得开关函数的计算结果，因此在最终完成全量发布时，请一并更新该函数。调用 `forget` 会删除所有已存储条目，使所有作用域在下次检查时重新计算该函数。

<a id="purging-features" name="purging-features"></a>
### 清除功能记录

使用 `feature:purge` 命令从存储中删除已存储的功能记录行。清除代码中仍然定义的功能，会使其在下次检查时通过其 `#[flag]` 函数重新计算；而清除已移除的功能，则会清理其遗留的旧记录行：

```shell
laravel feature:purge new_api purchase-button
```

不带名称直接运行 `feature:purge` 会清除所有已存储的功能记录，从而使每个已定义的开关都重新求值。传入 `--except` 可保留指定名称的开关，或者传入 `--except-defined`（例如在部署期间），以仅清除应用中不再定义的开关：

```shell
laravel feature:purge --except-defined
```

<a id="flags-by-name" name="flags-by-name"></a>
## 按名称操作开关

管理后台或 API 接收的是字符串形式的开关名称，而不是编译期的 `#[flag]` 类型。可以调用 `feature::find` 按已存储的名称查找开关，返回 `AnyFlag`（如果未定义则返回 `None`）。所有检查和变更方法都接受 `AnyFlag`，其中富值通过 JSON 传入。

例如，以下处理器会在 `PUT /admin/users/{user}/flags` 处为某个用户更新开关（请使用管理员[授权](/rust/docs/0.x/authorization)来保护该路由）：

```rust
use laravel::feature;
use laravel::http::NoContent;
use laravel::prelude::*;

use crate::models::User;

#[laravel::input]
#[validate(anyone)]
pub struct UpdateFlag {
    #[validate(required)]
    name: String,
    value: Option<serde_json::Value>,
}

pub async fn update(
    user: User,
    Valid(input): Valid<UpdateFlag>,
) -> laravel::Result<NoContent> {
    let flag = feature::find(&input.name).or_abort(404)?;

    match input.value {
        Some(value) => user.features().activate_with(flag, value).await?,
        None => user.features().deactivate(flag).await?,
    }

    Ok(NoContent)
}
```

该 JSON 值必须能够反序列化为开关的预期类型（例如对应 `ButtonColor::SeafoamGreen` 的 `"seafoam-green"`）。无效的 JSON 值会返回包含开关名称的 `422` 响应，并且不会修改存储。要列出应用中定义的每个开关，请调用 `feature::defined()`。

<a id="custom-stores" name="custom-stores"></a>
## 自定义存储

要将功能开关持久化到其他后端（例如 Redis 或外部功能开关服务），请实现 `laravel::feature::FeatureStore`。值会作为 JSON 字符串传入，并以功能名称和作用域作为键：

```rust
use laravel::feature::{FeatureStore, ScopeKey, StoredValues};

pub struct RedisFeatureStore;

impl FeatureStore for RedisFeatureStore {
    async fn get_many(
        &self,
        features: &[&str],
        scopes: &[ScopeKey],
    ) -> laravel::Result<StoredValues> {
        // Read every pair's value in one round trip...
        todo!()
    }

    async fn add(
        &self,
        feature: &str,
        scope: &ScopeKey,
        value: &str,
    ) -> laravel::Result<Option<String>> {
        // Store the value unless the scope has one, returning any existing value...
        todo!()
    }

    async fn set(
        &self,
        feature: &str,
        scope: &ScopeKey,
        value: &str,
    ) -> laravel::Result<()> {
        // Store the value, replacing any earlier one...
        todo!()
    }

    async fn update_all(&self, feature: &str, value: &str) -> laravel::Result<()> {
        // Replace every stored value of the feature...
        todo!()
    }

    async fn forget(&self, feature: &str, scope: &ScopeKey) -> laravel::Result<()> {
        // Delete the scope's value...
        todo!()
    }

    async fn purge(&self, features: &[&str]) -> laravel::Result<()> {
        // Delete every value of these features...
        todo!()
    }

    async fn stored_names(&self) -> laravel::Result<Vec<String>> {
        // Return the name of every feature that has a stored value...
        todo!()
    }
}
```

`add` 必须以原子方式执行检查和插入（例如忽略唯一键冲突的插入操作），以确保并发的首次检查对同一个值达成一致。由远程功能开关服务支持的存储还可以实现 `defined_for`，以公开未在 Rust 中声明的开关，调用方可以通过 `user.features().find(name)` 来查找这些开关。

在 `src/app.rs` 的 `with_services` 中注册你的自定义存储，然后通过 `FEATURE_STORE=redis` 选择它：

```rust
Application::configure()
    .with_services(|app| {
        app.features()
            .extend("redis", |_app| async { Ok(RedisFeatureStore) });
    })
```

扩展包可以在其[服务提供者](/rust/docs/0.x/packages#service-providers)的 `register` 方法中通过 `app.features().extend(..)` 注册自定义存储。

<a id="testing" name="testing"></a>
## 测试

测试默认使用 `memory` 存储，且每个测试都会在一个从空存储开始的隔离应用实例中运行，因此不需要 `features` 数据表。

使用 `feature::fake` 可以在当前测试的剩余时间内，为所有作用域固定某个功能开关的值：

```rust
use laravel::feature;
use laravel::testing::prelude::*;

use app::features::{self, ButtonColor};

#[laravel::test]
async fn the_new_api_lists_servers(app: Application) {
    feature::fake(features::new_api, true);
    feature::fake(features::purchase_button, Some(ButtonColor::TartOrange));

    app.get("/api/servers").await.assert_ok();
}
```

要按不同作用域返回不同的值，请调用 `feature::fake_using`，并传入一个接收该开关作用域参数（例如 `&User`）的闭包：

```rust
feature::fake_using(features::new_api, |user| user.id == 1);
```

对于使用[抽奖（Lottery）](/rust/docs/0.x/lottery#testing)的功能，你可以调用 `Lottery::always_win()` 或 `Lottery::always_lose()`。在关注特定开关的 HTTP 测试中，请优先使用 `feature::fake` 而不是 `Lottery::fix`，因为会话垃圾回收和 `ShareFeatures` 可能会在你的处理器运行之前消耗掉固定的抽奖次数。
