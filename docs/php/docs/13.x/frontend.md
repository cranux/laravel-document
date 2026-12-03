# 前端

- [简介](#introduction)
- [使用 PHP](#using-php)
    - [PHP 与 Blade](#php-and-blade)
    - [Livewire](#livewire)
    - [入门套件](#php-starter-kits)
- [使用 React、Svelte 或 Vue](#using-react-svelte-or-vue)
    - [Inertia](#inertia)
    - [入门套件](#inertia-starter-kits)
- [资源打包](#bundling-assets)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 是一个后端框架，提供了构建现代 Web 应用所需的所有功能，例如[路由](/php/docs/13.x/routing)、[验证](/php/docs/13.x/validation)、[缓存](/php/docs/13.x/cache)、[队列](/php/docs/13.x/queues)、[文件存储](/php/docs/13.x/filesystem)等。不过，我们认为为开发者提供出色的全栈体验同样重要，这其中也包括构建应用前端的强大方案。

在使用 Laravel 构建应用时，主要有两种前端开发方式，具体选择哪种方式取决于你是希望借助 PHP 来构建前端，还是使用 React、Svelte 和 Vue 等 JavaScript 框架。下文将分别介绍这两种选择，帮助你为自己的应用做出最合适的前端开发决策。

<a id="using-php" name="using-php"></a>
## 使用 PHP

<a id="php-and-blade" name="php-and-blade"></a>
### PHP 与 Blade

过去，大多数 PHP 应用都是通过简单的 HTML 模板，在其中穿插 PHP `echo` 语句来渲染请求期间从数据库检索到的数据，从而向浏览器输出 HTML：

```blade
<div>
    <?php foreach ($users as $user): ?>
        Hello, <?php echo $user->name; ?> <br />
    <?php endforeach; ?>
</div>
```

在 Laravel 中，这种渲染 HTML 的方式仍然可以通过[视图](/php/docs/13.x/views)和 [Blade](/php/docs/13.x/blade) 来实现。Blade 是一种极其轻量的模板语言，提供了便捷、简洁的语法来展示数据、遍历数据等：

```blade
<div>
    @foreach ($users as $user)
        Hello, {{ $user->name }} <br />
    @endforeach
</div>
```

以这种方式构建应用时，表单提交和其他页面交互通常会从服务器接收一个全新的 HTML 文档，并由浏览器重新渲染整个页面。时至今日，许多应用依然非常适合以这种方式使用简单的 Blade 模板来构建前端。

<a id="growing-expectations" name="growing-expectations"></a>
#### 日益增长的期望

然而，随着用户对 Web 应用期望的不断提高，许多开发者发现有必要构建更加动态、交互体验更加精致的前端。基于此，一些开发者选择开始使用 React、Svelte 和 Vue 等 JavaScript 框架来构建应用前端。

另一些开发者则更倾向于继续使用他们熟悉的后端语言，因此开发出了能够以自己偏好的后端语言为主来构建现代 Web 应用 UI 的解决方案。例如，在 [Rails](https://rubyonrails.org/) 生态中，这催生了 [Turbo](https://turbo.hotwired.dev/)、[Hotwire](https://hotwired.dev/) 和 [Stimulus](https://stimulus.hotwired.dev/) 等库。

在 Laravel 生态中，主要使用 PHP 创建现代、动态前端的需求催生了 [Laravel Livewire](https://livewire.laravel.com) 和 [Alpine.js](https://alpinejs.dev/)。

<a id="livewire" name="livewire"></a>
### Livewire

[Laravel Livewire](https://livewire.laravel.com) 是一个用于构建由 Laravel 驱动的前端的框架，它能够带来与使用 React、Svelte 和 Vue 等现代 JavaScript 框架构建的前端一样动态、现代且充满活力的体验。

使用 Livewire 时，你需要创建 Livewire“组件”来渲染 UI 中的独立部分，并暴露可以从应用前端调用和交互的方法与数据。例如，一个简单的“Counter”组件可能如下所示：

```php
<?php

use Livewire\Component;

new class extends Component
{
    public $count = 0;

    public function increment()
    {
        $this->count++;
    }
};
?>

<div>
    <button wire:click="increment">+</button>
    <h1>{{ $count }}</h1>
</div>

```

如你所见，Livewire 允许你编写诸如 `wire:click` 之类的新 HTML 属性，将 Laravel 应用的前端与后端连接起来。此外，你还可以使用简单的 Blade 表达式来渲染组件的当前状态。

对许多人来说，Livewire 彻底改变了使用 Laravel 进行前端开发的方式，使他们能够留在熟悉的 Laravel 环境中构建现代、动态的 Web 应用。通常，使用 Livewire 的开发者还会借助 [Alpine.js](https://alpinejs.dev/)，仅在需要的地方（例如渲染对话框窗口）为前端“点缀”一些 JavaScript。

如果你刚接触 Laravel，我们建议先熟悉[视图](/php/docs/13.x/views)和 [Blade](/php/docs/13.x/blade) 的基本用法。然后，查阅官方 [Laravel Livewire 文档](https://livewire.laravel.com/docs)，了解如何借助交互式 Livewire 组件让你的应用更上一层楼。

<a id="php-starter-kits" name="php-starter-kits"></a>
### 入门套件

如果你想使用 PHP 和 Livewire 构建前端，可以利用我们的 [Livewire 入门套件](/php/docs/13.x/starter-kits)快速启动应用开发。

<a id="using-react-svelte-or-vue" name="using-react-svelte-or-vue"></a>
## 使用 React、Svelte 或 Vue

尽管使用 Laravel 和 Livewire 已经可以构建现代前端，但许多开发者仍然更喜欢发挥 React、Svelte 或 Vue 等 JavaScript 框架的强大能力。这使开发者能够利用通过 NPM 获取的丰富 JavaScript 包和工具生态。

然而，如果没有额外的工具支持，将 Laravel 与 React、Svelte 或 Vue 搭配使用会让我们不得不解决各种复杂问题，例如客户端路由、数据注水（data hydration）和身份认证。客户端路由通常可以通过使用像 [Next](https://nextjs.org/) 和 [Nuxt](https://nuxt.com/) 这样具有强约定性的 React / Svelte / Vue 框架来简化；但当将 Laravel 这样的后端框架与这些前端框架搭配使用时，数据注水和身份认证依然是复杂且繁琐的难题。

此外，开发者还不得不维护两个独立的代码仓库，通常需要跨仓库协调维护、发布和部署工作。虽然这些问题并非不可逾越，但我们认为这并不是一种高效或愉悦的应用开发方式。

<a id="inertia" name="inertia"></a>
### Inertia

值得庆幸的是，Laravel 兼顾了两者的优势。[Inertia](https://inertiajs.com) 架起了连接你的 Laravel 应用与现代 React、Svelte 或 Vue 前端的桥梁，让你能够使用 React、Svelte 或 Vue 构建功能完备的现代前端，同时利用 Laravel 路由和控制器来处理路由、数据注水与身份认证——而且这一切都在同一个代码仓库中完成。通过这种方式，你可以充分享受 Laravel 与 React / Svelte / Vue 的全部强大功能，而无需牺牲任何一方的能力。

在你的 Laravel 应用中安装 Inertia 后，你可以像往常一样编写路由和控制器。不过，你将从控制器返回一个 Inertia 页面，而不是返回 Blade 模板：

```php
<?php

namespace App\Http\Controllers;

use App\Models\User;
use Inertia\Inertia;
use Inertia\Response;

class UserController extends Controller
{
    /**
     * Show the profile for a given user.
     */
    public function show(string $id): Response
    {
        return Inertia::render('users/show', [
            'user' => User::findOrFail($id)
        ]);
    }
}
```

每个 Inertia 页面都对应一个 React、Svelte 或 Vue 组件，通常存放在应用的 `resources/js/pages` 目录中。通过 `Inertia::render` 方法传递给页面的数据将用于为页面组件的“props”注入数据：

```jsx
import Layout from '@/layouts/authenticated';
import { Head } from '@inertiajs/react';

export default function Show({ user }) {
    return (
        <Layout>
            <Head title="Welcome" />
            <h1>Welcome</h1>
            <p>Hello {user.name}, welcome to Inertia.</p>
        </Layout>
    )
}
```

如你所见，Inertia 让你在构建前端时能够充分发挥 React、Svelte 或 Vue 的全部能力，同时在 Laravel 驱动的后端与 JavaScript 驱动的前端之间提供了一座轻量级的桥梁。

#### 服务端渲染

如果你的应用需要服务端渲染，因而对采用 Inertia 有所顾虑，大可不必担心。Inertia 提供了[服务端渲染支持](https://inertiajs.com/server-side-rendering)。而且，当你通过 [Laravel Cloud](https://cloud.laravel.com) 或 [Laravel Forge](https://forge.laravel.com) 部署应用时，可以轻松确保 Inertia 的服务端渲染进程始终处于运行状态。

<a id="inertia-starter-kits" name="inertia-starter-kits"></a>
### 入门套件

如果你想使用 Inertia 搭配 React / Svelte / Vue 构建前端，可以利用我们的 [React、Svelte 或 Vue 应用入门套件](/php/docs/13.x/starter-kits)快速启动应用开发。所有这些入门套件都会使用 Inertia、React / Svelte / Vue、[Tailwind](https://tailwindcss.com) 和 [Vite](https://vitejs.dev) 为你搭建好应用的前后端身份认证流程脚手架，让你可以立即着手实现你的下一个伟大创意。

<a id="bundling-assets" name="bundling-assets"></a>
## 资源打包

无论你选择使用 Blade 和 Livewire，还是 React / Svelte / Vue 和 Inertia 来开发前端，你通常都需要将应用的 CSS 打包为可用于生产环境的资源。当然，如果你选择使用 React、Svelte 或 Vue 构建应用前端，你还需要将组件打包为可供浏览器运行的 JavaScript 资源。

默认情况下，Laravel 使用 [Vite](https://vitejs.dev) 来打包你的资源。Vite 在本地开发期间提供闪电般的构建速度和近乎实时的模块热替换（HMR）。在所有全新的 Laravel 应用中（包括使用我们[入门套件](/php/docs/13.x/starter-kits)创建的应用），你都会看到一个 `vite.config.js` 文件，它会加载我们轻量的 Laravel Vite 插件，让 Vite 在 Laravel 应用中使用起来得心应手。

开始使用 Laravel 和 Vite 最快的方法，是通过[我们的应用入门套件](/php/docs/13.x/starter-kits)启动应用开发，它提供了前后端身份认证脚手架，帮助你快速起步。

> [!NOTE]
> 有关在 Laravel 中使用 Vite 的更详细文档，请参阅我们的[资源打包与编译专项文档](/php/docs/13.x/vite)。
