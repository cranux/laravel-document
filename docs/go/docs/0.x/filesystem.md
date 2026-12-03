# 文件存储

- [简介](#introduction)
- [配置](#configuration)
    - [public 磁盘](#the-public-disk)
    - [Laravel Cloud 对象存储](#laravel-cloud-object-storage)
    - [兼容 S3 的磁盘](#s3-compatible-disks)
        - [AWS 凭证](#aws-credentials)
    - [通读（Read-through）磁盘](#read-through-disks)
- [获取磁盘实例](#obtaining-disk-instances)
    - [按需磁盘](#on-demand-disks)
- [检索文件](#retrieving-files)
    - [下载文件](#downloading-files)
    - [文件 URL](#file-urls)
    - [临时 URL](#temporary-urls)
    - [文件元数据](#file-metadata)
- [存储文件](#storing-files)
    - [流式传输大文件](#streaming-large-files)
    - [复制和移动文件](#copying-and-moving-files)
    - [文件上传](#file-uploads)
- [删除文件](#deleting-files)
- [目录](#directories)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

应用程序会存储各种类型的文件，例如用户上传的头像、生成的发票以及夜间报告的导出文件。`storage` 包为你提供了一套统一的 API，用于操作服务器磁盘、[Laravel Cloud 对象存储](#laravel-cloud-object-storage)以及兼容 S3 的对象存储中的文件，因此无论文件存储在服务器上还是云端，读写文件的代码都保持一致。

<a id="configuration" name="configuration"></a>
## 配置

文件存放在具名磁盘中，每个磁盘要么是服务器上的一个目录，要么是兼容 S3 的存储中的一个存储桶（Bucket）。`FILESYSTEM_DISK` 环境变量指定了默认磁盘的名称，`storage` 包中的函数默认会使用该磁盘。Laravel 为你预定义了三个磁盘：

| 磁盘 | 位置 | 访问权限 |
| --- | --- | --- |
| `local` | `storage/app/private`（默认磁盘）。 | 你的处理器以及[临时 URL](#temporary-urls)。 |
| `public` | `storage/app/public`。 | 任何人，通过 `/storage` 访问。 |
| `s3` | 设置 `AWS_BUCKET` 后，由 `AWS_*` 变量配置的存储桶。 | 存储桶策略允许的任何人。 |

大多数应用程序只需要使用这些磁盘。如果要添加其他磁盘（例如用于存放文档的目录），请在应用程序选项的 [`configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)中将其添加到 `cfg.Filesystems.Disks` 中，Laravel 会在运行应用程序及其测试时执行该函数。本地磁盘的根目录是相对于应用程序的[基础路径](/go/docs/0.x/configuration#the-base-path)而言的：

```go
// bootstrap/app.go
package bootstrap

import (
	laravel "go.laravel.com"
	"go.laravel.com/config"
)

func Options() laravel.Options {
	return laravel.Options{
		Configure: configure,
		// ...
	}
}

func configure(cfg *config.Config, env *config.Env) {
	cfg.Filesystems.Disks["documents"] = config.LocalDisk{Root: "storage/app/documents"}
}
```

<a id="the-public-disk" name="the-public-disk"></a>
### public 磁盘

`public` 磁盘用于存储任何人都可下载的文件，例如用户头像。Laravel 会在 `/storage` 路径下提供这些文件，因此存储在 `avatars/1.png` 的文件将通过 `https://example.com/storage/avatars/1.png` 提供访问。

你自行添加的本地磁盘在指定 `Mount`（即提供该磁盘文件访问的 URL 路径）之前，不会通过 HTTP 对外提供服务。如果只设置了挂载点，该磁盘中的文件只能通过[临时 URL](#temporary-urls) 下载。设置 `Public` 可允许任何人直接下载它们：

```go
cfg.Filesystems.Disks["images"] = config.LocalDisk{
	Root:   "storage/app/images",
	Mount:  "/images",
	Public: true,
}

cfg.Filesystems.Disks["documents"] = config.LocalDisk{
	Root:  "storage/app/documents",
	Mount: "/documents",
}
```

通过上述配置，任何人都可以从 `https://example.com/images/banners/hero.png` 下载存储在 `images` 磁盘中 `banners/hero.png` 位置的文件，而 `documents` 磁盘中的文件只能通过临时 URL 从 `/documents` 下载。

如果你的应用程序中有路由与磁盘的挂载路径相匹配，你的路由将优先匹配。

<a id="laravel-cloud-object-storage" name="laravel-cloud-object-storage"></a>
### Laravel Cloud 对象存储

当你部署到 [Laravel Cloud](https://laravel.com/cloud) 时，请将上传和生成的文件保存在 [Laravel Cloud 对象存储](https://laravel.com/cloud/docs/resources/object-storage)存储桶中，而不是服务器磁盘上，因为每次部署都会使用全新的磁盘，且你的各个实例之间不共享磁盘。Laravel Cloud 对象存储开箱即用，无需安装任何 AWS SDK。

当你在 Laravel Cloud 控制面板中将存储桶挂载到某个环境时，Laravel 会以你选择的磁盘名称为该存储桶添加一个磁盘。该磁盘会替换任何同名的内置磁盘（例如 `local` 或 `public`），从而让你的应用程序无需修改代码即可在开发环境中使用本地磁盘、在生产环境中使用 Cloud 存储桶。如果你在控制面板中将某个存储桶标记为该环境的默认磁盘，`storage` 包中的函数就会使用该存储桶。

存储桶的可见性适用于其中的所有文件。公共存储桶中的文件在该存储桶的公共域名下拥有[公开 URL](#file-urls)，而私有存储桶中的文件只能通过[临时 URL](#temporary-urls) 下载，临时 URL 的有效期最长为七天。如果你的应用程序同时需要存储公开文件和私有文件，请挂载一个私有存储桶作为默认磁盘，并挂载一个名为 `public` 的公共存储桶。

如果要从 Laravel Cloud 外部（例如在本地开发期间）访问 Laravel Cloud 存储桶，请在 `configure` 函数中添加一个 `config.CloudDisk`，并填入控制面板中的存储桶名称、端点（Endpoint）和访问密钥。对于私有存储桶，请省略 `URL`：

```go
cfg.Filesystems.Disks["avatars"] = config.CloudDisk{
	Bucket:   "avatars",
	Endpoint: env.String("CLOUD_BUCKET_ENDPOINT", ""),
	URL:      "https://avatars.laravel.cloud",
	Credentials: config.AWSCredentials{
		AccessKeyID:     env.String("CLOUD_BUCKET_KEY", ""),
		SecretAccessKey: env.String("CLOUD_BUCKET_SECRET", ""),
	},
}
```

<a id="s3-compatible-disks" name="s3-compatible-disks"></a>
### 兼容 S3 的磁盘

要在 Amazon S3 或其他兼容 S3 的对象存储中保存文件，请在 `.env` 文件中设置 `AWS_*` 变量。设置 `AWS_BUCKET` 后会自动添加 `s3` 磁盘，并且 Laravel 会自行对发往 S3 的请求进行签名，因此无需安装任何 AWS SDK。如果你省略访问密钥（Access Key）和密钥（Secret），Laravel 会像 AWS 命令行工具那样查找[凭证](#aws-credentials)，例如从 EC2 或 ECS IAM 角色中获取：

```ini
FILESYSTEM_DISK=s3

AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_DEFAULT_REGION=us-east-1
AWS_BUCKET=your-bucket
```

`s3` 磁盘适用于任何兼容 S3 的服务，包括 Cloudflare R2、DigitalOcean Spaces 和 MinIO。请将 `AWS_ENDPOINT` 设置为你的服务商的端点，对于 MinIO 等需要使用路径样式（Path-style）URL 的服务商，请启用 `AWS_USE_PATH_STYLE_ENDPOINT`。对于 Cloudflare R2，还需将 `AWS_DEFAULT_REGION` 设置为 `auto`：

```ini
AWS_ENDPOINT=https://objects.example.com
AWS_USE_PATH_STYLE_ENDPOINT=true
AWS_URL=https://cdn.example.com
```

`AWS_URL` 用于设置该磁盘[公开文件 URL](#file-urls) 的前缀，例如你的 CDN 域名。文件是否可公开读取由你的存储桶策略控制。Laravel 绝不会更改文件的权限，因此指向私有存储桶中文件的公开 URL 并不会将该文件暴露出去。

要配置另一个 S3 存储桶，请在 `configure` 函数中添加一个 `config.S3Disk`。你还可以设置 `Credentials`、`Endpoint`、`PathStyle` 和 `URL` 来进一步自定义该磁盘：

```go
cfg.Filesystems.Disks["documents"] = config.S3Disk{
	Bucket:    "acme-documents",
	Region:    "eu-west-1",
	Endpoint:  "https://objects.example.com",
	PathStyle: true,
	URL:       "https://documents.example.com",
	Credentials: config.AWSCredentials{
		AccessKeyID:     env.String("DOCS_AWS_ACCESS_KEY_ID", ""),
		SecretAccessKey: env.String("DOCS_AWS_SECRET_ACCESS_KEY", ""),
	},
}
```

<a id="aws-credentials" name="aws-credentials"></a>
#### AWS 凭证

在 AWS 上，你通常会为服务器分配一个 IAM 角色，而不是将长期有效的密钥复制到 `.env` 中。当磁盘未配置密钥时，Laravel 会依次在 `AWS_*` 环境变量、`AWS_PROFILE` 指定的配置文件（Profile），以及 EC2、ECS 或 EKS 分配给服务器的角色中查找凭证，并在角色的临时凭证过期前自动刷新。如果未设置 `AWS_DEFAULT_REGION`，Laravel 会在相同的位置查找区域（Region），如果均未设置，则默认使用 `us-east-1`。

在你自己的机器上，你可以设置 `AWS_PROFILE`，使其使用你已在 AWS 命令行工具中配置的配置文件，包括通过 `aws sso login` 登录的配置文件：

```ini
AWS_PROFILE=acme-staging
AWS_BUCKET=acme-staging-uploads
```

<a id="read-through-disks" name="read-through-disks"></a>
### 通读（Read-through）磁盘

当你将文件从一个磁盘迁移到另一个磁盘（例如从本地存储迁移到 S3）时，通读磁盘可以让你的应用程序在迁移期间保持在线运行。读取操作会先检查主磁盘，如果主磁盘中不存在该文件，则回退到备用磁盘，而写入操作始终只写入主磁盘：

```go
cfg.Filesystems.Disks["uploads"] = config.ReadThroughDisk{Primary: "s3", Fallback: "local"}
```

默认情况下，当读取操作在回退磁盘上找到文件时，Laravel 会将该文件复制到主磁盘，以便后续读取能直接从主磁盘获取。如果复制失败，Laravel 会记录失败日志，但读取操作仍会成功，除非你将 `Promotion` 设置为 `config.PromoteRequired`。如果希望将文件保留在回退磁盘上不进行复制，请将 `Promotion` 设置为 `config.PromoteNever`。

删除文件时会同时从两个磁盘中移除该文件，因此旧副本不会再次从回退磁盘中出现。

<a id="obtaining-disk-instances" name="obtaining-disk-instances"></a>
## 获取磁盘实例

`storage` 包中的函数默认作用于你的默认磁盘。每个函数的第一个参数都是上下文（Context），在处理器中你可以直接传入请求对象。例如，下面这个处理器会将一份 CSV 报告写入默认磁盘：

```go
package reports

import (
	"go.laravel.com/storage"
	"go.laravel.com/web"
)

func Store(r *web.Request) *web.Response {
	err := storage.Put(r, "reports/monthly.csv", []byte("name,total\nTaylor,42\n"))
	if err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

要操作指定的磁盘，请将其名称传给 `storage.Use`，它会返回一个磁盘实例，该实例为包中的每个函数都提供了对应的方法。如果你的配置中没有该名称的磁盘，调用将会触发 panic：

```go
err := storage.Use("s3").Put(r, "reports/monthly.csv", []byte("name,total\nTaylor,42\n"))
```

存储函数可在应用程序运行的任何地方使用，包括处理器、[控制台命令](/go/docs/0.x/console)和[队列任务](/go/docs/0.x/queues)。在处理器之外，请传入你收到的 `ctx`。路径均相对于磁盘根目录，因此 `local` 磁盘上的 `reports/monthly.csv` 对应于 `storage/app/private/reports/monthly.csv`。以 `/` 开头或包含 `..` 片段的路径会失败，并返回一个匹配 `fs.ErrInvalid` 的错误。

少数函数（例如 `web.DiskDownload`）接收的是磁盘实例而非磁盘名称。对于这类函数，`storage.From(ctx)` 会返回默认磁盘，而它的 `Disk` 方法则可根据名称返回另一个磁盘，例如 `storage.From(r).Disk("public")`。

<a id="on-demand-disks" name="on-demand-disks"></a>
### 按需磁盘

当你需要使用未在配置中定义的磁盘时（例如传给控制台命令的某个目录），可以使用 `storage.From(ctx)` 的 `Build` 方法来构建一个磁盘：

```go
import (
	"go.laravel.com/config"
	"go.laravel.com/storage"
)

imports, err := storage.From(ctx).Build(config.LocalDisk{Root: "/var/imports"})
if err != nil {
	return err
}

orders, err := imports.Get(ctx, "orders.csv")
```

Laravel 不会为动态构建的本地磁盘提供 HTTP 服务，因此它没有挂载点，也无法生成 URL，但仍可用于发送[下载文件](#downloading-files)。动态构建的 S3 或 Laravel Cloud 磁盘则可以像往常一样生成公开 URL 和临时 URL。

<a id="retrieving-files" name="retrieving-files"></a>
## 检索文件

使用 `storage.Get` 读取文件的字节内容，或使用 `storage.JSON` 将 JSON 文件解码为你放在方括号中指定的类型，例如你自定义的设置结构体：

```go
import "go.laravel.com/storage"

type Settings struct {
	Theme         string `json:"theme"`
	Notifications bool   `json:"notifications"`
}

contents, err := storage.Get(r, "reports/monthly.csv")

settings, err := storage.JSON[Settings](r, "settings.json")
```

由于 `Get` 和 `JSON` 会将整个文件读入内存，因此它们会拒绝超过 8 MiB 的文件，并返回一个匹配 `storage.ErrTooLarge` 的错误。对于更大的文件，请使用 `GetWithLimit` 提高限制，或者使用 `ReadStream` 打开文件并按需流式读取。`ReadStream` 返回的 `*storage.File` 实现了 `io.ReadSeekCloser` 接口，因此你可以将其传递给任何读取 `io.Reader` 的函数，例如 `csv.NewReader`。使用完毕后请关闭该文件：

```go
contents, err := storage.GetWithLimit(ctx, "exports/orders.csv", 32<<20)

file, err := storage.ReadStream(ctx, "exports/orders.csv")
if err != nil {
	return err
}
defer file.Close()

orders := csv.NewReader(file)

// Read each order...
```

使用 `storage.Exists` 或 `storage.Missing` 检查文件是否存在：

```go
exists, err := storage.Exists(r, "reports/monthly.csv")
```

读取不存在的文件会失败，并返回一个匹配 `fs.ErrNotExist` 的错误。如果在处理器中使用 `web.Fail` 返回该错误，将会生成 `500` 响应，因为内部文件缺失通常意味着存在 Bug。而当文件名由请求指定时，应改为返回 `404` 响应：

```go
package reports

import (
	"errors"
	"io/fs"
	"net/http"

	"go.laravel.com/storage"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	contents, err := storage.Get(r, "reports/"+r.PathValue("name"))
	if errors.Is(err, fs.ErrNotExist) {
		return web.Abort(http.StatusNotFound)
	}
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(string(contents))
}
```
<a id="downloading-files" name="downloading-files"></a>
### 下载文件

从处理器返回 `web.DiskDownload` 可提示浏览器保存文件。浏览器会以你传入的名称保存该文件；如果传入 `""`，则使用路径中的文件名保存。如果希望直接在浏览器中显示文件（例如 PDF 或图片），请返回 `web.DiskFile`。当文件不存在时，两者都会响应 `404`：

```go
package invoices

import (
	"go.laravel.com/storage"
	"go.laravel.com/web"
)

func Download(r *web.Request) *web.Response {
	// Verify that the user is authorized to view this invoice...

	path := "invoices/" + r.PathValue("invoice") + ".pdf"

	return web.DiskDownload(storage.From(r), path, "Invoice.pdf")
}
```

由于下载请求会经过你的处理器，因此你可以对每次请求进行授权。对于发票等私有文件，请使用 `web.DiskDownload`，而不要暴露公开 URL。

<a id="file-urls" name="file-urls"></a>
### 文件 URL

调用 `URL` 可获取文件在 `public` 磁盘、设置了 `Public` 的本地磁盘、公开的 Laravel Cloud 存储桶或 S3 磁盘上的公开 URL：

```go
link, err := storage.Use("public").URL(r, "avatars/1.png")
```

在 `public` 磁盘上，这会返回 `https://example.com/storage/avatars/1.png`。在公开的 Laravel Cloud 存储桶上，它会返回该存储桶公开域名下的 URL。在 S3 磁盘上，如果你设置了 `AWS_URL`，则会使用该值；否则使用存储桶自身的 URL。

<a id="temporary-urls" name="temporary-urls"></a>
### 临时 URL

要授予对私有文件的限时访问权限，请生成签名临时 URL：

```go
link, err := storage.TemporaryURL(r, "invoices/1.pdf", 5*time.Minute)
```

在本地磁盘上，Laravel 会使用你的应用密钥对 URL 进行签名，并通过该磁盘的[挂载路径](#the-public-disk)提供文件访问。在 S3 和 Laravel Cloud 上，签名 URL 会将浏览器直接引导至你的存储桶。

你也可以让浏览器将文件直接上传到磁盘，从而避免视频等大文件在 S3 或 Laravel Cloud 场景下经过你的应用程序中转。`TemporaryUploadURL` 会返回签名 URL，以及浏览器必须发送的 HTTP 方法和请求头：

```go
upload, err := storage.TemporaryUploadURL(r, "incoming/video.mp4", 5*time.Minute)
if err != nil {
	return web.Fail(err)
}

return web.JSON(map[string]any{
	"url":     upload.URL,
	"method":  upload.Method,
	"headers": upload.Header,
})
```

<a id="file-metadata" name="file-metadata"></a>
### 文件元数据

使用 `Size`、`LastModified` 和 `MimeType` 可读取文件的单项详情，或者调用磁盘的 `Metadata` 方法一次读取全部三项信息。`Metadata` 会返回一个包含 `Size`、`ContentType` 和 `LastModified` 字段的 `storage.Metadata`：

```go
size, err := storage.Size(r, "reports/monthly.csv")
modified, err := storage.LastModified(r, "reports/monthly.csv")
mimeType, err := storage.MimeType(r, "reports/monthly.csv")

metadata, err := storage.From(r).Metadata(r, "reports/monthly.csv")
```

由于 MIME 类型来源于文件名或存储服务，而非文件的字节内容，因此请勿依赖 `MimeType` 进行安全检查。

<a id="storing-files" name="storing-files"></a>
## 存储文件

使用 `storage.Put` 写入文件，如果该路径下已存在文件则会将其替换。例如，下面的代码存储了一份 CSV 报告以及通过 [HTTP 客户端](/go/docs/0.x/http-client) 获取的头像，其中响应的 `Body` 保存了字节内容：

```go
import (
	"go.laravel.com/httpclient"
	"go.laravel.com/storage"
)

err := storage.Put(r, "reports/monthly.csv", []byte("name,total\nTaylor,42\n"))

avatar, err := httpclient.EnsureSuccessful().Get(r, "https://example.com/avatars/taylor.png")
if err != nil {
	return web.Fail(err)
}

err = storage.Put(r, "avatars/1.png", avatar.Body)
```

<a id="streaming-large-files" name="streaming-large-files"></a>
### 流式处理大文件

`Put` 会将整个文件保存在内存中。对于视频或数据库导出等大文件，请使用 `WriteStream`，它会在数据到达时将 `io.Reader` 的内容写入存储。例如，以下来自导入命令的函数会将合作方的导出数据[流式传输](/go/docs/0.x/http-client#streaming-responses)到 S3：

```go
package commands

import (
	"context"
	"net/http"

	"go.laravel.com/httpclient"
	"go.laravel.com/storage"
)

func importOrders(ctx context.Context) error {
	export, err := httpclient.EnsureSuccessful().
		Stream(ctx, http.MethodGet, "https://partner.example.com/exports/orders.csv")
	if err != nil {
		return err
	}
	defer export.Body.Close()

	return storage.Use("s3").WriteStream(ctx, "exports/orders.csv", export.Body)
}
```

要从存储中流式读取文件，请使用 [`ReadStream`](#retrieving-files) 打开它。它返回的文件是一个 `io.Reader`，因此你可以直接将其传递给另一个磁盘上的 `WriteStream`。

<a id="copying-and-moving-files" name="copying-and-moving-files"></a>
### 复制与移动文件

使用 `Copy` 和 `Move` 可在同一个磁盘内复制或移动文件，或者使用 `CopyToDisk` 和 `MoveToDisk` 将文件传输到另一个磁盘。`CopyToDisk` 和 `MoveToDisk` 的最后一个参数是目标磁盘上的路径；传入 `""` 则保留原路径：

```go
err := storage.Copy(r, "reports/annual.pdf", "archive/annual.pdf")

local := storage.Use("local")
s3 := storage.Use("s3")

err = local.CopyToDisk(r, "reports/annual.pdf", s3, "")

err = local.MoveToDisk(r, "reports/annual.pdf", s3, "archive/annual.pdf")
```

将文件移动到另一个磁盘时，会先执行复制操作，仅当复制成功后才会删除原文件。

<a id="file-uploads" name="file-uploads"></a>
### 文件上传

用户上传的文件（例如头像和文档）会作为 `*web.Upload` 字段出现在[已验证的结构体](/go/docs/0.x/validation#files)中。调用 `Store` 并传入磁盘和目录，即可使用随机生成的名称以及与文件内容匹配的扩展名来保存文件。`Store` 会返回存储路径，以便你将其保存到数据库中：

```go
package avatars

import (
	"go.laravel.com/storage"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"
)

type UpdateAvatar struct {
	Avatar *web.Upload `json:"avatar"`
}

func (f *UpdateAvatar) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Avatar, rule.Required, rule.Image, rule.Max(2048)),
	)
}

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[UpdateAvatar]()
	if err != nil {
		return web.Fail(err)
	}

	path, err := form.Avatar.Store(r, storage.Use("public"), "avatars")
	if err != nil {
		return web.Fail(err)
	}

	// Save the path on the user...

	return web.Back()
}
```

要将文件存储到默认磁盘，请传入 `storage.From(r)`。如果要自行指定文件名，请使用 `StoreAs`。例如，下面这个位于需要用户登录的路由上的处理器，会以用户的 ID 来命名每个头像文件：

```go
import (
	"fmt"

	"go.laravel.com/storage"
	"go.laravel.com/web"

	"app/models"
)

func Update(r *web.Request) *web.Response {
	form, err := r.Validate[UpdateAvatar]()
	if err != nil {
		return web.Fail(err)
	}

	user := r.User[models.User]()
	name := fmt.Sprintf("%d.%s", user.ID, form.Avatar.Extension())

	if _, err := form.Avatar.StoreAs(r, storage.Use("public"), "avatars", name); err != nil {
		return web.Fail(err)
	}

	return web.Back()
}
```

`Extension` 检查的是文件的字节内容而非客户端发送的文件名，因此一旦通过 `Image` 规则验证，它始终会返回诸如 `png` 或 `jpg` 之类的图片扩展名。

切勿将上传文件的 `Name` 传给 `StoreAs`，因为该值由用户控制，可能会导致覆盖其他用户的文件。要了解更多关于检查上传文件的内容，请参阅请求指南中的[文件](/go/docs/0.x/requests#files)一节。

<a id="deleting-files" name="deleting-files"></a>
## 删除文件

使用 `storage.Delete` 可删除文件。删除不存在的路径也会成功完成而不会报错：

```go
err := storage.Delete(r, "avatars/1.png")
```

<a id="directories" name="directories"></a>
## 目录

使用 `Files` 可列出目录中的文件，使用 `AllFiles` 则还会包含嵌套子目录中的文件。类似地，`Directories` 和 `AllDirectories` 分别用于列出直接子目录和嵌套子目录。它们各自返回一个由路径和错误组成的迭代器，供你遍历：

```go
for path, err := range storage.Files(r, "reports") {
	if err != nil {
		return web.Fail(err)
	}

	// Use the path...
}
```

使用 `MakeDirectory` 可创建目录及任何缺失的父目录，使用 `DirectoryExists` 可检查目录是否存在。使用 `DeleteDirectory` 可删除目录及其中的所有内容：

```go
err := storage.MakeDirectory(r, "reports/2026")

exists, err := storage.DirectoryExists(r, "reports/2026")

err = storage.DeleteDirectory(r, "reports/2025")
```

<a id="testing" name="testing"></a>
## 测试

在构建测试客户端时，将需要模拟的磁盘传给 `laraveltest.FakeDisk`，Laravel 会在测试期间将每个磁盘（包括 `s3`）替换为一个隔离的空临时目录。不传入磁盘名称调用 `laraveltest.FakeDisk()` 会模拟默认磁盘。随后，`client.Disk` 会返回该磁盘并提供针对其文件的断言方法：

```go
package feature_test

import (
	"fmt"
	"os"
	"testing"

	"go.laravel.com/laraveltest"
	"go.laravel.com/webtest"

	"app/database/factories"
	"app/tests"
)

func TestUsersCanUploadAnAvatar(t *testing.T) {
	client := tests.New(t, laraveltest.FakeDisk("public"))
	user := client.Create(factories.User)

	avatar, err := os.ReadFile("testdata/avatar.png")
	if err != nil {
		t.Fatal(err)
	}

	client.ActingAs(&user).Upload("/avatar", nil, webtest.File{
		Field:   "avatar",
		Name:    "avatar.png",
		Content: avatar,
	})

	client.Disk("public").AssertExists(fmt.Sprintf("avatars/%d.png", user.ID))
}
```

模拟磁盘还提供了 `AssertMissing` 和 `AssertContents`，用于检查文件是否不存在或是否包含完全一致的内容。模拟磁盘会保留其挂载路径，因此它的 URL 依然可以正常工作，而模拟的 S3 磁盘会在 `/<name>` 下提供文件访问。每个测试的模拟磁盘都是各自独立的目录，因此并发运行的测试之间绝不会共享文件。要了解更多关于在测试中发送文件的内容，请参阅测试指南中的[上传文件](/go/docs/0.x/testing#uploading-files)一节。
