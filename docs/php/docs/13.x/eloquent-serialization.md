# Eloquent：序列化

- [简介](#introduction)
- [序列化模型与集合](#serializing-models-and-collections)
    - [序列化为数组](#serializing-to-arrays)
    - [序列化为 JSON](#serializing-to-json)
- [从 JSON 中隐藏属性](#hiding-attributes-from-json)
- [向 JSON 追加值](#appending-values-to-json)
- [日期序列化](#date-serialization)

<a id="introduction" name="introduction"></a>
## 简介

使用 Laravel 构建 API 时，你经常需要将模型及其关联关系转换为数组或 JSON。Eloquent 提供了便捷的方法来完成这些转换，并可以控制模型在序列化表示中包含哪些属性。

> [!NOTE]
> 如果需要以更强大、更健壮的方式处理 Eloquent 模型和集合的 JSON 序列化，请参阅 [Eloquent API 资源](/php/docs/13.x/eloquent-resources) 文档。

<a id="serializing-models-and-collections" name="serializing-models-and-collections"></a>
## 序列化模型与集合

<a id="serializing-to-arrays" name="serializing-to-arrays"></a>
### 序列化为数组

要将模型及其已加载的[关联关系](/php/docs/13.x/eloquent-relationships)转换为数组，应使用 `toArray` 方法。该方法是递归的，因此所有属性和所有关联（包括关联的关联）都会被转换为数组：

```php
use App\Models\User;

$user = User::with('roles')->first();

return $user->toArray();
```

`attributesToArray` 方法可用于仅将模型的属性转换为数组，而不包含其关联关系：

```php
$user = User::first();

return $user->attributesToArray();
```

你还可以通过在集合实例上调用 `toArray` 方法，将整个模型[集合](/php/docs/13.x/eloquent-collections)转换为数组：

```php
$users = User::all();

return $users->toArray();
```

<a id="serializing-to-json" name="serializing-to-json"></a>
### 序列化为 JSON

要将模型转换为 JSON，应使用 `toJson` 方法。与 `toArray` 一样，`toJson` 方法也是递归的，因此所有属性和关联都会被转换为 JSON。你还可以指定任意 [PHP 支持的](https://secure.php.net/manual/en/function.json-encode.php) JSON 编码选项：

```php
use App\Models\User;

$user = User::find(1);

return $user->toJson();

return $user->toJson(JSON_PRETTY_PRINT);
```

或者，你也可以将模型或集合强制转换为字符串，这会自动调用模型或集合上的 `toJson` 方法：

```php
return (string) User::find(1);
```

由于模型和集合在转换为字符串时会被转为 JSON，因此你可以直接从应用的路由或控制器中返回 Eloquent 对象。当从路由或控制器返回 Eloquent 模型和集合时，Laravel 会自动将它们序列化为 JSON：

```php
Route::get('/users', function () {
    return User::all();
});
```

<a id="relationships" name="relationships"></a>
#### 关联关系

当 Eloquent 模型被转换为 JSON 时，其已加载的关联关系会自动作为属性包含在 JSON 对象中。此外，尽管 Eloquent 关联方法使用「小驼峰（camel case）」命名定义，但关联在 JSON 中的属性名会转换为「蛇形命名（snake case）」。

<a id="hiding-attributes-from-json" name="hiding-attributes-from-json"></a>
## 从 JSON 中隐藏属性

有时你可能希望限制包含在模型数组或 JSON 表示中的属性（例如密码）。为此，你可以在模型上使用 `Hidden` Attribute。`Hidden` Attribute 中列出的属性将不会包含在模型的序列化表示中：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Hidden;
use Illuminate\Database\Eloquent\Model;

#[Hidden(['password'])]
class User extends Model
{
    // ...
}
```


> [!NOTE]
> 要隐藏关联关系，只需将关联方法名添加到 Eloquent 模型的 `Hidden` Attribute 中即可。

或者，你可以使用 `Visible` Attribute 来定义一个「白名单」，指定哪些属性应该包含在模型的数组和 JSON 表示中。当模型被转换为数组或 JSON 时，所有未出现在 `Visible` Attribute 中的属性都将被隐藏：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Visible;
use Illuminate\Database\Eloquent\Model;

#[Visible(['first_name', 'last_name'])]
class User extends Model
{
    // ...
}
```

<a id="temporarily-modifying-attribute-visibility" name="temporarily-modifying-attribute-visibility"></a>
#### 临时修改属性可见性

如果你想让某个模型实例上原本隐藏的某些属性变为可见，可以使用 `makeVisible` 或 `mergeVisible` 方法。`makeVisible` 方法会返回该模型实例：

```php
return $user->makeVisible('attribute')->toArray();

return $user->mergeVisible(['name', 'email'])->toArray();
```

同样地，如果你想隐藏原本可见的某些属性，可以使用 `makeHidden` 或 `mergeHidden` 方法：

```php
return $user->makeHidden('attribute')->toArray();

return $user->mergeHidden(['name', 'email'])->toArray();
```

如果你想临时覆盖所有可见或隐藏的属性设置，可以分别使用 `setVisible` 和 `setHidden` 方法：

```php
return $user->setVisible(['id', 'name'])->toArray();

return $user->setHidden(['email', 'password', 'remember_token'])->toArray();
```

<a id="appending-values-to-json" name="appending-values-to-json"></a>
## 向 JSON 追加值

有时在将模型转换为数组或 JSON 时，你可能希望添加一些在数据库中没有对应列的属性。为此，请先为该值定义一个[访问器](/php/docs/13.x/eloquent-mutators)：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Casts\Attribute;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Determine if the user is an administrator.
     */
    protected function isAdmin(): Attribute
    {
        return new Attribute(
            get: fn () => 'yes',
        );
    }
}
```

如果你希望该访问器始终追加到模型的数组和 JSON 表示中，可以在模型上使用 `Appends` Attribute。请注意，即使访问器的 PHP 方法是使用「小驼峰（camel case）」命名定义的，这里通常也需要使用其「蛇形命名（snake case）」的序列化表示形式来引用属性名：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Appends;
use Illuminate\Database\Eloquent\Model;

#[Appends(['is_admin'])]
class User extends Model
{
    // ...
}
```

一旦该属性被添加到 `appends` 列表中，它就会同时包含在模型的数组和 JSON 表示中。`appends` 数组中的属性同样会遵循模型上配置的 `visible` 和 `hidden` 设置。

<a id="appending-at-run-time" name="appending-at-run-time"></a>
#### 在运行时追加

在运行时，你可以使用 `append` 或 `mergeAppends` 方法让模型实例追加额外的属性。或者，你可以使用 `setAppends` 方法来覆盖指定模型实例的整个追加属性数组：

```php
return $user->append('is_admin')->toArray();

return $user->mergeAppends(['is_admin', 'status'])->toArray();

return $user->setAppends(['is_admin'])->toArray();
```

同样地，如果你想从模型中移除所有追加的属性，可以使用 `withoutAppends` 方法：

```php
return $user->withoutAppends()->toArray();
```

<a id="date-serialization" name="date-serialization"></a>
## 日期序列化

<a id="customizing-the-default-date-format" name="customizing-the-default-date-format"></a>
#### 自定义默认日期格式

你可以通过重写 `serializeDate` 方法来自定义默认的序列化格式。该方法不会影响日期在数据库中存储时的格式：

```php
/**
 * Prepare a date for array / JSON serialization.
 */
protected function serializeDate(DateTimeInterface $date): string
{
    return $date->format('Y-m-d');
}
```

<a id="customizing-the-date-format-per-attribute" name="customizing-the-date-format-per-attribute"></a>
#### 为单个属性自定义日期格式

你可以通过在模型的[类型转换声明](/php/docs/13.x/eloquent-mutators#attribute-casting)中指定日期格式，来单独自定义各个 Eloquent 日期属性的序列化格式：

```php
protected function casts(): array
{
    return [
        'birthday' => 'date:Y-m-d',
        'joined_at' => 'datetime:Y-m-d H:00',
    ];
}
```
