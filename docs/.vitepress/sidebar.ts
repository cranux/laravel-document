import type { DefaultTheme } from 'vitepress'

export const sidebar: DefaultTheme.Sidebar = {
  "/php/docs/13.x/": [
    {
      "text": "序言",
      "collapsed": false,
      "items": [
        {
          "text": "发行说明",
          "link": "/php/docs/13.x/releases"
        },
        {
          "text": "升级指南",
          "link": "/php/docs/13.x/upgrade"
        },
        {
          "text": "贡献指南",
          "link": "/php/docs/13.x/contributions"
        }
      ]
    },
    {
      "text": "快速入门",
      "collapsed": false,
      "items": [
        {
          "text": "安装指南",
          "link": "/php/docs/13.x/installation"
        },
        {
          "text": "配置说明",
          "link": "/php/docs/13.x/configuration"
        },
        {
          "text": "AI 智能体开发",
          "link": "/php/docs/13.x/ai"
        },
        {
          "text": "目录结构",
          "link": "/php/docs/13.x/structure"
        },
        {
          "text": "前端开发",
          "link": "/php/docs/13.x/frontend"
        },
        {
          "text": "启动套件",
          "link": "/php/docs/13.x/starter-kits"
        },
        {
          "text": "项目部署",
          "link": "/php/docs/13.x/deployment"
        }
      ]
    },
    {
      "text": "架构概念",
      "collapsed": false,
      "items": [
        {
          "text": "请求生命周期",
          "link": "/php/docs/13.x/lifecycle"
        },
        {
          "text": "服务容器",
          "link": "/php/docs/13.x/container"
        },
        {
          "text": "服务提供者",
          "link": "/php/docs/13.x/providers"
        },
        {
          "text": "门面（Facades）",
          "link": "/php/docs/13.x/facades"
        }
      ]
    },
    {
      "text": "基础功能",
      "collapsed": false,
      "items": [
        {
          "text": "路由（Routing）",
          "link": "/php/docs/13.x/routing"
        },
        {
          "text": "中间件",
          "link": "/php/docs/13.x/middleware"
        },
        {
          "text": "CSRF 保护",
          "link": "/php/docs/13.x/csrf"
        },
        {
          "text": "控制器",
          "link": "/php/docs/13.x/controllers"
        },
        {
          "text": "HTTP 请求",
          "link": "/php/docs/13.x/requests"
        },
        {
          "text": "HTTP 响应",
          "link": "/php/docs/13.x/responses"
        },
        {
          "text": "视图",
          "link": "/php/docs/13.x/views"
        },
        {
          "text": "Blade 模板",
          "link": "/php/docs/13.x/blade"
        },
        {
          "text": "资源打包（Vite）",
          "link": "/php/docs/13.x/vite"
        },
        {
          "text": "URL 生成",
          "link": "/php/docs/13.x/urls"
        },
        {
          "text": "Session 会话",
          "link": "/php/docs/13.x/session"
        },
        {
          "text": "表单验证",
          "link": "/php/docs/13.x/validation"
        },
        {
          "text": "错误处理",
          "link": "/php/docs/13.x/errors"
        },
        {
          "text": "日志记录",
          "link": "/php/docs/13.x/logging"
        }
      ]
    },
    {
      "text": "深入进阶",
      "collapsed": true,
      "items": [
        {
          "text": "Artisan 命令行",
          "link": "/php/docs/13.x/artisan"
        },
        {
          "text": "事件广播",
          "link": "/php/docs/13.x/broadcasting"
        },
        {
          "text": "缓存系统",
          "link": "/php/docs/13.x/cache"
        },
        {
          "text": "集合（Collections）",
          "link": "/php/docs/13.x/collections"
        },
        {
          "text": "并发任务",
          "link": "/php/docs/13.x/concurrency"
        },
        {
          "text": "上下文（Context）",
          "link": "/php/docs/13.x/context"
        },
        {
          "text": "契约（Contracts）",
          "link": "/php/docs/13.x/contracts"
        },
        {
          "text": "事件系统",
          "link": "/php/docs/13.x/events"
        },
        {
          "text": "文件存储",
          "link": "/php/docs/13.x/filesystem"
        },
        {
          "text": "辅助函数",
          "link": "/php/docs/13.x/helpers"
        },
        {
          "text": "HTTP 客户端",
          "link": "/php/docs/13.x/http-client"
        },
        {
          "text": "图像处理",
          "link": "/php/docs/13.x/images"
        },
        {
          "text": "本地化与多语言",
          "link": "/php/docs/13.x/localization"
        },
        {
          "text": "邮件发送",
          "link": "/php/docs/13.x/mail"
        },
        {
          "text": "消息通知",
          "link": "/php/docs/13.x/notifications"
        },
        {
          "text": "扩展包开发",
          "link": "/php/docs/13.x/packages"
        },
        {
          "text": "进程管理",
          "link": "/php/docs/13.x/processes"
        },
        {
          "text": "任务队列",
          "link": "/php/docs/13.x/queues"
        },
        {
          "text": "限流（Rate Limiting）",
          "link": "/php/docs/13.x/rate-limiting"
        },
        {
          "text": "全文搜索",
          "link": "/php/docs/13.x/search"
        },
        {
          "text": "字符串处理",
          "link": "/php/docs/13.x/strings"
        },
        {
          "text": "任务调度",
          "link": "/php/docs/13.x/scheduling"
        }
      ]
    },
    {
      "text": "安全",
      "collapsed": true,
      "items": [
        {
          "text": "用户认证",
          "link": "/php/docs/13.x/authentication"
        },
        {
          "text": "用户授权",
          "link": "/php/docs/13.x/authorization"
        },
        {
          "text": "邮箱验证",
          "link": "/php/docs/13.x/verification"
        },
        {
          "text": "数据加密",
          "link": "/php/docs/13.x/encryption"
        },
        {
          "text": "哈希加密",
          "link": "/php/docs/13.x/hashing"
        },
        {
          "text": "密码重置",
          "link": "/php/docs/13.x/passwords"
        }
      ]
    },
    {
      "text": "数据库",
      "collapsed": true,
      "items": [
        {
          "text": "数据库入门",
          "link": "/php/docs/13.x/database"
        },
        {
          "text": "查询构造器",
          "link": "/php/docs/13.x/queries"
        },
        {
          "text": "分页",
          "link": "/php/docs/13.x/pagination"
        },
        {
          "text": "数据库迁移",
          "link": "/php/docs/13.x/migrations"
        },
        {
          "text": "数据填充",
          "link": "/php/docs/13.x/seeding"
        },
        {
          "text": "Redis",
          "link": "/php/docs/13.x/redis"
        },
        {
          "text": "MongoDB",
          "link": "/php/docs/13.x/mongodb"
        }
      ]
    },
    {
      "text": "Eloquent ORM",
      "collapsed": true,
      "items": [
        {
          "text": "Eloquent 入门",
          "link": "/php/docs/13.x/eloquent"
        },
        {
          "text": "模型关联",
          "link": "/php/docs/13.x/eloquent-relationships"
        },
        {
          "text": "Eloquent 集合",
          "link": "/php/docs/13.x/eloquent-collections"
        },
        {
          "text": "修改器与类型转换",
          "link": "/php/docs/13.x/eloquent-mutators"
        },
        {
          "text": "API 资源",
          "link": "/php/docs/13.x/eloquent-resources"
        },
        {
          "text": "序列化",
          "link": "/php/docs/13.x/eloquent-serialization"
        },
        {
          "text": "模型工厂",
          "link": "/php/docs/13.x/eloquent-factories"
        }
      ]
    },
    {
      "text": "AI 开发",
      "collapsed": true,
      "items": [
        {
          "text": "AI 开发入门",
          "link": "/php/docs/13.x/ai-getting-started"
        },
        {
          "text": "AI SDK",
          "link": "/php/docs/13.x/ai-sdk"
        },
        {
          "text": "Converse",
          "link": "/php/docs/13.x/converse"
        },
        {
          "text": "MCP",
          "link": "/php/docs/13.x/mcp"
        },
        {
          "text": "Boost",
          "link": "/php/docs/13.x/boost"
        },
        {
          "text": "Agent Kit",
          "link": "/php/docs/13.x/agent-kit"
        }
      ]
    },
    {
      "text": "测试",
      "collapsed": true,
      "items": [
        {
          "text": "测试入门",
          "link": "/php/docs/13.x/testing"
        },
        {
          "text": "HTTP 测试",
          "link": "/php/docs/13.x/http-tests"
        },
        {
          "text": "命令行测试",
          "link": "/php/docs/13.x/console-tests"
        },
        {
          "text": "浏览器测试（Dusk）",
          "link": "/php/docs/13.x/dusk"
        },
        {
          "text": "数据库测试",
          "link": "/php/docs/13.x/database-testing"
        },
        {
          "text": "模拟测试（Mocking）",
          "link": "/php/docs/13.x/mocking"
        }
      ]
    },
    {
      "text": "官方扩展包",
      "collapsed": true,
      "items": [
        {
          "text": "Cashier (Stripe)",
          "link": "/php/docs/13.x/billing"
        },
        {
          "text": "Cashier (Paddle)",
          "link": "/php/docs/13.x/cashier-paddle"
        },
        {
          "text": "Dusk",
          "link": "/php/docs/13.x/dusk"
        },
        {
          "text": "Envoy",
          "link": "/php/docs/13.x/envoy"
        },
        {
          "text": "Fortify",
          "link": "/php/docs/13.x/fortify"
        },
        {
          "text": "Folio",
          "link": "/php/docs/13.x/folio"
        },
        {
          "text": "Head",
          "link": "/php/docs/13.x/head"
        },
        {
          "text": "Homestead",
          "link": "/php/docs/13.x/homestead"
        },
        {
          "text": "Horizon",
          "link": "/php/docs/13.x/horizon"
        },
        {
          "text": "Mix",
          "link": "/php/docs/13.x/mix"
        },
        {
          "text": "Octane",
          "link": "/php/docs/13.x/octane"
        },
        {
          "text": "Passport",
          "link": "/php/docs/13.x/passport"
        },
        {
          "text": "Pennant",
          "link": "/php/docs/13.x/pennant"
        },
        {
          "text": "Pint",
          "link": "/php/docs/13.x/pint"
        },
        {
          "text": "Precognition",
          "link": "/php/docs/13.x/precognition"
        },
        {
          "text": "Prompts",
          "link": "/php/docs/13.x/prompts"
        },
        {
          "text": "Pulse",
          "link": "/php/docs/13.x/pulse"
        },
        {
          "text": "Reverb",
          "link": "/php/docs/13.x/reverb"
        },
        {
          "text": "Sail",
          "link": "/php/docs/13.x/sail"
        },
        {
          "text": "Sanctum",
          "link": "/php/docs/13.x/sanctum"
        },
        {
          "text": "Scout",
          "link": "/php/docs/13.x/scout"
        },
        {
          "text": "Socialite",
          "link": "/php/docs/13.x/socialite"
        },
        {
          "text": "Telescope",
          "link": "/php/docs/13.x/telescope"
        },
        {
          "text": "Valet",
          "link": "/php/docs/13.x/valet"
        }
      ]
    }
  ],
  "/rust/docs/0.x/": [
    {
      "text": "快速入门",
      "collapsed": false,
      "items": [
        {
          "text": "安装指南",
          "link": "/rust/docs/0.x/installation"
        },
        {
          "text": "本地开发",
          "link": "/rust/docs/0.x/development"
        },
        {
          "text": "配置说明",
          "link": "/rust/docs/0.x/configuration"
        },
        {
          "text": "目录结构",
          "link": "/rust/docs/0.x/structure"
        },
        {
          "text": "Prelude 预导入",
          "link": "/rust/docs/0.x/prelude"
        },
        {
          "text": "项目部署",
          "link": "/rust/docs/0.x/deployment"
        }
      ]
    },
    {
      "text": "架构概念",
      "collapsed": false,
      "items": [
        {
          "text": "请求生命周期",
          "link": "/rust/docs/0.x/lifecycle"
        },
        {
          "text": "服务容器",
          "link": "/rust/docs/0.x/container"
        },
        {
          "text": "上下文（Context）",
          "link": "/rust/docs/0.x/context"
        }
      ]
    },
    {
      "text": "基础功能",
      "collapsed": false,
      "items": [
        {
          "text": "路由（Routing）",
          "link": "/rust/docs/0.x/routing"
        },
        {
          "text": "处理器（Handlers）",
          "link": "/rust/docs/0.x/handlers"
        },
        {
          "text": "中间件",
          "link": "/rust/docs/0.x/middleware"
        },
        {
          "text": "HTTP 请求",
          "link": "/rust/docs/0.x/requests"
        },
        {
          "text": "表单验证",
          "link": "/rust/docs/0.x/validation"
        },
        {
          "text": "HTTP 响应",
          "link": "/rust/docs/0.x/responses"
        },
        {
          "text": "URL 生成",
          "link": "/rust/docs/0.x/urls"
        },
        {
          "text": "Session 会话",
          "link": "/rust/docs/0.x/session"
        },
        {
          "text": "Cookies",
          "link": "/rust/docs/0.x/cookies"
        },
        {
          "text": "CSRF 保护",
          "link": "/rust/docs/0.x/csrf"
        },
        {
          "text": "错误处理",
          "link": "/rust/docs/0.x/errors"
        },
        {
          "text": "日志记录",
          "link": "/rust/docs/0.x/logging"
        },
        {
          "text": "链路追踪（Tracing）",
          "link": "/rust/docs/0.x/tracing"
        }
      ]
    },
    {
      "text": "前端开发",
      "collapsed": false,
      "items": [
        {
          "text": "Inertia（React / Vue / Svelte）",
          "link": "/rust/docs/0.x/inertia"
        },
        {
          "text": "视图",
          "link": "/rust/docs/0.x/views"
        },
        {
          "text": "模板引擎",
          "link": "/rust/docs/0.x/templates"
        },
        {
          "text": "Head 元数据",
          "link": "/rust/docs/0.x/head"
        }
      ]
    },
    {
      "text": "深入进阶",
      "collapsed": true,
      "items": [
        {
          "text": "事件广播",
          "link": "/rust/docs/0.x/broadcasting"
        },
        {
          "text": "缓存系统",
          "link": "/rust/docs/0.x/cache"
        },
        {
          "text": "并发与后台任务",
          "link": "/rust/docs/0.x/tasks"
        },
        {
          "text": "命令行（Console）",
          "link": "/rust/docs/0.x/console"
        },
        {
          "text": "事件系统",
          "link": "/rust/docs/0.x/events"
        },
        {
          "text": "功能开关（Feature Flags）",
          "link": "/rust/docs/0.x/feature-flags"
        },
        {
          "text": "文件存储",
          "link": "/rust/docs/0.x/filesystem"
        },
        {
          "text": "HTTP 客户端",
          "link": "/rust/docs/0.x/http-client"
        },
        {
          "text": "扩展包开发",
          "link": "/rust/docs/0.x/packages"
        },
        {
          "text": "进程管理",
          "link": "/rust/docs/0.x/processes"
        },
        {
          "text": "任务队列",
          "link": "/rust/docs/0.x/queues"
        },
        {
          "text": "限流（Rate Limiting）",
          "link": "/rust/docs/0.x/rate-limiting"
        },
        {
          "text": "任务调度",
          "link": "/rust/docs/0.x/scheduling"
        },
        {
          "text": "WebSockets",
          "link": "/rust/docs/0.x/websockets"
        },
        {
          "text": "工作流（Workflows）",
          "link": "/rust/docs/0.x/workflows"
        }
      ]
    },
    {
      "text": "数据库",
      "collapsed": true,
      "items": [
        {
          "text": "数据库入门",
          "link": "/rust/docs/0.x/database"
        },
        {
          "text": "查询构造器",
          "link": "/rust/docs/0.x/queries"
        },
        {
          "text": "分页",
          "link": "/rust/docs/0.x/pagination"
        },
        {
          "text": "结构生成器（Schema）",
          "link": "/rust/docs/0.x/schema"
        },
        {
          "text": "数据库迁移",
          "link": "/rust/docs/0.x/migrations"
        },
        {
          "text": "数据填充",
          "link": "/rust/docs/0.x/seeding"
        },
        {
          "text": "Redis",
          "link": "/rust/docs/0.x/redis"
        }
      ]
    },
    {
      "text": "模型（Models）",
      "collapsed": true,
      "items": [
        {
          "text": "模型入门",
          "link": "/rust/docs/0.x/models"
        },
        {
          "text": "模型关联",
          "link": "/rust/docs/0.x/model-relationships"
        },
        {
          "text": "模型工厂",
          "link": "/rust/docs/0.x/factories"
        },
        {
          "text": "全文搜索",
          "link": "/rust/docs/0.x/search"
        }
      ]
    },
    {
      "text": "安全",
      "collapsed": true,
      "items": [
        {
          "text": "用户认证",
          "link": "/rust/docs/0.x/authentication"
        },
        {
          "text": "用户授权",
          "link": "/rust/docs/0.x/authorization"
        },
        {
          "text": "邮箱验证",
          "link": "/rust/docs/0.x/verification"
        },
        {
          "text": "数据加密",
          "link": "/rust/docs/0.x/encryption"
        },
        {
          "text": "哈希加密",
          "link": "/rust/docs/0.x/hashing"
        },
        {
          "text": "密码重置",
          "link": "/rust/docs/0.x/passwords"
        },
        {
          "text": "社交登录",
          "link": "/rust/docs/0.x/social-login"
        }
      ]
    },
    {
      "text": "通信通知",
      "collapsed": true,
      "items": [
        {
          "text": "邮件发送",
          "link": "/rust/docs/0.x/mail"
        },
        {
          "text": "消息通知",
          "link": "/rust/docs/0.x/notifications"
        },
        {
          "text": "Slack 通知",
          "link": "/rust/docs/0.x/slack"
        },
        {
          "text": "短信通知（SMS）",
          "link": "/rust/docs/0.x/sms"
        }
      ]
    },
    {
      "text": "实用工具",
      "collapsed": true,
      "items": [
        {
          "text": "日期与时间",
          "link": "/rust/docs/0.x/time"
        },
        {
          "text": "抽奖与采样（Lottery）",
          "link": "/rust/docs/0.x/lottery"
        },
        {
          "text": "字符串处理",
          "link": "/rust/docs/0.x/strings"
        }
      ]
    },
    {
      "text": "测试",
      "collapsed": true,
      "items": [
        {
          "text": "测试入门",
          "link": "/rust/docs/0.x/testing"
        }
      ]
    }
  ],
  "/go/docs/0.x/": [
    {
      "text": "快速入门",
      "collapsed": false,
      "items": [
        {
          "text": "安装指南",
          "link": "/go/docs/0.x/installation"
        },
        {
          "text": "本地开发",
          "link": "/go/docs/0.x/development"
        },
        {
          "text": "配置说明",
          "link": "/go/docs/0.x/configuration"
        },
        {
          "text": "目录结构",
          "link": "/go/docs/0.x/structure"
        },
        {
          "text": "项目部署",
          "link": "/go/docs/0.x/deployment"
        }
      ]
    },
    {
      "text": "架构概念",
      "collapsed": false,
      "items": [
        {
          "text": "请求生命周期",
          "link": "/go/docs/0.x/lifecycle"
        },
        {
          "text": "服务容器与依赖",
          "link": "/go/docs/0.x/services"
        },
        {
          "text": "上下文（Context）",
          "link": "/go/docs/0.x/context"
        }
      ]
    },
    {
      "text": "基础功能",
      "collapsed": false,
      "items": [
        {
          "text": "路由（Routing）",
          "link": "/go/docs/0.x/routing"
        },
        {
          "text": "处理器（Handlers）",
          "link": "/go/docs/0.x/handlers"
        },
        {
          "text": "中间件",
          "link": "/go/docs/0.x/middleware"
        },
        {
          "text": "HTTP 请求",
          "link": "/go/docs/0.x/requests"
        },
        {
          "text": "表单验证",
          "link": "/go/docs/0.x/validation"
        },
        {
          "text": "HTTP 响应",
          "link": "/go/docs/0.x/responses"
        },
        {
          "text": "URL 生成",
          "link": "/go/docs/0.x/urls"
        },
        {
          "text": "Session 会话",
          "link": "/go/docs/0.x/session"
        },
        {
          "text": "Cookies",
          "link": "/go/docs/0.x/cookies"
        },
        {
          "text": "CSRF 保护",
          "link": "/go/docs/0.x/csrf"
        },
        {
          "text": "错误处理",
          "link": "/go/docs/0.x/errors"
        },
        {
          "text": "日志记录",
          "link": "/go/docs/0.x/logging"
        },
        {
          "text": "链路追踪（Tracing）",
          "link": "/go/docs/0.x/tracing"
        }
      ]
    },
    {
      "text": "前端开发",
      "collapsed": false,
      "items": [
        {
          "text": "Inertia（React / Vue / Svelte）",
          "link": "/go/docs/0.x/inertia"
        },
        {
          "text": "视图",
          "link": "/go/docs/0.x/views"
        },
        {
          "text": "模板引擎",
          "link": "/go/docs/0.x/templates"
        },
        {
          "text": "Head 元数据",
          "link": "/go/docs/0.x/head"
        },
        {
          "text": "资源打包（Vite）",
          "link": "/go/docs/0.x/vite"
        }
      ]
    },
    {
      "text": "深入进阶",
      "collapsed": true,
      "items": [
        {
          "text": "事件广播",
          "link": "/go/docs/0.x/broadcasting"
        },
        {
          "text": "缓存系统",
          "link": "/go/docs/0.x/cache"
        },
        {
          "text": "并发与后台任务",
          "link": "/go/docs/0.x/tasks"
        },
        {
          "text": "命令行（Console）",
          "link": "/go/docs/0.x/console"
        },
        {
          "text": "事件系统",
          "link": "/go/docs/0.x/events"
        },
        {
          "text": "功能开关（Feature Flags）",
          "link": "/go/docs/0.x/feature-flags"
        },
        {
          "text": "文件存储",
          "link": "/go/docs/0.x/filesystem"
        },
        {
          "text": "HTTP 客户端",
          "link": "/go/docs/0.x/http-client"
        },
        {
          "text": "扩展包开发",
          "link": "/go/docs/0.x/packages"
        },
        {
          "text": "进程管理",
          "link": "/go/docs/0.x/processes"
        },
        {
          "text": "任务队列",
          "link": "/go/docs/0.x/queues"
        },
        {
          "text": "限流（Rate Limiting）",
          "link": "/go/docs/0.x/rate-limiting"
        },
        {
          "text": "任务调度",
          "link": "/go/docs/0.x/scheduling"
        },
        {
          "text": "WebSockets",
          "link": "/go/docs/0.x/websockets"
        },
        {
          "text": "工作流（Workflows）",
          "link": "/go/docs/0.x/workflows"
        }
      ]
    },
    {
      "text": "数据库",
      "collapsed": true,
      "items": [
        {
          "text": "数据库入门",
          "link": "/go/docs/0.x/database"
        },
        {
          "text": "查询构造器",
          "link": "/go/docs/0.x/queries"
        },
        {
          "text": "分页",
          "link": "/go/docs/0.x/pagination"
        },
        {
          "text": "结构生成器（Schema）",
          "link": "/go/docs/0.x/schema"
        },
        {
          "text": "数据库迁移",
          "link": "/go/docs/0.x/migrations"
        },
        {
          "text": "数据填充",
          "link": "/go/docs/0.x/seeding"
        },
        {
          "text": "Redis",
          "link": "/go/docs/0.x/redis"
        }
      ]
    },
    {
      "text": "模型（Models）",
      "collapsed": true,
      "items": [
        {
          "text": "模型入门",
          "link": "/go/docs/0.x/models"
        },
        {
          "text": "模型关联",
          "link": "/go/docs/0.x/model-relationships"
        },
        {
          "text": "模型工厂",
          "link": "/go/docs/0.x/factories"
        },
        {
          "text": "全文搜索",
          "link": "/go/docs/0.x/search"
        }
      ]
    },
    {
      "text": "安全",
      "collapsed": true,
      "items": [
        {
          "text": "用户认证",
          "link": "/go/docs/0.x/authentication"
        },
        {
          "text": "用户授权",
          "link": "/go/docs/0.x/authorization"
        },
        {
          "text": "邮箱验证",
          "link": "/go/docs/0.x/verification"
        },
        {
          "text": "数据加密",
          "link": "/go/docs/0.x/encryption"
        },
        {
          "text": "哈希加密",
          "link": "/go/docs/0.x/hashing"
        },
        {
          "text": "密码重置",
          "link": "/go/docs/0.x/passwords"
        },
        {
          "text": "社交登录",
          "link": "/go/docs/0.x/social-login"
        }
      ]
    },
    {
      "text": "通信通知",
      "collapsed": true,
      "items": [
        {
          "text": "邮件发送",
          "link": "/go/docs/0.x/mail"
        },
        {
          "text": "消息通知",
          "link": "/go/docs/0.x/notifications"
        },
        {
          "text": "Slack 通知",
          "link": "/go/docs/0.x/slack"
        },
        {
          "text": "短信通知（SMS）",
          "link": "/go/docs/0.x/sms"
        }
      ]
    },
    {
      "text": "实用工具",
      "collapsed": true,
      "items": [
        {
          "text": "日期与时间",
          "link": "/go/docs/0.x/time"
        },
        {
          "text": "抽奖与采样（Lottery）",
          "link": "/go/docs/0.x/lottery"
        },
        {
          "text": "字符串与数字",
          "link": "/go/docs/0.x/strings"
        }
      ]
    },
    {
      "text": "测试",
      "collapsed": true,
      "items": [
        {
          "text": "测试入门",
          "link": "/go/docs/0.x/testing"
        }
      ]
    }
  ]
}
