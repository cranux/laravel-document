# Artisan 控制台

- [简介](#introduction)
    - [Tinker (REPL)](#tinker)
- [编写命令](#writing-commands)
    - [生成命令](#generating-commands)
    - [命令结构](#command-structure)
    - [闭包命令](#closure-commands)
    - [可隔离命令](#isolatable-commands)
- [定义输入期望](#defining-input-expectations)
    - [参数](#arguments)
    - [选项](#options)
    - [输入数组](#input-arrays)
    - [输入描述](#input-descriptions)
    - [提示缺失的输入](#prompting-for-missing-input)
- [命令 I/O](#command-io)
    - [获取输入](#retrieving-input)
    - [提示输入](#prompting-for-input)
    - [写入输出](#writing-output)
- [注册命令](#registering-commands)
- [以编程方式执行命令](#programmatically-executing-commands)
    - [从其他命令中调用命令](#calling-commands-from-other-commands)
- [信号处理](#signal-handling)
- [Dev 命令](#the-dev-command)
    - [自定义 Dev 进程](#customizing-dev-processes)
    - [过滤 Dev 进程](#filtering-dev-processes)
- [Stub 自定义](#stub-customization)
- [事件](#events)

<a id="introduction" name="introduction"></a>
## 简介

Artisan 是 Laravel 自带的命令行界面。Artisan 以 `artisan` 脚本的形式存在于应用的根目录中，并提供了许多在构建应用时可以使用的实用命令。要查看所有可用 Artisan 命令的列表，可以使用 `list` 命令：

```shell
php artisan list
```

每个命令还包含一个“帮助”界面，用于显示并描述该命令可用的参数和选项。要查看帮助界面，只需在命令名称前加上 `help`：

```shell
php artisan help migrate
```

<a id="laravel-sail" name="laravel-sail"></a>
#### Laravel Sail

如果你正在使用 [Laravel Sail](/php/docs/13.x/sail) 作为本地开发环境，请记住使用 `sail` 命令行来调用 Artisan 命令。Sail 将在应用的 Docker 容器内执行你的 Artisan 命令：

```shell
./vendor/bin/sail artisan list
```

<a id="tinker" name="tinker"></a>
### Tinker (REPL)

[Laravel Tinker](https://github.com/laravel/tinker) 是 Laravel 框架强大的 REPL，由 [PsySH](https://github.com/bobthecow/psysh) 扩展包提供支持。

<a id="installation" name="installation"></a>
#### 安装

所有 Laravel 应用默认都包含 Tinker。不过，如果你之前从应用中移除了 Tinker，可以使用 Composer 重新安装它：

```shell
composer require laravel/tinker
```

> [!NOTE]
> 希望在与 Laravel 应用交互时获得热重载、多行代码编辑和自动补全功能？不妨试试 [Tinkerwell](https://tinkerwell.app)！

<a id="usage" name="usage"></a>
#### 使用方法

Tinker 允许你在命令行上与整个 Laravel 应用进行交互，包括 Eloquent 模型、任务、事件等。要进入 Tinker 环境，请运行 `tinker` Artisan 命令：

```shell
php artisan tinker
```

你可以使用 `vendor:publish` 命令发布 Tinker 的配置文件：

```shell
php artisan vendor:publish --provider="Laravel\Tinker\TinkerServiceProvider"
```

> [!WARNING]
> `dispatch` 辅助函数和 `Dispatchable` 类上的 `dispatch` 方法依赖垃圾回收机制将任务放入队列。因此，在使用 Tinker 时，你应该使用 `Bus::dispatch` 或 `Queue::push` 来分发任务。

<a id="command-allow-list" name="command-allow-list"></a>
#### 命令白名单

Tinker 使用“白名单”来决定哪些 Artisan 命令被允许在其 Shell 中运行。默认情况下，你可以运行 `clear-compiled`、`down`、`env`、`inspire`、`migrate`、`migrate:install`、`up` 和 `optimize` 命令。如果你想允许更多命令，可以将它们添加到 `tinker.php` 配置文件的 `commands` 数组中：

```php
'commands' => [
    // App\Console\Commands\ExampleCommand::class,
],
```

<a id="classes-that-should-not-be-aliased" name="classes-that-should-not-be-aliased"></a>
#### 不应设置别名的类

通常，Tinker 会在你在 Tinker 中与类交互时自动为类设置别名。不过，你可能希望某些类永远不要设置别名。你可以通过在 `tinker.php` 配置文件的 `dont_alias` 数组中列出这些类来实现这一点：

```php
'dont_alias' => [
    App\Models\User::class,
],
```

<a id="writing-commands" name="writing-commands"></a>
## 编写命令

除了 Artisan 提供的命令之外，你还可以构建自己的自定义命令。命令通常存储在 `app/Console/Commands` 目录中；不过，只要你指示 Laravel [扫描其他目录以查找 Artisan 命令](#registering-commands)，就可以自由选择自己的存储位置。

<a id="generating-commands" name="generating-commands"></a>
### 生成命令

要创建新命令，可以使用 `make:command` Artisan 命令。该命令将在 `app/Console/Commands` 目录中创建一个新的命令类。如果应用中尚不存在该目录，也不用担心——它会在你第一次运行 `make:command` Artisan 命令时自动创建：

```shell
php artisan make:command SendEmails
```

<a id="command-structure" name="command-structure"></a>
### 命令结构

生成命令后，你应该使用 `Signature` 和 `Description` 属性来定义命令的签名和描述。`Signature` 属性还允许你定义[命令的输入期望](#defining-input-expectations)。当命令执行时，将调用 `handle` 方法。你可以将命令逻辑放在此方法中。

让我们来看一个示例命令。请注意，我们可以通过命令的 `handle` 方法请求所需的任何依赖。Laravel [服务容器](/php/docs/13.x/container)会自动注入在此方法签名中进行类型提示的所有依赖：

```php
<?php

namespace App\Console\Commands;

use App\Models\User;
use App\Support\DripEmailer;
use Illuminate\Console\Attributes\Description;
use Illuminate\Console\Attributes\Signature;
use Illuminate\Console\Command;

#[Signature('mail:send {user}')]
#[Description('Send a marketing email to a user')]
class SendEmails extends Command
{
    /**
     * Execute the console command.
     */
    public function handle(DripEmailer $drip): void
    {
        $drip->send(User::find($this->argument('user')));
    }
}
```

> [!NOTE]
> 为了提高代码复用性，良好的实践是保持控制台命令精简，并让它们将具体任务委托给应用服务来完成。在上面的示例中，请注意我们注入了一个服务类来完成发送邮件的“繁重工作”。

<a id="exit-codes" name="exit-codes"></a>
#### 退出状态码

如果 `handle` 方法没有返回任何内容且命令成功执行，命令将以退出状态码 `0` 退出，表示成功。不过，`handle` 方法也可以选择返回一个整数，以手动指定命令的退出状态码：

```php
$this->error('Something went wrong.');

return 1;
```

如果你想从命令内的任何方法中使命令“失败”，可以使用 `fail` 方法。`fail` 方法将立即终止命令的执行，并返回退出状态码 `1`：

```php
$this->fail('Something went wrong.');
```

<a id="closure-commands" name="closure-commands"></a>
### 闭包命令

基于闭包的命令提供了一种替代将控制台命令定义为类的方式。就像路由闭包是控制器的替代方案一样，你可以将命令闭包视为命令类的替代方案。

尽管 `routes/console.php` 文件并不定义 HTTP 路由，但它定义了进入应用的基于控制台的入口点（路由）。在这个文件中，你可以使用 `Artisan::command` 方法定义所有基于闭包的控制台命令。`command` 方法接收两个参数：[命令签名](#defining-input-expectations)和一个接收命令参数和选项的闭包：

```php
Artisan::command('mail:send {user}', function (string $user) {
    $this->info("Sending email to: {$user}!");
});
```

该闭包绑定到底层命令实例，因此你可以完全访问在完整命令类中通常可以访问的所有辅助方法。

<a id="type-hinting-dependencies" name="type-hinting-dependencies"></a>
#### 类型提示依赖

除了接收命令的参数和选项之外，命令闭包还可以对希望从[服务容器](/php/docs/13.x/container)中解析的额外依赖进行类型提示：

```php
use App\Models\User;
use App\Support\DripEmailer;
use Illuminate\Support\Facades\Artisan;

Artisan::command('mail:send {user}', function (DripEmailer $drip, string $user) {
    $drip->send(User::find($user));
});
```

<a id="closure-command-descriptions" name="closure-command-descriptions"></a>
#### 闭包命令描述

在定义基于闭包的命令时，可以使用 `purpose` 方法为命令添加描述。当你运行 `php artisan list` 或 `php artisan help` 命令时，将显示此描述：

```php
Artisan::command('mail:send {user}', function (string $user) {
    // ...
})->purpose('Send a marketing email to a user');
```

<a id="isolatable-commands" name="isolatable-commands"></a>
### 可隔离命令

> [!WARNING]
> 要使用此功能，你的应用必须使用 `memcached`、`redis`、`dynamodb`、`database`、`file` 或 `array` 缓存驱动作为应用的默认缓存驱动。此外，所有服务器必须与同一个中央缓存服务器通信。

有时，你可能希望确保同一时间只能运行一个命令实例。为此，你可以在命令类上实现 `Illuminate\Contracts\Console\Isolatable` 接口：

```php
<?php

namespace App\Console\Commands;

use Illuminate\Console\Command;
use Illuminate\Contracts\Console\Isolatable;

class SendEmails extends Command implements Isolatable
{
    // ...
}
```

当你将命令标记为 `Isolatable` 时，Laravel 会自动为该命令提供 `--isolated` 选项，无需在命令选项中显式定义它。当使用该选项调用命令时，Laravel 会确保没有该命令的其他实例已经在运行。Laravel 通过尝试使用应用的默认缓存驱动获取原子锁来实现这一点。如果命令的其他实例正在运行，该命令将不会执行；不过，该命令仍将以成功的退出状态码退出：

```shell
php artisan mail:send 1 --isolated
```

如果你想指定命令在无法执行时应返回的退出状态码，可以通过 `isolated` 选项提供所需的退出状态码：

```shell
php artisan mail:send 1 --isolated=12
```

<a id="lock-id" name="lock-id"></a>
#### 锁 ID

默认情况下，Laravel 将使用命令的名称来生成用于在应用缓存中获取原子锁的字符串键。不过，你可以通过在 Artisan 命令类上定义 `isolatableId` 方法来自定义此键，从而允许你将命令的参数或选项整合到键中：

```php
/**
 * Get the isolatable ID for the command.
 */
public function isolatableId(): string
{
    return $this->argument('user');
}
```

<a id="lock-expiration-time" name="lock-expiration-time"></a>
#### 锁过期时间

默认情况下，隔离锁会在命令完成后过期。或者，如果命令被中断而无法完成，锁将在一小时后过期。不过，你可以通过在命令上定义 `isolationLockExpiresAt` 方法来调整锁的过期时间：

```php
use DateTimeInterface;
use DateInterval;

/**
 * Determine when an isolation lock expires for the command.
 */
public function isolationLockExpiresAt(): DateTimeInterface|DateInterval
{
    return now()->plus(minutes: 5);
}
```

<a id="defining-input-expectations" name="defining-input-expectations"></a>
## 定义输入期望

在编写控制台命令时，通常需要通过参数或选项从用户那里收集输入。Laravel 允许你在命令上使用 `signature` 属性非常方便地定义期望从用户获取的输入。`signature` 属性使你可以用一种简洁、富有表现力且类似路由的语法来定义命令的名称、参数和选项。

<a id="arguments" name="arguments"></a>
### 参数

所有用户提供的参数和选项都包裹在花括号中。在下面的示例中，命令定义了一个必需参数 `user`：

```php
/**
 * The name and signature of the console command.
 *
 * @var string
 */
protected $signature = 'mail:send {user}';
```

你也可以将参数设为可选，或者为参数定义默认值：

```php
// Optional argument...
'mail:send {user?}'

// Optional argument with default value...
'mail:send {user=foo}'
```
<a id="options" name="options"></a>
### 选项

选项与参数类似，是另一种形式的用户输入。通过命令行提供选项时，它们以两个连字符（`--`）作为前缀。选项有两种类型：接收值的选项和不接收值的选项。不接收值的选项充当布尔值“开关”。让我们看一个此类选项的示例：

```php
/**
 * The name and signature of the console command.
 *
 * @var string
 */
protected $signature = 'mail:send {user} {--queue}';
```

在这个示例中，调用 Artisan 命令时可以指定 `--queue` 开关。如果传入了 `--queue` 开关，该选项的值将为 `true`。否则，其值将为 `false`：

```shell
php artisan mail:send 1 --queue
```

<a id="options-with-values" name="options-with-values"></a>
#### 带值的选项

接下来，让我们看一个期望接收值的选项。如果用户必须为选项指定一个值，你应该在选项名称后面加上 `=` 符号：

```php
/**
 * The name and signature of the console command.
 *
 * @var string
 */
protected $signature = 'mail:send {user} {--queue=}';
```

在这个示例中，用户可以像这样为选项传入一个值。如果在调用命令时未指定该选项，其值将为 `null`：

```shell
php artisan mail:send 1 --queue=default
```

你可以通过在选项名称后面指定默认值来为选项分配默认值。如果用户没有传入选项值，则会使用该默认值：

```php
'mail:send {user} {--queue=default}'
```

<a id="option-shortcuts" name="option-shortcuts"></a>
#### 选项简写

要在定义选项时分配简写，你可以在选项名称之前指定它，并使用 `|` 字符作为分隔符将简写与完整的选项名称分隔开：

```php
'mail:send {user} {--Q|queue=}'
```

在终端中调用命令时，选项简写应以单个连字符为前缀，并且在为选项指定值时不应包含 `=` 字符：

```shell
php artisan mail:send 1 -Qdefault
```

<a id="input-arrays" name="input-arrays"></a>
### 输入数组

如果你想将参数或选项定义为期望接收多个输入值，可以使用 `*` 字符。首先，让我们看一个指定此类参数的示例：

```php
'mail:send {user*}'
```

运行此命令时，可以按顺序向命令行传入 `user` 参数。例如，以下命令会将 `user` 的值设置为包含 `1` 和 `2` 的数组：

```shell
php artisan mail:send 1 2
```

该 `*` 字符还可以与可选参数定义结合使用，以允许零个或多个参数实例：

```php
'mail:send {user?*}'
```

<a id="option-arrays" name="option-arrays"></a>
#### 选项数组

当定义期望接收多个输入值的选项时，传递给命令的每个选项值都应以选项名称作为前缀：

```php
'mail:send {--id=*}'
```

可以通过传递多个 `--id` 参数来调用此类命令：

```shell
php artisan mail:send --id=1 --id=2
```

<a id="input-descriptions" name="input-descriptions"></a>
### 输入描述

你可以通过使用冒号将参数名称与描述分隔开，从而为输入参数和选项分配描述。如果你需要更多空间来定义命令，可以随时将定义拆分成多行：

```php
/**
 * The name and signature of the console command.
 *
 * @var string
 */
protected $signature = 'mail:send
                        {user : The ID of the user}
                        {--queue : Whether the job should be queued}';
```

<a id="prompting-for-missing-input" name="prompting-for-missing-input"></a>
### 缺失输入提示

如果你的命令包含必填参数，当用户未提供这些参数时，他们会收到一条错误消息。或者，你也可以通过实现 `PromptsForMissingInput` 接口来配置命令，使其在缺少必填参数时自动提示用户：

```php
<?php

namespace App\Console\Commands;

use Illuminate\Console\Command;
use Illuminate\Contracts\Console\PromptsForMissingInput;

class SendEmails extends Command implements PromptsForMissingInput
{
    /**
     * The name and signature of the console command.
     *
     * @var string
     */
    protected $signature = 'mail:send {user}';

    // ...
}
```

如果 Laravel 需要从用户那里收集必填参数，它会自动使用参数名称或描述智能地组织问题并向用户询问该参数。如果你想自定义用于收集必填参数的问题，可以实现 `promptForMissingArgumentsUsing` 方法，返回一个以参数名称为键的问题数组：

```php
/**
 * Prompt for missing input arguments using the returned questions.
 *
 * @return array<string, string>
 */
protected function promptForMissingArgumentsUsing(): array
{
    return [
        'user' => 'Which user ID should receive the mail?',
    ];
}
```

你还可以使用包含问题和占位符的元组来提供占位符文本：

```php
return [
    'user' => ['Which user ID should receive the mail?', 'E.g. 123'],
];
```

如果你想完全控制提示过程，可以提供一个闭包，用于向用户发出提示并返回他们的回答：

```php
use App\Models\User;
use function Laravel\Prompts\search;

// ...

return [
    'user' => fn () => search(
        label: 'Search for a user:',
        placeholder: 'E.g. Taylor Otwell',
        options: fn ($value) => strlen($value) > 0
            ? User::whereLike('name', "%{$value}%")->pluck('name', 'id')->all()
            : []
    ),
];
```

> [!NOTE]
完整的 [Laravel Prompts](/php/docs/13.x/prompts) 文档包含有关可用提示及其用法的更多信息。

如果你想提示用户选择或输入[选项](#options)，可以在命令的 `handle` 方法中加入提示。不过，如果你只希望在用户也同时被自动提示输入缺失参数时才提示他们，则可以实现 `afterPromptingForMissingArguments` 方法：

```php
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Output\OutputInterface;
use function Laravel\Prompts\confirm;

// ...

/**
 * Perform actions after the user was prompted for missing arguments.
 */
protected function afterPromptingForMissingArguments(InputInterface $input, OutputInterface $output): void
{
    $input->setOption('queue', confirm(
        label: 'Would you like to queue the mail?',
        default: $this->option('queue')
    ));
}
```

<a id="command-io" name="command-io"></a>
## 命令 I/O

<a id="retrieving-input" name="retrieving-input"></a>
### 获取输入

在命令执行期间，你很可能需要访问命令所接收的参数和选项的值。为此，你可以使用 `argument` 和 `option` 方法。如果某个参数或选项不存在，将返回 `null`：

```php
/**
 * Execute the console command.
 */
public function handle(): void
{
    $userId = $this->argument('user');
}
```

如果你需要将所有参数作为 `array` 获取，可以调用 `arguments` 方法：

```php
$arguments = $this->arguments();
```

使用 `option` 方法可以像获取参数一样轻松获取选项。要将所有选项作为数组获取，请调用 `options` 方法：

```php
// Retrieve a specific option...
$queueName = $this->option('queue');

// Retrieve all options as an array...
$options = $this->options();
```

你可以使用 `input` 方法将命令的参数和选项作为 `Illuminate\Console\CommandInput` 实例获取，该实例提供了与 HTTP 请求和其他数据容器上相同的类型化访问器：

```php
use App\Enums\ReportType;

/**
 * Execute the console command.
 */
public function handle(): void
{
    $input = $this->input()->date('from');

    // ...
}
```

`input` 方法也可用于从参数或选项中获取单个输入值：

```php
$queue = $this->input('queue', 'default');
```

<a id="prompting-for-input" name="prompting-for-input"></a>
### 提示输入

> [!NOTE]
> [Laravel Prompts](/php/docs/13.x/prompts) 是一个 PHP 扩展包，用于为命令行应用程序添加美观且用户友好的表单，具有类似浏览器的功能，包括占位符文本和验证。

除了显示输出外，你还可以在命令执行期间要求用户提供输入。`ask` 方法会用给定的问题提示用户，接收他们的输入，然后将用户的输入返回给你的命令：

```php
/**
 * Execute the console command.
 */
public function handle(): void
{
    $name = $this->ask('What is your name?');

    // ...
}
```

`ask` 方法还接受一个可选的第二个参数，用于指定在用户未提供输入时应返回的默认值：

```php
$name = $this->ask('What is your name?', 'Taylor');
```

`secret` 方法与 `ask` 类似，但用户在控制台中输入时，其输入内容对他们是不可见的。在询问密码等敏感信息时，此方法非常有用：

```php
$password = $this->secret('What is the password?');
```

<a id="asking-for-confirmation" name="asking-for-confirmation"></a>
#### 请求确认

如果你需要向用户请求一个简单的“是或否”确认，可以使用 `confirm` 方法。默认情况下，此方法会返回 `false`。但是，如果用户在提示后输入 `y` 或 `yes`，该方法将返回 `true`。

```php
if ($this->confirm('Do you wish to continue?')) {
    // ...
}
```

如有必要，你可以通过向 `confirm` 方法传递 `true` 作为第二个参数，来指定确认提示默认应返回 `true`：

```php
if ($this->confirm('Do you wish to continue?', true)) {
    // ...
}
```

<a id="auto-completion" name="auto-completion"></a>
#### 自动补全

`anticipate` 方法可用于为可能的选项提供自动补全。无论自动补全提示如何，用户仍然可以提供任何答案：

```php
$name = $this->anticipate('What is your name?', ['Taylor', 'Dayle']);
```

或者，你可以向 `anticipate` 方法传递一个闭包作为第二个参数。每当用户输入一个字符时，都会调用该闭包。该闭包应接收一个包含用户目前为止输入的字符串参数，并返回一个用于自动补全的选项数组：

```php
use App\Models\Address;

$name = $this->anticipate('What is your address?', function (string $input) {
    return Address::whereLike('name', "{$input}%")
        ->limit(5)
        ->pluck('name')
        ->all();
});
```

<a id="multiple-choice-questions" name="multiple-choice-questions"></a>
#### 多项选择题

如果你需要在提问时向用户提供一组预定义的选项，可以使用 `choice` 方法。通过将默认值的数组索引作为第三个参数传递给该方法，你可以设置在未选择任何选项时返回的默认值：

```php
$name = $this->choice(
    'What is your name?',
    ['Taylor', 'Dayle'],
    $defaultIndex
);
```

此外，`choice` 方法还接受可选的第四个和第五个参数，用于确定选择有效响应的最大尝试次数以及是否允许多选：

```php
$name = $this->choice(
    'What is your name?',
    ['Taylor', 'Dayle'],
    $defaultIndex,
    $maxAttempts = null,
    $allowMultipleSelections = false
);
```

<a id="writing-output" name="writing-output"></a>
### 编写输出

要向控制台发送输出，你可以使用 `line`、`newLine`、`info`、`comment`、`question`、`warn`、`alert` 和 `error` 方法。这些方法中的每一个都会根据其用途使用适当的 ANSI 颜色。例如，让我们向用户显示一些常规信息。通常，`info` 方法会在控制台中以绿色文本显示：

```php
/**
 * Execute the console command.
 */
public function handle(): void
{
    // ...

    $this->info('The command was successful!');
}
```

要显示错误消息，请使用 `error` 方法。错误消息文本通常显示为红色：

```php
$this->error('Something went wrong!');
```

你可以使用 `line` 方法显示纯文本（无颜色）：

```php
$this->line('Display this on the screen');
```

你可以使用 `newLine` 方法显示空行：

```php
// Write a single blank line...
$this->newLine();

// Write three blank lines...
$this->newLine(3);
```

<a id="tables" name="tables"></a>
#### 表格

`table` 方法可以轻松地正确格式化多行/多列数据。你只需提供列名和表格数据，Laravel 就会自动为你计算合适的表格宽度和高度：

```php
use App\Models\User;

$this->table(
    ['Name', 'Email'],
    User::all(['name', 'email'])->toArray()
);
```

<a id="progress-bars" name="progress-bars"></a>
#### 进度条

对于长时间运行的任务，显示进度条以告知用户任务完成进度会很有帮助。使用 `withProgressBar` 方法，Laravel 会显示一个进度条，并在遍历给定的可迭代值时每迭代一次就推进其进度：

```php
use App\Models\User;

$users = $this->withProgressBar(User::all(), function (User $user) {
    $this->performTask($user);
});
```

有时，你可能需要对进度条的推进方式进行更手动的控制。首先，定义该过程将迭代的总步数。然后，在处理完每一项后推进进度条：

```php
$users = App\Models\User::all();

$bar = $this->output->createProgressBar(count($users));

$bar->start();

foreach ($users as $user) {
    $this->performTask($user);

    $bar->advance();
}

$bar->finish();
```

> [!NOTE]
> 如需了解更多高级选项，请查看 [Symfony 进度条组件文档](https://symfony.com/doc/current/components/console/helpers/progressbar.html)。

<a id="registering-commands" name="registering-commands"></a>
## 注册命令

默认情况下，Laravel 会自动注册 `app/Console/Commands` 目录中的所有命令。不过，你也可以在应用程序的 `bootstrap/app.php` 文件中使用 `withCommands` 方法，指示 Laravel 扫描其他目录以查找 Artisan 命令：

```php
->withCommands([
    __DIR__.'/../app/Domain/Orders/Commands',
])
```

如有必要，你还可以将命令的类名传递给 `withCommands` 方法来手动注册命令：

```php
use App\Domain\Orders\Commands\SendEmails;

->withCommands([
    SendEmails::class,
])
```

当 Artisan 启动时，应用程序中的所有命令都将由[服务容器](/php/docs/13.x/container)解析并注册到 Artisan 中。
<a id="programmatically-executing-commands" name="programmatically-executing-commands"></a>
## 以编程方式执行命令

有时你可能希望在 CLI 之外执行 Artisan 命令。例如，你可能希望从路由或控制器中执行 Artisan 命令。你可以使用 `Artisan` 门面上的 `call` 方法来实现这一点。`call` 方法接受命令的签名名称或类名作为第一个参数，并将命令参数数组作为第二个参数。该方法将返回退出码：

```php
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Route;

Route::post('/user/{user}/mail', function (string $user) {
    $exitCode = Artisan::call('mail:send', [
        'user' => $user, '--queue' => 'default'
    ]);

    // ...
});
```

或者，你也可以将完整的 Artisan 命令作为字符串传递给 `call` 方法：

```php
Artisan::call('mail:send 1 --queue=default');
```

<a id="passing-array-values" name="passing-array-values"></a>
#### 传递数组值

如果你的命令定义了接受数组的选项，你可以向该选项传递一个值数组：

```php
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Route;

Route::post('/mail', function () {
    $exitCode = Artisan::call('mail:send', [
        '--id' => [5, 13]
    ]);
});
```

<a id="passing-boolean-values" name="passing-boolean-values"></a>
#### 传递布尔值

如果你需要为不接受字符串值的选项指定值，例如 `migrate:refresh` 命令中的 `--force` 标志，则应传递 `true` 或 `false` 作为该选项的值：

```php
$exitCode = Artisan::call('migrate:refresh', [
    '--force' => true,
]);
```

<a id="queueing-artisan-commands" name="queueing-artisan-commands"></a>
#### 将 Artisan 命令加入队列

使用 `Artisan` 门面上的 `queue` 方法，你甚至可以将 Artisan 命令加入队列，以便由你的[队列工作进程](/php/docs/13.x/queues)在后台处理。在使用此方法之前，请确保你已配置好队列并正在运行队列监听器：

```php
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Route;

Route::post('/user/{user}/mail', function (string $user) {
    Artisan::queue('mail:send', [
        'user' => $user, '--queue' => 'default'
    ]);

    // ...
});
```

使用 `onConnection` 和 `onQueue` 方法，你可以指定应将 Artisan 命令分发到的连接或队列：

```php
Artisan::queue('mail:send', [
    'user' => 1, '--queue' => 'default'
])->onConnection('redis')->onQueue('commands');
```

<a id="calling-commands-from-other-commands" name="calling-commands-from-other-commands"></a>
### 从其他命令中调用命令

有时你可能希望从现有的 Artisan 命令中调用其他命令。你可以使用 `call` 方法来实现这一点。这个 `call` 方法接受命令名称以及命令参数 / 选项数组：

```php
/**
 * Execute the console command.
 */
public function handle(): void
{
    $this->call('mail:send', [
        'user' => 1, '--queue' => 'default'
    ]);

    // ...
}
```

如果你想调用另一个控制台命令并抑制其所有输出，可以使用 `callSilently` 方法。`callSilently` 方法与 `call` 方法具有相同的签名：

```php
$this->callSilently('mail:send', [
    'user' => 1, '--queue' => 'default'
]);
```

<a id="signal-handling" name="signal-handling"></a>
## 信号处理

正如你可能知道的，操作系统允许向正在运行的进程发送信号。例如，`SIGTERM` 信号就是操作系统请求程序优雅终止的方式。如果你希望在 Artisan 控制台命令中监听信号并在信号发生时执行代码，可以使用 `trap` 方法：

```php
/**
 * Execute the console command.
 */
public function handle(): void
{
    $this->trap(SIGTERM, fn () => $this->shouldKeepRunning = false);

    while ($this->shouldKeepRunning) {
        // ...
    }
}
```

要同时监听多个信号，你可以向 `trap` 方法传递一个信号数组：

```php
$this->trap([SIGTERM, SIGQUIT], function (int $signal) {
    $this->shouldKeepRunning = false;

    dump($signal); // SIGTERM / SIGQUIT
});
```

<a id="the-dev-command" name="the-dev-command"></a>
## Dev 命令

`dev` Artisan 命令会在单个终端窗口中启动本地开发所需的所有进程。默认情况下，它会并发运行 PHP 开发服务器、队列工作进程、通过 [Pail](/php/docs/13.x/logging#tailing-log-messages-using-pail) 进行的日志跟踪以及 Vite 资源编译：

```shell
php artisan dev
```

在底层，`dev` 命令使用 `@laravel/multiplex` npm 包来管理这些进程，为每个进程提供各自的选项卡，并支持可搜索、可滚动的输出。每个进程都有标签和颜色编码，以便你轻松区分它们。如果某个进程崩溃，它会自动重启；当你退出时，所有输出都会写回到终端中，不会丢失任何内容。

> [!NOTE]
> `dev` 命令需要 Node 22.13 或更高版本。在 Windows 上，它会回退使用 `concurrently` npm 包，且选项卡界面不可用。

默认进程如下：

| 名称 | 命令 |
| --- | --- |
| `server` | `php artisan serve` |
| `queue` | `php artisan queue:listen --tries=1 --timeout=0` |
| `logs` | `php artisan pail --timeout=0` |
| `vite` | `npm run dev` |

> [!NOTE]
> `vite` 进程会自动检测你的 Node 包管理器（npm、pnpm、Yarn 或 Bun）并使用相应的运行命令。

<a id="customizing-dev-processes" name="customizing-dev-processes"></a>
### 自定义 Dev 进程

你可以使用 `DevCommands` 类来自定义 `dev` 命令运行的进程，通常在应用程序 `AppServiceProvider` 的 `boot` 方法中进行配置。`register` 方法接受一个命令字符串和一个可选的名称：

```php
use Illuminate\Foundation\DevCommands;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    DevCommands::register('some-command --flag', 'my-process');
}
```

在注册 Artisan 命令时，你可以使用 `artisan` 方法，它会自动为命令加上 `php artisan` 前缀：

```php
DevCommands::artisan('horizon', 'horizon');
```

同样，`node` 方法会为命令加上检测到的包管理器的运行命令前缀（例如 `npm run`），而 `nodeExec` 方法会为命令加上包管理器的执行命令前缀（例如 `npx`）：

```php
DevCommands::node('storybook', 'storybook');

DevCommands::nodeExec('tailwindcss -i resources/css/app.css -o public/css/app.css --watch', 'tailwind');
```

如果你注册了一个与默认进程同名的进程，你的进程将替换默认进程。例如，你可以自定义 server 进程以使用不同的端口：

```php
DevCommands::artisan('serve --host=localhost --port=9000', 'server');
```

你还可以自定义终端中进程标签的颜色。可用的颜色方法包括 `blue`、`purple`、`pink`、`orange`、`green` 和 `yellow`。你也可以向 `color` 方法传递自定义十六进制颜色：

```php
DevCommands::register('my-command', 'my-process')->green();

DevCommands::register('my-command', 'my-process')->color('#ff6347');
```

要查看所有已注册的 dev 进程而不启动它们，请使用 `dev:list` 命令：

```shell
php artisan dev:list
```

<a id="restarting-failed-processes" name="restarting-failed-processes"></a>
#### 重启失败的进程

如果某个进程崩溃，Laravel 会在短暂延迟后重启它，最多尝试五次，之后才将其标记为失败。如果进程在启动后一秒内退出，则不会重启，因为它最初很可能从未成功启动。使用 `r` 手动重启进程会重置该计数器。

你可以使用 `--no-restart` 选项在单次运行中禁用此行为：

```shell
php artisan dev --no-restart
```

或者，你也可以使用 `disableAutoRestart` 方法为整个应用程序禁用此行为：

```php
DevCommands::disableAutoRestart();
```

<a id="filtering-dev-processes" name="filtering-dev-processes"></a>
### 过滤 Dev 进程

你可以使用 `only` 方法指示 `dev` 命令在调用时仅运行特定进程。同样，你也可以使用 `except` 方法排除特定进程：

```php
// Only run the server and vite processes...
DevCommands::only('server', 'vite');

// Run all processes except the queue worker...
DevCommands::except('queue');
```

你可以使用 `withoutVendorCommands` 和 `withoutDefaultCommands` 方法排除扩展包注册的命令或 Laravel 的默认命令：

```php
DevCommands::withoutVendorCommands();

DevCommands::withoutDefaultCommands();
```

<a id="stub-customization" name="stub-customization"></a>
## Stub 自定义

Artisan 控制台的 `make` 命令用于创建各种类，例如控制器、任务、数据库迁移和测试。这些类是使用“stub”文件生成的，文件会根据你的输入填充对应的值。不过，你可能希望对 Artisan 生成的文件做一些细微修改。为此，你可以使用 `stub:publish` 命令将最常用的 stub 发布到你的应用程序中，以便进行自定义：

```shell
php artisan stub:publish
```

发布后的 stub 将位于应用程序根目录下的 `stubs` 目录中。当你使用 Artisan 的 `make` 命令生成相应的类时，你对这些 stub 所做的任何更改都会生效。

<a id="events" name="events"></a>
## 事件

Artisan 在运行命令时会分发三个事件：`Illuminate\Console\Events\ArtisanStarting`、`Illuminate\Console\Events\CommandStarting` 和 `Illuminate\Console\Events\CommandFinished`。当 Artisan 开始运行时会立即分发 `ArtisanStarting` 事件。接下来，在命令运行之前会立即分发 `CommandStarting` 事件。最后，在命令执行完成后会分发 `CommandFinished` 事件。
