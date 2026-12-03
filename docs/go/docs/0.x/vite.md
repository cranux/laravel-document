# 资源打包（Vite）

- [简介](#introduction)
- [运行 Vite](#running-vite)
- [加载脚本和样式](#loading-your-scripts-and-styles)
- [处理静态资源](#processing-static-assets)
    - [在 JavaScript 和 CSS 中](#in-javascript-and-css)
    - [在视图中](#in-views)
- [环境变量](#environment-variables)
- [内容安全策略](#content-security-policy)
    - [子资源完整性](#subresource-integrity)
- [在测试中使用 Vite](#vite-in-tests)

<a id="introduction" name="introduction"></a>
## 简介

[Vite](https://vite.dev) 是一个前端构建工具。浏览器无法直接运行你编写的 TypeScript、JSX 或 Tailwind CSS，因此需要由工具将源文件转换为普通的 JavaScript 和 CSS。在开发过程中，Vite 会实时完成这一转换，并在你保存文件时更新已打开的页面。在生产环境中，Vite 会将你的资源打包成文件名随内容变化而改变的文件，从而确保访客的浏览器永远不会缓存过时的副本。

[新建应用](/go/docs/0.x/installation)已预先为 React、TypeScript、Tailwind CSS 和 [Inertia](/go/docs/0.x/inertia) 配置好了 Vite。你的脚本位于 `resources/js`，样式位于 `resources/css`，而 `vite.config.ts` 用于配置 Laravel 的 Vite 插件。Laravel 会读取 Vite 的构建产物，因此你的视图无需任何修改即可在开发环境和生产环境中加载正确的文件。

<a id="running-vite" name="running-vite"></a>
## 运行 Vite

在开发应用时，运行 `laravel dev`。它会随你的应用一起启动 Vite 开发服务器，同时 Vite 会监听 `resources` 目录，因此你对脚本和样式的修改会立即呈现在浏览器中。当你保存视图或应用因代码更新而重启时，Laravel 也会重新加载页面。要了解更多信息，请查阅安装指南中关于[运行应用](/go/docs/0.x/installation#running-the-application)的章节。如果你希望单独运行 Vite，请运行 `npm run dev:vite`。

在部署之前，为生产环境构建你的资源：

```shell
npm run build
```

Vite 会将构建产物写入 `public/build`。构建产物中包含一个清单，用于将每个源文件（例如 `resources/js/app.tsx`）映射到其带版本号的副本；当你的视图加载资源时，Laravel 会读取该清单。在非[调试模式](/go/docs/0.x/errors#debug-mode)下，Laravel 只会读取一次该清单，因此重新构建后请重启你的应用。

<a id="loading-your-scripts-and-styles" name="loading-your-scripts-and-styles"></a>
## 加载脚本和样式

Vite 从入口点开始构建你的资源，入口点是页面直接加载的文件。每个入口点会导入其余的脚本和样式。新建应用包含两个入口点，列在 `vite.config.ts` 中插件的 `input` 选项里：

```ts
laravel({
    input: ['resources/css/app.css', 'resources/js/app.tsx'],
}),
```

要在页面上加载入口点，请在布局的 `<head>` 中调用 `vite`。当开发服务器运行时，`vite` 会输出指向该服务器的 `<script>` 和 `<link>` 标签。否则，这些标签将指向你的构建产物，并包含每个脚本所导入的 CSS：

```html
<!-- resources/views/layout.html -->

<!DOCTYPE html>
<html lang="en">
    <head>
        {{head}}
        {{viteReactRefresh}}
        {{vite "resources/css/app.css" "resources/js/app.tsx"}}
    </head>
    <body>
        {{block "content" .}}{{end}}
    </body>
</html>
```

`viteReactRefresh` 用于开启 React Fast Refresh，它可以在不丢失组件状态的情况下原地更新组件。它仅在开发服务器运行时输出脚本，且必须位于 `vite` 之前。如果你不使用 React，可以将其省略。如果你的应用使用 Inertia，其[根视图](/go/docs/0.x/inertia#the-root-view)也会使用这相同的两个辅助函数来加载脚本。

> [!NOTE]
> 在你运行 `npm run build` 或启动开发服务器之前，`vite` 会输出一条 HTML 注释来代替这些标签，并记录一条警告。如果页面显示时没有任何样式，请检查是否尚未构建资源。

<a id="processing-static-assets" name="processing-static-assets"></a>
## 处理静态资源

你的图片和字体也会不时发生变化，而带版本号的文件名可以让浏览器永久缓存每个版本。Vite 会为脚本、样式或视图中通过 Vite 引用的每个文件添加版本号。你在 `public` 目录中通过绝对路径链接的文件（例如 `/favicon.ico`）会跳过 Vite，由 Laravel 按原样提供服务。

<a id="in-javascript-and-css" name="in-javascript-and-css"></a>
### 在 JavaScript 和 CSS 中

当你在脚本中导入图片，或在 CSS 中通过相对路径引用图片时，Vite 会在构建产物中生成一个带版本号的副本。例如，页面组件可能会从 `resources/images` 导入 Laravel logo：

```tsx
import laravel from '../../images/laravel.svg';

export default function Welcome() {
    return <img src={laravel} alt="Laravel" />;
}
```

相对路径从包含它的文件所在位置开始计算，因此 `resources/js/pages` 中文件里的 `../../images` 指向 `resources/images`。

<a id="in-views" name="in-views"></a>
### 在视图中

你的视图也可能需要带版本号的文件，例如布局中的 logo。视图无法像脚本那样直接导入文件，因此请通过插件的 `assets` 选项告诉 Vite 视图使用了哪些文件：

```ts
laravel({
    input: ['resources/css/app.css', 'resources/js/app.tsx'],
    assets: ['resources/images/**', 'resources/fonts/**'],
}),
```

下一次运行 `npm run build` 时就会为这些文件生成版本号。在视图中，只需传入文件在应用中的路径，`viteAsset` 就会返回该文件的 URL：

```html
<img src="{{viteAsset "resources/images/logo.png"}}" alt="Acme">
```

当开发服务器运行时，`viteAsset` 会返回该文件在服务器上的 URL。如果构建产物中没有该文件（例如未包含在 `assets` 中的文件，或你在上次构建之后新添加的文件），渲染将会失败并报错，错误中会指出该文件名。`viteAsset` 不依赖请求，因此它也适用于[邮件视图](/go/docs/0.x/mail#mail-views)以及由任务渲染的视图。

<a id="environment-variables" name="environment-variables"></a>
## 环境变量

你的脚本有时需要来自环境的配置项，例如错误追踪工具的公钥。Vite 也会读取你的 `.env` 文件，并将名称以 `VITE_` 开头的变量传递给你的脚本：

```ini
VITE_SENTRY_DSN=https://4f2a9c1b@o1.ingest.sentry.io/7
```

你的脚本通过 `import.meta.env` 读取每个变量：

```ts
const dsn = import.meta.env.VITE_SENTRY_DSN;
```

> [!WARNING]
> 每个 `VITE_` 变量最终都会出现在浏览器下载的 JavaScript 中，因此切勿在其中存放任何密钥。

<a id="content-security-policy" name="content-security-policy"></a>
## 内容安全策略

[内容安全策略](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP)（Content Security Policy）用于告知浏览器页面可以运行哪些脚本。例如，如果攻击者在评论或个人资料中植入了一个 `<script>` 标签，浏览器会拒绝执行它。严格的策略仅允许带有响应 nonce（每次请求都会变化的随机值）的标签。

要为每个请求分配一个 nonce，请编写一个中间件，使用 `crypto/rand` 中的 `rand.Text` 生成 nonce，将其传递给 `vite.WithCSPNonce`，并在响应的 `Content-Security-Policy` 标头中允许相同的 nonce：

```go
package security

import (
	"crypto/rand"

	"go.laravel.com/vite"
	"go.laravel.com/web"
)

// ContentSecurityPolicy lets each page run only the scripts that carry
// the request's nonce.
type ContentSecurityPolicy struct{}

func (ContentSecurityPolicy) Handle(r *web.Request, next web.Next) *web.Response {
	nonce := rand.Text()

	res := next(r.WithContext(vite.WithCSPNonce(r.Context(), nonce)))

	return res.WithHeader(
		"Content-Security-Policy",
		"script-src 'nonce-"+nonce+"' 'strict-dynamic'; object-src 'none'; base-uri 'none'",
	)
}
```

然后，在 `bootstrap/app.go` 的 `Middleware` 选项中，将 `security.ContentSecurityPolicy` 添加到你的[全局中间件](/go/docs/0.x/middleware#global-middleware)中：

```go
Middleware: func(m *laravel.Middleware, cfg *config.Config) {
	m.Global.Append(security.ContentSecurityPolicy{})
},
```

此时 `vite` 和 `viteReactRefresh` 输出的标签都会带有该 nonce，例如 `<script type="module" src="/build/assets/app-4f2a.js" nonce="...">`，因此你的页面和 Inertia 根视图都能继续正常加载脚本。配合 `'strict-dynamic'`，浏览器还会运行由入口点导入的其他脚本。

你在视图中编写的脚本同样需要这个 nonce，例如布局中用于在页面绘制前应用访客深色主题的脚本。`cspNonce` 可以在任何视图中返回当前请求的 nonce：

```html
<script nonce="{{cspNonce}}">
    document.documentElement.classList.toggle('dark', localStorage.theme === 'dark');
</script>
```

在处理器或中间件中，`vite.CSPNonce(r)` 会返回相同的 nonce。

<a id="subresource-integrity" name="subresource-integrity"></a>
### 子资源完整性

[子资源完整性](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)（Subresource Integrity）让浏览器验证其加载的每个脚本和样式表是否确实是你构建时生成的文件。如果有人在服务器上或在传输到浏览器的途中篡改了文件副本，浏览器就会拒绝执行它。Vite 的清单默认不包含浏览器用于校验的哈希值，但 `vite-plugin-manifest-sri` 插件可以添加它们。安装该插件：

```shell
npm install --save-dev vite-plugin-manifest-sri
```

然后将该插件添加到 `vite.config.ts`：

```ts
import manifestSRI from 'vite-plugin-manifest-sri';

export default defineConfig({
    plugins: [
        laravel({
            // ...
        }),
        manifestSRI(),
    ],
});
```

在下一次运行 `npm run build` 之后，`vite` 输出的每个标签都会带有对应文件的 `integrity` 属性，例如 `<script type="module" src="/build/assets/app-4f2a.js" integrity="sha384-...">`。当开发服务器运行时，这些标签不会带有 `integrity` 属性，因为服务器上的文件会随你的保存而不断变化。

<a id="vite-in-tests" name="vite-in-tests"></a>
## 在测试中使用 Vite

你的测试不需要提前构建资源。在没有构建产物的情况下，`vite` 会输出 HTML 注释，而 `viteAsset` 会返回空 URL，因此你的页面仍可正常渲染，你的断言也仍能看到页面内容。发生这种情况时，这两个辅助函数都会记录一条警告。

如果你已经构建了资源，这两个辅助函数的行为将与生产环境一致。因此，当页面中的 `viteAsset` 路径不在构建产物中时，页面在测试中同样会渲染失败，这能在访客看到破损图片之前捕获路径中的拼写错误。
