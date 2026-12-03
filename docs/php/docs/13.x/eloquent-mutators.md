# Eloquent：修改器与类型转换

- [简介](#introduction)
- [访问器和修改器](#accessors-and-mutators)
    - [定义访问器](#defining-an-accessor)
    - [定义修改器](#defining-a-mutator)
- [属性类型转换](#attribute-casting)
    - [数组和 JSON 类型转换](#array-and-json-casting)
    - [向量类型转换](#vector-casting)
    - [二进制类型转换](#binary-casting)
    - [日期类型转换](#date-casting)
    - [枚举类型转换](#enum-casting)
    - [加密类型转换](#encrypted-casting)
    - [查询时类型转换](#query-time-casting)
- [自定义类型转换](#custom-casts)
    - [值对象类型转换](#value-object-casting)
    - [数组 / JSON 序列化](#array-json-serialization)
    - [入站类型转换](#inbound-casting)
    - [类型转换参数](#cast-parameters)
    - [比较转换后的值](#comparing-cast-values)
    - [可转换类](#castables)

<a id="introduction" name="introduction"></a>
## 简介

访问器、修改器和属性类型转换允许你在模型实例上获取或设置 Eloquent 属性值时对其进行转换。例如，你可能希望使用 [Laravel 加密器](/php/docs/13.x/encryption) 在数据库中存储某个值时对其加密，然后在 Eloquent 模型上访问该属性时自动解密。或者，你可能希望在通过 Eloquent 模型访问时，将数据库中存储的 JSON 字符串转换为数组。

<a id="accessors-and-mutators" name="accessors-and-mutators"></a>
## 访问器和修改器

<a id="defining-an-accessor" name="defining-an-accessor"></a>
### 定义访问器

访问器会在访问 Eloquent 属性值时对其转换。要定义访问器，请在模型上创建一个受保护（`protected`）的方法来表示可访问的属性。在适用的情况下，该方法名应对应于底层真实模型属性 / 数据库列的“驼峰命名”（camel case）形式。

在这个示例中，我们将为 `first_name` 属性定义一个访问器。当尝试获取 `first_name` 属性的值时，Eloquent 会自动调用该访问器。所有属性访问器 / 修改器方法都必须声明返回类型提示 `Illuminate\Database\Eloquent\Casts\Attribute`：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Casts\Attribute;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Get the user's first name.
     */
    protected function firstName(): Attribute
    {
        return Attribute::make(
            get: fn (string $value) => ucfirst($value),
        );
    }
}
```

所有访问器方法都会返回一个 `Attribute` 实例，用于定义如何访问属性以及（可选地）如何修改属性。在此示例中，我们仅定义如何访问该属性。为此，我们向 `Attribute` 类的构造函数传入 `get` 参数。

如你所见，列的原始值会被传递给访问器，使你能够对其进行操作并返回结果值。要访问访问器的值，你只需访问模型实例上的 `first_name` 属性即可：

```php
use App\Models\User;

$user = User::find(1);

$firstName = $user->first_name;
```

> [!NOTE]
> 如果你希望将这些计算值添加到模型的数组 / JSON 表示中，[你需要将其追加到模型中](/php/docs/13.x/eloquent-serialization#appending-values-to-json)。

<a id="building-value-objects-from-multiple-attributes" name="building-value-objects-from-multiple-attributes"></a>
#### 从多个属性构建值对象

有时，你的访问器可能需要将多个模型属性转换为单个“值对象”。为此，你的 `get` 闭包可以接收第二个参数 `$attributes`，该参数会自动提供给闭包，并包含模型当前所有属性的数组：

```php
use App\Support\Address;
use Illuminate\Database\Eloquent\Casts\Attribute;

/**
 * Interact with the user's address.
 */
protected function address(): Attribute
{
    return Attribute::make(
        get: fn (mixed $value, array $attributes) => new Address(
            $attributes['address_line_one'],
            $attributes['address_line_two'],
        ),
    );
}
```

<a id="accessor-caching" name="accessor-caching"></a>
#### 访问器缓存

当从访问器返回值对象时，对该值对象所做的任何更改都会在保存模型之前自动同步回模型。之所以能够实现这一点，是因为 Eloquent 会保留访问器返回的实例，从而在每次调用访问器时返回相同的实例：

```php
use App\Models\User;

$user = User::find(1);

$user->address->lineOne = 'Updated Address Line 1 Value';
$user->address->lineTwo = 'Updated Address Line 2 Value';

$user->save();
```

不过，有时你可能希望为字符串和布尔值等原始类型启用缓存，尤其是在计算开销较大时。为此，你可以在定义访问器时调用 `shouldCache` 方法：

```php
protected function hash(): Attribute
{
    return Attribute::make(
        get: fn (string $value) => bcrypt(gzuncompress($value)),
    )->shouldCache();
}
```

如果你想禁用属性的对象缓存行为，可以在定义属性时调用 `withoutObjectCaching` 方法：

```php
/**
 * Interact with the user's address.
 */
protected function address(): Attribute
{
    return Attribute::make(
        get: fn (mixed $value, array $attributes) => new Address(
            $attributes['address_line_one'],
            $attributes['address_line_two'],
        ),
    )->withoutObjectCaching();
}
```

<a id="defining-a-mutator" name="defining-a-mutator"></a>
### 定义修改器

修改器会在设置 Eloquent 属性值时对其转换。要定义修改器，你可以在定义属性时提供 `set` 参数。让我们为 `first_name` 属性定义一个修改器。当我们尝试在模型上设置 `first_name` 属性的值时，将自动调用此修改器：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Casts\Attribute;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Interact with the user's first name.
     */
    protected function firstName(): Attribute
    {
        return Attribute::make(
            get: fn (string $value) => ucfirst($value),
            set: fn (string $value) => strtolower($value),
        );
    }
}
```

修改器闭包会接收正在为该属性设置的值，使你能够对其进行操作并返回处理后的值。要使用我们的修改器，我们只需在 Eloquent 模型上设置 `first_name` 属性：

```php
use App\Models\User;

$user = User::find(1);

$user->first_name = 'Sally';
```

在此示例中，`set` 回调将使用值 `Sally` 被调用。然后，修改器会对该名称应用 `strtolower` 函数，并将结果值设置到模型内部的 `$attributes` 数组中。

<a id="mutating-multiple-attributes" name="mutating-multiple-attributes"></a>
#### 修改多个属性

有时，你的修改器可能需要在底层模型上设置多个属性。为此，你可以从 `set` 闭包返回一个数组。数组中的每个键都应对应于与该模型关联的底层属性 / 数据库列：

```php
use App\Support\Address;
use Illuminate\Database\Eloquent\Casts\Attribute;

/**
 * Interact with the user's address.
 */
protected function address(): Attribute
{
    return Attribute::make(
        get: fn (mixed $value, array $attributes) => new Address(
            $attributes['address_line_one'],
            $attributes['address_line_two'],
        ),
        set: fn (Address $value) => [
            'address_line_one' => $value->lineOne,
            'address_line_two' => $value->lineTwo,
        ],
    );
}
```

<a id="attribute-casting" name="attribute-casting"></a>
## 属性类型转换

属性类型转换提供了与访问器和修改器类似的功能，而无需你在模型上定义任何额外方法。相反，模型的 `casts` 方法提供了一种将属性转换为常见数据类型的便捷方式。

`casts` 方法应返回一个数组，其中键是要进行类型转换的属性名称，值是你希望将该列转换成的类型。支持的类型转换包括：

<div class="content-list" markdown="1">

- `array`
- `AsFluent::class`
- `AsStringable::class`
- `AsUri::class`
- `AsVector::class`
- `boolean`
- `collection`
- `date`
- `datetime`
- `immutable_date`
- `immutable_datetime`
- <code>decimal:&lt;precision&gt;</code>
- `double`
- `encrypted`
- `encrypted:array`
- `encrypted:collection`
- `encrypted:object`
- `float`
- `hashed`
- `integer`
- `object`
- `real`
- `string`
- `timestamp`

</div>

为了演示属性类型转换，让我们将 `is_admin` 属性（在数据库中存储为整数 `0` 或 `1`）转换为布尔值：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Get the attributes that should be cast.
     *
     * @return array<string, string>
     */
    protected function casts(): array
    {
        return [
            'is_admin' => 'boolean',
        ];
    }
}
```

定义类型转换后，即使底层值在数据库中存储为整数，每次访问 `is_admin` 属性时它都会被转换为布尔值：

```php
$user = App\Models\User::find(1);

if ($user->is_admin) {
    // ...
}
```

如果你需要在运行时添加一个新的临时类型转换，可以使用 `mergeCasts` 方法。这些类型转换定义将被添加到模型上已定义的任何类型转换中：

```php
$user->mergeCasts([
    'is_admin' => 'integer',
    'options' => 'object',
]);
```

> [!WARNING]
> 值为 `null` 的属性不会被转换。此外，切勿定义与关联关系同名的类型转换（或属性），也不要为模型的主键指定类型转换。

<a id="stringable-casting" name="stringable-casting"></a>
#### Stringable 类型转换

你可以使用 `Illuminate\Database\Eloquent\Casts\AsStringable` 类型转换类将模型属性转换为[流式 Illuminate\Support\Stringable 对象](/php/docs/13.x/strings#fluent-strings-method-list)：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Casts\AsStringable;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Get the attributes that should be cast.
     *
     * @return array<string, string>
     */
    protected function casts(): array
    {
        return [
            'directory' => AsStringable::class,
        ];
    }
}
```

<a id="array-and-json-casting" name="array-and-json-casting"></a>
### 数组和 JSON 类型转换

`array` 类型转换在处理以序列化 JSON 形式存储的列时尤为有用。例如，如果你的数据库包含一个存有序列化 JSON 的 `JSON` 或 `TEXT` 字段类型，为该属性添加 `array` 类型转换后，在 Eloquent 模型上访问该属性时，它会自动反序列化为 PHP 数组：

```php
<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Get the attributes that should be cast.
     *
     * @return array<string, string>
     */
    protected function casts(): array
    {
        return [
            'options' => 'array',
        ];
    }
}
```

定义类型转换后，你可以访问 `options` 属性，它会自动从 JSON 反序列化为 PHP 数组。当你设置 `options` 属性的值时，给定的数组会自动序列化回 JSON 进行存储：

```php
use App\Models\User;

$user = User::find(1);

$options = $user->options;

$options['key'] = 'value';

$user->options = $options;

$user->save();
```

要使用更简洁的语法更新 JSON 属性中的单个字段，你可以[将该属性设为可批量赋值](/php/docs/13.x/eloquent#mass-assignment-json-columns)，并在调用 `update` 方法时使用 `->` 运算符：

```php
$user = User::find(1);

$user->update(['options->key' => 'value']);
```

<a id="json-and-unicode" name="json-and-unicode"></a>
#### JSON 与 Unicode

如果你希望将数组属性存储为包含未转义 Unicode 字符的 JSON，可以使用 `json:unicode` 类型转换：

```php
/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'options' => 'json:unicode',
    ];
}
```

<a id="array-object-and-collection-casting" name="array-object-and-collection-casting"></a>
#### 数组对象和集合类型转换

虽然标准的 `array` 类型转换对于许多应用程序来说已经足够，但它也有一些缺点。由于 `array` 类型转换返回的是原始类型，因此无法直接修改数组的某个偏移量。例如，以下代码会触发 PHP 错误：

```php
$user = User::find(1);

$user->options['key'] = $value;
```

为了解决此问题，Laravel 提供了 `AsArrayObject` 类型转换，可将你的 JSON 属性转换为 [ArrayObject](https://www.php.net/manual/en/class.arrayobject.php) 类。该功能使用 Laravel 的[自定义类型转换](#custom-casts)实现，使 Laravel 能够智能地缓存并转换修改后的对象，从而允许修改单个偏移量而不触发 PHP 错误。要使用 `AsArrayObject` 类型转换，只需将其分配给属性即可：

```php
use Illuminate\Database\Eloquent\Casts\AsArrayObject;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'options' => AsArrayObject::class,
    ];
}
```

同样，Laravel 还提供了 `AsCollection` 类型转换，可将你的 JSON 属性转换为 Laravel [Collection](/php/docs/13.x/collections) 实例：

```php
use Illuminate\Database\Eloquent\Casts\AsCollection;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'options' => AsCollection::class,
    ];
}
```

默认情况下，向使用 `AsArrayObject` 或 `AsCollection` 转换的属性赋值为 `null` 时，会在数据库中存储 JSON `null` 值。如果你希望改为将 `null` 值存储为原生 SQL `NULL` 值，可以在定义类型转换时调用 `nullable` 方法：

```php
use Illuminate\Database\Eloquent\Casts\AsCollection;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'options' => AsCollection::nullable(),
    ];
}
```

`nullable` 方法也可以与自定义集合类结合使用：

```php
'options' => AsCollection::nullable(OptionCollection::class),
```

`AsArrayObject` 类型转换也提供了具有相同行为的 `nullable` 方法。

如果你希望 `AsCollection` 类型转换实例化一个自定义集合类，而不是 Laravel 的基础集合类，可以将集合类名作为类型转换参数提供：

```php
use App\Collections\OptionCollection;
use Illuminate\Database\Eloquent\Casts\AsCollection;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'options' => AsCollection::using(OptionCollection::class),
    ];
}
```

可以使用 `of` 方法来指明集合项应通过集合的 [mapInto 方法](/php/docs/13.x/collections#method-mapinto)映射为指定的类：

```php
use App\ValueObjects\Option;
use Illuminate\Database\Eloquent\Casts\AsCollection;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'options' => AsCollection::of(Option::class)
    ];
}
```

将集合映射为对象时，该对象应实现 `Illuminate\Contracts\Support\Arrayable` 和 `JsonSerializable` 接口，以定义如何将其实例序列化为 JSON 并存入数据库：

```php
<?php

namespace App\ValueObjects;

use Illuminate\Contracts\Support\Arrayable;
use JsonSerializable;

class Option implements Arrayable, JsonSerializable
{
    public string $name;
    public mixed $value;
    public bool $isLocked;

    /**
     * Create a new Option instance.
     */
    public function __construct(array $data)
    {
        $this->name = $data['name'];
        $this->value = $data['value'];
        $this->isLocked = $data['is_locked'];
    }

    /**
     * Get the instance as an array.
     *
     * @return array{name: string, data: string, is_locked: bool}
     */
    public function toArray(): array
    {
        return [
            'name' => $this->name,
            'value' => $this->value,
            'is_locked' => $this->isLocked,
        ];
    }

    /**
     * Specify the data which should be serialized to JSON.
     *
     * @return array{name: string, data: string, is_locked: bool}
     */
    public function jsonSerialize(): array
    {
        return $this->toArray();
    }
}
```

<a id="vector-casting" name="vector-casting"></a>
### 向量类型转换

你可以使用 `Illuminate\Database\Eloquent\Casts\AsVector` 类型转换类在数据库向量列和 PHP 数组之间进行相互转换：

```php
use Illuminate\Database\Eloquent\Casts\AsVector;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'embedding' => AsVector::class,
    ];
}
```

设置该属性时，该类型转换接受 PHP 数组或 `Arrayable` 实例（例如 Laravel 集合）。获取该属性时，该类型转换会返回一个浮点数数组。

<a id="binary-casting" name="binary-casting"></a>
### 二进制类型转换

如果你的 Eloquent 模型除了自增 ID 列之外，还有一个[二进制类型](/php/docs/13.x/migrations#column-method-binary)的 `uuid` 或 `ulid` 列，你可以使用 `AsBinary` 类型转换在值与其二进制表示之间自动转换：

```php
use Illuminate\Database\Eloquent\Casts\AsBinary;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'uuid' => AsBinary::uuid(),
        'ulid' => AsBinary::ulid(),
    ];
}
```

在模型上定义该类型转换后，你可以将 UUID / ULID 属性值设置为对象实例或字符串。Eloquent 会自动将其转换为二进制表示形式。当获取该属性的值时，你将始终收到纯文本字符串值：

```php
use Illuminate\Support\Str;

$user->uuid = Str::uuid();

return $user->uuid;

// "6e8cdeed-2f32-40bd-b109-1e4405be2140"
```

<a id="date-casting" name="date-casting"></a>
### 日期类型转换

默认情况下，Eloquent 会将 `created_at` 和 `updated_at` 列转换为 [Carbon](https://github.com/briannesbitt/Carbon) 实例，它继承自 PHP `DateTime` 类并提供了各种实用方法。你可以通过在模型的 `casts` 方法中定义额外的日期类型转换来转换其他日期属性。通常，日期应使用 `datetime` 或 `immutable_datetime` 类型转换。

在定义 `date` 或 `datetime` 类型转换时，你还可以指定日期的格式。当[模型被序列化为数组或 JSON](/php/docs/13.x/eloquent-serialization) 时，将使用此格式：

```php
/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'created_at' => 'datetime:Y-m-d',
    ];
}
```

当某列被转换为日期时，你可以将相应的模型属性值设置为 UNIX 时间戳、日期字符串（`Y-m-d`）、日期时间字符串或 `DateTime` / `Carbon` 实例。日期的值将被正确转换并存储到数据库中。

你可以通过在模型上定义 `serializeDate` 方法来自定义模型所有日期的默认序列化格式。此方法不会影响日期在数据库中的存储格式：

```php
/**
 * Prepare a date for array / JSON serialization.
 */
protected function serializeDate(DateTimeInterface $date): string
{
    return $date->format('Y-m-d');
}
```

要指定在数据库中实际存储模型日期时应使用的格式，你应该在模型的 `Table` 特性（Attribute）上使用 `dateFormat` 参数：

```php
use Illuminate\Database\Eloquent\Attributes\Table;

#[Table(dateFormat: 'U')]
class Flight extends Model
{
    // ...
}
```

<a id="date-casting-and-timezones" name="date-casting-and-timezones"></a>
#### 日期类型转换、序列化和时区

默认情况下，无论应用程序 `timezone` 配置选项中指定的时区是什么，`date` 和 `datetime` 类型转换都会将日期序列化为 UTC ISO-8601 日期字符串（`YYYY-MM-DDTHH:MM:SS.uuuuuuZ`）。强烈建议你始终使用此序列化格式，并保持应用程序 `timezone` 配置选项为默认的 `UTC` 值，以便将应用程序的日期存储在 UTC 时区中。在整个应用程序中一致使用 UTC 时区，将为你提供与其他用 PHP 和 JavaScript 编写的日期处理库最高程度的互操作性。

如果对 `date` 或 `datetime` 类型转换应用了自定义格式（例如 `datetime:Y-m-d H:i:s`），则在日期序列化期间将使用 Carbon 实例的内部时区。通常，这将是应用程序 `timezone` 配置选项中指定的时区。但需要注意的是，`created_at` 和 `updated_at` 等 `timestamp` 列不受此行为影响，无论应用程序的时区设置如何，它们始终以 UTC 格式进行格式化。

<a id="enum-casting" name="enum-casting"></a>
### 枚举类型转换

Eloquent 还允许你将属性值转换为 PHP [枚举（Enums）](https://www.php.net/manual/en/language.enumerations.backed.php)。为此，你可以在模型的 `casts` 方法中指定要转换的属性和枚举：

```php
use App\Enums\ServerStatus;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'status' => ServerStatus::class,
    ];
}
```

在模型上定义该类型转换后，当你与该属性交互时，指定的属性将自动与枚举进行相互转换：

```php
if ($server->status == ServerStatus::Provisioned) {
    $server->status = ServerStatus::Ready;

    $server->save();
}
```
<a id="casting-arrays-of-enums" name="casting-arrays-of-enums"></a>
#### 转换枚举数组

有时你可能需要让模型在单个列中存储一组枚举值。为此，你可以使用 Laravel 提供的 `AsEnumArrayObject` 或 `AsEnumCollection` 类型转换：

```php
use App\Enums\ServerStatus;
use Illuminate\Database\Eloquent\Casts\AsEnumCollection;

/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'statuses' => AsEnumCollection::of(ServerStatus::class),
    ];
}
```

<a id="encrypted-casting" name="encrypted-casting"></a>
### 加密类型转换

`encrypted` 类型转换会使用 Laravel 内置的[加密](/php/docs/13.x/encryption)功能来加密模型的属性值。此外，`encrypted:array`、`encrypted:collection`、`encrypted:object`、`AsEncryptedArrayObject` 和 `AsEncryptedCollection` 类型转换的工作方式与其未加密的对应版本相同；不过正如你所预料的，底层的值在存入数据库时会被加密。

由于加密后文本的最终长度不可预测且比明文更长，请确保关联的数据库列为 `TEXT` 或更大类型。此外，由于这些值在数据库中是加密存储的，你将无法查询或搜索加密后的属性值。

<a id="key-rotation" name="key-rotation"></a>
#### 密钥轮换

如你所知，Laravel 会使用应用 `app` 配置文件中指定的 `key` 配置值来加密字符串。通常，该值对应环境变量 `APP_KEY` 的值。如果你需要轮换应用的加密密钥，可以[优雅地进行轮换](/php/docs/13.x/encryption#gracefully-rotating-encryption-keys)。

<a id="query-time-casting" name="query-time-casting"></a>
### 查询时类型转换

有时你可能需要在执行查询时应用类型转换，例如从数据表中选择原始值时。例如，考虑以下查询：

```php
use App\Models\Post;
use App\Models\User;

$users = User::select([
    'users.*',
    'last_posted_at' => Post::selectRaw('MAX(created_at)')
        ->whereColumn('user_id', 'users.id')
])->get();
```

此查询结果中的 `last_posted_at` 属性将是一个简单的字符串。如果能在执行查询时为该属性应用 `datetime` 类型转换就太好了。幸运的是，我们可以使用 `withCasts` 方法来实现这一点：

```php
$users = User::select([
    'users.*',
    'last_posted_at' => Post::selectRaw('MAX(created_at)')
        ->whereColumn('user_id', 'users.id')
])->withCasts([
    'last_posted_at' => 'datetime'
])->get();
```

<a id="custom-casts" name="custom-casts"></a>
## 自定义类型转换

Laravel 内置了多种实用的类型转换；不过，有时你可能需要定义自己的类型转换。要创建一个类型转换，请执行 `make:cast` Artisan 命令。新的类型转换类将被放置在 `app/Casts` 目录中：

```shell
php artisan make:cast AsJson
```

所有自定义类型转换类都实现了 `CastsAttributes` 接口。实现该接口的类必须定义一个 `get` 方法和一个 `set` 方法。`get` 方法负责将数据库中的原始值转换为目标类型的值，而 `set` 方法则应将目标类型的值转换为可存入数据库的原始值。作为示例，我们将把内置的 `json` 类型转换重新实现为一个自定义类型转换：

```php
<?php

namespace App\Casts;

use Illuminate\Contracts\Database\Eloquent\CastsAttributes;
use Illuminate\Database\Eloquent\Model;

class AsJson implements CastsAttributes
{
    /**
     * Cast the given value.
     *
     * @param  array<string, mixed>  $attributes
     * @return array<string, mixed>
     */
    public function get(
        Model $model,
        string $key,
        mixed $value,
        array $attributes,
    ): array {
        return json_decode($value, true);
    }

    /**
     * Prepare the given value for storage.
     *
     * @param  array<string, mixed>  $attributes
     */
    public function set(
        Model $model,
        string $key,
        mixed $value,
        array $attributes,
    ): string {
        return json_encode($value);
    }
}
```

定义好自定义类型转换后，你可以使用其类名将其附加到模型属性上：

```php
<?php

namespace App\Models;

use App\Casts\AsJson;
use Illuminate\Database\Eloquent\Model;

class User extends Model
{
    /**
     * Get the attributes that should be cast.
     *
     * @return array<string, string>
     */
    protected function casts(): array
    {
        return [
            'options' => AsJson::class,
        ];
    }
}
```

<a id="value-object-casting" name="value-object-casting"></a>
### 值对象类型转换

你不仅限于将值转换为基本类型，还可以将值转换为对象。定义将值转换为对象的自定义类型转换与转换为基本类型非常相似；不过，如果你的值对象涵盖多个数据库列，`set` 方法必须返回一个键 / 值对数组，用于在模型上设置可存储的原始值。如果你的值对象仅影响单个列，则只需返回可存储的值即可。

作为示例，我们将定义一个自定义类型转换类，将多个模型值转换为单个 `Address` 值对象。我们假设 `Address` 值对象有两个公共属性：`lineOne` 和 `lineTwo`：

```php
<?php

namespace App\Casts;

use App\ValueObjects\Address;
use Illuminate\Contracts\Database\Eloquent\CastsAttributes;
use Illuminate\Database\Eloquent\Model;
use InvalidArgumentException;

class AsAddress implements CastsAttributes
{
    /**
     * Cast the given value.
     *
     * @param  array<string, mixed>  $attributes
     */
    public function get(
        Model $model,
        string $key,
        mixed $value,
        array $attributes,
    ): Address {
        return new Address(
            $attributes['address_line_one'],
            $attributes['address_line_two']
        );
    }

    /**
     * Prepare the given value for storage.
     *
     * @param  array<string, mixed>  $attributes
     * @return array<string, string>
     */
    public function set(
        Model $model,
        string $key,
        mixed $value,
        array $attributes,
    ): array {
        if (! $value instanceof Address) {
            throw new InvalidArgumentException('The given value is not an Address instance.');
        }

        return [
            'address_line_one' => $value->lineOne,
            'address_line_two' => $value->lineTwo,
        ];
    }
}
```

当转换为值对象时，对值对象所做的任何更改都会在模型保存前自动同步回模型：

```php
use App\Models\User;

$user = User::find(1);

$user->address->lineOne = 'Updated Address Value';

$user->save();
```

> [!NOTE]
> 如果你计划将包含值对象的 Eloquent 模型序列化为 JSON 或数组，应在值对象上实现 `Illuminate\Contracts\Support\Arrayable` 和 `JsonSerializable` 接口。

<a id="value-object-caching" name="value-object-caching"></a>
#### 值对象缓存

当转换为值对象的属性被解析时，Eloquent 会对其进行缓存。因此，再次访问该属性时将返回相同的对象实例。

如果你想禁用自定义类型转换类的对象缓存行为，可以在自定义类型转换类上声明一个公共的 `withoutObjectCaching` 属性：

```php
class AsAddress implements CastsAttributes
{
    public bool $withoutObjectCaching = true;

    // ...
}
```

<a id="array-json-serialization" name="array-json-serialization"></a>
### 数组 / JSON 序列化

当使用 `toArray` 和 `toJson` 方法将 Eloquent 模型转换为数组或 JSON 时，只要你的自定义类型转换值对象实现了 `Illuminate\Contracts\Support\Arrayable` 和 `JsonSerializable` 接口，它们通常也会被序列化。然而，在使用第三方库提供的值对象时，你可能无法向该对象添加这些接口。

因此，你可以指定由自定义类型转换类负责序列化该值对象。为此，你的自定义类型转换类应实现 `Illuminate\Contracts\Database\Eloquent\SerializesCastableAttributes` 接口。该接口规定你的类应包含一个 `serialize` 方法，该方法应返回你的值对象的序列化形式：

```php
/**
 * Get the serialized representation of the value.
 *
 * @param  array<string, mixed>  $attributes
 */
public function serialize(
    Model $model,
    string $key,
    mixed $value,
    array $attributes,
): string {
    return (string) $value;
}
```

<a id="inbound-casting" name="inbound-casting"></a>
### 入站类型转换

有时，你可能需要编写一个自定义类型转换类，它仅转换正在设置到模型上的值，而在从模型获取属性时不执行任何操作。

仅入站的自定义类型转换应实现 `CastsInboundAttributes` 接口，该接口仅要求定义一个 `set` 方法。可以在调用 `make:cast` Artisan 命令时带上 `--inbound` 选项来生成仅入站的类型转换类：

```shell
php artisan make:cast AsHash --inbound
```

仅入站类型转换的一个经典示例是“哈希”类型转换。例如，我们可以定义一个使用给定算法对入站值进行哈希处理的类型转换：

```php
<?php

namespace App\Casts;

use Illuminate\Contracts\Database\Eloquent\CastsInboundAttributes;
use Illuminate\Database\Eloquent\Model;

class AsHash implements CastsInboundAttributes
{
    /**
     * Create a new cast class instance.
     */
    public function __construct(
        protected string|null $algorithm = null,
    ) {}

    /**
     * Prepare the given value for storage.
     *
     * @param  array<string, mixed>  $attributes
     */
    public function set(
        Model $model,
        string $key,
        mixed $value,
        array $attributes,
    ): string {
        return is_null($this->algorithm)
            ? bcrypt($value)
            : hash($this->algorithm, $value);
    }
}
```

<a id="cast-parameters" name="cast-parameters"></a>
### 类型转换参数

将自定义类型转换附加到模型时，可以使用 `:` 字符将其与类名分隔，并用逗号分隔多个参数来指定类型转换参数。这些参数将被传递给类型转换类的构造函数：

```php
/**
 * Get the attributes that should be cast.
 *
 * @return array<string, string>
 */
protected function casts(): array
{
    return [
        'secret' => AsHash::class.':sha256',
    ];
}
```

<a id="comparing-cast-values" name="comparing-cast-values"></a>
### 比较类型转换值

如果你想定义如何比较两个给定的类型转换值以确定它们是否已发生更改，你的自定义类型转换类可以实现 `Illuminate\Contracts\Database\Eloquent\ComparesCastableAttributes` 接口。这使你能够精细控制 Eloquent 在更新模型时认为哪些值已更改并因此保存到数据库中。

该接口规定你的类应包含一个 `compare` 方法，如果给定的值被视为相等，该方法应返回 `true`：

```php
/**
 * Determine if the given values are equal.
 *
 * @param  \Illuminate\Database\Eloquent\Model  $model
 * @param  string  $key
 * @param  mixed  $firstValue
 * @param  mixed  $secondValue
 * @return bool
 */
public function compare(
    Model $model,
    string $key,
    mixed $firstValue,
    mixed $secondValue
): bool {
    return $firstValue === $secondValue;
}
```

<a id="castables" name="castables"></a>
### Castables

你可能希望允许应用的值对象定义它们自己的自定义类型转换类。无需将自定义类型转换类附加到模型上，你也可以选择附加一个实现了 `Illuminate\Contracts\Database\Eloquent\Castable` 接口的值对象类：

```php
use App\ValueObjects\Address;

protected function casts(): array
{
    return [
        'address' => Address::class,
    ];
}
```

实现了 `Castable` 接口的对象必须定义一个 `castUsing` 方法，该方法返回负责与 `Castable` 类之间进行相互转换的自定义类型转换类的类名：

```php
<?php

namespace App\ValueObjects;

use Illuminate\Contracts\Database\Eloquent\Castable;
use App\Casts\AsAddress;

class Address implements Castable
{
    /**
     * Get the name of the caster class to use when casting from / to this cast target.
     *
     * @param  array<string, mixed>  $arguments
     */
    public static function castUsing(array $arguments): string
    {
        return AsAddress::class;
    }
}
```

使用 `Castable` 类时，你仍然可以在 `casts` 方法定义中提供参数。这些参数将被传递给 `castUsing` 方法：

```php
use App\ValueObjects\Address;

protected function casts(): array
{
    return [
        'address' => Address::class.':argument',
    ];
}
```

<a id="anonymous-cast-classes" name="anonymous-cast-classes"></a>
#### Castables 与匿名类型转换类

通过将 “castables” 与 PHP 的[匿名类](https://www.php.net/manual/en/language.oop5.anonymous.php)结合使用，你可以将值对象及其类型转换逻辑定义为单个可转换对象。为此，请从值对象的 `castUsing` 方法中返回一个匿名类。该匿名类应实现 `CastsAttributes` 接口：

```php
<?php

namespace App\ValueObjects;

use Illuminate\Contracts\Database\Eloquent\Castable;
use Illuminate\Contracts\Database\Eloquent\CastsAttributes;

class Address implements Castable
{
    // ...

    /**
     * Get the caster class to use when casting from / to this cast target.
     *
     * @param  array<string, mixed>  $arguments
     */
    public static function castUsing(array $arguments): CastsAttributes
    {
        return new class implements CastsAttributes
        {
            public function get(
                Model $model,
                string $key,
                mixed $value,
                array $attributes,
            ): Address {
                return new Address(
                    $attributes['address_line_one'],
                    $attributes['address_line_two']
                );
            }

            public function set(
                Model $model,
                string $key,
                mixed $value,
                array $attributes,
            ): array {
                return [
                    'address_line_one' => $value->lineOne,
                    'address_line_two' => $value->lineTwo,
                ];
            }
        };
    }
}
```
