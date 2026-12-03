# Laravel Envoy

- [简介](#introduction)
- [安装](#installation)
- [编写任务](#writing-tasks)
    - [定义任务](#defining-tasks)
    - [多服务器](#multiple-servers)
    - [前置设置](#setup)
    - [变量](#variables)
    - [任务故事](#stories)
    - [钩子](#completion-hooks)
- [运行任务](#running-tasks)
    - [确认任务执行](#confirming-task-execution)
- [通知](#notifications)
    - [Slack](#slack)
    - [Discord](#discord)
    - [Telegram](#telegram)
    - [Microsoft Teams](#microsoft-teams)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Envoy](https://github.com/laravel/envoy) 是一个用于在远程服务器上执行常见任务的工具。借助 [Blade](/php/docs/13.x/blade) 风格的语法，你可以轻松配置部署、Artisan 命令等任务。目前，Envoy 仅支持 Mac 和 Linux 操作系统。不过，可以通过 [WSL2](https://docs.microsoft.com/en-us/windows/wsl/install-win10) 在 Windows 上获得支持。

<a id="installation" name="installation"></a>
## 安装

首先，使用 Composer 包管理器将 Envoy 安装到你的项目中：

```shell
composer require laravel/envoy --dev
```

安装 Envoy 后，Envoy 可执行文件将位于应用的 `vendor/bin` 目录中：

```shell
php vendor/bin/envoy
```

<a id="writing-tasks" name="writing-tasks"></a>
## 编写任务

<a id="defining-tasks" name="defining-tasks"></a>
### 定义任务

任务是 Envoy 的基本构建单元。任务定义了在调用该任务时应在远程服务器上执行的 shell 命令。例如，你可以定义一个任务，在应用的所有队列工作进程服务器上执行 `php artisan queue:restart` 命令。

所有的 Envoy 任务都应定义在应用根目录下的 `Envoy.blade.php` 文件中。下面是一个帮助你入门的示例：

```blade
@servers(['web' => ['user@192.168.1.1'], 'workers' => ['user@192.168.1.2']])

@task('restart-queues', ['on' => 'workers'])
    cd /home/user/example.com
    php artisan queue:restart
@endtask
```

如你所见，文件顶部定义了一个 `@servers` 数组，使你可以通过任务声明中的 `on` 选项引用这些服务器。`@servers` 声明应始终放在单行中。在 `@task` 声明内，你应该放置调用该任务时要在服务器上执行的 shell 命令。

<a id="local-tasks" name="local-tasks"></a>
#### 本地任务

你可以通过将服务器的 IP 地址指定为 `127.0.0.1`，来强制脚本在本地计算机上运行：

```blade
@servers(['localhost' => '127.0.0.1'])
```

<a id="importing-envoy-tasks" name="importing-envoy-tasks"></a>
#### 导入 Envoy 任务

使用 `@import` 指令，你可以导入其他 Envoy 文件，从而将其中的任务故事和任务添加到你的文件中。导入这些文件后，你就可以像在自己的 Envoy 文件中定义一样执行它们包含的任务：

```blade
@import('vendor/package/Envoy.blade.php')
```

<a id="multiple-servers" name="multiple-servers"></a>
### 多服务器

Envoy 允许你轻松地在多台服务器上运行同一任务。首先，在你的 `@servers` 声明中添加其他服务器。每台服务器都应分配一个唯一的名称。定义好其他服务器后，你就可以在任务的 `on` 数组中列出每一台服务器：

```blade
@servers(['web-1' => '192.168.1.1', 'web-2' => '192.168.1.2'])

@task('deploy', ['on' => ['web-1', 'web-2']])
    cd /home/user/example.com
    git pull origin {{ $branch }}
    php artisan migrate --force
@endtask
```

<a id="parallel-execution" name="parallel-execution"></a>
#### 并行执行

默认情况下，任务会在每台服务器上串行执行。换句话说，任务会在第一台服务器上运行完成后，再继续在第二台服务器上执行。如果你希望在多台服务器上并行运行某个任务，可以在任务声明中添加 `parallel` 选项：

```blade
@servers(['web-1' => '192.168.1.1', 'web-2' => '192.168.1.2'])

@task('deploy', ['on' => ['web-1', 'web-2'], 'parallel' => true])
    cd /home/user/example.com
    git pull origin {{ $branch }}
    php artisan migrate --force
@endtask
```

<a id="setup" name="setup"></a>
### 前置设置

有时，你需要在运行 Envoy 任务之前执行任意 PHP 代码。你可以使用 `@setup` 指令来定义一段应在任务之前执行的 PHP 代码块：

```blade
@setup
    $now = new DateTime;
@endsetup
```

如果你需要在任务执行之前引入其他 PHP 文件，可以在 `Envoy.blade.php` 文件顶部使用 `@include` 指令：

```blade
@include('vendor/autoload.php')

@task('restart-queues')
    # ...
@endtask
```

<a id="variables" name="variables"></a>
### 变量

如有需要，你可以在调用 Envoy 时通过在命令行中指定参数，向 Envoy 任务传递参数：

```shell
php vendor/bin/envoy run deploy --branch=master
```

你可以在任务中使用 Blade 的“输出”语法来访问这些选项。你也可以在任务中定义 Blade `if` 语句和循环。例如，让我们在执行 `git pull` 命令前先检查 `$branch` 变量是否存在：

```blade
@servers(['web' => ['user@192.168.1.1']])

@task('deploy', ['on' => 'web'])
    cd /home/user/example.com

    @if ($branch)
        git pull origin {{ $branch }}
    @endif

    php artisan migrate --force
@endtask
```

<a id="stories" name="stories"></a>
### 任务故事

任务故事（Stories）可以将一组任务归并到一个简单方便的名称下。例如，一个 `deploy` 任务故事可以通过在其定义中列出任务名称来运行 `update-code` 和 `install-dependencies` 任务：

```blade
@servers(['web' => ['user@192.168.1.1']])

@story('deploy')
    update-code
    install-dependencies
@endstory

@task('update-code')
    cd /home/user/example.com
    git pull origin master
@endtask

@task('install-dependencies')
    cd /home/user/example.com
    composer install
@endtask
```

编写好任务故事后，你可以像调用普通任务一样调用它：

```shell
php vendor/bin/envoy run deploy
```

<a id="completion-hooks" name="completion-hooks"></a>
### 钩子

当任务和任务故事运行时，会执行一系列钩子。Envoy 支持的钩子类型包括 `@before`、`@after`、`@error`、`@success` 和 `@finished`。这些钩子中的所有代码都会作为 PHP 进行解析并在本地执行，而不会在你的任务所交互的远程服务器上执行。

你可以根据需要定义任意数量的这些钩子。它们将按照在 Envoy 脚本中出现的顺序依次执行。

<a id="hook-before" name="hook-before"></a>
#### `@before`

在每次任务执行之前，Envoy 脚本中注册的所有 `@before` 钩子都会执行。`@before` 钩子会接收即将执行的任务名称：

```blade
@before
    if ($task === 'deploy') {
        // ...
    }
@endbefore
```

<a id="completion-after" name="completion-after"></a>
#### `@after`

在每次任务执行之后，Envoy 脚本中注册的所有 `@after` 钩子都会执行。`@after` 钩子会接收已执行的任务名称：

```blade
@after
    if ($task === 'deploy') {
        // ...
    }
@endafter
```

<a id="completion-error" name="completion-error"></a>
#### `@error`

在每次任务失败（以大于 `0` 的状态码退出）之后，Envoy 脚本中注册的所有 `@error` 钩子都会执行。`@error` 钩子会接收已执行的任务名称：

```blade
@error
    if ($task === 'deploy') {
        // ...
    }
@enderror
```

<a id="completion-success" name="completion-success"></a>
#### `@success`

如果所有任务都无错误地执行完成，Envoy 脚本中注册的所有 `@success` 钩子都会执行：

```blade
@success
    // ...
@endsuccess
```

<a id="completion-finished" name="completion-finished"></a>
#### `@finished`

在所有任务执行完毕后（无论退出状态如何），所有 `@finished` 钩子都会执行。`@finished` 钩子会接收已完成任务的状态码，该状态码可能是 `null` 或大于等于 `0` 的 `integer`：

```blade
@finished
    if ($exitCode > 0) {
        // There were errors in one of the tasks...
    }
@endfinished
```

<a id="running-tasks" name="running-tasks"></a>
## 运行任务

要运行在应用 `Envoy.blade.php` 文件中定义的任务或任务故事，请执行 Envoy 的 `run` 命令，并传入要执行的任务或任务故事名称。Envoy 将执行该任务，并在任务运行期间显示来自远程服务器的输出：

```shell
php vendor/bin/envoy run deploy
```

<a id="confirming-task-execution" name="confirming-task-execution"></a>
### 确认任务执行

如果你希望在服务器上运行特定任务前收到确认提示，应在任务声明中添加 `confirm` 指令。此选项对于破坏性操作尤为有用：

```blade
@task('deploy', ['on' => 'web', 'confirm' => true])
    cd /home/user/example.com
    git pull origin {{ $branch }}
    php artisan migrate
@endtask
```

<a id="notifications" name="notifications"></a>
## 通知

<a id="slack" name="slack"></a>
### Slack

Envoy 支持在每个任务执行后向 [Slack](https://slack.com) 发送通知。`@slack` 指令接受一个 Slack hook URL 以及一个频道或用户名。你可以通过在 Slack 控制面板中创建一个“Incoming WebHooks”集成来获取你的 webhook URL。

你应将完整的 webhook URL 作为传递给 `@slack` 指令的第一个参数。传递给 `@slack` 指令的第二个参数应为频道名称（`#channel`）或用户名（`@user`）：

```blade
@finished
    @slack('webhook-url', '#bots')
@endfinished
```

默认情况下，Envoy 通知会向通知频道发送一条描述已执行任务的消息。不过，你可以通过向 `@slack` 指令传递第三个参数，用自己的自定义消息覆盖该默认消息：

```blade
@finished
    @slack('webhook-url', '#bots', 'Hello, Slack.')
@endfinished
```

<a id="discord" name="discord"></a>
### Discord

Envoy 也支持在每个任务执行后向 [Discord](https://discord.com) 发送通知。`@discord` 指令接受一个 Discord hook URL 和一条消息。你可以通过在服务器设置中创建一个“Webhook”并选择该 webhook 应发布到的频道来获取你的 webhook URL。你应将完整的 Webhook URL 传入 `@discord` 指令：

```blade
@finished
    @discord('discord-webhook-url')
@endfinished
```

<a id="telegram" name="telegram"></a>
### Telegram

Envoy 也支持在每个任务执行后向 [Telegram](https://telegram.org) 发送通知。`@telegram` 指令接受一个 Telegram Bot ID 和一个 Chat ID。你可以通过使用 [BotFather](https://t.me/botfather) 创建一个新机器人来获取你的 Bot ID。你可以使用 [@username_to_id_bot](https://t.me/username_to_id_bot) 获取有效的 Chat ID。你应将完整的 Bot ID 和 Chat ID 传入 `@telegram` 指令：

```blade
@finished
    @telegram('bot-id','chat-id')
@endfinished
```

<a id="microsoft-teams" name="microsoft-teams"></a>
### Microsoft Teams

Envoy 也支持在每个任务执行后向 [Microsoft Teams](https://www.microsoft.com/en-us/microsoft-teams) 发送通知。`@microsoftTeams` 指令接受一个 Teams Webhook（必填）、一条消息、主题颜色（success、info、warning、error）以及一个选项数组。你可以通过创建一个新的 [传入 Webhook](https://docs.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook) 来获取你的 Teams Webhook。Teams API 还提供了许多其他属性用来自定义你的消息框，例如 title、summary 和 sections。你可以在 [Microsoft Teams 文档](https://docs.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/connectors-using?tabs=cURL#example-of-connector-message) 中找到更多信息。你应将完整的 Webhook URL 传入 `@microsoftTeams` 指令：

```blade
@finished
    @microsoftTeams('webhook-url')
@endfinished
```
