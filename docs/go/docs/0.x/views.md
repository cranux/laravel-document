# 视图

- [简介](#introduction)
- [创建和渲染视图](#creating-and-rendering-views)
    - [嵌套视图目录](#nested-view-directories)
    - [判断视图是否存在](#determining-if-a-view-exists)
    - [将视图渲染为字符串](#rendering-a-view-to-a-string)
- [向视图传递数据](#passing-data-to-views)
    - [与所有视图共享数据](#sharing-data-with-all-views)
    - [传递 HTML 标记](#passing-markup)
- [渲染视图片段](#rendering-fragments)
- [重载与部署视图](#reloading-and-deploying-views)
- [来自扩展包的视图](#views-from-packages)
- [测试视图](#testing-views)

<a id="introduction" name="introduction"></a>
## 简介

直接在路由处理器中以字符串形式返回完整的 HTML 文档并不实用。视图将 HTML 分离到 `resources/views` 目录下的专用文件中，使处理器能够专注于加载页面所需的数据。

Laravel 的视图是使用 Go 的 [`html/template`](https://pkg.go.dev/html/template) 编写的[模板](/go/docs/0.x/templates)，它会根据值出现的位置（例如 HTML 文本、属性或 URL）对每个值进行转义。例如，`resources/views/greeting.html` 中的一个简单问候视图如下所示：

```html
<!-- resources/views/greeting.html -->

<html>
    <body>
        <h1>Hello, {{.}}</h1>
    </body>
</html>
```

新的 Laravel 应用大多使用 [Inertia](/go/docs/0.x/inertia) 和 React 构建界面，这也是交互式 Web 应用的最佳选择。但当你需要服务端渲染的 HTML 页面（包括配合 [htmx](https://htmx.org) 等工具使用）、Inertia 的[根视图](/go/docs/0.x/inertia#the-root-view)以及 HTML [邮件](/go/docs/0.x/mail)时，视图依然非常有用。

> [!NOTE]
> 想了解循环、布局和辅助函数等模板语法的详细信息？请参阅[模板指南](/go/docs/0.x/templates)。

<a id="creating-and-rendering-views" name="creating-and-rendering-views"></a>
## 创建和渲染视图

要创建视图，只需在 `resources/views` 中放置一个扩展名为 `.html` 的文件，然后在处理器中使用 `web.View` 返回它：

```go
package greetings

import "go.laravel.com/web"

func Show(r *web.Request) *web.Response {
	return web.View("greeting", "James")
}
```

第一个参数是视图名称（即其在 `resources/views` 中不含 `.html` 扩展名的路径），第二个参数是要传递给视图的数据，视图中通过 `.` 来读取该数据。对于不需要数据的视图，可以传入 `nil`，例如 `web.View("about", nil)`。

视图会在处理器返回后立即渲染。如果视图不存在，或者读取了数据中不存在的字段，Laravel 会响应一个 `500` 错误。在[调试模式](/go/docs/0.x/errors#debug-mode)下，错误页面会指出具体的视图名称和出错的行号。

对于不需要任何处理器逻辑或专属数据的静态页面，可以直接在 `routes/web.go` 中使用 [`route.View("/about", "about", nil)`](/go/docs/0.x/routing#view-and-inertia-routes) 进行注册。

<a id="nested-view-directories" name="nested-view-directories"></a>
### 嵌套视图目录

视图可以组织在 `resources/views` 下的子目录中。使用“点”表示法来引用嵌套视图，因此 `resources/views/admin/profile.html` 可以作为 `admin.profile` 来渲染：

```go
return web.View("admin.profile", user)
```

视图可以使用相同的点表示法引入其他嵌套视图，例如 `{{template "admin.sidebar" .}}`。由于点号代表目录层级，因此请不要在文件名中使用点号。

<a id="determining-if-a-view-exists" name="determining-if-a-view-exists"></a>
### 判断视图是否存在

有时，一个页面会为部分记录使用专属视图，而为其余记录使用共享视图，例如在定价页面中为少数套餐提供自定义布局。要在渲染视图前检查其是否存在，可以使用请求对象和视图名称调用 `view.Exists`。它会同时检查你的应用视图以及由[扩展包](#views-from-packages)注册的视图：

```go
name := "plans." + plan.Slug
if !view.Exists(r, name) {
	name = "plans.default"
}

return web.View(name, plan)
```

<a id="rendering-a-view-to-a-string" name="rendering-a-view-to-a-string"></a>
### 将视图渲染为字符串

有时你只需要视图渲染后的 HTML，而不是返回一个 HTTP 响应，例如将生成的报告保存到[文件存储](/go/docs/0.x/filesystem)中。使用请求对象、视图名称和数据调用 `view.Render`，它会以字节切片形式返回 HTML：

```go
package reports

import (
	"go.laravel.com/storage"
	"go.laravel.com/view"
	"go.laravel.com/web"
)

type Summary struct {
	Month  string
	Orders int
}

func Store(r *web.Request) *web.Response {
	html, err := view.Render(r, "reports.summary", Summary{Month: "October", Orders: 42})
	if err != nil {
		return web.Fail(err)
	}

	if err := storage.From(r).Put(r, "reports/october.html", html); err != nil {
		return web.Fail(err)
	}

	return web.Redirect("/reports")
}
```

在[任务](/go/docs/0.x/queues)或[命令](/go/docs/0.x/console)中，请传入它接收到的 `ctx` 来代替 `r`。在没有请求对象的情况下，视图仍然可以使用 `route` 构建链接并读取 `config`，但诸如 `csrfField`、`auth` 和 `head` 等读取请求信息的辅助函数会导致渲染失败。

> [!WARNING]
> 站点的主布局通常会调用 `head`，因此继承该布局的视图在任务或命令中会渲染失败。请为这类视图单独创建一个不调用任何请求相关辅助函数的小型布局。

<a id="passing-data-to-views" name="passing-data-to-views"></a>
## 向视图传递数据

视图从处理器接收一个值。大多数页面需要展示多项内容，例如标题和用户列表，因此可以传入一个结构体，结构体中的每个字段都会成为视图可按名称读取的值。例如，下面的处理器会加载用户并将其连同标题一起传递给视图，使下方的视图能够遍历 `.Users` 并渲染 `{{.Title}}`：

```go
package users

import (
	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

type IndexPage struct {
	Title string
	Users []models.User
}

func Index(r *web.Request) *web.Response {
	users, err := model.Query[models.User]().OrderBy("name").Get(r)
	if err != nil {
		return web.Fail(err)
	}

	return web.View("users.index", IndexPage{Title: "Users", Users: users})
}
```

```html
<!-- resources/views/users/index.html -->

<h1>{{.Title}}</h1>

<ul>
    {{range .Users}}
        <li>{{.Name}}</li>
    {{end}}
</ul>
```

视图只能读取已导出的字段和方法，因此请以大写字母开头命名它们。当多个处理器渲染同一个视图时，定义结构体尤其有帮助，因为编译器会检查每个处理器是否都提供了正确的字段。你也可以传入 `map[string]any`，但如果键名拼写错误，视图只会渲染为空内容而不会报错。

<a id="sharing-data-with-all-views" name="sharing-data-with-all-views"></a>
### 与所有视图共享数据

当应用中的每个视图都需要同一个值（例如客服邮箱地址）时，请使用 `config` 辅助函数从[配置](/go/docs/0.x/configuration)中读取，而不必在每个处理器中逐一传递：

```html
<a href="mailto:{{config.Mail.FromAddress}}">Contact support</a>
```

对于配置中未保存的值，可以在 `bootstrap/app.go` 的 `ViewFuncs` 选项中添加一个返回该值的函数。欲了解具体做法，请参阅模板指南中的[自定义函数](/go/docs/0.x/templates#functions-of-your-own)一节。

对于随每次请求而变化的数据（例如用户当前所在的团队），可以在[中间件](/go/docs/0.x/middleware)中调用 `view.Share`。`view.Share` 会返回一个携带该值的请求副本，因此请将该副本传递给 `next`。只有在该请求期间渲染的视图才会接收到此共享值：

```go
package teams

import (
	"go.laravel.com/model"
	"go.laravel.com/view"
	"go.laravel.com/web"

	"app/models"
)

func ShareCurrent(r *web.Request, next web.Next) *web.Response {
	id, ok := r.Session().Value[int64]("team_id")
	if !ok {
		return next(r)
	}

	team, err := model.Find[models.Team](r, id)
	if err != nil {
		return web.Fail(err)
	}

	return next(view.Share(r, "team", team))
}
```

在 `bootstrap/app.go` 中使用 `m.Web.Append(web.MiddlewareFunc(teams.ShareCurrent))` 将 `ShareCurrent` 添加到 `web` 中间件组。之后，该请求渲染的每一个视图（包括布局）都可以通过 `shared` 读取该团队信息；如果请求未共享该名称的数据，`shared` 将不会返回任何内容：

```html
{{with shared "team"}}<span>{{.Name}}</span>{{end}}
```

当两个中间件使用相同的名称共享值时，视图将接收到更靠近处理器的那个中间件所共享的值。你无需手动共享当前已登录的用户，因为 `{{user}}` 可以在任意视图中直接返回当前用户（如果是访客则返回空）。

<a id="passing-markup" name="passing-markup"></a>
### 传递 HTML 标记

由于视图会转义输出的每一个字符串，因此在处理器中构建的原始 HTML 会以纯文本形式显示。当你想渲染受信任的 HTML 标记（例如从 Markdown 转换而来的文章正文）时，请将其作为 `template.HTML` 类型传递给视图。下面代码中的 `renderMarkdown` 是你使用自选库转换 Markdown 的自定义函数：

```go
package posts

import (
	"html/template"

	"go.laravel.com/model"
	"go.laravel.com/web"

	"app/models"
)

type ShowPage struct {
	Post models.Post
	Body template.HTML
}

func Show(r *web.Request) *web.Response {
	post, err := model.Find[models.Post](r, r.PathValue("post"))
	if err != nil {
		return web.Fail(err)
	}

	return web.View("posts.show", ShowPage{Post: post, Body: template.HTML(renderMarkdown(post.Body))})
}
```

随后视图就会将 `{{.Body}}` 作为 HTML 标记输出。

> [!WARNING]
> 切勿在未先进行转义或清理（sanitize）的情况下将不受信任的用户输入转换为 `template.HTML`。未经转义的 HTML 会按原样渲染，从而可能引发跨站脚本（XSS）攻击。

<a id="rendering-fragments" name="rendering-fragments"></a>
## 渲染视图片段

有时，一个请求只需要页面中的某一部分内容，例如 [htmx](https://htmx.org) 在表单提交后原地替换的表单区域。你无需在第二个视图中重复编写标记，只需渲染现有视图中的单个命名块即可。例如，下面的视图将其表单定义为一个名为 `form` 的块：

```html
<!-- resources/views/posts/create.html -->

{{template "layout" .}}

{{define "content"}}{{template "form" .}}{{end}}

{{define "form"}}
<form method="POST" action="/posts" hx-post="/posts" hx-swap="outerHTML">
    {{csrfField}}
    <input name="title" value="{{old "title" .}}">
    {{with error "title"}}<p class="error">{{.}}</p>{{end}}
</form>
{{end}}
```

在响应上调用 `Fragment`，即可仅渲染 `form` 块，而不包含布局或页面的其余部分：

```go
return web.View("posts.create", "").Fragment("form")
```

如果单个处理器既服务完整页面加载，又服务局部更新，则仅在请求要求获取页面片段时调用 `Fragment`。htmx 会在其每次请求中发送一个 `HX-Request` 请求头：

```go
res := web.View("posts.create", "")
if r.Header.Get("HX-Request") != "" {
	res = res.Fragment("form")
}

return res
```

现在，正常访问 `/posts/create` 会渲染完整页面，而 htmx 请求只会收到 `form` 块。

当 htmx 原地替换的表单未通过[验证](/go/docs/0.x/validation)时，请将带有错误信息的表单直接返回，而不是进行重定向。使用 `errors.AsType` 捕获验证错误，并通过 `WithErrors` 将其传递给视图，这样视图中的 `error` 和 `errors` 辅助函数就能显示这些错误：

```go
package posts

import (
	"errors"
	"net/http"

	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type StorePost struct {
	Title string `json:"title"`
}

func (f *StorePost) Rules() validation.Rules {
	return validation.For(f, rule.Field(&f.Title, rule.Required, rule.Max(255)))
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[StorePost]()
	if err != nil {
		invalid, ok := errors.AsType[*web.InputError](err)
		if !ok {
			return web.Fail(err)
		}

		return web.View("posts.create", form.Title).
			Fragment("form").
			WithErrors(invalid).
			WithStatus(http.StatusUnprocessableEntity)
	}

	// Store the post...

	return web.Redirect("/posts")
}
```

由于处理器没有进行重定向，Laravel 不会闪存旧输入数据。你需要像该处理器对 `form.Title` 所做的那样，自行将用户输入的内容传递给视图，然后由视图将其作为默认值提供给 `old`。默认情况下，htmx 不会替换 `422` 响应的内容，因此请[对其响应处理进行相应配置](https://htmx.org/docs/#response-handling)。

<a id="reloading-and-deploying-views" name="reloading-and-deploying-views"></a>
## 重载与部署视图

在[调试模式](/go/docs/0.x/configuration#debug-mode)下，Laravel 会从磁盘上的 `resources/views` 读取视图，并在文件发生更改时重新读取，因此你的修改无需重启应用即可生效。当 `npm run dev` 运行时，保存视图还会自动刷新浏览器中的页面。

在非调试模式下，Laravel 使用编译进应用二进制文件中的视图。新建应用会在 `resources/resources.go` 中嵌入 `resources/views` 目录，并在 `bootstrap/app.go` 中将其作为 `Views` 选项传递给 Laravel，因此你的服务器无需额外放置 `resources/views` 副本。Laravel 会在应用启动时解析每一个视图，如果某个视图存在语法错误，应用会中止启动并报告包含该文件名的错误。

<a id="views-from-packages" name="views-from-packages"></a>
## 来自扩展包的视图

提供页面或邮件功能的[扩展包](/go/docs/0.x/packages)会将自己的视图嵌入其模块中，然后在 `Register` 方法中使用 `app.Views` 将它们注册到某个命名空间下：

```go
//go:embed views
var views embed.FS

func (q *Quotes) Register(app *laravel.Registrar) error {
	files, err := fs.Sub(views, "views")
	if err != nil {
		return err
	}
	app.Views("inspire", files)

	return nil
}
```

扩展包视图通过 `namespace::` 前缀进行引用，因此 `inspire::quote` 会解析为扩展包中的 `views/quote.html`。Laravel 自身的[邮件组件](/go/docs/0.x/mail#mail-components)位于 `mail` 命名空间中。

要在应用中覆盖扩展包的视图，请将自定义视图放置在 `resources/views/vendor/inspire/quote.html`，Laravel 在回退到扩展包自带的副本之前会优先检查该路径。如果想基于扩展包的副本开始修改，可以使用命名空间和视图名称运行 `vendor:publish`，然后编辑它生成的文件：

```shell
laravel vendor:publish inspire quote
```
<a id="testing-views" name="testing-views"></a>
## 测试视图

在你的 [HTTP 测试](/go/docs/0.x/testing) 中，你可以断言响应渲染了哪个视图，并检查传递给它的数据：

```go
package feature_test

import (
	"testing"

	"app/database/factories"
	"app/models"
	"app/tests"
)

func TestTheUsersPageListsUsers(t *testing.T) {
	client := tests.New(t)
	client.Create(factories.User, func(u *models.User) { u.Name = "Taylor" })

	client.Get("/users").
		AssertOK().
		AssertViewIs("users.index").
		AssertViewHas("Users.0.Name", "Taylor").
		AssertViewWhere("Users", func(users []models.User) bool { return len(users) == 1 })
}
```

`AssertViewHas`、`AssertViewMissing`、`AssertViewPresent` 和 `AssertViewWhere` 接受以点号分隔的结构体字段、map 键和列表索引路径，并检查直接传递给 `web.View` 的数据（而非由中间件[共享](#sharing-data-with-all-views)的数据）。若要对渲染后的 HTML 输出本身进行断言，请使用 `AssertSee`，无论视图是否对文本进行了转义，它都能匹配，因此 `AssertSee("Tom & Jerry")` 可以匹配 `Tom &amp; Jerry`。

若要一次性检查整个页面，请向 `AssertRenders` 传入视图名称和你期望的数据。Laravel 会使用该响应对应的请求和会话来渲染该视图并对比 HTML，显示两者之间的差异：

```go
client.Get("/greeting").AssertOK().AssertRenders("greeting", "James")
```
