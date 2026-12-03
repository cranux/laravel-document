# Laravel Dusk

- [简介](#introduction)
- [安装](#installation)
    - [管理 ChromeDriver 安装](#managing-chromedriver-installations)
    - [使用其他浏览器](#using-other-browsers)
- [快速入门](#getting-started)
    - [生成测试](#generating-tests)
    - [每次测试后重置数据库](#resetting-the-database-after-each-test)
    - [运行测试](#running-tests)
    - [环境处理](#environment-handling)
- [浏览器基础](#browser-basics)
    - [创建浏览器](#creating-browsers)
    - [页面导航](#navigation)
    - [调整浏览器窗口大小](#resizing-browser-windows)
    - [浏览器宏](#browser-macros)
    - [用户认证](#authentication)
    - [Cookie](#cookies)
    - [执行 JavaScript](#executing-javascript)
    - [屏幕截图](#taking-a-screenshot)
    - [将控制台输出保存到磁盘](#storing-console-output-to-disk)
    - [将页面源码保存到磁盘](#storing-page-source-to-disk)
- [与元素交互](#interacting-with-elements)
    - [Dusk 选择器](#dusk-selectors)
    - [文本、值和属性](#text-values-and-attributes)
    - [与表单交互](#interacting-with-forms)
    - [附加文件](#attaching-files)
    - [点击按钮](#pressing-buttons)
    - [点击链接](#clicking-links)
    - [使用键盘](#using-the-keyboard)
    - [使用鼠标](#using-the-mouse)
    - [JavaScript 对话框](#javascript-dialogs)
    - [与内联框架交互](#interacting-with-iframes)
    - [限定选择器作用域](#scoping-selectors)
    - [等待元素](#waiting-for-elements)
    - [将元素滚动到视图中](#scrolling-an-element-into-view)
- [可用断言](#available-assertions)
- [页面](#pages)
    - [生成页面](#generating-pages)
    - [配置页面](#configuring-pages)
    - [导航到页面](#navigating-to-pages)
    - [简写选择器](#shorthand-selectors)
    - [页面方法](#page-methods)
- [组件](#components)
    - [生成组件](#generating-components)
    - [使用组件](#using-components)
- [持续集成](#continuous-integration)
    - [Heroku CI](#running-tests-on-heroku-ci)
    - [Travis CI](#running-tests-on-travis-ci)
    - [GitHub Actions](#running-tests-on-github-actions)
    - [Chipper CI](#running-tests-on-chipper-ci)

<a id="introduction" name="introduction"></a>
## 简介

> [!WARNING]
> [Pest 4](https://pestphp.com/) 现已包含自动化浏览器测试功能，与 Laravel Dusk 相比，它在性能和易用性方面都有显著提升。对于新项目，我们建议使用 Pest 进行浏览器测试。

[Laravel Dusk](https://github.com/laravel/dusk) 提供了一套富有表现力、易于使用的浏览器自动化和测试 API。默认情况下，Dusk 不需要你在本地计算机上安装 JDK 或 Selenium，而是使用独立的 [ChromeDriver](https://sites.google.com/chromium.org/driver) 安装包。不过，你也可以自由使用任何其他兼容 Selenium 的驱动程序。

<a id="installation" name="installation"></a>
## 安装

开始之前，你需要安装 [Google Chrome](https://www.google.com/chrome)，并将 `laravel/dusk` Composer 依赖添加到你的项目中：

```shell
composer require laravel/dusk --dev
```

> [!WARNING]
> 如果你正在手动注册 Dusk 的服务提供者，**切勿**在生产环境中注册它，因为这样做可能会导致任意用户都能够通过你的应用程序认证。

安装 Dusk 扩展包后，执行 `dusk:install` Artisan 命令。`dusk:install` 命令会创建一个 `tests/Browser` 目录、一个示例 Dusk 测试，并为你当前的操作系统安装 Chrome Driver 二进制文件：

```shell
php artisan dusk:install
```

接下来，在应用的 `.env` 文件中设置 `APP_URL` 环境变量。该值应与你在浏览器中访问应用时使用的 URL 一致。

> [!NOTE]
> 如果你使用 [Laravel Sail](/php/docs/13.x/sail) 来管理本地开发环境，请同时参阅 Sail 文档中关于[配置和运行 Dusk 测试](/php/docs/13.x/sail#laravel-dusk)的部分。

<a id="managing-chromedriver-installations" name="managing-chromedriver-installations"></a>
### 管理 ChromeDriver 安装

如果你想安装与 Laravel Dusk 通过 `dusk:install` 命令所安装版本不同的 ChromeDriver，可以使用 `dusk:chrome-driver` 命令：

```shell
# Install the latest version of ChromeDriver for your OS...
php artisan dusk:chrome-driver

# Install a given version of ChromeDriver for your OS...
php artisan dusk:chrome-driver 86

# Install a given version of ChromeDriver for all supported OSs...
php artisan dusk:chrome-driver --all

# Install the version of ChromeDriver that matches the detected version of Chrome / Chromium for your OS...
php artisan dusk:chrome-driver --detect
```

> [!WARNING]
> Dusk 要求 `chromedriver` 二进制文件具有可执行权限。如果你在运行 Dusk 时遇到问题，应使用以下命令确保二进制文件具有可执行权限：`chmod -R 0755 vendor/laravel/dusk/bin/`。

<a id="using-other-browsers" name="using-other-browsers"></a>
### 使用其他浏览器

默认情况下，Dusk 使用 Google Chrome 和独立的 [ChromeDriver](https://sites.google.com/chromium.org/driver) 安装包来运行你的浏览器测试。不过，你也可以启动自己的 Selenium 服务器，并针对任何你希望使用的浏览器运行测试。

开始之前，请打开 `tests/DuskTestCase.php` 文件，这是你应用中 Dusk 的基础测试用例。在该文件中，你可以移除对 `startChromeDriver` 方法的调用。这将阻止 Dusk 自动启动 ChromeDriver：

```php
/**
 * Prepare for Dusk test execution.
 *
 * @beforeClass
 */
public static function prepare(): void
{
    // static::startChromeDriver();
}
```

接下来，你可以修改 `driver` 方法，使其连接到你指定的 URL 和端口。此外，你还可以修改需要传递给 WebDriver 的「期望功能（desired capabilities）」：

```php
use Facebook\WebDriver\Remote\RemoteWebDriver;

/**
 * Create the RemoteWebDriver instance.
 */
protected function driver(): RemoteWebDriver
{
    return RemoteWebDriver::create(
        'http://localhost:4444/wd/hub', DesiredCapabilities::phantomjs()
    );
}
```

<a id="getting-started" name="getting-started"></a>
## 快速入门

<a id="generating-tests" name="generating-tests"></a>
### 生成测试

要生成 Dusk 测试，请使用 `dusk:make` Artisan 命令。生成的测试将放置在 `tests/Browser` 目录中：

```shell
php artisan dusk:make LoginTest
```

<a id="resetting-the-database-after-each-test" name="resetting-the-database-after-each-test"></a>
### 每次测试后重置数据库

你编写的大多数测试都会与从应用数据库中检索数据的页面进行交互；然而，你的 Dusk 测试绝对不应该使用 `RefreshDatabase` Trait。`RefreshDatabase` Trait 利用了数据库事务，而数据库事务无法跨 HTTP 请求生效或使用。相反，你有两种选择：`DatabaseMigrations` Trait 和 `DatabaseTruncation` Trait。

<a id="reset-migrations" name="reset-migrations"></a>
#### 使用数据库迁移

`DatabaseMigrations` Trait 会在每次测试前运行数据库迁移。不过，每次测试都删除并重新创建数据库表，通常比清空（truncate）表要慢：

```php tab=Pest
<?php

use Illuminate\Foundation\Testing\DatabaseMigrations;

pest()->use(DatabaseMigrations::class);

//
```

```php tab=PHPUnit
<?php

namespace Tests\Browser;

use Illuminate\Foundation\Testing\DatabaseMigrations;
use Laravel\Dusk\Browser;
use Tests\DuskTestCase;

class ExampleTest extends DuskTestCase
{
    use DatabaseMigrations;

    //
}
```

> [!WARNING]
> 执行 Dusk 测试时不能使用 SQLite 内存数据库。由于浏览器是在自己的进程中运行的，它无法访问其他进程的内存数据库。

<a id="reset-truncation" name="reset-truncation"></a>
#### 使用数据库截断

`DatabaseTruncation` Trait 会在第一次测试时迁移你的数据库，以确保数据库表已正确创建。不过，在后续测试中，数据库表只会简单地执行截断（truncate）操作——相比重新运行所有数据库迁移，这能带来显著的速度提升：

```php tab=Pest
<?php

use Illuminate\Foundation\Testing\DatabaseTruncation;

pest()->use(DatabaseTruncation::class);

//
```

```php tab=PHPUnit
<?php

namespace Tests\Browser;

use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTruncation;
use Laravel\Dusk\Browser;
use Tests\DuskTestCase;

class ExampleTest extends DuskTestCase
{
    use DatabaseTruncation;

    //
}
```

默认情况下，该 Trait 会截断除 `migrations` 表以外的所有表。如果你想自定义需要截断的表，可以在测试类上定义 `$tablesToTruncate` 属性：

> [!NOTE]
> 如果你使用的是 Pest，应该在基础 `DuskTestCase` 类或你的测试文件所继承的任何类上定义属性或方法。

```php
/**
 * Indicates which tables should be truncated.
 *
 * @var array
 */
protected $tablesToTruncate = ['users'];
```

或者，你可以在测试类上定义 `$exceptTables` 属性，以指定哪些表应被排除在截断操作之外：

```php
/**
 * Indicates which tables should be excluded from truncation.
 *
 * @var array
 */
protected $exceptTables = ['users'];
```

要指定应对其表执行截断操作的数据库连接，可以在测试类上定义 `$connectionsToTruncate` 属性：

```php
/**
 * Indicates which connections should have their tables truncated.
 *
 * @var array
 */
protected $connectionsToTruncate = ['mysql'];
```

如果你想在执行数据库截断之前或之后运行代码，可以在测试类上定义 `beforeTruncatingDatabase` 或 `afterTruncatingDatabase` 方法：

```php
/**
 * Perform any work that should take place before the database has started truncating.
 */
protected function beforeTruncatingDatabase(): void
{
    //
}

/**
 * Perform any work that should take place after the database has finished truncating.
 */
protected function afterTruncatingDatabase(): void
{
    //
}
```

<a id="running-tests" name="running-tests"></a>
### 运行测试

要运行浏览器测试，请执行 `dusk` Artisan 命令：

```shell
php artisan dusk
```

如果上次运行 `dusk` 命令时有测试失败，你可以使用 `dusk:fails` 命令优先重新运行失败的测试，从而节省时间：

```shell
php artisan dusk:fails
```

`dusk` 命令接受 Pest / PHPUnit 测试运行器通常支持的所有参数，例如允许你仅运行指定[分组（group）](https://docs.phpunit.de/en/10.5/annotations.html#group)的测试：

```shell
php artisan dusk --group=foo
```

> [!NOTE]
> 如果你使用 [Laravel Sail](/php/docs/13.x/sail) 来管理本地开发环境，请参阅 Sail 文档中关于[配置和运行 Dusk 测试](/php/docs/13.x/sail#laravel-dusk)的部分。

<a id="manually-starting-chromedriver" name="manually-starting-chromedriver"></a>
#### 手动启动 ChromeDriver

默认情况下，Dusk 会自动尝试启动 ChromeDriver。如果这在你的特定系统上无法正常工作，你可以在运行 `dusk` 命令之前手动启动 ChromeDriver。如果你选择手动启动 ChromeDriver，应注释掉 `tests/DuskTestCase.php` 文件中的以下行：

```php
/**
 * Prepare for Dusk test execution.
 *
 * @beforeClass
 */
public static function prepare(): void
{
    // static::startChromeDriver();
}
```

此外，如果你在 9515 以外的端口上启动 ChromeDriver，应修改同一个类中的 `driver` 方法，以反映正确的端口：

```php
use Facebook\WebDriver\Remote\RemoteWebDriver;

/**
 * Create the RemoteWebDriver instance.
 */
protected function driver(): RemoteWebDriver
{
    return RemoteWebDriver::create(
        'http://localhost:9515', DesiredCapabilities::chrome()
    );
}
```

<a id="environment-handling" name="environment-handling"></a>
### 环境处理

要强制 Dusk 在运行测试时使用其专属的环境文件，请在项目根目录中创建一个 `.env.dusk.{environment}` 文件。例如，如果你将在 `local` 环境中启动 `dusk` 命令，则应创建一个 `.env.dusk.local` 文件。

运行测试时，Dusk 会备份你的 `.env` 文件，并将你的 Dusk 环境文件重命名为 `.env`。测试完成后，原有的 `.env` 文件将被恢复。

<a id="browser-basics" name="browser-basics"></a>
## 浏览器基础

<a id="creating-browsers" name="creating-browsers"></a>
### 创建浏览器

首先，让我们编写一个测试来验证能否登录到我们的应用。生成测试后，我们可以修改它以导航到登录页面、输入凭据并点击「Login」按钮。要创建浏览器实例，可以在 Dusk 测试中调用 `browse` 方法：

```php tab=Pest
<?php

use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseMigrations;

pest()->use(DatabaseMigrations::class);

test('basic example', function () {
    $user = User::factory()->create([
        'email' => 'taylor@laravel.com',
    ]);

    $this->browse(function (Browser $browser) use ($user) {
        $browser->visit('/login')
            ->type('email', $user->email)
            ->type('password', 'password')
            ->press('Login')
            ->assertPathIs('/home');
    });
});
```

```php tab=PHPUnit
<?php

namespace Tests\Browser;

use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseMigrations;
use Laravel\Dusk\Browser;
use Tests\DuskTestCase;

class ExampleTest extends DuskTestCase
{
    use DatabaseMigrations;

    /**
     * A basic browser test example.
     */
    public function test_basic_example(): void
    {
        $user = User::factory()->create([
            'email' => 'taylor@laravel.com',
        ]);

        $this->browse(function (Browser $browser) use ($user) {
            $browser->visit('/login')
                ->type('email', $user->email)
                ->type('password', 'password')
                ->press('Login')
                ->assertPathIs('/home');
        });
    }
}
```

如上例所示，`browse` 方法接受一个闭包。Dusk 会自动向该闭包传入一个浏览器实例，它是用于与应用交互并执行断言的主要对象。

<a id="creating-multiple-browsers" name="creating-multiple-browsers"></a>
#### 创建多个浏览器

有时你可能需要多个浏览器才能正确执行测试。例如，测试与 WebSocket 交互的聊天界面时可能需要多个浏览器。要创建多个浏览器，只需在传给 `browse` 方法的闭包签名中添加更多浏览器参数即可：

```php
$this->browse(function (Browser $first, Browser $second) {
    $first->loginAs(User::find(1))
        ->visit('/home')
        ->waitForText('Message');

    $second->loginAs(User::find(2))
        ->visit('/home')
        ->waitForText('Message')
        ->type('message', 'Hey Taylor')
        ->press('Send');

    $first->waitForText('Hey Taylor')
        ->assertSee('Jeffrey Way');
});
```

<a id="navigation" name="navigation"></a>
### 页面导航

`visit` 方法可用于导航到应用中的指定 URI：

```php
$browser->visit('/login');
```

你可以使用 `visitRoute` 方法导航到[命名路由](/php/docs/13.x/routing#named-routes)：

```php
$browser->visitRoute($routeName, $parameters);
```

你可以使用 `back` 和 `forward` 方法进行「后退」和「前进」导航：

```php
$browser->back();

$browser->forward();
```

你可以使用 `refresh` 方法刷新页面：

```php
$browser->refresh();
```

<a id="resizing-browser-windows" name="resizing-browser-windows"></a>
### 调整浏览器窗口大小

你可以使用 `resize` 方法调整浏览器窗口的尺寸：

```php
$browser->resize(1920, 1080);
```

`maximize` 方法可用于最大化浏览器窗口：

```php
$browser->maximize();
```

`fitContent` 方法会将浏览器窗口大小调整为与页面内容尺寸相匹配：

```php
$browser->fitContent();
```

当测试失败时，Dusk 会在截图前自动调整浏览器大小以适应内容。你可以在测试中调用 `disableFitOnFailure` 方法来禁用此功能：

```php
$browser->disableFitOnFailure();
```

你可以使用 `move` 方法将浏览器窗口移动到屏幕上的不同位置：

```php
$browser->move($x = 100, $y = 100);
```

<a id="browser-macros" name="browser-macros"></a>
### 浏览器宏

如果你想定义一个可在多个测试中复用的自定义浏览器方法，可以使用 `Browser` 类上的 `macro` 方法。通常，你应该在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用该方法：

```php
<?php

namespace App\Providers;

use Illuminate\Support\ServiceProvider;
use Laravel\Dusk\Browser;

class DuskServiceProvider extends ServiceProvider
{
    /**
     * Register Dusk's browser macros.
     */
    public function boot(): void
    {
        Browser::macro('scrollToElement', function (string $element = null) {
            $this->script("$('html, body').animate({ scrollTop: $('$element').offset().top }, 0);");

            return $this;
        });
    }
}
```

`macro` 函数接受一个名称作为第一个参数，以及一个闭包作为第二个参数。当你在 `Browser` 实例上将宏作为方法调用时，宏的闭包就会被执行：

```php
$this->browse(function (Browser $browser) use ($user) {
    $browser->visit('/pay')
        ->scrollToElement('#credit-card-details')
        ->assertSee('Enter Credit Card Details');
});
```

<a id="authentication" name="authentication"></a>
### 用户认证

通常，你会测试需要用户认证的页面。为了避免在每个测试中都与应用的登录界面交互，你可以使用 Dusk 的 `loginAs` 方法。`loginAs` 方法接受与你的可认证模型关联的主键，或一个可认证模型实例：

```php
use App\Models\User;
use Laravel\Dusk\Browser;

$this->browse(function (Browser $browser) {
    $browser->loginAs(User::find(1))
        ->visit('/home');
});
```

> [!WARNING]
> 使用 `loginAs` 方法后，该用户会话将在当前文件中的所有测试中保持有效。

<a id="cookies" name="cookies"></a>
### Cookie

你可以使用 `cookie` 方法获取或设置加密 Cookie 的值。默认情况下，Laravel 创建的所有 Cookie 都是经过加密的：

```php
$browser->cookie('name');

$browser->cookie('name', 'Taylor');
```

你可以使用 `plainCookie` 方法获取或设置未加密 Cookie 的值：

```php
$browser->plainCookie('name');

$browser->plainCookie('name', 'Taylor');
```

你可以使用 `deleteCookie` 方法删除指定的 Cookie：

```php
$browser->deleteCookie('name');
```

<a id="executing-javascript" name="executing-javascript"></a>
### 执行 JavaScript

你可以使用 `script` 方法在浏览器中执行任意 JavaScript 语句：

```php
$browser->script('document.documentElement.scrollTop = 0');

$browser->script([
    'document.body.scrollTop = 0',
    'document.documentElement.scrollTop = 0',
]);

$output = $browser->script('return window.location.pathname');
```

<a id="taking-a-screenshot" name="taking-a-screenshot"></a>
### 屏幕截图

你可以使用 `screenshot` 方法进行截图，并以指定的文件名保存。所有截图都会保存在 `tests/Browser/screenshots` 目录中：

```php
$browser->screenshot('filename');
```

`responsiveScreenshots` 方法可用于在不同断点下拍摄一系列截图：

```php
$browser->responsiveScreenshots('filename');
```

`screenshotElement` 方法可用于对页面上的特定元素进行截图：

```php
$browser->screenshotElement('#selector', 'filename');
```

<a id="storing-console-output-to-disk" name="storing-console-output-to-disk"></a>
### 将控制台输出保存到磁盘

你可以使用 `storeConsoleLog` 方法将当前浏览器的控制台输出以指定文件名写入磁盘。控制台输出将保存在 `tests/Browser/console` 目录中：

```php
$browser->storeConsoleLog('filename');
```

<a id="storing-page-source-to-disk" name="storing-page-source-to-disk"></a>
### 将页面源码保存到磁盘

你可以使用 `storeSource` 方法将当前页面的源码以指定文件名写入磁盘。页面源码将保存在 `tests/Browser/source` 目录中：

```php
$browser->storeSource('filename');
```

<a id="interacting-with-elements" name="interacting-with-elements"></a>
## 与元素交互
<a id="dusk-selectors" name="dusk-selectors"></a>
### Dusk 选择器

编写 Dusk 测试时，最困难的部分之一就是挑选合适的 CSS 选择器来与元素进行交互。随着时间推移，前端的变化可能会导致类似下面的 CSS 选择器破坏你的测试：

```html
// HTML...

<button>Login</button>
```

```php
// Test...

$browser->click('.login-page .container div > button');
```

Dusk 选择器让你可以专注于编写有效的测试，而不必死记硬背 CSS 选择器。要定义一个选择器，请向你的 HTML 元素添加 `dusk` 属性。然后，在与 Dusk 浏览器交互时，在选择器前加上 `@` 前缀，即可在测试中操作附加了该属性的元素：

```html
// HTML...

<button dusk="login-button">Login</button>
```

```php
// Test...

$browser->click('@login-button');
```

如果需要，你可以通过 `selectorHtmlAttribute` 方法自定义 Dusk 选择器所使用的 HTML 属性。通常，该方法应在应用程序的 `AppServiceProvider` 的 `boot` 方法中调用：

```php
use Laravel\Dusk\Dusk;

Dusk::selectorHtmlAttribute('data-dusk');
```

<a id="text-values-and-attributes" name="text-values-and-attributes"></a>
### 文本、值与属性

<a id="retrieving-setting-values" name="retrieving-setting-values"></a>
#### 获取和设置值

Dusk 提供了多种方法来与页面上元素的当前值、显示文本和属性进行交互。例如，要获取与给定 CSS 或 Dusk 选择器匹配的元素的“值”，可以使用 `value` 方法：

```php
// Retrieve the value...
$value = $browser->value('selector');

// Set the value...
$browser->value('selector', 'value');
```

你可以使用 `inputValue` 方法来获取具有给定字段名称的 input 元素的“值”：

```php
$value = $browser->inputValue('field');
```

<a id="retrieving-text" name="retrieving-text"></a>
#### 获取文本

`text` 方法可用于获取与给定选择器匹配的元素的显示文本：

```php
$text = $browser->text('selector');
```

<a id="retrieving-attributes" name="retrieving-attributes"></a>
#### 获取属性

最后，`attribute` 方法可用于获取与给定选择器匹配的元素的某个属性值：

```php
$attribute = $browser->attribute('selector', 'value');
```

<a id="interacting-with-forms" name="interacting-with-forms"></a>
### 与表单交互

<a id="typing-values" name="typing-values"></a>
#### 输入值

Dusk 提供了多种与表单和输入元素交互的方法。首先，让我们看一个在输入框中输入文本的示例：

```php
$browser->type('email', 'taylor@laravel.com');
```

请注意，虽然必要时可以传入 CSS 选择器，但我们并不需要强制向 `type` 方法传入 CSS 选择器。如果未提供 CSS 选择器，Dusk 将查找具有给定 `name` 属性的 `input` 或 `textarea` 字段。

要在不清空字段内容的情况下向字段追加文本，可以使用 `append` 方法：

```php
$browser->type('tags', 'foo')
    ->append('tags', ', bar, baz');
```

你可以使用 `clear` 方法清空输入框的值：

```php
$browser->clear('email');
```

你可以使用 `typeSlowly` 方法指示 Dusk 缓慢输入。默认情况下，Dusk 会在每次按键之间暂停 100 毫秒。要自定义按键之间的间隔时间，可以将相应的毫秒数作为第三个参数传递给该方法：

```php
$browser->typeSlowly('mobile', '+1 (202) 555-5555');

$browser->typeSlowly('mobile', '+1 (202) 555-5555', 300);
```

你可以使用 `appendSlowly` 方法缓慢追加文本：

```php
$browser->type('tags', 'foo')
    ->appendSlowly('tags', ', bar, baz');
```

<a id="dropdowns" name="dropdowns"></a>
#### 下拉列表

要选择 `select` 元素中的可用值，可以使用 `select` 方法。与 `type` 方法一样，`select` 方法不需要完整的 CSS 选择器。向 `select` 方法传值时，应传递选项的底层值，而不是显示文本：

```php
$browser->select('size', 'Large');
```

你可以通过省略第二个参数来随机选择一个选项：

```php
$browser->select('size');
```

通过向 `select` 方法的第二个参数提供数组，你可以指示该方法选择多个选项：

```php
$browser->select('categories', ['Art', 'Music']);
```

<a id="checkboxes" name="checkboxes"></a>
#### 复选框

要“勾选”复选框输入，可以使用 `check` 方法。与许多其他输入相关的方法一样，不需要完整的 CSS 选择器。如果找不到匹配的 CSS 选择器，Dusk 将查找具有匹配 `name` 属性的复选框：

```php
$browser->check('terms');
```

`uncheck` 方法可用于“取消勾选”复选框输入：

```php
$browser->uncheck('terms');
```

<a id="radio-buttons" name="radio-buttons"></a>
#### 单选按钮

要“选择”一个 `radio` 输入选项，可以使用 `radio` 方法。与许多其他输入相关的方法一样，不需要完整的 CSS 选择器。如果找不到匹配的 CSS 选择器，Dusk 将查找具有匹配 `name` 和 `value` 属性的 `radio` 输入：

```php
$browser->radio('size', 'large');
```

<a id="attaching-files" name="attaching-files"></a>
### 附加文件

`attach` 方法可用于将文件附加到 `file` 输入元素。与许多其他输入相关的方法一样，不需要完整的 CSS 选择器。如果找不到匹配的 CSS 选择器，Dusk 将查找具有匹配 `name` 属性的 `file` 输入：

```php
$browser->attach('photo', __DIR__.'/photos/mountains.png');
```

> [!WARNING]
> `attach` 功能需要在服务器上安装并启用 `Zip` PHP 扩展。

<a id="pressing-buttons" name="pressing-buttons"></a>
### 点击按钮

`press` 方法可用于点击页面上的按钮元素。传递给 `press` 方法的参数可以是按钮的显示文本，也可以是 CSS / Dusk 选择器：

```php
$browser->press('Login');
```

在提交表单时，许多应用程序会在按下表单提交按钮后禁用该按钮，并在表单提交的 HTTP 请求完成后重新启用它。要按下按钮并等待按钮重新启用，可以使用 `pressAndWaitFor` 方法：

```php
// Press the button and wait a maximum of 5 seconds for it to be enabled...
$browser->pressAndWaitFor('Save');

// Press the button and wait a maximum of 1 second for it to be enabled...
$browser->pressAndWaitFor('Save', 1);
```

<a id="clicking-links" name="clicking-links"></a>
### 点击链接

要点击链接，可以在浏览器实例上使用 `clickLink` 方法。`clickLink` 方法会点击具有给定显示文本的链接：

```php
$browser->clickLink($linkText);
```

你可以使用 `seeLink` 方法来判断页面上是否可见具有给定显示文本的链接：

```php
if ($browser->seeLink($linkText)) {
    // ...
}
```

> [!WARNING]
> 这些方法会与 jQuery 进行交互。如果页面上没有 jQuery，Dusk 会自动将其注入到页面中，以便在测试期间可用。

<a id="using-the-keyboard" name="using-the-keyboard"></a>
### 使用键盘

`keys` 方法允许你向指定元素提供比 `type` 方法通常支持的更复杂的输入序列。例如，你可以指示 Dusk 在输入值时按住修饰键。在这个示例中，在向匹配给定选择器的元素输入 `taylor` 时会按住 `shift` 键。输入 `taylor` 之后，将在不按任何修饰键的情况下输入 `swift`：

```php
$browser->keys('selector', ['{shift}', 'taylor'], 'swift');
```

`keys` 方法的另一个实用场景是向应用程序的主 CSS 选择器发送“键盘快捷键”组合：

```php
$browser->keys('.app', ['{command}', 'j']);
```

> [!NOTE]
> 所有诸如 `{command}` 的修饰键都会被包裹在 `{}` 字符中，并与 `Facebook\WebDriver\WebDriverKeys` 类中定义的常量相匹配，该类可以在 [GitHub 上找到](https://github.com/php-webdriver/php-webdriver/blob/master/lib/WebDriverKeys.php)。

<a id="fluent-keyboard-interactions" name="fluent-keyboard-interactions"></a>
#### 流式键盘交互

Dusk 还提供了一个 `withKeyboard` 方法，允许你通过 `Laravel\Dusk\Keyboard` 类流式地执行复杂的键盘交互。`Keyboard` 类提供了 `press`、`release`、`type` 和 `pause` 方法：

```php
use Laravel\Dusk\Keyboard;

$browser->withKeyboard(function (Keyboard $keyboard) {
    $keyboard->press('c')
        ->pause(1000)
        ->release('c')
        ->type(['c', 'e', 'o']);
});
```

<a id="keyboard-macros" name="keyboard-macros"></a>
#### 键盘宏

如果你想定义可以在整个测试套件中轻松复用的自定义键盘交互，可以使用 `Keyboard` 类提供的 `macro` 方法。通常，你应该在[服务提供者](/php/docs/13.x/providers)的 `boot` 方法中调用此方法：

```php
<?php

namespace App\Providers;

use Facebook\WebDriver\WebDriverKeys;
use Illuminate\Support\ServiceProvider;
use Laravel\Dusk\Keyboard;
use Laravel\Dusk\OperatingSystem;

class DuskServiceProvider extends ServiceProvider
{
    /**
     * Register Dusk's browser macros.
     */
    public function boot(): void
    {
        Keyboard::macro('copy', function (string $element = null) {
            $this->type([
                OperatingSystem::onMac() ? WebDriverKeys::META : WebDriverKeys::CONTROL, 'c',
            ]);

            return $this;
        });

        Keyboard::macro('paste', function (string $element = null) {
            $this->type([
                OperatingSystem::onMac() ? WebDriverKeys::META : WebDriverKeys::CONTROL, 'v',
            ]);

            return $this;
        });
    }
}
```

`macro` 函数接收一个名称作为第一个参数，一个闭包作为第二个参数。当你在 `Keyboard` 实例上将该宏作为方法调用时，宏的闭包就会被执行：

```php
$browser->click('@textarea')
    ->withKeyboard(fn (Keyboard $keyboard) => $keyboard->copy())
    ->click('@another-textarea')
    ->withKeyboard(fn (Keyboard $keyboard) => $keyboard->paste());
```

<a id="using-the-mouse" name="using-the-mouse"></a>
### 使用鼠标

<a id="clicking-on-elements" name="clicking-on-elements"></a>
#### 点击元素

`click` 方法可用于点击与给定 CSS 或 Dusk 选择器匹配的元素：

```php
$browser->click('.selector');
```

`clickAtXPath` 方法可用于点击与给定 XPath 表达式匹配的元素：

```php
$browser->clickAtXPath('//div[@class = "selector"]');
```

`clickAtPoint` 方法可用于点击相对于浏览器可视区域给定坐标位置的最顶层元素：

```php
$browser->clickAtPoint($x = 0, $y = 0);
```

`doubleClick` 方法可用于模拟鼠标双击：

```php
$browser->doubleClick();

$browser->doubleClick('.selector');
```

`rightClick` 方法可用于模拟鼠标右键点击：

```php
$browser->rightClick();

$browser->rightClick('.selector');
```

`clickAndHold` 方法可用于模拟按下并按住鼠标按钮。随后调用 `releaseMouse` 方法将撤消此操作并释放鼠标按钮：

```php
$browser->clickAndHold('.selector');

$browser->clickAndHold()
    ->pause(1000)
    ->releaseMouse();
```

`controlClick` 方法可用于在浏览器中模拟 `ctrl+click` 事件：

```php
$browser->controlClick();

$browser->controlClick('.selector');
```

`clickWhenVisible` 或 `clickWhenEnabled` 方法可用于在元素准备就绪后精确点击它一次：

```php
$browser->clickWhenVisible('@save-button');
$browser->clickWhenEnabled('@submit-button');
```

<a id="mouseover" name="mouseover"></a>
#### 鼠标悬停

当你需要将鼠标移动到与给定 CSS 或 Dusk 选择器匹配的元素上方时，可以使用 `mouseover` 方法：

```php
$browser->mouseover('.selector');
```

<a id="drag-drop" name="drag-drop"></a>
#### 拖放

`drag` 方法可用于将匹配给定选择器的元素拖动到另一个元素上：

```php
$browser->drag('.from-selector', '.to-selector');
```

或者，你可以沿单一方向拖动元素：

```php
$browser->dragLeft('.selector', $pixels = 10);
$browser->dragRight('.selector', $pixels = 10);
$browser->dragUp('.selector', $pixels = 10);
$browser->dragDown('.selector', $pixels = 10);
```

最后，你可以按给定的偏移量拖动元素：

```php
$browser->dragOffset('.selector', $x = 10, $y = 10);
```

<a id="javascript-dialogs" name="javascript-dialogs"></a>
### JavaScript 对话框

Dusk 提供了多种与 JavaScript 对话框交互的方法。例如，你可以使用 `waitForDialog` 方法等待 JavaScript 对话框出现。该方法接收一个可选参数，用于指定等待对话框出现的秒数：

```php
$browser->waitForDialog($seconds = null);
```

`assertDialogOpened` 方法可用于断言对话框已显示且包含给定的消息：

```php
$browser->assertDialogOpened('Dialog message');
```

如果 JavaScript 对话框包含提示输入框，你可以使用 `typeInDialog` 方法在提示框中输入值：

```php
$browser->typeInDialog('Hello World');
```

要通过点击“OK”按钮来关闭已打开的 JavaScript 对话框，可以调用 `acceptDialog` 方法：

```php
$browser->acceptDialog();
```

要通过点击“Cancel”按钮来关闭已打开的 JavaScript 对话框，可以调用 `dismissDialog` 方法：

```php
$browser->dismissDialog();
```

<a id="interacting-with-iframes" name="interacting-with-iframes"></a>
### 与内联框架（iframe）交互

如果你需要与 iframe 内的元素进行交互，可以使用 `withinFrame` 方法。传递给 `withinFrame` 方法的闭包内发生的所有元素交互都将被限定在指定 iframe 的上下文中：

```php
$browser->withinFrame('#credit-card-details', function ($browser) {
    $browser->type('input[name="cardnumber"]', '4242424242424242')
        ->type('input[name="exp-date"]', '1224')
        ->type('input[name="cvc"]', '123')
        ->press('Pay');
});
```

<a id="scoping-selectors" name="scoping-selectors"></a>
### 限定选择器作用域

有时你可能希望将多个操作全部限定在给定选择器的作用域内执行。例如，你可能希望断言某段文本仅存在于某个表格中，然后点击该表格内的一个按钮。你可以使用 `with` 方法来实现这一点。在传递给 `with` 方法的闭包内执行的所有操作都将被限定在原始选择器的作用域内：

```php
$browser->with('.table', function (Browser $table) {
    $table->assertSee('Hello World')
        ->clickLink('Delete');
});
```

你偶尔可能需要在当前作用域之外执行断言。你可以使用 `elsewhere` 和 `elsewhereWhenAvailable` 方法来实现这一点：

```php
$browser->with('.table', function (Browser $table) {
    // Current scope is `body .table`...

    $browser->elsewhere('.page-title', function (Browser $title) {
        // Current scope is `body .page-title`...
        $title->assertSee('Hello World');
    });

    $browser->elsewhereWhenAvailable('.page-title', function (Browser $title) {
        // Current scope is `body .page-title`...
        $title->assertSee('Hello World');
    });
});
```

<a id="waiting-for-elements" name="waiting-for-elements"></a>
### 等待元素

在测试大量使用 JavaScript 的应用程序时，通常需要“等待”特定元素或数据就绪后再继续测试。Dusk 让这件事变得轻而易举。通过使用各种方法，你可以等待元素在页面上变为可见，甚至等待指定的 JavaScript 表达式求值为 `true`。

<a id="waiting" name="waiting"></a>
#### 等待

如果你只需要将测试暂停指定的毫秒数，请使用 `pause` 方法：

```php
$browser->pause(1000);
```

如果你仅需要在给定条件为 `true` 时暂停测试，请使用 `pauseIf` 方法：

```php
$browser->pauseIf(App::environment('production'), 1000);
```

同样，如果你需要在给定条件不为 `true` 时才暂停测试，可以使用 `pauseUnless` 方法：

```php
$browser->pauseUnless(App::environment('testing'), 1000);
```

<a id="waiting-for-selectors" name="waiting-for-selectors"></a>
#### 等待选择器

`waitFor` 方法可用于暂停测试执行，直到匹配给定 CSS 或 Dusk 选择器的元素显示在页面上。默认情况下，在抛出异常之前，该方法最多会将测试暂停五秒钟。如有必要，你可以将自定义的超时阈值作为第二个参数传递给该方法：

```php
// Wait a maximum of five seconds for the selector...
$browser->waitFor('.selector');

// Wait a maximum of one second for the selector...
$browser->waitFor('.selector', 1);
```

你也可以等待直到匹配给定选择器的元素包含指定的文本：

```php
// Wait a maximum of five seconds for the selector to contain the given text...
$browser->waitForTextIn('.selector', 'Hello World');

// Wait a maximum of one second for the selector to contain the given text...
$browser->waitForTextIn('.selector', 'Hello World', 1);
```

你也可以等待直到匹配给定选择器的元素从页面上消失：

```php
// Wait a maximum of five seconds until the selector is missing...
$browser->waitUntilMissing('.selector');

// Wait a maximum of one second until the selector is missing...
$browser->waitUntilMissing('.selector', 1);
```

或者，你可以等待直到匹配给定选择器的元素变为启用或禁用状态：

```php
// Wait a maximum of five seconds until the selector is enabled...
$browser->waitUntilEnabled('.selector');

// Wait a maximum of one second until the selector is enabled...
$browser->waitUntilEnabled('.selector', 1);

// Wait a maximum of five seconds until the selector is disabled...
$browser->waitUntilDisabled('.selector');

// Wait a maximum of one second until the selector is disabled...
$browser->waitUntilDisabled('.selector', 1);
```

<a id="scoping-selectors-when-available" name="scoping-selectors-when-available"></a>
#### 元素可用时限定选择器作用域

有时，你可能希望等待匹配给定选择器的元素出现，然后再与该元素交互。例如，你可能希望等待模态窗口可用，然后按下模态窗口内的“OK”按钮。可以使用 `whenAvailable` 方法来实现这一点。在给定闭包内执行的所有元素操作都将被限定在原始选择器的作用域内：

```php
$browser->whenAvailable('.modal', function (Browser $modal) {
    $modal->assertSee('Hello World')
        ->press('OK');
});
```

<a id="waiting-for-text" name="waiting-for-text"></a>
#### 等待文本

`waitForText` 方法可用于等待直到给定文本显示在页面上：

```php
// Wait a maximum of five seconds for the text...
$browser->waitForText('Hello World');

// Wait a maximum of one second for the text...
$browser->waitForText('Hello World', 1);
```

你可以使用 `waitUntilMissingText` 方法来等待直到显示的文本从页面上移除：

```php
// Wait a maximum of five seconds for the text to be removed...
$browser->waitUntilMissingText('Hello World');

// Wait a maximum of one second for the text to be removed...
$browser->waitUntilMissingText('Hello World', 1);
```

<a id="waiting-for-links" name="waiting-for-links"></a>
#### 等待链接

`waitForLink` 方法可用于等待直到给定的链接文本显示在页面上：

```php
// Wait a maximum of five seconds for the link...
$browser->waitForLink('Create');

// Wait a maximum of one second for the link...
$browser->waitForLink('Create', 1);
```

<a id="waiting-for-inputs" name="waiting-for-inputs"></a>
#### 等待输入字段

`waitForInput` 方法可用于等待直到给定的输入字段在页面上可见：

```php
// Wait a maximum of five seconds for the input...
$browser->waitForInput($field);

// Wait a maximum of one second for the input...
$browser->waitForInput($field, 1);
```

<a id="waiting-on-the-page-location" name="waiting-on-the-page-location"></a>
#### 等待页面位置

在进行诸如 `$browser->assertPathIs('/home')` 之类的路径断言时，如果 `window.location.pathname` 是异步更新的，断言可能会失败。你可以使用 `waitForLocation` 方法来等待位置变为给定值：

```php
$browser->waitForLocation('/secret');
```

`waitForLocation` 方法还可用于等待当前窗口位置变为完整的 URL：

```php
$browser->waitForLocation('https://example.com/path');
```

你也可以等待[命名路由](/php/docs/13.x/routing#named-routes)的位置：

```php
$browser->waitForRoute($routeName, $parameters);
```

<a id="waiting-for-page-reloads" name="waiting-for-page-reloads"></a>
#### 等待页面重新加载

如果你需要在执行某个操作后等待页面重新加载，请使用 `waitForReload` 方法：

```php
use Laravel\Dusk\Browser;

$browser->waitForReload(function (Browser $browser) {
    $browser->press('Submit');
})
->assertSee('Success!');
```

由于等待页面重新加载的需求通常发生在点击按钮之后，为方便起见，你可以使用 `clickAndWaitForReload` 方法：

```php
$browser->clickAndWaitForReload('.selector')
    ->assertSee('something');
```
<a id="waiting-on-javascript-expressions" name="waiting-on-javascript-expressions"></a>
#### 等待 JavaScript 表达式

有时你可能希望暂停测试的执行，直到给定的 JavaScript 表达式求值为 `true`。你可以使用 `waitUntil` 方法轻松实现这一点。向此方法传递表达式时，无需包含 `return` 关键字或末尾的分号：

```php
// Wait a maximum of five seconds for the expression to be true...
$browser->waitUntil('App.data.servers.length > 0');

// Wait a maximum of one second for the expression to be true...
$browser->waitUntil('App.data.servers.length > 0', 1);
```

<a id="waiting-on-vue-expressions" name="waiting-on-vue-expressions"></a>
#### 等待 Vue 表达式

`waitUntilVue` 和 `waitUntilVueIsNot` 方法可用于等待，直到 [Vue 组件](https://vuejs.org)的属性具有给定值：

```php
// Wait until the component attribute contains the given value...
$browser->waitUntilVue('user.name', 'Taylor', '@user');

// Wait until the component attribute doesn't contain the given value...
$browser->waitUntilVueIsNot('user.name', null, '@user');
```

<a id="waiting-for-javascript-events" name="waiting-for-javascript-events"></a>
#### 等待 JavaScript 事件

`waitForEvent` 方法可用于暂停测试的执行，直到发生 JavaScript 事件：

```php
$browser->waitForEvent('load');
```

事件监听器附加到当前作用域，默认情况下为 `body` 元素。使用作用域选择器时，事件监听器将附加到匹配的元素：

```php
$browser->with('iframe', function (Browser $iframe) {
    // Wait for the iframe's load event...
    $iframe->waitForEvent('load');
});
```

你也可以向 `waitForEvent` 方法提供选择器作为第二个参数，将事件监听器附加到特定元素：

```php
$browser->waitForEvent('load', '.selector');
```

你还可以等待 `document` 和 `window` 对象上的事件：

```php
// Wait until the document is scrolled...
$browser->waitForEvent('scroll', 'document');

// Wait a maximum of five seconds until the window is resized...
$browser->waitForEvent('resize', 'window', 5);
```

<a id="waiting-with-a-callback" name="waiting-with-a-callback"></a>
#### 使用回调等待

Dusk 中的许多“wait”方法都依赖于底层的 `waitUsing` 方法。你可以直接使用此方法等待给定的闭包返回 `true`。`waitUsing` 方法接受最大等待秒数、评估闭包的时间间隔、闭包以及一个可选的失败消息：

```php
$browser->waitUsing(10, 1, function () use ($something) {
    return $something->isReady();
}, "Something wasn't ready in time.");
```

<a id="scrolling-an-element-into-view" name="scrolling-an-element-into-view"></a>
### 将元素滚动到视图中

有时你可能无法点击某个元素，因为它位于浏览器的可视区域之外。`scrollIntoView` 方法会滚动浏览器窗口，直到给定选择器对应的元素进入视图内：

```php
$browser->scrollIntoView('.selector')
    ->click('.selector');
```

<a id="available-assertions" name="available-assertions"></a>
## 可用断言

Dusk 提供了多种断言，供你对应用进行验证。以下列表记录了所有可用的断言：

<div class="collection-method-list" markdown="1">

[assertTitle](#assert-title)
[assertTitleContains](#assert-title-contains)
[assertUrlIs](#assert-url-is)
[assertSchemeIs](#assert-scheme-is)
[assertSchemeIsNot](#assert-scheme-is-not)
[assertHostIs](#assert-host-is)
[assertHostIsNot](#assert-host-is-not)
[assertPortIs](#assert-port-is)
[assertPortIsNot](#assert-port-is-not)
[assertPathBeginsWith](#assert-path-begins-with)
[assertPathEndsWith](#assert-path-ends-with)
[assertPathContains](#assert-path-contains)
[assertPathIs](#assert-path-is)
[assertPathIsNot](#assert-path-is-not)
[assertRouteIs](#assert-route-is)
[assertQueryStringHas](#assert-query-string-has)
[assertQueryStringMissing](#assert-query-string-missing)
[assertFragmentIs](#assert-fragment-is)
[assertFragmentBeginsWith](#assert-fragment-begins-with)
[assertFragmentIsNot](#assert-fragment-is-not)
[assertHasCookie](#assert-has-cookie)
[assertHasPlainCookie](#assert-has-plain-cookie)
[assertCookieMissing](#assert-cookie-missing)
[assertPlainCookieMissing](#assert-plain-cookie-missing)
[assertCookieValue](#assert-cookie-value)
[assertPlainCookieValue](#assert-plain-cookie-value)
[assertSee](#assert-see)
[assertDontSee](#assert-dont-see)
[assertSeeIn](#assert-see-in)
[assertDontSeeIn](#assert-dont-see-in)
[assertSeeAnythingIn](#assert-see-anything-in)
[assertSeeNothingIn](#assert-see-nothing-in)
[assertCount](#assert-count)
[assertScript](#assert-script)
[assertSourceHas](#assert-source-has)
[assertSourceMissing](#assert-source-missing)
[assertSeeLink](#assert-see-link)
[assertDontSeeLink](#assert-dont-see-link)
[assertInputValue](#assert-input-value)
[assertInputValueIsNot](#assert-input-value-is-not)
[assertChecked](#assert-checked)
[assertNotChecked](#assert-not-checked)
[assertIndeterminate](#assert-indeterminate)
[assertRadioSelected](#assert-radio-selected)
[assertRadioNotSelected](#assert-radio-not-selected)
[assertSelected](#assert-selected)
[assertNotSelected](#assert-not-selected)
[assertSelectHasOptions](#assert-select-has-options)
[assertSelectMissingOptions](#assert-select-missing-options)
[assertSelectHasOption](#assert-select-has-option)
[assertSelectMissingOption](#assert-select-missing-option)
[assertValue](#assert-value)
[assertValueIsNot](#assert-value-is-not)
[assertAttribute](#assert-attribute)
[assertAttributeMissing](#assert-attribute-missing)
[assertAttributeContains](#assert-attribute-contains)
[assertAttributeDoesntContain](#assert-attribute-doesnt-contain)
[assertAriaAttribute](#assert-aria-attribute)
[assertDataAttribute](#assert-data-attribute)
[assertVisible](#assert-visible)
[assertPresent](#assert-present)
[assertNotPresent](#assert-not-present)
[assertMissing](#assert-missing)
[assertInputPresent](#assert-input-present)
[assertInputMissing](#assert-input-missing)
[assertDialogOpened](#assert-dialog-opened)
[assertEnabled](#assert-enabled)
[assertDisabled](#assert-disabled)
[assertButtonEnabled](#assert-button-enabled)
[assertButtonDisabled](#assert-button-disabled)
[assertFocused](#assert-focused)
[assertNotFocused](#assert-not-focused)
[assertAuthenticated](#assert-authenticated)
[assertGuest](#assert-guest)
[assertAuthenticatedAs](#assert-authenticated-as)
[assertVue](#assert-vue)
[assertVueIsNot](#assert-vue-is-not)
[assertVueContains](#assert-vue-contains)
[assertVueDoesntContain](#assert-vue-doesnt-contain)

</div>

<a id="assert-title" name="assert-title"></a>
#### assertTitle

断言页面标题与给定文本匹配：

```php
$browser->assertTitle($title);
```

<a id="assert-title-contains" name="assert-title-contains"></a>
#### assertTitleContains

断言页面标题包含给定文本：

```php
$browser->assertTitleContains($title);
```

<a id="assert-url-is" name="assert-url-is"></a>
#### assertUrlIs

断言当前 URL（不含查询字符串）与给定字符串匹配：

```php
$browser->assertUrlIs($url);
```

<a id="assert-scheme-is" name="assert-scheme-is"></a>
#### assertSchemeIs

断言当前 URL 协议（scheme）与给定协议匹配：

```php
$browser->assertSchemeIs($scheme);
```

<a id="assert-scheme-is-not" name="assert-scheme-is-not"></a>
#### assertSchemeIsNot

断言当前 URL 协议（scheme）与给定协议不匹配：

```php
$browser->assertSchemeIsNot($scheme);
```

<a id="assert-host-is" name="assert-host-is"></a>
#### assertHostIs

断言当前 URL 主机与给定主机匹配：

```php
$browser->assertHostIs($host);
```

<a id="assert-host-is-not" name="assert-host-is-not"></a>
#### assertHostIsNot

断言当前 URL 主机与给定主机不匹配：

```php
$browser->assertHostIsNot($host);
```

<a id="assert-port-is" name="assert-port-is"></a>
#### assertPortIs

断言当前 URL 端口与给定端口匹配：

```php
$browser->assertPortIs($port);
```

<a id="assert-port-is-not" name="assert-port-is-not"></a>
#### assertPortIsNot

断言当前 URL 端口与给定端口不匹配：

```php
$browser->assertPortIsNot($port);
```

<a id="assert-path-begins-with" name="assert-path-begins-with"></a>
#### assertPathBeginsWith

断言当前 URL 路径以给定路径开头：

```php
$browser->assertPathBeginsWith('/home');
```

<a id="assert-path-ends-with" name="assert-path-ends-with"></a>
#### assertPathEndsWith

断言当前 URL 路径以给定路径结尾：

```php
$browser->assertPathEndsWith('/home');
```

<a id="assert-path-contains" name="assert-path-contains"></a>
#### assertPathContains

断言当前 URL 路径包含给定路径：

```php
$browser->assertPathContains('/home');
```

<a id="assert-path-is" name="assert-path-is"></a>
#### assertPathIs

断言当前路径与给定路径匹配：

```php
$browser->assertPathIs('/home');
```

<a id="assert-path-is-not" name="assert-path-is-not"></a>
#### assertPathIsNot

断言当前路径与给定路径不匹配：

```php
$browser->assertPathIsNot('/home');
```

<a id="assert-route-is" name="assert-route-is"></a>
#### assertRouteIs

断言当前 URL 与给定[命名路由](/php/docs/13.x/routing#named-routes)的 URL 匹配：

```php
$browser->assertRouteIs($name, $parameters);
```

<a id="assert-query-string-has" name="assert-query-string-has"></a>
#### assertQueryStringHas

断言存在给定的查询字符串参数：

```php
$browser->assertQueryStringHas($name);
```

断言存在给定的查询字符串参数且具有给定值：

```php
$browser->assertQueryStringHas($name, $value);
```

<a id="assert-query-string-missing" name="assert-query-string-missing"></a>
#### assertQueryStringMissing

断言缺少给定的查询字符串参数：

```php
$browser->assertQueryStringMissing($name);
```

<a id="assert-fragment-is" name="assert-fragment-is"></a>
#### assertFragmentIs

断言 URL 当前的哈希片段与给定片段匹配：

```php
$browser->assertFragmentIs('anchor');
```

<a id="assert-fragment-begins-with" name="assert-fragment-begins-with"></a>
#### assertFragmentBeginsWith

断言 URL 当前的哈希片段以给定片段开头：

```php
$browser->assertFragmentBeginsWith('anchor');
```

<a id="assert-fragment-is-not" name="assert-fragment-is-not"></a>
#### assertFragmentIsNot

断言 URL 当前的哈希片段与给定片段不匹配：

```php
$browser->assertFragmentIsNot('anchor');
```

<a id="assert-has-cookie" name="assert-has-cookie"></a>
#### assertHasCookie

断言存在给定的加密 Cookie：

```php
$browser->assertHasCookie($name);
```

<a id="assert-has-plain-cookie" name="assert-has-plain-cookie"></a>
#### assertHasPlainCookie

断言存在给定的未加密 Cookie：

```php
$browser->assertHasPlainCookie($name);
```

<a id="assert-cookie-missing" name="assert-cookie-missing"></a>
#### assertCookieMissing

断言不存在给定的加密 Cookie：

```php
$browser->assertCookieMissing($name);
```

<a id="assert-plain-cookie-missing" name="assert-plain-cookie-missing"></a>
#### assertPlainCookieMissing

断言不存在给定的未加密 Cookie：

```php
$browser->assertPlainCookieMissing($name);
```

<a id="assert-cookie-value" name="assert-cookie-value"></a>
#### assertCookieValue

断言加密 Cookie 具有给定值：

```php
$browser->assertCookieValue($name, $value);
```

<a id="assert-plain-cookie-value" name="assert-plain-cookie-value"></a>
#### assertPlainCookieValue

断言未加密 Cookie 具有给定值：

```php
$browser->assertPlainCookieValue($name, $value);
```

<a id="assert-see" name="assert-see"></a>
#### assertSee

断言页面上存在给定文本：

```php
$browser->assertSee($text);
```

<a id="assert-dont-see" name="assert-dont-see"></a>
#### assertDontSee

断言页面上不存在给定文本：

```php
$browser->assertDontSee($text);
```

<a id="assert-see-in" name="assert-see-in"></a>
#### assertSeeIn

断言选择器内存在给定文本：

```php
$browser->assertSeeIn($selector, $text);
```

<a id="assert-dont-see-in" name="assert-dont-see-in"></a>
#### assertDontSeeIn

断言选择器内不存在给定文本：

```php
$browser->assertDontSeeIn($selector, $text);
```

<a id="assert-see-anything-in" name="assert-see-anything-in"></a>
#### assertSeeAnythingIn

断言选择器内存在任意文本：

```php
$browser->assertSeeAnythingIn($selector);
```

<a id="assert-see-nothing-in" name="assert-see-nothing-in"></a>
#### assertSeeNothingIn

断言选择器内不存在任何文本：

```php
$browser->assertSeeNothingIn($selector);
```

<a id="assert-count" name="assert-count"></a>
#### assertCount

断言匹配给定选择器的元素出现指定次数：

```php
$browser->assertCount($selector, $count);
```

<a id="assert-script" name="assert-script"></a>
#### assertScript

断言给定的 JavaScript 表达式求值为给定值：

```php
$browser->assertScript('window.isLoaded')
    ->assertScript('document.readyState', 'complete');
```

<a id="assert-source-has" name="assert-source-has"></a>
#### assertSourceHas

断言页面上存在给定的源代码：

```php
$browser->assertSourceHas($code);
```

<a id="assert-source-missing" name="assert-source-missing"></a>
#### assertSourceMissing

断言页面上不存在给定的源代码：

```php
$browser->assertSourceMissing($code);
```

<a id="assert-see-link" name="assert-see-link"></a>
#### assertSeeLink

断言页面上存在给定链接：

```php
$browser->assertSeeLink($linkText);
```

<a id="assert-dont-see-link" name="assert-dont-see-link"></a>
#### assertDontSeeLink

断言页面上不存在给定链接：

```php
$browser->assertDontSeeLink($linkText);
```

<a id="assert-input-value" name="assert-input-value"></a>
#### assertInputValue

断言给定输入字段具有给定值：

```php
$browser->assertInputValue($field, $value);
```

<a id="assert-input-value-is-not" name="assert-input-value-is-not"></a>
#### assertInputValueIsNot

断言给定输入字段不具有给定值：

```php
$browser->assertInputValueIsNot($field, $value);
```

<a id="assert-checked" name="assert-checked"></a>
#### assertChecked

断言给定复选框已选中：

```php
$browser->assertChecked($field);
```

<a id="assert-not-checked" name="assert-not-checked"></a>
#### assertNotChecked

断言给定复选框未选中：

```php
$browser->assertNotChecked($field);
```

<a id="assert-indeterminate" name="assert-indeterminate"></a>
#### assertIndeterminate

断言给定复选框处于不确定状态：

```php
$browser->assertIndeterminate($field);
```

<a id="assert-radio-selected" name="assert-radio-selected"></a>
#### assertRadioSelected

断言给定单选字段已选中：

```php
$browser->assertRadioSelected($field, $value);
```

<a id="assert-radio-not-selected" name="assert-radio-not-selected"></a>
#### assertRadioNotSelected

断言给定单选字段未选中：

```php
$browser->assertRadioNotSelected($field, $value);
```

<a id="assert-selected" name="assert-selected"></a>
#### assertSelected

断言给定下拉框已选中给定值：

```php
$browser->assertSelected($field, $value);
```

<a id="assert-not-selected" name="assert-not-selected"></a>
#### assertNotSelected

断言给定下拉框未选中给定值：

```php
$browser->assertNotSelected($field, $value);
```

<a id="assert-select-has-options" name="assert-select-has-options"></a>
#### assertSelectHasOptions

断言给定值数组可供选择：

```php
$browser->assertSelectHasOptions($field, $values);
```

<a id="assert-select-missing-options" name="assert-select-missing-options"></a>
#### assertSelectMissingOptions

断言给定值数组不可供选择：

```php
$browser->assertSelectMissingOptions($field, $values);
```

<a id="assert-select-has-option" name="assert-select-has-option"></a>
#### assertSelectHasOption

断言给定字段上可供选择给定值：

```php
$browser->assertSelectHasOption($field, $value);
```

<a id="assert-select-missing-option" name="assert-select-missing-option"></a>
#### assertSelectMissingOption

断言给定值不可供选择：

```php
$browser->assertSelectMissingOption($field, $value);
```

<a id="assert-value" name="assert-value"></a>
#### assertValue

断言匹配给定选择器的元素具有给定值：

```php
$browser->assertValue($selector, $value);
```

<a id="assert-value-is-not" name="assert-value-is-not"></a>
#### assertValueIsNot

断言匹配给定选择器的元素不具有给定值：

```php
$browser->assertValueIsNot($selector, $value);
```

<a id="assert-attribute" name="assert-attribute"></a>
#### assertAttribute

断言匹配给定选择器的元素在提供的属性中具有给定值：

```php
$browser->assertAttribute($selector, $attribute, $value);
```

<a id="assert-attribute-missing" name="assert-attribute-missing"></a>
#### assertAttributeMissing

断言匹配给定选择器的元素缺少提供的属性：

```php
$browser->assertAttributeMissing($selector, $attribute);
```

<a id="assert-attribute-contains" name="assert-attribute-contains"></a>
#### assertAttributeContains

断言匹配给定选择器的元素在提供的属性中包含给定值：

```php
$browser->assertAttributeContains($selector, $attribute, $value);
```

<a id="assert-attribute-doesnt-contain" name="assert-attribute-doesnt-contain"></a>
#### assertAttributeDoesntContain

断言匹配给定选择器的元素在提供的属性中不包含给定值：

```php
$browser->assertAttributeDoesntContain($selector, $attribute, $value);
```

<a id="assert-aria-attribute" name="assert-aria-attribute"></a>
#### assertAriaAttribute

断言匹配给定选择器的元素在提供的 aria 属性中具有给定值：

```php
$browser->assertAriaAttribute($selector, $attribute, $value);
```

例如，给定标记 `<button aria-label="Add"></button>`，你可以像这样对 `aria-label` 属性进行断言：

```php
$browser->assertAriaAttribute('button', 'label', 'Add');
```
<a id="assert-data-attribute" name="assert-data-attribute"></a>
#### assertDataAttribute

断言匹配给定选择器的元素在指定的 data 属性中具有给定值：

```php
$browser->assertDataAttribute($selector, $attribute, $value);
```

例如，给定标记 `<tr id="row-1" data-content="attendees"></tr>`，你可以像这样对 `data-content` 属性进行断言：

```php
$browser->assertDataAttribute('#row-1', 'content', 'attendees');
```

<a id="assert-visible" name="assert-visible"></a>
#### assertVisible

断言匹配给定选择器的元素是可见的：

```php
$browser->assertVisible($selector);
```

<a id="assert-present" name="assert-present"></a>
#### assertPresent

断言匹配给定选择器的元素存在于页面源码中：

```php
$browser->assertPresent($selector);
```

<a id="assert-not-present" name="assert-not-present"></a>
#### assertNotPresent

断言匹配给定选择器的元素不存在于页面源码中：

```php
$browser->assertNotPresent($selector);
```

<a id="assert-missing" name="assert-missing"></a>
#### assertMissing

断言匹配给定选择器的元素不可见：

```php
$browser->assertMissing($selector);
```

<a id="assert-input-present" name="assert-input-present"></a>
#### assertInputPresent

断言具有给定名称的输入框存在：

```php
$browser->assertInputPresent($name);
```

<a id="assert-input-missing" name="assert-input-missing"></a>
#### assertInputMissing

断言具有给定名称的输入框不存在于页面源码中：

```php
$browser->assertInputMissing($name);
```

<a id="assert-dialog-opened" name="assert-dialog-opened"></a>
#### assertDialogOpened

断言已打开包含给定消息的 JavaScript 对话框：

```php
$browser->assertDialogOpened($message);
```

<a id="assert-enabled" name="assert-enabled"></a>
#### assertEnabled

断言给定字段已启用：

```php
$browser->assertEnabled($field);
```

<a id="assert-disabled" name="assert-disabled"></a>
#### assertDisabled

断言给定字段已禁用：

```php
$browser->assertDisabled($field);
```

<a id="assert-button-enabled" name="assert-button-enabled"></a>
#### assertButtonEnabled

断言给定按钮已启用：

```php
$browser->assertButtonEnabled($button);
```

<a id="assert-button-disabled" name="assert-button-disabled"></a>
#### assertButtonDisabled

断言给定按钮已禁用：

```php
$browser->assertButtonDisabled($button);
```

<a id="assert-focused" name="assert-focused"></a>
#### assertFocused

断言给定字段已获得焦点：

```php
$browser->assertFocused($field);
```

<a id="assert-not-focused" name="assert-not-focused"></a>
#### assertNotFocused

断言给定字段未获得焦点：

```php
$browser->assertNotFocused($field);
```

<a id="assert-authenticated" name="assert-authenticated"></a>
#### assertAuthenticated

断言用户已通过身份验证：

```php
$browser->assertAuthenticated();
```

<a id="assert-guest" name="assert-guest"></a>
#### assertGuest

断言用户未通过身份验证：

```php
$browser->assertGuest();
```

<a id="assert-authenticated-as" name="assert-authenticated-as"></a>
#### assertAuthenticatedAs

断言用户已作为给定用户通过身份验证：

```php
$browser->assertAuthenticatedAs($user);
```

<a id="assert-vue" name="assert-vue"></a>
#### assertVue

Dusk 甚至允许你对 [Vue 组件](https://vuejs.org) 数据的状态进行断言。例如，假设你的应用包含以下 Vue 组件：

```js
// HTML...

<profile dusk="profile-component"></profile>

// Component Definition...

Vue.component('profile', {
    template: '<div>{{ user.name }}</div>',

    data: function () {
        return {
            user: {
                name: 'Taylor'
            }
        };
    }
});
```

你可以像这样对 Vue 组件的状态进行断言：

```php tab=Pest
test('vue', function () {
    $this->browse(function (Browser $browser) {
        $browser->visit('/')
            ->assertVue('user.name', 'Taylor', '@profile-component');
    });
});
```

```php tab=PHPUnit
/**
 * A basic Vue test example.
 */
public function test_vue(): void
{
    $this->browse(function (Browser $browser) {
        $browser->visit('/')
            ->assertVue('user.name', 'Taylor', '@profile-component');
    });
}
```

<a id="assert-vue-is-not" name="assert-vue-is-not"></a>
#### assertVueIsNot

断言给定的 Vue 组件数据属性不匹配给定值：

```php
$browser->assertVueIsNot($property, $value, $componentSelector = null);
```

<a id="assert-vue-contains" name="assert-vue-contains"></a>
#### assertVueContains

断言给定的 Vue 组件数据属性是一个数组且包含给定值：

```php
$browser->assertVueContains($property, $value, $componentSelector = null);
```

<a id="assert-vue-doesnt-contain" name="assert-vue-doesnt-contain"></a>
#### assertVueDoesntContain

断言给定的 Vue 组件数据属性是一个数组且不包含给定值：

```php
$browser->assertVueDoesntContain($property, $value, $componentSelector = null);
```

<a id="pages" name="pages"></a>
## 页面

有时，测试需要按顺序执行多个复杂操作。这可能会使你的测试更难阅读和理解。Dusk 页面（Pages）允许你定义富有表现力的操作，之后只需通过单个方法即可在指定页面上执行这些操作。页面还允许你为整个应用或单个页面定义常用选择器的快捷方式。

<a id="generating-pages" name="generating-pages"></a>
### 生成页面

要生成页面对象，请执行 `dusk:page` Artisan 命令。所有页面对象都将放置在应用的 `tests/Browser/Pages` 目录中：

```shell
php artisan dusk:page Login
```

<a id="configuring-pages" name="configuring-pages"></a>
### 配置页面

默认情况下，页面有三个方法：`url`、`assert` 和 `elements`。我们现在将讨论 `url` 和 `assert` 方法。`elements` 方法将在[下文更详细地讨论](#shorthand-selectors)。

<a id="the-url-method" name="the-url-method"></a>
#### `url` 方法

`url` 方法应返回表示该页面的 URL 路径。Dusk 在浏览器中导航到该页面时将使用此 URL：

```php
/**
 * Get the URL for the page.
 */
public function url(): string
{
    return '/login';
}
```

<a id="the-assert-method" name="the-assert-method"></a>
#### `assert` 方法

`assert` 方法可以执行任何必要的断言，以验证浏览器确实位于指定页面上。实际上并不一定非要在此方法中放置任何内容；不过，如果你愿意，可以自由编写这些断言。在导航到该页面时，这些断言将自动运行：

```php
/**
 * Assert that the browser is on the page.
 */
public function assert(Browser $browser): void
{
    $browser->assertPathIs($this->url());
}
```

<a id="navigating-to-pages" name="navigating-to-pages"></a>
### 导航到页面

一旦定义了页面，你就可以使用 `visit` 方法导航到它：

```php
use Tests\Browser\Pages\Login;

$browser->visit(new Login);
```

有时你可能已经位于某个页面上，需要将页面的选择器和方法“加载”到当前测试上下文中。这在点击按钮并被重定向到指定页面（而未显式导航到该页面）时很常见。在这种情况下，你可以使用 `on` 方法来加载该页面：

```php
use Tests\Browser\Pages\CreatePlaylist;

$browser->visit('/dashboard')
    ->clickLink('Create Playlist')
    ->on(new CreatePlaylist)
    ->assertSee('@create');
```

<a id="shorthand-selectors" name="shorthand-selectors"></a>
### 快捷选择器

页面类中的 `elements` 方法允许你为页面上的任何 CSS 选择器定义快速、易记的快捷方式。例如，让我们为应用登录页面的“email”输入字段定义一个快捷方式：

```php
/**
 * Get the element shortcuts for the page.
 *
 * @return array<string, string>
 */
public function elements(): array
{
    return [
        '@email' => 'input[name=email]',
    ];
}
```

定义快捷方式后，你可以在通常使用完整 CSS 选择器的任何位置使用该快捷选择器：

```php
$browser->type('@email', 'taylor@laravel.com');
```

<a id="global-shorthand-selectors" name="global-shorthand-selectors"></a>
#### 全局快捷选择器

安装 Dusk 后，一个基础 `Page` 类将被放置在你的 `tests/Browser/Pages` 目录中。该类包含一个 `siteElements` 方法，可用于定义在整个应用的所有页面上都可用的全局快捷选择器：

```php
/**
 * Get the global element shortcuts for the site.
 *
 * @return array<string, string>
 */
public static function siteElements(): array
{
    return [
        '@element' => '#selector',
    ];
}
```

<a id="page-methods" name="page-methods"></a>
### 页面方法

除了页面上定义的默认方法外，你还可以定义可在整个测试中使用的其他方法。例如，假设我们正在构建一个音乐管理应用。应用某个页面的常见操作可能是创建播放列表。与其在每个测试中重复编写创建播放列表的逻辑，不如在页面类中定义一个 `createPlaylist` 方法：

```php
<?php

namespace Tests\Browser\Pages;

use Laravel\Dusk\Browser;
use Laravel\Dusk\Page;

class Dashboard extends Page
{
    // Other page methods...

    /**
     * Create a new playlist.
     */
    public function createPlaylist(Browser $browser, string $name): void
    {
        $browser->type('name', $name)
            ->check('share')
            ->press('Create Playlist');
    }
}
```

定义该方法后，你可以在任何使用该页面的测试中使用它。浏览器实例将自动作为第一个参数传递给自定义页面方法：

```php
use Tests\Browser\Pages\Dashboard;

$browser->visit(new Dashboard)
    ->createPlaylist('My Playlist')
    ->assertSee('My Playlist');
```

<a id="components" name="components"></a>
## 组件

组件类似于 Dusk 的“页面对象”，但专门用于在整个应用中复用的 UI 和功能片段，例如导航栏或通知窗口。因此，组件不绑定到特定的 URL。

<a id="generating-components" name="generating-components"></a>
### 生成组件

要生成组件，请执行 `dusk:component` Artisan 命令。新组件将放置在 `tests/Browser/Components` 目录中：

```shell
php artisan dusk:component DatePicker
```

如上所示，“日期选择器”是一个可能存在于应用多个不同页面上的组件示例。在测试套件的数十个测试中手动编写选择日期的浏览器自动化逻辑可能会变得非常繁琐。相反，我们可以定义一个 Dusk 组件来表示日期选择器，从而将该逻辑封装在组件内：

```php
<?php

namespace Tests\Browser\Components;

use Laravel\Dusk\Browser;
use Laravel\Dusk\Component as BaseComponent;

class DatePicker extends BaseComponent
{
    /**
     * Get the root selector for the component.
     */
    public function selector(): string
    {
        return '.date-picker';
    }

    /**
     * Assert that the browser page contains the component.
     */
    public function assert(Browser $browser): void
    {
        $browser->assertVisible($this->selector());
    }

    /**
     * Get the element shortcuts for the component.
     *
     * @return array<string, string>
     */
    public function elements(): array
    {
        return [
            '@date-field' => 'input.datepicker-input',
            '@year-list' => 'div > div.datepicker-years',
            '@month-list' => 'div > div.datepicker-months',
            '@day-list' => 'div > div.datepicker-days',
        ];
    }

    /**
     * Select the given date.
     */
    public function selectDate(Browser $browser, int $year, int $month, int $day): void
    {
        $browser->click('@date-field')
            ->within('@year-list', function (Browser $browser) use ($year) {
                $browser->click($year);
            })
            ->within('@month-list', function (Browser $browser) use ($month) {
                $browser->click($month);
            })
            ->within('@day-list', function (Browser $browser) use ($day) {
                $browser->click($day);
            });
    }
}
```

<a id="using-components" name="using-components"></a>
### 使用组件

定义组件后，我们就可以在任何测试中轻松地在日期选择器内选择日期。而且，如果选择日期所需的逻辑发生变化，我们只需更新该组件即可：

```php tab=Pest
<?php

use Illuminate\Foundation\Testing\DatabaseMigrations;
use Tests\Browser\Components\DatePicker;

pest()->use(DatabaseMigrations::class);

test('basic example', function () {
    $this->browse(function (Browser $browser) {
        $browser->visit('/')
            ->within(new DatePicker, function (Browser $browser) {
                $browser->selectDate(2019, 1, 30);
            })
            ->assertSee('January');
    });
});
```

```php tab=PHPUnit
<?php

namespace Tests\Browser;

use Illuminate\Foundation\Testing\DatabaseMigrations;
use Laravel\Dusk\Browser;
use Tests\Browser\Components\DatePicker;
use Tests\DuskTestCase;

class ExampleTest extends DuskTestCase
{
    /**
     * A basic component test example.
     */
    public function test_basic_example(): void
    {
        $this->browse(function (Browser $browser) {
            $browser->visit('/')
                ->within(new DatePicker, function (Browser $browser) {
                    $browser->selectDate(2019, 1, 30);
                })
                ->assertSee('January');
        });
    }
}
```

`component` 方法可用于检索作用域限定为给定组件的浏览器实例：

```php
$datePicker = $browser->component(new DatePickerComponent);

$datePicker->selectDate(2019, 1, 30);

$datePicker->assertSee('January');
```

<a id="continuous-integration" name="continuous-integration"></a>
## 持续集成

> [!WARNING]
> 大多数 Dusk 持续集成配置都期望你的 Laravel 应用使用内置的 PHP 开发服务器在 8000 端口上运行。因此，在继续之前，你应确保持续集成环境中的 `APP_URL` 环境变量值为 `http://127.0.0.1:8000`。

<a id="running-tests-on-heroku-ci" name="running-tests-on-heroku-ci"></a>
### Heroku CI

要在 [Heroku CI](https://www.heroku.com/continuous-integration) 上运行 Dusk 测试，请将以下 Google Chrome buildpack 和脚本添加到你的 Heroku `app.json` 文件中：

```json
{
  "environments": {
    "test": {
      "buildpacks": [
        { "url": "heroku/php" },
        { "url": "https://github.com/heroku/heroku-buildpack-chrome-for-testing" }
      ],
      "scripts": {
        "test-setup": "cp .env.testing .env",
        "test": "nohup bash -c './vendor/laravel/dusk/bin/chromedriver-linux --port=9515 > /dev/null 2>&1 &' && nohup bash -c 'php artisan serve --no-reload > /dev/null 2>&1 &' && php artisan dusk"
      }
    }
  }
}
```

<a id="running-tests-on-travis-ci" name="running-tests-on-travis-ci"></a>
### Travis CI

要在 [Travis CI](https://travis-ci.org) 上运行 Dusk 测试，请使用以下 `.travis.yml` 配置。由于 Travis CI 不是图形界面环境，我们需要采取一些额外步骤来启动 Chrome 浏览器。此外，我们将使用 `php artisan serve` 来启动 PHP 内置的 Web 服务器：

```yaml
language: php

php:
  - 8.2

addons:
  chrome: stable

install:
  - cp .env.testing .env
  - travis_retry composer install --no-interaction --prefer-dist
  - php artisan key:generate
  - php artisan dusk:chrome-driver

before_script:
  - google-chrome-stable --headless --disable-gpu --remote-debugging-port=9222 http://localhost &
  - php artisan serve --no-reload &

script:
  - php artisan dusk
```

<a id="running-tests-on-github-actions" name="running-tests-on-github-actions"></a>
### GitHub Actions

如果你使用 [GitHub Actions](https://github.com/features/actions) 运行 Dusk 测试，可以使用以下配置文件作为起点。与 TravisCI 一样，我们将使用 `php artisan serve` 命令来启动 PHP 内置的 Web 服务器：

```yaml
name: CI
on: [push]
jobs:

  dusk-php:
    runs-on: ubuntu-latest
    env:
      APP_URL: "http://127.0.0.1:8000"
      DB_USERNAME: root
      DB_PASSWORD: root
      MAIL_MAILER: log
    steps:
      - uses: actions/checkout@v5
      - name: Prepare The Environment
        run: cp .env.example .env
      - name: Create Database
        run: |
          sudo systemctl start mysql
          mysql --user="root" --password="root" -e "CREATE DATABASE \`my-database\` character set UTF8mb4 collate utf8mb4_bin;"
      - name: Install Composer Dependencies
        run: composer install --no-progress --prefer-dist --optimize-autoloader
      - name: Generate Application Key
        run: php artisan key:generate
      - name: Upgrade Chrome Driver
        run: php artisan dusk:chrome-driver --detect
      - name: Start Chrome Driver
        run: ./vendor/laravel/dusk/bin/chromedriver-linux --port=9515 &
      - name: Run Laravel Server
        run: php artisan serve --no-reload &
      - name: Run Dusk Tests
        run: php artisan dusk
      - name: Upload Screenshots
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: screenshots
          path: tests/Browser/screenshots
      - name: Upload Console Logs
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: console
          path: tests/Browser/console
```

<a id="running-tests-on-chipper-ci" name="running-tests-on-chipper-ci"></a>
### Chipper CI

如果你使用 [Chipper CI](https://chipperci.com) 运行 Dusk 测试，可以使用以下配置文件作为起点。我们将使用 PHP 内置服务器来运行 Laravel，以便监听请求：

```yaml
# file .chipperci.yml
version: 1

environment:
  php: 8.2
  node: 16

# Include Chrome in the build environment
services:
  - dusk

# Build all commits
on:
   push:
      branches: .*

pipeline:
  - name: Setup
    cmd: |
      cp -v .env.example .env
      composer install --no-interaction --prefer-dist --optimize-autoloader
      php artisan key:generate

      # Create a dusk env file, ensuring APP_URL uses BUILD_HOST
      cp -v .env .env.dusk.ci
      sed -i "s@APP_URL=.*@APP_URL=http://$BUILD_HOST:8000@g" .env.dusk.ci

  - name: Compile Assets
    cmd: |
      npm ci --no-audit
      npm run build

  - name: Browser Tests
    cmd: |
      php -S [::0]:8000 -t public 2>server.log &
      sleep 2
      php artisan dusk:chrome-driver $CHROME_DRIVER
      php artisan dusk --env=ci
```

要了解有关在 Chipper CI 上运行 Dusk 测试（包括如何使用数据库）的更多信息，请参阅 [Chipper CI 官方文档](https://chipperci.com/docs/testing/laravel-dusk-new/)。
