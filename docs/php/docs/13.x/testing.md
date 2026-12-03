# 测试：快速入门

- [简介](#introduction)
- [环境](#environment)
- [创建测试](#creating-tests)
- [运行测试](#running-tests)
    - [并行运行测试](#running-tests-in-parallel)
    - [报告测试覆盖率](#reporting-test-coverage)
    - [分析测试性能](#profiling-tests)
- [配置缓存](#configuration-caching)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 在设计之初就充分考虑了测试需求。事实上，Laravel 开箱即内置了对 [Pest](https://pestphp.com) 和 [PHPUnit](https://phpunit.de) 测试的支持，并且已经为你的应用配置好了 `phpunit.xml` 文件。框架还附带了便捷的辅助方法，使你能够以极具表现力的方式测试你的应用。

默认情况下，应用的 `tests` 目录包含两个子目录：`Feature` 和 `Unit`。单元测试专注于代码中非常小且相互隔离的部分。事实上，大多数单元测试可能只针对单个方法。位于 `Unit` 测试目录中的测试不会启动你的 Laravel 应用，因此无法访问应用的数据库或其他框架服务。

功能测试可以测试较大范围的代码，包括多个对象之间的交互，甚至是对 JSON 端点的完整 HTTP 请求。**通常来说，你的大部分测试都应该是功能测试。这类测试最能让你确信整个系统正在按预期运行。**

`Feature` 和 `Unit` 测试目录中都提供了一个 `ExampleTest.php` 文件。安装新的 Laravel 应用后，只需执行 `vendor/bin/pest`、`vendor/bin/phpunit` 或 `php artisan test` 命令即可运行你的测试。

<a id="environment" name="environment"></a>
## 环境

由于 `phpunit.xml` 文件中定义了环境变量，运行测试时 Laravel 会自动将[配置环境](/php/docs/13.x/configuration#environment-configuration)设置为 `testing`。Laravel 还会自动将 Session 和缓存配置为 `array` 驱动，从而确保测试期间不会持久化任何 Session 或缓存数据。

你可以根据需要自由定义其他测试环境配置值。`testing` 环境变量可以在应用的 `phpunit.xml` 文件中配置，但在运行测试之前，请务必使用 `config:clear` Artisan 命令清除配置缓存！

<a id="the-env-testing-environment-file" name="the-env-testing-environment-file"></a>
#### `.env.testing` 环境文件

此外，你还可以在项目根目录下创建一个 `.env.testing` 文件。在运行 Pest 和 PHPUnit 测试，或使用 `--env=testing` 选项执行 Artisan 命令时，系统将使用该文件来替代 `.env` 文件。

<a id="creating-tests" name="creating-tests"></a>
## 创建测试

要创建新的测试用例，请使用 `make:test` Artisan 命令。默认情况下，测试会放置在 `tests/Feature` 目录中：

```shell
php artisan make:test UserTest
```

如果你想在 `tests/Unit` 目录中创建测试，可以在执行 `make:test` 命令时使用 `--unit` 选项：

```shell
php artisan make:test UserTest --unit
```

如果你有一个主要依赖 Laravel 测试功能的测试类，但其中某个特定测试方法不需要启动框架，你可以为该方法应用 `#[UnitTest]` 注解属性，从而仅对该测试跳过应用启动过程。

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\Attributes\UnitTest;
use Tests\TestCase;

class LocationServiceTest extends TestCase
{
    public function test_get_coordinates_resolves_address(): void
    {
        // This test uses Laravel's testing features...
    }

    #[UnitTest]
    public function test_get_state_returns_state_from_abbreviation(): void
    {
        // This test runs without booting the application...
    }
}
```

> [!NOTE]
> 测试模板（Stub）可以通过[发布 Stub](/php/docs/13.x/artisan#stub-customization) 来进行自定义。

测试生成后，你可以像往常一样使用 Pest 或 PHPUnit 来定义测试。要运行测试，请在终端中执行 `vendor/bin/pest`、`vendor/bin/phpunit` 或 `php artisan test` 命令：

```php tab=Pest
<?php

test('basic', function () {
    expect(true)->toBeTrue();
});
```

```php tab=PHPUnit
<?php

namespace Tests\Unit;

use PHPUnit\Framework\TestCase;

class ExampleTest extends TestCase
{
    /**
     * A basic test example.
     */
    public function test_basic_test(): void
    {
        $this->assertTrue(true);
    }
}
```

> [!WARNING]
> 如果你在测试类中自定义了 `setUp` / `tearDown` 方法，请务必调用父类对应的 `parent::setUp()` / `parent::tearDown()` 方法。通常情况下，你应该在自己的 `setUp` 方法开头调用 `parent::setUp()`，并在 `tearDown` 方法末尾调用 `parent::tearDown()`。

<a id="running-tests" name="running-tests"></a>
## 运行测试

如前所述，编写好测试后，你可以使用 `pest` 或 `phpunit` 来运行它们：

```shell tab=Pest
./vendor/bin/pest
```

```shell tab=PHPUnit
./vendor/bin/phpunit
```

除了 `pest` 或 `phpunit` 命令外，你还可以使用 `test` Artisan 命令来运行测试。Artisan 测试运行器会提供详细的测试报告，以便于开发和调试：

```shell
php artisan test
```

任何可以传递给 `pest` 或 `phpunit` 命令的参数，也同样可以传递给 Artisan `test` 命令：

```shell
php artisan test --testsuite=Feature --stop-on-failure
```

<a id="running-tests-in-parallel" name="running-tests-in-parallel"></a>
### 并行运行测试

默认情况下，Laravel 和 Pest / PHPUnit 会在单个进程中按顺序执行你的测试。不过，你可以通过在多个进程中同时运行测试，大幅减少运行测试所需的时间。首先，你应将 `brianium/paratest` Composer 包安装为“dev”开发依赖。然后，在执行 `test` Artisan 命令时加上 `--parallel` 选项：

```shell
composer require brianium/paratest --dev

php artisan test --parallel
```

默认情况下，Laravel 会根据你机器上可用的 CPU 核心数创建相应数量的进程。不过，你可以使用 `--processes` 选项来调整进程数量：

```shell
php artisan test --parallel --processes=4
```

> [!WARNING]
> 并行运行测试时，部分 Pest / PHPUnit 选项（例如 `--do-not-cache-result`）可能无法使用。

<a id="parallel-testing-and-databases" name="parallel-testing-and-databases"></a>
#### 并行测试与数据库

只要你配置了主数据库连接，Laravel 就会自动为正在运行测试的每个并行进程创建并迁移测试数据库。这些测试数据库会以每个进程唯一的进程令牌作为后缀。例如，如果你有两个并行测试进程，Laravel 将创建并使用 `your_db_test_1` 和 `your_db_test_2` 测试数据库。

默认情况下，测试数据库会在多次调用 `test` Artisan 命令之间保留，以便后续调用 `test` 时继续复用。不过，你可以使用 `--recreate-databases` 选项重新创建它们：

```shell
php artisan test --parallel --recreate-databases
```

<a id="parallel-testing-hooks" name="parallel-testing-hooks"></a>
#### 并行测试钩子

有时，你可能需要预先准备应用测试所使用的某些资源，以确保它们可以被多个测试进程安全地使用。

通过 `ParallelTesting` 门面，你可以指定在进程或测试用例的 `setUp` 和 `tearDown` 阶段执行的代码。传入的闭包会分别接收 `$token` 和 `$testCase` 变量，其中包含进程令牌和当前测试用例：

```php
<?php

namespace App\Providers;

use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\ParallelTesting;
use Illuminate\Support\ServiceProvider;
use PHPUnit\Framework\TestCase;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        ParallelTesting::setUpProcess(function (int $token) {
            // ...
        });

        ParallelTesting::setUpTestCase(function (int $token, TestCase $testCase) {
            // ...
        });

        // Executed when a test database is created...
        ParallelTesting::setUpTestDatabase(function (string $database, int $token) {
            Artisan::call('db:seed');
        });

        ParallelTesting::tearDownTestCase(function (int $token, TestCase $testCase) {
            // ...
        });

        ParallelTesting::tearDownProcess(function (int $token) {
            // ...
        });
    }
}
```

<a id="accessing-the-parallel-testing-token" name="accessing-the-parallel-testing-token"></a>
#### 访问并行测试令牌

如果你想从应用测试代码的其他任意位置访问当前并行进程的“令牌”，可以使用 `token` 方法。该令牌是单个测试进程的唯一字符串标识符，可用于在多个并行测试进程之间隔离资源。例如，Laravel 会自动将此令牌追加到每个并行测试进程所创建的测试数据库名称末尾：

    $token = ParallelTesting::token();

<a id="reporting-test-coverage" name="reporting-test-coverage"></a>
### 报告测试覆盖率

> [!WARNING]
> 此功能需要安装 [Xdebug](https://xdebug.org) 或 [PCOV](https://pecl.php.net/package/pcov)。

在运行应用测试时，你可能希望确认测试用例是否真正覆盖了应用代码，以及运行测试时覆盖了多少应用代码。为此，可以在调用 `test` 命令时提供 `--coverage` 选项：

```shell
php artisan test --coverage
```

<a id="enforcing-a-minimum-coverage-threshold" name="enforcing-a-minimum-coverage-threshold"></a>
#### 强制执行最低覆盖率阈值

你可以使用 `--min` 选项为应用定义最低测试覆盖率阈值。如果未达到该阈值，测试套件将会失败：

```shell
php artisan test --coverage --min=80.3
```

<a id="profiling-tests" name="profiling-tests"></a>
### 分析测试性能

Artisan 测试运行器还内置了一个方便的机制，用于列出应用中最慢的测试。使用 `--profile` 选项调用 `test` 命令，即可查看最慢的十个测试列表，从而轻松排查哪些测试可以优化以加快测试套件的运行速度：

```shell
php artisan test --profile
```

<a id="configuration-caching" name="configuration-caching"></a>
## 配置缓存

运行测试时，Laravel 会为每个单独的测试方法启动一次应用。如果没有缓存的配置文件，每次测试开始时都必须重新加载应用中的每一个配置文件。若要在单次运行中仅构建一次配置并在所有测试中复用，可以使用 `Illuminate\Foundation\Testing\WithCachedConfig` Trait：

```php tab=Pest
<?php

use Illuminate\Foundation\Testing\WithCachedConfig;

pest()->use(WithCachedConfig::class);

// ...
```

```php tab=PHPUnit
<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\WithCachedConfig;
use Tests\TestCase;

class ConfigTest extends TestCase
{
    use WithCachedConfig;

    // ...
}
```
