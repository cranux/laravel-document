# 字符串

- [简介](#introduction)
- [可用方法](#available-methods)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 提供了多种用于处理字符串值的函数。其中许多函数由框架自身使用；不过，如果你觉得方便，也可以在自己的应用中自由使用它们。

<a id="available-methods" name="available-methods"></a>
## 可用方法

<a id="strings-method-list" name="strings-method-list"></a>
### 字符串

<div class="collection-method-list" markdown="1">

[\__](#method-__)
[class_basename](#method-class-basename)
[e](#method-e)
[preg_replace_array](#method-preg-replace-array)
[Str::after](#method-str-after)
[Str::afterLast](#method-str-after-last)
[Str::apa](#method-str-apa)
[Str::ascii](#method-str-ascii)
[Str::before](#method-str-before)
[Str::beforeLast](#method-str-before-last)
[Str::between](#method-str-between)
[Str::betweenFirst](#method-str-between-first)
[Str::camel](#method-camel-case)
[Str::charAt](#method-char-at)
[Str::chopStart](#method-str-chop-start)
[Str::chopEnd](#method-str-chop-end)
[Str::contains](#method-str-contains)
[Str::containsAll](#method-str-contains-all)
[Str::counted](#method-str-counted)
[Str::doesntContain](#method-str-doesnt-contain)
[Str::doesntEndWith](#method-str-doesnt-end-with)
[Str::doesntStartWith](#method-str-doesnt-start-with)
[Str::deduplicate](#method-deduplicate)
[Str::endsWith](#method-ends-with)
[Str::excerpt](#method-excerpt)
[Str::finish](#method-str-finish)
[Str::fromBase64](#method-str-from-base64)
[Str::headline](#method-str-headline)
[Str::initials](#method-str-initials)
[Str::inlineMarkdown](#method-str-inline-markdown)
[Str::is](#method-str-is)
[Str::isAscii](#method-str-is-ascii)
[Str::isJson](#method-str-is-json)
[Str::isUlid](#method-str-is-ulid)
[Str::isUrl](#method-str-is-url)
[Str::isUuid](#method-str-is-uuid)
[Str::kebab](#method-kebab-case)
[Str::lcfirst](#method-str-lcfirst)
[Str::length](#method-str-length)
[Str::limit](#method-str-limit)
[Str::lower](#method-str-lower)
[Str::markdown](#method-str-markdown)
[Str::mask](#method-str-mask)
[Str::match](#method-str-match)
[Str::matchAll](#method-str-match-all)
[Str::isMatch](#method-str-is-match)
[Str::orderedUuid](#method-str-ordered-uuid)
[Str::padBoth](#method-str-padboth)
[Str::padLeft](#method-str-padleft)
[Str::padRight](#method-str-padright)
[Str::password](#method-str-password)
[Str::plural](#method-str-plural)
[Str::pluralStudly](#method-str-plural-studly)
[Str::position](#method-str-position)
[Str::random](#method-str-random)
[Str::remove](#method-str-remove)
[Str::repeat](#method-str-repeat)
[Str::replace](#method-str-replace)
[Str::replaceArray](#method-str-replace-array)
[Str::replaceFirst](#method-str-replace-first)
[Str::replaceLast](#method-str-replace-last)
[Str::replaceMatches](#method-str-replace-matches)
[Str::replaceStart](#method-str-replace-start)
[Str::replaceEnd](#method-str-replace-end)
[Str::reverse](#method-str-reverse)
[Str::singular](#method-str-singular)
[Str::slug](#method-str-slug)
[Str::snake](#method-snake-case)
[Str::squish](#method-str-squish)
[Str::start](#method-str-start)
[Str::startsWith](#method-starts-with)
[Str::studly](#method-studly-case)
[Str::substr](#method-str-substr)
[Str::substrCount](#method-str-substrcount)
[Str::substrReplace](#method-str-substrreplace)
[Str::swap](#method-str-swap)
[Str::take](#method-take)
[Str::title](#method-title-case)
[Str::toBase64](#method-str-to-base64)
[Str::transliterate](#method-str-transliterate)
[Str::trim](#method-str-trim)
[Str::ltrim](#method-str-ltrim)
[Str::rtrim](#method-str-rtrim)
[Str::ucfirst](#method-str-ucfirst)
[Str::ucsplit](#method-str-ucsplit)
[Str::ucwords](#method-str-ucwords)
[Str::upper](#method-str-upper)
[Str::ulid](#method-str-ulid)
[Str::unwrap](#method-str-unwrap)
[Str::uuid](#method-str-uuid)
[Str::uuid7](#method-str-uuid7)
[Str::wordCount](#method-str-word-count)
[Str::wordWrap](#method-str-word-wrap)
[Str::words](#method-str-words)
[Str::wrap](#method-str-wrap)
[str](#method-str)
[trans](#method-trans)
[trans_choice](#method-trans-choice)

</div>

<a id="fluent-strings-method-list" name="fluent-strings-method-list"></a>
### 流式字符串

<div class="collection-method-list" markdown="1">

[after](#method-fluent-str-after)
[afterLast](#method-fluent-str-after-last)
[apa](#method-fluent-str-apa)
[append](#method-fluent-str-append)
[ascii](#method-fluent-str-ascii)
[basename](#method-fluent-str-basename)
[before](#method-fluent-str-before)
[beforeLast](#method-fluent-str-before-last)
[between](#method-fluent-str-between)
[betweenFirst](#method-fluent-str-between-first)
[camel](#method-fluent-str-camel)
[charAt](#method-fluent-str-char-at)
[classBasename](#method-fluent-str-class-basename)
[chopStart](#method-fluent-str-chop-start)
[chopEnd](#method-fluent-str-chop-end)
[contains](#method-fluent-str-contains)
[containsAll](#method-fluent-str-contains-all)
[counted](#method-fluent-str-counted)
[decrypt](#method-fluent-str-decrypt)
[deduplicate](#method-fluent-str-deduplicate)
[dirname](#method-fluent-str-dirname)
[doesntContain](#method-fluent-str-doesnt-contain)
[doesntEndWith](#method-fluent-str-doesnt-end-with)
[doesntStartWith](#method-fluent-str-doesnt-start-with)
[encrypt](#method-fluent-str-encrypt)
[endsWith](#method-fluent-str-ends-with)
[exactly](#method-fluent-str-exactly)
[excerpt](#method-fluent-str-excerpt)
[explode](#method-fluent-str-explode)
[finish](#method-fluent-str-finish)
[fromBase64](#method-fluent-str-from-base64)
[hash](#method-fluent-str-hash)
[headline](#method-fluent-str-headline)
[initials](#method-fluent-str-initials)
[inlineMarkdown](#method-fluent-str-inline-markdown)
[is](#method-fluent-str-is)
[isAscii](#method-fluent-str-is-ascii)
[isBlank](#method-fluent-str-is-blank)
[isNotBlank](#method-fluent-str-is-not-blank)
[isEmpty](#method-fluent-str-is-empty)
[isNotEmpty](#method-fluent-str-is-not-empty)
[isJson](#method-fluent-str-is-json)
[isUlid](#method-fluent-str-is-ulid)
[isUrl](#method-fluent-str-is-url)
[isUuid](#method-fluent-str-is-uuid)
[kebab](#method-fluent-str-kebab)
[lcfirst](#method-fluent-str-lcfirst)
[length](#method-fluent-str-length)
[limit](#method-fluent-str-limit)
[lower](#method-fluent-str-lower)
[markdown](#method-fluent-str-markdown)
[mask](#method-fluent-str-mask)
[match](#method-fluent-str-match)
[matchAll](#method-fluent-str-match-all)
[isMatch](#method-fluent-str-is-match)
[newLine](#method-fluent-str-new-line)
[padBoth](#method-fluent-str-padboth)
[padLeft](#method-fluent-str-padleft)
[padRight](#method-fluent-str-padright)
[pipe](#method-fluent-str-pipe)
[plural](#method-fluent-str-plural)
[position](#method-fluent-str-position)
[prepend](#method-fluent-str-prepend)
[remove](#method-fluent-str-remove)
[repeat](#method-fluent-str-repeat)
[replace](#method-fluent-str-replace)
[replaceArray](#method-fluent-str-replace-array)
[replaceFirst](#method-fluent-str-replace-first)
[replaceLast](#method-fluent-str-replace-last)
[replaceMatches](#method-fluent-str-replace-matches)
[replaceStart](#method-fluent-str-replace-start)
[replaceEnd](#method-fluent-str-replace-end)
[scan](#method-fluent-str-scan)
[singular](#method-fluent-str-singular)
[slug](#method-fluent-str-slug)
[snake](#method-fluent-str-snake)
[split](#method-fluent-str-split)
[squish](#method-fluent-str-squish)
[start](#method-fluent-str-start)
[startsWith](#method-fluent-str-starts-with)
[stripTags](#method-fluent-str-strip-tags)
[studly](#method-fluent-str-studly)
[substr](#method-fluent-str-substr)
[substrReplace](#method-fluent-str-substrreplace)
[swap](#method-fluent-str-swap)
[take](#method-fluent-str-take)
[tap](#method-fluent-str-tap)
[test](#method-fluent-str-test)
[title](#method-fluent-str-title)
[toBase64](#method-fluent-str-to-base64)
[toHtmlString](#method-fluent-str-to-html-string)
[toUri](#method-fluent-str-to-uri)
[transliterate](#method-fluent-str-transliterate)
[trim](#method-fluent-str-trim)
[ltrim](#method-fluent-str-ltrim)
[rtrim](#method-fluent-str-rtrim)
[ucfirst](#method-fluent-str-ucfirst)
[ucsplit](#method-fluent-str-ucsplit)
[ucwords](#method-fluent-str-ucwords)
[unwrap](#method-fluent-str-unwrap)
[upper](#method-fluent-str-upper)
[when](#method-fluent-str-when)
[whenContains](#method-fluent-str-when-contains)
[whenContainsAll](#method-fluent-str-when-contains-all)
[whenDoesntEndWith](#method-fluent-str-when-doesnt-end-with)
[whenDoesntStartWith](#method-fluent-str-when-doesnt-start-with)
[whenEmpty](#method-fluent-str-when-empty)
[whenNotEmpty](#method-fluent-str-when-not-empty)
[whenStartsWith](#method-fluent-str-when-starts-with)
[whenEndsWith](#method-fluent-str-when-ends-with)
[whenExactly](#method-fluent-str-when-exactly)
[whenNotExactly](#method-fluent-str-when-not-exactly)
[whenIs](#method-fluent-str-when-is)
[whenIsAscii](#method-fluent-str-when-is-ascii)
[whenIsUlid](#method-fluent-str-when-is-ulid)
[whenIsUuid](#method-fluent-str-when-is-uuid)
[whenTest](#method-fluent-str-when-test)
[wordCount](#method-fluent-str-word-count)
[words](#method-fluent-str-words)
[wrap](#method-fluent-str-wrap)

</div>

<a id="strings" name="strings"></a>
## 字符串

<a id="method-__" name="method-__"></a>
#### `__()`

`__` 函数使用你的[语言文件](/php/docs/13.x/localization)来翻译给定的翻译字符串或翻译键：

```php
echo __('Welcome to our application');

echo __('messages.welcome');
```

如果指定的翻译字符串或键不存在，`__` 函数将返回传入的值。因此，以上面的例子来说，如果该翻译键不存在，`__` 函数就会返回 `messages.welcome`。

<a id="method-class-basename" name="method-class-basename"></a>
#### `class_basename()`

`class_basename` 函数返回移除命名空间后的给定类名：

```php
$class = class_basename('Foo\Bar\Baz');

// Baz
```

<a id="method-e" name="method-e"></a>
#### `e()`

`e` 函数会运行 PHP 的 `htmlspecialchars` 函数，且默认将 `double_encode` 选项设置为 `true`：

```php
echo e('<html>foo</html>');

// &lt;html&gt;foo&lt;/html&gt;
```

<a id="method-preg-replace-array" name="method-preg-replace-array"></a>
#### `preg_replace_array()`

`preg_replace_array` 函数使用数组按顺序替换字符串中给定的模式：

```php
$string = 'The event will take place between :start and :end';

$replaced = preg_replace_array('/:[a-z_]+/', ['8:30', '9:00'], $string);

// The event will take place between 8:30 and 9:00
```

<a id="method-str-after" name="method-str-after"></a>
#### `Str::after()`

`Str::after` 方法返回字符串中给定值之后的所有内容。如果该值在字符串中不存在，则返回整个字符串：

```php
use Illuminate\Support\Str;

$slice = Str::after('This is my name', 'This is');

// ' my name'
```

<a id="method-str-after-last" name="method-str-after-last"></a>
#### `Str::afterLast()`

`Str::afterLast` 方法返回字符串中最后一次出现给定值之后的所有内容。如果该值在字符串中不存在，则返回整个字符串：

```php
use Illuminate\Support\Str;

$slice = Str::afterLast('App\Http\Controllers\Controller', '\\');

// 'Controller'
```

<a id="method-str-apa" name="method-str-apa"></a>
#### `Str::apa()`

`Str::apa` 方法按照 [APA 规范](https://apastyle.apa.org/style-grammar-guidelines/capitalization/title-case)将给定字符串转换为标题大小写格式：

```php
use Illuminate\Support\Str;

$title = Str::apa('Creating A Project');

// 'Creating a Project'
```

<a id="method-str-ascii" name="method-str-ascii"></a>
#### `Str::ascii()`

`Str::ascii` 方法会尝试将字符串音译为 ASCII 值：

```php
use Illuminate\Support\Str;

$slice = Str::ascii('û');

// 'u'
```

<a id="method-str-before" name="method-str-before"></a>
#### `Str::before()`

`Str::before` 方法返回字符串中给定值之前的所有内容：

```php
use Illuminate\Support\Str;

$slice = Str::before('This is my name', 'my name');

// 'This is '
```

<a id="method-str-before-last" name="method-str-before-last"></a>
#### `Str::beforeLast()`

`Str::beforeLast` 方法返回字符串中最后一次出现给定值之前的所有内容：

```php
use Illuminate\Support\Str;

$slice = Str::beforeLast('This is my name', 'is');

// 'This '
```

<a id="method-str-between" name="method-str-between"></a>
#### `Str::between()`

`Str::between` 方法返回字符串中两个给定值之间的部分：

```php
use Illuminate\Support\Str;

$slice = Str::between('This is my name', 'This', 'name');

// ' is my '
```

<a id="method-str-between-first" name="method-str-between-first"></a>
#### `Str::betweenFirst()`

`Str::betweenFirst` 方法返回字符串中两个给定值之间尽可能短的部分：

```php
use Illuminate\Support\Str;

$slice = Str::betweenFirst('[a] bc [d]', '[', ']');

// 'a'
```

<a id="method-camel-case" name="method-camel-case"></a>
#### `Str::camel()`

`Str::camel` 方法将给定字符串转换为 `camelCase`：

```php
use Illuminate\Support\Str;

$converted = Str::camel('foo_bar');

// 'fooBar'
```

<a id="method-char-at" name="method-char-at"></a>
#### `Str::charAt()`

`Str::charAt` 方法返回指定索引处的字符。如果索引超出范围，则返回 `false`：

```php
use Illuminate\Support\Str;

$character = Str::charAt('This is my name.', 6);

// 's'
```

<a id="method-str-chop-start" name="method-str-chop-start"></a>
#### `Str::chopStart()`

`Str::chopStart` 方法仅在给定值出现在字符串开头时，移除首次出现的该值：

```php
use Illuminate\Support\Str;

$url = Str::chopStart('https://laravel.com', 'https://');

// 'laravel.com'
```

你也可以将数组作为第二个参数传入。如果字符串以数组中的任意值开头，则会从字符串中移除该值：

```php
use Illuminate\Support\Str;

$url = Str::chopStart('http://laravel.com', ['https://', 'http://']);

// 'laravel.com'
```

<a id="method-str-chop-end" name="method-str-chop-end"></a>
#### `Str::chopEnd()`

`Str::chopEnd` 方法仅在给定值出现在字符串末尾时，移除最后一次出现的该值：

```php
use Illuminate\Support\Str;

$url = Str::chopEnd('app/Models/Photograph.php', '.php');

// 'app/Models/Photograph'
```

你也可以将数组作为第二个参数传入。如果字符串以数组中的任意值结尾，则会从字符串中移除该值：

```php
use Illuminate\Support\Str;

$url = Str::chopEnd('laravel.com/index.php', ['/index.html', '/index.php']);

// 'laravel.com'
```

<a id="method-str-contains" name="method-str-contains"></a>
#### `Str::contains()`

`Str::contains` 方法用于判断给定字符串是否包含给定值。默认情况下，该方法区分大小写：

```php
use Illuminate\Support\Str;

$contains = Str::contains('This is my name', 'my');

// true
```

你也可以传入一个值数组，以判断给定字符串是否包含数组中的任意值：

```php
use Illuminate\Support\Str;

$contains = Str::contains('This is my name', ['my', 'foo']);

// true
```

你可以将 `ignoreCase` 参数设置为 `true` 来禁用区分大小写：

```php
use Illuminate\Support\Str;

$contains = Str::contains('This is my name', 'MY', ignoreCase: true);

// true
```

<a id="method-str-contains-all" name="method-str-contains-all"></a>
#### `Str::containsAll()`

`Str::containsAll` 方法用于判断给定字符串是否包含给定数组中的所有值：

```php
use Illuminate\Support\Str;

$containsAll = Str::containsAll('This is my name', ['my', 'name']);

// true
```

你可以将 `ignoreCase` 参数设置为 `true` 来禁用区分大小写：

```php
use Illuminate\Support\Str;

$containsAll = Str::containsAll('This is my name', ['MY', 'NAME'], ignoreCase: true);

// true
```

<a id="method-str-doesnt-contain" name="method-str-doesnt-contain"></a>
#### `Str::doesntContain()`

`Str::doesntContain` 方法用于判断给定字符串是否不包含给定值。默认情况下，该方法区分大小写：

```php
use Illuminate\Support\Str;

$doesntContain = Str::doesntContain('This is name', 'my');

// true
```

你也可以传入一个值数组，以判断给定字符串是否不包含数组中的任何值：

```php
use Illuminate\Support\Str;

$doesntContain = Str::doesntContain('This is name', ['my', 'framework']);

// true
```

你可以将 `ignoreCase` 参数设置为 `true` 来禁用区分大小写：

```php
use Illuminate\Support\Str;

$doesntContain = Str::doesntContain('This is name', 'MY', ignoreCase: true);

// true
```
<a id="method-deduplicate" name="method-deduplicate"></a>
#### `Str::deduplicate()`

`Str::deduplicate` 方法将给定字符串中连续出现的某个字符替换为该字符的单个实例。默认情况下，该方法会对空格去重：

```php
use Illuminate\Support\Str;

$result = Str::deduplicate('The   Laravel   Framework');

// The Laravel Framework
```

你可以通过将其他字符作为第二个参数传递给该方法，来指定要去重的字符：

```php
use Illuminate\Support\Str;

$result = Str::deduplicate('The---Laravel---Framework', '-');

// The-Laravel-Framework
```

<a id="method-str-doesnt-end-with" name="method-str-doesnt-end-with"></a>
#### `Str::doesntEndWith()`

`Str::doesntEndWith` 方法用于判断给定字符串是否不以给定值结尾：

```php
use Illuminate\Support\Str;

$result = Str::doesntEndWith('This is my name', 'dog');

// true
```

你也可以传入一个值数组，以判断给定字符串是否不以数组中的任何值结尾：

```php
use Illuminate\Support\Str;

$result = Str::doesntEndWith('This is my name', ['this', 'foo']);

// true

$result = Str::doesntEndWith('This is my name', ['name', 'foo']);

// false
```

<a id="method-str-doesnt-start-with" name="method-str-doesnt-start-with"></a>
#### `Str::doesntStartWith()`

`Str::doesntStartWith` 方法用于判断给定字符串是否不以给定值开头：

```php
use Illuminate\Support\Str;

$result = Str::doesntStartWith('This is my name', 'That');

// true
```

如果传入一个候选值数组，当字符串不以其中任何一个值开头时，`doesntStartWith` 方法将返回 `true`：

```php
$result = Str::doesntStartWith('This is my name', ['What', 'That', 'There']);

// true
```

<a id="method-ends-with" name="method-ends-with"></a>
#### `Str::endsWith()`

`Str::endsWith` 方法用于判断给定字符串是否以给定值结尾：

```php
use Illuminate\Support\Str;

$result = Str::endsWith('This is my name', 'name');

// true
```

你也可以传入一个值数组，以判断给定字符串是否以数组中的任意值结尾：

```php
use Illuminate\Support\Str;

$result = Str::endsWith('This is my name', ['name', 'foo']);

// true

$result = Str::endsWith('This is my name', ['this', 'foo']);

// false
```

<a id="method-excerpt" name="method-excerpt"></a>
#### `Str::excerpt()`

`Str::excerpt` 方法从给定字符串中提取匹配其中首次出现的短语的摘要片段：

```php
use Illuminate\Support\Str;

$excerpt = Str::excerpt('This is my name', 'my', [
    'radius' => 3
]);

// '...is my na...'
```

`radius` 选项（默认值为 `100`）允许你定义截断后字符串两侧应保留的字符数。

此外，你还可以使用 `omission` 选项来定义将添加到截断字符串开头和结尾的字符串：

```php
use Illuminate\Support\Str;

$excerpt = Str::excerpt('This is my name', 'name', [
    'radius' => 3,
    'omission' => '(...) '
]);

// '(...) my name'
```

<a id="method-str-finish" name="method-str-finish"></a>
#### `Str::finish()`

`Str::finish` 方法在字符串尚未以给定值结尾时，向其末尾添加单个该值的实例：

```php
use Illuminate\Support\Str;

$adjusted = Str::finish('this/string', '/');

// this/string/

$adjusted = Str::finish('this/string/', '/');

// this/string/
```

<a id="method-str-from-base64" name="method-str-from-base64"></a>
#### `Str::fromBase64()`

`Str::fromBase64` 方法对给定的 Base64 字符串进行解码：

```php
use Illuminate\Support\Str;

$decoded = Str::fromBase64('TGFyYXZlbA==');

// Laravel
```

<a id="method-str-headline" name="method-str-headline"></a>
#### `Str::headline()`

`Str::headline` 方法会将由大小写、连字符或下划线分隔的字符串转换为以空格分隔且每个单词首字母大写的字符串：

```php
use Illuminate\Support\Str;

$headline = Str::headline('steve_jobs');

// Steve Jobs

$headline = Str::headline('EmailNotificationSent');

// Email Notification Sent
```

<a id="method-str-initials" name="method-str-initials"></a>
#### `Str::initials()`

`Str::initials` 方法将返回给定字符串的首字母缩写，并可选择将其转为大写：

```php
use Illuminate\Support\Str;

$initials = Str::initials('taylor otwell');

// to

$initials = Str::initials('taylor otwell', capitalize: true);

// TO
```

<a id="method-str-inline-markdown" name="method-str-inline-markdown"></a>
#### `Str::inlineMarkdown()`

`Str::inlineMarkdown` 方法使用 [CommonMark](https://commonmark.thephpleague.com/) 将 GitHub 风格的 Markdown 转换为行内 HTML。不过，与 `markdown` 方法不同，它不会将所有生成的 HTML 包裹在块级元素中：

```php
use Illuminate\Support\Str;

$html = Str::inlineMarkdown('**Laravel**');

// <strong>Laravel</strong>
```

#### Markdown 安全性

默认情况下，Markdown 支持原始 HTML，这在处理原始用户输入时会暴露跨站脚本（XSS）漏洞。根据 [CommonMark 安全文档](https://commonmark.thephpleague.com/security/)，你可以使用 `html_input` 选项对原始 HTML 进行转义或剥离，并使用 `allow_unsafe_links` 选项指定是否允许不安全的链接。如果你需要允许部分原始 HTML，应当将编译后的 Markdown 传入 HTML 净化器（HTML Purifier）处理：

```php
use Illuminate\Support\Str;

Str::inlineMarkdown('Inject: <script>alert("Hello XSS!");</script>', [
    'html_input' => 'strip',
    'allow_unsafe_links' => false,
]);

// Inject: alert(&quot;Hello XSS!&quot;);
```

<a id="method-str-is" name="method-str-is"></a>
#### `Str::is()`

`Str::is` 方法用于判断给定字符串是否匹配给定模式。星号可用作通配符：

```php
use Illuminate\Support\Str;

$matches = Str::is('foo*', 'foobar');

// true

$matches = Str::is('baz*', 'foobar');

// false
```

你可以通过将 `ignoreCase` 参数设置为 `true` 来禁用区分大小写：

```php
use Illuminate\Support\Str;

$matches = Str::is('*.jpg', 'photo.JPG', ignoreCase: true);

// true
```

<a id="method-str-is-ascii" name="method-str-is-ascii"></a>
#### `Str::isAscii()`

`Str::isAscii` 方法用于判断给定字符串是否为 7 位 ASCII：

```php
use Illuminate\Support\Str;

$isAscii = Str::isAscii('Taylor');

// true

$isAscii = Str::isAscii('ü');

// false
```

<a id="method-str-is-json" name="method-str-is-json"></a>
#### `Str::isJson()`

`Str::isJson` 方法用于判断给定字符串是否为有效的 JSON：

```php
use Illuminate\Support\Str;

$result = Str::isJson('[1,2,3]');

// true

$result = Str::isJson('{"first": "John", "last": "Doe"}');

// true

$result = Str::isJson('{first: "John", last: "Doe"}');

// false
```

<a id="method-str-is-url" name="method-str-is-url"></a>
#### `Str::isUrl()`

`Str::isUrl` 方法用于判断给定字符串是否为有效的 URL：

```php
use Illuminate\Support\Str;

$isUrl = Str::isUrl('http://example.com');

// true

$isUrl = Str::isUrl('laravel');

// false
```

`isUrl` 方法将多种协议视为有效。不过，你也可以通过向 `isUrl` 方法传入协议列表来指定应被视为有效的协议：

```php
$isUrl = Str::isUrl('http://example.com', ['http', 'https']);
```

<a id="method-str-is-ulid" name="method-str-is-ulid"></a>
#### `Str::isUlid()`

`Str::isUlid` 方法用于判断给定字符串是否为有效的 ULID：

```php
use Illuminate\Support\Str;

$isUlid = Str::isUlid('01gd6r360bp37zj17nxb55yv40');

// true

$isUlid = Str::isUlid('laravel');

// false
```

<a id="method-str-is-uuid" name="method-str-is-uuid"></a>
#### `Str::isUuid()`

`Str::isUuid` 方法用于判断给定字符串是否为有效的 UUID：

```php
use Illuminate\Support\Str;

$isUuid = Str::isUuid('a0a2a2d2-0b87-4a18-83f2-2529882be2de');

// true

$isUuid = Str::isUuid('laravel');

// false
```

你还可以按版本（1、3、4、5、6、7 或 8）校验给定 UUID 是否符合相应的 UUID 规范：

```php
use Illuminate\Support\Str;

$isUuid = Str::isUuid('a0a2a2d2-0b87-4a18-83f2-2529882be2de', version: 4);

// true

$isUuid = Str::isUuid('a0a2a2d2-0b87-4a18-83f2-2529882be2de', version: 1);

// false
```

<a id="method-kebab-case" name="method-kebab-case"></a>
#### `Str::kebab()`

`Str::kebab` 方法将给定字符串转换为 `kebab-case`（短横线命名法）：

```php
use Illuminate\Support\Str;

$converted = Str::kebab('fooBar');

// foo-bar
```

<a id="method-str-lcfirst" name="method-str-lcfirst"></a>
#### `Str::lcfirst()`

`Str::lcfirst` 方法返回首字符转为小写的给定字符串：

```php
use Illuminate\Support\Str;

$string = Str::lcfirst('Foo Bar');

// foo Bar
```

<a id="method-str-length" name="method-str-length"></a>
#### `Str::length()`

`Str::length` 方法返回给定字符串的长度：

```php
use Illuminate\Support\Str;

$length = Str::length('Laravel');

// 7
```

<a id="method-str-limit" name="method-str-limit"></a>
#### `Str::limit()`

`Str::limit` 方法将给定字符串截断为指定长度：

```php
use Illuminate\Support\Str;

$truncated = Str::limit('The quick brown fox jumps over the lazy dog', 20);

// The quick brown fox...
```

你可以向该方法传入第三个参数，以更改将追加到截断字符串末尾的字符串：

```php
$truncated = Str::limit('The quick brown fox jumps over the lazy dog', 20, ' (...)');

// The quick brown fox (...)
```

如果你希望在截断字符串时保留完整的单词，可以使用 `preserveWords` 参数。当该参数为 `true` 时，字符串将截断到最近的完整单词边界：

```php
$truncated = Str::limit('The quick brown fox', 12, preserveWords: true);

// The quick...
```

<a id="method-str-lower" name="method-str-lower"></a>
#### `Str::lower()`

`Str::lower` 方法将给定字符串转换为小写：

```php
use Illuminate\Support\Str;

$converted = Str::lower('LARAVEL');

// laravel
```

<a id="method-str-markdown" name="method-str-markdown"></a>
#### `Str::markdown()`

`Str::markdown` 方法使用 [CommonMark](https://commonmark.thephpleague.com/) 将 GitHub 风格的 Markdown 转换为 HTML：

```php
use Illuminate\Support\Str;

$html = Str::markdown('# Laravel');

// <h1>Laravel</h1>

$html = Str::markdown('# Taylor <b>Otwell</b>', [
    'html_input' => 'strip',
]);

// <h1>Taylor Otwell</h1>
```

#### Markdown 安全性

默认情况下，Markdown 支持原始 HTML，这在处理原始用户输入时会暴露跨站脚本（XSS）漏洞。根据 [CommonMark 安全文档](https://commonmark.thephpleague.com/security/)，你可以使用 `html_input` 选项对原始 HTML 进行转义或剥离，并使用 `allow_unsafe_links` 选项指定是否允许不安全的链接。如果你需要允许部分原始 HTML，应当将编译后的 Markdown 传入 HTML 净化器（HTML Purifier）处理：

```php
use Illuminate\Support\Str;

Str::markdown('Inject: <script>alert("Hello XSS!");</script>', [
    'html_input' => 'strip',
    'allow_unsafe_links' => false,
]);

// <p>Inject: alert(&quot;Hello XSS!&quot;);</p>
```

<a id="method-str-mask" name="method-str-mask"></a>
#### `Str::mask()`

`Str::mask` 方法使用重复字符遮掩字符串的一部分，可用于隐藏电子邮件地址和电话号码等字符串片段：

```php
use Illuminate\Support\Str;

$string = Str::mask('taylor@example.com', '*', 3);

// tay***************
```

如果需要，你可以向 `mask` 方法的第三个参数提供一个负数，这将指示该方法从距离字符串末尾指定位置处开始遮掩：

```php
$string = Str::mask('taylor@example.com', '*', -15, 3);

// tay***@example.com
```

<a id="method-str-match" name="method-str-match"></a>
#### `Str::match()`

`Str::match` 方法将返回字符串中匹配给定正则表达式模式的部分：

```php
use Illuminate\Support\Str;

$result = Str::match('/bar/', 'foo bar');

// 'bar'

$result = Str::match('/foo (.*)/', 'foo bar');

// 'bar'
```

<a id="method-str-match-all" name="method-str-match-all"></a>
#### `Str::matchAll()`

`Str::matchAll` 方法将返回一个包含字符串中匹配给定正则表达式模式的所有部分的集合：

```php
use Illuminate\Support\Str;

$result = Str::matchAll('/bar/', 'bar foo bar');

// collect(['bar', 'bar'])
```

如果你在表达式中指定了捕获组（matching group），Laravel 将返回第一个捕获组匹配结果的集合：

```php
use Illuminate\Support\Str;

$result = Str::matchAll('/f(\w*)/', 'bar fun bar fly');

// collect(['un', 'ly']);
```

如果未找到匹配项，将返回一个空集合。

<a id="method-str-is-match" name="method-str-is-match"></a>
#### `Str::isMatch()`

如果字符串匹配给定的正则表达式，`Str::isMatch` 方法将返回 `true`：

```php
use Illuminate\Support\Str;

$result = Str::isMatch('/foo (.*)/', 'foo bar');

// true

$result = Str::isMatch('/foo (.*)/', 'laravel');

// false
```

<a id="method-str-ordered-uuid" name="method-str-ordered-uuid"></a>
#### `Str::orderedUuid()`

`Str::orderedUuid` 方法生成一个“时间戳优先（timestamp first）”的 UUID，可高效存储在带索引的数据库列中。使用该方法生成的每个 UUID 在排序上都会位于此前使用该方法生成的 UUID 之后：

```php
use Illuminate\Support\Str;

return (string) Str::orderedUuid();
```

<a id="method-str-padboth" name="method-str-padboth"></a>
#### `Str::padBoth()`

`Str::padBoth` 方法封装了 PHP 的 `str_pad` 函数，使用另一个字符串填充字符串的两侧，直到最终字符串达到所需长度：

```php
use Illuminate\Support\Str;

$padded = Str::padBoth('James', 10, '_');

// '__James___'

$padded = Str::padBoth('James', 10);

// '  James   '
```

<a id="method-str-padleft" name="method-str-padleft"></a>
#### `Str::padLeft()`

`Str::padLeft` 方法封装了 PHP 的 `str_pad` 函数，使用另一个字符串填充字符串的左侧，直到最终字符串达到所需长度：

```php
use Illuminate\Support\Str;

$padded = Str::padLeft('James', 10, '-=');

// '-=-=-James'

$padded = Str::padLeft('James', 10);

// '     James'
```

<a id="method-str-padright" name="method-str-padright"></a>
#### `Str::padRight()`

`Str::padRight` 方法封装了 PHP 的 `str_pad` 函数，使用另一个字符串填充字符串的右侧，直到最终字符串达到所需长度：

```php
use Illuminate\Support\Str;

$padded = Str::padRight('James', 10, '-');

// 'James-----'

$padded = Str::padRight('James', 10);

// 'James     '
```

<a id="method-str-password" name="method-str-password"></a>
#### `Str::password()`

`Str::password` 方法可用于生成指定长度的安全随机密码。密码由字母、数字和符号组合而成。默认情况下，密码长度为 32 个字符：

```php
use Illuminate\Support\Str;

$password = Str::password();

// 'EbJo2vE-AS:U,$%_gkrV4n,q~1xy/-_4'

$password = Str::password(12);

// 'qwuar>#V|i]N'
```

<a id="method-str-counted" name="method-str-counted"></a>
#### `Str::counted()`

`Str::counted` 方法根据给定的数量将单数单词字符串转换为其单数或复数形式，并在结果前加上格式化后的数量：

```php
use Illuminate\Support\Str;

$label = Str::counted('order', 1);

// 1 order

$label = Str::counted('order', 1000);

// 1,000 orders
```

<a id="method-str-plural" name="method-str-plural"></a>
#### `Str::plural()`

`Str::plural` 方法将单数单词字符串转换为其复数形式。该函数支持 [Laravel 复数转换器所支持的任意语言](/php/docs/13.x/localization#pluralization-language)：

```php
use Illuminate\Support\Str;

$plural = Str::plural('car');

// cars

$plural = Str::plural('child');

// children
```

你可以将整数作为第二个参数传给该函数，以获取字符串的单数或复数形式：

```php
use Illuminate\Support\Str;

$plural = Str::plural('child', 2);

// children

$singular = Str::plural('child', 1);

// child
```

可以提供 `prependCount` 参数，在复数形式字符串前加上格式化后的 `$count`：

```php
use Illuminate\Support\Str;

$label = Str::plural('car', 1000, prependCount: true);

// 1,000 cars
```

<a id="method-str-plural-studly" name="method-str-plural-studly"></a>
#### `Str::pluralStudly()`

`Str::pluralStudly` 方法将大驼峰（studly caps）格式的单数单词字符串转换为其复数形式。该函数支持 [Laravel 复数转换器所支持的任意语言](/php/docs/13.x/localization#pluralization-language)：

```php
use Illuminate\Support\Str;

$plural = Str::pluralStudly('VerifiedHuman');

// VerifiedHumans

$plural = Str::pluralStudly('UserFeedback');

// UserFeedback
```

你可以将整数作为第二个参数传给该函数，以获取字符串的单数或复数形式：

```php
use Illuminate\Support\Str;

$plural = Str::pluralStudly('VerifiedHuman', 2);

// VerifiedHumans

$singular = Str::pluralStudly('VerifiedHuman', 1);

// VerifiedHuman
```

<a id="method-str-position" name="method-str-position"></a>
#### `Str::position()`

`Str::position` 方法返回子字符串在字符串中首次出现的位置。如果给定字符串中不存在该子字符串，则返回 `false`：

```php
use Illuminate\Support\Str;

$position = Str::position('Hello, World!', 'Hello');

// 0

$position = Str::position('Hello, World!', 'W');

// 7
```

<a id="method-str-random" name="method-str-random"></a>
#### `Str::random()`

`Str::random` 方法生成指定长度的随机字符串。该函数使用 PHP 的 `random_bytes` 函数：

```php
use Illuminate\Support\Str;

$random = Str::random(40);
```

在测试期间，“伪造（fake）” `Str::random` 方法返回的值可能会很有用。为此，你可以使用 `createRandomStringsUsing` 方法：

```php
Str::createRandomStringsUsing(function () {
    return 'fake-random-string';
});
```

若要指示 `random` 方法恢复正常生成随机字符串，你可以调用 `createRandomStringsNormally` 方法：

```php
Str::createRandomStringsNormally();
```

<a id="method-str-remove" name="method-str-remove"></a>
#### `Str::remove()`

`Str::remove` 方法从字符串中移除给定的值或值数组：

```php
use Illuminate\Support\Str;

$string = 'Peter Piper picked a peck of pickled peppers.';

$removed = Str::remove('e', $string);

// Ptr Pipr pickd a pck of pickld ppprs.
```

你也可以将 `false` 作为第三个参数传递给 `remove` 方法，以在移除字符串时忽略大小写。

<a id="method-str-repeat" name="method-str-repeat"></a>
#### `Str::repeat()`

`Str::repeat` 方法重复给定的字符串：

```php
use Illuminate\Support\Str;

$string = 'a';

$repeat = Str::repeat($string, 5);

// aaaaa
```

<a id="method-str-replace" name="method-str-replace"></a>
#### `Str::replace()`

`Str::replace` 方法替换字符串中指定的子串：

```php
use Illuminate\Support\Str;

$string = 'Laravel 11.x';

$replaced = Str::replace('11.x', '12.x', $string);

// Laravel 12.x
```

`replace` 方法还接受一个 `caseSensitive` 参数。默认情况下，`replace` 方法区分大小写：

```php
$replaced = Str::replace(
    'php',
    'Laravel',
    'PHP Framework for Web Artisans',
    caseSensitive: false
);

// Laravel Framework for Web Artisans
```

<a id="method-str-replace-array" name="method-str-replace-array"></a>
#### `Str::replaceArray()`

`Str::replaceArray` 方法使用数组按顺序替换字符串中的给定值：

```php
use Illuminate\Support\Str;

$string = 'The event will take place between ? and ?';

$replaced = Str::replaceArray('?', ['8:30', '9:00'], $string);

// The event will take place between 8:30 and 9:00
```

<a id="method-str-replace-first" name="method-str-replace-first"></a>
#### `Str::replaceFirst()`

`Str::replaceFirst` 方法替换字符串中首次出现的给定值：

```php
use Illuminate\Support\Str;

$replaced = Str::replaceFirst('the', 'a', 'the quick brown fox jumps over the lazy dog');

// a quick brown fox jumps over the lazy dog
```

<a id="method-str-replace-last" name="method-str-replace-last"></a>
#### `Str::replaceLast()`

`Str::replaceLast` 方法替换字符串中最后一次出现的给定值：

```php
use Illuminate\Support\Str;

$replaced = Str::replaceLast('the', 'a', 'the quick brown fox jumps over the lazy dog');

// the quick brown fox jumps over a lazy dog
```

<a id="method-str-replace-matches" name="method-str-replace-matches"></a>
#### `Str::replaceMatches()`

`Str::replaceMatches` 方法使用给定的替换字符串替换字符串中所有匹配指定模式的部分：

```php
use Illuminate\Support\Str;

$replaced = Str::replaceMatches(
    pattern: '/[^A-Za-z0-9]++/',
    replace: '',
    subject: '(+1) 501-555-1000'
);

// '15015551000'
```

`replaceMatches` 方法还接受一个闭包，字符串中每个匹配给定模式的部分都会作为参数传入并调用该闭包，从而允许你在闭包内执行替换逻辑并返回替换后的值：

```php
use Illuminate\Support\Str;

$replaced = Str::replaceMatches('/\d/', function (array $matches) {
    return '['.$matches[0].']';
}, '123');

// '[1][2][3]'
```

<a id="method-str-replace-start" name="method-str-replace-start"></a>
#### `Str::replaceStart()`

`Str::replaceStart` 方法仅在给定值出现在字符串开头时，才替换首次出现的该值：

```php
use Illuminate\Support\Str;

$replaced = Str::replaceStart('Hello', 'Laravel', 'Hello World');

// Laravel World

$replaced = Str::replaceStart('World', 'Laravel', 'Hello World');

// Hello World
```

<a id="method-str-replace-end" name="method-str-replace-end"></a>
#### `Str::replaceEnd()`

`Str::replaceEnd` 方法仅在给定值出现在字符串末尾时，才替换最后一次出现的该值：

```php
use Illuminate\Support\Str;

$replaced = Str::replaceEnd('World', 'Laravel', 'Hello World');

// Hello Laravel

$replaced = Str::replaceEnd('Hello', 'Laravel', 'Hello World');

// Hello World
```

<a id="method-str-reverse" name="method-str-reverse"></a>
#### `Str::reverse()`

`Str::reverse` 方法反转给定的字符串：

```php
use Illuminate\Support\Str;

$reversed = Str::reverse('Hello World');

// dlroW olleH
```

<a id="method-str-singular" name="method-str-singular"></a>
#### `Str::singular()`

`Str::singular` 方法将字符串转换为其单数形式。该函数支持 [Laravel 复数转换器所支持的任意语言](/php/docs/13.x/localization#pluralization-language)：

```php
use Illuminate\Support\Str;

$singular = Str::singular('cars');

// car

$singular = Str::singular('children');

// child
```
<a id="method-str-slug" name="method-str-slug"></a>
#### `Str::slug()`

`Str::slug` 方法根据给定的字符串生成一个 URL 友好的 "slug"：

```php
use Illuminate\Support\Str;

$slug = Str::slug('Laravel 5 Framework', '-');

// laravel-5-framework
```

<a id="method-snake-case" name="method-snake-case"></a>
#### `Str::snake()`

`Str::snake` 方法将给定的字符串转换为 `snake_case`：

```php
use Illuminate\Support\Str;

$converted = Str::snake('fooBar');

// foo_bar

$converted = Str::snake('fooBar', '-');

// foo-bar
```

<a id="method-str-squish" name="method-str-squish"></a>
#### `Str::squish()`

`Str::squish` 方法会移除字符串中所有多余的空白字符，包括单词之间多余的空白字符：

```php
use Illuminate\Support\Str;

$string = Str::squish('    laravel    framework    ');

// laravel framework
```

<a id="method-str-start" name="method-str-start"></a>
#### `Str::start()`

如果给定的字符串尚未以指定值开头，`Str::start` 方法会在字符串开头添加一次该值：

```php
use Illuminate\Support\Str;

$adjusted = Str::start('this/string', '/');

// /this/string

$adjusted = Str::start('/this/string', '/');

// /this/string
```

<a id="method-starts-with" name="method-starts-with"></a>
#### `Str::startsWith()`

`Str::startsWith` 方法判断给定的字符串是否以指定值开头：

```php
use Illuminate\Support\Str;

$result = Str::startsWith('This is my name', 'This');

// true
```

如果传入一个包含多个可能值的数组，只要字符串以其中任意一个值开头，`startsWith` 方法就会返回 `true`：

```php
$result = Str::startsWith('This is my name', ['This', 'That', 'There']);

// true
```

<a id="method-studly-case" name="method-studly-case"></a>
#### `Str::studly()`

`Str::studly` 方法将给定的字符串转换为 `StudlyCase`：

```php
use Illuminate\Support\Str;

$converted = Str::studly('foo_bar');

// FooBar
```

<a id="method-str-substr" name="method-str-substr"></a>
#### `Str::substr()`

`Str::substr` 方法返回由起始位置和长度参数指定的字符串部分：

```php
use Illuminate\Support\Str;

$converted = Str::substr('The Laravel Framework', 4, 7);

// Laravel
```

<a id="method-str-substrcount" name="method-str-substrcount"></a>
#### `Str::substrCount()`

`Str::substrCount` 方法返回指定值在给定字符串中出现的次数：

```php
use Illuminate\Support\Str;

$count = Str::substrCount('If you like ice cream, you will like snow cones.', 'like');

// 2
```

<a id="method-str-substrreplace" name="method-str-substrreplace"></a>
#### `Str::substrReplace()`

`Str::substrReplace` 方法替换字符串中指定部分的文本，从第三个参数指定的位置开始，并替换第四个参数指定数量的字符。向该方法的第四个参数传入 `0` 将在指定位置插入字符串，而不替换字符串中任何现有的字符：

```php
use Illuminate\Support\Str;

$result = Str::substrReplace('1300', ':', 2);
// 13:

$result = Str::substrReplace('1300', ':', 2, 0);
// 13:00
```

<a id="method-str-swap" name="method-str-swap"></a>
#### `Str::swap()`

`Str::swap` 方法使用 PHP 的 `strtr` 函数替换给定字符串中的多个值：

```php
use Illuminate\Support\Str;

$string = Str::swap([
    'Tacos' => 'Burritos',
    'great' => 'fantastic',
], 'Tacos are great!');

// Burritos are fantastic!
```

<a id="method-take" name="method-take"></a>
#### `Str::take()`

`Str::take` 方法从字符串开头返回指定数量的字符：

```php
use Illuminate\Support\Str;

$taken = Str::take('Build something amazing!', 5);

// Build
```

<a id="method-title-case" name="method-title-case"></a>
#### `Str::title()`

`Str::title` 方法将给定的字符串转换为 `Title Case`：

```php
use Illuminate\Support\Str;

$converted = Str::title('a nice title uses the correct case');

// A Nice Title Uses The Correct Case
```

<a id="method-str-to-base64" name="method-str-to-base64"></a>
#### `Str::toBase64()`

`Str::toBase64` 方法将给定的字符串转换为 Base64：

```php
use Illuminate\Support\Str;

$base64 = Str::toBase64('Laravel');

// TGFyYXZlbA==
```

<a id="method-str-transliterate" name="method-str-transliterate"></a>
#### `Str::transliterate()`

`Str::transliterate` 方法会尝试将给定的字符串转换为最接近的 ASCII 表示形式：

```php
use Illuminate\Support\Str;

$email = Str::transliterate('ⓣⓔⓢⓣ@ⓛⓐⓡⓐⓥⓔⓛ.ⓒⓞⓜ');

// 'test@laravel.com'
```

<a id="method-str-trim" name="method-str-trim"></a>
#### `Str::trim()`

`Str::trim` 方法去除给定字符串开头和结尾的空白字符（或其他字符）。与 PHP 原生的 `trim` 函数不同，`Str::trim` 方法还会移除 Unicode 空白字符：

```php
use Illuminate\Support\Str;

$string = Str::trim(' foo bar ');

// 'foo bar'
```

<a id="method-str-ltrim" name="method-str-ltrim"></a>
#### `Str::ltrim()`

`Str::ltrim` 方法去除给定字符串开头的空白字符（或其他字符）。与 PHP 原生的 `ltrim` 函数不同，`Str::ltrim` 方法还会移除 Unicode 空白字符：

```php
use Illuminate\Support\Str;

$string = Str::ltrim('  foo bar  ');

// 'foo bar  '
```

<a id="method-str-rtrim" name="method-str-rtrim"></a>
#### `Str::rtrim()`

`Str::rtrim` 方法去除给定字符串结尾的空白字符（或其他字符）。与 PHP 原生的 `rtrim` 函数不同，`Str::rtrim` 方法还会移除 Unicode 空白字符：

```php
use Illuminate\Support\Str;

$string = Str::rtrim('  foo bar  ');

// '  foo bar'
```

<a id="method-str-ucfirst" name="method-str-ucfirst"></a>
#### `Str::ucfirst()`

`Str::ucfirst` 方法返回首字母大写的给定字符串：

```php
use Illuminate\Support\Str;

$string = Str::ucfirst('foo bar');

// Foo bar
```

<a id="method-str-ucsplit" name="method-str-ucsplit"></a>
#### `Str::ucsplit()`

`Str::ucsplit` 方法按大写字母将给定的字符串拆分为数组：

```php
use Illuminate\Support\Str;

$segments = Str::ucsplit('FooBar');

// [0 => 'Foo', 1 => 'Bar']
```

<a id="method-str-ucwords" name="method-str-ucwords"></a>
#### `Str::ucwords()`

`Str::ucwords` 方法将给定字符串中每个单词的首字母转换为大写：

```php
use Illuminate\Support\Str;

$string = Str::ucwords('laravel framework');

// Laravel Framework
```

<a id="method-str-upper" name="method-str-upper"></a>
#### `Str::upper()`

`Str::upper` 方法将给定的字符串转换为大写：

```php
use Illuminate\Support\Str;

$string = Str::upper('laravel');

// LARAVEL
```

<a id="method-str-ulid" name="method-str-ulid"></a>
#### `Str::ulid()`

`Str::ulid` 方法生成一个 ULID，即紧凑且按时间排序的唯一标识符：

```php
use Illuminate\Support\Str;

return (string) Str::ulid();

// 01gd6r360bp37zj17nxb55yv40
```

如果你想获取一个代表指定 ULID 创建日期和时间的 `Illuminate\Support\Carbon` 日期实例，可以使用 Laravel 的 Carbon 集成所提供的 `createFromId` 方法：

```php
use Illuminate\Support\Carbon;
use Illuminate\Support\Str;

$date = Carbon::createFromId((string) Str::ulid());
```

在测试期间，“伪造” `Str::ulid` 方法返回的值可能会很有用。为此，你可以使用 `createUlidsUsing` 方法：

```php
use Symfony\Component\Uid\Ulid;

Str::createUlidsUsing(function () {
    return new Ulid('01HRDBNHHCKNW2AK4Z29SN82T9');
});
```

要指示 `ulid` 方法恢复正常生成 ULID，你可以调用 `createUlidsNormally` 方法：

```php
Str::createUlidsNormally();
```

<a id="method-str-unwrap" name="method-str-unwrap"></a>
#### `Str::unwrap()`

`Str::unwrap` 方法从给定字符串的开头和结尾移除指定的字符串：

```php
use Illuminate\Support\Str;

Str::unwrap('-Laravel-', '-');

// Laravel

Str::unwrap('{framework: "Laravel"}', '{', '}');

// framework: "Laravel"
```

<a id="method-str-uuid" name="method-str-uuid"></a>
#### `Str::uuid()`

`Str::uuid` 方法生成一个 UUID（版本 4）：

```php
use Illuminate\Support\Str;

return (string) Str::uuid();
```

在测试期间，“伪造” `Str::uuid` 方法返回的值可能会很有用。为此，你可以使用 `createUuidsUsing` 方法：

```php
use Ramsey\Uuid\Uuid;

Str::createUuidsUsing(function () {
    return Uuid::fromString('eadbfeac-5258-45c2-bab7-ccb9b5ef74f9');
});
```

要指示 `uuid` 方法恢复正常生成 UUID，你可以调用 `createUuidsNormally` 方法：

```php
Str::createUuidsNormally();
```

<a id="method-str-uuid7" name="method-str-uuid7"></a>
#### `Str::uuid7()`

`Str::uuid7` 方法生成一个 UUID（版本 7）：

```php
use Illuminate\Support\Str;

return (string) Str::uuid7();
```

可以传入一个 `DateTimeInterface` 作为可选参数，用于生成有序的 UUID：

```php
return (string) Str::uuid7(time: now());
```

<a id="method-str-word-count" name="method-str-word-count"></a>
#### `Str::wordCount()`

`Str::wordCount` 方法返回字符串中包含的单词数量：

```php
use Illuminate\Support\Str;

Str::wordCount('Hello, world!'); // 2
```

<a id="method-str-word-wrap" name="method-str-word-wrap"></a>
#### `Str::wordWrap()`

`Str::wordWrap` 方法按指定的字符数对字符串进行换行：

```php
use Illuminate\Support\Str;

$text = "The quick brown fox jumped over the lazy dog.";

Str::wordWrap($text, characters: 20, break: "<br />\n");

/*
The quick brown fox<br />
jumped over the lazy<br />
dog.
*/
```

<a id="method-str-words" name="method-str-words"></a>
#### `Str::words()`

`Str::words` 方法限制字符串中的单词数量。可以通过其第三个参数向该方法传入一个额外的字符串，用于指定应追加到截断后字符串末尾的字符串：

```php
use Illuminate\Support\Str;

return Str::words('Perfectly balanced, as all things should be.', 3, ' >>>');

// Perfectly balanced, as >>>
```

<a id="method-str-wrap" name="method-str-wrap"></a>
#### `Str::wrap()`

`Str::wrap` 方法使用额外的字符串或成对的字符串包裹给定的字符串：

```php
use Illuminate\Support\Str;

Str::wrap('Laravel', '"');

// "Laravel"

Str::wrap('is', before: 'This ', after: ' Laravel!');

// This is Laravel!
```

<a id="method-str" name="method-str"></a>
#### `str()`

`str` 函数返回给定字符串的一个新的 `Illuminate\Support\Stringable` 实例。该函数等价于 `Str::of` 方法：

```php
$string = str('Taylor')->append(' Otwell');

// 'Taylor Otwell'
```

如果未向 `str` 函数提供参数，该函数会返回一个将方法调用代理到 `Illuminate\Support\Str` 的对象：

```php
$snake = str()->snake('FooBar');

// 'foo_bar'
```

<a id="method-trans" name="method-trans"></a>
#### `trans()`

`trans` 函数使用你的[语言文件](/php/docs/13.x/localization)翻译给定的翻译键：

```php
echo trans('messages.welcome');
```

如果指定的翻译键不存在，`trans` 函数将返回给定的键。因此，在上面的示例中，如果该翻译键不存在，`trans` 函数将返回 `messages.welcome`。

<a id="method-trans-choice" name="method-trans-choice"></a>
#### `trans_choice()`

`trans_choice` 函数根据复数形式变化翻译给定的翻译键：

```php
echo trans_choice('messages.notifications', $unreadCount);
```

如果指定的翻译键不存在，`trans_choice` 函数将返回给定的键。因此，在上面的示例中，如果该翻译键不存在，`trans_choice` 函数将返回 `messages.notifications`。

<a id="fluent-strings" name="fluent-strings"></a>
## 链式字符串（Fluent Strings）

链式字符串为处理字符串值提供了更流畅、面向对象的接口，与传统的字符串操作相比，允许你使用更易读的语法将多个字符串操作链式调用。

<a id="method-fluent-str-after" name="method-fluent-str-after"></a>
#### `after`

`after` 方法返回字符串中指定值之后的所有内容。如果该值在字符串中不存在，则返回整个字符串：

```php
use Illuminate\Support\Str;

$slice = Str::of('This is my name')->after('This is');

// ' my name'
```

<a id="method-fluent-str-after-last" name="method-fluent-str-after-last"></a>
#### `afterLast`

`afterLast` 方法返回字符串中指定值最后一次出现之后的所有内容。如果该值在字符串中不存在，则返回整个字符串：

```php
use Illuminate\Support\Str;

$slice = Str::of('App\Http\Controllers\Controller')->afterLast('\\');

// 'Controller'
```

<a id="method-fluent-str-apa" name="method-fluent-str-apa"></a>
#### `apa`

`apa` 方法按照 [APA 指南](https://apastyle.apa.org/style-grammar-guidelines/capitalization/title-case) 将给定的字符串转换为标题大小写：

```php
use Illuminate\Support\Str;

$converted = Str::of('a nice title uses the correct case')->apa();

// A Nice Title Uses the Correct Case
```

<a id="method-fluent-str-append" name="method-fluent-str-append"></a>
#### `append`

`append` 方法将给定的值追加到字符串末尾：

```php
use Illuminate\Support\Str;

$string = Str::of('Taylor')->append(' Otwell');

// 'Taylor Otwell'
```

<a id="method-fluent-str-ascii" name="method-fluent-str-ascii"></a>
#### `ascii`

`ascii` 方法会尝试将字符串音译为 ASCII 值：

```php
use Illuminate\Support\Str;

$string = Str::of('ü')->ascii();

// 'u'
```

<a id="method-fluent-str-basename" name="method-fluent-str-basename"></a>
#### `basename`

`basename` 方法将返回给定字符串末尾的名称部分：

```php
use Illuminate\Support\Str;

$string = Str::of('/foo/bar/baz')->basename();

// 'baz'
```

如有需要，你可以提供一个将从末尾部分移除的“扩展名”：

```php
use Illuminate\Support\Str;

$string = Str::of('/foo/bar/baz.jpg')->basename('.jpg');

// 'baz'
```

<a id="method-fluent-str-before" name="method-fluent-str-before"></a>
#### `before`

`before` 方法返回字符串中指定值之前的所有内容：

```php
use Illuminate\Support\Str;

$slice = Str::of('This is my name')->before('my name');

// 'This is '
```

<a id="method-fluent-str-before-last" name="method-fluent-str-before-last"></a>
#### `beforeLast`

`beforeLast` 方法返回字符串中指定值最后一次出现之前的所有内容：

```php
use Illuminate\Support\Str;

$slice = Str::of('This is my name')->beforeLast('is');

// 'This '
```

<a id="method-fluent-str-between" name="method-fluent-str-between"></a>
#### `between`

`between` 方法返回字符串中两个值之间的部分：

```php
use Illuminate\Support\Str;

$converted = Str::of('This is my name')->between('This', 'name');

// ' is my '
```

<a id="method-fluent-str-between-first" name="method-fluent-str-between-first"></a>
#### `betweenFirst`

`betweenFirst` 方法返回字符串中两个值之间尽可能小的部分：

```php
use Illuminate\Support\Str;

$converted = Str::of('[a] bc [d]')->betweenFirst('[', ']');

// 'a'
```

<a id="method-fluent-str-camel" name="method-fluent-str-camel"></a>
#### `camel`

`camel` 方法将给定的字符串转换为 `camelCase`：

```php
use Illuminate\Support\Str;

$converted = Str::of('foo_bar')->camel();

// 'fooBar'
```

<a id="method-fluent-str-char-at" name="method-fluent-str-char-at"></a>
#### `charAt`

`charAt` 方法返回指定索引处的字符。如果索引超出范围，则返回 `false`：

```php
use Illuminate\Support\Str;

$character = Str::of('This is my name.')->charAt(6);

// 's'
```

<a id="method-fluent-str-class-basename" name="method-fluent-str-class-basename"></a>
#### `classBasename`

`classBasename` 方法返回移除类命名空间后的给定类名：

```php
use Illuminate\Support\Str;

$class = Str::of('Foo\Bar\Baz')->classBasename();

// 'Baz'
```

<a id="method-fluent-str-chop-start" name="method-fluent-str-chop-start"></a>
#### `chopStart`

`chopStart` 方法仅在指定值出现在字符串开头时移除该值的第一次出现：

```php
use Illuminate\Support\Str;

$url = Str::of('https://laravel.com')->chopStart('https://');

// 'laravel.com'
```

你也可以传入一个数组。如果字符串以数组中的任何值开头，则会从字符串中移除该值：

```php
use Illuminate\Support\Str;

$url = Str::of('http://laravel.com')->chopStart(['https://', 'http://']);

// 'laravel.com'
```

<a id="method-fluent-str-chop-end" name="method-fluent-str-chop-end"></a>
#### `chopEnd`

`chopEnd` 方法仅在指定值出现在字符串末尾时移除该值的最后一次出现：

```php
use Illuminate\Support\Str;

$url = Str::of('https://laravel.com')->chopEnd('.com');

// 'https://laravel'
```

你也可以传入一个数组。如果字符串以数组中的任何值结尾，则会从字符串中移除该值：

```php
use Illuminate\Support\Str;

$url = Str::of('http://laravel.com')->chopEnd(['.com', '.io']);

// 'http://laravel'
```

<a id="method-fluent-str-contains" name="method-fluent-str-contains"></a>
#### `contains`

`contains` 方法判断给定的字符串是否包含指定值。默认情况下，该方法区分大小写：

```php
use Illuminate\Support\Str;

$contains = Str::of('This is my name')->contains('my');

// true
```

你也可以传入一个值数组，以判断给定的字符串是否包含数组中的任意一个值：

```php
use Illuminate\Support\Str;

$contains = Str::of('This is my name')->contains(['my', 'foo']);

// true
```

你可以将 `ignoreCase` 参数设为 `true` 来禁用区分大小写：

```php
use Illuminate\Support\Str;

$contains = Str::of('This is my name')->contains('MY', ignoreCase: true);

// true
```

<a id="method-fluent-str-contains-all" name="method-fluent-str-contains-all"></a>
#### `containsAll`

`containsAll` 方法判断给定的字符串是否包含给定数组中的所有值：

```php
use Illuminate\Support\Str;

$containsAll = Str::of('This is my name')->containsAll(['my', 'name']);

// true
```

你可以将 `ignoreCase` 参数设为 `true` 来禁用区分大小写：

```php
use Illuminate\Support\Str;

$containsAll = Str::of('This is my name')->containsAll(['MY', 'NAME'], ignoreCase: true);

// true
```

<a id="method-fluent-str-decrypt" name="method-fluent-str-decrypt"></a>
#### `decrypt`

`decrypt` 方法[解密](/php/docs/13.x/encryption)已加密的字符串：

```php
use Illuminate\Support\Str;

$decrypted = $encrypted->decrypt();

// 'secret'
```

与 `decrypt` 相反的操作，请参阅 [encrypt](#method-fluent-str-encrypt) 方法。

<a id="method-fluent-str-deduplicate" name="method-fluent-str-deduplicate"></a>
#### `deduplicate`

`deduplicate` 方法将给定字符串中连续出现的字符替换为该字符的单个实例。默认情况下，该方法对空格进行去重：

```php
use Illuminate\Support\Str;

$result = Str::of('The   Laravel   Framework')->deduplicate();

// The Laravel Framework
```

你可以通过将其他字符作为第一个参数传入该方法来指定要去重的字符：

```php
use Illuminate\Support\Str;

$result = Str::of('The---Laravel---Framework')->deduplicate('-');

// The-Laravel-Framework
```

<a id="method-fluent-str-dirname" name="method-fluent-str-dirname"></a>
#### `dirname`

`dirname` 方法返回给定字符串的父目录部分：

```php
use Illuminate\Support\Str;

$string = Str::of('/foo/bar/baz')->dirname();

// '/foo/bar'
```

如有必要，你可以指定希望从字符串中修剪的目录层级数：

```php
use Illuminate\Support\Str;

$string = Str::of('/foo/bar/baz')->dirname(2);

// '/foo'
```

<a id="method-fluent-str-doesnt-contain" name="method-fluent-str-doesnt-contain"></a>
#### `doesntContain()`

`doesntContain` 方法判断给定的字符串是否不包含指定值。该方法是 [contains](#method-fluent-str-contains) 方法的反向操作。默认情况下，该方法区分大小写：

```php
use Illuminate\Support\Str;

$doesntContain = Str::of('This is name')->doesntContain('my');

// true
```

你也可以传入一个值数组，以判断给定的字符串是否不包含数组中的任何值：

```php
use Illuminate\Support\Str;

$doesntContain = Str::of('This is name')->doesntContain(['my', 'framework']);

// true
```

你可以将 `ignoreCase` 参数设为 `true` 来禁用区分大小写：

```php
use Illuminate\Support\Str;

$doesntContain = Str::of('This is my name')->doesntContain('MY', ignoreCase: true);

// false
```
<a id="method-fluent-str-doesnt-end-with" name="method-fluent-str-doesnt-end-with"></a>
#### `doesntEndWith`

`doesntEndWith` 方法用于判断给定字符串是否不以指定值结尾：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->doesntEndWith('dog');

// true
```

你也可以传入一个值数组，以判断给定字符串是否不以数组中的任何值结尾：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->doesntEndWith(['this', 'foo']);

// true

$result = Str::of('This is my name')->doesntEndWith(['name', 'foo']);

// false
```

<a id="method-fluent-str-doesnt-start-with" name="method-fluent-str-doesnt-start-with"></a>
#### `doesntStartWith`

`doesntStartWith` 方法用于判断给定字符串是否不以指定值开头：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->doesntStartWith('That');

// true
```

你也可以传入一个值数组，以判断给定字符串是否不以数组中的任何值开头：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->doesntStartWith(['What', 'That', 'There']);

// true
```

<a id="method-fluent-str-encrypt" name="method-fluent-str-encrypt"></a>
#### `encrypt`

`encrypt` 方法用于[加密](/php/docs/13.x/encryption)该字符串：

```php
use Illuminate\Support\Str;

$encrypted = Str::of('secret')->encrypt();
```

关于 `encrypt` 的反向操作，请参阅 [decrypt](#method-fluent-str-decrypt) 方法。

<a id="method-fluent-str-ends-with" name="method-fluent-str-ends-with"></a>
#### `endsWith`

`endsWith` 方法用于判断给定字符串是否以指定值结尾：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->endsWith('name');

// true
```

你也可以传入一个值数组，以判断给定字符串是否以数组中的任意值结尾：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->endsWith(['name', 'foo']);

// true

$result = Str::of('This is my name')->endsWith(['this', 'foo']);

// false
```

<a id="method-fluent-str-exactly" name="method-fluent-str-exactly"></a>
#### `exactly`

`exactly` 方法用于判断给定字符串是否与另一个字符串完全匹配：

```php
use Illuminate\Support\Str;

$result = Str::of('Laravel')->exactly('Laravel');

// true
```

<a id="method-fluent-str-excerpt" name="method-fluent-str-excerpt"></a>
#### `excerpt`

`excerpt` 方法从字符串中提取与该字符串中首次出现的短语相匹配的摘要：

```php
use Illuminate\Support\Str;

$excerpt = Str::of('This is my name')->excerpt('my', [
    'radius' => 3
]);

// '...is my na...'
```

`radius` 选项（默认值为 `100`）允许你定义截断后字符串两侧应显示的字符数。

此外，你可以使用 `omission` 选项来更改将添加到截断字符串开头和结尾的字符串：

```php
use Illuminate\Support\Str;

$excerpt = Str::of('This is my name')->excerpt('name', [
    'radius' => 3,
    'omission' => '(...) '
]);

// '(...) my name'
```

<a id="method-fluent-str-explode" name="method-fluent-str-explode"></a>
#### `explode`

`explode` 方法按给定的分隔符拆分字符串，并返回一个包含拆分后各部分的集合：

```php
use Illuminate\Support\Str;

$collection = Str::of('foo bar baz')->explode(' ');

// collect(['foo', 'bar', 'baz'])
```

<a id="method-fluent-str-finish" name="method-fluent-str-finish"></a>
#### `finish`

如果字符串尚未以给定值结尾，`finish` 方法会向其末尾添加单个该值的实例：

```php
use Illuminate\Support\Str;

$adjusted = Str::of('this/string')->finish('/');

// this/string/

$adjusted = Str::of('this/string/')->finish('/');

// this/string/
```

<a id="method-fluent-str-from-base64" name="method-fluent-str-from-base64"></a>
#### `fromBase64`

`fromBase64` 方法用于解码给定的 Base64 字符串：

```php
use Illuminate\Support\Str;

$decoded = Str::of('TGFyYXZlbA==')->fromBase64();

// Laravel
```

<a id="method-fluent-str-hash" name="method-fluent-str-hash"></a>
#### `hash`

`hash` 方法使用给定的[算法](https://www.php.net/manual/en/function.hash-algos.php)对字符串进行哈希处理：

```php
use Illuminate\Support\Str;

$hashed = Str::of('secret')->hash(algorithm: 'sha256');

// '2bb80d537b1da3e38bd30361aa855686bde0eacd7162fef6a25fe97bf527a25b'
```

<a id="method-fluent-str-headline" name="method-fluent-str-headline"></a>
#### `headline`

`headline` 方法会将由大小写、连字符或下划线分隔的字符串转换为以空格分隔、且每个单词首字母大写的字符串：

```php
use Illuminate\Support\Str;

$headline = Str::of('taylor_otwell')->headline();

// Taylor Otwell

$headline = Str::of('EmailNotificationSent')->headline();

// Email Notification Sent
```

<a id="method-fluent-str-initials" name="method-fluent-str-initials"></a>
#### `initials`

`initials` 方法会将字符串转换为其首字母缩写：

```php
use Illuminate\Support\Str;

$initials = Str::of('Taylor Otwell')->initials()->upper();

// TO
```

<a id="method-fluent-str-inline-markdown" name="method-fluent-str-inline-markdown"></a>
#### `inlineMarkdown`

`inlineMarkdown` 方法使用 [CommonMark](https://commonmark.thephpleague.com/) 将 GitHub 风格的 Markdown 转换为行内 HTML。不过，与 `markdown` 方法不同的是，它不会将生成的所有 HTML 包裹在块级元素中：

```php
use Illuminate\Support\Str;

$html = Str::of('**Laravel**')->inlineMarkdown();

// <strong>Laravel</strong>
```

#### Markdown 安全性

默认情况下，Markdown 支持原生 HTML，这在处理原始用户输入时会暴露跨站脚本（XSS）漏洞。根据 [CommonMark 安全文档](https://commonmark.thephpleague.com/security/)，你可以使用 `html_input` 选项对原生 HTML 进行转义或剥离，并使用 `allow_unsafe_links` 选项指定是否允许不安全的链接。如果你需要允许部分原生 HTML，应将编译后的 Markdown 传入 HTML Purifier 进行净化：

```php
use Illuminate\Support\Str;

Str::of('Inject: <script>alert("Hello XSS!");</script>')->inlineMarkdown([
    'html_input' => 'strip',
    'allow_unsafe_links' => false,
]);

// Inject: alert(&quot;Hello XSS!&quot;);
```

<a id="method-fluent-str-is" name="method-fluent-str-is"></a>
#### `is`

`is` 方法用于判断给定字符串是否匹配指定模式。星号可用作通配符：

```php
use Illuminate\Support\Str;

$matches = Str::of('foobar')->is('foo*');

// true

$matches = Str::of('foobar')->is('baz*');

// false
```

<a id="method-fluent-str-is-ascii" name="method-fluent-str-is-ascii"></a>
#### `isAscii`

`isAscii` 方法用于判断给定字符串是否为 ASCII 字符串：

```php
use Illuminate\Support\Str;

$result = Str::of('Taylor')->isAscii();

// true

$result = Str::of('ü')->isAscii();

// false
```

<a id="method-fluent-str-is-blank" name="method-fluent-str-is-blank"></a>
#### `isBlank`

`isBlank` 方法用于判断给定字符串是否为空白。如果字符串为空或仅包含空白字符，则视为空白：

```php
use Illuminate\Support\Str;

$result = Str::of('   ')->isBlank();

// true

$result = Str::of('<p> </p>')->stripTags()->isBlank();

// true

$result = Str::of('0')->isBlank();

// false
```

<a id="method-fluent-str-is-not-blank" name="method-fluent-str-is-not-blank"></a>
#### `isNotBlank`

`isNotBlank` 方法用于判断给定字符串是否不为空白：

```php
use Illuminate\Support\Str;

$result = Str::of('   ')->isNotBlank();

// false

$result = Str::of('Laravel')->isNotBlank();

// true
```

<a id="method-fluent-str-is-empty" name="method-fluent-str-is-empty"></a>
#### `isEmpty`

`isEmpty` 方法用于判断给定字符串是否为空：

```php
use Illuminate\Support\Str;

$result = Str::of('  ')->trim()->isEmpty();

// true

$result = Str::of('Laravel')->trim()->isEmpty();

// false
```

<a id="method-fluent-str-is-not-empty" name="method-fluent-str-is-not-empty"></a>
#### `isNotEmpty`

`isNotEmpty` 方法用于判断给定字符串是否不为空：

```php
use Illuminate\Support\Str;

$result = Str::of('  ')->trim()->isNotEmpty();

// false

$result = Str::of('Laravel')->trim()->isNotEmpty();

// true
```

<a id="method-fluent-str-is-json" name="method-fluent-str-is-json"></a>
#### `isJson`

`isJson` 方法用于判断给定字符串是否为有效的 JSON：

```php
use Illuminate\Support\Str;

$result = Str::of('[1,2,3]')->isJson();

// true

$result = Str::of('{"first": "John", "last": "Doe"}')->isJson();

// true

$result = Str::of('{first: "John", last: "Doe"}')->isJson();

// false
```

<a id="method-fluent-str-is-ulid" name="method-fluent-str-is-ulid"></a>
#### `isUlid`

`isUlid` 方法用于判断给定字符串是否为 ULID：

```php
use Illuminate\Support\Str;

$result = Str::of('01gd6r360bp37zj17nxb55yv40')->isUlid();

// true

$result = Str::of('Taylor')->isUlid();

// false
```

<a id="method-fluent-str-is-url" name="method-fluent-str-is-url"></a>
#### `isUrl`

`isUrl` 方法用于判断给定字符串是否为 URL：

```php
use Illuminate\Support\Str;

$result = Str::of('http://example.com')->isUrl();

// true

$result = Str::of('Taylor')->isUrl();

// false
```

`isUrl` 方法将多种协议视为有效。不过，你可以通过向 `isUrl` 方法传入协议列表来指定哪些协议应被视为有效：

```php
$result = Str::of('http://example.com')->isUrl(['http', 'https']);
```

<a id="method-fluent-str-is-uuid" name="method-fluent-str-is-uuid"></a>
#### `isUuid`

`isUuid` 方法用于判断给定字符串是否为 UUID：

```php
use Illuminate\Support\Str;

$result = Str::of('5ace9ab9-e9cf-4ec6-a19d-5881212a452c')->isUuid();

// true

$result = Str::of('Taylor')->isUuid();

// false
```

你还可以按版本（1、3、4、5、6、7 或 8）验证给定的 UUID 是否符合 UUID 规范：

```php
use Illuminate\Support\Str;

$isUuid = Str::of('a0a2a2d2-0b87-4a18-83f2-2529882be2de')->isUuid(version: 4);

// true

$isUuid = Str::of('a0a2a2d2-0b87-4a18-83f2-2529882be2de')->isUuid(version: 1);

// false
```

<a id="method-fluent-str-kebab" name="method-fluent-str-kebab"></a>
#### `kebab`

`kebab` 方法将给定字符串转换为 `kebab-case`：

```php
use Illuminate\Support\Str;

$converted = Str::of('fooBar')->kebab();

// foo-bar
```

<a id="method-fluent-str-lcfirst" name="method-fluent-str-lcfirst"></a>
#### `lcfirst`

`lcfirst` 方法返回首字符小写的给定字符串：

```php
use Illuminate\Support\Str;

$string = Str::of('Foo Bar')->lcfirst();

// foo Bar
```

<a id="method-fluent-str-length" name="method-fluent-str-length"></a>
#### `length`

`length` 方法返回给定字符串的长度：

```php
use Illuminate\Support\Str;

$length = Str::of('Laravel')->length();

// 7
```

<a id="method-fluent-str-limit" name="method-fluent-str-limit"></a>
#### `limit`

`limit` 方法将给定字符串截断为指定长度：

```php
use Illuminate\Support\Str;

$truncated = Str::of('The quick brown fox jumps over the lazy dog')->limit(20);

// The quick brown fox...
```

你还可以传入第二个参数，以更改将追加到截断字符串末尾的字符串：

```php
$truncated = Str::of('The quick brown fox jumps over the lazy dog')->limit(20, ' (...)');

// The quick brown fox (...)
```

如果你希望在截断字符串时保留完整单词，可以使用 `preserveWords` 参数。当该参数为 `true` 时，字符串将在最近的完整单词边界处截断：

```php
$truncated = Str::of('The quick brown fox')->limit(12, preserveWords: true);

// The quick...
```

<a id="method-fluent-str-lower" name="method-fluent-str-lower"></a>
#### `lower`

`lower` 方法将给定字符串转换为小写：

```php
use Illuminate\Support\Str;

$result = Str::of('LARAVEL')->lower();

// 'laravel'
```

<a id="method-fluent-str-markdown" name="method-fluent-str-markdown"></a>
#### `markdown`

`markdown` 方法将 GitHub 风格的 Markdown 转换为 HTML：

```php
use Illuminate\Support\Str;

$html = Str::of('# Laravel')->markdown();

// <h1>Laravel</h1>

$html = Str::of('# Taylor <b>Otwell</b>')->markdown([
    'html_input' => 'strip',
]);

// <h1>Taylor Otwell</h1>
```

#### Markdown 安全性

默认情况下，Markdown 支持原生 HTML，这在处理原始用户输入时会暴露跨站脚本（XSS）漏洞。根据 [CommonMark 安全文档](https://commonmark.thephpleague.com/security/)，你可以使用 `html_input` 选项对原生 HTML 进行转义或剥离，并使用 `allow_unsafe_links` 选项指定是否允许不安全的链接。如果你需要允许部分原生 HTML，应将编译后的 Markdown 传入 HTML Purifier 进行净化：

```php
use Illuminate\Support\Str;

Str::of('Inject: <script>alert("Hello XSS!");</script>')->markdown([
    'html_input' => 'strip',
    'allow_unsafe_links' => false,
]);

// <p>Inject: alert(&quot;Hello XSS!&quot;);</p>
```

<a id="method-fluent-str-mask" name="method-fluent-str-mask"></a>
#### `mask`

`mask` 方法使用重复字符对字符串的一部分进行掩码处理，可用于混淆电子邮件地址和电话号码等字符串片段：

```php
use Illuminate\Support\Str;

$string = Str::of('taylor@example.com')->mask('*', 3);

// tay***************
```

如有需要，你可以将负数作为 `mask` 方法的第二个或第三个参数，这将指示该方法从字符串末尾的指定距离处开始掩码：

```php
$string = Str::of('taylor@example.com')->mask('*', -15, 3);

// tay***@example.com

$string = Str::of('taylor@example.com')->mask('*', 4, -4);

// tayl**********.com
```

<a id="method-fluent-str-match" name="method-fluent-str-match"></a>
#### `match`

`match` 方法将返回字符串中匹配给定正则表达式模式的部分：

```php
use Illuminate\Support\Str;

$result = Str::of('foo bar')->match('/bar/');

// 'bar'

$result = Str::of('foo bar')->match('/foo (.*)/');

// 'bar'
```

<a id="method-fluent-str-match-all" name="method-fluent-str-match-all"></a>
#### `matchAll`

`matchAll` 方法将返回一个集合，其中包含字符串中匹配给定正则表达式模式的各个部分：

```php
use Illuminate\Support\Str;

$result = Str::of('bar foo bar')->matchAll('/bar/');

// collect(['bar', 'bar'])
```

如果你在表达式中指定了匹配组，Laravel 将返回包含第一个匹配组匹配结果的集合：

```php
use Illuminate\Support\Str;

$result = Str::of('bar fun bar fly')->matchAll('/f(\w*)/');

// collect(['un', 'ly']);
```

如果未找到匹配项，将返回一个空集合。

<a id="method-fluent-str-is-match" name="method-fluent-str-is-match"></a>
#### `isMatch`

如果字符串匹配给定的正则表达式，`isMatch` 方法将返回 `true`：

```php
use Illuminate\Support\Str;

$result = Str::of('foo bar')->isMatch('/foo (.*)/');

// true

$result = Str::of('laravel')->isMatch('/foo (.*)/');

// false
```

<a id="method-fluent-str-new-line" name="method-fluent-str-new-line"></a>
#### `newLine`

`newLine` 方法向字符串末尾追加一个“行尾”字符：

```php
use Illuminate\Support\Str;

$padded = Str::of('Laravel')->newLine()->append('Framework');

// 'Laravel
//  Framework'
```

<a id="method-fluent-str-padboth" name="method-fluent-str-padboth"></a>
#### `padBoth`

`padBoth` 方法封装了 PHP 的 `str_pad` 函数，在字符串两侧填充另一个字符串，直到最终字符串达到所需长度：

```php
use Illuminate\Support\Str;

$padded = Str::of('James')->padBoth(10, '_');

// '__James___'

$padded = Str::of('James')->padBoth(10);

// '  James   '
```

<a id="method-fluent-str-padleft" name="method-fluent-str-padleft"></a>
#### `padLeft`

`padLeft` 方法封装了 PHP 的 `str_pad` 函数，在字符串左侧填充另一个字符串，直到最终字符串达到所需长度：

```php
use Illuminate\Support\Str;

$padded = Str::of('James')->padLeft(10, '-=');

// '-=-=-James'

$padded = Str::of('James')->padLeft(10);

// '     James'
```

<a id="method-fluent-str-padright" name="method-fluent-str-padright"></a>
#### `padRight`

`padRight` 方法封装了 PHP 的 `str_pad` 函数，在字符串右侧填充另一个字符串，直到最终字符串达到所需长度：

```php
use Illuminate\Support\Str;

$padded = Str::of('James')->padRight(10, '-');

// 'James-----'

$padded = Str::of('James')->padRight(10);

// 'James     '
```

<a id="method-fluent-str-pipe" name="method-fluent-str-pipe"></a>
#### `pipe`

`pipe` 方法允许你通过将当前字符串值传递给给定的可调用对象来转换该字符串：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$hash = Str::of('Laravel')->pipe('md5')->prepend('Checksum: ');

// 'Checksum: a5c95b86291ea299fcbe64458ed12702'

$closure = Str::of('foo')->pipe(function (Stringable $str) {
    return 'bar';
});

// 'bar'
```

<a id="method-fluent-str-counted" name="method-fluent-str-counted"></a>
#### `counted`

`counted` 方法根据给定的数量将单数单词字符串转换为其单数或复数形式，并在结果前加上格式化后的数量：

```php
use Illuminate\Support\Str;

$label = Str::of('order')->counted(1);

// 1 order

$label = Str::of('order')->counted(1000);

// 1,000 orders
```

<a id="method-fluent-str-plural" name="method-fluent-str-plural"></a>
#### `plural`

`plural` 方法将单数单词字符串转换为其复数形式。此函数支持 [Laravel 复数处理器支持的任何语言](/php/docs/13.x/localization#pluralization-language)：

```php
use Illuminate\Support\Str;

$plural = Str::of('car')->plural();

// cars

$plural = Str::of('child')->plural();

// children
```

你可以向该函数传入一个整数参数，以获取该字符串的单数或复数形式：

```php
use Illuminate\Support\Str;

$plural = Str::of('child')->plural(2);

// children

$plural = Str::of('child')->plural(1);

// child
```

你可以提供 `prependCount` 参数，在复数化字符串前加上格式化后的 `$count`：

```php
use Illuminate\Support\Str;

$label = Str::of('car')->plural(1000, prependCount: true);

// 1,000 cars
```

<a id="method-fluent-str-position" name="method-fluent-str-position"></a>
#### `position`

`position` 方法返回子字符串在字符串中首次出现的位置。如果字符串中不存在该子字符串，则返回 `false`：

```php
use Illuminate\Support\Str;

$position = Str::of('Hello, World!')->position('Hello');

// 0

$position = Str::of('Hello, World!')->position('W');

// 7
```

<a id="method-fluent-str-prepend" name="method-fluent-str-prepend"></a>
#### `prepend`

`prepend` 方法将给定值前置到字符串开头：

```php
use Illuminate\Support\Str;

$string = Str::of('Framework')->prepend('Laravel ');

// Laravel Framework
```

<a id="method-fluent-str-remove" name="method-fluent-str-remove"></a>
#### `remove`

`remove` 方法从字符串中移除给定值或值数组：

```php
use Illuminate\Support\Str;

$string = Str::of('Arkansas is quite beautiful!')->remove('quite ');

// Arkansas is beautiful!
```

你也可以传入 `false` 作为第二个参数，以便在移除字符串时忽略大小写。

<a id="method-fluent-str-repeat" name="method-fluent-str-repeat"></a>
#### `repeat`

`repeat` 方法重复给定的字符串：

```php
use Illuminate\Support\Str;

$repeated = Str::of('a')->repeat(5);

// aaaaa
```

<a id="method-fluent-str-replace" name="method-fluent-str-replace"></a>
#### `replace`

`replace` 方法替换字符串中的给定字符串：

```php
use Illuminate\Support\Str;

$replaced = Str::of('Laravel 6.x')->replace('6.x', '7.x');

// Laravel 7.x
```

`replace` 方法还接受一个 `caseSensitive` 参数。默认情况下，`replace` 方法区分大小写：

```php
$replaced = Str::of('macOS 13.x')->replace(
    'macOS', 'iOS', caseSensitive: false
);
```

<a id="method-fluent-str-replace-array" name="method-fluent-str-replace-array"></a>
#### `replaceArray`

`replaceArray` 方法使用数组按顺序替换字符串中的给定值：

```php
use Illuminate\Support\Str;

$string = 'The event will take place between ? and ?';

$replaced = Str::of($string)->replaceArray('?', ['8:30', '9:00']);

// The event will take place between 8:30 and 9:00
```

<a id="method-fluent-str-replace-first" name="method-fluent-str-replace-first"></a>
#### `replaceFirst`

`replaceFirst` 方法替换给定值在字符串中首次出现的位置：

```php
use Illuminate\Support\Str;

$replaced = Str::of('the quick brown fox jumps over the lazy dog')->replaceFirst('the', 'a');

// a quick brown fox jumps over the lazy dog
```

<a id="method-fluent-str-replace-last" name="method-fluent-str-replace-last"></a>
#### `replaceLast`

`replaceLast` 方法替换给定值在字符串中最后一次出现的位置：

```php
use Illuminate\Support\Str;

$replaced = Str::of('the quick brown fox jumps over the lazy dog')->replaceLast('the', 'a');

// the quick brown fox jumps over a lazy dog
```

<a id="method-fluent-str-replace-matches" name="method-fluent-str-replace-matches"></a>
#### `replaceMatches`

`replaceMatches` 方法将字符串中所有匹配指定模式的部分替换为给定的替换字符串：

```php
use Illuminate\Support\Str;

$replaced = Str::of('(+1) 501-555-1000')->replaceMatches('/[^A-Za-z0-9]++/', '');

// '15015551000'
```

`replaceMatches` 方法还接受一个闭包，字符串中每个匹配给定模式的部分都会调用该闭包，从而允许你在闭包内执行替换逻辑并返回替换后的值：

```php
use Illuminate\Support\Str;

$replaced = Str::of('123')->replaceMatches('/\d/', function (array $matches) {
    return '['.$matches[0].']';
});

// '[1][2][3]'
```

<a id="method-fluent-str-replace-start" name="method-fluent-str-replace-start"></a>
#### `replaceStart`

`replaceStart` 方法仅在给定值出现在字符串开头时才替换其首次出现的位置：

```php
use Illuminate\Support\Str;

$replaced = Str::of('Hello World')->replaceStart('Hello', 'Laravel');

// Laravel World

$replaced = Str::of('Hello World')->replaceStart('World', 'Laravel');

// Hello World
```

<a id="method-fluent-str-replace-end" name="method-fluent-str-replace-end"></a>
#### `replaceEnd`

`replaceEnd` 方法仅在给定值出现在字符串末尾时才替换其最后一次出现的位置：

```php
use Illuminate\Support\Str;

$replaced = Str::of('Hello World')->replaceEnd('World', 'Laravel');

// Hello Laravel

$replaced = Str::of('Hello World')->replaceEnd('Hello', 'Laravel');

// Hello World
```

<a id="method-fluent-str-scan" name="method-fluent-str-scan"></a>
#### `scan`

`scan` 方法根据 [PHP `sscanf` 函数](https://www.php.net/manual/en/function.sscanf.php)支持的格式，将字符串中的输入解析到一个集合中：

```php
use Illuminate\Support\Str;

$collection = Str::of('filename.jpg')->scan('%[^.].%s');

// collect(['filename', 'jpg'])
```

<a id="method-fluent-str-singular" name="method-fluent-str-singular"></a>
#### `singular`

`singular` 方法将字符串转换为其单数形式。此函数支持 [Laravel 复数处理器支持的任何语言](/php/docs/13.x/localization#pluralization-language)：

```php
use Illuminate\Support\Str;

$singular = Str::of('cars')->singular();

// car

$singular = Str::of('children')->singular();

// child
```

<a id="method-fluent-str-slug" name="method-fluent-str-slug"></a>
#### `slug`

`slug` 方法从给定字符串生成对 URL 友好的“slug”：

```php
use Illuminate\Support\Str;

$slug = Str::of('Laravel Framework')->slug('-');

// laravel-framework
```

<a id="method-fluent-str-snake" name="method-fluent-str-snake"></a>
#### `snake`

`snake` 方法将给定字符串转换为 `snake_case`：

```php
use Illuminate\Support\Str;

$converted = Str::of('fooBar')->snake();

// foo_bar
```
<a id="method-fluent-str-split" name="method-fluent-str-split"></a>
#### `split`

`split` 方法使用正则表达式将字符串拆分为集合：

```php
use Illuminate\Support\Str;

$segments = Str::of('one, two, three')->split('/[\s,]+/');

// collect(["one", "two", "three"])
```

<a id="method-fluent-str-squish" name="method-fluent-str-squish"></a>
#### `squish`

`squish` 方法移除字符串中所有多余的空白字符，包括单词之间多余的空白字符：

```php
use Illuminate\Support\Str;

$string = Str::of('    laravel    framework    ')->squish();

// laravel framework
```

<a id="method-fluent-str-start" name="method-fluent-str-start"></a>
#### `start`

如果给定字符串尚未以指定值开头，`start` 方法会在字符串开头添加一个该值的实例：

```php
use Illuminate\Support\Str;

$adjusted = Str::of('this/string')->start('/');

// /this/string

$adjusted = Str::of('/this/string')->start('/');

// /this/string
```

<a id="method-fluent-str-starts-with" name="method-fluent-str-starts-with"></a>
#### `startsWith`

`startsWith` 方法用于判断给定字符串是否以给定值开头：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->startsWith('This');

// true
```

你也可以传入一个值数组，以判断给定字符串是否以数组中的任意一个值开头：

```php
use Illuminate\Support\Str;

$result = Str::of('This is my name')->startsWith(['This', 'That']);

// true
```

<a id="method-fluent-str-strip-tags" name="method-fluent-str-strip-tags"></a>
#### `stripTags`

`stripTags` 方法用于移除字符串中的所有 HTML 和 PHP 标签：

```php
use Illuminate\Support\Str;

$result = Str::of('<a href="https://laravel.com">Taylor <b>Otwell</b></a>')->stripTags();

// Taylor Otwell

$result = Str::of('<a href="https://laravel.com">Taylor <b>Otwell</b></a>')->stripTags('<b>');

// Taylor <b>Otwell</b>
```

<a id="method-fluent-str-studly" name="method-fluent-str-studly"></a>
#### `studly`

`studly` 方法将给定字符串转换为 `StudlyCase`：

```php
use Illuminate\Support\Str;

$converted = Str::of('foo_bar')->studly();

// FooBar
```

<a id="method-fluent-str-substr" name="method-fluent-str-substr"></a>
#### `substr`

`substr` 方法返回由给定的起始位置和长度参数指定的字符串部分：

```php
use Illuminate\Support\Str;

$string = Str::of('Laravel Framework')->substr(8);

// Framework

$string = Str::of('Laravel Framework')->substr(8, 5);

// Frame
```

<a id="method-fluent-str-substrreplace" name="method-fluent-str-substrreplace"></a>
#### `substrReplace`

`substrReplace` 方法替换字符串中某一部分的文本，从第二个参数指定的位置开始，并替换第三个参数指定的字符数。向该方法的第三个参数传入 `0` 将会在指定位置插入字符串，而不会替换字符串中任何现有的字符：

```php
use Illuminate\Support\Str;

$string = Str::of('1300')->substrReplace(':', 2);

// 13:

$string = Str::of('The Framework')->substrReplace(' Laravel', 3, 0);

// The Laravel Framework
```

<a id="method-fluent-str-swap" name="method-fluent-str-swap"></a>
#### `swap`

`swap` 方法使用 PHP 的 `strtr` 函数替换字符串中的多个值：

```php
use Illuminate\Support\Str;

$string = Str::of('Tacos are great!')
    ->swap([
        'Tacos' => 'Burritos',
        'great' => 'fantastic',
    ]);

// Burritos are fantastic!
```

<a id="method-fluent-str-take" name="method-fluent-str-take"></a>
#### `take`

`take` 方法从字符串开头返回指定数量的字符：

```php
use Illuminate\Support\Str;

$taken = Str::of('Build something amazing!')->take(5);

// Build
```

<a id="method-fluent-str-tap" name="method-fluent-str-tap"></a>
#### `tap`

`tap` 方法将字符串传递给给定闭包，使你能够检查并与该字符串交互，同时不会影响字符串本身。无论闭包返回什么，`tap` 方法都会返回原始字符串：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('Laravel')
    ->append(' Framework')
    ->tap(function (Stringable $string) {
        dump('String after append: '.$string);
    })
    ->upper();

// LARAVEL FRAMEWORK
```

<a id="method-fluent-str-test" name="method-fluent-str-test"></a>
#### `test`

`test` 方法用于判断字符串是否匹配给定的正则表达式模式：

```php
use Illuminate\Support\Str;

$result = Str::of('Laravel Framework')->test('/Laravel/');

// true
```

<a id="method-fluent-str-title" name="method-fluent-str-title"></a>
#### `title`

`title` 方法将给定字符串转换为 `Title Case`：

```php
use Illuminate\Support\Str;

$converted = Str::of('a nice title uses the correct case')->title();

// A Nice Title Uses The Correct Case
```

<a id="method-fluent-str-to-base64" name="method-fluent-str-to-base64"></a>
#### `toBase64`

`toBase64` 方法将给定字符串转换为 Base64：

```php
use Illuminate\Support\Str;

$base64 = Str::of('Laravel')->toBase64();

// TGFyYXZlbA==
```

<a id="method-fluent-str-to-html-string" name="method-fluent-str-to-html-string"></a>
#### `toHtmlString`

`toHtmlString` 方法将给定字符串转换为 `Illuminate\Support\HtmlString` 实例，该实例在 Blade 模板中渲染时不会被转义：

```php
use Illuminate\Support\Str;

$htmlString = Str::of('Nuno Maduro')->toHtmlString();
```

<a id="method-fluent-str-to-uri" name="method-fluent-str-to-uri"></a>
#### `toUri`

`toUri` 方法将给定字符串转换为 [Illuminate\Support\Uri](/php/docs/13.x/helpers#uri) 实例：

```php
use Illuminate\Support\Str;

$uri = Str::of('https://example.com')->toUri();
```

<a id="method-fluent-str-transliterate" name="method-fluent-str-transliterate"></a>
#### `transliterate`

`transliterate` 方法会尝试将给定字符串转换为最接近的 ASCII 表示形式：

```php
use Illuminate\Support\Str;

$email = Str::of('ⓣⓔⓢⓣ@ⓛⓐⓡⓐⓥⓔⓛ.ⓒⓞⓜ')->transliterate();

// 'test@laravel.com'
```

<a id="method-fluent-str-trim" name="method-fluent-str-trim"></a>
#### `trim`

`trim` 方法用于修剪给定字符串。与 PHP 原生的 `trim` 函数不同，Laravel 的 `trim` 方法还会移除 Unicode 空白字符：

```php
use Illuminate\Support\Str;

$string = Str::of('  Laravel  ')->trim();

// 'Laravel'

$string = Str::of('/Laravel/')->trim('/');

// 'Laravel'
```

<a id="method-fluent-str-ltrim" name="method-fluent-str-ltrim"></a>
#### `ltrim`

`ltrim` 方法用于修剪字符串的左侧。与 PHP 原生的 `ltrim` 函数不同，Laravel 的 `ltrim` 方法还会移除 Unicode 空白字符：

```php
use Illuminate\Support\Str;

$string = Str::of('  Laravel  ')->ltrim();

// 'Laravel  '

$string = Str::of('/Laravel/')->ltrim('/');

// 'Laravel/'
```

<a id="method-fluent-str-rtrim" name="method-fluent-str-rtrim"></a>
#### `rtrim`

`rtrim` 方法用于修剪给定字符串的右侧。与 PHP 原生的 `rtrim` 函数不同，Laravel 的 `rtrim` 方法还会移除 Unicode 空白字符：

```php
use Illuminate\Support\Str;

$string = Str::of('  Laravel  ')->rtrim();

// '  Laravel'

$string = Str::of('/Laravel/')->rtrim('/');

// '/Laravel'
```

<a id="method-fluent-str-ucfirst" name="method-fluent-str-ucfirst"></a>
#### `ucfirst`

`ucfirst` 方法返回首字符大写的给定字符串：

```php
use Illuminate\Support\Str;

$string = Str::of('foo bar')->ucfirst();

// Foo bar
```

<a id="method-fluent-str-ucsplit" name="method-fluent-str-ucsplit"></a>
#### `ucsplit`

`ucsplit` 方法按大写字符将给定字符串拆分为集合：

```php
use Illuminate\Support\Str;

$string = Str::of('Foo Bar')->ucsplit();

// collect(['Foo ', 'Bar'])
```

<a id="method-fluent-str-ucwords" name="method-fluent-str-ucwords"></a>
#### `ucwords`

`ucwords` 方法将给定字符串中每个单词的首字符转换为大写：

```php
use Illuminate\Support\Str;

$string = Str::of('laravel framework')->ucwords();

// Laravel Framework
```

<a id="method-fluent-str-unwrap" name="method-fluent-str-unwrap"></a>
#### `unwrap`

`unwrap` 方法从给定字符串的开头和结尾移除指定的字符串：

```php
use Illuminate\Support\Str;

Str::of('-Laravel-')->unwrap('-');

// Laravel

Str::of('{framework: "Laravel"}')->unwrap('{', '}');

// framework: "Laravel"
```

<a id="method-fluent-str-upper" name="method-fluent-str-upper"></a>
#### `upper`

`upper` 方法将给定字符串转换为大写：

```php
use Illuminate\Support\Str;

$adjusted = Str::of('laravel')->upper();

// LARAVEL
```

<a id="method-fluent-str-when" name="method-fluent-str-when"></a>
#### `when`

如果给定条件为 `true`，`when` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('Taylor')
    ->when(true, function (Stringable $string) {
        return $string->append(' Otwell');
    });

// 'Taylor Otwell'
```

如有必要，你可以将另一个闭包作为第三个参数传递给 `when` 方法。如果条件参数求值为 `false`，则会执行该闭包。

<a id="method-fluent-str-when-contains" name="method-fluent-str-when-contains"></a>
#### `whenContains`

如果字符串包含给定值，`whenContains` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('tony stark')
    ->whenContains('tony', function (Stringable $string) {
        return $string->title();
    });

// 'Tony Stark'
```

如有必要，你可以将另一个闭包作为第三个参数传入。如果字符串不包含给定值，则会调用该闭包。

你也可以传入一个值数组，以判断给定字符串是否包含数组中的任意一个值：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('tony stark')
    ->whenContains(['tony', 'hulk'], function (Stringable $string) {
        return $string->title();
    });

// Tony Stark
```

<a id="method-fluent-str-when-contains-all" name="method-fluent-str-when-contains-all"></a>
#### `whenContainsAll`

如果字符串包含所有给定的子字符串，`whenContainsAll` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('tony stark')
    ->whenContainsAll(['tony', 'stark'], function (Stringable $string) {
        return $string->title();
    });

// 'Tony Stark'
```

如有必要，你可以将另一个闭包作为第三个参数传入。如果条件参数求值为 `false`，则会调用该闭包。

<a id="method-fluent-str-when-doesnt-end-with" name="method-fluent-str-when-doesnt-end-with"></a>
#### `whenDoesntEndWith`

如果字符串不以给定的子字符串结尾，`whenDoesntEndWith` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('disney world')->whenDoesntEndWith('land', function (Stringable $string) {
    return $string->title();
});

// 'Disney World'
```

<a id="method-fluent-str-when-doesnt-start-with" name="method-fluent-str-when-doesnt-start-with"></a>
#### `whenDoesntStartWith`

如果字符串不以给定的子字符串开头，`whenDoesntStartWith` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('disney world')->whenDoesntStartWith('sea', function (Stringable $string) {
    return $string->title();
});

// 'Disney World'
```

<a id="method-fluent-str-when-empty" name="method-fluent-str-when-empty"></a>
#### `whenEmpty`

如果字符串为空，`whenEmpty` 方法会调用给定的闭包。如果闭包返回了一个值，该值也会由 `whenEmpty` 方法返回。如果闭包没有返回值，则会返回链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('  ')->trim()->whenEmpty(function (Stringable $string) {
    return $string->prepend('Laravel');
});

// 'Laravel'
```

<a id="method-fluent-str-when-not-empty" name="method-fluent-str-when-not-empty"></a>
#### `whenNotEmpty`

如果字符串不为空，`whenNotEmpty` 方法会调用给定的闭包。如果闭包返回了一个值，该值也会由 `whenNotEmpty` 方法返回。如果闭包没有返回值，则会返回链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('Framework')->whenNotEmpty(function (Stringable $string) {
    return $string->prepend('Laravel ');
});

// 'Laravel Framework'
```

<a id="method-fluent-str-when-starts-with" name="method-fluent-str-when-starts-with"></a>
#### `whenStartsWith`

如果字符串以给定的子字符串开头，`whenStartsWith` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('disney world')->whenStartsWith('disney', function (Stringable $string) {
    return $string->title();
});

// 'Disney World'
```

<a id="method-fluent-str-when-ends-with" name="method-fluent-str-when-ends-with"></a>
#### `whenEndsWith`

如果字符串以给定的子字符串结尾，`whenEndsWith` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('disney world')->whenEndsWith('world', function (Stringable $string) {
    return $string->title();
});

// 'Disney World'
```

<a id="method-fluent-str-when-exactly" name="method-fluent-str-when-exactly"></a>
#### `whenExactly`

如果字符串与给定字符串完全匹配，`whenExactly` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('laravel')->whenExactly('laravel', function (Stringable $string) {
    return $string->title();
});

// 'Laravel'
```

<a id="method-fluent-str-when-not-exactly" name="method-fluent-str-when-not-exactly"></a>
#### `whenNotExactly`

如果字符串与给定字符串不完全匹配，`whenNotExactly` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('framework')->whenNotExactly('laravel', function (Stringable $string) {
    return $string->title();
});

// 'Framework'
```

<a id="method-fluent-str-when-is" name="method-fluent-str-when-is"></a>
#### `whenIs`

如果字符串匹配给定模式，`whenIs` 方法会调用给定的闭包。星号可用作通配符。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('foo/bar')->whenIs('foo/*', function (Stringable $string) {
    return $string->append('/baz');
});

// 'foo/bar/baz'
```

<a id="method-fluent-str-when-is-ascii" name="method-fluent-str-when-is-ascii"></a>
#### `whenIsAscii`

如果字符串为 7 位 ASCII，`whenIsAscii` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('laravel')->whenIsAscii(function (Stringable $string) {
    return $string->title();
});

// 'Laravel'
```

<a id="method-fluent-str-when-is-ulid" name="method-fluent-str-when-is-ulid"></a>
#### `whenIsUlid`

如果字符串是有效的 ULID，`whenIsUlid` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;

$string = Str::of('01gd6r360bp37zj17nxb55yv40')->whenIsUlid(function (Stringable $string) {
    return $string->substr(0, 8);
});

// '01gd6r36'
```

<a id="method-fluent-str-when-is-uuid" name="method-fluent-str-when-is-uuid"></a>
#### `whenIsUuid`

如果字符串是有效的 UUID，`whenIsUuid` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('a0a2a2d2-0b87-4a18-83f2-2529882be2de')->whenIsUuid(function (Stringable $string) {
    return $string->substr(0, 8);
});

// 'a0a2a2d2'
```

<a id="method-fluent-str-when-test" name="method-fluent-str-when-test"></a>
#### `whenTest`

如果字符串匹配给定的正则表达式，`whenTest` 方法会调用给定的闭包。该闭包将接收链式字符串实例：

```php
use Illuminate\Support\Str;
use Illuminate\Support\Stringable;

$string = Str::of('laravel framework')->whenTest('/laravel/', function (Stringable $string) {
    return $string->title();
});

// 'Laravel Framework'
```

<a id="method-fluent-str-word-count" name="method-fluent-str-word-count"></a>
#### `wordCount`

`wordCount` 方法返回字符串包含的单词数量：

```php
use Illuminate\Support\Str;

Str::of('Hello, world!')->wordCount(); // 2
```

<a id="method-fluent-str-words" name="method-fluent-str-words"></a>
#### `words`

`words` 方法用于限制字符串中的单词数量。如有必要，你可以指定一个将追加到截断字符串末尾的额外字符串：

```php
use Illuminate\Support\Str;

$string = Str::of('Perfectly balanced, as all things should be.')->words(3, ' >>>');

// Perfectly balanced, as >>>
```

<a id="method-fluent-str-wrap" name="method-fluent-str-wrap"></a>
#### `wrap`

`wrap` 方法使用一个额外字符串或一对字符串包裹给定的字符串：

```php
use Illuminate\Support\Str;

Str::of('Laravel')->wrap('"');

// "Laravel"

Str::of('is')->wrap(before: 'This ', after: ' Laravel!');

// This is Laravel!
```
