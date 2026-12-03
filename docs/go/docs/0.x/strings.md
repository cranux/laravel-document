# 字符串与数字

- [简介](#introduction)
- [可用函数](#available-functions)
    - [大小写转换](#case)
    - [单复数](#plurals)
    - [子字符串](#substrings)
    - [替换](#replacing)
    - [截断与换行](#shortening-and-wrapping)
    - [填充、掩码与清理](#padding-masking-and-cleaning)
    - [匹配](#matching)
- [随机字符串与标识符](#random-strings-and-identifiers)
- [数字](#numbers)
    - [货币](#money)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 在 `str` 包中内置了丰富的字符串辅助函数，用于生成 URL 别名（slug）、格式化字段标签以及截断预览文本等常见任务。与其配套的 `number` 包则用于将计数、文件大小和货币金额格式化为易于阅读的形式。它们都是普通函数，因此你可以在应用程序的任何位置调用，例如处理器、邮件和命令中：

```go
import (
	"go.laravel.com/number"
	"go.laravel.com/str"
)

slug := str.Slug("My First Post")                                      // my-first-post
label := str.Headline("first_name")                                    // First Name
table := str.Plural(str.Snake("BlogPost"))                             // blog_posts
preview := str.Limit("Thanks for the detailed write-up on queues", 20) // Thanks for the detai...
views := number.Abbreviate(1_250_000)                                  // 1.3M
```

所有长度、位置和宽度均按 Unicode 字符而非字节计算，因此 `str.Take("这是一段中文", 2)` 会返回 `"这是"`。

每个视图都已默认支持调用少量格式化函数，例如 `title` 和 `round`。若要在视图中使用本页介绍的其他函数（如 `str.Limit` 或 `number.Cents`），请参阅模板指南中的[自定义函数](/go/docs/0.x/templates#functions-of-your-own)一节。

<a id="available-functions" name="available-functions"></a>
## 可用函数

下表按类别列出了 `str` 包中的函数。

<a id="case" name="case"></a>
### 大小写转换

使用以下函数在不同的命名规范之间转换标识符和标题：

| 函数 | 结果 |
| --- | --- |
| `str.Snake("BlogPost")` | `blog_post` |
| `str.Snake("UserID")` | `user_id` |
| `str.Kebab("BlogPost")` | `blog-post` |
| `str.Studly("blog_post")` | `BlogPost` |
| `str.Camel("blog_post")` | `blogPost` |
| `str.Title("a nice title uses the correct case")` | `A Nice Title Uses The Correct Case` |
| `str.Headline("EmailNotificationSent")` | `Email Notification Sent` |
| `str.UpperFirst("taylor otwell")` | `Taylor otwell` |
| `str.LowerFirst("Taylor")` | `taylor` |
| `str.SplitUpper("laravelFramework")` | `["laravel" "Framework"]` |
| `str.Slug("Hello World!")` | `hello-world` |
| `str.SlugWith("Hello World!", "_")` | `hello_world` |
| `str.ASCII("Ünïcödé")` | `Unicode` |

连续的大写字母会作为一个整体单词处理，因此像 `UserID` 这样的 Go 字段会转换为 `user_id`。URL 别名会保留重音字母，因此 `str.Slug("Café")` 的结果是 `café`。如果也想去掉重音符号，可以先调用 `str.ASCII`，例如 `str.Slug(str.ASCII("Café"))`。

如需全大写或全小写转换，请使用标准库的 `strings.ToUpper` 和 `strings.ToLower`。

<a id="plurals" name="plurals"></a>
### 单复数

| 函数 | 结果 |
| --- | --- |
| `str.Plural("photo")` | `photos` |
| `str.Plural("category")` | `categories` |
| `str.Plural("child")` | `children` |
| `str.Plural("BlogPost")` | `BlogPosts` |
| `str.Singular("blog_posts")` | `blog_post` |
| `str.Singular("people")` | `person` |

`str.Plural` 和 `str.Singular` 遵循英语语法规则。对于像 `BlogPost` 这样的名称，它们会转换最后一个单词并保留其大小写格式。

当需要展示某项事物的数量时（例如文章的评论数），可以将数量传给 `str.Plural`。数量为 1 时它会原样返回单词，其他数量则返回复数形式，因此无需额外编写 `if` 来处理单数情况：

```go
// 1 comment, or 3 comments
summary := fmt.Sprintf("%d %s", len(comments), str.Plural("comment", len(comments)))
```

<a id="substrings" name="substrings"></a>
### 子字符串

以下函数根据指定搜索字符串或字符数量来截取字符串：

| 函数 | 结果 |
| --- | --- |
| `str.After("app/Http/Kernel", "/")` | `Http/Kernel` |
| `str.AfterLast("app/Http/Kernel", "/")` | `Kernel` |
| `str.Before("app/Http/Kernel", "/")` | `app` |
| `str.BeforeLast("app/Http/Kernel", "/")` | `app/Http` |
| `str.Between("[a] and [b]", "[", "]")` | `a] and [b` |
| `str.BetweenFirst("[a] and [b]", "[", "]")` | `a` |
| `str.Take("Build something amazing!", 5)` | `Build` |

当字符串中不包含搜索内容时，这些函数会返回完整字符串。如果你的代码需要判断是否找到了目标内容（例如从付款备注中读取发票号），请使用标准库的 `strings.Cut`，它会同时返回是否找到的结果。

若要单次移除前缀或后缀（例如 URL 中的 `https://`），请使用 `strings.TrimPrefix` 和 `strings.TrimSuffix`。

<a id="replacing" name="replacing"></a>
### 替换

| 函数 | 结果 |
| --- | --- |
| `str.Start("this/string", "/")` | `/this/string` |
| `str.Finish("this/string", "/")` | `this/string/` |
| `str.ReplaceLast("the fox the dog", "the", "a")` | `the fox a dog` |
| `str.ReplaceStart("Hello World", "Hello", "Laravel")` | `Laravel World` |
| `str.ReplaceEnd("Hello World", "World", "Laravel")` | `Hello Laravel` |
| `str.Swap("Tacos are great!", map[string]string{"Tacos": "Burritos", "great": "fantastic"})` | `Burritos are fantastic!` |

`str.Start` 和 `str.Finish` 确保字符串以且仅以一份指定的前缀或后缀开头或结尾，因此 `str.Start("//this/string", "/")` 的结果同样是 `/this/string`。`str.ReplaceStart` 和 `str.ReplaceEnd` 仅在字符串以搜索文本开头或结尾时才执行替换。`str.Swap` 会在一次遍历中替换映射中的所有键，因此替换后的文本不会被再次替换。

若要替换所有匹配项，请使用标准库的 `strings.ReplaceAll`；若只替换第一个匹配项，请使用 `strings.Replace(s, search, replace, 1)`。

<a id="shortening-and-wrapping" name="shortening-and-wrapping"></a>
### 截断与换行

在列表中展示较长的文章或评论时，通常需要合适长度的预览文本。`str.Limit` 按字符数截断，`str.Words` 按单词数截断：

| 函数 | 结果 |
| --- | --- |
| `str.Limit("The quick brown fox", 9)` | `The quick...` |
| `str.LimitWith("The quick brown fox", 9, " →")` | `The quick →` |
| `str.Words("Perfectly balanced, as all things should be.", 3)` | `Perfectly balanced, as...` |
| `str.WordsWith("Perfectly balanced, as all things should be.", 3, " >>>")` | `Perfectly balanced, as >>>` |
| `str.Excerpt("This is my name", "my", 3)` | `"...is my na..."`, `true` |
| `str.WordWrap("The quick brown fox", 10)` | `The quick\nbrown fox` |
| `str.WordCount("Hello   world")` | `2` |

`str.Limit` 和 `str.Words` 仅在实际截断了字符串时才会添加结尾后缀，且后缀长度不计入限制内。`str.Excerpt` 会忽略大小写查找短语的首次匹配，并在其两侧保留最多指定数量的字符。如果未找到该短语，它会返回 `false`，以便搜索结果页回退为普通预览：

```go
excerpt, ok := str.Excerpt(post.Body, query, 40)
if !ok {
	excerpt = str.Limit(post.Body, 80)
}
```

<a id="padding-masking-and-cleaning" name="padding-masking-and-cleaning"></a>
### 填充、掩码与清理

| 函数 | 结果 |
| --- | --- |
| `str.PadStart("42", 5, '0')` | `00042` |
| `str.PadEnd("James", 10, '-')` | `James-----` |
| `str.PadBoth("James", 10, '_')` | `__James___` |
| `str.Mask("taylor@example.com", '*', 3)` | `tay***************` |
| `str.Mask("4242424242424242", '*', 0, -4)` | `************4242` |
| `str.Squish("  laravel    framework  ")` | `laravel framework` |
| `str.Deduplicate("/docs//strings///methods", '/')` | `/docs/strings/methods` |
| `str.Digits("(555) 123-4567")` | `5551234567` |

`str.Mask` 会从指定的字符位置开始一直掩码到字符串末尾。你也可以传入长度参数；传入负长度会在末尾保留对应数量的未掩码字符，因此如果只想显示银行卡号的后四位，可以从位置 `0` 开始并传入 `-4` 作为长度。负的位置参数表示从末尾倒数。当字符串长度已经达到或超过传入的目标宽度时，填充函数会原样返回字符串。

<a id="matching" name="matching"></a>
### 匹配

`str.Resembles` 用于检查字符串是否符合指定模式，其中 `*` 匹配任意数量（包括零个）的字符。匹配区分大小写且必须覆盖整个字符串，因此非常适合对照模式列表检查路径：

```go
str.Resembles("posts/1/edit", "posts/*") // true
str.Resembles("posts/1/edit", "*/edit")  // true
str.Resembles("posts", "posts/*")        // false
```

对于普通的子字符串、前缀或后缀检查，请使用标准库的 `strings.Contains`、`strings.HasPrefix` 和 `strings.HasSuffix`。对于更复杂的模式，请使用标准库的 [`regexp`](https://pkg.go.dev/regexp) 包。

<a id="random-strings-and-identifiers" name="random-strings-and-identifiers"></a>
## 随机字符串与标识符

在生成邀请链接、API 令牌或唯一标识符时，可以使用 `str` 包中的函数，它们基于操作系统加密安全的随机数生成器 `crypto/rand`：

```go
token := str.Random(40)      // 40 letters and digits
password := str.Password(16) // letters, digits, and symbols
id := str.UUID()             // a version 4 UUID
ordered := str.UUID7()       // a version 7 UUID, which sorts by time
ulid := str.ULID()           // a ULID, such as 01ARZ3NDEKTSV4RRFFQ69G5FAV
```

由于 `str.UUID7` 和 `str.ULID` 在开头嵌入了创建时间戳，它们可以按时间顺序排列并平滑追加到数据库索引中，因此比随机的 `str.UUID` 更适合作为主键。对于 `uuid` 列可选择 `str.UUID7`，如需更短的 26 位字符主键则可选择 `str.ULID`。

这些函数均返回 `string`。使用字符串[主键](/go/docs/0.x/models#primary-keys)的模型不会自动生成 ID，因此请在创建模型之前先设置 ID：

```go
post := models.Post{ID: str.UUID7(), Title: "My first post"}
if err := model.Create(r, &post); err != nil {
	return web.Fail(err)
}
```

<a id="numbers" name="numbers"></a>
## 数字

当展示计数、文件大小或排名时，通常需要将其格式化为人们习惯阅读的形式，例如 `1,234,567` 而非 `1234567`。`number` 包专门处理此类格式化，且其中的每个函数都支持任意整数或浮点类型，因此你可以直接传入模型的 `int64` 计数值或 `float64` 平均值，无需手动转换：

| 函数 | 结果 |
| --- | --- |
| `number.Format(1234567)` | `1,234,567` |
| `number.Format(1234.567, 2)` | `1,234.57` |
| `number.Abbreviate(1_250_000)` | `1.3M` |
| `number.FileSize(1536)` | `1.5 KB` |
| `number.Percentage(87.25, 1)` | `87.3%` |
| `number.Ordinal(22)` | `22nd` |

半数会采用远离零的舍入方式（四舍五入），因此 `number.Format(1234.5)` 的结果为 `1,235`。所有函数均采用英文数字格式，即千位之间使用逗号分隔，小数点使用英文句点。

<a id="money" name="money"></a>
### 货币

货币计算需要精确的金额，以确保总额不会产生浮点误差。应用程序通常以整数“分”为单位存储，或在 `decimal` 列中以 [`numeric.Decimal`](/go/docs/0.x/database#dates-times-and-decimals) 类型存储。`number.Cents` 用于格式化以分为单位存储的金额，而 `number.Currency` 用于格式化以主货币单位存储的金额：

```go
number.Cents(199950, "USD")    // $1,999.50
number.Currency(19.5, "EUR")   // €19.50
number.Currency(1999.5, "CHF") // 1,999.50 CHF
```

`USD`、`EUR`、`GBP`、`JPY`、`CAD` 和 `AUD` 会在金额前显示货币符号，其他货币则在金额后显示货币代码。没有辅币单位的货币（如日元和韩元）不显示小数部分，并且由于其金额本身即以整数单位存储，`number.Cents` 不会对其进行除法换算：

```go
number.Currency(1999, "JPY") // ¥1,999
number.Cents(1999, "JPY")    // ¥1,999
```

若要格式化显示 `numeric.Decimal`，请先将其精确舍入到该货币的小数位数，再作为 `float64` 传入：

```go
number.Currency(invoice.Total.Round(2).Float64(), "USD") // $1,883.55
```

> [!WARNING]
> 请在转换前先对 `numeric.Decimal` 进行舍入。`float64` 无法精确表示每一个半美分，因此未舍入的 `1.005` 会显示为 `$1.00` 而非 `$1.01`。
