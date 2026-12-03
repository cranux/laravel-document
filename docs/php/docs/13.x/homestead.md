# Laravel Homestead

- [简介](#introduction)
- [安装与设置](#installation-and-setup)
    - [第一步](#first-steps)
    - [配置 Homestead](#configuring-homestead)
    - [配置 Nginx 站点](#configuring-nginx-sites)
    - [配置服务](#configuring-services)
    - [启动 Vagrant Box](#launching-the-vagrant-box)
    - [按项目安装](#per-project-installation)
    - [安装可选功能](#installing-optional-features)
    - [别名](#aliases)
- [更新 Homestead](#updating-homestead)
- [日常使用](#daily-usage)
    - [通过 SSH 连接](#connecting-via-ssh)
    - [添加更多站点](#adding-additional-sites)
    - [环境变量](#environment-variables)
    - [端口](#ports)
    - [PHP 版本](#php-versions)
    - [连接数据库](#connecting-to-databases)
    - [数据库备份](#database-backups)
    - [配置 Cron 计划任务](#configuring-cron-schedules)
    - [配置 Mailpit](#configuring-mailpit)
    - [配置 Minio](#configuring-minio)
    - [Laravel Dusk](#laravel-dusk)
    - [共享环境](#sharing-your-environment)
- [调试与性能分析](#debugging-and-profiling)
    - [使用 Xdebug 调试 Web 请求](#debugging-web-requests)
    - [调试 CLI 应用](#debugging-cli-applications)
    - [使用 Blackfire 分析应用性能](#profiling-applications-with-blackfire)
- [网络接口](#network-interfaces)
- [扩展 Homestead](#extending-homestead)
- [特定提供程序设置](#provider-specific-settings)
    - [VirtualBox](#provider-specific-virtualbox)

<a id="introduction" name="introduction"></a>
## 简介

> [!WARNING]
> Laravel Homestead 是一个不再积极维护的旧版软件包。可以使用 [Laravel Sail](/php/docs/13.x/sail) 作为现代替代方案。

Laravel 致力于让整个 PHP 开发体验变得愉悦，包括你的本地开发环境。[Laravel Homestead](https://github.com/laravel/homestead) 是一个官方预打包的 Vagrant box，为你提供了一个出色的开发环境，无需在本地计算机上安装 PHP、Web 服务器或任何其他服务器软件。

[Vagrant](https://www.vagrantup.com) 提供了一种简单、优雅的方式来管理和配置虚拟机。Vagrant box 完全是可销毁重建的。如果出现任何问题，你可以在几分钟内销毁并重新创建该 box！

Homestead 可在任何 Windows、macOS 或 Linux 系统上运行，并包含 Nginx、PHP、MySQL、PostgreSQL、Redis、Memcached、Node 以及开发出色 Laravel 应用所需的全部其他软件。

> [!WARNING]
> 如果你使用的是 Windows，可能需要启用硬件虚拟化（VT-x）。通常可以通过 BIOS 启用它。如果你在 UEFI 系统上使用 Hyper-V，可能还需要禁用 Hyper-V 才能访问 VT-x。

<a id="included-software" name="included-software"></a>
### 内置软件

<div id="software-list" markdown="1">

- Ubuntu 22.04
- Git
- PHP 8.3
- PHP 8.2
- PHP 8.1
- PHP 8.0
- PHP 7.4
- PHP 7.3
- PHP 7.2
- PHP 7.1
- PHP 7.0
- PHP 5.6
- Nginx
- MySQL 8.0
- lmm
- Sqlite3
- PostgreSQL 15
- Composer
- Docker
- Node（含 Yarn、Bower、Grunt 和 Gulp）
- Redis
- Memcached
- Beanstalkd
- Mailpit
- avahi
- ngrok
- Xdebug
- XHProf / Tideways / XHGui
- wp-cli

</div>

<a id="optional-software" name="optional-software"></a>
### 可选软件

<div id="software-list" markdown="1">

- Apache
- Blackfire
- Cassandra
- Chronograf
- CouchDB
- Crystal 与 Lucky 框架
- Elasticsearch
- EventStoreDB
- Flyway
- Gearman
- Go
- Grafana
- InfluxDB
- Logstash
- MariaDB
- Meilisearch
- MinIO
- MongoDB
- Neo4j
- Oh My Zsh
- Open Resty
- PM2
- Python
- R
- RabbitMQ
- Rust
- RVM（Ruby 版本管理器）
- Solr
- TimescaleDB
- Trader <small>（PHP 扩展）</small>
- Webdriver 与 Laravel Dusk 工具集

</div>

<a id="installation-and-setup" name="installation-and-setup"></a>
## 安装与设置

<a id="first-steps" name="first-steps"></a>
### 第一步

在启动 Homestead 环境之前，你必须安装 [Vagrant](https://developer.hashicorp.com/vagrant/downloads) 以及以下受支持的提供程序（Provider）之一：

- [VirtualBox 6.1.x](https://www.virtualbox.org/wiki/Download_Old_Builds_6_1)
- [Parallels](https://www.parallels.com/products/desktop/)

所有这些软件包都为常见操作系统提供了易于使用的可视化安装程序。

要使用 Parallels 提供程序，你需要安装 [Parallels Vagrant 插件](https://github.com/Parallels/vagrant-parallels)。该插件是免费的。

<a id="installing-homestead" name="installing-homestead"></a>
#### 安装 Homestead

你可以通过将 Homestead 仓库克隆到宿主机来安装 Homestead。建议将仓库克隆到用户主（home）目录下的 `Homestead` 文件夹中，因为 Homestead 虚拟机将作为你所有 Laravel 应用的宿主环境。在本文档中，我们将该目录称为你的“Homestead 目录”：

```shell
git clone https://github.com/laravel/homestead.git ~/Homestead
```

克隆 Laravel Homestead 仓库后，你应该检出 `release` 分支。该分支始终包含最新的 Homestead 稳定版本：

```shell
cd ~/Homestead

git checkout release
```

接下来，在 Homestead 目录中执行 `bash init.sh` 命令来创建 `Homestead.yaml` 配置文件。你将在 `Homestead.yaml` 文件中配置 Homestead 安装的所有设置。该文件会放置在 Homestead 目录中：

```shell
# macOS / Linux...
bash init.sh

# Windows...
init.bat
```

<a id="configuring-homestead" name="configuring-homestead"></a>
### 配置 Homestead

<a id="setting-your-provider" name="setting-your-provider"></a>
#### 设置提供程序

`Homestead.yaml` 文件中的 `provider` 键用于指定应使用的 Vagrant 提供程序：`virtualbox` 或 `parallels`：

    provider: virtualbox

> [!WARNING]
> 如果你使用的是 Apple Silicon，则必须使用 Parallels 提供程序。

<a id="configuring-shared-folders" name="configuring-shared-folders"></a>
#### 配置共享文件夹

`Homestead.yaml` 文件中的 `folders` 属性列出了你希望与 Homestead 环境共享的所有文件夹。当这些文件夹中的文件发生更改时，它们将在本地计算机与 Homestead 虚拟环境之间保持同步。你可以根据需要配置任意数量的共享文件夹：

```yaml
folders:
    - map: ~/code/project1
      to: /home/vagrant/project1
```

> [!WARNING]
> Windows 用户不应使用 `~/` 路径语法，而应使用项目的完整路径，例如 `C:\Users\user\Code\project1`。

你应该始终将单个应用映射到各自的文件夹映射中，而不是映射一个包含你所有应用的单个大目录。当你映射一个文件夹时，虚拟机必须跟踪该文件夹中*每一个*文件的所有磁盘 I/O。如果文件夹中包含大量文件，性能可能会下降：

```yaml
folders:
    - map: ~/code/project1
      to: /home/vagrant/project1
    - map: ~/code/project2
      to: /home/vagrant/project2
```

> [!WARNING]
> 使用 Homestead 时切勿挂载 `.`（当前目录）。这会导致 Vagrant 无法将当前文件夹映射到 `/vagrant`，从而破坏可选功能并在配置环境（provisioning）时引发意外结果。

要启用 [NFS](https://developer.hashicorp.com/vagrant/docs/synced-folders/nfs)，你可以向文件夹映射中添加 `type` 选项：

```yaml
folders:
    - map: ~/code/project1
      to: /home/vagrant/project1
      type: "nfs"
```

> [!WARNING]
> 在 Windows 上使用 NFS 时，建议安装 [vagrant-winnfsd](https://github.com/winnfsd/vagrant-winnfsd) 插件。该插件将为 Homestead 虚拟机内的文件和目录维护正确的用户/组权限。

你还可以通过在 `options` 键下列出选项，来传递 Vagrant 的[同步文件夹（Synced Folders）](https://developer.hashicorp.com/vagrant/docs/synced-folders/basic_usage)所支持的任何选项：

```yaml
folders:
    - map: ~/code/project1
      to: /home/vagrant/project1
      type: "rsync"
      options:
          rsync__args: ["--verbose", "--archive", "--delete", "-zz"]
          rsync__exclude: ["node_modules"]
```

<a id="configuring-nginx-sites" name="configuring-nginx-sites"></a>
### 配置 Nginx 站点

不熟悉 Nginx？没关系。`Homestead.yaml` 文件的 `sites` 属性允许你轻松地将“域名”映射到 Homestead 环境中的某个文件夹。`Homestead.yaml` 文件中包含了一个示例站点配置。同样，你可以根据需要向 Homestead 环境添加任意数量的站点。Homestead 可以为你正在开发的每一个 Laravel 应用提供便捷的虚拟化环境：

```yaml
sites:
    - map: homestead.test
      to: /home/vagrant/project1/public
```

如果在配置（provisioning）Homestead 虚拟机之后修改了 `sites` 属性，你应该在终端中执行 `vagrant reload --provision` 命令来更新虚拟机上的 Nginx 配置。

> [!WARNING]
> Homestead 脚本在构建时已尽可能保持幂等性。但是，如果在配置过程中遇到问题，你可以通过执行 `vagrant destroy && vagrant up` 命令来销毁并重建虚拟机。

<a id="hostname-resolution" name="hostname-resolution"></a>
#### 主机名解析

Homestead 使用 `mDNS` 发布主机名以实现自动主机解析。如果你在 `Homestead.yaml` 文件中设置了 `hostname: homestead`，则可以通过 `homestead.local` 访问该主机。macOS、iOS 和 Linux 桌面发行版默认包含 `mDNS` 支持。如果你使用的是 Windows，则必须安装 [Bonjour Print Services for Windows](https://support.apple.com/kb/DL999?viewlocale=en_US&locale=en_US)。

自动主机名解析最适合[按项目安装](#per-project-installation)的 Homestead。如果你在单个 Homestead 实例上托管多个站点，可以将 Web 站点的“域名”添加到本地计算机的 `hosts` 文件中。`hosts` 文件会将针对你 Homestead 站点的请求重定向到 Homestead 虚拟机。在 macOS 和 Linux 上，该文件位于 `/etc/hosts`。在 Windows 上，该文件位于 `C:\Windows\System32\drivers\etc\hosts`。添加到该文件中的内容如下所示：

```text
192.168.56.56  homestead.test
```

确保列出的 IP 地址与你在 `Homestead.yaml` 文件中设置的 IP 地址一致。将域名添加到 `hosts` 文件并启动 Vagrant box 后，你就可以通过 Web 浏览器访问该站点了：

```shell
http://homestead.test
```

<a id="configuring-services" name="configuring-services"></a>
### 配置服务

Homestead 默认会启动多项服务；不过，你可以在配置阶段自定义启用或禁用哪些服务。例如，你可以通过修改 `Homestead.yaml` 文件中的 `services` 选项来启用 PostgreSQL 并禁用 MySQL：

```yaml
services:
    - enabled:
        - "postgresql"
    - disabled:
        - "mysql"
```

指定的服务将根据它们在 `enabled` 和 `disabled` 指令中的顺序来启动或停止。

<a id="launching-the-vagrant-box" name="launching-the-vagrant-box"></a>
### 启动 Vagrant Box

根据需要编辑好 `Homestead.yaml` 后，在 Homestead 目录中运行 `vagrant up` 命令。Vagrant 将启动虚拟机并自动配置你的共享文件夹和 Nginx 站点。

要销毁虚拟机，可以使用 `vagrant destroy` 命令。

<a id="per-project-installation" name="per-project-installation"></a>
### 按项目安装

与其全局安装 Homestead 并在所有项目中共享同一个 Homestead 虚拟机，你也可以为自己管理的每个项目单独配置一个 Homestead 实例。如果你希望随项目一起分发一个 `Vagrantfile`，让其他项目协作者在克隆项目仓库后能够立即执行 `vagrant up`，那么按项目安装 Homestead 会非常有用。

你可以使用 Composer 包管理器将 Homestead 安装到你的项目中：

```shell
composer require laravel/homestead --dev
```

安装 Homestead 后，调用 Homestead 的 `make` 命令为你的项目生成 `Vagrantfile` 和 `Homestead.yaml` 文件。这些文件将被放置在项目的根目录中。`make` 命令会自动配置 `Homestead.yaml` 文件中的 `sites` 和 `folders` 指令：

```shell
# macOS / Linux...
php vendor/bin/homestead make

# Windows...
vendor\\bin\\homestead make
```

接下来，在终端中运行 `vagrant up` 命令，并在浏览器中访问 `http://homestead.test` 来查看你的项目。请记住，如果你没有使用自动[主机名解析](#hostname-resolution)，仍然需要在 `/etc/hosts` 文件中为 `homestead.test` 或你选择的域名添加一条记录。

<a id="installing-optional-features" name="installing-optional-features"></a>
### 安装可选功能

可选软件通过 `Homestead.yaml` 文件中的 `features` 选项进行安装。大多数功能可以使用布尔值启用或禁用，而部分功能则支持多个配置选项：

```yaml
features:
    - blackfire:
        server_id: "server_id"
        server_token: "server_value"
        client_id: "client_id"
        client_token: "client_value"
    - cassandra: true
    - chronograf: true
    - couchdb: true
    - crystal: true
    - dragonflydb: true
    - elasticsearch:
        version: 7.9.0
    - eventstore: true
        version: 21.2.0
    - flyway: true
    - gearman: true
    - golang: true
    - grafana: true
    - influxdb: true
    - logstash: true
    - mariadb: true
    - meilisearch: true
    - minio: true
    - mongodb: true
    - neo4j: true
    - ohmyzsh: true
    - openresty: true
    - pm2: true
    - python: true
    - r-base: true
    - rabbitmq: true
    - rustc: true
    - rvm: true
    - solr: true
    - timescaledb: true
    - trader: true
    - webdriver: true
```

<a id="elasticsearch" name="elasticsearch"></a>
#### Elasticsearch

你可以指定受支持的 Elasticsearch 版本，该版本必须是精确的版本号（major.minor.patch）。默认安装会创建一个名为 'homestead' 的集群。你不应为 Elasticsearch 分配超过操作系统一半的内存，因此请确保你的 Homestead 虚拟机至少拥有 Elasticsearch 分配内存的两倍内存。

> [!NOTE]
> 请查阅 [Elasticsearch 文档](https://www.elastic.co/guide/en/elasticsearch/reference/current) 了解如何自定义你的配置。

<a id="mariadb" name="mariadb"></a>
#### MariaDB

启用 MariaDB 将会移除 MySQL 并安装 MariaDB。你的应用应该使用 `mariadb` 数据库驱动而不是 `mysql`：两者都能连接，但只有 `mariadb` 驱动会生成 MariaDB 特有的 SQL，例如向量距离查询。

<a id="mongodb" name="mongodb"></a>
#### MongoDB

默认的 MongoDB 安装会将数据库用户名设置为 `homestead`，对应的密码设置为 `secret`。

<a id="neo4j" name="neo4j"></a>
#### Neo4j

默认的 Neo4j 安装会将数据库用户名设置为 `homestead`，对应的密码设置为 `secret`。要访问 Neo4j 浏览器，请通过 Web 浏览器访问 `http://homestead.test:7474`。端口 `7687`（Bolt）、`7474`（HTTP）和 `7473`（HTTPS）已就绪，可用于响应来自 Neo4j 客户端的请求。

<a id="aliases" name="aliases"></a>
### 别名

你可以通过修改 Homestead 目录中的 `aliases` 文件，向 Homestead 虚拟机添加 Bash 别名：

```shell
alias c='clear'
alias ..='cd ..'
```

更新 `aliases` 文件后，你应该使用 `vagrant reload --provision` 命令重新配置 Homestead 虚拟机。这将确保你的新别名在虚拟机中可用。
<a id="updating-homestead" name="updating-homestead"></a>
## 更新 Homestead

在开始更新 Homestead 之前，你应该通过在 Homestead 目录中运行以下命令，确保已移除当前的虚拟机：

```shell
vagrant destroy
```

接下来，你需要更新 Homestead 源代码。如果你克隆了仓库，可以在最初克隆仓库的位置执行以下命令：

```shell
git fetch

git pull origin release
```

这些命令会从 GitHub 仓库拉取最新的 Homestead 代码，获取最新的标签，然后检出带有最新标签的发行版。你可以在 Homestead 的 [GitHub 发布页面](https://github.com/laravel/homestead/releases) 找到最新的稳定发行版本。

如果你是通过项目的 `composer.json` 文件安装的 Homestead，则应确保 `composer.json` 文件包含 `"laravel/homestead": "^12"` 并更新依赖项：

```shell
composer update
```

接下来，你应该使用 `vagrant box update` 命令更新 Vagrant box：

```shell
vagrant box update
```

更新 Vagrant box 后，你应该在 Homestead 目录中运行 `bash init.sh` 命令，以更新 Homestead 的额外配置文件。系统会询问你是否希望覆盖现有的 `Homestead.yaml`、`after.sh` 和 `aliases` 文件：

```shell
# macOS / Linux...
bash init.sh

# Windows...
init.bat
```

最后，你需要重新生成 Homestead 虚拟机以使用最新的 Vagrant 安装：

```shell
vagrant up
```

<a id="daily-usage" name="daily-usage"></a>
## 日常使用

<a id="connecting-via-ssh" name="connecting-via-ssh"></a>
### 通过 SSH 连接

你可以通过在 Homestead 目录中执行 `vagrant ssh` 终端命令，以 SSH 方式连接到虚拟机。

<a id="adding-additional-sites" name="adding-additional-sites"></a>
### 添加更多站点

一旦你的 Homestead 环境配置完成并运行起来，你可能需要为其他 Laravel 项目添加更多 Nginx 站点。你可以在单个 Homestead 环境中运行任意多个 Laravel 项目。要添加新站点，请将该站点添加到你的 `Homestead.yaml` 文件中。

```yaml
sites:
    - map: homestead.test
      to: /home/vagrant/project1/public
    - map: another.test
      to: /home/vagrant/project2/public
```

> [!WARNING]
> 在添加站点之前，你应该确保已经为该项目的目录配置了[文件夹映射](#configuring-shared-folders)。

如果 Vagrant 没有自动管理你的“hosts”文件，你可能还需要将新站点添加到该文件中。在 macOS 和 Linux 上，此文件位于 `/etc/hosts`；在 Windows 上，它位于 `C:\Windows\System32\drivers\etc\hosts`：

```text
192.168.56.56  homestead.test
192.168.56.56  another.test
```

添加站点后，在 Homestead 目录中执行 `vagrant reload --provision` 终端命令。

<a id="site-types" name="site-types"></a>
#### 站点类型

Homestead 支持多种“类型”的站点，使你可以轻松运行并非基于 Laravel 的项目。例如，我们可以使用 `statamic` 站点类型轻松地将 Statamic 应用添加到 Homestead 中：

```yaml
sites:
    - map: statamic.test
      to: /home/vagrant/my-symfony-project/web
      type: "statamic"
```

可用的站点类型有：`apache`、`apache-proxy`、`apigility`、`expressive`、`laravel`（默认）、`proxy`（用于 nginx）、`silverstripe`、`statamic`、`symfony2`、`symfony4` 和 `zf`。

<a id="site-parameters" name="site-parameters"></a>
#### 站点参数

你可以通过站点的 `params` 指令为站点添加额外的 Nginx `fastcgi_param` 值：

```yaml
sites:
    - map: homestead.test
      to: /home/vagrant/project1/public
      params:
          - key: FOO
            value: BAR
```

<a id="environment-variables" name="environment-variables"></a>
### 环境变量

你可以通过将全局环境变量添加到 `Homestead.yaml` 文件中来定义它们：

```yaml
variables:
    - key: APP_ENV
      value: local
    - key: FOO
      value: bar
```

更新 `Homestead.yaml` 文件后，请务必通过执行 `vagrant reload --provision` 命令重新配置虚拟机。这将更新所有已安装 PHP 版本的 PHP-FPM 配置，同时也会更新 `vagrant` 用户的环境。

<a id="ports" name="ports"></a>
### 端口

默认情况下，以下端口会转发到你的 Homestead 环境：

<div class="content-list" markdown="1">

- **HTTP:** 8000 &rarr; 转发至 80
- **HTTPS:** 44300 &rarr; 转发至 443

</div>

<a id="forwarding-additional-ports" name="forwarding-additional-ports"></a>
#### 转发额外端口

如果需要，你可以通过在 `Homestead.yaml` 文件中定义 `ports` 配置项，将额外的端口转发到 Vagrant box。更新 `Homestead.yaml` 文件后，请务必通过执行 `vagrant reload --provision` 命令重新配置虚拟机：

```yaml
ports:
    - send: 50000
      to: 5000
    - send: 7777
      to: 777
      protocol: udp
```

以下是你可能希望从宿主机映射到 Vagrant box 的额外 Homestead 服务端口列表：

<div class="content-list" markdown="1">

- **SSH:** 2222 &rarr; 至 22
- **ngrok UI:** 4040 &rarr; 至 4040
- **MySQL:** 33060 &rarr; 至 3306
- **PostgreSQL:** 54320 &rarr; 至 5432
- **MongoDB:** 27017 &rarr; 至 27017
- **Mailpit:** 8025 &rarr; 至 8025
- **Minio:** 9600 &rarr; 至 9600

</div>

<a id="php-versions" name="php-versions"></a>
### PHP 版本

Homestead 支持在同一台虚拟机上运行多个版本的 PHP。你可以在 `Homestead.yaml` 文件中指定特定站点要使用的 PHP 版本。可用的 PHP 版本包括："5.6"、"7.0"、"7.1"、"7.2"、"7.3"、"7.4"、"8.0"、"8.1"、"8.2" 以及 "8.3"（默认）：

```yaml
sites:
    - map: homestead.test
      to: /home/vagrant/project1/public
      php: "7.1"
```

[在你的 Homestead 虚拟机中](#connecting-via-ssh)，你可以通过 CLI 使用任何受支持的 PHP 版本：

```shell
php5.6 artisan list
php7.0 artisan list
php7.1 artisan list
php7.2 artisan list
php7.3 artisan list
php7.4 artisan list
php8.0 artisan list
php8.1 artisan list
php8.2 artisan list
php8.3 artisan list
```

你可以在 Homestead 虚拟机内部执行以下命令，更改 CLI 默认使用的 PHP 版本：

```shell
php56
php70
php71
php72
php73
php74
php80
php81
php82
php83
```

<a id="connecting-to-databases" name="connecting-to-databases"></a>
### 连接数据库

Homestead 已为 MySQL 和 PostgreSQL 开箱即用地配置了一个名为 `homestead` 的数据库。要从宿主机的数据库客户端连接到 MySQL 或 PostgreSQL 数据库，你应该连接到 `127.0.0.1`，端口为 `33060`（MySQL）或 `54320`（PostgreSQL）。两个数据库的用户名和密码均为 `homestead` / `secret`。

> [!WARNING]
> 仅当从宿主机连接数据库时，才应使用这些非标准端口。由于 Laravel 运行在虚拟机_内部_，因此在 Laravel 应用的 `database` 配置文件中，你仍将使用默认的 3306 和 5432 端口。

<a id="database-backups" name="database-backups"></a>
### 数据库备份

Homestead 可以在销毁你的 Homestead 虚拟机时自动备份数据库。要使用此功能，你必须使用 Vagrant 2.1.0 或更高版本；如果你使用的是较旧版本的 Vagrant，则必须安装 `vagrant-triggers` 插件。要启用自动数据库备份，请将以下行添加到你的 `Homestead.yaml` 文件中：

```yaml
backup: true
```

配置完成后，在执行 `vagrant destroy` 命令时，Homestead 会将你的数据库导出到 `.backup/mysql_backup` 和 `.backup/postgres_backup` 目录中。这些目录位于你安装 Homestead 的文件夹中，如果你使用的是[按项目安装](#per-project-installation)方式，则位于你的项目根目录中。

<a id="configuring-cron-schedules" name="configuring-cron-schedules"></a>
### 配置 Cron 计划任务

Laravel 提供了一种便捷的方式来[调度 cron 任务](/php/docs/13.x/scheduling)，只需调度单个 `schedule:run` Artisan 命令每分钟运行一次即可。`schedule:run` 命令会检查 `routes/console.php` 文件中定义的任务调度计划，以确定要运行哪些计划任务。

如果你希望为某个 Homestead 站点运行 `schedule:run` 命令，可以在定义站点时将 `schedule` 选项设置为 `true`：

```yaml
sites:
    - map: homestead.test
      to: /home/vagrant/project1/public
      schedule: true
```

该站点的 cron 任务将定义在 Homestead 虚拟机的 `/etc/cron.d` 目录中。

<a id="configuring-mailpit" name="configuring-mailpit"></a>
### 配置 Mailpit

[Mailpit](https://github.com/axllent/mailpit) 允许你拦截发出的电子邮件并对其进行检查，而不会真正将邮件发送给收件人。要开始使用，请更新应用的 `.env` 文件以使用以下邮件设置：

```ini
MAIL_MAILER=smtp
MAIL_HOST=localhost
MAIL_PORT=1025
MAIL_USERNAME=null
MAIL_PASSWORD=null
MAIL_ENCRYPTION=null
```

配置好 Mailpit 后，你可以通过 `http://localhost:8025` 访问 Mailpit 面板。

<a id="configuring-minio" name="configuring-minio"></a>
### 配置 Minio

[Minio](https://github.com/minio/minio) 是一个开源的对象存储服务器，具有与 Amazon S3 兼容的 API。要安装 Minio，请在 `Homestead.yaml` 文件的 [features](#installing-optional-features) 部分更新以下配置选项：

    minio: true

默认情况下，Minio 在 9600 端口上可用。你可以通过访问 `http://localhost:9600` 打开 Minio 控制面板。默认的访问密钥为 `homestead`，默认的密钥为 `secretkey`。访问 Minio 时，应始终使用 `us-east-1` 区域。

为了使用 Minio，请确保你的 `.env` 文件包含以下选项：

```ini
AWS_USE_PATH_STYLE_ENDPOINT=true
AWS_ENDPOINT=http://localhost:9600
AWS_ACCESS_KEY_ID=homestead
AWS_SECRET_ACCESS_KEY=secretkey
AWS_DEFAULT_REGION=us-east-1
```

要配置由 Minio 驱动的“S3”存储桶，请向 `Homestead.yaml` 文件添加 `buckets` 指令。定义存储桶后，你应该在终端中执行 `vagrant reload --provision` 命令：

```yaml
buckets:
    - name: your-bucket
      policy: public
    - name: your-private-bucket
      policy: none
```

支持的 `policy` 值包括：`none`、`download`、`upload` 和 `public`。

<a id="laravel-dusk" name="laravel-dusk"></a>
### Laravel Dusk

为了在 Homestead 中运行 [Laravel Dusk](/php/docs/13.x/dusk) 测试，你应该在 Homestead 配置中启用 [webdriver 功能](#installing-optional-features)：

```yaml
features:
    - webdriver: true
```

启用 `webdriver` 功能后，你应该在终端中执行 `vagrant reload --provision` 命令。

<a id="sharing-your-environment" name="sharing-your-environment"></a>
### 共享你的环境

有时你可能希望与同事或客户分享你当前正在开发的内容。Vagrant 通过 `vagrant share` 命令内置了对此功能的支持；不过，如果你在 `Homestead.yaml` 文件中配置了多个站点，该命令将无法正常工作。

为了解决这个问题，Homestead 自带了 `share` 命令。要开始使用，请通过 `vagrant ssh` [SSH 连接到你的 Homestead 虚拟机](#connecting-via-ssh)，然后执行 `share homestead.test` 命令。此命令会共享 `Homestead.yaml` 配置文件中的 `homestead.test` 站点。你可以将 `homestead.test` 替换为你配置的任何其他站点：

```shell
share homestead.test
```

运行该命令后，你会看到出现一个 Ngrok 界面，其中包含活动日志以及共享站点的公开访问 URL。如果你想指定自定义区域、子域名或其他 Ngrok 运行时选项，可以将它们添加到 `share` 命令中：

```shell
share homestead.test -region=eu -subdomain=laravel
```

如果你需要通过 HTTPS 而非 HTTP 共享内容，使用 `sshare` 命令代替 `share` 即可实现。

> [!WARNING]
> 请记住，Vagrant 本身并不安全，运行 `share` 命令时，你正在将虚拟机暴露到互联网上。

<a id="debugging-and-profiling" name="debugging-and-profiling"></a>
## 调试与性能分析

<a id="debugging-web-requests" name="debugging-web-requests"></a>
### 使用 Xdebug 调试 Web 请求

Homestead 内置了使用 [Xdebug](https://xdebug.org) 进行单步调试的支持。例如，你可以在浏览器中访问一个页面，PHP 将连接到你的 IDE，从而允许你检查和修改正在运行的代码。

默认情况下，Xdebug 已经在运行并准备好接受连接。如果你需要在 CLI 中启用 Xdebug，请在 Homestead 虚拟机内执行 `sudo phpenmod xdebug` 命令。接下来，按照你所用 IDE 的说明启用调试。最后，使用扩展程序或[书签工具](https://www.jetbrains.com/phpstorm/marklets/)配置你的浏览器以触发 Xdebug。

> [!WARNING]
> Xdebug 会导致 PHP 运行速度显著变慢。要禁用 Xdebug，请在 Homestead 虚拟机内运行 `sudo phpdismod xdebug` 并重启 FPM 服务。

<a id="autostarting-xdebug" name="autostarting-xdebug"></a>
#### 自动启动 Xdebug

在调试向 Web 服务器发起请求的功能测试时，自动启动调试比修改测试以传递自定义请求头或 Cookie 来触发调试更加容易。要强制 Xdebug 自动启动，请修改 Homestead 虚拟机内的 `/etc/php/7.x/fpm/conf.d/20-xdebug.ini` 文件，并添加以下配置：

```ini
; If Homestead.yaml contains a different subnet for the IP address, this address may be different...
xdebug.client_host = 192.168.10.1
xdebug.mode = debug
xdebug.start_with_request = yes
```

<a id="debugging-cli-applications" name="debugging-cli-applications"></a>
### 调试 CLI 应用

要调试 PHP CLI 应用，请在 Homestead 虚拟机内使用 `xphp` shell 别名：

```shell
xphp /path/to/script
```

<a id="profiling-applications-with-blackfire" name="profiling-applications-with-blackfire"></a>
### 使用 Blackfire 进行应用性能分析

[Blackfire](https://blackfire.io/docs/introduction) 是一项用于对 Web 请求和 CLI 应用进行性能分析的服务。它提供了一个交互式用户界面，以调用图和时间线的形式展示性能分析数据。它专为开发、预发布和生产环境打造，且不会给最终用户带来额外开销。此外，Blackfire 还针对代码和 `php.ini` 配置设置提供性能、质量和安全性检查。

[Blackfire Player](https://blackfire.io/docs/player/index) 是一款开源的 Web 爬虫、Web 测试和网页抓取应用，可以与 Blackfire 协同工作以编写性能分析场景脚本。

要启用 Blackfire，请在你的 Homestead 配置文件中使用 "features" 设置：

```yaml
features:
    - blackfire:
        server_id: "server_id"
        server_token: "server_value"
        client_id: "client_id"
        client_token: "client_value"
```

获取 Blackfire 服务器凭据和客户端凭据[需要一个 Blackfire 账号](https://blackfire.io/signup)。Blackfire 提供了多种用于分析应用性能的选项，包括 CLI 工具和浏览器扩展程序。请[查阅 Blackfire 文档了解更多详情](https://blackfire.io/docs/php/integrations/laravel/index)。

<a id="network-interfaces" name="network-interfaces"></a>
## 网络接口

`Homestead.yaml` 文件中的 `networks` 属性用于为你的 Homestead 虚拟机配置网络接口。你可以根据需要配置任意多个接口：

```yaml
networks:
    - type: "private_network"
      ip: "192.168.10.20"
```

要启用[桥接](https://developer.hashicorp.com/vagrant/docs/networking/public_network)接口，请为网络配置 `bridge` 设置，并将网络类型更改为 `public_network`：

```yaml
networks:
    - type: "public_network"
      ip: "192.168.10.20"
      bridge: "en1: Wi-Fi (AirPort)"
```

要启用 [DHCP](https://developer.hashicorp.com/vagrant/docs/networking/public_network#dhcp)，只需从你的配置中移除 `ip` 选项即可：

```yaml
networks:
    - type: "public_network"
      bridge: "en1: Wi-Fi (AirPort)"
```

要更新网络正在使用的设备，你可以在网络配置中添加 `dev` 选项。默认的 `dev` 值为 `eth0`：

```yaml
networks:
    - type: "public_network"
      ip: "192.168.10.20"
      bridge: "en1: Wi-Fi (AirPort)"
      dev: "enp2s0"
```

<a id="extending-homestead" name="extending-homestead"></a>
## 扩展 Homestead

你可以使用 Homestead 目录根目录下的 `after.sh` 脚本来扩展 Homestead。在该文件中，你可以添加正确配置和自定义虚拟机所需的任何 shell 命令。

在自定义 Homestead 时，Ubuntu 可能会询问你是要保留软件包的原始配置，还是使用新的配置文件覆盖它。为避免出现这种情况，你在安装软件包时应使用以下命令，以避免覆盖 Homestead 之前写入的任何配置：

```shell
sudo apt-get -y \
    -o Dpkg::Options::="--force-confdef" \
    -o Dpkg::Options::="--force-confold" \
    install package-name
```
<a id="user-customizations" name="user-customizations"></a>
### 用户自定义

当与团队一起使用 Homestead 时，你可能希望调整 Homestead 以更好地契合个人的开发风格。为此，你可以在 Homestead 根目录（即包含 `Homestead.yaml` 文件的同一目录）中创建一个 `user-customizations.sh` 文件。你可以在该文件中进行任何想要的自定义配置；不过，`user-customizations.sh` 文件不应纳入版本控制。

<a id="provider-specific-settings" name="provider-specific-settings"></a>
## 特定提供者设置

<a id="provider-specific-virtualbox" name="provider-specific-virtualbox"></a>
### VirtualBox

<a id="natdnshostresolver" name="natdnshostresolver"></a>
#### `natdnshostresolver`

默认情况下，Homestead 会将 `natdnshostresolver` 设置为 `on`。这使得 Homestead 可以使用宿主机操作系统的 DNS 设置。如果你想覆盖此行为，请将以下配置选项添加到你的 `Homestead.yaml` 文件中：

```yaml
provider: virtualbox
natdnshostresolver: 'off'
```
