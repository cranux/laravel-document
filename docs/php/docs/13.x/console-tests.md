# 控制台测试

- [简介](#introduction)
- [成功 / 失败预期](#success-failure-expectations)
- [输入 / 输出预期](#input-output-expectations)
- [控制台事件](#console-events)

<a id="introduction" name="introduction"></a>
## 简介

除了简化 HTTP 测试之外，Laravel 还提供了一个简洁的 API，用于测试应用程序的[自定义控制台命令](/php/docs/13.x/artisan)。

<a id="success-failure-expectations" name="success-failure-expectations"></a>
## 成功 / 失败预期

首先，让我们探讨如何对 Artisan 命令的退出码进行断言。为此，我们将使用 `artisan` 方法在测试中调用一个 Artisan 命令，然后使用 `assertExitCode` 方法断言该命令以指定的退出码执行完成：

```php tab=Pest
test('console command', function () {
    $this->artisan('inspire')->assertExitCode(0);
});
```

```php tab=PHPUnit
/**
 * Test a console command.
 */
public function test_console_command(): void
{
    $this->artisan('inspire')->assertExitCode(0);
}
```

你可以使用 `assertNotExitCode` 方法来断言命令没有以指定的退出码退出：

```php
$this->artisan('inspire')->assertNotExitCode(1);
```

当然，所有终端命令在成功时通常以状态码 `0` 退出，而在失败时以非零退出码退出。因此，为了方便起见，你可以使用 `assertSuccessful` 和 `assertFailed` 断言来判断指定命令是否以成功状态码退出：

```php
$this->artisan('inspire')->assertSuccessful();

$this->artisan('inspire')->assertFailed();
```

<a id="input-output-expectations" name="input-output-expectations"></a>
## 输入 / 输出预期

Laravel 允许你使用 `expectsQuestion` 方法轻松地为控制台命令“模拟”用户输入。此外，你还可以使用 `assertExitCode` 和 `expectsOutput` 方法指定期望控制台命令输出的退出码和文本。例如，考虑以下控制台命令：

```php
Artisan::command('question', function () {
    $name = $this->ask('What is your name?');

    $language = $this->choice('Which language do you prefer?', [
        'PHP',
        'Ruby',
        'Python',
    ]);

    $this->line('Your name is '.$name.' and you prefer '.$language.'.');
});
```

你可以使用以下测试来测试此命令：

```php tab=Pest
test('console command', function () {
    $this->artisan('question')
        ->expectsQuestion('What is your name?', 'Taylor Otwell')
        ->expectsQuestion('Which language do you prefer?', 'PHP')
        ->expectsOutput('Your name is Taylor Otwell and you prefer PHP.')
        ->doesntExpectOutput('Your name is Taylor Otwell and you prefer Ruby.')
        ->assertExitCode(0);
});
```

```php tab=PHPUnit
/**
 * Test a console command.
 */
public function test_console_command(): void
{
    $this->artisan('question')
        ->expectsQuestion('What is your name?', 'Taylor Otwell')
        ->expectsQuestion('Which language do you prefer?', 'PHP')
        ->expectsOutput('Your name is Taylor Otwell and you prefer PHP.')
        ->doesntExpectOutput('Your name is Taylor Otwell and you prefer Ruby.')
        ->assertExitCode(0);
}
```

如果你使用了 [Laravel Prompts](/php/docs/13.x/prompts) 提供的 `search` 或 `multisearch` 函数，可以使用 `expectsSearch` 断言来模拟用户的输入、搜索结果和选择：

```php tab=Pest
test('console command', function () {
    $this->artisan('example')
        ->expectsSearch('What is your name?', search: 'Tay', answers: [
            'Taylor Otwell',
            'Taylor Swift',
            'Darian Taylor'
        ], answer: 'Taylor Otwell')
        ->assertExitCode(0);
});
```

```php tab=PHPUnit
/**
 * Test a console command.
 */
public function test_console_command(): void
{
    $this->artisan('example')
        ->expectsSearch('What is your name?', search: 'Tay', answers: [
            'Taylor Otwell',
            'Taylor Swift',
            'Darian Taylor'
        ], answer: 'Taylor Otwell')
        ->assertExitCode(0);
}
```

你也可以使用 `doesntExpectOutput` 方法断言控制台命令不会生成任何输出：

```php tab=Pest
test('console command', function () {
    $this->artisan('example')
        ->doesntExpectOutput()
        ->assertExitCode(0);
});
```

```php tab=PHPUnit
/**
 * Test a console command.
 */
public function test_console_command(): void
{
    $this->artisan('example')
        ->doesntExpectOutput()
        ->assertExitCode(0);
}
```

`expectsOutputToContain` 和 `doesntExpectOutputToContain` 方法可用于对部分输出内容进行断言：

```php tab=Pest
test('console command', function () {
    $this->artisan('example')
        ->expectsOutputToContain('Taylor')
        ->assertExitCode(0);
});
```

```php tab=PHPUnit
/**
 * Test a console command.
 */
public function test_console_command(): void
{
    $this->artisan('example')
        ->expectsOutputToContain('Taylor')
        ->assertExitCode(0);
}
```

<a id="confirmation-expectations" name="confirmation-expectations"></a>
#### 确认提示预期

当编写需要以“yes”或“no”形式进行确认的命令时，你可以使用 `expectsConfirmation` 方法：

```php
$this->artisan('module:import')
    ->expectsConfirmation('Do you really wish to run this command?', 'no')
    ->assertExitCode(1);
```

<a id="table-expectations" name="table-expectations"></a>
#### 表格输出预期

如果你的命令使用 Artisan 的 `table` 方法展示表格信息，为整个表格编写输出预期会非常繁琐。相反，你可以使用 `expectsTable` 方法。该方法接收表格的表头作为第一个参数，表格数据作为第二个参数：

```php
$this->artisan('users:all')
    ->expectsTable([
        'ID',
        'Email',
    ], [
        [1, 'taylor@example.com'],
        [2, 'abigail@example.com'],
    ]);
```

<a id="console-events" name="console-events"></a>
## 控制台事件

默认情况下，在运行应用程序的测试时，不会分发 `Illuminate\Console\Events\CommandStarting` 和 `Illuminate\Console\Events\CommandFinished` 事件。不过，你可以通过向指定的测试类中添加 `Illuminate\Foundation\Testing\WithConsoleEvents` Trait 来为该测试类启用这些事件：

```php tab=Pest
<?php

use Illuminate\Foundation\Testing\WithConsoleEvents;

pest()->use(WithConsoleEvents::class);

// ...
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\WithConsoleEvents;
use Tests\TestCase;

class ConsoleEventTest extends TestCase
{
    use WithConsoleEvents;

    // ...
}
```
