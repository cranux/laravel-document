# Laravel Pint

- [简介](#introduction)
- [安装](#installation)
- [运行 Pint](#running-pint)
- [配置 Pint](#configuring-pint)
    - [预设](#presets)
    - [规则](#rules)
    - [排除文件 / 文件夹](#excluding-files-or-folders)
- [持续集成](#continuous-integration)
    - [GitHub Actions](#running-tests-on-github-actions)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Pint](https://github.com/laravel/pint) 是一款面向极简主义者的、具有明确规范偏好的 PHP 代码风格修复工具。Pint 基于 [PHP CS Fixer](https://github.com/FriendsOfPHP/PHP-CS-Fixer) 构建，能够让你轻松地保持代码风格的整洁与一致。

所有新建的 Laravel 应用都会自动安装 Pint，因此你可以立即开始使用。默认情况下，Pint 不需要任何配置，它会遵循 Laravel 推荐的代码风格来修复你代码中的风格问题。

<a id="installation" name="installation"></a>
## 安装

最新版本的 Laravel 框架已内置 Pint，因此通常无需额外安装。不过，对于较旧的应用，你可以通过 Composer 安装 Laravel Pint：

```shell
composer require laravel/pint --dev
```

<a id="running-pint" name="running-pint"></a>
## 运行 Pint

你可以通过调用项目 `vendor/bin` 目录下的 `pint` 可执行文件，指示 Pint 修复代码风格问题：

```shell
./vendor/bin/pint
```

如果你希望 Pint 以并行模式（实验性功能）运行以提升性能，可以使用 `--parallel` 选项：

```shell
./vendor/bin/pint --parallel
```

并行模式还允许你通过 `--max-processes` 选项指定运行的最大进程数。如果未提供该选项，Pint 将使用机器上所有可用的 CPU 核心：

```shell
./vendor/bin/pint --parallel --max-processes=4
```

你也可以针对特定的文件或目录运行 Pint：

```shell
./vendor/bin/pint app/Models

./vendor/bin/pint app/Models/User.php
```

默认情况下，Pint 不会格式化 Blade 模板。如果你也希望格式化 `.blade.php` 文件，可以使用 `--blade` 选项，该选项会在不修改 `pint.json` 文件的情况下，为本次运行启用 [`Pint/laravel_blade`](#laravel-blade) 规则：

```shell
./vendor/bin/pint --blade
```

Pint 会完整列出所有已更新的文件。在调用 Pint 时提供 `-v` 选项，可以查看有关 Pint 所做更改的更多详细信息：

```shell
./vendor/bin/pint -v
```

如果你只希望 Pint 检查代码中的风格错误而不实际修改文件，可以使用 `--test` 选项。如果发现任何代码风格错误，Pint 将返回非零退出码：

```shell
./vendor/bin/pint --test
```

如果你希望 Pint 仅修改根据 Git 记录与指定分支存在差异的文件，可以使用 `--diff=[branch]` 选项。在你的 CI 环境（如 GitHub Actions）中使用该选项非常有效，只需检查新增或修改的文件即可节省时间：

```shell
./vendor/bin/pint --diff=main
```

如果你希望 Pint 仅修改根据 Git 记录存在未提交更改的文件，可以使用 `--dirty` 选项：

```shell
./vendor/bin/pint --dirty
```

如果你希望 Pint 修复所有存在代码风格错误的文件，同时在修复了任何错误时以非零退出码退出，可以使用 `--repair` 选项：

```shell
./vendor/bin/pint --repair
```

<a id="configuring-pint" name="configuring-pint"></a>
## 配置 Pint

如前所述，Pint 不需要任何配置。不过，如果你想自定义预设、规则或需要检查的文件夹，可以在项目根目录中创建一个 `pint.json` 文件：

```json
{
    "preset": "laravel"
}
```

此外，如果你想使用特定目录中的 `pint.json`，可以在调用 Pint 时提供 `--config` 选项：

```shell
./vendor/bin/pint --config vendor/my-company/coding-style/pint.json
```

<a id="presets" name="presets"></a>
### 预设

预设定义了一组可用于修复代码风格问题的规则。默认情况下，Pint 使用 `laravel` 预设，该预设遵循 Laravel 推荐的编码风格来修复问题。不过，你可以通过向 Pint 提供 `--preset` 选项来指定不同的预设：

```shell
./vendor/bin/pint --preset psr12
```

如果你愿意，也可以在项目的 `pint.json` 文件中设置预设：

```json
{
    "preset": "psr12"
}
```

Pint 当前支持的预设有：`laravel`、`per`、`psr12`、`symfony` 和 `empty`。

<a id="rules" name="rules"></a>
### 规则

规则是 Pint 用于修复代码风格问题的风格指南。如上所述，预设是预定义的规则组，对大多数 PHP 项目来说已经非常合适，因此你通常无需关心其中包含的单个规则。

不过，如果你愿意，可以在 `pint.json` 文件中启用或禁用特定规则，或者使用 `empty` 预设并从头开始定义规则：

```json
{
    "preset": "laravel",
    "rules": {
        "simplified_null_return": true,
        "array_indentation": false,
        "new_with_parentheses": {
            "anonymous_class": true,
            "named_class": true
        }
    }
}
```

Pint 基于 [PHP CS Fixer](https://github.com/FriendsOfPHP/PHP-CS-Fixer) 构建。因此，你可以使用其任意规则来修复项目中的代码风格问题：[PHP CS Fixer Configurator](https://mlocati.github.io/php-cs-fixer-configurator)。

<a id="custom-rules" name="custom-rules"></a>
#### 自定义规则

除了 PHP CS Fixer 规则外，Pint 还提供了以 `Pint/` 为前缀的自定义规则。这些规则默认未启用，但你可以在 `pint.json` 文件中启用它们。

<a id="laravel-blade" name="laravel-blade"></a>
##### `Pint/laravel_blade`

此规则用于格式化你的 Blade 模板，为 `.blade.php` 文件应用一致的缩进、空格和属性格式。默认情况下，Pint 不会格式化 Blade 文件，因此你必须在 `pint.json` 文件中启用此规则以选择开启：

```json
{
    "preset": "laravel",
    "rules": {
        "Pint/laravel_blade": true
    }
}
```

启用后，Pint 每次运行时除了处理 PHP 文件外，还会格式化你的 Blade 模板：

```shell
./vendor/bin/pint
```

或者，如果你希望在不修改 `pint.json` 文件的情况下仅为单次运行启用此规则，可以使用 `--blade` 选项：

```shell
./vendor/bin/pint --blade
```

该规则底层使用 [Prettier](https://prettier.io) 以及 `prettier-plugin-blade` 和 `prettier-plugin-tailwindcss` 插件，因此你的机器上必须安装 [Node.js](https://nodejs.org)。首次在启用此规则的情况下运行 Pint 时，Pint 会检测任何缺失的 Prettier 依赖项并提示你进行安装。

> [!NOTE]
> 此规则会自动跳过通常依赖自身格式化的文件，例如 [Laravel Boost](https://github.com/laravel/boost) 指南文件，以及位于 `resources/views/emails` 和 `resources/views/mail` 目录中的邮件视图。

<a id="phpdoc-type-annotations-only" name="phpdoc-type-annotations-only"></a>
##### `Pint/phpdoc_type_annotations_only`

此规则会移除代码中的所有注释和文档块描述文本，仅保留包含 `@` 注解（如 `@param`、`@return`、`@var`、`@phpstan-type` 等）的行：

```php
/**
 * Get the posts for the user. [tl! remove]
 * [tl! remove]
 * @return HasMany<Post, $this>
 */
public function posts(): HasMany
```

没有 `@` 注解的单行注释和块注释将被完全移除。如果你希望保留某条特定注释，可以在其前面加上 `@note`、`@warning` 或 `@todo`：

```php
// @note This comment will be preserved.
```

要启用此规则，请将其添加到你的 `pint.json` 文件中：

```json
{
    "preset": "laravel",
    "rules": {
        "Pint/phpdoc_type_annotations_only": true
    }
}
```

> [!NOTE]
> 此规则会自动跳过 `config` 目录中的文件，因为配置文件通常依赖注释作为文档说明。

<a id="excluding-files-or-folders" name="excluding-files-or-folders"></a>
### 排除文件 / 文件夹

默认情况下，Pint 会检查项目中除 `vendor` 目录之外的所有 `.php` 文件。如果你想排除更多文件夹，可以使用 `exclude` 配置选项：

```json
{
    "exclude": [
        "my-specific/folder"
    ]
}
```

如果你想排除所有包含特定名称模式的文件，可以使用 `notName` 配置选项：

```json
{
    "notName": [
        "*-my-file.php"
    ]
}
```

如果你想通过提供文件的精确路径来排除某个文件，可以使用 `notPath` 配置选项：

```json
{
    "notPath": [
        "path/to/excluded-file.php"
    ]
}
```

<a id="continuous-integration" name="continuous-integration"></a>
## 持续集成

<a id="running-tests-on-github-actions" name="running-tests-on-github-actions"></a>
### GitHub Actions

要使用 Laravel Pint 自动对项目进行代码风格检查，你可以配置 [GitHub Actions](https://github.com/features/actions)，使其在每次向 GitHub 推送新代码时运行 Pint。首先，请确保在 GitHub 的 **Settings > Actions > General > Workflow permissions** 中为工作流授予 "Read and write permissions"（读写权限）。然后，创建一个 `.github/workflows/lint.yml` 文件，内容如下：

```yaml
name: Fix Code Style

on: [push]

jobs:
  lint:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: true
      matrix:
        php: [8.4]

    steps:
      - name: Checkout code
        uses: actions/checkout@v5

      - name: Setup PHP
        uses: shivammathur/setup-php@v2
        with:
          php-version: ${{ matrix.php }}
          tools: pint

      - name: Run Pint
        run: pint

      - name: Commit linted files
        uses: stefanzweifel/git-auto-commit-action@v6
```
