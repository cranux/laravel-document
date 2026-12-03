# 图像处理

- [简介](#introduction)
- [安装](#installation)
    - [配置](#configuration)
- [读取图像](#reading-images)
    - [上传文件](#uploaded-files)
    - [存储文件](#storage-files)
    - [其他来源](#other-sources)
- [处理图像](#manipulating-images)
    - [调整图像大小](#resizing-images)
    - [其他变换](#other-transformations)
- [编码图像](#encoding-images)
- [存储图像](#storing-images)
- [检查图像](#inspecting-images)
- [图像驱动](#image-drivers)
    - [自定义图像驱动](#custom-image-drivers)
    - [自定义变换](#custom-transformations)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 提供了流畅的图像处理 API，使你可以使用与整个框架一致的富有表现力的约定来调整大小、裁剪、编码和存储图像。Laravel 的图像功能由 [Intervention Image](https://image.intervention.io/) 提供支持，并支持 GD 和 Imagick PHP 扩展。

在处理上传文件、存储在 Laravel [文件系统磁盘](/php/docs/13.x/filesystem)上的文件、本地文件、远程 URL 或原始图像字节数据时，图像 API 非常实用：

```php
use Illuminate\Support\Facades\Image;

$path = Image::fromStorage('avatars/photo.jpg', 'public')
    ->cover(400, 400)
    ->toWebp()
    ->quality(80)
    ->storePublicly('avatars', 'public');
```

> [!NOTE]
> 图像处理可能会消耗大量 CPU 和内存资源。请考虑在[队列任务](/php/docs/13.x/queues)中执行大型图像处理工作负载，而不是在接收上传的 HTTP 请求期间直接处理。

<a id="installation" name="installation"></a>
## 安装

在使用 Laravel 的图像处理功能之前，请先通过 Composer 安装 Intervention Image 扩展包：

```shell
composer require intervention/image:^4.0
```

你还需要确保你的 PHP 环境已安装 GD 或 Imagick 扩展之一，具体取决于你的应用将使用哪个驱动。

<a id="configuration" name="configuration"></a>
### 配置

Laravel 的图像配置文件位于 `config/images.php`。如果你的应用没有 `images` 配置文件，可以使用 `config:publish` Artisan 命令发布它：

```shell
php artisan config:publish images
```

图像配置文件允许你指定应用的默认图像驱动。你也可以使用 `IMAGE_DRIVER` 环境变量来指定默认驱动。支持的驱动有 `gd` 和 `imagick`：

```ini
IMAGE_DRIVER=imagick
```

<a id="reading-images" name="reading-images"></a>
## 读取图像

`Image` 门面提供了多种从常见来源读取图像的方法。图像内容采用延迟加载，因此通常直到图像被处理或请求其字节数据时，才会真正读取来源。

<a id="uploaded-files" name="uploaded-files"></a>
### 上传文件

你可以使用 `image` 方法从传入请求中获取上传的图像。该方法会为上传的文件返回一个 `Illuminate\Image\Image` 实例，如果文件不存在则返回 `null`：

```php
use Illuminate\Http\Request;

Route::post('/avatar', function (Request $request) {
    $request->validate(['avatar' => ['required', 'image']]);

    $path = $request->image('avatar')
        ->cover(400, 400)
        ->toWebp()
        ->storePublicly('avatars', 'public');

    // ...
});
```

或者，你也可以使用 `fromUpload` 方法从 `Illuminate\Http\UploadedFile` 实例创建图像实例：

```php
use Illuminate\Support\Facades\Image;

$image = Image::fromUpload($request->file('avatar'));
```

当从上传的文件创建图像时，你可以使用 `file` 方法获取底层的上传文件：

```php
$file = $image->file();
```

<a id="storage-files" name="storage-files"></a>
### 存储文件

你可以使用 `fromStorage` 方法，从应用某个[文件系统磁盘](/php/docs/13.x/filesystem)上存储的文件创建图像实例。第一个参数是文件路径，第二个参数是磁盘名称：

```php
use Illuminate\Support\Facades\Image;

$image = Image::fromStorage('avatars/photo.jpg', disk: 'public');
```

你也可以直接使用文件系统磁盘实例的 `image` 方法创建图像实例：

```php
use Illuminate\Support\Facades\Storage;

$image = Storage::disk('public')->image('avatars/photo.jpg');
```

<a id="other-sources" name="other-sources"></a>
### 其他来源

`Image` 门面还包含用于从原始字节、本地文件路径、远程 URL 以及 Base64 编码字符串创建图像实例的方法：

```php
use Illuminate\Support\Facades\Image;

$image = Image::fromBytes($contents);
$image = Image::fromBase64($base64);
$image = Image::fromPath(storage_path('app/avatars/photo.jpg'));
$image = Image::fromUrl('https://example.com/photo.jpg');
```

<a id="manipulating-images" name="manipulating-images"></a>
## 处理图像

图像实例是不可变的。每个处理方法都会返回一个新的图像实例，并将相应的变换附加到其处理管道中，从而支持流畅的链式调用：

```php
$image = $request->image('avatar')
    ->orient()
    ->cover(400, 400)
    ->sharpen(10);
```

变换会按照添加到图像管道中的顺序进行处理，并且图像只会在最后进行一次编码。

<a id="resizing-images" name="resizing-images"></a>
### 调整图像大小

`resize` 方法会将图像调整为指定的尺寸。你可以同时提供宽度和高度，或者使用命名参数仅提供其中一个维度：

```php
$image = $image->resize(800, 600);
$image = $image->resize(width: 800);
$image = $image->resize(height: 600);
```

`scale` 方法会按比例缩小图像，使其适应指定的尺寸。该方法永远不会放大图像：

```php
$image = $image->scale(800, 600);
$image = $image->scale(width: 800);
$image = $image->scale(height: 600);
```

`cover` 方法会调整图像大小并裁剪，使其完全覆盖指定的尺寸：

```php
$image = $image->cover(400, 400);
```

`contain` 方法会在保留完整图像的前提下调整其大小，使其适应指定的尺寸。如有必要，空白区域将使用可选的背景颜色进行填充：

```php
$image = $image->contain(400, 400);
$image = $image->contain(400, 400, '#ffffff');
$image = $image->contain(400, 400, 'dominant');
```

你可以将 `dominant` 指定为背景颜色，以使用图像的主色调填充空白区域。

你可以使用 `crop` 方法裁剪图像。前两个参数是期望的宽度和高度，可选的第三个和第四个参数用于指定裁剪的 `x` 和 `y` 坐标：

```php
$image = $image->crop(300, 200);
$image = $image->crop(300, 200, x: 50, y: 25);
```

<a id="other-transformations" name="other-transformations"></a>
### 其他变换

Laravel 还提供了多种其他的图像变换方法：

```php
$image = $image->orient();
$image = $image->rotate(90);
$image = $image->rotate(90, '#ffffff');
$image = $image->rotate(90, 'dominant');
$image = $image->blur(5);
$image = $image->grayscale();
$image = $image->sharpen(10);
$image = $image->flipVertically();
$image = $image->flipHorizontally();
```

`orient` 方法会根据图像的 EXIF 方向数据旋转图像。`rotate` 方法会将图像按指定角度顺时针旋转，并接受一个可选的背景颜色。`blur` 和 `sharpen` 方法接受 `0` 到 `100` 之间的值。

<a id="conditional-transformations" name="conditional-transformations"></a>
#### 条件变换

图像实例支持 Laravel 的 `Conditionable` Trait，允许你使用 `when` 和 `unless` 方法有条件地应用变换：

```php
$image = $request->image('avatar')
    ->when($request->boolean('crop'), fn ($image) => $image->cover(400, 400))
    ->unless($request->boolean('preserve_format'), fn ($image) => $image->toWebp());
```

<a id="encoding-images" name="encoding-images"></a>
## 编码图像

默认情况下，处理后的图像会使用其原始格式进行编码。不过，你也可以在获取或存储图像之前将其转换为其他受支持的格式：

```php
$image = $image->toWebp();
$image = $image->toJpg();
$image = $image->toJpeg();
$image = $image->toPng();
$image = $image->toGif();
$image = $image->toAvif();
$image = $image->toBmp();
```

你可以使用 `quality` 方法设置输出质量。质量值将被限制在 `1` 到 `100` 之间：

```php
$image = $image->toWebp()->quality(80);
```

`optimize` 方法是一个便捷的快捷方式，用于将图像转换为指定格式并设置其质量。默认情况下，图像会被优化为质量为 `70` 的 WebP 图像：

```php
$image = $image->optimize();

$image = $image->optimize(format: 'jpg', quality: 85);
```

你可以将处理后的图像内容作为字节字符串、Base64 编码字符串或 Data URI 获取：

```php
$bytes = $image->toBytes();
$base64 = $image->toBase64();
$dataUri = $image->toDataUri();
```

图像实例也可以强制转换为字符串，以获取 Data URI：

```php
$dataUri = (string) $image;
```

<a id="storing-images" name="storing-images"></a>
## 存储图像

`store` 方法会将处理后的图像存储到应用的某个文件系统磁盘上。与上传文件类似，Laravel 会生成一个唯一的文件名并返回存储路径。第二个参数可用于指定磁盘：

```php
$path = $request->image('avatar')
    ->cover(400, 400)
    ->store(path: 'avatars');

$path = $request->image('avatar')
    ->cover(400, 400)
    ->store(path: 'avatars', disk: 's3');
```

你可以使用 `storeAs` 方法指定存储的文件名：

```php
$path = $request->image('avatar')
    ->cover(400, 400)
    ->storeAs(path: 'avatars', name: 'avatar.jpg', disk: 'public');
```

`storePublicly` 和 `storePubliclyAs` 方法会以 `public` 可见性存储图像：

```php
$path = $request->image('avatar')
    ->cover(400, 400)
    ->storePublicly(path: 'avatars', disk: 'public');

$path = $request->image('avatar')
    ->cover(400, 400)
    ->storePubliclyAs(path: 'avatars', name: 'avatar.webp', disk: 'public');
```

如果无法存储图像，这些存储方法将返回 `false`。

<a id="inspecting-images" name="inspecting-images"></a>
## 检查图像

你可以使用以下方法获取图像的 MIME 类型、扩展名、尺寸、宽度、高度和主色调：

```php
$mimeType = $image->mimeType();
$extension = $image->extension();

[$width, $height] = $image->dimensions();
$width = $image->width();
$height = $image->height();

$dominantColor = $image->dominantColor();
```

这些方法会作用于处理后的图像。例如，在调用 `cover(400, 400)` 之后调用 `width` 将返回 `400`。

<a id="image-drivers" name="image-drivers"></a>
## 图像驱动

<a id="custom-image-drivers" name="custom-image-drivers"></a>
### 自定义图像驱动

Laravel 的图像管理器继承了 Laravel 基础的 `Illuminate\Support\Manager` 类。这意味着你可以使用图像管理器和 `Image` 门面上的 `extend` 方法来注册自定义图像驱动。

自定义图像驱动应实现 `Illuminate\Contracts\Image\Driver` 接口。`process` 方法接收原始图像内容以及应应用于该图像的有序 `Illuminate\Image\ImagePipeline`，并应返回处理后的图像字节数据。`dimensions` 方法应返回图像的宽度和高度，而 `dominantColor` 方法应以十六进制字符串形式返回图像的平均颜色：

```php
<?php

namespace App\Images;

use Illuminate\Contracts\Image\Driver;
use Illuminate\Image\ImagePipeline;

class VipsDriver implements Driver
{
    /**
     * Process the given image contents with the specified pipeline.
     */
    public function process(string $contents, ImagePipeline $pipeline): string
    {
        // Apply the pipeline's transformations and output options...

        return $contents;
    }

    /**
     * Get the dimensions of the given image contents.
     */
    public function dimensions(string $contents): array
    {
        // Read the image's width and height...

        return [0, 0];
    }

    /**
     * Get the dominant (average) color of the image as a hex string.
     */
    public function dominantColor(string $contents): string
    {
        // Calculate the image's average color...

        return '#000000';
    }

    /**
     * Register a transformation handler.
     */
    public function transformUsing(string $transformation, callable $callback): static
    {
        // Store the handler so it may be applied while processing the pipeline...

        return $this;
    }
}
```

> [!NOTE]
> 要更好地了解如何实现自定义图像驱动，你可以查看框架内置的 `Illuminate\Image\Drivers\InterventionDriver` 类。

实现自定义驱动后，你可以使用 `Image` 门面的 `extend` 方法注册它。通常，这应该在服务提供者的 `boot` 方法中完成：

```php
use App\Images\VipsDriver;
use Illuminate\Contracts\Foundation\Application;
use Illuminate\Support\Facades\Image;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Image::extend('vips', function (Application $app) {
        return new VipsDriver;
    });
}
```

注册驱动后，你可以使用 `using` 方法为特定图像使用该驱动：

```php
$image = $request->image('avatar')
    ->using('vips')
    ->cover(400, 400);
```

你也可以使用应用 `config/images.php` 配置文件中的 `default` 选项或 `IMAGE_DRIVER` 环境变量，将自定义驱动配置为应用的默认图像驱动：

```ini
IMAGE_DRIVER=vips
```

<a id="custom-transformations" name="custom-transformations"></a>
### 自定义变换

应用和扩展包可以通过创建一个实现 `Illuminate\Contracts\Image\Transformation` 契约的类来定义自定义变换。然后，可以使用 `transform` 方法将自定义变换添加到图像管道中：

```php
<?php

namespace App\Images\Transformations;

use Illuminate\Contracts\Image\Transformation;

class Pixelate implements Transformation
{
    public function __construct(
        public readonly int $size,
    ) {
        //
    }
}
```

接下来，使用 `Image` 门面的 `transformUsing` 方法为该变换和驱动注册处理器。通常，这应该在服务提供者的 `boot` 方法中完成：

```php
use App\Images\Transformations\Pixelate;
use Illuminate\Support\Facades\Image;
use Intervention\Image\Interfaces\ImageInterface;

Image::transformUsing('gd', Pixelate::class, function (ImageInterface $image, Pixelate $transformation) {
    return $image->pixelate($transformation->size);
});
```

注册变换处理器后，你就可以将该变换应用于图像了：

```php
use App\Images\Transformations\Pixelate;

$image = $request->image('avatar')
    ->transform(new Pixelate(12))
    ->store('avatars');
```
