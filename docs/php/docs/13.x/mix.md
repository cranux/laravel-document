# Laravel Mix

- [简介](#introduction)

<a id="introduction" name="introduction"></a>
## 简介

> [!WARNING]
> Laravel Mix 是一个不再积极维护的旧版扩展包。你可以使用 [Vite](/php/docs/13.x/vite) 作为现代化的替代方案。

[Laravel Mix](https://github.com/laravel-mix/laravel-mix) 是由 [Laracasts](https://laracasts.com) 创始人 Jeffrey Way 开发的扩展包，它提供了一套流畅的 API，用于通过多种常见的 CSS 和 JavaScript 预处理器为你的 Laravel 应用定义 [webpack](https://webpack.js.org) 构建步骤。

换句话说，Mix 让编译和压缩应用的 CSS 与 JavaScript 文件变得轻而易举。通过简单的方法链调用，你可以流畅地定义前端资源构建管线。例如：

```js
mix.js('resources/js/app.js', 'public/js')
    .postCss('resources/css/app.css', 'public/css');
```

如果你曾对如何上手 webpack 和前端资源编译感到困惑和不知所措，那么你一定会喜欢上 Laravel Mix。不过，在开发应用时你并不必须使用它；你可以自由选择任何你喜欢的前端资源构建工具，甚至完全不使用任何工具。

> [!NOTE]
> 在新安装的 Laravel 中，Vite 已经取代了 Laravel Mix。如需查阅 Mix 文档，请访问 [Laravel Mix 官方](https://laravel-mix.com/) 网站。如果你想切换到 Vite，请参阅我们的 [Vite 迁移指南](https://github.com/laravel/vite-plugin/blob/main/UPGRADE.md#migrating-from-laravel-mix-to-vite)。
