# 抽奖

- [简介](#introduction)
- [执行抽奖](#drawing)
    - [Session 清理概率](#session-cleanup-odds)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

有时你可能只希望代码在部分请求中运行，例如每 100 个请求记录 1 次额外的诊断日志，或者每 20 位访客向 1 位展示反馈问卷。抽奖（Lottery）根据你指定的概率决定是否执行某个操作。Laravel 内部就使用了抽奖机制，每 100 个请求中有 2 次会清理过期的 [Session](/go/docs/0.x/session#the-database-session-table)。

<a id="drawing" name="drawing"></a>
## 执行抽奖

使用 `lottery.Odds(wins, outOf)` 定义一个抽奖，并调用 `Draw`，中奖时将返回 `true`。`Draw` 接收一个上下文（Context）（例如请求 `r`），以便测试可以决定抽奖结果。你可以在应用中的任意位置执行抽奖，例如在处理器或中间件内部。例如，以下仪表盘处理器会在每 20 次访问中展示 1 次问卷调查：

```go
package dashboard

import (
	"go.laravel.com/inertia"
	"go.laravel.com/lottery"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	return inertia.Render("Dashboard", inertia.Props{
		"survey": lottery.Odds(1, 20).Draw(r),
	})
}
```

每次调用 `Draw` 都是一次全新的抽奖，因此同一位用户有时会看到问卷，有时则不会。如果你希望每位用户只抽取一次并保留其结果（例如向每 10 位用户中的 1 位推出新功能），请改为在[功能开关](/go/docs/0.x/feature-flags#defining-features)内部执行抽奖。Laravel 会为每位用户存储该开关的结果。

<a id="session-cleanup-odds" name="session-cleanup-odds"></a>
### Session 清理概率

默认的每 100 次中 2 次的概率适用于大多数应用。如果你希望 Laravel 更频繁或更少地清理过期 Session，可以在应用 `bootstrap/app.go` 文件的 [`configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)中设置 `cfg.Session.Lottery`：

```go
func configure(cfg *config.Config, env *config.Env) {
	cfg.Session.Lottery = lottery.Odds(1, 50)
}
```

<a id="testing" name="testing"></a>
## 测试

随机结果会导致测试不稳定，因此你可以在测试中指定每次抽奖的结果。在构建测试客户端时传入 `laraveltest.Lottery` 即可。下面的测试会让每次抽奖都中奖，因此仪表盘始终会请求用户提供反馈：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/laraveltest"
	"go.laravel.com/lottery"

	"app/database/factories"
	"app/tests"
)

func TestTheDashboardAsksForFeedback(t *testing.T) {
	client := tests.New(t, laraveltest.Lottery(lottery.AlwaysWin))
	user := client.Create(factories.User)

	client.ActingAs(&user).
		Get("/dashboard").
		AssertInertia("Dashboard").
		AssertProp("survey", true)
}
```

`laraveltest.Lottery` 接收以下结果之一，用于决定测试应用中所有抽奖的结果，包括 Session 清理抽奖以及功能开关中的抽奖：

```go
// Every draw wins, whatever its odds...
laraveltest.Lottery(lottery.AlwaysWin)

// Every draw loses, whatever its odds...
laraveltest.Lottery(lottery.AlwaysLose)

// The next draw wins, then one loses, then draws are random again...
laraveltest.Lottery(lottery.Fix(true, false))
```

每个测试都会构建各自独立的应用，因此向某个测试传入 `AlwaysWin` 绝不会影响并行运行的其他测试中的抽奖。

`lottery.Fix` 会按抽奖在应用中发生的顺序为其提供预设结果。在 HTTP 测试中，Session 中间件可能会在你的处理器运行之前先进行清理抽奖，而用于[与页面共享功能](/go/docs/0.x/feature-flags#sharing-features-with-pages)的 `share` 函数也可能会触发抽奖。为了可靠地控制处理器中的抽奖结果，请使用 `AlwaysWin` 或 `AlwaysLose`，或者使用 [`feature.Fake`](/go/docs/0.x/feature-flags#testing) 来固定特定的功能开关。
