# 日期与时间

- [简介](#introduction)
- [当前时间](#the-current-time)
    - [时区](#timezones)
- [格式化日期](#formatting-dates)
    - [视图中的日期](#dates-in-views)
- [日期运算](#date-arithmetic)
    - [比较日期](#comparing-dates)
    - [日期之间的时间差](#the-time-between-dates)
- [时长](#lengths-of-time)
- [解析日期](#parsing-dates)
- [存储日期](#storing-and-serializing-dates)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Web 应用经常需要处理日期和时间戳，从展示文章的发布时间到使邀请和试用过期。Laravel 将 [Jiff](https://docs.rs/jiff) 日期时间库重新导出为 `laravel::time`，因此你无需单独添加依赖。Jiff 会处理时区转换、夏令时切换以及感知日历的算术运算（例如在 1 月 31 日上加一个月会落在 2 月底）。

大多数应用代码会用到三种类型：

| 类型 | 用途 |
| --- | --- |
| `ZonedDateTime` | 带有时区的时刻，用于格式化和日历计算（`laravel::now()` 返回该类型）。 |
| `Timestamp` | 与时区无关的瞬间，非常适合数据库存储和比较。 |
| `civil::Date` | 不含一天中具体时间的日历日期，例如生日。 |

`laravel::time` 中的 `Dates` Trait 为这三种类型都添加了诸如 `is_past`、`plus`、`minus`、`diff_in_days` 和 `format` 等便捷辅助方法，并已包含在 [Prelude](/rust/docs/0.x/prelude) 中。

<a id="the-current-time" name="the-current-time"></a>
## 当前时间

`laravel::now()` 会以 UTC 时区的 `ZonedDateTime` 形式返回当前时间。你可以在应用中的任何位置调用它，例如在处理器或任务中：

```rust
let now = laravel::now();

now.year();          // 2026
now.date();          // 2026-10-05
now.weekday();       // Monday
```

请始终使用 `laravel::now()` 读取时间，而不要使用 Jiff 的 `ZonedDateTime::now()` 或标准库的 `SystemTime::now()`，以便你的[测试](#testing)能够推进时钟。如需获取不含时间的今日日期，请调用 `laravel::time::today()`，它会返回一个 UTC 时区的 `civil::Date`。

<a id="timezones" name="timezones"></a>
### 时区

Laravel 没有应用全局的时区设置。它的时钟、测试中的时间旅行以及[定时任务](/rust/docs/0.x/scheduling#timezones)全部使用 UTC。在计算和存储日期时请保持其为 UTC，在向用户展示其本地时间时使用 `in_tz` 进行转换：

```rust
let chicago = laravel::now().in_tz("America/Chicago")?;
```

Jiff 内置了 IANA 时区数据库，因此即使服务器本身没有安装时区数据库，诸如 `America/Chicago` 这样的时区名称也能正常工作。

<a id="formatting-dates" name="formatting-dates"></a>
## 格式化日期

要展示日期，请使用 `strftime` 的 `%` 指令调用 `format`：

```rust
use laravel::time::Dates;

let now = laravel::now();

now.format("%B %-d, %Y");        // October 5, 2026
now.format("%b %-d, %H:%M");     // Oct 5, 14:30
now.format("%A, %-I:%M %p");     // Monday, 2:30 PM
now.format("%Y-%m-%d");          // 2026-10-05
```

Jiff 文档列出了[所有指令](https://docs.rs/jiff/latest/jiff/fmt/strtime/)。当格式无效时，`format` 会发生 panic，因此请为你编写的格式添加测试覆盖。`Timestamp` 会按 UTC 进行格式化，因此要展示用户的本地时间，请先使用 `in_tz` 进行转换。

<a id="dates-in-views" name="dates-in-views"></a>
### 视图中的日期

在[模板](/rust/docs/0.x/templates)中，`date` 过滤器使用相同的指令格式化日期，而 `for_humans` 过滤器会格式化一个相对时间字符串，其行为与 Rust 中的 [`for_humans`](#the-time-between-dates) 一致。如果不指定格式，`date` 会将日期渲染为类似 `October 5, 2026` 的形式。除非传入 `tz`，否则日期默认以 UTC 显示：

```html
<time datetime="{{ post.created_at }}">{{ post.created_at|date }}</time>   {# October 5, 2026 #}
{{ post.created_at|date("%b %-d, %H:%M") }}                               {# Oct 5, 14:30 #}
{{ post.created_at|date(tz="America/Chicago") }}                          {# October 5, 2026 #}
{{ post.created_at|for_humans }}                                           {# 3 minutes ago #}
```

<a id="date-arithmetic" name="date-arithmetic"></a>
## 日期运算

要计算一周后或三天前的日期，请配合时间跨度调用 `plus` 或 `minus`。两者都会返回一个新日期，并保持原日期不变。Prelude 同样导入的 `ToSpan` 可以从任意单位的整数构建时间跨度：

```rust
use laravel::time::{Dates, ToSpan};

let now = laravel::now();

now.plus(1.week());
now.minus(3.days());
now.plus(2.hours().minutes(30));
now.plus(1.month());   // A month after January 31 is February 28
```

天、周和月会遵循日期所在的时区，因此跨越夏令时切换加一天时，一天中的时刻会保持不变。对于来自用户输入的时间跨度，请改用 Jiff 的 `checked_add` 和 `checked_sub`，当计算出的日期超出 -9999 年至 9999 年范围时，它们会返回错误而不是触发 panic。

要将日期移动到某个时间段的开头或末尾（例如统计今天下的订单），请使用以下 Jiff 方法。每个方法都会返回一个 `Result`：

```rust
use laravel::time::Unit;

now.start_of_day()?;
now.end_of_day()?;
now.first_of_month()?;
now.last_of_month()?;
now.round(Unit::Minute)?;
```

<a id="comparing-dates" name="comparing-dates"></a>
### 比较日期

要检查某个日期是否已过去，请使用 `is_past`；对于尚未到来的日期，请使用 `is_future`。两者都会与 `laravel::now()` 进行比较。下面这个处理器会在用户 30 天试用期结束后将其跳转至计费页面：

```rust
use laravel::prelude::*;

pub async fn show(user: Authenticated<User>) -> laravel::Result<Response> {
    if user.created_at.plus(30.days()).is_past() {
        return Ok(Redirect::to("/billing").into_response());
    }

    Ok(view("dashboard", data! { name => &user.name }).into_response())
}
```

其他检查方法包括 `is_today`、`is_tomorrow`、`is_yesterday`、`is_weekend` 和 `is_weekday`。对于 `ZonedDateTime`，它们使用其自身的时区；对于 `Timestamp`，则使用 UTC。在 UTC 午夜刚过时，芝加哥仍处于昨天，因此在判断用户的某一天之前，请先转换日期：

```rust
user.created_at.in_tz("America/Chicago")?.is_today();
```

要比较两个日期，可以使用 `<` 和 `==` 等运算符，或者使用 `is_same_day` 和 `is_between`（`is_between` 包含两端边界）：

```rust
let starts_at = laravel::now();
let ends_at = starts_at.plus(7.days());

if invoice.paid_at < invoice.due_at {
    // Paid before the due date...
}

if event.starts_at.is_same_day(&event.ends_at) {
    // Single-day event...
}

if laravel::now().is_between(&starts_at, &ends_at) {
    // Promotion is currently active...
}
```

<a id="the-time-between-dates" name="the-time-between-dates"></a>
### 日期之间的时间差

要显示试用期还剩多少天，可以使用 `diff_in_days` 计算距离结束的整天数。`diff_in_hours`、`diff_in_minutes` 和 `diff_in_seconds` 则用于计算其他单位。当另一个日期更早时，结果为负数：

```rust
let trial_ends_at = user.created_at.plus(30.days());

let days_left = laravel::now().timestamp().diff_in_days(&trial_ends_at);
```

对于拆分为多个单位的时间跨度（例如 2 小时 30 分钟），请使用 Jiff 的 `until` 和 `since`。当你想要指定跨度中的最大单位时，请传入 `(Unit, &date)` 元组：

```rust
use laravel::time::Unit;

let elapsed = finished_at.since(&started_at)?;

elapsed.get_hours();    // 2
elapsed.get_minutes();  // 30

let remaining = laravel::now().until((Unit::Day, &deadline))?;

remaining.get_days();   // 4
remaining.get_hours();  // 6
```

`for_humans` 会将日期格式化为人类可读的相对时间字符串：

```rust
user.created_at.for_humans();                   // 3 minutes ago
user.created_at.plus(30.days()).for_humans();   // in 4 weeks
laravel::time::today().for_humans();            // today
```

在表格或动态消息流中，可以使用 `compact_for_humans` 缩短时间单位，同时保留 `ago` 或 `in`：

```rust
user.created_at.compact_for_humans();   // 3m ago
```

<a id="lengths-of-time" name="lengths-of-time"></a>
## 时长

每当 Laravel API 接受一个时长参数（例如缓存 TTL 或任务延迟）时，都可以传入类似 `10.minutes()` 的时间跨度。例如，下面代码会将用户数量缓存十分钟：

```rust
use laravel::cache;
use laravel::time::ToSpan;

let count = User::query().count().await?;

cache::put("users:count", count, 10.minutes()).await?;
```

任务延迟和临时 URL 过期时间也接受显式的目标日期，例如 `laravel::now().end_of_day()?`。

当 Laravel 存储或暴露已配置的时长（例如会话生命周期）时，它使用 `ExactDuration`。你可以直接将其与时间跨度进行比较（例如 `lifetime > 1.hour()`），而且它会解引用为 `std::time::Duration` 以供标准库或第三方 API 使用。要在[配置](/rust/docs/0.x/configuration)中赋值，请在 `src/app.rs` 中对时间跨度调用 `.into()`：

```rust
Application::configure()
    .with_config(|config, _| {
        config.session.lifetime = 2.hours().into();
    })
```

<a id="parsing-dates" name="parsing-dates"></a>
## 解析日期

当日期以字符串形式来自表单、API 或文件时，请使用目标类型调用 `parse`：

```rust
use laravel::time::{Timestamp, ZonedDateTime, civil};

let timestamp: Timestamp = "2026-10-05T19:30:00Z".parse()?;
let zoned: ZonedDateTime = "2026-10-05T14:30:00-05:00[America/Chicago]".parse()?;
let date: civil::Date = "2026-10-05".parse()?;
```

要从独立的日历组成部分构造日期（例如安排在芝加哥时间下午 2:30 的会议），请从 `civil::date` 开始：

```rust
let meeting = civil::date(2026, 10, 5).at(14, 30, 0, 0).in_tz("America/Chicago")?;
```

请求[输入](/rust/docs/0.x/requests#retrieving-input)可以直接反序列化为这些类型。在[已验证表单](/rust/docs/0.x/validation#calendar-dates)中，`civil::Date` 字段会校验日历日期，而 `Timestamp` 字段会校验[带 UTC 偏移量的时间戳](/rust/docs/0.x/validation#date-times)。对于自定义格式，可以对 `String` 字段应用 [`date_format`](/rust/docs/0.x/validation#date-formats)，并使用 `civil::Date::strptime("%d/%m/%Y", &input)?` 进行解析。

<a id="storing-and-serializing-dates" name="storing-and-serializing-dates"></a>
## 存储日期

请将文章的 `created_at` 等瞬间存储为 `Timestamp`，并在按用户本地时区格式化时将其转换为 `ZonedDateTime`。`Timestamp` 映射到由 [`timestamps()`](/rust/docs/0.x/schema#column-types) 和 `soft_deletes()` 创建的列，而 `civil::Date` 映射到 `date` 列：

```rust
use laravel::db;
use laravel::time::{Timestamp, civil::Date};

#[derive(db::FromRow)]
pub struct Post {
    pub title: String,
    pub published_on: Option<Date>,
    pub created_at: Timestamp,
}

let recent: Vec<Post> = db::table("posts")
    .filter(db::col("created_at").gt(laravel::now().minus(7.days()).timestamp()))
    .get()
    .await?;
```

默认情况下，Laravel 以微秒精度（6 位小数）存储时间戳，并在写入数据库前将传出值截断为该精度。你可以通过 `DB_TIME_PRECISION` 自定义此设置；详情请参阅数据库指南中的[时间精度](/rust/docs/0.x/database#time-precision)。

Jiff 的类型支持 Serde。`Timestamp` 会序列化为 RFC 3339 文本（例如 `"2026-10-05T19:30:00Z"`），因此可以无损地往返于 JSON 和 [Inertia](/rust/docs/0.x/inertia) props。要了解各个数据库引擎如何存储日期和时间戳，请查阅数据库指南中的[日期和时间戳](/rust/docs/0.x/database#dates-and-timestamps)。

<a id="testing" name="testing"></a>
## 测试

要测试依赖时间的代码（例如[比较日期](#comparing-dates)中的试用期逻辑），请使用 `travel` 将应用的时钟向前推进，而不是实际等待：

```rust
use app::models::User;
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_dashboard_redirects_to_billing_after_the_trial(
    app: Application,
) -> laravel::Result<()> {
    let user = create!(User {
        name: "Taylor Otwell",
        email: "taylor@laravel.com",
        password: "password",
    })
    .await?;

    app.travel(31.days());

    app.get("/dashboard").acting_as(&user).await.assert_redirect_to("/billing");

    Ok(())
}
```

有关更多时钟辅助方法以及在调用之间冻结时间的详细信息，请查阅测试指南中的[时间旅行](/rust/docs/0.x/testing#time-travel)。
