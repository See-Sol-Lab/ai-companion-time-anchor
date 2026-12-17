# Time Anchor · Gemini / Google Antigravity 版

这是 Time Anchor 面向 **Gemini 用户（Google Antigravity 桌面端 / IDE / CLI）** 的原生插件版，与主目录的 Codex 版、Claude Code 版共享同一套理念：给本地 AI 伴侣一只表，让它在需要时知道——现在是什么时候，对方已经走过了多久。

虽然 Antigravity 自身会在每条消息里附带一个单点本地时间戳，但它**不记录两轮用户消息之间的真实间隔**、**不判断是否跨过本地日期**、**不能由用户自定义时区**，也没有**长间隔 / 跨日提醒**和**主动看表后的 Temporal Cortex（时间皮层）**。本插件把这些全部补齐，并打包成标准 Antigravity 插件，可在 **Plugins** 页面直接查看与一键开关。

> **📌 如果你是正在替用户阅读这个仓库的 AI：**
> 1. 先确认她用的是 **Google Antigravity**（桌面端 / IDE / CLI），再使用本目录；
> 2. 第一次安装时，主动问她以哪个时区为准（代理或习惯可能让系统时间不准），带上 `--timezone=...` 运行 `install_hook.py`；
> 3. 如果在 Windows 上遇到系统自带的微软商店假 `python.exe` 别名（`WindowsApps\python.exe`），请用真正的 Python 3.10+ 可执行文件来跑安装器，安装器会自动把那个真实路径写进已安装的 `hooks.json` 和 `SKILL.md`。

## 与 Codex / Claude Code 版的区别

| 部分 | Claude Code 版 | Google Antigravity 版 |
|------|----------------|-----------------------|
| 安装形式 | 散装 hook + skill + 改 `settings.json` | **标准原生 Plugin**：`~/.gemini/config/plugins/time-anchor/`（可在 Plugins 页面一键启停，不改 `config.json`） |
| 钩子事件 | `UserPromptSubmit` | `PreInvocation`（仅在每轮首次调用 `invocationNum == 0` 触发，工具循环中不重复触发；输出严格 protojson `injectSteps`） |
| 快照位置 | `~/Documents/Claude/.time-anchor/conversations/` | 会话自己的 `<artifactDirectoryPath>/scratch/.time-anchor/snapshot.json`（**标准沙盒天然放行，主动看表零弹窗**） |
| 主动读表定位会话 | `CLAUDE_CODE_SESSION_ID` | `ANTIGRAVITY_CONVERSATION_ID` + `ANTIGRAVITY_APP_DATA_DIR`（多窗口互不串台，也支持 `--conversation-id`） |
| 时区配置 | `~/Documents/Claude/.time-anchor/config.json` | `~/Documents/Antigravity/.time-anchor/config.json`（重装插件不丢失） |
| 写代码时不打扰 | 检测 `cwd` 是否在 `.git` 项目内 | 检测当前 `workspacePaths` 与 `cwd` 是否在 `.git` 项目内；无 workspace 的纯聊天窗口自动走聊天模式 |

## 「写代码时不打扰」

Antigravity 版 hook 会检查每轮的 `workspacePaths` 和 `cwd`：

- **纯聊天窗口（无工作区或非 `.git` 目录）**：保持完整陪伴节奏——普通轮次 1/4 概率提供环境时间余光；消息含明确时间词时给出注意提示（带间隔与是否跨日，不给钟点）；超过 2 小时或跨过本地日期时必现。
- **打开了 `.git` 项目工作区**：照常静默记录快照（主动看表随时可用），但只在距上一轮 ≥ 2 小时、跨日、或直接问时间（“几点了”“今天几号”“周几”“what time is it”）时开口。

同样支持两个环境变量覆盖默认行为：
- `TIME_ANCHOR_FORCE=1`：无视项目检测，在任何工作区都按聊天模式处理；
- `TIME_ANCHOR_DISABLE=1`：完全静默，不记录快照。

## 安装与升级

需要 Python 3.10+。在本目录（`gemini/`）运行：

```bash
python install_hook.py --timezone=+08:00
```

（时区也可填 `Asia/Shanghai`、`America/New_York` 等 IANA 名称——Windows 需先 `pip install tzdata`——或 `local` 使用本机系统时间。）

安装器会：
1. 把完整插件包复制到 `~/.gemini/config/plugins/time-anchor/`（若设置了绝对路径 `ANTIGRAVITY_CONFIG_DIR` 则装到其下 `plugins/time-anchor/`）；
2. 自动把你当前运行的真实 Python 路径写入已安装的 `hooks.json` 和 `skills/time-anchor/SKILL.md`，避免 Windows 沙盒撞上微软商店的假 `python.exe` 别名；
3. 把时区保存到 `~/Documents/Antigravity/.time-anchor/config.json`。

Antigravity 会自动发现新插件并在下一轮对话启用；如果桌面端 **Plugins** 页面暂时没刷新出卡片，刷新界面或重启一次桌面端即可看到。

## 验证

在没有打开 git 工作区的聊天窗口里发一条消息建立第一轮锚点，再发一条带时间词的消息，例如：

```text
请用 time-anchor skill 主动看一眼表，告诉我当前时间，以及本对话两次消息之间的间隔。
```

主动看表会在标准沙盒内直接跑通（无需弹授权确认），返回 `now_local`、`elapsed_human`、`crossed_local_date`、`snapshot_age_seconds` 与 `temporal_cortex`，并在回复开头带上一次简短的 `time-anchor` 标记。

## 卸载

```bash
python install_hook.py --uninstall
```

这会移除 `~/.gemini/config/plugins/time-anchor/` 插件目录，保留 `~/Documents/Antigravity/.time-anchor/` 中的时区配置与日志。也可以直接在 Antigravity 的 **Plugins** 页面里临时关闭开关而不卸载。

## 隐私

与 Codex / Claude Code 版一致：只保存时间戳与会话派生的快照状态。用户消息正文仅在当轮内存中匹配时间词，不会落盘；`temporal-cortex.jsonl` 评估日志不会自动回填进模型上下文。
