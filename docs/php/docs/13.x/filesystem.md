# 文件存储

- [简介](#introduction)
- [配置](#configuration)
    - [本地驱动](#the-local-driver)
    - [公共磁盘](#the-public-disk)
    - [驱动先决条件](#driver-prerequisites)
    - [作用域、只读与穿透读取文件系统](#scoped-and-read-only-filesystems)
    - [Amazon S3 兼容文件系统](#amazon-s3-compatible-filesystems)
- [获取磁盘实例](#obtaining-disk-instances)
    - [按需磁盘](#on-demand-disks)
- [获取文件](#retrieving-files)
    - [下载文件](#downloading-files)
    - [文件 URL](#file-urls)
    - [临时 URL](#temporary-urls)
    - [文件元数据](#file-metadata)
- [存储文件](#storing-files)
    - [在文件开头和末尾追加内容](#prepending-and-appending-to-files)
    - [复制与移动文件](#copying-moving-files)
    - [自动流式传输](#automatic-streaming)
    - [文件上传](#file-uploads)
    - [文件可见性](#file-visibility)
    - [图像处理](#image-manipulation)
- [删除文件](#deleting-files)
- [目录](#directories)
- [测试](#testing)
- [自定义文件系统](#custom-filesystems)

<a id="introduction" name="introduction"></a>
## 简介

得益于 Frank de Jonge 开发的出色 PHP 扩展包 [Flysystem](https://github.com/thephpleague/flysystem)，Laravel 提供了强大的文件系统抽象层。Laravel 的 Flysystem 集成提供了用于处理本地文件系统、SFTP 和 Amazon S3 的简单驱动。更棒的是，由于每个系统的 API 保持一致，在本地开发机和生产服务器之间切换这些存储选项变得极其简单。

<a id="configuration" name="configuration"></a>
## 配置

Laravel 的文件系统配置文件位于 `config/filesystems.php`。在此文件中，你可以配置所有的文件系统“磁盘”。每个磁盘代表特定的存储驱动和存储位置。配置文件中包含了每个受支持驱动的示例配置，因此你可以修改配置以反映你的存储偏好和凭据。

`local` 驱动用于与存储在运行 Laravel 应用的服务器本地的文件进行交互，而 `sftp` 存储驱动用于基于 SSH 密钥的 FTP。`s3` 驱动用于写入 Amazon 的 S3 云存储服务。

> [!NOTE]
> 你可以根据需要配置任意数量的磁盘，甚至可以拥有多个使用相同驱动的磁盘。

<a id="the-local-driver" name="the-local-driver"></a>
### 本地驱动

使用 `local` 驱动时，所有文件操作都相对于 `filesystems` 配置文件中定义的 `root` 目录。默认情况下，该值设置为 `storage/app/private` 目录。因此，以下方法将写入 `storage/app/private/example.txt`：

```php
use Illuminate\Support\Facades\Storage;

Storage::disk('local')->put('example.txt', 'Contents');
```

<a id="the-public-disk" name="the-public-disk"></a>
### 公共磁盘

应用 `filesystems` 配置文件中包含的 `public` 磁盘专为需要公开访问的文件而设计。默认情况下，`public` 磁盘使用 `local` 驱动，并将其文件存储在 `storage/app/public` 中。

如果你的 `public` 磁盘使用 `local` 驱动，并且你希望这些文件可以通过 Web 访问，你应该从源目录 `storage/app/public` 到目标目录 `public/storage` 创建一个符号链接：

要创建符号链接，你可以使用 `storage:link` Artisan 命令：

```shell
php artisan storage:link
```

一旦文件已存储并且符号链接已创建，你就可以使用 `asset` 辅助函数为这些文件生成 URL：

```php
echo asset('storage/file.txt');
```

你可以在 `filesystems` 配置文件中配置额外的符号链接。当你运行 `storage:link` 命令时，每个配置好的链接都会被创建：

```php
'links' => [
    public_path('storage') => storage_path('app/public'),
    public_path('images') => storage_path('app/images'),
],
```

可以使用 `storage:unlink` 命令来移除你配置的符号链接：

```shell
php artisan storage:unlink
```

<a id="driver-prerequisites" name="driver-prerequisites"></a>
### 驱动先决条件

<a id="s3-driver-configuration" name="s3-driver-configuration"></a>
#### S3 驱动配置

在使用 S3 驱动之前，你需要通过 Composer 包管理器安装 Flysystem S3 扩展包：

```shell
composer require league/flysystem-aws-s3-v3 "^3.0" --with-all-dependencies
```

S3 磁盘配置数组位于 `config/filesystems.php` 配置文件中。通常，你应该使用以下环境变量来配置你的 S3 信息和凭据，这些环境变量会被 `config/filesystems.php` 配置文件引用：

```ini
AWS_ACCESS_KEY_ID=<your-key-id>
AWS_SECRET_ACCESS_KEY=<your-secret-access-key>
AWS_DEFAULT_REGION=us-east-1
AWS_BUCKET=<your-bucket-name>
AWS_USE_PATH_STYLE_ENDPOINT=false
```

为了方便起见，这些环境变量与 AWS CLI 使用的命名约定保持一致。

<a id="ftp-driver-configuration" name="ftp-driver-configuration"></a>
#### FTP 驱动配置

在使用 FTP 驱动之前，你需要通过 Composer 包管理器安装 Flysystem FTP 扩展包：

```shell
composer require league/flysystem-ftp "^3.0"
```

Laravel 的 Flysystem 集成与 FTP 配合得很好；不过，框架默认的 `config/filesystems.php` 配置文件中并未包含示例配置。如果你需要配置 FTP 文件系统，可以使用下面的配置示例：

```php
'ftp' => [
    'driver' => 'ftp',
    'host' => env('FTP_HOST'),
    'username' => env('FTP_USERNAME'),
    'password' => env('FTP_PASSWORD'),

    // Optional FTP Settings...
    // 'port' => env('FTP_PORT', 21),
    // 'root' => env('FTP_ROOT'),
    // 'passive' => true,
    // 'ssl' => true,
    // 'timeout' => 30,
],
```

<a id="sftp-driver-configuration" name="sftp-driver-configuration"></a>
#### SFTP 驱动配置

在使用 SFTP 驱动之前，你需要通过 Composer 包管理器安装 Flysystem SFTP 扩展包：

```shell
composer require league/flysystem-sftp-v3 "^3.0"
```

Laravel 的 Flysystem 集成与 SFTP 配合得很好；不过，框架默认的 `config/filesystems.php` 配置文件中并未包含示例配置。如果你需要配置 SFTP 文件系统，可以使用下面的配置示例：

```php
'sftp' => [
    'driver' => 'sftp',
    'host' => env('SFTP_HOST'),

    // Settings for basic authentication...
    'username' => env('SFTP_USERNAME'),
    'password' => env('SFTP_PASSWORD'),

    // Settings for SSH key-based authentication with encryption password...
    'privateKey' => env('SFTP_PRIVATE_KEY'),
    'passphrase' => env('SFTP_PASSPHRASE'),

    // Settings for file / directory permissions...
    'visibility' => 'private', // `private` = 0600, `public` = 0644
    'directory_visibility' => 'private', // `private` = 0700, `public` = 0755

    // Optional SFTP Settings...
    // 'hostFingerprint' => env('SFTP_HOST_FINGERPRINT'),
    // 'maxTries' => 4,
    // 'passphrase' => env('SFTP_PASSPHRASE'),
    // 'port' => (int) env('SFTP_PORT', 22),
    // 'root' => env('SFTP_ROOT', ''),
    // 'timeout' => 30,
    // 'useAgent' => true,
],
```

<a id="scoped-and-read-only-filesystems" name="scoped-and-read-only-filesystems"></a>
### 作用域、只读与穿透读取文件系统

作用域磁盘允许你定义一个所有路径都自动带有给定路径前缀的文件系统。在创建作用域文件系统磁盘之前，你需要通过 Composer 包管理器安装一个额外的 Flysystem 扩展包：

```shell
composer require league/flysystem-path-prefixing "^3.0"
```

你可以通过定义一个使用 `scoped` 驱动的磁盘，为任何现有的文件系统磁盘创建路径作用域实例。例如，你可以创建一个将现有 `s3` 磁盘限定到特定路径前缀的磁盘，之后使用该作用域磁盘进行的每次文件操作都会自动使用指定的前缀：

```php
's3-videos' => [
    'driver' => 'scoped',
    'disk' => 's3',
    'prefix' => 'path/to/videos',
],
```

“只读”磁盘允许你创建不允许写入操作的文件系统磁盘。在使用 `read-only` 配置选项之前，你需要通过 Composer 包管理器安装一个额外的 Flysystem 扩展包：

```shell
composer require league/flysystem-read-only "^3.0"
```

接下来，你可以在一个或多个磁盘配置数组中包含 `read-only` 配置选项：

```php
's3-videos' => [
    'driver' => 's3',
    // ...
    'read-only' => true,
],
```

穿透读取磁盘允许你在不停机的情况下在磁盘之间迁移文件。读取文件时，Laravel 会先检查主磁盘。如果文件仅存在于后备磁盘上，Laravel 会从后备磁盘读取该文件，并将其复制到主磁盘以供后续请求使用：

```php
'assets' => [
    'driver' => 'read-through',
    'primary' => 's3',
    'fallback' => 'legacy-s3',
],
```

写入操作和目录列表操作均以主磁盘为目标。文件存在性检查和元数据检查会使用任意一个磁盘，且不会将文件复制到主磁盘。如果将后备磁盘中的文件复制到主磁盘失败，默认情况下读取操作仍会成功。如果希望改为抛出异常，请将 `throw_on_promotion_failure` 配置选项设置为 `true`。

<a id="amazon-s3-compatible-filesystems" name="amazon-s3-compatible-filesystems"></a>
### Amazon S3 兼容文件系统

默认情况下，应用的 `filesystems` 配置文件包含 `s3` 磁盘的配置。除了使用该磁盘与 [Amazon S3](https://aws.amazon.com/s3/) 交互外，你还可以用它与任何兼容 S3 的文件存储服务交互，例如 [RustFS](https://github.com/rustfs/rustfs)、[DigitalOcean Spaces](https://www.digitalocean.com/products/spaces/)、[Vultr Object Storage](https://www.vultr.com/products/object-storage/)、[Cloudflare R2](https://www.cloudflare.com/developer-platform/products/r2/) 或 [Hetzner Cloud Storage](https://www.hetzner.com/storage/object-storage/)。

通常，在将磁盘凭据更新为与你计划使用的服务相匹配的凭据后，你只需要更新 `endpoint` 配置选项的值。该选项的值通常通过 `AWS_ENDPOINT` 环境变量定义：

```php
'endpoint' => env('AWS_ENDPOINT', 'https://rustfs:9000'),
```

<a id="obtaining-disk-instances" name="obtaining-disk-instances"></a>
## 获取磁盘实例

可以使用 `Storage` 门面与任何已配置的磁盘进行交互。例如，你可以使用门面上的 `put` 方法将头像存储到默认磁盘上。如果你在调用 `Storage` 门面上的方法之前没有先调用 `disk` 方法，该方法会自动传递给默认磁盘：

```php
use Illuminate\Support\Facades\Storage;

Storage::put('avatars/1', $content);
```

如果你的应用需要与多个磁盘交互，可以使用 `Storage` 门面上的 `disk` 方法来操作特定磁盘上的文件：

```php
Storage::disk('s3')->put('avatars/1', $content);
```

<a id="on-demand-disks" name="on-demand-disks"></a>
### 按需磁盘

有时，你可能希望在运行时使用给定的配置创建磁盘，而无需将该配置实际写入应用的 `filesystems` 配置文件中。为此，你可以将一个配置数组传递给 `Storage` 门面的 `build` 方法：

```php
use Illuminate\Support\Facades\Storage;

$disk = Storage::build([
    'driver' => 'local',
    'root' => '/path/to/root',
]);

$disk->put('image.jpg', $content);
```

<a id="retrieving-files" name="retrieving-files"></a>
## 获取文件

可以使用 `get` 方法获取文件的内容。该方法将返回文件的原始字符串内容。请记住，所有文件路径都应相对于磁盘的“root”位置来指定：

```php
$contents = Storage::get('file.jpg');
```

如果你正在获取的文件包含 JSON，可以使用 `json` 方法获取该文件并解码其内容：

```php
$orders = Storage::json('orders.json');
```

可以使用 `exists` 方法确定磁盘上是否存在某个文件：

```php
if (Storage::disk('s3')->exists('file.jpg')) {
    // ...
}
```

可以使用 `missing` 方法确定磁盘上是否缺少某个文件：

```php
if (Storage::disk('s3')->missing('file.jpg')) {
    // ...
}
```

<a id="downloading-files" name="downloading-files"></a>
### 下载文件

可以使用 `download` 方法生成一个响应，强制用户的浏览器下载指定路径的文件。`download` 方法接受文件名作为第二个参数，这将决定下载该文件的用户看到的文件名。最后，你还可以传递一个 HTTP 头数组作为第三个参数：

```php
return Storage::download('file.jpg');

return Storage::download('file.jpg', $name, $headers);
```
<a id="file-urls" name="file-urls"></a>
### 文件 URL

你可以使用 `url` 方法获取给定文件的 URL。如果你使用的是 `local` 驱动，这通常只会在给定路径前加上 `/storage` 并返回文件的相对 URL。如果你使用的是 `s3` 驱动，则会返回完整的远程 URL：

```php
use Illuminate\Support\Facades\Storage;

$url = Storage::url('file.jpg');
```

当使用 `local` 驱动时，所有需要公开访问的文件都应放置在 `storage/app/public` 目录中。此外，你还应该在 `public/storage` 处[创建符号链接](#the-public-disk)，使其指向 `storage/app/public` 目录。

> [!WARNING]
> 当使用 `local` 驱动时，`url` 的返回值不会进行 URL 编码。因此，我们建议始终使用能生成有效 URL 的文件名来存储文件。

<a id="url-host-customization" name="url-host-customization"></a>
#### 自定义 URL 主机

如果你想修改通过 `Storage` 门面生成的 URL 主机，可以在磁盘的配置数组中添加或更改 `url` 选项：

```php
'public' => [
    'driver' => 'local',
    'root' => storage_path('app/public'),
    'url' => env('APP_URL').'/storage',
    'visibility' => 'public',
    'throw' => false,
],
```

<a id="temporary-urls" name="temporary-urls"></a>
### 临时 URL

使用 `temporaryUrl` 方法，你可以为使用 `local` 和 `s3` 驱动存储的文件创建临时 URL。该方法接收一个路径以及一个指定 URL 过期时间的 `DateTime` 实例：

```php
use Illuminate\Support\Facades\Storage;

$url = Storage::temporaryUrl(
    'file.jpg', now()->plus(minutes: 5)
);
```

<a id="enabling-local-temporary-urls" name="enabling-local-temporary-urls"></a>
#### 启用本地临时 URL

如果你在 `local` 驱动引入临时 URL 支持之前就开始开发应用，可能需要手动启用本地临时 URL。为此，请在 `config/filesystems.php` 配置文件中 `local` 磁盘的配置数组里添加 `serve` 选项：

```php
'local' => [
    'driver' => 'local',
    'root' => storage_path('app/private'),
    'serve' => true, // [tl! add]
    'throw' => false,
],
```

<a id="s3-request-parameters" name="s3-request-parameters"></a>
#### S3 请求参数

如果你需要指定额外的 [S3 请求参数](https://docs.aws.amazon.com/AmazonS3/latest/API/RESTObjectGET.html#RESTObjectGET-requests)，可以将请求参数数组作为第三个参数传递给 `temporaryUrl` 方法：

```php
$url = Storage::temporaryUrl(
    'file.jpg',
    now()->plus(minutes: 5),
    [
        'ResponseContentType' => 'application/octet-stream',
        'ResponseContentDisposition' => 'attachment; filename=file2.jpg',
    ]
);
```

<a id="customizing-temporary-urls" name="customizing-temporary-urls"></a>
#### 自定义临时 URL

如果你需要为特定存储磁盘自定义临时 URL 的创建方式，可以使用 `buildTemporaryUrlsUsing` 方法。例如，当你有一个控制器允许下载存储在通常不支持临时 URL 的磁盘上的文件时，这会非常有用。通常，应在服务提供者的 `boot` 方法中调用此方法：

```php
<?php

namespace App\Providers;

use DateTime;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Facades\URL;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Storage::disk('local')->buildTemporaryUrlsUsing(
            function (string $path, DateTime $expiration, array $options) {
                return URL::temporarySignedRoute(
                    'files.download',
                    $expiration,
                    array_merge($options, ['path' => $path])
                );
            }
        );
    }
}
```

<a id="temporary-upload-urls" name="temporary-upload-urls"></a>
#### 临时上传 URL

> [!WARNING]
> 仅 `s3` 和 `local` 驱动支持生成临时上传 URL 的功能。

如果你需要生成一个临时 URL，用于直接从客户端应用上传文件，可以使用 `temporaryUploadUrl` 方法。该方法接收一个路径和一个指定 URL 过期时间的 `DateTime` 实例。`temporaryUploadUrl` 方法返回一个关联数组，可以解构为上传 URL 以及上传请求中应包含的请求头：

```php
use Illuminate\Support\Facades\Storage;

['url' => $url, 'headers' => $headers] = Storage::temporaryUploadUrl(
    'file.jpg', now()->plus(minutes: 5)
);
```

此方法主要适用于需要客户端应用直接将文件上传到云存储系统（如 Amazon S3）的无服务器（Serverless）环境。

<a id="file-metadata" name="file-metadata"></a>
### 文件元数据

除了读写文件外，Laravel 还可以提供文件本身的相关信息。例如，可以使用 `size` 方法获取文件的大小（以字节为单位）：

```php
use Illuminate\Support\Facades\Storage;

$size = Storage::size('file.jpg');
```

`lastModified` 方法返回文件最后一次修改的 UNIX 时间戳：

```php
$time = Storage::lastModified('file.jpg');
```

可以通过 `mimeType` 方法获取给定文件的 MIME 类型：

```php
$mime = Storage::mimeType('file.jpg');
```

<a id="file-paths" name="file-paths"></a>
#### 文件路径

你可以使用 `path` 方法获取给定文件的路径。如果你使用的是 `local` 驱动，这将返回文件的绝对路径。如果你使用的是 `s3` 驱动，该方法将返回文件在 S3 存储桶中的相对路径：

```php
use Illuminate\Support\Facades\Storage;

$path = Storage::path('file.jpg');
```

<a id="storing-files" name="storing-files"></a>
## 存储文件

`put` 方法可用于将文件内容存储到磁盘上。你也可以将 PHP `resource` 传递给 `put` 方法，它将使用 Flysystem 的底层流支持。请记住，所有文件路径都应相对于为磁盘配置的 "root" 位置来指定：

```php
use Illuminate\Support\Facades\Storage;

Storage::put('file.jpg', $contents);

Storage::put('file.jpg', $resource);
```

<a id="failed-writes" name="failed-writes"></a>
#### 写入失败

如果 `put` 方法（或其他「写入」操作）无法将文件写入磁盘，将会返回 `false`：

```php
if (! Storage::put('file.jpg', $contents)) {
    // The file could not be written to disk...
}
```

如果你愿意，可以在文件系统磁盘的配置数组中定义 `throw` 选项。当此选项定义为 `true` 时，诸如 `put` 等「写入」方法在写入操作失败时将抛出 `League\Flysystem\UnableToWriteFile` 实例：

```php
'public' => [
    'driver' => 'local',
    // ...
    'throw' => true,
],
```

或者，你也可以在文件系统磁盘的配置数组中定义 `report` 选项。当此选项定义为 `true` 时，如果「写入」操作失败，Laravel 将使用应用的异常处理器记录底层异常，而不会抛出异常或影响写入操作的返回值：

```php
'public' => [
    'driver' => 'local',
    // ...
    'report' => true,
],
```

如果既未定义 `throw` 选项也未定义 `report` 选项，磁盘在失败时将静默返回 `false`，且不会抛出或记录底层异常。

<a id="prepending-appending-to-files" name="prepending-appending-to-files"></a>
### 向文件开头和结尾写入内容

`prepend` 和 `append` 方法允许你在文件的开头或结尾写入内容：

```php
Storage::prepend('file.log', 'Prepended Text');

Storage::append('file.log', 'Appended Text');
```

<a id="copying-moving-files" name="copying-moving-files"></a>
### 复制与移动文件

`copy` 方法可用于将现有文件复制到磁盘上的新位置，而 `move` 方法可用于重命名现有文件或将其移动到新位置：

```php
Storage::copy('old/file.jpg', 'new/file.jpg');

Storage::move('old/file.jpg', 'new/file.jpg');
```

你可以使用 `copyToDisk` 和 `moveToDisk` 方法将文件复制或移动到另一个磁盘。除非你提供第三个参数，否则目标磁盘上将使用源文件的路径：

```php
Storage::disk('local')->copyToDisk('s3', 'reports/report.csv');

Storage::disk('local')->moveToDisk(
    's3', 'reports/report.csv', 'archive/report.csv'
);
```

如果你需要为目标磁盘上的文件指定[可见性](#file-visibility)或特定于驱动的选项（例如 S3 的 `CacheControl` 请求头），可以将它们作为第四个参数传递。你可以提供一个字符串以仅指定可见性，或提供一个选项数组：

```php
Storage::disk('local')->moveToDisk('s3', 'tmp/avatar.jpg', 'avatars/1.jpg', 'public');

Storage::disk('local')->copyToDisk('s3', 'tmp/report.pdf', 'reports/report.pdf', [
    'visibility' => 'private',
    'CacheControl' => 'max-age=31536000',
]);
```

<a id="automatic-streaming" name="automatic-streaming"></a>
### 自动流式传输

将文件流式传输到存储可以显著降低内存占用。如果你希望 Laravel 自动管理将给定文件流式传输到存储位置的过程，可以使用 `putFile` 或 `putFileAs` 方法。该方法接收 `Illuminate\Http\File` 或 `Illuminate\Http\UploadedFile` 实例，并会自动将文件流式传输到你期望的位置：

```php
use Illuminate\Http\File;
use Illuminate\Support\Facades\Storage;

// Automatically generate a unique ID for filename...
$path = Storage::putFile('photos', new File('/path/to/photo'));

// Manually specify a filename...
$path = Storage::putFileAs('photos', new File('/path/to/photo'), 'photo.jpg');
```

关于 `putFile` 方法有几点需要注意。请注意，我们只指定了目录名而没有指定文件名。默认情况下，`putFile` 方法会生成一个唯一 ID 作为文件名。文件的扩展名将通过检查文件的 MIME 类型来确定。`putFile` 方法会返回文件的路径，以便你可以将包含生成的文件名在内的路径存储到数据库中。

`putFile` 和 `putFileAs` 方法还接收一个参数，用于指定存储文件的「可见性」。如果你将文件存储在 Amazon S3 等云磁盘上，并希望该文件能通过生成的 URL 被公开访问，这将特别有用：

```php
Storage::putFile('photos', new File('/path/to/photo'), 'public');
```

<a id="file-uploads" name="file-uploads"></a>
### 文件上传

在 Web 应用中，存储文件最常见的场景之一就是存储用户上传的文件（如照片和文档）。Laravel 通过上传文件实例上的 `store` 方法，使存储上传文件变得非常简单。只需使用你希望存储上传文件的路径调用 `store` 方法即可：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

class UserAvatarController extends Controller
{
    /**
     * Update the avatar for the user.
     */
    public function update(Request $request): string
    {
        $path = $request->file('avatar')->store('avatars');

        return $path;
    }
}
```

关于这个示例有几点需要注意。请注意，我们只指定了目录名，没有指定文件名。默认情况下，`store` 方法会生成一个唯一 ID 作为文件名。文件的扩展名将通过检查文件的 MIME 类型来确定。`store` 方法会返回文件的路径，以便你可以将包含生成的文件名在内的路径存储到数据库中。

你也可以调用 `Storage` 门面上的 `putFile` 方法，执行与上述示例相同的文件存储操作：

```php
$path = Storage::putFile('avatars', $request->file('avatar'));
```

<a id="specifying-a-file-name" name="specifying-a-file-name"></a>
#### 指定文件名

如果你不希望为存储的文件自动分配文件名，可以使用 `storeAs` 方法，它接收路径、文件名和（可选的）磁盘名称作为参数：

```php
$path = $request->file('avatar')->storeAs(
    'avatars', $request->user()->id
);
```

你也可以调用 `Storage` 门面上的 `putFileAs` 方法，它将执行与上述示例相同的文件存储操作：

```php
$path = Storage::putFileAs(
    'avatars', $request->file('avatar'), $request->user()->id
);
```

> [!WARNING]
> 切勿从用户输入中直接获取 `storeAs` 或 `putFileAs` 的文件名参数。攻击者可能会提供类似 `shell.php` 的名称，如果该存储的文件可通过 Web 访问，就会导致其作为 PHP 脚本被执行。请使用 `hashName()` 或系统生成的标识符作为存储的文件名；如果需要展示原始文件名，请将其单独持久化保存。

> [!WARNING]
> 不可打印字符和无效的 Unicode 字符会自动从文件路径中移除。因此，在将文件路径传递给 Laravel 的文件存储方法之前，你可能需要先对其进行清理。文件路径会使用 `League\Flysystem\WhitespacePathNormalizer::normalizePath` 方法进行规范化处理。

<a id="specifying-a-disk" name="specifying-a-disk"></a>
#### 指定磁盘

默认情况下，上传文件的 `store` 方法会使用你的默认磁盘。如果你想指定其他磁盘，请将磁盘名称作为第二个参数传递给 `store` 方法：

```php
$path = $request->file('avatar')->store(
    'avatars/'.$request->user()->id, 's3'
);
```

如果你使用的是 `storeAs` 方法，可以将磁盘名称作为第三个参数传递给该方法：

```php
$path = $request->file('avatar')->storeAs(
    'avatars',
    $request->user()->id,
    's3'
);
```

<a id="other-uploaded-file-information" name="other-uploaded-file-information"></a>
#### 其他上传文件信息

如果你想获取上传文件的原始名称和扩展名，可以使用 `getClientOriginalName` 和 `getClientOriginalExtension` 方法：

```php
$file = $request->file('avatar');

$name = $file->getClientOriginalName();
$extension = $file->getClientOriginalExtension();
```

但是请记住，`getClientOriginalName` 和 `getClientOriginalExtension` 方法被认为是不安全的，因为文件名和扩展名可能会被恶意用户篡改。因此，通常你应该优先使用 `hashName` 和 `extension` 方法来获取给定上传文件的名称和扩展名：

```php
$file = $request->file('avatar');

$name = $file->hashName(); // Generate a unique, random name...
$extension = $file->extension(); // Determine the file's extension based on the file's MIME type...
```
<a id="file-visibility" name="file-visibility"></a>
### 文件可见性

在 Laravel 的 Flysystem 集成中，「可见性」是对跨多个平台的文件权限的抽象。文件可以被声明为 `public` 或 `private`。当文件被声明为 `public` 时，表示你希望该文件通常可以被其他人访问。例如，在使用 S3 驱动时，你可以获取 `public` 文件的 URL。

你可以在通过 `put` 方法写入文件时设置可见性：

```php
use Illuminate\Support\Facades\Storage;

Storage::put('file.jpg', $contents, 'public');
```

如果文件已经被存储，可以通过 `getVisibility` 和 `setVisibility` 方法获取和设置其可见性：

```php
$visibility = Storage::getVisibility('file.jpg');

Storage::setVisibility('file.jpg', 'public');
```

在处理上传的文件时，你可以使用 `storePublicly` 和 `storePubliclyAs` 方法以 `public` 可见性存储上传的文件：

```php
$path = $request->file('avatar')->storePublicly('avatars', 's3');

$path = $request->file('avatar')->storePubliclyAs(
    'avatars',
    $request->user()->id,
    's3'
);
```

<a id="image-manipulation" name="image-manipulation"></a>
### 图像处理

如果你需要在存储上传的图像之前调整其大小、裁剪或转换格式，可以使用 Laravel 的[图像处理功能](/php/docs/13.x/images)：

```php
$path = $request->image('avatar')
    ->cover(400, 400)
    ->toWebp()
    ->storePublicly('avatars', 'public');
```

你也可以从已存储在某个文件系统磁盘上的文件创建图像实例：

```php
$image = Storage::disk('public')->image('avatars/photo.jpg');
```

<a id="local-files-and-visibility" name="local-files-and-visibility"></a>
#### 本地文件与可见性

使用 `local` 驱动时，`public` [可见性](#file-visibility) 对应目录的 `0755` 权限和文件的 `0644` 权限。你可以在应用的 `filesystems` 配置文件中修改这些权限映射：

```php
'local' => [
    'driver' => 'local',
    'root' => storage_path('app'),
    'permissions' => [
        'file' => [
            'public' => 0644,
            'private' => 0600,
        ],
        'dir' => [
            'public' => 0755,
            'private' => 0700,
        ],
    ],
    'throw' => false,
],
```

<a id="deleting-files" name="deleting-files"></a>
## 删除文件

`delete` 方法接收单个文件名或要删除的文件数组：

```php
use Illuminate\Support\Facades\Storage;

Storage::delete('file.jpg');

Storage::delete(['file.jpg', 'file2.jpg']);
```

如有必要，你可以指定要从中删除文件的磁盘：

```php
use Illuminate\Support\Facades\Storage;

Storage::disk('s3')->delete('path/file.jpg');
```

<a id="directories" name="directories"></a>
## 目录

<a id="get-all-files-within-a-directory" name="get-all-files-within-a-directory"></a>
#### 获取目录中的所有文件

`files` 方法返回给定目录中所有文件的数组。如果你想获取给定目录（包括子目录）中所有文件的列表，可以使用 `allFiles` 方法：

```php
use Illuminate\Support\Facades\Storage;

$files = Storage::files($directory);

$files = Storage::allFiles($directory);
```

<a id="get-all-directories-within-a-directory" name="get-all-directories-within-a-directory"></a>
#### 获取目录中的所有目录

`directories` 方法返回给定目录中所有目录的数组。如果你想获取给定目录（包括子目录）中所有目录的列表，可以使用 `allDirectories` 方法：

```php
$directories = Storage::directories($directory);

$directories = Storage::allDirectories($directory);
```

<a id="create-a-directory" name="create-a-directory"></a>
#### 创建目录

`makeDirectory` 方法将创建指定的目录，包括任何所需的子目录：

```php
Storage::makeDirectory($directory);
```

<a id="delete-a-directory" name="delete-a-directory"></a>
#### 删除目录

最后，可以使用 `deleteDirectory` 方法删除目录及其中的所有文件：

```php
Storage::deleteDirectory($directory);
```

<a id="testing" name="testing"></a>
## 测试

`Storage` 门面的 `fake` 方法允许你轻松生成一个虚拟磁盘，结合 `Illuminate\Http\UploadedFile` 类的文件生成工具，可大大简化文件上传的测试。例如：

```php tab=Pest
<?php

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;

test('albums can be uploaded', function () {
    Storage::fake('photos');

    $response = $this->json('POST', '/photos', [
        UploadedFile::fake()->image('photo1.jpg'),
        UploadedFile::fake()->image('photo2.jpg')
    ]);

    // Assert one or more files were stored...
    Storage::disk('photos')->assertExists('photo1.jpg');
    Storage::disk('photos')->assertExists(['photo1.jpg', 'photo2.jpg']);

    // Assert one or more files were not stored...
    Storage::disk('photos')->assertMissing('missing.jpg');
    Storage::disk('photos')->assertMissing(['missing.jpg', 'non-existing.jpg']);

    // Assert that the number of files in a given directory matches the expected count...
    Storage::disk('photos')->assertCount('/wallpapers', 2);

    // Assert that a given directory is empty...
    Storage::disk('photos')->assertDirectoryEmpty('/wallpapers');

    // Assert that the disk contains no files...
    Storage::disk('photos')->assertEmpty();
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_albums_can_be_uploaded(): void
    {
        Storage::fake('photos');

        $response = $this->json('POST', '/photos', [
            UploadedFile::fake()->image('photo1.jpg'),
            UploadedFile::fake()->image('photo2.jpg')
        ]);

        // Assert one or more files were stored...
        Storage::disk('photos')->assertExists('photo1.jpg');
        Storage::disk('photos')->assertExists(['photo1.jpg', 'photo2.jpg']);

        // Assert one or more files were not stored...
        Storage::disk('photos')->assertMissing('missing.jpg');
        Storage::disk('photos')->assertMissing(['missing.jpg', 'non-existing.jpg']);

        // Assert that the number of files in a given directory matches the expected count...
        Storage::disk('photos')->assertCount('/wallpapers', 2);

        // Assert that a given directory is empty...
        Storage::disk('photos')->assertDirectoryEmpty('/wallpapers');

        // Assert that the disk contains no files...
        Storage::disk('photos')->assertEmpty();
    }
}
```

默认情况下，`fake` 方法会删除其临时目录中的所有文件。如果你想保留这些文件，可以改用「persistentFake」方法。有关测试文件上传的更多信息，请参阅 [HTTP 测试文档中关于文件上传的内容](/php/docs/13.x/http-tests#testing-file-uploads)。

> [!WARNING]
> `image` 方法需要 [GD 扩展](https://www.php.net/manual/en/book.image.php)。

<a id="custom-filesystems" name="custom-filesystems"></a>
## 自定义文件系统

Laravel 的 Flysystem 集成开箱即用地提供了对多种「驱动」的支持；然而，Flysystem 并不局限于这些，它还拥有适用于许多其他存储系统的适配器。如果你想在 Laravel 应用中使用这些额外的适配器之一，可以创建一个自定义驱动。

要定义自定义文件系统，你需要一个 Flysystem 适配器。让我们向项目中添加一个社区维护的 Dropbox 适配器：

```shell
composer require spatie/flysystem-dropbox
```

接下来，你可以在应用的某个[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中注册该驱动。为此，你应该使用 `Storage` 门面的 `extend` 方法：

```php
<?php

namespace App\Providers;

use Illuminate\Contracts\Foundation\Application;
use Illuminate\Filesystem\FilesystemAdapter;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\ServiceProvider;
use League\Flysystem\Filesystem;
use Spatie\Dropbox\Client as DropboxClient;
use Spatie\FlysystemDropbox\DropboxAdapter;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        // ...
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Storage::extend('dropbox', function (Application $app, array $config) {
            $adapter = new DropboxAdapter(new DropboxClient(
                $config['authorization_token']
            ));

            return new FilesystemAdapter(
                new Filesystem($adapter, $config),
                $adapter,
                $config
            );
        });
    }
}
```

`extend` 方法的第一个参数是驱动的名称，第二个参数是接收 `$app` 和 `$config` 变量的闭包。该闭包必须返回 `Illuminate\Filesystem\FilesystemAdapter` 的实例。`$config` 变量包含在 `config/filesystems.php` 中为指定磁盘定义的值。

创建并注册该扩展的服务提供者后，你就可以在 `config/filesystems.php` 配置文件中使用 `dropbox` 驱动了。
