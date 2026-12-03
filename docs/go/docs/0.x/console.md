# 控制台

- [简介](#introduction)
- [编写命令](#writing-commands)
    - [参数与选项](#arguments-and-options)
    - [退出状态码](#exit-status)
- [注册命令](#registering-commands)
- [编写输出](#writing-output)
    - [带样式的文本](#styled-text)
    - [静默与详细输出](#quiet-and-verbose-output)
- [提示输入](#prompting-for-input)
    - [验证回答](#validating-answers)
    - [菜单](#menus)
    - [建议与多行回答](#suggestions-and-multiline-answers)
    - [非交互式运行](#running-unattended)
- [显示进度](#showing-progress)
    - [处理集合](#processing-collections)
    - [使用旋转加载器执行任务](#running-work-with-a-spinner)
- [处理信号](#handling-signals)
    - [长时间运行的命令](#long-running-commands)
- [后台任务](#background-work)
- [测试命令](#testing-commands)

<a id="introduction" name="introduction"></a>
## 简介

并非应用程序中的每项任务都由 HTTP 请求触发。你可能需要每晚导入一个 CSV 文件、删除过期的草稿，或在生产环境中修复几行数据。控制台命令通过应用程序自身的可执行文件来执行这些任务，同时可以完整访问你的配置、服务和模型。

不带任何命令运行应用程序的可执行文件时，将会启动你的应用程序服务；而传入一个命令名称则会运行对应的命令。在开发过程中，请通过 [Laravel CLI](/go/docs/0.x/installation#installing-the-laravel-cli) 来运行命令，它会先构建你的应用程序，然后运行你指定的命令：

```shell
laravel serve                 # serve the application
laravel route:list            # run a command
laravel list                  # list every command
laravel help route:list       # show a command's help
```

在生产环境中，你可以直接运行构建好的可执行文件并传入相同的参数，例如 `./app migrate --force`。

每个命令都会接收一个携带应用程序信息的上下文（Context），因此 `config.From(ctx)`、你的数据库查询以及[日志通道](/go/docs/0.x/logging)都能像在处理器中一样正常工作。由于没有传入的 HTTP 请求，命令中不存在会话或 Cookie。

<a id="writing-commands" name="writing-commands"></a>
## 编写命令

除了内置命令之外，你还可以编写自己的命令。新建的应用程序会将每个命令存放在 `commands` 包下各自独立的文件中。要创建一个新命令，请运行 `make:command` 并传入你之后用于执行该命令的名称：

```shell
laravel make:command posts:prune
```

`make:command` 会生成 `commands/prune_posts.go` 文件，并将该命令添加到 `commands/commands.go` 的 `All` 列表中，你的应用程序会[注册](#registering-commands)该列表。命令是一个包含 `Name`（用于运行命令时输入）、`Description`（在 `list` 和 `--help` 中显示）以及 `Run` 方法（用于执行具体逻辑）的类型。例如，下面的命令用于删除一段时间以来无人编辑的草稿：

```go
package commands

import (
	"context"
	"flag"

	"go.laravel.com/console"
	"go.laravel.com/date"
	"go.laravel.com/db"
)

// PrunePosts deletes stale drafts.
type PrunePosts struct {
	days int
}

func (*PrunePosts) Name() string        { return "posts:prune" }
func (*PrunePosts) Description() string { return "Delete drafts that nobody has edited in a while" }

func (p *PrunePosts) Flags(flags *flag.FlagSet) {
	flags.IntVar(&p.days, "days", 30, "Delete drafts last edited more than this many `days` ago")
}

func (p *PrunePosts) Run(ctx context.Context, c *console.Console) error {
	cutoff := date.Now(ctx).AddDate(0, 0, -p.days)

	deleted, err := db.Table("posts").
		WhereNull("published_at").
		Where("updated_at", "<", cutoff).
		Delete(ctx)
	if err != nil {
		return err
	}

	c.Successf("Deleted %d drafts.", deleted)

	return nil
}
```

将命令加入 `All` 列表后，你就可以运行它并查看其帮助信息：

```shell
laravel posts:prune --days=90
laravel posts:prune --help
```

`Run` 接收的 `ctx` 携带了你的应用程序，就像处理器中的 `r` 一样，因此你使用 `ctx` 执行的查询都会使用你的应用程序数据库。`services.From(ctx)` 会返回应用程序自身的[服务](/go/docs/0.x/services)，例如支付提供商的客户端。`*console.Console` 类型的 `c` 用于编写命令的[输出](#writing-output)并提出[问题](#prompting-for-input)。

<a id="arguments-and-options" name="arguments-and-options"></a>
### 参数与选项

`Flags` 方法在标准的 `flag.FlagSet` 上声明命令的选项，通常会绑定到命令的字段上，就像上面的 `--days` 绑定到 `p.days` 一样。Laravel 会在调用 `Run` 之前解析这些选项，并在 `--help` 中列出它们。每次运行都会从你声明的默认值开始，因此某次运行设置的选项不会延续到下一次运行。如果命令没有选项，可以省略 `Flags`。

有时命令需要非选项形式的值，例如要发布的文章 ID。Laravel 会将跟在选项后面的参数放入 `c.Args` 中。你可以在 `Arguments` 方法中描述这些参数，这样 `--help` 会列出它们，且当缺少必需参数时，Laravel 会以状态码 2 退出。下面这个命令会发布其接收到的 ID 对应的文章，并接受 `--force` 开关以重新发布已经发布过的文章：

```go
package commands

import (
	"context"
	"flag"

	laravel "go.laravel.com"
	"go.laravel.com/console"
	"go.laravel.com/date"
	"go.laravel.com/db"
)

// PublishPosts publishes draft posts.
type PublishPosts struct {
	force bool
}

func (*PublishPosts) Name() string        { return "posts:publish" }
func (*PublishPosts) Description() string { return "Publish draft posts" }

func (p *PublishPosts) Flags(flags *flag.FlagSet) {
	flags.BoolVar(&p.force, "force", false, "Publish posts that are already published again")
}

func (*PublishPosts) Arguments() []laravel.Argument {
	return []laravel.Argument{
		{Name: "ID", Description: "The IDs of the posts to publish", Required: true, Many: true},
	}
}

func (p *PublishPosts) Run(ctx context.Context, c *console.Console) error {
	posts := db.Table("posts").WhereIn("id", c.Args)
	if !p.force {
		posts = posts.WhereNull("published_at")
	}

	published, err := posts.Update(ctx, db.Values{"published_at": date.Now(ctx)})
	if err != nil {
		return err
	}

	c.Successf("Published %d posts.", published)

	return nil
}
```

```shell
laravel posts:publish 3 7 12 --force
```

如果没有定义 `Arguments` 方法，命令将不接受任何参数，Laravel 会拒绝传入的所有参数。此外，每个命令都会默认接受 `-q`、`-v`、`-vv` 和 `-vvv` 用于控制[输出](#quiet-and-verbose-output)，`-n` 用于[提示输入](#running-unattended)，以及 `-h` 用于显示帮助，因此你的命令不能声明与这些名称相同的选项。

<a id="exit-status" name="exit-status"></a>
### 退出状态码

如果命令的 `Run` 方法返回 `nil`，则以状态码 0 退出。如果 `Run` 返回错误或发生 panic，Laravel 会打印该错误，通过你的错误报告钩子[上报](/go/docs/0.x/errors#reporting-errors)它，并以状态码 1 退出。因此，如果每晚执行的导入任务无法连接到源服务器，该错误不仅会进入 cron 日志，还会发送到你的错误追踪系统，你无需在返回错误前手动上报。命令行上的输入错误（例如传入了命令不存在的选项）会以状态码 2 退出，并显示命令的用法说明。

有时，运行命令的脚本可能需要自定义状态码，例如检查命令在发现问题时以状态码 3 退出。此时只需返回带有该状态码的 `console.Exit`，Laravel 便会以该状态码退出，而不会打印或上报任何额外信息：

```go
if len(problems) > 0 {
	c.Errorf("%d posts have broken links.", len(problems))

	return console.Exit(3)
}
```

<a id="registering-commands" name="registering-commands"></a>
## 注册命令

你的应用程序会在 `commands/commands.go` 中列出所有命令，`make:command` 会将每个新命令添加到列表末尾。如果你手动编写了命令，请自行将其添加到 `All` 中：

```go
var All = []laravel.Command{
	&PrunePosts{},
	&PublishPosts{},
}
```

`bootstrap/app.go` 会通过 `Commands` 选项注册该列表：

```go
func Options() laravel.Options {
	return laravel.Options{
		// ...
		Commands: commands.All,
	}
}
```

`list` 命令会将你的命令与 Laravel 内置命令一起展示，并按冒号前的前缀（例如 `posts`）进行分组。如果你经常运行某个命令，还可以为它设置一个更简短的名称。只需添加一个返回其他名称列表的 `Aliases` 方法，命令的帮助信息中就会显示这些别名：

```go
func (*PublishPosts) Aliases() []string { return []string{"publish"} }
```

[扩展包](/go/docs/0.x/packages#commands)也可以添加命令。如果你的某个命令与扩展包的命令同名，你的命令会覆盖扩展包的命令。如果某个命令的名称或别名与 Laravel 内置命令或你自己的其他命令重复，应用程序将拒绝启动，并在错误信息中指出重复的命令。

要按计划定期运行控制台命令，请在[任务调度器](/go/docs/0.x/scheduling)中进行配置。

<a id="writing-output" name="writing-output"></a>
## 编写输出

在命令执行期间，它可以向运行者提示当前正在做什么以及已经完成了什么。每条消息都以一个带颜色的标记开头。这些消息会输出到标准错误，而命令的结果（例如 `Line` 和 `Table` 的输出）会输出到标准输出，这样通过管道接收命令输出的脚本就只会获取到结果数据：

```go
c.Info("Importing users...")
c.Step("Reading users.csv...")
c.Success("Imported.")

c.Warn("Skipping a duplicate.")
c.Error("Could not read users.csv.")
```

使用 `Line` 输出一行纯文本，使用 `NewLine` 输出一个空行：

```go
c.Line("Import complete.")
c.NewLine()
c.Line("Next steps...")
```

`Table` 会将表头下方的各行内容写入标准输出，并自动对单元格进行换行以适应终端宽度。要根据单元格的值（例如状态）为其着色，可通过 `Paint` 传入色调：`console.Success`、`console.Warning`、`console.Error`、`console.Info`、`console.Accent` 或 `console.Muted`。各列依然会保持对齐：

```go
c.Table([]string{"Invoice", "Status"}, [][]string{
	{"1024", c.Paint(console.Success, "Paid")},
	{"1025", c.Paint(console.Warning, "Overdue")},
})
```

每个输出方法都有一个以 `f` 结尾的格式化版本，其格式化方式与 `fmt.Sprintf` 相同：

```go
c.Successf("Imported %d users.", imported)
c.Linef("%d rows skipped", skipped)
```

要显示带有标题的消息块（例如安装后的后续步骤），请使用 `Note`：

```go
c.Note("Next steps", "Review your configuration, then run the import.")
```

如果你使用的库需要写入 `io.Writer`（例如 `encoding/csv` 的写入器），请向其传入 `c.Stdout()`。

<a id="styled-text" name="styled-text"></a>
### 带样式的文本

要为行中的部分文本设置样式，请使用 `Markup`。标签支持 `fg`、`bg` 和 `options`，多个属性之间用分号分隔，并使用 `</>` 关闭标签：

```go
c.Markup("<fg=black;bg=cyan> Notice </> <fg=emerald-400;options=bold>Ready</>")

name, err := c.Ask(ctx, "What is your name?")
if err != nil {
	return err
}

c.Markup("<fg=sky-400>Hello, " + console.Escape(name) + ".</>")
```

颜色支持 ANSI 名称（如 `red`）、[Tailwind CSS 颜色](https://tailwindcss.com/docs/colors)（如 `emerald-400`）或十六进制颜色代码（如 `#ff8800`）。对于并非由你编写的文本（例如上面用户的回答），请务必使用 `console.Escape` 进行包裹，以免文本中的 `<` 被误解析为标签。当输出目标不是终端时，`Markup` 会输出不带样式的纯文本。

<a id="quiet-and-verbose-output" name="quiet-and-verbose-output"></a>
### 静默与详细输出

每个命令都接受 `--quiet`（`-q`）和 `--verbose`（`-v`）选项。最多可以重复三次 `-v` 以获取更详细的信息：

```shell
laravel users:import -v
laravel users:import -vvv
laravel users:import --quiet
```

使用 `Verbose`、`VeryVerbose` 和 `Debug`（或它们以 `f` 结尾的格式化版本）来输出仅在更详细级别下才显示的内容。每行信息只会在运行者传入对应级别或更高级别时打印：

```go
c.Info("Importing users...")
c.Verbose("Reading users.csv")
c.VeryVerbose("Checking each user record")
c.Debug("Using the CSV importer")
```

| 选项 | 显示的输出 |
| --- | --- |
| `-q`, `--quiet` | 仅显示 `c.Error` 和命令失败信息。 |
| 无 | 标准消息、结果和进度。 |
| `-v` | 增加 `Verbose` 输出行。 |
| `-vv` | 增加 `VeryVerbose` 输出行。 |
| `-vvv` | 增加 `Debug` 输出行。 |

当计算某个细节的开销较大时（例如需要执行一次查询来获取数量），请先将 `c.Verbosity` 与对应级别进行比较，这样仅当该行内容会被显示时才执行查询：

```go
if c.Verbosity >= console.Verbose {
	count, err := db.Table("users").Count(ctx)
	if err != nil {
		return err
	}

	c.Verbosef("%d users before the import", count)
}
```

<a id="prompting-for-input" name="prompting-for-input"></a>
## 提示输入

当命令需要向运行者获取信息（例如新用户的姓名和电子邮箱地址）时，你可以发起交互式提问。使用 `Ask` 获取普通文本，使用 `Secret` 获取在输入时保持隐藏的内容（例如密码），使用 `Confirm` 询问是或否的问题：

```go
package commands

import (
	"context"

	"go.laravel.com/console"
	"go.laravel.com/db"
	"go.laravel.com/hash"
)

// CreateUser creates a user.
type CreateUser struct{}

func (*CreateUser) Name() string        { return "user:create" }
func (*CreateUser) Description() string { return "Create a user" }

func (*CreateUser) Run(ctx context.Context, c *console.Console) error {
	name, err := c.Ask(ctx, "What is the user's name?", console.Required())
	if err != nil {
		return err
	}

	email, err := c.Ask(ctx, "What is their email address?", console.Required())
	if err != nil {
		return err
	}

	password, err := c.Secret(ctx, "Choose a password", console.Required())
	if err != nil {
		return err
	}

	create, err := c.Confirm(ctx, "Create the user?", true)
	if err != nil || !create {
		return err
	}

	hashed, err := hash.Make(ctx, password)
	if err != nil {
		return err
	}

	err = db.Table("users").Insert(ctx, db.Values{"name": name, "email": email, "password": hashed})
	if err != nil {
		return err
	}

	c.Success("User created.")

	return nil
}
```

`Ask` 和 `Secret` 返回 `string`，而 `Confirm` 返回 `bool`。`Confirm` 的最后一个参数是用户直接按下回车键时采用的默认结果。要为 `Ask` 提供一个用户按下回车键即可接受的默认值，请传入 `console.Default`：

```go
queue, err := c.Ask(ctx, "Which queue?", console.Default("default"))
```

每个提示方法都会接收命令的上下文，因此如果用户在提示期间按下 Ctrl+C，提示方法会返回该上下文的错误。返回该错误会使命令以状态码 130 退出，且不会上报错误。

<a id="validating-answers" name="validating-answers"></a>
### 验证回答

传入 `console.Required()` 会拒绝空回答。若需要自定义规则，请向 `console.Validate` 传入一个函数，在回答无效时返回错误。提示界面会显示该错误信息并重新提问，直到用户给出有效回答为止：

```go
email, err := c.Ask(ctx, "What is their email address?",
	console.Placeholder("you@example.com"),
	console.Required(),
	console.Validate(func(email string) error {
		if !strings.Contains(email, "@") {
			return errors.New("Enter an email address.")
		}

		return nil
	}),
)
```

`console.Placeholder` 会在空白输入框中显示浅色示例文本，而不会将该示例作为实际回答。`console.Hint` 会在问题下方显示一行提示，例如说明该回答的用途：

```go
email, err := c.Ask(ctx, "What is their email address?",
	console.Hint("We'll send the welcome email here."),
)
```
<a id="menus" name="menus"></a>
### 菜单

当答案必须是几个固定值之一（例如运行环境）时，可以显示一个菜单。`Choice` 会要求用户使用方向键选择其中一项，并将其返回。`MultiChoice` 允许用户使用空格键多选，并按你列出选项的顺序返回它们：

```go
env, err := c.Choice(ctx, "Which environment?", []string{"production", "staging"},
	console.Default("staging"),
)
if err != nil {
	return err
}

roles, err := c.MultiChoice(ctx, "Which roles?", []string{"admin", "editor", "viewer"},
	console.Defaults("editor"),
)
```

默认值必须是选项之一，而 `console.Defaults` 用于列出 `MultiChoice` 启动时默认已选中的选项。为任一菜单添加 `console.Searchable()` 可让用户通过输入内容筛选选项，为 `MultiChoice` 添加 `console.Required()` 则可要求至少选择一项。

当你希望选项的显示标签与返回值不同（例如自定义的环境常量，或者名称旁边带有 ID 的记录）时，可以将 `console.Item` 值传递给 `c.Select`。每个选项包含 `Select` 返回的 `Value`、菜单中显示的 `Label`，以及可选的、以暗色显示在标签旁的 `Hint`：

```go
type Environment int

const (
	Production Environment = iota + 1
	Staging
)

env, err := c.Select(ctx, "Which environment?", []console.Item[Environment]{
	{Value: Production, Label: "Production", Hint: "Live customer traffic"},
	{Value: Staging, Label: "Staging", Hint: "Testing environment"},
}, console.Default(Staging))
```

`c.MultiSelect` 用于实现相同的多选行为并返回所选值。默认值和校验函数接收的是选项的 `Value`（例如 `Staging`），而不是它们的显示标签。

<a id="suggestions-and-multiline-answers" name="suggestions-and-multiline-answers"></a>
### 自动补全建议与多行输入

`Ask` 可以在用户输入时提供答案建议，既可以通过 `console.Suggest` 指定固定列表，也可以通过 `console.SuggestFunc` 传入一个根据当前输入内容动态计算建议的函数。按下 Tab 键即可采纳高亮的建议：

```go
language, err := c.Ask(ctx, "Which language?", console.Suggest("Go", "Python", "TypeScript"))
if err != nil {
	return err
}

emails, err := db.Table("users").Pluck[string](ctx, "email")
if err != nil {
	return err
}

email, err := c.Ask(ctx, "Which user?", console.SuggestFunc(func(input string) []string {
	var matches []string
	for _, email := range emails {
		if strings.HasPrefix(email, input) {
			matches = append(matches, email)
		}
	}

	return matches
}))
```

建议项不会限制用户的实际输入，因此如果答案必须匹配已知选项，请添加 `console.Validate`。由于该函数会在用户每次按键时执行，请像本命令先加载 `emails` 那样提前准备好所需数据，而不要在函数内部查询数据库。

对于较长的输入内容，可以添加 `console.Multiline()`。按下 Enter 键会换行，按下 Escape 键则会显示完整输入内容，此时再按 Enter 键即可提交：

```go
description, err := c.Ask(ctx, "Describe your project", console.Multiline())
```

<a id="running-unattended" name="running-unattended"></a>
### 无人值守运行

当部署脚本或 cron 定时任务执行你的命令时，现场并没有人来回答交互式提示。传入 `--no-interaction`（`-n`）后，每个提示都会采用其默认值。当标准输入不是终端时，Laravel 也会采用同样的行为。此时没有默认值的提示将会失败，并在错误信息中指明对应的问题；因此，对于可能无人值守运行的命令，请为每个提示设置默认值，或像 `migrate --force` 跳过确认那样提供一个用于跳过提示的选项。

由于 `--quiet` 本身不会关闭交互提示，若要实现完全无人值守运行，请同时传入这两个选项：

```shell
laravel user:create --quiet --no-interaction
```

<a id="showing-progress" name="showing-progress"></a>
## 显示进度

当命令需要处理成千上万条记录时，进度条可以向执行者展示任务当前的完成进度。如果你知道条目总数，请使用进度条；如果不知道总数，请使用加载指示器（spinner）。例如，下面这个命令会在删除未发布草稿的同时推进进度条：

```go
package commands

import (
	"context"

	"go.laravel.com/console"
	"go.laravel.com/model"

	"app/models"
)

// PrunePosts deletes unpublished drafts.
type PrunePosts struct{}

func (*PrunePosts) Name() string        { return "posts:prune" }
func (*PrunePosts) Description() string { return "Delete every unpublished draft" }

func (*PrunePosts) Run(ctx context.Context, c *console.Console) error {
	drafts, err := model.Query[models.Post]().WhereNull("published_at").Get(ctx)
	if err != nil {
		return err
	}

	bar := c.Progress(len(drafts), "Deleting drafts...")

	for _, draft := range drafts {
		if err := model.Delete(ctx, &draft); err != nil {
			bar.Fail("Couldn't delete the drafts.")

			return err
		}

		bar.Advance(1)
	}

	bar.Finish("Drafts deleted.")

	return nil
}
```

加载指示器遵循相同的生命周期，只是不需要指定总数：

```go
spinner := c.Spinner("Loading users...")

users, err := model.Query[models.User]().Get(ctx)
if err != nil {
	spinner.Fail("Couldn't load the users.")

	return err
}

spinner.Finish("Users loaded.")
```

调用 `Message` 可以更改显示的标签文本，调用 `Hint` 可以在其下方显示暗色提示文本。每个进度条或加载指示器都应以 `Finish`、`Cancel` 或 `Fail` 结束。这些方法只会更新终端的显示状态，因此如果你同时希望让命令本身以失败状态退出，仍需从 `Run` 返回一个错误。你可以从多个 goroutine 中同时调用 `Advance`。

在进度条或加载指示器显示期间，命令输出的消息（例如 `c.Warn`）会显示在它的上方。请在启动进度条或加载指示器之前先完成所有交互提问，并且一次只显示一个进度指示。当输出目标不是终端时（例如输出到日志文件），进度条只会显示它结束时的那条消息。

<a id="processing-collections" name="processing-collections"></a>
### 处理集合

`c.ProgressEach` 会对切片中的每一项执行指定的函数，并在每项完成后自动推进进度条。下面是使用 `ProgressEach` 编写的 `posts:prune` 命令：

```go
drafts, err := model.Query[models.Post]().WhereNull("published_at").Get(ctx)
if err != nil {
	return err
}

return c.ProgressEach(
	"Deleting drafts...",
	drafts,
	func(draft models.Post, bar *console.Progress) error {
		bar.Message("Deleting " + draft.Title + "...")

		return model.Delete(ctx, &draft)
	},
)
```

如果函数返回错误，`ProgressEach` 会立即停止执行，将进度条标记为失败，并返回该错误。

<a id="running-work-with-a-spinner" name="running-work-with-a-spinner"></a>
### 在加载指示器中执行任务

使用 `c.Spin` 可以在函数运行期间显示加载指示器，并返回该函数的返回值：

```go
users, err := c.Spin("Loading users...", func() ([]models.User, error) {
	return model.Query[models.User]().Get(ctx)
})
```

如果函数返回错误，加载指示器会显示失败状态，且 `Spin` 会返回该错误。

若要在同一个标题下同时显示多个进度条和加载指示器（例如在各自独立的 goroutine 中运行的任务），可以通过 `c.ProgressGroup` 返回的 `*console.ProgressGroup` 启动它们，最后对该分组调用 `Finish` 来结束。

<a id="handling-signals" name="handling-signals"></a>
## 处理信号

当用户按下 Ctrl+C 或进程管理器发送 `SIGTERM` 时，操作系统会向你的命令发送信号。默认情况下，Laravel 会结束 `Run` 接收到的上下文（Context），从而使正在进行的查询失败。如果你的命令返回了一个包装该上下文错误的 error，进程将以状态码 130 退出且不再输出其他内容；再次按下 Ctrl+C 则会立即终止进程。

有时，命令不应在某个步骤执行到一半时突然中止。为了在退出前先完成当前的工作单元，你可以捕获信号。在 `Signals` 方法中列出要捕获的信号后，Laravel 会将这些信号发送到 `c.Signals`，而不是直接结束命令的上下文，这样你就可以在安全的检查点停下。`console.ShutdownSignals()` 会返回当前平台的标准关闭信号（Unix 上为 `os.Interrupt` 和 `SIGTERM`，Windows 上为 `os.Interrupt`）。例如，下面这个命令每次批量删除一百条草稿，并在完成当前页的处理后停止：

```go
package commands

import (
	"context"
	"os"

	"go.laravel.com/console"
	"go.laravel.com/db"
)

// PrunePosts deletes unpublished drafts.
type PrunePosts struct{}

func (*PrunePosts) Name() string         { return "posts:prune" }
func (*PrunePosts) Description() string  { return "Delete every unpublished draft" }
func (*PrunePosts) Signals() []os.Signal { return console.ShutdownSignals() }

func (*PrunePosts) Run(ctx context.Context, c *console.Console) error {
	for {
		ids, err := db.Table("posts").
			WhereNull("published_at").
			OrderBy("id").
			Limit(100).
			Pluck[int64](ctx, "id")
		if err != nil || len(ids) == 0 {
			return err
		}

		if _, err := db.Table("posts").WhereIn("id", ids).Delete(ctx); err != nil {
			return err
		}

		select {
		case <-c.Signals:
			c.Info("Stopped. Run the command again to delete the rest.")

			return console.Exit(130)
		default:
		}
	}
}
```

捕获信号本身不会自动停止命令或改变其退出状态码，第二次按下 Ctrl+C 也不会直接终止进程。在被中断时返回 `console.Exit(130)` 符合 shell 中 Ctrl+C 的标准惯例，这样调用脚本就能知道任务并未完成。如果在等待用户输入期间收到信号，交互提示仍会停止，且命令将以状态码 130 退出。

`os.Interrupt` 在所有平台上都会处理 Ctrl+C。在 Unix 上，你还可以捕获 `syscall.SIGTERM`、`syscall.SIGHUP`、`syscall.SIGQUIT`、`syscall.SIGUSR1` 和 `syscall.SIGUSR2`。

<a id="long-running-commands" name="long-running-commands"></a>
### 长期运行的命令

诸如 `serve`、`queue:work` 或你自己的 Feed 轮询器之类的命令会一直运行直到被停止。请使用 `select` 等待上下文结束，并在上下文结束时返回。默认情况下，Laravel 会在命令的整个生命周期内将其置于一个[链路追踪](/go/docs/0.x/tracing) span 中运行。对于永不退出的命令，该 span 会一直保持打开状态，并将该命令的所有工作归入同一个未完成的链路追踪中。添加一个返回 `true` 的 `LongRunning` 方法后，命令就会在没有该 span 的情况下运行：

```go
package commands

import (
	"context"
	"time"

	"go.laravel.com/console"

	"app/feeds"
)

// WatchFeeds fetches new posts until it's stopped.
type WatchFeeds struct{}

func (*WatchFeeds) Name() string        { return "feeds:watch" }
func (*WatchFeeds) Description() string { return "Fetch new posts from every feed until stopped" }
func (*WatchFeeds) LongRunning() bool   { return true }

func (*WatchFeeds) Run(ctx context.Context, c *console.Console) error {
	ticker := time.NewTicker(5 * time.Minute)
	defer ticker.Stop()

	for {
		if err := feeds.Refresh(ctx); err != nil {
			return err
		}

		select {
		case <-ctx.Done():
			return nil
		case <-ticker.C:
		}
	}
}
```

如果任务只需要按时间表定期执行，请改为使用[任务调度](/go/docs/0.x/scheduling)，这样就无需进程管理器来保持命令持续运行。

如果长期运行的命令在内存中维护着需要定期维护的状态（例如定期刷新到数据库的计数器），可以通过添加返回 `true` 的 `WithTicks` 方法来为该命令启用应用的 [tick](/go/docs/0.x/tasks#ticks)：

```go
func (*WatchFeeds) LongRunning() bool { return true }
func (*WatchFeeds) WithTicks() bool   { return true }
```

在这些 tick 内部，`laravel.CurrentHost(ctx)` 会报告 `HostCommand`（其中 `Command` 设置为 `"feeds:watch"`），并且所有设置了 `RunOnShutdown` 的 tick 都会在命令退出时再执行最后一次。

<a id="background-work" name="background-work"></a>
## 后台任务

控制台命令和[定时任务](/go/docs/0.x/scheduling)可以通过将其 `ctx` 传递给 `laravel.Background` 来启动[后台任务](/go/docs/0.x/context#background-work)，就像处理器调用 `r.Background` 一样。当命令返回时，Laravel 会等待后台任务完成后再退出进程。例如，下面这个命令会在后台向 Webhook 发送文章通知：

```go
package commands

import (
	"context"

	laravel "go.laravel.com"
	"go.laravel.com/console"
	"go.laravel.com/httpclient"
	"go.laravel.com/model"

	"app/models"
)

// AnnouncePost announces a published post.
type AnnouncePost struct{}

func (*AnnouncePost) Name() string        { return "posts:announce" }
func (*AnnouncePost) Description() string { return "Announce a post to the newsletter service" }

func (*AnnouncePost) Arguments() []laravel.Argument {
	return []laravel.Argument{
		{
			Name:        "ID",
			Description: "The ID of the post to announce",
			Required:    true,
		},
	}
}

func (*AnnouncePost) Run(ctx context.Context, c *console.Console) error {
	post, err := model.Find[models.Post](ctx, c.Args[0])
	if err != nil {
		return err
	}

	laravel.Background(ctx, func(ctx context.Context) error {
		_, err := httpclient.JSON(map[string]any{"post_id": post.ID, "title": post.Title}).
			EnsureSuccessful().
			Post(ctx, "https://example.com/webhooks/announcements")

		return err
	})

	c.Successf("Announcing %q.", post.Title)

	return nil
}
```

Laravel 最多等待 `SERVER_SHUTDOWN_TIMEOUT`（默认为 20 秒），超时后会取消所有仍在运行的任务的上下文（Context）。后台任务的错误和 panic 会被记录到日志中，但不会改变命令的退出状态码。

<a id="testing-commands" name="testing-commands"></a>
## 测试命令

要测试命令，请先使用 [`laraveltest.New`](/go/docs/0.x/testing#configuring-your-tests) 构建一个测试客户端，然后将命令行（即 `laravel` 之后的部分）传递给它的 `Command` 方法：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/date"
	"go.laravel.com/db"

	"app/tests"
)

func TestPruningDeletesOnlyStaleDrafts(t *testing.T) {
	client := tests.New(t)
	now := date.Now(client.Context())

	err := db.Table("posts").Insert(client.Context(),
		db.Values{"title": "Old draft", "updated_at": now.AddDate(0, -2, 0)},
		db.Values{"title": "Older draft", "updated_at": now.AddDate(0, -3, 0)},
		db.Values{"title": "New draft", "updated_at": now},
	)
	if err != nil {
		t.Fatal(err)
	}

	client.Command("posts:prune --days=30").
		AssertSuccessful().
		AssertErrorOutputContains("Deleted 2 drafts.")

	client.AssertDatabaseMissing("posts", db.Values{"title": "Old draft"})
	client.AssertDatabaseHas("posts", db.Values{"title": "New draft"})
}
```

该命令会在测试进程中运行并使用测试客户端的数据库，因此它可以看到测试中创建的数据行。Laravel 会分别捕获标准输出和标准错误。来自 `Line` 和 `Table` 的结果会输出到标准输出（`AssertOutputContains`），而消息（例如来自 `Info`、`Success`、`Warn` 和 `Error` 的消息）以及 `Run` 返回的错误则会输出到标准错误（`AssertErrorOutputContains`）。使用 `AssertOutputMissing`、`AssertErrorOutputMissing` 和 `AssertNoOutput` 来断言缺少某些输出，使用 `AssertExitCode` 或 `AssertFailed` 来检查退出状态。

`Command` 会按空格拆分命令行，并用引号将多个词组合为一个参数。若要直接传入精确的参数字符串，请使用 `CommandArgs`：

```go
client.CommandArgs([]string{"posts:publish", "42", "--force"}).AssertSuccessful()
```

要测试交互提示，请按照命令提问的顺序，为每个问题传入一个 `laraveltest.Answer`：

```go
client.Command("user:create",
	laraveltest.Answer("What is the user's name?", "Taylor"),
	laraveltest.Answer("What is their email address?", "taylor@laravel.com"),
	laraveltest.Answer("Choose a password", "secret-password"),
	laraveltest.Answer("Create the user?", "yes"),
).AssertSuccessful()
```

回答 `MultiChoice` 时，请使用逗号分隔多个选项，例如 `"admin, editor"`；回答 `Select` 或 `MultiSelect` 时，请使用选项的标签，例如 `"Staging"`；回答多行提示时，请使用 `\n` 连接各行。如果命令提出的问题与下一个预设回答不匹配，或者你提供了回答但命令从未提出该问题，测试将会失败。如果不提供任何回答，每个提示都会像使用 `-n` 时一样采用其默认值。

要测试信号捕获，请使用 `laraveltest.Signal` 发送模拟信号：

```go
client.Command("posts:prune", laraveltest.Signal(os.Interrupt)).
	AssertExitCode(130).
	AssertErrorOutputContains("Stopped.")
```

> [!WARNING]
> 命令在测试中会执行实际操作。例如，在不带 `--show` 的情况下运行 `key:generate` 会改写你的 `.env` 文件。`serve` 在其上下文结束前不会返回，因此请改用 [HTTP 测试](/go/docs/0.x/testing#making-requests)来测试你的路由。
