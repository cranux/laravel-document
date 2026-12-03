# 配置

- [简介](#introduction)
- [环境配置](#environment-configuration)
    - [环境变量类型](#environment-variable-types)
    - [获取环境配置](#retrieving-environment-configuration)
    - [确定当前环境](#determining-the-current-environment)
    - [加密环境文件](#encrypting-environment-files)
- [访问配置值](#accessing-configuration-values)
- [配置缓存](#configuration-caching)
- [配置发布](#configuration-publishing)
- [调试模式](#debug-mode)
- [维护模式](#maintenance-mode)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 框架的所有配置文件都存储在 `config` 目录中。每个配置项都有详细的文档说明，欢迎浏览这些文件并熟悉可用的配置选项。

这些配置文件允许你配置数据库连接信息、邮件服务器信息，以及应用程序 URL 和加密密钥等其他核心配置值。

<a id="the-about-command" name="the-about-command"></a>
#### `about` 命令

Laravel 可以通过 `about` Artisan 命令显示应用程序的配置、驱动和环境概览。

```shell
php artisan about
```

如果你只对应用程序概览输出中的特定部分感兴趣，可以使用 `--only` 选项过滤该部分内容：

```shell
php artisan about --only=environment
```

或者，要详细查看某个特定配置文件的值，可以使用 `config:show` Artisan 命令：

```shell
php artisan config:show database
```

<a id="environment-configuration" name="environment-configuration"></a>
## 环境配置

根据应用程序运行的环境使用不同的配置值通常会很有帮助。例如，你可能希望在本地使用与生产服务器不同的缓存驱动。

为了让这一切变得轻松，Laravel 使用了 [DotEnv](https://github.com/vlucas/phpdotenv) PHP 库。在全新安装的 Laravel 项目中，应用程序的根目录会包含一个 `.env.example` 文件，其中定义了许多常用的环境变量。在 Laravel 安装过程中，该文件会自动复制为 `.env`。

Laravel 的默认 `.env` 文件包含一些常见配置值，这些值可能会根据应用程序是在本地运行还是在生产 Web 服务器上运行而有所不同。随后，`config` 目录中的配置文件会使用 Laravel 的 `env` 函数读取这些值。

如果你正在进行团队开发，可能希望继续在应用程序中包含并更新 `.env.example` 文件。通过在示例配置文件中放置占位符值，团队中的其他开发人员可以清楚地看到运行应用程序需要哪些环境变量。

> [!NOTE]
> `.env` 文件中的任何变量都可以被外部环境变量覆盖，例如服务器级或系统级环境变量。

<a id="environment-file-security" name="environment-file-security"></a>
#### 环境文件安全性

你的 `.env` 文件不应提交到应用程序的源代码控制中，因为使用该应用程序的每个开发人员或服务器都可能需要不同的环境配置。此外，一旦入侵者获得了源代码控制仓库的访问权限，这将会带来安全风险，因为所有敏感凭据都会被暴露。

不过，你可以使用 Laravel 内置的[环境加密](#encrypting-environment-files)功能来加密环境文件。加密后的环境文件可以安全地放入源代码控制中。

<a id="additional-environment-files" name="additional-environment-files"></a>
#### 额外的环境文件

在加载应用程序的环境变量之前，Laravel 会先判断是否已在外部提供了 `APP_ENV` 环境变量，或者是否指定了 `--env` CLI 参数。如果是，Laravel 将尝试加载对应的 `.env.[APP_ENV]` 文件（如果存在）。如果该文件不存在，则会加载默认的 `.env` 文件。

<a id="environment-variable-types" name="environment-variable-types"></a>
### 环境变量类型

`.env` 文件中的所有变量通常都会被解析为字符串，因此创建了一些保留值，以便你通过 `env()` 函数返回更多类型的值：

<div class="overflow-auto">

| `.env` 值 | `env()` 值 |
| ------------ | ------------- |
| true         | (bool) true   |
| (true)       | (bool) true   |
| false        | (bool) false  |
| (false)      | (bool) false  |
| empty        | (string) ''   |
| (empty)      | (string) ''   |
| null         | (null) null   |
| (null)       | (null) null   |

</div>

如果你需要定义一个值中包含空格的环境变量，可以通过将值用双引号括起来实现：

```ini
APP_NAME="My Application"
```

<a id="retrieving-environment-configuration" name="retrieving-environment-configuration"></a>
### 获取环境配置

当应用程序收到请求时，`.env` 文件中列出的所有变量都会被加载到 PHP 的 `$_ENV` 超全局变量中。不过，你可以在配置文件中使用 `env` 函数来获取这些变量的值。事实上，如果你查看 Laravel 的配置文件，会发现许多选项已经在使用这个函数了：

```php
'debug' => (bool) env('APP_DEBUG', false),
```

传递给 `env` 函数的第二个值是“默认值”。如果给定键没有对应的环境变量，将返回该默认值。

<a id="determining-the-current-environment" name="determining-the-current-environment"></a>
### 确定当前环境

当前应用程序环境是通过 `.env` 文件中的 `APP_ENV` 变量来确定的。你可以通过 `App` [门面](/php/docs/13.x/facades)上的 `environment` 方法访问该值：

```php
use Illuminate\Support\Facades\App;

$environment = App::environment();
```

你也可以向 `environment` 方法传递参数，以判断当前环境是否匹配给定值。如果环境匹配任意给定的值，该方法将返回 `true`：

```php
if (App::environment('local')) {
    // The environment is local
}

if (App::environment(['local', 'staging'])) {
    // The environment is either local OR staging...
}
```

> [!NOTE]
> 当前应用程序的环境检测可以通过定义服务器级的 `APP_ENV` 环境变量来覆盖。

<a id="encrypting-environment-files" name="encrypting-environment-files"></a>
### 加密环境文件

未加密的环境文件绝不应存储在源代码控制中。不过，Laravel 允许你加密环境文件，使其可以安全地随应用程序其余部分一起添加到源代码控制中。

<a id="encryption" name="encryption"></a>
#### 加密

要加密环境文件，可以使用 `env:encrypt` 命令：

```shell
php artisan env:encrypt
```

运行 `env:encrypt` 命令会加密你的 `.env` 文件，并将加密内容放入 `.env.encrypted` 文件中。解密密钥会显示在命令输出中，应妥善保存在安全的密码管理器中。如果你想提供自己的加密密钥，可以在调用命令时使用 `--key` 选项：

```shell
php artisan env:encrypt --key=3UVsEgGVK36XN82KKeyLFMhvosbZN1aF
```

> [!NOTE]
> 所提供密钥的长度应与所使用加密算法要求的密钥长度一致。默认情况下，Laravel 将使用 `AES-256-CBC` 加密算法，该算法需要 32 个字符的密钥。你可以通过在调用命令时传递 `--cipher` 选项，自由使用 Laravel [加密器](/php/docs/13.x/encryption)支持的任何加密算法。

如果你的应用程序有多个环境文件，例如 `.env` 和 `.env.staging`，你可以通过 `--env` 选项提供环境名称来指定要加密的环境文件：

```shell
php artisan env:encrypt --env=staging
```

<a id="readable-variable-names" name="readable-variable-names"></a>
#### 可读变量名

在加密环境文件时，可以使用 `--readable` 选项在加密变量值的同时保留可见的变量名：

```shell
php artisan env:encrypt --readable
```

这将生成具有以下格式的加密文件：

```ini
APP_NAME=eyJpdiI6...
APP_ENV=eyJpdiI6...
APP_KEY=eyJpdiI6...
APP_DEBUG=eyJpdiI6...
APP_URL=eyJpdiI6...
```

使用可读格式可以让你在不暴露敏感数据的情况下查看存在哪些环境变量。它还能让审查 Pull Request 变得更加容易，因为你无需解密文件即可看到哪些变量被添加、删除或重命名。

在解密环境文件时，Laravel 会自动检测使用了哪种格式，因此不需要为 `env:decrypt` 命令提供额外选项。

> [!NOTE]
> 使用 `--readable` 选项时，原始环境文件中的注释和空行不会包含在加密输出中。

<a id="updating-readable-environment-files" name="updating-readable-environment-files"></a>
#### 更新可读环境文件

在更新可读的加密环境文件时，Laravel 会保留未更改的值，并移除源环境文件中不再存在的变量：

```shell
php artisan env:encrypt --readable --key=3UVsEgGVK36XN82KKeyLFMhvosbZN1aF
```

如果加密文件不存在，将会创建它。更新现有文件时，请提供创建该文件时使用的相同加密密钥和加密算法。如果无法解密该文件，命令将会失败而不会覆盖它。

要重新加密所有值，请使用 `--force` 选项。这允许你更改加密密钥或替换无效的加密文件：

```shell
php artisan env:encrypt --readable --force --key=3UVsEgGVK36XN82KKeyLFMhvosbZN1aF
```

<a id="decryption" name="decryption"></a>
#### 解密

要解密环境文件，可以使用 `env:decrypt` 命令。此命令需要一个解密密钥，Laravel 将从 `LARAVEL_ENV_ENCRYPTION_KEY` 环境变量中获取该密钥：

```shell
php artisan env:decrypt
```

或者，也可以通过 `--key` 选项直接向命令提供密钥：

```shell
php artisan env:decrypt --key=3UVsEgGVK36XN82KKeyLFMhvosbZN1aF
```

当调用 `env:decrypt` 命令时，Laravel 将解密 `.env.encrypted` 文件的内容，并将解密后的内容放入 `.env` 文件中。

可以向 `env:decrypt` 命令提供 `--cipher` 选项，以使用自定义的加密算法：

```shell
php artisan env:decrypt --key=qUWuNRdfuImXcKxZ --cipher=AES-128-CBC
```

如果你的应用程序有多个环境文件，例如 `.env` 和 `.env.staging`，你可以通过 `--env` 选项提供环境名称来指定要解密的环境文件：

```shell
php artisan env:decrypt --env=staging
```

为了覆盖现有的环境文件，可以向 `env:decrypt` 命令提供 `--force` 选项：

```shell
php artisan env:decrypt --force
```

<a id="accessing-configuration-values" name="accessing-configuration-values"></a>
## 访问配置值

你可以在应用程序的任何位置使用 `Config` 门面或全局 `config` 函数轻松访问配置值。配置值可以使用“点号”语法进行访问，其中包括你希望访问的文件名和选项名。还可以指定一个默认值，如果配置项不存在，将返回该默认值：

```php
use Illuminate\Support\Facades\Config;

$value = Config::get('app.timezone');

$value = config('app.timezone');

// Retrieve a default value if the configuration value does not exist...
$value = config('app.timezone', 'Asia/Seoul');
```

要在运行时设置配置值，可以调用 `Config` 门面的 `set` 方法，或向 `config` 函数传递一个数组：

```php
Config::set('app.timezone', 'America/Chicago');

config(['app.timezone' => 'America/Chicago']);
```

为了辅助静态分析，`Config` 门面还提供了带类型的配置获取方法。如果获取到的配置值与预期类型不匹配，将会抛出异常：

```php
Config::string('config-key');
Config::integer('config-key');
Config::float('config-key');
Config::boolean('config-key');
Config::array('config-key');
Config::collection('config-key');
```
<a id="configuration-caching" name="configuration-caching"></a>
## 配置缓存

为了提升应用程序的运行速度，你应该使用 `config:cache` Artisan 命令将所有配置文件缓存到单个文件中。这会将应用程序的所有配置选项合并为一个文件，以便框架快速加载。

通常，你应该在生产环境的部署流程中运行 `php artisan config:cache` 命令。在本地开发期间不应运行该命令，因为在开发应用程序的过程中，配置选项经常需要更改。

一旦配置被缓存，框架在处理请求或执行 Artisan 命令时将不再加载应用程序的 `.env` 文件；因此，`env` 函数将仅返回外部的系统级环境变量。

因此，你应确保仅在应用程序的配置文件（`config`）中调用 `env` 函数。查看 Laravel 的默认配置文件，你可以看到许多这样的示例。你可以通过[上文介绍的](#accessing-configuration-values) `config` 函数在应用程序的任何位置访问配置值。

可以使用 `config:clear` 命令清除已缓存的配置：

```shell
php artisan config:clear
```

> [!WARNING]
> 如果你在部署过程中执行了 `config:cache` 命令，请务必确保仅在配置文件中调用 `env` 函数。一旦配置被缓存，`.env` 文件将不再被加载；因此，`env` 函数将仅返回外部的系统级环境变量。

<a id="configuration-publishing" name="configuration-publishing"></a>
## 配置发布

Laravel 的大多数配置文件已经发布在应用程序的 `config` 目录中；不过，像 `cors.php` 和 `view.php` 这样的特定配置文件默认不会发布，因为大多数应用程序永远不需要修改它们。

不过，你可以使用 `config:publish` Artisan 命令来发布任何默认未发布的配置文件：

```shell
php artisan config:publish

php artisan config:publish --all
```

<a id="debug-mode" name="debug-mode"></a>
## 调试模式

配置文件 `config/app.php` 中的 `debug` 选项决定了实际向用户显示多少关于错误的信息。默认情况下，此选项设置为遵循 `.env` 文件中存储的 `APP_DEBUG` 环境变量的值。

> [!WARNING]
> 在本地开发时，你应该将 `APP_DEBUG` 环境变量设置为 `true`。**在生产环境中，该值应始终为 `false`。如果在生产环境中将该变量设置为 `true`，你可能会面临将敏感配置值暴露给应用程序终端用户的风险。**

<a id="maintenance-mode" name="maintenance-mode"></a>
## 维护模式

当你的应用程序处于维护模式时，所有进入应用程序的请求都将显示一个自定义视图。这使得在更新或执行维护期间“禁用”应用程序变得非常容易。应用程序默认的中间件堆栈中已包含维护模式检查。如果应用程序处于维护模式，将会抛出一个状态码为 503 的 `Symfony\Component\HttpKernel\Exception\HttpException` 实例。

要启用维护模式，请执行 `down` Artisan 命令：

```shell
php artisan down
```

如果你希望所有维护模式响应都附带 `Refresh` HTTP 响应头，可以在调用 `down` 命令时提供 `refresh` 选项。`Refresh` 响应头将指示浏览器在指定的秒数后自动刷新页面：

```shell
php artisan down --refresh=15
```

你也可以向 `down` 命令提供 `retry` 选项，该选项将被设置为 `Retry-After` HTTP 响应头的值，尽管浏览器通常会忽略此响应头：

```shell
php artisan down --retry=60
```

<a id="bypassing-maintenance-mode" name="bypassing-maintenance-mode"></a>
#### 绕过维护模式

要允许使用密钥令牌绕过维护模式，你可以使用 `secret` 选项指定一个维护模式绕过令牌：

```shell
php artisan down --secret="1630542a-246b-4b66-afa1-dd72a4c43515"
```

将应用程序置于维护模式后，你可以访问与该令牌匹配的应用程序 URL，Laravel 将向你的浏览器颁发一个维护模式绕过 Cookie：

```shell
https://example.com/1630542a-246b-4b66-afa1-dd72a4c43515
```

如果你希望 Laravel 为你生成密钥令牌，可以使用 `with-secret` 选项。一旦应用程序进入维护模式，该密钥就会显示给你：

```shell
php artisan down --with-secret
```

访问此隐藏路由时，你将被重定向到应用程序的 `/` 路由。一旦 Cookie 颁发到你的浏览器，你就可以像应用程序未处于维护模式一样正常浏览。

> [!NOTE]
> 你的维护模式密钥通常应由字母、数字以及可选的连字符组成。应避免使用在 URL 中具有特殊含义的字符，例如 `?` 或 `&`。

<a id="maintenance-mode-on-multiple-servers" name="maintenance-mode-on-multiple-servers"></a>
#### 多服务器上的维护模式

默认情况下，Laravel 使用基于文件的系统来确定应用程序是否处于维护模式。这意味着要激活维护模式，必须在托管应用程序的每台服务器上执行 `php artisan down` 命令。

或者，Laravel 提供了一种基于缓存的方法来处理维护模式。这种方法只需在一台服务器上运行 `php artisan down` 命令即可。要使用此方法，请修改应用程序 `.env` 文件中的维护模式变量。你应该选择一个所有服务器都能访问的缓存 `store`。这可以确保每台服务器上的维护模式状态保持一致：

```ini
APP_MAINTENANCE_DRIVER=cache
APP_MAINTENANCE_STORE=database
```

<a id="pre-rendering-the-maintenance-mode-view" name="pre-rendering-the-maintenance-mode-view"></a>
#### 预渲染维护模式视图

如果你在部署期间使用 `php artisan down` 命令，当 Composer 依赖项或其他基础设施组件正在更新时，你的用户如果访问应用程序，仍可能偶尔遇到错误。这是因为 Laravel 框架的很大一部分必须先启动，才能确定应用程序处于维护模式并使用模板引擎渲染维护模式视图。

因此，Laravel 允许你预渲染一个维护模式视图，该视图将在请求周期的最开始返回。此视图会在加载任何应用程序依赖项之前进行渲染。你可以使用 `down` 命令的 `render` 选项预渲染你选择的模板：

```shell
php artisan down --render="errors::503"
```

<a id="redirecting-maintenance-mode-requests" name="redirecting-maintenance-mode-requests"></a>
#### 重定向维护模式请求

在维护模式下，Laravel 会为用户尝试访问的所有应用程序 URL 显示维护模式视图。如果你愿意，可以指示 Laravel 将所有请求重定向到特定 URL。这可以通过使用 `redirect` 选项来实现。例如，你可能希望将所有请求重定向到 `/` URI：

```shell
php artisan down --redirect=/
```

<a id="disabling-maintenance-mode" name="disabling-maintenance-mode"></a>
#### 禁用维护模式

要禁用维护模式，请使用 `up` 命令：

```shell
php artisan up
```

> [!NOTE]
> 你可以通过在 `resources/views/errors/503.blade.php` 定义自己的模板来定制默认的维护模式模板。

<a id="maintenance-mode-queues" name="maintenance-mode-queues"></a>
#### 维护模式与队列

当你的应用程序处于维护模式时，不会处理任何[队列任务](/php/docs/13.x/queues)。一旦应用程序退出维护模式，这些任务将继续正常处理。

<a id="alternatives-to-maintenance-mode" name="alternatives-to-maintenance-mode"></a>
#### 维护模式的替代方案

由于维护模式会导致你的应用程序出现几秒钟的停机时间，请考虑在像 [Laravel Cloud](https://cloud.laravel.com) 这样的全托管平台上运行你的应用程序，以使用 Laravel 实现零停机部署。
