# 加密

- [简介](#introduction)
- [配置](#configuration)
    - [优雅地轮换加密密钥](#gracefully-rotating-encryption-keys)
- [使用加密器](#using-the-encrypter)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的加密服务提供了一个简单、便捷的接口，用于通过 OpenSSL 使用 AES-256 和 AES-128 加密算法对文本进行加密和解密。Laravel 所有加密后的值都会使用消息认证码（MAC）进行签名，以确保其底层值在加密后无法被修改或篡改。

<a id="configuration" name="configuration"></a>
## 配置

在使用 Laravel 加密器之前，你必须在 `config/app.php` 配置文件中设置 `key` 配置项。该配置值由 `APP_KEY` 环境变量驱动。你应该使用 `php artisan key:generate` 命令来生成该变量的值，因为 `key:generate` 命令会使用 PHP 的安全随机字节生成器为你的应用构建一个加密安全的密钥。通常情况下，`APP_KEY` 环境变量的值会在 [安装 Laravel](/php/docs/13.x/installation) 时自动为你生成。

<a id="gracefully-rotating-encryption-keys" name="gracefully-rotating-encryption-keys"></a>
### 优雅地轮换加密密钥

如果你更改了应用的加密密钥，所有已认证用户的会话都将从你的应用中退出登录。这是因为包括会话 Cookie 在内的每个 Cookie 都由 Laravel 加密。此外，任何使用先前加密密钥加密的数据也将无法再解密。

为了缓解这一问题，Laravel 允许你在应用的 `APP_PREVIOUS_KEYS` 环境变量中列出先前的加密密钥。该变量可以包含以逗号分隔的所有先前加密密钥列表：

```ini
APP_KEY="base64:J63qRTDLub5NuZvP+kb8YIorGS6qFYHKVo6u7179stY="
APP_PREVIOUS_KEYS="base64:2nLsGFGzyoae2ax3EF2Lyq/hH6QghBGLIq5uL+Gp8/w="
```

当你设置了此环境变量后，Laravel 在加密值时仍会始终使用“当前”加密密钥。但在解密值时，Laravel 会先尝试当前密钥；如果使用当前密钥解密失败，Laravel 会依次尝试所有先前的密钥，直到其中一个密钥能够成功解密该值为止。

这种优雅的解密方式可以让用户即使在你的加密密钥发生轮换时，也能不间断地继续使用你的应用。

<a id="using-the-encrypter" name="using-the-encrypter"></a>
## 使用加密器

<a id="encrypting-a-value" name="encrypting-a-value"></a>
#### 加密值

你可以使用 `Crypt` 门面提供的 `encryptString` 方法来加密值。所有加密值均使用 OpenSSL 和 AES-256-CBC 加密算法进行加密。此外，所有加密值都会使用消息认证码（MAC）进行签名。集成的消息认证码将防止解密任何被恶意用户篡改的值：

```php
<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Crypt;

class DigitalOceanTokenController extends Controller
{
    /**
     * Store a DigitalOcean API token for the user.
     */
    public function store(Request $request): RedirectResponse
    {
        $request->user()->fill([
            'token' => Crypt::encryptString($request->token),
        ])->save();

        return redirect('/secrets');
    }
}
```

<a id="decrypting-a-value" name="decrypting-a-value"></a>
#### 解密值

你可以使用 `Crypt` 门面提供的 `decryptString` 方法来解密值。如果该值无法正常解密（例如消息认证码无效时），将会抛出 `Illuminate\Contracts\Encryption\DecryptException` 异常：

```php
use Illuminate\Contracts\Encryption\DecryptException;
use Illuminate\Support\Facades\Crypt;

try {
    $decrypted = Crypt::decryptString($encryptedValue);
} catch (DecryptException $e) {
    // ...
}
```
