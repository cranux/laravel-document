# 模板

- [简介](#introduction)
- [显示数据](#displaying-data)
    - [转义](#escaping)
    - [缺失数据](#missing-data)
    - [向脚本传递数据](#passing-data-to-scripts)
    - [原始块](#raw-blocks)
    - [注释](#comments)
- [表达式](#expressions)
    - [值、字段与元素](#values-fields-and-items)
    - [运算符](#operators)
- [控制结构](#control-structures)
    - [If 语句](#if-statements)
    - [检查值](#checking-values)
    - [循环](#loops)
    - [loop 变量](#the-loop-variable)
    - [设置变量](#setting-variables)
- [布局](#layouts)
    - [引入视图](#including-views)
- [使用宏构建组件](#components-with-macros)
    - [组件属性](#component-attributes)
- [Laravel 辅助函数](#laravels-helpers)
    - [使用 Vite 管理资源](#assets-with-vite)
    - [URL](#urls)
    - [Head 元数据](#head-metadata)
    - [表单与 CSRF](#forms-and-csrf)
    - [验证错误与旧输入](#validation-errors-and-old-input)
    - [Session 数据](#session-data)
- [过滤器](#filters)
    - [可用过滤器](#available-filters)
    - [自定义过滤器与函数](#custom-filters-and-functions)
- [函数](#functions)
- [空白字符控制](#whitespace-control)
- [调试模板](#debugging-templates)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的[视图](/rust/docs/0.x/views)采用 [Jinja](https://jinja.palletsprojects.com) 模板语法，并由 [MiniJinja](https://docs.rs/minijinja) 负责渲染。模板为你提供了表达式、条件判断、循环、可复用布局、过滤器以及宏组件，让你的 HTML 保持简洁且富有表现力。

> [!NOTE]
> 要了解视图文件的存放位置以及处理器如何向其传递数据，请查阅[视图指南](/rust/docs/0.x/views)。如需完整的模板语言参考，请查阅 [MiniJinja 语法文档](https://docs.rs/minijinja/latest/minijinja/syntax/index.html)。

<a id="displaying-data" name="displaying-data"></a>
## 显示数据

要输出传递给视图的数据，请将变量名包裹在双大括号中。例如，如果处理器返回 `view("welcome", data! { name => "Samantha" })`，你的模板可以这样显示 `name`：

```html
<h1>Hello, {{ name }}</h1>
```

任何[表达式](#expressions)都可以在大括号内使用，包括经过[过滤器](#filters)转换后的值：

```html
Hello, {{ name|upper }}. You have {{ orders|length }} orders.
```

每个视图还可以访问 `app_name` 和 `app_url`，它们分别从 `APP_NAME` 和 `APP_URL` 填充。如果你的处理器传入了自己的 `app_name` 或 `app_url` 值，则会覆盖默认值。

<a id="escaping" name="escaping"></a>
### 转义

通过 `{{ ... }}` 输出的每个值都会自动进行 HTML 转义，因此包含 `<script>` 标签的用户输入会作为纯文本渲染，而不会被执行。`None` 不会输出任何内容，布尔值会输出为 `true` 或 `false`（例如 `aria-expanded="{{ open }}"`）。

要输出受信任的 HTML 而不进行转义，请应用 `safe` 过滤器：

```html
<article>{{ post.body_html|safe }}</article>
```

> [!WARNING]
> 仅对受信任的 HTML 使用 `safe`，因为未经转义的用户输入可能会向页面注入脚本。当处理器构建受信任的 HTML 时，建议优先使用 [`with_html`](/rust/docs/0.x/views#passing-markup) 传递。

列表和映射（map）会以调试格式输出，例如 `["a", "b"]`。要将列表格式化为可读文本，请使用 `join` 过滤器将其拼接：`{{ tags|join(", ") }}`。

<a id="missing-data" name="missing-data"></a>
### 缺失数据

引用或遍历未传递给视图的变量会触发错误，而不会渲染为空字符串。要检查变量是否已提供，请使用 `is defined`：

```html
{% if user is defined %}
    Hello, {{ user.name }}
{% else %}
    Hello, guest
{% endif %}
```

由于 `is defined` 会将 `None` 视为已定义，当某个值可能缺失或为 `None` 时，请编写 `{% if user is defined and user is not none %}`。直接使用 `{% if user %}` 也可以，但它对空字符串、零和空列表同样会求值为 `false`。

要为缺失的变量提供回退值，请使用 `default` 过滤器：

```html
<title>{{ title|default(app_name) }}</title>
```

<a id="passing-data-to-scripts" name="passing-data-to-scripts"></a>
### 向脚本传递数据

有时客户端 JavaScript 需要来自处理器的数据，例如图表的数据点。请使用 `js` 过滤器在 `<script>` 标签和带引号的 HTML 属性（例如 Alpine 的 `x-data`）中安全地序列化值。请始终为该属性加上引号：

```html
<div x-data="{ points: {{ points|js }} }"></div>

<script>
    const points = {{ points|js }};
</script>
```

> [!WARNING]
> 切勿在双引号包裹的 HTML 属性中使用 `tojson`。因为 `tojson` 不会转义双引号，用户数据可能会逃逸出该属性。请使用 `js`，或将 `tojson` 包裹在单引号中，例如 `data-points='{{ points|tojson }}'`。

<a id="raw-blocks" name="raw-blocks"></a>
### 原始块

某些前端库也会使用 `{{ ... }}` 语法。为防止 MiniJinja 解析此类标记，请将其包裹在 `raw` 块中，使其原样输出：

```html
{% raw %}
    <div>Hello, {{ name }}.</div>
{% endraw %}
```

<a id="comments" name="comments"></a>
### 注释

模板注释会被移除，永远不会出现在渲染后的 HTML 中：

```html
{# This comment won't be in the page. #}
```

<a id="expressions" name="expressions"></a>
## 表达式

<a id="values-fields-and-items" name="values-fields-and-items"></a>
### 值、字段与元素

字符串支持单引号或双引号，列表和映射则使用类 JSON 语法：

```html
{{ "Hello" }} {{ 'world' }} {{ 42 }} {{ 3.14 }} {{ true }} {{ none }}

{% set colors = ["red", "green"] %}
{% set sizes = {"small": 12, "large": 18} %}
```

使用点号表示法访问字段，当键名不是有效标识符时则使用方括号表示法。通过索引访问列表元素（负索引从末尾开始计数），并使用范围（range）对列表进行切片：

```html
{{ user.name }}
{{ user["first-name"] }}
{{ orders[0].number }}
{{ orders[-1].number }}
{{ items[1:3]|join(", ") }}
```

<a id="operators" name="operators"></a>
### 运算符

| 运算符 | 含义 |
| --- | --- |
| `+` `-` `*` `/` `%` | 算术运算：`10 / 4` 的结果为 `2.5`。 |
| `//` `**` | 整除与幂运算：`7 // 2` 为 `3`，`2 ** 3` 为 `8`。 |
| `==` `!=` `<` `<=` `>` `>=` | 比较运算。 |
| `and` `or` `not` | 布尔逻辑运算。 |
| `in` | 判断是否包含在列表、字符串或映射中：`"admin" in roles`。 |
| `~` | 字符串拼接：`"Order #" ~ order.id`。 |
| `x if condition else y` | 行内条件表达式：`{{ "Active" if user.active else "Inactive" }}`。 |
| `x is test` | [值测试](#checking-values)，例如 `count is odd`。 |
| `x\|filter` | [过滤器](#filters)，例如 `name\|upper`。 |

<a id="control-structures" name="control-structures"></a>
## 控制结构

<a id="if-statements" name="if-statements"></a>
### If 语句

使用 `if`、`elif` 和 `else` 块按条件渲染标记：

```html
{% if orders|length == 1 %}
    You have one order.
{% elif orders %}
    You have {{ orders|length }} orders.
{% else %}
    You haven't ordered anything yet.
{% endif %}
```

使用 `not` 对条件取反，例如 `{% if not user.verified %}`。

<a id="checking-values" name="checking-values"></a>
### 检查值

要在条件中测试某个值（例如检查数字是否为奇数），请编写 `is`（或 `is not`）后跟测试名称：

```html
{% if user is defined %} ... {% endif %}
{% if loop.index is divisibleby(3) %}<hr>{% endif %}
{% if name is not none %} ... {% endif %}
```

请查阅 [MiniJinja 测试参考文档](https://docs.rs/minijinja/latest/minijinja/tests/index.html)获取完整列表。以下是最常用的测试：

| 测试 | 通过条件 |
| --- | --- |
| `defined`, `undefined` | 值已传递给视图，或未传递给视图。 |
| `none` | 值为 `None`。 |
| `true`, `false`, `boolean` | 值为 `true`、`false` 或任意布尔值。 |
| `odd`, `even`, `divisibleby(n)` | 值为奇数、偶数或 `n` 的倍数。 |
| `number`, `integer`, `float`, `string` | 值为对应类型。 |
| `sequence`, `mapping`, `iterable` | 值为列表、映射或任意可迭代集合。 |
| `startingwith(text)`, `endingwith(text)` | 值为以给定文本开头或结尾的字符串。 |
| `in(list)` | 值出现在列表中（等价于 `in` 运算符）。 |
| `eq`, `ne`, `lt`, `le`, `gt`, `ge` | 对应 `==`、`!=`、`&lt;`、`&lt;=`、`&gt;` 和 `&gt;=` 的比较，常用于 `selectattr` 内部。 |
| `safe` | 值已被标记为受信任的 HTML。 |

<a id="loops" name="loops"></a>
### 循环

使用 `for` 遍历列表。当列表为空时，会渲染可选的 `else` 分支：

```html
<ul>
    {% for user in users %}
        <li>{{ user.name }}</li>
    {% else %}
        <li>No users.</li>
    {% endfor %}
</ul>
```

要同时遍历映射的键和值，请应用 `items` 过滤器：

```html
{% for name, score in scores|items %}
    {{ name }}: {{ score }}
{% endfor %}
```

你可以在循环中使用 `if` 进行行内过滤，使用 `{% continue %}` 跳过当前迭代，或使用 `{% break %}` 提前终止循环：

```html
{% for user in users if user.active %}
    {% if loop.index > 10 %}{% break %}{% endif %}

    <li>{{ user.name }}</li>
{% endfor %}
```

<a id="the-loop-variable" name="the-loop-variable"></a>
### loop 变量

在任意 `for` 循环内部，`loop` 变量都会暴露当前迭代的相关信息：

| 属性 | 说明 |
| --- | --- |
| `loop.index` | 当前迭代次数，从 1 开始计数。 |
| `loop.index0` | 当前索引，从 0 开始计数。 |
| `loop.revindex`, `loop.revindex0` | 剩余迭代次数，倒数至 1 或 0。 |
| `loop.first`, `loop.last` | 是否为第一次或最后一次迭代。 |
| `loop.length` | 循环中的元素总数。 |
| `loop.previtem`, `loop.nextitem` | 上一个和下一个元素（在边界处为未定义）。 |
| `loop.cycle(..)` | 在参数之间循环切换，例如 `loop.cycle("odd", "even")`。 |
| `loop.changed(..)` | 参数自上一次迭代以来是否发生变化，适用于分组标题。 |

<a id="setting-variables" name="setting-variables"></a>
### 设置变量

使用 `set` 在模板内部分配局部变量：

```html
{% set total = orders|map(attribute="total")|sum %}
```

块形式可将渲染后的标记捕获到变量中：

```html
{% set greeting %}Welcome back, {{ user.name }}!{% endset %}
```

使用 `with` 将变量的作用域限定在单个块内：

```html
{% with heading = "Users", count = users|length %}
    <h2>{{ heading }} ({{ count }})</h2>
{% endwith %}
```

在循环内赋值的变量不会在多次迭代之间保留。要在循环迭代之间累加值，请将其存储在 `namespace` 上：

```html
{% set totals = namespace(paid=0) %}

{% for order in orders if order.paid %}
    {% set totals.paid = totals.paid + order.total %}
{% endfor %}

Paid: {{ totals.paid }}
```

<a id="layouts" name="layouts"></a>
## 布局

应用中的大多数页面都共享相同的外层结构，例如页眉、导航栏和页脚。在布局模板中定义一次该共享结构，并使用 `block` 标签标记可替换的区域：

```html
<!-- resources/views/layouts/app.html -->

<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <title>{% block title %}{% endblock %} - {{ app_name }}</title>
        {{ vite("resources/css/app.css") }}
    </head>
    <body>
        {% block sidebar %}
            <nav><a href="/users">Users</a></nav>
        {% endblock %}

        {% block content %}{% endblock %}
    </body>
</html>
```

子视图使用 `extends` 继承布局，并覆盖所需的块：

```html
<!-- resources/views/users/index.html -->

{% extends "layouts.app" %}

{% block title %}Users{% endblock %}

{% block content %}
    <ul>
        {% for user in users %}
            <li>{{ user.name }}</li>
        {% endfor %}
    </ul>
{% endblock %}
```

子视图未覆盖的任何块都会保留布局中的默认内容（例如上面的 `sidebar`）。要在保留布局内容的同时向其追加内容，请在子块内部调用 `{{ super() }}`：

```html
{% block sidebar %}
    {{ super() }}

    <p>Filter users by role.</p>
{% endblock %}
```

布局也可以继承其他布局，任何命名块都可以作为[片段](/rust/docs/0.x/views#rendering-fragments)单独渲染。

<a id="including-views" name="including-views"></a>
### 引入视图

要将一个模板嵌入到另一个模板中，请使用 `include`。被引入的模板会继承当前模板中的所有变量：

```html
{% include "partials.nav" %}
```

要向被引入的视图传递额外的作用域变量，请将其包裹在 `with` 中：

```html
{% with heading = "Users" %}
    {% include "partials.header" %}
{% endwith %}
```

如果文件不存在时希望静默跳过引入，请添加 `ignore missing`，例如 `{% include "partials.promo" ignore missing %}`。

<a id="components-with-macros" name="components-with-macros"></a>
## 使用宏构建组件

当需要在多个页面中复用按钮或卡片等小型 UI 元素时，可以将它们定义为宏。宏的工作方式类似于返回标记的函数，支持带可选默认值的位置参数或关键字参数，并且可以存放在共享模板中：

```html
<!-- resources/views/components.html -->

{% macro button(label, type="button", variant="primary") %}
    <button type="{{ type }}" class="button button-{{ variant }}">{{ label }}</button>
{% endmacro %}

{% macro card(title) %}
    <section class="card">
        <h2>{{ title }}</h2>
        {{ caller() }}
    </section>
{% endmacro %}
```

在需要它们的任意模板中导入这些宏：

```html
{% import "components" as ui %}

{{ ui.button("Save", type="submit") }}

{% call ui.card("Orders") %}
    <p>{{ orders|length }} this week</p>
{% endcall %}
```

`call` 块会将内部标记传递给宏，宏会在 `{{ caller() }}` 所在的位置将其渲染出来。要按名称导入特定宏而不使用命名空间，请使用 `{% from "components" import button, card %}`。
<a id="component-attributes" name="component-attributes"></a>
### 组件属性

可复用的组件通常需要接收任意的 HTML 属性，例如额外的 class 或 `data-*` 属性。你可以通过 `attrs={}` 映射参数来接收它们，并使用 `attributes(..)` 进行渲染。

调用 `merge` 可为组件设置默认属性：`class` 和 `style` 的值会与调用方传入的值合并，而调用方提供的其他属性则会覆盖其默认值：

```html
<!-- resources/views/components/button.html -->

{% macro button(variant="primary", attrs={}) -%}
    <button {{ attributes(attrs).merge(
        type="button",
        class=[
            "btn",
            {"btn-primary": variant == "primary", "btn-ghost": variant == "ghost"}
        ]
    ) }}>
        {{ caller() }}
    </button>
{%- endmacro %}
```

```html
{% from "components.button" import button %}

{% call button(variant="ghost", attrs={
    "class": "mr-2",
    "type": "submit",
    "data-order": order.id,
    "disabled": not order.can_ship,
}) %}
    Ship order
{% endcall %}
```

```html
<button type="submit" class="btn btn-ghost mr-2" data-order="42" disabled>
    Ship order
</button>
```

`attributes` 会自动对字符串和数字进行转义。布尔值 `true` 会渲染为无值的裸属性（例如 `disabled`），而 `false`、`none` 或缺失值则会省略该属性。`class` 支持列表和条件映射，例如 `["btn", {"active": is_active}]`。

对于名称不是有效标识符的默认属性（例如 `aria-label`），可将映射作为第一个参数传递给 `merge`：`.merge({"aria-label": label}, class="icon")`。属性对象还提供以下方法：

| 方法 | 说明 |
| --- | --- |
| `only(..)`、`except(..)` | 仅保留指定的属性，或将其排除：`attributes(attrs).except("id")`。 |
| `has(name)` | 返回该属性是否存在。 |
| `get(name)` | 返回该属性的值，如果不存在则返回 `none`。 |

封装另一个组件的组件可以合并自身的默认值，并将属性转发给内层组件：

```html
{% macro icon_button(icon, attrs={}) -%}
    {% call button(attrs=attributes(attrs).merge({"aria-label": icon}, class="icon-button")) %}
        <i class="icon-{{ icon }}"></i>
    {% endcall %}
{%- endmacro %}
```

<a id="laravels-helpers" name="laravels-helpers"></a>
## Laravel 辅助函数

每个模板都内置了 Laravel 辅助函数，用于加载资源、生成 URL、渲染头部元数据、保护表单以及读取会话（Session）数据。

<a id="assets-with-vite" name="assets-with-vite"></a>
### 使用 Vite 管理资源

`vite` 函数会为你的 [Vite](https://vite.dev) 入口点渲染脚本和样式表标签。当 `npm run dev` 正在运行时，这些标签会指向 Vite 的开发服务器以支持热重载；否则，它们将指向通过 `npm run build` 生成的生产构建产物：

```html
<head>
    {{ vite("resources/css/app.css") }}
</head>
```

每个入口点都必须在 `vite.config.ts` 的 `input` 中列出。新应用默认包含 `resources/js/app.tsx`（它会为 Inertia 页面导入 `resources/css/app.css`），因此如果你在服务端渲染的布局中直接加载 `resources/css/app.css`，请将其添加到 `input` 中。对于 React 入口点，请在 `{{ vite(...) }}` 之前包含 `{{ vite_react_refresh() }}`。

当 Vite 开发服务器在调试模式下运行时，如果你的 Rust 应用使用新代码重启，浏览器也会自动刷新。

<a id="content-security-policy-nonces" name="content-security-policy-nonces"></a>
#### 内容安全策略（CSP）Nonce

严格的 `Content-Security-Policy` 响应头会拦截内联脚本以及未携带每次请求专属 nonce 的外部脚本。要为每个请求生成 nonce，可以编写一个[中间件](/rust/docs/0.x/middleware)，由其生成随机令牌、通过 `view::use_csp_nonce` 进行注册，并在响应的 `Content-Security-Policy` 头中允许相同的 nonce：

```rust
use laravel::http::{Next, Request, Response, middleware};
use laravel::view;

#[middleware]
pub async fn csp_headers(request: Request, next: Next) -> Response {
    let nonce = laravel::str::random(32);

    view::use_csp_nonce(&nonce);

    let response = next.run(request).await;

    response.with_header(
        "content-security-policy",
        format!("script-src 'nonce-{nonce}' 'strict-dynamic'; style-src 'nonce-{nonce}'"),
    )
}
```

完成设置后，`vite(...)` 和 `vite_react_refresh()` 输出的每个 `<script>` 和 `<link>` 标签都会包含 `nonce="..."`。对于模板中的内联脚本（例如在页面绘制前应用访客的主题），请调用 `csp_nonce()`：

```html
<script nonce="{{ csp_nonce() }}">
    // Runs only when the nonce matches the response header...
</script>
```

在处理器或中间件中，`view::csp_nonce()` 会以 `Option<String>` 的形式返回相同的 nonce。

<a id="subresource-integrity" name="subresource-integrity"></a>
#### 子资源完整性（SRI）

[子资源完整性](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)可以让浏览器验证每个脚本和样式表是否与构建生成的确切文件一致。Vite 默认的清单文件（manifest）不包含完整性哈希，因此需要安装 `vite-plugin-manifest-sri` 来引入它们：

```shell
npm install --save-dev vite-plugin-manifest-sri
```

将该插件添加到 `vite.config.ts` 中：

```ts
import manifestSRI from 'vite-plugin-manifest-sri';

export default defineConfig({
    plugins: [
        // ...
        manifestSRI(),
    ],
});
```

在下次执行 `npm run build` 后，`vite(...)` 输出的每个标签都会携带对应文件的 `integrity` 属性，例如 `<script type="module" src="/build/assets/app-4f2a.js" integrity="sha384-..."></script>`。当 Vite 开发服务器运行时，由于文件会在保存时发生变化，Laravel 会省略 `integrity` 属性。

<a id="urls" name="urls"></a>
### URL

`url` 函数用于为应用中的某个路径生成绝对 URL：

```html
<a href="{{ url("/about") }}">About us</a>
```

`route` 函数通过指定 `route:list` 所打印的处理器路径，为对应路由生成 URL。只需提供末尾的片段即可，例如用 `posts::show` 表示 `app::http::handlers::posts::show`：

```html
<a href="{{ route("posts::show", post) }}">{{ post.title }}</a>
```

位置参数会按顺序填充路由的 `{placeholders}`，其行为与 [`laravel::url::route`](/rust/docs/0.x/urls#route-parameters) 一致。传入映射或模型时，会使用其 `id` 或占位符中指定的列名（例如 `{post:slug}` 对应的 `slug`）来填充占位符。关键字参数则会按名称填充占位符，或附加到查询字符串中：

```html
{{ route("posts::index") }}                  {# http://localhost/posts #}
{{ route("posts::show", post) }}             {# http://localhost/posts/1 #}
{{ route("comments::show", post, comment) }} {# http://localhost/posts/1/comments/2 #}
{{ route("posts::index", page=2) }}          {# http://localhost/posts?page=2 #}
```

如果有多个处理器都以你提供的路径结尾，渲染将会失败并报错，同时列出所有匹配项，以便你补充更完整的模块路径。

要链接由[扩展包](/rust/docs/0.x/packages#assets)附带的资源文件，请调用 `vendor_asset`，例如 `{{ vendor_asset("inspire", "inspire.css") }}`。

> [!WARNING]
> 由于模板字符串不会经过 Rust 编译器检查，重命名处理器或模块会导致引用该名称的模板失效。请编写会渲染视图的 HTTP 测试，以便尽早发现损坏的路由名称。

<a id="head-metadata" name="head-metadata"></a>
### 头部元数据

`head` 函数用于渲染页面的标题、描述、规范链接（canonical link）以及其他[头部元数据](/rust/docs/0.x/head)：

```html
<head>
    <meta charset="utf-8">
    {{ head() }}
</head>
```

处理器可以在返回视图之前使用 `head::merge` 自定义页面的元数据。

<a id="forms-and-csrf" name="forms-and-csrf"></a>
### 表单与 CSRF

提交到 `web` 路由组中路由的表单必须包含会话的 [CSRF 令牌](/rust/docs/0.x/csrf)。在表单内部调用 `csrf_field()` 即可渲染隐藏的 `_token` 输入框：

```html
<form method="POST" action="/profile">
    {{ csrf_field() }}

    <!-- ... -->
</form>
```

调用 `csrf_token()` 可输出原始 CSRF 令牌字符串，供发送 `X-CSRF-TOKEN` 请求头的 JavaScript 客户端使用。要详细了解如何从 JavaScript 发送 CSRF 令牌，请参阅 CSRF 保护指南中的 [JavaScript 与 Inertia](/rust/docs/0.x/csrf#javascript-and-inertia) 一节。

由于 HTML 表单仅支持 `GET` 和 `POST`，对于 `PUT`、`PATCH` 和 `DELETE` 路由，请使用[表单方法伪造](/rust/docs/0.x/routing#form-method-spoofing)包含一个隐藏的 `_method` 字段：

```html
<form method="POST" action="{{ route("posts::destroy", post) }}">
    {{ csrf_field() }}
    <input type="hidden" name="_method" value="DELETE">

    <button type="submit">Delete post</button>
</form>
```

<a id="validation-errors-and-old-input" name="validation-errors-and-old-input"></a>
### 验证错误与旧输入

当表单未能通过[验证](/rust/docs/0.x/validation#validating-in-a-handler)时，Laravel 会重定向回原页面，并将验证错误和旧输入数据提供给视图。调用 `error(..)` 可显示字段的第一条错误消息（当字段没有错误时它不返回任何内容，因此也可用于 `if` 条件判断），调用 `old(..)` 可重新填充用户输入的内容（若不存在则回退到第二个参数）：

```html
<input
    name="email"
    value="{{ old("email", user.email) }}"
    class="{{ "invalid" if error("email") }}"
>

{% if error("email") %}
    <p class="error">{{ error("email") }}</p>
{% endif %}
```

对于嵌套字段，请使用“点”表示法，例如 `error("address.city")` 和 `old("address.city")`。`old` 永远不会返回密码字段的值。

每个视图还会接收一个包含各字段所有错误消息的 `errors` 映射。你可以使用它来显示错误汇总（`{% if errors %}`），或列出某个字段上的所有错误（`{% for message in errors.email %}`）。在[包含多个表单的页面](/rust/docs/0.x/validation#pages-with-several-forms)上，可传入表单名称来读取对应表单的错误：`error("email", form="login")`。

<a id="session-data" name="session-data"></a>
### 会话数据

`session` 函数用于从[会话（Session）](/rust/docs/0.x/session)中读取指定的键（例如闪存的状态横幅消息），如果键不存在则返回 `none`：

```html
{% if session("status") %}
    <div class="alert">{{ session("status") }}</div>
{% endif %}
```

`csrf_token()`、`csrf_field()` 和 `session(..)` 均依赖会话，仅在 `web` 路由组下的路由所渲染的视图中生效。

<a id="filters" name="filters"></a>
## 过滤器

过滤器使用 `|` 运算符对值进行转换。它们支持可选参数，并按从左到右的顺序链式调用：

```html
{{ name|title }}
{{ tags|join(", ") }}
{{ users|selectattr("active")|map(attribute="email")|join(", ") }}
```
<a id="available-filters" name="available-filters"></a>
### 可用过滤器

以下是你最常使用的过滤器。查看 [MiniJinja 过滤器参考](https://docs.rs/minijinja/latest/minijinja/filters/index.html)获取完整列表。

| 字符串 | 说明 |
| --- | --- |
| `upper`, `lower` | 将文本转换为大写或小写。 |
| `title`, `capitalize` | 将每个单词的首字母大写，或仅将第一个单词的首字母大写。 |
| `trim` | 去除两端的空白字符。 |
| `replace(from, to)` | 替换出现的文本。 |
| `split(separator)`, `lines` | 按分隔符或按行将字符串拆分为列表。 |
| `format(..)` | 填充 `%s` 占位符：`"%s of %s"\|format(page, pages)`。 |
| `urlencode` | 对文本进行百分号编码，以便用于 URL 查询字符串。 |

| 列表 | 说明 |
| --- | --- |
| `length`, `count` | 返回元素数量（也适用于字符串和映射）。 |
| `join(separator)` | 将元素连接为单个字符串。 |
| `first`, `last` | 返回第一个或最后一个元素。 |
| `min`, `max`, `sum` | 返回最小值、最大值或总和。 |
| `sort`, `reverse`, `unique` | 对元素进行排序、反转或去重（`sort(attribute="name")` 按字段排序）。 |
| `map(attribute=..)` | 从每个元素中提取一个字段（`users\|map(attribute="email")`），或应用一个过滤器（`map("upper")`）。 |
| `select(test)`, `reject(test)` | 保留或丢弃匹配测试的元素：`numbers\|select("odd")`。 |
| `selectattr(field)`, `rejectattr(field)` | 保留或丢弃字段为真值或通过测试的元素：`users\|selectattr("role", "eq", "admin")`。 |
| `groupby(field)` | 按字段将元素分组为包含 `grouper` 和 `list` 的对象。 |
| `batch(size)`, `slice(count)` | 将列表拆分为固定大小的行或指定数量的列。 |

| 数字 | 说明 |
| --- | --- |
| `round(precision)` | 四舍五入到指定的小数位数：`price\|round(2)`。 |
| `abs` | 返回绝对值。 |
| `int`, `float` | 转换为整数或浮点数。 |

| 日期 | 说明 |
| --- | --- |
| `date(format)` | 使用 [strftime 语法](https://docs.rs/jiff/latest/jiff/fmt/strtime/)按 UTC 格式化日期：`created_at\|date` 渲染为 `October 5, 2026`，而 `created_at\|date("%b %-d, %H:%M")` 渲染为 `Oct 5, 14:30`。传入 `tz="America/Chicago"` 可指定其他时区。 |
| `for_humans` | 格式化相对时间，例如 `3 minutes ago` 或 `in 2 hours`，以 [`laravel::now()`](/rust/docs/0.x/time#the-current-time) 为基准计算。 |
| `compact_for_humans` | 缩写相对时间中的单位：`{{ post.created_at\|compact_for_humans }}` 会渲染为 `3m ago` 而不是 `3 minutes ago`。 |

这些过滤器接受由你的模型序列化后的 ISO 日期和时间戳字符串，例如 `2026-10-05T14:30:00Z` 和 `2026-10-05`。

| 映射 | 说明 |
| --- | --- |
| `items` | 返回键值对，以便在循环中迭代。 |
| `dictsort` | 返回按键排序的键值对。 |

| 其他 | 说明 |
| --- | --- |
| `default(value)`, `d(value)` | 当变量未定义时返回回退值。 |
| `safe` | 将值标记为受信任的 HTML，使其不会被转义。 |
| `escape`, `e` | 立即转义一个值。 |
| `js` | 对值进行安全编码，以便用于[脚本和带引号的属性](#passing-data-to-scripts)。 |
| `tojson` | 将值序列化为 JSON。 |
| `pprint` | 美化打印值以方便调试。 |

<a id="custom-filters-and-functions" name="custom-filters-and-functions"></a>
### 自定义过滤器和函数

当内置过滤器无法满足你的需求时，可以在 `src/app.rs` 的 `with_views` 中使用 `views.minijinja(...)` 注册你自己的过滤器或函数。每个过滤器或函数都是一个普通的 Rust 函数或闭包：

```rust
use laravel::prelude::*;

Application::configure()
    .with_views(|views, _| {
        views.minijinja(|environment| {
            environment.add_filter("money", |cents: i64| {
                format!("${}.{:02}", cents / 100, cents % 100)
            });

            environment.add_function("year", || laravel::now().year());
        });
    })
```

```html
{{ order.total|money }} &copy; {{ year() }}
```

扩展包可以在其[服务提供者](/rust/docs/0.x/packages#service-providers)的 `register` 方法中通过调用 `app.views().minijinja(...)` 来注册自定义过滤器和函数。Laravel 在 `laravel::view::minijinja` 重新导出了 MiniJinja（用于 `Value` 等类型），而 [`minijinja-contrib`](https://docs.rs/minijinja-contrib) crate 则提供了 `truncate` 和 `wordcount` 等额外过滤器。

<a id="functions" name="functions"></a>
## 函数

除了 [Laravel 的辅助函数](#laravels-helpers)以及用于[功能开关](/rust/docs/0.x/feature-flags#sharing-features-with-pages)的 `feature(..)` 之外，MiniJinja 还提供了以下内置函数：

| 函数 | 说明 |
| --- | --- |
| `range(stop)`, `range(start, stop, step)` | 生成数字序列：`{% for i in range(1, 6) %}`。 |
| `dict(..)` | 根据关键字参数构建一个映射：`dict(size="large", color="red")`。 |
| `namespace(..)` | 创建一个可变对象，用于在[循环内更新值](#setting-variables)。 |
| `debug()` | 输出作用域内的所有变量，用于[调试模板](#debugging-templates)。 |

<a id="whitespace-control" name="whitespace-control"></a>
## 空白控制

在标签定界符内部添加 `-` 会去除该侧周围的空白字符（包括换行符）：

```html
<ul>
    {%- for item in items %}
    <li>{{ item }}</li>
    {%- endfor %}
</ul>
```

<a id="debugging-templates" name="debugging-templates"></a>
## 调试模板

渲染失败的模板（例如引用了拼写错误的变量）会产生服务器错误。在[调试模式](/rust/docs/0.x/errors#debug-mode)下，错误页面会高亮显示模板的文件、行号以及周围的源码。

要检查模板中当前可用的每个变量，请输出 `debug()`：

```html
<pre>{{ debug() }}</pre>
```
