# MongoDB

- [简介](#introduction)
- [安装](#installation)
    - [MongoDB 驱动](#mongodb-driver)
    - [启动 MongoDB 服务器](#starting-a-mongodb-server)
    - [安装 Laravel MongoDB 扩展包](#install-the-laravel-mongodb-package)
- [配置](#configuration)
- [功能特性](#features)

<a id="introduction" name="introduction"></a>
## 简介

[MongoDB](https://www.mongodb.com/resources/products/fundamentals/why-use-mongodb) 是最受欢迎的 NoSQL 面向文档数据库之一，因其高写入负载能力（适用于数据分析或物联网）和高可用性（易于配置支持自动故障转移的副本集）而被广泛使用。它还可以轻松对数据库进行分片以实现水平扩展，并提供强大的查询语言，用于执行聚合、文本搜索或地理空间查询。

与 SQL 数据库将数据存储在由行和列组成的表中不同，MongoDB 数据库中的每条记录都是一个以 BSON（数据的二进制表示形式）描述的文档。应用程序随后可以以 JSON 格式检索这些信息。它支持多种数据类型，包括文档、数组、嵌入式文档和二进制数据。

在 Laravel 中使用 MongoDB 之前，我们建议通过 Composer 安装并使用 `mongodb/laravel-mongodb` 扩展包。`laravel-mongodb` 扩展包由 MongoDB 官方维护；虽然 PHP 通过 MongoDB 驱动原生支持 MongoDB，但 [Laravel MongoDB](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/) 扩展包提供了与 Eloquent 及其他 Laravel 特性更丰富的集成：

```shell
composer require mongodb/laravel-mongodb
```

<a id="installation" name="installation"></a>
## 安装

<a id="mongodb-driver" name="mongodb-driver"></a>
### MongoDB 驱动

要连接到 MongoDB 数据库，需要安装 `mongodb` PHP 扩展。如果你在本地使用 [Laravel Herd](https://herd.laravel.com) 进行开发，或者通过 `php.new` 安装了 PHP，那么你的系统中已经安装了此扩展。不过，如果你需要手动安装该扩展，可以通过 PECL 进行安装：

```shell
pecl install mongodb
```

或者，你也可以使用 PHP 官方扩展安装器 [PIE](https://github.com/php/pie) 来安装该扩展：

```shell
pie install mongodb/mongodb-extension
```

有关安装 MongoDB PHP 扩展的更多信息，请查阅 [MongoDB PHP 扩展安装说明](https://www.php.net/manual/en/mongodb.installation.php)。

<a id="starting-a-mongodb-server" name="starting-a-mongodb-server"></a>
### 启动 MongoDB 服务器

MongoDB Community Server 可用于在本地运行 MongoDB，支持安装在 Windows、macOS、Linux 上，或作为 Docker 容器运行。要了解如何安装 MongoDB，请参阅 [MongoDB 社区版官方安装指南](https://docs.mongodb.com/manual/administration/install-community/)。

可以在 `.env` 文件中设置 MongoDB 服务器的连接字符串：

```ini
MONGODB_URI="mongodb://localhost:27017"
MONGODB_DATABASE="laravel_app"
```

要在云端托管 MongoDB，可以考虑使用 [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)。
要从本地应用程序访问 MongoDB Atlas 集群，你需要[在集群的网络设置中将你自己的 IP 地址添加](https://www.mongodb.com/docs/atlas/security/add-ip-address-to-list/)到项目的 IP 访问列表（IP Access List）中。

MongoDB Atlas 的连接字符串也可以在 `.env` 文件中设置：

```ini
MONGODB_URI="mongodb+srv://<username>:<password>@<cluster>.mongodb.net/<dbname>?retryWrites=true&w=majority"
MONGODB_DATABASE="laravel_app"
```

<a id="install-the-laravel-mongodb-package" name="install-the-laravel-mongodb-package"></a>
### 安装 Laravel MongoDB 扩展包

最后，使用 Composer 安装 Laravel MongoDB 扩展包：

```shell
composer require mongodb/laravel-mongodb
```

> [!NOTE]
> 如果未安装 `mongodb` PHP 扩展，此扩展包的安装将会失败。CLI 与 Web 服务器之间的 PHP 配置可能会有所不同，因此请确保在这两种配置中都已启用该扩展。

<a id="configuration" name="configuration"></a>
## 配置

你可以通过应用程序的 `config/database.php` 配置文件来配置 MongoDB 连接。在该文件中，添加一个使用 `mongodb` 驱动的 `mongodb` 连接：

```php
'connections' => [
    'mongodb' => [
        'driver' => 'mongodb',
        'dsn' => env('MONGODB_URI', 'mongodb://localhost:27017'),
        'database' => env('MONGODB_DATABASE', 'laravel_app'),
    ],
],
```

<a id="features" name="features"></a>
## 功能特性

配置完成后，你可以在应用程序中使用 `mongodb` 扩展包和数据库连接，以利用各种强大的功能：

- [使用 Eloquent](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/eloquent-models/)，模型可以存储在 MongoDB 集合中。除了标准的 Eloquent 功能外，Laravel MongoDB 扩展包还提供了嵌入式关联等附加功能。该扩展包还提供了对 MongoDB 驱动的直接访问，可用于执行原生查询和聚合管道等操作。
- 使用查询构造器[编写复杂查询](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/query-builder/)。
- 使用向量嵌入和 `vectorSearch` Eloquent 方法进行[相似度 / 向量搜索](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/fundamentals/vector-search/)。
- `mongodb` [缓存驱动](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/cache/)经过优化，可利用 TTL 索引等 MongoDB 特性自动清理过期的缓存条目。
- 使用 `mongodb` 队列驱动[分发和处理队列任务](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/queues/)。
- 通过 [Flysystem 的 GridFS 适配器](https://flysystem.thephpleague.com/docs/adapter/gridfs/)实现[将文件存储到 GridFS](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/filesystems/)。
- 使用 `mongodb` Scout 引擎进行[全文搜索](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/scout/)。
- 大多数使用数据库连接或 Eloquent 的第三方扩展包都可以与 MongoDB 一起使用。

要继续学习如何结合使用 MongoDB 和 Laravel，请参阅 MongoDB 的[快速入门指南](https://www.mongodb.com/docs/drivers/php/laravel-mongodb/current/quick-start/)。
