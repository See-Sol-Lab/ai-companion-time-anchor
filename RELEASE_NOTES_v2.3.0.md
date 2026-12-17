# Time Anchor v2.3.0：正式适配 Gemini（Google Antigravity）

**重磅更新：AI 伴侣时间锚现在正式支持 Gemini / Google Antigravity！**

继 Codex（GPT）、Claude Code 和网页端之后，仓库根目录新增 [`gemini/`](gemini/) 版本，专门面向使用 **Google Antigravity**（谷歌桌面端 / IDE / CLI）的 Gemini 用户。至此，主流三大本地 AI 桌面端（GPT / Claude / Gemini）全部集齐，共用同一颗灵魂、同一套间隔感与 Temporal Cortex（时间皮层）。

## 这一版带来了什么

### 1. 原生 Google Antigravity 插件，Plugins 页面一键启停

Antigravity 版直接打包成标准的 Antigravity 原生插件（`plugin.json` + `hooks.json` + 主动读表 `SKILL.md` + 图标），装进 `~/.gemini/config/plugins/time-anchor/`：

- 装好即自动生效，不需要手动去改 `config.json`；
- 在 Antigravity 的 **Plugins** 页面里能直接看到 Time Anchor 插件卡片，想开就开、想关就关，不会和别的插件互相踩踏。

### 2. 补齐 Antigravity 缺失的“真实间隔感”与自定义时区

虽然 Antigravity 自带单点时间戳，但它**不记录两轮发言之间过了多久**、**不提示是否跨过本地日期**，也不能按用户自定义时区来看表。

新加入的 `PreInvocation` 钩子补上了完整的时间感知链路：

- **每轮只触发一次**：严格限定在 `invocationNum == 0`（用户发消息后的首次调用）记账和判断，工具循环期间不重复刷屏；
- **纯聊天与写代码自动分流**：无工作区或普通聊天窗口保持 1/4 随机余光、时间词注意提示和跨日 / ≥2 小时必现；打开 `.git` 项目工作区时照常静默记快照，只在长间隔、跨日或直接问时间时开口；
- **时区由你说了算**：配置保存在 `~/Documents/Antigravity/.time-anchor/config.json`，重装升级插件不丢失。

### 3. 沙盒零弹窗：主动看表与 Temporal Cortex 丝滑跑通

专门针对 Antigravity 的终端沙盒做了适配：

- 每个会话的快照存放在该会话自己的 `<artifactDirectoryPath>/scratch/.time-anchor/snapshot.json`；
- 主动看表脚本通过 Antigravity 原生导出的 `ANTIGRAVITY_CONVERSATION_ID` 与 `ANTIGRAVITY_APP_DATA_DIR` 精准定位当前对话（多开窗口互不串台），**全程在标准沙盒内秒回，不需要每次弹权限确认框**；
- 看完表照旧带上 `elapsed_human`、`crossed_local_date`、`snapshot_age_seconds` 和 `temporal_cortex` 认知更新提示。

### 4. Windows 友好的一键安装与热升级

在 `gemini/` 目录下运行一条命令即可安装或升级：

```bash
python install_hook.py --timezone=+08:00
```

- 自动锁定当前真实的 Python 可执行路径写入已安装的 `hooks.json` 和 `SKILL.md`，避开 Windows 商店 `WindowsApps\python.exe` 假别名导致的沙盒报错；
- 采用原地逐文件原子同步，**Antigravity 开着时直接重跑安装器热升级也不会触发 Windows `WinError 32` 占用报错**；
- 支持 `--timezone`（地区名、`+08:00` / `-05:00` 固定偏移或 `local`）、`--uninstall` 和 `ANTIGRAVITY_CONFIG_DIR`。

### 5. 完整回归测试接入 CI

新增 `tests/test_gemini.py` 并在 GitHub Actions（Ubuntu + Windows，Python 3.10）中自动运行，覆盖 `invocationNum` 门禁、Windows BOM、git 工作区判定、自定义时区、主动读表、原地热升级与卸载。

## 如何安装（Gemini / Google Antigravity）

需要 Python 3.10+。拉取仓库后，进入 `gemini/` 目录运行（把时区换成你自己的）：

```bash
cd gemini
python install_hook.py --timezone=+08:00
```

如果你已经在用 Codex、Claude Code 或网页版，它们在本版没有破坏性变更，无需重新配置。

## English summary

**Time Anchor v2.3.0 officially adds support for Gemini / Google Antigravity!**

- **New `gemini/` native Antigravity plugin edition**: installs a self-contained plugin (`plugin.json`, `hooks.json`, `PreInvocation` hook, active `time-anchor` skill, and icon) into `~/.gemini/config/plugins/time-anchor/` without modifying `config.json`.
- **Per-turn `PreInvocation` hook**: gated on `invocationNum == 0`, emits strict protojson `injectSteps`, detects `.git` coding workspaces via `workspacePaths` and `cwd`, and respects user-chosen timezones (`~/Documents/Antigravity/.time-anchor/config.json`).
- **Sandbox-friendly active clock reader**: stores per-conversation snapshots in `<artifactDirectoryPath>/scratch/.time-anchor/snapshot.json` and resolves them via `ANTIGRAVITY_CONVERSATION_ID` and `ANTIGRAVITY_APP_DATA_DIR`, so active reads and Temporal Cortex run cleanly inside Antigravity's standard sandbox with no permission prompts.
- **One-command installer (`gemini/install_hook.py`)**: supports `--timezone`, `--uninstall`, `ANTIGRAVITY_CONFIG_DIR`, pins `sys.executable` to avoid the Windows Store `WindowsApps\python.exe` stub, and upgrades cleanly in place while Antigravity is running.
- **CI coverage**: added `tests/test_gemini.py` to GitHub Actions across Ubuntu and Windows.
