# 进程

- [简介](#introduction)
- [调用进程](#invoking-processes)
    - [进程选项](#process-options)
    - [进程输出](#process-output)
    - [管道](#process-pipelines)
- [异步进程](#asynchronous-processes)
    - [进程 ID 与信号](#process-ids-and-signals)
    - [异步进程输出](#asynchronous-process-output)
    - [异步进程超时](#asynchronous-process-timeouts)
- [并发进程](#concurrent-processes)
    - [命名进程池中的进程](#naming-pool-processes)
    - [进程池进程 ID 与信号](#pool-process-ids-and-signals)
- [测试](#testing)
    - [模拟进程](#faking-processes)
    - [模拟特定进程](#faking-specific-processes)
    - [模拟进程序列](#faking-process-sequences)
    - [模拟异步进程生命周期](#faking-asynchronous-process-lifecycles)
    - [可用断言](#available-assertions)
    - [防止意外进程](#preventing-stray-processes)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 围绕 [Symfony Process 组件](https://symfony.com/doc/current/components/process.html) 提供了一个富有表现力的极简 API，使你可以方便地在 Laravel 应用中调用外部进程。Laravel 的进程功能专注于最常见的使用场景以及出色的开发者体验。

<a id="invoking-processes" name="invoking-processes"></a>
## 调用进程

要调用进程，可以使用 `Process` 门面提供的 `run` 和 `start` 方法。`run` 方法会调用进程并等待其执行完成，而 `start` 方法则用于异步执行进程。我们将在本文档中详细介绍这两种方式。首先，让我们看看如何调用一个基础的同步进程并检查其结果：

```php
use Illuminate\Support\Facades\Process;

$result = Process::run('ls -la');

return $result->output();
```

当然，`run` 方法返回的 `Illuminate\Contracts\Process\ProcessResult` 实例提供了多种实用的方法，可用于检查进程的执行结果：

```php
$result = Process::run('ls -la');

$result->command();
$result->successful();
$result->failed();
$result->output();
$result->errorOutput();
$result->exitCode();
```

<a id="throwing-exceptions" name="throwing-exceptions"></a>
#### 抛出异常

如果你拥有一个进程结果，并且希望在退出码大于零（即表示执行失败）时抛出 `Illuminate\Process\Exceptions\ProcessFailedException` 实例，可以使用 `throw` 和 `throwIf` 方法。如果进程没有失败，则会返回该 `ProcessResult` 实例：

```php
$result = Process::run('ls -la')->throw();

$result = Process::run('ls -la')->throwIf($condition);
```

<a id="process-options" name="process-options"></a>
### 进程选项

当然，在调用进程之前，你可能需要自定义进程的行为。幸运的是，Laravel 允许你调整各种进程特性，例如工作目录、超时时间和环境变量。

<a id="working-directory-path" name="working-directory-path"></a>
#### 工作目录路径

你可以使用 `path` 方法来指定进程的工作目录。如果未调用此方法，进程将继承当前正在执行的 PHP 脚本的工作目录：

```php
$result = Process::path(__DIR__)->run('ls -la');
```

<a id="input" name="input"></a>
#### 输入

你可以使用 `input` 方法通过进程的“标准输入”提供输入内容：

```php
$result = Process::input('Hello World')->run('cat');
```

<a id="timeouts" name="timeouts"></a>
#### 超时

默认情况下，进程执行超过 60 秒后将抛出 `Illuminate\Process\Exceptions\ProcessTimedOutException` 实例。不过，你可以通过 `timeout` 方法自定义此行为：

```php
$result = Process::timeout(120)->run('bash import.sh');
```

`timeout` 和 `idleTimeout` 方法也接受 `CarbonInterval` 实例：

```php
use function Illuminate\Support\minutes;

$result = Process::timeout(minutes(2))->run('bash import.sh');
```

或者，如果你想完全禁用进程超时，可以调用 `forever` 方法：

```php
$result = Process::forever()->run('bash import.sh');
```

`idleTimeout` 方法可用于指定进程在不返回任何输出的情况下可以运行的最大秒数：

```php
$result = Process::timeout(60)->idleTimeout(30)->run('bash import.sh');
```

<a id="environment-variables" name="environment-variables"></a>
#### 环境变量

可以通过 `env` 方法向进程提供环境变量。被调用的进程还将继承系统定义的所有环境变量：

```php
$result = Process::forever()
    ->env(['IMPORT_PATH' => __DIR__])
    ->run('bash import.sh');
```

如果你想从被调用的进程中移除某个继承的环境变量，可以将该环境变量的值设置为 `false`：

```php
$result = Process::forever()
    ->env(['LOAD_PATH' => false])
    ->run('bash import.sh');
```

<a id="tty-mode" name="tty-mode"></a>
#### TTY 模式

可以使用 `tty` 方法为进程启用 TTY 模式。TTY 模式会将进程的输入和输出连接到你程序的输入和输出，从而允许你的进程以子进程的形式打开 Vim 或 Nano 等编辑器：

```php
Process::forever()->tty()->run('vim');
```

> [!WARNING]
> Windows 不支持 TTY 模式。

<a id="process-output" name="process-output"></a>
### 进程输出

如前所述，可以使用进程结果上的 `output`（标准输出）和 `errorOutput`（标准错误输出）方法来访问进程输出：

```php
use Illuminate\Support\Facades\Process;

$result = Process::run('ls -la');

echo $result->output();
echo $result->errorOutput();
```

不过，也可以通过将一个闭包作为第二个参数传递给 `run` 方法来实时收集输出。该闭包将接收两个参数：输出的“类型”（`stdout` 或 `stderr`）以及输出字符串本身：

```php
$result = Process::run('ls -la', function (string $type, string $output) {
    echo $output;
});
```

Laravel 还提供了 `seeInOutput` 和 `seeInErrorOutput` 方法，为判断进程输出中是否包含给定字符串提供了便捷的方式：

```php
if (Process::run('ls -la')->seeInOutput('laravel')) {
    // ...
}
```

<a id="disabling-process-output" name="disabling-process-output"></a>
#### 禁用进程输出

如果你的进程产生了大量你不关心的输出，可以通过完全禁用输出捕获来节省内存。为此，可以在构建进程时调用 `quietly` 方法：

```php
use Illuminate\Support\Facades\Process;

$result = Process::quietly()->run('bash import.sh');
```

<a id="process-pipelines" name="process-pipelines"></a>
### 管道

有时你可能希望将一个进程的输出作为另一个进程的输入。这通常被称为将一个进程的输出“管道传输”到另一个进程。`Process` 门面提供的 `pipe` 方法可以轻松实现这一点。`pipe` 方法将同步执行管道中的进程，并返回管道中最后一个进程的进程结果：

```php
use Illuminate\Process\Pipe;
use Illuminate\Support\Facades\Process;

$result = Process::pipe(function (Pipe $pipe) {
    $pipe->command('cat example.txt');
    $pipe->command('grep -i "laravel"');
});

if ($result->successful()) {
    // ...
}
```

如果不需要自定义构成管道的各个进程，只需向 `pipe` 方法传递一个命令字符串数组即可：

```php
$result = Process::pipe([
    'cat example.txt',
    'grep -i "laravel"',
]);
```

通过将一个闭包作为第二个参数传递给 `pipe` 方法，可以实时收集进程输出。该闭包将接收两个参数：输出的“类型”（`stdout` 或 `stderr`）以及输出字符串本身：

```php
$result = Process::pipe(function (Pipe $pipe) {
    $pipe->command('cat example.txt');
    $pipe->command('grep -i "laravel"');
}, function (string $type, string $output) {
    echo $output;
});
```

Laravel 还允许你通过 `as` 方法为管道中的每个进程分配字符串键名。该键名也会传递给提供给 `pipe` 方法的输出闭包，使你能够判断输出属于哪个进程：

```php
$result = Process::pipe(function (Pipe $pipe) {
    $pipe->as('first')->command('cat example.txt');
    $pipe->as('second')->command('grep -i "laravel"');
}, function (string $type, string $output, string $key) {
    // ...
});
```

<a id="asynchronous-processes" name="asynchronous-processes"></a>
## 异步进程

虽然 `run` 方法是同步调用进程，但可以使用 `start` 方法异步调用进程。这使你的应用能够在进程在后台运行的同时继续执行其他任务。进程启动后，你可以利用 `running` 方法来判断进程是否仍在运行：

```php
$process = Process::timeout(120)->start('bash import.sh');

while ($process->running()) {
    // ...
}

$result = $process->wait();
```

你可能已经注意到，可以调用 `wait` 方法来等待进程执行完成并获取 `ProcessResult` 实例：

```php
$process = Process::timeout(120)->start('bash import.sh');

// ...

$result = $process->wait();
```

<a id="process-ids-and-signals" name="process-ids-and-signals"></a>
### 进程 ID 与信号

可以使用 `id` 方法获取操作系统为正在运行的进程分配的进程 ID：

```php
$process = Process::start('bash import.sh');

return $process->id();
```

你可以使用 `signal` 方法向正在运行的进程发送“信号”。预定义信号常量的列表可以在 [PHP 文档](https://www.php.net/manual/en/pcntl.constants.php) 中找到：

```php
$process->signal(SIGUSR2);
```

<a id="asynchronous-process-output" name="asynchronous-process-output"></a>
### 异步进程输出

当异步进程正在运行时，你可以使用 `output` 和 `errorOutput` 方法访问其当前的全部输出；此外，你也可以利用 `latestOutput` 和 `latestErrorOutput` 来访问自上次获取输出以来进程新产生的输出：

```php
$process = Process::timeout(120)->start('bash import.sh');

while ($process->running()) {
    echo $process->latestOutput();
    echo $process->latestErrorOutput();

    sleep(1);
}
```

与 `run` 方法类似，也可以通过将一个闭包作为第二个参数传递给 `start` 方法，从异步进程中实时收集输出。该闭包将接收两个参数：输出的“类型”（`stdout` 或 `stderr`）以及输出字符串本身：

```php
$process = Process::start('bash import.sh', function (string $type, string $output) {
    echo $output;
});

$result = $process->wait();
```

除了等待进程执行结束外，你还可以使用 `waitUntil` 方法根据进程的输出停止等待。当传递给 `waitUntil` 方法的闭包返回 `true` 时，Laravel 将停止等待该进程完成：

```php
$process = Process::start('bash import.sh');

$process->waitUntil(function (string $type, string $output) {
    return $output === 'Ready...';
});
```

<a id="asynchronous-process-timeouts" name="asynchronous-process-timeouts"></a>
### 异步进程超时

当异步进程正在运行时，你可以使用 `ensureNotTimedOut` 方法验证该进程尚未超时。如果进程已超时，此方法将抛出一个 [超时异常](#timeouts)：

```php
$process = Process::timeout(120)->start('bash import.sh');

while ($process->running()) {
    $process->ensureNotTimedOut();

    // ...

    sleep(1);
}
```

<a id="concurrent-processes" name="concurrent-processes"></a>
## 并发进程

Laravel 还能让你轻松管理一个并发异步进程池，从而方便地同时执行多个任务。要开始使用，请调用 `pool` 方法，它接受一个接收 `Illuminate\Process\Pool` 实例的闭包。

在此闭包中，你可以定义属于该进程池的进程。通过 `start` 方法启动进程池后，可以通过 `running` 方法访问正在运行的进程 [集合](/php/docs/13.x/collections)：

```php
use Illuminate\Process\Pool;
use Illuminate\Support\Facades\Process;

$pool = Process::pool(function (Pool $pool) {
    $pool->path(__DIR__)->command('bash import-1.sh');
    $pool->path(__DIR__)->command('bash import-2.sh');
    $pool->path(__DIR__)->command('bash import-3.sh');
})->start(function (string $type, string $output, int $key) {
    // ...
});

while ($pool->running()->isNotEmpty()) {
    // ...
}

$results = $pool->wait();
```

正如你所看到的，你可以通过 `wait` 方法等待进程池中的所有进程执行完成并解析它们的结果。`wait` 方法返回一个支持数组访问的对象，使你能够按键名访问进程池中每个进程的 `ProcessResult` 实例：

```php
$results = $pool->wait();

echo $results[0]->output();
```

或者，为了方便起见，可以使用 `concurrently` 方法启动异步进程池并立即等待其结果。结合 PHP 的数组解构能力，这可以提供极具表现力的语法：

```php
[$first, $second, $third] = Process::concurrently(function (Pool $pool) {
    $pool->path(__DIR__)->command('ls -la');
    $pool->path(app_path())->command('ls -la');
    $pool->path(storage_path())->command('ls -la');
});

echo $first->output();
```

<a id="naming-pool-processes" name="naming-pool-processes"></a>
### 命名进程池中的进程

通过数字键访问进程池结果不够直观；因此，Laravel 允许你通过 `as` 方法为进程池中的每个进程分配字符串键名。该键名也会传递给提供给 `start` 方法的闭包，使你能够判断输出属于哪个进程：

```php
$pool = Process::pool(function (Pool $pool) {
    $pool->as('first')->command('bash import-1.sh');
    $pool->as('second')->command('bash import-2.sh');
    $pool->as('third')->command('bash import-3.sh');
})->start(function (string $type, string $output, string $key) {
    // ...
});

$results = $pool->wait();

return $results['first']->output();
```

<a id="pool-process-ids-and-signals" name="pool-process-ids-and-signals"></a>
### 进程池进程 ID 与信号

由于进程池的 `running` 方法提供了池中所有已调用进程的集合，你可以轻松访问底层的进程池进程 ID：

```php
$processIds = $pool->running()->map->id();
```

而且，为了方便起见，你可以在进程池上调用 `signal` 方法，向池中的每个进程发送信号：

```php
$pool->signal(SIGUSR2);
```
<a id="testing" name="testing"></a>
## 测试

许多 Laravel 服务都提供了帮助你轻松且富有表现力地编写测试的功能，Laravel 的进程服务也不例外。`Process` 门面的 `fake` 方法允许你指示 Laravel 在调用进程时返回存根 / 虚拟结果。

<a id="faking-processes" name="faking-processes"></a>
### 模拟进程

为了探索 Laravel 模拟进程的能力，让我们假设有一个调用进程的路由：

```php
use Illuminate\Support\Facades\Process;
use Illuminate\Support\Facades\Route;

Route::get('/import', function () {
    Process::run('bash import.sh');

    return 'Import complete!';
});
```

在测试该路由时，我们可以通过不带参数地调用 `Process` 门面上的 `fake` 方法，指示 Laravel 为每个被调用的进程返回一个模拟的成功进程结果。此外，我们甚至可以[断言](#available-assertions)给定的进程是否已“运行”：

```php tab=Pest
<?php

use Illuminate\Contracts\Process\ProcessResult;
use Illuminate\Process\PendingProcess;
use Illuminate\Support\Facades\Process;

test('process is invoked', function () {
    Process::fake();

    $response = $this->get('/import');

    // Simple process assertion...
    Process::assertRan('bash import.sh');

    // Or, inspecting the process configuration...
    Process::assertRan(function (PendingProcess $process, ProcessResult $result) {
        return $process->command === 'bash import.sh' &&
               $process->timeout === 60;
    });
});
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Contracts\Process\ProcessResult;
use Illuminate\Process\PendingProcess;
use Illuminate\Support\Facades\Process;
use Tests\TestCase;

class ExampleTest extends TestCase
{
    public function test_process_is_invoked(): void
    {
        Process::fake();

        $response = $this->get('/import');

        // Simple process assertion...
        Process::assertRan('bash import.sh');

        // Or, inspecting the process configuration...
        Process::assertRan(function (PendingProcess $process, ProcessResult $result) {
            return $process->command === 'bash import.sh' &&
                   $process->timeout === 60;
        });
    }
}
```

如前所述，调用 `Process` 门面上的 `fake` 方法将指示 Laravel 始终返回一个没有输出的成功进程结果。不过，你可以使用 `Process` 门面的 `result` 方法轻松地为模拟进程指定输出和退出码：

```php
Process::fake([
    '*' => Process::result(
        output: 'Test output',
        errorOutput: 'Test error output',
        exitCode: 1,
    ),
]);
```

<a id="faking-specific-processes" name="faking-specific-processes"></a>
### 模拟特定进程

正如你在前面的示例中所注意到的，`Process` 门面允许你通过向 `fake` 方法传递一个数组来为每个进程指定不同的模拟结果。

数组的键应表示你希望模拟的命令模式及其关联的结果。可以使用 `*` 字符作为通配符。任何未被模拟的进程命令都将被实际调用。你可以使用 `Process` 门面的 `result` 方法为这些命令构建存根 / 模拟结果：

```php
Process::fake([
    'cat *' => Process::result(
        output: 'Test "cat" output',
    ),
    'ls *' => Process::result(
        output: 'Test "ls" output',
    ),
]);
```

如果你不需要自定义模拟进程的退出码或错误输出，你会发现直接将模拟进程结果指定为简单的字符串更加方便：

```php
Process::fake([
    'cat *' => 'Test "cat" output',
    'ls *' => 'Test "ls" output',
]);
```

<a id="faking-process-sequences" name="faking-process-sequences"></a>
### 模拟进程序列

如果你正在测试的代码使用相同的命令调用了多个进程，你可能希望为每次进程调用分配不同的模拟进程结果。你可以通过 `Process` 门面的 `sequence` 方法来实现这一点：

```php
Process::fake([
    'ls *' => Process::sequence()
        ->push(Process::result('First invocation'))
        ->push(Process::result('Second invocation')),
]);
```

<a id="faking-asynchronous-process-lifecycles" name="faking-asynchronous-process-lifecycles"></a>
### 模拟异步进程生命周期

到目前为止，我们主要讨论了模拟使用 `run` 方法同步调用的进程。然而，如果你试图测试与通过 `start` 调用的异步进程进行交互的代码，你可能需要一种更精细的方法来描述你的模拟进程。

例如，让我们假设以下与异步进程交互的路由：

```php
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Route;

Route::get('/import', function () {
    $process = Process::start('bash import.sh');

    while ($process->running()) {
        Log::info($process->latestOutput());
        Log::info($process->latestErrorOutput());
    }

    return 'Done';
});
```

为了正确模拟此进程，我们需要能够描述 `running` 方法应返回 `true` 的次数。此外，我们可能还希望指定按顺序返回的多行输出。为此，我们可以使用 `Process` 门面的 `describe` 方法：

```php
Process::fake([
    'bash import.sh' => Process::describe()
        ->output('First line of standard output')
        ->errorOutput('First line of error output')
        ->output('Second line of standard output')
        ->exitCode(0)
        ->iterations(3),
]);
```

让我们深入了解一下上面的示例。使用 `output` 和 `errorOutput` 方法，我们可以指定将按顺序返回的多行输出。`exitCode` 方法可用于指定模拟进程的最终退出码。最后，`iterations` 方法可用于指定 `running` 方法应返回 `true` 的次数。

<a id="available-assertions" name="available-assertions"></a>
### 可用断言

如[前文所述](#faking-processes)，Laravel 为你的功能测试提供了多种进程断言。我们将在下面逐一讨论这些断言。

<a id="assert-process-ran" name="assert-process-ran"></a>
#### assertRan

断言给定的进程已被调用：

```php
use Illuminate\Support\Facades\Process;

Process::assertRan('ls -la');
```

当进程是使用参数数组调用时，你可以将相同的数组传递给该断言：

```php
Process::assertRan(['php', 'artisan', 'migrate']);
```

`assertRanTimes` 和 `assertDidntRun` 方法也接受数组形式的命令。

`assertRan` 方法还接受一个闭包，该闭包将接收一个进程实例和一个进程结果，从而允许你检查进程的配置选项。如果此闭包返回 `true`，则断言将“通过”：

```php
Process::assertRan(fn ($process, $result) =>
    $process->command === 'ls -la' &&
    $process->path === __DIR__ &&
    $process->timeout === 60
);
```

传递给 `assertRan` 闭包的 `$process` 是 `Illuminate\Process\PendingProcess` 的实例，而 `$result` 是 `Illuminate\Contracts\Process\ProcessResult` 的实例。

<a id="assert-process-didnt-run" name="assert-process-didnt-run"></a>
#### assertDidntRun

断言给定的进程未被调用：

```php
use Illuminate\Support\Facades\Process;

Process::assertDidntRun('ls -la');
```

与 `assertRan` 方法一样，`assertDidntRun` 方法也接受一个闭包，该闭包将接收一个进程实例和一个进程结果，从而允许你检查进程的配置选项。如果此闭包返回 `true`，则断言将“失败”：

```php
Process::assertDidntRun(fn (PendingProcess $process, ProcessResult $result) =>
    $process->command === 'ls -la'
);
```

<a id="assert-process-ran-times" name="assert-process-ran-times"></a>
#### assertRanTimes

断言给定的进程被调用了指定的次数：

```php
use Illuminate\Support\Facades\Process;

Process::assertRanTimes('ls -la', times: 3);
```

`assertRanTimes` 方法也接受一个闭包，该闭包将接收 `PendingProcess` 和 `ProcessResult` 实例，从而允许你检查进程的配置选项。如果此闭包返回 `true` 且进程被调用了指定的次数，则断言将“通过”：

```php
Process::assertRanTimes(function (PendingProcess $process, ProcessResult $result) {
    return $process->command === 'ls -la';
}, times: 3);
```

<a id="assert-processes-ran-in-order" name="assert-processes-ran-in-order"></a>
#### assertRanInOrder

断言进程是按给定顺序调用的：

```php
Process::assertRanInOrder([
    'git fetch',
    'composer install',
]);
```

与其他进程断言一样，`assertRanInOrder` 方法接受命令字符串、命令参数数组或闭包。

<a id="preventing-stray-processes" name="preventing-stray-processes"></a>
### 防止意外进程

如果你想确保在单个测试或整个测试套件中调用的所有进程都已被模拟，可以调用 `preventStrayProcesses` 方法。调用此方法后，任何没有对应模拟结果的进程都将抛出异常，而不是启动实际的进程：

```php
use Illuminate\Support\Facades\Process;

Process::preventStrayProcesses();

Process::fake([
    'ls *' => 'Test output...',
]);

// Fake response is returned...
Process::run('ls -la');

// An exception is thrown...
Process::run('bash import.sh');
```
