# 模板

- [简介](#introduction)
- [显示数据](#displaying-data)
    - [转义](#escaping)
    - [缺失数据](#missing-data)
    - [向脚本传递数据](#passing-data-to-scripts)
    - [字面量花括号](#literal-braces)
    - [注释](#comments)
- [表达式](#expressions)
    - [值、字段与元素](#values-fields-and-items)
    - [运算符](#operators)
- [控制结构](#control-structures)
    - [If 语句](#if-statements)
    - [检查值](#checking-values)
    - [循环](#loops)
    - [循环索引](#the-loop-index)
    - [设置变量](#setting-variables)
- [布局](#layouts)
    - [引入视图](#including-views)
- [组件](#components)
    - [组件属性](#component-attributes)
- [Laravel 辅助函数](#laravels-helpers)
    - [使用 Vite 管理资源](#assets-with-vite)
    - [URL](#urls)
    - [Head 元数据](#head-metadata)
    - [表单与 CSRF](#forms-and-csrf)
    - [验证错误与旧输入](#validation-errors-and-old-input)
    - [用户与权限](#users-and-abilities)
    - [功能开关](#feature-flags)
    - [Session 数据](#session-data)
- [格式化值](#formatting-values)
    - [处理列表](#working-with-lists)
    - [自定义函数](#functions-of-your-own)
- [空白控制](#whitespace-control)
- [调试模板](#debugging-templates)

<a id="introduction" name="introduction"></a>
## 简介

大多数页面都需要比固定 HTML 更丰富的动态内容。例如，订单页面会列出已登录用户的订单，注册表单会显示上一次提交时的错误信息，而每个页面都会共用相同的页眉和页脚。Laravel 的[视图](/go/docs/0.x/views)使用 Go 的 [`html/template`](https://pkg.go.dev/html/template) 包编写，它为你提供了条件判断、循环、布局和组件，并且会根据值出现的位置对每个值进行转义。Laravel 还为大多数页面共用的工作添加了辅助函数，例如链接到路由、保护表单以及加载资源。

> [!NOTE]
> 要了解视图文件存放在哪里以及处理器如何向其传递数据，请查阅[视图指南](/go/docs/0.x/views)。有关完整的模板语言参考，请查阅 [`text/template`](https://pkg.go.dev/text/template) 包的文档，`html/template` 与其共用相同的语法。

<a id="displaying-data" name="displaying-data"></a>
## 显示数据

要显示传递给视图的数据，请将其包裹在双花括号中。视图会从其处理器接收一个值，在视图中用 `.` 表示，而 `.Title` 则用于读取该值的 `Title` 字段。例如，如果处理器返回 `web.View("posts.show", post)`，你的模板可以像这样显示该文章：

```html
<!-- resources/views/posts/show.html -->

<article>
    <h1>{{.Title}}</h1>
    <p>{{.Votes}} votes</p>
</article>
```

任何[表达式](#expressions)都可以在花括号内使用，包括传递给[格式化函数](#formatting-values)的值：

```html
Hello, {{.User.Name | upper}}. You have {{len .Orders}} orders.
```

你也可以在 HTML 属性中显示值，例如图片的 URL 或其替代文本。像在普通 HTML 中一样为属性值加上引号即可：

```html
<img src="{{.User.AvatarURL}}" alt="{{.User.Name}}">
```

每个视图还可以使用 `config` 读取应用的名称、URL 及其他设置，例如 `{{config.App.Name}}`。

<a id="escaping" name="escaping"></a>
### 转义

每个值都会根据其出现的位置进行转义，因此包含 `<script>` 标签的用户输入会显示为纯文本，永远不会被执行。用户输入的 `javascript:` 链接会被渲染为 `#ZgotmplZ`，不会跳转到任何地方；而 `style` 属性中的值也无法添加用户自行指定的背景图片。布尔值会显示为 `true` 或 `false`，例如 `aria-expanded="{{.Open}}"`。

切片会以 Go 自身的格式显示，例如 `[go web]`。要将列表显示为可读文本，请使用 `join` 连接其元素：`{{.Tags | join ", "}}`。

要原样显示你信任的 HTML（例如你自己 Markdown 渲染器的输出），请从处理器中将其作为 `template.HTML` 传递。要了解更多信息，请查阅视图指南中的[传递标记语言](/go/docs/0.x/views#passing-markup)一节。

<a id="missing-data" name="missing-data"></a>
### 缺失数据

当视图读取其数据中不存在的字段（例如拼写错误的 `{{.Titel}}`）时，渲染会失败。当通过 nil 指针读取字段时（例如在 `User` 为 nil 的访客页面上读取 `{{.User.Name}}`），渲染同样会失败。要仅在值存在时才显示内容，请使用 `with`。当值为空或 nil 时，它会跳过主体部分；而在主体内部，`.` 即代表该值：

```html
{{with .User}}
    Hello, {{.Name}}
{{else}}
    Hello, guest
{{end}}
```

map 则宽容得多，读取不存在的键时不会渲染任何内容。直接显示 nil 指针时会渲染为 `<nil>`，因此请使用 `default` 为可空列提供默认值：

```html
<p>{{.Bio | default "No bio yet."}}</p>
```

<a id="passing-data-to-scripts" name="passing-data-to-scripts"></a>
### 向脚本传递数据

有时页面上的脚本需要来自处理器的数据，例如图表的数据点。在 `<script>` 元素内部，值会被直接写为 JavaScript 值，因此切片会变成数组，字符串会自动加上引号：

```html
<script>
    const points = {{.Points}};
</script>
```

对于保存 JavaScript 的属性（例如 Alpine 的 `x-data`），请使用 `json` 将值编码为 JSON。请务必为该属性加上引号：

```html
<div x-data="{{json .Chart}}"></div>
```

> [!WARNING]
> 不要在 `<script>` 元素内部使用 `json`。视图已经会在该位置将值写为 JavaScript，因此 `json` 的输出会变成带引号的字符串，而不是对象。

<a id="literal-braces" name="literal-braces"></a>
### 字面量花括号

一些前端库（例如 Vue）也会在标记中使用 `{{ ... }}`。要将这些花括号直接写入页面而不让视图解析它们，请将其作为字符串输出。反引号中的字符串会原样保留其中的所有内容，因此你可以在其中编写较长的标记而无需逐个转义花括号：

```html
<div id="app">{{`{{ message }} from {{ sender }}`}}</div>
```

<a id="comments" name="comments"></a>
### 注释

`html/template` 会移除视图中的所有 HTML 注释，因此 `<!-- ... -->` 永远不会到达浏览器。如果你想为下一位编辑该视图的人留下备注，请改写模板注释：

```html
{{/* The public page of a published post. */}}
<h1>{{.Title}}</h1>
```

如果邮件视图需要 Outlook 条件注释，请使用 [`mso`](/go/docs/0.x/mail#outlook) 函数来编写。

<a id="expressions" name="expressions"></a>
## 表达式

<a id="values-fields-and-items" name="values-fields-and-items"></a>
### 值、字段与元素

字符串使用双引号，或者使用反引号来表示保留反斜杠原样的原始字符串。数字以及布尔值 `true` 和 `false` 的写法与 Go 中相同。模板没有用于列表和 map 的原生语法，因此请使用 `list` 和 `dict` 来构建它们：

```html
{{"Hello"}} {{`C:\Reports`}} {{42}} {{3.14}} {{true}}

{{$zones := list "UTC" "America/Chicago"}}
{{$sizes := dict "small" 12 "large" 18}}
```

使用点号读取字段或 map 的键。当键不是有效名称（例如 `first-name`）时，或者当你想按位置获取列表中的元素时，请使用 `index`。位置从 0 开始，而 `last` 返回列表的最后一个元素。`slice` 用于截取列表的一部分，`len` 用于统计元素数量：

```html
{{.User.Name}}
{{.Settings.theme}}
{{index .Settings "first-name"}}
{{(index .Orders 0).Number}}
{{(last .Orders).Number}}
{{slice .Items 1 3 | join ", "}}
{{len .Orders}}
```

字段也可以是一个方法。不带参数的方法读取方式与字段相同，而带参数的方法则将参数放在方法名之后并以空格分隔，例如 `{{.CreatedAt.Format "January 2, 2006"}}`。如果方法返回一个值和一个错误，当错误不为 nil 时渲染会失败。

<a id="operators" name="operators"></a>
### 运算符

模板没有诸如 `==` 或 `+` 之类的运算符。比较和逻辑运算都是函数，并且与所有函数一样，它们将参数放在函数名之后：

| 函数 | 含义 |
| --- | --- |
| `eq` `ne` `lt` `le` `gt` `ge` | 比较运算：`eq .Status "paid"`。`eq` 还可以接收多个值，当第一个值匹配其余任意一个值时即成立：`eq .Status "paid" "refunded"`。 |
| `and` `or` `not` | 布尔逻辑运算。`and` 会在遇到第一个空值时停止，因此 `and .User .User.Verified` 对访客来说也是安全的。 |
| `print`、`printf` | 将值拼接为文本：`print "Order #" .ID`，或像 `fmt.Sprintf` 一样格式化输出：`printf "%.2f" .Average`。 |
| `x \| function` | 管道，将 `x` 作为该函数的最后一个参数传入：`.Name \| upper`。 |
| `(...)` | 对嵌套在另一个调用中的调用进行分组：`len (index .Orders 0).Items`。 |

比较不同类型的值（例如数字 `1` 与文本 `"1"`）会导致渲染失败，并报错 `"incompatible types for comparison"`。模板没有算术运算，因此请使用[列表函数](#working-with-lists)中的 `sum` 来求和，或者在处理器中先计算好。如果要在两个值之间进行内联选择，可以编写一个简短的 `if`，例如 `{{if .Active}}Active{{else}}Inactive{{end}}`。

<a id="control-structures" name="control-structures"></a>
## 控制结构

<a id="if-statements" name="if-statements"></a>
### If 语句

大多数页面会根据数据展示不同的内容，例如向尚未下过任何订单的客户显示提示信息。使用 `if`、`else if` 和 `else` 来选择要渲染的内容：

```html
{{if eq (len .Orders) 1}}
    <p>You have one order.</p>
{{else if .Orders}}
    <p>You have {{len .Orders}} orders.</p>
{{else}}
    <p>You haven't ordered anything yet.</p>
{{end}}
```

使用 `not` 对条件取反，例如 `{{if not .User.Verified}}`。

要仅在特定环境中渲染某些内容（例如在生产环境中加载统计脚本），请比较来自 `config` 的应用[环境](/go/docs/0.x/configuration#determining-the-current-environment)：

```html
{{if eq config.App.Env "production"}}
    <script defer src="/js/analytics.js"></script>
{{end}}
```

<a id="checking-values" name="checking-values"></a>
### 检查值

当值不为空时条件即成立，因此 `{{if .Orders}}` 用于检查是否有任何订单，而 `{{if .Coupon}}` 用于检查是否设置了 `*Coupon`。以下值会被视为空：

| 值 | 何时为空 |
| --- | --- |
| 布尔值 | `false`。 |
| 数字 | `0`。 |
| 字符串 | `""`。 |
| 切片或 map | 不含元素，或为 nil。 |
| 指针或接口 | nil。 |

结构体永远不会为空，即使是零值的 `time.Time` 也不例外。要检查时间是否已设置，请调用其 `IsZero` 方法，例如 `{{if not .ShippedAt.IsZero}}`，或者将可空列存储为 `*time.Time`（当数据库列为 `NULL` 时其值为 nil）。

<a id="loops" name="loops"></a>
### 循环

要渲染列表，请使用 `range` 遍历切片、map 或数字。在循环内部，`.` 表示当前项，而 `$` 仍然指向视图的数据。你可以为当前项命名（例如 `$user`），并添加一个在没有可遍历内容时渲染的 `else` 分支：

```html
<ul>
    {{range $user := .Users}}
        <li>{{$user.Name}} of {{$.Team.Name}}</li>
    {{else}}
        <li>No users yet.</li>
    {{end}}
</ul>
```

要同时遍历 map 的键和值，请为两者分别命名。map 会按键的顺序进行遍历，因此每次渲染输出的列表顺序都是一致的：

```html
{{range $name, $score := .Scores}}
    {{$name}}: {{$score}}
{{end}}
```

你可以使用 `{{continue}}` 跳过当前项，或使用 `{{break}}` 提前结束循环：

```html
{{range .Users}}
    {{if not .Active}}{{continue}}{{end}}
    {{if gt .Rank 10}}{{break}}{{end}}

    <li>{{.Name}}</li>
{{end}}
```

<a id="the-loop-index" name="the-loop-index"></a>
### 循环索引

当你为切片命名两个变量时，第一个变量是当前项的索引，从 0 开始。索引仅在第一项时为空（0），因此 `{{if $i}}` 会在除第一项之外的每一项前输出分隔符：

```html
{{range $i, $tag := .Tags}}{{if $i}}, {{end}}{{$tag}}{{end}}
```

要标记第一项，可以将其索引与 `0` 进行比较，例如 `<li class="{{if eq $i 0}}first{{end}}">`。
<a id="setting-variables" name="setting-variables"></a>
### 设置变量

当你多次使用同一个值时（例如订单总额），可以使用 `:=` 将其赋值给变量：

```html
{{$total := sum "Total" .Orders}}
<p>Total: {{$total}}</p>
```

如需随后修改变量的值，请使用 `=` 进行赋值。在循环内部修改的变量会在下一个元素以及循环结束后保持其新值，因此循环可以记住上一个元素。例如，下面这个按状态排序的订单列表会在每次状态变化时显示一个标题：

```html
{{$status := ""}}
{{range .Orders}}
    {{if ne .Status $status}}
        <h2>{{title .Status}}</h2>
        {{$status = .Status}}
    {{end}}

    <p>#{{.Number}}</p>
{{end}}
```

而 `with` 会为其主体内部将 `.` 设置为某个指定的值，并在该值为空时跳过主体内容：

```html
{{with .Coupon}}<p>Coupon {{.Code}} applied.</p>{{end}}
```

如果逻辑稍显复杂，请编写一个[自定义函数](#functions-of-your-own)，或在处理器中先计算出该值再传入视图。

<a id="layouts" name="layouts"></a>
## 布局

应用中的大多数页面都共享相同的外层结构，例如页眉、导航栏和页脚。只需在布局中定义一次这种共享结构，并用 `block` 标记出每个供页面填充的位置即可。块内部的标记即为它的默认内容：

```html
<!-- resources/views/layout.html -->

<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        {{head}}
        {{vite "resources/css/app.css"}}
    </head>
    <body>
        {{block "sidebar" .}}
            <nav><a href="/users">Users</a></nav>
        {{end}}

        <main>
            {{block "content" .}}{{end}}
        </main>
    </body>
</html>
```

然后，每个页面使用 `template` 渲染该布局，并使用 `define` 填充所需的块：

```html
<!-- resources/views/users/index.html -->

{{template "layout" .}}

{{define "content"}}
<ul>
    {{range .Users}}
        <li>{{.Name}}</li>
    {{end}}
</ul>
{{end}}
```

页面未定义的任何块都会保留布局中的默认内容，例如上面的侧边栏。Laravel 会将每个视图与其引入的文件一起解析，因此 `users.index` 中定义的 `content` 绝不会出现在其他页面中。若要在某个页面中替换侧边栏，只需同时定义该块即可：

```html
{{define "sidebar"}}<p>Filter users by role.</p>{{end}}
```

页面中定义的块会完全替换布局的默认内容。若想保留默认导航并在此基础上追加内容，请将导航拆分为一个单独的视图，并在布局和页面中同时[引入它](#including-views)。

`head` 会通过应用的标题模板渲染页面的 `<title>`（例如 `Users · Laravel`），同时渲染该页面的 [head 元数据](/go/docs/0.x/head)所设置的描述和社交标签。页面也可以通过向 `head` 传入参数来设置自己的标题，例如 `{{head "Users"}}`。`head` 会在调用它的位置输出这些标签，因此若在页面的 `content` 块中调用，标签就会被输出到 `<body>` 中。为了让页面能够设置标题，请将布局中的 `head` 调用包裹在一个独立的块中：

```html
{{block "head" .}}{{head}}{{end}}
```

之后，页面就可以定义 `head` 块，并可以根据自身数据来构建标题：

```html
{{define "head"}}{{head (print "Orders for " .Customer.Name)}}{{end}}
```

布局也可以继承另一个布局。例如，`resources/views/admin/layout.html` 可以渲染 `layout`，并将 `content` 定义为后台菜单后紧跟 `{{block "admin" .}}{{end}}`。接着，每个后台页面渲染 `admin.layout` 并填充 `admin` 块。任何块也可以作为[片段](/go/docs/0.x/views#rendering-fragments)单独渲染，例如供 htmx 原地替换的表单。

<a id="including-views" name="including-views"></a>
### 引入视图

有些标记会在页面内重复出现，例如文章列表中的每一篇文章卡片。要在一个视图中引入另一个视图，请使用 `template` 指定视图名称，并传入它所需的数据：

```html
{{range .Posts}}
    {{template "posts.card" .}}
{{end}}
```

`template` 只能传入一个值。如果需要传入多个值，可以使用 `dict` 构建一个映射（map），它以成对的方式接收名称和值：

```html
{{template "posts.card" (dict "Post" . "Compact" true)}}
```

`template` 接收的是直接写在视图中的视图名称，而不是数据中的某个值。如果需要在运行时动态选择视图（例如为某些套餐提供专属页面），请在处理器中决定视图名称。要了解具体做法，请参阅视图指南中关于[判断视图是否存在](/go/docs/0.x/views#determining-if-a-view-exists)的章节。

<a id="components" name="components"></a>
## 组件

大多数应用会在许多页面中重复使用按钮和卡片等小型标记片段。只需将每个片段作为视图在 `resources/views/components` 中编写一次，然后在任何需要的地方引入即可。对于包裹其他标记的组件（例如包裹内容的卡片），可将这段标记作为它的其中一个值传入：

```html
<!-- resources/views/components/card.html -->

<section class="card">
    <h2>{{.Title}}</h2>
    {{.Content}}
</section>
```

视图不能直接在 `template` 调用内部编写卡片内容。相反，页面需要将每张卡片的内容写成独立的块，然后由 `render` 将该块渲染为 HTML 供卡片展示。该块会读取你传递给 `render` 的数据，在本例中即页面自身的数据：

```html
{{template "components.card" (dict "Title" "Orders" "Content" (render "orders" .))}}
{{template "components.card" (dict "Title" "Invoices" "Content" (render "invoices" .))}}

{{define "orders"}}<p>{{len .Orders}} this week</p>{{end}}
{{define "invoices"}}<p>{{len .Invoices}} unpaid</p>{{end}}
```

`render` 在渲染块时会自动对块内的值进行转义，因此卡片会直接显示 `render` 返回的 HTML，而不会再次转义。

<a id="component-attributes" name="component-attributes"></a>
### 组件属性

可复用组件通常需要接收额外的 HTML 属性，例如 class 或 `data-` 属性。你可以将属性作为映射（map）接收，并使用 `merge` 将它们输出到组件元素上，`merge` 会同时合并组件的默认属性。页面传入的 `class` 或 `style` 会追加到默认值之后，而页面传入的其他任何属性则会替换默认值：

```html
<!-- resources/views/components/button.html -->

<button {{merge .Attrs (dict "type" "button" "class" "btn")}}>{{.Label}}</button>
```

```html
{{template "components.button" (dict
    "Label" "Ship order"
    "Attrs" (dict "type" "submit" "class" "mr-2" "data-order" .ID "disabled" (not .CanShip))
)}}
```

```html
<button class="btn mr-2" data-order="42" disabled type="submit">Ship order</button>
```

与 `{{...}}` 一样，`merge` 会对每个属性的值进行转义。值为 `true` 时会仅输出属性名（如 `disabled`），而为 `false` 时则会省略该属性。

<a id="laravels-helpers" name="laravels-helpers"></a>
## Laravel 辅助函数

Laravel 为每个视图提供了处理大多数页面通用任务的函数，例如加载前端资源、生成 URL、渲染 head 元数据、保护表单以及读取会话数据。每个辅助函数都会从渲染上下文中读取所需内容（例如当前请求），因此你无需手动向下传递请求对象。

所有辅助函数都适用于由 `web.View` 渲染的视图，以及由 [`view.Render`](/go/docs/0.x/views#rendering-a-view-to-a-string) 配合请求渲染的视图。[邮件视图](/go/docs/0.x/mail#mail-views)或由任务、命令渲染的视图没有请求对象。在这些场景下，读取请求的辅助函数会导致渲染失败：`csrfField`、`csrfToken`、`old`、`selected`、`checked`、`error`、`errors`、`session`、`auth`、`guest`、`can`、`cannot` 和 `head`。其余辅助函数仍然可用：`user` 返回空值；`feature` 可用于应用级功能开关或在传入作用域时生效；`route` 和 `url` 会构建以 `APP_URL` 开头的 URL；而 `vite`、`viteAsset` 和 `vendorAsset` 仅需要应用实例即可。

<a id="assets-with-vite" name="assets-with-vite"></a>
### 使用 Vite 管理资源

你的布局通过 [Vite](/go/docs/0.x/vite) 加载脚本和样式。`vite` 会为你的入口文件输出 `<script>` 和 `<link>` 标签——当 Vite 开发服务器运行时指向开发服务器，否则指向生产构建产物。对于 React 入口文件，请在调用 `vite` 之前先调用 `viteReactRefresh`。`viteAsset` 用于返回经 Vite 版本化处理的图片或字体的 URL：

```html
<head>
    {{viteReactRefresh}}
    {{vite "resources/css/app.css" "resources/js/app.tsx"}}
</head>
<img src="{{viteAsset "resources/images/logo.png"}}" alt="Acme">
```

要了解如何运行 Vite、列出入口文件，以及如何为自定义脚本添加请求的 `cspNonce`，请参阅[资源打包指南](/go/docs/0.x/vite)。

<a id="urls" name="urls"></a>
### URL

手动编写 URL 意味着一旦路由路径发生变更，就必须修改每一个视图。相反，你可以使用 `route` 为[命名路由](/go/docs/0.x/routing#named-routes)构建 URL，它会使用请求到达时的主机名。以成对的方式传入路由参数的名称和值即可。不在路由路径中的参数会自动附加到查询字符串中：

```html
<a href="{{route "posts.show" "post" .ID}}">{{.Title}}</a>
<a href="{{route "posts.index" "page" 2}}">Next page</a>
```

如果路由不存在或缺少参数，渲染将会失败，这样失效链接就会在测试中作为错误暴露出来，而不是变成网站上的死链。要了解如何编写这些测试，请参阅视图指南中关于[测试视图](/go/docs/0.x/views#testing-views)的章节。

对于没有路由名称的路径（例如由 `route.View` 注册的页面），可以使用 `url` 构建完整 URL，如 `{{url "/about"}}`。要链接到某个[扩展包](/go/docs/0.x/packages#assets)自带的资源，请调用 `vendorAsset`，如 `{{vendorAsset "inspire" "inspire.css"}}`。要渲染分页器的页码链接，请引入 Laravel 的 `pagination::links` 视图，如 `{{template "pagination::links" .Posts}}`。要了解更多信息，请参阅分页指南中关于[在视图中渲染链接](/go/docs/0.x/pagination#rendering-links-in-views)的章节。

<a id="head-metadata" name="head-metadata"></a>
### Head 元数据

`head` 函数会根据页面的 [head 元数据](/go/docs/0.x/head)渲染页面标题、描述和社交标签。请在布局的 `<head>` 元素内部调用它：

```html
<head>
    <meta charset="utf-8">
    {{head}}
</head>
```

处理器可以在返回视图前使用 `head.Merge` 自定义页面的元数据，例如 `head.Merge(r, head.Head{Title: "Users"})`。若想让页面能够在布局内部设置标题，请参阅[布局](#layouts)一节。

<a id="forms-and-csrf" name="forms-and-csrf"></a>
### 表单与 CSRF

每个向应用提交 `POST` 请求的表单都必须包含 [CSRF](/go/docs/0.x/csrf) 令牌，`csrfField` 会输出保存该令牌的隐藏字段 `_token`。由于 HTML 表单只能发送 `GET` 和 `POST` 请求，因此用于更新或删除记录的表单还需配合 `methodField` 传入路由所期望的请求方法：

```html
<form method="POST" action="{{route "posts.update" "post" .ID}}">
    {{csrfField}}
    {{methodField "PUT"}}

    <!-- ... -->
</form>
```

`csrfToken` 用于返回 CSRF 令牌本身，适合在 JavaScript 中通过 `X-CSRF-TOKEN` 请求头发送该令牌。要了解如何从 JavaScript 发送 CSRF 令牌，请参阅 CSRF 保护指南中关于 [JavaScript 与 Inertia](/go/docs/0.x/csrf#javascript-and-inertia) 的章节。
<a id="validation-errors-and-old-input" name="validation-errors-and-old-input"></a>
### 验证错误与旧输入

在表单未通过[验证](/go/docs/0.x/validation)后，Laravel 会将用户重定向回该表单。`error` 返回字段的第一条错误消息，如果该字段没有错误则返回 `""`，而 `old` 返回用户输入的内容，因此页面可以同时显示这两者：

```html
<label for="title">Title</label>
<input id="title" name="title" value="{{old "title"}}">

{{with error "title"}}<p class="error">{{.}}</p>{{end}}
```

使用点号命名嵌套字段，例如 `{{old "address.city"}}`。`old` 永远不会返回密码字段。

编辑表单初始会显示记录的当前值。无论当前值是什么类型，都将其作为默认值传给 `old`，这样在用户提交表单之前，字段都会显示该值。数字会以文本形式显示，而 `nil` 指针则不显示任何内容。提交失败后，字段会显示用户输入的内容，用户清空的字段也会保持为空：

```html
<input name="title" value="{{old "title" .Book.Title}}">
<input name="pages" value="{{old "pages" .Book.Pages}}">
<textarea name="notes">{{old "notes" .Book.Notes}}</textarea>
```

下拉选择菜单和复选框需要多做一点处理，因为每个选项都要自行判断是否被选中。对于下拉选择菜单，`selected` 会根据用户提交的内容或当前值，返回某个选项是否为该字段的选中项。对于复选框和单选按钮，`checked` 会根据相同的两个来源返回选框是否处于勾选状态。只要两个值显示为相同的文本即视为匹配，因此数字 `3` 会与提交的文本 `"3"` 匹配，而列表（例如文章的标签）会匹配其中的任意一项：

```html
<select name="rating">
    {{range $rating := seq 5}}
        <option
            value="{{$rating}}"{{if selected "rating" $rating $.Book.Rating}} selected{{end}}
        >{{$rating}}</option>
    {{end}}
</select>

{{range .AllTags}}
    <input type="checkbox" name="tags[]" value="{{.}}"{{if checked "tags" . $.Post.Tags}} checked{{end}}>
{{end}}
```

单个复选框可以接收一个 `bool` 作为其当前值，或者在复选框默认未勾选的新建表单上传入 `false`。对于未勾选的复选框，浏览器不会发送任何数据，因此请在复选框之前放置一个同名的隐藏字段。这样在提交失败后，如果用户取消勾选了该复选框，它就会保持未勾选状态：

```html
<input type="hidden" name="published" value="0">
<input
    type="checkbox"
    name="published"
    value="1"{{if checked "published" 1 .Post.Published}} checked{{end}}
>
```

要在表单上方列出所有错误消息，可以遍历 `errors`。它会按照表单结构体声明字段的顺序列出各个字段，因此错误列表从上到下的顺序与表单一致：

```html
{{with errors}}
    <ul class="errors">
        {{range .}}{{range .Messages}}<li>{{.}}</li>{{end}}{{end}}
    </ul>
{{end}}
```

如果一个页面中有[多个表单](/go/docs/0.x/validation#pages-with-several-forms)，且其错误存放在命名错误包中，请将错误包名称作为最后一个参数传入，例如 `{{error "email" "login"}}` 和 `{{errors "login"}}`。要了解如何在不重定向的情况下显示表单错误（例如用于由 htmx 原地替换的表单），请参阅视图指南中的[渲染片段](/go/docs/0.x/views#rendering-fragments)一节。

<a id="users-and-abilities" name="users-and-abilities"></a>
### 用户与权限

大多数布局都会向已登录用户显示不同的内容，例如用用户名替代**登录**链接。`auth` 返回用户是否已登录，`guest` 返回访客是否为未登录访客。`user` 返回已登录的用户，对于访客则不返回任何内容，因此 `with` 只在存在用户时才会显示用户名：

```html
<nav>
    {{with user}}
        <span>{{.Name}}</span>
    {{else}}
        <a href="{{route "login"}}">Log in</a>
    {{end}}
</nav>
```

有些链接只对有权限访问的用户才有意义，例如文章作者在阅读文章时看到的**编辑**链接。要仅向这些用户显示链接，请将[权限](/go/docs/0.x/authorization)传给 `can`，而 `cannot` 的作用正好相反。视图只能调用你提供给它的函数，因此请如[自定义函数](#functions-of-your-own)一节所示，将策略添加到 `bootstrap/app.go` 中的 `ViewFuncs`。视图中的值不是指针，因此请按值接收文章，然后将其地址传给策略：

```go
"updatePost": func(post models.Post) auth.Ability[models.User] { return policies.UpdatePost(&post) },
```

```html
{{range .Posts}}
    <article>
        <h2>{{.Title}}</h2>
        {{if can (updatePost .)}}<a href="{{route "posts.edit" "post" .ID}}">Edit</a>{{end}}
    </article>
{{end}}
```

`can` 会像处理器中的 `auth.Can` 一样检查权限，因此你的处理器无需计算用户可以编辑哪些文章。

> [!WARNING]
> 隐藏链接并不能保护其背后的操作。该操作的处理器仍然必须调用 [`auth.Authorize`](/go/docs/0.x/authorization#checking-abilities)。

<a id="feature-flags" name="feature-flags"></a>
### 功能开关

要根据[功能开关](/go/docs/0.x/feature-flags)显示或隐藏页面的一部分，请使用功能开关存储的名称调用 `feature`。它会针对当前登录用户检查该开关（对于应用级开关则进行全局检查），未激活时返回其类型的零值（例如 `false` 或 `""`），激活时则返回该开关的值。对于作用域限定在另一个模型（例如团队）上的功能开关，请将该作用域作为第二个参数传入：

```html
{{if feature "new_api"}}
	<a href="/api/docs">Try the new API</a>
{{end}}

{{if feature "billing_v2" .Team}}
	<a href="/billing">Manage billing</a>
{{end}}
```

<a id="session-data" name="session-data"></a>
### Session 数据

表单保存后，你通常会显示一条在重定向时[闪存](/go/docs/0.x/responses#redirecting-with-flashed-session-data)到 Session 中的状态消息。`session` 从 Session 中读取一个值，当 Session 中没有该值时什么也不返回，因此 `with` 会跳过其主体内容：

```html
{{with session "status"}}<div class="alert">{{.}}</div>{{end}}
```

`shared` 读取由中间件共享给所有视图的值，例如用户所在的团队，如 `{{with shared "team"}}{{.Name}}{{end}}`。要了解如何共享此类数据，请参阅视图指南中的[与所有视图共享数据](/go/docs/0.x/views#sharing-data-with-all-views)一节。

`csrfField`、`csrfToken`、`old`、`selected`、`checked`、`error` 和 `session` 都需要依赖 Session。在 `web` 中间件组之外的路由上，它们不会渲染或返回任何内容。

<a id="formatting-values" name="formatting-values"></a>
## 格式化值

值在显示到页面之前通常需要经过格式化，例如按客户的格式显示日期，或将名称转换为首字母大写格式。Laravel 为每个视图都提供了大多数页面所需的格式化函数。接受选项的函数会将待处理的值放在最后一个参数位置，因此你也可以使用 `|` 通过管道传值，并从左到右链式调用多个管道：

```html
<tr>
    <td>{{title .CustomerName}}</td>
    <td>{{.Status | upper}}</td>
    <td>{{date "Jan 2, 15:04" .PlacedAt}}</td>
    <td>{{forHumans .CreatedAt}}</td>
    <td>{{.Notes | default "No notes"}}</td>
    <td>{{pluck "Email" .Users | join ", "}}</td>
</tr>
```

| 函数 | 结果 |
| --- | --- |
| `upper`、`lower` | 将值的文本转换为全大写或全小写。 |
| `title` | 将每个单词的首字母大写：`{{title "a nice title"}}` 的结果为 `A Nice Title`。 |
| `date` | 按指定的[布局格式](https://pkg.go.dev/time#pkg-constants)格式化 `time.Time`，未指定时默认为 `January 2, 2006`：`{{date "Jan 2, 15:04" .PlacedAt}}`。在布局参数之后传入时区位置即可按该时区显示：`{{date "Jan 2, 15:04" "America/Chicago" .PlacedAt}}`。对于 `date` 列请省略时区位置，因为它保存的是日期而非具体时刻。 |
| `forHumans` | 以人类可读的相对时间表示距离某个时间过去了多久或还有多久：`3 minutes ago` 或 `in 2 hours`。 |
| `compactForHumans` | 以带有缩写单位的相对时间表示距离某个时间过去了多久或还有多久：`{{compactForHumans .CreatedAt}}` 会渲染为 `3m ago` 而不是 `3 minutes ago`。 |
| `now` | 应用时钟上的当前时间，在测试中可通过[时间旅行](/go/docs/0.x/testing#time-travel)来调整：`{{date "2006" now}}`。 |
| `default` | 为空值（例如 `""`、`0`、`nil` 或零值 `time.Time`）提供默认值：`{{.Bio \| default "No bio yet."}}`。 |
| `round` | 将数字四舍五入为整数，或保留到指定的小数位数：`{{round 2 .Average}}`。[`numeric.Decimal`](/go/docs/0.x/database#dates-times-and-decimals) 会进行精确舍入并保留这些小数位，因此对 `19.5` 执行 `{{round 2 .Price}}` 的结果为 `19.50`。 |

`date`、`forHumans` 和 `compactForHumans` 也支持传入 [`date.Date`](/go/docs/0.x/time#calendar-dates)。这两种相对时间格式在日期为当天时都会显示 `today`。当遇到 nil 或零值的 `time.Time` 或 `date.Date` 时，这三者都不会渲染任何内容，因此可空列或新建表单的空模型外部无需包裹 `if` 判断。

<a id="working-with-lists" name="working-with-lists"></a>
### 处理列表

页面对列表展示形式的需求往往与处理器加载时的结构不同，例如按状态对订单进行分组。Laravel 为每个视图添加了以下列表函数：

| 函数 | 结果 |
| --- | --- |
| `list` | 由你传入的值组成的列表，例如固定选项：`{{range list "UTC" "America/Chicago"}}`。 |
| `join` | 将各项转为文本并用分隔符连接：`{{.Tags \| join ", "}}`。 |
| `first`、`last` | 返回第一项或最后一项，列表为空时不返回任何内容。 |
| `sort` | 按顺序排列各项，或按指定字段排序：`{{range sort "Name" .Users}}`。 |
| `reverse`、`unique` | 按相反顺序排列各项，或去除重复项。 |
| `pluck` | 提取每一项中的某个字段：`{{pluck "Email" .Users \| join ", "}}`。 |
| `groupBy` | 将具有相同字段值的项分为一组，每组包含其 `Key` 和 `Items`。 |
| `batch` | 按指定数量将各项分批为多行，适用于网格布局：`{{range batch 3 .Products}}`。 |
| `sum`、`min`、`max` | 计算一组数字或某个字段的总和、最小值或最大值：`{{sum "Total" .Orders}}`。 |
| `seq` | 生成从 1 到指定结束值、或从起始值到结束值的数字序列：`{{range seq 1 5}}`。 |

字段名可以指向嵌套字段（例如 `Author.Name`）或 map 的键。以 [`numeric.Decimal`](/go/docs/0.x/database#dates-times-and-decimals) 形式保存的金额适用于上述所有函数，因此 `sum` 会精确累加金额，而 `sort`、`min` 和 `max` 会按数值大小进行比较。对空列表调用 `min` 和 `max` 不会返回任何内容，因此请将它们与 `default` 或 `with` 搭配使用。

例如，下面这个订单页面按状态对订单分组，并显示每个分组的总计：

```html
{{range groupBy "Status" .Orders}}
    <h2>{{title .Key}} ({{len .Items}})</h2>
    <p>Total: {{sum "Total" .Items | round 2}}</p>
    <ul>
        {{range .Items}}<li>#{{.Number}}</li>{{end}}
    </ul>
{{end}}
```

<a id="functions-of-your-own" name="functions-of-your-own"></a>
### 自定义函数

当内置函数无法满足你的需求时（例如为客户显示友好的订单状态名称），可以在 `bootstrap/app.go` 的 `ViewFuncs` 选项中添加自定义函数。每个函数都是普通的 Go 函数。`ViewFuncs` 会接收每次渲染的上下文（Context）`ctx`，因此需要访问请求或应用的函数可以像 Laravel 的辅助函数一样从 `ctx` 中读取：

```go
// bootstrap/app.go
ViewFuncs: func(ctx context.Context) template.FuncMap {
	return template.FuncMap{
		"statusLabel": orders.StatusLabel,
		"daysLeft": func(end time.Time) int {
			return int(end.Sub(date.Now(ctx)).Hours() / 24)
		},
	}
},
```

```html
<p>{{statusLabel .Status}}</p>
<p>{{daysLeft .Trial.EndsAt}} days left in your trial.</p>
```

`daysLeft` 通过 `date.Now(ctx)` 从应用时钟读取时间，因此测试中的[时间旅行](/go/docs/0.x/testing#time-travel)同样会影响它的结果。

`str`、`number` 和 `date` 包中提供的函数比默认注入每个视图的函数更多，例如用于截断描述的 `str.Limit` 和用于显示金额的 `number.Cents`。你也可以将其中任意函数添加到 `ViewFuncs` 中。泛型函数需要在方括号中指定类型，例如 `number.Cents[int64]`：

```go
ViewFuncs: func(ctx context.Context) template.FuncMap {
	return template.FuncMap{
		"limit":  str.Limit,
		"plural": str.Plural,
		"cents":  number.Cents[int64],
	}
},
```

```html
<td>{{limit .Description 60}}</td>
<td>{{len .Items}} {{plural "item" (len .Items)}}</td>
<td>{{cents .TotalCents "USD"}}</td>
```

要查找其他可添加的函数（例如 `str.Excerpt`、`number.FileSize` 和 `date.ForHumans`），请参阅[字符串与数字指南](/go/docs/0.x/strings)和[日期与时间指南](/go/docs/0.x/time)。

视图会按原样将每个值传给函数，而不会进行类型转换。因此，接收 `string` 参数的函数在处理具名字符串类型（例如 `type Status string`）时会失败，渲染也会因错误“wrong type for value; expected string”而中止。要接收此类值，请将参数类型设为 `any` 并使用 `fmt.Sprint` 格式化该值，或者直接接收你的自定义类型：

```go
"headline": func(value any) string { return str.Headline(fmt.Sprint(value)) },
```

如果你的函数与某个 Laravel 辅助函数重名，视图将优先使用你的函数。扩展包可以通过 `app.ViewFuncs` 为所有视图添加函数。要了解更多信息，请参阅扩展包指南中的[扩展包可以添加的内容](/go/docs/0.x/packages#what-a-package-can-add)一节。

<a id="whitespace-control" name="whitespace-control"></a>
## 空白符控制

在标签的花括号内侧添加 `-` 可以移除标签那一侧的空白符（包括换行符）。请在 `-` 与标签其余部分之间保留一个空格，因为 `{{-3}}` 表示的是数字 -3：

```html
<ul>
    {{- range .Items}}
    <li>{{.}}</li>
    {{- end}}
</ul>
```
<a id="debugging-templates" name="debugging-templates"></a>
## 调试模板

Laravel 会在应用启动时解析每一个视图。如果某个视图无法解析，或者调用了未定义的函数，应用就会停止运行，并抛出包含该文件名的错误。

拼写错误的字段名或视图名（例如 `{{.Titel}}`）可以正常通过解析，只会在渲染到该行时才报错。届时请求会返回 `500` 响应，错误信息中会指明对应的视图和行号。位于极少执行的分支中的错误（例如在 `{{if .Refunded}}` 内部），可能会潜伏很久才被发现。为了尽早捕获这类问题，请为每个视图编写[测试](/go/docs/0.x/views#testing-views)，覆盖并渲染其所有分支。

当视图没有显示预期的内容时，可以查看它所持有的数据。`dump` 会在 `<pre>` 元素内以 Go 语法渲染一个值，并将每个字段单独占一行显示。对于指针，`dump` 会显示它所指向的值，因此可空列会显示为 `&"Pays by ACH"`，而 `{{dump user}}` 则会显示当前登录用户的各个字段：

```html
{{dump .Invoice.LineItems}}
```

```text
[]models.LineItem{
  models.LineItem{
    ID: 8,
    Description: "Design sprint",
    Notes: &"Workshop with the founders",
    Quantity: numeric.MustParse("1.50"),
  },
}
```

`dump` 仅在[调试模式](/go/docs/0.x/errors#debug-mode)下渲染，因此即使忘记从视图中移除 `dump` 调用，它也绝不会在生产环境中显示。
