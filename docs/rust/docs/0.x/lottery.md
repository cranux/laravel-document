# 概率抽奖

- [简介](#introduction)
- [进行抽奖](#drawing)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

有时你可能希望某些代码仅在部分请求中运行，例如每 100 个请求记录 1 次额外诊断日志，或者每 20 位访客展示 1 次反馈问卷。`Lottery` 会根据你指定的概率决定是否执行某个操作。Laravel 内部就使用抽奖机制，在每 100 次请求中抽取 2 次来清理已过期的[会话](/rust/docs/0.x/session#the-database-session-table)。

<a id="drawing" name="drawing"></a>
## 进行抽奖

使用 `Lottery::odds(wins, out_of)` 定义一个抽奖实例，并调用 `draw()`，当抽中时返回 `true`。你可以在应用中的任意位置进行抽奖，例如在处理器或中间件中。例如，下面这个仪表盘处理器会在每 20 次访问中展示 1 次问卷：

```rust
use laravel::inertia::{self, Page, props};
use laravel::lottery::Lottery;

pub async fn show(user: User) -> Page {
    let survey = Lottery::odds(1, 20).draw();

    inertia::render("Dashboard", props! { user, survey })
}
```

每次调用 `draw` 都是一次全新的抽奖，因此同一个用户在部分访问中会看到问卷，而在另一些访问中则不会。如果你希望每位用户只参与一次抽奖并保留其结果（例如将新功能灰度发布给每 10 位用户中的 1 位），请改为在[功能开关](/rust/docs/0.x/feature-flags#defining-features)中进行抽奖。Laravel 会为每位用户存储该开关的结果。

<a id="testing" name="testing"></a>
## 测试

随机结果会导致测试不稳定，因此你可以在测试中决定每次抽奖的结果。下面的测试让每次抽奖都中奖，从而使仪表盘始终询问反馈：

```rust
use laravel::lottery::Lottery;
use laravel::model::create;
use laravel::testing::prelude::*;

#[laravel::test]
async fn the_dashboard_asks_for_feedback(app: Application) -> laravel::Result<()> {
    let user = create!(User {
        name: "Taylor",
        email: "taylor@laravel.com",
        password: "password",
    })
    .await?;

    Lottery::always_win();

    app.get("/dashboard")
        .acting_as(&user)
        .await
        .assert_inertia()
        .equals("survey", true);

    Ok(())
}
```

这些函数会决定测试应用中每次抽奖的结果，包括会话清理的抽奖以及功能开关中的抽奖：

```rust
// Every draw wins, whatever its odds...
Lottery::always_win();

// Every draw loses, whatever its odds...
Lottery::always_lose();

// The next draw wins, then one loses, then draws are random again...
Lottery::fix([true, false]);

// Draws are random again...
Lottery::determine_results_normally();
```

每个测试都在独立的应用实例中运行，因此在一个测试中调用 `always_win` 绝不会影响并行运行的其他测试中的抽奖结果。

`Lottery::fix` 会按照应用中抽奖发生的顺序，依次为抽奖提供预先设定的结果。在 HTTP 测试中，会话中间件会在你的处理器运行之前先进行清理抽奖，而像 [`ShareFeatures`](/rust/docs/0.x/feature-flags#sharing-features-with-pages) 这样的中间件也可能会触发抽奖。为了可靠地控制处理器中的抽奖结果，请使用 `always_win` 或 `always_lose`，或者使用 [`feature::fake`](/rust/docs/0.x/feature-flags#testing) 来固定特定功能开关的结果。
