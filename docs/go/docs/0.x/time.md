# 日期与时间

- [简介](#introduction)
- [当前时间](#the-current-time)
    - [时区](#timezones)
- [格式化日期](#formatting-dates)
    - [视图中的日期](#dates-in-views)
- [日期运算](#date-arithmetic)
    - [比较日期](#comparing-dates)
    - [日期之间的时间间隔](#the-time-between-dates)
- [日历日期](#calendar-dates)
- [时间长度](#lengths-of-time)
- [解析日期](#parsing-dates)
- [存储日期](#storing-dates)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

Web 应用经常需要处理日期和时间戳，从展示文章的发布时间到让邀请链接和试用期过期。Laravel 中的日期使用的是标准库 `time` 的值，因此它们可以与你已经在使用的所有 Go 库无缝协作，无需引入额外的依赖。

大多数应用代码会使用以下三种类型：

| 类型 | 用途 |
| --- | --- |
| `time.Time` | 与位置（时区）配对的时刻，用于格式化、比较和存储（`date.Now` 会返回该类型）。 |
| `time.Duration` | 一段时间长度，例如缓存条目的生命周期或任务的延迟时间。 |
| `date.Date` | 不含具体时刻的[日历日期](#calendar-dates)，例如发票的到期日。 |

`date` 包补充了标准库未提供的功能：支持在测试中拨动的时钟上获取当前时间、提供诸如 `date.IsPast` 和 `date.IsToday` 等检查方法、会在短月份末尾自动停止的月份运算，以及诸如 "3 minutes ago" 这样的相对时间描述。

<a id="the-current-time" name="the-current-time"></a>
## 当前时间

`date.Now` 以 `time.Time` 形式返回当前时间。它会从你传入的上下文（Context）中读取应用的时钟——在处理器中是 `r`，在命令或任务中则是它的 `ctx`：

```go
import "go.laravel.com/date"

now := date.Now(r)

now.Year()    // 2026
now.Month()   // October
now.Weekday() // Monday
```

请始终使用 `date.Now` 读取时间，而不是标准库的 `time.Now`，这样你的[测试](#testing)才能拨动时钟。要获取不含时间的今日日期，请调用 `date.Today`，它会返回服务器所在位置（通常为 UTC）的 [`date.Date`](#calendar-dates)。要获取用户所在位置的今日日期，请改用 `date.TodayIn(r, chicago)`。

<a id="timezones" name="timezones"></a>
### 时区

Laravel 没有应用级别的全局时区设置。`date.Now` 返回服务器所在位置的时间，通常为 UTC。在进行计算和存储时请保持日期为 UTC，而在向用户展示其本地时间时，使用时间的 `In` 方法进行转换：

```go
chicago, err := time.LoadLocation("America/Chicago")
if err != nil {
	return web.Fail(err)
}

local := post.CreatedAt.In(chicago)
```

Laravel 已将 IANA 时区数据库打包到应用的二进制文件中，因此即使在未安装该数据库的服务器或容器上，也能正常加载如 `America/Chicago` 这样的时区名称。

<a id="formatting-dates" name="formatting-dates"></a>
## 格式化日期

要展示日期，请传入布局字符串（layout）调用其 `Format` 方法。布局是以你希望日期呈现的样式写出的参考时间 `January 2, 2006 at 3:04:05 PM`：

```go
now := date.Now(r)

now.Format("January 2, 2006") // October 5, 2026
now.Format("Jan 2, 15:04")    // Oct 5, 14:30
now.Format("Monday, 3:04 PM") // Monday, 2:30 PM
now.Format(time.DateOnly)     // 2026-10-05
```

`time` 包的文档列出了所有[布局元素](https://pkg.go.dev/time#pkg-constants)以及预定义的布局，例如 `time.DateOnly` 和 `time.RFC3339`。时间会按其自身所在的位置进行格式化，因此若要展示用户的本地时间，请先使用 `In` 进行转换。

<a id="dates-in-views" name="dates-in-views"></a>
### 视图中的日期

在[模板](/go/docs/0.x/templates)中，`date` 函数使用相同的布局来格式化时间，而 `forHumans` 函数则将其描述为相对于当前时间的表达式，就像 Go 代码中的 [`date.ForHumans`](#the-time-between-dates) 一样。如果不提供布局，`date` 会将时间渲染为类似 `October 5, 2026` 的格式。除非你在布局后面指定位置名称，否则时间会按其自身所在的位置显示：

```html
{{/* October 5, 2026 */}}
<time datetime="{{date "2006-01-02T15:04:05Z07:00" .CreatedAt}}">{{date .CreatedAt}}</time>

{{date "Jan 2, 15:04" .CreatedAt}}                     {{/* Oct 5, 14:30 */}}
{{date "Jan 2, 15:04" "America/Chicago" .CreatedAt}}   {{/* Oct 5, 09:30 */}}
{{forHumans .CreatedAt}}                               {{/* 3 minutes ago */}}
```

<a id="date-arithmetic" name="date-arithmetic"></a>
## 日期运算

要获取两小时后的时间，请传入 `time.Duration` 调用时间的 `Add` 方法。对于天数计算，请改用 `AddDate`，这样在跨越夏令时变更时仍能保持一天中的相同时刻。这些方法都会返回一个新时间，并保持原时间不变：

```go
now := date.Now(r)

now.Add(2*time.Hour + 30*time.Minute)
now.Add(-15 * time.Minute)
now.AddDate(0, 0, 7)  // A week from now
now.AddDate(0, 0, -3) // Three days ago
```

对于月份和年份，请使用 `date.AddMonths` 和 `date.AddYears`。当目标月份的天数少于原日期的日号时，它们会停在该月的最后一天，因此从 1 月 31 日开始的月度订阅会在 2 月 28 日续费。而 `AddDate` 则会溢出到 3 月：

```go
renewsAt := date.AddMonths(subscription.StartedAt, 1)
anniversary := date.AddYears(user.CreatedAt, 1)
```

要将时间移动到某个周期的开始或结束（例如统计今天下的订单），请使用以下函数。每个函数都会保留时间所在的位置，而时间的 `Truncate` 方法则将其向下舍入到指定的时间单位：

```go
date.StartOfDay(now)      // October 5, 00:00:00
date.EndOfDay(now)        // October 5, 23:59:59.999999999
date.StartOfWeek(now)     // Monday, October 5, 00:00:00
date.FirstOfMonth(now)    // October 1, 00:00:00
date.LastOfMonth(now)     // October 31, 23:59:59.999999999
now.Truncate(time.Minute) // October 5, 14:30:00
```

<a id="comparing-dates" name="comparing-dates"></a>
### 比较日期

要检查某个日期是否已过去，请使用 `date.IsPast`；要检查尚未到来的日期，请使用 `date.IsFuture`。两者都会与 `date.Now` 进行比较，因此它们会接收上下文（Context）。以下处理器会在用户的 30 天试用期结束后将其重定向到账单页面：

```go
func Show(r *web.Request) *web.Response {
	user := r.User[models.User]()
	if date.IsPast(r, user.CreatedAt.AddDate(0, 0, 30)) {
		return web.Redirect("/billing")
	}

	return web.View("dashboard", user)
}
```

其他检查方法包括 `date.IsToday`、`date.IsTomorrow`、`date.IsYesterday`、`date.IsWeekend` 和 `date.IsWeekday`。它们使用时间自身所在的位置。在 UTC 刚过午夜时，芝加哥仍然是昨天，因此在判断用户的“当天”之前，请先转换时间：

```go
date.IsToday(r, user.CreatedAt.In(chicago))
```

要比较两个时间，请使用它们的 `Before`、`After` 和 `Equal` 方法，或者使用 `date.IsSameDay` 和 `date.IsBetween`（`date.IsBetween` 包含两端边界）。请使用 `Equal` 而非 `==` 来比较时间，因为 `Equal` 还会忽略位置差异只比较时刻（`==` 会同时比较位置）：

```go
startsAt := date.Now(r)
endsAt := startsAt.AddDate(0, 0, 7)

if invoice.PaidAt.Before(invoice.DueAt) {
	// Paid before the due date...
}

if date.IsSameDay(event.StartsAt, event.EndsAt) {
	// Single-day event...
}

if date.IsBetween(date.Now(r), startsAt, endsAt) {
	// Promotion is currently active...
}
```

<a id="the-time-between-dates" name="the-time-between-dates"></a>
### 日期之间的时间间隔

要显示试用期还剩多少天，可以使用 `date.DiffInDays` 计算到结束日期的完整天数，或使用 `date.DiffInMonths` 计算完整月数。当第二个时间更早时，结果为负数。两者都遵循日历规则而非简单按小时计数，因此跨越夏令时变更的 23 小时的一天仍然算作一天：

```go
trialEndsAt := user.CreatedAt.AddDate(0, 0, 30)

daysLeft := date.DiffInDays(date.Now(r), trialEndsAt)
```

对于小时、分钟和秒的差值，请使用 `Sub` 将两个时间相减，它会返回一个 `time.Duration`：

```go
elapsed := finishedAt.Sub(startedAt)

elapsed.Hours()   // 2.5
elapsed.Minutes() // 150
```

`date.ForHumans` 会将时间格式化为人类可读的相对时间字符串，使用其最大的完整时间单位：

```go
date.ForHumans(r, user.CreatedAt)                   // 3 minutes ago
date.ForHumans(r, user.CreatedAt.AddDate(0, 0, 30)) // in 4 weeks
```

在表格或动态信息流中，可以使用 `date.CompactForHumans` 在保留 `ago` 或 `in` 的同时缩短时间单位：

```go
date.CompactForHumans(r, user.CreatedAt) // 3m ago
```

如果要描述一段时间长度（例如某次服务中断持续了多久），请将 `time.Duration` 传入 `date.DurationForHumans`：

```go
date.DurationForHumans(incident.ResolvedAt.Sub(incident.StartedAt)) // 4 minutes
```

<a id="calendar-dates" name="calendar-dates"></a>
## 日历日期

有时你只需要日历上的某一天而不关心具体时刻，例如发票的到期日或用户的生日。`time.Time` 会给日期附上时间和位置信息，将其转换为用户所在位置时，可能会把 11 月 20 日变成 11 月 19 日的晚上。此时请改用 `date.Date`，它只保存年、月和日：

```go
type Invoice struct {
	ID     int64      `json:"id"`
	DueOn  date.Date  `json:"due_on"`
	PaidOn *date.Date `json:"paid_on"`
}
```

要判断用户的某张发票是否已逾期，请将其日期与用户所在位置的今日日期进行比较。使用 `==`、`Before` 和 `After` 来比较日期，并使用 `DaysUntil` 计算两个日期之间的天数（当另一个日期更早时结果为负数）：

```go
today := date.TodayIn(r, chicago)

overdue := invoice.DueOn.Before(today)
dueToday := invoice.DueOn == today
daysLeft := today.DaysUntil(invoice.DueOn)
```

要移动日期，请调用其 `AddDays`、`AddMonths` 或 `AddYears` 方法。与针对时间的 `date.AddMonths` 一样，`AddMonths` 会在短月份的末尾停止。要展示日期，可以传入布局调用 `Format`、调用 `String` 获取如 `2026-11-20` 的格式，或调用 `ForHumans` 获取如 `in 3 days` 的字符串：

```go
invoice.DueOn.AddDays(-3)               // 2026-11-17
invoice.DueOn.Format("January 2, 2006") // November 20, 2026
invoice.DueOn.ForHumans(r)              // in 3 days
```

要从时间中提取日期，请调用 `date.Of(t.In(chicago))`，它会获取该时间自身所在位置的日期。若要反向转换（例如查询某一天下的订单），`invoice.DueOn.In(chicago)` 会返回芝加哥该日期开始的午夜零点时刻。

<a id="lengths-of-time" name="lengths-of-time"></a>
## 时间长度

每当 Laravel 函数接收时间长度时（例如缓存条目的生命周期或任务的延迟时间），请传入类似 `10 * time.Minute` 的 `time.Duration`。例如，以下处理器会将用户数量缓存十分钟：

```go
import (
	"time"

	"go.laravel.com/cache"
	"go.laravel.com/db"
)

count, err := db.Table("users").Count(r)
if err != nil {
	return web.Fail(err)
}

err = cache.Put(r, "users:count", count, 10*time.Minute)
```

任务延迟和临时签名 URL 也支持通过 `Until` 形式的函数接收明确的目标时间，例如 `queue.DelayUntil` 和 `urls.TemporarySignedRouteUntil`。

配置同样以 `time.Duration` 值保存时间长度，例如会话生命周期（大多数应用通过 `SESSION_LIFETIME` 以分钟为单位进行设置）。要在代码中设置此类配置，请在 `bootstrap/app.go` 中选项的 `Configure` 函数里修改对应字段：

```go
func Options() laravel.Options {
	return laravel.Options{
		Configure: func(cfg *config.Config, env *config.Env) {
			cfg.Session.Lifetime = 2 * time.Hour
		},
		// ...
	}
}
```

要了解更多信息，请查阅配置指南中的[更改 Laravel 配置](/go/docs/0.x/configuration#changing-laravels-configuration)一节。

<a id="parsing-dates" name="parsing-dates"></a>
## 解析日期

当日期以文本形式从表单、API 或文件传入时，请使用 `time.Parse` 并传入布局进行解析。对于不带 UTC 偏移量的时间文本，请结合文本所处的时区位置使用 `time.ParseInLocation`。对于日历日期，请使用 `date.Parse`：

```go
publishedAt, err := time.Parse(time.RFC3339, "2026-10-05T19:30:00Z")
meetingAt, err := time.ParseInLocation("01/02/2006 3:04 PM", "10/05/2026 2:30 PM", chicago)
dueOn, err := date.Parse("2026-10-05")
```

要根据年、月、日等日历组件构建时间（例如安排在芝加哥时间下午 2:30 的会议），请使用 `time.Date`：

```go
meeting := time.Date(2026, time.October, 5, 14, 30, 0, 0, chicago)
```

请求输入会直接[绑定](/go/docs/0.x/requests#retrieving-input)到这些类型：`time.Time` 字段读取带有 UTC 偏移量的时间戳，例如 `2026-10-05T19:30:00Z`；`date.Date` 字段读取类似 `2026-10-05` 的日期。在经过验证的表单中，[日期规则](/go/docs/0.x/validation#dates-and-times)会校验字段文本：`Date` 用于日历日期，`DateTime` 用于时间戳，`DateFormat` 用于自定义布局的文本（随后你可以使用 `time.ParseInLocation` 对其进行解析）。

<a id="storing-dates" name="storing-dates"></a>
## 存储日期

将文章的 `created_at` 等时刻存储为 `time.Time`，并在展示时将其转换为用户所在的位置。`time.Time` 字段会以 UTC 映射到 [`Timestamps()`](/go/docs/0.x/schema#column-types) 和 `SoftDeletes()` 创建的列，而 `date.Date` 字段会映射到 `date` 列。可能为 NULL 的列（例如 `published_at`）使用指针类型，读取 NULL 时会得到 `nil`：

```go
type Post struct {
	ID          int64      `json:"id"`
	Title       string     `json:"title"`
	PublishedOn *date.Date `json:"published_on"`
	CreatedAt   time.Time  `json:"created_at"`
}

recent, err := model.Query[models.Post]().
	Where("created_at", ">", date.Now(r).AddDate(0, 0, -7)).
	Get(r)
```

默认情况下，Laravel 以微秒精度存储时间，并在写入数据库前将传出的时间截断到该精度。你可以通过 `DB_TIME_PRECISION` 更改此设置。要了解更多信息，请查阅数据库指南中的[时间精度](/go/docs/0.x/database#time-precision)一节。

`time.Time` 会编码为 RFC 3339 文本格式的 JSON，例如 `"2026-10-05T19:30:00Z"`，因此它可以无损地在 JSON 和 [Inertia](/go/docs/0.x/inertia) props 之间往返传输。要了解每种数据库如何存储日期和时间，请查阅数据库指南中的[日期、时间与小数](/go/docs/0.x/database#dates-times-and-decimals)一节。

<a id="testing" name="testing"></a>
## 测试

要测试依赖时间的代码（例如[比较日期](#comparing-dates)中的试用期逻辑），请使用测试客户端的 `Travel` 方法将应用时钟向前推进，而无需真正等待：

```go
package feature_test

import (
	"testing"
	"time"

	"app/database/factories"
	"app/tests"
)

func TestTheDashboardRedirectsToBillingAfterTheTrial(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)

	client.Travel(31 * 24 * time.Hour)

	client.ActingAs(&user).Get("/dashboard").AssertRedirect("/billing")
}
```

有关 `TravelTo` 和 `Freeze` 等其他时钟方法，以及时间推进后如何保持静止的详细信息，请查阅测试指南中的[时间旅行](/go/docs/0.x/testing#time-travel)一节。
