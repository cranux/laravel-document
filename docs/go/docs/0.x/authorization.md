# 授权

- [简介](#introduction)
- [编写策略](#writing-policies)
    - [策略响应](#denying-with-a-message)
    - [无记录的权限](#abilities-without-a-record)
    - [访客](#guests)
    - [允许管理员执行所有操作](#allowing-administrators-everything)
    - [查询数据库的权限](#abilities-that-query-the-database)
- [检查权限](#checking-abilities)
    - [传递更多参数](#passing-more-arguments)
    - [表单授权](#authorizing-a-form)
    - [检查非用户类型](#checking-types-other-than-users)
- [向前端共享权限](#sharing-abilities-with-the-frontend)
    - [在视图中](#sharing-abilities-in-views)
    - [通过 Inertia](#sharing-abilities-with-inertia)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

虽然[身份验证](/go/docs/0.x/authentication)用于识别当前用户是谁，但授权决定了他们被允许执行哪些操作。例如，在博客应用中，任何用户都可以阅读已发布的文章，而只有文章作者才能编辑或删除它。

Laravel 将授权规则组织到策略（policy）中。策略是一组函数，每个函数对应一项权限（例如更新或删除文章），且每个函数都返回一个用于针对给定用户做出判断的 `auth.Ability`。由于在检查权限时会直接调用策略函数本身，因此拼写错误的名称或类型不匹配的记录都会在应用编译时被捕获：

```go
if err := auth.Authorize(r, policies.UpdatePost(&post)); err != nil {
	return web.Fail(err)
}
```

<a id="writing-policies" name="writing-policies"></a>
## 编写策略

将你的策略放在 `policies` 包中，并为每个模型分别创建一个单独的文件。每个函数接收做出判断所需的记录，并返回一个 `auth.Ability`。该权限函数接收已登录的用户，并返回 `nil` 以允许该操作，或返回一个拒绝结果以拒绝该操作。

例如，假设每个 `Post` 模型都存储了其作者的 `UserID`。下面这个位于 `policies/post.go` 中的策略只允许作者本人更新或删除文章：

```go
package policies

import (
	"go.laravel.com/auth"

	"app/models"
)

func UpdatePost(post *models.Post) auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(user.ID == post.UserID)
	}
}

func DeletePost(post *models.Post) auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(user.ID == post.UserID)
	}
}
```

当参数为 true 时，`auth.Allow` 返回 `nil`，否则返回一个拒绝结果。无需任何注册步骤：无论你在哪里检查权限，只需导入 `policies` 包即可。

根据所允许的操作及对应的模型来命名每个函数。常见的命名有 `ViewAnyPost`、`ViewPost`、`CreatePost`、`UpdatePost`、`DeletePost`、`RestorePost` 和 `ForceDeletePost`，但你也可以添加应用所需的任何权限。

由于策略只是一组普通函数，执行相同检查的权限可以在同一个文件中共享一个未导出的辅助函数：

```go
func UpdatePost(post *models.Post) auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(ownsPost(user, post))
	}
}

func DeletePost(post *models.Post) auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(ownsPost(user, post))
	}
}

func ownsPost(user *models.User, post *models.Post) bool {
	return user.ID == post.UserID
}
```

<a id="denying-with-a-message" name="denying-with-a-message"></a>
### 策略响应

当 `auth.Allow` 拒绝某项操作时，用户会收到 `403` 状态码和默认消息 "This action is unauthorized."。如果你想改为返回自定义的拒绝消息，可以返回带有该消息的 `auth.Deny`，或者返回 `nil` 以允许该操作：

```go
func UpdatePost(post *models.Post) auth.Ability[models.User] {
	return func(user *models.User) error {
		if user.ID != post.UserID {
			return auth.Deny("You do not own this post.")
		}

		return nil
	}
}
```

当你想对未授权用户隐藏某条记录是否存在（例如另一个团队的私有项目）时，可以返回 `auth.DenyAsNotFound()`，它会响应 `404` 状态码而不是 `403`：

```go
func ViewProject(project *models.Project) auth.Ability[models.User] {
	return func(user *models.User) error {
		if user.TeamID != project.TeamID {
			return auth.DenyAsNotFound()
		}

		return nil
	}
}
```

如果你需要完全不同的 HTTP 状态码，可以调用 `auth.DenyWithStatus`，它会响应指定的状态码及其标准状态文本，例如 `401` 对应 "Unauthorized"：

```go
return auth.DenyWithStatus(401)
```

<a id="abilities-without-a-record" name="abilities-without-a-record"></a>
### 无记录的权限

有些权限尚不涉及具体记录，例如创建文章。这类函数不接收任何参数。下面这个函数允许用户在验证电子邮箱后创建文章：

```go
func CreatePost() auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(user.EmailVerifiedAt != nil)
	}
}
```

不涉及特定模型的权限（例如查看管理后台）应放在单独的文件中，例如 `policies/admin.go`。例如，假设你的用户拥有一个 `IsAdmin` 字段：

```go
package policies

import (
	"go.laravel.com/auth"

	"app/models"
)

func ViewAdminDashboard() auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(user.IsAdmin)
	}
}
```

<a id="guests" name="guests"></a>
### 访客

默认情况下，Laravel 会直接拒绝访客执行 `auth.Ability` 而不会运行它，因此该权限函数始终会收到一个非空用户。如果你想自己针对访客做判断，请改为返回 `auth.GuestAbility`，对于未登录的访问者，它将接收 `nil`。例如，假设文章有一个 `Published` 字段，任何人都可查看已发布的文章，而只有作者才能查看草稿：

```go
func ViewPost(post *models.Post) auth.GuestAbility[models.User] {
	return func(user *models.User) error {
		return auth.Allow(post.Published || user != nil && user.ID == post.UserID)
	}
}
```

<a id="allowing-administrators-everything" name="allowing-administrators-everything"></a>
### 允许管理员执行所有操作

有时你可能需要让管理员能够执行策略所涵盖的所有操作。与其在每个权限中都检查 `IsAdmin`，不如在同一个文件中编写一个函数，用该检查包装权限函数，然后包装管理员始终可以执行的每项权限：

```go
func orAdmin(ability auth.Ability[models.User]) auth.Ability[models.User] {
	return func(user *models.User) error {
		if user.IsAdmin {
			return nil
		}

		return ability(user)
	}
}

func UpdatePost(post *models.Post) auth.Ability[models.User] {
	return orAdmin(func(user *models.User) error {
		return auth.Allow(user.ID == post.UserID)
	})
}
```

包装器会在被包装的权限之前运行，并通过以下三种方式之一做出决定：

- 返回 `nil` 会立即授予权限，而不再运行被包装的权限。
- 返回一个拒绝结果（例如对被封禁的用户返回 `auth.Deny("Your account is suspended.")`）会立即拒绝权限。
- 调用被包装的权限，让其自行做出判断。

由于 Laravel 会在 `auth.Ability` 运行之前就拒绝访客，因此 `orAdmin` 永远不会收到 `nil` 用户。而 `auth.GuestAbility` 需要自己的包装器，且必须先检查 `nil`。

如果管理员可以执行除少数操作（例如永久删除文章）之外的所有操作，只需不要在这些权限上使用 `orAdmin` 即可：

```go
func ForceDeletePost(post *models.Post) auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(user.ID == post.UserID)
	}
}
```

<a id="abilities-that-query-the-database" name="abilities-that-query-the-database"></a>
### 查询数据库的权限

当授权检查需要查询数据库时，请将 `context.Context` 作为策略函数的第一个参数，并使用它来执行查询。例如，下面这个策略只允许作者在文章没有评论时删除该文章：

```go
package policies

import (
	"context"

	"go.laravel.com/auth"
	"go.laravel.com/model"

	"app/models"
)

func DeletePost(ctx context.Context, post *models.Post) auth.Ability[models.User] {
	return func(user *models.User) error {
		if user.ID != post.UserID {
			return auth.Deny("You do not own this post.")
		}

		commented, err := model.Query[models.Comment]().Where("post_id", "=", post.ID).Exists(ctx)
		if err != nil {
			return err
		}

		if commented {
			return auth.Deny("You can't delete a post with comments.")
		}

		return nil
	}
}
```

处理器会将 `r` 作为上下文（Context）传入，例如 `policies.DeletePost(r, &post)`。如果权限返回了一个并非授权拒绝的错误（例如数据库查询失败），Laravel 会以 `500` 服务器错误使请求失败，而不会将其视为授权拒绝。

<a id="checking-abilities" name="checking-abilities"></a>
## 检查权限

编写好策略后，你可以在处理器中使用 `auth.Authorize` 或 `auth.Can` 检查其权限，并传入请求以及策略函数返回的权限。

在下面的示例中，处理器使用 [`model.FromRoute`](/go/docs/0.x/models#finding-a-model-from-a-route) 查找文章。只有可以更新该文章的用户才能看到其编辑页面，而文章详情页会告知前端是否显示 **Delete** 按钮：

```go
package posts

import (
	"go.laravel.com/auth"
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
	"app/policies"
)

func Edit(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	if err := auth.Authorize(r, policies.UpdatePost(&post)); err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Edit", inertia.Props{"post": post})
}

func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	canDelete, err := auth.Can(r, policies.DeletePost(&post))
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Show", inertia.Props{"post": post, "canDelete": canDelete})
}
```

当用户被允许执行操作时，`auth.Authorize` 返回 `nil`，否则返回拒绝结果，因此将其错误传递给 `web.Fail` 会响应[该拒绝结果的状态码和消息](#denying-with-a-message)。`auth.Can` 返回一个 `bool`，以便你自行分支处理；它仅在发生故障（例如查询失败）时返回错误，绝不会因授权拒绝而返回错误。

对于不接收记录的权限（例如 `CreatePost`），调用策略函数时不传入参数即可：

```go
func Create(r *web.Request) *web.Response {
	if err := auth.Authorize(r, policies.CreatePost()); err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Create")
}
```

这两个函数都会像 [`auth.User`](/go/docs/0.x/authentication#retrieving-the-logged-in-user) 一样从上下文（Context）中读取用户，因此它们在访客可访问的路由上表现一致。除非该权限是一个 [`GuestAbility`](#guests)，否则访客从 `auth.Authorize` 会得到 `403`，从 `auth.Can` 会得到 `false`。你的处理器所调用的其他函数也可以使用它接收到的 `ctx` 来检查权限，例如 `auth.Authorize(ctx, policies.UpdatePost(&post))`。

<a id="passing-more-arguments" name="passing-more-arguments"></a>
### 传递更多参数

策略函数可以接收做出判断所需的任意数量的记录。例如，假设只有当 `Category` 未被锁定时，作者才能将文章移动到该分类中：

```go
func MovePost(post *models.Post, category *models.Category) auth.Ability[models.User] {
	return func(user *models.User) error {
		return auth.Allow(user.ID == post.UserID && !category.Locked)
	}
}
```

检查权限时，按照函数参数的顺序传入这些记录：

```go
if err := auth.Authorize(r, policies.MovePost(&post, &category)); err != nil {
	return web.Fail(err)
}
```

<a id="authorizing-a-form" name="authorizing-a-form"></a>
### 表单授权

[表单类型](/go/docs/0.x/validation#authorizing-the-request)可以自行对传入请求进行授权，这样每个验证该表单的处理器都会检查相同的权限，无需再手动调用 `auth.Authorize`。为表单类型添加一个 `Authorize` 方法即可。当权限需要模型时（例如 `/posts/{post}` 路由上的文章），从路由中查找该模型并返回 `auth.Authorize` 的结果：

```go
package posts

import (
	"go.laravel.com/auth"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
	"app/policies"
)

type UpdatePost struct {
	Title string `json:"title"`
}

func (UpdatePost) Authorize(r *web.Request) error {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return err
	}

	return auth.Authorize(r, policies.UpdatePost(&post))
}

func (f *UpdatePost) Rules() validation.Rules {
	return validation.For(f, rule.Field(&f.Title, rule.Required, rule.Max(255)))
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[UpdatePost]()
	if err != nil {
		return web.Fail(err)
	}

	// Only users who may update the post get here, with a valid form.Title...

	return web.Redirect("/posts/" + r.PathValue("post"))
}
```

`r.Validate` 会在验证输入之前先为当前用户调用 `Authorize`。无权更新文章的用户将直接收到拒绝响应，而不是表单验证错误。

<a id="checking-types-other-than-users" name="checking-types-other-than-users"></a>
### 检查非用户类型

权限也可以针对用户以外的类型做出判断，例如套餐限制了可拥有项目数量的团队。只需在编写权限时用该类型代替用户即可：

```go
func CreateProject() auth.Ability[models.Team] {
	return func(team *models.Team) error {
		return auth.Allow(team.ProjectsCount < team.ProjectLimit)
	}
}
```

`auth.Authorize` 和 `auth.Can` 只检查当前已登录的用户，因此要检查团队权限，请直接传入该团队并调用该权限函数。权限会返回其拒绝结果，从而响应 `403` 及对应消息，例如在路由 `/teams/{team}/projects` 的处理器中：

```go
func Store(r *web.Request) *web.Response {
	team, err := model.FromRoute[models.Team](r, "team")
	if err != nil {
		return web.Fail(err)
	}

	if err := policies.CreateProject()(&team); err != nil {
		return web.Fail(err)
	}

	// ...
}
```

你也可以调用 `auth.AuthorizeFor(&team, policies.CreateProject())` 来获取相同的拒绝错误（会将 `nil` 主体当作访客处理），或者如果你更希望获得一个 `bool`，可以调用 `auth.Allows(&team, policies.CreateProject())`。这两个函数同样可以用于检查非当前登录用户的其他用户，例如团队中的每位成员。

处理器之外的代码可以通过传入接收到的用户参数来调用权限函数，就像上面的处理器传入团队那样。这样一来，该检查在任务或命令中也能像在处理器中一样正常工作：

```go
func Publish(ctx context.Context, author *models.User, post *models.Post) error {
	if err := policies.UpdatePost(post)(author); err != nil {
		return err
	}

	return model.Update(ctx, post, db.Values{"published_at": date.Now(ctx)})
}
```

<a id="sharing-abilities-with-the-frontend" name="sharing-abilities-with-the-frontend"></a>
## 向前端共享权限

你的页面通常需要知道用户可以执行哪些操作，以便向没有编辑权限的用户隐藏 **Edit** 按钮。在服务端检查权限，并将结果传递给视图或 Inertia 页面。

<a id="sharing-abilities-in-views" name="sharing-abilities-in-views"></a>
### 在视图中

在服务端渲染的[视图](/go/docs/0.x/views)中，在按钮所在位置将权限传递给 `can` 函数。`cannot` 则执行相反的判断。视图只能调用你提供给它的函数，因此请按照模板指南中[用户与权限](/go/docs/0.x/templates#users-and-abilities)一节的说明，将策略函数添加到 `bootstrap/app.go` 的 `ViewFuncs` 中。随后在模板中根据权限进行分支渲染：

```html
{{if can (updatePost .Post)}}
    <a href="{{route "posts.edit" "post" .Post.ID}}">Edit</a>
{{end}}
```

<a id="sharing-abilities-with-inertia" name="sharing-abilities-with-inertia"></a>
### 通过 Inertia

使用 [Inertia](/go/docs/0.x/inertia) 时，在处理器中检查权限并将结果作为 props 传递：

```go
func Show(r *web.Request) *web.Response {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return web.Fail(err)
	}

	canUpdate, err := auth.Can(r, policies.UpdatePost(&post))
	if err != nil {
		return web.Fail(err)
	}

	canDelete, err := auth.Can(r, policies.DeletePost(&post))
	if err != nil {
		return web.Fail(err)
	}

	return inertia.Render("Posts/Show", inertia.Props{
		"post": post,
		"can":  map[string]bool{"update": canUpdate, "delete": canDelete},
	})
}
```

对于每个页面都需要用到的权限（例如用户是否可以创建文章），可以在 `bootstrap/app.go` 中通过 Inertia 中间件的 [`share`](/go/docs/0.x/inertia#shared-data) 函数返回。带点号的键会被添加到共享的 `auth` prop 中，与 `auth.user` 并列：

```go
func share(r *web.Request) (inertia.Props, error) {
	canCreatePosts, err := auth.Can(r, policies.CreatePost())
	if err != nil {
		return nil, err
	}

	return inertia.Props{
		"name":                         config.From(r).App.Name,
		"auth.user":                    models.CurrentUser(r),
		"auth.permissions.post.create": canCreatePosts,
	}, nil
}
```

隐藏按钮并不能保护接口端点，因此执行该操作的处理器仍然必须调用 `auth.Authorize`。

<a id="testing" name="testing"></a>
## 测试

要测试处理器的授权逻辑，可以使用 [`ActingAs`](/go/docs/0.x/authentication#testing) 以不同用户的身份发送请求，并检查各自的响应。下面的测试预期使用来自[策略响应](#denying-with-a-message)一节中的 `UpdatePost` 权限：

```go
package feature_test

import (
	"strconv"
	"testing"

	"go.laravel.com/model"

	"app/database/factories"
	"app/models"
	"app/tests"
)

func TestOnlyTheAuthorMayUpdateAPost(t *testing.T) {
	client := tests.New(t)
	author := client.Create(factories.User)
	other := client.Create(factories.User)

	post := models.Post{UserID: author.ID, Title: "Hello", Published: true}
	if err := model.Create(client.Context(), &post); err != nil {
		t.Fatal(err)
	}

	path := "/posts/" + strconv.FormatInt(post.ID, 10)

	client.ActingAs(&other).PutJSON(path, map[string]string{"title": "Goodbye"}).
		AssertForbidden().
		AssertJSONPath("message", "You do not own this post.")

	client.ActingAs(&author).PutJSON(path, map[string]string{"title": "Goodbye"}).
		AssertRedirect(path)
}
```

由于权限是普通函数，因此单元测试也可以直接使用测试中构造的记录来调用它，例如 `policies.UpdatePost(&post)(&user)`。诸如 `orAdmin` 之类的包装器在直接调用时同样会运行。
