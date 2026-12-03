# 字符串

- [简介](#introduction)
- [可用方法](#available-methods)
    - [大小写转换](#case)
    - [单复数](#plurals)
    - [子字符串](#substrings)
    - [替换](#replacing)
    - [截断与换行](#shortening-and-wrapping)
    - [填充、掩码与清理](#padding-masking-and-cleaning)
    - [匹配](#matching)
- [随机字符串与标识符](#random-strings-and-identifiers)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 通过 `Str` 扩展 Trait 提供了多种字符串处理辅助方法，所有 `&str` 和 `String` 都可以直接调用它们来完成常见任务，例如生成 URL slug、格式化字段标签以及截断预览文本。由于 [prelude](/rust/docs/0.x/prelude) 已导入 `Str`，这些方法可在整个应用中直接使用：

```rust
use laravel::prelude::*;

let slug = "My First Post".slug();                                       // my-first-post
let label = "first_name".headline();                                     // First Name
let table = "BlogPost".snake().plural();                                 // blog_posts
let preview = "Thanks for the detailed write-up on queues".limit(20);    // Thanks for the detai...
```

在未导入 prelude 的文件中，可以使用 `use laravel::str::Str` 将该 Trait 引入作用域。

所有长度、位置和宽度均按 Unicode 字符而非原始字节计算，因此 `"这是一段中文".take(2)` 会返回 `"这是"`。用于截取部分输入内容的方法（例如 `after` 和 `take`）返回借用的 `&str`，而用于转换文本的方法则返回一个新的 `String`。

<a id="available-methods" name="available-methods"></a>
## 可用方法

下表按类别列出了 `Str` Trait 提供的所有方法。

<a id="case" name="case"></a>
### 大小写转换

使用以下方法可以在不同命名规范之间转换标识符和标题：

| 方法 | 结果 |
| --- | --- |
| `"LaravelRustFramework".snake()` | `laravel_rust_framework` |
| `"LaravelRustFramework".kebab()` | `laravel-rust-framework` |
| `"laravel_rust_framework".studly()` | `LaravelRustFramework` |
| `"laravel_rust_framework".camel()` | `laravelRustFramework` |
| `"a nice title uses the correct case".title()` | `A Nice Title Uses The Correct Case` |
| `"EmailNotificationSent".headline()` | `Email Notification Sent` |
| `"taylor otwell".upper_first()` | `Taylor otwell` |
| `"Taylor".lower_first()` | `taylor` |
| `"laravelRust".split_upper()` | `["laravel", "Rust"]` |
| `"Hello World!".slug()` | `hello-world` |
| `"Hello World!".slug_with("_")` | `hello_world` |
| `"Ünïcödé".ascii()` | `Unicode` |

slug 会保留重音字母，因此 `"Café".slug()` 的结果是 `café`。如果也需要去除重音符号，请先调用 `ascii`。

<a id="plurals" name="plurals"></a>
### 单复数

| 方法 | 结果 |
| --- | --- |
| `"photo".plural()` | `photos` |
| `"category".plural()` | `categories` |
| `"child".plural()` | `children` |
| `"BlogPost".plural()` | `BlogPosts` |
| `"blog_posts".singular()` | `blog_post` |
| `"people".singular()` | `person` |

`plural` 和 `singular` 遵循英语语法规则。对于像 `BlogPost` 这样的名称，它们只会转换最后一个单词并保留其大小写。

<a id="substrings" name="substrings"></a>
### 子字符串

以下方法可根据查找字符串、前缀、后缀或字符数量来截取字符串：

| 方法 | 结果 |
| --- | --- |
| `"app/Http/Kernel".after("/")` | `Http/Kernel` |
| `"app/Http/Kernel".after_last("/")` | `Kernel` |
| `"app/Http/Kernel".before("/")` | `app` |
| `"app/Http/Kernel".before_last("/")` | `app/Http` |
| `"[a] and [b]".between("[", "]")` | `a] and [b` |
| `"[a] and [b]".between_first("[", "]")` | `a` |
| `"https://laravel.com".chop_start("https://")` | `laravel.com` |
| `"Photograph.rs".chop_end(".rs")` | `Photograph` |
| `"Build something amazing!".take(5)` | `Build` |

当字符串中不包含目标查找内容时，这些方法会返回整个原字符串。

<a id="replacing" name="replacing"></a>
### 替换

| 方法 | 结果 |
| --- | --- |
| `"this/string".start("/")` | `/this/string` |
| `"this/string".finish("/")` | `this/string/` |
| `"the fox the dog".replace_last("the", "a")` | `the fox a dog` |
| `"Hello World".replace_start("Hello", "Laravel")` | `Laravel World` |
| `"Hello World".replace_end("World", "Laravel")` | `Hello Laravel` |
| `"Tacos are great!".swap(&[("Tacos", "Burritos"), ("great", "fantastic")])` | `Burritos are fantastic!` |

`start` 和 `finish` 仅在字符串尚不包含指定前缀或后缀时才会添加，因此 `"/this/string".start("/")` 的结果仍然是 `/this/string`。`replace_start` 和 `replace_end` 仅在字符串以目标查找内容开头或结尾时才会修改文本。

如需替换所有匹配项，请使用标准库的 `replace`。如仅需替换第一个匹配项，请使用 `replacen(search, replace, 1)`。

<a id="shortening-and-wrapping" name="shortening-and-wrapping"></a>
### 截断与换行

在列表中展示较长的文章或评论时，通常需要一段长度合适的预览文本。`limit` 按字符数截断，而 `words` 按单词数截断：

| 方法 | 结果 |
| --- | --- |
| `"The quick brown fox".limit(9)` | `The quick...` |
| `"The quick brown fox".limit_with(9, " →")` | `The quick →` |
| `"Perfectly balanced, as all things should be.".words(3)` | `Perfectly balanced, as...` |
| `"Perfectly balanced, as all things should be.".words_with(3, " >>>")` | `Perfectly balanced, as >>>` |
| `"This is my name".excerpt("my", 3)` | `Some("...is my na...")` |
| `"The quick brown fox".word_wrap(10)` | `The quick\nbrown fox` |
| `"Hello   world".word_count()` | `2` |

`limit` 和 `words` 仅在实际截断字符串时才会添加结尾后缀，且后缀不计入限制长度内。`excerpt` 会返回包含目标短语及其前后各最多 `radius` 个字符的片段；如果未找到该短语，则返回 `None`。

<a id="padding-masking-and-cleaning" name="padding-masking-and-cleaning"></a>
### 填充、掩码与清理

| 方法 | 结果 |
| --- | --- |
| `"42".pad_start(5, '0')` | `00042` |
| `"James".pad_end(10, '-')` | `James-----` |
| `"James".pad_both(10, '_')` | `__James___` |
| `"taylor@example.com".mask('*', 3..)` | `tay***************` |
| `"4242424242424242".mask('*', ..12)` | `************4242` |
| `"  laravel    framework  ".squish()` | `laravel framework` |
| `"/docs//strings///methods".deduplicate('/')` | `/docs/strings/methods` |
| `"(555) 123-4567".digits()` | `5551234567` |

`mask` 接受一个从开头算起的字符位置范围。若要仅显示 16 位卡号的最后四位数字，可对 `..12` 进行掩码处理。当字符串的宽度已经达到或超过传入的目标宽度时，填充方法会原样返回该字符串。

<a id="matching" name="matching"></a>
### 匹配

`resembles` 用于将字符串与模式进行匹配，其中 `*` 可匹配任意数量（包括零个）的字符。该匹配区分大小写且必须覆盖整个字符串，因此非常适合用于对照一组模式来检查路径：

```rust
"posts/1/edit".resembles("posts/*");   // true
"posts/1/edit".resembles("*/edit");    // true
"posts".resembles("posts/*");          // false
```

对于普通的子字符串、前缀或后缀检查，请使用标准库的 `contains`、`starts_with` 和 `ends_with`。对于更复杂的模式，请使用 [`regex`](https://docs.rs/regex) crate。

<a id="random-strings-and-identifiers" name="random-strings-and-identifiers"></a>
## 随机字符串与标识符

在生成邀请链接、API 令牌或唯一标识符时，可以使用 `laravel::str` 中的函数，它们会从操作系统的密码学安全随机数生成器获取随机性：

```rust
use laravel::str::{self, Ulid, Uuid};

let token: String = str::random(40);         // 40 letters and digits
let password: String = str::password(16);    // letters, digits, and symbols
let id: Uuid = str::uuid();                  // a version 4 UUID
let ordered: Uuid = str::uuid7();            // a version 7 UUID, which sorts by time
let ulid: Ulid = str::ulid();                // a ULID, such as 01K7XRWX0E4CMFRGZ8F5T0XFJN
```

由于 `uuid7` 和 `ulid` 在开头嵌入了创建时间戳，它们可以按时间顺序排列并顺序追加到数据库的 B-tree 索引中，因此比随机的 `uuid` 值更适合作为主键。

`random` 和 `password` 返回 `String`，而 `uuid`、`uuid7` 和 `ulid` 则返回带类型的 `Uuid` 和 `Ulid` 值（需要字符串表示时可调用 `.to_string()`）。`Uuid` 和 `Ulid` 均可直接用于模型、查询和路由参数中。使用 `Uuid` 或 `Ulid` 作为[主键](/rust/docs/0.x/models#primary-keys)的模型会在创建时自动生成 ID，因此只有在模型主键之外的场景生成标识符时，才需要直接调用 `uuid7` 或 `ulid`。
