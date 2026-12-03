# 数据库：模型工厂

- [简介](#introduction)
- [定义工厂](#defining-factories)
    - [工厂的存放位置](#where-factories-live)
    - [在定义中指定父模型](#parents-in-a-definition)
    - [工厂状态](#factory-states)
- [使用工厂创建模型](#creating-models-with-factories)
    - [覆盖字段值](#overriding-columns)
    - [序列](#sequences)
- [工厂关联关系](#factory-relationships)
    - [一对一与一对多](#has-one-and-has-many)
    - [反向归属（Belongs to）](#belongs-to)
    - [多对多（Belongs to many）](#belongs-to-many)
    - [复用模型](#recycling-models)
- [创建后回调](#after-creating-callbacks)
- [批量插入多行数据](#inserting-many-rows)
- [伪造数据](#fake-data)
    - [唯一值](#unique-values)
    - [密码](#passwords)
    - [可重复的值](#repeatable-values)
- [在测试中使用工厂](#testing-with-factories)

<a id="introduction" name="introduction"></a>
## 简介

在测试应用程序或填充数据库时，你通常需要一些真实感的数据记录，例如用于授权测试的用户与文章，或用于本地演示的五十个用户。如果在每个测试中都把所有必填字段写全，不仅会带来大量样板代码，还会在新增必填字段时导致不相关的测试失败。

模型工厂为每个模型定义了合理的默认值，使你的测试和数据填充器只需指定它们关心的字段：

```rust
let user = User::factory().create().await?;

let posts = Post::factory()
    .count(3)
    .for_(Post::user, &user)
    .create()
    .await?;
```

新创建的应用程序在 `User` 模型定义的正下方已包含一个工厂：

```rust
// src/models/user.rs
use laravel::auth::{Authenticatable, RememberToken};
use laravel::hash::PasswordHash;
use laravel::model::{Faker, IntoCreate, create, factory, model};
use laravel::time::Timestamp;

#[model]
#[derive(Authenticatable)]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    pub email_verified_at: Option<Timestamp>,
    #[serde(skip)]
    pub password: PasswordHash,
    #[serde(skip)]
    pub remember_token: Option<RememberToken>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}

#[factory(User)]
pub struct UserFactory;

impl UserFactory {
    fn definition(fake: &mut Faker) -> impl IntoCreate<User> {
        create!(User {
            name: fake.name(),
            email: fake.unique().email(),
            email_verified_at: laravel::now(),
            password: "password",
        })
    }

    pub fn unverified(self) -> Self {
        self.state(|user, _| user.email_verified_at(None::<Timestamp>))
    }
}
```

工厂是一个带有 `#[factory(User)]` 注解的单元结构体，它会在模型上生成 `User::factory()` 方法。其 `definition` 方法接收一个用于生成[伪造数据](#fake-data)的 `Faker` 实例，并将默认属性作为 [`create!`](/rust/docs/0.x/models#creating-models) 表达式返回。工厂上的其他方法则用于定义可复用的[状态](#factory-states)。

由于 `User::factory().create()` 生成的创建构造器与 `create!(User { .. })` 相同，模型钩子、事件以及[嵌套创建](/rust/docs/0.x/models#creating-related-models-together)都会自动执行。每次 `create()` 调用都在单个事务中执行，因此父记录与子记录会一同提交或一同回滚。

<a id="defining-factories" name="defining-factories"></a>
## 定义工厂

<a id="where-factories-live" name="where-factories-live"></a>
### 工厂的存放位置

将每个模型的工厂直接定义在其模型结构体的下方（就像 `User` 那样），并在 `src/models/mod.rs` 中重新导出：

```rust
// src/models/mod.rs
mod post;
mod user;

pub use post::{Post, PostFactory};
pub use user::{User, UserFactory};
```

将工厂放在模型旁边意味着当你新增一个必填字段时，指向该工厂的编译器错误就会直接出现在同一个文件中。

使用 `User::factory()` 的调用方只需导入 `User`；而导出 `UserFactory` 则允许辅助函数和数据填充器直接引用该工厂类型。

<a id="parents-in-a-definition" name="parents-in-a-definition"></a>
### 在定义中指定父模型

与任何 `create!` 调用一样，工厂定义必须提供所有没有数据库默认值的必填字段，从而在编译期保证工厂与数据库表结构保持同步。对于 `#[belongs_to]` 关联关系，你可以指定另一个工厂，使每篇创建的文章自动拥有自己的作者：

```rust
// src/models/post.rs
use laravel::model::{Faker, IntoCreate, create, factory};

use crate::models::User;

#[factory(Post)]
pub struct PostFactory;

impl PostFactory {
    fn definition(fake: &mut Faker) -> impl IntoCreate<Post> {
        create!(Post {
            user: User::factory(),
            title: fake.sentence(),
            body: fake.paragraph(),
        })
    }
}
```

父用户会在同一事务中随文章一同插入。每当调用方通过覆盖、[`for_`](#belongs-to) 或 [`has`](#has-one-and-has-many) 传入已存在的用户时，Laravel 会完全跳过定义中的 `User::factory()`。

[`#[morph_to]`](/rust/docs/0.x/model-relationships#polymorphic-relationships) 关联关系同样接受工厂，因此评论的定义可以设置 `commentable: Post::factory()`，而像 `create!(Comment::factory() { commentable: &video })` 这样的覆盖则会将评论关联到视频上。

<a id="factory-states" name="factory-states"></a>
### 工厂状态

工厂状态允许你为模型的默认属性定义可复用的修改，例如已发布的文章或被暂停的用户。将每个状态编写为一个返回 `Self` 的方法，并在其中调用 `self.state(...)`，传入一个接收创建构造器和 `Faker` 的闭包：

```rust
// src/models/post.rs
use laravel::time::ToSpan;

impl PostFactory {
    pub fn published(self) -> Self {
        self.state(|post, _| post.published_at(laravel::now()))
    }

    pub fn scheduled(self) -> Self {
        self.state(|post, fake| post.published_at(fake.future(1.week())))
    }
}
```

状态会在 `definition` 之后按照链式调用的顺序依次执行，后调用的状态会覆盖先调用的状态对同一字段的设置。由于闭包会为每一行创建的数据执行一次，因此请按值捕获所有状态参数，并通过引用传递给字段设置器：

```rust
impl PostFactory {
    pub fn titled(self, title: impl Into<String>) -> Self {
        let title = title.into();
        self.state(move |post, _| post.title(&title))
    }
}
```

如果要在测试中进行一次性的微调，可以内联调用 `state`：

```rust
let post = Post::factory()
    .state(|post, _| post.title("Draft"))
    .create()
    .await?;
```

<a id="creating-models-with-factories" name="creating-models-with-factories"></a>
## 使用工厂创建模型

调用 `create()` 并对其执行 `await` 即可插入并返回一个模型；或者在 `create()` 之前链式调用 `count(n)`，以插入多条记录并返回一个 `Vec`：

```rust
use app::models::User;

let user = User::factory().create().await?;

let users = User::factory()
    .unverified()
    .count(3)
    .create()
    .await?;
```

请始终在 `count` 之前调用自定义的工厂状态方法。调用 `count` 会将构造器转换为 `Many<User>`，它支持 `state`、`sequence` 和关联关系辅助方法，但不支持定义在 `UserFactory` 上的自定义方法（因此 `User::factory().count(3).unverified()` 无法通过编译）。

每条创建的记录都会触发模型钩子和 `Created` 事件。如果要在创建模型时抑制事件触发，请链式调用 `quietly()`：

```rust
let users = User::factory().count(50).create().quietly().await?;
```

> [!NOTE]
> 在[数据库填充器](/rust/docs/0.x/seeding#muting-model-events)中运行工厂时，你可以使用 `#[seeder(without_events)]` 为整个填充器静默模型事件，而不必在每次调用时都链式调用 `quietly()`。

<a id="overriding-columns" name="overriding-columns"></a>
### 覆盖字段值

要在创建记录时覆盖特定属性，请将工厂传递给 `create!`。字段名和值类型仍然会在编译期进行检查：

```rust
use laravel::model::create;

let taylor = create!(User::factory() {
    name: "Taylor",
    email: "taylor@laravel.com",
})
.await?;
```

你也可以直接在 `create()` 之后链式调用字段设置器，这与工厂状态配合使用非常自然：

```rust
let abigail = User::factory()
    .unverified()
    .create()
    .name("Abigail")
    .await?;
```

你可以将属性覆盖与 [`has`](#has-one-and-has-many) 结合使用，以便同时创建关联模型：

```rust
let user = create!(User::factory() { name: "Taylor" })
    .has(User::posts, Post::factory().count(3))
    .await?;
```

要使用不同的覆盖值创建多条记录，请向 `create!` 传入一个列表：

```rust
let users = create!([
    User::factory() { name: "Taylor" },
    User::factory() { name: "Abigail" },
])
.await?;
```

<a id="sequences" name="sequences"></a>
### 序列

当某个属性需要在生成的多条记录之间变化时，可以使用 `sequence`。该闭包接收创建构造器、`Faker` 以及从零开始的行索引。例如，下面会创建十个用户，其中每隔一个用户为已验证状态：

```rust
let users = User::factory()
    .count(10)
    .sequence(|user, _, index| {
        user.email_verified_at((index % 2 == 0).then(laravel::now))
    })
    .create()
    .await?;
```

<a id="factory-relationships" name="factory-relationships"></a>
## 工厂关联关系

<a id="has-one-and-has-many" name="has-one-and-has-many"></a>
### 一对一与一对多

使用 `has` 可以通过 `#[has_one]` 或 `#[has_many]` 关联关系为每个父记录创建关联的子模型：

```rust
let user = User::factory()
    .has(User::posts, Post::factory().published().count(3))
    .create()
    .await?;

assert_eq!(user.posts.len(), 3);
```

Laravel 会自动将每个子模型的外键设为新父模型的 ID，并在返回的模型上填充关联关系，因此 `user.posts` 会持有这三篇文章，每篇文章的 `user` 也会持有该新用户，无需额外查询。通过 `#[morph_one]` 或 `#[morph_many]` 创建的子模型同样会自动填充它们的 `#[morph_to]` 字段。你可以嵌套调用 `has` 并将其与 `count` 结合，以构建多层树状结构：

```rust
let users = User::factory()
    .count(5)
    .has(
        User::posts,
        Post::factory()
            .count(3)
            .has(Post::comments, Comment::factory().count(2)),
    )
    .create()
    .await?;
```

这会在单个事务中创建 5 个用户、15 篇文章和 30 条评论。如果传入了错误模型类型的工厂（例如 `has(User::posts, Comment::factory())`），将无法通过编译。

由于 [`#[has_one]`](/rust/docs/0.x/model-relationships#has-one-and-has-many) 关联关系仅持有单条记录（例如 `profile: HasOne<Option<Profile>>`），请传入单个工厂而不要使用 `count`：

```rust
let user = User::factory()
    .has(User::profile, Profile::factory())
    .create()
    .await?;
```

<a id="belongs-to" name="belongs-to"></a>
### 反向归属（Belongs to）

使用 `for_` 可以通过 `#[belongs_to]` 关联关系将创建的模型关联到一个共享的父模型。它既接受已存在的模型，也接受另一个工厂：

```rust
let user = User::factory().create().await?;

let posts = Post::factory()
    .count(3)
    .for_(Post::user, &user)
    .create()
    .await?;

let posts = Post::factory()
    .count(3)
    .for_(Post::user, User::factory().unverified())
    .create()
    .await?;
```

第一次调用会将全部三篇文章关联到 `user`。第二次调用则会创建一个未验证的用户，并将全部三篇文章分配给该用户。在这两种情况下，定义中默认的 `user: User::factory()` 都会被跳过，因此不会创建额外的用户。

`for_` 也支持 [`#[morph_to]`](/rust/docs/0.x/model-relationships#polymorphic-relationships) 关联关系，可使用多态枚举中列出的任意目标模型或工厂：

```rust
let comments = Comment::factory()
    .count(3)
    .for_(Comment::commentable, &video)
    .create()
    .await?;

let comments = Comment::factory()
    .count(3)
    .for_(Comment::commentable, Post::factory())
    .create()
    .await?;
```

第一个参数必须是模型上的 `#[belongs_to]` 或 `#[morph_to]` 关联描述符（例如 `Post::user`），如果传入 `create!` 表达式而不是模型或工厂，将无法通过编译。如果一个模型对同一个目标类型有多个关联关系（例如分类的 `parent` 和 `children`），传入错误的方向（`Category::children`）会发生 panic，并给出指向修复方式的提示信息。

<a id="belongs-to-many" name="belongs-to-many"></a>
### 多对多（Belongs to many）

在 `#[belongs_to_many]` 关联关系上调用 `has` 时，它既可以创建新的关联模型并通过中间表进行关联，也可以关联已存在的模型：

```rust
let post = Post::factory()
    .has(Post::tags, Tag::factory().count(3))
    .create()
    .await?;

let tags = Tag::factory().count(3).create().await?;

let posts = Post::factory()
    .count(5)
    .has(Post::tags, &tags)
    .create()
    .await?;
```

第二次调用会将相同的三个标签关联到五篇文章中的每一篇，且每篇返回文章的 `post.tags` 都会被填充。与 [`attach`](/rust/docs/0.x/model-relationships#attaching-and-syncing-join-rows) 一样，`has` 支持按值或按引用传入单个模型、数组、`Vec` 或切片。要填充中间表上的额外字段，请传入包含关联模型和 [`db::values!`](/rust/docs/0.x/queries#inserts) 的元组：

```rust
use laravel::db;

let post = Post::factory()
    .has(Post::tags, (Tag::factory().count(2), db::values! { pinned: true }))
    .create()
    .await?;
```

如果中间表字段取决于每个关联模型的位置，可以改为传入一个接收从零开始索引的闭包：

```rust
let post = Post::factory()
    .has(
        Post::tags,
        (&tags, |index: usize| db::values! { pinned: index == 0 }),
    )
    .create()
    .await?;
```

对于使用[类型化中间行](/rust/docs/0.x/model-relationships#defining-join-row-models)（例如 `BelongsToMany<Role, Membership>`）声明的关联关系，请使用 `joined!` 传入中间表属性：

```rust
use laravel::model::joined;

let user = User::factory()
    .has(
        User::roles,
        (Role::factory(), joined!(Membership { level: "owner" })),
    )
    .create()
    .await?;
```

由于工厂在插入类型化中间行后不会重新查询它们，请在读取中间行字段之前调用 `load(User::roles)`。

`has` 同样适用于 [`#[morph_to_many]` 和 `#[morphed_by_many]`](/rust/docs/0.x/model-relationships#many-to-many-polymorphic-relationships) 关联关系，并会为每个中间行填充类型字段。使用中间行声明的关联关系（例如 `MorphToMany<Tag, Tagging>`）不会自动填充创建出来的标签，因此在读取它们之前请调用 `load(Post::tags)`。

<a id="recycling-models" name="recycling-models"></a>
### 复用模型

当一条评论同时引用了一篇文章和一个用户，而文章本身也引用了一个用户时，`Comment::factory().create()` 通常会创建两个不同的用户。`recycle` 会在创建树中的每一个工厂（包括嵌套的父模型和子模型）中复用已存在的模型，凡是原本会创建该模型类型的地方都会改为复用它：

```rust
let user = User::factory().create().await?;

let comments = Comment::factory()
    .count(3)
    .recycle(&user)
    .create()
    .await?;
```

现在每条评论和每篇文章都会关联到同一个 `user`。`recycle` 也会作用于传递给 `for_` 的工厂，因此 `Comment::factory().for_(Comment::post, Post::factory()).recycle(&user)` 会为 `user` 创建一篇文章。你也可以传入一个切片（例如 `&users`），以便为每个父模型随机挑选一个模型。

你也可以在 `create!` 覆盖中调用 `recycle`：

```rust
let comment = create!(Comment::factory() { body: "Thanks!" })
    .recycle(&user)
    .await?;
```

<a id="after-creating-callbacks" name="after-creating-callbacks"></a>
## 创建后回调

当创建一行数据除了字段和直接关联关系之外还需要额外操作时，可以使用 `after_creating`，在工厂的事务内部对每个创建出来的模型运行一个异步闭包。例如，下面的 `admin` 状态会查找或创建一个共享的 `"admin"` 角色，并将其关联到每个通过 `User::factory().admin()` 创建的用户：

```rust
// src/models/user.rs
use crate::models::Role;

impl UserFactory {
    pub fn admin(self) -> Self {
        self.after_creating(|user| async move {
            let role = Role::first_or_create(
                Role::name.eq("admin"),
                create!(Role { name: "admin" }),
            )
            .await?;

            user.roles().attach(&role).await?;

            Ok(())
        })
    }
}
```

该闭包会接收到已加载好由工厂创建的任何关联关系的模型。如果回调返回错误，整个事务将回滚，并将该错误返回给调用方。

<a id="inserting-many-rows" name="inserting-many-rows"></a>
## 批量插入多行数据

当你需要填充数千行数据且不需要将其作为填充后的模型返回时，可以调用 `insert()` 而不是 `create()`。它会使用批量多行 `INSERT` 语句写入数据并返回 `()`：

```rust
let users = User::factory().count(10).create().await?;
let posts = Post::factory().count(50).recycle(&users).create().await?;

Comment::factory()
    .count(10_000)
    .recycle(&users)
    .recycle(&posts)
    .insert()
    .await?;
```

`insert` 会自动设置时间戳，但会跳过模型钩子、事件以及 `after_creating` 回调。由于它无法创建嵌套的父行数据，请通过 `recycle`、`for_` 或在状态中显式指定外键来提供已存在的父模型；否则该调用会在执行前返回错误。

<a id="fake-data" name="fake-data"></a>
## 伪造数据

工厂定义、状态以及序列都会接收一个 `Faker` 实例，它在每次运行时都会生成逼真的随机值：

| 方法 | 返回值 |
| --- | --- |
| `name()`, `first_name()`, `last_name()`, `user_name()` | 人名，或人名的一部分 |
| `email()` | 位于 `example.com`、`example.org` 或 `example.net` 下的无法接收邮件的地址 |
| `word()`, `words(5)`, `slug()`, `sentence()`, `paragraph()`, `paragraphs(3)` | Lorem ipsum 文本及连字符分隔的 slug |
| `number(1..=100)`, `decimal(1..=999, 2)`, `float(0.0..=5.0)` | 范围内的整数、`Decimal` 或 `f64` |
| `boolean(25)` | 有 25% 的概率返回 `true` |
| `pick(&["draft", "review", "live"])` | 列表中的某一项 |
| `past(30.days())`, `future(1.week())`, `between(start, end)` | 某个时间之前、之后或两个时间之间的 `Timestamp` |
| `past_date(30.days())`, `future_date(1.year())`, `date_between(start, end)` | 某个日历日期之前、之后或两个日历日期之间的 `Date` |
| `company()`, `street_address()`, `city()`, `state()`, `postal_code()`, `country()`, `country_code()`, `phone_number()` | 通讯录地址簿数据 |
| `url()`, `ipv4()`, `ipv6()` | 专为示例和文档保留的网址与网络地址 |
| `uuid()`, `ulid()`, `alphanumeric(10)` | 标识符 |

<a id="unique-values" name="unique-values"></a>
### 唯一值

对于带有唯一索引的字段（例如 `email`），可以在 `Faker` 上链式调用 `unique()`，使生成的值在当前运行的应用程序中不会重复：

```rust
create!(User {
    name: fake.name(),
    email: fake.unique().email(),
    password: "password",
})
```

当生成的值连续多次重复时，`unique()` 会附加一个数字后缀（例如 `ayla.hirthe.2@example.net`），因此永远不会耗尽。`unique().number(..)` 和 `unique().alphanumeric(..)` 无法附加后缀，当其取值范围接近耗尽时会发生 panic。请注意，`unique()` 仅跟踪内存中生成的值，而不会检查数据库表中已存在的行。

<a id="passwords" name="passwords"></a>
### 密码

当工厂将明文字符串赋值给 `PasswordHash` 字段（例如 `password: "password"`）时，Laravel 会按应用程序缓存其 bcrypt 哈希值，因此在创建 1,000 个测试用户时只会计算一次哈希，而不是 1,000 次。在工厂之外调用 `create!` 始终会重新计算新的哈希。

<a id="repeatable-values" name="repeatable-values"></a>
### 可重复的值

当测试因某个伪造值而失败时，你会希望下一次运行也使用相同的伪造值以复现该失败。带有 `#[laravel::test]` 标记的测试会根据测试名称为应用程序的 Faker 设置种子，因此每次运行时测试都会获得相同的伪造值。

如果你希望在测试之外（例如在构建演示数据库的数据填充器中）获得可重复的值，可以使用自定义的种子调用 `Faker::seed`：

```rust
use laravel::model::Faker;

Faker::seed(42);
```
<a id="testing-with-factories" name="testing-with-factories"></a>
## 在测试中使用工厂

在测试中，使用工厂设置数据库状态、发送请求，并通过 [`assert_model_exists`、`assert_model_missing` 及其他数据库断言](/rust/docs/0.x/testing#database-assertions) 来验证结果：

```rust
// tests/posts.rs
use laravel::testing::prelude::*;

use app::models::{Post, User};

#[laravel::test]
async fn users_can_delete_their_posts(app: Application) -> laravel::Result<()> {
    let user = User::factory().create().await?;
    let post = Post::factory().for_(Post::user, &user).create().await?;

    app.delete(&format!("/posts/{}", post.id))
        .acting_as(&user)
        .await
        .assert_redirect();

    app.assert_model_missing(&post).await;

    Ok(())
}
```

由于每次运行测试时生成的模拟值都会变化，请针对测试中显式设置的值进行断言，或从返回的工厂模型中读取这些值（例如 `user.email`）。
