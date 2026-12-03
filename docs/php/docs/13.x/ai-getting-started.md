# AI：快速入门

- [简介](#ai-introduction)
- [向现有应用添加 AI](#adding-ai-to-an-existing-application)
- [构建新的 Agent](#building-a-new-agent)

<a id="ai-introduction" name="ai-introduction"></a>
## 简介

无论是向现有应用添加单一的 AI 功能，还是从零开始构建独立的 Agent，Laravel 都提供了官方扩展包来将 AI 融入你的应用中。每个扩展包各自负责一部分工作，你可以单独使用它们，也可以组合使用：

<div class="content-list" markdown="1">

- [Laravel AI SDK](/php/docs/13.x/ai-sdk) 为 OpenAI、Anthropic 和 Gemini 等 AI 服务提供商提供了统一的 API。你可以使用它来构建 Agent 及其工具、生成图像、转录音频、创建向量嵌入（embeddings）等。
- [Laravel Converse](/php/docs/13.x/converse) 可将你的 Agent 连接到 Slack、Telegram、GitHub 以及你应用自身页面上的网页聊天中。
- [Laravel MCP](/php/docs/13.x/mcp) 允许 ChatGPT 和 Claude 等 AI 客户端与你的应用交互，同时也让你的 Agent 能够调用外部 MCP 服务器上的工具。
- [Laravel Boost](/php/docs/13.x/boost) 为 Claude Code 和 Cursor 等编程 Agent 提供 Laravel 规范指南、文档和工具，使其能够编写准确的 Laravel 代码。

</div>

从哪里开始取决于你是向现有应用添加 AI，还是构建一个新的 Agent。

<a id="adding-ai-to-an-existing-application" name="adding-ai-to-an-existing-application"></a>
## 向现有应用添加 AI

当你想向现有的 Laravel 应用添加 AI 时，可以从 [AI SDK](/php/docs/13.x/ai-sdk) 开始。它为你提供了在 PHP 代码中调用模型所需的一切能力，无论是总结文档、对客服工单进行分类，还是基于你自己的数据回答问题。

当你希望用户在 Slack、Telegram、GitHub 或你应用页面中的聊天组件里与你的 Agent 对话时，可以添加 [Laravel Converse](/php/docs/13.x/converse)。Converse 是可选的，因此你可以在需要聊天集成时随时安装它。

若要让 ChatGPT 和 Claude 等 AI 客户端读取你应用的数据或代用户执行操作，请添加 [Laravel MCP](/php/docs/13.x/mcp)。它能让你将应用的部分功能暴露为工具、资源和提示词，供 MCP 客户端调用。它也支持反向连接：你的 Agent 可以[连接到外部 MCP 服务器](/php/docs/13.x/mcp#client)（例如 GitHub 或 Linear），并使用这些服务器提供的工具。

<a id="building-a-new-agent" name="building-a-new-agent"></a>
## 构建新的 Agent

如果你正在构建一个新的 Agent，可以从 [Agent Kit](/php/docs/13.x/agent-kit) 开始。Agent Kit 是一个 Laravel 入门套件，内置并集成好了 AI SDK、Converse、Laravel MCP 和 Laravel Boost。对话记忆、Webhook 路由和队列处理均已预先配置完成，因此你只需一条命令即可创建应用并立即开始编写你的 Agent。

Agent Kit 不包含 Web 前端或用户认证功能。如果你希望用户在你应用自己的页面上与 Agent 对话，可以从 Laravel 的全栈[入门套件](/php/docs/13.x/starter-kits)之一开始，然后再添加 AI SDK 和 Converse。
