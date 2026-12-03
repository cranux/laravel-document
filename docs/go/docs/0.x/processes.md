# 进程

- [简介](#introduction)
- [运行进程](#running-processes)
    - [失败的进程](#failed-processes)
    - [Shell 命令](#shell-commands)
- [进程选项](#process-options)
    - [工作目录](#working-directory)
    - [超时](#timeouts)
    - [环境变量](#environment-variables)
    - [输入](#input)
- [在进程运行时读取输出](#process-output)
- [启动进程](#starting-processes)
    - [实时读取输出](#reading-output-as-it-arrives)
    - [等待特定输出](#waiting-for-output)
    - [信号与停止](#signals-and-stopping)
- [并发进程](#concurrent-processes)
- [测试](#testing)
    - [模拟结果](#faking-results)
    - [模拟失败](#faking-failures)
    - [防止意外进程](#preventing-stray-processes)
    - [可用断言](#available-assertions)

<a id="introduction" name="introduction"></a>
## 简介

Laravel 的 `process` 包用于运行外部程序（例如使用 `ffmpeg` 生成视频缩略图，或在部署期间运行 `git`），并返回其输出和退出码。它会在程序超时或其所属请求结束时停止该程序，并允许你在测试中模拟进程，从而使测试套件永远不会依赖宿主机上安装的二进制文件。

每个进程都会接收一个上下文（Context），其中携带了你的应用。处理器会传入 `r`，而任务、监听器或命令则会传入它们接收到的 `ctx`。由于每个进程都通过你的应用运行，因此你测试中的[模拟配置](#testing)可以响应其中的每一个进程。

<a id="running-processes" name="running-processes"></a>
## 运行进程

要运行一个程序并等待其完成，请使用上下文、程序名及其参数调用 `process.Run`。中间不会运行 Shell，因此程序会原封不动地收到你编写的每一个参数。例如，下面这个处理器会显示服务器当前正在运行的提交：

```go
package deploys

import (
	"go.laravel.com/process"
	"go.laravel.com/web"
)

func Show(r *web.Request) *web.Response {
	res, err := process.Run(r, "git", "log", "-1", "--format=%h %s")
	if err != nil {
		return web.Fail(err)
	}

	return web.Text(res.Output)
}
```

`Run` 会返回一个 `*process.Result`，用于描述进程如何结束以及它输出了什么内容：

| 字段或方法 | 说明 |
| --- | --- |
| `Command` | 命令行内容，例如 `git log -1 '--format=%h %s'` |
| `ExitCode` | 退出码；当进程被终止时为 `-1` |
| `Output` | 标准输出 |
| `ErrorOutput` | 标准错误 |
| `Successful()` | 退出码是否为 `0` |
| `Failed()` | 进程是否以其他退出码退出或被终止 |
| `EnsureSuccessful()` | 当进程未成功时返回一个 `*process.ExitError` |

`Output` 和 `ErrorOutput` 均为字符串，而 Go 的字符串既可以保存文本，也可以保存二进制数据。对于输出图像的程序，可以使用 `[]byte(res.Output)` 转换输出内容。

<a id="failed-processes" name="failed-processes"></a>
### 失败的进程

非零退出码本身并不算错误，因为某些程序在正常运行期间也会返回非零值，例如 `grep` 在没有匹配行时会以 `1` 退出。当非零退出码应当被视为失败时，可以先调用 `EnsureSuccessful`，此时 `Run` 会返回 `*process.ExitError` 而非 `*process.Result`：

```go
_, err := process.EnsureSuccessful().Run(ctx, "git", "pull")
```

你也可以在已获取的结果上调用 `res.EnsureSuccessful()`。该错误的错误信息会包含命令名称及其退出码，后接命令输出末尾的内容，以便你的日志能够显示进程失败的原因。在处理器中使用 `web.Fail` 返回该错误，会向用户返回 `500` 响应。

`Run` 会返回以下错误：

| 错误 | 触发时机 |
| --- | --- |
| `*process.StartError` | 程序无法启动，例如尚未安装。`errors.Is(err, exec.ErrNotFound)` 可用于判断程序缺失 |
| `*process.ExitError` | 启用 `EnsureSuccessful` 时进程失败。其 `Result` 字段保存了 `*process.Result` |
| `*process.TimeoutError` | 进程运行超过其[超时时间](#timeouts)并被终止 |
| 包装了上下文错误的错误 | 上下文提前结束（例如客户端断开连接），导致进程被终止。`errors.Is(err, context.Canceled)` 可用于判断该情况 |

要处理特定失败情况（例如程序缺失或程序无法读取的图像），请使用 `errors.Is` 和 `errors.As` 匹配错误：

```go
res, err := process.EnsureSuccessful().Run(r, "convert", path, "thumbnail.png")

var failed *process.ExitError
switch {
case errors.Is(err, exec.ErrNotFound):
	return web.Text("ImageMagick isn't installed.").WithStatus(http.StatusServiceUnavailable)
case errors.As(err, &failed) && failed.Result.ExitCode == 1:
	return web.Text("That image can't be converted.").WithStatus(http.StatusUnprocessableEntity)
case err != nil:
	return web.Fail(err)
}
```

<a id="shell-commands" name="shell-commands"></a>
### Shell 命令

有时你需要只有 Shell 才具备的特性，例如管道、重定向或通配符。`Shell` 会通过系统 Shell 运行命令行，在 Unix 上为 `sh -c`，在 Windows 上为 `cmd /C`：

```go
res, err := process.Shell(r, "cat storage/logs/*.log | grep -c ERROR")
```

> [!WARNING]
> 绝对不要使用用户输入来构建 Shell 命令。`Shell(ctx, "convert "+name+" thumbnail.png")` 会让精心构造的文件名执行任意命令。请改用将用户输入作为参数传递给 `Run` 的方式，无论其中包含什么内容，它都会始终作为一个独立参数处理。

<a id="process-options" name="process-options"></a>
## 进程选项

要更改进程的运行方式（例如工作目录、时间限制、环境变量或标准输入），可以在调用 `Run` 之前链式调用选项。每个选项都会返回一个新的运行器，而不会修改原运行器本身，因此你可以把一个运行器当作模板保存下来并再次运行。例如，下面这个导入器会先为用户运行同一段脚本，然后再为文章运行：

```go
importer := process.Dir("scripts").
	Timeout(2*time.Minute).
	Env("IMPORT_PATH", "storage/imports")

users, err := importer.Run(ctx, "bash", "import.sh", "users")
posts, err := importer.Run(ctx, "bash", "import.sh", "posts")
```

<a id="working-directory" name="working-directory"></a>
### 工作目录

进程默认在应用的[基础路径](/go/docs/0.x/configuration#the-base-path)中启动。要在其他位置运行进程（例如存放构建脚本的 `frontend` 目录），请将该目录传给 `Dir`。`Dir` 会基于基础路径解析相对路径，你也可以提供绝对路径：

```go
res, err := process.Dir("frontend").Run(ctx, "npm", "run", "build")

res, err = process.Dir("/tmp/builds").Run(ctx, "git", "status")
```

<a id="timeouts" name="timeouts"></a>
### 超时

Laravel 会终止运行时间超过 60 秒的进程，此时 `Run` 会返回一个 `*process.TimeoutError`。你可以使用 `Timeout` 修改该限制，或使用 `Timeout(0)` 移除限制。你还可以设置 `IdleTimeout`，用于终止长时间未产生任何输出的进程。即使你允许脚本运行很长时间，空闲超时也能捕获卡在网络调用上等待的脚本：

```go
res, err := process.Timeout(10*time.Minute).
	IdleTimeout(30*time.Second).
	Run(ctx, "bash", "import.sh")
```

该错误的 `Result` 字段保存了进程在被 Laravel 终止前已写入的内容；当进程触发空闲超时时，错误的 `Idle` 字段为 `true`。

<a id="environment-variables" name="environment-variables"></a>
### 环境变量

进程会继承应用的环境，包括来自 `.env` 文件中的值。脚本有时可能需要自己的变量，例如用于指定导入源的目录。`Env` 用于设置变量（会替换同名的继承变量），而 `UnsetEnv` 则用于移除继承的变量：

```go
res, err := process.Env("IMPORT_PATH", "storage/imports").
	Env("BATCH_SIZE", "500").
	UnsetEnv("AWS_SECRET_ACCESS_KEY").
	Run(ctx, "bash", "import.sh")
```

当你运行一个并不完全信任的程序时，请避免将 `APP_KEY` 等敏感密钥暴露给该程序。`WithoutInheritingEnv` 会让进程仅能获取你设置的变量。大多数程序需要 `PATH` 来查找它们调用的程序，因此也请一并设置 `PATH`：

```go
res, err := process.WithoutInheritingEnv().
	Env("NODE_ENV", "production").
	Env("PATH", "/usr/local/bin:/usr/bin:/bin").
	Run(ctx, "node", "render.js")
```

<a id="input" name="input"></a>
### 输入

某些程序会从标准输入读取数据，例如使用 `wc` 统计行数。`Input` 会将你的文本写入进程的标准输入，随后关闭它。如果不调用 `Input`，标准输入为空，读取它的程序会直接收到空输入，而不会等待输入：

```go
res, err := process.Input("Taylor\nAbigail\n").Run(r, "wc", "-l")
```

<a id="process-output" name="process-output"></a>
## 在进程运行时读取输出

耗时较长的构建或导入可能会持续数分钟，你可能希望在运行期间实时展示进度，例如在[控制台命令](/go/docs/0.x/console)中。只需向 `Stdout` 和 `Stderr` 传入一个写入器，运行器就会在进程写入输出时同步将其复制到该写入器中。例如，下面这个命令会在终端中显示构建输出：

```go
func (*Build) Run(ctx context.Context, c *console.Console) error {
	_, err := process.Stdout(c.Stdout()).
		Stderr(c.Stderr()).
		Timeout(10*time.Minute).
		EnsureSuccessful().
		Run(ctx, "npm", "run", "build")

	return err
}
```

写入器可以是任意 `io.Writer`，例如文件。写入失败不会中止进程，而在进程结束后，`Run` 会返回该写入错误。

当进程输出的数据量超出你想保存在内存中的大小时（例如写入文件的数据库转储），`Quietly` 可以避免将输出保留在 `*process.Result` 中。写入器仍然会收到全部输出：

```go
dump, err := os.Create(config.From(ctx).App.StoragePath("backups", "database.sql"))
if err != nil {
	return err
}
defer dump.Close()

_, err = process.Stdout(dump).
	Quietly().
	Timeout(0).
	EnsureSuccessful().
	Run(ctx, "pg_dump", "forge")
```

<a id="starting-processes" name="starting-processes"></a>
## 启动进程

`Run` 会等待进程完成。当你的代码在此期间还有其他工作需要处理时，`Start` 会启动进程并立即返回一个 `*process.Running`。当你需要获取进程的 `*process.Result` 时，调用 `Wait` 即可：

```go
importing, err := process.Timeout(0).Start(ctx, "bash", "import.sh")
if err != nil {
	return err
}

// Do other work while the import runs...

res, err := importing.Wait()
```

当你传给 `Start` 的上下文结束时，进程也会随之停止，因此由处理器启动的进程会在请求结束时停止。`PID` 返回操作系统的进程 ID。`Done` 返回一个通道，Laravel 会在进程结束后关闭它，因此你可以在 `select` 中等待进程完成。若要改用启动 [Shell 命令](#shell-commands)，请使用 `StartShell`。

<a id="reading-output-as-it-arrives" name="reading-output-as-it-arrives"></a>
### 实时读取输出

有时你希望在代码保持控制权的同时，对已启动进程输出的每一部分即时作出处理，例如在每行输出到达时将导入进度记录到数据库中。`Chunks` 会返回一个用于遍历输出的迭代器，你可以使用 `range` 进行迭代。当进程关闭其输出，或传给 `Chunks` 的上下文结束时，循环即会终止：

```go
importing, err := process.Timeout(0).Start(ctx, "bash", "import.sh")
if err != nil {
	return err
}

for chunk := range importing.Chunks(ctx) {
	// Record the progress in chunk...
}

res, err := importing.Wait()
```

`Chunks` 会产出进程自启动以来写入标准输出和标准错误的内容，第二个循环会从第一个循环停止的位置继续读取。每个数据块（chunk）就是进程单次写入的内容，可能只包含部分行，也可能包含多行，因此在需要完整行时，请自行按换行符拆分文本。

<a id="waiting-for-output" name="waiting-for-output"></a>
### 等待特定输出

有些程序在就绪后会持续运行（例如服务器），你需要在开始使用它之前知道它何时准备就绪。`WaitUntil` 会把每个输出数据块依次传给你的函数，直到该函数返回 `true`（例如匹配到服务器提示正在监听的数据块）。当有数据块匹配时，`WaitUntil` 返回 `true`；如果上下文提前结束，或程序在就绪前退出，则返回 `false`：

```go
server, err := process.Timeout(0).Start(ctx, "node", "bootstrap/ssr/app.js")
if err != nil {
	return err
}

ready, cancel := context.WithTimeout(ctx, 10*time.Second)
defer cancel()

listening := func(chunk string) bool {
	return strings.Contains(chunk, "Listening")
}

if !server.WaitUntil(ready, listening) {
	_, err := server.Stop(time.Second)

	return errors.Join(errors.New("the SSR server didn't start"), err)
}
```

`WaitUntil` 读取的是与 [`Chunks`](#reading-output-as-it-arrives) 相同的数据块，且从进程启动那一刻起就开始读取，因此即使服务器在你调用 `WaitUntil` 之前就输出了正在监听的消息，依然能够匹配成功。请保持待匹配文本简短，因为较长的文本可能会被拆分到两个数据块中。

<a id="signals-and-stopping" name="signals-and-stopping"></a>
### 信号与停止

当你不再需要像上述服务器这样持续运行的进程时，可以使用 `Stop` 并指定宽限期来停止它。在 Unix 上，`Stop` 会向进程发送 `SIGTERM`，让它有机会执行清理；如果宽限期结束后进程仍在运行，则会终止该进程。在 Windows 上，`Stop` 会立即终止进程。与 `Wait` 一样，`Stop` 会返回该进程的 `*process.Result`：

```go
res, err := server.Stop(10 * time.Second)
```

某些程序会响应其他信号，例如在收到 `SIGUSR2` 时重新加载配置的服务器。在 Unix 上，`Signal` 可以向进程发送任意信号：

```go
err := server.Signal(syscall.SIGUSR2)
```

在 Unix 上，信号、`Stop`、超时以及上下文结束同样会传递到该进程所启动的程序，例如由 Shell 命令运行的程序。
<a id="concurrent-processes" name="concurrent-processes"></a>
## 并发进程

有时你可能有多个彼此独立的进程，例如两个导入脚本。按顺序一个接一个地运行它们，总耗时等于两者之和。相反，你可以为每个进程向 [`task.Run`](/go/docs/0.x/tasks#running-work-concurrently) 传入一个函数，它会同时运行这些函数，并在所有函数都返回后才返回。每个函数都使用其接收到的 `ctx` 来运行各自的进程：

```go
var users, posts *process.Result
err := task.Run(ctx,
	func(ctx context.Context) (err error) {
		users, err = process.EnsureSuccessful().Run(ctx, "bash", "import-users.sh")
		return err
	},
	func(ctx context.Context) (err error) {
		posts, err = process.EnsureSuccessful().Run(ctx, "bash", "import-posts.sh")
		return err
	},
)
if err != nil {
	return err
}
```

当其中一个进程失败时，`task.Run` 会终止另一个函数的上下文（Context），因此 Laravel 会直接终止另一个进程，而不是让它继续空跑。随后，`task.Run` 会返回失败进程的错误。

<a id="testing" name="testing"></a>
## 测试

测试不应该依赖是否安装了 `ffmpeg`，也不应该修改你的 Git 检出目录。`processtest.New` 会在你测试的应用中安装一个模拟替身（fake），用于记录应用发起的进程而不是真正运行它们。默认情况下，每个进程都会获得一个空内容的成功结果：

```go
package feature_test

import (
	"testing"

	"go.laravel.com/processtest"

	"app/tests"
)

func TestImportingRunsTheScript(t *testing.T) {
	client := tests.New(t)
	processes := processtest.New(client)

	client.Post("/imports", nil).AssertOK()

	processes.AssertRan("bash import.sh")
}
```

每个测试的应用都会拥有自己独立的模拟替身，因此并行运行的测试绝不会共享同一个替身。该模拟替身也会响应你的测试通过 `client.Context()` 运行的进程，例如直接调用任务（Job）的 `Handle` 方法时。

> [!NOTE]
> [任务调度器](/go/docs/0.x/scheduling)在运行 `Exec` 和 `Shell` 任务时并不使用 `process` 包，因此进程模拟替身不会覆盖它们。

<a id="faking-results" name="faking-results"></a>
### 模拟结果

要模拟匹配特定模式的命令，请将该模式传入 `Respond`，其中 `*` 可匹配任意内容。模式会匹配完整的命令行（例如 `Run(ctx, "git", "status")` 对应 `git status`），并且首个匹配的模式将负责响应该命令。每个模式可以接受以下三种响应之一：

- `processtest.Result` 会为命令提供指定的输出和退出码。
- `processtest.NewSequence` 会在命令每次运行时按顺序返回不同的结果。
- `processtest.AnswerFunc` 会传入命令来调用你的函数，并由该函数返回响应结果。

下面这个模拟替身同时使用了这三种方式：

```go
processes := processtest.New(client).
	Respond("git rev-parse *", processtest.Result{Output: "a1b2c3\n"}).
	Respond("bash import.sh", processtest.Result{
		Output:      "Importing...\n",
		ErrorOutput: "No such file\n",
		ExitCode:    1,
	}).
	Respond("ls *", processtest.NewSequence(
		processtest.Result{Output: "first\n"},
		processtest.Result{Output: "second\n"},
	)).
	Respond("wc -l", processtest.AnswerFunc(func(cmd *process.Command) processtest.Answer {
		lines := strings.Count(cmd.Input, "\n")

		return processtest.Result{Output: fmt.Sprintf("%d\n", lines)}
	}))
```

模拟出来的失败行为与真实失败一致，因此对于上面的 `bash import.sh` 结果，`EnsureSuccessful` 会返回 `*process.ExitError`。一旦序列耗尽，下一次运行就会以 `process.ErrNotFaked` 失败，除非你通过 `WhenEmpty` 为该序列指定一个最终响应。当你的代码通过 `Stdout` 和 `Stderr` 写入器、`Chunks` 或 `WaitUntil` 读取输出时，Laravel 会逐行交付模拟的输出内容。

<a id="faking-failures" name="faking-failures"></a>
### 模拟失败

你的代码还应当能够处理永不结束或无法启动的进程。`processtest.TimedOut` 会使本次运行以 `*process.TimeoutError` 失败，其 `Result` 字段保存着你传给 `TimedOut` 的输出。`processtest.FailedToStart` 会使本次运行以 `*process.StartError` 失败，该错误包装了你传入的错误，例如用 `exec.ErrNotFound` 来模拟未安装的程序：

```go
processes := processtest.New(client).
	Respond("ffmpeg *", processtest.TimedOut(processtest.Result{Output: "frame=120\n"})).
	Respond("convert *", processtest.FailedToStart(exec.ErrNotFound)).
	Respond("rsync *", processtest.NewSequence(
		processtest.TimedOut(processtest.Result{}),
		processtest.Result{},
	))
```

像上面的 `rsync` 模式那样，在序列中把失败放在成功之前，可以让你测试包含重试逻辑的代码。

<a id="preventing-stray-processes" name="preventing-stray-processes"></a>
### 防止意外进程

没有任何模式匹配的进程会得到一个空内容的成功结果。为了确保你的测试模拟了所有预期的进程，请调用 `PreventStrayProcesses`。此后，任何未匹配任何模式的进程都会以 `process.ErrNotFaked` 失败，并且该错误中会包含命令名称：

```go
processes := processtest.New(client).
	Respond("git *", processtest.Result{}).
	PreventStrayProcesses()
```

<a id="available-assertions" name="available-assertions"></a>
### 可用断言

测试运行完你的代码后，可以检查它实际运行了哪些进程。以下断言会精确匹配命令行：

```go
processes.AssertRan("git pull")
processes.AssertRanTimes("git pull", 1)
processes.AssertNotRan("git push")
processes.AssertRanInOrder("git pull", "bash import.sh")
processes.AssertNothingRan()
```

如果你想检查命令行之外的信息，例如进程运行时使用的超时时间，可以使用 `AssertRanWhere`。它接收的函数会遍历每个 `*process.Command`，只要该函数对至少一个命令返回 `true`，断言即通过。`*process.Command` 保存了进程的 `Program`、`Args`、Shell 命令对应的 `Script`、`Dir`、`Timeout`、`IdleTimeout`、你设置的 `Env` 环境变量以及 `Input`。它的 `String` 方法会返回完整的命令行：

```go
processes.AssertRanWhere(func(cmd *process.Command) bool {
	return cmd.String() == "bash import.sh" && cmd.Timeout == 5*time.Minute
})
```

包含空格的参数在命令行中会被加上引号，例如 `convert 'my photo.png' thumbnail.png`。若要完全按照代码传入的原始形式检查参数，请比较 `Program` 和 `Args`：

```go
processes.AssertRanWhere(func(cmd *process.Command) bool {
	return cmd.Program == "convert" &&
		slices.Equal(cmd.Args, []string{"my photo.png", "thumbnail.png"})
})
```

对于其他检查需求，`Ran()` 会按运行顺序返回所有运行过的命令。
