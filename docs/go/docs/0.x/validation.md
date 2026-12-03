# 验证

- [简介](#introduction)
- [验证快速入门](#validation-quickstart)
    - [定义输入](#defining-the-input)
    - [处理请求](#handling-the-request)
    - [可选字段](#optional-fields)
    - [请求可省略的字段](#fields-a-request-may-leave-out)
    - [转换输入字段](#transforming-input-fields)
    - [在字段首次失败时停止](#bail)
    - [验证响应](#validation-responses)
- [显示错误与旧输入](#errors-and-old-input)
    - [包含多个表单的页面](#pages-with-several-forms)
- [请求中的授权与规则](#request-hooks)
    - [授权请求](#authorizing-the-request)
    - [从请求中添加规则](#adding-rules-from-the-request)
- [在处理器中验证](#validating-in-a-handler)
    - [在处理器中添加规则](#adding-rules-in-the-handler)
    - [验证后添加错误](#adding-errors-after-validation)
- [可用规则](#rules)
    - [文本与选项](#text-and-choices)
    - [大小与数字](#sizes-and-numbers)
    - [日期与时间](#dates-and-times)
    - [格式](#formats)
    - [存在性与接受](#presence-and-acceptance)
    - [数据库记录](#database-records)
    - [密码](#passwords)
    - [当前密码](#current-password)
    - [文件](#files)
- [条件规则](#conditional-rules)
- [嵌套对象](#nested-objects)
- [验证列表](#validating-lists)
    - [包含与唯一值](#contains-and-distinct)
- [自定义消息与标签](#custom-messages-and-labels)
- [自定义规则](#custom-rules)
    - [查询数据库](#querying-the-database)
- [无请求时验证数据](#validating-data-without-a-request)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

验证允许你在使用应用接收到的输入之前对其进行检查。例如，注册表单应当包含电子邮箱地址，而 API 客户端不应能够订购 `-3` 件商品。在 Laravel 中，你可以将预期输入描述为一个 Go 结构体，并为其字段赋予规则。你的处理器只需一次调用即可从请求中填充该结构体，并且仅当输入通过所有规则时才会继续执行。如果未能通过，Laravel 会将用户重定向回表单并向其显示需要修正的内容。而 API 客户端则会收到列出错误的 JSON 响应。

Laravel 内置了针对文本、数字、日期、诸如电子邮箱地址等格式、文件以及数据库记录的规则，你也可以编写自己的规则。为了了解各部分如何协同工作，让我们来看一个验证表单的完整示例。

<a id="validation-quickstart" name="validation-quickstart"></a>
## 验证快速入门

例如，假设你的应用允许用户撰写博客文章。在 `routes/web.go` 中，一个路由用于显示新建文章的表单，另一个路由则在用户提交表单后保存该文章：

```go
package routes

import (
	"go.laravel.com/config"
	"go.laravel.com/routing"

	"app/handlers/posts"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/posts/create", posts.Create).Name("posts.create")
	route.Post("/posts", posts.Store).Name("posts.store")
}
```

<a id="defining-the-input" name="defining-the-input"></a>
### 定义输入

接下来，在存放文章处理器的包中，使用带有 `json` 标签的结构体来描述表单输入，就像使用 [`r.Bind`](/go/docs/0.x/requests#retrieving-input) 时那样。然后为该结构体添加一个 `Rules` 方法，使用 `validation.For` 和 `rule.Field` 为其字段附加规则：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"

	"app/models"
)

type StorePost struct {
	Title string `json:"title"`
	Body  string `json:"body"`
}

func (f *StorePost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(255), model.Unique[models.Post]()),
		rule.Field(&f.Body, rule.Required),
	)
}
```

Laravel 会按照你编写的顺序检查每个字段的规则，并在读取输入和报告错误时将每个字段指针匹配到其对应的 `json` 标签名称。由于每个字段都是通过其结构体指针（`&f.Title`）引用的，拼写错误的字段名将无法通过编译。要了解更多可用规则，请查看[可用规则](#rules)。

你不需要为字段的 Go 类型编写规则，因为 Laravel 会为你检查类型。`string` 字段仅接受文本，而 `int` 字段仅接受整数。例如，`age=abc` 会失败并提示“The age field must be an integer.”，且该字段的其他规则不会运行。

<a id="handling-the-request" name="handling-the-request"></a>
### 处理请求

现在，在你的 `Store` 处理器中使用该结构体的类型调用 `r.Validate`。`Validate` 会从请求中填充结构体，并根据规则检查输入。如果输入未通过验证，`Validate` 会返回一个错误，你可以原封不动地将其传递给 `web.Fail`：

```go
package posts

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StorePost]()
	if err != nil {
		return web.Fail(err)
	}

	post := models.Post{Title: form.Title, Body: form.Body}
	if err := model.Create(r, &post); err != nil {
		return web.Fail(err)
	}

	return web.RedirectRoute("posts.show", "post", post.ID)
}
```

只有当输入符合结构体并通过所有规则时，`Store` 处理器的其余部分才会执行。否则，`web.Fail` 会携带错误信息将用户送回表单页面，且你的处理器永远不会创建该文章。

请自行将允许的每个字段复制到模型中，就像此处理器对 `Title` 和 `Body` 所做的那样。你编写的结构体字面量列出了请求唯一可以设置的列，因此用户无法通过在表单中添加 `is_admin=1` 来修改你从未向他们展示的列。切勿直接将输入验证到模型结构体本身中，因为那样请求可能会设置模型的每一个字段。要了解更多信息，请查看模型指南中关于[从表单获取值](/go/docs/0.x/models#taking-values-from-a-form)的章节。

<a id="optional-fields" name="optional-fields"></a>
### 可选字段

如果用户可以留空某个字段（例如文章摘要），请省略 `rule.Required`。在验证运行之前，Laravel 默认的 `TrimStrings` 和 `ConvertEmptyStrings` [中间件](/go/docs/0.x/middleware#laravels-default-middleware)会将空的文本输入转换为 `null`。如果用户确实填写了该字段，该字段的其他规则仍会检查其值：

```go
type StorePost struct {
	Title   string  `json:"title"`
	Excerpt *string `json:"excerpt"`
}

func (f *StorePost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(255)),
		rule.Field(&f.Excerpt, rule.Max(500)),
	)
}
```

普通规则（例如 `Max` 和 `Date`）会跳过缺失、空白或为 `null` 的字段。当空值应当导致验证失败时，请添加 `rule.Required`。如果你的处理器需要区分用户留空的字段与空字符串，请像 `Excerpt` 一样将该字段声明为指针。当用户留空该字段时，该指针为 `nil`。

<a id="fields-a-request-may-leave-out" name="fields-a-request-may-leave-out"></a>
### 请求可省略的字段

指针无法区分请求省略的字段与发送为空的字段。HTML 表单会发送所有字段，因此这通常没有问题。但 JSON `PATCH` 请求或仅发送已更改内容的 Inertia 表单会省略用户未触及的字段。在这些场景中，缺失字段通常意味着“保留当前值”，而 `null` 则意味着“清除该值”。

请将这些字段声明为 `validation.Sometimes[T]`。当请求省略某个字段时，其 `Present` 为 `false`，验证会跳过该字段的所有规则（包括 `rule.Required`）。当请求发送了该字段时，`Present` 为 `true`，`Value` 保存所发送的值，其规则也会照常运行：

```go
package profile

import (
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type EditProfile struct {
	Name validation.Sometimes[string]  `json:"name"`
	Bio  validation.Sometimes[*string] `json:"bio"`
}

func (f *EditProfile) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
		rule.Field(&f.Bio, rule.Max(1000)),
	)
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[EditProfile]()
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	if err := model.Update(r, user, db.Values{
		"name": form.Name,
		"bio":  form.Bio,
	}); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

| 请求内容 | `Name` | `Bio` |
| --- | --- | --- |
| 省略两个字段 | 不存在 | 不存在 |
| 将 `name` 发送为 `"Taylor"` | 存在，`"Taylor"` | 不存在 |
| 将 `bio` 发送为 `null` 或空白 | 不存在 | 存在，`nil` |
| 将 `name` 发送为 `null` 或空白 | 失败："The name field is required." | 不存在 |

因此，在 `Sometimes` 字段上使用 `rule.Required` 意味着“如果发送了，则不能为空”。无法容纳 `null` 的字段（例如 `Sometimes[int]` 类型的数量字段）在请求发送 `null` 时会按必填失败处理，因为否则规则会跳过 `null`，从而导致你的处理器写入一个未经 `Min` 检查的 `0`。如果 `null` 应当清除该字段，请像 `Bio` 一样将其声明为指针。你可以直接将 `Sometimes` 字段传入 [`db.Values`](/go/docs/0.x/models#updating-only-the-fields-a-request-sends)：Laravel 会写入请求发送的字段，并跳过未发送的字段。当你需要自行检查字段时，`Get` 会返回其值以及请求是否发送了该字段。当 `Sometimes` 字段持有结构体时，缺失该字段也会跳过该结构体的规则，因此只有当请求发送了 `address` 时，`Address` 的规则才会生效。

<a id="transforming-input-fields" name="transforming-input-fields"></a>
### 转换输入字段

有时你会希望在验证或存储之前规范化字段的大小写，例如将电子邮箱地址转换为小写以便无论用户如何输入都能与数据库唯一索引匹配，或者将国家代码和优惠券代码转换为大写。你可以在输入结构体的任意字符串字段上添加 `transform:"lowercase"` 或 `transform:"uppercase"` 标签：

```go
package auth

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"

	"app/models"
)

type RegisterUser struct {
	Name    string `json:"name"`
	Email   string `json:"email" transform:"lowercase"`
	Country string `json:"country" transform:"uppercase"`
}

func (f *RegisterUser) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
		rule.Field(&f.Email, rule.Required, rule.Email, model.Unique[models.User]()),
		rule.Field(&f.Country, rule.Required, rule.Size(2)),
	)
}
```

Laravel 会在将请求绑定到结构体时（即在 `Rules`、验证规则以及你的处理器看到该值之前）运行 `transform` 标签。如果用户提交 `Taylor@Example.com`，`model.Unique` 会向数据库查询 `taylor@example.com`，你的处理器也会收到 `taylor@example.com`。当浏览器表单验证失败时，旧输入会保留用户最初输入的内容。

`transform` 标签支持 `string` 字段（以及自定义的字符串类型），也支持字符串的指针、`validation.Sometimes`、切片、数组和映射（map）。它适用于 `r.Validate`、`r.Bind`、`r.Query` 及其 `*Into` 变体。若要在所有请求中转换某个字段，无论由哪个结构体绑定，请改用带有 [`r.Transform`](/go/docs/0.x/requests#transforming-input) 的中间件。

<a id="bail" name="bail"></a>
### 在字段首次失败时停止

有时你会希望在某个字段第一次验证失败后停止继续检查该字段，例如对已经过长的标题跳过数据库查询。为此，请将 `rule.Bail` 放在该字段规则的最前面。在此示例中，如果标题超过 255 个字符，`Unique` 规则永远不会查询数据库：

```go
rule.Field(&f.Title,
	rule.Bail,
	rule.Required,
	rule.Max(255),
	model.Unique[models.Post](),
)
```

`Bail` 仅会停止其所属字段的验证。其他字段会继续验证，因此用户仍然可以看到每一个需要修正的字段。当诸如 `rule.Required` 等[存在性规则](#presence-and-acceptance)验证失败时，即使没有 `Bail`，Laravel 也会跳过该字段其余的规则。

<a id="validation-responses" name="validation-responses"></a>
### 验证响应

当验证失败且你将错误传递给 `web.Fail` 时，Laravel 会根据请求类型作出相应响应：

- 位于 `web` 路由组中的浏览器表单会收到重定向回上一页的响应。错误信息与已提交的输入会存入会话（Session），以便表单能够[显示它们](#errors-and-old-input)。
- [Inertia](/go/docs/0.x/inertia#validation-errors) 表单会收到相同的重定向，并且页面会在其 `errors` prop 中接收这些错误。
- [期望返回 JSON](/go/docs/0.x/requests#content-negotiation) 的请求，或位于 `api` 路由组中的路由，会收到带有 JSON 格式错误的 `422 Unprocessable Content` 响应。
- 发往没有会话的路由的浏览器请求无法通过重定向携带错误信息，因此会收到 `422` 错误页面。

JSON 响应包含一个带有第一条错误和其余错误数量的 `message`，以及一个包含每个字段错误消息的 `errors` 对象。嵌套字段在其键中使用点号分隔：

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

当 Web 路由上的验证失败时，Laravel 会将用户重定向回原页面并附带验证错误，以便你的页面在每个字段旁或在表单上方的汇总区域中显示这些错误。

#### Inertia

如果你的应用使用 [Inertia](/go/docs/0.x/inertia#validation-errors)，Laravel 会自动填充页面的 `errors` prop，同时完整保留用户的输入。Inertia 的 `<Form>` 组件通过其 render prop 暴露 `errors`，因此你可以显示单个字段的错误消息，或遍历表单上的每一条错误：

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

#### 模板

在渲染服务端[视图](/go/docs/0.x/views)时，Laravel 会将错误和提交的输入闪存到 session 中，供下一次请求使用。使用 `error` 读取字段的第一条错误，并使用 `old` 将用户输入的内容回填到字段中：

```html
<!-- resources/views/posts/create.html -->

<form method="POST" action="{{route "posts.store"}}">
    {{csrfField}}

    <label for="title">Title</label>
    <input id="title" name="title" value="{{old "title"}}">

    {{with error "title"}}<p class="error">{{.}}</p>{{end}}

    <button>Publish</button>
</form>
```

视图直接从 session 中读取错误和旧输入，因此显示表单的处理器无需将它们传递给视图：

```go
func Create(r *web.Request) *web.Response {
	return web.View("posts.create", nil)
}
```

`old` 接受一个默认值作为第二个参数，编辑表单可以用它来填入记录的当前值，例如 `{{old "title" .Post.Title}}`。在用户提交表单之前，该字段会显示这个默认值；提交失败后，则会显示用户输入的内容。

你的视图还可以使用 `errors` 按表单结构体声明字段的顺序读取所有错误。要在表单上方列出所有错误消息，可以遍历字段及其消息：

```html
{{with errors}}
    <ul class="errors">
        {{range .}}{{range .Messages}}<li>{{.}}</li>{{end}}{{end}}
    </ul>
{{end}}
```

要查看包含下拉选择框和复选框在内的完整表单错误展示示例，请查阅模板指南中的[验证错误与旧输入](/go/docs/0.x/templates#validation-errors-and-old-input)章节。

如果你需要在处理器中获取错误或旧输入，`r.Session().Errors("")` 会返回错误集合，而 `r.Session().OldInput("title")` 会返回字段提交的值以及该请求是否发送了该字段。

旧输入绝不会包含密码或上传的文件，用户需要重新输入或上传这些内容。Laravel 会自动排除名为 `password`、`password_confirmation` 或 `current_password` 的字段。如果需要将其他字段（如银行卡号）排除在 session 之外，请将它们列在 [`DontFlash`](/go/docs/0.x/errors#keeping-input-out-of-old-input) 中。

<a id="pages-with-several-forms" name="pages-with-several-forms"></a>
### 包含多个表单的页面

当一个页面中有两个包含相同字段的表单（例如登录表单和注册表单都包含 `email` 字段）时，请为每个表单的错误分配各自的错误包（bag）以示区分。使用 `r.ValidateIn` 并传入错误包名称进行验证：

```go
form, err := r.ValidateIn[Login]("login")
if err != nil {
	return web.Fail(err)
}
```

#### Inertia

Inertia 页面会按错误包的名称接收对应错误，例如 `errors.login.email`。将 `errorBag` 传给 `<Form>`，其 `errors` render prop 就会自动限定在该表单的作用域内：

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

#### 模板

在模板中，将错误包名称传给 `error` 或 `errors`，即可读取该表单的错误消息。若不传名称，它们会读取默认错误包，也就是 `r.Validate` 存放错误的位置：

```html
{{with error "email" "login"}}<p class="error">{{.}}</p>{{end}}
```

要列出指定命名表单的所有错误消息，请将错误包名称传给 `errors`：

```html
{{with errors "login"}}
    <ul class="errors">
        {{range .}}{{range .Messages}}<li>{{.}}</li>{{end}}{{end}}
    </ul>
{{end}}
```

错误包只区分错误消息，不区分旧输入，因此当同一页面上的两个表单都需要使用 `old` 恢复字段值时，请使用不同的字段名称。

#### 限制处理器错误的作用域

处理器在调用 `r.ValidateIn` 之后报告的额外错误也会进入同一个错误包。例如，当 `auth.Attempt` 拒绝登录表单的密码，或者[限流](/go/docs/0.x/rate-limiting)的 `On` 方法将过多尝试转换为错误时，该消息会落入 `login` 错误包中，与该表单的其他错误放在一起。

#### 动态表单名称

当页面为每个条目重复渲染同一个表单（例如每条评论的内联编辑表单）时，可以包含一个隐藏的 `_form` 输入框，并为其设置唯一名称（如 `comment-42`）。`r.Validate` 会自动将 `_form` 用作错误包名称，并将其排除在旧输入之外。JSON 响应不会体现错误包名称。

<a id="request-hooks" name="request-hooks"></a>
## 授权与基于请求的规则

有时表单需要的不仅仅是固定规则。例如，用于重命名团队的表单需要检查当前用户是否有权执行该操作，而某条规则也可能取决于发起请求的用户。为了将这些逻辑放在表单规则旁边，而不是散落在每个验证该表单的处理器中，可以为表单类型定义 `Authorize` 方法、接受请求的 `Rules` 方法，或同时定义这两者。

`Validate` 会在绑定输入之前先调用 `Authorize`，并在输入绑定完成后调用 `Rules`。假设每个 `User` 都有 `IsAdmin` 标识和 `IsPremium` 套餐，只有管理员可以重命名自己的团队，且高级版团队可以使用更长的名称：

```go
package teams

import (
	"go.laravel.com/auth"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type UpdateTeam struct {
	Name string `json:"name"`
}

func (UpdateTeam) Authorize(r *web.Request) error {
	user := r.User[models.User]()

	return auth.Allow(user != nil && user.IsAdmin)
}

func (f *UpdateTeam) Rules(r *web.Request) (validation.Rules, error) {
	limit := 50
	if user := r.User[models.User](); user != nil && user.IsPremium {
		limit = 255
	}

	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(limit)),
	), nil
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[UpdateTeam]()
	if err != nil {
		return web.Fail(err)
	}

	// Only admins get here, with a name that fits their plan...

	return web.Back()
}
```

这两个方法都是可选的，一个表单只能有一个 `Rules` 方法（接受请求参数或不接受任何参数）。当 `Rules` 无法构建规则时（例如查询失败），它会返回该错误，`Validate` 也会将该错误返回。

<a id="authorizing-the-request" name="authorizing-the-request"></a>
### 授权请求

`Authorize` 在验证之前运行。如果它返回了错误，`Validate` 会直接返回该错误而不再验证输入，因此提交表单的无关人员看到的是 `403` 响应，而不是验证错误。`auth.Allow(false)` 会返回 `403` 错误以及消息 "This action is unauthorized."。

若要告知用户拒绝请求的原因，请返回带有自定义消息的 `auth.Deny`。例如，下面这个表单从路由的 `{team}` 参数中查找团队，并仅允许团队所有者重命名团队：

```go
func (RenameTeam) Authorize(r *web.Request) error {
	team, err := model.FromRoute[models.Team](r, "team")
	if err != nil {
		return err
	}

	user := r.User[models.User]()
	if user == nil || user.ID != team.OwnerID {
		return auth.Deny("Only the team's owner can rename it.")
	}

	return nil
}
```

如果任何已登录用户都可以提交表单（例如评论表单），请返回 `auth.Authenticated(r)`。访客将收到与 [`auth.Authenticate` 中间件](/go/docs/0.x/authentication#redirecting-guests)相同的响应：重定向到登录页面，或者对于期望 JSON 的请求返回 `401`：

```go
func (StoreComment) Authorize(r *web.Request) error {
	return auth.Authenticated(r)
}
```

<a id="authorizing-with-a-policy" name="authorizing-with-a-policy"></a>
#### 使用策略进行授权

当由[策略](/go/docs/0.x/authorization)决定谁可以提交表单时，可以在 `Authorize` 中返回带有策略权限标识的 `auth.Authorize`。在诸如 `PUT /posts/{post}` 的路由上，先查找文章，再检查当前用户是否有权更新它：

```go
func (UpdatePost) Authorize(r *web.Request) error {
	post, err := model.FromRoute[models.Post](r, "post")
	if err != nil {
		return err
	}

	return auth.Authorize(r, policies.UpdatePost(&post))
}
```

授权被拒绝时将返回策略定义的响应，例如带有对应消息的 `403`。要了解更多信息，请查阅授权指南中的[授权表单](/go/docs/0.x/authorization#authorizing-a-form)章节。

<a id="adding-rules-from-the-request" name="adding-rules-from-the-request"></a>
### 从请求中添加规则

有时规则需要用到 URL 中指定的记录。例如，假设客户通过 `POST /products/{product}/orders` 下单购买商品，而每个 `Product` 都有一个 `Stock` 字段，订单请求的数量不应超过商品的当前库存。要在 `Rules` 方法中查找该商品，可以传入路由参数名调用 `model.FromRoute`：

```go
package orders

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type StoreOrder struct {
	Quantity int `json:"quantity"`
}

func (f *StoreOrder) Rules(r *web.Request) (validation.Rules, error) {
	product, err := model.FromRoute[models.Product](r, "product")
	if err != nil {
		return validation.Rules{}, err
	}

	return validation.For(f,
		rule.Field(&f.Quantity, rule.Required, rule.Min(1), rule.Max(product.Stock)),
	), nil
}
```

如果没有商品匹配 URL 中的 ID，该请求将收到 `404` 响应。

由于 `Validate` 在调用 `Rules` 之前会先绑定输入，因此 `Rules` 还可以读取表单自身的字段。例如，一个可用性监控器在类型为 HTTP 监控时将目标校验为 URL，而在类型为 ping 监控时将其校验为主机名：

```go
type StoreMonitor struct {
	Kind   string `json:"kind"`
	Target string `json:"target"`
}

func (f *StoreMonitor) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Kind, rule.Required, rule.In("http", "ping")),
		rule.Field(&f.Target,
			rule.Required,
			rule.When(f.Kind == "http", rule.URL),
			rule.When(f.Kind != "http", rule.Regex(`^[A-Za-z0-9.-]+$`)),
		),
	)
}
```

<a id="validating-in-a-handler" name="validating-in-a-handler"></a>
## 在处理器中验证

大多数处理器会直接将验证错误传给 `web.Fail`。如果你想自定义验证失败时的处理逻辑，可以使用 `errors.AsType` 检查是否为 `*web.InputError`。例如，页面侧边栏中的优惠券表单在失败时可能会将购物者导向购物车，而不是返回上一页。下面这个处理器会先闪存错误和输入，然后重定向到 `/cart`：

```go
package coupons

import (
	"errors"

	"go.laravel.com/web"
)

func Apply(r *web.Request) *web.Response {
	form, err := r.Validate[ApplyCoupon]()

	if invalid, ok := errors.AsType[*web.InputError](err); ok {
		return web.Redirect("/cart").WithErrors(invalid).WithInput()
	}
	if err != nil {
		return web.Fail(err)
	}

	// Apply the coupon using form...

	return web.Redirect("/cart")
}
```

`InputError` 的 `Fields` 保存了字段级错误，其 `Bag` 则指定了表单的[错误包](#pages-with-several-forms)。在重定向响应上链式调用 `WithErrors` 会将这些错误闪存到 session 中，供下一次请求使用。任何其他错误都意味着验证未能正常完成（例如执行 [`Unique` 规则](#database-records)时数据库发生故障），此时应将该错误传给 `web.Fail`，以便 Laravel 进行上报。

<a id="adding-rules-in-the-handler" name="adding-rules-in-the-handler"></a>
### 在处理器中添加规则

有时规则需要一个只有处理器才拥有的值，例如处理器加载出来的团队对象。此时可以为表单结构体添加一个未导出字段来保存该值，在结构体实例上设置该字段后，将其指针传给 `r.ValidateInto`。输入绑定过程不会修改未导出字段，因此 `Rules` 可以读取你预先设置的值。例如，下面这个表单在检查名称唯一性时会忽略该团队自身所在的记录行：

```go
package teams

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type RenameTeam struct {
	Name string `json:"name"`
	team models.Team
}

func (f *RenameTeam) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name,
			rule.Required,
			rule.Max(255),
			model.Unique[models.Team]().Ignore(f.team),
		),
	)
}

func Rename(r *web.Request) *web.Response {
	team, err := model.FromRoute[models.Team](r, "team")
	if err != nil {
		return web.Fail(err)
	}

	form := RenameTeam{team: team}
	if err := r.ValidateInto(&form); err != nil {
		return web.Fail(err)
	}

	// Rename the team...

	return web.Back()
}
```

`ValidateInto` 仍会首先运行表单的 `Authorize` 方法。如果验证失败，Laravel 会将浏览器重定向回表单并附带错误和用户输入，或向 API 客户端返回列出错误详情的 `422` JSON 响应。（`ValidateInInto` 则为命名错误包提供了相同的指针传参形式。）

<a id="adding-errors-after-validation" name="adding-errors-after-validation"></a>
### 在验证后添加错误

规则每次只检查单个字段，因此无法表达应用中的全部业务逻辑。例如，酒店房间是否空闲既取决于客人选择的入住和退房日期，也取决于数据库中已有的预订记录。

对于此类检查，可以先用规则验证能验证的部分，然后在处理器中完成其余检查。如果输入未通过你的检查，请返回带有字段名和错误消息的 `web.Invalid`。用户将收到与验证失败相同的响应：重定向回表单并附带错误和用户输入，或者针对 API 客户端返回 `422` JSON 响应：

```go
package bookings

import (
	"go.laravel.com/date"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type StoreBooking struct {
	RoomID   int64     `json:"room_id"`
	StartsOn date.Date `json:"starts_on"`
	EndsOn   date.Date `json:"ends_on"`
}

func (f *StoreBooking) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.RoomID, rule.Required, model.Exists[models.Room]()),
		rule.Field(&f.StartsOn, rule.Required),
		rule.Field(&f.EndsOn, rule.Required, rule.After(&f.StartsOn)),
	)
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StoreBooking]()
	if err != nil {
		return web.Fail(err)
	}

	taken, err := model.Query[models.Booking]().
		WhereEq("room_id", form.RoomID).
		WhereLt("starts_on", form.EndsOn).
		WhereGt("ends_on", form.StartsOn).
		Exists(r)
	if err != nil {
		return web.Fail(err)
	}

	if taken {
		return web.Invalid("starts_on", "The room is already booked for some of those dates.")
	}

	// Store the booking...

	return web.RedirectRoute("bookings.index")
}
```

要向嵌套字段添加错误，请使用点号分隔各层级的字段路径来命名字段，例如 `items.0.quantity`。

如果你想在检查过程中逐步收集错误，可以声明一个 `validation.Errors`，并在每发现一个问题时调用 `Add` 传入字段路径和错误消息。一个字段可以对应多条错误消息。将收集到的错误传给 `web.InvalidErrors` 后，Laravel 会将用户重定向回表单并附带你添加的所有错误，或向 API 客户端返回列出这些错误的 `422` JSON 响应。

例如，下面这个处理器会对照商品库存逐一检查订单中的每一项：

```go
func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StoreOrder]()
	if err != nil {
		return web.Fail(err)
	}

	var invalid validation.Errors
	for i, item := range form.Items {
		product, err := model.Find[models.Product](r, item.ProductID)
		if err != nil {
			return web.Fail(err)
		}

		if item.Quantity > product.Stock {
			invalid.Add(
				fmt.Sprintf("items.%d.quantity", i),
				fmt.Sprintf("Only %d are left in stock.", product.Stock),
			)
		}
	}

	if len(invalid) > 0 {
		return web.InvalidErrors(invalid)
	}

	// Store the order...

	return web.RedirectRoute("orders.index")
}
```

如果页面中[包含多个表单](#pages-with-several-forms)，请将错误的 `Bag` 设置为该表单对应的错误包，例如 `&web.InputError{Bag: "booking", Fields: invalid}`。

要验证查询字符串参数（例如丢弃无效值的搜索过滤条件，或必需的 OAuth 回调参数），请使用 [`r.Query`](/go/docs/0.x/requests#query-string-input)。

<a id="rules" name="rules"></a>
## 可用规则

下文列出了 Laravel 内置的所有规则，并按每条规则检查的值类型进行分组。这些规则位于 `go.laravel.com/validation/rule` 包中。需要配置参数的规则可作为函数调用（例如 `rule.Max(100)`），而无需参数的规则则直接作为值使用（例如 `rule.Required`）：

```go
func (f *StorePost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(100)),
		rule.Field(&f.Status, rule.Required, rule.In("draft", "published")),
	)
}
```

大多数规则都会跳过缺失、留空或为 `null` 的字段，因此对于必须有值的字段，请加上 `rule.Required`。
<a id="text-and-choices" name="text-and-choices"></a>
### 文本与选项

| 规则 | 值满足以下条件时通过 |
| --- | --- |
| `Min(3)` | 对于 `string` 字段，至少包含 3 个字符的文本 |
| `Max(255)` | 对于 `string` 字段，最多包含 255 个字符的文本 |
| `In("draft", "published")` | 属于可选项之一。对于列表，当每一项都属于可选项时通过 |
| `NotIn("admin", "root")` | 不属于任何可选项 |
| `Confirmed` | 与 `<name>_confirmation` 字段（例如 `password_confirmation`）的值相同 |
| `Same(&f.Email)` | 与另一个字段的值相同 |
| `Different(&f.Username)` | 与另一个字段的值不同 |
| `Alpha` | 仅包含任意语言的字母，例如 `José` |
| `AlphaNum` | 包含任意语言的字母和数字 |
| `AlphaDash` | 包含任意语言的字母、数字、连字符和下划线 |
| `ASCII` | 仅包含 ASCII 字符。可与 `AlphaDash` 组合使用，用于验证诸如 `jane_doe` 的用户名 |
| `Lowercase` | 已全部为小写 |
| `Uppercase` | 已全部为大写 |
| `StartsWith("+1", "+44")` | 以任意指定前缀开头 |
| `EndsWith(".jpg", ".png")` | 以任意指定后缀结尾 |
| `DoesntStartWith("_")` | 不以任何指定前缀开头 |
| `DoesntEndWith(".exe")` | 不以任何指定后缀结尾 |
| `Digits(4)` | 恰好包含 4 位数字 |
| `DigitsBetween(4, 6)` | 包含 4 到 6 位数字 |
| `MinDigits(4)` | 至少包含 4 位数字 |
| `MaxDigits(6)` | 最多包含 6 位数字 |
| `String` | 对于 `any` 类型的字段，值为文本。`string` 字段默认已包含此规则 |

长度按字符数而非字节数计算，且边界值包含在内。

`In` 和 `NotIn` 也支持传入枚举类型的常量，例如 `rule.In(StatusDraft, StatusPublished)`。这些规则会按照请求实际发送的值来比对每个常量，因此未实现 `MarshalText` 方法的 `int` 枚举会接受 `0` 和 `1`。如果你的可选项保存在 `[]string` 中，可以将切片展开传入 `In`，例如 `rule.In(kinds...)`。

<a id="sizes-and-numbers" name="sizes-and-numbers"></a>
### 大小与数值

| 规则 | 值满足以下条件时通过 |
| --- | --- |
| `Min(1)` | 至少为 1 |
| `Max(100)` | 至多为 100 |
| `Between(1, 99)` | 在 1 到 99 之间（含边界） |
| `Size(12)` | 恰好为 12 |
| `GT(&f.Minimum)` | 大于另一个字段 |
| `GTE(&f.Minimum)` | 大于或等于另一个字段 |
| `LT(&f.Price)` | 小于另一个字段 |
| `LTE(&f.Price)` | 小于或等于另一个字段 |
| `Decimal(2)` | 恰好有 2 位小数的数字 |
| `DecimalBetween(2, 4)` | 有 2 到 4 位小数的数字 |
| `MultipleOf(12)` | 12 的倍数 |
| `Numeric`, `Integer`, `Boolean` | 对于 `any` 或 `string` 类型的字段，值为数字、整数或布尔值 |

大小类规则（`Min`、`Max`、`Between`、`Size`）以及比较规则会根据字段的 Go 类型来度量值：`string` 按字符数计算，数字按数值本身计算，切片或 map 按元素数量计算，上传文件按千字节（KB）计算。因此，将 `rule.Max(100)` 用于标题时最多允许 100 个字符，用于 `int` 时则允许最大值为 100。它们也接受以文本形式发送的数字，例如表单中的 `"12"`。例如，下面这个表单接收 1 到 100 件商品的订单，以及一个可选的 0 到 5 分的评分：

```go
type StoreOrder struct {
	Quantity int      `json:"quantity"`
	Rating   *float64 `json:"rating"`
}

func (f *StoreOrder) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Quantity, rule.Required, rule.Min(1), rule.Max(100)),
		rule.Field(&f.Rating, rule.Between(0, 5)),
	)
}
```

<a id="comparing-numeric-fields" name="comparing-numeric-fields"></a>
`GT`、`GTE`、`LT` 和 `LTE` 始终接收指向另一个字段的指针，绝不接收字面量数字。如需固定上限或下限，请使用 `Min`、`Max` 或 `Between`。当另一个字段缺失时比较会失败，因此如果要求客户端必须发送该字段，请为其添加 `rule.Required`：

```go
type PriceRange struct {
	Minimum int `json:"minimum"`
	Maximum int `json:"maximum"`
}

func (f *PriceRange) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Minimum, rule.Required, rule.Min(0)),
		rule.Field(&f.Maximum, rule.Required, rule.GTE(&f.Minimum)),
	)
}
```

<a id="decimal-places-and-multiples" name="decimal-places-and-multiples"></a>
#### 小数位数与倍数

`Decimal` 会统计用户输入的小数位数。使用 `rule.Decimal(2)` 时，`"12.50"` 会通过，而 `"12"`、`"12.5"` 和 `"12.500"` 会失败。`MultipleOf` 进行精确除法运算，不会产生浮点数的舍入误差，因此 `rule.MultipleOf(0.01)` 会让 `"19.99"` 通过。如果价格不能为负数，请添加 `rule.Min(0)`：

```go
package products

import (
	"go.laravel.com/numeric"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
)

type StoreProduct struct {
	Price    numeric.Decimal `json:"price"`
	Quantity int             `json:"quantity"`
}

func (f *StoreProduct) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Price, rule.Required, rule.Decimal(2), rule.Min(0)),
		rule.Field(&f.Quantity, rule.Required, rule.MultipleOf(12)),
	)
}
```

对于金额和其他需要精确表示的数值，请将字段声明为 `numeric.Decimal` 而不是 `float64`。`Validate` 会将表单文本和 JSON 数字无舍入地读取到 `numeric.Decimal` 中，而 `float64` 字段接收到的只是近似值。

<a id="dates-and-times" name="dates-and-times"></a>
### 日期与时间

| 规则 | 值满足以下条件时通过 |
| --- | --- |
| `Date` | 真实的日历日期，例如 `2024-02-29` |
| `DateTime` | 包含秒和 UTC 偏移量的时间戳，例如 `2024-02-29T09:30:00Z` |
| `DateFormat("02/01/2006")` | 符合指定布局之一的文本 |
| `Timezone` | 时区名称，例如 `America/Chicago` |
| `After(&f.StartsOn)` | 晚于另一个字段的日期或时间，或晚于固定的 `date.Date` 或 `time.Time` |
| `AfterOrEqual(&f.StartsOn)` | 不早于另一个字段的日期或时间，或不早于固定的 `date.Date` 或 `time.Time` |
| `Before(&f.EndsOn)` | 早于另一个字段的日期或时间，或早于固定的 `date.Date` 或 `time.Time` |
| `BeforeOrEqual(&f.EndsOn)` | 不晚于另一个字段的日期或时间，或不晚于固定的 `date.Date` 或 `time.Time` |
| `DateEquals(&f.StartsOn)` | 与另一个字段的日期或时间相同，或与固定的 `date.Date` 或 `time.Time` 相同 |
| `AfterToday` | 今天之后的日期 |
| `TodayOrAfter` | 今天或之后的日期 |
| `BeforeToday` | 今天之前的日期 |
| `TodayOrBefore` | 今天或之前的日期 |

HTML 的 `<input type="date">` 会提交类似 `2024-02-29` 的日期。将字段声明为来自 `go.laravel.com/date` 的 [`date.Date`](/go/docs/0.x/time#calendar-dates)，Laravel 就会像 `Date` 规则一样检查该值是否为真实的日历日期。随后你的处理器会收到一个带类型的日期：

```go
package bookings

import (
	"go.laravel.com/date"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
)

type StoreBooking struct {
	StartsOn date.Date `json:"starts_on"`
	EndsOn   date.Date `json:"ends_on"`
}

func (f *StoreBooking) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.StartsOn, rule.Required, rule.TodayOrAfter),
		rule.Field(&f.EndsOn, rule.Required, rule.AfterOrEqual(&f.StartsOn)),
	)
}
```

在这个例子中，客人可以预订从今天或之后开始、且结束日期不早于开始日期的住宿。Laravel 会使用应用时钟的 UTC 当天日期进行对比，因此对于世界另一端的用户来说，此时可能已经是明天了。在测试中，可以使用测试客户端的 [`TravelTo`](/go/docs/0.x/testing#time-travel) 来移动当前日期。

`Timezone` 接收 IANA 时区数据库中的名称，例如 `America/Chicago` 或 `UTC`。将字段声明为 `string`，并在需要按用户所在时区显示时间时将其传给 `time.LoadLocation`。例如，`date.TodayIn(r, loc)` 会返回该时区下的当前日期。想了解更多信息，请查阅日期与时间指南中的[时区](/go/docs/0.x/time#timezones)章节。

<a id="date-times" name="date-times"></a>
#### 日期时间

`DateTime` 要求使用包含秒和 UTC 偏移量的 RFC 3339 时间戳，例如 `2024-02-29T09:30:00Z` 或 `2024-02-29T09:30:00-05:00`。`time.Time` 字段会自动像 `DateTime` 规则一样校验该格式，你的处理器也会接收到该值所表示的具体时刻。当 `After` 等规则比较两个时间戳时，比较的是它们所代表的时间点，而不是字面上的墙上时钟时间。例如，`2024-02-29T09:30:00-05:00` 晚于 `2024-02-29T10:00:00Z`，因为纽约时间的 9:30 相当于 UTC 时间的 14:30：

```go
type StoreAppointment struct {
	StartsAt time.Time `json:"starts_at"`
	EndsAt   time.Time `json:"ends_at"`
}

func (f *StoreAppointment) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.StartsAt, rule.Required),
		rule.Field(&f.EndsAt, rule.Required, rule.After(&f.StartsAt)),
	)
}
```

> [!NOTE]
> HTML 的 `<input type="datetime-local">` 提交的时间不包含偏移量，例如 `2024-02-29T09:30`，因此 `time.Time` 字段无法读取它。请将该字段声明为带 `rule.DateFormat("2006-01-02T15:04")` 的 `string`，并在处理器中使用 `time.ParseInLocation` 和你选择的时区进行解析。

<a id="date-formats" name="date-formats"></a>
#### 日期格式

`Date` 和 `DateTime` 规则仅接受浏览器日期输入框和大多数 API 所发送的标准格式，例如 `2024-02-29`。有时日期会以其他格式传入，比如用户在普通文本输入框中填写的生日 `29/02/2024`。对于这类字段，请改用 `DateFormat`，并传入你期望的格式布局（写法与 [`time.Parse`](https://pkg.go.dev/time#pkg-constants) 相同，例如 `02/01/2006`）。文本必须严格符合该布局且为真实日期，因此 `02/01/2006` 会拒绝 `29/02/2023` 和 `1/02/2024`。

由于该文本并非标准格式，请将字段声明为 `string`，并在验证通过后将其解析为日期：

```go
package profile

import (
	"time"

	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type UpdateProfile struct {
	Birthday string `json:"birthday"`
}

func (f *UpdateProfile) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Birthday, rule.Required, rule.DateFormat("02/01/2006")),
	)
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[UpdateProfile]()
	if err != nil {
		return web.Fail(err)
	}

	birthday, err := time.Parse("02/01/2006", form.Birthday)
	if err != nil {
		return web.Fail(err)
	}

	// Store the birthday...

	return web.Back()
}
```

诸如 `After` 和 `TodayOrAfter` 之类的日期比较规则仅支持标准格式。因此，如果要比较以其他格式传入的日期，请在处理器中先将其解析后再进行比较。

<a id="formats" name="formats"></a>
### 格式

| 规则 | 值满足以下条件时通过 |
| --- | --- |
| `Email` | 电子邮箱地址 |
| `URL` | `http` 或 `https` URL |
| `URLSchemes("https", "wss")` | 使用所列协议之一的 URL |
| `UUID` | 带连字符形式的 UUID |
| `UUIDVersion(7)` | 第 7 版 UUID |
| `ULID` | ULID |
| `IP` | IPv4 或 IPv6 地址 |
| `IPv4` | IPv4 地址 |
| `IPv6` | IPv6 地址 |
| `MACAddress` | MAC 地址 |
| `HexColor` | 颜色值，例如 `#1e90ff` |
| `JSON` | JSON 文本 |
| `Base64` | 带填充符（padding）的 Base64 文本 |
| `Regex("^[A-Z]{3}$")` | 匹配该模式的文本 |
| `NotRegex("(?i)admin")` | 不匹配该模式的文本 |

例如，下面这个表单会校验联系人的电子邮箱地址、可选的网站地址以及必须使用 HTTPS 的回调 URL：

```go
type UpdateContact struct {
	Email    string `json:"email"`
	Website  string `json:"website"`
	Callback string `json:"callback"`
}

func (f *UpdateContact) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Email, rule.Required, rule.Email),
		rule.Field(&f.Website, rule.URL),
		rule.Field(&f.Callback, rule.URLSchemes("https")),
	)
}
```

对于 IP 地址，你可以将字段声明为 `netip.Addr`，而不必使用 `IP` 规则。Laravel 会像该规则一样校验值的格式，并在格式错误时显示该规则的错误消息。随后你的处理器会收到解析后的地址。

<a id="regular-expressions" name="regular-expressions"></a>
#### 正则表达式

正则表达式模式使用 Go 的 [`regexp` 语法](https://pkg.go.dev/regexp/syntax)，无需 `/` 分隔符。模式默认会匹配文本中的任意位置，因此请使用 `^` 和 `$` 锚定首尾以匹配整个值：

```go
rule.Field(&f.SKU, rule.Required, rule.Regex(`^[A-Z]{3}-[0-9]{4}$`))
```

Go 的 `regexp` 语法不支持环视（look-around）或反向引用（backreferences）。

<a id="presence-and-acceptance" name="presence-and-acceptance"></a>
### 存在性与接受状态

| 规则 | 字段满足以下条件时通过 |
| --- | --- |
| `Required` | 存在且非空。`0` 和 `false` 可通过 |
| `Filled` | 如果存在，则非空 |
| `Present` | 存在，即使为空也通过 |
| `Missing` | 不存在。即使是 `null` 也会失败 |
| `Prohibited` | 不存在或为空 |
| `Accepted` | `"yes"`、`"on"`、`"1"`、`1`、`true` 或 `"true"` |
| `Declined` | `"no"`、`"off"`、`"0"`、`0`、`false` 或 `"false"` |

空值是指 `null`、空白文本或空列表。与其他规则不同，这些规则会检查缺失或为空的字段。当其中某条规则失败时，Laravel 会跳过该字段后续的规则。唯一例外的是 `Prohibited`：如果用户本不该发送的字段同时格式也有误，用户会同时看到这两个错误。想了解更多仅在特定条件成立时才生效的规则，请查看[条件规则](#conditional-rules)。

对于用户必须勾选的复选框（例如同意服务条款），请使用 `Accepted`。浏览器根本不会提交未勾选的复选框，因此可选的复选框不需要添加任何规则：未勾选时其 `bool` 字段的值即为 `false`：

```go
package auth

import (
	"go.laravel.com/hash"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
)

type Register struct {
	Email      string `json:"email"`
	Password   string `json:"password"`
	Terms      bool   `json:"terms"`
	Newsletter bool   `json:"newsletter"`
}

func (f *Register) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Email, rule.Required, rule.Email),
		rule.Field(&f.Password, rule.Required, rule.Min(8), hash.Password, rule.Confirmed),
		rule.Field(&f.Terms, rule.Accepted),
	)
}
```
<a id="database-records" name="database-records"></a>
### 数据库记录

`model.Unique` 用于检查[模型](/go/docs/0.x/models)对应的数据表中是否没有任何行已包含提交的值，例如已被占用的 slug 或电子邮箱地址。`model.Exists` 用于检查模型对应的数据表中是否存在某一行包含提交的值，例如用户选择的分类 ID：

```go
type StorePost struct {
	Slug       string  `json:"slug"`
	CategoryID int64   `json:"category_id"`
	TagIDs     []int64 `json:"tag_ids"`
}

func (f *StorePost) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Slug, rule.Required, rule.Max(255), model.Unique[models.Post]()),
		rule.Field(&f.CategoryID, rule.Required, model.Exists[models.Category]()),
		rule.Field(&f.TagIDs, rule.Max(20), rule.Each(model.Exists[models.Tag]())),
	)
}
```

当省略列名时，`model.Unique` 会检查与被验证字段名匹配的列（例如 `Slug` 对应 `slug`），而 `model.Exists` 会检查模型的 `ID` 列（`id`）。如果表单字段和列名不同，请显式传入列名：

```go
rule.Field(&f.NewEmail, rule.Required, rule.Email, model.Unique[models.User]("email")),
rule.Field(&f.CategorySlug, rule.Required, model.Exists[models.Category]("slug")),
```

这两条规则都会对照模型的结构体字段检查列名，因此拼写错误的列名会立即触发 panic。

对于没有对应模型的数据表，请将表名和列名传入 `rule.Unique` 或 `rule.Exists`：

```go
rule.Field(&f.Slug, rule.Required, rule.Max(255), rule.Unique("posts", "slug")),
rule.Field(&f.CategoryID, rule.Required, rule.Exists("categories", "id")),
```

这两对规则都会查询请求的[数据库](/go/docs/0.x/database)，且在请求存在事务时于该事务内执行查询。当验证失败时，用户会看到诸如“The slug has already been taken.”和“The selected category id is invalid.”之类的提示消息。

每条规则只检查一个值。若要检查列表中的每个 ID，请将 `model.Exists` 放入 `rule.Each` 中，就像上面示例中的 `TagIDs` 那样。这会为列表中的每一项执行一次查询，因此请使用 `rule.Max` 限制列表最多可包含的项数。

比较操作遵循数据库列的排序规则（collation）。使用不区分大小写排序规则的 MySQL 列在行中存在 `taylor@example.com` 时也能匹配到 `Taylor@example.com`，而 PostgreSQL 和 SQLite 则会精确比较文本。对于希望在验证和存储前规范化大小写的字段（例如电子邮箱地址），请按照[转换输入字段](#transforming-input-fields)中的说明添加 `transform:"lowercase"`。如果你希望保留用户原始的大小写形式（例如用户名或显示名称），同时在所有数据库中都拒绝不区分大小写的重复值，请在 `model.Unique` 或 `rule.Unique` 上调用 `IgnoreCase()`：

```go
rule.Field(&f.Username, rule.Required, model.Unique[models.User]().IgnoreCase())
```

<a id="ignoring-a-row" name="ignoring-a-row"></a>
#### 忽略指定行

当用户更新个人资料时，他们当前的电子邮箱地址已经存在于 `users` 表中，因此普通的 `Unique` 规则会将其报告为已被占用。使用 `Ignore` 可以在检查时跳过指定的模型或 ID。在此示例中，路由运行在 [`auth.Authenticate` 中间件](/go/docs/0.x/authentication#protecting-routes)之后，因此 `Rules` 可以从请求中读取已登录用户并忽略其对应行：

```go
package profile

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type UpdateEmail struct {
	Email string `json:"email"`
}

func (f *UpdateEmail) Rules(r *web.Request) (validation.Rules, error) {
	user := r.User[models.User]()

	return validation.For(f,
		rule.Field(&f.Email,
			rule.Required,
			rule.Email,
			model.Unique[models.User]().Ignore(user),
		),
	), nil
}
```

`model.Unique` 的 `Ignore` 既可以接受模型（值或指针），也可以接受其原始 ID，并跳过与模型 ID 列匹配的行。在 `rule.Unique` 上，`Ignore` 接受 ID，并跳过 `id` 列匹配的行。编辑其他记录的页面也存在同样的问题：在 `PUT /teams/{team}` 中，该团队自身的行已经保存着它当前的名称，因此应传入该团队实例，就像 [`RenameTeam` 表单](#adding-rules-in-the-handler)所做的那样。

<a id="filtering-rows" name="filtering-rows"></a>
#### 过滤行

有时只应将部分行纳入检查范围，例如尚未归档的分类。`Where` 可将 `Unique` 或 `Exists` 规则限制在指定列等于某个值的行（当值为 `nil` 时则为该列为 null 的行）。例如，以下规则只接受未归档的分类：

```go
rule.Field(&f.CategoryID,
	rule.Required,
	model.Exists[models.Category]().Where("archived_at", nil),
)
```

对于 `Where` 无法表达的条件，`WhereGroup` 接受一个函数，用于将这些条件添加到[模型查询](/go/docs/0.x/models#filtering-models)（或在 `rule.Unique` 和 `rule.Exists` 上添加到 `*db.Query`）。Laravel 会把这些条件放进括号内，因此 `OrWhere` 也会保持在括号作用域内。例如，在接受请求的 `Rules` 方法中，以下规则会接受公开分类或当前用户拥有的分类：

```go
user := r.User[models.User]()

categories := model.Exists[models.Category]().WhereGroup(
	func(q *model.Builder[models.Category]) *model.Builder[models.Category] {
		return q.WhereEq("visibility", "public").OrWhereEq("owner_id", user.ID)
	},
)
```

当条件需要用到路由参数时，请基于请求来构建规则。在这里，邀请的电子邮箱只需在路由指定的团队内唯一，而不必在所有团队间唯一：

```go
package invitations

import (
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type StoreInvitation struct {
	Email string `json:"email"`
}

func (f *StoreInvitation) Rules(r *web.Request) (validation.Rules, error) {
	team, err := r.PathInt("team")
	if err != nil {
		return validation.Rules{}, err
	}

	return validation.For(f,
		rule.Field(&f.Email,
			rule.Required,
			rule.Email,
			model.Unique[models.Member]().Where("team_id", team),
		),
	), nil
}

// POST /teams/{team}/invitations
func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StoreInvitation]()
	if err != nil {
		return web.Fail(err)
	}

	// Send the invitation to form.Email...

	return web.Back()
}
```

<a id="passwords" name="passwords"></a>
### 密码

在接受新密码的表单（例如注册或重置密码表单）上使用 `rule.Password`：

```go
package auth

import (
	"go.laravel.com/hash"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
)

type Register struct {
	Email    string `json:"email"`
	Password string `json:"password"`
}

func (f *Register) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Email, rule.Required, rule.Email),
		rule.Field(&f.Password, rule.Required, rule.Password, hash.Password, rule.Confirmed),
	)
}
```

默认情况下，`rule.Password` 要求密码至少包含 8 个字符。若要在统一的位置配置应用的密码要求，请在 `bootstrap/app.go` 中设置 `laravel.Options` 的 `Password` 字段：

```go
return laravel.Options{
	// ...
	Password: rule.Password.Min(8).Letters().MixedCase().Numbers(),
}
```

| 方法 | 要求 |
| --- | --- |
| `Min(8)` | 至少 8 个字符 |
| `Max(64)` | 最多 64 个字符 |
| `Letters()` | 至少包含一个字母 |
| `MixedCase()` | 至少包含一个大写字母和一个小写字母 |
| `Numbers()` | 至少包含一个数字 |
| `Symbols()` | 至少包含一个符号、标点字符或空格 |

如果某个特定表单需要与应用默认配置不同的密码要求（例如管理员密码要求 12 个字符且包含符号），请直接在该字段的 `rule.Password` 上链式调用这些方法：

```go
rule.Field(&f.Password, rule.Required, rule.Password.Min(12).Symbols(), hash.Password, rule.Confirmed)
```

当密码未满足多项要求时，系统会为每项未满足的要求分别报告一条消息。调用 `Message` 可将这些消息替换为单条消息。

<a id="current-password" name="current-password"></a>
### 当前密码

`auth.CurrentPassword` 用于检查该字段是否与当前已登录用户的密码匹配。请在更改用户密码或电子邮箱地址的表单中使用它：

```go
package profile

import (
	"go.laravel.com/auth"
	"go.laravel.com/hash"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
)

type UpdatePassword struct {
	CurrentPassword string `json:"current_password"`
	Password        string `json:"password"`
}

func (f *UpdatePassword) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.CurrentPassword, rule.Required, auth.CurrentPassword),
		rule.Field(&f.Password, rule.Required, rule.Min(8), hash.Password, rule.Confirmed),
	)
}
```

对于错误的密码或访客请求，该规则都会验证失败并返回“The password is incorrect.”。它会从会话（session）或[请求守卫](/go/docs/0.x/authentication#stateless-authentication)中读取当前用户。

请像该表单这样，为每个新密码都加上 [`hash.Password`](/go/docs/0.x/hashing#password-length) 规则。它可以确保密码长度保持在 bcrypt 哈希处理的 72 字节限制以内。

<a id="files" name="files"></a>
### 文件

要验证[上传的文件](/go/docs/0.x/requests#files)，请将其声明为 `*web.Upload` 字段，并为该字段指定相应的文件验证规则。随后，你的处理器就能在通过验证的结构体中接收到该文件，从而将其保存下来。例如，假设你的 `User` 模型包含一个 `avatar_path` 列：

```go
package profile

import (
	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/storage"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type UpdateProfile struct {
	Name   string      `json:"name"`
	Avatar *web.Upload `json:"avatar"`
	Resume *web.Upload `json:"resume"`
}

func (f *UpdateProfile) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
		rule.Field(&f.Avatar, rule.Required, rule.Image, rule.Max(2048)),
		rule.Field(&f.Resume, rule.Mimes("pdf"), rule.Max(10240)),
	)
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[UpdateProfile]()
	if err != nil {
		return web.Fail(err)
	}

	path, err := form.Avatar.Store(r, storage.Use("public"), "avatars")
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	if err := model.Update(r, user, db.Values{"avatar_path": path}); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

当请求未发送任何文件时，`*web.Upload` 字段的值为 `nil`，因此可选的 `Resume` 字段不需要额外的规则。对于 `<input type="file" name="photos[]" multiple>`，请将字段声明为 `[]*web.Upload`。`rule.Each` 之外的规则用于限制文件数量，而 `rule.Each` 之内的规则用于检查每个文件，例如 `rule.Field(&f.Photos, rule.Max(5), rule.Each(rule.Image, rule.Max(5120)))`。

| 规则 | 通过条件（当字段为以下内容时） |
| --- | --- |
| `File` | 已上传的文件 |
| `Image` | JPEG、PNG、GIF、BMP 或 WebP 图片 |
| `Mimes("pdf", "video/*")` | 符合指定类型之一的文件，可通过扩展名指定（如 `pdf`），或通过 MIME 类型指定（如 `video/*` 表示任意视频） |
| `Extensions("csv")` | 文件名具有指定扩展名之一的文件 |
| `Min(10)` | 大小至少为 10 KB 的文件 |
| `Max(2048)` | 大小不超过 2,048 KB 的文件 |

`Image` 和 `Mimes` 检查的是文件的内容，而非用户提供的文件名或浏览器声称的类型，因此被重命名的可执行文件无法通过 `Image` 验证。SVG 也无法通过 `Image` 验证，因为 SVG 可能携带脚本。

`Extensions` 只检查文件名的末尾（例如 `.csv`），因此它无法判断名为 `contacts.csv` 的文件是否真的是 CSV 文件。当文件格式至关重要时，请将 `Extensions` 与 `Mimes` 配合使用。

默认情况下，单个请求的最大体积为 16 MiB，最多可上传 20 个文件，Laravel 会在验证读取表单之前拒绝超出限制的表单。若要在某个路由上接受更大的文件，请参阅路由指南中的[请求限制](/go/docs/0.x/routing#request-limits)章节。

<a id="conditional-rules" name="conditional-rules"></a>
## 条件规则

有些字段仅在另一个字段具有特定值时才有意义。例如，当客户选择配送时必须填写收货地址，而此时自提说明就毫无意义。由于 `Validate` 会在调用 `Rules` 之前将请求绑定到你的结构体中，因此你可以将任意 Go 条件表达式传入 `rule.When`：

```go
type StoreShipment struct {
	Delivery    string `json:"delivery"`
	Address     string `json:"address"`
	PickupNotes string `json:"pickup_notes"`
}

func (f *StoreShipment) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Delivery, rule.Required, rule.In("ship", "pickup")),
		rule.Field(&f.Address, rule.When(f.Delivery == "ship", rule.Required)),
		rule.Field(&f.PickupNotes, rule.When(f.Delivery == "ship", rule.Prohibited)),
	)
}
```

`rule.When` 仅在条件为 `true` 时应用其规则，条件为 `false` 时则跳过。你可以向 `rule.When` 传入多条规则（包括 `rule.Bail` 或 `rule.Each`），并编写任意 Go 表达式作为条件。

由于 `r.Bind` 会将表单复选框（`"on"`、`"yes"`、`"1"`）以及 JSON 布尔值解码为 `bool` 字段，因此你可以直接检查复选框字段，例如 `rule.When(f.Gift, rule.Required)`。若要检查某个字段是否被发送，请将其声明为 [`validation.Sometimes`](#fields-a-request-may-leave-out) 并检查 `f.Email.Present`。若要检查可选嵌套结构体指针中的字段，请先进行 `nil` 判空保护：

```go
rule.Field(&f.Phone,
	rule.When(f.Billing != nil && f.Billing.Country == "US", rule.Required),
)
```

<a id="nested-objects" name="nested-objects"></a>
## 嵌套对象

有时请求会将相关字段嵌套在一个对象中，例如结账时的收货地址和账单地址。JSON 客户端会将每个地址作为对象发送，例如 `{"shipping": {"city": "Chicago"}}`，而 HTML 表单则使用方括号命名地址字段，例如 `<input name="shipping[city]">`。Laravel 会将这两种格式都读取到同一个结构体中。

要验证嵌套对象，请将其声明为独立的结构体，并为该结构体定义其自身的 `Rules` 方法。Laravel 会使用这些规则连同表单自身的 `Rules` 方法一起检查经过验证的表单中的每一个 `Address`：

```go
type Checkout struct {
	Email    string   `json:"email"`
	Shipping Address  `json:"shipping"`
	Billing  *Address `json:"billing"`
}

func (c *Checkout) Rules() validation.Rules {
	return validation.For(c,
		rule.Field(&c.Email, rule.Required, rule.Email),
	)
}

type Address struct {
	Street  string `json:"street"`
	City    string `json:"city"`
	Country string `json:"country"`
	State   string `json:"state"`
}

func (a *Address) Rules() validation.Rules {
	return validation.For(a,
		rule.Field(&a.Street, rule.Required, rule.Max(255)),
		rule.Field(&a.City, rule.Required),
		rule.Field(&a.Country, rule.Required, rule.Size(2)),
		rule.Field(&a.State, rule.When(a.Country == "US", rule.Required)),
	)
}
```

如果收货地址缺少城市字段，Laravel 会在 `shipping.city` 下报告错误，以便你的表单将其显示在正确的输入框旁边。Laravel 会对每个已绑定的地址执行 `Address` 的 `Rules` 方法，因此 `a.Country == "US"` 检查的是该地址自身的国家/地区。`Billing` 是一个指针，因此客户可以省略账单地址（例如账单地址与收货地址相同）。当请求中确实包含账单地址时，Laravel 会使用相同的 `Address` 规则对其进行检查。
<a id="validating-lists" name="validating-lists"></a>
## 验证列表

许多表单都会发送列表数据，例如订单中的商品项或文章的标签。如果一个结构体切片（如 `[]OrderItem`）中的结构体定义了自己的 `Rules` 方法，系统会使用这些规则验证其中的每一项。对于文本、数字或其他单个值组成的列表，请将每一项的验证规则放入 `rule.Each` 中：

```go
type StoreOrder struct {
	Items []OrderItem `json:"items"`
	Tags  []string    `json:"tags"`
}

func (f *StoreOrder) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Items, rule.Required, rule.Max(50)),
		rule.Field(&f.Tags,
			rule.Max(10),
			rule.Each(rule.Required, rule.Max(50), rule.Distinct),
		),
	)
}

type OrderItem struct {
	ProductID int64   `json:"product_id"`
	Quantity  int     `json:"quantity"`
	Price     float64 `json:"price"`
	Cost      float64 `json:"cost"`
}

func (i *OrderItem) Rules() validation.Rules {
	return validation.For(i,
		rule.Field(&i.ProductID, rule.Required, model.Exists[models.Product]()),
		rule.Field(&i.Quantity, rule.Required, rule.Between(1, 99)),
		rule.Field(&i.Price, rule.GT(&i.Cost)),
	)
}
```

位于 `rule.Each` 之外的规则作用于列表本身，因此 `rule.Max(10)` 会限制列表最多包含多少个标签，而 `rule.Required` 则会拒绝空列表。Laravel 使用“点号（dot）”表示法来报告列表中某一项的错误，其中包含该项在列表中的位置，例如用 `items.2.quantity` 表示第 3 个商品的数量，或用 `tags.3` 表示第 4 个标签。表单使用方括号提交列表（如 `tags[]=go` 或 `items[0][quantity]=2`），而 JSON 客户端则直接发送数组。

`OrderItem` 规则中的 `GT(&i.Cost)` 会将每个商品的价格与其自身的成本进行比较。

| 规则 | 列表满足以下条件时通过验证 |
| --- | --- |
| `Min(1)` | 至少包含 1 项 |
| `Max(10)` | 最多包含 10 项 |
| `Distinct` | 在 `rule.Each` 中使用时，不包含重复项 |
| `Contains("editor")` | 包含列出的所有值 |
| `DoesntContain("admin")` | 不包含列出的任何值 |
| `List` | 按顺序拥有 `0`、`1`、`2` 等连续数字键 |
| `AllowedKeys("theme", "locale")` | 是一个 Map，且其所有键均属于这些指定的键 |
| `RequiredKeys("theme")` | 是一个 Map，且包含所有这些指定的键 |

例如，用户的偏好设置可能会以配置 Map 的形式传入。你不希望存储应用无法识别的键，同时每个用户都必须设置一个主题。`AllowedKeys` 会拒绝预期之外的键，而 `RequiredKeys` 则要求某些键必须存在：

```go
type UpdatePreferences struct {
	Preferences map[string]string `json:"preferences"`
}

func (f *UpdatePreferences) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Preferences,
			rule.Required,
			rule.AllowedKeys("theme", "locale"),
			rule.RequiredKeys("theme"),
		),
	)
}
```

`{"preferences": {"theme": "dark"}}` 可以通过验证。包含 `admin` 键会无法通过 `AllowedKeys`，而仅发送 `locale` 则会无法通过 `RequiredKeys`。要验证 Map 中的每个值，可以像处理切片那样，在该 Map 字段上使用 `rule.Each`。

<a id="contains-and-distinct" name="contains-and-distinct"></a>
### Contains 与 Distinct

`Contains`、`DoesntContain` 和 `Distinct` 会对列表项进行精确比较。文本区分大小写，且 `1` 与 `"1"` 是不同的，因此 `rule.Contains("1")` 不会让 JSON 数字 `1` 通过验证。`Distinct` 会报告每一个与其他项重复的元素，因此 `["member", "owner", "member"]` 会在 `roles.0` 和 `roles.2` 下都收到错误：

```go
type UpdateRoles struct {
	Roles []string `json:"roles"`
}

func (f *UpdateRoles) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Roles,
			rule.Required,
			rule.Contains("member"),
			rule.DoesntContain("owner"),
			rule.Each(rule.Distinct),
		),
	)
}
```

<a id="custom-messages-and-labels" name="custom-messages-and-labels"></a>
## 自定义错误消息与字段标签

每条内置规则都带有包含字段名称的默认英文错误消息，例如 "The email field is required."。如果想在消息中显示不同的名称（例如用 "email address" 代替 "email"），可以在 `rule.Field` 上链式调用 `Label`。如果要替换某条规则的错误消息，可以在规则本身上链式调用 `Message`：

```go
type StoreUser struct {
	Email string `json:"email"`
}

func (f *StoreUser) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Email,
			rule.Required.Message("Please enter your :attribute."),
			rule.Email,
		).Label("email address"),
	)
}
```

此时，缺少电子邮件时消息会显示为 "Please enter your email address."，而格式无效时则会显示为 "The email address field must be a valid email address."。字段标签只会改变错误消息中的名称，不会改变 `errors` 中的字段键名。

当某条规则的错误消息中提及另一个字段时，它同样会使用那个字段的标签。例如，如果 `StartsOn` 设置了 `Label("arrival date")`，而 `EndsOn` 设置了 `Label("departure date")`，那么 `EndsOn` 上的 `After(&f.StartsOn)` 规则在验证失败时会提示 "The departure date field must be a date after arrival date."。

对于使用 `rule.Each` 验证的列表，请在 `rule.Each` 上链式调用 `Label`，并在每一项的规则上链式调用 `Message`：

```go
type StoreArticle struct {
	Tags []string `json:"tags"`
}

func (f *StoreArticle) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Tags,
			rule.Max(10).Message("Choose at most :max tags."),
			rule.Each(
				rule.Required.Message("Tag #:position can't be blank."),
				rule.Distinct.Message("Tag #:position is listed twice."),
			).Label("tag"),
		),
	)
}
```

错误消息中可以使用以下占位符：

| 占位符 | 值 |
| --- | --- |
| `:attribute` | 字段的标签 |
| `:Attribute`, `:ATTRIBUTE` | 首字母大写或全大写的字段标签 |
| `:min`, `:max`, `:size`, `:value`, `:digits`, `:decimal` | 规则的限制值 |
| `:other`, `:date` | 规则用于比较的另一个字段的标签 |
| `:values` | 规则用于比较的值 |
| `:format` | `DateFormat` 的格式布局 |
| `:unexpected` | 被 `AllowedKeys` 拒绝的键 |
| `:index`, `:position` | 列表项从 0 开始的索引，或从 1 开始的位置 |

即使没有配置任何规则，字段自身的类型也会对值进行检查。例如，`int` 字段会拒绝 `"two"`，而 `date.Date` 字段会拒绝不是有效日期的文本。要替换此类类型检查的错误消息，可以在 `rule.Field`（或用于列表项的 `rule.Each`）上链式调用 `Invalid`：

```go
type StoreTickets struct {
	Quantity int `json:"quantity"`
}

func (f *StoreTickets) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Quantity).Invalid("Enter a whole number of tickets."),
	)
}
```

`Invalid` 仅会替换值与字段类型不匹配时的错误消息。你为该字段指定的规则（如 `Required` 或 `Max`）验证失败时，仍会保留各自原有的错误消息。

<a id="custom-rules" name="custom-rules"></a>
## 自定义规则

当内置规则无法满足某项检查需求时，你可以编写自己的规则。任何实现了 `Validate(ctx context.Context, field validation.Field) error` 方法的类型都可以作为验证规则。返回 `nil` 表示接受该值，或者返回带有错误消息的 `field.Fail` 来拒绝该值。随后，像使用内置规则一样将该规则添加到表单的规则中即可，无需在任何地方进行注册：

```go
package rules

import (
	"context"
	"strings"

	"go.laravel.com/validation"
)

type Slug struct{}

func (Slug) Validate(ctx context.Context, field validation.Field) error {
	slug := field.String()
	if slug == "" || strings.Trim(slug, "abcdefghijklmnopqrstuvwxyz0123456789-") != "" {
		return field.Fail("The :attribute field must be a slug.")
	}

	return nil
}
```

```go
rule.Field(&f.Slug, rule.Required, rule.Max(100), rules.Slug{})
```

对于仅单个表单需要使用的检查逻辑，你也可以选择内联编写。`rule.Func` 可以将一个函数转换为验证规则：

```go
rule.Field(&f.Username, rule.Func(func(ctx context.Context, field validation.Field) error {
	if field.String() == "admin" {
		return field.Fail("The :attribute is reserved.")
	}

	return nil
}))
```

`validation.Field` 为规则提供了执行检查所需的各种信息：

- `Value` 是绑定到结构体上的 Go 值、代表上传文件的 `validation.File`，或者在字段缺失或为 `null` 时为 `nil`。当编写处理多种字段类型的规则时，你也可以通过 `String`、`Number` 或 `File` 来读取该值。
- `Path` 是字段的路径，例如 `items.7.slug`。
- `Other("country")` 会返回同一结构体中的另一个字段。在[嵌套结构体的规则](#nested-objects)中，`Other("country")` 读取的是同一个地址中的国家字段。可以使用“点号（dot）”表示法来访问嵌套对象中的字段，例如 `Other("shipping.country")`。
- `Input()` 会返回整个请求的输入数据，用于读取当前结构体之外的字段，例如在订单商品的规则内部读取顶层的 `currency` 字段。

`Fail` 的消息中可以使用 `:attribute` 来代表字段标签，也可以使用 `:index` 和 `:position` 来代表列表项的索引和位置。要在特定字段上替换自定义规则的错误消息，请使用 `rule.Message(rules.Slug{}, "Choose a valid :attribute.")` 包装该规则。要添加自己的占位符，请返回一个 `*validation.Failure`，并通过其 `Replace` 填充这些占位符：

```go
return &validation.Failure{
	Rule:    "slug",
	Message: "The :attribute may only hold :allowed.",
	Replace: map[string]string{"allowed": "lowercase letters, numbers, and dashes"},
}
```

与内置规则一样，自定义规则会跳过缺失、空白或为 `null` 的字段。如果希望一并检查这些值，请为该规则添加一个返回 `true` 的 `Implicit() bool` 方法。

<a id="querying-the-database" name="querying-the-database"></a>
### 查询数据库

规则会接收请求的上下文（Context），因此它可以查询数据库或调用其他服务。例如，下面这条规则仅当优惠券代码存在且尚未过期时才会通过验证：

```go
package rules

import (
	"context"

	"go.laravel.com/date"
	"go.laravel.com/db"
	"go.laravel.com/validation"
)

type ValidCoupon struct{}

func (ValidCoupon) Validate(ctx context.Context, field validation.Field) error {
	exists, err := db.Table("coupons").
		WhereEq("code", field.String()).
		WhereGt("expires_at", date.Now(ctx)).
		Exists(ctx)
	if err != nil {
		return err
	}

	if !exists {
		return field.Fail("The :attribute isn't a valid coupon.")
	}

	return nil
}
```

`db.Table` 会查询该请求的数据库，如果当前请求存在事务，则会在该事务内部执行查询。请将开销较小的规则放在前面并加上 `rule.Bail`，这样本身已经无效的输入就不会触发数据库查询。对于非 `field.Fail` 返回的其他错误（例如查询失败），请原样将其返回。这会中止验证并将错误直接传递给你的错误处理器，而不会作为字段错误显示。

<a id="validating-data-without-a-request" name="validating-data-without-a-request"></a>
## 在无请求的情况下验证数据

要验证并非来自 HTTP 请求的数据（例如由控制台命令导入的 CSV 文件的每一行），请填充你的结构体，并将指向该结构体的指针传递给 `validation.Validate`。它会像 `r.Validate` 处理表单那样直接读取结构体字段并运行其 `Rules` 方法。`Unique` 和 `Exists` 会查询 `ctx` 中携带的数据库：

```go
package imports

import (
	"context"

	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"

	"app/models"
)

type ImportedUser struct {
	Name  string `json:"name"`
	Email string `json:"email"`
}

func (f *ImportedUser) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Name, rule.Required, rule.Max(255)),
		rule.Field(&f.Email, rule.Required, rule.Email, model.Unique[models.User]()),
	)
}

func checkRow(ctx context.Context, row []string) (ImportedUser, validation.Errors, error) {
	user := ImportedUser{
		Name:  row[0],
		Email: row[1],
	}

	failed, err := validation.Validate(ctx, &user)

	return user, failed, err
}
```

如果结构体未定义 `Rules` 方法，或者你想改用一次性规则进行检查，可以直接向 `validation.Validate` 传入 `rule.Field` 参数：

```go
failed, err := validation.Validate(ctx, &user,
	rule.Field(&user.Name, rule.Required, rule.Max(255)),
	rule.Field(&user.Email, rule.Required, rule.Email, model.Unique[models.User]()),
)
```

`Validate` 会按照结构体声明字段的顺序返回验证失败的字段，并在数据行通过验证时返回空列表。非 nil 的 `err` 表示某条规则未能完成执行（例如数据库查询失败），而非数据本身无效。在没有请求数据的情况下，空字符串、`nil` 指针或切片、以及零值 `time.Time` 等零值都会被 `rule.Required` 视为缺失。

要在命令或后台任务中查看失败详情，可以遍历 `failed.All` 按顺序访问每个字段及其错误消息，或者调用 `failed.Messages` 读取单个字段的错误消息：

```go
if err != nil {
	return err
}

for field, messages := range failed.All() {
	for _, message := range messages {
		fmt.Printf("%s: %s\n", field, message)
	}
}

emailErrors := failed.Messages("email")
```

如果你在 HTTP 处理器中调用 `validation.Validate`，请将 `r` 作为上下文（Context）传入，并使用 `web.InvalidErrors` 返回验证失败信息。Laravel 会将浏览器请求连同错误信息重定向回表单页面，或者向 API 客户端返回列出这些错误的 `422` JSON 响应：

```go
func Import(r *web.Request) *web.Response {
	user := ImportedUser{
		Name:  "Taylor",
		Email: "not-an-email",
	}

	failed, err := validation.Validate(r, &user)
	if err != nil {
		return web.Fail(err)
	}

	if len(failed) > 0 {
		return web.InvalidErrors(failed)
	}

	// Store the user...

	return web.RedirectRoute("users.index")
}
```

<a id="testing" name="testing"></a>
## 测试

测试客户端的响应对象提供了用于验证错误的断言方法。它们会从 JSON 响应或重定向后的 Session 中读取错误信息：

```go
package feature_test

import (
	"testing"

	"app/tests"
)

func TestAPostNeedsATitle(t *testing.T) {
	client := tests.New(t)

	client.PostJSON("/posts", map[string]any{"title": "", "body": "Hello, world."}).
		AssertStatus(422).
		AssertInvalid("title").
		AssertInvalidMessage("title", "is required").
		AssertValid("body")
}
```

`AssertInvalidMessage` 会检查该字段的某条错误消息是否包含指定文本。不传任何字段调用 `AssertValid()` 则会检查是否完全没有任何错误。对于包含[多个表单](#pages-with-several-forms)的页面，可以使用 `AssertInvalidIn("login", "email")`、`AssertInvalidMessageIn` 和 `AssertValidIn` 来检查指定命名错误包中的错误。

验证失败的浏览器表单会返回其来源页面。因此，要测试表单，请使用 `From` 指定从该页面发送请求，然后检查重定向、错误信息以及 Laravel 闪存到 Session 中的输入数据：

```go
import "net/url"

client.From("/posts/create").
	Post("/posts", url.Values{"title": {""}, "body": {"Hello, world."}}).
	AssertRedirectBackWithErrors("title").
	AssertSessionHasInput("body", "Hello, world.")
```

要了解更多信息，请查阅测试指南中关于[重定向回上一页](/go/docs/0.x/testing#redirecting-back)的章节。
