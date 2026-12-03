# 哈希

- [简介](#introduction)
- [配置](#configuration)
- [基本用法](#basic-usage)
    - [密码哈希](#hashing-passwords)
    - [验证密码与哈希值是否匹配](#verifying-that-a-password-matches-a-hash)
    - [判断密码是否需要重新哈希](#determining-if-a-password-needs-to-be-rehashed)
- [哈希算法验证](#hash-algorithm-verification)

<a id="introduction" name="introduction"></a>
## 简介

Laravel `Hash` [门面](/php/docs/13.x/facades) 为存储用户密码提供了安全的 Bcrypt 和 Argon2 哈希。如果你使用了某个 [Laravel 应用入门套件](/php/docs/13.x/starter-kits)，默认情况下注册和身份验证都将使用 Bcrypt。

Bcrypt 是进行密码哈希的绝佳选择，因为它的“工作因子（work factor）”是可调的，这意味着随着硬件性能的提升，生成哈希所需的时间也可以相应增加。在哈希密码时，慢反而是好事。算法哈希密码耗时越长，恶意用户生成用于针对应用进行暴力破解的所有可能字符串哈希值“彩虹表”所需的时间就越长。

<a id="configuration" name="configuration"></a>
## 配置

默认情况下，Laravel 在对数据进行哈希时使用 `bcrypt` 哈希驱动。此外，还支持其他几种哈希驱动，包括 [argon](https://en.wikipedia.org/wiki/Argon2) 和 [argon2id](https://en.wikipedia.org/wiki/Argon2)。

你可以使用 `HASH_DRIVER` 环境变量来指定应用的哈希驱动。不过，如果你想自定义 Laravel 哈希驱动的所有选项，应使用 `config:publish` Artisan 命令发布完整的 `hashing` 配置文件：

```shell
php artisan config:publish hashing
```

<a id="basic-usage" name="basic-usage"></a>
## 基本用法

<a id="hashing-passwords" name="hashing-passwords"></a>
### 密码哈希

你可以通过调用 `Hash` 门面上的 `make` 方法来对密码进行哈希：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;

class PasswordController extends Controller
{
    /**
     * Update the password for the user.
     */
    public function update(Request $request): RedirectResponse
    {
        // Validate the new password length...

        $request->user()->fill([
            'password' => Hash::make($request->newPassword)
        ])->save();

        return redirect('/profile');
    }
}
```

<a id="adjusting-the-bcrypt-work-factor" name="adjusting-the-bcrypt-work-factor"></a>
#### 调整 Bcrypt 工作因子

如果你使用的是 Bcrypt 算法，`make` 方法允许你使用 `rounds` 选项来管理该算法的工作因子；不过，Laravel 管理的默认工作因子对大多数应用来说已经足够：

```php
$hashed = Hash::make('password', [
    'rounds' => 12,
]);
```

<a id="adjusting-the-argon2-work-factor" name="adjusting-the-argon2-work-factor"></a>
#### 调整 Argon2 工作因子

如果你使用的是 Argon2 算法，`make` 方法允许你使用 `memory`、`time` 和 `threads` 选项来管理该算法的工作因子；不过，Laravel 管理的默认值对大多数应用来说已经足够：

```php
$hashed = Hash::make('password', [
    'memory' => 1024,
    'time' => 2,
    'threads' => 2,
]);
```

> [!NOTE]
> 有关这些选项的更多信息，请参阅 [关于 Argon 哈希的 PHP 官方文档](https://secure.php.net/manual/en/function.password-hash.php)。

<a id="verifying-that-a-password-matches-a-hash" name="verifying-that-a-password-matches-a-hash"></a>
### 验证密码与哈希值是否匹配

`Hash` 门面提供的 `check` 方法允许你验证给定的明文字符串是否与给定的哈希值相对应：

```php
if (Hash::check('plain-text', $hashedPassword)) {
    // The passwords match...
}
```

<a id="determining-if-a-password-needs-to-be-rehashed" name="determining-if-a-password-needs-to-be-rehashed"></a>
### 判断密码是否需要重新哈希

`Hash` 门面提供的 `needsRehash` 方法允许你判断自密码哈希以来，哈希器所使用的工作因子是否发生了变化。有些应用会选择在身份验证过程中执行此检查：

```php
if (Hash::needsRehash($hashed)) {
    $hashed = Hash::make('plain-text');
}
```

<a id="hash-algorithm-verification" name="hash-algorithm-verification"></a>
## 哈希算法验证

为了防止哈希算法被篡改，Laravel 的 `Hash::check` 方法会首先验证给定的哈希值是否是由应用所选定的哈希算法生成的。如果算法不一致，将会抛出 `RuntimeException` 异常。

对于大多数应用来说，这是预期的行为，因为哈希算法通常不会改变，而不同的算法可能是恶意攻击的信号。不过，如果你需要在应用中支持多种哈希算法（例如从一种算法迁移到另一种算法时），可以通过将 `HASH_VERIFY` 环境变量设置为 `false` 来禁用哈希算法验证：

```ini
HASH_VERIFY=false
```
