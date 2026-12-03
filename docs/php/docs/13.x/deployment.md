# 部署

- [简介](#introduction)
- [服务器要求](#server-requirements)
    - [Laravel PHP 要求](#laravel-php-requirements)
- [服务器配置](#server-configuration)
    - [Nginx](#nginx)
    - [FrankenPHP](#frankenphp)
    - [目录权限](#directory-permissions)
- [优化](#optimization)
    - [缓存配置](#optimizing-configuration-loading)
    - [缓存事件](#caching-events)
    - [缓存路由](#optimizing-route-loading)
    - [缓存视图](#optimizing-view-loading)
- [重载服务](#reloading-services)
- [调试模式](#debug-mode)
- [健康检查路由](#the-health-route)
- [使用 Laravel Cloud 或 Forge 部署](#deploying-with-cloud-or-forge)

<a id="introduction" name="introduction"></a>
## 简介

当你准备将 Laravel 应用部署到生产环境时，可以采取一些重要措施来确保应用尽可能高效地运行。在本文中，我们将介绍一些确保 Laravel 应用正确部署的良好起点。

<a id="server-requirements" name="server-requirements"></a>
## 服务器要求

<a id="laravel-php-requirements" name="laravel-php-requirements"></a>
### Laravel PHP 要求

Laravel 13 需要 PHP 8.3 或更高版本。你的服务器必须运行受支持的 PHP 版本，并安装 Laravel 框架所需的 PHP 扩展。

对于 Laravel 13，最低 PHP 要求为：

<div class="content-list" markdown="1">

- PHP >= 8.3

</div>

Laravel 还需要以下 PHP 扩展：

<div class="content-list" markdown="1">

- Ctype PHP 扩展
- cURL PHP 扩展
- DOM PHP 扩展
- Fileinfo PHP 扩展
- Filter PHP 扩展
- Hash PHP 扩展
- Mbstring PHP 扩展
- OpenSSL PHP 扩展
- PCRE PHP 扩展
- PDO PHP 扩展
- Session PHP 扩展
- Tokenizer PHP 扩展
- XML PHP 扩展

</div>

你可以使用以下命令检查服务器上安装的 PHP 版本：

```shell
php -v
```

你的 PHP 版本必须为 8.3 或更高才能运行 Laravel 13。

<a id="server-configuration" name="server-configuration"></a>
## 服务器配置

<a id="nginx" name="nginx"></a>
### Nginx

如果你将应用部署到运行 Nginx 的服务器上，可以使用以下配置文件作为配置 Web 服务器的起点。大多数情况下，你需要根据服务器的具体配置来定制该文件。**如果你希望在管理服务器方面获得协助，可以考虑使用像 [Laravel Cloud](https://cloud.laravel.com) 这样的全托管 Laravel 平台。**

请确保与下面的配置一样，让你的 Web 服务器将所有请求指向应用的 `public/index.php` 文件。切勿尝试将 `index.php` 文件移动到项目根目录，因为从项目根目录提供应用服务会将许多敏感配置文件暴露到公网上：

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name example.com;
    root /srv/example.com/public;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;

    index index.php;

    charset utf-8;

    location / {
        try_files $uri $uri/ /index.php?$query_string;
    }

    location = /favicon.ico { access_log off; log_not_found off; }
    location = /robots.txt  { access_log off; log_not_found off; }

    error_page 404 /index.php;

    location ~ ^/index\.php(/|$) {
        fastcgi_pass unix:/var/run/php/php8.3-fpm.sock;
        fastcgi_param SCRIPT_FILENAME $realpath_root$fastcgi_script_name;
        include fastcgi_params;
        fastcgi_buffer_size 32k;
        fastcgi_buffers 8 32k;
        fastcgi_busy_buffers_size 64k;
        fastcgi_hide_header X-Powered-By;
    }

    location ~ \.php$ {
        return 404;
    }

    location ~ /\.(?!well-known).* {
        deny all;
    }
}
```

<a id="frankenphp" name="frankenphp"></a>
### FrankenPHP

也可以使用 [FrankenPHP](https://frankenphp.dev/) 来运行你的 Laravel 应用。FrankenPHP 是一个用 Go 编写的现代 PHP 应用服务器。要使用 FrankenPHP 为 Laravel PHP 应用提供服务，只需调用其 `php-server` 命令即可：

```shell
frankenphp php-server -r public/
```

若要利用 FrankenPHP 支持的更多强大功能，例如其 [Laravel Octane](/php/docs/13.x/octane) 集成、HTTP/3、现代压缩算法或将 Laravel 应用打包为独立二进制文件的能力，请参阅 FrankenPHP 的 [Laravel 文档](https://frankenphp.dev/docs/laravel/)。

<a id="directory-permissions" name="directory-permissions"></a>
### 目录权限

Laravel 需要向 `bootstrap/cache` 和 `storage` 目录写入数据，因此你应确保 Web 服务器进程的所有者对这些目录拥有写入权限。

<a id="optimization" name="optimization"></a>
## 优化

在将应用部署到生产环境时，应当缓存多种文件，包括配置、事件、路由和视图。Laravel 提供了一个便捷的 `optimize` Artisan 命令，可以一次性缓存所有这些文件。通常应将该命令作为应用部署流程的一部分来执行：

```shell
php artisan optimize
```

`optimize:clear` 方法可用于移除由 `optimize` 命令生成的所有缓存文件，以及默认缓存驱动中的所有键：

```shell
php artisan optimize:clear
```

在接下来的文档中，我们将讨论 `optimize` 命令所执行的各个细粒度优化命令。

<a id="optimizing-configuration-loading" name="optimizing-configuration-loading"></a>
### 缓存配置

在将应用部署到生产环境时，请确保在部署过程中运行 `config:cache` Artisan 命令：

```shell
php artisan config:cache
```

该命令会将 Laravel 的所有配置文件合并为单个缓存文件，从而大幅减少框架在加载配置值时访问文件系统的次数。

> [!WARNING]
> 如果你在部署过程中执行了 `config:cache` 命令，请务必确保只在配置文件内部调用 `env` 函数。一旦配置被缓存，`.env` 文件将不再被加载，所有针对 `.env` 变量的 `env` 函数调用都将返回 `null`。

<a id="caching-events" name="caching-events"></a>
### 缓存事件

你应当在部署过程中缓存应用自动发现的事件与监听器映射关系。这可以通过在部署期间调用 `event:cache` Artisan 命令来实现：

```shell
php artisan event:cache
```

<a id="optimizing-route-loading" name="optimizing-route-loading"></a>
### 缓存路由

如果你正在构建一个包含大量路由的大型应用，请确保在部署过程中运行 `route:cache` Artisan 命令：

```shell
php artisan route:cache
```

该命令会将你所有的路由注册归并为一个缓存文件中的单次方法调用，从而在注册数百个路由时提升路由注册的性能。

<a id="optimizing-view-loading" name="optimizing-view-loading"></a>
### 缓存视图

在将应用部署到生产环境时，请确保在部署过程中运行 `view:cache` Artisan 命令：

```shell
php artisan view:cache
```

该命令会预编译你所有的 Blade 视图，使其无需按需编译，从而提升每次返回视图的请求性能。

<a id="reloading-services" name="reloading-services"></a>
## 重载服务

> [!NOTE]
> 当部署到 [Laravel Cloud](https://cloud.laravel.com) 时，无需使用 `reload` 命令，因为所有服务的平滑重载都会自动处理。

在部署新版本的应用后，任何长时间运行的服务（例如队列工作进程、Laravel Reverb 或 Laravel Octane）都应重载 / 重启以使用新代码。Laravel 提供了一个 `reload` Artisan 命令来终止这些服务：

```shell
php artisan reload
```

如果你没有使用 [Laravel Cloud](https://cloud.laravel.com)，则应手动配置一个进程监控器，以便在可重载进程退出时检测到并自动重启它们。

<a id="debug-mode" name="debug-mode"></a>
## 调试模式

位于 `config/app.php` 配置文件中的 debug 选项决定了实际向用户显示多少错误信息。默认情况下，该选项设置为遵循存储在应用 `.env` 文件中的 `APP_DEBUG` 环境变量的值。

> [!WARNING]
> **在生产环境中，该值应始终为 `false`。如果在生产环境中将 `APP_DEBUG` 变量设置为 `true`，你将面临向应用的终端用户暴露敏感配置值的风险。**

<a id="the-health-route" name="the-health-route"></a>
## 健康检查路由

Laravel 内置了一个健康检查路由，可用于监控应用的状态。在生产环境中，可以使用该路由向在线状态监控器、负载均衡器或 Kubernetes 等编排系统报告应用状态。

默认情况下，健康检查路由的服务路径为 `/up`，如果应用在启动时没有发生异常，将返回 200 HTTP 响应；否则将返回 500 HTTP 响应。你可以在应用的 `bootstrap/app` 文件中配置该路由的 URI：

```php
->withRouting(
    web: __DIR__.'/../routes/web.php',
    commands: __DIR__.'/../routes/console.php',
    health: '/up', // [tl! remove]
    health: '/status', // [tl! add]
)
```

当向该路由发起 HTTP 请求时，Laravel 还会分发一个 `Illuminate\Foundation\Events\DiagnosingHealth` 事件，使你能够执行与应用相关的额外健康检查。在该事件的[监听器](/php/docs/13.x/events)中，你可以检查应用的数据库或缓存状态。如果检测到应用存在问题，只需从监听器中抛出异常即可。

<a id="deploying-with-cloud-or-forge" name="deploying-with-cloud-or-forge"></a>
## 使用 Laravel Cloud 或 Forge 部署

<a id="laravel-cloud" name="laravel-cloud"></a>
#### Laravel Cloud

如果你想要一个专为 Laravel 调优、全托管且支持自动扩缩容的部署平台，不妨了解一下 [Laravel Cloud](https://cloud.laravel.com)。Laravel Cloud 是一个强大的 Laravel 部署平台，提供托管的计算资源、数据库、缓存和对象存储。

在 Cloud 上启动你的 Laravel 应用，爱上这种可扩展的简洁体验。Laravel Cloud 由 Laravel 的创造者精心调优，可与框架无缝协作，让你能够继续以熟悉的方式编写 Laravel 应用。

<a id="laravel-forge" name="laravel-forge"></a>
#### Laravel Forge

如果你更倾向于自己管理服务器，但又不熟悉配置运行健壮的 Laravel 应用所需的各种服务，[Laravel Forge](https://forge.laravel.com) 是一个面向 Laravel 应用的 VPS 服务器管理平台。

Laravel Forge 可以在 DigitalOcean、Linode、AWS 等各种基础设施提供商上创建服务器。此外，Forge 还会安装并管理构建健壮的 Laravel 应用所需的全部工具，例如 Nginx、MySQL、Redis、Memcached、Beanstalk 等。
