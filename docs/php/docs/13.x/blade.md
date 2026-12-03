# Blade 模板

- [简介](#introduction)
    - [使用 Livewire 为 Blade 赋能](#supercharging-blade-with-livewire)
- [显示数据](#displaying-data)
    - [HTML 实体编码](#html-entity-encoding)
    - [Blade 与 JavaScript 框架](#blade-and-javascript-frameworks)
- [Blade 指令](#blade-directives)
    - [If 语句](#if-statements)
    - [Switch 语句](#switch-statements)
    - [循环](#loops)
    - [Loop 变量](#the-loop-variable)
    - [条件样式类](#conditional-classes)
    - [附加属性](#additional-attributes)
    - [引入子视图](#including-subviews)
    - [`@once` 指令](#the-once-directive)
    - [原生 PHP](#raw-php)
    - [字体](#fonts)
    - [注释](#comments)
- [组件](#components)
    - [渲染组件](#rendering-components)
    - [索引组件](#index-components)
    - [向组件传递数据](#passing-data-to-components)
    - [组件属性](#component-attributes)
    - [保留关键字](#reserved-keywords)
    - [插槽](#slots)
    - [内联组件视图](#inline-component-views)
    - [动态组件](#dynamic-components)
    - [手动注册组件](#manually-registering-components)
- [匿名组件](#anonymous-components)
    - [匿名索引组件](#anonymous-index-components)
    - [数据属性 / 特性](#data-properties-attributes)
    - [访问父级数据](#accessing-parent-data)
    - [匿名组件路径](#anonymous-component-paths)
- [构建布局](#building-layouts)
    - [使用组件构建布局](#layouts-using-components)
    - [使用模板继承构建布局](#layouts-using-template-inheritance)
- [表单](#forms)
    - [CSRF 字段](#csrf-field)
    - [Method 字段](#method-field)
    - [验证错误](#validation-errors)
- [堆栈](#stacks)
- [服务注入](#service-injection)
- [渲染内联 Blade 模板](#rendering-inline-blade-templates)
- [渲染 Blade 片段](#rendering-blade-fragments)
- [扩展 Blade](#extending-blade)
    - [自定义 Echo 处理器](#custom-echo-handlers)
    - [自定义 If 语句](#custom-if-statements)

<a id="introduction" name="introduction"></a>
## 简介

Blade 是 Laravel 自带的简单而又强大的模板引擎。与某些 PHP 模板引擎不同，Blade 并不限制你在模板中使用原生 PHP 代码。事实上，所有 Blade 模板都会被编译为原生 PHP 代码并缓存，直到模板被修改为止，这意味着 Blade 几乎不会给你的应用带来任何额外开销。Blade 模板文件使用 `.blade.php` 文件扩展名，通常存放在 `resources/views` 目录中。

可以使用全局辅助函数 `view` 从路由或控制器返回 Blade 视图。当然，正如[视图](/php/docs/13.x/views)文档中所述，可以通过 `view` 辅助函数的第二个参数将数据传递给 Blade 视图：

```php
Route::get('/', function () {
    return view('greeting', ['name' => 'Finn']);
});
```

<a id="supercharging-blade-with-livewire" name="supercharging-blade-with-livewire"></a>
### 使用 Livewire 为 Blade 赋能

想让你的 Blade 模板更进一步、轻松构建动态界面吗？不妨了解一下 [Laravel Livewire](https://livewire.laravel.com)。Livewire 允许你编写具备动态功能的 Blade 组件——这些功能通常只有 React、Svelte 或 Vue 等前端框架才能实现，从而提供了一种构建现代响应式前端的出色方式，而无需承担众多 JavaScript 框架的复杂性、客户端渲染或构建步骤。

<a id="displaying-data" name="displaying-data"></a>
## 显示数据

你可以通过将变量包裹在花括号中，来显示传递给 Blade 视图的数据。例如，给定以下路由：

```php
Route::get('/', function () {
    return view('welcome', ['name' => 'Samantha']);
});
```

你可以像这样显示 `name` 变量的内容：

```blade
Hello, {{ $name }}.
```

> [!NOTE]
> Blade 的 `{{ }}` 输出语句会自动通过 PHP 的 `htmlspecialchars` 函数处理，以防止 XSS 攻击。

你不仅限于显示传递给视图的变量内容，还可以输出任何 PHP 函数的执行结果。事实上，你可以在 Blade 输出语句中放入任何你想要的 PHP 代码：

```blade
The current UNIX timestamp is {{ time() }}.
```

<a id="html-entity-encoding" name="html-entity-encoding"></a>
### HTML 实体编码

默认情况下，Blade（以及 Laravel 的 `e` 函数）会对 HTML 实体进行双重编码。如果你想禁用双重编码，可以在 `AppServiceProvider` 的 `boot` 方法中调用 `Blade::withoutDoubleEncoding` 方法：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Blade;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Blade::withoutDoubleEncoding();
    }
}
```

<a id="displaying-unescaped-data" name="displaying-unescaped-data"></a>
#### 显示未转义的数据

默认情况下，Blade 的 `{{ }}` 语句会自动通过 PHP 的 `htmlspecialchars` 函数处理，以防止 XSS 攻击。如果你不希望数据被转义，可以使用以下语法：

```blade
Hello, {!! $name !!}.
```

或者，你也可以将字符串包裹在 `Illuminate\Support\HtmlString` 实例中。即使使用 `{{ }}` 语句显示，Blade 也不会转义这些实例：

```php
use Illuminate\Support\HtmlString;

$name = new HtmlString('<strong>Taylor</strong>');
```

```blade
Hello, {{ $name }}.
```

> [!WARNING]
> 在输出由应用用户提供的内容时要格外小心。在显示用户提供的数据时，通常应使用经过转义的双花括号语法，以防止 XSS 攻击。

<a id="blade-and-javascript-frameworks" name="blade-and-javascript-frameworks"></a>
### Blade 与 JavaScript 框架

由于许多 JavaScript 框架也使用「花括号」来表示应在浏览器中显示指定表达式，你可以使用 `@` 符号告知 Blade 渲染引擎该表达式应保持原样。例如：

```blade
<h1>Laravel</h1>

Hello, @{{ name }}.
```

在这个例子中，`@` 符号会被 Blade 移除；而 `{{ name }}` 表达式则会由 Blade 引擎原样保留，从而交由你的 JavaScript 框架进行渲染。

`@` 符号也可用于转义 Blade 指令：

```blade
{{-- Blade template --}}
@@if()

<!-- HTML output -->
@if()
```

<a id="rendering-json" name="rendering-json"></a>
#### 渲染 JSON

有时，你可能会向视图传递一个数组，目的是将其渲染为 JSON 以初始化 JavaScript 变量。例如：

```blade
<script>
    var app = <?php echo json_encode($array); ?>;
</script>
```

不过，与手动调用 `json_encode` 相比，你可以使用 `Illuminate\Support\Js::from` 方法。`from` 方法接受与 PHP 的 `json_encode` 函数相同的参数；但它会确保生成的 JSON 已正确转义，以便包含在 HTML 引号中。`from` 方法将返回一个字符串形式的 `JSON.parse` JavaScript 语句，将给定的对象或数组转换为有效的 JavaScript 对象：

```blade
<script>
    var app = {{ Illuminate\Support\Js::from($array) }};
</script>
```

最新版本的 Laravel 应用骨架包含一个 `Js` 门面，方便你在 Blade 模板中使用此功能：

```blade
<script>
    var app = {{ Js::from($array) }};
</script>
```

> [!WARNING]
> 你应该仅使用 `Js::from` 方法将现有变量渲染为 JSON。Blade 模板基于正则表达式实现，尝试向该指令传递复杂表达式可能会导致意外失败。

<a id="the-at-verbatim-directive" name="the-at-verbatim-directive"></a>
#### `@verbatim` 指令

如果你在模板的很大一部分中都要显示 JavaScript 变量，可以将 HTML 包裹在 `@verbatim` 指令中，这样就不必在每个 Blade 输出语句前加上 `@` 符号：

```blade
@verbatim
    <div class="container">
        Hello, {{ name }}.
    </div>
@endverbatim
```

<a id="blade-directives" name="blade-directives"></a>
## Blade 指令

除了模板继承和显示数据之外，Blade 还为常见的 PHP 控制结构（例如条件语句和循环）提供了便捷的简写指令。这些简写指令为使用 PHP 控制结构提供了非常简洁明了的方式，同时又与对应的 PHP 语法保持一致的熟悉感。

<a id="if-statements" name="if-statements"></a>
### If 语句

你可以使用 `@if`、`@elseif`、`@else` 和 `@endif` 指令构建 `if` 语句。这些指令的功能与其对应的 PHP 语法完全相同：

```blade
@if (count($records) === 1)
    I have one record!
@elseif (count($records) > 1)
    I have multiple records!
@else
    I don't have any records!
@endif
```

为了方便起见，Blade 还提供了 `@unless` 指令：

```blade
@unless (Auth::check())
    You are not signed in.
@endunless
```

除了上面讨论的条件指令外，`@isset` 和 `@empty` 指令也可以作为其各自 PHP 函数的便捷简写：

```blade
@isset($records)
    // $records is defined and is not null...
@endisset

@empty($records)
    // $records is "empty"...
@endempty
```

<a id="authentication-directives" name="authentication-directives"></a>
#### 认证指令

`@auth` 和 `@guest` 指令可用于快速判断当前用户是否已[认证](/php/docs/13.x/authentication)或为访客：

```blade
@auth
    // The user is authenticated...
@endauth

@guest
    // The user is not authenticated...
@endguest
```

如果需要，你也可以在使用 `@auth` 和 `@guest` 指令时指定要检查的认证守卫：

```blade
@auth('admin')
    // The user is authenticated...
@endauth

@guest('admin')
    // The user is not authenticated...
@endguest
```

<a id="environment-directives" name="environment-directives"></a>
#### 环境指令

你可以使用 `@production` 指令检查应用是否正在生产环境中运行：

```blade
@production
    // Production specific content...
@endproduction
```

或者，你也可以使用 `@env` 指令判断应用是否正在特定环境中运行：

```blade
@env('staging')
    // The application is running in "staging"...
@endenv

@env(['staging', 'production'])
    // The application is running in "staging" or "production"...
@endenv
```

<a id="section-directives" name="section-directives"></a>
#### 区块指令

你可以使用 `@hasSection` 指令判断模板继承区块是否包含内容：

```blade
@hasSection('navigation')
    <div class="pull-right">
        @yield('navigation')
    </div>

    <div class="clearfix"></div>
@endif
```

你可以使用 `sectionMissing` 指令判断某个区块是否没有内容：

```blade
@sectionMissing('navigation')
    <div class="pull-right">
        @include('default-navigation')
    </div>
@endif
```

<a id="session-directives" name="session-directives"></a>
#### Session 指令

`@session` 指令可用于判断某个 [session](/php/docs/13.x/session) 值是否存在。如果该 session 值存在，则会解析 `@session` 和 `@endsession` 指令之间的模板内容。在 `@session` 指令的内容块中，你可以输出 `$value` 变量来显示该 session 值：

```blade
@session('status')
    <div class="p-4 bg-green-100">
        {{ $value }}
    </div>
@endsession
```

<a id="context-directives" name="context-directives"></a>
#### 上下文（Context）指令

`@context` 指令可用于判断某个[上下文（Context）](/php/docs/13.x/context)值是否存在。如果该上下文值存在，则会解析 `@context` 和 `@endcontext` 指令之间的模板内容。在 `@context` 指令的内容块中，你可以输出 `$value` 变量来显示该上下文值：

```blade
@context('canonical')
    <link href="{{ $value }}" rel="canonical">
@endcontext
```

<a id="switch-statements" name="switch-statements"></a>
### Switch 语句

可以使用 `@switch`、`@case`、`@break`、`@default` 和 `@endswitch` 指令构建 switch 语句：

```blade
@switch($i)
    @case(1)
        First case...
        @break

    @case(2)
        Second case...
        @break

    @default
        Default case...
@endswitch
```

<a id="loops" name="loops"></a>
### 循环

除了条件语句外，Blade 还提供了用于处理 PHP 循环结构的简单指令。同样，这些指令中的每一个都与其对应的 PHP 语法功能完全相同：

```blade
@for ($i = 0; $i < 10; $i++)
    The current value is {{ $i }}
@endfor

@foreach ($users as $user)
    <p>This is user {{ $user->id }}</p>
@endforeach

@forelse ($users as $user)
    <li>{{ $user->name }}</li>
@empty
    <p>No users</p>
@endforelse

@while (true)
    <p>I'm looping forever.</p>
@endwhile
```

> [!NOTE]
> 在遍历 `foreach` 循环时，你可以使用 [loop 变量](#the-loop-variable)获取有关循环的有用信息，例如当前是否处于循环的第一次或最后一次迭代。

在使用循环时，你还可以使用 `@continue` 和 `@break` 指令跳过当前迭代或终止循环：

```blade
@foreach ($users as $user)
    @if ($user->type == 1)
        @continue
    @endif

    <li>{{ $user->name }}</li>

    @if ($user->number == 5)
        @break
    @endif
@endforeach
```

你也可以在指令声明中直接包含继续或中断的条件：

```blade
@foreach ($users as $user)
    @continue($user->type == 1)

    <li>{{ $user->name }}</li>

    @break($user->number == 5)
@endforeach
```
<a id="the-loop-variable" name="the-loop-variable"></a>
### 循环变量

在遍历 `foreach` 循环时，循环内部将可以使用一个 `$loop` 变量。该变量提供了一些有用的信息，例如当前循环索引以及当前是否为循环的第一次或最后一次迭代：

```blade
@foreach ($users as $user)
    @if ($loop->first)
        This is the first iteration.
    @endif

    @if ($loop->last)
        This is the last iteration.
    @endif

    <p>This is user {{ $user->id }}</p>
@endforeach
```

如果你处于嵌套循环中，可以通过 `parent` 属性访问父级循环的 `$loop` 变量：

```blade
@foreach ($users as $user)
    @foreach ($user->posts as $post)
        @if ($loop->parent->first)
            This is the first iteration of the parent loop.
        @endif
    @endforeach
@endforeach
```

`$loop` 变量还包含许多其他有用的属性：

<div class="overflow-auto">

| 属性 | 描述 |
| ------------------ | ------------------------------------------------------ |
| `$loop->index` | 当前循环迭代的索引（从 0 开始）。 |
| `$loop->iteration` | 当前循环的迭代次数（从 1 开始）。 |
| `$loop->remaining` | 循环中剩余的迭代次数。 |
| `$loop->count` | 正在遍历的数组中的元素总数。 |
| `$loop->first` | 是否为循环的第一次迭代。 |
| `$loop->last` | 是否为循环的最后一次迭代。 |
| `$loop->even` | 是否为循环的偶数次迭代。 |
| `$loop->odd` | 是否为循环的奇数次迭代。 |
| `$loop->depth` | 当前循环的嵌套层级。 |
| `$loop->parent` | 在嵌套循环中时，表示父级循环的循环变量。 |

</div>

<a id="conditional-classes" name="conditional-classes"></a>
### 条件类与样式

`@class` 指令用于有条件地编译 CSS 类字符串。该指令接收一个类数组，其中数组的键包含你想要添加的一个或多个类，而值是布尔表达式。如果数组元素具有数字键，它将始终包含在渲染的类列表中：

```blade
@php
    $isActive = false;
    $hasError = true;
@endphp

<span @class([
    'p-4',
    'font-bold' => $isActive,
    'text-gray-500' => ! $isActive,
    'bg-red' => $hasError,
])></span>

<span class="p-4 text-gray-500 bg-red"></span>
```

同样地，可以使用 `@style` 指令有条件地向 HTML 元素添加内联 CSS 样式：

```blade
@php
    $isActive = true;
@endphp

<span @style([
    'background-color: red',
    'font-weight: bold' => $isActive,
])></span>

<span style="background-color: red; font-weight: bold;"></span>
```

<a id="additional-attributes" name="additional-attributes"></a>
### 附加属性

为方便起见，你可以使用 `@checked` 指令轻松指示给定的 HTML 复选框输入是否处于“选中”状态。如果提供的条件求值为 `true`，该指令将输出 `checked`：

```blade
<input
    type="checkbox"
    name="active"
    value="active"
    @checked(old('active', $user->active))
/>
```

同样地，可以使用 `@selected` 指令来指示给定的下拉选项是否应被“选中”：

```blade
<select name="version">
    @foreach ($product->versions as $version)
        <option value="{{ $version }}" @selected(old('version') == $version)>
            {{ $version }}
        </option>
    @endforeach
</select>
```

此外，可以使用 `@disabled` 指令来指示给定元素是否应被“禁用”：

```blade
<button type="submit" @disabled($errors->isNotEmpty())>Submit</button>
```

而且，可以使用 `@readonly` 指令来指示给定元素是否应为“只读”：

```blade
<input
    type="email"
    name="email"
    value="email@laravel.com"
    @readonly($user->isNotAdmin())
/>
```

另外，可以使用 `@required` 指令来指示给定元素是否应为“必填”：

```blade
<input
    type="text"
    name="title"
    value="title"
    @required($user->isAdmin())
/>
```

<a id="including-subviews" name="including-subviews"></a>
### 引入子视图

> [!NOTE]
> 虽然你可以自由使用 `@include` 指令，但 Blade [组件](#components)提供了类似的功能，并且在 `@include` 指令之上具有多项优势，例如数据和属性绑定。

Blade 的 `@include` 指令允许你在一个视图中引入另一个 Blade 视图。父视图中所有可用的变量在被引入的视图中同样可用：

```blade
<div>
    @include('shared.errors')

    <form>
        <!-- Form Contents -->
    </form>
</div>
```

尽管被引入的视图会继承父视图中的所有可用数据，但你也可以传递一个附加数据数组，使其在被引入的视图中可用：

```blade
@include('view.name', ['status' => 'complete'])
```

如果你尝试 `@include` 一个不存在的视图，Laravel 将会抛出错误。如果你想引入一个可能存在也可能不存在的视图，应该使用 `@includeIf` 指令：

```blade
@includeIf('view.name', ['status' => 'complete'])
```

如果你想在给定的布尔表达式求值为 `true` 或 `false` 时 `@include` 一个视图，可以使用 `@includeWhen` 和 `@includeUnless` 指令：

```blade
@includeWhen($boolean, 'view.name', ['status' => 'complete'])

@includeUnless($boolean, 'view.name', ['status' => 'complete'])
```

要从给定的视图数组中引入第一个存在的视图，可以使用 `includeFirst` 指令：

```blade
@includeFirst(['custom.admin', 'admin'], ['status' => 'complete'])
```

如果你想引入一个视图而不继承父视图中的任何变量，可以使用 `@includeIsolated` 指令。被引入的视图将只能访问你显式传递的变量：

```blade
@includeIsolated('view.name', ['user' => $user])
```

> [!WARNING]
> 你应避免在 Blade 视图中使用 `__DIR__` 和 `__FILE__` 常量，因为它们会指向已缓存的编译后视图的位置。

<a id="rendering-views-for-collections" name="rendering-views-for-collections"></a>
#### 为集合渲染视图

你可以使用 Blade 的 `@each` 指令将循环和视图引入合并为一行：

```blade
@each('view.name', $jobs, 'job')
```

`@each` 指令的第一个参数是为数组或集合中的每个元素渲染的视图。第二个参数是你希望遍历的数组或集合，第三个参数是在视图中分配给当前迭代元素的变量名。因此，例如你正在遍历一个 `jobs` 数组，通常你希望在视图中通过 `job` 变量来访问每个任务。当前迭代的数组键在视图中将作为 `key` 变量使用。

你还可以向 `@each` 指令传递第四个参数。该参数决定了当给定数组为空时将要渲染的视图。

```blade
@each('view.name', $jobs, 'job', 'view.empty')
```

> [!WARNING]
> 通过 `@each` 渲染的视图不会继承父视图中的变量。如果子视图需要这些变量，你应该改用 `@foreach` 和 `@include` 指令。

<a id="the-once-directive" name="the-once-directive"></a>
### `@once` 指令

`@once` 指令允许你定义模板的一部分，使其在每次渲染周期中仅被求值一次。这在利用[栈](#stacks)将特定 JavaScript 代码推送到页面头部时非常有用。例如，如果你在循环中渲染某个[组件](#components)，你可能希望仅在首次渲染该组件时将 JavaScript 推送到头部：

```blade
@once
    @push('scripts')
        <script>
            // Your custom JavaScript...
        </script>
    @endpush
@endonce
```

由于 `@once` 指令经常与 `@push` 或 `@prepend` 指令配合使用，为了方便起见，Laravel 提供了 `@pushOnce` 和 `@prependOnce` 指令：

```blade
@pushOnce('scripts')
    <script>
        // Your custom JavaScript...
    </script>
@endPushOnce
```

如果你正在从两个独立的 Blade 模板推送重复的内容，应该向 `@pushOnce` 指令传递一个唯一标识符作为第二个参数，以确保该内容仅被渲染一次：

```blade
<!-- pie-chart.blade.php -->
@pushOnce('scripts', 'chart.js')
    <script src="/chart.js"></script>
@endPushOnce

<!-- line-chart.blade.php -->
@pushOnce('scripts', 'chart.js')
    <script src="/chart.js"></script>
@endPushOnce
```

<a id="raw-php" name="raw-php"></a>
### 原生 PHP

在某些情况下，将 PHP 代码嵌入视图中会很有用。你可以使用 Blade 的 `@php` 指令在模板中执行一段纯 PHP 代码：

```blade
@php
    $counter = 1;
@endphp
```

或者，如果你只需要使用 PHP 导入一个类，可以使用 `@use` 指令：

```blade
@use('App\Models\Flight')
```

可以向 `@use` 指令提供第二个参数，为导入的类设置别名：

```blade
@use('App\Models\Flight', 'FlightModel')
```

如果同一个命名空间下有多个类，你可以对这些类的导入进行分组：

```blade
@use('App\Models\{Flight, Airport}')
```

`@use` 指令还支持通过在导入路径前加上 `function` 或 `const` 修饰符来导入 PHP 函数和常量：

```blade
@use(function App\Helpers\format_currency)
@use(const App\Constants\MAX_ATTEMPTS)
```

与类导入一样，函数和常量同样支持设置别名：

```blade
@use(function App\Helpers\format_currency, 'formatMoney')
@use(const App\Constants\MAX_ATTEMPTS, 'MAX_TRIES')
```

function 和 const 修饰符同样支持分组导入，允许你在单个指令中从同一命名空间导入多个符号：

```blade
@use(function App\Helpers\{format_currency, format_date})
@use(const App\Constants\{MAX_ATTEMPTS, DEFAULT_TIMEOUT})
```

<a id="fonts" name="fonts"></a>
### 字体

当使用 [Laravel 的 Vite 字体优化](/php/docs/13.x/vite#working-with-fonts) 时，你可以使用 `@fonts` 指令在应用布局中渲染配置好的字体预加载链接和内联字体 CSS：

```blade
<!doctype html>
<head>
    {{-- ... --}}

    @fonts
    @vite('resources/js/app.js')
</head>
```

`@fonts` 指令会渲染在 `vite.config.js` 文件中配置的所有字体系列。该指令通常应放置在应用根布局的 `<head>` 中，位于任何使用这些字体的内容之前。

如果某个页面只需要部分已配置的字体，可以向该指令传递一个或多个字体别名：

```blade
{{-- Load a single font alias... --}}
@fonts('sans')

{{-- Load multiple font aliases... --}}
@fonts(['sans', 'mono'])
```

字体别名是在 Vite 配置中定义字体时使用 `alias` 选项进行配置的。`@fonts` 指令会调用 `Vite` 门面提供的 `fonts` 方法，你也可以直接调用该方法：

```blade
{{ Vite::fonts(['sans', 'mono']) }}
```

<a id="comments" name="comments"></a>
### 注释

Blade 还允许你在视图中定义注释。不过，与 HTML 注释不同，Blade 注释不会包含在应用返回的 HTML 中：

```blade
{{-- This comment will not be present in the rendered HTML --}}
```

<a id="components" name="components"></a>
## 组件

组件和插槽提供了与区块（sections）、布局和引入（includes）类似的好处；不过，有些人可能会觉得组件和插槽的心智模型更容易理解。编写组件有两种方式：基于类的组件和匿名组件。

要创建基于类的组件，可以使用 `make:component` Artisan 命令。为了演示如何使用组件，我们将创建一个简单的 `Alert` 组件。`make:component` 命令会将该组件放置在 `app/View/Components` 目录中：

```shell
php artisan make:component Alert
```

`make:component` 命令还会为该组件创建一个视图模板。该视图将放置在 `resources/views/components` 目录中。为自己的应用编写组件时，`app/View/Components` 目录和 `resources/views/components` 目录中的组件会被自动发现，因此通常不需要额外的组件注册。

你也可以在子目录中创建组件：

```shell
php artisan make:component Forms/Input
```

上述命令将在 `app/View/Components/Forms` 目录中创建一个 `Input` 组件，并将视图放置在 `resources/views/components/forms` 目录中。
<a id="manually-registering-package-components" name="manually-registering-package-components"></a>
#### 手动注册扩展包组件

在为你自己的应用程序编写组件时，组件会在 `app/View/Components` 目录和 `resources/views/components` 目录中被自动发现。

不过，如果你正在构建一个使用 Blade 组件的扩展包，则需要手动注册组件类及其 HTML 标签别名。通常，你应该在扩展包服务提供者的 `boot` 方法中注册组件：

```php
use Illuminate\Support\Facades\Blade;

/**
 * Bootstrap your package's services.
 */
public function boot(): void
{
    Blade::component('package-alert', Alert::class);
}
```

组件注册完成后，就可以使用其标签别名进行渲染：

```blade
<x-package-alert/>
```

或者，你也可以使用 `componentNamespace` 方法按约定自动加载组件类。例如，一个 `Nightshade` 扩展包可能在 `Nightshade\Views\Components` 命名空间下包含 `Calendar` 和 `ColorPicker` 组件：

```php
use Illuminate\Support\Facades\Blade;

/**
 * Bootstrap your package's services.
 */
public function boot(): void
{
    Blade::componentNamespace('Nightshade\\Views\\Components', 'nightshade');
}
```

这将允许你通过 `package-name::` 语法，按供应商命名空间来使用扩展包组件：

```blade
<x-nightshade::calendar />
<x-nightshade::color-picker />
```

Blade 会通过将组件名称转换为帕斯卡命名法（PascalCase），自动检测与此组件关联的类。同时，也支持使用“点”语法来指定子目录。

<a id="rendering-components" name="rendering-components"></a>
### 渲染组件

要显示组件，你可以在某个 Blade 模板中使用 Blade 组件标签。Blade 组件标签以字符串 `x-` 开头，后跟组件类的短横线命名（kebab-case）：

```blade
<x-alert/>

<x-user-profile/>
```

如果组件类嵌套在 `app/View/Components` 目录更深的位置，可以使用 `.` 字符来表示目录嵌套。例如，假设某个组件位于 `app/View/Components/Inputs/Button.php`，我们可以像这样渲染它：

```blade
<x-inputs.button/>
```

如果你想按条件渲染组件，可以在组件类中定义一个 `shouldRender` 方法。如果 `shouldRender` 方法返回 `false`，则不会渲染该组件：

```php
use Illuminate\Support\Str;

/**
 * Whether the component should be rendered
 */
public function shouldRender(): bool
{
    return Str::length($this->message) > 0;
}
```

<a id="index-components" name="index-components"></a>
### 索引组件

有时，组件属于某个组件组，你可能希望将相关组件分组放在同一个目录中。例如，设想一个具有如下类结构的“card”组件：

```text
App\View\Components\Card\Card
App\View\Components\Card\Header
App\View\Components\Card\Body
```

由于根组件 `Card` 嵌套在 `Card` 目录中，你可能会以为需要通过 `<x-card.card>` 来渲染该组件。然而，当组件的文件名与组件所在目录名相同时，Laravel 会自动将该组件视为“根”组件，并允许你在渲染时无需重复目录名：

```blade
<x-card>
    <x-card.header>...</x-card.header>
    <x-card.body>...</x-card.body>
</x-card>
```

<a id="passing-data-to-components" name="passing-data-to-components"></a>
### 向组件传递数据

你可以使用 HTML 属性向 Blade 组件传递数据。硬编码的原始值可以通过简单的 HTML 属性字符串传递给组件。而 PHP 表达式和变量则应通过以 `:` 字符为前缀的属性传递给组件：

```blade
<x-alert type="error" :message="$message"/>
```

你应该在组件类的构造函数中定义组件的所有数据属性。组件上的所有公共属性都会自动在组件的视图中可用。无需在组件的 `render` 方法中手动将数据传递给视图：

```php
<?php

namespace App\View\Components;

use Illuminate\View\Component;
use Illuminate\View\View;

class Alert extends Component
{
    /**
     * Create the component instance.
     */
    public function __construct(
        public string $type,
        public string $message,
    ) {}

    /**
     * Get the view / contents that represent the component.
     */
    public function render(): View
    {
        return view('components.alert');
    }
}
```

在渲染组件时，你可以通过按名称输出变量来显示组件公共变量的内容：

```blade
<div class="alert alert-{{ $type }}">
    {{ $message }}
</div>
```

<a id="casing" name="casing"></a>
#### 命名大小写

组件构造函数参数应使用 `camelCase`（小驼峰命名）来指定，而在 HTML 属性中引用这些参数名称时则应使用 `kebab-case`（短横线命名）。例如，给定以下组件构造函数：

```php
/**
 * Create the component instance.
 */
public function __construct(
    public string $alertType,
) {}
```

可以像这样向组件传入 `$alertType` 参数：

```blade
<x-alert alert-type="danger" />
```

<a id="short-attribute-syntax" name="short-attribute-syntax"></a>
#### 简写属性语法

在向组件传递属性时，你也可以使用“简写属性”语法。由于属性名称通常与其对应的变量名称相同，这种语法往往非常方便：

```blade
{{-- Short attribute syntax... --}}
<x-profile :$userId :$name />

{{-- Is equivalent to... --}}
<x-profile :user-id="$userId" :name="$name" />
```

<a id="escaping-attribute-rendering" name="escaping-attribute-rendering"></a>
#### 转义属性渲染

由于某些 JavaScript 框架（例如 Alpine.js）也会使用以冒号为前缀的属性，你可以使用双冒号（`::`）前缀来告知 Blade 该属性不是 PHP 表达式。例如，给定以下组件：

```blade
<x-button ::class="{ danger: isDeleting }">
    Submit
</x-button>
```

Blade 将渲染出如下 HTML：

```blade
<button :class="{ danger: isDeleting }">
    Submit
</button>
```

<a id="component-methods" name="component-methods"></a>
#### 组件方法

除了公共变量可在组件模板中使用之外，组件上的任何公共方法也可以被调用。例如，假设某个组件具有一个 `isSelected` 方法：

```php
/**
 * Determine if the given option is the currently selected option.
 */
public function isSelected(string $option): bool
{
    return $option === $this->selected;
}
```

你可以通过调用与该方法名称匹配的变量，在组件模板中执行此方法：

```blade
<option {{ $isSelected($value) ? 'selected' : '' }} value="{{ $value }}">
    {{ $label }}
</option>
```

<a id="additional-dependencies" name="additional-dependencies"></a>
#### 额外依赖

如果你的组件需要来自 Laravel [服务容器](/php/docs/13.x/container)的依赖，可以将它们列在组件所有数据属性之前，容器会自动将其注入：

```php
use App\Services\AlertCreator;

/**
 * Create the component instance.
 */
public function __construct(
    public AlertCreator $creator,
    public string $type,
    public string $message,
) {}
```

<a id="hiding-attributes-and-methods" name="hiding-attributes-and-methods"></a>
#### 隐藏属性 / 方法

如果你想阻止某些公共方法或属性作为变量暴露给组件模板，可以将它们添加到组件的 `$except` 数组属性中：

```php
<?php

namespace App\View\Components;

use Illuminate\View\Component;

class Alert extends Component
{
    /**
     * The properties / methods that should not be exposed to the component template.
     *
     * @var array
     */
    protected $except = ['type'];

    /**
     * Create the component instance.
     */
    public function __construct(
        public string $type,
    ) {}
}
```

<a id="component-attributes" name="component-attributes"></a>
### 组件属性

我们已经探讨了如何向组件传递数据属性；然而，有时你可能需要指定额外的 HTML 属性（例如 `class`），这些属性并不属于组件运行所需的数据。通常，你希望将这些额外属性传递到组件模板的根元素上。例如，假设我们要像这样渲染一个 `alert` 组件：

```blade
<x-alert type="error" :message="$message" class="mt-4"/>
```

所有不属于组件构造函数的属性都会自动添加到组件的“属性包（attribute bag）”中。该属性包会自动通过 `$attributes` 变量在组件中提供。你可以通过在组件中输出该变量来渲染所有属性：

```blade
<div {{ $attributes }}>
    <!-- Component content -->
</div>
```

> [!WARNING]
> 目前不支持在组件标签内使用诸如 `@env` 之类的指令。例如，`<x-alert :live="@env('production')"/>` 将不会被编译。

<a id="default-merged-attributes" name="default-merged-attributes"></a>
#### 默认 / 合并属性

有时，你可能需要为属性指定默认值，或者将额外的值合并到组件的某些属性中。为此，可以使用属性包的 `merge` 方法。该方法对于定义应始终应用到组件上的一组默认 CSS 类尤其有用：

```blade
<div {{ $attributes->merge(['class' => 'alert alert-'.$type]) }}>
    {{ $message }}
</div>
```

假设按如下方式使用此组件：

```blade
<x-alert type="error" :message="$message" class="mb-4"/>
```

组件最终渲染出的 HTML 将如下所示：

```blade
<div class="alert alert-error mb-4">
    <!-- Contents of the $message variable -->
</div>
```

<a id="conditionally-merge-classes" name="conditionally-merge-classes"></a>
#### 按条件合并类

有时，你可能希望在给定条件为 `true` 时合并 CSS 类。你可以通过 `class` 方法实现这一点，该方法接受一个类数组，其中数组键包含要添加的一个或多个类，而值为布尔表达式。如果数组元素具有数字键，则该元素将始终包含在渲染后的类列表中：

```blade
<div {{ $attributes->class(['p-4', 'bg-red' => $hasError]) }}>
    {{ $message }}
</div>
```

如果你需要将其他属性合并到组件上，可以在 `class` 方法后链式调用 `merge` 方法：

```blade
<button {{ $attributes->class(['p-4'])->merge(['type' => 'button']) }}>
    {{ $slot }}
</button>
```

> [!NOTE]
> 如果你需要对不应接收合并属性的其他 HTML 元素按条件编译类，可以使用 [@class 指令](#conditional-classes)。

<a id="non-class-attribute-merging" name="non-class-attribute-merging"></a>
#### 非 class 属性的合并

当合并非 `class` 属性时，提供给 `merge` 方法的值将被视为该属性的“默认”值。不过，与 `class` 属性不同，这些属性不会与注入的属性值合并，而是会被直接覆盖。例如，一个 `button` 组件的实现可能如下所示：

```blade
<button {{ $attributes->merge(['type' => 'button']) }}>
    {{ $slot }}
</button>
```

要使用自定义的 `type` 渲染该按钮组件，可以在使用组件时进行指定。如果未指定 `type`，则会使用 `button` 类型：

```blade
<x-button type="submit">
    Submit
</x-button>
```

在此示例中，`button` 组件渲染出的 HTML 将是：

```blade
<button type="submit">
    Submit
</button>
```

如果你希望除 `class` 之外的其他属性也能将其默认值与注入值拼接在一起，可以使用 `prepends` 方法。在此示例中，`data-controller` 属性将始终以 `profile-controller` 开头，任何额外注入的 `data-controller` 值都将放在该默认值之后：

```blade
<div {{ $attributes->merge(['data-controller' => $attributes->prepends('profile-controller')]) }}>
    {{ $slot }}
</div>
```

<a id="filtering-attributes" name="filtering-attributes"></a>
#### 获取与过滤属性

你可以使用 `filter` 方法过滤属性。该方法接受一个闭包，如果你希望在属性包中保留该属性，该闭包应返回 `true`：

```blade
{{ $attributes->filter(fn (string $value, string $key) => $key == 'foo') }}
```

为了方便起见，你可以使用 `whereStartsWith` 方法获取键名以给定字符串开头的所有属性：

```blade
{{ $attributes->whereStartsWith('wire:model') }}
```

相反，可以使用 `whereDoesntStartWith` 方法排除键名以给定字符串开头的所有属性：

```blade
{{ $attributes->whereDoesntStartWith('wire:model') }}
```

使用 `first` 方法，你可以渲染给定属性包中的第一个属性：

```blade
{{ $attributes->whereStartsWith('wire:model')->first() }}
```

如果你想检查组件上是否存在某个属性，可以使用 `has` 方法。该方法接受属性名称作为唯一参数，并返回一个布尔值，指示该属性是否存在：

```blade
@if ($attributes->has('class'))
    <div>Class attribute is present</div>
@endif
```

如果向 `has` 方法传入一个数组，该方法将判断所有给定的属性是否都存在于组件上：

```blade
@if ($attributes->has(['name', 'class']))
    <div>All of the attributes are present</div>
@endif
```

`hasAny` 方法可用于判断给定的任意属性是否存在于组件上：

```blade
@if ($attributes->hasAny(['href', ':href', 'v-bind:href']))
    <div>One of the attributes is present</div>
@endif
```

你可以使用 `get` 方法获取特定属性的值：

```blade
{{ $attributes->get('class') }}
```

`only` 方法可用于仅获取具有给定键名的属性：

```blade
{{ $attributes->only(['class']) }}
```

`except` 方法可用于获取除具有给定键名之外的所有属性：

```blade
{{ $attributes->except(['class']) }}
```

<a id="reserved-keywords" name="reserved-keywords"></a>
### 保留关键字

默认情况下，部分关键字被保留供 Blade 内部渲染组件使用。以下关键字不能在你的组件中定义为公共属性或方法名：

<div class="content-list" markdown="1">

- `data`
- `render`
- `resolve`
- `resolveView`
- `shouldRender`
- `view`
- `withAttributes`
- `withName`

</div>
<a id="slots" name="slots"></a>
### 插槽

你经常需要通过“插槽（slot）”向组件传递额外内容。组件插槽通过输出 `$slot` 变量来渲染。为了演示这个概念，假设 `alert` 组件具有以下标记：

```blade
<!-- /resources/views/components/alert.blade.php -->

<div class="alert alert-danger">
    {{ $slot }}
</div>
```

我们可以通过向组件中注入内容来将数据传递给 `slot`：

```blade
<x-alert>
    <strong>Whoops!</strong> Something went wrong!
</x-alert>
```

有时，组件可能需要在组件内的不同位置渲染多个不同的插槽。让我们修改 `alert` 组件，使其允许注入一个“title”插槽：

```blade
<!-- /resources/views/components/alert.blade.php -->

<span class="alert-title">{{ $title }}</span>

<div class="alert alert-danger">
    {{ $slot }}
</div>
```

你可以使用 `x-slot` 标签定义具名插槽的内容。任何不在显式 `x-slot` 标签内的内容都会通过 `$slot` 变量传递给组件：

```xml
<x-alert>
    <x-slot:title>
        Server Error
    </x-slot>

    <strong>Whoops!</strong> Something went wrong!
</x-alert>
```

你可以调用插槽的 `isEmpty` 方法来判断插槽是否包含内容：

```blade
<span class="alert-title">{{ $title }}</span>

<div class="alert alert-danger">
    @if ($slot->isEmpty())
        This is default content if the slot is empty.
    @else
        {{ $slot }}
    @endif
</div>
```

此外，还可以使用 `hasActualContent` 方法来判断插槽是否包含非 HTML 注释的“实际”内容：

```blade
@if ($slot->hasActualContent())
    The scope has non-comment content.
@endif
```

<a id="scoped-slots" name="scoped-slots"></a>
#### 作用域插槽

如果你使用过 Vue 等 JavaScript 框架，可能对“作用域插槽”并不陌生，它允许你在插槽内部访问来自组件的数据或方法。在 Laravel 中，你可以通过在组件上定义公共方法或属性，并在插槽内通过 `$component` 变量访问组件来实现类似行为。在下面的示例中，我们假设 `x-alert` 组件的组件类上定义了一个公共方法 `formatAlert`：

```blade
<x-alert>
    <x-slot:title>
        {{ $component->formatAlert('Server Error') }}
    </x-slot>

    <strong>Whoops!</strong> Something went wrong!
</x-alert>
```

<a id="slot-attributes" name="slot-attributes"></a>
#### 插槽属性

与 Blade 组件类似，你可以为插槽指定额外的[属性](#component-attributes)，例如 CSS 类名：

```xml
<x-card class="shadow-sm">
    <x-slot:heading class="font-bold">
        Heading
    </x-slot>

    Content

    <x-slot:footer class="text-sm">
        Footer
    </x-slot>
</x-card>
```

要操作插槽属性，你可以访问插槽变量的 `attributes` 属性。有关如何操作属性的更多信息，请参阅[组件属性](#component-attributes)文档：

```blade
@props([
    'heading',
    'footer',
])

<div {{ $attributes->class(['border']) }}>
    <h1 {{ $heading->attributes->class(['text-lg']) }}>
        {{ $heading }}
    </h1>

    {{ $slot }}

    <footer {{ $footer->attributes->class(['text-gray-700']) }}>
        {{ $footer }}
    </footer>
</div>
```

<a id="inline-component-views" name="inline-component-views"></a>
### 内联组件视图

对于非常小的组件，同时管理组件类和组件视图模板可能会显得有些繁琐。因此，你可以将组件标记包装在 `Illuminate\View\RawTemplate` 实例中，直接从 `render` 方法返回：

```php
use Illuminate\View\RawTemplate;

/**
 * Get the view / contents that represent the component.
 */
public function render(): RawTemplate
{
    return new RawTemplate(<<<'blade'
        <div class="alert alert-danger">
            {{ $slot }}
        </div>
    blade);
}
```

> [!WARNING]
> `RawTemplate` 会被编译并作为 Blade 执行，因此注入的内容可能会导致远程代码执行。切勿使用不可信数据构建模板。相反，请将数据传递给组件，并使用 Blade 的转义语法 `{{ }}` 来显示它。

<a id="generating-inline-view-components" name="generating-inline-view-components"></a>
#### 生成内联视图组件

要创建渲染内联视图的组件，可以在执行 `make:component` 命令时使用 `inline` 选项：

```shell
php artisan make:component Alert --inline
```

<a id="using-attributes-slots-within-component-class" name="using-attributes-slots-within-component-class"></a>
#### 在内联视图中访问属性和插槽

如果你需要在类的 `render` 方法中获取组件名称、属性或插槽，可以改为返回一个闭包。该闭包接收一个 `$data` 数组作为唯一参数：

```php
use Closure;
use Illuminate\View\RawTemplate;

/**
 * Get the view / contents that represent the component.
 */
public function render(): Closure
{
    return function (array $data) {
        // $data['componentName'];
        // $data['attributes'];
        // $data['slot'];

        if ($data['slot']->isEmpty()) {
            return new RawTemplate('<div {{ $attributes }}>No content provided.</div>');
        }

        return new RawTemplate('<div {{ $attributes }}>{{ $slot }}</div>');
    };
}
```

`componentName` 等于 HTML 标签中 `x-` 前缀之后的名称。因此，`<x-alert />` 的 `componentName` 将是 `alert`。`attributes` 元素将包含 HTML 标签上存在的所有属性。`slot` 元素是一个包含组件插槽内容的 `Illuminate\View\ComponentSlot` 实例。

该闭包应返回视图名称或 `RawTemplate` 实例。

> [!WARNING]
> `$data` 数组中的元素应被视为不可信数据，因为它们包含传递给组件的属性和插槽内容。切勿将它们嵌入到闭包返回的模板中，否则可能会导致远程代码执行。

<a id="dynamic-components" name="dynamic-components"></a>
### 动态组件

有时你可能需要渲染一个组件，但直到运行时才知道应该渲染哪个组件。在这种情况下，你可以使用 Laravel 内置的 `dynamic-component` 组件，根据运行时的值或变量来渲染组件：

```blade
// $componentName = "secondary-button";

<x-dynamic-component :component="$componentName" class="mt-4" />
```

<a id="manually-registering-components" name="manually-registering-components"></a>
### 手动注册组件

> [!NOTE]
> 以下关于手动注册组件的文档主要适用于正在编写包含视图组件的 Laravel 扩展包的开发者。如果你不是在编写扩展包，这部分组件文档可能对你并不适用。

为自己的应用编写组件时，组件会在 `app/View/Components` 目录和 `resources/views/components` 目录中被自动发现。

但是，如果你正在构建使用 Blade 组件的扩展包，或者将组件放置在非约定目录中，则需要手动注册组件类及其 HTML 标签别名，以便 Laravel 知道去哪里查找该组件。通常，你应该在扩展包服务提供者的 `boot` 方法中注册组件：

```php
use Illuminate\Support\Facades\Blade;
use VendorPackage\View\Components\AlertComponent;

/**
 * Bootstrap your package's services.
 */
public function boot(): void
{
    Blade::component('package-alert', AlertComponent::class);
}
```

一旦组件注册完成，就可以使用其标签别名进行渲染：

```blade
<x-package-alert/>
```

#### 自动加载扩展包组件

或者，你可以使用 `componentNamespace` 方法按约定自动加载组件类。例如，一个 `Nightshade` 扩展包可能在 `Nightshade\Views\Components` 命名空间下包含 `Calendar` 和 `ColorPicker` 组件：

```php
use Illuminate\Support\Facades\Blade;

/**
 * Bootstrap your package's services.
 */
public function boot(): void
{
    Blade::componentNamespace('Nightshade\\Views\\Components', 'nightshade');
}
```

这将允许通过供应商命名空间使用 `package-name::` 语法来调用扩展包组件：

```blade
<x-nightshade::calendar />
<x-nightshade::color-picker />
```

Blade 会通过将组件名称转换为帕斯卡命名法（PascalCase）来自动检测与该组件关联的类。同时还支持使用“点”表示法引用子目录。

<a id="anonymous-components" name="anonymous-components"></a>
## 匿名组件

与内联组件类似，匿名组件也提供了一种通过单个文件管理组件的机制。不过，匿名组件仅使用单个视图文件，且没有关联的类。要定义匿名组件，只需将 Blade 模板放在 `resources/views/components` 目录中即可。例如，假设你在 `resources/views/components/alert.blade.php` 中定义了一个组件，你可以直接像这样渲染它：

```blade
<x-alert/>
```

如果组件嵌套在 `components` 目录更深层的子目录中，可以使用 `.` 字符来指明路径。例如，假设组件定义在 `resources/views/components/inputs/button.blade.php`，你可以像这样渲染它：

```blade
<x-inputs.button/>
```

要通过 Artisan 创建匿名组件，可以在调用 `make:component` 命令时使用 `--view` 标志：

```shell
php artisan make:component forms.input --view
```

上述命令将在 `resources/views/components/forms/input.blade.php` 创建一个 Blade 文件，并可以通过 `<x-forms.input />` 作为组件进行渲染。

<a id="anonymous-index-components" name="anonymous-index-components"></a>
### 匿名索引组件

有时，当一个组件由多个 Blade 模板组成时，你可能希望将该组件的所有模板分组放在同一个目录中。例如，假设一个“手风琴（accordion）”组件具有以下目录结构：

```text
/resources/views/components/accordion.blade.php
/resources/views/components/accordion/item.blade.php
```

这种目录结构允许你像这样渲染 accordion 组件及其子项：

```blade
<x-accordion>
    <x-accordion.item>
        ...
    </x-accordion.item>
</x-accordion>
```

然而，为了能够通过 `x-accordion` 渲染 accordion 组件，我们不得不将“索引（index）”accordion 组件模板放在 `resources/views/components` 目录中，而不能将其与其他 accordion 相关模板一起嵌套在 `accordion` 目录内。

值得庆幸的是，Blade 允许你在组件目录本身内放置一个与组件目录同名的文件。当该模板存在时，即使它嵌套在目录内，也可以作为组件的“根”元素进行渲染。因此，我们可以继续使用上面示例中给出的相同 Blade 语法，只需将目录结构调整如下：

```text
/resources/views/components/accordion/accordion.blade.php
/resources/views/components/accordion/item.blade.php
```

<a id="data-properties-attributes" name="data-properties-attributes"></a>
### 数据属性（Properties）/ 属性（Attributes）

由于匿名组件没有任何关联的类，你可能会好奇如何区分哪些数据应作为变量传递给组件，哪些属性应放入组件的[属性包](#component-attributes)中。

你可以在组件 Blade 模板的顶部使用 `@props` 指令来指定哪些属性应被视为数据变量。组件上的所有其他属性都将通过组件的属性包提供。如果你想为数据变量提供默认值，可以将变量名指定为数组键，将默认值指定为数组值：

```blade
<!-- /resources/views/components/alert.blade.php -->

@props(['type' => 'info', 'message'])

<div {{ $attributes->merge(['class' => 'alert alert-'.$type]) }}>
    {{ $message }}
</div>
```

有了上述组件定义后，我们可以像这样渲染该组件：

```blade
<x-alert type="error" :message="$message" class="mb-4"/>
```

<a id="accessing-parent-data" name="accessing-parent-data"></a>
### 访问父组件数据

有时你可能希望在子组件内部访问父组件的数据。在这种情况下，你可以使用 `@aware` 指令。例如，假设我们正在构建一个由父组件 `<x-menu>` 和子组件 `<x-menu.item>` 组成的复杂菜单组件：

```blade
<x-menu color="purple">
    <x-menu.item>...</x-menu.item>
    <x-menu.item>...</x-menu.item>
</x-menu>
```

&lt;x-menu&gt; 组件的实现可能如下所示：

```blade
<!-- /resources/views/components/menu/index.blade.php -->

@props(['color' => 'gray'])

<ul {{ $attributes->merge(['class' => 'bg-'.$color.'-200']) }}>
    {{ $slot }}
</ul>
```

由于 `color` 属性只传递给了父组件（`<x-menu>`），因此它在 `<x-menu.item>` 内部是不可用的。不过，如果我们使用 `@aware` 指令，就可以让它在 `<x-menu.item>` 内部也可用：

```blade
<!-- /resources/views/components/menu/item.blade.php -->

@aware(['color' => 'gray'])

<li {{ $attributes->merge(['class' => 'text-'.$color.'-800']) }}>
    {{ $slot }}
</li>
```

> [!WARNING]
> `@aware` 指令无法访问未通过 HTML 属性显式传递给父组件的父组件数据。未显式传递给父组件的 `@props` 默认值也无法被 `@aware` 指令访问。
<a id="anonymous-component-paths" name="anonymous-component-paths"></a>
### 匿名组件路径

如前所述，匿名组件通常是通过将 Blade 模板放置在 `resources/views/components` 目录中来定义的。不过，有时你可能希望在默认路径之外，向 Laravel 注册其他的匿名组件路径。

`anonymousComponentPath` 方法接收匿名组件所在位置的「路径」作为第一个参数，并接收一个可选的组件所属「命名空间」作为第二个参数。通常，应在应用程序某个[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用此方法：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Blade::anonymousComponentPath(__DIR__.'/../components');
}
```

如上例所示，当注册组件路径时未指定前缀，在 Blade 组件中渲染它们时也无需使用对应的前缀。例如，如果在上述注册的路径中存在一个 `panel.blade.php` 组件，则可以像这样渲染它：

```blade
<x-panel />
```

也可以将前缀「命名空间」作为第二个参数传递给 `anonymousComponentPath` 方法：

```php
Blade::anonymousComponentPath(__DIR__.'/../components', 'dashboard');
```

当提供了前缀时，渲染该「命名空间」下的组件时，可以通过在组件名称前加上该组件的命名空间前缀来进行渲染：

```blade
<x-dashboard::panel />
```

<a id="building-layouts" name="building-layouts"></a>
## 构建布局

<a id="layouts-using-components" name="layouts-using-components"></a>
### 使用组件构建布局

大多数 Web 应用程序在不同的页面之间都会保持相同的整体布局。如果必须在我们创建的每个视图中重复编写整套布局 HTML，应用程序将会变得极其繁琐且难以维护。幸运的是，我们可以很方便地将此布局定义为单个 [Blade 组件](#components)，然后在整个应用程序中复用它。

<a id="defining-the-layout-component" name="defining-the-layout-component"></a>
#### 定义布局组件

例如，假设我们正在构建一个「待办事项」列表应用程序。我们可以定义一个如下所示的 `layout` 组件：

```blade
<!-- resources/views/components/layout.blade.php -->

<html>
    <head>
        <title>{{ $title ?? 'Todo Manager' }}</title>
    </head>
    <body>
        <h1>Todos</h1>
        <hr/>
        {{ $slot }}
    </body>
</html>
```

<a id="applying-the-layout-component" name="applying-the-layout-component"></a>
#### 应用布局组件

定义好 `layout` 组件后，我们就可以创建一个使用该组件的 Blade 视图。在此示例中，我们将定义一个用于显示任务列表的简单视图：

```blade
<!-- resources/views/tasks.blade.php -->

<x-layout>
    @foreach ($tasks as $task)
        <div>{{ $task }}</div>
    @endforeach
</x-layout>
```

请记住，注入到组件中的内容将会传递给 `layout` 组件中的默认 `$slot` 变量。你可能已经注意到，如果提供了 `$title` 插槽，我们的 `layout` 也会使用它；否则将显示默认标题。我们可以使用[组件文档](#components)中讨论的标准插槽语法，从任务列表视图中注入自定义标题：

```blade
<!-- resources/views/tasks.blade.php -->

<x-layout>
    <x-slot:title>
        Custom Title
    </x-slot>

    @foreach ($tasks as $task)
        <div>{{ $task }}</div>
    @endforeach
</x-layout>
```

现在我们已经定义了布局视图和任务列表视图，只需从路由中返回 `task` 视图即可：

```php
use App\Models\Task;

Route::get('/tasks', function () {
    return view('tasks', ['tasks' => Task::all()]);
});
```

<a id="layouts-using-template-inheritance" name="layouts-using-template-inheritance"></a>
### 使用模板继承构建布局

<a id="defining-a-layout" name="defining-a-layout"></a>
#### 定义布局

布局也可以通过「模板继承」来创建。在引入[组件](#components)之前，这是构建应用程序的主要方式。

首先，让我们看一个简单的示例。我们先来看看页面布局。由于大多数 Web 应用程序在不同页面之间都保持相同的整体布局，将此布局定义为单个 Blade 视图会非常方便：

```blade
<!-- resources/views/layouts/app.blade.php -->

<html>
    <head>
        <title>App Name - @yield('title')</title>
    </head>
    <body>
        @section('sidebar')
            This is the master sidebar.
        @show

        <div class="container">
            @yield('content')
        </div>
    </body>
</html>
```

如你所见，该文件包含典型的 HTML 标记。不过，请注意 `@section` 和 `@yield` 指令。顾名思义，`@section` 指令用于定义一个内容区块，而 `@yield` 指令用于显示给定区块的内容。

现在我们已经为应用程序定义了一个布局，接下来让我们定义一个继承该布局的子页面。

<a id="extending-a-layout" name="extending-a-layout"></a>
#### 继承布局

定义子视图时，使用 `@extends` Blade 指令来指定子视图应该「继承」哪个布局。继承 Blade 布局的视图可以使用 `@section` 指令将内容注入到布局的各个区块中。请记住，正如上例所示，这些区块的内容将使用 `@yield` 在布局中显示：

```blade
<!-- resources/views/child.blade.php -->

@extends('layouts.app')

@section('title', 'Page Title')

@section('sidebar')
    @@parent

    <p>This is appended to the master sidebar.</p>
@endsection

@section('content')
    <p>This is my body content.</p>
@endsection
```

在此示例中，`sidebar` 区块使用了 `@@parent` 指令，向布局的侧边栏追加（而不是覆盖）内容。视图渲染时，`@@parent` 指令将被替换为布局中的对应内容。

> [!NOTE]
> 与前面的示例不同，这里的 `sidebar` 区块以 `@endsection` 结尾，而不是 `@show`。`@endsection` 指令仅定义一个区块，而 `@show` 则会定义并**立即输出**该区块。

`@yield` 指令还接受一个默认值作为其第二个参数。如果被输出的区块未定义，则会渲染该默认值：

```blade
@yield('content', 'Default content')
```

<a id="forms" name="forms"></a>
## 表单

<a id="csrf-field" name="csrf-field"></a>
### CSRF 字段

每当在应用程序中定义 HTML 表单时，都应在表单中包含一个隐藏的 CSRF 令牌字段，以便 [CSRF 保护](/php/docs/13.x/csrf)中间件能够验证该请求。你可以使用 `@csrf` Blade 指令来生成该令牌字段：

```blade
<form method="POST" action="/profile">
    @csrf

    ...
</form>
```

<a id="method-field" name="method-field"></a>
### Method 字段

由于 HTML 表单无法直接发起 `PUT`、`PATCH` 或 `DELETE` 请求，你需要添加一个隐藏的 `_method` 字段来伪造这些 HTTP 请求动词。`@method` Blade 指令可以为你创建此字段：

```blade
<form action="/foo/bar" method="POST">
    @method('PUT')

    ...
</form>
```

<a id="validation-errors" name="validation-errors"></a>
### 验证错误

`@error` 指令可用于快速检查给定属性是否存在[验证错误消息](/php/docs/13.x/validation#quick-displaying-the-validation-errors)。在 `@error` 指令块内部，你可以输出 `$message` 变量以显示错误消息：

```blade
<!-- /resources/views/post/create.blade.php -->

<label for="title">Post Title</label>

<input
    id="title"
    type="text"
    class="@error('title') is-invalid @enderror"
/>

@error('title')
    <div class="alert alert-danger">{{ $message }}</div>
@enderror
```

由于 `@error` 指令会被编译为「if」语句，因此当某个属性没有错误时，你可以使用 `@else` 指令来渲染相应内容：

```blade
<!-- /resources/views/auth.blade.php -->

<label for="email">Email address</label>

<input
    id="email"
    type="email"
    class="@error('email') is-invalid @else is-valid @enderror"
/>
```

在包含多个表单的页面上，你可以将[特定错误包的名称](/php/docs/13.x/validation#named-error-bags)作为第二个参数传递给 `@error` 指令，以获取相应的验证错误消息：

```blade
<!-- /resources/views/auth.blade.php -->

<label for="email">Email address</label>

<input
    id="email"
    type="email"
    class="@error('email', 'login') is-invalid @enderror"
/>

@error('email', 'login')
    <div class="alert alert-danger">{{ $message }}</div>
@enderror
```

<a id="stacks" name="stacks"></a>
## 堆栈

Blade 允许你将内容推送到命名堆栈中，然后在另一个视图或布局中的其他位置渲染这些内容。这对于指定子视图所需的任何 JavaScript 库尤其有用：

```blade
@push('scripts')
    <script src="/example.js"></script>
@endpush
```

如果你希望在给定布尔表达式的计算结果为 `true` 时再 `@push` 内容，可以使用 `@pushIf` 指令：

```blade
@pushIf($shouldPush, 'scripts')
    <script src="/example.js"></script>
@endPushIf
```

你可以根据需要多次向堆栈推送内容。要渲染堆栈中的全部内容，只需将堆栈名称传递给 `@stack` 指令即可：

```blade
<head>
    <!-- Head Contents -->

    @stack('scripts')
</head>
```

`@stack` 指令会渲染执行到该指令时已经推送的内容。之后才推送的内容（例如在同一个布局组件中，位于 `@stack` 指令下方渲染的组件所推送的内容）将不会被包含在内。如果你需要从这类组件中推送内容，请将 `@stack` 指令放在它们之后，例如放在 `<body>` 标签的末尾。

如果你想将内容前置添加到堆栈的开头，应该使用 `@prepend` 指令：

```blade
@push('scripts')
    This will be second...
@endpush

// Later...

@prepend('scripts')
    This will be first...
@endprepend
```

`@hasstack` 指令可用于判断堆栈是否为空：

```blade
@hasstack('list')
    <ul>
        @stack('list')
    </ul>
@endif
```

<a id="service-injection" name="service-injection"></a>
## 服务注入

`@inject` 指令可用于从 Laravel [服务容器](/php/docs/13.x/container)中获取服务。传递给 `@inject` 的第一个参数是用于存放该服务的变量名，第二个参数则是你希望解析的服务类名或接口名：

```blade
@inject('metrics', 'App\Services\MetricsService')

<div>
    Monthly Revenue: {{ $metrics->monthlyRevenue() }}.
</div>
```

<a id="rendering-inline-blade-templates" name="rendering-inline-blade-templates"></a>
## 渲染内联 Blade 模板

有时你可能需要将原始的 Blade 模板字符串转换为有效的 HTML。你可以使用 `Blade` 门面提供的 `render` 方法来实现这一点。`render` 方法接收 Blade 模板字符串，以及一个可选的要传递给模板的数据数组：

```php
use Illuminate\Support\Facades\Blade;

return Blade::render('Hello, {{ $name }}', ['name' => 'Julian Bashir']);
```

Laravel 通过将内联 Blade 模板写入 `storage/framework/views` 目录来进行渲染。如果你希望 Laravel 在渲染完 Blade 模板后删除这些临时文件，可以向该方法传入 `deleteCachedView` 参数：

```php
return Blade::render(
    'Hello, {{ $name }}',
    ['name' => 'Julian Bashir'],
    deleteCachedView: true
);
```

> [!WARNING]
> 传递给 `render` 方法的模板字符串会被当作 Blade 编译并执行，因此注入的内容可能会导致远程代码执行。切勿使用不可信的数据构建模板。相反，应通过该方法的第二个参数传入数据，并使用 Blade 的转义语法 `{{ }}` 来显示它。

<a id="rendering-blade-fragments" name="rendering-blade-fragments"></a>
## 渲染 Blade 片段

当使用诸如 [Turbo](https://turbo.hotwired.dev/) 和 [htmx](https://htmx.org/) 等前端框架时，有时你可能只需要在 HTTP 响应中返回 Blade 模板的一部分。Blade「片段」正好可以实现这一点。首先，将 Blade 模板的一部分置于 `@fragment` 和 `@endfragment` 指令之间：

```blade
@fragment('user-list')
    <ul>
        @foreach ($users as $user)
            <li>{{ $user->name }}</li>
        @endforeach
    </ul>
@endfragment
```

然后，在渲染使用该模板的视图时，你可以调用 `fragment` 方法来指定仅在输出的 HTTP 响应中包含指定的片段：

```php
return view('dashboard', ['users' => $users])->fragment('user-list');
```

`fragmentIf` 方法允许你根据给定条件有条件地返回视图片段。否则，将返回整个视图：

```php
return view('dashboard', ['users' => $users])
    ->fragmentIf($request->hasHeader('HX-Request'), 'user-list');
```

`fragments` 和 `fragmentsIf` 方法允许你在响应中返回多个视图片段。这些片段将被拼接在一起：

```php
view('dashboard', ['users' => $users])
    ->fragments(['user-list', 'comment-list']);

view('dashboard', ['users' => $users])
    ->fragmentsIf(
        $request->hasHeader('HX-Request'),
        ['user-list', 'comment-list']
    );
```

<a id="extending-blade" name="extending-blade"></a>
## 扩展 Blade

Blade 允许你使用 `directive` 方法定义自己的自定义指令。当 Blade 编译器遇到自定义指令时，它会以该指令中包含的表达式作为参数调用所提供的回调。

下面的示例创建了一个 `@datetime($var)` 指令，用于格式化给定的 `$var`（它应该是一个 `DateTime` 实例）：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Blade;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        // ...
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Blade::directive('datetime', function (string $expression) {
            return "<?php echo ($expression)->format('m/d/Y H:i'); ?>";
        });
    }
}
```

如你所见，我们将在传入指令的任意表达式后链式调用 `format` 方法。因此，在此示例中，该指令最终生成的 PHP 代码将是：

```php
<?php echo ($var)->format('m/d/Y H:i'); ?>
```

> [!WARNING]
> 更新 Blade 指令的逻辑后，你需要删除所有已缓存的 Blade 视图。可以使用 `view:clear` Artisan 命令来清除缓存的 Blade 视图。
<a id="custom-echo-handlers" name="custom-echo-handlers"></a>
### 自定义 Echo 处理器

如果你尝试使用 Blade “输出（echo）”一个对象，将会调用该对象的 `__toString` 方法。[__toString](https://www.php.net/manual/en/language.oop5.magic.php#object.tostring) 方法是 PHP 内置的“魔术方法”之一。然而，有时你可能无法控制给定类的 `__toString` 方法，例如当你交互的类属于第三方库时。

在这些情况下，Blade 允许你为该特定类型的对象注册一个自定义 Echo 处理器。为此，你应该调用 Blade 的 `stringable` 方法。`stringable` 方法接收一个闭包。该闭包应该为其负责渲染的对象类型声明类型提示。通常，应该在应用程序的 `AppServiceProvider` 类的 `boot` 方法中调用 `stringable` 方法：

```php
use Illuminate\Support\Facades\Blade;
use Money\Money;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Blade::stringable(function (Money $money) {
        return $money->formatTo('en_GB');
    });
}
```

定义好自定义 Echo 处理器后，你就可以直接在 Blade 模板中输出该对象：

```blade
Cost: {{ $money }}
```

<a id="custom-if-statements" name="custom-if-statements"></a>
### 自定义 If 语句

在定义简单的自定义条件语句时，编写自定义指令有时会显得过于复杂。为此，Blade 提供了 `Blade::if` 方法，使你可以使用闭包快速定义自定义条件指令。例如，我们来定义一个检查应用程序所配置的默认“磁盘（disk）”的自定义条件。我们可以在 `AppServiceProvider` 的 `boot` 方法中完成此操作：

```php
use Illuminate\Support\Facades\Blade;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Blade::if('disk', function (string $value) {
        return config('filesystems.default') === $value;
    });
}
```

定义好自定义条件后，你就可以在模板中使用它：

```blade
@disk('local')
    <!-- The application is using the local disk... -->
@elsedisk('s3')
    <!-- The application is using the s3 disk... -->
@else
    <!-- The application is using some other disk... -->
@enddisk

@unlessdisk('local')
    <!-- The application is not using the local disk... -->
@enddisk
```
