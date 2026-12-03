# 升级指南

- [从 12.x 升级到 13.0](#upgrade-13.0)
    - [使用 AI 升级](#upgrading-using-ai)

<a id="high-impact-changes" name="high-impact-changes"></a>
## 高影响变更

<div class="content-list" markdown="1">

- [更新依赖](#updating-dependencies)
- [更新 Laravel 安装器](#updating-the-laravel-installer)
- [请求伪造防护](#request-forgery-protection)

</div>

<a id="medium-impact-changes" name="medium-impact-changes"></a>
## 中等影响变更

<div class="content-list" markdown="1">

- [缓存 `serializable_classes` 配置](#cache-serializable_classes-configuration)
- [在 MySQL 或 MariaDB 中使用数据库 `upsert`](#database-upsert-mariadb-mysql)

</div>

<a id="low-impact-changes" name="low-impact-changes"></a>
## 低影响变更

<div class="content-list" markdown="1">

- [缓存前缀与 Session Cookie 名称](#cache-prefixes-and-session-cookie-names)
- [集合模型序列化会恢复预加载的关联](#collection-model-serialization-restores-eager-loaded-relations)
- [`Container::call` 与可空类参数默认值](#containercall-and-nullable-class-defaults)
- [域名路由注册优先级](#domain-route-registration-precedence)
- [嵌套 Where 条件中的全局作用域移除](#global-scope-removal-in-nested-where-conditions)
- [`JobAttempted` 事件异常载荷](#jobattempted-event-exception-payload)
- [Manager `extend` 回调绑定](#manager-extend-callback-binding)
- [带有 `JOIN`、`ORDER BY` 和 `LIMIT` 的 MySQL `DELETE` 查询](#mysql-delete-queries-with-join-order-by-and-limit)
- [分页 Bootstrap 视图名称](#pagination-bootstrap-view-names)
- [多态中间表名称生成](#polymorphic-pivot-table-name-generation)
- [`QueueBusy` 事件属性重命名](#queuebusy-event-property-rename)
- [Session `serialization` 配置](#session-serialization-configuration)
- [测试之间重置 `Str` 工厂](#str-factories-reset-between-tests)

</div>

<a id="upgrade-13.0" name="upgrade-13.0"></a>
## 从 12.x 升级到 13.0

#### 预计升级时间：10 分钟

> [!NOTE]
> 我们尽力记录了所有可能产生破坏性的变更。由于其中部分破坏性变更位于框架较为冷门的区域，因此实际影响你应用的可能只是其中一小部分。为了节省时间，你可以使用 [Shift](https://laravelshift.com)。Shift 是一个由社区维护的、用于自动化 Laravel 升级的服务。

<a id="upgrading-using-ai" name="upgrading-using-ai"></a>
### 使用 AI 升级

你可以使用 [Laravel Boost](https://github.com/laravel/boost) 自动完成升级。Boost 是一个官方第一方 MCP 服务器，能为你的 AI 助手提供引导式升级提示词——在任意 Laravel 12 应用中安装后，即可在 Claude Code、Cursor、OpenCode、Gemini 或 VS Code 中使用 `/upgrade-laravel-v13` 斜杠命令开始升级至 Laravel 13。该命令需要 Laravel Boost `^2.0`。

<a id="updating-dependencies" name="updating-dependencies"></a>
### 更新依赖

**影响可能性：高**

你应该在应用的 `composer.json` 文件中更新以下依赖：

<div class="content-list" markdown="1">

- 将 `laravel/framework` 更新至 `^13.0`
- 将 `laravel/boost` 更新至 `^2.0`
- 将 `laravel/tinker` 更新至 `^3.0`
- 将 `phpunit/phpunit` 更新至 `^12.0`
- 将 `pestphp/pest` 更新至 `^4.0`

</div>

<a id="updating-the-laravel-installer" name="updating-the-laravel-installer"></a>
### 更新 Laravel 安装器

如果你使用 Laravel 安装器 CLI 工具来创建新的 Laravel 应用，则应更新已安装的 Laravel 安装器以兼容 Laravel 13.x。

如果你是通过 `composer global require` 安装的 Laravel 安装器，可以使用 `composer global update` 进行更新：

```shell
composer global update laravel/installer
```

或者，如果你使用的是 [Laravel Herd](https://herd.laravel.com) 内置的 Laravel 安装器，则应将 Herd 更新到最新版本。

<a id="cache" name="cache"></a>
### 缓存

<a id="cache-prefixes-and-session-cookie-names" name="cache-prefixes-and-session-cookie-names"></a>
#### 缓存前缀与 Session Cookie 名称

**影响可能性：低**

Laravel 默认的缓存与 Redis 键前缀现在使用连字符后缀。

在大多数应用中此变更不会生效，因为应用级配置文件通常已经定义了这些值。该变更主要影响那些在缺少对应应用配置项时依赖框架级默认回退配置的应用。

如果你的应用依赖这些自动生成的默认值，升级后缓存键和 Session Cookie 名称可能会发生变化：

```php
// Laravel <= 12.x
Str::slug((string) env('APP_NAME', 'laravel'), '_').'_cache_';
Str::slug((string) env('APP_NAME', 'laravel'), '_').'_database_';
Str::slug((string) env('APP_NAME', 'laravel'), '_').'_session';

// Laravel >= 13.x
Str::slug((string) env('APP_NAME', 'laravel')).'-cache-';
Str::slug((string) env('APP_NAME', 'laravel')).'-database-';
Str::slug((string) env('APP_NAME', 'laravel')).'-session';
```

如需保留原有行为，请在环境变量中显式配置 `CACHE_PREFIX`、`REDIS_PREFIX` 和 `SESSION_COOKIE`。

<a id="store-and-repository-contracts-touch" name="store-and-repository-contracts-touch"></a>
#### `Store` 与 `Repository` 契约：`touch`

**影响可能性：极低**

缓存契约现在新增了用于延长缓存项 TTL 的 `touch` 方法。如果你维护自定义的缓存存储实现，应当添加该方法：

```php
// Illuminate\Contracts\Cache\Store
public function touch($key, $seconds);
```

<a id="cache-serializable_classes-configuration" name="cache-serializable_classes-configuration"></a>
#### 缓存 `serializable_classes` 配置

**影响可能性：中**

默认的应用 `cache` 配置现在包含一个默认值为 `false` 的 `serializable_classes` 选项。这强化了缓存反序列化行为，有助于在应用的 `APP_KEY` 泄露时防范 PHP 反序列化利用链（gadget chain）攻击。如果你的应用确实需要在缓存中存储 PHP 对象，应当显式列出允许反序列化的类：

```php
'serializable_classes' => [
    App\Data\CachedDashboardStats::class,
    App\Support\CachedPricingSnapshot::class,
],
```

如果你的应用此前依赖于对任意缓存对象进行反序列化，则需要将相关用法迁移到显式类白名单，或改用非对象类型的缓存载荷（例如数组）。

<a id="container" name="container"></a>
### 容器

<a id="containercall-and-nullable-class-defaults" name="containercall-and-nullable-class-defaults"></a>
#### `Container::call` 与可空类参数默认值

**影响可能性：低**

当不存在对应绑定时，`Container::call` 现在会遵循可空类参数的默认值，这与 Laravel 12 中引入的构造函数注入行为一致：

```php
$container->call(function (?Carbon $date = null) {
    return $date;
});

// Laravel <= 12.x: Carbon instance
// Laravel >= 13.x: null
```

如果你的方法调用注入逻辑依赖于此前的行为，你可能需要进行相应更新。

<a id="contracts" name="contracts"></a>
### 契约

<a id="dispatcher-contract-dispatchafterresponse" name="dispatcher-contract-dispatchafterresponse"></a>
#### `Dispatcher` 契约：`dispatchAfterResponse`

**影响可能性：极低**

`Illuminate\Contracts\Bus\Dispatcher` 契约现在包含 `dispatchAfterResponse($command, $handler = null)` 方法。

如果你维护了自定义的分发器（dispatcher）实现，请将该方法添加到你的类中。

<a id="responsefactory-contract-eventstream" name="responsefactory-contract-eventstream"></a>
#### `ResponseFactory` 契约：`eventStream`

**影响可能性：极低**

`Illuminate\Contracts\Routing\ResponseFactory` 契约现在包含 `eventStream` 方法签名。

如果你维护了该契约的自定义实现，应当添加此方法。

<a id="mustverifyemail-contract-markemailasunverified" name="mustverifyemail-contract-markemailasunverified"></a>
#### `MustVerifyEmail` 契约：`markEmailAsUnverified`

**影响可能性：极低**

`Illuminate\Contracts\Auth\MustVerifyEmail` 契约现在包含 `markEmailAsUnverified()` 方法。

如果你提供了该契约的自定义实现，请添加此方法以保持兼容。

<a id="database" name="database"></a>
### 数据库

<a id="database-upsert-mariadb-mysql" name="database-upsert-mariadb-mysql"></a>
#### 在 MySQL 或 MariaDB 中使用数据库 `upsert`

**影响可能性：中**

Laravel 现在会校验调用方是否为 `uniqueBy` 提供了非空值，并在为空时抛出 `InvalidArgumentException`，而不再生成无效的 SQL。

尽管 MariaDB 和 MySQL 数据库驱动会忽略 `uniqueBy` 的值并始终使用表的主键和唯一索引来检测现有记录，但该校验仍然适用。如果 `uniqueBy` 为空，将会抛出 `InvalidArgumentException`。

<a id="mysql-delete-queries-with-join-order-by-and-limit" name="mysql-delete-queries-with-join-order-by-and-limit"></a>
#### 带有 `JOIN`、`ORDER BY` 和 `LIMIT` 的 MySQL `DELETE` 查询

**影响可能性：低**

Laravel 现在会针对 MySQL 语法编译包含 `ORDER BY` 和 `LIMIT` 的完整 `DELETE ... JOIN` 查询。

在之前的版本中，带连接的删除查询上的 `ORDER BY` / `LIMIT` 子句可能会被静默忽略。在 Laravel 13 中，这些子句会被包含在生成的 SQL 中。因此，不支持该语法的数据库引擎（MySQL 以及 11.8.1 之前的 MariaDB）现在可能会抛出 `QueryException`，而不是执行无限制的删除操作。

<a id="eloquent" name="eloquent"></a>
### Eloquent

<a id="model-booting-and-nested-instantiation" name="model-booting-and-nested-instantiation"></a>
#### 模型引导与嵌套实例化

**影响可能性：极低**

现在禁止在模型仍在引导（booting）的过程中创建该模型的新实例，否则将抛出 `LogicException`。

这会影响在模型的 `boot` 方法或 Trait 的 `boot*` 方法内部实例化模型的代码：

```php
protected static function boot()
{
    parent::boot();

    // No longer allowed during booting...
    (new static())->getTable();
}
```

请将此类逻辑移至引导周期之外，以避免嵌套引导。

<a id="polymorphic-pivot-table-name-generation" name="polymorphic-pivot-table-name-generation"></a>
#### 多态中间表名称生成

**影响可能性：低**

当使用自定义中间表模型类为多态中间表模型推断表名时，Laravel 现在会生成复数形式的名称。

如果你的应用依赖于此前为多态中间表推断出的单数名称，并且使用了自定义中间表类，则应在你的中间表模型上显式定义表名。

<a id="collection-model-serialization-restores-eager-loaded-relations" name="collection-model-serialization-restores-eager-loaded-relations"></a>
#### 集合模型序列化会恢复预加载的关联

**影响可能性：低**

当 Eloquent 模型集合被序列化并恢复（例如在队列任务中）时，集合中各模型的预加载关联现在也会被一并恢复。

如果你的代码依赖于反序列化后不存在这些关联，你可能需要调整相关逻辑。

<a id="http-client" name="http-client"></a>
### HTTP 客户端

<a id="http-client-response-throw-and-throwif-signatures" name="http-client-response-throw-and-throwif-signatures"></a>
#### HTTP 客户端 `Response::throw` 与 `throwIf` 方法签名

**影响可能性：极低**

HTTP 客户端的响应方法现在会在方法签名中声明其回调参数：

```php
public function throw($callback = null);
public function throwIf($condition, $callback = null);
```

如果你在自定义响应类中重写了这些方法，请确保你的方法签名与之兼容。

<a id="notifications" name="notifications"></a>
### 通知

<a id="default-password-reset-subject" name="default-password-reset-subject"></a>
#### 默认密码重置邮件主题

**影响可能性：极低**

Laravel 默认的密码重置邮件主题已变更：

```text
// Laravel <= 12.x
Reset Password Notification

// Laravel >= 13.x
Reset your password
```

如果你的测试、断言或自定义翻译覆盖依赖于之前的默认字符串，请做相应更新。

<a id="queued-notifications-and-missing-models" name="queued-notifications-and-missing-models"></a>
#### 队列通知与缺失模型

**影响可能性：极低**

队列通知现在会遵循通知类上定义的 `#[DeleteWhenMissingModels]` 特性（Attribute）和 `$deleteWhenMissingModels` 属性。

在之前的版本中，即使你期望它们被自动删除，缺失的模型仍可能导致队列通知任务执行失败。

<a id="queue" name="queue"></a>
### 队列
<a id="jobattempted-event-exception-payload" name="jobattempted-event-exception-payload"></a>
#### `JobAttempted` 事件的异常负载

**影响可能性：低**

`Illuminate\Queue\Events\JobAttempted` 事件现在通过 `$exception` 暴露异常对象（或 `null`），取代了之前的布尔属性 `$exceptionOccurred`：

```php
// Laravel <= 12.x
$event->exceptionOccurred;

// Laravel >= 13.x
$event->exception;
```

如果你监听了该事件，请相应更新你的监听器代码。

<a id="queuebusy-event-property-rename" name="queuebusy-event-property-rename"></a>
#### `QueueBusy` 事件属性重命名

**影响可能性：低**

`Illuminate\Queue\Events\QueueBusy` 事件的 `$connection` 属性已重命名为 `$connectionName`，以与其他队列事件保持一致。

如果你的监听器引用了 `$connection`，请将其更新为 `$connectionName`。

<a id="queue-contract-method-additions" name="queue-contract-method-additions"></a>
#### `Queue` 契约新增方法

**影响可能性：极低**

`Illuminate\Contracts\Queue\Queue` 契约现在包含此前仅在文档注释（docblocks）中声明的队列大小检查方法。

如果你维护着该契约的自定义队列驱动实现，请为以下方法添加实现：

<div class="content-list" markdown="1">

- `pendingSize`
- `delayedSize`
- `reservedSize`
- `creationTimeOfOldestPendingJob`

</div>

<a id="routing" name="routing"></a>
### 路由

<a id="domain-route-registration-precedence" name="domain-route-registration-precedence"></a>
#### 域名路由注册优先级

**影响可能性：低**

在路由匹配中，显式指定域名的路由现在优先于非域名路由。

这使得即使非域名路由注册得更早，通配子域名路由也能保持一致的行为。如果你的应用依赖于此前域名路由与非域名路由之间的注册优先级，请检查路由匹配行为。

<a id="session" name="session"></a>
### Session

<a id="session-serialization-configuration" name="session-serialization-configuration"></a>
#### Session `serialization` 配置

**影响可能性：低**

为帮助防范 PHP 反序列化 gadget 链攻击，默认应用骨架现在在 `config/session.php` 文件中将 Session 的 `serialization` 选项设置为 `json`。

如果你正在升级现有应用并将配置文件与 Laravel 13 骨架同步，将该值从 `php` 更新为 `json` 将会使所有活跃用户的 Session 失效。

如果你希望在升级期间无缝保留活跃的 Session，应确保该值保持为 `php`。不过，如果你的应用不在 Session 中存储 PHP 对象，并且可以接受要求用户重新认证，我们建议将该值更新为 `json` 以提高安全性。

<a id="scheduling" name="scheduling"></a>
### 任务调度

<a id="withscheduling-registration-timing" name="withscheduling-registration-timing"></a>
#### `withScheduling` 注册时机

**影响可能性：极低**

通过 `ApplicationBuilder::withScheduling()` 注册的调度任务现在会延迟到 `Schedule` 被解析时才执行注册。

如果你的应用依赖于在引导启动期间立即注册调度任务的时机，你可能需要调整相关逻辑。

<a id="security" name="security"></a>
### 安全性

<a id="request-forgery-protection" name="request-forgery-protection"></a>
#### 请求伪造防护

**影响可能性：高**

Laravel 的 CSRF 中间件已从 `VerifyCsrfToken` 重命名为 `PreventRequestForgery`，并且现在包含使用 `Sec-Fetch-Site` 请求头的请求来源验证。

`VerifyCsrfToken` 和 `ValidateCsrfToken` 仍作为已弃用的别名保留，但直接引用应更新为 `PreventRequestForgery`，尤其是在测试或路由定义中排除该中间件时：

```php
use Illuminate\Foundation\Http\Middleware\PreventRequestForgery;
use Illuminate\Foundation\Http\Middleware\VerifyCsrfToken;

// Laravel <= 12.x
->withoutMiddleware([VerifyCsrfToken::class]);

// Laravel >= 13.x
->withoutMiddleware([PreventRequestForgery::class]);
```

中间件配置 API 现在也提供了 `preventRequestForgery(...)`。

<a id="support" name="support"></a>
### Support

<a id="manager-extend-callback-binding" name="manager-extend-callback-binding"></a>
#### Manager `extend` 回调绑定

**影响可能性：低**

通过 manager 的 `extend` 方法注册的自定义驱动闭包现在会绑定到该 manager 实例。

如果你此前在这些回调中依赖另一个绑定的对象（例如服务提供者实例）作为 `$this`，请使用 `use (...)` 将这些值捕获到闭包中。

<a id="str-factories-reset-between-tests" name="str-factories-reset-between-tests"></a>
#### 测试之间重置 `Str` 工厂

**影响可能性：低**

Laravel 现在会在测试清理阶段重置自定义的 `Str` 工厂。

如果你的测试依赖于自定义的 UUID / ULID / 随机字符串工厂在测试方法之间持续保留，应在每个相关测试或 setup 钩子中重新设置它们。

<a id="jsfrom-uses-unescaped-unicode-by-default" name="jsfrom-uses-unescaped-unicode-by-default"></a>
#### `Js::from` 默认使用不转义的 Unicode

**影响可能性：极低**

`Illuminate\Support\Js::from` 现在默认使用 `JSON_UNESCAPED_UNICODE`。

如果你的测试或前端输出比对依赖于转义后的 Unicode 序列（例如 `\u00e8`），请更新你的断言预期。

<a id="utilities" name="utilities"></a>
### 实用工具

<a id="symfony-polyfill" name="symfony-polyfill"></a>
#### Symfony PHP 8.5 Polyfill 与全局函数冲突

**影响可能性：低**

Laravel 13 引入了对 `symfony/polyfill-php85` 的依赖。在低于 8.5 的 PHP 版本中，如果 `array_first()` 和 `array_last()` 等全局函数在引导启动早期尚未定义，该 polyfill 将会定义这些全局函数。

这些函数可能会与使用相同名称的旧版辅助函数包（如 `laravel/helpers`）或自定义全局辅助函数发生冲突。例如，历史上的 `array_first()` 辅助函数接受一个回调以返回第一个匹配的元素，而 polyfill 版本仅返回数组的第一个元素。

为避免冲突并确保在不同 PHP 版本间行为一致，你应该优先使用 `Illuminate\Support\Arr` 方法：

```php
use Illuminate\Support\Arr;

Arr::first($array, function ($value) {
  return /* condition */;
});
```

<a id="views" name="views"></a>
### 视图

<a id="pagination-bootstrap-view-names" name="pagination-bootstrap-view-names"></a>
#### 分页 Bootstrap 视图名称

**影响可能性：低**

Bootstrap 3 默认分页的内部视图名称现在已显式指定：

```text
// Laravel <= 12.x
pagination::default
pagination::simple-default

// Laravel >= 13.x
pagination::bootstrap-3
pagination::simple-bootstrap-3
```

如果你的应用直接引用了旧的分页视图名称，请更新这些引用。

<a id="eloquent-global-scopes" name="eloquent-global-scopes"></a>
### Eloquent 全局作用域

<a id="global-scope-removal-in-nested-where-conditions" name="global-scope-removal-in-nested-where-conditions"></a>
#### 在嵌套 Where 条件中移除全局作用域

**影响可能性：低**

在嵌套 `where` 闭包内部移除的全局作用域现在会应用于整个查询。在之前的版本中，Laravel 会静默忽略这些移除操作，并仍将该作用域应用于外层查询。这会影响传递给 `where`、`orWhere`、`whereNot` 和 `orWhereNot` 且调用了 `withoutGlobalScope`、`withoutGlobalScopes` 或移除全局作用域的局部作用域（例如 `onlyTrashed`）的闭包：

```php
User::where(function ($query) {
    $query->withoutGlobalScope('active');
})->get();

// Laravel <= 12.x: the "active" scope is still applied
// Laravel >= 13.x: the "active" scope is removed from the entire query
```

由于该作用域不再应用于外层查询，这些查询现在可能会返回此前被排除的记录。如果你的应用依赖于旧行为，请从嵌套闭包中移除作用域移除调用。如果你本意就是移除该作用域，请改为在外层查询构造器上调用，例如 `User::withoutGlobalScope('active')->where(...)`。

<a id="miscellaneous" name="miscellaneous"></a>
### 其他

我们也鼓励你查看 `laravel/laravel` [GitHub 仓库](https://github.com/laravel/laravel) 中的变更。虽然其中许多变更并非必需，但你可能希望保持应用中的这些文件与之一致。本升级指南将涵盖其中部分变更，但配置文件或注释的修改等其他变更则不会一一列出。你可以通过 [GitHub 对比工具](https://github.com/laravel/laravel/compare/12.x...13.x) 轻松查看这些变更，并选择对你有用的更新。
