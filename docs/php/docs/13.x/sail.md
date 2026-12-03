# Laravel Sail

- [简介](#introduction)
- [安装与配置](#installation)
    - [重建 Sail 镜像](#rebuilding-sail-images)
    - [配置 Shell 别名](#configuring-a-shell-alias)
- [启动与停止 Sail](#starting-and-stopping-sail)
- [执行命令](#executing-sail-commands)
    - [执行 PHP 命令](#executing-php-commands)
    - [执行 Composer 命令](#executing-composer-commands)
    - [执行 Artisan 命令](#executing-artisan-commands)
    - [执行 Node / NPM 命令](#executing-node-npm-commands)
- [与数据库交互](#interacting-with-sail-databases)
    - [MySQL](#mysql)
    - [MongoDB](#mongodb)
    - [Redis](#redis)
    - [Valkey](#valkey)
    - [Meilisearch](#meilisearch)
    - [Typesense](#typesense)
- [文件存储](#file-storage)
- [运行测试](#running-tests)
    - [Laravel Dusk](#laravel-dusk)
- [预览邮件](#previewing-emails)
- [容器 CLI](#sail-container-cli)
- [PHP 版本](#sail-php-versions)
    - [额外的 PHP 扩展](#sail-php-extensions)
- [Node 版本](#sail-node-versions)
- [分享你的站点](#sharing-your-site)
- [使用 Xdebug 调试](#debugging-with-xdebug)
    - [Xdebug CLI 用法](#xdebug-cli-usage)
    - [Xdebug 浏览器用法](#xdebug-browser-usage)
- [自定义配置](#sail-customization)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Sail](https://github.com/laravel/sail) 是一个用于与 Laravel 默认 Docker 开发环境交互的轻量级命令行界面。Sail 为使用 PHP、MySQL 和 Redis 构建 Laravel 应用提供了一个极佳的起点，无需事先具备 Docker 经验。

从本质上讲，Sail 就是存储在项目根目录下的 `compose.yaml` 文件和 `sail` 脚本。`sail` 脚本提供了一个 CLI，包含用于与 `compose.yaml` 文件中定义的 Docker 容器交互的便捷方法。

Laravel Sail 支持 macOS、Linux 和 Windows（通过 [WSL2](https://docs.microsoft.com/en-us/windows/wsl/about)）。

<a id="installation" name="installation"></a>
## 安装与配置

你可以使用 Composer 包管理器安装 Sail：

```shell
composer require laravel/sail --dev
```

安装 Sail 后，你可以运行 `sail:install` Artisan 命令。该命令会将 Sail 的 `compose.yaml` 文件发布到应用程序的根目录，并在 `.env` 文件中修改连接 Docker 服务所需的环境变量：

```shell
php artisan sail:install
```

最后，你可以启动 Sail。要继续了解如何使用 Sail，请继续阅读本文档的其余部分：

```shell
./vendor/bin/sail up
```

> [!WARNING]
> 如果你使用的是 Docker Desktop for Linux，应通过执行以下命令来使用 `default` Docker 上下文：`docker context use default`。此外，如果你在容器内遇到文件权限错误，可能需要将 `SUPERVISOR_PHP_USER` 环境变量设置为 `root`。

<a id="adding-additional-services" name="adding-additional-services"></a>
#### 添加其他服务

如果你想向现有的 Sail 安装中添加其他服务，可以运行 `sail:add` Artisan 命令：

```shell
php artisan sail:add
```

<a id="using-devcontainers" name="using-devcontainers"></a>
#### 使用 Devcontainer

如果你想在 [Devcontainer](https://code.visualstudio.com/docs/remote/containers) 中进行开发，可以为 `sail:install` 命令提供 `--devcontainer` 选项。`--devcontainer` 选项会指示 `sail:install` 命令将默认的 `.devcontainer/devcontainer.json ` 文件发布到应用程序的根目录：

```shell
php artisan sail:install --devcontainer
```

<a id="rebuilding-sail-images" name="rebuilding-sail-images"></a>
### 重建 Sail 镜像

有时你可能希望完全重建 Sail 镜像，以确保镜像中的所有软件包和软件都是最新的。你可以使用 `build` 命令来完成此操作：

```shell
docker compose down -v

sail build --no-cache

sail up
```

<a id="configuring-a-shell-alias" name="configuring-a-shell-alias"></a>
### 配置 Shell 别名

默认情况下，Sail 命令是通过所有新 Laravel 应用程序中自带的 `vendor/bin/sail` 脚本来调用的：

```shell
./vendor/bin/sail up
```

不过，为了避免每次执行 Sail 命令都要重复输入 `vendor/bin/sail`，你可能希望配置一个 Shell 别名，以便更轻松地执行 Sail 命令：

```shell
alias sail='sh $([ -f sail ] && echo sail || echo vendor/bin/sail)'
```

为确保该别名始终可用，你可以将其添加到主目录下的 Shell 配置文件（例如 `~/.zshrc` 或 `~/.bashrc`）中，然后重启 Shell。

配置好 Shell 别名后，你只需输入 `sail` 即可执行 Sail 命令。本文档其余部分的示例都将假定你已经配置了此别名：

```shell
sail up
```

<a id="starting-and-stopping-sail" name="starting-and-stopping-sail"></a>
## 启动与停止 Sail

Laravel Sail 的 `compose.yaml` 文件定义了多个协同工作的 Docker 容器，以帮助你构建 Laravel 应用。这些容器中的每一个都是 `compose.yaml` 文件 `services` 配置中的一个条目。`laravel.test` 容器是用于为你的应用程序提供服务的主应用容器。

在启动 Sail 之前，你应确保本地计算机上没有运行其他 Web 服务器或数据库。要启动应用程序的 `compose.yaml` 文件中定义的所有 Docker 容器，你应该执行 `up` 命令：

```shell
sail up
```

要在后台启动所有 Docker 容器，你可以以“分离（detached）”模式启动 Sail：

```shell
sail up -d
```

启动应用程序的容器后，你可以在 Web 浏览器中通过 http://localhost 访问项目。

要停止所有容器，你只需按下 Control + C 即可停止容器运行。或者，如果容器正在后台运行，你可以使用 `stop` 命令：

```shell
sail stop
```

<a id="executing-sail-commands" name="executing-sail-commands"></a>
## 执行命令

使用 Laravel Sail 时，你的应用程序在 Docker 容器内运行，并与本地计算机隔离。不过，Sail 提供了一种便捷的方式来针对你的应用程序运行各种命令，例如任意 PHP 命令、Artisan 命令、Composer 命令以及 Node / NPM 命令。

**在阅读 Laravel 文档时，你经常会看到未提及 Sail 的 Composer、Artisan 和 Node / NPM 命令示例。** 这些示例假定这些工具已安装在你的本地计算机上。如果你使用 Sail 作为本地 Laravel 开发环境，则应使用 Sail 来执行这些命令：

```shell
# Running Artisan commands locally...
php artisan queue:work

# Running Artisan commands within Laravel Sail...
sail artisan queue:work
```

<a id="executing-php-commands" name="executing-php-commands"></a>
### 执行 PHP 命令

可以使用 `php` 命令来执行 PHP 命令。当然，这些命令将使用为你的应用程序配置的 PHP 版本来执行。要了解有关 Laravel Sail 可用 PHP 版本的更多信息，请参阅 [PHP 版本文档](#sail-php-versions)：

```shell
sail php --version

sail php script.php
```

<a id="executing-composer-commands" name="executing-composer-commands"></a>
### 执行 Composer 命令

可以使用 `composer` 命令来执行 Composer 命令。Laravel Sail 的应用容器中已经包含了 Composer 安装：

```shell
sail composer require laravel/sanctum
```

<a id="executing-artisan-commands" name="executing-artisan-commands"></a>
### 执行 Artisan 命令

可以使用 `artisan` 命令来执行 Laravel Artisan 命令：

```shell
sail artisan queue:work
```

<a id="executing-node-npm-commands" name="executing-node-npm-commands"></a>
### 执行 Node / NPM 命令

可以使用 `node` 命令执行 Node 命令，同时可以使用 `npm` 命令执行 NPM 命令：

```shell
sail node --version

sail npm run dev
```

如果你愿意，也可以使用 Yarn 代替 NPM：

```shell
sail yarn
```

<a id="interacting-with-sail-databases" name="interacting-with-sail-databases"></a>
## 与数据库交互

<a id="mysql" name="mysql"></a>
### MySQL

你可能已经注意到，应用程序的 `compose.yaml` 文件中包含一个 MySQL 容器条目。该容器使用 [Docker 卷（volume）](https://docs.docker.com/storage/volumes/)，因此即使在停止和重启容器时，存储在数据库中的数据也会持久化保留。

此外，MySQL 容器首次启动时，会为你创建两个数据库。第一个数据库以你的 `DB_DATABASE` 环境变量的值命名，用于你的本地开发。第二个是名为 `testing` 的专用测试数据库，用于确保你的测试不会干扰你的开发数据。

启动容器后，你可以通过将应用程序 `.env` 文件中的 `DB_HOST` 环境变量设置为 `mysql`，在应用程序中连接到 MySQL 实例。

要从本地计算机连接到应用程序的 MySQL 数据库，你可以使用图形化数据库管理应用程序，例如 [TablePlus](https://tableplus.com)。默认情况下，MySQL 数据库可通过 `localhost` 的 3306 端口访问，访问凭据对应于你的 `DB_USERNAME` 和 `DB_PASSWORD` 环境变量的值。或者，你也可以作为 `root` 用户连接，该用户同样使用 `DB_PASSWORD` 环境变量的值作为密码。

<a id="mongodb" name="mongodb"></a>
### MongoDB

如果你在安装 Sail 时选择安装了 [MongoDB](https://www.mongodb.com/) 服务，应用程序的 `compose.yaml` 文件将包含一个 [MongoDB Atlas Local](https://www.mongodb.com/docs/atlas/cli/current/atlas-cli-local-cloud/) 容器条目，该容器提供了带有 [Search Indexes](https://www.mongodb.com/docs/atlas/atlas-search/) 等 Atlas 功能的 MongoDB 文档数据库。该容器使用 [Docker 卷（volume）](https://docs.docker.com/storage/volumes/)，因此即使在停止和重启容器时，存储在数据库中的数据也会持久化保留。

启动容器后，你可以通过将应用程序 `.env` 文件中的 `MONGODB_URI` 环境变量设置为 `mongodb://mongodb:27017`，在应用程序中连接到 MongoDB 实例。默认情况下身份验证处于禁用状态，但你可以在启动 `mongodb` 容器之前设置 `MONGODB_USERNAME` 和 `MONGODB_PASSWORD` 环境变量来启用身份验证。然后，将凭据添加到连接字符串中：

```ini
MONGODB_USERNAME=user
MONGODB_PASSWORD=laravel
MONGODB_URI=mongodb://${MONGODB_USERNAME}:${MONGODB_PASSWORD}@mongodb:27017
```

为了将 MongoDB 无缝集成到你的应用程序中，你可以安装[由 MongoDB 维护的官方扩展包](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/)。

要从本地计算机连接到应用程序的 MongoDB 数据库，你可以使用图形化界面工具，例如 [Compass](https://www.mongodb.com/products/tools/compass)。默认情况下，MongoDB 数据库可通过 `localhost` 的 `27017` 端口访问。

<a id="redis" name="redis"></a>
### Redis

应用程序的 `compose.yaml` 文件中还包含一个 [Redis](https://redis.io) 容器条目。该容器使用 [Docker 卷（volume）](https://docs.docker.com/storage/volumes/)，因此即使在停止和重启容器时，存储在 Redis 实例中的数据也会持久化保留。启动容器后，你可以通过将应用程序 `.env` 文件中的 `REDIS_HOST` 环境变量设置为 `redis`，在应用程序中连接到 Redis 实例。

要从本地计算机连接到应用程序的 Redis 数据库，你可以使用图形化数据库管理应用程序，例如 [TablePlus](https://tableplus.com)。默认情况下，Redis 数据库可通过 `localhost` 的 6379 端口访问。

<a id="valkey" name="valkey"></a>
### Valkey

如果你在安装 Sail 时选择安装了 Valkey 服务，应用程序的 `compose.yaml` 文件将包含一个 [Valkey](https://valkey.io/) 容器条目。该容器使用 [Docker 卷（volume）](https://docs.docker.com/storage/volumes/)，因此即使在停止和重启容器时，存储在 Valkey 实例中的数据也会持久化保留。你可以通过将应用程序 `.env` 文件中的 `REDIS_HOST` 环境变量设置为 `valkey`，在应用程序中连接到此容器。

要从本地计算机连接到应用程序的 Valkey 数据库，你可以使用图形化数据库管理应用程序，例如 [TablePlus](https://tableplus.com)。默认情况下，Valkey 数据库可通过 `localhost` 的 6379 端口访问。

<a id="meilisearch" name="meilisearch"></a>
### Meilisearch

如果你在安装 Sail 时选择安装了 [Meilisearch](https://www.meilisearch.com) 服务，应用程序的 `compose.yaml` 文件将包含一个用于此强大搜索引擎的条目，它已与 [Laravel Scout](/php/docs/13.x/scout) 集成。启动容器后，你可以通过将 `MEILISEARCH_HOST` 环境变量设置为 `http://meilisearch:7700`，在应用程序中连接到 Meilisearch 实例。

在本地计算机上，你可以通过在 Web 浏览器中访问 `http://localhost:7700` 来打开 Meilisearch 的基于 Web 的管理面板。

<a id="typesense" name="typesense"></a>
### Typesense

如果你在安装 Sail 时选择安装了 [Typesense](https://typesense.org) 服务，应用程序的 `compose.yaml` 文件将包含一个用于此闪电般快速的开源搜索引擎的条目，它已与 [Laravel Scout](/php/docs/13.x/scout#typesense) 原生集成。启动容器后，你可以通过设置以下环境变量在应用程序中连接到 Typesense 实例：

```ini
TYPESENSE_HOST=typesense
TYPESENSE_PORT=8108
TYPESENSE_PROTOCOL=http
TYPESENSE_API_KEY=xyz
```

在本地计算机上，你可以通过 `http://localhost:8108` 访问 Typesense 的 API。

<a id="file-storage" name="file-storage"></a>
## 文件存储

如果你计划在生产环境中运行应用程序时使用 Amazon S3 存储文件，你可能希望在安装 Sail 时安装 [RustFS](https://rustfs.com) 服务。RustFS 提供了一个与 S3 兼容的 API，使你可以使用 Laravel 的 `s3` 文件存储驱动在本地进行开发，而无需在生产环境的 S3 中创建“测试”存储桶。如果你在安装 Sail 时选择安装 RustFS，系统会将一个 RustFS 配置部分添加到应用程序的 `compose.yaml` 文件中。

默认情况下，应用程序的 `filesystems` 配置文件中已经包含一个针对 `s3` 磁盘的配置。除了使用该磁盘与 Amazon S3 交互之外，你还可以通过简单地修改控制其配置的相关环境变量，用它来与任何兼容 S3 的文件存储服务（例如 RustFS）进行交互。例如，当使用 RustFS 时，你的文件系统环境变量配置应定义如下：

```ini
FILESYSTEM_DISK=s3
AWS_ACCESS_KEY_ID=sail
AWS_SECRET_ACCESS_KEY=password
AWS_DEFAULT_REGION=us-east-1
AWS_BUCKET=local
AWS_ENDPOINT=http://rustfs:9000
AWS_USE_PATH_STYLE_ENDPOINT=true
```
<a id="running-tests" name="running-tests"></a>
## 运行测试

Laravel 开箱即提供了出色的测试支持，你可以使用 Sail 的 `test` 命令来运行应用的[功能测试和单元测试](/php/docs/13.x/testing)。Pest / PHPUnit 接受的任何 CLI 选项也可以传递给 `test` 命令：

```shell
sail test

sail test --group orders
```

Sail 的 `test` 命令等同于运行 `test` Artisan 命令：

```shell
sail artisan test
```

默认情况下，Sail 会创建一个专用的 `testing` 数据库，以便你的测试不会干扰数据库当前的状态。在默认的 Laravel 安装中，Sail 还会配置你的 `phpunit.xml` 文件，使其在执行测试时使用该数据库：

```xml
<env name="DB_DATABASE" value="testing"/>
```

<a id="laravel-dusk" name="laravel-dusk"></a>
### Laravel Dusk

[Laravel Dusk](/php/docs/13.x/dusk) 提供了富有表现力且易于使用的浏览器自动化和测试 API。借助 Sail，你无需在本地计算机上安装 Selenium 或其他工具即可运行这些测试。要开始使用，请在应用的 `compose.yaml` 文件中取消 Selenium 服务的注释：

```yaml
selenium:
    image: 'selenium/standalone-chrome'
    extra_hosts:
      - 'host.docker.internal:host-gateway'
    volumes:
        - '/dev/shm:/dev/shm'
    networks:
        - sail
```

接下来，请确保应用 `compose.yaml` 文件中的 `laravel.test` 服务包含指向 `selenium` 的 `depends_on` 条目：

```yaml
depends_on:
    - mysql
    - redis
    - selenium
```

最后，你可以通过启动 Sail 并运行 `dusk` 命令来运行你的 Dusk 测试套件：

```shell
sail dusk
```

<a id="selenium-on-apple-silicon" name="selenium-on-apple-silicon"></a>
#### Apple Silicon 上的 Selenium

如果你的本地机器搭载了 Apple Silicon 芯片，你的 `selenium` 服务必须使用 `selenium/standalone-chromium` 镜像：

```yaml
selenium:
    image: 'selenium/standalone-chromium'
    extra_hosts:
        - 'host.docker.internal:host-gateway'
    volumes:
        - '/dev/shm:/dev/shm'
    networks:
        - sail
```

<a id="previewing-emails" name="previewing-emails"></a>
## 预览邮件

Laravel Sail 默认的 `compose.yaml` 文件中包含 [Mailpit](https://github.com/axllent/mailpit) 的服务条目。Mailpit 会在本地开发期间拦截应用发送的电子邮件，并提供一个方便的 Web 界面，以便你在浏览器中预览邮件内容。使用 Sail 时，Mailpit 的默认主机为 `mailpit`，并可通过 1025 端口访问：

```ini
MAIL_HOST=mailpit
MAIL_PORT=1025
MAIL_ENCRYPTION=null
```

当 Sail 运行时，你可以通过以下地址访问 Mailpit Web 界面：http://localhost:8025

如果你在安装 Sail 时选择了安装 [Mailtrap Local](https://github.com/mailtrap/mailtrap-local) 服务，或者之后使用 `sail:add` Artisan 命令添加了该服务，那么应用的 `compose.yaml` 文件中将包含该邮件捕获工具的条目。Mailtrap Local 的默认主机为 `mailtrap-local`，并可通过 3535 端口访问：

```ini
MAIL_HOST=mailtrap-local
MAIL_PORT=3535
```

当 Sail 运行时，你可以通过以下地址访问 Mailtrap Local Web 界面：http://localhost:3550

<a id="sail-container-cli" name="sail-container-cli"></a>
## 容器 CLI

有时你可能希望在应用容器内启动一个 Bash 会话。你可以使用 `shell` 命令连接到应用的容器，从而查看其文件和已安装的服务，并在容器内执行任意 shell 命令：

```shell
sail shell

sail root-shell
```

要启动新的 [Laravel Tinker](https://github.com/laravel/tinker) 会话，你可以执行 `tinker` 命令：

```shell
sail tinker
```

<a id="sail-php-versions" name="sail-php-versions"></a>
## PHP 版本

Sail 目前支持通过 PHP 8.5、8.4、8.3、8.2、8.1 或 PHP 8.0 来为你的应用提供服务。Sail 当前默认使用的 PHP 版本为 PHP 8.5。要更改用于为应用提供服务的 PHP 版本，你应当更新应用 `compose.yaml` 文件中 `laravel.test` 容器的 `build` 定义：

```yaml
# PHP 8.5
context: ./vendor/laravel/sail/runtimes/8.5

# PHP 8.4
context: ./vendor/laravel/sail/runtimes/8.4

# PHP 8.3
context: ./vendor/laravel/sail/runtimes/8.3

# PHP 8.2
context: ./vendor/laravel/sail/runtimes/8.2

# PHP 8.1
context: ./vendor/laravel/sail/runtimes/8.1

# PHP 8.0
context: ./vendor/laravel/sail/runtimes/8.0
```

此外，你可能还希望更新 `image` 名称，以反映应用当前使用的 PHP 版本。该选项同样定义在应用的 `compose.yaml` 文件中：

```yaml
image: sail-8.2/app
```

更新应用的 `compose.yaml` 文件后，你应当重新构建容器镜像：

```shell
sail build --no-cache

sail up
```

<a id="sail-php-extensions" name="sail-php-extensions"></a>
### 额外的 PHP 扩展

Sail 的运行时镜像包含一组常用的 PHP 扩展。如果你的应用需要额外的扩展，可以在应用的 `compose.yaml` 文件中为 `laravel.test` 服务添加一个以空格分隔的 `PHP_EXTENSIONS` 构建参数，从而在构建镜像时安装它们：

```yaml
build:
    args:
        WWWGROUP: '${WWWGROUP}'
        PHP_EXTENSIONS: 'gmp imagick'
```

更新应用的 `compose.yaml` 文件后，你应当重新构建容器镜像。

<a id="sail-node-versions" name="sail-node-versions"></a>
## Node 版本

Sail 默认安装 Node 24。要更改构建镜像时安装的 Node 版本，你可以更新应用 `compose.yaml` 文件中 `laravel.test` 服务的 `build.args` 定义：

```yaml
build:
    args:
        WWWGROUP: '${WWWGROUP}'
        NODE_VERSION: '18'
```

更新应用的 `compose.yaml` 文件后，你应当重新构建容器镜像：

```shell
sail build --no-cache

sail up
```

<a id="sharing-your-site" name="sharing-your-site"></a>
## 共享你的站点

有时你可能需要公开共享你的站点，以便让同事预览你的站点，或测试与你的应用的 webhook 集成。要共享你的站点，可以使用 `share` 命令。执行此命令后，系统会为你分配一个随机的 `laravel-sail.site` URL，供你用于访问你的应用：

```shell
sail share
```

通过 `share` 命令共享站点时，你应当在应用的 `bootstrap/app.php` 文件中使用 `trustProxies` 中间件方法配置应用的可信代理。否则，`url` 和 `route` 等 URL 生成辅助函数将无法确定在生成 URL 时应当使用的正确 HTTP 主机：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->trustProxies(at: '*');
})
```

如果你想为共享站点指定子域名，可以在执行 `share` 命令时提供 `subdomain` 选项：

```shell
sail share --subdomain=my-sail-site
```

> [!NOTE]
> `share` 命令由 [BeyondCode](https://beyondco.de) 推出的开源内网穿透服务 [Expose](https://github.com/beyondcode/expose) 提供支持。

<a id="debugging-with-xdebug" name="debugging-with-xdebug"></a>
## 使用 Xdebug 进行调试

Laravel Sail 的 Docker 配置内置了对 [Xdebug](https://xdebug.org/) 的支持，它是一款流行且功能强大的 PHP 调试器。要启用 Xdebug，请确保你已经[发布了 Sail 配置](#sail-customization)。然后，将以下变量添加到应用的 `.env` 文件中以配置 Xdebug：

```ini
SAIL_XDEBUG_MODE=develop,debug,coverage
```

接下来，请确保已发布的 `php.ini` 文件包含以下配置，以便在指定模式下激活 Xdebug：

```ini
[xdebug]
xdebug.mode=${XDEBUG_MODE}
```

修改 `php.ini` 文件后，请记得重新构建 Docker 镜像，以使你对 `php.ini` 文件所做的更改生效：

```shell
sail build --no-cache
```

#### Linux 主机 IP 配置

在内部，`XDEBUG_CONFIG` 环境变量被定义为 `client_host=host.docker.internal`，以便为 Mac 和 Windows（WSL2）正确配置 Xdebug。如果你的本地机器运行的是 Linux 且使用的是 Docker 20.10+，则 `host.docker.internal` 已可用，无需手动配置。

对于低于 20.10 的 Docker 版本，Linux 上不支持 `host.docker.internal`，你需要手动定义主机 IP。为此，请在 `compose.yaml` 文件中定义一个自定义网络，为容器配置静态 IP：

```yaml
networks:
  custom_network:
    ipam:
      config:
        - subnet: 172.20.0.0/16

services:
  laravel.test:
    networks:
      custom_network:
        ipv4_address: 172.20.0.2
```

设置好静态 IP 后，请在应用的 .env 文件中定义 SAIL_XDEBUG_CONFIG 变量：

```ini
SAIL_XDEBUG_CONFIG="client_host=172.20.0.2"
```

<a id="xdebug-cli-usage" name="xdebug-cli-usage"></a>
### Xdebug CLI 用法

可以使用 `sail debug` 命令在运行 Artisan 命令时启动调试会话：

```shell
# Run an Artisan command without Xdebug...
sail artisan migrate

# Run an Artisan command with Xdebug...
sail debug migrate
```

<a id="xdebug-browser-usage" name="xdebug-browser-usage"></a>
### Xdebug 浏览器用法

要在通过 Web 浏览器与应用交互的同时调试应用，请按照 [Xdebug 提供的说明](https://xdebug.org/docs/step_debug#web-application)从 Web 浏览器发起 Xdebug 会话。

如果你使用的是 PhpStorm，请查阅 JetBrains 关于[零配置调试](https://www.jetbrains.com/help/phpstorm/zero-configuration-debugging.html)的文档。

> [!WARNING]
> Laravel Sail 依赖 `artisan serve` 来为你的应用提供服务。`artisan serve` 命令从 Laravel 8.53.0 版本开始才接受 `XDEBUG_CONFIG` 和 `XDEBUG_MODE` 变量。更早版本的 Laravel（8.52.0 及以下版本）不支持这些变量，因此无法接受调试连接。

<a id="sail-customization" name="sail-customization"></a>
## 自定义

由于 Sail 本质上就是 Docker，你可以自由地自定义其中的几乎所有内容。要发布 Sail 自带的 Dockerfile，可以执行 `sail:publish` 命令：

```shell
sail artisan sail:publish
```

运行此命令后，Laravel Sail 使用的 Dockerfile 及其他配置文件将被放置在应用根目录下的 `docker` 目录中。自定义你的 Sail 安装后，你可能希望在应用的 `compose.yaml` 文件中更改应用容器的镜像名称。完成更改后，请使用 `build` 命令重新构建应用容器。如果你在同一台机器上使用 Sail 开发多个 Laravel 应用，为应用镜像指定一个唯一名称尤为重要：

```shell
sail build --no-cache
```
