# 开发

- [简介](#introduction)
- [在本地运行应用程序](#running-your-application-locally)
    - [验证命令](#verification-commands)
- [管理 Cargo 构建产物与磁盘空间](#managing-cargo-build-artifacts-and-disk-space)
    - [共享构建缓存](#the-shared-build-cache)
    - [更快、更小的开发构建](#faster-smaller-development-builds)
    - [清理构建产物](#cleaning-up-build-artifacts)
    - [保持 Cargo 缓存精简](#keeping-cargo-caches-lean)
- [使用 AI Agent 开发](#developing-with-ai-agents)
    - [项目指令与技能](#project-instructions-and-skills)
    - [与版本匹配的框架文档](#version-matched-framework-documentation)
    - [使用云端 Agent 开发](#developing-with-cloud-agents)

<a id="introduction" name="introduction"></a>
## 简介

在 Laravel for Rust 应用程序上的日常开发主要围绕几个工具展开：用于同时运行服务器、队列工作进程和 Vite 的 `laravel dev`、用于构建和测试后端的 Cargo，以及可以与你协作实现并验证功能的 AI 编码 Agent。由于 Cargo 会从源码编译你的依赖项，一些内置默认配置和使用习惯会对你的迭代速度以及机器可用磁盘空间产生很大影响。

本指南涵盖了你的本地开发工作流、新建的 Laravel 应用程序如何控制 Cargo 构建产物体积，以及如何利用内置的 Agent 指令、技能和云端 Agent 工作流。

<a id="running-your-application-locally" name="running-your-application-locally"></a>
## 在本地运行应用程序

在本地开发应用程序时，你通常希望同时运行 Web 服务器、队列工作进程和 Vite 资源服务器。使用 `laravel dev` 即可同时启动这三者：

```shell
laravel dev
```

在 `laravel dev` 运行期间，保存 `src/`、`Cargo.toml`、`Cargo.lock` 或 `.env` 中的文件会重新构建并重启你的服务器和队列工作进程，并在服务器就绪后刷新浏览器。`resources/` 中的前端修改会通过 Vite 热重载，而 `resources/views/` 中的模板修改会自动重新加载页面。

如果你想单独运行某一个进程（例如在手动重启服务器时保持 Vite 持续运行），可以使用 `package.json` 中的各个独立脚本：

```shell
npm run dev:server
npm run dev:queue
npm run dev:vite
```

你可以在项目内的任意目录中通过 `laravel` CLI 运行应用程序的[控制台命令](/rust/docs/0.x/console)，例如 `laravel migrate` 或 `laravel route:list`。在未安装 `laravel` CLI 的环境中，可以改用 Cargo 来运行命令：

```shell
cargo run -- route:list
```

<a id="websockets" name="websockets"></a>
#### WebSockets

如果你的应用程序通过 WebSockets 广播事件，请在启用 Laravel 的 `reverb` 特性后，在另一个终端中与 `laravel dev` 同时运行本地 Reverb 服务器：

```shell
laravel reverb:start
```

要了解有关配置本地服务器的更多信息，请参阅 [WebSockets 指南](/rust/docs/0.x/websockets)。

<a id="verification-commands" name="verification-commands"></a>
### 验证命令

在发起 Pull Request 或交付更改之前，运行测试套件、代码检查工具和前端检查，以便尽早发现错误：

```shell
cargo test
cargo fmt
cargo clippy --all-targets
npm run types:check
npm run check
```

在迭代开发时，若想只针对单个测试或模块进行测试，可以向 Cargo 传递名称过滤器，例如 `cargo test posts`。要自动修复前端 lint 和格式化问题，请运行 `npm run check:fix`。要了解有关编写功能测试和配置测试数据库的更多信息，请参阅[测试指南](/rust/docs/0.x/testing)。

<a id="managing-cargo-build-artifacts-and-disk-space" name="managing-cargo-build-artifacts-and-disk-space"></a>
## 管理 Cargo 构建产物与磁盘空间

Cargo 会从源码编译依赖图中的每一个 crate，包括框架、数据库驱动和异步运行时。如果你同时开发多个 Laravel 应用程序、在 Git worktree 之间切换，或者在 debug 和 release 构建之间交替切换，编译产物可能会在磁盘上膨胀到数十 GB。新建的 Laravel 应用程序自带两项默认配置，可立即减少这部分空间占用，再配合几个良好的 Cargo 使用习惯，就能让磁盘使用量长期保持可控。

<a id="the-shared-build-cache" name="the-shared-build-cache"></a>
### 共享构建缓存

默认情况下，Cargo 会在每个项目的 `target/` 目录中单独编译一份所有依赖的副本。如果你在同一台机器上构建三个 Laravel 应用程序，Cargo 通常会将整个依赖树分别编译并存储三次。

为避免这种重复，每个新建的 Laravel 应用程序都包含一个 `.cargo/config.toml` 文件，用于将 Cargo 的中间构建目录指向单一的共享位置：

```toml
[build]
build-dir = "{cargo-cache-home}/build/laravel-rust"
```

启用此设置后，Cargo 会将已编译的依赖项和中间产物存储在 Cargo 缓存主目录下的一个共享目录中（在 macOS 和 Linux 上默认为 `~/.cargo/build/laravel-rust`）。每个应用程序自身的 `target/` 目录只保存项目最终的二进制文件，因此体积可以保持很小。

当你创建第二个 Laravel 应用程序，或为功能分支检出一个新的 Git worktree 时，Cargo 会复用已编译好的依赖项。全新构建只需几秒钟即可编译完成你应用程序自身的代码，而不必重新构建整个依赖图并向磁盘再写入 1 GB 甚至更多的数据。

如果你更希望将某个应用程序的构建产物隔离在它自己的 `target/` 目录中，只需从 `.cargo/config.toml` 中删除 `build-dir` 这一行即可。

<a id="faster-smaller-development-builds" name="faster-smaller-development-builds"></a>
### 更快、更小的开发构建

为每个第三方 crate 生成完整的调试符号会显著拖慢开发构建的链接速度，并大幅增加磁盘占用。每个新建应用程序都会在 `Cargo.toml` 中精简调试信息，同时为你自己的代码保留可读的堆栈跟踪：

```toml
[profile.dev]
debug = "line-tables-only"

[profile.dev.package."*"]
debug = false
```

`debug = "line-tables-only"` 会为你应用程序的 panic 和回溯保留文件名与行号，而不会写入完整的变量调试表。为 `[profile.dev.package."*"]` 设置 `debug = false` 则会完全省略第三方 crate 的调试符号。

如果你需要挂载原生调试器（如 `lldb` 或 `gdb`）并检查应用程序内部的局部变量，可以在调试期间将 `debug = "line-tables-only"` 临时改为 `debug = true`，调试完成后再改回来。

<a id="cleaning-up-build-artifacts" name="cleaning-up-build-artifacts"></a>
### 清理构建产物

随着时间的推移，更新 Rust 工具链、升级依赖项或切换功能开关都会在构建缓存中留下旧的编译产物。在删除任何内容之前，可以先预览 `cargo clean` 将会移除哪些文件以及可以回收多少空间：

```shell
cargo clean --dry-run
```

如果只想清除当前应用程序的编译产物，同时保留共享缓存中已编译的依赖项，请传入 `--workspace` 参数：

```shell
cargo clean --workspace
```

如果你曾使用 `cargo build --release` 执行过本地生产构建，并希望在不影响开发构建的情况下回收这部分空间，可以单独清理 release 配置：

```shell
cargo clean --release
```

如果你想同时清空项目的 `target/` 目录以及位于 `~/.cargo/build/laravel-rust` 的整个共享构建缓存，请不带任何参数运行 `cargo clean`：

```shell
cargo clean
```

> [!WARNING]
> 由于 `.cargo/config.toml` 将 `build-dir` 指向 `~/.cargo/build/laravel-rust`，不带任何参数运行 `cargo clean` 会删除你机器上所有 Laravel 应用程序的共享构建缓存。之后任何应用程序的下次构建都将从头重新编译其依赖项。当你只想清理当前项目时，请使用 `cargo clean --workspace`。

<a id="keeping-cargo-caches-lean" name="keeping-cargo-caches-lean"></a>
### 保持 Cargo 缓存精简

以下几个习惯可以避免 Cargo 在数月的工作中逐渐占满你的硬盘：

- **在升级 Rust 后清理共享缓存。** 每次执行 `rustup update` 都会在旧工具链产物的旁边生成一套新的编译产物。在更新 Rust 后运行一次 `cargo clean` 即可立即清除这些过期文件。
- **移除旧的 Rust 工具链。** 如果你在 stable 之外还安装了 nightly 或指定版本的工具链，可以使用 `rustup toolchain list` 查看已安装的工具链，并用 `rustup toolchain remove <name>` 移除不再需要的版本。
- **仅启用你使用的 Cargo 特性。** `Cargo.toml` 中的可选驱动（例如 `database-mysql`、`redis`、`s3` 或 `sqs`）各自都会引入额外的 crate。移除应用程序未使用的特性可以同时缩减编译时间和缓存大小。
- **除非必要，否则避免在本地执行 release 构建。** Release 构建会单独编译一份完整的、经过优化的依赖图副本。本地开发时请依赖开发构建，而在部署时交给 CI 流水线或 [Laravel Cloud](/rust/docs/0.x/deployment#deploying-to-laravel-cloud) 来处理 release 构建。
- **留意 Cargo 的缓存目录。** 除了 `~/.cargo/build/laravel-rust` 之外，Cargo 还会将下载的 crate 压缩包和解压后的源码保存在 `~/.cargo/registry` 中。如果磁盘空间紧张，请检查这两个目录以查看空间主要累积在哪里。

<a id="developing-with-ai-agents" name="developing-with-ai-agents"></a>
## 使用 AI Agent 开发

Laravel 可预测的目录结构、强静态类型以及内置的测试辅助工具，为 AI 编码 Agent 提供了编写地道代码所需的上下文。每个新建的 Laravel 应用程序都包含项目指令和专注的 Agent 技能，用于告知 Agent 文件应放在何处、如何测试应用程序，以及在哪里查阅你当前所安装框架版本的准确文档。
<a id="project-instructions-and-skills" name="project-instructions-and-skills"></a>
### 项目指令与技能

在每个新建应用的根目录下，你都会看到两个指令文件和一个 `.agents/skills/` 目录：

- `AGENTS.md` 为编码 Agent 提供了应用目录结构、验证命令和开发约定的简要概览，包括面向资源的处理器、测试实践以及新代码应放置的位置。
- `CLAUDE.md` 导入了 `@AGENTS.md`，因此无论工具查找哪个文件，读取到的都是同一套指令。
- `.agents/skills/` 包含七个 [Agent Skills](https://agentskills.io)，Agent 在处理应用的特定领域时会按需加载它们：
    - `writing-laravel-rust-apps` 帮助 Agent 定位已安装的框架文档、按领域组织代码、编写精简的 CRUD 处理器和子资源、将可复用的操作函数提取到 `src/actions/` 下，并遵循 Laravel for Rust 的惯用法。
    - `database-and-models` 涵盖 `#[model]` 结构体、类型化的列查询、预加载关联关系、仅向前的数据库迁移、框架表宏，以及将每个模型的策略和工厂保留在同一文件中的规范。
    - `validation-and-input` 涵盖类型化请求体验证（`Valid<T>` 与 `#[laravel::input]`）、宽松的查询结构体（`Query<T>` 与 `#[laravel::query]`）、必需的授权属性以及自定义验证规则。
    - `auth-and-authorization` 涵盖 `Authenticatable` 用户、`#[laravel::auth::page(...)]` 路由、`Authenticated<User>`、`#[policy]` 结构体以及编译期检查的 `user.authorize(...)` 校验。
    - `queues-and-workflows` 涵盖如何在任务（Task）、队列任务（Job）、持久化工作流（Workflow）以及事件/监听器之间做出选择、声明模块以便发现属性、编写确定性工作流步骤以及精简的调度回调。
    - `testing-laravel-rust-apps` 指导 Agent 在 `tests/` 下编写 HTTP 功能测试、使用 `refresh_database` 和模型工厂、模拟子系统，以及直接测试任务、监听器和调度逻辑。
    - `inertia-frontend` 指导 Agent 构建 Inertia v3、React、TypeScript 和 Tailwind CSS v4 页面、表单、共享 Props 以及 Vite Plus 资源。

随着应用的不断扩展，请同步更新 `AGENTS.md` 和 `.agents/skills/`。在其中补充关于领域术语、自定义服务以及内部约定的说明，以确保每次 Agent 会话都能遵循团队的开发模式。

<a id="version-matched-framework-documentation" name="version-matched-framework-documentation"></a>
### 与版本匹配的框架文档

由于 Laravel for Rust 演进速度很快，依赖训练数据记忆或网络搜索的 AI Agent 可能会猜出过时的签名，或与其他框架的 API 混淆。为了避免这种情况，`laravel-rust` crate 随包附带了与你当前应用所依赖版本完全对应的完整 Markdown 指南。

`writing-laravel-rust-apps` 技能中包含一个小型辅助脚本，可打印当前 `Cargo.lock` 对应的已安装文档目录路径：

```shell
.agents/skills/writing-laravel-rust-apps/scripts/docs-path.sh
```

Agent 在编写代码之前会运行此脚本以读取 `<docs>/documentation.md`，并打开其正在处理的功能所对应的准确指南。无论何时你想搜索或浏览与当前应用安装版本相匹配的离线指南，都可以自行运行该脚本。

<a id="developing-with-cloud-agents" name="developing-with-cloud-agents"></a>
### 使用云端 Agent 进行开发

你可以在笔记本电脑上本地构建 Laravel for Rust 应用，共享构建缓存也让本地迭代更加顺畅。即便如此，使用 Laravel for Rust 的最佳日常开发体验依然来自于借助云端编码 Agent（例如 [Amp](https://ampcode.com)、[Cursor](https://cursor.com) 和 [Devin](https://devin.ai)），并同时并行运行多个 Agent。

Rust 编译器能够在代码运行之前捕获大量 Bug，不过在本地编译庞大的依赖图并运行完整的测试套件会消耗磁盘空间、CPU 和时间。将这些工作交给并行的云端 Agent 来完成，既能保留编译器的安全保障，又不必受限于磁盘空间或苦等本地构建：

- **不占用本地磁盘空间与硬件资源。** 云端沙盒会在远程机器上处理编译、构建缓存和测试数据库，因此你无需频繁清理数 GB 的 Cargo 构建产物，也不必在工作时忍受笔记本风扇的呼啸。
- **并行推进而非苦等构建。** 无需在单个分支上一次次干等编译和测试周期，你可以同时将三四个独立任务分配给不同的云端 Agent——例如添加资源端点、编写后台任务以及更新 Inertia 页面——然后在 Pull Request 提交后逐一审查。
- **审查前的快速验证。** Rust 的类型检查器、`cargo clippy`、TypeScript 的类型检查器以及 Laravel 隔离的数据库功能测试，能够为远程 Agent 提供快速且客观的反馈。结合 `AGENTS.md`、`.agents/skills/` 以及随包附带的对应版本文档，云端 Agent 可以实现功能、运行 `cargo test` 和 `npm run check`、自行修复编译错误或测试失败，并提交一个随时可供审查的 Pull Request。
- **为每个 Pull Request 提供实时预览审查。** 当你在 [Laravel Cloud](/rust/docs/0.x/deployment#deploying-to-laravel-cloud) 上托管应用时，预览环境会自动构建并部署每一个 Pull Request。甚至无需在本地检出分支，你就可以在合并前通过实时预览 URL 在真实浏览器中测试 Agent 的开发成果。

为了充分发挥并行云端 Agent 的效能，请使用 [`refresh_database`](/rust/docs/0.x/testing#refreshing-the-database) 和子系统模拟来保持测试快速且自包含，随着架构演进及时维护 `AGENTS.md`，并将功能拆分为清晰、独立的任务，以便 Agent 能够进行端到端验证。
