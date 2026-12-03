# Laravel Octane

- [简介](#introduction)
- [安装](#installation)
- [服务器前置条件](#server-prerequisites)
    - [FrankenPHP](#frankenphp)
    - [RoadRunner](#roadrunner)
    - [Swoole](#swoole)
- [运行你的应用](#serving-your-application)
    - [通过 HTTPS 运行你的应用](#serving-your-application-via-https)
    - [通过 Nginx 运行你的应用](#serving-your-application-via-nginx)
    - [监听文件变更](#watching-for-file-changes)
    - [指定工作进程数量](#specifying-the-worker-count)
    - [指定最大请求数](#specifying-the-max-request-count)
    - [指定最大执行时间](#specifying-the-max-execution-time)
    - [重载工作进程](#reloading-the-workers)
    - [停止服务器](#stopping-the-server)
- [依赖注入与 Octane](#dependency-injection-and-octane)
    - [容器注入](#container-injection)
    - [请求注入](#request-injection)
    - [配置仓库注入](#configuration-repository-injection)
- [管理内存泄漏](#managing-memory-leaks)
- [并发任务](#concurrent-tasks)
- [Tick 与时间间隔](#ticks-and-intervals)
- [Octane 缓存](#the-octane-cache)
    - [缓存间隔](#cache-intervals)
- [内存表（Tables）](#tables)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Octane](https://github.com/laravel/octane) 通过使用高性能的应用服务器来运行你的应用，从而大幅提升应用性能，支持的服务器包括 [FrankenPHP](https://frankenphp.dev/)、[Open Swoole](https://openswoole.com/)、[Swoole](https://github.com/swoole/swoole-src) 和 [RoadRunner](https://roadrunner.dev)。Octane 只启动一次应用，并将其常驻在内存中，随后以超高速向其分发请求。

<a id="installation" name="installation"></a>
## 安装

可以通过 Composer 包管理器安装 Octane：

```shell
composer require laravel/octane
```

安装 Octane 后，你可以执行 `octane:install` Artisan 命令，该命令会将 Octane 的配置文件安装到你的应用中：

```shell
php artisan octane:install
```

<a id="server-prerequisites" name="server-prerequisites"></a>
## 服务器前置条件

<a id="frankenphp" name="frankenphp"></a>
### FrankenPHP

[FrankenPHP](https://frankenphp.dev) 是一个使用 Go 编写的 PHP 应用服务器，支持 Early Hints、Brotli 和 Zstandard 压缩等现代 Web 特性。当你安装 Octane 并选择 FrankenPHP 作为服务器时，Octane 会自动为你下载并安装 FrankenPHP 二进制文件。

> [!WARNING]
> FrankenPHP 静态二进制文件内置了独立副本的 PHP，因此更新系统的 PHP 安装不会更新 Octane 所使用的 PHP 版本。你可以使用 `./frankenphp version` 命令查看内置的 PHP 版本。要应用 PHP 安全更新，请从项目根目录删除 `frankenphp` 二进制文件，运行 `php artisan octane:install --server=frankenphp` Artisan 命令下载最新版本，然后重启 Octane。如果是系统级安装的 FrankenPHP，请使用你最初安装它的方法进行更新。

<a id="frankenphp-via-laravel-sail" name="frankenphp-via-laravel-sail"></a>
#### 通过 Laravel Sail 使用 FrankenPHP

如果你计划使用 [Laravel Sail](/php/docs/13.x/sail) 开发应用，请运行以下命令来安装 Octane 和 FrankenPHP：

```shell
./vendor/bin/sail up

./vendor/bin/sail composer require laravel/octane
```

接下来，使用 `octane:install` Artisan 命令安装 FrankenPHP 二进制文件：

```shell
./vendor/bin/sail artisan octane:install --server=frankenphp
```

最后，在应用的 `docker-compose.yml` 文件中，向 `laravel.test` 服务定义添加 `SUPERVISOR_PHP_COMMAND` 环境变量。该环境变量包含 Sail 用来通过 Octane（而非 PHP 内置开发服务器）运行应用的命令：

```yaml
services:
  laravel.test:
    environment:
      SUPERVISOR_PHP_COMMAND: "/usr/bin/php -d variables_order=EGPCS /var/www/html/artisan octane:start --server=frankenphp --host=0.0.0.0 --admin-port=2019 --port='${APP_PORT:-80}'" # [tl! add]
      XDG_CONFIG_HOME:  /var/www/html/config # [tl! add]
      XDG_DATA_HOME:  /var/www/html/data # [tl! add]
```

如需启用 HTTPS、HTTP/2 和 HTTP/3，请改为应用以下修改：

```yaml
services:
  laravel.test:
    ports:
        - '${APP_PORT:-80}:80'
        - '${VITE_PORT:-5173}:${VITE_PORT:-5173}'
        - '443:443' # [tl! add]
        - '443:443/udp' # [tl! add]
    environment:
      SUPERVISOR_PHP_COMMAND: "/usr/bin/php -d variables_order=EGPCS /var/www/html/artisan octane:start --host=localhost --port=443 --admin-port=2019 --https" # [tl! add]
      XDG_CONFIG_HOME:  /var/www/html/config # [tl! add]
      XDG_DATA_HOME:  /var/www/html/data # [tl! add]
```

通常情况下，你应该通过 `https://localhost` 访问你的 FrankenPHP Sail 应用，因为使用 `https://127.0.0.1` 需要额外配置且[不被推荐](https://frankenphp.dev/docs/known-issues/#using-https127001-with-docker)。

<a id="frankenphp-via-docker" name="frankenphp-via-docker"></a>
#### 通过 Docker 使用 FrankenPHP

使用 FrankenPHP 的官方 Docker 镜像可以提供更佳的性能，并支持静态安装的 FrankenPHP 中未包含的额外扩展。此外，官方 Docker 镜像还支持在 FrankenPHP 原生不支持的平台（如 Windows）上运行 FrankenPHP。FrankenPHP 的官方 Docker 镜像同时适用于本地开发和生产环境。

你可以将以下 Dockerfile 作为起点，来容器化基于 FrankenPHP 的 Laravel 应用：

```dockerfile
FROM dunglas/frankenphp

RUN install-php-extensions \
    pcntl
    # Add other PHP extensions here...

COPY . /app

ENTRYPOINT ["php", "artisan", "octane:frankenphp"]
```

然后，在开发过程中，你可以使用以下 Docker Compose 文件来运行应用：

```yaml
# compose.yaml
services:
  frankenphp:
    build:
      context: .
    entrypoint: php artisan octane:frankenphp --workers=1 --max-requests=1
    ports:
      - "8000:8000"
    volumes:
      - .:/app
```

如果向 `php artisan octane:start` 命令显式传递了 `--log-level` 选项，Octane 将使用 FrankenPHP 的原生日志记录器；除非另有配置，否则将生成结构化的 JSON 日志。

你可以查阅 [FrankenPHP 官方文档](https://frankenphp.dev/docs/docker/)，了解更多关于使用 Docker 运行 FrankenPHP 的信息。

<a id="frankenphp-caddyfile" name="frankenphp-caddyfile"></a>
#### 自定义 Caddyfile 配置

使用 FrankenPHP 时，你可以在启动 Octane 时通过 `--caddyfile` 选项指定自定义的 Caddyfile：

```shell
php artisan octane:start --server=frankenphp --caddyfile=/path/to/your/Caddyfile
```

这使你能够在默认设置之外自定义 FrankenPHP 的配置，例如添加自定义中间件、配置高级路由或设置自定义指令。你可以查阅 [Caddy 官方文档](https://caddyserver.com/docs/caddyfile)，了解更多关于 Caddyfile 语法和配置选项的信息。

<a id="roadrunner" name="roadrunner"></a>
### RoadRunner

[RoadRunner](https://roadrunner.dev) 由使用 Go 构建的 RoadRunner 二进制文件驱动。当你首次启动基于 RoadRunner 的 Octane 服务器时，Octane 会提示为你下载并安装 RoadRunner 二进制文件。

<a id="roadrunner-via-laravel-sail" name="roadrunner-via-laravel-sail"></a>
#### 通过 Laravel Sail 使用 RoadRunner

如果你计划使用 [Laravel Sail](/php/docs/13.x/sail) 开发应用，请运行以下命令来安装 Octane 和 RoadRunner：

```shell
./vendor/bin/sail up

./vendor/bin/sail composer require laravel/octane spiral/roadrunner-cli spiral/roadrunner-http
```

接下来，启动一个 Sail shell 并使用 `rr` 可执行文件获取最新的基于 Linux 的 RoadRunner 二进制构建版本：

```shell
./vendor/bin/sail shell

# Within the Sail shell...
./vendor/bin/rr get-binary
```

然后，在应用的 `docker-compose.yml` 文件中，向 `laravel.test` 服务定义添加 `SUPERVISOR_PHP_COMMAND` 环境变量。该环境变量包含 Sail 用来通过 Octane（而非 PHP 内置开发服务器）运行应用的命令：

```yaml
services:
  laravel.test:
    environment:
      SUPERVISOR_PHP_COMMAND: "/usr/bin/php -d variables_order=EGPCS /var/www/html/artisan octane:start --server=roadrunner --host=0.0.0.0 --rpc-port=6001 --port='${APP_PORT:-80}'" # [tl! add]
```

最后，确保 `rr` 二进制文件具有可执行权限，并构建你的 Sail 镜像：

```shell
chmod +x ./rr

./vendor/bin/sail build --no-cache
```

<a id="swoole" name="swoole"></a>
### Swoole

如果你计划使用 Swoole 应用服务器来运行你的 Laravel Octane 应用，你必须安装 Swoole PHP 扩展。通常，这可以通过 PECL 完成：

```shell
pecl install swoole
```

<a id="openswoole" name="openswoole"></a>
#### Open Swoole

如果你想使用 Open Swoole 应用服务器来运行你的 Laravel Octane 应用，你必须安装 Open Swoole PHP 扩展。通常，这可以通过 PECL 完成：

```shell
pecl install openswoole
```

将 Laravel Octane 与 Open Swoole 配合使用可提供与 Swoole 相同的功能，例如并发任务、tick 和时间间隔。

<a id="swoole-via-laravel-sail" name="swoole-via-laravel-sail"></a>
#### 通过 Laravel Sail 使用 Swoole

> [!WARNING]
> 在通过 Sail 运行 Octane 应用之前，请确保你使用的是最新版本的 Laravel Sail，并在应用根目录中执行 `./vendor/bin/sail build --no-cache`。

或者，你也可以使用 [Laravel Sail](/php/docs/13.x/sail)（Laravel 官方基于 Docker 的开发环境）来开发基于 Swoole 的 Octane 应用。Laravel Sail 默认包含 Swoole 扩展。不过，你仍需要调整 Sail 使用的 `docker-compose.yml` 文件。

首先，在应用的 `docker-compose.yml` 文件中，向 `laravel.test` 服务定义添加 `SUPERVISOR_PHP_COMMAND` 环境变量。该环境变量包含 Sail 用来通过 Octane（而非 PHP 内置开发服务器）运行应用的命令：

```yaml
services:
  laravel.test:
    environment:
      SUPERVISOR_PHP_COMMAND: "/usr/bin/php -d variables_order=EGPCS /var/www/html/artisan octane:start --server=swoole --host=0.0.0.0 --port='${APP_PORT:-80}'" # [tl! add]
```

最后，构建你的 Sail 镜像：

```shell
./vendor/bin/sail build --no-cache
```

<a id="swoole-configuration" name="swoole-configuration"></a>
#### Swoole 配置

Swoole 支持一些额外的配置选项，如有需要，你可以将它们添加到你的 `octane` 配置文件中。由于这些选项很少需要修改，因此默认配置文件中未包含它们：

```php
'swoole' => [
    'options' => [
        'log_file' => storage_path('logs/swoole_http.log'),
        'package_max_length' => 10 * 1024 * 1024,
    ],
],
```

<a id="serving-your-application" name="serving-your-application"></a>
## 运行你的应用

可以通过 `octane:start` Artisan 命令启动 Octane 服务器。默认情况下，该命令将使用应用的 `octane` 配置文件中 `server` 配置项所指定的服务器：

```shell
php artisan octane:start
```

默认情况下，Octane 会在 8000 端口启动服务器，因此你可以在浏览器中通过 `http://localhost:8000` 访问你的应用。

<a id="keeping-octane-running-in-production" name="keeping-octane-running-in-production"></a>
#### 在生产环境中保持 Octane 持续运行

如果你要将 Octane 应用部署到生产环境，应该使用 Supervisor 等进程监控工具来确保 Octane 服务器持续运行。Octane 的 Supervisor 示例配置文件可能如下所示：

```ini
[program:octane]
process_name=%(program_name)s_%(process_num)02d
command=php /home/forge/example.com/artisan octane:start --server=frankenphp --host=127.0.0.1 --port=8000
autostart=true
autorestart=true
user=forge
redirect_stderr=true
stdout_logfile=/home/forge/example.com/storage/logs/octane.log
stopwaitsecs=3600
```

<a id="serving-your-application-via-https" name="serving-your-application-via-https"></a>
### 通过 HTTPS 运行你的应用

默认情况下，通过 Octane 运行的应用生成的链接以 `http://` 为前缀。当通过 HTTPS 运行应用时，可以将应用 `config/octane.php` 配置文件中使用的 `OCTANE_HTTPS` 环境变量设置为 `true`。当此配置值设为 `true` 时，Octane 会指示 Laravel 为所有生成的链接加上 `https://` 前缀：

```php
'https' => env('OCTANE_HTTPS', false),
```

<a id="serving-your-application-via-nginx" name="serving-your-application-via-nginx"></a>
### 通过 Nginx 运行你的应用

> [!NOTE]
> 如果你尚未准备好自行管理服务器配置，或不习惯配置运行健壮的 Laravel Octane 应用所需的各种服务，不妨了解一下 [Laravel Cloud](https://cloud.laravel.com)，它提供全托管的 Laravel Octane 支持。

在生产环境中，你应该将 Octane 应用置于 Nginx 或 Apache 等传统 Web 服务器之后运行。这样做可以让 Web 服务器提供图片和样式表等静态资源服务，并管理 SSL 证书终止。

在下面的 Nginx 配置示例中，Nginx 将提供站点的静态资源服务，并将请求代理到运行在 8000 端口上的 Octane 服务器：

```nginx
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

server {
    listen 80;
    listen [::]:80;
    server_name domain.com;
    server_tokens off;
    root /home/forge/domain.com/public;

    index index.php;

    charset utf-8;

    location /index.php {
        try_files /not_exists @octane;
    }

    location / {
        try_files $uri $uri/ @octane;
    }

    location = /favicon.ico { access_log off; log_not_found off; }
    location = /robots.txt  { access_log off; log_not_found off; }

    access_log off;
    error_log  /var/log/nginx/domain.com-error.log error;

    error_page 404 /index.php;

    location @octane {
        set $suffix "";

        if ($uri = /index.php) {
            set $suffix ?$query_string;
        }

        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header Scheme $scheme;
        proxy_set_header SERVER_PORT $server_port;
        proxy_set_header REMOTE_ADDR $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;

        proxy_pass http://127.0.0.1:8000$suffix;
    }
}
```

<a id="watching-for-file-changes" name="watching-for-file-changes"></a>
### 监听文件变更

由于你的应用在 Octane 服务器启动时只加载到内存中一次，因此对应用文件的任何修改在刷新浏览器时都不会生效。例如，添加到 `routes/web.php` 文件中的路由定义在服务器重启之前不会生效。为方便开发，你可以使用 `--watch` 标志来指示 Octane 在应用中的任何文件发生变更时自动重启服务器：

```shell
php artisan octane:start --watch
```

在使用此功能之前，你应确保本地开发环境中已安装 [Node](https://nodejs.org)。此外，你还应在项目中安装 [Chokidar](https://github.com/paulmillr/chokidar) 文件监听库：

```shell
npm install --save-dev chokidar
```

你可以使用应用 `config/octane.php` 配置文件中的 `watch` 配置项来配置需要监听的目录和文件。

<a id="specifying-the-worker-count" name="specifying-the-worker-count"></a>
### 指定工作进程数量

默认情况下，Octane 会为机器提供的每个 CPU 核心启动一个应用请求工作进程。随后，当 HTTP 请求进入应用时，这些工作进程将用于处理传入的请求。在调用 `octane:start` 命令时，你可以使用 `--workers` 选项手动指定要启动的工作进程数量：

```shell
php artisan octane:start --workers=4
```

如果你使用的是 Swoole 应用服务器，还可以指定要启动多少个[「任务工作进程」](#concurrent-tasks)：

```shell
php artisan octane:start --workers=4 --task-workers=6
```

<a id="specifying-the-max-request-count" name="specifying-the-max-request-count"></a>
### 指定最大请求数

为了帮助防止偶发的内存泄漏，Octane 会在工作进程处理完 500 个请求后优雅地重启该工作进程。如需调整此数量，可以使用 `--max-requests` 选项：

```shell
php artisan octane:start --max-requests=250
```

<a id="specifying-the-max-execution-time" name="specifying-the-max-execution-time"></a>
### 指定最大执行时间

默认情况下，Laravel Octane 通过应用 `config/octane.php` 配置文件中的 `max_execution_time` 选项，为传入请求设置 30 秒的最大执行时间：

```php
'max_execution_time' => 30,
```

此设置定义了传入请求在被终止之前允许执行的最大秒数。将该值设为 `0` 将完全禁用执行时间限制。此配置选项对于处理长耗时请求（例如文件上传、数据处理或调用外部服务 API）的应用尤其有用。

> [!WARNING]
> 修改 `max_execution_time` 配置后，你必须重启 Octane 服务器才能使更改生效。

<a id="reloading-the-workers" name="reloading-the-workers"></a>
### 重载工作进程

你可以使用 `octane:reload` 命令优雅地重启 Octane 服务器的应用工作进程。通常，应在部署后执行此操作，以便将新部署的代码加载到内存中并用于处理后续请求：

```shell
php artisan octane:reload
```

<a id="stopping-the-server" name="stopping-the-server"></a>
### 停止服务器

你可以使用 `octane:stop` Artisan 命令停止 Octane 服务器：

```shell
php artisan octane:stop
```

<a id="checking-the-server-status" name="checking-the-server-status"></a>
#### 检查服务器状态

你可以使用 `octane:status` Artisan 命令检查 Octane 服务器的当前状态：

```shell
php artisan octane:status
```
<a id="dependency-injection-and-octane" name="dependency-injection-and-octane"></a>
## 依赖注入与 Octane

由于 Octane 只会启动一次你的应用，并在处理请求期间将其常驻于内存中，因此在构建应用时有几个注意事项需要考虑。例如，应用服务提供者的 `register` 和 `boot` 方法只会在请求工作进程最初启动时执行一次。在后续的请求中，将复用同一个应用实例。

鉴于这一点，在将应用服务容器或请求注入任何对象的构造函数时，你应当格外小心。如果这样做，该对象在后续请求中持有的可能是旧版本的容器或请求实例。

Octane 会在请求之间自动重置所有第一方框架状态。然而，Octane 并不总是知道如何重置由你的应用创建的全局状态。因此，你应该了解如何以对 Octane 友好的方式来构建你的应用。下面我们将讨论在使用 Octane 时最容易引发问题的几种常见情况。

<a id="container-injection" name="container-injection"></a>
### 容器注入

通常情况下，你应该避免将应用服务容器或 HTTP 请求实例注入到其他对象的构造函数中。例如，下面的绑定将整个应用服务容器注入到了一个以单例形式绑定的对象中：

```php
use App\Service;
use Illuminate\Contracts\Foundation\Application;

/**
 * Register any application services.
 */
public function register(): void
{
    $this->app->singleton(Service::class, function (Application $app) {
        return new Service($app);
    });
}
```

在此示例中，如果 `Service` 实例是在应用启动过程中解析的，容器将被注入到该服务中，并且在后续请求中，该 `Service` 实例将一直持有这个相同的容器。对于你的特定应用来说，这**可能**不会造成问题；但它可能会导致容器意外缺失在启动周期后期或后续请求中添加的绑定。

作为替代方案，你可以不再将该绑定注册为单例，或者向服务中注入一个始终解析当前容器实例的容器解析闭包：

```php
use App\Service;
use Illuminate\Container\Container;
use Illuminate\Contracts\Foundation\Application;

$this->app->bind(Service::class, function (Application $app) {
    return new Service($app);
});

$this->app->singleton(Service::class, function () {
    return new Service(fn () => Container::getInstance());
});
```

全局的 `app` 辅助函数和 `Container::getInstance()` 方法始终会返回最新版本的应用容器。

<a id="request-injection" name="request-injection"></a>
### 请求注入

通常情况下，你应该避免将应用服务容器或 HTTP 请求实例注入到其他对象的构造函数中。例如，下面的绑定将整个请求实例注入到了一个以单例形式绑定的对象中：

```php
use App\Service;
use Illuminate\Contracts\Foundation\Application;

/**
 * Register any application services.
 */
public function register(): void
{
    $this->app->singleton(Service::class, function (Application $app) {
        return new Service($app['request']);
    });
}
```

在此示例中，如果 `Service` 实例是在应用启动过程中解析的，HTTP 请求将被注入到该服务中，并且在后续请求中，该 `Service` 实例将一直持有这个相同的请求实例。因此，所有的请求头、输入数据和查询字符串数据以及其他所有请求数据都会是错误的。

作为替代方案，你可以不再将该绑定注册为单例，或者向服务中注入一个始终解析当前请求实例的请求解析闭包。或者，最推荐的做法是在运行时直接将对象所需的特定请求信息传递给该对象的某个方法：

```php
use App\Service;
use Illuminate\Contracts\Foundation\Application;

$this->app->bind(Service::class, function (Application $app) {
    return new Service($app['request']);
});

$this->app->singleton(Service::class, function (Application $app) {
    return new Service(fn () => $app['request']);
});

// Or...

$service->method($request->input('name'));
```

全局的 `request` 辅助函数始终会返回应用当前正在处理的请求，因此在你的应用中可以安全使用。

> [!NOTE]
> 在控制器方法和路由闭包上使用 `Illuminate\Http\Request` 实例作为类型提示是可以接受的。

<a id="configuration-repository-injection" name="configuration-repository-injection"></a>
### 配置仓库注入

通常情况下，你应该避免将配置仓库实例注入到其他对象的构造函数中。例如，下面的绑定将配置仓库注入到了一个以单例形式绑定的对象中：

```php
use App\Service;
use Illuminate\Contracts\Foundation\Application;

/**
 * Register any application services.
 */
public function register(): void
{
    $this->app->singleton(Service::class, function (Application $app) {
        return new Service($app->make('config'));
    });
}
```

在此示例中，如果配置值在请求之间发生变化，该服务将无法获取到新的值，因为它依赖的是最初的配置仓库实例。

作为替代方案，你可以不再将该绑定注册为单例，或者向该类注入一个配置仓库解析闭包：

```php
use App\Service;
use Illuminate\Container\Container;
use Illuminate\Contracts\Foundation\Application;

$this->app->bind(Service::class, function (Application $app) {
    return new Service($app->make('config'));
});

$this->app->singleton(Service::class, function () {
    return new Service(fn () => Container::getInstance()->make('config'));
});
```

全局的 `config` 始终会返回最新版本的配置仓库，因此在你的应用中可以安全使用。

<a id="managing-memory-leaks" name="managing-memory-leaks"></a>
### 管理内存泄漏

请记住，Octane 会在请求之间将你的应用保留在内存中；因此，向静态维护的数组添加数据会导致内存泄漏。例如，下面的控制器存在内存泄漏，因为每次对应用的请求都会不断向静态 `$data` 数组添加数据：

```php
use App\Service;
use Illuminate\Http\Request;
use Illuminate\Support\Str;

/**
 * Handle an incoming request.
 */
public function index(Request $request): array
{
    Service::$data[] = Str::random(10);

    return [
        // ...
    ];
}
```

在构建应用时，你应格外注意避免产生此类内存泄漏。建议你在本地开发期间监控应用的内存使用情况，以确保没有在应用中引入新的内存泄漏。

<a id="concurrent-tasks" name="concurrent-tasks"></a>
## 并发任务

> [!WARNING]
> 此功能需要 [Swoole](#swoole)。

使用 Swoole 时，你可以通过轻量级后台任务并发执行操作。你可以使用 Octane 的 `concurrently` 方法来实现这一点。你可以将此方法与 PHP 数组解构结合使用，以获取每个操作的结果：

```php
use App\Models\User;
use App\Models\Server;
use Laravel\Octane\Facades\Octane;

[$users, $servers] = Octane::concurrently([
    fn () => User::all(),
    fn () => Server::all(),
]);
```

由 Octane 处理的并发任务利用了 Swoole 的「任务工作进程（task workers）」，并在与传入请求完全不同的进程中执行。可用于处理并发任务的工作进程数量由 `octane:start` 命令上的 `--task-workers` 指令决定：

```shell
php artisan octane:start --workers=4 --task-workers=6
```

由于 Swoole 任务系统的限制，在调用 `concurrently` 方法时，不应提供超过 1024 个任务。

<a id="ticks-and-intervals" name="ticks-and-intervals"></a>
## 定时任务（Ticks）与间隔

> [!WARNING]
> 此功能需要 [Swoole](#swoole)。

使用 Swoole 时，你可以注册每隔指定秒数执行一次的「tick」操作。你可以通过 `tick` 方法注册「tick」回调。传递给 `tick` 方法的第一个参数应为表示该定时器名称的字符串，第二个参数应为在指定时间间隔被调用的可调用对象（callable）。

在此示例中，我们将注册一个每 10 秒调用一次的闭包。通常，`tick` 方法应在应用某个服务提供者的 `boot` 方法中调用：

```php
Octane::tick('simple-ticker', fn () => ray('Ticking...'))
    ->seconds(10);
```

使用 `immediate` 方法，你可以指示 Octane 在服务器最初启动时立即调用该 tick 回调，之后每隔 N 秒调用一次：

```php
Octane::tick('simple-ticker', fn () => ray('Ticking...'))
    ->seconds(10)
    ->immediate();
```

<a id="the-octane-cache" name="the-octane-cache"></a>
## Octane 缓存

> [!WARNING]
> 此功能需要 [Swoole](#swoole)。

使用 Swoole 时，你可以利用 Octane 缓存驱动，它提供每秒高达 200 万次操作的读写速度。因此，对于需要缓存层具备极致读写速度的应用来说，该缓存驱动是一个绝佳的选择。

该缓存驱动由 [Swoole tables](https://www.swoole.co.uk/docs/modules/swoole-table) 提供支持。存储在缓存中的所有数据都可供服务器上的所有工作进程访问。不过，当服务器重启时，缓存的数据将被清空：

```php
Cache::store('octane')->put('framework', 'Laravel', 30);
```

> [!NOTE]
> Octane 缓存允许的最大条目数可以在应用的 `octane` 配置文件中定义。

<a id="cache-intervals" name="cache-intervals"></a>
### 间隔缓存

除了 Laravel 缓存系统提供的常规方法外，Octane 缓存驱动还支持基于时间间隔的缓存。这些缓存会在指定的时间间隔自动刷新，并应在应用某个服务提供者的 `boot` 方法中注册。例如，以下缓存将每五秒刷新一次：

```php
use Illuminate\Support\Str;

Cache::store('octane')->interval('random', function () {
    return Str::random(10);
}, seconds: 5);
```

<a id="tables" name="tables"></a>
## 数据表

> [!WARNING]
> 此功能需要 [Swoole](#swoole)。

使用 Swoole 时，你可以定义并操作自定义的 [Swoole tables](https://www.swoole.co.uk/docs/modules/swoole-table)。Swoole table 具有极高的性能吞吐量，这些表中的数据可以被服务器上的所有工作进程访问。不过，当服务器重启时，表中的数据将会丢失。

数据表应在应用 `octane` 配置文件的 `tables` 配置数组中定义。配置文件中已为你预先配置了一个最多允许 1000 行的示例表。字符串列的最大长度可以通过在列类型后面指定列大小来配置，如下所示：

```php
'tables' => [
    'example:1000' => [
        'name' => 'string:1000',
        'votes' => 'int',
    ],
],
```

要访问某个数据表，可以使用 `Octane::table` 方法：

```php
use Laravel\Octane\Facades\Octane;

Octane::table('example')->set('uuid', [
    'name' => 'Nuno Maduro',
    'votes' => 1000,
]);

return Octane::table('example')->get('uuid');
```

> [!WARNING]
> Swoole table 支持的列类型包括：`string`、`int` 和 `float`。
