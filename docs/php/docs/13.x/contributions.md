# 贡献指南

- [错误报告](#bug-reports)
- [支持问题](#support-questions)
- [选择哪个分支？](#which-branch)
- [已编译的资源](#compiled-assets)
- [AI 生成的贡献](#ai-generated-contributions)
- [安全漏洞](#security-vulnerabilities)
- [代码风格](#coding-style)
    - [PHPDoc](#phpdoc)
    - [StyleCI](#styleci)
- [行为准则](#code-of-conduct)

<a id="bug-reports" name="bug-reports"></a>
## 错误报告

为了促进积极协作，Laravel 强烈鼓励提交用于解决问题的 Pull Request，而不是提交 GitHub Issue。我们的大多数官方扩展包都已禁用 GitHub Issue。

如果你发现了问题，请创建一个用于解决该问题的 Pull Request。你的 Pull Request 应当包含标题，以及对问题及其解决方案的清晰描述。你还应当尽可能提供更多相关信息，并附上一个用于演示该问题的代码示例。Pull Request 的目标是让你自己以及其他人能够轻松理解问题并验证修复效果。

如果你不知道如何修复该问题，可以向编程代理（coding agent）描述该问题，并借助它尝试提交一个 Pull Request。

只有在标记为“ready for review”（非“draft”草稿状态）且新功能的所有测试均通过时，Pull Request 才会被审查。长期处于“draft”状态且不活跃的 Pull Request 将在几天后被关闭。

Laravel 源代码托管在 GitHub 上，每个 Laravel 项目都有各自的仓库：

<div class="content-list" markdown="1">

- [Laravel AI SDK](https://github.com/laravel/ai)
- [Laravel 应用程序](https://github.com/laravel/laravel)
- [Laravel Art](https://github.com/laravel/art)
- [Laravel Boost](https://github.com/laravel/boost)
- [Laravel 文档](https://github.com/laravel/docs)
- [Laravel Dusk](https://github.com/laravel/dusk)
- [Laravel Cashier Stripe](https://github.com/laravel/cashier)
- [Laravel Cashier Paddle](https://github.com/laravel/cashier-paddle)
- [Laravel Echo](https://github.com/laravel/echo)
- [Laravel Envoy](https://github.com/laravel/envoy)
- [Laravel Folio](https://github.com/laravel/folio)
- [Laravel 框架](https://github.com/laravel/framework)
- [Laravel Horizon](https://github.com/laravel/horizon)
- [Laravel Passport](https://github.com/laravel/passport)
- [Laravel Pennant](https://github.com/laravel/pennant)
- [Laravel Pint](https://github.com/laravel/pint)
- [Laravel Prompts](https://github.com/laravel/prompts)
- [Laravel Reverb](https://github.com/laravel/reverb)
- [Laravel Sail](https://github.com/laravel/sail)
- [Laravel Sanctum](https://github.com/laravel/sanctum)
- [Laravel Scout](https://github.com/laravel/scout)
- [Laravel Socialite](https://github.com/laravel/socialite)
- [Laravel Telescope](https://github.com/laravel/telescope)
- [Laravel 入门套件（Maestro）](https://github.com/laravel/maestro)

</div>

<a id="support-questions" name="support-questions"></a>
## 支持问题

Laravel 的 GitHub Issue 跟踪器并不用于提供 Laravel 帮助或支持。请改用以下渠道之一：

<div class="content-list" markdown="1">

- [GitHub Discussions](https://github.com/laravel/framework/discussions)
- [Laracasts 论坛](https://laracasts.com/discuss)
- [Laravel.io 论坛](https://laravel.io/forum)
- [StackOverflow](https://stackoverflow.com/questions/tagged/laravel)
- [Larachat](https://larachat.co)
- [IRC](https://web.libera.chat/?nick=artisan&channels=#laravel)

</div>

<a id="which-branch" name="which-branch"></a>
## 选择哪个分支？

**所有**错误修复都应提交到支持错误修复的最新版本（目前为 `13.x`）。**绝对不要**将错误修复提交到 `master` 分支，除非它们修复的是仅存在于即将发布版本中的功能。

与当前版本**完全向后兼容**的**次要**功能可以提交到最新的稳定分支（目前为 `13.x`）。

**重大**新功能或包含破坏性变更（breaking changes）的功能应始终提交到 `master` 分支，该分支包含即将发布的版本。

<a id="compiled-assets" name="compiled-assets"></a>
## 已编译的资源

如果你提交的更改会影响已编译的文件（例如 `laravel/laravel` 仓库中 `resources/css` 或 `resources/js` 目录下的大多数文件），请不要提交已编译的文件。由于这些文件体积较大，维护者实际上无法对其进行审查，这可能会被利用来向 Laravel 注入恶意代码。为了预防此类风险，所有已编译的文件都将由 Laravel 维护者生成并提交。

<a id="ai-generated-contributions" name="ai-generated-contributions"></a>
## AI 生成的贡献

我们感谢向 Laravel 提交的每一个 Pull Request。然而，我们无法接受未经人工深入审查和仔细考量、主要由 AI 生成的实质性贡献。

如果你选择使用 AI 工具来协助为框架做出的大型或复杂贡献，在提交之前，**必须**由你本人对生成的代码进行彻底审查、测试并充分理解。

Pull Request 描述**必须**完全由贡献者本人撰写。使用 AI 生成描述的 Pull Request 将被关闭。

**绝不容忍批量提交完全由 AI 生成的 Issue 或 Pull Request。** 此类 Pull Request 将不经审查直接关闭，且提交该内容的用户可能会被仓库封禁。

我们鼓励贡献者熟悉现有代码库、积极参与社区交流，并提交能够体现自身对所解决问题之理解与审慎思考的 Pull Request。

<a id="security-vulnerabilities" name="security-vulnerabilities"></a>
## 安全漏洞

如果你在 Laravel 中发现了安全漏洞，请发送电子邮件至我们的安全团队：<a href="mailto:security@laravel.com">security@laravel.com</a>。所有安全漏洞都将得到及时处理。

<a id="coding-style" name="coding-style"></a>
## 代码风格

Laravel 遵循 [PSR-2](https://github.com/php-fig/fig-standards/blob/master/accepted/PSR-2-coding-style-guide.md) 编码规范和 [PSR-4](https://github.com/php-fig/fig-standards/blob/master/accepted/PSR-4-autoloader.md) 自动加载规范。

<a id="phpdoc" name="phpdoc"></a>
### PHPDoc

下面是一个符合 Laravel 规范的文档注释块示例。请注意，`@param` 属性后面依次是两个空格、参数类型、再两个空格，最后是变量名：

```php
/**
 * Register a binding with the container.
 *
 * @param  string|array  $abstract
 * @param  \Closure|string|null  $concrete
 * @param  bool  $shared
 * @return void
 *
 * @throws \Exception
 */
public function bind($abstract, $concrete = null, $shared = false)
{
    // ...
}
```

当由于使用了原生类型而使 `@param` 或 `@return` 属性显得多余时，可以将其移除：

```php
/**
 * Execute the job.
 * [tl! remove]
 * @return void [tl! remove]
 */
public function handle(AudioProcessor $processor): void
{
    // ...
}
```

不过，当原生类型为泛型时，请通过使用 `@param` 或 `@return` 属性来指定泛型类型：

```php
/**
 * Get the attachments for the message.
 * [tl! add]
 * @return array<int, \Illuminate\Mail\Mailables\Attachment> [tl! add]
 */
public function attachments(): array
{
    return [
        Attachment::fromStorage('/path/to/file'),
    ];
}
```

<a id="styleci" name="styleci"></a>
### StyleCI

如果你的代码风格不够完美，也不用担心！在 Pull Request 合并后，[StyleCI](https://styleci.io/) 会自动将任何代码风格修复合并到 Laravel 仓库中。这使我们能够专注于贡献的内容本身，而不必在代码风格上耗费精力。

<a id="code-of-conduct" name="code-of-conduct"></a>
## 行为准则

Laravel 行为准则衍生自 Ruby 行为准则。任何违反该行为准则的情况都可以向 Taylor Otwell（taylor@laravel.com）举报：

<div class="content-list" markdown="1">

- 参与者应当包容不同的观点。
- 参与者必须确保自己的言行不包含人身攻击或贬损性的个人评价。
- 在理解他人的言行时，参与者应始终假定对方抱有善意。
- 绝不容忍任何在合理范围内可被视为骚扰的行为。

</div>
