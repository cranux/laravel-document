# Laravel Cashier (Paddle)

- [简介](#introduction)
- [升级 Cashier](#upgrading-cashier)
- [安装](#installation)
    - [Paddle 沙盒环境](#paddle-sandbox)
- [配置](#configuration)
    - [计费模型](#billable-model)
    - [API 密钥](#api-keys)
    - [Paddle JS](#paddle-js)
    - [货币配置](#currency-configuration)
    - [覆盖默认模型](#overriding-default-models)
- [快速入门](#quickstart)
    - [销售产品](#quickstart-selling-products)
    - [销售订阅](#quickstart-selling-subscriptions)
- [结账会话](#checkout-sessions)
    - [弹窗结账](#overlay-checkout)
    - [内联结账](#inline-checkout)
    - [访客结账](#guest-checkouts)
- [价格预览](#price-previews)
    - [客户价格预览](#customer-price-previews)
    - [折扣](#price-discounts)
- [客户](#customers)
    - [客户默认值](#customer-defaults)
    - [获取客户](#retrieving-customers)
    - [创建客户](#creating-customers)
- [订阅](#subscriptions)
    - [创建订阅](#creating-subscriptions)
    - [检查订阅状态](#checking-subscription-status)
    - [订阅单次收费](#subscription-single-charges)
    - [更新支付信息](#updating-payment-information)
    - [更改订阅计划](#changing-plans)
    - [订阅数量](#subscription-quantity)
    - [多产品订阅](#subscriptions-with-multiple-products)
    - [多重订阅](#multiple-subscriptions)
    - [暂停订阅](#pausing-subscriptions)
    - [取消订阅](#canceling-subscriptions)
- [订阅试用](#subscription-trials)
    - [预先提供支付方式](#with-payment-method-up-front)
    - [无需预先提供支付方式](#without-payment-method-up-front)
    - [延长或激活试用期](#extend-or-activate-a-trial)
- [处理 Paddle Webhook](#handling-paddle-webhooks)
    - [定义 Webhook 事件处理器](#defining-webhook-event-handlers)
    - [验证 Webhook 签名](#verifying-webhook-signatures)
- [单次收费](#single-charges)
    - [为产品收费](#charging-for-products)
    - [交易退款](#refunding-transactions)
    - [交易抵扣](#crediting-transactions)
- [交易记录](#transactions)
    - [历史与即将发生的付款](#past-and-upcoming-payments)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

> [!WARNING]
> 本文档适用于 Cashier Paddle 2.x 与 Paddle Billing 的集成。如果你仍在使用 Paddle Classic，则应使用 [Cashier Paddle 1.x](https://github.com/laravel/cashier-paddle/tree/1.x)。

[Laravel Cashier Paddle](https://github.com/laravel/cashier-paddle) 为 [Paddle 的](https://paddle.com) 订阅计费服务提供了富有表现力且流畅的接口。它处理了几乎所有令人生畏的样板订阅计费代码。除了基本的订阅管理外，Cashier 还可以处理：切换订阅、订阅「数量」、暂停订阅、取消宽限期等更多功能。

在深入使用 Cashier Paddle 之前，我们还建议你查阅 Paddle 的[概念指南](https://developer.paddle.com/concepts/overview)和 [API 文档](https://developer.paddle.com/api-reference/overview)。

<a id="upgrading-cashier" name="upgrading-cashier"></a>
## 升级 Cashier

升级到新版本的 Cashier 时，务必仔细阅读[升级指南](https://github.com/laravel/cashier-paddle/blob/master/UPGRADE.md)。

<a id="installation" name="installation"></a>
## 安装

首先，使用 Composer 包管理器安装适用于 Paddle 的 Cashier 扩展包：

```shell
composer require laravel/cashier-paddle
```

接下来，你应该使用 `vendor:publish` Artisan 命令发布 Cashier 数据库迁移文件：

```shell
php artisan vendor:publish --tag="cashier-migrations"
```

然后，你应该运行应用程序的数据库迁移。Cashier 数据库迁移将创建一个新的 `customers` 表。此外，还会创建新的 `subscriptions` 和 `subscription_items` 表，用于存储客户的所有订阅信息。最后，还会创建一个新的 `transactions` 表，用于存储与你的客户关联的所有 Paddle 交易记录：

```shell
php artisan migrate
```

> [!WARNING]
> 为确保 Cashier 正确处理所有 Paddle 事件，请记住[配置 Cashier 的 Webhook 处理](#handling-paddle-webhooks)。

<a id="paddle-sandbox" name="paddle-sandbox"></a>
### Paddle 沙盒环境

在本地和预发布环境开发期间，你应该[注册一个 Paddle 沙盒账号](https://sandbox-login.paddle.com/signup)。该账号将为你提供一个沙盒环境，以便在不产生实际付款的情况下测试和开发应用程序。你可以使用 Paddle 的[测试卡号](https://developer.paddle.com/concepts/payment-methods/credit-debit-card#test-payment-method)来模拟各种支付场景。

使用 Paddle 沙盒环境时，应在应用程序的 `.env` 文件中将 `PADDLE_SANDBOX` 环境变量设置为 `true`：

```ini
PADDLE_SANDBOX=true
```

完成应用程序开发后，你可以[申请 Paddle 商户账号](https://paddle.com)。在将应用程序投入生产之前，Paddle 需要审核并批准你应用程序的域名。

<a id="configuration" name="configuration"></a>
## 配置

<a id="billable-model" name="billable-model"></a>
### 计费模型

在使用 Cashier 之前，必须将 `Billable` Trait 添加到你的用户模型定义中。该 Trait 提供了多种方法，使你能够执行常见的计费任务，例如创建订阅和更新支付方式信息：

```php
use Laravel\Paddle\Billable;

class User extends Authenticatable
{
    use Billable;
}
```

如果你有非用户的可计费实体，也可以将该 Trait 添加到这些类中：

```php
use Illuminate\Database\Eloquent\Model;
use Laravel\Paddle\Billable;

class Team extends Model
{
    use Billable;
}
```

<a id="api-keys" name="api-keys"></a>
### API 密钥

接下来，你应该在应用程序的 `.env` 文件中配置 Paddle 密钥。你可以从 Paddle 控制面板获取你的 Paddle API 密钥：

```ini
PADDLE_CLIENT_SIDE_TOKEN=your-paddle-client-side-token
PADDLE_API_KEY=your-paddle-api-key
PADDLE_RETAIN_KEY=your-paddle-retain-key
PADDLE_WEBHOOK_SECRET="your-paddle-webhook-secret"
PADDLE_SANDBOX=true
```

当你使用 [Paddle 沙盒环境](#paddle-sandbox)时，应将 `PADDLE_SANDBOX` 环境变量设置为 `true`。如果你要将应用程序部署到生产环境并使用 Paddle 的正式商户环境，则应将 `PADDLE_SANDBOX` 变量设置为 `false`。

`PADDLE_RETAIN_KEY` 是可选的，仅当你将 Paddle 与 [Retain](https://developer.paddle.com/concepts/retain/overview) 配合使用时才需要设置。

<a id="paddle-js" name="paddle-js"></a>
### Paddle JS

Paddle 依赖自身的 JavaScript 库来启动 Paddle 结账小部件。你可以通过将 `@paddleJS` Blade 指令放置在应用程序布局闭合的 `</head>` 标签之前来加载该 JavaScript 库：

```blade
<head>
    ...

    @paddleJS
</head>
```

<a id="currency-configuration" name="currency-configuration"></a>
### 货币配置

你可以指定在格式化账单上显示的金额时使用的区域设置（locale）。在内部，Cashier 利用 [PHP 的 `NumberFormatter` 类](https://www.php.net/manual/en/class.numberformatter.php) 来设置货币区域：

```ini
CASHIER_CURRENCY_LOCALE=nl_BE
```

> [!WARNING]
> 若要使用 `en` 以外的区域设置，请确保服务器上已安装并配置了 `ext-intl` PHP 扩展。

<a id="overriding-default-models" name="overriding-default-models"></a>
### 覆盖默认模型

你可以自由扩展 Cashier 内部使用的模型，只需定义自己的模型并继承相应的 Cashier 模型即可：

```php
use Laravel\Paddle\Subscription as CashierSubscription;

class Subscription extends CashierSubscription
{
    // ...
}
```

定义模型后，你可以通过 `Laravel\Paddle\Cashier` 类指示 Cashier 使用你的自定义模型。通常，你应该在应用程序 `App\Providers\AppServiceProvider` 类的 `boot` 方法中告知 Cashier 你的自定义模型：

```php
use App\Models\Cashier\Subscription;
use App\Models\Cashier\Transaction;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Cashier::useSubscriptionModel(Subscription::class);
    Cashier::useTransactionModel(Transaction::class);
}
```

<a id="quickstart" name="quickstart"></a>
## 快速入门

<a id="quickstart-selling-products" name="quickstart-selling-products"></a>
### 销售产品

> [!NOTE]
> 在使用 Paddle Checkout 之前，你应该在 Paddle 控制面板中定义具有固定价格的产品。此外，你还应该[配置 Paddle 的 Webhook 处理](#handling-paddle-webhooks)。

通过应用程序提供产品和订阅计费可能会令人望而生畏。然而，借助 Cashier 和 [Paddle 的弹窗结账（Checkout Overlay）](https://developer.paddle.com/concepts/sell/overlay-checkout)，你可以轻松构建现代化、健壮的支付集成。

为了针对非周期性的单次收费产品向客户收款，我们将利用 Cashier 配合 Paddle 的弹窗结账向客户收费，客户将在其中提供支付详情并确认购买。通过弹窗结账完成付款后，客户将被重定向到你在应用程序中指定的成功 URL：

```php
use Illuminate\Http\Request;

Route::get('/buy', function (Request $request) {
    $checkout = $request->user()->checkout('pri_deluxe_album')
        ->returnTo(route('dashboard'));

    return view('buy', ['checkout' => $checkout]);
})->name('checkout');
```

如上例所示，我们将利用 Cashier 提供的 `checkout` 方法创建一个结账对象，以便针对给定的「价格标识符」向客户展示 Paddle 弹窗结账界面。使用 Paddle 时，「价格」是指[为特定产品定义的价格](https://developer.paddle.com/build/products/create-products-prices)。

如有必要，`checkout` 方法会自动在 Paddle 中创建一名客户，并将该 Paddle 客户记录关联到应用程序数据库中对应的用户。完成结账会话后，客户将被重定向到专门的成功页面，你可以在该页面向客户展示提示信息。

在 `buy` 视图中，我们将包含一个用于显示弹窗结账的按钮。Cashier Paddle 内置了 `paddle-button` Blade 组件；不过，你也可以[手动渲染弹窗结账](#manually-rendering-an-overlay-checkout)：

```html
<x-paddle-button :checkout="$checkout" class="px-8 py-4">
    Buy Product
</x-paddle-button>
```

<a id="providing-meta-data-to-paddle-checkout" name="providing-meta-data-to-paddle-checkout"></a>
#### 向 Paddle 结账提供元数据

在销售产品时，通常会通过应用程序自行定义的 `Cart` 和 `Order` 模型来跟踪已完成的订单和已购买的产品。当把客户引导至 Paddle 弹窗结账完成购买时，你可能需要提供一个现有的订单标识符，以便在客户被重定向回你的应用程序时，将已完成的购买与对应的订单关联起来。

为此，你可以向 `checkout` 方法提供一个自定义数据数组。假设当用户开始结账流程时，我们的应用程序内部会创建一个待处理的 `Order`。请记住，本例中的 `Cart` 和 `Order` 模型仅作演示之用，并非由 Cashier 提供。你可以根据自己应用程序的需求自由实现这些概念：

```php
use App\Models\Cart;
use App\Models\Order;
use Illuminate\Http\Request;

Route::get('/cart/{cart}/checkout', function (Request $request, Cart $cart) {
    $order = Order::create([
        'cart_id' => $cart->id,
        'price_ids' => $cart->price_ids,
        'status' => 'incomplete',
    ]);

    $checkout = $request->user()->checkout($order->price_ids)
        ->customData(['order_id' => $order->id]);

    return view('billing', ['checkout' => $checkout]);
})->name('checkout');
```

如上例所示，当用户开始结账流程时，我们会将购物车/订单关联的所有 Paddle 价格标识符提供给 `checkout` 方法。当然，当客户添加商品时，你的应用程序负责将这些项目与「购物车」或订单关联起来。我们还通过 `customData` 方法将订单 ID 提供给 Paddle 弹窗结账。

当然，一旦客户完成了结账流程，你很可能会希望将该订单标记为「已完成」。为此，你可以监听由 Paddle 分发并经由 Cashier 触发的事件所对应的 Webhook，从而将订单信息存储到数据库中。

首先，监听由 Cashier 分发的 `TransactionCompleted` 事件。通常，你应该在应用程序 `AppServiceProvider` 的 `boot` 方法中注册该事件监听器：

```php
use App\Listeners\CompleteOrder;
use Illuminate\Support\Facades\Event;
use Laravel\Paddle\Events\TransactionCompleted;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Event::listen(TransactionCompleted::class, CompleteOrder::class);
}
```

在本例中，`CompleteOrder` 监听器可能如下所示：

```php
namespace App\Listeners;

use App\Models\Order;
use Laravel\Paddle\Cashier;
use Laravel\Paddle\Events\TransactionCompleted;

class CompleteOrder
{
    /**
     * Handle the incoming Cashier webhook event.
     */
    public function handle(TransactionCompleted $event): void
    {
        $orderId = $event->payload['data']['custom_data']['order_id'] ?? null;

        $order = Order::findOrFail($orderId);

        $order->update(['status' => 'completed']);
    }
}
```

有关 [`transaction.completed` 事件所包含数据](https://developer.paddle.com/webhooks/transactions/transaction-completed)的更多信息，请参阅 Paddle 文档。

<a id="quickstart-selling-subscriptions" name="quickstart-selling-subscriptions"></a>
### 销售订阅

> [!NOTE]
> 在使用 Paddle Checkout 之前，你应该在 Paddle 控制面板中定义具有固定价格的产品。此外，你还应该[配置 Paddle 的 Webhook 处理](#handling-paddle-webhooks)。

通过应用程序提供产品和订阅计费可能会令人望而生畏。然而，借助 Cashier 和 [Paddle 的弹窗结账（Checkout Overlay）](https://developer.paddle.com/concepts/sell/overlay-checkout)，你可以轻松构建现代化、健壮的支付集成。

为了学习如何使用 Cashier 和 Paddle 弹窗结账来销售订阅，让我们考虑一个简单的订阅服务场景：包含基础版包月（`price_basic_monthly`）和包年（`price_basic_yearly`）计划。这两个价格可以在我们的 Paddle 控制面板中归类到「Basic」产品（`pro_basic`）下。此外，我们的订阅服务还可以提供一个「Expert」计划作为 `pro_expert`。

首先，让我们了解客户如何订阅我们的服务。当然，你可以想象客户可能会点击我们应用程序定价页面上 Basic 计划的「订阅」按钮。该按钮将针对他们所选的计划调用 Paddle 弹窗结账。首先，让我们通过 `checkout` 方法发起一个结账会话：

```php
use Illuminate\Http\Request;

Route::get('/subscribe', function (Request $request) {
    $checkout = $request->user()->checkout('price_basic_monthly')
        ->returnTo(route('dashboard'));

    return view('subscribe', ['checkout' => $checkout]);
})->name('subscribe');
```

在 `subscribe` 视图中，我们将包含一个用于显示弹窗结账的按钮。Cashier Paddle 内置了 `paddle-button` Blade 组件；不过，你也可以[手动渲染弹窗结账](#manually-rendering-an-overlay-checkout)：

```html
<x-paddle-button :checkout="$checkout" class="px-8 py-4">
    Subscribe
</x-paddle-button>
```

现在，当点击「订阅」按钮时，客户将能够输入支付详情并发起订阅。为了知晓他们的订阅何时真正开始（因为某些支付方式需要几秒钟来处理），你还应该[配置 Cashier 的 Webhook 处理](#handling-paddle-webhooks)。

既然客户已经可以开始订阅，我们需要限制应用程序的某些部分，使只有已订阅的用户才能访问它们。当然，我们始终可以通过 Cashier 的 `Billable` Trait 提供的 `subscribed` 方法来确定用户当前的订阅状态：

```blade
@if ($user->subscribed())
    <p>You are subscribed.</p>
@endif
```

我们甚至可以轻松判断用户是否订阅了特定产品或价格：

```blade
@if ($user->subscribedToProduct('pro_basic'))
    <p>You are subscribed to our Basic product.</p>
@endif

@if ($user->subscribedToPrice('price_basic_monthly'))
    <p>You are subscribed to our monthly Basic plan.</p>
@endif
```

<a id="quickstart-building-a-subscribed-middleware" name="quickstart-building-a-subscribed-middleware"></a>
#### 构建已订阅中间件

为了方便起见，你可能希望创建一个[中间件](/php/docs/13.x/middleware)来判断传入请求是否来自已订阅用户。一旦定义了该中间件，你就可以轻松地将其分配给路由，以防止未订阅的用户访问该路由：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class Subscribed
{
    /**
     * Handle an incoming request.
     */
    public function handle(Request $request, Closure $next): Response
    {
        if (! $request->user()?->subscribed()) {
            // Redirect user to billing page and ask them to subscribe...
            return redirect('/subscribe');
        }

        return $next($request);
    }
}
```

定义中间件后，你可以将其分配给路由：

```php
use App\Http\Middleware\Subscribed;

Route::get('/dashboard', function () {
    // ...
})->middleware([Subscribed::class]);
```
<a id="quickstart-allowing-customers-to-manage-their-billing-plan" name="quickstart-allowing-customers-to-manage-their-billing-plan"></a>
#### 允许客户管理其计费方案

当然，客户可能会希望将订阅方案更改为其他产品或“档位”。在上面的示例中，我们希望允许客户将其方案从按月订阅更改为按年订阅。为此，你需要实现类似按钮的功能，使其指向以下路由：

```php
use Illuminate\Http\Request;

Route::put('/subscription/{price}/swap', function (Request $request, $price) {
    $user->subscription()->swap($price); // With "$price" being "price_basic_yearly" for this example.

    return redirect()->route('dashboard');
})->name('subscription.swap');
```

除了切换方案之外，你还需要允许客户取消订阅。与切换方案类似，提供一个指向以下路由的按钮即可：

```php
use Illuminate\Http\Request;

Route::put('/subscription/cancel', function (Request $request, $price) {
    $user->subscription()->cancel();

    return redirect()->route('dashboard');
})->name('subscription.cancel');
```

现在，订阅将会在当前计费周期结束时被取消。

> [!NOTE]
> 只要你配置好了 Cashier 的 Webhook 处理，Cashier 就会通过检查来自 Paddle 的传入 Webhook，自动保持应用中 Cashier 相关数据库表的同步。例如，当你通过 Paddle 控制台取消客户的订阅时，Cashier 会收到对应的 Webhook，并在应用的数据库中将该订阅标记为“canceled”。

<a id="checkout-sessions" name="checkout-sessions"></a>
## 结账会话

大多数向客户收费的操作都是通过 Paddle 的[叠加结账组件（Checkout Overlay widget）](https://developer.paddle.com/build/checkout/build-overlay-checkout)或[内联结账（inline checkout）](https://developer.paddle.com/build/checkout/build-branded-inline-checkout)使用“结账（checkout）”来完成的。

在使用 Paddle 处理结账付款之前，你应该先在 Paddle 结账设置控制台中定义应用的[默认付款链接](https://developer.paddle.com/build/transactions/default-payment-link#set-default-link)。

<a id="overlay-checkout" name="overlay-checkout"></a>
### 叠加结账

在显示叠加结账组件之前，你必须先使用 Cashier 生成一个结账会话。结账会话会告知结账组件应执行的计费操作：

```php
use Illuminate\Http\Request;

Route::get('/buy', function (Request $request) {
    $checkout = $user->checkout('pri_34567')
        ->returnTo(route('dashboard'));

    return view('billing', ['checkout' => $checkout]);
});
```

Cashier 包含一个 `paddle-button` [Blade 组件](/php/docs/13.x/blade#components)。你可以将结账会话作为“prop”传递给该组件。当点击此按钮时，就会显示 Paddle 的结账组件：

```html
<x-paddle-button :checkout="$checkout" class="px-8 py-4">
    Subscribe
</x-paddle-button>
```

默认情况下，这将使用 Paddle 的默认样式显示组件。你可以通过向组件添加 [Paddle 支持的属性](https://developer.paddle.com/paddlejs/html-data-attributes)（例如 `data-theme='light'` 属性）来自定义该组件：

```html
<x-paddle-button :checkout="$checkout" class="px-8 py-4" data-theme="light">
    Subscribe
</x-paddle-button>
```

Paddle 结账组件是异步的。用户在组件中创建订阅后，Paddle 会向你的应用发送 Webhook，以便你在应用的数据库中正确更新订阅状态。因此，正确[设置 Webhook](#handling-paddle-webhooks) 以处理来自 Paddle 的状态变更非常重要。

> [!WARNING]
> 在订阅状态发生变更后，接收对应 Webhook 的延迟通常很短，但你在应用中仍需考虑到这种情况：用户在完成结账后，其订阅可能不会立即可用。

<a id="manually-rendering-an-overlay-checkout" name="manually-rendering-an-overlay-checkout"></a>
#### 手动渲染叠加结账

你也可以不使用 Laravel 内置的 Blade 组件，而是手动渲染叠加结账。首先，[按照前面示例中的方式](#overlay-checkout)生成结账会话：

```php
use Illuminate\Http\Request;

Route::get('/buy', function (Request $request) {
    $checkout = $user->checkout('pri_34567')
        ->returnTo(route('dashboard'));

    return view('billing', ['checkout' => $checkout]);
});
```

接下来，你可以使用 Paddle.js 初始化结账。在此示例中，我们将创建一个带有 `paddle_button` 类的链接。Paddle.js 会检测到该类，并在点击链接时显示叠加结账：

```blade
<?php
$items = $checkout->getItems();
$customer = $checkout->getCustomer();
$custom = $checkout->getCustomData();
?>

<a
    href='#!'
    class='paddle_button'
    data-items='{!! json_encode($items) !!}'
    @if ($customer) data-customer-id='{{ $customer->paddle_id }}' @endif
    @if ($custom) data-custom-data='{{ json_encode($custom) }}' @endif
    @if ($returnUrl = $checkout->getReturnUrl()) data-success-url='{{ $returnUrl }}' @endif
>
    Buy Product
</a>
```

<a id="inline-checkout" name="inline-checkout"></a>
### 内联结账

如果你不想使用 Paddle 的“叠加”样式结账组件，Paddle 还提供了内联显示组件的选项。虽然这种方式不允许你调整结账页面的任何 HTML 字段，但它允许你将该组件直接嵌入到你的应用中。

为了方便你快速上手内联结账，Cashier 提供了一个 `paddle-checkout` Blade 组件。首先，你需要[生成一个结账会话](#overlay-checkout)：

```php
use Illuminate\Http\Request;

Route::get('/buy', function (Request $request) {
    $checkout = $user->checkout('pri_34567')
        ->returnTo(route('dashboard'));

    return view('billing', ['checkout' => $checkout]);
});
```

然后，你可以将结账会话传递给组件的 `checkout` 属性：

```blade
<x-paddle-checkout :checkout="$checkout" class="w-full" />
```

要调整内联结账组件的高度，可以向 Blade 组件传递 `height` 属性：

```blade
<x-paddle-checkout :checkout="$checkout" class="w-full" height="500" />
```

有关内联结账自定义选项的更多详细信息，请参阅 Paddle 的[内联结账指南](https://developer.paddle.com/build/checkout/build-branded-inline-checkout)和[可用结账设置](https://developer.paddle.com/build/checkout/set-up-checkout-default-settings)。

<a id="manually-rendering-an-inline-checkout" name="manually-rendering-an-inline-checkout"></a>
#### 手动渲染内联结账

你也可以不使用 Laravel 内置的 Blade 组件，而是手动渲染内联结账。首先，[按照前面示例中的方式](#inline-checkout)生成结账会话：

```php
use Illuminate\Http\Request;

Route::get('/buy', function (Request $request) {
    $checkout = $user->checkout('pri_34567')
        ->returnTo(route('dashboard'));

    return view('billing', ['checkout' => $checkout]);
});
```

接下来，你可以使用 Paddle.js 初始化结账。在此示例中，我们将使用 [Alpine.js](https://github.com/alpinejs/alpine) 进行演示；不过，你可以自由修改此示例以适配你自己的前端技术栈：

```blade
<?php
$options = $checkout->options();

$options['settings']['frameTarget'] = 'paddle-checkout';
$options['settings']['frameInitialHeight'] = 366;
?>

<div class="paddle-checkout" x-data="{}" x-init="
    Paddle.Checkout.open(@json($options));
">
</div>
```

<a id="guest-checkouts" name="guest-checkouts"></a>
### 访客结账

有时，你可能需要为无需在应用中拥有账号的用户创建结账会话。为此，可以使用 `guest` 方法：

```php
use Illuminate\Http\Request;
use Laravel\Paddle\Checkout;

Route::get('/buy', function (Request $request) {
    $checkout = Checkout::guest(['pri_34567'])
        ->returnTo(route('home'));

    return view('billing', ['checkout' => $checkout]);
});
```

然后，你可以将结账会话提供给 [Paddle 按钮](#overlay-checkout)或[内联结账](#inline-checkout) Blade 组件。

<a id="price-previews" name="price-previews"></a>
## 价格预览

Paddle 允许你按货币自定义价格，实质上是允许你为不同国家/地区配置不同的价格。Cashier Paddle 允许你使用 `previewPrices` 方法获取所有这些价格。该方法接受你希望获取价格的价格 ID：

```php
use Laravel\Paddle\Cashier;

$prices = Cashier::previewPrices(['pri_123', 'pri_456']);
```

货币将根据请求的 IP 地址确定；不过，你也可以选择性地提供一个特定的国家/地区来获取对应的价格：

```php
use Laravel\Paddle\Cashier;

$prices = Cashier::previewPrices(['pri_123', 'pri_456'], ['address' => [
    'country_code' => 'BE',
    'postal_code' => '1234',
]]);
```

获取价格后，你可以按任意方式展示它们：

```blade
<ul>
    @foreach ($prices as $price)
        <li>{{ $price->product['name'] }} - {{ $price->total() }}</li>
    @endforeach
</ul>
```

你也可以分别显示小计价格和税额：

```blade
<ul>
    @foreach ($prices as $price)
        <li>{{ $price->product['name'] }} - {{ $price->subtotal() }} (+ {{ $price->tax() }} tax)</li>
    @endforeach
</ul>
```

欲了解更多信息，请[查阅 Paddle 关于价格预览的 API 文档](https://developer.paddle.com/api-reference/pricing-preview/preview-prices)。

<a id="customer-price-previews" name="customer-price-previews"></a>
### 客户价格预览

如果用户已经是客户，并且你希望展示适用于该客户的价格，可以直接从客户实例获取价格：

```php
use App\Models\User;

$prices = User::find(1)->previewPrices(['pri_123', 'pri_456']);
```

在内部，Cashier 会使用用户的客户 ID 来获取其所用货币的价格。例如，居住在美国的用户将看到美元价格，而比利时的用户将看到欧元价格。如果找不到匹配的货币，将使用产品的默认货币。你可以在 Paddle 控制面板中自定义产品或订阅方案的所有价格。

<a id="price-discounts" name="price-discounts"></a>
### 折扣

你还可以选择显示折后价格。调用 `previewPrices` 方法时，通过 `discount_id` 选项提供折扣 ID：

```php
use Laravel\Paddle\Cashier;

$prices = Cashier::previewPrices(['pri_123', 'pri_456'], [
    'discount_id' => 'dsc_123'
]);
```

然后，显示计算后的价格：

```blade
<ul>
    @foreach ($prices as $price)
        <li>{{ $price->product['name'] }} - {{ $price->total() }}</li>
    @endforeach
</ul>
```

<a id="customers" name="customers"></a>
## 客户

<a id="customer-defaults" name="customer-defaults"></a>
### 客户默认值

Cashier 允许你在创建结账会话时为客户定义一些实用的默认值。设置这些默认值可以预填客户的电子邮件地址和姓名，使他们能够立即进入结账组件的付款步骤。你可以通过重写可计费模型上的以下方法来设置这些默认值：

```php
/**
 * Get the customer's name to associate with Paddle.
 */
public function paddleName(): string|null
{
    return $this->name;
}

/**
 * Get the customer's email address to associate with Paddle.
 */
public function paddleEmail(): string|null
{
    return $this->email;
}
```

这些默认值将用于 Cashier 中生成[结账会话](#checkout-sessions)的每一个操作。

<a id="retrieving-customers" name="retrieving-customers"></a>
### 获取客户

你可以使用 `Cashier::findBillable` 方法通过 Paddle 客户 ID 获取客户。该方法将返回可计费模型的实例：

```php
use Laravel\Paddle\Cashier;

$user = Cashier::findBillable($customerId);
```

<a id="creating-customers" name="creating-customers"></a>
### 创建客户

有时，你可能希望在不开启订阅的情况下创建一个 Paddle 客户。你可以使用 `createAsCustomer` 方法来实现：

```php
$customer = $user->createAsCustomer();
```

该方法将返回一个 `Laravel\Paddle\Customer` 实例。在 Paddle 中创建客户后，你可以日后再为其开启订阅。你可以提供一个可选的 `$options` 数组，传入任何额外的 [Paddle API 支持的客户创建参数](https://developer.paddle.com/api-reference/customers/create-customer)：

```php
$customer = $user->createAsCustomer($options);
```

<a id="subscriptions" name="subscriptions"></a>
## 订阅

<a id="creating-subscriptions" name="creating-subscriptions"></a>
### 创建订阅

要创建订阅，首先从数据库中获取可计费模型的实例，这通常是 `App\Models\User` 的实例。获取模型实例后，你可以使用 `subscribe` 方法为该模型创建结账会话：

```php
use Illuminate\Http\Request;

Route::get('/user/subscribe', function (Request $request) {
    $checkout = $request->user()->subscribe($premium = 'pri_123', 'default')
        ->returnTo(route('home'));

    return view('billing', ['checkout' => $checkout]);
});
```

传递给 `subscribe` 方法的第一个参数是用户要订阅的具体价格。该值应对应 Paddle 中价格的标识符。`returnTo` 方法接受一个 URL，用户在成功完成结账后将被重定向到该 URL。传递给 `subscribe` 方法的第二个参数应该是订阅的内部“类型”。如果你的应用只提供单一订阅，你可以将其命名为 `default` 或 `primary`。此订阅类型仅用于应用内部使用，不应展示给用户。此外，它不应包含空格，并且一旦创建订阅后就绝不应该更改。

你还可以使用 `customData` 方法提供有关订阅的自定义元数据数组：

```php
$checkout = $request->user()->subscribe($premium = 'pri_123', 'default')
    ->customData(['key' => 'value'])
    ->returnTo(route('home'));
```

创建订阅结账会话后，即可将该结账会话提供给 Cashier Paddle 内置的 `paddle-button` [Blade 组件](#overlay-checkout)：

```blade
<x-paddle-button :checkout="$checkout" class="px-8 py-4">
    Subscribe
</x-paddle-button>
```

用户完成结账后，Paddle 将分发一个 `subscription_created` Webhook。Cashier 会接收此 Webhook 并为你的客户设置订阅。为确保你的应用能够正确接收和处理所有 Webhook，请确保已正确[设置 Webhook 处理](#handling-paddle-webhooks)。

<a id="checking-subscription-status" name="checking-subscription-status"></a>
### 检查订阅状态

一旦用户订阅了你的应用，你可以使用多种便捷方法来检查其订阅状态。首先，如果用户拥有有效订阅（即使该订阅当前正处于试用期内），`subscribed` 方法将返回 `true`：

```php
if ($user->subscribed()) {
    // ...
}
```

如果你的应用提供多种订阅，可以在调用 `subscribed` 方法时指定订阅名称：

```php
if ($user->subscribed('default')) {
    // ...
}
```

`subscribed` 方法也非常适合用于[路由中间件](/php/docs/13.x/middleware)，使你能够根据用户的订阅状态过滤对路由和控制器的访问：

```php
<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class EnsureUserIsSubscribed
{
    /**
     * Handle an incoming request.
     *
     * @param  \Closure(\Illuminate\Http\Request): (\Symfony\Component\HttpFoundation\Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        if ($request->user() && ! $request->user()->subscribed()) {
            // This user is not a paying customer...
            return redirect('/billing');
        }

        return $next($request);
    }
}
```

如果你想判断用户是否仍处于试用期内，可以使用 `onTrial` 方法。该方法可用于判断是否应向用户显示他们仍处于试用期的提示：

```php
if ($user->subscription()->onTrial()) {
    // ...
}
```

`subscribedToPrice` 方法可用于根据给定的 Paddle 价格 ID 判断用户是否订阅了特定方案。在下面的示例中，我们将判断用户的 `default` 订阅是否正在订阅月度价格：

```php
if ($user->subscribedToPrice($monthly = 'pri_123', 'default')) {
    // ...
}
```

`recurring` 方法可用于判断用户当前是否处于有效订阅中，且不再处于试用期或宽限期内：

```php
if ($user->subscription()->recurring()) {
    // ...
}
```

<a id="canceled-subscription-status" name="canceled-subscription-status"></a>
#### 已取消的订阅状态

要判断用户是否曾是有效订阅者但已取消订阅，可以使用 `canceled` 方法：

```php
if ($user->subscription()->canceled()) {
    // ...
}
```

你还可以判断用户是否已取消订阅，但在订阅完全到期前仍处于“宽限期”。例如，如果用户在 3 月 5 日取消了原定于 3 月 10 日到期的订阅，则该用户在 3 月 10 日之前处于“宽限期”。此外，在此期间 `subscribed` 方法仍将返回 `true`：

```php
if ($user->subscription()->onGracePeriod()) {
    // ...
}
```

<a id="past-due-status" name="past-due-status"></a>
#### 逾期状态

如果订阅付款失败，它将被标记为 `past_due`。当订阅处于此状态时，在客户更新付款信息之前，该订阅将处于非活动状态。你可以使用订阅实例上的 `pastDue` 方法来判断订阅是否已逾期：

```php
if ($user->subscription()->pastDue()) {
    // ...
}
```

当订阅逾期时，你应该引导用户[更新其付款信息](#updating-payment-information)。

如果你希望处于 `past_due` 状态的订阅仍被视为有效，可以使用 Cashier 提供的 `keepPastDueSubscriptionsActive` 方法。通常，应在 `AppServiceProvider` 的 `register` 方法中调用该方法：

```php
use Laravel\Paddle\Cashier;

/**
 * Register any application services.
 */
public function register(): void
{
    Cashier::keepPastDueSubscriptionsActive();
}
```

> [!WARNING]
> 当订阅处于 `past_due` 状态时，在更新付款信息之前无法对其进行更改。因此，当订阅处于 `past_due` 状态时，调用 `swap` 和 `updateQuantity` 方法将会抛出异常。

<a id="subscription-scopes" name="subscription-scopes"></a>
#### 订阅作用域

大多数订阅状态也提供了对应的查询作用域，方便你在数据库中轻松查询处于特定状态的订阅：

```php
// Get all valid subscriptions...
$subscriptions = Subscription::query()->valid()->get();

// Get all of the canceled subscriptions for a user...
$subscriptions = $user->subscriptions()->canceled()->get();
```

可用作用域的完整列表如下：

```php
Subscription::query()->valid();
Subscription::query()->onTrial();
Subscription::query()->expiredTrial();
Subscription::query()->notOnTrial();
Subscription::query()->active();
Subscription::query()->recurring();
Subscription::query()->pastDue();
Subscription::query()->paused();
Subscription::query()->notPaused();
Subscription::query()->onPausedGracePeriod();
Subscription::query()->notOnPausedGracePeriod();
Subscription::query()->canceled();
Subscription::query()->notCanceled();
Subscription::query()->onGracePeriod();
Subscription::query()->notOnGracePeriod();
```

<a id="subscription-single-charges" name="subscription-single-charges"></a>
### 订阅单次收费

订阅单次收费允许你在订阅之外向订阅用户收取一次性费用。调用 `charge` 方法时，必须提供一个或多个价格 ID：

```php
// Charge a single price...
$response = $user->subscription()->charge('pri_123');

// Charge multiple prices at once...
$response = $user->subscription()->charge(['pri_123', 'pri_456']);
```

`charge` 方法要到客户订阅的下一个计费周期才会实际扣费。如果你想立即向客户开具账单并扣费，可以改用 `chargeAndInvoice` 方法：

```php
$response = $user->subscription()->chargeAndInvoice('pri_123');
```
<a id="updating-payment-information" name="updating-payment-information"></a>
### 更新支付信息

Paddle 始终会为每个订阅保存一种支付方式。如果你想更新订阅的默认支付方式，应使用订阅模型上的 `redirectToUpdatePaymentMethod` 方法，将客户重定向到 Paddle 托管的支付方式更新页面：

```php
use Illuminate\Http\Request;

Route::get('/update-payment-method', function (Request $request) {
    $user = $request->user();

    return $user->subscription()->redirectToUpdatePaymentMethod();
});
```

当用户完成信息更新后，Paddle 将会派发一个 `subscription_updated` webhook，并在你的应用数据库中更新订阅详情。

<a id="changing-plans" name="changing-plans"></a>
### 更改订阅计划

用户订阅你的应用后，有时可能会希望更改为新的订阅计划。要为用户更新订阅计划，你应该将 Paddle 价格的标识符传递给订阅的 `swap` 方法：

```php
use App\Models\User;

$user = User::find(1);

$user->subscription()->swap($premium = 'pri_456');
```

如果你想更改计划并立即向用户开具发票，而不是等到下一个计费周期，可以使用 `swapAndInvoice` 方法：

```php
$user = User::find(1);

$user->subscription()->swapAndInvoice($premium = 'pri_456');
```

<a id="prorations" name="prorations"></a>
#### 按比例计费

默认情况下，Paddle 在切换计划时会按比例计算费用。可以使用 `noProrate` 方法在更新订阅时不按比例计费：

```php
$user->subscription('default')->noProrate()->swap($premium = 'pri_456');
```

如果你想禁用按比例计费并立即向客户开具发票，可以将 `swapAndInvoice` 方法与 `noProrate` 结合使用：

```php
$user->subscription('default')->noProrate()->swapAndInvoice($premium = 'pri_456');
```

或者，如果不想因订阅变更向客户计费，可以使用 `doNotBill` 方法：

```php
$user->subscription('default')->doNotBill()->swap($premium = 'pri_456');
```

有关 Paddle 按比例计费策略的更多信息，请参阅 Paddle 的[按比例计费文档](https://developer.paddle.com/concepts/subscriptions/proration)。

<a id="subscription-quantity" name="subscription-quantity"></a>
### 订阅数量

有时订阅会受到“数量”的影响。例如，一个项目管理应用可能按每个项目每月收取 10 美元。要轻松地增加或减少订阅的数量，请使用 `incrementQuantity` 和 `decrementQuantity` 方法：

```php
$user = User::find(1);

$user->subscription()->incrementQuantity();

// Add five to the subscription's current quantity...
$user->subscription()->incrementQuantity(5);

$user->subscription()->decrementQuantity();

// Subtract five from the subscription's current quantity...
$user->subscription()->decrementQuantity(5);
```

或者，你也可以使用 `updateQuantity` 方法设置特定数量：

```php
$user->subscription()->updateQuantity(10);
```

可以使用 `noProrate` 方法在不按比例计费的情况下更新订阅数量：

```php
$user->subscription()->noProrate()->updateQuantity(10);
```

<a id="quantities-for-subscription-with-multiple-products" name="quantities-for-subscription-with-multiple-products"></a>
#### 多产品订阅的数量

如果你的订阅是[包含多个产品的订阅](#subscriptions-with-multiple-products)，则应将要增加或减少数量的价格 ID 作为第二个参数传递给递增 / 递减方法：

```php
$user->subscription()->incrementQuantity(1, 'price_chat');
```

<a id="subscriptions-with-multiple-products" name="subscriptions-with-multiple-products"></a>
### 多产品订阅

[多产品订阅](https://developer.paddle.com/build/subscriptions/add-remove-products-prices-addons)允许你为单个订阅分配多个计费产品。例如，假设你正在构建一个客服“帮助台”应用，其基础订阅价格为每月 10 美元，同时提供一个每月额外收费 15 美元的在线聊天附加产品。

创建订阅结账会话时，你可以通过将价格数组作为第一个参数传递给 `subscribe` 方法，为指定订阅指定多个产品：

```php
use Illuminate\Http\Request;

Route::post('/user/subscribe', function (Request $request) {
    $checkout = $request->user()->subscribe([
        'price_monthly',
        'price_chat',
    ]);

    return view('billing', ['checkout' => $checkout]);
});
```

在上面的示例中，客户将在其 `default` 订阅上关联两个价格。这两个价格将按照各自的计费周期进行扣费。如有必要，你可以传递一个包含键 / 值对的关联数组，以指定每个价格的具体数量：

```php
$user = User::find(1);

$checkout = $user->subscribe(['price_monthly', 'price_chat' => 5]);
```

如果你想向现有订阅添加另一个价格，必须使用订阅的 `swap` 方法。调用 `swap` 方法时，你还应同时包含订阅当前的价格和数量：

```php
$user = User::find(1);

$user->subscription()->swap(['price_chat', 'price_original' => 2]);
```

上述示例会添加新价格，但直到下一个计费周期才会向客户收取该费用。如果你想立即向客户计费，可以使用 `swapAndInvoice` 方法：

```php
$user->subscription()->swapAndInvoice(['price_chat', 'price_original' => 2]);
```

你可以使用 `swap` 方法并省略要移除的价格，从而从订阅中移除价格：

```php
$user->subscription()->swap(['price_original' => 2]);
```

> [!WARNING]
> 你不能移除订阅中的最后一个价格。相反，你应该直接取消该订阅。

<a id="multiple-subscriptions" name="multiple-subscriptions"></a>
### 多个订阅

Paddle 允许你的客户同时拥有多个订阅。例如，你经营一家提供游泳订阅和举重订阅的健身房，每个订阅可能有不同的定价。当然，客户应该能够订阅其中任意一个计划或同时订阅两个计划。

当你的应用创建订阅时，你可以将订阅类型作为第二个参数提供给 `subscribe` 方法。该类型可以是表示用户正在发起的订阅类型的任意字符串：

```php
use Illuminate\Http\Request;

Route::post('/swimming/subscribe', function (Request $request) {
    $checkout = $request->user()->subscribe($swimmingMonthly = 'pri_123', 'swimming');

    return view('billing', ['checkout' => $checkout]);
});
```

在此示例中，我们为客户发起了一个按月计费的游泳订阅。不过，他们之后可能希望切换为按年订阅。在调整客户的订阅时，我们只需切换 `swimming` 订阅上的价格即可：

```php
$user->subscription('swimming')->swap($swimmingYearly = 'pri_456');
```

当然，你也可以完全取消该订阅：

```php
$user->subscription('swimming')->cancel();
```

<a id="pausing-subscriptions" name="pausing-subscriptions"></a>
### 暂停订阅

要暂停订阅，请调用用户订阅上的 `pause` 方法：

```php
$user->subscription()->pause();
```

当订阅被暂停时，Cashier 会自动在数据库中设置 `paused_at` 列。该列用于确定 `paused` 方法何时应开始返回 `true`。例如，如果客户在 3 月 1 日暂停了订阅，但该订阅原定于 3 月 5 日才续费，那么 `paused` 方法在 3 月 5 日之前将继续返回 `false`。这是因为通常允许用户继续使用应用直到当前计费周期结束。

默认情况下，暂停会在下一个计费周期生效，以便客户可以使用他们已付费周期的剩余时间。如果你想立即暂停订阅，可以使用 `pauseNow` 方法：

```php
$user->subscription()->pauseNow();
```

使用 `pauseUntil` 方法，你可以将订阅暂停至特定的时间点：

```php
$user->subscription()->pauseUntil(now()->plus(months: 1));
```

或者，你可以使用 `pauseNowUntil` 方法立即将订阅暂停至给定的时间点：

```php
$user->subscription()->pauseNowUntil(now()->plus(months: 1));
```

你可以使用 `onPausedGracePeriod` 方法判断用户是否已暂停订阅但仍处于“宽限期”内：

```php
if ($user->subscription()->onPausedGracePeriod()) {
    // ...
}
```

要恢复已暂停的订阅，可以调用订阅上的 `resume` 方法：

```php
$user->subscription()->resume();
```

> [!WARNING]
> 订阅在暂停期间无法修改。如果你想切换到其他计划或更新数量，必须先恢复该订阅。

<a id="canceling-subscriptions" name="canceling-subscriptions"></a>
### 取消订阅

要取消订阅，请调用用户订阅上的 `cancel` 方法：

```php
$user->subscription()->cancel();
```

当订阅被取消时，Cashier 会自动在数据库中设置 `ends_at` 列。该列用于确定 `subscribed` 方法何时应开始返回 `false`。例如，如果客户在 3 月 1 日取消了订阅，但该订阅原定于 3 月 5 日才结束，那么 `subscribed` 方法在 3 月 5 日之前将继续返回 `true`。这样做是因为通常允许用户继续使用应用直到当前计费周期结束。

你可以使用 `onGracePeriod` 方法判断用户是否已取消订阅但仍处于“宽限期”内：

```php
if ($user->subscription()->onGracePeriod()) {
    // ...
}
```

如果你想立即取消订阅，可以调用订阅上的 `cancelNow` 方法：

```php
$user->subscription()->cancelNow();
```

要阻止处于宽限期内的订阅被取消，可以调用 `stopCancelation` 方法：

```php
$user->subscription()->stopCancelation();
```

> [!WARNING]
> Paddle 的订阅在取消后无法恢复。如果你的客户希望恢复其订阅，他们必须创建一个新订阅。

<a id="subscription-trials" name="subscription-trials"></a>
## 订阅试用

<a id="with-payment-method-up-front" name="with-payment-method-up-front"></a>
### 预先提供支付方式

如果你想在预先收集客户支付方式信息的同时为其提供试用期，你应该在 Paddle 控制面板中为客户订阅的价格设置试用时间。然后，照常发起结账会话：

```php
use Illuminate\Http\Request;

Route::get('/user/subscribe', function (Request $request) {
    $checkout = $request->user()
        ->subscribe('pri_monthly')
        ->returnTo(route('home'));

    return view('billing', ['checkout' => $checkout]);
});
```

当你的应用收到 `subscription_created` 事件时，Cashier 会在应用数据库中的订阅记录上设置试用期结束日期，并通知 Paddle 在该日期之后才开始向客户计费。

> [!WARNING]
> 如果客户的订阅在试用期结束日期之前未取消，试用期一结束就会立即扣费，因此请务必通知用户其试用期结束日期。

你可以使用用户实例的 `onTrial` 方法判断用户是否处于试用期内：

```php
if ($user->onTrial()) {
    // ...
}
```

要判断现有试用是否已过期，可以使用 `hasExpiredTrial` 方法：

```php
if ($user->hasExpiredTrial()) {
    // ...
}
```

要判断用户是否正在试用特定类型的订阅，可以将该类型传递给 `onTrial` 或 `hasExpiredTrial` 方法：

```php
if ($user->onTrial('default')) {
    // ...
}

if ($user->hasExpiredTrial('default')) {
    // ...
}
```

<a id="without-payment-method-up-front" name="without-payment-method-up-front"></a>
### 无需预先提供支付方式

如果你想在不预先收集用户支付方式信息的情况下提供试用期，可以将关联到用户的客户记录上的 `trial_ends_at` 列设置为你期望的试用结束日期。这通常在用户注册期间完成：

```php
use App\Models\User;

$user = User::create([
    // ...
]);

$user->createAsCustomer([
    'trial_ends_at' => now()->plus(days: 10)
]);
```

Cashier 将这种类型的试用称为“通用试用”，因为它不关联任何现有订阅。如果当前日期未超过 `trial_ends_at` 的值，`User` 实例上的 `onTrial` 方法将返回 `true`：

```php
if ($user->onTrial()) {
    // User is within their trial period...
}
```

当你准备好为用户创建实际订阅时，可以像往常一样使用 `subscribe` 方法：

```php
use Illuminate\Http\Request;

Route::get('/user/subscribe', function (Request $request) {
    $checkout = $request->user()
        ->subscribe('pri_monthly')
        ->returnTo(route('home'));

    return view('billing', ['checkout' => $checkout]);
});
```

要获取用户的试用结束日期，可以使用 `trialEndsAt` 方法。如果用户处于试用期，该方法将返回一个 Carbon 日期实例；如果不在试用期，则返回 `null`。如果你想获取默认订阅之外特定订阅的试用结束日期，也可以传入一个可选的订阅类型参数：

```php
if ($user->onTrial('default')) {
    $trialEndsAt = $user->trialEndsAt();
}
```

如果你想专门判断用户是否处于“通用”试用期且尚未创建实际订阅，可以使用 `onGenericTrial` 方法：

```php
if ($user->onGenericTrial()) {
    // User is within their "generic" trial period...
}
```

<a id="extend-or-activate-a-trial" name="extend-or-activate-a-trial"></a>
### 延长或激活试用

你可以通过调用 `extendTrial` 方法并指定试用应结束的时间点，来延长订阅上现有的试用期：

```php
$user->subscription()->extendTrial(now()->plus(days: 5));
```

或者，你也可以通过调用订阅上的 `activate` 方法结束试用，从而立即激活订阅：

```php
$user->subscription()->activate();
```

<a id="handling-paddle-webhooks" name="handling-paddle-webhooks"></a>
## 处理 Paddle Webhook

Paddle 可以通过 webhook 向你的应用通知各种事件。默认情况下，Cashier 服务提供者会注册一个指向 Cashier webhook 控制器的路由。该控制器将处理所有传入的 webhook 请求。

默认情况下，该控制器会自动处理因扣费失败次数过多而取消的订阅、订阅更新以及支付方式变更；不过，正如我们很快就会看到的，你可以扩展该控制器以处理任何你需要的 Paddle webhook 事件。

为确保你的应用能够处理 Paddle webhook，请务必[在 Paddle 控制面板中配置 webhook URL](https://vendors.paddle.com/notifications-v2)。默认情况下，Cashier 的 webhook 控制器会响应 `/paddle/webhook` URL 路径。你应该在 Paddle 控制面板中启用的全部 webhook 列表如下：

- Customer Updated（客户已更新）
- Transaction Completed（交易已完成）
- Transaction Updated（交易已更新）
- Subscription Created（订阅已创建）
- Subscription Updated（订阅已更新）
- Subscription Paused（订阅已暂停）
- Subscription Canceled（订阅已取消）

> [!WARNING]
> 请确保使用 Cashier 内置的 [webhook 签名验证](/php/docs/13.x/cashier-paddle#verifying-webhook-signatures)中间件来保护传入请求。

<a id="webhooks-csrf-protection" name="webhooks-csrf-protection"></a>
#### Webhook 与 CSRF 保护

由于 Paddle webhook 需要绕过 Laravel 的 [CSRF 保护](/php/docs/13.x/csrf)，你应确保 Laravel 不会尝试为传入的 Paddle webhook 验证 CSRF 令牌。为此，你应在应用的 `bootstrap/app.php` 文件中将 `paddle/*` 从 CSRF 保护中排除：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->preventRequestForgery(except: [
        'paddle/*',
    ]);
})
```

<a id="webhooks-local-development" name="webhooks-local-development"></a>
#### Webhook 与本地开发

为了让 Paddle 在本地开发期间能够向你的应用发送 webhook，你需要通过站点共享服务（例如 [Ngrok](https://ngrok.com/) 或 [Expose](https://expose.dev/docs/introduction)）将你的应用暴露到公网。如果你正在使用 [Laravel Sail](/php/docs/13.x/sail) 在本地开发应用，可以使用 Sail 的[站点共享命令](/php/docs/13.x/sail#sharing-your-site)。
<a id="defining-webhook-event-handlers" name="defining-webhook-event-handlers"></a>
### 定义 Webhook 事件处理器

Cashier 会自动处理扣款失败时的订阅取消以及其他常见的 Paddle webhook。不过，如果你希望处理额外的 webhook 事件，可以通过监听 Cashier 分发的以下事件来实现：

- `Laravel\Paddle\Events\WebhookReceived`
- `Laravel\Paddle\Events\WebhookHandled`

这两个事件都包含 Paddle webhook 的完整载荷（payload）。例如，如果你希望处理 `transaction.billed` webhook，可以注册一个[监听器](/php/docs/13.x/events#defining-listeners)来处理该事件：

```php
<?php

namespace App\Listeners;

use Laravel\Paddle\Events\WebhookReceived;

class PaddleEventListener
{
    /**
     * Handle received Paddle webhooks.
     */
    public function handle(WebhookReceived $event): void
    {
        if ($event->payload['event_type'] === 'transaction.billed') {
            // Handle the incoming event...
        }
    }
}
```

Cashier 还会触发专门对应所接收 webhook 类型的事件。除了来自 Paddle 的完整载荷外，这些事件还包含用于处理该 webhook 的相关模型，例如可计费模型、订阅或收据：

<div class="content-list" markdown="1">

- `Laravel\Paddle\Events\CustomerUpdated`
- `Laravel\Paddle\Events\TransactionCompleted`
- `Laravel\Paddle\Events\TransactionUpdated`
- `Laravel\Paddle\Events\SubscriptionCreated`
- `Laravel\Paddle\Events\SubscriptionUpdated`
- `Laravel\Paddle\Events\SubscriptionPaused`
- `Laravel\Paddle\Events\SubscriptionCanceled`

</div>

你也可以通过在应用的 `.env` 文件中定义 `CASHIER_WEBHOOK` 环境变量，来覆盖默认的内置 webhook 路由。该值应为你 webhook 路由的完整 URL，并且需要与你在 Paddle 控制面板中设置的 URL 一致：

```ini
CASHIER_WEBHOOK=https://example.com/my-paddle-webhook-url
```

<a id="verifying-webhook-signatures" name="verifying-webhook-signatures"></a>
### 验证 Webhook 签名

为了保护你的 webhook 安全，你可以使用 [Paddle 的 webhook 签名](https://developer.paddle.com/webhooks/signature-verification)。为方便起见，Cashier 自动包含一个中间件，用于验证传入的 Paddle webhook 请求是否有效。

要启用 webhook 验证，请确保在应用的 `.env` 文件中定义了 `PADDLE_WEBHOOK_SECRET` 环境变量。该 webhook 密钥可从你的 Paddle 账户控制面板中获取。

<a id="single-charges" name="single-charges"></a>
## 单次收费

<a id="charging-for-products" name="charging-for-products"></a>
### 对商品收费

如果你想为客户发起一次商品购买，可以在可计费模型实例上使用 `checkout` 方法为此次购买生成结账会话。`checkout` 方法接受一个或多个价格 ID。如有需要，可以使用关联数组来提供所购买商品的数量：

```php
use Illuminate\Http\Request;

Route::get('/buy', function (Request $request) {
    $checkout = $request->user()->checkout(['pri_tshirt', 'pri_socks' => 5]);

    return view('buy', ['checkout' => $checkout]);
});
```

生成结账会话后，你可以使用 Cashier 提供的 `paddle-button` [Blade 组件](#overlay-checkout)，让用户查看 Paddle 结账小部件并完成购买：

```blade
<x-paddle-button :checkout="$checkout" class="px-8 py-4">
    Buy
</x-paddle-button>
```

结账会话拥有一个 `customData` 方法，允许你向底层交易创建过程传递任何你希望提供的自定义数据。请参阅 [Paddle 文档](https://developer.paddle.com/build/transactions/custom-data)，了解传递自定义数据时可用的选项：

```php
$checkout = $user->checkout('pri_tshirt')
    ->customData([
        'custom_option' => $value,
    ]);
```

<a id="refunding-transactions" name="refunding-transactions"></a>
### 交易退款

交易退款会将退款金额退回到客户购买时所使用的支付方式。如果你需要对一笔 Paddle 购买进行退款，可以在 `Cashier\Paddle\Transaction` 模型上使用 `refund` 方法。该方法接受退款原因作为第一个参数，以及一个或多个要退款的价格 ID（可通过关联数组指定可选金额）。你可以使用 `transactions` 方法获取指定可计费模型的交易记录。

例如，假设我们要对包含价格 `pri_123` 和 `pri_456` 的特定交易进行退款。我们希望全额退还 `pri_123`，但对 `pri_456` 仅退款两美元：

```php
use App\Models\User;

$user = User::find(1);

$transaction = $user->transactions()->first();

$response = $transaction->refund('Accidental charge', [
    'pri_123', // Fully refund this price...
    'pri_456' => 200, // Only partially refund this price...
]);
```

上述示例退还的是交易中的特定明细项目。如果你想退还整笔交易，只需提供一个退款原因即可：

```php
$response = $transaction->refund('Accidental charge');
```

有关退款的更多信息，请参阅 [Paddle 退款文档](https://developer.paddle.com/build/transactions/create-transaction-adjustments)。

> [!WARNING]
> 退款在完全处理前必须始终经过 Paddle 批准。

<a id="crediting-transactions" name="crediting-transactions"></a>
### 交易抵扣

与退款类似，你也可以对交易进行抵扣（Credit）。对交易进行抵扣会将资金添加到客户的余额中，以便用于未来的购买。交易抵扣只能针对手动收款的交易执行，而不能用于自动收款的交易（例如订阅），因为 Paddle 会自动处理订阅抵扣：

```php
$transaction = $user->transactions()->first();

// Credit a specific line item fully...
$response = $transaction->credit('Compensation', 'pri_123');
```

如需了解更多信息，请[参阅 Paddle 关于抵扣的文档](https://developer.paddle.com/build/transactions/create-transaction-adjustments)。

> [!WARNING]
> 抵扣只能应用于手动收款的交易。自动收款的交易由 Paddle 自行处理抵扣。

<a id="transactions" name="transactions"></a>
## 交易记录

你可以通过 `transactions` 属性轻松获取可计费模型的交易数组：

```php
use App\Models\User;

$user = User::find(1);

$transactions = $user->transactions;
```

交易代表你的商品和购买订单的付款记录，并附带有发票。只有已完成的交易才会存储在你应用的数据库中。

在为客户列出交易记录时，你可以使用交易实例的方法来显示相关的付款信息。例如，你可能希望在表格中列出每笔交易，方便用户轻松下载任意发票：

```html
<table>
    @foreach ($transactions as $transaction)
        <tr>
            <td>{{ $transaction->billed_at->toFormattedDateString() }}</td>
            <td>{{ $transaction->total() }}</td>
            <td>{{ $transaction->tax() }}</td>
            <td><a href="{{ route('download-invoice', $transaction->id) }}" target="_blank">Download</a></td>
        </tr>
    @endforeach
</table>
```

该 `download-invoice` 路由可能如下所示：

```php
use Illuminate\Http\Request;
use Laravel\Paddle\Transaction;

Route::get('/download-invoice/{transaction}', function (Request $request, Transaction $transaction) {
    return $transaction->redirectToInvoicePdf();
})->name('download-invoice');
```

<a id="past-and-upcoming-payments" name="past-and-upcoming-payments"></a>
### 过往和即将进行的付款

你可以使用 `lastPayment` 和 `nextPayment` 方法来检索并显示客户定期订阅的过往或即将进行的付款：

```php
use App\Models\User;

$user = User::find(1);

$subscription = $user->subscription();

$lastPayment = $subscription->lastPayment();
$nextPayment = $subscription->nextPayment();
```

这两个方法都会返回一个 `Laravel\Paddle\Payment` 实例；不过，当交易尚未通过 webhook 同步时，`lastPayment` 将返回 `null`；而当计费周期已经结束时（例如订阅已被取消），`nextPayment` 将返回 `null`：

```blade
Next payment: {{ $nextPayment->amount() }} due on {{ $nextPayment->date()->format('d/m/Y') }}
```

<a id="testing" name="testing"></a>
## 测试

在测试期间，你应该手动测试你的计费流程，以确保集成按预期工作。

对于自动化测试（包括在 CI 环境中执行的测试），你可以使用 [Laravel 的 HTTP 客户端](/php/docs/13.x/http-client#testing)来模拟（fake）向 Paddle 发起的 HTTP 调用。虽然这不会测试来自 Paddle 的真实响应，但它提供了一种无需实际调用 Paddle API 即可测试应用程序的方法。
