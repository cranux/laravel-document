# 本地化

- [简介](#introduction)
    - [发布语言文件](#publishing-the-language-files)
    - [配置语言环境](#configuring-the-locale)
    - [复数化语言](#pluralization-language)
- [定义翻译字符串](#defining-translation-strings)
    - [使用短键](#using-short-keys)
    - [将翻译字符串作为键](#using-translation-strings-as-keys)
- [获取翻译字符串](#retrieving-translation-strings)
    - [替换翻译字符串中的参数](#replacing-parameters-in-translation-strings)
    - [复数化](#pluralization)
- [覆盖扩展包语言文件](#overriding-package-language-files)

<a id="introduction" name="introduction"></a>
## 简介

> [!NOTE]
> 默认情况下，Laravel 应用骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件，可以通过 `lang:publish` Artisan 命令来发布它们。

Laravel 的本地化功能提供了一种便捷的方式来获取不同语言的字符串，使你能够轻松地在应用中支持多种语言。

Laravel 提供了两种管理翻译字符串的方式。第一种是将语言字符串存储在应用 `lang` 目录下的文件中。在此目录下，可以为应用支持的每种语言创建对应的子目录。这也是 Laravel 用来管理内置功能（如验证错误消息）翻译字符串的方式：

```text
/lang
    /en
        messages.php
    /es
        messages.php
```

另一种方式是将翻译字符串定义在放置在 `lang` 目录中的 JSON 文件里。采用这种方式时，你的应用支持的每种语言都会在该目录下有一个对应的 JSON 文件。对于包含大量可翻译字符串的应用，推荐使用这种方式：

```text
/lang
    en.json
    es.json
```

我们将在本文档中详细讨论管理翻译字符串的这两种方式。

<a id="publishing-the-language-files" name="publishing-the-language-files"></a>
### 发布语言文件

默认情况下，Laravel 应用骨架不包含 `lang` 目录。如果你想自定义 Laravel 的语言文件或创建自己的语言文件，应当通过 `lang:publish` Artisan 命令来生成 `lang` 目录脚手架。`lang:publish` 命令会在你的应用中创建 `lang` 目录，并发布 Laravel 使用的默认语言文件集：

```shell
php artisan lang:publish
```

<a id="configuring-the-locale" name="configuring-the-locale"></a>
### 配置语言环境

应用的默认语言存储在 `config/app.php` 配置文件的 `locale` 配置选项中，通常使用 `APP_LOCALE` 环境变量进行设置。你可以根据应用的需要自由修改该值。

你还可以配置「回退语言」，当默认语言不包含指定的翻译字符串时，将使用该回退语言。与默认语言一样，回退语言也在 `config/app.php` 配置文件中配置，其值通常通过 `APP_FALLBACK_LOCALE` 环境变量来设置。

你可以在运行时使用 `App` 门面提供的 `setLocale` 方法为单个 HTTP 请求修改默认语言：

```php
use Illuminate\Support\Facades\App;

Route::get('/greeting/{locale}', function (string $locale) {
    if (! in_array($locale, ['en', 'es', 'fr'])) {
        abort(400);
    }

    App::setLocale($locale);

    // ...
});
```

<a id="determining-the-current-locale" name="determining-the-current-locale"></a>
#### 确定当前语言环境

你可以使用 `App` 门面上的 `currentLocale` 和 `isLocale` 方法来确定当前的语言环境，或检查当前语言环境是否为给定值：

```php
use Illuminate\Support\Facades\App;

$locale = App::currentLocale();

if (App::isLocale('en')) {
    // ...
}
```

<a id="pluralization-language" name="pluralization-language"></a>
### 复数化语言

<div class="code-list-no-flex-break">

你可以指示 Eloquent 以及框架其他部分用来将单数字符串转换为复数字符串的 Laravel「复数化器」使用英语以外的语言。这可以通过在你应用的某个服务提供者的 `boot` 方法中调用 `useLanguage` 方法来实现。复数化器当前支持的语言有：`french`、`norwegian-bokmal`、`portuguese`、`spanish` 和 `turkish`：

</div>

```php
use Illuminate\Support\Pluralizer;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Pluralizer::useLanguage('spanish');

    // ...
}
```

> [!WARNING]
> 如果你自定义了复数化器的语言，应该显式定义你的 Eloquent 模型的[数据表名](/php/docs/13.x/eloquent#table-names)。

<a id="defining-translation-strings" name="defining-translation-strings"></a>
## 定义翻译字符串

<a id="using-short-keys" name="using-short-keys"></a>
### 使用短键

通常，翻译字符串存储在 `lang` 目录下的文件中。在此目录下，应当为你的应用支持的每种语言设置一个子目录。这也是 Laravel 用来管理内置功能（如验证错误消息）翻译字符串的方式：

```text
/lang
    /en
        messages.php
    /es
        messages.php
```

所有语言文件都会返回一个键值对字符串数组。例如：

```php
<?php

// lang/en/messages.php

return [
    'welcome' => 'Welcome to our application!',
];
```

> [!WARNING]
> 对于因地区而异的语言，你应该按照 ISO 15897 标准来命名语言目录。例如，英式英语应当使用 "en_GB"，而不是 "en-gb"。

<a id="using-translation-strings-as-keys" name="using-translation-strings-as-keys"></a>
### 将翻译字符串作为键

对于拥有大量可翻译字符串的应用而言，用「短键」来定义每一个字符串，在视图中引用这些键时可能会变得令人困惑，而且不断为应用支持的每个翻译字符串发明新键也很繁琐。

因此，Laravel 也支持使用字符串的「默认」翻译作为键来定义翻译字符串。使用翻译字符串作为键的语言文件以 JSON 文件的形式存储在 `lang` 目录中。例如，如果你的应用有西班牙语翻译，你应该创建一个 `lang/es.json` 文件：

```json
{
    "I love programming.": "Me encanta programar."
}
```

#### 键 / 文件冲突

你不应该定义与其他翻译文件名相冲突的翻译字符串键。例如，在存在 `nl/action.php` 文件但不存在 `nl.json` 文件的情况下，为 "NL" 语言环境翻译 `__('Action')`，会导致翻译器返回 `nl/action.php` 的全部内容。

<a id="retrieving-translation-strings" name="retrieving-translation-strings"></a>
## 获取翻译字符串

你可以使用 `__` 辅助函数从语言文件中获取翻译字符串。如果你使用「短键」来定义翻译字符串，则应使用「点」语法将包含该键的文件名和键名本身传递给 `__` 函数。例如，让我们从 `lang/en/messages.php` 语言文件中获取 `welcome` 翻译字符串：

```php
echo __('messages.welcome');
```

如果指定的翻译字符串不存在，`__` 函数将返回该翻译字符串的键。因此，使用上面的示例时，如果该翻译字符串不存在，`__` 函数将返回 `messages.welcome`。

如果你将[默认翻译字符串作为翻译键](#using-translation-strings-as-keys)，则应将字符串的默认翻译传递给 `__` 函数：

```php
echo __('I love programming.');
```

同样，如果翻译字符串不存在，`__` 函数将返回传给它的翻译字符串键。

如果你正在使用 [Blade 模板引擎](/php/docs/13.x/blade)，可以使用 `{{ }}` 输出语法来显示翻译字符串：

```blade
{{ __('messages.welcome') }}
```

<a id="replacing-parameters-in-translation-strings" name="replacing-parameters-in-translation-strings"></a>
### 替换翻译字符串中的参数

如果需要，你可以在翻译字符串中定义占位符。所有占位符都以 `:` 为前缀。例如，你可以定义一个带有名称占位符的欢迎消息：

```php
'welcome' => 'Welcome, :name',
```

要在获取翻译字符串时替换占位符，可以将替换数组作为第二个参数传递给 `__` 函数：

```php
echo __('messages.welcome', ['name' => 'dayle']);
```

如果你的占位符全部是大写字母，或者只有首字母大写，那么翻译后的值也会相应地进行大写处理：

```php
'welcome' => 'Welcome, :NAME', // Welcome, DAYLE
'goodbye' => 'Goodbye, :Name', // Goodbye, Dayle
```

<a id="object-replacement-formatting" name="object-replacement-formatting"></a>
#### 对象替换格式化

如果你尝试将对象作为翻译占位符传入，将会调用该对象的 `__toString` 方法。[__toString](https://www.php.net/manual/en/language.oop5.magic.php#object.tostring) 方法是 PHP 内置的「魔术方法」之一。不过，有时你可能无法控制某个类的 `__toString` 方法，例如当你交互的类属于第三方库时。

在这些情况下，Laravel 允许你为该特定类型的对象注册一个自定义格式化处理器。为此，你应该调用翻译器的 `stringable` 方法。`stringable` 方法接受一个闭包，该闭包应对其负责格式化的对象类型进行类型提示。通常，`stringable` 方法应在应用的 `AppServiceProvider` 类的 `boot` 方法中调用：

```php
use Illuminate\Support\Facades\Lang;
use Money\Money;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Lang::stringable(function (Money $money) {
        return $money->formatTo('en_GB');
    });
}
```

<a id="pluralization" name="pluralization"></a>
### 复数化

复数化是一个复杂的问题，因为不同的语言有各种复杂的复数规则；不过，Laravel 可以根据你定义的复数规则帮助你以不同方式翻译字符串。使用 `|` 字符，你可以区分字符串的单数和复数形式：

```php
'apples' => 'There is one apple|There are many apples',
```

当然，在[将翻译字符串作为键](#using-translation-strings-as-keys)时也同样支持复数化：

```json
{
    "There is one apple|There are many apples": "Hay una manzana|Hay muchas manzanas"
}
```

你甚至可以创建更复杂的复数化规则，为多个数值范围指定翻译字符串：

```php
'apples' => '{0} There are none|[1,19] There are some|[20,*] There are many',
```

定义了带有复数化选项的翻译字符串后，你可以使用 `trans_choice` 函数来获取给定「数量」对应的文本。在此示例中，由于数量大于 1，因此返回翻译字符串的复数形式：

```php
echo trans_choice('messages.apples', 10);
```

你也可以在复数化字符串中定义占位符属性。可以通过将数组作为第三个参数传递给 `trans_choice` 函数来替换这些占位符：

```php
'minutes_ago' => '{1} :value minute ago|[2,*] :value minutes ago',

echo trans_choice('time.minutes_ago', 5, ['value' => 5]);
```

如果你想显示传递给 `trans_choice` 函数的整数值，可以使用内置的 `:count` 占位符：

```php
'apples' => '{0} There are none|{1} There is one|[2,*] There are :count',
```

<a id="overriding-package-language-files" name="overriding-package-language-files"></a>
## 覆盖扩展包语言文件

一些扩展包可能会自带语言文件。无需修改扩展包的核心文件来调整这些文本，你可以通过将文件放置在 `lang/vendor/{package}/{locale}` 目录中来覆盖它们。

因此，例如，如果你需要为名为 `skyrim/hearthfire` 的扩展包覆盖 `messages.php` 中的英语翻译字符串，你应该将语言文件放在：`lang/vendor/hearthfire/en/messages.php`。在这个文件中，你只需定义你希望覆盖的翻译字符串。任何未被覆盖的翻译字符串仍将从扩展包的原始语言文件中加载。
