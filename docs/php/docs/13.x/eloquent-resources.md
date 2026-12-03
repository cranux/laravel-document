# Eloquent：API 资源

- [简介](#introduction)
- [生成资源](#generating-resources)
- [概念概览](#concept-overview)
    - [资源集合](#resource-collections)
- [编写资源](#writing-resources)
    - [数据包裹](#data-wrapping)
    - [分页](#pagination)
    - [条件属性](#conditional-attributes)
    - [条件关联](#conditional-relationships)
    - [添加元数据](#adding-meta-data)
- [JSON:API 资源](#jsonapi-resources)
    - [生成 JSON:API 资源](#generating-jsonapi-resources)
    - [定义属性](#defining-jsonapi-attributes)
    - [定义关联](#defining-jsonapi-relationships)
    - [资源类型与 ID](#jsonapi-resource-type-and-id)
    - [稀疏字段集与包含](#jsonapi-sparse-fieldsets-and-includes)
    - [链接与元数据](#jsonapi-links-and-meta)
- [资源响应](#resource-responses)

<a id="introduction" name="introduction"></a>
## 简介

构建 API 时，你可能需要一个位于 Eloquent 模型和实际返回给应用用户的 JSON 响应之间的转换层。例如，你可能希望只对部分用户显示特定属性而不对其他用户显示，或者希望在模型的 JSON 表示中始终包含某些关联关系。Eloquent 的资源类能够让你以富有表现力且轻松的方式将模型及模型集合转换为 JSON。

当然，你始终可以使用 Eloquent 模型或集合的 `toJson` 方法将其转换为 JSON；不过，Eloquent 资源针对模型及其关联关系的 JSON 序列化提供了更细粒度且更强大的控制能力。

<a id="generating-resources" name="generating-resources"></a>
## 生成资源

要生成资源类，可以使用 `make:resource` Artisan 命令。默认情况下，资源类将放置在应用的 `app/Http/Resources` 目录中。资源类继承自 `Illuminate\Http\Resources\Json\JsonResource` 类：

```shell
php artisan make:resource UserResource
```

<a id="generating-resource-collections" name="generating-resource-collections"></a>
#### 资源集合

除了生成用于转换单个模型的资源外，你还可以生成负责转换模型集合的资源。这使你的 JSON 响应能够包含与给定资源的整个集合相关的链接和其他元信息。

要创建资源集合，应在创建资源时使用 `--collection` 选项；或者，在资源名称中包含 `Collection` 一词也会指示 Laravel 创建一个集合资源。集合资源继承自 `Illuminate\Http\Resources\Json\ResourceCollection` 类：

```shell
php artisan make:resource User --collection

php artisan make:resource UserCollection
```

<a id="concept-overview" name="concept-overview"></a>
## 概念概览

> [!NOTE]
> 这是对资源和资源集合的高层概览。强烈建议你阅读本文档的其他部分，以更深入地了解资源所提供的自定义能力与强大功能。

在深入了解编写资源时可用的所有选项之前，让我们先从宏观上看一下资源在 Laravel 中是如何使用的。一个资源类代表需要转换为 JSON 结构的单个模型。例如，下面是一个简单的 `UserResource` 资源类：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class UserResource extends JsonResource
{
    /**
     * Transform the resource into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
            'name' => $this->name,
            'email' => $this->email,
            'created_at' => $this->created_at,
            'updated_at' => $this->updated_at,
        ];
    }
}
```

每个资源类都定义了一个 `toArray` 方法，该方法返回当资源作为路由或控制器方法的响应返回时应转换为 JSON 的属性数组。

请注意，我们可以直接通过 `$this` 变量访问模型属性。这是因为资源类会自动将属性和方法访问代理到底层模型，以便于访问。资源定义完成后，就可以从路由或控制器中返回。资源通过其构造函数接收底层模型实例：

```php
use App\Http\Resources\UserResource;
use App\Models\User;

Route::get('/user/{id}', function (string $id) {
    return new UserResource(User::findOrFail($id));
});
```

为了方便起见，你可以使用模型的 `toResource` 方法，该方法将利用框架约定自动发现模型对应的底层资源：

```php
return User::findOrFail($id)->toResource();
```

当调用 `toResource` 方法时，Laravel 会尝试在与模型命名空间最接近的 `Http\Resources` 命名空间中查找与模型名称匹配（且可选地带有 `Resource` 后缀）的资源。

如果你的资源类不遵循此命名约定或位于不同的命名空间中，可以使用 `UseResource` 属性（Attribute）为模型指定默认资源：

```php
<?php

namespace App\Models;

use App\Http\Resources\CustomUserResource;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Attributes\UseResource;

#[UseResource(CustomUserResource::class)]
class User extends Model
{
    // ...
}
```

或者，你也可以将资源类直接传递给 `toResource` 方法来指定它：

```php
return User::findOrFail($id)->toResource(CustomUserResource::class);
```

<a id="resource-collections" name="resource-collections"></a>
### 资源集合

如果你要返回资源集合或分页响应，在路由或控制器中创建资源实例时，应使用资源类提供的 `collection` 方法：

```php
use App\Http\Resources\UserResource;
use App\Models\User;

Route::get('/users', function () {
    return UserResource::collection(User::all());
});
```

或者，为了方便起见，你可以使用 Eloquent 集合的 `toResourceCollection` 方法，该方法将利用框架约定自动发现模型对应的底层资源集合：

```php
return User::all()->toResourceCollection();
```

当调用 `toResourceCollection` 方法时，Laravel 会尝试在与模型命名空间最接近的 `Http\Resources` 命名空间中查找与模型名称匹配并带有 `Collection` 后缀的资源集合。

如果你的资源集合类不遵循此命名约定或位于不同的命名空间中，可以使用 `UseResourceCollection` 属性（Attribute）为模型指定默认资源集合：

```php
<?php

namespace App\Models;

use App\Http\Resources\CustomUserCollection;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Attributes\UseResourceCollection;

#[UseResourceCollection(CustomUserCollection::class)]
class User extends Model
{
    // ...
}
```

或者，你也可以将资源集合类传递给 `toResourceCollection` 方法来指定它：

```php
return User::all()->toResourceCollection(CustomUserCollection::class);
```

<a id="custom-resource-collections" name="custom-resource-collections"></a>
#### 自定义资源集合

默认情况下，资源集合不允许添加可能需要随集合一起返回的自定义元数据。如果你想自定义资源集合响应，可以创建一个专用资源来表示该集合：

```shell
php artisan make:resource UserCollection
```

生成资源集合类后，你可以轻松定义应包含在响应中的任何元数据：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\ResourceCollection;

class UserCollection extends ResourceCollection
{
    /**
     * Transform the resource collection into an array.
     *
     * @return array<int|string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'data' => $this->collection,
            'links' => [
                'self' => 'link-value',
            ],
        ];
    }
}
```

定义好资源集合后，就可以从路由或控制器中返回它：

```php
use App\Http\Resources\UserCollection;
use App\Models\User;

Route::get('/users', function () {
    return new UserCollection(User::all());
});
```

或者，为了方便起见，你可以使用 Eloquent 集合的 `toResourceCollection` 方法，该方法将利用框架约定自动发现模型对应的底层资源集合：

```php
return User::all()->toResourceCollection();
```

当调用 `toResourceCollection` 方法时，Laravel 会尝试在与模型命名空间最接近的 `Http\Resources` 命名空间中查找与模型名称匹配并带有 `Collection` 后缀的资源集合。

<a id="preserving-collection-keys" name="preserving-collection-keys"></a>
#### 保留集合键

当从路由返回资源集合时，Laravel 会重置集合的键，使其按数字顺序排列。不过，你可以在资源类上使用 `PreserveKeys` 属性（Attribute），以指示是否应保留集合的原始键：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Resources\Attributes\PreserveKeys;
use Illuminate\Http\Resources\Json\JsonResource;

#[PreserveKeys]
class UserResource extends JsonResource
{
    // ...
}
```

当 `preserveKeys` 属性设置为 `true` 时，从路由或控制器返回该集合时将保留集合键：

```php
use App\Http\Resources\UserResource;
use App\Models\User;

Route::get('/users', function () {
    return UserResource::collection(User::all()->keyBy->id);
});
```

<a id="customizing-the-underlying-resource-class" name="customizing-the-underlying-resource-class"></a>
#### 自定义底层资源类

通常，资源集合的 `$this->collection` 属性会自动填充为将集合中每一项映射到其单个资源类后的结果。单个资源类默认假定为集合类名去掉末尾 `Collection` 部分后的名称。此外，根据你的个人偏好，单个资源类可以带有也可以不带 `Resource` 后缀。

例如，`UserCollection` 会尝试将给定的用户实例映射为 `UserResource` 资源。要自定义此行为，可以在资源集合上使用 `Collects` 属性（Attribute）：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Resources\Attributes\Collects;
use Illuminate\Http\Resources\Json\ResourceCollection;

#[Collects(Member::class)]
class UserCollection extends ResourceCollection
{
    // ...
}
```

<a id="writing-resources" name="writing-resources"></a>
## 编写资源

> [!NOTE]
> 如果你尚未阅读[概念概览](#concept-overview)，强烈建议在继续阅读本文档之前先阅读该部分。

资源只需要将给定的模型转换为数组即可。因此，每个资源都包含一个 `toArray` 方法，用于将模型的属性转换为适合 API 的数组，以便从应用的路由或控制器返回：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class UserResource extends JsonResource
{
    /**
     * Transform the resource into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
            'name' => $this->name,
            'email' => $this->email,
            'created_at' => $this->created_at,
            'updated_at' => $this->updated_at,
        ];
    }
}
```

定义好资源后，可以直接从路由或控制器返回它：

```php
use App\Models\User;

Route::get('/user/{id}', function (string $id) {
    return User::findOrFail($id)->toResource();
});
```

<a id="relationships" name="relationships"></a>
#### 关联关系

如果你想在响应中包含关联资源，可以将它们添加到资源的 `toArray` 方法返回的数组中。在此示例中，我们将使用 `PostResource` 资源的 `collection` 方法将用户的博客文章添加到资源响应中：

```php
use App\Http\Resources\PostResource;
use Illuminate\Http\Request;

/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'id' => $this->id,
        'name' => $this->name,
        'email' => $this->email,
        'posts' => PostResource::collection($this->posts),
        'created_at' => $this->created_at,
        'updated_at' => $this->updated_at,
    ];
}
```

> [!NOTE]
> 如果你只希望在关联关系已经加载时才包含它们，请查阅有关[条件关联](#conditional-relationships)的文档。

<a id="writing-resource-collections" name="writing-resource-collections"></a>
#### 资源集合

资源将单个模型转换为数组，而资源集合则将模型集合转换为数组。不过，并不一定非要为每个模型都定义一个资源集合类，因为所有 Eloquent 模型集合都提供了一个 `toResourceCollection` 方法，可即时生成一个「临时」资源集合：

```php
use App\Models\User;

Route::get('/users', function () {
    return User::all()->toResourceCollection();
});
```

但是，如果你需要自定义随集合一起返回的元数据，就必须定义自己的资源集合：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\ResourceCollection;

class UserCollection extends ResourceCollection
{
    /**
     * Transform the resource collection into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'data' => $this->collection,
            'links' => [
                'self' => 'link-value',
            ],
        ];
    }
}
```

与单个资源一样，资源集合也可以直接从路由或控制器返回：

```php
use App\Http\Resources\UserCollection;
use App\Models\User;

Route::get('/users', function () {
    return new UserCollection(User::all());
});
```

或者，为了方便起见，你可以使用 Eloquent 集合的 `toResourceCollection` 方法，该方法将利用框架约定自动发现模型对应的底层资源集合：

```php
return User::all()->toResourceCollection();
```

当调用 `toResourceCollection` 方法时，Laravel 会尝试在与模型命名空间最接近的 `Http\Resources` 命名空间中查找与模型名称匹配并带有 `Collection` 后缀的资源集合。

<a id="data-wrapping" name="data-wrapping"></a>
### 数据包裹

默认情况下，当资源响应转换为 JSON 时，最外层的资源会被包裹在一个 `data` 键中。因此，例如一个典型的资源集合响应如下所示：

```json
{
    "data": [
        {
            "id": 1,
            "name": "Eladio Schroeder Sr.",
            "email": "therese28@example.com"
        },
        {
            "id": 2,
            "name": "Liliana Mayert",
            "email": "evandervort@example.com"
        }
    ]
}
```

如果你想禁用最外层资源的包裹，可以在基类 `Illuminate\Http\Resources\Json\JsonResource` 上调用 `withoutWrapping` 方法。通常，你应该在 `AppServiceProvider` 或在应用的每次请求中都会加载的其他[服务提供者](/php/docs/13.x/providers)中调用该方法：

```php
<?php

namespace App\Providers;

use Illuminate\Http\Resources\Json\JsonResource;
use Illuminate\Support\ServiceProvider;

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
        JsonResource::withoutWrapping();
    }
}
```

> [!WARNING]
> `withoutWrapping` 方法仅影响最外层响应，不会移除你在自己的资源集合中手动添加的 `data` 键。

<a id="wrapping-nested-resources" name="wrapping-nested-resources"></a>
#### 包裹嵌套资源

你可以完全自由地决定如何包裹资源的关联关系。如果你希望所有资源集合无论嵌套层级如何都包裹在 `data` 键中，应为每个资源定义一个资源集合类，并在 `data` 键中返回该集合。

你可能会担心这是否会导致最外层资源被两个 `data` 键包裹。不用担心，Laravel 绝不会让你的资源被意外双重包裹，因此你无需担心正在转换的资源集合的嵌套层级：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Resources\Json\ResourceCollection;

class CommentsCollection extends ResourceCollection
{
    /**
     * Transform the resource collection into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return ['data' => $this->collection];
    }
}
```

<a id="data-wrapping-and-pagination" name="data-wrapping-and-pagination"></a>
#### 数据包裹与分页

当通过资源响应返回分页集合时，即使已经调用了 `withoutWrapping` 方法，Laravel 仍会将资源数据包裹在 `data` 键中。这是因为分页响应始终包含带有分页器状态信息的 `meta` 和 `links` 键：

```json
{
    "data": [
        {
            "id": 1,
            "name": "Eladio Schroeder Sr.",
            "email": "therese28@example.com"
        },
        {
            "id": 2,
            "name": "Liliana Mayert",
            "email": "evandervort@example.com"
        }
    ],
    "links":{
        "first": "http://example.com/users?page=1",
        "last": "http://example.com/users?page=1",
        "prev": null,
        "next": null
    },
    "meta":{
        "current_page": 1,
        "from": 1,
        "last_page": 1,
        "path": "http://example.com/users",
        "per_page": 15,
        "to": 10,
        "total": 10
    }
}
```

<a id="pagination" name="pagination"></a>
### 分页

你可以将 Laravel 分页器实例传递给资源的 `collection` 方法或自定义资源集合：

```php
use App\Http\Resources\UserCollection;
use App\Models\User;

Route::get('/users', function () {
    return new UserCollection(User::paginate());
});
```

或者，为了方便起见，你可以使用分页器的 `toResourceCollection` 方法，该方法将利用框架约定自动发现分页模型对应的底层资源集合：

```php
return User::paginate()->toResourceCollection();
```

分页响应始终包含带有分页器状态信息的 `meta` 和 `links` 键：

```json
{
    "data": [
        {
            "id": 1,
            "name": "Eladio Schroeder Sr.",
            "email": "therese28@example.com"
        },
        {
            "id": 2,
            "name": "Liliana Mayert",
            "email": "evandervort@example.com"
        }
    ],
    "links":{
        "first": "http://example.com/users?page=1",
        "last": "http://example.com/users?page=1",
        "prev": null,
        "next": null
    },
    "meta":{
        "current_page": 1,
        "from": 1,
        "last_page": 1,
        "path": "http://example.com/users",
        "per_page": 15,
        "to": 10,
        "total": 10
    }
}
```

<a id="customizing-the-pagination-information" name="customizing-the-pagination-information"></a>
#### 自定义分页信息

如果你想自定义分页响应中 `links` 或 `meta` 键包含的信息，可以在资源上定义一个 `paginationInformation` 方法。该方法将接收 `$paginated` 数据以及 `$default` 信息数组，其中 `$default` 是包含 `links` 和 `meta` 键的数组：

```php
/**
 * Customize the pagination information for the resource.
 *
 * @param  \Illuminate\Http\Request  $request
 * @param  array  $paginated
 * @param  array  $default
 * @return array
 */
public function paginationInformation($request, $paginated, $default)
{
    $default['links']['custom'] = 'https://example.com';

    return $default;
}
```

<a id="conditional-attributes" name="conditional-attributes"></a>
### 条件属性

有时你可能希望仅在满足给定条件时才在资源响应中包含某个属性。例如，你可能希望仅当当前用户是「管理员」时才包含某个值。Laravel 提供了多种辅助方法来帮助你处理这种情况。可以使用 `when` 方法有条件地向资源响应添加属性：

```php
/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'id' => $this->id,
        'name' => $this->name,
        'email' => $this->email,
        'secret' => $this->when($request->user()->isAdmin(), 'secret-value'),
        'created_at' => $this->created_at,
        'updated_at' => $this->updated_at,
    ];
}
```

在此示例中，只有当已认证用户的 `isAdmin` 方法返回 `true` 时，最终的资源响应中才会返回 `secret` 键。如果该方法返回 `false`，则在将资源响应发送到客户端之前会从中移除 `secret` 键。`when` 方法使你能够以富有表现力的方式定义资源，而无需在构建数组时使用条件语句。

`when` 方法还接受一个闭包作为第二个参数，使你可以仅在给定条件为 `true` 时才计算结果值：

```php
'secret' => $this->when($request->user()->isAdmin(), function () {
    return 'secret-value';
}),
```

当底层模型上实际存在某个属性时，可以使用 `whenHas` 方法将该属性包含在内：

```php
'name' => $this->whenHas('name'),
```

此外，如果属性不为 null，可以使用 `whenNotNull` 方法将该属性包含在资源响应中：

```php
'name' => $this->whenNotNull($this->name),
```
<a id="merging-conditional-attributes" name="merging-conditional-attributes"></a>
#### 合并条件属性

有时你可能有多个属性需要基于相同的条件才包含在资源响应中。在这种情况下，你可以使用 `mergeWhen` 方法，仅在给定条件为 `true` 时将这些属性包含在响应中：

```php
/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'id' => $this->id,
        'name' => $this->name,
        'email' => $this->email,
        $this->mergeWhen($request->user()->isAdmin(), [
            'first-secret' => 'value',
            'second-secret' => 'value',
        ]),
        'created_at' => $this->created_at,
        'updated_at' => $this->updated_at,
    ];
}
```

同样，如果给定条件为 `false`，这些属性将在响应发送到客户端之前从资源响应中移除。

> [!WARNING]
> `mergeWhen` 方法不应在混合使用字符串键和数字键的数组中使用。此外，它也不应在数字键未按顺序排列的数组中使用。

<a id="conditional-relationships" name="conditional-relationships"></a>
### 条件关联

除了按条件加载属性之外，你还可以根据模型上是否已经加载了某个关联，按条件在资源响应中包含关联。这让你的控制器可以决定应在模型上加载哪些关联，而你的资源则可以轻松地仅在它们确实已被加载时才包含它们。最终，这能让你更轻松地在资源中避免「N+1」查询问题。

可以使用 `whenLoaded` 方法按条件加载关联。为了避免不必要地加载关联，该方法接受关联的名称，而不是关联本身：

```php
use App\Http\Resources\PostResource;

/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'id' => $this->id,
        'name' => $this->name,
        'email' => $this->email,
        'posts' => PostResource::collection($this->whenLoaded('posts')),
        'created_at' => $this->created_at,
        'updated_at' => $this->updated_at,
    ];
}
```

在此示例中，如果该关联尚未加载，`posts` 键将在响应发送到客户端之前从资源响应中移除。

<a id="conditional-relationship-counts" name="conditional-relationship-counts"></a>
#### 条件关联计数

除了按条件包含关联之外，你还可以根据模型上是否已加载关联的计数，按条件在资源响应中包含关联「计数」：

```php
new UserResource($user->loadCount('posts'));
```

可以使用 `whenCounted` 方法按条件在资源响应中包含关联的计数。如果关联计数不存在，该方法可以避免不必要地包含该属性：

```php
/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'id' => $this->id,
        'name' => $this->name,
        'email' => $this->email,
        'posts_count' => $this->whenCounted('posts'),
        'created_at' => $this->created_at,
        'updated_at' => $this->updated_at,
    ];
}
```

在此示例中，如果尚未加载 `posts` 关联的计数，`posts_count` 键将在响应发送到客户端之前从资源响应中移除。

其他类型的聚合值（例如 `avg`、`sum`、`min` 和 `max`）也可以使用 `whenAggregated` 方法按条件加载：

```php
'words_avg' => $this->whenAggregated('posts', 'words', 'avg'),
'words_sum' => $this->whenAggregated('posts', 'words', 'sum'),
'words_min' => $this->whenAggregated('posts', 'words', 'min'),
'words_max' => $this->whenAggregated('posts', 'words', 'max'),
```

<a id="conditional-pivot-information" name="conditional-pivot-information"></a>
#### 条件中间表信息

除了在资源响应中按条件包含关联信息外，你还可以使用 `whenPivotLoaded` 方法按条件包含多对多关联的中间表数据。`whenPivotLoaded` 方法接受中间表名称作为其第一个参数。第二个参数应该是一个闭包，当模型上存在中间表信息时，返回要返回的值：

```php
/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'id' => $this->id,
        'name' => $this->name,
        'expires_at' => $this->whenPivotLoaded('role_user', function () {
            return $this->pivot->expires_at;
        }),
    ];
}
```

如果你的关联使用了[自定义中间表模型](/php/docs/13.x/eloquent-relationships#defining-custom-intermediate-table-models)，你可以将中间表模型的实例作为第一个参数传递给 `whenPivotLoaded` 方法：

```php
'expires_at' => $this->whenPivotLoaded(new Membership, function () {
    return $this->pivot->expires_at;
}),
```

如果你的中间表使用了除 `pivot` 之外的其他访问器名称，可以使用 `whenPivotLoadedAs` 方法：

```php
/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'id' => $this->id,
        'name' => $this->name,
        'expires_at' => $this->whenPivotLoadedAs('subscription', 'role_user', function () {
            return $this->subscription->expires_at;
        }),
    ];
}
```

<a id="adding-meta-data" name="adding-meta-data"></a>
### 添加元数据

某些 JSON API 标准要求在资源和资源集合响应中添加元数据。这通常包括指向该资源或相关资源的 `links`，或关于资源本身的元数据。如果你需要返回有关资源的额外元数据，请将其包含在 `toArray` 方法中。例如，你可以在转换资源集合时包含 `links` 信息：

```php
/**
 * Transform the resource into an array.
 *
 * @return array<string, mixed>
 */
public function toArray(Request $request): array
{
    return [
        'data' => $this->collection,
        'links' => [
            'self' => 'link-value',
        ],
    ];
}
```

从资源返回额外的元数据时，你无需担心会意外覆盖 Laravel 在返回分页响应时自动添加的 `links` 或 `meta` 键。你定义的任何额外 `links` 都会与分页器提供的链接合并。

<a id="top-level-meta-data" name="top-level-meta-data"></a>
#### 顶层元数据

有时，你可能希望仅在资源作为最外层资源返回时，才在资源响应中包含某些元数据。通常，这包括有关整个响应的元信息。要定义此类元数据，请在资源类中添加一个 `with` 方法。该方法应返回一个元数据数组，并且仅当该资源作为最外层资源进行转换时，才会包含在资源响应中：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Resources\Json\ResourceCollection;

class UserCollection extends ResourceCollection
{
    /**
     * Transform the resource collection into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return parent::toArray($request);
    }

    /**
     * Get additional data that should be returned with the resource array.
     *
     * @return array<string, mixed>
     */
    public function with(Request $request): array
    {
        return [
            'meta' => [
                'key' => 'value',
            ],
        ];
    }
}
```

<a id="adding-meta-data-when-constructing-resources" name="adding-meta-data-when-constructing-resources"></a>
#### 构建资源时添加元数据

你也可以在路由或控制器中构建资源实例时添加顶层数据。所有资源都提供了 `additional` 方法，该方法接受一个应添加到资源响应中的数据数组：

```php
return User::all()
    ->load('roles')
    ->toResourceCollection()
    ->additional(['meta' => [
        'key' => 'value',
    ]]);
```

<a id="jsonapi-resources" name="jsonapi-resources"></a>
## JSON:API 资源

Laravel 内置了 `JsonApiResource`，这是一个用于生成符合 [JSON:API 规范](https://jsonapi.org/)的响应的资源类。它继承自标准的 `JsonResource` 类，能够自动处理资源对象结构、关联、稀疏字段集、关联包含、惰性属性求值，并将 `Content-Type` 响应头设置为 `application/vnd.api+json`。

> [!NOTE]
> Laravel 的 JSON:API 资源负责处理响应的序列化。如果你还需要解析传入的 JSON:API 查询参数（例如过滤和排序），[Spatie 的 Laravel Query Builder](https://spatie.be/docs/laravel-query-builder) 是一个很好的配套扩展包。

<a id="generating-jsonapi-resources" name="generating-jsonapi-resources"></a>
### 生成 JSON:API 资源

要生成 JSON:API 资源，请使用带有 `--json-api` 选项的 `make:resource` Artisan 命令：

```shell
php artisan make:resource PostResource --json-api
```

生成的类将继承 `Illuminate\Http\Resources\JsonApi\JsonApiResource`，并包含 `$attributes` 和 `$relationships` 属性供你定义：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\JsonApi\JsonApiResource;

class PostResource extends JsonApiResource
{
    /**
     * The resource's attributes.
     */
    public $attributes = [
        // ...
    ];

    /**
     * The resource's relationships.
     */
    public $relationships = [
        // ...
    ];
}
```

JSON:API 资源可以像标准资源一样从路由和控制器中返回：

```php
use App\Http\Resources\PostResource;
use App\Models\Post;

Route::get('/api/posts/{post}', function (Post $post) {
    return new PostResource($post);
});
```

或者为了方便起见，你也可以使用模型的 `toResource` 方法：

```php
Route::get('/api/posts/{post}', function (Post $post) {
    return $post->toResource();
});
```

这将生成一个符合 JSON:API 规范的响应：

```json
{
    "data": {
        "id": "1",
        "type": "posts",
        "attributes": {
            "title": "Hello World",
            "body": "This is my first post."
        }
    }
}
```

要返回 JSON:API 资源集合，请使用 `collection` 方法或便捷的 `toResourceCollection` 方法：

```php
return PostResource::collection(Post::all());

return Post::all()->toResourceCollection();
```

<a id="defining-jsonapi-attributes" name="defining-jsonapi-attributes"></a>
### 定义属性

有两种方法可以定义 JSON:API 资源中包含哪些属性。

最简单的方法是在资源上定义一个 `$attributes` 属性。你可以将属性名称作为值列出，这些属性将直接从底层模型中读取：

```php
public $attributes = [
    'title',
    'body',
    'created_at',
];
```

如果某个属性的计算开销较大，你可以从 `toAttributes` 中将其作为闭包返回，这样它只会在响应中确实需要该属性时才会被求值。

或者，为了完全控制资源的属性，你可以重写资源上的 `toAttributes` 方法：

```php
/**
 * Get the resource's attributes.
 *
 * @return array<string, mixed>
 */
public function toAttributes(Request $request): array
{
    return [
        'title' => $this->title,
        'body' => $this->body,
        'is_published' => fn () => $this->published_at !== null,
        'created_at' => $this->created_at,
        'updated_at' => $this->updated_at,
    ];
}
```

<a id="defining-jsonapi-relationships" name="defining-jsonapi-relationships"></a>
### 定义关联

JSON:API 资源支持定义遵循 JSON:API 规范的关联。只有当客户端通过 `include` 查询参数请求时，关联才会被序列化。

#### `$relationships` 属性

你可以通过资源上的 `$relationships` 属性来定义资源可包含的关联：

```php
public $relationships = [
    'author',
    'comments',
];
```

当把关联名称作为值列出时，Laravel 会解析对应的 Eloquent 关联并自动发现合适的资源类。如果你需要显式指定资源类，可以将关联定义为键 / 类名键值对：

```php
use App\Http\Resources\UserResource;

public $relationships = [
    'author' => UserResource::class,
    'comments',
];
```

或者，你也可以重写资源上的 `toRelationships` 方法：

```php
/**
 * Get the resource's relationships.
 */
public function toRelationships(Request $request): array
{
    return [
        'author' => UserResource::class,
        'comments' => fn () => CommentResource::collection(
            $request->user()->is($this->resource)
                ? $this->comments
                : $this->comments->where('is_public', true),
        ),
    ];
}
```

使用闭包可以让你对关联载荷有更精细的控制，同时仍然只在客户端请求时才解析该关联。

#### 包含关联

客户端可以使用 `include` 查询参数来请求关联资源：

```
GET /api/posts/1?include=author,comments
```

这会生成一个在 `relationships` 键中包含资源标识符对象，并在顶层 `included` 数组中包含完整资源对象的响应：

```json
{
    "data": {
        "id": "1",
        "type": "posts",
        "attributes": {
            "title": "Hello World"
        },
        "relationships": {
            "author": {
                "data": {
                    "id": "1",
                    "type": "users"
                }
            },
            "comments": {
                "data": [
                    {
                        "id": "1",
                        "type": "comments"
                    }
                ]
            }
        }
    },
    "included": [
        {
            "id": "1",
            "type": "users",
            "attributes": {
                "name": "Taylor Otwell"
            }
        },
        {
            "id": "1",
            "type": "comments",
            "attributes": {
                "body": "Great post!"
            }
        }
    ]
}
```

可以使用点号表示法来包含嵌套关联：

```
GET /api/posts/1?include=comments.author
```

<a id="jsonapi-relationship-depth" name="jsonapi-relationship-depth"></a>
#### 关联深度

默认情况下，嵌套关联包含会被限制在最大深度以内。你可以使用 `maxRelationshipDepth` 方法自定义此限制，通常在应用的某个服务提供者中调用：

```php
use Illuminate\Http\Resources\JsonApi\JsonApiResource;

JsonApiResource::maxRelationshipDepth(3);
```

<a id="jsonapi-resource-type-and-id" name="jsonapi-resource-type-and-id"></a>
### 资源类型与 ID

默认情况下，资源的 `type` 派生自资源类名。例如，`PostResource` 会生成类型 `posts`，而 `BlogPostResource` 会生成 `blog_posts`。资源的 `id` 则从模型的主键解析得到。

如果你需要自定义这些值，可以重写资源上的 `toType` 和 `toId` 方法：

```php
/**
 * Get the resource's type.
 */
public function toType(Request $request): string
{
    return 'articles';
}

/**
 * Get the resource's ID.
 */
public function toId(Request $request): string
{
    return (string) $this->uuid;
}
```

当资源的类型应与其类名不同时，这尤其有用，例如当 `AuthorResource` 包装了一个 `User` 模型并应输出类型 `authors` 时。

<a id="jsonapi-sparse-fieldsets-and-includes" name="jsonapi-sparse-fieldsets-and-includes"></a>
### 稀疏字段集与关联包含

JSON:API 资源支持[稀疏字段集](https://jsonapi.org/format/#fetching-sparse-fieldsets)，允许客户端使用 `fields` 查询参数为每种资源类型仅请求特定的属性：

```
GET /api/posts?fields[posts]=title,created_at&fields[users]=name
```

这将仅针对 `posts` 资源包含 `title` 和 `created_at` 属性，并针对 `users` 资源包含 `name` 属性。

<a id="jsonapi-ignoring-query-string" name="jsonapi-ignoring-query-string"></a>
#### 忽略查询字符串

如果你想为给定的资源响应禁用稀疏字段集过滤，可以调用 `ignoreFieldsAndIncludesInQueryString` 方法：

```php
return $post->toResource()
    ->ignoreFieldsAndIncludesInQueryString();
```

<a id="jsonapi-including-previously-loaded-relationships" name="jsonapi-including-previously-loaded-relationships"></a>
#### 包含先前已加载的关联

默认情况下，只有当通过 `include` 查询参数请求时，关联才会包含在响应中。如果你想忽略查询字符串，包含所有先前已预加载的关联，可以调用 `includePreviouslyLoadedRelationships` 方法：

```php
return $post->load('author', 'comments')
    ->toResource()
    ->includePreviouslyLoadedRelationships();
```

<a id="jsonapi-links-and-meta" name="jsonapi-links-and-meta"></a>
### 链接与元数据

你可以通过重写资源上的 `toLinks` 和 `toMeta` 方法，向 JSON:API 资源对象添加链接和元信息：

```php
/**
 * Get the resource's links.
 */
public function toLinks(Request $request): array
{
    return [
        'self' => route('api.posts.show', $this->resource),
    ];
}

/**
 * Get the resource's meta information.
 */
public function toMeta(Request $request): array
{
    return [
        'readable_created_at' => $this->created_at->diffForHumans(),
    ];
}
```

这将在响应中的资源对象里添加 `links` 和 `meta` 键：

```json
{
    "data": {
        "id": "1",
        "type": "posts",
        "attributes": {
            "title": "Hello World"
        },
        "links": {
            "self": "https://example.com/api/posts/1"
        },
        "meta": {
            "readable_created_at": "2 hours ago"
        }
    }
}
```

<a id="resource-responses" name="resource-responses"></a>
## 资源响应

正如你前面所读到的，资源可以直接从路由和控制器返回：

```php
use App\Models\User;

Route::get('/user/{id}', function (string $id) {
    return User::findOrFail($id)->toResource();
});
```

然而，有时你可能需要在将传出的 HTTP 响应发送到客户端之前对其进行自定义。有两种方法可以实现这一点。首先，你可以在资源上链式调用 `response` 方法。该方法会返回一个 `Illuminate\Http\JsonResponse` 实例，从而让你能够完全控制响应头：

```php
use App\Http\Resources\UserResource;
use App\Models\User;

Route::get('/user', function () {
    return User::find(1)
        ->toResource()
        ->response()
        ->header('X-Value', 'True');
});
```

或者，你也可以在资源类自身内部定义一个 `withResponse` 方法。当该资源作为响应中的最外层资源返回时，将会调用此方法：

```php
<?php

namespace App\Http\Resources;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class UserResource extends JsonResource
{
    /**
     * Transform the resource into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
        ];
    }

    /**
     * Customize the outgoing response for the resource.
     */
    public function withResponse(Request $request, JsonResponse $response): void
    {
        $response->header('X-Value', 'True');
    }
}
```
