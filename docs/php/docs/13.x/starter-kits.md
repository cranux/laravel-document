# 入门套件

- [简介](#introduction)
- [使用入门套件创建应用](#creating-an-application)
- [可用的入门套件](#available-starter-kits)
    - [React](#react)
    - [Svelte](#svelte)
    - [Vue](#vue)
    - [Livewire](#livewire)
- [自定义入门套件](#starter-kit-customization)
    - [React](#react-customization)
    - [Svelte](#svelte-customization)
    - [Vue](#vue-customization)
    - [Livewire](#livewire-customization)
- [身份认证](#authentication)
    - [启用和禁用功能](#enabling-and-disabling-features)
    - [自定义用户创建与密码重置](#customizing-actions)
    - [双因素认证](#two-factor-authentication)
    - [限流](#rate-limiting)
- [团队](#teams)
- [WorkOS AuthKit 身份认证](#workos)
    - [配置您的 WorkOS 入门套件](#configuring-your-workos-starter-kit)
- [Inertia SSR](#inertia-ssr)
- [社区维护的入门套件](#community-maintained-starter-kits)
- [常见问题](#faqs)

<a id="introduction" name="introduction"></a>
## 简介

为了让您在构建新的 Laravel 应用时能够快速起步，我们很高兴为您提供[应用入门套件](https://laravel.com/starter-kits)。这些入门套件能让您在构建下一个 Laravel 应用时占得先机，其中包含了注册和认证应用用户所需的路由、控制器和视图。入门套件使用 [Laravel Fortify](/php/docs/13.x/fortify) 来提供身份认证功能。

虽然我们欢迎您使用这些入门套件，但它们并不是必需的。您完全可以只安装一份全新的 Laravel，从零开始构建自己的应用。无论采用哪种方式，我们都相信您能打造出伟大的作品！

<a id="creating-an-application" name="creating-an-application"></a>
## 使用入门套件创建应用

要使用我们的任一入门套件创建新的 Laravel 应用，您首先应该[安装 PHP 和 Laravel CLI](/php/docs/13.x/installation#installing-php)。如果您已经安装了 PHP 和 Composer，则可以直接安装 Laravel CLI：

```shell tab=macOS / Linux
curl -fsSL https://laravel.com/install.sh | sh
```

```powershell tab=Windows PowerShell
powershell -ExecutionPolicy Bypass -c "irm https://laravel.com/install.ps1 | iex"
```

然后，使用 Laravel CLI 创建一个新的 Laravel 应用。CLI 会提示您选择语言以及偏好的入门套件：

```shell
laravel new my-app
```

创建好 Laravel 应用后，您只需通过 NPM 安装其前端依赖，并启动 Laravel 开发服务器即可：

```shell
cd my-app
npm install && npm run build
composer run dev
```

启动 Laravel 开发服务器后，您就可以在浏览器中通过 [http://localhost:8000](http://localhost:8000) 访问您的应用了。

<a id="available-starter-kits" name="available-starter-kits"></a>
## 可用的入门套件

<a id="react" name="react"></a>
### React

我们的 React 入门套件为使用 [Inertia](https://inertiajs.com) 和 React 前端构建 Laravel 应用提供了一个健壮、现代化的起点。

Inertia 允许您使用经典的服务端路由和控制器来构建现代化的单页 React 应用。这让您能够同时享受 React 强大的前端能力、Laravel 令人惊叹的后端开发效率以及闪电般快速的 Vite 编译体验。

React 入门套件使用了 React 19、TypeScript、Tailwind 以及 [shadcn/ui](https://ui.shadcn.com) 组件库。

<a id="svelte" name="svelte"></a>
### Svelte

我们的 Svelte 入门套件为使用 [Inertia](https://inertiajs.com) 和 Svelte 前端构建 Laravel 应用提供了一个健壮、现代化的起点。

Inertia 允许您使用经典的服务端路由和控制器来构建现代化的单页 Svelte 应用。这让您能够同时享受 Svelte 强大的前端能力、Laravel 令人惊叹的后端开发效率以及闪电般快速的 Vite 编译体验。

Svelte 入门套件使用了 Svelte 5、TypeScript、Tailwind 以及 [shadcn-svelte](https://www.shadcn-svelte.com/) 组件库。

<a id="vue" name="vue"></a>
### Vue

我们的 Vue 入门套件为使用 [Inertia](https://inertiajs.com) 和 Vue 前端构建 Laravel 应用提供了一个绝佳的起点。

Inertia 允许您使用经典的服务端路由和控制器来构建现代化的单页 Vue 应用。这让您能够同时享受 Vue 强大的前端能力、Laravel 令人惊叹的后端开发效率以及闪电般快速的 Vite 编译体验。

Vue 入门套件使用了 Vue Composition API、TypeScript、Tailwind 以及 [shadcn-vue](https://www.shadcn-vue.com/) 组件库。

<a id="livewire" name="livewire"></a>
### Livewire

我们的 Livewire 入门套件为使用 [Laravel Livewire](https://livewire.laravel.com) 前端构建 Laravel 应用提供了完美的起点。

Livewire 是一种仅使用 PHP 即可构建动态、响应式前端 UI 的强大方式。对于主要使用 Blade 模板，并希望寻找一种比 React、Svelte 和 Vue 等 JavaScript 驱动的 SPA 框架更简单替代方案的团队来说，它是理想的选择。

Livewire 入门套件使用了 Livewire、Tailwind 以及 [Flux UI](https://fluxui.dev) 组件库。

<a id="starter-kit-customization" name="starter-kit-customization"></a>
## 自定义入门套件

<a id="react-customization" name="react-customization"></a>
### React

我们的 React 入门套件基于 Inertia 3、React 19、Tailwind 4 和 [shadcn/ui](https://ui.shadcn.com) 构建。与我们所有的入门套件一样，所有的后端和前端代码都直接存在于您的应用中，以便进行完全的自定义。

大部分前端代码位于 `resources/js` 目录中。您可以自由修改其中的任何代码，以自定义应用的外观和行为：

```text
resources/js/
├── components/    # Reusable React components
├── hooks/         # React hooks
├── layouts/       # Application layouts
├── lib/           # Utility functions and configuration
├── pages/         # Page components
└── types/         # TypeScript definitions
```

要发布更多 shadcn 组件，请先[找到您想要发布的组件](https://ui.shadcn.com)。然后，使用 `npx` 发布该组件：

```shell
npx shadcn@latest add switch
```

在此示例中，该命令会将 Switch 组件发布到 `resources/js/components/ui/switch.tsx`。组件发布后，您就可以在任何页面中使用它了：

```jsx
import { Switch } from "@/components/ui/switch"

const MyPage = () => {
  return (
    <div>
      <Switch />
    </div>
  );
};

export default MyPage;
```

<a id="react-available-layouts" name="react-available-layouts"></a>
#### 可用布局

React 入门套件包含两种不同的主布局供您选择：“sidebar”（侧边栏）布局和“header”（顶部导航栏）布局。默认使用的是侧边栏布局，但您可以通过修改应用 `resources/js/layouts/app-layout.tsx` 文件顶部导入的布局来切换到顶部导航栏布局：

```js
import AppLayoutTemplate from '@/layouts/app/app-sidebar-layout'; // [tl! remove]
import AppLayoutTemplate from '@/layouts/app/app-header-layout'; // [tl! add]
```

<a id="react-sidebar-variants" name="react-sidebar-variants"></a>
#### 侧边栏变体

侧边栏布局包含三种不同的变体：默认侧边栏变体、“inset”变体和“floating”变体。您可以通过修改 `resources/js/components/app-sidebar.tsx` 组件来选择您最喜欢的变体：

```text
<Sidebar collapsible="icon" variant="sidebar"> [tl! remove]
<Sidebar collapsible="icon" variant="inset"> [tl! add]
```

<a id="react-authentication-page-layout-variants" name="react-authentication-page-layout-variants"></a>
#### 身份认证页面布局变体

React 入门套件中包含的身份认证页面（例如登录页面和注册页面）也提供了三种不同的布局变体：“simple”、“card”和“split”。

要更改您的身份认证布局，请修改应用 `resources/js/layouts/auth-layout.tsx` 文件顶部导入的布局：

```js
import AuthLayoutTemplate from '@/layouts/auth/auth-simple-layout'; // [tl! remove]
import AuthLayoutTemplate from '@/layouts/auth/auth-split-layout'; // [tl! add]
```

<a id="svelte-customization" name="svelte-customization"></a>
### Svelte

我们的 Svelte 入门套件基于 Inertia 3、Svelte 5、Tailwind 和 [shadcn-svelte](https://www.shadcn-svelte.com/) 构建。与我们所有的入门套件一样，所有的后端和前端代码都直接存在于您的应用中，以便进行完全的自定义。

大部分前端代码位于 `resources/js` 目录中。您可以自由修改其中的任何代码，以自定义应用的外观和行为：

```text
resources/js/
├── components/    # Reusable Svelte components
├── layouts/       # Application layouts
├── lib/           # Utility functions and configuration and Svelte rune modules
├── pages/         # Page components
└── types/         # TypeScript definitions
```

要发布更多 shadcn-svelte 组件，请先[找到您想要发布的组件](https://www.shadcn-svelte.com)。然后，使用 `npx` 发布该组件：

```shell
npx shadcn-svelte@latest add switch
```

在此示例中，该命令会将 Switch 组件发布到 `resources/js/components/ui/switch/switch.svelte`。组件发布后，您就可以在任何页面中使用它了：

```svelte
<script lang="ts">
    import { Switch } from '@/components/ui/switch'
</script>

<div>
    <Switch />
</div>
```

<a id="svelte-available-layouts" name="svelte-available-layouts"></a>
#### 可用布局

Svelte 入门套件包含两种不同的主布局供您选择：“sidebar”（侧边栏）布局和“header”（顶部导航栏）布局。默认使用的是侧边栏布局，但您可以通过修改应用 `resources/js/layouts/AppLayout.svelte` 文件顶部导入的布局来切换到顶部导航栏布局：

```js
import AppLayout from '@/layouts/app/AppSidebarLayout.svelte'; // [tl! remove]
import AppLayout from '@/layouts/app/AppHeaderLayout.svelte'; // [tl! add]
```

<a id="svelte-sidebar-variants" name="svelte-sidebar-variants"></a>
#### 侧边栏变体

侧边栏布局包含三种不同的变体：默认侧边栏变体、“inset”变体和“floating”变体。您可以通过修改 `resources/js/components/AppSidebar.svelte` 组件来选择您最喜欢的变体：

```text
<Sidebar collapsible="icon" variant="sidebar"> [tl! remove]
<Sidebar collapsible="icon" variant="inset"> [tl! add]
```

<a id="svelte-authentication-page-layout-variants" name="svelte-authentication-page-layout-variants"></a>
#### 身份认证页面布局变体

Svelte 入门套件中包含的身份认证页面（例如登录页面和注册页面）也提供了三种不同的布局变体：“simple”、“card”和“split”。

要更改您的身份认证布局，请修改应用 `resources/js/layouts/AuthLayout.svelte` 文件顶部导入的布局：

```js
import AuthLayout from '@/layouts/auth/AuthSimpleLayout.svelte'; // [tl! remove]
import AuthLayout from '@/layouts/auth/AuthSplitLayout.svelte'; // [tl! add]
```

<a id="vue-customization" name="vue-customization"></a>
### Vue

我们的 Vue 入门套件基于 Inertia 3、Vue 3 Composition API、Tailwind 和 [shadcn-vue](https://www.shadcn-vue.com/) 构建。与我们所有的入门套件一样，所有的后端和前端代码都直接存在于您的应用中，以便进行完全的自定义。

大部分前端代码位于 `resources/js` 目录中。您可以自由修改其中的任何代码，以自定义应用的外观和行为：

```text
resources/js/
├── components/    # Reusable Vue components
├── composables/   # Vue composables / hooks
├── layouts/       # Application layouts
├── lib/           # Utility functions and configuration
├── pages/         # Page components
└── types/         # TypeScript definitions
```

要发布更多 shadcn-vue 组件，请先[找到您想要发布的组件](https://www.shadcn-vue.com)。然后，使用 `npx` 发布该组件：

```shell
npx shadcn-vue@latest add switch
```

在此示例中，该命令会将 Switch 组件发布到 `resources/js/components/ui/Switch.vue`。组件发布后，您就可以在任何页面中使用它了：

```vue
<script setup lang="ts">
import { Switch } from '@/components/ui/switch'
</script>

<template>
    <div>
        <Switch />
    </div>
</template>
```

<a id="vue-available-layouts" name="vue-available-layouts"></a>
#### 可用布局

Vue 入门套件包含两种不同的主布局供您选择：“sidebar”（侧边栏）布局和“header”（顶部导航栏）布局。默认使用的是侧边栏布局，但您可以通过修改应用 `resources/js/layouts/AppLayout.vue` 文件顶部导入的布局来切换到顶部导航栏布局：

```js
import AppLayout from '@/layouts/app/AppSidebarLayout.vue'; // [tl! remove]
import AppLayout from '@/layouts/app/AppHeaderLayout.vue'; // [tl! add]
```

<a id="vue-sidebar-variants" name="vue-sidebar-variants"></a>
#### 侧边栏变体

侧边栏布局包含三种不同的变体：默认侧边栏变体、“inset”变体和“floating”变体。您可以通过修改 `resources/js/components/AppSidebar.vue` 组件来选择您最喜欢的变体：

```text
<Sidebar collapsible="icon" variant="sidebar"> [tl! remove]
<Sidebar collapsible="icon" variant="inset"> [tl! add]
```
<a id="vue-authentication-page-layout-variants" name="vue-authentication-page-layout-variants"></a>
#### 身份验证页面布局变体

Vue 入门套件中包含的身份验证页面（例如登录页面和注册页面）同样提供三种不同的布局变体："simple"、"card" 和 "split"。

要更改身份验证布局，请修改应用程序 `resources/js/layouts/AuthLayout.vue` 文件顶部导入的布局：

```js
import AuthLayout from '@/layouts/auth/AuthSimpleLayout.vue'; // [tl! remove]
import AuthLayout from '@/layouts/auth/AuthSplitLayout.vue'; // [tl! add]
```

<a id="livewire-customization" name="livewire-customization"></a>
### Livewire

我们的 Livewire 入门套件基于 Livewire 4、Tailwind 和 [Flux UI](https://fluxui.dev/) 构建。与我们所有的入门套件一样，所有的后端和前端代码都位于你的应用程序中，以便进行完全自定义。

大部分前端代码位于 `resources/views` 目录中。你可以自由修改任何代码，以自定义应用程序的外观和行为：

```text
resources/views
├── components            # Reusable components
├── flux                  # Customized Flux components
├── layouts               # Application layouts
├── pages                 # Livewire pages
├── partials              # Reusable Blade partials
├── dashboard.blade.php   # Authenticated user dashboard
├── welcome.blade.php     # Guest user welcome page
```

<a id="livewire-available-layouts" name="livewire-available-layouts"></a>
#### 可用布局

Livewire 入门套件包含两种不同的主要布局供你选择："sidebar"（侧边栏）布局和 "header"（顶部栏）布局。默认为侧边栏布局，但你可以通过修改应用程序 `resources/views/layouts/app.blade.php` 文件中使用的布局来切换到顶部栏布局。此外，你还应为主 Flux 组件添加 `container` 属性：

```blade
<x-layouts::app.header>
    <flux:main container>
        {{ $slot }}
    </flux:main>
</x-layouts::app.header>
```

<a id="livewire-authentication-page-layout-variants" name="livewire-authentication-page-layout-variants"></a>
#### 身份验证页面布局变体

Livewire 入门套件中包含的身份验证页面（例如登录页面和注册页面）同样提供三种不同的布局变体："simple"、"card" 和 "split"。

要更改身份验证布局，请修改应用程序 `resources/views/layouts/auth.blade.php` 文件中使用的布局：

```blade
<x-layouts::auth.split>
    {{ $slot }}
</x-layouts::auth.split>
```

<a id="authentication" name="authentication"></a>
## 身份验证

所有入门套件都使用 [Laravel Fortify](/php/docs/13.x/fortify) 来处理身份验证。Fortify 提供了登录、注册、密码重置、邮箱验证等功能的路由、控制器和逻辑。

Fortify 会根据应用程序 `config/fortify.php` 配置文件中启用的功能，自动注册以下身份验证路由：

<div class="overflow-auto">

| 路由                               | 方法   | 描述                     |
| ---------------------------------- | ------ | ------------------------ |
| `/login`                           | `GET`  | 显示登录表单             |
| `/login`                           | `POST` | 验证用户身份             |
| `/logout`                          | `POST` | 退出登录                 |
| `/register`                        | `GET`  | 显示注册表单             |
| `/register`                        | `POST` | 创建新用户               |
| `/forgot-password`                 | `GET`  | 显示密码重置请求表单     |
| `/forgot-password`                 | `POST` | 发送密码重置链接         |
| `/reset-password/{token}`          | `GET`  | 显示密码重置表单         |
| `/reset-password`                  | `POST` | 更新密码                 |
| `/email/verify`                    | `GET`  | 显示邮箱验证提示         |
| `/email/verify/{id}/{hash}`        | `GET`  | 验证邮箱地址             |
| `/email/verification-notification` | `POST` | 重新发送验证邮件         |
| `/user/confirm-password`           | `GET`  | 显示密码确认表单         |
| `/user/confirm-password`           | `POST` | 确认密码                 |
| `/two-factor-challenge`            | `GET`  | 显示 2FA 质询表单        |
| `/two-factor-challenge`            | `POST` | 验证 2FA 验证码          |

</div>

可以使用 `php artisan route:list` Artisan 命令来显示应用程序中的所有路由。

<a id="enabling-and-disabling-features" name="enabling-and-disabling-features"></a>
### 启用和禁用功能

你可以在应用程序的 `config/fortify.php` 配置文件中控制启用哪些 Fortify 功能：

```php
use Laravel\Fortify\Features;

'features' => [
    Features::registration(),
    Features::resetPasswords(),
    Features::emailVerification(),
    Features::twoFactorAuthentication([
        'confirm' => true,
        'confirmPassword' => true,
    ]),
],
```

要禁用某项功能，请从 `features` 数组中注释掉或移除该功能条目。例如，移除 `Features::registration()` 即可禁用公开注册。

在使用 [React](#react)、[Svelte](#svelte) 或 [Vue](#vue) 入门套件时，你还需要移除前端代码中对已禁用功能路由的所有引用。例如，如果你禁用了邮箱验证，就应该移除 React、Svelte 或 Vue 组件中对 `verification` 路由的导入和引用。这是必需的，因为这些入门套件使用 Wayfinder 进行类型安全路由，它会在构建时生成路由定义。如果你引用了不再存在的路由，应用程序将会构建失败。

<a id="customizing-actions" name="customizing-actions"></a>
### 自定义用户创建与密码重置

当用户注册或重置密码时，Fortify 会调用位于应用程序 `app/Actions/Fortify` 目录中的 Action 类：

<div class="overflow-auto">

| 文件                          | 描述                 |
| ----------------------------- | -------------------- |
| `CreateNewUser.php`           | 验证并创建新用户     |
| `ResetUserPassword.php`       | 验证并更新用户密码   |
| `PasswordValidationRules.php` | 定义密码验证规则     |

</div>

例如，要自定义应用程序的注册逻辑，你应该编辑 `CreateNewUser` Action：

```php
public function create(array $input): User
{
    Validator::make($input, [
        'name' => ['required', 'string', 'max:255'],
        'email' => ['required', 'email', 'max:255', 'unique:users'],
        'phone' => ['required', 'string', 'max:20'], // [tl! add]
        'password' => $this->passwordRules(),
    ])->validate();

    return User::create([
        'name' => $input['name'],
        'email' => $input['email'],
        'phone' => $input['phone'], // [tl! add]
        'password' => Hash::make($input['password']),
    ]);
}
```

<a id="two-factor-authentication" name="two-factor-authentication"></a>
### 双因素身份验证

入门套件内置了双因素身份验证（2FA），允许用户使用任何兼容 TOTP 的身份验证器应用来保护其账户安全。默认情况下，通过应用程序 `config/fortify.php` 配置文件中的 `Features::twoFactorAuthentication()` 启用了 2FA。

`confirm` 选项要求用户在完全启用 2FA 之前先验证一次验证码，而 `confirmPassword` 选项则要求在启用或禁用 2FA 之前进行密码确认。有关更多详细信息，请参阅 [Fortify 双因素身份验证文档](/php/docs/13.x/fortify#two-factor-authentication)。

<a id="rate-limiting" name="rate-limiting"></a>
### 限流

限流可以防止暴力破解和重复登录尝试使你的身份验证端点过载。你可以在应用程序的 `FortifyServiceProvider` 中自定义 Fortify 的限流行为：

```php
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Cache\RateLimiting\Limit;

RateLimiter::for('login', function ($request) {
    return Limit::perMinute(5)->by($request->email.$request->ip());
});
```

<a id="teams" name="teams"></a>
## 团队

React、Svelte、Vue 和 Livewire 入门套件也可以在生成时包含团队支持。启用团队功能后，每个用户都属于一个或多个团队，并拥有一个当前团队。在注册期间，新用户会自动获得一个个人团队。入门套件还包含团队管理页面，用于创建团队、切换团队、邀请成员以及更新团队详细信息。

当路由的作用域限定于当前团队时，URL 中会包含当前团队的 slug。例如，仪表盘路由会变为 `/{current_team}/dashboard`，而团队管理页面则使用诸如 `settings/teams/{team}` 的路由。在使用 `{current_team}` 和 `{team}` 路由参数时，入门套件会自动确保已认证用户属于所请求的团队，然后才允许访问该路由。

为了更方便地生成团队感知的 URL，入门套件会为已认证用户的当前团队注册 URL 默认值。这使得调用诸如 `route('dashboard')` 之类的辅助函数时，能够自动包含当前团队的 slug。当用户登录、注册或切换团队时，入门套件会更新当前团队并刷新这些 URL 默认值，从而确保生成的链接继续使用正确的团队上下文。

在创建或重命名团队时，入门套件还会阻止用户选择可能产生不安全或冲突路由片段的保留名称。例如，不得使用会与 `settings`、`login` 或 `dashboard` 等路由前缀冲突的名称。

<a id="workos" name="workos"></a>
## WorkOS AuthKit 身份验证

默认情况下，React、Svelte、Vue 和 Livewire 入门套件都使用 Laravel 内置的身份验证系统来提供登录、注册、密码重置、邮箱验证等功能。此外，我们还为每个入门套件提供了基于 [WorkOS AuthKit](https://authkit.com) 的变体，提供以下功能：

<div class="content-list" markdown="1">

- 社交身份验证（Google、Microsoft、GitHub 和 Apple）
- 通行密钥（Passkey）身份验证
- 基于邮箱的「Magic Auth」
- SSO 单点登录

</div>

使用 WorkOS 作为你的身份验证提供商[需要拥有一个 WorkOS 账户](https://workos.com)。WorkOS 为月活跃用户不超过 100 万的应用程序提供免费的身份验证服务。

要使用 WorkOS AuthKit 作为应用程序的身份验证提供商，请在通过 `laravel new` 创建基于入门套件的新应用程序时选择 WorkOS 选项。

<a id="configuring-your-workos-starter-kit" name="configuring-your-workos-starter-kit"></a>
### 配置你的 WorkOS 入门套件

使用基于 WorkOS 的入门套件创建新应用程序后，你应该在应用程序的 `.env` 文件中设置 `WORKOS_CLIENT_ID`、`WORKOS_API_KEY` 和 `WORKOS_REDIRECT_URL` 环境变量。这些变量应与 WorkOS 控制台中为你的应用程序提供的值相匹配：

```ini
WORKOS_CLIENT_ID=your-client-id
WORKOS_API_KEY=your-api-key
WORKOS_REDIRECT_URL="${APP_URL}/authenticate"
```

此外，你还应该在 WorkOS 控制台中配置应用程序主页 URL。用户退出登录你的应用程序后，将会被重定向到此 URL。

<a id="configuring-authkit-authentication-methods" name="configuring-authkit-authentication-methods"></a>
#### 配置 AuthKit 身份验证方式

使用基于 WorkOS 的入门套件时，我们建议你在应用程序的 WorkOS AuthKit 配置设置中禁用「Email + Password」身份验证，仅允许用户通过社交身份验证提供商、通行密钥、「Magic Auth」和 SSO 进行身份验证。这样可以让你的应用程序完全避免处理用户密码。

<a id="configuring-authkit-session-timeouts" name="configuring-authkit-session-timeouts"></a>
#### 配置 AuthKit 会话超时

此外，我们建议你将 WorkOS AuthKit 的会话不活动超时时间配置为与你的 Laravel 应用程序所配置的会话超时阈值相匹配，通常为两小时。
<a id="inertia-ssr" name="inertia-ssr"></a>
### Inertia SSR

React、Svelte 和 Vue 入门套件均兼容 Inertia 的[服务端渲染](https://inertiajs.com/server-side-rendering)功能。要为你的应用构建兼容 Inertia SSR 的资源包，请运行 `build:ssr` 命令：

```shell
npm run build:ssr
```

为方便开发，还提供了 `composer dev:ssr` 命令。该命令会在为应用构建兼容 SSR 的资源包后，启动 Laravel 开发服务器和 Inertia SSR 服务器，使你能够使用 Inertia 的服务端渲染引擎在本地测试应用：

```shell
composer dev:ssr
```

<a id="community-maintained-starter-kits" name="community-maintained-starter-kits"></a>
### 社区维护的入门套件

使用 Laravel 安装器创建新的 Laravel 应用时，你可以通过 `--using` 标志传入 Packagist 上任意由社区维护的入门套件：

```shell
laravel new my-app --using=example/starter-kit
```

<a id="creating-starter-kits" name="creating-starter-kits"></a>
#### 创建入门套件

为确保其他人能够使用你的入门套件，你需要将其发布到 [Packagist](https://packagist.org)。你的入门套件应在 `.env.example` 文件中定义所需的环境变量，并将所有必要的安装后命令列在入门套件 `composer.json` 文件的 `post-create-project-cmd` 数组中。

<a id="faqs" name="faqs"></a>
### 常见问题

<a id="faq-upgrade" name="faq-upgrade"></a>
#### 如何升级？

每个入门套件都为你的下一个应用提供了坚实的基础。由于你完全拥有这些代码，你可以按照自己的设想随意调整、定制和构建应用，而无需更新入门套件本身。

<a id="faq-enable-email-verification" name="faq-enable-email-verification"></a>
#### 如何启用邮箱验证？

要添加邮箱验证功能，只需取消 `App/Models/User.php` 模型中 `MustVerifyEmail` 导入语句的注释，并确保该模型实现了 `MustVerifyEmail` 接口：

```php
<?php

namespace App\Models;

use Illuminate\Contracts\Auth\MustVerifyEmail;
// ...

class User extends Authenticatable implements MustVerifyEmail
{
    // ...
}
```

用户注册后会收到一封验证邮件。若要限制用户在邮箱地址验证通过前访问某些路由，请为这些路由添加 `verified` 中间件：

```php
Route::middleware(['auth', 'verified'])->group(function () {
    Route::get('dashboard', function () {
        return Inertia::render('dashboard');
    })->name('dashboard');
});
```

> [!NOTE]
> 使用入门套件的 [WorkOS](#workos) 变体时，无需进行邮箱验证。

<a id="faq-modify-email-template" name="faq-modify-email-template"></a>
#### 如何修改默认邮件模板？

你可能需要自定义默认邮件模板，以更好地契合应用的品牌风格。要修改该模板，你应运行以下命令将邮件视图发布到你的应用中：

```shell
php artisan vendor:publish --tag=laravel-mail
```

这将在 `resources/views/vendor/mail` 目录下生成多个文件。你可以修改其中的任意文件，以及 `resources/views/vendor/mail/themes/default.css` 文件，以更改默认邮件模板的外观和样式。
