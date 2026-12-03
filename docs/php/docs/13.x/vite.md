# 资源打包 (Vite)

- [简介](#introduction)
- [安装与配置](#installation)
  - [安装 Node](#installing-node)
  - [安装 Vite 与 Laravel 插件](#installing-vite-and-laravel-plugin)
  - [配置 Vite](#configuring-vite)
  - [加载脚本与样式](#loading-your-scripts-and-styles)
- [运行 Vite](#running-vite)
- [使用 JavaScript](#working-with-scripts)
  - [别名](#aliases)
  - [Vue](#vue)
  - [React](#react)
  - [Svelte](#svelte)
  - [Inertia](#inertia)
  - [URL 处理](#url-processing)
- [使用样式表](#working-with-stylesheets)
- [使用字体](#working-with-fonts)
  - [字体提供商](#font-providers)
  - [本地字体](#local-fonts)
  - [字体选项](#font-options)
- [结合 Blade 与路由使用](#working-with-blade-and-routes)
  - [使用 Vite 处理静态资源](#blade-processing-static-assets)
  - [保存时刷新](#blade-refreshing-on-save)
  - [别名](#blade-aliases)
- [资源预取](#asset-prefetching)
- [自定义基础 URL](#custom-base-urls)
- [环境变量](#environment-variables)
- [在测试中禁用 Vite](#disabling-vite-in-tests)
- [服务端渲染 (SSR)](#ssr)
- [脚本与样式标签属性](#script-and-style-attributes)
  - [内容安全策略 (CSP) Nonce](#content-security-policy-csp-nonce)
  - [子资源完整性 (SRI)](#subresource-integrity-sri)
  - [任意属性](#arbitrary-attributes)
- [高级定制](#advanced-customization)
  - [开发服务器跨域资源共享 (CORS)](#cors)
  - [修正开发服务器 URL](#correcting-dev-server-urls)

<a id="introduction" name="introduction"></a>
## 简介

[Vite](https://vitejs.dev) 是一个现代化的前端构建工具，它提供了极快的开发环境，并能将你的代码打包以用于生产环境。在使用 Laravel 构建应用时，你通常会使用 Vite 将应用的 CSS 和 JavaScript 文件打包为可用于生产环境的资源。

Laravel 通过提供官方插件和 Blade 指令与 Vite 无缝集成，用于加载开发和生产环境的资源。

<a id="installation" name="installation"></a>
## 安装与配置

> [!NOTE]
> 以下文档讨论如何手动安装和配置 Laravel Vite 插件。不过，Laravel 的[入门套件](/php/docs/13.x/starter-kits)已经包含了所有这些脚手架配置，是使用 Laravel 和 Vite 最快的方式。

<a id="installing-node" name="installing-node"></a>
### 安装 Node

在运行 Vite 和 Laravel 插件之前，你必须确保已安装 Node.js (16+) 和 NPM：

```shell
node -v
npm -v
```

你可以使用 [Node 官方网站](https://nodejs.org/en/download/) 提供的简单图形化安装程序轻松安装最新版本的 Node 和 NPM。或者，如果你正在使用 [Laravel Sail](https://laravel.com/docs/13.x/sail)，也可以通过 Sail 调用 Node 和 NPM：

```shell
./vendor/bin/sail node -v
./vendor/bin/sail npm -v
```

<a id="installing-vite-and-laravel-plugin" name="installing-vite-and-laravel-plugin"></a>
### 安装 Vite 与 Laravel 插件

在全新安装的 Laravel 应用根目录中，你会找到一个 `package.json` 文件。默认的 `package.json` 文件已经包含了开始使用 Vite 和 Laravel 插件所需的一切内容。你可以通过 NPM 安装应用的前端依赖：

```shell
npm install
```

<a id="configuring-vite" name="configuring-vite"></a>
### 配置 Vite

Vite 通过项目根目录下的 `vite.config.js` 文件进行配置。你可以根据自身需求自由定制该文件，也可以安装应用所需的任何其他插件，例如 `@vitejs/plugin-react`、`@sveltejs/vite-plugin-svelte` 或 `@vitejs/plugin-vue`。

Laravel Vite 插件要求你为应用指定入口点。这些入口点可以是 JavaScript 或 CSS 文件，也包括 TypeScript、JSX、TSX 和 Sass 等预编译语言。

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel([
            'resources/css/app.css',
            'resources/js/app.js',
        ]),
    ],
});
```

如果你正在构建 SPA（单页应用），包括使用 Inertia 构建的应用，Vite 在不配置 CSS 入口点时效果最佳：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel([
            'resources/css/app.css', // [tl! remove]
            'resources/js/app.js',
        ]),
    ],
});
```

相反，你应该通过 JavaScript 导入你的 CSS。通常，这会在应用的 `resources/js/app.js` 文件中完成：

```js
import './bootstrap';
import '../css/app.css'; // [tl! add]
```

Laravel 插件还支持多个入口点以及诸如 [SSR 入口点](#ssr) 等高级配置选项。

<a id="working-with-a-secure-development-server" name="working-with-a-secure-development-server"></a>
#### 使用安全的开发服务器

如果你的本地开发 Web 服务器通过 HTTPS 提供应用服务，你在连接 Vite 开发服务器时可能会遇到问题。

如果你使用的是 [Laravel Herd](https://herd.laravel.com) 且已为站点启用 HTTPS，或者使用的是 [Laravel Valet](/php/docs/13.x/valet) 且已对应用运行了 [secure 命令](/php/docs/13.x/valet#securing-sites)，Laravel Vite 插件将自动为你检测并使用生成的 TLS 证书。

如果你使用与应用目录名不匹配的主机名启用了 HTTPS，可以在应用的 `vite.config.js` 文件中手动指定该主机名：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            // ...
            detectTls: 'my-app.test', // [tl! add]
        }),
    ],
});
```

当使用其他 Web 服务器时，你应该生成受信任的证书并手动配置 Vite 使用生成的证书：

```js
// ...
import fs from 'fs'; // [tl! add]

const host = 'my-app.test'; // [tl! add]

export default defineConfig({
    // ...
    server: { // [tl! add]
        host, // [tl! add]
        hmr: { host }, // [tl! add]
        https: { // [tl! add]
            key: fs.readFileSync(`/path/to/${host}.key`), // [tl! add]
            cert: fs.readFileSync(`/path/to/${host}.crt`), // [tl! add]
        }, // [tl! add]
    }, // [tl! add]
});
```

如果你无法为你的系统生成受信任的证书，可以安装并配置 [@vitejs/plugin-basic-ssl 插件](https://github.com/vitejs/vite-plugin-basic-ssl)。使用不受信任的证书时，在运行 `npm run dev` 命令后，你需要在浏览器中打开控制台输出的 "Local" 链接并接受 Vite 开发服务器的证书警告。

<a id="configuring-hmr-in-sail-on-wsl2" name="configuring-hmr-in-sail-on-wsl2"></a>
#### 在 WSL2 上的 Sail 中运行开发服务器

当在 Windows Subsystem for Linux 2 (WSL2) 上的 [Laravel Sail](/php/docs/13.x/sail) 中运行 Vite 开发服务器时，你应该在 `vite.config.js` 文件中添加以下配置，以确保浏览器能够与开发服务器通信：

```js
// ...

export default defineConfig({
    // ...
    server: { // [tl! add:start]
        hmr: {
            host: 'localhost',
        },
    }, // [tl! add:end]
});
```

如果在开发服务器运行期间你的文件更改未反映在浏览器中，你可能还需要配置 Vite 的 [server.watch.usePolling 选项](https://vitejs.dev/config/server-options.html#server-watch)。

<a id="loading-your-scripts-and-styles" name="loading-your-scripts-and-styles"></a>
### 加载脚本与样式

配置好 Vite 入口点后，你现在可以在添加到应用根模板 `<head>` 中的 `@vite()` Blade 指令里引用它们：

```blade
<!DOCTYPE html>
<head>
    {{-- ... --}}

    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
```

如果你通过 JavaScript 导入 CSS，则只需包含 JavaScript 入口点：

```blade
<!DOCTYPE html>
<head>
    {{-- ... --}}

    @vite('resources/js/app.js')
</head>
```

`@vite` 指令会自动检测 Vite 开发服务器并注入 Vite 客户端以启用热模块替换（Hot Module Replacement）。在构建模式下，该指令将加载编译并带有版本号的资源，包括任何导入的 CSS。

如果需要，你也可以在调用 `@vite` 指令时指定已编译资源的构建路径：

```blade
<!doctype html>
<head>
    {{-- Given build path is relative to public path. --}}

    @vite('resources/js/app.js', 'vendor/courier/build')
</head>
```

<a id="inline-assets" name="inline-assets"></a>
#### 内联资源

有时可能需要包含资源的原始内容，而不是链接到带版本号的资源 URL。例如，当将 HTML 内容传递给 PDF 生成器时，你可能需要将资源内容直接包含到页面中。你可以使用 `Vite` 门面提供的 `content` 方法输出 Vite 资源的内容：

```blade
@use('Illuminate\Support\Facades\Vite')

<!doctype html>
<head>
    {{-- ... --}}

    <style>
        {!! Vite::content('resources/css/app.css') !!}
    </style>
    <script>
        {!! Vite::content('resources/js/app.js') !!}
    </script>
</head>
```

<a id="running-vite" name="running-vite"></a>
## 运行 Vite

有两种方式可以运行 Vite。你可以通过 `dev` 命令运行开发服务器，这在本地开发时非常有用。开发服务器会自动检测文件更改，并立即将它们反映在所有打开的浏览器窗口中。

或者，运行 `build` 命令会对应用的资源进行版本化和打包，使其准备好部署到生产环境：

```shell
# Run the Vite development server...
npm run dev

# Build and version the assets for production...
npm run build
```

如果你正在 WSL2 上的 [Sail](/php/docs/13.x/sail) 中运行开发服务器，则可能需要一些[额外配置](#configuring-hmr-in-sail-on-wsl2)选项。

<a id="working-with-scripts" name="working-with-scripts"></a>
## 使用 JavaScript

<a id="aliases" name="aliases"></a>
### 别名

默认情况下，Laravel 插件提供了一个常用别名，帮助你快速上手并方便地导入应用资源：

```js
{
    '@' => '/resources/js'
}
```

你可以通过在 `vite.config.js` 配置文件中添加自己的别名来覆盖 `'@'` 别名：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel(['resources/ts/app.tsx']),
    ],
    resolve: {
        alias: {
            '@': '/resources/ts',
        },
    },
});
```

<a id="vue" name="vue"></a>
### Vue

如果你想使用 [Vue](https://vuejs.org/) 框架构建前端，则还需要安装 `@vitejs/plugin-vue` 插件：

```shell
npm install --save-dev @vitejs/plugin-vue
```

然后，你可以在 `vite.config.js` 配置文件中引入该插件。将 Vue 插件与 Laravel 结合使用时，需要一些额外选项：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';
import vue from '@vitejs/plugin-vue';

export default defineConfig({
    plugins: [
        laravel(['resources/js/app.js']),
        vue({
            template: {
                transformAssetUrls: {
                    // The Vue plugin will re-write asset URLs, when referenced
                    // in Single File Components, to point to the Laravel web
                    // server. Setting this to `null` allows the Laravel plugin
                    // to instead re-write asset URLs to point to the Vite
                    // server instead.
                    base: null,

                    // The Vue plugin will parse absolute URLs and treat them
                    // as absolute paths to files on disk. Setting this to
                    // `false` will leave absolute URLs un-touched so they can
                    // reference assets in the public directory as expected.
                    includeAbsolute: false,
                },
            },
        }),
    ],
});
```

> [!NOTE]
> Laravel 的[入门套件](/php/docs/13.x/starter-kits)已经包含了正确的 Laravel、Vue 和 Vite 配置。这些入门套件提供了使用 Laravel、Vue 和 Vite 最快的方式。

<a id="react" name="react"></a>
### React

如果你想使用 [React](https://reactjs.org/) 框架构建前端，则还需要安装 `@vitejs/plugin-react` 插件：

```shell
npm install --save-dev @vitejs/plugin-react
```

然后，你可以在 `vite.config.js` 配置文件中引入该插件：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';
import react from '@vitejs/plugin-react';

export default defineConfig({
    plugins: [
        laravel(['resources/js/app.jsx']),
        react(),
    ],
});
```

你需要确保所有包含 JSX 的文件都具有 `.jsx` 或 `.tsx` 扩展名，并在需要时记得按[上文所示](#configuring-vite)更新入口点。

你还需要在现有的 `@vite` 指令旁添加额外的 `@viteReactRefresh` Blade 指令：

```blade
@viteReactRefresh
@vite('resources/js/app.jsx')
```

必须在 `@vite` 指令之前调用 `@viteReactRefresh` 指令。

> [!NOTE]
> Laravel 的[入门套件](/php/docs/13.x/starter-kits)已经包含了正确的 Laravel、React 和 Vite 配置。这些入门套件提供了使用 Laravel、React 和 Vite 最快的方式。

<a id="svelte" name="svelte"></a>
### Svelte

如果你想使用 [Svelte](https://svelte.dev/) 框架构建前端，则还需要安装 `@sveltejs/vite-plugin-svelte` 插件：

```shell
npm install --save-dev @sveltejs/vite-plugin-svelte
```

然后，你可以在 `vite.config.js` 配置文件中引入该插件：

```js
import { svelte } from '@sveltejs/vite-plugin-svelte';
import laravel from 'laravel-vite-plugin';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [
    laravel({
      input: ['resources/js/app.ts'],
      ssr: 'resources/js/ssr.ts',
      refresh: true,
    }),
    svelte(),
  ],
});
```

> [!NOTE]
> Laravel 的[入门套件](/php/docs/13.x/starter-kits)已经包含了正确的 Laravel、Svelte 和 Vite 配置。这些入门套件提供了使用 Laravel、Svelte 和 Vite 最快的方式。
<a id="inertia" name="inertia"></a>
### Inertia

Laravel Vite 插件提供了一个便捷的 `resolvePageComponent` 函数，用于帮助你解析 Inertia 页面组件。下面是该辅助函数在 Vue 3 中的使用示例；不过，你也可以在 React 或 Svelte 等其他框架中使用该函数：

```js
import { createApp, h } from 'vue';
import { createInertiaApp } from '@inertiajs/vue3';
import { resolvePageComponent } from 'laravel-vite-plugin/inertia-helpers';

createInertiaApp({
  resolve: (name) => resolvePageComponent(`./Pages/${name}.vue`, import.meta.glob('./Pages/**/*.vue')),
  setup({ el, App, props, plugin }) {
    createApp({ render: () => h(App, props) })
      .use(plugin)
      .mount(el)
  },
});
```

如果你在 Inertia 中使用了 Vite 的代码分割功能，我们建议配置[资源预取](#asset-prefetching)。

> [!NOTE]
> Laravel 的[入门套件](/php/docs/13.x/starter-kits)已经包含了合适的 Laravel、Inertia 和 Vite 配置。这些入门套件提供了快速上手 Laravel、Inertia 和 Vite 的最快捷方式。

<a id="url-processing" name="url-processing"></a>
### URL 处理

在使用 Vite 并在应用的 HTML、CSS 或 JS 中引用资源时，有几个注意事项需要了解。首先，如果你使用绝对路径引用资源，Vite 不会将该资源包含在构建产物中；因此，你应确保该资源位于应用的 public 目录中。当使用[专用 CSS 入口点](#configuring-vite)时，应避免使用绝对路径，因为在开发过程中，浏览器会尝试从托管 CSS 的 Vite 开发服务器加载这些路径，而不是从你的 public 目录加载。

当引用相对资源路径时，请记住这些路径是相对于引用它们的文件而言的。任何通过相对路径引用的资源都会由 Vite 进行重写、版本化处理并打包。

请看以下项目结构：

```text
public/
  taylor.png
resources/
  js/
    Pages/
      Welcome.vue
  images/
    abigail.png
```

以下示例演示了 Vite 如何处理相对 URL 和绝对 URL：

```html
<!-- This asset is not handled by Vite and will not be included in the build -->
<img src="/taylor.png">

<!-- This asset will be re-written, versioned, and bundled by Vite -->
<img src="../../images/abigail.png">
```

<a id="working-with-stylesheets" name="working-with-stylesheets"></a>
## 使用样式表

> [!NOTE]
> Laravel 的[入门套件](/php/docs/13.x/starter-kits)已经包含了合适的 Tailwind 和 Vite 配置。或者，如果你想在不使用入门套件的情况下将 Tailwind 与 Laravel 搭配使用，请查阅 [Tailwind 的 Laravel 安装指南](https://tailwindcss.com/docs/guides/laravel)。

所有 Laravel 应用都已经内置了 Tailwind 和一个配置妥当的 `vite.config.js` 文件。因此，你只需要启动 Vite 开发服务器，或者运行 `dev` Composer 命令（该命令会同时启动 Laravel 和 Vite 开发服务器）：

```shell
composer run dev
```

你的应用 CSS 可以放置在 `resources/css/app.css` 文件中。

<a id="working-with-fonts" name="working-with-fonts"></a>
## 使用字体

Laravel Vite 插件可以为你的应用提供经过优化的自托管字体。配置字体后，插件会解析所需的字体文件，将其作为 Vite 资源输出，生成字体 CSS，并写入一份可供 Blade 的 [`@fonts` 指令](/php/docs/13.x/blade#fonts)使用的字体清单。

要配置字体，请从 `laravel-vite-plugin/fonts` 导入一个或多个提供程序辅助函数，并将其添加到 Laravel 插件的 `fonts` 选项中：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';
import { google } from 'laravel-vite-plugin/fonts';

export default defineConfig({
    plugins: [
        laravel({
            input: 'resources/js/app.js',
            fonts: [
                google('Inter', {
                    alias: 'sans',
                    weights: [400, 500, 600, 700],
                    styles: ['normal', 'italic'],
                    subsets: ['latin'],
                    display: 'swap',
                    preload: [
                        { weight: 400 },
                        { weight: 700 },
                    ],
                    fallbacks: ['system-ui', 'sans-serif'],
                }),
            ],
        }),
    ],
});
```

在此示例中，`Inter` 字体将通过 `sans` 别名提供。插件会生成一个 `--font-sans` CSS 变量以及一个用于应用所生成字体栈的 `.font-sans` 工具类。

<a id="font-providers" name="font-providers"></a>
### 字体提供程序

Laravel Vite 插件内置了针对 Google Fonts、Bunny Fonts、Fontsource 以及本地字体的提供程序辅助函数：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';
import { bunny, fontsource, google, local } from 'laravel-vite-plugin/fonts';

export default defineConfig({
    plugins: [
        laravel({
            input: 'resources/js/app.js',
            fonts: [
                google('Inter', { alias: 'sans' }),
                bunny('Figtree', { alias: 'body' }),
                fontsource('JetBrains Mono', { alias: 'mono' }),
                local('Brand Sans', {
                    alias: 'brand',
                    src: 'resources/fonts/brand-sans',
                }),
            ],
        }),
    ],
});
```

`fontsource` 提供程序会从已安装的 Fontsource 包中读取字体。默认情况下，包名会根据字体族推导生成，例如 `@fontsource/jetbrains-mono`。如果你的应用使用了不同的包名，可以通过 `package` 选项进行指定。

<a id="local-fonts" name="local-fonts"></a>
### 本地字体

使用本地字体时，`src` 选项可以指向单个字体文件、一个目录或一个 glob 模式。插件会自动发现受支持的字体文件，并根据文件名推断其字重和样式：

```js
local('Brand Sans', {
    alias: 'brand',
    src: 'resources/fonts/brand-sans/*.woff2',
})
```

如果你需要完全控制可用的字体变体，可以使用 `variants` 选项进行显式定义：

```js
local('Brand Sans', {
    alias: 'brand',
    variants: [
        { src: 'resources/fonts/BrandSans-Regular.woff2', weight: 400 },
        { src: 'resources/fonts/BrandSans-Italic.woff2', weight: 400, style: 'italic' },
        { src: ['resources/fonts/BrandSans-Bold.woff2', 'resources/fonts/BrandSans-Bold.ttf'], weight: 700 },
    ],
})
```

<a id="font-options" name="font-options"></a>
### 字体选项

根据所选提供程序的不同，字体定义可接受多个选项，以便你自定义生成的字体 CSS：

<div class="content-list" markdown="1">

- `alias` 定义供 Blade 的 `@fonts` 指令使用的名称，默认为字体族的 slug 形式。
- `variable` 定义生成的 CSS 变量名，默认为 `--font-{alias}`。
- `weights` 定义应解析的远程或 Fontsource 字体字重，默认为 `[400]`。
- `styles` 定义应解析的远程或 Fontsource 字体样式，默认为 `['normal']`。
- `subsets` 定义应解析的远程或 Fontsource 字体子集，默认为 `['latin']`。
- `display` 定义 `font-display` 的值，默认为 `swap`。
- `preload` 控制应预加载哪些 WOFF2 字体变体。该选项可以是 `true`、`false`，或包含 `{ weight, style }` 选择器的数组。
- `fallbacks` 定义应追加到所生成字体栈中的额外回退字体。
- `optimizedFallbacks` 尝试使用可选的 `fontaine` 包生成经度量调整的回退字体，默认为 `true`。

</div>

优化后的回退字体需要依赖 `fontaine` 包，该包默认并未安装。如果你希望 Laravel 生成经度量调整的回退字体，应将 `fontaine` 作为开发依赖安装：

```shell
npm install --save-dev fontaine
```

如果未安装 `fontaine` 或其无法读取某个字体文件，Laravel 将跳过该字体的优化回退生成，并继续使用通过 `fallbacks` 选项配置的字体。

本地字体通过上述 `src` 或 `variants` 选项进行解析，而不使用 `weights`、`styles` 和 `subsets`。

<a id="working-with-blade-and-routes" name="working-with-blade-and-routes"></a>
## 在 Blade 与路由中使用

<a id="blade-processing-static-assets" name="blade-processing-static-assets"></a>
### 使用 Vite 处理静态资源

当你在 JavaScript 或 CSS 中引用资源时，Vite 会自动对其进行处理和版本化。此外，在构建基于 Blade 的应用时，Vite 还可以处理并版本化仅在 Blade 模板中引用的静态资源。

不过，要实现这一点，你需要在插件的 `assets` 选项中指定这些资源，让 Vite 能够感知到它们。该选项专门用于你希望直接通过 `Vite::asset` 引用的静态文件。如果你希望 Laravel 生成字体 CSS 和预加载链接，请改用 [`fonts` 选项](#working-with-fonts)。

例如，如果你想处理并版本化存储在 `resources/images` 中的所有图片以及存储在 `resources/fonts` 中的所有字体，应在你的 Vite 配置中添加以下内容：

```js
laravel({
    input: 'resources/js/app.js',
    assets: ['resources/images/**', 'resources/fonts/**'],
})
```

现在，在运行 `npm run build` 时，Vite 就会处理这些资源。之后你可以在 Blade 模板中使用 `Vite::asset` 方法来引用这些资源，该方法会返回指定资源的版本化 URL：

```blade
<img src="{{ Vite::asset('resources/images/logo.png') }}">
```

> [!NOTE]
> 在 Laravel Vite 插件第 3 版之前，必须在应用的入口点中使用 `import.meta.glob` 导入静态资源。由于 Vite 8 的变更，插件引入了 `assets` 选项。

<a id="blade-refreshing-on-save" name="blade-refreshing-on-save"></a>
### 保存时自动刷新

当你的应用采用传统的 Blade 服务端渲染构建时，Vite 可以在你修改应用中的视图文件时自动刷新浏览器，从而提升开发工作流体验。要启用此功能，只需将 `refresh` 选项设置为 `true` 即可。

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            // ...
            refresh: true,
        }),
    ],
});
```

当 `refresh` 选项为 `true` 时，在运行 `npm run dev` 期间保存以下目录中的文件会触发浏览器执行整页刷新：

- `app/Livewire/**`
- `app/View/Components/**`
- `lang/**`
- `resources/lang/**`
- `resources/views/**`
- `routes/**`

如果你正在使用 [Ziggy](https://github.com/tighten/ziggy) 在应用前端生成路由链接，监听 `routes/**` 目录会非常有用。

如果这些默认路径无法满足你的需求，你可以指定自己要监听的路径列表：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            // ...
            refresh: ['resources/views/**'],
        }),
    ],
});
```

在底层，Laravel Vite 插件使用了 [vite-plugin-full-reload](https://github.com/ElMassimo/vite-plugin-full-reload) 包，它提供了一些高级配置选项来精细调整此功能的行为。如果你需要这种程度的自定义配置，可以提供一个 `config` 定义：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            // ...
            refresh: [{
                paths: ['path/to/watch/**'],
                config: { delay: 300 }
            }],
        }),
    ],
});
```

<a id="blade-aliases" name="blade-aliases"></a>
### 别名

在 JavaScript 应用中，为经常引用的目录[创建别名](#aliases)是很常见的做法。不过，你也可以通过在 `Illuminate\Support\Facades\Vite` 类上调用 `macro` 方法，来创建供 Blade 使用的别名。通常，“宏”应当定义在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Vite::macro('image', fn (string $asset) => $this->asset("resources/images/{$asset}"));
}
```

宏定义完成后，就可以在模板中调用它。例如，我们可以使用上面定义的 `image` 宏来引用位于 `resources/images/logo.png` 的资源：

```blade
<img src="{{ Vite::image('logo.png') }}" alt="Laravel Logo">
```

<a id="asset-prefetching" name="asset-prefetching"></a>
## 资源预取

当使用 Vite 的代码分割功能构建 SPA 时，每次页面导航都会去获取所需的资源。这种行为可能会导致 UI 渲染延迟。如果这对你所选用的前端框架造成困扰，Laravel 提供了在页面首次加载时提前预取应用 JavaScript 和 CSS 资源的能力。

你可以通过在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用 `Vite::prefetch` 方法，来指示 Laravel 提前预取资源：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Vite;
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
        Vite::prefetch(concurrency: 3);
    }
}
```

在上面的示例中，每次页面加载时将以最多 `3` 个并发下载数来预取资源。你可以根据应用需求修改并发数，或者如果应用需要一次性下载所有资源，也可以指定不限制并发数：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Vite::prefetch();
}
```

默认情况下，预取将在[页面的 _load_ 事件](https://developer.mozilla.org/en-US/docs/Web/API/Window/load_event)触发时开始。如果你想自定义预取开始的时机，可以指定一个让 Vite 监听的事件：

```php
/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Vite::prefetch(event: 'vite:prefetch');
}
```

有了上面的代码，当你在 `window` 对象上手动派发 `vite:prefetch` 事件时，预取就会开始。例如，你可以让预取在页面加载三秒后开始：

```html
<script>
    addEventListener('load', () => setTimeout(() => {
        dispatchEvent(new Event('vite:prefetch'))
    }, 3000))
</script>
```

<a id="custom-base-urls" name="custom-base-urls"></a>
## 自定义基础 URL

如果你的 Vite 编译后的资源被部署到与应用不同的域名下（例如通过 CDN），则必须在应用的 `.env` 文件中指定 `ASSET_URL` 环境变量：

```env
ASSET_URL=https://cdn.example.com
```

配置好资源 URL 后，所有重写的资源 URL 都会加上所配置的值作为前缀：

```text
https://cdn.example.com/build/assets/app.9dce8d17.js
```

请记住，[绝对 URL 不会被 Vite 重写](#url-processing)，因此它们不会加上该前缀。
<a id="environment-variables" name="environment-variables"></a>
## 环境变量

你可以通过在应用的 `.env` 文件中为环境变量添加 `VITE_` 前缀，将其注入到 JavaScript 中：

```env
VITE_SENTRY_DSN_PUBLIC=http://example.com
```

你可以通过 `import.meta.env` 对象访问注入的环境变量：

```js
import.meta.env.VITE_SENTRY_DSN_PUBLIC
```

<a id="disabling-vite-in-tests" name="disabling-vite-in-tests"></a>
## 在测试中禁用 Vite

Laravel 的 Vite 集成会在运行测试时尝试解析你的前端资源，这要求你要么运行 Vite 开发服务器，要么构建你的前端资源。

如果你希望在测试期间模拟（mock）Vite，可以调用 `withoutVite` 方法，该方法适用于任何继承了 Laravel `TestCase` 类的测试：

```php tab=Pest
test('without vite example', function () {
    $this->withoutVite();

    // ...
});
```

```php tab=PHPUnit
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_without_vite_example(): void
    {
        $this->withoutVite();

        // ...
    }
}
```

如果你想为所有测试禁用 Vite，可以在基础 `TestCase` 类的 `setUp` 方法中调用 `withoutVite` 方法：

```php
<?php

namespace Tests;

use Illuminate\Foundation\Testing\TestCase as BaseTestCase;

abstract class TestCase extends BaseTestCase
{
    protected function setUp(): void// [tl! add:start]
    {
        parent::setUp();

        $this->withoutVite();
    }// [tl! add:end]
}
```

<a id="ssr" name="ssr"></a>
## 服务端渲染（SSR）

Laravel Vite 插件让使用 Vite 配置服务端渲染变得轻松无痛。首先，在 `resources/js/ssr.js` 创建一个 SSR 入口文件，并通过向 Laravel 插件传递配置选项来指定该入口文件：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            input: 'resources/js/app.js',
            ssr: 'resources/js/ssr.js',
        }),
    ],
});
```

为确保你不会忘记重新构建 SSR 入口文件，我们建议扩展应用 `package.json` 中的 "build" 脚本来生成 SSR 构建：

```json
"scripts": {
     "dev": "vite",
     "build": "vite build" // [tl! remove]
     "build": "vite build && vite build --ssr" // [tl! add]
}
```

然后，要构建并启动 SSR 服务器，你可以运行以下命令：

```shell
npm run build
node bootstrap/ssr/ssr.js
```

如果你正在使用 [Inertia SSR](https://inertiajs.com/server-side-rendering)，则可以使用 `inertia:start-ssr` Artisan 命令来启动 SSR 服务器：

```shell
php artisan inertia:start-ssr
```

> [!NOTE]
> Laravel 的 [入门套件](/php/docs/13.x/starter-kits) 已经包含了正确的 Laravel、Inertia SSR 和 Vite 配置。这些入门套件提供了最快上手 Laravel、Inertia SSR 和 Vite 的方式。

<a id="script-and-style-attributes" name="script-and-style-attributes"></a>
## Script 和 Style 标签属性

<a id="content-security-policy-csp-nonce" name="content-security-policy-csp-nonce"></a>
### 内容安全策略（CSP）Nonce

如果你想作为 [内容安全策略](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP) 的一部分，在 script 和 style 标签上包含 [nonce 属性](https://developer.mozilla.org/en-US/docs/Web/HTML/Global_attributes/nonce)，可以在自定义 [中间件](/php/docs/13.x/middleware) 中使用 `useCspNonce` 方法生成或指定一个 nonce：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Vite;
use Symfony\Component\HttpFoundation\Response;

class AddContentSecurityPolicyHeaders
{
    /**
     * Handle an incoming request.
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        Vite::useCspNonce();

        return $next($request)->withHeaders([
            'Content-Security-Policy' => "script-src 'nonce-".Vite::cspNonce()."'",
        ]);
    }
}
```

调用 `useCspNonce` 方法后，Laravel 将自动在所有生成的 script 和 style 标签上包含 `nonce` 属性。

如果你需要在其他地方指定 nonce，包括 Laravel [入门套件](/php/docs/13.x/starter-kits) 中自带的 [Ziggy `@route` 指令](https://github.com/tighten/ziggy#using-routes-with-a-content-security-policy)，可以使用 `cspNonce` 方法获取它：

```blade
@routes(nonce: Vite::cspNonce())
```

如果你已经有一个现成的 nonce 并希望指示 Laravel 使用它，可以将该 nonce 传递给 `useCspNonce` 方法：

```php
Vite::useCspNonce($nonce);
```

<a id="subresource-integrity-sri" name="subresource-integrity-sri"></a>
### 子资源完整性（SRI）

如果你的 Vite manifest 文件中包含资源的 `integrity` 哈希值，Laravel 将自动在其生成的任何 script 和 style 标签上添加 `integrity` 属性，以强制执行 [子资源完整性](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)。默认情况下，Vite 不会在 manifest 中包含 `integrity` 哈希值，但你可以通过安装 [vite-plugin-manifest-sri](https://www.npmjs.com/package/vite-plugin-manifest-sri) NPM 插件来启用它：

```shell
npm install --save-dev vite-plugin-manifest-sri
```

然后，你可以在 `vite.config.js` 文件中启用该插件：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';
import manifestSRI from 'vite-plugin-manifest-sri';// [tl! add]

export default defineConfig({
    plugins: [
        laravel({
            // ...
        }),
        manifestSRI(),// [tl! add]
    ],
});
```

如有需要，你还可以自定义用于查找完整性哈希值的 manifest 键名：

```php
use Illuminate\Support\Facades\Vite;

Vite::useIntegrityKey('custom-integrity-key');
```

如果你想完全禁用此自动检测功能，可以向 `useIntegrityKey` 方法传递 `false`：

```php
Vite::useIntegrityKey(false);
```

<a id="arbitrary-attributes" name="arbitrary-attributes"></a>
### 任意属性

如果你需要在 script 和 style 标签上包含额外属性，例如 [data-turbo-track](https://turbo.hotwired.dev/handbook/drive#reloading-when-assets-change) 属性，可以通过 `useScriptTagAttributes` 和 `useStyleTagAttributes` 方法指定它们。通常，这些方法应该在 [服务提供者](/php/docs/13.x/providers) 中调用：

```php
use Illuminate\Support\Facades\Vite;

Vite::useScriptTagAttributes([
    'data-turbo-track' => 'reload', // Specify a value for the attribute...
    'async' => true, // Specify an attribute without a value...
    'integrity' => false, // Exclude an attribute that would otherwise be included...
]);

Vite::useStyleTagAttributes([
    'data-turbo-track' => 'reload',
]);
```

如果你需要按条件添加属性，可以传递一个回调函数，该回调函数将接收资源源路径、资源 URL、manifest chunk 以及整个 manifest：

```php
use Illuminate\Support\Facades\Vite;

Vite::useScriptTagAttributes(fn (string $src, string $url, array|null $chunk, array|null $manifest) => [
    'data-turbo-track' => $src === 'resources/js/app.js' ? 'reload' : false,
]);

Vite::useStyleTagAttributes(fn (string $src, string $url, array|null $chunk, array|null $manifest) => [
    'data-turbo-track' => $chunk && $chunk['isEntry'] ? 'reload' : false,
]);
```

> [!WARNING]
> 当 Vite 开发服务器正在运行时，`$chunk` 和 `$manifest` 参数的值将为 `null`。

<a id="advanced-customization" name="advanced-customization"></a>
## 高级自定义

开箱即用时，Laravel 的 Vite 插件采用了合理的默认约定，能够满足绝大多数应用的需求；不过，有时你可能需要自定义 Vite 的行为。为了支持更多自定义选项，我们提供了以下方法与选项，可用于替代 `@vite` Blade 指令：

```blade
<!doctype html>
<head>
    {{-- ... --}}

    {{
        Vite::useHotFile(storage_path('vite.hot')) // Customize the "hot" file...
            ->useBuildDirectory('bundle') // Customize the build directory...
            ->useManifestFilename('assets.json') // Customize the manifest filename...
            ->withEntryPoints(['resources/js/app.js']) // Specify the entry points...
            ->createAssetPathsUsing(function (string $path, ?bool $secure) { // Customize the backend path generation for built assets...
                return "https://cdn.example.com/{$path}";
            })
    }}
</head>
```

在 `vite.config.js` 文件中，你随后应指定相同的配置：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            hotFile: 'storage/vite.hot', // Customize the "hot" file...
            buildDirectory: 'bundle', // Customize the build directory...
            input: ['resources/js/app.js'], // Specify the entry points...
        }),
    ],
    build: {
      manifest: 'assets.json', // Customize the manifest filename...
    },
});
```

<a id="cors" name="cors"></a>
### 开发服务器跨域资源共享（CORS）

如果你在浏览器中从 Vite 开发服务器获取资源时遇到跨域资源共享（CORS）问题，可能需要授权你的自定义源（origin）访问开发服务器。Vite 结合 Laravel 插件默认无需额外配置即允许以下源：

- `::1`
- `127.0.0.1`
- `localhost`
- `*.test`
- `*.localhost`
- 项目 `.env` 中的 `APP_URL`

为项目允许自定义源的最简单方式，是确保应用的 `APP_URL` 环境变量与你在浏览器中访问的源一致。例如，如果你正在访问 `https://my-app.laravel`，则应相应更新 `.env`：

```env
APP_URL=https://my-app.laravel
```

如果你需要对源进行更细粒度的控制（例如支持多个源），应使用 [Vite 全面且灵活的内置 CORS 服务器配置](https://vite.dev/config/server-options.html#server-cors)。例如，你可以在项目 `vite.config.js` 文件的 `server.cors.origin` 配置项中指定多个源：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            input: 'resources/js/app.js',
            refresh: true,
        }),
    ],
    server: {  // [tl! add]
        cors: {  // [tl! add]
            origin: [  // [tl! add]
                'https://backend.laravel',  // [tl! add]
                'http://admin.laravel:8566',  // [tl! add]
            ],  // [tl! add]
        },  // [tl! add]
    },  // [tl! add]
});
```

你也可以包含正则表达式模式，这在你想允许某个顶级域名下的所有源（例如 `*.laravel`）时非常有用：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';

export default defineConfig({
    plugins: [
        laravel({
            input: 'resources/js/app.js',
            refresh: true,
        }),
    ],
    server: {  // [tl! add]
        cors: {  // [tl! add]
            origin: [ // [tl! add]
                // Supports: SCHEME://DOMAIN.laravel[:PORT] [tl! add]
                /^https?:\/\/.*\.laravel(:\d+)?$/, //[tl! add]
            ], // [tl! add]
        }, // [tl! add]
    }, // [tl! add]
});
```

<a id="correcting-dev-server-urls" name="correcting-dev-server-urls"></a>
### 修正开发服务器 URL

Vite 生态中的一些插件会假设以正斜杠开头的 URL 始终指向 Vite 开发服务器。然而，由于 Laravel 集成的特性，实际情况并非如此。

例如，当 Vite 为你的资源提供服务时，`vite-imagetools` 插件会输出如下 URL：

```html
<img src="/@imagetools/f0b2f404b13f052c604e632f2fb60381bf61a520">
```

`vite-imagetools` 插件期望输出的 URL 会被 Vite 拦截，从而让该插件处理所有以 `/@imagetools` 开头的 URL。如果你使用的插件期望这种行为，就需要手动修正这些 URL。你可以在 `vite.config.js` 文件中使用 `transformOnServe` 选项来完成此操作。

在这个特定示例中，我们将在生成的代码中为所有出现的 `/@imagetools` 前面加上开发服务器 URL：

```js
import { defineConfig } from 'vite';
import laravel from 'laravel-vite-plugin';
import { imagetools } from 'vite-imagetools';

export default defineConfig({
    plugins: [
        laravel({
            // ...
            transformOnServe: (code, devServerUrl) => code.replaceAll('/@imagetools', devServerUrl+'/@imagetools'),
        }),
        imagetools(),
    ],
});
```

现在，当 Vite 提供资源服务时，它将输出指向 Vite 开发服务器的 URL：

```html
- <img src="/@imagetools/f0b2f404b13f052c604e632f2fb60381bf61a520"><!-- [tl! remove] -->
+ <img src="http://[::1]:5173/@imagetools/f0b2f404b13f052c604e632f2fb60381bf61a520"><!-- [tl! add] -->
```
