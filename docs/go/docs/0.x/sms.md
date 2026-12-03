# SMS

- [简介](#introduction)
- [配置](#configuration)
    - [Telnyx](#telnyx)
    - [添加发送器](#adding-senders)
- [发送消息](#sending-messages)
    - [电话号码](#phone-numbers)
    - [将消息加入队列](#queueing-messages)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

短信可以触达那些没有查看电子邮件的用户，因此非常适合用于登录验证码和紧急告警。`sms` 包在生产环境中通过 [Telnyx](https://telnyx.com) 发送短信，而在开发环境中则会将短信写入日志。

如果你想通过多个渠道触达用户（例如针对同一张已支付账单同时发送电子邮件和短信），请改为发送[通知](/go/docs/0.x/notifications#sms-messages)。通知会使用本页中的配置来发送短信。

<a id="configuration" name="configuration"></a>
## 配置

Laravel 从以下环境变量中读取其 SMS 配置：

| 变量 | 设置内容 | 默认值 |
| --- | --- | --- |
| `SMS_SENDER` | 默认发送器 | `log` |
| `SMS_FROM` | 消息来源的号码、短码或发送方 ID | 无 |
| `SMS_QUEUE_CONNECTION`、`SMS_QUEUE` | [队列消息](#queueing-messages)的发送去向 | 默认队列连接和队列 |

默认情况下，Laravel 使用 `log` 发送器，因此在你配置 Telnyx 之前，新应用永远不会发送真实短信。它会以 `info` 级别记录每个收件人，并以 `debug` 级别记录消息文本。要在本地查看消息文本而无需在所有地方开启调试日志，可以提高 `sms` 包的日志级别：

```ini
LOG_LEVEL=info,sms=debug
```

<a id="telnyx" name="telnyx"></a>
### Telnyx

在 Telnyx 门户中创建一个 API 密钥，然后选择 `telnyx` 发送器：

```ini
SMS_SENDER=telnyx
SMS_FROM=+15555550100
TELNYX_KEY=KEY0123
```

Telnyx 需要知道消息来自哪个号码，因此请设置 `SMS_FROM`、`TELNYX_MESSAGING_PROFILE_ID`，或两者同时设置。如果只设置了消息配置文件，Telnyx 会从该配置文件的号码池中挑选一个号码。

一旦 Telnyx 接收了消息，`Send` 就会返回，但运营商仍可能会拒绝投递。例如，美国运营商会拦截来自未注册 10DLC 的号码的消息。你可以在 Telnyx 门户的消息状态中查看这些投递失败，而不是在 `Send` 返回的错误中。

<a id="adding-senders" name="adding-senders"></a>
### 添加发送器

如果你的应用需要第二个 Telnyx 账号或消息配置文件（例如将值班告警与客户消息分开），请在 `bootstrap/app.go` 中选项的 [`Configure` 函数](/go/docs/0.x/configuration#changing-laravels-configuration)中添加一个命名的发送器：

```go
func configure(cfg *config.Config, env *config.Env) {
	cfg.SMS.Senders = map[string]config.Telnyx{
		"alerts": {
			Key:                env.String("TELNYX_ALERTS_KEY", ""),
			MessagingProfileID: "40017f8e-49bd-4f6a-a7a2-9c1b5d7a2f61",
			From:               "+15555550150",
		},
	}
}
```

发送器的 `From` 号码会替代其消息的 `SMS_FROM`，当为空时则回退到 `SMS_FROM`。[在消息本身上](#sending-messages)设置号码会覆盖这两者。

要通过 `alerts` 发送器进行发送，请使用 `sms.Use` 指定其名称。它同时适用于 `Send` 和 `Queue`：

```go
err := sms.Use("alerts").To("+15555550123").Send(ctx, "The deploy finished.")
```

<a id="sending-messages" name="sending-messages"></a>
## 发送消息

要发送短信，请将收件人号码传给 `sms.To`，然后将请求和文本传给 `Send`。例如，假设你的应用有一个 `Order` [模型](/go/docs/0.x/models)，并且 `users` 表上有一个可能为空的 `phone` 列。以下处理器会在订单发货时向客户发送短信：

```go
package orders

import (
	"fmt"

	"go.laravel.com/model"
	"go.laravel.com/sms"
	"go.laravel.com/web"

	"app/models"
)

func Ship(r *web.Request) *web.Response {
	order, err := model.FromRoute[models.Order](r, "order")
	if err != nil {
		return web.Fail(err)
	}

	customer, err := model.Find[models.User](r, order.UserID)
	if err != nil {
		return web.Fail(err)
	}

	// Ship the order...

	if customer.Phone != "" {
		text := fmt.Sprintf("Order #%d has shipped.", order.ID)
		if err := sms.To(customer.Phone).Send(r, text); err != nil {
			return web.Fail(err)
		}
	}

	return web.Back()
}
```

`Send` 会等待服务提供商接收该消息。[命令](/go/docs/0.x/console)、任务或监听器可以传入其收到的 `ctx` 来代替 `r`。要使用 `SMS_FROM` 以外的号码发送，请在调用 `Send` 之前调用 `From`：

```go
err := sms.To("+15555550123").From("+15555550199").Send(r, "Your order shipped.")
```

Laravel 会在调用 Telnyx 之前验证收件人和文本，因此无效的号码或空消息会立即从 `Send` 返回错误。消息不会自动截断：Telnyx 会将长消息拆分为多个分段并按分段计费（GSM 文本每段最多 160 个字符，包含表情符号或非 GSM 字符时每段最多 70 个字符），因此请保持告警和验证码内容简洁。

<a id="phone-numbers" name="phone-numbers"></a>
### 电话号码

收件人电话号码必须采用 E.164 格式，带有前导 `+` 号和国家/地区代码，例如 `+15555550123`。`sms.To` 会去除空格、短横线、点号和括号等格式字符，因此 `+1 (555) 555-0123` 也是有效的。

不带国家/地区代码的号码（例如 `555-0123`）无法通过验证，因为国内号码在不同国家/地区之间存在歧义，因此在收集用户电话号码时请以 E.164 格式存储。`sms.Normalize` 会返回该格式的号码或一个错误，因此保存用户设置的处理器可以检查该号码并告知用户需要修改的地方：

```go
phone, err := sms.Normalize(form.Phone)
if err != nil {
	return web.Invalid(
		"phone",
		"Enter your phone number with its country code, such as +1 555 555 0123.",
	)
}
```

<a id="queueing-messages" name="queueing-messages"></a>
### 将消息加入队列

在请求期间同步发送短信会增加外部网络延迟，并将请求的成败与 Telnyx 的可用性绑定在一起。改为调用 `Queue` 可以通过[队列工作进程](/go/docs/0.x/queues#running-the-worker)投递消息，并在失败时自动重试。在调用 `Queue` 之前，你可以使用 `Delay` 延迟投递，或使用 `OnQueue` 指定特定队列以及使用 `OnConnection` 指定连接：

```go
err := sms.To("+15555550123").
	Delay(5*time.Minute).
	OnQueue("sms").
	Queue(r, "Your order shipped.")
```

该任务会使用你的应用密钥加密保存消息，因此你可以将登录验证码加入队列。与所有任务一样，它会等待当前[数据库事务](/go/docs/0.x/queues#jobs-and-database-transactions)提交，回滚则会将其丢弃。重试不会向客户发送两次短信，因为每次尝试都会向 Telnyx 发送相同的幂等键。

<a id="testing" name="testing"></a>
## 测试

你肯定不希望测试套件向真实手机发送短信。`smstest.New` 会在你的测试应用中安装一个模拟替身，用于记录消息而不是实际发送它们，并且会像真实发送那样对每条消息进行检查，因此无效的号码仍然会导致测试失败：

```go
package feature_test

import (
	"fmt"
	"strings"
	"testing"

	"go.laravel.com/model"
	"go.laravel.com/sms"
	"go.laravel.com/smstest"

	"app/models"
	"app/tests"
)

func TestCustomersHearWhenTheirOrderShips(t *testing.T) {
	client := tests.New(t)
	texts := smstest.New(client)

	user := models.User{Name: "Taylor", Email: "taylor@laravel.com", Phone: "+15555550123"}
	if err := model.Create(client.Context(), &user); err != nil {
		t.Fatal(err)
	}

	order := models.Order{UserID: user.ID, Total: 2500}
	if err := model.Create(client.Context(), &order); err != nil {
		t.Fatal(err)
	}

	page := fmt.Sprintf("/orders/%d", order.ID)
	client.From(page).Post(page+"/ship", nil).AssertRedirectBack()

	texts.AssertSent(func(message sms.Message) bool {
		return message.To == "+15555550123" && strings.Contains(message.Text, "has shipped")
	})
}
```

该模拟替身会将 `Send` 计为已发送，将 `Queue` 计为已入队，并为两者分别提供了断言方法：

| 方法 | 断言或返回内容 |
| --- | --- |
| `AssertSent(match)`、`AssertQueued(match)` | 存在一条匹配 `match` 的已发送或已入队消息 |
| `AssertSentTimes(count)`、`AssertQueuedTimes(count)` | 恰好发送或入队了 `count` 条消息 |
| `AssertNothingSent()` | 没有发送或入队任何消息 |
| `Sent()`、`Queued()` | 按顺序返回每条已发送或已入队的消息 |

`AssertSent` 会向 `match` 传入一个带有 `To`、`From` 和 `Text` 字段的 `sms.Message`。`AssertQueued` 会传入一个 `sms.QueuedMessage`，它还包含 `Sender`、`Connection`、`Queue` 和 `Delay` 字段，以便你检查其任务将被发送到何处：

```go
texts.AssertQueued(func(message sms.QueuedMessage) bool {
	return message.Queue == "sms" && message.Delay == 5*time.Minute
})
```
