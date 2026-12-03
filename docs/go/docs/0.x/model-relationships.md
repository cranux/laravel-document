# 数据库：模型关联

- [简介](#introduction)
- [声明关联关系](#declaring-relationships)
    - [一对一与一对多](#has-one-and-has-many)
    - [从属关联（Belongs to）](#belongs-to)
    - [多对多（Belongs to many）](#belongs-to-many)
    - [多条记录中的一条（Has one of many）](#has-one-of-many)
    - [远程一对一与远程一对多](#has-many-through)
    - [带过滤条件的关联](#filtered-relationships)
- [查询关联模型](#querying-related-models)
- [按关联模型过滤](#filtering-by-related-models)
    - [按关联模型数量过滤](#filtering-by-the-number-of-related-models)
- [预加载](#eager-loading)
    - [嵌套预加载](#nested-eager-loading)
    - [约束预加载](#constraining-eager-loads)
    - [统计关联模型数量](#counting-related-models)
    - [求和、极值、平均值与存在性检查](#sums-extremes-averages-and-existence)
    - [向已有模型加载关联](#loading-into-models-you-already-have)
    - [读取已加载的关联](#reading-loaded-relationships)
- [创建和更新关联模型](#creating-related-models)
- [附加与同步中间表记录](#attaching-and-syncing-join-rows)
    - [写入中间表列](#writing-join-row-columns)
- [定义中间表模型](#defining-join-row-models)
    - [访问中间表属性](#accessing-join-row-attributes)
    - [直接查询中间表记录](#querying-join-rows-directly)
    - [按中间表列过滤和排序](#filtering-and-ordering-by-join-row-columns)
- [多态关联](#polymorphic-relationships)
    - [声明多态关联](#declaring-polymorphic-relationships)
    - [加载多态关联](#loading-polymorphic-relationships)
    - [按关联所指向的模型过滤](#filtering-polymorphic-relationships)
    - [写入多态关联](#writing-polymorphic-relationships)
    - [多对多多态关联](#many-to-many-polymorphic-relationships)
- [序列化关联](#serializing-relationships)

<a id="introduction" name="introduction"></a>
## 简介

数据库表之间往往互相关联。例如，一篇博客文章属于撰写它的用户，并且一篇文章可能拥有多条评论。关联关系让你只需在[模型](/go/docs/0.x/models)上声明一次这些连接，之后便可以加载关联模型、按关联模型进行过滤以及创建关联模型，而无需自己手写 join 查询。

关联关系是模型中带有 `model` 标签的字段，该标签用于指定关联的类型。例如，下面的 `Post` 属于一个用户，并且拥有多条评论：

```go
// models/post.go
package models

import "time"

type Post struct {
	ID          int64      `json:"id"`
	UserID      int64      `json:"user_id"`
	Title       string     `json:"title"`
	Votes       int64      `json:"votes" db:",default"`
	PublishedAt *time.Time `json:"published_at"`
	CreatedAt   time.Time  `json:"created_at"`
	UpdatedAt   time.Time  `json:"updated_at"`

	User     *User     `json:"user,omitzero" model:"belongs_to"`
	Comments []Comment `json:"comments,omitzero" model:"has_many"`
}
```

```go
// models/comment.go
package models

type Comment struct {
	ID       int64  `json:"id"`
	PostID   int64  `json:"post_id"`
	UserID   int64  `json:"user_id"`
	Body     string `json:"body"`
	Approved bool   `json:"approved" db:",default"`

	User *User `json:"user,omitzero" model:"belongs_to"`
}
```

声明关联关系后，你就可以在查询模型时对其执行[预加载](#eager-loading)。下面的处理器会加载一篇文章及其作者和评论，然后像读取文章自身字段一样读取作者和评论：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Show(r *web.Request) *web.Response {
	post, err := model.Query[models.Post]().
		With("user", "comments").
		FromRoute(r, "post")
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(map[string]any{
		"title":    post.Title,
		"author":   post.User.Name,
		"comments": len(post.Comments),
	})
}
```

读取关联字段绝不会在后台暗自执行数据库查询。你需要通过 `With` 预先加载所需的关联，或使用 `model.Related` 直接查询它们，且每次查询都会接收一个上下文（例如 `r`）。这样一来，你始终能清楚看到代码在何处与数据库交互，对文章列表的循环也绝不会悄悄地为每篇文章各执行一次查询。

<a id="declaring-relationships" name="declaring-relationships"></a>
## 声明关联关系

每种关联关系要么持有单个关联模型，要么持有多个关联模型。例如，一篇文章只有一位作者，但有多条评论，因此其 `User` 字段是一个指针，而 `Comments` 字段是一个切片。要声明关联关系，只需在字段的标签中标明关联类型，并为字段赋予下表所列的类型：

| 标签 | 字段类型 | 持有内容 |
| --- | --- | --- |
| `model:"has_one"` | `*Profile` | 外键指向当前模型的单个模型 |
| `model:"has_many"` | `[]Comment` | 外键指向当前模型的多个模型 |
| `model:"belongs_to"` | `*User` | 当前模型外键所指向的单个模型 |
| `model:"belongs_to_many"` | `[]Tag` | 通过中间表与当前模型关联的多个模型 |
| `model:"has_one_through,through=car.owner"` | `*Owner` | 通过另一个关联间接抵达的单个模型，例如修理工的汽车所属的车主 |
| `model:"has_many_through,through=environments.deployments"` | `[]Deployment` | 通过另一个关联间接抵达的多个模型，例如项目各个环境的部署记录 |
| `model:"morph_to"` | `Commentable`（接口） | 当前模型的类型列与键列所指向的模型，可以是多种类型之一 |
| `model:"morph_one,name=imageable"` | `*Image` | 类型列与键列指向当前模型的单个模型 |
| `model:"morph_many,name=commentable"` | `[]Comment` | 类型列与键列指向当前模型的多个模型 |
| `model:"morph_to_many,name=taggable"` | `[]Tag` | 通过多态中间表与当前模型关联的多个模型 |
| `model:"morphed_by_many,name=taggable"` | `[]Post` | 通过多态中间表与当前模型关联的某一种特定类型的多个模型 |

带有 `morph` 的类型属于[多态关联](#polymorphic-relationships)，用于指向不止一种类型的模型，例如一条既可以属于文章也可以属于视频的评论。

关联字段不是数据库列，因此普通查询会让该字段保持为空，直到你通过[预加载](#eager-loading)请求加载该关联。与列名一样，关联名称是其字段名的蛇形命名（snake case），例如 `Comments` 对应 `comments`，`BlogPosts` 对应 `blog_posts`。你可以将该名称传递给 `With`、`Has` 以及本页中的其他方法。如果你拼错了关联名称，Laravel 会发生 panic，并列出该模型实际拥有的关联：

```text
model: Post has no relationship "coments": its relationships are user, comments
```

关联关系遵循 Laravel 对键名和表名的命名约定。如果你的列名使用了其他名称，可以在标签中的关联类型后面加上逗号并指定它们，例如 `model:"belongs_to,foreign_key=author_id"`。

<a id="has-one-and-has-many" name="has-one-and-has-many"></a>
### 一对一与一对多

`has_many` 关联用于将一个模型连接到任意数量的关联记录。例如，一个用户拥有多篇文章，而每篇文章的 `user_id` 列保存着用户的 ID。默认情况下，Laravel 期望关联表上的外键为当前模型类型名的蛇形命名加上 `_id`，例如 `User` 对应 `user_id`，`BlogPost` 对应 `blog_post_id`。要为应用中的 `User` 模型添加文章关联，只需添加一个字段：

```go
// models/user.go
type User struct {
	ID    int64  `json:"id"`
	Name  string `json:"name"`
	Email string `json:"email"`
	// Other fields...

	Posts []Post `json:"posts,omitzero" model:"has_many"`
}
```

当每个用户最多只有一条关联记录时（例如带有 `user_id` 列的 `Profile`），`has_one` 关联遵循相同的约定。它的字段是一个指针，当用户没有个人资料时保持为 nil：

```go
Profile *Profile `json:"profile,omitzero" model:"has_one"`
```

如果关联模型的列使用了其他名称，或者保存的不是当前模型的 ID，请使用 `foreign_key` 和 `local_key` 指定列名。例如，下面这个关联持有 `author_email` 列与用户 `email` 匹配的文章：

```go
AuthoredPosts []Post `json:"authored_posts,omitzero" model:"has_many,foreign_key=author_email,local_key=email"`
```

<a id="belongs-to" name="belongs-to"></a>
### 从属关联（Belongs to）

`belongs_to` 关联是 `has_one` 或 `has_many` 关联的另一端。它读取当前模型上保存着关联模型 ID 的外键列。默认情况下，外键为关联名称加上 `_id`，因此 `User` 会读取 `user_id`。如果该列允许为 NULL（例如文章的 `editor_id`），请将键字段定义为指针类型。这样一来，没有编辑的文章在加载时其 `Editor` 字段就为 nil：

```go
// models/post.go
type Post struct {
	ID       int64  `json:"id"`
	UserID   int64  `json:"user_id"`
	EditorID *int64 `json:"editor_id"`

	User   *User `json:"user,omitzero" model:"belongs_to"`
	Editor *User `json:"editor,omitzero" model:"belongs_to"`
}
```

如果你的列名不遵循约定，请在标签中指定它们。`foreign_key` 是当前模型上的列，而 `owner_key` 是所匹配的关联模型上的列。例如，下面这个 `Author` 关联读取文章的 `author_email` 列，该列保存的是用户的 `email` 而非 ID：

```go
Author *User `json:"author,omitzero" model:"belongs_to,foreign_key=author_email,owner_key=email"`
```

<a id="belongs-to-many" name="belongs-to-many"></a>
### 多对多（Belongs to many）

有些关联关系是双向的。例如，一篇文章可以有多个标签，而每个标签也可以贴在多篇文章上。`belongs_to_many` 关联通过一张中间表连接此类两个模型，中间表中的每一行保存一篇文章的键和一个标签的键。在两个模型上声明该关联：

```go
// models/post.go
type Post struct {
	ID int64 `json:"id"`
	// ...

	Tags []Tag `json:"tags,omitzero" model:"belongs_to_many"`
}
```

```go
// models/tag.go
type Tag struct {
	ID   int64  `json:"id"`
	Name string `json:"name"`

	Posts []Post `json:"posts,omitzero" model:"belongs_to_many"`
}
```

默认情况下，Laravel 期望中间表及其列名采用以下规则：

| 选项 | 默认值 | 以 `Post` 和 `Tag` 为例 |
| --- | --- | --- |
| `table` | 两个模型类型名的蛇形命名按字母顺序排列，并以 `_` 连接 | `post_tag` |
| `parent_column` | 当前模型类型名的蛇形命名加上 `_id` | `post_id` |
| `related_column` | 关联模型类型名的蛇形命名加上 `_id` | `tag_id` |

在[数据库迁移](/go/docs/0.x/migrations)中创建中间表。为其两个键列添加唯一索引，以防止同一篇文章被重复打上相同的标签：

```go
// database/migrations/2026_11_10_130000_create_post_tag_table.go
package migrations

import (
	"context"

	"go.laravel.com/schema"
)

func createPostTagTable(ctx context.Context) error {
	return schema.Create(ctx, "post_tag", func(table *schema.Blueprint) {
		table.ForeignID("post_id").Constrained().CascadeOnDelete()
		table.ForeignID("tag_id").Constrained().CascadeOnDelete()

		table.Unique("post_id", "tag_id")
	})
}
```

如果你的中间表或其列名使用了其他名称，请在标签中传入相应选项。例如，下面的关联会从 `role_user` 表中读取用户的角色，且该表中表示用户的列为 `member_id`：

```go
Roles []Role `json:"roles,omitzero" model:"belongs_to_many,table=role_user,parent_column=member_id,related_column=role_id"`
```

<a id="has-one-of-many" name="has-one-of-many"></a>
### 多条记录中的一条（Has one of many）

有时一个模型拥有多条关联模型记录，但你通常只需要其中的一条。例如，一个用户可能下过很多订单，而其账户页面只展示最新的一笔订单。此时可以在 `has_many` 字段旁声明一个带有 `of_many` 选项的 `has_one` 字段：

```go
// models/user.go
type User struct {
	ID int64 `json:"id"`
	// ...

	Orders      []Order `json:"orders,omitzero" model:"has_many"`
	LatestOrder *Order  `json:"latest_order,omitzero" model:"has_one,of_many=latest"`
}
```

`LatestOrder` 保存 ID 最大的订单，而 `of_many=oldest` 则会选取 ID 最小的订单。对于尚未下过单的用户，该字段保持为 nil。

要按其他列（例如下单时间或订单金额）进行选取，请在 `max:` 或 `min:` 后指定列名。下面这些关联分别选取最近下单的订单和金额最高的订单：

```go
LatestOrder  *Order `json:"latest_order,omitzero" model:"has_one,of_many=max:placed_at"`
LargestOrder *Order `json:"largest_order,omitzero" model:"has_one,of_many=max:price"`
```

如果两笔订单拥有相同的最高价格，Laravel 会选取 ID 较大的那笔订单，而 `min:` 则会选取 ID 较小的订单。指定列为 NULL 的订单绝不会被选中。`morph_one` 和 [`has_one_through`](#has-many-through) 关联同样支持 `of_many`。

带有 `of_many` 的 `has_one` 关联在配合 `With`、`WithCount` 和 `WhereHas` 使用时，行为与其他 `has_one` 关联完全一致。查询条件会作用于该关联最终选取的那条订单。例如，下面这条查询查找的是“最新一笔订单仍处于待处理状态”的用户，而不是“拥有任意待处理订单”的用户：

```go
waiting, err := model.Query[models.User]().
	WhereHas("latest_order", func(q *model.Builder[models.Order]) *model.Builder[models.Order] {
		return q.WhereEq("status", "pending")
	}).
	With("latest_order").
	Get(r)
```

[约束预加载](#constraining-eager-loads)同样在 Laravel 选出订单之后再应用，因此 `WithQuery("latest_order", ...)` 仅在每个用户的最新订单满足这些条件子句时才会加载它。如果你想在满足某个条件的订单中选取最新的一笔（例如最新一笔已支付的订单），请为该关联配置一个 [`scope`](#filtered-relationships)。Laravel 会在选取订单之前先应用该作用域。

<a id="has-many-through" name="has-many-through"></a>
### 远程一对一与远程一对多

远程关联（through relationship）通过一个中间模型来访问更远端的记录。例如，一个项目可能拥有多个环境，而每个环境又可能拥有多次部署。`deployments` 表中没有直接指向项目的列，但一个项目的部署记录正是其各个环境的部署记录。此时可以声明一个通过项目环境关联的 `has_many_through` 关联：

```go
// models/project.go
type Project struct {
	ID   int64  `json:"id"`
	Name string `json:"name"`

	Environments []Environment `json:"environments,omitzero" model:"has_many"`
	Deployments  []Deployment  `json:"deployments,omitzero" model:"has_many_through,through=environments.deployments"`
}
```

```go
// models/environment.go
type Environment struct {
	ID        int64  `json:"id"`
	ProjectID int64  `json:"project_id"`
	Name      string `json:"name"`

	Deployments []Deployment `json:"deployments,omitzero" model:"has_many"`
}
```

`through` 选项指定两个用点号连接的关联名称。第一个是当前模型到中间模型的关联，第二个是中间模型到目标关联模型的关联。这两者都可以是不带 `of_many` 的 `has_one`、`has_many`、`morph_one` 或 `morph_many` 关联。Laravel 会从这两个关联中获取键和列信息，因此远程关联本身没有键或列选项。

当最多只有一条关联记录时，`has_one_through` 关联遵循相同的模式。例如，一名修理工拥有一辆汽车，一辆汽车拥有一位车主，因此修理工的 `CarOwner` 通过修理工的 `car` 关联来访问：

```go
// models/mechanic.go
Car      *Car   `json:"car,omitzero" model:"has_one"`
CarOwner *Owner `json:"car_owner,omitzero" model:"has_one_through,through=car.owner"`
```

要通过中间模型从多条记录中选取一条（例如项目在任意环境中的最新一次部署），请将 [`of_many`](#has-one-of-many) 放在远程关联本身上，而不是放在中间模型的关联上：

```go
LatestDeployment *Deployment `json:"latest_deployment,omitzero" model:"has_one_through,through=environments.deployments,of_many=latest"`
```

你可以像使用 `has_many` 或 `has_one` 关联一样，将远程关联用于 `With`、`WithCount`、`Has`、`WhereHas` 和 `model.Related`。它的查询会连接中间表，因此你也可以按中间表的列进行过滤。例如，下面的查询只读取项目的生产环境部署记录：

```go
deployments, err := model.Related[models.Deployment](&project, "deployments").
	WhereEq("environments.name", "production").
	Get(r)
```

远程关联是只读的，因为 Laravel 无法判断一条新部署记录应当属于哪个环境。请改为通过其所属环境来创建部署记录，例如 `model.CreateRelated(r, &environment, "deployments", &deployment)`。如果你通过项目的 `deployments` 关联调用 `model.CreateRelated`，Laravel 会发生 panic，并提示你使用 `Environment` 的 `deployments` 关联。
<a id="filtered-relationships" name="filtered-relationships"></a>
### 过滤关联

有时你可能希望关联只包含部分关联行。例如，用户的个人资料页可能只列出其已发布的文章，而管理后台页面可能只需要用户所管理的角色。你可以在关联模型上编写一个添加条件的方法，其形式类似于[作用域](/go/docs/0.x/models#scopes)，并在未过滤关联旁边的关联 `scope` 选项中指定该方法名：

```go
// models/post.go
func (Post) Published(q *model.Builder[Post]) *model.Builder[Post] {
	return q.WhereNotNull("published_at")
}
```

```go
// models/user.go
type User struct {
	ID int64 `json:"id"`
	// ...

	Posts          []Post `json:"posts,omitzero" model:"has_many"`
	PublishedPosts []Post `json:"published_posts,omitzero" model:"has_many,scope=Published"`
}
```

`PublishedPosts` 的行为与其他 `has_many` 关联完全相同，但它只读取已发布的文章。这同样适用于 `model.Related`、`With`、`WithCount`、`Has`、`WhereHas`、`DoesntHave` 以及各种[聚合](#sums-extremes-averages-and-existence)方法。例如，以下查询会检索每一位发布过文章的用户，以及他们已发布的文章：

```go
authors, err := model.Query[models.User]().Has("published_posts").With("published_posts").Get(r)
```

除 `morph_to` 之外的每一种关联都接受 `scope`。如果标签指定的方法不存在，或者该方法没有接收并返回关联模型的构造器，Laravel 会在你第一次使用该关联时触发 panic，并指出它期望的方法名。

#### 过滤连接表列

`belongs_to_many` 的作用域也可以按连接表的列进行过滤。例如，以下作用域会保留 `role_user` 行中 `level` 为 `admin` 的角色：

```go
// models/role.go
func (Role) Administered(q *model.Builder[Role]) *model.Builder[Role] {
	return q.WhereEq("role_user.level", "admin")
}
```

```go
// models/user.go
AdminRoles []Role `json:"admin_roles,omitzero" model:"belongs_to_many,table=role_user,scope=Administered"`
```

#### 通过过滤关联创建和更新

通过过滤关联进行的写入操作不会自动设置其作用域所检查的列，因此你需要自行设置这些列。例如，除非你设置了文章的 `PublishedAt`，否则 `model.CreateRelated(r, &user, "published_posts", &post)` 会创建一篇草稿。同样地，`model.Attach(r, &user, "admin_roles", role.ID)` 会插入一条 `level` 为该列默认值的连接行。要以管理员身份授予该角色，请使用 [`model.AttachWith`](#writing-join-row-columns) 传入级别：

```go
err := model.AttachWith(r, &user, "admin_roles", map[int64]db.Values{
	role.ID: {"level": "admin"},
})
```

当你通过已过滤的 `belongs_to_many` 关联[同步连接行](#attaching-and-syncing-join-rows)时，`model.Detach`、`Sync`、`Toggle` 和 `UpdateJoinRow` 只会修改作用域所保留角色的连接行。因此，下面这个调用会替换用户的管理员角色，而保持其其他角色不变：

```go
_, err := model.Sync(r, &user, "admin_roles", form.RoleIDs)
```

由于每个用户在每个角色上只有一行 `role_user` 记录，因此若附加一个用户已经以其他级别持有的角色，将会在连接表的唯一索引上失败。要提升现有成员关系的级别，请改为通过未过滤的关联更新其连接行：

```go
err := model.UpdateJoinRow(r, &user, "roles", role.ID, db.Values{"level": "admin"})
```

#### 将过滤器与其他关联结合使用

无论你在何处使用该关联，作用域都会生效，因此你可以将其与 [`of_many`](#has-one-of-many) 以及[远程关联](#has-many-through)结合使用：

```go
// Picks the latest published post...
LatestPublishedPost *Post `json:"latest_published_post,omitzero" model:"has_one,of_many=latest,scope=Published"`

// Reads only the comments on the user's published posts...
PublishedComments []Comment `json:"published_comments,omitzero" model:"has_many_through,through=published_posts.comments"`
```

通过过滤关联查找模型的[嵌套路由](/go/docs/0.x/models#nested-models)（例如 `model.Related[models.Post](&user, "published_posts").FromRoute(r, "post")`）同样也只会找到作用域所保留的行。

<a id="querying-related-models" name="querying-related-models"></a>
## 查询关联模型

有时你希望在获取某个模型的关联模型时附带额外的查询子句。`model.Related` 可以启动对某个模型关联模型的查询。它的类型参数是关联模型，并接收指向该模型的指针以及关联名称。例如，`model.Related[models.Post](user, "posts")` 会返回一个仅保留该用户文章的[模型查询](/go/docs/0.x/models#retrieving-models)，因此你可以在其上使用所有查询子句和读取方法。以下处理器会按最新优先的顺序返回已登录用户的草稿：

```go
func Drafts(r *web.Request) *web.Response {
	user := r.User[models.User]()

	drafts, err := model.Related[models.Post](user, "posts").
		WhereNull("published_at").
		Latest("created_at").
		Get(r)
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(drafts)
}
```

对关联行进行计数和删除也遵循相同的模式：

```go
count, err := model.Related[models.Post](user, "posts").Count(r)

deleted, err := model.Related[models.Post](user, "posts").WhereLt("votes", -10).Delete(r)
```

Laravel 会使用 `and` 将你的条件与限定该用户文章的条件连接起来。如果你使用 `OrWhere` 添加条件，则会改用 `or` 连接，从而也会匹配到其他用户的文章。若要使用 `or` 组合条件，请将它们放入 `WhereGroup` 中。例如，以下查询会读取该用户的热门文章以及标题为 "Hello" 的文章，而绝不会包含其他用户的文章：

```go
posts, err := model.Related[models.Post](user, "posts").
	WhereGroup(func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereGt("votes", 100).OrWhereEq("title", "Hello")
	}).
	Get(r)
```

`model.Related` 适用于除 `morph_to` 之外的所有关联类型。在 `belongs_to_many` 关联下，该查询会通过连接表读取关联模型。例如，以下查询会按字母顺序读取一篇文章的标签：

```go
tags, err := model.Related[models.Tag](&post, "tags").OrderBy("name").Get(r)
```

<a id="filtering-by-related-models" name="filtering-by-related-models"></a>
## 按关联模型过滤

有时你只想要那些拥有特定关联模型的模型。例如，作者列表页可能只列出写过文章的用户。将关联名称传给 `Has` 即可实现。若要查找尚未写过文章的用户，请使用 `DoesntHave`：

```go
authors, err := model.Query[models.User]().Has("posts").Get(r)

lurkers, err := model.Query[models.User]().DoesntHave("posts").Get(r)
```

如果不想编写回调函数，只想保留其关联模型满足单个条件的模型，可以使用 `WhereRelation` 或 `WhereRelationEq`。以下查询会查找写过超过 10 票的文章或写过已发布文章的用户：

```go
popular, err := model.Query[models.User]().
	WhereRelation("posts", "votes", ">", 10).
	Get(r)

publishers, err := model.Query[models.User]().
	WhereRelationEq("posts", "published", true).
	Get(r)
```

当过滤条件需要多个条件、作用域或 `morph_to` 关联时，请使用 `WhereHas`。它接收一个函数，该函数会获得关联模型的构造器，并向其查询添加子句：

```go
popular, err := model.Query[models.User]().
	WhereHas("posts", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereGt("votes", 10).WhereNotNull("published_at")
	}).
	Get(r)
```

`WhereDoesntHave` 和 `WhereDoesntHaveRelation`（以及 `WhereDoesntHaveRelationEq`）的作用则正好相反。下表列出了按文章过滤用户时，每个方法会保留哪些模型：

| 方法 | 保留满足以下条件的模型 |
| --- | --- |
| `Has("posts")` | 至少有一篇文章 |
| `WhereRelation("posts", "votes", ">", 10)` | 至少有一篇匹配该条件的文章 |
| `WhereHas("posts", query)` | 至少有一篇匹配 `query` 的文章 |
| `DoesntHave("posts")` | 没有任何文章 |
| `WhereDoesntHaveRelation("posts", "status", "=", "flagged")` | 没有匹配该条件的文章（包括没有任何文章的情况） |
| `WhereDoesntHave("posts", query)` | 没有匹配 `query` 的文章（包括没有任何文章的情况） |

点号分隔的名称会依次穿透每一层关联进行查找。例如，`Has("posts.comments")` 会保留拥有至少一条评论的文章的用户，而 `WhereRelationEq("posts.tags", "name", "go")` 会保留拥有带 `go` 标签的文章的用户。

这些方法都会使用 `and` 将其条件连接到前面的条件上。若要改用 `or` 连接，请使用 `OrHas`、`OrDoesntHave`、`OrWhereRelation`、`OrWhereRelationEq`、`OrWhereDoesntHaveRelation`、`OrWhereDoesntHaveRelationEq`、`OrWhereHas` 或 `OrWhereDoesntHave`。例如，以下查询会查找写过超过 10 票的文章，或者拥有 `laravel.com` 邮箱地址的用户：

```go
users, err := model.Query[models.User]().
	WhereLike("email", "%@laravel.com", false).
	OrWhereRelation("posts", "votes", ">", 10).
	Get(r)
```

<a id="filtering-by-the-number-of-related-models" name="filtering-by-the-number-of-related-models"></a>
### 按关联模型数量过滤

当只检查是否存在一个关联模型不够用时（例如只列出写了三篇或以上文章用户的排行榜），可以向 `HasCount` 传入关联名称、运算符和数量。Laravel 会将每位用户的文章数与该数量进行比较：

```go
prolific, err := model.Query[models.User]().HasCount("posts", ">=", 3).Get(r)
```

若要只统计部分关联模型，请使用 `WhereHasCount`，它同样接收一个向关联模型查询添加子句的函数。以下查询会查找至少有三篇票数超过 10 的文章的用户：

```go
popular, err := model.Query[models.User]().
	WhereHasCount("posts", ">=", 3, func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereGt("votes", 10)
	}).
	Get(r)
```

你传给 `WhereHas` 的函数也可以进行计数。例如，以下查询会查找拥有至少有五条评论的文章的用户：

```go
discussed, err := model.Query[models.User]().
	WhereHas("posts", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.HasCount("comments", ">=", 5)
	}).
	Get(r)
```

运算符可以是 `=`、`<>`、`<`、`<=`、`>` 或 `>=`。如果 0 满足该比较条件（例如 `HasCount("posts", "<", 3)`），该查询也会保留完全没有文章的用户。

排行榜还会将最高产的作者排在前面。`OrderByCountDesc` 会按每个模型拥有的关联模型数量降序排序，而 `OrderByCount` 则按数量从少到多排序。没有文章的用户计为 0。以下查询会检索文章数最多的十位用户，并将文章数相同的用户按名称排序：

```go
busiest, err := model.Query[models.User]().
	OrderByCountDesc("posts").
	OrderBy("name").
	Limit(10).
	Get(r)
```

[过滤关联](#filtered-relationships)只计算其作用域保留的行，因此 `OrderByCountDesc("published_posts")` 会按用户已发布的文章数量进行排名。

<a id="eager-loading" name="eager-loading"></a>
## 预加载

假设一个页面列出了 25 篇文章以及每位作者的名字。如果你在循环中查找每篇文章的作者，就会执行 26 次查询：一次查询文章，外加为每位作者执行一次查询。预加载只需要两次查询。将关联名称传给 `With`，Laravel 就会将该关联加载到查询返回的每一个模型中：

```go
posts, err := model.Query[models.Post]().With("user").Latest("created_at").Get(r)
if err != nil {
	return web.Fail(err)
}

for _, post := range posts {
	fmt.Println(post.Title, "by", post.User.Name)
}
```

首先会执行文章查询，然后再执行一次查询来加载所有这些文章的作者，Laravel 会将每位作者放入对应文章的 `User` 字段中。若要加载多个关联，请逐一列出它们的名称，例如 `With("user", "comments")`。无论有多少篇文章，每个关联都只会执行一次查询。

`With` 适用于所有读取模型的方法，包括 `Get`、`First`、`Find`、`Sole`、`ChunkByID`、`LazyByID` 以及[分页器](/go/docs/0.x/pagination)。

<a id="nested-eager-loading" name="nested-eager-loading"></a>
### 嵌套预加载

有时你还需要关联模型的关联，例如文章下每条评论的作者。要加载它们，请用点号连接关联名称。以下查询会加载每篇文章的作者、每篇文章的评论以及每条评论的作者：

```go
posts, err := model.Query[models.Post]().With("user", "comments.user").Get(r)
```

每一层级都会执行一次查询，因此这个示例会执行四次查询：文章、文章作者、评论以及评论作者。

<a id="constraining-eager-loads" name="constraining-eager-loads"></a>
### 约束预加载

有时你并不需要加载全部的关联模型。例如，作者列表可能只显示每位作者最近发布的三篇文章。要过滤、排序或限制预加载获取的关联模型，请使用 `WithQuery`。它接收关联名称和一个函数，该函数会接收关联模型的构造器，并向加载它们的查询添加子句：

```go
users, err := model.Query[models.User]().
	WithQuery("posts", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereNotNull("published_at").Latest("published_at").Limit(3)
	}).
	Get(r)
```

`Limit` 或 `Offset` 会分别应用于每位用户的文章，而不是所有文章的总和，因此每位用户最多会获得三篇属于自己的文章。当你对加载数量进行限制时，请同时指定排序方式，以便确定每位用户获得的是哪些文章。

该函数中的构造器本身就是一个模型查询，因此你可以在其上调用 `With` 来加载关联模型的关联。例如，以下查询会加载每位用户最近发布的三篇文章，并且只加载这些文章中已审核通过的评论：

```go
users, err := model.Query[models.User]().
	WithQuery("posts", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.
			WhereNotNull("published_at").
			Latest("published_at").
			Limit(3).
			WithQuery("comments", func(q *model.Builder[models.Comment]) *model.Builder[models.Comment] {
				return q.WhereEq("approved", true)
			})
	}).
	Get(r)
```

如果你向 `WithQuery` 传入点号分隔的名称，子句将仅应用于最后一个关联，而 Laravel 会完整加载它之前的各级关联。例如，`WithQuery("posts.comments", ...)` 会加载每位用户的所有文章，但只加载匹配子句的评论。

<a id="counting-related-models" name="counting-related-models"></a>
### 统计关联模型数量

有时你只需要知道有多少个关联模型，而不需要把它们加载出来。例如，文章列表可能需要显示每篇文章有多少条评论。在模型上添加一个以关联名称加上 `Count` 命名的指针字段，并为该字段加上 `model:"count"` 标签：

```go
// models/post.go
type Post struct {
	// ...

	Comments      []Comment `json:"comments,omitzero" model:"has_many"`
	CommentsCount *int      `json:"comments_count,omitzero" model:"count"`
}
```

将 `*int` 与 `omitzero` 结合使用，可以在查询未统计评论数时让 `comments_count` 不出现在 JSON 响应中，同时已加载且值为零的计数仍会编码为 `"comments_count": 0`。如果你不序列化该模型，或者不需要区分未加载的计数与零，也可以改用普通的 `int`。

然后将关联名称传给 `WithCount`，Laravel 就会设置每篇文章的 `CommentsCount` 字段：

```go
posts, err := model.Query[models.Post]().WithCount("comments").Get(r)
if err != nil {
	return web.Fail(err)
}

for _, post := range posts {
	fmt.Println(post.Title, "has", *post.CommentsCount, "comments")
}
```

若要只统计部分关联模型，请使用 `WithCountQuery`。与 `WithQuery` 类似，它接收一个向关联模型查询添加子句的函数。例如，以下查询会统计每篇文章中已审核通过的评论数：

```go
posts, err := model.Query[models.Post]().
	WithCountQuery("comments", func(q *model.Builder[models.Comment]) *model.Builder[models.Comment] {
		return q.WhereEq("approved", true)
	}).
	Get(r)
```

<a id="sums-extremes-averages-and-existence" name="sums-extremes-averages-and-existence"></a>
### 求和、极值、平均值与存在性

除了统计关联模型数量之外，Laravel 还可以在不加载关联模型的情况下，对关联模型的某一列进行求和、求平均值或获取最大值与最小值。例如，作者目录页面可能需要展示每位作者所有文章的总票数以及他们最近一次发布的时间。为每个值在模型上定义一个字段，并使用聚合函数、关联名称和关联模型的列名来标记该字段：

```go
// models/user.go
type User struct {
	ID int64 `json:"id"`
	// ...

	Posts         []Post     `json:"posts,omitzero" model:"has_many"`
	PostsVotes    *int64     `json:"posts_votes,omitzero" model:"sum=posts.votes"`
	LastPublished *time.Time `json:"last_published,omitzero" model:"max=posts.published_at"`
	HasPosts      *bool      `json:"has_posts,omitzero" model:"exists=posts"`
}
```

然后将关联名称和列名传给 `WithSum`、`WithAvg`、`WithMin` 或 `WithMax`。若要检查是否存在任何关联模型，请将关联名称传给 `WithExists`：

```go
users, err := model.Query[models.User]().
	WithSum("posts", "votes").
	WithMax("posts", "published_at").
	WithExists("posts").
	Get(r)
if err != nil {
	return web.Fail(err)
}

for _, user := range users {
	if user.PostsVotes != nil {
		fmt.Println(user.Name, "has", *user.PostsVotes, "votes")
	}
}
```

每个函数都需要一个类型能够容纳其结果的字段。带有 `omitzero` 的指针字段在查询未加载时保持为 nil 且不会出现在 JSON 响应中，普通值类型同样适用。下表列出了每个标签对应的字段类型，以及当用户没有任何文章时该字段所持有的值：

| 标签 | 字段 | 无关联模型时 |
| --- | --- | --- |
| `sum=posts.votes` | 指向整数或浮点数的指针（或值类型） | `nil`，若为值类型则为 `0` |
| `avg=posts.votes` | 浮点数类型，通常为 `*float64` | `nil` |
| `min=posts.votes`, `max=posts.votes` | 该列对应的类型，通常为指向它的指针 | `nil`，或零值 |
| `exists=posts` | `*bool`（或 `bool`） | `false`（`*bool` 为非 nil 值） |

无论有多少位用户，每次聚合都只会执行一次查询。如果模型中没有对应聚合结果的字段，Laravel 会触发 panic 并指出需要添加的标签。若要仅对部分关联行进行聚合（例如已发布文章的票数），可以对[过滤关联](#filtered-relationships)执行聚合，例如 `sum=published_posts.votes`。
<a id="loading-into-models-you-already-have" name="loading-into-models-you-already-have"></a>
### 加载到已有模型中

有时你已经获取了一个模型（例如从路由中获取的用户模型），随后才需要它的关联关系。你可以将该模型以及关联关系名称传给 `model.Load`，其中的关联关系名称可以像传给 `With` 那样使用点号分隔的嵌套名称：

```go
func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	if err := model.Load(r, &user, "posts.comments", "profile"); err != nil {
		return web.Fail(err)
	}

	return web.JSON(user)
}
```

要将关联关系加载到模型切片中，请使用 `model.LoadMany`。与 `With` 一样，无论切片中包含多少个模型，它都会为每个关联关系各执行一次查询：

```go
err := model.LoadMany(r, users, "posts", "profile")
```

如需[约束加载条件](#constraining-eager-loads)，可以像传递 `WithQuery` 那样，向 `model.LoadQuery` 或 `model.LoadManyQuery` 传入一个为关联模型查询添加子句的函数。例如，个人主页可能只显示用户最近发布的五篇文章：

```go
err := model.LoadQuery(
	r,
	&user,
	"posts",
	func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereNotNull("published_at").Latest("published_at").Limit(5)
	},
)
```

与 `WithQuery` 相同，`LoadManyQuery` 中的 `Limit` 会分别应用于每个模型的关联模型，因此切片中的每位用户最多都会获得五篇文章。

`Load` 和 `LoadMany` 每次都会执行查询，并替换关联字段中已有的内容。如果你的部分模型可能已经加载了某个关联关系，请改用 `model.LoadMissing` 或 `model.LoadManyMissing`。例如，某个辅助函数可能需要准备包含作者信息的文章列表，而部分调用方已经通过 `With` 预加载了作者。`LoadManyMissing` 只会为 `User` 字段为 nil 的文章加载作者；当每篇文章都已包含作者时，则不会执行任何查询：

```go
func withAuthors(ctx context.Context, posts []models.Post) error {
	return model.LoadManyMissing(ctx, posts, "user")
}
```

使用点号分隔的名称时，会在每一层级跳过已经加载的关联关系。例如，`model.LoadManyMissing(r, users, "posts.comments")` 会先为尚未包含文章的用户加载文章，然后为每一篇尚未包含评论的文章加载评论（包括之前已经加载好的文章）。

#### 加载计数与聚合值

你也可以为已有的模型统计关联模型数量或[对其列进行聚合计算](#sums-extremes-averages-and-existence)。`model.LoadCount` 会像查询中的 `WithCount` 一样设置模型的计数字段，而 `model.LoadSum`、`LoadAvg`、`LoadMin`、`LoadMax` 和 `LoadExists` 则用于设置对应的聚合字段。例如，下面的处理器会展示从路由获取的用户及其 `PostsCount` 和所有文章的总投票数：

```go
func Show(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	if err := model.LoadCount(r, &user, "posts"); err != nil {
		return web.Fail(err)
	}

	if err := model.LoadSum(r, &user, "posts", "votes"); err != nil {
		return web.Fail(err)
	}

	return web.JSON(user)
}
```

这些函数每次只向单个模型加载数据。当你需要读取多个模型时，请改为在查询中添加 `WithCount` 及其他聚合方法，这样只需一次查询即可统计所有模型的关联模型数据。

<a id="reading-loaded-relationships" name="reading-loaded-relationships"></a>
### 读取已加载的关联关系

关联关系加载完成后，对应字段就会保存关联模型，因此你可以像读取其他普通字段一样读取它们：`post.User` 是一个 `*User`，而 `post.Comments` 是一个可以使用 `range` 遍历的 `[]Comment`：

```go
post, err := model.Query[models.Post]().With("user", "comments").FromRoute(r, "post")
if err != nil {
	return web.Fail(err)
}

fmt.Println(post.Title, "by", post.User.Name)

for _, comment := range post.Comments {
	fmt.Println(comment.Body)
}
```

nil 指针或 nil 切片表示该关联关系尚未加载。一旦 `has_many` 或 `belongs_to_many` 关联关系加载完成，即使没有任何关联模型，其字段持有的切片也不会是 nil。而对于 `belongs_to` 或 `has_one` 关联关系，即使已加载但没有对应的关联模型，该字段仍会保持为 nil。因此，当某个关联关系可能未加载，或者可能没有关联模型时，请在访问其内部字段前先进行判空检查：

```go
if post.Editor != nil {
	fmt.Println("Edited by", post.Editor.Name)
}
```

计数或聚合方法只会填充其自身的字段。例如，`WithCount("comments")` 只会设置 `CommentsCount`，而 `Comments` 仍为 nil，因此 `LoadMissing` 依然会加载评论。同样，由于已加载但没有关联模型的 `belongs_to` 或 `has_one` 关联字段仍保持为 nil，`LoadMissing` 和 `LoadManyMissing` 会再次查询该关联关系。

> [!WARNING]
> 访问未加载的关联关系字段（例如在未调用 `With("user")` 的查询后访问 `post.User.Name`）会因 nil 指针解引用而触发 panic。遍历未加载的 `has_many` 关联关系不会触发 panic，但不会遍历到任何模型，因此如果页面忘记调用 `With("comments")`，只会显示没有评论而不会报错。

<a id="creating-related-models" name="creating-related-models"></a>
## 创建与更新关联模型

当读者评论一篇文章时，新评论的 `post_id` 列必须保存该文章的 ID。你无需手动设置该 ID，而是可以通过文章的 `comments` 关联关系来创建评论。只需将文章模型、关联关系名称和评论模型传给 `model.CreateRelated`，Laravel 就会在创建评论前自动设置 `post_id`，其余行为与 [`model.Create`](/go/docs/0.x/models#creating-models) 相同：

```go
type StoreComment struct {
	Body string `json:"body"`
}

func (f *StoreComment) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Body, rule.Required, rule.Max(2000)),
	)
}

func Store(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	form, err := r.Validate[StoreComment]()
	if err != nil {
		return web.Fail(err)
	}

	comment := models.Comment{UserID: r.User[models.User]().ID, Body: form.Body}
	if err := model.CreateRelated(r, &post, "comments", &comment); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

创建完成后，`comment` 会包含新生成的 ID 以及 `post_id`。如果关联关系指定了自定义键（例如 `foreign_key=author_email,local_key=email`），Laravel 会改为设置这些指定的列。`model.CreateRelated` 适用于 `has_one`、`has_many`、`morph_one`、`morph_many` 以及包含连接表的关联关系。

通过 `belongs_to_many` 关联关系调用 `model.CreateRelated` 时，会在同一个事务中插入关联模型以及用于关联二者的连接行。例如，下面的代码会创建一个标签并将其关联到文章。如果插入连接行失败，Laravel 也会一并移除新创建的标签：

```go
tag := models.Tag{Name: "Go"}
if err := model.CreateRelated(r, &post, "tags", &tag); err != nil {
	return web.Fail(err)
}
```

要一次创建多个关联模型，请向 `model.CreateManyRelated` 传入一个切片。与 [`model.CreateMany`](/go/docs/0.x/models#creating-many-models) 类似，它会在单个事务中创建所有模型，因此只要其中一次插入失败，Laravel 就不会创建任何模型：

```go
tags := []models.Tag{{Name: "Go"}, {Name: "Laravel"}}
if err := model.CreateManyRelated(r, &post, "tags", tags); err != nil {
	return web.Fail(err)
}
```

与 `model.Create` 一样，通过关联关系创建的每个模型都会运行其 `Creating` [钩子](/go/docs/0.x/models#hooks)并分发其 `model.Created` [事件](/go/docs/0.x/models#events)。

`belongs_to` 关联关系的方向则相反，因为外键位于你正在写入的模型上。要设置文章的作者，请将用户模型传给 `model.Associate`。它会将文章的 `user_id` 设置为用户的 ID，并将用户模型的副本放入文章的 `User` 字段中，这样无需再次查询即可读取 `post.User`。之后按常规方式创建文章即可：

```go
post := models.Post{Title: "Release notes"}
model.Associate(&post, "user", r.User[models.User]())

if err := model.Create(r, &post); err != nil {
	return web.Fail(err)
}
```

要将已存在的文章转移给另一位作者（例如编辑转交文章时），只需关联新作者并使用 [`model.Save`](/go/docs/0.x/models#saving-every-column) 保存文章：

```go
model.Associate(&post, "user", &author)

if err := model.Save(r, &post); err != nil {
	return web.Fail(err)
}
```

<a id="attaching-and-syncing-join-rows" name="attaching-and-syncing-join-rows"></a>
## 附加与同步连接行

与外键位于关联表上的 `has_many` 关联关系不同，`belongs_to_many` 关联关系将其关联记录存储在连接表中（例如 `posts` 和 `tags` 之间的 `post_tag`）。你无需手动插入和删除这些行，而是可以使用 `model` 包中的函数对其进行附加、分离、同步和切换操作。每个函数都接收一个上下文（Context）、指向模型的指针、关联关系名称，以及关联模型或其 ID。

要将关联模型链接到当前模型，请将它们（或其 ID）传给 `model.Attach`。例如，一个每次点击都会保存的标签选择器可以通过 `/posts/{post}/tags/{tag}` 这样的路由为文章添加一个标签：

```go
func AddTag(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	tag, err := model.FromRoute[models.Tag](r, "tag")
	if err != nil {
		return web.Fail(err)
	}

	if err := model.Attach(r, &post, "tags", tag); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

`Attach` 接收任意数量的已持久化模型或 ID，例如 `model.Attach(r, &post, "tags", tag1, tag2)` 或 `model.Attach(r, &post, "tags", 1, 2)`。即使该标签已经关联，它仍然会尝试插入一条连接行，并会因连接表的唯一索引约束而失败。如果部分标签可能已经处于关联状态，请改用 `Sync`。

要在不删除关联模型本身的情况下移除关联关系，请将模型或 ID 传给 `model.Detach`。它会返回被删除的连接行数量：

```go
removed, err := model.Detach(r, &post, "tags", tag)
```

当表单发送某个模型应当拥有的完整关联模型集合时（例如作者编辑文章时选中的所有标签），请使用 `model.Sync`。它会在一个事务中附加尚未关联的 ID，并分离不在列表中的已关联 ID。要分离所有标签，只需同步一个空列表即可：

```go
type PostTags struct {
	TagIDs []int64 `json:"tag_ids"`
}

func (f *PostTags) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.TagIDs, rule.Max(20), rule.Each(model.Exists[models.Tag]())),
	)
}

func UpdateTags(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	form, err := r.Validate[PostTags]()
	if err != nil {
		return web.Fail(err)
	}

	if _, err := model.Sync(r, &post, "tags", form.TagIDs); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

如果你想反转某些关联模型的链接状态（已关联的予以分离，未关联的予以附加），请使用 `model.Toggle`：

```go
_, err := model.Toggle(r, &post, "tags", []int64{tutorial.ID, release.ID})
```

`Sync` 和 `Toggle` 会返回一个 `model.Changes`，其 `Attached` 和 `Detached` 字段分别列出了本次调用新建立和取消关联的 ID。其 `Updated` 字段则列出了由 [`SyncWith`](#writing-join-row-columns) 更新过连接行的已关联 ID。例如，你可以通知每个新增标签的关注者：

```go
changes, err := model.Sync(r, &post, "tags", form.TagIDs)
if err != nil {
	return web.Fail(err)
}

if len(changes.Attached) > 0 {
	// Notify the followers of the new tags...
}
```

<a id="writing-join-row-columns" name="writing-join-row-columns"></a>
### 写入连接行列

连接表通常不仅包含两个外键列。例如，用户拥有的每个角色可能带有等级，因此 `role_user` 表中除了 `user_id` 和 `role_id` 之外，还有一个 `level` 列。当管理员为用户授予角色时，管理页面也会同时设置等级。`model.AttachWith` 和 `model.SyncWith` 接收一个映射，用于将每个关联模型的 ID 映射到对应连接行的列值：

```go
type GrantRole struct {
	RoleID int64  `json:"role_id"`
	Level  string `json:"level"`
}

func (f *GrantRole) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.RoleID, rule.Required, model.Exists[models.Role]()),
		rule.Field(&f.Level, rule.Required, rule.In("owner", "member")),
	)
}

func Grant(r *web.Request) *web.Response {
	user, err := model.FromRoute[models.User](r, "user")
	if err != nil {
		return web.Fail(err)
	}

	form, err := r.Validate[GrantRole]()
	if err != nil {
		return web.Fail(err)
	}

	err = model.AttachWith(r, &user, "roles", map[int64]db.Values{
		form.RoleID: {"level": form.Level},
	})
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

`SyncWith` 会将每个 ID 对应的列值写入新插入的连接行以及保留下来的连接行。因此，提交所有角色及其等级的表单既会关联这些角色，也会更新它们的等级。与 `Sync` 一样，`SyncWith` 返回一个 `model.Changes`，其 `Updated` 字段列出了用户原本已持有且此次写入了等级的角色。在以下示例中，`owner` 和 `editor` 为 `models.Role` 值：

```go
changes, err := model.SyncWith(r, &user, "roles", map[int64]db.Values{
	owner.ID:  {"level": "owner"},
	editor.ID: {"level": "member"},
})
if err != nil {
	return web.Fail(err)
}

for _, roleID := range changes.Updated {
	// Record each level that was set in the audit log...
}
```

要在不附加或分离任何记录的情况下修改某条连接行的列值，请将关联模型（或其 ID）以及新的列值传给 `model.UpdateJoinRow`。如果用户并未持有该角色，`UpdateJoinRow` 不会修改任何内容：

```go
err := model.UpdateJoinRow(r, &user, "roles", owner, db.Values{"level": "member"})
```

为了将创建新角色和授予角色合并为一步，确保授权失败时不会留下多余的角色记录，请将两次写入操作包裹在同一个[事务](/go/docs/0.x/database#transactions)中，并将该事务的 `ctx` 传递给每次写入操作：

```go
err := db.Transaction(r, func(ctx context.Context) error {
	role := models.Role{Name: "Billing"}
	if err := model.Create(ctx, &role); err != nil {
		return err
	}

	return model.AttachWith(ctx, &user, "roles", map[int64]db.Values{
		role.ID: {"level": "owner"},
	})
})
```

`db.Values` 映射可以指定连接表中的任意列。若要在读取关联模型时一并读回这些列，并让 Laravel 自动设置连接行的 `created_at` 和 `updated_at` 列，请声明一个[连接行](#defining-join-row-models)。

<a id="defining-join-row-models" name="defining-join-row-models"></a>
## 定义连接行模型

当连接行中保存了用户的角色等级后，管理页面通常需要将用户的每个角色及其对应的等级一并展示出来。要在读取关联模型的同时读取连接行的列，请声明两个结构体。第一个结构体为你使用的每个连接行列定义一个字段；第二个结构体作为关联关系的元素类型，它嵌入了关联模型，并通过带有 `model:"join"` 标签的字段保存连接行：

```go
// models/role.go
package models

import "time"

type Role struct {
	ID   int64  `json:"id"`
	Name string `json:"name"`
}

// Membership is a row of role_user: a user's level in a role.
type Membership struct {
	Level     string    `json:"level"`
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}

// UserRole is one of a user's roles, with its row of role_user.
type UserRole struct {
	Role
	Join Membership `json:"join" model:"join"`
}
```

连接行结构体的字段映射到表列的方式与普通模型字段相同，因此 `CreatedAt` 会读取 `created_at`。只需列出你需要的列即可，也可以把外键列 `user_id` 和 `role_id` 一并作为字段包含进来。

与普通模型一样，`CreatedAt` 和 `UpdatedAt` 字段会启用时间戳功能。当关联关系的写入函数插入连接行时，会自动设置这两列；当更新连接行时，会自动设置 `updated_at`（除非你为该列传入了自定义值）。如果关联字段直接持有普通的 `[]Role`，则表示未声明连接行，因此写入操作不会修改这些时间戳列。

接着将该元素类型指定给关联关系字段。该关联关系仍然会读取 `roles` 表，并使用 `role_user` 作为其连接表：

```go
// models/user.go
type User struct {
	ID int64 `json:"id"`
	// ...

	Roles []UserRole `json:"roles,omitzero" model:"belongs_to_many"`
}
```

<a id="accessing-join-row-attributes" name="accessing-join-row-attributes"></a>
### 访问连接行属性

加载该关联关系时，Laravel 会将每个角色及其连接行一并读取出来。由于 `UserRole` 嵌入了 `Role`，你可以直接读取角色的字段，并通过其 `Join` 字段读取连接行数据：

```go
func Show(r *web.Request) *web.Response {
	user, err := model.Query[models.User]().With("roles").FromRoute(r, "user")
	if err != nil {
		return web.Fail(err)
	}

	for _, role := range user.Roles {
		fmt.Println(role.Name, "as", role.Join.Level)
	}

	return web.JSON(user)
}
```

如果要将角色传给接收 `models.Role` 的函数，或用于 `model.Update` 等写入操作，请传递 `role.Role`。

<a id="querying-join-rows-directly" name="querying-join-rows-directly"></a>
### 直接查询连接行

有时你可能希望获取用户的角色及其连接行，而不需要将角色加载到用户模型中（例如展示长列表的某一页）。此时可以将元素类型传给 `model.Related`。例如，以下查询会按成员关系的创建时间排序，以每页 15 条对用户的角色进行分页，并返回每个角色及其 `Membership`：

```go
roles, err := model.Related[models.UserRole](&user, "roles").
	Latest("role_user.created_at").
	Paginate(r, r.Page(15))
```

该查询会读取 `roles` 表，但其读取方法（例如 `Get`、`First`、`Find`、`ChunkByID` 以及分页器）都会返回 `UserRole` 值。`Find` 会根据角色 ID 读取单个已关联的角色及其连接行，并在用户未持有该角色时返回 `*db.NotFoundError`：

```go
role, err := model.Related[models.UserRole](&user, "roles").Find(r, 2)
```

这适用于所有 `belongs_to_many` 关联关系，包括字段直接为普通 `[]Role` 的关联。因此，如果只有少数页面需要连接行数据，关联字段可以继续保持为 `[]Role`，而 `model.Related[models.Role]` 则用于读取普通角色。

<a id="filtering-and-ordering-by-join-row-columns" name="filtering-and-ordering-by-join-row-columns"></a>
### 按连接行列进行过滤与排序

有时你可能只需要连接行满足特定条件的关联模型，例如用户作为所有者的角色。`belongs_to_many` 关联关系的查询会自动连接连接表，因此只要为连接表的列加上表名前缀（如 `role_user.level`），就可以在查询子句中使用这些列。这适用于 `model.Related` 查询，以及传给 `WithQuery`、`WithCountQuery`、`WhereHas` 和 `WhereDoesntHave` 的函数。例如，以下查询会按从新到旧的顺序加载每位用户的 owner 角色：

```go
users, err := model.Query[models.User]().
	WithQuery("roles", func(q *model.Builder[models.UserRole]) *model.Builder[models.UserRole] {
		return q.WhereEq("role_user.level", "owner").Latest("role_user.created_at")
	}).
	Get(r)
```

要查找担任任意角色所有者的用户，可以在 `WhereHas` 中按连接表的列进行过滤：

```go
owners, err := model.Query[models.User]().
	WhereHas("roles", func(q *model.Builder[models.Role]) *model.Builder[models.Role] {
		return q.WhereEq("role_user.level", "owner")
	}).
	Get(r)
```

要在不加载用户角色的情况下检查单个用户的角色等级（例如在[查询数据库的能力](/go/docs/0.x/authorization#abilities-that-query-the-database)中），可以过滤该关联关系的查询并调用 `Exists`。以下查询用于检查用户是否为 `billing` 角色的所有者：

```go
isOwner, err := model.Related[models.Role](&user, "roles").
	WhereEq("name", "billing").
	WhereEq("role_user.level", "owner").
	Exists(r)
```

Laravel 会将不带表名前缀的列名视为关联模型的列，并与模型字段进行校验；但 Laravel 不会校验连接表的列名，因此拼写错误的连接表列名会在数据库执行查询时报错。

<a id="polymorphic-relationships" name="polymorphic-relationships"></a>
## 多态关联

有时一种模型可能从属于多种不同类型的父模型。例如，你的应用可能允许用户同时对博客文章和视频发表评论。多态关联无需为每种父模型单独维护一张评论表，而是将所有评论都保存在同一张 `comments` 表中。每一行都会记录该评论属于哪种模型，以及该模型的键值。

`comments` 表为父模型保存了一个类型列和一个键列。在该表的数据库迁移中，表结构构造器的 `Morphs` 方法会添加这两个列以及针对这对列的索引：

```go
// database/migrations/2026_11_13_090000_create_comments_table.go
package migrations

import (
	"context"

	"go.laravel.com/schema"
)

func createCommentsTable(ctx context.Context) error {
	return schema.Create(ctx, "comments", func(table *schema.Blueprint) {
		table.ID()
		table.Text("body")
		table.Morphs("commentable")
		table.Timestamps()
	})
}
```

`Morphs("commentable")` 会添加一个字符串类型的 `commentable_type` 列和一个大整数类型的 `commentable_id` 列。当父模型使用 UUID 或 ULID 主键时，请使用 `UUIDMorphs` 或 `ULIDMorphs`；当某一行可能不从属于任何父模型时，请使用对应的 `Nullable` 形式。
<a id="declaring-polymorphic-relationships" name="declaring-polymorphic-relationships"></a>
### 声明多态关联

评论的父级可能是文章或视频，因此评论的关联字段持有一个同时由 `*Post` 和 `*Video` 实现的接口。在 `Comment` 模型旁声明该接口，为接口添加一个未导出的方法，并将该字段标记为 `model:"morph_to"`：

```go
// models/comment.go
package models

import "time"

// Commentable is a model that users comment on: a *Post or a *Video.
type Commentable interface{ commentable() }

type Comment struct {
	ID              int64     `json:"id"`
	Body            string    `json:"body"`
	CommentableType string    `json:"commentable_type"`
	CommentableID   int64     `json:"commentable_id"`
	CreatedAt       time.Time `json:"created_at"`
	UpdatedAt       time.Time `json:"updated_at"`

	Commentable Commentable `json:"commentable,omitzero" model:"morph_to"`
}
```

然后为每个父级模型实现该接口的方法。有了这个方法后，编译器就会拒绝你尝试将任何其他模型设为评论的父级：

```go
// models/post.go
func (*Post) commentable() {}
```

```go
// models/video.go
func (*Video) commentable() {}
```

`morph_to` 字段会读取以该字段命名的两列，因此 `Commentable` 会读取 `commentable_type` 和 `commentable_id`。如果这些列可为空，请将这两个列字段都定义为指针类型，即 `*string` 和 `*int64`。

类型列存储每个模型的多态名称。默认情况下，模型的多态名称是其类型名称的蛇形命名（snake case），因此 `Post` 上的评论会存储 `post`，而 `BlogPost` 上的评论会存储 `blog_post`。因此，重命名 Go 类型会改变其数据行所需的名称。若要保留数据行中已经存储的名称（例如将 `Clip` 重命名为 `Video` 后），可以为模型提供一个 `MorphName` 方法：

```go
// models/video.go
func (Video) MorphName() string { return "clip" }
```

Go 无法列出实现某个接口的类型，因此你需要在 `bootstrap/app.go` 中应用选项的 `Morphs` 字段里列出类型列可能指向的每个模型。每个 `morph_to` 关联都会读取 `Morphs` 中实现了其接口的模型：

```go
// bootstrap/app.go
return laravel.Options{
	// ...
	Morphs: []any{models.Post{}, models.Video{}},
}
```

如果某一行数据的类型列保存了 `Morphs` 中没有任何模型使用的名称，读取该行时将会返回错误并失败。

接下来，在每个父级模型上声明关联的另一端。`morph_many` 字段的 `name` 选项指定关联模型上的 `morph_to` 关联名称，因此 `name=commentable` 指代 `Comment` 的 `Commentable` 字段：

```go
// models/post.go
type Post struct {
	ID    int64  `json:"id"`
	Title string `json:"title"`

	Comments []Comment `json:"comments,omitzero" model:"morph_many,name=commentable"`
	Image    *Image    `json:"image,omitzero" model:"morph_one,name=imageable"`
}
```

当父级模型最多只有一条关联记录时（例如文章的封面图片），`morph_one` 关联遵循与 `morph_many` 相同的模式。在此示例中，`Image` 拥有 `ImageableType` 和 `ImageableID` 字段以及一个名为 `Imageable` 的 `morph_to` 字段，就像 `Comment` 拥有 `Commentable` 一样。

你可以像使用 `has_many` 和 `has_one` 关联一样，将 `morph_many` 和 `morph_one` 关联与 `With`、`Has`、`WhereHas`、`WithCount`、`model.Related` 和 `model.CreateRelated` 配合使用。它们只会读取类型列中保存了父级多态名称的数据行，因此视频的评论绝不会出现在具有相同 ID 的文章下：

```go
post, err := model.Query[models.Post]().With("comments", "image").FromRoute(r, "post")
if err != nil {
	return web.Fail(err)
}

recent, err := model.Related[models.Comment](&post, "comments").Latest("created_at").Limit(10).Get(r)
```

在 `morph_one` 关联上，你还可以使用 [`of_many`](#has-one-of-many) 来选取单条突出的记录，例如文章的最新图片：

```go
LatestImage *Image `json:"latest_image,omitzero" model:"morph_one,name=imageable,of_many=latest"`
```

<a id="loading-polymorphic-relationships" name="loading-polymorphic-relationships"></a>
### 加载多态关联

你可以像加载 `belongs_to` 关联一样，使用 `With` 来加载 `morph_to` 关联。例如，最新评论页面可能会在每条评论下方显示所属文章的标题或视频的名称。由于 `Commentable` 字段持有指向任一种父级模型的指针，请使用类型开关（type switch）来访问具体模型：

```go
func Index(r *web.Request) *web.Response {
	comments, err := model.Query[models.Comment]().
		With("commentable").
		Latest("created_at").
		Limit(50).
		Get(r)
	if err != nil {
		return web.Fail(err)
	}

	for _, comment := range comments {
		switch parent := comment.Commentable.(type) {
		case *models.Post:
			fmt.Println(comment.Body, "on", parent.Title)
		case *models.Video:
			fmt.Println(comment.Body, "on", parent.Name)
		}
	}

	return web.JSON(comments)
}
```

Laravel 会为评论所指向的每种类型各运行一次查询，因此加载 50 条来自文章和视频的评论只需三次查询。如果评论的父级已被删除，该评论加载出的 `Commentable` 为 nil。

每种父级模型都有各自独立的关联，例如文章的作者或视频的频道。若要加载这些关联，请为每个需要加载关联的父级模型调用一次 `WithQuery`。Laravel 只会在对应模型类型的查询上运行各自的函数。以下查询会加载每条评论及其父级，同时加载每篇文章的作者以及每个视频的频道和标签：

```go
comments, err := model.Query[models.Comment]().
	WithQuery("commentable", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.With("user")
	}).
	WithQuery("commentable", func(q *model.Builder[models.Video]) *model.Builder[models.Video] {
		return q.With("channel", "tags")
	}).
	Get(r)
```

点号分隔的名称无法穿透 `morph_to` 关联，因为每种父级模型拥有不同的关联。因此 `With("commentable.user")` 会触发 panic 并提示你改用 `WithQuery`。

你也可以使用 `model.Load`、`model.LoadMany` 和 `model.LoadManyMissing`，将 `morph_to` 关联加载到已获取的评论中。若要查找某条评论的父级而不将其加载到评论中，请将该评论的类型列和键列传给 [`model.FindMorph`](#writing-polymorphic-relationships)：

```go
parent, err := model.FindMorph[models.Commentable](r, comment.CommentableType, comment.CommentableID)
```

`morph_to` 关联指向单个模型，因此 `WithCount("commentable")` 会触发 panic。若要检查评论的父级是否存在，请改用 `Has` 进行过滤。

<a id="filtering-polymorphic-relationships" name="filtering-polymorphic-relationships"></a>
### 按关联指向的模型过滤

你可以像按其他关联过滤一样，按 `morph_to` 关联进行过滤。`Has("commentable")` 会保留父级仍然存在的评论，而 `DoesntHave("commentable")` 会保留父级不存在的评论。若要按父级的列进行过滤，请向 `WhereHas` 传入一个接收单个父级模型构造器的函数。随后 `WhereHas` 只会保留该类型模型上的评论。例如，以下查询会查找标题中提及 Go 的文章下的评论，并跳过所有视频下的评论：

```go
aboutGo, err := model.Query[models.Comment]().
	WhereHas("commentable", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereLike("title", "%Go%", false)
	}).
	Get(r)
```

若要在一次查询中匹配多种类型的父级，请使用 `OrWhereHas` 连接第二个 `WhereHas`。例如，以下查询会查找标题中提及 Go 的文章下的评论以及名称中提及 Go 的视频下的评论：

```go
aboutGo, err := model.Query[models.Comment]().
	WhereHas("commentable", func(q *model.Builder[models.Post]) *model.Builder[models.Post] {
		return q.WhereLike("title", "%Go%", false)
	}).
	OrWhereHas("commentable", func(q *model.Builder[models.Video]) *model.Builder[models.Video] {
		return q.WhereLike("name", "%Go%", false)
	}).
	Get(r)
```

若要查找已有模型实例上的评论，请将该父级模型传入 `WhereBelongsTo`。它会同时比较类型列和键列，因此具有相同 ID 的视频不会被错误匹配：

```go
comments, err := model.Query[models.Comment]().WhereBelongsTo("commentable", &post).Get(r)
```

`model.Related[models.Comment](&post, "comments")` 可以从父级这一侧读取相同的数据行。

若要在手头没有模型实例时按父级类型过滤，可以将类型列与 `model.MorphName` 返回的多态名称进行比较。以下查询会查找视频下的所有评论：

```go
onVideos, err := model.Query[models.Comment]().
	WhereEq("commentable_type", model.MorphName[models.Video]()).
	Get(r)
```

<a id="writing-polymorphic-relationships" name="writing-polymorphic-relationships"></a>
### 写入多态关联

当你[通过父级的关联创建评论](#creating-related-models)时，Laravel 会同时设置类型列和键列。例如，以下代码会在一篇文章下创建一条评论：

```go
comment := models.Comment{Body: form.Body}
if err := model.CreateRelated(r, &post, "comments", &comment); err != nil {
	return web.Fail(err)
}
```

若要直接设置父级，请将任意实现了该接口的模型传给 `model.Associate`。它会设置类型列和键列，并将父级的副本放入 `Commentable` 字段中，因此之后读取 `comment.Commentable` 不会触发查询：

```go
comment := models.Comment{Body: "Great video!"}
model.Associate(&comment, "commentable", &video)

if err := model.Create(r, &comment); err != nil {
	return web.Fail(err)
}
```

若要将评论移动到另一个父级下，只需关联新的父级，然后通过 `model.Save(r, &comment)` 保存该评论。

有时表单会指定父级。例如，图片的编辑表单可能允许用户从列表中选择拥有该图片的文章或用户。此时可以将父级的类型和键作为表单字段接收，并使用 `model.FindMorph` 查找父级。它的类型参数是 `morph_to` 关联的接口，并且它只会查找 `Morphs` 中实现了该接口的模型：

```go
type ImageOwner struct {
	ImageableType string `json:"imageable_type"`
	ImageableID   int64  `json:"imageable_id"`
}

func (f *ImageOwner) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.ImageableType, rule.Required, rule.In("post", "user")),
		rule.Field(&f.ImageableID, rule.Required),
	)
}

func UpdateOwner(r *web.Request) *web.Response {
	image, err := model.FromRoute[models.Image](r, "image")
	if err != nil {
		return web.Fail(err)
	}

	form, err := r.Validate[ImageOwner]()
	if err != nil {
		return web.Fail(err)
	}

	owner, err := model.FindMorph[models.Imageable](r, form.ImageableType, form.ImageableID)
	if err != nil {
		return web.Fail(err)
	}

	model.Associate(&image, "imageable", owner)

	if err := model.Save(r, &image); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

如果该类型未匹配到该接口的任何模型，或者该模型中不存在具有该键值的数据行，`FindMorph` 会返回 `*db.NotFoundError`。将该错误传给 `web.Fail` 将返回 404 响应。

<a id="many-to-many-polymorphic-relationships" name="many-to-many-polymorphic-relationships"></a>
### 多对多多态关联

标签是多对多多态关联的常见应用场景。例如，一篇文章可以有多个标签，一个视频也可以有多个标签，而每个标签又可以同时关联到多篇文章和多个视频。一张 `taggables` 关联表保存了所有的关联关系。每一行都包含标签的键，以及该标签所关联模型的类型和键：

```go
func createTaggablesTable(ctx context.Context) error {
	return schema.Create(ctx, "taggables", func(table *schema.Blueprint) {
		table.ForeignID("tag_id").Constrained().CascadeOnDelete()
		table.Morphs("taggable")

		table.Unique("tag_id", "taggable_type", "taggable_id")
	})
}
```

每个可被标记的模型都会声明一个 `morph_to_many` 关联，而 `Tag` 模型则会为它所标记的每种类型分别声明一个 `morphed_by_many` 关联。`name` 选项是关联表中类型列和键列的前缀，因此 `name=taggable` 会读取 `taggable_type` 和 `taggable_id`：

```go
// models/post.go
Tags []Tag `json:"tags,omitzero" model:"morph_to_many,name=taggable"`
```

```go
// models/tag.go
type Tag struct {
	ID   int64  `json:"id"`
	Name string `json:"name"`

	Posts  []Post  `json:"posts,omitzero" model:"morphed_by_many,name=taggable"`
	Videos []Video `json:"videos,omitzero" model:"morphed_by_many,name=taggable"`
}
```

默认情况下，关联表的名称是 `name` 的复数形式，因此 `taggable` 会变为 `taggables`。标签的列名是标签模型名称的蛇形命名后接 `_id`，因此 `Tag` 会读取 `tag_id`。如果你的表或列使用了其他名称，请设置 `table`，并在 `morph_to_many` 上设置 `related_column` 或在 `morphed_by_many` 上设置 `parent_column`。这些关联的每一端都在其字段中明确指明了模型类型，因此它们不需要接口，也不需要在 `Morphs` 中注册条目。

这些关联的工作方式与 [`belongs_to_many`](#belongs-to-many) 关联相同，包括使用[持有连接行](#defining-join-row-models)的元素类型。它们只会读取保存了当前模型多态名称的连接行。`model.Attach`、`Detach`、`Sync`、`Toggle`、`UpdateJoinRow` 和 `CreateRelated` 会自动为你写入 `taggable_type` 列，因此同步文章的标签绝不会影响到视频的标签：

```go
if _, err := model.Sync(r, &post, "tags", form.TagIDs); err != nil {
	return web.Fail(err)
}

if err := model.Attach(r, &video, "tags", tag.ID); err != nil {
	return web.Fail(err)
}
```

<a id="serializing-relationships" name="serializing-relationships"></a>
## 序列化关联

当你将模型作为 JSON 返回时（例如通过 `web.JSON` 或在 [Inertia](/go/docs/0.x/inertia) props 中），每个已加载的关联都会以其字段的 `json` 名称进行编码。这样页面无需单独定义响应结构体就能获取关联模型。由于未加载的关联为 nil，`json` 标签中的 `omitzero` 会将其省略，从而使响应仅包含你已加载的关联：

```go
func Show(r *web.Request) *web.Response {
	user, err := model.Query[models.User]().With("posts").FromRoute(r, "user")
	if err != nil {
		return web.Fail(err)
	}

	return web.JSON(user)
}
```

该处理器会返回用户以及已加载的 `posts` 数组。不包含任何模型的已加载关联会编码为 `[]`：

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

没有关联模型的已加载 `belongs_to` 或 `has_one` 关联同样为 nil，因此 `omitzero` 也会将其省略。如果不加 `omitzero`，每个未加载的关联都会编码为 `null`。关联模型遵循与你所返回模型相同的[序列化规则](/go/docs/0.x/models#serializing-models)，因此关联模型中标记为 `json:"-"` 的字段会保留在服务端。

#### 序列化聚合值

计数或聚合值会以其字段的 `json` 名称（例如 `comments_count` 或 `posts_votes`）与模型的列一同进行编码：

```json
{
	"id": 1,
	"title": "Hello",
	"comments_count": 3
}
```

由于 `*int` 和 `*bool` 等指针字段在查询加载前保持为 nil，`omitzero` 会将未加载的计数和聚合值从 JSON 响应中省略。已加载的零计数值仍会编码为 `"comments_count": 0`，而没有关联模型的已加载存在性检查仍会编码为 `"has_posts": false`。如果你改为将聚合字段声明为普通的 `int` 或 `bool`，未加载该字段的查询仍会向客户端发送 `0` 或 `false`，而加上 `omitzero` 则会把已加载的 `0` 和 `false` 值也一并省略。

#### 序列化连接行

当关联的元素类型[持有连接行](#defining-join-row-models)时，每个关联模型都会连同其连接行一起编码，该连接行嵌套在连接行字段的 `json` 名称（例如 `join`）下：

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
				"created_at": "2026-11-10T09:00:00Z",
				"updated_at": "2026-11-10T09:00:00Z"
			}
		}
	]
}
```

#### 序列化多态关联

已加载的 `morph_to` 关联会直接编码为它所持有的模型，而不会额外附带标明模型类型的字段。若要判断父级是哪种模型，请读取评论的类型列，例如视频对应的 `"commentable_type": "clip"`：

```json
{
	"id": 4,
	"body": "Great video!",
	"commentable_type": "clip",
	"commentable_id": 1,
	"commentable": {
		"id": 1,
		"name": "Intro"
	}
}
```
