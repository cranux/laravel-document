# Laravel Valet

- [简介](#introduction)
- [安装](#installation)
    - [升级 Valet](#upgrading-valet)
- [提供站点服务](#serving-sites)
    - ["Park" 命令](#the-park-command)
    - ["Link" 命令](#the-link-command)
    - [使用 TLS 保护站点](#securing-sites)
    - [提供默认站点](#serving-a-default-site)
    - [按站点配置 PHP 版本](#per-site-php-versions)
- [共享站点](#sharing-sites)
    - [在局域网中共享站点](#sharing-sites-on-your-local-network)
- [站点专属环境变量](#site-specific-environment-variables)
- [代理服务](#proxying-services)
- [自定义 Valet 驱动](#custom-valet-drivers)
    - [本地驱动](#local-drivers)
- [其他 Valet 命令](#other-valet-commands)
- [Valet 目录与文件](#valet-directories-and-files)
    - [磁盘访问权限](#disk-access)

<a id="introduction" name="introduction"></a>
## 简介

> [!NOTE]
> 正在寻找在 macOS 或 Windows 上开发 Laravel 应用的更简单方式？不妨了解一下 [Laravel Herd](https://herd.laravel.com)。Herd 包含了开始 Laravel 开发所需的一切，包括 Valet、PHP 和 Composer。

[Laravel Valet](https://github.com/laravel/valet) 是专为 macOS 极简主义者打造的开发环境。Laravel Valet 会配置你的 Mac，使其在开机时始终于后台运行 [Nginx](https://www.nginx.com/)。随后，借助 [DnsMasq](https://en.wikipedia.org/wiki/Dnsmasq)，Valet 会将 `*.test` 域名下的所有请求代理指向本地机器上安装的站点。

换句话说，Valet 是一个仅占用约 7 MB 内存的极速 Laravel 开发环境。Valet 并非 [Sail](/php/docs/13.x/sail) 或 [Homestead](/php/docs/13.x/homestead) 的完全替代品，但如果你希望拥有灵活的基础环境、追求极致速度，或正在内存有限的机器上工作，它是一个极佳的替代方案。

开箱即用时，Valet 支持（但不限于）以下项目：

<div id="valet-support" markdown="1">

- [Laravel](https://laravel.com)
- [Bedrock](https://roots.io/bedrock/)
- [CakePHP 3](https://cakephp.org)
- [ConcreteCMS](https://www.concretecms.com/)
- [Contao](https://contao.org/en/)
- [Craft](https://craftcms.com)
- [Drupal](https://www.drupal.org/)
- [ExpressionEngine](https://www.expressionengine.com/)
- [Jigsaw](https://jigsaw.tighten.co)
- [Joomla](https://www.joomla.org/)
- [Katana](https://github.com/themsaid/katana)
- [Kirby](https://getkirby.com/)
- [Magento](https://magento.com/)
- [OctoberCMS](https://octobercms.com/)
- [Sculpin](https://sculpin.io/)
- [Slim](https://www.slimframework.com)
- [Statamic](https://statamic.com)
- 静态 HTML
- [Symfony](https://symfony.com)
- [WordPress](https://wordpress.org)
- [Zend](https://framework.zend.com)

</div>

不过，你也可以通过编写自己的[自定义驱动](#custom-valet-drivers)来扩展 Valet。

<a id="installation" name="installation"></a>
## 安装

> [!WARNING]
> Valet 需要 macOS 和 [Homebrew](https://brew.sh/)。在安装之前，请确保没有其他程序（如 Apache 或 Nginx）正在绑定本地机器的 80 端口。

开始之前，首先需要通过 `update` 命令确保 Homebrew 为最新版本：

```shell
brew update
```

接下来，应使用 Homebrew 安装 PHP：

```shell
brew install php
```

安装好 PHP 后，即可安装 [Composer 包管理器](https://getcomposer.org)。此外，还需确保 `$HOME/.composer/vendor/bin` 目录已添加到系统的 "PATH" 环境变量中。安装 Composer 后，可以将 Laravel Valet 作为全局 Composer 包进行安装：

```shell
composer global require laravel/valet
```

最后，执行 Valet 的 `install` 命令。这将会配置并安装 Valet 和 DnsMasq。同时，Valet 依赖的守护进程也会被配置为随系统开机自动启动：

```shell
valet install
```

安装好 Valet 后，可以在终端中尝试 ping 任意 `*.test` 域名，例如使用 `ping foobar.test` 命令。如果 Valet 安装正确，你应该会看到该域名响应 `127.0.0.1`。

每次机器启动时，Valet 都会自动启动其所需的服务。

<a id="php-versions" name="php-versions"></a>
#### PHP 版本

> [!NOTE]
> 除了修改全局 PHP 版本外，你还可以通过 `isolate` [命令](#per-site-php-versions)指示 Valet 为各个站点单独使用不同的 PHP 版本。

Valet 允许你使用 `valet use php@version` 命令切换 PHP 版本。如果指定的 PHP 版本尚未安装，Valet 会通过 Homebrew 自动安装：

```shell
valet use php@8.2

valet use php
```

你也可以在项目根目录中创建一个 `.valetrc` 文件。该 `.valetrc` 文件应包含站点应当使用的 PHP 版本：

```shell
php=php@8.2
```

创建该文件后，只需直接执行 `valet use` 命令，该命令就会通过读取文件来确定站点的首选 PHP 版本。

> [!WARNING]
> 即使安装了多个 PHP 版本，Valet 同一时间也只能提供单个 PHP 版本的服务。

<a id="database" name="database"></a>
#### 数据库

如果你的应用需要数据库，可以了解下 [DBngin](https://dbngin.com)，它提供了一款免费的一站式数据库管理工具，包含 MySQL、PostgreSQL 和 Redis。安装 DBngin 后，你可以使用 `root` 用户名和空字符串密码连接到 `127.0.0.1` 上的数据库。

<a id="resetting-your-installation" name="resetting-your-installation"></a>
#### 重置安装

如果你在让 Valet 正常运行时遇到问题，依次执行 `composer global require laravel/valet` 和 `valet install` 命令可以重置安装并解决各种常见问题。在极少数情况下，可能需要依次执行 `valet uninstall --force` 和 `valet install` 来对 Valet 进行「彻底重置」。

<a id="upgrading-valet" name="upgrading-valet"></a>
### 升级 Valet

你可以在终端中执行 `composer global require laravel/valet` 命令来更新 Valet。升级完成后，建议运行 `valet install` 命令，以便 Valet 在必要时对配置文件进行额外升级。

<a id="upgrading-to-valet-4" name="upgrading-to-valet-4"></a>
#### 升级到 Valet 4

如果你正在从 Valet 3 升级到 Valet 4，请按以下步骤正确升级你的 Valet 安装：

<div class="content-list" markdown="1">

- 如果你曾添加过 `.valetphprc` 文件来定制站点的 PHP 版本，请将每个 `.valetphprc` 文件重命名为 `.valetrc`。然后，在 `.valetrc` 文件现有内容前加上 `php=`。
- 更新所有自定义驱动，使其匹配新驱动系统的命名空间、扩展、类型提示以及返回类型提示。你可以参考 Valet 的 [SampleValetDriver](https://github.com/laravel/valet/blob/d7787c025e60abc24a5195dc7d4c5c6f2d984339/cli/stubs/SampleValetDriver.php) 作为示例。
- 如果你使用 PHP 7.1 - 7.4 来运行站点，请务必同时通过 Homebrew 安装一个 8.0 或更高版本的 PHP，因为 Valet 会使用该版本（即使它不是你的主链接版本）来运行部分脚本。

</div>

<a id="serving-sites" name="serving-sites"></a>
## 提供站点服务

安装好 Valet 后，就可以开始为你的 Laravel 应用提供服务了。Valet 提供了两个命令来帮助你运行应用：`park` 和 `link`。

<a id="the-park-command" name="the-park-command"></a>
### `park` 命令

`park` 命令用于注册你机器上存放应用的目录。一旦某个目录被 Valet「park」后，该目录下的所有子目录都可以通过浏览器访问 `http://<directory-name>.test` 来打开：

```shell
cd ~/Sites

valet park
```

就是这么简单。现在，你在已「park」目录中创建的任何应用都会自动按照 `http://<directory-name>.test` 的约定提供服务。因此，如果该目录中有一个名为 `laravel` 的目录，其中的应用就可以通过 `http://laravel.test` 访问。此外，Valet 还会自动允许你使用通配符子域名访问该站点（`http://foo.laravel.test`）。

<a id="the-link-command" name="the-link-command"></a>
### `link` 命令

`link` 命令同样可用于为 Laravel 应用提供服务。如果你只想为目录中的单个站点（而不是整个目录）提供服务，这个命令会非常有用：

```shell
cd ~/Sites/laravel

valet link
```

使用 `link` 命令将应用链接到 Valet 后，你就可以通过其目录名访问该应用。因此，上例中链接的站点可以通过 `http://laravel.test` 访问。此外，Valet 还会自动允许你使用通配符子域名访问该站点（`http://foo.laravel.test`）。

如果你想使用不同的主机名为应用提供服务，可以将主机名传递给 `link` 命令。例如，运行以下命令可以让应用通过 `http://application.test` 访问：

```shell
cd ~/Sites/laravel

valet link application
```

当然，你也可以使用 `link` 命令在子域名上提供应用服务：

```shell
valet link api.application
```

你可以执行 `links` 命令来显示所有已链接目录的列表：

```shell
valet links
```

`unlink` 命令可用于删除站点的符号链接：

```shell
cd ~/Sites/laravel

valet unlink
```

<a id="securing-sites" name="securing-sites"></a>
### 使用 TLS 保护站点

默认情况下，Valet 通过 HTTP 提供站点服务。不过，如果你想通过 HTTP/2 使用加密的 TLS 提供站点服务，可以使用 `secure` 命令。例如，如果你的站点正在由 Valet 通过 `laravel.test` 域名提供服务，可以运行以下命令为其启用加密保护：

```shell
valet secure laravel
```

要取消站点的安全保护并恢复通过普通 HTTP 提供流量服务，请使用 `unsecure` 命令。与 `secure` 命令一样，该命令接受你想要取消保护的主机名：

```shell
valet unsecure laravel
```

<a id="serving-a-default-site" name="serving-a-default-site"></a>
### 提供默认站点

有时，你可能希望配置 Valet 在访问未知的 `.test` 域名时提供一个「默认」站点，而不是返回 `404`。为此，你可以在 `~/.config/valet/config.json` 配置文件中添加一个 `default` 选项，并在其中填入应作为默认站点的路径：

    "default": "/Users/Sally/Sites/example-site",

<a id="per-site-php-versions" name="per-site-php-versions"></a>
### 按站点配置 PHP 版本

默认情况下，Valet 使用全局安装的 PHP 来运行站点。不过，如果你需要在不同站点之间支持多个 PHP 版本，可以使用 `isolate` 命令为特定站点指定应当使用的 PHP 版本。`isolate` 命令会配置 Valet 为当前工作目录中的站点使用指定的 PHP 版本：

```shell
cd ~/Sites/example-site

valet isolate php@8.0
```

如果你的站点名称与包含它的目录名称不一致，可以使用 `--site` 选项指定站点名称：

```shell
valet isolate php@8.0 --site="site-name"
```

为了方便起见，你可以使用 `valet php`、`composer` 和 `which-php` 命令，根据站点配置的 PHP 版本将调用代理到对应的 PHP CLI 或工具：

```shell
valet php
valet composer
valet which-php
```

你可以执行 `isolated` 命令来显示所有已隔离站点及其 PHP 版本的列表：

```shell
valet isolated
```

要将某个站点恢复回 Valet 全局安装的 PHP 版本，可以在该站点的根目录中调用 `unisolate` 命令：

```shell
valet unisolate
```

<a id="sharing-sites" name="sharing-sites"></a>
## 共享站点

Valet 包含一个将本地站点共享到公网的命令，让你能够轻松地在移动设备上测试站点，或与团队成员及客户分享。

开箱即用时，Valet 支持通过 ngrok 或 Expose 共享站点。在共享站点之前，应使用 `share-tool` 命令更新 Valet 配置，指定 `ngrok`、`expose` 或 `cloudflared`：

```shell
valet share-tool ngrok
```

如果你选择的工具尚未通过 Homebrew（适用于 ngrok 和 cloudflared）或 Composer（适用于 Expose）安装，Valet 会自动提示你进行安装。当然，这两款工具都要求你在开始共享站点前先完成 ngrok 或 Expose 账号认证。

要共享站点，请在终端中进入该站点的目录并运行 Valet 的 `share` 命令。一个可公开访问的 URL 将会被复制到剪贴板中，你可以直接粘贴到浏览器中或分享给团队：

```shell
cd ~/Sites/laravel

valet share
```

要停止共享站点，可以按下 `Control + C`。

> [!WARNING]
> 如果你正在使用自定义 DNS 服务器（例如 `1.1.1.1`），ngrok 共享可能无法正常工作。如果你的机器出现这种情况，请打开 Mac 的「系统设置」，进入「网络」设置，打开「高级」设置，然后前往「DNS」标签页，将 `127.0.0.1` 添加为你的第一个 DNS 服务器。

<a id="sharing-sites-via-ngrok" name="sharing-sites-via-ngrok"></a>
#### 通过 Ngrok 共享站点

使用 ngrok 共享站点需要你[创建一个 ngrok 账号](https://dashboard.ngrok.com/signup)并[设置身份验证令牌](https://dashboard.ngrok.com/get-started/your-authtoken)。获取身份验证令牌后，可以使用该令牌更新 Valet 配置：

```shell
valet set-ngrok-token YOUR_TOKEN_HERE
```

> [!NOTE]
> 你可以向 share 命令传递额外的 ngrok 参数，例如 `valet share --region=eu`。更多信息请参阅 [ngrok 文档](https://ngrok.com/docs)。

<a id="sharing-sites-via-expose" name="sharing-sites-via-expose"></a>
#### 通过 Expose 共享站点

使用 Expose 共享站点需要你[创建一个 Expose 账号](https://expose.dev/register)并[通过身份验证令牌完成 Expose 认证](https://expose.dev/docs/getting-started/authentication)。

关于它支持的其他命令行参数，你可以查阅 [Expose 文档](https://expose.dev/docs)。

<a id="sharing-sites-on-your-local-network" name="sharing-sites-on-your-local-network"></a>
### 在局域网中共享站点

默认情况下，Valet 会将传入流量限制在内部的 `127.0.0.1` 网络接口上，以防止你的开发机暴露在互联网的安全风险中。

如果你希望允许局域网中的其他设备通过你机器的 IP 地址（例如 `192.168.1.10/application.test`）访问你机器上的 Valet 站点，则需要手动编辑该站点对应的 Nginx 配置文件，移除对 `listen` 指令的限制。你应当移除端口 80 和 443 的 `listen` 指令上的 `127.0.0.1:` 前缀。

如果你尚未在项目上运行 `valet secure`，可以通过编辑 `/usr/local/etc/nginx/valet/valet.conf` 文件来为所有非 HTTPS 站点开放网络访问。不过，如果你正在通过 HTTPS 为项目站点提供服务（即你已对该站点运行过 `valet secure`），则应当编辑 `~/.config/valet/Nginx/app-name.test` 文件。

更新完 Nginx 配置后，运行 `valet restart` 命令即可应用配置更改。
<a id="site-specific-environment-variables" name="site-specific-environment-variables"></a>
## 站点特定环境变量

某些使用其他框架的应用程序可能依赖于服务器环境变量，但并未提供在项目中配置这些变量的方法。Valet 允许你通过在项目根目录中添加 `.valet-env.php` 文件来配置站点特定的环境变量。该文件应返回一个包含站点与环境变量键值对的数组，这些变量将被添加到数组中指定每个站点的全局 `$_SERVER` 数组中：

```php
<?php

return [
    // Set $_SERVER['key'] to "value" for the laravel.test site...
    'laravel' => [
        'key' => 'value',
    ],

    // Set $_SERVER['key'] to "value" for all sites...
    '*' => [
        'key' => 'value',
    ],
];
```

<a id="proxying-services" name="proxying-services"></a>
## 代理服务

有时你可能希望将某个 Valet 域名代理到本地机器上的另一个服务。例如，你偶尔可能需要同时运行 Valet 和 Docker 中的另一个独立站点；然而，Valet 和 Docker 无法同时绑定到 80 端口。

为了解决这个问题，你可以使用 `proxy` 命令生成代理。例如，你可以将来自 `http://elasticsearch.test` 的所有流量代理到 `http://127.0.0.1:9200`：

```shell
# Proxy over HTTP...
valet proxy elasticsearch http://127.0.0.1:9200

# Proxy over TLS + HTTP/2...
valet proxy elasticsearch http://127.0.0.1:9200 --secure
```

你可以使用 `unproxy` 命令移除代理：

```shell
valet unproxy elasticsearch
```

你可以使用 `proxies` 命令列出所有已配置代理的站点：

```shell
valet proxies
```

<a id="custom-valet-drivers" name="custom-valet-drivers"></a>
## 自定义 Valet 驱动

你可以编写自己的 Valet「驱动」，以便为运行在 Valet 原生不支持的框架或 CMS 上的 PHP 应用程序提供服务。安装 Valet 时，会创建一个 `~/.config/valet/Drivers` 目录，其中包含一个 `SampleValetDriver.php` 文件。该文件包含一个示例驱动实现，用于演示如何编写自定义驱动。编写驱动只需要你实现三个方法：`serves`、`isStaticFile` 和 `frontControllerPath`。

这三个方法都接收 `$sitePath`、`$siteName` 和 `$uri` 值作为参数。`$sitePath` 是机器上所服务站点的完整限定路径，例如 `/Users/Lisa/Sites/my-project`。`$siteName` 是域名中的「主机」/「站点名称」部分（`my-project`）。`$uri` 是传入请求的 URI（`/foo/bar`）。

完成自定义 Valet 驱动后，请使用 `FrameworkValetDriver.php` 命名约定将其放入 `~/.config/valet/Drivers` 目录中。例如，如果你正在为 WordPress 编写自定义 Valet 驱动，你的文件名应为 `WordPressValetDriver.php`。

让我们看看自定义 Valet 驱动应实现的每个方法的示例实现。

<a id="the-serves-method" name="the-serves-method"></a>
#### `serves` 方法

如果你的驱动应该处理传入的请求，`serves` 方法应返回 `true`；否则，该方法应返回 `false`。因此，在此方法中，你应该尝试判断给定的 `$sitePath` 是否包含你尝试服务的项目类型。

例如，假设我们正在编写一个 `WordPressValetDriver`。我们的 `serves` 方法可能如下所示：

```php
/**
 * Determine if the driver serves the request.
 */
public function serves(string $sitePath, string $siteName, string $uri): bool
{
    return is_dir($sitePath.'/wp-admin');
}
```

<a id="the-isstaticfile-method" name="the-isstaticfile-method"></a>
#### `isStaticFile` 方法

`isStaticFile` 方法应判断传入的请求是否针对「静态」文件，例如图片或样式表。如果文件是静态的，该方法应返回磁盘上该静态文件的完整限定路径。如果传入的请求不是针对静态文件，该方法应返回 `false`：

```php
/**
 * Determine if the incoming request is for a static file.
 *
 * @return string|false
 */
public function isStaticFile(string $sitePath, string $siteName, string $uri)
{
    if (file_exists($staticFilePath = $sitePath.'/public/'.$uri)) {
        return $staticFilePath;
    }

    return false;
}
```

> [!WARNING]
> 只有当 `serves` 方法对传入请求返回 `true` 且请求 URI 不是 `/` 时，才会调用 `isStaticFile` 方法。

<a id="the-frontcontrollerpath-method" name="the-frontcontrollerpath-method"></a>
#### `frontControllerPath` 方法

`frontControllerPath` 方法应返回应用程序「前端控制器」的完整限定路径，它通常是一个「index.php」文件或等效文件：

```php
/**
 * Get the fully resolved path to the application's front controller.
 */
public function frontControllerPath(string $sitePath, string $siteName, string $uri): string
{
    return $sitePath.'/public/index.php';
}
```

<a id="local-drivers" name="local-drivers"></a>
### 本地驱动

如果你想为单个应用程序定义自定义 Valet 驱动，可以在该应用程序的根目录中创建一个 `LocalValetDriver.php` 文件。你的自定义驱动可以继承基础 `ValetDriver` 类，或者继承现有的特定应用程序驱动（例如 `LaravelValetDriver`）：

```php
use Valet\Drivers\LaravelValetDriver;

class LocalValetDriver extends LaravelValetDriver
{
    /**
     * Determine if the driver serves the request.
     */
    public function serves(string $sitePath, string $siteName, string $uri): bool
    {
        return true;
    }

    /**
     * Get the fully resolved path to the application's front controller.
     */
    public function frontControllerPath(string $sitePath, string $siteName, string $uri): string
    {
        return $sitePath.'/public_html/index.php';
    }
}
```

<a id="other-valet-commands" name="other-valet-commands"></a>
## 其他 Valet 命令

<div class="overflow-auto">

| 命令 | 描述 |
| --- | --- |
| `valet list` | 显示所有 Valet 命令的列表。 |
| `valet diagnose` | 输出诊断信息以帮助调试 Valet。 |
| `valet directory-listing` | 决定目录列表行为。默认为「off」，这会为目录渲染一个 404 页面。 |
| `valet forget` | 从「parked」目录中运行此命令，将其从已停放目录列表中移除。 |
| `valet log` | 查看 Valet 服务写入的日志列表。 |
| `valet paths` | 查看所有「parked」路径。 |
| `valet restart` | 重启 Valet 守护进程。 |
| `valet start` | 启动 Valet 守护进程。 |
| `valet stop` | 停止 Valet 守护进程。 |
| `valet trust` | 为 Brew 和 Valet 添加 sudoers 文件，以允许运行 Valet 命令时无需输入密码。 |
| `valet uninstall` | 卸载 Valet：显示手动卸载说明。传递 `--force` 选项可强制删除 Valet 的所有资源。 |

</div>

<a id="valet-directories-and-files" name="valet-directories-and-files"></a>
## Valet 目录和文件

在排查 Valet 环境问题时，以下目录和文件信息可能会对你有所帮助：

#### `~/.config/valet`

包含 Valet 的所有配置。你可能希望保留此目录的备份。

#### `~/.config/valet/dnsmasq.d/`

此目录包含 DNSMasq 的配置。

#### `~/.config/valet/Drivers/`

此目录包含 Valet 的驱动。驱动决定了如何为特定框架 / CMS 提供服务。

#### `~/.config/valet/Nginx/`

此目录包含 Valet 的所有 Nginx 站点配置。运行 `install` 和 `secure` 命令时，这些文件会被重新生成。

#### `~/.config/valet/Sites/`

此目录包含你所有[已链接项目](#the-link-command)的符号链接。

#### `~/.config/valet/config.json`

此文件是 Valet 的主配置文件。

#### `~/.config/valet/valet.sock`

此文件是 Valet 的 Nginx 安装所使用的 PHP-FPM 套接字（socket）。只有当 PHP 正常运行时，该文件才会存在。

#### `~/.config/valet/Log/fpm-php.www.log`

此文件是 PHP 错误的用户日志。

#### `~/.config/valet/Log/nginx-error.log`

此文件是 Nginx 错误的用户日志。

#### `/usr/local/var/log/php-fpm.log`

此文件是 PHP-FPM 错误的系统日志。

#### `/usr/local/var/log/nginx`

此目录包含 Nginx 的访问日志和错误日志。

#### `/usr/local/etc/php/X.X/conf.d`

此目录包含用于各种 PHP 配置设置的 `*.ini` 文件。

#### `/usr/local/etc/php/X.X/php-fpm.d/valet-fpm.conf`

此文件是 PHP-FPM 进程池配置文件。

#### `~/.composer/vendor/laravel/valet/cli/stubs/secure.valet.conf`

此文件是为你的站点构建 SSL 证书时使用的默认 Nginx 配置。

<a id="disk-access" name="disk-access"></a>
### 磁盘访问

自 macOS 10.14 起，[默认情况下对某些文件和目录的访问受到限制](https://manuals.info.apple.com/MANUALS/1000/MA1902/en_US/apple-platform-security-guide.pdf)。这些限制包括「桌面（Desktop）」、「文稿（Documents）」和「下载（Downloads）」目录。此外，网络宗卷和可移动宗卷的访问也受到限制。因此，Valet 建议将你的站点文件夹存放在这些受保护位置之外。

不过，如果你希望在这些位置之一提供站点服务，则需要授予 Nginx「完全磁盘访问权限（Full Disk Access）」。否则，你可能会遇到服务器错误或 Nginx 的其他不可预测行为，尤其是在提供静态资源服务时。通常，macOS 会自动提示你授予 Nginx 对这些位置的完全访问权限。或者，你也可以通过 `System Preferences` > `Security & Privacy` > `Privacy` 并选择 `Full Disk Access` 来手动进行设置。接着，在主窗口窗格中启用所有 `nginx` 条目。
