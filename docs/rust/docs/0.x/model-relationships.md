# 数据库：模型关联

- [简介](#introduction)
- [声明关联](#declaring-relationships)
    - [一对一与一对多](#has-one-and-has-many)
    - [从属关联（Belongs to）](#belongs-to)
    - [多对多关联（Belongs to many）](#belongs-to-many)
    - [多中取一（Has one of many）](#has-one-of-many)
    - [远程一对一与远程一对多](#has-many-through)
    - [带过滤条件的关联](#filtered-relationships)
- [查询关联模型](#querying-related-models)
- [按关联行过滤](#filtering-by-related-rows)
    - [按关联行数量过滤](#filtering-by-the-number-of-related-rows)
- [预加载](#eager-loading)
    - [嵌套预加载](#nested-eager-loading)
    - [约束预加载](#constraining-eager-loads)
    - [统计关联行数量](#counting-related-rows)
    - [求和、极值、平均值与存在性检查](#other-aggregate-functions)
    - [加载到已有模型中](#loading-into-models-you-already-have)
    - [读取已加载的关联](#reading-loaded-relationships)
- [创建与更新关联模型](#creating-related-models)
- [附加与同步中间表行](#attaching-and-syncing-join-rows)
- [定义中间表模型](#defining-join-row-models)
    - [访问中间表属性](#accessing-join-row-attributes)
    - [直接查询中间表行](#querying-join-rows-directly)
    - [按中间表列过滤与排序](#filtering-by-join-row-columns)
    - [写入中间表列](#writing-join-row-columns)
- [多态关联](#polymorphic-relationships)
    - [声明多态关联](#declaring-polymorphic-relationships)
    - [加载多态关联](#loading-polymorphic-relationships)
    - [按关联指向的模型过滤](#filtering-polymorphic-relationships)
    - [写入多态关联](#writing-polymorphic-relationships)
    - [多对多态关联](#many-to-many-polymorphic-relationships)
- [序列化关联](#serializing-relationships)

<a id="introduction" name="introduction"></a>
## 简介

数据表之间往往互相关联：例如，一篇博客文章有一位作者和多条评论。通过关联，你只需在[模型](/rust/docs/0.x/models)上声明一次这些关系，随后即可直接加载、过滤并创建关联模型，无需手动编写连接查询。

关联是模型上的一个字段，并带有诸如 `#[belongs_to]` 或 `#[has_many]` 之类的属性注解。例如，下面这个 `Post` 属于一位用户，并拥有多条评论：

```rust
// src/models/post.rs
use laravel::model::{BelongsTo, HasMany, model};
use laravel::time::Timestamp;

use crate::models::{Comment, User};

#[model]
pub struct Post {
    pub id: i64,
    pub user_id: i64,
    pub title: String,
    #[default]
    pub votes: i64,
    pub published_at: Option<Timestamp>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,

    #[belongs_to]
    pub user: BelongsTo<User>,
    #[has_many]
    pub comments: HasMany<Comment>,
}
```

声明关联后，你可以在查询模型时对其进行预加载：

```rust
use laravel::inertia::{self, Page, props};
use laravel::prelude::*;

use crate::models::Post;

pub async fn show(Params(id): Params<i64>) -> laravel::Result<Page> {
    let post = Post::query()
        .with((Post::user, Post::comments))
        .find_or_fail(id)
        .await?;

    Ok(inertia::render("Posts/Show", props! { post }))
}
```

关联绝不会在后台进行懒加载。请使用 `with` 提前加载你所需的关联（或通过 `post.comments()` 等方法直接查询它们），从设计上避免意外的 N+1 查询问题。

<a id="declaring-relationships" name="declaring-relationships"></a>
## 声明关联

使用关联属性及其对应的包装类型（例如 `#[belongs_to]` 搭配 `BelongsTo<User>`，或 `#[has_many]` 搭配 `HasMany<Comment>`）来注解模型字段。关联字段不是数据库列，默认情况下查询返回的关联字段处于未加载状态，直到你通过[预加载](#eager-loading)请求加载它们为止。

<a id="has-one-and-has-many" name="has-one-and-has-many"></a>
### 一对一与一对多

`#[has_many]` 关联将一个父模型连接到任意数量的子记录。例如，一个用户拥有多篇文章，其中每篇文章的 `user_id` 列存储该用户的主键。默认情况下，Laravel 期望子表上的外键匹配父结构体的蛇形命名（snake-case）名称加上 `_id`（`User` 对应 `user_id`，`BlogPost` 对应 `blog_post_id`）：

```rust
// src/models/user.rs
use laravel::auth::Authenticatable;
use laravel::model::{HasMany, model};

use crate::models::Post;

#[model]
#[derive(Authenticatable)]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    // Other fields...

    #[has_many]
    pub posts: HasMany<Post>,
}
```

当每个父记录最多对应一条关联行时（例如带有 `user_id` 列的 `Profile`），`#[has_one]` 关联遵循相同的命名约定。只要记录可能不存在，就应将目标类型包装在 `Option` 中（`HasOne<Option<Profile>>`），因为如果找不到个人资料，加载非可选的 `HasOne<Profile>` 将会失败：

```rust
#[has_one]
pub profile: HasOne<Option<Profile>>,
```

如果外键或父键使用了非默认的列名，可以使用 `foreign_key` 和 `local_key` 覆盖它们。例如，下面这段代码会匹配 `author_email` 列等于用户 `email` 列的文章：

```rust
#[has_many(foreign_key = "author_email", local_key = "email")]
pub authored_posts: HasMany<Post>,
```

<a id="belongs-to" name="belongs-to"></a>
### 从属关联（Belongs to）

`#[belongs_to]` 关联是 `#[has_one]` 和 `#[has_many]` 的反向关联，用于将当前模型上的外键列关联到另一个模型的主键。按照约定，Laravel 会在字段名后追加 `_id`，因此 `user` 字段对应读取 `user_id`：

```rust
use laravel::model::{BelongsTo, model};

use crate::models::User;

#[model]
pub struct Post {
    pub id: i64,
    pub user_id: i64,
    pub editor_id: Option<i64>,

    #[belongs_to]
    pub user: BelongsTo<User>,
    #[belongs_to]
    pub editor: BelongsTo<Option<User>>,
}
```

每当外键可为空（如上面的 `editor_id`）或引用的记录可能不存在时，请使用 `BelongsTo<Option<User>>`，因为如果父行缺失，预加载非可选的 `BelongsTo<User>` 会返回错误。

如果你的数据表使用了非标准的列名，请显式指定它们。`foreign_key` 是当前模型上的列，而 `owner_key` 是关联模型上被引用的列。在这里，`author` 会将文章的 `author_email` 列与用户的 `email` 列进行匹配：

```rust
#[belongs_to(foreign_key = "author_email", owner_key = "email")]
pub author: BelongsTo<User>,
```

<a id="belongs-to-many" name="belongs-to-many"></a>
### 多对多关联（Belongs to many）

多对多关联通过中间连接表在两个方向上连接模型。例如，一篇文章可以拥有多个标签，而每个标签也可以属于多篇文章：

```rust
// src/models/post.rs
use laravel::model::{BelongsToMany, model};

use crate::models::Tag;

#[model]
pub struct Post {
    pub id: i64,
    // ...

    #[belongs_to_many]
    pub tags: BelongsToMany<Tag>,
}
```

```rust
// src/models/tag.rs
use laravel::model::model;

#[model]
pub struct Tag {
    pub id: i64,
    pub name: String,
}
```

默认情况下，Laravel 会将两个模型的蛇形命名名称按字母顺序以下划线拼接，从而确定中间表名称（因此 `Post` 和 `Tag` 使用 `post_tag`），并期望外键列以每个模型名称加上 `_id` 命名（`post_id` 和 `tag_id`）。

在[数据库迁移](/rust/docs/0.x/migrations)中创建该中间表，并在一对表外键上添加唯一索引，以防止将同一个标签重复附加到同一篇文章上：

```rust
// database/migrations/2026_11_07_120000_create_post_tag_table.rs
use laravel::db::AnyTransaction;

pub async fn migrate(tx: &mut AnyTransaction<'_>) -> laravel::Result<()> {
    tx.schema()
        .create("post_tag", |table| {
            table.foreign_id("post_id").constrained().cascade_on_delete();
            table.foreign_id("tag_id").constrained().cascade_on_delete();

            table.unique(["post_id", "tag_id"]);
        })
        .await
}
```

如需自定义中间表名或列名，请将它们作为属性参数传入：

```rust
#[belongs_to_many(
    table = "role_user",
    foreign_join_key = "member_id",
    related_join_key = "role_id",
)]
pub roles: BelongsToMany<Role>,
```

<a id="has-one-of-many" name="has-one-of-many"></a>
### 多中取一（Has one of many）

当一个模型拥有许多关联行时，你经常需要方便地访问其中某一条突出的记录，例如用户的最新一笔订单。可以在 `#[has_many]` 关联旁边声明一个 `#[has_one(latest_of_many)]` 关联：

```rust
// src/models/user.rs
use laravel::model::{HasMany, HasOne, model};

use crate::models::Order;

#[model]
pub struct User {
    pub id: i64,
    // ...

    #[has_many]
    pub orders: HasMany<Order>,
    #[has_one(latest_of_many)]
    pub latest_order: HasOne<Option<Order>>,
}
```

`latest_of_many` 会选择主键最大的订单，而 `oldest_of_many` 会选择主键最小的订单。除非能保证每位用户都一定有订单，否则请将该字段声明为 `HasOne<Option<Order>>`。

如果要按时间戳或其他列（而非主键）排序，请将列名传给 `latest_of_many` 或 `oldest_of_many`：

```rust
#[has_one(latest_of_many = Order::placed_at)]
pub latest_order: HasOne<Option<Order>>,
```

若要按某列的最大值或最小值来选择记录（例如用户按价格算最大的一笔订单），请将 `of_many` 与 `max` 或 `min` 结合使用：

```rust
#[has_one(of_many(Order::price, max))]
pub largest_order: HasOne<Option<Order>>,
```

当出现并列值时，`max` 和 `latest_of_many` 会取主键较大者，而 `min` 和 `oldest_of_many` 会取主键较小者。排序列为 `NULL` 的行将被排除。`#[morph_one]` 和 `#[has_one_through]` 也接受相同的选项，例如 `#[morph_one(Image::imageable, latest_of_many)]`。

多中取一关联可以像其他任何 `#[has_one]` 关联一样与 `with`、`with_count` 和 `has_where` 一起使用。条件会专门作用于所选出的那一条记录，因此下面这个查询会找出“最新订单处于 pending 状态”的用户，而不是“拥有任意一笔 pending 订单”的用户：

```rust
use crate::models::{Order, User};

let waiting = User::query()
    .has_where(User::latest_order, Order::status.eq("pending"))
    .with(User::latest_order)
    .get()
    .await?;
```

[约束预加载](#constraining-eager-loads)同样在选出该行之后生效：`User::latest_order.query(|orders| orders.filter(..))` 会先选出最新订单，仅当其满足过滤条件时才加载它。如果你想在满足条件的记录*之中*选取最新订单（例如最新的已支付订单），请在关联属性上声明 [`filter`](#filtered-relationships)，使过滤操作在选择之前执行。

<a id="has-many-through" name="has-many-through"></a>
### 远程一对一与远程一对多

远程关联（through relationship）通过一个中间模型访问较远的记录行。例如，假设一个项目（project）拥有多个环境（environment），而每个环境又拥有多次部署（deployment）。即使 `deployments` 并不直接引用 `projects`，项目依然可以通过其环境来查询名下的所有部署：

```rust
// src/models/project.rs
use laravel::model::{HasMany, HasManyThrough, model};

use crate::models::{Deployment, Environment};

#[model]
pub struct Project {
    pub id: i64,
    pub name: String,

    #[has_many]
    pub environments: HasMany<Environment>,
    #[has_many_through(Project::environments, Environment::deployments)]
    pub deployments: HasManyThrough<Deployment>,
}
```

```rust
// src/models/environment.rs
use laravel::model::{HasMany, model};

use crate::models::Deployment;

#[model]
pub struct Environment {
    pub id: i64,
    pub project_id: i64,
    pub name: String,

    #[has_many]
    pub deployments: HasMany<Deployment>,
}
```

`#[has_many_through]` 引用两个现有的关联：首先是父模型到中间模型的关联，其次是中间模型到目标模型的关联。这两步都可以是 `#[has_one]`、`#[has_many]`、`#[morph_one]` 或 `#[morph_many]`（不包括[多中取一](#has-one-of-many)关联）。由于键名会直接从这两个关联继承，远程关联属性不接受任何键选项。

当最多只存在一条关联行时，`#[has_one_through]` 遵循相同的模式，例如通过机械师名下的汽车访问该汽车的车主：

```rust
#[has_one]
pub car: HasOne<Option<Car>>,
#[has_one_through(Mechanic::car, Car::owner)]
pub car_owner: HasOneThrough<Option<Owner>>,
```

若要通过中间模型从多行中选取一条（例如项目在所有环境中的最新一次部署），请将 [`latest_of_many`](#has-one-of-many) 选项直接放在 `#[has_one_through]` 上，而不是在第二步引用一个 `latest_of_many` 关联：

```rust
#[has_one_through(
    Project::environments,
    Environment::deployments,
    latest_of_many,
)]
pub latest_deployment: HasOneThrough<Option<Deployment>>,
```

远程关联的查询和预加载方式与 `#[has_many]` 或 `#[has_one]` 一致：`project.deployments` 读取已加载的部署记录，`project.deployments()` 构建查询，而 `Project::deployments` 可与 `with`、`has` 和 `with_count` 配合使用。由于该查询会连接中间表，你还可以针对中间表的列进行过滤（例如只获取生产环境中的部署）：

```rust
let deployments = project
    .deployments()
    .filter(Environment::name.eq("production"))
    .get()
    .await?;
```

远程关联是只读的，因为它无法确定新部署应该归属于哪个中间环境。请改用对应环境来创建部署，例如 `create!(environment.deployments() { .. })`。尝试通过 `project.deployments()` 进行创建会在插入任何数据之前失败，并返回包含 `Environment::deployments` 名称的错误。
<a id="filtered-relationships" name="filtered-relationships"></a>
### 带过滤条件的关联

有时你可能希望定义一个命名关联，仅暴露关联行的某个子集，例如用户的已发布文章或管理员角色。你可以在未过滤关联的旁边，为关联属性传入一个 `filter` 条件：

```rust
// src/models/user.rs
use laravel::model::{HasMany, model};

use crate::models::Post;

#[model]
pub struct User {
    pub id: i64,
    // ...

    #[has_many]
    pub posts: HasMany<Post>,
    #[has_many(filter = !Post::published_at.is_null())]
    pub published_posts: HasMany<Post>,
}
```

带过滤条件的关联表现与任何 `#[has_many]` 相同：`user.published_posts()`、`with`、`with_count`、`has`、`has_where` 以及 `doesnt_have_where` 都会自动将范围限制为匹配的行。例如，以下查询会检索至少有一篇已发布文章的所有用户及其对应的已发布文章：

```rust
use crate::models::User;

let authors = User::query()
    .has(User::published_posts)
    .with(User::published_posts)
    .get()
    .await?;
```

`filter` 表达式像 `query().filter(...)` 一样使用强类型列，因此列名和值类型都会在编译时得到校验。你可以使用 `&` 组合条件，或者调用诸如 `filter = Post::published()` 的[作用域](/rust/docs/0.x/models#scopes)。除 `#[morph_to]` 外，所有关联属性均支持 `filter`。

#### 过滤连接行列

在 `#[belongs_to_many]` 上，`filter` 还可以约束[连接行](#defining-join-row-models)上的列。例如，以下关联仅返回用户的 `role_user` 成员记录中满足 `level = "admin"` 的角色：

```rust
#[belongs_to_many(filter = Membership::level.eq("admin"))]
pub admin_roles: BelongsToMany<Role, Membership>,
```

#### 通过带过滤条件的关联创建和更新

当你通过带过滤条件的关联创建记录时，Laravel 会自动填充所有使用 `eq` 约束的列，从而使插入的行满足过滤条件：

```rust
use laravel::model::create;

// Automatically sets `approved` to `true`...
let comment = create!(post.approved_comments() { body: "Thanks!" }).await?;

// Automatically sets `level` to `"admin"` on the join row...
user.admin_roles().attach(&role).await?;
```

非等值过滤条件（例如 `!Post::published_at.is_null()`）不会自动填充，因此除非你自行设置 `published_at`，否则通过 `user.published_posts()` 创建的文章仍会处于草稿状态。

在带过滤条件的 `#[belongs_to_many]` 关联上，写入方法（`detach`、`sync`、`toggle` 和 `update_join_row`）仅影响匹配该过滤条件的连接行，其他角色不会受到影响：

```rust
// Replaces only the user's admin roles, leaving non-admin roles intact...
user.admin_roles().sync(&input.role_ids).await?;
```

由于每个用户的每个角色在 `role_user` 中只有一行记录，对用户已经以其他级别持有的角色调用 `attach` 会违反唯一索引。若要提升现有成员记录的级别，请改为通过未过滤的关联来更新连接行：

```rust
use laravel::model::joined;

user.roles()
    .update_join_row(&role, joined!(Membership { level: "admin" }))
    .await?;
```

#### 将过滤条件与其他关联结合使用

你可以将 `filter` 与[多中取一关联](#has-one-of-many)以及[远程关联](#has-many-through)结合使用：

```rust
// Selects the latest published post...
#[has_one(latest_of_many, filter = !Post::published_at.is_null())]
pub latest_published_post: HasOne<Option<Post>>,

// Fetches comments only on the user's published posts...
#[has_many_through(User::published_posts, Post::comments)]
pub published_comments: HasManyThrough<Comment>,
```

通过带过滤条件的关联限定范围的[嵌套路由绑定](/rust/docs/0.x/models#nested-models)同样也只会解析匹配的行。

<a id="querying-related-models" name="querying-related-models"></a>
## 查询关联模型

将关联作为方法调用会返回一个已经限定到该父模型的查询构造器。例如，`user.posts()` 返回一个限定为该用户文章的 `db::Builder<Post>`，支持所有[查询构造器](/rust/docs/0.x/queries)子句。下面的处理器会按最新发布顺序列出当前已登录用户的草稿：

```rust
use laravel::prelude::*;

use crate::models::{Post, User};

pub async fn drafts(
    Authenticated(user): Authenticated<User>,
) -> laravel::Result<Json<Vec<Post>>> {
    let drafts = user
        .posts()
        .filter(Post::published_at.is_null())
        .order_by(Post::created_at.desc())
        .get()
        .await?;

    Ok(Json(drafts))
}
```

统计和删除关联行遵循相同的模式：

```rust
let count = user.posts().count().await?;

user.posts().filter(Post::votes.lt(-10)).delete().await?;
```

由于 Laravel 会将每次 `filter` 调用包裹在各自的括号中，使用 `|` 组合条件依然会将结果限制为该用户的文章：`user.posts().filter(Post::votes.gt(100) | Post::title.eq("Hello"))` 永远不会匹配到其他用户的文章。

在 `#[belongs_to_many]` 关联上，该方法返回 `model::ManyToMany`，它既暴露了[连接表写入](#attaching-and-syncing-join-rows)方法，也提供了诸如 `get()` 和 `count()` 等快捷方法。若要链式调用 `filter` 或 `order_by` 等额外查询子句，请先调用 `query()`：

```rust
let post = Post::find_or_fail(1).await?;

let tags = post.tags().query().order_by(Tag::name).get().await?;
```

<a id="filtering-by-related-rows" name="filtering-by-related-rows"></a>
## 根据关联行过滤

你可以使用 `has`、`has_where`、`doesnt_have` 和 `doesnt_have_where`，根据是否存在关联记录来过滤模型查询：

```rust
use crate::models::{Post, User};

let authors = User::query()
    .has(User::posts)
    .get()
    .await?;

let popular = User::query()
    .has_where(User::posts, Post::votes.gt(10))
    .get()
    .await?;

let lurkers = User::query()
    .doesnt_have(User::posts)
    .get()
    .await?;

let unrecognized = User::query()
    .doesnt_have_where(User::posts, Post::votes.gt(10))
    .get()
    .await?;
```

`User::posts.exists()` 会以可组合的 `db::Condition` 形式生成相同的检查条件，使你能够将其与 `|`、`&` 和 `!` 组合，或嵌套在 `has_where` 中。例如，以下查询分别查找拥有文章或使用 `@laravel.com` 邮箱地址的用户，以及至少有一篇带评论文章的用户：

```rust
let users = User::query()
    .filter(User::posts.exists() | User::email.ends_with("@laravel.com"))
    .get()
    .await?;

let commented = User::query()
    .has_where(User::posts, Post::comments.exists())
    .get()
    .await?;
```

`exists_where` 用于构建 `has_where` 的条件形式，以便你可以将其与 `|` 或其他过滤条件组合。例如，以下查询会查找拥有投票数超过 10 的文章或使用 `@laravel.com` 邮箱地址的用户：

```rust
let users = User::query()
    .filter(
        User::posts.exists_where(Post::votes.gt(10))
            | User::email.ends_with("@laravel.com"),
    )
    .get()
    .await?;
```

<a id="filtering-by-the-number-of-related-rows" name="filtering-by-the-number-of-related-rows"></a>
### 根据关联行数量过滤

当仅检查是否存在至少一条关联行还不够时（例如列出拥有三篇及以上文章的作者排行榜），可以使用 `User::posts.count()` 并将其与一个数字进行比较：

```rust
use crate::models::{Post, User};

let prolific = User::query()
    .filter(User::posts.count().ge(3))
    .get()
    .await?;
```

如果只想统计满足特定条件的关联行数量，请使用 `count_where`。例如，以下查询会查找至少有三篇投票数超过 10 的文章的用户：

```rust
let popular = User::query()
    .filter(User::posts.count_where(Post::votes.gt(10)).ge(3))
    .get()
    .await?;
```

由于数量比较返回标准的 `db::Condition`，你可以将其与 `|` 组合或嵌套在 `has_where` 中。以下查询分别查找恰好有一篇文章或使用 `@laravel.com` 邮箱地址的用户，以及拥有至少五条评论的文章的用户：

```rust
let users = User::query()
    .filter(User::posts.count().eq(1) | User::email.ends_with("@laravel.com"))
    .get()
    .await?;

let discussed = User::query()
    .has_where(User::posts, Post::comments.count().ge(5))
    .get()
    .await?;
```

你还可以将关联数量传入 `order_by`，以按模型拥有的关联记录数量进行排序。例如，以下查询会检索文章数量最多的十位用户：

```rust
let busiest = User::query()
    .order_by(User::posts.count().desc())
    .limit(10)
    .get()
    .await?;
```

关联数量支持将 `eq`、`ne`、`lt`、`le`、`gt`、`ge` 和 `between` 与整数配合使用。

<a id="eager-loading" name="eager-loading"></a>
## 预加载

假设你要列出 25 篇文章以及每位作者的名字。在循环中查询每篇文章的作者会执行 26 次查询：一次查询文章，外加每位作者各一次查询。预加载可以将这一过程缩减为两次查询。只需将关联传入 `with`，即可为查询返回的每个模型加载该关联：

```rust
use crate::models::Post;

let posts = Post::query().with(Post::user).get().await?;

for post in &posts {
    println!("{} by {}", post.title, post.user.name);
}
```

Laravel 会先执行 `posts` 查询，然后执行一条查询来获取所有被引用的用户，并填充每篇文章的 `user` 字段。要一次预加载多个关联，请以元组形式传入（每个关联会执行一次查询）：

```rust
let posts = Post::query()
    .with((Post::user, Post::comments))
    .get()
    .await?;
```

<a id="nested-eager-loading" name="nested-eager-loading"></a>
### 嵌套预加载

要预加载关联模型的关联，可以在关联描述符上链式调用 `with`。例如，以下代码会加载每个用户的文章，以及每篇文章的评论和标签：

```rust
use crate::models::{Post, User};

let users = User::query()
    .with(User::posts.with((Post::comments, Post::tags)))
    .get()
    .await?;
```

<a id="constraining-eager-loads" name="constraining-eager-loads"></a>
### 约束预加载

若要在预加载期间过滤、排序或限制获取的关联记录数量，请向关联的 `query` 方法传入一个闭包。例如，以下代码会加载每个用户最近的三篇已发布文章：

```rust
use crate::models::{Post, User};

let users = User::query()
    .with(User::posts.query(|posts| {
        posts
            .filter(!Post::published_at.is_null())
            .order_by(Post::published_at.desc())
            .limit(3)
    }))
    .get()
    .await?;
```

预加载中的 `limit` 和 `offset` 是针对每个父记录分别生效的，而非全局生效，因此每位用户最多都会收到三篇文章。在限制预加载数量时，请务必包含 `order_by` 以确保选择结果具有确定性。

你可以按任意顺序链式调用 `with` 和 `query`，并在多个层级上嵌套约束。例如，以下代码会加载每个用户最近的三篇已发布文章，且仅加载这些文章中已获批准的评论：

```rust
use crate::models::{Comment, Post, User};

let users = User::query()
    .with(
        User::posts
            .query(|posts| {
                posts
                    .filter(!Post::published_at.is_null())
                    .order_by(Post::published_at.desc())
                    .limit(3)
            })
            .with(Post::comments.query(|comments| {
                comments.filter(Comment::approved.eq(true))
            })),
    )
    .get()
    .await?;
```

<a id="counting-related-rows" name="counting-related-rows"></a>
### 统计关联行数量

若要在不加载关联记录本身的情况下检索其数量，可以在查询上调用 `with_count`，并通过关联字段上的 `count()` 读取结果：

```rust
use crate::models::Post;

let posts = Post::query().with_count(Post::comments).get().await?;

for post in &posts {
    println!("{} has {} comments", post.title, post.comments.count());
}
```

传入带约束的关联可以只统计关联行的某个子集。例如，以下代码会统计每篇文章已获批准的评论数量：

```rust
use crate::models::{Comment, Post};

let posts = Post::query()
    .with_count(Post::comments.query(|comments| {
        comments.filter(Comment::approved.eq(true))
    }))
    .get()
    .await?;
```

<a id="other-aggregate-functions" name="other-aggregate-functions"></a>
### 求和、极值、平均值与存在性

除了计数之外，Laravel 还可以在不加载关联行的情况下，针对关联模型的列计算总和、平均值、最小值和最大值。例如，作者目录可以通过调用 `with_sum`、`with_max`、`with_min` 或 `with_avg`，并从关联字段上对应的方法读取值，从而获取每位用户的文章总投票数和最新发布时间戳：

```rust
use laravel::time::Timestamp;

use crate::models::{Post, User};

let users = User::query()
    .with_sum(User::posts, Post::votes)
    .with_max(User::posts, Post::published_at)
    .get()
    .await?;

for user in &users {
    let votes: i64 = user.posts.sum(Post::votes);
    let latest: Option<Timestamp> = user.posts.max(Post::published_at);
}
```

返回类型取决于聚合函数和列类型：

| 方法 | 列类型 | 返回类型 |
| --- | --- | --- |
| `sum(column)` | 数值列 | 整数为 `i64`，浮点数为 `f64`，十进制数为 `Decimal`（无关联行时为 `0`） |
| `avg(column)` | 数值列 | `Option<f64>` |
| `max(column)`、`min(column)` | 数字、文本、日期与时间 | 列内部类型对应的 `Option<T>` |

使用 `with_exists` 可以检查是否存在任何关联行，并通过 `exists()` 读取布尔值。与 `with_count` 一样，它接受单个关联或一个元组：

```rust
let users = User::query()
    .with_exists((User::posts, User::profile))
    .get()
    .await?;

let writers = users
    .iter()
    .filter(|user| user.posts.exists())
    .count();
```

带约束的关联适用于所有聚合方法，你也可以聚合[连接行列](#defining-join-row-models)，例如 `with_max(User::roles, Membership::expires_at)`。单个关联字段可以同时存储多个计算出的聚合值（例如同时使用 `with_count(User::posts)` 和 `with_sum(User::posts, Post::votes)`）。

由于模型查询会填充模型的每一个列，因此它们不暴露 `select` 或 `add_select`。这些关联聚合方法涵盖了大多数汇总视图；如需任意自定义投影，请使用 [`db::table`](/rust/docs/0.x/queries#retrieving-rows) 将查询结果映射到派生了 `db::FromRow` 的结构体中。
<a id="loading-into-models-you-already-have" name="loading-into-models-you-already-have"></a>
### 加载到已有模型中

当你已经持有某个模型（例如通过[路由模型绑定](/rust/docs/0.x/models#route-model-binding)注入的模型）或包含模型的 `Vec` 时，可以使用 `with` 所接受的任意关联或元组来调用 `load`：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::{Post, User};

pub async fn show(mut user: User) -> laravel::Result<Page> {
    user.load(User::posts.with(Post::comments)).await?;

    Ok(inertia::render("Users/Show", props! { user }))
}
```

```rust
let mut users = User::all().await?;

users.load((User::posts, User::profile)).await?;
```

你也可以使用 `.query(..)` 对 `load` 进行约束，如[约束预加载](#constraining-eager-loads)所示：

```rust
user.load(User::posts.query(|posts| {
    posts
        .filter(Post::published_at.is_not_null())
        .order_by(Post::published_at.desc())
        .limit(5)
}))
.await?;
```

`load` 总是会执行查询并替换任何此前已加载的值。当部分模型可能已经加载了某个关联时，请改用 `load_missing`。例如，如果一个辅助函数需要渲染文章及其作者，而某些调用方已经预加载了 `Post::user`，那么 `load_missing` 只会查询缺失的作者；如果每篇文章都已加载作者，则会完全跳过该查询：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::Post;

pub async fn render_feed(mut posts: Vec<Post>) -> laravel::Result<Page> {
    posts.load_missing(Post::user).await?;

    Ok(inertia::render("Posts/Feed", props! { posts }))
}
```

嵌套关联同样会在每一层级跳过已加载的关联。下面的代码会为尚未加载文章的用户加载文章，然后为每篇缺失评论的文章加载评论，包括此前就已经加载过的文章：

```rust
users.load_missing(User::posts.with(Post::comments)).await?;
```

#### 加载计数与聚合值

`load_count` 用于统计你已持有模型上的关联行数，与查询上的 `with_count` 相对应。`load_exists`、`load_sum`、`load_max`、`load_min` 和 `load_avg` 同样适用于单个模型和 `Vec` 切片。下面这个处理器展示了如何返回通过路由模型绑定获取的用户及其文章数量和总投票数：

```rust
use laravel::inertia::{self, Page, props};

use crate::models::{Post, User};

pub async fn show(mut user: User) -> laravel::Result<Page> {
    user.load_count(User::posts).await?;
    user.load_sum(User::posts, Post::votes).await?;

    Ok(inertia::render("Users/Show", props! { user }))
}
```

你也可以在已加载的关联字段上调用这些加载器，例如在加载用户的文章之后统计每篇文章的评论数：

```rust
user.load(User::posts).await?;
user.posts.load_count(Post::comments).await?;
```

通过 [`with_count`](#counting-related-rows) 获取计数并不会将关联本身标记为已加载，因此 `load_missing` 仍会加载关联模型。传给 `load_missing` 的约束仅作用于尚未加载该关联的模型；除非你调用 `load`，否则已经持有已加载记录的模型会保持原样不变。

<a id="reading-loaded-relationships" name="reading-loaded-relationships"></a>
### 读取已加载的关联

一旦加载完成，关联字段会直接解引用为其底层值（`BelongsTo<User>` 对应 `User`，`HasMany<Comment>` 对应 `&[Comment]`）：

```rust
let post = Post::query().with((Post::user, Post::comments)).find_or_fail(1).await?;

let author = &post.user.name;
let count = post.comments.len();

for comment in &post.comments {
    // ...
}
```

访问尚未加载的关联会触发 panic，并给出指明缺失预加载项的错误信息：

```text
Post::comments isn't loaded; add `.with(Post::comments)` to the query
```

当不确定某个关联是否已加载时，可以检查 `is_loaded()`，或使用 `try_loaded()` 安全读取，它会返回 `Option<&T>` 而不会触发 panic：

```rust
if post.user.is_loaded() {
    println!("Author: {}", post.user.name);
}

if let Some(comments) = post.comments.try_loaded() {
    println!("{} comments loaded", comments.len());
}
```

如果你加载了关联本身，而不是调用 `with_count` 或 `with_exists`，`post.comments.count()` 和 `post.comments.exists()` 依然可以通过检查已加载的记录正常工作。读取任何其他未曾请求的聚合值（如 `sum`、`max`、`min` 或 `avg`）则会触发 panic，并提示需要添加的确切调用，例如 ``add `.with_max(User::posts, Post::votes)` to the query``。

<a id="creating-related-models" name="creating-related-models"></a>
## 创建与更新关联模型

要插入属于已有父记录的子记录，请将父模型的关联查询传给 `create!`。Laravel 会自动填充外键（`post_id`）：

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::models::{Post, User};

pub async fn store(
    post: Post,
    Authenticated(user): Authenticated<User>,
) -> laravel::Result<Redirect> {
    create!(post.comments() { body: "First!", user: &user }).await?;

    Ok(Redirect::back())
}
```

关联创建也接受[填充结构体](/rust/docs/0.x/models#fill-structs)（`create!(post.comments() { ..input })`）或记录列表：

```rust
let comments = create!([
    post.comments() { body: "One", user: &user },
    post.comments() { body: "Two", user: &user },
])
.await?;
```

在 `#[belongs_to_many]` 关联上，`create!` 会同时插入新的关联模型以及连接表中的关联行：

```rust
let tag = create!(post.tags() { name: "Rust" }).await?;
```

当你需要动态构建插入操作时，可以调用 `post.comments().create()` 获取预先填充好外键的创建构造器，或调用 `create_many` 在单个事务中插入一组构造器或填充结构体：

```rust
let comment = post
    .comments()
    .create()
    .body("Nice post!")
    .user(&user)
    .await?;

let tags = post
    .tags()
    .create_many([
        Tag::create().name("Rust"),
        Tag::create().name("Laravel"),
    ])
    .await?;
```

你也可以通过在关联字段中嵌套结构体字面量，在单次 `create!` 调用中同时插入父模型及其关联模型。所有插入都会在同一个事务中执行，并在内存中填充该关联：

```rust
let post = create!(Post {
    title: "Hello",
    user: User {
        name: "Abigail",
        email: "abigail@laravel.com",
        password: "secret",
    },
})
.await?;
```

要了解更多关于嵌套创建与批量创建的内容，请参阅[一起创建关联模型](/rust/docs/0.x/models#creating-related-models-together)。

要将 `#[belongs_to]` 关联重新指定给不同的父模型（例如将文章转移给另一位作者），只需在 `update!` 中赋值新的父模型：

```rust
use laravel::model::update;

update!(post { user: &user }).await?;
```

Laravel 会在数据库中更新 `user_id` 并刷新内存中的 `post.user`，因此你无需再次查询即可立即读取。

<a id="attaching-and-syncing-join-rows" name="attaching-and-syncing-join-rows"></a>
## 附加与同步连接行

与外键直接存储在子表上的一对多关联不同，多对多关联将其关联关系存储在中间连接表（例如连接 `posts` 和 `tags` 的 `post_tag`）中。无需手动在该连接表中插入和删除行，Laravel 直接在你的 `#[belongs_to_many]` 关联上提供了辅助方法，用于附加（attach）、分离（detach）、同步（sync）、切换（toggle）以及更新连接行。

要将一个或多个关联记录链接到模型，可以向 `attach` 传入单个模型、单个主键，或由它们组成的数组、`Vec` 或切片：

```rust
post.tags().attach(&rust).await?;
post.tags().attach([&rust, &release]).await?;
post.tags().attach([1, 2]).await?;
```

要在不删除关联模型本身的情况下从连接表中移除链接，请调用 `detach`。它接受与 `attach` 相同的参数，并返回被移除的连接行数：

```rust
post.tags().detach(&release).await?;
post.tags().detach([1, 2]).await?;
```

当表单提交了模型应当拥有的完整关联记录集合时（例如编辑文章时所选中的标签），请使用 `sync`。它会附加列表中尚未链接的 ID，并分离列表中未包含的已有链接：

```rust
use laravel::prelude::*;

use crate::models::Post;

#[laravel::input]
#[validate(anyone)]
pub struct PostTags {
    pub tag_ids: Vec<i64>,
}

pub async fn update(post: Post, Valid(input): Valid<PostTags>) -> laravel::Result<Redirect> {
    post.tags().sync(&input.tag_ids).await?;

    Ok(Redirect::back())
}
```

如果你想反转一组记录的链接状态——将当前已链接的分离，同时将未链接的附加——请调用 `toggle`：

```rust
post.tags().toggle([&rust, &release]).await?;
```

`sync` 和 `toggle` 都会返回一个 `model::SyncChanges` 结构体，其中列出了 `attached`、`detached` 和 `updated` 的键：

```rust
let changes = post.tags().sync([2, 3]).await?;

if !changes.attached.is_empty() {
    // Notify followers of the new tags...
}
```

要在链接时为连接行设置额外列，请使用 `db::values!` 与每个模型或键配对。`attach` 和 `toggle` 会在新插入的行上写入这些列，而 `sync` 还会同时更新每一条保留下来的行：

```rust
use laravel::db;

post.tags()
    .attach((&rust, db::values! { pinned: true }))
    .await?;

post.tags()
    .sync([
        (&release, db::values! { pinned: true }),
        (&rust, db::values! { pinned: false }),
    ])
    .await?;
```

要在不附加或分离任何记录的情况下更新已有连接行上的额外列，请调用 `update_join_row`：

```rust
post.tags()
    .update_join_row(&rust, db::values! { pinned: true })
    .await?;
```

要随关联模型一起读回这些列，并让编译器检查其名称和类型，请在[连接行模型](#defining-join-row-models)中描述它们。

<a id="defining-join-row-models" name="defining-join-row-models"></a>
## 定义连接行模型

连接表通常不仅包含两个外键。例如，用户的角色可能会通过 `role_user` 表上的 `expires_at` 列来设置过期时间。为了在获取关联模型的同时读取额外的连接表列，可以定义一个带有 `#[join_row]` 注解的结构体，并为每一列声明一个字段：

```rust
// src/models/membership.rs
use laravel::model::join_row;
use laravel::time::Timestamp;

#[join_row(table = "role_user")]
pub struct Membership {
    pub level: String,
    pub expires_at: Option<Timestamp>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}
```

只需列出你关心的连接表列即可。按照约定，表名为结构体名称的蛇形命名（snake-case，例如 `RoleUser` 对应 `role_user`）；使用 `#[join_row(table = "..")]` 可以指定不同的表名。字段类型、`#[column("..")]`、`#[default]` 以及 `created_at` / `updated_at` 时间戳的用法与模型字段相同，且 `#[join_row]` 会自动派生 `Clone`、`Debug` 和 `Serialize`，从而使连接属性能够[在 `join` 键下序列化](#serializing-relationships)。

在模型上定义该关联时，请在关联两端的第二个类型参数位置传入连接行结构体（关联会自动从连接行继承表名）：

```rust
// src/models/user.rs
use laravel::model::{BelongsToMany, model};

use crate::models::{Membership, Role};

#[model]
pub struct User {
    pub id: i64,
    // ...

    #[belongs_to_many]
    pub roles: BelongsToMany<Role, Membership>,
}
```

```rust
// src/models/role.rs
#[model]
pub struct Role {
    pub id: i64,
    pub name: String,

    #[belongs_to_many]
    pub users: BelongsToMany<User, Membership>,
}
```

<a id="accessing-join-row-attributes" name="accessing-join-row-attributes"></a>
### 访问连接行属性

预加载会将 `user.roles` 的每一项填充为 `model::Joined<Role, Membership>`，它会解引用为 `Role` 并在 `.join` 上暴露连接表属性：

```rust
pub async fn show(mut user: User) -> laravel::Result<Page> {
    user.load(User::roles).await?;

    let admin_until = user
        .roles
        .iter()
        .find(|role| role.name == "admin")
        .and_then(|role| role.join.expires_at);

    Ok(inertia::render("Users/Show", props! { user, admin_until }))
}
```

由于 `Joined<Role, Membership>` 会解引用为 `Role`，因此 `Role` 的字段和方法可以直接在其上使用，`&Joined<Role, Membership>` 可以传递到任何期望 `&Role` 的地方，并且关联写入操作也直接接受它：

```rust
let role = &user.roles[0];

println!("{} ({})", role.name, role.join.level);

audit_role(role); // accepts `&Role`

user.roles().detach(role).await?;
```

<a id="querying-join-rows-directly" name="querying-join-rows-directly"></a>
### 直接查询连接行

要在不将结果填充到 `user` 上的情况下同时查询用户的角色及其连接行（例如对长列表进行分页时），可以在关联上调用 `joined()`，通过 `query` 链式添加可选子句，最后以 `get`、`first`、`paginate`、`simple_paginate` 或 `cursor` 结束。例如，以下查询按成员关系创建时间排序，以每页 15 条分页获取用户的角色，并返回与各自 `Membership` 连接行配对的 `Role`：

```rust
let roles = user
    .roles()
    .joined()
    .query(|roles| roles.order_by(Membership::created_at.desc()))
    .paginate(15)
    .await?;
```

`find` 和 `find_or_fail` 根据主键获取单个已附加的模型及其连接行；如果记录尚未链接，`find` 会返回 `None`：

```rust
let expires_at = user
    .roles()
    .joined()
    .find(2)
    .await?
    .and_then(|role| role.join.expires_at);
```

直接调用 `user.roles().get()` 仍会继续返回不带连接行的普通 `Role` 模型。

<a id="filtering-by-join-row-columns" name="filtering-by-join-row-columns"></a>
### 按连接行列进行筛选和排序

`#[join_row]` 会生成强类型的列常量（例如 `Membership::expires_at`），它们可用于任何连接了该连接表的查询中：包括关联查询、约束预加载、`has_where`、`doesnt_have_where` 和 `with_count`。你可以直接在连接行结构体上定义可复用的查询作用域和实例方法：

```rust
use laravel::db::Condition;

impl Membership {
    /// Memberships that haven't expired...
    pub fn current() -> Condition {
        Membership::expires_at.is_null() | Membership::expires_at.gt(laravel::now())
    }

    /// Whether this membership hasn't expired...
    pub fn is_current(&self) -> bool {
        self.expires_at
            .is_none_or(|expires_at| expires_at > laravel::now().timestamp())
    }
}

// Load the user's active roles, newest first...
let user = User::query()
    .with(User::roles.query(|roles| {
        roles
            .filter(Membership::current())
            .order_by(Membership::created_at.desc())
    }))
    .find_or_fail(1)
    .await?;

// Find users with an active admin role...
let admins = User::query()
    .has_where(User::roles, Role::name.eq("admin") & Membership::current())
    .get()
    .await?;

// Find users with no active roles...
let lapsed = User::query()
    .doesnt_have_where(User::roles, Membership::current())
    .get()
    .await?;
```

一旦加载了 `user.roles`，`is_current` 就可以让你在内存中过滤掉已过期的角色：

```rust
let expired: Vec<&str> = user
    .roles
    .iter()
    .filter(|role| !role.join.is_current())
    .map(|role| role.name.as_str())
    .collect();
```

要在不加载用户所有角色的情况下检查用户是否持有某个有效角色（例如在授权策略内部），可以过滤关联查询并调用 `exists`：

```rust
let is_admin = user
    .roles()
    .query()
    .filter(Role::name.eq("admin") & Membership::current())
    .exists()
    .await?;
```

`latest`、`oldest`、`pluck` 和 `value` 也同样接受连接行列：

```rust
let newest: Vec<String> = user
    .roles()
    .query()
    .latest(Membership::created_at)
    .pluck(Role::name)
    .await?;
```
<a id="writing-join-row-columns" name="writing-join-row-columns"></a>
### 写入关联行字段

要在 `attach`、`sync`、`toggle` 或 `update_join_row` 中以编译期类型检查的方式填充关联表字段，可将每个关联模型与 `joined!` 配对。标准的 Rust 字段简写语法在此同样适用：

```rust
use laravel::model::joined;
use laravel::prelude::*;

#[laravel::input]
#[validate(anyone)]
pub struct GrantRole {
    pub level: String,
}

pub async fn grant(
    user: User,
    role: Role,
    Valid(GrantRole { level }): Valid<GrantRole>,
) -> laravel::Result<Redirect> {
    user.roles()
        .attach((
            &role,
            joined!(Membership {
                level,
                expires_at: laravel::now().plus(30.days()),
            }),
        ))
        .await?;

    Ok(Redirect::back())
}
```

#### 同步与更新关联行

向 `sync` 传入由配对组成的数组，或向 `update_join_row` 传入关联模型与 `joined!` 值：

```rust
user.roles()
    .sync([
        (1, joined!(Membership { level: "owner", expires_at: None })),
        (
            2,
            joined!(Membership {
                level: "member",
                expires_at: laravel::now().plus(7.days()),
            }),
        ),
    ])
    .await?;

user.roles()
    .update_join_row(&role, joined!(Membership { expires_at: None }))
    .await?;
```

当同步带有关联行字段值的动态角色列表时，先将配对收集到 `Vec` 中，再传给 `sync`：

```rust
let memberships: Vec<_> = input
    .roles
    .into_iter()
    .map(|role| {
        (
            role.id,
            joined!(Membership {
                level: role.level,
                expires_at: role.expires_at,
            }),
        )
    })
    .collect();

user.roles().sync(memberships).await?;
```

#### 使用填充结构体进行部分更新

对于 `PATCH` 表单等部分更新场景，可定义一个针对关联行的[填充结构体](/rust/docs/0.x/models#fill-structs)，在其中使用 [`Sometimes`](/rust/docs/0.x/models#updating-only-the-fields-a-request-sends) 字段，并在 `joined!` 末尾展开 `..input`，从而让被省略的字段保留其现有值：

```rust
use laravel::prelude::*;
use laravel::validation::Sometimes;

#[laravel::input(fills = Membership)]
#[validate(anyone)]
pub struct EditMembership {
    pub level: Sometimes<String>,
    pub expires_at: Sometimes<Option<Timestamp>>,
}

pub async fn update(
    user: User,
    role: Role,
    Valid(input): Valid<EditMembership>,
) -> laravel::Result<Redirect> {
    user.roles().update_join_row(&role, joined!(Membership { ..input })).await?;

    Ok(Redirect::back())
}
```

#### 动态构建关联行字段值

当要写入的关联字段取决于运行时逻辑时，可调用 `Membership::values()` 获取一个带有字段设置器和 `.fill(input)` 的流式构建器，它可传入任何接受 `joined!` 的位置：

```rust
let mut values = Membership::values().fill(input);

if role.name == "admin" {
    values = values.expires_at(laravel::now().plus(30.days()));
}

user.roles().update_join_row(&role, values).await?;
```

#### 在事务中创建并附加

要以原子方式创建新角色并附带关联行字段将其关联，可将这两次写入包裹在一个[事务](/rust/docs/0.x/database#transactions)中：

```rust
use laravel::db;
use laravel::model::create;

let role = db::transaction(async |_| {
    let role = create!(Role { name: "Billing" }).await?;

    user.roles().attach((&role, joined!(Membership { level: "owner" }))).await?;

    Ok(role)
})
.await?;
```

<a id="polymorphic-relationships" name="polymorphic-relationships"></a>
## 多态关联

有时，一个模型可以关联到多种父级类型，例如用户可以同时对博客文章和视频发表评论。多态关联无需创建多个独立的 `comments` 表，而是将所有评论存储在同一张表中，并记录每个父级的类型和主键。

`comments` 表保存了父级的类型字段和主键字段。表结构构建器的 `morphs` 辅助方法会同时添加这两个字段并为这对字段创建索引：

```rust
tx.schema()
    .create("comments", |table| {
        table.id();
        table.text("body");
        table.morphs("commentable");
        table.timestamps();
    })
    .await?;
```

`morphs("commentable")` 会添加一个字符串类型的 `commentable_type` 字段和一个大整数类型的 `commentable_id` 字段。当父级使用 UUID 或 ULID 主键时，请使用 `uuid_morphs` 或 `ulid_morphs`；当父级为可选项时，请使用对应的 `nullable_` 变体方法。

<a id="declaring-polymorphic-relationships" name="declaring-polymorphic-relationships"></a>
### 声明多态关联

首先，在标记了 `#[morph]` 的枚举中列出评论可以关联的所有父级模型，其中每个变体持有一个模型：

```rust
// src/models/comment.rs
use laravel::model::{MorphTo, MorphType, model, morph};
use laravel::time::Timestamp;

use crate::models::{Post, Video};

#[morph]
pub enum Commentable {
    Post(Post),
    Video(Video),
}

#[model]
pub struct Comment {
    pub id: i64,
    pub body: String,
    pub commentable_type: MorphType<Commentable>,
    pub commentable_id: i64,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,

    #[morph_to]
    pub commentable: MorphTo<Commentable>,
}
```

`#[morph_to]` 字段会读取以其命名的两个字段（`commentable_type` 和 `commentable_id`）。如果父级是可选的，请将这两个字段以及关联类型（`MorphTo<Option<Commentable>>`）都包裹在 `Option` 中。

类型字段存储每个模型的多态名称，默认为结构体的蛇形命名（`Post` 对应 `post`，`BlogPost` 对应 `blog_post`）。如需自定义存储的名称（例如为了保留数据库中的现有值），请使用 `#[model(morph = "..")]` 标注该模型：

```rust
#[model(morph = "clip")]
pub struct Video {
    // ...
}
```

`#[morph]` 枚举定义了允许的完整父级集合：`MorphType<Commentable>` 仅解码并写入该枚举中列出的名称（`post` 和 `clip`），且枚举中的所有模型必须共享相同的主键类型并具有互不相同的多态名称。如果你之后重命名了某个模型结构体，请使用 `#[model(morph = "..")]` 保留其原有的数据库标识符。

接下来，在每个父级模型上声明反向关联，将 `#[morph_many]` 或 `#[morph_one]` 指向子模型的 `#[morph_to]` 描述符（拼写错误或未列出的父级会在编译期报错）：

```rust
// src/models/post.rs
use laravel::model::{MorphMany, MorphOne, model};

use crate::models::{Comment, Image};

#[model]
pub struct Post {
    pub id: i64,
    pub title: String,

    #[morph_many(Comment::commentable)]
    pub comments: MorphMany<Comment>,
    #[morph_one(Image::imageable)]
    pub image: MorphOne<Option<Image>>,
}
```

`#[morph_many]` 和 `#[morph_one]` 与 `#[has_many]` 和 `#[has_one]` 相对应，它们会自动按父级的多态类型进行过滤，因此视频的评论绝不会出现在具有相同 ID 的文章下：

```rust
let post = Post::query()
    .with((Post::comments, Post::image))
    .find_or_fail(id)
    .await?;

let recent = post
    .comments()
    .order_by(Comment::created_at.desc())
    .limit(10)
    .get()
    .await?;
```

如果父级主键使用了非默认的字段名，请传入 `local_key`：

```rust
#[morph_many(Comment::commentable, local_key = "uuid")]
pub comments: MorphMany<Comment>,
```

在 `#[morph_one]` 上，你也可以使用 [`latest_of_many`](#has-one-of-many) 以及其他 `of_many` 选项来挑选单条代表记录：

```rust
#[morph_one(Image::imageable, latest_of_many)]
pub latest_image: MorphOne<Option<Image>>,
```

<a id="loading-polymorphic-relationships" name="loading-polymorphic-relationships"></a>
### 加载多态关联

像加载 `#[belongs_to]` 那样，使用 `with` 加载 `#[morph_to]` 关联。已加载的字段会解引用为多态枚举，因此你可以对其使用 `match` 来处理每种父级类型：

```rust
use crate::models::{Comment, Commentable};

pub async fn index() -> laravel::Result<Page> {
    let comments = Comment::query()
        .with(Comment::commentable)
        .order_by(Comment::created_at.desc())
        .limit(50)
        .get()
        .await?;

    for comment in &comments {
        let title = match &*comment.commentable {
            Commentable::Post(post) => post.title.as_str(),
            Commentable::Video(video) => video.name.as_str(),
        };
    }

    Ok(inertia::render("Comments/Index", props! { comments }))
}
```

如果评论指向了已删除的父级，加载非可选的 `MorphTo<Commentable>` 会失败；若可能存在孤立记录，请使用 `MorphTo<Option<Commentable>>`。

要预加载针对每个父级变体的嵌套关联，可为每个目标模型链式调用 `morph_with`（属于该多态枚举之外模型的关联将无法通过编译）。下面的示例加载每条评论及其父级，同时为文章预加载 `user` 关联，并为视频预加载 `channel` 和 `tags` 关联：

```rust
let comments = Comment::query()
    .with(
        Comment::commentable
            .morph_with(Post::user)
            .morph_with((Video::channel, Video::tags)),
    )
    .get()
    .await?;
```

你也可以使用 `query::<T>` 为特定的父级类型自定义查询：

```rust
let comments = Comment::query()
    .with(
        Comment::commentable.query::<Post>(|posts| {
            posts.with(Post::user).with_count(Post::comments)
        }),
    )
    .get()
    .await?;
```

在将关联预加载到已检索的模型上时，`load` 和 `load_missing` 接受相同的描述符，而 `comment.commentable().first()` 则按需获取单条评论的父级：

```rust
// Eager-load missing parents (and each post's author) onto an existing collection...
comments
    .load_missing(Comment::commentable.morph_with(Post::user))
    .await?;

// Fetch a single comment's parent on demand...
match comment.commentable().first().await? {
    Some(Commentable::Post(post)) => {
        // ...
    }
    Some(Commentable::Video(video)) => {
        // ...
    }
    None => {
        // The parent was deleted or the morph columns are null...
    }
}
```

由于 `#[morph_to]` 指向单条记录，将其传给 `with_count` 会导致编译失败；请改用 `has`。

<a id="filtering-polymorphic-relationships" name="filtering-polymorphic-relationships"></a>
### 按关联指向的模型进行过滤

`has(Comment::commentable)` 匹配父级存在的评论，而 `doesnt_have` 匹配父级缺失的评论。要按特定父级类型的字段进行过滤，请使用 `of::<Post>()` 缩小关联范围。`has_where` 和 `doesnt_have_where` 都会将查询限制为属于该父级类型的评论（视频上的评论将被排除）：

```rust
// Comments on posts whose title mentions Rust...
let about_rust = Comment::query()
    .has_where(Comment::commentable.of::<Post>(), Post::title.contains("Rust"))
    .get()
    .await?;

// Comments on posts whose title does not mention Rust...
let other_posts = Comment::query()
    .doesnt_have_where(Comment::commentable.of::<Post>(), Post::title.contains("Rust"))
    .get()
    .await?;
```

要在一次查询中跨多种父级类型进行匹配，可使用 `|` 组合多个 `exists_where` 条件。下面的示例检索属于标题包含 `"Rust"` 的文章或名称包含 `"Rust"` 的视频的所有评论：

```rust
let about_rust = Comment::query()
    .filter(
        Comment::commentable.of::<Post>().exists_where(Post::title.contains("Rust"))
            | Comment::commentable.of::<Video>().exists_where(Video::name.contains("Rust")),
    )
    .get()
    .await?;
```

要过滤属于特定模型实例的评论，请使用 `is(&post)`。它会同时匹配 `commentable_type` 和 `commentable_id`，防止与具有相同 ID 的视频发生冲突：

```rust
let comments = Comment::query().filter(Comment::commentable.is(&post)).get().await?;
```

从父级一侧调用 `post.comments()` 会查询相同的行。

如果不需要模型实例，仅按父级类型进行过滤，可将类型字段与 `MorphType::of` 进行比较：

```rust
// Comments belonging to videos...
let video_comments = Comment::query()
    .filter(Comment::commentable_type.eq(MorphType::of::<Video>()))
    .get()
    .await?;

// Comments belonging to any parent type except posts...
let non_post_comments = Comment::query()
    .filter(Comment::commentable_type.ne(MorphType::of::<Post>()))
    .get()
    .await?;
```

<a id="writing-polymorphic-relationships" name="writing-polymorphic-relationships"></a>
### 写入多态关联

通过父级的关联创建评论会自动填充类型和 ID 两个字段：

```rust
use laravel::model::create;

let comment = create!(post.comments() { body: "Great post!" }).await?;
```

你也可以在 `create!` 或 `update!` 中，直接将多态枚举中的任意模型赋值给 `#[morph_to]` 字段：

```rust
use laravel::model::{create, update};

let mut comment = create!(Comment { body: "Great video!", commentable: &video }).await?;

update!(comment { commentable: &post }).await?;
```

Laravel 会立即用所赋值的模型填充 `comment.commentable`，因此读取它不需要额外的查询。

嵌套创建的工作方式与 `#[has_many]` 相同：在创建文章时内联创建评论，既会填充 `post.comments`，也会填充每条评论的 `commentable` 字段：

```rust
let post = create!(Post {
    title: "Hello",
    user: &user,
    comments: [Comment { body: "First!" }, Comment { body: "Second!" }],
})
.await?;
```

每条评论的 `commentable` 字段中的 `Post` 不会携带自身已加载的关联，因此其中的 `post.comments` 处于未加载状态。[工厂的 `has` 调用](/rust/docs/0.x/factories#has-one-and-has-many)同样会填充 `commentable`，而 `post.comments().create()` 在你加载 `Comment::commentable` 之前仅返回评论本身的字段。

你还可以向 `#[morph_to]` 字段传入 `create!` 构建器或[工厂](/rust/docs/0.x/factories#parents-in-a-definition)，这会在同一事务中先插入父级：

```rust
// Insert a new video and comment together in one transaction...
let comment = create!(Comment {
    body: "First!",
    commentable: create!(Video { name: "Premiere" }),
})
.await?;

// Or default a comment factory's parent to a new post...
#[factory(Comment)]
pub struct CommentFactory;

impl CommentFactory {
    fn definition(fake: &mut Faker) -> impl IntoCreate<Comment> {
        create!(Comment {
            body: fake.sentence(),
            commentable: Post::factory(),
        })
    }
}
```

<a id="many-to-many-polymorphic-relationships" name="many-to-many-polymorphic-relationships"></a>
### 多对多多态关联

标签是多对多多态关联的经典示例：文章和视频可以共享标签，而每个标签也可以应用到多篇文章和多个视频上。只需一张 `taggables` 关联表即可存储所有关联关系，它使用 `morphs("taggable")` 创建两个多态字段（`taggable_type` 和 `taggable_id`）以及 `tag_id`：

```rust
tx.schema()
    .create("taggables", |table| {
        table.foreign_id("tag_id");
        table.morphs("taggable");
        table.timestamps();
    })
    .await?;
```

由于关联表没有独立的模型可用于 `#[morph_to]`，其[关联行](#defining-join-row-models)持有一个 `MorphKey<Taggable>` 字段，用于将 `taggable_type` 和 `taggable_id` 字段打包为单个 `(type, id)` 对：

```rust
// src/models/tag.rs
use laravel::model::{MorphKey, MorphedByMany, join_row, model, morph};
use laravel::time::Timestamp;

use crate::models::{Post, Video};

#[morph]
pub enum Taggable {
    Post(Post),
    Video(Video),
}

#[join_row(table = "taggables")]
pub struct Tagging {
    pub taggable: MorphKey<Taggable>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}

#[model]
pub struct Tag {
    pub id: i64,
    pub name: String,

    #[morphed_by_many(Tagging::taggable)]
    pub posts: MorphedByMany<Post>,
    #[morphed_by_many(Tagging::taggable)]
    pub videos: MorphedByMany<Video>,
}
```

在每个可打标签的模型上，声明指向同一个 `MorphKey` 字段的 `#[morph_to_many]`：

```rust
// src/models/post.rs
use laravel::model::{MorphToMany, model};

use crate::models::{Tag, Tagging};

#[model]
pub struct Post {
    pub id: i64,
    pub title: String,

    #[morph_to_many(Tagging::taggable)]
    pub tags: MorphToMany<Tag, Tagging>,
}
```

该关联会从 `Tagging` 继承关联表名，并默认关联键字段为 `tag_id`（可通过 `#[morph_to_many]` 上的 `related_join_key` 或 `#[morphed_by_many]` 上的 `foreign_join_key` 进行覆盖）。在 `Tag` 上，为每种可打标签的模型类型各声明一个 `#[morphed_by_many]` 字段。

多对多多态关联支持与 [`#[belongs_to_many]`](#belongs-to-many) 相同的查询和写入方法，并自动按 `taggable_type` 限定每次查询和写入的作用域，因此同步视频的标签绝不会影响到文章的标签：

```rust
use laravel::model::create;

post.tags().sync([rust.id, laravel.id]).await?;
video.tags().attach(&rust).await?;

let tag = create!(post.tags() { name: "Tutorial" }).await?;
```

由于 `Post::tags` 在其字段类型中包含了 `Tagging`（`MorphToMany<Tag, Tagging>`），每个已加载的标签都会在 `.join` 上暴露其关联表行，你可以通过它读取时间戳、任意额外的关联字段，或通过 `morph()` 和 `key()` 读取多态对：

```rust
let post = Post::query().with(Post::tags).find_or_fail(1).await?;

for tag in &post.tags {
    let name = &tag.name;
    let tagged_at = tag.join.created_at;
    let morph = tag.join.taggable.morph(); // MorphType<Taggable> ("post")
    let id = tag.join.taggable.key();      // &i64 (1)
}
```

如果在遍历标签时无需读取关联表字段，你可以从字段类型中省略 `Tagging`，直接写作 `MorphToMany<Tag>`（或在 `Tag` 上写作 `MorphedByMany<Post>`）：

```rust
#[model]
pub struct Video {
    pub id: i64,
    pub name: String,

    #[morph_to_many(Tagging::taggable)]
    pub tags: MorphToMany<Tag>,
}
```

使用 `MorphToMany<Tag>` 时，遍历 `&video.tags` 会产出不带 `.join` 的普通 `Tag` 模型。由于 `#[morph_to_many(Tagging::taggable)]` 属性仍然指向 `Tagging`，Laravel 会继续自动填充关联表时间戳，并且在写入额外字段时仍接受 [`joined!`](#writing-join-row-columns) 值。
<a id="serializing-relationships" name="serializing-relationships"></a>
## 序列化关联

当模型被序列化为 JSON 时（例如在 `Json` 响应或 Inertia props 中），已加载的关联会以其字段名显示，而未加载的关联会被自动省略，从而确保响应仅包含你显式加载的数据：

```rust
use laravel::prelude::*;

use crate::models::User;

pub async fn show(mut user: User) -> laravel::Result<Json<User>> {
    user.load(User::posts).await?;

    Ok(Json(user))
}
```

该处理器会返回一个包含用户及其已加载的 `posts` 数组的 JSON 响应：

```json
{
    "id": 1,
    "name": "Taylor",
    "posts": [
        {
            "id": 1,
            "user_id": 1,
            "title": "Hello"
        }
    ]
}
```

关联模型遵循与顶层模型相同的[序列化规则](/rust/docs/0.x/models#serializing-models)，因此关联模型上任何标记为 `#[serde(skip)]` 或 `#[serde(skip_serializing)]` 的字段也会在响应中被省略。如果模型指定了 `#[serde(rename_all = "camelCase")]`，关联与聚合键名也会遵循相同的命名规则（例如 `blogPosts`、`blogPostsCount` 和 `blogPostsSumVotes`）。

#### 序列化聚合

已加载的关联聚合会与模型的字段一起显示，并带有 `_count`、`_exists`、`_sum_<column>` 和 `_max_<column>` 等后缀（例如 `posts_count`、`posts_sum_votes` 和 `posts_max_published_at`）：

```rust
let user = User::query()
    .with_count(User::posts)
    .find_or_fail(1)
    .await?;
```

```json
{
    "id": 1,
    "name": "Taylor",
    "posts_count": 1
}
```

#### 省略已加载的关联

若要在不包含任何已加载关联或聚合的情况下序列化模型，可以调用 `without_relations()`，它会返回一个仅包含模型自身字段的副本：

```rust
Ok(Json(user.without_relations()))
```

```json
{
    "id": 1,
    "name": "Taylor"
}
```

#### 序列化连接行

当关联包含[连接行](#defining-join-row-models)时，每个关联模型在序列化时都会将其连接属性嵌套在 `join` 键下：

```json
{
    "id": 1,
    "name": "Taylor",
    "roles": [
        {
            "id": 2,
            "name": "admin",
            "join": {
                "level": "owner",
                "expires_at": null,
                "created_at": "2026-11-10T09:00:00Z",
                "updated_at": "2026-11-10T09:00:00Z"
            }
        }
    ]
}
```

#### 序列化多态关联

已加载的 `#[morph_to]` 关联会直接序列化为其底层模型，而不附带枚举包装标签；类型字段（`commentable_type`）用于指明该嵌套对象所代表的模型：

```rust
use laravel::prelude::*;

use crate::models::Comment;

pub async fn show(mut comment: Comment) -> laravel::Result<Json<Comment>> {
    comment.load(Comment::commentable).await?;

    Ok(Json(comment))
}
```

对于属于某个 `Video` 的评论，该处理器会返回：

```json
{
    "id": 4,
    "body": "Great video!",
    "commentable_type": "video",
    "commentable_id": 1,
    "commentable": {
        "id": 1,
        "name": "Intro"
    }
}
```

对于包含连接行的多态多对多关联（例如 `MorphToMany<Tag, Tagging>`），连接行的 `MorphKey` 字段会被序列化为包含 `type` 和 `id` 的对象：

```rust
pub async fn show(mut post: Post) -> laravel::Result<Json<Post>> {
    post.load(Post::tags).await?;

    Ok(Json(post))
}
```

```json
{
    "id": 1,
    "title": "Hello",
    "tags": [
        {
            "id": 1,
            "name": "Rust",
            "join": {
                "taggable": {
                    "type": "post",
                    "id": 1
                },
                "created_at": "2026-11-10T09:00:00Z",
                "updated_at": "2026-11-10T09:00:00Z"
            }
        }
    ]
}
```
