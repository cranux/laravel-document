# 服务容器

- [简介](#introduction)
- [注册服务](#registering-services)
    - [在 `src/app.rs` 中注册服务](#registering-services-in-app)
    - [每次构建全新的服务](#building-a-fresh-service-each-time)
    - [依赖其他服务](#depending-on-other-services)
    - [Trait 契约](#trait-contracts)
    - [替换服务](#replacing-a-service)
    - [使用属性注册服务](#service-functions)
- [使用服务](#using-services)
    - [在处理器中](#in-handlers)
    - [在其他任意位置](#anywhere-else)
    - [在应用启动时](#when-the-application-boots)
- [单例与共享状态](#services-are-shared)

<a id="introduction" name="introduction"></a>
## 简介

大多数应用都会有一些只需构建一次即可随处使用的值：例如支付服务商的客户端、知晓税率的计算器，或者从数据库加载的配置缓存。在每个处理器中都重新构建一次既浪费资源，而通过每个函数层层传递又十分繁琐。服务容器正是用来存放这类值的。你只需注册一次服务，Laravel 会在首次需要它时将其构建出来，此后每个按类型请求该服务的处理器都会获得同一个实例。

许多 Rust 框架会将共享值存放在单个应用状态结构体中（例如 Axum 的 `State`），然后每个处理器都完整接收该结构体。而 Laravel 则是独立注册每项服务。处理器只需请求自己用到的服务，例如 `Inject<Stripe>`，而没有任何地方请求的服务则永远不会被构建。

接收 `Inject<Stripe>` 的处理器无需关心 API 密钥来自何处，也无需知道客户端是如何构建的。在测试中，你还可以将该[服务替换](/rust/docs/0.x/testing#swapping-services)为模拟实现，而无需修改处理器本身。

Laravel 会注册其自身的服务（例如数据库、缓存和邮件发送器），你可以通过诸如 `laravel::mail::to(..)` 之类的辅助函数来访问它们。而服务容器则主要供你用来管理应用自行添加的服务。

请将服务容器保留给那些持有配置、外部客户端、共享状态，或者你希望在测试中替换的 [Trait 契约](#trait-contracts)的类型。无状态的领域逻辑（例如下单或生成导出数据）不需要将空结构体注册为单例。相反，你可以直接在 `src/orders.rs` 等模块中编写普通的 `pub async fn` 函数，并在其中直接调用你的模型、诸如 `laravel::mail::to(..)` 之类的辅助函数，或 [`laravel::resolve`](#anywhere-else)。

<a id="registering-services" name="registering-services"></a>
## 注册服务

假设你的应用通过 Stripe 进行银行卡收款。该客户端需要你的 Stripe 密钥，而密钥由一个[配置节](/rust/docs/0.x/configuration#your-own-config-sections)从环境变量中读取。以下文件定义了该客户端及其配置节：

```rust
// src/services/stripe.rs
use laravel::config::Section;
use laravel::http::client;

#[derive(Clone, Section)]
pub struct StripeConfig {
    #[env("STRIPE_KEY", required)]
    pub key: String,
}

pub struct Stripe {
    key: String,
}

impl Stripe {
    pub fn new(key: &str) -> Self {
        Self { key: key.to_owned() }
    }

    pub async fn charge(&self, cents: u64) -> laravel::Result<()> {
        client::post("https://api.stripe.com/v1/payment_intents")
            .token(&self.key)
            .form([("amount", cents.to_string()), ("currency", "usd".to_owned())])
            .await?;

        Ok(())
    }
}
```

<a id="registering-services-in-app" name="registering-services-in-app"></a>
### 在 `src/app.rs` 中注册服务

在 `src/app.rs` 中使用 `with_services` 注册该服务。`singleton` 会注册一个异步工厂，该工厂会在首次有代码请求该服务时运行：

```rust
// src/app.rs
use laravel::Application;
use laravel::foundation::ApplicationBuilder;

use crate::services::stripe::{Stripe, StripeConfig};

pub fn configure() -> ApplicationBuilder {
    Application::configure().with_services(|app| {
        app.singleton(async |app| {
            let key = &app.config().section::<StripeConfig>().key;

            Ok(Stripe::new(key))
        });
    })
}
```

现在，任何处理器都可以接收 `Inject<Stripe>`。工厂函数会接收服务容器作为参数，因此可以通过 `app.config()` 读取你的配置。它返回一个 `laravel::Result`，所以你可以在其中使用 `?`。如果构建失败，请求该服务的代码将收到错误，而下一次请求会重新尝试构建。

当某个服务不需要依赖配置或其他服务时，你可以自行构建它，并使用 `instance` 注册构建完成的值。下面这个 `Pricing` 计算器只需要你的税率：

```rust
// src/app.rs
use crate::services::pricing::Pricing;

app.instance(Pricing::new(0.07));
```

之后处理器就可以接收 `Inject<Pricing>`，方式与通过工厂构建的服务完全相同。如果希望每次请求时都构建一个新的服务实例，请使用 `bind`，详见[每次构建全新的服务](#building-a-fresh-service-each-time)。

> [!NOTE]
> 请直接注册服务类型本身（例如 `Stripe`），而不是 `Arc<Stripe>`。服务容器本身已经会共享同一个实例，且 `Inject<Stripe>` 会按 `Stripe` 类型来查找它。仅在[依赖其他服务](#depending-on-other-services)的服务字段中保留 `Arc<T>`。

<a id="building-a-fresh-service-each-time" name="building-a-fresh-service-each-time"></a>
### 每次构建全新的服务

`singleton` 只构建一个服务实例并在所有请求间共享，这适用于支付客户端或任何在每个请求中行为都相同的服务。当某个服务需要当前请求中的信息（例如租户或已登录用户）时，请改用 `bind` 进行注册。它的工厂会在每次请求该服务时于发起请求的上下文中运行，因此它可以读取该请求的[上下文（Context）值](/rust/docs/0.x/context#adding-to-the-context)。下面的 `TenantReports` 服务就是针对当前请求所属租户构建的：

```rust
// src/app.rs
use laravel::context;

use crate::services::reports::TenantReports;

app.bind(async |_app| {
    let tenant: Option<String> = context::get("tenant");

    Ok(TenantReports::new(tenant))
});
```

对于 [Trait 契约](#trait-contracts)，请使用 `bind_as`。如果想在服务代码所在位置就近注册每次新建的服务，而不是写在 `src/app.rs` 中，可以使用 [`#[bind]` 属性](#service-functions)。

<a id="depending-on-other-services" name="depending-on-other-services"></a>
### 依赖其他服务

服务之间经常需要相互依赖。例如，结账服务需要 Stripe 来处理支付。请将所依赖的其他服务保存在 `Arc<T>` 字段中：

```rust
// src/services/checkout.rs
use std::sync::Arc;

use crate::services::stripe::Stripe;

pub struct Checkout {
    stripe: Arc<Stripe>,
}

impl Checkout {
    pub fn new(stripe: Arc<Stripe>) -> Self {
        Self { stripe }
    }

    pub async fn pay(&self, cents: u64) -> laravel::Result<()> {
        self.stripe.charge(cents).await
    }
}
```

在工厂函数中，从服务容器解析所需的其他服务。`resolve` 会以 `Arc<T>` 的形式返回该服务，刚好可以直接存入字段：

```rust
// src/app.rs
app.singleton(async |app| {
    let stripe = app.resolve::<Stripe>().await?;

    Ok(Checkout::new(stripe))
});
```

`Checkout` 与所有接收 `Inject<Stripe>` 的处理器共享同一个 `Stripe` 实例。

<a id="trait-contracts" name="trait-contracts"></a>
### Trait 契约

有时你希望代码在不指定具体实现的情况下使用某个服务。假设你的应用通过地理编码器（geocoder）查询地址：目前使用的是 Mapbox，但日后可能会迁移到 Google Maps。只要在 Trait 契约下注册该地理编码器，处理器就可以直接请求 `Inject<dyn Geocoder>`。这样一来，切换到 Google Maps 时只需修改一处注册代码，而无需改动任何处理器。

Rust 无法通过 `dyn Trait` 调用 Trait 中的 `async fn` 方法，因此请在你的 `Cargo.toml` 中添加 `async-trait` crate，并在该 Trait 及每个实现上标注 `#[async_trait]`：

```toml
[dependencies]
async-trait = "0.1"
```

定义契约：

```rust
// src/services/geocoder.rs
use async_trait::async_trait;

pub struct Coordinates {
    pub latitude: f64,
    pub longitude: f64,
}

#[async_trait]
pub trait Geocoder: Send + Sync {
    async fn locate(&self, address: &str) -> laravel::Result<Coordinates>;
}
```

接着为 Mapbox 实现该契约：

```rust
// src/services/mapbox.rs
use async_trait::async_trait;
use laravel::config::Section;

use crate::services::geocoder::{Coordinates, Geocoder};

#[derive(Clone, Section)]
pub struct MapboxConfig {
    #[env("MAPBOX_TOKEN", required)]
    pub token: String,
}

pub struct Mapbox {
    token: String,
}

impl Mapbox {
    pub fn new(token: &str) -> Self {
        Self { token: token.to_owned() }
    }
}

#[async_trait]
impl Geocoder for Mapbox {
    async fn locate(&self, address: &str) -> laravel::Result<Coordinates> {
        // Fetch the address's coordinates from Mapbox's API...
    }
}
```

使用 `singleton_as` 注册该服务，其工厂函数会将服务作为 `Arc<dyn Geocoder>` 返回：

```rust
// src/app.rs
use std::sync::Arc;

use crate::services::geocoder::Geocoder;
use crate::services::mapbox::{Mapbox, MapboxConfig};

app.singleton_as(async |app| {
    let token = &app.config().section::<MapboxConfig>().token;

    Ok(Arc::new(Mapbox::new(token)) as Arc<dyn Geocoder>)
});
```

现在，你的处理器可以直接请求该契约，而无需指定 Mapbox 本身。下面这个处理器会在不知晓具体由哪个服务响应的情况下查询地址：

```rust
use laravel::prelude::*;

use crate::services::geocoder::Geocoder;

pub async fn show(geocoder: Inject<dyn Geocoder>) -> laravel::Result<String> {
    let place = geocoder.locate("1600 Pennsylvania Ave NW, Washington, DC").await?;

    Ok(format!("{}, {}", place.latitude, place.longitude))
}
```

要迁移到 Google Maps，只需为 `GoogleMaps` 服务实现 `Geocoder` 并修改注册处，处理器代码无需任何改动。如果你同时也需要注册 `Mapbox` 类型本身，请单独注册该契约：服务容器不会自动绑定结构体所实现的 Trait。对于已经构建好的值，可以使用 `instance_as`。

契约也能让测试更加简单。在测试中，你可以换入一个返回固定坐标的模拟地理编码器，使测试永远不会真正调用 Mapbox，同时 Mapbox 自身也不需要编写任何仅用于测试的代码。测试指南中的[替换服务](/rust/docs/0.x/testing#swapping-services)一节展示了如何通过 `swap_as` 实现这一点。

<a id="replacing-a-service" name="replacing-a-service"></a>
### 替换服务

再次注册同一类型会替换先前的注册。你的应用服务会在所有扩展包的服务之后注册，因此你可以用自己的实现替换扩展包提供的服务，例如来自计费扩展包的 `Stripe` 客户端：

```rust
// src/app.rs
Application::configure().with_services(|app| {
    app.instance(Stripe::new("sk_test_..."));
})
```

<a id="service-functions" name="service-functions"></a>
### 使用属性注册服务

在 `src/app.rs` 中每注册一项服务，都会向该文件增加一个工厂函数，文件可能会因此变得很长。`#[singleton]` 和 `#[bind]` 属性让你可以把服务注册写在对应代码旁边。用 `#[singleton]` 标记一个异步函数，它就会成为其返回服务类型的工厂函数。该函数会像处理器一样以参数形式接收服务所需依赖：配置节使用 `Section<T>`，其他服务使用 `Inject<T>`。

以下函数在 `src/services/stripe.rs` 中注册了相同的 `Stripe` 服务：

```rust
// src/services/stripe.rs
use laravel::container::singleton;

#[singleton]
async fn stripe(config: Section<StripeConfig>) -> laravel::Result<Stripe> {
    Ok(Stripe::new(&config.key))
}
```

如果希望在每次请求时[构建全新的服务](#building-a-fresh-service-each-time)，请改用 `#[bind]`：

```rust
// src/services/reports.rs
use laravel::container::bind;

#[bind]
async fn tenant_reports() -> laravel::Result<TenantReports> {
    Ok(TenantReports::new(laravel::context::get("tenant")))
}
```

Laravel 会自动发现这些服务，因此无需在 `src/app.rs` 中手动注册。它们可以位于任意模块中，只要该模块已被声明即可（例如在 `src/lib.rs` 中使用 `pub mod services;`）。Rust 只会编译已声明的模块，因此 Laravel 无法感知未声明文件中的服务。

如果还要将该服务同时注册到某个 [Trait 契约](#trait-contracts)下，请使用 `as` 指定契约名称。下面这个函数注册了前文提到的 Mapbox 地理编码器，取代了 `src/app.rs` 中的 `singleton_as` 调用：

```rust
// src/services/mapbox.rs
use laravel::container::singleton;

#[singleton(as = dyn Geocoder)]
async fn mapbox(config: Section<MapboxConfig>) -> laravel::Result<Mapbox> {
    Ok(Mapbox::new(&config.token))
}
```

现在，接收 `Inject<dyn Geocoder>` 的处理器和接收 `Inject<Mapbox>` 的处理器将共享同一个实例。

<a id="using-services" name="using-services"></a>
## 使用服务

<a id="in-handlers" name="in-handlers"></a>
### 在处理器中

处理器接收一个 `Inject<T>` 参数，该参数可解引用为对应的服务：

```rust
use laravel::prelude::*;

use crate::services::stripe::Stripe;

pub async fn store(stripe: Inject<Stripe>) -> laravel::Result<Redirect> {
    stripe.charge(2_000).await?;

    Ok(Redirect::back())
}
```

[中间件函数](/rust/docs/0.x/middleware#middleware-arguments)、[任务](/rust/docs/0.x/queues)、[监听器](/rust/docs/0.x/events)以及[控制台命令](/rust/docs/0.x/console)同样以 `Inject<T>` 参数的形式接收服务。

<a id="anywhere-else" name="anywhere-else"></a>
### 在其他任意位置

没有处理器参数的代码（例如定时任务或传给 [`once`](/rust/docs/0.x/context#memoizing-with-once) 的闭包）可以调用 `laravel::resolve`。解析过程可能会构建该服务，因此需要对其进行 `.await`：

```rust
use crate::services::stripe::Stripe;

pub async fn charge_monthly_fee() -> laravel::Result<()> {
    let stripe = laravel::resolve::<Stripe>().await?;

    stripe.charge(1_000).await
}
```

`laravel::resolve` 可以在应用运行的任何位置使用：包括请求、命令、任务、启动钩子以及测试中。

<a id="when-the-application-boots" name="when-the-application-boots"></a>
### 在应用启动时

Laravel 会在某个服务首次被使用时才构建它，而不是在应用启动时构建。如果工厂函数失败（例如对应服务器宕机），第一个需要该服务的请求就会失败。如果希望改在启动时就构建某个服务，可以在 `src/app.rs` 的 `booted` 回调中解析它。该回调会在所有扩展包的服务提供者启动完成后运行一次，如果其中返回错误，则会阻止应用继续启动：

```rust
// src/app.rs
use laravel::Application;

use crate::services::stripe::Stripe;

Application::configure().booted(async |app| {
    app.resolve::<Stripe>().await?;

    Ok(())
})
```
<a id="services-are-shared" name="services-are-shared"></a>
## 单例与共享状态

在应用运行期间，单例会为每一个请求提供服务，而 `Inject<T>` 会像 `Arc` 一样，为每个请求提供它的共享引用。因此，服务的字段只应保存所有请求共享的内容，绝不能保存与单个请求相关的任何信息。相反，请将当前用户及其他针对单次请求的值传递给它的方法：

```rust
// src/services/checkout.rs
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};

use crate::models::User;
use crate::services::stripe::Stripe;

pub struct Checkout {
    stripe: Arc<Stripe>,
    orders: AtomicU64,
}

impl Checkout {
    pub fn new(stripe: Arc<Stripe>) -> Self {
        Self { stripe, orders: AtomicU64::new(0) }
    }

    pub async fn pay(&self, user: &User, cents: u64) -> laravel::Result<()> {
        self.stripe.charge(cents).await?;
        self.orders.fetch_add(1, Ordering::Relaxed);

        tracing::info!(user.id = user.id, cents, "Checkout complete");

        Ok(())
    }
}
```

处理器会传入已登录的用户，这样即使两位顾客在同一时刻结账，也绝不会看到彼此的详情：

```rust
use laravel::prelude::*;

use crate::models::User;
use crate::services::checkout::Checkout;

pub async fn store(
    user: Authenticated<User>,
    checkout: Inject<Checkout>,
) -> laravel::Result<Redirect> {
    checkout.pay(&user, 2_000).await?;

    Ok(Redirect::back())
}
```

`orders` 会跨所有请求统计该服务处理的每一笔订单。`pay` 只持有 `&self`，因此计数采用了 `AtomicU64`，可以通过共享引用进行更新。对于服务在运行过程中会修改的其他数据，请像处理线程间共享的任何值一样，使用 `Mutex`。

> [!NOTE]
> 如果处理器跨越 `.await` 持有一个标准的 `Mutex` 锁，代码将无法通过编译，并且错误会指向对应的路由：“this function can't handle requests”。为该处理器添加 [`#[laravel::routing::debug_handler]`](/rust/docs/0.x/handlers#when-a-function-cant-handle-requests)，编译器就会指出具体是哪个锁。请在 `.await` 之前释放该锁，或者在需要持续持有锁时改用 `tokio::sync::Mutex`。
