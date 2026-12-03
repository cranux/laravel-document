# Prompts

- [简介](#introduction)
- [安装](#installation)
- [可用的提示](#available-prompts)
    - [文本输入](#text)
    - [多行文本](#textarea)
    - [数字输入](#number)
    - [密码输入](#password)
    - [确认提示](#confirm)
    - [单选列表](#select)
    - [多选列表](#multiselect)
    - [输入建议](#suggest)
    - [搜索选择](#search)
    - [多选搜索](#multisearch)
    - [暂停](#pause)
    - [自动补全](#autocomplete)
- [在验证前转换输入](#transforming-input-before-validation)
- [表单](#forms)
- [信息提示](#informational-messages)
- [标注框](#callouts)
- [表格](#tables)
- [加载动画](#spin)
- [进度条](#progress)
- [任务](#task)
- [流式输出](#stream)
- [终端标题](#terminal-title)
- [清空终端](#clear)
- [终端注意事项](#terminal-considerations)
- [不支持的环境与回退方案](#fallbacks)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Prompts](https://github.com/laravel/prompts) 是一个 PHP 扩展包，用于为你的命令行应用程序添加美观且用户友好的表单，支持类似浏览器的功能，包括占位符文本和验证。

<img src="https://laravel.com/img/docs/prompts-example.png">

Laravel Prompts 非常适合在你的 [Artisan 控制台命令](/php/docs/13.x/artisan#writing-commands)中接收用户输入，但它也可以用于任何命令行 PHP 项目中。

> [!NOTE]
> Laravel Prompts 支持 macOS、Linux 以及搭载 WSL 的 Windows。如需了解更多信息，请参阅我们关于[不支持的环境与回退方案](#fallbacks)的文档。

<a id="installation" name="installation"></a>
## 安装

最新版本的 Laravel 已经内置了 Laravel Prompts。

你也可以通过 Composer 包管理器在你的其他 PHP 项目中安装 Laravel Prompts：

```shell
composer require laravel/prompts
```

<a id="available-prompts" name="available-prompts"></a>
## 可用的提示

<a id="text" name="text"></a>
### 文本输入

`text` 函数会向用户提示给定的问题，接收用户的输入，然后将其返回：

```php
use function Laravel\Prompts\text;

$name = text('What is your name?');
```

你还可以包含占位符文本、默认值和信息提示：

```php
$name = text(
    label: 'What is your name?',
    placeholder: 'E.g. Taylor Otwell',
    default: $user?->name,
    hint: 'This will be displayed on your profile.'
);
```

<a id="text-required" name="text-required"></a>
#### 必填值

如果你要求必须输入一个值，可以传入 `required` 参数：

```php
$name = text(
    label: 'What is your name?',
    required: true
);
```

如果你想自定义验证消息，也可以传入一个字符串：

```php
$name = text(
    label: 'What is your name?',
    required: 'Your name is required.'
);
```

<a id="text-validation" name="text-validation"></a>
#### 额外验证

最后，如果你想执行额外的验证逻辑，可以向 `validate` 参数传入一个闭包：

```php
$name = text(
    label: 'What is your name?',
    validate: fn (string $value) => match (true) {
        strlen($value) < 3 => 'The name must be at least 3 characters.',
        strlen($value) > 255 => 'The name must not exceed 255 characters.',
        default => null
    }
);
```

该闭包会接收已输入的值，并可以返回一条错误消息；如果验证通过，则返回 `null`。

或者，你也可以利用 Laravel [验证器](/php/docs/13.x/validation)的强大功能。为此，只需向 `validate` 参数提供一个包含属性名和所需验证规则的数组即可：

```php
$name = text(
    label: 'What is your name?',
    validate: ['name' => 'required|max:255|unique:users']
);
```

<a id="textarea" name="textarea"></a>
### 多行文本

`textarea` 函数会向用户提示给定的问题，通过多行文本域接收用户的输入，然后将其返回：

```php
use function Laravel\Prompts\textarea;

$story = textarea('Tell me a story.');
```

你还可以包含占位符文本、默认值和信息提示：

```php
$story = textarea(
    label: 'Tell me a story.',
    placeholder: 'This is a story about...',
    hint: 'This will be displayed on your profile.'
);
```

<a id="textarea-required" name="textarea-required"></a>
#### 必填值

如果你要求必须输入一个值，可以传入 `required` 参数：

```php
$story = textarea(
    label: 'Tell me a story.',
    required: true
);
```

如果你想自定义验证消息，也可以传入一个字符串：

```php
$story = textarea(
    label: 'Tell me a story.',
    required: 'A story is required.'
);
```

<a id="textarea-validation" name="textarea-validation"></a>
#### 额外验证

最后，如果你想执行额外的验证逻辑，可以向 `validate` 参数传入一个闭包：

```php
$story = textarea(
    label: 'Tell me a story.',
    validate: fn (string $value) => match (true) {
        strlen($value) < 250 => 'The story must be at least 250 characters.',
        strlen($value) > 10000 => 'The story must not exceed 10,000 characters.',
        default => null
    }
);
```

该闭包会接收已输入的值，并可以返回一条错误消息；如果验证通过，则返回 `null`。

或者，你也可以利用 Laravel [验证器](/php/docs/13.x/validation)的强大功能。为此，只需向 `validate` 参数提供一个包含属性名和所需验证规则的数组即可：

```php
$story = textarea(
    label: 'Tell me a story.',
    validate: ['story' => 'required|max:10000']
);
```

<a id="number" name="number"></a>
### 数字输入

`number` 函数会向用户提示给定的问题，接收用户的数字输入，然后将其返回。`number` 函数允许用户使用上下方向键来调整数字：

```php
use function Laravel\Prompts\number;

$number = number('How many copies would you like?');
```

你还可以包含占位符文本、默认值和信息提示：

```php
$name = number(
    label: 'How many copies would you like?',
    placeholder: '5',
    default: 1,
    hint: 'This will be determine how many copies to create.'
);
```

<a id="number-required" name="number-required"></a>
#### 必填值

如果你要求必须输入一个值，可以传入 `required` 参数：

```php
$copies = number(
    label: 'How many copies would you like?',
    required: true
);
```

如果你想自定义验证消息，也可以传入一个字符串：

```php
$copies = number(
    label: 'How many copies would you like?',
    required: 'A number of copies is required.'
);
```

<a id="number-validation" name="number-validation"></a>
#### 额外验证

最后，如果你想执行额外的验证逻辑，可以向 `validate` 参数传入一个闭包：

```php
$copies = number(
    label: 'How many copies would you like?',
    validate: fn (?int $value) => match (true) {
        $value < 1 => 'At least one copy is required.',
        $value > 100 => 'You may not create more than 100 copies.',
        default => null
    }
);
```

该闭包会接收已输入的值，并可以返回一条错误消息；如果验证通过，则返回 `null`。

或者，你也可以利用 Laravel [验证器](/php/docs/13.x/validation)的强大功能。为此，只需向 `validate` 参数提供一个包含属性名和所需验证规则的数组即可：

```php
$copies = number(
    label: 'How many copies would you like?',
    validate: ['copies' => 'required|integer|min:1|max:100']
);
```

<a id="password" name="password"></a>
### 密码输入

`password` 函数与 `text` 函数类似，但用户在控制台中输入的内容会被掩码隐藏。这在询问密码等敏感信息时非常有用：

```php
use function Laravel\Prompts\password;

$password = password('What is your password?');
```

你还可以包含占位符文本和信息提示：

```php
$password = password(
    label: 'What is your password?',
    placeholder: 'password',
    hint: 'Minimum 8 characters.'
);
```

<a id="password-required" name="password-required"></a>
#### 必填值

如果你要求必须输入一个值，可以传入 `required` 参数：

```php
$password = password(
    label: 'What is your password?',
    required: true
);
```

如果你想自定义验证消息，也可以传入一个字符串：

```php
$password = password(
    label: 'What is your password?',
    required: 'The password is required.'
);
```

<a id="password-validation" name="password-validation"></a>
#### 额外验证

最后，如果你想执行额外的验证逻辑，可以向 `validate` 参数传入一个闭包：

```php
$password = password(
    label: 'What is your password?',
    validate: fn (string $value) => match (true) {
        strlen($value) < 8 => 'The password must be at least 8 characters.',
        default => null
    }
);
```

该闭包会接收已输入的值，并可以返回一条错误消息；如果验证通过，则返回 `null`。

或者，你也可以利用 Laravel [验证器](/php/docs/13.x/validation)的强大功能。为此，只需向 `validate` 参数提供一个包含属性名和所需验证规则的数组即可：

```php
$password = password(
    label: 'What is your password?',
    validate: ['password' => 'min:8']
);
```

<a id="confirm" name="confirm"></a>
### 确认提示

如果你需要向用户询问“是或否”的确认，可以使用 `confirm` 函数。用户可以使用方向键或按 `y` / `n` 键来选择响应。该函数会返回 `true` 或 `false`。

```php
use function Laravel\Prompts\confirm;

$confirmed = confirm('Do you accept the terms?');
```

你还可以包含默认值、“Yes” 和 “No” 标签的自定义文案以及信息提示：

```php
$confirmed = confirm(
    label: 'Do you accept the terms?',
    default: false,
    yes: 'I accept',
    no: 'I decline',
    hint: 'The terms must be accepted to continue.'
);
```

<a id="confirm-required" name="confirm-required"></a>
#### 强制选择“Yes”

如有必要，你可以通过传入 `required` 参数来要求用户必须选择“Yes”：

```php
$confirmed = confirm(
    label: 'Do you accept the terms?',
    required: true
);
```

如果你想自定义验证消息，也可以传入一个字符串：

```php
$confirmed = confirm(
    label: 'Do you accept the terms?',
    required: 'You must accept the terms to continue.'
);
```

<a id="select" name="select"></a>
### 单选列表

如果你需要让用户从一组预定义的选项中进行选择，可以使用 `select` 函数：

```php
use function Laravel\Prompts\select;

$role = select(
    label: 'What role should the user have?',
    options: ['Member', 'Contributor', 'Owner']
);
```

你还可以指定默认选项和信息提示：

```php
$role = select(
    label: 'What role should the user have?',
    options: ['Member', 'Contributor', 'Owner'],
    default: 'Owner',
    hint: 'The role may be changed at any time.'
);
```

你也可以向 `options` 参数传入一个关联数组，以便返回所选选项的键而不是值：

```php
$role = select(
    label: 'What role should the user have?',
    options: [
        'member' => 'Member',
        'contributor' => 'Contributor',
        'owner' => 'Owner',
    ],
    default: 'owner'
);
```

在列表开始滚动之前，最多会显示五个选项。你可以通过传入 `scroll` 参数来自定义此数量：

```php
$role = select(
    label: 'Which category would you like to assign?',
    options: Category::pluck('name', 'id'),
    scroll: 10
);
```

<a id="select-info" name="select-info"></a>
#### 附加信息

`info` 参数可用于显示当前高亮选项的附加信息。当提供闭包时，它将接收当前高亮选项的值，并应返回一个字符串或 `null`：

```php
$role = select(
    label: 'What role should the user have?',
    options: [
        'member' => 'Member',
        'contributor' => 'Contributor',
        'owner' => 'Owner',
    ],
    info: fn (string $value) => match ($value) {
        'member' => 'Can view and comment.',
        'contributor' => 'Can view, comment, and edit.',
        'owner' => 'Full access to all resources.',
        default => null,
    }
);
```

如果信息不依赖于当前高亮的选项，你也可以向 `info` 参数传入一个静态字符串：

```php
$role = select(
    label: 'What role should the user have?',
    options: ['Member', 'Contributor', 'Owner'],
    info: 'The role may be changed at any time.'
);
```

<a id="select-validation" name="select-validation"></a>
#### 额外验证

与其他提示函数不同，`select` 函数不接受 `required` 参数，因为无法不选择任何内容。不过，如果你需要展示某个选项但禁止用户选择它，可以向 `validate` 参数传入一个闭包：

```php
$role = select(
    label: 'What role should the user have?',
    options: [
        'member' => 'Member',
        'contributor' => 'Contributor',
        'owner' => 'Owner',
    ],
    validate: fn (string $value) =>
        $value === 'owner' && User::where('role', 'owner')->exists()
            ? 'An owner already exists.'
            : null
);
```

如果 `options` 参数是关联数组，则该闭包会接收所选的键，否则将接收所选的值。该闭包可以返回一条错误消息；如果验证通过，则返回 `null`。

<a id="multiselect" name="multiselect"></a>
### 多选列表

如果你需要让用户能够选择多个选项，可以使用 `multiselect` 函数：

```php
use function Laravel\Prompts\multiselect;

$permissions = multiselect(
    label: 'What permissions should be assigned?',
    options: ['Read', 'Create', 'Update', 'Delete']
);
```

你还可以指定默认选项和信息提示：

```php
use function Laravel\Prompts\multiselect;

$permissions = multiselect(
    label: 'What permissions should be assigned?',
    options: ['Read', 'Create', 'Update', 'Delete'],
    default: ['Read', 'Create'],
    hint: 'Permissions may be updated at any time.'
);
```

你也可以向 `options` 参数传入一个关联数组，以返回所选选项的键而不是值：

```php
$permissions = multiselect(
    label: 'What permissions should be assigned?',
    options: [
        'read' => 'Read',
        'create' => 'Create',
        'update' => 'Update',
        'delete' => 'Delete',
    ],
    default: ['read', 'create']
);
```

在列表开始滚动之前，最多会显示五个选项。你可以通过传入 `scroll` 参数来自定义此数量：

```php
$categories = multiselect(
    label: 'What categories should be assigned?',
    options: Category::pluck('name', 'id'),
    scroll: 10
);
```

<a id="multiselect-info" name="multiselect-info"></a>
#### 附加信息

`info` 参数可用于显示当前高亮选项的附加信息。当提供闭包时，它将接收当前高亮选项的值，并应返回一个字符串或 `null`：

```php
$permissions = multiselect(
    label: 'What permissions should be assigned?',
    options: [
        'read' => 'Read',
        'create' => 'Create',
        'update' => 'Update',
        'delete' => 'Delete',
    ],
    info: fn (string $value) => match ($value) {
        'read' => 'View resources and their properties.',
        'create' => 'Create new resources.',
        'update' => 'Modify existing resources.',
        'delete' => 'Permanently remove resources.',
        default => null,
    }
);
```

<a id="multiselect-required" name="multiselect-required"></a>
#### 必填值

默认情况下，用户可以选择零个或多个选项。你可以传入 `required` 参数来强制要求至少选择一个选项：

```php
$categories = multiselect(
    label: 'What categories should be assigned?',
    options: Category::pluck('name', 'id'),
    required: true
);
```

如果你想自定义验证消息，可以向 `required` 参数提供一个字符串：

```php
$categories = multiselect(
    label: 'What categories should be assigned?',
    options: Category::pluck('name', 'id'),
    required: 'You must select at least one category'
);
```

<a id="multiselect-validation" name="multiselect-validation"></a>
#### 额外验证

如果你需要展示某个选项但禁止用户选择它，可以向 `validate` 参数传入一个闭包：

```php
$permissions = multiselect(
    label: 'What permissions should the user have?',
    options: [
        'read' => 'Read',
        'create' => 'Create',
        'update' => 'Update',
        'delete' => 'Delete',
    ],
    validate: fn (array $values) => ! in_array('read', $values)
        ? 'All users require the read permission.'
        : null
);
```

如果 `options` 参数是关联数组，则该闭包会接收所选的键，否则将接收所选的值。该闭包可以返回一条错误消息；如果验证通过，则返回 `null`。

<a id="suggest" name="suggest"></a>
### 输入建议

`suggest` 函数可用于为可能的选项提供自动补全建议。无论自动补全提示的内容是什么，用户仍然可以输入任意答案：

```php
use function Laravel\Prompts\suggest;

$name = suggest('What is your name?', ['Taylor', 'Dayle']);
```

或者，你可以向 `suggest` 函数的第二个参数传入一个闭包。每次用户输入一个字符时，都会调用该闭包。该闭包应接受一个包含用户当前已输入内容的字符串参数，并返回一个用于自动补全的选项数组：

```php
$name = suggest(
    label: 'What is your name?',
    options: fn ($value) => collect(['Taylor', 'Dayle'])
        ->filter(fn ($name) => Str::contains($name, $value, ignoreCase: true))
);
```

你还可以包含占位符文本、默认值和信息提示：

```php
$name = suggest(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle'],
    placeholder: 'E.g. Taylor',
    default: $user?->name,
    hint: 'This will be displayed on your profile.'
);
```

<a id="suggest-info" name="suggest-info"></a>
#### 附加信息

`info` 参数可用于显示当前高亮选项的附加信息。当提供闭包时，它将接收当前高亮选项的值，并应返回一个字符串或 `null`：

```php
$name = suggest(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle'],
    info: fn (string $value) => match ($value) {
        'Taylor' => 'Administrator',
        'Dayle' => 'Contributor',
        default => null,
    }
);
```

<a id="suggest-required" name="suggest-required"></a>
#### 必填值

如果你要求必须输入一个值，可以传入 `required` 参数：

```php
$name = suggest(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle'],
    required: true
);
```

如果你想自定义验证消息，也可以传入一个字符串：

```php
$name = suggest(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle'],
    required: 'Your name is required.'
);
```

<a id="suggest-validation" name="suggest-validation"></a>
#### 额外验证

最后，如果你想执行额外的验证逻辑，可以向 `validate` 参数传入一个闭包：

```php
$name = suggest(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle'],
    validate: fn (string $value) => match (true) {
        strlen($value) < 3 => 'The name must be at least 3 characters.',
        strlen($value) > 255 => 'The name must not exceed 255 characters.',
        default => null
    }
);
```

该闭包会接收已输入的值，并可以返回一条错误消息；如果验证通过，则返回 `null`。

或者，你也可以利用 Laravel [验证器](/php/docs/13.x/validation)的强大功能。为此，只需向 `validate` 参数提供一个包含属性名和所需验证规则的数组即可：

```php
$name = suggest(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle'],
    validate: ['name' => 'required|min:3|max:255']
);
```

<a id="search" name="search"></a>
### 搜索选择

如果你有大量选项供用户选择，`search` 函数允许用户在用方向键选择选项之前，先输入搜索查询来筛选结果：

```php
use function Laravel\Prompts\search;

$id = search(
    label: 'Search for the user that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : []
);
```

该闭包会接收用户到目前为止已输入的文本，并且必须返回一个选项数组。如果你返回的是关联数组，则会返回所选选项的键；否则将返回其值。

当你筛选数组并打算返回其值时，应使用 `array_values` 函数或集合的 `values` 方法，以确保该数组不会变成关联数组：

```php
$names = collect(['Taylor', 'Abigail']);

$selected = search(
    label: 'Search for the user that should receive the mail',
    options: fn (string $value) => $names
        ->filter(fn ($name) => Str::contains($name, $value, ignoreCase: true))
        ->values()
        ->all(),
);
```

你还可以包含占位符文本和信息提示：

```php
$id = search(
    label: 'Search for the user that should receive the mail',
    placeholder: 'E.g. Taylor Otwell',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    hint: 'The user will receive an email immediately.'
);
```

在列表开始滚动之前，最多会显示五个选项。你可以通过传入 `scroll` 参数来自定义此数量：

```php
$id = search(
    label: 'Search for the user that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    scroll: 10
);
```

<a id="search-info" name="search-info"></a>
#### 附加信息

`info` 参数可用于显示当前高亮选项的附加信息。当提供闭包时，它将接收当前高亮选项的值，并应返回一个字符串或 `null`：

```php
$id = search(
    label: 'Search for the user that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    info: fn (int $userId) => User::find($userId)?->email
);
```

<a id="search-validation" name="search-validation"></a>
#### 额外验证

如果你想执行额外的验证逻辑，可以向 `validate` 参数传入一个闭包：

```php
$id = search(
    label: 'Search for the user that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    validate: function (int|string $value) {
        $user = User::findOrFail($value);

        if ($user->opted_out) {
            return 'This user has opted-out of receiving mail.';
        }
    }
);
```

如果 `options` 闭包返回的是关联数组，则该闭包会接收所选的键，否则将接收所选的值。该闭包可以返回一条错误消息；如果验证通过，则返回 `null`。

<a id="multisearch" name="multisearch"></a>
### 多选搜索

如果你有大量可搜索的选项，并且需要让用户能够选择多项，`multisearch` 函数允许用户在用方向键和空格键选择选项之前，先输入搜索查询来筛选结果：

```php
use function Laravel\Prompts\multisearch;

$ids = multisearch(
    'Search for users who should receive the mail',
    fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : []
);
```

该闭包会接收用户到目前为止已输入的文本，并且必须返回一个选项数组。如果你返回的是关联数组，则会返回所选选项的键；否则将返回它们的值。

当你筛选数组并打算返回其值时，应使用 `array_values` 函数或集合的 `values` 方法，以确保该数组不会变成关联数组：

```php
$names = collect(['Taylor', 'Abigail']);

$selected = multisearch(
    label: 'Search for users who should receive the mail',
    options: fn (string $value) => $names
        ->filter(fn ($name) => Str::contains($name, $value, ignoreCase: true))
        ->values()
        ->all(),
);
```

你还可以包含占位符文本和信息提示：

```php
$ids = multisearch(
    label: 'Search for users who should receive the mail',
    placeholder: 'E.g. Taylor Otwell',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    hint: 'The user will receive an email immediately.'
);
```

在列表开始滚动之前，最多会显示五个选项。你可以通过提供 `scroll` 参数来自定义此数量：

```php
$ids = multisearch(
    label: 'Search for the users that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    scroll: 10
);
```
<a id="multisearch-info" name="multisearch-info"></a>
#### 辅助信息

`info` 参数可用于显示当前高亮选项的附加信息。当提供闭包时，它会接收当前高亮选项的值，并应返回一个字符串或 `null`：

```php
$ids = multisearch(
    label: 'Search for the users that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    info: fn (int $userId) => User::find($userId)?->email
);
```

<a id="multisearch-required" name="multisearch-required"></a>
#### 必填值

默认情况下，用户可以选择零个或多个选项。你可以传递 `required` 参数来强制要求至少选择一个选项：

```php
$ids = multisearch(
    label: 'Search for the users that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    required: true
);
```

如果你想自定义验证消息，也可以向 `required` 参数传入一个字符串：

```php
$ids = multisearch(
    label: 'Search for the users that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    required: 'You must select at least one user.'
);
```

<a id="multisearch-validation" name="multisearch-validation"></a>
#### 额外验证

如果你想执行额外的验证逻辑，可以向 `validate` 参数传递一个闭包：

```php
$ids = multisearch(
    label: 'Search for the users that should receive the mail',
    options: fn (string $value) => strlen($value) > 0
        ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
        : [],
    validate: function (array $values) {
        $optedOut = User::whereLike('name', '%a%')->findMany($values);

        if ($optedOut->isNotEmpty()) {
            return $optedOut->pluck('name')->join(', ', ', and ').' have opted out.';
        }
    }
);
```

如果 `options` 闭包返回关联数组，那么该闭包将接收选中的键；否则，它将接收选中的值。该闭包可以返回一条错误消息，或者在验证通过时返回 `null`。

<a id="pause" name="pause"></a>
### 暂停

`pause` 函数可用于向用户显示提示信息文本，并等待用户按 Enter / Return 键确认继续：

```php
use function Laravel\Prompts\pause;

pause('Press ENTER to continue.');
```

<a id="autocomplete" name="autocomplete"></a>
### 自动补全

`autocomplete` 函数可用于为可选项提供行内自动补全。当用户输入时，与其输入匹配的建议将以虚影文本的形式显示，按 `Tab` 键或右方向键即可接受：

```php
use function Laravel\Prompts\autocomplete;

$name = autocomplete(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle', 'Jess', 'Nuno', 'Tim']
);
```

你还可以包含占位符文本、默认值和提示信息：

```php
$name = autocomplete(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle', 'Jess', 'Nuno', 'Tim'],
    placeholder: 'E.g. Taylor',
    default: $user?->name,
    hint: 'Use tab to accept, up/down to cycle.'
);
```

<a id="autocomplete-closure" name="autocomplete-closure"></a>
#### 动态选项

你还可以传递一个闭包，根据用户的输入动态生成选项。每当用户输入一个字符时，都会调用该闭包，它应返回一个用于自动补全的选项数组：

```php
$file = autocomplete(
    label: 'Which file?',
    options: fn (string $value) => collect($files)
        ->filter(fn ($file) => str_starts_with(strtolower($file), strtolower($value)))
        ->values()
        ->all(),
);
```

<a id="autocomplete-required" name="autocomplete-required"></a>
#### 必填值

如果你要求必须输入一个值，可以传递 `required` 参数：

```php
$name = autocomplete(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle', 'Jess', 'Nuno', 'Tim'],
    required: true
);
```

如果你想自定义验证消息，也可以传入一个字符串：

```php
$name = autocomplete(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle', 'Jess', 'Nuno', 'Tim'],
    required: 'Your name is required.'
);
```

<a id="autocomplete-validation" name="autocomplete-validation"></a>
#### 额外验证

最后，如果你想执行额外的验证逻辑，可以向 `validate` 参数传递一个闭包：

```php
$name = autocomplete(
    label: 'What is your name?',
    options: ['Taylor', 'Dayle', 'Jess', 'Nuno', 'Tim'],
    validate: fn (string $value) => match (true) {
        strlen($value) < 3 => 'The name must be at least 3 characters.',
        strlen($value) > 255 => 'The name must not exceed 255 characters.',
        default => null
    }
);
```

该闭包将接收已输入的值，并可以返回一条错误消息，或者在验证通过时返回 `null`。

<a id="transforming-input-before-validation" name="transforming-input-before-validation"></a>
## 在验证前转换输入

有时你可能希望在验证发生之前转换提示输入。例如，你可能希望去除所提供字符串中的空白字符。为此，许多提示函数都提供了 `transform` 参数，该参数接受一个闭包：

```php
$name = text(
    label: 'What is your name?',
    transform: fn (string $value) => trim($value),
    validate: fn (string $value) => match (true) {
        strlen($value) < 3 => 'The name must be at least 3 characters.',
        strlen($value) > 255 => 'The name must not exceed 255 characters.',
        default => null
    }
);
```

<a id="forms" name="forms"></a>
## 表单

通常，你会有多个提示按顺序显示，用于在执行进一步操作前收集信息。你可以使用 `form` 函数创建一组供用户填写的提示：

```php
use function Laravel\Prompts\form;

$responses = form()
    ->text('What is your name?', required: true)
    ->password('What is your password?', validate: ['password' => 'min:8'])
    ->confirm('Do you accept the terms?')
    ->submit();
```

`submit` 方法将返回一个数字索引数组，包含表单中所有提示的响应。不过，你可以通过 `name` 参数为每个提示指定名称。提供名称后，即可通过该名称访问对应提示的响应：

```php
use App\Models\User;
use function Laravel\Prompts\form;

$responses = form()
    ->text('What is your name?', required: true, name: 'name')
    ->password(
        label: 'What is your password?',
        validate: ['password' => 'min:8'],
        name: 'password'
    )
    ->confirm('Do you accept the terms?')
    ->submit();

User::create([
    'name' => $responses['name'],
    'password' => $responses['password'],
]);
```

使用 `form` 函数的主要好处是，用户可以使用 `CTRL + U` 返回表单中的上一个提示。这让用户可以修正错误或更改选择，而无需取消并重新启动整个表单。

如果你需要对表单中的某个提示进行更精细的控制，可以调用 `add` 方法，而不是直接调用某个提示函数。`add` 方法会接收用户此前提供的所有响应：

```php
use function Laravel\Prompts\form;
use function Laravel\Prompts\outro;
use function Laravel\Prompts\text;

$responses = form()
    ->text('What is your name?', required: true, name: 'name')
    ->add(function ($responses) {
        return text("How old are you, {$responses['name']}?");
    }, name: 'age')
    ->submit();

outro("Your name is {$responses['name']} and you are {$responses['age']} years old.");
```

<a id="informational-messages" name="informational-messages"></a>
## 信息提示

`note`、`info`、`warning`、`error` 和 `alert` 函数可用于显示信息提示消息：

```php
use function Laravel\Prompts\info;

info('Package installed successfully.');
```

<a id="callouts" name="callouts"></a>
## 提示框

`callout` 函数会显示一个带有标签和内容的方框消息。提示框非常适合用于展示需要醒目呈现的重要信息，例如部署摘要、错误详情或状态更新：

```php
use function Laravel\Prompts\callout;

callout(
    label: 'Environment Configured',
    content: 'Your application is running in production mode with 4 workers.',
);
```

你可以将 `warning` 或 `error` 作为 `type` 参数传入，以更改提示框的视觉样式：

```php
callout(
    label: 'Deprecation Notice',
    content: 'The `--prefer-stable` flag will be removed in v4.0. Use `--stability=stable` instead.',
    type: 'warning',
);

callout(
    label: 'Database Connection Failed',
    content: 'Could not connect to MySQL on 127.0.0.1:3306.',
    type: 'error',
);
```

`info` 参数会向提示框添加一行页脚，适合用于显示 ID 或时间戳等元数据：

```php
callout(
    label: 'Deployment Summary',
    content: 'Your application was deployed to production.',
    info: 'deploy-id: d4f8a2c',
);
```

<a id="callout-rich-content" name="callout-rich-content"></a>
#### 富文本内容

除了传入字符串之外，你还可以传入一个包含字符串和元素的数组，以构建结构化的富文本提示框。`Element` 类提供了用于创建标题、无序列表、有序列表、键值列表和链接的工厂方法：

```php
use Laravel\Prompts\Elements\Element;

use function Laravel\Prompts\callout;

callout('Deployment Summary', [
    'Your application was deployed to production at 2024-03-15 14:32 UTC.',
    Element::heading('What Changed'),
    Element::bulletedList([
        'Migrated 3 pending database migrations',
        'Cleared and rebuilt route cache',
        'Restarted 4 queue workers',
    ]),
    Element::heading('Next Steps'),
    Element::numberedList([
        'Verify the health check endpoint at /up',
        'Monitor error rates for the next 15 minutes',
        'Confirm background jobs are processing',
    ]),
]);
```

你也可以使用 `Element::keyValueList` 来显示带标签的数据：

```php
callout('Database Connection Failed', [
    'Could not connect to the database server.',
    Element::keyValueList([
        'Host' => '127.0.0.1',
        'Port' => '3306',
        'Database' => 'forge',
        'Status' => 'Connection refused',
    ]),
], type: 'error');
```

`Element::link` 方法会在支持 [OSC 8](https://gist.github.com/egmontkob/eb114294efbcd5adb1944c9f3cb5feda) 的终端中创建可点击的超链接。你可以只提供 URL，或者同时提供 URL 和自定义标签：

```php
callout('Server Health Check', [
    'Multiple services are reporting degraded performance.',
    Element::heading('Affected Services'),
    'Look here: '.Element::link('https://example.com/health', 'Health Dashboard'),
    Element::link('https://example.com/health'),
]);
```

如果未提供标签，URL 本身将作为链接文本显示。

<a id="tables" name="tables"></a>
## 表格

`table` 函数可以轻松地显示多行和多列数据。你只需提供表格的列名和数据即可：

```php
use function Laravel\Prompts\table;

table(
    headers: ['Name', 'Email'],
    rows: User::all(['name', 'email'])->toArray()
);
```

<a id="spin" name="spin"></a>
## 加载动画

`spin` 函数会在执行指定回调时显示一个加载动画以及可选的消息。它用于指示正在进行的处理过程，并在完成后返回回调的结果：

```php
use function Laravel\Prompts\spin;

$response = spin(
    callback: fn () => Http::get('http://example.com'),
    message: 'Fetching response...'
);
```

> [!WARNING]
> `spin` 函数需要 [PCNTL](https://www.php.net/manual/en/book.pcntl.php) PHP 扩展才能播放加载动画。当该扩展不可用时，将改为显示静态版本的加载指示器。

<a id="progress" name="progress"></a>
## 进度条

对于耗时较长的任务，显示进度条来告知用户任务完成进度会很有帮助。使用 `progress` 函数，Laravel 将显示一个进度条，并在遍历给定的可迭代值时逐次推进其进度：

```php
use function Laravel\Prompts\progress;

$users = progress(
    label: 'Updating users',
    steps: User::all(),
    callback: fn ($user) => $this->performTask($user)
);
```

`progress` 函数的行为类似于 map 函数，会返回一个包含每次迭代回调返回值的数组。

回调还可以接收 `Laravel\Prompts\Progress` 实例，使你可以在每次迭代时修改标签和提示信息：

```php
$users = progress(
    label: 'Updating users',
    steps: User::all(),
    callback: function ($user, $progress) {
        $progress
            ->label("Updating {$user->name}")
            ->hint("Created on {$user->created_at}");

        return $this->performTask($user);
    },
    hint: 'This may take some time.'
);
```

有时，你可能需要对进度条的推进进行更手动的控制。首先，定义该过程将要遍历的总步数。然后，在处理完每一项后，通过 `advance` 方法推进进度条：

```php
$progress = progress(label: 'Updating users', steps: 10);

$users = User::all();

$progress->start();

foreach ($users as $user) {
    $this->performTask($user);

    $progress->advance();
}

$progress->finish();
```

<a id="task" name="task"></a>
## 任务

`task` 函数会在执行给定回调时显示一个带标签的任务，附带加载动画和可滚动的实时输出区域。它非常适合用于包裹依赖安装或部署脚本等耗时较长的过程，实时呈现当前正在发生的事情：

```php
use function Laravel\Prompts\task;

task(
    label: 'Installing dependencies',
    callback: function ($logger) {
        // Long-running process...
    }
);
```

回调会接收一个 `Logger` 实例，你可以使用它在任务的输出区域中显示日志行、状态消息和流式文本。

> [!WARNING]
> `task` 函数需要 [PCNTL](https://www.php.net/manual/en/book.pcntl.php) PHP 扩展才能播放加载动画。当该扩展不可用时，将改为显示静态版本的任务视图。

<a id="task-logging" name="task-logging"></a>
#### 记录日志行

`line` 方法会向任务的滚动输出区域写入单行日志：

```php
task(
    label: 'Installing dependencies',
    callback: function ($logger) {
        $logger->line('Resolving packages...');
        // ...
        $logger->line('Downloading laravel/framework');
        // ...
    }
);
```

<a id="task-status-messages" name="task-status-messages"></a>
#### 状态消息

你可以使用 `success`、`warning` 和 `error` 方法来显示状态消息。这些消息会作为固定、高亮显示的消息出现在滚动日志区域的上方：

```php
task(
    label: 'Deploying application',
    callback: function ($logger) {
        $logger->line('Pulling latest changes...');
        // ...
        $logger->success('Changes pulled!');

        $logger->line('Running migrations...');
        // ...
        $logger->warning('No new migrations to run.');

        $logger->line('Clearing cache...');
        // ...
        $logger->success('Cache cleared!');
    }
);
```

<a id="task-label" name="task-label"></a>
#### 更新标签

`label` 方法允许你在任务运行时更新任务的标签：

```php
task(
    label: 'Starting deployment...',
    callback: function ($logger) {
        $logger->label('Pulling latest changes...');
        // ...
        $logger->label('Running migrations...');
        // ...
        $logger->label('Clearing cache...');
        // ...
    }
);
```

<a id="task-sub-label" name="task-sub-label"></a>
#### 显示子标签

`subLabel` 方法会在任务主标签下方显示一行较暗的文本，适合用于传达诸如当前正在执行的步骤等临时状态。传入空字符串即可清除子标签：

```php
task(
    label: 'Deploying',
    callback: function ($logger) {
        $logger->subLabel('Building assets...');
        // ...
        $logger->subLabel('Running migrations...');
        // ...
        $logger->subLabel('');
    }
);
```

你也可以通过 `subLabel` 参数提供一个初始子标签：

```php
task(
    label: 'Deploying',
    callback: function ($logger) {
        // ...
    },
    subLabel: 'Preparing...'
);
```

<a id="task-streaming" name="task-streaming"></a>
#### 流式文本

对于逐步产生输出的过程（例如 AI 生成的响应），`partial` 方法允许你逐词或逐块地流式输出文本。流式传输完成后，调用 `commitPartial` 来最终确定输出：

```php
task(
    label: 'Generating response...',
    callback: function ($logger) {
        foreach ($words as $word) {
            $logger->partial($word . ' ');
        }

        $logger->commitPartial();
    }
);
```

<a id="task-limit" name="task-limit"></a>
#### 自定义输出行数限制

默认情况下，任务最多显示 10 行滚动输出。你可以通过 `limit` 参数对此进行自定义：

```php
task(
    label: 'Installing dependencies',
    callback: function ($logger) {
        // ...
    },
    limit: 20
);
```

<a id="task-keep-summary" name="task-keep-summary"></a>
#### 保留摘要

默认情况下，回调完成后任务的输出会被清除。如果你希望在任务完成后将状态消息保留在屏幕上，可以传入 `keepSummary` 参数：

```php
task(
    label: 'Deploying',
    callback: function ($logger) {
        $logger->success('Assets built');
        // ...
        $logger->success('Migrations complete');
    },
    keepSummary: true,
);
```

<a id="stream" name="stream"></a>
## 流式输出

`stream` 函数会以流式方式将文本显示到终端中，非常适合显示 AI 生成的内容或任何增量到达的文本：

```php
use function Laravel\Prompts\stream;

$stream = stream();

foreach ($words as $word) {
    $stream->append($word . ' ');
    usleep(25_000); // Simulate delay between chunks...
}

$stream->close();
```

`append` 方法会向流中添加文本，并以渐进淡入的效果渲染。所有内容都流式输出完成后，调用 `close` 方法来最终确定输出并恢复光标。

<a id="terminal-title" name="terminal-title"></a>
## 终端标题

`title` 函数会更新用户终端窗口或标签页的标题：

```php
use function Laravel\Prompts\title;

title('Installing Dependencies');
```

要将终端标题重置回默认值，请传入空字符串：

```php
title('');
```

<a id="clear" name="clear"></a>
## 清空终端

`clear` 函数可用于清空用户的终端：

```php
use function Laravel\Prompts\clear;

clear();
```

<a id="terminal-considerations" name="terminal-considerations"></a>
## 终端注意事项

<a id="terminal-width" name="terminal-width"></a>
#### 终端宽度

如果任何标签、选项或验证消息的长度超过了用户终端的“列数”，它将被自动截断以适应屏幕。如果你的用户可能使用较窄的终端，请考虑尽量缩短这些字符串的长度。通常安全的字符上限为 74 个字符，以支持 80 字符宽度的终端。

<a id="terminal-height" name="terminal-height"></a>
#### 终端高度

对于任何接受 `scroll` 参数的提示，配置的值将自动缩减以适应用户终端的高度，其中会包含验证消息所需的空间。

<a id="fallbacks" name="fallbacks"></a>
## 不支持的环境与回退机制

Laravel Prompts 支持 macOS、Linux 以及带有 WSL 的 Windows。由于 Windows 版 PHP 的限制，目前无法在 WSL 之外的 Windows 环境下使用 Laravel Prompts。

因此，Laravel Prompts 支持回退到替代实现，例如 [Symfony Console Question Helper](https://symfony.com/doc/current/components/console/helpers/questionhelper.html)。

> [!NOTE]
> 当配合 Laravel 框架使用 Laravel Prompts 时，系统已为你配置好了每个提示的回退实现，并在不支持的环境中自动启用。

<a id="fallback-conditions" name="fallback-conditions"></a>
#### 回退条件

如果你没有使用 Laravel，或者需要自定义何时启用回退行为，可以向 `Prompt` 类的静态方法 `fallbackWhen` 传入一个布尔值：

```php
use Laravel\Prompts\Prompt;

Prompt::fallbackWhen(
    ! $input->isInteractive() || windows_os() || app()->runningUnitTests()
);
```

<a id="fallback-behavior" name="fallback-behavior"></a>
#### 回退行为

如果你没有使用 Laravel，或者需要自定义回退行为，可以向每个提示类的静态方法 `fallbackUsing` 传入一个闭包：

```php
use Laravel\Prompts\TextPrompt;
use Symfony\Component\Console\Question\Question;
use Symfony\Component\Console\Style\SymfonyStyle;

TextPrompt::fallbackUsing(function (TextPrompt $prompt) use ($input, $output) {
    $question = (new Question($prompt->label, $prompt->default ?: null))
        ->setValidator(function ($answer) use ($prompt) {
            if ($prompt->required && $answer === null) {
                throw new \RuntimeException(
                    is_string($prompt->required) ? $prompt->required : 'Required.'
                );
            }

            if ($prompt->validate) {
                $error = ($prompt->validate)($answer ?? '');

                if ($error) {
                    throw new \RuntimeException($error);
                }
            }

            return $answer;
        });

    return (new SymfonyStyle($input, $output))
        ->askQuestion($question);
});
```

必须为每个提示类单独配置回退行为。该闭包将接收该提示类的一个实例，并必须返回适合该提示的返回值类型。

<a id="testing" name="testing"></a>
## 测试

Laravel 提供了多种方法，用于测试你的命令是否显示了预期的 Prompt 消息：

```php tab=Pest
test('report generation', function () {
    $this->artisan('report:generate')
        ->expectsPromptsInfo('Welcome to the application!')
        ->expectsPromptsWarning('This action cannot be undone')
        ->expectsPromptsError('Something went wrong')
        ->expectsPromptsAlert('Important notice!')
        ->expectsPromptsIntro('Starting process...')
        ->expectsPromptsOutro('Process completed!')
        ->expectsPromptsTable(
            headers: ['Name', 'Email'],
            rows: [
                ['Taylor Otwell', 'taylor@example.com'],
                ['Jason Beggs', 'jason@example.com'],
            ]
        )
        ->assertExitCode(0);
});
```

```php tab=PHPUnit
public function test_report_generation(): void
{
    $this->artisan('report:generate')
        ->expectsPromptsInfo('Welcome to the application!')
        ->expectsPromptsWarning('This action cannot be undone')
        ->expectsPromptsError('Something went wrong')
        ->expectsPromptsAlert('Important notice!')
        ->expectsPromptsIntro('Starting process...')
        ->expectsPromptsOutro('Process completed!')
        ->expectsPromptsTable(
            headers: ['Name', 'Email'],
            rows: [
                ['Taylor Otwell', 'taylor@example.com'],
                ['Jason Beggs', 'jason@example.com'],
            ]
        )
        ->assertExitCode(0);
}
```
