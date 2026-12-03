# 开发

- [简介](#introduction)
- [在本地运行应用程序](#running-your-application-locally)
    - [WebSockets](#websockets)
    - [验证命令](#verification-commands)
- [使用 AI Agent 进行开发](#developing-with-ai-agents)
    - [项目指令与技能](#project-instructions-and-skills)
    - [版本匹配的框架文档](#version-matched-framework-documentation)
    - [使用云端 Agent 进行开发](#developing-with-cloud-agents)

<a id="introduction" name="introduction"></a>
## 简介

在 Laravel for Go 应用程序中的日常开发工作主要围绕几个核心工具展开：使用 `laravel dev` 同时运行服务器、队列工作进程和 Vite；使用 Go 工具链构建和测试后端；以及借助 AI 编程 Agent 与你一同实现和验证功能。

本指南将介绍本地开发工作流，以及如何充分利用每个新应用程序中附带的 Agent 指令、技能和云端 Agent 工作流。

<a id="running-your-application-locally" name="running-your-application-locally"></a>
## 在本地运行应用程序

在本地开发应用程序时，你通常希望同时运行 Web 服务器、队列工作进程以及 Vite 资源服务器。使用 `laravel dev` 即可一键同时启动这三者：

```shell
laravel dev
```

在 `laravel dev` 运行期间，每当你保存 `.go` 文件、`go.mod`、`go.sum` 或 `.env` 时，它都会重新构建并重启服务器与队列工作进程，并在服务器就绪后刷新浏览器。`resources/` 中的前端修改会通过 Vite 进行热重载，而 `resources/views/` 中的模板修改则会自动重新加载页面。

如果你只想单独运行某一个进程（例如在手动重启服务器的同时保持 Vite 持续运行），可以使用 `package.json` 中的各个独立脚本：

```shell
npm run dev:server
npm run dev:queue
npm run dev:vite
```

你可以在项目内的任意目录中通过 `laravel` CLI 运行应用程序的[控制台命令](/go/docs/0.x/console)，例如 `laravel migrate` 或 `laravel route:list`。在未安装 `laravel` CLI 的环境中，则可以直接通过 Go 来运行这些命令：

```shell
go run . route:list
```

<a id="websockets" name="websockets"></a>
### WebSockets

如果你的应用程序需要通过 WebSockets 广播事件，请在另一个终端中与 `laravel dev` 并行运行本地 Reverb 服务器：

```shell
laravel reverb:start
```

如需了解更多关于配置本地服务器的信息，请参阅 [WebSockets 指南](/go/docs/0.x/websockets)。

<a id="verification-commands" name="verification-commands"></a>
### 验证命令

在提交 Pull Request 或移交代码变更之前，请先运行测试套件、Go 检查以及前端检查，以便尽早发现错误：

```shell
go test ./...
gofmt -w .
go vet ./...
npm run types:check
npm run check
```

在迭代开发期间，若只想专注于单个包或测试，可以向 Go 传入包路径和 `-run` 过滤器，例如 `go test ./tests/feature -run TestPosts`。当你的 Go 文件未发生改动时，Go 会缓存已通过的测试结果；因此，如果你修改了 `.env`、环境变量或外部状态后希望强制重新运行所有测试，请传入 `-count=1`：

```shell
go test -count=1 ./...
```

若要自动修复前端的代码检查和格式化问题，请运行 `npm run check:fix`。如需了解更多关于编写功能测试和配置测试数据库的信息，请参阅[测试指南](/go/docs/0.x/testing)。

<a id="developing-with-ai-agents" name="developing-with-ai-agents"></a>
## 使用 AI Agent 进行开发

Laravel 可预测的包布局、显式的依赖装配以及快速的测试反馈循环，为 AI 编程 Agent 提供了编写地道代码所需的上下文。每个新的 Laravel 应用程序都内置了项目指令和专项 Agent 技能，用于告知 Agent 各个包应放置的位置、应用程序的测试方式，以及从何处读取与当前已安装框架版本完全匹配的文档。

<a id="project-instructions-and-skills" name="project-instructions-and-skills"></a>
### 项目指令与技能

在每个新应用程序的根目录下，你都会看到两个指令文件和一个 `.agents/skills/` 目录：

- `AGENTS.md` 为编程 Agent 提供了应用程序目录结构、验证命令和开发约定的简明概览，其中包括面向资源的处理器包、测试实践以及新包的归属位置。
- `CLAUDE.md` 引入了 `@AGENTS.md`，因此无论工具查找这两个文件中的哪一个，读取到的都是同一份指令。
- `.agents/skills/` 中包含七个 [Agent 技能](https://agentskills.io)，Agent 在处理应用程序的特定领域时会按需加载它们：
    - `writing-laravel-go-apps` 帮助 Agent 定位已安装的框架文档、按领域组织包结构、编写精简的 CRUD 处理器包与子资源、在 `actions/` 中提取可复用的动作函数，并遵循 Laravel for Go 的惯用法。
    - `database-and-models` 涵盖模型结构体、关联关系标签与预加载（Eager Loading）、在 `migrations.All` 中注册的只增不减式数据库迁移（Forward-only Migrations）、框架表辅助函数以及 `database/factories/` 中的模型工厂。
    - `validation-and-input` 涵盖类型化的请求体验证（`r.Validate` 和 `r.Bind`）、查询结构体（`r.Query` 和 `r.QueryInto`）、配合 `rule.Field` 使用的 `validation.For`、`model.Unique`/`model.Exists` 以及自定义验证规则。
    - `auth-and-authorization` 涵盖 `auth.Session[models.User]`、`models.CurrentUser`、命名认证路由、`auth.Ability` 策略函数以及 `auth.Authorize` 权限检查。
    - `queues-and-workflows` 涵盖在后台任务、队列任务、持久化工作流以及事件/监听器之间进行选型，在 `jobs.All`/`workflows.All`/`listeners.All` 中进行显式注册，确定性工作流步骤，以及精简的定时调度回调。
    - `testing-laravel-go-apps` 指导 Agent 在 `tests/feature/` 下编写 HTTP 功能测试、使用 `laraveltest.RefreshDatabase` 和模型工厂、模拟子系统（Fake），以及直接使用 `client.Context()` 测试任务、监听器和定时调度逻辑。
    - `inertia-frontend` 指导 Agent 构建 Inertia v3、React、TypeScript 和 Tailwind CSS v4 页面、表单、共享 Props 以及 Vite Plus 资源。

随着应用程序的不断演进，请及时更新 `AGENTS.md` 和 `.agents/skills/`。补充说明你的领域术语、`services/services.go` 中的自定义服务以及团队内部约定，以确保每次 Agent 会话都能遵循团队的开发模式。

<a id="version-matched-framework-documentation" name="version-matched-framework-documentation"></a>
### 版本匹配的框架文档

由于 Laravel for Go 迭代迅速，依赖记忆中的训练数据或网页搜索的 AI Agent 可能会猜测过时的函数签名，或混淆来自其他框架的 API。为避免这一问题，`go.laravel.com` 模块内置了与你应用程序所依赖版本完全匹配的完整 Markdown 指南。

`writing-laravel-go-apps` 技能包含一个小型辅助脚本，用于输出当前 `go.mod` 所对应已安装文档目录的路径：

```shell
.agents/skills/writing-laravel-go-apps/scripts/docs-path.sh
```

Agent 会在编写代码之前运行此脚本以读取 `<docs>/documentation.md`，并打开与其正在开发的功能对应的精确指南。当你想搜索或浏览与应用程序当前安装版本相匹配的离线指南时，也可以随时自行运行该脚本。

<a id="developing-with-cloud-agents" name="developing-with-cloud-agents"></a>
### 使用云端 Agent 进行开发

除了本地开发之外，Laravel for Go 还可以与 [Amp](https://ampcode.com)、[Cursor](https://cursor.com) 和 [Devin](https://devin.ai) 等云端编程 Agent 良好协作。并行运行多个云端 Agent，可以让你比在单个分支上串行开发更快地推进功能开发、代码重构和问题修复：

- **多功能的并行推进。** 你可以同时将彼此独立的任务分配给不同的云端 Agent——例如添加一个资源端点、编写一个后台任务以及更新一个 Inertia 页面——然后在它们完成后逐一审查对应的 Pull Request。
- **审查前的快速验证。** Go 的快速编译、`go vet`、TypeScript 类型检查器以及 Laravel 的隔离数据库功能测试，能够为远程 Agent 提供清晰且客观的反馈。结合 `AGENTS.md`、`.agents/skills/` 以及随附的版本匹配文档，云端 Agent 可以自行实现功能、运行 `go test ./...` 和 `npm run check`、独立修复发现的问题，并提交一个可供审查的 Pull Request。
- **每个 Pull Request 的实时预览审查。** 当你将应用程序托管在 [Laravel Cloud](/go/docs/0.x/deployment#deploying-to-laravel-cloud) 上时，预览环境会自动构建并部署每一个 Pull Request。在合并之前，你可以直接通过实时预览 URL 在真实浏览器中测试 Agent 的工作成果，甚至无需在本地检出该分支。

为了充分发挥并行云端 Agent 的效能，请使用 [`RefreshDatabase`](/go/docs/0.x/testing#refreshing-the-database) 和子系统模拟（Fake）保持测试的快速与自包含，随着架构演进及时更新 `AGENTS.md`，并将功能拆分为清晰、独立且可由 Agent 进行端到端验证的任务。
