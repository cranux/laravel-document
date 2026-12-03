# Laravel Cashier (Stripe)

- [简介](#introduction)
- [升级 Cashier](#upgrading-cashier)
- [安装](#installation)
- [配置](#configuration)
    - [可计费模型](#billable-model)
    - [API 密钥](#api-keys)
    - [货币配置](#currency-configuration)
    - [税费配置](#tax-configuration)
    - [日志](#logging)
    - [使用自定义模型](#using-custom-models)
- [快速入门](#quickstart)
    - [销售商品](#quickstart-selling-products)
    - [销售订阅](#quickstart-selling-subscriptions)
- [客户](#customers)
    - [检索客户](#retrieving-customers)
    - [创建客户](#creating-customers)
    - [更新客户](#updating-customers)
    - [余额](#balances)
    - [税号](#tax-ids)
    - [与 Stripe 同步客户数据](#syncing-customer-data-with-stripe)
    - [账单门户](#billing-portal)
- [支付方式](#payment-methods)
    - [存储支付方式](#storing-payment-methods)
    - [检索支付方式](#retrieving-payment-methods)
    - [检查支付方式是否存在](#payment-method-presence)
    - [更新默认支付方式](#updating-the-default-payment-method)
    - [添加支付方式](#adding-payment-methods)
    - [删除支付方式](#deleting-payment-methods)
- [订阅](#subscriptions)
    - [创建订阅](#creating-subscriptions)
    - [检查订阅状态](#checking-subscription-status)
    - [更改价格](#changing-prices)
    - [订阅数量](#subscription-quantity)
    - [包含多个商品的订阅](#subscriptions-with-multiple-products)
    - [多个订阅](#multiple-subscriptions)
    - [按量计费](#usage-based-billing)
    - [订阅税费](#subscription-taxes)
    - [订阅锚定日期](#subscription-anchor-date)
    - [取消订阅](#cancelling-subscriptions)
    - [恢复订阅](#resuming-subscriptions)
- [订阅试用](#subscription-trials)
    - [预先提供支付方式](#with-payment-method-up-front)
    - [不预先提供支付方式](#without-payment-method-up-front)
    - [延长试用期](#extending-trials)
- [处理 Stripe Webhook](#handling-stripe-webhooks)
    - [定义 Webhook 事件处理器](#defining-webhook-event-handlers)
    - [验证 Webhook 签名](#verifying-webhook-signatures)
- [单次扣款](#single-charges)
    - [简单扣款](#simple-charge)
    - [带发票的扣款](#charge-with-invoice)
    - [创建支付意向](#creating-payment-intents)
    - [退款](#refunding-charges)
- [发票](#invoices)
    - [检索发票](#retrieving-invoices)
    - [即将开具的发票](#upcoming-invoices)
    - [预览订阅发票](#previewing-subscription-invoices)
    - [生成发票 PDF](#generating-invoice-pdfs)
- [Checkout 结账](#checkout)
    - [商品结账](#product-checkouts)
    - [单次扣款结账](#single-charge-checkouts)
    - [订阅结账](#subscription-checkouts)
    - [收集税号](#collecting-tax-ids)
    - [访客结账](#guest-checkouts)
- [处理失败的付款](#handling-failed-payments)
    - [确认付款](#confirming-payments)
- [强客户认证（SCA）](#strong-customer-authentication)
    - [需要额外确认的付款](#payments-requiring-additional-confirmation)
    - [非会话付款通知](#off-session-payment-notifications)
- [Stripe SDK](#stripe-sdk)
- [测试](#testing)

<a id="introduction" name="introduction"></a>
## 简介

[Laravel Cashier Stripe](https://github.com/laravel/cashier-stripe) 为 [Stripe](https://stripe.com) 的订阅计费服务提供了富有表现力且流畅的接口。它处理了几乎所有你望而生畏的订阅计费样板代码。除了基础的订阅管理之外，Cashier 还可以处理优惠券、切换订阅、订阅「数量」、取消宽限期，甚至还能生成发票 PDF。

<a id="upgrading-cashier" name="upgrading-cashier"></a>
## 升级 Cashier

在升级到新版本的 Cashier 时，务必仔细阅读[升级指南](https://github.com/laravel/cashier-stripe/blob/16.x/UPGRADE.md)。

> [!WARNING]
> Cashier 使用由你当前安装的 `stripe/stripe-php` SDK 版本所固定的 Stripe API 版本。例如，`stripe/stripe-php` 21.x 使用的是 Stripe API 版本 `2026-08-26.dahlia`。由于 Stripe SDK 的新主版本通常会对应一个新的 Stripe API 版本，因此在将 `stripe/stripe-php` 升级到新的主版本之前，你应该查阅 [Stripe 的 API 变更日志](https://docs.stripe.com/changelog)。

<a id="installation" name="installation"></a>
## 安装

首先，使用 Composer 包管理器安装适用于 Stripe 的 Cashier 扩展包：

```shell
composer require laravel/cashier
```

安装该扩展包后，使用 `vendor:publish` Artisan 命令发布 Cashier 的数据库迁移：

```shell
php artisan vendor:publish --tag="cashier-migrations"
```

然后，执行数据库迁移：

```shell
php artisan migrate
```

Cashier 的数据库迁移会向你的 `users` 表添加几个列。它们还会创建一个新的 `subscriptions` 表来保存你所有客户的订阅，以及一个用于包含多个价格的订阅的 `subscription_items` 表。

如果你愿意，也可以使用 `vendor:publish` Artisan 命令发布 Cashier 的配置文件：

```shell
php artisan vendor:publish --tag="cashier-config"
```

最后，为确保 Cashier 能够正确处理所有 Stripe 事件，请记得[配置 Cashier 的 Webhook 处理](#handling-stripe-webhooks)。

> [!WARNING]
> Stripe 建议任何用于存储 Stripe 标识符的列都应区分大小写。因此，在使用 MySQL 时，你应该确保 `stripe_id` 列的排序规则（collation）设置为 `utf8_bin`。有关此方面的更多信息，请参阅 [Stripe 文档](https://stripe.com/docs/upgrades#what-changes-does-stripe-consider-to-be-backwards-compatible)。

<a id="configuration" name="configuration"></a>
## 配置

<a id="billable-model" name="billable-model"></a>
### 可计费模型

在使用 Cashier 之前，将 `Billable` Trait 添加到你的可计费模型定义中。通常，这会是 `App\Models\User` 模型。该 Trait 提供了各种方法，使你可以执行常见的计费任务，例如创建订阅、应用优惠券以及更新支付方式信息：

```php
use Laravel\Cashier\Billable;

class User extends Authenticatable
{
    use Billable;
}
```

Cashier 默认你的可计费模型是 Laravel 自带的 `App\Models\User` 类。如果你想更改此设置，可以通过 `useCustomerModel` 方法指定一个不同的模型。该方法通常应在 `AppServiceProvider` 类的 `boot` 方法中调用：

```php
use App\Models\Cashier\User;
use Laravel\Cashier\Cashier;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Cashier::useCustomerModel(User::class);
}
```

> [!WARNING]
> 如果你使用的是 Laravel 提供的 `App\Models\User` 之外的模型，你需要发布并修改所提供的 [Cashier 数据库迁移](#installation)，以匹配你替代模型的表名。

<a id="api-keys" name="api-keys"></a>
### API 密钥

接下来，你应该在应用的 `.env` 文件中配置你的 Stripe API 密钥。你可以从 Stripe 控制面板中获取你的 Stripe API 密钥：

```ini
STRIPE_KEY=your-stripe-key
STRIPE_SECRET=your-stripe-secret
STRIPE_WEBHOOK_SECRET=your-stripe-webhook-secret
```

> [!WARNING]
> 你应该确保在应用的 `.env` 文件中定义了 `STRIPE_WEBHOOK_SECRET` 环境变量，因为该变量用于确保传入的 Webhook 确实来自 Stripe。

<a id="currency-configuration" name="currency-configuration"></a>
### 货币配置

Cashier 的默认货币是美元（USD）。你可以通过在应用的 `.env` 文件中设置 `CASHIER_CURRENCY` 环境变量来更改默认货币：

```ini
CASHIER_CURRENCY=eur
```

除了配置 Cashier 的货币之外，你还可以指定在发票上显示金额时用于格式化货币数值的区域设置（locale）。在内部，Cashier 利用 [PHP 的 `NumberFormatter` 类](https://www.php.net/manual/en/class.numberformatter.php)来设置货币区域设置：

```ini
CASHIER_CURRENCY_LOCALE=nl_BE
```

> [!WARNING]
> 若要使用 `en` 以外的区域设置，请确保你的服务器上已安装并配置了 `ext-intl` PHP 扩展。

<a id="tax-configuration" name="tax-configuration"></a>
### 税费配置

借助 [Stripe Tax](https://stripe.com/tax)，可以自动为 Stripe 生成的所有发票计算税费。你可以通过在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中调用 `calculateTaxes` 方法来启用自动税费计算：

```php
use Laravel\Cashier\Cashier;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Cashier::calculateTaxes();
}
```

启用税费计算后，生成的任何新订阅和任何一次性发票都将获得自动税费计算。

要使此功能正常工作，你的客户账单详细信息（例如客户姓名、地址和税号）需要同步到 Stripe。你可以使用 Cashier 提供的[客户数据同步](#syncing-customer-data-with-stripe)和[税号](#tax-ids)方法来实现这一点。

<a id="logging" name="logging"></a>
### 日志

Cashier 允许你指定在记录致命 Stripe 错误时使用的日志通道。你可以通过在应用的 `.env` 文件中定义 `CASHIER_LOGGER` 环境变量来指定日志通道：

```ini
CASHIER_LOGGER=stack
```

调用 Stripe API 所产生的异常将通过你应用的默认日志通道进行记录。

<a id="using-custom-models" name="using-custom-models"></a>
### 使用自定义模型

你可以自由扩展 Cashier 内部使用的模型，只需定义自己的模型并继承对应的 Cashier 模型即可：

```php
use Laravel\Cashier\Subscription as CashierSubscription;

class Subscription extends CashierSubscription
{
    // ...
}
```

定义好模型后，你可以通过 `Laravel\Cashier\Cashier` 类指示 Cashier 使用你的自定义模型。通常，你应该在应用的 `App\Providers\AppServiceProvider` 类的 `boot` 方法中将自定义模型告知 Cashier：

```php
use App\Models\Cashier\Subscription;
use App\Models\Cashier\SubscriptionItem;

/**
 * Bootstrap any application services.
 */
public function boot(): void
{
    Cashier::useSubscriptionModel(Subscription::class);
    Cashier::useSubscriptionItemModel(SubscriptionItem::class);
}
```

<a id="quickstart" name="quickstart"></a>
## 快速入门

<a id="quickstart-selling-products" name="quickstart-selling-products"></a>
### 销售商品

> [!NOTE]
> 在使用 Stripe Checkout 之前，你应该先在 Stripe 仪表板中定义具有固定价格的商品（Products）。此外，你还应该[配置 Cashier 的 Webhook 处理](#handling-stripe-webhooks)。

在你的应用中提供商品和订阅计费功能可能会让人望而生畏。然而，借助 Cashier 和 [Stripe Checkout](https://stripe.com/payments/checkout)，你可以轻松构建现代化、健壮的支付集成。

为了向购买非周期性、单次扣款商品的客户收费，我们将利用 Cashier 将客户引导至 Stripe Checkout，客户将在那里提供其支付详细信息并确认购买。通过 Checkout 完成付款后，客户将被重定向到你在应用中指定的成功 URL：

```php
use Illuminate\Http\Request;

Route::get('/checkout', function (Request $request) {
    $stripePriceId = 'price_deluxe_album';

    $quantity = 1;

    return $request->user()->checkout([$stripePriceId => $quantity], [
        'success_url' => route('checkout-success'),
        'cancel_url' => route('checkout-cancel'),
    ]);
})->name('checkout');

Route::view('/checkout/success', 'checkout.success')->name('checkout-success');
Route::view('/checkout/cancel', 'checkout.cancel')->name('checkout-cancel');
```

如上例所示，我们将利用 Cashier 提供的 `checkout` 方法，针对给定的「价格标识符」将客户重定向到 Stripe Checkout。在使用 Stripe 时，「价格（prices）」指的是[为特定商品定义的价格](https://stripe.com/docs/products-prices/how-products-and-prices-work)。

如有必要，`checkout` 方法会自动在 Stripe 中创建一名客户，并将该 Stripe 客户记录关联到你应用数据库中的对应用户。完成结账会话后，客户将被重定向到专用的成功或取消页面，你可以在该页面向客户显示提示信息。

<a id="providing-meta-data-to-stripe-checkout" name="providing-meta-data-to-stripe-checkout"></a>
#### 向 Stripe Checkout 提供元数据

在销售商品时，通常会通过你自己的应用所定义的 `Cart` 和 `Order` 模型来跟踪已完成的订单和已购买的商品。当将客户重定向到 Stripe Checkout 完成购买时，你可能需要提供一个现有的订单标识符，以便在客户被重定向回你的应用时，能够将已完成的购买与对应的订单关联起来。

为此，你可以向 `checkout` 方法提供一个 `metadata` 数组。假设当用户开始结账流程时，我们的应用中会创建一个待处理的 `Order`。请记住，此示例中的 `Cart` 和 `Order` 模型仅作演示之用，并非由 Cashier 提供。你可以根据自己应用的需求自由实现这些概念：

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

    return $request->user()->checkout($order->price_ids, [
        'success_url' => route('checkout-success').'?session_id={CHECKOUT_SESSION_ID}',
        'cancel_url' => route('checkout-cancel'),
        'metadata' => ['order_id' => $order->id],
    ]);
})->name('checkout');
```

如上例所示，当用户开始结账流程时，我们会将购物车/订单关联的所有 Stripe 价格标识符提供给 `checkout` 方法。当然，当客户将这些商品添加到「购物车」或订单中时，你的应用需要负责将它们关联起来。我们还通过 `metadata` 数组向 Stripe Checkout 会话提供了订单 ID。最后，我们将 `CHECKOUT_SESSION_ID` 模板变量添加到了 Checkout 成功路由中。当 Stripe 将客户重定向回你的应用时，此模板变量将自动填充为 Checkout 会话 ID。

接下来，让我们构建 Checkout 成功路由。这是用户在通过 Stripe Checkout 完成购买后将被重定向到的路由。在该路由中，我们可以检索 Stripe Checkout 会话 ID 以及关联的 Stripe Checkout 实例，从而访问我们提供的元数据并相应地更新客户订单：

```php
use App\Models\Order;
use Illuminate\Http\Request;
use Laravel\Cashier\Cashier;

Route::get('/checkout/success', function (Request $request) {
    $sessionId = $request->get('session_id');

    if ($sessionId === null) {
        return;
    }

    $session = Cashier::stripe()->checkout->sessions->retrieve($sessionId);

    if ($session->payment_status !== 'paid') {
        return;
    }

    $orderId = $session['metadata']['order_id'] ?? null;

    $order = Order::findOrFail($orderId);

    $order->update(['status' => 'completed']);

    return view('checkout-success', ['order' => $order]);
})->name('checkout-success');
```

有关 [Checkout 会话对象所包含数据](https://stripe.com/docs/api/checkout/sessions/object)的更多信息，请参阅 Stripe 文档。
<a id="quickstart-selling-subscriptions" name="quickstart-selling-subscriptions"></a>
### 销售订阅

> [!NOTE]
> 在使用 Stripe Checkout 之前，你应该在 Stripe 控制台中定义具有固定价格的 Product（产品）。此外，你还应当[配置 Cashier 的 Webhook 处理](#handling-stripe-webhooks)。

通过应用提供商品和订阅计费功能可能会让人望而生畏。不过，借助 Cashier 和 [Stripe Checkout](https://stripe.com/payments/checkout)，你可以轻松构建现代且稳健的支付集成。

为了了解如何使用 Cashier 和 Stripe Checkout 销售订阅，我们来考虑一个简单场景：某订阅服务包含基础版按月方案（`price_basic_monthly`）和按年方案（`price_basic_yearly`）。这两个价格可以在 Stripe 控制台中归组到一个“Basic”产品（`pro_basic`）下。此外，我们的订阅服务还可以提供一个专家版方案 `pro_expert`。

首先，让我们了解客户如何订阅我们的服务。当然，你可以想象客户可能会在应用的价格页面上点击基础版方案的“订阅”按钮。该按钮或链接应将用户引导至一个 Laravel 路由，由该路由为客户所选方案创建 Stripe Checkout 会话：

```php
use Illuminate\Http\Request;

Route::get('/subscription-checkout', function (Request $request) {
    return $request->user()
        ->newSubscription('default', 'price_basic_monthly')
        ->trialDays(5)
        ->allowPromotionCodes()
        ->checkout([
            'success_url' => route('your-success-route'),
            'cancel_url' => route('your-cancel-route'),
        ]);
});
```

如上例所示，我们会将客户重定向到 Stripe Checkout 会话，使其能够订阅我们的基础版方案。在结账成功或取消后，客户将被重定向回我们提供给 `checkout` 方法的 URL。为了获知订阅何时真正开始（因为某些支付方式需要几秒钟的处理时间），我们还需要[配置 Cashier 的 Webhook 处理](#handling-stripe-webhooks)。

现在客户可以发起订阅了，我们需要限制应用的某些部分，使只有已订阅用户才能访问。当然，我们随时可以通过 Cashier 的 `Billable` Trait 提供的 `subscribed` 方法来判断用户当前的订阅状态：

```blade
@if ($user->subscribed())
    <p>You are subscribed.</p>
@endif
```

我们甚至可以轻松判断用户是否订阅了特定的产品或价格：

```blade
@if ($user->subscribedToProduct('pro_basic'))
    <p>You are subscribed to our Basic product.</p>
@endif

@if ($user->subscribedToPrice('price_basic_monthly'))
    <p>You are subscribed to our monthly Basic plan.</p>
@endif
```

<a id="quickstart-building-a-subscribed-middleware" name="quickstart-building-a-subscribed-middleware"></a>
#### 构建订阅检查中间件

为了方便起见，你可能需要创建一个[中间件](/php/docs/13.x/middleware)，用于判断传入的请求是否来自已订阅用户。定义该中间件后，你可以轻松将其分配给路由，以阻止未订阅的用户访问该路由：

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
            return redirect('/billing');
        }

        return $next($request);
    }
}
```

定义好中间件后，你可以将其分配给路由：

```php
use App\Http\Middleware\Subscribed;

Route::get('/dashboard', function () {
    // ...
})->middleware([Subscribed::class]);
```

<a id="quickstart-allowing-customers-to-manage-their-billing-plan" name="quickstart-allowing-customers-to-manage-their-billing-plan"></a>
#### 允许客户管理其计费方案

当然，客户可能希望将订阅方案更改为其他产品或“档位”。实现这一需求最简单的方式是将客户引导至 Stripe 的[客户计费门户（Customer Billing Portal）](https://stripe.com/docs/no-code/customer-portal)，该门户提供了一个托管的用户界面，允许客户下载发票、更新支付方式以及更改订阅方案。

首先，在应用中定义一个链接或按钮，将用户引导至一个 Laravel 路由，我们将使用该路由来发起计费门户会话：

```blade
<a href="{{ route('billing') }}">
    Billing
</a>
```

接下来，让我们定义用于发起 Stripe 客户计费门户会话并将用户重定向至该门户的路由。`redirectToBillingPortal` 方法接受用户在退出门户时应返回的 URL：

```php
use Illuminate\Http\Request;

Route::get('/billing', function (Request $request) {
    return $request->user()->redirectToBillingPortal(route('dashboard'));
})->middleware(['auth'])->name('billing');
```

> [!NOTE]
> 只要你配置了 Cashier 的 Webhook 处理，Cashier 就会通过检查来自 Stripe 的传入 Webhook，自动保持应用中 Cashier 相关数据库表的同步。因此，例如当用户通过 Stripe 的客户计费门户取消订阅时，Cashier 将收到相应的 Webhook，并在应用的数据库中将该订阅标记为“已取消（canceled）”。

<a id="customers" name="customers"></a>
## 客户

<a id="retrieving-customers" name="retrieving-customers"></a>
### 获取客户

你可以使用 `Cashier::findBillable` 方法通过 Stripe ID 获取客户。该方法将返回可计费模型（billable model）的实例：

```php
use Laravel\Cashier\Cashier;

$user = Cashier::findBillable($stripeId);
```

<a id="creating-customers" name="creating-customers"></a>
### 创建客户

有时，你可能希望在不发起订阅的情况下创建一个 Stripe 客户。你可以使用 `createAsStripeCustomer` 方法来实现：

```php
$stripeCustomer = $user->createAsStripeCustomer();
```

在 Stripe 中创建客户后，你可以在之后的日期再发起订阅。你可以提供一个可选的 `$options` 数组，用于传入任何受 [Stripe API 支持的额外客户创建参数](https://stripe.com/docs/api/customers/create)：

```php
$stripeCustomer = $user->createAsStripeCustomer($options);
```

如果你想返回可计费模型对应的 Stripe 客户对象，可以使用 `asStripeCustomer` 方法：

```php
$stripeCustomer = $user->asStripeCustomer();
```

如果你想获取给定可计费模型的 Stripe 客户对象，但不确定该可计费模型是否已经是 Stripe 中的客户，可以使用 `createOrGetStripeCustomer` 方法。如果 Stripe 中尚不存在该客户，此方法将创建一个新客户：

```php
$stripeCustomer = $user->createOrGetStripeCustomer();
```

<a id="updating-customers" name="updating-customers"></a>
### 更新客户

有时，你可能希望直接向 Stripe 客户更新额外信息。你可以使用 `updateStripeCustomer` 方法来实现。该方法接受一个受 [Stripe API 支持的客户更新选项](https://stripe.com/docs/api/customers/update)数组：

```php
$stripeCustomer = $user->updateStripeCustomer($options);
```

<a id="balances" name="balances"></a>
### 余额

Stripe 允许你对客户的“余额”进行贷记（增加）或借记（扣除）。随后，该余额将在新发票中进行抵扣或扣除。要查看客户的总余额，可以使用可计费模型上提供的 `balance` 方法。`balance` 方法将返回以客户币种格式化的余额字符串表示：

```php
$balance = $user->balance();
```

要向客户余额贷记金额，可以向 `creditBalance` 方法传入一个数值。如果需要，你还可以提供一条描述：

```php
$user->creditBalance(500, 'Premium customer top-up.');
```

向 `debitBalance` 方法传入数值将从客户余额中借记扣除金额：

```php
$user->debitBalance(300, 'Bad usage penalty.');
```

`applyBalance` 方法将为客户创建新的客户余额交易记录。你可以使用 `balanceTransactions` 方法获取这些交易记录，这在为客户提供贷记与借记明细日志以供查阅时非常有用：

```php
// Retrieve all transactions...
$transactions = $user->balanceTransactions();

foreach ($transactions as $transaction) {
    // Transaction amount...
    $amount = $transaction->amount(); // $2.31

    // Retrieve the related invoice when available...
    $invoice = $transaction->invoice();
}
```

<a id="tax-ids" name="tax-ids"></a>
### 税号（Tax ID）

Cashier 提供了一种简便的方式来管理客户的税号。例如，可以使用 `taxIds` 方法以集合的形式获取分配给客户的所有[税号（Tax ID）](https://stripe.com/docs/api/customer_tax_ids/object)：

```php
$taxIds = $user->taxIds();
```

你也可以通过标识符获取客户的特定税号：

```php
$taxId = $user->findTaxId('txi_belgium');
```

你可以通过向 `createTaxId` 方法传入有效的[类型](https://stripe.com/docs/api/customer_tax_ids/object#tax_id_object-type)和税号值来创建新的税号：

```php
$taxId = $user->createTaxId('eu_vat', 'BE0123456789');
```

`createTaxId` 方法会立即将增值税号（VAT ID）添加到客户账户中。[增值税号的验证同样由 Stripe 完成](https://stripe.com/docs/invoicing/customer/tax-ids#validation)；不过，这是一个异步过程。你可以通过订阅 `customer.tax_id.updated` Webhook 事件并检查[增值税号的 `verification` 参数](https://stripe.com/docs/api/customer_tax_ids/object#tax_id_object-verification)来接收验证更新通知。有关处理 Webhook 的更多信息，请参阅[定义 Webhook 处理器的文档](#handling-stripe-webhooks)。

你可以使用 `deleteTaxId` 方法删除税号：

```php
$user->deleteTaxId('txi_belgium');
```

<a id="syncing-customer-data-with-stripe" name="syncing-customer-data-with-stripe"></a>
### 将客户数据同步到 Stripe

通常，当应用的用户更新其姓名、电子邮件地址或同样存储在 Stripe 中的其他信息时，你应当将更新通知给 Stripe。这样，Stripe 保存的信息副本就会与你的应用保持同步。

为了实现自动化，你可以在可计费模型上定义一个响应模型 `updated` 事件的事件监听器。然后，在事件监听器中调用模型上的 `syncStripeCustomerDetails` 方法：

```php
use App\Models\User;
use function Illuminate\Events\queueable;

/**
 * The "booted" method of the model.
 */
protected static function booted(): void
{
    static::updated(queueable(function (User $customer) {
        if ($customer->hasStripeId()) {
            $customer->syncStripeCustomerDetails();
        }
    }));
}
```

现在，每当你的客户模型被更新时，其信息都会同步到 Stripe。为方便起见，Cashier 会在首次创建客户时自动将客户信息同步到 Stripe。

你可以通过重写 Cashier 提供的多个方法，自定义用于将客户信息同步到 Stripe 的字段。例如，你可以重写 `stripeName` 方法，以自定义在 Cashier 将客户信息同步到 Stripe 时应被视为客户“姓名”的属性：

```php
/**
 * Get the customer name that should be synced to Stripe.
 */
public function stripeName(): string|null
{
    return $this->company_name;
}
```

同样，你也可以重写 `stripeEmail`、`stripePhone`（最多 20 个字符）、`stripeAddress` 和 `stripePreferredLocales` 方法。在[更新 Stripe 客户对象](https://stripe.com/docs/api/customers/update)时，这些方法会将信息同步到对应的客户参数。如果你希望完全掌控客户信息的同步过程，可以重写 `syncStripeCustomerDetails` 方法。

<a id="billing-portal" name="billing-portal"></a>
### 计费门户

Stripe 提供了[一种简便的方式来设置计费门户](https://stripe.com/docs/billing/subscriptions/customer-portal)，以便客户可以管理其订阅、支付方式并查看账单历史。你可以在控制器或路由中调用可计费模型上的 `redirectToBillingPortal` 方法，将用户重定向到计费门户：

```php
use Illuminate\Http\Request;

Route::get('/billing-portal', function (Request $request) {
    return $request->user()->redirectToBillingPortal();
});
```

默认情况下，当用户完成订阅管理后，可以通过 Stripe 计费门户中的链接返回到应用的 `home` 路由。你可以通过将 URL 作为参数传递给 `redirectToBillingPortal` 方法，来指定用户应返回的自定义 URL：

```php
use Illuminate\Http\Request;

Route::get('/billing-portal', function (Request $request) {
    return $request->user()->redirectToBillingPortal(route('billing'));
});
```

如果你想生成计费门户的 URL 而不生成 HTTP 重定向响应，可以调用 `billingPortalUrl` 方法：

```php
$url = $request->user()->billingPortalUrl(route('billing'));
```

<a id="payment-methods" name="payment-methods"></a>
## 支付方式

<a id="storing-payment-methods" name="storing-payment-methods"></a>
### 存储支付方式

为了通过 Stripe 创建订阅或执行“一次性”扣费，你的应用需要安全地向客户收集支付详情。具体采用的方法取决于你是计划存储该支付方式以用于未来的订阅，还是立即处理单次扣费，下面我们将分别介绍这两种情况。

可以使用 Stripe 的 [Payment Element](https://stripe.com/docs/payments/payment-element) 来支持多种支付方式，例如银行卡、Apple Pay、Google Pay 和 iDEAL。

<a id="payment-element-for-subscriptions" name="payment-element-for-subscriptions"></a>
#### 用于订阅的 Payment Element

首先，创建一个 Setup Intent 并将其传递给你的视图：

```php
return view('subscribe', [
    'intent' => $user->createSetupIntent()
]);
```

使用 Setup Intent 的 `client_secret` 挂载 Payment Element：

```html
<div id="payment-element"></div>
<button id="submit">Subscribe</button>

<script src="https://js.stripe.com/v3/"></script>
<script>
    const stripe = Stripe('stripe-public-key');

    const elements = stripe.elements({
        clientSecret: '{{ $intent->client_secret }}'
    });

    const paymentElement = elements.create('payment');

    paymentElement.mount('#payment-element');

    document.getElementById('submit').addEventListener('click', async () => {
        const { error } = await stripe.confirmSetup({
            elements,
            confirmParams: {
                return_url: '{{ route("subscription.complete") }}',
            },
        });

        if (error) {
            // Display "error.message" to the user...
        }
    });
</script>
```

在 Stripe 重定向到你的 `return_url` 后，`setup_intent` ID 将作为查询字符串参数提供。你可以使用该值获取支付方式并创建订阅：

```php
use Illuminate\Http\Request;

Route::get('/subscription/complete', function (Request $request) {
    $setupIntent = $request->user()->findSetupIntent(
        $request->setup_intent
    );

    $paymentMethod = $setupIntent->payment_method;

    $request->user()
        ->newSubscription('default', 'price_xxx')
        ->create($paymentMethod);

    return redirect('/dashboard');
})->name('subscription.complete');
```

如果你使用 Payment Element 是为了更新客户的默认支付方式而非创建订阅，可以将支付方式标识符传递给 [`updateDefaultPaymentMethod`](#updating-the-default-payment-method) 方法。

<a id="payment-element-for-single-charges" name="payment-element-for-single-charges"></a>
#### 用于单次扣费的 Payment Element

对于一次性支付，可以使用 Cashier 的 `pay` 方法创建 Payment Intent。通常，你应当将 Payment Intent ID 存储在应用对应的订单上，以便在 Stripe 将客户重定向回应用后能够检索到该订单。以下示例假设你的应用拥有一个包含 `user_id`、`amount`、`status` 和 `stripe_payment_intent_id` 字段的 `Order` 模型：

```php
use App\Models\Order;
use Illuminate\Http\Request;

Route::post('/pay', function (Request $request) {
    $amount = 1000;

    $payment = $request->user()->pay($amount);

    $order = Order::create([
        'user_id' => $request->user()->id,
        'amount' => $amount,
        'status' => 'pending',
        'stripe_payment_intent_id' => $payment->id,
    ]);

    return view('checkout', [
        'clientSecret' => $payment->client_secret,
        'order' => $order,
    ]);
});
```

然后，挂载 Payment Element 并确认支付：

```html
<div id="payment-element"></div>
<button id="submit">Pay Now</button>

<script src="https://js.stripe.com/v3/"></script>
<script>
    const stripe = Stripe('stripe-public-key');

    const elements = stripe.elements({
        clientSecret: '{{ $clientSecret }}'
    });

    const paymentElement = elements.create('payment');

    paymentElement.mount('#payment-element');

    document.getElementById('submit').addEventListener('click', async () => {
        const { error } = await stripe.confirmPayment({
            elements,
            confirmParams: {
                return_url: '{{ route("payment.complete") }}',
            },
        });

        if (error) {
            // Display "error.message" to the user...
        }
    });
</script>
```

重定向之后，你可以使用 `payment_intent` 查询字符串参数获取对应的订单和 Payment Intent。在履约订单之前，你应当验证该订单属于已认证的客户，并且该 Payment Intent 属于已认证的客户且已成功支付：

```php
use App\Models\Order;
use Illuminate\Http\Request;

Route::get('/payment/complete', function (Request $request) {
    $order = Order::where('user_id', $request->user()->id)
        ->where('stripe_payment_intent_id', $request->payment_intent)
        ->firstOrFail();

    $paymentIntent = $request->user()
        ->stripe()
        ->paymentIntents
        ->retrieve($request->payment_intent);

    if ($paymentIntent->customer === $request->user()->stripe_id &&
        $paymentIntent->status === 'succeeded') {
        $order->update(['status' => 'paid']);

        // Fulfill the order...
    }

    return redirect('/dashboard');
})->name('payment.complete');
```

<a id="retrieving-payment-methods" name="retrieving-payment-methods"></a>
### 获取支付方式

可计费模型实例上的 `paymentMethods` 方法会返回一个 `Laravel\Cashier\PaymentMethod` 实例集合：

```php
$paymentMethods = $user->paymentMethods();
```

默认情况下，该方法会返回所有类型的支付方式。要获取特定类型的支付方式，可以将 `type` 作为参数传递给该方法：

```php
$paymentMethods = $user->paymentMethods('sepa_debit');
```

要获取客户的默认支付方式，可以使用 `defaultPaymentMethod` 方法：

```php
$paymentMethod = $user->defaultPaymentMethod();
```

你可以使用 `findPaymentMethod` 方法获取已关联到可计费模型的特定支付方式：

```php
$paymentMethod = $user->findPaymentMethod($paymentMethodId);
```

<a id="payment-method-presence" name="payment-method-presence"></a>
### 检查支付方式是否存在

要判断可计费模型的账户是否已关联默认支付方式，可以调用 `hasDefaultPaymentMethod` 方法：

```php
if ($user->hasDefaultPaymentMethod()) {
    // ...
}
```

你可以使用 `hasPaymentMethod` 方法判断可计费模型的账户是否至少关联了一种支付方式：

```php
if ($user->hasPaymentMethod()) {
    // ...
}
```

该方法会判断可计费模型是否拥有任何支付方式。要判断该模型是否存在特定类型的支付方式，可以将 `type` 作为参数传递给该方法：

```php
if ($user->hasPaymentMethod('sepa_debit')) {
    // ...
}
```

<a id="updating-the-default-payment-method" name="updating-the-default-payment-method"></a>
### 更新默认支付方式

可以使用 `updateDefaultPaymentMethod` 方法更新客户的默认支付方式信息。该方法接受一个 Stripe 支付方式标识符，并将新的支付方式指定为默认的计费支付方式：

```php
$user->updateDefaultPaymentMethod($paymentMethod);
```

要将你的默认支付方式信息与 Stripe 中客户的默认支付方式信息同步，可以使用 `updateDefaultPaymentMethodFromStripe` 方法：

```php
$user->updateDefaultPaymentMethodFromStripe();
```

> [!WARNING]
> 客户的默认支付方式只能用于开具发票和创建新订阅。由于 Stripe 的限制，它不能用于单次扣费。
<a id="adding-payment-methods" name="adding-payment-methods"></a>
### 添加支付方式

要添加新的支付方式，可以在可计费模型上调用 `addPaymentMethod` 方法，并传入支付方式标识符：

```php
$user->addPaymentMethod($paymentMethod);
```

> [!NOTE]
> 要了解如何获取支付方式标识符，请查阅[支付方式存储文档](#storing-payment-methods)。

<a id="deleting-payment-methods" name="deleting-payment-methods"></a>
### 删除支付方式

要删除支付方式，可以在要删除的 `Laravel\Cashier\PaymentMethod` 实例上调用 `delete` 方法：

```php
$paymentMethod->delete();
```

`deletePaymentMethod` 方法会从可计费模型中删除指定的支付方式：

```php
$user->deletePaymentMethod('pm_visa');
```

`deletePaymentMethods` 方法会删除可计费模型的所有支付方式信息：

```php
$user->deletePaymentMethods();
```

默认情况下，该方法会删除所有类型的支付方式。要删除特定类型的支付方式，可以将 `type` 作为参数传递给该方法：

```php
$user->deletePaymentMethods('sepa_debit');
```

> [!WARNING]
> 如果用户有有效订阅，你的应用程序不应允许其删除默认支付方式。

<a id="subscriptions" name="subscriptions"></a>
## 订阅

订阅提供了一种为客户设置周期性付款的方式。由 Cashier 管理的 Stripe 订阅支持多订阅价格、订阅数量、试用期等功能。

<a id="creating-subscriptions" name="creating-subscriptions"></a>
### 创建订阅

要创建订阅，首先获取可计费模型的实例，这通常是 `App\Models\User` 的实例。获取模型实例后，可以使用 `newSubscription` 方法来创建该模型的订阅：

```php
use Illuminate\Http\Request;

Route::post('/user/subscribe', function (Request $request) {
    $request->user()->newSubscription(
        'default', 'price_monthly'
    )->create($request->paymentMethodId);

    // ...
});
```

传递给 `newSubscription` 方法的第一个参数应为订阅的内部类型。如果你的应用程序只提供单一订阅，可以将其命名为 `default` 或 `primary`。此订阅类型仅供应用程序内部使用，不应展示给用户。此外，它不应包含空格，并且在创建订阅后切勿更改。第二个参数是用户订阅的具体价格，该值应对应 Stripe 中的价格标识符。

`create` 方法接受 [Stripe 支付方式标识符](#storing-payment-methods) 或 Stripe `PaymentMethod` 对象，它会启动订阅，并使用可计费模型的 Stripe 客户 ID 及其他相关计费信息更新数据库。

> [!WARNING]
> 将支付方式标识符直接传递给 `create` 订阅方法时，也会自动将其添加到用户已存储的支付方式中。

<a id="collecting-recurring-payments-via-invoice-emails" name="collecting-recurring-payments-via-invoice-emails"></a>
#### 通过账单邮件收取周期性付款

除了自动收取客户的周期性付款外，你还可以指示 Stripe 在每次周期性付款到期时向客户发送账单邮件。客户收到邮件后可以手动支付账单。通过账单收取周期性付款时，客户无需预先提供支付方式：

```php
$user->newSubscription('default', 'price_monthly')->createAndSendInvoice();
```

在订阅被取消前，客户支付账单的期限由 `days_until_due` 选项决定。默认情况下为 30 天；不过，你也可以根据需要为该选项指定具体数值：

```php
$user->newSubscription('default', 'price_monthly')->createAndSendInvoice([], [
    'days_until_due' => 30
]);
```

<a id="subscription-quantities" name="subscription-quantities"></a>
#### 订阅数量

如果你想在创建订阅时为价格设置特定的[数量](https://stripe.com/docs/billing/subscriptions/quantities)，应在创建订阅之前在订阅构造器上调用 `quantity` 方法：

```php
$user->newSubscription('default', 'price_monthly')
    ->quantity(5)
    ->create($paymentMethod);
```

<a id="additional-details" name="additional-details"></a>
#### 额外详细信息

如果你想指定 Stripe 支持的额外[客户](https://stripe.com/docs/api/customers/create)或[订阅](https://stripe.com/docs/api/subscriptions/create)选项，可以将它们作为第二个和第三个参数传递给 `create` 方法：

```php
$user->newSubscription('default', 'price_monthly')->create($paymentMethod, [
    'email' => $email,
], [
    'metadata' => ['note' => 'Some extra information.'],
]);
```

<a id="coupons" name="coupons"></a>
#### 优惠券

如果你想在创建订阅时应用优惠券，可以使用 `withCoupon` 方法：

```php
$user->newSubscription('default', 'price_monthly')
    ->withCoupon('code')
    ->create($paymentMethod);
```

或者，如果你想应用 [Stripe 促销码](https://stripe.com/docs/billing/subscriptions/discounts/codes)，可以使用 `withPromotionCode` 方法：

```php
$user->newSubscription('default', 'price_monthly')
    ->withPromotionCode('promo_code_id')
    ->create($paymentMethod);
```

给定的促销码 ID 应该是分配给该促销码的 Stripe API ID，而不是面向客户的促销码。如果需要根据面向客户的促销码查找对应的促销码 ID，可以使用 `findPromotionCode` 方法：

```php
// Find a promotion code ID by its customer facing code...
$promotionCode = $user->findPromotionCode('SUMMERSALE');

// Find an active promotion code ID by its customer facing code...
$promotionCode = $user->findActivePromotionCode('SUMMERSALE');
```

在上面的示例中，返回的 `$promotionCode` 对象是 `Laravel\Cashier\PromotionCode` 的实例。该类装饰了底层的 `Stripe\PromotionCode` 对象。你可以通过调用 `coupon` 方法来获取与该促销码关联的优惠券：

```php
$coupon = $user->findPromotionCode('SUMMERSALE')->coupon();
```

通过优惠券实例，你可以确定折扣金额以及该优惠券是固定金额折扣还是百分比折扣：

```php
if ($coupon->isPercentage()) {
    return $coupon->percentOff().'%'; // 21.5%
} else {
    return $coupon->amountOff(); // $5.99
}
```

你还可以获取当前应用于客户或订阅的折扣：

```php
$discount = $billable->discount();

$discount = $subscription->discount();
```

返回的 `Laravel\Cashier\Discount` 实例装饰了底层的 `Stripe\Discount` 对象实例。你可以通过调用 `coupon` 方法来获取与该折扣关联的优惠券：

```php
$coupon = $subscription->discount()->coupon();
```

如果你想为客户或订阅应用新的优惠券或促销码，可以通过 `applyCoupon` 或 `applyPromotionCode` 方法来实现：

```php
$billable->applyCoupon('coupon_id');
$billable->applyPromotionCode('promotion_code_id');

$subscription->applyCoupon('coupon_id');
$subscription->applyPromotionCode('promotion_code_id');
```

请记住，应使用分配给促销码的 Stripe API ID，而不是面向客户的促销码。同一时间只能为客户或订阅应用一个优惠券或促销码。

有关此主题的更多信息，请参阅 Stripe 关于[优惠券](https://stripe.com/docs/billing/subscriptions/coupons)和[促销码](https://stripe.com/docs/billing/subscriptions/coupons/codes)的文档。

<a id="adding-subscriptions" name="adding-subscriptions"></a>
#### 添加订阅

如果你想为已有默认支付方式的客户添加订阅，可以在订阅构造器上调用 `add` 方法：

```php
use App\Models\User;

$user = User::find(1);

$user->newSubscription('default', 'price_monthly')->add();
```

<a id="creating-subscriptions-from-the-stripe-dashboard" name="creating-subscriptions-from-the-stripe-dashboard"></a>
#### 从 Stripe 控制台创建订阅

你也可以直接从 Stripe 控制台创建订阅。这样做时，Cashier 会同步新添加的订阅，并将其类型分配为 `default`。要自定义分配给从控制台创建的订阅的订阅类型，请[定义 Webhook 事件处理器](#defining-webhook-event-handlers)。

此外，你只能通过 Stripe 控制台创建一种类型的订阅。如果你的应用程序提供多种不同订阅类型的订阅，则只能通过 Stripe 控制台添加其中一种类型的订阅。

最后，你应始终确保应用程序提供的每种订阅类型只添加一个有效订阅。如果客户有两个 `default` 订阅，即使这两个订阅都会同步到应用程序数据库中，Cashier 也只会使用最新添加的那个订阅。

<a id="checking-subscription-status" name="checking-subscription-status"></a>
### 检查订阅状态

客户订阅你的应用程序后，你可以使用多种便捷方法轻松检查其订阅状态。首先，如果客户拥有有效订阅，即使订阅当前仍处于试用期内，`subscribed` 方法也会返回 `true`。`subscribed` 方法接受订阅类型作为其第一个参数：

```php
if ($user->subscribed('default')) {
    // ...
}
```

`subscribed` 方法也非常适合用于[路由中间件](/php/docs/13.x/middleware)，使你可以根据用户的订阅状态来过滤对路由和控制器的访问：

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
        if ($request->user() && ! $request->user()->subscribed('default')) {
            // This user is not a paying customer...
            return redirect('/billing');
        }

        return $next($request);
    }
}
```

如果你想判断用户是否仍处于试用期内，可以使用 `onTrial` 方法。此方法可用于确定是否应向用户显示他们仍处于试用期的提示：

```php
if ($user->subscription('default')->onTrial()) {
    // ...
}
```

`subscribedToProduct` 方法可用于根据给定的 Stripe 产品标识符判断用户是否订阅了指定产品。在 Stripe 中，产品是价格的集合。在以下示例中，我们将判断用户的 `default` 订阅是否有效订阅了应用程序的 "premium" 产品。给定的 Stripe 产品标识符应对应 Stripe 控制台中的某个产品标识符：

```php
if ($user->subscribedToProduct('prod_premium', 'default')) {
    // ...
}
```

通过向 `subscribedToProduct` 方法传递一个数组，你可以判断用户的 `default` 订阅是否有效订阅了应用程序的 "basic" 或 "premium" 产品：

```php
if ($user->subscribedToProduct(['prod_basic', 'prod_premium'], 'default')) {
    // ...
}
```

`subscribedToPrice` 方法可用于判断客户的订阅是否对应给定的价格 ID：

```php
if ($user->subscribedToPrice('price_basic_monthly', 'default')) {
    // ...
}
```

`recurring` 方法可用于判断用户当前是否已订阅且已不在试用期内：

```php
if ($user->subscription('default')->recurring()) {
    // ...
}
```

> [!WARNING]
> 如果用户拥有两个相同类型的订阅，`subscription` 方法将始终返回最新的订阅。例如，用户可能拥有两条类型为 `default` 的订阅记录；其中一条可能是已过期的旧订阅，而另一条是当前有效的订阅。`subscription` 方法将始终返回最新的订阅，而旧订阅会保留在数据库中以供历史记录查阅。

<a id="cancelled-subscription-status" name="cancelled-subscription-status"></a>
#### 已取消的订阅状态

要判断用户是否曾是有效订阅者但已取消订阅，可以使用 `canceled` 方法：

```php
if ($user->subscription('default')->canceled()) {
    // ...
}
```

你还可以判断用户是否已取消订阅，但在订阅完全到期前仍处于“宽限期”内。例如，如果用户在 3 月 5 日取消了原定于 3 月 10 日到期的订阅，则在 3 月 10 日之前用户处于“宽限期”内。请注意，在此期间 `subscribed` 方法仍会返回 `true`：

```php
if ($user->subscription('default')->onGracePeriod()) {
    // ...
}
```

要判断用户是否已取消订阅且已不再处于“宽限期”内，可以使用 `ended` 方法：

```php
if ($user->subscription('default')->ended()) {
    // ...
}
```

<a id="incomplete-and-past-due-status" name="incomplete-and-past-due-status"></a>
#### 未完成和逾期状态

如果订阅在创建后需要二次支付操作，该订阅将被标记为 `incomplete`。订阅状态存储在 Cashier 的 `subscriptions` 数据库表的 `stripe_status` 列中。

同样，如果在切换价格时需要二次支付操作，订阅将被标记为 `past_due`。当订阅处于这两种状态之一时，在客户确认付款之前，该订阅将不会生效。可以在可计费模型或订阅实例上使用 `hasIncompletePayment` 方法来判断订阅是否存在未完成的付款：

```php
if ($user->hasIncompletePayment('default')) {
    // ...
}

if ($user->subscription('default')->hasIncompletePayment()) {
    // ...
}
```

当订阅存在未完成的付款时，应将用户重定向到 Cashier 的付款确认页面，并传入 `latestPayment` 标识符。你可以在订阅实例上使用 `latestPayment` 方法来获取此标识符：

```html
<a href="{{ route('cashier.payment', $subscription->latestPayment()->id) }}">
    Please confirm your payment.
</a>
```

如果你希望订阅在处于 `past_due` 或 `incomplete` 状态时仍被视为有效，可以使用 Cashier 提供的 `keepPastDueSubscriptionsActive` 和 `keepIncompleteSubscriptionsActive` 方法。通常，应在 `App\Providers\AppServiceProvider` 的 `register` 方法中调用这些方法：

```php
use Laravel\Cashier\Cashier;

/**
 * Register any application services.
 */
public function register(): void
{
    Cashier::keepPastDueSubscriptionsActive();
    Cashier::keepIncompleteSubscriptionsActive();
}
```

> [!WARNING]
> 当订阅处于 `incomplete` 状态时，在付款确认之前无法对其进行更改。因此，当订阅处于 `incomplete` 状态时，调用 `swap` 和 `updateQuantity` 方法将会抛出异常。

<a id="subscription-scopes" name="subscription-scopes"></a>
#### 订阅作用域

大多数订阅状态也提供了查询作用域，以便你可以轻松地从数据库中查询处于特定状态的订阅：

```php
// Get all active subscriptions...
$subscriptions = Subscription::query()->active()->get();

// Get all of the canceled subscriptions for a user...
$subscriptions = $user->subscriptions()->canceled()->get();
```

下面列出了所有可用的作用域：

```php
Subscription::query()->active();
Subscription::query()->canceled();
Subscription::query()->ended();
Subscription::query()->incomplete();
Subscription::query()->notCanceled();
Subscription::query()->notOnGracePeriod();
Subscription::query()->notOnTrial();
Subscription::query()->onGracePeriod();
Subscription::query()->onTrial();
Subscription::query()->pastDue();
Subscription::query()->recurring();
```

<a id="changing-prices" name="changing-prices"></a>
### 更改价格

客户订阅你的应用程序后，有时可能希望切换到新的订阅价格。要将客户切换到新价格，请将 Stripe 价格的标识符传递给 `swap` 方法。在切换价格时，如果用户之前取消了订阅，则默认视为用户希望重新激活其订阅。给定的价格标识符应对应 Stripe 控制台中可用的 Stripe 价格标识符：

```php
use App\Models\User;

$user = App\Models\User::find(1);

$user->subscription('default')->swap('price_yearly');
```

如果客户正处于试用期，试用期将被保留。此外，如果订阅存在“数量”，该数量也会被保留。

如果你想切换价格并取消客户当前处于的任何试用期，可以调用 `skipTrial` 方法：

```php
$user->subscription('default')
    ->skipTrial()
    ->swap('price_yearly');
```

如果你想切换价格并立即向客户开具账单，而不是等到下一个计费周期，可以使用 `swapAndInvoice` 方法：

```php
$user = User::find(1);

$user->subscription('default')->swapAndInvoice('price_yearly');
```

<a id="prorations" name="prorations"></a>
#### 按比例计费

默认情况下，Stripe 在切换价格时会按比例计费。可以使用 `noProrate` 方法来更新订阅价格，而不进行按比例计费：

```php
$user->subscription('default')->noProrate()->swap('price_yearly');
```

有关订阅按比例计费的更多信息，请参阅 [Stripe 文档](https://stripe.com/docs/billing/subscriptions/prorations)。

> [!WARNING]
> 在 `swapAndInvoice` 方法之前执行 `noProrate` 方法不会对按比例计费产生任何影响，账单仍将始终开具。

<a id="subscription-quantity" name="subscription-quantity"></a>
### 订阅数量

有时订阅会受到“数量”的影响。例如，一个项目管理应用程序可能会按每个项目每月 10 美元收费。你可以使用 `incrementQuantity` 和 `decrementQuantity` 方法轻松地增加或减少订阅数量：

```php
use App\Models\User;

$user = User::find(1);

$user->subscription('default')->incrementQuantity();

// Add five to the subscription's current quantity...
$user->subscription('default')->incrementQuantity(5);

$user->subscription('default')->decrementQuantity();

// Subtract five from the subscription's current quantity...
$user->subscription('default')->decrementQuantity(5);
```

或者，你也可以使用 `updateQuantity` 方法设置具体的数量：

```php
$user->subscription('default')->updateQuantity(10);
```

可以使用 `noProrate` 方法来更新订阅数量，而不进行按比例计费：

```php
$user->subscription('default')->noProrate()->updateQuantity(10);
```

有关订阅数量的更多信息，请参阅 [Stripe 文档](https://stripe.com/docs/subscriptions/quantities)。
<a id="quantities-for-subscription-with-multiple-products" name="quantities-for-subscription-with-multiple-products"></a>
#### 多产品订阅的数量

如果你的订阅是[多产品订阅](#subscriptions-with-multiple-products)，你应该将想要增加或减少数量的价格 ID 作为第二个参数传递给递增 / 递减方法：

```php
$user->subscription('default')->incrementQuantity(1, 'price_chat');
```

<a id="subscriptions-with-multiple-products" name="subscriptions-with-multiple-products"></a>
### 多产品订阅

[多产品订阅](https://stripe.com/docs/billing/subscriptions/multiple-products)允许你为单个订阅分配多个计费产品。例如，假设你正在构建一个客户服务“帮助台”应用，其基础订阅价格为每月 10 美元，同时还提供每月额外 15 美元的在线聊天附加产品。多产品订阅的信息存储在 Cashier 的 `subscription_items` 数据库表中。

你可以通过将价格数组作为第二个参数传递给 `newSubscription` 方法，为指定订阅指定多个产品：

```php
use Illuminate\Http\Request;

Route::post('/user/subscribe', function (Request $request) {
    $request->user()->newSubscription('default', [
        'price_monthly',
        'price_chat',
    ])->create($request->paymentMethodId);

    // ...
});
```

在上面的示例中，客户的 `default` 订阅将关联两个价格。这两个价格都将按照各自的计费周期进行扣费。如有必要，你可以使用 `quantity` 方法为每个价格指定具体数量：

```php
$user = User::find(1);

$user->newSubscription('default', ['price_monthly', 'price_chat'])
    ->quantity(5, 'price_chat')
    ->create($paymentMethod);
```

如果你想向现有订阅添加另一个价格，可以调用该订阅的 `addPrice` 方法：

```php
$user = User::find(1);

$user->subscription('default')->addPrice('price_chat');
```

上面的示例将添加新价格，客户将在下一个计费周期为此价格付款。如果你想立即向客户开具账单并扣费，可以使用 `addPriceAndInvoice` 方法：

```php
$user->subscription('default')->addPriceAndInvoice('price_chat');
```

如果你想添加一个带有特定数量的价格，可以将数量作为 `addPrice` 或 `addPriceAndInvoice` 方法的第二个参数传入：

```php
$user = User::find(1);

$user->subscription('default')->addPrice('price_chat', 5);
```

你可以使用 `removePrice` 方法从订阅中移除价格：

```php
$user->subscription('default')->removePrice('price_chat');
```

> [!WARNING]
> 你不能移除订阅上的最后一个价格。相反，你应该直接取消该订阅。

<a id="swapping-prices" name="swapping-prices"></a>
#### 切换价格

你还可以更改关联到多产品订阅的价格。例如，假设客户拥有一个包含 `price_chat` 附加产品的 `price_basic` 订阅，而你想将客户从 `price_basic` 升级到 `price_pro` 价格：

```php
use App\Models\User;

$user = User::find(1);

$user->subscription('default')->swap(['price_pro', 'price_chat']);
```

执行上述示例时，底层带有 `price_basic` 的订阅项会被删除，而带有 `price_chat` 的订阅项会被保留。此外，还会创建一个对应 `price_pro` 的新订阅项。

你还可以通过向 `swap` 方法传递一个键值对数组来指定订阅项选项。例如，你可能需要指定订阅价格的数量：

```php
$user = User::find(1);

$user->subscription('default')->swap([
    'price_pro' => ['quantity' => 5],
    'price_chat'
]);
```

如果你只想切换订阅中的单个价格，可以使用订阅项本身的 `swap` 方法。如果你想保留该订阅其他价格上所有现有的元数据，这种方法尤其有用：

```php
$user = User::find(1);

$user->subscription('default')
    ->findItemOrFail('price_basic')
    ->swap('price_pro');
```

<a id="proration" name="proration"></a>
#### 按比例计费

默认情况下，当从多产品订阅中添加或移除价格时，Stripe 会按比例计算费用。如果你想在不按比例计费的情况下调整价格，应该在价格操作上链式调用 `noProrate` 方法：

```php
$user->subscription('default')->noProrate()->removePrice('price_chat');
```

<a id="swapping-quantities" name="swapping-quantities"></a>
#### 数量

如果你想更新单个订阅价格的数量，可以使用[现有的数量方法](#subscription-quantity)，只需将价格 ID 作为额外参数传递给该方法即可：

```php
$user = User::find(1);

$user->subscription('default')->incrementQuantity(5, 'price_chat');

$user->subscription('default')->decrementQuantity(3, 'price_chat');

$user->subscription('default')->updateQuantity(10, 'price_chat');
```

> [!WARNING]
> 当一个订阅包含多个价格时，`Subscription` 模型上的 `stripe_price` 和 `quantity` 属性将为 `null`。要访问各个价格的属性，你应该使用 `Subscription` 模型上提供的 `items` 关联关系。

<a id="subscription-items" name="subscription-items"></a>
#### 订阅项

当订阅包含多个价格时，它将在数据库的 `subscription_items` 表中存储多个订阅“项”。你可以通过订阅上的 `items` 关联关系访问这些订阅项：

```php
use App\Models\User;

$user = User::find(1);

$subscriptionItem = $user->subscription('default')->items->first();

// Retrieve the Stripe price and quantity for a specific item...
$stripePrice = $subscriptionItem->stripe_price;
$quantity = $subscriptionItem->quantity;
```

你也可以使用 `findItemOrFail` 方法检索特定价格：

```php
$user = User::find(1);

$subscriptionItem = $user->subscription('default')->findItemOrFail('price_chat');
```

<a id="multiple-subscriptions" name="multiple-subscriptions"></a>
### 多个订阅

Stripe 允许你的客户同时拥有多个订阅。例如，你可能经营一家提供游泳订阅和举重订阅的健身房，且每个订阅可能都有不同的定价。当然，客户应该能够订阅其中任意一个或同时订阅两个方案。

当你的应用创建订阅时，你可以向 `newSubscription` 方法提供订阅类型。该类型可以是任何表示用户正在发起的订阅类型的字符串：

```php
use Illuminate\Http\Request;

Route::post('/swimming/subscribe', function (Request $request) {
    $request->user()->newSubscription('swimming')
        ->price('price_swimming_monthly')
        ->create($request->paymentMethodId);

    // ...
});
```

在此示例中，我们为客户发起了按月游泳订阅。不过，他们之后可能希望切换为按年订阅。在调整客户的订阅时，我们可以直接切换 `swimming` 订阅上的价格：

```php
$user->subscription('swimming')->swap('price_swimming_yearly');
```

当然，你也可以完全取消该订阅：

```php
$user->subscription('swimming')->cancel();
```

<a id="usage-based-billing" name="usage-based-billing"></a>
### 按用量计费

[按用量计费](https://stripe.com/docs/billing/subscriptions/metered-billing)允许你根据客户在计费周期内的产品使用量进行收费。例如，你可以根据客户每月发送的短信或电子邮件数量来收费。

要开始使用按用量计费，你首先需要在 Stripe 控制面板中创建一个采用[按用量计费模型](https://docs.stripe.com/billing/subscriptions/usage-based/implementation-guide)的新产品，并配置一个[计量器](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage#configure-meter)。创建计量器后，请保存关联的事件名称和计量器 ID，你在上报和检索用量时会用到它们。然后，使用 `meteredPrice` 方法将按用量计费的价格 ID 添加到客户订阅中：

```php
use Illuminate\Http\Request;

Route::post('/user/subscribe', function (Request $request) {
    $request->user()->newSubscription('default')
        ->meteredPrice('price_metered')
        ->create($request->paymentMethodId);

    // ...
});
```

你也可以通过 [Stripe Checkout](#checkout) 启动按用量计费的订阅：

```php
$checkout = Auth::user()
    ->newSubscription('default', [])
    ->meteredPrice('price_metered')
    ->checkout();

return view('your-checkout-view', [
    'checkout' => $checkout,
]);
```

<a id="reporting-usage" name="reporting-usage"></a>
#### 上报用量

当客户使用你的应用时，你需要将其用量上报给 Stripe，以便系统准确计费。要上报计量事件的用量，可以使用 `Billable` 模型上的 `reportMeterEvent` 方法：

```php
$user = User::find(1);

$user->reportMeterEvent('emails-sent');
```

默认情况下，计费周期会增加 1 个单位的“使用量”。或者，你也可以传入一个具体的“使用量”数值，将其累加到客户当前计费周期的用量中：

```php
$user = User::find(1);

$user->reportMeterEvent('emails-sent', quantity: 15);
```

要检索客户在某个计量器下的事件摘要，可以使用 `Billable` 实例的 `meterEventSummaries` 方法：

```php
$user = User::find(1);

$meterUsage = $user->meterEventSummaries($meterId);

$meterUsage->first()->aggregated_value; // 10
```

有关计量事件摘要的更多信息，请参阅 Stripe 的[计量事件摘要对象文档](https://docs.stripe.com/api/billing/meter-event_summary/object)。

要[列出所有计量器](https://docs.stripe.com/api/billing/meter/list)，可以使用 `Billable` 实例的 `meters` 方法：

```php
$user = User::find(1);

$user->meters();
```

<a id="subscription-taxes" name="subscription-taxes"></a>
### 订阅税费

> [!NOTE]
> 除了手动计算税率外，你还可以[使用 Stripe Tax 自动计算税费](#tax-configuration)

要指定用户在订阅中支付的税率，你应该在可计费模型上实现 `taxRates` 方法，并返回一个包含 Stripe 税率 ID 的数组。你可以在[你的 Stripe 控制面板](https://dashboard.stripe.com/test/tax-rates)中定义这些税率：

```php
/**
 * The tax rates that should apply to the customer's subscriptions.
 *
 * @return array<int, string>
 */
public function taxRates(): array
{
    return ['txr_id'];
}
```

`taxRates` 方法使你能够按客户逐一应用税率，这对于跨越多个国家和税率的用户群体非常有用。

如果你提供多产品订阅，可以通过在可计费模型上实现 `priceTaxRates` 方法，为每个价格定义不同的税率：

```php
/**
 * The tax rates that should apply to the customer's subscriptions.
 *
 * @return array<string, array<int, string>>
 */
public function priceTaxRates(): array
{
    return [
        'price_monthly' => ['txr_id'],
    ];
}
```

> [!WARNING]
> `taxRates` 方法仅适用于订阅扣费。如果你使用 Cashier 进行“一次性”扣费，则需要在扣费时手动指定税率。

<a id="syncing-tax-rates" name="syncing-tax-rates"></a>
#### 同步税率

当更改 `taxRates` 方法返回的硬编码税率 ID 时，用户现有任何订阅上的税费设置将保持不变。如果你想使用新的 `taxRates` 值更新现有订阅的税费，应该在用户的订阅实例上调用 `syncTaxRates` 方法：

```php
$user->subscription('default')->syncTaxRates();
```

这也会同步多产品订阅中所有订阅项的税率。如果你的应用提供多产品订阅，应确保你的可计费模型实现了[上文讨论的](#subscription-taxes) `priceTaxRates` 方法。

<a id="tax-exemption" name="tax-exemption"></a>
#### 免税

Cashier 还提供了 `isNotTaxExempt`、`isTaxExempt` 和 `reverseChargeApplies` 方法，用于确定客户是否免税。这些方法将调用 Stripe API 来判断客户的免税状态：

```php
use App\Models\User;

$user = User::find(1);

$user->isTaxExempt();
$user->isNotTaxExempt();
$user->reverseChargeApplies();
```

> [!WARNING]
> 这些方法在任何 `Laravel\Cashier\Invoice` 对象上同样可用。不过，在 `Invoice` 对象上调用时，这些方法将返回发票创建时的免税状态。

<a id="subscription-anchor-date" name="subscription-anchor-date"></a>
### 订阅锚定日期

默认情况下，计费周期锚定日期是订阅创建之日；如果使用了试用期，则为试用期结束之日。如果你想修改计费锚定日期，可以使用 `anchorBillingCycleOn` 方法：

```php
use Illuminate\Http\Request;

Route::post('/user/subscribe', function (Request $request) {
    $anchor = Carbon::parse('first day of next month');

    $request->user()->newSubscription('default', 'price_monthly')
        ->anchorBillingCycleOn($anchor->startOfDay())
        ->create($request->paymentMethodId);

    // ...
});
```

有关管理订阅计费周期的更多信息，请参阅 [Stripe 计费周期文档](https://stripe.com/docs/billing/subscriptions/billing-cycle)

<a id="cancelling-subscriptions" name="cancelling-subscriptions"></a>
### 取消订阅

要取消订阅，请调用用户订阅上的 `cancel` 方法：

```php
$user->subscription('default')->cancel();
```

当订阅被取消时，Cashier 会自动设置 `subscriptions` 数据库表中的 `ends_at` 列。该列用于确定 `subscribed` 方法何时应该开始返回 `false`。

例如，如果客户在 3 月 1 日取消了订阅，但该订阅原定于 3 月 5 日才结束，那么 `subscribed` 方法在 3 月 5 日之前仍会继续返回 `true`。这样做是因为通常允许用户在计费周期结束前继续使用应用。

你可以使用 `onGracePeriod` 方法判断用户是否已取消订阅但仍处于“宽限期”内：

```php
if ($user->subscription('default')->onGracePeriod()) {
    // ...
}
```

如果你想立即取消订阅，请调用用户订阅上的 `cancelNow` 方法：

```php
$user->subscription('default')->cancelNow();
```

如果你想立即取消订阅，并对任何剩余未开具发票的按用量计费记录或新增 / 待处理的按比例计费发票项开具发票，请调用用户订阅上的 `cancelNowAndInvoice` 方法：

```php
$user->subscription('default')->cancelNowAndInvoice();
```

你也可以选择在某个特定的时间点取消订阅：

```php
$user->subscription('default')->cancelAt(
    now()->plus(days: 10)
);
```

最后，在删除关联的用户模型之前，请务必先取消该用户的订阅：

```php
$user->subscription('default')->cancelNow();

$user->delete();
```

<a id="resuming-subscriptions" name="resuming-subscriptions"></a>
### 恢复订阅

如果客户取消了订阅而你希望恢复它，可以调用订阅上的 `resume` 方法。客户必须仍处于“宽限期”内才能恢复订阅：

```php
$user->subscription('default')->resume();
```

如果客户取消了订阅，然后在该订阅完全过期之前恢复了该订阅，客户不会被立即扣费。相反，其订阅将被重新激活，并按照原有的计费周期进行扣费。

<a id="subscription-trials" name="subscription-trials"></a>
## 订阅试用

<a id="with-payment-method-up-front" name="with-payment-method-up-front"></a>
### 预先提供付款方式

如果你想在预先收集客户付款方式信息的同时为他们提供试用期，应该在创建订阅时使用 `trialDays` 方法：

```php
use Illuminate\Http\Request;

Route::post('/user/subscribe', function (Request $request) {
    $request->user()->newSubscription('default', 'price_monthly')
        ->trialDays(10)
        ->create($request->paymentMethodId);

    // ...
});
```

该方法会在数据库中的订阅记录上设置试用期结束日期，并指示 Stripe 在此日期之后才开始向客户扣费。使用 `trialDays` 方法时，Cashier 会覆盖在 Stripe 中为该价格配置的任何默认试用期。

> [!WARNING]
> 如果客户的订阅在试用期结束日期之前未取消，系统将在试用期满后立即扣费，因此请务必通知用户其试用期结束日期。

`trialUntil` 方法允许你提供一个 `DateTime` 实例，用于指定试用期何时结束：

```php
use Illuminate\Support\Carbon;

$user->newSubscription('default', 'price_monthly')
    ->trialUntil(Carbon::now()->plus(days: 10))
    ->create($paymentMethod);
```

你可以使用用户实例上的 `onTrial` 方法或订阅实例上的 `onTrial` 方法来判断用户是否处于试用期内。以下两个示例是等效的：

```php
if ($user->onTrial('default')) {
    // ...
}

if ($user->subscription('default')->onTrial()) {
    // ...
}
```

你可以使用 `endTrial` 方法立即结束订阅试用：

```php
$user->subscription('default')->endTrial();
```

要判断现有试用期是否已过期，可以使用 `hasExpiredTrial` 方法：

```php
if ($user->hasExpiredTrial('default')) {
    // ...
}

if ($user->subscription('default')->hasExpiredTrial()) {
    // ...
}
```

<a id="defining-trial-days-in-stripe-cashier" name="defining-trial-days-in-stripe-cashier"></a>
#### 在 Stripe / Cashier 中定义试用天数

你可以选择在 Stripe 控制面板中定义价格包含多少试用天数，或者始终使用 Cashier 显式传入。如果你选择在 Stripe 中定义价格的试用天数，请注意：新订阅（包括过去曾有过订阅的客户的新订阅）将始终获得试用期，除非你显式调用 `skipTrial()` 方法。
<a id="without-payment-method-up-front" name="without-payment-method-up-front"></a>
### 无需预先提供支付方式

如果你想在不预先收集用户支付方式信息的情况下提供试用期，可以将用户记录上的 `trial_ends_at` 字段设置为你期望的试用结束日期。这通常在用户注册期间完成：

```php
use App\Models\User;

$user = User::create([
    // ...
    'trial_ends_at' => now()->plus(days: 10),
]);
```

> [!WARNING]
> 请务必在可计费模型的类定义中为 `trial_ends_at` 属性添加[日期类型转换](/php/docs/13.x/eloquent-mutators#date-casting)。

Cashier 将这种类型的试用称为“通用试用”，因为它没有关联到任何现有订阅。如果当前日期未超过 `trial_ends_at` 的值，可计费模型实例上的 `onTrial` 方法将返回 `true`：

```php
if ($user->onTrial()) {
    // User is within their trial period...
}
```

当你准备好为用户创建实际订阅时，可以照常使用 `newSubscription` 方法：

```php
$user = User::find(1);

$user->newSubscription('default', 'price_monthly')->create($paymentMethod);
```

要获取用户的试用结束日期，可以使用 `trialEndsAt` 方法。如果用户正在试用期内，该方法将返回一个 Carbon 日期实例；如果不在试用期内，则返回 `null`。如果你想获取默认订阅以外的特定订阅的试用结束日期，也可以传入一个可选的订阅类型参数：

```php
if ($user->onTrial()) {
    $trialEndsAt = $user->trialEndsAt('main');
}
```

如果你希望明确知道用户是否处于“通用”试用期内且尚未创建实际订阅，也可以使用 `onGenericTrial` 方法：

```php
if ($user->onGenericTrial()) {
    // User is within their "generic" trial period...
}
```

<a id="extending-trials" name="extending-trials"></a>
### 延长试用期

通过 `extendTrial` 方法，你可以在创建订阅后延长该订阅的试用期。即使试用期已经结束且客户已经开始为该订阅付费，你仍然可以为他们提供延长的试用期。处于试用期内的时间将从客户的下一张发票中扣除：

```php
use App\Models\User;

$subscription = User::find(1)->subscription('default');

// End the trial 7 days from now...
$subscription->extendTrial(
    now()->plus(days: 7)
);

// Add an additional 5 days to the trial...
$subscription->extendTrial(
    $subscription->trial_ends_at->plus(days: 5)
);
```

<a id="handling-stripe-webhooks" name="handling-stripe-webhooks"></a>
## 处理 Stripe Webhook

> [!NOTE]
> 在本地开发期间，你可以使用 [Stripe CLI](https://stripe.com/docs/stripe-cli) 来辅助测试 Webhook。

Stripe 可以通过 Webhook 向你的应用程序通知各种事件。默认情况下，Cashier 服务提供者会自动注册一条指向 Cashier Webhook 控制器的路由。该控制器将处理所有传入的 Webhook 请求。

默认情况下，Cashier Webhook 控制器会自动处理因扣款失败次数过多（由你的 Stripe 设置定义）而取消订阅、客户更新、客户删除、订阅更新以及支付方式变更等操作；不过，正如我们很快会看到的，你可以扩展该控制器来处理你需要的任何 Stripe Webhook 事件。

为确保你的应用程序能够处理 Stripe Webhook，请务必在 Stripe 控制面板中配置 Webhook URL。默认情况下，Cashier 的 Webhook 控制器响应 `/stripe/webhook` URL 路径。你需要在 Stripe 控制面板中启用的所有 Webhook 完整列表如下：

- `customer.subscription.created`
- `customer.subscription.updated`
- `customer.subscription.deleted`
- `customer.updated`
- `customer.deleted`
- `payment_method.automatically_updated`
- `invoice.payment_action_required`
- `invoice.payment_succeeded`

为方便起见，Cashier 内置了一个 `cashier:webhook` Artisan 命令。该命令将在 Stripe 中创建一个 Webhook，监听 Cashier 所需的所有事件：

```shell
php artisan cashier:webhook
```

默认情况下，创建的 Webhook 将指向由 `APP_URL` 环境变量以及 Cashier 内置的 `cashier.webhook` 路由所定义的 URL。如果你想使用不同的 URL，可以在调用命令时提供 `--url` 选项：

```shell
php artisan cashier:webhook --url "https://example.com/stripe/webhook"
```

创建的 Webhook 将使用与 Cashier 相同的 Stripe API 版本，该版本由你安装的 `stripe/stripe-php` 版本决定。如果你想使用不同的 Stripe 版本，可以提供 `--api-version` 选项：

```shell
php artisan cashier:webhook --api-version="2019-12-03"
```

创建后，Webhook 将立即处于启用状态。如果你希望先创建 Webhook 但在准备就绪前保持禁用状态，可以在调用命令时提供 `--disabled` 选项：

```shell
php artisan cashier:webhook --disabled
```

> [!WARNING]
> 请确保使用 Cashier 内置的 [Webhook 签名验证](#verifying-webhook-signatures)中间件来保护传入的 Stripe Webhook 请求。

<a id="webhooks-csrf-protection" name="webhooks-csrf-protection"></a>
#### Webhook 与 CSRF 保护

由于 Stripe Webhook 需要绕过 Laravel 的 [CSRF 保护](/php/docs/13.x/csrf)，你应确保 Laravel 不会尝试对传入的 Stripe Webhook 验证 CSRF 令牌。为此，你需要在应用程序的 `bootstrap/app.php` 文件中将 `stripe/*` 排除在 CSRF 保护之外：

```php
->withMiddleware(function (Middleware $middleware): void {
    $middleware->preventRequestForgery(except: [
        'stripe/*',
    ]);
})
```

<a id="defining-webhook-event-handlers" name="defining-webhook-event-handlers"></a>
### 定义 Webhook 事件处理器

Cashier 会自动处理扣款失败导致的订阅取消以及其他常见的 Stripe Webhook 事件。不过，如果你还有其他希望处理的 Webhook 事件，可以通过监听 Cashier 分发的以下事件来实现：

- `Laravel\Cashier\Events\WebhookReceived`
- `Laravel\Cashier\Events\WebhookHandled`

这两个事件都包含 Stripe Webhook 的完整负载。例如，如果你想处理 `invoice.payment_succeeded` Webhook，可以注册一个[监听器](/php/docs/13.x/events#defining-listeners)来处理该事件：

```php
<?php

namespace App\Listeners;

use Laravel\Cashier\Events\WebhookReceived;

class StripeEventListener
{
    /**
     * Handle received Stripe webhooks.
     */
    public function handle(WebhookReceived $event): void
    {
        if ($event->payload['type'] === 'invoice.payment_succeeded') {
            // Handle the incoming event...
        }
    }
}
```

<a id="verifying-webhook-signatures" name="verifying-webhook-signatures"></a>
### 验证 Webhook 签名

为了保护你的 Webhook 安全，可以使用 [Stripe 的 Webhook 签名](https://stripe.com/docs/webhooks/signatures)。为方便起见，Cashier 自动包含了一个中间件，用于校验传入的 Stripe Webhook 请求是否有效。

要启用 Webhook 验证，请确保在应用程序的 `.env` 文件中设置了 `STRIPE_WEBHOOK_SECRET` 环境变量。该 Webhook 的 `secret` 可以从你的 Stripe 账户仪表板中获取。

<a id="single-charges" name="single-charges"></a>
## 单次扣款

<a id="simple-charge" name="simple-charge"></a>
### 简单扣款

如果你想使用支付方式标识符向客户发起一次性扣款，可以在可计费模型实例上使用 `charge` 方法。如果你需要在处理一次性扣款前向客户收集支付详情，请参阅[用于单次扣款的 Payment Element](#payment-element-for-single-charges) 文档：

```php
use Illuminate\Http\Request;

Route::post('/purchase', function (Request $request) {
    $payment = $request->user()->charge(
        100, $request->paymentMethodId
    );

    // ...
});
```

`charge` 方法接受一个数组作为第三个参数，允许你在创建底层 Stripe Payment Intent 时传入任何你需要的选项。关于创建 Payment Intent 时可用选项的更多信息，请参阅 [Stripe 文档](https://stripe.com/docs/api/payment_intents/create)：

```php
$user->charge(100, $paymentMethod, [
    'custom_option' => $value,
]);
```

你也可以在没有关联底层客户或用户的情况下使用 `charge` 方法。为此，只需在应用程序可计费模型的新实例上调用 `charge` 方法即可：

```php
use App\Models\User;

$payment = (new User)->charge(100, $paymentMethod);
```

如果扣款失败，`charge` 方法将抛出异常。如果扣款成功，该方法将返回一个 `Laravel\Cashier\Payment` 实例：

```php
try {
    $payment = $user->charge(100, $paymentMethod);
} catch (Exception $e) {
    // ...
}
```

> [!WARNING]
> `charge` 方法接收的支付金额必须采用应用程序所用货币的最小面额单位。例如，如果客户使用美元支付，则金额应以美分为单位指定。

<a id="charge-with-invoice" name="charge-with-invoice"></a>
### 扣款并开具发票

有时你可能需要发起一次性扣款并向客户提供 PDF 发票。`invoicePrice` 方法正是为此而设。例如，让我们为五件新衬衫向客户开具发票：

```php
$user->invoicePrice('price_tshirt', 5);
```

该发票将立即通过用户的默认支付方式进行扣款。`invoicePrice` 方法还接受一个数组作为第三个参数，该数组包含发票项目的计费选项。该方法接受的第四个参数同样是一个数组，用于包含发票本身的计费选项：

```php
$user->invoicePrice('price_tshirt', 5, [
    'discounts' => [
        ['coupon' => 'SUMMER21SALE']
    ],
], [
    'default_tax_rates' => ['txr_id'],
]);
```

与 `invoicePrice` 类似，你可以使用 `tabPrice` 方法将多个项目（每张发票最多 250 个项目）添加到客户的“账单标签页”中，然后向客户开具发票，从而为多个项目创建一次性扣款。例如，我们可以为五件衬衫和两个马克杯向客户开具发票：

```php
$user->tabPrice('price_tshirt', 5);
$user->tabPrice('price_mug', 2);
$user->invoice();
```

或者，你可以使用 `invoiceFor` 方法通过客户的默认支付方式发起“一次性”扣款：

```php
$user->invoiceFor('One Time Fee', 500);
```

虽然可以使用 `invoiceFor` 方法，但仍建议你配合预先定义的价格使用 `invoicePrice` 和 `tabPrice` 方法。这样，你就能在 Stripe 仪表板中获得按产品统计的更完善销售分析与数据。

> [!WARNING]
> `invoice`、`invoicePrice` 和 `invoiceFor` 方法都会创建一个 Stripe 发票，并在扣款失败时自动重试。如果你不希望发票在扣款失败后重试，则需要在首次扣款失败后使用 Stripe API 将其关闭。

<a id="creating-payment-intents" name="creating-payment-intents"></a>
### 创建 Payment Intent

你可以通过在可计费模型实例上调用 `pay` 方法来创建新的 Stripe Payment Intent。调用该方法会创建一个封装在 `Laravel\Cashier\Payment` 实例中的 Payment Intent：

```php
use Illuminate\Http\Request;

Route::post('/pay', function (Request $request) {
    $payment = $request->user()->pay(
        $request->get('amount')
    );

    return $payment->client_secret;
});
```

创建 Payment Intent 后，你可以将客户端密钥返回给应用程序前端，以便用户在浏览器中完成支付。要了解更多关于使用 Stripe Payment Intent 构建完整支付流程的信息，请参阅 [Stripe 文档](https://stripe.com/docs/payments/accept-a-payment?platform=web)。

使用 `pay` 方法时，你在 Stripe 仪表板中启用的默认支付方式都将对客户可用。另外，如果你只希望允许使用某些特定的支付方式，可以使用 `payWith` 方法：

```php
use Illuminate\Http\Request;

Route::post('/pay', function (Request $request) {
    $payment = $request->user()->payWith(
        $request->get('amount'), ['card', 'bancontact']
    );

    return $payment->client_secret;
});
```

> [!WARNING]
> `pay` 和 `payWith` 方法接收的支付金额必须采用应用程序所用货币的最小面额单位。例如，如果客户使用美元支付，则金额应以美分为单位指定。

<a id="refunding-charges" name="refunding-charges"></a>
### 退款

如果你需要退还一笔 Stripe 支付，可以使用 `refund` 方法。该方法接受 Stripe Payment Intent ID 作为第一个参数：

```php
$payment = $user->charge(100, $paymentMethodId);

$user->refund($payment->id);
```

<a id="invoices" name="invoices"></a>
## 发票

<a id="retrieving-invoices" name="retrieving-invoices"></a>
### 获取发票

你可以使用 `invoices` 方法轻松获取可计费模型的发票数组。`invoices` 方法返回一个 `Laravel\Cashier\Invoice` 实例的集合：

```php
$invoices = $user->invoices();
```

如果你希望在结果中包含待处理的发票，可以使用 `invoicesIncludingPending` 方法：

```php
$invoices = $user->invoicesIncludingPending();
```

你可以使用 `findInvoice` 方法通过发票 ID 获取特定发票：

```php
$invoice = $user->findInvoice($invoiceId);
```

<a id="displaying-invoice-information" name="displaying-invoice-information"></a>
#### 显示发票信息

在为客户列出发票时，你可以使用发票的方法来显示相关的发票信息。例如，你可能希望在表格中列出每张发票，让用户能够轻松下载其中任意一张：

```blade
<table>
    @foreach ($invoices as $invoice)
        <tr>
            <td>{{ $invoice->date()->toFormattedDateString() }}</td>
            <td>{{ $invoice->total() }}</td>
            <td><a href="/user/invoice/{{ $invoice->id }}">Download</a></td>
        </tr>
    @endforeach
</table>
```

<a id="upcoming-invoices" name="upcoming-invoices"></a>
### 即将开具的发票

要获取客户即将开具的发票，可以使用 `upcomingInvoice` 方法：

```php
$invoice = $user->upcomingInvoice();
```

同样，如果客户有多个订阅，你也可以获取特定订阅即将开具的发票：

```php
$invoice = $user->subscription('default')->upcomingInvoice();
```

<a id="previewing-subscription-invoices" name="previewing-subscription-invoices"></a>
### 预览订阅发票

使用 `previewInvoice` 方法，你可以在更改价格之前预览发票。这使你能够确定在执行特定价格变更后，客户的发票将会是什么样子：

```php
$invoice = $user->subscription('default')->previewInvoice('price_yearly');
```

你可以向 `previewInvoice` 方法传入一个价格数组，以预览包含多个新价格的发票：

```php
$invoice = $user->subscription('default')->previewInvoice(['price_yearly', 'price_metered']);
```

<a id="generating-invoice-pdfs" name="generating-invoice-pdfs"></a>
### 生成发票 PDF

在生成发票 PDF 之前，你应该使用 Composer 安装 Dompdf 库，它是 Cashier 的默认发票渲染器：

```shell
composer require dompdf/dompdf
```

在路由或控制器中，你可以使用 `downloadInvoice` 方法生成指定发票的 PDF 下载。该方法会自动生成下载发票所需的正确 HTTP 响应：

```php
use Illuminate\Http\Request;

Route::get('/user/invoice/{invoice}', function (Request $request, string $invoiceId) {
    return $request->user()->downloadInvoice($invoiceId);
});
```

默认情况下，发票上的所有数据都来源于存储在 Stripe 中的客户和发票数据。文件名则基于你的 `app.name` 配置值。不过，你可以通过向 `downloadInvoice` 方法传入一个数组作为第二个参数来自定义其中部分数据。该数组允许你自定义公司和产品详情等信息：

```php
return $request->user()->downloadInvoice($invoiceId, [
    'vendor' => 'Your Company',
    'product' => 'Your Product',
    'street' => 'Main Str. 1',
    'location' => '2000 Antwerp, Belgium',
    'phone' => '+32 499 00 00 00',
    'email' => 'info@example.com',
    'url' => 'https://example.com',
    'vendorVat' => 'BE123456789',
]);
```

`downloadInvoice` 方法还允许通过第三个参数自定义文件名。该文件名会自动添加 `.pdf` 后缀：

```php
return $request->user()->downloadInvoice($invoiceId, [], 'my-invoice');
```

<a id="custom-invoice-render" name="custom-invoice-render"></a>
#### 自定义发票渲染器

Cashier 还支持使用自定义发票渲染器。默认情况下，Cashier 使用 `DompdfInvoiceRenderer` 实现，该实现利用 [dompdf](https://github.com/dompdf/dompdf) PHP 库来生成 Cashier 发票。不过，你也可以通过实现 `Laravel\Cashier\Contracts\InvoiceRenderer` 接口来使用任何你想要的渲染器。例如，你可能希望通过调用第三方 PDF 渲染服务的 API 来渲染发票 PDF：

```php
use Illuminate\Support\Facades\Http;
use Laravel\Cashier\Contracts\InvoiceRenderer;
use Laravel\Cashier\Invoice;

class ApiInvoiceRenderer implements InvoiceRenderer
{
    /**
     * Render the given invoice and return the raw PDF bytes.
     */
    public function render(Invoice $invoice, array $data = [], array $options = []): string
    {
        $html = $invoice->view($data)->render();

        return Http::get('https://example.com/html-to-pdf', ['html' => $html])->get()->body();
    }
}
```

一旦实现了发票渲染器契约，你应该在应用程序的 `config/cashier.php` 配置文件中更新 `cashier.invoices.renderer` 配置值。该配置值应设置为你的自定义渲染器实现类的类名。

<a id="checkout" name="checkout"></a>
## 结账（Checkout）

Cashier Stripe 还提供了对 [Stripe Checkout](https://stripe.com/payments/checkout) 的支持。Stripe Checkout 通过提供预构建的托管支付页面，省去了自行实现自定义页面来接收付款的麻烦。

以下文档包含有关如何在 Cashier 中开始使用 Stripe Checkout 的信息。要了解有关 Stripe Checkout 的更多信息，你也应该考虑查阅 [Stripe 官方 Checkout 文档](https://stripe.com/docs/payments/checkout)。
<a id="product-checkouts" name="product-checkouts"></a>
### 产品结账

你可以使用可计费模型上的 `checkout` 方法，为已在你的 Stripe 控制台中创建的现有产品执行结账。`checkout` 方法将发起一个新的 Stripe Checkout 会话。默认情况下，你需要传入一个 Stripe Price ID：

```php
use Illuminate\Http\Request;

Route::get('/product-checkout', function (Request $request) {
    return $request->user()->checkout('price_tshirt');
});
```

如果需要，你还可以指定产品数量：

```php
use Illuminate\Http\Request;

Route::get('/product-checkout', function (Request $request) {
    return $request->user()->checkout(['price_tshirt' => 15]);
});
```

当客户访问此路由时，他们将被重定向到 Stripe 的 Checkout 页面。默认情况下，当用户成功完成或取消购买时，他们将被重定向到你的 `home` 路由位置，但你可以使用 `success_url` 和 `cancel_url` 选项指定自定义回调 URL：

```php
use Illuminate\Http\Request;

Route::get('/product-checkout', function (Request $request) {
    return $request->user()->checkout(['price_tshirt' => 1], [
        'success_url' => route('your-success-route'),
        'cancel_url' => route('your-cancel-route'),
    ]);
});
```

在定义 `success_url` 结账选项时，你可以指示 Stripe 在调用你的 URL 时将结账会话 ID 作为查询字符串参数附加。为此，请将字面字符串 `{CHECKOUT_SESSION_ID}` 添加到你的 `success_url` 查询字符串中。Stripe 会将此占位符替换为实际的结账会话 ID：

```php
use Illuminate\Http\Request;
use Stripe\Checkout\Session;
use Stripe\Customer;

Route::get('/product-checkout', function (Request $request) {
    return $request->user()->checkout(['price_tshirt' => 1], [
        'success_url' => route('checkout-success').'?session_id={CHECKOUT_SESSION_ID}',
        'cancel_url' => route('checkout-cancel'),
    ]);
});

Route::get('/checkout-success', function (Request $request) {
    $checkoutSession = $request->user()->stripe()->checkout->sessions->retrieve($request->get('session_id'));

    return view('checkout.success', ['checkoutSession' => $checkoutSession]);
})->name('checkout-success');
```

<a id="checkout-promotion-codes" name="checkout-promotion-codes"></a>
#### 促销码

默认情况下，Stripe Checkout 不允许使用[用户可兑换的促销码](https://stripe.com/docs/billing/subscriptions/discounts/codes)。幸运的是，有一种简单的方法可以为你的 Checkout 页面启用此功能。为此，你可以调用 `allowPromotionCodes` 方法：

```php
use Illuminate\Http\Request;

Route::get('/product-checkout', function (Request $request) {
    return $request->user()
        ->allowPromotionCodes()
        ->checkout('price_tshirt');
});
```

<a id="single-charge-checkouts" name="single-charge-checkouts"></a>
### 单次收费结账

你还可以对未在 Stripe 控制台中创建的临时产品执行简单的收费。为此，你可以在可计费模型上使用 `checkoutCharge` 方法，并向其传入可收费金额、产品名称以及可选的数量。当客户访问此路由时，他们将被重定向到 Stripe 的 Checkout 页面：

```php
use Illuminate\Http\Request;

Route::get('/charge-checkout', function (Request $request) {
    return $request->user()->checkoutCharge(1200, 'T-Shirt', 5);
});
```

> [!WARNING]
> 使用 `checkoutCharge` 方法时，Stripe 始终会在你的 Stripe 控制台中创建一个新产品和价格。因此，我们建议你提前在 Stripe 控制台中创建产品，并改用 `checkout` 方法。

<a id="subscription-checkouts" name="subscription-checkouts"></a>
### 订阅结账

> [!WARNING]
> 使用 Stripe Checkout 进行订阅需要你在 Stripe 控制台中启用 `customer.subscription.created` webhook。此 webhook 将在你的数据库中创建订阅记录并存储所有相关的订阅项目。

你也可以使用 Stripe Checkout 发起订阅。在使用 Cashier 的订阅构造器方法定义订阅后，你可以调用 `checkout` 方法。当客户访问此路由时，他们将被重定向到 Stripe 的 Checkout 页面：

```php
use Illuminate\Http\Request;

Route::get('/subscription-checkout', function (Request $request) {
    return $request->user()
        ->newSubscription('default', 'price_monthly')
        ->checkout();
});
```

与产品结账一样，你可以自定义成功和取消 URL：

```php
use Illuminate\Http\Request;

Route::get('/subscription-checkout', function (Request $request) {
    return $request->user()
        ->newSubscription('default', 'price_monthly')
        ->checkout([
            'success_url' => route('your-success-route'),
            'cancel_url' => route('your-cancel-route'),
        ]);
});
```

当然，你也可以为订阅结账启用促销码：

```php
use Illuminate\Http\Request;

Route::get('/subscription-checkout', function (Request $request) {
    return $request->user()
        ->newSubscription('default', 'price_monthly')
        ->allowPromotionCodes()
        ->checkout();
});
```

> [!WARNING]
> 遗憾的是，Stripe Checkout 在开始订阅时并不支持所有订阅计费选项。在订阅构造器上使用 `anchorBillingCycleOn` 方法、设置按比例计费行为（proration behavior）或设置付款行为（payment behavior）在 Stripe Checkout 会话期间均不会生效。请参阅 [Stripe Checkout Session API 文档](https://stripe.com/docs/api/checkout/sessions/create)以查看可用的参数。

<a id="stripe-checkout-trial-periods" name="stripe-checkout-trial-periods"></a>
#### Stripe Checkout 与试用期

当然，在构建将通过 Stripe Checkout 完成的订阅时，你可以定义试用期：

```php
$checkout = Auth::user()->newSubscription('default', 'price_monthly')
    ->trialDays(3)
    ->checkout();
```

但是，试用期必须至少为 48 小时，这是 Stripe Checkout 支持的最短试用时间。

<a id="stripe-checkout-subscriptions-and-webhooks" name="stripe-checkout-subscriptions-and-webhooks"></a>
#### 订阅与 Webhook

请记住，Stripe 和 Cashier 是通过 webhook 更新订阅状态的，因此当客户在输入付款信息后返回应用程序时，订阅可能尚未处于激活状态。为了处理这种情况，你可能希望向用户显示一条消息，告知其付款或订阅正在处理中（pending）。

<a id="collecting-tax-ids" name="collecting-tax-ids"></a>
### 收集税号（Tax ID）

Checkout 还支持收集客户的税号（Tax ID）。要在结账会话上启用此功能，请在创建会话时调用 `collectTaxIds` 方法：

```php
$checkout = $user->collectTaxIds()->checkout('price_tshirt');
```

调用此方法后，客户将看到一个新的复选框，允许他们表明自己是否以公司名义购买。如果是，他们将有机会提供其税号（Tax ID）。

> [!NOTE]
> 如果你已经在应用程序的服务提供者中配置了[自动征税](#tax-configuration)，则此功能将自动启用，无需调用 `collectTaxIds` 方法。

<a id="guest-checkouts" name="guest-checkouts"></a>
### 访客结账

使用 `Checkout::guest` 方法，你可以为应用程序中没有“账户”的访客发起结账会话：

```php
use Illuminate\Http\Request;
use Laravel\Cashier\Checkout;

Route::get('/product-checkout', function (Request $request) {
    return Checkout::guest()->create('price_tshirt', [
        'success_url' => route('your-success-route'),
        'cancel_url' => route('your-cancel-route'),
    ]);
});
```

与为现有用户创建结账会话类似，你可以利用 `Laravel\Cashier\CheckoutBuilder` 实例上可用的其他方法来自定义访客结账会话：

```php
use Illuminate\Http\Request;
use Laravel\Cashier\Checkout;

Route::get('/product-checkout', function (Request $request) {
    return Checkout::guest()
        ->withPromotionCode('promo-code')
        ->create('price_tshirt', [
            'success_url' => route('your-success-route'),
            'cancel_url' => route('your-cancel-route'),
        ]);
});
```

访客结账完成后，Stripe 可以派发 `checkout.session.completed` webhook 事件，因此请务必[配置你的 Stripe webhook](https://dashboard.stripe.com/webhooks)，以实际将该事件发送到你的应用程序。在 Stripe 控制台中启用该 webhook 后，你可以使用 [Cashier 处理该 webhook](#handling-stripe-webhooks)。webhook 负载中包含的对象将是一个 [checkout 对象](https://stripe.com/docs/api/checkout/sessions/object)，你可以检查该对象以履行客户的订单。

<a id="handling-failed-payments" name="handling-failed-payments"></a>
## 处理失败的付款

有时，订阅或单次收费的付款可能会失败。发生这种情况时，Cashier 会抛出一个 `Laravel\Cashier\Exceptions\IncompletePayment` 异常来通知你。捕获此异常后，你有两个后续处理选项。

首先，你可以将客户重定向到 Cashier 附带的专用付款确认页面。该页面已通过 Cashier 的服务提供者注册了一个关联的命名路由。因此，你可以捕获 `IncompletePayment` 异常并将用户重定向到付款确认页面：

```php
use Laravel\Cashier\Exceptions\IncompletePayment;

try {
    $subscription = $user->newSubscription('default', 'price_monthly')
        ->create($paymentMethod);
} catch (IncompletePayment $exception) {
    return redirect()->route(
        'cashier.payment',
        [$exception->payment->id, 'redirect' => route('home')]
    );
}
```

在付款确认页面上，系统会提示客户再次输入信用卡信息，并执行 Stripe 要求的任何其他操作，例如“3D Secure”确认。确认付款后，用户将被重定向到上述 `redirect` 参数提供的 URL。重定向时，URL 中会附加 `message`（字符串）和 `success`（整数）查询字符串变量。该付款页面目前支持以下付款方式类型：

<div class="content-list" markdown="1">

- 信用卡（Credit Cards）
- 支付宝（Alipay）
- Bancontact
- BECS 直接借记（BECS Direct Debit）
- EPS
- Giropay
- iDEAL
- SEPA 直接借记（SEPA Direct Debit）

</div>

或者，你也可以让 Stripe 为你处理付款确认。在这种情况下，你可以不重定向到付款确认页面，而是在 Stripe 控制台中[设置 Stripe 的自动账单电子邮件](https://dashboard.stripe.com/account/billing/automatic)。不过，如果捕获到 `IncompletePayment` 异常，你仍应通知用户他们将收到一封包含进一步付款确认说明的电子邮件。

对于使用 `Billable` Trait 的模型，其 `charge`、`invoiceFor` 和 `invoice` 方法可能会抛出付款异常。在与订阅交互时，`SubscriptionBuilder` 上的 `create` 方法，以及 `Subscription` 和 `SubscriptionItem` 模型上的 `incrementAndInvoice` 和 `swapAndInvoice` 方法也可能会抛出未完成付款异常。

可以使用可计费模型或订阅实例上的 `hasIncompletePayment` 方法来确定现有订阅是否存在未完成的付款：

```php
if ($user->hasIncompletePayment('default')) {
    // ...
}

if ($user->subscription('default')->hasIncompletePayment()) {
    // ...
}
```

你可以通过检查异常实例上的 `payment` 属性来获取未完成付款的具体状态：

```php
use Laravel\Cashier\Exceptions\IncompletePayment;

try {
    $user->charge(1000, 'pm_card_threeDSecure2Required');
} catch (IncompletePayment $exception) {
    // Get the payment intent status...
    $exception->payment->status;

    // Check specific conditions...
    if ($exception->payment->requiresPaymentMethod()) {
        // ...
    } elseif ($exception->payment->requiresConfirmation()) {
        // ...
    }
}
```

<a id="confirming-payments" name="confirming-payments"></a>
### 确认付款

某些付款方式需要额外的数据才能确认付款。例如，SEPA 付款方式在付款过程中需要额外的“授权（mandate）”数据。你可以使用 `withPaymentConfirmationOptions` 方法将这些数据提供给 Cashier：

```php
$subscription->withPaymentConfirmationOptions([
    'mandate_data' => '...',
])->swap('price_xxx');
```

你可以查阅 [Stripe API 文档](https://stripe.com/docs/api/payment_intents/confirm)，了解确认付款时接受的所有选项。

<a id="strong-customer-authentication" name="strong-customer-authentication"></a>
## 强客户认证（SCA）

如果你的业务或你的某位客户位于欧洲，你将需要遵守欧盟的强客户认证（SCA，Strong Customer Authentication）法规。欧盟于 2019 年 9 月实施了这些法规以防止支付欺诈。幸运的是，Stripe 和 Cashier 已为构建符合 SCA 规范的应用程序做好了准备。

> [!NOTE]
> 在开始之前，请查阅 [Stripe 关于 PSD2 和 SCA 的指南](https://stripe.com/guides/strong-customer-authentication)以及他们关于[新版 SCA API 的文档](https://stripe.com/docs/strong-customer-authentication)。

<a id="payments-requiring-additional-confirmation" name="payments-requiring-additional-confirmation"></a>
### 需要额外确认的付款

SCA 法规通常需要额外的验证才能确认和处理付款。发生这种情况时，Cashier 会抛出一个 `Laravel\Cashier\Exceptions\IncompletePayment` 异常，通知你需要进行额外验证。有关如何处理这些异常的更多信息，请参阅[处理失败的付款](#handling-failed-payments)文档。

Stripe 或 Cashier 呈现的付款确认界面可能会针对特定银行或发卡机构的付款流程进行定制，并可能包括额外的卡片确认、临时小额扣款、独立设备认证或其他形式的验证。

<a id="incomplete-and-past-due-state" name="incomplete-and-past-due-state"></a>
#### 未完成（Incomplete）和逾期（Past Due）状态

当付款需要额外确认时，订阅将保持在 `incomplete` 或 `past_due` 状态（如其 `stripe_status` 数据库列所示）。一旦付款确认完成并且 Stripe 通过 webhook 通知你的应用程序付款已完成，Cashier 将自动激活客户的订阅。

有关 `incomplete` 和 `past_due` 状态的更多信息，请参阅[我们关于这些状态的附加文档](#incomplete-and-past-due-status)。

<a id="off-session-payment-notifications" name="off-session-payment-notifications"></a>
### 离线会话（Off-Session）付款通知

由于 SCA 法规要求客户即使在订阅处于激活状态时也偶尔需要验证其付款详情，因此当需要离线会话（off-session）付款确认时，Cashier 可以向客户发送通知。例如，在订阅续订时可能会发生这种情况。可以通过将 `CASHIER_PAYMENT_NOTIFICATION` 环境变量设置为一个通知类来启用 Cashier 的付款通知。默认情况下，此通知处于禁用状态。当然，Cashier 内置了一个可用于此目的的通知类，但如有需要，你也可以自由提供自己的通知类：

```ini
CASHIER_PAYMENT_NOTIFICATION=Laravel\Cashier\Notifications\ConfirmPayment
```

为确保能够送达离线会话付款确认通知，请验证你的应用程序已[配置 Stripe webhook](#handling-stripe-webhooks)，并在你的 Stripe 控制台中启用了 `invoice.payment_action_required` webhook。此外，你的 `Billable` 模型还应使用 Laravel 的 `Illuminate\Notifications\Notifiable` Trait。

> [!WARNING]
> 即使客户是手动进行需要额外确认的付款，通知也仍会被发送。遗憾的是，Stripe 无法得知该付款是手动完成还是“离线会话（off-session）”进行的。不过，如果客户在已经确认付款后再次访问付款页面，他们只会看到一条“付款成功（Payment Successful）”消息。客户不会被允许意外地对同一笔付款确认两次而导致重复扣款。

<a id="stripe-sdk" name="stripe-sdk"></a>
## Stripe SDK

Cashier 的许多对象都是 Stripe SDK 对象的包装器。如果你想直接与 Stripe 对象交互，可以方便地使用 `asStripe` 方法检索它们：

```php
$stripeSubscription = $subscription->asStripeSubscription();

$stripeSubscription->application_fee_percent = 5;

$stripeSubscription->save();
```

你也可以使用 `updateStripeSubscription` 方法直接更新 Stripe 订阅：

```php
$subscription->updateStripeSubscription(['application_fee_percent' => 5]);
```

如果你想直接使用 `Stripe\StripeClient` 客户端，可以调用 `Cashier` 类上的 `stripe` 方法。例如，你可以使用此方法访问 `StripeClient` 实例并从你的 Stripe 账户中检索价格列表：

```php
use Laravel\Cashier\Cashier;

$prices = Cashier::stripe()->prices->all();
```

<a id="testing" name="testing"></a>
## 测试

在测试使用 Cashier 的应用程序时，你可以模拟对 Stripe API 的实际 HTTP 请求；但是，这需要你部分重新实现 Cashier 自身的行为。因此，我们建议允许你的测试直接请求实际的 Stripe API。虽然这样做速度较慢，但它能让你对应用程序按预期工作更有信心，并且任何较慢的测试都可以放入各自独立的 Pest / PHPUnit 测试组中。

测试时请记住，Cashier 本身已经拥有一套出色的测试套件，因此你应该只专注于测试自己应用程序的订阅和付款流程，而不是 Cashier 的每一个底层行为。

首先，将 Stripe 密钥的**测试（testing）**版本添加到你的 `phpunit.xml` 文件中：

```xml
<env name="STRIPE_SECRET" value="sk_test_<your-key>"/>
```

现在，每当你在测试期间与 Cashier 交互时，它都会向你的 Stripe 测试环境发送实际的 API 请求。为了方便起见，你应该在 Stripe 测试账户中预先填充测试期间可能会用到的订阅 / 价格。

> [!NOTE]
> 为了测试各种计费场景（例如信用卡被拒和付款失败），你可以使用 Stripe 提供的大量[测试卡号和令牌（token）](https://stripe.com/docs/testing)。
